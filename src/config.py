import os

from dotenv import load_dotenv

# 加载.env文件
load_dotenv()

from loguru import logger  # noqa: E402


class Config:
    """应用配置类"""

    # SerpAPI配置
    SERPAPI_SERVER = os.getenv("SERPAPI_SERVER", "https://serpapi.com")
    SERPAPI_API_KEY = os.getenv("SERPAPI_API_KEY", "")

    # Serper配置
    SERPER_SERVER = os.getenv("SERPER_SERVER", "https://google.serper.dev")
    SERPER_API_KEY = os.getenv("SERPER_API_KEY", "")

    SEARCH_ENABLE = os.getenv("SEARCH_ENABLE", "SERPAPI")

    # FireCrawl配置
    FIRECRAWL_SERVER = os.getenv("FIRECRAWL_SERVER", "https://api.firecrawl.dev")
    FIRECRAWL_API_KEY = os.getenv("FIRECRAWL_API_KEY", "")
    FIRECRAWL_TIMEOUT = int(os.getenv("FIRECRAWL_TIMEOUT", 5))

    # 自建FireCrawl配置
    SELF_FIRECRAWL_API_KEY = os.getenv("SELF_FIRECRAWL_API_KEY", "")
    SELF_FIRECRAWL_SERVER = os.getenv("SELF_FIRECRAWL_SERVER", "")
    SELF_FIRECRAWL_TIMEOUT = int(os.getenv("SELF_FIRECRAWL_TIMEOUT", 5))

    # FireCrawl加载优先级（逗号分隔，可选值: SELF, CLOUD）
    # 例如: "SELF,CLOUD" 或 "CLOUD,SELF"
    FIRECRAWL_PRIORITY = os.getenv("FIRECRAWL_PRIORITY", "SELF,CLOUD")

    # 服务器配置
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", "8000"))
    DEBUG = os.getenv("DEBUG", "False").lower() == "true"

    # 日志配置
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

    # 缓存配置
    STABLE_ENGINE = os.getenv("STABLE_ENGINE", "").split(",")
    STABLE_CACHE_MAXSIZE = int(os.getenv("STABLE_CACHE_MAXSIZE", 1))
    STABLE_CACHE_TTL = int(os.getenv("STABLE_CACHE_TTL", 1))
    REALTIME_CACHE_MAXSIZE = int(os.getenv("REALTIME_CACHE_MAXSIZE", 1))
    REALTIME_CACHE_TTL = int(os.getenv("REALTIME_CACHE_TTL", 1))

    # ========== 专利搜索配置 ==========
    PATENTSEARCH_ENABLED = os.getenv("PATENTSEARCH_ENABLED", "True").lower() == "true"
    PATENTSEARCH_PLATFORM_LIMITS = os.getenv(
        "PATENTSEARCH_PLATFORM_LIMITS", "google_patents=20"
    )
    PATENTSEARCH_FINAL_LIMIT = int(os.getenv("PATENTSEARCH_FINAL_LIMIT", 10))
    PATENTSEARCH_FINAL_LIMIT_MAX = int(os.getenv("PATENTSEARCH_FINAL_LIMIT_MAX", 50))
    PATENTSEARCH_SUMMARY_ENABLED = (
        os.getenv("PATENTSEARCH_SUMMARY_ENABLED", "True").lower() == "true"
    )
    PATENTSEARCH_RERANK_ENABLED = (
        os.getenv("PATENTSEARCH_RERANK_ENABLED", "True").lower() == "true"
    )

    # LENS.org API 配置
    LENS_API_KEY = os.getenv("LENS_API_KEY", "")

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

    @classmethod
    def _mask_sensitive_value(cls, attr_name: str, attr_value: str) -> str:
        """对敏感值进行脱敏处理

        Args:
            attr_name: 属性名
            attr_value: 属性值

        Returns:
            脱敏后的值，如果非敏感字段则原样返回
        """
        # 敏感字段关键词
        sensitive_keywords = ("KEY", "SECRET", "PASSWORD", "TOKEN")

        # 检查是否为敏感字段
        is_sensitive = any(
            keyword in attr_name.upper() for keyword in sensitive_keywords
        )

        if not is_sensitive:
            return str(attr_value)

        # 对敏感值进行脱敏：显示前3位和后4位，中间用星号代替
        value_str = str(attr_value)
        return f"{value_str[:2]}...{value_str[-2:]}"

    @classmethod
    def show(cls):
        """打印所有配置参数及其值（敏感信息已脱敏）"""
        logger.info("=== 应用配置参数列表 ===")
        for attr_name in dir(cls):
            if not attr_name.startswith("__") and not callable(getattr(cls, attr_name)):
                attr_value = getattr(cls, attr_name)
                masked_value = cls._mask_sensitive_value(attr_name, attr_value)
                logger.info(f"{attr_name:<25} = {masked_value}")
