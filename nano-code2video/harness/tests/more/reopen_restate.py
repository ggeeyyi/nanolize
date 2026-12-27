# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""After a kept reopen round the other items of a shot that was locked again are put to the version that goes on
(lanework/reopen.py: Reopen.restate in the stage, Reopen.late at the scene's end). In this process, on a ledger
made here with the ledger's own door (closure.add, closure.settle); no scene.

The round closes nothing by itself, and neither does its own look. An item of the close look that the same look,
made on the new lock, no longer raises WAITS as a finding of the round does (open by reopen, credit pending, the
look, its judges and the version under `round_cure`, its passes under the evidence, no margin), and is closed or left by the credit step: on an
answer about the new lock by seats that are not the round's (the item's `verify`, every vote named), or on the
stage's own question; where neither can be had it is left, and says so. One the look still raises, or did not
judge, stays open with that for a reason; any other item keeps its state AT THE ROUND and says on which version it
was raised and that the new one was not checked for it. At the scene's end the check of the farm's frames is
ANOTHER check than the preview's: beside a finding of the preview it says what it found, and closes nothing. And
at the scene's end NO NOTE STAYS UNTOLD: a note of a shot that was locked again which nobody has asked of the
version that goes on is left by the stage (unverified, what it was under `was`), so that the ledger's end names
it; only a note that carries another check's closing about the version before the round keeps its state, and the
delivery names it with both versions (`reopen_restated`). The finding of the round's own order is not touched
here, nor an item of a shot that was not locked again, nor one that was closed before. The same call again
changes nothing."""
import sys
import tempfile
import time
import types
from pathlib import Path

from _revise import rj, tree
from _reopen import seated, task_records

import c2vtree  # noqa: E402,F401
import closure  # noqa: E402
import lib      # noqa: E402
import reopen   # noqa: E402

run = Path(tempfile.mkdtemp(prefix='reopen_restate-'))
for d in ('tasks', 'stage', 'reopen', 'closure/S1'):
    (run / d).mkdir(parents=True)
lib.write_json(run / 'config.json', dict(reopen_rounds=1, closure='act', data=True))
ORDER = 'review:S1:motion1'


def left(source, shot, key, text, version, state='left', by='closure', why='the judges of every family still reject it in the delivered version S1fix', after=None, **more):
    it = closure.add(run, source, shot, key, text, version=version, **more)
    closure.settle(run, it['id'], state, by, why)
    if after:
        with closure.ledger(run) as d:
            next(x for x in d['items'] if x['id'] == it['id']).update(after)
    return it['id']


look = lambda v, passes, why=None: dict(after=v, after_version='S1fixre1', after_passes=passes, after_why=why)
cured = left('close', 'S1', 't0', 'the weight passes through the pile', 'S1c', frames=[6, 6], what='the weight and the pile', after=look('cured', [6, 0]))
still = left('close', 'S1', 't1', 'the lamp hovers', 'S1c', frames=[9, 9], after=look('still', [1, 5], 'the lamp hovers: 5 of 6 judges'))
blind = left('targets', 'S1', 'p0', 'the weight is not where the plan puts it', 'S1c', after=look('unverified', None, 'the probe did not measure it'))
seen2 = left('targets', 'S1', 'p1', 'the lamp is not where the plan puts it', 'S1c', after=look('cured', None))      # the look no longer raises it, and the other package's seats answer
bare = left('targets', 'S1', 'p2', 'the pile is not where the plan puts it', 'S1c', after=look('cured', None))       # ... the same, with a vote that carries no name
pinned = left('targets', 'S1', 'p3', 'the cup is not where the plan puts it', 'S1c', after=look('cured', None))      # ... the same, of another saved file under the lock's name
ghosty = left('targets', 'S1', 'p4', 'the bowl is not where the plan puts it', 'S1c', after=look('cured', None))    # ... the same, every vote named, and NOBODY STARTED under those names
lone = left('close', 'S1', 't9', 'the rope passes through the hook', 'S1c', after=look('cured', None))      # a look whose judges no task names, and that states no passes
other = left('motion', 'S1', 'burst', 'a burst of motion at frame 40', 'S1fix', why='no session was left for it')
note = left('qc', 'S1', 'reel_flash_201-201', 'shot S1, frame 201: flash', 'lock_S1c', state='note', by='qcsort', why='it is in the review of the shot\'s fix session', frames=[201, 201])
note2 = left('qc', 'S1', 'reel_black_frame_30-31', 'shot S1, frames 30 to 31: black', 'lock_S1c', state='note', by='qcsort', why='it is in the review', frames=[30, 31])
done = left('close', 'S1', 't2', 'a gap under the box', 'S1c', state='repair', by='ck_S1c', why='repaired in S1fix')
away = left('close', 'S2', 't0', 'the cloth floats', 'S2a', after=dict(look('cured', [6, 0]), after_version='S2fix'))
closure.add(run, 'review', 'S1', 'motion1', 'the weight hardly swings', version='S1c')
closure.settle(run, ORDER, 'repair', 'reopen', 'cured on S1fixre1 with version 2 of the data (round 1)')
# the tasks of the round's own look, as tasks of the run that ended (no scheduler in this process: the two records of each, as the
# tree leaves them). The judges of the close look are seats; the probe is a program's task
for n in ('close_S1fixre1_t0_codex0', 'close_S1fixre1_t0_claude0', 'close_S1fixre1_t1_codex0'):
    task_records(run, n, n.rsplit('_', 1)[1][:-1])
task_records(run, 'pilot_probe_S1fixre1', 'cmd')

lock = lambda name: dict(name=name, dir=str(run / 's' / ('lock_' + name) / 'work' / 'out'), proof='proof-of-' + name)
# a lock as the scheduler reads it. Nothing of it can be shown in this run (no pictures, no close look on record): the stage's own question finds no view
locked = lambda name, sid: dict(lock(name), valid=True, frames=12, check=dict(shot=sid, blend_sha256='file-of-' + name, proofs={}))
started = []                                     # the seats the stage starts (none: nothing can be shown)
r = reopen.Reopen(dict(RUN=run, CFG=rj(run / 'config.json'), SET=run / 'set', locked=locked, jprompt=lambda *a, **kw: 'prompt',
                       CLOSURE=types.SimpleNamespace(second_file=lambda sid, out: run / 'closure' / sid / ('second_%s.json' % Path(out).parents[1].name[5:]))),
                  types.SimpleNamespace(until=None, ask=lambda jobs: started.extend(jobs) or {}))
trials = [dict(round=1, kept=True, writer='sim_re1', to=dict(version=2, pin={'data/channels.npz': 'n' * 64}), locks=dict(S1=dict(name='S1fixre1', replaces='S1fix')))]
# the stage's record, as far as restating reads it: the shots a kept round locked again, what goes on, the order
fx = dict(shots=dict(S1=dict(version='S1fix', dir=lock('S1fix')['dir']), S2=dict(version='S2fix', dir=lock('S2fix')['dir'])))
result = dict(trials=trials, ordered=[ORDER], shots=dict(S1=dict(name='S1fixre1', of='S1fix', proof='proof-of-S1fixre1', round=1)),
              final=dict(fx['shots'], S1=dict(version='S1fixre1', dir=lock('S1fixre1')['dir'])), receipt='r1', until=time.time() + 600)
before = {x['id']: x for x in closure.items(run)}
none = dict(result, trials=[dict(round=1, kept=False)], shots={}, final=fx['shots'])
assert r.restate(none) == [] and r.again(none, fx) is None and {x['id']: x for x in closure.items(run)} == before, 'a round that was not kept restated something'
assert not (run / 'reopen/restated.json').exists()
got = r.restate(result)
now = {x['id']: x for x in closure.items(run)}
assert got == sorted([cured, still, blind, seen2, bare, pinned, ghosty, lone, other, note, note2]), got
assert now[ORDER] == before[ORDER] and now[done] == before[done] and now[away] == before[away], 'the order\'s finding, a closed item or another shot\'s item was touched'

# the round's own look closes nothing: the item waits, in the form of a finding the round's own seats saw cured
it = now[cured]
WAIT = dict(round=1, record='reopen/r1/round.json', decision='kept', outcome='cured', credit='pending', look=True)
assert (it['state'], it['by'], it['reopen']) == ('open', 'reopen', WAIT) and 'the look of the round itself does not raise this on S1fixre1' in it['why'] and 'waits for one' in it['why'], it
assert it['open_reason'] == {'class': 'unverified', 'detail': it['why'], 'needs': []} and it['restated']['verified'] is True, it['open_reason']
assert not set(reopen.STALE) & set(it), ('an item that waits carries no closing and no answer of a look', sorted(it))
cure = dict(it['round_cure'])
ev = cure.pop('evidence')
assert cure == dict(question='the weight and the pile', asked_of=dict(version='S1fixre1', proof='proof-of-S1fixre1', frames=[6, 6], pin='file-of-S1fixre1'),
                                by=['close_S1fixre1_t0_claude0', 'close_S1fixre1_t0_codex0'], author='sim_re1', answer='cured',
                                margin=None), ('a margin counts seats: the look\'s passes (6 of 6) are no margin beside two tasks, they stay under the evidence', cure)
assert ev['look'] == 'closure/S1/second_S1fixre1.json' and ev['lock'] == 'S1fixre1' and ev['replaced'] == 'S1fix' and ev['data_version'] == 2 \
    and ev['record'] == 'reopen/r1/round.json' and ev['passes'] == [6, 0] and ev['votes'] == ['close_S1fixre1_t0_claude0', 'close_S1fixre1_t0_codex0'], ev
assert it['was'] == dict(state='left', by='closure', why=before[cured]['why']) and it['history'][-1]['state'] == 'left' and it['history'][-1]['by'] == 'closure', 'what it was before is kept'
assert now[seen2]['reopen'] == now[bare]['reopen'] == now[pinned]['reopen'] == now[ghosty]['reopen'] == WAIT and now[seen2]['round_cure']['by'] == ['pilot_probe_S1fixre1'] and now[seen2]['round_cure']['margin'] is None, \
    ('the probe is a program\'s task: named, and counted as no seat', now[seen2])
# a look whose judges cannot be named: nobody is named. A file path is no seat: the look's record is under the evidence (and no margin is written for any item of the look)
it = now[lone]
assert it['reopen'] == WAIT and it['round_cure']['by'] == [] and 'margin' in it['round_cure'] and it['round_cure']['margin'] is None, it['round_cure']
assert it['round_cure']['evidence']['look'] == 'closure/S1/second_S1fixre1.json' and it['round_cure']['evidence']['votes'] == [] and it['round_cure']['evidence']['passes'] is None, it['round_cure']
it = now[still]
assert it['state'] == 'left' and it['by'] == 'reopen' and 'still raises it on S1fixre1' in it['why'] and '5 of 6 judges' in it['why'] and 'S1fix;' not in it['why'], it['why']
assert it['open_reason']['class'] == 'still' and 'closing' not in it and 'evidence' not in it, it
it = now[blind]
assert it['state'] == 'left' and it['open_reason']['class'] == 'unverified' and 'did not judge it' in it['why'] and 'closing' not in it, it
for fid, state, by in ((other, 'left', 'closure'), (note, 'note', 'qcsort'), (note2, 'note', 'qcsort')):
    it = now[fid]
    assert it['state'] == state and it['by'] == by and it['why'].startswith(before[fid]['why'] + ' [raised on ') and 'the version that goes on is S1fixre1' in it['why'], it
    assert it['restated'] == dict(version='S1fixre1', raised_on=before[fid]['version'], data_version=2, round=1, record='reopen/r1/round.json', verified=False), it['restated']
    assert 'closing' not in it and 'evidence' not in it, 'an item nobody asked again was closed'
    assert it['after'] == 'unverified' and it['after_version'] == 'S1fixre1', 'the ledger\'s own fields still speak of the version before'
assert 'was not made on it again' in now[other]['why'] and 'is asked at the scene\'s end' in now[note]['why']
assert r.restate(result) == got and {x['id']: x for x in closure.items(run)} == now, 'the same call again changed the ledger'
print('restate: %s, %s and %s, which the round\'s own look no longer raises, wait for seats that are not the round\'s; %s and %s stay open with what that look said; '
      '%d others say they were not checked again' % (cured, seen2, bare, still, blind, 3), flush=True)

# ---------------------------------------------------------------- the checks of the other package on the new lock
asked = []
seen = left('review', 'S1', 'note1', 'the lamp is too dark', 'S1c', state='note', by='ck_S1c', why='in the review of the fix session')


VOTES = [dict(name='verify_S1_S1fixre1_%d' % k, outcome='cured', reason='not to be seen any more') for k in (1, 2)]
NOBODY = [dict(name='ghost_S1fixre1_%d' % k, outcome='cured', reason='not to be seen any more') for k in (0, 1)]      # two voters nothing started: no task record is made for them


def checks_of(shots):
    asked.append(shots)
    assert rj(run / 'stage/5-reopen.json')['final']['S1']['version'] == 'S1fixre1', 'the checks were called before the record of what goes on was written'
    for v in VOTES:                              # (the seats of the other package are tasks of the run: started and ended before their record is written)
        task_records(run, v['name'], 'claude', 'Is this still to be seen?')
    with closure.ledger(run) as d:               # (as the verify seats do: what they found on the new lock, beside the item)
        next(x for x in d['items'] if x['id'] == seen).update(after='cured', after_version='S1fixre1', verify=dict(version='S1fixre1'))
        answer = dict(version='S1fixre1', before='S1fix', outcome='cured', question='Is this still to be seen?', pin='file-of-S1fixre1')
        next(x for x in d['items'] if x['id'] == seen2).update(verify=dict(answer, votes=VOTES))
        next(x for x in d['items'] if x['id'] == bare).update(verify=dict(answer, votes=[VOTES[0], dict(outcome='cured', reason='not to be seen any more')]))
        next(x for x in d['items'] if x['id'] == pinned).update(verify=dict(answer, votes=VOTES, pin='file-of-another-S1fixre1'))
        next(x for x in d['items'] if x['id'] == ghosty).update(verify=dict(answer, votes=NOBODY))


lib.write_json(run / 'stage' / '5-reopen.json', result)           # (Reopen.after calls again() when the stage's record is there)
lib.guard = lambda: None                         # (no scheduler holds this folder: the record of the step is written without the lease)
r.ns['CLOSURE'].checks_of = checks_of
out = r.again(result, fx)
now = {x['id']: x for x in closure.items(run)}
assert {k: v for k, v in out.items() if k != 'credit'} == dict(shots=dict(S1=['S1fix', 'S1fixre1']), checks='checks_of', items=got), ('an item that another check put to the new lock was restated', out)
assert asked == [[('S1', lock('S1fix')['dir'], lock('S1fixre1')['dir'])]], ('the shots a kept round locked again: (shot, the version before, the new lock)', asked)
it = now[seen]
assert it['after'] == 'cured' and it['after_version'] == 'S1fixre1' and 'restated' not in it and it['why'] == 'in the review of the fix session', it
# the credit step settles everything that waits, the items of the look with the round's findings
assert sorted(out['credit']) == sorted([cured, seen2, bare, pinned, ghosty, lone]) and all(out['credit'][k] == now[k]['reopen_credit'] for k in out['credit']) and started == [], (sorted(out['credit']), started)
it = now[seen2]                                  # seats that are not the round's answered about the new lock, every vote named: closed on that record
names = [v['name'] for v in VOTES]
assert (it['state'], it['by'], it['reopen']) == ('repair', 'reopen', dict(WAIT, credit='verify')) and 'the look that raised it does not raise it' in it['why'], it
assert it['closing']['by'] == names == it['reopen_credit']['by'] and it['closing']['asked_of'] == dict(version='S1fixre1', proof='proof-of-S1fixre1', frames=None, pin='file-of-S1fixre1'), it['closing']
assert it['closing']['margin'] == {'asked': 2, 'for': 2, 'against': 0, 'flip': 1} and it['round_cure']['by'] == ['pilot_probe_S1fixre1'] and it['evidence']['round']['votes'] == ['pilot_probe_S1fixre1'], it
assert it['evidence']['look'] == 'closure/S1/second_S1fixre1.json' and it['restated']['verified'] is True, it['evidence']
# the answer rows of the closing: the votes of the item's `verify`, restated one for one (no names alone)
assert it['evidence']['votes'] == [dict(session=n, answer='cured') for n in names] == it['reopen_credit']['seats'] and it['evidence']['record'] == 'verify', it['evidence']
assert seated(run, seen2) == names                # ... and each name is a judging seat of the run that ended: its journal record and its end record
for fid, why in ((bare, 'missing or invalid proof frames'), (pinned, 'missing or invalid proof frames'), (ghosty, 'missing or invalid proof frames'), (cured, 'no close look on this lock'),
                 (lone, 'no close look on this lock')):
    it = now[fid]                                # no outside answer that counts (a vote without a name; an answer about another file; voters nobody started; no record at all) and nothing to show a seat: left, never closed on the look
    assert (it['state'], it['by'], it['reopen']) == ('left', 'reopen', dict(WAIT, credit='none')) and 'closing' not in it and it['round_cure']['answer'] == 'cured', (fid, it)
    assert it['open_reason']['class'] == 'unverified' and 'the look of the round itself did not raise this on S1fixre1' in it['why'] and 'the cure is not credited' in it['why'] and why in it['why'], it['why']
    assert (it['reopen_credit']['how'], it['reopen_credit']['outcome'], it['reopen_credit']['by']) == ('seats', 'unverified', []), it['reopen_credit']
assert now[bare]['verify']['outcome'] == 'cured' and len(now[bare]['verify']['votes']) == 2, 'the record with a vote that carries no name was there, and was not read as a credit'
# the record whose voters nobody started: cured, about the new lock and its file, every vote named. It is no credit (the stage's own seats were to be asked, and
# nothing could be shown them), and it stays beside for the reader, with which names are no seats; the same record by seats of the run closed seen2 above
it, ghosts = now[ghosty], [v['name'] for v in NOBODY]
assert it['verify'] == dict(now[seen2]['verify'], votes=NOBODY) and not [n for n in ghosts if (run / 'tasks' / (n + '.json')).exists()], 'the row is not the record of seen2 under names nobody started'
assert it['reopen_credit']['unseated'] == dict(record='verify', outcome='cured', by=ghosts, votes=[dict(session=n, answer='cured') for n in ghosts], question='Is this still to be seen?',
                                               pin='file-of-S1fixre1', why='the run has no task of those names (%s)' % ', '.join(ghosts)), it['reopen_credit'].get('unseated')
assert 'unseated' not in now[seen2]['reopen_credit'] and 'unseated' not in now[bare]['reopen_credit'] and 'unseated' not in now[pinned]['reopen_credit'], 'a record that was read, or was no record of the lock, is named as of nobody'
assert now[pinned]['verify']['outcome'] == 'cured' and now[pinned]['verify']['pin'] != locked('S1fixre1', 'S1')['check']['blend_sha256'] and [v['name'] for v in now[pinned]['verify']['votes']] == names, \
    'the record about another saved file of that name was there, every vote named, and was not read as a credit'
# every item of a kept round carries the round's own answer with who gave it (`round_cure.by`), credited or left again; the closing names none of them
for fid in (cured, seen2, bare, pinned, ghosty):
    it = now[fid]
    assert it['round_cure']['by'] and it['round_cure']['answer'] == 'cured' and it['round_cure']['asked_of']['version'] == 'S1fixre1', (fid, it.get('round_cure'))
    assert not set(it['round_cure']['by']) & set((it.get('closing') or {}).get('by') or ()), (fid, 'a closing names a judge of the round\'s own look')
it = now[lone]                                   # ... and where the look's judges could not be named, the record says so and names the look's record, no file path as a seat
assert it['round_cure']['by'] == [] and it['round_cure']['margin'] is None and 'closing' not in it and it['state'] == 'left', it
assert 'the judges of its look, whom no task names (closure/S1/second_S1fixre1.json)' in it['reopen_credit']['sessions'], it['reopen_credit']['sessions']
assert r.again(result, fx) == out and len(asked) == 1 and rj(run / 'reopen/restated.json')['result'] == out, 'made twice'
assert r.restate(result) == got and r.credit(result) == out['credit'] and {x['id']: x for x in closure.items(run)} == now, 'the same calls again changed the ledger'
del r.ns['CLOSURE'].checks_of
print('the checks of the other package are called once, after the record of what goes on, for the shots that were locked again; what they wrote on an item stands', flush=True)
print('credit: %s is closed on the answer of %s about the new lock (credit verify); %s (a vote without a name), %s (an answer about another file of that name), '
      '%s (the same answer under two names nobody started: reopen_credit.unseated) and %s (no answer, nothing to show) are left: the round\'s own look closed none of them'
      % (seen2, ' '.join(names), bare, pinned, ghosty, cured), flush=True)

# ---------------------------------------------------------------- what goes on, for the readers of the proof (kit/proofs.py locate)
sys.path.insert(0, str(tree / 'kit'))
import proofs  # noqa: E402
rows = {}
for name in ('S1fix', 'S1fixre1'):
    out_dir = Path(lock(name)['dir'])
    (out_dir / 'check').mkdir(parents=True)
    (out_dir / 'scene_s1.blend').write_bytes(b'x')
    lib.write_json(out_dir / 'check' / 'check.json', dict(name=name))
    rows[name] = dict(version=name, dir=str(out_dir), blend=str(out_dir / 'scene_s1.blend'))
lib.write_json(run / 'stage' / '5-fix.json', dict(shots=dict(S1=rows['S1fix'])))
lib.write_json(run / 'stage' / '5-reopen.json', dict(result, final=dict(S1=rows['S1fixre1'])))
assert proofs.locate(run, 'S1')['lock'] == rows['S1fixre1']['dir'], 'the proof was sent to the lock before the round'
(run / 'stage' / '5-reopen.json').unlink()
assert proofs.locate(run, 'S1')['lock'] == rows['S1fix']['dir'], 'without the stage the fix stage\'s record is what goes on, as before'
print('proofs.locate: after a kept round the lock that goes on is the one stage/5-reopen.json `final` names; without that record nothing changes', flush=True)

# ---------------------------------------------------------------- the scene's end: the check of the farm's frames
lib.write_json(run / 'stage' / '5-reopen.json', dict(shots=dict(S1=dict(name='S1fixre1', proof='proof-of-S1fixre1'))))
assert r.late() == [note, note2] and closure.items(run, shot='S1', source='qc')[0]['state'] == 'left', 'no check of the farm\'s frames was read, and the item was closed'
assert 'was not read whole' in {x['id']: x for x in closure.items(run)}[note]['why']
# S7. "Read whole" means nothing left unread. A check that ended, has reports and LEFT some unread says nothing for the item: it stands as with no
# check at all, with that for a reason, and nothing is set beside it as found
lib.write_json(run / 'stage' / '6b-qc.json', dict(state='done', left=['qc_scene_2'], reports=[dict(task='qc_scene', frames=240, review=1)]))
assert r.late() == [note, note2]
for it in closure.items(run, shot='S1', source='qc'):
    assert (it['state'], it['by'], it['after']) == ('left', 'reopen', 'unverified') and 'was not read whole' in it['why'] and 'finds no fault' not in it['why'] \
        and 'farm' not in it['restated'] and it['open_reason']['class'] == 'unverified', ('a check that left reports unread was read as whole', it)
print('late (S7): a check of the farm\'s frames that ended with a report left unread is not read whole: %s and %s stand, and nothing is said of what it found' % (note, note2), flush=True)
note3 = left('qc', 'S1', 'reel_judder_12-14', 'shot S1, frames 12 to 14: judder', 'lock_S1c', state='note', by='qcsort', why='it is in the review', frames=[12, 14])
# a note of another source that nothing asked again (no check of the farm looks at it), and two notes that carry ANOTHER CHECK'S CLOSING about the
# version before the round, S1fix: a rule's (`closing.by` "rule:...") and seats' (the answer `cured` of the other package's seats, `verify`)
plain = left('review', 'S1', 'note6', 'the cup casts no shadow', 'S1c', state='note', by='ck_S1c', why='in the review of the fix session')
ruled = left('qc', 'S1', 'reel_tear_50-51', 'shot S1, frames 50 to 51: tear', 'lock_S1c', state='note', by='rule', why='the rule made again finds nothing on S1fix', frames=[50, 51])
voted = left('review', 'S1', 'note5', 'the cup is too dark', 'S1c', state='note', by='verify', why='its question was asked of S1fix: cured')
RULE = dict(question='is the picture torn at frames 50 to 51?', asked_of=dict(version='S1fix'), by='rule:qc_reel', answer='cured', evidence='reports/qc.json')
SEATS = dict(version='S1fix', outcome='cured', question='Is this still to be seen?', votes=[dict(name='verify_S1_S1fix_%d' % k, outcome='cured') for k in (1, 2)])
for v in SEATS['votes']:                         # (the seats of the other package are tasks of the run: started and ended before their record is written)
    task_records(run, v['name'], 'claude', SEATS['question'])
# ... and a note that carries the same answer under two names NOBODY STARTED (no task record is made for them): nobody saw it cured
unsat = left('review', 'S1', 'note9', 'the cup is too pale', 'S1c', state='note', by='verify', why='its question was asked of S1fix: cured')
GHOSTS = dict(SEATS, votes=[dict(name='ghost_S1fix_%d' % k, outcome='cured') for k in (0, 1)])
with closure.ledger(run) as d:
    next(x for x in d['items'] if x['id'] == ruled).update(closing=dict(RULE))
    next(x for x in d['items'] if x['id'] == voted).update(verify=dict(SEATS))
    next(x for x in d['items'] if x['id'] == unsat).update(verify=dict(GHOSTS))
again3 = r.restate(result)
at_round = {x['id']: x for x in closure.items(run)}
for fid, by in ((note3, 'qcsort'), (plain, 'ck_S1c'), (ruled, 'rule'), (voted, 'verify'), (unsat, 'verify')):      # AT THE ROUND each keeps its state: what comes after the round can still take it
    assert fid in again3 and (at_round[fid]['state'], at_round[fid]['by']) == ('note', by) and at_round[fid]['restated']['verified'] is False and at_round[fid]['after'] == 'unverified', at_round[fid]
closure.add(run, 'qc', 'S1', 'farm_black_frame_31-31', 'shot S1, frame 31: black', version='S1fixre1', frames=[31, 31])
lib.write_json(run / 'stage' / '6b-qc.json', dict(state='done', left=[], reports=[dict(task='qc_scene', frames=240, review=1)]))
looked = r.late()                                # (what it returns is held below, after what it did to each item)
now = {x['id']: x for x in closure.items(run)}
# the farm's check finds no fault of the kind: it is another check than the preview's, with no limits on record on either side. It credits
# nothing, and the item says what that check found
FARM = dict(check='stage/6b-qc.json', reports=['qc_scene'], faults=[], credits=False)
for fid in (note3, note):
    it = now[fid]
    assert 'finds no fault of this kind in the shot (qc_scene)' in it['why'] and 'it closes nothing' in it['why'], (fid, it['state'], it['by'], it['why'])
    assert it['restated']['farm'] == FARM and it['restated']['verified'] is False and it['after'] == 'unverified' and it['after_version'] == 'S1fixre1' and it['after_why'] in it['why'], it
    assert 'closing' not in it and 'evidence' not in it and it['why'].count(' [raised on ') == 1, (fid, 'an item was closed on another check than the one that raised it', it['why'])
assert now[note3]['why'].startswith('it is in the review [raised on lock_S1c; the check of the farm\'s frames of S1fixre1'), now[note3]['why']
# NO NOTE STAYS UNTOLD. A note is not open, and the ledger's end does not name it: a NOTE that nobody has asked of the version that goes on is
# LEFT by this stage at the scene's end, reason class unverified, with the words that say what looked and why that closes nothing, and what it
# was under `was`. Of whatever source: the note of the preview's check (the farm's check looked, and credits nothing) and the review's note
# (nothing looked)
# ... and the note whose answer `cured` names two sessions nobody started: nobody saw it cured, so it is one of them (the same answer by seats of the run is not moved, below)
for fid, by, words in ((note3, 'qcsort', 'it closes nothing'), (plain, 'ck_S1c', 'Nothing has asked it of S1fixre1 since: it is no note any more, it stands'),
                       (unsat, 'verify', 'Nothing has asked it of S1fixre1 since: it is no note any more, it stands')):
    it = now[fid]
    assert (it['state'], it['by']) == ('left', 'reopen'), (fid, 'a note that nobody asked of the version that goes on stayed a note: nothing tells it', it['state'], it['by'], it['why'])
    assert it['open_reason'] == {'class': 'unverified', 'detail': it['why'], 'needs': []} and words in it['why'] and 'S1fixre1' in it['why'], (fid, it['open_reason'])
    assert 'was' in it, (fid, 'the note left at the end does not keep what it was before (`was`)', sorted(it))
    assert it['was'] == dict(state='note', by=by, why=at_round[fid]['why']) and it['history'][-1]['state'] == 'note' and it['history'][-1]['by'] == by, (fid, 'what it was is not kept', it.get('was'))
    assert it['restated']['verified'] is False and (it['after'], it['after_version']) == ('unverified', 'S1fixre1') and 'closing' not in it and 'reopen' not in it, it
assert 'was not made on it again' in now[plain]['why'] and 'farm' not in now[plain]['restated'], now[plain]['why']
# ... an item that is LEFT already keeps its state, its writer and its reason: it is open, and told
it = now[note]
assert (it['state'], it['by'], it['open_reason']['class']) == ('left', 'reopen', 'unverified') and 'was' not in it, (it['state'], it['by'], it.get('was'))
it = now[other]
assert (it['state'], it['by']) == ('left', 'closure') and it == at_round[other], 'an item that is left already was written over at the scene\'s end'
it = now[note2]
assert it['state'] == 'left' and it['open_reason']['class'] == 'still' and 'qc:S1:farm_black_frame_31-31' in it['why'] and 'closing' not in it and it['after'] == 'still', it
# ... and ONE KIND OF NOTE IS NOT MOVED: one that carries another check's closing about the version before the round. Its state, its writer and that
# record are kept (the note of the preview's check says beside it what the farm's check found)
for fid, by, key, rec0 in ((ruled, 'rule', 'closing', RULE), (voted, 'verify', 'verify', SEATS)):
    it = now[fid]
    assert (it['state'], it['by']) == ('note', by) and it[key] == rec0 and 'open_reason' not in it and 'was' not in it, (fid, 'a note with another check\'s closing was written over', it['state'], it['by'])
    assert it['restated']['verified'] is False and (it['after'], it['after_version']) == ('unverified', 'S1fixre1'), it
assert now[ruled]['restated']['farm'] == FARM and now[voted] == at_round[voted], (now[ruled]['restated'], 'the note with the seats\' answer was touched')
assert looked == [note, note2, note3, ruled, plain, unsat], ('the scene\'s end did not look at the items of the preview\'s check and at the other notes nobody asked again', looked)
assert now[unsat]['verify'] == GHOSTS and reopen.cure_on_record(at_round[unsat], run=run) is None and reopen.cure_on_record(at_round[unsat])['by'] == ['ghost_S1fix_0', 'ghost_S1fix_1'], \
    'the answer of nobody was written over, or read as who saw the note cured'
CURE_R = dict(record='closing', kind='rule', version='S1fix', on=['S1fix'], by=['rule:qc_reel'])
CURE_V = dict(record='verify', kind='seats', version='S1fix', on=['S1fix'], by=['verify_S1_S1fix_1', 'verify_S1_S1fix_2'])
assert reopen.cure_on_record(now[ruled]) == CURE_R == reopen.cure_on_record(now[ruled], run=run) and reopen.cure_on_record(now[voted]) == CURE_V == reopen.cure_on_record(now[voted], run=run) \
    and reopen.cure_on_record(now[note3]) is None and reopen.cure_on_record(dict(closing=dict(answer='still there'), verify=dict(outcome='unverified'))) is None, 'what a note carries of who saw it cured'
# (an item with two such records: the one about the version that goes on is given, whichever it is; a closing about several versions names them all)
both = dict(closing=dict(RULE), verify=dict(SEATS, version='S1fixre1'))
assert reopen.cure_on_record(both)['version'] == 'S1fix' and reopen.cure_on_record(both, 'S1fixre1')['record'] == 'verify' and reopen.cure_on_record(both, 'S1fix')['record'] == 'closing' \
    and reopen.cure_on_record(dict(closing=dict(RULE, asked_of=dict(version=['S1fix', 'S2fix']))), 'S2fix')['on'] == ['S1fix', 'S2fix'], 'which of two records is read'
assert r.late() == [note, note3, ruled] and {x['id']: x for x in closure.items(run)} == now, 'the same call again changed the ledger'
assert not [x for x in now.values() if x['state'] == 'repair' and x['by'] == 'reopen' and (x.get('reopen') or {}).get('credit') not in ('verify', 'seats', 'rule') and x['id'] != ORDER], \
    'an item was closed by this stage without a credit'
# ... where the seats of the other package WERE asked of the new lock (the stand-in of that package above, checks_of: `seen`), the item is theirs:
# it was not restated, the scene's end does not touch it, and it is in no entry of this stage
assert asked and now[seen]['after_version'] == 'S1fixre1' and now[seen]['verify']['version'] == 'S1fixre1' and 'restated' not in now[seen] and (now[seen]['state'], now[seen]['by']) == ('note', 'ck_S1c'), now[seen]
print('late: at the scene\'s end no note stays untold: %s (the preview\'s check; the farm\'s check found nothing and closes nothing) and %s (a review\'s note nothing asked again) '
      'are left by reopen, unverified, what they were under `was`; %s and %s, left already, keep state and reason; %s (a rule\'s closing) and %s (seats\' answer), '
      'closed on S1fix by another check, are not moved; %s (the same answer under two names nobody started) is left like a note nobody asked'
      % (note3, plain, note, other, ruled, voted, unsat), flush=True)

# ---------------------------------------------------------------- the scene's end says it: a note that stays closed by an answer about the version before
# A note that is LEFT is open: the ledger's end names it. A note that KEEPS ITS STATE because it carries another check's closing is not open, and
# nothing else would say that the cure was seen on the version BEFORE the round and that nobody asked it of the version that goes on: the stage names
# it, in ONE sentence that names BOTH versions, in an entry BESIDE `lacks` and in what the run says at its end (the scene's log)
import deliver  # noqa: E402
lib.C.RUN, said_lines = run, []
keep_log, lib.log = lib.log, lambda *a: said_lines.append(' '.join(str(x) for x in a))
try:
    goes = dict(shots=dict(S1=dict(version='S1fixre1', dir=lock('S1fixre1')['dir']), S2=dict(version='S2fix', dir=lock('S2fix')['dir'])))
    told = r.sentences(goes)
    rec = rj(run / 'film' / 'delivery.json') or {}      # (asserted before it is read: a delivery without the entry, or no record at all, fails below in words)
    e = rec.get('reopen_restated') or {}
    assert e and e == told['reopen_restated'] and e['told_by'] == 'reopen' and [x['id'] for x in e['items']] == [ruled, voted], \
        ('the delivery does not name the notes that stay closed by an answer about the version before the round', e)
    by_id = {x['id']: x for x in e['items']}
    assert by_id[ruled] == dict(id=ruled, shot='S1', by='rule', raised_on='lock_S1c', version='S1fixre1', round=1, why=now[ruled]['after_why'], farm=FARM, seen_on='S1fix',
                                cure=CURE_R), by_id[ruled]
    assert by_id[voted] == dict(id=voted, shot='S1', by='verify', raised_on='S1c', version='S1fixre1', round=1, why=now[voted]['after_why'], seen_on='S1fix',
                                cure=CURE_V), by_id[voted]
    # THE SENTENCE names both versions, for a rule's closing and for seats': where the cure was seen, and that nobody asked it of the version that goes on
    RULED = '%s (a note by rule: the cure was seen on S1fix by a rule (rule:qc_reel); nobody asked it of S1fixre1, the version that goes on)' % ruled
    VOTED = '%s (a note by verify: the cure was seen on S1fix by verify_S1_S1fix_1, verify_S1_S1fix_2; nobody asked it of S1fixre1, the version that goes on)' % voted
    said = [x for x in said_lines if e['what'] in x]
    for words in (RULED, VOTED, 'stay closed by an answer about the version BEFORE the round', 'NOBODY HAS ASKED them of the version that goes on'):
        assert words in e['what'], ('the delivery\'s sentence does not say it', words, e['what'])
        assert said and words in said[0], ('what the run says at its end does not say it', words, said_lines)
    assert not [x for x in (note, note2, note3, plain, unsat, seen) if x in e['what']], 'an item that is LEFT is the ledger\'s to name, and one the seats took at the new lock is theirs'
    assert 'reopen_restated' not in rec['lacks'] and not rec['lacks'], ('the entry is no lack of its own', rec['lacks'])
    assert told['reopen_first'] is None and told['reopen_worse'] is None and 'reopen_first' not in rec and 'reopen_worse' not in rec, 'an entry without a ground was written'
    # the seats ARE asked of the new lock about it since (the other package acting, after the round): the item is theirs then. It is not moved, and
    # the entry no longer names it: its cure was seen on the version that goes on
    keep = closure.items(run)
    with closure.ledger(run) as d:
        next(x for x in d['items'] if x['id'] == voted).update(after='cured', after_version='S1fixre1', verify=dict(SEATS, version='S1fixre1', before='S1fix'))
    e2 = r.sentences(goes)['reopen_restated']
    assert [x['id'] for x in e2['items']] == [ruled] and voted not in e2['what'] and RULED in e2['what'] and r.late() == [note, note3, ruled], \
        ('a note the seats were asked of the new lock about is still named, or was moved', e2)
    it = {x['id']: x for x in closure.items(run)}[voted]
    assert (it['state'], it['by'], it['verify']['version']) == ('note', 'verify', 'S1fixre1') and 'was' not in it, it
    with closure.ledger(run) as d:
        d['items'][:] = keep
    assert [x['id'] for x in r.sentences(goes)['reopen_restated']['items']] == [ruled, voted], 'the ledger of this row was not put back'
    assert r.sentences(dict(shots=dict(S1=dict(version='S1fix', dir=lock('S1fix')['dir']))))['reopen_restated'] is None and 'reopen_restated' not in rj(run / 'film' / 'delivery.json'), \
        'named for a version that does not go on, or an entry whose ground is gone was kept'
    said_lines.clear()
    assert reopen.Reopen(dict(RUN=run, CFG=dict(reopen_rounds=0), SET=run / 'set'), None).sentences(goes) is None and not said_lines \
        and 'reopen_restated' not in rj(run / 'film' / 'delivery.json'), 'with the key off the scene\'s end says something'
finally:
    lib.log = keep_log
print('the scene\'s end: %s and %s stay closed by an answer about S1fix, the version before the round; the delivery record (reopen_restated, beside the lacks) and the log '
      'name both versions for each: seen cured on S1fix, nobody asked it of S1fixre1; %s and %s, which are left, are the ledger\'s to name' % (ruled, voted, note3, plain), flush=True)

# ---------------------------------------------------------------- a credit is about one version
# The stage made a second time (one stage keeps one round): its kept round locks S1 again, as S1fixre1re1. What was credited on S1fixre1 is
# not closed for the version that goes on: nobody was asked of it. It is left again, with the credit it had beside it, and no closing
was = {x['id']: x for x in closure.items(run)}
assert (was[seen2]['state'], was[seen2]['reopen']['credit'], was[seen2]['closing']['asked_of']['version']) == ('repair', 'verify', 'S1fixre1')
second = dict(result, ordered=[], trials=[dict(round=1, kept=True, writer='sim_re1', to=dict(version=3, pin={'data/channels.npz': 'm' * 64}),
                                               locks=dict(S1=dict(name='S1fixre1re1', replaces='S1fixre1')))],
              shots=dict(S1=dict(name='S1fixre1re1', of='S1fixre1', proof='proof-of-S1fixre1re1', round=1)),
              final=dict(fx['shots'], S1=dict(version='S1fixre1re1', dir=lock('S1fixre1re1')['dir'])))
# ... and two items another writer settled after an earlier making of this stage, which still carry that making's `reopen` field: the ledger's
# end left one that this stage had closed (by closure, the closing that did not stand under `no_closing`); one was marked unchanged in S1fixre1
OLD = dict(round=1, record='reopen/r1/round.json', decision='kept', outcome='cured', credit='seats')
MARK = dict(round=1, record='reopen/r1/round.json', decision='kept', outcome='unchanged', credit='none', lock='S1fixre1', replaced='S1fix', views=[], says='s')
fell = left('review', 'S1', 'note7', 'the cup tips too early', 'S1c', why='its closing did not stand at the scene\'s end')
mark = left('review', 'S1', 'note8', 'the cup is too bright', 'S1c', why='no session was left for it')
with closure.ledger(run) as d:
    next(x for x in d['items'] if x['id'] == fell).update(reopen=dict(OLD), no_closing=dict(closing=dict(answer='cured', by=['reopenclose1_1_0'])), round_cure=dict(by=['reopencheck1_1_0']))
    next(x for x in d['items'] if x['id'] == mark).update(reopen=dict(MARK))
was = {x['id']: x for x in closure.items(run)}
again = r.restate(second)
now = {x['id']: x for x in closure.items(run)}
for fid, field in ((fell, OLD), (mark, MARK)):   # read as any left item of the ledger, never as this round's own: state and writer kept, said for the new version, not credited
    it = now[fid]
    assert fid in again and (it['state'], it['by'], it['reopen']) == ('left', 'closure', field) and 'the version that goes on is S1fixre1re1' in it['why'], (fid, it)
    assert it['restated'] == dict(version='S1fixre1re1', raised_on='S1c', data_version=3, round=1, record='reopen/r1/round.json', verified=False) and 'closing' not in it, it['restated']
    assert (it['after'], it['after_version']) == ('unverified', 'S1fixre1re1') and 'reopen_credit' not in it and 'credited' not in it['reopen'], it
assert r.credit(second) == {} or fell not in r.credit(second), 'an item another writer left was put to the credit step'
it = now[seen2]
assert seen2 in again and (it['state'], it['by'], it['reopen']['credit']) == ('left', 'reopen', 'none') and 'closing' not in it, it
assert it['open_reason'] == {'class': 'unverified', 'detail': it['why'], 'needs': []} and 'its cure was credited on S1fixre1 (credit: verify)' in it['why'] \
    and 'S1fixre1re1 goes on' in it['why'] and 'the cure is not credited' in it['why'], it['why']
assert it['reopen']['credited'] == dict(how='verify', on='S1fixre1', round=1, record='reopen/r1/round.json', closing=was[seen2]['closing'], pin='file-of-S1fixre1'), it['reopen']
assert (it['after'], it['after_version'], it['restated']['version'], it['restated']['verified']) == ('unverified', 'S1fixre1re1', 'S1fixre1re1', False), it
assert it['history'][-1]['state'] == 'repair' and it['round_cure'] == was[seen2]['round_cure'], 'what it was is kept'
assert now[ORDER] == was[ORDER] and now[done] == was[done], 'an item this stage did not credit, or one closed before, was touched'
assert r.restate(second) == again and {x['id']: x for x in closure.items(run)} == now, 'the same call again changed the ledger'
print('a credit is about one version: %s, credited on S1fixre1, is left again when a later kept round locks the shot as S1fixre1re1 (its credit is kept under reopen.credited); '
      '%s and %s, which another writer left and which carry an earlier `reopen` field, are read as any left item' % (seen2, fell, mark), flush=True)
# ---------------------------------------------------------------- whose answer a cure is credited on, and how many: MADE UP items
# Findings that WAIT for seats that are not the round's, made up here in the form a kept round leaves one its own seats saw cured (open by reopen,
# `reopen.credit: pending`, the round's answer under `round_cure`), each with what the credit step is to read. Nothing can be shown a seat in this run
# (no pictures): where the stage asks its own seats the finding is left, and where a row needs their answers they are made up and said so.
ROUND = ['reopencheck1_1_0', 'reopencheck1_1_1']     # the round's own seats: tasks of the run that started and ended, judging seats as any other
for n in ROUND:
    task_records(run, n, 'codex', 'Does the trial view show it cured?')
OUTSIDE = [v['name'] for v in VOTES]                 # two seats of the other package that are not the round's (their task records were made above)
ANSWER = dict(version='S1fixre1', before='S1fix', outcome='cured', question='Is this still to be seen?', pin='file-of-S1fixre1')


def waits(key, text, votes=None):
    it = closure.add(run, 'review', 'S1', key, text, version='S1c')
    cure = dict(question='A reviewer of this shot found: "%s"' % text, asked_of=dict(version='S1fixre1', proof='proof-of-S1fixre1', frames=None, pin='file-of-S1fixre1'),
                by=list(ROUND), author='sim_re1', answer='cured', margin={'asked': 2, 'for': 2, 'against': 0, 'flip': 1},
                evidence=dict(record='reopen/r1/round.json', lock='S1fixre1', replaced='S1fix', data_version=2, votes=list(ROUND)))
    with closure.ledger(run) as d:
        next(x for x in d['items'] if x['id'] == it['id']).update(
            state='open', by='reopen', why='its own seats saw this cured on S1fixre1; it waits for seats that are not the round\'s',
            reopen=dict(round=1, record='reopen/r1/round.json', decision='kept', outcome='cured', credit='pending'), round_cure=cure,
            **({'verify': dict(ANSWER, votes=votes)} if votes else {}))
    return it['id']


def credit(stage, fid):
    """The credit step of `stage` on the round of `result` (S1fixre1 in place of S1fix): the item `fid` afterwards and its `reopen_credit`."""
    assert [x['id'] for x in closure.items(run) if (x.get('reopen') or {}).get('credit') == 'pending'] == [fid], 'the row did not make its case: its finding is not the one that waits'
    stage.credit(dict(result, until=time.time() + 600))
    it = next(x for x in closure.items(run) if x['id'] == fid)
    return it, it.get('reopen_credit') or {}


scheduler = lambda **cfg: reopen.Reopen(dict(RUN=run, CFG=dict(rj(run / 'config.json'), **cfg), SET=run / 'set', locked=locked, jprompt=lambda *a, **kw: 'prompt', CLOSURE=r.ns['CLOSURE']),      # noqa: E731
                                        types.SimpleNamespace(until=None, ask=lambda jobs: started.extend(jobs) or {}))
rows_of = lambda names: [dict(session=n, answer='cured') for n in names]      # noqa: E731

# 1. a whole `cured` record about the new lock whose votes are THE ROUND'S OWN SEATS is no outside answer: nothing is credited on it, the stage asks
own = waits('own1', 'the cup slides off the table', [dict(name=n, outcome='cured', reason='not to be seen any more') for n in ROUND])
it, c = credit(scheduler(), own)
assert reopen.record_lack(run, it['verify']) is None and [v['name'] for v in it['verify']['votes']] == it['round_cure']['by'] == ROUND and it['verify']['pin'] == 'file-of-S1fixre1', \
    'the row did not make its case: a whole cured record about the new lock and its file, by seats of the run that ended, which are the round\'s own'
assert (it['state'], it['by'], it['reopen']['credit']) == ('left', 'reopen', 'none') and 'closing' not in it, ('a cure was credited on the answer of the round\'s own seats', it['state'], it.get('closing'))
assert (c.get('how'), c.get('outcome'), c.get('by')) == ('seats', 'unverified', []) and 'short' not in c and 'unseated' not in c, ('the stage\'s own seats were to be asked', c)
# ... and the same record by two seats that are NOT the round's is a credit (the control of the three rows here: the number is 2)
out2 = waits('out2', 'the cup slides off the shelf', VOTES)
it, c = credit(scheduler(), out2)
assert (it['state'], it['by'], it['reopen']['credit']) == ('repair', 'reopen', 'verify') and it['closing']['by'] == OUTSIDE == c['by'] and c['need'] == 2, (it['state'], it.get('closing'), c)
print('credit, MADE UP: a whole cured record about the new lock by the round\'s own seats (%s) is no outside answer: %s is left, the stage\'s seats were to be asked; the same '
      'record by %s credits %s' % (' '.join(ROUND), own, ' '.join(OUTSIDE), out2), flush=True)

# 2. THE NUMBER is the first question's: with `closure_drop` 3 that record of TWO outside seats is not enough and not counted; it stays beside (`short`)
out3 = waits('out3', 'the cup slides off the sill', VOTES)
three = scheduler(closure_drop=3)
assert reopen.first_number(three.cfg) == 3
it, c = credit(three, out3)
assert it['verify'] == dict(ANSWER, votes=VOTES) and reopen.record_lack(run, it['verify']) is None and not set(OUTSIDE) & set(it['round_cure']['by']), 'the row did not make its case: the record that credited the control'
assert (it['state'], it['by'], it['reopen']['credit']) == ('left', 'reopen', 'none') and 'closing' not in it, ('with closure_drop 3 a cure was credited on two outside seats', it['state'], it.get('closing'))
assert (c.get('how'), c.get('need'), c.get('by')) == ('seats', 3, []), ('with closure_drop 3 the number of the credit is not three, or the stage\'s own seats were not to be asked', c)
assert 'short' in c, ('the record of fewer outside seats than the number is not kept beside (reopen_credit.short)', sorted(c))
assert c['short'] == dict(record='verify', by=OUTSIDE, votes=rows_of(OUTSIDE), need=3, question='Is this still to be seen?', pin='file-of-S1fixre1'), c['short']
print('credit, MADE UP: with closure_drop 3 the record of two outside seats that credited %s credits nothing: %s is left, the record stays beside (short: need %d)'
      % (out2, out3, c['short']['need']), flush=True)

# 3. THE GATE of the stage's own question: every answer says cured and the seats that say so are at least the number. The answers are MADE UP in the form
# owner_views.checks hands them back (that function keeps the worst answer of its votes and the stage fills the seats up to the number, so neither result
# comes out of the tree's own question: the gate is the stage's own reading of the votes, behind both)
mix, few = waits('mix1', 'the cup tips on the table'), waits('few1', 'the cup tips on the shelf')
vote = lambda k, out: dict(seat='review', model='codex', name='reopenclose1_9_%d' % k, answer=dict(outcome=out, reason='made up'))      # noqa: E731
MADE = {mix: [vote(0, 'cured'), vote(1, 'unverified')], few: [vote(2, 'cured')]}
checks, asked_of = reopen.owner_views.checks, []
reopen.owner_views.checks = lambda folder, rnd, points, *a, **kw: asked_of.extend(p['id'] for p in points) or {p['id']: dict(outcome='cured', reason='made up', votes=MADE[p['id']]) for p in points}
try:
    with closure.ledger(run) as d:               # (one at a time: `few` waits for its turn)
        next(x for x in d['items'] if x['id'] == few)['reopen']['credit'] = 'later'
    it, c = credit(scheduler(), mix)
    with closure.ledger(run) as d:
        next(x for x in d['items'] if x['id'] == few)['reopen']['credit'] = 'pending'
    it2, c2 = credit(scheduler(), few)
finally:
    reopen.owner_views.checks = checks
assert asked_of == [mix, few], ('the row did not make its case: the stage\'s own question was not put for the two', asked_of)
assert (it['state'], it['by'], it['reopen']['credit']) == ('left', 'reopen', 'none') and 'closing' not in it, ('a cure was credited although one of two outside answers does not say cured', it['state'], it.get('closing'))
assert (c['how'], c['outcome'], c['by'], c['cannot_tell']) == ('seats', 'unverified', ['reopenclose1_9_0', 'reopenclose1_9_1'], ['reopenclose1_9_1']) and \
    '1 of the 2 answers say cured (reopenclose1_9_0)' in c['reason'] and 'they are at least 2' in c['reason'], c
assert (it2['state'], it2['by'], it2['reopen']['credit']) == ('left', 'reopen', 'none') and 'closing' not in it2, ('a cure was credited on fewer outside seats than the number', it2['state'], it2.get('closing'))
assert (c2['how'], c2['outcome'], c2['by'], c2['need']) == ('seats', 'unverified', ['reopenclose1_9_2'], 2) and '1 of the 1 answers say cured (reopenclose1_9_2)' in c2['reason'] and \
    'they are at least 2' in c2['reason'], c2
print('credit, MADE UP answers of the stage\'s own question: "cured" with one of two votes that cannot tell credits nothing (%s: %s); "cured" on one vote alone credits nothing (%s: %s)'
      % (mix, c['reason'][:110], few, c2['reason'][:110]), flush=True)
off = reopen.Reopen(dict(RUN=run, CFG=dict(reopen_rounds=0), SET=run / 'set'), None)
assert off.late() == [] and off.end(dict(shots={})) is None, 'with the keys off the scene\'s end does something'
print('reopen_restate ok')
