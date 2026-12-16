"""Simulate common formats, including replayed branches and ambiguous totals."""

import gzip
import json
import sqlite3
import sys
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from muse.collect import GROUPS, READERS, collect
from muse.reader import zstd
from muse.report import SOURCE_NAMES, Report

WHEN = "2024-06-13T17:05:00Z"
MS = int(datetime.fromisoformat(WHEN.replace("Z", "+00:00")).timestamp() * 1000)
DAY = date(2024, 6, 14)


def cc(key="m1", t=WHEN, out=15):
    return {
        "type": "assistant",
        "timestamp": t,
        "message": {
            "id": key,
            "model": "claude-opus-4-6",
            "content": "NEVER_INCLUDE_CONTENT",
            "usage": {
                "input_tokens": 7,
                "output_tokens": out,
                "cache_read_input_tokens": 5,
                "cache_creation_input_tokens": 2,
                "cache_creation": {"ephemeral_5m_input_tokens": 2},
            },
        },
    }


def metric(i, read, out, **rest):
    return {
        "input_tokens": i,
        "cached_input_tokens": read,
        "output_tokens": out,
        "total_tokens": i + out,
        "reasoning_output_tokens": out // 2,
        **rest,
    }


def cx(total, last=None, ts=WHEN):
    info = {"total_token_usage": total}
    if last is not None:
        info["last_token_usage"] = last
    return {"type": "event_msg", "timestamp": ts, "payload": {"type": "token_count", "info": info}}


def session(sid="thread", **kwargs):
    return {"type": "session_meta", "timestamp": WHEN, "payload": {"id": sid, **kwargs}}


