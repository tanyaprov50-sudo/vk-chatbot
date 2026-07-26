"""Основной обработчик сообщений бота — оркестратор."""
from __future__ import annotations

from typing import Optional

from models import MessageIntent
from logger import logger
from utils.pii import mask_pii
from core.container import Container
from core.intent_handler import IntentClassifier
from core.dialogue_flow import DialogueFlow
from core.response_templates import ResponseTemplates as T
from core.handlers.order_handler import OrderHandler
from core.handlers.buy_handler import BuyHandler
from core.handlers.faq_handler import FaqHandler
from core.handlers.phone_handler import PhoneHandler
from core.handlers.feedback_handler import FeedbackHandler
from core.handlers.greeting_handler import GreetingHandler
from core.handlers.manager_handler import ManagerHandler
from core.vk_client import VKAPIClient
from knowledge_base.manager import KnowledgeBase
from order_status.checker import OrderChecker
from manager_handoff.handoff import ManagerHandoff
from storage.dialogues import DialogueStorage
from analytics.analyzer import AnalyticsAnalyzer
from fallback_rules import FallbackRules
from vk_bot.keyboards import (
    get_main_keyboard, get_faq_keyboard,
    get_order_keyboard, get_manager_keyboard, get_back_keyboard
)


class MessageHandler:
    """Оркестратор обработки сообщений — собирает handlers вместе."""

    # Mapping intent -> handler class
    INTENT_HANDLER_MAP = {
        MessageIntent.GREETING: GreetingHandler,
        MessageIntent.BUY: BuyHandler,
        MessageIntent.ORDER_STATUS: OrderHandler,
        MessageIntent.PRICING: ManagerHandler,
        MessageIntent.FAQ_PRODUCTS: ManagerHandler,
        MessageIntent.FEEDBACK: FeedbackHandler,
        MessageIntent.MANAGER_REQUEST: ManagerHandler,
        MessageIntent.FAQ: FaqHandler,
        MessageIntent.DELIVERY: FaqHandler,
        MessageIntent.SUPPORT: FaqHandler,
        MessageIntent.UNKNOWN: FaqHandler,
    }

    # Маппинг текста кнопок на команды (для Long Poll mode=1)
    BUTTON_TEXT_TO_COMMAND = {
        "Проверить заказ": T.BUTTON_CHECK_ORDER,
        "Частые вопросы": T.BUTTON_FAQ,
        "Оставить отзыв": T.BUTTON_FEEDBACK,
        "Связаться с менеджером": T.BUTTON_MANAGER,
        "Назад": T.BUTTON_MAIN_MENU,
        "Назад в меню": T.BUTTON_MAIN_MENU,
        "Да, передать менеджеру": T.BUTTON_CONFIRM_MANAGER,
        "Автоматизация продаж": T.BUTTON_FAQ_PRODUCTS,
        "Сроки": T.BUTTON_FAQ_DELIVERY,
        "Техническая поддержка": T.BUTTON_FAQ_SUPPORT,
        "Стоимость": T.BUTTON_FAQ_PRICING,
    }

    def __init__(
        self,
        vk_client: VKAPIClient,
        knowledge_base: KnowledgeBase,
        order_checker: OrderChecker,
        manager_handoff: ManagerHandoff,
        dialogue_storage: DialogueStorage,
        ai_client,
        analytics: AnalyticsAnalyzer,
        fallback_rules: FallbackRules,
    ):
        self.vk_client = vk_client
        self.knowledge_base = knowledge_base
        self.order_checker = order_checker
        self.manager_handoff = manager_handoff
        self.dialogue_storage = dialogue_storage
        self.ai_client = ai_client
        self.analytics = analytics
        self.fallback_rules = fallback_rules
        self._manager_group_id: int = 0  # set from config

        # Инициализация компонентов
        self.classifier = IntentClassifier()
        self.flow = DialogueFlow()

        # Инициализация handlers
        self._handlers: dict[MessageIntent, object] = {}
        for intent, handler_class in self.INTENT_HANDLER_MAP.items():
            self._handlers[intent] = handler_class(self)
        self._phone_handler = PhoneHandler(self)

    @classmethod
    def from_container(cls, container: Container) -> "MessageHandler":
        """Создание из Container с авто-подхватом зависимостей."""
        from config import MANAGER_GROUP_ID
        handler = cls(
            vk_client=container.vk_client,
            knowledge_base=container.knowledge_base,
            order_checker=container.order_checker,
            manager_handoff=container.manager_handoff,
            dialogue_storage=container.dialogue_storage,
            ai_client=container.ai_client,
            analytics=container.analytics,
            fallback_rules=container.fallback_rules,
        )
        handler._manager_group_id = MANAGER_GROUP_ID
        return handler

    # ==================== Public API ====================

    async def handle_text(self, user_id: int, text: str) -> tuple[str, str]:
        """Главная точка входа для текстовых сообщений."""
        state = self.flow.get_state(user_id)

        # 0. Проверка на нажатие кнопки (Long Poll mode=1)
        if text in self.BUTTON_TEXT_TO_COMMAND:
            command = self.BUTTON_TEXT_TO_COMMAND[text]
            logger.info(f"Button text detected from {user_id}: {mask_pii(text)} -> {command}")
            self.flow.reset_to_menu(user_id)
            return self._process_button_command(user_id, command)

        # 1. Команда возврата
        if self.classifier.is_back_command(text):
            self.flow.reset_to_menu(user_id)
            return T.MAIN_MENU_RESPONSE, get_main_keyboard()

        # 2. Состояния ожидания
        if state.awaiting_order_id:
            return await self._handlers[MessageIntent.ORDER_STATUS].handle(user_id, text)
        if state.awaiting_buy_details:
            return await self._handlers[MessageIntent.BUY].handle(user_id, text)
        if state.awaiting_feedback:
            return await self._handlers[MessageIntent.FEEDBACK].handle(user_id, text)
        if state.awaiting_phone:
            return await self._phone_handler.handle(user_id, text)

        # 3. Классификация и маршрутизация
        intent = self.classifier.classify(text)
        return await self._route_intent(user_id, text, intent)

    async def handle_button_click(
        self, user_id: int, peer_id: int, event_id: str, payload_str: str
    ) -> tuple[str, str]:
        """Обработка нажатия кнопки."""
        import json
        try:
            payload = json.loads(payload_str) if payload_str else {}
        except json.JSONDecodeError:
            payload = {}

        command = payload.get("command", "")
        logger.info(f"Button click from {user_id}: {command}")

        self.flow.reset_to_menu(user_id)
        response, keyboard = self._process_button_command(user_id, command)

        # Подтверждаем событие VK
        await self.vk_client.acknowledge_event(event_id)

        return response, keyboard

    # ==================== Internal Routing ====================

    async def _route_intent(
        self, user_id: int, text: str, intent: MessageIntent
    ) -> tuple[str, str]:
        """Маршрутизация по намерениям."""
        if intent in self._handlers:
            handler = self._handlers[intent]
            # FaqHandler требует intent как третий аргумент
            if intent in (MessageIntent.FAQ, MessageIntent.UNKNOWN, MessageIntent.DELIVERY):
                return await handler.handle(user_id, text, intent)
            return await handler.handle(user_id, text)

        # Fallback на auto handoff
        return await self._auto_handoff(user_id, text, T.HANDOFF_TOPIC_UNHANDLED)

    def _process_button_command(self, user_id: int, command: str) -> tuple[str, str]:
        """Обработка команды кнопки."""
        state = self.flow.get_state(user_id)

        # Main menu
        if command == T.BUTTON_MAIN_MENU:
            return T.MAIN_MENU_RESPONSE, get_main_keyboard()

        # Order
        if command in (T.BUTTON_CHECK_ORDER, T.BUTTON_ENTER_ORDER):
            state.awaiting_order_id = True
            return T.ORDER_INPUT_REQUEST, get_order_keyboard()

        # FAQ
        if command == T.BUTTON_FAQ:
            return T.FAQ_CHOICE, get_faq_keyboard()

        # Feedback
        if command == T.BUTTON_FEEDBACK:
            state.awaiting_feedback = True
            return T.FEEDBACK_INPUT, get_back_keyboard()

        # Manager
        if command in (T.BUTTON_MANAGER, T.BUTTON_CONFIRM_MANAGER):
            state.awaiting_phone = True
            msg = "Запрос через кнопку" if command == T.BUTTON_MANAGER else "Подтверждение через кнопку"
            state.context.update({
                "topic": T.HANDOFF_TOPIC_MANAGER,
                "original_message": msg,
            })
            return T.PHONE_REQUEST, get_manager_keyboard()

        # Try again
        if command == T.BUTTON_TRY_AGAIN:
            return T.TRY_AGAIN_RESPONSE, get_main_keyboard()

        # FAQ topics
        if command in T.FAQ_TOPIC_MAP:
            return self._process_faq_button(command)

        # Unknown
        return "Выберите действие из меню.", get_main_keyboard()

    def _process_faq_button(self, command: str) -> tuple[str, str]:
        """Обработка кнопок FAQ."""
        topic = T.FAQ_TOPIC_MAP.get(command, "общий")
        faq_entry = self.knowledge_base.search(topic)

        if faq_entry:
            return faq_entry.answer, get_main_keyboard()
        if command == T.BUTTON_FAQ_PRICING:
            return T.FAQ_PRICING_CONTACT, get_manager_keyboard()
        return T.FAQ_NOT_FOUND.format(topic), get_manager_keyboard()

    # ==================== Auto Handoff ====================

    async def _auto_handoff(
        self, user_id: int, text: str, topic: str
    ) -> tuple[str, str]:
        """Автоматическая передача менеджеру."""
        user_name = await self.vk_client.get_user_name(user_id)
        request = self.manager_handoff.create_request(
            user_id=user_id,
            user_name=user_name,
            topic=topic,
            original_message=text,
        )
        await self.vk_client.send_to_group(
            self._manager_group_id,
            self.manager_handoff.format_manager_notification(request),
        )
        self.analytics.record_handoff(topic)
        logger.info(f"Auto handoff created for user {user_id}: {mask_pii(text[:50])}")

        client_msg = (
            self.manager_handoff.templates.client_message
            if self.manager_handoff.templates
            else T.HANDOFF_CLIENT_MESSAGE
        )
        return client_msg, get_main_keyboard()

