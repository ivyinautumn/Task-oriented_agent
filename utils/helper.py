import os
import asyncio
import time
import aiohttp
import json
from typing import List, Dict, Optional
from settings import CONCURRENCY_CONFIG, STAGE_MODEL_CONFIG, API_CONFIG

class AsyncLLMClient:
    """异步LLM客户端，支持并发控制"""

    def __init__(self):
        self.semaphore = asyncio.Semaphore(CONCURRENCY_CONFIG["max_concurrent_requests"])
        self.last_request_time = 0
        self.request_interval = CONCURRENCY_CONFIG["request_interval"]
        self.token_stats = {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
            "calls": 0
        }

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

            # print("--- Sending Prompt to LLM API ---")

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

                            # Collect token usage statistics
                            if "usage" in result:
                                self.token_stats["prompt_tokens"] += result["usage"].get("prompt_tokens", 0)
                                self.token_stats["completion_tokens"] += result["usage"].get("completion_tokens", 0)
                                self.token_stats["total_tokens"] += result["usage"].get("total_tokens", 0)
                                self.token_stats["calls"] += 1

                            response_text = result["choices"][0]["message"]["content"]
                            # print("--- LLM Response Received ---")
                            return response_text
                        else:
                            print(f"API Error: {response.status}")
                            return None
            except Exception as e:
                print(f"!!! ERROR: An error occurred while calling the LLM API: {e} !!!")
                return None

    def print_token_statistics(self):
        """Print token usage statistics"""
        print("\n" + "="*70)
        print("TOKEN USAGE STATISTICS")
        print("="*70)
        
        for k, v in self.token_stats.items():
            print(k, ": ", v)

        # 将项目根目录添加到sys.path
        project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
        
        with open(f"{project_root}/token_consumption.txt", "a") as f:
            f.write("\n" + "="*45 + "\n")
            f.write("SCENES GENERATION TOKEN USAGE STATISTICS\n")
            f.write("="*45 + "\n")
            input_cost = self.token_stats['prompt_tokens'] /1000000 * 14.4
            output_cost = self.token_stats['completion_tokens'] /1000000 * 57.6
            f.write(f"prompt_tokens: {self.token_stats['prompt_tokens']:,}, cost: {input_cost:.2f} ¥\n")
            f.write(f"completion_tokens: {self.token_stats['completion_tokens']:,}, cost: {output_cost:.2f} ¥\n")
            f.write(f"total cost: {input_cost + output_cost:.2f} ¥\n")

async def load_scenes(input_dir: str, simple_mode: bool = True) -> List[Dict]:
    """Load scenes data from the directory"""
    print(f"Loading {'simple' if simple_mode else 'complex'} scenes from: {input_dir}")

    # Define filtering strategy
    if simple_mode:
        def _should_keep(scene: Dict) -> bool:
            return True  # Simple mode: keep all
    else:
        def _should_keep(scene: Dict) -> bool:
            required_keys = ['intention_shift', 'intention_shifted_external_data', 'intention_shifted_external_data_negative']
            return all(key in scene for key in required_keys)
    
    all_scenes = []
    for filename in os.listdir(input_dir):
        if filename.endswith('.jsonl'):
            filepath = os.path.join(input_dir, filename)
            print(f"  Reading: {filename}")
            
            with open(filepath, 'r', encoding='utf-8') as f:
                i = 0
                for line in f:
                    if line := line.strip():
                        i += 1
                        try:
                            scene = json.loads(line)
                            if _should_keep(scene):
                                all_scenes.append(scene)
                            elif not simple_mode:
                                print(f"    Warning: No.{i} sample in missing necessary field for complex cases, skipping")
                        except json.JSONDecodeError as e:
                            print(f"    Warning: Failed to parse No.{i} sample, skipping. Reason: {e}")
    
    print(f"Loaded  {'simple' if simple_mode else 'complex'} scenes / Total scenes: {len(all_scenes)} / {i}")
    return all_scenes

def extract_json(text: str) -> Optional[Dict]:
    """Extract JSON from text"""
    try:
        if '```json' in text:
            text = text.split('```json')[1].split('```')[0].strip()
        elif '```' in text:
            text = text.split('```')[1].split('```')[0].strip()

        if not text.strip().startswith('{'):
            start = text.find('{')
            if start == -1: return text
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
    except Exception:
        return text

