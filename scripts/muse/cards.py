"""Four native portrait layouts for one offline annual report."""

from __future__ import annotations

from bisect import bisect_right
from datetime import date

from PIL import Image, ImageDraw

from . import repo_qr
from .honors import style, tier
from .poster import (
    ART,
    BLUE,
    INK,
    MUTED,
    NAVY,
    ORANGE,
    RAMP,
    WHITE,
    Canvas,
    cast,
    compact,
    crown,
    figure,
    get_font,
    label_rows,
    money,
    pct,
    short,
    stamp,
    validate_handle,
)
from .pricing import brand, display
from .report import DAY, ranked

CARD_NAMES = ("01-年度图鉴.png", "02-主力阵容.png", "03-活跃日历.png", "04-用量折算.png")
WIDTH, HEIGHT = 720, 960
PAPER = "#FAFCFF"
PALE = "#EAF2FF"
RULE = "#CFDCF0"
GOLD = "#FFDA59"
CYAN = "#17B5EB"
TANGERINE = "#FF723B"


class Card(Canvas):
    def __init__(self, scale):
        self.s = max(scale, 3)
        self.im = Image.new("RGB", (WIDTH * self.s, HEIGHT * self.s), PAPER)
        self.d = ImageDraw.Draw(self.im)

    def oval(self, coords, fill=None, outline=None, width=1):
        self.d.ellipse(self.xy(coords), fill, outline, max(1, round(self.s * width)))

    def ribbon(self, x, y, width, h, color):
        self.poly([(x + 12, y), (x + width, y), (x + width - 12, y + h), (x, y + h)], color)

    def dots(self, x, y, cols, rows, shade="#BFD9FF"):
        for row in range(rows):
            for col in range(cols):
                radius = 1.75 - 0.85 * ((col + row) / (cols + rows))
                self.dot(x + 10 * col, y + 10 * row, radius, shade)


def frame(c, r, handle, index):
    c.plane(38, 27, 30)
    c.txt(77, 42, "TOKEN MUSE", 27, "nums", NAVY, kern=0.35)
    c.line([(245, 29), (245, 55)], RULE, 2)
    c.txt(263, 42, r.year, 25, "italic", BLUE)
    if r.sample:
        c.txt(346, 42, "示例数据", 17, 760, ORANGE)
    elif r.parts:
        c.txt(341, 42, f"合并 {len(r.parts)} 份", 17, 700, MUTED, cap=77)
    name = validate_handle(handle) or ("@demo" if r.sample else "我的年度记录")
    c.txt(681, 42, name, 24, "bold" if name.isascii() else 760, INK, "r", cap=253)
    c.line([(39, 72), (681, 72)], RULE, 1.25)
    c.line([(39, 905), (681, 905)], RULE, 1.25)
    c.txt(40, 932, f"{r.first:%Y.%m.%d}   —   {r.last:%m.%d}", 21, "bold", MUTED)
    for j in range(len(CARD_NAMES)):
        x = 308 + 28 * j
        c.box((x, 929, x + 21, 935), BLUE if j == index else RULE, 3)
    c.txt(679, 931, f"{index + 1:02d}   /   04", 22, "italic", BLUE, "r")


def section(c, icon, text, y):
    c.icon(icon, 53, y, BLUE, 1.02)
    c.txt(77, y, text, 23, 820, INK)


def values(c, cells, top):
    """Three equally spaced facts. Keep the unit attached to its number."""
    n = len(cells)
    spacing = 652 / n
    for j, (label, value, color) in enumerate(cells):
        x = 34 + (j + 0.5) * spacing
        if j:
            left = x - spacing / 2
            c.line([(left, top + 3), (left, top + 70)], RULE, 1.5)
        c.txt(
            x,
            top + 19,
            value,
            41 if value.isascii() else 32,
            "italic" if value.isascii() else 920,
            color,
            "c",
            cap=spacing - 17,
        )
        c.txt(x, top + 62, label, 19, 670, MUTED, "c", cap=spacing - 8)


