"""测试 src/paper_search/llm.py 模块"""
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.paper_search.llm import (
    LLMConfig,
    _endpoint,
    _parse_json_array,
    _batched,
    _rank_prompt,
    _summary_prompt,
    _batch_summary_prompt,
    chat_completion,
    embeddings,
    rerank,
    rank_papers,
    generate_agent_remark,
    generate_agent_remarks_batch,
)
from src.paper_search.models import Paper
from src.common.http_client import HTTPStatusError


# ============================================================================
# LLMConfig Tests
# ============================================================================


class TestLLMConfig:
    """LLMConfig 数据类测试"""

    def test_llm_config_creation(self) -> None:
        """测试创建 LLMConfig"""
        cfg = LLMConfig(base_url="http://test", api_key="key123")
        assert cfg.base_url == "http://test"
        assert cfg.api_key == "key123"
        assert cfg.max_retries == 5
        assert cfg.retry_base_delay == 1.0
        assert cfg.retry_max_delay == 30.0

    def test_llm_config_custom_retries(self) -> None:
        """测试自定义重试参数"""
        cfg = LLMConfig(
            base_url="http://test",
            api_key="key123",
            max_retries=10,
            retry_base_delay=2.0,
            retry_max_delay=60.0,
        )
        assert cfg.max_retries == 10
        assert cfg.retry_base_delay == 2.0
        assert cfg.retry_max_delay == 60.0


# ============================================================================
# _endpoint Tests
# ============================================================================


class TestEndpoint:
    """_endpoint 函数测试"""

    def test_endpoint_with_base_url(self) -> None:
        """测试带 base_url 的端点"""
        result = _endpoint("http://api.example.com", "/chat/completions")
        assert result == "http://api.example.com/chat/completions"

    def test_endpoint_with_trailing_slash(self) -> None:
        """测试 base_url 带尾部斜杠"""
        result = _endpoint("http://api.example.com/", "/chat/completions")
        assert result == "http://api.example.com/chat/completions"

    def test_endpoint_without_base_url(self) -> None:
        """测试无 base_url"""
        result = _endpoint("", "/chat/completions")
        assert result == "/chat/completions"

    def test_endpoint_with_none_base_url(self) -> None:
        """测试 None base_url"""
        result = _endpoint(None, "/chat/completions")
        assert result == "/chat/completions"


# ============================================================================
# _parse_json_array Tests
# ============================================================================


class TestParseJsonArray:
    """_parse_json_array 函数测试"""

    def test_parse_json_array_valid(self) -> None:
        """测试有效的 JSON 数组"""
        text = '["item1", "item2", "item3"]'
        result = _parse_json_array(text)
        assert result == ["item1", "item2", "item3"]

    def test_parse_json_array_with_markdown_fences(self) -> None:
        """测试带 Markdown 代码围栏"""
        text = '```json\n["item1", "item2"]\n```'
        result = _parse_json_array(text)
        assert result == ["item1", "item2"]

    def test_parse_json_array_with_language_specifier(self) -> None:
        """测试带语言说明符的代码围栏"""
        text = '```python\n["a", "b", "c"]\n```'
        result = _parse_json_array(text)
        assert result == ["a", "b", "c"]

    def test_parse_json_array_extract_from_text(self) -> None:
        """测试从文本中提取 JSON 数组"""
        text = "Here is some text before\n[1, 2, 3]\nAnd some after"
        result = _parse_json_array(text)
        assert result == [1, 2, 3]

    def test_parse_json_array_object_array(self) -> None:
        """测试对象数组"""
        text = '[{"i": 0, "remark": "summary1"}, {"i": 1, "remark": "summary2"}]'
        result = _parse_json_array(text)
        assert result == [{"i": 0, "remark": "summary1"}, {"i": 1, "remark": "summary2"}]

    def test_parse_json_array_invalid(self) -> None:
        """测试无效 JSON"""
        text = "this is not json"
        result = _parse_json_array(text)
        assert result is None

    def test_parse_json_array_empty(self) -> None:
        """测试空字符串"""
        result = _parse_json_array("")
        assert result is None

    def test_parse_json_array_none(self) -> None:
        """测试 None"""
        result = _parse_json_array(None)
        assert result is None

    def test_parse_json_array_not_array(self) -> None:
        """测试非数组 JSON"""
        text = '{"key": "value"}'
        result = _parse_json_array(text)
        assert result is None


# ============================================================================
# _batched Tests
# ============================================================================


