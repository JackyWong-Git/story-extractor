"""Coze webhook — receive stories from Coze bot and sync to Feishu Bitable."""

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.config import settings
from app.services.feishu_client import feishu_client

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/coze", tags=["coze"])


# ── Request schemas ──────────────────────────────────

class StoryPayload(BaseModel):
    """Payload sent by Coze workflow when a story is done."""
    name: str = ""             # 姓名
    department: str = ""       # 部门
    story_title: str = ""      # 故事标题
    story_text: str = ""       # 故事正文
    generated_at: str = ""     # 生成时间 (ISO 8601 or empty = now)


class InitResponse(BaseModel):
    app_token: str
    table_id: str
    view_url: str


class StoryResponse(BaseModel):
    status: str                # "ok"
    record_id: str
    view_url: str


# ── Endpoints ────────────────────────────────────────

@router.post("/init-bitable", response_model=InitResponse)
async def init_bitable():
    """Initialise (or return existing) Feishu Bitable for story collection.

    Call this once manually or from Coze to set up the table.
    Saves ``app_token`` and ``table_id`` into runtime settings so subsequent
    story writes go straight to the right table.
    """
    try:
        info = await feishu_client.ensure_story_bitable()
    except Exception as exc:
        logger.exception("Failed to init Bitable")
        raise HTTPException(status_code=500, detail=str(exc))

    # Persist to settings so env vars can pick them up next restart
    settings.bitable_app_token = info["app_token"]
    settings.bitable_table_id = info["table_id"]

    return InitResponse(**info)


@router.post("/story", response_model=StoryResponse)
async def receive_story(payload: StoryPayload):
    """Receive a completed story from Coze and write it into the Feishu Bitable.

    Coze workflow should POST here with the story fields.
    """
    app_token = settings.bitable_app_token
    table_id = settings.bitable_table_id

    if not app_token or not table_id:
        # Try auto-init if not yet configured
        try:
            info = await feishu_client.ensure_story_bitable()
            settings.bitable_app_token = info["app_token"]
            settings.bitable_table_id = info["table_id"]
            app_token = info["app_token"]
            table_id = info["table_id"]
        except Exception as exc:
            logger.exception("Auto-init Bitable failed")
            raise HTTPException(
                status_code=500,
                detail="Bitable not initialised. Call /api/v1/coze/init-bitable first, "
                       "or set BITABLE_APP_TOKEN + BITABLE_TABLE_ID in env.",
            )

    # Normalize date — Feishu Bitable Date field expects Unix ms timestamp
    gen_time = payload.generated_at
    if gen_time:
        try:
            # Accept ISO string like "2026-06-10" or "2026-06-10T18:00:00"
            dt = datetime.fromisoformat(gen_time)
        except ValueError:
            dt = datetime.now(timezone.utc)
    else:
        dt = datetime.now(timezone.utc)
    # Convert to Unix timestamp in milliseconds
    feishu_date = int(dt.timestamp() * 1000)

    fields = {
        "姓名": payload.name or "",
        "部门": payload.department or "",
        "故事标题": payload.story_title or "",
        "故事正文": payload.story_text or "",
        "生成时间": feishu_date,
    }

    try:
        record = await feishu_client.add_record(app_token, table_id, fields)
    except Exception as exc:
        logger.exception("Failed to add Bitable record")
        raise HTTPException(status_code=500, detail=str(exc))

    view_url = f"https://bytedance.feishu.cn/base/{app_token}?table={table_id}"

    return StoryResponse(
        status="ok",
        record_id=record.get("record_id", ""),
        view_url=view_url,
    )
