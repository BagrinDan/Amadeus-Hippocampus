import logging
from collections.abc import Iterator

from app.models.emotion import EmotionState
from app.services.interfaces.emotion_repository import EmotionRepository
from app.services.interfaces.emotion_service import EmotionService
from app.services.interfaces.ollama_service import Message, OllamaService

log = logging.getLogger("hippocampus")


class Hippocampus:
    """Фасад ядра Amadeus: собирает сервисы и управляет диалогом.

    Сам ничего не создаёт: все зависимости приходят снаружи (из bootstrap.py).
    """

    def __init__(
        self,
        llm: OllamaService,
        system_prompt: str,
        emotions: EmotionService,
        emotion_repo: EmotionRepository,
    ) -> None:
        self.llm = llm
        self.emotions = emotions
        self.emotion_repo = emotion_repo
        self.system: Message = {"role": "system", "content": system_prompt}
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
        return self.emotions.decay(self.emotion_repo.load())

    def mood(self) -> str | None:
        """Самая заметная эмоция сейчас. None — спокойна."""
        return self.emotions.dominant(self.emotion_state())

    def ask(self, text: str) -> Iterator[str]:
        """Задать вопрос и получать ответ кусками. Вопрос и ответ сохраняются в истории.

        Эмоции обновляются сразу при вызове, ещё до начала ответа,
        чтобы mood() после ask() уже показывал новое состояние.
        """
        self._update_emotions(text)
        return self._stream(text)

    def _update_emotions(self, text: str) -> None:
        state = self.emotion_state()
        # TODO (этап 3): оценка фразы → изменения эмоций → применить к state
        self.emotion_repo.save(state)

    def _stream(self, text: str) -> Iterator[str]:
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
