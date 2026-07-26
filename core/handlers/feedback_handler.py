"""Обработчик обратной связи."""
from __future__ import annotations

from core.handlers.base_handler import BaseHandler
from core.response_templates import ResponseTemplates as T
from vk_bot.keyboards import get_back_keyboard, get_manager_keyboard


class FeedbackHandler(BaseHandler):
    """Обработка обратной связи."""

    async def handle(self, user_id: int, text: str) -> tuple[str, str]:
        state = self.get_state(user_id)

        if state.awaiting_feedback:
            return await self._handle_feedback_input(user_id, text)

        return self._handle_feedback_intent(user_id)

    async def _handle_feedback_input(self, user_id: int, text: str) -> tuple[str, str]:
        """Обработка ввода отзыва."""
        state = self.get_state(user_id)
        state.awaiting_feedback = False
        state.context = {}

        user_name = await self.parent.vk_client.get_user_name(user_id)
        request = self.parent.manager_handoff.create_request(
            user_id=user_id,
            user_name=user_name,
            topic=T.HANDOFF_TOPIC_FEEDBACK,
            original_message=text,
        )
        masked_message = self.parent.manager_handoff.mask_pii(text)
        notification = self.parent.manager_handoff.format_manager_notification(request, masked_message)

        await self.parent.vk_client.send_to_group(self.parent._manager_group_id, notification)
        self.parent.analytics.record_handoff(T.HANDOFF_TOPIC_FEEDBACK)

        return T.FEEDBACK_CONFIRMATION, get_back_keyboard()

    def _handle_feedback_intent(self, user_id: int) -> tuple[str, str]:
        """Запрос телефона для обратной связи."""
        state = self.get_state(user_id)
        state.awaiting_phone = True
        state.context = {"topic": T.HANDOFF_TOPIC_FEEDBACK, "original_message": ""}
        return T.FEEDBACK_PHONE_REQUEST, get_manager_keyboard()
