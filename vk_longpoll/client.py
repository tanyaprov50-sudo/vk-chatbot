import asyncio
import json
import httpx
from typing import Optional
from config import VK_GROUP_TOKEN, VK_API_VERSION, MANAGER_GROUP_ID
from logger import logger


class VKLongPoll:
    def __init__(self):
        self.token = VK_GROUP_TOKEN
        self.api_version = VK_API_VERSION
        self.server: Optional[str] = None
        self.key: Optional[str] = None
        self.ts: Optional[str] = None
        self.wait: int = 25
        self.running = False

    async def get_long_poll_server(self) -> bool:
        # VK API требует положительный group_id для getLongPollServer
        group_id = abs(MANAGER_GROUP_ID)
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"https://api.vk.ru/method/messages.getLongPollServer",
                    data={
                        "group_id": str(group_id),
                        "access_token": self.token,
                        "v": self.api_version,
                    },
                    timeout=30.0
                )
                data = response.json()

                if "error" in data:
                    logger.error(f"messages.getLongPollServer error: {data['error']}")
                    return False

                result = data.get("response", {})
                self.server = result.get("server")
                self.key = result.get("key")
                self.ts = str(result.get("ts", ""))

                if not all([self.server, self.key, self.ts]):
                    logger.error("Incomplete Long Poll server data")
                    return False

                logger.info(f"Long Poll server: {self.server}")
                return True
            except Exception as e:
                logger.error(f"Failed to get Long Poll server: {e}")
                return False

    async def poll(self) -> list[dict]:
        if not self.server or not self.key or not self.ts:
            success = await self.get_long_poll_server()
            if not success:
                await asyncio.sleep(5)
                return []

        url = f"https://{self.server}"
        params = {
            "act": "a_check",
            "key": self.key,
            "ts": self.ts,
            "wait": str(self.wait),
                    "mode": "1",
        }

        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    url,
                    params=params,
                    timeout=self.wait + 10.0
                )
                response.raise_for_status()
                # VK шлёт в windows-1251, декодируем вручную
                raw = response.content
                try:
                    text = raw.decode('utf-8')
                except UnicodeDecodeError:
                    text = raw.decode('windows-1251', errors='replace')
                try:
                    data = json.loads(text)
                except json.JSONDecodeError as e:
                    logger.error(f"Invalid JSON from Long Poll: {e}")
                    return []

                if "failed" in data:
                    return await self._handle_error(data["failed"], data.get("ts"))

                new_ts = data.get("ts")
                if new_ts:
                    self.ts = str(new_ts)

                updates = data.get("updates", [])
                if updates:
                    logger.info(f"Long Poll received {len(updates)} updates")
                return updates

            except httpx.TimeoutException:
                logger.debug("Long Poll timeout, retrying...")
                return []
            except Exception as e:
                logger.error(f"Long Poll request failed: {e}")
                await asyncio.sleep(5)
                return []

    async def _handle_error(self, failed: int, new_ts=None) -> list[dict]:
        if failed == 1:
            logger.warning("Long Poll history outdated, updating ts")
            if new_ts:
                self.ts = str(new_ts)
            return []
        elif failed in (2, 3):
            logger.warning("Long Poll key expired or lost, refreshing...")
            success = await self.get_long_poll_server()
            if not success:
                await asyncio.sleep(5)
            return []
        return []

    async def start(self, callback):
        self.running = True
        logger.info("Starting VK Long Poll...")

        success = await self.get_long_poll_server()
        if not success:
            logger.error("Failed to initialize Long Poll")
            return

        while self.running:
            try:
                updates = await self.poll()
                for update in updates:
                    try:
                        await callback(update)
                    except Exception as e:
                        logger.error(f"Error processing update: {e}")
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Long Poll loop error: {e}")
                await asyncio.sleep(5)

    def stop(self):
        self.running = False
        logger.info("Stopping VK Long Poll...")
