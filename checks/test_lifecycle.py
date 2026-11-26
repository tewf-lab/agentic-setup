"""The lifecycle of an exact method (issue 5), over one fixture method: the fixture method is born and pinned, a
failing bump is refused with the pin where it was, a passing bump moves the pin when it costs strictly less per
correct answer, and a replacement — a recorded version written over, even one that passes its own oracle — is
refused. Run: python3 -m unittest discover -s checks -p test_lifecycle.py"""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))                              # so lifecycle imports however the test is started

import lifecycle  # noqa: E402
from lifecycle import Refused, Lifecycle  # noqa: E402

# The fixture method, in the delegation sense of S2: it assigns each task to an agent. Version 1 assigns the
# cheapest, ties to the name that sorts first. Version 2 is the failing bump — a load balancer with the comparison
# backwards — whose own oracle holds its first case and fails its second, the case that refuses the bump. Version 4
# is the passing bump, the fix. The replacement body passes its own oracle and is refused all the same: the refusal
# is by identity, never by quality. Each case is (args, expected), the body called with the args unpacked. Every
# version carries its cost_per_correct, the figure of what one correct answer on its benchmark costs: version 1 at
# 0.5, version 2 at 0.4 and version 3 at 0.25, so the fix is also the cheapest per correct answer.

def cheapest(tasks, agents):
    """Version 1: each task to the cheapest agent, ties to the name that sorts first."""
    return {task: min((cost, name) for name, cost in agents.items())[1] for task in tasks}

def most_expensive(tasks, agents):
    """Version 2, the failing bump: each task to the dearest agent — the comparison backwards."""
    return {task: max((cost, name) for name, cost in agents.items())[1] for task in tasks}

def tie_last(tasks, agents):
    """Version 4, the passing bump: each task to the cheapest agent, ties to the name that sorts last."""
    low = min(agents.values())
    pick = sorted(name for name, cost in agents.items() if cost == low)[-1]
    return {task: pick for task in tasks}

def first_name(tasks, agents):
    """The replacement body: a different algorithm whose own oracle it passes — refused all the same."""
    return {task: sorted(agents)[0] for task in tasks}

V1 = ((((), {"x": 2, "y": 3}), {}),
      ((("a",), {"x": 3, "y": 2}), {"a": "y"}),
      ((("a", "b"), {"x": 2, "y": 2}), {"a": "x", "b": "x"}))
V2 = (((("a",), {"x": 2, "y": 3}), {"a": "y"}),    # the balancer holds here
      ((("a",), {"x": 3, "y": 2}), {"a": "y"}))    # and fails here: case 2, the one that refuses the bump
V3 = ((((), {"x": 2}), {}),
      ((("a",), {"x": 3, "y": 2}), {"a": "y"}),
      ((("a", "b"), {"x": 2, "y": 2}), {"a": "y", "b": "y"}))
REPLACEMENT = (((("a",), {"x": 1, "y": 2}), {"a": "x"}),)   # the forged oracle the swap passes

COST_1 = 0.5     # cost_per_correct of version 1 of the fixture method
COST_2 = 0.4     # cost_per_correct of version 2, which fails its own oracle anyway
COST_3 = 0.25    # cost_per_correct of version 3, strictly below version 1's


def born() -> Lifecycle:
    """The fixture method born: version 1 of assign recorded with its cost, nothing pinned."""
    methods = Lifecycle()
    methods.record("assign", 1, cheapest, V1, cost_per_correct=COST_1)
    return methods


class Rules(unittest.TestCase):
    def refused(self, part: str, call, *argv, **kwargs) -> str:
        """The step refused, and its reason carrying `part`, the rule the refusal names."""
        with self.assertRaises(Refused) as raised:
            call(*argv, **kwargs)
        reason = str(raised.exception)
        self.assertIn(part, reason)
        return reason


class Fixture(Rules):
    """The first two events: the fixture method is born, and the pin is set."""

    def setUp(self):
        self.methods = born()

    def test_the_fixture_method_is_born_at_1_with_its_oracle_and_its_cost(self):
        self.assertEqual([v.number for v in self.methods.versions("assign")], [1])
        self.assertEqual(self.methods.versions("assign")[0].fails(), [])
        self.assertEqual(self.methods.versions("assign")[0].cost_per_correct, COST_1)

    def test_the_pin_is_set_on_the_version_that_did_the_work(self):
        pinned = self.methods.pin("assign", 1)
        self.assertEqual(pinned.number, 1)
        self.assertIs(self.methods.pinned("assign"), pinned)


