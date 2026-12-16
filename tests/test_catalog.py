"""Frozen public model IDs, synthetic usage and a dependency-free QR payload check."""

import csv
import io
import json
import sys
import unittest
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from muse.honors import LEVELS, style, tier, title  # noqa: E402
from muse.poster import ART, cast, compact, money, pct, render  # noqa: E402
from muse.pricing import (  # noqa: E402
    ALIASES,
    BRANDS,
    DEFAULT,
    KNOWN,
    OTHER,
    brand,
    canonical,
    coverage,
    display,
    quote,
    reason,
)
from muse.repo_qr import LINK, MODULES  # noqa: E402
from muse.report import Report, demo  # noqa: E402
from token_muse import audit  # noqa: E402


def sample():
    return Report(2024, "UTC", "2025-01-01")


class Registry(unittest.TestCase):
    def test_prices_have_sources_and_every_unpriced_id_has_a_reason(self):
        rates = DEFAULT["rates"]
        gaps = DEFAULT["unpriced"]
        self.assertFalse(rates.keys() & gaps.keys())
        self.assertFalse(rates.keys() & BRANDS.keys())
        self.assertEqual(set(DEFAULT["origin"]), set(rates))
        for k in rates:
            label, url = DEFAULT["sources"][DEFAULT["origin"][k]]
            self.assertTrue(label and url.startswith("https://"))
            self.assertFalse(reason(k, [1, 0, 0, 1]), k)
        for k in set(gaps) | set(BRANDS) | {OTHER}:
            self.assertTrue(reason(k, [1, 0, 0, 1]), k)
            self.assertIsNone(quote({k: [1, 0, 0, 1]}).breakdown[0][2])
        info = coverage()
        self.assertEqual(info["tariff_ids"], len(rates) + len(gaps))
        self.assertEqual(info["input_and_output"], len(rates))
        self.assertEqual(info["all_four_buckets"] + info["partial_cache"], len(rates))
        self.assertEqual(info["explicitly_free"], sum(not any(v) for v in rates.values()))
        self.assertEqual(info["unpriced"], gaps)
        self.assertEqual(info["families"], len(ART))

    def test_yi_historical_rate_leaves_cache_reads_unpriced(self):
        k = canonical("01ai/yi-lightning")
        self.assertEqual(k, "yi-lightning")
        self.assertEqual(DEFAULT["origin"][k], "yi-old")
        result = quote({k: [1_000_000, 0, 0, 1_000_000]})
        self.assertEqual(result.value, Decimal("0.28"))
        self.assertEqual(result.covered, 2_000_000)
        cached = quote({k: [1_000_000, 1, 0, 1_000_000]})
        self.assertEqual(cached.covered, 0)
        self.assertIsNone(cached.breakdown[0][2])

    def test_registry_is_idempotent_and_poster_names_never_collide(self):
        names = set()
        for k in KNOWN:
            with self.subTest(k=k):
                self.assertEqual(canonical(k), k)
                self.assertIn(brand(k), ART)
                self.assertNotIn(display(k), names)
                names.add(display(k))
        for alias, k in ALIASES.items():
            self.assertIn(k, KNOWN)
            self.assertEqual(canonical(alias), k)
        self.assertEqual(set(ART), set(BRANDS.values()))
        self.assertEqual(set(ART), set(map(brand, DEFAULT["rates"])))
        self.assertEqual(len({cells[0] for cells in ART.values()}), len(ART))

    def test_snapshot_of_standard_text_models(self):
        # 16 Dec 2026: output_modalities == ["text"], input and output > 0,
        # no rolling provider aliases (~) or route suffixes (:batch, :tee, :free).
        keys = (ROOT / "tests/openrouter-20261216.txt").read_text().splitlines()
        self.assertEqual(len(set(keys)), 308)
        self.assertEqual(len({k.split("/")[0] for k in keys}), 52)
        for raw in keys:
            with self.subTest(raw=raw):
                key = canonical(raw)
                self.assertIn(brand(key), ART)
                self.assertNotIn(key, BRANDS)
                self.assertIn(key, DEFAULT["rates"])
                self.assertGreater(quote({key: [1, 0, 0, 1]}).value, 0)
                self.assertFalse(ART[brand(key)][0].startswith("f"))

    def test_popular_ids_include_a_distinct_free_edition(self):
        # Ranked by tokens through Dec 15, 2026. Capture the name, not usage.
        for raw, expected in [
            ("deepseek/deepseek-v4.1-flash-1017", "DeepSeek"),
            ("meta/muse-ember-1.1:free", "Meta Muse"),
            ("z-ai/glm-5.3-flash", "GLM"),
            ("deepseek/deepseek-v4.1-flash-1214", "DeepSeek"),
            ("deepseek/deepseek-v4.1-flash", "DeepSeek"),
            ("anthropic/claude-opus-5.5", "Claude"),
            ("openai/gpt-6-luna", "GPT"),
            ("moonshotai/kimi-k3.1-pro", "Kimi"),
            ("tencent/hy4-flash", "混元"),
            ("minimax/minimax-m3.1-flash", "MiniMax"),
        ]:
            key = canonical(raw)
            self.assertEqual(brand(key), expected)
            self.assertIn(key, DEFAULT["rates"])
            self.assertEqual(not any(DEFAULT["rates"][key]), raw.endswith(":free"))

    def test_variants_wrappers_and_private_deployments(self):
        for raw, expected in [
            ("antigravity-claude-opus-4-6-thinking", "claude-opus-4.6"),
            ("antigravity-gemini-3-pro-high", "gemini-3-pro-preview"),
            ("cursor-grok-4.6-high-fast", "grok-4.6"),
            ("cursor-composer-2-fast", "composer-2-fast"),
            ("us.anthropic.claude-3-5-sonnet-20241022-v2:0", "claude-sonnet-3.5"),
            ("META-LLAMA/Llama-3.1-8B-Instruct", "llama-3.1-8b-instruct"),
            ("openrouter/openai/gpt-6.3-astra:batch", "gpt-6.3-astra-batch"),
            ("z-ai/glm-4.7-flash", "glm-4.7-flash-or"),
            ("kimi-code/k2.5", "kimi-k2.5"),
            ("hy3", "hunyuan-3"),
            ("hy4-flash-free", "hy4-flash-free"),
            ("hy4-preview-f", "hy4-preview-f"),
            ("doubao-seed-2.1-pro", "doubao-seed-2-1-pro-260915"),
            ("任意平台/豆包", "doubao"),
            ("private/foo-gpt-5.4", "unknown"),
            ("my-company/qwen-internal-group", "qwen"),
        ]:
            self.assertEqual(canonical(raw), expected, raw)
        for raw in ("gpt-5.4:free", "gpt-5.4-free", "claude-opus-5.5:free", "gpt-6-luna:private"):
            self.assertEqual(quote({canonical(raw): [1, 1, 1, 1]}).covered, 0)
        self.assertNotEqual(canonical("hy4-flash"), canonical("hy4-preview-f"))
        self.assertNotEqual(canonical("hy4-flash-free"), canonical("hy4-flash"))

    def test_unavailable_cache_applies_only_when_used(self):
        card = DEFAULT["rates"]
        for k, rates in card.items():
            self.assertEqual(quote({k: [3, 0, 0, 7]}).covered, 10)
            all_buckets = quote({k: [1, 1, 1, 1]})
            self.assertEqual(all_buckets.covered, 0 if None in rates else 4)
        self.assertGreater(quote({"gpt-5.4-pro": [1, 0, 0, 1]}).value, 0)
        self.assertIn("缓存读取", reason("gpt-5.4-pro", [1, 5, 0, 1]))

    def test_audit_free_missing_reference_and_decimal_precision(self):
        r = sample()
        for m in (
            "hy4-flash-free",
            "hy4-preview-f",
            "qwen3.6-max-preview",
            "gpt-5.4-pro",
            "unknown",
        ):
            r.add("2024-02-29", "Local", 1, 1, 1, m)
        q = quote(r.finish().versions)
        rows = list(csv.DictReader(io.StringIO(audit(r, q, None).decode("utf-8-sig"))))
        lookup = {row["模型标识"]: row for row in rows}
        self.assertEqual(lookup["hy4-flash-free"]["计价状态"], "明确免费")
        self.assertEqual(lookup["hy4-preview-f"]["API 折算 USD"], "")
        self.assertIn("缓存读取", lookup["gpt-5.4-pro"]["缺价原因"])
        self.assertIn("AIHubMix", lookup["qwen3.6-max-preview"]["价格来源"])
        self.assertEqual(sum(Decimal(s["API 折算 USD"] or 0) for s in rows), q.value)
        self.assertEqual(q.value, Decimal("0.0000090028"))
        self.assertEqual(q.covered, 6)
        self.assertTrue(all(row["缺价原因"] for row in rows if not row["API 折算 USD"]))

    def test_no_mascot_fallback_for_repeated_known_families(self):
        groups = defaultdict(list)
        for k in sorted(DEFAULT["rates"]):
            groups[brand(k)].append(k)
        for group, ids in groups.items():
            r = sample()
            for n, k in enumerate(ids[:3], 1):
                r.add("2024-01-01", "Local", n, 0, 0, k)
            squad = cast(r.finish(), "model")
            self.assertEqual(len(squad), min(3, len(ids)))
            self.assertEqual({row[1] for row in squad}, {group})
            self.assertEqual(len({row[3] for row in squad}), len(squad))
            self.assertTrue(all(row[3][:2] in ART[group] for row in squad))
            self.assertEqual(len(cast(r, "family")), 1)

    def test_mainstream_families_have_three_distinct_drawings(self):
        for family in (
            "Claude",
            "GPT",
            "Gemini",
            "Grok",
            "DeepSeek",
            "Qwen",
            "GLM",
            "Kimi",
            "MiniMax",
            "豆包",
            "MiMo",
            "混元",
        ):
            self.assertEqual(len(set(ART[family][:3])), 3, family)
        slots = [sprite for poses in ART.values() for sprite in poses]
        self.assertEqual(len(set(slots)), len(slots))

    def test_doubao_expressions_and_solo(self):
        r = sample()
        for n, k in enumerate(
            ("doubao-seed-2.1-pro", "doubao-seed-2.1-lite", "bytedance-seed/seed-2.0-mini")
        ):
            r.add("2024-02-29", "Local", 10 - n, 0, 0, k)
        self.assertEqual([row[3] for row in cast(r.finish(), "model")], ["t1", "t0", "t2"])
        self.assertEqual(cast(r, "family")[0][3], "t3")
        self.assertNotIn("d1", ART["豆包"])


