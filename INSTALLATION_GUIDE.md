# 工业数据分析Agent系统 - 安装指南

## 🚀 快速开始

### 1. 环境准备

确保您的系统已安装：
- Python 3.8+ 
- pip

### 2. 克隆项目

```bash
git clone <repository-url>
cd Thought_Action_Project
```

### 3. 创建虚拟环境

```bash
python -m venv .venv
# Windows
.\.venv\Scripts\activate
# Linux/Mac
source .venv/bin/activate
```

### 4. 安装依赖

```bash
pip install flask pandas numpy matplotlib seaborn scikit-learn requests python-dotenv joblib flask-cors
```

### 5. 配置环境变量

创建 `.env` 文件：

```bash
# DeepSeek API 配置
DEEPSEEK_API_KEY=sk-your_deepseek_api_key_here
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-coder
DEEPSEEK_TIMEOUT=90
DEEPSEEK_RETRIES=2

# Flask 应用配置
SECRET_KEY=your_secret_key_here
FLASK_ENV=development
FLASK_DEBUG=True

# 文件配置
MAX_FILE_SIZE=16777216

# 代码执行配置
CODE_TIMEOUT=30
ENABLE_SANDBOX=False
```

### 6. 启动应用

```bash
python app.py
```

访问 http://localhost:5000

## 🏭 系统功能

### 核心分析能力

✅ **统计分析** - 均值、标准差、最大/最小值、分布分析
✅ **相关性分析** - Pearson相关、Spearman相关、变量间关系
✅ **时滞分析** - 时间序列滞后关系、延时相关性分析
✅ **异常检测** - 统计异常检测、基于模型的异常识别
✅ **机器学习建模** - 线性回归、决策树、随机森林、SVM、聚类
✅ **智能报告生成** - 图文并茂的专业分析报告

### 工业数据特色

- 🔧 专门针对流程工业数据优化
- 📊 支持设备数据、工艺参数、质量指标分析
- ⚡ 智能代码生成和安全执行
- 📈 专业级可视化图表
- 🤖 基于DeepSeek AI的自然语言交互

## 📁 示例数据

项目已包含以下示例工业数据：

- `production_data.csv` - 生产工艺数据
- `equipment_data.csv` - 设备运行数据  
- `chemical_process_data.csv` - 化工过程数据

## 🔒 安全特性

- 代码执行安全检查
- 文件路径访问控制
- API调用超时和重试机制
- 输入验证和错误处理

## 📝 使用示例

尝试以下分析查询：

- "分析温度和压力的相关性"
- "检测设备运行异常"
- "进行工艺参数时滞分析"
- "建立设备故障预测模型"
- "分析生产效率趋势"

## ❗ 故障排除

### 常见问题

**1. DeepSeek API Key 错误**
- 确保 `.env` 文件中的API Key正确
- 检查API Key是否有足够的调用额度

**2. 依赖包安装失败**
- 确保使用了虚拟环境
- 尝试升级pip: `pip install --upgrade pip`

**3. 文件上传失败**
- 检查文件格式是否为CSV, Excel, JSON
- 确保文件大小不超过16MB

## 🔧 技术架构

- **后端**: Flask + DeepSeek API
- **前端**: HTML/CSS/JavaScript
- **数据分析**: pandas, numpy, scikit-learn
- **可视化**: matplotlib, seaborn
- **代码执行**: 安全的Python执行环境

## 📞 技术支持

如需技术支持，请联系开发团队或查看项目文档。
