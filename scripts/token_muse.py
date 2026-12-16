#!/usr/bin/env python3
"""Build an annual overview and four portrait cards from the same local report."""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import sys
import tempfile
from contextlib import ExitStack, contextmanager
from pathlib import Path

from muse.errors import InputError
from muse.honors import style, tier, title
from muse.pricing import DEFAULT, book, coverage, quote, reason
from muse.report import SOURCE_NAMES, Report, demo

sys.dont_write_bytecode = True


def arguments():
    p = argparse.ArgumentParser(
        description="Token Muse | 在本地统计 Agent 用量，一次生成 1 张横图和 4 张小红书竖图"
    )
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--demo", action="store_true", help="仅使用内置模拟数据")
    mode.add_argument("--input", type=Path, help="仅读取本地快照 JSON、合并包 ZIP 或日汇总 CSV")
    mode.add_argument("--baseline", type=Path, help="保留已有快照，仅追加截止时刻之后的日志")
    p.add_argument(
        "--merge",
        type=Path,
        action="append",
        default=[],
        help="合并另一个独立设备的 JSON 快照或 ZIP。可重复指定，配合 --input 时不扫描本机",
    )
    p.add_argument("--year", type=int, help="本地日历年，默认今年")
    p.add_argument("--tz", help="时区，如 Asia/Taipei 或 +08:00，默认本机")
    p.add_argument("--until", help="截止时刻，ISO 8601，右端点不含")
    p.add_argument("--handle", help="公开署名，默认不读取系统用户名")
    p.add_argument(
        "--squad", choices=["model", "family"], default="model", help="角色按模型版本或家族前三组合"
    )
    p.add_argument("--sources", help="限定扫描来源，用英文逗号分隔")
    mode.add_argument("--gallery", action="store_true", help="只画所有家族角色，不扫描日志")
    mode.add_argument(
        "--coverage", action="store_true", help="仅检查内置型号的本地价表覆盖情况，不扫描日志"
    )
    mode.add_argument("--list-sources", action="store_true", help="列出适配器后退出")
    p.add_argument("--home", type=Path, help="指定本地日志根目录，默认为当前用户目录")
    p.add_argument("--rates", type=Path, help="完整的本地美元价表 JSON")
    p.add_argument(
        "--out", "-o", type=Path, help="横版 PNG 路径，同时生成同名的「-小红书」套图目录"
    )
    p.add_argument(
        "--scale",
        type=int,
        choices=(1, 2, 3),
        default=2,
        help="横版 1600×1000 与竖版 720×960 的整数倍率，默认 2",
    )
    p.add_argument("--export", type=Path, help="另存私人 JSON 快照，可含用于多机去重的五分钟时段")
    p.add_argument("--audit", type=Path, help="可选，另存按型号分列计数与费用的 CSV")
    p.add_argument("--caption", type=Path, help="可选，另存不含署名和金额的中文配文 TXT")
    p.add_argument("--no-qr", action="store_true", help="隐藏指向项目 GitHub 安装说明的二维码")
    p.add_argument("--stats", action="store_true", help="在本地终端额外打印统计 JSON")
    p.add_argument("--force", action="store_true", help="替换同名输出文件")
    p.add_argument(
        "--archives",
        action="store_true",
        help="可选核对本地 TokScale 与 CC Switch 中的 Claude Code 历史用量",
    )
    return p.parse_args()


def obtain(a, external=()):
    if a.demo or a.input:
        if a.archives or a.home or a.sources is not None:
            raise InputError("示例和导入模式不能同时扫描日志")
        csv_file = a.input and a.input.suffix.lower() == ".csv"
        if not csv_file and (a.year is not None or a.tz or a.until):
            raise InputError("示例和 JSON 快照使用自带的日期、年份和时区")
        if a.demo:
            return demo(), None
        if csv_file:
            return Report(a.year, a.tz, a.until).read_csv(a.input), None
        return Report.load(a.input), None
    from muse.collect import collect

    base = Report.load(a.baseline) if a.baseline else None
    ref = base or (external[0] if external else None)
    year = a.year if a.year is not None else (ref.year if ref else None)
    tz = a.tz or (ref.tz_name if ref else None)
    until = a.until
    if external and not until:
        ends = [r.end for r in external]
        if base:
            ends.append(base.end)
        until = max(ends).isoformat()
    report = Report(year, tz, until)
    sources = {x.strip() for x in a.sources.split(",")} if a.sources is not None else None
    reader = collect(report, a.home or Path.home(), sources, base, a.archives)
    if reader.warnings:
        if any(k.endswith("/zstd_missing") for k in reader.warnings):
            print(
                "当前 Python 缺少 Zstandard，部分压缩日志未读取。可使用 Python 3.14+ 或 zstandard。",
                file=sys.stderr,
            )
        print(
            "扫描提示（只含类别和次数） " + json.dumps(reader.warnings, sort_keys=True),
            file=sys.stderr,
        )
    return report.finish(), reader


