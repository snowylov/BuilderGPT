import math
import unittest
from compact.accuracy import check, evidence


class AccuracyTests(unittest.TestCase):
    def test_boundaries(self):
        for k, errors, n in [(1, 0, 49548), (1, 1, 85735), (1, 2, 103430), (2, 0, 61540)]:
            self.assertFalse(check(k, n-1, errors)["accuracy_boundary_met"])
            self.assertTrue(check(k, n, errors)["accuracy_boundary_met"])
            self.assertEqual(check(k, errors, errors)["additional_perfect_trials_needed"], n-errors)

    def test_likelihood_at_boundary(self):
        for n, e in [(0, 0), (1000, 0), (1000, 2), (40000, 7)]:
            # Expected ratio after one more observation equals current ratio at the null boundary.
            a = math.exp(evidence(1, n+1, e)[0])
            b = math.exp(evidence(1, n+1, e+1)[0])
            self.assertAlmostEqual(0.9999*a + 0.0001*b, math.exp(evidence(1, n, e)[0]))

    def test_no_premature_success(self):
        self.assertIsNone(check(1, 0, 0)["observed_accuracy"])
        self.assertFalse(check(1, 50, 0)["accuracy_boundary_met"])
        self.assertFalse(check(1, 100000, 10)["accuracy_boundary_met"])

    def test_reject_bad_counts(self):
        for args in [(0, 50, 0), (1, 10, 11), (1, 50, -1), (1, 50.0, 1)]:
            with self.assertRaises(ValueError):
                check(*args)
