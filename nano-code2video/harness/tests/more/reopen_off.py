# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""With `reopen_rounds` and `reopen_report` off (the default) nothing of the reopen stage exists: the scene of
data_scene.py whose fix session leaves a problem to the data runs as it did before lanework/reopen.py was there.

1. Two scenes side by side, one without the keys and one with `reopen_rounds: 0, reopen_report: false`: no stage
   5-reopen, no folder RUN/reopen, no task of a round, no version put aside; the choice has neither `version` nor
   `history`; the problem is in the ledger as left by the scheduler with today's sentence and without a reach;
   the two scenes handed out the same tasks and hold the same records.
2. What the keys accept (reopen.validate): rounds only for a team scene led by data with a ledger, and not beside
   the stages that change the set or the shots in their own rounds. In a tree that has the check of a fix author's
   label, rounds only where that check acts: a third scene, started with `reopen_rounds: 1` and the check not
   acting, is refused at its start with the sentence, before any session.
   A scene that CONTINUES a delivered one (`adopt`) never starts with `reopen_rounds`: the round's stage runs in a
   team scene only (sched.py calls it at one place, after the fix stage of the team flow). No sentence of this
   stage names the pair; three STARTS of the scheduler show which refusal a start gives first:
     adoptplain  `data` not true, the source a folder with a contract without the block `data` (CONSTRUCTED: only
                 what a start reads of it before it refuses): reopen.validate's first condition, the scene WAITS
     adoptdata   `data` true, the same source: the data lane ends the start before reopen.validate is reached (a
                 FAILED start: data is not for a scene that continues a delivered one, lanework/simlane.py)
     adoptfrom   the source is the delivered scene `absent` of this test, whose motion comes from data (the one
                 kind of scene a round can reopen): the data lane ends the start at the source's contract
   and in process, reopen.validate alone refuses the pair whatever `data` says: with `data` true the ledger is off
   in every continued scene (checks/closure.py mode()), and rounds need the ledger.
3. The names: a version that only looks like a relock is its own source while the key is off.
4. What a lock made again on other data may change (reopen.held), on records shaped as kit/shotcheck.py writes
   them: what the data moves follows; the optics, the shutter and a camera that rides nothing are held.
5. K10: the data lane's own hold on a choice that a round replaced (lanework/simlane.py Sim.reopened, read wherever
   the chosen data is used), on the function alone. The key off: the choice as stage 2 made it passes; one with a
   history, or a version, stops the scene with the key's sentence. The key on: the same choices come to the lane's
   NEXT hold (a history that is not whole; a version no kept round made), and a whole one passes. The whole scene
   of this rule is `offgone` of reopen_rules.py.
Section 1 holds too that a scene without the keys has NO entry of the stage in its delivery record (no key
`reopen*` beside the lacks, none among them) and none of the stage's sentences in its log."""
import copy

from _revise import root, rj
import json as _js

from _reopen import ITEM, UPHELD, scenes, ended, journal, st, ledger, going, farm, round_tasks, untouched, clock

import c2vtree  # noqa: E402,F401
import reopen  # noqa: E402

base = root('reopen_off')
TODAY = 'the data is fixed since stage 2'            # sched.MOTION_LEFT
PLAIN_SRC = base / 'delivered_plain'                 # a CONSTRUCTED source of a continued scene: the one file a start reads of it before it refuses
(PLAIN_SRC / 'hand').mkdir(parents=True)
(PLAIN_SRC / 'hand' / 'contracts.json').write_text(_js.dumps(dict(shots=[])))      # (no block `data`: its motion did not come from a simulation)
got = scenes(dict(absent=(base / 'absent', {}), zero=(base / 'zero', dict(config=dict(reopen_rounds=0, reopen_report=False))),
                  # a tree with the label check (here: the stand-in of that module, put in place by the scene's plug), rounds on, the check not acting
                  refusal=(base / 'refusal', dict(config=dict(reopen_rounds=1, closure_label='off'), more=dict(LABEL=_js.dumps(UPHELD)))),
                  # rounds in a scene that continues a delivered one (`adopt`): `data` not true, and `data` true
                  adoptplain=(base / 'adoptplain', dict(config=dict(reopen_rounds=1, data=False, adopt=str(PLAIN_SRC)))),
                  adoptdata=(base / 'adoptdata', dict(config=dict(reopen_rounds=1, adopt=str(PLAIN_SRC))))))
