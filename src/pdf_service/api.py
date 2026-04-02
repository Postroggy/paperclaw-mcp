"""PDF 服务 API 路由"""
from typing import Optional

from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel

router = APIRouter()

# 软导入 MarkdownToPDFService
service = None
try:
    from src.pdf_service.service import MarkdownToPDFService
    service = MarkdownToPDFService()
except ImportError:
    # WeasyPrint 不可用（开发环境）
    pass


class MarkdownToPDFRequest(BaseModel):
    """Markdown 转 PDF 请求"""
    content: str
    title: Optional[str] = "Document"
    agent_info: Optional[str] = None


class APIResponse(BaseModel):
    """API 响应格式"""
    data: Optional[dict] = None
    code: int
    msg: str


@router.post("/markdowntopdf/v1", response_model=APIResponse)
async def markdown_to_pdf(
    file: Optional[UploadFile] = File(None),
    content: Optional[str] = Form(None),
    title: Optional[str] = Form("Document"),
    agent_info: Optional[str] = Form(None),
):
    """
    Markdown 转 PDF 接口

    参数:
    - file: 上传的 markdown 文件（可选）
    - content: 直接传递的 markdown 内容（可选，与 file 二选一）
    - title: PDF 文档标题（可选，默认 "Document"）
    - agent_info: Agent 补充信息（可选，字符串）

    返回:
    - 成功: 返回 PDF 文件（application/pdf）
    - 失败: 返回 JSON 格式的错误信息 {data: null, code: 错误码, msg: 错误信息}
    """
    # 检查服务是否可用
    if service is None:
        return APIResponse(
            data=None,
            code=-1,
            msg="PDF 服务不可用，请确保在生产环境（Docker）中运行"
        )

    try:
        # 获取 markdown 内容
        markdown_content = None

        if file:
            # 校验文件格式
            if not service.is_markdown_file(file.filename or ""):
                return APIResponse(
                    data=None,
                    code=-1,
                    msg="文件格式错误，仅支持 .md 文件"
                )
            # 读取文件内容
            markdown_content = (await file.read()).decode('utf-8')
        elif content:
            # 直接使用传入的内容
            markdown_content = content
        else:
            return APIResponse(
                data=None,
                code=-1,
                msg="请提供 file 或 content 参数"
            )

        # 校验内容不为空
        if not markdown_content or not markdown_content.strip():
            return APIResponse(
                data=None,
                code=-1,
                msg="Markdown 内容不能为空"
            )

        # 转换为 PDF
        pdf_bytes = await service.convert_to_pdf(markdown_content, title, agent_info)

        # 返回 PDF 文件
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="{title}.pdf"'
            }
        )

    except Exception as e:
        # 返回错误信息
        return APIResponse(
            data=None,
            code=-1,
            msg=f"转换失败: {str(e)}"
        )
