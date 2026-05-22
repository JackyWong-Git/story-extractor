"""Feishu (Lark) API client."""

import logging
import time

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

TOKEN_URL = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
SEND_MESSAGE_URL = "https://open.feishu.cn/open-apis/im/v1/messages"
REPLY_MESSAGE_URL = "https://open.feishu.cn/open-apis/im/v1/messages/{message_id}/reply"


class FeishuClient:
    def __init__(self) -> None:
        self._app_id = settings.feishu_app_id
        self._app_secret = settings.feishu_app_secret
        self._token: str | None = None
        self._token_expires_at: float = 0

    async def _get_tenant_access_token(self) -> str:
        """Get or refresh tenant access token."""
        if self._token and time.time() < self._token_expires_at - 60:
            return self._token

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                TOKEN_URL,
                json={
                    "app_id": self._app_id,
                    "app_secret": self._app_secret,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            if data.get("code") != 0:
                raise RuntimeError(f"Feishu token error: {data}")

            self._token = data["tenant_access_token"]
            self._token_expires_at = time.time() + data.get("expire", 7200)
            return self._token

    async def send_message(
        self,
        receive_id: str,
        content: str,
        msg_type: str = "text",
    ) -> dict:
        """Send a message to a user via Feishu API.

        Args:
            receive_id: The user's open_id.
            content: Message content (JSON string for non-text types).
            msg_type: Message type, default 'text'.
        """
        token = await self._get_tenant_access_token()

        body = {
            "receive_id": receive_id,
            "msg_type": msg_type,
            "content": content,
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                SEND_MESSAGE_URL,
                headers={"Authorization": f"Bearer {token}"},
                json=body,
            )
            resp.raise_for_status()
            return resp.json()

    async def reply_message(
        self,
        message_id: str,
        content: str,
        msg_type: str = "text",
    ) -> dict:
        """Reply to a message in a chat.

        Args:
            message_id: The message ID to reply to.
            content: Message content.
            msg_type: Message type, default 'text'.
        """
        token = await self._get_tenant_access_token()

        body = {
            "msg_type": msg_type,
            "content": content,
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                REPLY_MESSAGE_URL.format(message_id=message_id),
                headers={"Authorization": f"Bearer {token}"},
                json=body,
            )
            resp.raise_for_status()
            return resp.json()

    async def send_text_message(self, receive_id: str, text: str) -> dict:
        """Send a plain text message."""
        import json
        return await self.send_message(
            receive_id=receive_id,
            content=json.dumps({"text": text}),
            msg_type="text",
        )

    async def reply_text_message(self, message_id: str, text: str) -> dict:
        """Reply with a plain text message."""
        import json
        return await self.reply_message(
            message_id=message_id,
            content=json.dumps({"text": text}),
            msg_type="text",
        )


feishu_client = FeishuClient()
