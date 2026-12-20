from fastapi import APIRouter
from starlette.concurrency import run_in_threadpool

from app.core.hippocampus import Hippocampus


class HealthController:
    """GET /health — жив ли Hippocampus, доступна ли Ollama и модель."""

    def __init__(self, hippo: Hippocampus) -> None:
        self.hippo = hippo
        self.router = APIRouter()
        self.router.add_api_route("/health", self.health, methods=["GET"])

    async def health(self) -> dict:
        # check() синхронный (HTTP к Ollama) → в пуле потоков, чтобы не блокировать сервер.
        ok = await run_in_threadpool(self.hippo.check)
        return {"ok": ok, "model": self.hippo.model}
