"""
生成"主动问询阶段"测试集
保留对话1-6轮，移除第7轮assistant回复
expected_output包含第7轮assistant的 proactive_action 和 trigger_condition
"""

import json
import os
from pathlib import Path
from typing import Optional, Dict, List

INPUT_FILE = "/Users/ivyinautumn/projects/Task-oriented_agent/data_synthesis/traindata/train_data_1112_1530.jsonl"
OUTPUT_DIR = "data_synthesis/testdata"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "test_proactive_inquiry.jsonl")

def validate_and_process(dialogue_obj: Dict) -> Optional[Dict]:
    """
    验证并处理单个对话对象
    - 检查对话轮数是否≥7
    - 检查trigger_type是否有效
    - 提取期望输出（第7轮agent回复）
    """
    conversations = dialogue_obj.get("conversations", [])
    
    # 验证对话轮数
    if len(conversations) < 7:
        return None
    
    # 验证第6轮user存在（index 5）
    if conversations[5].get("role") != "user":
        return None
    
    # 验证第7轮assistant存在且结构完整（index 6）
    if conversations[6].get("role") != "assistant":
        return None
    
    turn_7_content = conversations[6].get("content", "")
    if not turn_7_content:
        return None
    
    try:
        # 解析第7轮assistant的JSON内容（期望输出）
        turn_7_data = json.loads(turn_7_content)
        
        # 验证必要字段
        if "proactive_action" not in turn_7_data or "trigger_condition" not in turn_7_data:
            return None
        
        proactive_action = turn_7_data.get("proactive_action")
        trigger_condition = turn_7_data.get("trigger_condition", {})
        response_text = turn_7_data.get("response_text", "")
        
        # 验证trigger_condition包含type和value
        if not isinstance(trigger_condition, dict):
            return None
        if "type" not in trigger_condition or "value" not in trigger_condition:
            return None
        
        # 验证trigger_type有效
        trigger_type = trigger_condition.get("type")
        if trigger_type not in ["EVENT", "TIME", "null"]:
            return None
        
        # 构造测试样本：保留1-6轮对话
        test_sample = {
            "conversations": conversations[:6],  # 只保留前6轮
            "expected_output": {
                "proactive_action": proactive_action,
                "trigger_condition": {
                    "type": trigger_condition.get("type"),
                    "value": trigger_condition.get("value")
                },
                "response_text": response_text  # 包含期望的回复文本用于评估相关性
            },
            "scenario_name": dialogue_obj.get("scenario_name", "unknown")
        }
        
        return test_sample
        
    except json.JSONDecodeError:
        return None

def main():
    """主处理函数"""
    if not os.path.exists(INPUT_FILE):
        print(f"❌ 错误: 输入文件不存在 {INPUT_FILE}")
        return
    
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    processed_count = 0
    skipped_count = 0
    
    print(f"📖 开始读取训练数据: {INPUT_FILE}")
    
    with open(INPUT_FILE, 'r') as infile, open(OUTPUT_FILE, 'w') as outfile:
        for line_num, line in enumerate(infile, 1):
            if not line.strip():
                continue
            
            try:
                dialogue_obj = json.loads(line)
                test_sample = validate_and_process(dialogue_obj)
                
                if test_sample:
                    outfile.write(json.dumps(test_sample) + '\n')
                    processed_count += 1
                    if processed_count % 50 == 0:
                        print(f"✅ 已处理: {processed_count} 个样本")
                else:
                    skipped_count += 1
                    
            except json.JSONDecodeError as e:
                print(f"⚠️  第{line_num}行: JSON解析失败 {e}")
                skipped_count += 1
            except Exception as e:
                print(f"⚠️  第{line_num}行: 处理失败 {e}")
                skipped_count += 1
    
    print(f"\n" + "="*60)
    print(f"✅ 完成!")
    print(f"   成功处理: {processed_count} 个样本")
    print(f"   跳过: {skipped_count} 个样本")
    print(f"   输出文件: {OUTPUT_FILE}")
    print("="*60)

if __name__ == "__main__":
    main()