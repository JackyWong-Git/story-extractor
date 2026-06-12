"""Stateless story extraction orchestrator.

Extracted from the FastAPI message router — this module contains the core
turn-processing loop without any database or web framework dependencies.
"""

import logging

from .state_machine import Stage, is_valid_transition, resolve_stage
from .prompt_engine import build_system_prompt
from .stage_parser import extract_stage, strip_tags
from .types import TurnResult, UserInfo
from .llm import LLMBackend

logger = logging.getLogger(__name__)


def _force_transition(current_stage: Stage, user_content: str) -> Stage | None:
    """Force stage transition based on user message keywords.

    This is a fallback for models that inconsistently follow stage tag
    instructions.  It only triggers when the AI itself did NOT transition.
    """
    content = user_content.strip().lower()

    if current_stage == Stage.OUTLINE:
        if any(kw in content for kw in ["润色", "打磨"]):
            return Stage.POLISH
        if any(kw in content for kw in ["直接生成", "直接出", "出吧", "写吧"]):
            return Stage.DONE

    if current_stage == Stage.POLISH:
        if any(kw in content for kw in ["可以了", "好了", "就这样", "没问题了", "出吧", "生成吧"]):
            return Stage.DONE

    return None


def _stage_reminder(stage: Stage) -> str:
    """Return a stage-specific action reminder for the LLM call."""
    reminders: dict[Stage, str] = {
        Stage.ONBOARDING: "[当前阶段：破冰采集] 收集称呼/部门/岗位，完成后立即输出 [STAGE:MATERIAL]",
        Stage.MATERIAL: "[当前阶段：素材确认] 确认故事素材和形态，完成后立即输出 [STAGE:EVENT_LINE]",
        Stage.EVENT_LINE: "[当前阶段：事件线挖掘] 深挖起因-困境-转折-结果，完成后立即输出 [STAGE:EMOTION_LINE]",
        Stage.EMOTION_LINE: "[当前阶段：情绪线挖掘] 挖掘各节点情绪和情绪高点，完成后立即输出 [STAGE:THOUGHT_LINE]",
        Stage.THOUGHT_LINE: "[当前阶段：思想线挖掘] 追问感悟和金句。一旦员工给出清晰感悟，立即输出 [STAGE:OUTLINE] 推进阶段。不要说'我来整合'或'帮你整理大纲'——那是OUTLINE阶段的事。",
        Stage.OUTLINE: "[当前阶段：大纲确认] 生成故事大纲供员工确认。完成后立即输出 [STAGE:POLISH] 或 [STAGE:DONE]",
        Stage.POLISH: "[当前阶段：打磨润色] 根据反馈打磨故事。完成后立即输出 [STAGE:DONE]",
        Stage.DONE: "[当前阶段：最终输出] 生成1500-2000字完整故事。输出 [STAGE:DONE]",
    }
    return reminders.get(
        stage, f"[当前阶段：{stage.value}] 请严格按该阶段要求回应"
    )


def _determine_new_stage(
    raw_response: str,
    current_stage: Stage,
    user_content: str,
) -> Stage:
    """Determine the new stage from the LLM response.

    1. Try to extract a [STAGE:xxx] tag from the response.
    2. If the tag indicates a valid transition, use it.
    3. If no transition, try force-transition from user keywords.
    4. Otherwise, stay at the current stage.
    """
    extracted = extract_stage(raw_response)
    resolved = resolve_stage(extracted or "")

    if resolved and is_valid_transition(current_stage, resolved):
        return resolved

    if resolved and resolved == current_stage:
        pass  # explicit same-stage tag, don't advance
    else:
        logger.debug(
            "Extracted stage %s, staying in %s", extracted, current_stage
        )

    # Fallback: force transition from user keywords
    forced = _force_transition(current_stage, user_content)
    if forced and is_valid_transition(current_stage, forced):
        logger.info(
            "Forced transition: %s -> %s (user said: %s)",
            current_stage.value,
            forced.value,
            user_content,
        )
        return forced

    return current_stage


def infer_stage_from_history(messages: list[dict[str, str]]) -> str:
    """Recover the current stage from message history.

    Scans messages in reverse for the last [STAGE:xxx] tag in an
    assistant response.  Returns "ONBOARDING" if no tag is found.
    """
    for msg in reversed(messages):
        if msg.get("role") == "assistant":
            tag = extract_stage(msg.get("content", ""))
            if tag:
                resolved = resolve_stage(tag)
                if resolved:
                    return resolved.value
    return Stage.ONBOARDING.value


class StoryExtractor:
    """Stateless story extraction engine.

    Usage::

        from story_extractor_core import StoryExtractor, OpenAICompatibleBackend

        backend = OpenAICompatibleBackend(
            api_key="sk-...", base_url="https://api.deepseek.com/v1", model="deepseek-chat"
        )
        extractor = StoryExtractor(llm=backend)

        result = await extractor.continue_conversation(
            history=[{"role": "user", "content": "你好"}],
            current_stage="ONBOARDING",
        )
        # result.clean_text  -> response to show the user
        # result.new_stage   -> stage for the NEXT turn
    """

    def __init__(self, llm: LLMBackend):
        self._llm = llm

    async def continue_conversation(
        self,
        history: list[dict[str, str]],
        *,
        current_stage: str = "ONBOARDING",
        user_info: UserInfo | None = None,
    ) -> TurnResult:
        """Process one conversation turn.

        Args:
            history: Full message history in OpenAI format.
                     ``history[-1]`` must be the user's latest message.
            current_stage: The stage BEFORE this turn.
            user_info: Optional employee info for the system prompt.

        Returns:
            TurnResult with the assistant's cleaned response and the new stage.
        """
        stage = resolve_stage(current_stage) or Stage.ONBOARDING

        # 1. Build system prompt
        ui_dict = None
        if user_info:
            ui_dict = {
                "name": user_info.name,
                "department": user_info.department,
                "position": user_info.position,
            }
        system_prompt = build_system_prompt(stage, ui_dict)

        # 2. Inject stage reminder into the last user message (LLM input only)
        augmented = list(history)
        if augmented and augmented[-1]["role"] == "user":
            reminder = _stage_reminder(stage)
            augmented[-1] = {
                "role": "user",
                "content": reminder + "\n\n" + augmented[-1]["content"],
            }

        llm_messages = [{"role": "system", "content": system_prompt}] + augmented

        # 3. Call LLM
        raw_response = await self._llm.chat(llm_messages)

        # 4. Determine new stage
        last_user_content = history[-1]["content"] if history else ""
        new_stage = _determine_new_stage(raw_response, stage, last_user_content)

        # 5. Strip stage tags for clean output
        clean_text = strip_tags(raw_response)

        return TurnResult(
            clean_text=clean_text,
            new_stage=new_stage.value,
            raw_response=raw_response,
        )

    def continue_conversation_sync(
        self,
        history: list[dict[str, str]],
        *,
        current_stage: str = "ONBOARDING",
        user_info: UserInfo | None = None,
    ) -> TurnResult:
        """Synchronous wrapper for ``continue_conversation``."""
        import asyncio

        return asyncio.run(
            self.continue_conversation(
                history,
                current_stage=current_stage,
                user_info=user_info,
            )
        )
