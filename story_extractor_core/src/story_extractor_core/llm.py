"""Pluggable LLM backends for story-extractor-core.

Provides an abstract LLMBackend interface and a concrete
OpenAICompatibleBackend that works with any /v1/chat/completions endpoint
(OpenAI, DeepSeek, Groq, Ollama, local llama.cpp servers, etc.).
"""

from abc import ABC, abstractmethod
from typing import AsyncIterator


class LLMBackend(ABC):
    """Abstract interface for pluggable LLM providers.

    Only one method is required: ``chat(messages) -> str``.
    Implement this to add support for any LLM API.
    """

    @abstractmethod
    async def chat(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> str:
        """Send a chat completion request and return the full response text.

        Args:
            messages: List of message dicts in OpenAI format
                      (``{"role": "system"|"user"|"assistant", "content": "..."}``).
            temperature: Sampling temperature (0.0–2.0).
            max_tokens: Maximum tokens in the response.

        Returns:
            The model's response text.
        """
        ...

    async def chat_stream(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> AsyncIterator[str]:
        """Stream a chat completion, yielding content chunks.

        Default implementation raises NotImplementedError.
        Override to add streaming support.
        """
        raise NotImplementedError(
            f"{type(self).__name__} does not support streaming"
        )


class OpenAICompatibleBackend(LLMBackend):
    """Backend for any OpenAI-compatible chat completions API.

    Works with: OpenAI, DeepSeek, Groq, Ollama, vLLM, LiteLLM proxy,
    and any service exposing a ``/v1/chat/completions`` endpoint.

    Usage::

        backend = OpenAICompatibleBackend(
            api_key="sk-...",
            base_url="https://api.deepseek.com/v1",
            model="deepseek-chat",
        )
        response = await backend.chat([{"role": "user", "content": "Hello"}])
    """

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str = "https://api.openai.com/v1",
        model: str = "gpt-4o",
        timeout: float = 60.0,
    ):
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._timeout = timeout

    async def chat(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> str:
        import httpx

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            resp = await client.post(
                f"{self._base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self._api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self._model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                },
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]

    async def chat_stream(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> AsyncIterator[str]:
        import httpx

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            async with client.stream(
                "POST",
                f"{self._base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self._api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self._model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    "stream": True,
                },
            ) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:]
                        if data == "[DONE]":
                            break
                        import json

                        chunk = json.loads(data)
                        delta = chunk.get("choices", [{}])[0].get("delta", {})
                        if "content" in delta:
                            yield delta["content"]


class MockBackend(LLMBackend):
    """Predictable backend for testing. Returns preset responses in order.

    Usage::

        backend = MockBackend(responses=[
            "Hello! What's your name? [STAGE:ONBOARDING]",
            "Got it. Tell me about your work. [STAGE:MATERIAL]",
        ])
        # Each call to chat() returns the next response
    """

    def __init__(self, responses: list[str] | None = None):
        self.responses: list[str] = list(responses) if responses else []
        self.calls: list[list[dict[str, str]]] = []

    async def chat(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> str:
        self.calls.append(messages)
        if self.responses:
            return self.responses.pop(0)
        return "Mock response [STAGE:ONBOARDING]"
