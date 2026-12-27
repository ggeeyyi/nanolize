# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A record of the reopen stage that is CHANGED BETWEEN TWO STEPS stops the scene, by the sentence of the hold that
reads it (lanework/reopen.py: Reopen.recover, Reopen.commit, Reopen.verify, Reopen.after). Whole scenes with
stand-in sessions (_scene.py, _reopen_scene.py), side by side.

Every scene is started with one round allowed and KILLED at a step; then ONE record or copy of the run is changed by
hand; then the scene is started again. A row reads its own case first (the scene was killed where it says, and the
state between the two starts is the one it names), then that the second start WAITS (RUN/blocked.json, no failure
flag, no farm, no film) with the sentence of the hold of that row, and then what the stop left of the data.
The holds were found unheld by an independent review that took one line out at a time (on two earlier versions:
"no test of anybody changes a record or a copy between two steps"); its names are in front of the rows.

  killed before the stage's record is written (before_5-reopen): the round is recorded, the stage is not
    roundkept    C3  a round that was NOT kept (its seats still see the finding) is written `kept` in its record,
                     the receipt as it was: "changed reopen round: reopen/r1/round.json". The row holds that the
                     data is still the version stage 2 chose, byte for byte: with the hold out, the changed record
                     is COMMITTED before the next hold reads it
    roundfiles   C2  a file of the version a KEPT round staged (RUN/reopen/r1/version) is written over after the
                     round was recorded and committed: "the version a reopen round made changed". The staged
                     folder is held to the round's record BEFORE the lane takes it over once more (Reopen.commit,
                     then Sim.adopt), and the row holds what that means: after the stop the choice is, byte for
                     byte, the choice of before the second start (the version the round made, its recorded
                     files), RUN/data/chosen holds those files, and the changed files are in NO version (with the
                     hold after the adoption alone they became version 3 of the choice before the scene stopped)
    fixlock      I3  the saved file of the lock of the version that GOES ON for S1 (the one the fix stage sent on;
                     no round was kept) is written over before the stage is made again: "lost the lock of the
                     version that goes on: S1". The stage begins by reading the lock of every version that goes
                     on; one that is no valid lock any more stops the scene before a round is read or made
  killed after the stage (before_5b-look): the stage's record is written, the finding was credited
    newlock      C4  the saved file of the NEW lock of S1 is written over: "changed lock or data inputs for S1"
    stagerecord  C5  one field of stage/5-reopen.json is changed, the receipt as it was: "changed reopen record"
    fixrow       C6  a row of stage/5-fix.json (the record the reopen stage read) gets a field more: "changed
                     versions after the reopen stage"
    fixversion   C7  the version stage/5-fix.json names for S1 is changed: "changed version before the reopen
                     stage: S1"
    setnote      I2  a file of the set that the new lock took (RUN/set/base.py) gets one line more; the new lock,
                     its proof and its own record of inputs are as they were: "changed lock or data inputs for S1".
                     A lock that goes on is held, at every start, to what the set gives NOW (docs/REOPEN.md, "What
                     a lock means with the key on": only a lock on what is in use may go to the finishes and the farm)

The same holds on the functions alone, and those no single change of a record reaches in a whole scene (C8, C9,
C10: the farm's two readings; L4, L5, L9: the lane's copies), are tests/more/reopen_holds.py; the lane's hold on
its history (L2, L3) is section 5 of tests/more/reopen_off.py; a file put into, written over in or taken away
from the lock a round replaced, and the hold before the farm (N61, N63), are part 5 of tests/more/reopen_scene.py.
NOT made by any row: a stop INSIDE Sim.adopt between the copy of the earlier version and the choice (the row L4
of reopen_holds.py constructs the state it leaves)."""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from _revise import root, rj
from _reopen import ITEM, scene, st, ledger, untouched

import c2vtree  # noqa: E402,F401
import simlane  # noqa: E402

base = root('reopen_changed')
ONE = dict(reopen_rounds=1)
BEFORE_STAGE, AFTER_STAGE = 'before_5-reopen', 'before_5b-look'


def roundkept(run):
    p = run / 'reopen/r1/round.json'
    rec = rj(p)
    was = rec['result']['kept']
    rec['result']['kept'] = True
    p.write_text(json.dumps(rec))
    return dict(was=was)


def roundfiles(run):
    to = rj(run / 'reopen/r1/round.json')['result']['to']
    f = run / to['folder'] / 'data' / 'events.jsonl'
    f.write_text(f.read_text() + '{"written": "over, after the round was recorded"}\n')
    return dict(folder=to['folder'], pin=simlane.pinmap(run / to['folder']), recorded=to['pin'])


def newlock(run):
    blend = Path(st(run, '5-reopen')['final']['S1']['blend'])
    blend.write_bytes(blend.read_bytes() + b'more')
    return dict(blend=str(blend))


def stagerecord(run):
    p = run / 'stage/5-reopen.json'
    rec = rj(p)
    was = rec['rounds']
    rec['rounds'] = was + 6
    p.write_text(json.dumps(rec))
    return dict(was=was)


def fixrow(run):
    p = run / 'stage/5-fix.json'
    rec = rj(p)
    rec['shots']['S2']['changed_by_hand'] = True
    p.write_text(json.dumps(rec))
    return {}


def fixversion(run):
    p = run / 'stage/5-fix.json'
    rec = rj(p)
    was = rec['shots']['S1']['version']
    rec['shots']['S1']['version'] = was + 'x'
    p.write_text(json.dumps(rec))
    return dict(was=was)


def fixlock(run):
    f = st(run, '5-fix')['shots']['S1']
    blend = Path(f['dir']) / 'scene_s1.blend'
    assert blend.is_file(), ('the scene did not make its case: no saved file of the lock that goes on for S1', f['version'], f['dir'])
    blend.write_bytes(blend.read_bytes() + b'more')
    return dict(version=f['version'], blend=str(blend))


def setnote(run):
    f = run / 'set' / 'base.py'
    was = f.read_text()
    f.write_text(was + '# one line more, written into the set after the reopen stage\n')
    return dict(file='set/base.py', bytes=len(was), lock=st(run, '5-reopen')['final']['S1']['version'])


def changed(n, kill, change, case=''):
    """One scene: started with a round allowed and killed at `kill`; one record is changed by hand (change(run):
    what the row needs of it); started again. Returns (exit code and output of the first start, of the second,
    the state between the two)."""
    run = base / n
    first = scene(run, ONE, kill=kill, case=case)
    between = dict(stage=(run / 'stage' / '5-reopen.json').is_file(), look=(run / 'stage' / '5b-look.json').is_file(),
                   round=dict((rj(run / 'reopen/r1/round.json') or {}).get('result') or {}), choice=rj(run / 'data/choice.json') or {})
    between['made'] = change(run)
    between['data'] = (run / 'data/choice.json').read_bytes()
    second = scene(run, ONE, case=case)
    return first, second, between


JOBS = dict(roundkept=(BEFORE_STAGE, roundkept, 'still'), roundfiles=(BEFORE_STAGE, roundfiles, ''), newlock=(AFTER_STAGE, newlock, ''),
            stagerecord=(AFTER_STAGE, stagerecord, ''), fixrow=(AFTER_STAGE, fixrow, ''), fixversion=(AFTER_STAGE, fixversion, ''),
            fixlock=(BEFORE_STAGE, fixlock, 'still'), setnote=(AFTER_STAGE, setnote, ''))
with ThreadPoolExecutor(6) as pool:
    jobs = {n: pool.submit(changed, n, *a) for n, a in JOBS.items()}
    made = {n: f.result() for n, f in jobs.items()}
print('%d scenes were killed at a step, one record or copy of each was changed, and each was started again' % len(JOBS), flush=True)

FAILED = []


def check(fn):
    try:
        fn()
    except Exception:
        import traceback
        FAILED.append((fn.__name__, traceback.format_exc()))
    return fn


def waits(n, sentence, kept):
    """The row's own case (the scene was killed at its step, in the state the row names), then: the second start
    waits with the sentence of this row's hold; no failure, no farm, no film. Returns (run, the reason, the state
    between the two starts)."""
    run, kill = base / n, JOBS[n][0]
    (rc1, out1), (rc, out), between = made[n]
    name = kill[len('before_'):] + '.json'
    assert rc1 != 0 and 'KILL before ' + name in out1 and between['stage'] is (kill == AFTER_STAGE) and not between['look'], (
        n, 'the scene did not make its case: killed just before %s was written' % name, rc1, between['stage'], out1[-1500:])
    assert between['round'].get('kept') is kept and between['choice'].get('version', 1) == (2 if kept else 1), (
        n, 'the scene did not make its case: a round that was %s before the record was changed' % ('kept' if kept else 'not kept'), between['round'].get('why'), between['choice'].get('version'))
    mark = rj(run / 'blocked.json')
    assert rc != 0 and mark and not (run / 'failed.flag').exists(), (n, 'the second start did not wait: it went on, or it failed', rc, (run / 'failed.flag').exists(), out[-3000:])
    assert sentence in mark['reason'], (n, 'the scene was stopped by another hold than this row\'s ("%s")' % sentence, mark['reason'])
    assert not (run / 'stage/6-farm.json').exists() and not (run / 'farm/plan.json').exists() and not (run / 'film/film_1080.mp4').exists(), (n, 'a farm or a film was made of a scene that stopped')
    return run, mark['reason'], between


@check
def c3_roundkept():
    run, why, between = waits('roundkept', 'changed reopen round: reopen/r1/round.json', kept=False)
    assert between['made'] == dict(was=False), between['made']
    # the data is what stage 2 chose, in every place: the changed record was not committed
    assert (run / 'data/choice.json').read_bytes() == between['data'], 'C3: a round that was not kept, written `kept` by hand, was committed: the choice of the data changed'
    untouched(run)
    assert not (run / 'stage/5-reopen.json').exists() and ledger(run)[ITEM]['state'] != 'repair', 'the stage was recorded, or the finding closed, in a scene that stopped'
    print('roundkept   C3: a round that was not kept, written `kept` in its record between the round and the stage\'s record: the scene waits (%s); the data is the version '
          'stage 2 chose, byte for byte' % why[:60], flush=True)


@check
def c2_roundfiles():
    run, why, between = waits('roundfiles', 'the version a reopen round made changed', kept=True)
    m = between['made']
    assert m['pin'] != m['recorded'] and simlane.whole(m['pin']), ('the scene did not make its case: the staged version changed, and still the four files', m)
    assert not (run / 'stage/5-reopen.json').exists(), 'the stage was recorded in a scene that stopped'
    now, kept = rj(run / 'data/choice.json'), run / 'data/versions'
    whole = {p.name: simlane.pinmap(p) for p in sorted(kept.iterdir())} if kept.is_dir() else {}
    first = st(run, '2-build')['data']['pin']
    # THE HOLD COMES BEFORE THE ADOPTION: nothing of the data moved in the scene that stopped. The choice is the one of before the second
    # start, byte for byte: the version the round made (2), with the files the round recorded ...
    assert (run / 'data/choice.json').read_bytes() == between['data'] and now.get('version') == 2 and now.get('pin') == m['recorded'], (
        'C2: the changed files of a staged version were made a further version of the choice before the scene stopped', now.get('version'),
        'the choice names the changed files' if now.get('pin') == m['pin'] else 'the choice names other files than the round recorded', sorted(whole))
    # ... the data in use is those files, and the changed files are in no version: not the chosen one, not a kept one
    assert simlane.pinmap(run / 'data/chosen') == m['recorded'], 'C2: the data in use (RUN/data/chosen) is not the version the round recorded'
    assert whole == dict(v1=first) and m['pin'] not in list(whole.values()), ('C2: a version was put aside, or the changed files were kept as one, in a scene that stopped', sorted(whole))
    assert rj(run / 'reopen/r1/round.json')['result'] == between['round'], 'the stop changed the round\'s record'
    print('roundfiles  C2: a file of the version a kept round staged, written over between the round\'s record and the stage\'s: the scene waits (%s) BEFORE the lane takes '
          'the folder over: the choice is byte for byte the one of before (version %s, the round\'s recorded files), data/chosen holds them, and the changed files are in no '
          'version (data/versions: %s)' % (why[:60], now.get('version'), ', '.join(sorted(whole))), flush=True)


def after_stage(n, sentence):
    run, why, between = waits(n, sentence, kept=True)
    # nothing of the data moved in the scene that stopped, and the round's record is as it was
    assert (run / 'data/choice.json').read_bytes() == between['data'] and rj(run / 'reopen/r1/round.json')['result'] == between['round'], (n, 'the stop changed the data or the round\'s record')
    return run, why, between


@check
def c4_newlock():
    run, why, between = after_stage('newlock', 'changed lock or data inputs for S1')
    assert Path(between['made']['blend']).name.startswith('scene_s1') and 're1' in between['made']['blend'], between['made']
    print('newlock     C4: the saved file of the new lock of S1, written over after the stage: the scene waits (%s)' % why[:60], flush=True)


@check
def c5_stagerecord():
    run, why, between = after_stage('stagerecord', 'changed reopen record')
    assert between['made'] == dict(was=1) and st(run, '5-reopen')['rounds'] == 7, between['made']
    print('stagerecord C5: one field of stage/5-reopen.json changed, the receipt as it was: the scene waits (%s)' % why[:60], flush=True)


@check
def c6_fixrow():
    run, why, between = after_stage('fixrow', 'changed versions after the reopen stage')
    print('fixrow      C6: a row of stage/5-fix.json changed after the reopen stage had read it: the scene waits (%s)' % why[:60], flush=True)


@check
def c7_fixversion():
    run, why, between = after_stage('fixversion', 'changed version before the reopen stage: S1')
    assert st(run, '5-fix')['shots']['S1']['version'] == between['made']['was'] + 'x', between['made']
    print('fixversion  C7: the version stage/5-fix.json names for S1 changed after the reopen stage: the scene waits (%s)' % why[:60], flush=True)


@check
def i3_fixlock():
    run, why, between = waits('fixlock', 'lost the lock of the version that goes on: S1', kept=False)
    m = between['made']
    assert m['version'] == st(run, '5-fix')['shots']['S1']['version'] and Path(m['blend']).parent.parent.parent.name == 'lock_' + m['version'], m
    # nothing was read or made of a round, the stage is not recorded, the data is what stage 2 chose, the finding is not closed
    assert not (run / 'stage/5-reopen.json').exists() and rj(run / 'reopen/r1/round.json')['result'] == between['round'], \
        'the stage was recorded, or the round\'s record changed, in a scene that stopped'
    assert (run / 'data/choice.json').read_bytes() == between['data'] and ledger(run)[ITEM]['state'] != 'repair', 'the data moved, or the finding was closed, in a scene that stopped'
    untouched(run)
    print('fixlock     I3: the saved file of %s, the lock that goes on for S1, written over between the round\'s record and the stage\'s: the scene waits (%s) when the stage '
          'begins again; no stage record, the data is the version stage 2 chose' % (m['version'], why[:60]), flush=True)


@check
def i2_setnote():
    run, why, between = after_stage('setnote', 'changed lock or data inputs for S')
    m = between['made']
    new = st(run, '5-reopen')['final']['S1']
    # the row's own case: only the set changed. The new lock is the one the stage recorded, with its saved file and its proof as they were
    text = (run / m['file']).read_text()
    assert m['lock'] == new['version'] and new['version'].endswith('re1') and text.endswith('after the reopen stage\n') and len(text) > m['bytes'], m
    assert 'for S1' in why or 'for S2' in why, why
    print('setnote     I2: one line more in %s, a file the new lock %s took, after the stage: the scene waits (%s): a lock that goes on is held to what the set gives now'
          % (m['file'], m['lock'], why[:60]), flush=True)


for name, text in FAILED:
    print('FAILED %s\n%s' % (name, text), flush=True)
assert not FAILED, [name for name, _ in FAILED]
print('reopen_changed ok')
