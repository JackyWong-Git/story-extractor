"""Create all database tables. Run this once for initial setup.

Usage: python -m app.init_db
"""

import asyncio

from sqlalchemy.ext.asyncio import create_async_engine

from app.config import settings
from app.models.base import Base

# Import all models so Base.metadata is populated
import app.models.user  # noqa: F401
import app.models.conversation  # noqa: F401
import app.models.story  # noqa: F401


async def init_db():
    engine = create_async_engine(settings.database_url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await engine.dispose()
    print("All tables created successfully.")


if __name__ == "__main__":
    asyncio.run(init_db())
