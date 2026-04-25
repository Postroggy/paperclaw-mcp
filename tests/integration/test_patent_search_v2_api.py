"""PatentSearch v2 API 集成测试

测试 /api/v2/patent_search 端点的完整流程
"""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient
from fastapi import FastAPI

from src.api_v2 import router as api_v2_router
from src.exceptions import V2APIError
from src.middleware import ErrorHandlingMiddleware, LoggingMiddleware
from src.model import PatentSearchRequest
from src.patent_search.models import Patent


@pytest.fixture(scope="module")
def integration_app() -> FastAPI:
    """创建集成测试用的 FastAPI 应用"""
    test_app = FastAPI(title="Integration Test App", debug=True)

    # V2APIError 异常处理器
    @test_app.exception_handler(V2APIError)
    async def v2_api_error_handler(request, exc: V2APIError):
        from fastapi.responses import JSONResponse
        return JSONResponse(
            status_code=200,
            content={"code": exc.code, "msg": exc.msg, "data": []},
        )

    # 注册中间件和路由
    test_app.add_middleware(ErrorHandlingMiddleware)
    test_app.add_middleware(LoggingMiddleware)
    test_app.include_router(api_v2_router)

    return test_app


@pytest.fixture
async def integration_client(integration_app: FastAPI) -> AsyncClient:
    """集成测试 HTTP 客户端"""
    transport = ASGITransport(app=integration_app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def mock_patents() -> list[Patent]:
    """模拟 Patent 对象列表"""
    return [
        Patent(
            title="Information Retrieval Method",
            abstract="A method for retrieving relevant documents.",
            patent_number="US12345678",
            application_number="US20230123456",
            assignee="Tech Corp",
            inventors="Inventor One; Inventor Two",
            url="https://patents.google.com/patent/US12345678",
            pdf_url="https://patents.google.com/patent/US12345678.pdf",
            source_platform="GooglePatents",
            filing_date="2023-01-15",
            publication_date="2024-06-20",
            agent_remark="该专利描述了一种高效的文档检索方法",
        ),
        Patent(
            title="Document Search System",
            abstract="A system for searching documents efficiently.",
            patent_number="US87654321",
            application_number="US20240987654",
            assignee="Search Inc",
            inventors="Developer A; Developer B",
            url="https://www.lens.org/lens/patent/87654321",
            pdf_url="https://www.lens.org/lens/patent/87654321.pdf",
            source_platform="LENS",
            filing_date="2024-02-20",
            publication_date="2024-08-15",
            agent_remark="该专利实现了一个分布式文档搜索系统",
        ),
    ]


# ============================================================================
# 集成测试：v2 API 响应格式
# ============================================================================


@pytest.mark.integration
async def test_v2_api_response_format(
    integration_client: AsyncClient,
    mock_patents: list[Patent],
):
    """测试 v2 API 响应格式符合标准

    验证：
    - 响应包含 code, msg, data 字段
    - code = 0 表示成功
    - msg = "ok"
    - data 是列表
    """
    with patch("src.api_v2.search_patents", new_callable=AsyncMock) as mock_search:
        mock_search.return_value = mock_patents

        response = await integration_client.post(
            "/api/v2/patent_search",
            json={
                "query": "information retrieval",
                "platforms": ["google_patents"],
                "limit": 10,
                "enable_rerank": False,
                "enable_summary": False,
            },
        )

        # 验证响应结构
        assert response.status_code == 200
        data = response.json()

        # 验证标准 v2 格式
        assert "code" in data
        assert "msg" in data
        assert "data" in data
        assert data["code"] == 0
        assert data["msg"] == "ok"
        assert isinstance(data["data"], list)


@pytest.mark.integration
async def test_v2_api_platform_snake_case(
    integration_client: AsyncClient,
    mock_patents: list[Patent],
):
    """测试平台名称为蛇形命名

    验证：
    - GooglePatents → google_patents
    - LENS → lens
    """
    with patch("src.api_v2.search_patents", new_callable=AsyncMock) as mock_search:
        mock_search.return_value = mock_patents

        response = await integration_client.post(
            "/api/v2/patent_search",
            json={
                "query": "search",
                "platforms": ["google_patents", "lens"],
                "limit": 10,
            },
        )

        assert response.status_code == 200
        result = response.json()

        # 验证平台名称转换
        patents = result["data"]
        assert len(patents) == 2

        # 第一条：GooglePatents → google_patents
        assert patents[0]["source_platform"] == "google_patents"

        # 第二条：LENS → lens
        assert patents[1]["source_platform"] == "lens"


@pytest.mark.integration
async def test_v2_api_field_completeness(
    integration_client: AsyncClient,
    mock_patents: list[Patent],
):
    """测试字段完整性（只包含 9 个必需字段）

    v2 API 格式必需字段：
    1. title
    2. abstract
    3. url
    4. patent_number
    5. assignee
    6. filing_date
    7. publication_date
    8. agent_remark
    9. source_platform

    不应包含的字段：
    - application_number
    - inventors
    - pdf_url
    """
    with patch("src.api_v2.search_patents", new_callable=AsyncMock) as mock_search:
        mock_search.return_value = mock_patents

        response = await integration_client.post(
            "/api/v2/patent_search",
            json={
                "query": "test",
                "limit": 10,
            },
        )

        assert response.status_code == 200
        result = response.json()
        patents = result["data"]

        # 验证第一条记录
        patent = patents[0]

        # 验证必需的 9 个字段存在
        required_fields = {
            "title",
            "abstract",
            "url",
            "patent_number",
            "assignee",
            "filing_date",
            "publication_date",
            "agent_remark",
            "source_platform",
        }
        assert set(patent.keys()) == required_fields

        # 验证值不为空
        assert patent["title"] == "Information Retrieval Method"
        assert patent["patent_number"] == "US12345678"
        assert patent["source_platform"] == "google_patents"
        assert patent["assignee"] == "Tech Corp"
        assert patent["filing_date"] == "2023-01-15"
        assert patent["publication_date"] == "2024-06-20"

        # 验证不应包含的字段
        assert "application_number" not in patent
        assert "inventors" not in patent
        assert "pdf_url" not in patent


@pytest.mark.integration
async def test_v2_api_with_none_patent(
    integration_client: AsyncClient,
):
    """测试容错处理：当专利列表包含 None 时

    验证转换函数能正确跳过 None 值
    """
    with patch("src.api_v2.search_patents", new_callable=AsyncMock) as mock_search:
        # 返回包含 None 的列表
        mock_search.return_value = [
            Patent(
                title="Valid Patent",
                abstract="Valid abstract",
                patent_number="US111",
                application_number="US20230111",
                assignee="Test Corp",
                inventors="Test Inventor",
                url="https://test.com",
                pdf_url="https://test.com.pdf",
                source_platform="GooglePatents",
                filing_date="2023-01-01",
                publication_date="2024-01-01",
                agent_remark="Test remark",
            ),
            None,  # 无效数据
            Patent(
                title="Another Valid Patent",
                abstract="Another abstract",
                patent_number="US222",
                application_number="US20230222",
                assignee="Another Corp",
                inventors="Another Inventor",
                url="https://test2.com",
                pdf_url="https://test2.com.pdf",
                source_platform="LENS",
                filing_date="2023-02-01",
                publication_date="2024-02-01",
                agent_remark="Another remark",
            ),
        ]

        response = await integration_client.post(
            "/api/v2/patent_search",
            json={"query": "test"},
        )

        assert response.status_code == 200
        result = response.json()

        # 应该只返回 2 条有效数据（跳过 None）
        assert len(result["data"]) == 2
        assert result["data"][0]["patent_number"] == "US111"
        assert result["data"][1]["patent_number"] == "US222"
