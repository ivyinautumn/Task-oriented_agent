import yaml
import os
import sys
import json
import random
import datetime
import asyncio
import argparse
from typing import List, Dict, Optional

# 将项目根目录添加到sys.path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from templates.prompts import PromptTemplates
from templates.complex_scenes import ComplexPromptTemplates
from settings import GENERATION_CONFIG
from utils.helper import AsyncLLMClient

# --- CONFIGURATION ---
SCENARIOS_FILE = "data_synthesis/scenarios/scenarios.yaml"
SCENARIOS_FILE_COMPLEX = "data_synthesis/scenarios/scenarios_complex.yaml"
GENERATED_SCENES_DIR = "data_synthesis/generated_scenes"

# 全局LLM客户端实例
llm_client = AsyncLLMClient()

# --- STAGE 1: SCENE EXPANSION ---

async def generate_scene(scenario: dict, scene_prompt_template: str, sample_index: int) -> Optional[Dict]:
    """异步生成详细场景"""
    print(f"\n--- STAGE 1: Generating scene for scenario: {scenario['name']} (sample {sample_index}) ---")
    
    # Populate placeholders
    format_params = {
        'scenario_description': scenario['description'],
        'scenario_name': scenario['name'],
        'task_description_template': scenario['task_description_template'],
        'initial_user_query_template': scenario['initial_user_query_template'],
        'external_info_key': scenario['external_info_key'],
        'rejection_reason_template': scenario['rejection_reason_template']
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

async def main(complex_mode: bool = False):
    """
    异步主函数 - 仅负责场景生成
    """
    print("Starting scene generation pipeline...")

    # Load scenarios and prompt templates
    if complex_mode:
        with open(SCENARIOS_FILE_COMPLEX, 'r') as f:
            scenarios = yaml.safe_load(f)
        
        templates = [
        ComplexPromptTemplates.PRODUCT_RECOMMEND,
        ComplexPromptTemplates.JOB_SEARCH,
        ComplexPromptTemplates.FLIGHT_BOOKING,
    ]
    else:
        with open(SCENARIOS_FILE, 'r') as f:
            scenarios = yaml.safe_load(f)
        
        templates = [
        PromptTemplates.PRODUCT_RECOMMEND,
        PromptTemplates.JOB_SEARCH,
        PromptTemplates.FLIGHT_BOOKING,
        PromptTemplates.CONSULT_FOLLOWUP_TIME
    ]

    # Create timestamped directories
    timestamp = datetime.datetime.now().strftime("%m%d_%H%M")
    generated_scenes_subdir = os.path.join(GENERATED_SCENES_DIR, timestamp)

    os.makedirs(generated_scenes_subdir, exist_ok=True)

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

    print(f"\nScene generation completed. Total scenes generated: {len(all_scenes)}")
    print(f"Scenes saved to: {generated_scenes_subdir}")
    print(f"\nTo generate dialogues, run:")
    print(f"  python dialogue_synthesis.py -i {generated_scenes_subdir}")
    print(f"  or for raw mode:")
    print(f"  python dialogue_synthesis.py -i {generated_scenes_subdir} --raw")

def run_main(complex_mode: bool = False):
    """运行异步主函数的入口"""
    asyncio.run(main(complex_mode))

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='从场景数据生成对话训练数据')

    parser.add_argument('--complex', '-c', action='store_true',
                        help='生成复杂场景（支持意图漂移）')

    args = parser.parse_args()

    if args.complex:
        print("Using complex scenes generation mode (with intention shift)")
        run_main(True)
    else:
        run_main(False)