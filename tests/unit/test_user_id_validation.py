"""Unit tests для валидации user_id."""
import pytest
from models import validate_user_id, assert_valid_user_id, MIN_VALID_USER_ID, MAX_VALID_USER_ID


class TestUserIDValidation:
    """Тесты валидации user_id."""

    def test_validate_valid_user_ids(self):
        """Тест: валидные user_id проходят валидацию."""
        assert validate_user_id(1) is True
        assert validate_user_id(123) is True
        assert validate_user_id(789012) is True
        assert validate_user_id(123456789) is True
        assert validate_user_id(MAX_VALID_USER_ID) is True

    def test_validate_invalid_user_ids(self):
        """Тест: невалидные user_id не проходят валидацию."""
        assert validate_user_id(0) is False
        assert validate_user_id(-1) is False
        assert validate_user_id(-123) is False
        assert validate_user_id(MAX_VALID_USER_ID + 1) is False

    def test_validate_non_integer(self):
        """Тест: не integer значения не проходят валидацию."""
        assert validate_user_id("123") is False
        assert validate_user_id(123.45) is False
        assert validate_user_id(None) is False
        assert validate_user_id([123]) is False
        assert validate_user_id({"id": 123}) is False

    def test_validate_boundary_values(self):
        """Тест: граничные значения."""
        assert validate_user_id(MIN_VALID_USER_ID) is True
        assert validate_user_id(MIN_VALID_USER_ID - 1) is False
        assert validate_user_id(MAX_VALID_USER_ID) is True
        assert validate_user_id(MAX_VALID_USER_ID + 1) is False

    def test_assert_valid_user_id_success(self):
        """Тест: assert_valid_user_id не вызывает ошибку для валидных ID."""
        assert_valid_user_id(123)  # Не должно вызвать ошибку
        assert_valid_user_id(MAX_VALID_USER_ID)  # Не должно вызвать ошибку

    def test_assert_valid_user_id_failure(self):
        """Тест: assert_valid_user_id вызывает ValueError для невалидных ID."""
        with pytest.raises(ValueError) as exc_info:
            assert_valid_user_id(0)
        assert "Invalid user_id" in str(exc_info.value)

        with pytest.raises(ValueError) as exc_info:
            assert_valid_user_id(-1)
        assert "Invalid user_id" in str(exc_info.value)

        with pytest.raises(ValueError) as exc_info:
            assert_valid_user_id(MAX_VALID_USER_ID + 1)
        assert "Invalid user_id" in str(exc_info.value)

    def test_assert_valid_user_id_with_context(self):
        """Тест: assert_valid_user_id включает контекст в ошибку."""
        with pytest.raises(ValueError) as exc_info:
            assert_valid_user_id(0, "Test context")
        assert "Test context" in str(exc_info.value)


class TestUserIDInModels:
    """Тесты валидации user_id в Pydantic моделях."""

    def test_user_model_valid_id(self):
        """Тест: User модель принимает валидный user_id."""
        from models import User
        from datetime import datetime
        
        user = User(
            user_id=123,
            first_name="Test",
            last_name="User"
        )
        assert user.user_id == 123

    def test_message_model_valid_id(self):
        """Тест: Message модель принимает валидный user_id."""
        from models import Message, MessageIntent
        from datetime import datetime
        
        msg = Message(
            message_id=1,
            user_id=123,
            text="Test message",
            intent=MessageIntent.FAQ
        )
        assert msg.user_id == 123

    def test_handoff_request_model_valid_id(self):
        """Тест: HandoffRequest модель принимает валидный user_id."""
        from models import HandoffRequest
        from datetime import datetime
        
        request = HandoffRequest(
            user_id=123,
            user_name="Test User",
            topic="test",
            original_message="test message"
        )
        assert request.user_id == 123

    def test_dialog_state_model_valid_id(self):
        """Тест: DialogState модель принимает валидный user_id."""
        from models import DialogState
        
        state = DialogState(user_id=123)
        assert state.user_id == 123


class TestUserIDInServer:
    """Тесты валидации user_id в server.py."""

    def test_message_request_valid_user_id(self, test_env):
        """Тест: MessageRequest принимает валидный user_id."""
        from server import MessageRequest
        
        request = MessageRequest(user_id=123, message="test")
        assert request.user_id == 123

    def test_message_request_invalid_user_id_zero(self, test_env):
        """Тест: MessageRequest отвергает user_id=0."""
        from server import MessageRequest
        from pydantic import ValidationError
        
        with pytest.raises(ValidationError) as exc_info:
            MessageRequest(user_id=0, message="test")
        assert "greater than 0" in str(exc_info.value).lower() or "gt" in str(exc_info.value).lower()

    def test_message_request_invalid_user_id_negative(self, test_env):
        """Тест: MessageRequest отвергает отрицательный user_id."""
        from server import MessageRequest
        from pydantic import ValidationError
        
        with pytest.raises(ValidationError) as exc_info:
            MessageRequest(user_id=-123, message="test")
        assert "greater than 0" in str(exc_info.value).lower() or "gt" in str(exc_info.value).lower()
