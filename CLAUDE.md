# Hippocampus

Ядро системы **Amadeus** — серверная «голова» с локальной LLM, эмоциями и (позже) операциями: курсы валют, мониторинг интернета и т.п.
Персонаж — Макисе Курису («Врата Штейна»).

Система из трёх проектов, здесь только первый:
- **Hippocampus** (этот репозиторий) — ядро на сервере.
- **SalieriW** — веб-клиент, **SalieriD** — десктоп-клиент со встроенной запасной моделью. Подключаются к Hippocampus по Tailscale через WebSocket API (`app/api/`).

## Общение

- Отвечать пользователю **по-русски**. Комментарии и docstring в коде — тоже по-русски.
- Промпты для модели (system prompt, блок состояния, appraisal) — **по-английски**: этот же формат пойдёт в датасет для файнтюна.
- Пользователь учится архитектуре и часто спрашивает «зачем». Объяснять коротко, со схемой потока данных, а не просто делать.
- **Работать порциями.** Перед любой задачей больше пары правок — сначала краткий план (пронумерованные шаги). Затем делать по одной порции (один-два шага), после каждой коротко сказать, что сделано, и остановиться: дальше — когда пользователь скажет. Не делать всю задачу одним заходом, даже если понятно, как.
- Не менять системные и пользовательские конфиги (fish config, systemd, `/etc`) без спроса. Команды с `sudo` пользователь выполняет сам.

## Модель

- Сейчас `qwen3.5:0.8b` — **только затычка**, проверить, что пайплайн отвечает. Не оценивать по ней качество характера и appraisal, не подстраивать под неё промпты.
- Потом будет своя модель — файнтюн 7B. Видеокарта 4 GB, поэтому лишние вызовы большой модели дороги; учитывать это при новых LLM-вызовах (например, appraisal может остаться на маленькой модели).
- qwen3.5 — «думающая» модель: `think=false` по умолчанию, иначе ответ пустой (всё уходит в thinking).

## Запуск

```bash
.venv/bin/python -m app.main                          # CLI
.venv/bin/python -m app.server                        # WebSocket-сервер для Salieri
env -u OLLAMA_HOST .venv/bin/python -m pytest -q tests  # тесты
```

- Python 3.11, venv в `.venv`, зависимости в `req.txt`.
- **`env -u OLLAMA_HOST`**: в окружении процесса может висеть старая переменная `OLLAMA_HOST` без `http://`, которая перебивает `.env`. В обычном терминале пользователя её нет.
- Ollama — systemd-сервис `ollama.service`, слушает **только** Tailscale IP `100.120.55.116:11434` (override в `/etc/systemd/system/ollama.service.d/override.conf`). `127.0.0.1` отказывает — это нормально. Адрес задаётся в `.env` (`OLLAMA_HOST`).
- Пробовать CLI на копии данных, а не на `data/`: `HIPPO_DATA_DIR=<scratchpad>/data`. Каждое сообщение перезаписывает `data/emotions/current_emotions.json`.

## Архитектура

```
main.py          только: build_hippocampus() → CliServiceImpl(hippo).run()
server.py        только: build_api() → uvicorn.run()
bootstrap.py     composition root: единственный, кто читает config и создаёт реализации
config/          pydantic-settings: OllamaSettings (OLLAMA_*), PathsSettings (HIPPO_*), ApiSettings (HIPPO_API_*)
api/server.py    FastAPI: GET /health, WS /ws — второй вход рядом с CLI, без логики диалога
core/            оркестраторы без собственной логики
  hippocampus.py   фасад: история диалога, порядок шагов в ask(), сборка messages
  emotion_engine.py  эмоции: decay → appraise → apply → save
services/        реализации *Impl; интерфейсы в services/interfaces/
models/          pydantic-модели и TypedDict (message.py, ws.py — протокол WebSocket, emotion/ — по классу на модуль)
helper/          тексты и константы (cli_text.py: HELP, FACES)
data/            system_prompts/, emotions/, memory/
```

