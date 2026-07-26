"""Pytest fixtures для тестирования VK Chatbot."""
import pytest
import asyncio
from pathlib import Path
import os
import sys

# Добавляем корневую директорию в path для импортов
sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture
def base_dir():
    """Возвращает базовую директорию проекта."""
    return Path(__file__).parent.parent


@pytest.fixture
def test_env():
    """Устанавливает тестовые переменные окружения."""
    os.environ["VK_GROUP_TOKEN"] = "test_token_12345"
    os.environ["VK_CONFIRMATION_CODE"] = "test_confirmation"
    os.environ["VK_API_VERSION"] = "5.199"
    os.environ["VK_CONFIRMATION_TOKEN"] = "test_confirmation_token"
    os.environ["GIGACHAT_API_KEY"] = "test_gigachat_key"
    os.environ["GIGACHAT_BASE_URL"] = "https://test.gigachat.ru/api/v1"
    os.environ["MANAGER_GROUP_ID"] = "123456"
    os.environ["PROXY_API_KEY"] = "test_proxy_key"
    os.environ["PROXY_API_URL"] = "https://test.proxyapi.ru"
    os.environ["AI_PROVIDER"] = "gigachat"
    os.environ["AI_MODEL"] = ""
    os.environ["WEBHOOK_SECRET"] = "test_webhook_secret"
    os.environ["DATABASE_URL"] = "sqlite:///test_dialogues.db"
    os.environ["LOG_LEVEL"] = "DEBUG"
    yield
    # Очистка
    for key in list(os.environ.keys()):
        if key.startswith("VK_") or key.startswith("GIGA") or key.startswith("PROXY") or key.startswith("AI_") or key.startswith("WEBHOOK") or key.startswith("DATABASE") or key.startswith("LOG_"):
            del os.environ[key]


@pytest.fixture
def mock_vk_token():
    """Мок токен VK для тестов."""
    return "test_token_12345"


@pytest.fixture
def mock_manager_group_id():
    """Мок ID группы менеджеров."""
    return 123456


@pytest.fixture
def mock_user_id():
    """Мок ID пользователя."""
    return 789012


@pytest.fixture
def mock_message_text():
    """Мок текст сообщения."""
    return "Привет, как дела?"


@pytest.fixture
async def mock_ai_client():
    """Мок AI клиент для тестов."""
    class MockAIClient:
        async def generate_response(self, prompt, context=""):
            return "Это тестовый ответ от AI"
        
        async def close(self):
            pass
    
    return MockAIClient()


@pytest.fixture
async def mock_vk_client():
    """Мок VK клиент для тестов."""
    class MockVKClient:
        def __init__(self):
            self.send_calls = []
            self.user_cache = {}
        
        async def send_message(self, user_id, text, keyboard=None):
            self.send_calls.append((user_id, text, keyboard))
            return True
        
        async def send_to_group(self, group_id, text):
            return True
        
        async def get_user_name(self, user_id):
            return f"Test User {user_id}"
        
        async def acknowledge_event(self, event_id):
            return True
        
        async def close(self):
            pass
    
    return MockVKClient()


@pytest.fixture
def mock_knowledge_base():
    """Мок базы знаний для тестов."""
    class MockKnowledgeBase:
        def __init__(self):
            self.entries = []
        
        def search(self, query):
            # Возвращаем тестовый entry для известных запросов
            if "привет" in query.lower():
                from models import FAQEntry
                return FAQEntry(
                    id=1,
                    question="Как приветствовать?",
                    answer="Ответ на приветствие",
                    tags=["greeting"]
                )
            return None
        
        def get_by_id(self, entry_id):
            if entry_id == 1:
                from models import FAQEntry
                return FAQEntry(
                    id=1,
                    question="Test question",
                    answer="Test answer",
                    tags=["test"]
                )
            return None
        
        def get_context_for_query(self, query):
            return "Test context"
    
    return MockKnowledgeBase()


@pytest.fixture
def mock_order_checker():
    """Мок проверки заказов для тестов."""
    class MockOrderChecker:
        def __init__(self):
            self.orders = []
        
        def get_order(self, order_number):
            if order_number == "A-1234":
                from models import Order
                return Order(
                    order_number="A-1234",
                    phone="+7-999-999-99-99",
                    status="В обработке"
                )
            return None
        
        def format_status(self, order):
            return f"Заказ {order.order_number} в статусе: {order.status}"
    
    return MockOrderChecker()


@pytest.fixture
def mock_manager_handoff():
    """Мок передачи менеджеру для тестов."""
    class MockManagerHandoff:
        def __init__(self):
            self.requests = []
            from models import ManagerTemplates
            self.templates = ManagerTemplates(
                handoff_message="Test handoff message",
                handoff_fields=["user_id", "topic"],
                queue_rule="Test rule",
                client_message="Test client message"
            )
        
        def create_request(self, **kwargs):
            from models import HandoffRequest
            request = HandoffRequest(**kwargs)
            self.requests.append(request)
            return request
        
        def format_manager_notification(self, request, masked_message=None):
            return f"Notification for {request.user_id}: {request.topic}"
        
        def mask_pii(self, text):
            from logger import _mask_pii
            return _mask_pii(text)
    
    return MockManagerHandoff()


@pytest.fixture
def mock_fallback_rules():
    """Мок fallback rules для тестов."""
    class MockFallbackRules:
        def is_safe(self, text):
            # Блокируем текст с ценами
            import re
            if re.search(r'\d+\s*₽', text) or re.search(r'цена\s*\d+', text):
                return False
            return True
        
        def get_rules(self):
            return []
    
    return MockFallbackRules()


# Async fixtures
@pytest.fixture
def event_loop():
    """Создает event loop для async тестов."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    yield loop
    loop.close()


@pytest.fixture
async def mock_container():
    """Мок DI контейнера для тестов."""
    from core.container import Container
    
    class MockContainer(Container):
        def __init__(self):
            # Не вызываем parent __init__ чтобы избежать загрузки реальных модулей
            self.base_dir = Path(__file__).parent.parent
            self._initialized = False
    
    # Сбрасываем singleton
    Container._instance = None
    
    yield MockContainer
    
    # Восстанавливаем
    Container._instance = None
