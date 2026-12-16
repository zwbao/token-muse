"""Local sticker prices. Only public IDs in the registry may leave the parser."""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from decimal import Decimal, localcontext
from functools import lru_cache
from pathlib import Path

from .errors import InputError

PRICES = Path(__file__).resolve().parents[2] / "assets/prices-usd.json"
COLUMNS = ["input", "cache_read", "cache_write", "output"]
OTHER = "unknown"

# The values are shared with the sticker atlas. Short family IDs are intentionally
# allowed in old snapshots. A family name on its own never implies a unit price.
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
    "muse": "Meta Muse",
    "nemotron": "Nemotron",
    "phi": "Phi",
    "composer": "Composer",
    "ernie": "文心",
    "ling": "Ling",
    "spark": "讯飞星火",
    "yi": "Yi",
    "cohere": "Cohere",
    "perplexity": "Perplexity",
    "amazon": "Amazon",
    "granite": "Granite",
    "aion": "Aion",
    "sakana": "Sakana",
    "inkling-family": "Inkling",
    "solar": "Solar",
    "hermes": "Hermes",
    "liquid": "Liquid",
    "baichuan": "百川",
    "reflection": "Reflection",
    "jamba": "Jamba",
    "kat": "KAT",
    "longcat": "LongCat",
    "macaron": "Macaron",
    "thedrummer": "TheDrummer",
    "bonsai": "Bonsai",
    "perceptron": "Perceptron",
    "schematron": "Schematron",
    "reka": "Reka",
    "relace": "Relace",
    "morph": "Morph",
    "juice": "Juice",
    "daisyrose": "DaisyRose",
    "midm": "Mi:dm",
    "ripple": "Ripple",
    "motif": "Motif",
    "particle": "Particle",
    "glimpse-family": "Glimpse",
    "fireworks": "Fireworks",
    "palmyra": "Palmyra",
    "ui-tars": "UI-TARS",
    "dolphin": "Dolphin",
    "chimera": "Chimera",
    "lunaris": "Lunaris",
    "mythomax": "MythoMax",
    "scaledown": "ScaleDown",
    "flint": "Flint",
    "trinity": "Trinity",
}
PREFIXES = {
    **{k: k for k in BRANDS},
    "inkling": "inkling-family",
    "glimpse": "glimpse-family",
    "dola-seed": "doubao",
    "chatgpt": "gpt",
    "openai": "gpt",
    "o1": "gpt",
    "o3": "gpt",
    "o4": "gpt",
    "moonshot": "kimi",
    "chatglm": "glm",
    "qwq": "qwen",
    "qvq": "qwen",
    "seed": "doubao",
    "hy3": "hunyuan",
    "hy4": "hunyuan",
    "hy-mt": "hunyuan",
    "step": "stepfun",
    "codestral": "mistral",
    "magistral": "mistral",
    "ministral": "mistral",
    "voxtral": "mistral",
    "pixtral": "mistral",
    "meta-llama": "llama",
    "meta-muse": "muse",
    "nvidia-nemotron": "nemotron",
    "cursor-composer": "composer",
    "lingsante": "ling",
    "ring": "ling",
    "command": "cohere",
    "north": "cohere",
    "c4ai-aya": "cohere",
    "sonar": "perplexity",
    "nova": "amazon",
    "ergo": "amazon",
    "fugu": "sakana",
    "lfm": "liquid",
    "beam": "reflection",
    "ai21-jamba": "jamba",
    "cydonia": "thedrummer",
    "skyfall": "thedrummer",
    "unslopnemo": "thedrummer",
    "ternary-bonsai": "bonsai",
    "ember": "fireworks",
    "l3-lunaris": "lunaris",
    "deepseek-r1t2-chimera": "chimera",
    "toolcall": "scaledown",
    "arcee": "trinity",
    "通义千问": "qwen",
    "千问": "qwen",
    "通义": "qwen",
    "智谱": "glm",
    "混元": "hunyuan",
    "豆包": "doubao",
    "讯飞星火": "spark",
    "星火": "spark",
    "文心一言": "ernie",
    "文心": "ernie",
    "阶跃星辰": "stepfun",
    "月之暗面": "kimi",
    "百川": "baichuan",
    "深度求索": "deepseek",
    "零一万物": "yi",
    "百灵": "ling",
    "小米": "mimo",
}
START = re.compile(
    r"^(" + "|".join(map(re.escape, sorted(PREFIXES, key=len, reverse=True))) + r")(?=$|[-.:0-9])"
)
ALIASES = {
    "xfyun-spark-lite": "spark-lite",
    "muse-ember-1.1-20261208-free": "muse-ember-1.1-free",
    "doubao-seed-1-8-251215": "doubao-seed-1.8",
    "doubao-seed-2-0-pro": "doubao-seed-2-0-pro-260215",
    "doubao-seed-2-0-code": "doubao-seed-2-0-code-preview-260215",
    "doubao-seed-2-0-code-preview": "doubao-seed-2-0-code-preview-260215",
    "doubao-seed-2-0-lite": "doubao-seed-2-0-lite-260428",
    "doubao-seed-2-0-mini": "doubao-seed-2-0-mini-260428",
    "doubao-seed-2-1-pro": "doubao-seed-2-1-pro-260915",
    "doubao-seed-2-1-lite": "doubao-seed-2-1-lite-260915",
    "doubao-seed-2-1-turbo": "doubao-seed-2-1-turbo-260628",
    "doubao-seed-2-2-turbo": "doubao-seed-2-2-turbo-261215",
    "gemini-3-flash": "gemini-3-flash-preview",
    "gemini-3-pro": "gemini-3-pro-preview",
    "glm-5.0-turbo": "glm-5-turbo",
    "hy3": "hunyuan-3",
    "hunyuan-4-flash": "hy4-flash",
    "hunyuan-4-preview": "hy4-preview",
    "hunyuan-4-preview-f": "hy4-preview-f",
    "k3": "kimi-k3",
    "k3.1-pro": "kimi-k3.1-pro",
    "k2.5": "kimi-k2.5",
    "k2.6": "kimi-k2.6",
    "k2.7-code": "kimi-k2.7-code",
    "cursor-composer-2": "composer-2",
    "cursor-composer-2-fast": "composer-2-fast",
    "ai21.jamba-1-5-large-v1:0": "jamba-1.5-large",
    "ai21.jamba-1-5-mini-v1:0": "jamba-1.5-mini",
    "qwen3.5-plus-2026-04-20": "qwen3.5-plus-20260420",
    "claude-3.5-sonnet": "claude-sonnet-3.5",
    "claude-3.7-sonnet": "claude-sonnet-3.7",
    "claude-3.5-haiku": "claude-haiku-3.5",
    "muse-ember-1.1-(free)": "muse-ember-1.1-free",
    "toolcall-free": "scaledown-toolcall-free",
    "toolcall-fast-free": "scaledown-toolcall-fast-free",
}