rc, out = got['refusal']
assert rc != 0 and 'reopen_rounds needs closure_label "act"' in out and 'author\'s word' in out, out[-3000:]
assert journal(base / 'refusal') == {} and not (base / 'refusal' / 'stage' / '1-lead.json').exists() and not (base / 'refusal' / 'reopen').exists(), 'a session before the refusal'
print('refusal: a scene with reopen_rounds 1 in a tree that has the label check, the check not acting: refused at its start, no session (%s)'
      % next(ln for ln in out.splitlines() if 'closure_label "act"' in ln)[-300:], flush=True)


def no_start(n):
    """A scene that did not start: no task was handed out, no stage has a record, nothing of the reopen stage exists."""
    run = base / n
    assert journal(run) == {} and not list((run / 'stage').glob('*.json')) and not (run / 'reopen').exists(), (
        n, 'a session, a stage or a record of the reopen stage in a scene that was to be refused at its start', sorted(journal(run)), sorted(p.name for p in (run / 'stage').glob('*')))
    return run


# adoptplain: reopen.validate's own sentence (the scene WAITS: an invalid config); nothing of the pair is said by the data lane
rc, out = got['adoptplain']
run = no_start('adoptplain')
mark = rj(run / 'blocked.json')
PAIR_PLAIN = 'invalid config: reopen_rounds reopens the data of a team scene whose motion comes from data ("data": true) in this version'
assert rc != 0 and mark and not (run / 'failed.flag').exists(), ('adoptplain: a scene with reopen_rounds and adopt, data not true, did not wait at its start', rc, out[-3000:])
assert PAIR_PLAIN in mark['reason'], ('adoptplain: the start was refused by another sentence than the first condition of reopen.validate', mark['reason'])
# adoptdata: the data lane ends the start first (a FAILED start: failed.flag, no marker), and reopen.validate is never reached
rc, out = got['adoptdata']
run = no_start('adoptdata')
LANE = 'not for a scene that continues or revises a delivered one ("adopt")'
flag = (run / 'failed.flag').read_text() if (run / 'failed.flag').exists() else None
assert rc != 0 and flag and not (run / 'blocked.json').exists(), ('adoptdata: a scene with reopen_rounds, adopt and data did not fail at its start', rc, rj(run / 'blocked.json'), out[-3000:])
assert LANE in flag and 'reopen_rounds' not in flag, ('adoptdata: the start was ended by another sentence than the data lane\'s', flag)
print('adopt: a scene that continues a delivered one never starts with reopen_rounds. data not true: it waits on reopen.validate (%s). data true: the data lane ends '
      'the start first (%s)' % (mark['reason'][:70], flag[:90]), flush=True)
seen = {}
for n in ('absent', 'zero'):
    run = base / n
    ended(run, *got[n])
    untouched(run)
    t = journal(run)
    assert not (run / 'reopen').exists() and not (run / 'stage/5-reopen.json').exists() and not (run / 'stage/.5-reopen.start').exists(), n
    assert round_tasks(t) == [] and not [x for x in t if 'reopen' in x], n
    it = ledger(run)[ITEM]
    assert it['state'] == 'left' and it['by'] == 'sched' and it['why'] == TODAY + ': no later session may move what the data moves', it
    assert not [k for k in it if k in ('reach', 'reach_by', 'label', 'reopen', 'evidence', 'closing', 'open_reason', 'upstream')], sorted(it)
    assert farm(run) == going(run) and 'upstream' not in rj(run / 'film/delivery.json').get('lacks', {})
    told = rj(run / 'film/delivery.json')
    assert not [k for k in list(told) + list(told.get('lacks', {})) if 'reopen' in k], (n, 'a scene without the keys has an entry of the reopen stage in its delivery record', sorted(told))
    log = (run / 'sched.log').read_text()
    # (the folder of this test has the word in its name, and the first line of the log prints the config)
    said = [ln for ln in log.replace(str(base), '').splitlines() if 'reopen' in ln and 'scheduler starts; config' not in ln]
    assert n == 'zero' or 'reopen' not in log.replace(str(base), ''), 'a scene without the keys has the word in its log'
    assert not said and 'left: ' + TODAY in log, said[:3]
    assert not [f for f in st(run, '5-fix')['shots'].values() if 'reopen' in f] and 'reopen' not in st(run, '5-fix')
    seen[n] = dict(tasks=sorted(t), stages=sorted(p.name for p in (run / 'stage').glob('*.json')), item=sorted(it),
                   delivery=sorted(rj(run / 'film/delivery.json').get('lacks', {})), told=sorted(told), farm=farm(run))
