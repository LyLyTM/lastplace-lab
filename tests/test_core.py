import unittest
from fractions import Fraction as F

from lastplace.core import (
    COST, WORST, allocation_dp, conditional_pi, expected, memory_first,
    memory_outcomes, oracle_vs_both, retry_outcomes, stream_dp,
    threshold_pi, worst_case_loss,
)


class TestOutcomes(unittest.TestCase):
    def test_probabilities_sum_to_one(self):
        for pi in (F(0), F(1, 4), F(1, 2), F(1)):
            self.assertEqual(sum(memory_outcomes(pi).values()), 1)
        self.assertEqual(sum(retry_outcomes().values()), 1)

    def test_expected_linear_in_pi(self):
        self.assertEqual(expected(memory_outcomes(F(0))), F(-3, 10))
        self.assertEqual(expected(memory_outcomes(F(1))), F(7, 10))
        self.assertEqual(expected(memory_outcomes(F(1, 2))), F(1, 5))

    def test_thresholds(self):
        self.assertEqual(threshold_pi(F(0)), F(3, 10))
        self.assertEqual(threshold_pi(expected(retry_outcomes())), F(1, 2))

    def test_false_pass_raises_threshold(self):
        self.assertEqual(threshold_pi(F(0), f_bad=F(0)), F(1, 8))
        self.assertGreater(threshold_pi(F(0), f_bad=F(1, 2)),
                           threshold_pi(F(0), f_bad=F(1, 5)))


class TestStream(unittest.TestCase):
    def test_budget_below_worst_never_attempts(self):
        d = stream_dp(20, F(1, 2), F(1))
        self.assertEqual(d["attempts"], 0)
        self.assertEqual(d["expected"], 0)

    def test_worst_loss_within_budget(self):
        for budget in (F(11, 10), F(2), F(5)):
            for delay in (0, 3, 20):
                d = stream_dp(12, F(1, 4), budget, delay=delay)
                self.assertLessEqual(d["worst_loss"], budget)
                self.assertEqual(d["p_exceed"], 0)

    def test_unbounded_worst_loss(self):
        d = stream_dp(10, F(1, 4), F(5), policy="unbounded")
        self.assertEqual(d["worst_loss"], 10 * WORST)
        self.assertGreater(d["p_exceed"], 0)

    def test_adversarial_census(self):
        attempts, loss = worst_case_loss(20, F(5), delay=3)
        self.assertEqual((attempts, loss), (4, F(22, 5)))
        self.assertEqual(worst_case_loss(20, F(1)), (0, F(0)))

    def test_delay_throttles(self):
        fast = stream_dp(20, F(1, 2), F(5), delay=0)
        slow = stream_dp(20, F(1, 2), F(5), delay=20)
        self.assertGreater(fast["attempts"], slow["attempts"])
        self.assertEqual(slow["attempts"], 4)

    def test_assessment_error_breaks_guarantee(self):
        d = stream_dp(12, F(1, 4), F(5), delay=0, assess_error=F(1, 2))
        self.assertGreater(d["worst_loss"], 5)
        self.assertGreater(d["p_exceed"], 0)

    def test_good_records_gain_replenishes(self):
        d = stream_dp(20, F(3, 4), F(11, 10), delay=0)
        self.assertGreater(d["attempts"], 1)  # gains refill the account


class TestPlacement(unittest.TestCase):
    def test_last_never_replaces_solved(self):
        # pi=1/2: last beats never, first loses to never
        d = memory_first(F(1, 2))
        self.assertGreater(d["last"], d["never"])
        self.assertLess(d["first"], d["never"])

    def test_first_needs_high_pi(self):
        self.assertLess(memory_first(F(3, 5))["first"],
                        memory_first(F(3, 5))["never"])
        self.assertGreater(memory_first(F(3, 4))["first"],
                           memory_first(F(3, 4))["never"])

    def test_bad_record_last_place_bounded_harm(self):
        d = memory_first(F(1, 4))
        self.assertLess(d["last"], d["never"])       # still negative EV
        self.assertGreater(d["last"], d["first"])    # but far safer


class TestOracle(unittest.TestCase):
    def test_gap_within_cost_without_test_errors(self):
        for pi in (F(1, 4), F(1, 2), F(3, 4)):
            self.assertLessEqual(oracle_vs_both(pi, f_bad=F(0))["gap"], COST)

    def test_gap_exceeds_cost_with_test_errors(self):
        self.assertGreater(oracle_vs_both(F(1, 4), f_bad=F(1, 5))["gap"],
                           COST)


class TestBiasAndAllocation(unittest.TestCase):
    def test_selection_bias(self):
        types = [(F(1, 2), F(1, 5), F(4, 5)), (F(1, 2), F(4, 5), F(1, 5))]
        pi0, _ = conditional_pi(types, 0)
        pi2, reach = conditional_pi(types, 2)
        self.assertEqual(pi0, F(1, 2))
        self.assertLess(pi2, F(3, 10))               # below break-even
        self.assertEqual(reach, F(17, 50))

    def test_allocation_beats_first_come(self):
        items = ([(expected(memory_outcomes(F(1, 4))), 11)] * 10
                 + [(expected(memory_outcomes(F(3, 4))), 11)] * 10)
        opt, fc, chosen = allocation_dp(items, 55)
        self.assertEqual(opt, F(9, 4))
        self.assertEqual(fc, F(-1, 4))
        self.assertTrue(all(i >= 10 for i in chosen))


if __name__ == "__main__":
    unittest.main()
