"""Adapters for message, turn and result files. Discard all unrecognized fields."""

from __future__ import annotations

import re
from bisect import bisect_right

from .reader import counts, loads, obj


def claude(r):
    if r.source == "cowork":
        roots = [
            r.home / base / "Claude/local-agent-mode-sessions"
            for base in ("Library/Application Support", "AppData/Roaming", ".config")
        ]
    else:
        roots = [r.home / ".claude/projects"]
        roots.extend(
            p / "projects"
            for p in sorted(r.home.glob(".claude-*"))
            if not p.is_symlink() and (p / "projects").is_dir()
        )
        for p in r.files(".claude/history.jsonl"):
            for rec in r.lines(p, (b'"timestamp"',)):
                with r.guard():
                    r.trace(r.ts(rec.get("timestamp")))
    for root in roots:
        for p in r.files(root):
            for rec in r.lines(p, (b'"usage"', b'"type":"user"', b'"type": "user"')):
                if rec.get("type") == "user":
                    if not rec.get("isMeta") and not rec.get("isSidechain"):
                        with r.guard():
                            r.trace(r.ts(rec.get("timestamp")))
                    continue
                if rec.get("type") != "assistant":
                    continue
                msg = obj(rec.get("message"))
                u = obj(msg.get("usage"))
                if not u or msg.get("model") in ("<synthetic>", "synthetic"):
                    continue
                with r.guard():
                    i, read, write, o = counts(
                        u,
                        "input_tokens cache_read_input_tokens cache_creation_input_tokens output_tokens",
                    )
                    if "cache_creation_input_tokens" not in u:
                        write = sum(
                            counts(
                                obj(u.get("cache_creation")),
                                "ephemeral_5m_input_tokens ephemeral_1h_input_tokens",
                            )
                        )
                    mid = msg.get("id") or rec.get("requestId") or rec.get("uuid")
                    r.put(
                        r.ts(rec.get("timestamp") or rec.get("_createdAt")),
                        msg.get("model"),
                        i,
                        read,
                        o,
                        write=write,
                        key=mid or None,
                        group="anthropic-message",
                    )


def deepseek(r):
    for p in r.files(".dsh/sessions", ("*.zstd", "*.zst", "*.jsonl")):
        sid, created, model = p.stem, 0, ""
        keys = (
            b'"session"',
            b'"request/header"',
            b'"session/model"',
            b'"request/context"',
            b'"step/start"',
            b'"turn/start"',
            b'"usage"',
        )
        for rec in r.lines(p, keys):
            with r.guard():
                kind, data = rec.get("type"), obj(rec.get("data"))
                if kind == "session":
                    sid = rec.get("id") or sid
                    created = r.ts(rec.get("createdAt"))
                    continue
                model = data.get("model") or data.get("modelId") or model
                u = obj(data.get("usage"))
                if not u or kind in ("session/usage", "turn/usage", "usage"):
                    continue
                i, read, write, o = counts(
                    u, "inputTokens cacheReadTokens cacheWriteTokens outputTokens"
                )
                ts = r.ts(rec.get("time"))
                if ts and ts < created:
                    continue
                mid = (
                    obj(data.get("message")).get("id")
                    or data.get("messageId")
                    or data.get("responseId")
                )
                if not mid and rec.get("seq") is not None:
                    mid = (sid, rec["seq"])
                r.put(
                    ts,
                    model or "deepseek",
                    i,
                    read,
                    o,
                    write=write,
                    key=mid,
                    total=u.get("totalTokens"),
                )


