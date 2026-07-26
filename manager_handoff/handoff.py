import json
import re
from pathlib import Path
from datetime import datetime
from models import HandoffRequest, ManagerTemplates
from schemas import validate_manager_templates
from utils.pii import mask_pii
from logger import logger


class ManagerHandoff:
    def __init__(self, templates_path: Path):
        self.templates_path = templates_path
        self.templates: ManagerTemplates | None = None
        self.pending_requests: list[HandoffRequest] = []
        self.max_pending_requests = 1000  # Лимит для предотвращения утечки памяти
        self.load_templates()

    def load_templates(self):
        try:
            if self.templates_path.exists():
                with open(self.templates_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                validated = validate_manager_templates(data)
                self.templates = ManagerTemplates(**validated.model_dump())
                logger.info("Manager templates loaded")
            else:
                logger.warning(f"Manager templates file not found: {self.templates_path}")
        except Exception as e:
            logger.error(f"Error loading manager templates: {e}")

    def create_request(
        self,
        user_id: int,
        user_name: str,
        topic: str,
        original_message: str,
        order_number: str | None = None,
        phone: str | None = None
    ) -> HandoffRequest:
        # Cleanup resolved запросов (старые, resolved > 100)
        self._cleanup_old_requests()
        
        request = HandoffRequest(
            user_id=user_id,
            user_name=user_name,
            topic=topic,
            original_message=original_message,
            order_id=order_number,
            phone=phone,
            timestamp=datetime.now()
        )
        self.pending_requests.append(request)
        logger.info(f"Handoff request created for user {user_id}: {topic}")
        return request

    def mask_pii(self, text: str) -> str:
        """Публичный метод для маскирования PII."""
        return mask_pii(text)

    def format_manager_notification(self, request: HandoffRequest, masked_message: str = None) -> str:
        """Формирует уведомление для менеджера.
        
        Args:
            request: Запрос на handoff
            masked_message: Опционально уже маскированное сообщение (для безопасности)
        """
        vk_link = f"https://vk.com/write{request.user_id}"
        phone_text = f"\nТелефон: {request.phone}" if request.phone else ""
        order_text = f"\nНомер заказа: {request.order_id}" if request.order_id else ""
        
        # Используем маскированное сообщение если передано, иначе маскируем оригинал
        safe_message = masked_message if masked_message is not None else mask_pii(request.original_message)
        msg_text = f"\nСообщение: {safe_message}" if safe_message else ""

        if self.templates:
            return (
                f"{self.templates.handoff_message}\n\n"
                f"Тема: {request.topic}\n"
                f"Время: {request.timestamp.strftime('%d.%m.%Y %H:%M')}"
                f"{phone_text}"
                f"{order_text}"
                f"{msg_text}\n\n"
                f"Написать клиенту: {vk_link}"
            )
        else:
            return (
                f"Новое обращение от клиента\n\n"
                f"Тема: {request.topic}\n"
                f"Время: {request.timestamp.strftime('%d.%m.%Y %H:%M')}"
                f"{phone_text}"
                f"{order_text}"
                f"{msg_text}\n\n"
                f"Написать клиенту: {vk_link}"
            )

    def get_pending_count(self) -> int:
        return len([r for r in self.pending_requests if not r.resolved])

    def _cleanup_old_requests(self) -> None:
        """Удаляет старые resolved запросы для предотвращения утечки памяти."""
        if len(self.pending_requests) > self.max_pending_requests:
            # Удаляем resolved запросы, оставляем не более 500 unresolved
            unresolved = [r for r in self.pending_requests if not r.resolved]
            resolved = [r for r in self.pending_requests if r.resolved]
            
            # Если unresolved больше лимита, оставляем только последние 500
            if len(unresolved) > 500:
                unresolved = unresolved[-500:]
            
            self.pending_requests = unresolved
            logger.info(f"Cleaned up {len(resolved)} resolved handoff requests")

    def resolve_request(self, user_id: int):
        for request in self.pending_requests:
            if request.user_id == user_id and not request.resolved:
                request.resolved = True
                logger.info(f"Handoff request resolved for user {user_id}")
