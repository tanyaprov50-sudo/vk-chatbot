"""Unit tests для маскирования персональных данных (PII)."""
import pytest
from logger import _mask_pii


class TestPIIMasking:
    """Тесты функции маскирования PII."""

    def test_mask_pii_with_none(self):
        """Тест: маскирование None."""
        assert _mask_pii(None) is None

    def test_mask_pii_with_empty_string(self):
        """Тест: маскирование пустой строки."""
        assert _mask_pii("") == ""

    def test_mask_pii_with_non_string(self):
        """Тест: маскирование не строки."""
        assert _mask_pii(123) == 123
        assert _mask_pii([1, 2, 3]) == [1, 2, 3]

    # Тесты маскирования телефонов
    def test_mask_phone_with_plus7_dashes(self):
        """Тест: маскирование телефона +7-XXX-XXX-XX-XX."""
        text = "Мой телефон: +7-999-123-45-67"
        result = _mask_pii(text)
        assert "+7-999-123-45-67" not in result
        assert "***-***-****-**" in result

    def test_mask_phone_with_plus7_no_dashes(self):
        """Тест: маскирование телефона +7XXXXXXXXXX."""
        text = "Мой телефон: +79991234567"
        result = _mask_pii(text)
        assert "+79991234567" not in result
        assert "***-***-****-**" in result

    def test_mask_phone_with_8_dashes(self):
        """Тест: маскирование телефона 8-XXX-XXX-XX-XX."""
        text = "Мой телефон: 8-999-123-45-67"
        result = _mask_pii(text)
        assert "8-999-123-45-67" not in result
        assert "***-***-****-**" in result

    def test_mask_phone_with_8_no_dashes(self):
        """Тест: маскирование телефона 8XXXXXXXXXX."""
        text = "Мой телефон: 89991234567"
        result = _mask_pii(text)
        assert "89991234567" not in result
        assert "***-***-****-**" in result

    def test_mask_phone_with_spaces(self):
        """Тест: маскирование телефона с пробелами."""
        text = "Мой телефон: +7 999 123 45 67"
        result = _mask_pii(text)
        assert "+7 999 123 45 67" not in result
        assert "***-***-****-**" in result

    def test_mask_phone_with_parentheses(self):
        """Тест: маскирование телефона с скобками."""
        text = "Мой телефон: +7(999)123-45-67"
        result = _mask_pii(text)
        assert "+7(999)123-45-67" not in result
        assert "***-***-****-**" in result

    # Тесты маскирования email
    def test_mask_email_simple(self):
        """Тест: маскирование простого email."""
        text = "Мой email: test@example.com"
        result = _mask_pii(text)
        assert "test@example.com" not in result
        assert "***@***.***" in result

    def test_mask_email_with_dots(self):
        """Тест: маскирование email с точками."""
        text = "Мой email: first.last@example.com"
        result = _mask_pii(text)
        assert "first.last@example.com" not in result
        assert "***@***.***" in result

    def test_mask_email_with_plus(self):
        """Тест: маскирование email с плюсом."""
        text = "Мой email: test+filter@example.com"
        result = _mask_pii(text)
        assert "test+filter@example.com" not in result
        assert "***@***.***" in result

    # Тесты маскирования токенов и ключей
    def test_mask_token_with_equals(self):
        """Тест: маскирование токена с =."""
        text = "token=abc123secret"
        result = _mask_pii(text)
        assert "abc123secret" not in result
        assert "token: ***" in result

    def test_mask_token_with_colon(self):
        """Тест: маскирование токена с :."""
        text = "token: abc123secret"
        result = _mask_pii(text)
        assert "abc123secret" not in result
        assert "token: ***" in result

    def test_mask_token_case_insensitive(self):
        """Тест: маскирование токена (case insensitive)."""
        text = "TOKEN=abc123secret"
        result = _mask_pii(text)
        assert "abc123secret" not in result
        assert "TOKEN: ***" in result

    def test_mask_api_key(self):
        """Тест: маскирование api_key."""
        text = "api_key=my_secret_api_key_123"
        result = _mask_pii(text)
        assert "my_secret_api_key_123" not in result
        assert "api_key: ***" in result

    def test_mask_access_token(self):
        """Тест: маскирование access_token."""
        text = "access_token: eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9"
        result = _mask_pii(text)
        assert "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9" not in result
        assert "access_token: ***" in result

    def test_mask_bearer_token(self):
        """Тест: маскирование bearer токена."""
        text = "Authorization: Bearer abc123token"
        result = _mask_pii(text)
        # Bearer не должен быть замаскирован как ключ
        assert "Bearer" in result

    # Тесты маскирования банковских карт
    def test_mask_credit_card_with_dashes(self):
        """Тест: маскирование номера карты с дефисами."""
        text = "Мой карта: 1234-5678-9012-3456"
        result = _mask_pii(text)
        assert "1234-5678-9012-3456" not in result
        assert "****-****-****-****" in result

    def test_mask_credit_card_no_dashes(self):
        """Тест: маскирование номера карты без дефисов."""
        text = "Мой карта: 1234567890123456"
        result = _mask_pii(text)
        assert "1234567890123456" not in result
        assert "****-****-****-****" in result

    def test_mask_credit_card_with_spaces(self):
        """Тест: маскирование номера карты с пробелами."""
        text = "Мой карта: 1234 5678 9012 3456"
        result = _mask_pii(text)
        assert "1234 5678 9012 3456" not in result
        assert "****-****-****-****" in result

    # Тесты маскирования паспортов
    def test_mask_passport(self):
        """Тест: маскирование паспорта РФ."""
        text = "Мой паспорт: 1234 567890"
        result = _mask_pii(text)
        assert "1234 567890" not in result
        assert "**** ******" in result

    # Тесты маскирования ИНН
    def test_mask_inn_10_digits(self):
        """Тест: маскирование ИНН (10 цифр)."""
        text = "Мой ИНН: 1234567890"
        result = _mask_pii(text)
        assert "1234567890" not in result
        assert "**********" in result

    def test_mask_inn_12_digits(self):
        """Тест: маскирование ИНН (12 цифр)."""
        text = "Мой ИНН: 123456789012"
        result = _mask_pii(text)
        assert "123456789012" not in result
        assert "************" in result

    # Тесты маскирования IP адресов
    def test_mask_ip_address(self):
        """Тест: маскирование IP адреса."""
        text = "Мой IP: 192.168.1.1"
        result = _mask_pii(text)
        assert "192.168.1.1" not in result
        assert "*.*.*.*" in result

    def test_mask_localhost(self):
        """Тест: маскирование localhost."""
        text = "Мой IP: 127.0.0.1"
        result = _mask_pii(text)
        assert "127.0.0.1" not in result
        assert "*.*.*.*" in result

    # Тесты маскирования URL с токенами
    def test_mask_url_with_token(self):
        """Тест: маскирование URL с токеном."""
        text = "https://api.example.com?token=abc123secret"
        result = _mask_pii(text)
        assert "abc123secret" not in result
        assert "token=***" in result

    def test_mask_url_with_key(self):
        """Тест: маскирование URL с ключом."""
        text = "https://api.example.com?key=my_secret_key"
        result = _mask_pii(text)
        assert "my_secret_key" not in result
        assert "key=***" in result

    # Тесты множественного маскирования
    def test_mask_multiple_pii(self):
        """Тест: маскирование нескольких PII в одном тексте."""
        text = "Мой телефон: +7-999-123-45-67, email: test@example.com, карта: 1234-5678-9012-3456"
        result = _mask_pii(text)
        assert "+7-999-123-45-67" not in result
        assert "test@example.com" not in result
        assert "1234-5678-9012-3456" not in result
        assert "***-***-****-**" in result
        assert "***@***.***" in result
        assert "****-****-****-****" in result

    def test_mask_no_pii(self):
        """Тест: текст без PII не изменяется."""
        text = "Привет, как дела?"
        result = _mask_pii(text)
        assert result == text

    def test_mask_partial_pii(self):
        """Тест: частичное совпадение PII не маскируется."""
        text = "Мой номер: 12345"
        result = _mask_pii(text)
        # 5 цифр не должны маскироваться как карта
        assert "12345" in result


class TestPIIFilterLogging:
    """Тесты интеграции PII фильтра с логированием."""

    def test_pii_filter_in_logger(self, test_env, caplog):
        """Тест: PII фильтр работает в logger."""
        import logging
        from logger import logger, _mask_pii
        
        # Устанавливаем level DEBUG для теста
        logger.setLevel(logging.DEBUG)
        
        # Логируем текст с PII
        test_text = "User +7-999-123-45-67 sent message"
        logger.info(test_text)
        
        # Проверяем, что в логах PII замаскирован
        log_output = caplog.text
        assert "+7-999-123-45-67" not in log_output
        assert "***-***-****-**" in log_output
