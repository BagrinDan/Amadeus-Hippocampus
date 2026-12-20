import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from app.models.emotion import EmotionState, Emotions
from app.services.interfaces.emotion_repository import EmotionRepository


class JsonEmotionRepository(EmotionRepository):
    def __init__(self, path: Path, baseline: Emotions) -> None:
        self.path = path
        self.baseline = baseline

    def load(self) -> EmotionState:
        if not self.path.is_file():
            return EmotionState(**self.baseline.model_dump(), updated_at=datetime.now(timezone.utc))
        return EmotionState.model_validate_json(self.path.read_text(encoding="utf-8"))

    def save(self, state: EmotionState) -> None:
        # Пишем во временный файл и подменяем: при падении посреди записи старый файл уцелеет.
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=".emotions-", suffix=".json")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(state.model_dump_json(indent=2) + "\n")
            os.replace(tmp, self.path)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise
