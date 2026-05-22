"""Message schemas."""

from uuid import UUID

from pydantic import BaseModel


class MessageCreate(BaseModel):
    content: str


class MessageResponse(BaseModel):
    role: str
    content: str
    current_stage: str = ""
