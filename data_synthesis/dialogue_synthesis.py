import os
import json
import asyncio
import argparse
from typing import List, Dict, Optional
from utils.helper import AsyncLLMClient
from templates.prompts import PromptTemplates
from settings import GENERATION_CONFIG

# 输出目录
OUTPUT_DIR = "data_synthesis/traindata"
# 评估记录文件路径
EVAL_RECORD_DIR = "data_synthesis/dialogue_evaluation"

# 全局LLM客户端实例
llm_client = AsyncLLMClient()

async def load_scenes_from_directory(input_dir: str) -> List[Dict]:
    """
    从指定目录加载所有场景数据
    
    Args:
        input_dir: 包含场景jsonl文件的目录路径
        
    Returns:
        场景数据列表
    """
    print(f"Loading scenes from directory: {input_dir}")
    
    all_scenes = []
    
    # 遍历目录中的所有jsonl文件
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
                            all_scenes.append(scene)
                        except json.JSONDecodeError as e:
                            print(f"    Warning: Failed to parse line in {filename}: {e}")
    
    print(f"Total scenes loaded: {len(all_scenes)}")
    return all_scenes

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

async def main(input_dir: str, use_iterative: bool = True):
    """
    异步主函数 - 从场景生成对话
    
    Args:
        input_dir: 包含场景jsonl文件的目录路径
        use_iterative: 是否使用迭代式对话生成（默认True使用迭代式方法）
    """
    print("Starting dialogue generation pipeline...")
    print(f"Dialogue generation mode: {'Iterative (with evaluation)' if use_iterative else 'Single-shot'}")
    
    # 从输入目录提取时间戳（假设目录名格式为 xxxx/mmdd_hhmm）
    timestamp = os.path.basename(input_dir)
    
    # 创建输出目录
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(EVAL_RECORD_DIR, exist_ok=True)
    
    # 评估记录文件
    eval_record_file = os.path.join(EVAL_RECORD_DIR, f"eval_scores_{timestamp}.jsonl")
    
    # 加载场景数据
    all_scenes = await load_scenes_from_directory(input_dir)
    
    if not all_scenes:
        print("\nNo scenes found in the input directory. Exiting.")
        return
    
    # 生成对话
    print("\n" + "="*60)
    if use_iterative:
        print("STAGE 2: Iterative Dialogue Generation (with Evaluation)")
    else:
        print("STAGE 2: Concurrent Dialogue Generation (Single-shot)")
    print("="*60)
    
    dialogue_prompt_template = PromptTemplates.SINGLE_REMINDER_DIALOGUE
    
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
    
    print(f"\nDialogue generation completed successfully!")
    print(f"Total dialogues generated: {len(all_dialogues)}")
    print(f"Output file: {output_file}")
    if use_iterative:
        print(f"Evaluation scores saved to: {eval_record_file}")


def run_main(input_dir: str, use_iterative: bool = True):
    """
    运行异步主函数的入口
    
    Args:
        input_dir: 包含场景jsonl文件的目录路径
        use_iterative: 是否使用迭代式对话生成（默认True使用迭代式方法）
    """
    asyncio.run(main(input_dir, use_iterative=use_iterative))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='从场景数据生成对话训练数据')
    parser.add_argument('--input', '-i', required=True, 
                        help='输入目录路径（包含场景jsonl文件）')
    parser.add_argument('--raw', '-r', action='store_true',
                        help='使用原始单次生成模式（不使用迭代评估）')
    
    args = parser.parse_args()
    
    # 检查输入目录是否存在
    if not os.path.exists(args.input):
        print(f"错误: 输入目录不存在: {args.input}")
        exit(1)
    
    if not os.path.isdir(args.input):
        print(f"错误: 输入路径不是目录: {args.input}")
        exit(1)
    
    use_method = not args.raw  # 默认使用迭代式，除非指定--raw
    if args.raw:
        print("Using raw dialogue generation mode")
    
    run_main(args.input, use_iterative=use_method)

