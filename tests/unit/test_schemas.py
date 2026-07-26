"""Unit tests для валидации схем (Pydantic models)."""
import pytest
from pydantic import ValidationError
from datetime import datetime
from schemas import (
    FAQEntrySchema,
    OrderSchema,
    FeedbackSchema,
    ManagerTemplatesSchema,
    HandoffQueueItemSchema,
    WebhookEventSchema,
    MessageObjectSchema,
    validate_faq_entry,
    validate_order,
    validate_feedback,
    validate_manager_templates,
    validate_fallback_rules,
    validate_webhook_event,
)


class TestFAQEntrySchema:
    """Тесты валидации FAQEntrySchema."""

    def test_valid_faq_entry(self):
        """Тест: валидная FAQ запись."""
        data = {
            "id": 1,
            "question": "Что такое бот?",
            "answer": "Бот - это программа для автоматизации задач",
            "tags": ["бот", "automation"]
        }
        entry = FAQEntrySchema(**data)
        assert entry.id == 1
        assert entry.question == "Что такое бот?"
        assert entry.answer == "Бот - это программа для автоматизации задач"
        assert "бот" in entry.tags

    def test_faq_entry_min_length(self):
        """Тест: проверка минимальной длины вопроса и ответа."""
        with pytest.raises(ValidationError) as exc_info:
            FAQEntrySchema(
                id=1,
                question="",  # слишком коротко
                answer="Ответ"
            )
        assert "question" in str(exc_info.value)

    def test_faq_entry_max_length(self):
        """Тест: проверка максимальной длины вопроса и ответа."""
        with pytest.raises(ValidationError) as exc_info:
            FAQEntrySchema(
                id=1,
                question="a" * 501,  # слишком длинно
                answer="Ответ"
            )
        assert "question" in str(exc_info.value)

    def test_faq_entry_invalid_tags(self, caplog):
        """Тест: проверка невалидных тегов."""
        with caplog.at_level("WARNING"):
            entry = FAQEntrySchema(
                id=1,
                question="Вопрос?",
                answer="Ответ",
                tags=["invalid_tag_xyz"]
            )
            # Невалидные теги фильтруются
            assert "invalid_tag_xyz" not in entry.tags
            # Проверяем, что было залогировано предупреждение
            assert "Unknown FAQ tag" in caplog.text

    def test_faq_entry_valid_tags(self):
        """Тест: проверка валидных тегов."""
        entry = FAQEntrySchema(
            id=1,
            question="Вопрос?",
            answer="Ответ",
            tags=["products", "support", "юслуги"]
        )
        assert "products" in entry.tags
        assert "support" in entry.tags


class TestOrderSchema:
    """Тесты валидации OrderSchema."""

    def test_valid_order(self):
        """Тест: валидный заказ."""
        data = {
            "order_number": "A-1234",
            "phone": "+7-999-999-99-99",
            "status": "В обработке"
        }
        order = OrderSchema(**data)
        assert order.order_number == "A-1234"
        assert order.phone == "+7-999-999-99-99"
        assert order.status == "В обработке"

    def test_order_number_pattern(self):
        """Тест: проверка паттерна номера заказа."""
        # Валидные форматы
        for order_number in ["A-1234", "B-5678", "X-9012"]:
            order = OrderSchema(
                order_number=order_number,
                status="В обработке"
            )
            assert order.order_number == order_number

    def test_order_number_invalid_pattern(self):
        """Тест: невалидный формат номера заказа."""
        with pytest.raises(ValidationError) as exc_info:
            OrderSchema(
                order_number="1234",  # нет буквы и дефиса
                status="В обработке"
            )
        assert "order_number" in str(exc_info.value)

    def test_order_phone_pattern(self):
        """Тест: проверка паттерна телефона."""
        order = OrderSchema(
            order_number="A-1234",
            phone="+7-999-999-99-99",
            status="В обработке"
        )
        assert order.phone == "+7-999-999-99-99"

    def test_order_phone_invalid_pattern(self):
        """Тест: невалидный формат телефона."""
        with pytest.raises(ValidationError) as exc_info:
            OrderSchema(
                order_number="A-1234",
                phone="999-999-99-99",  # нет +7
                status="В обработке"
            )
        assert "phone" in str(exc_info.value)

    def test_order_phone_optional(self):
        """Тест: телефон не обязателен."""
        order = OrderSchema(
            order_number="A-1234",
            phone=None,
            status="В обработке"
        )
        assert order.phone is None

    def test_order_status_validation(self):
        """Тест: валидация статуса."""
        valid_statuses = ["В обработке", "Отправлен", "Доставлен", "Отменён"]
        for status in valid_statuses:
            order = OrderSchema(
                order_number="A-1234",
                status=status
            )
            assert order.status == status

    def test_order_status_invalid(self):
        """Тест: невалидный статус."""
        with pytest.raises(ValidationError) as exc_info:
            OrderSchema(
                order_number="A-1234",
                status="Неизвестный"
            )
        assert "status" in str(exc_info.value)


