"""Conversation schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class ConversationCreate(BaseModel):
    user_id: UUID
    story_type: str | None = None
    title: str | None = None


class ConversationUpdate(BaseModel):
    title: str | None = None
    current_stage: str | None = None
    story_type: str | None = None
    status: str | None = None


class MessageBase(BaseModel):
    role: str
    content: str


class MessageResponse(MessageBase):
    id: UUID
    conversation_id: UUID
    stage_at_time: str
    created_at: datetime


class ConversationResponse(BaseModel):
    id: UUID
    user_id: UUID
    title: str | None = None
    current_stage: str
    story_type: str | None
    status: str
    created_at: datetime
    updated_at: datetime


class ConversationDetail(ConversationResponse):
    messages: list[MessageResponse] = []
