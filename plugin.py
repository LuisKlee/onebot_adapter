"""OneBot 11 标准适配器

基于 MoFox-Bus 架构的通用 OneBot 11 适配器，
兼容 Napcat、SnowLuma 等所有 OneBot 11 实现。

核心流程：
1. OneBot WebSocket → 接收 OneBot 格式事件
2. from_platform_message: OneBot dict → MessageEnvelope
3. CoreSink → 推送到 MoFox-Bot 核心
4. 核心回复 → _send_platform_message: MessageEnvelope → OneBot API
"""
from __future__ import annotations

import asyncio
import uuid
from typing import Any, cast

import orjson
from mofox_wire import CoreSink, MessageEnvelope, WebSocketAdapterOptions

from src.app.plugin_system.api.log_api import get_logger
from src.core.components.base import BaseAdapter, BasePlugin
from src.core.components.loader import register_plugin

from .config import OneBotAdapterConfig
from .src.event_models import PostType
from .src.onebot_api import OneBotAPI
from .src.handlers.message_handler import MessageHandler
from .src.handlers.notice_handler import NoticeHandler
from .src.handlers.request_handler import RequestHandler
from .src.handlers.meta_handler import MetaHandler
from .src.handlers.send_handler import SendHandler
from .src.handlers import utils as handler_utils

logger = get_logger("onebot_adapter")


