import json
import re
from pathlib import Path
from typing import Any
from logger import logger


# Дефолтные regex-паттерны безопасности (цены, сроки, гарантии)
DEFAULT_FORBIDDEN_PATTERNS = [
    # Цены с числами
    r"цена\s*[:=]?\s*\d+",
    r"стоимость\s*[:=]?\s*\d+",
    r"₽\s*\d+",
    r"\d+\s*₽",
    r"рублей?\s*[:=]?\s*\d+",
    r"\d+\s*рублей?",
    # Гарантии
    r"гарантия\s*\d+\s*(месяц|год|дн|лет)",
    r"гарантируем\s+доставк",
    r"гарантированн.*доставк",
    # Скидки
    r"скидк[аи]?\s*\d+\s*%",
    r"скидк[аи]?\s*до\s*\d+",
    r"\d+\s*%\s*скидк",
]


class FallbackRules:
    """Класс для проверки безопасности ответов AI через fallback rules."""
    
    def __init__(self, rules_path: Path) -> None:
        """Инициализация с путем к файлу правил."""
        self.rules_path = rules_path
        self.rules: list[dict[str, Any]] = []
        self.text_patterns: list[str] = []  # Текстовые правила (подстроки)
        self.regex_patterns: list[re.Pattern[str]] = []  # Скомпилированные regex
        self.load()

    def load(self) -> None:
        """Загружает правила из файла или использует дефолтные."""
        try:
            if self.rules_path.exists():
                with open(self.rules_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        self.rules = [{"pattern": r, "action": "block"} for r in data]
                    else:
                        self.rules = data
                logger.info(f"Loaded {len(self.rules)} fallback rules")
            self._compile_patterns()
        except Exception as e:
            logger.error(f"Error loading fallback rules: {e}")
            self._use_defaults()

    def _compile_patterns(self) -> None:
        """Компилирует regex-паттерны из правил и собирает текстовые паттерны."""
        self.regex_patterns = []
        self.text_patterns = []
        
        for rule in self.rules:
            pattern = rule.get("pattern", "") if isinstance(rule, dict) else str(rule)
            if not pattern:
                continue
            
            # Если паттерн выглядит как regex, компилируем
            if any(c in pattern for c in r'\[](){}*+?|^$.'):
                try:
                    self.regex_patterns.append(re.compile(pattern, re.IGNORECASE | re.UNICODE))
                except re.error as e:
                    logger.warning(f"Invalid regex pattern '{pattern}': {e}")
                    # Fallback на текстовый паттерн
                    self.text_patterns.append(pattern.lower())
            else:
                # Текстовый паттерн — ищем как подстроку
                self.text_patterns.append(pattern.lower())
        
        # Если правил нет, используем дефолтные
        if not self.regex_patterns and not self.text_patterns:
            self._use_defaults()

    def _use_defaults(self) -> None:
        """Использует дефолтные regex-паттерны безопасности."""
        self.regex_patterns = [re.compile(p, re.IGNORECASE | re.UNICODE) for p in DEFAULT_FORBIDDEN_PATTERNS]
        logger.info(f"Using {len(self.regex_patterns)} default security patterns")

    def is_safe(self, text: str) -> bool:
        """Проверяет, что ответ не содержит запрещённых тем (цены, сроки, гарантии).
        
        Использует:
        1. Загруженные из конфига правила (regex + текстовые подстроки)
        2. Дефолтные regex-паттерны если правила пустые
        """
        if not text:
            return True
            
        text_lower = text.lower()
        
        # Проверяем текстовые паттерны (подстроки)
        for pattern in self.text_patterns:
            if pattern in text_lower:
                logger.warning(f"Blocked AI response containing forbidden text pattern: {pattern}")
                return False
        
        # Проверяем regex-паттерны
        for pattern in self.regex_patterns:
            if pattern.search(text_lower):
                logger.warning(f"Blocked AI response containing forbidden pattern: {pattern.pattern}")
                return False
        
        return True

    def get_rules(self) -> list[dict[str, Any]]:
        """Возвращает список правил."""
        return self.rules

    def get_rules_text(self) -> str:
        """Возвращает текстовое представление всех правил."""
        return "\n".join([f"• {rule.get('pattern', rule) if isinstance(rule, dict) else rule}" for rule in self.rules])

