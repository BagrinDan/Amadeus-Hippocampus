import math
from datetime import datetime, timezone

from app.models.emotion import EMOTION_NAMES, EmotionConfig, EmotionState
from app.services.interfaces.emotion_service import EmotionService


class EmotionServiceImpl(EmotionService):
    def __init__(self, config: EmotionConfig, mood_threshold: float = 0.15) -> None:
        self.config = config
        # Насколько эмоция должна подняться над baseline, чтобы считаться заметной.
        self.mood_threshold = mood_threshold

    def decay(self, state: EmotionState, now: datetime | None = None) -> EmotionState:
        now = now or datetime.now(timezone.utc)
        # Отрицательное Δt (перевели часы, правили файл руками) считаем нулём.
        minutes = max(0.0, (now - state.updated_at).total_seconds() / 60)

        baseline = self.config.baseline
        rates = self.config.decay_rate
        lo, hi = self.config.bounds.min, self.config.bounds.max

        values: dict[str, float] = {}
        for name in EMOTION_NAMES:
            base = getattr(baseline, name)
            current = getattr(state, name)
            # v = baseline + (v − baseline) · e^(−decay_rate · Δt)
            v = base + (current - base) * math.exp(-getattr(rates, name) * minutes)
            values[name] = min(hi, max(lo, v))

        return EmotionState(**values, updated_at=now)

    def dominant(self, state: EmotionState) -> str | None:
        # Считаем по подъёму над baseline, а не по абсолютному значению:
        # иначе любопытство (baseline 0.70) побеждало бы всегда.
        rises = {name: getattr(state, name) - getattr(self.config.baseline, name) for name in EMOTION_NAMES}
        name, rise = max(rises.items(), key=lambda kv: kv[1])
        return name if rise >= self.mood_threshold else None
