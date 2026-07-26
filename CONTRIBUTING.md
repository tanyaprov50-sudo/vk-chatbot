# Contributing Guide

Благодарим вас за интерес к проекту VK Chatbot! Мы рады любому вкладу: от сообщений об ошибках до новых функций.

---

## 📋 Как внести вклад

### 🐛 Сообщение об ошибках

Прежде чем создать issue:

1. Проверьте, что ошибка не была уже сообщена в [issues](https://github.com/your-repo/vk-chatbot/issues)
2. Убедитесь, что вы используете последнюю версию кода
3. Соберите как можно больше информации:
   - Версия Python
   - Версии зависимостей (`pip freeze`)
   - Шаги для воспроизведения
   - Ожидаемое и фактическое поведение
   - Логи (если применимо)

### 💡 Предложение новых функций

1. Создайте issue с описанием:
   - Проблемы, которую решает фича
   - Ожидаемое поведение
   - Возможные варианты реализации
2. Обсудите предложение с maintainers
3. После одобрения можно приступать к реализации

### 🔧 Pull Requests

1. **Fork** репозитория
2. Создайте **feature branch** (`git checkout -b feature/amazing-feature`)
3. Сделайте **commit** ваших изменений (`git commit -m 'Add amazing feature'`)
4. Запушьте в branch (`git push origin feature/amazing-feature`)
5. Откройте **Pull Request**

---

## 🛠️ Настройка окружения для разработки

### Предварительные требования

- Python 3.12+
- pip 23.0+
- Git

### Установка

```bash
# Клонируем репозиторий
git clone https://github.com/your-repo/vk-chatbot.git
cd vk-chatbot

# Создаем виртуальное окружение
python -m venv venv
source venv/bin/activate  # Linux/Mac
# или
venv\Scripts\activate  # Windows

# Устанавливаем зависимости
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

### Настройка переменных окружения

Скопируйте `.env.example` в `.env` и заполните обязательные переменные:

```bash
cp .env.example .env
# Отредактируйте .env с вашими настройками
```

---

## ✅ Standards

### Code Style

- **PEP 8**: Следуйте [PEP 8](https://peps.python.org/pep-0008/) стандарту
- **Type Hints**: Используйте type hints везде, где возможно
- **Docstrings**: Документируйте классы, методы и функции
- **Imports**: Группируйте импорты (стандартные, сторонние, локальные)

### Formatting

Используйте `black` для форматирования:

```bash
black .
```

### Linting

Используйте `ruff` для проверки кода:

```bash
ruff check .
```

### Type Checking

Используйте `mypy` для проверки типов:

```bash
mypy .
```

---

## 🧪 Тестирование

### Запуск тестов

```bash
# Все тесты
pytest

# Unit тесты
pytest tests/unit/

# Integration тесты
pytest tests/integration/

# С покрытием
pytest --cov=.

# С отчетом о покрытии
pytest --cov=. --cov-report=html
```

### Добавление новых тестов

1. Создайте файл в соответствующей директории (`tests/unit/`, `tests/integration/`, etc.)
2. Используйте `pytest-asyncio` для async тестов
3. Добавьте необходимые fixtures в `tests/conftest.py`
4. Следуйте naming convention: `test_<description>.py`

### Пример теста

```python
import pytest


@pytest.mark.asyncio
async def test_example():
    """Пример теста."""
    result = 1 + 1
    assert result == 2
```

---

## 📚 Структура проекта

```
vk_chatbot/
├── core/                  # Ядро бота
│   ├── container.py       # DI контейнер
│   ├── main.py           # Основной обработчик
│   ├── intent_handler.py # Классификатор намерений
│   ├── handlers/         # Обработчики намерений
│   └── ...
├── vk_bot/               # VK-специфичная логика
├── vk_longpoll/          # Long Poll клиент
├── knowledge_base/       # База знаний
├── order_status/         # Проверка заказов
├── manager_handoff/       # Передача менеджерам
├── storage/              # Хранилища данных
├── analytics/            # Аналитика
├── gigachat_client/      # GigaChat клиент
├── proxyapi_client/      # ProxyAPI клиент
├── tests/                # Тесты
├── server.py             # Webhook сервер
├── config.py             # Конфигурация
├── models.py             # Модели данных
└── ...
```

---

## 🎯 Commit Message Guidelines

Используйте [Conventional Commits](https://www.conventionalcommits.org/) формат:

```
type(scope): subject

body

footer
```

### Types

- `feat`: Новые функции
- `fix`: Исправления багов
- `docs`: Изменения в документации
- `style`: Форматирование кода (без изменений функционала)
- `refactor`: Рефакторинг кода
- `test`: Добавление тестов
- `chore`: Изменения в build системе или зависимостях
- `perf`: Улучшения производительности
- `security`: Исправления безопасности

### Examples

```
feat(ai): add response caching for AI answers

- Add TTLCache class for AI responses
- Cache AI responses for 5 minutes
- Limit cache size to 1000 entries

fix(main): fix memory leak in response cache

- Add cleanup for stale cache entries
- Limit cache sizes

refactor(storage): create base storage class

- Add JsonStorage base class
- Unified interface for all storages
```

---

## 🚀 Release Process

1. Обновите `CHANGELOG.md` с описанием изменений
2. Обновите версию в `pyproject.toml` (если применимо)
3. Создайте Pull Request с изменениями
4. После merge в main, создайте release на GitHub
5. Опубликуйте Release Notes

---

## 🤝 Code of Conduct

Мы следуем [Contributor Covenant](https://www.contributor-covenant.org/) кодексу поведения. Пожалуйста, уважайте всех участников сообщества.

---

## 📄 License

Проект распространяется под [MIT License](LICENSE).

---

*Спасибо за вклад в VK Chatbot! ❤️*