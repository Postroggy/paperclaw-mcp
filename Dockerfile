FROM python:3.13-slim

WORKDIR /app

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
COPY .python-version pyproject.toml uv.lock /app

# 安装 uv，同步依赖（--frozen 确保严格使用 uv.lock 中的版本）
RUN pip install --no-cache-dir uv && \
    uv sync --frozen && \
    uv cache clean

# 复制应用代码
COPY src /app/src
COPY main.py .env* /app

# 运行应用
CMD ["uv", "run", "main.py"]
