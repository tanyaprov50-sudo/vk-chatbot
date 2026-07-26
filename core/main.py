"""Основной модуль бота — точка входа и обработка событий VK."""
from __future__ import annotations

import asyncio
import sys
import time
from collections import deque
from typing import Optional

from logger import logger
from core.container import Container
from core.response_templates import ResponseTemplates as T
from vk_bot.keyboards import get_main_keyboard


# --- Глобальный контейнер ---
container = Container.get()
message_handler = container.get_message_handler()

# Экспорт для обратной совместимости
knowledge_base = container.knowledge_base
order_checker = container.order_checker
manager_handoff = container.manager_handoff
dialogue_storage = container.dialogue_storage
ai_client = container.ai_client
analytics = container.analytics
fallback_rules = container.fallback_rules
vk_client = container.vk_client

# --- Deduplication ---
from config import (
    RESPONSE_COOLDOWN,
    DEDUP_WINDOW,
    MAX_RESPONSE_CACHE_SIZE,
    MAX_RECENT_MESSAGES_SIZE
)

_last_response_time: dict[int, float] = {}
_response_lock = asyncio.Lock()
# Дедуп по содержимому: (user_id, text) -> timestamp
_recent_messages: dict[tuple[int, str], float] = {}


def _check_cooldown(user_id: int, now: float) -> bool:
    """Проверяет кулдаун для пользователя."""
    last = _last_response_time.get(user_id, 0)
    return now - last >= RESPONSE_COOLDOWN


def _check_deduplication(user_id: int, text: str, now: float) -> bool:
    """Проверяет дедупликацию сообщения."""
    key = (user_id, text.strip().lower())
    prev = _recent_messages.get(key, 0)
    return now - prev >= DEDUP_WINDOW


def _cleanup_stale_entries(now: float, stale_time: float = 30.0) -> None:
    """Удаляет устаревшие записи из кэшей."""
    # Чистим старые записи из _recent_messages
    stale_recent = [k for k, v in _recent_messages.items() if now - v > stale_time]
    for k in stale_recent:
        del _recent_messages[k]
    
    # Чистим старые записи из _last_response_time
    stale_responses = [k for k, v in _last_response_time.items() if now - v > stale_time]
    for k in stale_responses:
        del _last_response_time[k]


def _enforce_max_cache_size(now: float) -> None:
    """Ограничивает размер кэшей, удаляя старейшие записи."""
    # Ограничиваем размер кэша _recent_messages
    if len(_recent_messages) > MAX_RECENT_MESSAGES_SIZE:
        sorted_keys = sorted(_recent_messages.items(), key=lambda x: x[1])
        keys_to_delete = len(_recent_messages) - MAX_RECENT_MESSAGES_SIZE
        for k, _ in sorted_keys[:keys_to_delete]:
            del _recent_messages[k]
    
    # Ограничиваем размер кэша _last_response_time
    if len(_last_response_time) > MAX_RESPONSE_CACHE_SIZE:
        sorted_keys = sorted(_last_response_time.items(), key=lambda x: x[1])
        keys_to_delete = len(_last_response_time) - MAX_RESPONSE_CACHE_SIZE
        for k, _ in sorted_keys[:keys_to_delete]:
            del _last_response_time[k]


async def _acquire_and_check(user_id: int, msg_id: Optional[int] = None, text: str = "") -> bool:
    """Атомарно проверяет и блокирует сообщение. Возвращает True если можно обрабатывать."""
    async with _response_lock:
        now = time.time()

        # Кулдаун по user_id
        if not _check_cooldown(user_id, now):
            return False

        # Дедуп по содержимому (ловит VK-дубли с разными msg_id)
        if not _check_deduplication(user_id, text, now):
            return False

        # Обновляем время последнего сообщения
        _recent_messages[(user_id, text.strip().lower())] = now
        _last_response_time[user_id] = now

        # Чистим старые записи и ограничиваем размер кэшей
        _cleanup_stale_entries(now)
        _enforce_max_cache_size(now)

        return True


# --- Экспорт функций для server.py ---
async def vk_send_message(user_id: int, text: str, keyboard: str = None) -> None:
    """Отправка сообщения (совместимость с server.py)."""
    success = await container.vk_client.send_message(user_id, text, keyboard)
    if not success:
        logger.error(f"Failed to send message to {user_id}")