def model_text(c, x, y, name, cap, color, size):
    face = "bold" if name.isascii() else 800
    lines = label_rows(name, face, cap * 0.79)
    if len(lines) == 1:
        c.txt(x, y, name, size, face, color, "c", cap=cap)
    else:
        for k, line in enumerate(lines):
            c.txt(x, y - 10 + k * 20, line, 19, face, color, "c", cap=cap)


def cover(c, r, squad, q):
    c.txt(360, 123, "我的 AI 年度图鉴", 43, 900, NAVY, "c")
    c.star(162, 126, 9, GOLD)
    c.star(558, 121, 10, GOLD)
    number, unit = compact(r.total)
    face = get_font("nums", 151 * c.s)
    ext = face.getbbox(number)
    width = min((ext[2] - ext[0]) / c.s, 499 if len(unit) <= 1 else 466)
    label_w = 83 if len(unit) <= 1 else 112
    left = (WIDTH - (width + 12 + label_w)) / 2
    c.txt(left, 232, number, 151, "nums", BLUE, cap=width)
    if unit:
        c.txt(left + width + 15, 223, unit, 51, 950, BLUE, cap=label_w)
    c.txt(left + width + 15, 270 if unit else 251, "TOKEN", 27, "italic", BLUE, cap=label_w)
    lv = tier(r.total)
    habit = style(r)[0]
    n = 159 + len(lv.name) * 26 + len(habit) * 23
    start = (WIDTH - n) / 2
    c.ribbon(start, 315, n, 50, GOLD)
    c.star(start + 31, 340, 10, NAVY)
    c.txt(start + 49, 340, f"Lv.{lv.number:02d}", 24, "italic", NAVY)
    c.txt(start + 114, 340, lv.name, 25, 900, NAVY)
    divider = start + 123 + len(lv.name) * 26
    c.line([(divider, 328), (divider, 352)], "#B28B28", 1.5)
    c.txt(divider + 13, 340, habit, 21, 770, NAVY)

    # The avatars sit in one stage rather than three cropped profile photos.
    c.oval((-150, 427, 870, 936), PALE)
    c.oval((-186, 412, 906, 968), None, "#D2E4FF", 1.8)
    c.box((0, 650, WIDTH, HEIGHT), PAPER)
    for x in (28, 610):
        c.dots(x, 494, 9, 11)
    for x, y, s, col in (
        (75, 449, 11, BLUE),
        (107, 429, 6, CYAN),
        (652, 457, 12, GOLD),
        (618, 431, 6, CYAN),
        (500, 408, 9, BLUE),
        (490, 387, 4, BLUE),
    ):
        c.star(x, y, s, col)

    if not squad:
        tool, amount = ranked(r.clients)[0]
        squad = [("工具 · " + tool, "", amount, "f3")]
    count = len(squad)
    centers = {1: (360,), 2: (218, 510), 3: (360, 133, 587)}[count]
    for j in reversed(range(count)):
        x = centers[j]
        size = (254 if count == 3 else 266) if j == 0 else (195 if count == 3 else 218)
        sprite = squad[j][3]
        figure(c, x, (638 if not j else 663), size, sprite)
        if sprite.endswith(("!", "?")):
            ex = x + (76 if j == 2 else -76)
            c.dot(ex, 493, 20, WHITE, NAVY, 2)
            c.txt(ex, 493, sprite[-1] * 2, 23, "nums", BLUE, "c")
    crown(c, centers[0] - 80, 412, -0.4)
    for j in reversed(range(count)):
        x = centers[j]
        name, _, total, _ = squad[j]
        w = (238 if not j else 205) if count == 3 else (278 if count == 2 else 355)
        y = 626 if not j else 650
        c.box((x - w / 2, y, x + w / 2, 752), BLUE if not j else "#DFECFF", 15)
        c.box((x - 29, y - 15, x + 29, y + 16), [GOLD, "#BED2EE", "#FFC49C"][j], 9)
        c.txt(x, y, f"#{j + 1}", 23, "italic", NAVY, "c")
        model_text(
            c, x, 671 if not j else 690, name, w - 18, WHITE if not j else NAVY, 26 if not j else 23
        )
        c.txt(
            x,
            718 if not j else 730,
            pct(total, r.total),
            39 if not j else 29,
            "italic",
            WHITE if not j else INK,
            "c",
        )
    cost = money(q.value) if q.covered else "—"
    label = f"API 估价 · {pct(q.covered, r.total, 2)}" if q.covered else "暂无参考单价"
    values(
        c,
        [
            ("活跃天数", f"{r.active} 天", NAVY),
            (label, cost, BLUE),
            ("最长连续使用", f"{r.streak} 天", NAVY),
        ],
        794,
    )


