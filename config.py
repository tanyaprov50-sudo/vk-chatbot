import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent

VK_GROUP_TOKEN = os.getenv("VK_GROUP_TOKEN")
VK_CONFIRMATION_CODE = os.getenv("VK_CONFIRMATION_CODE", "")
VK_API_VERSION = os.getenv("VK_API_VERSION", "5.199")

GIGACHAT_API_KEY = os.getenv("GIGACHAT_API_KEY")
GIGACHAT_BASE_URL = os.getenv("GIGACHAT_BASE_URL", "https://gigachat.devices.sberbank.ru/api/v1")

try:
    MANAGER_GROUP_ID = int(os.getenv("MANAGER_GROUP_ID", "0"))
except ValueError:
    MANAGER_GROUP_ID = 0

# Валидация MANAGER_GROUP_ID - должна быть после определения переменной
# MANAGER_GROUP_ID должен быть положительным числом (ID группы менеджеров)
# Значение 0 или отрицательное означает, что переменная не настроена

PROXY_API_KEY = os.getenv("PROXY_API_KEY")
PROXY_API_URL = os.getenv("PROXY_API_URL", "https://api.proxyapi.ru")

PROXY_API_PROVIDERS = {
    "openai": f"{PROXY_API_URL}/openai/v1",
    "anthropic": f"{PROXY_API_URL}/anthropic/v1",
    "gemini": f"{PROXY_API_URL}/gemini/v1",
}

AI_PROVIDER = os.getenv("AI_PROVIDER", "gigachat")

AI_MODEL = os.getenv("AI_MODEL", "")

DATABASE_PATH = os.getenv("DATABASE_URL", "sqlite:///dialogues.db").replace("sqlite:///", "")

FAQ_PATH = BASE_DIR / "faq.json"
FAQ_META_PATH = BASE_DIR / "faq_meta.json"
ORDERS_PATH = BASE_DIR / "orders.json"
FEEDBACK_PATH = BASE_DIR / "feedback.json"
MANAGER_TEMPLATES_PATH = BASE_DIR / "manager_templates.json"
FALLBACK_RULES_PATH = BASE_DIR / "fallback_rules.json"
DIALOGUES_PATH = BASE_DIR / "dialogues.json"

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

MANAGER_FORWARD_TOPICS = ["жалоба", "возврат", "претензия", "спор", "вопрос менеджеру"]

WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")

if not WEBHOOK_SECRET:
    raise RuntimeError(
        "Обязательная переменная окружения не задана: WEBHOOK_SECRET. "
        "Установите её в .env или в системе для защиты webhook."
    )

VK_CONFIRMATION_TOKEN = os.getenv("VK_CONFIRMATION_TOKEN", "")

# Валидация обязательных переменных окружения
if not VK_GROUP_TOKEN:
    raise RuntimeError("Обязательная переменная окружения не задана: VK_GROUP_TOKEN. Установите её в .env или в системе.")
if MANAGER_GROUP_ID <= 0:
    raise RuntimeError("Обязательная переменная окружения не задана: MANAGER_GROUP_ID. Установите ID сообщества в .env.")
if AI_PROVIDER not in ("gigachat", "proxyapi_openai", "proxyapi_anthropic", "proxyapi_gemini"):
    raise RuntimeError(f"Некорректное значение AI_PROVIDER: {AI_PROVIDER}. Допустимые: gigachat, proxyapi_openai, proxyapi_anthropic, proxyapi_gemini")


# === Application Constants ===
# These can be overridden via environment variables

# Rate limiting and deduplication
RESPONSE_COOLDOWN = float(os.getenv("RESPONSE_COOLDOWN", "2.0"))  # Seconds between user responses
DEDUP_WINDOW = float(os.getenv("DEDUP_WINDOW", "3.0"))  # Seconds for message deduplication
MAX_RESPONSE_CACHE_SIZE = int(os.getenv("MAX_RESPONSE_CACHE_SIZE", "10000"))  # Max cached user responses
MAX_RECENT_MESSAGES_SIZE = int(os.getenv("MAX_RECENT_MESSAGES_SIZE", "5000"))  # Max cached recent messages

# VK API rate limiting
VK_MAX_REQUESTS_PER_SECOND = int(os.getenv("VK_MAX_REQUESTS_PER_SECOND", "10"))  # VK API limit

# AI timeout settings
AI_TIMEOUT_SECONDS = float(os.getenv("AI_TIMEOUT_SECONDS", "15.0"))  # AI response timeout
AI_CONFIDENCE_THRESHOLD = float(os.getenv("AI_CONFIDENCE_THRESHOLD", "0.6"))  # Confidence threshold

# Cache TTL settings (seconds)
USER_NAME_CACHE_TTL = int(os.getenv("USER_NAME_CACHE_TTL", "3600"))  # 1 hour
GIGACHAT_TOKEN_CACHE_TTL = int(os.getenv("GIGACHAT_TOKEN_CACHE_TTL", "150"))  # 2.5 minutes

# AI Response Cache settings
AI_CACHE_TTL = int(os.getenv("AI_CACHE_TTL", "300"))  # 5 minutes TTL for AI responses
MAX_AI_CACHE_SIZE = int(os.getenv("MAX_AI_CACHE_SIZE", "1000"))  # Maximum AI cache entries

# Async File Cache settings
FILE_CACHE_TTL = int(os.getenv("FILE_CACHE_TTL", "600"))  # 10 minutes TTL for file cache
MAX_FILE_CACHE_SIZE = int(os.getenv("MAX_FILE_CACHE_SIZE", "100"))  # Maximum file cache entries

# Log Rotation settings
MAX_LOG_FILE_SIZE = int(os.getenv("MAX_LOG_FILE_SIZE", "10485760"))  # 10MB in bytes
MAX_LOG_BACKUP_COUNT = int(os.getenv("MAX_LOG_BACKUP_COUNT", "5"))  # Number of backup files
LOG_RETENTION_DAYS = int(os.getenv("LOG_RETENTION_DAYS", "30"))  # Days to keep old logs

# Prometheus Monitoring settings
PROMETHEUS_ENABLED = os.getenv("PROMETHEUS_ENABLED", "true").lower() == "true"
PROMETHEUS_PORT = int(os.getenv("PROMETHEUS_PORT", "9090"))  # Port for Prometheus metrics server

# Alerting settings
ALERTING_ENABLED = os.getenv("ALERTING_ENABLED", "false").lower() == "true"
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "")  # URL для Slack уведомлений
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")  # Токен для Telegram бота
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")  # Chat ID для уведомлений
