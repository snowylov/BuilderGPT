import unittest
from compact.efficiency import summarize

def sample():
    return [dict(task_id='pilot-seating',variant=v,input=i,output=o,correct=c)
            for v,i,o,c in [('baseline',75,30,False),('compact',39,3,True)]]

class EfficiencyTests(unittest.TestCase):
    def test_partial(self):
        r=summarize(sample())
        self.assertEqual(r['fixed'],['pilot-seating'])
        self.assertIsNone(r['baseline']['tokens_per_correct'])
        self.assertFalse(r['both_priorities_met_in_sample'])

    def test_errors_count(self):
        data=sample()+[dict(task_id='pilot-discount',variant=v,input=i,output=o,correct=c)
            for v,i,o,c in [('baseline',64,16,True),('compact',35,4,False)]]
        r=summarize(data)
        self.assertEqual(r['introduced'],['pilot-discount'])
        self.assertEqual(r['baseline']['tokens_per_correct'],185)
        self.assertEqual(r['compact']['tokens_per_correct'],81)

    def test_invalid(self):
        for rows in ([],sample()[:1],sample()*2,[dict(sample()[0],input=3),sample()[1]]):
            with self.assertRaises(ValueError):
                summarize(rows)

    def test_full_development_gate(self):
        import csv
        from pathlib import Path
        rows=[]
        with (Path(__file__).resolve().parents[1]/'compact/audit.csv').open() as f:
            for j,item in enumerate(csv.DictReader(f)):
                if item['task_id']=='TOTAL':
                    continue
                for arm,total,seconds in [('baseline',200,6),('compact',140,3)]:
                    n=int(item[arm+'_input'])
                    rows.append(dict(task_id=item['task_id'],variant=arm,input=n,output=total-n,
                                     seconds=seconds,correct=arm=='compact' or j>=6))
        result=summarize(rows)
        self.assertTrue(result['all_sample_goals_met'])
        self.assertFalse(result['reliability_verified'])
        for key,value in [('seconds',3.1),('correct',False),('output',rows[-1]['output']+1)]:
            changed=rows[:-1]+[{**rows[-1],key:value}]
            if key=='seconds':
                changed=[dict(r,seconds=value) if r['variant']=='compact' else r for r in rows]
            self.assertFalse(summarize(changed)['all_sample_goals_met'])
        self.assertIsNone(summarize([dict(r,correct=True) for r in rows])['sample_goals']['half_as_many_errors'])

    def test_mixed_versions_rejected(self):
        with self.assertRaises(ValueError):
            summarize([dict(sample()[0],version='old'),sample()[1]])

    def test_error_targets_and_history(self):
        data=sample()+[dict(task_id='pilot-discount',variant=v,input=i,output=10,correct=False)
                       for v,i in [('baseline',64),('compact',35)]]
        report=summarize(data)
        self.assertTrue(report['sample_goals']['half_as_many_errors'])
        self.assertFalse(report['historical_sample_checks']['third_as_many_errors'])
        self.assertFalse(report['all_sample_goals_met'])
        self.assertIsNone(report['sample_goals']['speed_target'])
