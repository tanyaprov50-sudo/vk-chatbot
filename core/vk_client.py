"""Модуль для работы с VK API."""
import asyncio
import httpx
import time
from typing import Optional
from config import VK_GROUP_TOKEN, VK_API_VERSION, MANAGER_GROUP_ID, VK_MAX_REQUESTS_PER_SECOND
from logger import logger


class VKAPIClient:
    """Клиент VK API с пулом соединений и rate-limit."""

    def __init__(self):
        self.base_url = "https://api.vk.ru/method"
        self.token = VK_GROUP_TOKEN
        self.version = VK_API_VERSION
        self.group_id = abs(MANAGER_GROUP_ID)
        self._client: Optional[httpx.AsyncClient] = None
        # Rate limiter: максимум запросов в секунду (лимит VK, настраиваемый)
        self._max_requests_per_second = VK_MAX_REQUESTS_PER_SECOND
        self._request_timestamps: list[float] = []
        self._lock: Optional[object] = None  # импортируется лениво

    async def _ensure_client(self):
        """Гарантирует наличие пула соединений."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=httpx.Timeout(10.0, connect=5.0),
                limits=httpx.Limits(
                    max_connections=20,
                    max_keepalive_connections=10,
                ),
            )
        return self._client

    async def _acquire_lock(self):
        """Ленивая инициализация asyncio.Lock."""
        if self._lock is None:
            self._lock = asyncio.Lock()
        return self._lock

    async def _rate_limit(self):
        """Ограничивает частоту запросов до 10/сек."""
        lock = await self._acquire_lock()
        async with lock:
            now = time.time()
            # Удаляем старые метки (> 1 секунда)
            self._request_timestamps = [
                ts for ts in self._request_timestamps
                if now - ts < 1.0
            ]
            if len(self._request_timestamps) >= self._max_requests_per_second:
                wait_time = 1.0 - (now - self._request_timestamps[0])
                if wait_time > 0:
                    await asyncio.sleep(wait_time)
            self._request_timestamps.append(time.time())

    async def send_message(self, user_id: int, text: str, keyboard: str = None) -> bool:
        """Отправка сообщения пользователю. Возвращает True при успехе."""
        await self._rate_limit()
        client = await self._ensure_client()
        params = {
            "user_id": str(user_id),
            "message": text,
            "random_id": int(time.time() * 1000 % (2 ** 31)),
            "access_token": self.token,
            "v": self.version,
        }
        if keyboard:
            params["keyboard"] = keyboard

        try:
            resp = await client.post("messages.send", data=params)
            data = resp.json()
            if "error" in data:
                logger.error(f"VK send_message error: {data['error']}")
                return False
            logger.info(f"Message sent to {user_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to send message to {user_id}: {e}")
            return False

    async def send_to_group(self, group_id: int, text: str) -> bool:
        """Отправка уведомления менеджеру."""
        await self._rate_limit()
        client = await self._ensure_client()
        params = {
            "peer_id": str(-group_id),
            "message": text,
            "random_id": int(time.time() * 1000 % (2 ** 31)),
            "access_token": self.token,
            "v": self.version,
        }

        try:
            resp = await client.post("messages.send", data=params)
            data = resp.json()
            if "error" in data:
                logger.error(f"VK send_to_group error: {data['error']}")
                return False
            logger.info(f"Manager notification sent to {group_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to send manager notification: {e}")
            return False

    async def get_user_name(self, user_id: int) -> str:
        """Получает имя пользователя с кэшированием."""
        # Кэш на уровне клиента (TTL 1 час)
        now = time.time()
        if hasattr(self, '_user_cache'):
            if user_id in self._user_cache:
                name, cached_at = self._user_cache[user_id]
                if now - cached_at < 3600.0:
                    return name

        await self._rate_limit()
        client = await self._ensure_client()
        params = {
            "user_ids": str(user_id),
            "fields": "first_name,last_name",
            "access_token": self.token,
            "v": self.version,
        }

        try:
            resp = await client.get("users.get", params=params)
            data = resp.json()
            users = data.get("response", [])
            if users:
                u = users[0]
                name = f"{u.get('first_name', '')} {u.get('last_name', '')}".strip()
                if not hasattr(self, '_user_cache'):
                    self._user_cache = {}
                self._user_cache[user_id] = (name, now)
                return name
        except Exception as e:
            logger.warning(f"Failed to get user name for {user_id}: {e}")
        return f"Пользователь {user_id}"

    async def acknowledge_event(self, event_id: str) -> bool:
        """Подтверждение получения события (для кнопок)."""
        await self._rate_limit()
        client = await self._ensure_client()
        params = {
            "event_id": event_id,
            "user_id": "",
            "access_token": self.token,
            "v": self.version,
        }
        try:
            resp = await client.post("messages.sendEvent", data=params)
            data = resp.json()
            if "error" in data:
                logger.warning(f"sendEvent error: {data['error']}")
                return False
            return True
        except Exception as e:
            logger.warning(f"sendEvent failed: {e}")
            return False

    async def close(self):
        """Закрытие пула соединений."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            logger.info("VK API client closed")
