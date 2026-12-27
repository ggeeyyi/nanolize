# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The holds of the reopen stage and of the data lane on their own records and copies, ON THE FUNCTIONS ALONE
(lanework/reopen.py: minutes, Reopen.name, Reopen.before, Reopen.commit; lanework/simlane.py: Sim.adopt,
Sim.stage_version). In
this process: no scene, no scheduler, no session. Every row says the rule before it and names the sentence the
hold says; a row reads every way out of the function (what it returns, or the class and the sentence of what it
raises), so that a hold that is taken out is seen at the row's own assertion and not by an exception of the test.

Found by a reviewer who took one line out at a time (on an earlier version: 20 of 139 such changes passed the
stage's sixteen tests). The rows here, with the reviewer's names:
  N71, N72   what the default clock of the stage is made of (reopen.minutes): the seats of the first question
             once, and for every round its session, the run of its program, the author asked again, its slowest
             lock, its seats TWICE and the close look; `reopen_min` in its place where the key is set
  C8         the name of the version that goes to the farm (Reopen.name): the lock a kept round made again, and
             only where the fix record still names the version that round replaced and the stage ran in this
             process; anything else: "lost reopen decision"
  C9, C10    the lock the evidence of the fix stage belongs to (Reopen.before): the lock the round replaced, and
             only after the new lock was held to the round's record (the lock before still valid; the record's
             lock, its proof, its recorded inputs; no rule the lock before passed that the new one fails):
             anything else: "changed reopen evidence for <shot>"
  L5         a kept round takes the version in use aside before it names the new one (Sim.adopt): a chosen folder
             that is no longer what the choice names is not copied, the scene is refused, nothing is written
  L4         ... and a kept copy that is not that version (a copy a stop left, changed since) is refused before
             the choice names the new version
  L9         the trial version of a round is laid from the files that were admitted (Sim.stage_version): where a
             file changed after its digest was taken, no version is laid
  C2         a kept round's version is taken over only where the folder the round staged is, file for file, what
             the round recorded, and that is held BEFORE the lane takes the folder over (Reopen.commit, then
             Sim.adopt): a file changed between the round's record and the commit, or between a commit and a
             commit made again, stops the scene with nothing of the data moved. The hold after the adoption
             stays for what the folder cannot show: a choice that names another version number than the round
             recorded (a constructed state: another record replaced the choice meanwhile)
The same holds in whole scenes, with ONE record changed by hand between two steps of a scene that was stopped and
started again, are tests/more/reopen_changed.py (C2 to C7); the lane's hold on a history that is not whole or that
no kept round made (L2, L3) is section 5 of tests/more/reopen_off.py.

