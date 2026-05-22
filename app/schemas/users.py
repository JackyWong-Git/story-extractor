"""User schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class UserCreate(BaseModel):
    name: str = ""
    department: str = ""
    position: str = ""


class UserUpdate(BaseModel):
    name: str | None = None
    department: str | None = None
    position: str | None = None


class UserResponse(BaseModel):
    id: UUID
    name: str
    department: str
    position: str
    created_at: datetime
    updated_at: datetime
