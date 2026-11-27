"""Tests for the agent-matrix estimator, min-cost assignment and gap detector (issue 4).
Run: python3 -m unittest discover -s checks -p test_schedule_method.py
"""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import schedule_method as sm  # noqa: E402


AGENTS = [
    {"name": "tier_free", "classes": ["code", "bulk"], "default_cost": 0.0, "seconds": 60.0},
    {"name": "tier_mid", "classes": ["code", "bulk"], "default_cost": 0.02, "seconds": 30.0},
    {"name": "tier_top", "classes": ["code", "architecture"], "default_cost": 0.20, "seconds": 45.0},
]

LEDGER = [
    {"class": "code", "agent": "tier_free", "oracle": "pass", "cost": 0.0},
    {"class": "code", "agent": "tier_free", "oracle": "pass", "cost": 0.0},
    {"class": "code", "agent": "tier_free", "oracle": "fail", "cost": 0.0},
    {"class": "code", "agent": "tier_mid", "oracle": "pass", "cost": 0.02},
    {"class": "bulk", "agent": "tier_free", "oracle": "fail", "cost": 0.0},
    {"class": "bulk", "agent": "tier_free", "oracle": "fail", "cost": 0.0},
    {"class": "bulk", "agent": "tier_free", "oracle": "fail", "cost": 0.0},
    {"class": "bulk", "agent": "tier_free", "oracle": "fail", "cost": 0.0},
    {"class": "bulk", "agent": "tier_free", "oracle": "pass", "cost": 0.0},
    {"class": "code", "agent": "tier_free", "oracle": "rate_limit", "cost": 0.0},
]


class ScheduleMethod(unittest.TestCase):
    def test_laplace_pass_rate_ignores_non_judged_rows(self):
        # tier_free on code: 2 passes, 1 fail (rate_limit ignored) -> (2+1)/(3+2) = 0.6
        self.assertAlmostEqual(sm.p_pass(LEDGER, "code", "tier_free"), 0.6)
        # unseen agent on architecture -> Laplace prior (0+1)/(0+2) = 0.5
        self.assertAlmostEqual(sm.p_pass(LEDGER, "architecture", "tier_top"), 0.5)

    def test_cost_per_correct_prices_money_and_time(self):
        # tier_mid on code: 1 pass -> p_pass = 2/3, expected_cost = 0.02 -> 0.03 without time
        self.assertAlmostEqual(
            sm.cost_per_correct(LEDGER, "code", AGENTS[1], usd_per_hour=0.0), 0.03
        )
        # with usd_per_hour = 3.60, 30s adds 0.03 -> (0.02 + 0.03) / (2/3) = 0.075
        self.assertAlmostEqual(
            sm.cost_per_correct(LEDGER, "code", AGENTS[1], usd_per_hour=3.60), 0.075
        )

    def test_min_cost_assignment_respects_capabilities_and_quality_floor(self):
        tasks = [
            {"id": "t-code", "class": "code"},
            {"id": "t-arch", "class": "architecture"},
            {"id": "t-bulk", "class": "bulk"},
        ]
        # Without quality floor, tier_free wins code and bulk at 0 cost; tier_top is sole capable on architecture
        plan = sm.assign_min_cost(tasks, AGENTS, LEDGER, quality_floor=0.0)
        self.assertEqual(plan, {"t-code": "tier_free", "t-arch": "tier_top", "t-bulk": "tier_free"})
        # With quality_floor = 0.40 on bulk, tier_free has (1+1)/(5+2) = 2/7 < 0.40 -> moves to tier_mid (0.50)
        strict = sm.assign_min_cost([{"id": "t-bulk", "class": "bulk"}], AGENTS, LEDGER, quality_floor=0.40)
        self.assertEqual(strict["t-bulk"], "tier_mid")
        with self.assertRaises(ValueError):
            sm.assign_min_cost([{"id": "t-impossible", "class": "code"}], AGENTS, LEDGER, quality_floor=0.99)

    def test_gap_detector_flags_underperforming_class_agent_pairs(self):
        gaps = sm.detect_gaps(LEDGER, pass_floor=0.40, min_attempts=5)
        self.assertEqual([(g["class"], g["agent"]) for g in gaps], [("bulk", "tier_free")])

    def test_rule_document_exists(self):
        rule = HERE.parent / "research" / "dag-scheduling" / "rule.md"
        self.assertTrue(rule.is_file())


if __name__ == "__main__":
    unittest.main()
