"""Контейнер зависимостей — dependency injection."""
from __future__ import annotations

import threading
from pathlib import Path
from typing import Optional, TYPE_CHECKING

from config import (
    FAQ_PATH, FAQ_META_PATH, ORDERS_PATH, MANAGER_TEMPLATES_PATH,
    FALLBACK_RULES_PATH, DIALOGUES_PATH,
)
from knowledge_base.manager import KnowledgeBase
from order_status.checker import OrderChecker
from manager_handoff.handoff import ManagerHandoff
from storage.dialogues import DialogueStorage
from storage.feedback import FeedbackStorage
from proxyapi_client.client import create_ai_client
from analytics.analyzer import AnalyticsAnalyzer
from fallback_rules import FallbackRules
from core.vk_client import VKAPIClient
from models import Order, Feedback
from logger import logger

if TYPE_CHECKING:
    from core.message_handler import MessageHandler


class Container:
    """Централизованный контейнер зависимостей (thread-safe singleton)."""

    _instance: Optional[Container] = None
    _lock = threading.Lock()

    def __init__(self, base_dir: Optional[Path] = None):
        self.base_dir = base_dir or Path(__file__).resolve().parent.parent

        # Сервисы
        self.knowledge_base: KnowledgeBase = KnowledgeBase(
            self.base_dir / FAQ_PATH,
            self.base_dir / FAQ_META_PATH if FAQ_META_PATH else None,
        )
        self.order_checker: OrderChecker = OrderChecker(self.base_dir / ORDERS_PATH, Order)
        self.manager_handoff: ManagerHandoff = ManagerHandoff(
            self.base_dir / MANAGER_TEMPLATES_PATH
        )
        self.dialogue_storage: DialogueStorage = DialogueStorage(
            self.base_dir / DIALOGUES_PATH
        )
        self.ai_client = create_ai_client()
        self.analytics: AnalyticsAnalyzer = AnalyticsAnalyzer()
        self.fallback_rules: FallbackRules = FallbackRules(
            self.base_dir / FALLBACK_RULES_PATH
        )
        self.vk_client: VKAPIClient = VKAPIClient()

        # Флаги инициализации
        self._initialized = False

    @classmethod
    def get(cls) -> Container:
        """Получить единственный экземпляр контейнера (thread-safe)."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:  # double-checked locking
                    cls._instance = cls()
        return cls._instance

    @classmethod
    def reset(cls) -> None:
        """Сбросить контейнер (для тестов)."""
        with cls._lock:
            cls._instance = None

    def get_message_handler(self) -> "MessageHandler":
        """Фабрика MessageHandler с внедрёнными зависимостями."""
        from core.message_handler import MessageHandler
        return MessageHandler.from_container(self)

    async def shutdown(self) -> None:
        """Graceful shutdown всех ресурсов."""
        logger.info("Shutting down container...")
        await self.vk_client.close()
        if hasattr(self.ai_client, 'close'):
            await self.ai_client.close()
        logger.info("Container shutdown complete")
