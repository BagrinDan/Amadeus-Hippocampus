from datetime import datetime, timezone

import pytest

from app.core.emotion_engine import EmotionEngine
from app.models.emotion import EmotionDelta, EmotionState
from app.services.emotion_service_impl import EmotionServiceImpl
from app.services.interfaces.appraisal_service import AppraisalService
from app.services.interfaces.emotion_repository import EmotionRepository
from tests.test_emotion_service import CONFIG


class MemoryRepo(EmotionRepository):
    """Хранилище в памяти вместо JSON-файла."""

    def __init__(self) -> None:
        self.state = EmotionState(**CONFIG.baseline.model_dump(), updated_at=datetime.now(timezone.utc))
        self.saves = 0

    def load(self) -> EmotionState:
        return self.state

    def save(self, state: EmotionState) -> None:
        self.state = state
        self.saves += 1


class FixedAppraisal(AppraisalService):
    """Всегда возвращает заданную оценку и запоминает, что спросили."""

    def __init__(self, delta: EmotionDelta) -> None:
        self.delta = delta
        self.calls: list[tuple[str, str | None]] = []

    def appraise(self, text: str, previous_reply: str | None = None) -> EmotionDelta:
        self.calls.append((text, previous_reply))
        return self.delta


def make(delta: EmotionDelta = EmotionDelta()) -> tuple[EmotionEngine, MemoryRepo, FixedAppraisal]:
    repo, appraisal = MemoryRepo(), FixedAppraisal(delta)
    return EmotionEngine(EmotionServiceImpl(CONFIG), repo, appraisal), repo, appraisal


def test_react_applies_delta_and_saves():
    engine, repo, appraisal = make(EmotionDelta(irritation=0.5))
    state = engine.react("Hey Christina!", previous_reply="Hello.")
    assert state.irritation == pytest.approx(0.30 + 0.5 * 1.2, abs=1e-3)
    assert repo.saves == 1 and repo.state == state
    assert appraisal.calls == [("Hey Christina!", "Hello.")]


def test_mood_follows_reaction():
    engine, _, _ = make(EmotionDelta(embarrassment=0.4))
    assert engine.mood() is None
    engine.react("You're cute")
    assert engine.mood() == "embarrassment"


def test_current_does_not_save():
    engine, repo, _ = make()
    engine.current()
    engine.mood()
    assert repo.saves == 0