assert seen['absent'] == seen['zero'], {k: (seen['absent'][k], seen['zero'][k]) for k in seen['absent'] if seen['absent'][k] != seen['zero'][k]}
print('stages of the scene in seconds:', clock(base / 'absent'), flush=True)
# adoptfrom: the source is a DELIVERED scene whose motion comes from data (`absent`, just ended: the one kind of scene a round can reopen). The data
# lane ends the start at the source's contract, whatever `data` says in the new scene's config
rc, out = scenes(dict(adoptfrom=(base / 'adoptfrom', dict(config=dict(reopen_rounds=1, data=False, adopt=str(base / 'absent'))))))['adoptfrom']
run = no_start('adoptfrom')
flag = (run / 'failed.flag').read_text() if (run / 'failed.flag').exists() else None
assert rc != 0 and flag and not (run / 'blocked.json').exists(), ('adoptfrom: a scene that continues a delivered scene led by data did not fail at its start', rc, rj(run / 'blocked.json'), out[-3000:])
assert 'is a scene whose motion comes from data' in flag and 'continuing or revising such a scene is not in this version' in flag and str(base / 'absent') in flag, (
    'adoptfrom: the start was ended by another sentence than the data lane\'s word on the source', flag)
print('adopt: ... and a delivered scene whose motion comes from data is not continued at all: the data lane ends the start (%s)' % flag[-150:], flush=True)
print('off: %d tasks, none of a round; the problem is left with today\'s sentence and no reach; the keys at 0 and false are the keys absent' % len(seen['absent']['tasks']), flush=True)

# ---------------------------------------------------------------- 2. the keys
TEAM = dict(data=True, closure='report', mode='team', **(dict(closure_label='act') if reopen.label_checked() else {}))     # (a tree with the label check: rounds need it to act)


def refused(cfg):
    try:
        reopen.validate(cfg)
    except ValueError as e:
        return str(e)


assert refused(dict(TEAM)) is None and refused(dict(TEAM, reopen_rounds=2, reopen_min=30)) is None and refused(dict(reopen_report=True)) is None
assert refused(dict(TEAM, closure='act', reopen_rounds=1)) is None and refused(dict()) is None
assert 'nonnegative integer' in refused(dict(TEAM, reopen_rounds=-1)) and 'nonnegative integer' in refused(dict(TEAM, reopen_rounds=True))
said = refused(dict(TEAM, reopen_rounds=False))     # false is not "off": a number is asked, and the sentence says how the rounds are switched off
assert 'nonnegative integer' in said and 'write 0 or leave the key out' in said and 'False' in said, said
assert 'minutes above 0' in refused(dict(TEAM, reopen_rounds=1, reopen_min=0)) and 'true or false' in refused(dict(TEAM, reopen_report=1))
assert '"data": true' in refused(dict(closure='report', reopen_rounds=1)) and '"data": true' in refused(dict(TEAM, mode='solo', reopen_rounds=1))
assert 'ledger' in refused(dict(data=True, reopen_rounds=1)) and 'ledger' in refused(dict(TEAM, closure='off', reopen_rounds=1))
for key in ('motion_review', 'owner_rounds', 'compose'):
    assert key in refused(dict(TEAM, reopen_rounds=1, **{key: 1})), key
    assert refused(dict(TEAM, reopen_report=True, **{key: 1})) is None, key
# rounds in a scene that continues a delivered one (`adopt`): reopen.validate alone refuses the pair whatever `data` says. Without `data` by its
# first condition; with it by the second, because the ledger is off in every continued scene (closure.mode). No sentence names `adopt`
AD = '/a/delivered/run'
assert '"data": true' in refused(dict(closure='report', mode='team', reopen_rounds=1, adopt=AD)), refused(dict(closure='report', mode='team', reopen_rounds=1, adopt=AD))
for more in ({}, dict(closure='act')):
    said = refused(dict(TEAM, reopen_rounds=1, adopt=AD, **more))
    assert said and 'needs the ledger of findings' in said, ('rounds with adopt and data passed reopen.validate, or were refused by another condition', more, said)
