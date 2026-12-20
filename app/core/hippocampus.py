import logging
from collections.abc import Iterator

from app.core.emotion_engine import EmotionEngine
from app.models.emotion import EmotionState
from app.models.message import Message
from app.services.interfaces.ollama_service import OllamaService

log = logging.getLogger("hippocampus")


class Hippocampus:
    """Фасад ядра Amadeus: собирает сервисы и управляет диалогом.

    Сам ничего не создаёт: все зависимости приходят снаружи (из bootstrap.py).
    """

    def __init__(
        self,
        llm: OllamaService,
        system_prompt: str,
        emotions: EmotionEngine,
    ) -> None:
        self.llm = llm
        self.emotions = emotions
        self.system: Message = {
            "role": "system", 
            "content": system_prompt
        }
        self.history: list[Message] = []

    @property
    def model(self) -> str:
        return self.llm.model

    def check(self) -> bool:
        """Ollama доступна и нужная модель скачана."""
        if not self.llm.is_alive():
            print(
                f"Ollama недоступна по адресу {self.llm.host}. "
                "Проверь адрес в .env и сервис: systemctl status ollama"
            )
            return False

        models = self.llm.list_models()
        if self.model not in models:
            print(f"Модель {self.model} не найдена. Доступны: {models or 'нет'}")
            print(f"Скачай: ollama pull {self.model}")
            return False

        return True

    def emotion_state(self) -> EmotionState:
        """Текущее состояние с учётом затухания (без сохранения)."""
        return self.emotions.current()

    def mood(self) -> str | None:
        """Самая заметная эмоция сейчас. None — спокойна."""
        return self.emotions.mood()

    def ask(self, text: str) -> Iterator[str]:
        """Задать вопрос и получать ответ кусками. Вопрос и ответ сохраняются в истории.

        Эмоции обновляются сразу при вызове, ещё до начала ответа,
        чтобы mood() после ask() уже показывал новое состояние.
        """
        state = self.emotions.react(text, previous_reply=self._last_reply())
        state_block: Message = {"role": "system", "content": self.emotions.describe(state)}
        log.debug("state block:\n%s", state_block["content"])
        return self._stream(text, state_block)

    def _last_reply(self) -> str | None:
        if self.history and self.history[-1]["role"] == "assistant":
            return self.history[-1]["content"]
        return None

    def _stream(self, text: str, state_block: Message) -> Iterator[str]:
        self.history.append({"role": "user", "content": text})
        # Блок состояния — только перед последней фразой и не в истории:
        # каждый раз собирается заново из текущих эмоций.
        messages = [self.system, *self.history[:-1], state_block, self.history[-1]]
        parts: list[str] = []
        try:
            for chunk in self.llm.chat_stream(messages):
                parts.append(chunk)
                yield chunk
        finally:
            # Даже если ответ прервали (Ctrl+C), сохраняем то, что успело прийти,
            # чтобы в истории не было двух вопросов подряд без ответа.
            self.history.append({"role": "assistant", "content": "".join(parts)})

    def reset(self) -> None:
        """Забыть историю диалога."""
        self.history.clear()
