"""
FastAPI 主应用入口
提供文章写作助手的 REST API 接口
"""
import logging
import uvicorn
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from .routers import (
    article_router,
    knowledge_router,
)
from .models import ErrorResponse, HealthResponse
from .dependencies import set_app_state
import src.config as config_module
from src.main import ArticleWritingAssistant

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 全局应用状态
app_state = {
    'assistant': None,
    'config': None,
    'initialization_error': None,
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化
    logger.info("=" * 60)
    logger.info("🚀 文章写作助手 API 服务启动中...")
    logger.info("=" * 60)

    try:
        # 加载配置
        config = config_module.load_config()
        app_state['config'] = config

        # 初始化助手
        assistant = ArticleWritingAssistant()
        if assistant.initialize_components():
            app_state['assistant'] = assistant

            # 设置全局依赖状态
            set_app_state(assistant=assistant, config=config)

            logger.info("✅ 所有组件初始化完成")
        else:
            initialization_error = (
                assistant.initialization_error or "未知初始化错误"
            )
            app_state['initialization_error'] = initialization_error
            logger.error(
                "❌ 组件初始化失败，API 将以降级模式启动: %s",
                initialization_error,
            )

        logger.info(f"配置加载成功: {config.get('app', {}).get('name', 'AI Writing Assistant')}")

        logger.info("=" * 60)
        logger.info("✅ API 服务启动完成！")
        logger.info("=" * 60)

    except Exception as e:
        # 配置加载等意外异常也不应让健康检查端点完全不可用。
        app_state['initialization_error'] = str(e)
        logger.exception("初始化异常，API 将以降级模式启动")

    yield

    # 关闭时清理
    logger.info("🛑 服务正在关闭...")
    # 这里可以添加清理逻辑
    logger.info("✅ 服务已关闭")


# 创建 FastAPI 应用
app = FastAPI(
    title="本地知识写作助手 API",
    description="把本地资料转化为有来源、可修改的文章",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 异常处理器
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """HTTP 异常处理"""
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            error=exc.detail,
            status_code=exc.status_code
        ).model_dump()
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """请求验证异常处理"""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=ErrorResponse(
            error="请求参数验证失败",
            details=str(exc.errors()),
            status_code=422
        ).model_dump()
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """通用异常处理"""
    logger.error(f"未处理的异常: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=ErrorResponse(
            error="服务器内部错误",
            details=str(exc),
            status_code=500
        ).model_dump()
    )


# 健康检查
@app.get("/health", response_model=HealthResponse)
async def health_check():
    """健康检查接口"""
    assistant = app_state.get('assistant')
    assistant_status = "ready" if assistant else "not_initialized"
    initialization_error = app_state.get('initialization_error')
    message = f"API 服务正常，助手状态: {assistant_status}"
    if initialization_error:
        message += f"；初始化错误: {initialization_error}"

    return HealthResponse(
        status="healthy" if assistant else "degraded",
        message=message,
        version="0.1.0"
    )


# 注册路由
app.include_router(
    article_router,
    prefix="/api/v1/articles",
    tags=["文章写作"]
)

app.include_router(
    knowledge_router,
    prefix="/api/v1/knowledge",
    tags=["本地知识库"]
)


if __name__ == "__main__":
    uvicorn.run(
        "src.api.app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,  # 开发模式自动重载
        log_level="info"
    )