class TestBatched:
    """_batched 函数测试"""

    def test_batched(self) -> None:
        """测试基本分批"""
        items = ["a", "b", "c", "d", "e"]
        result = _batched(items, 2)
        assert result == [["a", "b"], ["c", "d"], ["e"]]

    def test_batched_exact_multiple(self) -> None:
        """测试整除"""
        items = ["a", "b", "c", "d", "e", "f"]
        result = _batched(items, 3)
        assert result == [["a", "b", "c"], ["d", "e", "f"]]

    def test_batched_single_item(self) -> None:
        """测试单项"""
        items = ["a"]
        result = _batched(items, 5)
        assert result == [["a"]]

    def test_batched_empty(self) -> None:
        """测试空列表"""
        result = _batched([], 5)
        assert result == []

    def test_batched_size_one(self) -> None:
        """测试批大小为 1"""
        items = ["a", "b", "c"]
        result = _batched(items, 1)
        assert result == [["a"], ["b"], ["c"]]

    def test_batched_size_zero_clamped(self) -> None:
        """测试批大小为 0 被限制为 1"""
        items = ["a", "b"]
        result = _batched(items, 0)
        assert result == [["a"], ["b"]]

    def test_batched_negative_clamped(self) -> None:
        """测试负批大小被限制为 1"""
        items = ["a", "b"]
        result = _batched(items, -5)
        assert result == [["a"], ["b"]]


# ============================================================================
# chat_completion Tests
# ============================================================================


