"""Базовый класс для всех хранилищ."""
from __future__ import annotations

import asyncio
import json
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Generic, Optional, TypeVar

from logger import logger

T = TypeVar('T')


class BaseStorage(ABC, Generic[T]):
    """Базовый абстрактный класс для всех хранилищ."""
    
    def __init__(self, storage_path: Path):
        """
        Инициализация хранилища.
        
        Args:
            storage_path: Путь к файлу хранилища
        """
        self.storage_path = storage_path
        self._lock = asyncio.Lock()
        self._data: list[T] = []
        
    @abstractmethod
    def load(self) -> None:
        """Синхронная загрузка данных из файла."""
        raise NotImplementedError
    
    @abstractmethod
    async def async_load(self) -> None:
        """Асинхронная загрузка данных из файла."""
        raise NotImplementedError
    
    @abstractmethod
    async def save(self) -> None:
        """Асинхронное сохранение данных в файл."""
        raise NotImplementedError
    
    @abstractmethod
    def get_all(self) -> list[T]:
        """Получение всех записей."""
        raise NotImplementedError
    
    @abstractmethod
    def get_by_id(self, id: Any) -> Optional[T]:
        """Получение записи по ID."""
        raise NotImplementedError
    
    @abstractmethod
    async def add(self, item: T) -> None:
        """Добавление новой записи."""
        raise NotImplementedError
    
    def count(self) -> int:
        """Возвращает количество записей."""
        return len(self._data)
    
    def clear(self) -> None:
        """Очищает все данные."""
        self._data.clear()
    
    async def async_clear(self) -> None:
        """Асинхронная очистка всех данных."""
        async with self._lock:
            self.clear()
            await self.save()
    
    def search(self, **filters) -> list[T]:
        """Универсальный поиск записей по атрибутам.
        
        Пример: storage.search(user_id=123, status='active')
        """
        results = []
        for item in self._data:
            if all(getattr(item, k, None) == v for k, v in filters.items()):
                results.append(item)
        return results


class JsonStorage(BaseStorage[T]):
    """Базовый класс для хранилищ в JSON формате."""
    
    def __init__(self, storage_path: Path, item_class: type[T]):
        """
        Инициализация JSON хранилища.
        
        Args:
            storage_path: Путь к JSON файлу
            item_class: Класс для десериализации записей
        """
        super().__init__(storage_path)
        self.item_class = item_class
    
    def _serialize_item(self, item: T) -> dict:
        """Сериализация записи в словарь."""
        if hasattr(item, 'model_dump'):
            return item.model_dump()
        elif hasattr(item, '__dict__'):
            return item.__dict__
        return dict(item) if hasattr(item, 'items') else str(item)
    
    def _deserialize_item(self, data: dict) -> T:
        """Десериализация словаря в объект."""
        return self.item_class(**data)
    
    def load(self) -> None:
        """Синхронная загрузка из JSON файла."""
        try:
            if self.storage_path.exists():
                with open(self.storage_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                
                items = []
                for item_data in (data if isinstance(data, list) else data.get(self._get_items_key(), [])):
                    try:
                        items.append(self._deserialize_item(item_data))
                    except Exception as e:
                        logger.warning(f"Invalid {self.item_class.__name__} entry: {e}")
                
                self._data = items
                logger.info(f"Loaded {len(self._data)} {self.item_class.__name__} items")
        except Exception as e:
            logger.error(f"Error loading {self.item_class.__name__} storage: {e}")
    
    async def async_load(self) -> None:
        """Асинхронная загрузка из JSON файла."""
        try:
            if self.storage_path.exists():
                import aiofiles
                async with aiofiles.open(self.storage_path, "r", encoding="utf-8") as f:
                    content = await f.read()
                    data = json.loads(content)
                
                items = []
                for item_data in (data if isinstance(data, list) else data.get(self._get_items_key(), [])):
                    try:
                        items.append(self._deserialize_item(item_data))
                    except Exception as e:
                        logger.warning(f"Invalid {self.item_class.__name__} entry: {e}")
                
                self._data = items
                logger.info(f"Loaded {len(self._data)} {self.item_class.__name__} items asynchronously")
        except ImportError:
            # Fallback на синхронное чтение
            loop = asyncio.get_running_loop()
            content = await loop.run_in_executor(
                None,
                lambda: open(self.storage_path, "r", encoding="utf-8").read(),
            )
            data = json.loads(content)
            
            items = []
            for item_data in (data if isinstance(data, list) else data.get(self._get_items_key(), [])):
                try:
                    items.append(self._deserialize_item(item_data))
                except Exception as e:
                    logger.warning(f"Invalid {self.item_class.__name__} entry: {e}")
            
            self._data = items
            logger.info(f"Loaded {len(self._data)} {self.item_class.__name__} items")
        except Exception as e:
            logger.error(f"Error loading {self.item_class.__name__} storage asynchronously: {e}")
    
    async def save(self) -> None:
        """Асинхронное сохранение в JSON файл (атомарное через temp-файл)."""
        async with self._lock:
            try:
                data = [self._serialize_item(item) for item in self._data]
                content = json.dumps(data, ensure_ascii=False, indent=2)
                temp_path = self.storage_path.with_suffix('.tmp')
                await self._atomic_save(temp_path, content)
            except Exception as e:
                logger.error(f"Error saving {self.item_class.__name__} storage: {e}")
    
    async def _atomic_save(self, temp_path: Path, content: str) -> None:
        """Записать контент во временный файл и переименовать атомарно."""
        try:
            import aiofiles
            async with aiofiles.open(temp_path, "w", encoding="utf-8") as f:
                await f.write(content)
            loop = asyncio.get_running_loop()
            await loop.run_in_executor(None, temp_path.replace, self.storage_path)
        except ImportError:
            loop = asyncio.get_running_loop()
            await loop.run_in_executor(None, self._sync_save, temp_path, content)
    
    def _sync_save(self, temp_path: Path, content: str) -> None:
        """Синхронное сохранение во временный файл."""
        with open(temp_path, "w", encoding="utf-8") as f:
            f.write(content)
        temp_path.replace(self.storage_path)
    
    async def add(self, item: T) -> None:
        """Добавление новой записи."""
        async with self._lock:
            self._data.append(item)
            await self.save()
    
    def get_all(self) -> list[T]:
        """Получение всех записей (копия списка)."""
        return self._data.copy()
    
    def get_by_id(self, id: Any) -> Optional[T]:
        """Получение записи по ID."""
        for item in self._data:
            if hasattr(item, 'id') and item.id == id:
                return item
            elif hasattr(item, 'message_id') and item.message_id == id:
                return item
            elif hasattr(item, 'user_id') and item.user_id == id:
                return item
        return None
    
    def remove(self, item: T) -> bool:
        """Удаление записи."""
        try:
            self._data.remove(item)
            return True
        except ValueError:
            return False
    
    async def async_remove(self, item: T) -> bool:
        """Асинхронное удаление записи."""
        async with self._lock:
            return self.remove(item)
    
    def _get_items_key(self) -> str:
        """Возвращает ключ для списка записей в JSON (для форматов с оберткой)."""
        return "items"