"""Dispatch only allowlisted, local sources."""

from __future__ import annotations

from . import databases, streams
from .errors import InputError
from .reader import Reader
from .report import SOURCE_NAMES
from .rollouts import codex

READERS = {
    "claude": streams.claude,
    "cowork": streams.claude,
    "codex": codex,
    "gemini": streams.gemini,
    "opencode": databases.opencode,
    "deepseek": streams.deepseek,
    "grok": streams.grok,
    "kimi": streams.kimi,
    "pi": streams.pi,
    "openclaw": streams.pi,
    "qclaw": streams.pi,
    "feynman": streams.pi,
    "s2f": streams.pi,
    "proma": streams.proma,
    "zcode": databases.zcode,
    "science": databases.science,
    "workbuddy": streams.workbuddy,
    "cursor": streams.cursor,
    "antigravity": databases.antigravity,
}
GROUPS = (
    ("claude", "cowork"),
    ("codex",),
    ("gemini",),
    ("opencode",),
    ("deepseek",),
    ("grok",),
    ("kimi",),
    ("pi", "openclaw", "qclaw", "feynman", "s2f"),
    ("proma",),
    ("zcode",),
    ("science",),
    ("workbuddy",),
    ("cursor",),
    ("antigravity",),
)


def collect(report, home, selected=None, base=None, archives=False):
    if not home.is_dir():
        raise InputError("指定的用户目录不存在")
    if selected is None:
        selected = set(SOURCE_NAMES)
    if not selected or not selected <= set(READERS):
        raise InputError("来源名称无效。请用 --list-sources 查看允许的名称")
    if archives and "claude" not in selected:
        raise InputError("使用 --archives 时需包含 claude 来源")
    if base:
        report.add_base(base)
    reader = Reader(report, home, base.end if base else None)
    if reader.lo < reader.hi:
        for group in GROUPS:
            for code in group:
                if code in selected:
                    reader.source = code
                    READERS[code](reader)
            if archives and "claude" in group:
                from . import archives as recovery

                reader.source = "claude"
                recovery.messages(reader)
            reader.flush()
            if archives and "claude" in group:
                recovery.days(reader)
    return reader
