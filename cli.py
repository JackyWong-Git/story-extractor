#!/usr/bin/env python
"""CLI tool for story extractor."""

import asyncio
import json
import uuid
from typing import Optional

import click
import httpx

BASE_URL = "http://localhost:8000/api/v1"


@click.group()
def cli():
    """Story Extractor CLI - Interactive story generation tool."""
    pass


@cli.command()
@click.option("--name", default="", help="User name")
@click.option("--department", default="", help="Department")
@click.option("--position", default="", help="Position")
def create_user(name: str, department: str, position: str):
    """Create a new user."""
    async def _create():
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{BASE_URL}/users",
                json={
                    "name": name,
                    "department": department,
                    "position": position,
                },
            )
            data = resp.json()
            if resp.status_code == 200:
                click.echo(f"✓ User created: {data['id']}")
                click.echo(f"  Name: {data['name']}")
                click.echo(f"  Department: {data['department']}")
            else:
                click.echo(f"✗ Error: {data}")

    asyncio.run(_create())


@cli.command()
@click.argument("user_id")
@click.option("--story-type", default=None, help="Story type (single/multi)")
def create_conversation(user_id: str, story_type: Optional[str]):
    """Create a new conversation."""
    async def _create():
        try:
            uid = uuid.UUID(user_id)
        except ValueError:
            click.echo(f"✗ Invalid user ID: {user_id}")
            return

        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{BASE_URL}/conversations",
                json={
                    "user_id": str(uid),
                    "story_type": story_type,
                },
            )
            data = resp.json()
            if resp.status_code == 200:
                click.echo(f"✓ Conversation created: {data['id']}")
                click.echo(f"  Stage: {data['current_stage']}")
                click.echo(f"  Status: {data['status']}")
            else:
                click.echo(f"✗ Error: {data}")

    asyncio.run(_create())


@cli.command()
@click.argument("conversation_id")
@click.argument("message")
def send_message(conversation_id: str, message: str):
    """Send a single message to a conversation."""
    async def _send():
        try:
            cid = uuid.UUID(conversation_id)
        except ValueError:
            click.echo(f"✗ Invalid conversation ID: {conversation_id}")
            return

        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{BASE_URL}/conversations/{cid}/messages",
                json={"content": message},
            )
            data = resp.json()
            if resp.status_code == 200:
                click.echo("Bot: " + data["content"])
            else:
                click.echo(f"✗ Error: {data}")

    asyncio.run(_send())


@cli.command()
@click.argument("conversation_id")
def interactive(conversation_id: str):
    """Start interactive chat mode."""
    try:
        cid = uuid.UUID(conversation_id)
    except ValueError:
        click.echo(f"✗ Invalid conversation ID: {conversation_id}")
        return

    click.echo("💬 Starting interactive mode (type 'exit' to quit)")
    click.echo("-" * 50)

    async def _interactive():
        async with httpx.AsyncClient() as client:
            while True:
                user_input = click.prompt("You").strip()
                if user_input.lower() in ("exit", "quit", "q"):
                    click.echo("👋 Goodbye!")
                    break

                if not user_input:
                    continue

                resp = await client.post(
                    f"{BASE_URL}/conversations/{cid}/messages",
                    json={"content": user_input},
                )
                data = resp.json()
                if resp.status_code == 200:
                    click.echo(f"Bot: {data['content']}\n")
                else:
                    click.echo(f"✗ Error: {data}\n")

    asyncio.run(_interactive())


@cli.command()
@click.argument("user_id")
def list_conversations(user_id: str):
    """List all conversations for a user."""
    try:
        uid = uuid.UUID(user_id)
    except ValueError:
        click.echo(f"✗ Invalid user ID: {user_id}")
        return

    async def _list():
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{BASE_URL}/conversations",
                params={"user_id": str(uid)},
            )
            conversations = resp.json()
            if resp.status_code == 200:
                if not conversations:
                    click.echo("No conversations found")
                    return
                click.echo("📋 Conversations:")
                for conv in conversations:
                    click.echo(
                        f"  • {conv['id']} - Stage: {conv['current_stage']}, Status: {conv['status']}"
                    )
            else:
                click.echo(f"✗ Error: {conversations}")

    asyncio.run(_list())


@cli.command()
@click.argument("user_id")
def list_stories(user_id: str):
    """List all stories for a user."""
    try:
        uid = uuid.UUID(user_id)
    except ValueError:
        click.echo(f"✗ Invalid user ID: {user_id}")
        return

    async def _list():
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{BASE_URL}/stories",
                params={"user_id": str(uid)},
            )
            stories = resp.json()
            if resp.status_code == 200:
                if not stories:
                    click.echo("No stories found")
                    return
                click.echo("📚 Stories:")
                for story in stories:
                    click.echo(
                        f"  • {story['title']} - Type: {story['story_type']}, Status: {story['status']}"
                    )
            else:
                click.echo(f"✗ Error: {stories}")

    asyncio.run(_list())


@cli.command()
@click.argument("story_id")
def get_story(story_id: str):
    """Get story details."""
    try:
        sid = uuid.UUID(story_id)
    except ValueError:
        click.echo(f"✗ Invalid story ID: {story_id}")
        return

    async def _get():
        async with httpx.AsyncClient() as client:
            resp = await client.get(f"{BASE_URL}/stories/{sid}")
            story = resp.json()
            if resp.status_code == 200:
                click.echo(f"📖 Story: {story['title']}")
                click.echo(f"   Theme: {story['core_theme']}")
                click.echo(f"   Status: {story['status']}")
                if story.get("full_text"):
                    click.echo(f"\n{story['full_text']}")
            else:
                click.echo(f"✗ Error: {story}")

    asyncio.run(_get())


if __name__ == "__main__":
    cli()
