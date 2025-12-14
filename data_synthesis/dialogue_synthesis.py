import os
import json
import asyncio
import argparse
from typing import List, Dict

# 输出目录
OUTPUT_DIR = "data_synthesis/traindata"
# 对话质量控制记录文件路径
QUALITY_RECORD_DIR = "data_synthesis/dialogue_quality_control"

async def load_scenes_from_directory(input_dir: str, complex_mode: bool = False) -> List[Dict]:
    """
    从指定目录加载所有场景数据
    
    Args:
        input_dir: 包含场景jsonl文件的目录路径
        complex_mode: 是否使用复杂模式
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
                            if complex_mode:
                                if 'intention_shift' in scene and 'intention_shifted_external_data' in scene:
                                    all_scenes.append(scene)
                                else:
                                    print(f"    Warning: Scene in {filename} missing intention_shift fields, skipping")
                            else:
                                all_scenes.append(scene)
                        except json.JSONDecodeError as e:
                            print(f"    Warning: Failed to parse line in {filename}: {e}")
    
    print(f"Total scenes loaded: {len(all_scenes)}")
    return all_scenes

async def main(input_dir: str, complex_mode: bool = False):
    """
    异步主函数 - 从场景生成对话
    
    Args:
        input_dir: 包含场景jsonl文件的目录路径
        complex_mode: 是否使用复杂模式
    """
    print("Starting dialogue generation pipeline...")
    print(f"Dialogue generation mode: {'complex' if complex_mode else 'basic'}")
    
    # 从输入目录提取时间戳（假设目录名格式为 xxxx/mmdd_hhmm）
    timestamp = os.path.basename(input_dir)
    
    # 创建输出目录
    if complex_mode:
        output_dir = os.path.join(OUTPUT_DIR, "complex")
    else:
        output_dir = os.path.join(OUTPUT_DIR, "basic")
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(QUALITY_RECORD_DIR, exist_ok=True)
    
    # 对话质量控制记录文件
    quality_record_file = os.path.join(QUALITY_RECORD_DIR, f"quality_control_{timestamp}.jsonl")
    
    # 加载场景数据
    all_scenes = await load_scenes_from_directory(input_dir)
    
    if not all_scenes:
        print("\nNo scenes found in the input directory. Exiting.")
        return
    
    # 生成对话
    print("\n" + "="*60)
    print("STAGE 2: Iterative Dialogue Generation (with quality control)")
    print("="*60)
    
    if complex_mode:
        from complex_dialogue import generate_complex_dialogues_iteratively
        all_dialogues = await generate_complex_dialogues_iteratively(all_scenes, quality_record_file)
    else:
        from basic_dialogue import generate_dialogues_iteratively
        all_dialogues = await generate_dialogues_iteratively(all_scenes, quality_record_file)

    # 写入最终输出文件
    output_file = os.path.join(output_dir, f"traindata_{timestamp}.jsonl")
    with open(output_file, 'w', encoding='utf-8') as f:
        for dialogue in all_dialogues:
            f.write(json.dumps(dialogue, ensure_ascii=False) + '\n')
    
    
    if len(all_dialogues) == 0:
        print("No dialogues generated. You can check the quality control records to see why.")
    elif len(all_dialogues) == len(all_scenes)*2:
        print(f"\nDialogue generation completed successfully! Each scene has positive and negative branches.")
        print(f"Total dialogues generated: {len(all_dialogues)}")
        print(f"Output file: {output_file}")
    else:
        print(f"Some dialogues are FAILED. You can check the quality control records to see why.")
        print(f"Total dialogues generated: {len(all_dialogues)}/{len(all_scenes)*2}")
        print(f"Output file: {output_file}")
    print(f"Dialogue quality control records saved to: {quality_record_file}")


def run_main(input_dir: str, complex_mode: bool = False):
    """
    运行异步主函数的入口
    
    Args:
        input_dir: 包含场景jsonl文件的目录路径
        complex_mode: 是否使用复杂模式
    """
    asyncio.run(main(input_dir, complex_mode))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='从场景数据生成对话训练数据')
    parser.add_argument('--input', '-i', required=True, 
                        help='输入目录路径（包含场景jsonl文件）')
    parser.add_argument('--complex', '-c', action='store_true',
                        help='生成复杂场景对话（支持意图漂移和两次提醒）')
    
    args = parser.parse_args()
    
    # 检查输入目录是否存在
    if not os.path.exists(args.input):
        print(f"错误: 输入目录不存在: {args.input}")
        exit(1)
    
    if not os.path.isdir(args.input):
        print(f"错误: 输入路径不是目录: {args.input}")
        exit(1)
    
    if args.complex:
        # 使用复杂对话生成
        run_main(args.input, True)
    else:
        # 使用简单对话生成
        run_main(args.input, False)