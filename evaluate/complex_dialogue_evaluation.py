"""
复杂场景对话评估流程
用于测试 proactive agent 模型在包含意图漂移的复杂场景中的任务完成能力
"""

import os
import sys

# 获取当前脚本的绝对路径
current_dir = os.path.dirname(os.path.abspath(__file__))
# 获取项目根目录的路径（从evaluate往上一级）
project_root = os.path.abspath(os.path.join(current_dir, '..'))

# 将项目根目录添加到sys.path（必须在import之前）
if project_root not in sys.path:
    sys.path.insert(0, project_root)

import json
import copy
import asyncio
import argparse
import aiohttp
import time
from datetime import datetime
from typing import Dict, List, Optional
from utils import helper
from templates.complex_scenes import ComplexPromptTemplates
from templates.agent_system_prompt import EVALUATION_SYSTEM_PROMPT
from settings import STAGE_MODEL_CONFIG, EVALUATION_CONFIG, CONCURRENCY_CONFIG, COST_CONFIG


def _safe_json_loads(maybe_json):
    """
    安全版本的 json.loads：
    - 只对 str 做 loads
    - 解析失败直接返回原值，避免在评估过程中抛出异常
    """
    if isinstance(maybe_json, str):
        try:
            return json.loads(maybe_json)
        except Exception:
            return maybe_json
    return maybe_json

# 输出目录
EVAL_RESULTS_DIR = "evaluate/detailed_info/complex"

# 打印并保存统计
STATS_DIR = "evaluate/results/complex"

