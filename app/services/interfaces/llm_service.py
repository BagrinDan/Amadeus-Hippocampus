from abc import abstractmethod
from collections.abc import Iterator

from app.models.message import Message
from app.services.interfaces.base_service import BaseService


class LlmService(BaseService):
    """Контракт для любой LLM: отправить историю сообщений, получить ответ."""

    model: str  # имя модели, с которой работает сервис

    @abstractmethod
    def chat(
        self,
        messages: list[Message],
        format: dict | None = None,
        options: dict | None = None,
    ) -> str:
        """Отправить историю сообщений и получить полный ответ.

        format  — JSON-схема: модель обязана ответить JSON по ней.
        options — параметры генерации только для этого запроса (например, temperature).
        """

    @abstractmethod
    def chat_stream(self, messages: list[Message]) -> Iterator[str]:
        """То же, что chat, но ответ отдаётся кусками по мере генерации."""
