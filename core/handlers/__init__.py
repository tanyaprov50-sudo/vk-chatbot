"""Handlers для обработки намерений."""
from core.handlers.order_handler import OrderHandler
from core.handlers.buy_handler import BuyHandler
from core.handlers.faq_handler import FaqHandler
from core.handlers.phone_handler import PhoneHandler
from core.handlers.feedback_handler import FeedbackHandler
from core.handlers.greeting_handler import GreetingHandler
from core.handlers.manager_handler import ManagerHandler

__all__ = [
    'OrderHandler',
    'BuyHandler',
    'FaqHandler',
    'PhoneHandler',
    'FeedbackHandler',
    'GreetingHandler',
    'ManagerHandler',
]
