"""Хранилище заказов с поиском по номеру."""
from pathlib import Path

from models import Order
from storage.base import JsonStorage


class OrderChecker(JsonStorage[Order]):
    """Хранилище заказов с поиском по номеру (не по ID)."""

    def get_order(self, order_number: str) -> Order | None:
        """Поиск заказа по номеру."""
        for order in self._data:
            if order.order_number.upper() == order_number.upper():
                return order
        return None

    def format_status(self, order: Order) -> str:
        """Форматирует статус заказа."""
        return f"Заказ {order.order_number}\n\nСтатус: {order.status}"
