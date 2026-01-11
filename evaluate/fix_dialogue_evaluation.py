"""
简单/复杂对话场景的混合评估流程
用于测试 proactive agent 模型在混合场景（简单+复杂）中的任务完成能力
"""

import os
import sys
import json
import asyncio
import argparse
from datetime import datetime
from typing import List, Dict, Tuple

# 获取当前脚本的绝对路径
current_dir = os.path.dirname(os.path.abspath(__file__))
# 获取项目根目录的路径（从evaluate往上一级）
project_root = os.path.abspath(os.path.join(current_dir, '..'))

# 将项目根目录添加到sys.path（必须在import之前）
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from evaluate.basic_dialogue_evaluation import DialogueEvaluator
from evaluate.complex_dialogue_evaluation import ComplexDialogueEvaluator

# 定义输出目录
STATS_DIR = "evaluate/results/merged"
STATS_SIMPLE_DIR = "evaluate/results/basic"
STATS_COMPLEX_DIR = "evaluate/results/complex"

async def load_scenes_from_directory(input_dir: str) -> Tuple[List[Dict], List[Dict]]:
    """
    从指定目录加载所有场景数据，并区分简单和复杂场景
    
    Args:
        input_dir: 包含场景jsonl文件的目录路径
    Returns:
        (simple_scenes, complex_scenes)
    """
    print(f"Loading scenes from directory: {input_dir}")
    
    simple_scenes = []
    complex_scenes = []
    
    if not os.path.exists(input_dir):
        print(f"Error: Directory {input_dir} does not exist.")
        return [], []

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
                            # 根据 intention_shift 字段区分复杂场景
                            if 'intention_shift' in scene and scene.get('intention_shift'):
                                complex_scenes.append(scene)
                            else:
                                simple_scenes.append(scene)
                        except json.JSONDecodeError as e:
                            print(f"    Warning: Failed to parse line in {filename}: {e}")
    
    print(f"Total scenes loaded: {len(simple_scenes) + len(complex_scenes)}")
    print(f"  - Simple Scenes: {len(simple_scenes)}")
    print(f"  - Complex Scenes: {len(complex_scenes)}")
    
    return simple_scenes, complex_scenes

def save_results(results: List[Dict], filepath: str):
    """保存详细评估结果"""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, 'w', encoding='utf-8') as f:
        for result in results:
            f.write(json.dumps(result, ensure_ascii=False) + '\n')
    print(f"Results saved to: {filepath}")

