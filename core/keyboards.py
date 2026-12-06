"""奴隶市场在 QQ 官方机器人上的内联键盘。

设计目标：每一类回复都把「下一步能干的事」尽量铺满，排不下就统一在最后一行
放「菜单」，点回去就是完整九宫格。

排版约束（QQ 的键盘一格宽度有限，挤了就会截断成省略号）：
- 每行最多 3 个按钮，最后一行固定放「菜单」
- 按钮文字控制在 2~4 个字，一行里四字以上的不超过两个
- 总共不超过 5 行（QQ 上限）
- 需要 @ 或金额的动作用 input 类型：点一下把指令填进输入框，补完再发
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


# 每个场景的最后一行都放它：回不去菜单是最难受的
def _menu_tail(row: int) -> dict[str, Any]:
    return _btn("菜单", "奴隶菜单", "default", row)


# ==================== 常驻菜单 ====================
# 完整九宫格 + 补充行，供「菜单」按钮 / 帮助页使用
MENU_BUTTONS: list[dict[str, Any]] = [
    _input("购买", "购买群友", "primary", 0),
    _btn("打工", "打工", "success", 0),
    _btn("我的奴隶", "我的奴隶", "default", 0),
    _btn("一键打工", "一键打工", "default", 1),
    _btn("一键存款", "一键存款", "default", 1),
    _input("存款", "存款", "default", 1),
    _input("取款", "取款", "default", 2),
    _btn("银行", "银行信息", "default", 2),
    _btn("奴隶市场", "奴隶市场", "default", 2),
    _input("决斗", "决斗", "default", 3),
    _btn("排位赛", "排位赛", "default", 3),
    _btn("身价榜", "身价排行榜", "default", 3),
    _btn("资金榜", "资金排行榜", "default", 4),
    _btn("抢劫", "抢劫", "danger", 4),
    _input("放生", "放生奴隶", "default", 4),
]


# ==================== 场景键盘 ====================

# 打工结算：下一步最常见是继续打、存钱、看奴隶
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
    _menu_tail(4),
]

# 我的奴隶：养成主线是训练、决斗、放生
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
    _btn("银行", "银行信息", "default", 3),
    _btn("一键训练", "一键训练", "default", 3),
    _menu_tail(4),
]

# 训练结算：练完通常继续练、去打排位或者去赚钱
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
    _btn("银行", "银行信息", "default", 3),
    _menu_tail(4),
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
    _btn("银行", "银行信息", "default", 3),
    _menu_tail(4),
]

# 排位赛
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
    _btn("银行", "银行信息", "default", 3),
    _btn("银行", "银行信息", "default", 3),
    _menu_tail(4),
]

# 银行：存完能取、能看利息、能升信用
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
    _input("取款", "取款", "default", 3),
    _menu_tail(4),
]

# 市场一览：看到谁就买谁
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
    _btn("银行", "银行信息", "default", 3),
    _menu_tail(4),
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
    _btn("银行", "银行信息", "default", 3),
    _menu_tail(4),
]

# 通用结算：购买 / 放生 / 赎身 / 抢劫这类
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
    _btn("银行", "银行信息", "default", 3),
    _menu_tail(4),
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
    """同一个键盘里不放两个作用相同的键

    「奴隶帮助」和「奴隶菜单」这种本来是同一个路由的别名，重复放只会占位置；
    场景表是手写的，难免有重复，这里统一去重，少一个键总比两个一样的好。
    """
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for item in buttons:
        key = str(item.get("value") or "")
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
    return out


# 最后一行补位用的候选键：优先放「赎身 / 抢劫」这类平时藏在菜单里的动作
FILL_POOL: list[tuple[str, str, str]] = [
    ("赎身", "赎身", "default"),
    ("抢劫", "抢劫", "danger"),
    ("一键存款", "一键存款", "default"),
    ("银行", "银行信息", "default"),
    ("身价榜", "身价排行榜", "default"),
    ("资金榜", "资金排行榜", "default"),
    ("排位赛", "排位赛", "default"),
    ("我的奴隶", "我的奴隶", "default"),
    ("打工", "打工", "success"),
    ("奴隶市场", "奴隶市场", "default"),
    ("一键训练", "一键训练", "default"),
    ("一键打工", "一键打工", "default"),
]

MENU_VALUE = f"{PREFIX}奴隶菜单"


def _fill_last_row(buttons: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """把最后一行的空位补满，菜单永远排在这一行最后

    一行只放一个「菜单」太浪费，补上赎身、抢劫这类菜单里才有的动作，
    每行保持三个，字也挤不满。
    """
    menu = next((item for item in buttons if item["value"] == MENU_VALUE), None)
    body = [item for item in buttons if item is not menu]
    if not body:
        return buttons
    # 菜单占着最后一行，补位也要补到这一行，别又堆到上一行去
    last_row = max(item["row"] for item in buttons)
    slots = 3 - sum(1 for item in buttons if item["row"] == last_row)
    used = {item["value"] for item in body}
    for label, command, style in FILL_POOL:
        if slots <= 0:
            break
        value = f"{PREFIX}{command}"
        if value in used:
            continue
        body.append(
            {
                "label": label,
                "value": value,
                "action": "command",
                "style": style,
                "row": last_row,
            }
        )
        used.add(value)
        slots -= 1
    return body + ([menu] if menu else [])


def _build(buttons: list[dict[str, Any]]) -> dict[str, Any]:
    return build_keyboard(_fill_last_row(_dedupe(buttons)), callback_prefix="slvm")


def menu_keyboard() -> dict[str, Any]:
    return _build(MENU_BUTTONS)


def plain_keyboard() -> dict[str, Any]:
    """兜底键盘：认不出场景时给最常用的几个 + 菜单"""
    return _build(NOTICE_BUTTONS[:6] + [_menu_tail(2)])


def keyboard_for(result: dict[str, Any] | None) -> dict[str, Any]:
    """按场景挑键盘：先看路由标出来的 scene，再看结算模板，都没有就给通用结算"""
    result = result or {}
    key = str(result.get("scene") or "") or str(result.get("tmpl") or "")
    return _build(SCENE_BUTTONS.get(key) or NOTICE_BUTTONS)
