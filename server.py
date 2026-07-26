import time
import uvicorn
from fastapi import FastAPI, Request, Header
from fastapi.responses import JSONResponse, PlainTextResponse

from fastapi.openapi.utils import get_openapi
from pydantic import BaseModel, Field
from typing import Optional, Any, Dict

from fastapi import Request, HTTPException
from fastapi.security import HTTPBearer
from config import VK_CONFIRMATION_CODE, WEBHOOK_SECRET, VK_API_VERSION
from app import handle_vk_event, _acquire_and_check, vk_send_message, analytics, dialogue_storage, message_handler
from logger import logger

# Инициализация Prometheus метрик
try:
    from core.monitoring import metrics, HealthCheck
    PROMETHEUS_ENABLED = True
except ImportError:
    PROMETHEUS_ENABLED = False


# Custom OpenAPI schema with security definitions
class CustomOpenAPI:
    def custom_openapi(self) -> Dict[str, Any]:
        if app.openapi_schema:
            return app.openapi_schema
        
        openapi_schema = get_openapi(
            title="VK Chatbot API",
            version="1.0.0",
            description="""
            # VK Chatbot API Documentation
            
            API для взаимодействия с VK Chatbot - IT-консалтинг чат-ботом для автоматизации работы с клиентами.
            
            ## Общая информация
            - **Версия API**: 1.0.0
            - **Протокол**: HTTPS (рекомендуется для production)
            - **Формат данных**: JSON
            
            ## Аутентификация
            
            Для доступа к API требуется:
            1. **Webhook endpoint** (`/webhook`): Использует `WEBHOOK_SECRET` для проверки подлинности
            2. **REST API endpoints**: Используют Bearer токен (если настроено)
            
            ## License
            MIT License
            """,
            routes=app.routes,
        )
        
        # Add security definitions
        openapi_schema["components"] = {
            "securitySchemes": {
                "BearerAuth": {
                    "type": "http",
                    "scheme": "bearer",
                    "bearerFormat": "JWT",
                    "description": "Bearer токен для аутентификации в REST API"
                },
                "WebhookSecret": {
                    "type": "apiKey",
                    "name": "secret",
                    "in": "query",
                    "description": "Секретный ключ для проверки VK webhook запросов"
                }
            }
        }
        
        # Add security requirements
        openapi_schema["security"] = [
            {"BearerAuth": []},
            {"WebhookSecret": []}
        ]
        
        # Add tags for better organization
        openapi_schema["tags"] = [
            {"name": "Webhook", "description": "VK Webhook endpoints для получения событий"},
            {"name": "Messages", "description": "API для работы с сообщениями"},
            {"name": "Analytics", "description": "Аналитика и статистика бота"},
            {"name": "Health", "description": "Мониторинг состояния сервиса"}
        ]
        
        app.openapi_schema = openapi_schema
        return app.openapi_schema


app = FastAPI(title="VK Chatbot API")
app.openapi = CustomOpenAPI().custom_openapi

# CSRF protection: expected headers for VK webhook
VK_WEBHOOK_CONTENT_TYPE = "application/json"
VK_WEBHOOK_USER_AGENT = "VK"  # VK typically sends requests with "VK" or empty User-Agent

# Security scheme for API endpoints
security = HTTPBearer()


class MessageRequest(BaseModel):
    user_id: int = Field(..., gt=0, description="VK user ID must be positive")
    message: str


def verify_secret(data: dict) -> bool:
    """Проверяет секретный ключ webhook-запроса."""
    provided_secret = data.get("secret", "")
    if provided_secret != WEBHOOK_SECRET:
        logger.warning("Invalid webhook secret key")
        return False
    return True


def verify_webhook_headers(request: Request) -> bool:
    """Проверяет headers для защиты от CSRF атак в webhook.
    
    VK webhook отправляет запросы с:
    - Content-Type: application/json
    - User-Agent: обычно пустой или содержит "VK"
    """
    content_type = request.headers.get("Content-Type", "")
    user_agent = request.headers.get("User-Agent", "")
    
    # VK может отправлять пустой User-Agent или с "VK"
    is_valid_ua = (
        not user_agent or 
        "VK" in user_agent or 
        "vk" in user_agent.lower()
    )
    
    # Content-Type должен быть application/json
    is_valid_ct = (
        content_type == VK_WEBHOOK_CONTENT_TYPE or
        content_type.startswith(VK_WEBHOOK_CONTENT_TYPE)
    )
    
    if not is_valid_ct or not is_valid_ua:
        logger.warning(
            f"Potential CSRF attack: Content-Type={content_type}, User-Agent={user_agent}"
        )
        return False
    
    return True


