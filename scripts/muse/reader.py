"""Read-only I/O and normalization. No network and no transcript cache."""

from __future__ import annotations

import fnmatch
import gzip
import hashlib
import io
import json
import os
import sqlite3
from collections import Counter
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from .pricing import canonical
from .report import SOURCE_NAMES

try:
    from orjson import loads
except ImportError:
    loads = json.loads

try:
    from compression import zstd
except ImportError:
    try:
        import zstandard as zstd
    except ImportError:
        zstd = None

COMPRESSED = (".zstd", ".zst")
LINE_FILES = ("*.jsonl", "*.jsonl.zst", "*.jsonl.zstd", "*.jsonl.gz")
BROKEN = (
    ValueError,
    KeyError,
    TypeError,
    AttributeError,
    IndexError,
    OverflowError,
    RecursionError,
)
IO_ERRORS = (OSError, EOFError, sqlite3.Error) + ((zstd.ZstdError,) if zstd else ())


def obj(v):
    return v if isinstance(v, dict) else {}


def digest(*parts):
    return hashlib.blake2b(repr(parts).encode("utf-8", "replace"), digest_size=16).digest()


def number(n):
    if n is None:
        return 0
    if type(n) is int and 0 <= n <= 10**21:
        return n
    if isinstance(n, str) and n.isascii() and n.isdecimal() and len(n) < 22:
        return int(n)
    raise ValueError("invalid counter")


def counts(rec, keys):
    return tuple(number(rec.get(key)) for key in keys.split())


def millis(v, zone):
    if not v or isinstance(v, bool):
        return 0
    if isinstance(v, str):
        try:
            dt = datetime.fromisoformat(v.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=zone)
            return int(dt.timestamp() * 1_000_000 + 0.5) // 1000
        except ValueError:
            try:
                v = float(v)
            except ValueError:
                return 0
    if not isinstance(v, (int, float)) or v <= 0:
        return 0
    if v >= 10**17:
        return int(v / 10**6)
    if v >= 10**14:
        return int(v / 1000)
    return int(v) if v >= 10**11 else round(v * 1000)


class Reader:
    """Keep a single client group in memory. Flush only day-level data to Report."""

    def __init__(self, report, home, lower=None):
        self.report = report
        self.home = Path(home).expanduser().resolve()
        self.zone = report.start.tzinfo
        self.lo = round((lower or report.start).timestamp() * 1_000_000) / 1000
        self.hi = round(report.end.timestamp() * 1_000_000) / 1000
        self.source = ""
        self.queue = {}
        self.warnings = Counter()
        self.files_seen = Counter()
        self.kept = Counter()
        self.duplicates = Counter()

    def ts(self, raw):
        return millis(raw, self.zone)

    def warn(self, issue):
        self.warnings[self.source + "/" + issue] += 1

    def under_home(self, path):
        try:
            return path.resolve().is_relative_to(self.home) and not path.is_symlink()
        except (OSError, ValueError, RuntimeError):
            return False

    def files(self, root, patterns=LINE_FILES):
        root = self.home / root
        if not self.under_home(root):
            return
        if root.is_file():
            self.files_seen[self.source] += 1
            yield root
            return
        if not root.is_dir():
            return
        for folder, dirs, names in os.walk(root, onerror=lambda _: self.warn("unreadable")):
            dirs.sort()
            for name in sorted(names):
                if any(fnmatch.fnmatchcase(name, pat) for pat in patterns):
                    p = Path(folder) / name
                    if not p.is_symlink() and p.is_file():
                        self.files_seen[self.source] += 1
                        yield p

    @contextmanager
    def guard(self):
        try:
            yield
        except IO_ERRORS:
            self.warn("unreadable")
        except BROKEN:
            self.warn("invalid")

    @contextmanager
    def binary(self, p):
        if p.suffix in COMPRESSED:
            if zstd is None:
                self.warn("zstd_missing")
                yield io.BytesIO()
            elif zstd.__name__ == "zstandard":
                with (
                    p.open("rb") as raw,
                    zstd.ZstdDecompressor().stream_reader(raw, read_across_frames=True) as stream,
                    io.BufferedReader(stream, 512 * 1024) as f,
                ):
                    yield f
            else:
                with zstd.open(str(p), mode="rb") as f:
                    yield f
        elif p.suffix == ".gz":
            with gzip.open(p, "rb") as f:
                yield f
        else:
            with p.open("rb", buffering=256 * 1024) as f:
                yield f

    def lines(self, p, markers=(), limit=None):
        """Discard non-meter lines before decoding. Never return line text to the caller."""
        with self.guard(), self.binary(p) as f:
            for raw in f:
                if markers:
                    head = raw if limit is None else raw[:limit]
                    if not any(mark in head for mark in markers):
                        continue
                if not raw or raw[:1] in b" \r\n\t" and not raw.strip():
                    continue
                try:
                    record = loads(raw.removeprefix(b"\xef\xbb\xbf"))
                except BROKEN:
                    self.warn("invalid_json")
                    continue
                if isinstance(record, dict):
                    yield record

    @contextmanager
    def db(self, p):
        # Immutable mode leaves no SQLite journal, temp table or shared memory file in a log folder.
        wal = p.with_name(p.name + "-wal")
        if wal.is_file() and wal.stat().st_size > 32:
            self.warn("wal_snapshot")
        conn = sqlite3.connect(p.resolve().as_uri() + "?mode=ro&immutable=1", uri=True, timeout=1)
        try:
            conn.execute("PRAGMA query_only=ON")
            conn.execute("PRAGMA trusted_schema=OFF")
            conn.execute("PRAGMA temp_store=MEMORY")
            yield conn
        finally:
            conn.close()

    def trace(self, ts):
        if self.lo <= ts < self.hi:
            self.report.traces.add(datetime.fromtimestamp(ts / 1000, self.zone).date())

    def put(
        self,
        ts,
        model,
        inp,
        cache,
        out,
        *,
        write=0,
        included=False,
        total=None,
        key=None,
        group=None,
        quality=0,
    ):
        """Normalize counters and keep the most complete occurrence of each ID."""
        if not self.lo <= ts < self.hi:
            if not ts:
                self.warn("no_time")
            return
        i, r, o, w = map(number, (inp, cache, out, write))
        other = i - r if included else i + w
        n = other + r + o
        if other < 0 or (total is not None and number(total) != n):
            self.warn("inconsistent")
            return
        if not n:
            return
        if key is None:
            self.warn("no_id")
            return
        identity = digest(group or self.source, key)
        score = (quality, n, -ts)
        prev = self.queue.get(identity)
        if prev:
            self.duplicates[self.source] += 1
            if prev[0] >= score:
                return
        self.queue[identity] = (score, self.source, canonical(model), other, r, o, min(other, w))

    def flush(self):
        for (_, _, neg), code, model, i, cache, out, write in self.queue.values():
            d = datetime.fromtimestamp(-neg / 1000, self.zone).date()
            self.report.add(d, SOURCE_NAMES[code], i, cache, out, model, write=write, ts_ms=-neg)
            self.kept[code] += 1
        self.queue.clear()