def book(path=None):
    data = json.loads(Path(path or PRICES).read_text("utf-8"))
    if data.get("units") != "USD / 1M tokens" or data.get("columns") != COLUMNS:
        raise InputError("价表的单位或字段顺序有误")
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", data.get("as_of", "")):
        raise InputError("价表需要 YYYY-MM-DD 格式的日期")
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


DEFAULT = book()
KNOWN = set(DEFAULT["rates"]) | set(DEFAULT["unpriced"]) | set(BRANDS)


def family(key):
    m = START.match(key)
    return PREFIXES[m[1]] if m else OTHER


def brand(key):
    return BRANDS.get(family(key))


@lru_cache(maxsize=1024)
def _canonical(raw):
    path = raw.lower().strip().replace("_", "-").replace(" ", "-")
    key = path.rsplit("/", 1)[-1]
    # Only strip known client wrappers. Unknown deployments remain anonymous.
    key = re.sub(r"^antigravity-(?=claude-|gemini-)", "", key)
    key = re.sub(r"^cursor-(?=grok-|gpt-|claude-|gemini-|composer-)", "", key)
    if path in {"spark/lite", "xfyun/lite", "iflytek/lite"}:
        return "spark-lite"
    if path.endswith("/scaledown/summarize") or path.endswith("/scaledown/extract"):
        return "scaledown-" + key
    key = re.sub(r"^doubao-seed-(\d)\.(\d)-", r"doubao-seed-\1-\2-", key)
    if key in KNOWN:
        # An explicitly qualified marketplace can differ from the first-party
        # offering, e.g. free on Z.AI and paid on OpenRouter.
        if path.endswith(("z-ai/glm-4.7-flash", "deepseek/deepseek-chat")) or (
            path.startswith("openrouter/") and key in ("glm-4.7-flash", "deepseek-chat")
        ):
            return key + "-or"
        return key
    if path in ("scaledown/summarize", "scaledown/extract"):
        return "scaledown-" + key
    key = re.sub(r"^(?:us\.|eu\.|apac\.)?(?:anthropic|openai|google|xai|amazon|meta)\.", "", key)
    key = re.sub(
        r"^(?:meta-llama-|nvidia-nemotron-|meta-muse-)", lambda m: m[0].split("-", 1)[1], key
    )
    key = re.sub(r":(free|batch|tee)$", r"-\1", key)
    if key in KNOWN:
        return key
    # Match a dated edition before falling back to a standard model. A free
    # route must never accidentally lose its suffix and inherit a paid rate.
    key = ALIASES.get(key, key)
    if key in KNOWN:
        return key
    key = re.sub(
        r"-(?:tiered-high|high-fast|medium-fast|thinking|high|medium|low|xhigh|build)$", "", key
    )
    key = re.sub(r"(?:-20[0-9]{6}(?:-v\d+:\d+)?|-20[0-9]{2}-\d\d-\d\d|\[1m\]|-latest)$", "", key)
    key = re.sub(r"^claude-(\d)-(\d)-(opus|sonnet|haiku|fable)$", r"claude-\3-\1.\2", key)
    key = re.sub(r"^claude-(opus|sonnet|haiku|fable|mythos)-(\d)-(\d)$", r"claude-\1-\2.\3", key)
    key = ALIASES.get(key, key)
    return key if key in KNOWN else family(key)


