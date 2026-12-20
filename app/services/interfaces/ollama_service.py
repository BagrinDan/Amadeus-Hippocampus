from abc import ABC, abstractmethod
from collections.abc import Iterator
from typing import Literal, TypedDict


class Message(TypedDict):
    role: Literal["system", "user", "assistant", "tool"]
    content: str


class OllamaService(ABC):
    """Контракт для работы с LLM через Ollama."""

    model: str  # имя модели, с которой работает сервис
    host: str   # адрес сервера

    @abstractmethod
    def is_alive(self) -> bool:
        """Доступен ли сервер Ollama."""

    @abstractmethod
    def list_models(self) -> list[str]:
        """Список локально доступных моделей."""

    @abstractmethod
    def chat(self, messages: list[Message]) -> str:
        """Отправить историю сообщений и получить полный ответ."""

    @abstractmethod
    def chat_stream(self, messages: list[Message]) -> Iterator[str]:
        """То же, что chat, но ответ отдаётся кусками по мере генерации."""