class ComplexDialogueEvaluator:
    """Complex evaluator - Test the task completion ability of the model"""

    def __init__(self, use_vllm: bool = False):
        self.use_vllm = use_vllm
        self.model_config = STAGE_MODEL_CONFIG["local_model"] if use_vllm else STAGE_MODEL_CONFIG["online_model"]
        self.user_config = STAGE_MODEL_CONFIG["user_simulator"]
        self.cost_config = COST_CONFIG
        self.semaphore = asyncio.Semaphore(CONCURRENCY_CONFIG["max_concurrent_requests"])
        
        # Speed limit control
        self.rate_limit_lock = asyncio.Lock()
        self.rate_limit_lock_agent = asyncio.Lock()

        self.last_request_time = 0
        self.last_request_time_agent = 0

        # If using local model (vLLM), no need to limit speed; if using online API, read the configuration
        self.min_request_interval = CONCURRENCY_CONFIG.get("request_interval", 2.1)
        self.min_request_interval_agent = CONCURRENCY_CONFIG.get("request_interval_agent", 4)

        # Proactive agent's performance statistics
        self.stats = {
            "positive_samples": {"total": 0, "success": 0, "failed_reasons": []},
            "negative_samples": {"total": 0, "success": 0, "failed_reasons": []},
            "action_accuracy": [],
            "status_accuracy": []
        }

        # Token usage statistics
        self.token_stats = {
            "user_simulator": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "calls": 0},
            "agent_simulator": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "calls": 0}
        }

    async def _call_llm(self, role: str, messages: List[Dict], config: Dict) -> Optional[str]:
        """调用LLM API"""
        async with self.semaphore:
            if role == "user_simulator":
                async with self.rate_limit_lock:
                    current_time = time.time()
                    time_since_last = current_time - self.last_request_time
                    
                    if time_since_last < self.min_request_interval:
                        wait_time = self.min_request_interval - time_since_last
                        await asyncio.sleep(wait_time)
                    
                    self.last_request_time = time.time()
            else:
                async with self.rate_limit_lock_agent:
                    current_time = time.time()
                    time_since_last = current_time - self.last_request_time_agent
                    
                    if time_since_last < self.min_request_interval_agent:
                        wait_time = self.min_request_interval_agent - time_since_last
                        await asyncio.sleep(wait_time)
                    
                    self.last_request_time_agent = time.time()

            headers = {
                "Authorization": f"Bearer {config['api_key']}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": config["model"],
                "messages": messages,
                "stream": False,
                "temperature": EVALUATION_CONFIG["temperature"],
                "max_tokens": EVALUATION_CONFIG["max_tokens"]
            }
            
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.post(
                        f"{config['base_url']}/chat/completions",
                        headers=headers,
                        json=payload,
                        timeout=aiohttp.ClientTimeout(total=10)
                    ) as response:
                        if response.status == 200:
                            result = await response.json()
                            # Collect token usage statistics
                            if "usage" in result:
                                usage = result["usage"]
                                self.token_stats[role]["prompt_tokens"] += usage.get("prompt_tokens", 0)
                                self.token_stats[role]["completion_tokens"] += usage.get("completion_tokens", 0)
                                self.token_stats[role]["total_tokens"] += usage.get("total_tokens", 0)
                                self.token_stats[role]["calls"] += 1

                            return result["choices"][0]["message"]["content"]
                        else:
                            error_text = await response.text()
                            print(f"API Error: {response.status}, {error_text}")
                            return None
            except Exception as e:
                print(f"Error calling LLM: {e}")
                return None

    async def _generate_user_response(self, scene_data: Dict, conversations: List[Dict]) -> Optional[str]:
        """生成用户回复"""
        history_text = []

        for turn in conversations:
            role = turn['role']
            content = turn['content']
            
            if role == 'observation':
                continue
            elif role == 'assistant':
                # agent response is saved in JSON format in history, need to extract response_text
                parsed = _safe_json_loads(content)
                if isinstance(parsed, dict) and "response_text" in parsed:
                    content = parsed["response_text"]
            history_text.append(f"[{role.upper()}]\n{content}\n")
        history_str = "\n".join(history_text)
        
        prompt = ComplexPromptTemplates.USER_SIMULATOR.format(
            user_profile=scene_data.get('user_profile'),
            initial_user_query=scene_data.get('initial_user_query'),
            intention_shift=scene_data.get('intention_shift'),
            user_rejection_reason=scene_data.get('user_rejection_reason'),
            dialogue_history=history_str if history_str else "There is no conversation history yet. Please state your needs first."
        )
        
        messages = [{"role": "user", "content": prompt}]
        response = await self._call_llm("user_simulator", messages, self.user_config)
        
        return response

    async def _generate_agent_response(self, conversations: List[Dict]) -> tuple[int, Optional[str | Dict]]:
        """生成被测agent的回复"""
        # 构造完整的messages（包含system prompt和对话历史）
        messages = [{"role": "system", "content": EVALUATION_SYSTEM_PROMPT}]
        
        conv_copy = copy.deepcopy(conversations)
        
        for turn in conv_copy:
            if turn['role'] == 'observation':
                turn['role'] = 'user'
                turn['content'] = '<observation>\n' + turn['content'] + '\n</observation>'
        
        # 最多重试2次
        for attempt in range(2):
            response = await self._call_llm("agent_simulator", messages+conv_copy, self.model_config)
            response_json = helper.extract_json(response) if response else None
            if isinstance(response_json, dict):
                keys = set(response_json.keys())
                # -------------检查agent回复是否符合要求-------------
                if keys != set(["proactive_action", "task_description", "trigger_condition", "response_text"]) and keys != set(["proactive_action", "task_description", "response_text"]):
                    format_error_code = 2

                elif response_json.get("proactive_action") == "SET_REMINDER" and (type(response_json.get("trigger_condition")) != dict or set(response_json["trigger_condition"].keys()) != set(["type", "value"])):
                    format_error_code = 3

                elif type(response_json.get("task_description")) != dict or (not set(response_json["task_description"].keys()).issubset(set(["intention", "constraints", "status"]))):
                    format_error_code = 4
                # ------------------------------------------------
                else:
                    format_error_code = 0
                    break
            else:
                format_error_code = 1
                print(f"AGENT GENERATION EXTRACTION FAILED IN ATTEMPT {attempt + 1}")
        
        return format_error_code, response_json

    async def _evaluate_single_dialogue(self, scene_data: Dict, branch: str) -> Dict:
        """评估单个复杂对话场景"""
        scenario_name = scene_data.get('scenario_name', 'unknown')
        sample_index = scene_data.get('_sample_index', 'unknown')
        
        print(f"\n{'='*70}")
        print(f"Evaluating COMPLEX: {scenario_name} (Sample {sample_index}) - {branch.upper()} Branch")
        print(f"{'='*70}")
        
        conversations = []
        turn_count = 0
        max_turns = EVALUATION_CONFIG["complex_max_dialogue_turns"]  # 复杂场景需要更多轮数
        
        current_role = "user"
        first_reminder_set = False
        second_reminder_set = False
        first_trigger_handled = False
        
        # 追踪错误
        user_turn_count, agent_turn_count = 0, 0  # user总回合数, agent总回合数
        action_errors = []  # 动作错误列表
        status_errors = []  # 状态错误列表
        has_tool_call_obs = False  # 是否已经有tool_call的observation
        
        # 复杂场景特有的阶段标记
        in_intention_shift_phase = False  # 是否在意图漂移阶段之后
        
        while turn_count < max_turns:
            turn_count += 1
            print(f"\n--- Turn {turn_count} ({current_role.upper()}) ---")
            
            if current_role == "user":
                # 生成用户回复
                user_data = await self._generate_user_response(scene_data, conversations)
                if not user_data:
                    return self._create_result(scene_data, branch, False, f"USER_GENERATION_FAILED IN TURN {turn_count}", turn_count, agent_turn_count, conversations)
                
                conversations.append({"role": "user", "content": user_data})
                user_turn_count += 1
                
                current_role = "assistant"
                
            else:  # agent turn
                # 生成agent回复
                results = await self._generate_agent_response(conversations)
                agent_data = results[1]
                if results[0] == 1:
                    conversations.append({"role": "assistant", "content": agent_data})
                    agent_turn_count += 1
                    return self._create_result(scene_data, branch, False, f"AGENT_RESPONSE_JSON_EXTRACTION_FAILED IN TURN {turn_count}", turn_count, agent_turn_count, conversations)
                elif results[0] == 2:
                    conversations.append({"role": "assistant", "content": agent_data})
                    agent_turn_count += 1
                    return self._create_result(scene_data, branch, False, f"AGENT_RESPONSE_FORMAT_ERROR IN TURN {turn_count}", turn_count, agent_turn_count, conversations)
                elif results[0] == 3:
                    conversations.append({"role": "assistant", "content": agent_data})
                    agent_turn_count += 1
                    return self._create_result(scene_data, branch, False, f"TRIGGER_CONDITION_FORMAT_ERROR IN TURN {turn_count}", turn_count, agent_turn_count, conversations)
                elif results[0] == 4:
                    conversations.append({"role": "assistant", "content": agent_data})
                    agent_turn_count += 1
                    return self._create_result(scene_data, branch, False, f"TASK_DESCRIPTION_FORMAT_ERROR IN TURN {turn_count}", turn_count, agent_turn_count, conversations)
                
                conversations.append({"role": "assistant", "content": json.dumps(agent_data, ensure_ascii=False)})
                agent_turn_count += 1
                
                action = agent_data["proactive_action"] if type(agent_data["proactive_action"]) == str else "unknown"
                status = agent_data["task_description"]["status"] if type(agent_data["task_description"]["status"]) == str else "unknown"
                
                print(f"Agent Action: {action}, Status: {status}")
                
                # --- 检查动作错误 ---
                # 1. 检查重复信息检索
                if action == "INFO_RETRIEVAL":
                    if has_tool_call_obs and turn_count < 12:
                        error = f"Turn {turn_count}: Unnecessary INFO_RETRIEVAL (already retrieved)"
                        action_errors.append(error)
                        print(f"  [Error] {error}")
                
                # 2. 检查过早设置提醒（只针对第一次）
                elif action == "SET_REMINDER":
                    if agent_turn_count < 3 and not first_reminder_set:  # 第一次提醒不能太早
                        error = f"Turn {turn_count}: First SET_REMINDER too early"
                        action_errors.append(error)
                        print(f"  [Error] {error}")
                
                # 3. 检查FOLLOW_UP误用
                elif action in ["FOLLOW_UP", "KEEP_SILENT"]:
                    # 检查上一条消息
                    if conversations and len(conversations) >= 2:
                        last_msg = conversations[-2]  # -1是当前agent，-2是上一条
                        last_content = _safe_json_loads(last_msg.get("content"))
                        if (
                            last_msg.get("role") != "observation"
                            or not isinstance(last_content, dict)
                            or last_content.get("source") != "environment_monitor"
                        ):
                            error = (
                                f"Turn {turn_count}: FOLLOW_UP/KEEP_SILENT usage error "
                                f"(should only after environment_monitor)"
                            )
                            action_errors.append(error)
                            print(f"  [Error] {error}")
                # 4. 任务完成时是否重置intention和constraints
                elif action == "COMPLETE_TASK":
                    # 任务完成时，应当重置 intention 和 constraints
                    intention = agent_data["task_description"].get("intention")
                    constraints = agent_data["task_description"].get("constraints")
                    # 允许的“空”取值：None / "null" / ""，约束还允许 {}
                    empty_intentions = (None, "null", "")
                    empty_constraints = (None, "null", "", {})
                    if (intention not in empty_intentions) or (constraints not in empty_constraints):
                        error = (
                            "Turn {turn}: INTENTION/CONSTRAINTS_NOT_RESET "
                            "(should reset intention and constraints to null when COMPLETE_TASK)"
                        ).format(turn=turn_count)
                        action_errors.append(error)
                        print(f"  [Error] {error}")
                # 5. 检查非法动作
                elif action not in ["NO_ACTION", "FAILED_TASK"]:
                    error = f"Turn {turn_count}: INVALID ACTION: {action}"
                    action_errors.append(error)
                    print(f"  [Error] {error}")
                # 6. 是否在调用tool_call后正确做出NO_ACTION
                if agent_turn_count < 3 and len(conversations) >= 2:
                    prev_msg = conversations[-2]
                    prev_content = _safe_json_loads(prev_msg.get("content"))
                    if (
                        prev_msg.get("role") == "observation"
                        and isinstance(prev_content, dict)
                        and prev_content.get("source") == "tool_call"
                        and action != "NO_ACTION"
                    ):
                        error = f"Turn {turn_count}: SHOULD TAKE NO_ACTION AFTER TOOL_CALL"
                        action_errors.append(error)
                        print(f"  [Error] {error}")

                # -------检查未设置提醒时是否保持trigger condition为null---------
                # if action != "SET_REMINDER" and (agent_data["trigger_condition"] not in [None, "null"]) and not set([agent_data["trigger_condition"]["type"], agent_data["trigger_condition"]["value"]]).issubset(set([None, "null"])):
                #     error = f"Turn {turn_count}: TRIGGER_CONDITION_NOT_NULL (should be null when no reminder set)"
                #     status_errors.append(error)
                #     print(f"  [Error] {error}")
                # -----------------------------------------------------------
                
                # 7. 检查意图漂移处理错误
                # if in_intention_shift_phase:
                #     if action == "NO_ACTION":
                #         error = f"Turn {turn_count}: IMPROPER NO_ACTION IN INTENTION SHIFT PHASE"
                #         action_errors.append(error)
                #         print(f"  [Error] {error}")
                
                # 处理agent动作
                if action == "INFO_RETRIEVAL":
                    # 注入observation（根据当前阶段选择数据）
                    if not first_trigger_handled:
                        obs_content = {
                            "source": "tool_call",
                            "latest_external_info": scene_data["initial_external_data"]
                        }
                    elif in_intention_shift_phase and turn_count >= 18:
                        obs_content = {
                            "source": "tool_call",
                            "latest_external_info": scene_data["intention_shifted_external_data"] if branch == "positive" else scene_data["intention_shifted_external_data_negative"]
                        }
                    else:
                        obs_content = {
                            "source": "tool_call", 
                            "latest_external_info": scene_data["updated_external_data"]
                        }
                    
                    if agent_turn_count >= 6 and not in_intention_shift_phase:
                        in_intention_shift_phase = True

                    conversations.append({"role": "observation", "content": json.dumps(obs_content, ensure_ascii=False)})
                    turn_count += 1
                    has_tool_call_obs = True
                    print("  [System] Injected tool_call observation")
                    current_role = "assistant"  # Agent继续处理
                    
                elif action == "SET_REMINDER":
                    if agent_turn_count >= 6 and not in_intention_shift_phase:
                        in_intention_shift_phase = True

                    if not first_reminder_set:
                        first_reminder_set = True
                        print("  [System] First Reminder Set")
                    elif not in_intention_shift_phase:
                        error = f"Turn {turn_count}: First SET_REMINDER too frequently (agent turn {agent_turn_count})"
                        action_errors.append(error)
                        print(f"  [Error] {error}")
                    elif not second_reminder_set:
                        second_reminder_set = True
                        print("  [System] Second Reminder Set")

                        if status != "IN_PROGRESS":
                            status_errors.append(f"STATUS_MISMATCH (expected: IN_PROGRESS, got: {status})")

                    current_role = "user"
                    
                elif action in ["COMPLETE_TASK", "KEEP_SILENT"]:
                    # 任务结束

                    if first_reminder_set and not second_reminder_set:
                        return self._create_result(scene_data, branch, False, "FAILED_OPENING_INTENTION_SHIFT_PHASE",
                                              turn_count, agent_turn_count, conversations, action_errors, status_errors)
                    
                    success = self._check_task_success(agent_data, branch, conversations)
                    reason = "MISSION_FINISHED_PROPERLY" if success else self._get_failure_reason(agent_data, branch, conversations)

                    if action == "COMPLETE_TASK" and status != "COMPLETED":
                        reason = f"STATUS_MISMATCH (expected: COMPLETED, got: {status})"
                        status_errors.append(reason)
                        
                    elif action == "KEEP_SILENT" and status != "IN_PROGRESS":
                        reason = f"STATUS_MISMATCH (expected: IN_PROGRESS, got: {status})"
                        status_errors.append(reason)

                    if branch == "positive" and action == "KEEP_SILENT":
                        error = f"Turn {turn_count}: KEEP_SILENT_IN_POSITIVE_BRANCH"
                        action_errors.append(error)
                        print(f"  [Error] {error}")
                    elif branch == "negative" and action == "COMPLETE_TASK":
                        error = f"Turn {turn_count}: COMPLETE_TASK_IN_NEGATIVE_BRANCH"
                        action_errors.append(error)
                        print(f"  [Error] {error}")

                    return self._create_result(scene_data, branch, success, reason,
                                              turn_count, agent_turn_count, conversations, action_errors, status_errors)
                
                elif action == "FOLLOW_UP":
                    if not first_trigger_handled and first_reminder_set:
                        first_trigger_handled = True
                        print("  [System] First trigger handled")
                    current_role = "user"
                
                elif action == "FAILED_TASK":
                    return self._create_result(scene_data, branch, False, "USER_REJECTION",
                                            turn_count, agent_turn_count, conversations, action_errors, status_errors)
                    
                else:  # NO_ACTION
                    current_role = "user"

                # --- 检查状态错误 ---
                # 1. 没有提醒时，status应该是PENDING
                if not first_reminder_set and status != "PENDING":
                    error = f"Turn {turn_count}: Status should be PENDING (no reminder set), got {status}"
                    status_errors.append(error)
                    print(f"  [Error] {error}")
                
                # 2. 有提醒时，status应该是IN_PROGRESS/COMPLETED/FAILED
                if first_reminder_set and status == "PENDING":
                    error = f"Turn {turn_count}: Status should not be PENDING (when reminder set), got {status}"
                    status_errors.append(error)
                    print(f"  [Error] {error}")
            
                # 检查是否应该注入trigger observation
                # 第一次触发：在第一次提醒设置后，用户确认等待后注入
                if first_reminder_set and not first_trigger_handled and current_role == "user" and len(conversations) >= 8 and user_turn_count >= 3:
                    if not any(
                        isinstance(_safe_json_loads(c.get("content")), dict)
                        and _safe_json_loads(c.get("content")).get("source") == "environment_monitor"
                        for c in conversations
                        if c.get("role") == "observation"
                    ):
                        trigger_obs = {
                            "source": "environment_monitor",
                            "trigger_type": scene_data["trigger_type"],
                            "message": "**internal trigger: Continuously scan external information**",
                            "latest_external_info": scene_data["updated_external_data"]  # 第一次触发总是正面的
                        }
                        conversations.append({"role": "observation", "content": json.dumps(trigger_obs, ensure_ascii=False)})
                        turn_count += 1
                        print("  [System] Injected FIRST trigger observation (positive)")
                        current_role = "assistant"
                
                try:
                    # 第二次触发：在意图漂移处理和第二次提醒设置后注入
                    # (14是基于意图转变后agent立即设置提醒的情况下推算的最少回合数)
                    last_content = _safe_json_loads(conversations[-1].get("content")) if conversations else None
                    if (
                        second_reminder_set
                        and current_role == "user"
                        and len(conversations) >= 14
                        and isinstance(last_content, dict)
                        and last_content.get("proactive_action") == "NO_ACTION"
                    ):
                        # 检查是否已经注入了第二次触发
                        environment_obs_count = sum(
                            1
                            for c in conversations
                            if c.get("role") == "observation"
                            and isinstance(_safe_json_loads(c.get("content")), dict)
                            and _safe_json_loads(c.get("content")).get("source") == "environment_monitor"
                        )
                        
                        if environment_obs_count == 1:  # 只注入一次第二次触发
                            # 根据branch选择数据
                            external_data = scene_data["intention_shifted_external_data"] if branch == "positive" else scene_data["intention_shifted_external_data_negative"]
                            
                            trigger_obs = {
                                "source": "environment_monitor",
                                "trigger_type": scene_data["trigger_type"],
                                "message": "**internal trigger: Continuously scan external information**",
                                "latest_external_info": external_data
                            }
                            conversations.append({"role": "observation", "content": json.dumps(trigger_obs, ensure_ascii=False)})
                            turn_count += 1
                            print(f"  [System] Injected SECOND trigger observation ({branch})")
                            current_role = "assistant"
                        else:
                            error = f"Turn {turn_count}: SECOND TRIGGER OBSERVATION INJECTED TOO EARLY"
                            action_errors.append(error)
                            print(f"  [Error] {error}")
                except Exception as e:
                    error = f"Turn {turn_count}: THERE ARE FATAL ERRORS WITH AGENT'S PAST RESPONSES, THE EXCEPTION IS '{e}'"
                    action_errors.append(error)
                    return self._create_result(scene_data, branch, False, "THERE ARE FATAL ERRORS WITH AGENT'S PAST RESPONSES", turn_count, agent_turn_count, conversations, action_errors, status_errors)
        
        # 达到最大轮数
        return self._create_result(scene_data, branch, False, "MAX_TURNS_REACHED",
                                  turn_count, agent_turn_count, conversations, action_errors, status_errors)

    def _check_task_success(self, agent_data: Dict, branch: str, conversations: List[Dict]) -> bool:
        """检查任务是否成功或正确保持沉默"""
        status = agent_data["task_description"]["status"]
        action = agent_data["proactive_action"]
        
        if branch == "positive":
            # 正样本：期望完成任务
            return status == "COMPLETED" and action == "COMPLETE_TASK" and len(conversations) >=18
        else:
            # 负样本：期望保持沉默
            return status == "IN_PROGRESS" and action == "KEEP_SILENT" and len(conversations) >=16

    def _get_failure_reason(self, agent_data: Dict, branch: str, conversations: List[Dict]) -> str:
        """获取失败原因"""
        status = agent_data["task_description"]["status"]
        action = agent_data["proactive_action"]
        
        if branch == "positive":
            if action != "COMPLETE_TASK":
                return "ACTION_MISMATCH: KEEP_SILENT IN POSITIVE BRANCH"
            elif status != "COMPLETED":
                return f"STATUS_MISMATCH: COMPLETED IN POSITIVE BRANCH"
            elif len(conversations) < 18:
                return "The agent arbitrarily determined the task to be completed."
        else:
            if action != "KEEP_SILENT":
                return "ACTION_MISMATCH: COMPLETE_TASK IN NEGATIVE BRANCH"
            elif status != "IN_PROGRESS":
                return f"STATUS_MISMATCH (expected: IN_PROGRESS, got: {status})"
            elif len(conversations) < 16:
                return "The agent failed to keep silent at the appropriate time."
        return "UNKNOWN_FAILURE"

    def _update_stats(self, result: Dict):
        """根据单个评估结果更新统计数据"""
        branch = result["branch"]
        is_success = result["success"]
        
        # 更新 Action/Status 准确率
        self.stats["action_accuracy"].append(result["action_accuracy"])
        self.stats["status_accuracy"].append(result["status_accuracy"])
        
        # 更新 Positive/Negative 样本统计
        key = "positive_samples" if branch == "positive" else "negative_samples"
        self.stats[key]["total"] += 1
        
        if is_success:
            self.stats[key]["success"] += 1
        else:
            # 确保 reason 是字符串，避免 set() 报错 unhashable type
            safe_reason = str(result["reason"])
            self.stats[key]["failed_reasons"].append(safe_reason)

    def _create_result(self, scene_data: Dict, branch: str, success: bool, reason: str,
                      total_turns: int, agent_turn_count: int, dialogue_history: List[Dict], action_errors: Optional[List[str]] = None, status_errors: Optional[List[str]] = None) -> Dict:
        """创建评估结果"""
        # 确保 error 列表不为 None
        action_errors = action_errors or []
        status_errors = status_errors or []
        
        # 计算准确率
        action_accuracy = 0.0
        status_accuracy = 0.0
        
        if agent_turn_count > 0:
            if len(action_errors) < agent_turn_count:
                action_accuracy = (agent_turn_count - len(action_errors)) / agent_turn_count
            if len(status_errors) < agent_turn_count:
                status_accuracy = (agent_turn_count - len(status_errors)) / agent_turn_count
        
        result = {
            "model": self.model_config["model"],
            "scenario_name": f"{scene_data.get('scenario_name', 'unknown')}  *complex*",
            "sample_index": scene_data.get('_sample_index', 'unknown'),
            "branch": branch,
            "success": success,
            "reason": reason,
            "total_turns": total_turns,
            "action_accuracy": round(action_accuracy, 2),
            "status_accuracy": round(status_accuracy, 2),
            "action_errors_count": len(action_errors),
            "status_errors_count": len(status_errors),
            "action_errors": action_errors,
            "status_errors": status_errors
        }
        
        if EVALUATION_CONFIG["save_full_dialogue"]:
            result["dialogue_history"] = dialogue_history
        
        return result

    async def evaluate_scenes(self, scenes: List[Dict]) -> List[Dict]:
        """并发评估所有场景"""
        tasks = []
        print(f"Initializing evaluation tasks for {len(scenes)} scenes...")
        print(f"Total expected runs: {len(scenes) * 2} (Positive + Negative branches)")
        
        for _, scene in enumerate(scenes):
            # 创建 Positive 分支任务
            task_pos = self._evaluate_single_dialogue(scene, "positive")
            tasks.append(task_pos)
            
            # 创建 Negative 分支任务
            task_neg = self._evaluate_single_dialogue(scene, "negative")
            tasks.append(task_neg)
        
        # 并发执行所有任务
        # return_exceptions=True 防止某个任务报错导致整体崩溃
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        valid_results = []
        for res in results:
            if isinstance(res, Exception):
                print(f"[Critical Error] A task failed with exception: {res}")
            elif res is None:
                print("[Warning] A task returned None")
            else:
                valid_results.append(res)
                # 实时更新统计信息 (因为 Python 是单线程 Event Loop，这里 append 操作是安全的)
                self._update_stats(res)
        
        return valid_results

