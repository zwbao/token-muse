"""Offline typesetting and vector-like chart primitives for Token Muse."""

from __future__ import annotations

import math
import re
from datetime import date
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .errors import InputError
from . import repo_qr
from .honors import BOUNDS, style, tier, title
from .pricing import brand, display, quote
from .report import DAY, ranked

ASSETS = Path(__file__).resolve().parents[2] / "assets"
WIDTH, HEIGHT = 1600, 1000
NAVY = "#172640"
INK = "#182F56"
BLUE = "#285DE7"
AQUA = "#17B4EA"
ORANGE = "#ED6A32"
MUTED = "#596F8E"
FADED = "#7086A3"
LINE = "#CDDEF1"
CLOUD = "#F1F8FF"
WHITE = "#FFFFFF"
RAMP = ["#C6EDFF", "#81D7FA", "#39B8F7", "#1688F6", "#205EDA", "#15368D"]
TYPES = {
    "nums": "Barlow-BlackItalic",
    "italic": "Barlow-ExtraBoldItalic",
    "bold": "Barlow-Bold",
    "text": "Barlow-SemiBold",
}


@lru_cache(maxsize=56)
def get_font(face, pixels):
    if isinstance(face, int):
        font = ImageFont.truetype(str(ASSETS / "fonts/NotoSansSC.ttf"), pixels)
        font.set_variation_by_axes([face])
        return font
    return ImageFont.truetype(str(ASSETS / "fonts" / (TYPES[face] + ".ttf")), pixels)


def compact(n, places=2):
    for base, unit in [
        (10**24, "秭"),
        (10**20, "垓"),
        (10**16, "京"),
        (10**12, "万亿"),
        (10**8, "亿"),
        (10**4, "万"),
    ]:
        if n >= base:
            label = f"{n / base:.{places}f}"
            # Avoid awarding a threshold by display rounding alone.
            for bound in (*BOUNDS, 10**19, 10**20, 10**24):
                if n < bound <= round(float(label) * base):
                    return f"<{bound / base:g}", unit
            return label, unit
    return f"{n:,.0f}", ""


def short(n, places=2):
    s, unit = compact(n, places)
    return s + (" " + unit if unit else "")


def stamp(d):
    return d.strftime("%m.%d")


def pct(n, total, digits=1):
    # 99.999% priced is still missing data. Keep exact 0 and 100 distinct.
    scale = 10 ** (digits + 2)
    if 0 < n * scale < total:
        return f"<{10**-digits:.{digits}f}%"
    if 0 < (total - n) * scale < total:
        return f">{100 - 10**-digits:.{digits}f}%"
    return f"{n / total:.{digits}%}"


def validate_handle(handle):
    if not handle:
        return ""
    clean = handle.removeprefix("@").strip()
    if not re.fullmatch(r"[\w.\-\u3400-\u9fff· ]{1,32}", clean, re.ASCII):
        raise InputError("署名可用 1 至 32 个中英文、数字、空格、点、横线和下划线")
    return "@" + clean


