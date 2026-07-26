"""Обработчик покупок — оформление заказа."""
from __future__ import annotations

from core.handlers.base_handler import BaseHandler
from core.response_templates import ResponseTemplates as T
from vk_bot.keyboards import get_main_keyboard, get_manager_keyboard


class BuyHandler(BaseHandler):
    """Обработка запросов на покупку."""

    async def handle(self, user_id: int, text: str) -> tuple[str, str]:
        state = self.get_state(user_id)

        # Если ждём детали заказа
        if state.awaiting_buy_details:
            return self._handle_buy_details(user_id, text)

        return self._process_buy_request(user_id, text)

    def _process_buy_request(self, user_id: int, text: str) -> tuple[str, str]:
        """Определяет, нужны ли детали или сразу телефон."""
        state = self.get_state(user_id)
        has_detail = any(kw in text.lower() for kw in T.BUY_DETAIL_KEYWORDS)

        if has_detail:
            state.awaiting_phone = True
            state.context.update({"topic": T.HANDOFF_TOPIC_NEW_ORDER, "original_message": text})
            return T.BUY_PHONE_REQUEST_SHORT, get_manager_keyboard()

        state.awaiting_buy_details = True
        state.context.update({"topic": T.HANDOFF_TOPIC_NEW_ORDER, "original_message": text})
        return T.BUY_DETAILS_REQUEST, get_main_keyboard()

    def _handle_buy_details(self, user_id: int, text: str) -> tuple[str, str]:
        """Переход к сбору телефона после деталей."""
        state = self.get_state(user_id)
        state.awaiting_buy_details = False
        state.awaiting_phone = True
        state.context = {"topic": T.HANDOFF_TOPIC_NEW_ORDER, "original_message": text}
        return T.BUY_PHONE_REQUEST, get_manager_keyboard()
