"""Message API routes - send and receive messages."""

import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.conversation import Conversation, Message
from app.models.user import User
from app.schemas.messages import MessageCreate, MessageResponse
from app.services.deepseek_client import deepseek_client
from app.services.prompt_engine import build_system_prompt
from app.services.state_machine import Stage, is_valid_transition, resolve_stage
from app.utils.stage_parser import extract_stage, strip_tags

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/conversations", tags=["messages"])


async def _load_messages(db: AsyncSession, conversation_id: UUID) -> list[dict[str, str]]:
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


async def _process_user_message(
    db: AsyncSession,
    conversation_id: UUID,
    user_content: str,
) -> tuple[str, str]:
    """Process user message and return (assistant_response, new_stage)."""
    result = await db.execute(
        select(Conversation).where(Conversation.id == conversation_id)
    )
    conv = result.scalar_one_or_none()
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    user_result = await db.execute(select(User).where(User.id == conv.user_id))
    user = user_result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    current_stage = resolve_stage(conv.current_stage) or Stage.ONBOARDING

    user_msg = Message(
        conversation_id=conv.id,
        role="user",
        content=user_content,
        stage_at_time=current_stage.value,
    )
    db.add(user_msg)
    await db.commit()

    user_info = {
        "name": user.name or "未知",
        "department": user.department or "未知",
        "position": user.position or "未知",
    }
    system_prompt = build_system_prompt(current_stage, user_info)
    history = await _load_messages(db, conv.id)
    llm_messages = [{"role": "system", "content": system_prompt}] + history

    raw_response = await deepseek_client.chat(llm_messages)

    extracted = extract_stage(raw_response)
    new_stage = current_stage
    resolved = resolve_stage(extracted or "")
    if resolved and is_valid_transition(current_stage, resolved):
        new_stage = resolved
    elif resolved and resolved == current_stage:
        pass
    else:
        logger.debug("Extracted stage %s, staying in %s", extracted, current_stage)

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

    return clean_response, new_stage.value


@router.post("/{conversation_id}/messages", response_model=MessageResponse)
async def send_message(
    conversation_id: UUID,
    message: MessageCreate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Conversation).where(Conversation.id == conversation_id)
    )
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    response_text, new_stage = await _process_user_message(
        db, conversation_id, message.content
    )

    return MessageResponse(role="assistant", content=response_text, current_stage=new_stage)


@router.get("/{conversation_id}/messages", response_model=list[MessageResponse])
async def get_messages(
    conversation_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Conversation).where(Conversation.id == conversation_id)
    )
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    msg_result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at)
    )
    messages = msg_result.scalars().all()
    return [
        MessageResponse(role=m.role, content=m.content)
        for m in messages
    ]
