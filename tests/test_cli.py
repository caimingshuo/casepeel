import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from casepeel.cli import main


class Commands(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.source = self.folder / "prices v2.py"
        self.source.write_text(
            "def ref(x): return x\ndef new(x): return abs(x)\ndef pos(x): return x>=0\n"
        )
        self.args = ["check", str(self.source) + ":new", "--against", str(self.source) + ":ref"]

    def cli(self, *args, code=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            status = main(list(args))
        self.assertEqual(status, code, err.getvalue() + out.getvalue())
        return out.getvalue(), err.getvalue()

    def test_demo(self):
        report, _ = self.cli("demo", "--json")
        self.assertEqual(json.loads(report)["difference"]["args"], [[0]])

    def test_literal_asserts_without_importing(self):
        f = self.folder / "suite.py"
        f.write_text(
            "raise RuntimeError()\nassert new(10)==10\nassert m.new(15)\nassert other(123)\nassert new(x)\nassert new(x=12)\n"
        )
        result, _ = self.cli(*self.args, "--from-tests", str(f), "--json", code=1)
        self.assertEqual(json.loads(result)["seeds_checked"], 2)
        f.write_text("assert new(variable)")
        _, err = self.cli(*self.args, "--from-tests", str(f), code=2)
        self.assertIn("no literal", err)

    def test_predicate_and_seeds(self):
        f = self.folder / "inputs.json"
        f.write_text("[[1],[2]]")
        out, _ = self.cli(*self.args, "--seeds", str(f), "--valid", str(self.source) + ":pos")
        self.assertIn("No difference", out)

    def test_invalid_arguments(self):
        for seed in ("{", "NaN", "7", "[Infinity]"):
            self.cli(*self.args, "--seed", seed, code=2)
        self.cli(*self.args, "--seed", "[]", code=2)
        self.cli(*self.args, "--seed", "[2]", "--budget", "0", code=2)
        self.cli("check", "missing.py:f", "--against", "HEAD", "--seed", "[3]", code=2)

    def test_output_protected(self):
        f = self.folder / "existing.py"
        f.write_text("original")
        for option in ("--html", "--write-test"):
            self.cli(*self.args, "--seed", "[1]", option, str(f), code=2)
            self.assertEqual(f.read_text(), "original")

    def test_test_only_written_on_change(self):
        f = self.folder / "test_change.py"
        self.cli(*self.args, "--seed", "[1]", "--budget", "1", "--write-test", str(f))
        self.assertFalse(f.exists())

    def test_html_and_json(self):
        self.source.write_text("print('loaded')\ndef ref(x): return x\ndef new(x): return 5")
        f = self.folder / "report.html"
        out, err = self.cli(
            *self.args,
            "--seed",
            '["<mark>"]',
            "--no-shrink",
            "--json",
            "--html",
            str(f),
            code=1,
        )
        self.assertIn("loaded", err)
        self.assertEqual(json.loads(out)["difference"]["expected"], "<mark>")
        self.assertNotIn("<mark>", f.read_text(encoding="utf8"))
        self.assertIn("&lt;mark&gt;", f.read_text(encoding="utf8"))

    @unittest.skipUnless(shutil.which("git"), "requires Git")
    def test_git_and_replay(self):
        for argv in (
            ["init", "-q"],
            ["add", self.source.name],
            [
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.org",
                "-c",
                "commit.gpgsign=false",
                "commit",
                "-qm",
                "baseline",
            ],
        ):
            subprocess.run(["git", *argv], cwd=self.folder, check=True)
        original = self.source.read_text()
        self.source.write_text("def new(x): return x\n")
        f = self.folder / "test_change.py"
        self.cli(
            *self.args[:2], "--against", "HEAD", "--seed", "[3]", "--write-test", str(f), code=1
        )

        def replay():
            return subprocess.run(
                [sys.executable, "-IBS", str(f)], capture_output=True, text=True
            )

        red = replay()
        self.assertNotEqual(red.returncode, 0)
        self.assertIn("AssertionError", red.stderr)
        self.source.write_text(original)
        green = replay()
        self.assertEqual(green.returncode, 0, green.stderr)

    def test_signature_error(self):
        self.source.write_text("def new(x): raise ValueError('oops')\ndef ref(x): return x")
        report, _ = self.cli(*self.args, "--seed", "[3]", "--json", code=1)
        self.assertEqual(json.loads(report)["difference"]["error"], "ValueError")
