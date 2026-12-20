import json
from collections.abc import Iterator

import httpx

from app.models.message import Message
from app.services.interfaces.ollama_service import OllamaService


class OllamaServiceImpl(OllamaService):
    def __init__(
        self,
        model: str,
        host: str,
        timeout: float = 120.0,
        think: bool = False,
        options: dict | None = None,
    ) -> None:
        self.model = model
        self.think = think
        self.options = options or {}
        self.host = host
        self._client = httpx.Client(base_url=host, timeout=timeout)

    def is_alive(self) -> bool:
        try:
            return self._client.get("/api/version").is_success
        except httpx.HTTPError:
            return False

    def list_models(self) -> list[str]:
        response = self._client.get("/api/tags")
        response.raise_for_status()
        return [m["name"] for m in response.json().get("models", [])]

    def chat(
        self,
        messages: list[Message],
        format: dict | None = None,
        options: dict | None = None,
    ) -> str:
        payload = self._payload(messages, stream=False, options=options)
        if format is not None:
            payload["format"] = format
        response = self._client.post("/api/chat", json=payload)
        response.raise_for_status()
        return response.json()["message"]["content"]

    def chat_stream(self, messages: list[Message]) -> Iterator[str]:
        with self._client.stream("POST", "/api/chat", json=self._payload(messages, stream=True)) as response:
            response.raise_for_status()
            for line in response.iter_lines():
                if not line:
                    continue
                chunk = json.loads(line)
                if content := chunk.get("message", {}).get("content"):
                    yield content
                if chunk.get("done"):
                    break

    def close(self) -> None:
        self._client.close()

    def _payload(self, messages: list[Message], stream: bool, options: dict | None = None) -> dict:
        return {
            "model": self.model,
            "messages": messages,
            "stream": stream,
            "think": self.think,
            "options": {**self.options, **(options or {})},  # параметры запроса поверх общих
        }
