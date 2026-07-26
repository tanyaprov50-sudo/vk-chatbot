from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from enum import Enum


# Валидация user_id: должен быть положительным integer
MIN_VALID_USER_ID = 1
MAX_VALID_USER_ID = 2**63 - 1  # Максимум для signed 64-bit integer


def validate_user_id(user_id: int) -> bool:
    """Валидирует user_id VK.
    
    Args:
        user_id: ID пользователя VK
        
    Returns:
        True если user_id валиден, False иначе
    """
    return isinstance(user_id, int) and MIN_VALID_USER_ID <= user_id <= MAX_VALID_USER_ID


def assert_valid_user_id(user_id: int, context: str = "") -> None:
    """Проверяет валидность user_id и вызывает ValueError если невалиден.
    
    Args:
        user_id: ID пользователя VK
        context: Контекст для сообщения об ошибке
        
    Raises:
        ValueError: Если user_id невалиден
    """
    if not validate_user_id(user_id):
        raise ValueError(f"Invalid user_id: {user_id}. Must be positive integer. {context}")


class UserRole(str, Enum):
    CLIENT = "client"
    MANAGER = "manager"


class MessageIntent(str, Enum):
    FAQ = "faq"
    FAQ_PRODUCTS = "faq_products"
    ORDER_STATUS = "order_status"
    BUY = "buy"
    PRICING = "pricing"
    DELIVERY = "delivery"
    SUPPORT = "support"
    FEEDBACK = "feedback"
    MANAGER_REQUEST = "manager_request"
    GREETING = "greeting"
    UNKNOWN = "unknown"


class FeedbackType(str, Enum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"


class User(BaseModel):
    user_id: int
    first_name: str
    last_name: str
    role: UserRole = UserRole.CLIENT
    created_at: datetime = Field(default_factory=datetime.now)


class Message(BaseModel):
    message_id: int
    user_id: int
    text: str
    intent: MessageIntent = MessageIntent.UNKNOWN
    timestamp: datetime = Field(default_factory=datetime.now)
    response: Optional[str] = None
    confidence: float = 0.0


class Order(BaseModel):
    order_number: str
    phone: Optional[str] = None
    status: str


class Feedback(BaseModel):
    timestamp: str
    user_id: str
    topic: str
    message: str


class HandoffRequest(BaseModel):
    user_id: int
    user_name: str
    topic: str
    original_message: str
    order_id: Optional[str] = None
    phone: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)
    resolved: bool = False


class FAQEntry(BaseModel):
    id: int
    question: str
    answer: str
    tags: list[str] = Field(default_factory=list)


class DialogueState(BaseModel):
    user_id: int
    awaiting_order_id: bool = False
    awaiting_phone: bool = False
    awaiting_feedback: bool = False
    awaiting_buy_details: bool = False
    last_intent: MessageIntent = MessageIntent.UNKNOWN
    context: dict = Field(default_factory=dict)

    def reset(self):
        """Сбрасывает состояние в начальное."""
        self.awaiting_order_id = False
        self.awaiting_phone = False
        self.awaiting_feedback = False
        self.awaiting_buy_details = False
        self.context = {}


# Алиас для обратной совместимости
DialogState = DialogueState


class ManagerTemplates(BaseModel):
    handoff_message: str
    handoff_fields: list[str] = Field(default_factory=list)
    queue_rule: str
    client_message: str = "Спасибо! Я передал ваш вопрос менеджеру. Он скоро свяжется с вами."
