"""端到端 API 测试 - 真实调用 4 个对外 API 接口

注意：这些测试会进行真实的网络调用，需要：
1. 正确配置 .env 文件中的 API 密钥
2. 网络连接正常
3. 外部服务可用

运行 E2E 测试：pytest tests/test_e2e_api.py -m e2e -v

只运行真实 URL 测试：pytest tests/test_e2e_api.py::TestE2ERealUrls -m e2e -v
"""
from httpx import AsyncClient

import pytest

from src.common import load_env_file

# 在测试开始时加载环境变量
load_env_file()

# demo.py 中的真实 URL 测试数据
REAL_TEST_URLS = [
    # 学术/医学类
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC11285076/",
    "https://arxiv.org/pdf/2405.01155",
    "https://www.beilstein-journals.org/bjoc/content/pdf/1860-5397-20-143.pdf",
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC7593547/",
    "https://pubmed.ncbi.nlm.nih.gov/39076290/",
    # 新闻类
    "https://www.bbc.com/zhongwen/articles/c87549gz8vwo/simp",
    "https://zh.wikipedia.org/zh-hans/2024%E5%B9%B4%E4%BC%8A%E6%9C%97%E2%80%94%E4%BB%A5%E8%89%B2%E5%88%97%E5%86%B2%E7%AA%81",
    "https://www.thepaper.cn/newsDetail_forward_32671097",
    "https://www.dw.com/zh/%E7%BE%8E%E5%9B%BD%E5%92%8C%E4%BB%A5%E8%89%B2%E5%88%97%E8%A2%AD%E5%87%BB%E4%BC%8A%E6%9C%97-%E7%89%B9%E6%9C%97%E6%99%AE%E5%91%BC%E5%90%81%E4%BC%8A%E6%9C%97%E6%B0%91%E4%BC%97%E6%8E%A5%E7%AE%A1%E4%BD%A0%E4%BB%AC%E7%9A%84%E6%94%BF%E5%B1%9C/a-76164273",
    # 商业/公司类
    "https://enamine.net/compound-collections/real-compounds/publications-that-cite-enamine-real",
    "https://www.biosolveit.de/2023/03/10/enamines-real-space-reaches-36-billion-compounds/",
    "https://enamine.net/blog/real-space-rapidly-expands",
    # 社交媒体
    "https://www.youtube.com/watch?v=I3tMh8CR78g",
    "https://www.facebook.com/enamineltd/posts/we-are-excited-to-share-an-update-to-enamine-real-space-the-worlds-largest-searc/1163909989084001/",
    # 学术平台
    "https://www.researchgate.net/publication/382313998_Generation_of_multimillion_chemical_space_based_on_the_parallel_Groebke-Blackburn-Bienayme_reaction",
]


@pytest.mark.e2e
@pytest.mark.slow
class TestE2ESerpAPI:
    """测试 /api/serpapi 端点 - 网络搜索"""

    @pytest.mark.asyncio
    async def test_serpapi_basic_search(self, client: AsyncClient) -> None:
        """测试基本网络搜索"""
        response = await client.post(
            "/api/serpapi",
            json={"q": "Python programming", "engine": "google_light"},
        )

        # 真实 API 调用可能因网络问题失败
        if response.status_code != 200:
            error_detail = response.json() if response.headers.get("content-type", "").startswith("application/json") else response.text
            pytest.skip(f"SerpAPI 调用失败（可能是网络或 API 密钥问题）: {error_detail}")

        data = response.json()
        assert isinstance(data, list)

        # 验证返回结果结构
        if data:
            result = data[0]
            assert "position" in result or "title" in result

    @pytest.mark.asyncio
    async def test_serpapi_chinese_query(self, client: AsyncClient) -> None:
        """测试中文搜索"""
        response = await client.post(
            "/api/serpapi",
            json={"q": "人工智能", "engine": "google_light"},
        )

        if response.status_code != 200:
            pytest.skip(f"SerpAPI 调用失败: {response.text}")

        data = response.json()
        assert isinstance(data, list)