@pytest.mark.asyncio
class TestChatCompletion:
    """chat_completion 函数测试"""

    async def test_chat_completion_success(self, mock_llm_config: LLMConfig) -> None:
        """测试成功调用"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={"choices": [{"message": {"content": "Test response"}}]}
        )

        result = await chat_completion(
            mock_client,
            cfg=mock_llm_config,
            model="gpt-4",
            messages=[{"role": "user", "content": "Hello"}],
        )

        assert result == "Test response"
        mock_client.post_json.assert_called_once()

    async def test_chat_completion_with_max_tokens(
        self, mock_llm_config: LLMConfig
    ) -> None:
        """测试带 max_tokens"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={"choices": [{"message": {"content": "Response"}}]}
        )

        await chat_completion(
            mock_client,
            cfg=mock_llm_config,
            model="gpt-4",
            messages=[{"role": "user", "content": "Hello"}],
            max_tokens=100,
        )

        call_kwargs = mock_client.post_json.call_args.kwargs
        assert call_kwargs["json_body"]["max_tokens"] == 100

    async def test_chat_completion_with_temperature(
        self, mock_llm_config: LLMConfig
    ) -> None:
        """测试自定义 temperature"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={"choices": [{"message": {"content": "Response"}}]}
        )

        await chat_completion(
            mock_client,
            cfg=mock_llm_config,
            model="gpt-4",
            messages=[{"role": "user", "content": "Hello"}],
            temperature=0.7,
        )

        call_kwargs = mock_client.post_json.call_args.kwargs
        assert call_kwargs["json_body"]["temperature"] == 0.7

    async def test_chat_completion_empty_choices(self, mock_llm_config: LLMConfig) -> None:
        """测试空 choices 返回空字符串"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(return_value={"choices": []})

        result = await chat_completion(
            mock_client,
            cfg=mock_llm_config,
            model="gpt-4",
            messages=[{"role": "user", "content": "Hello"}],
        )

        assert result == ""

    async def test_chat_completion_retry_429(self, mock_llm_config: LLMConfig) -> None:
        """测试 429 重试"""
        mock_client = MagicMock()
        call_count = 0

        async def side_effect(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise HTTPStatusError("POST", "http://test", 429, "Rate limited")
            return {"choices": [{"message": {"content": "Success"}}]}

        mock_client.post_json = AsyncMock(side_effect=side_effect)

        result = await chat_completion(
            mock_client,
            cfg=mock_llm_config,
            model="gpt-4",
            messages=[{"role": "user", "content": "Hello"}],
        )

        assert result == "Success"
        assert call_count == 2

    async def test_chat_completion_retry_500(self, mock_llm_config: LLMConfig) -> None:
        """测试 500 重试"""
        mock_client = MagicMock()
        call_count = 0

        async def side_effect(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise HTTPStatusError("POST", "http://test", 500, "Server Error")
            return {"choices": [{"message": {"content": "Success"}}]}

        mock_client.post_json = AsyncMock(side_effect=side_effect)

        result = await chat_completion(
            mock_client,
            cfg=mock_llm_config,
            model="gpt-4",
            messages=[{"role": "user", "content": "Hello"}],
        )

        assert result == "Success"
        assert call_count == 2

    async def test_chat_completion_no_retry_404(self, mock_llm_config: LLMConfig) -> None:
        """测试 404 不重试"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            side_effect=HTTPStatusError("POST", "http://test", 404, "Not Found")
        )

        with pytest.raises(HTTPStatusError) as exc_info:
            await chat_completion(
                mock_client,
                cfg=mock_llm_config,
                model="gpt-4",
                messages=[{"role": "user", "content": "Hello"}],
            )

        assert exc_info.value.status_code == 404

    async def test_chat_completion_with_retry_after(
        self, mock_llm_config: LLMConfig
    ) -> None:
        """测试使用 retry_after"""
        mock_client = MagicMock()
        call_count = 0

        async def side_effect(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise HTTPStatusError(
                    "POST", "http://test", 429, "Rate limited", retry_after=0.1
                )
            return {"choices": [{"message": {"content": "Success"}}]}

        mock_client.post_json = AsyncMock(side_effect=side_effect)

        result = await chat_completion(
            mock_client,
            cfg=mock_llm_config,
            model="gpt-4",
            messages=[{"role": "user", "content": "Hello"}],
        )

        assert result == "Success"
        assert call_count == 2


# ============================================================================
# embeddings Tests
# ============================================================================


@pytest.mark.asyncio
class TestEmbeddings:
    """embeddings 函数测试"""

    async def test_embeddings_success(self, mock_llm_config: LLMConfig) -> None:
        """测试成功获取 embeddings"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={
                "data": [
                    {"embedding": [0.1] * 1536, "index": 0},
                    {"embedding": [0.2] * 1536, "index": 1},
                ]
            }
        )

        result = await embeddings(
            mock_client,
            cfg=mock_llm_config,
            model="text-embedding-3-small",
            texts=["text1", "text2"],
        )

        assert len(result) == 2
        assert result[0] == [0.1] * 1536
        assert result[1] == [0.2] * 1536

    async def test_embeddings_empty_texts(self, mock_llm_config: LLMConfig) -> None:
        """测试空文本列表"""
        mock_client = MagicMock()

        result = await embeddings(
            mock_client,
            cfg=mock_llm_config,
            model="text-embedding-3-small",
            texts=[],
        )

        assert result == []
        mock_client.post_json.assert_not_called()

    async def test_embeddings_batch_splitting(self, mock_llm_config: LLMConfig) -> None:
        """测试批次分割"""
        mock_client = MagicMock()
        texts = [f"text{i}" for i in range(100)]

        async def mock_post(*args, **kwargs):
            payload = kwargs["json_body"]
            batch_size = len(payload["input"])
            return {
                "data": [
                    {"embedding": [0.1] * 1536, "index": i}
                    for i in range(batch_size)
                ]
            }

        mock_client.post_json = AsyncMock(side_effect=mock_post)

        result = await embeddings(
            mock_client,
            cfg=mock_llm_config,
            model="text-embedding-3-small",
            texts=texts,
            batch_size=32,
        )

        assert len(result) == 100

    async def test_embeddings_out_of_order(self, mock_llm_config: LLMConfig) -> None:
        """测试乱序返回时正确排序"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={
                "data": [
                    {"embedding": [0.2] * 1536, "index": 1},
                    {"embedding": [0.1] * 1536, "index": 0},
                    {"embedding": [0.3] * 1536, "index": 2},
                ]
            }
        )

        result = await embeddings(
            mock_client,
            cfg=mock_llm_config,
            model="text-embedding-3-small",
            texts=["a", "b", "c"],
        )

        assert len(result) == 3
        assert result[0] == [0.1] * 1536
        assert result[1] == [0.2] * 1536
        assert result[2] == [0.3] * 1536


# ============================================================================
# rerank Tests
# ============================================================================


@pytest.mark.asyncio
class TestRerank:
    """rerank 函数测试"""

    async def test_rerank_success(self, mock_llm_config: LLMConfig) -> None:
        """测试成功重排序"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={
                "results": [
                    {"index": 2, "relevance_score": 0.95},
                    {"index": 0, "relevance_score": 0.87},
                    {"index": 1, "relevance_score": 0.65},
                ]
            }
        )

        result = await rerank(
            mock_client,
            cfg=mock_llm_config,
            model="rerank-model",
            query="test query",
            documents=["doc1", "doc2", "doc3"],
            top_n=3,
        )

        assert result == [(2, 0.95), (0, 0.87), (1, 0.65)]

    async def test_rerank_empty_documents(self, mock_llm_config: LLMConfig) -> None:
        """测试空文档列表"""
        mock_client = MagicMock()

        result = await rerank(
            mock_client,
            cfg=mock_llm_config,
            model="rerank-model",
            query="test query",
            documents=[],
            top_n=3,
        )

        assert result == []

    async def test_rerank_with_score_field(self, mock_llm_config: LLMConfig) -> None:
        """测试使用 score 字段"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={
                "results": [
                    {"index": 0, "score": 0.9},
                    {"index": 1, "score": 0.7},
                ]
            }
        )

        result = await rerank(
            mock_client,
            cfg=mock_llm_config,
            model="rerank-model",
            query="test query",
            documents=["doc1", "doc2"],
            top_n=2,
        )

        assert result == [(0, 0.9), (1, 0.7)]

    async def test_rerank_with_document_index(
        self, mock_llm_config: LLMConfig
    ) -> None:
        """测试使用 document_index 字段"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={
                "results": [
                    {"document_index": 1, "relevance_score": 0.9},
                ]
            }
        )

        result = await rerank(
            mock_client,
            cfg=mock_llm_config,
            model="rerank-model",
            query="test query",
            documents=["doc1", "doc2"],
            top_n=2,
        )

        assert result == [(1, 0.9)]


