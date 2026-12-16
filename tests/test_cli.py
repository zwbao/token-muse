"""Exercise actual CLI in a synthetic home, denying network calls in-process."""

import contextlib
import csv
import io
import json
import socket
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))
import check_install  # noqa: E402
from muse.poster import ART, cast, render  # noqa: E402
from muse.report import Report  # noqa: E402
from token_muse import entry  # noqa: E402


class Installation(unittest.TestCase):
    def test_install_check_covers_runtime_files(self):
        required = set(check_install.REQUIRED)
        scripts = set((ROOT / "scripts").rglob("*.py")) | {ROOT / "scripts/run"}
        assets = {
            p for p in (ROOT / "assets").rglob("*") if p.suffix in {".json", ".ttf", ".png", ".svg"}
        }
        self.assertTrue({p.relative_to(ROOT).as_posix() for p in scripts | assets} <= required)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(check_install.main(ROOT), 0)

    def test_incomplete_root_fails_without_exposing_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "SKILL.md").write_text("marker")
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                self.assertEqual(check_install.main(root), 2)
            self.assertIn("安装不完整", stderr.getvalue())
            self.assertNotIn(tmp, stderr.getvalue())

    def test_truncated_sticker_is_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "team-t.png"
            path.write_bytes((ROOT / "assets/team-t.png").read_bytes()[:-5])
            self.assertFalse(check_install.usable(path))


