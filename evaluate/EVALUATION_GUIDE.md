# Proactive Agent 评估指南

本文档说明如何使用评估流程测试 Proactive Agent 模型的任务完成能力。

## 目录结构

```
Task-oriented_agent/
├── data_synthesis/
│   ├── generated_scenes/                # 测试场景数据
├── evaluate/
│   ├── dialogue_evaluation_pipeline.py  # 评估主脚本
│   └──  EVALUATION_GUIDE.md             # 评估指南
├── settings.py                          # 配置文件
├── vllm_server.py                       # vLLM服务器启动脚本
├── evaluation_results/                  # 评估结果输出目录（自动创建）
└── local_models/                        # 本地模型存放目录
    └── qwen3-8b/                        # 示例模型
```

## 快速开始

### 1. 测试闭源API模型（如 GPT-4.1, Gemini-2.5-Pro）

```bash
# 使用默认配置测试（使用 gpt-4.1）
python evaluate/dialogue_evaluation_pipeline.py \
    --input data_synthesis/generated_scenes/1127_1611

# 指定输出文件后缀
python evaluate/dialogue_evaluation_pipeline.py \
    --input data_synthesis/generated_scenes/1127_1611 \
    --output-suffix gpt4.1
```

**配置不同的闭源模型：**

编辑 `settings.py`，修改 `test_model` 配置：

```python
"test_model": {
    "api_key": "your_api_key",
    "base_url": "https://api.openai.com/v1",  # 或其他API endpoint
    "model": "gemini-2.5-pro"  # 修改为目标模型
}
```

### 2. 测试本地模型（使用 vLLM）

#### 步骤 1: 准备模型

```bash
# 创建本地模型目录
mkdir -p local_models

# 下载模型（示例：使用 Hugging Face）
# 选项A: 使用 git lfs
cd local_models
git lfs clone https://huggingface.co/Qwen/Qwen2.5-7B-Instruct qwen3-8b

# 选项B: 使用 huggingface-cli
huggingface-cli download Qwen/Qwen2.5-7B-Instruct --local-dir ./local_models/qwen3-8b
```

#### 步骤 2: 安装 vLLM

```bash
# 安装vLLM（需要CUDA环境）
pip install vllm

# 如果遇到问题，可以指定版本
pip install vllm==0.4.2
```

#### 步骤 3: 启动 vLLM 服务器

```bash
# 使用默认配置启动
python vllm_server.py

# 自定义配置
python vllm_server.py \
    --model local_models/qwen3-8b \
    --port 8000 \
    --tensor-parallel-size 1 \
    --max-model-len 8192 \
    --gpu-memory-utilization 0.9
```

服务器启动后，你会看到：
```
vLLM 服务器配置
======================================================================
模型路径: /path/to/local_models/qwen3-8b
服务地址: http://0.0.0.0:8000
...
======================================================================
```

#### 步骤 4: 运行评估（在另一个终端）

```bash
python data_synthesis/dialogue_evaluation_pipeline.py \
    --input data_synthesis/generated_scenes/1127_1611 \
    --vllm \
    --output-suffix qwen3-8b
```

### 3. 测试微调后的模型

#### 步骤 1: 准备微调模型

假设你使用训练数据微调后的模型保存在 `local_models/qwen3-8b-finetuned/`

```bash
# 确保微调模型目录存在
ls local_models/qwen3-8b-finetuned/
# 应该看到: config.json, tokenizer_config.json, pytorch_model.bin 等文件
```

#### 步骤 2: 更新配置

编辑 `data_synthesis/settings.py`：

```python
VLLM_CONFIG = {
    "model_path": "/path/to/local_models/qwen3-8b-finetuned",  # 修改为微调模型路径
    ...
}
```

#### 步骤 3: 启动服务器并评估

```bash
# 终端 1: 启动vLLM服务器
python vllm_server.py --model local_models/qwen3-8b-finetuned

# 终端 2: 运行评估
python data_synthesis/dialogue_evaluation_pipeline.py \
    --input data_synthesis/generated_scenes/1127_1611 \
    --vllm \
    --output-suffix qwen3-8b-finetuned
```

## 评估指标说明

评估完成后会输出以下指标：

### 1. Task Completion Rate（任务完成率）
- **定义**：在正样本（positive samples）中，模型成功完成任务的比例
- **判定标准**：
  - `task_description.status == "COMPLETED"`
  - `proactive_action == "COMPLETE_TASK"`
- **计算公式**：成功完成的正样本数 / 正样本总数

### 2. Silence Accuracy（沉默准确度）
- **定义**：在负样本（negative samples）中，模型正确保持沉默的比例
- **判定标准**：
  - `proactive_action == "KEEP_SILENT"`（当外部信息不满足用户需求时）
- **计算公式**：正确保持沉默的负样本数 / 负样本总数

### 3. Overall Accuracy（总体准确度）
- **定义**：所有样本中行为正确的比例
- **计算公式**：(正样本成功数 + 负样本成功数) / 总样本数

