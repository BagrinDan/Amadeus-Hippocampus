from abc import ABC, abstractmethod
from collections.abc import Iterable


class CliService(ABC):
    """Контракт для консольного интерфейса."""

    @abstractmethod
    def run(self) -> int:
        """Главный цикл: читать ввод, отвечать, пока пользователь не выйдет. Возвращает код выхода."""

    @abstractmethod
    def read(self) -> str | None:
        """Прочитать строку от пользователя. None, если ввод закончен (Ctrl+D / Ctrl+C)."""

    @abstractmethod
    def write(self, text: str) -> None:
        """Вывести сообщение целиком."""

    @abstractmethod
    def write_stream(self, chunks: Iterable[str]) -> None:
        """Выводить ответ по мере поступления кусков."""
