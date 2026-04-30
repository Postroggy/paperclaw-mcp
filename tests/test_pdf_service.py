"""测试 MarkdownToPDFService。"""

import asyncio
import html as html_module
import re
from types import SimpleNamespace
import pytest

import src.pdf_service.service as pdf_service_module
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

    def test_unwraps_rich_text_fenced_block(self) -> None:
        """包进 fenced code block 的 Markdown 文本应按正文格式渲染。"""
        service = MarkdownToPDFService()

        markdown = (
            "```markdown\n"
            "<strong>必须给出统一结论</strong>\n"
            "### 维度小结：phase_0\n"
            "#### 阶段主题\n"
            "```"
        )
        html = service.markdown_to_html(markdown)

        assert "<pre><code>" not in html
        assert "<strong>必须给出统一结论</strong>" in html
        assert "<h3>维度小结：phase_0</h3>" in html
        assert "<h4>阶段主题</h4>" in html

    def test_keeps_real_code_fenced_block(self) -> None:
        """真正的代码 fenced block 仍应保持代码展示。"""
        service = MarkdownToPDFService()

        markdown = "```python\nprint('hello')\n```"
        html = service.markdown_to_html(markdown)

        assert "<pre><code>" in html
        assert "print('hello')" in html

    def test_compact_token_css_is_present(self) -> None:
        """完整 HTML 中应包含紧凑 token 的样式定义。"""
        service = MarkdownToPDFService()

        full_html = service.generate_full_html(
            '<p><span class="compact-token">p53</span></p>'
        )

        assert ".compact-token" in full_html
        assert 'white-space: nowrap;' in full_html
        assert 'letter-spacing: 0;' in full_html

    def test_long_text_wrapping_css_is_present(self) -> None:
        """完整 HTML 应允许长连续文本断行，避免 PDF 右侧截断。"""
        service = MarkdownToPDFService()

        full_html = service.generate_full_html(
            "<p>https://example.com/" + "a" * 120 + "</p>"
        )

        assert ".a4-content p" in full_html
        assert ".a4-content a" in full_html
        assert ".url-token" in full_html
        assert "overflow-wrap: anywhere;" in full_html
        assert "word-wrap: break-word;" in full_html
        assert "word-break: break-all;" in full_html

    def test_code_wrapping_css_uses_break_all(self) -> None:
        """代码文本也应允许按任意字符断行，避免 PDF 右侧截断。"""
        service = MarkdownToPDFService()

        full_html = service.generate_full_html(
            "<pre><code>" + "A" * 120 + "</code></pre>"
        )

        assert "pre {" in full_html
        assert "code {" in full_html
        assert "word-break: break-all;" in full_html

    def test_json_like_long_text_uses_forced_breaking_css(self) -> None:
        """JSON 这类无空格长串应使用 break-all，避免 WeasyPrint 截断。"""
        service = MarkdownToPDFService()
        json_text = (
            '{"homologyType":"other_paralog","queryPercentageIdentity":53.9788,'
            '"speciesId":"9606","speciesName":"Human","targetGeneId":"ENSG00000105204",'
            '"targetGeneSymbol":"DYRK1B","targetPercentageIdentity":64.7059,'
            '"isHighConfidence":"NULL"}}}}'
        )

        full_html = service.generate_full_html(f"<p>{json_text}</p>")

        assert ".a4-content > p" in full_html
        assert "word-break: break-all;" in full_html

    def test_json_like_long_text_gets_zero_width_breakpoints(self) -> None:
        """JSON 无空格长串应插入零宽断点，给 WeasyPrint 明确换行位置。"""
        service = MarkdownToPDFService()
        markdown = (
            '{"homologyType":"other_paralog","queryPercentageIdentity":17.7437,'
            '"speciesId":"9606","speciesName":"Human","targetGeneId":"ENSG00000140538",'
            '"targetGeneSymbol":"NTRK3","targetPercentageIdentity":19.3087,'
            '"isHighConfidence":"NULL"}}}}'
        )

        html = service.markdown_to_html(markdown)

        assert "\u200b" in html
        assert "targetPercentageIdentity" in html.replace("\u200b", "")

    def test_zero_width_breakpoints_do_not_modify_img_src(self) -> None:
        """长文本断点不应插入 img src，避免破坏图片地址和 data URI。"""
        service = MarkdownToPDFService()
        markdown = (
            '<img src="data:image/png;base64,'
            'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/w8AAusB9Y9f0nQAAAAASUVORK5CYII="'
            ' alt="" />'
        )

        html = service.markdown_to_html(markdown)

        assert "\u200b" not in html
        assert 'src="data:image/png;base64,' in html

    def test_long_bare_url_gets_breakpoints_without_nowrap_spans(self) -> None:
        """裸长链接应可断行，且不被 compact-token 的 nowrap 样式重新锁住。"""
        service = MarkdownToPDFService()
        url = (
            "https://www.cell.com/cell-metabolism/fulltext/S1550-4131(20)30420-4"
            "?elqTrackId=2c6c1dd2dc8f4f4dbefdb306657937bd"
            "&elq=b5f3d74aebf040eb9520a8d56fa21319"
            "&elqaid=29390&elqat=1&elqCampaignId=10609"
        )
        markdown = (
            "[^^5] A cell-autonomous signature of dysregulated protein phosphorylation "
            "underlies muscle insulin resistance in type 2 diabetes\n"
            f"{url}"
        )

        html = service.markdown_to_html(markdown)
        plain_text = re.sub(r'<[^>]+>', '', html)
        restored_text = html_module.unescape(plain_text.replace("\u200b", ""))

        assert url in restored_text
        assert "\u200b" in html
        assert '<span class="url-token">https:' in html
        assert '<span class="compact-token">S1550-4131</span>' not in html
        assert '<span class="compact-token">2c6c1dd2dc8f' not in html

    def test_url_token_css_uses_compact_spacing_without_nowrap(self) -> None:
        """URL 专用样式应紧凑显示数字，同时不能禁止换行。"""
        service = MarkdownToPDFService()

        full_html = service.generate_full_html(
            '<p><span class="url-token">https://example.com/S1550-4131</span></p>'
        )

        assert ".url-token," in full_html
        assert 'font-family: "Noto Sans", "Segoe UI", Arial, sans-serif;' in full_html
        assert "letter-spacing: 0em;" in full_html
        assert "word-spacing: 0em;" in full_html
        assert "font-variant-numeric: proportional-nums;" in full_html
        url_rule = re.search(
            r'\.url-token,\s*\.a4-content a \{(?P<body>.*?)\n\s*\}',
            full_html,
            flags=re.DOTALL,
        )
        assert url_rule is not None
        assert "white-space: nowrap;" not in url_rule.group("body")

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
        assert "thead tr:last-child" in full_html
        assert "break-after: avoid-page" in full_html
        assert "tbody tr:first-child" in full_html
        assert "break-before: avoid-page" in full_html

    def test_table_with_emoji_and_bold_renders_as_table(self) -> None:
        """表格单元格内含 emoji 与加粗时仍应解析为 table（mistune 分列）。"""
        service = MarkdownToPDFService()
        markdown = (
            "| A | B |\n"
            "| --- | --- |\n"
            '| x | ✅ **全覆盖核对：7/7 维度均"已充分讨论"** |\n'
        )
        html = service.markdown_to_html(markdown)
        assert "<table>" in html
        assert "全覆盖核对" in html

    def test_table_cell_bold_with_internal_pipe_renders_as_table(self) -> None:
        """加粗片段内的竖线应被转义，避免列数错位导致整张表解析失败。"""
        service = MarkdownToPDFService()
        markdown = (
            "| A | B |\n"
            "| --- | --- |\n"
            "| x | ✅ **维度 | 状态** |\n"
        )
        html = service.markdown_to_html(markdown)
        assert "<table>" in html
        assert "维度" in html
        assert "状态" in html

    def test_table_immediately_after_list_item_renders_as_table(self) -> None:
        """列表项行与表格行之间无空行时，表格应仍解析为 table（而非吞入 li 内）。"""
        service = MarkdownToPDFService()
        markdown = (
            "- 核心维度覆盖情况：\n"
            "| 维度序号 | 覆盖状态 |\n"
            "| -------- | -------- |\n"
            "| 1        | 已充分讨论 |\n"
        )
        html = service.markdown_to_html(markdown)
        assert "<table>" in html
        assert "维度序号" in html
        assert "已充分讨论" in html
        # 若未插入空行，管道行会落在 <li> 内，不会在 <thead>/<tbody> 中渲染为表头/单元格
        assert "<th>" in html or "<td>" in html

    def test_base64_data_uri_image_is_preserved_in_html(self) -> None:
        """Markdown 中的 base64 data URI 图片应保留为可渲染的 img src。"""
        service = MarkdownToPDFService()
        markdown = (
            "![tiny](data:image/png;base64,"
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8"
            "/w8AAusB9Y9f0nQAAAAASUVORK5CYII=)"
        )

        html = service.markdown_to_html(markdown)
        assert '<img src="data:image/png;base64,' in html
        assert "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/w8" in html

    def test_base64_data_uri_with_newlines_is_normalized(self) -> None:
        """data URI 若含换行，预处理后应去除空白，避免图片在 PDF 中失效。"""
        service = MarkdownToPDFService()
        markdown = (
            "![tiny](data:image/png;base64,"
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8\n"
            "/w8AAusB9Y9f0nQAAAAASUVORK5CYII=)"
        )

        html = service.markdown_to_html(markdown)
        assert '<img src="data:image/png;base64,' in html
        assert "\n" not in html.split("base64,", 1)[1].split('"', 1)[0]

    def test_escaped_data_uri_img_tag_is_restored(self) -> None:
        """被转义的 data URI img 标签应在后处理阶段恢复，避免图片按文本显示。"""
        service = MarkdownToPDFService()
        escaped = (
            "&lt;img src=&quot;data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/w8AAusB9Y9f0nQAAAAASUVORK5CYII=&quot; "
            "alt=&quot;&quot; style=&quot;height:1.4em;&quot; /&gt;"
        )
        restored = service._restore_escaped_data_uri_img_tags(escaped)
        assert restored.startswith("<img src=\"data:image/png;base64,")
        assert "&lt;img" not in restored

    def test_inline_images_preserves_data_uri_without_base_url(self) -> None:
        """data: 图片不应被 inline_images 修改，确保 base64 原样保留。"""
        service = MarkdownToPDFService()
        html_content = (
            '<p><img src="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAAB'
            'CAQAAAC1HAwCAAAAC0lEQVR42mP8/w8AAusB9Y9f0nQAAAAASUVORK5CYII=" alt="x" /></p>'
        )

        result = asyncio.run(service.inline_images(html_content))

        assert 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAAB' in result
        assert result.count('<img') == 1

    def test_inline_images_keeps_relative_path_untouched(self) -> None:
        """不再对站内根路径做任何前缀补全，应原样保留 src。"""
        service = MarkdownToPDFService()
        html_content = '<p><img src="/literature-curation/public/a.jpg" alt="图片" /></p>'

        result = asyncio.run(service.inline_images(html_content))

        assert 'src="/literature-curation/public/a.jpg"' in result

    def test_inline_images_requests_always_uses_insecure_ssl(self, monkeypatch) -> None:
        """远程 HTTPS 图片下载应直接使用 verify=False。"""
        service = MarkdownToPDFService()
        html_content = '<p><img src="https://example.com/a.png" alt="图片" /></p>'

        monkeypatch.setattr(pdf_service_module, "AIOHTTP_AVAILABLE", False)
        monkeypatch.setattr(pdf_service_module, "REQUESTS_AVAILABLE", True)

        class _Resp:
            status_code = 200
            headers = {"Content-Type": "image/png"}
            content = b"PNGDATA"

        calls: list[bool] = []

        def fake_get(url: str, timeout: int, verify: bool):  # type: ignore[override]
            calls.append(verify)
            return _Resp()

        monkeypatch.setattr(pdf_service_module.requests, "get", fake_get)

        result = asyncio.run(service.inline_images(html_content))

        assert calls == [False]
        assert 'src="data:image/png;base64,' in result

    def test_inline_images_falls_back_to_requests_when_aiohttp_fails(self, monkeypatch) -> None:
        """aiohttp 失败时应回退到 requests，避免远程图片直接丢失。"""
        service = MarkdownToPDFService()
        html_content = '<p><img src="https://example.com/a.png" alt="图片" /></p>'

        monkeypatch.setattr(pdf_service_module, "AIOHTTP_AVAILABLE", True)
        monkeypatch.setattr(pdf_service_module, "REQUESTS_AVAILABLE", True)

        class _DummySession:
            def __init__(self, *args, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, exc_type, exc, tb):
                return False

            def get(self, _src: str):
                raise RuntimeError("aiohttp boom")

        fake_aiohttp = SimpleNamespace(
            ClientTimeout=lambda total: SimpleNamespace(total=total),
            TCPConnector=lambda ssl=False: SimpleNamespace(ssl=ssl),
            ClientSession=_DummySession,
        )
        monkeypatch.setattr(pdf_service_module, "aiohttp", fake_aiohttp, raising=False)

        class _Resp:
            status_code = 200
            headers = {"Content-Type": "image/png"}
            content = b"PNGDATA-REQUESTS"

        calls: list[bool] = []

        def fake_get(url: str, timeout: int, verify: bool):  # type: ignore[override]
            calls.append(verify)
            return _Resp()

        monkeypatch.setattr(pdf_service_module.requests, "get", fake_get)

        result = asyncio.run(service.inline_images(html_content))

        assert calls == [False]
        assert "PNGDATA-REQUESTS" not in result  # result stores base64, not raw bytes
        assert 'src="data:image/png;base64,' in result

    def test_inline_tex_formula_is_converted_to_mathml(self) -> None:
        """行内 TeX 公式应在服务端转换为 MathML，避免 PDF 中原样输出。"""
        pytest.importorskip("latex2mathml")
        service = MarkdownToPDFService()
        markdown = r"分子结构：$\mathrm{PBEAGA}_{18}\mathrm{-CPT}_2$"

        html = service.markdown_to_html(markdown)

        assert '<span class="math-inline">' in html
        assert "<math" in html
        assert "PBEAGA" in html
        assert "CPT" in html

    def test_tex_formula_in_code_block_is_not_converted(self) -> None:
        """代码块中的 TeX 字面量应保持原样。"""
        pytest.importorskip("latex2mathml")
        service = MarkdownToPDFService()
        markdown = r"```text\n$\mathrm{PBEAGA}_{18}\mathrm{-CPT}_2$\n```"

        html = service.markdown_to_html(markdown)

        assert "<pre><code>" in html
        assert r"$\mathrm{PBEAGA}_{18}\mathrm{-CPT}_2$" in html
        assert '<span class="math-inline">' not in html

    def test_mathml_spacing_css_is_present(self) -> None:
        """完整 HTML 应包含 MathML 字母数字紧凑排版样式。"""
        service = MarkdownToPDFService()
        full_html = service.generate_full_html(
            '<p><span class="math-inline"><math><mn>18</mn><mi>CPT</mi></math></span></p>'
        )

        assert '.math-inline math' in full_html
        assert 'font-family: "STIX Two Math", "Cambria Math", "Noto Sans", "Times New Roman", serif;' in full_html
        assert 'font-variant-east-asian: proportional-width;' in full_html
        assert 'letter-spacing: 0em;' in full_html
        assert 'word-spacing: 0em;' in full_html

    def test_inline_citation_keeps_with_previous_text(self) -> None:
        """行内引用应通过 WORD JOINER 与前文绑定，避免换到下一行行首。"""
        service = MarkdownToPDFService()
        html = service.markdown_to_html("Alpha123[12] tail")

        assert "Alpha123\u2060<sup class=\"footnote-sup\">[12]</sup>" in html

    def test_footnote_css_uses_compact_spacing_and_no_wrap(self) -> None:
        """脚注样式应紧凑且不在脚注内部断行。"""
        service = MarkdownToPDFService()
        full_html = service.generate_full_html("<p>x<sup class=\"footnote-sup\">[1]</sup></p>")

        assert ".footnote-sup {" in full_html
        assert "display: inline;" in full_html
        assert "white-space: nowrap;" in full_html
        assert "margin: 0 0 0 0.02em;" in full_html
        assert "padding: 0;" in full_html

    def test_page_top_watermark_is_present(self) -> None:
        """完整 HTML 应包含每页顶部水印。"""
        service = MarkdownToPDFService()
        full_html = service.generate_full_html("<p>正文</p>")

        assert '.page-watermark {' in full_html
        assert "position: fixed;" in full_html
        assert "top: -0.3in;" in full_html
        assert "left: 0.1in;" in full_html
        assert "font-size: 13px;" in full_html
        assert "color: rgba(70, 70, 70, 0.48);" in full_html
        assert 'font-variant-east-asian: proportional-width;' in full_html
        assert "letter-spacing: 0;" in full_html
        assert "word-spacing: 0;" in full_html
        assert re.search(
            r'<div class="page-watermark">\d{4}-\d{2}-\d{2}-谷硅动力硅基实验室-研究报告</div>',
            full_html,
        )

    def test_page_bottom_right_disclaimer_watermark_is_present(self) -> None:
        """完整 HTML 应包含右下角免责声明水印。"""
        service = MarkdownToPDFService()
        full_html = service.generate_full_html("<p>正文</p>")

        assert '.page-watermark-disclaimer {' in full_html
        assert "position: fixed;" in full_html
        assert "right: 0.1in;" in full_html
        assert "bottom: -0.2in;" in full_html
        assert "text-align: right;" in full_html
        assert "font-size: 12px;" in full_html
        assert "white-space: nowrap;" in full_html
        assert "本报告由AI自动生成，有可能产生错误，请仔细甄别" in full_html
        assert '<div class="page-watermark-disclaimer">本报告由AI自动生成，有可能产生错误，请仔细甄别</div>' in full_html

    def test_page_top_watermark_includes_agent_info(self) -> None:
        """传入 agent_info 时，水印应包含对应研究主体信息。"""
        service = MarkdownToPDFService()
        full_html = service.generate_full_html("<p>正文</p>", agent_info="AlphaAgent")

        assert re.search(
            r'<div class="page-watermark">\d{4}-\d{2}-\d{2}-谷硅动力硅基实验室-AlphaAgent研究报告</div>',
            full_html,
        )

    def test_generate_full_html_includes_optional_agent_info_meta(self) -> None:
        """传入 agent_info 时，应作为安全转义后的 meta 信息写入 HTML。"""
        service = MarkdownToPDFService()

        full_html = service.generate_full_html(
            "<p>正文</p>",
            title="Document",
            agent_info='agent "alpha" <beta>',
        )

        assert '<meta name="agent-info" content="agent &quot;alpha&quot; &lt;beta&gt;">' in full_html

    def test_long_token_uses_breakable_compact_style_and_keeps_breakpoints(self) -> None:
        """超长数字混合 token 应使用可断行的紧凑样式，避免截断与字符间距变大。"""
        service = MarkdownToPDFService()
        token_value = "A1" + ("B" * 220)
        markdown = f"apikey_token: {token_value}"

        html = service.markdown_to_html(markdown)
        restored_text = html_module.unescape(re.sub(r"<[^>]+>", "", html).replace("\u200b", ""))
        normalized_html = html.replace("\u200b", "")

        assert token_value in restored_text
        assert f'<span class="compact-token">{token_value}</span>' not in normalized_html
        assert f'<span class="compact-token-breakable">{token_value}</span>' in normalized_html
        assert "\u200b" in html

    def test_compact_token_breakable_css_is_present_without_nowrap(self) -> None:
        """可断行紧凑 token 样式应存在，且不应包含 nowrap。"""
        service = MarkdownToPDFService()

        full_html = service.generate_full_html(
            '<p><span class="compact-token-breakable">A1BBBBBBBBBBBBBBBBBBBBBBBBBBBB</span></p>'
        )

        rule = re.search(
            r'\.compact-token-breakable\s*\{\s*white-space:\s*normal;(?P<body>.*?)\n\s*\}',
            full_html,
            flags=re.DOTALL,
        )
        assert rule is not None
        body = rule.group("body")
        assert "overflow-wrap: anywhere;" in body
        assert "word-break: break-all;" in body
        assert "white-space: nowrap;" not in body

    def test_backticked_footnote_refs_render_as_superscript(self) -> None:
        """反引号包裹的纯脚注引用串应还原为可渲染上标，而非字面量 HTML。"""
        service = MarkdownToPDFService()
        markdown = (
            '**3. "Biomarkers"（生物标志物）：** 核心问题。'
            '并深刻认识到它的“不完美”`[^^18][^^24][^^27][^^43]`。'
        )

        html = service.markdown_to_html(markdown)

        assert re.search(r'<sup class="footnote-sup">.*?18.*?</sup>', html)
        assert re.search(r'<sup class="footnote-sup">.*?24.*?</sup>', html)
        assert '&lt;sup class=&quot;footnote-sup&quot;&gt;' not in html
        assert "<code>" not in html

    def test_legacy_footnotesup_class_is_normalized(self) -> None:
        """历史脚注类名 footnotesup 应统一为 footnote-sup。"""
        service = MarkdownToPDFService()
        markdown = '文本 <sup class="footnotesup">[18]</sup>'

        html = service.markdown_to_html(markdown)

        assert re.search(r'<sup class="footnote-sup">.*?18.*?</sup>', html)
        assert "footnotesup" not in html
        assert '<sup class="footnote-sup"><sup class="footnote-sup">' not in html
