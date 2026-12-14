"""Synthetic arithmetic checks for the two fixed targets on one matched sample."""
import math
import unittest

from compact.evidence import evaluate, log_mixture


def pair(seconds=5, a_wrong=True, b_wrong=False):
    common = dict(input=30, output=10, format_mismatch=False, status='ok')
    return (dict(common, seconds=seconds, correct=not a_wrong, total_tokens=100),
            dict(common, seconds=1, correct=not b_wrong, total_tokens=50))


class EvidenceStages(unittest.TestCase):
    def test_stronger_target_does_not_change_first_stage(self):
        # Three A errors for one B error. Paired losses include a shared mistake.
        pairs = [pair(3)] * 200 + [pair(3, b_wrong=True)] * 100
        result = evaluate(pairs, 1, 100)
        second = result['stage2']
        for key in ('observed', 'evidence_checks'):
            self.assertEqual(result[key], dict(accuracy=False, half_errors=True,
                                               speed=True, token_savings=True))
            self.assertEqual(second[key], dict(accuracy=False, quarter_errors=False,
                                               speed=False, token_savings=True))
        self.assertAlmostEqual(result['log_error_evidence'],
                               log_mixture([.5] * 200 + [-.5] * 100))
        self.assertAlmostEqual(second['log_error_evidence'],
                               log_mixture([.25] * 200 + [-.75] * 100))

    def test_equality_is_observed_but_insufficient_for_confirmation(self):
        pairs = [pair(4)] * 400 + [pair(4, a_wrong=False, b_wrong=True)] * 100
        second = evaluate(pairs, 1, 100)['stage2']
        for metric in ('speed', 'quarter_errors'):
            self.assertTrue(second['observed'][metric])
            self.assertFalse(second['evidence_checks'][metric])

    def test_same_candidate_spending_boundary(self):
        pairs = [pair()] * 30
        first = evaluate(pairs, 1, 100)['stage2']
        later = evaluate(pairs, 10, 100)['stage2']
        self.assertEqual(first['log_error_evidence'], later['log_error_evidence'])
        self.assertTrue(first['evidence_checks']['quarter_errors'])
        self.assertFalse(later['evidence_checks']['quarter_errors'])

    def test_missing_usage_no_baseline_errors_and_insufficient_pairs(self):
        a, b = pair(a_wrong=False)
        del b['total_tokens']
        second = evaluate([(a, b)], 1, 100)['stage2']
        for key in ('observed', 'evidence_checks'):
            self.assertIsNone(second[key]['quarter_errors'])
            self.assertIsNone(second[key]['token_savings'])
        self.assertIsNone(second['evidence_checks']['speed'])

    def test_all_checks_can_pass_together_with_sufficient_data(self):
        result = evaluate([pair()] * 49548, 1, 100)
        for stage in (result, result['stage2']):
            self.assertTrue(all(stage['observed'].values()))
            self.assertTrue(all(stage['evidence_checks'].values()))

    def test_fair_product_on_quarter_error_boundary(self):
        previous = [.25, -.75, .25, 0.]
        expected = (4*math.exp(log_mixture(previous + [.25])) +
                    math.exp(log_mixture(previous + [-1]))) / 5
        self.assertAlmostEqual(math.exp(log_mixture(previous)), expected)
