"""MVP 文章生成与修改接口。"""
import logging
import time

from fastapi import APIRouter, Depends, HTTPException

from ..dependencies import get_assistant
from ..models import (
    ArticleGenerateRequest,
    ArticleGenerateResponse,
    ArticleRevisionRequest,
    ArticleRevisionResponse,
)

logger = logging.getLogger(__name__)
article_router = APIRouter()


@article_router.post("/generate", response_model=ArticleGenerateResponse)
async def generate_article(
    request: ArticleGenerateRequest,
    assistant=Depends(get_assistant),
):
    """基于本地知识库生成一篇带来源的文章。"""
    started_at = time.time()
    result = await assistant.write_article(
        topic=request.topic,
        doc_type=request.article_type,
        user_requirements=request.requirements,
        use_knowledge=request.use_knowledge,
    )

    processing_time = time.time() - started_at
    if not result.get("success"):
        logger.error("文章生成失败: %s", result.get("error"))
        raise HTTPException(
            status_code=500,
            detail=result.get("error") or "文章生成失败",
        )

    sources = result.get("sources", [])
    warnings = ["本文包含 AI 生成内容，发布时请遵守目标平台的标识要求。"]
    if request.use_knowledge and not sources:
        warnings.append("本次未命中本地资料，请人工核验文章中的事实和数据。")

    return ArticleGenerateResponse(
        success=True,
        topic=request.topic,
        article_type=request.article_type,
        article=result.get("final_content"),
        outline=result.get("outline", []),
        sources=sources,
        metadata=result.get("metadata", {}),
        warnings=warnings,
        processing_time=processing_time,
    )


@article_router.post("/revise", response_model=ArticleRevisionResponse)
async def revise_article(
    request: ArticleRevisionRequest,
    assistant=Depends(get_assistant),
):
    """根据反馈修改文章，并尽量保持知识库事实不变。"""
    started_at = time.time()
    result = await assistant.revise_article(
        content=request.content,
        instruction=request.instruction,
        topic=request.topic,
        use_knowledge=request.use_knowledge,
        preserve_facts=request.preserve_facts,
    )

    processing_time = time.time() - started_at
    if not result.get("success"):
        logger.error("文章修改失败: %s", result.get("error"))
        raise HTTPException(
            status_code=500,
            detail=result.get("error") or "文章修改失败",
        )

    warnings = ["修改结果仍需作者最终审核后再发布。"]
    if request.use_knowledge and not result.get("sources"):
        warnings.append("修改时未命中本地资料，事实保持仅基于原文。")

    return ArticleRevisionResponse(
        success=True,
        article=result.get("article"),
        sources=result.get("sources", []),
        warnings=warnings,
        processing_time=processing_time,
    )
