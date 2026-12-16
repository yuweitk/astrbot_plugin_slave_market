"""个人与社交域指令：打工 / 抢劫 / 赎身。

群聊限定校验由 base.install() 统一处理（Route.group_only 默认 True）。
"""

from .base import Route, gid_of, is_admin, nickname_of, resolve_target, uid_of

P = r"^[！!]?"


async def work(ctx, event):
    """打工赚钱：没有奴隶自己打工，有奴隶则让奴隶打工。"""
    return await ctx.service.work(
        gid_of(event), uid_of(event), nickname_of(event), is_admin(event)
    )


async def rob(ctx, event):
    """抢劫群友金币（可指定目标，未指定则随机；失败会被罚款）。"""
    # 不写目标时保持原有「随机抢劫」；写了却认不出才报错
    target, error = await resolve_target(
        ctx,
        event,
        "抢劫",
        "ui_usage_rob_target",
        "请 @ 要抢劫的群友，或输入对方昵称 / ID",
        missing_ok=True,
    )
    if error:
        return error
    return await ctx.service.rob(
        gid_of(event), uid_of(event), nickname_of(event), target
    )


async def buyback(ctx, event):
    """以双倍身价买回自己的自由身。"""
    return await ctx.service.buyback(gid_of(event), uid_of(event), nickname_of(event))


ROUTES = [
    Route(P + r"(一键)?(打工|工作)$", "cmd_work", "打工赚钱", work),
    Route(P + r"(抢劫|打劫)([\s@\d]|$)", "cmd_rob", "抢劫群友金币", rob),
    Route(P + r"赎身$", "cmd_buyback", "以双倍身价买回自己的自由身", buyback),
]
