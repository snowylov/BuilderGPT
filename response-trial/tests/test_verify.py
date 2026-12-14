"""Synthetic checks of the verifier only. No calls, saved scores or model inferences."""
import json
import math
import unittest
from unittest.mock import patch

from compact import verify
from compact.deck import TASKS, VERSION
from compact.evidence import evaluate, log_mixture, median_bounds


def encode(obj):
    return json.dumps(obj).encode()


def arm(baseline):
    return dict(seconds=6 if baseline else 2, correct=not baseline, format_mismatch=False,
                status='ok', total_tokens=250 if baseline else 100,
                input=70 if baseline else 40, output=10)


def dev_rows():
    for task in TASKS:
        for i, name in enumerate(('baseline', 'compact')):
            yield {**arm(i == 0), 'input': task['counts'][i], 'variant': name,
                   'version': VERSION, 'task_id': task['id']}


def protocol():
    return dict(candidate=1, version=VERSION, population='test', sampling='test',
                procedure='test', conditions='test', scoring='test',
                total_token_source='fixture', token_upper_bound=300)


def pair(i, plan):
    return dict(index=i, order='AB' if i % 2 else 'BA', task_id=f'fixture-{i}',
                prompt_sha256=verify.digest(str(i).encode()),
                protocol_sha256=verify.digest(encode(plan)),
                baseline=arm(True), compact=arm(False))


def files(n=50):
    plan = protocol()
    data = dict(development_data=encode(list(dev_rows())), protocol=encode(plan),
                holdout=b'\n'.join(encode(pair(i+1, plan)) for i in range(n)))
    hashes = {k.removesuffix('_data')+'_sha256':verify.digest(v) for k,v in data.items()}
    data['review'] = encode(dict(**hashes, frozen_before_sampling=True,
                                 independent_representative=True, complete_first_attempts=True,
                                 matched_conditions=True, actual_totals_verified=True))
    return data


