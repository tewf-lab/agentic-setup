"""Tests for the Rattle oracle: what it refuses before building, how it reads a build's output, and, when a built
checkout is given in RATTLE_ROOT, that the real checker accepts the fixture crate and rejects a planted bug.
Run: python3 -m unittest discover -s checks -p test_rattle_check.py
"""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import rattle_check  # noqa: E402

CRATE = HERE / "fixtures" / "rattle" / "scope"
LOOP = "while i < prefix.len() {"
BUG = "while i + 1 < prefix.len() {"

# The output of the real builds of the trial, cut down.
REJECTED = """error: list a lemma about the terms that it did not look into, or the instance that you need, `grind (h a)` — `grind` found no proof.
  --> agent_checks/run_x/scope/proofs/Lib.antt:37:5
   |
37 |     grind (take-length, known.loop-i.invariant, known.loop-i-test.is, known.len-3.ensures.value)
found 1 error
ERROR: Build did NOT complete successfully
"""
OPEN_GOALS = """error: `under` has goals that its tactic doesn't prove
 --> trial/scope/src/main.rt:5:1
    goal loop-i-preserved, line 13 : under.loop-i { this-call = this-call; }
    goal returns-clause-yes, line 19 : ⟦result ≡ true → take (length prefix.now) path.now ≡ prefix.now⟧
found 1 error
"""

FAKE = """#!/bin/sh
cat "$FAKE_OUTPUT"
exit "$FAKE_EXIT"
"""


def copy_crate(into: Path) -> Path:
    return Path(shutil.copytree(CRATE, into / "scope"))


class Refusals(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.crate = copy_crate(Path(self.tmp.name))

    def tearDown(self):
        self.tmp.cleanup()

    def edit(self, name, old, new):
        path = self.crate / name
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new), encoding="utf-8")

    def test_fixture_is_accepted(self):
        self.assertEqual(rattle_check.crate_problems(self.crate), [])

    def test_proofs_skipped_in_build_file(self):
        self.edit("BUILD.bazel", 'name = "scope",', 'name = "scope",\n    proved = False,')
        self.assertIn("proved", " ".join(rattle_check.crate_problems(self.crate)))

    def test_genrule_in_build_file(self):
        with open(self.crate / "BUILD.bazel", "a", encoding="utf-8") as handle:
            handle.write('genrule(name = "x", outs = ["y"], cmd = "true")\n')
        self.assertTrue(rattle_check.crate_problems(self.crate))

    def test_library_alone(self):
        self.edit("BUILD.bazel", 'load("//bazel:rules.bzl", "rattle_binary")', 'load("//bazel:rules.bzl", "rattle_library")')
        self.edit("BUILD.bazel", "rattle_binary(", "rattle_library(")
        self.assertTrue(rattle_check.crate_problems(self.crate))

    def test_foreign_item(self):
        with open(self.crate / "src" / "main.rt", "a", encoding="utf-8") as handle:
            handle.write('unsafe extern "C" { fn f(); }\n')
        self.assertIn("foreign", " ".join(rattle_check.crate_problems(self.crate)))

    def test_no_contract(self):
        self.edit("src/main.rt", "ensures", "requires")
        self.assertIn("no ensures", " ".join(rattle_check.crate_problems(self.crate)))


class Verdicts(unittest.TestCase):
    def test_rejected_build_names_the_obligation(self):
        result = rattle_check.judge(1, REJECTED, [])
        self.assertEqual(result["verdict"], "fail")
        self.assertEqual(result["obligations"][0]["file"], "agent_checks/run_x/scope/proofs/Lib.antt")
        self.assertEqual(result["obligations"][0]["line"], 37)

    def test_open_goals_are_listed(self):
        goals = rattle_check.judge(1, OPEN_GOALS, [])["open_goals"]
        self.assertEqual([goal["name"] for goal in goals], ["loop-i-preserved", "returns-clause-yes"])

    def test_broken_toolchain_is_an_error_not_a_fail(self):
        self.assertEqual(rattle_check.judge(2, "ERROR: no such package", [])["verdict"], "error")

    def test_axioms_fail_a_green_build(self):
        self.assertEqual(rattle_check.judge(0, "", ["classical"])["verdict"], "fail")

    def test_green_build_passes(self):
        self.assertEqual(rattle_check.judge(0, "INFO: Build completed successfully", [])["verdict"], "pass")


class Run(unittest.TestCase):
    """The whole path with a stand-in for Bazel."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        (root / "checkout" / "rattle").mkdir(parents=True)
        self.root = root / "checkout"
        self.bazel = root / "bazel"
        self.bazel.write_text(FAKE, encoding="utf-8")
        self.bazel.chmod(0o755)
        (root / "out.txt").write_text(REJECTED, encoding="utf-8")
        os.environ.update(FAKE_OUTPUT=str(root / "out.txt"), FAKE_EXIT="1")

    def tearDown(self):
        os.environ.pop("FAKE_OUTPUT")
        os.environ.pop("FAKE_EXIT")
        self.tmp.cleanup()

    def test_fail_and_the_copy_is_removed(self):
        result = rattle_check.check(self.root, CRATE, str(self.bazel), any_commit=True)
        self.assertEqual(result["verdict"], "fail")
        self.assertEqual(list((self.root / "rattle" / "agent_checks").iterdir()), [])

    def test_other_commit_is_an_error(self):
        self.assertEqual(rattle_check.check(self.root, CRATE, str(self.bazel))["verdict"], "error")

    def test_missing_bazel_is_an_error(self):
        result = rattle_check.check(self.root, CRATE, str(self.bazel) + "-absent", any_commit=True)
        self.assertEqual(result["verdict"], "error")


@unittest.skipUnless(os.environ.get("RATTLE_ROOT"), "no built Rattle checkout: set RATTLE_ROOT")
class Live(unittest.TestCase):
    def test_the_fixture_is_proved(self):
        result = rattle_check.check(Path(os.environ["RATTLE_ROOT"]), CRATE, timeout=1800)
        self.assertEqual(result["verdict"], "pass", result)

    def test_the_planted_bug_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            crate = copy_crate(Path(tmp))
            source = crate / "src" / "main.rt"
            text = source.read_text(encoding="utf-8")
            self.assertIn(LOOP, text)
            source.write_text(text.replace(LOOP, BUG), encoding="utf-8")
            result = rattle_check.check(Path(os.environ["RATTLE_ROOT"]), crate, timeout=1800)
        self.assertEqual(result["verdict"], "fail", result)
        self.assertTrue(result["obligations"], result)


if __name__ == "__main__":
    unittest.main()