class TestFeedbackSchema:
    """Тесты валидации FeedbackSchema."""

    def test_valid_feedback(self):
        """Тест: валидный отзыв."""
        data = {
            "timestamp": "2024-01-01T12:00:00",
            "user_id": "123",
            "topic": "support",
            "message": "Отличный сервис!"
        }
        feedback = FeedbackSchema(**data)
        assert feedback.timestamp == "2024-01-01T12:00:00"
        assert feedback.user_id == "123"
        assert feedback.topic == "support"
        assert feedback.message == "Отличный сервис!"

    def test_feedback_timestamp_validation(self):
        """Тест: валидация timestamp."""
        with pytest.raises(ValidationError) as exc_info:
            FeedbackSchema(
                timestamp="invalid-date",
                user_id="123",
                topic="support",
                message="Test"
            )
        assert "timestamp" in str(exc_info.value)

    def test_feedback_topic_validation(self):
        """Тест: валидация темы."""
        valid_topics = [
            "support", "delivery", "products", "general", "feedback", "manager",
            "Новый заказ", "Вопрос по ценам", "Сроки выполнения",
            "Техническая поддержка", "Обратная связь", "Запрос менеджеру",
            "Не найден ответ в базе знаний", "Необработанный запрос"
        ]
        for topic in valid_topics:
            feedback = FeedbackSchema(
                timestamp="2024-01-01T12:00:00",
                user_id="123",
                topic=topic,
                message="Test"
            )
            assert feedback.topic == topic

    def test_feedback_topic_invalid(self):
        """Тест: невалидная тема."""
        with pytest.raises(ValidationError) as exc_info:
            FeedbackSchema(
                timestamp="2024-01-01T12:00:00",
                user_id="123",
                topic="invalid_topic",
                message="Test"
            )
        assert "topic" in str(exc_info.value)

    def test_feedback_message_length(self):
        """Тест: проверка длины сообщения."""
        with pytest.raises(ValidationError) as exc_info:
            FeedbackSchema(
                timestamp="2024-01-01T12:00:00",
                user_id="123",
                topic="support",
                message=""  # слишком коротко
            )
        assert "message" in str(exc_info.value)


class TestManagerTemplatesSchema:
    """Тесты валидации ManagerTemplatesSchema."""

    def test_valid_templates(self):
        """Тест: валидные шаблоны."""
        data = {
            "handoff_message": "Передаю обращение менеджеру",
            "handoff_fields": ["user_id", "topic", "question"],
            "queue_rule": "Первый пришел - первый обслужен"
        }
        templates = ManagerTemplatesSchema(**data)
        assert templates.handoff_message == "Передаю обращение менеджеру"
        assert "user_id" in templates.handoff_fields
        assert templates.queue_rule == "Первый пришел - первый обслужен"

    def test_templates_min_length(self):
        """Тест: проверка минимальной длины полей."""
        with pytest.raises(ValidationError) as exc_info:
            ManagerTemplatesSchema(
                handoff_message="",  # слишком коротко
                handoff_fields=["user_id"],
                queue_rule="Rule"
            )
        assert "handoff_message" in str(exc_info.value)

    def test_templates_max_length(self):
        """Тест: проверка максимальной длины полей."""
        with pytest.raises(ValidationError) as exc_info:
            ManagerTemplatesSchema(
                handoff_message="a" * 1001,  # слишком длинно
                handoff_fields=["user_id"],
                queue_rule="Rule"
            )
        assert "handoff_message" in str(exc_info.value)

    def test_templates_handoff_fields(self):
        """Тест: валидация handoff_fields."""
        with pytest.raises(ValidationError) as exc_info:
            ManagerTemplatesSchema(
                handoff_message="Message",
                handoff_fields=[],  # пустой список
                queue_rule="Rule"
            )
        assert "handoff_fields" in str(exc_info.value)

    def test_templates_invalid_field(self):
        """Тест: невалидное поле в handoff_fields."""
        with pytest.raises(ValidationError) as exc_info:
            ManagerTemplatesSchema(
                handoff_message="Message",
                handoff_fields=["invalid_field"],
                queue_rule="Rule"
            )
        assert "handoff_fields" in str(exc_info.value)