class Canvas:
    def __init__(self, scale, height=HEIGHT):
        self.s = scale
        self.im = Image.new("RGB", (int(WIDTH * scale), int(height * scale)), WHITE)
        self.d = ImageDraw.Draw(self.im)

    def xy(self, coords):
        return tuple(round(k * self.s) for k in coords)

    def poly(self, points, fill):
        self.d.polygon([self.xy(p) for p in points], fill)

    def line(self, points, fill=LINE, w=1):
        self.d.line([self.xy(p) for p in points], fill, max(1, round(w * self.s)), joint="curve")

    def box(self, xy, fill=None, radius=0, stroke=None, w=1):
        left, top, right, bottom = self.xy(xy)
        self.d.rounded_rectangle(
            (left, top, right - 1, bottom - 1),
            round(radius * self.s),
            fill,
            stroke,
            max(1, round(w * self.s)),
        )

    def dot(self, x, y, r, fill, stroke=None, w=1):
        self.d.ellipse(
            self.xy((x - r, y - r, x + r, y + r)), fill, stroke, max(1, round(w * self.s))
        )

    def txt(self, x, y, s, size, face=650, color=INK, align="l", cap=None, kern=0):
        """Positioned by visible ink bounds. Returns width in layout units."""
        s = str(s)
        if not s:
            return 0
        font = get_font(face, round(size * self.s))

        def measure():
            if not kern:
                return font.getbbox(s)
            starts = [
                round(sum(font.getlength(c) + kern * self.s for c in s[:i])) for i in range(len(s))
            ]
            boxes = [font.getbbox(c) for c in s]
            return (
                boxes[0][0],
                min(b[1] for b in boxes),
                starts[-1] + boxes[-1][2],
                max(b[3] for b in boxes),
            )

        x0, y0, x1, y1 = measure()
        if cap and (x1 - x0) > cap * self.s:
            font = get_font(face, max(9, math.floor(size * self.s * cap * self.s / (x1 - x0))))
            x0, y0, x1, y1 = measure()
        px = x * self.s - x0 - (x1 - x0) * {"l": 0, "r": 1, "c": 0.5}[align]
        py = y * self.s - (y1 + y0) / 2
        if kern:
            for ch in s:
                self.d.text((round(px), round(py)), ch, color, font=font)
                px += font.getlength(ch) + kern * self.s
        else:
            self.d.text((round(px), round(py)), s, color, font=font)
        return (x1 - x0) / self.s

    def star(self, x, y, r, col):
        self.poly(
            [
                (
                    x + math.cos(i * math.pi / 4) * r * (1 if i % 2 == 0 else 0.32),
                    y + math.sin(i * math.pi / 4) * r * (1 if i % 2 == 0 else 0.32),
                )
                for i in range(8)
            ],
            col,
        )

    def plane(self, x, y, size, fill=BLUE, light=AQUA):
        def pair(a, b):
            return x + a * size, y + b * size

        self.poly([pair(0, 0.34), pair(1, 0), pair(0.38, 0.53)], light)
        self.poly([pair(0.38, 0.53), pair(1, 0), pair(0.46, 0.87)], NAVY)
        self.poly([pair(0.46, 0.87), pair(0.52, 0.55), pair(0.68, 0.65)], light)
        self.poly([pair(0.44, 0.56), pair(1, 0), pair(0.83, 0.83)], fill)

    def icon(self, name, x, y, color=BLUE, scale=1):
        """Small bespoke marks, drawn on a 24-unit square."""

        def p(a, b):
            return x + (a - 12) * scale, y + (b - 12) * scale

        def path(points, w=2.15, fill=None):
            self.line([p(*q) for q in points], fill or color, w * scale)

        def poly(points):
            self.poly([p(*q) for q in points], color)

        def circ(a, b, r, fill=color):
            self.dot(*p(a, b), r * scale, fill)

        def box(left, t, r, b, h=0, filled=False):
            self.box(
                (*p(left, t), *p(r, b)), color if filled else None, h * scale, color, 2 * scale
            )

        if name == "cal":
            box(2, 4, 22, 22, 3)
            path([(2, 10), (22, 10)])
            for a in [7, 17]:
                path([(a, 1), (a, 7)], 2.3)
            path([(7, 15), (10.5, 18), (16, 12.5)], 2.2)
        elif name == "flame":
            poly(
                [
                    (13, 0),
                    (16, 5),
                    (16.6, 10),
                    (20, 7),
                    (22, 13),
                    (21, 17.6),
                    (18, 21),
                    (14, 23),
                    (9, 23),
                    (5, 21),
                    (2.7, 17),
                    (3, 12),
                    (5, 8.5),
                    (7, 13),
                    (9, 9.5),
                    (9.3, 6),
                ]
            )
            self.poly([p(12, 11), p(16, 17), p(15.5, 20), p(12, 22), p(9, 21), p(8, 18)], WHITE)
        elif name == "bolt":
            poly([(12, 1), (21, 1), (14, 10), (22, 10), (6, 24), (10.5, 14), (2, 14)])
        elif name == "avg":
            for a, b in [(1, 14), (8.8, 8), (16.6, 2)]:
                box(a, b, a + 5.6, 22, 1, True)
        elif name == "clock":
            self.dot(x, y, 10.4 * scale, None, color, 2.2 * scale)
            path([(12, 5.2), (12, 12), (17, 15)], 2.2)
        elif name == "cache":
            for z in (18, 12):
                path([(1, z - 2), (12, z + 3), (23, z - 2)], 2.4)
            poly([(0, 8), (12, 2), (24, 8), (12, 14)])
        elif name == "grid":
            for i in (1, 9, 17):
                for j in (1, 9, 17):
                    box(i, j, i + 5.7, j + 5.7, 1, True)
        elif name == "apps":
            for i in (1, 13.5):
                for j in (1, 13.5):
                    box(i, j, i + 9, j + 9, 2.1, True)
        elif name == "pulse":
            path([(1, 21), (1, 3)], 2.3)
            path([(0, 21), (23, 21)], 2.3)
            path([(5, 16), (10, 10), (14, 13), (22, 4)], 2.4)
            path([(16, 4), (22, 4), (22, 10)], 2.4)
        elif name == "models":
            self.star(*p(10, 13), 11.5 * scale, color)
            self.star(*p(19.5, 4.5), 4.4 * scale, color)
            self.star(*p(20, 19.5), 3 * scale, color)