class Honors(unittest.TestCase):
    def test_every_boundary_is_integer_inclusive(self):
        self.assertEqual(len(set(t for _, t in LEVELS)), len(LEVELS))
        self.assertRaises(ValueError, tier, 0)
        for i, (threshold, name) in enumerate(LEVELS, 1):
            self.assertEqual(tier(threshold).number, i)
            self.assertEqual(tier(threshold).name, name)
            if i > 1:
                before = tier(threshold - 1)
                self.assertEqual(before.number, i - 1)
                self.assertEqual(before.next_threshold, threshold)
        self.assertEqual(tier(1).name, "萌新报到")
        self.assertEqual(tier(10**12).name, "万亿俱乐部")
        self.assertGreater(tier(10**13).number, tier(10**12).number)
        self.assertIsNone(tier(10**21).next_threshold)

    def test_same_scale_different_patterns(self):
        a, b = sample(), sample()
        for i in range(30):
            dt = date(2024, 1, 1) + timedelta(days=i)
            a.add(dt, "Local", 100, 0, 0, "gpt-5.4")
            b.add(dt, "Local", 100, 0, 0, ("gpt-5.4", "claude-opus-4.6", "gemini-3-pro")[i % 3])
        self.assertEqual(title(a.finish())[0], title(b.finish())[0])
        self.assertEqual(style(a)[0], "单推人")
        self.assertEqual(style(b)[0], "端水大师")

    def test_units_and_no_false_full_coverage(self):
        self.assertEqual(pct(1, 10**10, 2), "<0.01%")
        self.assertEqual(pct(10**10 - 1, 10**10, 2), ">99.99%")
        self.assertEqual(pct(3, 3, 2), "100.00%")
        self.assertEqual(compact(10**11 - 1), ("<1000", "亿"))
        self.assertEqual(compact(10**12), ("1.00", "万亿"))
        self.assertEqual(compact(10**16), ("1.00", "京"))
        self.assertEqual(money(Decimal("0.00001")), "<$0.01")
        self.assertEqual(money(Decimal("0.01")), "$0.01")
        self.assertEqual(money(Decimal("1250000000000")), "$1.25T")

    def test_extreme_posters_with_long_names(self):
        for n in (1, 10**12, 10**18, 10**21):
            r = sample()
            r.add(
                "2024-01-01", "Local", n, 0, 0, "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free"
            )
            self.assertEqual(render(r, "云" * 32, scale=1).size, (1600, 1000))
            self.assertEqual(title(r)[0], tier(n).name)


