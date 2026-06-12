"""Lightweight dataclasses for the story-extractor-core public API."""

from dataclasses import dataclass, field


@dataclass
class UserInfo:
    """Employee information collected during ONBOARDING stage."""

    name: str = ""
    department: str = ""
    position: str = ""


@dataclass
class TurnResult:
    """Result of one conversation turn.

    Attributes:
        clean_text: Assistant response with stage tags stripped (safe to show user).
        new_stage: Stage AFTER this turn. The caller should use this as
                   current_stage for the NEXT turn.
        raw_response: Full LLM response before tag stripping (for debugging).
    """

    clean_text: str
    new_stage: str
    raw_response: str = ""


@dataclass
class ConversationState:
    """Full conversation state (managed by caller, not the engine).

    This is a convenience container. The engine itself is stateless —
    callers can store state however they prefer (DB, dict, file, etc.).
    """

    messages: list[dict[str, str]] = field(default_factory=list)
    current_stage: str = "ONBOARDING"
    user_info: UserInfo | None = None