def audit(r, estimate, rates):
    buf = io.StringIO(newline="")
    w = csv.writer(buf)
    w.writerow(
        [
            "模型标识",
            "普通输入",
            "缓存读取",
            "缓存写入",
            "输出",
            "合计",
            "输入单价",
            "读取单价",
            "写入单价",
            "输出单价",
            "API 折算 USD",
            "缓存节省 USD",
            "价表日期",
            "计价状态",
            "价格来源",
            "参考链接",
            "缺价原因",
        ]
    )
    card = book(rates) if rates else DEFAULT
    prices = card["rates"]
    for key, total, amount, saved in sorted(estimate.breakdown, key=lambda row: -row[1]):
        if rates:
            source, url = ("本地自定义", "") if key in prices else ("", "")
        else:
            source, url = card["sources"].get(card["origin"].get(key), ("", ""))
        why = reason(key, r.versions[key], card)
        status = "未计价" if why else "明确免费" if not any(prices[key]) else "已计价"
        w.writerow(
            [
                key,
                *r.versions[key],
                total,
                *prices.get(key, ("",) * 4),
                format(amount, "f") if amount is not None else "",
                format(saved, "f") if saved is not None else "",
                estimate.prices_as_of,
                status,
                source,
                url,
                why,
            ]
        )
    return buf.getvalue().encode("utf-8-sig")


def output_check(a, targets):
    paths = set()
    sources = {p.resolve() for p in (a.input, a.baseline, a.rates, *a.merge) if p}
    for file, ext in targets:
        if not file:
            continue
        path = file.resolve()
        if path.suffix.lower() != ext:
            raise InputError(f"输出扩展名应为 {ext}")
        if (
            path in sources
            or path in paths
            or file.is_symlink()
            or file.exists()
            and not file.is_file()
        ):
            raise InputError("输出须为独立普通文件，不能与输入相同或指向链接")
        if not a.force and file.exists():
            raise InputError("同名文件已存在。请换用新文件名或显式使用 --force")
        paths.add(path)


@contextmanager
def output(p, replace):
    p.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile(dir=p.parent, prefix=".token-muse-", delete=False) as f:
        tmp = Path(f.name)
    try:
        yield tmp
        if replace:
            os.replace(tmp, p)
        else:
            try:
                os.link(tmp, p)
            except FileExistsError:
                raise InputError("生成期间同名文件已存在，未覆盖") from None
    finally:
        tmp.unlink(missing_ok=True)


