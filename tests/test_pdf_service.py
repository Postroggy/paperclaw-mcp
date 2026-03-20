"""测试 MarkdownToPDFService。"""

from src.pdf_service.service import MarkdownToPDFService


class TestMarkdownToPDFService:
    """测试 Markdown 转 PDF 的 HTML 预处理。"""

    def test_wraps_digit_mixed_tokens_for_compact_spacing(self) -> None:
        """带数字的行内 token 应包裹紧凑样式，避免 PDF 中字距异常拉大。"""
        service = MarkdownToPDFService()

        html = service.markdown_to_html(
            "或是对某个特定蛋白质名称（如 'p53'、'Tau'、'SOD1'、'2024' 等）的错误转录或简称。"
        )

        assert '<span class="compact-token">p53</span>' in html
        assert '<span class="compact-token">SOD1</span>' in html
        assert '<span class="compact-token">2024</span>' in html
        assert "Tau" in html
        assert '<span class="compact-token">Tau</span>' not in html

    def test_does_not_wrap_code_block_tokens(self) -> None:
        """代码块中的 token 不应被额外包裹，避免破坏代码样式。"""
        service = MarkdownToPDFService()

        html = service.markdown_to_html("正文中的 p53\n\n`p53 2024`")

        assert '<span class="compact-token">p53</span>' in html
        assert '<code>p53 2024</code>' in html

    def test_compact_token_css_is_present(self) -> None:
        """完整 HTML 中应包含紧凑 token 的样式定义。"""
        service = MarkdownToPDFService()

        full_html = service.generate_full_html(
            '<p><span class="compact-token">p53</span></p>'
        )

        assert ".compact-token" in full_html
        assert 'white-space: nowrap;' in full_html
        assert 'letter-spacing: 0;' in full_html

    def test_print_table_css_allows_cross_page_rendering(self) -> None:
        """打印样式应允许表格跨页，并在新页重复表头。"""
        service = MarkdownToPDFService()

        full_html = service.generate_full_html(
            "<table><thead><tr><th>列</th></tr></thead><tbody><tr><td>值</td></tr></tbody></table>"
        )

        assert "table {" in full_html
        assert "page-break-inside: auto;" in full_html
        assert "break-inside: auto;" in full_html
        assert "thead { display: table-header-group; }" in full_html
        assert "tfoot { display: table-footer-group; }" in full_html
