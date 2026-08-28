"""
系统管理 API 路由
提供系统状态、配置管理等功能
"""
import logging
import platform
import psutil
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException

from ..models import SystemStatsResponse, ConfigUpdateRequest, CollectionManagementRequest
from ..dependencies import get_assistant, get_config

logger = logging.getLogger(__name__)

# 创建路由
system_router = APIRouter()


@system_router.get("/stats", response_model=SystemStatsResponse)
async def get_system_stats(assistant=Depends(get_assistant)):
    """
    获取系统统计信息

    返回系统的详细统计信息，包括向量数据库状态、数据源状态等。

    **返回:**
    - **stats**: 系统统计信息
        - **collection_name**: 向量数据库集合名称
        - **document_count**: 文档数量
        - **vector_size**: 向量维度
        - **distance**: 距离度量方式
        - **status**: 集合状态
        - **available_data_sources**: 可用数据源列表
        - **data_sources_status**: 数据源状态详情
    """
    try:
        logger.info("获取系统统计信息")

        # 获取向量存储统计
        vector_stats = assistant.get_vector_store_stats()

        # 获取数据源状态
        orchestrator = assistant.sync_orchestrator
        available_sources = orchestrator.get_available_sources()
        all_status = orchestrator.get_all_sources_status()

        # 构造完整响应
        stats = {
            "collection_name": vector_stats.get('name', 'unknown'),
            "document_count": vector_stats.get('document_count', 0),
            "vector_size": vector_stats.get('vector_size', 0),
            "distance": vector_stats.get('distance', 'unknown'),
            "status": vector_stats.get('status', 'unknown'),
            "available_data_sources": available_sources,
            "data_sources_status": all_status
        }

        logger.info(
            f"系统统计: {stats['document_count']} 个文档, "
            f"{len(available_sources)} 个可用数据源"
        )

        return SystemStatsResponse(
            success=True,
            stats=stats
        )

    except Exception as e:
        logger.error(f"获取系统统计失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"获取系统统计失败: {str(e)}"
        )


@system_router.get("/health")
async def health_check(assistant=Depends(get_assistant)):
    """
    健康检查

    检查系统各组件的健康状态。

    **返回:**
    - **status**: 整体状态（healthy/unhealthy）
    - **components**: 各组件状态
    - **timestamp**: 检查时间
    """
    try:
        logger.info("执行健康检查")

        components = {
            "vector_store": {"status": "unknown", "message": ""},
            "embeddings": {"status": "unknown", "message": ""},
            "llm": {"status": "unknown", "message": ""},
            "sync_orchestrator": {"status": "unknown", "message": ""}
        }

        # 检查向量存储
        try:
            vector_stats = assistant.get_vector_store_stats()
            components["vector_store"] = {
                "status": "healthy",
                "message": f"集合 {vector_stats.get('name')} 正常",
                "document_count": vector_stats.get('document_count', 0)
            }
        except Exception as e:
            components["vector_store"] = {
                "status": "unhealthy",
                "message": str(e)
            }

        # 检查嵌入模型
        try:
            test_embedding = assistant.embeddings.embed_query("test")
            components["embeddings"] = {
                "status": "healthy",
                "message": f"模型正常，向量维度: {len(test_embedding)}",
                "model_name": assistant.embeddings.model_name
            }
        except Exception as e:
            components["embeddings"] = {
                "status": "unhealthy",
                "message": str(e)
            }

        # 检查 LLM
        try:
            components["llm"] = {
                "status": "healthy",
                "message": "LLM 模型正常",
                "temperature": assistant.llm.temperature
            }
        except Exception as e:
            components["llm"] = {
                "status": "unhealthy",
                "message": str(e)
            }

        # 检查同步编排器
        try:
            available_sources = assistant.sync_orchestrator.get_available_sources()
            components["sync_orchestrator"] = {
                "status": "healthy",
                "message": f"编排器正常，{len(available_sources)} 个可用数据源",
                "available_sources": available_sources
            }
        except Exception as e:
            components["sync_orchestrator"] = {
                "status": "unhealthy",
                "message": str(e)
            }

        # 计算整体状态
        all_healthy = all(
            component["status"] == "healthy"
            for component in components.values()
        )

        overall_status = "healthy" if all_healthy else "degraded"

        logger.info(f"健康检查完成: {overall_status}")

        return {
            "status": overall_status,
            "components": components,
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"健康检查失败: {e}", exc_info=True)
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }


