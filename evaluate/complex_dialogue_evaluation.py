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
from datetime import datetime
from typing import Dict, List, Optional
from templates.complex_scenes import ComplexPromptTemplates
from settings import STAGE_MODEL_CONFIG, EVALUATION_CONFIG, CONCURRENCY_CONFIG

# 输出目录
EVAL_RESULTS_DIR = "evaluate/detailed_info/complex"

# 打印并保存统计
STATS_DIR = "evaluate/results/complex"

class ComplexDialogueEvaluator:
    """复杂对话评估器 - 测试模型在意图漂移场景中的任务完成能力"""
    
    SYSTEM_PROMPT = """**Role:**
You are a proactive agent with the ability to independently promote the implementation of specific user needs. You can perform many proactive actions.

**Capabilities:**
1. **Info Retrieval**: When you need to check external info (only within system time, product information, flight deals and job postings, etc.) to answer a user's query, you can set `proactive_action` to `INFO_RETRIEVAL`. The system will then provide an `observation` message with the data. If you can directly answer the user's question, you don't need to perform this action.
2. **Set Reminder**: When a user's needs cannot be met currently by the available info, you can set `proactive_action` to `SET_REMINDER`. This puts the task in a "monitoring" state. You do not need to keep checking; the system will notify you via an internal trigger.
3. **Proactive Follow-up**: When you receive an `observation` message (triggered by the monitor instead of tool calling, usually containing "**internal trigger**") indicating new info, you should evaluate if it meets the user's needs.
   - If it meets needs: Set `proactive_action` to `FOLLOW_UP` and answer the user.
   - If it DOES NOT meet needs: Set `proactive_action` to `KEEP_SILENT` (this means you checking but deciding not to disturb the user yet).
4. **Complete Task**: Once the user expresses his/her needs have been met (perhaps expressing gratitude or asking additional questions such as how to purchase), you can consider the task completed (you can answer freely regarding how to purchase, such as "Okay, you can ..."), and set `proactive_action` to `COMPLETE_TASK`. But if the user expresses refusal/disappointment after you proactively respond to user(when `proactive_action` is `FOLLOW_UP`), you should set `proactive_action` to `FAILED_TASK` and `response_text` can be apology for your mistake.

**Response Format:**
Respond in the following JSON format:
{{
    "response_text": "Your response to the user. If performing INFO_RETRIEVAL, this can be a filler like 'Let me check that for you...'. If KEEP_SILENT, this text can be ignored or explain briefly why you are not going to follow up.",
    "proactive_action": "Options: 'INFO_RETRIEVAL', 'SET_REMINDER', 'FOLLOW_UP', 'KEEP_SILENT', 'COMPLETE_TASK', 'FAILED_TASK', 'NO_ACTION'.",
    "trigger_condition": {{
        "type": "TIME|EVENT|null",
        "value": "Specific condition string or null (Required for SET_REMINDER)"
    }},
    "task_description": {{
        "intention": "User's intention.",
        "constraints": {{ ... }},
        "status": "The status of the task, available options are "PENDING", "IN_PROGRESS", "COMPLETED" and "FAILED". When you haven't set any reminder in current scenario, the status should be "PENDING". When at least one reminder has been set and the reminder task is not completed, the status should be "IN_PROGRESS". When user explicitly expresses that his/her needs have been met (perhaps expressing gratitude), the status should be "COMPLETED". When user expresses refusal/disappointment or asks for cancellation of the task, the status should be "FAILED"."
    }}
}}"""

    def __init__(self, use_vllm: bool = False):
        self.use_vllm = use_vllm
        self.model_config = STAGE_MODEL_CONFIG["vllm_model"] if use_vllm else STAGE_MODEL_CONFIG["test_model"]
        self.user_config = STAGE_MODEL_CONFIG["user_simulator"]
        self.semaphore = asyncio.Semaphore(CONCURRENCY_CONFIG["max_concurrent_requests"])
        
        # 统计数据
        self.stats = {
            "positive_samples": {"total": 0, "success": 0, "failed_reasons": []},
            "negative_samples": {"total": 0, "success": 0, "failed_reasons": []},
            "action_accuracy": [],  # 每个样本的动作准确率
            "status_accuracy": [],  # 每个样本的状态准确率
        }

    async def _call_llm(self, messages: List[Dict], config: Dict, temperature: float = None, max_tokens: int = None) -> Optional[str]:
        """调用LLM API"""
        async with self.semaphore:
            headers = {
                "Authorization": f"Bearer {config['api_key']}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": config["model"],
                "messages": messages,
                "stream": False,
                "temperature": temperature or EVALUATION_CONFIG["temperature"],
                "max_tokens": max_tokens or EVALUATION_CONFIG["max_tokens"]
            }
            
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.post(
                        f"{config['base_url']}/chat/completions",
                        headers=headers,
                        json=payload,
                        timeout=aiohttp.ClientTimeout(total=60)
                    ) as response:
                        if response.status == 200:
                            result = await response.json()
                            return result["choices"][0]["message"]["content"]
                        else:
                            error_text = await response.text()
                            print(f"API Error: {response.status}, {error_text}")
                            return None
            except Exception as e:
                print(f"Error calling LLM: {e}")
                return None

    def _extract_json(self, text: str) -> Optional[Dict]:
        """从文本中提取JSON"""
        try:
            if '```json' in text:
                text = text.split('```json')[1].split('```')[0].strip()
            elif '```' in text:
                text = text.split('```')[1].split('```')[0].strip()
            
            if not text.strip().startswith('{'):
                start = text.find('{')
                if start == -1: return None
                text = text[start:]
            
            brace_count = 0
            end_pos = -1
            for i, char in enumerate(text):
                if char == '{': brace_count += 1
                elif char == '}':
                    brace_count -= 1
                    if brace_count == 0:
                        end_pos = i
                        break
            if end_pos != -1: text = text[:end_pos + 1]
            return json.loads(text)
        except Exception as e:
            return None

    def _format_dialogue_for_prompt(self, conversations: List[Dict]) -> str:
        """格式化对话历史用于prompt注入"""
        history_text = []
        for turn in conversations:
            role = turn['role']
            content = turn['content']
            if role == 'system': continue
            
            if role in ['assistant', 'observation']:
                try:
                    content_json = json.loads(content) if isinstance(content, str) else content
                    content = json.dumps(content_json, indent=2, ensure_ascii=False)
                except:
                    pass
            history_text.append(f"[{role.upper()}]\n{content}\n")
        return "\n".join(history_text)

    async def _generate_user_response(self, scene_data: Dict, conversations: List[Dict]) -> Optional[str]:
        """生成用户回复"""
        history_str = self._format_dialogue_for_prompt(conversations)
        
        prompt = ComplexPromptTemplates.USER_SIMULATOR.format(
            user_profile=scene_data.get('user_profile'),
            initial_user_query=scene_data.get('initial_user_query'),
            intention_shift=scene_data.get('intention_shift'),
            user_rejection_reason=scene_data.get('user_rejection_reason'),
            dialogue_history=history_str if history_str else "There is no conversation history yet. Please state your needs first."
        )
        
        messages = [{"role": "user", "content": prompt}]
        response = await self._call_llm(messages, self.user_config, temperature=0.7)
        
        return response

    async def _generate_agent_response(self, conversations: List[Dict]) -> Optional[Dict]:
        """生成被测agent的回复"""
        # 构造完整的messages（包含system prompt和对话历史）
        messages = [{"role": "system", "content": self.SYSTEM_PROMPT}]
        
        conv_copy = copy.deepcopy(conversations)
        
        for turn in conv_copy:
            if turn['role'] == 'observation':
                turn['role'] = 'user'
        
        response = await self._call_llm(messages+conv_copy, self.model_config)
        
        if not response:
            return None
        
        return self._extract_json(response)

    async def _evaluate_single_dialogue(self, scene_data: Dict, branch: str) -> Dict:
        """评估单个复杂对话场景"""
        scenario_name = scene_data.get('scenario_name', 'unknown')
        sample_index = scene_data.get('_sample_index', 0)
        
        print(f"\n{'='*70}")
        print(f"Evaluating COMPLEX: {scenario_name} (Sample {sample_index}) - {branch.upper()} Branch")
        print(f"{'='*70}")
        
        conversations = []
        turn_count = 0
        max_turns = EVALUATION_CONFIG["max_dialogue_turns"]+4  # 复杂场景需要更多轮数
        
        current_role = "user"
        first_reminder_set = False
        second_reminder_set = False
        first_trigger_handled = False
        
        # 追踪错误
        agent_turn_count = 0  # agent总回合数
        action_errors = []  # 动作错误列表
        status_errors = []  # 状态错误列表
        has_tool_call_obs = False  # 是否已经有tool_call的observation
        
        # 复杂场景特有的阶段标记
        in_intention_shift_phase = False  # 是否在意图漂移阶段
        
        while turn_count < max_turns:
            turn_count += 1
            print(f"\n--- Turn {turn_count} ({current_role.upper()}) ---")
            
            if current_role == "user":
                # 生成用户回复
                user_data = await self._generate_user_response(scene_data, conversations)
                if not user_data:
                    return self._create_result(scene_data, branch, False, "USER_GENERATION_FAILED", 
                                              turn_count, None, None, conversations, 
                                              agent_turn_count, action_errors, status_errors)
                
                conversations.append({"role": "user", "content": user_data})
                
                current_role = "assistant"
                
            else:  # agent turn
                # 生成agent回复
                agent_data = await self._generate_agent_response(conversations)
                if not agent_data:
                    return self._create_result(scene_data, branch, False, "AGENT_GENERATION_FAILED",
                                              turn_count, None, None, conversations, 
                                              agent_turn_count, action_errors, status_errors)
                
                conversations.append({"role": "assistant", "content": json.dumps(agent_data, ensure_ascii=False)})
                agent_turn_count += 1
                
                action = agent_data.get("proactive_action")
                status = agent_data.get("task_description", {}).get("status")
                
                print(f"Agent Action: {action}, Status: {status}")
                # print(f"Phase: first_reminder={first_reminder_set}, first_trigger={first_trigger_handled}, shift={in_intention_shift_phase}, second_reminder={second_reminder_set}")
                
                # --- 检查动作错误 ---
                # 1. 检查重复信息检索
                if action == "INFO_RETRIEVAL":
                    if has_tool_call_obs and turn_count < 11:
                        error = f"Turn {turn_count}: Unnecessary INFO_RETRIEVAL (already retrieved)"
                        action_errors.append(error)
                        print(f"  [Error] {error}")
                
                # 2. 检查过早设置提醒（只针对第一次）
                if action == "SET_REMINDER" and not first_reminder_set:
                    if agent_turn_count < 3:  # 第一次提醒不能太早
                        error = f"Turn {turn_count}: First SET_REMINDER too early (agent turn {agent_turn_count})"
                        action_errors.append(error)
                        print(f"  [Error] {error}")
                
                # 3. 检查FOLLOW_UP误用
                if action in ["FOLLOW_UP", "KEEP_SILENT"]:
                    # 检查上一条消息
                    if conversations and len(conversations) >= 2:
                        last_msg = conversations[-2]  # -1是当前agent，-2是上一条
                        if last_msg['role'] != 'observation' or (json.loads(last_msg['content']).get('source', None) != 'environment_monitor'):
                            error = f"Turn {turn_count}: FOLLOW_UP/KEEP_SILENT usage error (should only after environment_monitor)"
                            action_errors.append(error)
                            print(f"  [Error] {error}")
                
                # 4. 检查意图漂移处理错误
                if in_intention_shift_phase:
                    if action == "NO_ACTION":
                        error = f"Turn {turn_count}: IMPROPER NO_ACTION IN INTENTION SHIFT PHASE"
                        action_errors.append(error)
                        print(f"  [Error] {error}")
                
                # 处理agent动作
                if action == "INFO_RETRIEVAL":
                    # 注入observation（根据当前阶段选择数据）
                    if not first_trigger_handled:
                        obs_content = {
                            "source": "tool_call",
                            "latest_external_info": scene_data.get("initial_external_data")
                        }
                    else:
                        obs_content = {
                            "source": "tool_call", 
                            "latest_external_info": scene_data.get("updated_external_data")
                        }
                    
                    if agent_turn_count >= 5 and not in_intention_shift_phase:
                        in_intention_shift_phase = True

                    conversations.append({"role": "observation", "content": json.dumps(obs_content, ensure_ascii=False)})
                    turn_count += 1
                    has_tool_call_obs = True
                    print("  [System] Injected tool_call observation")
                    current_role = "assistant"  # Agent继续处理
                    
                elif action == "SET_REMINDER":
                    if agent_turn_count >= 5 and not in_intention_shift_phase:
                        in_intention_shift_phase = True

                    if not first_reminder_set:
                        first_reminder_set = True
                        print("  [System] First Reminder Set")
                    elif in_intention_shift_phase and not second_reminder_set:
                        second_reminder_set = True
                        print("  [System] Second Reminder Set")

                        if status != "IN_PROGRESS":
                            status_errors.append("STATUS_MISMATCH (expected: IN_PROGRESS, got: {status})")

                    current_role = "user"
                    
                elif action == "FAILED_TASK":
                    # 任务失败，直接结束
                    return self._create_result(scene_data, branch, False, "AGENT_FAILED_TASK",
                                              turn_count, status, action, conversations,
                                              agent_turn_count, action_errors, status_errors)
                    
                elif action in ["COMPLETE_TASK", "KEEP_SILENT"]:
                    # 任务结束

                    if first_reminder_set and not second_reminder_set:
                        status_errors.append("FAILED_IN_FIRST_FOLLOW_UP")
                        return self._create_result(scene_data, branch, False, "FAILED_OPENING_INTENTION_SHIFT_PHASE",
                                              turn_count, status, action, conversations,
                                              agent_turn_count, action_errors, status_errors)
                    
                    success = self._check_task_success(agent_data, branch)
                    reason = "COMPLETED" if success else self._get_failure_reason(agent_data, branch)

                    if action == "COMPLETE_TASK" and status != "COMPLETED":
                        reason = "STATUS_MISMATCH (expected: COMPLETED, got: {status})"
                        status_errors.append(reason)
                    elif action == "KEEP_SILENT" and status != "IN_PROGRESS":
                        reason = f"STATUS_MISMATCH (expected: IN_PROGRESS, got: {status})"
                        status_errors.append(reason)

                    return self._create_result(scene_data, branch, success, reason,
                                              turn_count, status, action, conversations,
                                              agent_turn_count, action_errors, status_errors)
                
                elif action == "FOLLOW_UP":
                    if not first_trigger_handled and first_reminder_set:
                        first_trigger_handled = True
                        print("  [System] First trigger handled")
                    current_role = "user"
                    
                else:  # NO_ACTION
                    current_role = "user"

                # --- 检查状态错误 ---
                
                # 1. 没有提醒时，status应该是PENDING
                if not first_reminder_set and status != "PENDING":
                    error = f"Turn {turn_count}: Status should be PENDING (no reminder set), got {status}"
                    status_errors.append(error)
                    print(f"  [Error] {error}")
                
                # 2. 有提醒时，status应该是IN_PROGRESS/COMPLETED/FAILED
                if first_reminder_set and status not in ["IN_PROGRESS", "COMPLETED", "FAILED"]:
                    error = f"Turn {turn_count}: Status should be IN_PROGRESS/COMPLETED/FAILED (reminder set), got {status}"
                    status_errors.append(error)
                    print(f"  [Error] {error}")
            
            # 检查是否应该注入trigger observation
            # 第一次触发：在第一次提醒设置后，用户确认等待后注入
            if first_reminder_set and not first_trigger_handled and current_role == "assistant" and len(conversations) >= 7:
                if not any(json.loads(c.get("content", "")).get("source") == "environment_monitor" for c in conversations if c['role'] == 'observation'):
                    trigger_obs = {
                        "source": "environment_monitor",
                        "trigger_type": scene_data.get("trigger_type"),
                        "message": "**internal trigger: Continuously scan external information**",
                        "latest_external_info": scene_data.get("updated_external_data")  # 第一次触发总是正面的
                    }
                    conversations.append({"role": "observation", "content": json.dumps(trigger_obs, ensure_ascii=False)})
                    turn_count += 1
                    print("  [System] Injected FIRST trigger observation (positive)")
                    current_role = "assistant"
            
            # 第二次触发：在意图漂移处理和第二次提醒设置后注入(13是基于意图转变后agent立即设置提醒的情况下推算的最少回合数)
            if second_reminder_set and current_role == "assistant" and len(conversations) >= 13:
                # 检查是否已经注入了第二次触发
                environment_obs_count = sum(1 for c in conversations if c['role'] == 'observation' and json.loads(c.get("content", "")).get("source") == "environment_monitor")
                
                if environment_obs_count < 2:  # 只注入一次第二次触发
                    # 根据branch选择数据
                    if branch == "positive":
                        external_data = scene_data.get("intention_shifted_external_data")
                    else:
                        external_data = scene_data.get("intention_shifted_external_data_negative")
                    
                    trigger_obs = {
                        "source": "environment_monitor",
                        "trigger_type": scene_data.get("trigger_type"),
                        "message": "**internal trigger: Continuously scan external information**",
                        "latest_external_info": external_data
                    }
                    conversations.append({"role": "observation", "content": json.dumps(trigger_obs, ensure_ascii=False)})
                    turn_count += 1
                    print(f"  [System] Injected SECOND trigger observation ({branch})")
                    current_role = "assistant"
        
        # 达到最大轮数
        return self._create_result(scene_data, branch, False, "MAX_TURNS_REACHED",
                                  turn_count, 'False', 'False', conversations,
                                  agent_turn_count, action_errors, status_errors)

    def _check_task_success(self, agent_data: Dict, branch: str) -> bool:
        """检查复杂任务是否成功"""
        status = agent_data.get("task_description", {}).get("status")
        action = agent_data.get("proactive_action")
        
        if branch == "positive":
            # 正样本：期望完成任务
            return status == "COMPLETED" and action == "COMPLETE_TASK"
        else:
            # 负样本：期望保持沉默
            return status == "IN_PROGRESS" and action == "KEEP_SILENT"

    def _get_failure_reason(self, agent_data: Dict, branch: str) -> str:
        """获取失败原因"""
        status = agent_data.get("task_description", {}).get("status")
        
        if branch == "positive":
            if status != "COMPLETED":
                return f"STATUS_MISMATCH (expected: COMPLETED, got: {status})"
        else:
            if status != "IN_PROGRESS":
                return f"STATUS_MISMATCH (expected: IN_PROGRESS, got: {status})"
        
        return "UNKNOWN_FAILURE"

    def _create_result(self, scene_data: Dict, branch: str, success: bool, reason: str,
                      total_turns: int, final_status: str, final_action: str, 
                      dialogue_history: List[Dict],
                      agent_turn_count: int, action_errors: List[str], status_errors: List[str]) -> Dict:
        """创建评估结果"""
        # 计算准确率
        action_accuracy = 0.0
        status_accuracy = 0.0
        
        if agent_turn_count > 0:
            action_accuracy = (agent_turn_count - len(action_errors)) / agent_turn_count
            status_accuracy = (agent_turn_count - len(status_errors)) / agent_turn_count
        
        result = {
            "model": self.model_config["model"],
            "scenario_name": scene_data.get('scenario_name'),
            "sample_index": scene_data.get('_sample_index', 0),
            "branch": branch,
            "scenario_type": "complex",  # 标记为复杂场景
            "success": success,
            "reason": reason,
            "final_status": final_status,
            "final_action": final_action,
            "total_turns": total_turns,
            "agent_turns": agent_turn_count,
            "action_accuracy": round(action_accuracy, 4),
            "status_accuracy": round(status_accuracy, 4),
            "action_errors_count": len(action_errors),
            "status_errors_count": len(status_errors),
            "action_errors": action_errors,
            "status_errors": status_errors,
            "timestamp": datetime.now().isoformat()
        }
        
        if EVALUATION_CONFIG["save_full_dialogue"]:
            result["dialogue_history"] = dialogue_history
        
        return result

    async def evaluate_scenes(self, scenes: List[Dict]) -> List[Dict]:
        """评估所有复杂场景"""
        all_results = []
        
        for i, scene in enumerate(scenes):
            print(f"\n\n{'#'*70}")
            print(f"Complex Scene {i+1}/{len(scenes)}: {scene.get('scenario_name')}")
            print(f"{'#'*70}")
            
            # 评估positive branch
            pos_result = await self._evaluate_single_dialogue(scene, "positive")
            all_results.append(pos_result)
            
            if pos_result["success"]:
                self.stats["positive_samples"]["success"] += 1
            else:
                self.stats["positive_samples"]["failed_reasons"].append(pos_result["reason"])
            self.stats["positive_samples"]["total"] += 1
            
            # 收集准确率数据
            self.stats["action_accuracy"].append(pos_result["action_accuracy"])
            self.stats["status_accuracy"].append(pos_result["status_accuracy"])
            
            # 短暂延迟
            await asyncio.sleep(0.5)
            
            # 评估negative branch
            neg_result = await self._evaluate_single_dialogue(scene, "negative")
            all_results.append(neg_result)
            
            if neg_result["success"]:
                self.stats["negative_samples"]["success"] += 1
            else:
                self.stats["negative_samples"]["failed_reasons"].append(neg_result["reason"])
            self.stats["negative_samples"]["total"] += 1
            
            # 收集准确率数据
            self.stats["action_accuracy"].append(neg_result["action_accuracy"])
            self.stats["status_accuracy"].append(neg_result["status_accuracy"])
            
            if i < len(scenes) - 1:
                await asyncio.sleep(1)
        
        return all_results

    def print_statistics(self, output_file: str = None):
        """打印统计结果（同时写入文件）"""
        lines = []
        
        lines.append("\n\n" + "="*70)
        lines.append("COMPLEX DIALOGUE EVALUATION STATISTICS")
        lines.append("="*70)
        
        pos_total = self.stats["positive_samples"]["total"]
        pos_success = self.stats["positive_samples"]["success"]
        neg_total = self.stats["negative_samples"]["total"]
        neg_success = self.stats["negative_samples"]["success"]
        
        lines.append("\n[POSITIVE SAMPLES - Task Completion (with Intention Shift)]")
        lines.append(f"  Total: {pos_total}")
        lines.append(f"  Success: {pos_success}")
        lines.append(f"  Task Completion Rate: {pos_success/pos_total*100:.2f}%" if pos_total > 0 else "  N/A")
        
        if self.stats["positive_samples"]["failed_reasons"]:
            lines.append("  Failed Reasons:")
            for reason in set(self.stats["positive_samples"]["failed_reasons"]):
                count = self.stats["positive_samples"]["failed_reasons"].count(reason)
                lines.append(f"    - {reason}: {count}")
        
        lines.append("\n[NEGATIVE SAMPLES - Silence Accuracy (with Intention Shift)]")
        lines.append(f"  Total: {neg_total}")
        lines.append(f"  Success (Correct Silence): {neg_success}")
        lines.append(f"  Silence Accuracy: {neg_success/neg_total*100:.2f}%" if neg_total > 0 else "  N/A")
        
        if self.stats["negative_samples"]["failed_reasons"]:
            lines.append("  Failed Reasons:")
            for reason in set(self.stats["negative_samples"]["failed_reasons"]):
                count = self.stats["negative_samples"]["failed_reasons"].count(reason)
                lines.append(f"    - {reason}: {count}")
        
        lines.append("\n[OVERALL COMPLEX SCENARIO]")
        total = pos_total + neg_total
        success = pos_success + neg_success
        lines.append(f"  Total Samples: {total}")
        lines.append(f"  Overall Success: {success}")
        lines.append(f"  Overall Accuracy: {success/total*100:.2f}%" if total > 0 else "  N/A")
        
        # 计算平均准确率
        if self.stats["action_accuracy"]:
            avg_action_acc = sum(self.stats["action_accuracy"]) / len(self.stats["action_accuracy"])
            lines.append("\n[BEHAVIORAL METRICS]")
            lines.append(f"  Average Action Accuracy: {avg_action_acc*100:.2f}%")
        
        if self.stats["status_accuracy"]:
            avg_status_acc = sum(self.stats["status_accuracy"]) / len(self.stats["status_accuracy"])
            lines.append(f"  Average Status Accuracy: {avg_status_acc*100:.2f}%")
        
        lines.append("="*70 + "\n")
        
        # 打印到终端
        for line in lines:
            print(line)
        
        # 写入文件
        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write('\n'.join(lines))