def pi(r):
    root = {
        "pi": ".pi/agent/sessions",
        "openclaw": ".openclaw/agents",
        "qclaw": ".qclaw/agents",
        "feynman": ".feynman/sessions",
        "s2f": ".s2f/agent",
    }[r.source]
    for p in r.files(root):
        if r.source in ("openclaw", "qclaw") and "sessions" not in p.parts:
            continue
        for rec in r.lines(p, (b'"usage"',)):
            with r.guard():
                msg = obj(rec.get("message"))
                usage = obj(msg.get("usage"))
                if not usage or msg.get("role") not in (None, "assistant"):
                    continue
                i, read, write, o = counts(usage, "input cacheRead cacheWrite output")
                ts = r.ts(rec.get("timestamp") or msg.get("timestamp"))
                mid = msg.get("id") or rec.get("id")
                r.put(
                    ts,
                    msg.get("model"),
                    i,
                    read,
                    o,
                    write=write,
                    key=(mid, ts) if mid else None,
                    group="pi-like",
                    total=usage.get("totalTokens"),
                )


def grok(r):
    for root in (".grok/sessions", ".grok/agent-host"):
        for p in r.files(root, ("usage.json",)):
            with r.guard():
                blob = loads(p.read_bytes())
                summary, created = p.with_name("summary.json"), 0
                if summary.is_file() and r.under_home(summary):
                    with r.guard():
                        created = r.ts(loads(summary.read_bytes()).get("created_at"))
                for item in blob.get("turns", []):
                    with r.guard():
                        ts = r.ts(item.get("endedAt") or item.get("startedAt"))
                        if ts and ts < created:
                            continue
                        i, read, o = counts(item, "inputTokens cachedReadTokens outputTokens")
                        if item.get("usageIsIncomplete") and r.lo <= ts < r.hi:
                            r.warn("partial_turn")
                        key = item.get("turnId") or (ts, i, read, o)
                        r.put(
                            ts,
                            item.get("primaryModelId") or "grok",
                            i,
                            read,
                            o,
                            included=True,
                            key=key,
                            total=item.get("totalTokens"),
                        )


def kimi(r):
    for root in (".kimi-code/sessions", ".kimi/sessions"):
        for p in r.files(root, ("wire.jsonl", "wire.jsonl.zst")):
            for item in r.lines(p, (b"usage.record", b"token_usage")):
                with r.guard():
                    msg = obj(item.get("message"))
                    kind = item.get("type") or msg.get("type")
                    if kind == "usage.record":
                        u = obj(item.get("usage"))
                        vals = counts(u, "inputOther inputCacheRead inputCacheCreation output")
                    elif kind == "StatusUpdate":
                        u = obj(obj(msg.get("payload")).get("token_usage"))
                        vals = counts(u, "input_other input_cache_read input_cache_creation output")
                    else:
                        continue
                    ts = r.ts(item.get("time") or item.get("timestamp"))
                    i, read, write, o = vals
                    r.put(ts, item.get("model"), i, read, o, write=write, key=(ts, vals))


def gemini(r):
    for p in r.files(".gemini/tmp", ("session-*.json", "session-*.jsonl", "session-*.jsonl.zst")):
        if "chats" not in p.parts:
            continue
        with r.guard():
            rows = [loads(p.read_bytes())] if p.suffix == ".json" else r.lines(p)
            for row in rows:
                if not isinstance(row, dict):
                    continue
                for msg in row.get("messages", [row]):
                    with r.guard():
                        if msg.get("type") != "gemini":
                            continue
                        u = obj(msg.get("tokens"))
                        if not u:
                            continue
                        i, o, read, reason, tool, total = counts(
                            u, "input output cached thoughts tool total"
                        )
                        # Gemini normally includes cached content in input. Some versions fold the
                        # tool prompt or thoughts into the input/output fields too.
                        options = [(i + tool, o + reason), (i, o + reason), (i + tool, o), (i, o)]
                        found = next(
                            ((a, b) for a, b in options if not total or a + b == total), None
                        )
                        if not found:
                            r.warn("inconsistent")
                            continue
                        ts = r.ts(msg.get("timestamp") or row.get("lastUpdated"))
                        mid = msg.get("id") or (ts, i, read, o, reason, tool)
                        r.put(
                            ts,
                            msg.get("model") or "gemini",
                            found[0],
                            read,
                            found[1],
                            included=True,
                            key=mid,
                            total=total or None,
                        )


