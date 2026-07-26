"""Хранилище отзывов."""
from pathlib import Path

from models import Feedback
from storage.base import JsonStorage


class FeedbackStorage(JsonStorage[Feedback]):
    """Хранилище отзывов с поиском по пользователю и статистикой."""

    def get_user_feedbacks(self, user_id: str) -> list[Feedback]:
        """Получить все отзывы пользователя."""
        return [f for f in self._data if f.user_id == user_id]

    def get_statistics(self) -> dict:
        """Получить статистику по темам."""
        stats: dict = {"total": len(self._data), "topics": {}}
        for fb in self._data:
            stats["topics"][fb.topic] = stats["topics"].get(fb.topic, 0) + 1
        return stats