# ============================================================================
# _rank_prompt Tests
# ============================================================================


class TestRankPrompt:
    """_rank_prompt 函数测试"""

    def test_rank_prompt(self, mock_papers: list[Paper]) -> None:
        """测试生成排名提示"""
        result = _rank_prompt("test query", mock_papers, limit=2)

        assert len(result) == 2
        assert result[0]["role"] == "system"
        assert result[1]["role"] == "user"

        user_content = json.loads(result[1]["content"])
        assert user_content["query"] == "test query"
        assert user_content["limit"] == 2
        assert len(user_content["papers"]) == 3

    def test_rank_prompt_truncates_abstract(self) -> None:
        """测试摘要截断"""
        long_abstract = "x" * 2000
        papers = [
            Paper(
                title="Test",
                abstract=long_abstract,
                url="https://example.com",
                doi="10.1234/test",
                authors="Author",
                source_platform="Test",
            )
        ]

        result = _rank_prompt("query", papers, limit=1)
        user_content = json.loads(result[1]["content"])

        # Abstract should be truncated to 1200 chars
        assert len(user_content["papers"][0]["abstract"]) <= 1200


# ============================================================================
# _summary_prompt Tests
# ============================================================================


class TestSummaryPrompt:
    """_summary_prompt 函数测试"""

    def test_summary_prompt(self, mock_paper: Paper) -> None:
        """测试生成摘要提示"""
        result = _summary_prompt(mock_paper, max_abstract_chars=3000)

        assert len(result) == 2
        assert result[0]["role"] == "system"
        assert result[1]["role"] == "user"

        content = json.loads(result[1]["content"])
        assert content["title"] == mock_paper.title
        assert "abstract" in content
        assert "output" in content

    def test_summary_prompt_truncates_abstract(self) -> None:
        """测试摘要截断"""
        long_abstract = "x" * 5000
        paper = Paper(
            title="Test",
            abstract=long_abstract,
            url="https://example.com",
            doi="10.1234/test",
            authors="Author",
            source_platform="Test",
        )

        result = _summary_prompt(paper, max_abstract_chars=1000)
        content = json.loads(result[1]["content"])

        assert len(content["abstract"]) <= 1000


# ============================================================================
# _batch_summary_prompt Tests
# ============================================================================


class TestBatchSummaryPrompt:
    """_batch_summary_prompt 函数测试"""

    def test_batch_summary_prompt(self, mock_papers: list[Paper]) -> None:
        """测试生成批量摘要提示"""
        result = _batch_summary_prompt(mock_papers, max_abstract_chars=3000)

        assert len(result) == 2
        assert result[0]["role"] == "system"

        content = json.loads(result[1]["content"])
        assert "papers" in content
        assert len(content["papers"]) == 3

    def test_batch_summary_prompt_truncates(self, mock_papers: list[Paper]) -> None:
        """测试批量摘要截断"""
        for paper in mock_papers:
            paper.abstract = "x" * 5000

        result = _batch_summary_prompt(mock_papers, max_abstract_chars=1000)
        content = json.loads(result[1]["content"])

        for item in content["papers"]:
            assert len(item["abstract"]) <= 1000


# ============================================================================
# rank_papers Tests
# ============================================================================


@pytest.mark.asyncio
class TestRankPapers:
    """rank_papers 函数测试"""

    async def test_rank_papers_success(
        self, mock_llm_config: LLMConfig, mock_papers: list[Paper]
    ) -> None:
        """测试成功排序"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={"choices": [{"message": {"content": '[2, 0, 1]'}}]}
        )

        result, success = await rank_papers(
            mock_client,
            cfg=mock_llm_config,
            model="gpt-4",
            query="test query",
            papers=mock_papers,
            limit=2,
        )

        assert success is True
        assert len(result) == 2
        assert result[0].title == mock_papers[2].title

    async def test_rank_papers_invalid_json(
        self, mock_llm_config: LLMConfig, mock_papers: list[Paper]
    ) -> None:
        """测试无效 JSON 回退"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={"choices": [{"message": {"content": "not json"}}]}
        )

        result, success = await rank_papers(
            mock_client,
            cfg=mock_llm_config,
            model="gpt-4",
            query="test query",
            papers=mock_papers,
            limit=2,
        )

        assert success is False
        assert len(result) == 2
        # Should return original order
        assert result[0].title == mock_papers[0].title

    async def test_rank_papers_no_config(
        self, mock_papers: list[Paper]
    ) -> None:
        """测试无配置时回退"""
        mock_client = MagicMock()

        cfg = LLMConfig(base_url="", api_key="")

        result, success = await rank_papers(
            mock_client,
            cfg=cfg,
            model="gpt-4",
            query="test query",
            papers=mock_papers,
            limit=2,
        )

        assert success is False
        assert len(result) == 2


