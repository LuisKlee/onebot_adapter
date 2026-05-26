"""消息处理器 —— 将 OneBot 11 消息事件转换为 MessageEnvelope"""
from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

from mofox_wire import MessageBuilder, SegPayload
from mofox_wire.types import UserRole

from src.app.plugin_system.api.log_api import get_logger

from ..event_models import ACCEPT_FORMAT, PostType, SegmentType

if TYPE_CHECKING:
    from ...plugin import OneBotAdapter

logger = get_logger("onebot_adapter")


class MessageHandler:
    """处理 OneBot 11 消息事件（post_type=message）"""

    def __init__(self, adapter: "OneBotAdapter") -> None:
        self.adapter = adapter

    # ------------------------------------------------------------------
    # 主入口
    # ------------------------------------------------------------------

    async def handle(self, raw: dict[str, Any]):
        """将 OneBot 消息事件转换为 MessageEnvelope"""
        if raw.get("post_type") != PostType.message:
            return None

        message_type = raw.get("message_type", "")
        message_id = str(raw.get("message_id", ""))
        sender = raw.get("sender", {})

        # 角色映射
        role = sender.get("role", "")
        role_map = {"owner": UserRole.OWNER, "admin": UserRole.OPERATOR, "member": UserRole.MEMBER}
        mapped_role = role_map.get(role, UserRole.MEMBER)

        builder = (
            MessageBuilder()
            .direction("incoming")
            .message_id(message_id)
            .timestamp_ms(int(time.time() * 1000))
            .from_user(
                user_id=str(sender.get("user_id", "")),
                platform="qq",
                nickname=sender.get("nickname", ""),
                cardname=sender.get("card", ""),
                user_avatar=sender.get("avatar", ""),
                role=mapped_role,
            )
        )

        # 群消息
        if message_type == "group":
            group_id = raw.get("group_id")
            if group_id:
                builder.from_group(
                    group_id=str(group_id),
                    platform="qq",
                    name=sender.get("group_name", ""),
                )

        # 解析消息段
        segments: list[SegPayload] = []
        for seg in raw.get("message", []):
            parsed = self._parse_segment(seg)
            if parsed:
                segments.append(parsed)

        if not segments:
            segments = [{"type": "text", "data": "[空消息]"}]

        builder.message_segment(segments)

        return builder.build()

    # ------------------------------------------------------------------
    # 段解析
    # ------------------------------------------------------------------

    def _parse_segment(self, seg: dict[str, Any]) -> SegPayload | None:
        seg_type = seg.get("type", "")
        data = seg.get("data", {})

        if seg_type == SegmentType.text:
            text = data.get("text", "")
            return {"type": "text", "data": text} if text.strip() else None

        if seg_type == SegmentType.face:
            face_id = str(data.get("id", "0"))
            return {"type": "emoji", "data": face_id}

        if seg_type == SegmentType.image:
            url = data.get("url", "")
            file = data.get("file", "")
            if url:
                return {"type": "image", "data": url}
            if file:
                return {"type": "image", "data": file}
            return None

        if seg_type == SegmentType.record:
            file = data.get("file", "")
            url = data.get("url", "")
            return {"type": "voice", "data": url or file}

        if seg_type == SegmentType.video:
            url = data.get("url", "")
            file = data.get("file", "")
            return {"type": "videourl", "data": url or file}

        if seg_type == SegmentType.at:
            qq = str(data.get("qq", ""))
            return {"type": "at", "data": qq}

        if seg_type == SegmentType.reply:
            reply_id = str(data.get("id", ""))
            return {"type": "reply", "data": reply_id}

        if seg_type == SegmentType.forward:
            forward_id = data.get("id", "")
            return {"type": "forward", "data": forward_id}

        if seg_type == SegmentType.json:
            json_data = data.get("data", "")
            return {"type": "json", "data": json_data}

        if seg_type == SegmentType.share:
            share_url = data.get("url", "")
            title = data.get("title", "")
            return {"type": "text", "data": f"[分享] {title}: {share_url}"}

        if seg_type == SegmentType.location:
            lat = data.get("lat", "")
            lon = data.get("lon", "")
            title = data.get("title", "")
            return {"type": "text", "data": f"[位置] {title} ({lat}, {lon})"}

        if seg_type == SegmentType.poke:
            poke_type = data.get("type", "")
            poke_id = data.get("id", "")
            return {"type": "notify", "data": {"sub_type": "poke", "poke_type": poke_type, "poke_id": poke_id}}

        if seg_type == SegmentType.rps:
            return {"type": "text", "data": "[猜拳]"}

        if seg_type == SegmentType.dice:
            return {"type": "text", "data": "[骰子]"}

        if seg_type == SegmentType.shake:
            return {"type": "text", "data": "[窗口抖动]"}

        # 未知类型 -- 尝试作为文本兜底
        logger.debug(f"未知消息段类型: {seg_type}")
        return None
