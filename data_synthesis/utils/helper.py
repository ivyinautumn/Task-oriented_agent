import asyncio
import time
import aiohttp
from typing import Optional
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