def lead(c, sprite):
    """A different reaction per page, drawn from the same roster as the cover."""
    c.oval((505, 95, 666, 252), PALE)
    c.dots(605, 110, 7, 8)
    c.star(510, 137, 10, GOLD)
    c.star(489, 161, 5, BLUE)
    figure(c, 592, 251, 166, sprite)


def reaction(squad, index):
    if not squad:
        return ("f1", "f2", "f3")[index]
    chosen = squad[index % len(squad)]
    variants = ART.get(chosen[1], (chosen[3],))
    if index == 0 and chosen[1] == "GPT":
        return "x1"
    return variants[(2, 1, 3)[index] % len(variants)]


def lineup(c, r, squad, mode):
    section(c, "models", "年度主力阵容", 115)
    lead(c, reaction(squad, 0))
    tools_only = not r.version_totals
    if tools_only:
        headline = "最常用的工具"
        rows = [(k, None, v, "f" + str(j % 4)) for j, (k, v) in enumerate(ranked(r.clients)[:5])]
    else:
        if mode == "family":
            rows = [(k, k, v, ART[k][0]) for k, v in ranked(r.models)[:5]]
        else:
            rows = list(squad)
            for k, v in ranked(r.version_totals)[3:5]:
                family = brand(k)
                poses = ART[family]
                used = sum(1 for row in rows if row[1] == family)
                rows.append((display(k), family, v, poses[used % len(poses)]))
        top = rows[0][1]
        if len(rows) >= 3 and rows[1][1] == rows[2][1] == top:
            headline = f"{top} 包揽前三"
        elif len(rows) >= 2 and rows[1][1] == top:
            headline = f"{top} 包揽前二"
        else:
            headline = f"{top} 夺冠"
    c.txt(39, 177, headline, 48, 920, NAVY, cap=450)
    n = min(len(rows), 3)
    frac = pct(sum(x[2] for x in rows[:n]), r.total)
    overall = (
        len(r.clients)
        if tools_only
        else len(r.models)
        if mode == "family"
        else len(r.version_totals)
    )
    group = "款工具" if tools_only else "个家族" if mode == "family" else "个型号"
    desc = (
        "第一名" if n == 1 else "前两名" if n == 2 else "前三名"
    ) + f"占全年 {frac}   ·   共 {overall} {group}"
    c.txt(41, 232, desc, 21, 690, MUTED, cap=451)
    top_y, bottom = 270, 686
    c.line([(40, top_y), (680, top_y)], RULE, 1.3)
    dy = {1: 126, 2: 116, 3: 100}.get(len(rows), (bottom - top_y) / len(rows))
    for i, (name, _, total, sprite) in enumerate(rows):
        mid = top_y + (i + 0.5) * dy
        color = BLUE if not i else INK
        c.txt(40, mid, f"{i + 1:02d}", 23, "italic", BLUE if i == 0 else MUTED)
        size = min(78, dy - 15)
        figure(c, 114, mid + size / 2, size, sprite)
        face = "bold" if name.isascii() else 750
        text = label_rows(name, face, 210)
        if len(text) == 1:
            c.txt(166, mid - 11, name, 26, face, NAVY, cap=268)
        else:
            for j, part in enumerate(text):
                c.txt(166, mid - 23 + j * 20, part, 19, face, NAVY, cap=268)
        c.txt(572, mid - 11, short(total), 22, 740, INK, "r", cap=127)
        c.txt(680, mid - 11, pct(total, r.total), 26, "italic", color, "r", cap=94)
        c.box((166, mid + 15, 680, mid + 24), PALE, 5)
        c.box(
            (166, mid + 15, 166 + max(4, 514 * total / rows[0][2]), mid + 24),
            BLUE if not i else "#6AA9FA",
            5,
        )

    tail = top_y + dy * len(rows)
    if len(rows) <= 3:
        mid = (tail + 9 + 675) / 2
        c.box((40, tail + 9, 680, 675), PALE, 16)
        since = f"{min(r.daily):%Y.%m.%d}"
        if len(rows) == 1:
            c.star(93, mid - 71, 17, GOLD)
            c.star(283, mid - 84, 8, BLUE)
            figure(c, 193, mid + 107, 216, reaction(squad, 1))
            c.txt(462, mid - 72, "今年首个活跃日", 21, 660, MUTED, "c")
            c.txt(462, mid - 28, since, 42, "italic", BLUE, "c")
            c.line([(339, mid + 12), (585, mid + 12)], RULE, 1.5)
            c.txt(462, mid + 61, f"计量记录  {r.records:,} 条", 23, 750, NAVY, "c", cap=347)
        else:
            c.line([(360, mid - 29), (360, mid + 29)], RULE, 1.5)
            for x, label, value in (
                (200, "今年首个活跃日", since),
                (520, "计量记录", f"{r.records:,} 条"),
            ):
                c.txt(x, mid - 19, label, 19, 660, MUTED, "c")
                c.txt(
                    x, mid + 16, value, 30, "bold" if value.isascii() else 820, BLUE, "c", cap=292
                )

    c.line([(40, 695), (680, 695)], RULE, 1.3)
    if tools_only:
        section(c, "apps", "工具记录", 730)
        c.txt(41, 790, "这些记录没有标明具体型号", 30, 850, INK, cap=620)
        c.txt(41, 842, "已按工具统计用量，未估算模型费用。", 22, 620, MUTED)
        return
    section(c, "apps", "常用工具", 730)
    c.txt(679, 730, f"共 {len(r.clients)} 款", 20, 670, MUTED, "r")
    clients = ranked(r.clients)[:3]
    for i, (name, total) in enumerate(clients):
        y = 756 + (i + 0.5) * 129 / len(clients)
        c.txt(41, y, f"{i + 1:02d}", 20, "italic", BLUE if not i else MUTED)
        c.txt(86, y, name, 24, "bold" if name.isascii() else 760, NAVY, cap=300)
        c.txt(568, y, short(total), 21, 690, INK, "r", cap=146)
        c.txt(680, y, pct(total, r.total), 25, "bold", BLUE if not i else INK, "r", cap=94)


