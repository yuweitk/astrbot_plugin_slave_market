"""把原来的独立端口面板接口挂到 AstrBot 内置插件 WebUI 上。

原来的 `webui/server` 是一整套 aiohttp + JWT + 会话的实现，管理端通过
`http://ip:17818` 访问。内置 WebUI 已经由 AstrBot 面板完成登录鉴权，
再维护一套密码体系纯属重复，所以这里只做一层「桥」：

    AstrBot 的请求对象  →  伪装成 aiohttp Request  →  复用原来的处理函数
    aiohttp 的 Response →  拆成 {status, data, message} 信封返回

好处是业务逻辑一行没动，前端只换传输方式；端口也不再需要对外开放。
"""

from __future__ import annotations

import json
from typing import Any

from astrbot.api import logger
from astrbot.api.web import request as web_request

from .server._admin import _AdminMixin
from .server._api import _ApiMixin

# 暴露给前端的接口表：(路由后缀, 处理函数名, 方法)
ROUTES: tuple[tuple[str, str, str], ...] = (
    ("webui/meta", "_meta", "GET"),
    ("webui/auth/check", "_auth_ok", "GET"),
    ("webui/auth/login", "_auth_ok", "POST"),
    ("webui/auth/logout", "_auth_ok", "POST"),
    ("webui/auth/change-password", "_auth_ok", "POST"),
    ("webui/overview", "_overview", "GET"),
    ("webui/groups", "_groups", "GET"),
    ("webui/ranking", "_ranking", "GET"),
    ("webui/market", "_market", "GET"),
    ("webui/players", "_players", "GET"),
    ("webui/players_all", "_players_all", "GET"),
    ("webui/search", "_search", "GET"),
    ("webui/admin/player", "_admin_get", "GET"),
    ("webui/admin/player/save", "_admin_save", "POST"),
    ("webui/admin/player/delete", "_admin_delete", "POST"),
    ("webui/backups", "_backup_list", "GET"),
    ("webui/backups/create", "_backup_create", "POST"),
    ("webui/backups/restore", "_backup_restore", "POST"),
    ("webui/backups/delete", "_backup_delete", "POST"),
    ("webui/admin/config", "_admin_config", "GET"),
    ("webui/admin/config/save", "_admin_config_save", "POST"),
    ("webui/admin/texts", "_texts_get", "GET"),
    ("webui/admin/texts/save", "_texts_save", "POST"),
)


class _BridgeRequest:
    """把 AstrBot 的请求对象伪装成 aiohttp Request 用到的那一小部分"""

    def __init__(self, server: Any, query: dict, body: dict):
        self.query = query or {}
        self._body = body or {}
        self.headers: dict[str, str] = {}
        self.remote = "127.0.0.1"
        self.path = ""
        self.match_info: dict[str, str] = {}
        # 原来的错误中间件会从 request.app 里取面板实例打日志
        self.app = {"slvm_server": server}

    @property
    def can_read_body(self) -> bool:
        return bool(self._body)

    async def json(self):
        return self._body

    def __getitem__(self, key):
        return self.app[key]


class _PanelServer(_ApiMixin, _AdminMixin):
    """只保留面板接口需要的那几个字段，跳过 JWT / 会话 / 密码那一套

    构造真正的 WebUIServer 需要 pyjwt、argon2-cffi，还会建会话库；
    内置面板用不到这些，鉴权交给 AstrBot 面板本身。
    """

    def __init__(self, ctx: Any, version: str):
        self.ctx = ctx
        self.version = version
        self.log = logger
        self.auth_on = False
        self.host = ""
        self.port = 0

    async def _auth_ok(self, request) -> Any:
        """登录相关的接口：内置面板已经登录过，这里统一按「已登录」回答"""
        from .server._const import _json

        return _json({"ok": True, "required": False, "authenticated": True})


class BuiltinPanelAPI:
    """注册到 AstrBot 插件 Web API 的入口"""

    def __init__(self, plugin: Any):
        self.plugin = plugin
        self.server = _PanelServer(plugin.ctx, getattr(plugin.ctx, "version", ""))

    def register(self) -> None:
        # 前缀必须和插件目录名一致：前端调 bridge.apiGet("webui/meta") 时，
        # 桥会自动拼成 /<插件名>/webui/meta
        prefix = "/astrbot_plugin_slave_market"
        for route, handler_name, method in ROUTES:
            handler = getattr(self.server, handler_name)
            self.plugin.context.register_web_api(
                f"{prefix}/{route}",
                self._wrap(handler),
                [method],
                f"奴隶市场面板 {route}",
            )
        logger.info(f"[奴隶市场] 内置面板接口已注册 {len(ROUTES)} 条，前缀 {prefix}")

    def _wrap(self, handler):
        async def endpoint() -> dict[str, Any]:
            return await self._call(handler)

        return endpoint

    async def _call(self, handler) -> dict[str, Any]:
        try:
            query = dict(web_request.query.items()) if web_request.query else {}
            body = {}
            if web_request.method.upper() not in ("GET", "HEAD"):
                raw = await web_request.json(default={})
                body = raw if isinstance(raw, dict) else {}
        except Exception as exc:
            logger.error("[奴隶市场] 读取面板请求失败", exc_info=True)
            return {"status": "error", "message": f"请求解析失败：{exc}", "data": None}

        try:
            response = await handler(_BridgeRequest(self.server, query, body))
        except Exception as exc:
            logger.error("[奴隶市场] 面板接口出错", exc_info=True)
            return {"status": "error", "message": str(exc), "data": None}

        status = getattr(response, "status", 200)
        payload: Any = {}
        text = getattr(response, "text", None)
        if text:
            try:
                payload = json.loads(text)
            except (TypeError, ValueError):
                payload = {"error": text[:300]}
        if status >= 400:
            message = ""
            if isinstance(payload, dict):
                message = str(payload.get("error") or "")
            return {"status": "error", "message": message or "请求失败", "data": None}
        return {"status": "ok", "message": "", "data": payload}
