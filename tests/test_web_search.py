"""Web 搜索端到端测试

这个测试文件用于测试实际运行的 API 服务。
注意：运行这些测试需要先启动服务器。
"""
import asyncio
from dataclasses import dataclass
from typing import Any

import httpx
from loguru import logger


@dataclass
class SearchResult:
    """搜索结果"""
    success: bool
    status_code: int
    data: Any | None = None
    error: str | None = None


class WebSearchE2ETester:
    """Web 搜索端到端测试器"""

    def __init__(self, base_url: str = "http://127.0.0.1:8000"):
        self.base_url = base_url
        self.client: httpx.AsyncClient | None = None

    async def __aenter__(self):
        """异步上下文管理器入口"""
        self.client = httpx.AsyncClient(timeout=30.0)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):  # noqa: ARG002
        """异步上下文管理器出口"""
        if self.client:
            await self.client.aclose()

    async def serpapi_search(self, query: str, engine: str = "google") -> SearchResult:
        """测试 SerpAPI 搜索接口"""
        if not self.client:
            return SearchResult(False, 0, error="Client not initialized")

        try:
            response = await self.client.post(
                f"{self.base_url}/api/serpapi",
                json={"q": query, "engine": engine},
            )
            return SearchResult(
                success=response.status_code == 200,
                status_code=response.status_code,
                data=response.json() if response.status_code == 200 else None,
                error=None if response.status_code == 200 else response.text,
            )
        except Exception as e:
            logger.error(f"SerpAPI 搜索请求失败: {e}")
            return SearchResult(False, 0, error=str(e))

    async def firecrawl_scrape(
        self, url: str, parse_pdf: bool = False
    ) -> SearchResult:
        """测试 FireCrawl 爬取接口"""
        if not self.client:
            return SearchResult(False, 0, error="Client not initialized")

        try:
            response = await self.client.post(
                f"{self.base_url}/api/firecrawl",
                json={"url": url, "parse_pdf": parse_pdf},
            )
            return SearchResult(
                success=response.status_code == 200,
                status_code=response.status_code,
                data=response.json() if response.status_code == 200 else None,
                error=None if response.status_code == 200 else response.text,
            )
        except Exception as e:
            logger.error(f"FireCrawl 爬取请求失败: {e}")
            return SearchResult(False, 0, error=str(e))

    async def paper_search(
        self,
        query: str,
        platforms: list[str] | None = None,
        final_limit: int = 10,
        summary_enabled: bool = False,
    ) -> SearchResult:
        """测试学术搜索接口"""
        if not self.client:
            return SearchResult(False, 0, error="Client not initialized")

        try:
            payload = {
                "q": query,
                "platforms": platforms,
                "final_limit": final_limit,
                "summary_enabled": summary_enabled,
            }
            response = await self.client.post(
                f"{self.base_url}/api/paper_search",
                json=payload,
            )
            return SearchResult(
                success=response.status_code == 200,
                status_code=response.status_code,
                data=response.json() if response.status_code == 200 else None,
                error=None if response.status_code == 200 else response.text,
            )
        except Exception as e:
            logger.error(f"学术搜索请求失败: {e}")
            return SearchResult(False, 0, error=str(e))

    async def patent_search(
        self,
        query: str,
        platforms: list[str] | None = None,
        limit: int = 10,
        enable_rerank: bool = False,
        enable_summary: bool = False,
    ) -> SearchResult:
        """测试专利搜索接口"""
        if not self.client:
            return SearchResult(False, 0, error="Client not initialized")

        try:
            payload = {
                "query": query,
                "platforms": platforms,
                "limit": limit,
                "enable_rerank": enable_rerank,
                "enable_summary": enable_summary,
            }
            response = await self.client.post(
                f"{self.base_url}/api/patent_search",
                json=payload,
            )
            return SearchResult(
                success=response.status_code == 200,
                status_code=response.status_code,
                data=response.json() if response.status_code == 200 else None,
                error=None if response.status_code == 200 else response.text,
            )
        except Exception as e:
            logger.error(f"专利搜索请求失败: {e}")
            return SearchResult(False, 0, error=str(e))


# ============================================================================
# 预定义的测试 URL 列表
# ============================================================================

