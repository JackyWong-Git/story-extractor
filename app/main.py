"""Story Extractor - Feishu AI Bot."""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.routers import conversations, coze_webhook, feishu, messages, stories, users

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Validate Feishu and DeepSeek connectivity on startup."""
    import httpx
    from app.config import settings

    issues = []

    # Check Feishu
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
                json={
                    "app_id": settings.feishu_app_id,
                    "app_secret": settings.feishu_app_secret,
                },
            )
            data = resp.json()
            if data.get("code") != 0:
                issues.append(f"Feishu token failed: {data}")
    except Exception as e:
        issues.append(f"Feishu unreachable: {e}")

    # Check DeepSeek
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                f"{settings.deepseek_base_url}/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.deepseek_api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": settings.deepseek_model,
                    "messages": [{"role": "user", "content": "hi"}],
                    "max_tokens": 5,
                },
            )
            if resp.status_code != 200:
                issues.append(f"DeepSeek returned {resp.status_code}")
    except Exception as e:
        issues.append(f"DeepSeek unreachable: {e}")

    if issues:
        for issue in issues:
            logger.error("Startup check failed: %s", issue)
    else:
        logger.info("Startup checks passed: Feishu OK, DeepSeek OK")

    yield


app = FastAPI(
    title="Story Extractor",
    description="Feishu Bot for story extraction",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(coze_webhook.router)
app.include_router(conversations.router)
app.include_router(feishu.router)
app.include_router(messages.router)
app.include_router(stories.router)
app.include_router(users.router)

# Mount static files for web frontend
static_dir = os.path.join(os.path.dirname(__file__), "..", "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/")
async def root():
    index_path = os.path.join(os.path.dirname(__file__), "..", "static", "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "Web frontend not found"}


@app.get("/api/v1/health")
async def health():
    return {"status": "ok"}
