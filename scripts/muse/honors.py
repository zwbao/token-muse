"""Transparent, deterministic titles. Each is paired with a checkable observation."""

from __future__ import annotations

from .report import ranked


def title(r):
    peak = r.daily[r.peak]
    share = max(r.models.values(), default=0) / r.total
    weekend = sum(r.weekdays[5:]) / r.total
    hot = sum(sorted(r.daily.values(), reverse=True)[:3]) / r.total
    reuse = r.totals[1] / r.total
    # Prefer rare milestones over common usage habits.
    if r.total >= 10**12:
        return "万亿俱乐部", f"累计用量达到 {r.total / 10**12:.2f} 万亿"
    if r.total >= 10**11:
        return "千亿俱乐部", f"累计用量达到 {r.total / 10**11:.2f} 个千亿"
    if 9 * 10**10 <= r.total < 10**11:
        gap = 10**11 - r.total
        if gap >= 10**6 and 0.01 <= gap / peak < 100:
            return "千亿预备役", f"离千亿还差 {gap / 10**8:.2f} 亿，约合 {gap / peak:.2f} 个峰值日"
        return "千亿预备役", f"离千亿还差 {gap:,} 个 Token"
    if r.streak >= 100:
        return "百日全勤生", f"连续 {r.streak} 天都留下了用量记录"
    if r.active >= 300:
        return "年度常驻嘉宾", f"今年已有 {r.active} 天和 AI 一起开工"
    if r.active == 1:
        return "初次组队", f"{r.peak.month} 月 {r.peak.day} 日，留下了第一天的记录"
    if r.active < 7:
        return "新番开播", f"首个活跃日是 {min(r.daily).month} 月 {min(r.daily).day} 日"
    if weekend >= 0.52:
        return "周末特攻队", f"周六和周日用掉了全年 {weekend:.1%} 的 Token"
    if hot > 0.55:
        return "极限爆发流", f"用量最高的三天占全年 {hot:.1%}"
    if r.active >= 20 and share >= 0.92:
        return "单推人", f"{ranked(r.models)[0][0]} 一家就占了 {share:.1%}"
    if len(r.clients) >= 8:
        return "工具收藏家", f"今年有 {len(r.clients)} 款工具留下了用量记录"
    if r.streak >= 30:
        return "连载不停更", f"最长连续 {r.streak} 天都有用量"
    if reuse > 0.90:
        return "缓存大户", f"缓存读取占了全部 Token 的 {reuse:.1%}"
    if len(r.models) >= 5:
        return "全明星领队", f"组过 {len(r.models)} 个模型家族的队"
    if r.active >= 50:
        return "日常搭档", f"今年已有 {r.active} 个活跃日"
    return "灵感捕手", f"最忙的一天是 {r.peak.month} 月 {r.peak.day} 日"