class VerificationTests(unittest.TestCase):
    def test_no_measurements(self):
        self.assertFalse(verify.verify()['joint_pass'])
        self.assertFalse(verify.verify(encode(list(dev_rows())))['joint_pass'])

    def test_perfect_fifty_cannot_pass(self):
        result = verify.verify(**files())
        self.assertTrue(result['development']['all_sample_goals_met'])
        self.assertTrue(all(result['validation']['observed'].values()))
        self.assertFalse(result['joint_pass'])
        self.assertFalse(result['validation']['evidence_checks']['accuracy'])

    def test_different_version_or_invalid_score(self):
        rows = list(dev_rows())
        for change in (dict(version='old'), dict(seconds=float('nan')), dict(seconds=True),
                       dict(format_mismatch=True), dict(status='timeout'), dict(output=0)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                verify.development(rows[:-1] + [{**rows[-1], **change}])
        self.assertFalse(verify.verify(b'\n'.join(map(encode, rows[:2])))['joint_pass'])

    def test_repeated_or_unmatched(self):
        plan = protocol()
        first, second = pair(1, plan), pair(2, plan)
        for change in (dict(task_id=first['task_id']), dict(task_id=TASKS[-1]['id']),
                       dict(prompt_sha256=first['prompt_sha256']),
                       dict(prompt_sha256=verify.digest(TASKS[0]['a'].encode())),
                       dict(protocol_sha256='wrong'), dict(index=3), dict(order='AB'),
                       dict(compact={**arm(False),'total_tokens':301})):
            with self.subTest(change=change), self.assertRaises(ValueError):
                verify.validation(plan, first['protocol_sha256'], [first,{**second, **change}])
        with self.assertRaises(ValueError):
            verify.parse(b'{"seconds":2,"seconds":1}')

    def test_total_usage_is_required(self):
        for missing in ('total_token_source', 'token_upper_bound', 'total_tokens'):
            plan = protocol()
            plan.pop(missing, None)
            row = pair(1, plan)
            row['compact'].pop(missing, None)
            report = verify.validation(plan, row['protocol_sha256'], [row])
            self.assertIsNone(report['evidence_checks']['token_savings'])
            self.assertGreater(report['visible_savings'], .3)

    def test_evidence_and_provenance_both_required(self):
        # Isolate decision logic from the large-sample arithmetic tested separately below.
        passed = dict(request_failures=0,
                      observed=dict.fromkeys(('speed','accuracy','half_errors','token_savings'),True))
        passed['evidence_checks'] = passed['observed'].copy()
        stage2 = dict.fromkeys(('speed','accuracy','quarter_errors','token_savings'),True)
        passed['stage2'] = dict(observed=stage2, evidence_checks=stage2.copy())
        data = files(1)
        with patch.object(verify, 'validation', return_value=passed):
            # The original fixture has 3x speed. It passes only the first development screen.
            result = verify.verify(**data)
            self.assertTrue(result['stage1_pass'])
            self.assertEqual(result['stage2_status'], 'pending')
            self.assertFalse(result['joint_pass'])
            rows = list(dev_rows())
            for row in rows:
                if row['variant'] == 'baseline':
                    row['seconds'] = 10
            data['development_data'] = encode(rows)
            review = json.loads(data['review'])
            review['development_sha256'] = verify.digest(data['development_data'])
            data['review'] = encode(review)
            self.assertTrue(verify.verify(**data)['joint_pass'])
            for field in ('observed', 'evidence_checks'):
                for metric in stage2:
                    passed['stage2'][field][metric] = False
                    result = verify.verify(**data)
                    self.assertTrue(result['stage1_pass'])
                    self.assertFalse(result['joint_pass'])
                    passed['stage2'][field][metric] = True
            self.assertFalse(verify.verify(**{**data,'review':None})['joint_pass'])
            with self.assertRaises(ValueError):
                verify.verify(**{**data,'holdout': data['holdout']+b'\n'})
            for metric in passed['observed']:
                passed['evidence_checks'][metric] = None
                result = verify.verify(**data)
                self.assertFalse(result['joint_pass'])
                self.assertEqual(result['stage2_status'], 'locked')
                passed['evidence_checks'][metric] = True
            passed['request_failures'] = 1
            self.assertFalse(verify.verify(**data)['joint_pass'])

    def test_sequential_check_with_constant_arithmetic_inputs(self):
        a,b = arm(True), arm(False)
        # Repeated numeric values are used solely to exercise the math layer.
        r = evaluate([(a,b)] * 49548, 1, 300)
        self.assertTrue(all(r['evidence_checks'].values()))
        self.assertIsNone(r['visible'][0]['tokens_per_correct'])
        self.assertEqual(r['total_tokens_per_correct'][1], 100)
        self.assertEqual(r['errors_fixed'], 49548)
        same = evaluate([(b,b)] * 1000, 1, 300)
        self.assertIsNone(same['observed']['half_errors'])
        self.assertFalse(same['evidence_checks']['speed'])
        self.assertFalse(same['evidence_checks']['token_savings'])

    def test_uncertain_even_when_point_estimates_pass(self):
        ok, bad = arm(False), arm(True)
        pairs = [(dict(bad,correct=True),ok)] * 999 + [(bad,ok)]
        r = evaluate(pairs, 1, 1000000)
        self.assertTrue(all(r['observed'].values()))
        self.assertFalse(r['evidence_checks']['half_errors'])
        self.assertFalse(r['evidence_checks']['token_savings'])
        self.assertEqual(median_bounds([3], [1], .025), (None,None))

    def test_betting_product_at_null(self):
        # +1/2 with probability 2/3 and -1 with probability 1/3 has mean zero.
        previous = [.5, .5, -1, .5]
        expected = (2*math.exp(log_mixture(previous+[.5])) + math.exp(log_mixture(previous+[-1])))/3
        self.assertAlmostEqual(math.exp(log_mixture(previous)), expected)
        with self.assertRaises(ValueError):
            log_mixture([-1.1])