# --- Обработка событий ---
async def handle_vk_event(data) -> None:
    """Обработчик событий VK — longpoll и webhook."""
    user_id: Optional[int] = None
    msg_id: Optional[int] = None

    try:
        if isinstance(data, list) and len(data) >= 6:
            await _handle_longpoll_update(data)
        elif isinstance(data, dict):
            await _handle_webhook_event(data)
    except Exception as e:
        logger.error(f"Error handling VK event: {e}")
        if user_id:
            try:
                await vk_send_message(user_id, T.ERROR_LATE_RESPONSE, get_main_keyboard())
            except Exception:
                pass


def _validate_longpoll_data(data: list) -> tuple[bool, int, int, int]:
    """Валидирует longpoll данные. Возвращает (valid, code, flags, timestamp)."""
    if len(data) < 5:
        return False, 0, 0, 0
    
    code = data[0]
    flags = data[2]
    timestamp = int(data[4]) if len(data) > 4 else 0
    
    # Проверяем код события (4 = новое сообщение)
    if code != 4:
        return False, code, flags, timestamp
    
    # Проверяем флаги (бит 2 означает, что сообщение удалено)
    if flags & 2:
        return False, code, flags, timestamp
    
    return True, code, flags, timestamp


def _extract_longpoll_user_data(data: list) -> tuple[int, int, str]:
    """Извлекает user_id, msg_id и текст из longpoll данных."""
    from_id = int(data[3]) if len(data) > 3 else 0
    msg_id_raw = data[1] if len(data) > 1 else 0
    msg_id = int(msg_id_raw) if msg_id_raw else 0
    text = _extract_text_from_longpoll(data)
    return from_id, msg_id, text


async def _process_longpoll_message(from_id: int, text: str) -> tuple[str, str]:
    """Обрабатывает сообщение из longpoll. Возвращает (response, keyboard)."""
    try:
        response, keyboard = await message_handler.handle_text(from_id, text)
        return response, keyboard
    except Exception as e:
        logger.error(f"handle_text error: {e}")
        return T.ERROR_RESPONSE, get_main_keyboard()


async def _handle_longpoll_update(data: list) -> None:
    """Обработка longpoll-события."""
    # Валидация данных
    valid, code, flags, timestamp = _validate_longpoll_data(data)
    if not valid:
        return
    
    # Извлечение данных пользователя
    from_id, msg_id, text = _extract_longpoll_user_data(data)
    
    if not text:
        return
    
    # Валидация user_id
    from models import validate_user_id
    if not validate_user_id(from_id):
        logger.warning(f"Invalid user_id in longpoll update: {from_id}")
        return
    
    # Проверка времени (не обрабатываем старые сообщения)
    if time.time() - timestamp > 60:
        return
    
    # Проверка дедупликации и кулдауна
    if not await _acquire_and_check(from_id, text=text):
        from logger import _mask_pii
        logger.debug(f"Dedup blocked: user={from_id} text={_mask_pii(text[:30])}")
        return

    from logger import _mask_pii
    logger.info(f"Message from {from_id}: {_mask_pii(text[:50])}")

    # Обработка сообщения и отправка ответа
    response, keyboard = await _process_longpoll_message(from_id, text)
    await vk_send_message(from_id, response, keyboard)
    
    # Обновляем метрики
    try:
        from core.monitoring import metrics
        from models import MessageIntent
        metrics.increment_messages(MessageIntent.UNKNOWN.value, "longpoll")
    except Exception:
        pass


async def _handle_webhook_event(data: dict) -> None:
    """Обработка webhook-события."""
    event_type = data.get("type")

    if event_type == "message_event":
        await _handle_button_event(data)
    elif event_type == "message_new":
        await _handle_message_new(data)


async def _handle_button_event(data: dict) -> None:
    """Обработка нажатия кнопки."""
    obj = data.get("object", {})
    user_id = obj.get("user_id")
    peer_id = obj.get("peer_id")
    event_id = obj.get("event_id")
    payload_str = obj.get("payload", "{}")

    # Валидация user_id
    from models import validate_user_id
    if not user_id or not validate_user_id(user_id):
        logger.warning(f"Invalid user_id in button event: {user_id}")
        return

    try:
        response, keyboard = await message_handler.handle_button_click(
            user_id, peer_id, event_id, payload_str
        )
        await vk_send_message(user_id, response, keyboard)
    except Exception as e:
        logger.error(f"handle_button_click error: {e}")
        await vk_send_message(user_id, T.BUTTON_ERROR_RESPONSE, get_main_keyboard())


