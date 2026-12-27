# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""closing.py without a scheduler: the label "this needs a change upstream" of a fix session is checked, and the
problems of a kept fix are asked of the new version. Seats are stand-ins. Two things must hold whatever the scene:
a wrong label is caught (by the run's own records where they decide, else by a seat that is not the author), and a
claimed fix that changed nothing closes nothing."""
import hashlib
import json
import re
import shutil
import struct
import sys
import tempfile
import time
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401  (the modules in the group folders of the install are found from here on)
import lib       # noqa: E402
import closure   # noqa: E402
import closing   # noqa: E402

tmp = Path(tempfile.mkdtemp(prefix='closing_label-'))
lib.C.S = tmp / 's'
quiet = lambda *a, **k: None  # noqa: E731
rd = lambda p: json.loads(Path(p).read_text())  # noqa: E731


CLOCK = [1000.0]


def stage_rec(path, rec):
    """A stage's record as the scheduler's stage() writes it (common/lib.py): with the times the stage started and ended. Every record written by this
    helper ends a second after the one before; a record that carries its times already (one read back and written again) keeps them. A row about a
    record that says no time writes it with closure.write."""
    CLOCK[0] += 1.0
    closure.write(path, dict(dict(_start=CLOCK[0] - 0.5, _end=CLOCK[0]), **rec))


def blend_of(tag):
    """The SHA-256 a stand-in lock states of its saved file (check.json `blend_sha256`, which every real lock states: kit/shotcheck.py): one for each name."""
    return hashlib.sha256(('the saved file of ' + tag).encode()).hexdigest()


def hands_on(run, stage='5-fix', **shots):
    """The record of the stage that hands the versions of the shots on to the farm, as the fix stage leaves it: {shot: the version that goes on}, each with
    the out folder of its lock under s/."""
    stage_rec(Path(run) / 'stage' / (stage + '.json'), dict(shots={sid: dict(version=v, dir=str(Path(run) / 's' / ('lock_' + v) / 'work' / 'out')) for sid, v in shots.items()}))


def kept_on(run, sid, before, after):
    """(stand-in) The record of a stage that locked a shot again after the fix stage and kept that lock: what goes on of the shot and what it replaced
    (`final`, as the stage of a later round leaves it). What the record held of other things stays; its times are those of this writing."""
    path = Path(run) / 'stage' / '5-reopen.json'
    rec = {k: v for k, v in (json.loads(path.read_text()) if path.exists() else {}).items() if k not in ('_start', '_end')}
    rec['final'] = dict(rec.get('final') or {}, **{sid: dict(version=closure.tag_of(str(after)), dir=str(after), reopen=dict(round=1, of=closure.tag_of(str(before))))})
    stage_rec(path, rec)


def as_stage(run, shots):
    """(stand-in) What a stage of the tree has on record when it asks the seats of closure_verify (closure.Closure.checks_of): shots = [(shot, the out
    folder of the version before, the out folder of the version that goes on)], and the stage's own record names that version as what it hands on.
    Where no record of the run names the asked version as one a stage handed on (a stage that is run again asks of its own version, whatever a later
    stage locked since), the record of a stage that locked the shot again does (kept_on()), written before the seats are asked."""
    for sid, before, after in shots:
        recs = [json.loads(f.read_text()) for f in sorted((Path(run) / 'stage').glob('*.json'))]
        rows = [(r.get('shots') or r.get('final') or {}).get(sid) or {} for r in recs]
        if closure.tag_of(str(after)) not in [x.get('version') for x in rows]:
            kept_on(run, sid, before, after)


def stage_checks(run, cfg, shots, **kw):
    """closing.checks() as a stage of the tree calls it: with the stage's record of what goes on (as_stage())."""
    as_stage(run, shots)
    return closing.checks(run, cfg, shots, **kw)


def seated(run, *names, kind='claude'):
    """The run's own records of a session that was started and ended with an answer, as the scheduler leaves them (tasks/<name>.json, q/done/<name>.json).
    The stand-ins of this test that ask a seat (`ask=`) start nothing, so no such record is left: where a closing by the stage of a round names seats,
    their records are written here. kind "cmd": a program's task."""
    for n in names:
        closure.write(Path(run) / 'tasks' / (n + '.json'), dict(dict(name=n, dir=str(Path(run) / 's' / n), kind=kind, question='q:' + n, born=1.0),
                                                                 **(dict(schema='schema.json', answer='answer.json') if kind != 'cmd' else {})))
        closure.write(Path(run) / 'q' / 'done' / (n + '.json'), dict(name=n, rc=0, kind=kind, question='q:' + n, generation='g1'))


_begin = closing._panel_begin


def _begin_seated(run, f, st, schema, ask=None, log=print):
    """A door of closing.py asks its seats through `ask`, and the scheduler behind the real one journals every seat it starts. The `ask` of this test starts
    nothing: the run's records of the seats a door asked are written here, from the door's own record of whom it asked (`asked`). The standard reads
    them for every closing that counts seats, also one that is read from the answer of the seats of closure_verify alone."""
    out = _begin(run, f, st, schema, ask=ask, log=log)
    seated(run, *((out or {}).get('asked') or []))
    return out


closing._panel_begin = _begin_seated
BOTH = dict(fable=True)
LEFT = 'the data is fixed since stage 2: no later session may move what the data moves'
REVIEW = '''# Review of S1

1. The tea cup arrives late at the saucer in frames 40 to 44.
   Suggested change: let the tea cup arrive two frames earlier.
2. The crane arm is small in the frame.
   Suggested change: a lens 20 % longer.
3. The crane arm is cut by the frame edge in frames 80 to 84.
   Suggested change: a lens 40 % longer.
4. The shadow under the saucer is too dark.
   Suggested change: lift the fill light.
5. The saucer wobbles on the cloth.
   Suggested change: steady it.
'''
PROBLEMS = [ln.strip() for ln in REVIEW.splitlines() if ln[:1].isdigit()]
NOTES = '\n'.join('DATA FIXED: ' + p for p in PROBLEMS) + '\n\n**4** — the fill light went from 2 to 3 stops under the key.\n'


def scene(name, same=False, lens_now=50):
    """A shot whose review stated five problems; its fix session filed all five as needing another motion of the
    data. same: the fix version's pictures are the reviewed version's, byte for byte."""
    run = tmp / name
    (run / 'hand').mkdir(parents=True)
    (run / 'reviews').mkdir()
    closure.write(run / 'hand' / 'contracts.json', dict(
        shots=[dict(id='S1', frames=96, lens_mm=50, camera_zone=[[0, 0, 1], [1, 1, 2]], must_see=['the cup'])],
        data=dict(channels=[dict(name='cup', to='RIG_teaCup', what='the cup and where it lands'), dict(name='crane', to='RIG_craneArm', what='the crane')], rides=[])))
    closure.write(run / 'hand' / 'regions.json', [dict(id='tableTop', title='the table and its cloth')])
    (run / 'reviews' / 'S1.md').write_text(REVIEW)
    outs = []
    for tag in ('S1a', 'S1fix'):
        out = run / 's' / ('lock_' + tag) / 'work' / 'out'
        (out / 'check' / 'reel').mkdir(parents=True)
        v = 'S1a' if same else tag
        (out / 'check' / 'strip.png').write_bytes(b'strip of ' + v.encode())
        (out / 'check' / 'mid_small.jpg').write_bytes(b'middle of ' + v.encode())
        closure.write(out / 'check' / 'check.json', dict(camera_path=[dict(equivalent_mm=lens_now)]))
        closure.write(out / 'check' / 'reel.json', dict(frames=[40, 82]))
        (out / 'check' / 'reel' / 'f0040.jpg').write_bytes(b'frame 40 of ' + v.encode())
        (out / 'check' / 'reel' / 'f0082.jpg').write_bytes(b'frame 82 of S1a')        # this moment is the same picture in both versions
        outs.append(out)
    for k, text in enumerate(PROBLEMS, 1):               # as sched.motion_noted() enters them
        it = closure.add(run, 'review', 'S1', 'motion%d' % k, text, level='report', version='S1a')
        closure.settle(run, it['id'], 'left', 'sched', LEFT)
    hands_on(run, S1='S1fix')                           # the fix stage hands S1fix on (a row in which another version goes on writes its own record after this one)
    return run, outs[0], outs[1]


item = lambda run, key: next(x for x in closure.items(run, 'S1') if x['id'].endswith(':' + key))  # noqa: E731
STRIPS = 'asked on the strips: the problem names no frames'
OWN1 = 'asked on its own frames of both versions (V1_before.jpg, V1_after.jpg) and the strips'

# ---------------------------------------------------------------- 1. what holds a shot, and what the records decide
run, before, after = scene('reach')
rows = {r['id']: r for r in closing.reach(run, 'S1', before)}
assert [k for k, r in rows.items() if r['locked']] == ['data#ch:cup', 'data#ch:crane', 'set:tableTop', 'plan#frames', 'plan#must_see', 'plan#lens_mm', 'plan#camera_zone'], list(rows)
assert [k for k, r in rows.items() if not r['locked']] == ['shot:S1#place', 'shot:S1#lens', 'shot:S1#focus', 'shot:S1#light', 'shot:S1#look', 'shot:S1#things']
lens = rows['shot:S1#lens']
assert lens['plan_mm'] == 50 and lens['longer_pct'] == 30.0 and lens['shorter_pct'] == 30.0 and '30 %' in lens['bound'], lens
assert 'the fix session may change it' in closing.reach_text(rows.values()) and '`data#ch:cup` LOCKED (data)' in closing.reach_text(rows.values())
far = {r['id']: r for r in closing.reach(scene('far', lens_now=60)[0], 'S1', tmp / 'far' / 's' / 'lock_S1a' / 'work' / 'out')}['shot:S1#lens']
assert far['longer_pct'] == 8.3 and far['shorter_pct'] == 41.7, 'the room is counted from the lens the shot has now'
ride = tmp / 'ride'
(ride / 'hand').mkdir(parents=True)
closure.write(ride / 'hand' / 'contracts.json', dict(shots=[dict(id='S1', lens_mm=35)], data=dict(channels=[dict(name='dolly')], rides=[dict(object='CAM_S1', on='dolly')])))
place = {r['id']: r for r in closing.reach(ride, 'S1')}['shot:S1#place']
assert place['locked'] and place['by'] == 'data#ch:dolly' and place['kind'] == 'data', 'a camera that rides the data is the data\'s'

rows = closing.reach(run, 'S1', before)
f = closing.label_facts(rows, PROBLEMS[0], 'let the tea cup arrive two frames earlier', NOTES)
assert f['verdict'] == 'unchecked' and f['locked'] == ['data#ch:cup'] and not f['acted'] and f['lens'] is None, f
f = closing.label_facts(rows, PROBLEMS[1], 'a lens 20 % longer', NOTES)
assert f['verdict'] == 'refused' and f['lens'] == dict(asked_pct=20.0, in_reach_pct=30.0, over_by=0.0, says='a lens 20 % longer is in the fix session\'s reach'), f
f = closing.label_facts(rows, PROBLEMS[2], 'a lens 40 % longer', NOTES)
assert f['verdict'] == 'refused' and f['lens']['over_by'] == 10.0 and 'over the plan\'s bound by 10 points (rule lens_ok); up to 30 % longer is in its reach' in f['why'], \
    'a lens change over the plan\'s bound is the plan\'s for the part over it, and never the data\'s'
f = closing.label_facts(rows, PROBLEMS[3], 'lift the fill light', NOTES)
assert f['verdict'] == 'refused' and f['acted'] and 'own notes name this problem' in f['why'], f
f = closing.label_facts(rows, PROBLEMS[4], 'steady it', NOTES)
assert f['verdict'] == 'unchecked' and not f['locked'] and 'no record of the run names' in f['why'], f
assert closing.acted_on('1, 5 and 8: the lens went to 18 mm', 5) and closing.acted_on('for problem 3 the key moved', 3) and not closing.acted_on('DATA FIXED: 3. x', 3)
assert not closing.acted_on('the lens went from 17 to 18 mm', 17), 'a number in a sentence is no problem number'
print('reach: the data, the set and the plan lock; the lens has room by the plan\'s bound; two labels fall to the records alone', flush=True)


# ---------------------------------------------------------------- 2. the label seat
def check(run, before, cfg, said, kept=None):
    """The label check of a scene with a stand-in seat that answers `said` ({L1: (in_reach, needs, cure)}; None: silent)."""
    asked = []
    st = closing.label_begin(run, cfg, 'S1', before, ask=lambda name, prompt, pics, schema, **kw: asked.append(dict(name=name, prompt=prompt, schema=schema, model=kw['model'],
                                                                                                               pics=[n for _, n in pics])), log=quiet, notes=NOTES, kept=kept)
    ans = None if said is None else dict(items=[dict(id=k, in_reach=v[0], needs=v[1], cure=v[2], reason='read from the table') for k, v in said.items()])
    assert closing.label_step(run, cfg, 'S1', answer=lambda n: ans, finished=lambda n: True, final=True, log=quiet)
    return st, asked, closing.label_result(run, 'S1')


ANSWER = {'L1': ('no', ['data#ch:cup'], 'none'), 'L2': ('yes', ['none'], 'frame the saucer from lower so that its foot is seen')}
before_led = closure.load(run)
cfg = dict(BOTH, closure_label='report')
st, asked, res = check(run, before, cfg, ANSWER)
assert len(asked) == 1 and asked[0]['name'] == 'label_S1' and asked[0]['schema'] == 'label_schema.json' and asked[0]['pics'] == ['SHOT.png', 'MID.jpg'], asked
assert asked[0]['model'] == 'codex' and '`shot:S1#lens` the fix session may change it' in asked[0]['prompt'] and '@' not in asked[0]['prompt']
assert 'L1. The problem: The tea cup arrives late' in asked[0]['prompt'] and 'L2. The problem: The saucer wobbles' in asked[0]['prompt'] and 'L3.' not in asked[0]['prompt'], \
    'only what the records do not decide goes to the seat'
assert lib.valid_answer(dict(items=[dict(id='L1', in_reach='no', needs=[], cure='none', reason='x')]), rd(tree / 'judge' / 'label_schema.json'))
verdicts = {k.split(':')[-1]: v['verdict'] for k, v in res.items()}
assert verdicts == dict(motion1='upheld', motion2='refused', motion3='refused', motion4='refused', motion5='refused'), verdicts
r = res['review:S1:motion1']
assert r['needs'] == ['data#ch:cup'] and r['reach'] == 'data' and r['seat'] == 'label_S1' and r['family'] == 'codex', r
assert res['review:S1:motion5']['cure'].startswith('frame the saucer') and res['review:S1:motion2']['seat'] is None
for k in range(1, 6):
    it = item(run, 'motion%d' % k)
    assert it['state'] == 'left' and it['by'] == 'sched' and it['why'] == LEFT, 'a report changes no settlement'
    assert it['label']['claim'] == 'upstream' and it['label']['check']['verdict'] == verdicts['motion%d' % k]
assert closing.label_begin(run, cfg, 'S1', before, ask=lambda *a, **k: 1 / 0)['stage'] == 'done', 'asked once'

run, before, after = scene('act')
st, asked, res = check(run, before, dict(BOTH, closure_label='act'), ANSWER, kept=True)
want = dict(motion1=('upstream_not_offered', 'a cure needs a change of data#ch:cup'), motion2=('bounds', 'that label is refused'),
            motion3=('bounds', 'over the plan\'s bound by 10 points'), motion4=('unverified', 'own notes name this problem'), motion5=('bounds', 'a seat finds a cure'))
for key, (cls, words) in want.items():
    it = item(run, key)
    assert it['state'] == 'left' and it['by'] == 'label' and it['open_reason']['class'] == cls and words in it['why'], (key, it['why'], it['open_reason'])
    assert it['history'][-1]['why'] == LEFT and 'fixed since stage 2' not in it['why'], 'the author\'s word is no longer the ledger\'s reason'
assert {r['id'].split(':')[-1]: r['kind'] for r in closing.classify(run)} == {k: 'open_reason' for k in want}

# the fix was thrown away: the delivered version is the one the review was written about, and the items say so
run, before, after = scene('gone')
check(run, before, dict(BOTH, closure_label='act'), ANSWER, kept=False)
assert [item(run, 'motion%d' % k)['open_reason']['class'] for k in range(1, 6)] == ['upstream_not_offered', 'bounds', 'bounds', 'worse', 'bounds']
assert all('The fix of that session was not kept: the delivered version is the one this problem was found in.' in item(run, 'motion%d' % k)['why'] for k in range(1, 6))
assert item(run, 'motion4')['label']['fix_kept'] is False

# a seat that names nothing the run locks, a seat that cannot tell and a seat that is silent uphold nothing
for name, said in (('loose', {'L1': ('no', ['the cup\'s motion'], 'none'), 'L2': ('no', ['shot:S1#light'], 'none')}),
                   ('unsure', {'L1': ('cannot tell', ['none'], 'none'), 'L2': ('cannot tell', ['none'], 'none')}), ('silent', None)):
    run, before, after = scene(name)
    st, asked, res = check(run, before, dict(BOTH, closure_label='act'), said)
    assert [res['review:S1:motion%d' % k]['verdict'] for k in (1, 5)] == ['unchecked', 'unchecked'], (name, res)
    assert item(run, 'motion1')['open_reason']['class'] == 'unverified' and 'not confirmed' in item(run, 'motion1')['why'], 'unchecked is not upheld'

run, before, after = scene('off')
led = closure.load(run)
assert closing.label_check(run, BOTH, 'S1', before, ask=lambda *a, **k: 1 / 0) == {} and closure.load(run) == led and not (run / 'closure').exists(), \
    'without the key nobody is asked and nothing is written'
run, before, after = scene('whole')
res = closing.label_check(run, dict(BOTH, closure_label='report', closure_label_min=0), 'S1', before, ask=lambda *a, **k: 1 / 0, log=quiet, notes=NOTES, sleep=quiet)
assert {v['verdict'] for v in res.values()} == {'refused', 'unchecked'} and rd(closing.label_file(run, 'S1'))['unasked'] == 'closure_label_min is 0'
print('the label: upheld only when a seat that is not the author names what the run locks; a cure in reach, the author\'s own work on it and a lens '
      'inside the plan\'s bound refuse it; nothing is taken at its word', flush=True)


# ---------------------------------------------------------------- 3. the problems of a kept fix, asked of the new version
def verify(run, before, after, cfg, said):
    """said: {seat: {V1: outcome}}; a seat that is missing stays silent."""
    asked = []
    st = closing.verify_begin(run, cfg, 'S1', before, after, ask=lambda name, prompt, pics, schema, **kw: asked.append(dict(
        name=name, prompt=prompt, schema=schema, model=kw['model'], pics=[n for _, n in pics])), log=quiet)
    got = {s: dict(items=[dict(id=k, outcome=o, reason='seen in AFTER.png') for k, o in v.items()]) for s, v in said.items()}
    assert closing.verify_step(run, cfg, 'S1', 'S1fix', answer=got.get, finished=lambda n: True, final=True, log=quiet)
    return st, asked, closing.verify_result(run, 'S1', 'S1fix')


# a fix that changed nothing: no seat is asked, nothing is cured
run, before, after = scene('nothing', same=True)
fid = closure.add(run, 'real', 'S1', 'cloth', 'the cloth has no weave', version='S1a')['id']
closure.settle(run, fid, 'note', 'triage_S1', 'for the author of the fix')
st, asked, res = verify(run, before, after, dict(BOTH, closure_verify='act'), {})
assert asked == [] and len(res) == 6 and {v['outcome'] for v in res.values()} == {'unverified'}, res
assert 'the same bytes' in res[fid]['why'] and item(run, 'cloth')['after'] == 'unverified' and item(run, 'cloth')['state'] == 'note'
assert {r['id']: r['kind'] for r in closing.classify(run)}[fid] == 'note_not_followed', 'a claimed fix that changed nothing closes nothing'

run, before, after = scene('kept')
fid = closure.add(run, 'real', 'S1', 'cloth', 'the cloth has no weave', version='S1a')['id']
closure.settle(run, fid, 'note', 'triage_S1', 'for the author of the fix')
gid = closure.add(run, 'real', 'S1', 'rim', 'the rim of the cup is faceted', version='S1a')['id']
closure.settle(run, gid, 'note', 'triage_S1', 'for the author of the fix')
hid = closure.add(run, 'critic', 'S1', 'n1', 'an early note', version='round1')['id']
closure.settle(run, hid, 'note', 'critic', 'see the notes before round two')
todo = [x['id'].split(':')[-1] for x in closing.to_verify(run, 'S1', 'S1fix')]
assert todo == ['motion1', 'motion2', 'motion3', 'motion4', 'motion5', 'cloth', 'rim'], todo
cfg = dict(BOTH, closure_verify='act')
A, B = 'verify_S1fix_codex0', 'verify_S1fix_claude0'
st, asked, res = verify(run, before, after, cfg, {A: dict(V1='cured', V2='cured', V3='still there', V4='cured', V5='cured', V6='worse'),
                                                    B: dict(V1='cured', V2='still there', V3='cured', V4='cannot tell', V5='cured', V6='cured')})
assert [a['name'] for a in asked] == [A, B] and asked[0]['schema'] == 'verify_schema.json' and {a['model'] for a in asked} == {'codex', 'claude'}
assert asked[0]['pics'] == ['BEFORE.png', 'AFTER.png', 'V1_before.jpg', 'V1_after.jpg'], asked[0]['pics']
assert 'V1. The problem as it was stated: 1. The tea cup arrives late' in asked[0]['prompt'] and 'Its frames before and after: V1_before.jpg, V1_after.jpg' in asked[0]['prompt']
assert st['same'] == ['review:S1:motion3'], 'a problem whose own frames are the same picture in both versions is not put to a seat'
out = {k.split(':')[-1]: v['outcome'] for k, v in res.items()}
assert out == dict(motion1='cured', motion2='still there', motion3='unverified', motion4='still there', motion5='unverified', cloth='cured', rim='worse'), out
it = item(run, 'motion1')
assert it['state'] == 'note' and it['by'] == 'verify' and it['after'] == 'cured' and it['history'][-1]['by'] == 'sched', 'left on a label, worked on all the same, and seen cured'
assert item(run, 'motion2')['state'] == 'left' and item(run, 'motion2')['after'] == 'still' and item(run, 'motion5')['after'] == 'unverified'
assert item(run, 'cloth')['after'] == 'cured' and item(run, 'rim')['after'] == 'still' and 'after' not in item(run, 'n1')
kinds = {r['id'].split(':')[-1]: r['kind'] for r in closing.classify(run)}
assert kinds['motion1'] == 'closed_evidence' and kinds['cloth'] == 'closed_evidence' and kinds['rim'] == 'note_not_followed' and kinds['n1'] == 'note_not_followed', kinds
rec = next(r for r in closing.classify(run) if r['id'] == fid)['record']['closing']
assert rec['by'] == [A, B] and rec['answer'] == 'cured' and rec['question'].startswith('Is this still to be seen: "the cloth has no weave"')
assert rec['asked_of'] == dict(version='S1fix', shown=STRIPS), rec['asked_of']
rec = next(r for r in closing.classify(run) if r['id'].endswith(':motion1'))['record']['closing']
assert rec['asked_of'] == dict(version='S1fix', shown=OWN1), rec['asked_of']
assert rd(closing.verify_file(run, 'S1', 'S1fix'))['panels'] == [dict(seats=[A, B], keys=['V%d' % k for k in range(1, 7)], pictures=['BEFORE.png', 'AFTER.png', 'V1_before.jpg', 'V1_after.jpg'],
                                                                     findings=['review:S1:motion1', 'review:S1:motion2', 'review:S1:motion4', 'review:S1:motion5', fid, gid])]
assert closing.outcome(['cured', 'cured']) == 'cured' and closing.outcome(['cured', None]) == 'unverified' and closing.outcome(['cured', 'cannot tell']) == 'unverified'
assert closing.outcome(['cured', 'still there']) == 'still there' and closing.outcome(['worse', None]) == 'worse' and closing.outcome([]) == 'unverified'

# one seat's word is told as one seat's word; a report changes nothing but the record
run, before, after = scene('one')
fid = closure.add(run, 'real', 'S1', 'cloth', 'the cloth has no weave', version='S1a')['id']
closure.settle(run, fid, 'note', 'triage_S1', 'for the author of the fix')
st, asked, res = verify(run, before, after, dict(BOTH, closure_verify='act', closure_verify_seats=1), {'verify_S1fix_codex0': dict(V1='cured', V2='cured', V4='cured', V5='cured', V6='cured')})
assert len(asked) == 1 and {r['id']: r['kind'] for r in closing.classify(run)}[fid] == 'one_seat_check'
run, before, after = scene('report')
led = closure.load(run)
st, asked, res = verify(run, before, after, dict(BOTH, closure_verify='report'), {A: dict(V1='cured', V2='cured', V4='cured', V5='cured'), B: dict(V1='cured', V2='cured', V4='cured', V5='cured')})
now = closure.load(run)
assert [(x['state'], x['by'], x['why'], x.get('after')) for x in now['items']] == [(x['state'], x['by'], x['why'], x.get('after')) for x in led['items']]
assert item(run, 'motion1')['verify']['outcome'] == 'cured' and item(run, 'motion1')['verify']['version'] == 'S1fix'

# both checks side by side, as the fix stage calls them; a fix that was not kept is not asked about
run, before, after = scene('both')
asked = []
ans = {'label_S1': dict(items=[dict(id='L1', in_reach='no', needs=['data#ch:cup'], cure='none', reason='the table'), dict(id='L2', in_reach='cannot tell', needs=['none'], cure='none', reason='-')]),
       A: dict(items=[dict(id='V%d' % k, outcome='cured', reason='seen') for k in range(1, 6)]), B: dict(items=[dict(id='V%d' % k, outcome='cured', reason='seen') for k in range(1, 6)])}
cfg = dict(BOTH, closure_label='act', closure_verify='act')
(tmp / 's' / 'S1fix' / 'work' / 'out').mkdir(parents=True)
(tmp / 's' / 'S1fix' / 'work' / 'out' / 'FIXNOTES.md').write_text(NOTES)
got = stage_checks(run, cfg, [('S1', before, after)], ask=lambda name, *a, **k: asked.append(name), answer=ans.get, finished=lambda n: True, sleep=quiet, log=quiet)
assert sorted(asked) == sorted(['label_S1', A, B]) and got['S1']['labels']['review:S1:motion1']['verdict'] == 'upheld' and got['S1']['verified']['review:S1:motion1']['outcome'] == 'cured'
run, before, after = scene('thrown')
asked = []
got = stage_checks(run, cfg, [('S1', before, before)], ask=lambda name, *a, **k: asked.append(name), answer=ans.get, finished=lambda n: True, sleep=quiet, log=quiet)
assert asked == ['label_S1'] and got['S1']['verified'] == {} and rd(closing.label_file(run, 'S1'))['kept'] is False
assert stage_checks(run, BOTH, [('S1', before, after)], ask=lambda *a, **k: 1 / 0) == {'S1': dict(labels=closing.label_result(run, 'S1'), verified={})}, 'without the keys nobody is asked'
print('a kept fix: each stated problem asked of the new version by two seats; cured only when both say so; the same picture twice asks nobody', flush=True)


# ---------------------------------------------------------------- 4. found still there, and the author named nothing
def silent(name, cfg, verdicts, said, calls=1):
    """A kept fix whose author left two findings without a word (cloth, rim) beside the five it labelled. The
    verify seats answer `verdicts` ({V: outcome}, both the same); the seat that is asked what a cure needs answers
    `said` ({L: (in_reach, needs, cure)}; None: silent)."""
    run, before, after = scene(name)
    ids = {}
    for key, source, text in (('cloth', 'real', 'the cloth has no weave'), ('rim', 'real', 'the rim of the cup is faceted')):
        ids[key] = closure.add(run, source, 'S1', key, text, version='S1a')['id']
        closure.settle(run, ids[key], 'note', 'triage_S1', 'for the author of the fix')
    asked = []
    v = dict(items=[dict(id=k, outcome=o, reason='seen in AFTER.png: %s' % o) for k, o in verdicts.items()])
    ans = {'label_S1': dict(items=[dict(id='L1', in_reach='no', needs=['data#ch:cup'], cure='none', reason='the table'),
                                   dict(id='L2', in_reach='cannot tell', needs=['none'], cure='none', reason='-')]), A: v, B: v,
           'label_S1_still': None if said is None else dict(items=[dict(id=k, in_reach=x[0], needs=x[1], cure=x[2], reason='read from the table') for k, x in said.items()])}
    for _ in range(calls):
        got = stage_checks(run, cfg, [('S1', before, after)], ask=lambda name, prompt, pics, schema, **kw: asked.append(dict(
            name=name, prompt=prompt, schema=schema, model=kw['model'], pics=[(Path(p).read_bytes(), n) for p, n in pics])),
            answer=ans.get, finished=lambda n: True, sleep=quiet, log=quiet)
    return run, ids, asked, got


STILL = dict(V1='cured', V2='still there', V3='cured', V4='cured', V5='still there', V6='worse')     # V2 motion2 (labelled); V5 cloth, V6 rim
SAID = {'L1': ('no', ['data#ch:cup'], 'none'), 'L2': ('yes', ['none'], 'bevel the rim in the look of the shot')}
cfg = dict(BOTH, closure_label='act', closure_verify='act')
run, ids, asked, got = silent('named_none', cfg, STILL, SAID, calls=2)
names = [a['name'] for a in asked]
assert names[-1] == 'label_S1_still' and sorted(names[:-1]) == sorted(['label_S1', A, B]), 'asked after the verify seats have answered, and once: %s' % names
q = asked[-1]
assert q['schema'] == 'label_schema.json' and q['model'] == 'codex' and q['pics'] == [(b'strip of S1fix', 'SHOT.png'), (b'middle of S1fix', 'MID.jpg')], 'the version that goes on'
assert 'L1. The problem: the cloth has no weave' in q['prompt'] and 'L2. The problem: the rim of the cup is faceted' in q['prompt'] and 'L3.' not in q['prompt'], \
    'what the author labelled and what was cured are not in this question'
assert 'What the judges who answered it said: seen in AFTER.png: still there; seen in AFTER.png: still there' in q['prompt'] and '`data#ch:cup` LOCKED (data)' in q['prompt'] \
    and '@' not in q['prompt'], q['prompt'][-900:]
rows = got['S1']['labels']
r = rows[ids['cloth']]
assert r['verdict'] == 'upheld' and r['needs'] == ['data#ch:cup'] and r['reach'] == 'data' and r['seat'] == 'label_S1_still' and r['reach_by'] == closing.REACH_BY, r
assert rows[ids['rim']]['verdict'] == 'refused' and rows[ids['rim']]['reach'] == 'shot' and rows[ids['rim']]['cure'].startswith('bevel the rim'), rows[ids['rim']]
assert rows['review:S1:motion1']['verdict'] == 'upheld' and 'reach_by' not in rows['review:S1:motion1'], 'the author\'s labels beside them, as before'
it = item(run, 'cloth')
assert it['state'] == 'left' and it['by'] == 'label' and it['open_reason'] == {'class': 'upstream_not_offered', 'detail': r['why'], 'needs': ['data#ch:cup']}, it
assert it['reach'] == 'data' and it['needs'] == ['data#ch:cup'] and it['reach_by'] == 'label seat, author named none' and it['label']['claim'] is None, it
assert 'found it still there; a cure needs a change of data#ch:cup' in it['why'] and 'the author of the fix named nothing' in it['why'] and it['history'][-1]['state'] == 'note'
# as the stage after it reads an item that was raised with its reach: left, not offered, and the reach is not the author's word
assert it['state'] == 'left' and it['open_reason']['class'] == 'upstream_not_offered' and it['reach_by'] not in (None, 'author', 'label check')
it = item(run, 'rim')
assert it['state'] == 'note' and it['after'] == 'still' and it['reach'] == 'shot' and it['reach_by'] == closing.REACH_BY and it['label']['check']['verdict'] == 'refused', it
assert 'reach_by' not in item(run, 'motion2') and item(run, 'motion2')['label']['claim'] == 'upstream', 'a labelled finding is the label check\'s'
kinds = {x['id']: x['kind'] for x in closing.classify(run)}
assert kinds[ids['cloth']] == 'open_reason' and kinds[ids['rim']] == 'note_not_followed', kinds

# a report writes the record and changes no settlement and no reach
run, ids, asked, got = silent('named_none_report', dict(BOTH, closure_label='report', closure_verify='report'), STILL, SAID)
it = item(run, 'cloth')
assert [a['name'] for a in asked][-1] == 'label_S1_still' and it['state'] == 'note' and it['by'] == 'triage_S1' and 'reach' not in it and 'reach_by' not in it and 'open_reason' not in it
assert it['label'] == dict(claim=None, by=None, reach_by=closing.REACH_BY, check=dict(it['label']['check'], verdict='upheld', needs=['data#ch:cup'], reach='data', seat='label_S1_still'))
# a seat that cannot tell, that names nothing the run locks, or that is silent gives no reach
for name, said in (('named_unsure', {'L1': ('cannot tell', ['none'], 'none'), 'L2': ('no', ['the weave'], 'none')}), ('named_silent', None)):
    run, ids, asked, got = silent(name, cfg, STILL, said)
    assert [got['S1']['labels'][ids[k]]['verdict'] for k in ('cloth', 'rim')] == ['unchecked', 'unchecked'], got['S1']['labels']
    assert all(item(run, k)['state'] == 'note' and item(run, k)['after'] == 'still' and 'reach' not in item(run, k) for k in ('cloth', 'rim')), 'no answer is no reach'
# nothing still there, or the verify key off: nobody is asked
run, ids, asked, got = silent('named_cured', cfg, {k: 'cured' for k in STILL}, SAID)
assert 'label_S1_still' not in [a['name'] for a in asked] and not closing.still_file(run, 'S1', 'S1fix').exists()
run, ids, asked, got = silent('named_noverify', dict(BOTH, closure_label='act'), STILL, SAID)
assert [a['name'] for a in asked] == ['label_S1'] and not closing.still_file(run, 'S1', 'S1fix').exists()
print('found still there in the version that goes on, and the author named nothing: one seat says what a cure needs; what is locked leaves the '
      'finding with that reach for the stage after it, a cure in the shot is said so', flush=True)


# the answer belongs to the version it was asked of, and is written once. A stage after the fix stage locks the shot
# again (a round that changed what is locked was kept) and asks the checks for the new version: what the seat said of
# the version before is not written again, and never over what another door has made of the finding since
def lock(run, tag, like=None, filed=False):
    """One more locked version of S1. like: its pictures are those of that version, byte for byte. filed: its check states the SHA-256 of its saved
    file, as every real lock's does (blend_of(tag)); the stand-in locks of this test state none unless a row is about the file."""
    out = run / 's' / ('lock_' + tag) / 'work' / 'out'
    if like:
        shutil.copytree(run / 's' / ('lock_' + like) / 'work' / 'out' / 'check', out / 'check')
        if filed:
            closure.write(out / 'check' / 'check.json', dict(rd(out / 'check' / 'check.json'), blend_sha256=blend_of(tag)))      # (the same pictures, a file of its own)
        return out
    (out / 'check' / 'reel').mkdir(parents=True)
    (out / 'check' / 'strip.png').write_bytes(b'strip of ' + tag.encode())
    (out / 'check' / 'mid_small.jpg').write_bytes(b'middle of ' + tag.encode())
    closure.write(out / 'check' / 'check.json', dict(dict(camera_path=[dict(equivalent_mm=50)]), **({'blend_sha256': blend_of(tag)} if filed else {})))
    closure.write(out / 'check' / 'reel.json', dict(frames=[40, 82]))
    for k in (40, 82):
        (out / 'check' / 'reel' / ('f%04d.jpg' % k)).write_bytes(b'frame %d of ' % k + tag.encode())
    return out


def planted(**names):
    """The same module with a rule taken out (a planted change): what it was, to put back."""
    was = {k: getattr(closing, k) for k in names}
    for k, v in names.items():
        setattr(closing, k, v)
    return was


SEATS2 = ['reopen_S1_codex0', 'reopen_S1_claude0']
CURED = lambda name: dict(items=[dict(id='V%d' % k, outcome='cured', reason='seen') for k in range(1, 9)]) if name.startswith('verify_') else None  # noqa: E731


def waits(run, fid, saw='S1fixre1', seats=None, question=None, **more):
    """As the stage of a kept round leaves the finding that round was kept for (a stand-in for that stage's write:
    the stage is the ONE writer of such an item's state): open, by reopen, its reason unverified, `reopen.credit`
    pending, what the round's own seats saw under `round_cure`; no `closing` and no `after`."""
    why = ('round 1 was kept on the answer of its own seats, who saw it cured on %s; it waits for the answer of seats that are not the round\'s '
           'about the version that goes on' % saw)
    with closure.ledger(run) as d:
        it = next(x for x in d['items'] if x['id'] == fid)
        if it['state'] != 'open':
            closure._past(it)
        for k in ('closing', 'after', 'after_version', 'after_why', 'after_level', 'after_passes'):
            it.pop(k, None)
        mine = list(seats or SEATS2)
        pin = closing.pinned(run / 's' / ('lock_' + saw) / 'work' / 'out').get('pin')
        it.update(dict(state='open', by='reopen', why=why, open_reason={'class': 'unverified', 'detail': why, 'needs': []}, at=time.time(),
                       reopen=dict(round=1, record='reopen/r1/round.json', decision='kept', outcome='cured', credit='pending'),
                       reopen_label=dict(verdict='upheld', level='data', needs=['data'], why='the data moves it'), reopen_checks=[dict(round=1, kept=True, outcome='cured')],
                       round_cure=dict(question=question or 'Is this still to be seen: "%s"' % it['text'],
                                       asked_of=dict(version=saw, proof='abc', frames=it.get('frames'), **({'pin': pin} if pin else {})), by=mine,
                                       author='sim_re1', answer='cured', margin={'asked': 2, 'against': 0, 'flip': 1, 'for': 2},
                                       evidence=dict(votes=[dict(seat='ck_S1', model='m', session=n, answer='cured') for n in mine]))), **more)


def credits(run, fid):
    """As that stage writes the item once the checks have returned (a stand-in again, with the fields that stage
    writes), from the item's `verify` alone: seen cured, a repair by reopen whose closing is built from that record
    (its seats, its version, its file), `reopen.credit` verify, the names in `evidence.votes` and the round's own
    rows under `evidence.round`; found still there, worse, or not told: left by reopen with the words of that
    answer (class still, worse, unverified); no answer on the item when the stage's clock ended: left with class
    bounds. No cure is credited then. Returns the item."""
    with closure.ledger(run) as d:
        it = next(x for x in d['items'] if x['id'] == fid)
        v = it['verify'] if isinstance(it.get('verify'), dict) else None
        n, own = len((v or {}).get('votes') or []), it['round_cure']
        closure._past(it)
        if v and v['outcome'] == 'cured':
            names = [x['name'] for x in v['votes']]
            seated(run, *names)                     # the seats of closure_verify that answered: the run's records of them
            it.update(state='repair', by='reopen', why='round %s: seen cured on %s by %s' % (it['reopen']['round'], v['version'], ', '.join(names)),
                      open_reason=None, reopen=dict(it['reopen'], credit='verify'), reopen_credit=dict(how='verify', of=v['version']), at=time.time(),
                      after='cured', after_version=v['version'],
                      evidence=dict(record=it['reopen']['record'], lock=v['version'], replaced=v.get('before'), data_version=2, votes=names, round=dict(votes=own['evidence']['votes'])),
                      closing=dict(question=v['question'], asked_of=dict(version=v['version'], proof='abc', frames=it.get('frames'), **({'pin': v['pin']} if v.get('pin') else {})),
                                   by=names, author=own['author'], answer='cured', margin={'asked': n, 'for': n, 'against': 0, 'flip': 1}))
        else:
            out = v['outcome'] if v else None
            words = ('round %s: of %s the seats that were asked after the round\'s own say %s (%s)' % (
                it['reopen']['round'], v['version'], out, v.get('why') or '; '.join('%s: %s' % (x['name'], x['reason']) for x in v['votes'])) if v else
                'round %s: the clock of the stage ended before a seat that is not the round\'s answered' % it['reopen']['round'])
            cls = 'bounds' if not v else 'worse' if out == 'worse' else 'still' if out == 'still there' else 'unverified'
            it.update(state='left', by='reopen', why=words, open_reason={'class': cls, 'detail': words, 'needs': []}, reopen=dict(it['reopen'], credit='none'),
                      reopen_credit=dict(how='none'), at=time.time(), **(dict(after='still' if cls in ('still', 'worse') else 'unverified', after_version=v['version']) if v else {}))
        return dict(it)


def round_after(name, forget=False):
    """The scene above; then a round that changed the data is kept as S1fixre1 for the cloth: its own seats saw it
    cured there, and the cloth waits for an answer by others (waits()). Then the stage asks the checks again: for
    the same version (a stage that is run again) and for the new one, twice. forget: the record of the seat's
    answer has lost the mark that it was written."""
    run, ids = silent(name, cfg, STILL, SAID)[:2]
    assert item(run, 'cloth')['state'] == 'left' and item(run, 'cloth')['by'] == 'label'
    fix, new = run / 's' / 'lock_S1fix' / 'work' / 'out', lock(run, 'S1fixre1', filed=True)
    waits(run, ids['cloth'])
    stage_rec(run / 'stage' / '5-reopen.json', dict(final=dict(S1=dict(version='S1fixre1', dir=str(new))), pending=[ids['cloth']]))
    if forget:
        f = closing.still_file(run, 'S1', 'S1fix')
        closure.write(f, {k: v for k, v in rd(f).items() if k != 'applied'})
    past, later = len(item(run, 'cloth')['history']), []
    for shots in ([('S1', run / 's' / 'lock_S1a' / 'work' / 'out', fix)], [('S1', fix, new)], [('S1', fix, new)]):
        got = stage_checks(run, cfg, shots, ask=lambda name, *a, **k: later.append(name), answer=CURED, finished=lambda n: True, sleep=quiet, log=quiet)
    return run, ids, later, got, past


run, ids, later, got, past = round_after('round_kept')
it = item(run, 'cloth')
assert it['state'] == 'open' and it['by'] == 'reopen' and closing.round_cure(it)['asked_of']['version'] == 'S1fixre1' and len(it['history']) == past, \
    'what the round\'s stage wrote stands: %s by %s' % (it['state'], it['by'])
assert it['verify']['version'] == 'S1fixre1' and it['verify']['outcome'] == 'cured' and 'after' not in it and 'closing' not in it and 'was' not in it, \
    'the answer of the seats of S1fixre1 is recorded on it, and nothing else of theirs: %s' % it
assert it['reach'] == 'data' and it['reach_of'] == 'S1fix', 'the reach a seat said of S1fix is on it as that stage left it'
assert sorted(later) == ['verify_S1fixre1_claude0', 'verify_S1fixre1_codex0'], 'the new version is asked for itself, once; nobody is asked of S1fix again: %s' % later
rec = rd(closing.still_file(run, 'S1', 'S1fix'))
assert rec['tag'] == 'S1fix' and rec['kept'] is True and rec['applied'] and rec['was'][ids['cloth']] == ['note', 'triage_S1'] and not closing.still_file(run, 'S1', 'S1fixre1').exists()
assert got['S1']['labels'][ids['cloth']]['asked_of'] == 'S1fix' and got['S1']['labels'][ids['cloth']]['verdict'] == 'upheld', 'what was said of S1fix stays on record as said of S1fix'
assert {x['id']: x['kind'] for x in closing.classify(run)}[ids['cloth']] == 'open', 'seen cured by the seats that were asked, and open until the round\'s stage has written it'
assert item(run, 'rim')['after'] == 'cured' and item(run, 'rim')['after_version'] == 'S1fixre1' and item(run, 'rim')['verify']['version'] == 'S1fixre1', 'the rest is asked of the new version'
# the stage credits the cure to those seats: a closing. A stage that is run again after that finds the ledger as it left it: no door of
# this module writes on the item of a kept round (not the reach seat, not the reach that a seat said of S1fix, which that stage left on it)
assert credits(run, ids['cloth'])['state'] == 'repair' and {x['id']: x['kind'] for x in closing.classify(run)}[ids['cloth']] == 'closed_evidence'
for plant in (False, True):
    led, was = closure.load(run)['items'], planted(round_item=lambda it: False) if plant else {}
    for shots in ([('S1', run / 's' / 'lock_S1a' / 'work' / 'out', run / 's' / 'lock_S1fix' / 'work' / 'out')], [('S1', run / 's' / 'lock_S1fix' / 'work' / 'out', run / 's' / 'lock_S1fixre1' / 'work' / 'out')]):
        stage_checks(run, cfg, shots, ask=quiet, answer=CURED, finished=lambda n: True, sleep=quiet, log=quiet)
    planted(**was)
    assert (closure.load(run)['items'] == led and not closing.still_file(run, 'S1', 'S1fixre1').exists()) is not plant, \
        'the plant "an item of a kept round is like any other" is seen' if plant else 'after the credit nothing is written on it: %s' % item(run, 'cloth')
# the mark is lost (a record an older tree wrote): what another door made of it since is still not written over, and the row says so
run, ids, later, got, past = round_after('round_overtaken', forget=True)
assert item(run, 'cloth')['state'] == 'open' and item(run, 'cloth')['by'] == 'reopen' and len(item(run, 'cloth')['history']) == past
rec = rd(closing.still_file(run, 'S1', 'S1fix'))
assert rec['result'][ids['cloth']]['overtaken'] == 'open by reopen since it was asked about' and rec['applied'], rec['result'][ids['cloth']]
# the planted change "write it again" (one record a shot, no mark, no look at what the finding is now) is seen
# (two guards hold it now: what another door made of it since, and that it is a kept round's item. The plant takes both out)
was = planted(still_file=lambda run, sid, tag=None: Path(run) / 'closure' / str(sid) / 'reach.json', _applied=lambda f, st: None, _overtaken=lambda st, it: None,
              _round_since=lambda it: None)
run, ids, later, got, past = round_after('round_plant')
it = item(run, 'cloth')
assert it['state'] == 'left' and it['by'] == 'label' and 'asked of S1fix found it still there' in it['why'] and len(it['history']) > past, \
    'the plant is seen: the answer about S1fix was written over what the round\'s stage wrote'
planted(**was)
print('a later stage locks the shot again: what the seat said of the version before is that version\'s, written once, and never over what another door '
      'made of the finding since; on the item of a kept round only the answer is recorded, before and after its credit; the planted "write again" is seen', flush=True)


# no fix of the shot was kept: what went to the author is in the version that goes on as it was. What the author gave
# no reach is put to the same seat the same way (the key closure_label alone: no seat of closure_verify is needed)
def unkept(name, cfg, said, later=None):
    """The scene with two findings a triage seat handed to the author (cloth, rim); the fix was thrown away. said: the
    seat's answer about them. later: {V: outcome} of the seats that are asked of a version S1are1 that a round after
    the fix stage made and kept; the seat that is then asked of S1are1 answers that the data holds it."""
    run, before = scene(name)[:2]
    hands_on(run, S1='S1a')                             # no fix was kept: the fix stage hands S1a on
    ids = {}
    for key, text in (('cloth', 'the cloth has no weave'), ('rim', 'the rim of the cup is faceted')):
        ids[key] = closure.add(run, 'real', 'S1', key, text, version='S1a')['id']
        closure.settle(run, ids[key], 'note', 'triage_S1', 'for the author of the fix')
    asked = []
    v = dict(items=[dict(id=k, outcome=o, reason='seen in AFTER.png: %s' % o) for k, o in (later or {}).items()])
    ans = {'label_S1': dict(items=[dict(id='L1', in_reach='no', needs=['data#ch:cup'], cure='none', reason='the table'),
                                   dict(id='L2', in_reach='cannot tell', needs=['none'], cure='none', reason='-')]),
           'verify_S1are1_codex0': v, 'verify_S1are1_claude0': v,
           'label_S1_still': None if said is None else dict(items=[dict(id=k, in_reach=x[0], needs=x[1], cure=x[2], reason='read from the table') for k, x in said.items()]),
           'label_S1_still_S1are1': dict(items=[dict(id='L1', in_reach='no', needs=['data#ch:crane'], cure='none', reason='the crane holds it')])}
    ask = lambda name, prompt, pics, schema, **kw: asked.append(dict(name=name, prompt=prompt, pics=[(Path(p).read_bytes(), n) for p, n in pics]))  # noqa: E731
    for shots in [[('S1', before, before)]] * 2 + ([[('S1', before, lock(run, 'S1are1'))]] * 2 if later else []):
        got = stage_checks(run, cfg, shots, ask=ask, answer=ans.get, finished=lambda n: True, sleep=quiet, log=quiet)
    return run, ids, asked, got


LABEL = dict(BOTH, closure_label='act')
run, ids, asked, got = unkept('unkept', LABEL, SAID)
assert [a['name'] for a in asked] == ['label_S1', 'label_S1_still'], 'asked once, after the label seat, and no seat of closure_verify: %s' % [a['name'] for a in asked]
q = asked[-1]
assert q['pics'] == [(b'strip of S1a', 'SHOT.png'), (b'middle of S1a', 'MID.jpg')], 'the pictures are of the version that goes on'
assert q['prompt'].startswith('Some problems of a shot went to the author of a fix, and no fix of the shot was kept: the version of the shot that goes\non is the one') \
    and 'L1. The problem: the cloth has no weave\nNo fix of the shot was kept: the version that goes on, S1a, is the one it was found in.' in q['prompt'] \
    and 'L2. The problem: the rim of the cup is faceted' in q['prompt'] and 'L3.' not in q['prompt'] and 'For each problem below you get the problem as it was stated. The' in q['prompt'] \
    and 'What the judges who answered it said' not in q['prompt'] and '`data#ch:cup` LOCKED (data)' in q['prompt'] and '@' not in q['prompt'], q['prompt']
assert silent('kept_words', cfg, STILL, SAID)[2][-1]['prompt'].startswith('Some problems of a shot were found again, by judges who were asked about them, in the version of the '
                                                                          'shot that goes\non. Nobody has said what a cure of them would need'), 'a kept fix: the words as they were'
rows = got['S1']['labels']
r = rows[ids['cloth']]
assert r['verdict'] == 'upheld' and r['needs'] == ['data#ch:cup'] and r['reach'] == 'data' and r['seat'] == 'label_S1_still' and r['reach_by'] == closing.REACH_BY and r['asked_of'] == 'S1a', r
it = item(run, 'cloth')
assert it['state'] == 'left' and it['by'] == 'label' and it['open_reason'] == {'class': 'upstream_not_offered', 'detail': r['why'], 'needs': ['data#ch:cup']}, 'the same form, the same fields'
assert it['reach'] == 'data' and it['needs'] == ['data#ch:cup'] and it['reach_by'] == closing.REACH_BY and it['label']['claim'] is None and it['history'][-1]['state'] == 'note'
assert it['why'].startswith('no fix of the shot was kept, and it is in the version that goes on, S1a, as it was; a cure needs a change of data#ch:cup'), it['why']
assert it['reach_by'] not in (None, 'author', 'label check'), 'as the stage after it reads an item that was raised with its reach'
it = item(run, 'rim')
assert it['state'] == 'note' and it.get('after') is None and it['reach'] == 'shot' and it['reach_by'] == closing.REACH_BY and it['label']['check']['verdict'] == 'refused', it
rec = rd(closing.still_file(run, 'S1', 'S1a'))
assert rec['kept'] is False and rec['tag'] == 'S1a' and rec['applied'] and sorted(rec['was']) == sorted(ids.values())
assert all('reach_by' not in item(run, 'motion%d' % k) or item(run, 'motion%d' % k)['reach_by'] != closing.REACH_BY for k in range(1, 6)), 'what the author labelled is the label check\'s'
# a report writes the record and changes nothing; a seat that is silent gives no reach; without the key nobody is asked
run, ids, asked, got = unkept('unkept_report', dict(BOTH, closure_label='report'), SAID)
it = item(run, 'cloth')
assert asked[-1]['name'] == 'label_S1_still' and it['state'] == 'note' and it['by'] == 'triage_S1' and 'reach' not in it and it['label']['check']['verdict'] == 'upheld'
run, ids, asked, got = unkept('unkept_silent', LABEL, None)
assert got['S1']['labels'][ids['cloth']]['verdict'] == 'unchecked' and item(run, 'cloth')['state'] == 'note' and 'reach' not in item(run, 'cloth')
run, ids, asked, got = unkept('unkept_off', dict(BOTH, closure_verify='act'), SAID)
assert asked == [] and not closing.still_file(run, 'S1', 'S1a').exists() and 'label' not in item(run, 'cloth')
# a round after the fix stage makes a version that is kept: the finding the seat left is asked of it like any stated
# problem (its question stands whatever the reach says). Cured: it is closed on the seats' evidence. Still there: the
# seat of that version says what a cure of it needs now, in a record of that version
both = dict(BOTH, closure_label='act', closure_verify='act')
todo = lambda run: [x['id'].split(':')[-1] for x in closing.to_verify(run, 'S1', 'S1are1')]  # noqa: E731
run, ids, asked, got = unkept('unkept_then_cured', both, SAID, later={'V%d' % k: 'cured' for k in range(1, 8)})
assert todo(run) == ['motion1', 'motion2', 'motion3', 'motion4', 'motion5', 'cloth', 'rim'], todo(run)
names = [a['name'] for a in asked]
assert names[:2] == ['label_S1', 'label_S1_still'] and sorted(names[2:]) == ['verify_S1are1_claude0', 'verify_S1are1_codex0'], names
it = item(run, 'cloth')
assert it['state'] == 'note' and it['by'] == 'verify' and it['after'] == 'cured' and it['after_version'] == 'S1are1' and it['history'][-1]['by'] == 'label', it
assert {x['id']: x['kind'] for x in closing.classify(run)}[ids['cloth']] == 'closed_evidence', 'left with what a cure needs, and cured by the round all the same'
assert got['S1']['labels'][ids['cloth']]['asked_of'] == 'S1a'
gone = {'V%d' % k: 'cured' for k in range(1, 8)}
run, ids, asked, got = unkept('unkept_then_still', both, SAID, later=dict(gone, V6='still there', V7='cured'))
names = [a['name'] for a in asked]
assert names[-1] == 'label_S1_still_S1are1' and names.count('label_S1_still') == 1 and names.count('label_S1_still_S1are1') == 1, names
assert 'L1. The problem: the cloth has no weave\nThe question that was asked of the version that goes on: ' in asked[-1]['prompt'] and 'L2.' not in asked[-1]['prompt'] \
    and asked[-1]['pics'][0] == (b'strip of S1are1', 'SHOT.png')
it = item(run, 'cloth')
assert it['state'] == 'left' and it['by'] == 'label' and it['needs'] == ['data#ch:crane'] and 'the seats that were asked of S1are1 found it still there' in it['why'], it
assert got['S1']['labels'][ids['cloth']]['asked_of'] == 'S1are1' and got['S1']['labels'][ids['rim']]['asked_of'] == 'S1a', 'where a finding was asked of two versions, the later answer'
assert rd(closing.still_file(run, 'S1', 'S1a'))['tag'] == 'S1a' and rd(closing.still_file(run, 'S1', 'S1are1'))['kept'] is True
print('no fix of the shot was kept: what its author gave no reach is put to the same seat, of the version that goes on; a later version that is kept is asked '
      'for itself, and closes on evidence what the seat had left', flush=True)


# a question carries at most 12 findings, as a triage question: a shot with more is asked in several questions of the
# same seat kind, every finding in exactly one of them, none dropped, and the record says which question held which
def many(name, n):
    """A shot of which no fix was kept, with n findings that went to its author. Every seat says of every finding of
    its own question that the data holds it, and claims that the first finding of the shot has a cure in the shot."""
    run, before = scene(name)[:2]
    ids = []
    for k in range(n):
        ids.append(closure.add(run, 'real', 'S1', 'part%02d' % k, 'the surface of part %02d is flat' % k, version='S1a')['id'])
        closure.settle(run, ids[-1], 'note', 'triage_S1', 'for the author of the fix')
    asked = {}

    def answer(seat):
        if seat == 'label_S1':
            return dict(items=[dict(id='L%d' % k, in_reach='cannot tell', needs=['none'], cure='none', reason='-') for k in (1, 2)])
        keys = re.findall(r'^(L\d+)\. The problem:', asked[seat], re.M)
        return dict(items=[dict(id=k, in_reach='no', needs=['data#ch:cup'], cure='none', reason='the table') for k in keys] + (
            [] if 'L1' in keys else [dict(id='L1', in_reach='yes', needs=['none'], cure='a word about a finding of another question', reason='-')]))
    got = stage_checks(run, LABEL, [('S1', before, before)], ask=lambda seat, prompt, *a, **k: asked.update({seat: prompt}), answer=answer,
                         finished=lambda n: True, sleep=quiet, log=quiet)
    return run, ids, asked, got


for n, want in ((12, [12]), (13, [12, 1]), (25, [12, 12, 1])):
    run, ids, asked, got = many('many%d' % n, n)
    names = ['label_S1_still'] + ['label_S1_still_q%d' % k for k in range(2, len(want) + 1)]
    assert sorted(asked) == sorted(['label_S1'] + names), 'findings: %d, questions: %s' % (n, sorted(asked))
    rec = rd(closing.still_file(run, 'S1', 'S1a'))
    assert [q['seat'] for q in rec['questions']] == names and [len(q['findings']) for q in rec['questions']] == want, rec['questions']
    held = [fid for q in rec['questions'] for fid in q['findings']]
    assert sorted(held) == sorted(ids) and len(set(held)) == n, 'every finding in exactly one question, none dropped'
    for q in rec['questions']:
        keys = re.findall(r'^(L\d+)\. The problem:', asked[q['seat']], re.M)
        assert keys == q['keys'] and len(keys) <= 12 and all(asked[q['seat']].count('part %s is flat' % fid[-2:]) == 1 for fid in q['findings']), \
            'the question of %s holds the findings the record names for it, each once' % q['seat']
        assert not [fid for fid in ids if fid not in q['findings'] and 'part %s is flat' % fid[-2:] in asked[q['seat']]], 'and no other'
    rows = got['S1']['labels']
    seat_of = {fid: q['seat'] for q in rec['questions'] for fid in q['findings']}
    assert all(rows[fid]['verdict'] == 'upheld' and rows[fid]['seat'] == rows[fid]['question'] == seat_of[fid] and rows[fid]['needs'] == ['data#ch:cup'] for fid in ids), \
        'a seat answers for the findings of its own question; its word about a finding of another question is not read'
    assert all(x['state'] == 'left' and x['by'] == 'label' and x['reach_by'] == closing.REACH_BY for x in closure.items(run, 'S1') if x['id'] in ids)
    assert len(set(asked[m] for m in names)) == len(names) and all(asked[m].startswith(asked[names[0]][:400]) for m in names), 'the same question text around other findings'
print('the bound of a question: 12 findings ask one seat, 13 two, 25 three; every finding is in exactly one question and the record says which', flush=True)


# a finding the seat left with what a cure needs, and a later stage that changes what is locked. The stage did not order
# a round for it (it has no check of it on a trial version) and left it; a round for other findings is kept. The verify
# seats ask it of the new version like a problem an author labelled: cured by all of them -> closed on their evidence,
# and the record names what was left before; still there, cannot tell, the same pictures -> it stays left, with its reach
def unordered(name, said, reach_seat=True, plant=None):
    """said: what the two verify seats of S1fixre1 answer about the cloth (everything else: cured). plant: a
    planted change of the module while the new version is asked."""
    run, ids = silent(name, cfg, STILL, SAID)[:2]
    fix, new = run / 's' / 'lock_S1fix' / 'work' / 'out', lock(run, 'S1fixre1')
    it = item(run, 'cloth')
    why = 'no check of it can be made on a trial version (no matching pair of locks): no round is ordered for it'
    closure.settle(run, it['id'], 'left', 'reopen', why, reopen_label=dict(order=False, verdict='unlabelled', no_check='no matching pair of locks', needs=it['needs']),
                   open_reason=dict(it['open_reason'], **{'class': 'upstream_not_offered', 'detail': why, 'needs': it['needs']}))
    stage_rec(run / 'stage' / '5-fix.json', dict(shots=dict(S1=dict(version='S1fix', dir=str(fix)))))
    stage_rec(run / 'stage' / '5-reopen.json', dict(final=dict(S1=dict(version='S1fixre1', dir=str(new))), not_ordered=[it['id']], no_check={it['id']: 'no matching pair of locks'},
                                                       ordered=['review:S1:motion2'], cured=['review:S1:motion2']))
    asked = {}

    def answer(seat):
        if seat.startswith('verify_'):
            return dict(items=[dict(id=k, outcome=said if 'cloth' in text else 'cured', reason='the picture: %s' % (said if 'cloth' in text else 'cured'))
                               for k, text in re.findall(r'^(V\d+)\. The problem as it was stated: (.*)$', asked[seat], re.M)])
        if seat.startswith('label_S1_still_') and reach_seat:
            return dict(items=[dict(id=k, in_reach='no', needs=['data#ch:crane'], cure='none', reason='the crane holds it') for k in re.findall(r'^(L\d+)\.', asked[seat], re.M)])
    was = planted(**(plant or {}))
    for _ in range(2):
        stage_checks(run, cfg, [('S1', fix, new)], ask=lambda seat, prompt, *a, **k: asked.update({seat: prompt}), answer=answer, finished=lambda n: True, sleep=quiet, log=quiet)
    planted(**was)
    return run, ids, asked, next(x for x in closing.classify(run) if x['id'] == ids['cloth']), why


VS = ['verify_S1fixre1_codex0', 'verify_S1fixre1_claude0']
run, ids, asked, row, why = unordered('unordered_cured', 'cured')
it = item(run, 'cloth')
assert it['state'] == 'note' and it['by'] == 'verify' and it['why'] == 'its question was asked of S1fixre1: cured' and it.get('open_reason') is None, it
assert it['was'] == dict(state='left', by='reopen', why=why, open_reason={'class': 'upstream_not_offered', 'detail': why, 'needs': ['data#ch:cup']}, reach='data',
                         needs=['data#ch:cup'], reach_by=closing.REACH_BY, reach_of='S1fix'), 'the item says what was left before, and of which version its reach was said'
assert it['reach'] is None and it['needs'] == [] and it['reach_of'] == 'S1fixre1', 'what a cure needed is what was left, not what the item says of the version that goes on'
c = row['record']['closing']
assert row['kind'] == 'closed_evidence' and c['asked_of'] == dict(version='S1fixre1', shown=STRIPS) and sorted(c['by']) == sorted(VS) and c['answer'] == 'cured' \
    and c['margin'] == dict(asked=2, cured=2, flip=1) and row['record']['was']['by'] == 'reopen' and row['record']['was']['needs'] == ['data#ch:cup'], row
assert rd(run / 'stage' / '5-reopen.json')['not_ordered'] == [ids['cloth']] and sorted(asked) == sorted(VS), 'the stage\'s record is its own; the seats of the new version, once'
# the twins: the round did not cure it
run, ids, asked, row, why = unordered('unordered_still', 'still there')
it = item(run, 'cloth')
assert it['state'] == 'left' and it['by'] == 'label' and it['needs'] == ['data#ch:crane'] and it['reach_by'] == closing.REACH_BY and it['after'] == 'still' \
    and 'the seats that were asked of S1fixre1 found it still there; a cure needs a change of data#ch:crane' in it['why'], it
assert row['kind'] == 'open_reason' and row['record']['open_reason']['class'] == 'upstream_not_offered' and it['reopen_label']['order'] is False \
    and rd(run / 'stage' / '5-reopen.json')['not_ordered'] == [ids['cloth']], 'left, listed as not ordered, with the seat\'s word of what a cure needs now'
assert sorted(asked) == sorted(VS + ['label_S1_still_S1fixre1'])
# a reach is the answer about the version that goes on, and no answer is no reach: found still there in S1fixre1, and the
# seat that is asked what a cure needs there is silent. The stage's settlement and its reason stand; what a seat said of
# S1fix is not on the item any more (a reader of the item would take it for the answer about S1fixre1), it is in S1fix's record
SAID_OF = 'What a seat said of %s (a cure needs data#ch:cup) is the record of that version, not of this one'
run, ids, asked, row, why = unordered('unordered_still_silent', 'still there', reach_seat=False)
it = item(run, 'cloth')
assert it['state'] == 'left' and it['by'] == 'reopen' and it['why'] == why and row['kind'] == 'open_reason', 'the stage\'s settlement and its reason stand'
assert it['reach'] is None and it['needs'] == [] and it['reach_of'] == 'S1fixre1' and it['reach_by'] == closing.REACH_BY and it['open_reason'] == {
    'class': 'still', 'needs': [], 'detail': 'of S1fixre1, the version that goes on, the seats that were asked found it still there, and nobody has said what a cure of it '
    'needs there. ' + SAID_OF % 'S1fix'}, it
assert row['record']['reach_of'] == 'S1fixre1' and it['label']['check']['verdict'] == 'unchecked' and it['label']['check']['needs'] == [], 'the item\'s own record of the seat is this version\'s'
got = closing.label_result(run, 'S1')[ids['cloth']]
assert got['verdict'] == 'unchecked' and got['asked_of'] == 'S1fixre1' and rd(closing.still_file(run, 'S1', 'S1fix'))['result'][ids['cloth']]['needs'] == ['data#ch:cup'], \
    'the answer about S1fix stays in the record of S1fix'
run, ids, asked, row, why = unordered('unordered_cannot', 'cannot tell')
it = item(run, 'cloth')
assert it['state'] == 'left' and it['by'] == 'reopen' and it['why'] == why and it['after'] == 'unverified' and 'was' not in it, it
assert row['kind'] == 'open_reason' and row['record']['open_reason']['class'] == 'unverified', 'seats who cannot tell close nothing'
assert it['reach'] is None and it['needs'] == [] and it['reach_of'] == 'S1fixre1' and it['open_reason']['detail'] == \
    'of S1fixre1, the version that goes on, it is not known whether it is still there (the seats that were asked could not tell), and nobody has said what a cure of it needs ' \
    'there. ' + SAID_OF % 'S1fix', it
# ... and pictures that did not change: a finding the seat left when no fix was kept (nobody ever asked its question),
# and a later version whose pictures are the same bytes: no evidence of a change, nobody is asked, it stays left
run, ids = unkept('unordered_same', both, SAID)[:2]
old, new = run / 's' / 'lock_S1a' / 'work' / 'out', lock(run, 'S1are1', like='S1a')
later = []
stage_checks(run, both, [('S1', old, new)], ask=lambda seat, *a, **k: later.append(seat), answer=lambda n: None, finished=lambda n: True, sleep=quiet, log=quiet)
it = item(run, 'cloth')
assert later == [] and it['state'] == 'left' and it['by'] == 'label' and it['after'] == 'unverified' and 'was' not in it and 'the same bytes' in it['verify']['why'], (later, it)
assert it['reach'] is None and it['needs'] == [] and it['reach_of'] == 'S1are1' and it['open_reason']['class'] == 'unverified' and it['why'] == it['open_reason']['detail'] \
    and it['why'].endswith(SAID_OF % 'S1a') and 'the version that goes on, S1a' not in it['why'] and it['history'][-1]['why'].startswith('no fix of the shot was kept'), it
# the planted change "an answer that is no answer counts as cured" is seen
run, ids, asked, row, why = unordered('unordered_plant', 'cannot tell', plant=dict(outcome=lambda answers: 'cured'))
assert item(run, 'cloth')['state'] == 'note' and row['kind'] == 'closed_evidence', 'the plant is seen: "cannot tell" closed a finding that was left'
print('a finding the seat left, a round that was not ordered for it: closed on the seats\' evidence of the new version when both see it cured, with what was left '
      'on the record; still there, cannot tell or unchanged pictures leave it; the planted "cannot tell closes" is seen', flush=True)

# an answer is the version's. A later version is asked again, unless every picture the answer was given on is the same
# there, byte for byte: then it stands for that version, the record says which version it was seen on, and nobody is asked
run, ids = silent('carried', cfg, STILL, SAID)[:2]
fix, new = run / 's' / 'lock_S1fix' / 'work' / 'out', lock(run, 'S1fixre1', like='S1fix')
stage_rec(run / 'stage' / '5-fix.json', dict(shots=dict(S1=dict(version='S1fix', dir=str(fix)))))
before = {x['id']: x['kind'] for x in closing.classify(run)}
stage_rec(run / 'stage' / '5-reopen.json', dict(final=dict(S1=dict(version='S1fixre1', dir=str(new)))))
stale = {x['id']: x for x in closing.classify(run)}
assert before['review:S1:motion1'] == 'closed_evidence' and stale['review:S1:motion1']['kind'] == 'note_not_followed' and \
    stale['review:S1:motion1']['record']['open_reason']['detail'] == 'cured on S1fix; nobody asked its question of the version that goes on, S1fixre1', \
    'the seats\' answer is of S1fix: until the new version is asked it says nothing of it'
later = []
for _ in range(2):
    stage_checks(run, cfg, [('S1', fix, new)], ask=lambda seat, *a, **k: later.append(seat), answer=lambda n: None, finished=lambda n: True, sleep=quiet, log=quiet)
assert later == [], 'the pictures of S1fixre1 are those of S1fix: nobody is asked again (%s)' % later
it = item(run, 'motion1')
sha = lambda b: __import__('hashlib').sha256(b).hexdigest()  # noqa: E731
assert it['verify']['version'] == 'S1fixre1' and it['verify']['seen_on'] == 'S1fix' and it['verify']['outcome'] == 'cured' and len(it['verify']['votes']) == 2 \
    and it['after'] == 'cured' and it['after_version'] == 'S1fixre1' and it['verify']['pictures'] == [sha(b'strip of S1fix'), sha(b'frame 40 of S1fix')], it['verify']
row = next(x for x in closing.classify(run) if x['id'] == 'review:S1:motion1')
assert row['kind'] == 'closed_evidence' and row['record']['closing']['asked_of'] == dict(version='S1fixre1', seen_on='S1fix', same_pictures=it['verify']['pictures'], shown=OWN1), row
# ... the seats saw the pictures of S1fix: where the item states the finding as measured of S1fix (`measured_on`, written by hand and taken off
# again), their answer does not stand against that measurement, to whatever version the same pictures carried it
with closure.ledger(run) as d:
    next(x for x in d['items'] if x['id'] == 'review:S1:motion1')['measured_on'] = {'lock_S1fix': dict(amount=2, unit='mm', nth=2)}
r = next(x for x in closing.classify(run) if x['id'] == 'review:S1:motion1')
assert r['kind'] == 'note_not_followed' and r['record']['open_reason']['class'] == 'still' \
    and 'measured of the version the answer was seen on, S1fix (`measured_on.lock_S1fix`)' in r['record']['open_reason']['detail'], r
with closure.ledger(run) as d:
    next(x for x in d['items'] if x['id'] == 'review:S1:motion1').pop('measured_on')
assert next(x for x in closing.classify(run) if x['id'] == 'review:S1:motion1') == row
it = item(run, 'cloth')
assert it['state'] == 'left' and it['by'] == 'label' and it['needs'] == ['data#ch:cup'] and it['label']['check']['seen_on'] == 'S1fix' and it['verify']['seen_on'] == 'S1fix' \
    and 'the seats that were asked of S1fixre1 found it still there' in it['why'], it
rec = rd(closing.still_file(run, 'S1', 'S1fixre1'))
assert rec['seats'] == [] and sorted(rec['carried']) == sorted([ids['cloth'], ids['rim']]) and rec['depends'] == rd(closing.still_file(run, 'S1', 'S1fix'))['depends']
assert item(run, 'motion3')['verify']['outcome'] == 'unverified' and 'seen_on' not in item(run, 'motion3')['verify'], 'what no seat ever answered is not carried'
# ... what a reach answer depends on is the pictures AND the table of what holds the shot: the same pictures with another table
# (here: the lens of the lock, which the table gives with its bound) is another question, and the seat is asked of that version
run, ids, asked, got = silent('table', cfg, STILL, SAID)
fix, new = run / 's' / 'lock_S1fix' / 'work' / 'out', lock(run, 'S1fixre1', like='S1fix')
closure.write(new / 'check' / 'check.json', dict(camera_path=[dict(equivalent_mm=54)]))
assert closing.reach_text(closing.reach(run, 'S1', fix)) != closing.reach_text(closing.reach(run, 'S1', new)), 'the two tables differ'
assert [p.read_bytes() for p, _ in closing._shot_pictures(fix)] == [p.read_bytes() for p, _ in closing._shot_pictures(new)], 'and the pictures do not'
later = []
stage_checks(run, cfg, [('S1', fix, new)], ask=lambda seat, *a, **k: later.append(seat), answer=lambda n: None, finished=lambda n: True, sleep=quiet, log=quiet)
rec = rd(closing.still_file(run, 'S1', 'S1fixre1'))
assert later == ['label_S1_still_S1fixre1'] and 'carried' not in rec and sorted(rec['ids'].values()) == sorted([ids['cloth'], ids['rim']]) \
    and rec['depends'] != rd(closing.still_file(run, 'S1', 'S1fix'))['depends'], (later, rec.get('carried'))
print('an answer of one version on a later one: asked again when a picture it was given on differs; where all are the same bytes it stands, and says where it was seen;\n'
      '  a reach answer is asked again when the table of what holds the shot is another', flush=True)

# ---------------------------------------------------------------- 5. the notes carry the ids of their findings, and the author answers by them
def noted(name):
    """Three findings a triage seat handed to the author of a fix (cup, rim, cloth), each with the seat's sentence."""
    run, before, after = scene(name)
    ids = {}
    for key, text, note, frames in (('cup', 'the cup floats over the saucer', 'At frame 41 the cup hangs a finger above the saucer.', [40, 44]),
                                    ('rim', 'the rim of the cup is faceted', 'The rim shows flat faces where it should be round.', None),
                                    ('cloth', 'the cloth has no weave', 'The cloth is a flat colour.', [7, 7])):
        ids[key] = closure.add(run, 'real', 'S1', key, text, version='S1a', frames=frames)['id']
        closure.settle(run, ids[key], 'note', 'triage_S1', 'a viewer would see a fault', note=note)
    return run, before, after, ids


run, before, after, ids = noted('ids')
plain = closure.notes_text(run, 'S1')
assert plain == closure.NOTES_HEAD + ('- The cloth is a flat colour. (frame 7)\n- At frame 41 the cup hangs a finger above the saucer. (frames 40 to 44)\n'
                                      '- The rim shows flat faces where it should be round.\n'), 'without the keys the note is the seat\'s sentences alone, as before: %r' % plain
assert closure.notes_text(run, 'S1', ids=False) == plain and '[' not in plain
for c, want in ((dict(BOTH), False), (dict(BOTH, closure_standard='report', closure_label='report', closure_verify='act'), False),
                (dict(BOTH, closure_standard='act'), True), (dict(BOTH, closure_label='act'), True)):
    assert closing.note_ids(c) is want, c
told = closure.notes_text(run, 'S1', ids=True)
assert told.startswith(closure.NOTES_HEAD + closure.NOTES_IDS) and told.count('\n- [') == 3, told
assert '- [%s] At frame 41 the cup hangs a finger above the saucer. (frames 40 to 44)\n  The finding as it was raised: the cup floats over the saucer\n' % ids['cup'] in told, told
assert '- [%s] The rim shows flat faces where it should be round.\n  The finding as it was raised: the rim of the cup is faceted\n' % ids['rim'] in told, told
# the author answers two of them by their ids, one as a problem of the data; a third line names an id no finding has
FIX = '\n'.join(['Lowered the key light.', '[%s] moved the saucer up 4 mm, the cup now rests on it' % ids['cup'], '- [%s]: DATA FIXED: the weave is in the set' % ids['cloth'],
                 '[real:S1:handle] thickened the handle', '[%s] a second line about the cup' % ids['cup'], 'the rim: bevelled'])
before_led = closure.load(run)
said = closing.note_answers(run, 'S1', notes=FIX)
assert said == {ids['cup']: dict(by='S1fix', words='moved the saucer up 4 mm, the cup now rests on it', upstream=False),
                ids['cloth']: dict(by='S1fix', words='the weave is in the set', upstream=True)}, said
assert item(run, 'cup')['author_says'] == said[ids['cup']] and item(run, 'cloth')['author_says']['upstream'] is True and 'author_says' not in item(run, 'rim'), \
    'joined by the id; a line that names the finding in words only is not read'
strip = lambda d: [{k: v for k, v in x.items() if k not in ('author_says', 'at')} for x in d['items']]  # noqa: E731
assert strip(closure.load(run)) == strip(before_led), 'what the author says changes no state and no reason'
assert {x['id']: x['kind'] for x in closing.classify(run)} == {x['id']: x['kind'] for x in closing.classify(run, before_led)}, 'and no closing reads it'
assert closing.note_answers(run, 'S1', notes=FIX) == said and closing.note_answers(run, 'S1', notes='') == {}
# a problem the stage entered from the author's own `DATA FIXED` line that names a finding by its id: the label is about that finding
run, before, after, ids = noted('twin')
twin = closure.add(run, 'review', 'S1', 'motion6', '[%s] the cup lands where the data puts it' % ids['cup'], level='report', version='S1a')
closure.settle(run, twin['id'], 'left', 'sched', LEFT)
closing.note_answers(run, 'S1', notes='DATA FIXED: [%s] the cup lands where the data puts it\n' % ids['cup'])
assert item(run, 'motion6')['of'] == ids['cup'] and item(run, 'cup')['author_says'] == dict(by='S1fix', words='the cup lands where the data puts it', upstream=True)
assert 'of' not in item(run, 'motion1')
st, asked, res = check(run, before, dict(BOTH, closure_label='act'), {'L1': ('no', ['data#ch:cup'], 'none'), 'L2': ('cannot tell', ['none'], 'none'),
                                                                      'L3': ('no', ['data#ch:cup'], 'none')})
assert 'L3. The problem: the cup floats over the saucer At frame 41 the cup hangs a finger above the saucer.' in asked[0]['prompt'], \
    'the seat is asked about the finding the label names, in the finding\'s words: %s' % asked[0]['prompt'][-700:]
assert res[twin['id']]['of'] == ids['cup'] and res[twin['id']]['verdict'] == 'upheld' and 'of' not in res['review:S1:motion1'], res[twin['id']]
with closure.ledger(run) as d:                       # the verify seats found both still there in the version that goes on
    for x in d['items']:
        if x['id'] in (ids['cup'], ids['rim']):
            x['verify'] = dict(version='S1fix', outcome='still there')
assert [x['id'] for x in closing.still_items(run, 'S1', 'S1fix')] == [ids['rim']], \
    'a finding that a label names is that label\'s: nobody is asked a second time what its cure needs; the one beside it is asked'
print('with the keys acting, a note carries the id and the words of its finding; what the author writes under an id is on that item, and a label '
      'that names an id is checked as a label on that finding', flush=True)

# a stage that leaves a labelled problem open for a later round to act on: the label check takes the open item too
later = tmp / 'openlabel'
later.mkdir()
fid = closure.add(later, 'review', 'S1', 'motion1', 'the hand should close a frame later', level='report', version='S1a')['id']
assert [x['id'] for x in closing.label_items(later, 'S1')] == [fid], 'an open item that a fix session labelled'
closure.settle(later, fid, 'dismissed', 'triage_S1', 'no fault a viewer would see')
assert closing.label_items(later, 'S1') == [], 'what another seat settled is not the label\'s'
closure.settle(later, fid, 'left', 'sched', 'no later session may move what the data moves')
assert [x['id'] for x in closing.label_items(later, 'S1')] == [fid], 'as the fix stage leaves it'
print('an open item that stands on a label is taken as the one the stage left', flush=True)
# ---------------------------------------------------------------- 6. the verify question: its bound, and what a problem was asked on
def framed(name, n, reel=True, strip=(), where=lambda k: 'in frames %d to %d' % (10 * k, 10 * k + 2), strip_after=None, size=(480, 272), take=None):
    """A shot with n notes for the author of a kept fix; note k names frames 10k to 10k+2. reel: both locks keep a
    picture of each (the reel's frame 10k+1, another picture in each version). strip: the frames the strips hold
    (strip_after: those of the fix version's, where they differ). size: the strips' size in pixels as their file
    says it (four moments in two rows of two: tiles of 240 x 136), None: a file that is no picture. take: the
    grid of a long take (its strip is rows of three)."""
    run, outs, ids = tmp / name, [], []
    for tag in ('S1a', 'S1fix'):
        out = run / 's' / ('lock_' + tag) / 'work' / 'out'
        (out / 'check' / 'reel').mkdir(parents=True)
        head = bytes.fromhex('89504e470d0a1a0a0000000d49484452') + struct.pack('>II', *size) if size else b''
        (out / 'check' / 'strip.png').write_bytes(head + b'strip of ' + tag.encode())
        (out / 'check' / 'mid_small.jpg').write_bytes(b'middle of ' + tag.encode())
        held = strip_after if tag == 'S1fix' and strip_after is not None else strip
        closure.write(out / 'check' / 'check.json', dict(proofs={'strip.png': dict(frames=list(held))}, **(dict(take=dict(grid=list(take))) if take else {})))
        if reel:
            closure.write(out / 'check' / 'reel.json', dict(frames=[10 * k + 1 for k in range(1, n + 1)]))
            for k in range(1, n + 1):
                (out / 'check' / 'reel' / ('f%04d.jpg' % (10 * k + 1))).write_bytes(('frame %d of %s' % (10 * k + 1, tag)).encode())
        outs.append(out)
    for k in range(1, n + 1):
        it = closure.add(run, 'real', 'S1', 'p%d' % k, ('thing %d is wrong %s' % (k, where(k))).strip(), version='S1a')
        closure.settle(run, it['id'], 'note', 'triage_S1', 'for the author of the fix')
        ids.append(it['id'])
    hands_on(run, S1='S1fix')                           # the fix was kept: the fix stage hands S1fix on
    return run, outs[0], outs[1], ids


def put(run, before, after, said=None, silent=(), extra=None):
    """Every seat answers `said` (a word, or {key: word}) for the problems of its own question; extra: {seat: {key:
    word}} a seat says beside that."""
    asked = []
    as_stage(run, [('S1', before, after)])
    st = closing.verify_begin(run, VCFG, 'S1', before, after, ask=lambda name, prompt, pics, schema, **kw: asked.append(dict(
        name=name, prompt=prompt, pics=[n for _, n in pics], keys=re.findall(r'^(V\d+)\. The problem', prompt, re.M))), log=quiet)
    word = lambda k: said.get(k, 'cured') if isinstance(said, dict) else said or 'cured'  # noqa: E731
    got = {a['name']: dict(items=[dict(id=k, outcome=o, reason='seen') for k, o in dict({k: word(k) for k in a['keys']}, **(extra or {}).get(a['name'], {})).items()])
           for a in asked if a['name'] not in silent}
    assert closing.verify_step(run, VCFG, 'S1', 'S1fix', answer=got.get, finished=lambda n: True, final=True, log=quiet)
    return st, asked, closing.verify_result(run, 'S1', 'S1fix')


VCFG = dict(BOTH, closure_verify='act')
for n, parts in ((6, [6]), (7, [6, 1]), (13, [6, 6, 1])):
    run, before, after, ids = framed('framed%d' % n, n)
    st, asked, res = put(run, before, after)
    panels = rd(closing.verify_file(run, 'S1', 'S1fix'))['panels']
    assert [len(x['keys']) for x in panels] == parts and [k for x in panels for k in x['keys']] == ['V%d' % k for k in range(1, n + 1)], (n, panels)
    assert [f for x in panels for f in x['findings']] == ids, 'every problem is in exactly one question'
    assert [a['name'] for a in asked] == ['verify_S1fix_%s0%s' % (fam, '' if q == 1 else '_q%d' % q) for q in range(1, len(parts) + 1) for fam in ('codex', 'claude')], [a['name'] for a in asked]
    for a in asked:                                  # a question holds its own problems, and the frames of each of them in both versions
        mine = next(x for x in panels if a['name'] in x['seats'])
        assert a['keys'] == mine['keys'] and a['pics'] == ['BEFORE.png', 'AFTER.png'] + [x for k in mine['keys'] for x in ('%s_before.jpg' % k, '%s_after.jpg' % k)], (a['name'], a['pics'])
        assert len(a['pics']) <= 2 + closing.LOAD and all('Its frames before and after: %s_before.jpg, %s_after.jpg' % (k, k) in a['prompt'] for k in mine['keys'])
    rows = {r['id']: r for r in closing.classify(run)}
    for k, fid in enumerate(ids, 1):
        c = rows[fid]['record'].get('closing') or {}
        assert rows[fid]['kind'] == 'closed_evidence' and c['asked_of'] == dict(
            version='S1fix', shown='asked on its own frames of both versions (V%d_before.jpg, V%d_after.jpg) and the strips' % (k, k)), (n, k, rows[fid])
        assert len(c['by']) == 2 and all(('_q' in x) == (k > 6) for x in c['by']), 'answered by the two seats of its own question: %s' % c['by']
# the seats of the second question are silent, and a seat of the first speaks about the seventh problem: nobody saw it cured
run, before, after, ids = framed('framed7silent', 7)
st, asked, res = put(run, before, after, silent=('verify_S1fix_codex0_q2', 'verify_S1fix_claude0_q2'), extra={'verify_S1fix_codex0': dict(V7='cured'), 'verify_S1fix_claude0': dict(V7='cured')})
kinds = {r['id']: r['kind'] for r in closing.classify(run)}
assert res[ids[6]]['outcome'] == 'unverified' and kinds[ids[6]] == 'note_not_followed' and [kinds[x] for x in ids[:6]] == ['closed_evidence'] * 6, (res[ids[6]], kinds)
assert [v['name'] for v in res[ids[6]]['votes']] == ['verify_S1fix_codex0_q2', 'verify_S1fix_claude0_q2'], 'a seat answers for the problems of its own question, and for no other'
# thirteen problems that name no frames: the bound of a question is twelve problems
run, before, after, ids = framed('plain13', 13, reel=False, where=lambda k: '')
st, asked, res = put(run, before, after)
panels = rd(closing.verify_file(run, 'S1', 'S1fix'))['panels']
assert [len(x['keys']) for x in panels] == [12, 1] and all(a['pics'] == ['BEFORE.png', 'AFTER.png'] for a in asked) and len(asked) == 4, panels
assert {r['record']['closing']['asked_of']['shown'] for r in closing.classify(run)} == {STRIPS}, 'asked on the strips, and the record says why'
# frames that no picture of the locks holds: the seats are told, and their "cured" is no cure
run, before, after, ids = framed('noframes', 1, reel=False, strip=(1, 33, 64, 96), where=lambda k: 'in frames 40 to 44')
st, asked, res = put(run, before, after)
r, it = res[ids[0]], item(run, 'p1')
assert 'The pictures you have do not hold the frames this problem names (frames 40 to 44). If they do not show it, answer "cannot tell".' in asked[0]['prompt'], asked[0]['prompt'][-400:]
assert r['outcome'] == 'unverified' and r['said'] == 'cured' and r['why'] == closing.NOT_SHOWN and len(r['votes']) == 2 and r['shown'].startswith(
    'asked on the strips, which hold none of the frames the problem names (frames 40 to 44)'), r
row = next(x for x in closing.classify(run) if x['id'] == ids[0])
assert it['after'] == 'unverified' and it['after_why'] == closing.NOT_SHOWN and row['kind'] == 'note_not_followed' and row['record']['open_reason']['class'] == 'unverified', (it, row)
run, before, after, ids = framed('noframes_still', 1, reel=False, strip=(1, 33, 64, 96), where=lambda k: 'in frames 40 to 44')
st, asked, res = put(run, before, after, said='still there')
assert res[ids[0]]['outcome'] == 'still there' and item(run, 'p1')['after'] == 'still', 'seats who see it still there are heard whatever they were shown'
# both strips hold a frame the problem names: asked on the strips; the record says how many of the named frames each strip
# holds, which, and the size of a tile; the seats are told the tile's size and when "cannot tell" is the answer
IN = dict(reel=False, strip=(1, 33, 64, 96), where=lambda k: 'in frames 61 to 65')
OF = 'of the 5 frames the problem names (frames 61 to 65) the strip before %s and the strip after %s'
run, before, after, ids = framed('instrip', 1, **IN)
st, asked, res = put(run, before, after)
row = next(x for x in closing.classify(run) if x['id'] == ids[0])
assert row['kind'] == 'closed_evidence' and row['record']['closing']['asked_of']['shown'] == \
    'asked on the strips: ' + OF % ('holds 1 (frame 64)', 'holds 1 (frame 64)') + ', each on a tile of 240 x 136 px' and 'do not hold' not in asked[0]['prompt'], row
assert ('The strips show frame 64 of the frames this problem names (frames 61 to 65), each on a tile of 240 x 136 px. If the problem is smaller than a tile of '
        'that size can show, answer "cannot tell".') in asked[0]['prompt'], asked[0]['prompt'][-400:]
sh = rd(closing.verify_file(run, 'S1', 'S1fix'))['shown'][ids[0]]
assert sh['named'] == [61, 65] and sh['strips'] == dict(before=[64], after=[64]) and sh['tile'] == [[240, 136], [240, 136]], sh
# a long take's strip is rows of three: five stills on 720 x 272 are tiles of 240 x 136; two named frames on the strips are both counted
run, before, after, ids = framed('instrip_take', 1, reel=False, strip=(1, 60, 62, 180, 240), where=lambda k: 'in frames 58 to 63', size=(720, 272), take=(1, 60, 62, 180, 240))
st, asked, res = put(run, before, after)
assert res[ids[0]]['outcome'] == 'cured' and res[ids[0]]['shown'] == 'asked on the strips: of the 6 frames the problem names (frames 58 to 63) the strip before holds 2 ' \
    '(frames 60, 62) and the strip after holds 2 (frames 60, 62), each on a tile of 240 x 136 px', res[ids[0]]
# the strips hold a named frame in ONE version only: nothing was shown of the other version, so a "cured" is no cure
for name, sb, sa, words in (('instrip_before', (1, 33, 64, 96), (1, 33, 70, 96), ('holds 1 (frame 64)', 'holds none')),
                            ('instrip_after', (1, 33, 70, 96), (1, 33, 64, 96), ('holds none', 'holds 1 (frame 64)')),
                            ('instrip_apart', (1, 33, 62, 96), (1, 33, 64, 96), ('holds 1 (frame 62)', 'holds 1 (frame 64)'))):
    run, before, after, ids = framed(name, 1, **dict(IN, strip=sb, strip_after=sa))
    st, asked, res = put(run, before, after)
    r, it = res[ids[0]], item(run, 'p1')
    assert r['outcome'] == 'unverified' and r['said'] == 'cured' and r['why'] == closing.NOT_SHOWN and it['after'] == 'unverified' and r['shown'] == \
        'asked on the strips: ' + OF % words + ': no frame it names is shown in both versions', (name, r)
    assert 'The pictures you have do not hold a frame this problem names (frames 61 to 65) in both versions. If they do not show it, answer "cannot tell".' in asked[0]['prompt']
    assert next(x for x in closing.classify(run) if x['id'] == ids[0])['kind'] == 'note_not_followed', name
    run, before, after, ids = framed(name + '_still', 1, **dict(IN, strip=sb, strip_after=sa))
    st, asked, res = put(run, before, after, said='worse')
    assert res[ids[0]]['outcome'] == 'worse' and item(run, 'p1')['after'] == 'still', 'seats who see it worse are heard'
# a strip whose size cannot be read: the record could not say what a tile shows, so it shows nothing
run, before, after, ids = framed('instrip_nosize', 1, **dict(IN, size=None))
st, asked, res = put(run, before, after)
assert res[ids[0]]['outcome'] == 'unverified' and res[ids[0]]['shown'].endswith(': the size of a tile of the strips cannot be read'), res[ids[0]]
# the stricter reading by its one line: no cure on the strips for a problem that names frames
closing.STRIP_SHOWS = False
run, before, after, ids = framed('instrip_strict', 1, **IN)
st, asked, res = put(run, before, after)
run2, before2, after2, ids2 = framed('plain_strict', 1, reel=False, strip=(1, 33, 64, 96), where=lambda k: '')
st2, asked2, res2 = put(run2, before2, after2)
closing.STRIP_SHOWS = True
assert res[ids[0]]['outcome'] == 'unverified' and res[ids[0]]['said'] == 'cured' and res[ids[0]]['shown'].endswith(
    ': a tile of a strip is not taken as a picture of a problem that names frames'), res[ids[0]]
assert res2[ids2[0]]['outcome'] == 'cured' and res2[ids2[0]]['shown'] == STRIPS, 'a problem that names no frames is heard on the strips either way'
# the planted change "the strips hold every frame" (a cure seen without the frames the problem names) is seen
keep = closing._strip_frames
closing._strip_frames = lambda out: list(range(1, 200))
run, before, after, ids = framed('noframes_plant', 1, reel=False, strip=(1, 33, 64, 96), where=lambda k: 'in frames 40 to 44')
st, asked, res = put(run, before, after)
closing._strip_frames = keep
assert res[ids[0]]['outcome'] == 'cured' and next(x for x in closing.classify(run) if x['id'] == ids[0])['kind'] == 'closed_evidence', 'the plant is seen: it closed'
# the planted change "one question for all, twelve pictures" (as it was): the seventh problem is asked without its frames
keepf, keepl = closing.FRAMES, closing.LOAD
closing.FRAMES = closing.LOAD = 99
run, before, after, ids = framed('framed7plant', 7)
st, asked, res = put(run, before, after)
closing.FRAMES, closing.LOAD = keepf, keepl
assert len(asked) == 2 and len(asked[0]['pics']) == 16 > 2 + closing.LOAD, 'the plant is seen: one question, more pictures than a question carries'
print('the verify question: 6, 7 and 13 problems that name frames ask one, two and three questions of the same seats, each problem in one with its own frames; '
      'no frames named: asked on the strips, on record; frames no picture holds in both versions: the seats are told and their "cured" is no cure; '
      'a named frame on both strips: counted, with the count for each version and the size of a tile on record and in the question', flush=True)
# ---------------------------------------------------------------- 7. an item says of its reach what was said of the version that goes on
def then_kept(name, answers, cfg=None):
    """No fix was kept (S1a goes on) and the seat left the cloth with what a cure of S1a needs (data#ch:cup); then a
    later version S1are1 is kept. answers: what the seats that are asked of S1are1 say ({seat: answer}); V6 is the
    cloth's question. The checks are called twice, as a stage that is run again."""
    run, ids, asked, got = unkept(name, both, SAID)
    assert item(run, 'cloth')['reach'] == 'data' and item(run, 'cloth')['needs'] == ['data#ch:cup'] and item(run, 'cloth')['reach_of'] == 'S1a'
    old, new = run / 's' / 'lock_S1a' / 'work' / 'out', lock(run, 'S1are1')
    names = []
    for _ in range(2):
        stage_checks(run, cfg or both, [('S1', old, new)], ask=lambda seat, *a, **k: names.append(seat), answer=answers.get, finished=lambda n: True, sleep=quiet, log=quiet)
    return run, ids, names, old, new


def says(v6, rest='cured'):
    return dict(items=[dict(id='V%d' % k, outcome=(v6 if k == 6 else rest), reason='seen: %s' % (v6 if k == 6 else rest)) for k in range(1, 8)])


VA = ['verify_S1are1_codex0', 'verify_S1are1_claude0']
THERE = {n: says('still there') for n in VA}
OF_A = 'What a seat said of S1a (a cure needs data#ch:cup) is the record of that version, not of this one'
# the seats of S1are1 find the cloth still there, and the seat that is asked what a cure of it needs NOW cannot tell: the item
# says no reach (no answer is no reach); the answer about S1a is S1a's record, and the item's reason names it as that
for name, seat in (('reach_cannot', dict(items=[dict(id='L1', in_reach='cannot tell', needs=['none'], cure='none', reason='-')])), ('reach_silent', None)):
    run, ids, names, old, new = then_kept(name, dict(THERE, label_S1_still_S1are1=seat))
    it, row = item(run, 'cloth'), closing.label_result(run, 'S1')[ids['cloth']]
    assert names.count('label_S1_still_S1are1') == 1 and row['verdict'] == 'unchecked' and row['asked_of'] == 'S1are1' and row['needs'] == [], (names, row)
    assert it['state'] == 'left' and it['by'] == 'label' and it['after'] == 'still' and it['after_version'] == 'S1are1', it
    assert it['reach'] is None and it['needs'] == [] and it['reach_of'] == 'S1are1' and it['reach_by'] == closing.REACH_BY, 'what the seat said of S1a is not on the item as S1are1\'s: %s' % it
    assert it['why'] == 'of S1are1, the version that goes on, the seats that were asked found it still there, and nobody has said what a cure of it needs there. ' + OF_A \
        and it['open_reason'] == {'class': 'still', 'detail': it['why'], 'needs': []} and 'the version that goes on, S1a' not in it['why'], it
    assert it['label']['check']['verdict'] == 'unchecked' and it['label']['check']['needs'] == [] and it['history'][-1]['why'].startswith('no fix of the shot was kept'), it
    assert rd(closing.still_file(run, 'S1', 'S1a'))['result'][ids['cloth']]['needs'] == ['data#ch:cup'], 'the answer about S1a stays in the record of S1a'
    kind = next(x for x in closing.classify(run) if x['id'] == ids['cloth'])
    assert kind['kind'] == 'open_reason' and kind['record']['open_reason']['class'] == 'still' and kind['record']['reach_of'] == 'S1are1', kind
# ... the seat finds a cure in the reach of a fix of the shot: that is the item's reach now, and nothing upstream is named
run, ids, names, old, new = then_kept('reach_shot', dict(THERE, label_S1_still_S1are1=dict(items=[dict(id='L1', in_reach='yes', needs=['none'], cure='weave it in the look', reason='-')])))
it = item(run, 'cloth')
assert it['state'] == 'left' and it['reach'] == 'shot' and it['needs'] == [] and it['reach_of'] == 'S1are1' and it['open_reason']['class'] == 'still' and it['open_reason']['needs'] == [] \
    and it['why'].startswith('the seats that were asked of S1are1 found it still there; a cure is in the reach of a fix of the shot (label_S1_still_S1are1:'), it
# ... the seat names what holds it now: that answer, of that version
run, ids, names, old, new = then_kept('reach_new', dict(THERE, label_S1_still_S1are1=dict(items=[dict(id='L1', in_reach='no', needs=['data#ch:crane'], cure='none', reason='the crane')])))
it = item(run, 'cloth')
assert it['reach'] == 'data' and it['needs'] == ['data#ch:crane'] and it['reach_of'] == 'S1are1' and it['open_reason']['class'] == 'upstream_not_offered' and 'asked of S1are1' in it['why'], it
# ... the seats of S1are1 cannot tell whether it is still there: nobody is asked what a cure needs, and the item says no reach
run, ids, names, old, new = then_kept('reach_unseen', {n: says('cannot tell') for n in VA})
it = item(run, 'cloth')
assert 'label_S1_still_S1are1' not in names and it['state'] == 'left' and it['by'] == 'label' and it['after'] == 'unverified' and it['reach'] is None and it['needs'] == [] \
    and it['reach_of'] == 'S1are1' and it['open_reason']['class'] == 'unverified' and it['why'].endswith(OF_A), it
# ... with closure_verify reporting only (its answer is not the ledger's), the seat's "cannot tell" still takes the reach of S1a off the item
run, ids, names, old, new = then_kept('reach_report', dict(THERE, label_S1_still_S1are1=None), cfg=dict(BOTH, closure_label='act', closure_verify='report'))
it = item(run, 'cloth')
assert it['reach'] is None and it['needs'] == [] and it['reach_of'] == 'S1are1' and it['open_reason']['class'] == 'still' and it['why'].endswith(OF_A) and it.get('after') is None, it
# the planted change "the earlier answer stays on the item" is seen
was = planted(_reach_gone=lambda *a: {})
run, ids, names, old, new = then_kept('reach_plant', dict(THERE, label_S1_still_S1are1=None))
planted(**was)
assert item(run, 'cloth')['needs'] == ['data#ch:cup'] and item(run, 'cloth')['reach'] == 'data', 'the plant is seen: the item carries what was said of S1a as its reach'
# as the stage that orders a round upstream reads an item (where the tree has that stage): through the door it calls
# (Closure.checks_of), the cloth is one it would take while S1a goes on, and is none once the seat of S1are1 cannot tell
try:
    import reopen
except ImportError:
    reopen = None
run, ids, asked, got = unkept('reach_reader', both, SAID)
old, new = run / 's' / 'lock_S1a' / 'work' / 'out', lock(run, 'S1are1')
keep = closing.checks
closing.checks = lambda r, c, shots, **kw: keep(r, c, shots, ask=quiet, answer=dict(THERE, label_S1_still_S1are1=None).get, finished=lambda n: True, sleep=quiet, **kw)
door = closure.Closure(dict(CFG=both, RUN=str(run), log=quiet))
before = dict(item(run, 'cloth'))
door.checks_of([('S1', str(old), str(new))])
closing.checks = keep
it = item(run, 'cloth')
assert before['reach'] == 'data' and it['reach'] is None and it['needs'] == [] and it['open_reason']['class'] == 'still', it
if reopen:
    assert reopen.raised(before) and reopen.levels(before) == ['data'] and reopen.reach_of(before) == 'data', 'while S1a goes on the stage would take it'
    assert not reopen.raised(it) and reopen.levels(it) == [] and reopen.reach_of(it) is None, 'the stage reads no reach of S1are1 on the item'
print('an item\'s reach is the answer about the version that goes on: a later version whose seat cannot tell, is silent, or was not asked leaves the item without a '
      'reach, and the earlier answer in its own record; the planted "it stays on the item" is seen%s' % ('; read by the stage that orders rounds' if reopen else ''), flush=True)

# ---------------------------------------------------------------- 8. written once: the mark, and the look at what the item is now
# every answer has two guards. The mark: a second call for the same version writes nothing, not even the mark again
run, ids, asked, got = silent('once_mark', cfg, STILL, SAID)
files = [closing.label_file(run, 'S1'), closing.verify_file(run, 'S1', 'S1fix'), closing.still_file(run, 'S1', 'S1fix')]
marks, led = [rd(f)['applied'] for f in files], closure.load(run)['items']
stage_checks(run, cfg, [('S1', run / 's' / 'lock_S1a' / 'work' / 'out', run / 's' / 'lock_S1fix' / 'work' / 'out')], ask=lambda *a, **k: 1 / 0, answer=lambda n: 1 / 0,
               finished=lambda n: True, sleep=quiet, log=quiet)
assert [rd(f)['applied'] for f in files] == marks and closure.load(run)['items'] == led, 'the label seat\'s, the verify seats\' and the still seat\'s answer are each written once'
# the look at what the item is now, for the verify seats: the record of S1fix has lost its mark (a record an older tree
# wrote), the seats of S1fixre1 have answered since, and the checks are called again for S1fix
run, ids, later, got, past = round_after('once_verify')
led = closure.load(run)['items']
assert item(run, 'rim')['after'] == 'cured' and item(run, 'rim')['after_version'] == 'S1fixre1'
f = closing.verify_file(run, 'S1', 'S1fix')
closure.write(f, {k: v for k, v in rd(f).items() if k != 'applied'})
again = [('S1', run / 's' / 'lock_S1a' / 'work' / 'out', run / 's' / 'lock_S1fix' / 'work' / 'out')]
stage_checks(run, cfg, again, ask=lambda *a, **k: None, answer=CURED, finished=lambda n: True, sleep=quiet, log=quiet)
assert closure.load(run)['items'] == led, 'the answer about S1fix is not written over what the seats of S1fixre1 saw'
assert rd(f)['result'][ids['rim']]['overtaken'] == 'answered of S1fixre1 since' and rd(f)['applied'], rd(f)['result'][ids['rim']]
# the planted change "no look at what the item is now" is seen: the rim is still there again, on S1fix
closure.write(f, {k: v for k, v in rd(f).items() if k != 'applied'})
was = planted(_answered_since=lambda *a: None)
stage_checks(run, cfg, again, ask=lambda *a, **k: None, answer=CURED, finished=lambda n: True, sleep=quiet, log=quiet)
planted(**was)
assert item(run, 'rim')['after'] == 'still' and item(run, 'rim')['after_version'] == 'S1fix', 'the plant is seen: the answer about S1fix was written over the later one'
# the same for the label seat: its record has lost the mark, and a later stage has settled a labelled problem with its own reason
run, ids, asked, got = silent('once_label', cfg, STILL, SAID)
assert item(run, 'motion2')['by'] == 'label'
stage = 'round 1 for it was not kept: its check on the trial version found it worse'
closure.settle(run, 'review:S1:motion2', 'left', 'reopen', stage, open_reason={'class': 'upstream_refused', 'detail': stage})
led = closure.load(run)['items']
f = closing.label_file(run, 'S1')
closure.write(f, {k: v for k, v in rd(f).items() if k != 'applied'})
assert closing.label_step(run, cfg, 'S1', answer=lambda n: 1 / 0, finished=lambda n: True, final=True, log=quiet)
assert closure.load(run)['items'] == led and rd(f)['result']['review:S1:motion2']['overtaken'] == 'left by reopen since the label was written' and rd(f)['applied']
closure.write(f, {k: v for k, v in rd(f).items() if k != 'applied'})
was = planted(_settled_since=lambda it: None)
assert closing.label_step(run, cfg, 'S1', answer=lambda n: 1 / 0, finished=lambda n: True, final=True, log=quiet)
planted(**was)
assert item(run, 'motion2')['by'] == 'label' and item(run, 'motion2')['why'] != stage, 'the plant is seen: the label seat\'s words were written over the stage\'s settlement'
# ... and a labelled problem that waits after a kept round is that round's stage's, though it is open: the label seat's record, its mark
# lost, writes nothing on it, and it is not on the label seat's list again (the label was the reason for the round)
run, ids, asked, got = silent('once_label_round', cfg, STILL, SAID)
waits(run, 'review:S1:motion2')
led, f = closure.load(run)['items'], closing.label_file(run, 'S1')
closure.write(f, {k: v for k, v in rd(f).items() if k != 'applied'})
assert closing.label_step(run, cfg, 'S1', answer=lambda n: 1 / 0, finished=lambda n: True, final=True, log=quiet)
assert closure.load(run)['items'] == led and rd(f)['result']['review:S1:motion2']['overtaken'] == 'open by reopen since the label was written' and rd(f)['applied']
assert 'review:S1:motion2' not in [x['id'] for x in closing.label_items(run, 'S1')] and 'review:S1:motion2' in [x['id'] for x in closing.to_verify(run, 'S1', 'S1fixre1')]
print('written once: a second call writes nothing, not even its mark; without the mark an answer is still not written over what a later version\'s seats or '
      'another stage have settled since; both planted changes are seen', flush=True)

# ---------------------------------------------------------------- 9. claims that each have their own assertion
# a finding that was LEFT stays left unless every seat that was asked says cured: "cannot tell", one silent seat, or nobody asked take nothing back
for name, answers, kw in (('left_cannot', {n: says('cannot tell') for n in VA}, {}), ('left_one', {VA[0]: says('cured')}, {}),
                          ('left_split', {VA[0]: says('cured'), VA[1]: says('cannot tell')}, {}), ('left_unasked', {n: says('cured') for n in VA}, dict(cfg=dict(both, closure_verify_min=0)))):
    run, ids, names, old, new = then_kept(name, answers, **kw)
    it = item(run, 'cloth')
    assert it['state'] == 'left' and it['by'] == 'label' and it['after'] == 'unverified' and 'was' not in it and it['verify']['outcome'] == 'unverified', (name, it)
    assert next(x for x in closing.classify(run) if x['id'] == ids['cloth'])['kind'] == 'open_reason', name
# a problem nobody was asked about is not verified, whatever else: no minutes, or a lock without a strip. None is written cured
run, before, after, ids = framed('nobody_minutes', 2)
stage_checks(run, dict(VCFG, closure_verify_min=0), [('S1', before, after)], ask=lambda *a, **k: 1 / 0, answer=lambda n: None, finished=lambda n: True, sleep=quiet, log=quiet)
res = closing.verify_result(run, 'S1', 'S1fix')
assert sorted(res) == sorted(ids) and all(r['outcome'] == 'unverified' and r['votes'] == [] and r['why'] == 'closure_verify_min is 0' for r in res.values()), res
assert all(item(run, 'p%d' % k)['after'] == 'unverified' for k in (1, 2)) and {x['kind'] for x in closing.classify(run)} == {'note_not_followed'}, 'nobody asked, nothing cured'
run, before, after, ids = framed('nobody_strip', 2)
(after / 'check' / 'strip.png').unlink()
stage_checks(run, VCFG, [('S1', before, after)], ask=lambda *a, **k: 1 / 0, answer=lambda n: None, finished=lambda n: True, sleep=quiet, log=quiet)
res = closing.verify_result(run, 'S1', 'S1fix')
assert all(r['outcome'] == 'unverified' and r['why'] == 'a lock has no strip of the shot to show' for r in res.values()) and all(item(run, 'p%d' % k)['after'] == 'unverified' for k in (1, 2)), res
# the question of a fix that was not kept hands the seat no answer: each problem's block is the problem and the one fact, and ends there
q = unkept('unkept_words', LABEL, SAID)[2][-1]['prompt']
block = ('L1. The problem: the cloth has no weave\nNo fix of the shot was kept: the version that goes on, S1a, is the one it was found in.\n\n'
         'L2. The problem: the rim of the cup is faceted\nNo fix of the shot was kept: the version that goes on, S1a, is the one it was found in.\n\nAnswer in the form of schema.json')
assert block in q, q[-700:]
# the three cards are the questions the seats are asked, word for word: a change of one is a change of this test
CARDS = {'REACH.md': '90d2b508ef19065e9fe6236ba14e95883d179e5ecf2675feebc000f5a6303854', 'LABEL.md': '39bd97f016ecffc975988f4a5b1850031e4d340148da1d1169c0ad5a591db526',
         'VERIFY.md': 'd02d737edc8c3626e1ebc4b261ef0c055731d7a727bb721ea7ca4f70c93e739a', 'label_schema.json': '81dfbfa78ae5930a5f56a1b2af24476c69d0a79b8acb8e7b03dfaa5d3ea17d63',
         'verify_schema.json': '43f215210bfe1f2806d377d73392f5f451b1d6f9ed03e2d749b98fa88f805847'}
for name, want in CARDS.items():
    assert __import__('hashlib').sha256((tree / 'judge' / name).read_bytes()).hexdigest() == want, 'judge/%s is not the card this test was written for' % name
card = (tree / 'judge' / 'REACH.md').read_text()
assert '"in_reach": "cannot tell" when the pictures and the table do not let you decide.' in card and 'in doubt' not in card.lower(), 'a seat in doubt says so: the card names no answer for it'
print('a left finding is taken back only by "cured" of every seat asked; nobody asked is not cured; the question of a fix that was not kept and the three cards hand '
      'no answer', flush=True)
# ---------------------------------------------------------------- 10. a round's cure is asked of the version that goes on
RSEATS = ['reopencheck1_S1_codex0', 'reopencheck1_S1_claude0']


def rounded(name, saw='S1fixre1', goes='S1fixre1'):
    """A shot whose fix was kept (S1fix). Then a round changed a locked result and locked the shot again; its own two
    seats saw one finding cured on the lock `saw`, and the round was kept on their answer. The item is as the stage
    that orders rounds leaves it then (waits(): open, by reopen, credit pending, the seats' record under
    `round_cure`), and the stage's record names what goes on (`goes`) and the item that waits. Returns the run, the
    lock before `goes`, the lock of `goes`, the item's id."""
    run, _, fix = scene(name)
    locks = {'S1fix': fix}
    for tag in dict.fromkeys(['S1fixre1', saw, goes]):
        locks.setdefault(tag, lock(run, tag, filed=True))
    fid = closure.add(run, 'real', 'S1', 'weight', 'the weight passes through the pile in frames 39 to 41', frames=[39, 41], version='S1a')['id']
    waits(run, fid, saw, RSEATS, 'Does the weight pass through the pile?', reach='data',
          evidence=dict(record='reopen/r1/round.json', lock=saw, replaced='S1fix', data_version=2, frames=[39, 41],
                        votes=[dict(seat=k, model=n.rsplit('_', 1)[-1][:-1], session=n, answer='cured') for k, n in enumerate(RSEATS)]))
    stage_rec(run / 'stage' / '5-fix.json', dict(shots=dict(S1=dict(version='S1fix', fixed=True, dir=str(fix)))))
    stage_rec(run / 'stage' / '5-reopen.json', dict(final=dict(S1=dict(version=goes, dir=str(locks[goes]))), pending=[fid]))
    return run, locks['S1fix' if goes == 'S1fixre1' else 'S1fixre1'], locks[goes], fid


def asked_again(run, before, after, word, cfg=None):
    """The checks after the round, as the stage that locks again calls them. Every seat says `word` of the weight and
    cannot tell of everything else. Returns what was asked: [dict(name, prompt, pics, keys: [(key, the problem)])]."""
    asked = []

    def answer(seat):
        a = next((x for x in asked if x['name'] == seat), None)
        return a and dict(items=[dict(id=k, outcome=word if 'the weight' in w else 'cannot tell', reason='seen') for k, w in a['keys']])
    stage_checks(run, cfg or VCFG, [('S1', before, after)], ask=lambda name, prompt, pics, schema, **kw: asked.append(dict(
        name=name, prompt=prompt, pics=[n for _, n in pics], keys=re.findall(r'^(V\d+)\. The problem as it was stated: (.*)$', prompt, re.M))),
        answer=answer, finished=lambda n: True, sleep=quiet, log=quiet)
    return asked


def recorded(run, was, outcome, version='S1fixre1'):
    """The item of a kept round after the seats were asked: as the round's stage left it (`was`) in every field, the
    time of its last change among them, and with the seats' answer under `verify`. Returns the item."""
    it = item(run, 'weight')
    assert {k: v for k, v in it.items() if k != 'verify'} == {k: v for k, v in was.items() if k != 'verify'}, \
        'nothing but `verify` is written on an item that waits after a kept round: %s' % sorted(k for k in set(it) | set(was) if k != 'verify' and it.get(k) != was.get(k))
    assert it['verify']['version'] == version and it['verify']['outcome'] == outcome, it['verify']
    return it


def as_if(run, fid, **new):
    """What the item would be worth, were it written so (the ledger is not touched)."""
    d = closure.load(run)
    next(x for x in d['items'] if x['id'] == fid).update(new)
    return next(x for x in closing.classify(run, d) if x['id'] == fid)


worth = lambda run, fid: next(x for x in closing.classify(run) if x['id'] == fid)  # noqa: E731
VR = ['verify_S1fixre1_codex0', 'verify_S1fixre1_claude0']
# the round's own seats saw it cured on S1fixre1 and the round was kept on that. It is asked of S1fixre1 all the same, by
# seats that are not the round's, with its own frames of the version before and of this one
run, before, after, fid = rounded('round_still')
was = item(run, 'weight')
assert 'verify' not in was and closing.round_cure(was)['by'] == RSEATS and fid in [x['id'] for x in closing.to_verify(run, 'S1', 'S1fixre1')], 'a round\'s cure is among what is asked'
asked = asked_again(run, before, after, 'still there', cfg=dict(VCFG, closure_label='act'))
mine = [(a['name'], k) for a in asked for k, w in a['keys'] if 'the weight' in w]
assert [n for n, _ in mine] == VR and not set(VR) & set(RSEATS), 'asked once of each seat of the version that goes on, none of them a seat of the round: %s' % mine
key = mine[0][1]
assert all('%s_before.jpg' % key in a['pics'] and '%s_after.jpg' % key in a['pics'] and 'The question: Is this still to be seen: "the weight passes through the pile' in a['prompt']
           for a in asked if a['name'] in VR), 'its own frames of both versions, and its own question'
# ... they find it still there. Their answer is recorded, and that is all: its state, its reason, `after`, its reach and the time of its
# last change are the round's stage's to write, which reads the answer when the checks have returned
it = recorded(run, was, 'still there')
assert [v['name'] for v in it['verify']['votes']] == VR and it['verify']['shown'].startswith('asked on its own frames of both versions'), it['verify']
assert worth(run, fid)['kind'] == 'open', 'it waits: open'
# ... and the seat that says what a cure needs is not asked about it, though both keys act and the seats found it still there
assert not closing.still_file(run, 'S1', 'S1fixre1').exists() and not [a['name'] for a in asked if 'still' in a['name']], [a['name'] for a in asked]
# the stage then leaves it with that answer, and the standard reads an open finding with its reason
it, row = credits(run, fid), worth(run, fid)
assert it['state'] == 'left' and it['by'] == 'reopen' and row['kind'] == 'open_reason' and row['record']['open_reason']['class'] == 'still', row
# ... a stage that is run again after that. The item a kept round left open is put to no seat of this module again: not to the one that says
# what a cure needs (though the seats found it still there, and what a seat said of S1fix is not said of this version), not to the seats of a
# later version; nothing is written over the round's words. The planted "it is an item like any other" is seen: `left` by `label`
with closure.ledger(run) as d:
    next(x for x in d['items'] if x['id'] == fid).update(reach_by=closing.REACH_BY, needs=['data#ch:cup'], reach_of='S1fix')
for plant in (False, True):
    led, old, more = closure.load(run)['items'], planted(round_item=lambda it: False) if plant else {}, []
    stage_checks(run, dict(VCFG, closure_label='act'), [('S1', before, after)], ask=lambda name, *a, **k: more.append(name), finished=lambda n: True, sleep=quiet, log=quiet,
                   answer=lambda n: dict(items=[dict(id='L1', in_reach='no', needs=['data#ch:cup'], cure='none', reason='read from the table')]) if 'still' in n else None)
    later = [x['id'] for x in closing.to_verify(run, 'S1', 'S1fixre2')]
    planted(**old)
    it = item(run, 'weight')
    if plant:
        assert [n for n in more if 'still' in n] and it['state'] == 'left' and it['by'] == 'label' and fid in later, 'the plant is seen: %s, %s by %s' % (more, it['state'], it['by'])
    else:
        assert not more and closure.load(run)['items'] == led and not closing.still_file(run, 'S1', 'S1fixre1').exists() and fid not in later, \
            'an item a kept round left open is asked by no seat again: %s, %s' % (more, it)
# ... worse: the same
run, before, after, fid = rounded('round_worse')
was = item(run, 'weight')
asked_again(run, before, after, 'worse')
recorded(run, was, 'worse')
assert credits(run, fid)['state'] == 'left' and worth(run, fid)['record']['open_reason']['class'] == 'worse', 'found worse: left with that class, as the round\'s stage writes it'
# ... they see it cured too: again the answer alone, and the item is open until the stage that made the round has written it
run, before, after, fid = rounded('round_cured')
was = item(run, 'weight')
asked_again(run, before, after, 'cured')
recorded(run, was, 'cured')
assert worth(run, fid)['kind'] == 'open', 'seen cured by the seats that were asked: the round\'s stage writes what follows from it, not this module'
# the stage credits the cure to them (`reopen.credit` verify): the closing is theirs, of the version that goes on, beside what the round's seats saw
it, row = credits(run, fid), worth(run, fid)
c = row['record']['closing']
assert it['state'] == 'repair' and it['by'] == 'reopen' and it['reopen']['credit'] == 'verify' and it['round_cure']['by'] == RSEATS and it['closing']['by'] == VR, it
assert row['kind'] == 'closed_evidence' and c['by'] == VR and c['asked_of']['version'] == 'S1fixre1' and c['margin'] == dict(asked=2, cured=2, flip=1) \
    and row['record']['round']['by'] == RSEATS, row
# what is credited is read from the answer on the item, of the version that goes on, and from nothing else:
def none(**new):
    row = as_if(run, fid, **new)
    assert row['kind'] == 'note_not_followed', row
    return row['record']['open_reason']


# one seat that was asked and saw it cured is one seat's check, not a closing on evidence
row = as_if(run, fid, verify=dict(it['verify'], votes=it['verify']['votes'][:1]), closing=dict(it['closing'], by=VR[:1]))
assert row['kind'] == 'one_seat_check' and row['record']['closing']['margin'] == dict(asked=1, cured=1, flip=1), row
# the closing names other seats than those whose answer the item carries; a seat of the round among those who answered
r = none(closing=dict(it['closing'], by=['verify_S1fixre1_codex1', 'verify_S1fixre1_claude1']))
assert r['class'] == 'unverified' and 'are not the seats that answered about S1fixre1' in r['detail'], r
r = none(round_cure=dict(it['round_cure'], by=[VR[0], RSEATS[1]]))
assert r['class'] == 'unverified' and 'or are the round\'s' in r['detail'], r
# the answer on the item is about another version than the one that goes on; a seat that did not say cured; no answer at all
r = none(verify=dict(it['verify'], version='S1fix'))
assert r['class'] == 'unverified' and 'the item carries no answer of theirs about S1fixre1, the version that goes on' in r['detail'], r
r = none(verify=dict(it['verify'], votes=[it['verify']['votes'][0], dict(it['verify']['votes'][1], outcome='cannot tell')]))
assert r['class'] == 'unverified' and 'did not see it cured' in r['detail'], r
r = none(verify=None)
assert r['class'] == 'unverified' and 'the item carries no answer of theirs' in r['detail'], r
# no credit: a repair by reopen that stands on the answer of the round's own seats (as a stage before this form wrote it) is no closing
old = dict(reopen={k: v for k, v in it['reopen'].items() if k != 'credit'}, closing=dict(it['closing'], by=list(RSEATS)), verify=None)
r = none(**old)
assert r == {'class': 'unverified', 'detail': 'round 1 was kept on the answer of its own seats (%s), and no answer about the version that goes on by anyone else is credited to it' % (
    ', '.join(sorted(RSEATS)))}, r
assert none(**dict(old, reopen=dict(it['reopen'], credit='none')))['class'] == 'unverified' and none(reopen=dict(it['reopen'], credit='pending'))['class'] == 'unverified'
# credited to other seats that the stage asked itself (`reopen.credit` seats): a closing where none of them is the round's, none otherwise
others = dict(reopen=dict(it['reopen'], credit='seats'), verify=None, evidence=dict(it['evidence'], votes=[dict(session=n, answer='cured') for n in ('again_S1_codex0', 'again_S1_claude0')]))
seated(run, 'again_S1_codex0', 'again_S1_claude0')
row = as_if(run, fid, closing=dict(it['closing'], by=['again_S1_codex0', 'again_S1_claude0']), **others)
assert row['kind'] == 'closed_evidence' and row['record']['closing']['by'] == ['again_S1_codex0', 'again_S1_claude0'], row
r = none(closing=dict(it['closing'], by=['again_S1_codex0', RSEATS[0]]), **others)
assert r['class'] == 'unverified' and 'a seat of the round is among those its closing names' in r['detail'], r
assert 'its closing names none' in none(closing=dict(it['closing'], by=[]), **others)['detail']
# ... they cannot tell: recorded, and the item waits as it did. Nothing the round's own seats saw stands in for the answer
run, before, after, fid = rounded('round_cannot')
was = item(run, 'weight')
asked_again(run, before, after, 'cannot tell')
recorded(run, was, 'unverified')
assert worth(run, fid)['kind'] == 'open'
it, row = credits(run, fid), worth(run, fid)
assert it['state'] == 'left' and row['kind'] == 'open_reason' and row['record']['open_reason']['class'] == 'unverified', row
# the round's seats saw S1fixre1 and a later lock goes on: the seats of that one are asked, and their answer is recorded the same way
run, before, after, fid = rounded('round_later', goes='S1fixre2')
was = item(run, 'weight')
asked = asked_again(run, before, after, 'cannot tell')
assert [a['name'] for a in asked] == ['verify_S1fixre2_codex0', 'verify_S1fixre2_claude0'], [a['name'] for a in asked]
recorded(run, was, 'unverified', 'S1fixre2')
# ... seats who see it cured there: credited, it is closed on their answer, of the version that goes on
run, before, after, fid = rounded('round_later_cured', goes='S1fixre2')
was = item(run, 'weight')
asked_again(run, before, after, 'cured')
recorded(run, was, 'cured', 'S1fixre2')
it, row = credits(run, fid), worth(run, fid)
assert it['state'] == 'repair' and row['kind'] == 'closed_evidence' and row['record']['closing']['asked_of']['version'] == 'S1fixre2' \
    and row['record']['closing']['by'] == ['verify_S1fixre2_codex0', 'verify_S1fixre2_claude0'], row
# ... (an answer about the round's own lock, where a later one goes on, is not one about the version that goes on)
assert as_if(run, fid, verify=dict(it['verify'], version='S1fixre1'))['kind'] == 'note_not_followed'
# ... and seats who find it still there
run, before, after, fid = rounded('round_later_still', goes='S1fixre2')
was = item(run, 'weight')
asked_again(run, before, after, 'still there')
recorded(run, was, 'still there', 'S1fixre2')
# "report": the answer is recorded the same way, and the item waits
run, before, after, fid = rounded('round_report')
was = item(run, 'weight')
asked_again(run, before, after, 'still there', cfg=dict(BOTH, closure_verify='report'))
recorded(run, was, 'still there')
assert worth(run, fid)['kind'] == 'open'
# no key, nobody is asked, and the ledger is as the round left it
run, before, after, fid = rounded('round_off')
led = (run / 'findings.json').read_bytes()
stage_checks(run, BOTH, [('S1', before, after)], ask=lambda *a, **k: 1 / 0, answer=lambda n: 1 / 0, finished=lambda n: True, sleep=quiet, log=quiet)
assert (run / 'findings.json').read_bytes() == led and not closing.verify_file(run, 'S1', 'S1fixre1').exists(), 'without closure_verify the round\'s cure is not asked'
# the planted change "a round's cure is not asked": the seats are asked of the labels alone, and the item carries no answer
was = planted(round_cure=lambda it: None)
run, before, after, fid = rounded('roundcure_plant')
asked = asked_again(run, before, after, 'still there')
planted(**was)
assert asked and not [k for a in asked for k, w in a['keys'] if 'the weight' in w] and item(run, 'weight')['state'] == 'open' and 'verify' not in item(run, 'weight'), 'the plant is seen'
# what waits and what does not: an open item by reopen, of a round that was kept, whose credit is pending and whose record says cured of a named version
run, before, after, fid = rounded('round_two')
it = item(run, 'weight')
no = lambda **k: closing.round_cure(dict(it, **k)) is None  # noqa: E731
assert closing.round_cure(it) == it['round_cure'] and no(reopen=dict(it['reopen'], decision='reverted')) and no(reopen=None) and no(state='left') and no(state='repair') and no(by='verify') \
    and no(reopen=dict(it['reopen'], credit='verify')) and no(reopen=dict(it['reopen'], credit='seats')) and no(reopen={k: v for k, v in it['reopen'].items() if k != 'credit'}) \
    and no(round_cure=None) and no(round_cure=dict(it['round_cure'], answer='still there')) and no(round_cure=dict(it['round_cure'], asked_of={}))
# ... and whose item is the round's stage's to write: waiting, credited or left again, while the round was kept and the last word on it is that stage's
assert closing.round_item(it) and closing.round_item(dict(it, state='repair', reopen=dict(it['reopen'], credit='verify'))) and closing.round_item(dict(it, state='left')) \
    and not closing.round_item(dict(it, by='verify')) and not closing.round_item(dict(it, reopen=dict(it['reopen'], decision='reverted'))) and not closing.round_item(dict(it, reopen=None))
# it is asked of two versions only, the one the round's seats saw and the one that goes on: never of one that was replaced before the round
assert fid not in [x['id'] for x in closing.to_verify(run, 'S1', 'S1fix')] and fid in [x['id'] for x in closing.to_verify(run, 'S1', 'S1fixre1')]
# ... and an answer about such a version does not speak of the round's cure. The seats of S1fix found the weight still there; a round
# then cured it on S1fixre1; the record of S1fix has lost its mark and the checks are called again for S1fix (a stage that is run again)
run, first, fix = scene('round_replaced')
fid = closure.add(run, 'real', 'S1', 'weight', 'the weight passes through the pile in frames 39 to 41', frames=[39, 41], version='S1a')['id']
closure.settle(run, fid, 'note', 'triage_S1', 'for the author of the fix')
asked_again(run, first, fix, 'still there')
assert item(run, 'weight')['after'] == 'still' and item(run, 'weight')['verify']['version'] == 'S1fix'
waits(run, fid, 'S1fixre1', RSEATS, 'Does the weight pass through the pile?')
stage_rec(run / 'stage' / '5-reopen.json', dict(final=dict(S1=dict(version='S1fixre1', dir=str(lock(run, 'S1fixre1')))), pending=[fid]))
f, led = closing.verify_file(run, 'S1', 'S1fix'), closure.load(run)['items']
closure.write(f, {k: v for k, v in rd(f).items() if k != 'applied'})
stage_checks(run, VCFG, [('S1', first, fix)], ask=lambda *a, **k: 1 / 0, answer=lambda n: None, finished=lambda n: True, sleep=quiet, log=quiet)
assert closure.load(run)['items'] == led and rd(f)['result'][fid]['overtaken'] == 'round 1 was kept for it on S1fixre1 since' and rd(f)['applied'], \
    'what the seats said of S1fix before the round is not written on the item that waits after it: %s' % item(run, 'weight')
# the round's lock shows what the version before it showed, byte for byte, and the seats of that version had found the weight still
# there: their answer stands for the round's lock (nobody is asked the same pictures twice), and it is recorded as the answer about it
run, first, fix = scene('round_same')
fid = closure.add(run, 'real', 'S1', 'weight', 'the weight passes through the pile in frames 39 to 41', frames=[39, 41], version='S1a')['id']
closure.settle(run, fid, 'note', 'triage_S1', 'for the author of the fix')
asked_again(run, first, fix, 'still there')
new = lock(run, 'S1fixre1', like='S1fix')
waits(run, fid, 'S1fixre1', RSEATS, 'Does the weight pass through the pile?')
stage_rec(run / 'stage' / '5-reopen.json', dict(final=dict(S1=dict(version='S1fixre1', dir=str(new))), pending=[fid]))
was = item(run, 'weight')
asked = asked_again(run, fix, new, 'cured')
it = recorded(run, was, 'still there')
assert not [k for a in asked for k, w in a['keys'] if 'the weight' in w] and it['verify']['seen_on'] == 'S1fix' and 'byte for byte' in it['verify']['why'], it['verify']
it = credits(run, fid)
assert it['state'] == 'left' and it['by'] == 'reopen' and 'byte for byte' in it['why'] and worth(run, fid)['record']['open_reason']['class'] == 'still', it['why']
# the bounds hold for it: six problems with their own frames and the round's cure with its own are two questions, each problem in one
run, before, after, ids = framed('round7', 6)
fid = closure.add(run, 'real', 'S1', 'weight', 'the weight passes through the pile in frames 30 to 32', frames=[30, 32], version='S1a')['id']
waits(run, fid, 'S1fix', RSEATS, 'Does the weight pass through the pile?')
st, asked, res = put(run, before, after)
panels = rd(closing.verify_file(run, 'S1', 'S1fix'))['panels']
assert [len(x['keys']) for x in panels] == [6, 1] and panels[1]['findings'] == [fid] and all(len(a['pics']) <= 2 + closing.LOAD for a in asked), panels
assert [v['name'] for v in res[fid]['votes']] == ['verify_S1fix_codex0_q2', 'verify_S1fix_claude0_q2'] and res[fid]['outcome'] == 'cured', res[fid]
print('a cure that a round\'s own seats saw is asked of the version that goes on by seats that are not the round\'s, and the item waits, open: every answer is '
      'recorded under `verify` and nothing else is written; the round\'s stage writes the rest, and its repair is a closing only where it is credited to an '
      'answer about the version that goes on by others; the plants are seen', flush=True)

# ---------------------------------------------------------------- 10b. an item that a kept round left as it stood
# one more outcome of the round's stage first: its clock ended and no seat that is not the round's had answered. Left by that stage with the
# class bounds; the item is that stage's, and nobody is asked about it again here
run, before, after, fid = rounded('round_bounds')
it, row = credits(run, fid), worth(run, fid)
assert it['state'] == 'left' and it['reopen']['credit'] == 'none' and row['kind'] == 'open_reason' and row['record']['open_reason'] == it['open_reason'] and it['open_reason']['class'] == 'bounds', row
assert closing.round_item(it) and fid not in [x['id'] for v in ('S1fixre1', 'S1fixre2') for x in closing.to_verify(run, 'S1', v)]

# the stage of the round found that the round changed no byte of what an item shows, and marks it (`reopen.outcome` unchanged, with the
# version it replaced, the lock it made and the digests of every view in both): the item keeps its state, its reason and its reach
UNCH = 'round 1 was kept since it was asked about and changed nothing of what it shows: it stays as it stood'
sha = lambda b: __import__('hashlib').sha256(b).hexdigest()  # noqa: E731


def went_on(run, goes='S1are1', replaced='S1a', ids=()):
    """The record of the stage that locked the shot again: what goes on and what that replaced. It is written before
    the checks are called for the new lock."""
    stage_rec(run / 'stage' / '5-reopen.json', dict(final=dict(S1=dict(version=goes, dir=str(run / 's' / ('lock_' + goes) / 'work' / 'out'), reopen=dict(round=1, of=replaced))),
                                                        unchanged=list(ids)))


def stands(run, key, goes='S1are1', replaced='S1a'):
    """As the stage of a kept round marks a finding whose views the round left the same bytes (a stand-in for that
    stage's write): `reopen`, `reopen_label` and `reopen_checks`, and nothing else of the item. Returns its id."""
    h = sha(b'a view of ' + key.encode())
    with closure.ledger(run) as d:
        it = next(x for x in d['items'] if x['id'].endswith(':' + key))
        it.update(reopen=dict(round=1, record='reopen/r1/round.json', decision='kept', outcome='unchanged', credit='none', replaced=replaced, lock=goes,
                              says='round 1 changed nothing of what it shows', views=[dict(view='main', source='strip', frames=it.get('frames'), original=h, trial=h)]),
                  reopen_label=dict(verdict='unchanged'), reopen_checks=[dict(round=1, kept=True, outcome='unchanged')])
        return it['id']


def owned(run, key, on='S1a'):
    """A repair of an owner's order, confirmed by two seats on `on`."""
    fid = closure.add(run, 'election', 'S1', key, 'the lamp floats above the table', question='Does the lamp stand on the table?', version=on)['id']
    closure.settle(run, fid, 'repair', 'owner', 'confirmed on %s' % on, owner_checks=[dict(votes=[dict(name='ownercheck1_%s_%s' % (key, x), answer=dict(outcome='cured')) for x in 'ab'])])
    seated(run, *('ownercheck1_%s_%s' % (key, x) for x in 'ab'))      # the two seats of the owner's check, by the run's own records
    return fid


def call(run, old, new, said='still there', cfg=None, record=True):
    """The checks for a round's lock, as the stage that locked the shot again calls them. Every seat of closure_verify
    says `said` of every problem it is asked; a seat that is asked what a cure needs says the data holds it. Returns
    what was asked: [dict(name, keys: {key: the problem})]. record False: the checks are called as they are, and this
    helper writes no record of a stage for them (a row about the ORDER of the stage's record and the call writes that record itself)."""
    asked = []

    def answer(seat):
        a = next((x for x in asked if x['name'] == seat), None)
        if a and seat.startswith('label_'):
            return dict(items=[dict(id=k, in_reach='no', needs=['data#ch:crane'], cure='none', reason='the crane holds it') for k in a['keys']])
        return a and dict(items=[dict(id=k, outcome=said, reason='seen') for k in a['keys']])
    (stage_checks if record else closing.checks)(run, cfg or both, [('S1', old, new)], ask=lambda name, prompt, pics, schema, **kw: asked.append(dict(
        name=name, keys=dict(re.findall(r'^([VL]\d+)\. The problem(?: as it was stated)?: (.*)$', prompt, re.M)))), answer=answer, finished=lambda n: True, sleep=quiet, log=quiet)
    return asked


def stood(name, like='S1a', marks=('cloth', 'lamp'), late=False, said='still there', cfg=None, plant=None, after=False, file=None):
    """No fix was kept (S1a goes on). A seat left the cloth with what a cure of S1a needs; an owner's order repaired
    the lamp, confirmed on S1a (and a second one, lamp2, which no round marks). Then a round for another finding is
    kept as S1are1 (like: its pictures are those of that version, byte for byte; None: its own) and its stage marks
    `marks` as left as they stood: before the checks are called for S1are1, or after them (late). plant: names of
    the module to replace during the call. after: the record of the stage that says what goes on is written after
    the checks were called (the marks are on the items before, unless late). file: the check of S1are1 states its
    saved file (that letter, 64 times). Returns the run, the ids, what was asked, the items before the call."""
    run, ids, asked, got = unkept(name, both, SAID)
    for key in ('lamp', 'lamp2'):
        ids[key] = owned(run, key)
    old, new = run / 's' / 'lock_S1a' / 'work' / 'out', lock(run, 'S1are1', like=like)
    if file:
        closure.write(new / 'check' / 'check.json', dict(rd(new / 'check' / 'check.json'), blend_sha256=file * 64))
    if not after:
        went_on(run, ids=[ids[k] for k in marks])
    for key in () if late else marks:
        stands(run, key)
    was = {k: item(run, k) for k in ids}
    old_ = planted(**plant) if plant else {}
    asked = call(run, old, new, said, cfg, record=not after)
    planted(**old_)
    if after:
        # (no record of the run named S1are1 as what goes on while the checks ran: the door knew that version by the item's own mark alone)
        assert closing.delivered(run) == {'S1': 'S1a'}, 'the order this row is about: %s' % closing.delivered(run)
        went_on(run, ids=[ids[k] for k in marks])
    for key in marks if late else ():
        stands(run, key)
    return run, ids, asked, was


about = lambda asked, word: [a['name'] for a in asked if any(word in w for w in a['keys'].values())]  # noqa: E731
DOOR = 'closure/S1/verify_S1are1.json'
ROUND_BY = dict(by='reopen', compared='1 view of the item in S1a and S1are1', record='reopen/r1/round.json')
DOOR_BY = dict(by='closure_verify', compared='the pictures of its question in S1a and S1are1', record=DOOR)
# no lock of these runs states its saved file, so neither the round's record nor the door's names one: the tie says that this was not checked
NOFILE = 'that %s was not made again under its name since its views were compared: the round\'s record names no file of it, and the record of the door of closure_verify names none either'
TIED = dict(version='S1are1', of='S1a', round=1, record='reopen/r1/round.json', views=1, not_checked=NOFILE % 'S1are1')
# 1. the round's lock has the bytes of the version before in the item's pictures, and nobody had answered about it: no seat is asked and NOTHING
#    is written on it (not "not verified", not a reach taken off); the door's record keeps what it compared. What the round did not mark is the control
run, ids, asked, was = stood('stood_same')
rec = rd(closing.verify_file(run, 'S1', 'S1are1'))
assert asked == [] and item(run, 'cloth') == was['cloth'] and item(run, 'lamp') == was['lamp'], 'nothing is written on an item a kept round left as it stood'
assert rec['stood'] == {k: dict(of='S1a', pictures=[sha(b'strip of S1a')]) for k in (ids['cloth'], ids['lamp'])} and not {ids['cloth'], ids['lamp']} & (set(rec['same']) | set(rec['result'])), rec['stood']
assert item(run, 'lamp2')['verify']['outcome'] == 'unverified' and was['rim']['reach'] == 'shot' and item(run, 'rim')['reach'] is None and item(run, 'rim')['reach_of'] == 'S1are1', \
    'the control: what the round did not mark is not verified, and a reach said of S1a leaves it'
rows = {r['id']: r for r in closing.classify(run)}
# the owner's check of S1a holds for S1are1, and the record says on whose comparison of bytes: the round's stage, and the door, which compared the
# pictures of the item's question itself. The lamp the round did not mark is not followed; the cloth is open with the reason and the reach it had
assert rows[ids['lamp']]['kind'] == 'closed_evidence' and rows[ids['lamp']]['record']['same_views'] == dict(
    TIED, door='found the pictures it would show the same bytes and asked nobody (%s)' % DOOR, rests_on=[ROUND_BY, DOOR_BY]), rows[ids['lamp']]
assert rows[ids['lamp2']]['kind'] == 'note_not_followed' and rows[ids['lamp2']]['record']['open_reason']['detail'] == 'confirmed on S1a; asked of the version that goes on, S1are1: unverified'
# ... and no comparison of pictures carries that cure against a measurement of the version that goes on: where the item states the finding as
# measured of S1are1 (`measured_on`, read only here: written by hand and taken off again), the cure seen on S1a is not followed
for name, said in (('lock_S1are1', True), ('lock_S1b', False)):
    with closure.ledger(run) as d:
        next(x for x in d['items'] if x['id'] == ids['lamp'])['measured_on'] = {name: dict(amount=2, unit='mm', nth=2, assembly='c' * 64)}
    r = next(x for x in closing.classify(run) if x['id'] == ids['lamp'])
    # (an entry of another version only: the item states its measurement and none of the version that goes on, so the seats' cure is kept and closes nothing)
    assert (r['kind'], (r['record'].get('open_reason') or {}).get('class')) == ('note_not_followed', 'still' if said else 'unverified'), (name, r)
    assert not said or 'the item itself states the finding as measured of the version that goes on, S1are1 (`measured_on.lock_S1are1`)' in r['record']['open_reason']['detail'], r
    assert said or r['record']['open_reason']['detail'].startswith(closing.OWED + ' (S1are1): cured on ') and r['record']['was']['answer'] == 'cured', r
with closure.ledger(run) as d:
    next(x for x in d['items'] if x['id'] == ids['lamp']).pop('measured_on')
assert next(x for x in closing.classify(run) if x['id'] == ids['lamp']) == rows[ids['lamp']]
assert rows[ids['cloth']]['kind'] == 'open_reason' and rows[ids['cloth']]['record']['reach_of'] == 'S1a' and rows[ids['cloth']]['record']['open_reason']['class'] == 'upstream_not_offered'
# ... the planted "it is an item like any other" is seen: not verified, and the reach taken off
run, ids, asked, was = stood('stood_same_plant', plant=dict(unchanged=lambda it: False))
assert item(run, 'cloth')['reach'] is None and item(run, 'cloth')['reach_of'] == 'S1are1' and item(run, 'lamp')['verify']['outcome'] == 'unverified' \
    and not rd(closing.verify_file(run, 'S1', 'S1are1')).get('stood'), 'the plant is seen'

# 2. the door's own pictures of the item's question are NOT the same bytes in the two versions, though the round's stage found its views the same: nothing
#    is carried. The seats are asked as of every changed item; the record and the answer say that the two comparisons disagree; the reach the item
#    has stays on it, and the seat that says what a cure needs is not asked about it
run, ids, asked, was = stood('stood_differ', like=None)
rec, WORDS = rd(closing.verify_file(run, 'S1', 'S1are1')), closing.DIFFER % (1, 'the strips')
assert about(asked, 'the cloth') == VA and rec['differ'] == {ids['lamp']: WORDS, ids['cloth']: WORDS} and not rec.get('stood'), (about(asked, 'the cloth'), rec.get('differ'))
it = item(run, 'cloth')
assert it['verify']['outcome'] == 'still there' and it['verify']['version'] == 'S1are1' and it['verify']['disagree'] == WORDS and it['after'] == 'still', it['verify']
assert (it['state'], it['by'], it['reach'], it['needs'], it['reach_of'], it['open_reason']) == ('left', 'label', 'data', ['data#ch:cup'], 'S1a', was['cloth']['open_reason']), \
    'the reach it had stays on it: %s' % it
assert [list(a['keys'].values()) for a in asked if a['name'].startswith('label_')] == [['the rim of the cup is faceted', 'the lamp floats above the table']] \
    and item(run, 'lamp')['state'] == 'repair' and item(run, 'lamp2')['by'] == 'label', 'the seat that says what a cure needs is asked of what the round did not mark'
rows = {r['id']: r for r in closing.classify(run)}
assert rows[ids['lamp']]['kind'] == 'note_not_followed' and rows[ids['lamp']]['record']['open_reason'] == {'class': 'still', 'detail': (
    'confirmed on S1a; asked of the version that goes on, S1are1: still there; round 1 left it as it stood, which carries nothing here: the pictures of the question that was '
    'asked of S1are1 are not the same bytes in the two versions (%s): the two comparisons disagree' % DOOR)}, rows[ids['lamp']]
# ... seats who see it cured there close it by their own answer about S1are1, as for every changed item
run, ids, asked, was = stood('stood_differ_cured', like=None, said='cured')
rows = {r['id']: r for r in closing.classify(run)}
assert item(run, 'cloth')['state'] == 'note' and item(run, 'cloth')['by'] == 'verify' and item(run, 'cloth')['verify']['disagree'] == WORDS
for k in ('cloth', 'lamp'):
    assert rows[ids[k]]['kind'] == 'closed_evidence' and rows[ids[k]]['record']['closing']['asked_of']['version'] == 'S1are1' and rows[ids[k]]['record']['closing']['by'] == VA \
        and 'same_views' not in rows[ids[k]]['record'], rows[ids[k]]
# ... and it is on the seats' list by what it is, also where the round's stage had settled it itself before (a finding its first question closed, a note by
#     reopen): the round's stage did not write it in this round, and a later lock is asked about it like about every note
fq = closure.add(run, 'review', 'S1', 'first', 'the cup leaves the table late', version='S1a')['id']
seated(run, 'reopencheck0_p1_codex', 'reopencheck0_p1_claude')
closure.settle(run, fq, 'note', 'reopen', 'seen cured on S1a', after='cured', after_version='S1a', closing=dict(question='Is it still there?', asked_of=dict(version='S1a'), answer='cured',
                                                                                                               by=['reopencheck0_p1_codex', 'reopencheck0_p1_claude'],
                                                                                                               margin={'asked': 2, 'for': 2, 'against': 0, 'flip': 1}))
stands(run, 'first')
assert closing.round_item(item(run, 'first')) and not closing.round_wrote(item(run, 'first')) and fq in [x['id'] for x in closing.to_verify(run, 'S1', 'S1are2')], item(run, 'first')
# ... the planted "the reach of the version before leaves it as it leaves every item" is seen
run, ids, asked, was = stood('stood_differ_plant', like=None, plant=dict(unchanged=lambda it: False))
assert item(run, 'cloth')['reach_of'] == 'S1are1' and item(run, 'cloth')['needs'] == ['data#ch:crane'] and not rd(closing.verify_file(run, 'S1', 'S1are1')).get('differ'), 'the plant is seen'

# 3. the order is checked, not assumed. The mark of the round comes AFTER the checks were called for its lock: the door acted as for any item, and what
#    it wrote then stands (nothing is taken back). The standard holds a cure of the version before to the round's record all the same, and says what the door did
run, ids, asked, was = stood('stood_late', late=True)
assert asked == [] and item(run, 'lamp')['verify']['outcome'] == 'unverified' and item(run, 'cloth')['reach'] is None and item(run, 'cloth')['reach_of'] == 'S1are1', 'as for any item'
rows = {r['id']: r for r in closing.classify(run)}
assert rows[ids['lamp']]['kind'] == 'closed_evidence' and rows[ids['lamp']]['record']['same_views'] == dict(TIED, rests_on=[ROUND_BY, DOOR_BY], door=(
    'found the pictures it would show the same bytes before the mark of the round was on it, asked nobody and wrote "not verified" on the item, which stands there (%s)' % DOOR)), rows[ids['lamp']]
assert rows[ids['cloth']]['kind'] == 'open_reason' and rows[ids['cloth']]['record']['open_reason']['class'] == 'unverified', 'the reach that was taken off before the mark is not put back'
# ... the pictures differ and the seats were asked before the mark: their answer stands, and the round's mark carries nothing against it
run, ids, asked, was = stood('stood_late_asked', like=None, late=True, cfg=VCFG)
rec, rows = rd(closing.verify_file(run, 'S1', 'S1are1')), {r['id']: r for r in closing.classify(run)}
assert about(asked, 'the lamp') == VA and not rec.get('differ') and item(run, 'lamp')['verify']['outcome'] == 'still there' and 'disagree' not in item(run, 'lamp')['verify']
assert rows[ids['lamp']]['kind'] == 'note_not_followed' and rows[ids['lamp']]['record']['open_reason'] == {'class': 'still', 'detail': (
    'confirmed on S1a; asked of the version that goes on, S1are1: still there; round 1 left it as it stood, which carries nothing here: the seats of closure_verify were asked about it '
    'of S1are1 before the mark of the round was on it (%s): the pictures of their question are not the same bytes in the two versions, and what they answered stands on the item' % DOOR)}, \
    rows[ids['lamp']]
run, ids, asked, was = stood('stood_late_cured', like=None, late=True, said='cured', cfg=VCFG)
row = next(r for r in closing.classify(run) if r['id'] == ids['lamp'])
assert row['kind'] == 'closed_evidence' and row['record']['closing']['asked_of']['version'] == 'S1are1' and 'same_views' not in row['record'], row
# ... the door compared nothing (its minutes are 0): before the mark it wrote "not verified"; with the mark on the item it writes nothing. Either way the
#     carry rests on the round's stage alone, and the record says so
for name, late in (('stood_late_unasked', True), ('stood_unasked', False)):
    run, ids, asked, was = stood(name, late=late, cfg=dict(both, closure_verify_min=0))
    row = next(r for r in closing.classify(run) if r['id'] == ids['lamp'])
    assert asked == [] and ('verify' in item(run, 'lamp')) is late and (item(run, 'lamp') == was['lamp']) is not late, item(run, 'lamp')
    assert row['kind'] == 'closed_evidence' and row['record']['same_views'] == dict(TIED, rests_on=[ROUND_BY], door=(
        'looked at it before the mark of the round was on it, compared nothing (closure_verify_min is 0) and wrote "not verified" on the item, which stands there (%s)' % DOOR) if late else None), row


# ... nor is the order of the stage's own record assumed. The record that says what goes on is written AFTER the checks were called for the round's lock
#     (the mark is on the item before, as in 1. and 2.): the door knows the version the round made by the item's own mark, and does the same in either order
run, ids, asked, was = stood('stood_after', after=True)
rec, rows = rd(closing.verify_file(run, 'S1', 'S1are1')), {r['id']: r for r in closing.classify(run)}
assert asked == [] and item(run, 'cloth') == was['cloth'] and item(run, 'lamp') == was['lamp'] and sorted(rec['stood']) == sorted([ids['cloth'], ids['lamp']]), \
    'nothing is written on it, as where the record was there before'
assert rows[ids['lamp']]['kind'] == 'closed_evidence' and rows[ids['lamp']]['record']['same_views'] == dict(
    TIED, door='found the pictures it would show the same bytes and asked nobody (%s)' % DOOR, rests_on=[ROUND_BY, DOOR_BY]), rows[ids['lamp']]
# ... the door's own pictures of the item differ while the round's stage found its views the same bytes: what the seats answered about the round's lock IS
#     written on the item (it is no answer that comes late), with the words that the two comparisons disagree, and the round's mark carries nothing against it
run, ids, asked, was = stood('stood_after_differ', like=None, after=True)
it, rec, rows = item(run, 'cloth'), rd(closing.verify_file(run, 'S1', 'S1are1')), {r['id']: r for r in closing.classify(run)}
assert about(asked, 'the cloth') == VA and rec['differ'] == {ids['lamp']: WORDS, ids['cloth']: WORDS} and not rec.get('overtaken'), (about(asked, 'the cloth'), rec.get('differ'), rec.get('overtaken'))
assert it['verify']['outcome'] == 'still there' and it['verify']['version'] == 'S1are1' and it['verify']['disagree'] == WORDS and it['after'] == 'still', \
    'the answer about the version the round made is on the item whichever of the two records was written first: %s' % it.get('verify')
assert (it['state'], it['by'], it['reach'], it['needs'], it['reach_of'], it['open_reason']) == ('left', 'label', 'data', ['data#ch:cup'], 'S1a', was['cloth']['open_reason']), it
assert rows[ids['lamp']]['kind'] == 'note_not_followed' and rows[ids['lamp']]['record']['open_reason'] == {'class': 'still', 'detail': (
    'confirmed on S1a; asked of the version that goes on, S1are1: still there; round 1 left it as it stood, which carries nothing here: the pictures of the question that was '
    'asked of S1are1 are not the same bytes in the two versions (%s): the two comparisons disagree' % DOOR)}, rows[ids['lamp']]
run, ids, asked, was = stood('stood_after_cured', like=None, said='cured', after=True)
rows = {r['id']: r for r in closing.classify(run)}
for k in ('cloth', 'lamp'):
    assert rows[ids[k]]['kind'] == 'closed_evidence' and rows[ids[k]]['record']['closing']['asked_of']['version'] == 'S1are1' and rows[ids[k]]['record']['closing']['by'] == VA \
        and 'same_views' not in rows[ids[k]]['record'], rows[ids[k]]

# 3b. the FILE of the round's lock. The round's mark names the lock and no file of it; the record of the door names the file its pictures are of. Where the
#     lock's own check states that file still, the carry stands and nothing of it is left unchecked. Where it states another, the lock was made again under
#     its name since the door looked: nothing is carried (no comparison on record is of that file), and the sentence says which two files
CHECK2, OPEN_OF = 's/lock_S1are1/work/out/check/check.json', lambda row: row['record']['open_reason']  # noqa: E731
run, ids, asked, was = stood('stood_file', file='b')
row = next(r for r in closing.classify(run) if r['id'] == ids['lamp'])
assert asked == [] and rd(closing.verify_file(run, 'S1', 'S1are1'))['pin'] == 'b' * 64 and closing.file_of(run, 'S1', 'S1are1') == [('b' * 64, CHECK2)]
assert row['kind'] == 'closed_evidence' and row['record']['same_views'] == dict({k: v for k, v in TIED.items() if k != 'not_checked'}, rests_on=[ROUND_BY, DOOR_BY],
                                                                                door='found the pictures it would show the same bytes and asked nobody (%s)' % DOOR), row
closure.write(run / CHECK2, dict(rd(run / CHECK2), blend_sha256='c' * 64))          # made again under its name
row = next(r for r in closing.classify(run) if r['id'] == ids['lamp'])
REMADE = ('round 1 left it as it stood, which carries nothing here: the door of closure_verify looked at S1are1 as the file bbbbbbbbbbbb (%s); the records state another file for '
          'the version of that name now (cccccccccccc, by %s): it was made again under its name since, and no comparison on record is of that one' % (DOOR, CHECK2))
assert row['kind'] == 'note_not_followed' and 'same_views' not in row['record'] and OPEN_OF(row)['detail'].endswith(REMADE), row
# ... the planted "the name of the lock is enough" is seen: it carries, and says that no record states the file
old_ = planted(file_of=lambda *a: [])
row = next(r for r in closing.classify(run) if r['id'] == ids['lamp'])
planted(**old_)
assert row['kind'] == 'closed_evidence' and row['record']['same_views']['not_checked'].endswith('no record of the run states its file now'), 'the plant is seen: %s' % row
# ... the door looked at the file and compared nothing of the item (its minutes are 0): the round's comparison alone is of a lock it names no file of. The tie says so
run, ids, asked, was = stood('stood_file_unasked', file='b', cfg=dict(both, closure_verify_min=0))
row = next(r for r in closing.classify(run) if r['id'] == ids['lamp'])
assert row['kind'] == 'closed_evidence' and row['record']['same_views'] == dict({k: v for k, v in TIED.items() if k != 'not_checked'}, rests_on=[ROUND_BY], door=None, not_checked=(
    'that the round\'s stage compared the file of S1are1 that goes on (bbbbbbbbbbbb): its record names no file, and the door of closure_verify, which looked at that file '
    'afterwards, compared nothing of the item')), row

# 4. the round's lock has the same bytes and the seats HAD answered about the item of the version before: their answer stands for the round's lock as for
#    every item (the door's own comparison of the pictures it was given on), and the reach a seat said of that version stays: nobody says again what a cure needs
def carried(name, mark=True, plant=None):
    run, ids, asked, got = silent(name, both, STILL, SAID)
    fix, new = run / 's' / 'lock_S1fix' / 'work' / 'out', lock(run, 'S1fixre1', like='S1fix')
    went_on(run, 'S1fixre1', 'S1fix', [ids['cloth'], 'review:S1:motion1'] if mark else [])
    for key in ('cloth', 'motion1') if mark else ():
        stands(run, key, 'S1fixre1', 'S1fix')
    was = {k: item(run, k) for k in ('cloth', 'motion1')}
    old_ = planted(**plant) if plant else {}
    asked = call(run, fix, new)
    planted(**old_)
    return run, ids, asked, was


run, ids, asked, was = carried('stood_carry')
it, rec = item(run, 'cloth'), rd(closing.verify_file(run, 'S1', 'S1fixre1'))
assert was['cloth']['verify']['version'] == 'S1fix' and it['verify']['version'] == 'S1fixre1' and it['verify']['seen_on'] == 'S1fix' and it['verify']['outcome'] == 'still there' \
    and ids['cloth'] in rec['carried'] and not rec.get('stood') and not rec.get('differ'), it['verify']
assert (it['state'], it['by'], it['reach'], it['needs'], it['reach_of'], it['open_reason']) == ('left', 'label', 'data', ['data#ch:cup'], 'S1fix', was['cloth']['open_reason']) \
    and not about(asked, 'the cloth'), 'the answer is carried as for every item, and the reach it had stays: %s' % it
row = next(r for r in closing.classify(run) if r['id'] == 'review:S1:motion1')
FILE2 = 'closure/S1/verify_S1fixre1.json'
assert row['kind'] == 'closed_evidence' and row['record']['closing']['asked_of'] == dict(version='S1fixre1', seen_on='S1fix', same_pictures=item(run, 'motion1')['verify']['pictures'], shown=OWN1) \
    and row['record']['same_views'] == dict(version='S1fixre1', of='S1fix', round=1, record='reopen/r1/round.json', views=1, not_checked=NOFILE % 'S1fixre1',
                                            door='carried the answer its seats gave of S1fix (%s)' % FILE2, rests_on=[
        dict(by='reopen', compared='1 view of the item in S1fix and S1fixre1', record='reopen/r1/round.json'),
        dict(by='closure_verify', compared='the pictures its seats answered on, of S1fix, with those of S1fixre1', record=FILE2)]), row
# ... what the round did not mark (and the planted "it is an item like any other"): the reach of S1fix leaves the item, as it does at every later version
for name, kw in (('stood_carry_plain', dict(mark=False)), ('stood_carry_plant', dict(plant=dict(unchanged=lambda it: False)))):
    run, ids, asked, was = carried(name, **kw)
    assert item(run, 'cloth')['verify']['seen_on'] == 'S1fix' and item(run, 'cloth')['reach_of'] == 'S1fixre1', 'the control, and the plant is seen: %s' % item(run, 'cloth')


# 5. answers that come late (asked before the round, not yet written when its stage marked the item) are not written on it: the label seat's, the reach
#    seat's, a reach that was to leave it, and the verify seats' about the version the round replaced. The record of each says so; the rest is written as ever
def late_label(name, plant=False):
    run, before, after = scene(name)
    cfg_ = dict(BOTH, closure_label='act')
    assert closing.label_begin(run, cfg_, 'S1', before, ask=quiet, log=quiet, notes=NOTES, kept=True)['stage'] == 'asked'
    lock(run, 'S1fixre1', like='S1fix')
    went_on(run, 'S1fixre1', 'S1fix', ['review:S1:motion1'])
    stands(run, 'motion1', 'S1fixre1', 'S1fix')
    led, old_ = item(run, 'motion1'), planted(_round_since=lambda it: None) if plant else {}
    ans = dict(items=[dict(id=k, in_reach=v[0], needs=v[1], cure=v[2], reason='read from the table') for k, v in ANSWER.items()])
    assert closing.label_step(run, cfg_, 'S1', answer=lambda n: ans, finished=lambda n: True, final=True, log=quiet)
    planted(**old_)
    return run, led


run, led = late_label('stood_label')
assert item(run, 'motion1') == led and 'label' not in led and rd(closing.label_file(run, 'S1'))['result']['review:S1:motion1']['overtaken'] == UNCH, item(run, 'motion1')
assert item(run, 'motion5')['by'] == 'label' and item(run, 'motion5')['label']['check']['verdict'] == 'refused', 'what the round did not mark gets its label'
run, led = late_label('stood_label_plant', plant=True)
assert item(run, 'motion1')['by'] == 'label' and item(run, 'motion1')['label']['check']['verdict'] == 'upheld', 'the plant is seen'


def late_reach(name, plant=False):
    run, before, after = scene(name)
    fid = closure.add(run, 'real', 'S1', 'cloth', 'the cloth has no weave', version='S1a')['id']
    closure.settle(run, fid, 'note', 'triage_S1', 'for the author of the fix')
    verify(run, before, after, both, {n: dict(V5='still there') for n in (A, B)})
    names = []
    assert closing.still_begin(run, both, 'S1', after, ask=lambda name, *a, **k: names.append(name), log=quiet)['stage'] == 'asked' and names == ['label_S1_still']
    lock(run, 'S1fixre1', like='S1fix')
    went_on(run, 'S1fixre1', 'S1fix', [fid])
    stands(run, 'cloth', 'S1fixre1', 'S1fix')
    led, old_ = item(run, 'cloth'), planted(_round_since=lambda it: None) if plant else {}
    ans = dict(items=[dict(id='L1', in_reach='no', needs=['data#ch:cup'], cure='none', reason='read from the table')])
    assert closing.still_step(run, both, 'S1', 'S1fix', answer=lambda n: ans, finished=lambda n: True, final=True, log=quiet)
    planted(**old_)
    return run, fid, led


run, fid, led = late_reach('stood_reach')
assert item(run, 'cloth') == led and led['state'] == 'note' and 'reach' not in led and rd(closing.still_file(run, 'S1', 'S1fix'))['result'][fid]['overtaken'] == UNCH, item(run, 'cloth')
run, fid, led = late_reach('stood_reach_plant', plant=True)
assert item(run, 'cloth')['by'] == 'label' and item(run, 'cloth')['reach'] == 'data', 'the plant is seen'
# ... a reach that was to leave the item when the record of the later version was made
run, ids, asked, got = unkept('stood_gone', both, SAID)
new = lock(run, 'S1are1')
assert ids['cloth'] in closing.still_begin(run, dict(BOTH, closure_label='act'), 'S1', new, ask=lambda *a, **k: 1 / 0, log=quiet)['gone']
went_on(run, ids=[ids['cloth']])
stands(run, 'cloth')
led = item(run, 'cloth')
assert closing.still_step(run, dict(BOTH, closure_label='act'), 'S1', 'S1are1', answer=lambda n: None, finished=lambda n: True, final=True, log=quiet)
rec = rd(closing.still_file(run, 'S1', 'S1are1'))
assert item(run, 'cloth') == led and led['reach'] == 'data' and rec['gone'][ids['cloth']]['overtaken'] == UNCH and item(run, 'rim')['reach'] is None, rec['gone']


def late_verify(name, how, plant=False):
    """The seats of closure_verify were asked about S1fix, and their answer is not written yet when a round is kept as
    S1fixre1. how "unchanged": the round's stage marked the cloth as left as it stood; "seats": the round was for the
    cloth, and its stage credited the cure to seats it asked itself. Then the answer about S1fix comes."""
    run, before, after = scene(name)
    for key, text in (('cloth', 'the cloth has no weave'), ('rim', 'the rim of the cup is faceted')):
        closure.settle(run, closure.add(run, 'real', 'S1', key, text, version='S1a')['id'], 'note', 'triage_S1', 'for the author of the fix')
    fid = item(run, 'cloth')['id']
    assert closing.verify_begin(run, VCFG, 'S1', before, after, ask=quiet, log=quiet)['stage'] == 'asked'
    lock(run, 'S1fixre1', like='S1fix' if how == 'unchanged' else None)
    went_on(run, 'S1fixre1', 'S1fix', [fid] if how == 'unchanged' else [])
    if how == 'unchanged':
        stands(run, 'cloth', 'S1fixre1', 'S1fix')
    else:
        waits(run, fid, 'S1fixre1', RSEATS, 'Is the cloth woven?')
        names = ['reopenclose1_p1_codex0', 'reopenclose1_p1_claude0']
        seated(run, *names)
        with closure.ledger(run) as d:
            it = next(x for x in d['items'] if x['id'] == fid)
            closure._past(it)
            it.update(state='repair', by='reopen', why='round 1: seen cured on S1fixre1 by %s' % ', '.join(names), open_reason=None, reopen=dict(it['reopen'], credit='seats'),
                      after='cured', after_version='S1fixre1', reopen_credit=dict(how='seats'),
                      closing=dict(question='Is the cloth woven?', asked_of=dict(version='S1fixre1', proof='abc'), by=names, author='sim_re1', answer='cured',
                                   margin={'asked': 2, 'for': 2, 'against': 0, 'flip': 1}),
                      evidence=dict(record='reopen/r1/round.json', lock='S1fixre1', replaced='S1fix', votes=[dict(seat='ck_S1', model='m', session=n, answer='cured') for n in names]))
    led, old_ = item(run, 'cloth'), planted(_round_since=lambda it: None) if plant else {}
    got = {n: dict(items=[dict(id='V%d' % k, outcome='still there', reason='seen') for k in range(1, 8)]) for n in (A, B)}
    assert closing.verify_step(run, VCFG, 'S1', 'S1fix', answer=got.get, finished=lambda n: True, final=True, log=quiet)
    planted(**old_)
    return run, fid, led


for how, words in (('unchanged', UNCH), ('seats', 'repair by reopen since it was asked about')):
    run, fid, led = late_verify('stood_verify_' + how, how)
    assert item(run, 'cloth') == led and 'verify' not in led and rd(closing.verify_file(run, 'S1', 'S1fix'))['result'][fid]['overtaken'] == words, (how, item(run, 'cloth'))
    assert item(run, 'rim')['verify']['version'] == 'S1fix' and item(run, 'rim')['after'] == 'still', 'what the round did not touch has its answer about S1fix'
    if how == 'seats':
        assert worth(run, fid)['kind'] == 'closed_evidence', 'and the closing of the round\'s stage reads as it did'
    run, fid, led = late_verify('stood_verify_%s_plant' % how, how, plant=True)
    assert item(run, 'cloth')['verify']['version'] == 'S1fix' and item(run, 'cloth')['after'] == 'still', 'the plant is seen (%s)' % how
print('an item a kept round left as it stood keeps what it had: where its pictures are the same bytes no seat is asked and nothing is written (the door records what it\n'
      '  compared), and a cure of the version before holds by the round\'s record, the record naming whose comparison it rests on; an earlier answer of the seats is carried\n'
      '  as for every item and the reach stays; where the door\'s own pictures differ the seats are asked and the two comparisons are said to disagree; a mark that comes\n'
      '  after the door\'s call takes nothing back, and the stage\'s record may come before that call or after it; where the lock\'s check states another file than the\n'
      '  door looked at nothing is carried, and the tie says what of the file no record lets check; late answers of the label seat, the reach seat and the verify seats\n'
      '  are not written on it; the plants are seen', flush=True)

# ---------------------------------------------------------------- 11. the reach is the label key's; what an answer was given on
# closure_label acts and closure_verify is off (or only reports): a later version that is kept still takes the reach
# that a seat said of the version before off the item. Nobody is asked; the record of the new version says what left
LONE = dict(BOTH, closure_label='act')
for name, cfg2, answers, known, asks in (
        ('lone_off', LONE, {}, 'nobody was asked whether it is still there', []),
        ('lone_cannot', dict(LONE, closure_verify='report'), {n: says('cannot tell') for n in VA}, 'it is not known whether it is still there (the seats that were asked could not tell)', VA),
        ('lone_cured', dict(LONE, closure_verify='report'), {n: says('cured') for n in VA}, 'the seats that were asked saw it cured, which is reported and not acted on', VA)):
    run, ids, names, old, new = then_kept(name, answers, cfg=cfg2)
    it = item(run, 'cloth')
    assert sorted(names) == sorted(asks), 'no seat is asked what a cure needs: %s' % names
    assert it['state'] == 'left' and it['by'] == 'label' and it['reach'] is None and it['needs'] == [] and it['reach_of'] == 'S1are1' and it.get('after') is None, \
        'what the seat said of S1a is not on the item as the reach of S1are1 (%s): %s' % (name, {k: it.get(k) for k in ('reach', 'needs', 'reach_of')})
    rec = rd(closing.still_file(run, 'S1', 'S1are1'))
    assert it['why'] == 'of S1are1, the version that goes on, %s, and nobody has said what a cure of it needs there. %s' % (known, OF_A) \
        and it['open_reason'] == {'class': 'unverified', 'detail': it['why'], 'needs': []}, (name, it['why'])
    assert [h['by'] for h in it['history']] == ['triage_S1', 'label'], 'the settlement before is kept once: %s' % it['history']
    assert rec['gone'][ids['cloth']] == dict(known=known, cls='unverified', of='S1a', was=['left', 'label']) and rec['applied'] and rec['seats'] == [] and rec['ids'] == {}, rec
    assert item(run, 'rim')['reach'] is None and item(run, 'rim')['reach_of'] == 'S1are1' and item(run, 'rim')['state'] == 'note', 'a cure in the shot\'s reach was said of S1a too'
    if reopen:
        assert not reopen.raised(it) and reopen.levels(it) == [] and reopen.reach_of(it) is None, 'the stage that orders rounds reads no reach of S1are1'
# ... the pictures of the new version are those of the one before, byte for byte (nobody is asked): the same
run, ids, asked, got = unkept('lone_same', both, SAID)
old, new = run / 's' / 'lock_S1a' / 'work' / 'out', lock(run, 'S1are1', like='S1a')
stage_checks(run, dict(LONE, closure_verify='report'), [('S1', old, new)], ask=lambda *a, **k: 1 / 0, answer=lambda n: None, finished=lambda n: True, sleep=quiet, log=quiet)
it = item(run, 'cloth')
assert it['reach'] is None and it['reach_of'] == 'S1are1' and it['open_reason']['class'] == 'unverified' and 'are the same bytes' in it['why'], it
# ... found still there by seats that only report: the seat of the new version is asked, as before, and the settlement is kept once
run, ids, names, old, new = then_kept('lone_report', dict(THERE, label_S1_still_S1are1=None), cfg=dict(BOTH, closure_label='act', closure_verify='report'))
rec = rd(closing.still_file(run, 'S1', 'S1are1'))
assert [h['by'] for h in item(run, 'cloth')['history']] == ['triage_S1', 'label'] and list(rec['gone']) == [ids['rim']] and rec['ids'] == {'L1': ids['cloth']}, (item(run, 'cloth')['history'], rec.get('gone'))
assert item(run, 'rim')['reach'] is None and item(run, 'rim')['reach_of'] == 'S1are1', 'the rim, which the seats saw cured, is not asked about, and what was said of it of S1a leaves it'
# ... with closure_label reporting nothing is on an item to take off, and no record is written
run, ids, names, old, new = then_kept('lone_quiet', {}, cfg=dict(BOTH, closure_label='report'))
assert item(run, 'cloth')['reach'] == 'data' and item(run, 'cloth')['reach_of'] == 'S1a' and not closing.still_file(run, 'S1', 'S1are1').exists(), 'a report changes no reach'
# the planted change "only the verify seats take a reach off" is seen
was = planted(_reach_stale=lambda *a, **k: {})
run, ids, names, old, new = then_kept('lone_plant', {}, cfg=LONE)
planted(**was)
assert item(run, 'cloth')['reach'] == 'data' and item(run, 'cloth')['needs'] == ['data#ch:cup'], 'the plant is seen: the reach of S1a is on the item as that of S1are1'
# written once, and the second guard needs no mark: a seat has said a reach of a later version since, the record of S1are1
# has lost its mark, and the checks are called for S1are1 again (a stage that is run again)
for plant in (False, True):
    run, ids, names, old, new = then_kept('lone_since%d' % plant, {}, cfg=LONE)
    with closure.ledger(run) as d:
        next(x for x in d['items'] if x['id'] == ids['cloth']).update(reach='data', needs=['data#ch:crane'], reach_of='S1are2')
    f = closing.still_file(run, 'S1', 'S1are1')
    closure.write(f, {k: v for k, v in rd(f).items() if k != 'applied'})
    was = planted(_reach_since=lambda g, it: None) if plant else {}
    stage_checks(run, LONE, [('S1', old, new)], ask=lambda *a, **k: 1 / 0, answer=lambda n: None, finished=lambda n: True, sleep=quiet, log=quiet)
    planted(**was)
    it = item(run, 'cloth')
    if plant:
        assert it['needs'] == [] and it['reach_of'] == 'S1are1', 'the plant is seen: the reach of S1are2 was taken off by the record of S1are1'
    else:
        assert it['needs'] == ['data#ch:crane'] and it['reach_of'] == 'S1are2' and rd(f)['gone'][ids['cloth']]['overtaken'] == 'a reach of S1are2 was written since' and rd(f)['applied'], it
# ... and a version that was asked BEFORE the version the reach was said of takes nothing off (it is asked again for the first time
# of this question: it has no record of it). The seat of S1are1 named what holds the cloth there; then S1mid, asked earlier, comes by
for plant in (False, True):
    run, ids, names, old, new = then_kept('lone_early%d' % plant, dict(THERE, label_S1_still_S1are1=dict(items=[dict(id='L1', in_reach='no', needs=['data#ch:crane'], cure='none', reason='-')])))
    mid = lock(run, 'S1mid')
    closure.write(closing.verify_file(run, 'S1', 'S1mid'), dict(sid='S1', tag='S1mid', before='S1a', stage='done', ids={}, same=[], carried={}, questions={}, shown={}, seats=[], result={},
                                                             at=rd(closing.verify_file(run, 'S1', 'S1are1'))['at'] - 100, applied=1))
    was = planted(_asked_after=lambda *a: False) if plant else {}
    stage_checks(run, both, [('S1', old, mid)], ask=lambda *a, **k: 1 / 0, answer=lambda n: None, finished=lambda n: True, sleep=quiet, log=quiet)
    planted(**was)
    it = item(run, 'cloth')
    if plant:
        assert it['needs'] == [] and it['reach_of'] == 'S1mid', 'the plant is seen: an earlier version took the reach of S1are1 off'
    else:
        assert it['needs'] == ['data#ch:crane'] and it['reach_of'] == 'S1are1' and not closing.still_file(run, 'S1', 'S1mid').exists(), it
# ... and the other way round: closure_verify acts and the label key is off in this call (the reach is on the item from a call that
# had it). The answer of the seats about S1are1 takes the reach of S1a off by itself: found still there, or not to be told
for name, answers, cls, known in (('verify_alone_still', THERE, 'still', 'the seats that were asked found it still there'),
                                  ('verify_alone_cannot', {n: says('cannot tell') for n in VA}, 'unverified', 'it is not known whether it is still there (the seats that were asked could not tell)')):
    run, ids, names, old, new = then_kept(name, answers, cfg=dict(BOTH, closure_verify='act'))
    it = item(run, 'cloth')
    assert sorted(names) == sorted(VA) and not closing.still_file(run, 'S1', 'S1are1').exists(), 'the label key is off: no seat is asked what a cure needs, no record of it (%s)' % names
    assert it['state'] == 'left' and it['reach'] is None and it['needs'] == [] and it['reach_of'] == 'S1are1' and it['open_reason'] == {
        'class': cls, 'detail': 'of S1are1, the version that goes on, %s, and nobody has said what a cure of it needs there. %s' % (known, OF_A), 'needs': []}, (name, it)
# ... seen cured by seats that act, the label key off: the answer takes the reach of S1a off the two items by itself (no record of the
# label key's is written in this call, and no other door does it a second time). The cloth was left with it: it is a note again,
# and what was left is in `was`. The rim carried a cure in the shot's reach of S1a: seen cured in S1are1, that is S1a's record
run, ids, names, old, new = then_kept('verify_alone_cured', {n: says('cured') for n in VA}, cfg=dict(BOTH, closure_verify='act'))
it, rim = item(run, 'cloth'), item(run, 'rim')
assert sorted(names) == sorted(VA) and not closing.still_file(run, 'S1', 'S1are1').exists(), names
assert it['state'] == 'note' and it['by'] == 'verify' and it['reach'] is None and it['needs'] == [] and it['reach_of'] == 'S1are1' \
    and [it['was'][k] for k in ('state', 'by', 'reach', 'needs', 'reach_of')] == ['left', 'label', 'data', ['data#ch:cup'], 'S1a'], it
assert rim['state'] == 'note' and rim['after'] == 'cured' and rim['after_version'] == 'S1are1' and rim['reach'] is None and rim['needs'] == [] and rim['reach_of'] == 'S1are1', rim
# a seat's reach that does not say of which version it was said (no `reach_of`) is not taken as said of the version that goes on: it is
# read as said of another version, and leaves the item like one. (The module's own writers always say the version; a reach that
# another program writes on an item must say it too.) Its twin, said of S1are1 itself, stays
for name, of in (('lone_unsaid', None), ('lone_said', 'S1are1')):
    run, ids, asked, got = unkept(name, both, SAID)
    with closure.ledger(run) as d:
        x = next(i for i in d['items'] if i['id'] == ids['cloth'])
        x.pop('reach_of')
        x.update({'reach_of': of} if of else {})
    old, new = run / 's' / 'lock_S1a' / 'work' / 'out', lock(run, 'S1are1')
    stage_checks(run, LONE, [('S1', old, new)], ask=lambda *a, **k: 1 / 0, answer=lambda n: None, finished=lambda n: True, sleep=quiet, log=quiet)
    it = item(run, 'cloth')
    if of:
        assert it['reach'] == 'data' and it['needs'] == ['data#ch:cup'] and it['reach_of'] == 'S1are1' and it['open_reason']['class'] == 'upstream_not_offered', it
    else:
        assert it['reach'] is None and it['needs'] == [] and it['reach_of'] == 'S1are1' and it['open_reason']['class'] == 'unverified' and it['why'].endswith(OF_A), it
        assert rd(closing.still_file(run, 'S1', 'S1are1'))['gone'][ids['cloth']]['of'] is None, 'the record says that the reach named no version'
# what is known of a finding in the version that goes on is what the seats said of THAT version: an answer the item carries about
# another version is not it
run, ids, asked, got = unkept('lone_other', both, SAID)
with closure.ledger(run) as d:
    next(i for i in d['items'] if i['id'] == ids['cloth']).update(verify=dict(version='S1old', outcome='still there', votes=[dict(name='verify_S1old_codex0', outcome='still there', reason='-')]))
old, new = run / 's' / 'lock_S1a' / 'work' / 'out', lock(run, 'S1are1')
stage_checks(run, LONE, [('S1', old, new)], ask=lambda *a, **k: 1 / 0, answer=lambda n: None, finished=lambda n: True, sleep=quiet, log=quiet)
assert rd(closing.still_file(run, 'S1', 'S1are1'))['gone'][ids['cloth']] == dict(known='nobody was asked whether it is still there', cls='unverified', of='S1a', was=['left', 'label']) \
    and item(run, 'cloth')['open_reason']['class'] == 'unverified', rd(closing.still_file(run, 'S1', 'S1are1'))['gone']
# a reach that is to leave an item is not taken off one that another door has settled since the record was made (the record
# was made, the round's stage left the cloth with its own reason, then the step runs): the row says so, and the reach stays
run, ids, asked, got = unkept('lone_settled', both, SAID)
old, new = run / 's' / 'lock_S1a' / 'work' / 'out', lock(run, 'S1are1')
assert closing.still_begin(run, LONE, 'S1', new, ask=lambda *a, **k: 1 / 0, log=quiet)['gone'][ids['cloth']]['was'] == ['left', 'label']
stage = 'no round is ordered for it: no check of it can be made on a trial version'
closure.settle(run, ids['cloth'], 'left', 'reopen', stage, open_reason={'class': 'upstream_not_offered', 'detail': stage, 'needs': ['data#ch:cup']})
led = item(run, 'cloth')
assert closing.still_step(run, LONE, 'S1', 'S1are1', answer=lambda n: None, finished=lambda n: True, final=True, log=quiet)
rec = rd(closing.still_file(run, 'S1', 'S1are1'))
assert item(run, 'cloth') == led and led['reach'] == 'data' and rec['gone'][ids['cloth']]['overtaken'] == 'left by reopen since it was asked about' and rec['applied'], \
    'the reach is not taken off what another door settled since: %s' % item(run, 'cloth')
assert item(run, 'rim')['reach'] is None and item(run, 'rim')['reach_of'] == 'S1are1' and 'overtaken' not in rec['gone'][ids['rim']], 'the rim, which nobody settled since, is as the record found it'
# A LIMIT, pinned as it is. With the label key alone no record says when a version was asked about that had nothing to ask (the
# record of the seats of closure_verify is the one that is read, _asked_after): the fix stage is run again for S1fix after a seat
# has said the reach of the later S1fixre1, and that call takes the reach off. The direction is strict: the item stays open and
# says no reach, nothing is closed. With both keys the reach of the later version stays
for name, cfg2 in (('lone_again', LONE), ('both_again', both)):
    run, first, fix = scene(name)
    fid = closure.add(run, 'real', 'S1', 'cloth', 'the cloth has no weave', version='S1a')['id']
    closure.settle(run, fid, 'note', 'triage_S1', 'for the author of the fix')
    seat = lambda n: dict(items=[dict(id='L1', in_reach='no', needs=['data#ch:cup'], cure='none', reason='read from the table')]) if n.startswith('label_S1_still') else None  # noqa: E731
    call = lambda shots: stage_checks(run, cfg2, shots, ask=quiet, answer=seat, finished=lambda n: True, sleep=quiet, log=quiet)  # noqa: E731
    call([('S1', first, fix)])
    new = lock(run, 'S1fixre1')
    call([('S1', new, new)])
    assert item(run, 'cloth')['reach'] == 'data' and item(run, 'cloth')['reach_of'] == 'S1fixre1', item(run, 'cloth')
    call([('S1', first, fix)])
    it = item(run, 'cloth')
    if cfg2 is LONE:
        assert it['state'] == 'left' and it['reach'] is None and it['needs'] == [] and it['reach_of'] == 'S1fix' and it['open_reason']['class'] == 'unverified', \
            'the limit as it is (when this fails the limit is gone: change the row and the sentence in _asked_after): %s' % it
    else:
        assert it['reach'] == 'data' and it['needs'] == ['data#ch:cup'] and it['reach_of'] == 'S1fixre1', it
print('the reach is the label key\'s: with closure_verify off, reporting, unable to tell or seeing it cured, a later version takes the earlier version\'s reach off '
      'the item, once, and never one that was said since or of a later version; a reach that names no version is read as said of another one; the plants are seen', flush=True)

# a problem's own frames are a picture of it only where BOTH locks hold a frame it names. The lock before holds frame 40 of the
# frames 39 to 41. Where the lock after holds it too, the problem is asked on those two pictures; where the lock after holds only
# frame 82, the reel's nearest frame there is no picture of the problem, and it is asked on the strips, by their rule
for hold in (True, False):
    run = scene('own_both%d' % hold)[0]
    mid, new = lock(run, 'S1fixre1'), lock(run, 'S1fixre2')
    if not hold:
        (new / 'check' / 'reel' / 'f0040.jpg').unlink()
        closure.write(new / 'check' / 'reel.json', dict(frames=[82]))
    fid = closure.add(run, 'real', 'S1', 'weight', 'the weight passes through the pile in frames 39 to 41', frames=[39, 41], version='S1a')['id']
    closure.settle(run, fid, 'note', 'triage_S1', 'for the author of the fix')
    shown = []
    closing.verify_begin(run, VCFG, 'S1', mid, new, ask=lambda name, prompt, pics, schema, **kw: shown.append([n for _, n in pics]), log=quiet)
    rec = rd(closing.verify_file(run, 'S1', 'S1fixre2'))
    key = next(k for k, f in rec['ids'].items() if f == fid)
    own = sorted({n for pics in shown for n in pics if n.startswith(key + '_')})
    if hold:
        assert rec['shown'][fid]['how'] == 'frames' and own == ['%s_after.jpg' % key, '%s_before.jpg' % key], (rec['shown'][fid], own)
    else:
        assert rec['shown'][fid]['how'] in ('strips', 'none') and not own and not rec['shown'][fid]['words'].startswith(closing.OWN_WORDS), (rec['shown'][fid], own)
print('own frames are a picture of a problem only where both locks hold a frame it names', flush=True)

# an answer is about the pictures that showed the seats the problem. The problem's own frames are the same bytes in the later
# version and its strip is another. An answer given on those frames that did not see it cured stands (nobody is asked: "cured"
# is not said of pictures on which the seats found it still there). A "cured" of the version before does not stand: one of the
# pictures it was given on is another now. The seats are asked of the later version, on its own frames, and what they say closes
# it or leaves it. (again False: the planted change "the same bytes ask nobody" is seen: not asked, not verified, nothing closes)
sha = lambda b: __import__('hashlib').sha256(b).hexdigest()  # noqa: E731
THEN = lambda word: lambda name: dict(items=[dict(id='V%d' % k, outcome=word, reason='seen') for k in range(1, 9)]) if name.startswith('verify_') else None  # noqa: E731
for name, v1, form, again, word in (('own_still', 'still there', True, True, 'cured'), ('own_strict', 'still there', False, True, 'cured'),
                                    ('own_cured', 'cured', True, True, 'cured'), ('own_cured_there', 'cured', True, True, 'still there'),
                                    ('own_cured_cannot', 'cured', True, True, 'cannot tell'), ('own_cured_strict', 'cured', False, True, 'cured'),
                                    ('own_cured_plant', 'cured', True, False, 'cured')):
    run, ids = silent(name, cfg, dict(STILL, V1=v1), SAID)[:2]
    fix, new = run / 's' / 'lock_S1fix' / 'work' / 'out', lock(run, 'S1fixre1')
    (new / 'check' / 'reel' / 'f0040.jpg').write_bytes((fix / 'check' / 'reel' / 'f0040.jpg').read_bytes())
    asked = []
    was = planted(**({} if form else {'OWN_CARRIES': False}), **({} if again else {'OWN_AGAIN': False}))    # (the module's own values where the case names none)
    stage_checks(run, cfg, [('S1', fix, new)], ask=lambda n, prompt, pics, *a, **k: asked.append((n, prompt, [x for _, x in pics])), answer=THEN(word), finished=lambda n: True, sleep=quiet, log=quiet)
    planted(**was)
    it, rec = item(run, 'motion1'), rd(closing.verify_file(run, 'S1', 'S1fixre1'))
    mine = [(n, q, pics) for n, q, pics in asked if 'The tea cup arrives late' in q]
    row = next(x for x in closing.classify(run) if x['id'] == it['id'])
    if v1 == 'cured' and again:                     # asked again of S1fixre1, on its own frame, by the seats of that version
        key = next(k for k, fid in rec['ids'].items() if fid == it['id'])
        assert [n for n, _, _ in mine] == VS and all('%s_before.jpg' % key in pics and '%s_after.jpg' % key in pics for _, _, pics in mine), [(n, pics) for n, _, pics in mine]
        assert all('%s. The problem' % key in q and 'The two pictures of its frames are the same, byte for byte' in q and 'cured' not in q.split('%s. The problem' % key)[1].split('\n\n')[0]
                   for _, q, _ in mine), 'the seats are told that the two pictures are the same, and not what the seats before them said'
        assert it['id'] not in rec['same'] and it['id'] not in rec['carried'] and rec['again'] == {it['id']: dict(seen_on='S1fix', said='cured')}, rec.get('again')
        v = it['verify']
        assert v['version'] == 'S1fixre1' and [x['name'] for x in v['votes']] == VS and 'seen_on' not in v and v['shown'].startswith(closing.OWN_WORDS) \
            and v['again'] == closing.AGAIN % 'S1fix', v
        if word == 'cured':                         # both see it cured in S1fixre1: closed on their answer about that version
            c = row['record']['closing']
            assert v['outcome'] == 'cured' and it['after'] == 'cured' and it['after_version'] == 'S1fixre1' and row['kind'] == 'closed_evidence', (it, row)
            assert c['asked_of']['version'] == 'S1fixre1' and c['by'] == VS and c['margin'] == dict(asked=2, cured=2, flip=1) and c['asked_of']['shown'].startswith(closing.OWN_WORDS), c
        elif word == 'still there':                 # found there: it is left, and nothing closes it
            assert v['outcome'] == 'still there' and it['after'] == 'still' and row['kind'] == 'note_not_followed' and row['record']['open_reason']['class'] == 'still', (it, row)
        else:                                       # they could not tell: not verified, and asked all the same
            assert v['outcome'] == 'unverified' and it['after'] == 'unverified' and row['kind'] == 'note_not_followed' and row['record']['open_reason']['class'] == 'unverified', (it, row)
        continue
    assert asked and not mine, 'nobody is asked about it: its own frame is the same bytes in both versions'
    assert 'again' not in rec and 'again' not in it['verify']
    if form and v1 != 'cured':
        assert it['id'] in rec['carried'] and it['id'] not in rec['same'] and rec['carried'][it['id']]['strips'] == 'differ'
        assert it['verify']['version'] == 'S1fixre1' and it['verify']['seen_on'] == 'S1fix' and it['verify']['outcome'] == v1 and len(it['verify']['votes']) == 2 \
            and it['verify']['pictures'] == [sha(b'frame 40 of S1fix')] and 'the strips are not' in it['verify']['why'], it['verify']
        assert it['after'] == 'still' and it['after_version'] == 'S1fixre1' and row['kind'] == 'open_reason', (it, row)
    else:                                           # the other form of the rule for an answer that did not see it cured (the switch), and the planted change:
        # not carried, not asked, not verified
        assert it['id'] in rec['same'] and it['id'] not in rec['carried'] and it['verify']['outcome'] == 'unverified' and it['after'] == 'unverified' and 'seen_on' not in it['verify'] \
            and not it['verify']['votes'] and it['verify']['why'] == 'the pictures of the two versions are the same bytes: no evidence of a change', it
        assert row['kind'] not in ('closed_evidence', 'one_seat_check', 'closed_rule'), 'nothing closes S1fixre1 on the answer about S1fix: %s' % row
# a carried answer is read as the ledger holds it. A vote of it that names no seat (a record cut short, a ledger another program wrote) is "a seat with no
# name" in what the item says, and an answer that states no outcome is not verified. Neither raises: an error in this door is logged by the scheduler's hook
# and the whole door is left out (closure.Closure.checks_of), for this shot and for every other
for name, cut in (('carried_noname', lambda v: v['votes'][0].pop('name')), ('carried_nooutcome', lambda v: v.pop('outcome'))):
    run, ids = silent(name, cfg, dict(STILL, V1='still there'), SAID)[:2]
    fix, new = run / 's' / 'lock_S1fix' / 'work' / 'out', lock(run, 'S1fixre1')
    (new / 'check' / 'reel' / 'f0040.jpg').write_bytes((fix / 'check' / 'reel' / 'f0040.jpg').read_bytes())
    with closure.ledger(run) as d:
        cut(next(x for x in d['items'] if x['id'].endswith(':motion1'))['verify'])
    try:
        stage_checks(run, cfg, [('S1', fix, new)], ask=lambda *a, **k: None, answer=THEN('cured'), finished=lambda n: True, sleep=quiet, log=quiet)
        raised = None
    except Exception as e:                           # noqa: BLE001  (the row is that there is none)
        raised = repr(e)
    assert raised is None, 'the door of closure_verify raises on a carried answer (%s): %s' % (name, raised)
    it, rec = item(run, 'motion1'), rd(closing.verify_file(run, 'S1', 'S1fixre1'))
    row = next(x for x in closing.classify(run) if x['id'] == it['id'])
    assert it['id'] in rec['carried'] and it['verify']['version'] == 'S1fixre1' and it['verify']['seen_on'] == 'S1fix' and len(it['verify']['votes']) == 2, it['verify']
    if name == 'carried_noname':
        assert it['after'] == 'still' and it['after_why'] == 'a seat with no name: seen in AFTER.png: still there; verify_S1fix_claude0: seen in AFTER.png: still there', it
    else:
        assert it['verify']['outcome'] is None and it['after'] == 'unverified', it
    assert row['kind'] not in closing.CLOSED + closing.WEAK, 'nothing closes it: %s' % row
print('a carried answer with a vote that names no seat, or with no outcome, is read (a seat with no name; not verified): the door does not raise', flush=True)
# ... an answer given on own frames is not carried to a lock that does not hold them, whatever its strip: not asked (the strips
# are the same bytes), not verified. That is the one place where an earlier "cured" on own frames ends with nobody asked: no
# picture of the frames can be shown of that version, and the record says so
run, ids = silent('own_gone', cfg, STILL, SAID)[:2]
fix, new = run / 's' / 'lock_S1fix' / 'work' / 'out', lock(run, 'S1fixre1', like='S1fix')
shutil.rmtree(new / 'check' / 'reel')
(new / 'check' / 'reel.json').unlink()
stage_checks(run, cfg, [('S1', fix, new)], ask=lambda *a, **k: 1 / 0, answer=CURED, finished=lambda n: True, sleep=quiet, log=quiet)
it = item(run, 'motion1')
assert it['verify']['version'] == 'S1fixre1' and it['verify']['outcome'] == 'unverified' and 'seen_on' not in it['verify'] and not it['verify']['votes'] \
    and it['verify']['why'] == closing.NO_FRAMES % ('frames 40 to 44', 'S1fixre1', 'S1fix', 'S1fix') and 'its lock keeps none' in it['verify']['why'], it['verify']
assert rd(closing.verify_file(run, 'S1', 'S1fixre1'))['same_why'] == {it['id']: it['verify']['why']}, 'the record says why nobody was asked, for that problem alone'
assert {x['id']: x['kind'] for x in closing.classify(run)}[it['id']] != 'closed_evidence', 'cured on S1fix, on frames S1fixre1 does not hold: that is no closing of S1fixre1'
assert item(run, 'motion2')['verify']['seen_on'] == 'S1fix', 'an answer given on the strips alone stands where the strips are the same (motion2 names no frames)'
# ... and only the answer about the version BEFORE can stand: the seats answered of S1fix; S1mid was locked since and nobody was
# asked of it; S1new has the pictures of S1mid, byte for byte. What was said on the pictures of S1fix is not carried to S1new
run, ids = silent('not_before', cfg, STILL, SAID)[:2]
mid = lock(run, 'S1mid')
new = lock(run, 'S1new', like='S1mid')
assert item(run, 'motion2')['verify']['version'] == 'S1fix' and item(run, 'motion2')['verify']['outcome'] == 'still there' and item(run, 'motion2')['verify']['votes']
stage_checks(run, cfg, [('S1', mid, new)], ask=lambda *a, **k: 1 / 0, answer=CURED, finished=lambda n: True, sleep=quiet, log=quiet)
for key in ('motion1', 'motion2'):                  # motion1 names frames and was answered on its own; motion2 names none
    v = item(run, key)['verify']
    assert v['version'] == 'S1new' and v['outcome'] == 'unverified' and 'seen_on' not in v and not v['votes'] \
        and v['why'] == 'the pictures of the two versions are the same bytes: no evidence of a change', (key, v)
assert rd(closing.verify_file(run, 'S1', 'S1new'))['carried'] == {}, 'an answer about S1fix is not the answer about S1mid, the version before S1new'
# ... and an answer given on the strips (the lock before kept no picture of the problem's frames then) does not stand where
# both locks now hold the problem's own frames and those differ, although the strips are the same: it is asked on its own frames
run, before, after = scene('strip_then_own')
shutil.rmtree(before / 'check' / 'reel')
(before / 'check' / 'reel.json').unlink()
st, asked, res = verify(run, before, after, VCFG, {A: dict(V1='still there'), B: dict(V1='still there')})
v = item(run, 'motion1')['verify']
assert v['outcome'] == 'still there' and v['version'] == 'S1fix' and not v['shown'].startswith(closing.OWN_WORDS), v
new = lock(run, 'S1fixre1', like='S1fix')
(new / 'check' / 'reel' / 'f0040.jpg').write_bytes(b'frame 40 of S1fixre1')
again = []
closing.verify_begin(run, VCFG, 'S1', after, new, ask=lambda name, prompt, pics, schema, **kw: again.append((prompt, [n for _, n in pics])), log=quiet)
rec = rd(closing.verify_file(run, 'S1', 'S1fixre1'))
mid1 = item(run, 'motion1')['id']
assert mid1 not in rec['carried'] and mid1 not in rec['same'] and rec['shown'][mid1]['how'] == 'frames', 'its own frames differ: the answer on the strips of S1fix does not stand'
assert again and all('The tea cup arrives late' in q and 'V1_before.jpg' in pics and 'V1_after.jpg' in pics for q, pics in again), [pics for _, pics in again]
assert item(run, 'motion2')['id'] in rec['carried'], 'a problem that names no frames was answered on the strips, and they are the same: that answer stands'
# its own frames are pictures of frames the problem names. The reel's frame nearest to them, outside them, is none: the problem is
# asked on the strips by their rule, and a "cured" on strips that hold none of its frames is no cure seen
for name, held, word, out in (('near_none', [1, 30, 60, 90], 'cured', 'unverified'), ('near_strip', [1, 42, 60, 90], 'cured', 'cured'), ('near_still', [1, 30, 60, 90], 'still there', 'still there')):
    run, outs = tmp / name, []
    for tag in ('S1a', 'S1fix'):
        out_ = run / 's' / ('lock_' + tag) / 'work' / 'out'
        (out_ / 'check' / 'reel').mkdir(parents=True)
        (out_ / 'check' / 'strip.png').write_bytes(bytes.fromhex('89504e470d0a1a0a0000000d49484452') + struct.pack('>II', 480, 272) + b'strip of ' + tag.encode())
        (out_ / 'check' / 'mid_small.jpg').write_bytes(b'middle of ' + tag.encode())
        closure.write(out_ / 'check' / 'check.json', dict(proofs={'strip.png': dict(frames=held)}))
        closure.write(out_ / 'check' / 'reel.json', dict(frames=[10, 82]))
        for k in (10, 82):
            (out_ / 'check' / 'reel' / ('f%04d.jpg' % k)).write_bytes(b'frame %d of ' % k + tag.encode())
        outs.append(out_)
    fid = closure.add(run, 'real', 'S1', 'p', 'the cup tips over in frames 40 to 44', version='S1a')['id']
    closure.settle(run, fid, 'note', 'triage_S1', 'for the author of the fix')
    st, asked, res = put(run, outs[0], outs[1], said=word)
    assert all(a['pics'] == ['BEFORE.png', 'AFTER.png'] for a in asked) and 'Its frames before and after' not in asked[0]['prompt'], 'frame 10 is no picture of frames 40 to 44: %s' % asked[0]['pics']
    assert res[fid]['outcome'] == out and not res[fid]['shown'].startswith(closing.OWN_WORDS), res[fid]
    assert (res[fid].get('said'), res[fid].get('why')) == (('cured', closing.NOT_SHOWN) if name == 'near_none' else (None, None)), res[fid]
    assert {x['id']: x['kind'] for x in closing.classify(run)}[fid] == ('closed_evidence' if out == 'cured' else 'note_not_followed'), name
# ... a reel frame inside the named frames is one, as before (frames 40 to 44, the reel holds 43)
run, before, after, ids = framed('near_in', 1, where=lambda k: 'in frames 8 to 12')
st, asked, res = put(run, before, after)
assert asked[0]['pics'] == ['BEFORE.png', 'AFTER.png', 'V1_before.jpg', 'V1_after.jpg'] and res[ids[0]]['shown'].startswith(closing.OWN_WORDS) and res[ids[0]]['outcome'] == 'cured'
print('an answer given on a problem\'s own frames that did not see it cured stands for a later version with the same bytes in them; a "cured" does not across\n'
      '  another strip: the seats are asked of that version on those frames, and their answer closes it or leaves it; none is carried to a lock without those\n'
      '  frames (nobody asked, and the record says that no picture of them can be shown), from a version that is not the one before, or from the strips to own\n'
      '  frames that differ; the reel\'s frame outside the named frames is no picture of them', flush=True)

# a further question of the same seats has its own prompt and pictures: the answer of each seat is checked against what THAT seat
# was asked (the door a whole scene goes through: no `answer` is handed in)
import pilots  # noqa: E402
run, before, after, ids = framed('ballot7', 7)
closing.verify_begin(run, VCFG, 'S1', before, after, ask=quiet, log=quiet)
st = rd(closing.verify_file(run, 'S1', 'S1fix'))
checked = {}


def ballot(run_, name, prompt, pictures, schema, model):
    checked[name] = (prompt, [n for _, n in pictures], schema, model)
    return dict(items=[dict(id=k, outcome='cured', reason='seen') for k in re.findall(r'^(V\d+)\. The problem', prompt, re.M)])


keep = pilots.checked_ballot
pilots.checked_ballot = ballot
try:
    assert closing.verify_step(run, VCFG, 'S1', 'S1fix', finished=lambda n: True, final=True, log=quiet)
finally:
    pilots.checked_ballot = keep
assert sorted(checked) == sorted(s['name'] for s in st['seats']) and len(checked) == 4, sorted(checked)
for s in st['seats']:
    prompt, pics, schema, model = checked[s['name']]
    second = s['name'].endswith('_q2')
    assert prompt == (s['prompt'] if second else st['prompt']) and pics == [n for _, n in (s['pictures'] if second else st['pictures'])] and model == s['model'], s['name']
    assert ('V7. The problem' in prompt) == second and ('V1. The problem' in prompt) != second and ('V7_after.jpg' in pics) == second, 'each seat is checked against its own question'
assert all(r['outcome'] == 'cured' and len(r['votes']) == 2 for r in closing.verify_result(run, 'S1', 'S1fix').values())
print('the seats of a further question are checked against their own prompt and pictures', flush=True)

# ---------------------------------------------------------------- 12. the file beside the name
# a finding that states what was measured of each version's file (`measured_on`) is put to the picture seats like every other note
# that went to the author, and their answer is written on it. It does not close it: such a finding closes on a measurement of the
# version that goes on (a rule's report; closing_standard), so the door writes no "cured" from the seats' word, with closure_verify
# alone (VCFG carries no closure_standard), and the standard follows none. Here the version the seats are asked of was not measured
# with the finding: the item says what is owed
CROSS = 'the cup crosses the saucer by 3 mm in frames 40 to 44'
M_A = dict(amount=3, unit='mm', nth=1, assembly='a' * 64)


def measured(name, **entries):
    """scene(), with a finding of the composition that states what was measured of each version's file (lock_S1a, and
    `entries`), which went to the author, and a second note beside it."""
    run, before, after = scene(name)
    mid = closure.add(run, 'compose', 'S1', 'cross', CROSS, frames=[40, 44], version='lock_S1a', measured_on=dict({'lock_S1a': M_A}, **entries))['id']
    closure.settle(run, mid, 'note', 'triage_S1', 'for the author of the fix')
    cid = closure.add(run, 'real', 'S1', 'cloth', 'the cloth has no weave', version='S1a')['id']
    closure.settle(run, cid, 'note', 'triage_S1', 'for the author of the fix')
    return run, before, after, mid


ALL = {n: {'V%d' % k: 'cured' for k in range(1, 9)} for n in (A, B)}
run, before, after, mid = measured('measured')
todo = [x['id'].split(':')[-1] for x in closing.to_verify(run, 'S1', 'S1fix')]
assert todo == ['motion1', 'motion2', 'motion3', 'motion4', 'motion5', 'cross', 'cloth'], 'the measured finding is among what the seats are asked: %s' % todo
st, asked, res = verify(run, before, after, VCFG, ALL)
it = item(run, 'cross')
worth = lambda run: next(x for x in closing.classify(run) if x['id'].endswith(':cross'))  # noqa: E731
OWED_M = (closing.OWED + ' (S1fix): cured on S1fix by %s, %s; that answer is kept and does not close a finding that states its measurement (`measured_on`). Owed: a measurement '
          'of that version that no longer finds it (a rule\'s report made of it)' % (A, B))
assert res[mid]['outcome'] == 'cured' and it['state'] == 'note' and it['verify']['outcome'] == 'cured' and len(it['verify']['votes']) == 2 \
    and all('crosses the saucer' in a['prompt'] for a in asked), it
assert (it['after'], it['after_version'], it['after_why']) == ('unverified', 'S1fix', OWED_M), 'the door writes no "cured" on a finding that states its measurement: %s' % it
notes = lambda run: closure.tally(run)['notes']  # noqa: E731
assert notes(run) == dict(cured=5, still=0, unverified=1, unchecked=0), 'the count of the ledger without the standard reads no cure of it: %s' % notes(run)
r = worth(run)
assert r['kind'] == 'note_not_followed' and r['record']['open_reason'] == {'class': 'unverified', 'detail': OWED_M} and r['record']['was']['by'] == [A, B] \
    and r['record']['was']['asked_of']['version'] == 'S1fix', r
was = planted(measured_owed=lambda *a: None)
assert worth(run)['kind'] == 'closed_evidence', 'the plant is seen: the seats\' "cured" closes a finding that states its measurement'
planted(**was)
assert item(run, 'cloth')['after'] == 'cured' and next(x for x in closing.classify(run) if x['id'].endswith(':cloth'))['kind'] == 'closed_evidence', 'the note beside it, of which nothing was measured'
with closure.ledger(run) as d:
    changed = closing.enforce(run, dict(BOTH, closure_standard='act'), d)
it = item(run, 'cross')
assert mid in changed and it['state'] == 'left' and it['by'] == 'closure' and it['open_reason'] == {'class': 'unverified', 'detail': OWED_M} and it['verify']['outcome'] == 'cured', it
# ... a finding that was LEFT with a label and states its measurement stays left where the seats say cured (the one beside it, of which nothing is measured,
# becomes a note that was seen cured, as ever)
run, before, after, mid = measured('measured_left_twin')            # (the twin, of which nothing is measured: the seats' cured makes it a note)
verify(run, before, after, VCFG, ALL)
twin, twin_notes = item(run, 'motion1'), notes(run)
assert twin['state'] == 'note' and twin['by'] == 'verify' and twin['after'] == 'cured' and twin['was']['state'] == 'left', twin
run, before, after, mid = measured('measured_left')
with closure.ledger(run) as d:
    next(x for x in d['items'] if x['id'].endswith(':motion1'))['measured_on'] = {'lock_S1a': M_A}
verify(run, before, after, VCFG, ALL)
it1 = item(run, 'motion1')
assert it1['state'] == 'left' and it1['by'] == 'sched' and 'was' not in it1 and it1['verify']['outcome'] == 'cured' and len(it1['verify']['votes']) == 2 and it1['after'] == 'unverified' \
    and it1['after_why'].startswith(closing.OWED + ' (S1fix): cured on S1fix by '), it1
assert notes(run) == dict(twin_notes, cured=twin_notes['cured'] - 1), (notes(run), twin_notes)
assert next(x for x in closing.classify(run) if x['id'].endswith(':motion1'))['kind'] not in closing.CLOSED + closing.WEAK
print('a finding that states what was measured of each version is put to the picture seats like every other and their answer is written on it; it closes '
      'nothing: the door writes no "cured", and the item says what is owed', flush=True)

# ... but where the item itself states the finding as measured of the very version the seats were asked of, their "cured" does not stand
# against that measurement: no closing, reason `still`, under the lock of that name (as the composition keeps a version's records) and under
# the version's own name. The door writes "still" with that sentence, with closure_verify alone (before: it wrote "cured", and the count of
# the ledger without the standard read a cure); the seats' answer is on the item; the standard reads the same sentence from that answer
STILL_M = ('cured on S1fix by %s, %s; the item itself states the finding as measured of that version (`measured_on.%%s`): an answer does not stand against the '
           'measurement of the same version' % (A, B))
for name in ('lock_S1fix', 'S1fix'):
    run, before, after, mid = measured('measured_' + name, **{name: dict(amount=2, unit='mm', nth=2, assembly='b' * 64)})
    st, asked, res = verify(run, before, after, VCFG, ALL)
    it, r = item(run, 'cross'), worth(run)
    assert (it['after'], it['after_version'], it['after_why']) == ('still', 'S1fix', STILL_M % name) and it['verify']['outcome'] == 'cured' and len(it['verify']['votes']) == 2 \
        and all('crosses the saucer' in a['prompt'] for a in asked), it
    assert notes(run) == dict(cured=5, still=1, unverified=0, unchecked=0), notes(run)
    assert r['kind'] == 'note_not_followed' and r['record']['open_reason'] == {'class': 'still', 'detail': STILL_M % name} and r['record']['was']['by'] == [A, B], r
    was = planted(measured_there=lambda *a: None)
    assert worth(run)['record']['open_reason'] == {'class': 'unverified', 'detail': OWED_M}, 'the plant is seen: the measurement of the very version is not read (what is left is "owed")'
    planted(**was)
    was = planted(measured_there=lambda *a: None, measured_owed=lambda *a: None)
    assert worth(run)['kind'] == 'closed_evidence', 'the plant is seen: the seats\' "cured" closes it against the measurement of the version they were asked of'
    planted(**was)
    with closure.ledger(run) as d:
        changed = closing.enforce(run, dict(BOTH, closure_standard='act'), d)
    it = item(run, 'cross')
    assert mid in changed and it['state'] == 'left' and it['by'] == 'closure' and it['open_reason']['class'] == 'still' and name in it['open_reason']['detail'], it
    assert next(x for x in closing.classify(run) if x['id'].endswith(':cloth'))['kind'] == 'closed_evidence', 'the note beside it, of which nothing was measured, stands'
# ... an entry of a version that is neither the one the cure was seen on nor the one that goes on says nothing of them: no "still", and no
# closing either (what is owed); and an answer that is not "cured" is read as before
run, before, after, mid = measured('measured_other', lock_S1b=dict(amount=4, unit='mm', nth=2, assembly='c' * 64))
verify(run, before, after, VCFG, ALL)
assert item(run, 'cross')['after'] == 'unverified' and worth(run)['record']['open_reason'] == {'class': 'unverified', 'detail': OWED_M}, worth(run)
run, before, after, mid = measured('measured_said', lock_S1fix=dict(amount=2, unit='mm', nth=2, assembly='b' * 64))
verify(run, before, after, VCFG, {A: {'V%d' % k: 'still there' for k in range(1, 9)}, B: {'V%d' % k: 'cured' for k in range(1, 9)}})
r = worth(run)
assert r['kind'] == 'note_not_followed' and r['record']['open_reason']['class'] == 'still' and 'measured' not in r['record']['open_reason']['detail'], r
# ... the reading itself, by hand: only a closing that says "cured" is read against a measurement (a seat that was shown the finding and took it
# for no fault answered another question); the file of the version that was asked excuses no entry of another version (the one the answer was
# seen on, the one that goes on); an entry that is no record of a measurement still says that the version was measured with the finding
mt = lambda seen, of, now=None, answer='cured': closing.measured_there(dict(measured_on=seen), dict(closing=dict(asked_of=of, by=['a seat'], answer=answer)), now)  # noqa: E731
E = dict(amount=2, unit='mm', assembly='c' * 64)
assert mt({'lock_S1fix': E}, dict(version='S1fix')) and mt({'lock_S1fix': E}, dict(version='S1fix'), answer='no fault') is None \
    and mt({'lock_S1fix': E}, dict(version='S1fix'), answer='explained') is None, 'only a cure is read against a measurement'
assert mt({'lock_S1b': E}, dict(version='S1a', pin='b' * 64), 'S1b') and mt({'lock_S1b': E}, dict(version='S1a', pin='b' * 64), 'S1c') is None, \
    'the file that was asked excuses no entry of the version that goes on'
assert mt({'lock_S1a': E}, dict(version='S1b', seen_on='S1a', pin='b' * 64)), 'the file that was asked excuses no entry of the version the answer was seen on'
assert mt({'S1fix': True}, dict(version='S1fix', pin='b' * 64)) and mt(None, dict(version='S1fix')) is None and mt({'lock_S1fix': E}, {}) is None
assert mt({'S1fix': None}, dict(version='S1fix')) and mt({'lock_S1fix': {}}, dict(version='S1fix')) and mt({'S1b': None}, dict(version='S1a'), 'S1b'), 'an entry that is None or empty is an entry'
mo = lambda seen, kind='closed_evidence', answer='cured', by=('a seat',): closing.measured_owed(  # noqa: E731
    dict(measured_on=seen), dict(closing=dict(asked_of=dict(version='S1fix'), by=list(by), answer=answer)), 'S1fix', kind)
assert mo({}) and mo({'lock_S1a': E}) and mo('a word') and mo({}, 'one_seat_check') and mo({}, 'margin_one') and mo({}, 'one_seat_look'), 'seats of every kind of closing'
assert mo(None) is None and mo({}, 'closed_rule') is None and mo({}, answer='explained') is None and mo({}, answer='not raised') is None, \
    'not a finding of which nothing is measured, not a rule\'s report, and only a cure is read against a measurement'
mu = closing.measured_under
assert mu(dict(measured_on={'S1fix': E}), 'S1fix') == 'S1fix' and mu(dict(measured_on={'lock_S1fix': E}), 'S1fix') == 'lock_S1fix' and mu(dict(measured_on={'lock_S1b': E}), 'S1fix') is None \
    and mu(dict(measured_on={'lock_S1fix': E}), 'S1fix', 'b' * 64) is None and mu(dict(measured_on={'lock_S1fix': E}), 'S1fix', 'c' * 64) == 'lock_S1fix' \
    and mu(dict(measured_on={'S1fix': None}), 'S1fix', 'b' * 64) == 'S1fix' and mu(dict(measured_on='a word'), 'S1fix') is None and mu({}, 'S1fix') is None, 'the name an entry stands under'
print('a "cured" does not stand against the item\'s own measurement of the version it was seen on (under its name or its lock\'s): not followed, '
      'reason still; an entry of another version says nothing of it', flush=True)

# an author's label that a seat upheld says of which version it was said: the one the seat was shown, the version the review was
# written about. With a kept fix that is not the version that goes on, and the item says so itself (as a seat's reach does)
run, ids = silent('label_of', cfg, dict(STILL, V1='still there'), SAID)[:2]
it = item(run, 'motion1')
assert it['state'] == 'left' and it['by'] == 'label' and it['open_reason']['class'] == 'upstream_not_offered' and it['reach_of'] == 'S1a' \
    and it['verify']['version'] == 'S1fix' and it['verify']['outcome'] == 'still there', it
assert next(x for x in closing.classify(run) if x['id'] == it['id'])['record']['reach_of'] == 'S1a'
assert all('reach_of' not in item(run, 'motion%d' % k) for k in (2, 3, 4, 5)), 'a label that was refused or not confirmed says no reach, of no version'
# ... seen cured in the version that goes on all the same: the label's reason leaves the item, with the version it was said of
run, ids = silent('label_of_cured', cfg, STILL, SAID)[:2]
it = item(run, 'motion1')
assert it['state'] == 'note' and it['by'] == 'verify' and it['reach_of'] is None and it['was']['reach_of'] == 'S1a' and it['was']['open_reason']['class'] == 'upstream_not_offered', it
print('an upheld label of the author says of which version it was said (the reviewed one); cured in the version that goes on, that leaves the item with the label', flush=True)

# an answer is about a FILE. The record of a question carries the file its pictures are of, as the lock's own check states it;
# a version that is made again under its name is another file, and an answer about the first is not written as the second's
WAS = '%s was made again under its name since the seats were asked (they were asked of the file %s; the file of that name is %s now): their answer is not about it'


def stamp(out, h):
    """The lock's own check states its saved file (h * 64): the lock as made, or made again under its name."""
    f = Path(out) / 'check' / 'check.json'
    closure.write(f, dict(rd(f), blend_sha256=h * 64))


def pinned(name):
    """scene(), with a finding that went to the author, the two locks stating their files and the fix stage's record."""
    run, before, after = scene(name)
    fid = closure.add(run, 'real', 'S1', 'cloth', 'the cloth has no weave', version='S1a')['id']
    closure.settle(run, fid, 'note', 'triage_S1', 'for the author of the fix')
    stamp(before, 'a')
    stamp(after, 'b')
    stage_rec(run / 'stage' / '5-fix.json', dict(shots=dict(S1=dict(version='S1fix', dir=str(after)))))
    return run, before, after, fid


seats_say = lambda word: lambda n: dict(items=[dict(id='V%d' % k, outcome=word, reason='seen') for k in range(1, 9)])  # noqa: E731
# ... the verify seats: asked of S1fix; the lock is made again under its name before they answer. Nothing of the answer is written
for plant in (False, True):
    run, before, after, fid = pinned('pin_step%d' % plant)
    closing.verify_begin(run, VCFG, 'S1', before, after, ask=quiet, log=quiet)
    rec = rd(closing.verify_file(run, 'S1', 'S1fix'))
    assert rec['pin'] == 'b' * 64 and rec['pin_of'] == str(after / 'check' / 'check.json') and rec['ids'], 'the record says which file the seats are asked of'
    stamp(after, 'c')
    was = planted(_remade=lambda st: None) if plant else {}
    assert closing.verify_step(run, VCFG, 'S1', 'S1fix', answer=seats_say('cured'), finished=lambda n: True, final=True, log=quiet)
    planted(**was)
    rec, it = rd(closing.verify_file(run, 'S1', 'S1fix')), item(run, 'cloth')
    if plant:
        assert it['after'] == 'cured' and it['verify']['pin'] == 'b' * 64, 'the plant is seen: the answer about the first file is written as the second\'s'
        continue
    words = WAS % ('S1fix', 'b' * 12, 'c' * 12)
    assert rec['remade'] == words and rec['applied'] and all(r['overtaken'] == words for r in rec['result'].values()), rec.get('remade')
    assert all('verify' not in x and x.get('after') is None for x in closure.items(run, 'S1')), 'no item carries the answer'
    assert {x['id']: x['kind'] for x in closing.classify(run)}[fid] == 'note_not_followed'
# ... they answered, and the lock is made again afterwards: the closing names the file that was asked, the records of the version
# that goes on state another, and the closing is not followed
run, before, after, fid = pinned('pin_later')
st, asked, res = verify(run, before, after, VCFG, ALL)
it = item(run, 'cloth')
row = lambda: next(x for x in closing.classify(run) if x['id'] == fid)  # noqa: E731
assert it['verify']['pin'] == 'b' * 64 and it['after'] == 'cured' and row()['kind'] == 'closed_evidence' \
    and row()['record']['closing']['asked_of'] == dict(version='S1fix', shown=STRIPS, pin='b' * 64), row()
# ... a measurement on the item (`measured_on`, written by hand and taken off again), like with like: the seats were asked of the file b. An entry
# of that version that was measured on another file (the lock as it was before it was made again under its name) says nothing of the file that
# was asked; an entry measured on that very file, and one that names no file (the name is all there is to compare), state the finding of it
for entry, said in ((dict(assembly='c' * 64), False), (dict(assembly='b' * 64), True), ({}, True)):
    with closure.ledger(run) as d:
        next(x for x in d['items'] if x['id'] == fid)['measured_on'] = {'lock_S1fix': dict(amount=2, unit='mm', nth=2, **entry)}
    # (an entry of another file of that name is no "still"; the item states its measurement all the same, and none of the file that was asked: what is owed)
    assert (row()['kind'], (row()['record'].get('open_reason') or {}).get('class')) == ('note_not_followed', 'still' if said else 'unverified'), (entry, row())
    assert said or row()['record']['open_reason']['detail'].startswith(closing.OWED + ' (S1fix): cured on S1fix by '), row()
with closure.ledger(run) as d:
    next(x for x in d['items'] if x['id'] == fid).pop('measured_on')
ANOTHER = 'cured on %s (%s); the version of that name that goes on is another file (%s, by %s): it was made again under its name since, and nobody asked the question of that one'
stamp(after, 'c')
r = row()
assert r['kind'] == 'note_not_followed' and r['record']['open_reason'] == {'class': 'unverified', 'detail': ANOTHER % ('S1fix', 'b' * 12, 'c' * 12, 's/lock_S1fix/work/out/check/check.json')} \
    and r['record']['was']['by'] == [A, B], r
keep = closing.file_of
closing.file_of = lambda *a: []
assert row()['kind'] == 'closed_evidence', 'the plant is seen: the name alone carries the seats\' answer to another file'
closing.file_of = keep
with closure.ledger(run) as d:
    changed = closing.enforce(run, dict(BOTH, closure_standard='act'), d)
assert fid in changed and item(run, 'cloth')['state'] == 'left' and 'another file' in item(run, 'cloth')['open_reason']['detail'], item(run, 'cloth')
stamp(after, 'b')                                   # (the file that was asked: the closing stands as it was read before)
# ... the same for the cure of a round that the seats of the version that goes on saw too
run, before, after, fid = rounded('pin_round')
stamp(after, 'b')
asked_again(run, before, after, 'cured')
credits(run, fid)
r = row()
assert r['kind'] == 'closed_evidence' and r['record']['closing']['by'] == VR and r['record']['closing']['asked_of']['pin'] == 'b' * 64, r
stamp(after, 'c')
r = row()
assert r['kind'] == 'note_not_followed' and r['record']['was']['by'] == VR and r['record']['open_reason']['detail'] == ANOTHER % (
    'S1fixre1', 'b' * 12, 'c' * 12, 's/lock_S1fixre1/work/out/check/check.json'), r
# ... and for an owner's repair that the picture seats saw cured in the version that goes on
run = tmp / 'pin_owner'
out = run / 's' / 'lock_S1fix' / 'work' / 'out'
closure.write(out / 'check' / 'check.json', dict(blend_sha256='b' * 64))
stage_rec(run / 'stage' / '5-fix.json', dict(shots=dict(S1=dict(version='S1fix', dir=str(out)))))
fid = closure.add(run, 'real', 'S1', 'arm', 'the arm bends the wrong way', version='S1a', question='Does the arm bend at the elbow?')['id']
closure.settle(run, fid, 'repair', 'owner', 'confirmed on S1a_o1', owner_checks=[dict(votes=[dict(name=n, answer=dict(outcome='cured')) for n in ('oc1', 'oc2')])],
               verify=dict(version='S1fix', pin='b' * 64, outcome='cured', question='Does the arm bend at the elbow?', votes=[dict(name=n, outcome='cured') for n in (A, B)]))
r = row()        # (the record of the picture seats is written by hand here: nothing shows that those seats were ever started, and their answer is no closing)
assert r['kind'] == 'note_not_followed' and r['record']['was']['by'] == [A, B] and r['record']['open_reason']['detail'].startswith(
    'the answer of the seats of closure_verify that the item carries names %s, %s, and the run has no task record at all' % (A, B)), r
seated(run, A, B)                                 # the run's own records of the two seats, as the scheduler leaves them
r = row()
assert r['kind'] == 'closed_evidence' and r['record']['closing']['by'] == [A, B] and r['record']['closing']['asked_of']['pin'] == 'b' * 64, r
stamp(out, 'c')
assert row()['kind'] == 'note_not_followed' and 'another file (cccccccccccc' in row()['record']['open_reason']['detail'], row()
# ... the label seat: shown S1a; that lock is made again under its name before the seat answers. No label check is written
LCFG = dict(BOTH, closure_label='act', closure_verify='act')
run, before, after, fid = pinned('pin_label')
closing.label_begin(run, LCFG, 'S1', before, ask=quiet, log=quiet, notes=NOTES)
assert rd(closing.label_file(run, 'S1'))['pin'] == 'a' * 64 and rd(closing.label_file(run, 'S1'))['ids']
stamp(before, 'c')
ans = dict(items=[dict(id='L1', in_reach='no', needs=['data#ch:cup'], cure='none', reason='the table'), dict(id='L2', in_reach='no', needs=['data#ch:cup'], cure='none', reason='the table')])
assert closing.label_step(run, LCFG, 'S1', answer=lambda n: ans, finished=lambda n: True, final=True, log=quiet)
rec = rd(closing.label_file(run, 'S1'))
assert rec['remade'] == WAS % ('S1a', 'a' * 12, 'c' * 12) and all(r['overtaken'] == rec['remade'] for r in rec['result'].values()) and rec['applied'], rec.get('remade')
assert all('label' not in x and x['by'] == 'sched' and x['why'] == LEFT for x in closure.items(run, 'S1') if x['source'] == 'review'), 'the labels stand as the stage left them: nobody confirmed them'
assert {x['id']: x['kind'] for x in closing.classify(run)}['review:S1:motion1'] == 'label_unchecked'
# ... the seat that is asked what a cure needs: the version that goes on is made again under its name before it answers
run, before, after, fid = pinned('pin_still')
st, asked, res = verify(run, before, after, VCFG, {n: {'V%d' % k: 'still there' for k in range(1, 9)} for n in (A, B)})
st = closing.still_begin(run, LCFG, 'S1', after, ask=quiet, log=quiet)
assert st['pin'] == 'b' * 64 and list(st['ids'].values()) == [fid], st.get('ids')
stamp(after, 'c')
ans = dict(items=[dict(id='L1', in_reach='no', needs=['data#ch:cup'], cure='none', reason='the table')])
assert closing.still_step(run, LCFG, 'S1', 'S1fix', answer=lambda n: ans, finished=lambda n: True, final=True, log=quiet)
rec, it = rd(closing.still_file(run, 'S1', 'S1fix')), item(run, 'cloth')
assert rec['remade'] == WAS % ('S1fix', 'b' * 12, 'c' * 12) and rec['result'][fid]['overtaken'] == rec['remade'] and rec['result'][fid]['verdict'] == 'upheld', rec
assert 'label' not in it and it.get('reach') is None and not it.get('needs') and it['state'] == 'note', 'what the seat said of the first file is on no item: %s' % it
# ... and what a record would take OFF an item: a reach that a seat said of S1a, a later version S1are1 that is kept and of which the
# seat is not asked. The record of S1are1 lists the reach as leaving; S1are1 is made again under its name before the step: it stays
run, ids, asked, got = unkept('pin_gone', both, SAID)
old, new = run / 's' / 'lock_S1a' / 'work' / 'out', lock(run, 'S1are1')
stamp(new, 'b')
st = closing.still_begin(run, LONE, 'S1', new, ask=lambda *a, **k: 1 / 0, log=quiet)
assert st['pin'] == 'b' * 64 and ids['cloth'] in st['gone'] and not st['ids'], st
stamp(new, 'c')
assert closing.still_step(run, LONE, 'S1', 'S1are1', answer=lambda n: None, finished=lambda n: True, final=True, log=quiet)
rec, it = rd(closing.still_file(run, 'S1', 'S1are1')), item(run, 'cloth')
assert it['reach'] == 'data' and it['needs'] == ['data#ch:cup'] and it['reach_of'] == 'S1a' and rec['gone'][ids['cloth']]['overtaken'] == rec['remade'] == WAS % ('S1are1', 'b' * 12, 'c' * 12), it
# a lock whose check states no file: the records carry none, and nothing is compared (as before)
run, before, after = scene('pin_none')
closing.verify_begin(run, VCFG, 'S1', before, after, ask=quiet, log=quiet)
assert 'pin' not in rd(closing.verify_file(run, 'S1', 'S1fix')) and closing._remade(rd(closing.verify_file(run, 'S1', 'S1fix'))) is None
print('an answer is about a file: the records of the three seats carry the file the lock\'s check states; made again under its name before the answer, nothing of\n'
      '  it is written; made again after it, the closing names the file that was asked and is not followed (a note, a round\'s cure, an owner\'s repair)', flush=True)
print('closing_label: ok')