assert refused(dict(TEAM, adopt=AD)) is None and refused(dict(TEAM, reopen_report=True, adopt=AD)) is None, 'the rule is about rounds only'
# a key of another package that makes versions of the chosen data too (the look at the motion before the lock): refused together
# with the rounds, naming both keys, where it acts; where it only reports, and without the rounds, it is nothing to this module
both = refused(dict(TEAM, reopen_rounds=1, motion_look='act'))
assert 'reopen_rounds' in both and 'motion_look "act"' in both and 'both make new versions of the chosen data' in both, both
assert refused(dict(TEAM, reopen_rounds=1, motion_look='report')) is None and refused(dict(TEAM, reopen_rounds=1, motion_look='off')) is None
assert refused(dict(TEAM, motion_look='act')) is None and refused(dict(TEAM, reopen_report=True, motion_look='act')) is None
assert reopen.on(dict()) is False and reopen.claim(dict()) == {} and reopen.claim(dict(reopen_report=True)) == dict(reach='data', reach_by='author')
assert 'true or false' in refused(dict(TEAM, reopen_rounds=1, reopen_ask=1)) and refused(dict(TEAM, reopen_rounds=1, reopen_ask=False)) is None
assert reopen.asks(dict(reopen_rounds=1)) and not reopen.asks(dict(reopen_rounds=1, reopen_ask=False)) and not reopen.asks(dict(reopen_ask=True))
# a tree that has the check of a fix author's label: no rounds unless the check acts (a round changes the data and is not ordered on
# the author's word alone); a tree without the check has nothing to require, and says STAND-IN in every record of a round
import sys as _sys
import types as _types
_had = _sys.modules.get('closing')
PLAIN = {k: v for k, v in TEAM.items() if k != 'closure_label'}
_sys.modules['closing'] = _types.SimpleNamespace(wants=lambda cfg, key: (cfg or {}).get(key, 'off') in ('report', 'act'))
try:
    assert reopen.label_checked() and refused(dict(PLAIN, reopen_rounds=1, closure_label='act')) is None
    for value in (None, 'off', 'report'):
        said = refused(dict(PLAIN, reopen_rounds=1, **({} if value is None else dict(closure_label=value))))
        assert said and 'closure_label "act"' in said and 'author\'s word' in said, (value, said)
    assert refused(dict(PLAIN, reopen_report=True)) is None and refused(dict(PLAIN)) is None, 'the rule is about rounds only'
    _sys.modules['closing'] = _types.SimpleNamespace()
    assert not reopen.label_checked() and refused(dict(PLAIN, reopen_rounds=1)) is None
finally:
    if _had is None:
        del _sys.modules['closing']
    else:
        _sys.modules['closing'] = _had
print('the keys: rounds only for a team scene led by data with a ledger; refused beside motion_review, owner_rounds and compose; never in a scene that continues a '
      'delivered one (adopt), by the data or the ledger condition', flush=True)

# ---------------------------------------------------------------- 3. the names
assert reopen.source('S1fixre1', dict()) == 'S1fixre1' and reopen.source('S1fixre1', dict(reopen_rounds=1)) == 'S1fix'
assert reopen.source('S1are1re2', dict(reopen_rounds=2)) == 'S1a' and reopen.source('S1fix', dict(reopen_rounds=1)) == 'S1fix' and reopen.source('S1more', dict(reopen_rounds=1)) == 'S1more'
# whose modules a lock that was made again is built from: those of the version it replaces, unless the author who was asked again in
# that round handed in changed ones (the round's own record of the answer, never the session's folder alone)
import json as _json
import tempfile as _tempfile
from pathlib import Path as _Path
with _tempfile.TemporaryDirectory() as _tmp:
    _run, ON1 = _Path(_tmp), dict(reopen_rounds=2)
    (_run / 'reopen' / 'asked').mkdir(parents=True)
    # a name of the form <name>re<k> is a lock a round made again only where round k of this run began and <name> is a lock of the run
    # (reopen.relocked): a version of a shot that merely has such a name is read by its own name
    assert reopen.writer('S1fixre1', ON1, _run, 'S1') == 'S1fixre1' and not reopen.relocked(_run, 'S1fix', 1), 'no round began in this run'
    (_run / 'reopen' / 'r1').mkdir()
    assert reopen.writer('S1fixre1', ON1, _run, 'S1') == 'S1fixre1' and not reopen.relocked(_run, 'S1fix', 1), 'S1fix is no lock of this run'
    for _name in ('S1fix', 'S1fixre1', 'S1c'):
        (_run / 's' / ('lock_' + _name)).mkdir(parents=True)
    assert reopen.relocked(_run, 'S1fix', 1) and not reopen.relocked(_run, 'S1fix', 2) and not reopen.relocked(_run, 'S1more', 1)
    (_run / 'reopen' / 'r2').mkdir()
    assert reopen.writer('S1fixre1', ON1, _run, 'S1') == 'S1fix' and reopen.writer('S1fixre1', dict(), _run, 'S1') == 'S1fixre1' and reopen.writer('S1c', ON1, _run, 'S1') == 'S1c'
    (_run / 'reopen' / 'asked' / 'reask1_S1.json').write_text(_json.dumps(dict(result=dict(task='reask1_S1', of='S1fix', answer='nothing depends'))))
    assert reopen.writer('S1fixre1', ON1, _run, 'S1') == 'S1fix', 'an author who changed nothing is not the writer'
    (_run / 'reopen' / 'asked' / 'reask1_S1.json').write_text(_json.dumps(dict(result=dict(task='reask1_S1', of='S1fix', answer='changed', modules=['shot_s1.py']))))
    assert reopen.writer('S1fixre1', ON1, _run, 'S1') == 'reask1_S1' and reopen.writer('S1fixre1re2', ON1, _run, 'S1') == 'reask1_S1'
    assert reopen.writer('S1fixre1', ON1, _run, 'S2') == 'S1fix' and reopen.writer('S1fixre2', ON1, _run, 'S1') == 'S1fix', 'another shot, another round'
    assert reopen.writer('S1cre1', ON1, _run, 'S1') == 'S1c', 'the answer was about another version'
    (_run / 'reopen' / 'asked' / 'reask2_S1.json').write_text(_json.dumps(dict(result=dict(task='reask2_S1', of='S1fixre1', answer='changed'))))
    assert reopen.writer('S1fixre1re2', ON1, _run, 'S1') == 'reask2_S1'
    a, b = _run / 'a', _run / 'b'
    for d, text in ((a, 'x = 1\ny = 2\n'), (b, 'x = 1\ny = 3\n')):
        (d / 'data').mkdir(parents=True)
        (d / 'simulate.py').write_text(text)
        (d / 'data' / 'only.txt').write_text('same\n')
    (b / 'data' / 'new.txt').write_text('n\n')
    told = '\n'.join(reopen.difference(a, b, ['simulate.py', 'data/new.txt', 'data/gone.txt']))
    assert '-y = 2' in told and '+y = 3' in told and '`data/new.txt`: new in this version' in told and '`data/gone.txt`: no longer there' in told, told
    try:
        import numpy as _np
        _np.savez(a / 'data' / 'channels.npz', bob=_np.zeros((8, 3)), arm=_np.ones(4))
        z = _np.zeros((8, 3))
        z[5:7, 1] = 0.25
        _np.savez(b / 'data' / 'channels.npz', bob=z, arm=_np.ones(4))
        told = reopen.difference(a, b, ['data/channels.npz'])
        assert told == ['- `data/channels.npz`, `bob`: differs in rows 5 to 6 of 8 (first axis); most at row 5, by 0.25'], told
    except ImportError:
        print('no numpy here: the numbers of a changed file of arrays were not tested')
