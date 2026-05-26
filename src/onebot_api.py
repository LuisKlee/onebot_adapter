"""OneBot 11 完整标准 API 客户端

覆盖 OneBot 11 协议全部 36 个标准 API。
每个方法返回底层 API 的原始响应 dict，不做二次封装。

参考: https://github.com/botuniverse/onebot-11/blob/master/api/public.md
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ..plugin import OneBotAdapter


class OneBotAPI:
    """OneBot 11 标准 API 客户端

    所有方法均为 async，通过 adapter.send_onebot_api() 发送请求。
    """

    def __init__(self, adapter: "OneBotAdapter") -> None:
        self._adapter = adapter

    # ------------------------------------------------------------------
    # 消息发送
    # ------------------------------------------------------------------

    async def send_private_msg(
        self,
        user_id: int,
        message: list[dict[str, Any]] | str,
        *,
        group_id: int | None = None,
        auto_escape: bool = False,
        timeout: float = 30.0,
    ) -> dict[str, Any]:
        """发送私聊消息"""
        params: dict[str, Any] = {
            "user_id": user_id,
            "message": message,
            "auto_escape": auto_escape,
        }
        if group_id is not None:
            params["group_id"] = group_id
        return await self._call("send_private_msg", params, timeout)

    async def send_group_msg(
        self,
        group_id: int,
        message: list[dict[str, Any]] | str,
        *,
        auto_escape: bool = False,
        timeout: float = 30.0,
    ) -> dict[str, Any]:
        """发送群聊消息"""
        return await self._call(
            "send_group_msg",
            {"group_id": group_id, "message": message, "auto_escape": auto_escape},
            timeout,
        )

    async def send_msg(
        self,
        *,
        message_type: str,
        user_id: int | None = None,
        group_id: int | None = None,
        message: list[dict[str, Any]] | str,
        auto_escape: bool = False,
        timeout: float = 30.0,
    ) -> dict[str, Any]:
        """发送消息（统一接口）"""
        params: dict[str, Any] = {
            "message_type": message_type,
            "message": message,
            "auto_escape": auto_escape,
        }
        if user_id is not None:
            params["user_id"] = user_id
        if group_id is not None:
            params["group_id"] = group_id
        return await self._call("send_msg", params, timeout)

    async def delete_msg(self, message_id: int, *, timeout: float = 10.0) -> dict[str, Any]:
        """撤回消息"""
        return await self._call("delete_msg", {"message_id": message_id}, timeout)

    # ------------------------------------------------------------------
    # 消息获取
    # ------------------------------------------------------------------

    async def get_msg(self, message_id: int, *, timeout: float = 10.0) -> dict[str, Any]:
        """获取消息"""
        return await self._call("get_msg", {"message_id": message_id}, timeout)

    async def get_forward_msg(self, message_id: str, *, timeout: float = 10.0) -> dict[str, Any]:
        """获取合并转发消息"""
        return await self._call("get_forward_msg", {"message_id": message_id}, timeout)

    # ------------------------------------------------------------------
    # 赞
    # ------------------------------------------------------------------

    async def send_like(self, user_id: int, times: int = 1, *, timeout: float = 10.0) -> dict[str, Any]:
        """发送好友赞"""
        return await self._call("send_like", {"user_id": user_id, "times": times}, timeout)

    # ------------------------------------------------------------------
    # 群管理
    # ------------------------------------------------------------------

    async def set_group_kick(
        self,
        group_id: int,
        user_id: int,
        *,
        reject_add_request: bool = False,
        timeout: float = 10.0,
    ) -> dict[str, Any]:
        """群组踢人"""
        return await self._call(
            "set_group_kick",
            {"group_id": group_id, "user_id": user_id, "reject_add_request": reject_add_request},
            timeout,
        )

    async def set_group_ban(
        self,
        group_id: int,
        user_id: int,
        duration: int = 1800,
        *,
        timeout: float = 10.0,
    ) -> dict[str, Any]:
        """群组单人禁言（duration=0 表示解禁）"""
        return await self._call(
            "set_group_ban",
            {"group_id": group_id, "user_id": user_id, "duration": duration},
            timeout,
        )

    async def set_group_whole_ban(
        self,
        group_id: int,
        *,
        enable: bool = True,
        timeout: float = 10.0,
    ) -> dict[str, Any]:
        """群组全员禁言"""
        return await self._call(
            "set_group_whole_ban",
            {"group_id": group_id, "enable": enable},
            timeout,
        )

    async def set_group_admin(
        self,
        group_id: int,
        user_id: int,
        *,
        enable: bool = True,
        timeout: float = 10.0,
    ) -> dict[str, Any]:
        """设置群管理员"""
        return await self._call(
            "set_group_admin",
            {"group_id": group_id, "user_id": user_id, "enable": enable},
            timeout,
        )

    async def set_group_card(
        self,
        group_id: int,
        user_id: int,
        *,
        card: str = "",
        timeout: float = 10.0,
    ) -> dict[str, Any]:
        """设置群名片（群昵称）"""
        return await self._call(
            "set_group_card",
            {"group_id": group_id, "user_id": user_id, "card": card},
            timeout,
        )

    async def set_group_name(
        self,
        group_id: int,
        group_name: str,
        *,
        timeout: float = 10.0,
    ) -> dict[str, Any]:
        """设置群名称"""
        return await self._call(
            "set_group_name",
            {"group_id": group_id, "group_name": group_name},
            timeout,
        )

    async def set_group_leave(
        self,
        group_id: int,
        *,
        is_dismiss: bool = False,
        timeout: float = 10.0,
    ) -> dict[str, Any]:
        """退出群聊 / 解散群"""
        return await self._call(
            "set_group_leave",
            {"group_id": group_id, "is_dismiss": is_dismiss},
            timeout,
        )

    async def set_group_special_title(
        self,
        group_id: int,
        user_id: int,
        *,
        special_title: str = "",
        timeout: float = 10.0,
    ) -> dict[str, Any]:
        """设置群专属头衔（需群主权限）"""
        return await self._call(
            "set_group_special_title",
            {"group_id": group_id, "user_id": user_id, "special_title": special_title},
            timeout,
        )

    # ------------------------------------------------------------------
    # 请求处理
    # ------------------------------------------------------------------

    async def set_friend_add_request(
        self,
        flag: str,
        *,
        approve: bool = True,
        remark: str = "",
        timeout: float = 10.0,
    ) -> dict[str, Any]:
        """处理加好友请求"""
        return await self._call(
            "set_friend_add_request",
            {"flag": flag, "approve": approve, "remark": remark},
            timeout,
        )

    async def set_group_add_request(
        self,
        flag: str,
        sub_type: str,
        *,
        approve: bool = True,
        reason: str = "",
        timeout: float = 10.0,
    ) -> dict[str, Any]:
        """处理加群请求／邀请"""
        return await self._call(
            "set_group_add_request",
            {"flag": flag, "sub_type": sub_type, "approve": approve, "reason": reason},
            timeout,
        )

    # ------------------------------------------------------------------
    # 信息获取
    # ------------------------------------------------------------------

    async def get_login_info(self, *, timeout: float = 10.0) -> dict[str, Any]:
        """获取登录号信息"""
        return await self._call("get_login_info", {}, timeout)

    async def get_stranger_info(
        self,
        user_id: int,
        *,
        no_cache: bool = False,
        timeout: float = 10.0,
    ) -> dict[str, Any]:
        """获取陌生人信息"""
        return await self._call(
            "get_stranger_info",
            {"user_id": user_id, "no_cache": no_cache},
            timeout,
        )

    async def get_friend_list(self, *, timeout: float = 10.0) -> dict[str, Any]:
        """获取好友列表"""
        return await self._call("get_friend_list", {}, timeout)

    async def get_group_info(
        self,
        group_id: int,
        *,
        no_cache: bool = False,
        timeout: float = 10.0,
    ) -> dict[str, Any]:
        """获取群信息"""
        return await self._call(
            "get_group_info",
            {"group_id": group_id, "no_cache": no_cache},
            timeout,
        )

    async def get_group_list(self, *, timeout: float = 10.0) -> dict[str, Any]:
        """获取群列表"""
        return await self._call("get_group_list", {}, timeout)

    async def get_group_member_info(
        self,
        group_id: int,
        user_id: int,
        *,
        no_cache: bool = False,
        timeout: float = 10.0,
    ) -> dict[str, Any]:
        """获取群成员信息"""
        return await self._call(
            "get_group_member_info",
            {"group_id": group_id, "user_id": user_id, "no_cache": no_cache},
            timeout,
        )

    async def get_group_member_list(
        self,
        group_id: int,
        *,
        no_cache: bool = False,
        timeout: float = 30.0,
    ) -> dict[str, Any]:
        """获取群成员列表"""
        return await self._call(
            "get_group_member_list",
            {"group_id": group_id, "no_cache": no_cache},
            timeout,
        )

    async def get_group_honor_info(
        self,
        group_id: int,
        *,
        type_: str = "all",
        timeout: float = 10.0,
    ) -> dict[str, Any]:
        """获取群荣誉信息"""
        return await self._call(
            "get_group_honor_info",
            {"group_id": group_id, "type": type_},
            timeout,
        )

    # ------------------------------------------------------------------
    # 媒体 / 文件
    # ------------------------------------------------------------------

    async def get_record(
        self,
        file: str,
        out_format: str = "mp3",
        *,
        timeout: float = 30.0,
    ) -> dict[str, Any]:
        """获取语音（record 文件）"""
        return await self._call(
            "get_record",
            {"file": file, "out_format": out_format},
            timeout,
        )

    async def get_image(
        self,
        file: str,
        *,
        timeout: float = 30.0,
    ) -> dict[str, Any]:
        """获取图片"""
        return await self._call("get_image", {"file": file}, timeout)

    # ------------------------------------------------------------------
    # 状态 / 能力检查
    # ------------------------------------------------------------------

    async def can_send_image(self, *, timeout: float = 10.0) -> dict[str, Any]:
        """检查是否可以发送图片"""
        return await self._call("can_send_image", {}, timeout)

    async def can_send_record(self, *, timeout: float = 10.0) -> dict[str, Any]:
        """检查是否可以发送语音"""
        return await self._call("can_send_record", {}, timeout)

    async def get_status(self, *, timeout: float = 10.0) -> dict[str, Any]:
        """获取插件运行状态"""
        return await self._call("get_status", {}, timeout)

    async def get_version_info(self, *, timeout: float = 10.0) -> dict[str, Any]:
        """获取版本信息"""
        return await self._call("get_version_info", {}, timeout)

    # ------------------------------------------------------------------
    # Cookie / 凭证（敏感，按需使用）
    # ------------------------------------------------------------------

    async def get_cookies(self, *, domain: str = "", timeout: float = 10.0) -> dict[str, Any]:
        """获取 Cookies"""
        return await self._call("get_cookies", {"domain": domain}, timeout)

    async def get_csrf_token(self, *, timeout: float = 10.0) -> dict[str, Any]:
        """获取 CSRF Token"""
        return await self._call("get_csrf_token", {}, timeout)

    async def get_credentials(self, *, timeout: float = 10.0) -> dict[str, Any]:
        """获取 QQ 相关凭证"""
        return await self._call("get_credentials", {}, timeout)

    # ------------------------------------------------------------------
    # 系统
    # ------------------------------------------------------------------

    async def set_restart(self, *, delay: int = 0, timeout: float = 10.0) -> dict[str, Any]:
        """重启 OneBot 实现"""
        return await self._call("set_restart", {"delay": delay}, timeout)

    async def clean_cache(self, *, timeout: float = 10.0) -> dict[str, Any]:
        """清理插件缓存"""
        return await self._call("clean_cache", {}, timeout)

    # ------------------------------------------------------------------
    # 内部
    # ------------------------------------------------------------------

    async def _call(self, action: str, params: dict[str, Any], timeout: float) -> dict[str, Any]:
        """统一 API 调用入口"""
        return await self._adapter.send_onebot_api(action, params, timeout=timeout)
