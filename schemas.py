from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator
import re
from logger import logger


class FAQEntrySchema(BaseModel):
    id: int
    question: str = Field(..., min_length=1, max_length=500)
    answer: str = Field(..., min_length=1, max_length=2000)
    tags: List[str] = Field(default_factory=list)

    @field_validator('tags')
    @classmethod
    def validate_tags(cls, v):
        valid_tags = {
            'products', 'services', 'automation', 'sales', 'order', 'status',
            'delivery', 'support', 'feedback', 'manager', 'pricing',
            'company', 'about', 'advantages', 'benefits', 'cost',
            'contact', 'contacts', 'payment', 'start', 'onboarding',
            'customization', 'adaptation', 'selection', 'recommendation',
            'location',
            'продукты', 'услуги', 'заказ', 'статус', 'доставка', 'сроки',
            'поддержка', 'помощь', 'ошибка', 'отзыв', 'жалоба', 'обратная связь',
            'менеджер', 'оператор', 'компания', 'кто вы', 'отличия', 'преимущества',
            'цена', 'стоимость', 'тариф', 'контакты', 'связь', 'оплата', 'платеж', 'расчет',
            'начать', 'подключение', 'доработка', 'настройка', 'кастомизация',
            'подбор', 'выбор', 'консультация',
            'опыт', 'кейс', 'адрес', 'время работы', 'демо', 'пробный',
            'оформление', 'заказать', 'купить', 'оформ',
            'автоматизация', 'отдел продаж', 'бот', 'чат-бот', 'лиды', 'продажи',
            'гарантия', 'возврат', 'договор',
            'когда готово', 'время', 'этапы',
            'быстро', 'как быстро', 'скорость', 'сделать', 'выполнить',
        }
        # Фильтруем невалидные теги с предупреждением, а не ошибкой
        valid_v = []
        for tag in v:
            if tag not in valid_tags:
                logger.warning(f"Unknown FAQ tag: '{tag}'. Valid tags: {sorted(valid_tags)}")
            else:
                valid_v.append(tag)
        return valid_v


class OrderSchema(BaseModel):
    order_number: str = Field(..., pattern=r'^[A-Z]-\d{4}$')
    phone: Optional[str] = Field(None, pattern=r'^\+7-\d{3}-\d{3}-\d{2}-\d{2}$')
    status: str = Field(..., min_length=1, max_length=50)

    @field_validator('status')
    @classmethod
    def validate_status(cls, v):
        valid_statuses = {'В обработке', 'Отправлен', 'Доставлен', 'Отменён'}
        if v not in valid_statuses:
            raise ValueError(f'Invalid status: {v}. Valid statuses: {valid_statuses}')
        return v


class FeedbackSchema(BaseModel):
    timestamp: str
    user_id: str = Field(..., min_length=1)
    topic: str = Field(..., min_length=1, max_length=50)
    message: str = Field(..., min_length=1, max_length=2000)

    @field_validator('topic')
    @classmethod
    def validate_topic(cls, v):
        valid_topics = {'support', 'delivery', 'products', 'general', 'feedback', 'manager',
                        'Новый заказ', 'Вопрос по ценам', 'Сроки выполнения',
                        'Техническая поддержка', 'Обратная связь', 'Запрос менеджеру',
                        'Не найден ответ в базе знаний', 'Необработанный запрос'}
        if v not in valid_topics:
            raise ValueError(f'Invalid topic: {v}. Valid topics: {valid_topics}')
        return v

    @field_validator('timestamp')
    @classmethod
    def validate_timestamp(cls, v):
        try:
            datetime.fromisoformat(v)
        except ValueError:
            raise ValueError(f'Invalid timestamp format: {v}. Use ISO 8601 format.')
        return v


class ManagerTemplatesSchema(BaseModel):
    handoff_message: str = Field(..., min_length=1, max_length=1000)
    handoff_fields: List[str] = Field(..., min_length=1)
    queue_rule: str = Field(..., min_length=1, max_length=1000)

    @field_validator('handoff_fields')
    @classmethod
    def validate_handoff_fields(cls, v):
        valid_fields = {'user_id', 'username', 'topic', 'question', 'timestamp', 'order_number_optional'}
        for field in v:
            if field not in valid_fields:
                raise ValueError(f'Invalid field: {field}. Valid fields: {valid_fields}')
        return v


class WebhookEventSchema(BaseModel):
    type: str = Field(..., min_length=1)
    group_id: Optional[int] = None
    object: Optional[dict] = None
    event_id: Optional[str] = None
    secret: Optional[str] = None
    v: Optional[str] = None

    @field_validator('type')
    @classmethod
    def validate_type(cls, v):
        valid_types = {
            'confirmation', 'message_new', 'message_reply',
            'wall_post_new', 'wall_reply_new', 'group_join',
            'group_leave', 'photo_new', 'video_new', 'audio_new'
        }
        if v not in valid_types:
            logger.warning(f"Unknown event type: {v}")
        return v


class MessageObjectSchema(BaseModel):
    message_id: Optional[int] = None
    user_id: Optional[int] = None
    from_id: Optional[int] = None
    date: Optional[int] = None
    text: Optional[str] = None
    random_id: Optional[int] = None


class HandoffQueueItemSchema(BaseModel):
    user_id: int
    username: str
    topic: str
    question: str
    timestamp: str
    order_number_optional: Optional[str] = None
    resolved: bool = False

    @field_validator('timestamp')
    @classmethod
    def validate_timestamp(cls, v):
        try:
            datetime.fromisoformat(v)
        except ValueError:
            raise ValueError(f'Invalid timestamp format: {v}. Use ISO 8601 format.')
        return v


def validate_faq_entry(data: dict) -> FAQEntrySchema:
    return FAQEntrySchema(**data)


def validate_order(data: dict) -> OrderSchema:
    return OrderSchema(**data)


def validate_feedback(data: dict) -> FeedbackSchema:
    return FeedbackSchema(**data)


def validate_manager_templates(data: dict) -> ManagerTemplatesSchema:
    return ManagerTemplatesSchema(**data)


def validate_webhook_event(data: dict) -> WebhookEventSchema:
    return WebhookEventSchema(**data)
