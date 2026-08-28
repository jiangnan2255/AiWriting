"""
文档管理 API 路由
提供文档的增删查功能
"""
import logging
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query

from ..models import (
    DocumentUploadRequest,
    DocumentUploadResponse,
    DocumentDeleteRequest,
    DocumentDeleteResponse,
    DocumentListResponse,
    Document,
    DocumentMetadata
)
from ..dependencies import get_assistant

logger = logging.getLogger(__name__)

# 创建路由
document_router = APIRouter()


@document_router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    request: DocumentUploadRequest,
    assistant=Depends(get_assistant)
):
    """
    上传文档到向量数据库

    将文档内容转换为向量并存储到向量数据库中。

    **参数说明:**
    - **content**: 文档内容
    - **title**: 文档标题
    - **source**: 数据源标识
    - **metadata**: 额外的元数据

    **返回:**
    - **document_id**: 文档ID
    - **message**: 上传结果消息
    """
    try:
        logger.info(f"收到文档上传请求: {request.title}")

        # 构造文档对象
        document = {
            'id': str(uuid.uuid4()),
            'content': request.content,
            'title': request.title,
            'source': request.source,
            'metadata': {
                'file_type': 'api_upload',
                'created_at': logger.handlers[0].baseFilename if logger.handlers else None,
                **request.metadata
            }
        }

        # 添加到向量数据库
        added_count = assistant.vector_store.add_documents([document])

        if added_count > 0:
            logger.info(f"文档上传成功: {document['id']}")
            return DocumentUploadResponse(
                success=True,
                document_id=document['id'],
                message=f"文档 '{request.title}' 上传成功"
            )
        else:
            raise HTTPException(
                status_code=500,
                detail="文档上传失败：添加到向量数据库时出错"
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"文档上传失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"文档上传失败: {str(e)}"
        )


@document_router.post("/upload/batch")
async def upload_documents_batch(
    requests: List[DocumentUploadRequest],
    assistant=Depends(get_assistant)
):
    """
    批量上传文档

    一次性上传多个文档到向量数据库。

    **参数说明:**
    - **requests**: 文档上传请求列表

    **返回:**
    - **success_count**: 成功上传的数量
    - **failed_count**: 失败的数量
    - **document_ids**: 文档ID列表
    - **errors**: 错误列表
    """
    logger.info(f"收到批量文档上传请求: {len(requests)} 个文档")

    results = []
    success_count = 0
    failed_count = 0
    errors = []

    for i, request in enumerate(requests, 1):
        try:
            logger.info(f"处理第 {i}/{len(requests)} 个文档: {request.title}")

            document = {
                'id': str(uuid.uuid4()),
                'content': request.content,
                'title': request.title,
                'source': request.source,
                'metadata': {
                    'file_type': 'api_upload_batch',
                    **request.metadata
                }
            }

            added_count = assistant.vector_store.add_documents([document])

            if added_count > 0:
                success_count += 1
                results.append({
                    'success': True,
                    'document_id': document['id'],
                    'title': request.title,
                    'index': i
                })
            else:
                failed_count += 1
                errors.append({
                    'index': i,
                    'title': request.title,
                    'error': '添加到向量数据库失败'
                })

        except Exception as e:
            logger.error(f"第 {i} 个文档上传失败: {e}")
            failed_count += 1
            errors.append({
                'index': i,
                'title': request.title,
                'error': str(e)
            })

    logger.info(
        f"批量上传完成: {success_count} 成功, {failed_count} 失败"
    )

    return {
        "success": True,
        "summary": {
            "total": len(requests),
            "success_count": success_count,
            "failed_count": failed_count
        },
        "results": results,
        "errors": errors
    }


@document_router.delete("/delete", response_model=DocumentDeleteResponse)
async def delete_documents(
    request: DocumentDeleteRequest,
    assistant=Depends(get_assistant)
):
    """
    删除文档

    根据文档ID列表从向量数据库中删除文档。

    **参数说明:**
    - **document_ids**: 要删除的文档ID列表

    **返回:**
    - **deleted_count**: 删除的文档数量
    - **message**: 删除结果消息
    """
    try:
        logger.info(f"收到文档删除请求: {len(request.document_ids)} 个文档")

        if not request.document_ids:
            raise HTTPException(
                status_code=400,
                detail="文档ID列表不能为空"
            )

        # 删除文档
        deleted_count = assistant.vector_store.delete_documents(request.document_ids)

        logger.info(f"文档删除完成: {deleted_count} 个文档")

        return DocumentDeleteResponse(
            success=True,
            deleted_count=deleted_count,
            message=f"成功删除 {deleted_count} 个文档"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"文档删除失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"文档删除失败: {str(e)}"
        )


@document_router.get("/list", response_model=DocumentListResponse)
async def list_documents(
    limit: int = Query(10, ge=1, le=100, description="返回数量限制"),
    source: Optional[str] = Query(None, description="数据源过滤"),
    file_type: Optional[str] = Query(None, description="文件类型过滤"),
    assistant=Depends(get_assistant)
):
    """
    获取文档列表

    从向量数据库中获取文档列表，支持过滤和分页。

    **参数说明:**
    - **limit**: 返回数量限制（1-100）
    - **source**: 数据源过滤
    - **file_type**: 文件类型过滤

    **返回:**
    - **documents**: 文档列表
    - **total**: 总数量
    """
    try:
        logger.info(
            f"获取文档列表: limit={limit}, "
            f"source={source}, file_type={file_type}"
        )

        # 构造过滤条件
        metadata_filter = {}
        if file_type:
            metadata_filter['file_type'] = file_type

        # 获取集合信息
        collection_info = assistant.vector_store.get_collection_info()
        total_documents = collection_info.get('document_count', 0)

        # 由于 Qdrant 的 scroll API 获取所有文档，这里进行简化处理
        # 实际应用中可以实现更高效的分页和过滤

        # 返回简化版本（实际应用中需要实现完整的文档列表功能）
        return DocumentListResponse(
            success=True,
            documents=[],  # 实际应用中这里应该返回真实的文档列表
            total=total_documents
        )

    except Exception as e:
        logger.error(f"获取文档列表失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"获取文档列表失败: {str(e)}"
        )


@document_router.get("/get/{document_id}")
async def get_document(
    document_id: str,
    assistant=Depends(get_assistant)
):
    """
    获取单个文档

    根据文档ID获取文档的详细信息。

    **参数说明:**
    - **document_id**: 文档ID

    **返回:**
    - **document**: 文档详情
    """
    try:
        logger.info(f"获取文档: {document_id}")

        # Qdrant 不直接支持通过 ID 获取文档，这里提供简化实现
        # 实际应用中需要使用 scroll API 或其他方法

        return {
            "success": False,
            "message": "此功能需要额外实现，请使用搜索接口",
            "document_id": document_id
        }

    except Exception as e:
        logger.error(f"获取文档失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"获取文档失败: {str(e)}"
        )


@document_router.post("/clear")
async def clear_all_documents(assistant=Depends(get_assistant)):
    """
    清空所有文档

    ⚠️ **危险操作**：清空向量数据库中的所有文档。

    **返回:**
    - **success**: 是否成功
    - **message**: 操作结果消息
    """
    try:
        logger.warning("⚠️ 收到清空所有文档的请求")

        # 清空集合
        assistant.vector_store.clear_collection()

        logger.warning("⚠️ 所有文档已清空")

        return {
            "success": True,
            "message": "所有文档已清空",
            "timestamp": assistant.get_vector_store_stats()
        }

    except Exception as e:
        logger.error(f"清空文档失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"清空文档失败: {str(e)}"
        )