import logging

from app.models.emotion import EMOTION_NAMES, EmotionDelta
from app.models.message import Message
from app.services.interfaces.appraisal_service import AppraisalService
from app.services.interfaces.llm_service import LlmService

log = logging.getLogger("hippocampus.appraisal")

# JSON-схема для параметра format: модель может ответить только таким объектом.
DELTA_SCHEMA: dict = {
    "type": "object",
    "properties": {name: {"type": "number", "minimum": -1, "maximum": 1} for name in EMOTION_NAMES},
    "required": list(EMOTION_NAMES),
}


class AppraisalServiceImpl(AppraisalService):
    def __init__(self, llm: LlmService, prompt: str, temperature: float = 0.0) -> None:
        self.llm = llm
        self.system: Message = {"role": "system", "content": prompt}
        # 0 — одна и та же фраза всегда даёт одну и ту же оценку.
        self.options = {"temperature": temperature}

    def appraise(self, text: str, previous_reply: str | None = None) -> EmotionDelta:
        user = f"User message: {text}"
        if previous_reply:
            user = f"Kurisu's previous reply: {previous_reply}\n{user}"

        try:
            raw = self.llm.chat(
                [self.system, {"role": "user", "content": user}],
                format=DELTA_SCHEMA,
                options=self.options,
            )
            delta = EmotionDelta.model_validate_json(raw)
        except Exception:
            # Оценка — не главное: без неё Курису всё равно ответит, просто без реакции.
            log.warning("Оценка фразы не удалась, эмоции не меняются", exc_info=True)
            return EmotionDelta()

        log.debug("appraisal: %s", delta)
        return delta
