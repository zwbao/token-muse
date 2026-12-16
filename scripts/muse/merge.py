"""Combine independent local device counters without inventing session identities."""

from __future__ import annotations

import hashlib
import json
from datetime import timedelta

from .errors import InputError
from .report import DAY, Report


def calendar_matches(a, b):
    """Accept equivalent civil calendars (e.g. Shanghai and Taipei in 2026)."""
    if a.year != b.year:
        return False
    if a.tz_name == b.tz_name:
        return True
    when = a.start
    while when.date() <= max(a.last, b.last) + DAY:
        if when.utcoffset() != when.replace(tzinfo=b.start.tzinfo).utcoffset():
            return False
        when += timedelta(hours=1)
    return True


def fingerprint(r):
    # A content fingerprint protects against re-adding a component of a merged
    # report. It is based solely on the already exported counters, never a device ID.
    data = sorted((d.isoformat(), cl, *v) for (d, cl), v in r.rows.items())
    return hashlib.sha256(json.dumps(data, separators=(",", ":")).encode()).hexdigest()


def combine(reports):
    """Amounts add, days and time slots form a union, ratios are recomputed."""
    if len(reports) < 2:
        raise InputError("合并至少需要两份记录")
    first = reports[0]
    if any(r.sample for r in reports):
        raise InputError("示例数据不能参与合并")
    if not all(calendar_matches(first, r) for r in reports):
        raise InputError("快照的年份或时区不一致，请按同一日历重新导出")
    end = max(r.end for r in reports)
    joined = Report(first.year, first.tz_name, end.isoformat())
    joined.earliest_end = min(r.earliest_end for r in reports).astimezone(first.start.tzinfo)
    parts, seen = set(), set()
    for r in reports:
        ids = set(r.parts) if r.parts else {fingerprint(r)}
        if ids & parts:
            raise InputError("重复的快照或已合并过的来源，请每台设备只提供一份快照")
        parts.update(ids)
        for key, counts in r.rows.items():
            signature = (*key, *counts)
            if signature in seen:
                raise InputError("发现相同日期、工具和三项计数均一致的记录。请先核对是否同步了日志")
            seen.add(signature)
            for i, value in enumerate(counts):
                joined.rows[key][i] += value
        for key, counts in r.versions.items():
            for i, value in enumerate(counts):
                joined.versions[key][i] += value
        joined.traces.update(r.traces)
        joined.records += r.records
        joined.evaluations = tuple(a + b for a, b in zip(joined.evaluations, r.evaluations))
        joined._bins.update(r._bins)
        # A legacy count without interval IDs cannot be unioned. Keep all the
        # token counters, but report active days instead of an inflated hour count.
        joined.time_unknown |= bool(r.time_unknown or r._earlier_bins or not r._bins)
    joined.parts = tuple(sorted(parts))
    return joined.finish()
