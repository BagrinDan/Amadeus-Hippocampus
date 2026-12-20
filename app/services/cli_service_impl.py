import readline  # noqa: F401  — стрелки и история ввода в input()
from collections.abc import Iterable

from app.hippocampus import Hippocampus
from app.services.interfaces.cli_service import CliService

HELP = """Команды:
  /help   — эта справка
  /clear  — забыть историю диалога
  /exit   — выход (или Ctrl+D)
Ctrl+C во время ответа — прервать генерацию."""


class CliServiceImpl(CliService):
    def __init__(self, hippocampus: Hippocampus, user_prompt: str = "you> ") -> None:
        self.hippo = hippocampus
        self.user_prompt = user_prompt
        self.bot_prompt = f"[{hippocampus.model}] "

    def run(self) -> int:
        if not self.hippo.check():
            return 1

        self.write(f"Hippocampus готов. Модель: {self.hippo.model}. /help — команды.")
        while (text := self.read()) is not None:
            text = text.strip()
            if not text:
                continue
            if text.startswith("/"):
                if not self._command(text):
                    break
                continue
            self.write_stream(self.hippo.ask(text))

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
        print(self.bot_prompt, end="", flush=True)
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
            case "/clear":
                self.hippo.reset()
                self.write("История очищена.")
            case "/help":
                self.write(HELP)
            case other:
                self.write(f"Неизвестная команда {other}. /help — список команд.")
        return True