def read_link(matrix):
    """Read data codewords of our fixed V3-M, mask 1 QR, without a decoder dependency."""
    bits = []
    up = True
    x = 28
    while x > 0:
        if x == 6:
            x -= 1
        for y in range(28, -1, -1) if up else range(29):
            for col in (x, x - 1):
                if (
                    col == 6
                    or y == 6
                    or (col < 9 and y < 9)
                    or (col < 9 and y >= 21)
                    or (col >= 21 and y < 9)
                    or (20 <= col <= 24 and 20 <= y <= 24)
                ):
                    continue
                bits.append(str(int(matrix[y][col]) ^ (y % 2 == 0)))
        up = not up
        x -= 2
    data = "".join(bits)
    assert data[:4] == "0100"  # byte mode
    count = int(data[4:12], 2)
    end = 12 + count * 8
    assert data[end : end + 4] == "0000"
    return bytes(int(data[j : j + 8], 2) for j in range(12, end, 8)).decode("ascii")


class Sharing(unittest.TestCase):
    def test_actual_pixels_payload_and_margin(self):
        self.assertEqual(read_link(MODULES), LINK)
        self.assertEqual(LINK, "https://github.com/zwbao/token-muse#readme")
        for scale in (1, 2, 3):
            im = render(demo(), "test-local", scale)
            pitch = 5 * scale
            x0, y0 = (n * scale - 37 * pitch // 2 for n in (1476, 844))
            dots = []
            for row in range(37):
                line = ""
                for col in range(37):
                    pixel = im.getpixel(
                        (x0 + col * pitch + pitch // 2, y0 + row * pitch + pitch // 2)
                    )
                    if min(col, row, 36 - col, 36 - row) < 4:
                        self.assertEqual(pixel, (255, 255, 255))
                    else:
                        line += "1" if sum(pixel) < 390 else "0"
                if line:
                    dots.append(line)
            self.assertEqual(tuple(dots), MODULES)
            self.assertEqual(read_link(dots), LINK)
            self.assertFalse(im.info)

    def test_disabled_code_keeps_all_sections(self):
        im = render(demo(), scale=1, qr=False)
        self.assertIsInstance(im, Image.Image)
        self.assertEqual(im.size, (1600, 1000))
        self.assertNotEqual(im.getpixel((1406, 774)), (23, 38, 64))

    def test_bundled_demo_uses_only_the_synthetic_input(self):
        with Image.open(ROOT / "references/example.png") as im:
            self.assertEqual(im.size, (1600, 1000))
            self.assertFalse(im.info)
        self.assertTrue(demo().sample)
        self.assertEqual(
            json.loads((ROOT / "assets/prices-usd.json").read_text(encoding="utf-8")), DEFAULT
        )
