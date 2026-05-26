"""通知事件处理器 —— 将 OneBot 11 通知事件转换为 MessageEnvelope"""
from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

from mofox_wire import MessageBuilder, SegPayload, UserInfoPayload

from src.app.plugin_system.api.log_api import get_logger

from ..event_models import NoticeType, PostType

if TYPE_CHECKING:
    from ...plugin import OneBotAdapter

logger = get_logger("onebot_adapter")


class NoticeHandler:
    """处理 OneBot 11 通知事件（post_type=notice）"""

    def __init__(self, adapter: "OneBotAdapter") -> None:
        self.adapter = adapter

    async def handle(self, raw: dict[str, Any]):
        if raw.get("post_type") != PostType.notice:
            return None

        notice_type = raw.get("notice_type", "")
        handler = getattr(self, f"_handle_{notice_type}", None)
        if handler is None:
            logger.warning(f"未支持的通知类型: {notice_type}")
            return None
        return await handler(raw)

    # ------------------------------------------------------------------
    # group_upload
    # ------------------------------------------------------------------

    async def _handle_group_upload(self, raw: dict[str, Any]):
        group_id = raw.get("group_id")
        user_id = raw.get("user_id")
        file_info = raw.get("file", {})
        file_name = file_info.get("name", "未知文件")
        file_size = file_info.get("size", 0)

        builder = self._base_builder(raw, str(user_id))
        if group_id:
            builder.from_group(group_id=str(group_id), platform="qq")
        seg: SegPayload = {
            "type": "notify",
            "data": {
                "sub_type": "group_upload",
                "file_name": file_name,
                "file_size": file_size,
            },
        }
        builder.message_segment([seg])
        return builder.build()

    # ------------------------------------------------------------------
    # group_admin
    # ------------------------------------------------------------------

    async def _handle_group_admin(self, raw: dict[str, Any]):
        group_id = raw.get("group_id")
        user_id = raw.get("user_id")
        sub_type = raw.get("sub_type", "")
        action = "设置" if sub_type == NoticeType.GroupAdmin.set_ else "取消"

        builder = self._base_builder(raw, str(user_id))
        if group_id:
            builder.from_group(group_id=str(group_id), platform="qq")
        seg: SegPayload = {"type": "notify", "data": {"sub_type": "group_admin", "action": action}}
        builder.message_segment([seg])
        return builder.build()

    # ------------------------------------------------------------------
    # group_decrease (leave / kick)
    # ------------------------------------------------------------------

    async def _handle_group_decrease(self, raw: dict[str, Any]):
        group_id = raw.get("group_id")
        user_id = raw.get("user_id")
        operator_id = raw.get("operator_id", user_id)
        sub_type = raw.get("sub_type", "")

        builder = self._base_builder(raw, str(user_id))
        if group_id:
            builder.from_group(group_id=str(group_id), platform="qq")
        seg: SegPayload = {
            "type": "notify",
            "data": {
                "sub_type": f"group_{sub_type}",
                "operator_id": str(operator_id),
            },
        }
        builder.message_segment([seg])
        return builder.build()

    # ------------------------------------------------------------------
    # group_increase (approve / invite)
    # ------------------------------------------------------------------

    async def _handle_group_increase(self, raw: dict[str, Any]):
        group_id = raw.get("group_id")
        user_id = raw.get("user_id")
        operator_id = raw.get("operator_id", user_id)
        sub_type = raw.get("sub_type", "")

        builder = self._base_builder(raw, str(user_id))
        if group_id:
            builder.from_group(group_id=str(group_id), platform="qq")
        seg: SegPayload = {
            "type": "notify",
            "data": {
                "sub_type": f"group_{sub_type}",
                "operator_id": str(operator_id),
            },
        }
        builder.message_segment([seg])
        return builder.build()

    # ------------------------------------------------------------------
    # group_ban
    # ------------------------------------------------------------------

    async def _handle_group_ban(self, raw: dict[str, Any]):
        group_id = raw.get("group_id")
        user_id = raw.get("user_id", 0)
        operator_id = raw.get("operator_id")
        duration = raw.get("duration", 0)
        sub_type = raw.get("sub_type", "")

        builder = self._base_builder(raw, str(operator_id))
        if group_id:
            builder.from_group(group_id=str(group_id), platform="qq")

        inner_sub_type = "whole_ban" if user_id == 0 else ("ban" if sub_type == "ban" else "lift_ban")
        seg: SegPayload = {
            "type": "notify",
            "data": {
                "sub_type": inner_sub_type,
                "duration": duration,
                "target_user_id": str(user_id),
            },
        }
        builder.message_segment([seg])
        return builder.build()

    # ------------------------------------------------------------------
    # friend_add
    # ------------------------------------------------------------------

    async def _handle_friend_add(self, raw: dict[str, Any]):
        user_id = raw.get("user_id")
        builder = self._base_builder(raw, str(user_id))
        seg: SegPayload = {"type": "notify", "data": {"sub_type": "friend_add"}}
        builder.message_segment([seg])
        return builder.build()

    # ------------------------------------------------------------------
    # group_recall / friend_recall
    # ------------------------------------------------------------------

    async def _handle_group_recall(self, raw: dict[str, Any]):
        return await self._handle_recall(raw, "group_recall")

    async def _handle_friend_recall(self, raw: dict[str, Any]):
        return await self._handle_recall(raw, "friend_recall")

    async def _handle_recall(self, raw: dict[str, Any], sub_type: str):
        user_id = raw.get("user_id") or raw.get("operator_id", "")
        message_id = raw.get("message_id", "")
        group_id = raw.get("group_id")
        builder = self._base_builder(raw, str(user_id))
        if group_id:
            builder.from_group(group_id=str(group_id), platform="qq")
        seg: SegPayload = {
            "type": "notify",
            "data": {"sub_type": sub_type, "message_id": str(message_id)},
        }
        builder.message_segment([seg])
        return builder.build()

    # ------------------------------------------------------------------
    # notify (poke / lucky_king / honor)
    # ------------------------------------------------------------------

    async def _handle_notify(self, raw: dict[str, Any]):
        sub_type = raw.get("sub_type", "")
        if sub_type == NoticeType.Notify.poke:
            return await self._handle_poke(raw)
        if sub_type == NoticeType.Notify.lucky_king:
            return await self._handle_lucky_king(raw)
        if sub_type == NoticeType.Notify.honor:
            return await self._handle_honor(raw)
        logger.warning(f"未支持的 notify 子类型: {sub_type}")
        return None

    async def _handle_poke(self, raw: dict[str, Any]):
        user_id = raw.get("user_id")
        target_id = raw.get("target_id")
        group_id = raw.get("group_id")
        builder = self._base_builder(raw, str(user_id))
        if group_id:
            builder.from_group(group_id=str(group_id), platform="qq")
        seg: SegPayload = {
            "type": "notify",
            "data": {"sub_type": "poke", "target_id": str(target_id)},
        }
        builder.message_segment([seg])
        return builder.build()

    async def _handle_lucky_king(self, raw: dict[str, Any]):
        user_id = raw.get("user_id")
        group_id = raw.get("group_id")
        builder = self._base_builder(raw, str(user_id))
        if group_id:
            builder.from_group(group_id=str(group_id), platform="qq")
        seg: SegPayload = {"type": "notify", "data": {"sub_type": "lucky_king"}}
        builder.message_segment([seg])
        return builder.build()

    async def _handle_honor(self, raw: dict[str, Any]):
        user_id = raw.get("user_id")
        group_id = raw.get("group_id")
        honor_type = raw.get("honor_type", "")
        builder = self._base_builder(raw, str(user_id))
        if group_id:
            builder.from_group(group_id=str(group_id), platform="qq")
        seg: SegPayload = {"type": "notify", "data": {"sub_type": "honor", "honor_type": honor_type}}
        builder.message_segment([seg])
        return builder.build()

    # ------------------------------------------------------------------
    # group_card
    # ------------------------------------------------------------------

    async def _handle_group_card(self, raw: dict[str, Any]):
        user_id = raw.get("user_id")
        group_id = raw.get("group_id")
        card_new = raw.get("card_new", "")
        card_old = raw.get("card_old", "")
        builder = self._base_builder(raw, str(user_id))
        if group_id:
            builder.from_group(group_id=str(group_id), platform="qq")
        seg: SegPayload = {
            "type": "notify",
            "data": {"sub_type": "group_card", "card_old": card_old, "card_new": card_new},
        }
        builder.message_segment([seg])
        return builder.build()

    # ------------------------------------------------------------------
    # offline_file
    # ------------------------------------------------------------------

    async def _handle_offline_file(self, raw: dict[str, Any]):
        user_id = raw.get("user_id")
        file_info = raw.get("file", {})
        builder = self._base_builder(raw, str(user_id))
        seg: SegPayload = {
            "type": "notify",
            "data": {
                "sub_type": "offline_file",
                "file_name": file_info.get("name", ""),
                "file_size": file_info.get("size", 0),
            },
        }
        builder.message_segment([seg])
        return builder.build()

    # ------------------------------------------------------------------
    # client_status
    # ------------------------------------------------------------------

    async def _handle_client_status(self, raw: dict[str, Any]):
        user_id = raw.get("user_id")
        client_info = raw.get("client", {})
        online = raw.get("online", False)
        builder = self._base_builder(raw, str(user_id))
        seg: SegPayload = {
            "type": "notify",
            "data": {
                "sub_type": "client_status",
                "online": online,
                "client": client_info,
            },
        }
        builder.message_segment([seg])
        return builder.build()

    # ------------------------------------------------------------------
    # essence
    # ------------------------------------------------------------------

    async def _handle_essence(self, raw: dict[str, Any]):
        group_id = raw.get("group_id")
        sender_id = raw.get("sender_id", "")
        operator_id = raw.get("operator_id", "")
        message_id = raw.get("message_id", "")
        sub_type = raw.get("sub_type", "")
        builder = self._base_builder(raw, str(sender_id))
        if group_id:
            builder.from_group(group_id=str(group_id), platform="qq")
        seg: SegPayload = {
            "type": "notify",
            "data": {
                "sub_type": f"essence_{sub_type}",
                "message_id": str(message_id),
                "operator_id": str(operator_id),
            },
        }
        builder.message_segment([seg])
        return builder.build()

    # ------------------------------------------------------------------
    # helper
    # ------------------------------------------------------------------

    def _base_builder(self, raw: dict[str, Any], user_id: str) -> MessageBuilder:
        return (
            MessageBuilder()
            .direction("incoming")
            .message_id(str(raw.get("message_id", "")))
            .timestamp_ms(int(time.time() * 1000))
            .from_user(user_id=user_id, platform="qq")
        )
