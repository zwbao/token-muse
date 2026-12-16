"""Exercise actual CLI in a synthetic home, denying network calls in-process."""

import contextlib
import csv
import io
import json
import socket
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))
import check_install  # noqa: E402
from muse.cards import CARD_NAMES  # noqa: E402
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
        self.assertEqual(json.loads(out)["portrait_count"], 4)
        self.check_pages(1)

    def check_pages(self, scale):
        folder = self.image.with_name(self.image.stem + "-小红书")
        self.assertEqual(sorted(p.name for p in folder.iterdir()), list(CARD_NAMES))
        for page in folder.iterdir():
            with Image.open(page) as im:
                self.assertEqual(im.size, (720 * scale, 960 * scale))
                self.assertEqual(im.format, "PNG")
                self.assertFalse(im.info)
                im.verify()
            self.assertNotIn(self.secret.encode(), page.read_bytes())

    def test_merge_home_with_archive_then_replay_without_logs(self):
        other = Report(2023, "UTC", "2023-01-01T01:02")
        other.add(
            "2023-01-01",
            "Codex",
            6,
            10,
            4,
            "gpt-5.4",
            ts_ms=int(other.start.timestamp() + 3660) * 1000,
        )
        kit = self.home / "kit.zip"
        with zipfile.ZipFile(kit, "w") as z:
            z.writestr("kit/snapshot-a.json", json.dumps(other.snapshot()))
            z.writestr("kit/scripts/run", self.secret)
        code, out, err = self.invoke(
            "--home",
            self.home,
            "--sources",
            "claude",
            "--merge",
            kit,
            "--export",
            self.snap,
            "--out",
            self.image,
            "--stats",
        )
        self.assertEqual(code, 0, err)
        results = json.loads(out)
        self.assertEqual(results["total"], 230)
        self.assertEqual(results["until_exclusive"], other.end.isoformat())
        self.assertEqual(results["active_5min_bins"], 1)
        self.assertEqual(results["snapshot_count"], 2)
        self.assertNotIn(self.secret, self.snap.read_text(encoding="utf-8"))
        with Image.open(self.image) as im:
            self.assertEqual(im.size, (3200, 2000))
        self.check_pages(2)
        local = Report(2023, "UTC", "2023-01-01T01:02")
        local.add(
            "2023-01-01",
            "Claude Code",
            130,
            50,
            30,
            "claude-opus-4-6",
            write=10,
            ts_ms=int(local.start.timestamp() + 3600) * 1000,
        )
        b = self.home / "b.json"
        b.write_text(json.dumps(local.snapshot()), encoding="utf-8")
        with patch("muse.collect.collect", side_effect=AssertionError("unexpected scan")):
            code, out, err = self.invoke(
                "--input",
                b,
                "--merge",
                kit,
                "--out",
                self.image,
                "--stats",
                "--force",
                "--export",
                self.snap,
                "--scale",
                1,
            )
            self.assertEqual(code, 0, err)
            self.check_pages(1)
            for k, v in json.loads(out).items():
                self.assertEqual(v, results[k], k)
            code, _, err = self.invoke(
                "--input", self.snap, "--merge", kit, "--out", self.image, "--force"
            )
            self.assertEqual(code, 2)
            self.assertIn("重复", err)

    def test_preflight_and_failed_portrait_preserve_existing_files(self):
        folder = self.home / "year-小红书"
        folder.mkdir()
        last = folder / CARD_NAMES[-1]
        last.write_bytes(b"existing portrait")
        with patch("muse.collect.collect", side_effect=AssertionError("unexpected scan")):
            code, _, err = self.invoke("--out", self.image)
        self.assertEqual(code, 2)
        self.assertIn("同名文件", err)
        self.assertFalse(self.image.exists())
        self.image.write_bytes(b"old wide")
        with patch("muse.cards.render_card", side_effect=OSError("out of space")):
            code, _, _ = self.invoke(
                "--demo", "--out", self.image, "--export", self.snap, "--scale", 1, "--force"
            )
        self.assertEqual(code, 2)
        self.assertEqual(self.image.read_bytes(), b"old wide")
        self.assertEqual(last.read_bytes(), b"existing portrait")
        self.assertFalse(self.snap.exists())
        self.assertFalse(list(self.home.rglob(".token-muse-*")))

    def test_reject_unsafe_output_and_unsupported_merge_modes(self):
        test = self.home / "snap.json"
        test.write_text("untouched", encoding="utf-8")
        for args in [
            ("--demo",),
            ("--gallery",),
            ("--coverage",),
            ("--input", "data.csv"),
            ("--export", test, "--force"),
        ]:
            code, _, _ = self.invoke(*args, "--merge", test, "--out", self.image)
            self.assertEqual(code, 2)
            self.assertFalse(self.image.exists())
        self.assertEqual(test.read_text(encoding="utf-8"), "untouched")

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
        with Image.open(self.home / "year-小红书" / CARD_NAMES[-1]) as im:
            self.assertNotEqual(im.getpixel((512, 720)), (255, 255, 255))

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
