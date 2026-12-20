import time
from collections.abc import Iterator

from fastapi.testclient import TestClient

from app.api.server import create_app
from app.core.emotion_engine import EmotionEngine
from app.core.hippocampus import Hippocampus
from app.models.emotion import EmotionDelta
from app.services.emotion_service_impl import EmotionServiceImpl
from app.services.interfaces.ollama_service import OllamaService
from tests.test_emotion_engine import FixedAppraisal, MemoryRepo
from tests.test_emotion_service import CONFIG


class FakeOllama(OllamaService):
    """Отвечает заранее заданными кусками, с паузой между ними."""

    model = "fake"
    host = "http://fake"

    def __init__(self, chunks: list[str], delay: float = 0.0) -> None:
        self.chunks = chunks
        self.delay = delay

    def is_alive(self) -> bool:
        return True

    def list_models(self) -> list[str]:
        return [self.model]

    def chat(self, messages, format=None, options=None) -> str:
        return "".join(self.chunks)

    def chat_stream(self, messages) -> Iterator[str]:
        for chunk in self.chunks:
            time.sleep(self.delay)
            yield chunk


def make_client(chunks: list[str], delay: float = 0.0, delta: EmotionDelta = EmotionDelta()):
    engine = EmotionEngine(EmotionServiceImpl(CONFIG), MemoryRepo(), FixedAppraisal(delta))
    hippo = Hippocampus(llm=FakeOllama(chunks, delay), system_prompt="sys", emotions=engine)
    return TestClient(create_app(hippo)), hippo


def read_until_done(ws) -> list[dict]:
    messages = []
    while True:
        messages.append(ws.receive_json())
        if messages[-1]["type"] in ("done", "error"):
            return messages


def test_health():
    client, _ = make_client(["hi"])
    assert client.get("/health").json() == {"ok": True, "model": "fake"}


def test_chat_streams_emotions_chunks_done():
    client, hippo = make_client(["Don't ", "call ", "me ", "that!"], delta=EmotionDelta(irritation=0.5))
    with client.websocket_connect("/ws") as ws:
        ws.send_json({"type": "chat", "text": "Hey Christina!"})
        messages = read_until_done(ws)

    assert messages[0]["type"] == "emotions"
    assert messages[0]["mood"] == "irritation"
    assert "".join(m["text"] for m in messages if m["type"] == "chunk") == "Don't call me that!"
    assert messages[-1] == {"type": "done", "cancelled": False}
    assert [m["content"] for m in hippo.history] == ["Hey Christina!", "Don't call me that!"]


def test_cancel_stops_and_keeps_partial_answer():
    client, hippo = make_client([f"w{i} " for i in range(100)], delay=0.02)
    with client.websocket_connect("/ws") as ws:
        ws.send_json({"type": "chat", "text": "Tell me a long story"})
        assert ws.receive_json()["type"] == "emotions"
        assert ws.receive_json()["type"] == "chunk"
        ws.send_json({"type": "cancel"})
        messages = read_until_done(ws)

    assert messages[-1] == {"type": "done", "cancelled": True}
    answer = hippo.history[-1]["content"]
    assert answer.startswith("w0 ") and len(answer.split()) < 100


def test_second_chat_while_answering_is_refused():
    client, _ = make_client([f"w{i} " for i in range(20)], delay=0.02)
    with client.websocket_connect("/ws") as ws:
        ws.send_json({"type": "chat", "text": "first"})
        assert ws.receive_json()["type"] == "emotions"
        ws.send_json({"type": "chat", "text": "second"})
        messages = read_until_done(ws)  # error приходит раньше done
    assert any(m["type"] == "error" for m in messages)


def test_reset_and_emotions():
    client, hippo = make_client(["ok"])
    with client.websocket_connect("/ws") as ws:
        ws.send_json({"type": "chat", "text": "hi"})
        read_until_done(ws)
        ws.send_json({"type": "reset"})
        assert ws.receive_json() == {"type": "reset"}
        ws.send_json({"type": "emotions"})
        reply = ws.receive_json()
    assert hippo.history == []
    assert reply["type"] == "emotions" and set(reply["state"]) == set(CONFIG.baseline.model_dump())


def test_invalid_message_gives_error_and_keeps_connection():
    client, _ = make_client(["ok"])
    with client.websocket_connect("/ws") as ws:
        ws.send_json({"type": "dance"})
        assert ws.receive_json()["type"] == "error"
        ws.send_json({"type": "chat", "text": "hi"})
        assert read_until_done(ws)[-1]["type"] == "done"