def section(c, x, y, icon, title):
    c.icon(icon, x + 13, y, BLUE, 1.09)
    return 39 + c.txt(x + 39, y, title, 24, 850, NAVY)


def calendar(c, r):
    from bisect import bisect_right

    first = r.first - r.first.weekday() * DAY
    last = r.last
    # Keep a full calendar in the first months rather than stretching a few weeks.
    fixed = (last - first).days < 42 * 7
    if fixed:
        last = date(r.year, 12, 31)
    weeks = (last - first).days // 7 + 1
    lft, right = 92, 1554
    dx, dy, y0 = (right - lft) / weeks, 24.1, 563
    pos = section(c, 47, 514, "grid", "每日用量")
    c.txt(
        47 + pos + 18,
        515,
        f"{weeks} 周     /     {r.active} 天有用量     /     连续使用至少 7 天共 {r.long_runs} 次",
        18,
        600,
        MUTED,
        cap=604,
    )
    values = sorted(r.daily.values())
    marks = [values[int((len(values) - 1) * f)] for f in (0.15, 0.35, 0.55, 0.75, 0.9)]

    def cell(x, y, w, h, style):
        col = {None: "#EFF3F7", "trace": "#F1F5FA", "star": ORANGE}.get(style, style)
        c.box((x, y, x + w, y + h), col, 3.2)
        if style == "trace":
            for f in (0.55, 1, 1.45):
                c.line(
                    [
                        (x + max(0, f - 1) * w + 1, y + min(1, f) * h - 1),
                        (x + min(1, f) * w - 1, y + max(0, f - 1) * h + 1),
                    ],
                    "#B5C8DB",
                    1.8,
                )
        elif style == "star":
            c.star(x + w / 2, y + h / 2, min(w, h) * 0.39, WHITE)

    x = 821
    for name, k in [(f"无记录 {r.gaps} 天", None), (f"仅有活动 {len(r.traces)} 天", "trace")]:
        cell(x, 505, 20, 18, k)
        x += 29 + c.txt(x + 29, 514, name, 17, 550, MUTED) + 28
    c.txt(1200, 514, "少", 17, 600, MUTED)
    for j, color in enumerate(RAMP):
        cell(1227 + 25 * j, 505, 21, 18, color)
    c.txt(1384, 514, "多", 17, 600, MUTED)
    cell(1449, 505, 21, 18, "star")
    c.txt(1479, 514, "峰值日", 17, 650, MUTED)
    for month in range(1, last.month + 1):
        day = date(r.year, month, 1)
        col = (day - first).days // 7
        c.txt(lft + dx * col, 544, f"{month}月", 17, 680, FADED if day <= r.last else "#AEBECD")
    for j, label in [(0, "一"), (2, "三"), (4, "五"), (6, "日")]:
        c.txt(59, y0 + j * dy + 10.3, label, 16, 650, FADED, "c")
    for t in range((last - r.first).days + 1):
        d = r.first + t * DAY
        week, day = divmod((d - first).days, 7)
        x, y = lft + dx * week, y0 + dy * day
        if d > r.last:
            c.box((x, y, x + dx - 3.8, y + dy - 3.5), None, 3.2, "#E2EAF2")
            continue
        if d == r.peak:
            style = "star"
        elif d in r.daily:
            style = RAMP[bisect_right(marks, r.daily[d])]
        else:
            style = "trace" if d in r.traces else None
        cell(x, y, dx - 3.8, dy - 3.5, style)


def label_rows(name, face, cap):
    """Keep long identifiers legible without hiding release or route suffixes."""
    font = get_font(face, 15)
    if font.getlength(name) <= cap:
        return [name]
    split = [i + 1 for i, ch in enumerate(name[:-1]) if ch in " -"]
    if not split:
        return [name]
    cut = min(split, key=lambda i: max(font.getlength(name[:i].rstrip()), font.getlength(name[i:])))
    return [name[:cut].rstrip(), name[cut:]]