def workbuddy(r):
    for p in r.files(".workbuddy/projects"):
        for rec in r.lines(p, (b'"usage"', b'"rawUsage"')):
            with r.guard():
                provider = obj(rec.get("providerData"))
                raw, u = obj(provider.get("rawUsage")), obj(provider.get("usage"))
                alt = obj(obj(rec.get("message")).get("usage"))
                if not (raw or u or alt):
                    continue
                i = (
                    raw.get("prompt_tokens")
                    or u.get("inputTokens")
                    or u.get("input_tokens")
                    or alt.get("input_tokens")
                )
                o = (
                    raw.get("completion_tokens")
                    or u.get("outputTokens")
                    or u.get("output_tokens")
                    or alt.get("output_tokens")
                )
                t = (
                    raw.get("total_tokens")
                    or u.get("totalTokens")
                    or u.get("total_tokens")
                    or alt.get("total_tokens")
                )
                details = u.get("inputTokensDetails") or [{}]
                if isinstance(details, list):
                    details = details[0]
                read = (
                    raw.get("cache_read_input_tokens")
                    or raw.get("prompt_cache_hit_tokens")
                    or raw.get("cached_tokens")
                    or obj(raw.get("prompt_tokens_details")).get("cached_tokens")
                    or obj(details).get("cached_tokens")
                    or alt.get("cache_read_input_tokens")
                )
                mid = provider.get("messageId") or rec.get("id")
                model = provider.get("model") or provider.get("requestModelName")
                r.put(
                    r.ts(rec.get("timestamp")),
                    model,
                    i,
                    read,
                    o,
                    included=True,
                    key=mid,
                    total=t,
                    quality=int(bool(raw)),
                )


def proma(r):
    for p in r.files(".proma/agent-sessions"):
        for rec in r.lines(p, (b'"usage"',)):
            with r.guard():
                if rec.get("type") != "result":
                    continue
                u = obj(rec.get("usage"))
                i, read, write, o = counts(
                    u,
                    "input_tokens cache_read_input_tokens cache_creation_input_tokens output_tokens",
                )
                ts = r.ts(rec.get("_createdAt") or rec.get("timestamp"))
                r.put(
                    ts,
                    rec.get("_channelModelId"),
                    i,
                    read,
                    o,
                    write=write,
                    key=rec.get("uuid") or (rec.get("session_id"), ts, i, read, write, o),
                )


_CURSOR_STAMP = re.compile(rb"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z")
_CURSOR_METER = re.compile(
    rb'"input_tokens":\s*(\d+),\s*"output_tokens":\s*(\d+),\s*'
    rb'"cache_read_tokens":\s*(\d+),\s*"cache_write_tokens":\s*(\d+)'
)


def cursor(r):
    for path in (
        "Library/Application Support/Cursor/logs",
        ".config/Cursor/logs",
        "AppData/Roaming/Cursor/logs",
    ):
        for p in r.files(path, ("cursor.hooks*.log*",)):
            with r.guard():
                if p.stat().st_size > 128 * 1024 * 1024:
                    r.warn("oversize")
                    continue
                raw = p.read_bytes()
                if b'"input_tokens"' not in raw:
                    continue
                times = list(_CURSOR_STAMP.finditer(raw))
                positions = [m.start() for m in times]
                for m in _CURSOR_METER.finditer(raw):
                    start = raw.rfind(b'"conversation_id":', max(0, m.start() - 65536), m.start())
                    if start == -1 or not times:
                        r.warn("missing_hook_context")
                        continue
                    block = raw[start : m.end() + 256]
                    gid = re.search(rb'"generation_id":\s*"([^"]+)"', block)
                    if not gid:
                        r.warn("no_id")
                        continue
                    md = re.search(rb'"model":\s*"([^"]+)"', block)
                    when = times[max(0, bisect_right(positions, m.start()) - 1)].group().decode()
                    i, o, read, _ = map(int, m.groups())
                    r.put(
                        r.ts(when),
                        md.group(1) if md else "",
                        i,
                        read,
                        o,
                        included=True,
                        key=gid.group(1),
                    )
