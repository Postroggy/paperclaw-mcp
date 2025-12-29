FROM swr.cn-north-4.myhuaweicloud.com/ddn-k8s/docker.io/python:3.13-slim

WORKDIR /app

ENV ENV_FILE=/app/.env.full_text
ENV PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple
ENV UV_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple


# 复制依赖相关文件（利用Docker缓存）
COPY .python-version pyproject.toml /app

# 安装uv并预安装依赖
RUN pip install uv

# 复制应用代码
COPY src /app/src
COPY main.py .env.* /app

# 运行应用
CMD ["uv", "run", "main.py"]