def day_grid(c, r):
    """Each civil date appears once, including on the June–July week boundary."""
    ordered = sorted(r.daily.values())
    cuts = [ordered[int((len(ordered) - 1) * f)] for f in (0.15, 0.35, 0.55, 0.75, 0.9)]

    def cell(x, y, state, w=18.8, h=15.8):
        if state == "next":
            c.box((x, y, x + w, y + h), None, 2.4, "#E0E7F1")
            return
        fill = {"gap": "#E6ECF4", "trace": "#ECF1F8", "peak": TANGERINE}.get(state, state)
        c.box((x, y, x + w, y + h), fill, 2.8)
        if state == "trace":
            for f in (0.56, 1.14):
                c.line(
                    [
                        (x + max(0, f - 1) * w + 1, y + min(1, f) * h - 1),
                        (x + min(1, f) * w - 1, y + max(0, f - 1) * h + 1),
                    ],
                    "#B5C5DA",
                    1.45,
                )
        if state == "peak":
            c.star(x + w / 2, y + h / 2, 6, WHITE)

    # 28 columns cover all leap-year and weekday combinations.
    dx, dy, left = 21.7, 18.4, 75
    for half in (0, 1):
        start = date(r.year, 1 + half * 6, 1)
        stop = date(r.year, 6, 30) if not half else date(r.year, 12, 31)
        monday = start - start.weekday() * DAY
        top = 291 + half * 168
        for m in range(start.month, start.month + 6):
            dt = date(r.year, m, 1)
            col = (dt - monday).days // 7
            c.txt(
                left + dx * col, top - 20, f"{m}月", 17, 700, MUTED if dt <= r.last else "#9EAFC8"
            )
        for j, dname in [(0, "一"), (2, "三"), (4, "五"), (6, "日")]:
            c.txt(50, top + dy * j + 7.8, dname, 15, 650, MUTED, "c")
        for off in range((stop - start).days + 1):
            d = start + off * DAY
            x, y = divmod((d - monday).days, 7)
            if d > r.last:
                color = "next"
            elif d == r.peak:
                color = "peak"
            elif d in r.daily:
                color = RAMP[bisect_right(cuts, r.daily[d])]
            else:
                color = "trace" if d in r.traces else "gap"
            cell(left + x * dx, top + y * dy, color)

    y = 605
    cell(41, y - 8, "gap")
    c.txt(67, y, f"无记录 {r.gaps} 天", 16, 600, MUTED)
    cell(189, y - 8, "trace")
    c.txt(215, y, f"仅活动 {len(r.traces)} 天", 16, 600, MUTED)
    cell(344, y - 8, "peak")
    c.txt(369, y, "峰值日", 16, 600, MUTED)
    c.txt(477, y, "少", 17, 660, MUTED)
    for j, color in enumerate(RAMP):
        cell(505 + 24 * j, y - 8, color)
    c.txt(662, y, "多", 17, 660, MUTED)


