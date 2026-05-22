"""Feishu bot event subscription router."""

import json
import logging

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session, get_db
from app.models.conversation import Conversation, Message
from app.models.user import User
from app.schemas.feishu import FeishuEvent
from app.services.deepseek_client import deepseek_client
from app.services.feishu_client import feishu_client
from app.services.prompt_engine import build_system_prompt
from app.services.state_machine import Stage, is_valid_transition, resolve_stage
from app.utils.stage_parser import extract_stage, strip_tags

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/feishu", tags=["feishu"])


async def _get_or_create_user(db: AsyncSession, feishu_open_id: str) -> User:
    result = await db.execute(
        select(User).where(User.feishu_open_id == feishu_open_id)
    )
    user = result.scalar_one_or_none()
    if user is None:
        user = User(feishu_open_id=feishu_open_id)
        db.add(user)
        await db.commit()
        await db.refresh(user)
    return user


async def _get_active_conversation(db: AsyncSession, user_id) -> Conversation | None:
    result = await db.execute(
        select(Conversation)
        .where(Conversation.user_id == user_id, Conversation.status == "active")
        .order_by(Conversation.updated_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def _load_messages(db: AsyncSession, conversation_id) -> list[dict[str, str]]:
    result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at)
    )
    messages = result.scalars().all()
    max_msgs = 60
    if len(messages) > max_msgs:
        messages = messages[-max_msgs:]
    return [{"role": m.role, "content": m.content} for m in messages]


async def _capture_user_info(db: AsyncSession, user: User, conversation_id) -> None:
    """Use LLM to extract user name/department/position from ONBOARDING messages."""
    result = await db.execute(
        select(Message)
        .where(
            Message.conversation_id == conversation_id,
            Message.role == "user",
        )
        .order_by(Message.created_at)
    )
    user_messages = [m.content for m in result.scalars().all()]
    if len(user_messages) < 2:
        return

    conversation_text = "\n".join(f"员工: {msg}" for msg in user_messages)

    extraction_prompt = (
        "从以下对话中提取员工的基本信息。只输出 JSON，不要其他内容。\n\n"
        f"{conversation_text}\n\n"
        '输出格式：{"name": "称呼", "department": "部门", "position": "岗位"}\n'
        "如果某项信息未提及，该字段留空字符串。"
    )

    try:
        raw = await deepseek_client.chat(
            messages=[{"role": "user", "content": extraction_prompt}],
            temperature=0.1,
            max_tokens=256,
        )
        raw = (
            raw.strip()
            .removeprefix("```json")
            .removeprefix("```")
            .removesuffix("```")
            .strip()
        )
        info = json.loads(raw)
    except Exception:
        logger.exception("Failed to parse user info via LLM")
        return

    if info.get("name") and not user.name:
        user.name = str(info["name"])[:64]
    if info.get("department") and not user.department:
        user.department = str(info["department"])[:128]
    if info.get("position") and not user.position:
        user.position = str(info["position"])[:128]

    await db.commit()
    await db.refresh(user)


