# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The save tasks of the composition check on a whole stand-in scene (config `compose_save_no_device`).

B  Without the key (the default): no task says that it renders nothing.
H  The key on and nothing lost: no line; the save tasks say that they render nothing, and no other task does."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from _revise import tree, here, rj

BASE = dict(compose=True, plan_review='off', pilots='off', farm_frames=None, dp=1, shot_cands=2, surface=0, motion=0)
root = Path(tempfile.mkdtemp(prefix='notmade_partial-'))


def scene(name, config):
    run = root / name
    env = dict(os.environ, CASE='healthy', CONFIG=json.dumps(config), PLUG=str(here / '_compose_plug.py'))
    env.pop('KILL', None)
    p = subprocess.run([sys.executable, '-Bu', str(here / '_scene.py'), str(tree), str(run)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, timeout=420)
    assert p.returncode == 0 and (run / 'stop.flag').exists() and not (run / 'failed.flag').exists(), 'the scene %s: exit %s\n%s' % (name, p.returncode, p.stdout[-5000:])
    return run, (run / 'sched.log').read_text()


def record(run, tag, sid='S1'):
    return rj(run / 'compose' / ('sets' if tag in ('integration', 'look', 'cams') else 'shots') / tag / (sid + '.json'))


# ---------------------------------------------------------------- B: without the key
run, log = scene('off', BASE)
saves = sorted((run / 'tasks').glob('compose_save_*.json'))
assert len(saves) == 4 and all(rj(p)['ngpu'] == 0 for p in saves), saves
assert all('C2V_NO_RENDER' not in rj(p)['cmd'] for p in (run / 'tasks').glob('*.json') if 'cmd' in rj(p)) and 'composition save' not in log
print('Without the key: four save tasks, and no task says that it renders nothing.')

# ---------------------------------------------------------------- H: nothing lost
run, log = scene('healthy', dict(BASE, compose_save_no_device=True))
assert 'composition save' not in log
saves = sorted((run / 'tasks').glob('compose_save_*.json'))
assert len(saves) == 4 and all(' C2V_NO_RENDER=1 blender -b ' in rj(p)['cmd'] and rj(p)['ngpu'] == 0 for p in saves), saves
assert all('C2V_NO_RENDER' not in rj(p)['cmd'] for p in (run / 'tasks').glob('*.json') if not p.name.startswith('compose_save_') and 'cmd' in rj(p))
for sid in ('S1', 'S2'):
    for tag in ('integration', 'look', 'round2'):
        r = record(run, tag, sid)
        assert r['complete'] and 'not_made' not in r and 'not_covered' not in r and 'partial' not in r, (sid, tag, r)
print('The key on and nothing lost: no line; the save tasks say that they render nothing, and no other task does.')
print('notmade_partial ok')
