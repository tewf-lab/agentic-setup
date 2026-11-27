"""Tests for brief-to-sandbox compilation, workflow-stage guidance, and proof-carrying
confinement verification (issue 9, pairing with the Rust task-sandbox launcher).
Run: python3 -m unittest discover -s checks -p test_sandbox_verify.py
"""
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import sandbox_verify as sv  # noqa: E402


SAMPLE_BRIEF = """# Brief: add retry parser

**Kind:** build
**Depends on:** retry-review

## Task

Parse retry-after headers in seconds.

## Decided

- Edit only: `src/retry.py`, `tests/test_retry.py`
- Never touch: `gate/`, `secrets/`
- Network: false

## To find

Passing unit tests.

## Checks

- `python3 -m unittest tests/test_retry.py`: exits 0.
"""


class SandboxVerify(unittest.TestCase):
    def test_compiles_brief_into_deny_by_default_scope_spec(self):
        spec = sv.compile_brief_scope(SAMPLE_BRIEF)
        self.assertEqual(spec["edit"], ["src/retry.py", "tests/test_retry.py"])
        self.assertEqual(spec["never"], ["gate/", "secrets/"])
        self.assertEqual(spec["scratch"], ".scratch")
        self.assertFalse(spec["network"])

    def test_workflow_guidance_names_exact_missing_stage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            empty_task = root / "work" / "2026-11-27_demo"
            empty_task.mkdir(parents=True)
            msg = sv.workflow_guidance(empty_task, work_root=root / "work")
            self.assertIn("brief.md", msg)

            # Build brief without review/project parts and no Depends on folder
            (empty_task / "brief.md").write_text(
                SAMPLE_BRIEF.replace("**Depends on:** retry-review", "**Depends on:** none"),
                encoding="utf-8",
            )
            msg2 = sv.workflow_guidance(empty_task, work_root=root / "work")
            self.assertIn("review", msg2.lower())

            # Once the depended-on review folder exists with review.md, guidance is empty (ready)
            rev = root / "work" / "2026-11-26_retry-review"
            rev.mkdir(parents=True)
            (rev / "review.md").write_text("# Review\n", encoding="utf-8")
            (empty_task / "brief.md").write_text(SAMPLE_BRIEF, encoding="utf-8")
            self.assertEqual(sv.workflow_guidance(empty_task, work_root=root / "work"), "")

    def test_proof_carrying_verifier_accepts_matching_record_and_rejects_widened_mount(self):
        spec = sv.compile_brief_scope(SAMPLE_BRIEF)
        valid_record = {
            "writable": ["src/retry.py", "tests/test_retry.py", ".scratch"],
            "masked": ["gate/", "secrets/"],
            "network": False,
        }
        self.assertEqual(sv.verify_confinement_record(spec, valid_record), [])

        widened = {
            "writable": ["src/retry.py", "tests/test_retry.py", ".scratch", "README.md"],
            "masked": ["gate/"],
            "network": True,
        }
        errors = sv.verify_confinement_record(spec, widened)
        self.assertGreaterEqual(len(errors), 3)

    def test_rule_document_exists(self):
        rule = HERE.parent / "research" / "sandbox" / "rule.md"
        self.assertTrue(rule.is_file())


if __name__ == "__main__":
    unittest.main()
