"""
全局配置文件
"""

# LLM API配置（默认配置）
API_CONFIG = {
    "api_key": "1637742221455659024", 
    "base_url": "https://aigc.sankuai.com/v1/openai/native",
    "model": "gpt-4.1"
}

# 阶段特定的模型配置（可以为每个阶段指定不同的模型）
STAGE_MODEL_CONFIG = {
    # 阶段1: 场景生成
    "scene_generation": {
        "api_key": "1637742221455659024",
        "base_url": "https://aigc.sankuai.com/v1/openai/native",
        "model": "gpt-4.1"
    },
    # 阶段2: 对话生成 - User Simulator
    "user_simulator": {
        "api_key": "1637742221455659024",
        "base_url": "https://aigc.sankuai.com/v1/openai/native",
        "model": "gpt-4.1"
    },
    # 阶段2: 对话生成 - Agent Simulator
    "agent_simulator": {
        "api_key": "1637742221455659024",
        "base_url": "https://aigc.sankuai.com/v1/openai/native",
        "model": "gpt-4.1"
    },
    # 阶段2: 对话生成 - User Evaluator
    "evaluator_user": {
        "api_key": "1637742221455659024",
        "base_url": "https://aigc.sankuai.com/v1/openai/native",
        "model": "gpt-4.1"
    },
    # 阶段2: 对话生成 - Agent Evaluator
    "evaluator_agent": {
        "api_key": "1637742221455659024",
        "base_url": "https://aigc.sankuai.com/v1/openai/native",
        "model": "gpt-4.1"
    },
    # 测试阶段 - 被测试模型（可配置为不同的闭源模型）
    "test_model": {
        "api_key": "sk-c4cea7b6be984c5e82238b13d0e9aae5",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "model": "qwen3-235b-a22b-instruct-2507"  # 可替换为 gemini-2.5-pro 等其他模型
    },
    # vLLM本地模型配置（用于测试本地部署或微调后的模型）
    "vllm_model": {
        "api_key": "EMPTY",  # vLLM不需要真实的API key
        "base_url": "http://localhost:8000/v1",
        "model": "qwen3-8b"  # 模型名称，需与vLLM server中的一致
    }
}

# 数据生成配置
GENERATION_CONFIG = {
    "samples_per_scenario": {
        "product_recommendation": 0,
        "job_search": 0, 
        "flight_booking": 0
        # "consult_followup_time": 0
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
    # 官方限制 30 RPM = 0.5 requests/second = 2 seconds/request
    # 设置为 2.1 秒作为安全缓冲区，防止网络抖动导致超限
    "request_interval": 0,  
    
    # 允许同时处理的任务数（即使只有 30 RPM，设置稍高的并发数可以让多个任务排队等待）
    # 建议设置在 5-10 之间，过高会占用内存且没有意义（因为会被 interval 卡住）
    "max_concurrent_requests": 20
}

# vLLM 部署配置
VLLM_CONFIG = {
    "model_path": "/Users/ivyinautumn/projects/Task-oriented_agent/local_models/qwen3-8b",  # 本地模型权重路径
    "host": "0.0.0.0",
    "port": 8000,
    "tensor_parallel_size": 1,  # GPU并行数量，根据实际GPU数量调整
    "max_model_len": 8192,  # 最大序列长度
    "gpu_memory_utilization": 0.9  # GPU显存利用率
}

# 评估配置
EVALUATION_CONFIG = {
    "max_dialogue_turns": 15,  # 最大对话轮数（总对话轮数，包括observation消息）
    "complex_max_dialogue_turns": 21,  # 复杂场景最大对话轮数（总对话轮数，包括observation消息）
    "use_vllm": False,  # 是否使用vLLM本地模型，False则使用闭源API
    "save_full_dialogue": True,  # 是否保存完整对话历史
    "temperature": 0.2,  # 测试时的生成温度
    "max_tokens": 1500
}