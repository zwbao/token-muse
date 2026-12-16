"""Codex rollouts. Prefer nonzero per-response counts to cumulative snapshots."""

from __future__ import annotations

import re
from typing import NamedTuple

from .pricing import OTHER as UNKNOWN
from .pricing import canonical
from .reader import counts, digest, obj

UUID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", re.I)
MARKERS = (
    b'"session_meta"',
    b'"turn_context"',
    b'"token_count"',
    b'"user_message"',
    b'"turn_started"',
    b'"task_started"',
    b'"task_complete"',
    b'"turn_complete"',
)


class Point(NamedTuple):
    written: int
    when: int
    session: bytes
    parent: bytes
    inherited: bool
    potentially_replayed: bool
    signature: bytes
    model: str
    usage: tuple


def meter(d):
    if not d:
        return None
    i, cached, o = counts(d, "input_tokens cached_input_tokens output_tokens")
    if not i and not o:
        return None
    if cached > i or d.get("total_tokens") not in (None, i + o):
        raise ValueError("inconsistent counter")
    return (i, cached, o)


def sessions(r, p, fallback):
    # Keep the file identity separate from the embedded (possibly replayed) metadata.
    m = UUID.search(p.name)
    file_id = m.group(0) if m else None
    sid = digest(file_id or p.name.split(".jsonl")[0])
    meta, parent, inherited = sid, None, False
    origin, created, started, turn = "", 0, 0, None
    child, start_index = False, -1
    model, prior = UNKNOWN, None
    completed, pending = {}, []
    for rec in r.lines(p, MARKERS, limit=1024):
        with r.guard():
            k = rec.get("type")
            data = obj(rec.get("payload"))
            kind = data.get("type")
            ts = r.ts(rec.get("timestamp"))
            if k == "session_meta":
                name = data.get("id") or data.get("session_id")
                if name:
                    meta = digest(name)
                    if not file_id and not pending:
                        sid = meta
                inherited = sid != meta
                created = r.ts(data.get("timestamp")) or ts
                origin = data.get("source")
                child = isinstance(origin, dict) and "subagent" in origin
                spawn = obj(obj(obj(origin).get("subagent")).get("thread_spawn"))
                ref = (
                    data.get("parent_thread_id")
                    or data.get("forked_from_id")
                    or data.get("forked_from_thread_id")
                    or spawn.get("parent_thread_id")
                )
                parent = digest(ref) if ref else None
                start_index = int(data.get("subagent_history_start_ordinal") or -1)
                model = fallback.get(sid, UNKNOWN)
            elif k == "turn_context":
                if data.get("model"):
                    model = canonical(data["model"])
            elif k == "event_msg" and kind in ("turn_started", "task_started"):
                turn = data.get("turn_id")
                started = r.ts(data.get("started_at"))
            elif k == "event_msg" and kind in ("turn_complete", "task_complete"):
                end = r.ts(data.get("completed_at"))
                if end and data.get("turn_id"):
                    completed[data["turn_id"]] = end
            elif k == "event_msg" and kind == "user_message":
                if not inherited and not child:
                    r.trace(ts)
            elif k == "event_msg" and kind == "token_count":
                info = obj(data.get("info"))
                total = meter(obj(info.get("total_token_usage")))
                last = meter(obj(info.get("last_token_usage")))
                # A present last block with zero input/output but a nonzero total is
                # a context gauge, not an absent counter. Never fall back to charging
                # the entire session when that gauge appears in a copied rollout.
                if last is None and "last_token_usage" in info:
                    continue
                if not (total or last):
                    continue
                prev = prior
                if total is not None:
                    prior = total
                    if prev == total:
                        r.duplicates[r.source] += 1
                        continue
                if last is None:
                    if prev and total:
                        diff = tuple(a - b for a, b in zip(total, prev))
                        if min(diff) < 0:
                            r.warn("reset")
                            continue
                        last = diff
                    else:
                        last = total
                if not last or last[0] + last[2] == 0:
                    continue
                if not ts:
                    r.warn("no_time")
                    continue
                # A first block can be written in a batch long after the recorded turn.
                early = bool(created and ts - created < 5000)
                batched = (early and (child or origin == "vscode")) or (ts + 1500 < started)
                pre = int(rec.get("ordinal") or 0) < start_index
                possible = inherited or bool(child or parent) and (early or pre or ts < created)
                sig = digest(total if total is not None else ts, last)
                pending.append(
                    (ts, turn, started, batched, parent, inherited, possible, sig, model, last)
                )
    for ts, token, start, batch, par, carry, maybe, signature, md, usage in pending:
        when = (completed.get(token) or start or ts) if batch else ts
        yield Point(ts, when, sid, par, carry, maybe, signature, md, usage)


def codex(r):
    fallback = {}
    for p in sorted(r.home.glob(".codex/state_*.sqlite"), reverse=True):
        if p.is_file() and r.under_home(p):
            with r.guard(), r.db(p) as db:
                for key, model in db.execute("select id,model from threads"):
                    fallback.setdefault(digest(key), canonical(model))
            if fallback:
                break
    points = []
    for path in (".codex/sessions", ".codex/archived_sessions"):
        for p in r.files(path):
            with r.guard():
                points.extend(sessions(r, p, fallback))
    points.sort(key=lambda p: (p.written, p.inherited, p.potentially_replayed))
    owners = {}
    for row in points:
        owner = owners.setdefault(row.signature, row.session)
        # Two independent sessions can have identical counts. Only discard copies when
        # metadata identifies an inherited segment or a related parent.
        if owner != row.session and (row.potentially_replayed or row.parent == owner):
            r.duplicates[r.source] += 1
            continue
        i, cache, out = row.usage
        r.put(row.when, row.model, i, cache, out, included=True, key=(row.session, row.signature))
