# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A save that "ends well" on an incomplete set, and a scene in which every check is made (`checks_record`).

B  Without either key (the default): four save tasks, none with a GPU, and no task says that it renders nothing.
K  `compose_save_no_device` alone and nothing lost: no line; the save tasks say that they render nothing, and no
   other task does.
P  The scene's code asks for a device inside a package: in a task without a GPU kit/build.py keeps the package's
   stand-ins and goes on, the set is saved, the task ends with rc 0, and the composition check measures a set that
   is not the one the tasks with a GPU build. Without the key that is one kit warning at most. With `checks_record`
   the version's record says what its verdict does not cover (`not_covered`), the ledger holds one item of kind
   "not checked" for it, the lock's record carries the versions of its line that were measured so, and the delivery
   record names it. Nothing else of the verdict changes: `complete` and `fatal` are as they were.
H  Both keys on and nothing lost: no item, no row, no line; the save tasks say that they render nothing."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from _revise import tree, here, rj

BASE = dict(compose=True, plan_review='off', pilots='off', farm_frames=None, dp=1, shot_cands=2, surface=0, motion=0)
DROP = dict(drop=dict(compose_save_builders_S1=['AA'], compose_save_integration_S1=['AA']))
root = Path(tempfile.mkdtemp(prefix='notmade_partial-'))


