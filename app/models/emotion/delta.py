from pydantic import BaseModel, ConfigDict, field_validator


class EmotionDelta(BaseModel):
    """Насколько фраза пользователя меняет каждую эмоцию: от −1 до 1, 0 — без изменений.

    Это «сырая» оценка модели; до применения умножается на reactivity.
    """

    model_config = ConfigDict(extra="ignore")  # маленькая модель может добавить лишние поля

    happiness: float = 0.0
    irritation: float = 0.0
    curiosity: float = 0.0
    embarrassment: float = 0.0

    @field_validator("*")
    @classmethod
    def _clamp(cls, v: float) -> float:
        # Модель не всегда соблюдает диапазон из схемы — обрезаем, а не падаем.
        return max(-1.0, min(1.0, v))
