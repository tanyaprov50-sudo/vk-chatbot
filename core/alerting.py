"""Система алертинга для уведомлений о критических событиях."""
from __future__ import annotations

import asyncio
import aiohttp
import json
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from config import ALERTING_ENABLED, SLACK_WEBHOOK_URL, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
from logger import logger


class AlertSeverity(Enum):
    """Уровни серьезности алертов."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AlertType(Enum):
    """Типы алертов."""
    STARTUP = "startup"
    SHUTDOWN = "shutdown"
    ERROR = "error"
    WARNING = "warning"
    RATE_LIMIT = "rate_limit"
    AI_FAILURE = "ai_failure"
    VK_API_FAILURE = "vk_api_failure"
    STORAGE_FAILURE = "storage_failure"
    MEMORY_WARNING = "memory_warning"
    HEALTH_CHECK_FAILURE = "health_check_failure"


@dataclass
    """Алерт для уведомления."""
    alert_type: AlertType
    severity: AlertSeverity
    title: str
    message: str
    timestamp: datetime = field(default_factory=datetime.now)
    context: dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> dict[str, Any]:
        """Преобразует в словарь."""
        return {
            "type": self.alert_type.value,
            "severity": self.severity.value,
            "title": self.title,
            "message": self.message,
            "timestamp": self.timestamp.isoformat(),
            "context": self.context,
        }
    
    def to_slack_format(self) -> dict[str, Any]:
        """Форматирует для Slack."""
        color = {
            AlertSeverity.INFO: "#439FE0",
            AlertSeverity.WARNING: "#FFA500",
            AlertSeverity.ERROR: "#FF0000",
            AlertSeverity.CRITICAL: "#8B0000",
        }.get(self.severity, "#439FE0")
        
        return {
            "attachments": [{
                "color": color,
                "title": f"[{self.severity.value.upper()}] {self.title}",
                "text": self.message,
                "fields": [
                    {"title": "Type", "value": self.alert_type.value, "short": True},
                    {"title": "Time", "value": self.timestamp.isoformat(), "short": True},
                ],
                "footer": "VK Chatbot Alert",
                "ts": int(self.timestamp.timestamp()),
            }]
        }
    
    def to_telegram_format(self) -> str:
        """Форматирует для Telegram."""
        emoji = {
            AlertSeverity.INFO: "ℹ️",
            AlertSeverity.WARNING: "⚠️",
            AlertSeverity.ERROR: "❌",
            AlertSeverity.CRITICAL: "🚨",
        }.get(self.severity, "ℹ️")
        
        return (
            f"{emoji} <b>{self.severity.value.upper()}: {self.title}</b>\n\n"
            f"{self.message}\n\n"
            f"Type: {self.alert_type.value}\n"
            f"Time: {self.timestamp.isoformat()}"
        )


class AlertManager:
    """Менеджер алертов для отправки уведомлений."""
    
    def __init__(self):
        """Инициализация менеджера алертов."""
        self.enabled = ALERTING_ENABLED
        self.slack_enabled = bool(SLACK_WEBHOOK_URL)
        self.telegram_enabled = bool(TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID)
        self._lock = asyncio.Lock()
        self._cooldown = {}  # Для предотвращения дублирования алертов
        self._cooldown_time = 300  # 5 минут cooldown для одинаковых алертов
        
        if not self.enabled:
            logger.info("Alerting disabled")
        else:
            logger.info(f"Alerting enabled: Slack={self.slack_enabled}, Telegram={self.telegram_enabled}")
    
    async def send_alert(self, alert: Alert) -> bool:
        """Отправляет алерт через все доступные каналы."""
        if not self.enabled:
            return False
        
        # Проверяем cooldown
        alert_key = f"{alert.alert_type.value}:{alert.severity.value}"
        if self._is_on_cooldown(alert_key):
            logger.debug(f"Alert on cooldown: {alert_key}")
            return False
        
        self._set_cooldown(alert_key)
        
        results = []
        
        if self.slack_enabled:
            result = await self._send_to_slack(alert)
            results.append(("Slack", result))
        
        if self.telegram_enabled:
            result = await self._send_to_telegram(alert)
            results.append(("Telegram", result))
        
        # Логируем результат
        success_count = sum(1 for _, result in results if result)
        if success_count > 0:
            logger.info(f"Alert sent: {alert.title} via {success_count} channel(s)")
        else:
            logger.warning(f"Alert failed to send: {alert.title}")
        
        return success_count > 0
    
    def _is_on_cooldown(self, key: str) -> bool:
        """Проверяет, находится ли алерт на cooldown."""
        if key not in self._cooldown:
            return False
        
        cooldown_time = self._cooldown[key]
        return datetime.now().timestamp() - cooldown_time < self._cooldown_time
    
    def _set_cooldown(self, key: str) -> None:
        """Устанавливает cooldown для алерта."""
        self._cooldown[key] = datetime.now().timestamp()
    
    async def _send_to_slack(self, alert: Alert) -> bool:
        """Отправляет алерт в Slack."""
        if not SLACK_WEBHOOK_URL:
            return False
        
        try:
            async with aiohttp.ClientSession() as session:
                payload = json.dumps(alert.to_slack_format())
                async with session.post(
                    SLACK_WEBHOOK_URL,
                    data=payload,
                    headers={"Content-Type": "application/json"}
                ) as response:
                    if response.status == 200:
                        logger.debug(f"Slack alert sent: {alert.title}")
                        return True
                    else:
                        logger.error(f"Slack alert failed: {response.status} - {await response.text()}")
                        return False
        except Exception as e:
            logger.error(f"Error sending Slack alert: {e}")
            return False
    
    async def _send_to_telegram(self, alert: Alert) -> bool:
        """Отправляет алерт в Telegram."""
        if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
            return False
        
        try:
            url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
            
            async with aiohttp.ClientSession() as session:
                payload = {
                    "chat_id": TELEGRAM_CHAT_ID,
                    "text": alert.to_telegram_format(),
                    "parse_mode": "HTML",
                }
                async with session.post(
                    url,
                    json=payload
                ) as response:
                    if response.status == 200:
                        logger.debug(f"Telegram alert sent: {alert.title}")
                        return True
                    else:
                        logger.error(f"Telegram alert failed: {response.status} - {await response.text()}")
                        return False
        except Exception as e:
            logger.error(f"Error sending Telegram alert: {e}")
            return False
    
    # Удобные методы для часто используемых алертов
    
    async def startup_alert(self, message: str = "Bot started successfully") -> bool:
        """Отправляет алерт о запуске."""
        alert = Alert(
            alert_type=AlertType.STARTUP,
            severity=AlertSeverity.INFO,
            title="Bot Startup",
            message=message,
        )
        return await self.send_alert(alert)
    
    async def shutdown_alert(self, message: str = "Bot shutting down") -> bool:
        """Отправляет алерт о завершении работы."""
        alert = Alert(
            alert_type=AlertType.SHUTDOWN,
            severity=AlertSeverity.INFO,
            title="Bot Shutdown",
            message=message,
        )
        return await self.send_alert(alert)
    
    async def error_alert(self, error: Exception, context: str = "") -> bool:
        """Отправляет алерт об ошибке."""
        alert = Alert(
            alert_type=AlertType.ERROR,
            severity=AlertSeverity.ERROR,
            title=f"Error: {type(error).__name__}",
            message=str(error),
            context={"context": context, "stack_trace": str(error.__traceback__)},
        )
        return await self.send_alert(alert)
    
    async def critical_alert(self, message: str, alert_type: AlertType = AlertType.ERROR) -> bool:
        """Отправляет критический алерт."""
        alert = Alert(
            alert_type=alert_type,
            severity=AlertSeverity.CRITICAL,
            title=f"CRITICAL: {alert_type.value.upper()}",
            message=message,
        )
        return await self.send_alert(alert)
    
    async def warning_alert(self, message: str, alert_type: AlertType = AlertType.WARNING) -> bool:
        """Отправляет предупреждение."""
        alert = Alert(
            alert_type=alert_type,
            severity=AlertSeverity.WARNING,
            title=f"Warning: {alert_type.value.upper()}",
            message=message,
        )
        return await self.send_alert(alert)


# Глобальный экземпляр менеджера алертов
alert_manager = AlertManager()