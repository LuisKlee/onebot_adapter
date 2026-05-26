"""OneBot 11 标准事件模型定义

完整覆盖 OneBot 11 协议的所有事件类型、消息段类型和子类型。
参考: https://github.com/botuniverse/onebot-11/blob/master/event/
"""
from __future__ import annotations

# ============================================================================
# Post 类型（顶层事件分类）
# ============================================================================


class PostType:
    """OneBot 11 上报的 post_type 字段"""
    message: str = "message"
    notice: str = "notice"
    request: str = "request"
    meta_event: str = "meta_event"


# ============================================================================
# 消息事件 (post_type=message)
# ============================================================================


class MessageType:
    """消息类型 (message_type)"""
    private: str = "private"
    group: str = "group"


class MessageSubType:
    """消息子类型 (sub_type)"""

    class Private:
        friend: str = "friend"
        group: str = "group"
        group_self: str = "group_self"
        other: str = "other"

    class Group:
        normal: str = "normal"
        anonymous: str = "anonymous"
        notice: str = "notice"


# ============================================================================
# 消息段类型 (CQ 码 / message array segment type)
# ============================================================================


class SegmentType:
    """OneBot 11 消息段 (segment) 类型"""
    text: str = "text"
    face: str = "face"
    image: str = "image"
    record: str = "record"
    video: str = "video"
    at: str = "at"
    rps: str = "rps"
    dice: str = "dice"
    shake: str = "shake"
    poke: str = "poke"
    anonymous: str = "anonymous"
    share: str = "share"
    contact: str = "contact"
    location: str = "location"
    music: str = "music"
    reply: str = "reply"
    forward: str = "forward"
    node: str = "node"
    xml: str = "xml"
    json: str = "json"


# ============================================================================
# 通知事件 (post_type=notice)
# ============================================================================


class NoticeType:
    """通知类型 (notice_type)"""
    group_upload: str = "group_upload"
    group_admin: str = "group_admin"
    group_decrease: str = "group_decrease"
    group_increase: str = "group_increase"
    group_ban: str = "group_ban"
    friend_add: str = "friend_add"
    group_recall: str = "group_recall"
    friend_recall: str = "friend_recall"
    notify: str = "notify"
    group_card: str = "group_card"
    offline_file: str = "offline_file"
    client_status: str = "client_status"
    essence: str = "essence"

    class Notify:
        """notify 子类型"""
        poke: str = "poke"
        lucky_king: str = "lucky_king"
        honor: str = "honor"

    class GroupAdmin:
        set_: str = "set"
        unset: str = "unset"

    class GroupDecrease:
        leave: str = "leave"
        kick: str = "kick"
        kick_me: str = "kick_me"

    class GroupIncrease:
        approve: str = "approve"
        invite: str = "invite"


# ============================================================================
# 请求事件 (post_type=request)
# ============================================================================


class RequestType:
    """请求类型 (request_type)"""
    friend: str = "friend"
    group: str = "group"


# ============================================================================
# 元事件 (post_type=meta_event)
# ============================================================================


class MetaEventType:
    """元事件类型 (meta_event_type)"""
    lifecycle: str = "lifecycle"
    heartbeat: str = "heartbeat"

    class Lifecycle:
        enable: str = "enable"
        disable: str = "disable"
        connect: str = "connect"


# ============================================================================
# 内部消息格式（Neo-MoFox 可识别的格式，与 OneBot segment 的映射）
# ============================================================================

# Neo-MoFox 框架接受的消息格式
ACCEPT_FORMAT: list[str] = [
    "text",
    "image",
    "emoji",
    "reply",
    "voice",
    "command",
    "voiceurl",
    "music",
    "videourl",
    "file",
    "notify",
]

PLUGIN_NAME: str = "onebot_adapter"

__all__ = [
    "ACCEPT_FORMAT",
    "PLUGIN_NAME",
    "MessageSubType",
    "MessageType",
    "MetaEventType",
    "NoticeType",
    "PostType",
    "RequestType",
    "SegmentType",
]