def identifier(c, x, y, name, cap):
    face = "bold" if name.isascii() else 680
    rows = label_rows(name, face, cap)
    if len(rows) == 1:
        c.txt(x, y, name, 22, face, NAVY, cap=cap)
    else:
        c.txt(x, y - 8, rows[0], 16, face, NAVY, cap=cap)
        c.txt(x, y + 8, rows[1], 16, face, NAVY, cap=cap)


def ranking(c, r, x, right, title, icon, counter):
    section(c, x, 786, icon, title)
    vals = ranked(counter)[:4]
    n = len(vals)
    for j, (name, value) in enumerate(vals):
        y = 806 + (148 / n) * (j + 0.5)
        col = BLUE if j == 0 else MUTED
        c.txt(x + 1, y, f"{j + 1:02d}", 20, "italic", col)
        name_cap = right - x - 40 - 93 - 117 - 8
        identifier(c, x + 40, y, name, name_cap)
        s = short(value)
        c.txt(right - 95, y, s, 19, 700, INK, "r", cap=117)
        c.txt(right, y, pct(value, r.total), 21, "bold", col, "r", cap=79)


def monthly(c, r, x, right):
    section(c, x, 786, "pulse", "月度用量")
    amount = max(r.months)
    c.txt(
        right,
        787,
        f"{r.top_month} 月最高   {short(amount)}",
        18,
        700,
        ORANGE,
        "r",
        cap=right - x - 150,
    )
    for k in range(3):
        y = 819 + 50 * k
        c.line([(x, y), (right, y)], "#E1EBF6", 1)
    dx = (right - x) / 12
    for m, n in enumerate(r.months, 1):
        x1 = x + (m - 0.5) * dx
        key = m == r.top_month
        if n > 0:
            h = max(1.15, 100 * n / amount)
            c.box((x1 - 12, 919 - h, x1 + 12, 920), ORANGE if key else "#57B8F8", min(4, h / 2))
            if h > 6:
                c.box((x1 - 12, 916, x1 + 12, 920), ORANGE if key else "#57B8F8")
        c.txt(x1, 941, f"{m:02d}", 17, "bold", ORANGE if key else FADED, "c")


ART = {
    "Claude": ("a0", "c0", "c2", "x0"),
    "GPT": ("a1", "c1", "c3", "x1"),
    "Grok": ("a2", "e3", "x2"),
    "DeepSeek": ("a3", "e1", "x3"),
    "Gemini": ("b0", "e0", "e2"),
    "Kimi": ("b1", "u0", "u1"),
    "GLM": ("b2", "u2", "u3"),
    "Qwen": ("b3", "v0", "v1"),
    "MiniMax": ("d0", "w0", "w1"),
    "豆包": ("t1", "t0", "t2", "t3"),
    "MiMo": ("d2", "v2", "v3"),
    "混元": ("d3", "w2", "w3"),
    "Llama": ("g0",),
    "Mistral": ("g1",),
    "Gemma": ("g2",),
    "StepFun": ("g3",),
    "Meta Muse": ("h0",),
    "Nemotron": ("h1",),
    "Phi": ("h2",),
    "Composer": ("h3",),
    "文心": ("i0",),
    "Ling": ("i1",),
    "讯飞星火": ("i2",),
    "Yi": ("i3",),
    "Cohere": ("j0",),
    "Perplexity": ("j1",),
    "Amazon": ("j2",),
    "Granite": ("j3",),
    "Aion": ("k0",),
    "Sakana": ("k1",),
    "Inkling": ("k2",),
    "Solar": ("k3",),
    "Hermes": ("l0",),
    "Liquid": ("l1",),
    "百川": ("l2",),
    "Reflection": ("l3",),
    "Jamba": ("m0",),
    "KAT": ("m1",),
    "LongCat": ("m2",),
    "Macaron": ("m3",),
    "TheDrummer": ("n0",),
    "Bonsai": ("n1",),
    "Perceptron": ("n2",),
    "Schematron": ("n3",),
    "Reka": ("o0",),
    "Relace": ("o1",),
    "Morph": ("o2",),
    "Juice": ("o3",),
    "DaisyRose": ("p0",),
    "Mi:dm": ("p1",),
    "Ripple": ("p2",),
    "Motif": ("p3",),
    "Particle": ("q0",),
    "Glimpse": ("q1",),
    "Fireworks": ("q2",),
    "Palmyra": ("q3",),
    "UI-TARS": ("r0",),
    "Dolphin": ("r1",),
    "Chimera": ("r2",),
    "Lunaris": ("r3",),
    "MythoMax": ("s0",),
    "ScaleDown": ("s1",),
    "Flint": ("s2",),
    "Trinity": ("s3",),
}


