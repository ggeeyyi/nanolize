# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Rule lines of the reopen stage (lanework/reopen.py, config `reopen_rounds`) that the other tests of the stage
did not hold by name: one row for each, the rule written before the row, and what the row would say with the line
taken out. Found by a reviewer who took one line out at a time (on an earlier version: 32 of 79 such changes
passed the stage's eleven tests). The stand-ins are those of _reopen_scene.py.

In process (no scene):
  X3   stage 5-reopen is a stage of the shots (common/runnames.py): between the fix stage and the look in the order
       in which a redo takes stages back
  T2   a round's session that did not end well is not admitted (Reopen.admit): no run of its program is asked
  T3   a session that left no program that compiles is not admitted: no run of it is asked
Whole scenes, side by side:
  onelock   T5   EVERY shot that depends on the data must lock cleanly on the trial version: with the new lock of
                 one of two shots failing a rule the round is not kept, though the other lock is clean
  heldmoved T15  a value the shot holds must not change with the data: the new lock of S1 reports another shutter
                 than the lock before, the module being the same: that lock is no lock of the round, not kept
  split     T12  EVERY seat must see the cure (checks/owner_views.py): one of the two seats of the finding still
                 sees it, the other sees it cured: still there, not kept
  nolock    T7   a finding of the order that no new lock shows: not kept. A CONSTRUCTED state (plug word
                 plantskipS2: the round makes the lock of one of two shots again), since in this tree every lock is
                 made again by a round of the data. TWO HOLDS stand behind each other here, and the row reads the
                 first before anything else of the scene: (1) this rule line of the stage (Reopen.trial: the round
                 is not kept); (2) the data lane's gate before the farm (lanework/simlane.py Sim.gate: a shot
                 that goes on was locked with another version of the data than the chosen one), which stops the
                 scene where the first is taken out. So the row's own assertion is on the round's record, and
                 the scene's end is asked only after it
  leftwork  T6   work that was written with the earlier version in view and that nothing can answer for: not kept.
                 The answer of Reopen.authors is CONSTRUCTED (plug word leftwork): this tree alone has no
                 dependency record; a tree that has one gives that answer itself
  unvtwo    T20  no further round after one that could not be checked: with two rounds allowed and seats that
                 cannot tell, one round is tried
  offmid    K9   a scene that has a reopen stage and the key off is refused: killed inside round 1, the key taken
                 out of its config, started again: it waits with the sentence, no farm, no film
  offkept   K9   the same after a round was kept: killed after the stage, the key taken out, started again: the
                 same sentence (the stage's record is there, and that hold comes first)
  offgone   K10  a scene whose data a kept round reopened and the key off is refused by the data lane itself
                 (lanework/simlane.py Sim.reopened, read wherever the chosen data is used). A CONSTRUCTED state:
                 as offkept, and the stage's record and the mark of its start are put aside by hand, so that the
                 stage's own hold has nothing to see (no program of this tree makes that state: redo.py does not
                 go back before the stage once the data was reopened). The rows on the function alone
                 (Sim.reopened) are section 5 of reopen_off.py: the choice as stage 2 made it passes; one with a
                 history or a version is refused by this sentence with the key off, and held by the lane's NEXT
                 hold (a history that is not whole) with the key on
  back      O9   the label of the fix author is checked on the lock of the version it was written about (the
                 elected one), not on the one that goes on
            R2, X3  redo.py --from 4-shots, in a scene whose round was not kept: the record of the stage, the
                 mark of its start and the folder of its rounds go aside with the shots; started again, the
                 stage is made again with a round of its own
