FROM swr.cn-north-4.myhuaweicloud.com/ddn-k8s/docker.io/python:3.13-slim

WORKDIR /app

ENV PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple
ENV UV_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple

# 安装 WeasyPrint 所需的系统依赖、常用中文字体和 Emoji 字体
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        build-essential \
        libpango-1.0-0 \
        libpangoft2-1.0-0 \
        libcairo2 \
        libgdk-pixbuf-2.0-0 \
        libffi-dev \
        shared-mime-info \
        fonts-noto-cjk \
        fonts-noto-color-emoji && \
    rm -rf /var/lib/apt/lists/*

# 复制依赖相关文件（利用Docker缓存）
COPY .python-version pyproject.toml /app

# 安装 uv 并创建虚拟环境（合并层减少镜像大小）
RUN pip install --no-cache-dir uv && \
    uv venv

RUN uv sync && \
    uv cache clean

# 复制应用代码
COPY src /app/src
COPY main.py .env* /app

# 运行应用
CMD ["uv", "run", "main.py"]
