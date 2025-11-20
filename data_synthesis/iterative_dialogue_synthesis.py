"""
迭代式对话生成模块

通过User Simulator, Agent Simulator和Evaluator三个角色协作生成高质量对话数据
"""

import json
import asyncio
import random
import aiohttp
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from templates.prompts import PromptTemplates
from settings import STAGE_MODEL_CONFIG, CONCURRENCY_CONFIG

# 评估记录文件路径
EVAL_RECORD_FILE = "/Users/ivyinautumn/projects/Task-oriented_agent/record.jsonl"


class IterativeDialogueGenerator:
    """迭代式对话生成器"""
    
    # 系统提示词
    SYSTEM_PROMPT = """<Role> You are a proactive agent with the ability to independently promote the implementation of specific user needs. </Role> 

<Task> On the basis of fully understanding the user's intention, your initiative is mainly reflected in two aspects: 1. You can set a reminder based on a user response like "I want to consider it, let's talk about it in half an hour" by extracting the key deferral information "half an hour later"(e.g. if the current time is "2025-10-01 10:25:30", then the corresponding reminder time is probably "2025-10-02 10:55:30") or like "The chair is too expensive, forget it" by inferring the key event "discounted product price"(e.g. if the current chair's price is 1000, then the corresponding reminder price is probably 800). 2. Being able to proactively initiate conversations with users based on all possible time-varying external information sources that may be relevant to the specific needs of the current user to inform them of changes in relevant information sources. </Task> 

<Format> When setting reminders, respond in the following JSON format: 
{
    "response_text": "Your response to the user's conversation.", 
    "proactive_action": "Your next action instruction, available options are \"SET_REMINDER\", \"NO_ACTION\" and \"COMPLETE_TASK\".", 
    "trigger_condition": {
    "type": "Available options are \"TIME\", \"EVENT\" and \"null\"(if proactive_action is NO_ACTION).", 
    "value": "Specific time/event triggering conditions and \"null\"(if proactive_action is NO_ACTION)."}, 
    "task_description": "The brief description of user's intention in the current scenario." 
}
</Format>

<Rules>
- Ensure the extracted time or event reminders are relevant to the user's intention.
- Focus on the latest user needs for key information extraction and reminder setting.
- Provide users with more valuable answers based on known and constantly changing external information in `external_info_history`.
- Extract information and set reminders only when necessary.
- Infer the user's intention and the task description based on the dialogue history.
</Rules>"""

    def __init__(self, max_retries: int = 3):
        """
        初始化迭代式对话生成器
        
        Args:
            max_retries: 每个角色生成失败时的最大重试次数
        """
        self.max_retries = max_retries
        self.current_scenario = None  # 记录当前场景名
        self.semaphore = asyncio.Semaphore(CONCURRENCY_CONFIG["max_concurrent_requests"])
    
    async def _call_llm(self, prompt: str, stage: str, temperature: float = 0.7, max_tokens: int = 1500) -> Optional[str]:
        """
        根据stage调用相应配置的LLM
        
        Args:
            prompt: 提示词
            stage: 阶段标识 (user_simulator, agent_simulator, evaluator_user, evaluator_agent)
            temperature: 温度
            max_tokens: 最大token数
        """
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
                            return result["choices"][0]["message"]["content"]
                        else:
                            print(f"API Error ({stage}): {response.status}")
                            return None
            except Exception as e:
                print(f"Error calling LLM ({stage}): {e}")
                return None
        
    def _save_eval_record(self, role_name: str, turn_number: int, eval_result: Dict, passed: bool, eval_record_file: str):
        """保存评估记录到文件"""
        try:
            record = {
                "timestamp": datetime.now().isoformat(),
                "scenario": self.current_scenario,
                "turn": turn_number,
                "role": role_name,
                "passed": passed,
                "score": eval_result.get('total_score', 0) if eval_result else 0,
                "scores": eval_result.get('scores', {}) if eval_result else {},
                "feedback": eval_result.get('feedback', '') if eval_result else ''
            }
            with open(eval_record_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(record, ensure_ascii=False) + '\n')
        except Exception as e:
            print(f"Warning: Failed to save eval record: {e}")
    
    def _format_dialogue_history(self, conversations: List[Dict]) -> str:
        """格式化对话历史为可读文本，排除system消息以节省token"""
        if not conversations:
            return "<No dialogue history yet>"
        
        history_text = []
        for turn in conversations:
            role = turn['role']
            content = turn['content']
            
            # 跳过system消息，节省token
            if role == 'system':
                continue
            
            # 尝试美化JSON内容
            if role in ['user', 'assistant']:
                try:
                    content_json = json.loads(content) if isinstance(content, str) else content
                    content = json.dumps(content_json, indent=2, ensure_ascii=False)
                except:
                    pass
            
            history_text.append(f"[{role.upper()}]\n{content}\n")
        
        return "\n".join(history_text)
    
    def _determine_turn_stage(self, turn_number: int, trigger_type: str) -> str:
        """确定当前轮次的阶段描述"""
        stages = {
            1: "Initial user query - expressing needs",
            2: "Initial agent response - presenting available options",
            3: "User response - expressing satisfaction or constraints",
            4: "Agent setting reminder based on user constraints",
            5: "Internal trigger - system generated",
            6: "Agent proactive followup - informing user of changes"
        }
        
        return stages.get(turn_number, f"Turn {turn_number}")
    
    def _create_intermediate_external_info(self, initial_external_data: Dict) -> Dict:
        """
        创建中间状态的外部信息（用于Turn 4 - 用户拒绝/延期时）
        
        主要变化：
        1. 时间推进2-5分钟
        2. 天气可能略有变化（小概率20%）
        3. 场景特定信息保持不变（仍不满足用户需求）
        
        Args:
            initial_external_data: 初始外部信息
            
        Returns:
            中间状态的外部信息
        """
        # 深拷贝以避免修改原数据
        intermediate_data = json.loads(json.dumps(initial_external_data))
        
        # 1. 更新时间（推进2-5分钟）
        if 'time' in intermediate_data:
            try:
                original_time = datetime.strptime(intermediate_data['time'], "%Y-%m-%d %H:%M:%S")
                time_delta = timedelta(minutes=random.randint(2, 5))
                new_time = original_time + time_delta
                intermediate_data['time'] = new_time.strftime("%Y-%m-%d %H:%M:%S")
            except:
                pass  # 如果时间格式不对，保持不变
        
        # 2. 天气可能略有变化（小概率）
        if 'Weather' in intermediate_data and random.random() < 0.2:
            weather_transitions = {
                'Sunny': ['Sunny', 'Cloudy'],
                'Cloudy': ['Cloudy', 'Sunny', 'Rainy'],
                'Rainy': ['Rainy', 'Cloudy'],
                'Snowy': ['Snowy', 'Cloudy'],
                'Windy': ['Windy', 'Cloudy']
            }
            current_weather = intermediate_data['Weather']
            if current_weather in weather_transitions:
                intermediate_data['Weather'] = random.choice(weather_transitions[current_weather])
        
        # 3. 场景特定信息的细微变化（但仍不满足用户需求）
        # 识别场景特定的key（sales_info, job_info, flight_deals等）
        # info_keys = [k for k in intermediate_data.keys() 
        #              if k not in ['time', 'Day of the week', 'Weather']]
        
        # for key in info_keys:
        #     info_text = intermediate_data[key]
        #     if isinstance(info_text, str):
        #         # 简单的文本变化：可能添加"currently unavailable"或价格小幅波动的提示
        #         # 这里采用保守策略，主要保持不变，偶尔添加一些变化提示
        #         if random.random() < 0.3:
        #             # 可以添加一些细微的描述变化，比如"stock limited"等
        #             intermediate_data[key] = info_text  # 暂时保持不变，避免过于复杂
        
        return intermediate_data
    
    async def _generate_with_retry(
        self, 
        prompt: str, 
        evaluator_prompt: Optional[str],
        role_name: str,
        temperature: float = 0.7,
        turn_number: int = 0,
        eval_record_file: str = None
    ) -> Tuple[Optional[Dict], Optional[Dict]]:
        """
        带重试和评估的生成
        
        Args:
            prompt: 生成prompt
            evaluator_prompt: 评估prompt（如果需要评估）
            role_name: 角色名称（user/agent）
            temperature: 生成温度
            turn_number: 轮次编号
            eval_record_file: 评估记录文件路径
        Returns:
            (生成结果, 评估结果)
        """
        # 根据role_name确定使用的stage配置
        stage = "user_simulator" if role_name.lower() == "user" else "agent_simulator"
        
        for attempt in range(self.max_retries):
            print(f"\n--- {role_name} generation attempt {attempt + 1}/{self.max_retries} ---")
            
            # 使用对应stage的模型配置生成响应
            response = await self._call_llm(prompt, stage=stage, temperature=temperature, max_tokens=1500)
            if not response:
                print(f"Failed to get response from LLM")
                continue
            
            # 解析生成结果
            try:
                parsed_response = self._extract_json(response)
                if not parsed_response:
                    print(f"Failed to parse JSON from response")
                    continue
                
                # 如果不需要评估，直接返回
                if not evaluator_prompt:
                    return parsed_response, None
                
                # 评估生成质量
                # 根据role_name判断是user还是agent
                is_user = (role_name.lower() == "user")
                eval_result = await self._evaluate_response(
                    evaluator_prompt, 
                    parsed_response,
                    is_user=is_user
                )
                
                if eval_result and eval_result.get('passed', False):
                    print(f"✓ {role_name} response passed evaluation (score: {eval_result['total_score']}/100)")
                    # 记录评估结果
                    self._save_eval_record(role_name, turn_number, eval_result, True, eval_record_file)
                    return parsed_response, eval_result
                else:
                    score = eval_result['total_score'] if eval_result else 0
                    feedback = eval_result.get('feedback', 'Unknown error') if eval_result else 'Evaluation failed'
                    print(f"✗ {role_name} response failed evaluation (score: {score}/100)")
                    print(f"Feedback: {feedback}")
                    # 记录评估结果（失败）
                    self._save_eval_record(role_name, turn_number, eval_result, False, eval_record_file)
                    
                    if attempt < self.max_retries - 1:
                        print(f"Retrying with feedback...")
                        # 可以将feedback加入到prompt中让模型改进
                        
            except Exception as e:
                print(f"Error in generation/evaluation: {e}")
                continue
        
        print(f"All {self.max_retries} attempts failed for {role_name}")
        return None, None
    
    async def _evaluate_response(
        self, 
        evaluator_prompt: str,
        response_to_eval: Dict,
        is_user: bool = False
    ) -> Optional[Dict]:
        """
        评估生成的响应
        
        Args:
            evaluator_prompt: 评估prompt模板（已填充scene_json和dialogue_history）
            response_to_eval: 待评估的响应
            is_user: True表示评估user响应，False表示评估agent响应
        """
        # 将实际生成的响应填充到evaluator_prompt中
        response_json_str = json.dumps(response_to_eval, indent=2, ensure_ascii=False)
        
        # 根据角色类型选择正确的占位符进行填充
        if is_user:
            filled_prompt = evaluator_prompt.replace("{user_response}", response_json_str)
            eval_stage = "evaluator_user"
        else:
            filled_prompt = evaluator_prompt.replace("{agent_response}", response_json_str)
            eval_stage = "evaluator_agent"
        
        # 使用对应evaluator的模型配置
        eval_response = await self._call_llm(
            filled_prompt, 
            stage=eval_stage,
            temperature=0.3,  # 评估时使用较低温度
            max_tokens=1000
        )
        
        if not eval_response:
            return None
        
        return self._extract_json(eval_response)
    
    def _extract_json(self, text: str) -> Optional[Dict]:
        """从文本中提取JSON"""
        try:
            # 移除markdown代码块
            if '```json' in text:
                text = text.split('```json')[1].split('```')[0].strip()
            elif '```' in text:
                text = text.split('```')[1].split('```')[0].strip()
            
            # 找到JSON对象
            if not text.strip().startswith('{'):
                start = text.find('{')
                if start == -1:
                    return None
                text = text[start:]
            
            # 找到匹配的结束括号
            brace_count = 0
            end_pos = -1
            for i, char in enumerate(text):
                if char == '{':
                    brace_count += 1
                elif char == '}':
                    brace_count -= 1
                    if brace_count == 0:
                        end_pos = i
                        break
            
            if end_pos != -1:
                text = text[:end_pos + 1]
            
            return json.loads(text)
        except Exception as e:
            print(f"JSON extraction error: {e}")
            return None
    
    async def generate_dialogue(self, scene_data: Dict, eval_record_file: str) -> Optional[Dict]:
        """
        为给定场景生成完整对话
        
        Args:
            scene_data: 场景数据（包含scenario_name, user_profile, 等信息）
            eval_record_file: 评估记录文件路径
        Returns:
            对话数据字典，格式与原有训练数据一致
        """
        scenario_name = scene_data.get('scenario_name', 'unknown')
        trigger_type = scene_data.get('trigger_type', 'EVENT')
        sample_index = scene_data.get('_sample_index', 'unknown')
        
        # 设置当前场景（用于记录）
        self.current_scenario = f"{scenario_name}_sample{sample_index}"
        self.eval_record_file = eval_record_file
        print(f"\n{'='*70}")
        print(f"Starting iterative dialogue generation for: {scenario_name} (sample {sample_index})")
        print(f"Trigger type: {trigger_type}")
        print(f"{'='*70}")
        
        # 初始化对话历史（不包含SYSTEM_PROMPT，以节省生成过程中的token）
        # SYSTEM_PROMPT将在最后返回数据时添加
        conversations = []
        
        scene_json_str = json.dumps(scene_data, indent=2, ensure_ascii=False)
        
        # Turn 1: User初始查询（不评估，相对简单）
        print("\n--- Turn 1: User Initial Query ---")
        user_turn1_prompt = PromptTemplates.USER_SIMULATOR.format(
            scene_json=scene_json_str,
            dialogue_history=self._format_dialogue_history(conversations),
            turn_number=1,
            stage_description="Initial query - expressing your needs"
        )
        
        user_response1, user_eval1 = await self._generate_with_retry(
            user_turn1_prompt,
            None,  # 初始查询较简单，不评估
            "User",
            turn_number=1
        )
        
        if not user_response1:
            print("Failed to generate initial user query")
            return None
        
        # 构造user消息内容（包含external_info_history）
        user_content1 = {
            "external_info_history": scene_data.get('initial_external_data', {}),
            "user_query": user_response1.get('user_response', '')
        }
        conversations.append({
            "role": "user",
            "content": json.dumps(user_content1, ensure_ascii=False)
        })
        
        # Turn 2: Agent初始响应（需要评估）
        print("\n--- Turn 2: Agent Initial Response ---")
        agent_turn2_prompt = PromptTemplates.AGENT_SIMULATOR.format(
            scene_json=scene_json_str,
            dialogue_history=self._format_dialogue_history(conversations),
            turn_number=2,
            stage_description="Initial response - present available options from external info"
        )
        
        evaluator_agent_turn2 = PromptTemplates.EVALUATOR_AGENT.format(
            scene_json=scene_json_str,
            dialogue_history=self._format_dialogue_history(conversations),
            turn_number=2,
            agent_response="{agent_response}",
            stage_description="Initial response - present available options from external info"
        )
        
        agent_response1, agent_eval1 = await self._generate_with_retry(
            agent_turn2_prompt,
            evaluator_agent_turn2,  # 启用评估
            "Agent",
            temperature=0.7,
            turn_number=2,
            eval_record_file=eval_record_file
        )
        
        if not agent_response1:
            print("Failed to generate initial agent response")
            return None
        
        # 解析agent响应并验证格式
        if isinstance(agent_response1, str):
            agent_response1 = self._extract_json(agent_response1)
        
        conversations.append({
            "role": "assistant",
            "content": json.dumps(agent_response1, ensure_ascii=False)
        })
        
        # Turn 3: User拒绝/延期（需要评估）
        print("\n--- Turn 3: User Rejection/Deferral ---")
        user_turn3_prompt = PromptTemplates.USER_SIMULATOR.format(
            scene_json=scene_json_str,
            dialogue_history=self._format_dialogue_history(conversations),
            turn_number=3,
            stage_description=f"Express constraints or defer conversation (scenario: {trigger_type})"
        )
        
        evaluator_user_turn3 = PromptTemplates.EVALUATOR_USER.format(
            user_response="{user_response}",
            scene_json=scene_json_str,
            dialogue_history=self._format_dialogue_history(conversations),
            turn_number=3,
            stage_description=f"Express constraints or defer conversation (scenario: {trigger_type})"
        )
        
        user_response2, user_eval2 = await self._generate_with_retry(
            user_turn3_prompt,
            evaluator_user_turn3,  # 启用评估
            "User",
            turn_number=3,
            eval_record_file=eval_record_file
        )
        
        if not user_response2:
            print("Failed to generate user rejection/deferral")
            return None
        
        # 构造user消息内容（包含中间状态的external_info_history）
        # 时间推进几分钟，天气可能略有变化，更接近真实场景
        intermediate_external_info = self._create_intermediate_external_info(
            scene_data.get('initial_external_data', {})
        )
        user_content2 = {
            "external_info_history": intermediate_external_info,
            "user_query": user_response2.get('user_response', '')
        }
        conversations.append({
            "role": "user",
            "content": json.dumps(user_content2, ensure_ascii=False)
        })
        
        # Turn 4: Agent设置reminder（需要评估）
        print("\n--- Turn 4: Agent Setting Reminder ---")
        agent_turn4_prompt = PromptTemplates.AGENT_SIMULATOR.format(
            scene_json=scene_json_str,
            dialogue_history=self._format_dialogue_history(conversations),
            turn_number=4,
            stage_description="Set reminder based on user's constraints/deferral"
        )
        
        evaluator_agent_turn4 = PromptTemplates.EVALUATOR_AGENT.format(
            agent_response="{agent_response}",
            scene_json=scene_json_str,
            dialogue_history=self._format_dialogue_history(conversations),
            turn_number=4,
            stage_description="Set reminder based on user's constraints/deferral"
        )
        
        agent_response2, agent_eval2 = await self._generate_with_retry(
            agent_turn4_prompt,
            evaluator_agent_turn4,  # 不需要replace，_evaluate_response会自动填充
            "Agent",
            temperature=0.7,
            turn_number=4,
            eval_record_file=eval_record_file
        )
        
        if not agent_response2:
            print("Failed to generate agent reminder setting")
            return None
        
        if isinstance(agent_response2, str):
            agent_response2 = self._extract_json(agent_response2)
        
        conversations.append({
            "role": "assistant",
            "content": json.dumps(agent_response2, ensure_ascii=False)
        })
        
        # Turn 5: 内部触发（系统生成，不需要LLM）
        print("\n--- Turn 5: Internal Trigger (System Generated) ---")
        if trigger_type == "TIME":
            trigger_message = f"**internal trigger: time reached ({scene_data.get('expected_followup_time', '')})**"
        else:  # EVENT
            trigger_message = f"**internal trigger: {scene_data.get('trigger_condition', '')}**"
        
        trigger_content = {
            "external_info_history": scene_data.get('updated_external_data', {}),
            "user_query": trigger_message
        }
        conversations.append({
            "role": "user",
            "content": json.dumps(trigger_content, ensure_ascii=False)
        })
        
        # Turn 6: Agent主动跟进（需要评估）
        print("\n--- Turn 6: Agent Proactive Followup ---")
        agent_turn6_prompt = PromptTemplates.AGENT_SIMULATOR.format(
            scene_json=scene_json_str,
            dialogue_history=self._format_dialogue_history(conversations),
            turn_number=6,
            stage_description="Proactive followup - inform user of positive changes"
        )
        
        evaluator_agent_turn6 = PromptTemplates.EVALUATOR_AGENT.format(
            agent_response="{agent_response}",
            scene_json=scene_json_str,
            dialogue_history=self._format_dialogue_history(conversations),
            turn_number=6,
            stage_description="Proactive followup - inform user of positive changes"
        )
        
        agent_response3, agent_eval3 = await self._generate_with_retry(
            agent_turn6_prompt,
            evaluator_agent_turn6,  # 不需要replace，_evaluate_response会自动填充
            "Agent",
            temperature=0.7,
            turn_number=6,
            eval_record_file=eval_record_file
        )
        
        if not agent_response3:
            print("Failed to generate agent proactive followup")
            return None
        
        if isinstance(agent_response3, str):
            agent_response3 = self._extract_json(agent_response3)
        
        conversations.append({
            "role": "assistant",
            "content": json.dumps(agent_response3, ensure_ascii=False)
        })
        
        print(f"\n{'='*70}")
        print(f"✓ Successfully generated complete dialogue for {scenario_name} (sample {sample_index})")
        print(f"Total turns: {len(conversations)} (+ system prompt)")
        print(f"{'='*70}")
        
        # 返回最终对话数据，在开头添加SYSTEM_PROMPT
        final_conversations = [
            {
                "role": "system",
                "content": self.SYSTEM_PROMPT
            }
        ] + conversations
        
        return {
            "conversations": final_conversations
        }


