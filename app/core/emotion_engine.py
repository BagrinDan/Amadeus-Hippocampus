import logging

from app.models.emotion import EmotionState
from app.services.interfaces.appraisal_service import AppraisalService
from app.services.interfaces.emotion_repository import EmotionRepository
from app.services.interfaces.emotion_service import EmotionService

log = logging.getLogger("hippocampus.emotions")


class EmotionEngine:
    """Оркестратор эмоций: решает, в каком порядке обновлять состояние.

    Сам ничего не считает: формулы — в EmotionService, файл — в EmotionRepository,
    оценка фразы — в AppraisalService.
    """

    def __init__(
        self,
        emotions: EmotionService,
        repo: EmotionRepository,
        appraisal: AppraisalService,
    ) -> None:
        self.emotions = emotions
        self.repo = repo
        self.appraisal = appraisal

    def current(self) -> EmotionState:
        """Текущее состояние с учётом затухания (без сохранения)."""
        return self.emotions.decay(self.repo.load())

    def mood(self) -> str | None:
        """Самая заметная эмоция сейчас. None — спокойна."""
        return self.emotions.dominant(self.current())

    def react(self, text: str, previous_reply: str | None = None) -> EmotionState:
        """Реакция на фразу: затухание → оценка → применить → сохранить."""
        state = self.current()
        delta = self.appraisal.appraise(text, previous_reply=previous_reply)
        state = self.emotions.apply(state, delta)
        self.repo.save(state)
        return state

    def describe(self, state: EmotionState) -> str:
        """Блок состояния для модели."""
        return self.emotions.describe(state)
