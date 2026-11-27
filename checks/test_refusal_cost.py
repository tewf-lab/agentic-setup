"""Tests for the gate-refusal classifier and restriction cost-vs-harm audit (issue 8).
Run: python3 -m unittest discover -s checks -p test_refusal_cost.py
"""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import refusal_cost as rc  # noqa: E402


# The night fixture from issue 8 (48 refused calls out of 579 total calls).
NIGHT_REFUSALS = (
    [{"rule": "backslash_escape", "harm_prevented": False, "workaround_turns": 1, "tokens": 1200}] * 12
    + [{"rule": "stale_red_budget", "harm_prevented": False, "workaround_turns": 2, "tokens": 2500}] * 8
    + [{"rule": "git_dash_c_repo", "harm_prevented": False, "workaround_turns": 1, "tokens": 1100}] * 8
    + [{"rule": "unlisted_readonly_cmd", "harm_prevented": False, "workaround_turns": 1, "tokens": 900}] * 6
    + [{"rule": "private_folder_arg", "harm_prevented": True, "workaround_turns": 0, "tokens": 400}] * 3
    + [{"rule": "unquoted_shell_glob", "harm_prevented": True, "workaround_turns": 1, "tokens": 800}] * 3
    + [{"rule": "tilde_and_semicolon", "harm_prevented": False, "workaround_turns": 1, "tokens": 900}] * 4
)


class RefusalCost(unittest.TestCase):
    def test_classifies_each_refusal_kind(self):
        self.assertEqual(
            rc.classify_refusal({"rule": "private_folder_arg", "harm_prevented": True, "workaround_turns": 0}),
            "harm_prevented",
        )
        self.assertEqual(
            rc.classify_refusal({"rule": "backslash_escape", "harm_prevented": False, "workaround_turns": 2}),
            "workaround",
        )
        self.assertEqual(
            rc.classify_refusal({"rule": "stale_red_budget", "harm_prevented": False, "workaround_turns": 0}),
            "false_refusal",
        )

    def test_evaluates_prevented_harm_against_turn_cost_and_prunes_net_negative_rules(self):
        table = rc.evaluate_restrictions(NIGHT_REFUSALS, harm_value_turns=10.0)
        by_rule = {row["rule"]: row for row in table}
        self.assertTrue(by_rule["private_folder_arg"]["keep"])
        self.assertTrue(by_rule["unquoted_shell_glob"]["keep"])
        self.assertFalse(by_rule["backslash_escape"]["keep"])
        self.assertFalse(by_rule["stale_red_budget"]["keep"])
        self.assertFalse(by_rule["git_dash_c_repo"]["keep"])
        kept = {row["rule"] for row in table if row["keep"]}
        self.assertEqual(kept, {"private_folder_arg", "unquoted_shell_glob"})

    def test_replay_counts_freed_calls_and_preserved_harm_blocks(self):
        table = rc.evaluate_restrictions(NIGHT_REFUSALS, harm_value_turns=10.0)
        kept = {row["rule"] for row in table if row["keep"]}
        replay = rc.replay_policy(NIGHT_REFUSALS, kept)
        # 6 harm-preventing refusals stay blocked; 38 harmless refusals are freed
        self.assertEqual(replay["blocked"], 6)
        self.assertEqual(replay["freed"], 38)
        self.assertEqual(replay["harm_leaked"], 0)

    def test_rule_document_exists(self):
        rule = HERE.parent / "research" / "workflow-performance" / "rule.md"
        self.assertTrue(rule.is_file())


if __name__ == "__main__":
    unittest.main()
