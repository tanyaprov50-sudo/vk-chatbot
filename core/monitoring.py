"""Мониторинг и метрики для Prometheus."""
from __future__ import annotations

import time
from typing import Any, Callable, Optional

try:
    from prometheus_client import (
        Counter,
        Gauge,
        Histogram,
        Summary,
        start_http_server,
        REGISTRY,
    )
    from prometheus_client.openmetrics.exposition import CONTENT_TYPE_OPENMETRICS
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False

from logger import logger
from models_dataclasses import CacheStats, SystemMetrics, HealthStatus


# Метрики для мониторинга
class Metrics:
    """Централизованное управление метриками Prometheus."""
    
    def __init__(self, enabled: bool = True, port: int = 9090):
        """
        Инициализация метрик.
        
        Args:
            enabled: Включить collection метрик
            port: Порт для Prometheus HTTP сервера
        """
        self.enabled = enabled and PROMETHEUS_AVAILABLE
        self.port = port
        self._server: Optional[Any] = None
        
        if not self.enabled:
            logger.warning("Prometheus metrics disabled (prometheus_client not installed or disabled)")
            return
        
        # === Message Metrics ===
        self.messages_total = Counter(
            "vk_chatbot_messages_total",
            "Общее количество обработанных сообщений",
            ["intent", "source"],  # source: longpoll, webhook, api
        )
        
        self.messages_errors_total = Counter(
            "vk_chatbot_messages_errors_total",
            "Количество ошибок при обработке сообщений",
            ["intent", "error_type"],
        )
        
        self.message_processing_time = Histogram(
            "vk_chatbot_message_processing_seconds",
            "Время обработки сообщения",
            ["intent", "source"],
            buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.0, 5.0, 10.0],
        )
        
        # === AI Metrics ===
        self.ai_calls_total = Counter(
            "vk_chatbot_ai_calls_total",
            "Количество обращений к AI",
            ["provider", "model", "status"],  # status: success, timeout, error
        )
        
        self.ai_response_time = Histogram(
            "vk_chatbot_ai_response_seconds",
            "Время ответа от AI",
            ["provider", "model"],
            buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 15.0, 30.0],
        )
        
        self.ai_tokens_used = Counter(
            "vk_chatbot_ai_tokens_total",
            "Количество токенов, использованных AI",
            ["provider", "direction"],  # direction: input, output
        )
        
        self.ai_cache_hits = Counter(
            "vk_chatbot_ai_cache_hits_total",
            "Количество кэш попаданий для AI ответов",
        )
        
        self.ai_cache_misses = Counter(
            "vk_chatbot_ai_cache_misses_total",
            "Количество кэш промахов для AI ответов",
        )
        
        # === VK API Metrics ===
        self.vk_api_calls_total = Counter(
            "vk_chatbot_vk_api_calls_total",
            "Количество вызовов VK API",
            ["method", "status"],  # status: success, error, rate_limited
        )
        
        self.vk_api_errors_total = Counter(
            "vk_chatbot_vk_api_errors_total",
            "Количество ошибок VK API",
            ["method", "error_code"],
        )
        
        # === Storage Metrics ===
        self.storage_reads_total = Counter(
            "vk_chatbot_storage_reads_total",
            "Количество операций чтения из хранилищ",
            ["storage_type"],  # dialogues, feedback, orders, faq
        )
        
        self.storage_writes_total = Counter(
            "vk_chatbot_storage_writes_total",
            "Количество операций записи в хранилища",
            ["storage_type"],
        )
        
        # === System Metrics ===
        self.active_connections = Gauge(
            "vk_chatbot_active_connections",
            "Количество активных соединений",
        )
        
        self.memory_usage_bytes = Gauge(
            "vk_chatbot_memory_usage_bytes",
            "Использование памяти в байтах",
        )
        
        # === Business Metrics ===
        self.handoffs_total = Counter(
            "vk_chatbot_handoffs_total",
            "Количество передач менеджерам",
            ["topic"],
        )
        
        self.user_feedback_total = Counter(
            "vk_chatbot_feedback_total",
            "Количество отзывов от пользователей",
            ["rating", "topic"],  # rating: positive, negative, neutral
        )
        
        # === Rate Limiting Metrics ===
        self.rate_limited_requests = Counter(
            "vk_chatbot_rate_limited_requests_total",
            "Количество запросов, отклоненных из-за rate limiting",
            ["user_id", "reason"],  # reason: cooldown, dedup
        )
        
        self.duplicated_messages = Counter(
            "vk_chatbot_duplicated_messages_total",
            "Количество дублирующихся сообщений",
        )
        
        logger.info(f"Prometheus metrics initialized on port {port}")
    
    def start_server(self) -> None:
        """Запускает HTTP сервер для Prometheus метрик."""
        if not self.enabled:
            return
        
        try:
            self._server = start_http_server(self.port)
            logger.info(f"Prometheus HTTP server started on port {self.port}")
        except Exception as e:
            logger.error(f"Failed to start Prometheus server: {e}")
    
    def stop_server(self) -> None:
        """Останавливает Prometheus HTTP сервер."""
        if self._server:
            try:
                self._server.shutdown()
                logger.info("Prometheus HTTP server stopped")
            except Exception as e:
                logger.error(f"Error stopping Prometheus server: {e}")
    
    # Методы для инкрементации метрик
    
    def increment_messages(self, intent: str, source: str = "unknown") -> None:
        """Инкрементирует счетчик сообщений."""
        if self.enabled:
            self.messages_total.labels(intent=intent, source=source).inc()
    
    def increment_message_error(self, intent: str, error_type: str = "unknown") -> None:
        """Инкрементирует счетчик ошибок сообщений."""
        if self.enabled:
            self.messages_errors_total.labels(intent=intent, error_type=error_type).inc()
    
    def record_message_time(self, intent: str, source: str, duration: float) -> None:
        """Записывает время обработки сообщения."""
        if self.enabled:
            self.message_processing_time.labels(intent=intent, source=source).observe(duration)
    
    def increment_ai_call(
        self, 
        provider: str, 
        model: str, 
        status: str = "success"
    ) -> None:
        """Инкрементирует счетчик вызовов AI."""
        if self.enabled:
            self.ai_calls_total.labels(provider=provider, model=model, status=status).inc()
    
    def record_ai_time(self, provider: str, model: str, duration: float) -> None:
        """Записывает время ответа от AI."""
        if self.enabled:
            self.ai_response_time.labels(provider=provider, model=model).observe(duration)
    
    def increment_ai_tokens(
        self, 
        provider: str, 
        direction: str, 
        count: int = 1
    ) -> None:
        """Инкрементирует счетчик токенов AI."""
        if self.enabled:
            self.ai_tokens_used.labels(provider=provider, direction=direction).inc(count)
    
    def increment_cache_hit(self) -> None:
        """Инкрементирует счетчик кэш попаданий."""
        if self.enabled:
            self.ai_cache_hits.inc()
    
    def increment_cache_miss(self) -> None:
        """Инкрементирует счетчик кэш промахов."""
        if self.enabled:
            self.ai_cache_misses.inc()
    
    def increment_vk_api_call(self, method: str, status: str = "success") -> None:
        """Инкрементирует счетчик вызовов VK API."""
        if self.enabled:
            self.vk_api_calls_total.labels(method=method, status=status).inc()
    
    def increment_vk_api_error(self, method: str, error_code: str = "unknown") -> None:
        """Инкрементирует счетчик ошибок VK API."""
        if self.enabled:
            self.vk_api_errors_total.labels(method=method, error_code=error_code).inc()
    
    def increment_storage_read(self, storage_type: str) -> None:
        """Инкрементирует счетчик чтений из хранилища."""
        if self.enabled:
            self.storage_reads_total.labels(storage_type=storage_type).inc()
    
    def increment_storage_write(self, storage_type: str) -> None:
        """Инкрементирует счетчик записей в хранилище."""
        if self.enabled:
            self.storage_writes_total.labels(storage_type=storage_type).inc()
    
    def increment_handoff(self, topic: str = "unknown") -> None:
        """Инкрементирует счетчик передач менеджерам."""
        if self.enabled:
            self.handoffs_total.labels(topic=topic).inc()
    
    def increment_feedback(self, rating: str = "neutral", topic: str = "unknown") -> None:
        """Инкрементирует счетчик отзывов."""
        if self.enabled:
            self.user_feedback_total.labels(rating=rating, topic=topic).inc()
    
    def increment_rate_limited(self, user_id: str, reason: str = "cooldown") -> None:
        """Инкрементирует счетчик rate limited запросов."""
        if self.enabled:
            self.rate_limited_requests.labels(user_id=str(user_id), reason=reason).inc()
    
    def increment_duplicated(self) -> None:
        """Инкрементирует счетчик дублирующихся сообщений."""
        if self.enabled:
            self.duplicated_messages.inc()
    
    def set_active_connections(self, count: int) -> None:
        """Устанавливает количество активных соединений."""
        if self.enabled:
            self.active_connections.set(count)
    
    def update_memory_usage(self) -> None:
        """Обновляет метрику использования памяти."""
        if self.enabled:
            try:
                import psutil
                process = psutil.Process()
                self.memory_usage_bytes.set(process.memory_info().rss)
            except ImportError:
                # Fallback: приблизительная оценка
                import sys
                total = sum(sys.getsizeof(obj) for obj in globals().values())
                self.memory_usage_bytes.set(total)
            except Exception:
                pass


