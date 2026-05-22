"""API endpoint tests.

Tests that require a database are skipped by default.
Run with a real DB:  DB_URL=... pytest tests/test_api.py
"""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac


class TestHealthCheck:
    async def test_health_returns_ok(self, client: AsyncClient):
        resp = await client.get("/api/v1/health")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}


class TestRouteValidation:
    """Test FastAPI schema/type validation - these don't hit DB."""

    async def test_stories_list_requires_user_id(self, client: AsyncClient):
        resp = await client.get("/api/v1/stories")
        assert resp.status_code == 422

    async def test_get_story_invalid_uuid(self, client: AsyncClient):
        resp = await client.get("/api/v1/stories/not-a-uuid")
        assert resp.status_code == 422

    async def test_update_story_invalid_uuid(self, client: AsyncClient):
        resp = await client.put(
            "/api/v1/stories/not-a-uuid",
            json={"title": "new title"},
        )
        assert resp.status_code == 422

    async def test_delete_story_invalid_uuid(self, client: AsyncClient):
        resp = await client.delete("/api/v1/stories/not-a-uuid")
        assert resp.status_code == 422