def cast(r, mode):
    if mode == "family":
        ranked_ids = [(k, k, v) for k, v in ranked(r.models)[:3]]
    else:
        ranked_ids = [(display(k), brand(k), v) for k, v in ranked(r.version_totals)[:3]]
    seen, result = {}, []
    for name, group, count in ranked_ids:
        variants = ART.get(group, ())
        j = seen.get(group, 0)
        # If a family has fewer than three expressions, keep the right identity
        # and add a small comic accent to the repeat instead of changing ranks.
        if len(variants) > 3 and len(ranked_ids) == 1:
            sprite = variants[3]  # Solo partner, special pose
        elif j < len(variants):
            sprite = variants[j]
        elif variants:
            sprite = variants[0] + ("!" if j == 1 else "?")
        else:
            sprite = f"f{len(result)}"
        result.append((name, group, count, sprite))
        seen[group] = j + 1
    return result


def caption(r, mode="model"):
    """Opt-in sharing copy. Deliberately omit the handle, client names and costs."""
    award, note = title(r)
    opening = f"{r.year} 年，我的 Agent 跑了 {short(r.total)} Token，解锁「{award}」。"
    if r.sample:
        opening = "【模拟数据】" + opening
    peak = r.daily[r.peak]
    gap = 10**11 - r.total
    if award == "千亿预备役" and 0.9 * peak <= gap <= 1.1 * peak:
        remainder = gap - peak
        note = f"光是 {r.peak.month} 月 {r.peak.day} 日就用了 {short(peak)}。那天要是能过两遍，"
        if remainder > 0:
            if remainder >= 10**8:
                left = "约 " + short(remainder)
            elif remainder >= 10**6:
                left = f"约 {remainder / 10_000:,.0f} 万"
            else:
                left = f" {remainder:,}"
            note += f"离千亿就只差{left} Token 了"
        else:
            note += "就能凑够一千亿了"
    habit = style(r)[0]
    lines = [opening, f"年度打法是「{habit}」。{note}。"]
    squad = cast(r, mode)
    names = [row[0] for row in squad]
    families = [row[1] for row in squad]
    if len(names) == 3 and families[0] and families[0] == families[1]:
        if families[1] == families[2]:
            finish = f"{families[0]} 一家包揽前三"
        else:
            finish = f"{families[0]} 包揽冠亚军，{names[2]} 拿了季军"
    elif len(names) == 3:
        finish = f"年度前三是 {names[0]}、{names[1]} 和 {names[2]}"
    elif len(names) == 2:
        finish = f"{names[0]} 夺冠，{names[1]} 拿了亚军"
    elif names:
        finish = f"我的年度搭档是 {names[0]}"
    else:
        finish = ""
    if finish:
        lines.append(finish + "。你家谁戴皇冠？")
    return "\n".join(lines) + "\n"


# Slightly off-center gutters in some sheets. Use the empty strip between
# stickers so the neighboring hair or sleeve never appears in another seat.
# X cuts for the top / bottom rows, Y cuts for the left / right columns.
GUTTERS = {
    "a": (619, 631, 627, 627),
    "b": (628, 628, 617, 625),
    "e": (627, 630, 627, 627),
    "f": (627, 627, 626, 625),
    "n": (627, 605, 627, 626),
    "q": (627, 617, 627, 627),
    "t": (627, 627, 617, 617),
    "u": (627, 627, 619, 621),
    "x": (621, 632, 627, 621),
}


def figure(c, x, floor, size, sprite):
    # Draw the selected atlas tile; source bitmaps remain untouched.
    with Image.open(ASSETS / f"team-{sprite[0]}.png") as atlas:
        row, col = divmod(int(sprite[1]), 2)
        w, h = atlas.width // 2, atlas.height // 2
        cuts = GUTTERS.get(sprite[0], (w, w, h, h))
        midx, midy = cuts[row], cuts[2 + col]
        bounds = (
            midx if col else 0,
            midy if row else 0,
            atlas.width if col else midx,
            atlas.height if row else midy,
        )
        tile = atlas.crop(bounds)
        ratio = size * c.s / max(tile.size)
        tile = tile.resize(tuple(round(v * ratio) for v in tile.size), Image.Resampling.LANCZOS)
        c.im.paste(tile, (round(x * c.s - tile.width / 2), round(floor * c.s - tile.height)), tile)


