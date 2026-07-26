"""Обработчик заказов — статус и ввод номера."""
from __future__ import annotations

from core.handlers.base_handler import BaseHandler
from core.response_templates import ResponseTemplates as T
from vk_bot.handlers import extract_order_id
from vk_bot.keyboards import get_main_keyboard, get_order_keyboard


class OrderHandler(BaseHandler):
    """Обработка запросов о статусе заказа."""

    async def handle(self, user_id: int, text: str) -> tuple[str, str]:
        state = self.get_state(user_id)

        if state.awaiting_order_id:
            return self._handle_order_input(user_id, text)

        return self._handle_order_status(user_id, text)

    def _handle_order_input(self, user_id: int, text: str) -> tuple[str, str]:
        """Обработка ввода номера заказа."""
        state = self.get_state(user_id)
        state.awaiting_order_id = False

        order_number = extract_order_id(text)
        if not order_number:
            order_number = text.strip().upper()
            if not order_number.startswith("A-"):
                order_number = "A-" + order_number

        order = self.parent.order_checker.get_order(order_number)
        if order:
            return self.parent.order_checker.format_status(order), get_main_keyboard()
        return T.ORDER_NOT_FOUND, get_main_keyboard()

    def _handle_order_status(self, user_id: int, text: str) -> tuple[str, str]:
        """Обработка запроса статуса."""
        order_number = extract_order_id(text)
        if order_number:
            order = self.parent.order_checker.get_order(order_number)
            if order:
                return self.parent.order_checker.format_status(order), get_main_keyboard()
            return T.ORDER_NOT_FOUND, get_main_keyboard()

        state = self.get_state(user_id)
        state.awaiting_order_id = True
        return T.ORDER_INPUT_REQUEST, get_order_keyboard()
