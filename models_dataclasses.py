"""Датаклассы для DTO (Data Transfer Objects).

Используются для простых структур данных, где не требуется валидация Pydantic.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional


@dataclass
class CacheStats:
    """Статистика кэша."""
    hits: int = 0
    misses: int = 0
    size: int = 0
    max_size: int = 0
    
    @property
    def hit_rate(self) -> float:
        """Возвращает процент попаданий в кэш."""
        total = self.hits + self.misses
        return (self.hits / total * 100) if total > 0 else 0.0


@dataclass
class APIResponse:
    """Универсальный ответ от API."""
    success: bool = True
    data: Any = None
    error: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)
    
    @classmethod
    def success_response(cls, data: Any) -> "APIResponse":
        """Создает успешный ответ."""
        return cls(success=True, data=data)
    
    @classmethod
    def error_response(cls, error: str) -> "APIResponse":
        """Создает ответ с ошибкой."""
        return cls(success=False, error=error)


@dataclass
class RateLimitInfo:
    """Информация о rate limiting."""
    remaining: int = 0
    limit: int = 0
    reset_time: datetime = field(default_factory=datetime.now)
    retry_after: float = 0.0
    
    @property
    def is_limited(self) -> bool:
        """Проверяет, достигнуто ли ограничение."""
        return self.remaining <= 0


@dataclass
class ProcessingResult:
    """Результат обработки сообщения."""
    response_text: str
    keyboard: Optional[str] = None
    intent: str = "unknown"
    confidence: float = 0.0
    processing_time: float = 0.0
    cached: bool = False
    
    def to_dict(self) -> dict[str, Any]:
        """Преобразует в словарь."""
        return {
            "response_text": self.response_text,
            "keyboard": self.keyboard,
            "intent": self.intent,
            "confidence": self.confidence,
            "processing_time": self.processing_time,
            "cached": self.cached,
        }


@dataclass
class AIResponse:
    """Ответ от AI модели."""
    text: str
    provider: str = "unknown"
    model: str = "unknown"
    tokens_used: int = 0
    generation_time: float = 0.0
    confidence: Optional[float] = None
    finish_reason: Optional[str] = None
    
    @property
    def is_complete(self) -> bool:
        """Проверяет, что ответ полный."""
        return self.finish_reason in ("stop", "end", None)


@dataclass
class VKAPICall:
    """Информация о вызове VK API."""
    method: str
    parameters: dict[str, Any] = field(default_factory=dict)
    response: Optional[dict[str, Any]] = None
    error: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)
    duration: float = 0.0
    
    @property
    def is_success(self) -> bool:
        """Проверяет, что вызов удачный."""
        return self.error is None and self.response is not None


@dataclass
class StorageStats:
    """Статистика хранилища."""
    storage_type: str
    total_items: int = 0
    read_count: int = 0
    write_count: int = 0
    error_count: int = 0
    average_read_time: float = 0.0
    average_write_time: float = 0.0
    
    @property
    def success_rate(self) -> float:
        """Возвращает процент успешных операций."""
        total = self.read_count + self.write_count
        return ((total - self.error_count) / total * 100) if total > 0 else 100.0


@dataclass
class AnalyticsSnapshot:
    """Снимок аналитики за период."""
    period: str  # "hour", "day", "week", "month"
    start_time: datetime
    end_time: datetime
    total_messages: int = 0
    total_users: int = 0
    top_intents: dict[str, int] = field(default_factory=dict)
    average_response_time: float = 0.0
    handoff_count: int = 0
    error_count: int = 0
    
    @property
    def error_rate(self) -> float:
        """Возвращает процент ошибок."""
        return (self.error_count / self.total_messages * 100) if self.total_messages > 0 else 0.0


@dataclass
class HealthStatus:
    """Статус здоровья компонента."""
    component: str
    status: str = "healthy"  # "healthy", "degraded", "unhealthy"
    error: Optional[str] = None
    details: dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
    
    @property
    def is_healthy(self) -> bool:
        """Проверяет, что компонент здоров."""
        return self.status == "healthy"


@dataclass
class SystemMetrics:
    """Системные метрики."""
    timestamp: datetime = field(default_factory=datetime.now)
    memory_usage_bytes: int = 0
    cpu_usage_percent: float = 0.0
    disk_usage_percent: float = 0.0
    active_connections: int = 0
    uptime_seconds: float = 0.0
    
    @classmethod
    def from_psutil(cls) -> "SystemMetrics":
        """Создает SystemMetrics из psutil."""
        try:
            import psutil
            import time
            
            process = psutil.Process()
            memory = process.memory_info().rss
            cpu = process.cpu_percent(interval=0.1)
            disk = psutil.disk_usage('/').percent
            connections = len(process.connections())
            uptime = time.time() - process.create_time()
            
            return cls(
                memory_usage_bytes=memory,
                cpu_usage_percent=cpu,
                disk_usage_percent=disk,
                active_connections=connections,
                uptime_seconds=uptime,
            )
        except ImportError:
            return cls()


@dataclass
class WebhookEvent:
    """Событие webhook."""
    event_id: str
    event_type: str
    group_id: int
    timestamp: datetime = field(default_factory=datetime.now)
    raw_data: dict[str, Any] = field(default_factory=dict)
    processed: bool = False
    processing_time: float = 0.0
    
    @property
    def is_message_event(self) -> bool:
        """Проверяет, что это событие сообщения."""
        return self.event_type in ("message_new", "message_event")


@dataclass
class LongPollUpdate:
    """Обновление Long Poll."""
    code: int
    flags: int
    timestamp: int
    data: list[Any] = field(default_factory=list)
    processed: bool = False
    
    @property
    def is_message_new(self) -> bool:
        """Проверяет, что это новое сообщение."""
        return self.code == 4 and not (self.flags & 2)


@dataclass
class BotConfig:
    """Конфигурация бота для передачи между компонентами."""
    bot_name: str = "VK Chatbot"
    version: str = "1.0.0"
    environment: str = "development"  # "development", "staging", "production"
    debug: bool = False
    maintenance_mode: bool = False
    
    # Настройки AI
    ai_provider: str = "gigachat"
    ai_model: str = ""
    ai_timeout: float = 15.0
    ai_confidence_threshold: float = 0.6
    
    # Настройки rate limiting
    response_cooldown: float = 2.0
    dedup_window: float = 3.0
    
    # Настройки кэшей
    max_ai_cache_size: int = 1000
    ai_cache_ttl: int = 300
    
    def to_dict(self) -> dict[str, Any]:
        """Преобразует в словарь."""
        return {
            "bot_name": self.bot_name,
            "version": self.version,
            "environment": self.environment,
            "debug": self.debug,
            "maintenance_mode": self.maintenance_mode,
            "ai_provider": self.ai_provider,
            "ai_model": self.ai_model,
            "ai_timeout": self.ai_timeout,
            "ai_confidence_threshold": self.ai_confidence_threshold,
            "response_cooldown": self.response_cooldown,
            "dedup_window": self.dedup_window,
            "max_ai_cache_size": self.max_ai_cache_size,
            "ai_cache_ttl": self.ai_cache_ttl,
        }