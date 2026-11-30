"""Persistent reservation of GTA6 generation windows; standard library only.

Windows start at 00:00 UTC on Monday and Thursday. The workflow schedule is
07:17 UTC; an earlier manual run on the same UTC day reserves that window too.
A reservation is an attempt, not a guarantee of successful publication.
"""
import argparse
import json
import os
import re
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path


def utc_timestamp(value):
    dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if dt.tzinfo is None:
        raise ValueError('timestamp must include timezone')
    return dt.astimezone(timezone.utc)


def slot(dt):
    day = dt.astimezone(timezone.utc).date()
    while day.weekday() not in (0, 3):
        day -= timedelta(days=1)
    return day.isoformat()


def load_state(path):
    state = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(state, dict) or type(state.get('schema')) is not int or state['schema'] != 1 or not isinstance(state.get('reservations'), list):
        raise ValueError('invalid reservation ledger')
    seen = set()
    for r in state['reservations']:
        if (not isinstance(r, dict) or not isinstance(r.get('run_id'), str)
            or not re.fullmatch(r'[0-9]+', r['run_id']) or r['run_id'] in seen
            or r.get('event') not in ('schedule', 'workflow_dispatch')
            or type(r.get('forced')) is not bool
            or (r['forced'] and r['event'] != 'workflow_dispatch')
            or r.get('slot') != slot(utc_timestamp(r['created_at']))):
            raise ValueError('invalid or duplicate reservation')
        seen.add(r['run_id'])
    return state


def reserve(state, event, run_id, created, now, force=False):
    if event not in ('schedule', 'workflow_dispatch') or not re.fullmatch(r'[0-9]+', run_id):
        raise ValueError('invalid generation event or run ID')
    if force and event != 'workflow_dispatch':
        raise ValueError('only a manual generation may override a reserved window')
    if created > now + timedelta(minutes=5):
        raise ValueError('run timestamp is in the future')
    window = slot(created)
    if any(r['run_id'] == run_id for r in state['reservations']):
        return False, 'run ID already reserved (rerun blocked)', window
    if window != slot(now):
        return False, 'run belongs to a previous generation window; start a fresh manual run if needed', window
    if not force and any(r['slot'] == window for r in state['reservations']):
        return False, 'generation already reserved for this window', window
    state['reservations'].append({'slot': window, 'run_id': run_id, 'event': event,
                                  'created_at': created.isoformat(), 'forced': force})
    return True, 'manual override' if force else 'first reservation for this window', window


def write_state(path, state):
    fd, name = tempfile.mkstemp(prefix=path.name + '.', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(state, f, indent=2)
            f.write('\n')
        load_state(Path(name))
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def self_test():
    t = utc_timestamp
    mon = t('2026-11-30T06:00:00Z')
    late = t('2026-11-30T09:00:00Z')
    thu = t('2026-12-03T07:17:00Z')
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'generation_state.json'
        p.write_text('{"schema":1,"reservations":[]}', encoding='utf-8')
        state = load_state(p)
        assert reserve(state,'workflow_dispatch','100',mon,mon)[0]
        write_state(p,state)
        state = load_state(p)
        assert not reserve(state,'schedule','101',late,late)[0]
        assert not reserve(state,'workflow_dispatch','102',late,late)[0]
        assert reserve(state,'workflow_dispatch','102',late,late,True)[0]
        assert not reserve(state,'workflow_dispatch','102',late,late,True)[0]
        write_state(p,state)
        assert len(load_state(p)['reservations']) == 2
        assert not reserve(state,'schedule','103',late,thu)[0]
        assert reserve(state,'schedule','104',thu,thu)[0]
        assert not reserve(state,'workflow_dispatch','105',thu,thu)[0]
        assert slot(t('2026-12-06T23:59:00Z')) == '2026-12-03'
        assert slot(t('2026-12-07T00:00:00Z')) == '2026-12-07'
        try:
            reserve(state,'schedule','106',thu,thu,True)
        except ValueError:
            pass
        else:
            raise AssertionError('scheduled force must fail')
        p.write_text('{"schema":1,"reservations":[{}]}', encoding='utf-8')
        try:
            load_state(p)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid ledger must fail')
        p.unlink()
        try:
            load_state(p)
        except FileNotFoundError:
            pass
        else:
            raise AssertionError('missing ledger must fail')
    print('Generation guard tests OK; no OpenAI API calls or project file changes.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    parser.add_argument('--check-state', action='store_true')
    parser.add_argument('--state', type=Path, default=Path(__file__).resolve().with_name('generation_state.json'))
    parser.add_argument('--event')
    parser.add_argument('--run-id')
    parser.add_argument('--created-at')
    parser.add_argument('--force', choices=('true','false'), default='false')
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return
    state = load_state(args.state)
    if args.check_state:
        print(f'Generation state OK: {len(state["reservations"])} reservation(s).')
        return
    if not all((args.event,args.run_id,args.created_at)):
        parser.error('event, run ID and created-at are required')
    output = Path(os.environ['GITHUB_OUTPUT'])
    ok, reason, window = reserve(state,args.event,args.run_id,utc_timestamp(args.created_at),datetime.now(timezone.utc),args.force=='true')
    if ok:
        write_state(args.state,state)
    print(f'GENERATION {"RESERVED" if ok else "SKIP"}: {window} | {reason}', flush=True)
    with output.open('a', encoding='utf-8') as f:
        f.write(f'generate={str(ok).lower()}\n')


if __name__ == '__main__':
    main()
