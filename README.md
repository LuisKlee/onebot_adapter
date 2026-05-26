# OneBot 11 标准适配器

基于 Neo-MoFox 插件系统的通用 **OneBot 11** 协议适配器，兼容所有遵循 OneBot 11 标准的 QQ 机器人客户端。

## 支持的项目

| 项目 | 说明 |
|------|------|
| [Napcat](https://github.com/NapNeko/NapCatQQ) | 基于 NTQQ 的 OneBot 11 实现 |
| [SnowLuma](https://github.com/SnowLuma/SnowLuma) | 轻量级 OneBot 11 实现 |
| [LLOneBot](https://github.com/LLOneBot/LLOneBot) | LiteLoaderQQNT 的 OneBot 11 插件 |
| [go-cqhttp](https://github.com/Mrs4s/go-cqhttp) | 经典的 OneBot 实现 (已存档) |

## 架构

```
onebot_adapter/
├── __init__.py
├── manifest.json                 # 插件清单
├── config.py                     # 配置定义
├── plugin.py                     # 主入口（BaseAdapter + 插件注册）
├── README.md
└── src/
    ├── __init__.py
    ├── event_models.py           # OneBot 11 事件类型常量
    ├── onebot_api.py             # 全部 36 个标准 API 客户端
    └── handlers/
        ├── __init__.py
        ├── message_handler.py    # 消息事件 → MessageEnvelope
        ├── notice_handler.py     # 通知事件 → MessageEnvelope
        ├── request_handler.py    # 请求事件 → MessageEnvelope
        ├── meta_handler.py       # 心跳 / 生命周期
        ├── send_handler.py       # MessageEnvelope → OneBot 消息
        └── utils.py              # 带缓存的查询辅助
```

## OneBot 11 API 完整覆盖

本适配器完整实现 **36 个** OneBot 11 标准 API：

### 消息
`send_private_msg` `send_group_msg` `send_msg` `delete_msg`
`get_msg` `get_forward_msg`

### 赞
`send_like`

### 群管理
`set_group_kick` `set_group_ban` `set_group_whole_ban`
`set_group_admin` `set_group_card` `set_group_name`
`set_group_leave` `set_group_special_title`

### 请求处理
`set_friend_add_request` `set_group_add_request`

### 信息获取
`get_login_info` `get_stranger_info` `get_friend_list`
`get_group_info` `get_group_list` `get_group_member_info`
`get_group_member_list` `get_group_honor_info`

### 媒体
`get_record` `get_image` `can_send_image` `can_send_record`

### 系统
`get_status` `get_version_info` `set_restart` `clean_cache`

### 凭证（敏感）
`get_cookies` `get_csrf_token` `get_credentials`

## 快速开始

1. **配置**：在 `config/plugins/onebot_adapter.toml` 中设置 WebSocket 连接和 Bot 信息
2. **启动**：插件随系统自动加载
3. **连接**：自动建立与 OneBot 实现的 WebSocket 连接

```toml
[server]
mode = "reverse"
host = "localhost"
port = 8095
access_token = ""

[bot]
qq_id = "123456789"
qq_nickname = "MyBot"
```

## 配置说明

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `server.mode` | string | "reverse" | 连接模式：reverse/direct |
| `server.host` | string | "localhost" | OneBot WS 地址 |
| `server.port` | int | 8095 | OneBot WS 端口 |
| `server.access_token` | string | "" | 鉴权令牌 |
| `bot.qq_id` | string | — | Bot QQ 号 |
| `bot.qq_nickname` | string | — | Bot 昵称 |

## 与 napcat_adapter 的区别

| 特性 | onebot_adapter | napcat_adapter |
|------|:---:|:---:|
| OneBot 11 API 覆盖率 | 36/36 (100%) | 17/36 (47%) |
| 通用性 | 所有 OneBot 11 实现 | Napcat 专用 |
| 请求处理 (friend/group request) | ✅ | ❌ |
| `set_group_admin` | ✅ | ❌ |
| `set_group_card` | ✅ | ❌ |
| `set_group_leave` | ✅ | ❌ |
| `get_friend_list` | ✅ | ❌ |
| `get_group_list` | ✅ | ❌ |
| `get_group_member_list` | ✅ | ❌ |
| Napcat 扩展 (ai_voice_send 等) | ❌ | ✅ |
