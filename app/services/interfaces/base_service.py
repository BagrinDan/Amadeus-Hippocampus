from abc import ABC, abstractmethod


class BaseService(ABC):
    """Базовый контракт для любого внешнего сервиса."""

    @abstractmethod
    def is_alive(self) -> bool:
        """Доступен ли сервис."""
