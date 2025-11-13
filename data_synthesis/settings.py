"""
全局配置文件
"""

# LLM API配置
API_CONFIG = {
    "api_key": "1637742221455659024", 
    "base_url": "https://aigc.sankuai.com/v1/openai/native",
    "model": "gpt-4.1"
}

# 数据生成配置
GENERATION_CONFIG = {
    "samples_per_scenario": {
        "product_recommendation": 1,
        "job_search": 1, 
        "flight_booking": 1,
        "consult_followup_time": 1
    },
    # LLM生成参数
    "scene_generation": {
        "temperature": 0.7,
        "max_tokens": 2000
    },
    "dialogue_generation": {
        "temperature": 0.2,
        "max_tokens": 4000,
        "max_retries": 3
    }
}

# 并发控制配置
CONCURRENCY_CONFIG = {
    "max_concurrent_requests": 25,  # 略小于30RPM以保险
    "request_interval": 2.1  # 秒，确保不超过30RPM
}