What these rows do NOT show: that the scheduler calls the functions where it should (farm_inputs: sched.py; the
scenes of reopen_scene.py and reopen_changed.py go through them), and the scheduler's guard of its ownership of a
run (lib.guard), which this process replaces by nothing (no scheduler runs here)."""
import json
import tempfile
from pathlib import Path

from _revise import tree  # noqa: F401

import c2vtree  # noqa: E402,F401
import lib      # noqa: E402
import reopen   # noqa: E402
import simlane  # noqa: E402


class Refused(Exception):
    """What the scheduler gives a lane to stop a scene with (sched.py Refused): the stand-in of these rows."""


def way_out(fn, *a, **kw):
    """Every way out of a function: ('returns', what) or (the class of what it raises, its sentence)."""
    try:
        return 'returns', fn(*a, **kw)
    except Exception as e:                           # (read whole: a row says which way out it holds)
        return type(e).__name__, str(e)


# ---------------------------------------------------------------- 1. N71, N72: what the default clock is made of
CLOCK = dict(reopen_rounds=3, judge_min=3, sim_min=5, sim_run_min=7, lock_min=11, fix_min=13)
# the seats of the first question once (2 x judge_min: the seats, and the further seats where a finding has fewer than the number), then for
# each of the 3 rounds: the session 5, its program's run 7, the author asked again 13 (fix_min), the slowest lock 11, the seats twice 2 x 3
assert reopen.minutes(CLOCK) == 2 * 3 + 3 * (5 + 7 + 13 + 11 + 2 * 3) == 132, ('N71/N72: the default clock of the stage is not made of its parts', reopen.minutes(CLOCK))
assert reopen.minutes(dict(CLOCK, reopen_rounds=1)) == 2 * 3 + (5 + 7 + 13 + 11 + 2 * 3) == 48, ('N71: the seats of the first question are not in the clock once', reopen.minutes(dict(CLOCK, reopen_rounds=1)))
assert reopen.minutes(dict(CLOCK, reopen_ask=False)) == 2 * 3 + 3 * (5 + 7 + 11 + 2 * 3) == 93, ('the author who is not asked again is in the clock', reopen.minutes(dict(CLOCK, reopen_ask=False)))
assert reopen.minutes(CLOCK, [9, 17, 4]) == 2 * 3 + 3 * (5 + 7 + 13 + 17 + 2 * 3) == 150, ('the slowest lock of the scene is not the lock of the clock', reopen.minutes(CLOCK, [9, 17, 4]))
assert reopen.minutes(dict(CLOCK, closure='act', closure_wait_min=2)) == 2 * 3 + 3 * (5 + 7 + 13 + 11 + 2 * 3 + 2) == 138, 'the close look of a round is not in the clock'
assert reopen.minutes(dict(CLOCK, judge_min=4)) - reopen.minutes(CLOCK) == 2 + 3 * 2, ('N72: a minute more for a seat is not two minutes more for every round, and two for the first question',
                                                                                         reopen.minutes(dict(CLOCK, judge_min=4)) - reopen.minutes(CLOCK))
assert reopen.minutes(dict(CLOCK, reopen_min=4)) == 4 and reopen.minutes(dict(CLOCK, reopen_min=0.5), [99]) == 0.5, 'reopen_min is not the clock where it is set'
print('N71, N72: the default clock: the seats of the first question once, and per round its session, its run, the author asked again, the slowest lock, '
      'its seats twice, the close look; reopen_min in its place where it is set', flush=True)

# ---------------------------------------------------------------- 2. C8: the name of the version that goes to the farm
run = Path(tempfile.mkdtemp(prefix='reopen_holds-'))
LOST = 'lost reopen decision'


def lock(name, attachments, valid=True, proof='proof of ' + 'x', failed=()):
    """A lock as evidence (sched.locked), with the record of its inputs where owner_stage.dependency reads it."""
    out = run / 's' / ('lock_' + name) / 'work' / 'out'
    out.mkdir(parents=True, exist_ok=True)
    (out.parents[1] / 'attachments.json').write_text(json.dumps(attachments))
    return dict(name=name, valid=valid, proof=proof, dir=str(out), check=dict(rules_failed=list(failed)))


LOCKS = {}
new_failures = lambda before, after: sorted(set(after['rules_failed']) - set(before['rules_failed']))      # (sched.new_failures: what the lock before passed and the new one fails)
NS = dict(RUN=run, CFG=dict(reopen_rounds=1), SET=run / 'set', Refused=Refused, locked=lambda name, sid: LOCKS[name], new_failures=new_failures)
r = reopen.Reopen(NS, None)
fix, new = lock('S1fix', {'out/data/channels.npz': 'a' * 64}, proof='p-fix'), lock('S1fixre1', {'out/data/channels.npz': 'b' * 64}, proof='p-new')
LOCKS.update(S1fix=fix, S1fixre1=new)
ROW = dict(name='S1fixre1', of='S1fix', proof='p-new', dependency=reopen.dependency(new), round=1)
RESULT = dict(shots=dict(S1=ROW))
plain = dict(version='S1fix', fixed=True)                                         # a shot no round locked again
again = dict(plain, version='S1fixre1', reopen=dict(round=1, of='S1fix', proof='p-new'))      # ... and one a kept round did (Reopen.row)

assert way_out(r.name, plain, 'S1fix') == ('returns', 'S1fix'), 'a shot that no round locked again does not go to the farm under the name the fix stage gave'
r.result = RESULT
assert way_out(r.name, again, 'S1fix') == ('returns', 'S1fixre1'), ('the lock a kept round made again does not go to the farm', way_out(r.name, again, 'S1fix'))
assert way_out(r.name, dict(again, version='S1fixre1re2'), 'S1fix') == ('returns', 'S1fixre1re2'), 'a lock made again twice is not read by its name'
for what, f, named, stage in (
        ('the fix record names another version than the one the round replaced', again, 'S1b', RESULT),
        ('the version that goes on is not a lock made again of the named one', dict(again, version='S1fix'), 'S1fix', RESULT),
        ('the version that goes on is a lock made again of ANOTHER version', dict(again, version='S1bre1'), 'S1fix', RESULT),
        ('the stage did not run in this process (no record read)', again, 'S1fix', None)):
    r.result = stage
    assert way_out(r.name, f, named) == ('Refused', LOST), ('C8: %s, and the farm was given a name all the same' % what, way_out(r.name, f, named))
r.result = RESULT
off = reopen.Reopen(dict(NS, CFG=dict(reopen_rounds=0)), None)
off.result = RESULT
assert way_out(off.name, again, 'S1fix') == ('Refused', LOST), ('C8: with the key off a lock made again went to the farm', way_out(off.name, again, 'S1fix'))
print('C8: the farm is given the lock a kept round made again only where the fix record names the version it replaced, its name is of the form '
      '<that version>re<k>, the stage ran here and the key is on; else "%s"' % LOST, flush=True)

# ---------------------------------------------------------------- 3. C9, C10: the lock the evidence of the fix stage belongs to
EVIDENCE = 'changed reopen evidence for S1'
assert way_out(r.before, 'S1', plain, 'S1fix', fix, fix)[1] is fix, 'a shot that no round locked again: the evidence of the fix stage belongs to the lock that goes on'
got = way_out(r.before, 'S1', again, 'S1fix', fix, new)
assert got[0] == 'returns' and got[1] is fix, ('the lock a kept round replaced is not the one the fix evidence belongs to', got)
elected = lock('S1b', {'out/data/channels.npz': 'a' * 64}, proof='p-b')
got = way_out(r.before, 'S1', again, 'S1fix', elected, new)                       # (the base of the shot is the elected lock: the fix lock is read by its name)
assert got[0] == 'returns' and got[1] is fix, ('the lock a kept round replaced is not read by its name', got)


def changed(what, base=fix, final=new, f=again, row=ROW):
    r.result = dict(shots=dict(S1=row))
    got = way_out(r.before, 'S1', f, 'S1fix', base, final)
    r.result = RESULT
    assert got == ('Refused', EVIDENCE), ('C9: %s, and the farm was given the evidence of the fix stage all the same' % what, got)


changed('the lock the round replaced is no valid lock any more', base=dict(fix, valid=False))
changed('the stage\'s record names another lock than the one that goes on', row=dict(ROW, name='S1fixre2'))
changed('the stage\'s record has no row of this shot', row={})
changed('the proof of the lock that goes on is not the one the shot\'s row names', f=dict(again, reopen=dict(again['reopen'], proof='p-other')))
changed('the proof of the lock that goes on is not the one the stage recorded', row=dict(ROW, proof='p-other'))
changed('the lock that goes on was made again since (another proof)', final=dict(new, proof='p-later'))
moved = lock('S1fixre1', {'out/data/channels.npz': 'c' * 64}, proof='p-new')      # THE RECORD OF ITS INPUTS CHANGED between the stage and the farm
changed('the inputs of the lock that goes on are not the ones the stage recorded', final=moved)
lock('S1fixre1', {'out/data/channels.npz': 'b' * 64}, proof='p-new')              # (as it was)
assert reopen.dependency(new) == ROW['dependency'], 'the rows after this one would not start from the recorded inputs'
# C10: the new lock fails a rule that the lock the round replaced passed
r.result = RESULT
worse = dict(new, check=dict(rules_failed=['camera_ok']))
got = way_out(r.before, 'S1', again, 'S1fix', fix, worse)
assert got == ('Refused', EVIDENCE), ('C10: the new lock fails a rule that the lock before passed, and the farm was given it all the same', got)
both = way_out(r.before, 'S1', again, 'S1fix', dict(fix, check=dict(rules_failed=['camera_ok'])), worse)      # (a rule BOTH fail is no new failure)
assert both[0] == 'returns', ('a rule that the lock before failed too was read as a new failure', both)
print('C9, C10: the fix evidence is given to the farm only after the new lock was held to the round\'s record (the lock before valid; the record\'s lock, proof and '
      'inputs; no rule newly failed); else "%s"' % EVIDENCE, flush=True)

# ---------------------------------------------------------------- 4. L5, L4: a kept round takes the version in use aside first (Sim.adopt)
simlane.lib.guard = lambda: None                 # (no scheduler owns a run in this process; said at the top)
REC = 'reopen/r1/round.json'
CHANGED = 'the data that was chosen for this scene changed (RUN/data/chosen is not what RUN/data/choice.json names)'
COPY = 'the kept copy of version 1 of the data is not that version (%s)'
ENTRY = dict(chosen='sim_re1', provisional=False, candidates=[], lead=None, reopen=dict(round=1, record=REC, order=['review:S1:motion1']))


def version(folder, tag):
    """A version of the data in a folder: the four files every version has. Returns its pin."""
    for name in simlane.PINNED:
        p = Path(folder) / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('%s of %s\n' % (name, tag))
    return simlane.pinmap(folder)


def scene(name):
    """A run whose data stage 2 chose (version 1 in RUN/data/chosen, named by RUN/data/choice.json) and a version a
    round has staged (RUN/reopen/r1/version). Returns (the lane, the run, pin 1, pin 2, the folder of the new one)."""
    d = run / name
    (d / 'hand').mkdir(parents=True)
    (d / 'hand' / 'contracts.json').write_text(json.dumps(dict(fps=24, data=dict(source='sim'), shots=[])))
    one = version(d / 'data' / 'chosen', 'version 1')
    (d / 'data' / 'choice.json').write_text(json.dumps(dict(chosen='sim_a', provisional=False, pin=one, motion=None)))
    two = version(d / 'reopen' / 'r1' / 'version', 'version 2')
    return simlane.Sim(dict(CFG=dict(data=True, reopen_rounds=1), RUN=d, Refused=Refused, HAND=d / 'hand')), d, one, two, d / 'reopen' / 'r1' / 'version'


state = lambda d: ((d / 'data' / 'choice.json').read_bytes(), simlane.pinmap(d / 'data' / 'chosen'), sorted(p.name for p in (d / 'data').iterdir()))

# the control: the version in use is kept as data/versions/v1, the choice names the new one with the earlier in its history, chosen holds it; again: nothing changes
sim, d, one, two, src = scene('adopt')
how, choice = way_out(sim.adopt, src, ENTRY, REC)
assert how == 'returns' and choice['version'] == 2 and choice['pin'] == two and choice == json.loads((d / 'data' / 'choice.json').read_text()), (how, choice)
past = choice['history']
assert len(past) == 1 and (past[0]['version'], past[0]['folder'], past[0]['replaced_by'], past[0]['pin']) == (1, 'data/versions/v1', REC, one), past
assert simlane.pinmap(d / 'data' / 'versions' / 'v1') == one and simlane.pinmap(d / 'data' / 'chosen') == two, 'the earlier version is not kept, or the new one is not the one in use'
was = state(d)
assert way_out(sim.adopt, src, ENTRY, REC) == ('returns', choice) and state(d) == was, 'the same adoption made again changed something'

# L5: RUN/data/chosen was changed after the choice named it. Nothing of it is copied, nothing is written
sim, d, one, two, src = scene('chosen_changed')
(d / 'data' / 'chosen' / 'data' / 'events.jsonl').write_text('written over after the choice was made\n')
was = state(d)
got = way_out(sim.adopt, src, ENTRY, REC)
assert got == ('Refused', CHANGED), ('L5: the version in use is not what the choice names, and the round was taken over all the same (or held by another sentence)', got)
assert state(d) == was and not (d / 'data' / 'versions').exists(), ('L5: a changed folder was copied as the kept version 1, or the choice was written', sorted(p.name for p in (d / 'data').iterdir()))

# L4: a kept copy is there already and is NOT version 1 (a constructed state: the copy a stop between the copy and the choice left, one file changed since)
sim, d, one, two, src = scene('copy_changed')
kept = d / 'data' / 'versions' / 'v1'
version(kept, 'version 1')
(kept / 'data' / 'META.json').write_text('changed in the kept copy\n')
was = state(d)
got = way_out(sim.adopt, src, ENTRY, REC)
assert got == ('Refused', COPY % kept), ('L4: the kept copy of the version in use is not that version, and the choice named the new one all the same', got)
assert state(d) == was and simlane.pinmap(d / 'data' / 'chosen') == one, 'L4: the choice or the chosen folder was written although the kept copy is not the earlier version'

# (a neighbour: a new version that lacks one of the four files is not taken over)
sim, d, one, two, src = scene('not_whole')
(src / simlane.PROGRAM).unlink()
was = state(d)
got = way_out(sim.adopt, src, ENTRY, REC)
assert got == ('Refused', 'the new version of the data is not whole (%s)' % src) and state(d) == was, got
print('L5, L4: a kept round takes the version in use aside before the choice names the new one: a chosen folder that changed is not copied ("%s"), a kept copy that '
      'is not that version stops it ("%s"); nothing is written in either case' % (CHANGED[:44] + '...', (COPY % 'data/versions/v1')[:52] + '...'), flush=True)

# ---------------------------------------------------------------- 5. L9: the trial version is laid from the files that were admitted (Sim.stage_version)
WHILE = 'the data of the new version changed while being copied'
sim, d, one, two, src = scene('staged')
out = d / 's' / 'simrun_re1' / 'work' / 'out'
admitted = version(out, 'the run of the round')
got = way_out(sim.stage_version, out, admitted, None, d / 'reopen' / 'r2' / 'version')
assert got == ('returns', admitted) and simlane.pinmap(d / 'reopen' / 'r2' / 'version') == admitted, got
# A RECORD CHANGED BETWEEN TWO STEPS: a file of the run's folder is written over after its digest was taken (admit) and before the version is laid
(out / 'data' / 'channels.npz').write_text('written over after the run was admitted\n')
dst = d / 'reopen' / 'r3' / 'version'
got = way_out(sim.stage_version, out, admitted, None, dst)
assert got == ('QuestionChanged', WHILE), ('L9: a file changed after it was admitted, and a version was laid from it all the same', got)
assert not dst.exists(), 'L9: the folder of a version was laid from files that are not the admitted ones'
print('L9: the trial version of a round is laid from the admitted files only: one that changed since its digest was taken lays no version ("%s")' % WHILE, flush=True)

# ---------------------------------------------------------------- 6. C2: the staged version is held to the round's record BEFORE the lane takes it over (Reopen.commit)
MADE = 'the version a reopen round made changed'
ORDER = ['review:S1:motion1']


def kept_round(name):
    """A run as scene() makes it, a round's record of the version it staged (`to`: version 2, the pin of the folder, the folder), and the
    stage with that lane. The lane's install (hand/ and set/ get the chosen version) is replaced by a list that says what it was called
    with: these rows are about what happens BEFORE it. Returns (the stage, the lane, the run, pin 1, pin 2, the staged folder, the round,
    the calls of adopt, the calls of install)."""
    sim, d, one, two, src = scene(name)
    adopted, installed, adopt = [], [], sim.adopt
    sim.adopt = lambda *a, **kw: (adopted.append(simlane.pinmap(a[0])), adopt(*a, **kw))[1]
    sim.install = lambda choice: installed.append(choice)
    t = dict(writer='sim_re1', round=1, order=ORDER, admission=dict(pin=two, seconds=1), **{'from': dict(version=1, pin=one)},
             to=dict(version=2, pin=two, folder=str(src.relative_to(d))))
    return reopen.Reopen(dict(NS, RUN=d, SET=d / 'set', SIM=sim), None), sim, d, one, two, src, t, adopted, installed


# the control: the commit of an unchanged staged version, and the same commit made again (a start after a stop)
rr, sim, d, one, two, src, t, adopted, installed = kept_round('commit')
assert way_out(rr.commit, t, REC) == ('returns', None) and adopted == [two] and len(installed) == 1 and installed[0]['version'] == 2 and installed[0]['pin'] == two, (adopted, installed)
was = state(d)
assert way_out(rr.commit, t, REC) == ('returns', None) and state(d) == was and len(installed) == 2 and installed[1] == installed[0], 'the same commit made again changed something'
# A RECORD CHANGED BETWEEN TWO STEPS, the scene row `roundfiles` of reopen_changed.py on the function: a file of the staged folder is written over
# after the commit, and the commit is made again. The lane is not called: the choice, the chosen folder and the kept versions are as they were
(src / 'data' / 'events.jsonl').write_text('written over after the round was committed\n')
changed_pin = simlane.pinmap(src)
got = way_out(rr.commit, t, REC)
assert got == ('Refused', MADE), ('C2: a staged version that changed after the commit was committed again (or held by another sentence)', got)
assert adopted == [two, two] and len(installed) == 2, ('C2: the lane was given a staged folder that is not what the round recorded', adopted[2:], len(installed))
assert state(d) == was and simlane.pinmap(d / 'data' / 'chosen') == two and sorted(p.name for p in (d / 'data' / 'versions').iterdir()) == ['v1'], (
    'C2: the changed files of a staged version were made a further version of the choice', json.loads(state(d)[0]).get('version'), sorted(p.name for p in (d / 'data' / 'versions').iterdir()))
assert changed_pin not in (json.loads(state(d)[0])['pin'], simlane.pinmap(d / 'data' / 'chosen'), simlane.pinmap(d / 'data' / 'versions' / 'v1')), 'C2: the changed files are in a version'

# the FIRST commit of a round whose staged folder changed after the round recorded it: the version in use is not put aside, the choice not written
rr, sim, d, one, two, src, t, adopted, installed = kept_round('commit_first')
(src / 'data' / 'events.jsonl').write_text('written over after the round was recorded\n')
was = state(d)
got = way_out(rr.commit, t, REC)
assert got == ('Refused', MADE), ('C2: a staged version that changed after the round recorded it was committed (or held by another sentence)', got)
assert adopted == [] and installed == [] and state(d) == was and not (d / 'data' / 'versions').exists() and simlane.pinmap(d / 'data' / 'chosen') == one, (
    'C2: the lane was given a staged folder that is not what the round recorded, or something of the data moved', adopted, len(installed), sorted(p.name for p in (d / 'data').iterdir()))
# (a staged folder that lacks a file is not what the round recorded either: the same sentence, before the lane's own)
rr, sim, d, one, two, src, t, adopted, installed = kept_round('commit_short')
(src / simlane.PROGRAM).unlink()
was = state(d)
assert way_out(rr.commit, t, REC) == ('Refused', MADE) and adopted == [] and state(d) == was, 'C2: a staged version that lost a file was given to the lane'

# THE HOLD AFTER THE ADOPTION, what it is still for: the staged folder is what the round recorded, and the choice does not end as the version
# the round recorded (a CONSTRUCTED state: the choice was made version 2 by ANOTHER record meanwhile, so this adoption makes version 3). The
# scene stops with the sentence and hand/ and set/ are not given the version; the adoption itself has written by then (said, not hidden)
rr, sim, d, one, two, src, t, adopted, installed = kept_round('commit_other')
assert way_out(sim.adopt, src, ENTRY, 'reopen/r9/round.json')[0] == 'returns' and json.loads(state(d)[0])['version'] == 2, 'the row did not make its case: a choice that another record made version 2'
adopted.clear()
got = way_out(rr.commit, t, REC)
assert got == ('Refused', MADE) and installed == [], ('C2 (after the adoption): the choice names another version number than the round recorded, and the version was installed all the same', got, len(installed))
assert adopted == [two] and json.loads(state(d)[0])['version'] == 3, 'the row did not make its case: the staged folder was what the round recorded, and the adoption made a third version'
print('C2: a kept round\'s staged version is held to the round\'s record before the lane takes it over: a file changed after the round\'s record, or after a commit, stops '
      'the scene with the choice, the chosen folder and the kept versions as they were ("%s"); the hold after the adoption stops a choice that ends as another version '
      'number than the round recorded (MADE UP: that state is constructed here, the choice made version 2 by another record; in all rows of this section the '
      'lane\'s install is replaced by a list)' % MADE, flush=True)
print('reopen_holds ok')