class OneBotAdapter(BaseAdapter):
    """OneBot 11 标准适配器"""

    adapter_name = "onebot_adapter"
    adapter_version = "1.0.0"
    adapter_author = "luiklee"
    adapter_description = "标准 OneBot 11 适配器（兼容 Napcat / SnowLuma 等实现）"
    platform = "qq"

    run_in_subprocess = False

    def __init__(
        self,
        core_sink: CoreSink,
        plugin: OneBotAdapterPlugin | None = None,
        **kwargs: Any,
    ) -> None:
        # ---- 读取配置构建 WS 地址 ----
        if plugin and plugin.config:
            config = cast(OneBotAdapterConfig, plugin.config)
            host = config.server.host
            port = config.server.port
            access_token = config.server.access_token
            mode_str = config.server.mode
            ws_mode = "client" if mode_str == "direct" else "server"
            ws_url = f"ws://{host}:{port}"
            headers: dict[str, str] = {}
            if access_token:
                headers["Authorization"] = f"Bearer {access_token}"
        else:
            ws_url = "ws://127.0.0.1:8095"
            headers = {}
            ws_mode = "server"

        transport = WebSocketAdapterOptions(
            mode=ws_mode,
            url=ws_url,
            headers=headers if headers else None,
        )

        super().__init__(core_sink, plugin=plugin, transport=transport, **kwargs)

        # ---- API 客户端 ----
        self.api = OneBotAPI(self)

        # ---- 事件处理器 ----
        self.message_handler = MessageHandler(self)
        self.notice_handler = NoticeHandler(self)
        self.request_handler = RequestHandler(self)
        self.meta_handler = MetaHandler(self)
        self.send_handler = SendHandler(self)

        # ---- 响应池 ----
        self._response_pool: dict[str, asyncio.Future[dict[str, Any]]] = {}

        # ---- 注册工具模块 ----
        handler_utils.register_adapter(self)

    # ------------------------------------------------------------------
    # 黑白名单过滤
    # ------------------------------------------------------------------

    def _should_process_event(self, raw: dict[str, Any]) -> bool:
        if not self.plugin or not self.plugin.config:
            return True

        config = cast(OneBotAdapterConfig, self.plugin.config)
        fc = config.features
        post_type = raw.get("post_type")

        # 提取 user_id
        user_id: str = ""
        if post_type == PostType.message:
            sender = raw.get("sender", {})
            user_id = str(sender.get("user_id", ""))
        elif post_type in (PostType.notice, PostType.request):
            user_id = str(raw.get("user_id", ""))

        # 全局封禁
        ban_list = [str(uid) for uid in fc.ban_user_id]
        if user_id and user_id in ban_list:
            logger.debug(f"用户 {user_id} 在全局封禁列表中，已过滤")
            return False

        # 群聊 / 私聊过滤
        if post_type == PostType.message:
            msg_type = raw.get("message_type", "")
            if msg_type == "group":
                return self._check_list(
                    str(raw.get("group_id", "")),
                    fc.group_list_type,
                    [str(g) for g in fc.group_list],
                )
            if msg_type == "private":
                return self._check_list(
                    user_id,
                    fc.private_list_type,
                    [str(u) for u in fc.private_list],
                )
        elif post_type == PostType.notice:
            group_id = raw.get("group_id")
            if group_id is not None:
                return self._check_list(
                    str(group_id),
                    fc.group_list_type,
                    [str(g) for g in fc.group_list],
                )

        return True

    @staticmethod
    def _check_list(target: str, mode: str, items: list[str]) -> bool:
        if not target or not items:
            return True
        if mode == "whitelist":
            return target in items
        # blacklist
        return target not in items

    # ------------------------------------------------------------------
    # 平台消息转换（OneBot → MessageEnvelope）
    # ------------------------------------------------------------------

    async def from_platform_message(self, raw: dict[str, Any]) -> MessageEnvelope | None:
        """将 OneBot 11 原始事件转换为 MessageEnvelope"""
        post_type = raw.get("post_type")

        # ---- API 响应（有 echo 字段）----
        if post_type is None and "echo" in raw:
            echo = raw.get("echo", "")
            future = self._response_pool.get(echo)
            if future and not future.done():
                future.set_result(raw)
            return None

        # ---- 黑白名单 ----
        if not self._should_process_event(raw):
            return None

        try:
            if post_type == PostType.message:
                return await self.message_handler.handle(raw)
            if post_type == PostType.notice:
                return await self.notice_handler.handle(raw)
            if post_type == PostType.request:
                return await self.request_handler.handle(raw)
            if post_type == PostType.meta_event:
                await self.meta_handler.handle(raw)
                return None  # 元事件不生成 Envelope
        except Exception:
            logger.exception(f"处理 OneBot 事件失败, post_type={post_type}")

        return None

    # ------------------------------------------------------------------
    # 平台消息发送（MessageEnvelope → OneBot）
    # ------------------------------------------------------------------

    async def _send_platform_message(self, envelope: MessageEnvelope) -> None:
        try:
            await self.send_handler.handle(envelope)
        except Exception:
            logger.exception("发送 OneBot 消息失败")

    # ------------------------------------------------------------------
    # OneBot API 调用（带响应池）
    # ------------------------------------------------------------------

    async def send_onebot_api(
        self,
        action: str,
        params: dict[str, Any],
        timeout: float = 30.0,
    ) -> dict[str, Any]:
        """发送 OneBot API 请求并等待响应"""
        if not self._ws:
            raise RuntimeError("WebSocket 连接未建立")

        echo = str(uuid.uuid4())
        future: asyncio.Future[dict[str, Any]] = asyncio.Future()
        self._response_pool[echo] = future

        request = orjson.dumps({"action": action, "params": params, "echo": echo}).decode()

        try:
            loop = asyncio.get_running_loop()
            started = loop.time()
            await asyncio.wait_for(self._ws.send(request), timeout=timeout)

            remaining = timeout - (loop.time() - started)
            if remaining <= 0:
                raise asyncio.TimeoutError()

            response = await asyncio.wait_for(future, timeout=remaining)
            return response
        except asyncio.TimeoutError:
            logger.error(f"API 请求超时: {action}")
            raise
        except Exception:
            logger.exception(f"API 请求失败: {action}")
            raise
        finally:
            self._response_pool.pop(echo, None)

    # ------------------------------------------------------------------
    # Bot 信息
    # ------------------------------------------------------------------

    async def get_bot_info(self) -> dict[str, Any]:
        if not self.plugin or not self.plugin.config:
            return {}
        config = cast(OneBotAdapterConfig, self.plugin.config)
        return {
            "bot_id": config.bot.qq_id,
            "bot_name": config.bot.qq_nickname,
            "platform": self.platform,
        }


# ======================================================================
# 插件注册
# ======================================================================


@register_plugin
class OneBotAdapterPlugin(BasePlugin):
    """OneBot 11 适配器插件"""

    plugin_name = "onebot_adapter"
    plugin_version = "1.0.0"
    plugin_author = "MoFox Team"
    plugin_description = "标准 OneBot 11 适配器（兼容 Napcat / SnowLuma 等所有实现）"
    configs = [OneBotAdapterConfig]

    def get_components(self) -> list[type[BaseAdapter]]:
        return [OneBotAdapter]
