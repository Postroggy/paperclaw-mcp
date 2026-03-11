"""测试 src.exceptions 模块"""

import pytest

from fastapi import HTTPException

from src.exceptions import (
    APIError,
    ExternalServiceError,
    FeatureDisabledError,
    FireCrawlError,
    NotFoundError,
    PaperSearchError,
    PatentSearchError,
    SerpAPIError,
    ServiceUnavailableError,
    ValidationError,
)


class TestAPIError:
    """测试 APIError 基类"""

    def test_is_http_exception(self) -> None:
        """测试 APIError 是 HTTPException 的子类"""
        err = APIError(status_code=500, detail="test")
        assert isinstance(err, HTTPException)

    def test_status_code(self) -> None:
        """测试状态码正确设置"""
        err = APIError(status_code=400, detail="test")
        assert err.status_code == 400

    def test_detail(self) -> None:
        """测试 detail 正确设置"""
        err = APIError(status_code=500, detail="错误详情")
        assert err.detail == "错误详情"


class TestValidationError:
    """测试 ValidationError"""

    def test_status_code_400(self) -> None:
        """测试状态码为 400"""
        err = ValidationError(detail="参数错误")
        assert err.status_code == 400

    def test_detail_message(self) -> None:
        """测试错误消息"""
        err = ValidationError(detail="查询参数不能为空")
        assert err.detail == "查询参数不能为空"


class TestNotFoundError:
    """测试 NotFoundError"""

    def test_status_code_404(self) -> None:
        """测试状态码为 404"""
        err = NotFoundError()
        assert err.status_code == 404

    def test_default_detail(self) -> None:
        """测试默认错误消息"""
        err = NotFoundError()
        assert err.detail == "资源未找到"

    def test_custom_detail(self) -> None:
        """测试自定义错误消息"""
        err = NotFoundError(detail="文献不存在")
        assert err.detail == "文献不存在"


class TestServiceUnavailableError:
    """测试 ServiceUnavailableError"""

    def test_status_code_503(self) -> None:
        """测试状态码为 503"""
        err = ServiceUnavailableError()
        assert err.status_code == 503

    def test_default_detail(self) -> None:
        """测试默认错误消息"""
        err = ServiceUnavailableError()
        assert err.detail == "服务暂不可用"


class TestFeatureDisabledError:
    """测试 FeatureDisabledError"""

    def test_is_service_unavailable(self) -> None:
        """测试是 ServiceUnavailableError 的子类"""
        err = FeatureDisabledError()
        assert isinstance(err, ServiceUnavailableError)

    def test_status_code_503(self) -> None:
        """测试状态码为 503"""
        err = FeatureDisabledError()
        assert err.status_code == 503

    def test_default_detail(self) -> None:
        """测试默认错误消息"""
        err = FeatureDisabledError()
        assert err.detail == "该功能未启用"

    def test_custom_feature(self) -> None:
        """测试自定义功能名称"""
        err = FeatureDisabledError(feature="专利搜索")
        assert err.detail == "专利搜索未启用"


class TestExternalServiceError:
    """测试 ExternalServiceError"""

    def test_status_code_502(self) -> None:
        """测试状态码为 502"""
        err = ExternalServiceError(service="TestService", detail="connection failed")
        assert err.status_code == 502

    def test_detail_without_detail(self) -> None:
        """测试无 detail 时的错误消息"""
        err = ExternalServiceError(service="TestService")
        assert err.detail == "TestService服务调用失败"

    def test_detail_with_detail(self) -> None:
        """测试有 detail 时的错误消息"""
        err = ExternalServiceError(service="TestService", detail="connection failed")
        assert err.detail == "TestService服务调用失败: connection failed"


class TestSerpAPIError:
    """测试 SerpAPIError"""

    def test_is_external_service_error(self) -> None:
        """测试是 ExternalServiceError 的子类"""
        err = SerpAPIError()
        assert isinstance(err, ExternalServiceError)

    def test_status_code_502(self) -> None:
        """测试状态码为 502"""
        err = SerpAPIError()
        assert err.status_code == 502

    def test_default_detail(self) -> None:
        """测试默认错误消息"""
        err = SerpAPIError()
        assert err.detail == "信息检索服务调用失败"

    def test_custom_detail(self) -> None:
        """测试自定义错误消息"""
        err = SerpAPIError(detail="API key 无效")
        assert "API key 无效" in err.detail
        assert "信息检索" in err.detail


class TestFireCrawlError:
    """测试 FireCrawlError"""

    def test_is_external_service_error(self) -> None:
        """测试是 ExternalServiceError 的子类"""
        err = FireCrawlError()
        assert isinstance(err, ExternalServiceError)

    def test_status_code_502(self) -> None:
        """测试状态码为 502"""
        err = FireCrawlError()
        assert err.status_code == 502

    def test_default_detail(self) -> None:
        """测试默认错误消息"""
        err = FireCrawlError()
        assert err.detail == "内容抓取服务调用失败"

    def test_custom_detail(self) -> None:
        """测试自定义错误消息"""
        err = FireCrawlError(detail="timeout")
        assert "timeout" in err.detail


class TestPaperSearchError:
    """测试 PaperSearchError"""

    def test_is_external_service_error(self) -> None:
        """测试是 ExternalServiceError 的子类"""
        err = PaperSearchError()
        assert isinstance(err, ExternalServiceError)

    def test_status_code_502(self) -> None:
        """测试状态码为 502"""
        err = PaperSearchError()
        assert err.status_code == 502


class TestPatentSearchError:
    """测试 PatentSearchError"""

    def test_is_external_service_error(self) -> None:
        """测试是 ExternalServiceError 的子类"""
        err = PatentSearchError()
        assert isinstance(err, ExternalServiceError)

    def test_status_code_502(self) -> None:
        """测试状态码为 502"""
        err = PatentSearchError()
        assert err.status_code == 502
