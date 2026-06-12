"""Tests for the stateless StoryExtractor orchestrator."""

import pytest
from story_extractor_core import (
    StoryExtractor,
    Stage,
    UserInfo,
    TurnResult,
    MockBackend,
    infer_stage_from_history,
)


@pytest.fixture
def mock_backend():
    return MockBackend()


@pytest.fixture
def extractor(mock_backend):
    return StoryExtractor(llm=mock_backend)


@pytest.mark.asyncio
async def test_onboarding_no_transition(extractor, mock_backend):
    """AI stays in ONBOARDING when still collecting info."""
    mock_backend.responses.append(
        "先认识一下你吧，怎么称呼？ [STAGE:ONBOARDING]"
    )
    result = await extractor.continue_conversation(
        history=[{"role": "user", "content": "你好"}],
        current_stage="ONBOARDING",
    )
    assert result.new_stage == "ONBOARDING"
    assert "怎么称呼" in result.clean_text
    assert "[STAGE:ONBOARDING]" not in result.clean_text


@pytest.mark.asyncio
async def test_valid_transition(extractor, mock_backend):
    """AI transitions from ONBOARDING to MATERIAL."""
    mock_backend.responses.append(
        "了解了。最近工作中有没有让你特别有感触的事？ [STAGE:MATERIAL]"
    )
    result = await extractor.continue_conversation(
        history=[
            {"role": "user", "content": "你好"},
            {"role": "assistant", "content": "你好！怎么称呼？"},
            {"role": "user", "content": "我叫小王"},
            {"role": "assistant", "content": "在哪个部门？"},
            {"role": "user", "content": "市场部"},
            {"role": "assistant", "content": "什么岗位？"},
            {"role": "user", "content": "活动经理"},
        ],
        current_stage="ONBOARDING",
    )
    assert result.new_stage == "MATERIAL"
    assert "[STAGE:MATERIAL]" not in result.clean_text


@pytest.mark.asyncio
async def test_invalid_transition_rejected(extractor, mock_backend):
    """AI cannot skip stages (e.g., ONBOARDING -> EVENT_LINE)."""
    mock_backend.responses.append(
        "Tell me about the turning point! [STAGE:EVENT_LINE]"
    )
    result = await extractor.continue_conversation(
        history=[{"role": "user", "content": "你好"}],
        current_stage="ONBOARDING",
    )
    # Should stay at ONBOARDING because EVENT_LINE is not a valid next stage
    assert result.new_stage == "ONBOARDING"


@pytest.mark.asyncio
async def test_force_transition_outline_to_polish(extractor, mock_backend):
    """User says '润色一下' at OUTLINE, force transition to POLISH."""
    mock_backend.responses.append(
        "好的，那我们来看看哪里需要打磨。 [STAGE:OUTLINE]"
    )
    result = await extractor.continue_conversation(
        history=[{"role": "user", "content": "润色一下"}],
        current_stage="OUTLINE",
    )
    assert result.new_stage == "POLISH"


@pytest.mark.asyncio
async def test_force_transition_outline_to_done(extractor, mock_backend):
    """User says '直接生成' at OUTLINE, force transition to DONE."""
    mock_backend.responses.append(
        "好，大纲确认，直接生成故事。 [STAGE:OUTLINE]"
    )
    result = await extractor.continue_conversation(
        history=[{"role": "user", "content": "直接生成吧"}],
        current_stage="OUTLINE",
    )
    assert result.new_stage == "DONE"


@pytest.mark.asyncio
async def test_force_transition_polish_to_done(extractor, mock_backend):
    """User says '可以了' at POLISH, force transition to DONE."""
    mock_backend.responses.append(
        "好的，故事已经打磨完成。 [STAGE:POLISH]"
    )
    result = await extractor.continue_conversation(
        history=[{"role": "user", "content": "可以了，就这样吧"}],
        current_stage="POLISH",
    )
    assert result.new_stage == "DONE"


@pytest.mark.asyncio
async def test_stage_reminder_injected(extractor, mock_backend):
    """Stage reminder is injected into the user message for the LLM."""
    mock_backend.responses.append("Response [STAGE:ONBOARDING]")
    await extractor.continue_conversation(
        history=[{"role": "user", "content": "你好"}],
        current_stage="ONBOARDING",
    )
    # Check that the LLM received the reminder prefix
    sent_messages = mock_backend.calls[0]
    last_user_msg = sent_messages[-1]["content"]
    assert "当前阶段" in last_user_msg
    assert "你好" in last_user_msg


@pytest.mark.asyncio
async def test_user_info_flows_to_prompt(extractor, mock_backend):
    """User info is passed through to the system prompt."""
    mock_backend.responses.append("Response [STAGE:ONBOARDING]")
    await extractor.continue_conversation(
        history=[{"role": "user", "content": "你好"}],
        current_stage="ONBOARDING",
        user_info=UserInfo(name="小王", department="市场部", position="经理"),
    )
    sent_messages = mock_backend.calls[0]
    system_msg = sent_messages[0]["content"]
    assert "小王" in system_msg
    assert "市场部" in system_msg
    assert "经理" in system_msg


@pytest.mark.asyncio
async def test_tags_stripped_from_response(extractor, mock_backend):
    """[STAGE:xxx] and <!--STAGE:xxx--> are stripped from clean_text."""
    mock_backend.responses.append(
        "Hello!\n\nHow are you?\n[STAGE:MATERIAL]"
    )
    result = await extractor.continue_conversation(
        history=[{"role": "user", "content": "hi"}],
        current_stage="ONBOARDING",
    )
    assert "[STAGE:" not in result.clean_text
    assert "Hello!" in result.clean_text
    # raw_response still has the tag
    assert "[STAGE:MATERIAL]" in result.raw_response


@pytest.mark.asyncio
async def test_empty_history_defaults_to_onboarding(extractor, mock_backend):
    """Empty history starts at ONBOARDING."""
    mock_backend.responses.append("Hello! [STAGE:ONBOARDING]")
    result = await extractor.continue_conversation(
        history=[{"role": "user", "content": "hi"}],
    )
    assert result.new_stage == "ONBOARDING"


class TestInferStageFromHistory:
    def test_finds_last_assistant_tag(self):
        msgs = [
            {"role": "user", "content": "你好"},
            {"role": "assistant", "content": "你好！[STAGE:MATERIAL]"},
            {"role": "user", "content": "我在市场部"},
        ]
        assert infer_stage_from_history(msgs) == "MATERIAL"

    def test_skips_user_messages(self):
        msgs = [
            {"role": "user", "content": "[STAGE:MATERIAL] not an assistant msg"},
            {"role": "assistant", "content": "Hello! [STAGE:EVENT_LINE]"},
        ]
        assert infer_stage_from_history(msgs) == "EVENT_LINE"

    def test_returns_onboarding_when_no_tag(self):
        msgs = [{"role": "user", "content": "hello"}]
        assert infer_stage_from_history(msgs) == "ONBOARDING"

    def test_returns_onboarding_when_empty(self):
        assert infer_stage_from_history([]) == "ONBOARDING"

    def test_handles_invalid_tag(self):
        msgs = [
            {"role": "assistant", "content": "Hello! [STAGE:INVALID]"},
        ]
        assert infer_stage_from_history(msgs) == "ONBOARDING"