class Offline(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.home = Path(td.name)
        self.raw = self.home / ".claude/projects/app/a.jsonl"
        self.raw.parent.mkdir(parents=True)
        self.secret = "PRIVATE_TEXT_NEVER_EXPORT_9d1c"
        self.raw.write_text(
            json.dumps(
                {
                    "timestamp": "2023-01-01T01:00:00Z",
                    "type": "assistant",
                    "message": {
                        "id": self.secret,
                        "model": "claude-opus-4-6",
                        "content": self.secret,
                        "usage": {
                            "input_tokens": 120,
                            "output_tokens": 30,
                            "cache_read_input_tokens": 50,
                            "cache_creation_input_tokens": 10,
                        },
                    },
                }
            )
            + "\n"
        )
        self.image = self.home / "year.png"
        self.audit = self.home / "audit.csv"
        self.copy = self.home / "copy.txt"
        self.snap = self.home / "snapshot.json"

    def invoke(self, *args):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with (
            patch.object(sys, "argv", ["token-muse", *map(str, args)]),
            patch.object(socket, "socket", side_effect=AssertionError("unexpected socket")),
            patch.object(socket, "getaddrinfo", side_effect=AssertionError("unexpected DNS")),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            code = entry()
        messages = stdout.getvalue() + stderr.getvalue()
        self.assertNotIn(self.secret, messages)
        self.assertNotIn(str(self.home), messages)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_scan_export_render_and_privacy(self):
        before = self.raw.read_bytes()
        code, stdout, stderr = self.invoke(
            "--home",
            self.home,
            "--year",
            2023,
            "--tz",
            "UTC",
            "--export",
            self.snap,
            "--out",
            self.image,
            "--audit",
            self.audit,
            "--caption",
            self.copy,
            "--scale",
            "1",
            "--handle",
            "小云",
        )
        self.assertEqual(code, 0, stderr)
        self.assertNotIn("210", stdout)
        self.assertEqual(self.raw.read_bytes(), before)
        for p in [self.snap, self.image, self.audit, self.copy]:
            payload = p.read_bytes()
            self.assertNotIn(self.secret.encode(), payload)
            self.assertNotIn(str(self.home).encode(), payload)
        self.assertNotIn("小云", self.snap.read_text())
        words = self.copy.read_text(encoding="utf-8")
        self.assertIn("初次组队", words)
        self.assertIn("Claude Opus 4.6", words)
        for term in ("小云", "$", "Claude Code", "@"):
            self.assertNotIn(term, words)
        r = Report.load(self.snap)
        self.assertEqual(r.total, 210)
        self.assertEqual(r.versions["claude-opus-4.6"], [120, 50, 10, 30])
        with self.audit.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))
        self.assertEqual(int(rows[1][5]), 210)
        self.assertAlmostEqual(float(rows[1][10]), 0.0014375)
        with Image.open(self.image) as im:
            self.assertEqual(im.size, (1600, 1000))
            self.assertEqual(im.format, "PNG")
            self.assertFalse(im.getexif())
        with Image.open(self.image) as im:
            im.verify()
        other = self.home / "from-snapshot.png"
        with patch("muse.collect.collect", side_effect=AssertionError("unexpected scan")):
            code, stdout, stderr = self.invoke(
                "--input", self.snap, "--scale", 1, "--handle", "小云", "--out", other, "--stats"
            )
        self.assertEqual(code, 0, stderr)
        self.assertEqual(self.image.read_bytes(), other.read_bytes())
        self.assertEqual(json.loads(stdout)["total"], 210)
        self.assertEqual(json.loads(stdout)["estimated_usd"], 0.0014375)

    def test_avoid_overwrite_and_demo_as_fallback(self):
        self.image.write_bytes(b"existing")
        code, _, _ = self.invoke("--demo", "--out", self.image)
        self.assertEqual(code, 2)
        self.assertEqual(self.image.read_bytes(), b"existing")
        code, _, _ = self.invoke(
            "--year", "2024", "--home", self.home, "--out", self.image, "--force"
        )
        self.assertEqual(code, 2)
        self.assertEqual(self.image.read_bytes(), b"existing")
        invalid = self.home / "bad.json"
        invalid.write_text("broken-" + self.secret)
        code, _, _ = self.invoke("--input", invalid, "--out", self.image, "--force")
        self.assertEqual(code, 2)
        self.assertEqual(self.image.read_bytes(), b"existing")

    def test_demo_never_scans(self):
        with patch("muse.collect.collect", side_effect=AssertionError("unexpected scan")):
            code, out, err = self.invoke("--demo", "--stats", "--out", self.image, "--scale", 1)
        self.assertEqual(code, 0, err)
        self.assertTrue(json.loads(out)["sample"])

    def test_coverage_and_gallery_never_read_a_home(self):
        with patch("muse.collect.collect", side_effect=AssertionError("unexpected scan")):
            code, out, err = self.invoke("--coverage")
            self.assertEqual(code, 0, err)
            self.assertEqual(json.loads(out)["families"], len(ART))
            self.assertFalse(self.image.exists())
            code, out, err = self.invoke("--gallery", "--out", self.image, "--scale", 1)
            self.assertEqual(code, 0, err)
            with Image.open(self.image) as im:
                self.assertEqual(im.width, 1600)
                self.assertFalse(im.info)

    def test_disabled_qr_and_extended_stats(self):
        code, out, err = self.invoke(
            "--no-qr", "--stats", "--demo", "--out", self.image, "--scale", 1
        )
        self.assertEqual(code, 0, err)
        stats = json.loads(out)
        self.assertEqual(stats["level"], 9)
        self.assertEqual(stats["playstyle"], "年度常驻嘉宾")
        self.assertEqual(stats["next_threshold"], 90_000_000_000)
        self.assertEqual(stats["unpriced_rows"], 0)
        with Image.open(self.image) as im:
            self.assertNotEqual(im.getpixel((1406, 774)), (23, 38, 64))

    def test_art_sources_and_order(self):
        for brand, variants in ART.items():
            for sprite in variants:
                with Image.open(ROOT / "assets" / f"team-{sprite[0]}.png") as im:
                    self.assertEqual(im.mode, "RGBA")
                    self.assertEqual(im.width, im.height)
                    self.assertIn(int(sprite[1]), range(4))
        r = Report(2012, "UTC", "2013-01-01")
        for n, md in enumerate(("gpt-5.4", "gpt-5.5", "gpt-5.6-sol"), 1):
            r.add("2012-12-31", "Local", n, 0, 0, md)
        r.finish()
        self.assertEqual(len({x[-1] for x in cast(r, "model")}), 3)
        self.assertEqual(render(r, scale=1).size, (1600, 1000))

    def test_generic_mascots_never_create_model_ranks(self):
        r = Report(2021, "UTC", "2022-01-01")
        r.add("2021-02-01", "Local", 500, 0, 0, "private-deployment")
        self.assertEqual(cast(r.finish(), "model"), [])
        self.assertEqual(render(r, scale=1).size, (1600, 1000))
        for n, model in enumerate(("llama", "mistral", "gemma"), 1):
            r.add("2021-02-03", "Local", n, 0, 0, model)
        squad = cast(r.finish(), "model")
        self.assertEqual([m[0] for m in squad], ["Gemma", "Mistral", "Llama"])
        self.assertEqual([m[-1] for m in squad], ["g2", "g1", "g0"])
        self.assertEqual(render(r, scale=1).size, (1600, 1000))