# ============================================================================
# generate_agent_remark Tests
# ============================================================================


@pytest.mark.asyncio
class TestGenerateAgentRemark:
    """generate_agent_remark 函数测试"""

    async def test_generate_agent_remark_success(
        self, mock_llm_config: LLMConfig, mock_paper: Paper
    ) -> None:
        """测试成功生成摘要"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={"choices": [{"message": {"content": "这是一篇测试论文摘要。"}}]}
        )

        result = await generate_agent_remark(
            mock_client,
            cfg=mock_llm_config,
            model="gpt-4",
            query="test",
            paper=mock_paper,
        )

        assert result == "这是一篇测试论文摘要。"

    async def test_generate_agent_remark_no_config(self, mock_paper: Paper) -> None:
        """测试无配置时返回空字符串"""
        mock_client = MagicMock()

        cfg = LLMConfig(base_url="", api_key="")

        result = await generate_agent_remark(
            mock_client,
            cfg=cfg,
            model="gpt-4",
            query="test",
            paper=mock_paper,
        )

        assert result == ""

    async def test_generate_agent_remark_error_fallback(
        self, mock_llm_config: LLMConfig, mock_paper: Paper
    ) -> None:
        """测试错误时返回空字符串"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(side_effect=Exception("API Error"))

        result = await generate_agent_remark(
            mock_client,
            cfg=mock_llm_config,
            model="gpt-4",
            query="test",
            paper=mock_paper,
        )

        assert result == ""


# ============================================================================
# generate_agent_remarks_batch Tests
# ============================================================================


@pytest.mark.asyncio
class TestGenerateAgentRemarksBatch:
    """generate_agent_remarks_batch 函数测试"""

    async def test_generate_agent_remarks_batch_success(
        self, mock_llm_config: LLMConfig, mock_papers: list[Paper]
    ) -> None:
        """测试成功批量生成"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={
                "choices": [
                    {
                        "message": {
                            "content": '[{"i": 0, "agent_remark": "摘要1"}, {"i": 1, "agent_remark": "摘要2"}]'
                        }
                    }
                ]
            }
        )

        result = await generate_agent_remarks_batch(
            mock_client,
            cfg=mock_llm_config,
            model="gpt-4",
            query="test",
            papers=mock_papers[:2],
        )

        assert result == {0: "摘要1", 1: "摘要2"}

    async def test_generate_agent_remarks_batch_string_array(
        self, mock_llm_config: LLMConfig, mock_papers: list[Paper]
    ) -> None:
        """测试字符串数组格式"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={"choices": [{"message": {"content": '["摘要1", "摘要2"]'}}]}
        )

        result = await generate_agent_remarks_batch(
            mock_client,
            cfg=mock_llm_config,
            model="gpt-4",
            query="test",
            papers=mock_papers[:2],
        )

        assert result == {0: "摘要1", 1: "摘要2"}

    async def test_generate_agent_remarks_batch_empty_papers(
        self, mock_llm_config: LLMConfig
    ) -> None:
        """测试空论文列表"""
        mock_client = MagicMock()

        result = await generate_agent_remarks_batch(
            mock_client,
            cfg=mock_llm_config,
            model="gpt-4",
            query="test",
            papers=[],
        )

        assert result == {}

    async def test_generate_agent_remarks_batch_invalid_json(
        self, mock_llm_config: LLMConfig, mock_papers: list[Paper]
    ) -> None:
        """测试无效 JSON 返回 None"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={"choices": [{"message": {"content": "not json"}}]}
        )

        result = await generate_agent_remarks_batch(
            mock_client,
            cfg=mock_llm_config,
            model="gpt-4",
            query="test",
            papers=mock_papers[:2],
        )

        assert result is None

    async def test_generate_agent_remarks_batch_no_config(
        self, mock_papers: list[Paper]
    ) -> None:
        """测试无配置时返回 None"""
        mock_client = MagicMock()

        cfg = LLMConfig(base_url="", api_key="")

        result = await generate_agent_remarks_batch(
            mock_client,
            cfg=cfg,
            model="gpt-4",
            query="test",
            papers=mock_papers,
        )

        assert result is None

    async def test_generate_agent_remarks_batch_error_fallback(
        self, mock_llm_config: LLMConfig, mock_papers: list[Paper]
    ) -> None:
        """测试异常时返回 None"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(side_effect=Exception("API Error"))

        result = await generate_agent_remarks_batch(
            mock_client,
            cfg=mock_llm_config,
            model="gpt-4",
            query="test",
            papers=mock_papers[:2],
        )

        assert result is None

    async def test_generate_agent_remarks_batch_with_remark_field(
        self, mock_llm_config: LLMConfig, mock_papers: list[Paper]
    ) -> None:
        """测试使用 remark 字段"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={
                "choices": [
                    {
                        "message": {
                            "content": '[{"i": 0, "remark": "摘要1"}, {"i": 1, "remark": "摘要2"}]'
                        }
                    }
                ]
            }
        )

        result = await generate_agent_remarks_batch(
            mock_client,
            cfg=mock_llm_config,
            model="gpt-4",
            query="test",
            papers=mock_papers[:2],
        )

        assert result == {0: "摘要1", 1: "摘要2"}

    async def test_generate_agent_remarks_batch_with_summary_field(
        self, mock_llm_config: LLMConfig, mock_papers: list[Paper]
    ) -> None:
        """测试使用 summary 字段"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={
                "choices": [
                    {
                        "message": {
                            "content": '[{"i": 0, "summary": "摘要1"}]'
                        }
                    }
                ]
            }
        )

        result = await generate_agent_remarks_batch(
            mock_client,
            cfg=mock_llm_config,
            model="gpt-4",
            query="test",
            papers=mock_papers[:1],
        )

        assert result == {0: "摘要1"}

    async def test_generate_agent_remarks_batch_non_dict_item(
        self, mock_llm_config: LLMConfig, mock_papers: list[Paper]
    ) -> None:
        """测试包含非字典项时跳过"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={
                "choices": [
                    {
                        "message": {
                            "content": '[{"i": 0, "agent_remark": "摘要1"}, "string", {"i": 1, "agent_remark": "摘要2"}]'
                        }
                    }
                ]
            }
        )

        result = await generate_agent_remarks_batch(
            mock_client,
            cfg=mock_llm_config,
            model="gpt-4",
            query="test",
            papers=mock_papers[:2],
        )

        # Should skip the string and only process dicts
        assert result == {0: "摘要1", 1: "摘要2"}

    async def test_generate_agent_remarks_batch_empty_mapping(
        self, mock_llm_config: LLMConfig, mock_papers: list[Paper]
    ) -> None:
        """测试没有有效映射时返回 None"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={
                "choices": [
                    {
                        "message": {
                            "content": '[{"not_i": 0, "not_remark": "test"}]'
                        }
                    }
                ]
            }
        )

        result = await generate_agent_remarks_batch(
            mock_client,
            cfg=mock_llm_config,
            model="gpt-4",
            query="test",
            papers=mock_papers[:2],
        )

        assert result is None


