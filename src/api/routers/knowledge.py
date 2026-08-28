"""MVP 本地知识库接口。"""
import logging

from fastapi import APIRouter, Depends, HTTPException, Query

from ..dependencies import get_assistant
from ..models import (
    KnowledgeDeleteResponse,
    KnowledgeDocumentListResponse,
    KnowledgeSyncResponse,
)

logger = logging.getLogger(__name__)
knowledge_router = APIRouter()


@knowledge_router.post("/sync", response_model=KnowledgeSyncResponse)
async def sync_local_knowledge(assistant=Depends(get_assistant)):
    """扫描配置中的本地资料目录并更新向量索引。"""
    try:
        result = await assistant.sync_orchestrator.sync(source="local_files")
        synced = result.get("total_documents", 0)
        failed = result.get("total_errors", 0)
        return KnowledgeSyncResponse(
            success=result.get("success", False),
            added_or_updated=synced,
            failed=failed,
            duration=result.get("duration", 0.0),
            message=f"本地知识库同步完成：{synced} 个文档已建立索引，{failed} 个错误",
        )
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        logger.error("同步本地知识库失败: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=f"知识库同步失败: {exc}") from exc


@knowledge_router.get("/documents", response_model=KnowledgeDocumentListResponse)
async def list_knowledge_documents(
    limit: int = Query(100, ge=1, le=500),
    assistant=Depends(get_assistant),
):
    """查看已经建立索引的本地资料。"""
    documents = assistant.vector_store.list_documents(
        limit=limit,
        source_filter="local_files",
    )
    return KnowledgeDocumentListResponse(
        success=True,
        documents=documents,
        total=len(documents),
    )


@knowledge_router.delete(
    "/documents/{document_id}",
    response_model=KnowledgeDeleteResponse,
)
async def delete_knowledge_document(
    document_id: str,
    assistant=Depends(get_assistant),
):
    """从索引中删除一个文档；不会删除磁盘上的原文件。"""
    deleted = assistant.vector_store.delete_documents([document_id])
    if deleted == 0:
        raise HTTPException(status_code=404, detail="知识库文档不存在")
    return KnowledgeDeleteResponse(
        success=True,
        document_id=document_id,
        message="文档已从知识库索引中删除，本地原文件未被删除",
    )
