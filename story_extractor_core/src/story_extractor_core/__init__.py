"""story-extractor-core — Stateless story extraction engine.

Guide employees through an 8-stage AI conversation to extract work stories.

Usage::

    from story_extractor_core import StoryExtractor, OpenAICompatibleBackend, UserInfo

    backend = OpenAICompatibleBackend(
        api_key="sk-...", base_url="https://api.deepseek.com/v1", model="deepseek-chat"
    )
    extractor = StoryExtractor(llm=backend)

    result = await extractor.continue_conversation(
        history=[{"role": "user", "content": "你好"}],
        current_stage="ONBOARDING",
        user_info=UserInfo(name="小王", department="技术部", position="工程师"),
    )
    print(result.clean_text)   # assistant response (safe to show user)
    print(result.new_stage)    # stage for the next turn
"""

from .state_machine import Stage, TRANSITIONS, is_valid_transition, resolve_stage
from .prompt_engine import build_system_prompt
from .stage_parser import extract_stage, strip_tags
from .orchestrator import StoryExtractor, infer_stage_from_history
from .types import UserInfo, TurnResult, ConversationState
from .llm import LLMBackend, OpenAICompatibleBackend, MockBackend

__all__ = [
    # Main entry point
    "StoryExtractor",
    # State machine
    "Stage",
    "TRANSITIONS",
    "is_valid_transition",
    "resolve_stage",
    # Prompt engine
    "build_system_prompt",
    # Stage parser
    "extract_stage",
    "strip_tags",
    # Orchestrator utilities
    "infer_stage_from_history",
    # Types
    "UserInfo",
    "TurnResult",
    "ConversationState",
    # LLM backends
    "LLMBackend",
    "OpenAICompatibleBackend",
    "MockBackend",
]