class Local(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)

    def path(self, name):
        p = self.home / name
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    def lines(self, name, *rows):
        self.path(name).write_text("".join(json.dumps(x) + "\n" for x in rows))

    def scan(self, *selected, until="2025-01-01T00:00:00", base=None, archives=False):
        r = Report(2024, "+08:00", until)
        reader = collect(r, self.home, set(selected) if selected else None, base, archives)
        self.reader = reader
        return r.finish()

    def test_every_reader_is_dispatched(self):
        names = [y for g in GROUPS for y in g]
        self.assertCountEqual(names, READERS.keys())
        self.assertCountEqual(names, SOURCE_NAMES.keys())

    def test_claude_stream_and_copy(self):
        self.lines(".claude/projects/repo/main.jsonl", cc(out=4), cc(), cc())
        self.lines(".claude/projects/repo/subagents/sub.jsonl", cc("sub"), cc())
        self.lines(
            "Library/Application Support/Claude/local-agent-mode-sessions/s.jsonl", cc(), cc("cow")
        )
        self.lines(".claude/history.jsonl", {"timestamp": MS + 86400000, "display": "HIDDEN"})
        r = self.scan("claude", "cowork")
        self.assertEqual(r.total, 87)
        self.assertEqual(r.totals, [27, 15, 45])
        self.assertEqual(r.versions["claude-opus-4.6"], [21, 15, 6, 45])
        self.assertEqual((r.active_bins, r.records, len(r.traces)), (1, 3, 1))
        self.assertIn(DAY, r.daily)
        self.assertNotIn("NEVER_INCLUDE", json.dumps(r.snapshot()))
        self.assertNotIn("HIDDEN", json.dumps(r.snapshot()))

    def test_codex_cumulative_and_replay(self):
        a = metric(100, 80, 5)
        b = metric(20, 2, 8)
        ab = metric(120, 82, 13)
        main = [
            session(),
            {"type": "turn_context", "payload": {"model": "gpt-5.4"}},
            cx(a, a),
            cx(a, a),
            cx(ab, b),
        ]
        self.lines(".codex/sessions/r.jsonl", *main)
        self.lines(".codex/archived_sessions/copy.jsonl", *main)
        self.lines(
            ".codex/sessions/fork.jsonl",
            session("child", forked_from_id="thread"),
            cx(a, a),
            cx(ab, b),
            cx(metric(160, 82, 22), metric(40, 0, 9)),
        )
        self.lines(".codex/sessions/other.jsonl", session("other"), cx(a, a))
        r = self.scan("codex")
        self.assertEqual((r.total, r.records), (133 + 49 + 105, 4))
        self.assertEqual(r.totals, [98, 162, 27])

    def test_ignore_context_gauges(self):
        gauge = {
            "input_tokens": 0,
            "cached_input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 65536,
        }
        self.lines(
            ".codex/sessions/x.jsonl",
            session(),
            cx(metric(9_000_000, 8_000_000, 420), gauge),
            cx(metric(10, 5, 2), metric(10, 5, 2)),
        )
        self.assertEqual(self.scan("codex").total, 12)

    def test_cumulative_only(self):
        self.lines(
            ".codex/sessions/x.jsonl", session(), cx(metric(120, 80, 10)), cx(metric(251, 128, 30))
        )
        self.assertEqual(self.scan("codex").totals, [123, 128, 30])

    def test_gemini_stream(self):
        msg = {
            "type": "gemini",
            "id": "g",
            "timestamp": WHEN,
            "model": "gemini-4-neon",
            "tokens": {
                "input": 100,
                "output": 20,
                "thoughts": 5,
                "cached": 77,
                "tool": 8,
                "total": 133,
            },
        }
        self.lines(".gemini/tmp/xxx/chats/session-1.json", {"messages": [msg]})
        self.lines(".gemini/tmp/xxx/chats/session-1.jsonl", msg, msg)
        r = self.scan("gemini")
        self.assertEqual(r.totals, [31, 77, 25])
        self.assertEqual(r.records, 1)

    def test_grok_and_kimi(self):
        self.lines(
            ".grok/sessions/g/usage.json",
            {
                "turns": [
                    {
                        "endedAt": WHEN,
                        "primaryModelId": "grok-4.7",
                        "inputTokens": 90,
                        "cachedReadTokens": 80,
                        "outputTokens": 15,
                        "totalTokens": 105,
                    }
                ]
            },
        )
        self.lines(
            ".kimi/sessions/old/wire.jsonl",
            {
                "time": WHEN,
                "message": {
                    "type": "StatusUpdate",
                    "payload": {
                        "token_usage": {"input_other": 7, "input_cache_read": 11, "output": 2}
                    },
                },
            },
        )
        self.lines(
            ".kimi-code/sessions/new/wire.jsonl",
            {
                "time": WHEN,
                "type": "usage.record",
                "model": "kimi-k3",
                "usage": {"inputOther": 7, "inputCacheRead": 11, "output": 2},
            },
        )
        r = self.scan("grok", "kimi")
        self.assertEqual((r.total, r.records), (125, 2))
        self.assertEqual(r.totals, [17, 91, 17])

    def test_openclaw_pi_family_copy(self):
        msg = {
            "id": "d",
            "timestamp": WHEN,
            "message": {
                "role": "assistant",
                "model": "glm-5.4",
                "usage": {
                    "input": 8,
                    "output": 2,
                    "cacheRead": 17,
                    "cacheWrite": 3,
                    "totalTokens": 30,
                },
            },
        }
        for root in [
            ".pi/agent/sessions",
            ".openclaw/agents/main/sessions",
            ".qclaw/agents/q/sessions",
            ".s2f/agent",
            ".feynman/sessions",
        ]:
            self.lines(root + "/x.jsonl", msg)
        self.assertEqual(self.scan().totals, [11, 17, 2])

    def test_malformed_skips_and_gzip(self):
        data = b'{"usage":\n' + json.dumps(cc()).encode() + b"\n"
        self.path(".claude/projects/log.jsonl.gz").write_bytes(gzip.compress(data))
        self.assertEqual(self.scan().total, 29)
        self.assertEqual(self.reader.warnings["claude/invalid_json"], 1)

    @unittest.skipIf(zstd is None, "no zstd in local installation")
    def test_zstd_and_dsh(self):
        raw = {
            "type": "assistant/message",
            "time": WHEN,
            "seq": 1,
            "data": {
                "message": {"id": "m1"},
                "usage": {
                    "inputTokens": 12,
                    "outputTokens": 2,
                    "cacheReadTokens": 8,
                    "cacheWriteTokens": 1,
                    "reasoningTokens": 1,
                    "totalTokens": 23,
                },
            },
        }
        buf = (json.dumps(raw) + "\n").encode()
        p = self.path(".dsh/sessions/s.zstd")
        p.write_bytes(zstd.compress(buf) + zstd.compress(buf))
        r = self.scan("deepseek")
        self.assertEqual(r.totals, [13, 8, 2])

    def test_opencode_sqlite_and_json_not_added_twice(self):
        entry = {
            "id": "m1",
            "role": "assistant",
            "time": {"created": MS},
            "modelID": "gpt-5.6-sol",
            "tokens": {
                "input": 13,
                "output": 3,
                "reasoning": 1,
                "total": 24,
                "cache": {"read": 5, "write": 3},
            },
        }
        p = self.path(".local/share/opencode/opencode.db")
        con = sqlite3.connect(p)
        con.execute("CREATE TABLE message (id TEXT,time_created INTEGER,data TEXT)")
        con.execute("INSERT INTO message VALUES (?,?,?)", ("m1", MS, json.dumps(entry)))
        con.commit()
        con.close()
        before = p.read_bytes()
        self.lines(".local/share/opencode/storage/message/x.json", entry)
        self.assertEqual(self.scan("opencode").totals, [16, 5, 3])
        self.assertEqual(before, p.read_bytes())
        self.assertFalse(p.with_name("opencode.db-shm").exists())

    def test_zcode_snapshot(self):
        p = self.path(".zcode/cli/db/db.sqlite")
        con = sqlite3.connect(p)
        con.execute(
            "CREATE TABLE model_usage(id,completed_at,model_id,input_tokens,output_tokens,cache_read_input_tokens,computed_total_tokens)"
        )
        con.execute(
            "INSERT INTO model_usage VALUES (?,?,?,?,?,?,?)", ("m", MS, "glm-5.4", 18, 10, 9, 28)
        )
        con.commit()
        con.close()
        self.assertEqual(self.scan("zcode").totals, [9, 9, 10])

    def test_baseline_half_open_and_shared_bin(self):
        self.lines(
            ".claude/projects/1.jsonl", cc("a", MS), cc("b", MS + 60000), cc("c", MS + 300000)
        )
        old = self.scan(until="2024-06-14T01:06:00")
        self.assertEqual((old.total, old.active_bins, old.tail), (29, 1, True))
        full = self.scan()
        plus = self.scan(base=old)
        self.assertEqual(plus.snapshot(), full.snapshot())
        self.assertEqual((plus.active_bins, plus.total), (2, 87))

    def test_archive_never_doubles_daily_data(self):
        def day(d):
            z = {
                "tokens": {"input": 1, "cacheRead": 2, "cacheWrite": 3, "output": 4, "reasoning": 0}
            }
            return {
                "date": d,
                "sourceBreakdown": [["claude", {**z, "models": [["claude-opus-4-6", z]]}]],
            }

        self.lines(".claude/projects/main.jsonl", cc())
        self.lines(
            ".cache/tokscale/tui-data-cache.json",
            {"data": {"daily": [day("2024-06-14"), day("2024-06-15")]}},
        )
        self.assertEqual(self.scan("claude").total, 29)
        self.assertEqual(self.scan("claude", archives=True).total, 39)

    def test_unrelated_logs_are_out_of_scope(self):
        self.lines("another-project/history.jsonl", cc())
        self.assertRaises(ValueError, self.scan)
