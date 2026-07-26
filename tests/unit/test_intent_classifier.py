"""Unit tests для классификатора намерений."""
import pytest
from models import MessageIntent
from core.intent_handler import IntentClassifier


@pytest.fixture
def classifier():
    """Создает экземпляр IntentClassifier."""
    return IntentClassifier()


class TestIntentClassifierGreets:
    """Тесты классификации приветствий."""

    def test_greeting_ru_hello(self, classifier):
        """Тест: классификация 'привет'."""
        result = classifier.classify("привет")
        assert result == MessageIntent.GREETING

    def test_greeting_ru_hello_formal(self, classifier):
        """Тест: классификация 'здравствуйте'."""
        result = classifier.classify("здравствуйте")
        assert result == MessageIntent.GREETING

    def test_greeting_ru_good_day(self, classifier):
        """Тест: классификация 'добрый день'."""
        result = classifier.classify("добрый день")
        assert result == MessageIntent.GREETING

    def test_greeting_ru_good_morning(self, classifier):
        """Тест: классификация 'доброе утро'."""
        result = classifier.classify("доброе утро")
        assert result == MessageIntent.GREETING

    def test_greeting_en_hello(self, classifier):
        """Тест: классификация 'hello'."""
        result = classifier.classify("hello")
        assert result == MessageIntent.GREETING

    def test_greeting_en_hi(self, classifier):
        """Тест: классификация 'hi'."""
        result = classifier.classify("hi")
        assert result == MessageIntent.GREETING


class TestIntentClassifierOrderStatus:
    """Тесты классификации запросов о статусе заказа."""

    def test_order_status_status(self, classifier):
        """Тест: классификация 'статус заказа'."""
        result = classifier.classify("статус заказа")
        assert result == MessageIntent.ORDER_STATUS

    def test_order_status_check(self, classifier):
        """Тест: классификация 'проверить заказ'."""
        result = classifier.classify("проверить заказ")
        assert result == MessageIntent.ORDER_STATUS

    def test_order_status_where(self, classifier):
        """Тест: классификация 'где заказ'."""
        result = classifier.classify("где мой заказ")
        assert result == MessageIntent.ORDER_STATUS

    def test_order_status_track(self, classifier):
        """Тест: классификация 'отследить заказ'."""
        result = classifier.classify("отследить заказ")
        assert result == MessageIntent.ORDER_STATUS

    def test_order_status_number(self, classifier):
        """Тест: классификация 'номер заказа'."""
        result = classifier.classify("номер заказа")
        assert result == MessageIntent.ORDER_STATUS


class TestIntentClassifierBuy:
    """Тесты классификации запросов на покупку."""

    def test_buy_order(self, classifier):
        """Тест: классификация 'заказать'."""
        result = classifier.classify("заказать")
        assert result == MessageIntent.BUY

    def test_buy_buy(self, classifier):
        """Тест: классификация 'купить'."""
        result = classifier.classify("купить")
        assert result == MessageIntent.BUY

    def test_buy_want_order(self, classifier):
        """Тест: классификация 'хочу заказать'."""
        result = classifier.classify("хочу заказать")
        assert result == MessageIntent.BUY

    def test_buy_want_buy(self, classifier):
        """Тест: классификация 'хочу купить'."""
        result = classifier.classify("хочу купить")
        assert result == MessageIntent.BUY

    def test_buy_product(self, classifier):
        """Тест: классификация 'хочу бот'."""
        result = classifier.classify("хочу бот")
        assert result == MessageIntent.BUY

    def test_buy_solution(self, classifier):
        """Тест: классификация 'нужен продукт'."""
        result = classifier.classify("нужен продукт")
        assert result == MessageIntent.BUY