async def _process_and_reply(
    conversation_id: str,
    feishu_message_id: str,
    feishu_open_id: str,
) -> None:
    """Background task: call LLM, store response, and reply via Feishu API."""
    from uuid import UUID

    async with async_session() as db:
        try:
            cid = UUID(conversation_id)

            # 1. Load conversation and user
            result = await db.execute(
                select(Conversation).where(Conversation.id == cid)
            )
            conv = result.scalar_one_or_none()
            if conv is None:
                logger.error("Conversation %s not found", conversation_id)
                return

            result = await db.execute(select(User).where(User.id == conv.user_id))
            user = result.scalar_one_or_none()
            if user is None:
                logger.error("User not found for conversation %s", conversation_id)
                return

            current_stage = resolve_stage(conv.current_stage) or Stage.ONBOARDING

            # 2. Build system prompt and load history
            user_info = {
                "name": user.name or "未知",
                "department": user.department or "未知",
                "position": user.position or "未知",
            }
            system_prompt = build_system_prompt(current_stage, user_info)
            history = await _load_messages(db, conv.id)
            llm_messages = [{"role": "system", "content": system_prompt}] + history

            # 3. Call DeepSeek
            raw_response = await deepseek_client.chat(llm_messages)

            # 4. Extract stage from LLM response tag
            extracted = extract_stage(raw_response)
            new_stage = current_stage
            resolved = resolve_stage(extracted or "")
            if resolved and is_valid_transition(current_stage, resolved):
                new_stage = resolved
            elif resolved and resolved == current_stage:
                pass
            else:
                logger.debug(
                    "Extracted stage %s, staying in %s", extracted, current_stage
                )

            # 5. Strip tags, store assistant message, update stage
            clean_response = strip_tags(raw_response)
            assistant_msg = Message(
                conversation_id=conv.id,
                role="assistant",
                content=clean_response,
                stage_at_time=new_stage.value,
            )
            db.add(assistant_msg)
            conv.current_stage = new_stage.value
            await db.commit()

            # If ONBOARDING just finished, capture user info
            if current_stage == Stage.ONBOARDING and new_stage != Stage.ONBOARDING:
                await _capture_user_info(db, user, conv.id)

            # 6. Send reply via Feishu
            result = await feishu_client.reply_text_message(
                feishu_message_id, clean_response
            )
            logger.info("Reply sent: code=%s", result.get("code"))

        except Exception:
            logger.exception("Failed to process message in background")
            try:
                await feishu_client.reply_text_message(
                    feishu_message_id, "抱歉，我暂时遇到了一些问题，请稍后再试。"
                )
            except Exception:
                pass


@router.get("/webhook")
async def webhook_info():
    """Return service status for browser/debug access."""
    return {
        "service": "Story Extractor Feishu Bot",
        "status": "running",
        "usage": "POST to this URL with Feishu event payload",
        "health": "/api/v1/health",
    }


@router.post("/webhook")
async def handle_event(
    request: Request,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """Feishu event subscription endpoint."""
    body = await request.json()

    # URL verification challenge
    challenge = body.get("challenge")
    if challenge:
        logger.info("Feishu URL verification")
        return {"challenge": challenge}

    # Parse event
    try:
        event = FeishuEvent.model_validate(body)
    except Exception as e:
        logger.exception("Failed to parse Feishu event")
        raise HTTPException(status_code=400, detail=str(e))

    if not event.message_text or not event.sender_open_id:
        logger.warning("Empty message or sender, ignoring")
        return {"code": 0}

    logger.info(
        "Feishu event: type=%s sender=%s msg_len=%d",
        event.event_type,
        event.sender_open_id,
        len(event.message_text),
    )

    # Dedup: skip if this feishu message_id was already processed
    result = await db.execute(
        select(Message).where(Message.feishu_message_id == event.message_id)
    )
    if result.scalar_one_or_none():
        logger.info("Duplicate message_id=%s, skipping", event.message_id)
        return {"code": 0}

    # Fast path: get/create user and conversation, store user message
    # (no LLM call - returns quickly so Feishu doesn't timeout)
    user = await _get_or_create_user(db, event.sender_open_id)

    conv = await _get_active_conversation(db, user.id)
    if conv is None:
        conv = Conversation(user_id=user.id, current_stage=Stage.ONBOARDING)
        db.add(conv)
        await db.commit()
        await db.refresh(conv)

    current_stage = resolve_stage(conv.current_stage) or Stage.ONBOARDING

    user_msg = Message(
        conversation_id=conv.id,
        feishu_message_id=event.message_id,
        role="user",
        content=event.message_text.strip(),
        stage_at_time=current_stage.value,
    )
    db.add(user_msg)
    await db.commit()

    # Process LLM call and reply in background to avoid Feishu 3s timeout
    background_tasks.add_task(
        _process_and_reply,
        str(conv.id),
        event.message_id,
        event.sender_open_id,
    )

    return {"code": 0}
