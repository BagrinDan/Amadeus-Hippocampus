from abc import ABC, abstractmethod


class CliService(ABC):
    """Контракт для консольного интерфейса."""

    @abstractmethod
    def run(self) -> int:
        """Главный цикл: читать ввод, отвечать, пока пользователь не выйдет. Возвращает код выхода."""
