from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi_mcp import FastApiMCP

from src.api import router
from src.config import Config
from src.logger import logger


config_errors = Config.validate()
if config_errors:
    logger.warning("配置验证失败:")
    for error in config_errors:
        logger.warning(error)
    logger.warning("请更新您的 .env 文件中的必要配置。")
    exit()


@asynccontextmanager
async def app_lifespan(app: FastAPI):
    logger.info("Web Search MCP Server 正在启动...")
    logger.info(
        f"服务器配置: host={Config.HOST}, port={Config.PORT}, debug={Config.DEBUG}"
    )
    if not config_errors:
        logger.info("配置验证通过")
    logger.info("Web Search MCP Server 启动完成")
    yield
    logger.info("Web Search MCP Server 正在关闭...")


app = FastAPI(
    title="Web Search MCP Server",
    description="MCP Server with SerpAPI and FireCrawl tools",
    version="1.0.0",
    lifespan=app_lifespan,
    debug=Config.DEBUG,
)

app.include_router(router)

mcp = FastApiMCP(
    fastapi=app,
    name="Web Search Tools",
    description="MCP server providing web search and crawling tools",
)
mcp.mount_http(app, "/mcp")


if __name__ == "__main__":
    import uvicorn
    logger.info("正在启动 uvicorn 服务器...")
    uvicorn.run(app, host=Config.HOST, port=Config.PORT)
