"""Кэш для AI ответов и других данных."""
from __future__ import annotations

import asyncio
import hashlib
from collections import OrderedDict
from config import AI_CACHE_TTL, MAX_AI_CACHE_SIZE
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from logger import logger
from typing import Any, Callable, Coroutine, Optional, TypeVar

T = TypeVar('T')


@dataclass
class CacheEntry:
    """Запись в кэше с TTL."""
    value: Any
    expires_at: datetime = field(default_factory=lambda: datetime.now() + timedelta(seconds=AI_CACHE_TTL))
    
    def is_expired(self) -> bool:
        """Проверяет, истек ли срок жизни записи."""
        return datetime.now() > self.expires_at


class TTLCache:
    """Потокобезопасный кэш с TTL и ограничением размера."""
    
    def __init__(self, max_size: int = MAX_AI_CACHE_SIZE, ttl_seconds: int = AI_CACHE_TTL):
        """
        Инициализация кэша.
        
        Args:
            max_size: Максимальное количество записей в кэше
            ttl_seconds: Время жизни записей в секундах
        """
        self._cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self._max_size = max_size
        self._ttl_seconds = ttl_seconds
        self._lock = asyncio.Lock()
        
    def _generate_key(self, *args: Any, **kwargs: Any) -> str:
        """Генерирует уникальный ключ на основе аргументов."""
        # Создаем стабильный хэш от аргументов
        key_str = f"{args}{frozenset(kwargs.items())}"
        return hashlib.sha256(key_str.encode()).hexdigest()
    
    async def get(self, key: str, stats: Optional[CacheStats] = None) -> Optional[Any]:
        """Получает значение из кэша."""
        async with self._lock:
            if key not in self._cache:
                if stats:
                    stats.record_miss()
                return None
            
            entry = self._cache[key]
            if entry.is_expired():
                # Удаляем истекшую запись
                del self._cache[key]
                if stats:
                    stats.record_miss()
                return None
            
            # Перемещаем в конец (последний использованный)
            self._cache.move_to_end(key)
            if stats:
                stats.record_hit()
            return entry.value
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Устанавливает значение в кэш."""
        async with self._lock:
            # Удаляем старую запись если есть
            if key in self._cache:
                del self._cache[key]
            
            # Добавляем новую запись
            expires_at = datetime.now() + timedelta(seconds=ttl or self._ttl_seconds)
            self._cache[key] = CacheEntry(value=value, expires_at=expires_at)
            
            # Очищаем кэш если превышен размер
            while len(self._cache) > self._max_size:
                # Удаляем самую старую запись
                self._cache.popitem(last=False)
            
            logger.debug(f"AI cache: set key {key[:16]}... (size: {len(self._cache)}/{self._max_size})")
    
    async def get_or_set(self, key: str, value_func: Callable[[], Any], ttl: Optional[int] = None) -> Any:
        """Получает значение из кэша или устанавливает его через функцию."""
        cached_value = await self.get(key)
        if cached_value is not None:
            return cached_value
        
        # Вызываем функцию для получения значения
        if asyncio.iscoroutinefunction(value_func):
            value = await value_func()  # type: ignore
        else:
            value = value_func()
        
        await self.set(key, value, ttl)
        return value
    
    async def delete(self, key: str) -> bool:
        """Удаляет запись из кэша."""
        async with self._lock:
            if key in self._cache:
                del self._cache[key]
                return True
            return False
    
    async def clear(self) -> None:
        """Очищает весь кэш."""
        async with self._lock:
            self._cache.clear()
    
    async def cleanup_expired(self) -> int:
        """Удаляет истекшие записи из кэша. Возвращает количество удаленных."""
        async with self._lock:
            expired_keys = [
                key for key, entry in self._cache.items() 
                if entry.is_expired()
            ]
            for key in expired_keys:
                del self._cache[key]
            return len(expired_keys)
    
    def __len__(self) -> int:
        return len(self._cache)
    
    def __contains__(self, key: str) -> bool:
        return key in self._cache


# Глобальный экземпляр кэша для AI ответов
ai_response_cache: TTLCache = TTLCache(max_size=MAX_AI_CACHE_SIZE, ttl_seconds=AI_CACHE_TTL)

# Статистика кэша
ai_cache_stats = CacheStats(ai_response_cache)


class CacheStats:
    """Статистика кэша для мониторинга."""
    
    def __init__(self, cache: "TTLCache"):
        self.cache = cache
        self.hits = 0
        self.misses = 0
    
    def record_hit(self) -> None:
        self.hits += 1
    
    def record_miss(self) -> None:
        self.misses += 1
    
    @property
    def hit_rate(self) -> float:
        total = self.hits + self.misses
        return (self.hits / total * 100) if total > 0 else 0.0
    
    def to_dict(self) -> dict:
        return {
            "hits": self.hits,
            "misses": self.misses,
            "size": len(self.cache),
            "max_size": self.cache._max_size,
            "hit_rate_percent": self.hit_rate,
        }


class AsyncFileCache:
    """Кэш для файлов с async загрузкой."""
    
    def __init__(self, max_size: int = 100, ttl_seconds: int = 300):
        """
        Инициализация кэша файлов.
        
        Args:
            max_size: Максимальное количество файлов в кэше
            ttl_seconds: Время жизни кэша файлов
        """
        self._cache: dict[str, CacheEntry] = {}
        self._max_size = max_size
        self._ttl_seconds = ttl_seconds
        self._lock = asyncio.Lock()
        self._file_locks: dict[str, asyncio.Lock] = {}
    
    async def get_file_content(self, file_path: str, loader_func: Callable[[], Coroutine[Any, Any, str]]) -> Optional[str]:
        """
        Получает содержимое файла из кэша или загружает его.
        
        Args:
            file_path: Путь к файлу
            loader_func: Async функция для загрузки файла
        """
        # Создаем уникальный ключ на основе пути
        key = hashlib.sha256(file_path.encode()).hexdigest()
        
        # Получаем или создаем блокировку для этого файла
        if file_path not in self._file_locks:
            async with self._lock:
                if file_path not in self._file_locks:
                    self._file_locks[file_path] = asyncio.Lock()
        
        file_lock = self._file_locks[file_path]
        
        async with file_lock:
            # Проверяем кэш
            if key in self._cache:
                entry = self._cache[key]
                if not entry.is_expired():
                    return entry.value
            
            # Загружаем файл
            content = await loader_func()
            
            # Сохраняем в кэш
            async with self._lock:
                self._cache[key] = CacheEntry(
                    value=content,
                    expires_at=datetime.now() + timedelta(seconds=self._ttl_seconds)
                )
                
                # Очищаем кэш если нужно
                if len(self._cache) > self._max_size:
                    # Удаляем первую попавшуюся истекшую или первую
                    for k, entry in list(self._cache.items()):
                        if entry.is_expired():
                            del self._cache[k]
                            break
                    else:
                        # Если нет истекших, удаляем первую
                        first_key = next(iter(self._cache))
                        del self._cache[first_key]
            
            return content
    
    async def invalidate(self, file_path: str) -> None:
        """Invalidates the cache for a specific file."""
        key = hashlib.sha256(file_path.encode()).hexdigest()
        async with self._lock:
            if key in self._cache:
                del self._cache[key]
