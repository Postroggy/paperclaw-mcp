from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi_mcp import FastApiMCP

from src.api import router
from src.api_v2 import router as v2_router
from src.config import Config
from src.pdf_service import router as pdf_router
from src.logger import logger
from src.middleware import ErrorHandlingMiddleware, LoggingMiddleware

config_errors = Config.validate()
Config.show()
if config_errors:
    logger.warning("配置验证失败:")
    for error in config_errors:
        logger.warning(error)
    logger.warning("请更新您的 .env 文件中的必要配置。")
    exit()


@asynccontextmanager
async def app_lifespan(app: FastAPI):
    logger.info("MCP Server 正在运行...")
    yield
    logger.info("MCP Server 正在关闭...")


app = FastAPI(
    title="MCP Server",
    description="MCP Server with SerpAPI and FireCrawl tools",
    version="1.0.0",
    lifespan=app_lifespan,
    debug=Config.DEBUG,
)

# 注册中间件（注意顺序：后注册的先执行）
app.add_middleware(ErrorHandlingMiddleware)
app.add_middleware(LoggingMiddleware)

app.include_router(router)
app.include_router(v2_router)
if pdf_router is not None:
    app.include_router(pdf_router, prefix="/api")
else:
    logger.warning("PDF 服务未能加载")

mcp = FastApiMCP(
    fastapi=app,
    name="MCP Tools",
    description="MCP server providing tools",
)
mcp.mount_http(app, "/mcp")


if __name__ == "__main__":
    import uvicorn

    logger.info("正在启动 uvicorn 服务器...")
    uvicorn.run(app, host=Config.HOST, port=Config.PORT)