class Bump(Rules):
    """The third and fourth events: the failing bump refused, the passing bump taken."""

    def test_a_failing_bump_is_refused_and_the_pin_stays_where_it_was(self):
        methods = born()
        methods.pin("assign", 1)
        methods.record("assign", 2, most_expensive, V2, cost_per_correct=COST_2)   # the balancer, above the pin
        reason = self.refused("bump refused", methods.bump, "assign")
        self.assertIn("version 2", reason)    # the newest recorded version, the one the bump was refused for
        self.assertIn("case 2", reason)       # the case that failed, named, never silent
        self.assertEqual(methods.pinned("assign").number, 1)

    def test_a_passing_bump_moves_the_pin(self):
        methods = born()
        methods.pin("assign", 1)
        methods.record("assign", 2, most_expensive, V2, cost_per_correct=COST_2)
        self.refused("bump refused", methods.bump, "assign")          # the failing bump, refused with the pin at v1
        methods.record("assign", 3, tie_last, V3, cost_per_correct=COST_3)   # the fix, recorded as a new version
        moved = methods.bump("assign")
        self.assertEqual(moved.number, 3)     # version 2 fails its oracle, version 3 holds and costs less: the pin follows v3
        self.assertIs(methods.pinned("assign"), moved)


class Measure(Rules):
    """The cost rule: a candidate is adopted only when one correct answer on it costs strictly less than on the pin."""

    def setUp(self):
        self.methods = born()
        self.methods.pin("assign", 1)

    def test_a_candidate_with_an_equal_cost_is_refused_and_the_pin_stays(self):
        self.methods.record("assign", 2, tie_last, V3, cost_per_correct=COST_1)   # passes, costs the same
        reason = self.refused("bump refused", self.methods.bump, "assign")
        self.assertIn(str(COST_1), reason)        # the candidate's cost, named
        self.assertIn("pin stays", reason)        # and where the pin is left
        self.assertEqual(self.methods.pinned("assign").number, 1)

    def test_a_candidate_with_a_higher_cost_is_refused_and_the_pin_stays(self):
        self.methods.record("assign", 2, tie_last, V3, cost_per_correct=COST_3 * 3)   # passes, costs more
        reason = self.refused("bump refused", self.methods.bump, "assign")
        self.assertIn(str(COST_3 * 3), reason)    # the candidate's cost
        self.assertIn(str(COST_1), reason)        # the pinned version's cost, both named
        self.assertIn("pin stays", reason)
        self.assertEqual(self.methods.pinned("assign").number, 1)
        self.assertIs(self.methods.pinned("assign").body, cheapest)

    def test_a_candidate_with_a_strictly_lower_cost_moves_the_pin(self):
        self.methods.record("assign", 2, tie_last, V3, cost_per_correct=COST_3)   # passes and costs less
        moved = self.methods.bump("assign")
        self.assertEqual(moved.number, 2)
        self.assertEqual(moved.cost_per_correct, COST_3)
        self.assertIs(self.methods.pinned("assign"), moved)

    def test_a_candidate_no_cheaper_is_skipped_for_a_cheaper_one_above_it(self):
        self.methods.record("assign", 2, tie_last, V3, cost_per_correct=COST_3 * 3)   # passes, costs more
        reason = self.refused("bump refused", self.methods.bump, "assign")
        self.assertIn("version 1", reason)
        self.methods.record("assign", 3, tie_last, V3, cost_per_correct=COST_3)       # passes, costs less
        moved = self.methods.bump("assign")
        self.assertEqual(moved.number, 3)     # the newest passing version whose cost is strictly lower
        self.assertEqual(moved.cost_per_correct, COST_3)


class Cost(Rules):
    """The cost a version carries: a non-negative number, refused missing or as anything else."""

    def test_a_non_number_cost_is_refused(self):
        fresh = Lifecycle()
        self.refused("cost", fresh.record, "assign", 1, cheapest, V1, cost_per_correct="cheap")
        self.refused("cost", fresh.record, "assign", 1, cheapest, V1, cost_per_correct="0.5")
        self.refused("cost", fresh.record, "assign", 1, cheapest, V1, cost_per_correct=None)
        self.assertEqual(fresh.versions("assign"), ())    # nothing recorded by a refused cost

    def test_a_negative_cost_is_refused(self):
        fresh = Lifecycle()
        self.refused("non-negative", fresh.record, "assign", 1, cheapest, V1, cost_per_correct=-0.5)
        self.assertEqual(fresh.versions("assign"), ())

    def test_a_missing_cost_is_refused(self):
        fresh = Lifecycle()
        reason = self.refused("cost_per_correct", fresh.record, "assign", 1, cheapest, V1)
        self.assertIn("cost", reason)
        self.assertEqual(fresh.versions("assign"), ())


