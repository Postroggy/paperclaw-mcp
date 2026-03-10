"""测试 paper_search.pdf 模块"""

import pytest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from src.paper_search.pdf import _is_pdf_file, download_pdf_to_cache
from src.paper_search.config import Settings


class TestIsPdfFile:
    """测试 _is_pdf_file 函数"""

    def test_is_pdf_file_valid_pdf(self, tmp_path: Path) -> None:
        """测试识别有效的 PDF 文件"""
        pdf_path = tmp_path / "test.pdf"
        pdf_path.write_bytes(b"%PDF-1.4\n%test content")
        assert _is_pdf_file(pdf_path) is True

    def test_is_pdf_file_invalid_magic(self, tmp_path: Path) -> None:
        """测试非 PDF 文件"""
        txt_path = tmp_path / "test.txt"
        txt_path.write_bytes(b"Hello, world!")
        assert _is_pdf_file(txt_path) is False

    def test_is_pdf_file_nonexistent(self, tmp_path: Path) -> None:
        """测试不存在的文件"""
        nonexistent = tmp_path / "nonexistent.pdf"
        assert _is_pdf_file(nonexistent) is False

    def test_is_pdf_file_empty_file(self, tmp_path: Path) -> None:
        """测试空文件"""
        empty_path = tmp_path / "empty.pdf"
        empty_path.write_bytes(b"")
        assert _is_pdf_file(empty_path) is False

    def test_is_pdf_file_partial_magic(self, tmp_path: Path) -> None:
        """测试部分魔数"""
        partial_path = tmp_path / "partial.pdf"
        partial_path.write_bytes(b"%PD")
        assert _is_pdf_file(partial_path) is False


