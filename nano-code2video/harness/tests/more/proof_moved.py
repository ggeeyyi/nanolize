# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Which things the data moves in a shot, and through which owners of channels: what the tracker writes of a named
thing for the picture as exposed (kit/prooftrack.py --exposed: `others`, `moved_by`; kit/proofs.py picture_exposed()
withholds on them: which body is on the thing's path, and which of the things that move it is late, are not read).
Blender on the CPU, no GPU.

    python proof_moved.py TREE        exit 0 = pass

The scene of proof_picture.py (a camera on a mount the data moves, a weight on an arm the data swings; the contract
names the weight), opened once more and given, each led by a channel of its own:
  another thing          an empty the data moves by itself
  two that share data    two objects of one mesh, a value of which the data leads (the data of objects: every object
                         that uses it is moved, and the data owns the channel)
  the thing itself       the weight's own place on its arm (an owner upon the arm)
  a part of the arm      a constraint of the arm whose share the data leads (a part of an object that owns a channel
                         counts by itself)
What the track says of the named thing:
  the scene's two channels alone    nothing else is moved: the mount carries the camera and is no moved thing, the
                                    arm carries the thing itself; it is moved through one owner, the arm; the
                                    channels held back (--channels) move nothing and own nothing
  all of them                       the others are the empty and the two of the shared mesh, by name, and neither
                                    the mount nor the arm; it is moved through three owners: itself, the arm, and
                                    the arm's constraint
  the thing's own channel left out  two owners, both the arm's: the parts of one object count each
  a region that is no named thing   has neither count (more cases, each on a copy of the scene: the three last parts)
Nothing here is about any film."""
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree / 'kit'))
sys.path.insert(0, str(tree / 'tests' / 'more'))
import _proof_scene as scene_of  # noqa: E402
import proofs  # noqa: E402

exe = proofs.find_blender()
assert exe, 'no blender on this node'
tmp = tempfile.TemporaryDirectory()
root = Path(tmp.name)

MORE = r'''
import sys
import bpy
out = sys.argv[sys.argv.index('--') + 1]
sc = bpy.context.scene
arm = bpy.data.objects['ARM']
hold = arm.constraints.new('LIMIT_ROTATION')           # no limit is set: it changes nothing, and its share is a property of a part of the arm
hold.name = 'HOLD'
other = bpy.data.objects.new('OTHER', None)
sc.collection.objects.link(other)
other.location = (-3.0, 6.0, 0.4)
me = bpy.data.meshes.new('SHARED')
me.from_pydata([(-0.2, 0.0, 0.0), (0.2, 0.0, 0.0), (0.0, 0.0, 0.3)], [], [(0, 1, 2)])
me['swell'] = 0.0
for name, x in (('PAIR_a', -4.0), ('PAIR_b', 4.0)):
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.location = (x, 9.0, 0.2)
bpy.ops.wm.save_as_mainfile(filepath=out)
'''
ADDED = [dict(name='other', kind='value', to='OTHER', path='location', index=0, what='where the empty is, along x'),
         dict(name='swell', kind='value', to='meshes:SHARED', path='["swell"]', what='a value of the shared mesh'),
         dict(name='own', kind='value', to='BOB_weight', path='location', index=2, what='the weight\'s own place on its arm'),
         dict(name='hold', kind='value', to='ARM', path='constraints["HOLD"].influence', what='the share of the arm\'s constraint')]

t0 = time.time()
run = scene_of.build(exe, sys.executable, root / 'shot', 'S2')
blend = Path(proofs.locate(run, 'S2')['blend'])
more = root / 'more'
shutil.copytree(run / 'data', more / 'data')
with np.load(run / 'data' / 'channels.npz', allow_pickle=False) as z:
    arrays = {k: z[k] for k in z.files}
n = len(arrays['c_swing'])
s = np.arange(n) / float(arrays['rate'])
arrays.update(c_other=0.4 * np.sin(2 * np.pi * 0.7 * s), c_swell=0.5 + 0.5 * np.sin(2 * np.pi * 1.1 * s),
              c_own=0.02 * np.sin(2 * np.pi * 2.0 * s), c_hold=0.5 + 0.4 * np.sin(2 * np.pi * 0.5 * s))
with open(more / 'data' / 'channels.npz', 'wb') as f:
    np.savez(f, **arrays)
con = scene_of.contract()
con['data']['channels'] += ADDED
(more / 'contracts.json').write_text(json.dumps(con, indent=1))
script = root / 'more.py'
script.write_text(MORE)
p = subprocess.run([exe, '-b', '--disable-autoexec', str(blend), '--python-exit-code', '1', '-P', str(script), '--', str(more / 'scene_s2.blend')],
                   capture_output=True, text=True, timeout=600)
assert p.returncode == 0 and (more / 'scene_s2.blend').is_file(), (p.stdout + p.stderr)[-1500:]


def tracked(name, channels=None):
    """The track of three frames of the shot as --exposed writes it: (the named thing's row, the other rows, the track)."""
    tr = proofs.predict(more / 'scene_s2.blend', more / 'data', more / 'contracts.json', 'S2', root / ('%s.json' % name), frames=[20, 21, 22],
                        channels=channels, exposed=True, log=lambda *a: None)
    named = [r for r in tr['regions'] if str(r['what']).startswith('target')]
    assert len(named) == 1 and named[0]['what'] == 'target BOB', [r['what'] for r in tr['regions']]
    return named[0], [r for r in tr['regions'] if not str(r['what']).startswith('target')], tr


# ---------------------------------------------------------------- the scene's two channels alone
row, rest, tr = tracked('two', channels=['cam', 'swing'])
assert sorted(tr['channels']['applied']) == ['cam', 'swing'] and sorted(tr['channels']['held']) == ['hold', 'other', 'own', 'swell'], tr['channels']
assert row['others'] == [] and row['others_n'] == 0, row['others']                    # the mount carries the camera, the arm carries the thing: neither is another thing
assert row['moved_by'] == ['ARM'] and row['moved_by_n'] == 1, row['moved_by']
assert rest and all('others' not in r and 'moved_by' not in r and 'others_n' not in r and 'moved_by_n' not in r for r in rest), [r['what'] for r in rest]
print('two channels: beside the named thing the data moves %d other things; it is moved by %s' % (row['others_n'], ' upon '.join(row['moved_by'])))

# ---------------------------------------------------------------- every channel
row, rest, tr = tracked('all')
assert sorted(tr['channels']['applied']) == ['cam', 'hold', 'other', 'own', 'swell', 'swing'] and not tr['channels']['not_found'], tr['channels']
assert row['others'] == ['OTHER', 'PAIR_a', 'PAIR_b'] and row['others_n'] == 3, row['others']
assert 'MOUNT' not in row['others'] and 'ARM' not in row['others'] and not any(str(n_).startswith('BOB') for n_ in row['others']), row['others']
assert sorted(row['moved_by']) == ['ARM', 'ARM: HOLD', 'BOB_weight'] and row['moved_by_n'] == 3, row['moved_by']
assert row['moved_by'].index('ARM') < row['moved_by'].index('ARM: HOLD'), row['moved_by']       # one object's owners together, the object itself first
assert rest and all('others' not in r and 'moved_by' not in r for r in rest), [r['what'] for r in rest]
print('six channels: the others are %s; it is moved by %s' % (', '.join(row['others']), ' upon '.join(row['moved_by'])))

# ---------------------------------------------------------------- the thing's own channel left out: two owners, both the arm's
row, rest, tr = tracked('parts', channels=['cam', 'swing', 'hold'])
assert row['others'] == [] and row['others_n'] == 0, row['others']
assert row['moved_by'] == ['ARM', 'ARM: HOLD'] and row['moved_by_n'] == 2, row['moved_by']
print('the arm and a part of it: it is moved by %s' % ' upon '.join(row['moved_by']))

# ---------------------------------------------------------------- the others alone: what moves beside it, and one owner
row, rest, tr = tracked('beside', channels=['cam', 'swing', 'other'])
assert row['others'] == ['OTHER'] and row['others_n'] == 1 and row['moved_by'] == ['ARM'] and row['moved_by_n'] == 1, (row['others'], row['moved_by'])
row, rest, tr = tracked('shared', channels=['cam', 'swing', 'swell'])
assert row['others'] == ['PAIR_a', 'PAIR_b'] and row['others_n'] == 2 and row['moved_by'] == ['ARM'], (row['others'], row['moved_by'])
print('one more channel at a time: an empty is one other thing; a mesh of two objects is two')

# ---------------------------------------------------------------- four more cases, each on a copy of the scene
#   a shape key          two objects of one mesh whose shape key the data leads: the key is a part of the mesh's shape
#                        keys, which no object owns; both objects are moved, as the two of the shared mesh are
#   the moments          a weight that the renderer reads at 2 ** 5 + 1 moments of each exposure is followed at
#                        2 ** 3 + 1, the most; read at 2 ** 2 + 1 it is followed at those five; no motion blur: one
#   the outline          a bar stands before the thing and across it, a quarter of the thing's half side high as the
#                        camera sees it and that far off the thing's middle: of the thirteen rows of rays through the
#                        square around the thing two read it, from side to side (it lies between the rows of a square
#                        of five rays a side); without the bar no ray reads anything before the thing
#   the tracker's time   the same shot tracked plain and as exposed with the same time: the plain track is handed that
#                        time, the exposed one three times as much
MORE2 = r"""
import sys
import bpy
from mathutils import Vector
src, out = sys.argv[sys.argv.index('--') + 1:][:2]


def again():
    bpy.ops.wm.open_mainfile(filepath=src)
    return bpy.context.scene


sc = again()                                           # a shape key the data leads, on a mesh that two objects use
me = bpy.data.meshes.new('KEYED')
me.from_pydata([(-0.2, 0.0, 0.0), (0.2, 0.0, 0.0), (0.0, 0.0, 0.3)], [], [(0, 1, 2)])
pair = []
for name, x in (('KEYED_a', -5.0), ('KEYED_b', 5.0)):
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.location = (x, 11.0, 0.2)
    pair.append(ob)
pair[0].shape_key_add(name='Basis')
pair[0].shape_key_add(name='bulge').data[2].co = (0.0, 0.0, 0.6)
me.shape_keys.name = 'KEYS'
assert pair[1].data.shape_keys == bpy.data.shape_keys['KEYS']
bpy.ops.wm.save_as_mainfile(filepath=out + '/keyed.blend')

for steps in (5, 2):                                   # the renderer reads the weight at 2 ** steps + 1 moments of each exposure
    sc = again()
    sc.render.use_motion_blur, sc.render.motion_blur_shutter = True, 0.5
    weight = bpy.data.objects['BOB_weight']
    weight.cycles.use_motion_blur, weight.cycles.motion_steps = True, steps
    bpy.ops.wm.save_as_mainfile(filepath=out + '/moments%d.blend' % steps)

sc = again()                                           # a bar before the thing and across it, as the camera sees it at frame 21
sc.frame_set(21)
dg = bpy.context.evaluated_depsgraph_get()
cam = sc.camera.evaluated_get(dg).matrix_world.copy()
obs = [bpy.data.objects[n].evaluated_get(dg) for n in ('BOB_weight', 'BOB_marks')]
mid = sum((o.matrix_world @ (sum((Vector(c) for c in o.bound_box), Vector()) / 8.0) for o in obs), Vector()) / len(obs)
reach = max(((o.matrix_world @ Vector(c)) - mid).length for o in obs for c in o.bound_box) / 3 ** 0.5       # the half side of the tracker's square
eye, right, up = cam.translation, cam.to_3x3().col[0].normalized(), cam.to_3x3().col[1].normalized()
NEAR = 0.7                                             # the bar stands at 0.7 of the way from the camera to the thing's middle,
at = eye + (mid - eye) * NEAR + up * 0.231 * reach * NEAR      # 0.231 of the half side off the middle as the camera sees it: on two of 13 rows of rays
half, far = 0.12 * reach * NEAR, 3.0 * reach * NEAR    # half its height: 0.12 of the half side; it reaches past the square on both sides
bar = bpy.data.meshes.new('BAR')
bar.from_pydata([tuple(at + right * a * far + up * b * half) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)])
sc.collection.objects.link(bpy.data.objects.new('BAR', bar))
bpy.ops.wm.save_as_mainfile(filepath=out + '/bar.blend')
print('MADE reach %.4f, the thing %.4f from the camera' % (reach, (mid - eye).length))
"""
script2 = root / 'more2.py'
script2.write_text(MORE2)
p = subprocess.run([exe, '-b', '--disable-autoexec', str(more / 'scene_s2.blend'), '--python-exit-code', '1', '-P', str(script2), '--', str(more / 'scene_s2.blend'), str(more)],
                   capture_output=True, text=True, timeout=600)
assert p.returncode == 0 and all((more / n).is_file() for n in ('keyed.blend', 'moments5.blend', 'moments2.blend', 'bar.blend')), (p.stdout + p.stderr)[-1500:]
shutil.copytree(more / 'data', more / 'data_keyed')
arrays['c_bulge'] = 0.5 + 0.4 * np.sin(2 * np.pi * 0.9 * s)
with open(more / 'data_keyed' / 'channels.npz', 'wb') as f:
    np.savez(f, **arrays)
con['data']['channels'] += [dict(name='bulge', kind='value', to='shape_keys:KEYS', path='key_blocks["bulge"].value', what='how far the shape of the keyed mesh is out')]
(more / 'contracts_keyed.json').write_text(json.dumps(con, indent=1))


def track_of(name, blend, channels=('cam', 'swing'), contracts='contracts.json', data='data', **how):
    """The track of three frames of a copy of the scene: (the named thing's row, the track)."""
    tr = proofs.predict(more / blend, more / data, more / contracts, 'S2', root / ('%s.json' % name), frames=[20, 21, 22], channels=list(channels),
                        log=lambda *a: None, **dict(dict(exposed=True), **how))
    named = [r for r in tr['regions'] if str(r['what']).startswith('target')]
    assert len(named) == 1 and named[0]['what'] == 'target BOB', [r['what'] for r in tr['regions']]
    return named[0], tr


# ---------------------------------------------------------------- a shape key the data leads
row, tr = track_of('keyed', 'keyed.blend', channels=('cam', 'swing', 'bulge'), contracts='contracts_keyed.json', data='data_keyed')
assert sorted(tr['channels']['applied']) == ['bulge', 'cam', 'swing'] and not tr['channels']['not_found'], tr['channels']
assert row['others'] == ['KEYED_a', 'KEYED_b'] and row['others_n'] == 2 and row['moved_by'] == ['ARM'] and row['moved_by_n'] == 1, (row['others'], row['moved_by'])
print('a shape key of one mesh: the others are %s' % ', '.join(row['others']))

# ---------------------------------------------------------------- the moments of an exposure that are followed
row, tr = track_of('moments5', 'moments5.blend')
ex = tr['exposure']
assert ex['on'] and ex['shutter'] == 0.5 and ex['steps'] == 3 and len(ex['offsets']) == 9 and len(ex['weights']) == 9, ex
assert abs(ex['offsets'][0] + 0.25) < 1e-9 and abs(ex['offsets'][-1] - 0.25) < 1e-9 and abs(sum(ex['weights']) - 1.0) < 1e-9 and ex['offsets'][ex['own']] == 0.0, ex
row, tr2 = track_of('moments2', 'moments2.blend')
ex2 = tr2['exposure']
assert ex2['on'] and ex2['steps'] == 2 and len(ex2['offsets']) == 5 and abs(ex2['offsets'][0] + 0.25) < 1e-9 and abs(ex2['offsets'][-1] - 0.25) < 1e-9, ex2
row0, tr0 = track_of('plain_scene', 'scene_s2.blend')
assert not tr0['exposure']['on'] and tr0['exposure']['offsets'] == [0.0] and tr0['exposure']['weights'] == [1.0], tr0['exposure']
print('the moments of an exposure: a thing read at 33 is followed at %d, one read at 5 at %d, without motion blur at %d' % (
    len(ex['offsets']), len(ex2['offsets']), len(tr0['exposure']['offsets'])))

# ---------------------------------------------------------------- the outline: what stands before the thing, ray by ray
row, tr = track_of('bar', 'bar.blend')
side, rays = row['shape_side'], row['shape']
assert len(rays) == 3 and all(isinstance(v, str) and len(v) == side * side for v in rays), (side, rays)
lines = [[b for b in range(side) if '2' in v[side * b:side * b + side]] for v in rays]           # the rows of rays that meet the bar, frame by frame
assert all(len(b) == 2 and b[1] == b[0] + 1 and all(v[side * i:side * i + side] == '2' * side for i in b) for b, v in zip(lines, rays)), (side, lines, rays)
assert side == 13 and all(b == [4, 5] for b in lines), (side, lines)                               # thirteen rays a side: the fifth and sixth rows from the top
rays0 = row0['shape']
assert row0['shape_side'] == side and all(isinstance(v, str) and len(v) == side * side and '2' not in v and v.count('1') >= side for v in rays0), rays0
assert all(a < b for a, b in zip(row['seen'], row0['seen'])), (row['seen'], row0['seen'])        # with the bar less of the thing is seen
print('the outline: a bar 0.24 of the half side high, 0.23 off the middle, is read in rows %s of the %d rows of rays, from side to side' % (
    ' and '.join('%d, %d' % (b[0] + 1, b[1] + 1) for b in lines), side))

# ---------------------------------------------------------------- the time the tracker is handed, plain and as exposed
handed = []
real = subprocess.run


def run(cmd, *a, **kw):
    if '--seconds' in cmd:
        handed.append(('--exposed' in cmd, int(cmd[cmd.index('--seconds') + 1]), kw.get('timeout')))
    return real(cmd, *a, **kw)


subprocess.run = run                                   # (kit/proofs.py starts the tracker through this module)
try:
    for as_exposed in (False, True):
        proofs.predict(more / 'scene_s2.blend', more / 'data', more / 'contracts.json', 'S2', root / ('time%d.json' % as_exposed), frames=[20, 21, 22],
                       channels=['cam', 'swing'], seconds=200, exposed=as_exposed, log=lambda *a: None)
finally:
    subprocess.run = real
assert handed == [(False, 200, 1000), (True, 600, 1800)], handed
print('the tracker\'s time: asked with 200 s, the plain track is handed %d s and the exposed one %d s' % (handed[0][1], handed[1][1]))
# ---------------------------------------------------------------- three of the four cases from their other side
#   whose shape keys     beside the two objects of the mesh whose key the data leads stands a mesh with shape keys of
#                        its own that no channel leads: it is not among the moved things
#   the moments, read    what the two files ask the renderer for is read back from the files themselves: the weight
#   back                 at 5 and at 2 steps, which is 2 ** 5 + 1 = 33 and 2 ** 2 + 1 = 5 moments of an exposure of
#                        half a frame; the scene the copies are made from asks for no motion blur
#   the outline, a       a bar 0.4 of the thing's half side high, a quarter of the half side off its middle: of
#   taller bar           thirteen rows of rays, a sixth of the half side apart, two read it; of 21 rows four would.
#                        (The first bar, 0.24 high, lies on two rows of 13 and on two of 21 alike: there the number
#                        of rays a side is held from 12 and 14 by the case, and upward only by where the two rows
#                        are, the fifth and sixth, and by the count itself. Here the case holds it upward.)
MORE2B = r"""
import sys
import json
import bpy
from mathutils import Vector
src, out = sys.argv[sys.argv.index('--') + 1:][:2]
made = {}
for name in ('scene_s2', 'moments5', 'moments2'):      # what each file asks the renderer for, as the file has it
    bpy.ops.wm.open_mainfile(filepath=src if name == 'scene_s2' else out + '/%s.blend' % name)
    sc = bpy.context.scene
    weight = bpy.data.objects['BOB_weight']
    made[name] = dict(blur=bool(sc.render.use_motion_blur), shutter=float(sc.render.motion_blur_shutter), own=bool(weight.cycles.use_motion_blur),
                      steps=int(weight.cycles.motion_steps), moments=2 ** int(weight.cycles.motion_steps) + 1)

bpy.ops.wm.open_mainfile(filepath=out + '/keyed.blend')                    # a second mesh with shape keys of its own, which no channel leads
sc = bpy.context.scene
lone = bpy.data.meshes.new('LONE')
lone.from_pydata([(-0.2, 0.0, 0.0), (0.2, 0.0, 0.0), (0.0, 0.0, 0.3)], [], [(0, 1, 2)])
ob = bpy.data.objects.new('LONE', lone)
sc.collection.objects.link(ob)
ob.location = (0.0, 12.0, 0.2)
ob.shape_key_add(name='Basis')
ob.shape_key_add(name='bulge').data[2].co = (0.0, 0.0, 0.6)
lone.shape_keys.name = 'KEYS_LONE'
bpy.ops.wm.save_as_mainfile(filepath=out + '/keyed2.blend')
bpy.ops.wm.open_mainfile(filepath=out + '/keyed2.blend')
made['keys'] = {o.name: o.data.shape_keys.name for o in bpy.context.scene.objects if getattr(o.data, 'shape_keys', None) is not None}
made['key_blocks'] = {k.name: [b.name for b in k.key_blocks] for k in bpy.data.shape_keys}

bpy.ops.wm.open_mainfile(filepath=src)                 # a taller bar before the thing and across it, as the camera sees it at frame 21
sc = bpy.context.scene
sc.frame_set(21)
dg = bpy.context.evaluated_depsgraph_get()
cam = sc.camera.evaluated_get(dg).matrix_world.copy()
obs = [bpy.data.objects[n].evaluated_get(dg) for n in ('BOB_weight', 'BOB_marks')]
mid = sum((o.matrix_world @ (sum((Vector(c) for c in o.bound_box), Vector()) / 8.0) for o in obs), Vector()) / len(obs)
reach = max(((o.matrix_world @ Vector(c)) - mid).length for o in obs for c in o.bound_box) / 3 ** 0.5       # the half side of the tracker's square
eye, right, up = cam.translation, cam.to_3x3().col[0].normalized(), cam.to_3x3().col[1].normalized()
NEAR = 0.7                                             # at 0.7 of the way from the camera to the thing's middle, as the first bar,
at = eye + (mid - eye) * NEAR + up * 0.25 * reach * NEAR       # a quarter of the half side off the middle as the camera sees it,
half, far = 0.2 * reach * NEAR, 3.0 * reach * NEAR     # from 0.05 to 0.45 of the half side: the rows of 13 at 1/6 and 2/6 lie in it; of 21, those at 0.1, 0.2, 0.3 and 0.4
bar = bpy.data.meshes.new('BAR')
bar.from_pydata([tuple(at + right * a * far + up * b * half) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)])
sc.collection.objects.link(bpy.data.objects.new('BAR', bar))
bpy.ops.wm.save_as_mainfile(filepath=out + '/bar2.blend')
with open(out + '/made2b.json', 'w') as f:
    json.dump(made, f)
"""
script2b = root / 'more2b.py'
script2b.write_text(MORE2B)
p = subprocess.run([exe, '-b', '--disable-autoexec', str(more / 'scene_s2.blend'), '--python-exit-code', '1', '-P', str(script2b), '--', str(more / 'scene_s2.blend'), str(more)],
                   capture_output=True, text=True, timeout=600)
assert p.returncode == 0 and all((more / n).is_file() for n in ('keyed2.blend', 'bar2.blend', 'made2b.json')), (p.stdout + p.stderr)[-1500:]
made = json.loads((more / 'made2b.json').read_text())

# ---------------------------------------------------------------- whose shape keys the data leads
assert made['keys'].get('LONE') == 'KEYS_LONE' and made['keys'].get('KEYED_a') == 'KEYS' and made['keys'].get('KEYED_b') == 'KEYS', made['keys']      # the file as made: two keyed meshes
assert made['key_blocks']['KEYS_LONE'] == ['Basis', 'bulge'] and made['key_blocks']['KEYS'] == ['Basis', 'bulge'], made['key_blocks']                   # (the lone one has a key of the same name)
row, tr = track_of('keyed2', 'keyed2.blend', channels=('cam', 'swing', 'bulge'), contracts='contracts_keyed.json', data='data_keyed')
assert sorted(tr['channels']['applied']) == ['bulge', 'cam', 'swing'] and not tr['channels']['not_found'], tr['channels']
assert row['others'] == ['KEYED_a', 'KEYED_b'] and row['others_n'] == 2 and 'LONE' not in row['others'], row['others']
print('a second mesh with shape keys of its own (%s), which no channel leads: the others are %s' % (made['keys']['LONE'], ', '.join(row['others'])))

# ---------------------------------------------------------------- the moments the two files ask for, read from the files
assert made['moments5'] == dict(blur=True, shutter=0.5, own=True, steps=5, moments=33), made['moments5']
assert made['moments2'] == dict(blur=True, shutter=0.5, own=True, steps=2, moments=5), made['moments2']
assert made['scene_s2']['blur'] is False, made['scene_s2']
assert len(ex['offsets']) == 9 < made['moments5']['moments'] and len(ex2['offsets']) == made['moments2']['moments'] == 5, (ex['offsets'], ex2['offsets'])
print('the moments, read back from the files: the weight is read at %d (followed at %d) and at %d (followed at %d); the scene itself has no motion blur' % (
    made['moments5']['moments'], len(ex['offsets']), made['moments2']['moments'], len(ex2['offsets'])))

# ---------------------------------------------------------------- the outline: a taller bar, which tells thirteen rows from more
row2, tr = track_of('bar2', 'bar2.blend')
side2, rays2 = row2['shape_side'], row2['shape']
assert len(rays2) == 3 and all(isinstance(v, str) and len(v) == side2 * side2 for v in rays2), (side2, rays2)
lines2 = [[b for b in range(side2) if '2' in v[side2 * b:side2 * b + side2]] for v in rays2]     # the rows of rays that meet the bar, frame by frame
assert all(len(b) == 2 and b[1] == b[0] + 1 and all(v[side2 * i:side2 * i + side2] == '2' * side2 for i in b) for b, v in zip(lines2, rays2)), (side2, lines2, rays2)
assert lines2 == lines, (lines2, lines)                # the same two rows as the first bar: the rows a sixth and two sixths of the half side above the middle
print('the outline: a bar 0.4 of the half side high, 0.25 off the middle, is read in %d rows of rays in each frame, from side to side (four of 21 rows would read it)' % len(lines2[0]))

# ---------------------------------------------------------------- the parts of a thing's motion, and what a driver moves
#   the parts            every channel through which the data moves the named thing, by name (`moved_parts`): the arm's
#                        channel alone is one part through one owner; a second channel of the SAME owner (the arm's
#                        own place) is a second part and no second owner; a part of the arm and the weight's own
#                        channel are an owner and a part each
#   a driver             a number of the scene that a channel leads belongs to no object. An empty that a driver moves
#                        from it is another thing the data moves; so is one whose driver reads where that empty is,
#                        one whose driver reads the property the first driver sets, one whose driver reads where the
#                        weight is (the arm carries it, and a channel leads the arm) and one whose driver reads where
#                        the camera's mount is. Not moved: an empty whose driver reads a number that no channel
#                        leads, one whose driver reads a property of the same name on another datablock, and one
#                        whose driver reads where an empty is whose own channel is held back
#   the thing itself     the weight with a driver of its own from the led number: a second owner and a second part;
#                        with the number's channel held back the driver reads nothing the data leads
MORE3 = r"""
import sys
import bpy
out = sys.argv[sys.argv.index('--') + 1]
sc = bpy.context.scene
sc['carry'], sc['idle'] = 0.0, 0.0                     # two numbers of the scene: a channel leads the first, nothing leads the second
arm, other, weight, mount = (bpy.data.objects[n] for n in ('ARM', 'OTHER', 'BOB_weight', 'MOUNT'))
arm['carry'] = 0.0                                     # a property of the same name on another datablock, which no channel leads


def driven(ob, index, kind, **what):
    fc = ob.driver_add('location', index)
    var = fc.driver.variables.new()
    var.name, var.type = 'v', kind
    t = var.targets[0]
    if kind == 'SINGLE_PROP':
        t.id_type = what['id_type']
        t.id, t.data_path = what['id'], what['path']
    else:
        t.id, t.transform_type, t.transform_space = what['id'], 'LOC_X', 'WORLD_SPACE'
    fc.driver.expression = '%r + 0.01 * v' % float(ob.location[index])       # it stays about where it is


def empty(name, x, y):
    ob = bpy.data.objects.new(name, None)
    sc.collection.objects.link(ob)
    ob.location = (x, y, 0.4)
    return ob


first = empty('DRIVEN', -3.0, 12.0)
driven(first, 0, 'SINGLE_PROP', id_type='SCENE', id=sc, path='["carry"]')                          # from the number a channel leads
driven(empty('IDLE', 3.0, 12.0), 0, 'SINGLE_PROP', id_type='SCENE', id=sc, path='["idle"]')        # from a number nothing leads
driven(empty('ELSEWHERE', 0.0, 12.0), 0, 'SINGLE_PROP', id_type='OBJECT', id=arm, path='["carry"]')        # the same name, another datablock
driven(empty('SECOND', -3.0, 13.0), 0, 'TRANSFORMS', id=first)                                     # where the driven empty is
driven(empty('THIRD', 0.0, 13.0), 0, 'SINGLE_PROP', id_type='OBJECT', id=first, path='location[0]')        # the property the first driver sets
driven(empty('RIDES', 3.0, 13.0), 0, 'TRANSFORMS', id=weight)                                      # where the weight is: the arm carries it
driven(empty('WATCHES', -3.0, 14.0), 0, 'TRANSFORMS', id=mount)                                    # where the camera's mount is
driven(empty('ASIDE', 0.0, 14.0), 0, 'TRANSFORMS', id=other)                                       # where the empty of the channel `other` is
bpy.ops.wm.save_as_mainfile(filepath=out + '/driven.blend')
driven(weight, 1, 'SINGLE_PROP', id_type='SCENE', id=sc, path='["carry"]')                         # the weight itself, by a driver of its own
bpy.ops.wm.save_as_mainfile(filepath=out + '/selfdriven.blend')
open(out + '/scene_name.txt', 'w').write(sc.name)
"""
script3 = root / 'more3.py'
script3.write_text(MORE3)
p = subprocess.run([exe, '-b', '--disable-autoexec', str(more / 'scene_s2.blend'), '--python-exit-code', '1', '-P', str(script3), '--', str(more)],
                   capture_output=True, text=True, timeout=600)
assert p.returncode == 0 and all((more / n).is_file() for n in ('driven.blend', 'selfdriven.blend', 'scene_name.txt')), (p.stdout + p.stderr)[-1500:]
SCENE = (more / 'scene_name.txt').read_text()
shutil.copytree(more / 'data', more / 'data_driven')
arrays.update(c_carry=0.3 * np.sin(2 * np.pi * 0.6 * s), c_lift=0.01 * np.sin(2 * np.pi * 1.3 * s))
with open(more / 'data_driven' / 'channels.npz', 'wb') as f:
    np.savez(f, **arrays)
con['data']['channels'] += [dict(name='carry', kind='value', to='scenes:%s' % SCENE, path='["carry"]', what='a number of the scene, which belongs to no object'),
                            dict(name='lift', kind='value', to='ARM', path='location', index=2, what='the arm\'s own place, up')]
(more / 'contracts_driven.json').write_text(json.dumps(con, indent=1))
led = dict(contracts='contracts_driven.json', data='data_driven')

# the parts
row, tr = track_of('part1', 'scene_s2.blend', **led)
assert row['moved_by'] == ['ARM'] and row['moved_parts'] == ['ARM: channel swing'] and row['moved_parts_n'] == 1, (row['moved_by'], row['moved_parts'])
assert all('moved_parts' not in r and 'moved_parts_n' not in r for r in tr['regions'] if r is not row) and len(tr['regions']) > 1, [r['what'] for r in tr['regions']]
row, tr = track_of('part2', 'scene_s2.blend', channels=('cam', 'swing', 'lift'), **led)
assert sorted(tr['channels']['applied']) == ['cam', 'lift', 'swing'] and not tr['channels']['not_found'], tr['channels']
assert row['moved_by'] == ['ARM'] and row['moved_by_n'] == 1 and row['moved_parts'] == ['ARM: channel swing', 'ARM: channel lift'] and row['moved_parts_n'] == 2, (
    row['moved_by'], row['moved_parts'])
row, tr = track_of('part3', 'scene_s2.blend', channels=('cam', 'swing', 'hold', 'own'), **led)
assert sorted(row['moved_by']) == ['ARM', 'ARM: HOLD', 'BOB_weight'] and row['moved_parts_n'] == 3, (row['moved_by'], row['moved_parts'])
assert sorted(row['moved_parts']) == ['ARM: channel hold', 'ARM: channel swing', 'BOB_weight: channel own'], row['moved_parts']
print('the parts: one channel is one part; two channels of one owner are %s through %s' % (' and '.join(['ARM: channel swing', 'ARM: channel lift']), 'ARM'))

# what a driver moves
row, tr = track_of('drv', 'driven.blend', channels=('cam', 'swing', 'carry'), **led)
assert sorted(tr['channels']['applied']) == ['cam', 'carry', 'swing'] and not tr['channels']['not_found'], tr['channels']
assert row['others'] == ['DRIVEN', 'RIDES', 'SECOND', 'THIRD', 'WATCHES'] and row['others_n'] == 5, row['others']
assert row['moved_by'] == ['ARM'] and row['moved_parts'] == ['ARM: channel swing'], (row['moved_by'], row['moved_parts'])
said = ', '.join(row['others'])
row, tr = track_of('drv0', 'driven.blend', **led)                             # the number's channel held back: what reads it, or what it moves, is not moved
assert row['others'] == ['RIDES', 'WATCHES'] and row['others_n'] == 2, row['others']
row, tr = track_of('drv_other', 'driven.blend', channels=('cam', 'swing', 'other'), **led)
assert row['others'] == ['ASIDE', 'OTHER', 'RIDES', 'WATCHES'] and row['others_n'] == 4, row['others']
print('a driver: with the scene\'s number led the others are %s; without it %s' % (said, 'RIDES, WATCHES'))

# the thing itself, by a driver of its own
row, tr = track_of('selfdrv', 'selfdriven.blend', channels=('cam', 'swing', 'carry'), **led)
own_driver = 'BOB_weight: driver of location'
assert sorted(row['moved_by']) == ['ARM', own_driver] and row['moved_by_n'] == 2, row['moved_by']
assert sorted(row['moved_parts']) == ['ARM: channel swing', '%s from %s["carry"] (channel carry)' % (own_driver, SCENE)] and row['moved_parts_n'] == 2, row['moved_parts']
assert row['others'] == ['DRIVEN', 'RIDES', 'SECOND', 'THIRD', 'WATCHES'], row['others']
row, tr = track_of('selfdrv0', 'selfdriven.blend', **led)
assert row['moved_by'] == ['ARM'] and row['moved_parts'] == ['ARM: channel swing'] and row['moved_parts_n'] == 1, (row['moved_by'], row['moved_parts'])
print('the thing itself by a driver: it is moved by %s, through %s' % (' upon '.join([own_driver, 'ARM']), '%s from %s["carry"] (channel carry)' % (own_driver, SCENE)))
# ---------------------------------------------------------------- what the data leads that changes a thing's shape
#   `shaped_by`          of a named thing: what the data leads that changes its SHAPE and not where its objects are,
#                        each once, as "OBJECT: what" (the tracker follows a thing by the placement of its objects:
#                        none of these moves one). On a copy of the scene the weight gets shape keys whose value a
#                        channel leads, a value of its mesh that a channel leads, a modifier a number of which a
#                        channel leads, and a modifier that reads the empty of the channel `other`; the marks get a
#                        modifier whose number a driver sets from the scene's led number, a modifier that reads an
#                        empty which that empty carries, and one that reads an armature whose bone a channel leads
#   not in it            shape keys that the file animates by itself (no channel leads them), a modifier that reads
#                        an empty the file moves by itself, and one that reads an empty nothing moves; and with a
#                        channel held back, what hangs on it
#   read from the file   nothing is measured: the three modifiers that read an empty hold no point of the mesh (they
#                        move nothing), and are named all the same
MORE4 = r"""
import sys
import json
import bpy
out = sys.argv[sys.argv.index('--') + 1]
sc = bpy.context.scene
sc['carry'] = 0.0                                      # a number of the scene, which a channel leads
weight, marks, other = (bpy.data.objects[n] for n in ('BOB_weight', 'BOB_marks', 'OTHER'))


def keys(ob, name):                                    # shape keys of its mesh: a basis and one key that moves its first point
    ob.shape_key_add(name='Basis')
    kb = ob.shape_key_add(name='bulge')
    kb.data[0].co = tuple(c + 0.05 for c in kb.data[0].co)
    ob.data.shape_keys.name = name
    return kb


def empty(name, at, parent=None):
    ob = bpy.data.objects.new(name, None)
    sc.collection.objects.link(ob)
    ob.location = at
    ob.parent = parent
    return ob


def reads(ob, name, kind, what):                       # a modifier of `ob` that reads the object `what`
    mod = ob.modifiers.new(name, kind)
    mod.object = what
    return mod


keys(weight, 'KEYS_BOB')                               # the channel `bulge2` leads its value
weight.data['swell'] = 0.0                             # a value of its mesh: the channel `swell2`
weight.modifiers.new('PUSH', 'DISPLACE')               # a number of a modifier: the channel `push`
reads(weight, 'HOOK', 'HOOK', other)                   # reads the empty that the channel `other` moves
kb = keys(marks, 'KEYS_MARKS')                         # shape keys that the FILE animates by itself: no channel leads them
kb.value = 0.0
kb.keyframe_insert('value', frame=1)
kb.value = 1.0
kb.keyframe_insert('value', frame=40)
marks.modifiers.new('TURN', 'DISPLACE')                # a number of a modifier that a driver sets from the scene's number
fc = marks.driver_add('modifiers["TURN"].strength')
var = fc.driver.variables.new()
var.name, var.type = 'v', 'SINGLE_PROP'
var.targets[0].id_type = 'SCENE'
var.targets[0].id, var.targets[0].data_path = sc, '["carry"]'
fc.driver.expression = '0.001 * v'
reads(marks, 'HOOK2', 'HOOK', empty('RIDER', (2.0, 9.0, 0.4), parent=other))       # an empty which the led empty carries
alone = empty('ALONE', (-2.0, 9.0, 0.4))               # an empty that the FILE moves by itself
alone.keyframe_insert('location', frame=1)
alone.location = (-2.0, 9.5, 0.4)
alone.keyframe_insert('location', frame=40)
reads(marks, 'HOOK3', 'HOOK', alone)
reads(marks, 'HOOK4', 'HOOK', empty('RESTS', (0.0, 9.0, 0.4)))                    # an empty that nothing moves
ad = bpy.data.armatures.new('RIG')                     # an armature with one bone, which the channel `bone` leads
rig = bpy.data.objects.new('RIG', ad)
sc.collection.objects.link(rig)
rig.location = (4.0, 9.0, 0.0)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
eb = ad.edit_bones.new('carry')
eb.head, eb.tail = (0.0, 0.0, 0.0), (0.0, 0.0, 0.3)
bpy.ops.object.mode_set(mode='OBJECT')
reads(marks, 'SKIN', 'ARMATURE', rig)
bpy.ops.wm.save_as_mainfile(filepath=out + '/shaped.blend')
bpy.ops.wm.open_mainfile(filepath=out + '/shaped.blend')                   # the file as made, read back
weight, marks = (bpy.data.objects[n] for n in ('BOB_weight', 'BOB_marks'))
keyed = lambda idb: bool(idb.animation_data is not None and idb.animation_data.action is not None)
made = dict(scene=bpy.context.scene.name, mesh=weight.data.name, keys={o.name: o.data.shape_keys.name for o in (weight, marks)},
            mods={o.name: [[m.name, m.type, getattr(getattr(m, 'object', None), 'name', None)] for m in o.modifiers] for o in (weight, marks)},
            hook_points={o.name: {m.name: len(m.vertex_indices) for m in o.modifiers if m.type == 'HOOK'} for o in (weight, marks)},
            keyed={n: keyed(d) for n, d in (('KEYS_BOB', weight.data.shape_keys), ('KEYS_MARKS', marks.data.shape_keys), ('ALONE', bpy.data.objects['ALONE']),
                                            ('RESTS', bpy.data.objects['RESTS']), ('OTHER', bpy.data.objects['OTHER']), ('RIG', bpy.data.objects['RIG']))},
            parents={n: getattr(bpy.data.objects[n].parent, 'name', None) for n in ('RIDER', 'ALONE', 'RESTS', 'RIG')},
            bones=[b.name for b in bpy.data.objects['RIG'].pose.bones])
with open(out + '/made4.json', 'w') as f:
    json.dump(made, f)
"""
script4 = root / 'more4.py'
script4.write_text(MORE4)
p = subprocess.run([exe, '-b', '--disable-autoexec', str(more / 'scene_s2.blend'), '--python-exit-code', '1', '-P', str(script4), '--', str(more)],
                   capture_output=True, text=True, timeout=600)
assert p.returncode == 0 and all((more / n).is_file() for n in ('shaped.blend', 'made4.json')), (p.stdout + p.stderr)[-1500:]
made4 = json.loads((more / 'made4.json').read_text())
assert made4['scene'] == SCENE and made4['keys'] == dict(BOB_weight='KEYS_BOB', BOB_marks='KEYS_MARKS'), (made4['scene'], made4['keys'])
assert made4['mods']['BOB_weight'] == [['PUSH', 'DISPLACE', None], ['HOOK', 'HOOK', 'OTHER']], made4['mods']
assert made4['mods']['BOB_marks'] == [['TURN', 'DISPLACE', None], ['HOOK2', 'HOOK', 'RIDER'], ['HOOK3', 'HOOK', 'ALONE'], ['HOOK4', 'HOOK', 'RESTS'], ['SKIN', 'ARMATURE', 'RIG']], made4['mods']
assert made4['hook_points'] == dict(BOB_weight=dict(HOOK=0), BOB_marks=dict(HOOK2=0, HOOK3=0, HOOK4=0)), made4['hook_points']                # no hook holds a point of a mesh
assert made4['keyed'] == dict(KEYS_BOB=False, KEYS_MARKS=True, ALONE=True, RESTS=False, OTHER=False, RIG=False), made4['keyed']               # what the file animates by itself
assert made4['parents'] == dict(RIDER='OTHER', ALONE=None, RESTS=None, RIG=None) and made4['bones'] == ['carry'], (made4['parents'], made4['bones'])
MESH = made4['mesh']
shutil.copytree(more / 'data', more / 'data_shaped')
arrays.update(c_bulge2=0.5 + 0.4 * np.sin(2 * np.pi * 0.8 * s), c_swell2=0.3 * np.sin(2 * np.pi * 0.4 * s), c_push=0.01 * np.sin(2 * np.pi * 1.7 * s),
              c_bone=0.2 * np.sin(2 * np.pi * 0.5 * s))
with open(more / 'data_shaped' / 'channels.npz', 'wb') as f:
    np.savez(f, **arrays)
con['data']['channels'] += [dict(name='bulge2', kind='value', to='shape_keys:KEYS_BOB', path='key_blocks["bulge"].value', what='how far the weight\'s shape is out'),
                            dict(name='swell2', kind='value', to='meshes:%s' % MESH, path='["swell"]', what='a value of the weight\'s mesh'),
                            dict(name='push', kind='value', to='BOB_weight', path='modifiers["PUSH"].strength', what='a number of a modifier of the weight'),
                            dict(name='bone', kind='value', to='RIG', bone='carry', path='location', index=0, what='where the bone of the armature is, along x')]
(more / 'contracts_shaped.json').write_text(json.dumps(con, indent=1))
shaped = dict(contracts='contracts_shaped.json', data='data_shaped')
BY = dict(bulge2=['BOB_weight: channel bulge2, on its shape keys KEYS_BOB'],
          swell2=['BOB_weight: channel swell2, on its geometry %s' % MESH],
          push=['BOB_weight: channel push, a number of its modifier PUSH'],
          other=['BOB_weight: its modifier HOOK reads OTHER, which the data moves', 'BOB_marks: its modifier HOOK2 reads RIDER, which the data moves (carried by OTHER)'],
          carry=['BOB_marks: driver of modifiers["TURN"].strength from %s["carry"] (channel carry)' % SCENE],
          bone=['BOB_marks: its modifier SKIN reads RIG, which the data moves'])
row, tr = track_of('shaped_all', 'shaped.blend', channels=('cam', 'swing') + tuple(BY), **shaped)
assert sorted(tr['channels']['applied']) == sorted(('cam', 'swing') + tuple(BY)) and not tr['channels']['not_found'], tr['channels']
assert sorted(row['shaped_by']) == sorted(x for v in BY.values() for x in v) and row['shaped_by_n'] == 7, row['shaped_by']
assert not any(n_ in x for x in row['shaped_by'] for n_ in ('KEYS_MARKS', 'HOOK3', 'HOOK4', 'ALONE', 'RESTS')), row['shaped_by']
assert all('shaped_by' not in r and 'shaped_by_n' not in r for r in tr['regions'] if r is not row) and len(tr['regions']) > 1, [r['what'] for r in tr['regions']]
said_all = row['shaped_by']
row, tr = track_of('shaped_none', 'shaped.blend', **shaped)                   # every channel of them held back: the file's own shape keys and its own empty are in no list
assert row['shaped_by'] == [] and row['shaped_by_n'] == 0 and row['moved_by'] == ['ARM'], (row['shaped_by'], row['moved_by'])
for name, want in BY.items():                          # one at a time: what hangs on that channel, and nothing else
    row, tr = track_of('shaped_' + name, 'shaped.blend', channels=('cam', 'swing', name), **shaped)
    assert sorted(tr['channels']['applied']) == sorted(['cam', 'swing', name]) and sorted(row['shaped_by']) == sorted(want) and row['shaped_by_n'] == len(want), (name, row['shaped_by'])
row0, tr0 = track_of('shaped_scene', 'scene_s2.blend', **shaped)             # the scene itself: nothing shapes the thing
assert row0['shaped_by'] == [] and row0['shaped_by_n'] == 0, row0['shaped_by']
print('what leads a thing\'s shape: %d things by name (%s; ...); the file\'s own shape keys, an empty the file moves and one that rests: in no list; hooks that hold no point are named' % (
    len(said_all), said_all[0]))
print('proof_moved: ok (%.0f s)' % (time.time() - t0))
# ---------------------------------------------------------------- what leads a thing's shape: four more places
#   a driver             from the scene's led number on the value of a shape key and on a value of the mesh: each leads
#                        the shape, as the driver on a modifier's number does, and is named with where it sits
#   the thing itself     a modifier of the weight that reads the marks, an object of the SAME thing (the arm carries
#                        both, and a channel leads the arm): in no list: where the thing's own objects are is
#                        followed already, and is not its shape
#   more than eight      with every channel on nine things lead the shape: the list has eight of them, the count is nine
# The file is the one of the rows above with these three things added, read back as made.
MORE5 = r"""
import sys
import json
import bpy
out = sys.argv[sys.argv.index('--') + 1]
sc = bpy.context.scene
weight, marks = (bpy.data.objects[n] for n in ('BOB_weight', 'BOB_marks'))


def driven(idb, path):                                 # a driver on `path` of `idb` from the scene's number that a channel leads
    fc = idb.driver_add(path)
    var = fc.driver.variables.new()
    var.name, var.type = 'v', 'SINGLE_PROP'
    var.targets[0].id_type = 'SCENE'
    var.targets[0].id, var.targets[0].data_path = sc, '["carry"]'
    fc.driver.expression = '0.001 * v'


kb = weight.shape_key_add(name='dent')                 # a second key of the weight's shape keys: a driver sets its value
kb.data[1].co = tuple(c - 0.05 for c in kb.data[1].co)
driven(weight.data.shape_keys, 'key_blocks["dent"].value')
weight.data['lean'] = 0.0                              # a second value of its mesh: a driver sets it
driven(weight.data, '["lean"]')
mod = weight.modifiers.new('SELF', 'HOOK')             # a modifier of the weight that reads the marks: an object of the thing itself
mod.object = marks
bpy.ops.wm.save_as_mainfile(filepath=out + '/shaped2.blend')
bpy.ops.wm.open_mainfile(filepath=out + '/shaped2.blend')                  # the file as made, read back
weight, marks = (bpy.data.objects[n] for n in ('BOB_weight', 'BOB_marks'))
drivers = lambda idb: sorted(fc.data_path for fc in idb.animation_data.drivers) if idb.animation_data is not None else []


def above(ob):                                         # what carries it, one upon the other
    return [] if ob.parent is None else [ob.parent.name] + above(ob.parent)


made = dict(key_drivers=drivers(weight.data.shape_keys), mesh_drivers=drivers(weight.data), keys=[k.name for k in weight.data.shape_keys.key_blocks],
            mods=[[m.name, m.type, getattr(getattr(m, 'object', None), 'name', None)] for m in weight.modifiers],
            hook_points={m.name: len(m.vertex_indices) for m in weight.modifiers if m.type == 'HOOK'},
            above={o.name: above(o) for o in (weight, marks)})
with open(out + '/made5.json', 'w') as f:
    json.dump(made, f)
"""
script5 = root / 'more5.py'
script5.write_text(MORE5)
p = subprocess.run([exe, '-b', '--disable-autoexec', str(more / 'shaped.blend'), '--python-exit-code', '1', '-P', str(script5), '--', str(more)],
                   capture_output=True, text=True, timeout=600)
assert p.returncode == 0 and all((more / n).is_file() for n in ('shaped2.blend', 'made5.json')), (p.stdout + p.stderr)[-1500:]
made5 = json.loads((more / 'made5.json').read_text())
assert [x.replace("'", '"') for x in made5['key_drivers']] == ['key_blocks["dent"].value'] and [x.replace("'", '"') for x in made5['mesh_drivers']] == ['["lean"]'], made5
assert made5['keys'] == ['Basis', 'bulge', 'dent'] and made5['mods'] == [['PUSH', 'DISPLACE', None], ['HOOK', 'HOOK', 'OTHER'], ['SELF', 'HOOK', 'BOB_marks']], made5
assert made5['hook_points'] == dict(HOOK=0, SELF=0) and 'ARM' in made5['above']['BOB_marks'] and 'ARM' in made5['above']['BOB_weight'], made5      # the arm carries both
BY_DRIVER = ['BOB_weight: driver of key_blocks["dent"].value from %s["carry"] (channel carry), on its shape keys KEYS_BOB' % SCENE,
             'BOB_weight: driver of ["lean"] from %s["carry"] (channel carry), on its geometry %s' % (SCENE, MESH)]
row, tr = track_of('shaped2_carry', 'shaped2.blend', channels=('cam', 'swing', 'carry'), **shaped)      # the scene's number alone: three drivers, each where it sits
assert sorted(tr['channels']['applied']) == ['cam', 'carry', 'swing'] and not tr['channels']['not_found'], tr['channels']
assert sorted(row['shaped_by']) == sorted(BY['carry'] + BY_DRIVER) and row['shaped_by_n'] == 3, row['shaped_by']
assert not any('SELF' in x for x in row['shaped_by']) and 'ARM' in row['moved_by'], (row['shaped_by'], row['moved_by'])       # the arm moves the marks, and SELF reads them
row, tr = track_of('shaped2_none', 'shaped2.blend', **shaped)                 # the number's channel held back: the drivers read nothing the data leads
assert row['shaped_by'] == [] and row['shaped_by_n'] == 0 and row['moved_by'] == ['ARM'], (row['shaped_by'], row['moved_by'])
row, tr = track_of('shaped2_other', 'shaped2.blend', channels=('cam', 'swing', 'other'), **shaped)      # a modifier that reads ANOTHER thing the data moves is in the list, SELF is not
assert sorted(row['shaped_by']) == sorted(BY['other']) and row['shaped_by_n'] == 2, row['shaped_by']
NINE = [x for v in BY.values() for x in v] + BY_DRIVER
row, tr = track_of('shaped2_all', 'shaped2.blend', channels=('cam', 'swing') + tuple(BY), **shaped)
assert sorted(tr['channels']['applied']) == sorted(('cam', 'swing') + tuple(BY)) and not tr['channels']['not_found'], tr['channels']
assert len(NINE) == 9 and row['shaped_by_n'] == 9 and len(row['shaped_by']) == 8 and len(set(row['shaped_by'])) == 8 and all(x in NINE for x in row['shaped_by']), (
    row['shaped_by_n'], row['shaped_by'])
print('what leads a thing\'s shape, four more places: a driver on a shape key and one on the mesh (%s); a modifier that reads the thing\'s own object: in no list; '
      'nine things: %d named, the count %d' % ('; '.join(x.split(' from ')[0] for x in BY_DRIVER), len(row['shaped_by']), row['shaped_by_n']))
print('proof_moved: ok, with four more places of what leads a shape (%.0f s)' % (time.time() - t0))
# ---------------------------------------------------------------- four more places of what the data moves, and through what
#   a part of a led      a channel leads the colour of an empty. An empty whose driver reads one component of that
#   property             colour by its letter (`color.r`: a part of the led property, and no index at its end) is
#                        another thing the data moves. Not moved: an empty whose driver reads the same of an empty no
#                        channel leads, and one whose driver reads another property of the led empty
#   how far apart, how   an empty whose driver reads how far apart two things are, the SECOND of which a channel moves,
#   turned               and one whose driver reads how two things are turned against each other, the first of which
#                        the arm carries: each is another thing the data moves. Not moved: an empty whose driver reads
#                        how far apart two things are that nothing moves
#   one part, two        a second thing the contract names: two objects of ONE mesh, a value of which a channel leads.
#   objects              The data moves it through ONE part: that channel, named once, although it comes through both
#                        objects (the mesh owns it with each of the two: two entries of `moved_by`)
#   an input handed to   a modifier of nodes has no pointer of its own to the objects it was handed: it keeps them under
#   a modifier           its own keys. Handed the empty of the channel `other` it leads the weight's shape and is named;
#                        handed an empty nothing moves, or the marks (an object of the thing itself), it is in no list
# Two files: the one of the drivers above with the empties and the two objects added, and the one of the shapes
# above with the three modifiers added; each read back as made, the drivers with what they set at frame 21.
MORE6 = r"""
import sys
import json
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
out = sys.argv[sys.argv.index('--') + 1]
sc = bpy.context.scene
weight, other = bpy.data.objects['BOB_weight'], bpy.data.objects['OTHER']


def empty(name, x, y):
    ob = bpy.data.objects.new(name, None)
    sc.collection.objects.link(ob)
    ob.location = (x, y, 0.4)
    return ob


def driven(ob, kind, *ids, path=None):                 # a driver of where it is, along x, from one variable of that kind
    fc = ob.driver_add('location', 0)
    var = fc.driver.variables.new()
    var.name, var.type = 'v', kind
    for t, idb in zip(var.targets, ids):
        t.id = idb
    if path:
        var.targets[0].data_path = path
    fc.driver.expression = '%r + 0.01 * v' % float(ob.location[0])           # it stays about where it is


tint, plain, still = empty('TINT', -3.0, 15.0), empty('PLAIN', 3.0, 15.0), empty('STILL', 0.0, 15.0)
tint['tone'] = 0.5                                     # another property of the empty whose colour a channel leads
driven(empty('SHADE', -3.0, 16.0), 'SINGLE_PROP', tint, path='color.r')        # one component of the led colour, by its letter
driven(empty('PALE', 3.0, 16.0), 'SINGLE_PROP', plain, path='color.r')         # the same of an empty no channel leads
driven(empty('OFFKEY', 0.0, 16.0), 'SINGLE_PROP', tint, path='["tone"]')       # another property of the led empty
driven(empty('APART', -3.0, 17.0), 'LOC_DIFF', still, other)                   # how far apart: the second is the empty of the channel `other`
driven(empty('TURNED', 0.0, 17.0), 'ROTATION_DIFF', weight, still)             # how turned against each other: the arm carries the first
driven(empty('STILL_APART', 3.0, 17.0), 'LOC_DIFF', still, plain)              # how far apart two things are that nothing moves
sc.frame_set(21)                                       # two objects of one mesh, in the picture of frame 21 and away from the thing
dg = bpy.context.evaluated_depsgraph_get()
eye = sc.camera.evaluated_get(dg)
cam = eye.matrix_world.copy()
obs = [bpy.data.objects[n].evaluated_get(dg) for n in ('BOB_weight', 'BOB_marks')]
mid = sum((o.matrix_world @ (sum((Vector(c) for c in o.bound_box), Vector()) / 8.0) for o in obs), Vector()) / len(obs)
right, up = cam.to_3x3().col[0].normalized(), cam.to_3x3().col[1].normalized()
tr_, br_, bl_, tl_ = (Vector(c) for c in eye.data.view_frame(scene=sc))      # the corners of the picture, as the camera has them
depth = -(cam.inverted() @ mid).z                      # how far before the camera the thing's middle is


def shown_at(u, v):                                    # the point the picture shows at (u, v) of its width and height, as far away as the thing
    c = bl_ + (br_ - bl_) * u + (tl_ - bl_) * v
    return cam @ (c * (depth / -c.z))


here = world_to_camera_view(sc, eye, mid)
u, v = max(((a, b) for a in (0.25, 0.75) for b in (0.25, 0.75)), key=lambda q: (q[0] - here.x) ** 2 + (q[1] - here.y) ** 2)      # the quarter farthest from the thing
half = 0.03 * (shown_at(1.0, v) - shown_at(0.0, v)).length                 # 0.03 of the picture's width
me = bpy.data.meshes.new('TWINNED')
me.from_pydata([tuple(right * -half), tuple(right * half), tuple(up * half)], [], [(0, 1, 2)])
me['swell'] = 0.0
for name, side in (('TWIN_a', -0.06), ('TWIN_b', 0.06)):
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.location = shown_at(u + side, v)
bpy.ops.wm.save_as_mainfile(filepath=out + '/driven2.blend')
bpy.ops.wm.open_mainfile(filepath=out + '/driven2.blend')                  # the file as made, read back
sc = bpy.context.scene
sc.frame_set(21)
dg = bpy.context.evaluated_depsgraph_get()
made = dict(drivers={}, valid={}, at={})
for name in ('SHADE', 'PALE', 'OFFKEY', 'APART', 'TURNED', 'STILL_APART'):
    ob = bpy.data.objects[name]
    fc = ob.animation_data.drivers[0]
    var = fc.driver.variables[0]
    made['drivers'][name] = [var.type, [getattr(t.id, 'name', None) for t in var.targets], str(var.targets[0].data_path)]
    made['valid'][name] = bool(fc.driver.is_valid)
    made['at'][name] = float(ob.evaluated_get(dg).location[0])             # what the driver sets at this frame
made['twins'] = {o.name: o.data.name for o in bpy.data.objects if o.name.startswith('TWIN')}
made['twins_seen'] = {o.name: [round(float(x), 4) for x in world_to_camera_view(sc, sc.camera.evaluated_get(dg), o.evaluated_get(dg).matrix_world.translation)]
                      for o in bpy.data.objects if o.name.startswith('TWIN')}       # where the picture of frame 21 shows them, and how far before the camera
made['thing_seen'] = [round(float(x), 4) for x in world_to_camera_view(sc, sc.camera.evaluated_get(dg), sum((bpy.data.objects[n].evaluated_get(dg).matrix_world.translation for n in ('BOB_weight', 'BOB_marks')), Vector()) / 2.0)]
made['users'] = int(bpy.data.meshes['TWINNED'].users)
made['keyed'] = {n: bool(bpy.data.objects[n].animation_data is not None and bpy.data.objects[n].animation_data.action is not None) for n in ('TINT', 'PLAIN', 'STILL')}

bpy.ops.wm.open_mainfile(filepath=out + '/shaped.blend')                   # three modifiers of nodes on the weight, each handed an object
sc = bpy.context.scene
weight, marks, other, rests = (bpy.data.objects[n] for n in ('BOB_weight', 'BOB_marks', 'OTHER', 'RESTS'))
ng = bpy.data.node_groups.new('HANDED', 'GeometryNodeTree')                # the geometry goes through as it is; the object is an input
ng.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
ng.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
sock = ng.interface.new_socket(name='Thing', in_out='INPUT', socket_type='NodeSocketObject')
n_in, n_out = ng.nodes.new('NodeGroupInput'), ng.nodes.new('NodeGroupOutput')
ng.links.new(n_in.outputs[0], n_out.inputs[0])
for name, what in (('NODES', other), ('NODES2', rests), ('NODES3', marks)):
    mod = weight.modifiers.new(name, 'NODES')
    mod.node_group = ng
    mod[sock.identifier] = what
bpy.ops.wm.save_as_mainfile(filepath=out + '/shaped3.blend')
bpy.ops.wm.open_mainfile(filepath=out + '/shaped3.blend')                  # the file as made, read back
weight = bpy.data.objects['BOB_weight']
made['nodes'] = [[m.name, m.node_group.name, sorted(m[k].name for k in m.keys() if isinstance(m[k], bpy.types.Object)),
                  sorted(p.identifier for p in m.bl_rna.properties if p.type == 'POINTER' and isinstance(getattr(m, p.identifier, None), bpy.types.Object))]
                 for m in weight.modifiers if m.type == 'NODES']
made['mods'] = [[m.name, m.type] for m in weight.modifiers]
with open(out + '/made6.json', 'w') as f:
    json.dump(made, f)
"""
script6 = root / 'more6.py'
script6.write_text(MORE6)
p = subprocess.run([exe, '-b', '--disable-autoexec', str(more / 'driven.blend'), '--python-exit-code', '1', '-P', str(script6), '--', str(more)],
                   capture_output=True, text=True, timeout=600)
assert p.returncode == 0 and all((more / n).is_file() for n in ('driven2.blend', 'shaped3.blend', 'made6.json')), (p.stdout + p.stderr)[-1500:]
made6 = json.loads((more / 'made6.json').read_text())
assert made6['drivers'] == dict(SHADE=['SINGLE_PROP', ['TINT'], 'color.r'], PALE=['SINGLE_PROP', ['PLAIN'], 'color.r'], OFFKEY=['SINGLE_PROP', ['TINT'], '["tone"]'],
                                APART=['LOC_DIFF', ['STILL', 'OTHER'], ''], TURNED=['ROTATION_DIFF', ['BOB_weight', 'STILL'], ''],
                                STILL_APART=['LOC_DIFF', ['STILL', 'PLAIN'], '']), made6['drivers']
assert all(made6['valid'].values()) and len(made6['valid']) == 6, made6['valid']                    # Blender reads each of them
want_at = dict(SHADE=-3.0 + 0.01 * 1.0, PALE=3.0 + 0.01 * 1.0, OFFKEY=0.0 + 0.01 * 0.5, APART=-3.0 + 0.01 * float(np.hypot(3.0, 9.0)), STILL_APART=3.0 + 0.01 * 3.0)
assert all(abs(made6['at'][n_] - x) < 1e-4 for n_, x in want_at.items()), (made6['at'], want_at)      # `color.r` is the colour's first number (1), as Blender reads it
assert abs(made6['at']['TURNED']) < 0.05 and made6['keyed'] == dict(TINT=False, PLAIN=False, STILL=False), (made6['at'], made6['keyed'])
assert made6['twins'] == dict(TWIN_a='TWINNED', TWIN_b='TWINNED') and made6['users'] == 2, (made6['twins'], made6['users'])
assert all(0.1 < x < 0.9 and 0.1 < y < 0.9 and z > 0 for x, y, z in made6['twins_seen'].values()) and len(made6['twins_seen']) == 2, made6['twins_seen']     # both in the picture
assert all(abs(x - made6['thing_seen'][0]) > 0.15 or abs(y - made6['thing_seen'][1]) > 0.15 for x, y, z in made6['twins_seen'].values()), (made6['twins_seen'], made6['thing_seen'])
assert made6['nodes'] == [['NODES', 'HANDED', ['OTHER'], []], ['NODES2', 'HANDED', ['RESTS'], []], ['NODES3', 'HANDED', ['BOB_marks'], []]], made6['nodes']    # no pointer of its own
assert made6['mods'] == [['PUSH', 'DISPLACE'], ['HOOK', 'HOOK'], ['NODES', 'NODES'], ['NODES2', 'NODES'], ['NODES3', 'NODES']], made6['mods']
shutil.copytree(more / 'data_shaped', more / 'data_more')
arrays.update(c_tint=0.5 + 0.4 * np.sin(2 * np.pi * 0.6 * s), c_twin=0.3 * np.sin(2 * np.pi * 0.9 * s))
with open(more / 'data_more' / 'channels.npz', 'wb') as f:
    np.savez(f, **arrays)
con6 = json.loads(json.dumps(con))
con6['data']['channels'] += [dict(name='tint', kind='value', to='TINT', path='color', index=0, what='the red of the empty\'s colour'),
                             dict(name='twin', kind='value', to='meshes:TWINNED', path='["swell"]', what='a value of the mesh the two objects share')]
(more / 'contracts_more.json').write_text(json.dumps(con6, indent=1))
con7 = json.loads(json.dumps(con6))                    # the same, and the contract names the two objects of one mesh as a second thing
shot7 = next(s_ for s_ in con7['shots'] if s_['id'] == 'S2')
shot7['targets'] = list(shot7['targets']) + [dict(part='TWIN', what='two objects of one mesh')]
(more / 'contracts_twin.json').write_text(json.dumps(con7, indent=1))
more6 = dict(contracts='contracts_more.json', data='data_more')

# how far apart two things are, and how they are turned against each other
row, tr = track_of('more_plain', 'driven2.blend', **more6)
assert row['others'] == ['RIDES', 'TURNED', 'WATCHES'] and row['others_n'] == 3, row['others']        # the arm carries the weight, and a channel leads the arm
row, tr = track_of('more_other', 'driven2.blend', channels=('cam', 'swing', 'other'), **more6)
assert row['others'] == ['APART', 'ASIDE', 'OTHER', 'RIDES', 'TURNED', 'WATCHES'] and row['others_n'] == 6, row['others']
assert 'STILL_APART' not in row['others'] and row['moved_by'] == ['ARM'] and row['moved_parts'] == ['ARM: channel swing'], (row['others'], row['moved_by'], row['moved_parts'])
said_apart = ', '.join(row['others'])

# a part of a led property
row, tr = track_of('more_tint', 'driven2.blend', channels=('cam', 'swing', 'tint'), **more6)
assert sorted(tr['channels']['applied']) == ['cam', 'swing', 'tint'] and not tr['channels']['not_found'], tr['channels']
assert row['others'] == ['RIDES', 'SHADE', 'TINT', 'TURNED', 'WATCHES'] and row['others_n'] == 5, row['others']
assert not any(n_ in row['others'] for n_ in ('PALE', 'OFFKEY', 'PLAIN')) and row['moved_by'] == ['ARM'], (row['others'], row['moved_by'])
print('four more places: a driver that reads `color.r` of a led colour: the others are %s; one that reads how far apart or how turned two things are: %s' % (
    ', '.join(row['others']), said_apart))


# one part through two objects
def named_of(name, blend, channels, contracts, data):
    """The track of three frames of a copy of the scene whose contract names two things: ({what: row}, the track)."""
    tr = proofs.predict(more / blend, more / data, more / contracts, 'S2', root / ('%s.json' % name), frames=[20, 21, 22], channels=list(channels),
                        exposed=True, log=lambda *a: None)
    return {r['what']: r for r in tr['regions'] if str(r['what']).startswith('target')}, tr


rows, tr = named_of('twin', 'driven2.blend', ('cam', 'swing', 'twin'), 'contracts_twin.json', 'data_more')
assert sorted(tr['channels']['applied']) == ['cam', 'swing', 'twin'] and not tr['channels']['not_found'] and sorted(rows) == ['target BOB', 'target TWIN'], (tr['channels'], sorted(rows))
twin, bob = rows['target TWIN'], rows['target BOB']
assert twin['moved_parts_n'] == 1 and twin['moved_parts'] in (['TWIN_a: channel twin'], ['TWIN_b: channel twin']), twin['moved_parts']       # the channel once
assert sorted(twin['moved_by']) == ['TWIN_a: TWINNED', 'TWIN_b: TWINNED'] and twin['moved_by_n'] == 2, twin['moved_by']                 # the mesh, with each object
assert not any(str(n_).startswith('TWIN') for n_ in twin['others']) and 'ARM' in twin['others'], twin['others']
assert bob['others'] == ['RIDES', 'TURNED', 'TWIN_a', 'TWIN_b', 'WATCHES'] and bob['moved_parts'] == ['ARM: channel swing'] and bob['moved_parts_n'] == 1, (bob['others'], bob['moved_parts'])
rows, tr = named_of('twin0', 'driven2.blend', ('cam', 'swing'), 'contracts_twin.json', 'data_more')        # its channel held back: no part and no owner
twin0 = rows['target TWIN']
assert twin0['moved_parts'] == [] and twin0['moved_parts_n'] == 0 and twin0['moved_by'] == [] and twin0['moved_by_n'] == 0, (twin0['moved_parts'], twin0['moved_by'])
print('four more places: two objects of one mesh that a channel leads: one part (%s), through %s' % (twin['moved_parts'][0], ' and '.join(sorted(twin['moved_by']))))

# an input handed to a modifier
HANDED = 'BOB_weight: its modifier NODES reads OTHER, which the data moves'
row, tr = track_of('shaped3_other', 'shaped3.blend', channels=('cam', 'swing', 'other'), **shaped)
assert sorted(tr['channels']['applied']) == ['cam', 'other', 'swing'] and not tr['channels']['not_found'], tr['channels']
assert sorted(row['shaped_by']) == sorted(BY['other'] + [HANDED]) and row['shaped_by_n'] == 3, row['shaped_by']
assert not any(n_ in x for x in row['shaped_by'] for n_ in ('NODES2', 'NODES3', 'RESTS')), row['shaped_by']
row, tr = track_of('shaped3_none', 'shaped3.blend', **shaped)                 # the empty's channel held back: handed or not, nothing leads the shape
assert row['shaped_by'] == [] and row['shaped_by_n'] == 0 and row['moved_by'] == ['ARM'], (row['shaped_by'], row['moved_by'])
print('four more places: a modifier handed an object the data moves: %s; handed one that rests or the thing\'s own object: in no list' % HANDED)
print('proof_moved: ok, with four more places of what the data moves and through what (%.0f s)' % (time.time() - t0))
