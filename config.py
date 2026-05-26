"""OneBot 11 适配器配置定义"""
from __future__ import annotations

from typing import ClassVar

from src.core.components.base.config import BaseConfig, Field, SectionBase, config_section


class OneBotAdapterConfig(BaseConfig):
    """OneBot 11 适配器配置"""

    config_name: ClassVar[str] = "config"
    config_description: ClassVar[str] = "OneBot 11 标准适配器配置（兼容 Napcat / SnowLuma 等实现）"

    @config_section("plugin", title="插件设置", tag="plugin")
    class PluginSection(SectionBase):
        enabled: bool = Field(
            default=True,
            description="是否启用 OneBot 适配器",
            label="启用适配器",
            tag="plugin",
        )
        config_version: str = Field(
            default="1.0.0",
            description="配置文件版本",
            label="配置版本",
            disabled=True,
            tag="general",
        )

    @config_section("bot", title="Bot 配置", tag="user")
    class BotSection(SectionBase):
        qq_id: str = Field(
            description="Bot 的 QQ 账号 ID",
            label="QQ 账号",
            placeholder="输入 Bot 的 QQ 号",
            tag="user",
        )
        qq_nickname: str = Field(
            description="Bot 的 QQ 昵称",
            label="QQ 昵称",
            placeholder="输入 Bot 的昵称",
            tag="user",
        )

    @config_section("server", title="OneBot 服务器", tag="network")
    class ServerSection(SectionBase):
        mode: str = Field(
            default="reverse",
            description="WebSocket 连接模式: reverse（反向）/ direct（正向）",
            label="连接模式",
            input_type="select",
            choices=["reverse", "direct"],
            tag="network",
            hint="reverse: 作为 WS 服务端等待连接; direct: 作为 WS 客户端主动连接",
        )
        host: str = Field(
            default="localhost",
            description="OneBot WebSocket 主机地址",
            label="主机地址",
            placeholder="localhost",
            tag="network",
        )
        port: int = Field(
            default=8095,
            description="OneBot WebSocket 端口",
            label="端口",
            ge=1,
            le=65535,
            tag="network",
        )
        access_token: str = Field(
            default="",
            description="OneBot API 访问令牌（可选）",
            label="访问令牌",
            input_type="password",
            placeholder="可选，留空表示不鉴权",
            tag="security",
        )

    @config_section("features", title="功能特性", tag="general")
    class FeaturesSection(SectionBase):
        group_list_type: str = Field(
            default="blacklist",
            description="群聊过滤模式",
            label="群聊过滤模式",
            input_type="select",
            choices=["blacklist", "whitelist"],
            tag="list",
        )
        group_list: list[str | int] = Field(
            default_factory=list,
            description="群聊过滤列表",
            label="群聊列表",
            input_type="list",
            item_type="str",
            tag="list",
        )
        private_list_type: str = Field(
            default="blacklist",
            description="私聊过滤模式",
            label="私聊过滤模式",
            input_type="select",
            choices=["blacklist", "whitelist"],
            tag="list",
        )
        private_list: list[str | int] = Field(
            default_factory=list,
            description="私聊过滤列表",
            label="私聊列表",
            input_type="list",
            item_type="str",
            tag="list",
        )
        ban_user_id: list[str | int] = Field(
            default_factory=list,
            description="全局封禁用户列表",
            label="封禁用户",
            input_type="list",
            item_type="str",
            tag="list",
        )
        enable_poke: bool = Field(
            default=True,
            description="是否启用戳一戳处理",
            label="启用戳一戳",
            tag="general",
        )
        enable_emoji_like: bool = Field(
            default=True,
            description="是否启用群聊表情回复处理",
            label="启用表情回复",
            tag="general",
        )
        enable_reply_at: bool = Field(
            default=True,
            description="回复时自动 @ 原消息发送者",
            label="回复时@用户",
            tag="general",
        )

    plugin: PluginSection = Field(default_factory=PluginSection)
    bot: BotSection = Field(default_factory=BotSection)
    server: ServerSection = Field(default_factory=ServerSection)
    features: FeaturesSection = Field(default_factory=FeaturesSection)
