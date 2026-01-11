"""
vLLM 本地模型服务器启动脚本

作用：
- 读取 `settings.VLLM_CONFIG` 里的默认配置
- 支持通过命令行参数覆盖模型路径、端口等
- 调用 vLLM 自带的 OpenAI 接口服务器（`vllm.entrypoints.openai.api_server`）

使用示例（在容器或本机）：

1）使用 settings.py 里的默认 VLLM_CONFIG：
    python vllm_server.py

2）手动指定微调后的 8B 模型：
    python vllm_server.py --model /path/to/qwen3-8b-finetuned

3）手动指定 32B 模型，并调整显存占用：
    python vllm_server.py \\
        --model /path/to/qwen3-32b-finetuned \\
        --port 8000 \\
        --tensor-parallel-size 2 \\
        --max-model-len 8192 \\
        --gpu-memory-utilization 0.85
"""

import argparse
import subprocess
import sys

from settings import VLLM_CONFIG, STAGE_MODEL_CONFIG

def build_cmd(
    model_path: str,
    host: str,
    port: int,
    tensor_parallel_size: int,
    max_model_len: int,
    gpu_memory_utilization: float,
    served_model_name: str,
) -> list:
    """
    构造启动 vLLM OpenAI 兼容服务器的命令行。

    这里直接调用：
        python -m vllm.entrypoints.openai.api_server ...
    要求容器 / 环境中已经安装好 vllm（例如 vllm>=0.4.2）。
    """
    cmd = [
        sys.executable,
        "-m",
        "vllm.entrypoints.openai.api_server",
        "--model",
        model_path,
        "--host",
        host,
        "--port",
        str(port),
        "--tensor-parallel-size",
        str(tensor_parallel_size),
        "--max-model-len",
        str(max_model_len),
        "--gpu-memory-utilization",
        str(gpu_memory_utilization),
        "--served-model-name",
        served_model_name,
    ]
    return cmd

def main():
    parser = argparse.ArgumentParser(description="启动 vLLM OpenAI 接口服务器")
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="本地模型路径（默认为 settings.VLLM_CONFIG['model_path']）",
    )
    parser.add_argument(
        "--host",
        type=str,
        default=None,
        help="监听地址（默认 0.0.0.0）",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help="服务端口（默认 8000）",
    )
    parser.add_argument(
        "--tensor-parallel-size",
        type=int,
        default=None,
        help="张量并行 GPU 数量（默认 1）",
    )
    parser.add_argument(
        "--max-model-len",
        type=int,
        default=None,
        help="最大序列长度（默认 4096）",
    )
    parser.add_argument(
        "--gpu-memory-utilization",
        type=float,
        default=None,
        help="GPU 显存利用率（默认 0.9）",
    )
    parser.add_argument(
        "--served-model-name",
        type=str,
        default=None,
        help="服务模型名称（默认 None）",
    )

    args = parser.parse_args()

    model_path = args.model or VLLM_CONFIG["model_path"]
    host = args.host or VLLM_CONFIG["host"]
    port = args.port or VLLM_CONFIG["port"]
    tensor_parallel_size = args.tensor_parallel_size or VLLM_CONFIG["tensor_parallel_size"]
    max_model_len = args.max_model_len or VLLM_CONFIG["max_model_len"]
    gpu_memory_utilization = (
        args.gpu_memory_utilization or VLLM_CONFIG["gpu_memory_utilization"]
    )
    served_model_name = args.served_model_name or STAGE_MODEL_CONFIG["local_model"]["model"]

    print("\n=====================================================================")
    print("启动 vLLM OpenAI 接口服务器")
    print("---------------------------------------------------------------------")
    print(f"模型路径:           {model_path}")
    print(f"Host:               {host}")
    print(f"Port:               {port}")
    print(f"Tensor Parallel:    {tensor_parallel_size}")
    print(f"Max Model Len:      {max_model_len}")
    print(f"GPU Memory Util:    {gpu_memory_utilization}")
    print("=====================================================================\n")

    cmd = build_cmd(
        model_path=model_path,
        host=host,
        port=port,
        tensor_parallel_size=tensor_parallel_size,
        max_model_len=max_model_len,
        gpu_memory_utilization=gpu_memory_utilization,
        served_model_name=served_model_name,
    )

    print("即将执行命令：")
    print(" ".join(cmd))
    print("\n（提示：如启动失败，可检查：CUDA、显存、模型路径、vLLM 版本等）\n")

    # 阻塞式运行，直到服务器进程退出
    subprocess.run(cmd, check=True)

if __name__ == "__main__":
    main()