"""Утилиты для работы с персональными данными (PII)."""
import re
from typing import Any


def mask_pii(text: Any) -> Any:
    """Маскирует персональные данные: телефоны, email, токены, карты, паспорта, ИНН, IP.

    Args:
        text: Входные данные. Если не строка — возвращаются без изменений.

    Returns:
        Строка с замаскированными PII или исходное значение если не строка.
    """
    if not text or not isinstance(text, str):
        return text

    # Маскируем телефоны: +7-XXX-XXX-XX-XX, +7XXXXXXXXXX, 8-XXX-XXX-XX-XX
    text = re.sub(
        r"(\+7|8)[-\s]?\(?\d{3}\)?[-\s]?\d{3}[-\s]?\d{2}[-\s]?\d{2}",
        "***-***-****-**",
        text,
    )
    # Маскируем телефоны с префиксом "телефон"
    text = re.sub(
        r"(?i)(телефон\s*[:\-]?\s*)\d{3}[-\s]?\d{3}[-\s]?\d{2}[-\s]?\d{2}",
        r"\1***-***-****-**",
        text,
    )

    # Маскируем email
    text = re.sub(
        r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+",
        "***@***.***",
        text,
    )

    # Маскируем токены и ключи
    text = re.sub(
        r"(token|key|secret|password|api[_-]?key|access[_-]?token|auth[_-]?token)\s*[:=]\s*[\"\']?([\w\-_.]+)[\"\']?",
        r"\1: ***",
        text,
        flags=re.IGNORECASE,
    )

    # Маскируем номера банковских карт (16 цифр с разделителями)
    text = re.sub(
        r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b",
        "****-****-****-****",
        text,
    )
    # Без разделителей
    text = re.sub(r"\b\d{16}\b", "****-****-****-****", text)

    # Маскируем номера паспортов РФ (серия + номер)
    text = re.sub(r"\b\d{4}\s+\d{6}\b", "**** ******", text)

    # Маскируем ИНН (10 или 12 цифр)
    text = re.sub(r"\b\d{10}\b", "**********", text)
    text = re.sub(r"\b\d{12}\b", "************", text)

    # Маскируем IP адреса
    text = re.sub(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", "*.*.*.*", text)

    # Маскируем URL с токенами или ключами
    text = re.sub(
        r"(\?)(token|key|secret|password)\s*:\s*\*\*\*",
        r"\1\2=***",
        text,
        flags=re.IGNORECASE,
    )

    return text
