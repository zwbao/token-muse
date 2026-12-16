"""Opt-in, conservative recovery for retained Claude usage caches."""

from __future__ import annotations

import mmap
import re
from datetime import date, datetime, time, timedelta

from .reader import BROKEN, counts, loads, obj

MESSAGE = re.compile(rb"(msg_[A-Za-z0-9_-]{10,80}):[A-Za-z0-9_-]{5,85}")
CLAUDE = b"\x06claude"


class Cursor:
    """The legacy TokScale cache uses variable-length integers and UTF-8 strings."""

    def __init__(self, data, pos):
        self.data, self.pos = data, pos

    def unsigned(self):
        tag = self.data[self.pos]
        self.pos += 1
        if tag <= 250:
            return tag
        if tag > 253:
            raise ValueError
        size = 1 << (tag - 250)
        self.pos += size
        if self.pos > len(self.data):
            raise ValueError
        return int.from_bytes(self.data[self.pos - size : self.pos], "little")

    def signed(self):
        n = self.unsigned()
        return (n >> 1) ^ -(n & 1)

    def string(self):
        length = self.unsigned()
        if length > 8192:
            raise ValueError
        self.pos += length
        if self.pos > len(self.data):
            raise ValueError
        return self.data[self.pos - length : self.pos]

    def optional_text(self):
        flag = self.unsigned()
        if flag == 1:
            self.string()
        elif flag:
            raise ValueError


def legacy_messages(data):
    """Require a recognizable date, a complete counter tuple and a stable message ID."""
    for mark in re.finditer(CLAUDE, data):
        cur = Cursor(data, mark.end())
        try:
            md = cur.string().decode()
            if not re.fullmatch(r"[\w<>/.\-]{2,95}", md) or md == "<synthetic>":
                continue
            cur.string()  # provider
            cur.string()  # session
            cur.optional_text()
            cur.optional_text()
            when = cur.signed()
            label = date.fromisoformat(cur.string().decode())
            if (
                not 10**12 <= when < 10**13
                or abs((date(1970, 1, 1) + timedelta(days=when // 86400000) - label).days) > 1
            ):
                continue
            inp, out, read, write, reason = (cur.signed() for _ in range(5))
            if (
                min(inp, out, read, write, reason) < 0
                or max(inp, out, read, write, reason) > 10_000_000
            ):
                continue
            # Stop before the next record. Never carry an identifier over a boundary.
            tail = data[cur.pos + 8 : cur.pos + 418].split(CLAUDE, 1)[0]
            key = MESSAGE.search(tail)
            if key:
                yield (when, md, inp, read, out, write, key[1].decode())
        except BROKEN:
            continue


def messages(r):
    root = ".config/tokscale/cache/"
    for sub in ("source-message-cache.bin", "source-message-cache-v2/claude"):
        for p in r.files(root + sub, ("*.bin",)):
            if p.stat().st_size == 0:
                continue
            with (
                r.guard(),
                p.open("rb") as file,
                mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as data,
            ):
                found = False
                for when, md, inp, read, out, write, key in legacy_messages(data):
                    found = True
                    r.put(
                        when,
                        md,
                        inp,
                        read,
                        out,
                        write=write,
                        key=key,
                        group="anthropic-message",
                        quality=-1,
                    )
                if not found and data.find(CLAUDE) >= 0:
                    r.warn("unrecognized_archive")
    for p in r.files(".cc-switch/cc-switch.db"):
        with r.guard(), r.db(p) as db:
            sql = """SELECT request_id,created_at,model,input_tokens,cache_read_tokens,
                     cache_creation_tokens,output_tokens FROM proxy_request_logs NOT INDEXED
                     WHERE app_type='claude' AND data_source='session_log'"""
            for key, ts, md, inp, read, write, out in db.execute(sql):
                with r.guard():
                    mid = (key or "").rsplit(":", 1)[-1]
                    if not (mid.startswith("msg_") or re.fullmatch(r"[0-9A-Za-z]{32}", mid)):
                        continue
                    r.put(
                        r.ts(ts),
                        md,
                        inp,
                        read,
                        out,
                        write=write,
                        key=mid,
                        group="anthropic-message",
                        quality=-2,
                    )


def days(r):
    """Never combine an anonymous per-day export with detailed records for that day."""
    for root in (
        ".cache/tokscale/tui-data-cache.json",
        ".config/tokscale/cache/tui-data-cache.json",
    ):
        for p in r.files(root):
            with r.guard():
                if p.stat().st_size > 128 * 1024 * 1024:
                    r.warn("oversize")
                    continue
                data = obj(loads(p.read_bytes()).get("data"))
                for item in data.get("daily", []):
                    with r.guard():
                        day = date.fromisoformat(item["date"])
                        if (day, "Claude Code") in r.report.rows:
                            continue
                        start = datetime.combine(day, time(), r.zone)
                        if (
                            start.timestamp() * 1000 < r.lo
                            or (start + timedelta(days=1)).timestamp() * 1000 > r.hi
                        ):
                            continue
                        src = dict(item.get("sourceBreakdown", [])).get("claude")
                        if not src:
                            continue
                        keys = "input cacheRead cacheWrite output reasoning"
                        overall = counts(src["tokens"], keys)
                        models = [(md, counts(v["tokens"], keys)) for md, v in src["models"]]
                        check = tuple(sum(col) for col in zip(*(v for _, v in models)))
                        if check != overall or overall[-1] != 0:
                            r.warn("inconsistent_day")
                            continue
                        for md, (inp, read, write, out, _) in models:
                            if inp + read + write + out:
                                r.report.add(
                                    day, "Claude Code", inp + write, read, out, md, write=write
                                )
                                r.kept["claude_day"] += 1