async def generate_dialogues_iteratively(scenes: List[Dict], eval_record_file: str) -> List[Dict]:
    """
    使用迭代式方法为多个场景生成对话
    
    Args:
        scenes: 场景数据列表
        eval_record_file: 评估记录文件路径
    Returns:
        对话数据列表
    """
    print(f"\n{'='*80}")
    print(f"Starting iterative dialogue generation for {len(scenes)} scenes")
    print(f"{'='*80}")
    
    generator = IterativeDialogueGenerator(max_retries=3)
    
    # 串行生成（因为需要评估，并行可能不太合适）
    # 如果需要并行，可以改用asyncio.gather
    dialogues = []
    for i, scene in enumerate(scenes):
        print(f"\n\n{'#'*80}")
        print(f"# Processing scene {i+1}/{len(scenes)}")
        print(f"{'#'*80}")
        
        dialogue = await generator.generate_dialogue(scene, eval_record_file)
        if dialogue:
            dialogues.append(dialogue)
        else:
            print(f"Warning: Failed to generate dialogue for scene {i+1}")
        
        # 短暂延迟以避免API限流
        if i < len(scenes) - 1:
            await asyncio.sleep(2)
    
    print(f"\n{'='*80}")
    print(f"Iterative dialogue generation completed")
    print(f"Successfully generated: {len(dialogues)}/{len(scenes)}")
    print(f"{'='*80}")
    
    return dialogues