def scene(name, config, want):
    run = root / name
    env = dict(os.environ, CASE='healthy', CONFIG=json.dumps(config), PLUG=str(here / '_notmade_plug.py'), NOTMADE=json.dumps(want))
    env.pop('KILL', None)
    p = subprocess.run([sys.executable, '-Bu', str(here / '_scene.py'), str(tree), str(run)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, timeout=420)
    assert p.returncode == 0 and (run / 'stop.flag').exists() and not (run / 'failed.flag').exists(), 'the scene %s: exit %s\n%s' % (name, p.returncode, p.stdout[-5000:])
    return run, {x['id']: x for x in rj(run / 'findings.json')['items']}, (run / 'sched.log').read_text()


def lacks(run):
    return (rj(run / 'film/delivery.json') or {}).get('lacks') or {}


def record(run, tag, sid='S1'):
    return rj(run / 'compose' / ('sets' if tag in ('integration', 'look', 'cams') else 'shots') / tag / (sid + '.json'))


# ---------------------------------------------------------------- B: without the key
run, _, log = scene('off', BASE, {})
saves = sorted((run / 'tasks').glob('compose_save_*.json'))
assert len(saves) == 4 and all(rj(p)['ngpu'] == 0 for p in saves), saves
assert all('C2V_NO_RENDER' not in rj(p)['cmd'] for p in (run / 'tasks').glob('*.json') if 'cmd' in rj(p)) and 'composition save' not in log
print('Without the key: four save tasks, and no task says that it renders nothing.')

# ---------------------------------------------------------------- K: the one key, nothing lost
run, _, log = scene('key', dict(BASE, compose_save_no_device=True), {})
assert 'composition save' not in log
saves = sorted((run / 'tasks').glob('compose_save_*.json'))
assert len(saves) == 4 and all(' C2V_NO_RENDER=1 blender -b ' in rj(p)['cmd'] and rj(p)['ngpu'] == 0 for p in saves), saves
assert all('C2V_NO_RENDER' not in rj(p)['cmd'] for p in (run / 'tasks').glob('*.json') if not p.name.startswith('compose_save_') and 'cmd' in rj(p))
for sid in ('S1', 'S2'):
    for tag in ('integration', 'look', 'round2'):
        r = record(run, tag, sid)
        assert r['complete'] and 'not_made' not in r and 'not_covered' not in r and 'partial' not in r, (sid, tag, r)
print('The key on and nothing lost: no line; the save tasks say that they render nothing, and no other task does.')

# ---------------------------------------------------------------- P: measured on an incomplete set
run, items, log = scene('partial', dict(BASE, checks_record=True), DROP)
for t in DROP['drop']:
    assert rj(run / 'q/done' / (t + '.json'))['rc'] == 0 and 'rejecting evidence ' + t not in log, t      # nothing was rejected: the task "ended well"
made = {k: x for k, x in items.items() if x.get('kind') == 'not checked'}
it, = made.values()
assert it['id'] == 'compose:S1:not_made_composition_of_integration' and it['state'] == 'left' and it['open_reason']['class'] == 'unverified', it
assert it['task'] == 'compose_save_integration_S1' and it['covers'] == ['package AA', 'package AA'] and it['version'] == 'integration', it
for word in ('the set measured as version integration lacks package AA', 'the saved assembly that version integration is compared with lacks package AA',
             'the task compose_save_integration_S1, which has no GPU', 'the task compose_save_builders_S1, which has no GPU',
             'RuntimeError: no CUDA device found', 'not the set of the film', 'compose_save_no_device'):
    assert word in it['why'], (word, it['why'])
assert 's/compose_save_integration_S1/work/out/preview/build_report.json' in it['evidence'], it
integ = record(run, 'integration')
assert [(r['layer'], r['task']) for r in integ['not_covered']] == [('package AA', 'compose_save_integration_S1'), ('package AA', 'compose_save_builders_S1')], integ
assert integ['partial'] == ['integration'] and integ['complete'] and integ['fatal'] == [] and integ['shards'], integ      # the rest of the verdict is as it was
stage = rj(run / 'stage/2-build.json')['compose']['S1']
assert stage['not_covered'] == ['package AA'] and stage['complete'], stage
assert "'not_covered': ['package AA']" in log and log.count('NOT MADE:') == 1, log[-3000:]
shots = rj(run / 'stage/4-shots.json')['shots']
valid = [c for c in shots['S1']['candidates'] if c['valid']]
assert valid
for c in valid:
    assert c['compose']['not_covered'] == ['integration'] and record(run, 'lock_' + c['name'])['partial'] == ['integration'], c
assert all('not_covered' not in (c.get('compose') or {}) for c in shots['S2']['candidates']) and 'not_covered' not in record(run, 'integration', 'S2')
row = lacks(run)['checks']
assert row['what'] == '1 check that the scene was asked to make was not made' and row['ids'] == [it['id']] and 'lacks package AA' in row['why'], row
print('A save without a GPU that kept a package on its stand-ins: the version says what its verdict does not cover, one item stands, the locks '
      'of its line carry it, and the delivery record names it.')

# the same play without the key: nothing of it anywhere
off, old, quiet = scene('partial_off', BASE, DROP)
assert not any(x.get('kind') == 'not checked' for x in old.values()) and 'NOT MADE' not in quiet and 'not_covered' not in quiet
assert 'not_covered' not in record(off, 'integration') and 'partial' not in record(off, 'integration') and 'checks' not in lacks(off)
assert sorted(old) == sorted(k for k in items if k not in made), (len(old), len(items))
print('Without the key the same scene says nothing of it, and has the same findings otherwise.')

# ---------------------------------------------------------------- H: nothing lost
run, items, log = scene('healthy', dict(BASE, checks_record=True, compose_save_no_device=True), {})
assert not any(x.get('kind') == 'not checked' for x in items.values()) and 'NOT MADE' not in log and 'not_covered' not in log and 'composition save' not in log
assert 'checks' not in lacks(run)
saves = sorted((run / 'tasks').glob('compose_save_*.json'))
assert len(saves) == 4 and all(' C2V_NO_RENDER=1 blender -b ' in rj(p)['cmd'] and rj(p)['ngpu'] == 0 for p in saves), saves
for sid in ('S1', 'S2'):
    for tag in ('integration', 'look', 'round2'):
        r = record(run, tag, sid)
        assert r['complete'] and 'not_made' not in r and 'not_covered' not in r and 'partial' not in r, (sid, tag, r)
print('Both keys on and nothing lost: no item, no row, no line; the save tasks say that they render nothing.')
print('notmade_partial ok')
