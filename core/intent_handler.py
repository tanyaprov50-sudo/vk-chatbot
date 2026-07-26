"""Классификатор намерений пользователя."""
import re
from models import MessageIntent
from logger import logger


class IntentClassifier:
    """Классифицирует сообщения по намерениям."""

    PATTERNS = {
        MessageIntent.GREETING: [
            r'^привет', r'^здравствуй', r'^добрый', r'^хай', r'^hello',
            r'^hi', r'^доброе', r'^добрый', r'^здравствуйте', r'^ку',
        ],
        MessageIntent.ORDER_STATUS: [
            r'^статус', r'^проверить', r'^где заказ', r'^номер заказ',
            r'^статус заказ', r'^как заказ', r'^прогресс', r'^когда будет',
        ],
        MessageIntent.BUY: [
            r'^хочу заказ', r'^хочу купить', r'^заказать', r'^оформить',
            r'^купить', r'^хочу', r'^нужен', r'^нужна', r'^нужно',
            r'^бот', r'^решени', r'^продукт', r'^услуг', r'^автоматизац',
        ],
        MessageIntent.PRICING: [
            r'^цена', r'^стоимост', r'^сколько стоит', r'^тариф',
            r'^прайс', r'^бюджет', r'^оплат', r'^скидк',
        ],
        MessageIntent.FAQ_PRODUCTS: [
            r'^продукт', r'^услуг', r'^что предлагает', r'^ассортимент',
            r'^каталог', r'^сервис', r'^бот', r'^чат-бот',
        ],
        MessageIntent.DELIVERY: [
            r'^срок', r'^когда', r'^этап', r'^этапы', r'^доставк',
            r'^выполнен', r'^время', r'^длин', r'^как быстро',
            r'^сколько по времени', r'^как надолго', r'^на сколько',
            r'^в какие сроки', r'^когда будет готово',
        ],
        MessageIntent.SUPPORT: [
            r'^помощь', r'^проблем', r'^ошибка', r'^сбой', r'^не работ',
            r'^баг', r'^фикс', r'^почин', r'^поддержк',
            r'нужн\w*\s+поддержк', r'обрат\w*\s+в\s+поддержк',
            r'техническ\w*\s+поддержк', r'помог\w*\s+с\s+',
        ],
        MessageIntent.FEEDBACK: [
            r'^отзыв', r'^отметить', r'^оценить', r'^жалоб', r'^предлож',
            r'^предложение', r'^предлож', r'^благодар',
        ],
        MessageIntent.MANAGER_REQUEST: [
            r'^менеджер', r'^оператор', r'^человек', r'^специалист',
            r'^живой', r'^переведите', r'^связаться', r'^контакт',
        ],
    }

    # Фразы, указывающие на уточняющий вопрос
    FOLLOW_UP_PHRASES = [
        "подробнее", "расскажи ещё", "расскажи еще", "ещё", "еще",
        "дальше", "а что ещё", "расскажи подробнее", "хочу узнать подробнее",
    ]

    # Слова для возврата в главное меню
    BACK_WORDS = [
        "назад", "меню", "вернуться", "отмена", "в главное меню",
        "главное меню", "главная",
    ]

    def __init__(self):
        # Компилируем regex-паттерны
        self._compiled: dict[MessageIntent, list[re.Pattern]] = {}
        extra_patterns = {
            MessageIntent.ORDER_STATUS: [r'^где .*заказ', r'^отслед'],
            MessageIntent.DELIVERY: [r'^когда будет готов', r'^сколько времени'],
            MessageIntent.FEEDBACK: [r'^обратная связь'],
            MessageIntent.MANAGER_REQUEST: [r'человек', r'^консультант'],
        }
        for intent, patterns in self.PATTERNS.items():
            all_patterns = [*patterns, *extra_patterns.get(intent, [])]
            self._compiled[intent] = [
                re.compile(p, re.IGNORECASE | re.UNICODE)
                for p in all_patterns
            ]
        self._compiled_fallback = [
            re.compile(p, re.IGNORECASE | re.UNICODE)
            for p in self.FOLLOW_UP_PHRASES
        ]
        self._compiled_back = [
            re.compile(r'\b' + re.escape(w) + r'\b', re.IGNORECASE)
            for w in self.BACK_WORDS
        ]

    def classify(self, text: str) -> MessageIntent:
        """Определяет намерение по тексту сообщения."""
        text = text.strip()
        if not text:
            return MessageIntent.UNKNOWN

        # Проверяем слова возврата
        for pattern in self._compiled_back:
            if pattern.search(text):
                return MessageIntent.UNKNOWN  # обрабатывается отдельно в flow

        # Проверяем follow-up фразы
        for pattern in self._compiled_fallback:
            if pattern.search(text):
                return MessageIntent.FAQ  # обрабатывается как FAQ

        # Собираем совпадения с весами
        scores: dict[MessageIntent, int] = {}
        for intent, patterns in self._compiled.items():
            for pattern in patterns:
                match = pattern.search(text)
                if match:
                    scores[intent] = scores.get(intent, 0) + max(1, len(match.group(0)))

        if not scores:
            return MessageIntent.UNKNOWN

        # Возвращаем намерение с максимальным счётом
        tie_priority = {
            MessageIntent.MANAGER_REQUEST: 90,
            MessageIntent.ORDER_STATUS: 80,
            MessageIntent.PRICING: 70,
            MessageIntent.FAQ_PRODUCTS: 60,
            MessageIntent.DELIVERY: 50,
            MessageIntent.SUPPORT: 40,
            MessageIntent.FEEDBACK: 30,
            MessageIntent.BUY: 20,
            MessageIntent.GREETING: 10,
        }
        best_intent = max(
            scores,
            key=lambda intent: (scores[intent], tie_priority.get(intent, 0)),
        )
        logger.debug(f"Intent classified: {best_intent.value} (score: {scores[best_intent]})")
        return best_intent

    def is_back_command(self, text: str) -> bool:
        """Проверяет, является ли сообщение командой возврата."""
        for pattern in self._compiled_back:
            if pattern.search(text):
                return True
        return False

    def is_follow_up(self, text: str) -> bool:
        """Проверяет, является ли сообщение уточняющим вопросом."""
        for pattern in self._compiled_fallback:
            if pattern.search(text):
                return True
        return False