def main():
    a = arguments()
    if a.merge and (
        a.demo
        or a.gallery
        or a.list_sources
        or a.coverage
        or (a.input and a.input.suffix.lower() == ".csv")
    ):
        raise InputError("多机合并需要本机记录或 JSON 快照，不支持示例、CSV 或工具查询")
    if a.coverage:
        print(
            json.dumps(
                coverage(book(a.rates) if a.rates else DEFAULT), ensure_ascii=False, indent=2
            )
        )
        return
    if a.list_sources:
        print("\n".join(f"{k:<14} {v}" for k, v in SOURCE_NAMES.items()))
        return
    from muse.poster import caption, cast, gallery, render, validate_handle
    from muse.cards import CARD_NAMES, render_card
    from muse.merge import combine

    if a.gallery:
        if any((a.export, a.caption, a.audit, a.stats, a.home, a.sources, a.archives)):
            raise InputError("角色图鉴模式不读取日志，也不导出用量")
        target = a.out or Path("Token-Muse-characters.png")
        output_check(a, [(target, ".png")])
        with output(target, a.force) as temp:
            gallery(a.scale).save(temp, format="PNG", compress_level=7)
        print("已在本机生成角色图鉴。")
        return
    validate_handle(a.handle)
    book(a.rates)
    sidecars = [(a.export, ".json"), (a.audit, ".csv"), (a.caption, ".txt")]

    def targets(target):
        folder = target.with_name(target.stem + "-小红书")
        if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
            raise InputError("竖图输出目录应为普通目录")
        pages = [folder / name for name in CARD_NAMES]
        output_check(a, [(path, ".png") for path in (target, *pages)] + sidecars)
        return pages

    if a.out:
        targets(a.out)
    else:
        output_check(a, sidecars)
    external = [Report.load(path) for path in a.merge]
    r, reader = obtain(a, external)
    if external:
        r = combine([r, *external])
        print("已按独立来源合并。快照不含会话 ID，无法识别局部同步的对话。", file=sys.stderr)
        if r.earliest_end != r.end:
            print("各来源截止时刻不同，保留各自已有记录。", file=sys.stderr)
    if r.time_unknown:
        print("部分记录缺少完整时段编号，合并图只展示活跃天数。", file=sys.stderr)
    target = a.out or Path(f"Token-Muse-{'demo' if r.sample else r.year}.png")
    pages = targets(target)
    estimate = quote(r.versions, a.rates)
    # Finish all five images before committing any output. A failed render
    # leaves earlier exports untouched, including during --force updates.
    with ExitStack() as files:

        def stage(path):
            return files.enter_context(output(path, a.force))

        img = render(r, a.handle, a.scale, a.squad, a.rates, qr=not a.no_qr)
        img.save(stage(target), format="PNG", compress_level=7)
        for index, page in enumerate(pages):
            card = render_card(index, r, a.handle, a.scale, a.squad, estimate, qr=not a.no_qr)
            card.save(stage(page), format="PNG", compress_level=7)
        if a.export:
            stage(a.export).write_text(
                json.dumps(r.snapshot(), ensure_ascii=False, separators=(",", ":")) + "\n",
                encoding="utf-8",
            )
        if a.audit:
            stage(a.audit).write_bytes(audit(r, estimate, a.rates))
        if a.caption:
            stage(a.caption).write_text(caption(r, a.squad), encoding="utf-8")
    if a.stats:
        stats = {
            "year": r.year,
            "timezone": r.tz_name,
            "until_exclusive": r.end.isoformat(),
            "total": r.total,
            "input_excluding_read": r.totals[0],
            "cache_read": r.totals[1],
            "output": r.totals[2],
            "clients": len(r.clients),
            "models": len(r.version_totals),
            "counted_days": r.active,
            "activity_only": len(r.traces),
            "unobserved": r.gaps,
            "active_5min_bins": r.active_bins,
            "records": r.records,
            "streak": r.streak,
            "peak_day": str(r.peak),
            "peak_tokens": r.daily[r.peak],
            "estimated_usd": round(float(estimate.value), 9) if estimate.covered else None,
            "priced_tokens": estimate.covered,
            "unpriced_tokens": r.total - estimate.covered,
            "estimated_cache_savings_usd": round(float(estimate.saved), 9)
            if estimate.covered
            else None,
            "title": title(r)[0],
            "level": tier(r.total).number,
            "next_threshold": tier(r.total).next_threshold,
            "playstyle": style(r)[0],
            "priced_rows": sum(v is not None for _, _, v, _ in estimate.breakdown),
            "unpriced_rows": sum(v is None for _, _, v, _ in estimate.breakdown),
            "squad": [row[0] for row in cast(r, a.squad)],
            "sample": r.sample,
            "snapshot_count": len(r.parts) or 1,
            "earliest_until": r.earliest_end.isoformat(),
            "time_unknown": r.time_unknown,
            "portrait_count": len(pages),
        }
        if reader:
            stats["kept"] = reader.kept
            stats["issues"] = reader.warnings
        print(json.dumps(stats, ensure_ascii=False))
    else:
        print(
            f"已生成 1 张横版（{img.width} × {img.height}）和 {len(pages)} 张小红书竖版（{card.width} × {card.height}）。"
        )


def entry():
    try:
        main()
    except ModuleNotFoundError as e:
        print(
            "缺少 Pillow。请使用装有 Pillow 的 Python 3.10+。"
            if e.name == "PIL"
            else "本地运行环境缺少依赖。请检查 Python 安装。",
            file=sys.stderr,
        )
        return 2
    except (
        IOError,
        RuntimeError,
        UnicodeError,
        csv.Error,
        json.JSONDecodeError,
        KeyError,
        TypeError,
        IndexError,
        AttributeError,
        ValueError,
        ArithmeticError,
    ) as e:
        # Parser and system exceptions may contain paths or snippets of transcripts.
        if isinstance(e, InputError):
            print(str(e), file=sys.stderr)
        else:
            print("无法生成。请检查本地文件权限、输入格式与计数。未输出原始记录。", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(entry())
