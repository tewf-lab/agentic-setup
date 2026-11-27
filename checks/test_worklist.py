"""Tests for the worklist-to-fixed-point queue method (issue 1): build_queue from all
open work sources, work_to_fixed_point when steps create new items or hit a cap, and
backlog coverage over start plus created items.
Run: python3 -m unittest discover -s checks -p test_worklist.py
"""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import worklist  # noqa: E402


def sample_sources() -> dict:
    return {
        "issues": [
            {"id": "iss-1", "priority": 2, "status": "todo", "owner": "agent", "deps": []},
            {"id": "iss-person", "priority": 1, "status": "waiting", "owner": "agent",
             "deps": [], "blocked_reason": "awaiting owner credential"},
        ],
        "dag": [
            {"id": "dag-child", "priority": 1, "status": "todo", "owner": "agent", "deps": ["iss-1"]},
            {"id": "dag-done", "priority": 0, "status": "done", "owner": "agent", "deps": []},
        ],
        "briefs": [
            {"id": "brief-1", "priority": 1, "status": "todo", "owner": "agent", "deps": []},
        ],
        "requests": [
            {"id": "req-1", "priority": 3, "status": "todo", "owner": "agent", "deps": []},
        ],
    }


class BuildQueue(unittest.TestCase):
    def test_collects_every_source_in_priority_order_and_skips_blocked_or_done(self):
        q = worklist.build_queue(sample_sources())
        self.assertEqual([item["id"] for item in q], ["brief-1", "iss-1", "req-1"])
        self.assertFalse(worklist.at_fixed_point(sample_sources()))

    def test_unblocks_dependent_once_prerequisite_is_done(self):
        src = sample_sources()
        src["issues"][0]["status"] = "done"
        q = worklist.build_queue(src)
        self.assertEqual([item["id"] for item in q], ["brief-1", "dag-child", "req-1"])


class FixedPointLoop(unittest.TestCase):
    def test_converges_when_work_spawns_bounded_followup_work(self):
        src = sample_sources()
        spawned = False

        def step(item: dict, sources: dict) -> list[dict]:
            nonlocal spawned
            item["status"] = "done"
            if item["id"] == "iss-1" and not spawned:
                spawned = True
                new_item = {"id": "iss-2", "priority": 2, "status": "todo", "owner": "agent", "deps": []}
                sources["issues"].append(new_item)
                return [new_item]
            return []

        report = worklist.work_to_fixed_point(src, step, max_steps=20)
        self.assertTrue(report["fixed_point"])
        self.assertEqual(report["done_ids"], ["brief-1", "iss-1", "dag-child", "iss-2", "req-1"])
        self.assertEqual(report["created"], 1)
        # Open at start: iss-1, iss-person, dag-child, brief-1, req-1 = 5; created = 1; closed = 5 -> 5/6
        self.assertAlmostEqual(report["coverage"], 5 / 6)

    def test_stops_at_cap_when_work_grows_faster_than_budget(self):
        src = {"issues": [{"id": "seed", "priority": 1, "status": "todo", "owner": "agent", "deps": []}],
               "dag": [], "briefs": [], "requests": []}
        counter = 0

        def endless(item: dict, sources: dict) -> list[dict]:
            nonlocal counter
            item["status"] = "done"
            counter += 1
            nxt = {"id": f"gen-{counter}", "priority": 1, "status": "todo", "owner": "agent", "deps": []}
            sources["issues"].append(nxt)
            return [nxt]

        report = worklist.work_to_fixed_point(src, endless, max_steps=4)
        self.assertFalse(report["fixed_point"])
        self.assertEqual(len(report["done_ids"]), 4)
        self.assertEqual(report["stopped_by"], "cap")

    def test_coverage_formula_and_empty_case(self):
        self.assertAlmostEqual(worklist.coverage(done_count=6, open_at_start=8, created_count=2), 0.6)
        self.assertIsNone(worklist.coverage(done_count=0, open_at_start=0, created_count=0))


class Specification(unittest.TestCase):
    def test_module_and_rule_doc_exist(self):
        doc = worklist.__doc__ or ""
        for term in ("build_queue", "work_to_fixed_point", "coverage", "fixed point"):
            self.assertIn(term, doc)
        rule = HERE.parent / "research" / "queue-fixed-point" / "rule.md"
        self.assertTrue(rule.is_file())


if __name__ == "__main__":
    unittest.main()
