"""Обработчик телефона — сбор и валидация."""
from __future__ import annotations

from core.handlers.base_handler import BaseHandler
from core.response_templates import ResponseTemplates as T
from manager_handoff.handoff import ManagerHandoff
from vk_bot.handlers import extract_phone
from vk_bot.keyboards import get_back_keyboard, get_manager_keyboard


class PhoneHandler(BaseHandler):
    """Обработка ввода телефона и handoff."""

    async def handle(self, user_id: int, text: str) -> tuple[str, str]:
        state = self.get_state(user_id)
        state.awaiting_phone = False

        phone = extract_phone(text)
        topic = state.context.get("topic", T.HANDOFF_TOPIC_MANAGER)
        original_message = state.context.get("original_message", "")
        state.context = {}

        if phone:
            return await self._handle_phone_success(user_id, phone, topic, original_message)

        return T.PHONE_INVALID, get_manager_keyboard()

    async def _handle_phone_success(
        self, user_id: int, phone: str, topic: str, original_message: str
    ) -> tuple[str, str]:
        """Обработка успешного ввода телефона."""
        user_name = await self.parent.vk_client.get_user_name(user_id)
        request = self.parent.manager_handoff.create_request(
            user_id=user_id,
            user_name=user_name,
            topic=topic,
            original_message=original_message,
            phone=phone,
        )
        masked_message = self.parent.manager_handoff.mask_pii(original_message)
        notification = self.parent.manager_handoff.format_manager_notification(request, masked_message)

        await self.parent.vk_client.send_to_group(self.parent._manager_group_id, notification)
        self.parent.analytics.record_handoff(topic)

        return T.PHONE_CONFIRMATION.format(phone), get_back_keyboard()
