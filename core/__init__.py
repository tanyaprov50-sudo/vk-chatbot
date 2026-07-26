"""Core модули бота."""
from core.container import Container
from core.message_handler import MessageHandler
from core.intent_handler import IntentClassifier
from core.dialogue_flow import DialogueFlow, DialogueState
from core.vk_client import VKAPIClient
from core.response_templates import ResponseTemplates

__all__ = [
    'Container',
    'MessageHandler',
    'IntentClassifier',
    'DialogueFlow',
    'DialogueState',
    'VKAPIClient',
    'ResponseTemplates',
]
