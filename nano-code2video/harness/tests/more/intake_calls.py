# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""`intake` and `advice`: a key written wrongly stops the scene at its start, and the calls of the intake in a scene.

    python intake_calls.py TREE        exit 0 = pass

Two calls of the keys' own checks, then whole stand-in scenes side by side (_scene.py, _intake_calls_plug.py: no
model, no Blender, no GPU). The play is that of intake_scene.py: every version of S1 fails a rule of the lock that
its fix cures. Here each reader of the plan also names one thing a film should change.

1. The value of the key. `intake` and `advice` are on with `true` and off when absent or `false`. Any other value
   ("yes", "true", 1, 0, null, a list) is refused by the key's own check, by the key's name.
2. The start. A scene started with `intake: "yes"`, and one with `advice: "yes"`, stops at its start and waits
   (RUN/blocked.json names the key and its two values): no task was handed out, no stage has a record, no ledger
   and no folder of notes exist. (Not refused, such a scene runs whole with the key off, and nothing says so.)
3. `intake: true` and `fix_min: 0`: no shot gets a fix author. The review of each elected version is stated all the
   same: every statement of the election is an item that stands for the bounds of the run, and its reason says
   that no author was given the review.
4. `intake: true` with `closure: "report"`:
   a. what the readers of the plan said is in the ledger when the fix stage begins: each item says so (`station`);
   b. the rule the fix cured is read again when the fix stage has chosen its versions: the cure is no younger
      than that stage's record (the end of the scene makes both readings again, and finds them made);
   c. the delivery's row `closure` is said again by the intake: the reasons counted, the tiers, the id of every
      item that stands, and how many of them are stated problems that intake took in.
