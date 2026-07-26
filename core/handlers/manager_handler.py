"""Обработчик запросов к менеджеру и поддержки."""
from __future__ import annotations

from core.handlers.base_handler import BaseHandler
from core.response_templates import ResponseTemplates as T
from vk_bot.keyboards import get_manager_keyboard


class ManagerHandler(BaseHandler):
    """Обработка запросов к менеджеру и поддержки."""

    HANDLER_MAP = {
        "support": (T.SUPPORT_PHONE_REQUEST, T.HANDOFF_TOPIC_SUPPORT),
        "pricing": (None, T.HANDOFF_TOPIC_PRICING),  # special case
        "delivery": (None, T.HANDOFF_TOPIC_DELIVERY),  # special case
        "manager": (T.PHONE_REQUEST, T.HANDOFF_TOPIC_MANAGER),
    }

    async def handle(self, user_id: int, text: str, intent: str = "manager") -> tuple[str, str]:
        """Обработка запроса к менеджеру."""
        state = self.get_state(user_id)

        if intent == "pricing":
            return self._handle_pricing(user_id)
        if intent == "delivery":
            return self._handle_delivery(user_id, text)

        state.awaiting_phone = True
        state.context.update({"topic": T.HANDOFF_TOPIC_MANAGER, "original_message": ""})
        return T.PHONE_REQUEST, get_manager_keyboard()

    def _handle_pricing(self, user_id: int) -> tuple[str, str]:
        """Обработка вопроса по ценам."""
        faq_entry = self.parent.knowledge_base.search("сколько стоят ваши услуги")
        if faq_entry:
            return T.FAQ_CROSSSELL.format(faq_entry.answer), get_manager_keyboard()

        state = self.get_state(user_id)
        state.awaiting_phone = True
        state.context.update({"topic": T.HANDOFF_TOPIC_PRICING, "original_message": ""})
        return T.PHONE_REQUEST, get_manager_keyboard()

    def _handle_delivery(self, user_id: int, text: str) -> tuple[str, str]:
        """Обработка вопроса по срокам."""
        from vk_bot.handlers import extract_order_id
        from vk_bot.keyboards import get_main_keyboard, get_order_keyboard

        order_number = extract_order_id(text)
        if order_number:
            order = self.parent.order_checker.get_order(order_number)
            if order:
                status_text = self.parent.order_checker.format_status(order)
                return f"{status_text}\n\nПо срокам выполнения оставьте телефон — менеджер уточнит детали.", get_manager_keyboard()
            return T.ORDER_NOT_FOUND, get_main_keyboard()

        state = self.get_state(user_id)
        state.awaiting_phone = True
        state.context.update({"topic": T.HANDOFF_TOPIC_DELIVERY, "original_message": text})
        return T.PHONE_REQUEST, get_manager_keyboard()
