"""Conversation management API routes."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.conversation import Conversation, Message
from app.models.user import User
from app.schemas.conversations import (
    ConversationCreate,
    ConversationDetail,
    ConversationResponse,
    ConversationUpdate,
    MessageResponse,
)

router = APIRouter(prefix="/api/v1/conversations", tags=["conversations"])


@router.post("", response_model=ConversationResponse)
async def create_conversation(
    conv_data: ConversationCreate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).where(User.id == conv_data.user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    from app.services.state_machine import Stage

    title = conv_data.title or f"{user.name}的故事"
    conv = Conversation(
        user_id=conv_data.user_id,
        title=title,
        current_stage=Stage.ONBOARDING.value,
        story_type=conv_data.story_type,
        status="active",
    )
    db.add(conv)
    await db.commit()
    await db.refresh(conv)
    return ConversationResponse(
        id=conv.id,
        user_id=conv.user_id,
        title=conv.title,
        current_stage=conv.current_stage,
        story_type=conv.story_type,
        status=conv.status,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
    )


@router.get("", response_model=list[ConversationResponse])
async def list_conversations(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Conversation)
        .where(Conversation.user_id == user_id)
        .order_by(Conversation.updated_at.desc())
    )
    conversations = result.scalars().all()
    return [
        ConversationResponse(
            id=c.id,
            user_id=c.user_id,
            title=c.title,
            current_stage=c.current_stage,
            story_type=c.story_type,
            status=c.status,
            created_at=c.created_at,
            updated_at=c.updated_at,
        )
        for c in conversations
    ]


@router.get("/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(
    conversation_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Conversation).where(Conversation.id == conversation_id)
    )
    conv = result.scalar_one_or_none()
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    msg_result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at)
    )
    messages = msg_result.scalars().all()
    message_responses = [
        MessageResponse(
            id=m.id,
            conversation_id=m.conversation_id,
            role=m.role,
            content=m.content,
            stage_at_time=m.stage_at_time,
            created_at=m.created_at,
        )
        for m in messages
    ]

    return ConversationDetail(
        id=conv.id,
        user_id=conv.user_id,
        title=conv.title,
        current_stage=conv.current_stage,
        story_type=conv.story_type,
        status=conv.status,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        messages=message_responses,
    )


@router.put("/{conversation_id}", response_model=ConversationResponse)
async def update_conversation(
    conversation_id: UUID,
    conv_data: ConversationUpdate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Conversation).where(Conversation.id == conversation_id)
    )
    conv = result.scalar_one_or_none()
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    updates = conv_data.model_dump(exclude_none=True)
    for field, value in updates.items():
        if hasattr(conv, field):
            setattr(conv, field, value)

    await db.commit()
    await db.refresh(conv)
    return ConversationResponse(
        id=conv.id,
        user_id=conv.user_id,
        title=conv.title,
        current_stage=conv.current_stage,
        story_type=conv.story_type,
        status=conv.status,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
    )


@router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Conversation).where(Conversation.id == conversation_id)
    )
    conv = result.scalar_one_or_none()
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    from app.models.conversation import Message
    from app.models.story import Story

    # Delete related messages
    msg_result = await db.execute(
        select(Message).where(Message.conversation_id == conversation_id)
    )
    for msg in msg_result.scalars().all():
        await db.delete(msg)

    # Delete related stories
    story_result = await db.execute(
        select(Story).where(Story.conversation_id == conversation_id)
    )
    for story in story_result.scalars().all():
        await db.delete(story)

    await db.delete(conv)
    await db.commit()
    return {"status": "deleted"}
