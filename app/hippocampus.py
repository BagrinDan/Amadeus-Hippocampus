import logging
from collections.abc import Iterator

from app import config
from app.services.interfaces.ollama_service import Message, OllamaService
from app.services.ollama_service_impl import OllamaServiceImpl

log = logging.getLogger("hippocampus")


class Hippocampus:
    """Ядро Amadeus: держит LLM и управляет диалогом."""

    def __init__(self, llm: OllamaService | None = None) -> None:
        self.model = config.OLLAMA_MODEL
        self.llm: OllamaService = llm or OllamaServiceImpl(
            model=config.OLLAMA_MODEL,
            host=config.OLLAMA_HOST,
            timeout=config.OLLAMA_TIMEOUT,
            think=config.OLLAMA_THINK,
        )
        self.system: Message = {"role": "system", "content": "You are Makise Kurisu. Answer briefly."}
        self.history: list[Message] = []
        self._log_params()

    def check(self) -> bool:
        """Ollama доступна и нужная модель скачана."""
        if not self.llm.is_alive():
            print(f"Ollama недоступна по адресу {config.OLLAMA_HOST}. Запусти: ollama serve")
            return False

        models = self.llm.list_models()
        if self.model not in models:
            print(f"Модель {self.model} не найдена. Доступны: {models or 'нет'}")
            print(f"Скачай: ollama pull {self.model}")
            return False

        return True

    def ask(self, text: str) -> Iterator[str]:
        """Задать вопрос и получать ответ кусками. Вопрос и ответ сохраняются в истории."""
        self.history.append({"role": "user", "content": text})
        parts: list[str] = []
        try:
            for chunk in self.llm.chat_stream([self.system, *self.history]):
                parts.append(chunk)
                yield chunk
        finally:
            # Даже если ответ прервали (Ctrl+C), сохраняем то, что успело прийти,
            # чтобы в истории не было двух вопросов подряд без ответа.
            self.history.append({"role": "assistant", "content": "".join(parts)})

    def reset(self) -> None:
        """Забыть историю диалога."""
        self.history.clear()

    def _log_params(self) -> None:
        llm_params = {
            "model": config.OLLAMA_MODEL,
            "host": config.OLLAMA_HOST,
            "timeout": config.OLLAMA_TIMEOUT,
            "think": config.OLLAMA_THINK,
        }
        log.info("LLM params (длина): %s", {k: len(str(v)) for k, v in llm_params.items()})