print('the writer of a lock made again: the version before, or the author asked again who changed the module; what changed is told in words', flush=True)

# ---------------------------------------------------------------- 4. what follows the data and what is held
row = lambda f, at: dict(frame=f, location=at, lens=17.35, projection=['PANO', 'FISHEYE_LENS_POLYNOMIAL', 2.1216659545898438, 'AUTO', 36.0, 24.0],
                         readout=['TOP', 0.5366], equivalent_mm=17.35, in_zone=True, subject_ndc=[0.48, 0.6, 0.88])
CHECK = dict(shot='S1', size='medium', shutter=dict(now=dict(on=True, shutter=0.49204, position='CENTER'), notes=dict(objects=6377, steps_max=4)),
             dof=dict(use=True, fstop=14.29, focus=0.72), camera_kind=dict(want='action', kind='action', ok=True, lens=dict(bend='equidistant', lens_mm=17.35, type='PANO'),
                                                                      roll=dict(on=True, readout_ms=9.5), shutter=dict(motion_steps=3, shutter=0.49204), exposure_stops=[0.312, 0.438]),
             camera_path=[row(1, [0.195, -0.967, 1.365]), row(120, [0.201, -0.960, 1.365])], camera_travel_m=0.01,
             data=dict(channels=dict(j1=dict(to='RIG_j1', steps_needed=1, steps=1, ok=True), mount=dict(to='RIG_mount', steps_needed=2, steps=2, ok=True)),
                       rides=[dict(object='CAM_S1', on='mount', ok=True, off_m=0.0)], shutter=dict(on=True, shutter=0.49204)))
lock = lambda check, frames=240: dict(check=check, frames=frames)


def other(**edit):
    c = copy.deepcopy(CHECK)
    for path, value in edit.items():
        d, keys = c, path.split('__')
        for k in keys[:-1]:
            d = d[int(k)] if isinstance(d, list) else d[k]
        d[int(keys[-1]) if isinstance(d, list) else keys[-1]] = value
    return c


assert reopen.follows(CHECK) == {'RIG_j1', 'RIG_mount', 'CAM_S1'} and reopen.held(lock(CHECK), lock(copy.deepcopy(CHECK))) == []
# what the data moves follows it: the steps of what hangs on a channel, the place and the travel of a camera that rides one, the exposure the kit derives
follow = other(data__channels__mount__steps=4, data__channels__mount__steps_needed=4, shutter__notes__steps_max=7, camera_kind__shutter__motion_steps=5,
               camera_path__1__location=[0.2010004, -0.9600051, 1.3650001], camera_travel_m=0.012, camera_kind__exposure_stops=[0.3, 0.45], dof__focus=0.74)
