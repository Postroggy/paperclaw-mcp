"""Pytest 配置和共享 fixtures"""
from typing import AsyncGenerator, Generator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient, Response
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

# 导入路由器和中间件来创建测试应用
from src.api import router as api_v1_router
from src.api_v2 import router as api_v2_router
from src.exceptions import V2APIError
from src.middleware import ErrorHandlingMiddleware, LoggingMiddleware
from src.paper_search.models import Paper
from src.patent_search.models import Patent
from src.paper_search.llm import LLMConfig


@pytest.fixture(scope="session")
def app() -> FastAPI:
    """返回 FastAPI 应用实例 (用于测试)"""
    test_app = FastAPI(
        title="MCP Server (Test)",
        version="1.0.0",
        debug=True,
    )

    # V2APIError 异常处理器 - 必须在中间件之前注册
    # 因为 V2APIError 继承自 HTTPException，FastAPI 的默认异常处理器会先捕获它
    @test_app.exception_handler(V2APIError)
    async def v2_api_error_handler(request: Request, exc: V2APIError) -> JSONResponse:
        """处理 v2 API 业务异常"""
        return JSONResponse(
            status_code=200,
            content={"code": exc.code, "msg": exc.msg, "data": []},
        )

    # 注册中间件
    test_app.add_middleware(ErrorHandlingMiddleware)
    test_app.add_middleware(LoggingMiddleware)
    test_app.include_router(api_v1_router)
    test_app.include_router(api_v2_router)
    return test_app


@pytest.fixture
async def client(app: FastAPI) -> AsyncGenerator[AsyncClient, None]:
    """异步 HTTP 客户端 fixture"""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def mock_httpx_client() -> MagicMock:
    """Mock httpx.AsyncClient"""
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"organic_results": []}
    mock_client.get.return_value = mock_response
    mock_client.getattr.return_value = mock_response
    return mock_client


@pytest.fixture
def mock_firecrawl_client() -> MagicMock:
    """Mock Firecrawl AsyncFirecrawl client"""
    mock_client = MagicMock()
    mock_scrape_result = MagicMock()
    mock_scrape_result.success = True
    mock_scrape_result.markdown = "# Test Content"
    mock_client.scrape = AsyncMock(return_value=mock_scrape_result)
    return mock_client


@pytest.fixture
def sample_serpapi_response() -> dict:
    """示例 SerpAPI 响应"""
    return {
        "organic_results": [
            {
                "position": 1,
                "title": "Test Paper Title",
                "link": "https://example.com/paper1",
                "snippet": "This is a test abstract for the paper.",
                "date": "Jan 15, 2024",
            },
            {
                "position": 2,
                "title": "Another Test Paper",
                "link": "https://example.com/paper2",
                "snippet": "Another test abstract here.",
                "date": "Feb 20, 2024",
            },
        ]
    }


@pytest.fixture
def sample_paper_search_response() -> list[dict]:
    """示例 PaperSearch 响应"""
    return [
        {
            "title": "Large Language Models for Information Retrieval",
            "abstract": "This paper explores the use of LLMs in IR systems.",
            "url": "https://example.com/paper1",
            "doi": "10.1234/example.1234",
            "authors": "Smith, J.; Doe, J.",
            "pdf_url": "https://example.com/paper1.pdf",
            "oa_paper_url": "https://example.com/open.pdf",
            "agent_remark": "本文讨论了LLM在信息检索中的应用",
            "source_platform": "SemanticScholar",
        },
        {
            "title": "Retrieval-Augmented Generation",
            "abstract": "RAG combines retrieval with generation.",
            "url": "https://example.com/paper2",
            "doi": "10.1234/example.5678",
            "authors": "Brown, A.; Wilson, B.",
            "pdf_url": "https://example.com/paper2.pdf",
            "oa_paper_url": "",
            "agent_remark": "RAG结合了检索和生成技术",
            "source_platform": "OpenAlex",
        },
    ]


@pytest.fixture
def sample_patent_search_response() -> list[dict]:
    """示例 PatentSearch 响应"""
    return [
        {
            "title": "Patent on Information Retrieval",
            "abstract": "A method for retrieving relevant documents.",
            "url": "https://patents.example.com/12345",
            "patent_number": "US12345678",
            "application_number": "US20220123456",
            "assignee": "Tech Corp",
            "inventors": "Inventor One; Inventor Two",
            "pdf_url": "https://patents.example.com/12345.pdf",
            "agent_remark": "该专利描述了一种文档检索方法",
            "source_platform": "google_patents",
        }
    ]


@pytest.fixture
def sample_firecrawl_response() -> dict:
    """示例 Firecrawl 响应"""
    return {
        "type": "markdown",
        "content": "# Test Page\n\nThis is a test page content.",
    }


@pytest.fixture
def mock_paper_search() -> AsyncMock:
    """Mock paper_search 函数"""
    mock = AsyncMock()
    mock.return_value = '[{"title": "Test Paper", "abstract": "Test abstract"}]'
    return mock


@pytest.fixture
def mock_patent_search() -> AsyncMock:
    """Mock search_patents 函数"""
    mock = AsyncMock()
    mock.return_value = [{"title": "Test Patent", "abstract": "Test abstract"}]
    return mock


