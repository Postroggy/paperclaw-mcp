"""
Markdown to PDF Service
处理 Markdown 转 PDF 的服务，支持非标准 Markdown 语法处理
"""
import base64
import html
import mimetypes
import re
import tempfile
from datetime import date
from typing import Optional
from pathlib import Path

import mistune
from weasyprint import HTML

# latex2mathml 是可选的，用于服务端将 TeX 公式转换为 MathML（WeasyPrint 可直接渲染）
try:
    from latex2mathml.converter import convert as latex2mathml_convert
    LATEX2MATHML_AVAILABLE = True
except ImportError:
    LATEX2MATHML_AVAILABLE = False

# aiohttp 是可选的，用于下载远程图片
try:
    import aiohttp
    AIOHTTP_AVAILABLE = True
except ImportError:
    AIOHTTP_AVAILABLE = False

# requests 是可选的，作为 aiohttp 不可用时的远程图片下载兜底
try:
    import requests  # type: ignore
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False

# emoji 是可选的，用于将 :smile: 这种短代码转换为真实表情符号
try:
    import emoji  # type: ignore
    EMOJI_AVAILABLE = True
except ImportError:
    EMOJI_AVAILABLE = False


class MarkdownToPDFService:
    """Markdown 转 PDF 服务"""

    _RICH_TEXT_BLOCK_LANGS = {"markdown", "md", "html", "text", "plaintext", "plain"}
    _COMPACT_TOKEN_RE = re.compile(
        r'(?<![A-Za-z0-9_&])([A-Za-z]*\d[A-Za-z0-9]*(?:[._:/+,\-~][A-Za-z0-9]+)*%?)(?![A-Za-z0-9_;])'
    )
    _URL_TEXT_RE = re.compile(r'https?://[^\s<]+')
    _COMPACT_TOKEN_SKIP_TAGS = {
        "a", "code", "pre", "script", "style",
        # MathML 标签内不得再做 token 包裹，否则会破坏公式结构
        "math", "mrow", "mi", "mn", "mo", "mtext", "msub", "msup", "msubsup",
        "mfrac", "munderover", "munder", "mover", "msqrt", "mroot",
        "mtable", "mtr", "mtd", "semantics", "annotation", "annotation-xml",
    }
    _MATH_SKIP_TAGS = {"code", "pre", "script", "style"}
    _DISPLAY_MATH_RE = re.compile(r'(?<!\\)\$\$(.+?)(?<!\\)\$\$', re.DOTALL)
    _INLINE_MATH_RE = re.compile(r'(?<!\\)\$(?!\$)(.+?)(?<!\\)\$(?!\$)', re.DOTALL)
    _WORD_JOINER = "\u2060"
    _ZERO_WIDTH_BREAK = "\u200b"
    _COMPACT_TOKEN_NOWRAP_MAX_LEN = 24

    def __init__(self):
        # 初始化 mistune，配置扩展
        self.markdown = mistune.create_markdown(
            renderer=None,  # 我们将自定义 HTML 生成
            plugins=['url', 'strikethrough', 'footnotes', 'table']
        )

    def preprocess_markdown(self, content: str) -> str:
        """
        预处理 Markdown 内容，处理非标准语法
        参考 Go 代码中的处理逻辑
        """
        # 0a. 将字面量 \n（反斜杠 + n）替换为真实换行符。
        #     客户端通过表单/JSON 传入的字符串常常未将 \n 转义序列还原为换行，
        #     导致 mistune 无法识别段落边界，直接把 \n 当普通文本输出。
        #     代码块内的 \n 同样应当还原，因为代码高亮会重新处理其展示。
        content = content.replace('\\n', '\n')

        # 0a2. 将嵌套在列表项中的缩进表格提升到顶层，
        #      mistune 的 table 插件不识别带缩进的表格行。
        content = self._normalize_indented_tables(content)

        # 0a3. 列表项与 GFM 表格之间若缺少空行，下一行 |...| 会被当作列表项内段落延续，
        #      整张表无法被识别为 table 块（退化为 li 内文本）。在表格行前插入空行以闭合列表项。
        content = self._detach_block_tables_from_list_items(content)

        # 0b. 规范化行内文献引用括号，并输出为上标格式。
        #     - 单引用（行内）：[12]       → <sup>[12]</sup>
        #     - 多引用（行内）：[1,2,3]    → <sup>[1][2][3]</sup>
        #     - 行首引用（参考文献列表）：[1] Smith... 保持原样，不加上标
        content = self._normalize_citation_brackets(content)

        # 0c. 将 :smile: 这种短代码转换成真正的 emoji 表情
        # 这样可以确保在 HTML 和 PDF 中正常渲染
        content = self._convert_shortcodes_to_emoji(content)

        # 0d. 保护表情符号前面的空格（避免被误解析为列表项或代码块）
        # 将空格转换为 HTML 实体，确保在 PDF 中正确显示
        content = self._protect_emoji_leading_spaces(content)

        # 0e. 某些上游会把富文本 Markdown 包进 fenced code block；
        # 这类内容导出 PDF 时应按正文渲染，而不是以代码原文输出。
        content = self._unwrap_rich_text_code_blocks(content)

        # 0f. 规范化 data URI 图片，移除 base64 负载中的空白符（含换行/空格）。
        #     否则在 markdown->html 或 weasyprint 阶段可能导致 src 失效，图片无法显示。
        content = self._normalize_data_uri_images(content)

        # 1. 处理脚注上标 [^^数字] -> [数字] 或 <sup>[数字]</sup>
        content = self._replace_footnote_superscript(content)
        content = self._normalize_and_unwrap_footnote_sup_tags(content)

        # 1b. GFM 表格按 | 分列；单元格内 **...** 若含未转义的 |，分列会错位导致整张表解析失败。
        #     mistune 的 CELL_SPLIT 会忽略 \|，故在表格行内将加粗片段中的 | 转义为 \|。
        content = self._escape_pipe_in_bold_within_table_lines(content)

        # 2. 处理加粗文本 **text** (可能包含换行)
        content = self._replace_bold_simple(content)
        content = self._replace_bold_complex(content)

        return content

    def _normalize_citation_brackets(self, content: str) -> str:
        """
        规范化行内文献引用括号格式，输出为上标 HTML。

        处理如下来源导致的格式问题：
          - LLM 生成时在数字两侧填充空格：[ 12 ]
          - 字面量 \\n 转换为真实换行后产生的多行括号：[\\n12\\n]
          - 多引用格式：[1, 2, 3] / [  1,2,3  ]

        输出规则：
          - 行内单引用：[12]     → <sup class="footnote-sup">[12]</sup>
          - 行内多引用：[1,2,3]  → <sup class="footnote-sup">[1][2][3]</sup>
          - 行首引用（参考文献列表项 "[1] Smith..."）：跳过，保持原样。
            判断依据：使用 (?<=[^\\n]) 保证只处理前面有非换行字符的引用。
        """
        def _to_sup(m: re.Match) -> str:
            inner = m.group(1)
            parts = [p.strip() for p in re.split(r'[,，]', inner)]
            parts = [p for p in parts if p]
            nums_str = ''.join(f'[{p}]' for p in parts)
            # 通过 U+2060 (WORD JOINER) 将上标与前一字符绑定，避免换行时上标掉到下一行行首。
            return f'{self._WORD_JOINER}<sup class="footnote-sup">{nums_str}</sup>'

        # (?<=[^\n]) 确保 [ 前面至少有一个非换行字符，
        # 从而跳过行首的参考文献列表项（如 "[1] Smith..."）。
        return re.sub(
            r'(?<=[^\n])\[\s*(\d+(?:\s*[,，]\s*\d+)*)\s*\]',
            _to_sup,
            content,
        )

    def _convert_shortcodes_to_emoji(self, content: str) -> str:
        """
        将 :smile: 这种 emoji 短代码转换为真实 emoji 字符。
        如果未安装 emoji 库，则保持原样，避免引入强依赖。
        """
        if not EMOJI_AVAILABLE:
            return content

        try:
            # 使用 alias 模式，兼容常见的 GitHub 风格短代码
            return emoji.emojize(content, language="alias")
        except Exception:
            # 转换失败时，直接返回原内容，避免中断 PDF 生成
            return content

    def _protect_emoji_leading_spaces(self, content: str) -> str:
        """保护表情符号前面的空格"""
        # 使用临时标记，在 HTML 生成后恢复
        # 将表情前的空格保存为临时标记
        pattern = r'^(?P<spaces>[ \t]{2,3})(?P<emoji>[\U0001F600-\U0001F64F\U0001F300-\U0001F5FF\U0001F680-\U0001F6FF\U00002600-\U000026FF\U00002700-\U000027BF])'

        lines = content.split('\n')
        processed_lines = []
        for line in lines:
            match = re.match(pattern, line)
            if match:
                spaces = match.group('spaces')
                emoji = match.group('emoji')
                rest = line[match.end():]
                # 使用临时标记：[[SPACE:n]] 表示 n 个空格
                processed_lines.append(f'[[SPACE:{len(spaces)}]]{emoji}{rest}')
            else:
                processed_lines.append(line)
        return '\n'.join(processed_lines)

    def _replace_footnote_superscript(self, content: str) -> str:
        """处理脚注上标 [^^数字] 格式"""
        # 匹配所有行首的 [^^数字] 格式的脚注
        # 确保前面有换行和 <br> 标签
        re1 = re.compile(r'(?m)(^|\n)([ \t]*)\[\^\^(\d+)\]')

        # 替换为 <br> + [n]，确保换行
        result1 = re1.sub(
            lambda m: m.group(1) + m.group(2) + f'<br>[{m.group(3)}]',
            content
        )

        # 处理剩余的 [^^数字]（替换为上标）
        re2 = re.compile(r'(?m)(?<!^)\[\s*(\^\^\d+(?:\s*,\s*\^\^\d+)*)\s*\]')

        result2 = re2.sub(
            lambda m: self._format_footnote_sup(m.group(0)),
            result1
        )

        return result2

    def _format_footnote_sup(self, match: str) -> str:
        """格式化脚注上标"""
        # 匹配所有 ^^数字
        nums = re.findall(r'\^\^(\d+)', match)

        if not nums:
            return match

        # 每个数字单独生成 [num]，合并在 sup 中
        nums_str = ''.join([f"[{n}]" for n in nums])
        # 通过 U+2060 (WORD JOINER) 将上标与前一字符绑定，避免换行时上标掉到下一行行首。
        return f'{self._WORD_JOINER}<sup class="footnote-sup">{nums_str}</sup>'

    @staticmethod
    def _normalize_and_unwrap_footnote_sup_tags(content: str) -> str:
        """
        规范脚注 sup 标签并解包仅由脚注组成的反引号代码段。

        目标：
        - 兼容历史类名 footnotesup -> footnote-sup
        - 当反引号中只包含脚注 sup 串时，移除反引号，避免在 PDF 中显示为字面量 HTML
        """
        normalized = re.sub(
            r'(<sup\s+class=["\'])footnotesup(["\'])',
            r'\1footnote-sup\2',
            content,
            flags=re.IGNORECASE,
        )

        wrapped_sup_seq = re.compile(
            r'`((?:\u2060?\s*<sup\s+class=["\'](?:footnote-sup|footnotesup)["\']>\[\d+\]</sup>\s*)+)`',
            flags=re.IGNORECASE,
        )

        def _unwrap(match: re.Match[str]) -> str:
            inner = match.group(1)
            return re.sub(
                r'(<sup\s+class=["\'])footnotesup(["\'])',
                r'\1footnote-sup\2',
                inner,
                flags=re.IGNORECASE,
            )

        unwrapped = wrapped_sup_seq.sub(_unwrap, normalized)

        # 历史内容可能已是 <sup class="footnote-sup">[n]</sup>，若再次经过引用替换会形成双层嵌套。
        nested_sup = re.compile(
            r'<sup\s+class=["\']footnote-sup["\']>\s*\u2060?\s*(<sup\s+class=["\']footnote-sup["\']>.*?</sup>)\s*</sup>',
            flags=re.IGNORECASE | re.DOTALL,
        )
        for _ in range(4):
            flattened = nested_sup.sub(r'\1', unwrapped)
            if flattened == unwrapped:
                break
            unwrapped = flattened

        return unwrapped

    def _escape_pipe_in_bold_within_table_lines(self, content: str) -> str:
        """
        在疑似 GFM 表格行上，将 **...** 片段内的 ASCII | 转义为 \\|。

        表格单元格内的加粗若包含竖线（如「**a | b**」），mistune 会按列数拆分错位，
        表现为整张表无法识别（退化为普通段落）。含 emoji 的长句加粗常与竖线同现，易被误判为列分隔。
        """
        lines = content.split('\n')
        out: list[str] = []
        for line in lines:
            stripped = line.lstrip()
            if (
                stripped.startswith('|')
                and stripped.count('|') >= 3
                and '**' in line
                and '|' in line
            ):
                line = re.sub(
                    r'\*\*(.+?)\*\*',
                    lambda m: '**' + re.sub(r'(?<!\\)\|', r'\\|', m.group(1)) + '**',
                    line,
                )
            out.append(line)
        return '\n'.join(out)

    def _replace_bold_simple(self, text: str) -> str:
        """处理简单的加粗 **text**（不包含换行）"""
        re_bold = re.compile(r'\*\*([^*\n]+?)\*\*')

        for _ in range(10):  # 限制循环次数
            new_text = re_bold.sub(
                lambda m: f"<strong>{m.group(1)}</strong>",
                text
            )
            if new_text == text:
                break
            text = new_text

        return text

    def _unwrap_rich_text_code_blocks(self, content: str) -> str:
        """将误包进 fenced code block 的富文本内容还原为 Markdown。"""
        pattern = re.compile(
            r'(^|\n)(?P<fence>`{3,}|~{3,})(?P<info>[^\n`]*)\n(?P<body>.*?)(?:\n(?P=fence))(?=\n|$)',
            re.DOTALL,
        )

        def replace_block(match: re.Match) -> str:
            prefix = match.group(1)
            info = (match.group("info") or "").strip().lower()
            body = match.group("body")

            if not self._should_unwrap_rich_text_block(info, body):
                return match.group(0)

            restored_body = body.strip("\n")
            if not restored_body:
                return match.group(0)

            return f"{prefix}{restored_body}\n"

        return pattern.sub(replace_block, content)

    def _should_unwrap_rich_text_block(self, info: str, body: str) -> bool:
        """判断 fenced code block 是否其实是应按正文渲染的富文本。"""
        normalized = body.strip()
        if not normalized:
            return False

        looks_like_code = any(
            re.search(pattern, normalized, re.MULTILINE)
            for pattern in (
                r'^\s*(def|class|async\s+def|function|const|let|var|if|for|while|try|except|return|import)\b',
                r'[{};=]{2,}',
                r'^\s*</?[A-Za-z][^>]*>\s*$',
                r'^\s*#include\b',
                r'^\s*SELECT\b.+\bFROM\b',
            )
        )
        if looks_like_code:
            return False

        rich_text_markers = any(
            re.search(pattern, normalized, re.MULTILINE)
            for pattern in (
                r'</?(strong|b|em|i|u|h[1-6]|p|ul|ol|li|blockquote|table|tr|td|th)[^>]*>',
                r'^\s{0,3}#{1,6}\s+\S',
                r'^\s*[-*+]\s+\S',
                r'^\s*\d+\.\s+\S',
                r'\*\*[^*\n]+\*\*',
            )
        )

        if info in self._RICH_TEXT_BLOCK_LANGS and rich_text_markers:
            return True

        if info:
            return False

        line_count = len([line for line in normalized.splitlines() if line.strip()])
        if line_count > 12:
            return False

        return rich_text_markers

    def _replace_bold_complex(self, text: str) -> str:
        """处理复杂的加粗（可能包含换行）"""
        # 使用 DOTALL 选项让 . 匹配换行
        re_bold = re.compile(r'\*\*(.*?)\*\*', re.DOTALL)

        def _inner_crosses_markdown_table_line(inner: str) -> bool:
            """若跨行加粗片段内出现表格行/分隔行，整段替换会破坏 mistune 的表格块解析。"""
            for raw in inner.split('\n'):
                s = raw.strip()
                if not s:
                    continue
                if self._is_table_row(s) or self._is_table_separator(s):
                    return True
            return False

        for _i in range(10):
            def repl(m: re.Match[str]) -> str:
                inner = m.group(1)
                if '\n' in inner and _inner_crosses_markdown_table_line(inner):
                    return m.group(0)
                if len(m.group(0)) > 4:
                    return f"<strong>{inner}</strong>"
                return m.group(0)

            new_text = re_bold.sub(repl, text)
            if new_text == text:
                break
            text = new_text

        return text

    @staticmethod
    def _normalize_data_uri_images(text: str) -> str:
        """
        规范化 data URI 图片，清理 base64 负载中的空白符。

        常见问题：上游将 data URI 按固定列宽换行，或 JSON 字面量 \\n 还原后混入真实换行，
        最终导致 <img src="data:..."> 在渲染器中解析失败。
        """
        pattern = re.compile(
            r'(data:image/[a-zA-Z0-9.+-]+;base64,)([A-Za-z0-9+/=\s]+)',
            re.IGNORECASE,
        )
        return pattern.sub(
            lambda m: f"{m.group(1)}{re.sub(r'\\s+', '', m.group(2))}",
            text,
        )

    def _detach_block_tables_from_list_items(self, content: str) -> str:
        """
        在「列表项行」与紧跟的「表格首行」之间插入空行（若原本没有）。

        CommonMark/mistune 中，`- item` 下一行若以 `|` 开头且中间无空行，管道行会作为列表项
        内段落延续，表格无法作为块级元素解析。插入空行后，表格在列表外独立成块。
        """
        lines = content.split('\n')
        result: list[str] = []
        for i, line in enumerate(lines):
            if i > 0 and result:
                prev = lines[i - 1]
                cur_stripped = line.lstrip()
                if (
                    self._line_is_markdown_list_item(prev)
                    and prev.strip() != ''
                    and self._is_table_row(cur_stripped)
                    and cur_stripped.startswith('|')
                ):
                    if result[-1].strip() != '':
                        result.append('')
            result.append(line)
        return '\n'.join(result)

    @staticmethod
    def _line_is_markdown_list_item(line: str) -> bool:
        """是否为无序/有序列表项行（含任务列表）。"""
        if not line.strip():
            return False
        return bool(
            re.match(
                r'^\s*([-*+]|\d+\.)\s+',
                line,
            )
        )

    def _normalize_indented_tables(self, content: str) -> str:
        """
        将缩进的表格块提升到顶层以便 mistune 正确解析。

        常见场景：表格嵌套在列表项内部（如 ``- 标题：\\n  | H1 | H2 |``），
        每行带有 2-4 个空格的前缀，导致 mistune table 插件无法识别。
        本方法检测连续缩进表格行并去除前导空白，同时确保前后有空行分隔。
        """
        lines = content.split('\n')
        result: list[str] = []
        i = 0

        while i < len(lines):
            line = lines[i]
            stripped = line.lstrip()
            indent = len(line) - len(stripped)

            if indent > 0 and self._is_table_row(stripped):
                table_block: list[str] = []
                j = i
                while j < len(lines):
                    cur = lines[j]
                    cur_stripped = cur.lstrip()
                    cur_indent = len(cur) - len(cur_stripped)
                    if cur_indent > 0 and self._is_table_row(cur_stripped):
                        table_block.append(cur_stripped)
                        j += 1
                    else:
                        break

                if len(table_block) >= 3 and self._is_table_separator(table_block[1]):
                    if result and result[-1].strip():
                        result.append('')
                    result.extend(table_block)
                    if j < len(lines) and lines[j].strip():
                        result.append('')
                    i = j
                else:
                    result.append(line)
                    i += 1
            else:
                result.append(line)
                i += 1

        return '\n'.join(result)

    @staticmethod
    def _is_table_row(line: str) -> bool:
        """判断是否为 Markdown 表格行（以 | 开头且至少包含 3 个 |）。"""
        s = line.strip()
        return s.startswith('|') and s.count('|') >= 3

    @staticmethod
    def _is_table_separator(line: str) -> bool:
        """判断是否为表格分隔行（如 ``| --- | :---: | ---: |``）。"""
        s = line.strip()
        if not s.startswith('|'):
            return False
        inner = s.strip('|')
        cells = inner.split('|')
        if not cells:
            return False
        return all(re.match(r'^\s*:?-+:?\s*$', c) for c in cells if c.strip())

    def markdown_to_html(self, markdown_content: str) -> str:
        """
        将 Markdown 内容转换为 HTML
        """
        # 预处理 Markdown
        processed_content = self.preprocess_markdown(markdown_content)

        # 使用 mistune 转换
        html_content = mistune.html(processed_content)

        # 兜底恢复：某些输入场景下，行内 HTML 会被转义为 &lt;img ...&gt; 文本。
        # 仅对 data URI 图片标签执行还原，确保 base64 图片可渲染。
        html_content = self._restore_escaped_data_uri_img_tags(html_content)

        # 恢复表情前的空格（从临时标记转换为 HTML 实体）
        html_content = self._restore_emoji_spaces(html_content)

        # 后处理：确保脚注和代码块正确显示
        html_content = self._post_process_html(html_content)

        # 服务端将 TeX 公式转换为 MathML，避免依赖前端 MathJax（WeasyPrint 不执行 JS）
        html_content = self._render_tex_math_to_mathml(html_content)

        # 为含数字的紧凑 token（如 p53、SOD1、2024）单独包裹样式，
        # 避免在 CJK 段落字体和自动断行下出现异常拉伸。
        html_content = self._wrap_compact_tokens(html_content)

        # 为 JSON/URL 等无空格长串插入不可见断点，避免 WeasyPrint 即使设置 break-all 仍截断。
        html_content = self._insert_long_text_breakpoints(html_content)

        return html_content

    def _post_process_html(self, html_content: str) -> str:
        """后处理 HTML，确保换行和格式正确"""

        # 确保脚注上标前面有换行
        # 匹配段落结束后的脚注上标
        html_content = re.sub(
            r'(</p>\s*)(<sup class="footnote-sup">)',
            r'\1<br>\2',
            html_content
        )

        # 匹配 div 结束后的脚注上标
        html_content = re.sub(
            r'(</div>\s*)(<sup class="footnote-sup">)',
            r'\1<br>\2',
            html_content
        )

        # 处理代码中的换行：将连续的空行转换为 br
        # 匹配两个或多个连续的换行符
        html_content = re.sub(
            r'\n\s*\n\s*(?!<)',
            '<br><br>',
            html_content
        )

        # 兼容 mistune 对原始 HTML 的转义输出，避免 <strong> 这类标签留在代码块中按原文展示。
        html_content = re.sub(
            r'<pre><code>(.*?)</code></pre>',
            self._render_rich_text_code_block_html,
            html_content,
            flags=re.DOTALL,
        )

        return html_content

    @staticmethod
    def _restore_escaped_data_uri_img_tags(html_content: str) -> str:
        """将被转义的 data URI <img> 标签恢复为真实标签。"""
        escaped_img_re = re.compile(r'&lt;img\b.*?&gt;', re.IGNORECASE)

        def _restore(match: re.Match[str]) -> str:
            candidate = html.unescape(match.group(0))
            if re.match(r'^<img\b[^>]*\bsrc=["\']data:image/[^"\']+["\'][^>]*>$', candidate, re.IGNORECASE):
                return candidate
            return match.group(0)

        return escaped_img_re.sub(_restore, html_content)

    def _render_rich_text_code_block_html(self, match: re.Match) -> str:
        """将残留的富文本代码块 HTML 还原成正文 HTML。"""
        code_html = match.group(1)
        code_text = html.unescape(code_html).strip()

        if not self._should_unwrap_rich_text_block("", code_text):
            return match.group(0)

        return mistune.html(code_text)

    def _wrap_compact_tokens(self, html_content: str) -> str:
        """为含数字的行内 token 包裹紧凑样式，避免 PDF 中字距异常变宽"""
        parts = re.split(r'(<[^>]+>)', html_content)
        result = []
        open_tags: list[str] = []

        for part in parts:
            if not part:
                continue

            if part.startswith('<') and part.endswith('>'):
                tag_match = re.match(r'<\s*(/)?\s*([a-zA-Z0-9]+)', part)
                if tag_match:
                    is_closing = bool(tag_match.group(1))
                    tag_name = tag_match.group(2).lower()
                    is_self_closing = part.rstrip().endswith('/>')

                    if is_closing:
                        for idx in range(len(open_tags) - 1, -1, -1):
                            if open_tags[idx] == tag_name:
                                open_tags.pop(idx)
                                break
                    elif not is_self_closing:
                        open_tags.append(tag_name)

                result.append(part)
                continue

            if any(tag in self._COMPACT_TOKEN_SKIP_TAGS for tag in open_tags):
                result.append(part)
                continue

            result.append(self._wrap_compact_tokens_in_text(part))

        return ''.join(result)

    def _wrap_compact_tokens_in_text(self, text: str) -> str:
        """包裹普通文本中的紧凑 token，并为 URL 使用可断行的紧凑拉丁样式。"""
        def wrap_token(match: re.Match[str]) -> str:
            token = match.group(1)
            # 超长 token 不能使用 nowrap，否则会造成右侧截断；
            # 使用可断行的紧凑样式，兼顾可读性与分页稳定性。
            if len(token) > self._COMPACT_TOKEN_NOWRAP_MAX_LEN:
                return f'<span class="compact-token-breakable">{token}</span>'
            return f'<span class="compact-token">{token}</span>'

        pieces = self._URL_TEXT_RE.split(text)
        urls = self._URL_TEXT_RE.findall(text)
        result: list[str] = []

        for index, piece in enumerate(pieces):
            if piece:
                result.append(
                    self._COMPACT_TOKEN_RE.sub(wrap_token, piece)
                )
            if index < len(urls):
                result.append(f'<span class="url-token">{urls[index]}</span>')

        return ''.join(result)

    def _insert_long_text_breakpoints(self, html_content: str) -> str:
        """为 HTML 文本节点中的长连续文本插入零宽断点，避免 PDF 右侧截断。"""
        parts = re.split(r'(<[^>]+>)', html_content)
        result: list[str] = []
        open_tags: list[str] = []
        skip_tags = {"code", "pre", "script", "style", "math"}

        for part in parts:
            if not part:
                continue

            if part.startswith('<') and part.endswith('>'):
                tag_match = re.match(r'<\s*(/)?\s*([a-zA-Z0-9\-]+)', part)
                if tag_match:
                    is_closing = bool(tag_match.group(1))
                    tag_name = tag_match.group(2).lower()
                    is_self_closing = part.rstrip().endswith('/>')

                    if is_closing:
                        for idx in range(len(open_tags) - 1, -1, -1):
                            if open_tags[idx] == tag_name:
                                open_tags.pop(idx)
                                break
                    elif not is_self_closing:
                        open_tags.append(tag_name)

                result.append(part)
                continue

            if any(tag in skip_tags for tag in open_tags):
                result.append(part)
                continue

            result.append(self._insert_breakpoints_in_text(part))

        return ''.join(result)

    def _insert_breakpoints_in_text(self, text: str) -> str:
        """只处理文本节点中的长非空白片段，避免破坏 HTML 标签。"""
        return re.sub(
            r'\S{24,}',
            lambda m: self._break_long_text_run(m.group(0)),
            text,
        )

    def _break_long_text_run(self, text: str) -> str:
        """
        在长文本片段中插入零宽断点。

        HTML 文本节点中双引号常被转义为 &quot;，因此这里先按实体切分，避免把断点插进实体内部。
        """
        if self._ZERO_WIDTH_BREAK in text:
            return text

        tokens = re.findall(r'&[A-Za-z0-9#]+;|.', text, flags=re.DOTALL)
        if len(tokens) < 24:
            return text

        result: list[str] = []
        chars_since_break = 0
        preferred_break_after = {",", ":", ";", "/", "\\", "_", "-", ".", "}", "{", "]", "[", ")"}

        for token in tokens:
            result.append(token)
            chars_since_break += 1

            if token in preferred_break_after or chars_since_break >= 12:
                result.append(self._ZERO_WIDTH_BREAK)
                chars_since_break = 0

        return ''.join(result).rstrip(self._ZERO_WIDTH_BREAK)

    def _render_tex_math_to_mathml(self, html_content: str) -> str:
        """将 HTML 文本节点中的 TeX 公式（$...$/$$...$$）转换为 MathML。"""
        parts = re.split(r'(<[^>]+>)', html_content)
        result: list[str] = []
        open_tags: list[str] = []

        for part in parts:
            if not part:
                continue

            if part.startswith('<') and part.endswith('>'):
                tag_match = re.match(r'<\s*(/)?\s*([a-zA-Z0-9\-]+)', part)
                if tag_match:
                    is_closing = bool(tag_match.group(1))
                    tag_name = tag_match.group(2).lower()
                    is_self_closing = part.rstrip().endswith('/>')

                    if is_closing:
                        for idx in range(len(open_tags) - 1, -1, -1):
                            if open_tags[idx] == tag_name:
                                open_tags.pop(idx)
                                break
                    elif not is_self_closing:
                        open_tags.append(tag_name)

                result.append(part)
                continue

            if any(tag in self._MATH_SKIP_TAGS for tag in open_tags):
                result.append(part)
                continue

            replaced = self._DISPLAY_MATH_RE.sub(
                lambda m: self._convert_tex_match_to_mathml(m.group(1), display=True) or m.group(0),
                part,
            )
            replaced = self._INLINE_MATH_RE.sub(
                lambda m: self._convert_tex_match_to_mathml(m.group(1), display=False) or m.group(0),
                replaced,
            )
            result.append(replaced)

        return ''.join(result)

    @staticmethod
    def _convert_tex_match_to_mathml(tex: str, display: bool) -> str | None:
        """将 TeX 片段转换为带容器的 MathML；失败时返回 None。"""
        expression = tex.strip()
        if not expression:
            return None

        if not LATEX2MATHML_AVAILABLE:
            return None

        try:
            mathml = latex2mathml_convert(expression)
        except Exception:
            return None

        if display:
            return f'<div class="math-display">{mathml}</div>'
        return f'<span class="math-inline">{mathml}</span>'

    def _restore_emoji_spaces(self, html_content: str) -> str:
        """恢复表情符号前面的空格（将临时标记转换为 HTML 实体）"""
        # 匹配临时标记 [[SPACE:n]] 并替换为 br + &nbsp;
        pattern = r'\[\[SPACE:(\d+)\]\]'

        def replace_func(m):
            count = int(m.group(1))
            # 添加 br 标签确保换行，然后是 n 个 &nbsp;
            return '<br>' + '&nbsp;' * count

        return re.sub(pattern, replace_func, html_content)

    def generate_full_html(
        self,
        content: str,
        title: str = "Document",
        agent_info: Optional[str] = None,
    ) -> str:
        """
        生成完整的 HTML 页面，包含样式和 MathJax
        参考 Go 代码中的 GenerateFullHTMLWithMathJax
        """
        watermark_agent_suffix = f"{agent_info}研究报告" if agent_info else "研究报告"
        watermark_text = f"{date.today():%Y-%m-%d}-谷硅动力硅基实验室-{watermark_agent_suffix}"
        disclaimer_text = "本报告由AI自动生成，有可能产生错误，请仔细甄别"
        safe_agent_info = html.escape(agent_info, quote=True) if agent_info else ""
        agent_meta = (
            f'\n    <meta name="agent-info" content="{safe_agent_info}">'
            if safe_agent_info
            else ""
        )
        return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta http-equiv="Content-Type" content="text/html; charset=UTF-8">
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    {agent_meta}
    <title>{title}</title>
    <script>
        window.MathJax = {{
            tex: {{
                inlineMath: [['$', '$'], ['\\\\(', '\\\\)']],
                displayMath: [['$$', '$$'], ['\\\\[', '\\\\]']],
                processEscapes: true,
                processEnvironments: true,
                autoload: {{
                    color: [],
                    colorv2: ['color'],
                    bbox: ['bbox'],
                    cancel: ['cancel', 'bcancel', 'xcancel', 'cancelto'],
                    enclose: ['enclose']
                }}
            }},
            svg: {{
                fontCache: 'global'
            }},
            startup: {{
                ready: function() {{
                    MathJax.startup.defaultReady();
                    MathJax.startup.promise.then(() => {{
                        console.log('MathJax 已准备就绪');
                        if (MathJax.typesetPromise) {{
                            MathJax.typesetPromise().then(() => {{
                                console.log('所有数学公式已渲染');
                            }}).catch(err => {{
                                console.error('MathJax 渲染错误:', err);
                            }});
                        }}
                    }}).catch(err => {{
                        console.error('MathJax 启动失败:', err);
                    }});
                }}
            }},
            options: {{
                skipHtmlTags: ['script', 'noscript', 'style', 'textarea', 'pre', 'code'],
                ignoreHtmlClass: 'tex2jax_ignore',
                processHtmlClass: 'tex2jax_process'
            }}
        }};
    </script>
    <script type="text/javascript" id="MathJax-script" async
        src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-svg.js">
    </script>
    <style>
        @page {{
            size: A4;
            margin: 0.5in 0.4in 0.4in 0.4in;
        }}

        body {{
            font-family: "Noto Sans SC", "Noto Sans", "Apple Color Emoji", "Segoe UI Emoji", "Noto Color Emoji", "EmojiOne Color", "Microsoft YaHei", "SimHei", Arial, sans-serif;
            line-height: 1.6;
            margin: 0 auto;
            padding: 15px;
            color: #333;
            width: 100%;
            box-sizing: border-box;
            font-size: 16px;
            background-color: white;
        }}

        /* WeasyPrint 中 fixed 元素会在每页重复渲染，用于页边水印 */
        .page-watermark {{
            position: fixed;
            top: -0.3in;
            left: 0.1in;
            text-align: left;
            font-size: 13px;
            line-height: 1.1;
            color: rgba(70, 70, 70, 0.48);
            font-family: "Noto Sans", "Segoe UI", Arial, "Noto Sans SC", "Microsoft YaHei", sans-serif;
            font-variant-numeric: proportional-nums;
            font-variant-east-asian: proportional-width;
            letter-spacing: 0;
            word-spacing: 0;
            z-index: 1;
            pointer-events: none;
            user-select: none;
            white-space: nowrap;
        }}

        .page-watermark-disclaimer {{
            position: fixed;
            right: 0.1in;
            bottom: -0.2in;
            text-align: right;
            font-size: 12px;
            line-height: 1.2;
            color: rgba(70, 70, 70, 0.48);
            font-family: "Noto Sans", "Segoe UI", Arial, "Noto Sans SC", "Microsoft YaHei", sans-serif;
            font-variant-numeric: proportional-nums;
            font-variant-east-asian: proportional-width;
            letter-spacing: 0;
            word-spacing: 0;
            z-index: 1;
            pointer-events: none;
            user-select: none;
            white-space: nowrap;
        }}

        sup {{
            font-size: 0.75em;
            vertical-align: super;
            line-height: 0;
            position: relative;
            top: -0.4em;
        }}

        sub {{
            font-size: 0.75em;
            vertical-align: sub;
            line-height: 0;
            position: relative;
            bottom: -0.25em;
        }}

        .a4-content {{
            width: 100%;
        }}

        /* 长连续文本（URL/英文串/数字串）在 WeasyPrint 中可能不自动断行，
           这里为正文容器和常见块级文本启用更积极的换行策略，避免右侧被截断。 */
        .a4-content,
        .a4-content p,
        .a4-content li,
        .a4-content a,
        .a4-content blockquote,
        .a4-content h1,
        .a4-content h2,
        .a4-content h3,
        .a4-content h4,
        .a4-content h5,
        .a4-content h6 {{
            overflow-wrap: anywhere;
            word-wrap: break-word;
            word-break: break-all;
        }}

        .footnote-sup {{
            font-size: 0.7em;
            vertical-align: super;
            line-height: 0;
            position: relative;
            top: -0.3em;
            color: #0066cc;
            font-weight: normal;
            text-decoration: none;
            display: inline;
            white-space: nowrap;
            margin: 0 0 0 0.02em;
            padding: 0;
        }}

        @media print {{
            .footnote-sup {{
                font-size: 0.65em;
                color: #333;
                -webkit-print-color-adjust: exact;
                print-color-adjust: exact;
            }}
        }}

        .footnote-sup:hover {{
            text-decoration: underline;
            cursor: pointer;
        }}

        .table-container {{
            width: 100%;
            margin: 10px 0;
            background-color: #fff;
            border: none;
            overflow-x: auto;
        }}

        table {{
            border-collapse: collapse;
            width: 100%;
            margin-bottom: 10px;
            table-layout: auto;
            font-size: 12px;
        }}

        th, td {{
            border: 0.5px solid #d0d0d0;
            padding: 4px 6px;
            text-align: left;
            vertical-align: top;
            word-wrap: break-word;
            overflow-wrap: break-word;
            word-break: break-all;
            position: relative;
        }}

        th {{
            background-color: #f0f2f5;
            font-weight: 700;
            color: #111;
            border-bottom: 1px solid #999;
        }}

        td .footnote-sup,
        th .footnote-sup {{
            font-size: 0.6em;
            top: -0.2em;
        }}

        tbody tr:nth-child(even) {{
            background-color: #fcfcfc;
        }}

        @media print {{
            body {{ margin: 0; padding: 0; }}
            .table-container {{
                box-shadow: none;
                overflow: visible;
            }}
            table {{
                page-break-inside: auto;
                break-inside: auto;
            }}
            thead {{ display: table-header-group; }}
            tfoot {{ display: table-footer-group; }}
            /* 避免页底仅出现表头（含跨页重复表头）而无首行数据：表头末行与首行数据体须同页 */
            thead tr:last-child {{
                page-break-after: avoid;
                break-after: avoid-page;
            }}
            tbody tr:first-child {{
                page-break-before: avoid;
                break-before: avoid-page;
            }}
            tbody, tr, th, td {{
                page-break-inside: auto;
                break-inside: auto;
            }}
            th {{ color: #000; background-color: #eee !important; -webkit-print-color-adjust: exact; }}
            table tr th:first-child,
            table tr td:first-child {{
                background-color: #f7f9fc !important;
                -webkit-print-color-adjust: exact;
                font-weight: 600;
            }}
        }}

        h1, h2, h3 {{
            color: #222;
            margin-top: 15px;
            margin-bottom: 8px;
        }}

        h1 {{
            border-bottom: 1px solid #eee;
            padding-bottom: 5px;
            font-size: 1.4em;
        }}

        p {{
            margin-top: 8px;
            margin-bottom: 8px;
            line-height: 1.6;
        }}

        /* 强制包含表情的行换行 */
        .a4-content {{
            display: block;
        }}

        /* 段落使用正常空白折叠，避免多余空格或行内换行在 PDF 中显示为大间距 */
        .a4-content > p {{
            white-space: normal;
            text-indent: 0;
            overflow-wrap: anywhere;
            word-wrap: break-word;
            word-break: break-all;
        }}

        /* 列表项内的段落也需要正常空白折叠 */
        .a4-content li > p {{
            white-space: normal;
            text-indent: 0;
            overflow-wrap: anywhere;
            word-wrap: break-word;
            word-break: break-all;
        }}

        /* 为 p53 / SOD1 / 2024 这类 token 强制使用紧凑拉丁字形，
           避免 CJK 字体将数字渲染为全角宽度 */
        .compact-token,
        .compact-token-breakable {{
            font-family: "Noto Sans", "Segoe UI", Arial, sans-serif;
            letter-spacing: 0em;
            word-spacing: 0em;
            font-kerning: normal;
            font-variant-numeric: proportional-nums;
            font-variant-ligatures: normal;
            font-variant-east-asian: proportional-width;
            -webkit-text-size-adjust: 100%;
        }}

        .compact-token {{
            white-space: nowrap;
        }}

        .compact-token-breakable {{
            white-space: normal;
            overflow-wrap: anywhere;
            word-wrap: break-word;
            word-break: break-all;
        }}

        .url-token,
        .a4-content a {{
            font-family: "Noto Sans", "Segoe UI", Arial, sans-serif;
            letter-spacing: 0em;
            word-spacing: 0em;
            font-kerning: normal;
            font-variant-ligatures: normal;
            font-variant-numeric: proportional-nums;
            font-variant-east-asian: proportional-width;
            overflow-wrap: anywhere;
            word-wrap: break-word;
            word-break: break-all;
            -webkit-text-size-adjust: 100%;
        }}

        .math-inline {{
            display: inline-block;
            vertical-align: middle;
        }}

        .math-display {{
            display: block;
            margin: 0.6em 0;
            text-align: center;
        }}

        /* MathML 公式强制使用拉丁/数学字体，避免继承 CJK 字体后字母数字间距过宽 */
        .math-inline math,
        .math-display math,
        math {{
            font-family: "STIX Two Math", "Cambria Math", "Noto Sans", "Times New Roman", serif;
            font-kerning: normal;
            font-variant-ligatures: normal;
            font-variant-east-asian: proportional-width;
            letter-spacing: 0em;
            word-spacing: 0em;
            text-rendering: geometricPrecision;
        }}

        .math-inline math mi,
        .math-inline math mn,
        .math-inline math mo,
        .math-inline math mtext,
        .math-display math mi,
        .math-display math mn,
        .math-display math mo,
        .math-display math mtext {{
            letter-spacing: 0em;
            word-spacing: 0em;
            font-variant-east-asian: proportional-width;
        }}

        /* 脚注在段落开头时不额外缩进 */
        p:first-child > .footnote-sup:first-child,
        p > .footnote-sup:first-child {{
            margin-left: 0;
        }}

        .footnote-sup:empty {{
            display: none;
        }}

        /* 代码块样式 */
        pre {{
            white-space: pre-wrap;
            word-wrap: break-word;
            word-break: break-all;
            overflow-x: auto;
            background: #f4f4f4;
            padding: 8px;
            border-radius: 3px;
        }}

        img {{
            max-width: 100%;
            display: block;
            margin: 10px auto;
        }}

        blockquote {{
            border-left: 3px solid #ccc;
            padding-left: 10px;
            color: #666;
        }}

        code {{
            background: #f4f4f4;
            padding: 2px 4px;
            border-radius: 3px;
            font-family: Consolas, monospace;
            overflow-wrap: anywhere;
            word-break: break-all;
        }}

        pre code {{
            display: block;
            padding: 8px;
            overflow-x: auto;
        }}

        h1 .footnote-sup,
        h2 .footnote-sup,
        h3 .footnote-sup {{
            font-size: 0.6em;
            top: -0.5em;
            color: #666;
        }}
    </style>
</head>
<body>
    <div class="page-watermark">{watermark_text}</div>
    <div class="page-watermark-disclaimer">{disclaimer_text}</div>
    <div class="a4-content">
        {content}
    </div>
<script>
    document.addEventListener('DOMContentLoaded', function() {{
        console.log('开始自动缩放表格...');

        const tables = document.querySelectorAll('table');

        tables.forEach(table => {{
            // 包裹容器
            if (!table.parentElement.classList.contains('table-container')) {{
                const container = document.createElement('div');
                container.className = 'table-container';
                table.parentNode.insertBefore(container, table);
                container.appendChild(table);
            }}

            // 获取列数
            let colCount = 0;
            if (table.rows.length > 0) {{
                colCount = Array.from(table.rows[0].cells).length;
            }}

            if (colCount === 0) return;

            // 核心缩放算法
            let fontSize = 12;
            let padding = 6;

            if (colCount <= 4) {{
                fontSize = 12;
                padding = 8;
                table.style.tableLayout = 'auto';
            }} else if (colCount <= 8) {{
                fontSize = 11;
                padding = 5;
                table.style.tableLayout = 'auto';
            }} else if (colCount <= 12) {{
                fontSize = 10;
                padding = 3;
                table.style.tableLayout = 'fixed';
            }} else if (colCount <= 16) {{
                fontSize = 9;
                padding = 2;
                table.style.tableLayout = 'fixed';
            }} else {{
                fontSize = Math.max(6, 9 - (colCount - 16) * 0.3);
                padding = 1;
                table.style.tableLayout = 'fixed';
            }}

            // 应用样式
            table.style.fontSize = fontSize + 'px';
            const cells = table.querySelectorAll('th, td');
            cells.forEach(cell => {{
                cell.style.padding = padding + 'px ' + (padding/2) + 'px';

                if (cell.tagName === 'TH') {{
                    cell.style.fontSize = (fontSize + 1) + 'px';
                }}
            }});

            if (colCount > 20) {{
                const scaleFactor = 20 / colCount;
                const finalScale = Math.max(0.6, scaleFactor);
                table.style.transform = 'scale(' + finalScale + ')';
                table.style.transformOrigin = 'top left';
                table.style.width = (100 / finalScale) + '%';
                table.style.marginBottom = '-' + (100 * (1 - finalScale)) + 'px';
            }}

            console.log('表格列数:', colCount, '应用字体:', fontSize + 'px');
        }});
    }});
</script>
</body>
</html>"""

    async def inline_images(self, html_content: str, base_dir: Optional[str] = None) -> str:
        """
        内联图片（转换为 base64）
        - data: URI：原样保留，仅清理负载中的空白避免 WeasyPrint 解码失败
        - HTTP/HTTPS：下载后内联
        - 其他路径：按本地文件读取
        不再对站内相对路径做任何前缀补全，由调用方在 Markdown 中直接给出可用地址
        """
        # 先清理 data URI 负载中的空白，避免 base64 图片在 PDF 中丢失
        html_content = self._normalize_data_uri_images(html_content)

        re_img = re.compile(r'(<img\s[^>]*src\s*=\s*["\']?)([^"\'\s>]+)(["\'\s>])')

        async def replace_image(match):
            prefix = match.group(1)
            src = match.group(2)
            suffix = match.group(3)

            # 已是 data URI 的图片直接保留，不再处理
            if src.startswith('data:'):
                return match.group(0)

            try:
                if src.startswith(('http://', 'https://')):
                    errors: list[str] = []

                    # 优先 aiohttp；失败后继续尝试 requests，避免单一客户端失败导致整图丢失
                    if AIOHTTP_AVAILABLE:
                        try:
                            timeout = aiohttp.ClientTimeout(total=8)
                            # 统一不校验证书，兼容内网 IP 直连或自签名 HTTPS 地址。
                            connector = aiohttp.TCPConnector(ssl=False)
                            async with aiohttp.ClientSession(timeout=timeout, connector=connector) as session:
                                async with session.get(src) as resp:
                                    if resp.status == 200:
                                        data = await resp.read()
                                        mime_type = resp.headers.get('Content-Type', '')
                                        if not mime_type:
                                            mime_type = mimetypes.guess_type(src)[0] or 'image/jpeg'
                                        b64 = base64.b64encode(data).decode('utf-8')
                                        return f'{prefix}data:{mime_type};base64,{b64}{suffix}'
                                    errors.append(f"aiohttp status={resp.status}")
                        except Exception as e:
                            errors.append(f"aiohttp {type(e).__name__}: {e!r}")

                    if REQUESTS_AVAILABLE:
                        # 统一不校验证书，兼容内网 IP 直连或自签名 HTTPS 地址。
                        try:
                            resp = requests.get(src, timeout=8, verify=False)  # type: ignore[name-defined]
                            if resp.status_code == 200:
                                mime_type = resp.headers.get('Content-Type', '')
                                if not mime_type:
                                    mime_type = mimetypes.guess_type(src)[0] or 'image/jpeg'
                                b64 = base64.b64encode(resp.content).decode('utf-8')
                                return f'{prefix}data:{mime_type};base64,{b64}{suffix}'
                            errors.append(f"requests status={resp.status_code}")
                        except Exception as e:
                            errors.append(f"requests {type(e).__name__}: {e!r}")

                    if errors:
                        print(f"图片处理失败 {src}: {' | '.join(errors)}")
                    else:
                        print(f"图片处理失败 {src}: no http client available")
                    return match.group(0)
                else:
                    # 本地图片
                    img_path = Path(src)
                    if base_dir and not img_path.is_absolute():
                        img_path = Path(base_dir) / src

                    if img_path.exists():
                        data = img_path.read_bytes()
                        mime_type = mimetypes.guess_type(str(img_path))[0] or 'image/jpeg'
                        b64 = base64.b64encode(data).decode('utf-8')
                        return f'{prefix}data:{mime_type};base64,{b64}{suffix}'
            except Exception as e:
                print(f"图片处理失败 {src}: {type(e).__name__}: {e!r}")

            return match.group(0)

        # 需要异步处理
        matches = list(re_img.finditer(html_content))
        for match in reversed(matches):  # 从后往前替换，避免位置问题
            replacement = await replace_image(match)
            html_content = html_content[:match.start()] + replacement + html_content[match.end():]

        return html_content

    async def convert_to_pdf(
        self,
        markdown_content: str,
        title: str = "Document",
        agent_info: Optional[str] = None,
    ) -> bytes:
        """
        将 Markdown 内容转换为 PDF
        """
        # 1. Markdown 转 HTML
        html_content = self.markdown_to_html(markdown_content)

        # 2. 生成完整 HTML（带样式和 MathJax）
        full_html = self.generate_full_html(html_content, title, agent_info)

        # 3. 内联图片
        full_html = await self.inline_images(full_html)

        # 4. 使用 weasyprint 转换为 PDF
        # 创建临时文件
        with tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False) as f:
            f.write(full_html)
            html_file = f.name

        try:
            # 使用 weasyprint 生成 PDF
            pdf_bytes = HTML(filename=html_file).write_pdf(
                stylesheets=None,
                presentational_hints=True
            )
            return pdf_bytes
        finally:
            # 清理临时文件
            Path(html_file).unlink(missing_ok=True)

    @staticmethod
    def is_markdown_file(filename: str) -> bool:
        """检查文件名是否以 .md 结尾"""
        return filename.lower().endswith('.md')
