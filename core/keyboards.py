"""奴隶市场在 QQ 官方机器人上的内联键盘。

一份键盘对应一个场景，尽量把下一步能做的事都铺出来；每行最多三个，最后一行
末位固定放「菜单」，点回去是完整九宫格。

约定：
- 按钮文字 2~4 个字，保证 QQ 那边一格放得下、不会被截成省略号
- 需要 @ 或金额的动作（购买 / 放生 / 训练 / 决斗 / 参赛 / 存款 / 取款 / 转账）
  用 input 类型：点一下把指令填进输入框，补完再发
- 每个键盘最多 15 个键（QQ 上限 5 行）
- 「奴隶帮助」和「奴隶菜单」是同一个路由，键盘里只留「菜单」一个
"""

from __future__ import annotations

from typing import Any

from .buttons import build_keyboard

# 按钮里的指令值必须带前缀，插件路由是按 ^[！!] 匹配的
PREFIX = "！"


def _btn(label: str, command: str, style: str = "default", row: int = 0) -> dict[str, Any]:
    return {
        "label": label,
        "value": f"{PREFIX}{command}",
        "action": "command",
        "style": style,
        "row": row,
    }


def _input(label: str, command: str, style: str = "default", row: int = 0) -> dict[str, Any]:
    """点一下把指令填进输入框，用户补 @ 或金额再发（QQ enter=False）"""
    return {
        "label": label,
        "value": f"{PREFIX}{command} ",
        "action": "input",
        "style": style,
        "row": row,
    }


def _menu(row: int) -> dict[str, Any]:
    return _btn("菜单", "奴隶菜单", "default", row)


# ==================== 常驻菜单（帮助页） ====================

# 「菜单」页放最全的指令：4 列 × 5 行 = 20 个键。
# 剩下 4 条（领取利息 / 升级信用 / 一键升级 / 转账）挂在「银行」这个连锁入口下，
# 点进去就是银行专用键盘，不用全挤在这一页。
# 「菜单」页：每行三个，保证按钮文字不被截断。
# 一键打工 / 一键训练 / 我的奴隶 / 转账 / 赎身 这些挪到各自的场景页里，
# 点「打工」「训练」「银行」进去就能看到，菜单页只留最常点的入口。
# 「菜单」页：四列五行。
# 四列时一格只放得下两三个字，所以「我的奴隶」「一键训练」这类四字指令
# 挪到对应场景页（打工页 / 我的奴隶页 / 训练页），菜单页只留放得下的。
MENU_BUTTONS: list[dict[str, Any]] = [
    _input("购买", "购买群友", "primary", 0),
    _btn("打工", "打工", "success", 0),
    _btn("银行", "银行信息", "default", 0),
    _input("放生", "放生奴隶", "default", 0),
    _input("存款", "存款", "default", 1),
    _input("取款", "取款", "default", 1),
    _input("转账", "转账", "default", 1),
    _btn("抢劫", "抢劫", "danger", 1),
    _btn("市场", "奴隶市场", "default", 2),
    _btn("身价榜", "身价排行榜", "default", 2),
    _btn("资金榜", "资金排行榜", "default", 2),
    _btn("排位赛", "排位赛", "default", 2),
    _input("训练", "训练", "default", 3),
    _input("决斗", "决斗", "default", 3),
    _input("参赛", "参加排位赛", "default", 3),
    _btn("赎身", "赎身", "default", 3),
    _btn("一键打工", "一键打工", "default", 4),
    _btn("一键存款", "一键存款", "default", 4),
    _btn("一键升级", "一键升级信用", "default", 4),
]


# ==================== 场景键盘 ====================

# 打工结算
WORK_BUTTONS: list[dict[str, Any]] = [
    _btn("再打工", "打工", "primary", 0),
    _btn("一键打工", "一键打工", "success", 0),
    _btn("我的奴隶", "我的奴隶", "default", 0),
    _btn("一键存款", "一键存款", "default", 1),
    _input("存款", "存款", "default", 1),
    _input("取款", "取款", "default", 1),
    _input("购买", "购买群友", "default", 2),
    _btn("奴隶市场", "奴隶市场", "default", 2),
    _btn("银行", "银行信息", "default", 2),
    _btn("身价榜", "身价排行榜", "default", 3),
    _btn("资金榜", "资金排行榜", "default", 3),
    _btn("排位赛", "排位赛", "default", 3),
    _input("参赛", "参加排位赛", "default", 4),
    _btn("抢劫", "抢劫", "danger", 4),
    _menu(4),
]

