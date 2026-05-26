"""请求事件处理器 —— 将 OneBot 11 请求事件转换为 MessageEnvelope"""
from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

from mofox_wire import MessageBuilder, SegPayload

from src.app.plugin_system.api.log_api import get_logger

from ..event_models import PostType, RequestType

if TYPE_CHECKING:
    from ...plugin import OneBotAdapter

logger = get_logger("onebot_adapter")


class RequestHandler:
    """处理 OneBot 11 请求事件（post_type=request）—— 加好友 / 加群"""

    def __init__(self, adapter: "OneBotAdapter") -> None:
        self.adapter = adapter

    async def handle(self, raw: dict[str, Any]):
        if raw.get("post_type") != PostType.request:
            return None

        request_type = raw.get("request_type", "")
        if request_type == RequestType.friend:
            return self._handle_friend(raw)
        if request_type == RequestType.group:
            return self._handle_group(raw)

        logger.warning(f"未支持的请求类型: {request_type}")
        return None

    def _handle_friend(self, raw: dict[str, Any]):
        user_id = raw.get("user_id", "")
        comment = raw.get("comment", "")
        flag = raw.get("flag", "")

        builder = (
            MessageBuilder()
            .direction("incoming")
            .message_id(f"friend_request_{flag}")
            .timestamp_ms(int(time.time() * 1000))
            .from_user(user_id=str(user_id), platform="qq")
        )
        seg: SegPayload = {
            "type": "notify",
            "data": {
                "sub_type": "friend_request",
                "comment": comment,
                "flag": flag,
            },
        }
        builder.message_segment([seg])
        return builder.build()

    def _handle_group(self, raw: dict[str, Any]):
        user_id = raw.get("user_id", "")
        group_id = raw.get("group_id", "")
        sub_type = raw.get("sub_type", "")
        comment = raw.get("comment", "")
        flag = raw.get("flag", "")

        builder = (
            MessageBuilder()
            .direction("incoming")
            .message_id(f"group_request_{flag}")
            .timestamp_ms(int(time.time() * 1000))
            .from_user(user_id=str(user_id), platform="qq")
            .from_group(group_id=str(group_id), platform="qq")
        )
        seg: SegPayload = {
            "type": "notify",
            "data": {
                "sub_type": "group_request",
                "request_sub_type": sub_type,
                "comment": comment,
                "flag": flag,
            },
        }
        builder.message_segment([seg])
        return builder.build()
