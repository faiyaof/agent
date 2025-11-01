# 工业数据分析 Agent 系统

基于LLM的"思考-行动"循环的工业数据分析系统，能够通过自然语言指令进行数据分析、可视化和建模。

## 项目架构

- **后端**: Flask + LangChain + DeepSeek API
- **前端**: HTML/CSS/JavaScript（可扩展为Vue/React）
- **核心功能**: 自然语言 -> 代码生成 -> 安全执行 -> 结果分析 -> 报告生成

## 功能特性

1. **智能意图理解**: 解析用户自然语言需求
2. **自动代码生成**: 生成Python数据分析代码
3. **安全代码执行**: Docker沙箱环境执行
4. **结果智能解读**: 生成图文并茂的分析报告
5. **文件管理**: CSV文件上传与管理
6. **模型管理**: 机器学习模型训练与保存

## 安装与运行

1. 安装依赖：
```bash
pip install -r requirements.txt
```

2. 配置环境变量：
```bash
cp .env.example .env
# 编辑 .env 文件，添加你的 DeepSeek API Key
```

3. 运行后端：
```bash
python run.py
```

4. 打开浏览器访问：http://localhost:5000

## 目录结构

```
Thought_Action_Project/
├── app.py                 # Flask主应用
├── config.py             # 配置文件
├── requirements.txt      # Python依赖
├── .env.example         # 环境变量模板
├── agent/               # Agent核心逻辑
├── static/              # 前端静态文件
├── templates/           # HTML模板
├── uploads/             # 用户上传文件
├── outputs/             # 生成结果文件
└── models/              # 保存的机器学习模型
```

## API说明

### 主要API端点

- `POST /api/analyze` - 数据分析请求
- `POST /api/upload` - 文件上传
- `GET /api/files` - 获取文件列表
- `DELETE /api/files/<filename>` - 删除文件
- `GET /api/models` - 获取模型列表

## DeepSeek API集成

本项目支持使用 DeepSeek API 或本地 LLM 服务。请根据您的选择在 `.env` 文件中配置：

### 选项 A: 使用 DeepSeek API
```
DEEPSEEK_API_KEY=your_api_key_here
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-coder
DEEPSEEK_TIMEOUT=90  # LLM请求超时（秒）
DEEPSEEK_RETRIES=2   # LLM重试次数

# 确保本地LLM开关为 False
ENABLE_LOCAL_LLM=False
```

### 选项 B: 使用本地 LLM (如 LM Studio)
- 确保您的本地 LLM 服务器已启动并运行（例如 LM Studio 默认运行在 `http://localhost:1234`）。
- 在 LM Studio 中加载您希望使用的模型（例如 `gemma2-9b-it-girl-v1`），并确认其 API Identifier。
```
ENABLE_LOCAL_LLM=True
LOCAL_LLM_BASE_URL=http://localhost:1234/v1  # 根据实际情况修改，通常是LM Studio的地址
LOCAL_LLM_MODEL=gemma2-9b-it-girl-v1        # 替换为您的本地模型的API Identifier

# DeepSeek API Key 可以留空或设置为任意值，因为不会被使用
DEEPSEEK_API_KEY=sk-local
```
