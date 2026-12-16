"""Two independent awards, earned from local totals and daily activity only."""

from __future__ import annotations

from bisect import bisect_right
from typing import NamedTuple

from .report import ranked


# Inclusive lower bounds. Integer comparisons keep near misses below the next badge.
LEVELS = (
    (1, "萌新报到"),
    (10**3, "灵感点火员"),
    (10**4, "万级见习生"),
    (10**5, "十万练习生"),
    (10**6, "百万主理人"),
    (10**7, "千万制作人"),
    (10**8, "破亿玩家"),
    (10**9, "十亿调度员"),
    (10**10, "百亿指挥官"),
    (9 * 10**10, "千亿预备役"),
    (10**11, "千亿俱乐部"),
    (10**12, "万亿俱乐部"),
    (10**13, "十万亿舰长"),
    (10**14, "百万亿领航员"),
    (10**15, "千万亿总指挥"),
    (10**16, "京级开拓者"),
    (10**17, "十京造星师"),
    (10**18, "百京造物主"),
)
BOUNDS = tuple(n for n, _ in LEVELS)


class Tier(NamedTuple):
    number: int
    name: str
    next_threshold: int | None


def tier(total):
    if total < 1:
        raise ValueError("至少需要一个 Token 才能授予称号")
    index = bisect_right(BOUNDS, total)
    return Tier(index, LEVELS[index - 1][1], BOUNDS[index] if index < len(LEVELS) else None)


def style(r):
    """One verifiable habit. Short histories cannot earn long-term patterns."""
    peak = r.peak
    if r.active == 1:
        return "初次组队", f"{peak.month} 月 {peak.day} 日，留下了今年第一天的记录"
    if r.active < 7:
        start = min(r.daily)
        return "新番开播", f"从 {start.month} 月 {start.day} 日起，已经活跃了 {r.active} 天"
    if r.streak >= 100:
        return "百日全勤生", f"连续 {r.streak} 天都留下了用量记录"
    if r.active >= 300:
        return "年度常驻嘉宾", f"今年已有 {r.active} 天和 AI 一起开工"
    weekend = sum(r.weekdays[5:]) / r.total
    if weekend >= 0.52:
        return "周末特攻队", f"周六和周日用掉了全年 {weekend:.1%} 的 Token"
    if weekend == 0 and r.active >= 20:
        return "双休守护者", f"{r.active} 个活跃日都在周一到周五"
    hot = sum(sorted(r.daily.values(), reverse=True)[:3]) / r.total
    if hot > 0.55:
        return "极限爆发流", f"用量最高的三天占全年 {hot:.1%}"
    top = ranked(r.models)
    if r.active >= 20 and top and top[0][1] * 100 >= r.total * 92:
        return "单推人", f"{top[0][0]} 一家就占了 {top[0][1] / r.total:.1%}"
    if len(top) >= 3 and top[2][1] * 5 >= r.total and top[0][1] * 5 <= r.total * 2:
        return "端水大师", "前三个家族各占 " + "、".join(f"{v / r.total:.1%}" for _, v in top[:3])
    if len(r.clients) >= 8:
        return "工具收藏家", f"今年有 {len(r.clients)} 款工具留下了用量记录"
    if r.streak >= 30:
        return "连载不停更", f"最长连续 {r.streak} 天都有用量"
    if r.totals[1] * 10 > r.total * 9:
        return "缓存大户", f"缓存读取占了全部 Token 的 {r.totals[1] / r.total:.1%}"
    if len(top) >= 5:
        return "全明星领队", f"今年和 {len(top)} 个模型家族组过队"
    if r.active >= 50:
        return "日常搭档", f"今年已有 {r.active} 个活跃日"
    return "灵感捕手", f"最忙的一天是 {peak.month} 月 {peak.day} 日"


def title(r):
    """Use a milestone when a second peak day would make a good story."""
    level = tier(r.total)
    _, note = style(r)
    if level.name == "千亿预备役":
        gap = level.next_threshold - r.total
        peak = r.daily[r.peak]
        if gap >= 10**6 and 0.01 <= gap / peak < 100:
            note = f"离千亿还差 {gap / 10**8:.2f} 亿，约合 {gap / peak:.2f} 个峰值日"
        else:
            note = f"离千亿还差 {gap:,} 个 Token"
    return level.name, note
