import httpx
import uuid
import asyncio
from typing import Optional
from config import GIGACHAT_API_KEY, GIGACHAT_BASE_URL, PROXY_API_KEY, PROXY_API_URL
from logger import logger


MAX_RETRIES = 2
RETRY_DELAY = 1.0


class GigaChatClient:
    def __init__(self):
        self.api_key = GIGACHAT_API_KEY
        self.auth_url = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
        self.base_url = "https://gigachat.devices.sberbank.ru/api"
        self.model = "GigaChat"
        self.access_token: Optional[str] = None
        self._client: Optional[httpx.AsyncClient] = None
        self._token_expiry: float = 0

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

    async def _get_access_token(self) -> str:
        """Получает access-токен с кэшированием (токен живёт ~3 минут)."""
        import time
        now = time.time()
        if self.access_token and now < self._token_expiry:
            return self.access_token

        client = await self._ensure_client()
        try:
            response = await client.post(
                self.auth_url,
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Accept": "application/json",
                    "RqUID": str(uuid.uuid4()),
                    "Authorization": f"Basic {self.api_key}",
                },
                data={"scope": "GIGACHAT_API_PERS"},
            )
            response.raise_for_status()
            data = response.json()
            self.access_token = data.get("access_token")
            # Токен живёт 3 минуты, кэшируем на 2.5
            self._token_expiry = now + 150.0
            logger.info("GigaChat access token obtained")
            return self.access_token or ""
        except Exception as e:
            logger.error(f"Failed to get GigaChat token: {e}")
            return ""

    async def generate_response(self, prompt: str, context: str = "") -> Optional[str]:
        token = await self._get_access_token()
        if not token:
            logger.warning("GigaChat token not available, falling back to ProxyAPI")
            return await self._fallback_to_proxyapi(prompt, context)

        system_message = (
            "Ты — полезный ассистент IT-консалтинговой компании. "
            "Отвечай на основе предоставленной базы знаний. "
            "Если информации недостаточно, скажи об этом. "
            "Не выдумывай факты, цены или гарантии."
        )

        if context:
            system_message += f"\n\nБаза знаний:\n{context}"

        return await self._call_with_retry(system_message, prompt, context)

    async def _call_with_retry(self, system_message: str, user_message: str, context: str = "") -> Optional[str]:
        """Выполняет запрос с retry при ошибке."""
        last_error = None
        for attempt in range(MAX_RETRIES + 1):
            try:
                client = await self._ensure_client()
                response = await client.post(
                    f"{self.base_url}/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.access_token}",
                        "Content-Type": "application/json",
                    },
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
                return data["choices"][0]["message"]["content"]
            except httpx.HTTPStatusError as e:
                last_error = e
                if e.response.status_code in (401, 429) and attempt < MAX_RETRIES:
                    # Переполучаем токен при 401
                    if e.response.status_code == 401:
                        self.access_token = None
                        await self._get_access_token()
                    logger.warning(f"GigaChat error {e.response.status_code} on attempt {attempt + 1}, retrying...")
                    await asyncio.sleep(RETRY_DELAY * (attempt + 1))
                else:
                    break
            except Exception as e:
                last_error = e
                if attempt < MAX_RETRIES:
                    logger.warning(f"GigaChat error on attempt {attempt + 1}, retrying...")
                    await asyncio.sleep(RETRY_DELAY)
                else:
                    break

        logger.error(f"GigaChat call failed after {MAX_RETRIES + 1} attempts: {last_error}")
        return await self._fallback_to_proxyapi(user_message, context)

    async def _fallback_to_proxyapi(self, prompt: str, context: str = "") -> Optional[str]:
        """Fallback на ProxyAPI если GigaChat не работает."""
        try:
            from proxyapi_client.client import ProxyAPIClient
            proxy = ProxyAPIClient(provider="proxyapi_openai")
            return await proxy.generate_response(prompt, context)
        except Exception as e:
            logger.error(f"ProxyAPI fallback also failed: {e}")
            return None
