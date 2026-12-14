"""Check a single candidate locally. Exit 0 only after both reviewed stages pass."""
import argparse
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import re

if __package__:
    from .deck import TASKS, VERSION
    from .efficiency import summarize
    from .evidence import evaluate
else:
    from deck import TASKS, VERSION
    from efficiency import summarize
    from evidence import evaluate


def digest(raw):
    return sha256(raw).hexdigest()


def scored(row):
    if type(row['correct']) is not bool or type(row['format_mismatch']) is not bool:
        raise ValueError('Expected boolean score and format flag')
    if row['status'] not in ('ok', 'timeout', 'error'):
        raise ValueError('Unknown request status')
    if row['correct'] and (row['format_mismatch'] or row['status'] != 'ok'):
        raise ValueError('Failed requests and format mismatches cannot count as correct')
    minimum = int(row['status'] == 'ok')
    if (type(row['input']) is not int or row['input'] < 1 or
            type(row['output']) is not int or row['output'] < minimum):
        raise ValueError('Expected visible input and output counts')
    t = row['seconds']
    if type(t) not in (float, int) or not isfinite(t) or t <= 0:
        raise ValueError('Expected positive, finite completion times')


def development(rows):
    for row in rows:
        if row['version'] != VERSION:
            raise ValueError('Development data belong to a different deck')
        scored({'status': 'ok', **row})  # Browser exports completed replies only.
    summary = summarize(rows)
    if len(TASKS) != 50 or summary['pairs'] != 50:
        summary['all_sample_goals_met'] = False
        summary['all_stage2_sample_goals_met'] = False
    return summary


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def validation(protocol, protocol_hash, records):
    k = protocol['candidate']
    if type(k) is not int or k < 1 or protocol['version'] != VERSION:
        raise ValueError('Invalid validation index or different prompt version')
    for field in ('population', 'sampling', 'procedure', 'conditions', 'scoring'):
        if not nonempty(protocol[field]):
            raise ValueError('Incomplete validation protocol')
    cap = protocol.get('token_upper_bound')
    if cap is not None and (type(cap) is not int or cap <= 0):
        raise ValueError('Invalid total-token bound')
    source = nonempty(protocol.get('total_token_source'))
    seen = {t['id'] for t in TASKS}
    fingerprints = {digest(t[key].strip().encode()) for t in TASKS for key in ('a','b')}
    pairs = []
    for i, record in enumerate(records, 1):
        if (record['protocol_sha256'] != protocol_hash or
                type(record['index']) is not int or record['index'] != i or
                record['order'] != ('AB' if i % 2 else 'BA')):
            raise ValueError('Changed protocol, skipped record or unexpected trial order')
        name, fingerprint = record['task_id'], record['prompt_sha256']
        if (not nonempty(name) or name.strip() != name or name in seen or
                not re.fullmatch('[a-f0-9]{64}', fingerprint) or fingerprint in fingerprints):
            raise ValueError('Invalid, repeated or development question')
        seen.add(name)
        fingerprints.add(fingerprint)
        pair = record['baseline'], record['compact']
        for row in pair:
            scored(row)
            tokens = row.get('total_tokens')
            if tokens is not None and (type(tokens) is not int or tokens <= 0
                                        or (cap is not None and tokens > cap)):
                raise ValueError('Invalid or out-of-bounds token measurement')
        pairs.append(pair)
    if not pairs:
        raise ValueError('No held-out pairs')
    return evaluate(pairs, k, cap if source else None)


def unique_fields(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError('Duplicate JSON field')
    return result


def parse(raw):
    return json.loads(raw, object_pairs_hook=unique_fields)


def lines(raw):
    return (parse(line) for line in raw.splitlines())


def insufficient(report, error_key):
    required = ('accuracy', error_key, 'speed', 'token_savings')
    return ['Insufficient evidence for ' + key for key in required
            if report['observed'].get(key) is not True or report['evidence_checks'].get(key) is not True]


def verify(development_data=None, protocol=None, holdout=None, review=None):
    """Read byte snapshots. A review applies only to these exact files."""
    blocked = []
    result = dict(version=VERSION, blockers=blocked, joint_pass=False)
    if not development_data:
        blocked.append('Missing 50 matched development pairs')
    else:
        rows = (parse(development_data) if development_data.lstrip().startswith(b'[')
                else list(lines(development_data)))
        dev = result['development'] = development(rows)
        if not dev['all_sample_goals_met']:
            blocked.append('Incomplete or unsuccessful development screen')
    if not (protocol and holdout):
        blocked.append('Missing frozen protocol or independent held-out pairs')
    else:
        held = result['validation'] = validation(parse(protocol), digest(protocol), lines(holdout))
        if held['request_failures']:
            blocked.append('Service failures prevent a complete timing comparison')
        blocked.extend(insufficient(held, 'half_errors'))
    if not review:
        blocked.append('Missing independent review of provenance and actual total usage')
    elif not (development_data and protocol and holdout):
        blocked.append('Incomplete files for review')
    else:
        checked = parse(review)
        snapshots = dict(development=development_data, protocol=protocol, holdout=holdout)
        if any(checked[name+'_sha256'] != digest(data) for name,data in snapshots.items()):
            raise ValueError('Review does not cover the supplied evidence')
        if not all(checked.get(key) is True for key in
                   ('frozen_before_sampling', 'independent_representative',
                    'complete_first_attempts', 'matched_conditions', 'actual_totals_verified')):
            blocked.append('Insufficient provenance or total-usage review')
    # Fixed order. Both decisions use this one immutable snapshot.
    result['stage1_pass'] = not blocked
    if blocked:
        result['stage2_status'] = 'locked'
    else:
        if not dev['all_stage2_sample_goals_met']:
            blocked.append('Stage 2 development screen missed the 4x targets')
        blocked.extend('Stage 2: ' + reason for reason in
                       insufficient(held['stage2'], 'quarter_errors'))
        result['stage2_status'] = 'pending' if blocked else 'passed'
    result['stage2_pass'] = result['stage2_status'] == 'passed'
    result['joint_pass'] = result['stage1_pass'] and result['stage2_pass']
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('development', 'protocol', 'holdout', 'review'):
        parser.add_argument('--' + name, type=Path)
    args = parser.parse_args()
    try:
        result = verify(**{key: path.read_bytes() for key,path in vars(args).items() if path})
        code = 0 if result['joint_pass'] else 1
    except (OSError, KeyError, ValueError, TypeError, OverflowError, AttributeError) as exc:
        result = dict(version=VERSION, joint_pass=False, invalid=str(exc))
        code = 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return code


if __name__ == '__main__':
    raise SystemExit(main())