class Replacement(Rules):
    """The fifth event: a recorded version written over, refused even when it passes its own oracle."""

    def setUp(self):
        self.methods = born()
        self.methods.pin("assign", 1)
        self.methods.record("assign", 2, tie_last, V3, cost_per_correct=COST_3)
        self.methods.bump("assign")           # the pin at version 2

    def test_a_replacement_of_a_pinned_version_is_refused_even_when_it_passes_its_own_oracle(self):
        reason = self.refused("replacement refused", self.methods.record, "assign", 2, first_name, REPLACEMENT,
                              cost_per_correct=0.1)
        self.assertIn("immutable", reason)
        self.assertEqual(self.methods.pinned("assign").number, 2)
        self.assertIs(self.methods.pinned("assign").body, tie_last)

    def test_a_replacement_of_a_recorded_version_below_the_pin_is_refused(self):
        self.refused("replacement refused", self.methods.record, "assign", 1, first_name, REPLACEMENT,
                     cost_per_correct=0.1)
        self.assertIs(self.methods.versions("assign")[0].body, cheapest)

    def test_even_the_same_body_recorded_again_is_refused(self):
        self.refused("replacement refused", self.methods.record, "assign", 2, tie_last, V3,
                     cost_per_correct=COST_3)
        self.assertEqual(self.methods.pinned("assign").number, 2)


class Edges(Rules):
    """The rules the five events rest on, each refusal naming its rule."""

    def setUp(self):
        self.methods = born()
        self.methods.pin("assign", 1)

    def test_the_pin_is_set_once_and_moves_only_by_bump(self):
        self.refused("moves only by bump", self.methods.pin, "assign", 1)
        self.refused("moves only by bump", self.methods.pin, "assign", 2)

    def test_a_pin_names_a_recorded_version_of_a_recorded_method(self):
        fresh = Lifecycle()
        self.refused("nothing recorded", fresh.pin, "assign", 1)
        bare = Lifecycle()
        bare.record("assign", 1, cheapest, V1, cost_per_correct=COST_1)
        self.refused("not recorded", bare.pin, "assign", 2)

    def test_a_bump_moves_a_pin_and_needs_a_candidate_above_it(self):
        fresh = Lifecycle()
        self.refused("nothing recorded", fresh.bump, "assign")
        bare = Lifecycle()
        bare.record("assign", 1, cheapest, V1, cost_per_correct=COST_1)
        self.refused("has no pin", bare.bump, "assign")
        self.refused("nothing recorded above", self.methods.bump, "assign")

    def test_the_birth_is_version_1_and_the_record_carries_a_callable_and_its_oracle(self):
        fresh = Lifecycle()
        self.refused("born at version 1", fresh.record, "assign", 2, cheapest, V1, cost_per_correct=COST_1)
        self.refused("numbered 1, 2, 3", fresh.record, "assign", 0, cheapest, V1, cost_per_correct=COST_1)
        self.refused("is the algorithm", fresh.record, "assign", 1, "not a callable", V1, cost_per_correct=COST_1)
        self.refused("carries its oracle", fresh.record, "assign", 1, cheapest, (), cost_per_correct=COST_1)
        self.refused("carries its oracle", fresh.record, "assign", 1, cheapest, ((("a",),),),
                     cost_per_correct=COST_1)
        fresh.record("assign", 1, cheapest, V1, cost_per_correct=COST_1)
        self.assertEqual([v.number for v in fresh.versions("assign")], [1])

    def test_a_version_that_fails_its_own_oracle_is_recorded_but_never_pinned(self):
        bare = Lifecycle()
        bare.record("assign", 1, most_expensive, V2, cost_per_correct=COST_2)
        reason = self.refused("fails its oracle", bare.pin, "assign", 1)
        self.assertIn("case 2", reason)
        self.assertIsNone(bare.pinned("assign"))


class Specification(unittest.TestCase):
    """The specification stays stated in the module it specifies."""

    def test_the_module_states_the_lifecycle_and_grounds_it(self):
        doc = lifecycle.__doc__ or ""
        for needed in ("born", "pin", "bump", "refused replacement", "oracle", "proven algorithm", "workflow.md",
                       "cost_per_correct"):
            self.assertIn(needed, doc, needed)


if __name__ == "__main__":
    unittest.main()