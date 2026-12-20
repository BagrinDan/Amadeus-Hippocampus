"""API для SalieriW / SalieriD: WebSocket-чат и проверка здоровья.

Второй вход в Hippocampus рядом с CLI. Логики диалога здесь нет — только перевод
сообщений WebSocket в вызовы Hippocampus и обратно.

Hippocampus синхронный (httpx, файлы), поэтому его вызовы идут в пуле потоков,
чтобы не блокировать остальные подключения.
"""
import asyncio
import logging
from collections.abc import Iterator

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, ValidationError
from starlette.concurrency import run_in_threadpool

from app.api.controllers.health_controller import HealthController
from app.core.hippocampus import Hippocampus
from app.models.ws import *

log = logging.getLogger("hippocampus.api")


# TODO: Need to rework this shit in a future

def create_app(hippo: Hippocampus) -> FastAPI:
    app = FastAPI(title="Hippocampus")

    dialog_lock = asyncio.Lock()

    app.include_router(HealthController(hippo).router)

    @app.websocket("/ws")
    async def ws(websocket: WebSocket) -> None:
        await websocket.accept()
        log.info("Клиент подключился: %s", websocket.client)
        await Connection(websocket, hippo, dialog_lock).serve()
        log.info("Клиент отключился: %s", websocket.client)

    return app


class Connection:
    """Одно WebSocket-подключение: читает команды, ведёт текущую генерацию."""

    def __init__(self, websocket: WebSocket, hippo: Hippocampus, dialog_lock: asyncio.Lock) -> None:
        self.ws = websocket
        self.hippo = hippo
        self.lock = dialog_lock
        self.generation: asyncio.Task | None = None
        self.cancel_requested = asyncio.Event()

    async def serve(self) -> None:
        try:
            while True:
                raw = await self.ws.receive_text()
                try:
                    message = client_message.validate_json(raw)
                except ValidationError as e:
                    await self._send(ErrorOut(message=f"Неверное сообщение: {e.errors()[0]['msg']}"))
                    continue
                await self._handle(message)
        except WebSocketDisconnect:
            pass
        finally:
            # Клиент ушёл посреди ответа — останавливаем генерацию.
            task = self.generation
            if task is not None and not task.done():
                self.cancel_requested.set()
                await task

    async def _handle(self, message: BaseModel) -> None:
        match message:
            case ChatIn(text=text):
                if self._busy():
                    await self._send(ErrorOut(message="Курису ещё отвечает. Дождись done или отправь cancel."))
                else:
                    self.cancel_requested.clear()
                    self.generation = asyncio.create_task(self._chat(text))
            case CancelIn():
                if self._busy():
                    self.cancel_requested.set()
            case ResetIn():
                async with self.lock:
                    self.hippo.reset()
                await self._send(ResetOut())
            case EmotionsIn():
                await self._send(await self._emotions())

    async def _chat(self, text: str) -> None:
        async with self.lock:
            try:
                # ask() сразу оценивает фразу и обновляет эмоции (долго: запрос к LLM).
                answer: Iterator[str] = await run_in_threadpool(self.hippo.ask, text)
                await self._send(await self._emotions())

                cancelled = False
                while (chunk := await run_in_threadpool(next, answer, None)) is not None:
                    if self.cancel_requested.is_set():
                        cancelled = True
                        break
                    await self._send(ChunkOut(text=chunk))
                # Закрываем генератор: обрывает запрос к Ollama, часть ответа сохраняется в истории.
                await run_in_threadpool(answer.close)
                await self._send(DoneOut(cancelled=cancelled))
            except WebSocketDisconnect:
                pass
            except Exception:
                log.exception("Ошибка при ответе")
                await self._send(ErrorOut(message="Внутренняя ошибка при ответе"))

    async def _emotions(self) -> EmotionsOut:
        state = await run_in_threadpool(self.hippo.emotion_state)
        mood = await run_in_threadpool(self.hippo.mood)
        return EmotionsOut(mood=mood, state=state.model_dump(exclude={"updated_at"}))

    async def _send(self, message: BaseModel) -> None:
        try:
            await self.ws.send_text(message.model_dump_json())
        except (WebSocketDisconnect, RuntimeError):
            # Клиент уже отключился — отправлять некуда.
            self.cancel_requested.set()

    def _busy(self) -> bool:
        return self.generation is not None and not self.generation.done()
