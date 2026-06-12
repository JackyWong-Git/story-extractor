import re

# Match both [STAGE:xxx] (primary) and <!--STAGE:xxx--> (legacy)
STAGE_TAG_PATTERN = re.compile(r"\[STAGE:(\w+)\]")
LEGACY_TAG_PATTERN = re.compile(r"<!--STAGE:(\w+)-->")

# Combined pattern for stripping all stage tags
ALL_TAGS_PATTERN = re.compile(r"\[STAGE:\w+\]|<!--.*?-->")


def extract_stage(text: str) -> str | None:
    """Extract the stage tag from LLM response. Returns None if not found."""
    match = STAGE_TAG_PATTERN.search(text)
    if match:
        return match.group(1)
    match = LEGACY_TAG_PATTERN.search(text)
    if match:
        return match.group(1)
    return None


def strip_tags(text: str) -> str:
    """Remove all stage tags from the text, preserving original formatting."""
    cleaned = ALL_TAGS_PATTERN.sub("", text)
    # Collapse multiple spaces (from removed tags) into single space
    cleaned = re.sub(r" {2,}", " ", cleaned)
    # Collapse 3+ consecutive newlines into 2
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()
