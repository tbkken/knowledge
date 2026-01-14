"""
FastAPI应用 - 感知输入模块API
"""
import logging
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from ..models import PerceptionRequest, PerceptionResponse
from ..core import Config, PerceptionPipeline

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 全局变量
pipeline: PerceptionPipeline = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    global pipeline

    # 启动时初始化
    logger.info("Initializing Perception Pipeline...")
    config = Config()
    pipeline = PerceptionPipeline(config)
    logger.info("Perception Pipeline initialized successfully")

    yield

    # 关闭时清理
    logger.info("Shutting down Perception Pipeline...")
    pipeline.close()
    logger.info("Perception Pipeline closed")


# 创建FastAPI应用
app = FastAPI(
    title="AI中台能力 - 感知输入模块",
    description="将用户的自然语言输入转换为明确、无歧义、结构化的场景执行请求",
    version="1.0.0",
    lifespan=lifespan
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """根路径"""
    return {
        "service": "Perception Module",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy"}


@app.post("/api/v1/perception/process", response_model=PerceptionResponse)
async def process_perception(request: PerceptionRequest):
    """
    处理感知输入请求

    Args:
        request: 感知请求

    Returns:
        感知响应
    """
    try:
        logger.info(f"Processing request: {request.request_id}")

        # 调用Pipeline处理
        response = pipeline.process(request)

        logger.info(f"Request processed: {request.request_id}, status: {response.status}")
        return response

    except Exception as e:
        logger.error(f"Failed to process request: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal Server Error",
            "message": str(exc)
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
