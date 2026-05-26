"""发送处理器 —— 将 MessageEnvelope 转换为 OneBot 11 消息并发送"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from mofox_wire import MessageEnvelope, SegPayload

from src.app.plugin_system.api.log_api import get_logger

if TYPE_CHECKING:
    from ...plugin import OneBotAdapter

logger = get_logger("onebot_adapter")

# Neo-MoFox seg type → OneBot 11 segment type 映射
_SEG_TYPE_MAP: dict[str, str] = {
    "text": "text",
    "image": "image",
    "emoji": "face",
    "at": "at",
    "reply": "reply",
    "voice": "record",
    "videourl": "video",
    "music": "music",
    "file": "file",
}


class SendHandler:
    """负责将 MessageEnvelope 转换并通过 OneBot 11 API 发送"""

    def __init__(self, adapter: "OneBotAdapter") -> None:
        self.adapter = adapter

    # ------------------------------------------------------------------
    # 主入口
    # ------------------------------------------------------------------

    async def handle(self, envelope: MessageEnvelope) -> None:
        """核心调度：判断消息类型并分发"""
        message_info = envelope.get("message_info", {})
        message_segment = envelope.get("message_segment", {})

        # 多段消息
        if isinstance(message_segment, list):
            seg_data: SegPayload = {"type": "seglist", "data": message_segment}
        else:
            seg_data = message_segment

        seg_type = seg_data.get("type", "")

        # 命令类消息
        if seg_type == "command":
            return await self._handle_command(envelope)
        if seg_type == "adapter_command":
            return await self._handle_adapter_command(envelope)
        if seg_type == "adapter_response":
            logger.debug("adapter_response 跳过（由 Bot 端处理）")
            return

        # 普通消息
        return await self._send_normal(envelope)

    # ------------------------------------------------------------------
    # 普通消息
    # ------------------------------------------------------------------

    async def _send_normal(self, envelope: MessageEnvelope) -> None:
        message_info = envelope.get("message_info", {})
        message_segment = envelope.get("message_segment", {})

        if isinstance(message_segment, list):
            seg_data: SegPayload = {"type": "seglist", "data": message_segment}
        else:
            seg_data = message_segment

        # 转换为 OneBot 11 segment 数组
        onebot_message = await self._convert_to_onebot(seg_data)

        if not onebot_message:
            logger.warning("消息转换结果为空，跳过发送")
            return

        # reply 段始终在最前面
        onebot_message.sort(key=lambda s: 0 if s.get("type") == "reply" else 1)

        group_info = message_info.get("group_info", {})
        user_info = message_info.get("user_info", {})

        if group_info and group_info.get("group_id"):
            await self.adapter.api.send_group_msg(
                group_id=int(group_info["group_id"]),
                message=onebot_message,
            )
        elif user_info and user_info.get("user_id"):
            await self.adapter.api.send_private_msg(
                user_id=int(user_info["user_id"]),
                message=onebot_message,
            )
        else:
            logger.error("消息无有效的目标（群/用户）")

    # ------------------------------------------------------------------
    # 段转换
    # ------------------------------------------------------------------

    async def _convert_to_onebot(self, seg: SegPayload) -> list[dict[str, Any]]:
        """递归将 Neo-MoFox SegPayload 转换为 OneBot 11 消息段数组"""
        seg_type = seg.get("type", "")
        data = seg.get("data", {})

        # seglist → 递归展开
        if seg_type == "seglist":
            result: list[dict[str, Any]] = []
            for sub in (data if isinstance(data, list) else [data]):
                if isinstance(sub, dict):
                    result.extend(await self._convert_to_onebot(sub))
            return result

        # 直接映射
        ob_type = _SEG_TYPE_MAP.get(seg_type)
        if ob_type:
            seg_data = self._map_seg_data(seg_type, data)
            return [{"type": ob_type, "data": seg_data}]

        # 特殊类型
        if seg_type == "notify":
            return []

        logger.debug(f"未映射的消息段类型: {seg_type}")
        return []

    def _map_seg_data(self, seg_type: str, data: Any) -> dict[str, Any]:
        """将数据映射为 OneBot segment data"""
        if seg_type == "text":
            return {"text": str(data)}
        if seg_type == "image":
            img = str(data)
            return {"file": img} if img.startswith(("http", "base64", "file")) else {"file": img}
        if seg_type == "emoji":
            return {"id": str(data)}
        if seg_type == "at":
            return {"qq": str(data)}
        if seg_type == "reply":
            return {"id": str(data)}
        if seg_type == "voice":
            return {"file": str(data)}
        if seg_type == "videourl":
            return {"file": str(data)}
        return {"data": str(data)}

    # ------------------------------------------------------------------
    # 命令处理
    # ------------------------------------------------------------------

    async def _handle_command(self, envelope: MessageEnvelope) -> None:
        message_info = envelope.get("message_info", {})
        segment = envelope.get("message_segment", {})
        data = segment.get("data", {})

        if not isinstance(data, dict):
            logger.error("命令数据格式错误")
            return

        command_name = data.get("name", "")
        args = data.get("args", {})
        group_info = message_info.get("group_info", {})

        # --- 禁言 ---
        if command_name == "set_group_ban":
            await self.adapter.api.set_group_ban(
                group_id=int(group_info["group_id"]),
                user_id=int(args["user_id"]),
                duration=int(args.get("duration", 1800)),
            )
        # --- 全员禁言 ---
        elif command_name == "set_group_whole_ban":
            await self.adapter.api.set_group_whole_ban(
                group_id=int(group_info["group_id"]),
                enable=bool(args.get("enable", True)),
            )
        # --- 踢人 ---
        elif command_name == "set_group_kick":
            await self.adapter.api.set_group_kick(
                group_id=int(group_info["group_id"]),
                user_id=int(args["user_id"]),
                reject_add_request=bool(args.get("reject_add_request", False)),
            )
        # --- 撤回 ---
        elif command_name == "delete_msg":
            await self.adapter.api.delete_msg(message_id=int(args["message_id"]))
        # --- 点赞 ---
        elif command_name == "send_like":
            await self.adapter.api.send_like(
                user_id=int(args["user_id"]),
                times=int(args.get("times", 1)),
            )
        # --- 设置管理员 ---
        elif command_name == "set_group_admin":
            await self.adapter.api.set_group_admin(
                group_id=int(group_info["group_id"]),
                user_id=int(args["user_id"]),
                enable=bool(args.get("enable", True)),
            )
        # --- 设置群名片 ---
        elif command_name == "set_group_card":
            await self.adapter.api.set_group_card(
                group_id=int(group_info["group_id"]),
                user_id=int(args["user_id"]),
                card=str(args.get("card", "")),
            )
        # --- 退出群 ---
        elif command_name == "set_group_leave":
            await self.adapter.api.set_group_leave(
                group_id=int(group_info["group_id"]),
                is_dismiss=bool(args.get("is_dismiss", False)),
            )
        else:
            logger.warning(f"未知命令: {command_name}")

    async def _handle_adapter_command(self, envelope: MessageEnvelope) -> None:
        """处理适配器级命令（如审批请求等）"""
        segment = envelope.get("message_segment", {})
        data = segment.get("data", {})
        if not isinstance(data, dict):
            return

        command = data.get("command", "")

        if command == "set_friend_add_request":
            await self.adapter.api.set_friend_add_request(
                flag=str(data.get("flag", "")),
                approve=bool(data.get("approve", True)),
                remark=str(data.get("remark", "")),
            )
        elif command == "set_group_add_request":
            await self.adapter.api.set_group_add_request(
                flag=str(data.get("flag", "")),
                sub_type=str(data.get("sub_type", "add")),
                approve=bool(data.get("approve", True)),
                reason=str(data.get("reason", "")),
            )
        else:
            logger.warning(f"未知适配器命令: {command}")