def crown(c, x, y, angle=-0.27):
    def p(a, b):
        return (
            x + a * math.cos(angle) - b * math.sin(angle),
            y + a * math.sin(angle) + b * math.cos(angle),
        )

    points = [p(-16, 11), p(-23, -12), p(-8, -5), p(0, -20), p(9, -5), p(23, -12), p(16, 11)]
    c.poly(points, "#FFD053")
    c.line(points + [points[0]], NAVY, 2.7)
    c.line([p(-17, 5), p(17, 5)], NAVY, 2.3)
    for a, b in [(-23, -12), (0, -20), (23, -12)]:
        c.dot(*p(a, b), 3.8, "#FFBB31", NAVY, 2)


def team(c, r, mode):
    squad = cast(r, mode)
    if not squad:
        figure(c, 1196, 271, 190, "f3")
        c.txt(1196, 297, "日志未标明可识别的型号", 20, 700, MUTED, "c")
        return
    spots = {1: [1200], 2: [1065, 1335], 3: [1196, 946, 1445]}[len(squad)]
    for j in range(len(squad) - 1, -1, -1):
        name, _, amount, sprite = squad[j]
        if mode == "family":
            name += f"  {pct(amount, r.total)}"
        x = spots[j]
        s = 207 if j == 0 else 174
        b = 273
        if j == 0:
            c.star(x + 107, 99, 12, "#FFB631")
            c.star(x + 119, 117, 5.5, "#FFB631")
            c.star(x - 112, 135, 7, "#FFB631")
        figure(c, x, b, s, sprite)
        if j == 0:
            crown(c, x - 76, 96, -0.48)
        elif sprite.endswith(("!", "?")):
            ex = x + (72 if j == 2 else -72)
            c.dot(ex, 118, 21, WHITE, NAVY, 2.5)
            c.txt(
                ex,
                118,
                "!!" if sprite[-1] == "!" else "…",
                26,
                "nums" if sprite[-1] == "!" else 900,
                BLUE,
                "c",
            )
        tag = f"#{j + 1}"
        w = 34
        face = "bold" if name.isascii() else 750
        ink = get_font(face, round(22 * c.s)).getbbox(name)
        dx = min(170, (ink[2] - ink[0]) / c.s)
        rows = label_rows(name, face, 170)
        if len(rows) > 1:
            dx = min(170, max(get_font(face, 16).getlength(row) for row in rows))
        left = x - (dx + 43) / 2
        c.box((left, b + 6, left + w, b + 33), "#FFCF55" if j == 0 else "#E3EAF4", 7)
        c.txt(left + w / 2, b + 19, tag, 19, "italic", NAVY, "c")
        identifier(c, left + 43, b + 19, name, 170)


def money(amount, decimals=0):
    if 0 < amount * 100 < 1:
        return "<$0.01"
    if amount < 100:
        decimals = 2
    for unit, suffix in ((10**18, "E"), (10**15, "P"), (10**12, "T"), (10**9, "B"), (10**6, "M")):
        if amount >= unit:
            return f"${amount / unit:,.2f}{suffix}"
    return f"${amount:,.{decimals}f}"


