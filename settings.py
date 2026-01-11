"""
全局配置文件
"""

# 默认API配置（用于数据生成阶段）
API_CONFIG = {
    "api_key": "Please input your API key", 
    "base_url": "https://api.openai.com/v1",
    "model": "gpt-4.1"
}

# 阶段特定的模型配置（可以为每个阶段指定不同的模型）
STAGE_MODEL_CONFIG = {
    # ------------数据生成阶段-------------
    # 阶段1: 场景生成
    "scene_generation": {
        "api_key": "Please input your API key", 
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-4.1"
    },
    # 阶段2: 对话生成 - User Simulator
    "user_simulator": {
        "api_key": "Please input your API key", 
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-4.1"
    },
    # 阶段2: 对话生成 - Agent Simulator
    "agent_simulator": {
        "api_key": "Please input your API key", 
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-4.1"
    },
    # 阶段2: 对话生成 - User Quality Control
    "quality_control_user": {
        "api_key": "Please input your API key", 
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-4.1"
    },
    # 阶段2: 对话生成 - Agent Quality Control
    "quality_control_agent": {
        "api_key": "Please input your API key", 
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-4.1"
    },

    # ----------------测试阶段----------------
    # 在线API模型配置（可配置为不同的在线API模型）
    "online_model": {
        "api_key": "Please input your API key", 
        "base_url": "https://api.openai.com/v1",
        "model": ""
    },
    # vLLM本地模型配置（用于测试本地部署或微调后的模型）
    "local_model": {
        "api_key": "EMPTY",  # vLLM不需要真实的API key
        "base_url": "http://0.0.0.0:8001/v1", # 与VLLM_CONFIG中的base_url的host和port一致
        "model": "XXX-Finetuned"  # 模型名称，可以随意命名但最好不要包含特殊字符
    }
}

# 数据生成配置
GENERATION_CONFIG = {
    "samples_per_scenario": {
        "product_recommendation": 0,
        "job_search": 0, 
        "flight_booking": 0
    },
    "samples_per_scenario_test": {
        "house_hunting": 0,
        "car_purchase": 0,
        "ticket_booking": 0
    },
    # 场景生成中的LLM参数
    "scene_generation": {
        "temperature": 0.7,
        "max_tokens": 2000
    }
}

# 并发控制配置
CONCURRENCY_CONFIG = {
    # 官方限制 30 RPM = 0.5 requests/second = 2 seconds/request
    # 设置为 2.1 秒作为安全缓冲区，防止网络抖动导致超限
    "request_interval": 4,  
    "request_interval_agent": 4,
    
    # 允许同时处理的任务数（即使只有 30 RPM，设置稍高的并发数可以让多个任务排队等待）
    # 建议设置在 5-10 之间，过高会占用内存且没有意义（因为会被 interval 卡住）
    "max_concurrent_requests": 2
}

# vLLM 部署配置
VLLM_CONFIG = {
    "model_path": "path/to/local_models/XXX-Finetuned",  # 本地模型权重路径
    "host": "0.0.0.0",
    "port": 8001, # 不使用已占用端口即可
    "tensor_parallel_size": 2,  # GPU并行数量，根据实际GPU数量调整
    "max_model_len": 7000,  # 最大序列长度
    "gpu_memory_utilization": 0.9  # GPU显存利用率
}

# 评估配置
EVALUATION_CONFIG = {
    "max_dialogue_turns": 16,  # 最大对话轮数（总对话轮数，包括observation消息）
    "complex_max_dialogue_turns": 22,  # 复杂场景最大对话轮数（总对话轮数，包括observation消息）
    "save_full_dialogue": True,  # 是否保存完整对话历史
    "temperature": 0.2,  # 测试时的生成温度
    "max_tokens": 1500
}

# (Optional) Cost configuration
COST_CONFIG = {
    "user_simulator_prompt_cost": 14.4,
    "user_simulator_completion_cost": 57.6,
    "agent_simulator_prompt_cost": 14.4,
    "agent_simulator_completion_cost": 57.6
}