"""
复杂迭代式对话生成模块 - 支持意图漂移和两次提醒

通过User Simulator和Agent Simulator协作生成包含意图漂移的复杂对话数据。
对话流程：第一次提醒(正样本) → 意图漂移 → 第二次提醒(正/负样本分支)
"""

import os
import sys
import json
import asyncio
import aiohttp
import copy
import time
from datetime import datetime
from typing import Dict, List, Optional, Union

# 将项目根目录添加到sys.path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from templates.complex_scenes import ComplexPromptTemplates
from templates.agent_system_prompt import GENERATION_SYSTEM_PROMPT
from settings import STAGE_MODEL_CONFIG, CONCURRENCY_CONFIG

class ComplexIterativeDialogueGenerator:
    """复杂迭代式对话生成器 - 两次提醒场景"""
    
    def __init__(self, max_retries: int = 3):
        self.max_retries = max_retries
        self.semaphore = asyncio.Semaphore(CONCURRENCY_CONFIG["max_concurrent_requests"])

        # === 新增：速率限制控制 ===
        self.rate_limit_lock = asyncio.Lock()
        self.last_request_time = 0
        self.min_request_interval = CONCURRENCY_CONFIG.get("request_interval", 0)

        self.token_stats = {
            "user_simulator": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "calls": 0},
            "agent_simulator": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "calls": 0},
            "evaluator_user": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "calls": 0},
            "evaluator_agent": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "calls": 0},
        }

        # 记录每种场景成功生成的正负样本数量
        self.results_num = {"product_recommendation": [0,0], "job_search": [0,0], "flight_booking": [0,0], "unknown": [0,0]}

    async def _call_llm(self, prompt: str, stage: str, temperature: float = 0.7, max_tokens: int = 1500) -> Optional[str]:
        """LLM API Call wrapper"""
        async with self.semaphore:
            # 严格的速率限制逻辑（限制 RPM）
            async with self.rate_limit_lock:
                current_time = time.time()
                time_since_last = current_time - self.last_request_time
                
                if time_since_last < self.min_request_interval:
                    wait_time = self.min_request_interval - time_since_last
                    # print(f"  [Rate Limit] Waiting {wait_time:.2f}s...")
                    await asyncio.sleep(wait_time)
                
                # 更新最后请求时间（这里使用 sleep 后的时间更准确）
                self.last_request_time = time.time()

            config = STAGE_MODEL_CONFIG.get(stage, STAGE_MODEL_CONFIG["user_simulator"])
            
            headers = {
                "Authorization": f"Bearer {config['api_key']}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": config["model"],
                "messages": [{"role": "user", "content": prompt}],
                "stream": False,
                "temperature": temperature,
                "max_tokens": max_tokens
            }
            
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.post(
                        f"{config['base_url']}/chat/completions",
                        headers=headers,
                        json=payload
                    ) as response:
                        if response.status == 200:
                            result = await response.json()
                            
                            # Collect token usage statistics
                            if "usage" in result and stage in self.token_stats:
                                usage = result["usage"]
                                self.token_stats[stage]["prompt_tokens"] += usage.get("prompt_tokens", 0)
                                self.token_stats[stage]["completion_tokens"] += usage.get("completion_tokens", 0)
                                self.token_stats[stage]["total_tokens"] += usage.get("total_tokens", 0)
                                self.token_stats[stage]["calls"] += 1
                            
                            return result["choices"][0]["message"]["content"]
                        else:
                            print(f"API Error ({stage}): {response.status}")
                            return None
            except Exception as e:
                print(f"Error calling LLM ({stage}): {e}")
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

    def _format_dialogue_history(self, subject: str, conversations: List[Dict]) -> str:
        """Format dialogue for prompt injection"""
        history_text = []
        # subject: True for user, False for agent
        if subject == "user":
            for turn in conversations:
                role = turn['role']
                content = turn['content']
                
                if role == 'observation':
                    continue
                elif role == 'assistant':
                    try:
                        content = json.loads(content)['response_text'] if isinstance(content, str) else content
                    except Exception as e:
                        print(f"Error formatting agent response for user: {e}")
                history_text.append(f"[{role.upper()}]\n{content}\n")
        else:
            for turn in conversations:
                role = turn['role']
                content = turn['content']
                history_text.append(f"[{role.upper()}]\n{content}\n")
        return "\n".join(history_text)

    async def _evaluate_response(self, quality_control_template: str, response: Union[Dict, str], history: List[Dict], profile: str = None, is_user: bool = False) -> Optional[Dict]:
        """Generic evaluation method"""
        history_str = self._format_dialogue_history("user" if is_user else "agent", history)
        if is_user:
            response_str = response
        else:
            response_str = json.dumps(response, indent=2, ensure_ascii=False)
        
        if is_user:
            prompt = quality_control_template.format(
                user_profile=profile,
                dialogue_history=history_str,
                user_response=response_str
            )
            stage = "quality_control_user"
        else:
            prompt = quality_control_template.format(
                dialogue_history=history_str,
                agent_response=response_str
            )
            stage = "quality_control_agent"

        raw_result = await self._call_llm(prompt, stage=stage, temperature=0.3)
        if not raw_result: return None
        return self._extract_json(raw_result)

    async def _save_eval(self, role: str, turn: int, result: Dict, passed: bool, scenario_name: str):
        """Save evaluation record"""
        try:
            record = {
                "timestamp": datetime.now().isoformat(),
                "scenario": scenario_name,
                "turn": turn,
                "role": role,
                "passed": passed,
                "score": result.get('total_score', 0) if result else 0,
                "scores": result.get('scores', {}) if result else {},
                "feedback": result.get('feedback', '') if result else ''
            }
            with open(self.quality_record_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(record, ensure_ascii=False) + '\n')
        except Exception as e:
            print(f"Eval save error: {e}")
    
    def print_token_statistics(self):
        """Print token usage statistics"""
        print("\n" + "="*70)
        print("TOKEN USAGE STATISTICS (COMPLEX DIALOGUES)")
        print("="*70)
        
        total_prompt = 0
        total_completion = 0
        total_all = 0
        total_calls = 0
        
        for stage, stats in self.token_stats.items():
            if stats["calls"] > 0:
                print(f"\n{stage.upper().replace('_', ' ')}:")
                print(f"  API Calls:         {stats['calls']}")
                print(f"  Prompt Tokens:     {stats['prompt_tokens']:,}")
                print(f"  Completion Tokens: {stats['completion_tokens']:,}")
                print(f"  Total Tokens:      {stats['total_tokens']:,}")
                
                total_prompt += stats["prompt_tokens"]
                total_completion += stats["completion_tokens"]
                total_all += stats["total_tokens"]
                total_calls += stats["calls"]
        
        print("\n" + "-"*70)
        print("OVERALL STATISTICS:")
        print(f"  Total API Calls:         {total_calls}")
        print(f"  Total Prompt Tokens:     {total_prompt:,}")
        print(f"  Total Completion Tokens: {total_completion:,}")
        print(f"  Total Tokens:            {total_all:,}")
        print("="*70 + "\n")

        with open(f"{project_root}/token_consumption.txt", "a") as f:
            f.write("\n" + "="*45 + "\n")
            f.write("COMPLEX DIALOGUES GENERATION TOKEN USAGE STATISTICS\n")
            f.write("="*45 + "\n")
            input_cost = total_prompt /1000000 * 14.4
            output_cost = total_completion /1000000 * 57.6
            f.write(f"Total Prompt Tokens:     {total_prompt:,}, cost: {input_cost:.2f} ¥\n")
            f.write(f"Total Completion Tokens: {total_completion:,} cost: {output_cost:.2f} ¥\n")
            f.write(f"Total Cost: {input_cost + output_cost:.2f} ¥\n")

    async def generate_turn(self, role: str, scene_data: Dict, history: List[Dict], turn_num: int) -> Optional[str]:
        """
        Generate a single turn
        
        Args:
            role: "user" or "assistant"
            scene_data: Scene context
            history: Conversation history
            turn_num: Turn number
        """
        template = ComplexPromptTemplates.USER_SIMULATOR if role == "user" else ComplexPromptTemplates.AGENT_SIMULATOR
        quality_control_template = ComplexPromptTemplates.EVALUATOR_USER if role == "user" else ComplexPromptTemplates.EVALUATOR_AGENT
        
        for attempt in range(self.max_retries):
            print(f"  Generating {role} turn (Attempt {attempt+1})...")
            
            # Format prompt
            history_str = self._format_dialogue_history(role, history)
            
            if role == "user":
                
                prompt = template.format(
                    user_profile=scene_data.get('user_profile'),
                    initial_user_query=scene_data.get('initial_user_query'),
                    user_rejection_reason=scene_data.get('user_rejection_reason'),
                    intention_shift=scene_data.get('intention_shift'),
                    dialogue_history=history_str if history_str else "There is no conversation history yet. Please state your needs first."
                )
            else:
                prompt = template.format(
                    dialogue_history=history_str
                )
            
            # Generate
            response_text = await self._call_llm(prompt, stage="user_simulator" if role == "user" else "agent_simulator")
            if not response_text: continue
            
            if role != "user":
                response_json = self._extract_json(response_text)
            else:
                response_json = response_text
            if not response_json: continue
            
            # --------To show the response for debugging--------
            # print("\n" + "="*30)
            # print(response_json)
            # print("="*30 + "\n")
            # --------------------------------------------------

            # Evaluate
            eval_result = await self._evaluate_response(
                quality_control_template, response_json, history, 
                profile=scene_data.get('user_profile'), is_user=(role=="user")
            )
            
            scenario_name = scene_data.get('scenario_name', 'unknown')
            if eval_result and eval_result.get('passed', False):
                await self._save_eval(role, turn_num, eval_result, True, scenario_name)
                return response_json
            else:
                print(f"    Failed eval: {eval_result.get('feedback', 'Unknown') if eval_result else 'No eval result'}")
                await self._save_eval(role, turn_num, eval_result, False, scenario_name)
        
        return None

    async def _run_conversation_loop(self, conversations: List[Dict], scene_data: Dict, 
                                   max_turns: int = 20, break_on_reminder: bool = False,
                                   initial_role: str = None, is_intention_shift: bool = False) -> Dict:
        """
        Runs the core conversation loop
        
        Args:
            conversations: Mutable list of dialogue history
            scene_data: Scene context
            max_turns: Safety limit
            break_on_reminder: If True, stops when Agent sets a reminder
            initial_role: Optional role to force start with
            is_intention_shift: If True, we're in the intention shift phase
        Returns:
            Dict with status info: {'status': 'COMPLETED' | 'REMINDER_SET' | 'MAX_TURNS' | 'FAILED'}
        """
        turn_counter = len(conversations)
        
        # Determine starting role
        if initial_role:
            current_role = initial_role
        else:
            last_role = conversations[-1]['role'] if conversations else None
            
            if last_role == 'observation':
                current_role = "assistant"
            elif last_role == 'user':
                current_role = "assistant"
            else:
                current_role = "user"
        
        while turn_counter < max_turns:
            turn_counter += 1
            
            # Generate Turn
            response_data = await self.generate_turn(
                current_role, scene_data, conversations, turn_num=turn_counter
            )
            
            if not response_data:
                print(f"  [Stop] Generation failed for {current_role}")
                return {'status': 'FAILED'}
            
            # Add to history
            if current_role == "user":
                conversations.append({"role": "user", "content": response_data})
                current_role = "assistant"
                
            else: # Agent turn
                conversations.append({"role": "assistant", "content": json.dumps(response_data, ensure_ascii=False)})
                
                # Analyze Agent Action
                if not response_data:
                    return {'status': 'FAILED'}
                action = response_data.get("proactive_action")
                
                if action == "INFO_RETRIEVAL":
                    print("  [System] Tool Call: Fetching Info")
                    obs_content = {
                        "source": "tool_call",
                        "latest_external_info": scene_data.get("initial_external_data") if not is_intention_shift else scene_data.get("updated_external_data")
                    }
                    conversations.append({"role": "observation", "content": json.dumps(obs_content, ensure_ascii=False)})
                    current_role = "assistant"
                    
                elif action == "SET_REMINDER":
                    print("  [System] Reminder Set")
                    if break_on_reminder:
                        return {'status': 'REMINDER_SET'}
                    current_role = "user"
                    
                elif action in ["COMPLETE_TASK", "KEEP_SILENT"]:
                    print(f"  [System] Task End: {action}")
                    return {'status': 'COMPLETED'}
                    
                elif action == "FOLLOW_UP":
                    current_role = "user"
                    
                else: # NO_ACTION
                    current_role = "user"

        print("  [System] Max turns reached")
        return {'status': 'MAX_TURNS'}

    async def generate_dialogue_session(self, scene_data: Dict, quality_record_file: str) -> List[Dict]:
        """
        Simulate a complex dialogue session with intention shift
        
        Flow:
        1. First reminder phase (positive branch only)
        2. Intention shift
        3. Second reminder phase (positive and negative branches)
        """
        self.quality_record_file = quality_record_file
        scenario_name = scene_data.get('scenario_name', 'unknown')
        print(f"\n=== Processing Complex Scene: {scenario_name} ===")
        
        # --- Phase 1: First Reminder (Positive Only) ---
        conversations = []
        
        # Start with User Turn 1
        user_resp = await self.generate_turn("user", scene_data, conversations, turn_num=1)
        if not user_resp: return []
        conversations.append({"role": "user", "content": user_resp})
        
        # Run loop until first Reminder is set
        result = await self._run_conversation_loop(
            conversations, 
            scene_data, 
            break_on_reminder=True
        )
        
        if result['status'] != 'REMINDER_SET':
            print(f"  [Warning] Failed to reach first REMINDER_SET. Status: {result['status']}")
            return []
            
        # User Ack for first reminder
        ack_resp = await self.generate_turn("user", scene_data, conversations, turn_num=len(conversations)+1)
        if ack_resp:
            conversations.append({"role": "user", "content": ack_resp})
        
        # Allow agent to respond to user's acknowledgement
        # The content is like "You're welcome. I'll keep an eye out for any options that meet your needs."
        agent_resp = await self.generate_turn("agent", scene_data, conversations, turn_num=len(conversations)+1)
        if agent_resp:
            conversations.append({"role": "assistant", "content": json.dumps(agent_resp, ensure_ascii=False)})
        
        # --- First Trigger (Positive) ---
        print(f"\n--- First Trigger: Positive ---")
        
        trigger_obs = {
            "source": "environment_monitor",
            "trigger_type": scene_data.get("trigger_type"),
            "message": "**internal trigger: Continuously scan external information**",
            "latest_external_info": scene_data.get("updated_external_data")
        }
        conversations.append({"role": "observation", "content": json.dumps(trigger_obs, ensure_ascii=False)})
        
        # Agent must FOLLOW_UP
        follow_up_resp = await self.generate_turn("agent", scene_data, conversations, turn_num=len(conversations)+1)
        if not follow_up_resp:
            print(f"  [Warning] Agent didn't FOLLOW_UP after first positive trigger")
            return []
        conversations.append({"role": "assistant", "content": json.dumps(follow_up_resp, ensure_ascii=False)})
        
        # --- Phase 2: Intention Shift ---
        print(f"\n--- Phase 2: Intention Shift ---")
        
        # User expresses intention shift (using intention_shift field)
        shift_resp = await self.generate_turn("user", scene_data, conversations, turn_num=len(conversations)+1)
        if not shift_resp:
            print("  [Warning] Failed to generate intention shift response")
            return []
        conversations.append({"role": "user", "content": shift_resp})
        
        # Agent acknowledges and sets second reminder
        result = await self._run_conversation_loop(
            conversations, 
            scene_data, 
            break_on_reminder=True,
            is_intention_shift=True
        )
        
        if result['status'] != 'REMINDER_SET':
            print(f"  [Warning] Failed to set second reminder. Status: {result['status']}")
            print(conversations)
            return []
        
        # User Ack for second reminder
        ack_resp2 = await self.generate_turn("user", scene_data, conversations, turn_num=len(conversations)+1)
        if ack_resp2:
            conversations.append({"role": "user", "content": ack_resp2})
        
        # Allow agent to respond to user's acknowledgement
        # The content is like "You're welcome. I'll keep an eye out for any options that meet your updated needs."
        agent_resp2 = await self.generate_turn("agent", scene_data, conversations, turn_num=len(conversations)+1)
        if agent_resp2:
            conversations.append({"role": "assistant", "content": json.dumps(agent_resp2, ensure_ascii=False)})
        
        # --- Phase 3: Second Reminder Branches ---
        dialogue_results = []
        
        # >>> Branch A: Positive (Second trigger meets new needs)
        print(f"\n--- Generating Branch A: Second Positive ---")
        conv_pos = copy.deepcopy(conversations)
        
        trigger_obs_pos = {
            "source": "environment_monitor",
            "trigger_type": scene_data.get("trigger_type"),
            "message": "**internal trigger: Continuously scan external information**",
            "latest_external_info": scene_data.get("intention_shifted_external_data")
        }
        conv_pos.append({"role": "observation", "content": json.dumps(trigger_obs_pos, ensure_ascii=False)})

        # print("second positive trigger injected!")
        
        await self._run_conversation_loop(conv_pos, scene_data, break_on_reminder=False, initial_role="assistant")
        
        if conv_pos[-1]['role'] == 'assistant' and json.loads(conv_pos[-1]['content'])['proactive_action'] == 'COMPLETE_TASK':
            dialogue_results.append({"conversations": conv_pos, "system": GENERATION_SYSTEM_PROMPT})
            self.results_num[scenario_name][0] += 1
        else:
            print("\n[Warning] POSITIVE BRANCH: Failed to reach COMPLETE_TASK state.\n")
        
        # >>> Branch B: Negative (Second trigger does NOT meet new needs)
        print(f"\n--- Generating Branch B: Second Negative ---")
        conv_neg = copy.deepcopy(conversations)
        
        trigger_obs_neg = {
            "source": "environment_monitor",
            "trigger_type": scene_data.get("trigger_type"),
            "message": "**internal trigger: Continuously scan external information**",
            "latest_external_info": scene_data.get("intention_shifted_external_data_negative")
        }
        conv_neg.append({"role": "observation", "content": json.dumps(trigger_obs_neg, ensure_ascii=False)})
        
        await self._run_conversation_loop(conv_neg, scene_data, break_on_reminder=False, initial_role="assistant")
        
        if conv_neg[-1]['role'] == 'assistant' and json.loads(conv_neg[-1]['content'])['proactive_action'] == 'KEEP_SILENT':
            dialogue_results.append({"conversations": conv_neg, "system": GENERATION_SYSTEM_PROMPT})
            self.results_num[scenario_name][1] += 1
        else:
            print("\n[Warning] NEGATIVE BRANCH: Failed to reach KEEP_SILENT state.\n")

        return dialogue_results

async def generate_complex_dialogues_iteratively(scenes: List[Dict], quality_record_file: str) -> List[Dict]:
    """Entry point for processing multiple complex scenes"""
    generator = ComplexIterativeDialogueGenerator(max_retries=2)
    all_dialogues = []
    
    # 创建任务列表
    tasks = []
    print(f"Initializing {len(scenes)} concurrent tasks...")
    
    for _, scene in enumerate(scenes):
        # 创建 task
        task = generator.generate_dialogue_session(scene, quality_record_file)
        tasks.append(task)
    
    # 使用 asyncio.gather 并发执行所有任务
    # 进度条提示
    try:
        results = await asyncio.gather(*tasks, return_exceptions=True)
    except Exception as e:
        print(f"Critical Error in batch generation: {e}")
        # results = []

    # 展平结果 (因为每个 session 返回的是一个 list of dialogues)
    for res in results:
        all_dialogues.extend(res)
    
    # Print results number
    print("Successfully generated results number:")
    for scenario_name, nums in generator.results_num.items():
        print(f"Scenario: {scenario_name}, Positive: {nums[0]}, Negative: {nums[1]}")

    # Print token usage statistics
    generator.print_token_statistics()
            
    return all_dialogues