"""
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
here = Path(__file__).resolve().parent
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
import advice  # noqa: E402
import intake  # noqa: E402

root = Path(tempfile.mkdtemp(prefix='intake_calls-'))
SMALL = dict(farm_frames=None, shot_cands=2, surface=0, motion=0, fable=True)      # the quick scene of intake_scene.py
PLAY = dict(rules={'S1': ['time_ok'], 'S1fix': [], 'S2': ['lens_ok']}, unmeasured={'S1': ['dof_ok']}, before=['fj_S1_f1_1'])
NO_AUTHOR = 'the shot got no fix session (fix_min 0): no author was given the review'


def rd(p, default=None):
    try:
        return json.loads(Path(p).read_text())
    except (OSError, ValueError):
        return default


def scene(job):
    name, config = job
    run = root / name
    e = dict(os.environ, CASE='healthy', CONFIG=json.dumps(dict(SMALL, **config)), PLUG=str(here / '_intake_calls_plug.py'), INTAKE_PLAY=json.dumps(PLAY))
    for k in ('KILL', 'INTAKE_LANE', 'PROOF_LANE', 'DATA_CASE'):
        e.pop(k, None)
    p = subprocess.run([sys.executable, '-Bu', str(here / '_scene.py'), str(tree), str(run)], env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, timeout=900)
    return name, (run, p.returncode, p.stdout)


def whole(name):
    """A scene that ran to its end: its folder, its ledger by id, its output."""
    run, rc, out = got[name]
    assert rc == 0 and (run / 'stop.flag').exists() and not (run / 'failed.flag').exists() and not (run / 'blocked.json').exists(), \
        'the scene %s: exit %s\n%s' % (name, rc, out[-5000:])
    return run, {x['id']: x for x in rd(run / 'findings.json')['items']}, out


# ---------------------------------------------------------------- 1. the value of the key
BAD = ('yes', 'true', 'on', 1, 0, None, [True], {})
for mod, key in ((intake, 'intake'), (advice, 'advice')):
    assert mod.on({key: True}) and not mod.on({key: False}) and not mod.on({}) and not mod.on(None), key
    for cfg in (None, {}, {key: True}, {key: False}, {'another_key': 'yes'}):
        assert mod.validate(cfg) is None, (key, cfg)
    for bad in BAD:
        try:
            mod.validate({key: bad})
        except ValueError as e:
            assert str(e) == '%s must be true or false' % key, 'the refusal does not name the key and its two values: %s' % e
        else:
            raise AssertionError('`%s: %s` is not refused by the key\'s own check (the key is then %s, and nothing says so)'
                                 % (key, json.dumps(bad), 'on' if mod.on({key: bad}) else 'off'))
print('1. `intake` and `advice`: true, false and absent pass; %d other values are refused by the key\'s name' % len(BAD), flush=True)

# ---------------------------------------------------------------- the scenes, side by side
JOBS = dict(bad_intake=dict(intake='yes'), bad_advice=dict(advice='yes'), nofix=dict(intake=True, fix_min=0), closed=dict(intake=True, closure='report'))
with ThreadPoolExecutor(len(JOBS)) as pool:
    got = dict(pool.map(scene, list(JOBS.items())))

# ---------------------------------------------------------------- 2. the start
for key in ('intake', 'advice'):
    run, rc, out = got['bad_' + key]
    mark = rd(run / 'blocked.json')
    assert rc != 0 and mark and not (run / 'failed.flag').exists(), \
        'a scene started with `%s: "yes"` is not refused at its start (exit %s, blocked.json: %s): %s' % (key, rc, mark, out[-1500:])
    assert 'invalid config: %s must be true or false' % key in str(mark.get('reason')), ('the scene waits for another reason than the key\'s value', mark)
    assert not list((run / 'tasks').glob('*.json')) and not list((run / 'stage').glob('*.json')) and not (run / 'findings.json').exists() \
        and not (run / 'advice').exists(), 'a task, a stage, a ledger or a folder of notes in a scene that was refused at its start: %s' % sorted(p.name for p in run.iterdir())
print('2. a scene started with `intake: "yes"`, and one with `advice: "yes"`: refused at its start by the key\'s name; no task, no stage, no ledger, no notes', flush=True)

# ---------------------------------------------------------------- 3. no fix author
N, L, out = whole('nofix')
fx = rd(N / 'stage' / '5-fix.json')
assert all(f.get('fixed') is False for f in fx['shots'].values()) and not [p.stem for p in (N / 'tasks').glob('*.json') if p.stem.endswith('fix')], \
    'a fix session in a scene with fix_min 0: %s' % fx['shots']
for sid in sorted(fx['shots']):
    mine = [x for x in L.values() if x['source'] == 'election' and x['shot'] == sid]
    assert mine, 'the review of %s, a shot that gets no fix author, is not stated: the ledger has no item of its election (the sources there: %s)' % (
        sid, sorted({x['source'] for x in L.values()}))
    for x in mine:
        assert x['state'] == 'left' and x['open_reason']['class'] == 'bounds' and NO_AUTHOR in x['why'] and not x.get('handed'), \
            ('a statement of the review of a shot without a fix author does not stand for the bounds of the run, with that reason', x)
    assert L['election:%s:ck_0' % sid]['rank'] == 1 and L['election:%s:ck_0' % sid]['version'] == fx['shots'][sid]['version'], L['election:%s:ck_0' % sid]
assert NO_AUTHOR in L['rule:S1:time_ok']['why'] and L['rule:S1:time_ok']['open_reason']['class'] == 'bounds', L['rule:S1:time_ok']
print('3. fix_min 0: no fix author; the review of each elected version is stated all the same (%d items of the election, each left for the bounds of the run: '
      'no author was given the review)' % len([x for x in L.values() if x['source'] == 'election']), flush=True)

# ---------------------------------------------------------------- 4. the plan's readers, the rules read again, the delivery's row
C, L, out = whole('closed')
fix = rd(C / 'stage' / '5-fix.json')
plan = [x for x in L.values() if x['source'] == 'plan']
cured = L['rule:S1:time_ok']
row = rd(C / 'film' / 'delivery.json')['lacks'].get('closure') or {}
assert plan and all(x.get('intake') is True and x['raised_by'][0].startswith('plan_read_') and 'hold the last shot two seconds longer' in x['text'] for x in plan), \
    ('the readers of the plan named one thing each, and the ledger has no item of it', sorted({x['source'] for x in L.values()}))
assert all((x.get('station') or {}).get('stage') == '5-fix' for x in plan), \
    'what the readers of the plan said was not in the ledger when the fix stage began: it entered at %s' % sorted({str((x.get('station') or {}).get('stage')) for x in plan})
print('4a. the readers of the plan: %d statement(s), each in the ledger since the fix stage began' % len(plan), flush=True)
assert cured['state'] == 'note' and cured.get('after') == 'cured' and cured['closing']['asked_of']['version'] == 'S1fix' and fix['shots']['S1']['version'] == 'S1fix', cured
assert cured['at'] <= fix['_end'], ('the rule the fix cured was not read again when the fix stage had chosen its versions: the cure is %.1f s younger than the record '
                                    'of that stage (it was made when the scene ended)' % (cured['at'] - fix['_end']))
print('4b. the rule the fix cured: read again when the fix stage had chosen its versions (the cure is no younger than that stage\'s record)', flush=True)
left = [x for x in L.values() if x['state'] == 'left']
assert row.get('reasons') and row.get('tiers') and row.get('ids'), \
    'the delivery\'s row `closure` is not said again by the intake: no reasons counted, no tier, no id of an item (the row: %s)' % json.dumps(row)[:400]
assert sorted(row['ids']) == sorted(x['id'] for x in left) and sum(row['reasons'].values()) == len(left) and sum(row['tiers'].values()) == len(left), (row, len(left))
mine = len([x for x in left if x.get('intake')])
assert row['what'] == '%d findings of the checks stay open at the end of the scene: %d of them are stated problems that intake took in' % (len(left), mine) and mine, row['what']
print('4c. the delivery\'s row `closure`: %d items that stand, %d of them stated problems that intake took in; the reasons, the tiers and every id' % (len(left), mine), flush=True)
print('PASS')
