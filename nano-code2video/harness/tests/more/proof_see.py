# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""What the tracker adds for kit/proofsee.py (kit/prooftrack.py --see): the share of a region's points that are
behind something that renders, and how far the points' steps lie apart; and a whole shot checked with the evidence
asked for (kit/proofs.py frames_check(evidence=True)). Blender on the CPU, no GPU.

    python proof_see.py TREE        exit 0 = pass

  hidden        the points of a ball in the open: none hidden; a panel between camera and ball: all; the same panel
                with hide_render on (it is not in the picture): none; a clear pane (looked through): none; the far
                side of the ball once it has turned half round: all (its own body is in the way)
  spread        points that move alike: 0; half of them moving 2 px more: 1 px
  a whole shot  the test scene of proof_picture.py with evidence on: the track carries `see` for every region and
                the shutter; the rows carry their evidence; a right shot is not "not as expected", and with
                evidence off the result is what it was
Nothing here is about any film."""
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree / 'kit'))
sys.path.insert(0, str(tree / 'tests' / 'more'))
import _proof_scene as scene_of  # noqa: E402
import proofs  # noqa: E402
import proofsee  # noqa: E402

exe = proofs.find_blender()
assert exe, 'no blender on this node'
tmp = tempfile.TemporaryDirectory()
root = Path(tmp.name)

IN_BLENDER = r'''
import json, math, sys
import bpy
import numpy as np
tree, out = sys.argv[sys.argv.index('--') + 1:][:2]
sys.path.insert(0, tree + '/kit')
import prooftrack

sc = bpy.context.scene
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 6, 0), rotation=(math.pi / 2, 0, 0))
bpy.context.object.name = 'WALL'
bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=(0, 2, 0))
ball = bpy.context.object
ball.name = 'BODY_ball'
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, -1, 0), rotation=(math.pi / 2, 0, 0))
panel = bpy.context.object
panel.name = 'PANEL'
cam = bpy.data.objects.new('C', bpy.data.cameras.new('C'))
sc.collection.objects.link(cam)
sc.camera = cam
cam.location, cam.rotation_euler = (0, -4, 0), (math.pi / 2, 0, 0)
sc.render.resolution_x, sc.render.resolution_y = 320, 180
reg = dict(box=[0.4, 0.3, 0.6, 0.7], part='BODY_ball')
res = {}


def dg():
    bpy.context.view_layer.update()
    return bpy.context.evaluated_depsgraph_get()


panel.hide_viewport = True                               # pick the points on the ball with the panel away
pts = prooftrack.points_of(sc, dg(), reg)
assert len(pts) >= 9 and all(p['thing'] == 'BODY_ball' for p in pts), [p['thing'] for p in pts]
res['open'] = prooftrack.hidden(sc, dg(), pts)
panel.hide_viewport = False
res['panel'] = prooftrack.hidden(sc, dg(), pts)
panel.hide_render = True
res['panel_not_rendered'] = prooftrack.hidden(sc, dg(), pts)
panel.hide_render = False
panel['c2v_clear'] = True
res['clear_pane'] = prooftrack.hidden(sc, dg(), pts)
del panel['c2v_clear']
panel.hide_viewport = True
ball.rotation_euler = (0, 0, math.pi)
res['turned'] = prooftrack.hidden(sc, dg(), pts)
pos = np.zeros((3, 10, 2))
pos[1] = pos[0] + (1.0, 0.5)
pos[2] = pos[1] + (1.0, 0.5)
pos[2, :5, 0] += 2.0
res['spread'] = prooftrack.spread_of(pos)
open(out, 'w').write(json.dumps(res))
'''

f = root / 'see.py'
f.write_text(IN_BLENDER)
p = subprocess.run([exe, '-b', '--factory-startup', '--python-exit-code', '1', '-P', str(f), '--', str(tree), str(root / 'res.json')],
                   capture_output=True, text=True, timeout=600)
assert p.returncode == 0, (p.stdout + p.stderr)[-1500:]
res = json.loads((root / 'res.json').read_text())
print('hidden:', {k: v for k, v in res.items() if k != 'spread'}, 'spread:', res['spread'])
assert res['open'] == 0.0 and res['panel'] == 1.0 and res['panel_not_rendered'] == 0.0 and res['clear_pane'] == 0.0 and res['turned'] == 1.0, res
assert res['spread'][0] is None and res['spread'][1] == 0.0 and abs(res['spread'][2] - 1.0) < 1e-6, res['spread']

# ---------------------------------------------------------------- a whole shot with the evidence asked for
t0 = time.time()
run = scene_of.build(exe, sys.executable, root / 'shot', 'S2')
off = proofs.frames_check(run, 'S2', out=root / 'off', burst=40, burst_width=320, burst_samples=4, keep=False)
on = proofs.frames_check(run, 'S2', out=root / 'on', burst=40, burst_width=320, burst_samples=4, keep=False, evidence=True)
print('a whole shot, built and checked twice in %.0f s' % (time.time() - t0))
track_off, track_on = json.loads((root / 'off' / 'track.json').read_text()), json.loads((root / 'on' / 'track.json').read_text())
assert 'shutter' not in track_off and not any('see' in r or 'rays' in r for r in track_off['regions'])
assert 'shutter' in track_on and all(len(r['see']['hid']) == len(track_on['frames']) and len(r['see']['spread']) == len(track_on['frames']) and r['rays'] == 25
                                     for r in track_on['regions']), sorted(track_on['regions'][0])
assert 'evidence' not in off and not any('evidence' in r for r in off['rows'])
assert on['evidence'] is True and all('evidence' in r for r in on['rows'])
for a, b in zip(off['rows'], on['rows']):
    print('  %-16s off: %-34s on: %-34s %s' % (a['what'][:16], a['verdict'], b['verdict'], (b.get('why') or '')[:110]))
    assert b['ok'] is not False or a['ok'] is False, (a['what'], a['verdict'], b['verdict'])       # the evidence never makes a region wrong
    assert b['verdict'] in (a['verdict'], b.get('first'), proofsee.CANNOT), (a['verdict'], b['verdict'])
assert off['ok'] is True and on['ok'] is not False, (off['ok'], on['ok'])
print('off: ok %s; on: ok %s, %d of %d regions cannot be told' % (off['ok'], on['ok'], sum(r['verdict'] == proofsee.CANNOT for r in on['rows']), len(on['rows'])))
print('proof_see: ok')
