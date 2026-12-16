"""Local, versioned sticker prices. Raw deployment identifiers are never exported."""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from .errors import InputError

PRICES = Path(__file__).resolve().parents[2] / "assets/prices-usd.json"
COLUMNS = ["input", "cache_read", "cache_write", "output"]
OTHER = "unknown"
BRANDS = {
    "claude": "Claude",
    "gpt": "GPT",
    "codex": "GPT",
    "deepseek": "DeepSeek",
    "gemini": "Gemini",
    "grok": "Grok",
    "kimi": "Kimi",
    "glm": "GLM",
    "qwen": "Qwen",
    "minimax": "MiniMax",
    "mimo": "MiMo",
    "doubao": "豆包",
    "hunyuan": "混元",
    "llama": "Llama",
    "mistral": "Mistral",
    "gemma": "Gemma",
    "stepfun": "StepFun",
}
EXTRA = {
    "gpt-5.3-codex-spark",
    "codex-auto-review",
    "kimi-for-coding",
    "qwen3.6-max-preview",
    "kimi-k2.5",
    "hunyuan-3",
    "hunyuan-4",
    "deepseek-chat",
    "deepseek-reasoner",
}
ALIASES = {
    "deepseek-v4-flash": "deepseek-flash",
    "deepseek-v4-flash-vision-exp": "deepseek-flash",
    "deepseek-v4.1-flash": "deepseek-flash",
    "deepseek-v4.1-flash-1214": "deepseek-flash",
    "gemini-3-flash": "gemini-3-flash-preview",
    "gemini-3-pro": "gemini-3-pro-preview",
    "glm-5.0-turbo": "glm-5-turbo",
    "hy3": "hunyuan-3",
    "hy4-preview-f": "hunyuan-4",
    "hy4-flash": "hunyuan-4",
    "k3": "kimi-k3",
    "k3.1-pro": "kimi-k3.1-pro",
    "k2.5": "kimi-k2.5",
    "k2.6": "kimi-k2.6",
    "k2.7-code": "kimi-k2.7-code",
}


def book(path=None):
    data = json.loads(Path(path or PRICES).read_text("utf-8"))
    if data.get("units") != "USD / 1M tokens" or data.get("columns") != COLUMNS:
        raise InputError("价表的单位或字段顺序有误")
    for key, vals in data["rates"].items():
        if not re.fullmatch("[a-z0-9][a-z0-9.-]{0,55}", key) or len(vals) != 4:
            raise InputError("价表需要小写模型标识和四项单价")
        for price in vals:
            if price is not None and (
                type(price) not in (int, float)
                or not math.isfinite(price)
                or not 0 <= price <= 1_000_000
            ):
                raise InputError("价格必须是非负数或 null")
    return data


KNOWN = set(book()["rates"]) | EXTRA | set(BRANDS)


def brand(key):
    for start, title in BRANDS.items():
        if key.startswith(start):
            return title
    return None


@lru_cache(maxsize=512)
def _canonical(raw):
    key = raw.rsplit("/", 1)[-1].lower().strip().replace("_", "-").replace(" ", "-")
    key = re.sub(r"^(?:us\.|eu\.|apac\.)?(?:anthropic|openai|google|xai)\.", "", key)
    key = re.sub(r"(?:-20[0-9]{6}(?:-v\d+:\d+)?|-20[0-9]{2}-\d\d-\d\d|\[1m\]|-latest)$", "", key)
    key = re.sub(
        r"-(?:tiered-high|high-fast|medium-fast|thinking|high|medium|low|xhigh|build|free)$",
        "",
        key,
    )
    key = re.sub(r"^claude-(\d)-(\d)-(opus|sonnet|haiku|fable)$", r"claude-\3-\1.\2", key)
    key = re.sub(r"^claude-(opus|sonnet|haiku|fable)-(\d)-(\d)$", r"claude-\1-\2.\3", key)
    key = ALIASES.get(key, key)
    if key in KNOWN:
        return key
    # Keep only known public brand names for non-public or unsupported deployments.
    for item in BRANDS:
        if key.startswith(item):
            return item
    return OTHER


def canonical(raw):
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8", "ignore")
    return _canonical(raw) if isinstance(raw, str) and 0 < len(raw) <= 180 else OTHER


def display(key):
    if key == OTHER:
        return "未识别"
    if key in BRANDS:
        return BRANDS[key]
    if key.startswith("claude-"):
        return key.replace("-", " ").title()
    if key.startswith("gpt-"):
        return "GPT-" + key[4:].replace("-", " ").title()
    if key == "deepseek-flash":
        return "DeepSeek Flash"
    if key.startswith("qwen"):
        return "Qwen" + key[4:].replace("-", " ").title()
    if key.startswith("glm-"):
        return "GLM-" + key[4:].replace("-", " ").title()
    title = brand(key)
    return ((title or "") + " " + key.split("-", 1)[-1].replace("-", " ").title()).strip()


@dataclass(frozen=True)
class Estimate:
    value: Decimal
    saved: Decimal
    covered: int
    prices_as_of: str
    breakdown: tuple


def quote(usage, path=None):
    data = book(path)
    value, saved, covered = Decimal(0), Decimal(0), 0
    details = []
    for key, vals in sorted(usage.items()):
        rates = data["rates"].get(key)
        if not rates or any(v and rate is None for v, rate in zip(vals, rates)):
            details.append((key, sum(vals), None, None))
            continue
        amt = sum(v * Decimal(str(rate or 0)) for v, rate in zip(vals, rates)) / 1_000_000
        if rates[0] is None or rates[-1] is None:
            details.append((key, sum(vals), None, None))
            continue
        baseline = (
            sum(vals[:3]) * Decimal(str(rates[0])) + vals[3] * Decimal(str(rates[-1]))
        ) / 1_000_000
        value += amt
        saved += baseline - amt
        covered += sum(vals)
        details.append((key, sum(vals), amt, baseline - amt))
    return Estimate(value, saved, covered, data["as_of"], tuple(details))