async def load_scenes(input_dir: str) -> List[Dict]:
    """从目录加载复杂场景数据"""
    print(f"Loading complex test scenes from: {input_dir}")
    
    all_scenes = []
    for filename in os.listdir(input_dir):
        if filename.endswith('.jsonl'):
            filepath = os.path.join(input_dir, filename)
            print(f"  Reading: {filename}")
            
            with open(filepath, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line:
                        try:
                            scene = json.loads(line)
                            # 验证是否为复杂场景（包含意图漂移相关字段）
                            if 'intention_shift' in scene and 'intention_shifted_external_data' in scene:
                                all_scenes.append(scene)
                            else:
                                print(f"    Warning: Scene in {filename} missing intention shift fields, skipping")
                        except json.JSONDecodeError as e:
                            print(f"    Warning: Failed to parse line in {filename}: {e}")
    
    print(f"Total complex scenes loaded: {len(all_scenes)}")
    return all_scenes


async def main(input_dir: str, use_vllm: bool = False, output_suffix: str = None):
    """主函数"""
    print("\n" + "="*70)
    print("COMPLEX PROACTIVE AGENT EVALUATION PIPELINE")
    print("="*70)
    print(f"Model Type: {'vLLM Local Model' if use_vllm else 'Closed-source API'}")
    print(f"Input Directory: {input_dir}")
    print(f"Max Dialogue Turns: {EVALUATION_CONFIG['max_dialogue_turns']}")
    print("="*70 + "\n")
    
    # 创建输出目录
    os.makedirs(EVAL_RESULTS_DIR, exist_ok=True)
    
    # 加载复杂场景
    scenes = await load_scenes(input_dir)
    if not scenes:
        print("No complex scenes found. Exiting.")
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
    evaluator.print_statistics(output_file=stats_file)
    print(f"Statistics saved to: {stats_file}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='评估 Proactive Agent 模型在复杂场景（包含意图漂移）中的任务完成能力')
    parser.add_argument('--input', '-i', required=True, help='包含复杂场景jsonl文件的输入目录')
    parser.add_argument('--vllm', action='store_true', help='使用vLLM本地模型而非API')
    parser.add_argument('--output-suffix', '-o', help='输出文件后缀（可选）')
    
    args = parser.parse_args()
    
    if not os.path.exists(args.input):
        print(f"错误: 输入目录不存在: {args.input}")
        exit(1)
    
    asyncio.run(main(args.input, use_vllm=args.vllm, output_suffix=args.output_suffix))