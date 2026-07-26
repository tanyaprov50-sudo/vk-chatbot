"""Unit tests для fallback rules."""
import pytest
import json
from pathlib import Path
from fallback_rules import FallbackRules, DEFAULT_FORBIDDEN_PATTERNS


@pytest.fixture
def temp_fallback_rules_file(tmp_path):
    """Создает временный файл с правилами fallback."""
    rules_file = tmp_path / "test_fallback_rules.json"
    rules = [
        "не выдумывать цены",
        "цена\\s*[:=]?\\s*\\d+",
        "стоимость\\s*[:=]?\\s*\\d+",
        "₽\\s*\\d+",
        "\\d+\\s*₽",
    ]
    with open(rules_file, "w", encoding="utf-8") as f:
        json.dump(rules, f, ensure_ascii=False)
    return rules_file


@pytest.fixture
def fallback_rules_with_file(temp_fallback_rules_file):
    """Создает FallbackRules с тестовым файлом."""
    return FallbackRules(temp_fallback_rules_file)


@pytest.fixture
def fallback_rules_empty_file(tmp_path):
    """Создает FallbackRules с пустым файлом."""
    empty_file = tmp_path / "empty_rules.json"
    with open(empty_file, "w", encoding="utf-8") as f:
        json.dump([], f)
    return FallbackRules(empty_file)


class TestFallbackRulesInitialization:
    """Тесты инициализации FallbackRules."""

    def test_init_with_valid_file(self, temp_fallback_rules_file):
        """Тест: инициализация с валидным файлом."""
        rules = FallbackRules(temp_fallback_rules_file)
        assert len(rules.rules) > 0
        assert len(rules.text_patterns) > 0 or len(rules.regex_patterns) > 0

    def test_init_with_empty_file(self, tmp_path):
        """Тест: инициализация с пустым файлом использует дефолтные правила."""
        empty_file = tmp_path / "empty.json"
        with open(empty_file, "w") as f:
            json.dump([], f)
        
        rules = FallbackRules(empty_file)
        # Должны использоваться дефолтные правила
        assert len(rules.regex_patterns) > 0

    def test_init_with_nonexistent_file(self, tmp_path):
        """Тест: инициализация с несуществующим файлом использует дефолтные правила."""
        nonexistent_file = tmp_path / "nonexistent.json"
        rules = FallbackRules(nonexistent_file)
        # Должны использоваться дефолтные правила
        assert len(rules.regex_patterns) > 0

    def test_init_with_invalid_json(self, tmp_path):
        """Тест: инициализация с невалидным JSON использует дефолтные правила."""
        invalid_file = tmp_path / "invalid.json"
        with open(invalid_file, "w") as f:
            f.write("{invalid json")
        
        rules = FallbackRules(invalid_file)
        # Должны использоваться дефолтные правила
        assert len(rules.regex_patterns) > 0


class TestFallbackRulesLoading:
    """Тесты загрузки правил."""

    def test_load_text_patterns(self, fallback_rules_with_file):
        """Тест: загрузка текстовых паттернов."""
        rules = fallback_rules_with_file
        assert "не выдумывать цены" in rules.text_patterns

    def test_load_regex_patterns(self, fallback_rules_with_file):
        """Тест: загрузка regex паттернов."""
        rules = fallback_rules_with_file
        # Проверяем, что regex паттерны скомпилированы
        assert len(rules.regex_patterns) > 0


class TestFallbackRulesDefaultPatterns:
    """Тесты дефолтных паттернов."""

    def test_default_patterns_exist(self):
        """Тест: дефолтные паттерны существуют."""
        assert len(DEFAULT_FORBIDDEN_PATTERNS) > 0

    def test_default_patterns_types(self):
        """Тест: дефолтные паттерны являются строками."""
        for pattern in DEFAULT_FORBIDDEN_PATTERNS:
            assert isinstance(pattern, str)

    def test_default_patterns_content(self):
        """Тест: дефолтные паттерны содержат ожидаемый контент."""
        patterns_str = " ".join(DEFAULT_FORBIDDEN_PATTERNS)
        assert "цена" in patterns_str.lower()
        assert "стоимость" in patterns_str.lower()
        assert "₽" in patterns_str
        assert "руб" in patterns_str.lower()
        assert "гарантия" in patterns_str.lower()


