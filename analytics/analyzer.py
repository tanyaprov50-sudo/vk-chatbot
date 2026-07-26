from collections import Counter
from datetime import datetime, timedelta
from models import Message, MessageIntent
from logger import logger


class AnalyticsAnalyzer:
    """Анализатор статистики бота."""
    
    def __init__(self) -> None:
        """Инициализация анализатора."""
        self.messages: list[Message] = []
        self.handoff_count: int = 0
        self.handoff_topics: Counter[str] = Counter()

    def load_messages(self, messages: list[Message]) -> None:
        """Загружает сообщения для анализа."""
        self.messages = messages

    def record_handoff(self, topic: str) -> None:
        """Регистрирует передачу менеджерам."""
        self.handoff_count += 1
        self.handoff_topics[topic] += 1

    def get_intent_distribution(self) -> dict[str, int]:
        intent_counter = Counter(msg.intent.value for msg in self.messages)
        return dict(intent_counter.most_common())

    def get_frequent_questions(self, top_n: int = 10) -> list[tuple[str, int]]:
        question_counter = Counter(msg.text.lower() for msg in self.messages)
        return question_counter.most_common(top_n)

    def get_hourly_distribution(self) -> dict[int, int]:
        hour_counter = Counter(msg.timestamp.hour for msg in self.messages)
        return dict(sorted(hour_counter.items()))

    def get_daily_stats(self, days: int = 7) -> dict[str, int]:
        now = datetime.now()
        daily_counter = Counter()

        for msg in self.messages:
            try:
                delta = now - msg.timestamp
                if delta.days <= days and delta.days >= 0:
                    day_key = msg.timestamp.strftime("%Y-%m-%d")
                    daily_counter[day_key] += 1
            except (TypeError, ValueError):
                continue

        return dict(daily_counter.most_common())

    def get_confidence_stats(self) -> dict[str, float]:
        if not self.messages:
            return {"average": 0, "min": 0, "max": 0}

        confidences = [msg.confidence for msg in self.messages if msg.confidence > 0]
        if not confidences:
            return {"average": 0, "min": 0, "max": 0}

        return {
            "average": sum(confidences) / len(confidences),
            "min": min(confidences),
            "max": max(confidences)
        }

    def get_handoff_stats(self) -> dict[str, int]:
        return {
            "total": self.handoff_count,
            "by_topic": dict(self.handoff_topics.most_common())
        }

    def generate_report(self) -> str:
        intent_dist = self.get_intent_distribution()
        confidence = self.get_confidence_stats()
        handoff_stats = self.get_handoff_stats()
        frequent_questions = self.get_frequent_questions(5)

        report_lines = [
            "📊 Аналитика за период",
            f"Всего сообщений: {len(self.messages)}",
            "",
            "Распределение по намерениям:"
        ]

        for intent, count in intent_dist.items():
            report_lines.append(f"  {intent}: {count}")

        report_lines.extend([
            "",
            "Частые вопросы:"
        ])

        for question, count in frequent_questions:
            report_lines.append(f"  {question}: {count}")

        report_lines.extend([
            "",
            f"Передано менеджеру: {handoff_stats['total']}"
        ])

        if handoff_stats['by_topic']:
            report_lines.append("По темам:")
            for topic, count in handoff_stats['by_topic'].items():
                report_lines.append(f"  {topic}: {count}")

        report_lines.extend([
            "",
            f"Средняя уверенность ответов: {confidence['average']:.2f}",
            f"Минимальная уверенность: {confidence['min']:.2f}",
            f"Максимальная уверенность: {confidence['max']:.2f}"
        ])

        return "\n".join(report_lines)
