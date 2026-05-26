"""元事件处理器 —— 处理 OneBot 11 生命周期和心跳"""
from __future__ import annotations

import asyncio
import time
from typing import TYPE_CHECKING, Any

from src.app.plugin_system.api.log_api import get_logger
from src.kernel.concurrency import TaskInfo, get_task_manager

from ..event_models import MetaEventType, PostType

if TYPE_CHECKING:
    from ...plugin import OneBotAdapter

logger = get_logger("onebot_adapter")


class MetaHandler:
    """处理 OneBot 11 元事件（lifecycle / heartbeat）"""

    def __init__(self, adapter: "OneBotAdapter") -> None:
        self.adapter = adapter
        self.last_heartbeat: float = 0.0
        self.interval: float = 30.0
        self._monitoring: bool = False
        self._heartbeat_task: TaskInfo | None = None
        self._reconnecting: bool = False

    async def handle(self, raw: dict[str, Any]):
        if raw.get("post_type") != PostType.meta_event:
            return None

        event_type = raw.get("meta_event_type", "")
        if event_type == MetaEventType.lifecycle:
            return await self._handle_lifecycle(raw)
        if event_type == MetaEventType.heartbeat:
            return await self._handle_heartbeat(raw)

        logger.warning(f"未支持的元事件类型: {event_type}")
        return None

    async def _handle_lifecycle(self, raw: dict[str, Any]):
        sub_type = raw.get("sub_type", "")
        self_id = raw.get("self_id", "")

        if sub_type == MetaEventType.Lifecycle.connect:
            self.stop_heartbeat_monitor()
            self.last_heartbeat = time.time()
            logger.info(f"Bot {self_id} OneBot 连接成功")
        elif sub_type == MetaEventType.Lifecycle.disable:
            logger.warning(f"Bot {self_id} OneBot 已禁用")
            self.stop_heartbeat_monitor()
        elif sub_type == MetaEventType.Lifecycle.enable:
            logger.info(f"Bot {self_id} OneBot 已启用")
        return None

    async def _handle_heartbeat(self, raw: dict[str, Any]):
        status = raw.get("status", {})
        self_id = raw.get("self_id", "")

        if status.get("online") and status.get("good"):
            interval = raw.get("interval", 0)
            if interval:
                self.interval = interval / 1000
            if not self._monitoring and self_id:
                tm = get_task_manager()
                self._heartbeat_task = tm.create_task(
                    self._check_heartbeat(str(self_id)),
                    name="onebot_heartbeat_check",
                    daemon=True,
                )
                self._monitoring = True
            self.last_heartbeat = time.time()
        else:
            logger.warning(f"Bot {self_id} 心跳状态异常")
            await self._trigger_reconnect(str(self_id), "心跳状态异常")
        return None

    async def _check_heartbeat(self, bot_id: str) -> None:
        try:
            while True:
                await asyncio.sleep(self.interval)
                if time.time() - self.last_heartbeat > self.interval * 2:
                    await self._trigger_reconnect(bot_id, "心跳超时")
                    break
        finally:
            self._monitoring = False
            self._heartbeat_task = None

    async def _trigger_reconnect(self, bot_id: str, reason: str) -> None:
        if self._reconnecting:
            return
        self._reconnecting = True
        try:
            logger.error(f"Bot {bot_id} 重连触发：{reason}")
            await self.adapter.reconnect()
        except Exception as e:
            logger.error(f"Bot {bot_id} 重连失败: {e}")
        finally:
            self._reconnecting = False

    def stop_heartbeat_monitor(self) -> None:
        task = self._heartbeat_task
        self._heartbeat_task = None
        self._monitoring = False
        self.last_heartbeat = 0.0
        if task is not None and task.task is not asyncio.current_task():
            try:
                get_task_manager().cancel_task(task.task_id)
            except Exception:
                logger.debug("取消心跳监控任务失败", exc_info=True)
