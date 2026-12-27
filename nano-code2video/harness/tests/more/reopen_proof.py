# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A finding that an early phase of the proof raised with its reach (drivers/proofrun.py with config `proof_at` and
`intake`: left, reach data, reach_by proof, verify_by the test that failed) is ordered by a reopen round, and its
cure is shown by the proof's own program on the trial version, before anything is kept (lanework/reopen.py recheck
-> proofrun.again): the same list as the phase that raised it, on the trial data and the new locks, one CPU task.
Runs only in a tree that has that program and its stand-ins (tests/more/_intake_plug.py); the same rule on a
stand-in of the program is in reopen_label.py (raised, raisedstill, raisednew, raisedno, raisedblind).
Whole scenes with stand-in sessions, side by side: the data phase reports that the program run twice wrote
different bytes; the round changes the data; then the program's test is made again on the trial version:
  cured   as expected there, and the program says what it made again (the rule, its limits and the limits the
          finding was raised with, what it read): the round is kept, the item is closed on the rule made again
          (`reopen.credit: rule`; the task, its record under RUN/proof_at/again/), the new locks go to the farm.
          A program that does not say these (drivers/proofrun.py `again` before it knew the contract of
          Reopen.recheck) closes nothing: its `cured` counts as unverified, the round is not kept, the item is
          left with the words; the test says which of the two this tree is
  still   not as expected there: the round is not kept, the earlier version stays, the item is left: still
  other   as expected there, and another test of the same list, which held on the version in use, is not: worse
          than the lock before: not kept, the round's record names the test
  resumed as `cured`, in a run that is STOPPED after the phase raised the finding (killed before the record of the
          fix stage) and started again: the task that raised it is not handed out again (the same record in the
          journal, `born` as it was, before the finding's own time), so the report that stands under its name is
          the making that raised the finding, and the round closes it as in `cured`. (A finding whose raising task
          WAS handed out again after it was raised is not credited: Reopen.ruled, the rows of reopen_credit.py)
And the join of the two keys after the stage (docs/INTAKE.md, "A phase is made again when the data it read was
replaced" and "When the lane keeps the version, the phase is made again"): a KEPT round replaced the chosen data
the `data` phase had read, so between the stage and the farm that phase is set aside with its record
(RUN/proof_at/data-replaced-1/REPLACED.json: the task before and the new one, the pins before and now) and has a
CPU task of a new name (`proof_data_r2`) of the data chosen now; the item the round closed is the round's and is
not marked. A round that was NOT kept replaced nothing: the phase stands as it was made, under its first task.
What the phase made again reports, and when that is read, is not held here (the stand-ins of this test write no
report for a task of that name)."""
import json
import sys

from _revise import tree, here, root, rj
from _reopen import scene, scenes, ended, journal, st, ledger, going, farm, round_tasks, untouched, standard

if 'def again(' not in (tree / 'drivers' / 'proofrun.py').read_text() or not (here / '_intake_plug.py').is_file():
    print('this tree has no drivers/proofrun.py `again` (or not its stand-ins): the scenes were not run')
    print('reopen_proof ok')
    sys.exit(0)

base = root('reopen_proof')
CONFIG = dict(reopen_rounds=1, proof=True, proof_min=4, proof_at=['data'], intake=True)
PLUG = str(here / '_reopen_proof_plug.py')


def job(n, play, **env):
    again = dict(at='(no task has this name)', versions=dict(r1=play))
    return base / n, dict(config=CONFIG, case='nolabel', more=dict(PLUG=PLUG, INTAKE_PLAY=json.dumps(dict(proof=dict(data=dict(program='failed')), again=again)), **env))


JOBS = dict(cured=job('cured', dict(program='ok')), still=job('still', dict(program='failed')), other=job('other', dict(program='ok'), REOPEN_PROOF='other'))
AGAIN = job('resumed', dict(program='ok'))           # ... the same scene as `cured`, stopped once after the finding was raised
got = scenes(dict(JOBS, resumed=(AGAIN[0], dict(AGAIN[1], kill='before_5-fix'))), width=4)
for n in JOBS:
    ended(base / n, *got[n])
# the stopped run: the finding is in the ledger, raised by a task of the journal that was handed out before it
assert got['resumed'][0] != 0 and 'KILL before 5-fix.json' in got['resumed'][1] and not (AGAIN[0] / 'stage/5-fix.json').exists(), got['resumed'][1][-3000:]
STOPPED = {x['id']: x for x in ledger(AGAIN[0]).values() if x.get('source') == 'proof' and (x.get('verify_by') or {}).get('rule') == 'proof' and x.get('raised_by')}
assert STOPPED and all(isinstance(x.get('at'), float) for x in STOPPED.values()), ('the phase had not raised its finding when the run was stopped', sorted(ledger(AGAIN[0])))
BORN = {n: journal(AGAIN[0])[n]['born'] for x in STOPPED.values() for n in x['raised_by']}
assert all(BORN[n] < x['at'] for x in STOPPED.values() for n in x['raised_by']), ('the task that raised a finding was handed out after the finding was raised', BORN, {k: x['at'] for k, x in STOPPED.items()})
ended(AGAIN[0], *scene(AGAIN[0], **AGAIN[1]))        # started again, to its end
print('%d scenes ended, one of them stopped and started again' % (len(JOBS) + 1), flush=True)


def read(n):
    run = base / n
    re_ = st(run, '5-reopen')
    assert len(re_['ordered']) == 1 and re_['items'] == re_['ordered'] and re_['standin_labels'] == [], (n, re_['items'], re_['ordered'])
    fid = re_['ordered'][0]
    tr, = re_['trials']
    led = ledger(run)
    it = led[fid]
    lab = it['reopen_label']
    assert fid.startswith('proof:') and fid.endswith('@data') and lab['verdict'] == 'unlabelled' and lab['verify'] == 'check' and lab['order'] is True and lab['raised_by'] == 'proof', (n, fid, lab)
    c = tr['checks'][fid]
    task, = c['by']
    t = journal(run)
    assert task.startswith('proof_again_data_') and t[task]['kind'] == 'cmd' and t[task]['ngpu'] == 0 and c['record'] == 'proof_at/again/' + task, (n, c)
    assert (run / c['record'] / 'answers.json').is_file() and not [x for x in round_tasks(t) if x.startswith('reopencheck')], (n, 'no record of the answer, or a picture seat was asked')
    assert max(t['lock_%sre1' % v]['born'] for v in going(run).values()) <= t[task]['born'], (n, 'the test was made again before the new locks were there')
    return run, re_, tr, c, fid, it, led, t


def again(n, kept):
    """After the stage: the `data` phase of the proof where the round replaced the data it had read (kept), and where
    it did not. The expectation is the document's (docs/INTAKE.md), not a record of what this tree does."""
    run, re_, tr, c, fid, it, led, t = read(n)
    aside = sorted(p.name for p in (run / 'proof_at').iterdir() if p.name.startswith('data-replaced'))
    r2 = sorted(x for x in t if x.startswith('proof_data_r'))
    marked = sorted(x['id'] for x in led.values() if x['source'] == 'proof' and x.get('replaced'))
    if not kept:
        assert not aside and not r2 and not marked and 'proof_data' in t, (n, 'no round was kept and the phase was made again, or its items were marked', aside, r2, marked)
        return 'the phase stands as it was made (task proof_data; nothing set aside, no item marked)'
    assert aside == ['data-replaced-1'] and (run / 'proof_at' / aside[0] / 'REPLACED.json').is_file(), \
        (n, 'the round was kept (the chosen data was replaced) and the `data` phase of the proof was not set aside to be made again', aside, sorted(p.name for p in (run / 'proof_at').iterdir()))
    rep = rj(run / 'proof_at' / aside[0] / 'REPLACED.json')
    assert rep['task'] == 'proof_data' and rep['again'] == 'proof_data_r2' and rep['what'] and rep['before'] and rep['now'] and rep['before'] != rep['now'], (n, rep)
    assert r2 == ['proof_data_r2'] and t['proof_data_r2']['kind'] == 'cmd' and t['proof_data_r2']['ngpu'] == 0, (n, 'the phase has no CPU task of the new name, or more than one', r2)
    born = t['proof_data_r2']['born']
    assert t['proof_data']['born'] < t[c['by'][0]]['born'] <= born and re_['_end'] <= born <= st(run, '6-farm')['_start'], \
        (n, 'the phase was not made again between the stage and the farm', t['proof_data']['born'], t[c['by'][0]]['born'], re_['_end'], born, st(run, '6-farm')['_start'])
    assert it['state'] == 'repair' and 'replaced' not in it and fid not in marked, (n, 'the item the round closed was marked as about the bytes before', it.get('replaced'))
    new = [x for x in led.values() if x['source'] == 'proof' and x['id'].endswith('@data.r2')]
    assert all(x.get('phase') == 'data' and x.get('generation') == 2 and x.get('raised_by') == ['proof_data_r2'] for x in new), (n, new)
    return 'the phase was set aside (%s: %s replaced, task %s -> %s) and made again %.0f s after the stage\'s end, before the farm; the closed item is not marked; items of the new making: %d' % (
        aside[0], rep['what'], rep['task'], rep['again'], born - re_['_end'], len(new))


run, re_, tr, c, fid, it, led, t = read('cured')
went = going(run)
later = []
if c.get('own') == 'cured' and 'its answer does not name' in str(c.get('refused')):
    # this tree's program does not say what a closing needs: its `cured` keeps no round and closes nothing
    untouched(run)
    assert tr['kept'] is False and c['outcome'] == 'unverified' and 'shown cured by the program of the round only' in c['reason'] and c['reason'][:200] in tr['why'], (tr['why'], c)
    assert re_['shots'] == {} and re_['cured'] == [] and farm(run) == went and it['state'] == 'left' and it['by'] == 'reopen' and it['open_reason']['class'] == 'unverified', (re_['shots'], it)
    assert 'shown cured by the program of the round only' in it['why'] and it['reopen']['decision'] == 'reverted' and 'closing' not in it, it
    print('cured      NOT CREDITED IN THIS TREE: %s: the program\'s test is as expected on the trial version, and its answer does not say what a closing needs (%s): '
          'unverified, the round is not kept, the item is left with the words' % (fid, c['refused'][:200]), flush=True)
else:
    new = {v + 're1': rj(run / 's' / ('lock_%sre1' % v) / 'work/out/check/check.json')['blend_sha256'] for v in went.values()}
    cl = it.get('closing') or {}
    assert tr['kept'] is True and c['outcome'] == 'cured' and 'newly_failed' not in c and re_['cured'] == [fid] and re_['pending'] == [] and farm(run) == {sid: v + 're1' for sid, v in went.items()}, (tr['why'], c)
    assert it['state'] == 'repair' and it['by'] == 'reopen' and cl['by'] == c['by'] and cl['answer'] == 'cured' and it['evidence']['data_version'] == 2, it
    assert it['reopen']['credit'] == 'rule' and cl['rule'] == c['rule'] == 'proof' and cl['limits'] == cl['raised']['limits'] == c['limits'] and cl['limits'], (it['reopen'], cl)
    # the round's own answer is beside it, as on every item of a kept round: here the program's report, by its task
    cure = it['round_cure']
    assert cure['by'] == c['by'] and cure['answer'] == 'cured' and cure['asked_of']['version'] == cl['asked_of']['version'] and cure['evidence']['record'] == 'reopen/r1/round.json' \
        and 'rule' not in cure and 'limits' not in cure, cure
    assert all(v is not None and v != {} for k, v in list(cl.items()) + list(cl['raised'].items()) + list(cl['asked_of'].items()) if k in ('limits', 'pin', 'record', 'version', 'generation')), cl
    kind = standard(run, fid, want=('closed_rule',))      # the ledger's standard, on the record the real program and this stage wrote
    assert cl['raised']['record'] and (run / cl['raised']['record']).exists() and c['about']['pins'] == new and cl['asked_of']['pin'] == c['about']['pin'], (cl, c['about'])
    assert it['evidence']['record'] == 'reopen/r1/round.json' and it['evidence']['report'] == c['record'], it['evidence']
    assert [x['id'] for x in rj(run / 'film/delivery.json')['reopen_rule']['items']] == [fid], 'the delivery record does not say that it was closed on the rule made again'
    later = sorted('%s (%s by %s%s: %s)' % (x['id'], x['state'], x.get('by'), ', class %s' % x['open_reason'].get('class') if x.get('open_reason') else '',
                                           ' '.join(str(x.get('why') or x.get('text') or '').split())[:140]) for x in led.values() if x['source'] == 'proof' and x['id'] != fid)
    print('cured      %s: the program\'s test, made again on the trial version by %s: %s. Kept; closed on the rule made again (limits %s on both sides, raised in %s). '
          'After the round the item says: state %s, seen_again %s; other items of the proof: %s'
          % (fid, c['by'][0], c['reason'][:160], json.dumps(cl['limits'])[:120], cl['raised']['record'], it['state'], json.dumps(it.get('seen_again'))[:300], later), flush=True)

# the run that was stopped after the raising and started again: the same task, never handed out again, and the same end as `cured`
END = (tr['kept'], c['outcome'], c.get('refused'), it['state'], it['by'], it['reopen'].get('credit'))
KEPT = tr['kept'] is True                             # (the round of `cured` was kept: this tree credits the rule made again; `resumed` ends the same)
run, re_, tr, c, fid, it, led, t = read('resumed')
assert fid in STOPPED and it['raised_by'] == STOPPED[fid]['raised_by'] and {n: t[n]['born'] for n in BORN} == BORN, \
    ('the task that raised the finding was handed out again by the second start', BORN, {n: t[n]['born'] for n in BORN})
assert 'handed out again' not in json.dumps([tr['why'], c]) and (tr['kept'], c['outcome'], c.get('refused'), it['state'], it['by'], it['reopen'].get('credit')) == END, (tr['why'], c, END)
if it['reopen'].get('credit') == 'rule':
    standard(run, fid, want=('closed_rule',))
print('resumed    stopped before 5-fix.json, after %s had raised %s, and started again: the task is not handed out again (its record in the journal is the same, handed out %.0f s '
      'before the finding was raised), and the round ends as in `cured`: %s by %s, credit %s' % (
          ', '.join(it['raised_by']), fid, STOPPED[fid]['at'] - max(BORN[n] for n in it['raised_by']), it['state'], it['by'], it['reopen'].get('credit')), flush=True)

run, re_, tr, c, fid, it, led, t = read('still')
untouched(run)
assert tr['kept'] is False and c['outcome'] == 'still there' and 'still there' in tr['why'] and re_['shots'] == {} and re_['cured'] == [] and farm(run) == going(run), (tr['why'], c)
assert it['state'] == 'left' and it['by'] == 'reopen' and it['open_reason']['class'] == 'still' and it['reopen']['decision'] == 'reverted', it
# the program's task ended well (rc 0: the program ran) and its report says the item's own test is not as expected: the stage
# goes by what the report says of that test (the program's answer), never by the end of the task. No closing, no credit
END = rj(run / 'q' / 'done' / (c['by'][0] + '.json'))
assert END['rc'] == 0 and not END.get('lost') and 'closing' not in it and it['reopen'].get('credit') != 'rule', (END, it)
print('still      the test is not as expected on the trial version (%s), in a report whose task (%s) ended with rc 0: the round is not kept, the earlier version stays, '
      'the item is left: still, no closing' % (c['reason'][:160], c['by'][0]), flush=True)

run, re_, tr, c, fid, it, led, t = read('other')
untouched(run)
assert tr['kept'] is False and c['outcome'] == 'worse' and c['own'] == 'cured' and c['newly_failed'] and all(isinstance(x, str) and x != 'None' for x in c['newly_failed']), (tr['why'], c)
assert all(x in tr['why'] for x in c['newly_failed']) and re_['shots'] == {} and re_['cured'] == [] and farm(run) == going(run), (tr['why'], re_['shots'])
assert it['state'] == 'left' and it['by'] == 'reopen' and it['open_reason']['class'] == 'worse' and it['reopen']['decision'] == 'reverted', it
print('other      the item\'s own test is as expected on the trial version and another test of the same list is not (%s): worse than the lock before; '
      'not kept, the earlier version stays' % ', '.join(c['newly_failed']), flush=True)

# the join after the stage: the `data` phase of the proof is made again where a round was kept, and only there
for n in ('cured', 'resumed', 'still', 'other'):
    k = KEPT and n in ('cured', 'resumed')
    print('again      %-7s (%s): %s' % (n, 'a round was kept' if k else 'no round was kept', again(n, k)), flush=True)
print('reopen_proof ok')
