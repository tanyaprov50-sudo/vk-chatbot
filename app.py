"""Обратная совместимость — импортирует из core/main.py."""
from core.main import (
    container,
    message_handler,
    vk_client,
    _acquire_and_check,
    vk_send_message,
    handle_vk_event,
    shutdown,
    run,
    analytics,
    dialogue_storage,
)

knowledge_base = container.knowledge_base
order_checker = container.order_checker
manager_handoff = container.manager_handoff
ai_client = container.ai_client
fallback_rules = container.fallback_rules

__all__ = [
    'container', 'message_handler', 'vk_client',
    '_acquire_and_check', 'vk_send_message',
    'handle_vk_event', 'shutdown', 'run',
    'analytics', 'dialogue_storage',
    'knowledge_base', 'order_checker', 'manager_handoff',
    'ai_client', 'fallback_rules',
]

if __name__ == "__main__":
    import asyncio
    asyncio.run(run())