Named rows in other tests: T14 (an answer of the check made again in no agreed form is unverified) reopen_credit
section 1; S7 (the farm's check is read whole only with nothing left unread) reopen_restate; T23 (`reopen_min` is the
stage's clock) reopen_credit `noclock` and reopen_seen `noclock`; a record changed between two steps (a file put
into, or written over in, the lock a round replaces, while the round's seats are asked) reopen_scene `newfile1`,
`newfile2`, `over2`."""
import json
import subprocess
import sys
import tempfile
import time
import types
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from _revise import root, rj, tree
from _reopen import ITEM, LABELLED, UPHELD, scene, ended, journal, st, ledger, going, farm, round_tasks, untouched

import c2vtree  # noqa: E402,F401
import evidence  # noqa: E402
import lib       # noqa: E402
import reopen    # noqa: E402
import runnames  # noqa: E402
import simlane   # noqa: E402

# ---------------------------------------------------------------- 1. in process
# X3. The stage is a stage of the shots: a scene that stops in it goes back to the shots (sched.py: `back`), and a redo from the shots
# or from the fix takes its record with them (redo.py takes every stage from the one named on, in this order)
order = list(runnames.STAGE_ORDER)
assert reopen.STAGE == '5-reopen' and reopen.STAGE in runnames.SHOT_STAGES and reopen.STAGE not in runnames.FARM_STAGES, runnames.SHOT_STAGES
assert order.index('5-fix') < order.index(reopen.STAGE) < order.index('5b-look') < order.index('6-farm'), order
print('X3: 5-reopen is a stage of the shots, after the fix and before the look: %s' % ' '.join(order[order.index('4-shots'):order.index('6-farm')]), flush=True)

# T2, T3. What the stage admits of the session of a round (Reopen.admit), before the scheduler runs the program it handed in
tmp = Path(tempfile.mkdtemp(prefix='reopen_rules-'))
asked = []                                       # the runs of a handed-in program the stage asked the lane for


def rerun(tag, out, submit_before=None):
    asked.append((tag, str(out)))
    raise AssertionError('the scheduler was asked to run the program of a session that is not admitted (%s)' % tag)


stage = reopen.Reopen(dict(RUN=tmp, CFG=dict(reopen_rounds=1, data=True, closure='report'), SET=tmp / 'set', S=tmp / 's', SIM=types.SimpleNamespace(rerun=rerun)), None)
stage.until = time.time() + 600
out = tmp / 's' / 'sim_re1' / 'work' / 'out'
out.mkdir(parents=True)
(out / simlane.PROGRAM).write_text('print("a program that compiles")\n')
assert lib.compiles(out / simlane.PROGRAM)
# T2: the session has no end record (it did not end), or one that says it failed: not admitted, whatever it left
assert stage.admit('sim_re1', 1) == dict(ok=False, why='the session did not end well') and asked == [], asked
(tmp / 'q' / 'done').mkdir(parents=True)
(tmp / 'tasks').mkdir()
lib.log = lambda *a, **kw: None                  # (the admission says in the scheduler's log why it rejects; there is no log here)
for rec in (dict(name='sim_re1', rc=1, kind='codex', question='q', generation='work'), dict(name='sim_re1', rc=0, lost=True, kind='codex', question='q', generation='work')):
    lib.write_json(tmp / 'q' / 'done' / 'sim_re1.json', rec)
    lib.write_json(tmp / 'tasks' / 'sim_re1.json', dict(name='sim_re1', kind='codex', question='q', dir=str(tmp / 's' / 'sim_re1')))
    assert stage.admit('sim_re1', 1) == dict(ok=False, why='the session did not end well') and asked == [], (rec, asked)
print('T2: a session of a round that has no end record, or one that says it failed or was lost, is not admitted, though it left a program that compiles; '
      'no run of that program is asked', flush=True)
# T3: the session ended well (the admission of the tree says so) and left no program that compiles: not admitted
_admit, evidence.admit = evidence.admit, lambda d, *a, **kw: True
try:
    for text in ('def broken(:\n', None):
        if text is None:
            (out / simlane.PROGRAM).unlink()
        else:
            (out / simlane.PROGRAM).write_text(text)
        assert stage.admit('sim_re1', 1) == dict(ok=False, why='it left no out/%s that compiles' % simlane.PROGRAM) and asked == [], (text, asked)
finally:
    evidence.admit = _admit
print('T3: a session that ended well and left a %s that does not compile, or none, is not admitted; no run of it is asked' % simlane.PROGRAM, flush=True)

# K10. The data lane's own hold (Sim.reopened, read by Sim.pin wherever the chosen data is used). Its rows on the function alone are
# section 5 of reopen_off.py; the scene `offgone` below holds it in a whole scene, by this sentence
OFF = 'reopen_rounds was switched off after the data of this scene was reopened'

# ---------------------------------------------------------------- 2. the scenes are started, side by side
base = root('reopen_rules')
ONE, TWO = dict(reopen_rounds=1), dict(reopen_rounds=2)
KILLED = 'reopencheck1_1_0'                      # offmid: the scheduler is killed when the first seat of round 1 has answered
JOBS = dict(onelock=dict(config=ONE, case='both ruleS2'), heldmoved=dict(config=ONE, case='heldS1'), split=dict(config=ONE, case='nolabel seatlabel twoseats still checkone'),
            nolock=dict(config=ONE, case='both plantskipS2'), leftwork=dict(config=ONE, case='leftwork'), unvtwo=dict(config=TWO, case='unverified'),
            back=dict(config=ONE, case='still', more=dict(LABEL=json.dumps(UPHELD))))


def without_key(n, kill, aside=False):
    """A scene with a round allowed, killed at `kill`; then `reopen_rounds` is taken out of its config and it is
    started again. aside (a constructed state): the stage's record and the mark of its start are put aside by hand
    before the second start. Returns (exit code and output of the first start, of the second, what was there in
    between)."""
    run = base / n
    first = scene(run, ONE, kill=kill)
    cfg = rj(run / 'config.json')
    had = cfg.pop('reopen_rounds', None)
    between = dict(key=had, stage=(run / 'stage' / '5-reopen.json').is_file(), start=(run / 'stage' / '.5-reopen.start').is_file(),
                   version=(rj(run / 'data' / 'choice.json') or {}).get('version'), tasks=round_tasks(journal(run)))
    (run / 'config.json').write_text(json.dumps(cfg))
    if aside:
        (run / 'constructed').mkdir()
        for name in ('5-reopen.json', '.5-reopen.start'):
            (run / 'stage' / name).rename(run / 'constructed' / name)
    # (a tree with the label check: its stand-in is in place for the second start too, as for the first)
    second = scene(run, None, more=dict(LABEL=json.dumps(UPHELD)) if LABELLED else None)
    return first, second, between


with ThreadPoolExecutor(10) as pool:
    jobs = {n: pool.submit(scene, base / n, **kw) for n, kw in JOBS.items()}
    off = dict(offmid=pool.submit(without_key, 'offmid', KILLED), offkept=pool.submit(without_key, 'offkept', 'before_5b-look'),
               offgone=pool.submit(without_key, 'offgone', 'before_5b-look', True))
    got = {n: f.result() for n, f in jobs.items()}
    off = {n: f.result() for n, f in off.items()}
for n in JOBS:
    if n != 'nolock':                            # (T7: the row reads the round's record first, and asks for the scene's end after it)
        ended(base / n, *got[n])
print('%d scenes ended, 3 were stopped and started again without the key; nolock is read at its row' % (len(JOBS) - 1), flush=True)


def not_kept(n, words, cls, rounds=1, fid=ITEM):
    """A scene whose round(s) were not kept: nothing of the data changed, the fix stage's locks go to the farm, the
    finding is left by the stage with the round's reason and its class. Returns (run, journal, stage record, the
    last trial, the item)."""
    run = base / n
    t, re_, went = journal(run), st(run, '5-reopen'), going(run)
    pin = untouched(run)
    assert len(re_['trials']) == rounds and not [x for x in re_['trials'] if x['kept']], (n, [(x['round'], x['kept'], x['why']) for x in re_['trials']])
    tr = re_['trials'][-1]
    assert words in tr['why'] and re_['shots'] == {} and re_['cured'] == [] and re_['pending'] == [] and re_['data'] == dict(version=1, pin=pin), (n, tr['why'], re_['shots'])
    assert re_['final'] == st(run, '5-fix')['shots'] and farm(run) == went and not [g for g in rj(run / 'farm/plan.json')['groups'] if 're1' in g['blend']], (n, farm(run), went)
    it = ledger(run)[fid]
    assert (it['state'], it['by'], it['open_reason']['class']) == ('left', 'reopen', cls) and words in it['why'] and 'closing' not in it and 'evidence' not in it, (n, it['open_reason'], it['why'])
    assert it['reopen']['decision'] == 'reverted' and fid in json.dumps(rj(run / 'film/delivery.json')), (n, it['reopen'])
    return run, t, re_, tr, it


# ---------------------------------------------------------------- T5
run, t, re_, tr, it = not_kept('onelock', 'a dependent shot did not lock cleanly', 'upstream_refused')
mine = round_tasks(t)
assert sorted(x for x in mine if x.startswith('lock_')) == sorted('lock_%sre1' % v for v in going(run).values()) and len(tr['locks']) == 2, (mine, sorted(tr['locks']))
assert 'S2: ' in tr['why'] and 'camera_ok' in tr['why'] and 'S1: ' not in tr['why'] and not tr['locks']['S1'].get('why') and tr['locks']['S2']['why'], (tr['why'], tr['locks'])
assert not [x for x in mine if x.startswith('reopencheck')] and not tr.get('checks'), ('a seat was asked of a round with a shot that did not lock', mine)
print('onelock    T5: the new lock of S2 fails a rule the lock before held and the new lock of S1 is clean: no seat is asked, the round is not kept (%s)' % tr['why'][:200], flush=True)

# ---------------------------------------------------------------- T15
run, t, re_, tr, it = not_kept('heldmoved', 'a dependent shot did not lock cleanly', 'upstream_refused')
row = tr['locks']['S1']
new = rj(run / 's' / ('lock_%sre1' % going(run)['S1']) / 'work/out/check/check.json')
MOVED = 'the shutter is %s, was null' % json.dumps(new['shutter']['now'])
assert row.get('held') == [MOVED] and row.get('why') == 'a value the shot holds changed with the data: ' + MOVED and 'moved' not in row, (tr['why'], tr['locks'], tr.get('asked'))
assert 'S1: a value the shot holds changed with the data' in tr['why'] and not [x for x in round_tasks(t) if x.startswith('reopencheck')], tr['why']
assert new['rules_failed'] == [] and new['shutter']['now']['on'] is True and 'shutter' not in rj(run / 's' / ('lock_' + going(run)['S1']) / 'work/out/check/check.json'), new['rules_failed']
assert not tr['locks']['S2'].get('why') and not tr['locks']['S2'].get('held'), tr['locks']['S2']      # (the other shot's lock is admitted and holds what it held)
print('heldmoved  T15: the new lock of S1 fails no rule and reports another shutter than the lock before, from the same module: %s; not kept' % row['why'], flush=True)

# ---------------------------------------------------------------- T12
SEAT = 'review:S1:sway'                              # (the plug's item that names two seats: seatlabel twoseats)
run, t, re_, tr, it = not_kept('split', 'still there', 'still', fid=SEAT)
c = tr['checks'][SEAT]
seats = sorted(x for x in round_tasks(t) if x.startswith('reopencheck'))
said = {v['name']: (v.get('answer') or {}).get('outcome') for v in c['votes']}
assert seats == ['reopencheck1_1_0', 'reopencheck1_1_1'] and len(it['seats']) == 2 and re_['ordered'] == [SEAT], (seats, it.get('seats'), re_['ordered'])
assert said == {'reopencheck1_1_0': 'still there', 'reopencheck1_1_1': 'cured'} and c['outcome'] == 'still there', c
print('split      T12: %s sees the finding still there and %s sees it cured: still there, the round is not kept' % tuple(seats), flush=True)

# ---------------------------------------------------------------- T7 (a constructed state)
TWO_ID = 'review:S2:motion1'
# The row's own assertion, before anything else of the scene is read: the round is NOT KEPT, by this rule's words. With the rule line out
# the round is kept (the seats saw the finding of the shot that was locked again cured), and the scene is then stopped by another hold,
# the data lane's gate before the farm; that is not the outcome this row holds, and the scene's end is asked only below
re7 = st(base / 'nolock', '5-reopen')
assert [(x['round'], x['kept']) for x in re7['trials']] == [(1, False)] and 'no new lock shows ' + TWO_ID in re7['trials'][0]['why'], \
    ('T7: a round that made no new lock for a finding of its order was kept, or not refused by this rule', [(x['round'], x['kept'], x['why']) for x in re7['trials']])
ended(base / 'nolock', *got['nolock'])
run, t, re_, tr, it = not_kept('nolock', 'no new lock shows ' + TWO_ID, 'upstream_refused')
assert sorted(tr['locks']) == ['S1'] and not tr['locks']['S1'].get('why') and sorted(re_['ordered']) == sorted([ITEM, TWO_ID]), (sorted(tr['locks']), re_['ordered'])
assert sorted(tr['checks']) == [ITEM] and tr['checks'][ITEM]['outcome'] == 'cured', ('the finding of the shot that was locked again was put to its seats', tr['checks'])
two = ledger(run)[TWO_ID]
assert (two['state'], two['by']) == ('left', 'reopen') and 'closing' not in two and 'no new lock shows' in two['why'], two
print('nolock     T7: the round made the lock of S1 again and not of S2 (constructed); the seats saw %s cured on it, and no new lock shows %s: not kept, both left' % (ITEM, TWO_ID),
      flush=True)

# ---------------------------------------------------------------- T6 (a constructed answer of Reopen.authors)
run, t, re_, tr, it = not_kept('leftwork', 'not verified on the new version: task:S1a', 'upstream_refused')
assert tr['deps']['checked'] is True and [x['result'] for x in tr['deps']['left']] == ['task:S1a'] and 'left no program' in tr['why'], tr['deps']
assert not [x for x in round_tasks(t) if x.startswith('reopencheck')] and not tr.get('checks'), 'a seat was asked of a round that keeps work nothing answers for'
assert sorted(x for x in round_tasks(t) if x.startswith('lock_')) == sorted('lock_%sre1' % v for v in going(run).values()), round_tasks(t)
print('leftwork   T6: the locks were made again and one author below a shot that goes on is left with nothing that answers for its work (constructed): '
      'no seat is asked, the round is not kept (%s)' % tr['why'][:160], flush=True)

# ---------------------------------------------------------------- T20
run, t, re_, tr, it = not_kept('unvtwo', 'worsened or could not be checked', 'unverified')
assert re_['rounds'] == 2 and tr['round'] == 1 and tr['checks'][ITEM]['outcome'] == 'unverified' and not (run / 'reopen/r2').exists() and 'sim_re2' not in t, (re_['rounds'], sorted(round_tasks(t)))
print('unvtwo     T20: two rounds allowed, the seats of round 1 cannot tell: no second round is tried (%s)' % ' '.join(round_tasks(t)), flush=True)


# ---------------------------------------------------------------- K9, K10: the key taken out between two starts
def refused(n, sentence, kept):
    (rc0, out0), (rc, out), was = off[n]
    run = base / n
    said = out + ''.join((run / f).read_text() for f in ('sched.log', 'blocked.json', 'failed.flag') if (run / f).is_file())
    assert rc0 == -9 and was['key'] == 1 and was['start'] and was['version'] == (2 if kept else None) and was['stage'] is kept, (n, rc0, was, out0[-1500:])
    assert sentence in said, (n, 'the start without the key did not say it', rc, said[-2500:])
    assert not (run / 'stage/6-farm.json').exists() and not (run / 'film/delivery.json').exists() and not (run / 'stop.flag').exists(), (n, 'the scene went on without the key', rc)
    assert round_tasks(journal(run)) == was['tasks'] and (rj(run / 'data/choice.json') or {}).get('version') == was['version'], (n, 'the start without the key made something of a round')
    return rc, was


rc, was = refused('offmid', 'the scene has a reopen stage but reopen_rounds is off', False)
assert KILLED in was['tasks'] and (base / 'offmid' / 'reopen/r1').is_dir() and not (base / 'offmid' / 'reopen/r1/round.json').exists(), was
print('offmid     K9: killed inside round 1 (%d tasks of the round handed out, no record of it yet), started again without the key: refused (exit %s), no farm, no film: '
      '"the scene has a reopen stage but reopen_rounds is off"' % (len(was['tasks']), rc), flush=True)
rc, was = refused('offkept', 'the scene has a reopen stage but reopen_rounds is off', True)
print('offkept    K9: killed after the stage kept a round (version 2 of the data), started again without the key: refused (exit %s), no farm, no film, '
      'by the same sentence: the stage\'s record is there' % rc, flush=True)
rc, was = refused('offgone', OFF, True)
assert not (base / 'offgone' / 'stage/5-reopen.json').exists() and (base / 'offgone' / 'constructed/5-reopen.json').is_file(), 'the constructed state is not the one meant'
print('offgone    K10: as offkept, and the stage\'s record and the mark of its start put aside by hand (constructed): the data lane itself refuses (exit %s), '
      'no farm, no film: "%s"' % (rc, OFF), flush=True)

# ---------------------------------------------------------------- O9, then R2 and X3 on the same scene
run, t, re_, tr, it = not_kept('back', 'still there', 'still')
log = got['back'][1] + (run / 'sched.log').read_text()      # (what the scheduler printed and its log: the stand-in's line is in one of them)
on, of = going(run)['S1'], it['version']
assert of != on and (run / 's' / ('lock_' + of)).is_dir(), ('the finding was written about the version that goes on: the row shows nothing', of, on)
assert 'stand-in label check: the items of S1, asked on the lock lock_%s' % of in log and 'asked on the lock lock_%s' % on not in log, [ln[-200:] for ln in log.splitlines() if 'stand-in label check' in ln]
assert it['reopen_label']['verdict'] == 'upheld' and it['reopen_label']['standin'] is False, it['reopen_label']
print('back       O9: the label of %s, written about %s, was checked on the lock of %s, not on %s, which goes on' % (ITEM, of, of, on), flush=True)
born = {n: t[n]['born'] for n in round_tasks(t)}
record = (run / 'reopen/r1/round.json').read_bytes()
p = subprocess.run([sys.executable, str(tree / 'redo.py'), str(run), '--from', '4-shots'], capture_output=True, text=True)
assert p.returncode == 0 and not (run / 'stage/4-shots.json').exists() and (run / 'stage/3-look.json').exists(), p.stdout + p.stderr
aside = sorted(run.glob('redo-*'))[-1]
# X3: the stage is taken back with the shots: its record and the mark of its start
assert not (run / 'stage/5-reopen.json').exists() and not (run / 'stage/.5-reopen.start').exists() and (aside / 'stage/5-reopen.json').is_file(), \
    ('the record of the reopen stage stayed when the shots were taken back', sorted(q.name for q in (run / 'stage').iterdir()))
# R2: ... and the folder of its rounds, which kept nothing: whole, and aside
assert not (run / 'reopen').exists() and (aside / 'reopen/r1/round.json').read_bytes() == record and (aside / 'reopen/input.json').is_file(), \
    ('the rounds of the stage stayed when the stage was taken back', sorted(q.name for q in aside.iterdir()))
assert not [n for n in born if (run / 'tasks' / (n + '.json')).exists()], 'a task of the round stayed in the journal'
ended(run, *scene(run, ONE, case='still', more=dict(LABEL=json.dumps(UPHELD))))
t2, again = journal(run), st(run, '5-reopen')
assert sorted(round_tasks(t2)) == sorted(born) and all(t2[n]['born'] > born[n] for n in born), 'the round of the stage made again is not a round of its own'
assert len(again['trials']) == 1 and again['trials'][0]['kept'] is False and 'still there' in again['trials'][0]['why'] and (run / 'reopen/r1/round.json').is_file(), again['trials']
assert ledger(run)[ITEM]['state'] == 'left' and ledger(run)[ITEM]['by'] == 'reopen' and untouched(run), ledger(run)[ITEM]
print('back       R2, X3: redo --from 4-shots took the record of the stage, the mark of its start and the folder of its rounds aside (%s); started again, the stage '
      'was made again with a round of its own (%s), not kept as before' % (aside.name, ' '.join(sorted(born))), flush=True)
print('reopen_rules ok')
