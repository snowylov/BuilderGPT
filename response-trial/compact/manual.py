"""Record manually submitted synthetic trials. Never connects to a chat service."""
from datetime import datetime, timezone
import json
from time import monotonic
from statistics import median
if __package__:
    from .deck import ROOT, TASKS, VERSION
    from .efficiency import summarize
    from .monitor import check_once
else:
    from deck import ROOT, TASKS, VERSION
    from efficiency import summarize
    from monitor import check_once

OUT = ROOT.parents[1]/'trial-checkpoints'/VERSION

def grade(text, key, arm):
    last = text.strip().splitlines()[-1].strip()
    value = last.removeprefix('FINAL:').strip()
    if arm == 'baseline':
        bad_format = not last.startswith('FINAL:')
    else:
        bad_format = last.startswith('FINAL:') or text.strip() != last
    return value == key and not bad_format, bad_format

def now():
    return datetime.now(timezone.utc).isoformat()

def main(enc=None):
    if enc is None:
        import tiktoken
        enc = tiktoken.get_encoding('o200k_base')
    OUT.mkdir(parents=True,exist_ok=True)
    audit = OUT/'audit.csv'
    if not audit.exists():
        audit.write_bytes((ROOT/'audit.csv').read_bytes())
    if audit.read_bytes() != (ROOT/'audit.csv').read_bytes():
        raise ValueError('Audit changed')
    path = OUT/'first-attempts.jsonl'
    rows = [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []
    sequence = [(t,k) for j,t in enumerate(TASKS) for k in ('ba' if j%2 else 'ab')]
    if len(rows) > len(sequence):
        raise ValueError('Extra observations in checkpoint')
    for row, (task, key) in zip(rows, sequence):
        expected = 'baseline' if key == 'a' else 'compact'
        if (row['version'],row['task_id'],row['variant']) != (VERSION,task['id'],expected):
            raise ValueError('Checkpoint version or order changed')
    print('Checkpoint:',path)
    if len(rows)%2==0 and rows:
        print(json.dumps(summarize(rows),indent=2))
    for t,k in sequence[len(rows):]:
        arm = 'baseline' if k=='a' else 'compact'
        n = enc.encode_ordinary(t[k])
        assert len(n)==t['counts'][int(k=='b')]
        print('\nFresh chat •',t['id'],arm,'\n\n'+t[k]+'\n')
        label=input('Displayed model (blank if unknown, q to pause): ').strip()
        if label=='q':
            return
        input('Press Enter at send time. ')
        stamp=now()
        start=monotonic()
        status=input('Enter at completion, or type limit / error / timeout: ').strip() or 'ok'
        seconds=round(monotonic()-start,3)
        if status=='limit':
            with (OUT/'limits.jsonl').open('a') as f:
                print(json.dumps(dict(at=stamp,reset=input('Displayed reset time: '))),file=f)
            return
        if status not in ('ok','error','timeout'):
            status='error'
        print('Paste the exact visible reply, ending with a separate line containing only ~END~. For no reply type ~END~.')
        lines=[]
        while (line:=input())!='~END~':
            lines.append(line)
        text='\n'.join(lines)
        if not text.strip() and status=='ok':
            status='error'
        ok,fmt=grade(text,t['key'],arm) if status=='ok' else (False,False)
        row=dict(task_id=t['id'],variant=arm,seconds=seconds,correct=ok,format_mismatch=fmt,
                 status=status,model=label or None,sent_utc=stamp,input=len(n),
                 output=len(enc.encode_ordinary(text)),version=VERSION)
        with path.open('a') as f:
            print(json.dumps(row),file=f)
        rows.append(row)
        if len(rows)%2==0:
            print('Complete pairs:',len(rows)//2)
            # The pair is already on disk. Checking never requires a scheduler or a remote request.
            result = check_once(OUT.parents[1])
            print('Local verification', result['state'], '· Stage 2', result['stage2_status'])
            if result['state'] == 'invalid':
                print(result['message'])
                return
    summary=summarize(rows)
    summary['speed_ratio']=median(r['seconds'] for r in rows if r['variant']=='baseline')/median(r['seconds'] for r in rows if r['variant']=='compact')
    summary['format_mismatches']=[[r['task_id'],r['variant']] for r in rows if r['format_mismatch']]
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2))
    print(summary)

if __name__=='__main__':
    main()
