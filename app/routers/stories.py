"""Story management API routes."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.story import StoryDetail, StoryListItem, StoryUpdate
from app.services import story_service

router = APIRouter(prefix="/api/v1/stories", tags=["stories"])


@router.get("", response_model=list[StoryListItem])
async def list_stories(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    stories = await story_service.get_stories_by_user(db, user_id)
    return [
        StoryListItem(
            id=s.id,
            title=s.title or "未命名故事",
            story_type=s.story_type,
            status=s.status,
            created_at=s.created_at,
            updated_at=s.updated_at,
        )
        for s in stories
    ]


@router.get("/{story_id}", response_model=StoryDetail)
async def get_story(
    story_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    story = await story_service.get_story_by_id(db, story_id)
    if story is None:
        raise HTTPException(status_code=404, detail="Story not found")
    return StoryDetail(
        id=story.id,
        title=story.title,
        core_theme=story.core_theme,
        story_type=story.story_type,
        outline=story.outline,
        full_text=story.full_text,
        performance_notes=story.performance_notes,
        status=story.status,
        created_at=story.created_at,
        updated_at=story.updated_at,
    )


@router.put("/{story_id}", response_model=StoryDetail)
async def update_story(
    story_id: UUID,
    updates: StoryUpdate,
    db: AsyncSession = Depends(get_db),
):
    story = await story_service.get_story_by_id(db, story_id)
    if story is None:
        raise HTTPException(status_code=404, detail="Story not found")
    story = await story_service.update_story(
        db, story, updates.model_dump(exclude_none=True)
    )
    return StoryDetail(
        id=story.id,
        title=story.title,
        core_theme=story.core_theme,
        story_type=story.story_type,
        outline=story.outline,
        full_text=story.full_text,
        performance_notes=story.performance_notes,
        status=story.status,
        created_at=story.created_at,
        updated_at=story.updated_at,
    )


@router.delete("/{story_id}")
async def delete_story(
    story_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    story = await story_service.get_story_by_id(db, story_id)
    if story is None:
        raise HTTPException(status_code=404, detail="Story not found")
    await story_service.delete_story(db, story)
    return {"status": "deleted"}
