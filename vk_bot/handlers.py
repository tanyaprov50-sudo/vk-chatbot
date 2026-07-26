import re
from typing import Optional


def extract_order_id(text: str) -> Optional[str]:
    """Извлекает номер заказа из текста.
    
    Поддерживаемые форматы:
    - A-1234 (стандартный)
    - A1234 (без дефиса)
    - А-1234 (русская буква А)
    - заказ 1234 (автоматически добавит A-)
    
    Returns:
        Номер заказа в формате A-XXXX или None
    """
    if not text:
        return None
    
    # Паттерн 1: Буква-дефис-цифры (A-1234, А-1234)
    match = re.search(r"([A-Za-zА-Яа-яЁё])\s*[-–—]\s*(\d{4})", text, re.IGNORECASE)
    if match:
        letter = match.group(1).upper()
        # Нормализуем русские буквы в латинские
        if letter in "АБВГДЕЖЗИКЛМНОПРСТУФХЦЧШЩЭЮЯ":
            letter = "A"
        return f"{letter}-{match.group(2)}"
    
    # Паттерн 2: Буква сразу цифры (A1234)
    match = re.search(r"([A-Za-zА-Яа-яЁё])(\d{4})", text)
    if match:
        letter = match.group(1).upper()
        if letter in "АБВГДЕЖЗИКЛМНОПРСТУФХЦЧШЩЭЮЯ":
            letter = "A"
        return f"{letter}-{match.group(2)}"
    
    # Паттерн 3: Просто 4 цифры (1234) - добавляем префикс A-
    match = re.search(r"\b(\d{4})\b", text)
    if match:
        return f"A-{match.group(1)}"
    
    return None


def extract_phone(text: str) -> Optional[str]:
    match = re.search(r"\+?[78]?\s*\(?\d{3}\)?\s*\d{3}[-\s]?\d{2}[-\s]?\d{2}", text)
    if match:
        phone = re.sub(r"[^\d+]", "", match.group(0))
        # Приводим к формату +7-XXX-XXX-XX-XX
        if phone.startswith("8"):
            phone = "+7" + phone[1:]
        if not phone.startswith("+7"):
            phone = "+7" + phone
        digits = phone[2:]  # убираем +7
        return f"+7-{digits[:3]}-{digits[3:6]}-{digits[6:8]}-{digits[8:]}"
    return None