assert reopen.held(lock(CHECK), lock(follow)) == [], reopen.held(lock(CHECK), lock(follow))
# what the shot holds: each of these alone refuses the new lock, with the value in the sentence
for what, edit in (('the shutter', dict(shutter__now__shutter=0.25)), ('the aperture', dict(dof__fstop=2.8)), ('the kind of the camera', dict(camera_kind__lens__lens_mm=24.0)),
                   ('the kind of the camera', dict(camera_kind__roll__on=False)), ('the camera\'s lens at frame 120', dict(camera_path__1__lens=18.0)),
                   ('the camera\'s projection at frame 1', dict(camera_path__0__projection=['PERSP'])), ('the size', dict(size='wide')),
                   ('the frames the camera is reported at', dict(camera_path__1__frame=121))):
    said = reopen.held(lock(CHECK), lock(other(**edit)))
    assert said and said[0].startswith(what + ' is '), (what, said)
assert reopen.held(lock(CHECK), lock(copy.deepcopy(CHECK), frames=239))[0].startswith('the length of the shot is 239, was 240')
# a camera that rides nothing is held where it is; one whose ride was not found in its place is not taken as riding
free = other(data__rides=[])
moved = copy.deepcopy(free)
moved['camera_path'][1]['location'] = [0.2010004, -0.9600051, 1.3650001]
assert reopen.held(lock(free), lock(moved)) == ['the camera\'s location at frame 120 (it rides no channel) is [0.2010004, -0.9600051, 1.3650001], was [0.201, -0.96, 1.365]']
off = other(data__rides=[dict(object='CAM_S1', on='mount', ok=False)], camera_path__1__location=[0.3, -0.9, 1.3])
assert reopen.held(lock(CHECK), lock(off)) and 'CAM_S1' not in reopen.follows(off)
assert reopen.held(dict(check={}, frames=12), dict(check={}, frames=12)) == [], 'a report without these values gives nothing to compare'
# what an item's cure needs, for the record of the refusal: its own word, else the owner stage's last route
assert reopen.reach_of(dict(reach='data')) == 'data' and reopen.reach_of(dict(reach='shot', owner='simulation', provisional=False)) is None
assert [reopen.reach_of(dict(owner=o, provisional=False)) for o in ('simulation', 'shared', 'plan', 'package:BB', 'shot')] == ['data', 'set', 'plan', 'set', None]
assert reopen.reach_of(dict(owner='plan', provisional=True)) is None and reopen.reach_of(dict(owner='plan')) is None and reopen.reach_of(dict()) is None
# what the round makes of the answer of the label check (checks/closing.py), in that module's form: needs are ids, reach their kinds
ROW = lambda **kw: {'x': dict(verdict='upheld', why='w', seat='label_S1', **kw)}
lab = lambda res, cfg=None, it=None: reopen.label(res, 'x', cfg, it)
assert lab(ROW(needs=['data#ch:bob'], reach='data'))['order'] is True and lab(ROW(needs=['data#ch:bob'], reach='data'))['levels'] == ['data']
assert lab(ROW(needs=['plan#lens_mm'], reach='plan')) ['order'] is False and lab(ROW(needs=['plan#lens_mm'], reach='plan'))['level'] == 'plan', 'a cure in the plan was ordered as a data round'
assert lab(ROW(needs=['plan#frames']))['level'] == 'plan' and lab(ROW(needs=['plan#frames']))['order'] is False, 'without the kinds the ids are read'
two = lab(ROW(needs=['data#ch:bob', 'set:BB'], reach=['data', 'set']))
assert two['order'] is False and two['levels'] == ['data', 'set'] and two['level'] == 'data', two
none = lab(ROW(needs=[], reach=None))
assert none['order'] is False and none['levels'] == [], ('an upheld label that names no level was ordered', none)
assert lab(ROW(needs=['shot:S1#place'], reach='shot'))['order'] is False
no = lab({'x': dict(verdict='refused', why='w', needs=[])})
assert no['order'] is False and no['level'] == 'shot' and no['standin'] is False
# no answer for the item: a stand-in only where no check exists or the check is off; never an order on an unchecked word when it is on
# (whether it is on is the other module's to say, for its own key: closing.wants; a tree without the module gets one here)
import sys
import types
try:
    import closing  # noqa: F401
except ImportError:
    sys.modules['closing'] = types.ModuleType('closing')
    sys.modules['closing'].wants = lambda cfg, key: (cfg or {}).get(key, 'off') in ('report', 'act')