def header(c, r, handle, estimate, mode):
    c.box((0, 0, 1600, 55), "#F5F8FC")
    c.line([(0, 55), (1600, 55)], LINE, 1.3)
    c.plane(46, 14, 32)
    c.txt(89, 27, "TOKEN MUSE", 26, "nums", NAVY, kern=0.5)
    c.line([(262, 17), (262, 38)], "#C6D2E1", 1.5)
    c.txt(281, 27, str(r.year), 25, "italic", BLUE)
    c.txt(349, 27, "年度图鉴", 19, 800, NAVY)
    c.txt(
        1553,
        27,
        r.first.strftime("%Y.%m.%d") + "    —    " + r.last.strftime("%Y.%m.%d"),
        21,
        "bold",
        MUTED,
        "r",
    )
    c.line([(1267, 18), (1267, 37)], "#C6D2E1", 1.3)
    lead = "示例数据     /     " if r.sample else ""
    c.txt(
        1241,
        27,
        lead + f"{len(r.clients)} 款工具     ·     {len(r.version_totals)} 个模型",
        18,
        650,
        MUTED,
        "r",
        cap=540,
    )
    name = validate_handle(handle) or ("@demo" if r.sample else "我的年度记录")
    w = c.txt(47, 108, name, 48, "bold" if name.isascii() else 820, NAVY, cap=420)
    award, note = title(r)
    x = 47 + w + 21
    chip = 125 + len(award) * 23
    c.box((x, 86, x + chip, 130), "#FFE186", 10)
    c.star(x + 20, 108, 11, NAVY)
    c.txt(x + 37, 108, f"Lv.{tier(r.total).number:02d}", 21, "italic", NAVY)
    c.line([(x + 92, 97), (x + 92, 119)], "#CEAA42", 1.4)
    c.txt(x + 106, 108, award, 23, 850, NAVY)
    width = c.txt(49, 161, style(r)[0], 21, 800, INK)
    c.dot(61 + width, 161, 2.5, FADED)
    c.txt(74 + width, 161, note, 21, 610, MUTED, cap=705 - width)
    num, unit = compact(r.total)
    w = c.txt(43, 235, num, 111, "nums", BLUE, cap=312 if unit else 350, kern=-2)
    if unit:
        c.txt(55 + w, 252, unit, 37, 900, BLUE, cap=64)
    c.txt(48, 302, "Token 总量", 20, 690, MUTED)
    c.line([(438, 206), (438, 314)], LINE, 1.5)
    dollar = money(estimate.value) if estimate.covered else "—"
    c.txt(474, 236, dollar, 91, "italic", NAVY, cap=323, kern=-1.5)
    costnote = (
        f"API 标价折算   ·   覆盖 {pct(estimate.covered, r.total, 2)}"
        if estimate.covered
        else "API 标价折算   ·   缺少对应单价"
    )
    c.txt(478, 302, costnote, 19, 670, MUTED, cap=327)
    team(c, r, mode)


def metrics(c, r, quote):
    c.box((0, 341, 1600, 479), "#F3F7FE")
    c.line([(0, 341), (1600, 341)], LINE)
    c.line([(0, 478), (1600, 478)], LINE)
    week = "一二三四五六日"
    best = r.weekdays.index(max(r.weekdays))
    if r.active_bins:
        hours = r.active_bins / 12
        activity = (
            "clock",
            "Agent 活跃时长",
            f"{hours:,.0f}" if hours > 10 else f"{hours:.1f}",
            "h",
            f"{short(r.records)} 条计量记录",
        )
    else:
        activity = ("cal", "有用量记录", str(r.active), "天", f"统计区间共 {r.days} 天")
    cards = [
        (
            "avg",
            "活跃日均用量",
            *compact(r.total / r.active),
            f"{money(quote.value / r.active, 2)} / 天"
            if quote.covered
            else f"共 {r.active} 个活跃日",
        ),
        (
            "bolt",
            "单日峰值",
            *compact(r.daily[r.peak]),
            f"{r.peak.month} 月 {r.peak.day} 日   周{week[r.peak.weekday()]}",
        ),
        ("flame", "最长连用", str(r.streak), "天", "   —   ".join(stamp(d) for d in r.chain)),
        activity,
        (
            "cal",
            "周末用量占比",
            pct(sum(r.weekdays[5:]), r.total),
            "",
            f"周{week[best]}最高   {pct(r.weekdays[best], r.total)}",
        ),
    ]
    for j, (icon, label, value, unit, sub) in enumerate(cards):
        x = 48 + 310 * j
        col = ORANGE if j == 1 else NAVY
        if j:
            c.line([(x - 39, 365), (x - 39, 456)], "#C9DAEB", 1.4)
        c.icon(icon, x + 12, 370, ORANGE if j == 1 else BLUE, 0.94)
        c.txt(x + 34, 370, label, 19, 690, MUTED)
        w = c.txt(x - 1, 411, value, 49, "italic", col, cap=195)
        if unit:
            c.txt(x + w + 8, 418, unit, 22, 780, col)
        c.txt(x, 453, sub, 18, 570, MUTED, cap=245)


def profile(c, r, q, x, right):
    section(c, x, 786, "cache", "缓存与工具")
    i, read, out = r.totals
    hit = pct(read, i + read) if i + read else "—"
    mult = f"{(i + read) / i:.1f}×" if i else "—"
    name, n = ranked(r.clients)[0]
    diff = money(abs(q.saved)) if q.covered else "—"
    rows = [
        ("输入缓存占比", hit),
        ("输入复用倍数", mult),
        ("缓存节省估算" if q.saved >= 0 else "缓存额外折算", diff),
        ("主力工具", f"{name}   {pct(n, r.total)}"),
    ]
    for j, (key, val) in enumerate(rows):
        y = 824 + 37 * j
        label = c.txt(x, y, key, 19, 590, MUTED, cap=222)
        c.txt(
            right,
            y,
            val,
            22,
            "bold" if val.isascii() else 700,
            BLUE if j == 0 else NAVY,
            "r",
            cap=right - x - label - 12,
        )