# 我的奴隶：养成主线
MYSLAVE_BUTTONS: list[dict[str, Any]] = [
    _btn("打工", "打工", "primary", 0),
    _btn("一键打工", "一键打工", "success", 0),
    _input("购买", "购买群友", "default", 0),
    _input("训练", "训练", "default", 1),
    _btn("一键训练", "一键训练", "default", 1),
    _input("决斗", "决斗", "default", 1),
    _input("放生", "放生奴隶", "default", 2),
    _btn("赎身", "赎身", "default", 2),
    _btn("奴隶市场", "奴隶市场", "default", 2),
    _btn("排位赛", "排位赛", "default", 3),
    _input("参赛", "参加排位赛", "default", 3),
    _btn("银行", "银行信息", "default", 3),
    _btn("抢劫", "抢劫", "danger", 4),
    _btn("一键存款", "一键存款", "default", 4),
    _menu(4),
]

# 训练结算
TRAIN_BUTTONS: list[dict[str, Any]] = [
    _input("再训练", "训练", "primary", 0),
    _btn("一键训练", "一键训练", "success", 0),
    _btn("我的奴隶", "我的奴隶", "default", 0),
    _input("决斗", "决斗", "default", 1),
    _btn("排位赛", "排位赛", "default", 1),
    _btn("打工", "打工", "success", 1),
    _input("购买", "购买群友", "default", 2),
    _btn("奴隶市场", "奴隶市场", "default", 2),
    _btn("银行", "银行信息", "default", 2),
    _btn("身价榜", "身价排行榜", "default", 3),
    _btn("资金榜", "资金排行榜", "default", 3),
    _input("参赛", "参加排位赛", "default", 3),
    _btn("赎身", "赎身", "default", 4),
    _btn("抢劫", "抢劫", "danger", 4),
    _menu(4),
]

# 决斗结算
ARENA_BUTTONS: list[dict[str, Any]] = [
    _input("再决斗", "决斗", "primary", 0),
    _btn("排位赛", "排位赛", "default", 0),
    _btn("我的奴隶", "我的奴隶", "default", 0),
    _input("训练", "训练", "default", 1),
    _btn("一键训练", "一键训练", "default", 1),
    _btn("打工", "打工", "success", 1),
    _input("购买", "购买群友", "default", 2),
    _btn("奴隶市场", "奴隶市场", "default", 2),
    _btn("银行", "银行信息", "default", 2),
    _btn("身价榜", "身价排行榜", "default", 3),
    _btn("资金榜", "资金排行榜", "default", 3),
    _input("参赛", "参加排位赛", "default", 3),
    _btn("赎身", "赎身", "default", 4),
    _btn("抢劫", "抢劫", "danger", 4),
    _menu(4),
]

# 排位赛信息
RANK_MATCH_BUTTONS: list[dict[str, Any]] = [
    _btn("排位赛", "排位赛", "primary", 0),
    _btn("身价榜", "身价排行榜", "default", 0),
    _btn("我的奴隶", "我的奴隶", "default", 0),
    _input("训练", "训练", "default", 1),
    _btn("一键训练", "一键训练", "default", 1),
    _input("决斗", "决斗", "default", 1),
    _btn("打工", "打工", "success", 2),
    _input("购买", "购买群友", "default", 2),
    _btn("奴隶市场", "奴隶市场", "default", 2),
    _btn("资金榜", "资金排行榜", "default", 3),
    _input("参赛", "参加排位赛", "default", 3),
    _btn("银行", "银行信息", "default", 3),
    _btn("赎身", "赎身", "default", 4),
    _btn("抢劫", "抢劫", "danger", 4),
    _menu(4),
]

# 银行
BANK_BUTTONS: list[dict[str, Any]] = [
    _btn("一键存款", "一键存款", "primary", 0),
    _input("存款", "存款", "default", 0),
    _input("取款", "取款", "default", 0),
    _btn("银行", "银行信息", "default", 1),
    _btn("领取利息", "领取利息", "success", 1),
    _btn("升级信用", "升级信用", "default", 1),
    _btn("一键升级", "一键升级信用", "default", 2),
    _input("转账", "转账", "default", 2),
    _btn("我的奴隶", "我的奴隶", "default", 2),
    _btn("打工", "打工", "success", 3),
    _input("购买", "购买群友", "default", 3),
    _input("参赛", "参加排位赛", "default", 3),
    _btn("赎身", "赎身", "default", 4),
    _btn("抢劫", "抢劫", "danger", 4),
    _menu(4),
]

