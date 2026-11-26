"""The promotion rule of issue 7 over its three functions: the paired savings a shadow records, the lower confidence
bound that promotes a candidate on them, and the break-even that pays for building one. Run:
python3 -m unittest discover -s checks -p test_promotion.py"""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))                              # so promotion imports however the test is started

import promotion  # noqa: E402

# The level the cases run at. Z is the normal quantile of a one-sided 95 per cent bound, the confidence level the
# research step behind the rule names as a default stated once rather than tuned per case; MIN_RECORDS is the
# smallest shadow a plan is willing to pay for, and MARGIN half a task of cost, so a candidate with no spread at all
# and a saving of 1.0 per task clears it with room.
Z = 1.645         # confidence_z: the probability of a standard normal at or below it is about 0.95, one-sided
MARGIN = 0.5
MIN_RECORDS = 5


def judge(incumbent, candidate, margin, min_records=MIN_RECORDS):
    """promote() at the stated confidence level, so a case varies its pairs, its margin or its record, never the
    level."""
    return promotion.promote(incumbent, candidate, margin=margin, confidence_z=Z, min_records=min_records)


class PairedSavings(unittest.TestCase):
    """What the shadow measures: one saving per paired task, the incumbent's cost minus the candidate's."""

    def test_incumbent_3_and_2_against_candidate_1_and_2_5_saves_2_and_minus_0_5(self):
        self.assertEqual(promotion.paired_savings([3.0, 2.0], [1.0, 2.5]), [2.0, -0.5])

    def test_records_of_unequal_length_are_refused(self):
        with self.assertRaises(ValueError) as raised:
            promotion.paired_savings([3.0, 2.0], [1.0, 2.5, 4.0])
        self.assertIn("pair", str(raised.exception))       # the refusal says why, never silent


class Promote(unittest.TestCase):
    """What the shadow must show: the record, the bound and the margin, each one able to refuse alone."""

    def test_four_pairs_are_fewer_than_the_minimum_even_at_a_saving_of_4(self):
        incumbent = [6.0, 6.0, 6.0, 6.0]
        candidate = [2.0, 2.0, 2.0, 2.0]             # every saving 4.0 and no spread at all, and still no record
        self.assertFalse(judge(incumbent, candidate, MARGIN, min_records=5))

    def test_no_pairs_do_not_promote_even_at_a_zero_margin(self):
        self.assertFalse(judge([], [], 0.0, min_records=1))

    def test_ten_pairs_of_saving_1_promote(self):
        self.assertTrue(judge([2.0] * 10, [1.0] * 10, MARGIN))

    def test_ten_pairs_of_saving_minus_1_do_not_promote(self):
        self.assertFalse(judge([1.0] * 10, [2.0] * 10, MARGIN))

    def test_the_spread_of_the_pairs_moves_the_bound_between_two_margins(self):
        incumbent = [1.0] * 10
        candidate = [1.0, -1.0] * 5    # savings alternate 0 and 2: mean 1.0, bound 1 - 1.645/3, about 0.452
        self.assertFalse(judge(incumbent, candidate, 0.6))
        self.assertTrue(judge(incumbent, candidate, 0.4))


class SwitchPays(unittest.TestCase):
    """The break-even before the build: strictly greater, or the better method waits for a larger plan."""

    def test_ten_tasks_left_at_0_5_saved_each_pay_for_a_build_of_4(self):
        self.assertTrue(promotion.switch_pays(10, 0.5, 4.0))          # 5.0 against 4.0

    def test_ten_tasks_left_at_0_4_saved_each_do_not_pay_for_a_build_of_4(self):
        self.assertFalse(promotion.switch_pays(10, 0.4, 4.0))         # 4.0 against 4.0: a tie, and a tie refuses

    def test_no_tasks_left_do_not_pay(self):
        self.assertFalse(promotion.switch_pays(0, 0.5, 4.0))


class Specification(unittest.TestCase):
    """The rule stays stated in the module that holds it."""

    def test_the_module_states_the_rule_and_its_fallback(self):
        doc = promotion.__doc__ or ""
        for needed in ("paired_savings", "promote", "switch_pays", "min_records", "lower confidence bound",
                       "incumbent keeps the method"):
            self.assertIn(needed, doc, needed)


if __name__ == "__main__":
    unittest.main()