@system_router.get("/info")
async def get_system_info():
    """
    获取系统信息

    返回系统硬件和软件信息。

    **返回:**
    - **system**: 系统信息
    - **python**: Python 信息
    - **hardware**: 硬件信息
    - **memory**: 内存使用情况
    """
    try:
        logger.info("获取系统信息")

        system_info = {
            "system": {
                "platform": platform.system(),
                "platform_release": platform.release(),
                "platform_version": platform.version(),
                "architecture": platform.machine(),
                "hostname": platform.node(),
                "processor": platform.processor()
            },
            "python": {
                "version": platform.python_version(),
                "implementation": platform.python_implementation(),
                "compiler": platform.python_compiler()
            },
            "hardware": {
                "cpu_count": psutil.cpu_count(),
                "cpu_freq": psutil.cpu_freq()._asdict() if psutil.cpu_freq() else None,
            },
            "memory": {
                "total": psutil.virtual_memory().total,
                "available": psutil.virtual_memory().available,
                "percent": psutil.virtual_memory().percent,
                "used": psutil.virtual_memory().used
            }
        }

        return {
            "success": True,
            "info": system_info,
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"获取系统信息失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"获取系统信息失败: {str(e)}"
        )


@system_router.get("/config")
async def get_system_config(config=Depends(get_config)):
    """
    获取系统配置

    **返回:**
    - **config**: 系统配置（敏感信息已脱敏）
    """
    try:
        logger.info("获取系统配置")

        # 脱敏处理：移除敏感信息
        safe_config = {}
        for section, section_config in config.items():
            if section.lower() in ['password', 'secret', 'token', 'key']:
                continue

            safe_section = {}
            for key, value in section_config.items():
                # 脱敏敏感字段
                if any(sensitive in key.lower()
                      for sensitive in ['password', 'token', 'secret', 'key', 'api']):
                    safe_section[key] = "***HIDDEN***"
                else:
                    safe_section[key] = value

            safe_config[section] = safe_section

        return {
            "success": True,
            "config": safe_config,
            "message": "配置已获取，敏感信息已脱敏"
        }

    except Exception as e:
        logger.error(f"获取系统配置失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"获取系统配置失败: {str(e)}"
        )


@system_router.post("/collection/manage")
async def manage_collection(
    request: CollectionManagementRequest,
    assistant=Depends(get_assistant)
):
    """
    管理向量数据库集合

    ⚠️ **危险操作**：支持清空、重建或删除集合。

    **参数说明:**
    - **action**: 操作类型（clear/recreate/delete）
    - **confirm**: 确认操作（必须为 true）

    **返回:**
    - **action**: 执行的操作
    - **message**: 操作结果消息
    """
    try:
        if not request.confirm:
            raise HTTPException(
                status_code=400,
                detail="危险操作需要确认，请设置 confirm=true"
            )

        logger.warning(f"⚠️ 收到集合管理请求: {request.action}")

        message = ""

        if request.action == "clear":
            assistant.vector_store.clear_collection()
            message = "集合已清空"
        elif request.action == "recreate":
            assistant.vector_store.delete_collection()
            # 重新初始化
            assistant.vector_store._init_collection(recreate=True)
            message = "集合已重建"
        elif request.action == "delete":
            assistant.vector_store.delete_collection()
            message = "集合已删除"
        else:
            raise HTTPException(
                status_code=400,
                detail=f"不支持的操作: {request.action}"
            )

        logger.warning(f"⚠️ 集合管理操作完成: {request.action}")

        return {
            "success": True,
            "action": request.action,
            "message": message,
            "timestamp": datetime.now().isoformat()
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"集合管理失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"集合管理失败: {str(e)}"
        )


@system_router.post("/restart")
async def restart_service():
    """
    重启服务

    ⚠️ **危险操作**：重启 API 服务。

    **返回:**
    - **message**: 操作结果消息
    """
    try:
        logger.warning("⚠️ 收到服务重启请求")

        # 实际应用中这里可以触发服务重启逻辑
        # 简化实现：返回成功消息

        return {
            "success": True,
            "message": "服务重启请求已接收",
            "note": "实际重启需要由进程管理器（如 systemd、supervisor）处理"
        }

    except Exception as e:
        logger.error(f"服务重启失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"服务重启失败: {str(e)}"
        )