# Глобальный экземпляр метрик
metrics = Metrics(enabled=PROMETHEUS_AVAILABLE)


# Декораторы для автоматического сбора метрик

def track_message_processing(intent: str, source: str = "unknown"):
    """Декоратор для отслеживания времени обработки сообщений."""
    def decorator(func: Callable) -> Callable:
        def wrapper(*args, **kwargs):
            if not metrics.enabled:
                return func(*args, **kwargs)
            
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                metrics.record_message_time(intent, source, duration)
                metrics.increment_messages(intent, source)
                return result
            except Exception as e:
                metrics.increment_message_error(intent, type(e).__name__)
                raise
        
        return wrapper
    return decorator


def track_ai_call(provider: str, model: str):
    """Декоратор для отслеживания вызовов AI."""
    def decorator(func: Callable) -> Callable:
        async def wrapper(*args, **kwargs):
            if not metrics.enabled:
                return await func(*args, **kwargs)
            
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                duration = time.time() - start_time
                metrics.record_ai_time(provider, model, duration)
                metrics.increment_ai_call(provider, model, "success")
                return result
            except asyncio.TimeoutError:
                metrics.increment_ai_call(provider, model, "timeout")
                raise
            except Exception as e:
                metrics.increment_ai_call(provider, model, "error")
                raise
        
        return wrapper
    return decorator


