from datetime import datetime, timezone

from app.models.emotion import EmotionState, Emotions
from app.services.emotion_repository_impl import JsonEmotionRepository

BASELINE = Emotions(happiness=0.45, irritation=0.30, curiosity=0.70, embarrassment=0.20)


def test_missing_file_gives_baseline(tmp_path):
    state = JsonEmotionRepository(tmp_path / "current.json", BASELINE).load()
    assert state.model_dump(exclude={"updated_at"}) == BASELINE.model_dump()
    assert state.updated_at.tzinfo is not None


def test_save_then_load_roundtrip(tmp_path):
    repo = JsonEmotionRepository(tmp_path / "sub" / "current.json", BASELINE)
    saved = EmotionState(**BASELINE.model_dump() | {"irritation": 0.9},
                         updated_at=datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc))
    repo.save(saved)
    assert repo.load() == saved
    assert not list((tmp_path / "sub").glob(".emotions-*"))  # временный файл не остался