# what the start of a run says of its keys (reopen.limits, lines for the log, no refusal): nothing without reopen_rounds; with the label
# key acting and the verify key not, one line that says what the loop then lacks
ALONE = 'The loop is whole only with both keys'
assert reopen.limits(dict(closure_label='act')) == [] and reopen.limits(dict(closure_label='act', closure='act', reopen_rounds=0)) == [], 'a run without rounds says something of them'
for cfg, n in ((dict(closure_label='act'), 1), (dict(closure_label='act', closure_verify='report'), 1), (dict(closure_label='act', closure_verify='off'), 1),
               (dict(closure_label='act', closure_verify='act'), 0), (dict(closure_label='report'), 0), (dict(), 0), (dict(closure_verify='act'), 0)):
    said = reopen.limits(dict(cfg, reopen_rounds=1, closure='act'))
    assert len(said) == n and all(ALONE in x and 'closure_label "act"' in x and 'closure_verify "act"' in x for x in said), (cfg, said)
assert len(reopen.limits(dict(reopen_rounds=1, closure_label='act'))) == 2, 'the two lines are said side by side (no closure "act", the label key alone)'
print('limits: with closure_label "act" and without closure_verify "act" the start of a run with rounds says so in one line of the log, and refuses nothing', flush=True)
a, b, c = lab(None), lab({}), lab({}, dict(closure_label='act'))
assert a['order'] and a['standin'] and 'has no check' in a['why'] and b['order'] and b['standin'] and 'is off (closure_label)' in b['why'], (a, b)
assert c['order'] is False and c['standin'] is False and c['verdict'] == 'unchecked' and 'is on (closure_label)' in c['why'], c
assert lab({}, dict(closure_label='report'))['order'] is False and lab({}, dict(closure_label='off'))['standin'] is True
assert lab(None, dict(closure_label='act'))['standin'] is True, 'a tree without the module cannot have checked'
# an item that a check raised with its reach (no author's label): never a stand-in, no label asked; ordered only where the tree can
# make that check again on a trial version, with or without a shot; the level is the item's own
import proofrun
RAISED = dict(id='x', source='proof', shot='S1', state='left', reach='data', reach_by='proof', needs=['data#ch:bob'],
              verify_by=dict(rule='proof', phase='data', test='energy'), open_reason={'class': 'upstream_not_offered'})
assert reopen.raised(RAISED) and not reopen.raised(dict(RAISED, state='open')) and not reopen.raised(dict(RAISED, reach_by='author')) \
    and not reopen.raised(dict(RAISED, open_reason={'class': 'still'})) and not reopen.raised(dict(RAISED, reach_by='label check'))
had = getattr(proofrun, 'again', None)
if had is None:
    late = lab({}, dict(closure_label='act'), RAISED)
    assert late['verdict'] == 'unlabelled' and late['standin'] is False and late['order'] is False and late['raised_by'] == 'proof' and late['needs'] == ['data#ch:bob'], late
    assert 'proof data energy' in late['why'] and 'kept unverified: no round is ordered for it' in late['why'], late
    proofrun.again = lambda *a: {}
try:
    for it in (RAISED, dict(RAISED, shot=None), dict(RAISED, source='render'), dict(RAISED, verify_by=None)):
        late = lab(None, None, it)
        assert late['verdict'] == 'unlabelled' and late['order'] is True and late['standin'] is False and late['level'] == 'data', late
    assert lab(None, None, dict(RAISED, reach='set'))['level'] == 'set'
    assert reopen.rechecks(dict(RAISED, verify_by=dict(rule='seat'))) is None and reopen.rechecks(dict(source='review')) is None
    assert all(lab(None, None, it)['verify'] == 'check' for it in (RAISED, dict(RAISED, verify_by=None)))
finally:
    if had is None:
        del proofrun.again
# a finding a look raised with its reach (the look at the motion before the lock): the FIELD reach_by decides, not the source; no
# rule shows its cure, so the seats are asked of the new lock, as for a finding of a review; without a shot nothing can be shown
LOOKED = dict(id='y', source='look', shot='S1', state='open', reach='data', reach_by='look', open_reason={'class': 'upstream_not_offered'})
for res, cfg in ((None, None), ({}, None), ({}, dict(closure_label='act')), ({'y': dict(verdict='refused', why='w')}, dict(closure_label='act'))):
    seen = lab_y = reopen.label(res, 'y', cfg, LOOKED)
    assert seen['verdict'] == 'unlabelled' and seen['order'] is True and seen['standin'] is False and seen['verify'] == 'seats' and seen['raised_by'] == 'look', (res, cfg, seen)