# Утилиты для Health Check
class HealthCheck:
    """Утилиты для health check endpoints."""
    
    @staticmethod
    def get_health_status() -> dict[str, Any]:
        """Возвращает текущий статус здоровья системы."""
        status = {
            "status": "healthy",
            "timestamp": time.time(),
            "components": {},
        }
        
        # Проверяем подключение к VK API
        try:
            from core.container import Container
            container = Container.get()
            vk_client = container.vk_client
            # Пробуем получить информацию о группе
            status["components"]["vk_api"] = {"status": "healthy"}
        except Exception as e:
            status["components"]["vk_api"] = {"status": "unhealthy", "error": str(e)}
            status["status"] = "degraded"
        
        # Проверяем AI клиент
        try:
            from core.container import Container
            container = Container.get()
            ai_client = container.ai_client
            status["components"]["ai_client"] = {"status": "healthy"}
        except Exception as e:
            status["components"]["ai_client"] = {"status": "unhealthy", "error": str(e)}
            status["status"] = "degraded"
        
        # Проверяем хранилища
        try:
            from core.container import Container
            container = Container.get()
            dialogue_storage = container.dialogue_storage
            status["components"]["dialogue_storage"] = {"status": "healthy"}
        except Exception as e:
            status["components"]["dialogue_storage"] = {"status": "unhealthy", "error": str(e)}
            status["status"] = "degraded"
        
        # Проверяем базу знаний
        try:
            from core.container import Container
            container = Container.get()
            knowledge_base = container.knowledge_base
            status["components"]["knowledge_base"] = {
                "status": "healthy",
                "entries_count": len(knowledge_base.entries),
            }
        except Exception as e:
            status["components"]["knowledge_base"] = {"status": "unhealthy", "error": str(e)}
            status["status"] = "degraded"
        
        # Добавляем метрики если Prometheus включен
        if metrics.enabled:
            status["metrics"] = {
                "messages_total": metrics.messages_total._value.get(),
                "ai_calls_total": metrics.ai_calls_total._value.get(),
                "storage_reads_total": metrics.storage_reads_total._value.get(),
            }
        
        return status