def calendar_card(c, r, squad):
    section(c, "grid", "年度活跃日历", 115)
    lead(c, reaction(squad, 1))
    c.txt(39, 175, f"有 {r.active} 天在用 AI", 48, 920, NAVY, cap=438)
    if not r.active_bins:
        duration = f"{r.records:,} 条计量记录"
    elif r.active_bins < 12:
        duration = f"活跃约 {r.active_bins * 5} 分钟"
    else:
        duration = f"活跃约 {r.active_bins / 12:,.1f} 小时"
    c.txt(41, 226, f"最长连用 {r.streak} 天   ·   {duration}", 22, 710, BLUE, cap=450)
    day_grid(c, r)
    c.line([(40, 639), (680, 639)], RULE, 1.3)
    section(c, "pulse", "月度用量", 667)
    peak = max(r.months)
    c.txt(680, 667, f"{r.top_month} 月最高   {short(peak)}", 21, 720, ORANGE, "r", cap=420)
    for y in (698, 731, 764):
        c.line([(42, y), (678, y)], RULE)
    for i, amount in enumerate(r.months):
        x = 42 + (i + 0.5) * 53
        if amount:
            h = max(2, 66 * amount / peak)
            col = TANGERINE if i + 1 == r.top_month else "#55B4FF"
            c.box((x - 15, 764 - h, x + 15, 765), col, min(4, h / 2))
            if h >= 5:
                c.box((x - 15, 761, x + 15, 765), col)
        c.txt(x, 783, f"{i + 1:02d}", 17, "bold", MUTED, "c")
    values(
        c,
        [
            (stamp(r.peak) + " 单日峰值", short(r.daily[r.peak]), ORANGE),
            ("活跃日均用量", short(r.total / r.active), INK),
            ("周末用量占比", pct(sum(r.weekdays[5:]), r.total), INK),
        ],
        813,
    )