def canonical(raw):
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8", "ignore")
    return _canonical(raw) if isinstance(raw, str) and 0 < len(raw) <= 180 else OTHER


def display(key):
    if key == OTHER:
        return "未识别"
    if key == "codex":
        return "Codex"
    if key in ("inkling-family", "glimpse-family"):
        return BRANDS[key] + " · 未分版"
    if key.endswith("-or"):
        return display(key[:-3]) + " · OR"
    if key in BRANDS:
        return BRANDS[key]
    if key.startswith("doubao-seed-"):
        name = re.sub(r"^(\d)-(\d)-", r"\1.\2-", key[12:])
        return "豆包 " + name.replace("-", " ").title()
    if key.startswith("seed-"):
        return "Seed " + re.sub(r"^(\d)-(\d)-", r"\1.\2-", key[5:]).replace("-", " ").title()
    if key.startswith("deepseek-"):
        return "DeepSeek " + key[9:].replace("-", " ").title()
    if key.startswith("gpt-oss-"):
        return "GPT-OSS " + key[8:].replace("-", " ").upper()
    if key.startswith("gpt-"):
        return (
            "GPT-"
            + key[4:].split("-", 1)[0]
            + (" " + key.split("-", 2)[2].replace("-", " ").title() if key.count("-") >= 2 else "")
        )
    if key.startswith("qwen"):
        return "Qwen" + key[4:].replace("-", " ").title()
    if key.startswith("glm-"):
        return "GLM-" + key[4:].replace("-", " ").title()
    if key.startswith(("hy4", "hy-mt")):
        return "Hy" + key[2:].replace("-", " ").title()
    if key.startswith(("o1", "o3", "o4")):
        return key
    prefix, _, rest = key.partition("-")
    label = {
        "muse": "Muse",
        "codex": "Codex",
        "lfm": "LFM",
        "ernie": "ERNIE",
        "lingsante": "LingSante",
        "ui": "UI",
        "l3": "L3",
        "c4ai": "C4AI",
    }.get(prefix, BRANDS.get(prefix, prefix.title()))
    suffix = " ".join(
        x.upper() if re.fullmatch(r"(?:\d+[bt]|or|tee|vl|mt|oss|tars|a\d+b)", x) else x.title()
        for x in rest.split("-")
    )
    return (label + " " + suffix).strip()


def reason(key, values, card=DEFAULT):
    """Blank for covered rows, otherwise explain why this row was left out."""
    if key == OTHER:
        return "没有可识别的公开型号"
    if key in BRANDS:
        return "只识别到家族，无法确定具体单价"
    rates = card["rates"].get(key)
    if rates is None:
        return DEFAULT.get("unpriced", {}).get(key, "价表未列出该型号")
    missing = [
        label
        for n, (label, usage, price) in enumerate(
            zip(("输入", "缓存读取", "缓存写入", "输出"), values, rates)
        )
        if price is None and (usage or n in (0, 3))
    ]
    return "缺少" + "、".join(missing) + "单价" if missing else ""


def coverage(card=DEFAULT):
    ids = set(KNOWN) - set(BRANDS)
    priced = {k for k in ids if not reason(k, [1, 0, 0, 1], card)}
    full = {k for k in priced if not reason(k, [1, 1, 1, 1], card)}
    return {
        "as_of": card["as_of"],
        "families": len(set(BRANDS.values())),
        "tariff_ids": len(ids),
        "input_and_output": len(priced),
        "all_four_buckets": len(full),
        "partial_cache": len(priced - full),
        "explicitly_free": sum(not any(card["rates"][k]) for k in full),
        "unpriced": {k: reason(k, [1, 0, 0, 1], card) for k in sorted(ids - priced)},
    }


@dataclass(frozen=True)
class Estimate:
    value: Decimal
    saved: Decimal
    covered: int
    prices_as_of: str
    breakdown: tuple


def quote(usage, path=None):
    data = book(path) if path else DEFAULT
    value, saved, covered = Decimal(0), Decimal(0), 0
    details = []
    with localcontext() as ctx:
        ctx.prec = 50
        for key, vals in sorted(usage.items()):
            if reason(key, vals, data):
                details.append((key, sum(vals), None, None))
                continue
            rates = data["rates"][key]
            amt = sum(v * Decimal(str(rate or 0)) for v, rate in zip(vals, rates)) / 1_000_000
            baseline = (
                sum(vals[:3]) * Decimal(str(rates[0])) + vals[3] * Decimal(str(rates[3]))
            ) / 1_000_000
            value += amt
            saved += baseline - amt
            covered += sum(vals)
            details.append((key, sum(vals), amt, baseline - amt))
    return Estimate(value, saved, covered, data["as_of"], tuple(details))
