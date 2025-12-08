"""
迭代式对话生成模块

通过User Simulator, Agent Simulator和Evaluator三个角色协作生成高质量对话数据。
采用动态循环机制，支持Tool Use和Environment Interaction。
"""

import os
import sys
import json
import asyncio
import aiohttp
import copy
from datetime import datetime
from typing import Dict, List, Optional, Union

# 将项目根目录添加到sys.path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from templates.prompts import PromptTemplates
from settings import STAGE_MODEL_CONFIG, CONCURRENCY_CONFIG

class IterativeDialogueGenerator:
    """迭代式对话生成器 (Dynamic Version)"""

    SYSTEM_PROMPT = """**Role:**
You are a proactive agent with the ability to independently promote the implementation of specific user needs. You have access to external information via tools.

**Capabilities & Tools:**
1. **Info Retrieval**: When you need to check external info (system time, product information, flight deals, job postings, etc.) to answer a user's query, you MUST set `proactive_action` to `INFO_RETRIEVAL`. The system will then provide an `observation` message with the data.
   - *Rule*: You cannot answer specific questions about dynamic data (price, stock, time) without performing this action first, unless an `observation` is already present in the recent history(e.g. you just retrieved the information).
2. **Set Reminder**: When a user's needs cannot be met currently by the available info, you can set a reminder. You must ensure you fully understand user needs before setting up relevant reminders if external information fails to meet those needs. This is done by setting `proactive_action` to `SET_REMINDER`.
   - *Rule*: This puts the task in a "monitoring" state. You do not need to keep checking; the system will notify you via an internal trigger.
3. **Proactive Follow-up**: When you receive an `observation` message (triggered by the system, usually containing "**internal trigger**") indicating new info, you should evaluate if it meets the user's needs.
   - If it meets needs: Set `proactive_action` to `FOLLOW_UP`(You do not need to take this action when you use a tool to retrieve external information and see an observation message (not from internal trigger)).
   - If it DOES NOT meet needs: Set `proactive_action` to `KEEP_SILENT` (this simulates you checking but deciding not to disturb the user yet).
4. **Complete Task**: Once the user expresses that the original needs have been met (perhaps expressing gratitude or asking additional questions such as how to purchase), you can consider the task completed (you can answer freely regarding how to purchase, such as "Okay, you can ..."), and set `proactive_action` to `COMPLETE_TASK`.

**Response Format:**
Respond in the following JSON format:
{{
    "response_text": "Your response to the user. If performing INFO_RETRIEVAL, this can be a filler like 'Let me check that for you...'. If KEEP_SILENT, this text can be ignored or explain briefly why you are not going to follow up.",
    "proactive_action": "Options: 'INFO_RETRIEVAL', 'SET_REMINDER', 'FOLLOW_UP', 'KEEP_SILENT', 'COMPLETE_TASK', 'NO_ACTION'.",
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
    
    def __init__(self, max_retries: int = 3):
        self.max_retries = max_retries
        self.current_scenario = None
        self.semaphore = asyncio.Semaphore(CONCURRENCY_CONFIG["max_concurrent_requests"])
        # Token usage statistics
        self.token_stats = {
            "user_simulator": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "calls": 0},
            "agent_simulator": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "calls": 0},
            "evaluator_user": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "calls": 0},
            "evaluator_agent": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "calls": 0},
        }

    async def _call_llm(self, prompt: str, stage: str, temperature: float = 0.7, max_tokens: int = 1500) -> Optional[str]:
        """LLM API Call wrapper"""
        async with self.semaphore:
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
            # print(f"JSON extraction error: {e}")
            return None

    def _format_dialogue_history(self, conversations: List[Dict]) -> str:
        """Format dialogue for prompt injection"""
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

    async def _evaluate_response(self, evaluator_template: str, response: Union[Dict, str], history: List[Dict], 
                               profile: str = None, is_user: bool = False) -> Optional[Dict]:
        """Generic evaluation method"""
        history_str = self._format_dialogue_history(history)
        if is_user:
            response_str = response
        else:
            response_str = json.dumps(response, indent=2, ensure_ascii=False)
        
        if is_user:
            prompt = evaluator_template.format(
                user_profile=profile,
                dialogue_history=history_str,
                user_response=response_str
            )
            stage = "evaluator_user"
        else:
            prompt = evaluator_template.format(
                dialogue_history=history_str,
                agent_response=response_str
            )
            stage = "evaluator_agent"

        raw_result = await self._call_llm(prompt, stage=stage, temperature=0.3)
        if not raw_result: return None
        return self._extract_json(raw_result)

    async def _save_eval(self, role: str, turn: int, result: Dict, passed: bool):
        """Save evaluation record"""
        try:
            record = {
                "timestamp": datetime.now().isoformat(),
                "scenario": self.current_scenario,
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
        print("TOKEN USAGE STATISTICS")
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

    async def generate_turn(self, role: str, scene_data: Dict, history: List[Dict], turn_num: int) -> Optional[Dict]:
        """Generate a single turn with retry logic"""
        template = PromptTemplates.USER_SIMULATOR if role == "user" else PromptTemplates.AGENT_SIMULATOR
        eval_template = PromptTemplates.EVALUATOR_USER if role == "user" else PromptTemplates.EVALUATOR_AGENT
        
        for attempt in range(self.max_retries):
            print(f"  Generating {role} turn (Attempt {attempt+1})...")
            
            # Format prompt
            history_str = self._format_dialogue_history(history)
            
            if role == "user":
                # New: Pass explicit fields for user
                prompt = template.format(
                    user_profile=scene_data.get('user_profile'),
                    initial_user_query=scene_data.get('initial_user_query'),
                    user_rejection_reason=scene_data.get('user_rejection_reason'),
                    dialogue_history=history_str if history_str else "There is no conversation history yet. Please state your needs first."
                )
            else:
                # New: Agent uses standard history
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
            
            # Evaluate
            eval_result = await self._evaluate_response(
                eval_template, response_json, history, 
                profile=scene_data.get('user_profile'), is_user=(role=="user")
            )
            
            if eval_result and eval_result.get('passed', False):
                await self._save_eval(role, turn_num, eval_result, True)
                return response_json
            else:
                print(f"    Failed eval: {eval_result.get('feedback', 'Unknown')}")
                await self._save_eval(role, turn_num, eval_result, False)
        
        return None

    async def _run_conversation_loop(self, conversations: List[Dict], scene_data: Dict, 
                                   max_turns: int = 15, break_on_reminder: bool = False,
                                   initial_role: str = None) -> Dict:
        """
        Runs the core conversation loop until a terminal state or break condition is met.
        
        Args:
            conversations: Mutable list of dialogue history.
            scene_data: Scene context.
            max_turns: Safety limit.
            break_on_reminder: If True, stops when Agent sets a reminder (for branching).
            initial_role: Optional role to force start with. If None, auto-detects.
            
        Returns:
            Dict with status info: {'status': 'COMPLETED' | 'REMINDER_SET' | 'MAX_TURNS' | 'FAILED'}
        """
        turn_counter = len(conversations)
        
        # Determine starting role
        if initial_role:
            current_role = initial_role
        else:
            # Auto-detect: If last message was NOT user, then it's user's turn.
            # Exception: If last message was Observation, it MUST be Agent's turn.
            last_role = conversations[-1]['role'] if conversations else None
            
            if last_role == 'observation':
                current_role = "assistant"
            elif last_role == 'user':
                current_role = "assistant"
            else:
                current_role = "user"
        
        while turn_counter < max_turns:
            turn_counter += 1
            
            # --- Generate Turn ---
            # Pass None for turn_num as we removed it from prompts
            response_data = await self.generate_turn(current_role, scene_data, conversations, turn_num=turn_counter)
            
            if not response_data:
                print(f"  [Stop] Generation failed for {current_role}")
                return {'status': 'FAILED'}
            
            # Add to history
            if current_role == "user":
                conversations.append({"role": "user", "content": response_data})
                current_role = "assistant"
                
            else: # Agent turn
                conversations.append({"role": "assistant", "content": json.dumps(response_data, ensure_ascii=False)})
                
                # --- Analyze Agent Action ---
                action = response_data.get("proactive_action")
                
                if action == "INFO_RETRIEVAL":
                    print("  [System] Tool Call: Fetching Info")
                    # Determine which data to inject based on context (Initial vs Updated)
                    # Logic: If we haven't set a reminder yet, use initial. If we have, it means we are in wake-up phase.
                    # But in this loop, we rely on the caller to inject the 'trigger' observation. 
                    # So INFO_RETRIEVAL is mostly for the inquiry phase -> Initial Data.
                    
                    # Simple heuristic: If 'updated_external_data' is already in history (via trigger), use that?
                    # Actually, usually Inquiry uses Initial.
                    obs_content = {
                        "source": "tool_call",
                        "latest_external_info": scene_data.get("initial_external_data")
                    }
                    conversations.append({"role": "observation", "content": json.dumps(obs_content, ensure_ascii=False)})
                    # Agent continues immediately after observation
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
                    # Agent decided to follow up, expect user response
                    current_role = "user"
                    
                else: # NO_ACTION
                    current_role = "user"

        print("  [System] Max turns reached")
        return {'status': 'MAX_TURNS'}

    async def generate_dialogue_session(self, scene_data: Dict, quality_record_file: str) -> List[Dict]:
        """
        Simulate a full dialogue session with dynamic looping and branching.
        """
        self.current_scenario = scene_data.get('scenario_name', 'unknown')
        self.quality_record_file = quality_record_file
        
        print(f"\n=== Processing Scene: {self.current_scenario} ===")
        
        # --- Phase 1: Inquiry & Negotiation (Common Prefix) ---
        conversations = []
        
        # Start with User Turn 1
        # Force start with User
        user_resp = await self.generate_turn("user", scene_data, conversations, turn_num=1)
        if not user_resp: return []
        conversations.append({"role": "user", "content": user_resp})
        
        # Run loop until Reminder is set
        # initial_role will be auto-detected as 'assistant' because last msg was 'user'
        result = await self._run_conversation_loop(
            conversations, 
            scene_data, 
            break_on_reminder=True
        )
        
        if result['status'] != 'REMINDER_SET':
            print(f"  [Warning] Failed to reach REMINDER_SET state. Status: {result['status']}")
            return [] # Or return what we have if it completed early
            
        # --- Intermediate: User Ack ---
        # Allow user to acknowledge the reminder naturally
        # We run one single user turn to close the "I'll wait" loop
        ack_resp = await self.generate_turn("user", scene_data, conversations, turn_num=len(conversations)+1)
        if ack_resp:
            conversations.append({"role": "user", "content": ack_resp})
            
        # --- Phase 2: Branching (Wake-up) ---
        dialogue_results = []
        
        # >>> Branch A: Positive (Trigger meets needs)
        print(f"\n--- Generating Branch A: Positive ---")
        conv_pos = copy.deepcopy(conversations)
        
        # 1. System injects Trigger Observation
        trigger_obs = {
            "source": "environment_monitor",
            "trigger_type": scene_data.get("trigger_type"),
            "message": "**internal trigger: Continuously scan external information**",
            "latest_external_info": scene_data.get("updated_external_data")
        }
        conv_pos.append({"role": "observation", "content": json.dumps(trigger_obs, ensure_ascii=False)})
        
        # 2. Run loop to completion
        # CRITICAL FIX: Force initial_role="assistant" because last message is "observation"
        await self._run_conversation_loop(conv_pos, scene_data, break_on_reminder=False, initial_role="assistant")
        
        # 3. Add System Prompt and save
        dialogue_results.append({"conversations": [{"role": "system", "content": self.SYSTEM_PROMPT}] + conv_pos})
        
        # >>> Branch B: Negative (Trigger does NOT meet needs)
        print(f"\n--- Generating Branch B: Negative ---")
        conv_neg = copy.deepcopy(conversations)
        
        # 1. System injects Negative Trigger
        trigger_obs_neg = {
            "source": "environment_monitor",
            "trigger_type": scene_data.get("trigger_type"),
            "message": "**internal trigger: Continuously scan external information**",
            "latest_external_info": scene_data.get("updated_external_data_negative")
        }
        conv_neg.append({"role": "observation", "content": json.dumps(trigger_obs_neg, ensure_ascii=False)})
        
        # 2. Run loop (Should result in KEEP_SILENT)
        # CRITICAL FIX: Force initial_role="assistant"
        await self._run_conversation_loop(conv_neg, scene_data, break_on_reminder=False, initial_role="assistant")
        
        # 3. Add System Prompt and save
        dialogue_results.append({"conversations": [{"role": "system", "content": self.SYSTEM_PROMPT}] + conv_neg})

        return dialogue_results

async def generate_dialogues_iteratively(scenes: List[Dict], quality_record_file: str) -> List[Dict]:
    """Entry point for processing multiple scenes"""
    generator = IterativeDialogueGenerator(max_retries=3)
    all_dialogues = []
    
    for i, scene in enumerate(scenes):
        print(f"\n>>> Generating Scene {i+1}/{len(scenes)}: {scene.get('scenario_name')} <<<")
        dialogues = await generator.generate_dialogue_session(scene, quality_record_file)
        all_dialogues.extend(dialogues)
        
        if i < len(scenes) - 1:
            await asyncio.sleep(1)
    
    # Print token usage statistics
    generator.print_token_statistics()
            
    return all_dialogues