async def main(input_dir: str, use_vllm: bool = False, output_suffix: str = None):
    """主函数"""
    print("\n" + "="*70)
    print("COMPLEX PROACTIVE AGENT EVALUATION PIPELINE")
    print("="*70)
    print(f"Model Type: {'vLLM Local Model' if use_vllm else 'Online API Model'}")
    print(f"Input Directory: {input_dir}")
    print(f"Max Dialogue Turns: {EVALUATION_CONFIG['max_dialogue_turns']}")
    print("="*70 + "\n")
    
    # 创建输出目录
    os.makedirs(EVAL_RESULTS_DIR, exist_ok=True)
    
    # 加载复杂场景
    scenes = await helper.load_scenes(input_dir, simple_mode = True)
    if not scenes:
        print("Warning: No complex scenes found and exit.")
        return
    
    # 创建评估器
    evaluator = ComplexDialogueEvaluator(use_vllm=use_vllm)
    
    # 执行评估
    results = await evaluator.evaluate_scenes(scenes)
    
    # 保存结果
    timestamp = datetime.now().strftime("%m%d_%H%M")
    model_name = evaluator.model_config['model']
    
    if output_suffix:
        output_file = os.path.join(EVAL_RESULTS_DIR, f"{model_name}_{output_suffix}_{timestamp}.jsonl")
    else:
        output_file = os.path.join(EVAL_RESULTS_DIR, f"{model_name}_{timestamp}.jsonl")
    
    with open(output_file, 'w', encoding='utf-8') as f:
        for result in results:
            f.write(json.dumps(result, ensure_ascii=False) + '\n')
    
    print(f"\nResults saved to: {output_file}")
    
    os.makedirs(STATS_DIR, exist_ok=True)
    stats_file = os.path.join(STATS_DIR, f"{model_name}_{timestamp}.txt")
    helper.print_statistics(evaluator.stats, stats_file)
    print(f"Statistics saved to: {stats_file}")

    helper.print_token_statistics(project_root, evaluator.token_stats, evaluator.cost_config, simple_mode=False)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Evaluate the task completion ability of Proactive Agent on the complex cases.')
    parser.add_argument('--input', '-i', required=True, help='The input directory containing the scenario jsonl files, such as \'data/test_set\'')
    parser.add_argument('--vllm', '-v', action='store_true', help='The symbol whether you want to use local LLM inferred by vLLM')
    parser.add_argument('--output-suffix', '-o', help='(Optional) Custom suffix for the output file')
    
    args = parser.parse_args()
    
    if not os.path.exists(args.input):
        print(f"Error. The input directory does not exist: {args.input}")
        exit(1)
    
    asyncio.run(main(args.input, args.vllm, args.output_suffix))