@pytest.fixture
def set_test_env_vars(monkeypatch) -> None:
    """设置测试环境变量"""
    monkeypatch.setenv("HOST", "127.0.0.1")
    monkeypatch.setenv("PORT", "8001")
    monkeypatch.setenv("DEBUG", "True")
    monkeypatch.setenv("PATENTSEARCH_ENABLED", "True")
    monkeypatch.setenv("SEARCH_ENABLE", "SERPAPI")
    monkeypatch.setenv("SERPAPI_API_KEY", "test_key_123")
    monkeypatch.setenv("FIRECRAWL_API_KEY", "test_fc_key_123")


# ============================================================================
# LLM Fixtures
# ============================================================================


@pytest.fixture
def mock_llm_config() -> LLMConfig:
    """LLM 配置 fixture"""
    return LLMConfig(
        base_url="http://test-llm",
        api_key="test-key",
        max_retries=3,
    )


@pytest.fixture
def sample_llm_chat_response() -> dict:
    """示例 LLM chat completion 响应"""
    return {
        "choices": [
            {
                "message": {
                    "content": "This is a test summary of the paper."
                }
            }
        ]
    }


@pytest.fixture
def sample_llm_embeddings_response() -> dict:
    """示例 LLM embeddings 响应"""
    return {
        "data": [
            {"embedding": [0.1] * 1536},
            {"embedding": [0.2] * 1536},
            {"embedding": [0.3] * 1536},
        ]
    }


@pytest.fixture
def sample_llm_rerank_response() -> dict:
    """示例 LLM rerank 响应"""
    return {
        "results": [
            {"index": 0, "relevance_score": 0.95},
            {"index": 2, "relevance_score": 0.87},
            {"index": 1, "relevance_score": 0.65},
        ]
    }


# ============================================================================
# Model Fixtures
# ============================================================================


@pytest.fixture
def mock_paper() -> Paper:
    """示例 Paper 对象"""
    return Paper(
        title="Test Paper Title",
        abstract="This is a test abstract for the paper.",
        url="https://example.com/paper1",
        doi="10.1234/test.1234",
        authors="Smith, J.; Doe, J.",
        source_platform="TestPlatform",
        pdf_url="https://example.com/paper1.pdf",
        oa_paper_url="https://example.com/open.pdf",
        agent_remark="Test summary",
    )


@pytest.fixture
def mock_papers() -> list[Paper]:
    """示例 Paper 列表"""
    return [
        Paper(
            title="Large Language Models for Information Retrieval",
            abstract="This paper explores LLMs in IR systems.",
            url="https://example.com/paper1",
            doi="10.1234/llm.ir.2024",
            authors="Smith, J.; Doe, J.",
            source_platform="SemanticScholar",
            pdf_url="https://example.com/paper1.pdf",
            oa_paper_url="https://example.com/open.pdf",
        ),
        Paper(
            title="Retrieval-Augmented Generation",
            abstract="RAG combines retrieval with generation.",
            url="https://example.com/paper2",
            doi="10.1234/rag.2024",
            authors="Brown, A.; Wilson, B.",
            source_platform="OpenAlex",
            pdf_url="https://example.com/paper2.pdf",
        ),
        Paper(
            title="Attention Is All You Need",
            abstract="Transformers architecture paper.",
            url="https://example.com/paper3",
            doi="10.1234/transformer.2017",
            authors="Vaswani, A.; et al.",
            source_platform="ArXiv",
        ),
    ]


@pytest.fixture
def mock_patent() -> Patent:
    """示例 Patent 对象"""
    return Patent(
        title="Test Patent Title",
        abstract="This is a test abstract for the patent.",
        patent_number="US12345678",
        application_number="US20230123456",
        assignee="Tech Corp",
        inventors="Inventor One; Inventor Two",
        url="https://patents.example.com/12345",
        pdf_url="https://patents.example.com/12345.pdf",
        source_platform="google_patents",
    )


@pytest.fixture
def mock_patents() -> list[Patent]:
    """示例 Patent 列表"""
    return [
        Patent(
            title="Information Retrieval Method",
            abstract="A method for retrieving relevant documents.",
            patent_number="US12345678",
            application_number="US20230123456",
            assignee="Tech Corp",
            inventors="Inventor One; Inventor Two",
            url="https://patents.example.com/12345",
            source_platform="google_patents",
        ),
        Patent(
            title="Document Search System",
            abstract="A system for searching documents efficiently.",
            patent_number="US87654321",
            application_number="US20240987654",
            assignee="Search Inc",
            inventors="Developer A; Developer B",
            url="https://patents.example.com/8765",
            source_platform="google_patents",
        ),
    ]


# ============================================================================
# HTTP Client Mock Fixtures
# ============================================================================


@pytest.fixture
def mock_http_response():
    """Mock HTTP 响应"""
    def _create_response(status_code: int = 200, json_data: dict | None = None, text: str = ""):
        response = MagicMock()
        response.status_code = status_code
        if json_data is not None:
            response.json.return_value = json_data
        else:
            response.json.side_effect = Exception("No JSON data")
        response.text = text
        return response
    return _create_response