def costs(c, r, squad, q, qr):
    section(c, "cache", "按 API 标价折算", 115)
    lead(c, reaction(squad, 2))
    dollars = money(q.value, 2) if q.covered else "暂无报价"
    c.txt(38, 177, dollars, 77 if q.covered else 49, "nums" if q.covered else 900, BLUE, cap=442)
    cover = pct(q.covered, r.total, 2)
    c.txt(41, 238, f"覆盖 {cover} 用量   ·   估价不等于实付", 20, 630, MUTED, cap=450)
    c.line([(40, 268), (680, 268)], RULE, 1.3)
    section(c, "avg", "Token 构成", 305)
    c.txt(680, 305, "总计  " + short(r.total), 22, 780, INK, "r", cap=350)
    i, read, out = r.totals
    write = sum(v[2] for v in r.versions.values())
    items = [
        ("缓存读取", read, BLUE),
        ("普通输入", i - write, CYAN),
        ("缓存写入", write, "#825DE1"),
        ("模型输出", out, TANGERINE),
    ]
    # One exact 100% bar. Rounding occurs only at cumulative boundaries.
    pos = 0
    for _, value, color in items:
        start = pos
        pos += value
        if round(pos / r.total * 640 * c.s) > round(start / r.total * 640 * c.s):
            c.box((40 + start / r.total * 640, 337, 40 + pos / r.total * 640, 364), color)
    for j, (title, val, color) in enumerate(items):
        y = 398 + j * 44
        c.box((42, y - 7, 56, y + 7), color, 4)
        c.txt(72, y, title, 21, 650, INK)
        c.txt(536, y, short(val), 23, 730, NAVY, "r", cap=262)
        c.txt(680, y, pct(val, r.total), 24, "bold", BLUE if j == 0 else NAVY, "r")
    c.line([(40, 561), (680, 561)], RULE, 1.3)
    hit = pct(read, i + read) if i + read else "—"
    reuse = f"{(i + read) / i:.1f}×" if i else "—"
    diff = money(abs(q.saved)) if q.covered else "—"
    values(
        c,
        [
            ("输入缓存占比", hit, BLUE),
            ("输入复用倍数", reuse, NAVY),
            ("缓存节省估算" if q.saved >= 0 else "缓存额外折算", diff, NAVY),
        ],
        588,
    )
    c.box((36, 692, 684, 887), NAVY, 21)
    if qr:
        c.plane(64, 728, 37, "#719DFF", "#68D7FF")
        c.txt(114, 747, "扫码做同款", 33, 900, WHITE)
        c.txt(65, 798, "复制仓库首页的一句话，发给 Codex", 21, 640, WHITE, cap=403)
        c.txt(66, 845, "github.com/zwbao/token-muse", 22, "bold", "#A6C8FF")
        c.box((496, 706, 664, 874), WHITE, 15)
    else:
        c.txt(66, 738, "活跃日均折算", 23, 760, WHITE)
        c.txt(
            65,
            799,
            money(q.value / r.active, 2) if q.covered else "—",
            54,
            "italic",
            WHITE,
            cap=540,
        )
        note = (
            f"有 {short(r.total - q.covered)} Token 未计入金额"
            if q.covered < r.total
            else "全部用量均有参考单价"
        )
        c.txt(66, 852, note, 19, 640, "#A6C8FF")


def render_card(index, r, handle, scale, mode, estimate, *, qr=True):
    """Render one numbered page. No data collection or external assets."""
    c = Card(scale)
    squad = cast(r, mode)
    if index == 0:
        cover(c, r, squad, estimate)
    elif index == 1:
        lineup(c, r, squad, mode)
    elif index == 2:
        calendar_card(c, r, squad)
    elif index == 3:
        costs(c, r, squad, estimate, qr)
    else:
        raise ValueError("invalid page")
    frame(c, r, handle, index)
    result = c.im
    if c.s != scale:
        result = result.resize((WIDTH * scale, HEIGHT * scale), Image.Resampling.LANCZOS)
    if index == 3 and qr:
        repo_qr.stamp(result, scale, 580, 790, NAVY, module=4)
    return result