Поток: `CLI или API → Hippocampus → EmotionEngine (EmotionService, EmotionRepository, AppraisalService) + LlmService → Ollama`.
Нижние слои ничего не знают о верхних. API и CLI — равноправные входы, оба вызывают `hippo.ask()`.

## API (WebSocket)

- Протокол в `models/ws.py`, у каждого сообщения поле `type`.
- Аутентификации пока **нет** (отложена). План: бэкенд SalieriW (Azure, логин/регистрация) выдаёт JWT, Hippocampus проверяет его первым сообщением открытым ключом. Токен не передавать в URL — uvicorn пишет URL в лог.
- Клиент: `chat`, `cancel`, `reset`, `emotions`. Сервер: `emotions` (сразу после оценки фразы), `chunk`…, `done {cancelled}`, `reset`, `error`.
- История диалога **общая** для всех клиентов (одна Курису), эмоции общие. `asyncio.Lock` — одновременно отвечает только один; второй `chat` в том же подключении во время ответа → `error`.
- Hippocampus синхронный → вызовы через `run_in_threadpool`. Отмена: закрыть генератор `ask()` — обрывает запрос к Ollama, часть ответа остаётся в истории.

Иерархия LLM: `BaseService (is_alive) → LlmService (model, chat, chat_stream) → OllamaService (host, list_models) → OllamaServiceImpl`.

## Правила кода

- **Интерфейс + Impl** (как в Java/Spring): ABC в `services/interfaces/<name>.py`, реализация в `services/<name>_impl.py`.
- **Интерфейсы минимальные** (ISP): только то, что вызывают снаружи. Внутренние методы — приватные `_name`.
- **DI через конструктор.** Сервисы и core не импортируют `app.config` и не читают `.env`/файлы сами — всё приходит из `bootstrap.py`.
- `core/` только оркестрирует; формулы и I/O — в сервисах. `EmotionService` — чистая математика (без файлов и сети), так его и держать.
- Модели данных — в `models/`, не внутри интерфейсов. Если пакет разрастается — делить на модули, наружу отдавать через `__init__.py`.
- Пути — только через `PathsSettings`.
- Тесты — pytest в `tests/`, внешние зависимости заменять заглушками (FakeLlm, MemoryRepo), без сети.
- Не добавлять функции и рефакторинг сверх запроса; предлагать отдельно.

## Эмоции

- `base_emotions.json` — характер: baseline, reactivity, decay_rate (в минуту), bounds. `current_emotions.json` — текущее состояние с `updated_at` (обязательно с часовым поясом).
- Затухание ленивое, по времени с `updated_at`: `v = baseline + (v − baseline)·e^(−decay_rate·Δt_мин)`.
- Appraisal: отдельный запрос к LLM с JSON-схемой в `format` и `temperature: 0` → `EmotionDelta` (−1..1) → `v + delta × reactivity`, обрезка по bounds. При ошибке — нулевая дельта, ответ всё равно идёт.
- Блок состояния (`describe`) — system-сообщение прямо перед последней фразой пользователя, в историю **не** пишется. Формат фиксированный (он же для датасета).
- `dominant()` — по подъёму над baseline, а не по значению; порог 0.15. Лицо в CLI — `FACES` в `helper/cli_text.py`.

## Статус

Готово: CLI, конфиг, bootstrap, эмоции этапы 0–3 (модели, затухание, блок состояния, appraisal), EmotionEngine, WebSocket API.

Дальше (по эмоциям):
- этап 5 — параметры генерации (temperature и т.п.) от настроения;
- CLI: `/mood reset` и мелочи.

Потом: уведомления от сервера по WebSocket (операции, мониторинг), голос, память (`data/memory`), запись диалогов в формате датасета для файнтюна.

Открытые вопросы: оставить 4 эмоции или добавить (sadness, trust); вынести `current_emotions.json` в `.gitignore`.

## Git

- Ветка фич (сейчас `feature/emot`), основная — `main`. Remote по SSH.
- Коммитить только по просьбе пользователя; по одному коммиту на законченный шаг.
- `.env`, `plan.txt`, `req.txt` в `.gitignore`. `app/assets/*.png` — арт из игры, в публичный репозиторий не коммитить.
