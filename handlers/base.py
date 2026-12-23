"""声明式路由基座。

AstrBot 通过 handler.__module__ 与插件主模块做【精确匹配】来绑定插件实例
（见 star_handler.get_handlers_by_module_name），因此所有被装饰的函数
必须归属到主模块。install() 在装饰前重写 __module__，从而允许把路由表
安全地拆分到任意子模块中。

注意：此写法依赖 AstrBot 内部的 get_handlers_by_module_name 精确匹配行为，
升级 AstrBot 后若指令全部失效，优先检查这里。
"""

import asyncio
import contextlib
import re
from collections import OrderedDict
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from ..core.result import notice
from ..core.svc._const import ui_text

# 私聊提示的代码内置默认值：运行期优先读 uiTexts 的 ui_gid_hint
GID_HINT = "该功能只能在群聊中使用"


def _fallback_logger():
    # 旧内核的 Star 可能没有 self.logger：退到 AstrBot 的公共 logger 代理
    try:
        from astrbot.api import logger as _logger

        return _logger
    except Exception:  # noqa: BLE001 - 极端情况下退到标准库
        import logging

        return logging.getLogger("astrbot")


MAX_ARG_LEN = 32  # 数字参数最大位数：防止超长串进 int() 抛 ValueError

# 每用户指令锁：同一 (群, 用户) 的指令串行执行，
# 消除「读余额→判断→写回」式资金操作被连发指令并发击穿的双花窗口。
#
# 锁表为 GameCtx 实例字段：跟 plugin 生命周期走，terminate() 清空。
# 正在持有的锁要等协程释放，那是指令路径里的正常等锁，与卸载互不干扰：
# 卸载后没有任何 handler 还在 await acquire()，原本的 _lock.locked()=
# True 在协程退出后自动 False，下次 acquire 拿到新表里的全新锁。
_LOCK_CAP = 4096


