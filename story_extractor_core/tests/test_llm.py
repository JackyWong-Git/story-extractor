"""Tests for LLM backends."""

import pytest
from story_extractor_core import LLMBackend, MockBackend


class TestMockBackend:
    @pytest.mark.asyncio
    async def test_returns_preset_responses(self):
        backend = MockBackend(responses=["First", "Second"])
        assert await backend.chat([]) == "First"
        assert await backend.chat([]) == "Second"

    @pytest.mark.asyncio
    async def test_falls_back_to_default(self):
        backend = MockBackend(responses=["Only one"])
        assert await backend.chat([]) == "Only one"
        assert await backend.chat([]) == "Mock response [STAGE:ONBOARDING]"

    @pytest.mark.asyncio
    async def test_records_all_calls(self):
        backend = MockBackend(responses=["A", "B"])
        await backend.chat([{"role": "user", "content": "msg1"}])
        await backend.chat([{"role": "user", "content": "msg2"}])
        assert len(backend.calls) == 2
        assert backend.calls[0][0]["content"] == "msg1"
        assert backend.calls[1][0]["content"] == "msg2"

    @pytest.mark.asyncio
    async def test_streaming_raises(self):
        backend = MockBackend()
        with pytest.raises(NotImplementedError):
            await backend.chat_stream([])


class TestLLMBackendABC:
    def test_cannot_instantiate_abc(self):
        with pytest.raises(TypeError):
            LLMBackend()  # abstract