class TestWebhookEventSchema:
    """Тесты валидации WebhookEventSchema."""

    def test_valid_webhook_event(self):
        """Тест: валидное webhook событие."""
        data = {
            "type": "message_new",
            "group_id": 123456,
            "event_id": "event_123",
            "secret": "test_secret",
            "v": "5.199"
        }
        event = WebhookEventSchema(**data)
        assert event.type == "message_new"
        assert event.group_id == 123456
        assert event.event_id == "event_123"

    def test_webhook_event_type_validation(self, caplog):
        """Тест: валидация типа события."""
        with caplog.at_level("WARNING"):
            event = WebhookEventSchema(
                type="unknown_event",
                group_id=123456
            )
            # Неизвестный тип не должен вызывать ошибку, но может логироваться
            assert event.type == "unknown_event"

    def test_webhook_event_invalid_type(self):
        """Тест: невалидный тип события (слишком коротко)."""
        with pytest.raises(ValidationError) as exc_info:
            WebhookEventSchema(
                type="",  # слишком коротко
                group_id=123456
            )
        assert "type" in str(exc_info.value)


class TestValidationFunctions:
    """Тесты функций валидации."""

    def test_validate_faq_entry(self):
        """Тест: валидация FAQ entry."""
        data = {
            "id": 1,
            "question": "Вопрос?",
            "answer": "Ответ",
            "tags": ["test"]
        }
        result = validate_faq_entry(data)
        assert isinstance(result, FAQEntrySchema)

    def test_validate_faq_entry_invalid(self):
        """Тест: валидация невалидного FAQ entry."""
        data = {
            "id": 1,
            "question": "",  # слишком коротко
            "answer": "Ответ"
        }
        with pytest.raises(ValidationError):
            validate_faq_entry(data)

    def test_validate_order(self):
        """Тест: валидация заказа."""
        data = {
            "order_number": "A-1234",
            "phone": "+7-999-999-99-99",
            "status": "В обработке"
        }
        result = validate_order(data)
        assert isinstance(result, OrderSchema)

    def test_validate_order_invalid(self):
        """Тест: валидация невалидного заказа."""
        data = {
            "order_number": "1234",  # невалидный формат
            "status": "В обработке"
        }
        with pytest.raises(ValidationError):
            validate_order(data)

    def test_validate_feedback(self):
        """Тест: валидация отзыва."""
        data = {
            "timestamp": "2024-01-01T12:00:00",
            "user_id": "123",
            "topic": "support",
            "message": "Тестовый отзыв"
        }
        result = validate_feedback(data)
        assert isinstance(result, FeedbackSchema)

    def test_validate_feedback_invalid(self):
        """Тест: валидация невалидного отзыва."""
        data = {
            "timestamp": "invalid",
            "user_id": "123",
            "topic": "support",
            "message": "Тест"
        }
        with pytest.raises(ValidationError):
            validate_feedback(data)

    def test_validate_manager_templates(self):
        """Тест: валидация шаблонов менеджера."""
        data = {
            "handoff_message": "Сообщение",
            "handoff_fields": ["user_id", "topic"],
            "queue_rule": "Правило"
        }
        result = validate_manager_templates(data)
        assert isinstance(result, ManagerTemplatesSchema)


class TestEdgeCases:
    """Тесты边овых случаев."""

    def test_empty_dict_validation(self):
        """Тест: валидация пустого словаря."""
        with pytest.raises(ValidationError):
            validate_faq_entry({})

    def test_extra_fields_validation(self):
        """Тест: валидация с дополнительными полями."""
        data = {
            "id": 1,
            "question": "Вопрос?",
            "answer": "Ответ",
            "tags": ["test"],
            "extra_field": "value"  # дополнительное поле
        }
        # Pydantic должен проигнорировать дополнительные поля по умолчанию
        result = validate_faq_entry(data)
        assert result.id == 1

    def test_missing_required_field(self):
        """Тест: отсутствие обязательного поля."""
        data = {
            "question": "Вопрос?",
            "answer": "Ответ"
        }
        with pytest.raises(ValidationError) as exc_info:
            validate_faq_entry(data)
        assert "id" in str(exc_info.value)
