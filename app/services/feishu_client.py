"""Feishu (Lark) API client — IM messaging + Bitable (多维表格)."""

import logging
import time
from typing import Any

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

# ── Auth ──────────────────────────────────────────────
TOKEN_URL = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"

# ── IM ────────────────────────────────────────────────
SEND_MESSAGE_URL = "https://open.feishu.cn/open-apis/im/v1/messages"
REPLY_MESSAGE_URL = "https://open.feishu.cn/open-apis/im/v1/messages/{message_id}/reply"

# ── Bitable ───────────────────────────────────────────
BITABLE_APPS_URL = "https://open.feishu.cn/open-apis/bitable/v1/apps"
BITABLE_TABLES_URL = "https://open.feishu.cn/open-apis/bitable/v1/apps/{app_token}/tables"
BITABLE_FIELDS_URL = "https://open.feishu.cn/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/fields"
BITABLE_RECORDS_URL = "https://open.feishu.cn/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/records"

# Field types for Bitable
FT_TEXT = 1        # 多行文本
FT_SINGLE = 2      # 单选 (unused here)
FT_DATE = 5        # 日期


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


    # ═══════════════════════════════════════════════════════════════
    #  Bitable (多维表格) methods
    # ═══════════════════════════════════════════════════════════════

    async def create_bitable_app(self, name: str) -> dict[str, Any]:
        """Create a new Bitable app. Returns dict with `app_token` at minimum."""
        token = await self._get_tenant_access_token()
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                BITABLE_APPS_URL,
                headers={"Authorization": f"Bearer {token}"},
                json={"name": name},
            )
            resp.raise_for_status()
            data = resp.json()
            if data.get("code") != 0:
                raise RuntimeError(f"Feishu Bitable create app error: {data}")
            logger.info("Created Bitable app: %s (token=%s)", name, data["data"]["app"]["app_token"])
            return data["data"]["app"]

    async def create_table(
        self,
        app_token: str,
        table_name: str,
        fields: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Create a table inside a Bitable app, with initial fields.

        Args:
            app_token: Bitable app token.
            table_name: Human-readable table name.
            fields: List of field dicts, each with ``field_name`` and ``type``
                    (1=text, 2=single_select, 5=date, etc.).

        Returns the created table dict (includes ``table_id``).
        """
        token = await self._get_tenant_access_token()
        body: dict[str, Any] = {
            "table": {"name": table_name},
        }
        # Fields are specified at creation time via the optional fields list
        # However the Feishu API expects fields to be added after table creation
        # So we first create the table, then add fields.
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                BITABLE_TABLES_URL.format(app_token=app_token),
                headers={"Authorization": f"Bearer {token}"},
                json=body,
            )
            resp.raise_for_status()
            data = resp.json()
            if data.get("code") != 0:
                raise RuntimeError(f"Feishu Bitable create table error: {data}")
            table = data["data"]
            logger.info(
                "Created table '%s' (id=%s) in app %s",
                table.get("name"), table.get("table_id"), app_token,
            )
            return table

    async def add_table_fields(
        self,
        app_token: str,
        table_id: str,
        fields: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Add fields to an existing Bitable table.

        Args:
            app_token: Bitable app token.
            table_id: Table ID.
            fields: List of field dicts, each with ``field_name`` and ``type``.

        Returns list of created field dicts.
        """
        token = await self._get_tenant_access_token()
        results: list[dict[str, Any]] = []
        async with httpx.AsyncClient(timeout=30.0) as client:
            for field in fields:
                resp = await client.post(
                    BITABLE_FIELDS_URL.format(app_token=app_token, table_id=table_id),
                    headers={"Authorization": f"Bearer {token}"},
                    json={"field_name": field["field_name"], "type": field["type"]},
                )
                resp.raise_for_status()
                data = resp.json()
                if data.get("code") != 0:
                    raise RuntimeError(f"Feishu Bitable add field error: {data}")
                created = data["data"]["field"]
                results.append(created)
                logger.info(
                    "Added field '%s' (id=%s) to table %s",
                    created["field_name"], created["field_id"], table_id,
                )
        return results

    async def list_fields(
        self, app_token: str, table_id: str
    ) -> list[dict[str, Any]]:
        """List all fields of a Bitable table."""
        token = await self._get_tenant_access_token()
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(
                BITABLE_FIELDS_URL.format(app_token=app_token, table_id=table_id),
                headers={"Authorization": f"Bearer {token}"},
            )
            resp.raise_for_status()
            data = resp.json()
            if data.get("code") != 0:
                raise RuntimeError(f"Feishu Bitable list fields error: {data}")
            return data["data"]["items"]

    async def add_record(
        self,
        app_token: str,
        table_id: str,
        fields: dict[str, Any],
    ) -> dict[str, Any]:
        """Add a single record to a Bitable table.

        Args:
            app_token: Bitable app token.
            table_id: Table ID.
            fields: Dict mapping field names (or field_ids) to values.
                    e.g. ``{"姓名": "张三", "故事标题": "我的故事"}``

        Returns the created record dict.
        """
        token = await self._get_tenant_access_token()
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                BITABLE_RECORDS_URL.format(app_token=app_token, table_id=table_id),
                headers={"Authorization": f"Bearer {token}"},
                json={"fields": fields},
            )
            resp.raise_for_status()
            data = resp.json()
            if data.get("code") != 0:
                raise RuntimeError(f"Feishu Bitable add record error: {data}")
            record = data["data"]["record"]
            logger.info("Added record (id=%s) to table %s", record.get("record_id"), table_id)
            return record

    # ═══════════════════════════════════════════════════════════════
    #  Convenience: init Bitable + table for story collection
    # ═══════════════════════════════════════════════════════════════

    async def ensure_story_bitable(
        self,
        app_name: str = "故事收集表",
        table_name: str = "故事记录",
    ) -> dict[str, str]:
        """Create (or return existing) a Bitable app + table for story collection.

        Fields: 姓名(FT_TEXT), 部门(FT_TEXT), 故事标题(FT_TEXT),
                故事正文(FT_TEXT), 生成时间(FT_DATE)

        Returns ``{"app_token": ..., "table_id": ..., "view_url": ...}``.
        """
        # 1. Check if we already have an app_token stored
        if settings.bitable_app_token and settings.bitable_table_id:
            logger.info(
                "Using existing Bitable app=%s table=%s",
                settings.bitable_app_token,
                settings.bitable_table_id,
            )
            return {
                "app_token": settings.bitable_app_token,
                "table_id": settings.bitable_table_id,
                "view_url": f"https://bytedance.feishu.cn/base/{settings.bitable_app_token}?table={settings.bitable_table_id}",
            }

        # 2. Create Bitable app
        app = await self.create_bitable_app(app_name)
        app_token = app["app_token"]

        # 3. Create table
        table = await self.create_table(app_token, table_name, [])
        table_id = table["table_id"]

        # 4. Add fields
        story_fields = [
            {"field_name": "姓名", "type": FT_TEXT},
            {"field_name": "部门", "type": FT_TEXT},
            {"field_name": "故事标题", "type": FT_TEXT},
            {"field_name": "故事正文", "type": FT_TEXT},
            {"field_name": "生成时间", "type": FT_DATE},
        ]
        await self.add_table_fields(app_token, table_id, story_fields)

        logger.info(
            "✅ Story Bitable ready: app=%s table=%s", app_token, table_id
        )
        return {
            "app_token": app_token,
            "table_id": table_id,
            "view_url": f"https://bytedance.feishu.cn/base/{app_token}?table={table_id}",
        }


feishu_client = FeishuClient()