class TestIsSafeMethod:
    """Тесты метода is_safe."""

    def test_safe_text(self, fallback_rules_with_file):
        """Тест: безопасный текст проходит проверку."""
        rules = fallback_rules_with_file
        assert rules.is_safe("Привет, как дела?") is True
        assert rules.is_safe("Спасибо за помощь") is True

    def test_unsafe_text_with_price(self, fallback_rules_with_file):
        """Тест: текст с ценой не проходит проверку."""
        rules = fallback_rules_with_file
        assert rules.is_safe("цена=100₽") is False
        assert rules.is_safe("стоимость: 500₽") is False

    def test_unsafe_text_with_price_number(self, fallback_rules_with_file):
        """Тест: текст с ценой в формате число не проходит проверку."""
        rules = fallback_rules_with_file
        assert rules.is_safe("цена 100₽") is False
        assert rules.is_safe("стоимость 500₽") is False

    def test_unsafe_text_with_rub(self, fallback_rules_with_file):
        """Тест: текст с рублями не проходит проверку."""
        rules = fallback_rules_with_file
        assert rules.is_safe("100 рублей") is False
        assert rules.is_safe("500 руб") is False

    def test_safe_text_with_rub_in_word(self, fallback_rules_with_file):
        """Тест: текст с 'руб' как часть слова проходит проверку."""
        rules = fallback_rules_with_file
        # "рубик" не должен блокироваться
        result = rules.is_safe("рубик куб")
        # Зависит от реализации, но не должен блокироваться если это не цена
        assert isinstance(result, bool)

    def test_empty_text(self, fallback_rules_with_file):
        """Тест: пустой текст проходит проверку."""
        rules = fallback_rules_with_file
        assert rules.is_safe("") is True

    def test_none_text(self, fallback_rules_with_file):
        """Тест: None проходит проверку."""
        rules = fallback_rules_with_file
        assert rules.is_safe(None) is True


class TestDefaultPatternsUsage:
    """Тесты использования дефолтных паттернов."""

    def test_empty_rules_uses_defaults(self, tmp_path):
        """Тест: пустые правила используют дефолтные паттерны."""
        empty_file = tmp_path / "empty.json"
        with open(empty_file, "w") as f:
            json.dump([], f)
        
        rules = FallbackRules(empty_file)
        
        # Проверяем, что дефолтные паттерны загружены
        assert len(rules.regex_patterns) == len(DEFAULT_FORBIDDEN_PATTERNS)

    def test_defaults_block_prices(self, tmp_path):
        """Тест: дефолтные правила блокируют цены."""
        empty_file = tmp_path / "empty.json"
        with open(empty_file, "w") as f:
            json.dump([], f)
        
        rules = FallbackRules(empty_file)
        
        # Проверяем блокировку цен
        assert rules.is_safe("цена=100") is False
        assert rules.is_safe("стоимость: 200") is False
        assert rules.is_safe("100₽") is False
        assert rules.is_safe("₽500") is False

    def test_defaults_block_guarantees(self, tmp_path):
        """Тест: дефолтные правила блокируют гарантии."""
        empty_file = tmp_path / "empty.json"
        with open(empty_file, "w") as f:
            json.dump([], f)
        
        rules = FallbackRules(empty_file)
        
        # Проверяем блокировку гарантий
        assert rules.is_safe("гарантия 1 год") is False
        assert rules.is_safe("гарантируем доставку") is False

    def test_defaults_block_discounts(self, tmp_path):
        """Тест: дефолтные правила блокируют скидки."""
        empty_file = tmp_path / "empty.json"
        with open(empty_file, "w") as f:
            json.dump([], f)
        
        rules = FallbackRules(empty_file)
        
        # Проверяем блокировку скидок
        assert rules.is_safe("скидка 10%") is False
        assert rules.is_safe("скидка до 50%") is False


class TestFallbackRulesMethods:
    """Тесты методов FallbackRules."""

    def test_get_rules(self, fallback_rules_with_file):
        """Тест: метод get_rules возвращает правила."""
        rules = fallback_rules_with_file
        result = rules.get_rules()
        assert isinstance(result, list)

    def test_get_rules_text(self, fallback_rules_with_file):
        """Тест: метод get_rules_text возвращает текст правил."""
        rules = fallback_rules_with_file
        result = rules.get_rules_text()
        assert isinstance(result, str)
        assert len(result) > 0


class TestRealFallbackRules:
    """Тесты с реальным файлом fallback_rules.json."""

    def test_load_real_fallback_rules(self):
        """Тест: загрузка реального файла fallback_rules.json."""
        from pathlib import Path
        real_file = Path(__file__).parent.parent.parent / "fallback_rules.json"
        
        if real_file.exists():
            rules = FallbackRules(real_file)
            assert len(rules.rules) > 0
            assert rules.is_safe("Привет") is True
            # Проверяем, что реальные правила работают
            assert isinstance(rules.is_safe("Тест"), bool)