class PlayerLockTable:
    """每 (群, 用户) 一把 asyncio.Lock，串行化单用户的多指令并发。"""

    def __init__(self, cap: int = _LOCK_CAP):
        self._cap = max(64, int(cap))
        self._locks: OrderedDict[tuple[str, str], asyncio.Lock] = OrderedDict()

    def _lookup(self, gid, uid) -> asyncio.Lock:
        key = (str(gid or ""), str(uid))
        lock = self._locks.get(key)
        if lock is not None:
            self._locks.move_to_end(key)
            return lock
        if len(self._locks) >= self._cap:
            self._evict(keep=key)
        return self._locks.setdefault(key, asyncio.Lock())

    def _evict(self, keep=None) -> None:
        """容量超限时淘汰一部分空闲锁。

        只淘汰「未持有（not locked）**且没有等待者**」的条目。旧实现只看
        `not v.locked()`，会摘掉一把仍被别的协程引用着的锁（它刚拿到引用、
        还没 await 进入临界区），随后第三个协程对同一 (gid, uid) 会
        `setdefault` 出一把**新锁** —— 同键两把锁、临界区并行执行，
        「读余额→判断→写回」的双花窗口重新出现。

        asyncio.Lock 没有公开的等待者计数，`_waiters` 是 CPython 实现细节，
        因此用 getattr 探测，并且"探测不到就保留"（保守优先，宁可少淘汰）。
        """
        quota = max(1, self._cap // 4)
        removed = 0
        for k, lock in list(self._locks.items()):
            if removed >= quota:
                break
            if k == keep or lock.locked():
                continue
            if getattr(lock, "_waiters", None):
                continue
            self._locks.pop(k, None)
            removed += 1

    async def acquire(self, gid, uid) -> asyncio.Lock:
        """获取 (群, 用户) 锁，**在返回前完成 await 拿锁**。

        这里 await 拿锁而不是"返回锁对象让调用方自己 async with"，是为了消除
        「拿到锁对象 → 再 await 进入临界区」之间的窗口：本协程一旦持有该锁，
        `locked()` 为 True，`_evict()` 绝不会再摘除它。
        """
        lock = self._lookup(gid, uid)
        await lock.acquire()
        return lock

    @contextlib.asynccontextmanager
    async def hold(self, gid, uid):
        """`async with locks.hold(gid, uid):` —— 退出时释放。"""
        lock = await self.acquire(gid, uid)
        try:
            yield lock
        finally:
            lock.release()

    def clear(self) -> None:
        """热重载 / 卸载时清空锁表。不抢持锁中锁，让它们按协程退出自然释放。"""
        self._locks.clear()


@dataclass
class Route:
    pattern: str
    name: str
    doc: str
    run: Callable[..., Awaitable]
    admin: bool = False
    group_only: bool = True  # 群聊限定：由 install() 统一前置校验


# 指令 -> 场景键盘。有些指令（存款、取款、转账）结算走的是 notice 模板，
# 靠模板名认不出是银行场景，这里按路由名标出来，前端才能给到银行键盘。
ROUTE_SCENES = {
    "cmd_deposit": "bank",
    "cmd_deposit_all": "bank",
    "cmd_withdraw": "bank",
    "cmd_bank_info": "bank",
    "cmd_collect_interest": "bank",
    "cmd_upgrade_credit": "bank",
    "cmd_auto_upgrade_credit": "bank",
    "cmd_transfer": "bank",
}


def _is_menu_result(result: dict) -> bool:
    """菜单 / 帮助页才挂完整键盘，其余结算消息用精简键盘"""
    return str(result.get("tmpl") or "") in ("help", "menu")


async def _send_markdown(plugin, event, img, result) -> bool:
    """QQ 官方机器人：渲染图 + 内联键盘，用 markdown 发出去

    普通图片消息带不了键盘，所以这里换成 markdown 图片 + keyboard。
    任何一步失败都返回 False，回落到原本的图片消息。
    """
    from ..core.keyboards import keyboard_for
    from ..core.qqmd import QQMarkdownSender, supports_markdown
    from ..image_hosting import CosImageHosting, from_plugin_config

    if not supports_markdown(event):
        return False
    config = getattr(plugin, "config", None) or {}
    if not config.get("qq_buttons", True):
        return False

    sender = getattr(plugin, "md_sender", None)
    if sender is None:
        hosting = getattr(plugin, "_hosting", None)
        if hosting is None:
            hosting = CosImageHosting(
                from_plugin_config(config), tag="slave_market"
            )
            plugin._hosting = hosting
        sender = QQMarkdownSender(hosting)
        plugin.md_sender = sender

    got = await sender.url_for(event, str(img))
    if not got:
        return False
    link, width, height, image_id = got
    # 按结算模板挑键盘：打工给打工相关的键，银行给银行相关的键
    keyboard = keyboard_for(result)
    content = f"![卡片 #{width}px #{height}px]({link})"
    return await sender.send(event, content, keyboard, image_ids=[image_id])


def install(cls, flt, module_path: str, routes) -> int:
    """把路由安装到插件类上，返回安装数量。

    flt 为 astrbot.api.event.filter 子模块。
    run() 是普通协程返回 R(dict) / None；None 表示静默不回复。
    统一职责：群聊限定校验、每用户串行锁、
    异常兜底（内部错误转提示消息，绝不让指令无声失败）、输出渲染。

    锁表为插件实例字段（`cls._player_locks`），卸载 / 热重载
    时由 main.terminate() 调 PlayerLockTable.clear() 清空。
    """
    installed = 0
    for route in routes:

        async def handler(self, event, _route=route):
            # 锁表 lazy-init：第一次跑指令时拿到实例字段。
            # 走 self._player_locks 而不是类属性，方便子插件 / 测试用 stub 替换。
            locks = getattr(self, "_player_locks", None)
            if locks is None:
                locks = PlayerLockTable()
                self._player_locks = locks
            # 正则里前缀是可选的（^[！!]?），这里是真正的开关：
            # 默认仍然要求带「！」/「!」，打开 prefix_optional 才允许免前缀
            config = getattr(self, "config", None) or {}
            prefix_optional = bool(config.get("prefix_optional", False))
            if not prefix_optional:
                text = (event.message_str or "").lstrip()
                if not text.startswith(("！", "!")):
                    return
            gid = gid_of(event)
            if _route.group_only and not gid:
                event.stop_event()
                yield event.plain_result(
                    ui_text("ui_gid_hint", GID_HINT)
                )
                return
            # refresh_card 自身已带超时并吞掉所有异常，这里无需再包一层
            await self.ctx.refresh_card(event)
            async with locks.hold(gid, event.get_sender_id()):
                try:
                    r = await _route.run(self.ctx, event)
                except Exception:
                    # logger 兜底：旧内核的 Star 上可能没有 self.logger，
                    # 兜底逻辑本身再抛 AttributeError 会让指令静默失败
                    log = getattr(self, "logger", None) or _fallback_logger()
                    log.exception("[slave_market] 处理指令时出错")
                    r = notice(
                        "⚠️",
                        ui_text("ui_generic_error", "处理请求时出错，请稍后再试。"),
                        [],
                        tone="err",
                    )
            if r is None:
                return
            # 标上场景，键盘按场景出；settled 过的模板名优先
            r.setdefault("scene", ROUTE_SCENES.get(_route.name, ""))
            event.stop_event()
            if r.get("err"):
                yield event.plain_result(str(r["err"])[:500])
                return
            img = await self.ctx.render(r.get("tmpl"), r.get("data") or {})
            if img:
                # QQ 官方机器人没有图片消息的键盘，走 markdown + 内联键盘：
                # 先把渲染图传成临时素材，再用 markdown 发出去
                sent = await _send_markdown(self, event, img, r)
                if sent:
                    return
                yield event.image_result(img)
            else:
                text = str(r.get("text") or "").strip()
                yield event.plain_result(
                    text[:1800]
                    if text
                    else ui_text("ui_generic_done", "（执行完成）")
                )

        handler.__name__ = route.name
        handler.__qualname__ = f"{cls.__name__}.{route.name}"
        handler.__doc__ = route.doc
        handler.__module__ = module_path

        if route.admin:
            handler = flt.permission_type(flt.PermissionType.ADMIN)(handler)
        # 不做 priority 区分：全部路由都是同一个正则族（^[！!] 开头的独立指令），
        # 不存在"同一条消息被多条路由竞争"的情形，Route.priority 从未被填过非 0 值。
        handler = flt.regex(route.pattern)(handler)
        setattr(cls, route.name, handler)
        installed += 1
    return installed


# ================= 事件解析辅助（handlers 共用） =================


def gid_of(event) -> str:
    return str(event.get_group_id() or "")


def uid_of(event) -> str:
    return str(event.get_sender_id())


def nickname_of(event) -> str:
    return str(event.get_sender_name() or "")


def is_admin(event) -> bool:
    try:
        return bool(event.is_admin())
    except Exception:  # noqa: BLE001
        return False


BOT_PLACEHOLDERS = {"qq_official", "unknown_selfid"}


def _bot_ids(event) -> set[str]:
    """机器人自身的各种标识。

    QQ 官方私聊 / 群消息的消息链里会塞一个占位 At(qq="qq_official")，
    而 get_self_id() 可能是 unknown_selfid 或真实 openid，只比较 self_id
    会把这个占位符当成「被艾特的人」。
    """
    return {str(event.get_self_id()), *BOT_PLACEHOLDERS}


def _raw_mentions(event) -> list[str]:
    """平台原始消息里明确标注的成员 mentions（排除机器人自身与全体@）。"""
    raw = getattr(getattr(event, "message_obj", None), "raw_message", None)
    mentions = getattr(raw, "mentions", None) or []
    bots = _bot_ids(event)
    out = []
    for mention in mentions:
        if getattr(mention, "is_you", False) is True:
            continue
        for attr in ("id", "member_openid", "user_openid"):
            qq = str(getattr(mention, attr, "") or "").strip()
            if qq and qq.lower() != "all" and qq not in bots:
                out.append(qq)
                break
    return out


def at_targets(event) -> list[str]:
    """消息中的 @ 目标（过滤机器人自身、占位符与全体@）。

    不做 isdigit 校验：QQ 官方平台的 uid 是含字母的 openid，
    isdigit 会把所有 @ 目标全部滤掉。

    消息链里一个成员 At 都没有时，再读原始消息的 mentions：QQ 官方群消息
    正文里的 <qqbot-at-user> 标记并不总和 mentions 一致，标记缺失时适配器
    拼不出 At 组件，但 mentions 仍带着被艾特的人。
    """
    import astrbot.api.message_components as Comp

    bots = _bot_ids(event)
    out = []
    for c in getattr(getattr(event, "message_obj", None), "message", None) or []:
        if not isinstance(c, Comp.At):
            continue
        qq = str(c.qq or "").strip()
        if not qq or qq.lower() == "all" or qq in bots:
            continue
        out.append(qq)
    return out or _raw_mentions(event)


def numbers(event) -> list[str]:
    """消息里的数字参数（过长的串直接丢弃，避免 int() 抛异常）。"""
    return [
        n for n in re.findall(r"\d+", event.message_str or "") if len(n) <= MAX_ARG_LEN
    ]


def target_of(event) -> str | None:
    """购买/训练/放生等指令的目标：优先 @，其次数字参数。机器人自身被排除。"""
    ats = at_targets(event)
    if ats:
        return ats[0]
    bots = _bot_ids(event)
    for n in numbers(event):
        if n not in bots:
            return n
    return None


async def resolve_target(
    ctx, event, command: str, usage_key: str, usage: str, missing_ok: bool = False
):
    """解析指令目标并返回 (用户, 错误回复)

    解析顺序：@ / 原始 mentions → 数字 ID → 群内昵称完全匹配。
    昵称匹配只在有存档的玩家中做；重名时不替用户猜，直接提示改用 @。
    错误回复由调用方直接 return，成功时第二项为 None。
    missing_ok=True 时「没写目标」返回 (None, None)，交给指令自己决定默认行为
    （例如抢劫不写目标就是随机抢）。
    """
    target = target_of(event)
    if target:
        return target, None

    name = _command_name_arg(event, command)
    if not name:
        if missing_ok:
            return None, None
        return None, notice("🚫", ctx.t(usage_key, usage), [], tone="warn")

    rows = await ctx.service.db.search_players(gid_of(event), name, 200)
    exact = [(uid, data) for uid, data in rows if str(data.get("nickname") or "") == name]
    if len(exact) == 1:
        return exact[0][0], None
    if len(exact) > 1:
        return None, notice(
            "🚫",
            ctx.t(
                "ui_target_ambiguous",
                "「{name}」在本群有不止一个人，请直接 @ 你想选的那位",
                name=name,
            ),
            [],
            tone="warn",
        )
    return None, notice(
        "🚫",
        ctx.t(
            "ui_target_unknown",
            "本群没有找到昵称为「{name}」的玩家，请检查昵称或直接 @ 对方",
            name=name,
        ),
        [],
        tone="warn",
    )


def _command_name_arg(event, command: str) -> str:
    """指令名之后、去掉 @ 文本与金额数字的文字参数（用作昵称）。"""
    text = event.message_str or ""
    idx = text.find(command)
    if idx >= 0:
        text = text[idx + len(command) :]
    text = re.sub(r"<@!?[^>]+>|@\S+\([^)]*\)", " ", text)
    text = re.sub(r"\d+", " ", text)
    return re.sub(r"\s+", " ", text).strip(" \t\r\n!！?？。.~～,，、…")
