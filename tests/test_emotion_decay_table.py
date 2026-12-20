"""Как остывают эмоции на настоящем base_emotions.json.

Таблица видна с флагом -s:
    python -m pytest tests/test_emotion_decay_table.py -s
"""
import math
from datetime import datetime, timedelta, timezone

import pytest

from app.config import PathsSettings
from app.models.emotion import EMOTION_NAMES, EmotionConfig, EmotionState
from app.services.emotion_service_impl import EmotionServiceImpl

MINUTES = (0, 1, 5, 10, 15, 30, 60, 120)


@pytest.fixture
def cfg() -> EmotionConfig:
    return EmotionConfig.model_validate_json((PathsSettings().emotions_dir / "base_emotions.json").read_text())


@pytest.fixture
def start() -> EmotionState:
    # Сильно отклоняем каждую эмоцию от baseline (вверх или вниз).
    return EmotionState(
        happiness=0.0,
        irritation=0.9,
        curiosity=0.2,
        embarrassment=1.0,
        updated_at=datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc),
    )


def print_table(cfg: EmotionConfig, rows: list[tuple[int, EmotionState]]) -> None:
    print()
    print("baseline:", "  ".join(f"{n}={getattr(cfg.baseline, n):.2f}" for n in EMOTION_NAMES))
    print("полураспад:", "  ".join(
        f"{n}={math.log(2) / r:.1f} мин" if (r := getattr(cfg.decay_rate, n)) else f"{n}=∞"
        for n in EMOTION_NAMES
    ))
    print(f"{'прошло':>8} | " + " | ".join(f"{n:>13}" for n in EMOTION_NAMES))
    print("-" * (11 + 16 * len(EMOTION_NAMES)))
    for minutes, s in rows:
        print(f"{minutes:>4} мин | " + " | ".join(f"{getattr(s, n):13.2f}" for n in EMOTION_NAMES))


def test_emotions_cool_down_to_baseline(cfg, start):
    service = EmotionServiceImpl(cfg)
    rows = [(m, service.decay(start, now=start.updated_at + timedelta(minutes=m))) for m in MINUTES]
    print_table(cfg, rows)

    for name in EMOTION_NAMES:
        base = getattr(cfg.baseline, name)
        distances = [abs(getattr(s, name) - base) for _, s in rows]

        # С каждым шагом эмоция не удаляется от baseline...
        assert all(a >= b for a, b in zip(distances, distances[1:])), f"{name}: {distances}"
        # ...и никогда не перескакивает через него на другую сторону.
        side = math.copysign(1, getattr(start, name) - base)
        assert all(math.copysign(1, getattr(s, name) - base) == side or d < 1e-9
                   for (_, s), d in zip(rows, distances)), name

        # За 2 часа все эмоции с ненулевым decay_rate практически вернулись к характеру.
        if getattr(cfg.decay_rate, name) > 0:
            assert distances[-1] < 0.02, f"{name} через 120 мин: {getattr(rows[-1][1], name):.3f}"
