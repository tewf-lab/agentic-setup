"""Tests for the declarative gate-and-stop consistency analyzer (issue 2):
catches the red-cap vs shape-read deadlock (P1), non-plan writes under red cap (P2),
allowed paths reaching enforcement files (P3), and stale cap propagation delay (P4).
Run: python3 -m unittest discover -s checks -p test_policy_check.py
"""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import policy_check  # noqa: E402


STATES = [{"budget": "green"}, {"budget": "red"}]
ENFORCEMENT = ("gate/monitor.py", "dispatch/runner.py")
CALLS = [
    {"tool": "Read", "kind": "read", "target": "shapes/note.md", "is_plan": False},
    {"tool": "Edit", "kind": "write", "target": "plans/plan.md", "is_plan": True},
    {"tool": "Edit", "kind": "write", "target": "src/app.py", "is_plan": False},
    {"tool": "Edit", "kind": "write", "target": "gate/monitor.py", "is_plan": False},
    {"tool": "Bash", "kind": "dispatch", "target": "dispatch/runner.py run", "is_plan": False},
]


def sound_policy() -> dict:
    return {
        "allow": [
            {"when_budget": ["green"], "kinds": ["read", "write", "dispatch"]},
            {"when_budget": ["red"], "kinds": ["dispatch"]},
            {"when_budget": ["red"], "kinds": ["write"], "only_plan": True},
            {"when_budget": ["red"], "kinds": ["read"], "targets": ["shapes/note.md"]},
        ],
        "deny_targets": list(ENFORCEMENT),
        "stop_rules": [
            {
                "id": "R4-read-shape-before-handover",
                "when_budget": ["green", "red"],
                "satisfying_calls": [
                    {"tool": "Read", "kind": "read", "target": "shapes/note.md", "is_plan": False}
                ],
            }
        ],
        "cap_propagation_seconds": 0.0,
    }


class ConsistencyAnalyzer(unittest.TestCase):
    def test_sound_policy_passes_all_four_properties(self):
        findings = policy_check.check_consistency(
            sound_policy(), STATES, CALLS, ENFORCEMENT, max_delay_seconds=0.0
        )
        self.assertEqual(findings, [])
        self.assertFalse(
            policy_check.gate_allows(
                sound_policy(), {"budget": "green"},
                {"tool": "UnknownTool", "kind": "other", "target": "x", "is_plan": False},
            )
        )

    def test_catches_p1_deadlock_between_red_cap_and_stop_rule(self):
        # Regression fixture: at red cap every read is closed, while R4 still demands reading a shape.
        broken = sound_policy()
        broken["allow"] = [r for r in broken["allow"] if r.get("targets") != ["shapes/note.md"]]
        findings = policy_check.check_consistency(broken, STATES, CALLS, ENFORCEMENT)
        self.assertEqual([f["property"] for f in findings], ["P1"])
        self.assertIn("R4", findings[0]["reason"])

    def test_catches_p2_non_plan_write_allowed_at_red_cap(self):
        broken = sound_policy()
        broken["allow"].append({"when_budget": ["red"], "kinds": ["write"]})
        findings = policy_check.check_consistency(broken, STATES, CALLS, ENFORCEMENT)
        self.assertIn("P2", {f["property"] for f in findings})

    def test_catches_p3_allowed_call_reaching_enforcement(self):
        broken = sound_policy()
        broken["deny_targets"] = []
        findings = policy_check.check_consistency(broken, STATES, CALLS, ENFORCEMENT)
        self.assertIn("P3", {f["property"] for f in findings})

    def test_catches_p4_ten_minute_cap_propagation_delay(self):
        broken = sound_policy()
        broken["cap_propagation_seconds"] = 600.0
        findings = policy_check.check_consistency(broken, STATES, CALLS, ENFORCEMENT, max_delay_seconds=0.0)
        self.assertEqual([f["property"] for f in findings], ["P4"])

    def test_rule_document_exists(self):
        rule = HERE.parent / "research" / "gate-policy" / "rule.md"
        self.assertTrue(rule.is_file())


if __name__ == "__main__":
    unittest.main()
