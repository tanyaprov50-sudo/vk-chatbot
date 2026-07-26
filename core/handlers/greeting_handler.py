"""Обработчик приветствий и главного меню."""
from __future__ import annotations

from core.handlers.base_handler import BaseHandler
from core.response_templates import ResponseTemplates as T
from vk_bot.keyboards import get_main_keyboard


class GreetingHandler(BaseHandler):
    """Обработка приветствий."""

    async def handle(self, user_id: int, text: str) -> tuple[str, str]:
        return T.GREETING_RESPONSE, get_main_keyboard()