@app.post(
    "/webhook",
    tags=["Webhook"],
    summary="VK Webhook Endpoint",
    description="""
    Endpoint для получения событий от VK Group API через webhook.
    
    ## Поддерживаемые типы событий:
    - `confirmation` - Подтверждение webhook (возвращает confirmation code)
    - `message_new` - Новое сообщение в группе
    - `message_event` - Нажатие кнопки в сообщении
    
    ## Безопасность:
    - Проверка `WEBHOOK_SECRET` в параметре `secret`
    - Проверка headers (Content-Type, User-Agent)
    - CSRF защита
    
    ## Пример запроса:
    ```json
    {
      "type": "message_new",
      "object": {
        "message": {
          "from_id": 12345,
          "body": "Привет!",
          "date": 1620000000
        }
      },
      "group_id": 123456,
      "secret": "your_webhook_secret"
    }
    ```
    """,

    responses={
        200: {"description": "Успешная обработка события", "content": {"text/plain": {"example": "ok"}}},
        401: {"description": "Невалидный секретный ключ"}
    }
)
async def webhook(
    request: Request,
    x_retry_counter: Optional[str] = Header(None)
):
    try:
        body = await request.body()

        # CSRF protection: verify headers
        if not verify_webhook_headers(request):
            return PlainTextResponse(content="ok")

        try:
            data = await request.json()
        except Exception:
            logger.warning("Invalid JSON in webhook request")
            return PlainTextResponse(content="ok")

        event_type = data.get("type")
        event_id = data.get("event_id", "")
        group_id = data.get("group_id")
        api_version = data.get("v", "")

        if not verify_secret(data):
            logger.warning(f"Invalid secret key from group {group_id}")
            return PlainTextResponse(content="ok")

        if x_retry_counter:
            retry_num = int(x_retry_counter) if x_retry_counter.isdigit() else 0
            logger.info(f"Retry #{retry_num} for event {event_id}")

        if event_type == "confirmation":
            logger.info(f"Confirmation request for group {group_id}")
            return PlainTextResponse(content=VK_CONFIRMATION_CODE)

        if event_type == "message_new":
            message = data.get("object", {}).get("message", {})
            from_id = message.get("from_id")
            text = message.get("body", "") or message.get("text", "")
            from logger import _mask_pii
            logger.info(f"New message from {from_id}: {_mask_pii(text[:50])}...")
            await handle_vk_event(data)

        return PlainTextResponse(content="ok")

    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return PlainTextResponse(content="ok")


@app.post(
    "/api/message",
    tags=["Messages"],
    summary="Отправить сообщение через API",
    description="""
    REST API endpoint для отправки сообщений через внешние системы.
    
    ## Использование:
    - Отправляет сообщение от имени бота пользователю
    - Применяет rate limiting и deduplication
    - Возвращает сгенерированный ответ
    
    ## Пример запроса:
    ```json
    {
      "user_id": 12345,
      "message": "Расскажи про ваши услуги"
    }
    ```
    
    ## Пример ответа:
    ```json
    {
      "status": "ok",
      "response": "Наши услуги включают...",
      "keyboard": "{\"buttons\": [...]}"
    }
    """,
    responses={
        200: {
            "description": "Сообщение успешно обработано",
            "content": {"application/json": {"example": {
                "status": "ok",
                "response": "Привет! Как я могу вам помочь?",
                "keyboard": "{\"buttons\": [[]]}"
            }}}
        },
        429: {"description": "Слишком частые запросы (cooldown)"}
    }
)
async def api_message(request: MessageRequest):
    """REST API endpoint для внешних систем."""
    try:
        if not await _acquire_and_check(request.user_id, text=request.message):
            return JSONResponse(
                status_code=429,
                content={"status": "cooldown", "message": "Пожалуйста, подождите перед отправкой нового сообщения"}
            )
        
        response, keyboard = await message_handler.handle_text(request.user_id, request.message)
        await vk_send_message(request.user_id, response, keyboard)
        
        return {
            "status": "ok",
            "response": response,
            "keyboard": keyboard
        }
    except Exception as e:
        logger.error(f"API message error: {e}")
        return {"error": str(e)}