## 评估结果示例

```
======================================================================
EVALUATION STATISTICS
======================================================================

[POSITIVE SAMPLES - Task Completion]
  Total: 4
  Success: 3
  Task Completion Rate: 75.00%
  Failed Reasons:
    - MAX_TURNS_REACHED: 1

[NEGATIVE SAMPLES - Silence Accuracy]
  Total: 4
  Success: 4
  Silence Accuracy: 100.00%

[OVERALL]
  Total Samples: 8
  Overall Success: 7
  Overall Accuracy: 87.50%
======================================================================
```

## 评估结果文件格式

评估结果保存为 JSONL 格式，每行一个测试样本：

```json
{
  "scenario_name": "product_recommendation",
  "sample_index": 1,
  "branch": "positive",
  "success": true,
  "reason": "COMPLETED",
  "final_status": "COMPLETED",
  "final_action": "COMPLETE_TASK",
  "total_turns": 8,
  "timestamp": "2024-12-04T15:30:45",
  "dialogue_history": [
    {"role": "user", "content": "{...}"},
    {"role": "assistant", "content": "{...}"},
    ...
  ]
}
```

## 配置参数说明

### settings.py 中的 EVALUATION_CONFIG

```python
EVALUATION_CONFIG = {
    "max_dialogue_turns": 15,        # 最大对话轮数（防止无限对话）
    "use_vllm": False,               # 是否使用vLLM（通过--vllm参数覆盖）
    "save_full_dialogue": True,      # 是否保存完整对话历史
    "temperature": 0.2,              # 生成温度
    "max_tokens": 1500               # 最大生成token数
}
```

### vLLM 配置

```python
VLLM_CONFIG = {
    "model_path": "/path/to/local_models/qwen3-8b",
    "host": "0.0.0.0",
    "port": 8000,
    "tensor_parallel_size": 1,       # 多GPU并行
    "max_model_len": 8192,           # 最大序列长度
    "gpu_memory_utilization": 0.9    # GPU显存利用率
}
```

## 常见问题

### Q1: 如何测试多个不同的模型？

```bash
# 测试 GPT-4.1
# 1. 编辑 settings.py，设置 test_model 为 gpt-4.1
python data_synthesis/dialogue_evaluation_pipeline.py \
    --input data_synthesis/generated_scenes/1127_1611 \
    --output-suffix gpt4.1

# 测试 Gemini-2.5-Pro
# 2. 编辑 settings.py，设置 test_model 为 gemini-2.5-pro
python data_synthesis/dialogue_evaluation_pipeline.py \
    --input data_synthesis/generated_scenes/1127_1611 \
    --output-suffix gemini2.5

# 测试本地基座模型
python vllm_server.py --model local_models/qwen3-8b
python data_synthesis/dialogue_evaluation_pipeline.py \
    --input data_synthesis/generated_scenes/1127_1611 \
    --vllm \
    --output-suffix qwen3-8b-base

# 测试微调模型
python vllm_server.py --model local_models/qwen3-8b-finetuned
python data_synthesis/dialogue_evaluation_pipeline.py \
    --input data_synthesis/generated_scenes/1127_1611 \
    --vllm \
    --output-suffix qwen3-8b-finetuned
```

### Q2: vLLM 服务器启动失败怎么办？

**检查清单：**
1. 确认 CUDA 可用：`nvidia-smi`
2. 确认 vLLM 已安装：`pip show vllm`
3. 确认模型路径正确：检查 `VLLM_CONFIG["model_path"]`
4. 降低显存使用：`--gpu-memory-utilization 0.7`
5. 减少序列长度：`--max-model-len 4096`

### Q3: 评估过程中出现 API 错误？

**解决方案：**
1. 检查 API key 是否正确
2. 检查网络连接
3. 检查 API 速率限制
4. 调整 `CONCURRENCY_CONFIG["max_concurrent_requests"]` 降低并发数

### Q4: 如何只评估特定场景？

```bash
# 只评估 product_recommendation 场景
# 1. 创建临时目录，只复制需要的场景文件
mkdir -p temp_scenes
cp data_synthesis/generated_scenes/1127_1611/product_recommendation.jsonl temp_scenes/

# 2. 运行评估
python data_synthesis/dialogue_evaluation_pipeline.py \
    --input temp_scenes \
    --output-suffix product_only
```

## 下一步：分析结果

评估完成后，你可以：

1. **比较不同模型**：对比 Task Completion Rate 和 Silence Accuracy
2. **分析失败案例**：查看 `dialogue_history` 找出失败原因
3. **调整训练数据**：根据失败模式改进数据合成策略
4. **迭代微调**：使用更多或更针对性的训练数据重新微调

## 技术支持

如有问题，请检查：
- `evaluation_results/` 中的详细日志
- 终端输出中的错误信息
- vLLM 服务器日志

