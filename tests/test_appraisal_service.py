from collections.abc import Iterator

import pytest

from app.models.emotion import EmotionDelta
from app.services.appraisal_service_impl import DELTA_SCHEMA, AppraisalServiceImpl
from app.services.interfaces.llm_service import LlmService


class FakeLlm(LlmService):
    """LLM-заглушка: отдаёт заранее заданный ответ и запоминает запрос."""

    model = "fake"

    def __init__(self, answer: str | Exception) -> None:
        self.answer = answer
        self.calls: list[dict] = []

    def is_alive(self) -> bool:
        return True

    def chat(self, messages, format=None, options=None) -> str:
        self.calls.append({"messages": messages, "format": format, "options": options})
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer

    def chat_stream(self, messages) -> Iterator[str]:
        yield from ()


def test_parses_model_answer():
    llm = FakeLlm('{"happiness": 0.1, "irritation": 0.6, "curiosity": 0, "embarrassment": 0.2}')
    delta = AppraisalServiceImpl(llm, "prompt").appraise("Hey Christina!")
    assert delta == EmotionDelta(happiness=0.1, irritation=0.6, embarrassment=0.2)


def test_sends_schema_temperature_and_prompt():
    llm = FakeLlm("{}")
    AppraisalServiceImpl(llm, "rate it").appraise("hi")
    call = llm.calls[0]
    assert call["format"] is DELTA_SCHEMA
    assert call["options"] == {"temperature": 0.0}
    assert call["messages"][0] == {"role": "system", "content": "rate it"}
    assert call["messages"][1]["content"] == "User message: hi"


def test_previous_reply_goes_into_request():
    llm = FakeLlm("{}")
    AppraisalServiceImpl(llm, "p").appraise("yes", previous_reply="Shall we test it?")
    assert llm.calls[0]["messages"][1]["content"] == "Kurisu's previous reply: Shall we test it?\nUser message: yes"


def test_out_of_range_values_are_clamped():
    delta = AppraisalServiceImpl(FakeLlm('{"irritation": 3, "happiness": -9}'), "p").appraise("x")
    assert delta.irritation == 1.0 and delta.happiness == -1.0


@pytest.mark.parametrize("answer", ["not json", '{"irritation": "very"}', ConnectionError("down")])
def test_any_failure_gives_zero_delta(answer):
    assert AppraisalServiceImpl(FakeLlm(answer), "p").appraise("x") == EmotionDelta()