class TestDownloadPdfToCache:
    """测试 download_pdf_to_cache 函数"""

    @pytest.fixture
    def mock_settings(self, tmp_path: Path) -> Settings:
        """创建测试用的 Settings"""
        return Settings(
            storage_dir=tmp_path / "pdf_cache",
        )

    @pytest.fixture
    def mock_client(self) -> MagicMock:
        """创建模拟的 HTTPClient"""
        client = AsyncMock()
        client.download_to_file = AsyncMock(return_value=True)
        return client

    async def test_download_with_empty_url(self, mock_client: MagicMock, mock_settings: Settings) -> None:
        """测试空 URL 返回 None"""
        result = await download_pdf_to_cache(
            mock_client,
            url="",
            settings=mock_settings,
            file_stem="test",
        )
        assert result is None

    async def test_download_with_whitespace_url(self, mock_client: MagicMock, mock_settings: Settings) -> None:
        """测试仅包含空格的 URL 返回 None"""
        result = await download_pdf_to_cache(
            mock_client,
            url="   ",
            settings=mock_settings,
            file_stem="test",
        )
        assert result is None

    async def test_download_with_none_url(self, mock_client: MagicMock, mock_settings: Settings) -> None:
        """测试 None URL 返回 None"""
        result = await download_pdf_to_cache(
            mock_client,
            url=None,
            settings=mock_settings,
            file_stem="test",
        )
        assert result is None

    async def test_download_success(self, mock_client: MagicMock, mock_settings: Settings, tmp_path: Path) -> None:
        """测试成功下载 PDF"""
        url = "https://example.com/paper.pdf"

        # 模拟成功下载 - url 是位置参数，dest_path 是关键字参数
        async def mock_download(url, *, dest_path) -> bool:
            dest_path.write_bytes(b"%PDF-1.4\n%content")
            return True

        mock_client.download_to_file = AsyncMock(side_effect=mock_download)

        result = await download_pdf_to_cache(
            mock_client,
            url=url,
            settings=mock_settings,
            file_stem="test_paper",
        )

        assert result is not None
        assert result.name == "test_paper.pdf"
        assert _is_pdf_file(result)

    async def test_download_cached_file(self, mock_client: MagicMock, mock_settings: Settings, tmp_path: Path) -> None:
        """测试使用缓存的 PDF 文件"""
        url = "https://example.com/paper.pdf"
        cache_dir = mock_settings.pdf_dir
        cache_dir.mkdir(parents=True, exist_ok=True)

        # 创建已缓存的 PDF
        cached_pdf = cache_dir / "test_paper.pdf"
        cached_pdf.write_bytes(b"%PDF-1.4\n%cached")

        result = await download_pdf_to_cache(
            mock_client,
            url=url,
            settings=mock_settings,
            file_stem="test_paper",
        )

        assert result == cached_pdf
        # 不应该调用下载
        mock_client.download_to_file.assert_not_awaited()

    async def test_download_creates_pdf_dir(self, mock_client: MagicMock, tmp_path: Path) -> None:
        """测试创建 PDF 缓存目录"""
        settings = Settings(storage_dir=tmp_path / "new_cache" / "nested")
        url = "https://example.com/paper.pdf"

        async def mock_download(url, *, dest_path) -> bool:
            dest_path.write_bytes(b"%PDF-1.4\n%content")
            return True

        mock_client.download_to_file = AsyncMock(side_effect=mock_download)

        await download_pdf_to_cache(
            mock_client,
            url=url,
            settings=settings,
            file_stem="test",
        )

        assert settings.pdf_dir.exists()
        assert settings.pdf_dir.is_dir()

    async def test_download_failure(self, mock_client: MagicMock, mock_settings: Settings) -> None:
        """测试下载失败"""
        url = "https://example.com/paper.pdf"
        mock_client.download_to_file = AsyncMock(return_value=False)

        result = await download_pdf_to_cache(
            mock_client,
            url=url,
            settings=mock_settings,
            file_stem="test",
        )

        assert result is None

    async def test_download_invalid_pdf_content(self, mock_client: MagicMock, mock_settings: Settings) -> None:
        """测试下载了非 PDF 内容"""
        url = "https://example.com/fake.pdf"

        async def mock_download(url, *, dest_path) -> bool:
            dest_path.write_bytes(b"Not a PDF")
            return True

        mock_client.download_to_file = AsyncMock(side_effect=mock_download)

        result = await download_pdf_to_cache(
            mock_client,
            url=url,
            settings=mock_settings,
            file_stem="fake",
        )

        assert result is None

    async def test_download_empty_cached_file(self, mock_client: MagicMock, mock_settings: Settings, tmp_path: Path) -> None:
        """测试空缓存文件被重新下载"""
        url = "https://example.com/paper.pdf"
        cache_dir = mock_settings.pdf_dir
        cache_dir.mkdir(parents=True, exist_ok=True)

        # 创建空文件
        cached_pdf = cache_dir / "test_paper.pdf"
        cached_pdf.write_bytes(b"")

        async def mock_download(url, *, dest_path) -> bool:
            dest_path.write_bytes(b"%PDF-1.4\n%new")
            return True

        mock_client.download_to_file = AsyncMock(side_effect=mock_download)

        result = await download_pdf_to_cache(
            mock_client,
            url=url,
            settings=mock_settings,
            file_stem="test_paper",
        )

        assert result is not None
        mock_client.download_to_file.assert_awaited_once()

    async def test_download_invalid_cached_file(self, mock_client: MagicMock, mock_settings: Settings, tmp_path: Path) -> None:
        """测试无效的缓存文件被重新下载"""
        url = "https://example.com/paper.pdf"
        cache_dir = mock_settings.pdf_dir
        cache_dir.mkdir(parents=True, exist_ok=True)

        # 创建无效的 PDF 文件
        cached_pdf = cache_dir / "test_paper.pdf"
        cached_pdf.write_bytes(b"Invalid PDF")

        async def mock_download(url, *, dest_path) -> bool:
            dest_path.write_bytes(b"%PDF-1.4\n%new")
            return True

        mock_client.download_to_file = AsyncMock(side_effect=mock_download)

        result = await download_pdf_to_cache(
            mock_client,
            url=url,
            settings=mock_settings,
            file_stem="test_paper",
        )

        assert result is not None
        mock_client.download_to_file.assert_awaited_once()

    async def test_safe_filename_component(self, mock_client: MagicMock, mock_settings: Settings) -> None:
        """测试文件名被安全处理"""
        url = "https://example.com/paper.pdf"

        async def mock_download(url, *, dest_path) -> bool:
            dest_path.write_bytes(b"%PDF-1.4\n%content")
            return True

        mock_client.download_to_file = AsyncMock(side_effect=mock_download)

        result = await download_pdf_to_cache(
            mock_client,
            url=url,
            settings=mock_settings,
            file_stem="test/paper?name",
        )

        # 文件名应该被安全处理
        assert result is not None
        assert "/" not in result.name
        assert "?" not in result.name