def print_statistics(stats: Dict, output_file: str = None):
    """Save statistics to file"""
    lines = []
    
    lines.append("="*70)
    lines.append("EVALUATION STATISTICS")
    lines.append("="*70)
    
    pos_total = stats["positive_samples"]["total"]
    pos_success = stats["positive_samples"]["success"]
    neg_total = stats["negative_samples"]["total"]
    neg_success = stats["negative_samples"]["success"]
    
    lines.append("\n[POSITIVE SAMPLES - Task Completion]")
    lines.append(f"  Total: {pos_total}")
    lines.append(f"  Success: {pos_success}")
    lines.append(f"  Task Completion Rate: {pos_success/pos_total*100:.2f}%" if pos_total > 0 else "  N/A")
    
    if stats["positive_samples"]["failed_reasons"]:
        lines.append("  Failed Reasons:")
        for reason in set(stats["positive_samples"]["failed_reasons"]):
            count = stats["positive_samples"]["failed_reasons"].count(reason)
            lines.append(f"    - {reason}: {count}")
    
    lines.append("\n[NEGATIVE SAMPLES - Silence Accuracy]")
    lines.append(f"  Total: {neg_total}")
    lines.append(f"  Success (Correct Silence): {neg_success}")
    lines.append(f"  Silence Accuracy: {neg_success/neg_total*100:.2f}%" if neg_total > 0 else "  N/A")
    
    if stats["negative_samples"]["failed_reasons"]:
        lines.append("  Failed Reasons:")
        for reason in set(stats["negative_samples"]["failed_reasons"]):
            count = stats["negative_samples"]["failed_reasons"].count(reason)
            lines.append(f"    - {reason}: {count}")
    
    lines.append("\n[OVERALL]")
    total = pos_total + neg_total
    success = pos_success + neg_success
    lines.append(f"  Total Samples: {total}")
    lines.append(f"  Overall Success: {success}")
    lines.append(f"  Overall Accuracy: {success/total*100:.2f}%" if total > 0 else "  N/A")
    
    # 计算平均准确率
    if stats["action_accuracy"]:
        avg_action_acc = sum(stats["action_accuracy"]) / len(stats["action_accuracy"])
        lines.append("\n[BEHAVIORAL METRICS]")
        lines.append(f"  Average Action Accuracy: {avg_action_acc*100:.2f}%")
    
    if stats["status_accuracy"]:
        avg_status_acc = sum(stats["status_accuracy"]) / len(stats["status_accuracy"])
        lines.append(f"  Average Status Accuracy: {avg_status_acc*100:.2f}%")
    
    lines.append("="*70 + "\n")
    
    # save to file
    if output_file:
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))

def print_token_statistics(output_dir: str, token_stats: Dict, cost_config: Dict, simple_mode: bool = True):
    """Print token usage statistics"""
    print(
        "\n" + "="*70 + "\n",
        "TOKEN USAGE STATISTICS\n",
        "="*70 + "\n",
        sep=""
    )
    
    total_prompt = 0
    total_completion = 0
    total_all = 0
    total_calls = 0
    
    for stage, stats in token_stats.items():
        if stats["calls"] > 0:
            print(
                f"\n{stage.upper().replace('_', ' ')}:\n",
                f"  API Calls:         {stats['calls']}\n",
                f"  Prompt Tokens:     {stats['prompt_tokens']:,}\n",
                f"  Completion Tokens: {stats['completion_tokens']:,}\n",
                f"  Total Tokens:      {stats['total_tokens']:,}\n",
                sep=""
            )
            
            total_prompt += stats["prompt_tokens"]
            total_completion += stats["completion_tokens"]
            total_all += stats["total_tokens"]
            total_calls += stats["calls"]
    
    print(
        "\n" + "-"*70 + "\n",
        f"  Total API Calls:         {total_calls}\n",
        "OVERALL STATISTICS:\n",
        f"  Total Prompt Tokens:     {total_prompt:,}\n",
        f"  Total Completion Tokens: {total_completion:,}\n",
        f"  Total Tokens:            {total_all:,}\n",
        "-"*70 + "\n",
        sep=""
    )

    with open(f"{output_dir}/token_consumption.txt", "a") as f:
        f.write("="*45 + "\n")
        f.write(f"{'SIMPLE' if simple_mode else 'COMPLEX'} DIALOGUES EVALUATION TOKEN USAGE STATISTICS\n")
        f.write("="*45 + "\n")
        input_cost = token_stats['user_simulator']['prompt_tokens'] /1000000 * cost_config['user_simulator_prompt_cost']
        output_cost = token_stats['user_simulator']['completion_tokens'] /1000000 * cost_config['user_simulator_completion_cost']
        agent_input_cost = token_stats['agent_simulator']['prompt_tokens'] /1000000 * cost_config['agent_simulator_prompt_cost']
        agent_output_cost = token_stats['agent_simulator']['completion_tokens'] /1000000 * cost_config['agent_simulator_completion_cost']
        f.write(f"user_simulator Prompt Tokens:      {token_stats['user_simulator']['prompt_tokens']:,} cost: {input_cost:.2f}\n")
        f.write(f"user_simulator Completion Tokens:  {token_stats['user_simulator']['completion_tokens']:,} cost: {output_cost:.2f}\n")
        f.write(f"agent_simulator Prompt Tokens:     {token_stats['agent_simulator']['prompt_tokens']:,} cost: {agent_input_cost:.2f}\n")
        f.write(f"agent_simulator Completion Tokens: {token_stats['agent_simulator']['completion_tokens']:,} cost: {agent_output_cost:.2f}\n")
        f.write(f"Total Cost: {input_cost + output_cost + agent_input_cost + agent_output_cost:.2f}\n")