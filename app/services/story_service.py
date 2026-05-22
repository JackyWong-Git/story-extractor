"""Story generation and CRUD service."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversation import Conversation, Message
from app.models.story import Story
from app.models.user import User
from app.schemas.story import StoryOutline


async def get_stories_by_user(
    db: AsyncSession, user_id: UUID
) -> list[Story]:
    result = await db.execute(
        select(Story)
        .where(Story.user_id == user_id)
        .order_by(Story.updated_at.desc())
    )
    return list(result.scalars().all())


async def get_story_by_id(
    db: AsyncSession, story_id: UUID
) -> Story | None:
    result = await db.execute(select(Story).where(Story.id == story_id))
    return result.scalar_one_or_none()


async def update_story(
    db: AsyncSession, story: Story, updates: dict
) -> Story:
    for field, value in updates.items():
        if value is not None and hasattr(story, field):
            setattr(story, field, value)
    await db.commit()
    await db.refresh(story)
    return story


async def delete_story(db: AsyncSession, story: Story) -> None:
    await db.delete(story)
    await db.commit()


async def get_conversation_messages(
    db: AsyncSession, conversation_id: UUID
) -> list[Message]:
    result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at)
    )
    return list(result.scalars().all())


async def create_story_from_conversation(
    db: AsyncSession,
    user_id: UUID,
    conversation_id: UUID,
    title: str = "",
    core_theme: str = "",
    story_type: str = "single",
    outline: dict | None = None,
    full_text: str = "",
    performance_notes: dict | None = None,
) -> Story:
    story = Story(
        user_id=user_id,
        conversation_id=conversation_id,
        title=title,
        core_theme=core_theme,
        story_type=story_type,
        outline=outline,
        full_text=full_text,
        performance_notes=performance_notes,
        status="draft",
    )
    db.add(story)
    await db.commit()
    await db.refresh(story)
    return story


async def get_user_by_id(db: AsyncSession, user_id: UUID) -> User | None:
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()