def _extract_webhook_message_data(data: dict) -> tuple[Optional[int], str]:
    """Извлекает user_id и текст из webhook данных."""
    message = data.get("object", {}).get("message", {})
    user_id = message.get("from_id")
    text = message.get("body", "") or message.get("text", "")
    return user_id, text


async def _process_webhook_message(user_id: int, text: str) -> tuple[str, str]:
    """Обрабатывает сообщение из webhook. Возвращает (response, keyboard)."""
    try:
        response, keyboard = await message_handler.handle_text(user_id, text)
        return response, keyboard
    except Exception as e:
        logger.error(f"handle_text error: {e}")
        return T.ERROR_RESPONSE, get_main_keyboard()


async def _handle_message_new(data: dict) -> None:
    """Обработка нового сообщения из webhook."""
    # Извлечение данных из сообщения
    user_id, text = _extract_webhook_message_data(data)

    if not text:
        return
    
    # Валидация user_id
    from models import validate_user_id
    if not user_id or not validate_user_id(user_id):
        logger.warning(f"Invalid user_id in webhook message: {user_id}")
        return
    
    # Проверка дедупликации и кулдауна
    if not await _acquire_and_check(user_id, text=text):
        return

    from logger import _mask_pii
    logger.info(f"Message from {user_id}: {_mask_pii(text[:50])}")

    # Обработка сообщения и отправка ответа
    response, keyboard = await _process_webhook_message(user_id, text)
    await vk_send_message(user_id, response, keyboard)
    
    # Обновляем метрики
    try:
        from core.monitoring import metrics
        from models import MessageIntent
        metrics.increment_messages(MessageIntent.UNKNOWN.value, "webhook")
    except Exception:
        pass


def _extract_text_from_longpoll(data: list) -> str:
    """Извлекает текст из longpoll-данных."""
    if len(data) > 6:
        raw_text = data[6]
    elif len(data) > 5:
        raw_text = data[5]
    else:
        return ""

    if isinstance(raw_text, str):
        return raw_text
    if isinstance(raw_text, bytes):
        return raw_text.decode('windows-1251', errors='replace')
    return str(raw_text)


# --- Longpoll runner ---
async def run_longpoll() -> None:
    """Запуск Long Poll режима."""
    from vk_longpoll.client import VKLongPoll

    longpoll = VKLongPoll()
    logger.info("Starting VK Long Poll mode...")

    try:
        await longpoll.start(handle_vk_event)
    except KeyboardInterrupt:
        longpoll.stop()
    except Exception as e:
        logger.error(f"Long Poll error: {e}")


# --- Graceful shutdown ---
async def shutdown() -> None:
    """Graceful shutdown всех ресурсов."""
    logger.info("Shutting down...")
    
    # Останавливаем Prometheus сервер
    try:
        from core.monitoring import metrics
        metrics.stop_server()
    except Exception:
        pass
    
    # Отправляем алерт о завершении работы
    try:
        from core.alerting import alert_manager
        await alert_manager.shutdown_alert("Bot shutting down gracefully")
    except Exception:
        pass
    
    await container.shutdown()
    logger.info("Shutdown complete")


# --- Main ---
async def run() -> None:
    """Запуск бота с graceful shutdown."""
    from config import PROMETHEUS_ENABLED, PROMETHEUS_PORT
    from core.alerting import alert_manager
    from core.monitoring import metrics
    
    mode = sys.argv[1] if len(sys.argv) > 1 else "longpoll"
    
    # Запускаем Prometheus сервер если включен
    if PROMETHEUS_ENABLED:
        metrics.start_server()
        logger.info(f"Prometheus metrics available at http://localhost:{PROMETHEUS_PORT}/metrics")
    
    # Отправляем алерт о запуске
    if mode == "webhook":
        await alert_manager.startup_alert("Bot started in webhook mode")
    else:
        await alert_manager.startup_alert("Bot started in longpoll mode")

    if mode == "webhook":
        import uvicorn
        from server import app
        logger.info("Starting in webhook mode...")
        config = uvicorn.Config(app, host="0.0.0.0", port=8000)
        server = uvicorn.Server(config)
        await server.serve()
    else:
        try:
            await run_longpoll()
        finally:
            await shutdown()


if __name__ == "__main__":
    import sys
    import traceback
    
    try:
        asyncio.run(run())
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        logger.error(traceback.format_exc())
        sys.exit(1)
