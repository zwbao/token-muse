"""Offline SQLite readers. Queries are fixed and never taken from input."""

from __future__ import annotations

from collections import defaultdict

from .reader import counts, loads, number, obj


def tables(db):
    return {t[0] for t in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def columns(db, table):
    return {item[1] for item in db.execute("SELECT * FROM pragma_table_info(?)", (table,))}


def opencode_meter(r, rec, key, ts, fork_time=0):
    u = obj(rec.get("tokens"))
    timing = obj(rec.get("time"))
    created = r.ts(timing.get("created") or ts)
    if not u or (fork_time and created < fork_time):
        return
    i, out, q, total = counts(u, "input output reasoning total")
    read, write = counts(obj(u.get("cache")), "read write")
    base = i + read + write + out
    if not total or total == base + q:
        out += q
    model = rec.get("modelID") or obj(rec.get("model")).get("id")
    r.put(
        r.ts(timing.get("completed")) or created,
        model,
        i,
        read,
        out,
        write=write,
        key=key,
        total=total or None,
    )


def opencode(r):
    paths = set()
    for root in (".local/share/opencode", ".config/opencode", "AppData/Roaming/opencode"):
        for p in r.files(root, ("opencode.db", "opencode-*.db")):
            paths.add(p)
    for p in r.home.glob(
        "Library/Application Support/零点世界/accounts/*/data/opencode/opencode.db"
    ):
        if p.is_file() and r.under_home(p):
            paths.add(p)
            r.files_seen[r.source] += 1
    seen = set()
    for p in sorted(paths):
        with r.guard(), r.db(p) as db:
            available = tables(db)
            if "message" in available:
                for key, ts, raw in db.execute("SELECT id, time_created, data FROM message"):
                    with r.guard():
                        rec = loads(raw)
                        if rec.get("tokens"):
                            seen.add(key)
                            opencode_meter(r, rec, key, ts)
            if "session_message" in available:
                forks = {}
                if "session_v2" in available and {
                    "id",
                    "fork_session_id",
                    "time_created",
                } <= columns(db, "session_v2"):
                    forks = {
                        k: r.ts(tm)
                        for k, tm in db.execute(
                            "SELECT id, time_created FROM session_v2 WHERE fork_session_id IS NOT NULL"
                        )
                    }
                query = "SELECT id,session_id,time_created,data FROM session_message"
                for key, sid, ts, raw in db.execute(query):
                    if key in seen:
                        continue
                    with r.guard():
                        opencode_meter(r, loads(raw), key, ts, forks.get(sid, 0))
            if not {"message", "session_message"}.intersection(available):
                r.warn("schema")
    for p in r.files(".local/share/opencode/storage/message", ("*.json",)):
        with r.guard():
            rec = loads(p.read_bytes())
            key = rec.get("id") or p.stem
            if key not in seen:
                opencode_meter(r, rec, key, None)


def zcode(r):
    for p in r.files(".zcode/cli/db/db.sqlite"):
        with r.guard(), r.db(p) as db:
            cols = columns(db, "model_usage")
            if not {"id", "completed_at", "model_id", "input_tokens", "output_tokens"} <= cols:
                r.warn("schema")
                continue
            fields = [
                "id",
                "completed_at",
                "model_id",
                "input_tokens",
                "output_tokens",
                "cache_read_input_tokens",
                "provider_total_tokens",
                "computed_total_tokens",
            ]
            projection = ",".join(k if k in cols else "NULL" for k in fields)
            for key, ts, model, i, o, read, provider, computed in db.execute(
                "SELECT " + projection + " FROM model_usage NOT INDEXED"
            ):
                with r.guard():
                    r.put(
                        r.ts(ts),
                        model,
                        i,
                        read,
                        o,
                        included=True,
                        key=key,
                        total=provider or computed,
                    )


def science(r):
    query = """SELECT id,updated_at,model,input_tokens,cache_read_tokens,cache_write_tokens,
               output_tokens,aux_input_tokens,aux_cache_read_tokens,aux_cache_write_tokens,
               aux_output_tokens FROM frames"""
    for p in r.files(".claude-science", ("*.db",)):
        if "orgs" not in p.parts:
            continue
        with r.guard(), r.db(p) as db:
            if "frames" not in tables(db):
                continue
            for key, ts, model, *vals in db.execute(query):
                with r.guard():
                    i, read, write, o = [number(a) + number(b) for a, b in zip(vals[:4], vals[4:])]
                    if read + write > i:
                        r.warn("inconsistent")
                        continue
                    r.put(r.ts(ts), model, i, read, o, write=write, included=True, key=key)


# Metering fields in Antigravity CLI's SQLite blobs. Only decode the specific
# wire records containing timestamps, response identifiers and token counters.
def varint(buf, pos):
    value = 0
    for shift in range(0, 70, 7):
        b = buf[pos]
        pos += 1
        value |= (b & 127) << shift
        if not b & 128:
            return value, pos
    raise ValueError("varint")


def fields(buf):
    out = defaultdict(list)
    offset = 0
    while offset < len(buf):
        key, offset = varint(buf, offset)
        tag, wire = divmod(key, 8)
        if not 0 < tag <= 0x1FFFFFFF:
            raise ValueError("field")
        if wire == 0:
            value, offset = varint(buf, offset)
        elif wire == 2:
            n, offset = varint(buf, offset)
            value = buf[offset : offset + n]
            offset += n
        elif wire in (1, 5):
            offset += 8 if wire == 1 else 4
            value = None
        else:
            raise ValueError("wire")
        if offset > len(buf):
            raise ValueError("length")
        out[tag].append(value)
    return out


def sub(row, key):
    return fields(row.get(key, [b""])[0])


def stamp(row, keys):
    for key in keys:
        t = sub(row, key)
        seconds = t.get(1, [0])[0]
        if isinstance(seconds, int) and seconds > 1_000_000_000:
            return seconds * 1000 + t.get(2, [0])[0] // 1_000_000
    return 0


def ag_meter(r, u, ts, model, priority):
    if not u:
        return
    i, read, write, out = [u.get(k, [0])[0] for k in (2, 5, 4, 3)]
    if i or read or write or out:
        r.put(
            ts, model, i, read, out, write=write, key=u.get(11, [None])[0] or None, quality=priority
        )


def antigravity(r):
    for p in r.files(".gemini/antigravity-cli/conversations", ("*.db",)):
        with r.guard(), r.db(p) as db:
            if not {"steps", "gen_metadata"} <= tables(db):
                r.warn("schema")
                continue
            steps = {}
            for idx, raw in db.execute("SELECT idx,metadata FROM steps ORDER BY idx"):
                if not raw:
                    continue
                with r.guard():
                    meta = fields(raw)
                    steps[idx] = stamp(meta, (7, 8, 1))
                    ag_meter(r, sub(meta, 9), steps[idx], None, 0)
            for (raw,) in db.execute("SELECT data FROM gen_metadata ORDER BY idx"):
                if not raw:
                    continue
                with r.guard():
                    meta = fields(raw)
                    chat = sub(meta, 1)
                    model = chat.get(19, [b""])[0].decode("utf-8", "ignore")
                    ts = stamp(sub(chat, 9), (4,))
                    packed = meta.get(2, [b""])[0]
                    pos = 0
                    while pos < len(packed):
                        idx, pos = varint(packed, pos)
                        if steps.get(idx):
                            ts = steps[idx]
                            break
                    ag_meter(r, sub(chat, 4), ts, model, 2)
                    for attempt in chat.get(17, []):
                        ag_meter(r, sub(fields(attempt), 2), ts, model, 1)
