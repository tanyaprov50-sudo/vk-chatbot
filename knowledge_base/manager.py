"""Менеджер базы знаний (FAQ) с кастомным поиском."""
import json
from pathlib import Path
from typing import Optional

from models import FAQEntry
from storage.base import JsonStorage
from logger import logger


class KnowledgeBase(JsonStorage[FAQEntry]):
    """База знаний на основе FAQ с кастомным scoring-поиском."""

    def __init__(self, faq_path: Path, meta_path: Optional[Path] = None):
        # Сохраняем путь до инициализации parent
        self.meta_path = meta_path
        super().__init__(faq_path, FAQEntry)
        self.meta: dict = self._load_meta()
        self.load()  # загружаем данные через JsonStorage

    def _load_meta(self) -> dict:
        """Загружаем метаданные синхронно (не критично для производительности)."""
        if self.meta_path and self.meta_path.exists():
            try:
                with open(self.meta_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Failed to load FAQ meta: {e}")
        return {"min_score": 2}

    # ==================== Search ====================

    def search(self, query: str) -> Optional[FAQEntry]:
        """Находит лучшее совпадение для запроса с кастомным scoring."""
        query_lower = query.lower()
        best_match: Optional[FAQEntry] = None
        best_score = 0

        for entry in self._data:
            score = self._calculate_score(entry, query_lower)
            if score > best_score:
                best_score = score
                best_match = entry

        min_score = self.meta.get("min_score", 2)
        if best_score >= min_score and best_match:
            logger.debug(f"FAQ match found: {best_match.id} (score: {best_score})")
            return best_match

        return None

    def _calculate_score(self, entry: FAQEntry, query_lower: str) -> int:
        """Рассчитывает релевантность записи запросу."""
        score = 0
        question_lower = entry.question.lower()
        query_words = set(query_lower.split())
        question_words = set(question_lower.split())
        tags = [t.lower() for t in entry.tags]

        # Совпадение тегов (+2 за каждый)
        for tag in tags:
            if tag in query_lower:
                score += 2

        # Полное вхождение вопроса (+3)
        if query_lower in question_lower:
            score += 3

        # Совпадение слов
        score += len(query_words & question_words)

        # Частичное совпадение для слов >= 3 символов
        for word in query_words:
            if len(word) >= 3:
                for tag in tags:
                    if word in tag or tag in word:
                        score += 1
                        break
                for q_word in question_words:
                    if len(q_word) >= 3 and (
                        word[:3] == q_word[:3]
                        or word.endswith(q_word[:3])
                        or q_word.endswith(word[:3])
                    ):
                        score += 1
                        break

        # Бонус за ключевые слова о сроках/скорости
        speed_keywords = ["быстро", "быстр", "скольк", "когда", "срок", "время"]
        if any(kw in query_lower for kw in speed_keywords):
            for tag in tags:
                if any(sk in tag for sk in speed_keywords):
                    score += 3

        return score

    def get_context_for_query(self, query: str, max_entries: int = 3) -> str:
        """Возвращает контекст из наиболее релевантных записей."""
        scored = self._score_entries(query)
        top_entries = sorted(scored, key=lambda x: x[0], reverse=True)[:max_entries]

        if not top_entries:
            return ""
        
        return "\n".join(f"Q: {e.question}\nA: {e.answer}" for _, e in top_entries)

    def _score_entries(self, query: str) -> list[tuple[int, FAQEntry]]:
        """Сортирует все записи и возвращает список (score, entry)."""
        query_lower = query.lower()
        scored: list[tuple[int, FAQEntry]] = []

        for entry in self._data:
            score = 0
            text_lower = entry.question.lower()

            # Совпадение тегов
            for tag in entry.tags:
                if tag.lower() in query_lower:
                    score += 2

            # Вхождение подстроки
            if query_lower in text_lower:
                score += 3

            # Совпадение слов
            for word in query_lower.split():
                if word in text_lower:
                    score += 2

            if score > 0:
                scored.append((score, entry))

        return scored