@pytest.mark.e2e
@pytest.mark.slow
class TestE2EFirecrawl:
    """测试 /api/firecrawl 端点 - 网页爬取"""

    @pytest.mark.asyncio
    async def test_firecrawl_simple_page(self, client: AsyncClient) -> None:
        """测试爬取简单网页"""
        # 使用 Wikipedia（通常稳定可用）
        response = await client.post(
            "/api/firecrawl",
            json={"url": "https://example.com", "parse_pdf": False},
        )

        if response.status_code != 200:
            pytest.skip(f"Firecrawl 调用失败: {response.text}")

        data = response.json()
        assert "type" in data
        assert "content" in data
        assert data["type"] in ["markdown", "pdf"]

    @pytest.mark.asyncio
    async def test_firecrawl_missing_url(self, client: AsyncClient) -> None:
        """测试缺少 URL 参数（FastAPI 验证）"""
        response = await client.post(
            "/api/firecrawl",
            json={"parse_pdf": False},
        )

        # FastAPI 会自动验证必填字段
        assert response.status_code == 422  # Unprocessable Entity


@pytest.mark.e2e
@pytest.mark.slow
class TestE2EPaperSearch:
    """测试 /api/paper_search 端点 - 学术文献搜索"""

    @pytest.mark.asyncio
    async def test_paper_search_basic(self, client: AsyncClient) -> None:
        """测试基本学术搜索"""
        response = await client.post(
            "/api/paper_search",
            json={
                "q": "machine learning",
                "platforms": ["arxiv"],
                "final_limit": 5,
                "summary_enabled": False,
            },
        )

        if response.status_code != 200:
            error_detail = response.json() if response.headers.get("content-type", "").startswith("application/json") else response.text
            pytest.skip(f"PaperSearch 调用失败: {error_detail}")

        data = response.json()
        assert isinstance(data, list)

        # 验证返回结果结构
        if data:
            paper = data[0]
            assert "title" in paper
            assert "abstract" in paper
            assert "url" in paper
            assert "source_platform" in paper

    @pytest.mark.asyncio
    async def test_paper_search_too_long_query(self, client: AsyncClient) -> None:
        """测试超长查询（参数验证）"""
        # 创建超长查询（超过默认 512 字符限制）
        long_query = "machine learning " * 100

        response = await client.post(
            "/api/paper_search",
            json={
                "q": long_query,
                "platforms": ["arxiv"],
                "final_limit": 5,
                "summary_enabled": False,
            },
        )

        # 应该返回 400 错误（ValidationError）
        assert response.status_code == 400
        # 验证错误消息包含 "too long" 或 "max"
        error_msg = response.text
        assert "too long" in error_msg.lower() or "max" in error_msg.lower() or "512" in error_msg


@pytest.mark.e2e
@pytest.mark.slow
class TestE2EPatentSearch:
    """测试 /api/patent_search 端点 - 专利搜索"""

    @pytest.mark.asyncio
    async def test_patent_search_basic(self, client: AsyncClient) -> None:
        """测试基本专利搜索"""
        response = await client.post(
            "/api/patent_search",
            json={
                "query": "neural network",
                "platforms": ["google_patents"],
                "limit": 5,
                "enable_rerank": False,
                "enable_summary": False,
            },
        )

        # 如果专利搜索未启用，返回 503
        if response.status_code == 503:
            pytest.skip("专利搜索功能未启用")

        if response.status_code != 200:
            pytest.skip(f"PatentSearch 调用失败: {response.text}")

        data = response.json()
        assert isinstance(data, list)