def print_combined_statistics(simple_evaluator: DialogueEvaluator, complex_evaluator: ComplexDialogueEvaluator, output_file: str = None):
    """打印并保存合并后的统计结果"""
    
    s_stats = simple_evaluator.stats
    c_stats = complex_evaluator.stats

    lines = []
    lines.append("\n\n" + "="*70)
    lines.append("COMBINED EVALUATION STATISTICS (SIMPLE + COMPLEX)")
    lines.append("="*70)
    
    # --- Simple Scenes Summary ---
    lines.append("\n[SIMPLE SCENES SUMMARY]")
    s_pos_total = s_stats["positive_samples"]["total"]
    s_pos_success = s_stats["positive_samples"]["success"]
    s_neg_total = s_stats["negative_samples"]["total"]
    s_neg_success = s_stats["negative_samples"]["success"]
    s_total = s_pos_total + s_neg_total
    s_success = s_pos_success + s_neg_success
    
    lines.append(f"  Total Simple Samples: {s_total}")
    lines.append(f"  Simple Success Rate: {s_success/s_total*100:.2f}%" if s_total > 0 else "  N/A")
    lines.append(f"    - Positive Task Completion: {s_pos_success}/{s_pos_total} ({s_pos_success/s_pos_total*100:.2f}%)" if s_pos_total > 0 else f"    - Positive: 0/0")
    lines.append(f"    - Negative Silence Accuracy: {s_neg_success}/{s_neg_total} ({s_neg_success/s_neg_total*100:.2f}%)" if s_neg_total > 0 else f"    - Negative: 0/0")

    # --- Complex Scenes Summary ---
    lines.append("\n[COMPLEX SCENES SUMMARY]")
    c_pos_total = c_stats["positive_samples"]["total"]
    c_pos_success = c_stats["positive_samples"]["success"]
    c_neg_total = c_stats["negative_samples"]["total"]
    c_neg_success = c_stats["negative_samples"]["success"]
    c_total = c_pos_total + c_neg_total
    c_success = c_pos_success + c_neg_success
    
    lines.append(f"  Total Complex Samples: {c_total}")
    lines.append(f"  Complex Success Rate: {c_success/c_total*100:.2f}%" if c_total > 0 else "  N/A")
    lines.append(f"    - Positive Task Completion: {c_pos_success}/{c_pos_total} ({c_pos_success/c_pos_total*100:.2f}%)" if c_pos_total > 0 else f"    - Positive: 0/0")
    lines.append(f"    - Negative Silence Accuracy: {c_neg_success}/{c_neg_total} ({c_neg_success/c_neg_total*100:.2f}%)" if c_neg_total > 0 else f"    - Negative: 0/0")

    # --- Overall Summary ---
    lines.append("\n[OVERALL PERFORMANCE]")
    total_samples = s_total + c_total
    total_success = s_success + c_success
    total_pos_total = s_pos_total + c_pos_total
    total_pos_success = s_pos_success + c_pos_success
    total_neg_total = s_neg_total + c_neg_total
    total_neg_success = s_neg_success + c_neg_success
    
    lines.append(f"  GRAND TOTAL SAMPLES: {total_samples}")
    lines.append(f"  OVERALL SUCCESS RATE: {total_success/total_samples*100:.2f}%" if total_samples > 0 else "  N/A")
    lines.append(f"    - Overall Positive Success: {total_pos_success}/{total_pos_total} ({total_pos_success/total_pos_total*100:.2f}%)" if total_pos_total > 0 else "    - Overall Positive: 0/0")
    lines.append(f"    - Overall Negative Success: {total_neg_success}/{total_neg_total} ({total_neg_success/total_neg_total*100:.2f}%)" if total_neg_total > 0 else "    - Overall Negative: 0/0")
    
    # --- Behavioral Metrics ---
    lines.append("\n[OVERALL BEHAVIORAL METRICS]")
    all_action_acc = s_stats["action_accuracy"] + c_stats["action_accuracy"]
    all_status_acc = s_stats["status_accuracy"] + c_stats["status_accuracy"]
    
    if all_action_acc:
        avg_action_acc = sum(all_action_acc) / len(all_action_acc)
        lines.append(f"  Average Action Accuracy: {avg_action_acc*100:.2f}%")
    
    if all_status_acc:
        avg_status_acc = sum(all_status_acc) / len(all_status_acc)
        lines.append(f"  Average Status Accuracy: {avg_status_acc*100:.2f}%")
        
    lines.append("="*70 + "\n")
    
    # 打印到控制台
    # print('\n'.join(lines))
    
    # 写入文件
    if output_file:
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
        print(f"Combined statistics saved to: {output_file}")

    # --- Token Usage ---
    print("\n[COMBINED TOKEN USAGE]")
    s_tokens = simple_evaluator.token_stats
    c_tokens = complex_evaluator.token_stats
    
    total_prompt = s_tokens['user_simulator']['prompt_tokens'] + c_tokens['user_simulator']['prompt_tokens']  # + \
                #    s_tokens['agent_simulator']['prompt_tokens'] + c_tokens['agent_simulator']['prompt_tokens']
    total_completion = s_tokens['user_simulator']['completion_tokens'] + c_tokens['user_simulator']['completion_tokens']  # + \
                    #    s_tokens['agent_simulator']['completion_tokens'] + c_tokens['agent_simulator']['completion_tokens']
    
    print(f"  Total Prompt Tokens:     {total_prompt:,};       cost: {total_prompt / 1000000 * 14.4:.2f} ¥")
    print(f"  Total Completion Tokens: {total_completion:,};      cost: {total_completion / 1000000 * 57.6:.2f} ¥")
    print(f"  Total Tokens:            {total_prompt + total_completion:,}; Total cost: {total_prompt / 1000000 * 14.4 + total_completion / 1000000 * 57.6:.2f} ¥")

    # 追加写入 token_consumption.txt
    try:
        token_file = os.path.join(project_root, "token_consumption.txt")
        with open(token_file, "a", encoding="utf-8") as f:
            f.write("\n" + "="*45 + "\n")
            f.write("MIXED EVALUATION TOKEN USAGE STATISTICS\n")
            f.write("="*45 + "\n")
            
            # 统计 user_simulator 和 agent_simulator 的花费 (通常这是评估成本的大头)
            s_user = s_tokens['user_simulator']
            c_user = c_tokens['user_simulator']
            s_agent = s_tokens['agent_simulator']
            c_agent = c_tokens['agent_simulator']
            
            total_user_prompt = s_user['prompt_tokens'] + c_user['prompt_tokens']
            total_user_completion = s_user['completion_tokens'] + c_user['completion_tokens']
            total_agent_prompt = s_agent['prompt_tokens'] + c_agent['prompt_tokens']
            total_agent_completion = s_agent['completion_tokens'] + c_agent['completion_tokens']
            
            # 沿用原脚本的价格参数
            input_cost = total_user_prompt / 1000000 * 14.4
            output_cost = total_user_completion / 1000000 * 57.6
            agent_input_cost = total_agent_prompt / 1000000 * 21.6
            agent_output_cost = total_agent_completion / 1000000 * 108
            
            f.write(f"user_simulator Prompt Tokens:     {total_user_prompt:,} cost: {input_cost:.2f} ¥\n")
            f.write(f"user_simulator Completion Tokens: {total_user_completion:,} cost: {output_cost:.2f} ¥\n")
            f.write(f"agent_simulator Prompt Tokens:     {total_agent_prompt:,} cost: {agent_input_cost:.2f} ¥\n")
            f.write(f"agent_simulator Completion Tokens: {total_agent_completion:,} cost: {agent_output_cost:.2f} ¥\n")
            f.write(f"\nuser_simulator total cost: {input_cost + output_cost:.2f} ¥,\nagent_simulator total cost: {agent_input_cost + agent_output_cost:.2f} ¥,\ntotal cost: {input_cost + output_cost + agent_input_cost + agent_output_cost:.2f} ¥\n")
            
    except Exception as e:
        print(f"Warning: Failed to write token statistics: {e}")


