# 用于第二阶段Docker沙箱的Dockerfile
FROM python:3.9-slim

# 安装必要的系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 设置工作目录
WORKDIR /workspace

# 安装Python包
COPY docker_requirements.txt .
RUN pip install --no-cache-dir -r docker_requirements.txt

# 创建非root用户用于安全执行
RUN useradd -m -s /bin/bash runner

# 切换到非root用户
USER runner

# 设置Python路径
ENV PYTHONPATH=/workspace

# 默认命令
CMD ["python"]