assert reopen.label({}, 'y', None, dict(LOOKED, source='review'))['verify'] == 'seats', 'the source was read where the field decides'
none = reopen.label(None, 'y', None, dict(LOOKED, shot=None))
assert none['order'] is False and none['standin'] is False and 'no shot whose picture a seat could be shown' in none['why'], none
assert reopen.label(None, 'y', None, dict(LOOKED, reach_by='author'))['standin'] is True, 'with the author\'s word behind it the label is asked about'
print('the label: the level comes from the kinds the check names; a cure in the plan, in two lanes or in no named level is not ordered; an unchecked word is '
      'never ordered while the check is on', flush=True)
print('what follows the data (steps, the place of what rides or is bound) is not held to the lock before; the optics, the shutter, the aperture, '
      'the kind, the size, the length and a free camera are', flush=True)

# ---------------------------------------------------------------- 5. K10: the data lane's hold, on the function alone
import lib      # noqa: E402
import simlane  # noqa: E402
OFF = 'reopen_rounds was switched off after the data of this scene was reopened'
NOT_WHOLE = 'the history of the data of this scene is not whole (RUN/data/choice.json: version %r, %d earlier)'
NOT_MADE = 'the version of the data in use (RUN/data/choice.json, version %d) is not the one a kept reopen round made (%s)'


class Refused(Exception):
    """What the scheduler gives the lane to stop a scene with (sched.py Refused): the stand-in of this section can raise it."""


def hold(sim, choice):
    """What the lane's hold does with one choice: ('passes', what it returns) or (the class of what it raises, its sentence)."""
    try:
        return 'passes', sim.reopened(choice)
    except Exception as e:                           # (every way out is read: a row says which one it holds)
        return type(e).__name__, str(e)


with _tempfile.TemporaryDirectory() as _tmp:
    _run = _Path(_tmp)
    chose = dict(pin={k: 'a' * 64 for k in simlane.PINNED}, motion=None)      # (a pin names the files every version has)
    replaced = (dict(chose, version=2, history=[dict(chose, version=1)]), dict(chose, version=2), dict(chose, history=[dict(chose, version=1)]))
    off = simlane.Sim(dict(CFG=dict(data=True), RUN=_run, Refused=Refused))
    assert hold(off, chose) == ('passes', chose) and off.reopened(chose) is chose, 'the choice as stage 2 made it did not pass in a scene without the key'
    for choice in replaced:
        # THE ROW OF K10: the key's own sentence, by the key's own way out (a question that changed), and not the lane's next hold
        assert hold(off, choice) == ('QuestionChanged', OFF), ('K10: a choice that a round replaced, in a scene without the key, was not stopped by the key\'s sentence',
                                                              sorted(choice), hold(off, choice))
        assert isinstance(lib.QuestionChanged(OFF), Exception) and not issubclass(Refused, lib.QuestionChanged)
    # the key on: the same three choices come to the lane's NEXT hold, each with its own sentence (none of them is a history a kept round left)
    on = simlane.Sim(dict(CFG=dict(data=True, reopen_rounds=1), RUN=_run, Refused=Refused))
    assert hold(on, chose) == ('passes', chose)
    want = (NOT_MADE % (2, None), NOT_WHOLE % (2, 0), NOT_WHOLE % (None, 1))
    for choice, sentence in zip(replaced, want):
        assert hold(on, choice) == ('Refused', sentence), ('the next hold of the lane did not say its sentence', sorted(choice), hold(on, choice))
    # ... and a whole history, whose last entry names the record of a kept round that made the version in use, passes: the choice of stage 2 is returned
    (_run / 'reopen' / 'r1').mkdir(parents=True)
    pin2 = {k: 'b' * 64 for k in simlane.PINNED}
    new = dict(pin=pin2, motion=None, version=2, history=[dict(chose, version=1, replaced_by='reopen/r1/round.json')])
    (_run / 'reopen' / 'r1' / 'round.json').write_text(_json.dumps(dict(result=dict(kept=True, to=dict(version=2, pin=pin2)))))
    assert hold(on, new) == ('passes', new['history'][0]), hold(on, new)
    (_run / 'reopen' / 'r1' / 'round.json').write_text(_json.dumps(dict(result=dict(kept=False, to=dict(version=2, pin=pin2)))))
    assert hold(on, new) == ('Refused', NOT_MADE % (2, 'reopen/r1/round.json')), hold(on, new)
    assert hold(off, new) == ('QuestionChanged', OFF), hold(off, new)
print('K10 (in process): the choice as stage 2 made it passes; one with a history or a version, in a scene without the key: "%s"; with the key, the lane\'s next hold: "%s"'
      % (OFF, want[1]), flush=True)
print('reopen_off ok')
