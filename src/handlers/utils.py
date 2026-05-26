"""OneBot 适配器工具函数 —— 带缓存的 API 查询辅助"""
from __future__ import annotations

import time
import weakref
from typing import TYPE_CHECKING, Any

from src.app.plugin_system.api.log_api import get_logger

if TYPE_CHECKING:
    from ...plugin import OneBotAdapter

logger = get_logger("onebot_adapter")

# 缓存 TTL（秒）
GROUP_INFO_TTL = 300
MEMBER_INFO_TTL = 180
STRANGER_INFO_TTL = 300
SELF_INFO_TTL = 300

_cache: dict[str, dict[str, dict[str, Any]]] = {
    "group_info": {},
    "member_info": {},
    "stranger_info": {},
    "self_info": {},
}

_adapter_ref: weakref.ReferenceType["OneBotAdapter"] | None = None


def register_adapter(adapter: "OneBotAdapter") -> None:
    global _adapter_ref
    _adapter_ref = weakref.ref(adapter)
    logger.debug("OneBot adapter registered in utils")


def _get_adapter() -> "OneBotAdapter":
    if _adapter_ref is None:
        raise RuntimeError("OneBotAdapter 未注册")
    adapter = _adapter_ref()
    if adapter is None:
        raise RuntimeError("OneBotAdapter 已释放")
    return adapter


def _cache_key(*parts: Any) -> str:
    return ":".join(str(p) for p in parts)


def _get_cached(section: str, key: str, ttl: int) -> Any | None:
    entry = _cache.get(section, {}).get(key)
    if not entry:
        return None
    if time.time() - entry.get("ts", 0) <= ttl:
        return entry.get("data")
    _cache.get(section, {}).pop(key, None)
    return None


def _set_cached(section: str, key: str, data: Any) -> None:
    _cache.setdefault(section, {})[key] = {"data": data, "ts": time.time()}


# ------------------------------------------------------------------
# 公共查询接口
# ------------------------------------------------------------------


async def get_login_info(*, use_cache: bool = True) -> dict[str, Any] | None:
    """获取当前 Bot 登录信息"""
    if use_cache:
        cached = _get_cached("self_info", "self", SELF_INFO_TTL)
        if cached is not None:
            return cached
    resp = await _get_adapter().api.get_login_info()
    data = resp.get("data")
    if data and use_cache:
        _set_cached("self_info", "self", data)
    return data


async def get_group_info(group_id: int, *, use_cache: bool = True) -> dict[str, Any] | None:
    """获取群信息"""
    key = str(group_id)
    if use_cache:
        cached = _get_cached("group_info", key, GROUP_INFO_TTL)
        if cached is not None:
            return cached
    resp = await _get_adapter().api.get_group_info(group_id)
    data = resp.get("data")
    if data and use_cache:
        _set_cached("group_info", key, data)
    return data


async def get_group_member_info(
    group_id: int, user_id: int, *, use_cache: bool = True
) -> dict[str, Any] | None:
    """获取群成员信息"""
    key = _cache_key(group_id, user_id)
    if use_cache:
        cached = _get_cached("member_info", key, MEMBER_INFO_TTL)
        if cached is not None:
            return cached
    resp = await _get_adapter().api.get_group_member_info(group_id, user_id)
    data = resp.get("data")
    if data and use_cache:
        _set_cached("member_info", key, data)
    return data


async def get_stranger_info(user_id: int, *, use_cache: bool = True) -> dict[str, Any] | None:
    """获取陌生人信息"""
    key = str(user_id)
    if use_cache:
        cached = _get_cached("stranger_info", key, STRANGER_INFO_TTL)
        if cached is not None:
            return cached
    resp = await _get_adapter().api.get_stranger_info(user_id)
    data = resp.get("data")
    if data and use_cache:
        _set_cached("stranger_info", key, data)
    return data


async def get_message_detail(message_id: int) -> dict[str, Any] | None:
    """获取消息详情"""
    resp = await _get_adapter().api.get_msg(message_id)
    return resp.get("data") if resp else None


async def get_forward_message(message_id: str) -> dict[str, Any] | None:
    """获取合并转发消息"""
    resp = await _get_adapter().api.get_forward_msg(message_id)
    data = resp.get("data") if resp else None
    return data.get("messages") if data else None