# ============================================================================
# Additional Tests for Coverage
# ============================================================================


class TestParseJsonArrayCoverage:
    """_parse_json_array 额外测试以提高覆盖率"""

    def test_parse_json_array_extract_fails(self) -> None:
        """测试提取 JSON 数组失败"""
        text = "Some text [invalid json and some more text"
        result = _parse_json_array(text)
        assert result is None

    def test_parse_json_array_with_dict_not_array(self) -> None:
        """测试包含字典但不是数组"""
        text = '{"key": "value"}'
        result = _parse_json_array(text)
        assert result is None


@pytest.mark.asyncio
class TestEmbeddingsCoverage:
    """embeddings 额外测试以提高覆盖率"""

    async def test_embeddings_no_base_url(self) -> None:
        """测试无 base_url 时返回空"""
        mock_client = MagicMock()
        cfg = LLMConfig(base_url="", api_key="key")

        result = await embeddings(
            mock_client,
            cfg=cfg,
            model="model",
            texts=["test"],
        )

        assert result == []

    async def test_embeddings_no_model(self) -> None:
        """测试无 model 时返回空"""
        mock_client = MagicMock()
        cfg = LLMConfig(base_url="http://test", api_key="key")

        result = await embeddings(
            mock_client,
            cfg=cfg,
            model="",
            texts=["test"],
        )

        assert result == []

    async def test_embeddings_runtime_error_non_list_data(
        self, mock_llm_config: LLMConfig
    ) -> None:
        """测试 data 不是列表时抛出 RuntimeError"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(return_value={"data": "not a list"})

        with pytest.raises(RuntimeError, match="missing data list"):
            await embeddings(
                mock_client,
                cfg=mock_llm_config,
                model="model",
                texts=["test"],
            )

    async def test_embeddings_skip_non_list_embedding(
        self, mock_llm_config: LLMConfig
    ) -> None:
        """测试跳过非列表的 embedding - 最终抛出长度不匹配异常"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={
                "data": [
                    {"embedding": [0.1] * 10, "index": 0},
                    {"embedding": "not a list", "index": 1},  # skipped
                    {"embedding": [0.3] * 10, "index": 2},
                ]
            }
        )

        # When embeddings are skipped due to type mismatch,
        # length check will fail
        with pytest.raises(RuntimeError, match="length mismatch"):
            await embeddings(
                mock_client,
                cfg=mock_llm_config,
                model="model",
                texts=["a", "b", "c"],
            )

    async def test_embeddings_length_mismatch(
        self, mock_llm_config: LLMConfig
    ) -> None:
        """测试返回数量不匹配时抛出异常"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={"data": [{"embedding": [0.1] * 10, "index": 0}]}
        )

        with pytest.raises(RuntimeError, match="length mismatch"):
            await embeddings(
                mock_client,
                cfg=mock_llm_config,
                model="model",
                texts=["a", "b"],  # 2 texts but only 1 result
            )

    async def test_embeddings_retry_429(self, mock_llm_config: LLMConfig) -> None:
        """测试 embeddings 429 重试"""
        mock_client = MagicMock()
        call_count = 0

        async def side_effect(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise HTTPStatusError("POST", "http://test", 429, "Rate limited")
            return {"data": [{"embedding": [0.1] * 10, "index": 0}]}

        mock_client.post_json = AsyncMock(side_effect=side_effect)

        result = await embeddings(
            mock_client,
            cfg=mock_llm_config,
            model="model",
            texts=["test"],
        )

        assert result == [[0.1] * 10]
        assert call_count == 2

    async def test_embeddings_general_exception_retry(
        self, mock_llm_config: LLMConfig
    ) -> None:
        """测试 embeddings 一般异常重试"""
        mock_client = MagicMock()
        call_count = 0

        async def side_effect(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise ConnectionError("Network error")
            return {"data": [{"embedding": [0.1] * 10, "index": 0}]}

        mock_client.post_json = AsyncMock(side_effect=side_effect)

        result = await embeddings(
            mock_client,
            cfg=mock_llm_config,
            model="model",
            texts=["test"],
        )

        assert result == [[0.1] * 10]
        assert call_count == 2


@pytest.mark.asyncio
class TestRerankCoverage:
    """rerank 额外测试以提高覆盖率"""

    async def test_rerank_no_base_url(self) -> None:
        """测试无 base_url 时返回空"""
        mock_client = MagicMock()
        cfg = LLMConfig(base_url="", api_key="key")

        result = await rerank(
            mock_client,
            cfg=cfg,
            model="model",
            query="test",
            documents=["doc1"],
            top_n=1,
        )

        assert result == []

    async def test_rerank_no_model(self) -> None:
        """测试无 model 时返回空"""
        mock_client = MagicMock()
        cfg = LLMConfig(base_url="http://test", api_key="key")

        result = await rerank(
            mock_client,
            cfg=cfg,
            model="",
            query="test",
            documents=["doc1"],
            top_n=1,
        )

        assert result == []

    async def test_rerank_no_query(self) -> None:
        """测试无 query 时返回空"""
        mock_client = MagicMock()
        cfg = LLMConfig(base_url="http://test", api_key="key")

        result = await rerank(
            mock_client,
            cfg=cfg,
            model="model",
            query="",
            documents=["doc1"],
            top_n=1,
        )

        assert result == []

    async def test_rerank_with_instruction(
        self, mock_llm_config: LLMConfig
    ) -> None:
        """测试带 instruction 参数"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={"results": [{"index": 0, "relevance_score": 0.9}]}
        )

        await rerank(
            mock_client,
            cfg=mock_llm_config,
            model="model",
            query="test",
            documents=["doc1"],
            top_n=1,
            instruction="Sort by relevance",
        )

        call_kwargs = mock_client.post_json.call_args.kwargs
        assert call_kwargs["json_body"]["instruction"] == "Sort by relevance"

    async def test_rerank_fallback_to_data_key(
        self, mock_llm_config: LLMConfig
    ) -> None:
        """测试回退到 data 键"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={"data": [{"index": 0, "relevance_score": 0.9}]}
        )

        result = await rerank(
            mock_client,
            cfg=mock_llm_config,
            model="model",
            query="test",
            documents=["doc1"],
            top_n=1,
        )

        assert result == [(0, 0.9)]

    async def test_rerank_nested_dict_results(
        self, mock_llm_config: LLMConfig
    ) -> None:
        """测试嵌套字典的 results"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={"results": {"results": [{"index": 0, "relevance_score": 0.9}]}}
        )

        result = await rerank(
            mock_client,
            cfg=mock_llm_config,
            model="model",
            query="test",
            documents=["doc1"],
            top_n=1,
        )

        assert result == [(0, 0.9)]

    async def test_rerank_runtime_error_non_list_results(
        self, mock_llm_config: LLMConfig
    ) -> None:
        """测试 results 不是列表时抛出 RuntimeError"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(return_value={"results": "not a list"})

        with pytest.raises(RuntimeError, match="unexpected rerank response"):
            await rerank(
                mock_client,
                cfg=mock_llm_config,
                model="model",
                query="test",
                documents=["doc1"],
                top_n=1,
            )

    async def test_rerank_non_dict_item(self, mock_llm_config: LLMConfig) -> None:
        """测试非字典项被跳过"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={"results": ["string", {"index": 0, "relevance_score": 0.9}]}
        )

        result = await rerank(
            mock_client,
            cfg=mock_llm_config,
            model="model",
            query="test",
            documents=["doc1"],
            top_n=1,
        )

        assert result == [(0, 0.9)]

    async def test_rerank_retry_429(self, mock_llm_config: LLMConfig) -> None:
        """测试 rerank 429 重试"""
        mock_client = MagicMock()
        call_count = 0

        async def side_effect(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise HTTPStatusError("POST", "http://test", 429, "Rate limited")
            return {"results": [{"index": 0, "relevance_score": 0.9}]}

        mock_client.post_json = AsyncMock(side_effect=side_effect)

        result = await rerank(
            mock_client,
            cfg=mock_llm_config,
            model="model",
            query="test",
            documents=["doc1"],
            top_n=1,
        )

        assert result == [(0, 0.9)]
        assert call_count == 2

    async def test_rerank_general_exception_retry(
        self, mock_llm_config: LLMConfig
    ) -> None:
        """测试 rerank 一般异常重试"""
        mock_client = MagicMock()
        call_count = 0

        async def side_effect(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise ConnectionError("Network error")
            return {"results": [{"index": 0, "relevance_score": 0.9}]}

        mock_client.post_json = AsyncMock(side_effect=side_effect)

        result = await rerank(
            mock_client,
            cfg=mock_llm_config,
            model="model",
            query="test",
            documents=["doc1"],
            top_n=1,
        )

        assert result == [(0, 0.9)]
        assert call_count == 2


@pytest.mark.asyncio
class TestRankPapersCoverage:
    """rank_papers 额外测试以提高覆盖率"""

    async def test_rank_papers_non_int_index(
        self, mock_llm_config: LLMConfig, mock_papers: list[Paper]
    ) -> None:
        """测试非整数索引被跳过"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={"choices": [{"message": {"content": '["string", 0, 1]'}}]}
        )

        result, success = await rank_papers(
            mock_client,
            cfg=mock_llm_config,
            model="gpt-4",
            query="test",
            papers=mock_papers,
            limit=2,
        )

        assert success is True
        assert len(result) == 2

    async def test_rank_papers_out_of_range_index(
        self, mock_llm_config: LLMConfig, mock_papers: list[Paper]
    ) -> None:
        """测试越界索引被跳过"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={"choices": [{"message": {"content": '[0, 10, 1]'}}]}
        )

        result, success = await rank_papers(
            mock_client,
            cfg=mock_llm_config,
            model="gpt-4",
            query="test",
            papers=mock_papers,
            limit=2,
        )

        assert success is True
        assert len(result) == 2

    async def test_rank_papers_duplicate_index(
        self, mock_llm_config: LLMConfig, mock_papers: list[Paper]
    ) -> None:
        """测试重复索引被跳过"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={"choices": [{"message": {"content": '[0, 0, 1]'}}]}
        )

        result, success = await rank_papers(
            mock_client,
            cfg=mock_llm_config,
            model="gpt-4",
            query="test",
            papers=mock_papers,
            limit=2,
        )

        assert success is True
        assert len(result) == 2

    async def test_rank_papers_fill_remaining_slots(
        self, mock_llm_config: LLMConfig, mock_papers: list[Paper]
    ) -> None:
        """测试填充剩余位置"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={"choices": [{"message": {"content": '[2]'}}]}
        )

        result, success = await rank_papers(
            mock_client,
            cfg=mock_llm_config,
            model="gpt-4",
            query="test",
            papers=mock_papers,
            limit=3,
        )

        assert success is True
        assert len(result) == 3
        # First should be index 2, then filled with 0 and 1
        assert result[0].title == mock_papers[2].title

    async def test_rank_papers_no_valid_indices(
        self, mock_llm_config: LLMConfig, mock_papers: list[Paper]
    ) -> None:
        """测试没有有效索引时回退"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(
            return_value={"choices": [{"message": {"content": '[10, 20, 30]'}}]}
        )

        result, success = await rank_papers(
            mock_client,
            cfg=mock_llm_config,
            model="gpt-4",
            query="test",
            papers=mock_papers,
            limit=2,
        )

        assert success is False
        # Should fallback to default order
        assert len(result) == 2

    async def test_rank_papers_exception_fallback(
        self, mock_llm_config: LLMConfig, mock_papers: list[Paper]
    ) -> None:
        """测试异常时回退"""
        mock_client = MagicMock()
        mock_client.post_json = AsyncMock(side_effect=Exception("LLM Error"))

        result, success = await rank_papers(
            mock_client,
            cfg=mock_llm_config,
            model="gpt-4",
            query="test",
            papers=mock_papers,
            limit=2,
        )

        assert success is False
        # Should fallback to default order
        assert len(result) == 2
