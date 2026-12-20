"""Запуск сервера для SalieriW / SalieriD: python -m app.server"""
import logging

import uvicorn

from app.bootstrap import build_api

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)


def main() -> None:
    app, settings = build_api()
    uvicorn.run(app, host=settings.host, port=settings.port, log_config=None)


if __name__ == "__main__":
    main()
