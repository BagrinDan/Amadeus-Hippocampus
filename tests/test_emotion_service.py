from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from app.config import PathsSettings
from app.models.emotion import EmotionConfig, EmotionDelta, EmotionState
from app.services.emotion_service_impl import EmotionServiceImpl

T0 = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)

CONFIG = EmotionConfig.model_validate({
    "baseline": {"happiness": 0.45, "irritation": 0.30, "curiosity": 0.70, "embarrassment": 0.20},
    "reactivity": {"happiness": 0.5, "irritation": 1.2, "curiosity": 0.8, "embarrassment": 1.5},
    "decay_rate": {"happiness": 0.05, "irritation": 0.10, "curiosity": 0.05, "embarrassment": 0.15},
})


def state(**overrides: float) -> EmotionState:
    values = CONFIG.baseline.model_dump() | overrides
    return EmotionState(**values, updated_at=T0)


@pytest.fixture
def service() -> EmotionServiceImpl:
    return EmotionServiceImpl(CONFIG)


def test_no_time_passed_nothing_changes(service):
    s = state(irritation=0.9)
    assert service.decay(s, now=T0).irritation == pytest.approx(0.9)


def test_half_life(service):
    # ln2 / 0.10 ≈ 6.93 мин — отклонение 0.6 должно уменьшиться вдвое до 0.3 → 0.30 + 0.30
    s = state(irritation=0.9)
    after = service.decay(s, now=T0 + timedelta(minutes=6.931))
    assert after.irritation == pytest.approx(0.6, abs=1e-3)


def test_long_time_returns_to_baseline(service):
    s = state(irritation=0.9, happiness=0.0, embarrassment=1.0)
    after = service.decay(s, now=T0 + timedelta(days=3))
    assert after.model_dump(exclude={"updated_at"}) == pytest.approx(CONFIG.baseline.model_dump())


def test_below_baseline_rises_back(service):
    after = service.decay(state(happiness=0.0), now=T0 + timedelta(minutes=30))
    assert 0.0 < after.happiness < CONFIG.baseline.happiness


def test_negative_dt_is_ignored(service):
    s = state(irritation=0.9)
    assert service.decay(s, now=T0 - timedelta(hours=1)).irritation == pytest.approx(0.9)


def test_updated_at_moves_and_original_untouched(service):
    s = state(irritation=0.9)
    now = T0 + timedelta(minutes=10)
    after = service.decay(s, now=now)
    assert after.updated_at == now
    assert s.irritation == 0.9 and s.updated_at == T0


def test_decay_is_additive_in_time(service):
    # 10 мин одним шагом == 5 + 5 мин: затухание не зависит от того, как часто его считать
    s = state(irritation=0.9, embarrassment=0.8)
    once = service.decay(s, now=T0 + timedelta(minutes=10))
    twice = service.decay(service.decay(s, now=T0 + timedelta(minutes=5)), now=T0 + timedelta(minutes=10))
    assert once.irritation == pytest.approx(twice.irritation)
    assert once.embarrassment == pytest.approx(twice.embarrassment)


def test_naive_datetime_rejected():
    with pytest.raises(ValidationError):
        EmotionState(**CONFIG.baseline.model_dump(), updated_at=datetime(2026, 12, 20, 12, 0))


def test_project_json_files_are_valid():
    EmotionConfig.model_validate_json((PathsSettings().emotions_dir / "base_emotions.json").read_text())
    EmotionState.model_validate_json((PathsSettings().emotions_dir / "current_emotions.json").read_text())


# --- dominant: самая заметная эмоция ---

def test_dominant_calm_on_baseline(service):
    assert service.dominant(state()) is None


def test_dominant_picks_biggest_rise_not_biggest_value(service):
    # curiosity 0.75 по значению больше, но поднялась над baseline (0.70) всего на 0.05
    assert service.dominant(state(curiosity=0.75, irritation=0.6)) == "irritation"


def test_dominant_below_threshold_is_calm(service):
    assert service.dominant(state(embarrassment=0.30)) is None  # +0.10 < 0.15


def test_dominant_ignores_drops_below_baseline(service):
    assert service.dominant(state(happiness=0.0)) is None


# --- describe: блок состояния для модели ---

def test_describe_lists_all_emotions_with_levels(service):
    text = service.describe(state(irritation=0.85))
    assert text.startswith("[Current emotional state]")
    assert "irritation: very high (0.85)" in text
    assert "happiness: moderate (0.45)" in text
    assert "curiosity: high (0.70)" in text
    assert "embarrassment: low (0.20)" in text
    assert "Dominant: irritation." in text


def test_describe_calm(service):
    assert service.describe(state()).endswith("Dominant: none. You are calm.")


@pytest.mark.parametrize("value, word", [
    (0.0, "very low"), (0.19, "very low"), (0.2, "low"), (0.5, "moderate"),
    (0.6, "high"), (0.79, "high"), (0.8, "very high"), (1.0, "very high"),
])
def test_level_words(service, value, word):
    assert service._level(value) == word


# --- apply: реакция на фразу ---

def test_apply_scales_by_reactivity(service):
    # irritation: 0.30 + 0.25 · 1.2 = 0.60; happiness: 0.45 − 0.2 · 0.5 = 0.35
    after = service.apply(state(), EmotionDelta(irritation=0.25, happiness=-0.2))
    assert after.irritation == pytest.approx(0.60)
    assert after.happiness == pytest.approx(0.35)
    assert after.curiosity == pytest.approx(CONFIG.baseline.curiosity)


def test_apply_clamps_to_bounds(service):
    after = service.apply(state(), EmotionDelta(embarrassment=1.0, happiness=-1.0))
    assert after.embarrassment == 1.0  # 0.20 + 1.5
    assert after.happiness == 0.0      # 0.45 − 0.5 → не ниже 0


def test_apply_zero_delta_changes_nothing_and_keeps_time(service):
    s = state(irritation=0.9)
    after = service.apply(s, EmotionDelta())
    assert after == s