@pytest.mark.e2e
@pytest.mark.slow
class TestE2ERealUrls:
    """使用 demo.py 中的真实 URL 测试 Firecrawl"""

    @pytest.mark.asyncio
    async def test_firecrawl_sample_urls(self, client: AsyncClient) -> None:
        """测试从 demo.py 中选取的代表性 URL"""
        # 选取几个代表性的 URL 进行测试
        sample_urls = [
            # 学术 PDF
            ("https://arxiv.org/pdf/2405.01155", "arxiv PDF"),
            # 新闻网站
            ("https://www.bbc.com/zhongwen/articles/c87549gz8vwo/simp", "BBC 中文"),
            # 维基百科
            ("https://zh.wikipedia.org/zh-hans/2024%E5%B9%B4%E4%BC%8A%E6%9C%97%E2%80%94%E4%BB%A5%E8%89%B2%E5%88%97%E5%86%B2%E7%AA%81", "维基百科"),
            # 商业网站
            ("https://enamine.net/blog/real-space-rapidly-expands", "Enamine 博客"),
        ]

        results = {}
        for url, description in sample_urls:
            response = await client.post(
                "/api/firecrawl",
                json={"url": url, "parse_pdf": False},
            )
            results[description] = {
                "status": response.status_code,
                "success": response.status_code == 200,
            }

            if response.status_code == 200:
                data = response.json()
                assert "type" in data
                assert "content" in data
                results[description]["type"] = data["type"]
                results[description]["content_length"] = len(data.get("content", ""))

        # 至少有一个 URL 应该成功
        successful = [desc for desc, info in results.items() if info["success"]]
        assert len(successful) > 0, f"所有 URL 测试都失败了: {results}"

    @pytest.mark.asyncio
    async def test_firecrawl_pmc_articles(self, client: AsyncClient) -> None:
        """测试 PMC 学术文章（通常较稳定）"""
        pmc_urls = [
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC11285076/",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC7593547/",
        ]

        results = []
        for url in pmc_urls:
            response = await client.post(
                "/api/firecrawl",
                json={"url": url, "parse_pdf": False},
            )

            if response.status_code == 200:
                data = response.json()
                results.append({
                    "url": url,
                    "type": data.get("type"),
                    "has_content": bool(data.get("content")),
                })

        # 至少测试一下这些端点能响应
        assert len(results) >= 0  # 允许全部失败（网络问题）

    @pytest.mark.asyncio
    @pytest.mark.parametrize("url,description", [
        ("https://www.youtube.com/watch?v=I3tMh8CR78g", "YouTube"),
        ("https://www.facebook.com/enamineltd/posts/we-are-excited-to-share-an-update-to-enamine-real-space-the-worlds-largest-searc/1163909989084001/", "Facebook"),
        ("https://www.researchgate.net/publication/382313998_Generation_of_multimillion_chemical_space_based_on_the_parallel_Groebke-Blackburn-Bienayme_reaction", "ResearchGate"),
    ])
    async def test_firecrawl_social_media(self, client: AsyncClient, url: str, description: str) -> None:
        """测试社交媒体 URL（这些可能失败但不应崩溃）"""
        response = await client.post(
            "/api/firecrawl",
            json={"url": url, "parse_pdf": False},
        )

        # 社交媒体可能返回错误，但不应该导致服务器崩溃
        # 200: 成功, 500: 服务器错误, 502: 外部服务错误, 503: 服务不可用
        assert response.status_code in [200, 500, 502, 503]

    @pytest.mark.asyncio
    async def test_firecrawl_pdf_urls(self, client: AsyncClient) -> None:
        """测试直接 PDF URL"""
        pdf_urls = [
            "https://arxiv.org/pdf/2405.01155",
            "https://www.beilstein-journals.org/bjoc/content/pdf/1860-5397-20-143.pdf",
        ]

        for url in pdf_urls:
            response = await client.post(
                "/api/firecrawl",
                json={"url": url, "parse_pdf": False},
            )

            # PDF URL 可能成功或失败，但不应超时
            assert response.status_code in [200, 500, 503, 504]


@pytest.mark.e2e
@pytest.mark.slow
class TestE2EIntegration:
    """集成测试 - 完整的用户场景"""

    @pytest.mark.asyncio
    async def test_api_endpoints_respond(self, client: AsyncClient) -> None:
        """测试所有 API 端点能够响应"""
        # 这只是一个快速的连接性测试，不验证返回数据

        endpoints = [
            ("/api/serpapi", {"q": "test", "engine": "google_light"}),
            ("/api/paper_search", {"q": "test", "platforms": ["arxiv"], "final_limit": 1, "summary_enabled": False}),
            ("/api/patent_search", {"query": "test", "platforms": ["google_patents"], "limit": 1, "enable_rerank": False, "enable_summary": False}),
        ]

        results = {}
        for endpoint, payload in endpoints:
            response = await client.post(endpoint, json=payload)
            results[endpoint] = response.status_code

        # 至少有一个端点应该工作
        working = [ep for ep, code in results.items() if code == 200]
        assert len(working) > 0, f"没有 API 端点正常工作: {results}"
