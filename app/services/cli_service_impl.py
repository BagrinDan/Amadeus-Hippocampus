import readline  # noqa: F401  — стрелки и история ввода в input()
from collections.abc import Iterable

from app.core.hippocampus import Hippocampus
from app.services.cli_banner import render_banner
from app.services.interfaces.cli_service import CliService

# Лицо Курису по самой заметной эмоции (None — спокойна).
FACES: dict[str | None, str] = {
    "irritation": "(¬_¬)",
    "embarrassment": "(〃>_<;〃)",
    "happiness": "(・∀・)",
    "curiosity": "(・o・)?",
    None: "(￣ー￣)",
}

HELP = """Команды:
  /help      — эта справка
  /emotions  — текущее состояние эмоций
  /clear     — забыть историю диалога
  /exit      — выход (или Ctrl+D)
Ctrl+C во время ответа — прервать генерацию."""


class CliServiceImpl(CliService):
    def __init__(self, hippocampus: Hippocampus, user_prompt: str = "you> ") -> None:
        self.hippo = hippocampus
        self.user_prompt = user_prompt

    def run(self) -> int:
        if not self.hippo.check():
            return 1

        self.write(render_banner(self.hippo.model))
        while (text := self.read()) is not None:
            text = text.strip()
            if not text:
                continue
            if text.startswith("/"):
                if not self._command(text):
                    break
                continue
            answer = self.hippo.ask(text)  # эмоции обновляются здесь, до ответа
            self.write_stream(answer)

        self.write("Пока.")
        return 0

    def read(self) -> str | None:
        try:
            return input(self.user_prompt)
        except (EOFError, KeyboardInterrupt):
            print()
            return None

    def write(self, text: str) -> None:
        print(text)

    def write_stream(self, chunks: Iterable[str]) -> None:
        print(self._bot_prompt(), end="", flush=True)
        try:
            for chunk in chunks:
                print(chunk, end="", flush=True)
        except KeyboardInterrupt:
            print(" [прервано]", end="")
        print()

    def _command(self, text: str) -> bool:
        """Выполнить команду. False — выйти из цикла."""
        match text.split()[0].lower():
            case "/exit" | "/quit":
                return False
            case "/emotions":
                self._show_emotions()
            case "/clear":
                self.hippo.reset()
                self.write("История очищена.")
            case "/help":
                self.write(HELP)
            case other:
                self.write(f"Неизвестная команда {other}. /help — список команд.")
        return True

    def _bot_prompt(self) -> str:
        return f"[Kurisu {FACES.get(self.hippo.mood(), FACES[None])}] "

    def _show_emotions(self) -> None:
        state = self.hippo.emotion_state()
        mood = self.hippo.mood()
        for name, value in state.model_dump(exclude={"updated_at"}).items():
            bar = "█" * round(value * 20)
            mark = "  ← сейчас" if name == mood else ""
            self.write(f"  {name:<14} {value:4.2f} {bar:<20}{mark}")
        self.write(f"  лицо: {FACES.get(mood, FACES[None])}")