def footer(c, r):
    c.box((0, 963, 1600, 1000), "#F1F5FB")
    end = r.end.strftime("%Y.%m.%d %H:%M")
    offset = r.end.strftime("%z")
    tz = (
        "UTC" + offset[0] + str(int(offset[1:3])) + (":" + offset[3:] if offset[3:] != "00" else "")
    )
    note = f"截至 {end} {tz}"
    if r.parts:
        if r.earliest_end != r.end:
            between = " / " if len(r.parts) == 2 else " 至 "
            label = "分别截至" if len(r.parts) == 2 else "截止范围"
            tz = tz if r.earliest_end.utcoffset() == r.end.utcoffset() else r.tz_name
            note = f"{label} {r.earliest_end:%m.%d %H:%M}{between}{r.end:%m.%d %H:%M} {tz}"
        note = f"{len(r.parts)} 份记录 · " + note
    if r.evaluations[0]:
        note += f" · 含 {r.evaluations[0]:,} 次评测"
    if r.active_bins:
        note += " · 活跃按 5 分钟去重"
    note += " · 按 API 美元标价估算"
    if r.sample:
        note = "示例数据 · " + note
    c.txt(47, 981, note, 16, 550, MUTED, cap=855)
    c.txt(
        1553,
        981,
        f"其余输入 {short(r.totals[0])}       缓存读取 {short(r.totals[1])}       模型输出 {short(r.totals[2])}",
        16,
        630,
        MUTED,
        "r",
        cap=675,
    )


def render(r, handle="", scale=2, mode="model", rates=None, *, qr=True):
    r.finish()
    validate_handle(handle)
    c = Canvas(max(3, scale))
    q = quote(r.versions, rates)
    header(c, r, handle, q, mode)
    metrics(c, r, q)
    calendar(c, r)
    c.line([(47, 750), (1553, 750)])
    dividers = (511, 964, 1378) if qr else (540, 1060)
    columns = ((47, 481), (542, 932), (996, 1347)) if qr else ((47, 502), (578, 1022), (1098, 1553))
    for x in dividers:
        c.line([(x, 775), (x, 937)])
    if r.version_totals:
        ranking(
            c,
            r,
            *columns[0],
            "模型排行",
            "models",
            {display(k): v for k, v in r.version_totals.items()},
        )
    else:
        ranking(c, r, *columns[0], "工具排行", "apps", r.clients)
    monthly(c, r, *columns[1])
    profile(c, r, q, *columns[2])
    if qr:
        c.plane(1412, 935, 22)
        c.txt(1442, 945, "扫码做同款", 20, 800, BLUE)
    footer(c, r)
    image = c.im
    if c.s > scale:
        image = c.im.resize((WIDTH * scale, HEIGHT * scale), Image.Resampling.LANCZOS)
    if qr:
        repo_qr.stamp(image, scale, 1476, 844, NAVY)
    return image


def gallery(scale=1):
    """Public character index. No report, log access or user identifiers."""
    columns = 8
    rows = math.ceil(len(ART) / columns)
    height = 126 + rows * 184
    c = Canvas(max(2, scale), height)
    c.box((0, 0, WIDTH, 86), "#F3F7FE")
    c.plane(44, 22, 42)
    c.txt(103, 43, "TOKEN MUSE", 34, "nums", NAVY, kern=0.5)
    c.line([(325, 27), (325, 60)], LINE, 2)
    c.txt(352, 43, "角色图鉴", 27, 900, BLUE)
    c.txt(1550, 43, f"{len(ART)} 个家族    /    谁在你的前三名？", 22, 750, MUTED, "r")
    for i, (label, variants) in enumerate(ART.items()):
        row, col = divmod(i, columns)
        x = 128 + 192 * col
        y = 105 + row * 184
        if row and col == 0:
            c.line([(45, y - 11), (1555, y - 11)], "#E3ECF6", 1)
        figure(c, x, y + 132, 130, variants[0])
        c.txt(x, y + 151, label, 22, "bold" if label.isascii() else 780, NAVY, "c", cap=174)
    if c.s == scale:
        return c.im
    return c.im.resize((WIDTH * scale, height * scale), Image.Resampling.LANCZOS)
