"""Feishu event schemas."""

import json
import logging
from typing import Any

from pydantic import BaseModel, model_validator

logger = logging.getLogger(__name__)


class FeishuEvent(BaseModel):
    """Parsed Feishu event subscription payload."""

    # Raw event
    raw: dict[str, Any] = {}

    # Event metadata
    event_type: str = ""
    event_id: str = ""

    # Sender info
    sender_open_id: str = ""

    # Message info
    message_id: str = ""
    chat_id: str = ""
    message_text: str = ""

    @model_validator(mode="before")
    @classmethod
    def parse_event(cls, data: dict[str, Any]) -> dict[str, Any]:
        result: dict[str, Any] = {"raw": data}

        header = data.get("header", {})
        result["event_type"] = header.get("event_type", "")
        result["event_id"] = header.get("event_id", "")

        event = data.get("event", {})
        sender = event.get("sender", {})
        sender_id = sender.get("sender_id", {})
        result["sender_open_id"] = sender_id.get("open_id", "")

        message = event.get("message", {})
        result["message_id"] = message.get("message_id", "")
        result["chat_id"] = message.get("chat_id", "")

        # Parse message content (JSON-encoded string)
        content_str = message.get("content", "{}")
        try:
            content_obj = json.loads(content_str)
            result["message_text"] = content_obj.get("text", "")
        except (json.JSONDecodeError, TypeError):
            logger.warning("Failed to parse message content: %s", content_str)
            result["message_text"] = ""

        return result


class FeishuUrlVerification(BaseModel):
    """Feishu URL verification challenge."""
    type: str = ""
    challenge: str = ""
    token: str = ""
