import yaml
import os
import json
import random
import datetime
import asyncio
import aiohttp
import time
from typing import List, Dict, Optional
from templates.prompts import PromptTemplates
from settings import API_CONFIG, GENERATION_CONFIG, CONCURRENCY_CONFIG, STAGE_MODEL_CONFIG

# --- CONFIGURATION ---
SCENARIOS_FILE = "data_synthesis/scenarios/scenarios.yaml"
GENERATED_SCENES_DIR = "data_synthesis/generated_scenes"
OUTPUT_DIR = "data_synthesis/traindata"
# 评估记录文件路径
EVAL_RECORD_FILE = "/Users/ivyinautumn/projects/Task-oriented_agent/data_synthesis/dialogue_evaluation"

class AsyncLLMClient:
    """异步LLM客户端，支持并发控制"""

    def __init__(self):
        self.semaphore = asyncio.Semaphore(CONCURRENCY_CONFIG["max_concurrent_requests"])
        self.last_request_time = 0
        self.request_interval = CONCURRENCY_CONFIG["request_interval"]

    async def call_llm_api(self, prompt: str, temperature: float = 0.7, max_tokens: int = 2000, stage: str = None) -> Optional[str]:
        """
        异步调用LLM API
        
        Args:
            prompt: 提示词
            temperature: 温度
            max_tokens: 最大token数
            stage: 阶段标识，如果指定则使用STAGE_MODEL_CONFIG，否则使用API_CONFIG
        """
        async with self.semaphore:
            # 控制请求频率
            current_time = time.time()
            time_since_last = current_time - self.last_request_time
            if time_since_last < self.request_interval:
                await asyncio.sleep(self.request_interval - time_since_last)

            self.last_request_time = time.time()

            print("--- Sending Prompt to LLM API ---")

            # 根据stage选择配置
            if stage and stage in STAGE_MODEL_CONFIG:
                config = STAGE_MODEL_CONFIG[stage]
            else:
                config = API_CONFIG

            headers = {
                "Authorization": f"Bearer {config['api_key']}",
                "Content-Type": "application/json"
            }

            payload = {
                "model": config["model"],
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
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
                            response_text = result["choices"][0]["message"]["content"]
                            print("--- LLM Response Received ---")
                            return response_text
                        else:
                            print(f"API Error: {response.status}")
                            return None
            except Exception as e:
                print(f"!!! ERROR: An error occurred while calling the LLM API: {e} !!!")
                return None

# 全局LLM客户端实例
llm_client = AsyncLLMClient()

# --- STAGE 2: SCENE EXPANSION ---

async def generate_scene(scenario: dict, scene_prompt_template: str, sample_index: int) -> Optional[Dict]:
    """异步生成详细场景"""
    print(f"\n--- STAGE 2: Generating scene for scenario: {scenario['name']} (sample {sample_index}) ---")
    
    # Populate placeholders
    format_params = {
        'scenario_description': scenario['description'],
        'scenario_name': scenario['name'],
        'task_description_template': scenario['task_description_template'],
        'initial_user_query_template': scenario['initial_user_query_template'],
        'external_info_key': scenario['external_info_key'],
        'rejection_reason_template': scenario['rejection_reason_template'],
        'trigger_template': scenario['trigger_template']
    }
    
    # 为entity_placeholders填充随机值
    for key, values in scenario.get('entity_placeholders', {}).items():
        if scenario['name'] == 'flight_booking' and key == 'location':
            values = random.sample(values, 2)
            format_params['departure'], format_params['destination'] = values[0], values[1]
        else:
            format_params[key] = random.choice(values)

    prompt = scene_prompt_template.format(**format_params)
    
    # Call the LLM (使用scene_generation的模型配置)
    config = GENERATION_CONFIG["scene_generation"]
    llm_response = await llm_client.call_llm_api(
        prompt, 
        config["temperature"], 
        config["max_tokens"],
        stage="scene_generation"
    )

    if not llm_response:
        return None

    try:
        # The LLM might return the JSON within a code block
        if '```json' in llm_response:
            parts = llm_response.split('```json')
            if len(parts) > 1:
                json_part = parts[1].split('```')[0].strip()
                llm_response = json_part
        elif '```' in llm_response:
            parts = llm_response.split('```')
            if len(parts) >= 3:  # 至少有开始、内容、结束三部分
                llm_response = parts[1].strip()
        
        # 尝试找到JSON对象的开始
        if not llm_response.strip().startswith('{'):
            start = llm_response.find('{')
            if start != -1:
                llm_response = llm_response[start:]
        
        scene_data = json.loads(llm_response)
        scene_data['_sample_index'] = sample_index
        print(f"Successfully generated and parsed scene for {scenario['name']} (sample {sample_index}).")
        return scene_data
    except (json.JSONDecodeError, IndexError) as e:
        print(f"Error: Could not parse scene from LLM response. {e}")
        print(f"Raw response (first 500 chars): {llm_response[:500]}")
        return None

# --- STAGE 3: DIALOGUE GENERATION ---

async def generate_dialogue(scene_data: dict, dialogue_prompt_template: str) -> Optional[Dict]:
    """异步生成对话数据"""
    scenario_name = scene_data['scenario_name']
    sample_index = scene_data.get('_sample_index', 'unknown')
    print(f"\n--- STAGE 3: Generating dialogue for scene: {scenario_name} (sample {sample_index}) ---")

    scene_json_str = json.dumps(scene_data, indent=2)
    prompt = dialogue_prompt_template.replace("{scene_json}", scene_json_str)

    config = GENERATION_CONFIG["dialogue_generation"]
    max_retries = config["max_retries"]

    for attempt in range(max_retries):
        try:
            llm_response = await llm_client.call_llm_api(
                prompt,
                config["temperature"],
                config["max_tokens"]
            )

            if not llm_response:
                print(f"Attempt {attempt + 1} failed: No response from LLM")
                continue

            dialogue_data = _extract_and_parse_json(llm_response)
            if dialogue_data:
                print(f"Successfully generated and parsed dialogue for {scenario_name} (sample {sample_index}).")
                return dialogue_data
            else:
                print(f"Attempt {attempt + 1} failed: Invalid JSON structure")

        except Exception as e:
            print(f"Attempt {attempt + 1} failed with error: {e}")

        if attempt < max_retries - 1:
            print(f"Retrying... ({attempt + 2}/{max_retries})")
            await asyncio.sleep(1)  # 短暂延迟后重试

    print(f"All attempts failed to generate valid dialogue for {scenario_name} (sample {sample_index}).")
    return None

def _extract_and_parse_json(llm_response: str) -> Optional[Dict]:
    """Extract and parse JSON from LLM response with better error handling."""
    try:
        # 提取JSON内容
        if '```json' in llm_response:
            llm_response = llm_response.split('```json')[1].split('```')[0].strip()
        elif '```' in llm_response:
            llm_response = llm_response.split('```')[1].split('```')[0].strip()

        # 找到完整的JSON对象
        if not llm_response.strip().startswith('{'):
            start = llm_response.find('{')
            if start == -1:
                return None
            llm_response = llm_response[start:]

        # 尝试找到匹配的结束花括号
        brace_count = 0
        end_pos = -1
        for i, char in enumerate(llm_response):
            if char == '{':
                brace_count += 1
            elif char == '}':
                brace_count -= 1
                if brace_count == 0:
                    end_pos = i
                    break

        if end_pos != -1:
            llm_response = llm_response[:end_pos + 1]

        # 解析JSON
        dialogue_data = json.loads(llm_response)

        # 验证必要的结构
        if "conversations" in dialogue_data and isinstance(dialogue_data["conversations"], list):
            return dialogue_data
        else:
            print("JSON structure validation failed: missing 'conversations' key")
            return None

    except (json.JSONDecodeError, IndexError) as e:
        print(f"JSON parsing error: {e}")
        print(f"Problematic response: {llm_response[:500]}...")
        return None

# --- 异步主要执行逻辑 ---

async def generate_scenes_for_scenario(scenario: dict, template: str, num_samples: int, timestamp: str) -> List[Dict]:
    """为单个场景并发生成多个scene"""
    print(f"\n=== Starting scene generation for {scenario['name']} ({num_samples} samples) ===")

    tasks = []
    for i in range(num_samples):
        task = generate_scene(scenario, template, i + 1)
        tasks.append(task)

    # 并发执行所有任务
    results = await asyncio.gather(*tasks, return_exceptions=True)

    # 过滤出成功的结果并保存中间文件
    successful_scenes = []
    generated_scenes_subdir = os.path.join(GENERATED_SCENES_DIR, timestamp)

    for i, result in enumerate(results):
        if isinstance(result, dict) and result is not None:
            successful_scenes.append(result)
            # 保存中间scene文件到对应场景的jsonl文件
            scene_filename = os.path.join(generated_scenes_subdir, f"{scenario['name']}.jsonl")
            with open(scene_filename, 'a') as f:
                json.dump(result, f)
                f.write('\n')

    print(f"=== Completed scene generation for {scenario['name']}: {len(successful_scenes)}/{num_samples} successful ===")
    return successful_scenes

async def generate_dialogues_from_scenes(scenes: List[Dict], dialogue_prompt_template: str) -> List[Dict]:
    """从scenes并发生成对话数据"""
    print(f"\n=== Starting dialogue generation for {len(scenes)} scenes ===")

    tasks = []
    for scene in scenes:
        task = generate_dialogue(scene, dialogue_prompt_template)
        tasks.append(task)

    # 并发执行所有任务
    results = await asyncio.gather(*tasks, return_exceptions=True)

    # 过滤出成功的结果
    successful_dialogues = []
    for result in results:
        if isinstance(result, dict) and result is not None:
            successful_dialogues.append(result)

    print(f"=== Completed dialogue generation: {len(successful_dialogues)}/{len(scenes)} successful ===")
    return successful_dialogues

async def main(use_iterative: bool = False):
    """
    异步主函数
    
    Args:
        use_iterative: 是否使用迭代式对话生成（默认False使用原方法）
    """
    print("Starting async data synthesis pipeline...")
    print(f"Dialogue generation mode: {'Iterative (with evaluation)' if use_iterative else 'Single-shot'}")

    # Load scenarios and prompt templates
    with open(SCENARIOS_FILE, 'r') as f:
        scenarios = yaml.safe_load(f)

    templates = [
        PromptTemplates.PRODUCT_RECOMMEND,
        PromptTemplates.JOB_SEARCH,
        PromptTemplates.FLIGHT_BOOKING,
        PromptTemplates.CONSULT_FOLLOWUP_TIME
    ]

    dialogue_prompt_template = PromptTemplates.SINGLE_REMINDER_DIALOGUE

    # Create timestamped directories
    timestamp = datetime.datetime.now().strftime("%m%d_%H%M")
    generated_scenes_subdir = os.path.join(GENERATED_SCENES_DIR, timestamp)

    os.makedirs(EVAL_RECORD_FILE, exist_ok=True)
    eval_record_file = os.path.join(EVAL_RECORD_FILE, f"eval_scores_{timestamp}.jsonl")

    os.makedirs(generated_scenes_subdir, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Stage 1: 并发生成所有scenarios的scenes
    print("\n" + "="*60)
    print("STAGE 1: Concurrent Scene Generation")
    print("="*60)

    scene_tasks = []
    for scenario, template in zip(scenarios, templates):
        num_samples = GENERATION_CONFIG["samples_per_scenario"][scenario['name']]
        task = generate_scenes_for_scenario(scenario, template, num_samples, timestamp)
        scene_tasks.append(task)

    # 等待所有场景的scene生成完成
    all_scenes_by_scenario = await asyncio.gather(*scene_tasks)

    # 合并所有成功的scenes
    all_scenes = []
    for scenes in all_scenes_by_scenario:
        all_scenes.extend(scenes)

    print(f"\nStage 1 completed. Total scenes generated: {len(all_scenes)}")

    # Stage 2: 生成对话
    print("\n" + "="*60)
    if use_iterative:
        print("STAGE 2: Iterative Dialogue Generation (with Evaluation)")
    else:
        print("STAGE 2: Concurrent Dialogue Generation (Single-shot)")
    print("="*60)

    if all_scenes:
        if use_iterative:
            # 使用迭代式对话生成
            from iterative_dialogue_synthesis import generate_dialogues_iteratively
            all_dialogues = await generate_dialogues_iteratively(all_scenes, eval_record_file)
        else:
            # 使用原有的单次生成方法
            all_dialogues = await generate_dialogues_from_scenes(all_scenes, dialogue_prompt_template)

        # 写入最终输出文件
        mode_suffix = "_iterative" if use_iterative else ""
        output_file = os.path.join(OUTPUT_DIR, f"train_data_{timestamp}{mode_suffix}.jsonl")
        with open(output_file, 'w', encoding='utf-8') as f:
            for dialogue in all_dialogues:
                f.write(json.dumps(dialogue, ensure_ascii=False) + '\n')

        print(f"\nPipeline completed successfully!")
        print(f"Total samples generated: {len(all_dialogues)}")
        print(f"Output file: {output_file}")
    else:
        print("\nNo scenes were generated successfully. Pipeline failed.")

def run_main(use_iterative: bool = False):
    """
    运行异步主函数的入口
    
    Args:
        use_iterative: 是否使用迭代式对话生成
    """
    asyncio.run(main(use_iterative=use_iterative))

if __name__ == '__main__':
    import sys
    # 检查命令行参数
    use_iterative = '--iterative' in sys.argv or '-i' in sys.argv
    if use_iterative:
        print("Using iterative dialogue generation mode")
    run_main(use_iterative=use_iterative)