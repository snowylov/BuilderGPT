"""Check private files once, offline. The process status describes the check, never performance."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

if __package__:
    from .deck import ROOT, VERSION
    from .verify import digest, verify
    from .efficiency import IncompletePairs
else:
    from deck import ROOT, VERSION
    from verify import digest, verify
    from efficiency import IncompletePairs


FILES = {'development_data': ('compact-scores.json', 'first-attempts.jsonl'),
         'protocol': ('protocol.json',), 'holdout': ('holdout.jsonl',),
         'review': ('review.json',)}
CHECKS = ('audit.csv', 'accuracy.py', 'efficiency.py', 'evidence.py', 'verify.py', 'monitor.py', 'deck.py')


def snapshot(workspace):
    """Select a single complete source location. Never combine separate studies."""
    home = workspace / 'trial-checkpoints'
    sources = []
    for folder in (home / VERSION, home, workspace):
        batch = {}
        for field, names in FILES.items():
            for name in names:
                path = folder / name
                if path.is_file():
                    if field in batch:
                        raise ValueError('Two development exports in one location')
                    batch[field] = path.read_bytes()
        if (folder != workspace and batch) or 'development_data' in batch:
            if (folder / 'audit.csv').is_file() and (folder / 'audit.csv').read_bytes() != (ROOT / 'audit.csv').read_bytes():
                raise ValueError('Mismatched audit')
            sources.append(batch)
    if len(sources) > 1:
        raise ValueError('Multiple study locations')
    return sources[0] if sources else {}


def write_private(path, result):
    with NamedTemporaryFile(mode='w', dir=path.parent, delete=False, encoding='utf8') as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write('\n')
    Path(f.name).replace(path)


def check_once(workspace):
    home = workspace / 'trial-checkpoints' / VERSION
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = home / 'last-check.json'
    try:
        old = json.loads(path.read_bytes()) if path.is_file() else {}
        if not isinstance(old, dict):
            old = {}
    except ValueError:
        old = {}
    now = datetime.now(timezone.utc).isoformat()
    report = dict(checked_utc=now, version=VERSION, state='invalid',
                  stage1_pass=False, stage2_status='locked', joint_pass=False)
    try:
        batch = snapshot(workspace)
        hashes = {field: digest(blob) for field, blob in batch.items()}
        hashes.update({name: digest((ROOT / name).read_bytes()) for name in CHECKS})
        key = digest(json.dumps(hashes, sort_keys=True).encode())
        report['fingerprint'] = key
        # Never reuse an affirmative decision from disk. Only skip unchanged waiting states.
        if (old.get('fingerprint') == key and old.get('state') == 'waiting'
                and old.get('stage1_pass') is False and old.get('joint_pass') is False):
            report.update(state='waiting', changed=False,
                          development_pairs=old.get('development_pairs', 0),
                          heldout_pairs=old.get('heldout_pairs', 0))
        else:
            result = verify(**batch)
            report.update(state='review_pass' if result['joint_pass'] else 'waiting',
                          changed=key != old.get('fingerprint') or old.get('state') == 'invalid',
                          stage1_pass=result['stage1_pass'], stage2_status=result['stage2_status'],
                          joint_pass=result['joint_pass'],
                          development_pairs=result.get('development', {}).get('pairs', 0),
                          heldout_pairs=result.get('validation', {}).get('pairs', 0))
    except IncompletePairs as exc:
        # A recorder can pause between the two arms. Keep the unmatched attempt on disk.
        report.update(state='waiting', changed=key != old.get('fingerprint'),
                      development_pairs=exc.complete_pairs, heldout_pairs=0)
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError, OSError):
        report.update(changed=old.get('state') != 'invalid' or
                      old.get('fingerprint') != report.get('fingerprint'),
                      message='Check for incomplete, conflicting or invalid private files')
    write_private(path, report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', type=Path, default=ROOT.parents[1])
    args = parser.parse_args()
    result = check_once(args.workspace)
    print(json.dumps(result, indent=2))
    return 2 if result['state'] == 'invalid' else 0


if __name__ == '__main__':
    raise SystemExit(main())
