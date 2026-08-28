"""
搜索 API 路由
提供向量相似度搜索功能
"""
import logging
import time
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException

from ..models import SearchRequest, SearchResponse
from ..dependencies import get_assistant

logger = logging.getLogger(__name__)

# 创建路由
search_router = APIRouter()


@search_router.post("/semantic", response_model=SearchResponse)
async def semantic_search(
    request: SearchRequest,
    assistant=Depends(get_assistant)
):
    """
    语义搜索

    使用向量相似度在文档中进行语义搜索，找到与查询最相关的文档。

    **参数说明:**
    - **query**: 查询文本
    - **top_k**: 返回结果数量（1-50）
    - **score_threshold**: 相似度阈值（0-1），低于此值的会被过滤
    - **source_filter**: 数据源过滤
    - **metadata_filter**: 元数据过滤条件

    **返回:**
    - **results**: 搜索结果列表
    - **total**: 结果数量
    - **search_time**: 搜索耗时（秒）
    """
    start_time = time.time()

    try:
        logger.info(
            f"语义搜索: query='{request.query}', top_k={request.top_k}, "
            f"threshold={request.score_threshold}"
        )

        # 执行搜索
        results = assistant.vector_store.search(
            query=request.query,
            top_k=request.top_k,
            score_threshold=request.score_threshold,
            source_filter=request.source_filter,
            metadata_filter=request.metadata_filter
        )

        # 计算搜索时间
        search_time = time.time() - start_time

        # 构造响应
        search_results = []
        for result in results:
            search_results.append({
                'id': result['id'],
                'content': result['content'],
                'metadata': result['metadata'],
                'score': result['score'],
                'title': result['metadata'].get('title', '')
            })

        logger.info(
            f"搜索完成: 返回 {len(search_results)} 个结果, "
            f"耗时 {search_time:.3f}秒"
        )

        return SearchResponse(
            success=True,
            query=request.query,
            results=search_results,
            total=len(search_results),
            search_time=search_time
        )

    except Exception as e:
        logger.error(f"语义搜索失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"语义搜索失败: {str(e)}"
        )


@search_router.post("/batch")
async def batch_search(
    queries: List[str],
    top_k: int = 5,
    score_threshold: float = 0.0,
    assistant=Depends(get_assistant)
):
    """
    批量语义搜索

    一次性执行多个查询的语义搜索。

    **参数说明:**
    - **queries**: 查询文本列表
    - **top_k**: 每个查询返回结果数量
    - **score_threshold**: 相似度阈值

    **返回:**
    - **results**: 每个查询的搜索结果
    - **total_queries**: 查询总数
    - **total_results**: 总结果数
    - **total_time**: 总耗时（秒）
    """
    import time

    start_time = time.time()
    results = []
    total_results = 0

    logger.info(f"批量语义搜索: {len(queries)} 个查询")

    for i, query in enumerate(queries, 1):
        try:
            logger.info(f"执行查询 {i}/{len(queries)}: '{query}'")

            search_results = assistant.vector_store.search(
                query=query,
                top_k=top_k,
                score_threshold=score_threshold
            )

            formatted_results = []
            for result in search_results:
                formatted_results.append({
                    'id': result['id'],
                    'content': result['content'],
                    'metadata': result['metadata'],
                    'score': result['score'],
                    'title': result['metadata'].get('title', '')
                })

            results.append({
                'query': query,
                'index': i,
                'results': formatted_results,
                'count': len(formatted_results)
            })

            total_results += len(formatted_results)

        except Exception as e:
            logger.error(f"查询 {i} 失败: {e}")
            results.append({
                'query': query,
                'index': i,
                'results': [],
                'count': 0,
                'error': str(e)
            })

    total_time = time.time() - start_time

    logger.info(
        f"批量搜索完成: {len(queries)} 个查询, "
        f"{total_results} 个结果, 耗时 {total_time:.3f}秒"
    )

    return {
        "success": True,
        "results": results,
        "summary": {
            "total_queries": len(queries),
            "total_results": total_results,
            "total_time": total_time,
            "avg_time_per_query": total_time / len(queries) if queries else 0
        }
    }


@search_router.get("/suggest")
async def get_search_suggestions(
    prefix: str,
    limit: int = 5,
    assistant=Depends(get_assistant)
):
    """
    搜索建议

    根据前缀提供搜索建议，用于自动完成功能。

    **参数说明:**
    - **prefix**: 查询前缀
    - **limit**: 建议数量限制

    **返回:**
    - **suggestions**: 建议列表
    - **prefix**: 查询前缀
    """
    try:
        logger.info(f"获取搜索建议: prefix='{prefix}', limit={limit}")

        # 这里可以实现更智能的建议逻辑
        # 简化实现：基于相似文档的标题生成建议
        if len(prefix) < 2:
            return {
                "success": True,
                "prefix": prefix,
                "suggestions": []
            }

        # 执行搜索获取相关文档
        results = assistant.vector_store.search(
            query=prefix,
            top_k=limit * 2,  # 获取更多结果用于生成建议
            score_threshold=0.1
        )

        # 提取标题作为建议
        suggestions = set()
        for result in results:
            title = result['metadata'].get('title', '')
            if title and prefix.lower() in title.lower():
                suggestions.add(title)

            # 从内容中提取可能的建议
            content_preview = result['content'][:100]
            if prefix.lower() in content_preview.lower():
                # 提取包含前缀的词组
                words = content_preview.split()
                for word in words:
                    if prefix.lower() in word.lower() and len(word) > 3:
                        suggestions.add(word)

        suggestions_list = list(suggestions)[:limit]

        return {
            "success": True,
            "prefix": prefix,
            "suggestions": suggestions_list,
            "count": len(suggestions_list)
        }

    except Exception as e:
        logger.error(f"获取搜索建议失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"获取搜索建议失败: {str(e)}"
        )


@search_router.post("/similar")
async def find_similar_documents(
    document_id: str,
    top_k: int = 5,
    score_threshold: float = 0.5,
    assistant=Depends(get_assistant)
):
    """
    查找相似文档

    基于已知文档ID查找相似文档。

    **参数说明:**
    - **document_id**: 参考文档ID
    - **top_k**: 返回结果数量
    - **score_threshold**: 相似度阈值

    **返回:**
    - **similar_documents**: 相似文档列表
    - **reference_document**: 参考文档信息
    """
    try:
        logger.info(f"查找相似文档: reference_id={document_id}")

        # 由于 Qdrant 的限制，这里提供简化实现
        # 实际应用中可以使用 recall 方法或其他方法

        return {
            "success": False,
            "message": "此功能需要额外实现，请使用语义搜索接口",
            "reference_document_id": document_id,
            "suggestion": f"使用 /search/semantic 接口，传入与文档 {document_id} 相似的查询"
        }

    except Exception as e:
        logger.error(f"查找相似文档失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"查找相似文档失败: {str(e)}"
        )


@search_router.get("/stats")
async def get_search_stats(assistant=Depends(get_assistant)):
    """
    获取搜索统计信息

    **返回:**
    - **total_documents**: 总文档数
    - **vector_size**: 向量维度
    - **distance_metric**: 距离度量
    - **collection_status**: 集合状态
    """
    try:
        logger.info("获取搜索统计信息")

        stats = assistant.get_vector_store_stats()

        return {
            "success": True,
            "stats": stats,
            "message": "搜索统计信息获取成功"
        }

    except Exception as e:
        logger.error(f"获取搜索统计失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"获取搜索统计失败: {str(e)}"
        )