TEST_URLS = [
    # 学术文章
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC11285076/",
    "https://arxiv.org/pdf/2405.01155",
    "https://www.beilstein-journals.org/bjoc/content/pdf/1860-5397-20-143.pdf",
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC7593547/",
    # 新闻网站
    "https://www.bbc.com/zhongwen/articles/c87549gz8vwo/simp",
    "https://www.guancha.cn/internation/2026_02_28_808271.shtml?s=zwyxgtjbt",
    "https://finance.sina.cn/2026-02-28/detail-inhpktnn6929176.d.html?vt=4",
    # 维基百科
    "https://zh.wikipedia.org/zh-hans/2024%E5%B9%B4%E4%BC%A6%E7%89%B9%E2%80%94%E4%BB%A5%E8%89%B2%E5%88%97%E5%86%B2%E7%AA%81",
    # 专业网站
    "https://bydrug.pharmcube.com/news/detail/249cc11b2fcdb2f566d2a38f7d465b33",
    "https://synapse.zhihuiya.com/blog/%E7%9F%B3%E8%8D%AF1%E7%B1%BB%E5%88%9B%E6%96%B0%E8%8D%AF%E9%9C%87%E6%92%BC%E7%99%BB%E5%9C%BA%EF%BC%8C900%E4%BA%BF%E5%B8%82%E5%9C%BA%E9%A3%8E%E4%BA%91%E5%86%8D%E8%B5%B7",
    # PDF 文件
    "https://file1.dxycdn.com/p/s123/2024/0605/437/0825260360704828971.pdf",
    "http://testtoo1.oss-cn-hangzhou.aliyuncs.com/eastmoney_pdf/AP202508121725943386.pdf",
    "https://pdf.dfcfw.com/pdf/H3_AP202512171802192906_1.pdf",
    # PubMed
    "https://pubmed.ncbi.nlm.nih.gov/39076290/",
    # Medium
    "https://medium.com/@kapeluha.ann00/real-fragment-library-efficient-fragment-growing-inside-enamine-real-1cdc2b310a54",
]


# ============================================================================
# 主测试函数
# ============================================================================

async def test_serpapi_basic():
    """测试 SerpAPI 基本搜索功能"""
    async with WebSearchE2ETester() as tester:
        result = await tester.serpapi_search("machine learning")
        if result.success:
            logger.info(f"SerpAPI 搜索成功，返回 {len(result.data)} 条结果")
            return True
        else:
            logger.error(f"SerpAPI 搜索失败: {result.error}")
            return False


async def test_firecrawl_basic():
    """测试 FireCrawl 基本爬取功能"""
    async with WebSearchE2ETester() as tester:
        result = await tester.firecrawl_scrape("https://example.com")
        if result.success:
            logger.info(f"FireCrawl 爬取成功，类型: {result.data.get('type')}")
            return True
        else:
            logger.error(f"FireCrawl 爬取失败: {result.error}")
            return False


async def test_paper_search_basic():
    """测试学术搜索基本功能"""
    async with WebSearchE2ETester() as tester:
        result = await tester.paper_search("large language model")
        if result.success:
            logger.info(f"学术搜索成功，返回 {len(result.data)} 条结果")
            return True
        else:
            logger.error(f"学术搜索失败: {result.error}")
            return False


async def test_patent_search_basic():
    """测试专利搜索基本功能"""
    async with WebSearchE2ETester() as tester:
        result = await tester.patent_search("machine learning")
        if result.success:
            logger.info(f"专利搜索成功，返回 {len(result.data)} 条结果")
            return True
        else:
            logger.error(f"专利搜索失败: {result.error}")
            return False


async def test_multiple_urls():
    """测试批量 URL 爬取"""
    async with WebSearchE2ETester() as tester:
        urls = TEST_URLS[:5]  # 只测试前 5 个 URL
        results = []

        for url in urls:
            result = await tester.firecrawl_scrape(url, parse_pdf=True)
            results.append((url, result.success))
            logger.info(f"URL: {url[:60]}... Success: {result.success}")

        success_count = sum(1 for _, success in results if success)
        logger.info(f"批量测试完成: {success_count}/{len(urls)} 成功")
        return success_count > 0


# ============================================================================
# 主入口
# ============================================================================

async def main():
    """主测试函数"""
    logger.info("开始 Web 搜索端到端测试")

    tests = [
        ("SerpAPI 搜索", test_serpapi_basic),
        ("FireCrawl 爬取", test_firecrawl_basic),
        ("学术搜索", test_paper_search_basic),
        ("专利搜索", test_patent_search_basic),
        ("批量 URL 爬取", test_multiple_urls),
    ]

    results = []
    for name, test_func in tests:
        logger.info(f"\n{'='*50}")
        logger.info(f"运行测试: {name}")
        logger.info(f"{'='*50}")
        try:
            success = await test_func()
            results.append((name, success, None))
        except Exception as e:
            logger.error(f"测试 {name} 抛出异常: {e}")
            results.append((name, False, str(e)))

    # 输出测试总结
    logger.info(f"\n{'='*50}")
    logger.info("测试总结")
    logger.info(f"{'='*50}")

    for name, success, error in results:
        status = "✓ 通过" if success else "✗ 失败"
        logger.info(f"{status}: {name}")
        if error:
            logger.error(f"  错误: {error}")

    total = len(results)
    passed = sum(1 for _, success, _ in results if success)
    logger.info(f"\n总计: {passed}/{total} 通过")


if __name__ == "__main__":
    asyncio.run(main())
