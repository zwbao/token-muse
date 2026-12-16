"""The privacy boundary. Only dates, counters and coarse categories reach the artwork."""

from __future__ import annotations

import csv
import json
import os
import re
import zipfile
import zlib
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from random import Random
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .errors import InputError
from .pricing import KNOWN, OTHER, brand, canonical

DAY = timedelta(days=1)
UNKNOWN = "其他或未标明"
SOURCE_NAMES = {
    "claude": "Claude Code",
    "cowork": "Claude Cowork",
    "codex": "Codex",
    "gemini": "Gemini CLI",
    "opencode": "OpenCode",
    "deepseek": "DeepSeek Harness",
    "grok": "Grok",
    "kimi": "Kimi Code",
    "pi": "Pi",
    "openclaw": "OpenClaw",
    "qclaw": "QClaw",
    "feynman": "Feynman",
    "s2f": "S2F",
    "proma": "Proma",
    "zcode": "ZCode",
    "science": "Claude Science",
    "workbuddy": "WorkBuddy",
    "cursor": "Cursor",
    "antigravity": "Antigravity CLI",
}
CSV_KEYS = ("date", "client", "input", "cache_read", "output")


def zone(name):
    if isinstance(name, str) and re.fullmatch(r"[+-]\d\d:\d\d", name):
        h, m = map(int, name[1:].split(":"))
        if h < 24 and m < 60:
            return timezone((1 if name[0] == "+" else -1) * timedelta(hours=h, minutes=m))
    if name in ("UTC", "Etc/UTC", "Z"):
        return timezone.utc
    try:
        return ZoneInfo(name)
    except (ValueError, KeyError, TypeError, ZoneInfoNotFoundError, OSError) as exc:
        raise InputError("未知时区。可用 Asia/Taipei、UTC 或 +08:00") from exc


def local_zone():
    candidates = [os.environ.get("TZ")]
    try:
        loc = str(Path("/etc/localtime").resolve())
        if "/zoneinfo/" in loc:
            candidates.append(loc.split("/zoneinfo/", 1)[1])
        if Path("/etc/timezone").is_file():
            candidates.append(Path("/etc/timezone").read_text("utf-8").strip())
    except (OSError, UnicodeError):
        pass
    for name in filter(None, candidates):
        try:
            zone(name)
            return name
        except ValueError:
            pass
    return datetime.now().astimezone().isoformat()[-6:]


def period(year=None, tz_name=None, until=None):
    name = tz_name or local_zone()
    z = zone(name)
    now = datetime.now(z)
    end = None
    if until:
        try:
            end = datetime.fromisoformat(until.replace("Z", "+00:00"))
        except (ValueError, AttributeError):
            raise InputError("截止时刻需要 ISO 时间，例如 2026-12-16T08:00") from None
        end = end.replace(tzinfo=z) if end.tzinfo is None else end.astimezone(z)
        end = datetime.fromtimestamp(end.timestamp(), z)
    if year is None:
        year = (end - timedelta(microseconds=1)).year if end else now.year
    if type(year) is not int or not 1970 <= year <= 9998:
        raise InputError("年份需要是 1970 至 9998 的整数")
    start = datetime(year, 1, 1, tzinfo=z)
    stop = datetime(year + 1, 1, 1, tzinfo=z)
    end = end or min(now, stop)
    if not start < end <= stop:
        raise InputError("截止时刻须在所选年度之内，最晚为下一年 1 月 1 日零点")
    return year, name, start, end


def uint(n):
    if type(n) is not int or not 0 <= n <= 10**21:
        raise InputError("用量必须是非负整数")
    return n


def label(text):
    if not isinstance(text, str) or not re.fullmatch(
        r"[A-Za-z0-9\u3400-\u9fff][A-Za-z0-9 \u3400-\u9fff+_./·()-]{0,39}", text
    ):
        raise InputError("统计分类应为 1 至 40 位中英文、数字或常用连接符")
    return text


def ranked(counts):
    return sorted(counts.items(), key=lambda row: (-row[1], row[0]))


