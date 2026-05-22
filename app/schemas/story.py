from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class StoryOutline(BaseModel):
    title: str = ""
    core_theme: str = ""
    story_structure: str = ""  # "single" or "multi"
    events: list[dict] = []
    thought_summary: str = ""


class StoryListItem(BaseModel):
    id: UUID
    title: str
    story_type: str
    status: str
    created_at: datetime
    updated_at: datetime


class StoryDetail(BaseModel):
    id: UUID
    title: str
    core_theme: str
    story_type: str
    outline: dict | None
    full_text: str
    performance_notes: dict | None
    status: str
    created_at: datetime
    updated_at: datetime


class StoryUpdate(BaseModel):
    title: str | None = None
    core_theme: str | None = None
    full_text: str | None = None
    outline: dict | None = None
    performance_notes: dict | None = None
    status: str | None = None