async def main(input_dir: str, use_vllm: bool = False, output_suffix: str = None):
    """
    异步主函数 - 混合评估流程
    """
    print("\n" + "="*70)
    print("MIXED SCENARIO EVALUATION PIPELINE (SIMPLE + COMPLEX)")
    print("="*70)
    print(f"Model Type: {'vLLM Local Model' if use_vllm else 'Online API Model'}")
    print(f"Input Directory: {input_dir}")
    print("="*70 + "\n")
    
    # 1. 加载并分类场景
    simple_scenes, complex_scenes = await load_scenes_from_directory(input_dir)
    
    if not simple_scenes and not complex_scenes:
        print("No scenes found. Exiting.")
        return

    # 2. 初始化评估器
    simple_evaluator = DialogueEvaluator(use_vllm=use_vllm)
    complex_evaluator = ComplexDialogueEvaluator(use_vllm=use_vllm)
    
    # 3. 执行评估
    # 并发执行简单和复杂场景的评估
    print("\n" + ">"*30 + " STARTING CONCURRENT EVALUATION (SIMPLE + COMPLEX) " + "<"*30 + "\n")
    
    simple_task = asyncio.create_task(simple_evaluator.evaluate_scenes(simple_scenes)) if simple_scenes else None
    complex_task = asyncio.create_task(complex_evaluator.evaluate_scenes(complex_scenes)) if complex_scenes else None
    
    simple_results = []
    complex_results = []
    
    if simple_task:
        simple_results = await simple_task
    if complex_task:
        complex_results = await complex_task

    # 4. 保存详细结果
    timestamp = datetime.now().strftime("%m%d_%H%M")
    model_name = simple_evaluator.model_config['model']
    suffix_str = f"_{output_suffix}" if output_suffix else ""
    
    # 分别保存到各自的目录
    if simple_results:
        # 保存到 evaluate/detailed_info/basic
        basic_info_dir = "evaluate/detailed_info/basic"
        os.makedirs(basic_info_dir, exist_ok=True)
        simple_out_file = os.path.join(basic_info_dir, f"{model_name}{suffix_str}_{timestamp}.jsonl")
        save_results(simple_results, simple_out_file)
        
    if complex_results:
        # 保存到 evaluate/detailed_info/complex
        complex_info_dir = "evaluate/detailed_info/complex"
        os.makedirs(complex_info_dir, exist_ok=True)
        complex_out_file = os.path.join(complex_info_dir, f"{model_name}{suffix_str}_{timestamp}.jsonl")
        save_results(complex_results, complex_out_file)

    os.makedirs(STATS_SIMPLE_DIR, exist_ok=True)
    os.makedirs(STATS_COMPLEX_DIR, exist_ok=True)
    stats_simple_file = os.path.join(STATS_SIMPLE_DIR, f"{model_name}_{timestamp}.txt")
    stats_complex_file = os.path.join(STATS_COMPLEX_DIR, f"{model_name}_{timestamp}.txt")
    simple_evaluator.print_statistics(output_file=stats_simple_file)
    complex_evaluator.print_statistics(output_file=stats_complex_file)
    
    # 5. 打印并保存合并统计到 merged 目录
    combined_stats_file = os.path.join(STATS_DIR, f"{model_name}{suffix_str}_{timestamp}.txt")
    print_combined_statistics(simple_evaluator, complex_evaluator, output_file=combined_stats_file)
    
    # 打印最终指引
    print("\n" + "="*70)
    print("EVALUATION COMPLETED")
    print("="*70)
    if simple_results:
        print(f"Simple detailed results:  {simple_out_file}")
    if complex_results:
        print(f"Complex detailed results: {complex_out_file}")
    print(f"Combined statistics:      {combined_stats_file}")
    print("="*70 + "\n")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='评估 Proactive Agent 模型在混合场景中的任务完成能力')
    parser.add_argument('--input', '-i', required=True, help='包含场景jsonl文件的输入目录')
    parser.add_argument('--vllm', '-v', action='store_true', help='使用vLLM本地模型而非在线API')
    parser.add_argument('--output-suffix', '-o', help='输出文件后缀（可选）')
    
    args = parser.parse_args()
    
    if not os.path.exists(args.input):
        print(f"错误: 输入目录不存在: {args.input}")
        exit(1)
    
    asyncio.run(main(args.input, use_vllm=args.vllm, output_suffix=args.output_suffix))