class Report:
    def __init__(self, year=None, tz_name=None, until=None):
        self.year, self.tz_name, self.start, self.end = period(year, tz_name, until)
        self.first = self.start.date()
        self.last = (self.end - timedelta(microseconds=1)).date()
        self.rows = defaultdict(lambda: [0, 0, 0])
        self.versions = defaultdict(lambda: [0, 0, 0, 0])
        self.records = 0
        self._earlier_bins = 0
        self._bins = set()
        self.time_unknown = False
        self.parts = ()
        self.earliest_end = self.end
        self.traces = set()
        self.evaluations = (0, 0)
        self.sample = False

    def key(self, raw):
        d = date.fromisoformat(raw) if isinstance(raw, str) else raw
        if type(d) is not date or not self.first <= d <= self.last:
            raise InputError("数据行日期超出统计区间")
        return d

    @property
    def active_bins(self):
        return 0 if self.time_unknown else self._earlier_bins + len(self._bins)

    @property
    def tail(self):
        return not self.time_unknown and int(self.end.timestamp() // 300) in self._bins

    def add(self, d, client, inp, cache, out, model=OTHER, *, write=0, ts_ms=None):
        d = self.key(d)
        stats = (uint(inp), uint(cache), uint(out))
        if not sum(stats):
            return
        row = self.rows[d, client]
        for idx, n in enumerate(stats):
            row[idx] += n
        if uint(write) > inp:
            raise InputError("缓存写入不能大于其余输入")
        vector = self.versions[canonical(model)]
        for idx, n in enumerate((inp - write, cache, write, out)):
            vector[idx] += n
        self.records += 1
        if ts_ms is not None:
            self._bins.add(int(ts_ms // 300000))

    def add_base(self, base):
        if (
            (self.year, self.tz_name) != (base.year, base.tz_name)
            or self.end < base.end
            or base.sample
        ):
            raise InputError("基线须为同一年度、同一时区的非示例快照，且不能晚于截止时间")
        if self.rows:
            raise InputError("请在扫描前载入基线")
        for k, counts in base.rows.items():
            self.rows[k] = counts[:]
        for k, vals in base.versions.items():
            self.versions[k] = vals[:]
        self.records = base.records
        self._earlier_bins = base._earlier_bins
        self._bins = base._bins.copy()
        self.time_unknown = base.time_unknown
        self.parts = base.parts
        if self.parts:
            self.earliest_end = base.earliest_end
        self.traces.update(base.traces)
        self.evaluations = base.evaluations

    def finish(self):
        if not self.rows:
            raise InputError("所选区间没有可核对的正用量。可检查来源、日期，或用 --demo 预览")
        self.daily, self.clients = Counter(), Counter()
        self.totals = [0, 0, 0]
        self.months = [0] * 12
        for (d, client), stats in self.rows.items():
            label(client)
            amount = sum(uint(n) for n in stats)
            self.daily[d] += amount
            self.clients[client] += amount
            self.months[d.month - 1] += amount
            for j, n in enumerate(stats):
                self.totals[j] += n
        self.total = sum(self.totals)
        self.models = Counter()
        self.version_totals = Counter()
        self.weekdays = [0] * 7
        for d, amount in self.daily.items():
            self.weekdays[d.weekday()] += amount
        control = [0, 0, 0]
        for key, vals in self.versions.items():
            if key not in KNOWN and key != OTHER:
                raise InputError("快照含未知模型标识，请检查本地版本与价表")
            i, r, w, o = (uint(v) for v in vals)
            if not sum(vals):
                continue
            control[0] += i + w
            control[1] += r
            control[2] += o
            if key != OTHER:
                self.version_totals[key] += sum(vals)
                self.models[brand(key) or UNKNOWN] += sum(vals)
        if self.totals != control:
            raise InputError("模型分类与日汇总的输入、读取或输出不一致")
        if (
            not len(self.rows) <= uint(self.records) <= self.total
            or not 0 <= self.active_bins <= self.records
        ):
            raise InputError("快照记录数或活跃时段异常")
        runs, tokens = self.evaluations
        if (
            not isinstance(self.sample, bool)
            or uint(tokens) > self.total
            or bool(uint(runs)) != bool(tokens)
        ):
            raise InputError("快照附注与总计不符")
        self.traces.difference_update(self.daily)
        self.days = (self.last - self.first).days + 1
        self.active = len(self.daily)
        self.gaps = self.days - self.active - len(self.traces)
        self.peak = min(self.daily, key=lambda d: (-self.daily[d], d))
        self.top_month = self.months.index(max(self.months)) + 1
        self.long_runs = self.streak = run = 0
        for d in sorted(self.daily):
            run = run + 1 if d - DAY in self.daily else 1
            if run == 7:
                self.long_runs += 1
            if run > self.streak:
                self.streak = run
                self.chain = (d - (run - 1) * DAY, d)
        return self

    def snapshot(self):
        self.finish()
        result = {
            "format": "token-muse/2",
            "year": self.year,
            "timezone": self.tz_name,
            "until": self.end.isoformat(),
            "sample": self.sample,
            "usage": [[d.isoformat(), name, *v] for (d, name), v in sorted(self.rows.items())],
            "versions": dict(sorted(self.versions.items())),
            "records": self.records,
            "active_bins": self.active_bins,
            "tail": self.tail,
            "activity_only": sorted(d.isoformat() for d in self.traces),
            "evaluations": list(self.evaluations),
        }
        # Optional v2 extension. Old scalar snapshots remain usable on their own.
        if self.time_unknown:
            result["time_unknown"] = True
        elif not self._earlier_bins and self._bins:
            result["active_bin_ids"] = sorted(self._bins)
        if self.parts:
            result["parts"] = list(self.parts)
            result["earliest_until"] = self.earliest_end.isoformat()
        return result

    @classmethod
    def load(cls, path):
        path = Path(path)
        if path.suffix.lower() == ".zip":
            # Read one bounded, explicitly named counter file. Do not extract
            # the archive, run its scripts, or import its copy of the skill.
            try:
                with zipfile.ZipFile(path) as z:
                    candidates = [
                        i
                        for i in z.infolist()
                        if re.fullmatch(
                            r"snapshot(?:[-_][^/\\]+)?[.]json", i.filename.split("/")[-1], re.I
                        )
                        and not i.filename.startswith("__MACOSX/")
                    ]
                    if len(candidates) != 1:
                        raise InputError("压缩包应含唯一的 snapshot-*.json，或直接指定快照文件")
                    item = candidates[0]
                    if item.file_size > 32 * 1024 * 1024 or item.flag_bits & 1:
                        raise InputError("合并包中的快照须不大于 32 MiB 且未加密")
                    raw = json.loads(z.read(item).decode("utf-8-sig"))
            except (zipfile.BadZipFile, zlib.error, NotImplementedError, EOFError) as exc:
                raise InputError("无法读取合并包。请改用原始 JSON 快照") from exc
        else:
            raw = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(raw, dict) or raw.get("format") != "token-muse/2":
            raise InputError("快照须为 token-muse/2 格式")
        if (
            type(raw.get("year")) is not int
            or not isinstance(raw.get("timezone"), str)
            or not raw["timezone"]
            or not isinstance(raw.get("until"), str)
            or not raw["until"]
            or not isinstance(raw.get("usage"), list)
        ):
            raise InputError("快照缺少年份、时区、截止时刻或用量")
        r = cls(raw["year"], raw["timezone"], raw["until"])
        r.sample = raw.get("sample", False)
        for d, name, inp, cache, out in raw["usage"]:
            if (r.key(d), label(name)) in r.rows:
                raise InputError("快照的每日工具汇总出现重复行")
            r.add(d, label(name), inp, cache, out)
        if "versions" in raw:
            if not isinstance(raw["versions"], dict) or any(
                not isinstance(row, list) or len(row) != 4 for row in raw["versions"].values()
            ):
                raise InputError("快照中每个型号都应有四项计数")
            r.versions.clear()
            r.versions.update(raw["versions"])
        r.records = uint(raw.get("records", r.records))
        r._earlier_bins = uint(raw.get("active_bins", 0))
        if type(raw.get("tail", False)) is not bool:
            raise InputError("快照尾段字段错误")
        if raw.get("tail"):
            if not r._earlier_bins:
                raise InputError("快照尾段没有活跃记录")
            r._earlier_bins -= 1
            r._bins.add(int(r.end.timestamp() // 300))
        if "active_bin_ids" in raw:
            ids = raw["active_bin_ids"]
            if not isinstance(ids, list) or len(ids) != r.active_bins:
                raise InputError("快照活跃时段与数量不符")
            bins = {uint(n) for n in ids}
            if len(bins) != len(ids) or any(
                b * 300 >= r.end.timestamp() or (b + 1) * 300 <= r.start.timestamp() for b in bins
            ):
                raise InputError("快照活跃时段越界或重复")
            days = {day for day, _ in r.rows}
            if any(
                datetime.fromtimestamp(b * 300, r.start.tzinfo).date() not in days for b in bins
            ):
                raise InputError("快照活跃时段缺少对应日期的用量")
            r._bins, r._earlier_bins = bins, 0
            if r.tail != raw.get("tail", False):
                raise InputError("快照活跃时段与尾段不符")
        r.time_unknown = raw.get("time_unknown", False)
        if type(r.time_unknown) is not bool or (r.time_unknown and (r._bins or r._earlier_bins)):
            raise InputError("快照活跃时段标记不一致")
        if "parts" in raw:
            parts = raw["parts"]
            if not (
                isinstance(parts, list)
                and len(parts) >= 2
                and all(isinstance(k, str) and re.fullmatch(r"[0-9a-f]{64}", k) for k in parts)
                and len(set(parts)) == len(parts)
                and isinstance(raw.get("earliest_until"), str)
                and raw["earliest_until"]
            ):
                raise InputError("多机快照来源标记不合法或重复")
            r.parts = tuple(sorted(parts))
            r.earliest_end = period(r.year, r.tz_name, raw["earliest_until"])[-1]
            if r.earliest_end > r.end:
                raise InputError("快照截止时间不一致")
        r.traces = {r.key(x) for x in raw.get("activity_only", [])}
        r.evaluations = tuple(raw.get("evaluations", [0, 0]))
        return r.finish()

    def read_csv(self, path):
        with Path(path).open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            fields = reader.fieldnames or []
            if not set(CSV_KEYS) <= set(fields) or len(set(fields)) != len(fields):
                raise InputError("CSV 需要 date,client,input,cache_read,output 五列，可选 model")
            for line, row in enumerate(reader, 2):
                try:
                    d, client, inp, cache, out = (row[k] for k in CSV_KEYS)
                    if None in row or any(
                        not re.fullmatch(r"[0-9]+", x or "") for x in (inp, cache, out)
                    ):
                        raise ValueError
                    self.add(
                        d,
                        label(client),
                        int(inp),
                        int(cache),
                        int(out),
                        row.get("model"),
                        write=int(row.get("cache_write") or 0),
                    )
                except (TypeError, ValueError, KeyError):
                    raise InputError(f"CSV 第 {line} 行的日期、分类或计数无效") from None
        return self.finish()


def demo():
    """Public seeded sample. No home, wall clock or real log data are used."""
    r = Report(2025, "+08:00", "2025-12-23T18:00:00+08:00")
    rnd = Random(81925)
    r.sample = True
    choices = [
        ("Claude Code", "claude-sonnet-4-6"),
        ("Codex", "gpt-5.4"),
        ("Gemini CLI", "gemini-3-flash"),
        ("DeepSeek Harness", "deepseek-flash"),
        ("OpenCode", "qwen3.6-plus"),
    ]
    for i in range((r.last - r.first).days + 1):
        d = r.first + i * DAY
        if rnd.random() < (0.12 if d.weekday() < 5 else 0.4) and i not in range(129, 166):
            if rnd.random() < 0.37:
                r.traces.add(d)
            continue
        for _ in range(rnd.randint(1, 3)):
            c, m = rnd.choices(choices, [27, 37, 15, 12, 9])[0]
            n = int(rnd.triangular(0.02, 2, 0.22) * ((i + 40) ** 1.56) * 5907)
            r.add(d, c, n // 7, n * 4 // 5, n // 17, m, write=n // 24 if c == "Claude Code" else 0)
            r.records += 20 + n // 157600
    r._earlier_bins = min(8240, r.records // 3)
    return r.finish()
