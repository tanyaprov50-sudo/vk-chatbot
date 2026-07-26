"""Базовый класс для обработчиков намерений."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from logger import logger
from models import assert_valid_user_id

if TYPE_CHECKING:
    from core.message_handler import MessageHandler


class BaseHandler(ABC):
    """Базовый класс для всех handlers."""

    def __init__(self, parent: MessageHandler):
        self.parent = parent
        logger.debug(f"{self.__class__.__name__} initialized")

    @abstractmethod
    async def handle(self, user_id: int, text: str) -> tuple[str, str]:
        """Обработать запрос и вернуть (ответ, клавиатура)."""
        ...

    def _validate_user_id(self, user_id: int, context: str = "") -> int:
        """Валидирует user_id и возвращает его если валиден.
        
        Args:
            user_id: ID пользователя для валидации
            context: Контекст для сообщения об ошибке
            
        Returns:
            user_id если валиден
            
        Raises:
            ValueError: Если user_id невалиден
        """
        assert_valid_user_id(user_id, context)
        return user_id

    def get_state(self, user_id: int):
        """Утилита для получения состояния."""
        return self.parent.flow.get_state(user_id)