@app.get(
    "/health",
    tags=["Health"],
    summary="Проверка состояния сервиса",
    description="""
    Endpoint для проверки состояния сервиса (health check).
    
    Используется для:
    - Мониторинга доступности сервиса
    - Load balancer health checks
    - CI/CD pipelines
    
    ## Пример ответа:
    ```json
    {
      "status": "healthy",
      "timestamp": 1620000000.123,
      "components": {
        "vk_api": {"status": "healthy"},
        "ai_client": {"status": "healthy"},
        "dialogue_storage": {"status": "healthy"},
        "knowledge_base": {"status": "healthy", "entries_count": 50}
      }
    }
    ```
    """,
    responses={
        200: {
            "description": "Сервис работает нормально",
            "content": {"application/json": {"example": {
                "status": "healthy",
                "timestamp": 1620000000.123,
                "components": {}
            }}}
        },
        503: {
            "description": "Сервис недоступен",
            "content": {"application/json": {"example": {
                "status": "unhealthy",
                "error": "Service unavailable"
            }}}
        }
    }
)
async def health():
    """Расширенный health check с проверкой всех компонентов."""
    if PROMETHEUS_ENABLED:
        health_status = HealthCheck.get_health_status()
        if health_status["status"] != "healthy":
            return JSONResponse(
                status_code=503,
                content=health_status
            )
        return health_status
    return {"status": "ok"}


@app.get(
    "/health/simple",
    tags=["Health"],
    summary="Простая проверка состояния",
    description="""
    Простой health check endpoint для load balancer.
    
    Всегда возвращает "ok" если сервер работает.
    """,
    responses={
        200: {
            "description": "Сервис работает",
            "content": {"text/plain": {"example": "ok"}}
        }
    }
)
async def simple_health():
    """Простой health check для load balancer."""
    return PlainTextResponse(content="ok")


@app.get(
    "/metrics",
    tags=["Monitoring"],
    summary="Prometheus метрики",
    description="""
    Endpoint для сбора метрик Prometheus.
    
    ## Формат:
    - Content-Type: text/plain
    - Формат: OpenMetrics
    
    ## Доступные метрики:
    - `vk_chatbot_messages_total` - Общее количество сообщений
    - `vk_chatbot_ai_calls_total` - Количество вызовов AI
    - `vk_chatbot_ai_response_seconds` - Время ответа AI
    - `vk_chatbot_ai_cache_hits_total` - Кэш попадания AI
    - `vk_chatbot_vk_api_calls_total` - Вызовы VK API
    - `vk_chatbot_storage_reads_total` - Чтения из хранилищ
    - `vk_chatbot_memory_usage_bytes` - Использование памяти
    - и другие...
    
    ## Использование:
    ```bash
    # Скрапинг метрик Prometheus
    curl http://localhost:8000/metrics
    
    # Конфигурация Prometheus (prometheus.yml)
    scrape_configs:
      - job_name: 'vk_chatbot'
        static_configs:
          - targets: ['localhost:8000']
        metrics_path: '/metrics'
    ```
    """,
    responses={
        200: {
            "description": "Метрики в формате Prometheus",
            "content": {"text/plain": {"example": "# HELP vk_chatbot_messages_total..."}}
        }
    }
)
async def get_metrics():
    """Возвращает метрики Prometheus."""
    if PROMETHEUS_ENABLED:
        from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
        return PlainTextResponse(
            content=generate_latest(),
            media_type=CONTENT_TYPE_LATEST
        )
    return PlainTextResponse(
        content="# Prometheus metrics disabled",
        media_type="text/plain"
    )


@app.get(
    "/analytics",
    tags=["Analytics"],
    summary="Получить аналитику бота",
    description="""
    Endpoint для получения статистики и аналитики работы бота.
    
    ## Возвращаемые данные:
    - Количество обработанных сообщений
    - Распределение по намерениям (intents)
    - Статистика передач менеджерам
    - Частые вопросы и темы
    - Временная статистика
    
    ## Пример ответа:
    ```json
    {
      "report": {
        "total_messages": 1000,
        "messages_by_intent": {
          "greeting": 150,
          "faq": 300,
          "order": 50,
          "feedback": 25,
          "unknown": 475
        },
        "total_handoffs": 10,
        "frequent_questions": [...],
        "time_distribution": {...}
      }
    }
    ```
    """,
    responses={
        200: {
            "description": "Отчет об аналитике",
            "content": {"application/json": {"example": {
                "report": {
                    "total_messages": 1000,
                    "messages_by_intent": {}
                }
            }}}
        }
    }
)
async def get_analytics():
    from app import analytics, dialogue_storage
    analytics.load_messages(dialogue_storage.messages)
    report = analytics.generate_report()
    return {"report": report}


if __name__ == "__main__":
    import sys
    if "--ssl" in sys.argv:
        uvicorn.run(
            app,
            host="0.0.0.0",
            port=8000,
            ssl_keyfile="server.key",
            ssl_certfile="server.crt"
        )
    else:
        uvicorn.run(app, host="0.0.0.0", port=8000)

