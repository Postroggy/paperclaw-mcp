"""测试 /api/firecrawl 接口"""
import base64
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class TestFireCrawlEndpoint:
    """FireCrawl 爬取接口测试"""

    async def test_firecrawl_valid_request(
        self, client: AsyncClient, sample_firecrawl_response: dict
    ) -> None:
        """测试有效的爬取请求"""
        with patch("src.api.firecrawl_scrape_util") as mock_scrape:
            mock_scrape.return_value = sample_firecrawl_response

            response = await client.post(
                "/api/firecrawl",
                json={"url": "https://example.com/page", "parse_pdf": False},
            )

            assert response.status_code == 200
            data = response.json()
            assert "type" in data
            assert "content" in data
            assert data["type"] == "markdown"

    async def test_firecrawl_with_pdf_disabled(
        self, client: AsyncClient
    ) -> None:
        """测试不解析 PDF"""
        with patch("src.api.firecrawl_scrape_util") as mock_scrape:
            mock_scrape.return_value = {
                "type": "markdown",
                "content": "<markdown content>",
            }

            response = await client.post(
                "/api/firecrawl",
                json={"url": "https://example.com", "parse_pdf": False},
            )

            assert response.status_code == 200
            mock_scrape.assert_called_once_with(
                url="https://example.com", parse_pdf=False
            )

    async def test_firecrawl_with_pdf_enabled(
        self, client: AsyncClient
    ) -> None:
        """测试解析 PDF"""
        with patch("src.api.firecrawl_scrape_util") as mock_scrape:
            mock_scrape.return_value = {
                "type": "pdf",
                "content": base64.b64encode(b"PDF content").decode(),
            }

            response = await client.post(
                "/api/firecrawl",
                json={"url": "https://example.com/doc.pdf", "parse_pdf": True},
            )

            assert response.status_code == 200
            data = response.json()
            assert data["type"] == "pdf"

    async def test_firecrawl_returns_pdf_type(
        self, client: AsyncClient
    ) -> None:
        """测试返回 PDF 类型"""
        pdf_content = base64.b64encode(b"%PDF-1.4 test pdf").decode()

        with patch("src.api.firecrawl_scrape_util") as mock_scrape:
            mock_scrape.return_value = {"type": "pdf", "content": pdf_content}

            response = await client.post(
                "/api/firecrawl",
                json={"url": "https://example.com/file.pdf", "parse_pdf": False},
            )

            assert response.status_code == 200
            data = response.json()
            assert data["type"] == "pdf"
            assert data["content"] == pdf_content

    async def test_firecrawl_returns_markdown_type(
        self, client: AsyncClient
    ) -> None:
        """测试返回 Markdown 类型"""
        with patch("src.api.firecrawl_scrape_util") as mock_scrape:
            mock_scrape.return_value = {
                "type": "markdown",
                "content": "# Title\n\nContent here",
            }

            response = await client.post(
                "/api/firecrawl",
                json={"url": "https://example.com/article", "parse_pdf": False},
            )

            assert response.status_code == 200
            data = response.json()
            assert data["type"] == "markdown"
            assert "Title" in data["content"]

    async def test_firecrawl_missing_url_field(
        self, client: AsyncClient
    ) -> None:
        """测试缺少必需的 url 字段"""
        response = await client.post(
            "/api/firecrawl",
            json={"parse_pdf": False},
        )

        assert response.status_code == 422

    async def test_firecrawl_error_handling(
        self, client: AsyncClient
    ) -> None:
        """测试错误处理"""
        with patch("src.api.firecrawl_scrape_util") as mock_scrape:
            mock_scrape.side_effect = Exception("Crawl failed")

            response = await client.post(
                "/api/firecrawl",
                json={"url": "https://example.com", "parse_pdf": False},
            )

            assert response.status_code == 500
            data = response.json()
            assert "detail" in data

    async def test_firecrawl_with_http_url(
        self, client: AsyncClient
    ) -> None:
        """测试 HTTP (非 HTTPS) URL"""
        with patch("src.api.firecrawl_scrape_util") as mock_scrape:
            mock_scrape.return_value = {"type": "markdown", "content": "content"}

            response = await client.post(
                "/api/firecrawl",
                json={"url": "http://example.com", "parse_pdf": False},
            )

            assert response.status_code == 200

    async def test_firecrawl_with_complex_url(
        self, client: AsyncClient
    ) -> None:
        """测试包含查询参数和片段的复杂 URL"""
        complex_url = "https://example.com/path?query=value&sort=date#section"

        with patch("src.api.firecrawl_scrape_util") as mock_scrape:
            mock_scrape.return_value = {"type": "markdown", "content": "content"}

            response = await client.post(
                "/api/firecrawl",
                json={"url": complex_url, "parse_pdf": False},
            )

            assert response.status_code == 200
            mock_scrape.assert_called_once()

    async def test_firecrawl_default_parse_pdf_value(
        self, client: AsyncClient
    ) -> None:
        """测试默认 parse_pdf 值"""
        with patch("src.api.firecrawl_scrape_util") as mock_scrape:
            mock_scrape.return_value = {"type": "markdown", "content": "content"}

            response = await client.post(
                "/api/firecrawl",
                json={"url": "https://example.com"},
            )

            assert response.status_code == 200

    async def test_firecrawl_response_structure(
        self, client: AsyncClient
    ) -> None:
        """测试响应结构"""
        with patch("src.api.firecrawl_scrape_util") as mock_scrape:
            mock_scrape.return_value = {
                "type": "markdown",
                "content": "test content",
            }

            response = await client.post(
                "/api/firecrawl",
                json={"url": "https://example.com", "parse_pdf": False},
            )

            assert response.status_code == 200
            data = response.json()
            assert isinstance(data, dict)
            assert "type" in data
            assert "content" in data
            assert len(data) == 2

    async def test_firecrawl_with_empty_content(
        self, client: AsyncClient
    ) -> None:
        """测试空内容响应"""
        with patch("src.api.firecrawl_scrape_util") as mock_scrape:
            mock_scrape.return_value = {"type": "markdown", "content": ""}

            response = await client.post(
                "/api/firecrawl",
                json={"url": "https://example.com", "parse_pdf": False},
            )

            assert response.status_code == 200
            data = response.json()
            assert data["content"] == ""

    async def test_firecrawl_with_unicode_content(
        self, client: AsyncClient
    ) -> None:
        """测试 Unicode 内容"""
        unicode_content = "# 中文标题\n\nThis is a mix of 中文 and English."

        with patch("src.api.firecrawl_scrape_util") as mock_scrape:
            mock_scrape.return_value = {"type": "markdown", "content": unicode_content}

            response = await client.post(
                "/api/firecrawl",
                json={"url": "https://example.com", "parse_pdf": False},
            )

            assert response.status_code == 200
            data = response.json()
            assert "中文" in data["content"]

    async def test_firecrawl_with_base64_content(
        self, client: AsyncClient
    ) -> None:
        """测试 Base64 编码内容"""
        original_content = "Special content: 你好世界 🌍"
        base64_content = base64.b64encode(original_content.encode()).decode()

        with patch("src.api.firecrawl_scrape_util") as mock_scrape:
            mock_scrape.return_value = {"type": "markdown", "content": base64_content}

            response = await client.post(
                "/api/firecrawl",
                json={"url": "https://example.com", "parse_pdf": False},
            )

            assert response.status_code == 200
            data = response.json()
            assert data["content"] == base64_content

    async def test_firecrawl_pdf_url(
        self, client: AsyncClient
    ) -> None:
        """测试 PDF URL"""
        with patch("src.api.firecrawl_scrape_util") as mock_scrape:
            mock_scrape.return_value = {
                "type": "pdf",
                "content": base64.b64encode(b"%PDF-1.4").decode(),
            }

            response = await client.post(
                "/api/firecrawl",
                json={
                    "url": "https://example.com/document.pdf",
                    "parse_pdf": False,
                },
            )

            assert response.status_code == 200
            data = response.json()
            assert data["type"] == "pdf"