class TestIntentClassifierPricing:
    """Тесты классификации запросов о ценах."""

    def test_pricing_price(self, classifier):
        """Тест: классификация 'цена'."""
        result = classifier.classify("цена")
        assert result == MessageIntent.PRICING

    def test_pricing_cost(self, classifier):
        """Тест: классификация 'стоимость'."""
        result = classifier.classify("стоимость")
        assert result == MessageIntent.PRICING

    def test_pricing_how_much(self, classifier):
        """Тест: классификация 'сколько стоит'."""
        result = classifier.classify("сколько стоит")
        assert result == MessageIntent.PRICING

    def test_pricing_tariff(self, classifier):
        """Тест: классификация 'тариф'."""
        result = classifier.classify("тариф")
        assert result == MessageIntent.PRICING

    def test_pricing_price_list(self, classifier):
        """Тест: классификация 'прайс'."""
        result = classifier.classify("прайс")
        assert result == MessageIntent.PRICING


class TestIntentClassifierDelivery:
    """Тесты классификации запросов о сроках."""

    def test_delivery_deadline(self, classifier):
        """Тест: классификация 'срок'."""
        result = classifier.classify("срок")
        assert result == MessageIntent.DELIVERY

    def test_delivery_when_ready(self, classifier):
        """Тест: классификация 'когда будет готов'."""
        result = classifier.classify("когда будет готов")
        assert result == MessageIntent.DELIVERY

    def test_delivery_how_long(self, classifier):
        """Тест: классификация 'сколько времени'."""
        result = classifier.classify("сколько времени")
        assert result == MessageIntent.DELIVERY

    def test_delivery_eta(self, classifier):
        """Тест: классификация 'когда'."""
        result = classifier.classify("когда")
        assert result == MessageIntent.DELIVERY


class TestIntentClassifierSupport:
    """Тесты классификации запросов поддержки."""

    def test_support_help(self, classifier):
        """Тест: классификация 'помощь'."""
        result = classifier.classify("помощь")
        assert result == MessageIntent.SUPPORT

    def test_support_problem(self, classifier):
        """Тест: классификация 'проблема'."""
        result = classifier.classify("проблема")
        assert result == MessageIntent.SUPPORT

    def test_support_error(self, classifier):
        """Тест: классификация 'ошибка'."""
        result = classifier.classify("ошибка")
        assert result == MessageIntent.SUPPORT

    def test_support_not_working(self, classifier):
        """Тест: классификация 'не работает'."""
        result = classifier.classify("не работает")
        assert result == MessageIntent.SUPPORT

    def test_support_bug(self, classifier):
        """Тест: классификация 'баг'."""
        result = classifier.classify("баг")
        assert result == MessageIntent.SUPPORT


class TestIntentClassifierFeedback:
    """Тесты классификации запросов обратной связи."""

    def test_feedback_review(self, classifier):
        """Тест: классификация 'отзыв'."""
        result = classifier.classify("отзыв")
        assert result == MessageIntent.FEEDBACK

    def test_feedback_feedback(self, classifier):
        """Тест: классификация 'обратная связь'."""
        result = classifier.classify("обратная связь")
        assert result == MessageIntent.FEEDBACK

    def test_feedback_complaint(self, classifier):
        """Тест: классификация 'жалоба'."""
        result = classifier.classify("жалоба")
        assert result == MessageIntent.FEEDBACK

    def test_feedback_suggestion(self, classifier):
        """Тест: классификация 'предложение'."""
        result = classifier.classify("предложение")
        assert result == MessageIntent.FEEDBACK


class TestIntentClassifierManager:
    """Тесты классификации запросов к менеджеру."""

    def test_manager_manager(self, classifier):
        """Тест: классификация 'менеджер'."""
        result = classifier.classify("менеджер")
        assert result == MessageIntent.MANAGER_REQUEST

    def test_manager_contact(self, classifier):
        """Тест: классификация 'связаться'."""
        result = classifier.classify("связаться")
        assert result == MessageIntent.MANAGER_REQUEST

    def test_manager_person(self, classifier):
        """Тест: классификация 'человек'."""
        result = classifier.classify("нужен человек")
        assert result == MessageIntent.MANAGER_REQUEST

    def test_manager_consultant(self, classifier):
        """Тест: классификация 'консультант'."""
        result = classifier.classify("консультант")
        assert result == MessageIntent.MANAGER_REQUEST


