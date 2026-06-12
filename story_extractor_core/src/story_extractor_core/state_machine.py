from enum import StrEnum


class Stage(StrEnum):
    ONBOARDING = "ONBOARDING"
    MATERIAL = "MATERIAL"
    EVENT_LINE = "EVENT_LINE"
    EMOTION_LINE = "EMOTION_LINE"
    THOUGHT_LINE = "THOUGHT_LINE"
    OUTLINE = "OUTLINE"
    POLISH = "POLISH"
    DONE = "DONE"


# Valid stage transitions
TRANSITIONS: dict[Stage, list[Stage]] = {
    Stage.ONBOARDING: [Stage.MATERIAL],
    Stage.MATERIAL: [Stage.EVENT_LINE],
    Stage.EVENT_LINE: [Stage.EMOTION_LINE],
    Stage.EMOTION_LINE: [Stage.THOUGHT_LINE],
    Stage.THOUGHT_LINE: [Stage.OUTLINE],
    Stage.OUTLINE: [Stage.POLISH, Stage.DONE],
    Stage.POLISH: [Stage.DONE],
    Stage.DONE: [Stage.OUTLINE, Stage.POLISH],  # 支持生成后回退修改
}


def is_valid_transition(current: Stage, target: Stage) -> bool:
    """Check if a stage transition is valid."""
    return target in TRANSITIONS.get(current, [])


def resolve_stage(raw: str) -> Stage | None:
    """Resolve a raw stage string to a Stage enum, case-insensitive.
    Handles common LLM output artifacts like quotes and extra text.
    """
    import re
    # Try to match any known stage name in the raw string
    raw_upper = raw.upper()
    for stage in Stage:
        if stage.value in raw_upper:
            return stage
    # Fallback: try the first word after cleaning
    cleaned = raw.strip().strip('"\'` \n')
    match = re.match(r"[\w]+", cleaned)
    if match:
        token = match.group().upper()
        try:
            return Stage(token)
        except ValueError:
            pass
    return None
