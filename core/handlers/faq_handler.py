"""Обработчик FAQ — поиск и ответы."""
from __future__ import annotations

import asyncio

from config import AI_TIMEOUT_SECONDS, AI_CONFIDENCE_THRESHOLD
from core.handlers.base_handler import BaseHandler
from core.response_templates import ResponseTemplates as T
from models import Message, MessageIntent
from logger import logger
from utils.pii import mask_pii
from vk_bot.keyboards import get_main_keyboard, get_faq_keyboard


class FaqHandler(BaseHandler):
    """Обработка FAQ и неопознанных запросов."""

    FAQ_BUTTON_TEXTS = ["частые вопросы", "частые вопрос"]
    FOLLOW_UP_PHRASES = [
        "подробнее", "расскажи ещё", "расскажи еще", "ещё", "еще",
        "дальше", "а что ещё", "расскажи подробнее", "хочу узнать подробнее",
    ]

    async def handle(self, user_id: int, text: str, intent: MessageIntent = MessageIntent.FAQ) -> tuple[str, str]:
        # Валидация user_id
        self._validate_user_id(user_id, "FAQ handler")
        
        state = self.get_state(user_id)

        # Кнопка FAQ
        if any(btn in text.lower() for btn in self.FAQ_BUTTON_TEXTS):
            return T.FAQ_CHOICE, get_faq_keyboard()

        # Follow-up
        if self._is_follow_up(text):
            return await self._handle_followup(user_id)

        # Поиск в базе знаний
        faq_entry = self.parent.knowledge_base.search(text)
        if faq_entry:
            logger.info(f"FAQ match for: {mask_pii(text[:50])}")
            state.context["last_faq_id"] = faq_entry.id
            return T.FAQ_WITH_ANSWER.format(faq_entry.answer), get_main_keyboard()

        # AI-ответ
        return await self._handle_ai_response(user_id, text)

    def _is_follow_up(self, text: str) -> bool:
        return any(p in text.lower() for p in self.FOLLOW_UP_PHRASES)

    async def _handle_followup(self, user_id: int) -> tuple[str, str]:
        state = self.get_state(user_id)
        last_faq_id = state.context.get("last_faq_id")

        if last_faq_id:
            faq_entry = self.parent.knowledge_base.get_by_id(last_faq_id)
            if faq_entry:
                return T.FAQ_FOLLOWUP_WITH_ANSWER.format(faq_entry.answer), get_main_keyboard()

        return T.FAQ_FOLLOWUP_QUESTION, get_main_keyboard()

    async def _handle_ai_response(self, user_id: int, text: str) -> tuple[str, str]:
        """Получает ответ от AI и проверяет его безопасность."""
        from core.cache import ai_response_cache, ai_cache_stats
        import hashlib
        
        masked_text = mask_pii(text)
        logger.info(f"Calling AI for: {masked_text[:50]}")
        
        # Génерация уникального ключа для кэша на основе текста и контекста
        cache_key = hashlib.sha256(f"{user_id}:{text}".encode()).hexdigest()
        
        # Проверяем кэш
        from core.cache import ai_cache_stats
        cached_response = await ai_response_cache.get(cache_key, ai_cache_stats)
        if cached_response is not None:
            logger.debug(f"AI cache hit for: {masked_text[:30]}")
            ai_response = cached_response
        else:
            # Получаем контекст
            context = self.parent.knowledge_base.get_context_for_query(text)
            
            try:
                ai_response = await asyncio.wait_for(
                    self.parent.ai_client.generate_response(text, context),
                    timeout=AI_TIMEOUT_SECONDS,
                )
                
                # Кэшируем успешный ответ
                if ai_response and ai_response.strip():
                    await ai_response_cache.set(cache_key, ai_response)
                    
            except asyncio.TimeoutError:
                logger.warning(f"AI timeout for: {masked_text[:50]}")
                ai_response = None
            except Exception as e:
                logger.error(f"AI error for {masked_text[:50]}: {e}")
                ai_response = None

        if ai_response and ai_response.strip():
            if self.parent.fallback_rules.is_safe(ai_response):
                msg = Message(
                    message_id=0,
                    user_id=user_id,
                    text=text,
                    intent=MessageIntent.UNKNOWN,
                    response=ai_response,
                    confidence=AI_CONFIDENCE_THRESHOLD,
                )
                await self.parent.dialogue_storage.add_message(msg)
                return ai_response, get_main_keyboard()
            logger.warning(f"AI response blocked by fallback rules: {mask_pii(text[:30])}")

        # Auto handoff
        return await self.parent._auto_handoff(user_id, text, T.HANDOFF_TOPIC_NO_ANSWER)
