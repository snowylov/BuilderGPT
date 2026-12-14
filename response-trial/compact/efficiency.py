"""Compare complete baseline/compact pairs from compare.html, including failed attempts."""
import argparse
import csv
import math
from statistics import median
import json
from pathlib import Path

class IncompletePairs(ValueError):
    def __init__(self, count):
        super().__init__('Complete pairs required')
        self.complete_pairs = count


def summarize(rows):
    with Path(__file__).with_name('audit.csv').open(encoding='utf8') as f:
        audit = {r['task_id']: r for r in csv.DictReader(f) if r['task_id'] != 'TOTAL'}
    rows = list(rows)
    if len({r.get('version') for r in rows}) > 1:
        raise ValueError('Do not pool prompt versions')
    pairs = {}
    arms = ('baseline', 'compact')
    for row in rows:
        name, arm = row['task_id'], row['variant']
        if name not in audit or arm not in arms:
            raise ValueError('Unknown task or variant')
        if arm in pairs.setdefault(name, {}):
            raise ValueError('Duplicate observation')
        status = row.get('status','ok')
        if status not in ('ok','timeout','error') or (status != 'ok' and row['correct']):
            raise ValueError('Invalid status or failed attempt marked correct')
        if type(row['correct']) is not bool or any(type(row[x]) is not int or row[x] < (0 if x=='output' and status!='ok' else 1) for x in ('input','output')):
            raise ValueError('Invalid score or token counts')
        if row['input'] != int(audit[name][arm+'_input']):
            raise ValueError('Input count does not match the audited prompt version')
        pairs[name][arm] = row
    if not pairs or any(len(pair) != 2 for pair in pairs.values()):
        raise IncompletePairs(sum(len(pair) == 2 for pair in pairs.values()))
    report = dict(pairs=len(pairs), complete=len(pairs)==len(audit), fixed=[], introduced=[], both_wrong=[])
    for name, pair in pairs.items():
        a,b = (pair[arm]['correct'] for arm in arms)
        if not (a and b):
            report['introduced' if a else 'fixed' if b else 'both_wrong'].append(name)
    for arm in arms:
        values = [pair[arm] for pair in pairs.values()]
        n = sum(r['correct'] for r in values)
        i,o = (sum(r[field] for r in values) for field in ('input','output'))
        report[arm] = dict(correct=n, errors=len(values)-n, input=i, output=o, visible=i+o,
                           tokens_per_correct=(i+o)/n if n else None)
        times = [r.get('seconds') for r in values]
        valid = all(type(s) in (int,float) and math.isfinite(s) and s>0 for s in times)
        report[arm].update(accuracy=n/len(values), median_seconds=median(times) if valid else None)
    a,b = (report[k] for k in arms)
    report['visible_savings'] = 1-b['visible']/a['visible']
    report['request_failures'] = sum(r.get('status','ok')!='ok' for r in rows)
    report['speed_ratio'] = (a['median_seconds']/b['median_seconds']
                             if a['median_seconds'] and b['median_seconds'] else None)
    report['format_flags'] = [[r['task_id'], r['variant']] for r in rows if r.get('format_mismatch')]
    valid = report['complete'] and not report['request_failures']
    goals = {
        'accuracy_sample_only': b['accuracy'] >= .9999,
        'half_as_many_errors': 2*b['errors'] <= a['errors'] if a['errors'] else None,
        'visible_token_target': 10*b['visible'] <= 7*a['visible'],
        'speed_target': report['speed_ratio'] >= 2 if report['speed_ratio'] else None,
    }
    report['historical_sample_checks'] = {
        'time_reduction_30pct': (10*b['median_seconds'] <= 7*a['median_seconds']
                                 if report['speed_ratio'] else None),
        'errors_reduction_30pct': 10*b['errors'] <= 7*a['errors'] if a['errors'] else None,
        'speed_3x': report['speed_ratio'] >= 3 if report['speed_ratio'] else None,
        'third_as_many_errors': 3*b['errors'] <= a['errors'] if a['errors'] else None,
        'visible_tokens_20pct': 5*b['visible'] <= 4*a['visible'],
        'visible_tokens_50pct': 2*b['visible'] <= a['visible'],
    }
    report['sample_goals'] = goals
    report['both_priorities_met_in_sample'] = bool(valid and goals['accuracy_sample_only']
        and goals['half_as_many_errors'] and goals['visible_token_target'])
    report['all_sample_goals_met'] = valid and all(goals.values())
    stage2 = {
        'accuracy_sample_only': goals['accuracy_sample_only'],
        'quarter_errors': 4*b['errors'] <= a['errors'] if a['errors'] else None,
        'visible_token_target': goals['visible_token_target'],
        'speed_target': report['speed_ratio'] >= 4 if report['speed_ratio'] else None,
    }
    report['stage2_sample_goals'] = stage2
    report['all_stage2_sample_goals_met'] = report['all_sample_goals_met'] and all(stage2.values())
    report['reliability_verified'] = False  # Development examples cannot verify general accuracy.
    return report

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scores', type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(json.loads(args.scores.read_text(encoding='utf8'))), indent=2))
