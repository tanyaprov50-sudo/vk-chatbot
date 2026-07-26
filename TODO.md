# TODO

## Phase 1 — чтобы pytest стартовал
- [ ] logger.py: заменить самописный RotatingFileHandler на logging.handlers.RotatingFileHandler и сохранить PIIFilter
- [ ] logger.py: убедиться, что handler’ы корректно создаются и не вызывают addFilter/setLevel проблемы при импорте
- [ ] config.py: убрать import-time RuntimeError; вынести валидацию в функцию get_settings/load_settings
- [ ] config.py: добавить safe defaults для тестов (минимальный набор)
- [ ] прогнать pytest -q

## Phase 2 — безопасность и корректность API
- [ ] server.py: ввести реальную Bearer auth через Depends для /api/message, /analytics, /metrics, /health
- [ ] server.py: убрать раскрытие str(e) наружу; логировать детально, возвращать generic error

## Phase 3 — данные и deadlock
- [ ] storage/base.py: убрать double-lock в JsonStorage.add()/save()

## Phase 4 — корректные настройки групп
- [ ] Разделить VK_GROUP_ID (для Long Poll) и MANAGER_GROUP_ID/MANAGER_CHAT_ID (для уведомлений)

## Phase 5 — репозиторий и воспроизводимость
- [ ] удалить .env из рабочей поставки/архива; убедиться в корректном .gitignore
- [ ] проверить requirements-dev.txt и запустить ruff/bandit/mypy (в проектной/виртуальной среде)

