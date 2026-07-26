import httpx
import asyncio
from typing import Optional
from config import PROXY_API_KEY, PROXY_API_URL, AI_PROVIDER, AI_MODEL
from logger import logger


PROVIDER_CONFIGS = {
    "proxyapi_openai": {
        "base_url": f"{PROXY_API_URL}/openai/v1",
        "default_model": "gpt-4o-mini",
        "auth_header": "Authorization",
        "auth_prefix": "Bearer",
        "api_type": "openai",
    },
    "proxyapi_anthropic": {
        "base_url": f"{PROXY_API_URL}/anthropic/v1",
        "default_model": "claude-sonnet-4-20250514",
        "auth_header": "x-api-key",
        "auth_prefix": "",
        "api_type": "anthropic",
    },
    "proxyapi_gemini": {
        "base_url": f"{PROXY_API_URL}/gemini/v1",
        "default_model": "gemini-2.0-flash",
        "auth_header": "Authorization",
        "auth_prefix": "Bearer",
        "api_type": "gemini",
    },
}

MAX_RETRIES = 2
RETRY_DELAY = 1.0


class ProxyAPIClient:
    def __init__(self, provider: str = "proxyapi_openai"):
        self.provider = provider
        self.config = PROVIDER_CONFIGS.get(provider)
        if not self.config:
            raise ValueError(f"Unknown provider: {provider}. Available: {list(PROVIDER_CONFIGS.keys())}")
        
        self.api_key = PROXY_API_KEY
        self.base_url = self.config["base_url"]
        self.model = AI_MODEL or self.config["default_model"]
        self.api_type = self.config["api_type"]
        self._client: Optional[httpx.AsyncClient] = None

    async def _ensure_client(self) -> httpx.AsyncClient:
        """Гарантирует наличие пула соединений."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(60.0, connect=10.0),
                limits=httpx.Limits(max_connections=10, max_keepalive_connections=5),
            )
        return self._client

    async def close(self):
        """Закрытие пула соединений."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    def _get_headers(self) -> dict:
        auth_value = f"{self.config['auth_prefix']} {self.api_key}".strip() if self.config["auth_prefix"] else self.api_key
        
        if self.api_type == "anthropic":
            return {
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "Content-Type": "application/json",
            }
        
        return {
            self.config["auth_header"]: auth_value,
            "Content-Type": "application/json",
        }

    async def generate_response(self, prompt: str, context: str = "") -> Optional[str]:
        system_message = (
            "Ты — полезный ассистент IT-консалтинговой компании. "
            "Отвечай на основе предоставленной базы знаний.\n\n"
            "Правила:\n"
            "1. Не путай новый заказ и проверку статуса заказа.\n"
            "2. Никогда не спрашивай номер заказа, если пользователь хочет оформить новый заказ.\n"
            "3. Номер заказа запрашивай только когда пользователь явно просит проверить статус.\n"
            "4. Если запрос неясен — задай один короткий уточняющий вопрос, не проси лишние данные.\n"
            "5. Не выдумывай цены, сроки, гарантии и другие факты.\n"
            "6. Если данных нет в базе знаний — вежливо скажи об этом и предложи передать вопрос менеджеру.\n"
            "7. Отвечай кратко, по делу, без воды."
        )

        if context:
            system_message += f"\n\nБаза знаний:\n{context}"

        if self.api_type == "openai":
            return await self._call_with_retry(self._call_openai, system_message, prompt)
        elif self.api_type == "anthropic":
            return await self._call_with_retry(self._call_anthropic, system_message, prompt)
        elif self.api_type == "gemini":
            return await self._call_with_retry(self._call_gemini, system_message, prompt)

        return None

    async def _call_with_retry(self, call_fn, system_message: str, user_message: str) -> Optional[str]:
        """Выполняет запрос с retry при ошибке."""
        last_error = None
        for attempt in range(MAX_RETRIES + 1):
            try:
                result = await call_fn(system_message, user_message)
                if result:
                    return result
                if attempt < MAX_RETRIES:
                    logger.warning(f"Empty response on attempt {attempt + 1}, retrying...")
                    await asyncio.sleep(RETRY_DELAY)
            except httpx.HTTPStatusError as e:
                last_error = e
                if e.response.status_code >= 500 and attempt < MAX_RETRIES:
                    logger.warning(f"Server error on attempt {attempt + 1}, retrying...")
                    await asyncio.sleep(RETRY_DELAY * (attempt + 1))
                else:
                    break
            except Exception as e:
                last_error = e
                if attempt < MAX_RETRIES:
                    logger.warning(f"Error on attempt {attempt + 1}, retrying...")
                    await asyncio.sleep(RETRY_DELAY)
                else:
                    break

        logger.error(f"{self.provider} call failed after {MAX_RETRIES + 1} attempts: {last_error}")
        return None

    async def _call_openai(self, system_message: str, user_message: str) -> Optional[str]:
        client = await self._ensure_client()
        try:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers=self._get_headers(),
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system_message},
                        {"role": "user", "content": user_message}
                    ],
                    "temperature": 0.3,
                    "max_tokens": 1000
                },
            )
            response.raise_for_status()
            data = response.json()
            content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            if content:
                logger.info(f"ProxyAPI OpenAI response: {content[:100]}...")
                return content
            else:
                logger.error(f"ProxyAPI OpenAI returned empty content. Full response: {str(data)[:500]}")
                return None
        except Exception as e:
            logger.error(f"ProxyAPI OpenAI error: {e}")
            return None

    async def _call_anthropic(self, system_message: str, user_message: str) -> Optional[str]:
        client = await self._ensure_client()
        try:
            response = await client.post(
                f"{self.base_url}/messages",
                headers=self._get_headers(),
                json={
                    "model": self.model,
                    "max_tokens": 1000,
                    "system": system_message,
                    "messages": [
                        {"role": "user", "content": user_message}
                    ]
                },
            )
            response.raise_for_status()
            data = response.json()
            return data["content"][0]["text"]
        except Exception as e:
            logger.error(f"ProxyAPI Anthropic error: {e}")
            return None

    async def _call_gemini(self, system_message: str, user_message: str) -> Optional[str]:
        client = await self._ensure_client()
        try:
            response = await client.post(
                f"{self.base_url}/models/{self.model}:generateContent",
                headers=self._get_headers(),
                json={
                    "contents": [
                        {"role": "user", "parts": [{"text": user_message}]}
                    ],
                    "systemInstruction": {
                        "parts": [{"text": system_message}]
                    },
                    "generationConfig": {
                        "temperature": 0.3,
                        "maxOutputTokens": 1000
                    }
                },
            )
            response.raise_for_status()
            data = response.json()
            return data["candidates"][0]["content"]["parts"][0]["text"]
        except Exception as e:
            logger.error(f"ProxyAPI Gemini error: {e}")
            return None


def create_ai_client():
    if AI_PROVIDER == "gigachat":
        from gigachat_client.client import GigaChatClient
        return GigaChatClient()
    elif AI_PROVIDER.startswith("proxyapi_"):
        return ProxyAPIClient(provider=AI_PROVIDER)
    else:
        logger.warning(f"Unknown AI provider: {AI_PROVIDER}. Using GigaChat.")
        from gigachat_client.client import GigaChatClient
        return GigaChatClient()