# 市场一览
MARKET_BUTTONS: list[dict[str, Any]] = [
    _input("购买", "购买群友", "primary", 0),
    _btn("我的奴隶", "我的奴隶", "default", 0),
    _btn("身价榜", "身价排行榜", "default", 0),
    _btn("资金榜", "资金排行榜", "default", 1),
    _btn("奴隶市场", "奴隶市场", "default", 1),
    _btn("打工", "打工", "success", 1),
    _btn("一键存款", "一键存款", "default", 2),
    _input("取款", "取款", "default", 2),
    _btn("银行", "银行信息", "default", 2),
    _input("决斗", "决斗", "default", 3),
    _btn("排位赛", "排位赛", "default", 3),
    _input("参赛", "参加排位赛", "default", 3),
    _btn("赎身", "赎身", "default", 4),
    _btn("抢劫", "抢劫", "danger", 4),
    _menu(4),
]

# 排行榜
RANKING_BUTTONS: list[dict[str, Any]] = [
    _btn("奴隶市场", "奴隶市场", "primary", 0),
    _input("购买", "购买群友", "default", 0),
    _btn("我的奴隶", "我的奴隶", "default", 0),
    _btn("身价榜", "身价排行榜", "default", 1),
    _btn("资金榜", "资金排行榜", "default", 1),
    _btn("打工", "打工", "success", 1),
    _btn("一键存款", "一键存款", "default", 2),
    _input("取款", "取款", "default", 2),
    _btn("银行", "银行信息", "default", 2),
    _input("决斗", "决斗", "default", 3),
    _btn("排位赛", "排位赛", "default", 3),
    _input("参赛", "参加排位赛", "default", 3),
    _btn("赎身", "赎身", "default", 4),
    _btn("抢劫", "抢劫", "danger", 4),
    _menu(4),
]

# 通用结算：购买 / 放生 / 赎身 / 抢劫
NOTICE_BUTTONS: list[dict[str, Any]] = [
    _btn("我的奴隶", "我的奴隶", "primary", 0),
    _btn("打工", "打工", "success", 0),
    _input("购买", "购买群友", "default", 0),
    _btn("奴隶市场", "奴隶市场", "default", 1),
    _btn("一键存款", "一键存款", "default", 1),
    _btn("银行", "银行信息", "default", 1),
    _input("训练", "训练", "default", 2),
    _btn("排位赛", "排位赛", "default", 2),
    _input("决斗", "决斗", "default", 2),
    _btn("身价榜", "身价排行榜", "default", 3),
    _btn("资金榜", "资金排行榜", "default", 3),
    _input("参赛", "参加排位赛", "default", 3),
    _btn("赎身", "赎身", "default", 4),
    _btn("抢劫", "抢劫", "danger", 4),
    _menu(4),
]


# 场景名 -> 按钮表。key 既可能是结算模板名，也可能是路由标出来的 scene
SCENE_BUTTONS: dict[str, list[dict[str, Any]]] = {
    "help": MENU_BUTTONS,
    "work": WORK_BUTTONS,
    "myslave": MYSLAVE_BUTTONS,
    "train": TRAIN_BUTTONS,
    "arena": ARENA_BUTTONS,
    "rank_match": RANK_MATCH_BUTTONS,
    "bank": BANK_BUTTONS,
    "market": MARKET_BUTTONS,
    "ranking": RANKING_BUTTONS,
    "notice": NOTICE_BUTTONS,
}


def _dedupe(buttons: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """同一个键盘里不放两个作用相同的键（比如 帮助 / 菜单 其实是同一个路由）"""
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for item in buttons:
        key = str(item.get("value") or "")
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
    return out


def _build(buttons: list[dict[str, Any]]) -> dict[str, Any]:
    return build_keyboard(_dedupe(buttons), callback_prefix="slvm")


def menu_keyboard() -> dict[str, Any]:
    return _build(MENU_BUTTONS)


def plain_keyboard() -> dict[str, Any]:
    """兜底键盘：认不出场景时给通用结算"""
    return _build(NOTICE_BUTTONS)


def keyboard_for(result: dict[str, Any] | None) -> dict[str, Any]:
    """按场景挑键盘：先看路由标出来的 scene，再看结算模板，都没有就给通用结算"""
    result = result or {}
    key = str(result.get("scene") or "") or str(result.get("tmpl") or "")
    return _build(SCENE_BUTTONS.get(key) or NOTICE_BUTTONS)
