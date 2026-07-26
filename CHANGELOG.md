# Changelog

Все значимые изменения в проекте VK Chatbot фиксируются в этом файле.

Формат основан на [Keep a Changelog](https://keepachangelog.com/ru/1.0.0/),
и проект придерживается [Semantic Versioning](https://semver.org/lang/ru/spec/v2.0.0.html).

---

## [1.1.0] - 2026-07-14

### Added
- **AI Response Cache**: Добавлено кэширование AI ответов с TTL (5 минут) и ограничением размера (1000 записей) для улучшения производительности
- **Async File I/O**: Реализована асинхронная работа с файлами через `aiofiles` в:
  - `knowledge_base/manager.py`
  - `storage/dialogues.py`
  - `storage/feedback.py`
  - `order_status/checker.py`
  - С fallback на синхронные операции при отсутствии `aiofiles`
- **Base Storage Class**: Создан абстрактный базовый класс `JsonStorage` в `storage/base.py` для унификации интерфейсов хранилищ
- **OpenAPI Documentation**: Добавлена полная OpenAPI/Swagger документация для всех API endpoints в `server.py`
- **Tests Structure**: Создана структура тестов с базовыми unit тестами:
  - `tests/unit/test_pii_masking.py`
  - `tests/unit/test_user_id_validation.py`
  - `tests/unit/test_intent_classifier.py`
  - `tests/unit/test_fallback_rules.py`
  - `tests/unit/test_schemas.py`
- **Test Configuration**: Создан `tests/conftest.py` с fixtures для тестирования
- **Dev Dependencies**: Добавлен `requirements-dev.txt` с зависимостями для разработки

### Changed
- **Code Refactoring**: Разбиты длинные функции в `core/main.py`:
  - `_acquire_and_check` → `_check_cooldown`, `_check_deduplication`, `_cleanup_stale_entries`, `_enforce_max_cache_size`
  - `_handle_longpoll_update` → `_validate_longpoll_data`, `_extract_longpoll_user_data`, `_process_longpoll_message`
  - `_handle_message_new` → `_extract_webhook_message_data`, `_process_webhook_message`
- **Configuration**: Вынесены все магические константы в `config.py`:
  - `AI_CACHE_TTL`, `MAX_AI_CACHE_SIZE`
  - `FILE_CACHE_TTL`, `MAX_FILE_CACHE_SIZE`
  - и другие настройки кэшей

### Fixed
- **Memory Leaks**: Исправлены утечки памяти в `_last_response_time` и `_recent_messages` кэшах
- **PII Protection**: Усилено маскирование персональных данных в логах:
  - Добавлено маскирование банковских карт
  - Добавлено маскирование паспортных данных
  - Добавлено маскирование ИНН
  - Добавлено маскирование IP адресов
  - Добавлено маскирование URL с токенами
- **User ID Validation**: Добавлена централизованная валидация `user_id` во всех точках входа
- **JSON Safety**: Добавлен try-except для `json.loads` в `vk_longpoll/client.py`
- **CSRF Protection**: Добавлена проверка headers в webhook endpoint
- **Dependencies**: Обновлены зависимости до актуальных версий:
  - `fastapi>=0.110.0,<1.0.0`
  - `uvicorn>=0.30.0,<1.0.0`

### Security
- **Webhook Security**: Улучшена защита webhook endpoint:
  - Проверка Content-Type header
  - Проверка User-Agent header
  - CSRF защита
- **PII Masking**: Расширено маскирование PII в всех логах
- **Input Validation**: Добавлена валидация всех входных данных

---

## [1.0.0] - 2026-07-07

### Added
- **Initial Release**: Полнофункциональный чат-бот для VK с:
  - Обработкой сообщений через Long Poll
  - Webhook поддержкой
  - Интеграцией с AI (GigaChat, ProxyAPI)
  - Базой знаний (FAQ)
  - Проверкой статуса заказов
  - Передачей менеджерам
  - Аналитикой и статистикой

### Features
- **Intent Classification**: Классификация намерений пользователей
- **Dialogue Flow**: Управление потоком диалога
- **Fallback Rules**: Защита от генерации AI опасного контента
- **Rate Limiting**: Защита от флуда
- **Deduplication**: Исключение дублирующихся сообщений
- **PII Protection**: Маскирование персональных данных в логах
- **Async Architecture**: Полностью асинхронная архитектура

---

## Template

### Added
- для новых функций

### Changed
- для изменений в существующих функциях

### Deprecated
- для функций, которые скоро будут удалены

### Removed
- для удаленных функций

### Fixed
- для исправлений багов

### Security
- для исправлений уязвимостей безопасности

---

*Changelog этот предоставлен в соответствии с [Keep a Changelog](https://keepachangelog.com/ru/1.0.0/).*