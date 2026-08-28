"""
数据同步 API 路由
提供多数据源同步功能
"""
import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException

from ..models import SyncRequest, SyncResponse, DataSourcesResponse, DataSourceStatus
from ..dependencies import get_assistant, get_config

logger = logging.getLogger(__name__)

# 创建路由
sync_router = APIRouter()


@sync_router.post("/start", response_model=SyncResponse)
async def start_sync(
    request: SyncRequest,
    assistant=Depends(get_assistant)
):
    """
    启动数据同步

    从配置的数据源同步文档到向量数据库。

    **参数说明:**
    - **source**: 指定数据源（local_files/youdao），null 表示同步所有
    - **batch_size**: 批处理大小（1-1000）
    - **max_retries**: 最大重试次数（0-10）
    - **incremental**: 是否增量同步

    **返回:**
    - **total_documents**: 同步的文档总数
    - **total_errors**: 错误总数
    - **duration**: 耗时（秒）
    - **details**: 每个数据源的详细结果
    """
    try:
        logger.info(
            f"开始数据同步: source={request.source or 'all'}, "
            f"batch_size={request.batch_size}, "
            f"incremental={request.incremental}"
        )

        # 调用同步功能
        result = await assistant.sync_data(source=request.source)

        # 构造详细响应
        details = {}
        for source_name, source_result in result.get('details', {}).items():
            details[source_name] = {
                "success": source_result.get('success', False),
                "documents_synced": source_result.get('documents_synced', 0),
                "errors": source_result.get('errors', 0),
                "message": source_result.get('message', ''),
                "error": source_result.get('error')
            }

        response = SyncResponse(
            success=result['success'],
            total_documents=result.get('total_documents', 0),
            total_errors=result.get('total_errors', 0),
            duration=result.get('duration', 0.0),
            sources_synced=result.get('sources_synced', 0),
            details=details,
            timestamp=result.get('timestamp', '')
        )

        logger.info(
            f"同步完成: {result.get('total_documents', 0)} 个文档, "
            f"{result.get('total_errors', 0)} 个错误"
        )

        return response

    except Exception as e:
        logger.error(f"数据同步失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"数据同步失败: {str(e)}"
        )


@sync_router.get("/sources", response_model=DataSourcesResponse)
async def list_data_sources(assistant=Depends(get_assistant)):
    """
    获取所有数据源列表

    **返回:**
    - **sources**: 数据源列表，包含每个数据源的状态信息
    - **total**: 数据源总数
    """
    try:
        # 获取可用的数据源
        orchestrator = assistant.sync_orchestrator
        available_sources = orchestrator.get_available_sources()

        # 获取所有数据源的状态
        all_status = orchestrator.get_all_sources_status()

        # 构造响应
        sources_list = []
        for source_name in orchestrator.data_sources.keys():
            source = orchestrator.data_sources.get(source_name)
            if source:
                status_info = all_status.get(source_name, {})

                source_status = DataSourceStatus(
                    name=source_name,
                    available=source.is_available(),
                    last_sync_time=status_info.get('last_sync_time'),
                    total_documents=status_info.get('total_documents', 0),
                    errors=status_info.get('errors', 0),
                    config=status_info.get('config', {})
                )
                sources_list.append(source_status)

        return DataSourcesResponse(
            success=True,
            sources=sources_list,
            total=len(sources_list)
        )

    except Exception as e:
        logger.error(f"获取数据源列表失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"获取数据源列表失败: {str(e)}"
        )


@sync_router.get("/sources/{source_name}")
async def get_source_status(
    source_name: str,
    assistant=Depends(get_assistant)
):
    """
    获取指定数据源的状态

    **参数说明:**
    - **source_name**: 数据源名称

    **返回:**
    - 数据源的详细状态信息
    """
    try:
        orchestrator = assistant.sync_orchestrator

        # 检查数据源是否存在
        if source_name not in orchestrator.data_sources:
            raise HTTPException(
                status_code=404,
                detail=f"数据源不存在: {source_name}"
            )

        source = orchestrator.data_sources[source_name]

        # 获取状态
        status_info = orchestrator.get_source_status(source_name) or {}

        response = DataSourceStatus(
            name=source_name,
            available=source.is_available(),
            last_sync_time=status_info.get('last_sync_time'),
            total_documents=status_info.get('total_documents', 0),
            errors=status_info.get('errors', 0),
            config=status_info.get('config', {})
        )

        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取数据源状态失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"获取数据源状态失败: {str(e)}"
        )


@sync_router.post("/sources/{source_name}/sync")
async def sync_single_source(
    source_name: str,
    request: SyncRequest,
    assistant=Depends(get_assistant)
):
    """
    同步单个数据源

    **参数说明:**
    - **source_name**: 数据源名称
    - **batch_size**: 批处理大小
    - **max_retries**: 最大重试次数
    - **incremental**: 是否增量同步

    **返回:**
    - 同步结果详情
    """
    try:
        logger.info(f"开始同步数据源: {source_name}")

        # 强制指定数据源
        request.source = source_name

        # 调用同步
        result = await assistant.sync_data(source=source_name)

        # 提取单个数据源的结果
        source_result = result.get('details', {}).get(source_name, {})

        return {
            "success": source_result.get('success', False),
            "source": source_name,
            "documents_synced": source_result.get('documents_synced', 0),
            "errors": source_result.get('errors', 0),
            "message": source_result.get('message', ''),
            "error": source_result.get('error'),
            "duration": result.get('duration', 0.0),
            "timestamp": result.get('timestamp', '')
        }

    except Exception as e:
        logger.error(f"同步数据源失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"同步数据源失败: {str(e)}"
        )


@sync_router.get("/sources/{source_name}/config")
async def get_source_config(
    source_name: str,
    config=Depends(get_config)
):
    """
    获取数据源配置

    **参数说明:**
    - **source_name**: 数据源名称

    **返回:**
    - 数据源的配置信息
    """
    try:
        data_sources_config = config.get('data_sources', {})
        source_config = data_sources_config.get(source_name, {})

        if not source_config:
            raise HTTPException(
                status_code=404,
                detail=f"数据源配置不存在: {source_name}"
            )

        # 移除敏感信息
        safe_config = {k: v for k, v in source_config.items()
                      if not any(sensitive in k.lower()
                               for sensitive in ['password', 'token', 'secret', 'key'])}

        return {
            "success": True,
            "source": source_name,
            "config": safe_config
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取数据源配置失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"获取数据源配置失败: {str(e)}"
        )