class TestIntentClassifierProducts:
    """Тесты классификации запросов о продуктах."""

    def test_products_product(self, classifier):
        """Тест: классификация 'продукт'."""
        result = classifier.classify("продукт")
        assert result == MessageIntent.FAQ_PRODUCTS

    def test_products_service(self, classifier):
        """Тест: классификация 'услуга'."""
        result = classifier.classify("услуга")
        assert result == MessageIntent.FAQ_PRODUCTS

    def test_products_what_offer(self, classifier):
        """Тест: классификация 'что предлагаете'."""
        result = classifier.classify("что предлагаете")
        assert result == MessageIntent.FAQ_PRODUCTS

    def test_products_catalog(self, classifier):
        """Тест: классификация 'каталог'."""
        result = classifier.classify("каталог")
        assert result == MessageIntent.FAQ_PRODUCTS


class TestIntentClassifierEdgeCases:
    """Тесты边овых случаев классификации."""

    def test_empty_string(self, classifier):
        """Тест: классификация пустой строки."""
        result = classifier.classify("")
        assert result == MessageIntent.UNKNOWN

    def test_whitespace_only(self, classifier):
        """Тест: классификация строки с пробелами."""
        result = classifier.classify("   ")
        assert result == MessageIntent.UNKNOWN

    def test_unknown_text(self, classifier):
        """Тест: классификация неизвестного текста."""
        result = classifier.classify("asdfghjkl")
        assert result == MessageIntent.UNKNOWN

    def test_mixed_intent(self, classifier):
        """Тест: классификация текста с несколькими намерениями."""
        # Должно выбрать самое релевантное
        result = classifier.classify("хочу купить бот, сколько стоит")
        # Проверяем, что это одно из ожидаемых намерений
        assert result in [MessageIntent.BUY, MessageIntent.PRICING, MessageIntent.FAQ_PRODUCTS]

    def test_case_insensitive(self, classifier):
        """Тест: классификация не зависит от регистра."""
        result_lower = classifier.classify("привет")
        result_upper = classifier.classify("ПРИВЕТ")
        result_mixed = classifier.classify("ПрИвЕт")
        assert result_lower == result_upper == result_mixed == MessageIntent.GREETING


class TestBackCommand:
    """Тесты проверки команды возврата."""

    def test_back_command_ru(self, classifier):
        """Тест: проверка команды возврата 'назад'."""
        assert classifier.is_back_command("назад") is True
        assert classifier.is_back_command("Назад") is True
        assert classifier.is_back_command("НАЗАД") is True

    def test_back_command_menu(self, classifier):
        """Тест: проверка команды возврата 'меню'."""
        assert classifier.is_back_command("меню") is True
        assert classifier.is_back_command("в меню") is True
        assert classifier.is_back_command("вернуться") is True

    def test_back_command_cancel(self, classifier):
        """Тест: проверка команды возврата 'отмена'."""
        assert classifier.is_back_command("отмена") is True

    def test_back_command_main_menu(self, classifier):
        """Тест: проверка команды возврата 'главное меню'."""
        assert classifier.is_back_command("главное меню") is True

    def test_back_command_not(self, classifier):
        """Тест: текст не является командой возврата."""
        assert classifier.is_back_command("привет") is False
        assert classifier.is_back_command("помощь") is False


class TestFollowUp:
    """Тесты проверки follow-up вопросов."""

    def test_follow_up_questions(self, classifier):
        """Тест: проверка follow-up вопросов."""
        assert classifier.is_follow_up("подробнее") is True
        assert classifier.is_follow_up("расскажи ещё") is True
        assert classifier.is_follow_up("ещё") is True
        assert classifier.is_follow_up("дальше") is True

    def test_follow_up_not(self, classifier):
        """Тест: текст не является follow-up вопросом."""
        assert classifier.is_follow_up("привет") is False
        assert classifier.is_follow_up("пока") is False
