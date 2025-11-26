import os

from dotenv import load_dotenv

# 加载.env文件
load_dotenv()


class Config:
    """应用配置类"""

    # SerpAPI配置
    SERPAPI_SERVER = os.getenv("SERPAPI_SERVER", "https://serpapi.com")
    SERPAPI_API_KEY = os.getenv("SERPAPI_API_KEY", "")

    # FireCrawl配置
    FIRECRAWL_SERVER = os.getenv("FIRECRAWL_SERVER", "https://api.firecrawl.dev")
    FIRECRAWL_API_KEY = os.getenv("FIRECRAWL_API_KEY", "")
    FIRECRAWL_TIMEOUT = int(os.getenv("FIRECRAWL_TIMEOUT", 5))

    # 自建FireCrawl配置
    SELF_FIRECRAWL_API_KEY = os.getenv("SELF_FIRECRAWL_API_KEY", "")
    SELF_FIRECRAWL_SERVER = os.getenv("SELF_FIRECRAWL_SERVER", "")
    SELF_FIRECRAWL_TIMEOUT = int(os.getenv("SELF_FIRECRAWL_TIMEOUT", 5))

    # 服务器配置
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", "8000"))
    DEBUG = os.getenv("DEBUG", "False").lower() == "true"

    # 日志配置
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

    # 验证必要配置
    @classmethod
    def validate(cls):
        """验证必要配置是否存在"""
        errors = []

        # if not cls.SERPAPI_API_KEY:
        #     errors.append("SerpAPI key is not configured")

        # if not cls.FIRECRAWL_API_KEY:
        #     errors.append("FireCrawl key is not configured")

        # if not cls.SELF_FIRECRAWL_SERVER:
        #     errors.append("SELF_FIRECRAWL_SERVER is not configured")

        return errors
