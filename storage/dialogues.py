"""Хранилище диалогов с сообщениями и состояниями."""
import asyncio
from datetime import datetime
from pathlib import Path
from typing import Optional

from models import Message, MessageIntent, DialogueState
from storage.base import JsonStorage
from logger import logger


class MessageStorage(JsonStorage[Message]):
    """Вложенное хранилище сообщений с кастомной десериализацией."""

    def _deserialize_item(self, data: dict) -> Message:
        """Парсит сообщение из словаря с учётом intent enum."""
        intent_str = data.get("intent", "unknown")
        try:
            intent = MessageIntent(intent_str)
        except ValueError:
            intent = MessageIntent.UNKNOWN

        timestamp_str = data.get("timestamp")
        if timestamp_str:
            try:
                timestamp = datetime.fromisoformat(timestamp_str)
            except (ValueError, TypeError):
                timestamp = datetime.now()
        else:
            timestamp = datetime.now()

        return Message(
            message_id=data["message_id"],
            user_id=data["user_id"],
            text=data["text"],
            intent=intent,
            timestamp=timestamp,
            response=data.get("response"),
            confidence=data.get("confidence", 0.0),
        )

    def get_user_messages(self, user_id: int, limit: int = 50) -> list[Message]:
        """Получить последние сообщения пользователя."""
        user_msgs = [m for m in self._data if m.user_id == user_id]
        return user_msgs[-limit:]


class DialogueStorage:
    """Хранилище диалогов: сообщения через JsonStorage, состояния — в памяти."""

    def __init__(self, dialogues_path: Path):
        self.dialogues_path = dialogues_path
        self.states: dict[int, DialogueState] = {}
        self._dirty = False
        self._last_save = 0.0
        self._save_task: Optional[asyncio.Task] = None

        # Сообщения — через JsonStorage с кастомной десериализацией
        self.messages_storage = MessageStorage(dialogues_path, Message)
        self.messages_storage.load()

    # ==================== Messages (via JsonStorage) ====================

    async def save(self) -> None:
        """Сохранить сообщения (через JsonStorage)."""
        await self.messages_storage.save()
        self._dirty = False
        self._last_save = asyncio.get_running_loop().time()

    async def _schedule_save(self, delay: float = 5.0) -> None:
        """Дебаунс сохранения: не чаще раза в delay секунд."""
        if self._save_task and not self._save_task.done():
            return
        async def _do_save():
            await asyncio.sleep(delay)
            if self._dirty:
                await self.save()
        self._save_task = asyncio.create_task(_do_save())

    async def add_message(self, message: Message) -> None:
        """Добавить сообщение и запланировать отложенное сохранение."""
        await self.messages_storage.add(message)
        self._dirty = True
        await self._schedule_save()

    def get_user_messages(self, user_id: int, limit: int = 50) -> list[Message]:
        return self.messages_storage.get_user_messages(user_id, limit)

    def get_all_messages(self) -> list[Message]:
        return self.messages_storage.get_all()

    # ==================== States (in-memory) ====================

    def get_state(self, user_id: int) -> DialogueState:
        if user_id not in self.states:
            self.states[user_id] = DialogueState(user_id=user_id)
        return self.states[user_id]

    def update_state(self, state: DialogueState) -> None:
        self.states[state.user_id] = state

    def clear_state(self, user_id: int) -> None:
        if user_id in self.states:
            del self.states[user_id]
