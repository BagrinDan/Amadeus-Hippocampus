from abc import abstractmethod

from app.services.interfaces.llm_service import LlmService


class OllamaService(LlmService):
    """LLM, запущенная через сервер Ollama."""

    host: str  # адрес сервера

    @abstractmethod
    def list_models(self) -> list[str]:
        """Список локально доступных моделей."""
