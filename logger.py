import logging
import os
from pathlib import Path
from logging.handlers import RotatingFileHandler

from config import LOG_LEVEL
from utils.pii import mask_pii

# Настройки ротации логов
LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)

# Максимальный размер файла лога (в байтах)
MAX_LOG_FILE_SIZE = int(os.getenv("MAX_LOG_FILE_SIZE", "10485760"))  # 10MB по умолчанию
# Максимальное количество резервных копий логов
MAX_LOG_BACKUP_COUNT = int(os.getenv("MAX_LOG_BACKUP_COUNT", "5"))
# Формат даты для ротации
LOG_DATE_FORMAT = "%Y-%m-%d_%H-%M-%S"


class PIIFilter(logging.Filter):
    """Фильтр для маскирования ПДн в логах."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = mask_pii(record.msg)
        if record.args:
            if isinstance(record.args, dict):
                record.args = {k: mask_pii(str(v)) for k, v in record.args.items()}
            elif isinstance(record.args, tuple):
                record.args = tuple(mask_pii(str(a)) for a in record.args)
        return True


logger = logging.getLogger("vk_chatbot")
logger.setLevel(getattr(logging, LOG_LEVEL.upper(), logging.INFO))

# Важно: не добавляем handler’ы повторно при повторном импорте
if not logger.handlers:
    # Форматтер для всех handler'ов
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Stream handler (консоль)
    stream_handler = logging.StreamHandler()
    stream_handler.addFilter(PIIFilter())
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    # File handler с ротацией
    file_handler = RotatingFileHandler(
        filename=str(LOG_DIR / "vk_chatbot.log"),
        maxBytes=MAX_LOG_FILE_SIZE,
        backupCount=MAX_LOG_BACKUP_COUNT,
        encoding="utf-8",
        delay=True,
    )
    file_handler.addFilter(PIIFilter())
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    # Error file handler (отдельный файл для ошибок)
    error_handler = RotatingFileHandler(
        filename=str(LOG_DIR / "vk_chatbot_error.log"),
        maxBytes=MAX_LOG_FILE_SIZE,
        backupCount=MAX_LOG_BACKUP_COUNT,
        encoding="utf-8",
        delay=True,
    )
    error_handler.addFilter(PIIFilter())
    error_handler.setFormatter(formatter)
    error_handler.setLevel(logging.ERROR)
    logger.addHandler(error_handler)

    # Debug file handler (отдельный файл для debug логов)
    debug_handler = RotatingFileHandler(
        filename=str(LOG_DIR / "vk_chatbot_debug.log"),
        maxBytes=MAX_LOG_FILE_SIZE,
        backupCount=MAX_LOG_BACKUP_COUNT,
        encoding="utf-8",
        delay=True,
    )
    debug_handler.addFilter(PIIFilter())
    debug_handler.setFormatter(formatter)
    debug_handler.setLevel(logging.DEBUG)
    logger.addHandler(debug_handler)

    logger.info(f"Logging initialized: level={LOG_LEVEL}, files in {LOG_DIR}")


def rotate_logs() -> None:
    """Выполняет ротацию всех логов вручную."""

    for h in logger.handlers:
        # _Stdlib RotatingFileHandler держит внутренний метод doRollover
        if hasattr(h, "doRollover"):
            try:
                h.doRollover()
            except Exception:
                pass
    logger.info("Logs rotated manually")


def cleanup_old_logs(max_age_days: int = 30) -> int:
    """Удаляет старые лог файлы."""

    import glob
    import time

    cutoff_time = time.time() - (max_age_days * 24 * 60 * 60)
    deleted_count = 0

    for log_file in glob.glob(str(LOG_DIR / "*.log*")):
        try:
            mtime = os.path.getmtime(log_file)
            if mtime < cutoff_time:
                os.remove(log_file)
                deleted_count += 1
        except Exception:
            pass

    if deleted_count > 0:
        logger.info(f"Cleaned up {deleted_count} old log files")

    return deleted_count


# Алиас для обратной совместимости
_mask_pii = mask_pii

