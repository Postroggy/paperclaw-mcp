"""测试 WebFetch 相关模型和响应类"""
from src.error_codes import ErrorCode, WebFetchSuccessResponse, SuccessResponse, V2Response
from src.model import WebFetchRequest, WebFetchResultItem


class TestWebFetchRequest:
    """WebFetchRequest 请求模型测试"""

    def test_url_required(self) -> None:
        """测试 url 为必填字段"""
        import pytest

        with pytest.raises(Exception):
            WebFetchRequest()

    def test_default_values(self) -> None:
        """测试默认值"""
        req = WebFetchRequest(url="https://example.com")

        assert req.url == "https://example.com"
        assert req.only_main_content is True
        assert req.formats == ["markdown", "summary"]

    def test_custom_values(self) -> None:
        """测试自定义值"""
        req = WebFetchRequest(
            url="https://example.com",
            only_main_content=False,
            formats=["html"],
        )

        assert req.url == "https://example.com"
        assert req.only_main_content is False
        assert req.formats == ["html"]

    def test_null_formats(self) -> None:
        """测试 formats=None"""
        req = WebFetchRequest(url="https://example.com", formats=None)

        assert req.formats is None


class TestWebFetchResultItem:
    """WebFetchResultItem 结果模型测试"""

    def test_required_fields(self) -> None:
        """测试必填字段"""
        item = WebFetchResultItem(
            url="https://example.com",
            title="Test Title",
        )

        assert item.url == "https://example.com"
        assert item.title == "Test Title"
        assert item.markdown == ""
        assert item.summary == ""

    def test_all_fields(self) -> None:
        """测试全部字段"""
        item = WebFetchResultItem(
            url="https://example.com",
            title="Test",
            markdown="# Content",
            summary="Summary text",
        )

        assert item.markdown == "# Content"
        assert item.summary == "Summary text"

    def test_model_dump(self) -> None:
        """测试 model_dump 输出"""
        item = WebFetchResultItem(
            url="https://example.com",
            title="Test",
            markdown="# Hello",
            summary="World",
        )
        dumped = item.model_dump()

        assert isinstance(dumped, dict)
        assert dumped["url"] == "https://example.com"
        assert dumped["title"] == "Test"
        assert dumped["markdown"] == "# Hello"
        assert dumped["summary"] == "World"


class TestWebFetchSuccessResponse:
    """WebFetchSuccessResponse 响应类测试"""

    def test_default_response(self) -> None:
        """测试默认响应"""
        resp = WebFetchSuccessResponse()

        assert resp.code == 0
        assert resp.msg == "ok"
        assert resp.data == {}

    def test_with_data(self) -> None:
        """测试带数据的响应"""
        data = {"url": "https://example.com", "title": "Test"}
        resp = WebFetchSuccessResponse(data=data)

        assert resp.code == 0
        assert resp.msg == "ok"
        assert resp.data == data

    def test_data_is_dict_not_list(self) -> None:
        """测试 data 为字典而非列表"""
        resp = WebFetchSuccessResponse(data={"key": "value"})

        assert isinstance(resp.data, dict)

    def test_none_data_defaults_to_empty_dict(self) -> None:
        """测试 data=None 默认为空字典"""
        resp = WebFetchSuccessResponse(data=None)

        assert resp.data == {}

    def test_model_dump(self) -> None:
        """测试 model_dump 输出"""
        resp = WebFetchSuccessResponse(data={"url": "https://test.com"})
        dumped = resp.model_dump()

        assert dumped["code"] == 0
        assert dumped["msg"] == "ok"
        assert dumped["data"]["url"] == "https://test.com"


class TestV2ResponseDataField:
    """V2Response data 字段 Union 类型测试"""

    def test_data_as_list(self) -> None:
        """测试 data 为列表"""
        resp = SuccessResponse(data=[{"key": "value"}])

        assert isinstance(resp.data, list)
        assert len(resp.data) == 1

    def test_data_as_dict(self) -> None:
        """测试 data 为字典"""
        resp = WebFetchSuccessResponse(data={"key": "value"})

        assert isinstance(resp.data, dict)
        assert resp.data["key"] == "value"

    def test_web_fetch_vs_web_search_data_type(self) -> None:
        """验证 WebFetch 返回 dict，WebSearch 返回 list"""
        fetch_resp = WebFetchSuccessResponse(data={"url": "test"})
        search_resp = SuccessResponse(data=[{"url": "test"}])

        assert isinstance(fetch_resp.data, dict)
        assert isinstance(search_resp.data, list)
