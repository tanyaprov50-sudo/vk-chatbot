# VK Chatbot — IT-консалтинг

Многофункциональный чат-бот для сообщества ВКонтакте.

## Возможности

- Ответы на частые вопросы (FAQ) с использованием AI
- Проверка статуса заказа по номеру
- Информация о доставке
- Передача обращения менеджеру
- Сбор отзывов
- Аналитика обращений

## Технологии

- Python 3.12+
- VK API (Long Poll)
- ProxyAPI (OpenAI / Anthropic / Gemini) или GigaChat
- FastAPI (webhook-режим)

## Быстрый старт

### 1. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 2. Настройка переменных окружения

Скопируйте `.env.example` в `.env` и заполните значения:

```bash
cp .env.example .env
```

Обязательные параметры:

| Параметр | Описание |
|----------|----------|
| `VK_GROUP_TOKEN` | Токен сообщества ВКонтакте (доступ к сообщениям) |
| `MANAGER_GROUP_ID` | ID сообщества для уведомлений менеджеру |
| `AI_PROVIDER` | Провайдер AI: `proxyapi_openai`, `proxyapi_anthropic`, `proxyapi_gemini` или `gigachat` |
| `PROXY_API_KEY` | API-ключ ProxyAPI (если используется) |
| `WEBHOOK_SECRET` | Секретный ключ для защиты webhook-запросов |

### 3. Запуск

**Long Poll режим (рекомендуется):**

```bash
python app.py
```

**Webhook режим (требует наличия публичного сервера):**

```bash
python app.py webhook
```

## Структура проекта

```
vk_chatbot/
├── app.py                  # Точка входа (shim для обратной совместимости)
├── server.py               # Webhook-сервер (FastAPI)
├── config.py               # Конфигурация
├── models.py               # Pydantic-модели
├── schemas.py              # Валидация JSON-файлов
├── logger.py               # Логирование
├── fallback_rules.py       # Правила ответов при ошибках AI
├── faq.json                # База знаний FAQ
├── orders.json             # Примеры заказов
├── feedback.json           # Отзывы
├── manager_templates.json  # Шаблоны уведомлений менеджеру
├── fallback_rules.json     # Правила fallback
├── requirements.txt        # Зависимости Python
├── .env.example            # Шаблон переменных окружения
├── core/                   # Ядро бота
│   ├── container.py        # Dependency Injection контейнер
│   ├── message_handler.py  # Оркестратор обработки сообщений
│   ├── intent_handler.py   # Классификатор намерений
│   ├── dialogue_flow.py    # Управление состоянием диалога
│   ├── vk_client.py        # VK API клиент с rate-limit
│   ├── response_templates.py # Шаблоны ответов
│   └── handlers/           # Обработчики намерений
│       ├── base_handler.py
│       ├── order_handler.py
│       ├── buy_handler.py
│       ├── faq_handler.py
│       ├── phone_handler.py
│       ├── feedback_handler.py
│       ├── greeting_handler.py
│       └── manager_handler.py
├── vk_bot/
│   ├── handlers.py         # Классификация намерений (legacy)
│   └── keyboards.py        # Инлайн-клавиатуры
├── vk_longpoll/
│   └── client.py           # Long Poll клиент
├── knowledge_base/
│   └── manager.py          # Менеджер базы знаний
├── order_status/
│   └── checker.py          # Проверка статуса заказов
├── manager_handoff/
│   └── handoff.py          # Передача менеджеру
├── storage/
│   ├── dialogues.py        # Хранение диалогов
│   └── feedback.py         # Хранение отзывов
├── analytics/
│   └── analyzer.py         # Аналитика
├── gigachat_client/
│   └── client.py           # GigaChat API клиент
└── proxyapi_client/
    └── client.py           # ProxyAPI клиент
```

## Настройка VK API

1. Создайте сообщество в ВКонтакте
2. Перейдите в **Управление сообществом** → **Работа с API**
3. Создайте **ключ доступа** с правами:
   - Сообщения сообщества
   - Управление сообществом
4. Включите **Long Poll API**
5. В настройках Long Poll API → **Типы событий** включите **Входящие сообщения**
6. В **параметрах для бота** включите бота

## Логирование

Бот автоматически маскирует номера телефонов в логах для безопасности.

Уровень логирования настраивается через `LOG_LEVEL` в `.env` (по умолчанию: `INFO`).

## Режимы работы

| Режим | Запуск | Описание |
|-------|--------|----------|
| Long Poll | `python app.py` | Опрос сервера VK каждые 25 сек. Работает без публичного IP. |
| Webhook | `python app.py webhook` | VK отправляет события на ваш сервер. Требует FastAPI + uvicorn. |

## AI Провайдеры

| Провайдер | `AI_PROVIDER` | Описание |
|-----------|---------------|----------|
| ProxyAPI + OpenAI | `proxyapi_openai` | GPT-4o / GPT-4o-mini через ProxyAPI |
| ProxyAPI + Anthropic | `proxyapi_anthropic` | Claude через ProxyAPI |
| ProxyAPI + Gemini | `proxyapi_gemini` | Gemini через ProxyAPI |
| GigaChat | `gigachat` | GigaChat от Сбера |

## Архитектура

Проект использует паттерн **Dependency Injection** через `Container`:

```python
from core.container import Container

container = Container.get()
handler = container.get_message_handler()
```

Каждое намерение пользователя обрабатывается отдельным `Handler` в `core/handlers/`.

## Лицензия

Внутренний проект. Не подлежит распространению.
