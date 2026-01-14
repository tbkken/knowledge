"""
BGE Embedding Service
提供文本向量化服务
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List
import numpy as np
from sentence_transformers import SentenceTransformer
import uvicorn
from contextlib import asynccontextmanager

# 全局模型变量
model = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    global model
    print("Loading BGE model...")
    # 使用 BGE-base-zh-v1.5 (较小，更快)
    # 如果需要更好的效果，可以使用 BAAI/bge-large-zh-v1.5
    model = SentenceTransformer('BAAI/bge-base-zh-v1.5')
    print("Model loaded successfully!")
    yield
    print("Shutting down...")

app = FastAPI(title="BGE Embedding Service", lifespan=lifespan)

class TextRequest(BaseModel):
    texts: List[str]
    normalize: bool = True

class EmbeddingResponse(BaseModel):
    embeddings: List[List[float]]
    dimension: int
    count: int

@app.get("/")
async def root():
    """健康检查"""
    return {
        "service": "BGE Embedding Service",
        "status": "running",
        "model": "BAAI/bge-base-zh-v1.5",
        "dimension": 768
    }

@app.post("/embed", response_model=EmbeddingResponse)
async def embed_texts(request: TextRequest):
    """
    将文本转换为向量
    """
    if not request.texts:
        raise HTTPException(status_code=400, detail="No texts provided")

    try:
        # 生成向量
        embeddings = model.encode(
            request.texts,
            normalize_embeddings=request.normalize,
            show_progress_bar=False
        )

        # 转换为列表
        embeddings_list = embeddings.tolist()

        return EmbeddingResponse(
            embeddings=embeddings_list,
            dimension=len(embeddings_list[0]),
            count=len(embeddings_list)
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Embedding failed: {str(e)}")

@app.post("/embed/query")
async def embed_query(text: str):
    """
    为查询文本生成向量（添加查询前缀以提高效果）
    """
    if not text:
        raise HTTPException(status_code=400, detail="No text provided")

    try:
        # BGE 模型建议为查询添加前缀
        query_text = f"为这个句子生成表示以用于检索相关文章：{text}"
        embedding = model.encode(query_text, normalize_embeddings=True)

        return {
            "embedding": embedding.tolist(),
            "dimension": len(embedding),
            "original_text": text
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Embedding failed: {str(e)}")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)
