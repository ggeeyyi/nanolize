# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A thing followed by its geometry as it is evaluated (config `proof_geometry`; kit/prooftrack.py --exposed
--geometry; kit/proofs.py picture_exposed()). Blender on the CPU, no GPU.

    python proof_geometry.py TREE        exit 0 = pass

Without the key a thing is followed by the placement of its objects: a thing whose SHAPE the data leads stands on
the data's side. With the key the place of a named thing is the middle of the box of its evaluated geometry at every
state, a point rides the evaluated surface it was met on, and every modifier is on exactly when the render has it
on; an object is followed so exactly where the data's side moves a corner of its box in the object's own axes.

The scene of proof_picture.py (a camera on a mount the data moves, a weight on an arm the data swings; the contract
names the weight, which is two objects), and seventeen files made of it here and read back before anything is held.
In the seventeen the arm stands (its keys are taken away, the contract has no channel on it): nothing moves the weight but
what a file adds, under the camera that travels.
  the scene     as it is: the data moves the weight by where its objects are; no shape of it changes
  still         the arm stands: the data moves the camera alone
  led           both meshes of the weight get a shape key that moves every point 0.35 m along the mesh's own z; its
                value is keyed from the data, and a channel leads it
  placed        no shape key: the two OBJECTS are moved 0.35 m times the same value along the same axis by a
                channel on their own place. The same body does the same thing, by its placement
  late          as `led`, the keys of the shape one frame late (the data is the true one)
  viewport      as `led`, with a modifier that moves the mesh, ON in viewports and OFF in the render
  render        the same modifier OFF in viewports and ON in the render
  wide          a shape key that makes each mesh 1.6 times as large about the middle of its own box, keyed from the
                data and led by the same channels: the corners of the box move, its middle stands
  widestill     as `wide`, and the mount's keys taken away: the camera stands (its contract has no channel on it)
  less          as `wide`, each mesh 1.06 times as large: the corners of the box move, and the window that goes
                along the path of its object still shows the thing
  floor1 to 5   as `wide`, each mesh 1.000485 to 1.000605 times as large, a step of 0.00003: the data's side moves
                a corner of the box a little under 0.02 px in the first and a little over it in the last
  bent          as `led`, the camera given the lens of the kit's action camera: a lens that bends lines
  lostgrid      no shape key: the boxes of the floor (five objects of no named thing, on which points of the grid
                lie) are each set in a row as long as the data says, as the weight is in `lost`
  lost          no shape key: a modifier that sets copies of the weight in a row, a copy more for every 0.25 m of
                the row's length; the length is keyed from the data, and a channel leads it. The box grows by
                the data, and the surface is made anew with another count of points
What is held, each from both sides (the key absent, the key on):
  the scene,    the track with the key is the track without it, entry for entry, but for what the key adds by name
  still         (`geometry`); nothing is followed by its geometry
  led           without the key the row is `still`'s row (the shape moves nothing: the data's side has the thing
                standing where its object is); with it the row is `placed`'s row without the key: the middle, the
                window and the steps of the points on its surface. The points go with the place (a row whose
                middle travels and whose points stand is at odds with itself)
  late          with the key the file's side is off the data's side; without it the two are one
  a shape the   `led` read with a contract that has no channel on the shape keys: the file alone changes the
  file alone    shape. It is told (`beside`) and not followed: the row is the row without the key. And with a
  moves         channel on the keys of ONE of the two objects: the other's shape is the file's alone, and the thing
                is followed by its placement as a whole
  the switches  viewport: with the key the row is `led`'s row (one switch brought over); render: the thing is where
                the modifier puts it, on both sides alike
  a shape that  `wide`: followed (the box changes by the data): the middle is `still`'s, the window grows and
  changes about the points on the surface go apart. The check has nothing of it to hold to the data (the middle does not
  its middle    move by itself): the row stays "cannot be told", `shape_led`, owed, with what the key followed added.
                Under the camera that stands (`widestill`) the row reads the thing from the points on its
                surface in the box that stands; they go apart as the shape grows, and the row says that there is
                no one motion to hold the picture to: no verdict, owed
  what is seen  `led`: how much of the thing is seen, its outline and how deep its outline lies are taken around
  of it         the place the key gives: they are those of the same body moved by its placement, ray by ray (the
                key absent, the outline is taken around where the thing is not)
  a surface     `lost`: the data moves the corners of the box, and a point met on the surface cannot be found
  made anew     again on a surface of another count: told (`lost`) and not followed; the track is the track
                without the key. The check says so in the row's words (`shape_led`, owed)
  the floor     `floor1` to `floor5`: an object is followed where the data's side moves a corner of its box 0.02
                px. The ladder says where it stands (each step moves the corner farther; the nearest step under
                the floor is over 0.0175 px and the nearest over it under 0.0225 px: the test fails where it does
                not), and every step under the floor is not followed (nothing told as the file's alone; the
                track of the nearest is the track without the key), every step over it is. A floor moved past
                the nearest step on either side turns that step; one moved by less is not seen
  a lens that   `bent`: nothing is followed by its geometry through a lens this check does not follow: the track
  bends lines   with the key is the track without it, with one note more that says so, and no word of the key
  a surface     `lostgrid`: an object of no named thing whose surface is made anew does not ride its geometry:
  made anew     the track is the track without the key and names no object that rides
  under the grid
  the box a     NOT MADE, and printed so: with the key a region of a named thing is taken from the box of the
  region is     evaluated object, without it from the box the object gives of itself. Blender keeps the two one
  taken from    box in the process that reads them; that is read back on every file made here (every frame, the
                switches as the file has them and as the render has them), and where they were ever apart the
                test fails and says that the row is owed
  the check     kit/proofs.py picture() on rendered frames of `led` and of `late` with their own files: with the
                key the named row is led, `by_geometry` and not `shape_led`; the right film does not fail and the
                late one is "moved by something else"; without it both are `shape_led` and carry no word of the
                key (what such a row reads beside that flag is not this key's and is not held here). And `wide`,
                `widestill`, and `led` with a channel on one object's keys alone (not followed: the row says the
                file alone changes the other's shape, `shape_led`, owed), and `lost`
  what is       `less`, the picture a frame late (every frame shows what the file renders a frame before): the
  withheld      named row fails by time, size or place. With the key absent the thing is `shape_led` and the
                failure is withheld, in the words of that rule; so it is of the key's own track with every word
                of the key taken off it (the same paths: nothing but the key's word differs). With the key on the
                thing is followed (still `shape_led`: its middle stands) and its failure STANDS, `withheld`
                empty; with "proof_place" as well the same; and so on `wide`. A thing the key does not follow
                (a channel on one object's keys alone) is withheld with both keys as with "proof_place" alone.
                The right film of `less` fails nowhere and has nothing withheld, the key absent or on
  the key       its way from a run's config to the task's list, written only where it is asked for; from the
                task's list to the tracker (kit/proofs.py all_of() on the rendered frames of `led`: the track it
                writes and the row it gives are by the geometry with the key in the list and not without);
                predict() passes it only with `exposed`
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
SHOT, BEFORE, FRAMES = 'S2', 24, 48
FAR = 0.35                                             # m: how far the shape key moves every point, along the mesh's own z
LADDER = (1.000485, 1.000515, 1.000545, 1.000575, 1.000605)      # times as large about its middle: the data moves a corner of the box about 0.02 px
FLOORS = ['floor%d' % n_ for n_ in range(1, len(LADDER) + 1)]
STEP = 0.25                                            # m: the row of copies gets a copy more for every STEP of its length
USE = list(range(6, 43))                               # the frames the tracker is asked for

MAKE = r'''
import sys
import json
import bpy
import numpy as np
args = sys.argv[sys.argv.index('--') + 1:]
out, before, frames, far, step = args[0], int(args[1]), int(args[2]), float(args[3]), float(args[4])
kit, ladder = args[5], [float(x) for x in args[6].split(',')]
src = bpy.data.filepath
z = np.load(out + '/data/channels.npz')
rate, t0, slide = float(z['rate']), float(z['t0']), z['c_slide']


def at(a, t):
    x = min(max((t - t0) * rate, 0.0), len(a) - 1.0)
    i = min(int(x), len(a) - 2)
    return float(a[i] * (1 - (x - i)) + a[i + 1] * (x - i))


def linear(idb):
    ad = idb.animation_data
    curves = []
    slot = getattr(ad, 'action_slot', None)
    if slot is not None and hasattr(ad.action, 'layers'):
        for layer in ad.action.layers:
            for strip in layer.strips:
                bag = strip.channelbag(slot)
                if bag is not None:
                    curves += list(bag.fcurves)
    else:
        curves = list(ad.action.fcurves)
    for fc in curves:
        for k in fc.keyframe_points:
            k.interpolation = 'LINEAR'


def every_quarter(put, lag=0.0):                       # as the scene keys its own channels: at every quarter of a frame, from the data
    for q in range(-4, 4 * (frames + 1) + 1):
        f = 1 + q / 4.0
        put(at(slide, (before + f - lag - 1) / 24.0), f)


def keys(ob, name, to):
    ob.shape_key_add(name='Basis')
    kb = ob.shape_key_add(name='slide')
    cs = [p.co.copy() for p in kb.data]
    mid = [0.5 * (min(c[i] for c in cs) + max(c[i] for c in cs)) for i in range(3)]      # the middle of the mesh's own box
    for p, c in zip(kb.data, cs):
        p.co = to(c, mid)
    ob.data.shape_keys.name = name
    return kb


along = lambda c, mid: (c[0], c[1], c[2] + far)        # every point the same way: the box moves as it is
about = lambda c, mid: tuple(mid[i] + 1.6 * (c[i] - mid[i]) for i in range(3))      # away from the middle: the box grows where it is
little = lambda c, mid: tuple(mid[i] + 1.06 * (c[i] - mid[i]) for i in range(3))    # the same, a little: the window of its object still shows it


def keyed(kb, lag=0.0):
    def put(v, f):
        kb.value = v
        kb.keyframe_insert('value', frame=f)
    every_quarter(put, lag)
    linear(kb.id_data)


def state():
    """What a file holds, read back from the file itself."""
    obs = [bpy.data.objects[n] for n in ('BOB_weight', 'BOB_marks')]
    moved = lambda idb: bool(idb is not None and idb.animation_data is not None and idb.animation_data.action is not None)
    return dict(arm=moved(bpy.data.objects['ARM']), mount=moved(bpy.data.objects['MOUNT']), turn=round(float(bpy.data.objects['ARM'].rotation_euler[1]), 6),
                lens=str(bpy.context.scene.camera.data.type),
                basis={o.name: [round(float(v), 6) for row in o.matrix_basis.to_3x3() for v in row] for o in obs},
                keys={o.name: getattr(o.data.shape_keys, 'name', None) for o in obs},
                blocks={o.name: [b.name for b in o.data.shape_keys.key_blocks] if o.data.shape_keys else [] for o in obs},
                keyed={o.name: [moved(o), moved(o.data.shape_keys)] for o in obs},
                mods={o.name: [[m.name, bool(m.show_viewport), bool(m.show_render)] for m in o.modifiers] for o in obs},
                place={o.name: [round(float(v), 6) for v in o.location] for o in obs})


def evaluated():
    """Of the open file, at every frame: how many points each of the two meshes has as evaluated, and how far the box an
    object gives of itself is from the box of the evaluated object (as the file is, then with every modifier's switch
    as the render has it). Nothing of it is saved."""
    obs = [bpy.data.objects[n] for n in ('BOB_weight', 'BOB_marks')]
    tones = [o for o in bpy.data.objects if o.name.startswith('FLOOR_boxes')]
    counts, apart, n, rows = {o.name: set() for o in obs}, 0.0, 0, {o.name: set() for o in tones}
    for turn in (0, 1):
        if turn:
            for o in obs:
                for m in o.modifiers:
                    m.show_viewport = m.show_render
        for f in range(1, frames + 1):
            bpy.context.scene.frame_set(f)
            dg = bpy.context.evaluated_depsgraph_get()
            for o in obs:
                oe = o.evaluated_get(dg)
                if not turn:
                    counts[o.name].add(len(oe.data.vertices))
                apart = max(apart, max(abs(float(a) - float(b)) for p, q in zip(o.bound_box, oe.bound_box) for a, b in zip(p, q)))
                n += 1
            if turn:                                   # (and how many points the boxes of the floor have, object by object)
                for o in tones:
                    rows[o.name].add(len(o.evaluated_get(dg).data.vertices))
    return dict(counts={k: sorted(v) for k, v in counts.items()}, box_apart=apart, box_readings=n, tone={k: sorted(v) for k, v in rows.items()})


def save(name):
    bpy.ops.wm.save_as_mainfile(filepath=out + '/' + name, copy=True)


made = dict(scene=state())
arm = bpy.data.objects['ARM']                          # in every file made here the arm stands: nothing moves the weight but what a file adds
arm.animation_data_clear()
arm.rotation_euler[1] = 0.0
save('still.blend')
src = out + '/still.blend'
weight, marks = bpy.data.objects['BOB_weight'], bpy.data.objects['BOB_marks']
kw, km = keys(weight, 'KEYS_W', along), keys(marks, 'KEYS_M', along)
keyed(kw)
keyed(km)
save('led.blend')
mod = weight.modifiers.new('ASIDE', 'DISPLACE')        # moves every point of the weight 0.5 m along the mesh's own x
mod.direction, mod.strength, mod.mid_level = 'X', 0.5, 0.0
mod.show_viewport, mod.show_render = True, False
save('viewport.blend')
mod.show_viewport, mod.show_render = False, True
save('render.blend')
weight.modifiers.remove(mod)
for kb in (kw, km):
    kb.id_data.animation_data_clear()
    keyed(kb, lag=1.0)
save('late.blend')
bpy.ops.wm.open_mainfile(filepath=src)                 # the scene again: a shape that grows about its middle
for name, kname in (('BOB_weight', 'KEYS_W'), ('BOB_marks', 'KEYS_M')):
    keyed(keys(bpy.data.objects[name], kname, about))
save('wide.blend')
bpy.data.objects['MOUNT'].animation_data_clear()       # and the same under a camera that stands
save('widestill.blend')
bpy.ops.wm.open_mainfile(filepath=src)                 # the scene again: a shape that grows a little about its middle
for name, kname in (('BOB_weight', 'KEYS_W'), ('BOB_marks', 'KEYS_M')):
    keyed(keys(bpy.data.objects[name], kname, little))
save('less.blend')
for n_, k in enumerate(ladder, 1):                     # and so little that the data moves a corner of the box about as far as the floor
    bpy.ops.wm.open_mainfile(filepath=src)
    for name, kname in (('BOB_weight', 'KEYS_W'), ('BOB_marks', 'KEYS_M')):
        keyed(keys(bpy.data.objects[name], kname, lambda c, mid, k=k: tuple(mid[i] + k * (c[i] - mid[i]) for i in range(3))))
    save('floor%d.blend' % n_)
bpy.ops.wm.open_mainfile(filepath=src)                 # the scene again, without shape keys: the objects themselves are moved
for name in ('BOB_weight', 'BOB_marks'):
    ob = bpy.data.objects[name]

    def put(v, f, ob=ob, rest=float(ob.location[2])):
        ob.location[2] = rest + far * v
        ob.keyframe_insert('location', index=2, frame=f)
    every_quarter(put)
    linear(ob)
save('placed.blend')
bpy.ops.wm.open_mainfile(filepath=src)                 # the scene again: a row of copies of the weight, as long as the data says
weight = bpy.data.objects['BOB_weight']
mod = weight.modifiers.new('ROW', 'ARRAY')             # a copy more for every `step` m of its length: another surface, with another count of points
mod.fit_type, mod.use_relative_offset, mod.use_constant_offset, mod.constant_offset_displace = 'FIT_LENGTH', False, True, (0.0, 0.0, step)


def put(v, f):
    mod.fit_length = step * (0.3 + 2.4 * v)
    mod.keyframe_insert('fit_length', frame=f)


every_quarter(put)
linear(weight)
save('lost.blend')
bpy.ops.wm.open_mainfile(filepath=out + '/led.blend')  # `led` again, through the lens of the kit's action camera: a lens that bends lines
sys.path.insert(0, kit)
import camlike
camlike._lens(bpy.context.scene, bpy.context.scene.camera, camlike.preset('action'), {})
save('bent.blend')
bpy.ops.wm.open_mainfile(filepath=src)                 # the scene again: boxes of the floor (no named thing) set in a row as long as the data says
for tone in [o for o in bpy.data.objects if o.name.startswith('FLOOR_boxes')]:
    mod = tone.modifiers.new('ROW', 'ARRAY')           # (put() above keys the modifier that `mod` names when it is called)
    mod.fit_type, mod.use_relative_offset, mod.use_constant_offset, mod.constant_offset_displace = 'FIT_LENGTH', False, True, (0.0, 0.0, step)
    every_quarter(put)
    linear(tone)
save('lostgrid.blend')
for name in ['still', 'led', 'viewport', 'render', 'late', 'wide', 'widestill', 'less', 'placed', 'lost', 'bent', 'lostgrid'] + ['floor%d' % n_ for n_ in range(1, len(ladder) + 1)]:
    bpy.ops.wm.open_mainfile(filepath=out + '/' + name + '.blend')
    made[name] = state()
    made[name].update(evaluated())
with open(out + '/made.json', 'w') as f:
    json.dump(made, f)
'''

t0 = time.time()
run = scene_of.build(exe, sys.executable, root / 'shot', SHOT)
blend = Path(proofs.locate(run, SHOT)['blend'])
more = root / 'more'
shutil.copytree(run / 'data', more / 'data')
with np.load(run / 'data' / 'channels.npz', allow_pickle=False) as z:
    arrays = {k: z[k] for k in z.files}
s = np.arange(len(arrays['c_swing'])) / float(arrays['rate'])
value = 0.5 + 0.4 * np.sin(2 * np.pi * 0.9 * s)        # inside 0 to 1, which is all the value of a shape key takes
arrays.update(c_slide=value, c_slide2=value)
with open(more / 'data' / 'channels.npz', 'wb') as f:
    np.savez(f, **arrays)
shutil.copy(blend, more / 'scene.blend')
script = root / 'make.py'
script.write_text(MAKE)
p = subprocess.run([exe, '-b', '--disable-autoexec', str(more / 'scene.blend'), '--python-exit-code', '1', '-P', str(script), '--', str(more), str(BEFORE), str(FRAMES),
                    str(FAR), str(STEP), str(tree / 'kit'), ','.join(repr(x) for x in LADDER)], capture_output=True, text=True, timeout=900)
assert p.returncode == 0 and (more / 'made.json').is_file(), (p.stdout + p.stderr)[-2500:]
made = json.loads((more / 'made.json').read_text())
rest = made['still']['place']                          # where the two objects are on the arm; the channel on their place gives that and the slide
arrays.update(c_place=rest['BOB_weight'][2] + FAR * value, c_place2=rest['BOB_marks'][2] + FAR * value, c_row=STEP * (0.3 + 2.4 * value),
              **{'c_row%d' % i: STEP * (0.3 + 2.4 * value) for i in range(5)})
with open(more / 'data' / 'channels.npz', 'wb') as f:
    np.savez(f, **arrays)
ONE = [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0]
assert made['scene']['arm'] is True and all(made[n]['arm'] is False and made[n]['turn'] == 0.0 for n in made if n != 'scene'), {n: (made[n]['arm'], made[n]['turn']) for n in made}
assert all(made[n]['basis'] == dict(BOB_weight=ONE, BOB_marks=ONE) for n in made), made['still']['basis']      # the mesh's own z is its parent's: a slide of the shape is a slide of the object
BOTH = ['BOB_marks', 'BOB_weight']
SHAPED = ('led', 'viewport', 'render', 'late', 'wide', 'widestill', 'less', 'bent', *FLOORS)
none, shape = dict(BOB_weight=None, BOB_marks=None), dict(BOB_weight='KEYS_W', BOB_marks='KEYS_M')
assert all(made[n]['keys'] == none for n in ('scene', 'still', 'placed', 'lost', 'lostgrid')) and all(made[n]['keys'] == shape for n in SHAPED), made
assert all(made[n]['blocks'] == dict(BOB_weight=['Basis', 'slide'], BOB_marks=['Basis', 'slide']) for n in SHAPED), made['led']['blocks']
assert all(made[n]['keyed'] == dict(BOB_weight=[False, True], BOB_marks=[False, True]) for n in SHAPED), made['led']['keyed']       # the shape is keyed, the object is not
assert made['placed']['keyed'] == dict(BOB_weight=[True, False], BOB_marks=[True, False]) and all(
    made[n]['keyed'] == dict(BOB_weight=[False, False], BOB_marks=[False, False]) for n in ('scene', 'still'))
assert made['viewport']['mods'] == dict(BOB_weight=[['ASIDE', True, False]], BOB_marks=[]) and made['render']['mods'] == dict(BOB_weight=[['ASIDE', False, True]], BOB_marks=[])
assert all(made[n]['mods'] == dict(BOB_weight=[], BOB_marks=[]) for n in ('scene', 'still', 'led', 'late', 'wide', 'widestill', 'less', 'placed', 'bent', 'lostgrid', *FLOORS)), made['led']['mods']
assert made['lost']['mods'] == dict(BOB_weight=[['ROW', True, True]], BOB_marks=[]) and made['lost']['keyed'] == dict(BOB_weight=[True, False], BOB_marks=[False, False]), (
    made['lost']['mods'], made['lost']['keyed'])
ONCE = made['still']['counts']                         # how many points each mesh has as evaluated: one count in every file but the row of copies,
assert all(made[n]['counts'] == ONCE and len(ONCE[k]) == 1 for n in made if n not in ('scene', 'lost') for k in ONCE), {n: made[n].get('counts') for n in made}
ROWS = made['lost']['counts']['BOB_weight']            # where the weight has that many once, twice, ...: another surface from state to state
assert len(ROWS) >= 2 and all(c % ONCE['BOB_weight'][0] == 0 for c in ROWS) and made['lost']['counts']['BOB_marks'] == ONCE['BOB_marks'], (made['lost']['counts'], ONCE)
assert all(made[n]['mount'] is (n != 'widestill') for n in made), {n: made[n]['mount'] for n in made}
assert all((made[n]['lens'] == 'PANO') is (n == 'bent') for n in made), {n: made[n]['lens'] for n in made}      # one file through a lens that bends lines
FILES_ = [n for n in made if n != 'scene']             # (the scene itself is read before any file is made: it has no readback of the evaluated meshes)
TONES = ['FLOOR_boxes%d' % i for i in range(5)]        # the boxes of the floor: five objects of no named thing, one surface each in every file but `lostgrid`,
assert all(sorted(made[n]['tone']) == TONES for n in FILES_), {n: sorted(made[n]['tone']) for n in FILES_}
assert all(len(made[n]['tone'][t]) == 1 for n in FILES_ if n != 'lostgrid' for t in TONES), {n: made[n]['tone'] for n in FILES_}
assert all(len(made['lostgrid']['tone'][t]) >= 2 and all(c % made['still']['tone'][t][0] == 0 for c in made['lostgrid']['tone'][t]) for t in TONES), (       # where each has it once, twice, ...
    made['lostgrid']['tone'], made['still']['tone'])

base = scene_of.contract()
led_by = [dict(name='slide', kind='value', to='shape_keys:KEYS_W', path='key_blocks["slide"].value', what='how far the weight\'s shape is out'),
          dict(name='slide2', kind='value', to='shape_keys:KEYS_M', path='key_blocks["slide"].value', what='how far the shape of its marks is out')]
placed_by = [dict(name='place', kind='value', to='BOB_weight', path='location', index=2, what='the weight\'s own place on its arm'),
             dict(name='place2', kind='value', to='BOB_marks', path='location', index=2, what='the place of its marks on the arm')]
row_by = [dict(name='row', kind='value', to='BOB_weight', path='modifiers["ROW"].fit_length', what='how long the row of copies of the weight is')]
rowg_by = [dict(name='row%d' % i, kind='value', to='FLOOR_boxes%d' % i, path='modifiers["ROW"].fit_length', what='how long the row of copies of boxes of the floor is') for i in range(5)]
for name, added in (('none', None), ('still', []), ('led', led_by), ('half', led_by[:1]), ('placed', placed_by), ('shape', led_by), ('lost', row_by), ('lostgrid', rowg_by)):
    con = json.loads(json.dumps(base))
    if added is not None:                              # the arm stands in the files made here: no channel on it (`shape`: nor on the mount)
        con['data']['channels'] = [c for c in con['data']['channels'] if c['name'] not in (('swing', 'cam') if name == 'shape' else ('swing',))] + added
    (more / ('contracts_%s.json' % name)).write_text(json.dumps(con, indent=1))


def track(name, file, contract, geometry, frames=USE, exposed=True):
    """(the named thing's row, the whole track) as the tracker writes it for these frames."""
    tr = proofs.predict(more / file, more / 'data', more / ('contracts_%s.json' % contract), SHOT, root / ('%s.json' % name), frames=frames, exposed=exposed,
                        geometry=geometry, log=lambda *a: None)
    named = [r for r in tr['regions'] if str(r['what']).startswith('target')]
    assert len(named) == 1 and named[0]['what'] == 'target BOB', [r['what'] for r in tr['regions']]
    return named[0], tr


def without(v, skip=('seconds', 'geometry')):
    """A track or a row without the seconds it took and without what the key adds by name."""
    if isinstance(v, dict):
        return {k: without(x, skip) for k, x in v.items() if k not in skip}
    if isinstance(v, list):
        return [without(x, skip) for x in v]
    return v


def path(cells):
    return np.array([[np.nan, np.nan] if c is None else c[:2] for c in cells], np.float64)


def apart(a, b):
    """The most two paths are apart in one frame, px."""
    d = path(a) - path(b)
    assert np.isfinite(d).all(), 'a frame without a place'
    return float(np.abs(d).max())


def steps_apart(a, b):
    d = np.diff(path(a), axis=0) - np.diff(path(b), axis=0)
    assert np.isfinite(d).all(), 'a frame without a place'
    return float(np.abs(d).max())


def travel(cells):
    q = path(cells)
    return float(np.hypot(*np.ptp(q, axis=0)))


def own_step(row):
    """The largest step of a thing on the data's side with the camera held still, px: what the data does to it by itself."""
    steps = [c for c in row['still_cam']['data'] if c is not None]
    assert len(steps) >= 12, len(steps)
    return max(float(np.hypot(c[0], c[1])) for c in steps)


STILL = dict(follows=False, led=[], beside=[], lost=[], moves=0.02, shape=dict(file=0.0, data=0.0))

# ---------------------------------------------------------------- the scene: nothing changes its shape
row0, tr0 = track('scene_off', 'scene.blend', 'none', False)
row0g, tr0g = track('scene_on', 'scene.blend', 'none', True)
assert 'geometry' not in tr0 and all('geometry' not in r for r in tr0['regions']), 'the key absent: no word of it in the track'
assert without(tr0g) == without(tr0), 'a thing whose geometry does not change: the track with the key is not the track without it'
assert row0g['geometry'] == STILL, row0g['geometry']
assert tr0g['geometry']['rides'] == [] and tr0g['geometry']['rides_n'] == 0 and tr0g['geometry']['switched'] == 0 and tr0g['geometry']['moves'] == 0.02, tr0g['geometry']
assert all('geometry' not in r for r in tr0g['regions'] if r is not row0g), 'only a named thing says what was followed'
assert row0['travels'] and row0['surface'] and travel(row0['data']) > 1.0, (row0.get('travels'), travel(row0['data']))
plain = proofs.predict(more / 'scene.blend', more / 'data', more / 'contracts_none.json', SHOT, root / 'plain.json', frames=USE, geometry=True, log=lambda *a: None)
assert 'geometry' not in plain and plain.get('by') != 'exposed', 'the key is read only as exposed'
assert sorted(tr0['channels']['applied']) == ['cam', 'swing'], tr0['channels']
rowq, trq = track('still_off', 'still.blend', 'still', False)
rowqg, trqg = track('still_on', 'still.blend', 'still', True)
assert sorted(trq['channels']['applied']) == ['cam'] and without(trqg) == without(trq) and rowqg['geometry'] == STILL and trqg['geometry']['rides'] == [], trq['channels']
assert rowq['travels'] and rowq['surface'] and travel(rowq['data']) > 1.0, (rowq.get('travels'), travel(rowq['data']))       # by the camera's travel
print('the scene, and the scene with its arm standing: with the key the track is the one without it, entry for entry (%d regions); nothing is followed by its geometry' % len(
    tr0['regions']))

# ---------------------------------------------------------------- a shape the data leads, and the same body moved by its placement
rowp, trp = track('placed_off', 'placed.blend', 'placed', False)
rowl, trl = track('led_off', 'led.blend', 'led', False)
rowg, trg = track('led_on', 'led.blend', 'led', True)
assert sorted(trl['channels']['applied']) == ['cam', 'slide', 'slide2'] and not trl['channels']['not_found'], trl['channels']
assert sorted(trp['channels']['applied']) == ['cam', 'place', 'place2'] and not trp['channels']['not_found'], trp['channels']
assert rowl['shaped_by_n'] == 2 and 'geometry' not in rowl, rowl['shaped_by']
# the key absent: the shape moves nothing on the data's side (the thing is held where the frame the regions were taken at
# has it, as its object goes: by itself it stands); the same body moved by its placement goes by itself
moved = apart(rowp['data'], rowq['data'])              # how far the slide takes the thing in the picture, at the most
assert moved > 3.0 and travel(rowp['data']) > 3.0 and own_step(rowp) > 0.2, (moved, own_step(rowp))
assert own_step(rowq) < 0.001 and own_step(rowl) < 0.001 and apart(rowl['data'], rowp['data']) > 0.25 * moved, (own_step(rowq), own_step(rowl), apart(rowl['data'], rowp['data']))
# the key on: followed, and the row is the row of the same body moved by its placement
g = rowg['geometry']
assert g['follows'] is True and sorted(g['led']) == BOTH and g['beside'] == [] and g['lost'] == [] and g['moves'] == 0.02, g
assert g['shape']['data'] > 3.0 and g['shape']['file'] > 3.0 and abs(g['shape']['data'] - g['shape']['file']) < 0.01, g['shape']
assert 'beside_px' not in g, g                         # (said only where the file alone changes a shape)
assert sorted(trg['geometry']['rides']) == BOTH and trg['geometry']['rides_n'] == 2 and trg['geometry']['switched'] == 0, trg['geometry']
assert apart(rowg['data'], rowp['data']) < 0.005 and apart(rowg['file'], rowp['file']) < 0.005, (apart(rowg['data'], rowp['data']), apart(rowg['file'], rowp['file']))
assert apart(rowg['data_cam'], rowp['data_cam']) < 0.005, apart(rowg['data_cam'], rowp['data_cam'])
assert apart(rowg['data'], rowq['data']) > 0.9 * moved and abs(own_step(rowg) - own_step(rowp)) < 0.01, 'the key on: the place does not hold the shape'
rad = lambda r, key: np.array([w[2] for w in r['window'][key]], np.float64)
assert np.abs(rad(rowg, 'data') - rad(rowp, 'data')).max() < 0.005 and np.abs(rad(rowg, 'file') - rad(rowp, 'file')).max() < 0.005, 'the window'
assert rowg['travels'] and rowg['surface'] and rowp['surface'], 'the thing has no surface of its own here'
# the points on its surface go with the place: their steps are the placed body's, and they travel as far as the middle does
assert steps_apart(rowg['surface']['data'], rowp['surface']['data']) < 0.02 and steps_apart(rowg['surface']['file'], rowp['surface']['file']) < 0.02, (
    steps_apart(rowg['surface']['data'], rowp['surface']['data']), steps_apart(rowg['surface']['file'], rowp['surface']['file']))
assert steps_apart(rowg['surface']['data'], rowl['surface']['data']) > 0.5, 'the key on: the points on the thing stand where the key absent has them'
assert abs((rowg['inner'] or 0.0) - (rowp['inner'] or 0.0)) < 0.02, (rowg['inner'], rowp['inner'])
assert steps_apart(rowg['surface']['data'], rowg['data']) < 0.5 * steps_apart(rowl['surface']['data'], rowg['data']), 'the points do not go with the middle'
assert apart(rowg['file'], rowg['data']) < 0.01, apart(rowg['file'], rowg['data'])                 # the right file: as the data
# a region that is no named thing and shows the weight rides it too: every row of the two tracks goes alike
rode = 0
assert len(trg['regions']) == len(trp['regions']) == len(trq['regions']), (len(trg['regions']), len(trp['regions']), len(trq['regions']))
for a, b, q in zip(trg['regions'], trp['regions'], trq['regions']):
    pa, pb, pq = path(a['data']), path(b['data']), path(q['data'])
    both = np.isfinite(pa).all(axis=1) & np.isfinite(pb).all(axis=1) & np.isfinite(pq).all(axis=1)
    assert a['what'] == b['what'] == q['what'] and both.sum() >= 12, (a['what'], b['what'], int(both.sum()))
    assert float(np.abs(pa[both] - pb[both]).max()) < 0.02, (a['what'], a['things'], b['things'], float(np.abs(pa[both] - pb[both]).max()))
    rode += int(not str(a['what']).startswith('target') and float(np.abs(pa[both] - pq[both]).max()) > 0.1)
print('a shape the data leads: the key absent, the thing stands by itself (the slide of %.1f px is in neither side); the key on, it is the row of the same body '
      'moved by its placement (the middle to %.4f px, the points\' steps to %.4f px); %d regions beside it show it and ride it too' % (
          moved, apart(rowg['data'], rowp['data']), steps_apart(rowg['surface']['data'], rowp['surface']['data']), rode))

# ---------------------------------------------------------------- the shape a frame late in the file
rowt, trt = track('late_off', 'late.blend', 'led', False)
rowtg, trtg = track('late_on', 'late.blend', 'led', True)
assert apart(rowt['file'], rowt['data']) == 0.0 and rowt['surface']['file'] == rowt['surface']['data'], 'the key absent: a late shape is seen by the track'
assert apart(rowtg['data'], rowg['data']) < 0.005, apart(rowtg['data'], rowg['data'])               # the data is the true one
late = apart(rowtg['file'], rowtg['data'])
assert late > 0.3 and rowtg['geometry']['follows'] is True, (late, rowtg['geometry'])
assert steps_apart(rowtg['surface']['file'], rowtg['surface']['data']) > 0.1, 'the points on the late shape go with the data'
print('the shape a frame late: the key absent, file and data are one; the key on, the file is up to %.2f px off the data' % late)

# ---------------------------------------------------------------- a shape the file alone moves
rowb, trb = track('beside_off', 'led.blend', 'still', False)
rowbg, trbg = track('beside_on', 'led.blend', 'still', True)
assert sorted(trbg['channels']['applied']) == ['cam'], trbg['channels']
gb = rowbg['geometry']
assert gb['follows'] is False and gb['led'] == [] and sorted(gb['beside']) == BOTH and gb['lost'] == [] and gb['shape']['data'] == 0.0 and gb['shape']['file'] > 3.0, gb
assert trbg['geometry']['rides'] == [] and without(trbg) == without(trb), 'a shape the file alone moves is followed: it is not the data\'s'
assert rowb['shaped_by_n'] == 0, rowb['shaped_by']
print('a shape the file alone moves (%.1f px in its own axes, the data\'s side %.1f): told as beside, not followed; the track is the one without the key' % (
    gb['shape']['file'], gb['shape']['data']))

rowh, trh = track('half_off', 'led.blend', 'half', False)
rowhg, trhg = track('half_on', 'led.blend', 'half', True)
gh = rowhg['geometry']
assert sorted(trhg['channels']['applied']) == ['cam', 'slide'] and gh['follows'] is False and gh['led'] == ['BOB_weight'] and gh['beside'] == ['BOB_marks'] and gh['lost'] == [], gh
assert 3.0 < gh['beside_px'] <= gb['beside_px'] + 1e-6 and gb['beside_px'] == gb['shape']['file'] and gh['shape']['data'] > 3.0, (gh, gb)       # how far, of the object the file alone moves
assert trhg['geometry']['rides'] == [] and without(trhg) == without(trh), 'a thing of which the file alone moves one object\'s shape is followed in part'
print('a thing of two objects, the shape of one led by the data and of the other by the file alone: told, and followed by its placement as a whole')

# ---------------------------------------------------------------- the modifiers' switches
rowv, trv = track('viewport_on', 'viewport.blend', 'led', True)
rowr, trr = track('render_on', 'render.blend', 'led', True)
rowv0, trv0 = track('viewport_off', 'viewport.blend', 'led', False)
assert trv['geometry']['switched'] == 1 and trr['geometry']['switched'] == 1 and 'geometry' not in trv0, (trv['geometry'], trr['geometry'])
assert apart(rowv['data'], rowg['data']) < 0.005 and apart(rowv['file'], rowg['file']) < 0.005, 'a modifier the render does not have moves the thing'
aside = apart(rowr['data'], rowg['data'])
assert aside > 1.0 and apart(rowr['file'], rowr['data']) < 0.01 and rowr['geometry']['follows'] is True, (aside, apart(rowr['file'], rowr['data']))
print('the switches: a modifier on in viewports only is off for the track (the row is the led one); one on in the render only is on (the thing %.1f px aside)' % aside)

# ---------------------------------------------------------------- a shape that changes about its middle
roww0, trw0 = track('wide_off', 'wide.blend', 'led', False)
roww, trw = track('wide_on', 'wide.blend', 'led', True)
assert apart(roww0['data'], rowq['data']) < 0.001 and own_step(roww0) < 0.001 and roww0['shaped_by_n'] == 2, 'the key absent: the row is not the row without the shape'
gw = roww['geometry']
assert gw['follows'] is True and sorted(gw['led']) == BOTH and gw['beside'] == [] and gw['shape']['data'] > 1.0, gw
assert apart(roww['data'], rowq['data']) < 0.01 and apart(roww['file'], rowq['file']) < 0.01, (apart(roww['data'], rowq['data']), apart(roww['file'], rowq['file']))
grows = float(np.nanmax(rad(roww, 'data')) / np.nanmax(rad(rowq, 'data')))
assert grows > 1.2 and float(np.nanmin(rad(roww, 'data'))) >= float(np.nanmin(rad(rowq, 'data'))) - 0.01, grows                 # the window is the thing's at every state
assert steps_apart(roww['surface']['data'], rowq['surface']['data']) > 0.05 and (roww['inner'] or 0.0) > (rowq['inner'] or 0.0) + 0.02, (
    steps_apart(roww['surface']['data'], rowq['surface']['data']), roww['inner'], rowq['inner'])
print('a shape that grows about its middle: followed; the middle is where it was (%.4f px), the window grows %.2f times, the points on it go %.2f px a step apart' % (
    apart(roww['data'], rowq['data']), grows, roww['inner'] or 0.0))

# ---------------------------------------------------------------- what is seen of a followed thing, and its outline
def rays_apart(a, b):
    """The share of the rays of two rows' outlines that do not agree, frame by frame and ray by ray."""
    n = d = 0
    for x, y in zip(a['shape'], b['shape']):
        assert x and y and len(x) == len(y) == a['shape_side'] ** 2 == b['shape_side'] ** 2, (x, y)
        n += len(x)
        d += sum(1 for p, q in zip(x, y) if p != q)
    return d / n


def seen_apart(a, b):
    assert len(a['seen']) == len(b['seen']) and None not in a['seen'] and None not in b['seen'], (a['seen'], b['seen'])
    return max(abs(x - y) for x, y in zip(a['seen'], b['seen']))


out_on, out_off = rays_apart(rowg, rowp), rays_apart(rowl, rowp)
assert rowg['depth'] and rowp['depth'], (rowg['depth'], rowp['depth'])
deep = max(abs(x - y) for x, y in zip(rowg['depth'], rowp['depth']))
print('what is seen of a shape the data leads, against the same body moved by its placement: the key on, %.4f of the rays of the outline differ, the share seen by %.4f '
      'at the most, the depth of the outline by %.4f (%s, %s); the key absent, %.4f of the rays differ, the share seen by %.4f, the depth %s' % (
          out_on, seen_apart(rowg, rowp), deep, rowg['depth'], rowp['depth'], out_off, seen_apart(rowl, rowp), rowl['depth']))
assert out_on < 0.01 and seen_apart(rowg, rowp) < 0.03 and deep < 0.05, 'the key on: the outline of a followed thing is not taken around the place the key gives'
assert out_off > 0.05 and out_off > 10 * out_on, (out_off, out_on)      # the key absent: taken around where the thing is not

# ---------------------------------------------------------------- a surface that is made anew
rowx0, trx0 = track('lost_off', 'lost.blend', 'lost', False)
rowx, trx = track('lost_on', 'lost.blend', 'lost', True)
gx = rowx['geometry']
print('a surface made anew (a row of copies as long as the data says): %s; the points that ride: %s; the track is the one without the key: %s; shaped by %s' % (
    gx, trx['geometry']['rides'], without(trx) == without(trx0), rowx0.get('shaped_by')))
assert sorted(trx['channels']['applied']) == ['cam', 'row'] and not trx['channels']['not_found'], trx['channels']
assert gx['follows'] is False and gx['led'] == ['BOB_weight'] and gx['beside'] == [] and gx['lost'] == ['BOB_weight'], gx
assert gx['shape']['data'] > 3.0 and gx['shape']['file'] > 3.0 and 'beside_px' not in gx, gx           # the data does move the corners of its box
assert trx['geometry']['rides'] == [] and without(trx) == without(trx0), 'a thing whose surface is made anew is followed by its geometry'
assert rowx0['shaped_by_n'] == 1 and 'geometry' not in rowx0, rowx0['shaped_by']

# ---------------------------------------------------------------- the floor "the data moves it", from both sides
# An object is followed by its geometry where the data's side moves a corner of its box 0.02 px or more in the
# object's own axes. `floor1` to `floor5` are `wide` with a growth so small that the corner goes about that far, a
# little farther at every step. The ladder first says where it stands (a ladder that drifts off the floor fails here
# and is not mistaken for a pass); then every step under the floor is not followed and every step over it is. The
# number a row gives (`shape.data`) is that of the object of the thing whose corner goes the farthest.
ladder = []
for n_, file_ in enumerate(FLOORS):
    row_, tr_ = track(file_ + '_on', file_ + '.blend', 'led', True)
    assert sorted(tr_['channels']['applied']) == ['cam', 'slide', 'slide2'] and row_['shaped_by_n'] == 2, (tr_['channels'], row_['shaped_by'])
    ladder.append((row_['geometry']['shape']['data'], LADDER[n_], file_, row_, tr_))
print('the floor from both sides: %s' % '; '.join('%r times as large: the data moves a corner %.4f px (the file %.4f), follows %s, led %s' % (
    k_, px_, r_['geometry']['shape']['file'], r_['geometry']['follows'], r_['geometry']['led']) for px_, k_, f_, r_, t_ in ladder))
moves_ = [x[0] for x in ladder]
assert all(b > a for a, b in zip(moves_, moves_[1:])), 'a larger growth does not move the corner farther: %s' % moves_
under_, over_ = [x for x in ladder if x[0] < 0.02], [x for x in ladder if x[0] >= 0.02]
assert under_ and over_ and under_[-1][0] > 0.0175 and over_[0][0] < 0.0225, 'the ladder does not stand on both sides of 0.02 px, an eighth of it away at the most: %s' % moves_
for px_, k_, f_, r_, t_ in ladder:
    g_ = r_['geometry']
    assert abs(g_['shape']['file'] - px_) < 0.0005, g_['shape']                                      # (the right file: as the data)
    if px_ < 0.02:                                     # under the floor: not followed, and nothing told as the file's alone
        assert g_ == dict(follows=False, led=[], beside=[], lost=[], moves=0.02, shape=g_['shape']) and t_['geometry']['rides'] == [] and t_['geometry']['rides_n'] == 0, (f_, g_)
    else:                                              # over it: followed, and what rides is what the data leads
        assert g_['follows'] is True and g_['led'] and set(g_['led']) <= set(BOTH) and g_['beside'] == [] and g_['lost'] == [] and 'beside_px' not in g_, (f_, g_)
        assert sorted(t_['geometry']['rides']) == sorted(g_['led']) and t_['geometry']['rides_n'] == len(g_['led']), (f_, t_['geometry'], g_['led'])
row_under0, tr_under0 = track(under_[-1][2] + '_off', under_[-1][2] + '.blend', 'led', False)      # the nearest step under the floor, the key absent
assert 'geometry' not in row_under0 and without(under_[-1][4]) == without(tr_under0), 'a box the data moves by less than the floor: the track with the key is not the track without it'
print('the floor from both sides: the nearest step under it %.4f px (%s: not followed, the track is the track without the key), the nearest over it %.4f px (%s: followed)' % (
    under_[-1][0], under_[-1][2], over_[0][0], over_[0][2]))

# ---------------------------------------------------------------- a lens that bends lines: nothing is followed by its geometry
# `bent` is `led` (followed, above) seen through the lens of the kit's action camera, without that lens's own rays:
# a lens this check does not follow. The key then follows nothing: the track is the track without the key, with one
# note more that says so, and no word of the key.
BENT = 'the lens of this camera bends lines: nothing is followed by its geometry (--geometry) through a lens this check does not follow'
row_bent0, tr_bent0 = track('bent_off', 'bent.blend', 'led', False)
row_bent, tr_bent = track('bent_on', 'bent.blend', 'led', True)
print('a lens that bends lines: the track says lens %s; with the key: `geometry` in the track %s, in a row %s; the notes with the key and not without it: %s' % (
    tr_bent.get('lens'), 'geometry' in tr_bent, any('geometry' in r for r in tr_bent['regions']), [n for n in tr_bent['notes'] if n not in tr_bent0['notes']]))
assert tr_bent0['lens'] == 'bent' and tr_bent['lens'] == 'bent' and tr0['lens'] == 'plain' and trg['lens'] == 'plain', (tr_bent0['lens'], tr_bent['lens'], tr0['lens'])
assert sorted(tr_bent['channels']['applied']) == ['cam', 'slide', 'slide2'] and row_bent0['shaped_by_n'] == 2, (tr_bent['channels'], row_bent0['shaped_by'])
assert 'geometry' not in tr_bent and all('geometry' not in r for r in tr_bent['regions']), 'through a lens that bends lines a word of the key is in the track'
assert BENT in tr_bent['notes'] and BENT not in tr_bent0['notes'] and [n for n in tr_bent['notes'] if n != BENT] == tr_bent0['notes'], (tr_bent['notes'], tr_bent0['notes'])
assert without(tr_bent, skip=('seconds', 'geometry', 'notes')) == without(tr_bent0, skip=('seconds', 'geometry', 'notes')), \
    'through a lens that bends lines the track with the key is not the track without it'
assert BENT not in trg['notes'] and BENT not in tr0g['notes'], 'the note of a lens that bends lines on a plain lens'

# ---------------------------------------------------------------- a surface made anew under points of the grid (no named thing)
# `lostgrid`: the boxes of the floor are set in rows as long as the data says. Points of the grid lie on them; the
# data moves the corners of their boxes, and their surface is another surface from state to state. Such an object is
# not followed by its geometry either: nothing rides, and the track is the track without the key.
row_lg0, tr_lg0 = track('lostgrid_off', 'lostgrid.blend', 'lostgrid', False)
row_lg, tr_lg = track('lostgrid_on', 'lostgrid.blend', 'lostgrid', True)
on_tone = sum(int((r.get('things') or {}).get(t) or 0) for r in tr_lg['regions'] if not str(r['what']).startswith('target') for t in TONES)
print('a surface made anew under the grid: %d points of the grid lie on it (counts of its points %s); the objects followed %d, those that ride %s; the track is the one '
      'without the key: %s' % (on_tone, made['lostgrid']['tone'], tr_lg['geometry']['objects'], tr_lg['geometry']['rides'], without(tr_lg) == without(tr_lg0)))
assert sorted(tr_lg['channels']['applied']) == ['cam'] + ['row%d' % i for i in range(5)] and not tr_lg['channels']['not_found'], tr_lg['channels']
assert on_tone >= 3, 'no point of the grid lies on the boxes whose surface is made anew: %s' % [r.get('things') for r in tr_lg['regions']]
assert tr_lg['geometry']['objects'] >= 3, tr_lg['geometry']                                   # (the weight's two and what the points of the grid lie on)
assert tr_lg['geometry']['rides'] == [] and tr_lg['geometry']['rides_n'] == 0 and row_lg['geometry'] == STILL, (tr_lg['geometry'], row_lg['geometry'])
assert without(tr_lg) == without(tr_lg0), 'an object of no named thing whose surface is made anew: the track with the key is not the track without it'

# ---------------------------------------------------------------- the box a region is taken from: NOT MADE
FILES = [n for n in made if n != 'scene']
box_apart, box_readings = max(made[n]['box_apart'] for n in FILES), sum(made[n]['box_readings'] for n in FILES)
assert box_readings == len(FILES) * 2 * 2 * FRAMES, box_readings
assert box_apart <= 1e-6, 'on a file made here the box an object gives of itself is %.2e m from the box of the evaluated object: the row of a region taken from the ' \
                          'evaluated box (regions_of(evaluated=True)) is owed on that file: %s' % (box_apart, {n: made[n]['box_apart'] for n in FILES})
print('NOT MADE: the box a region of a named thing is taken from (with the key the evaluated object\'s, without it the one the object gives of itself): on the %d files '
      'made here the two are one box at every frame, the switches as the file has them and as the render has them (%d readings, apart %.1e m at the most). No file '
      'here tells the two apart: this test holds nothing of that line' % (len(FILES), box_readings, box_apart))

# ---------------------------------------------------------------- the check itself, on rendered frames
W = int(base['resolution'][0])
ALL = list(range(1, FRAMES + 1))


def judged(name, file, geometry, contract='led'):
    """picture() as exposed on the rendered frames of a file and the track of that file: (the result, the named row)."""
    d = root / ('film_' + file.split('.')[0])
    if not d.is_dir():
        d.mkdir()
        scene_of.render(exe, more / file, str(d / '%04d.png'), 1, FRAMES)
    pics = {f: str(d / ('%04d.png' % f)) for f in ALL if (d / ('%04d.png' % f)).is_file()}
    assert len(pics) == FRAMES, len(pics)
    row, tr = track(name, file, contract, geometry, frames=ALL)
    r = proofs.picture(pics, tr, width=W, jobs=2, keep=True, by='exposed')
    named = [x for x in r['rows'] if str(x['what']).startswith('target')]
    assert len(named) == 1, [x['what'] for x in r['rows']]
    return r, named[0]


r_off, n_off = judged('judge_led_off', 'led.blend', False)
r_on, n_on = judged('judge_led_on', 'led.blend', True)
assert n_off['shape_led'] is True and 'geometry' not in n_off and 'proof_geometry' not in n_off['why'], (n_off['verdict'], n_off['why'][:200])
assert n_on['shape_led'] is False and n_on['led'] is True and n_on['geometry']['follows'] is True and n_on['by_geometry'] is True and n_on['shaped_by_n'] == 2, (
    n_on['shape_led'], n_on['led'], n_on['geometry'])
assert 'by_geometry' not in n_off and all('geometry' not in x and 'by_geometry' not in x for x in r_on['rows'] if x is not n_on), 'said of another row than the named thing\'s'
assert n_on['ok'] is None and r_on['ok'] is None and n_on['exact'] == [], (n_on['verdict'], n_on['why'][:300], n_on['exact'],       # a right film does not fail (and
                                                                              [(x['what'], x['verdict']) for x in r_on['rows'] if x['ok'] is False])       # this row passes nothing)
assert 'follows a thing by the placement of its object alone' not in n_on['why'] and 'shape_led' not in r_on, n_on['why'][:300]
assert any(o.get('what') == 'target BOB' for o in r_on['owed']) and not any(o.get('shape_led') for o in r_on['owed']), r_on['owed']               # owed as any thing the data moves
print('the check, the right film: the key absent: %s (shape_led); the key on: %s, led, followed by its geometry: %s' % (n_off['verdict'], n_on['verdict'], n_on['why'][:120]))
t_off, m_off = judged('judge_late_off', 'late.blend', False)
t_on, m_on = judged('judge_late_on', 'late.blend', True)
assert m_off['shape_led'] is True and 'geometry' not in m_off and not any(str(x).startswith('the middle of the thing') for x in m_off['exact']), (
    m_off['verdict'], m_off['exact'])                                                                # the file against the data: not seen without the key
assert m_on['ok'] is False and m_on['verdict'] == 'moved by something else' and t_on['ok'] is False and m_on['geometry']['follows'] is True, (m_on['verdict'], m_on['why'][:300])
assert any(str(x).startswith('the middle of the thing') for x in m_on['exact']), m_on['exact']
print('the check, the shape a frame late in the file: the key absent: %s; the key on: %s (%s)' % (m_off['verdict'], m_on['verdict'], m_on['why'][:120]))

w_off, k_off = judged('judge_wide_off', 'wide.blend', False)
w_on, k_on = judged('judge_wide_on', 'wide.blend', True)
assert k_off['shape_led'] is True and 'geometry' not in k_off and 'proof_geometry' not in k_off['why'], (k_off['verdict'], k_off['why'][:300])
assert k_on['by_geometry'] is True and k_on['shape_led'] is True and k_on['ok'] is None and k_on['verdict'] == 'cannot be told' and w_on['ok'] is not False, (
    k_on['verdict'], k_on['why'][:400])
assert 'follows a thing by the placement of its object alone' in k_on['why'] and '("proof_geometry") it is followed' in k_on['why'] \
    and 'what its shape does about its middle is not read' in k_on['why'] and k_on['shaped_by_n'] == 2, k_on['why'][:600]
assert any(o.get('what') == 'target BOB' and o.get('shape_led') for o in w_on['owed']) and w_on.get('shape_led') == 1, w_on['owed']
print('the check, a shape that grows about its middle: the key on: %s, shape_led and owed: %s' % (k_on['verdict'], k_on['why'][-230:]))
s_off, q_off = judged('judge_widestill_off', 'widestill.blend', False, contract='shape')
s_on, q_on = judged('judge_widestill_on', 'widestill.blend', True, contract='shape')
assert q_off['shape_led'] is True and q_off['ok'] is None and s_off['ok'] is None and 'geometry' not in q_off, (q_off['verdict'], q_off['why'][:300])
# the key on, the camera standing: the row is read from the points on its surface in the box that stands, and those go
# apart as the shape grows: the row says so (no one motion to hold the picture to), gives no verdict and is owed
assert q_on['instrument'] == 'the box that stands' and q_on['by_geometry'] is True and q_on['led'] is True and q_on['shape_led'] is False, (
    q_on['instrument'], q_on['by_geometry'], q_on['led'], q_on['shape_led'])
assert q_on['shaped_by_n'] == 2 and any('KEYS_W' in str(x) for x in q_on['shaped_by']), (q_on['shaped_by_n'], q_on['shaped_by'])       # read from its surface's entry, the row
#                                                                                                    still says what leads its shape (the track's own row has it)
assert q_on['ok'] is None and q_on['verdict'] == 'cannot be told' and 'predicted to move unlike each other' in q_on['why'] and q_on['exact'] == [], (
    q_on['verdict'], q_on['why'][:400], q_on['exact'])
assert s_on['ok'] is None and not any(x['ok'] is False for x in s_on['rows']) and any(o.get('what') == 'target BOB' for o in s_on['owed']), (
    s_on['ok'], [(x['what'], x['verdict']) for x in s_on['rows'] if x['ok'] is False], s_on['owed'])
print('the check, the same under a camera that stands: read from the points on its surface in %s, which go apart: %s, owed' % (q_on['instrument'], q_on['verdict']))
# a thing of which the file alone moves one object's shape: not followed, and the row says which object and why
h_on, j_on = judged('judge_half_on', 'led.blend', True, contract='half')
assert j_on['by_geometry'] is False and j_on['geometry']['beside'] == ['BOB_marks'] and j_on['shaped_by_n'] == 1, (j_on['by_geometry'], j_on['geometry'], j_on['shaped_by_n'])
assert j_on['shape_led'] is True and j_on['ok'] is None and j_on['verdict'] == 'cannot be told', (j_on['shape_led'], j_on['ok'], j_on['verdict'], j_on['why'][:400])
assert '("proof_geometry") it is not followed either: the file alone changes the shape of BOB_marks' in j_on['why'] and 'which is not the data\'s' in j_on['why'], j_on['why'][:700]
assert 'where the data\'s side moves it by less than 0.02 px' in j_on['why'] and j_on['geometry']['beside_px'] > 3.0, j_on['why'][-300:]
assert any(o.get('what') == 'target BOB' and o.get('shape_led') for o in h_on['owed']) and h_on['ok'] is not True, (h_on['owed'], h_on['ok'])
print('the check, a thing of which the file alone moves one object\'s shape: %s, shape_led and owed: %s' % (j_on['verdict'], j_on['why'][-170:]))
# a thing whose surface is made anew: not followed, and the row says of which object the surface is not the same
x_on, y_on = judged('judge_lost_on', 'lost.blend', True, contract='lost')
print('the check, a surface made anew: %s (ok %s, led %s, own_moves %s, shape_led %s, by_geometry %s, shaped_by_n %s): %s' % (
    y_on['verdict'], y_on['ok'], y_on['led'], y_on.get('own_moves'), y_on['shape_led'], y_on.get('by_geometry'), y_on.get('shaped_by_n'), y_on['why'][-330:]))
assert y_on['by_geometry'] is False and y_on['geometry']['lost'] == ['BOB_weight'] and y_on['geometry']['led'] == ['BOB_weight'] and y_on['shaped_by_n'] == 1, (
    y_on['by_geometry'], y_on['geometry'], y_on['shaped_by_n'])
assert y_on['shape_led'] is True and y_on['ok'] is None and y_on['verdict'] == 'cannot be told', (y_on['shape_led'], y_on['ok'], y_on['verdict'], y_on['why'][:400])
assert '("proof_geometry") it is not followed either: the surface of BOB_weight is not the same surface at every state' in y_on['why'], y_on['why'][:700]
assert any(o.get('what') == 'target BOB' and o.get('shape_led') for o in x_on['owed']) and x_on['ok'] is not True, (x_on['owed'], x_on['ok'])

# ---------------------------------------------------------------- what is withheld of a shape-led thing, and of which
# `less`: the shape grows a little about its middle, so the window that goes along the path of its object still shows
# the thing. The picture a frame late (every frame shows what the file renders a frame before): its row fails by time,
# size or place. Of a `shape_led` thing such a failure is withheld (the rule of "Three failures of a right film,
# withheld"), with the key absent word for word as it was. Of a thing the key FOLLOWS it is not withheld: that thing is
# held to its own shape, and its failure stands. Of a thing the key does not follow it is withheld as before.
THREE = ("the data's motion at another time", "the data's motion at another size", "the data's motion at another place")
SAID = " (withheld, not a failure: the picture shows its shape, and the path and the steps it is held to here are its object's)"


def read_late(file, tr, place=False, by=1):
    """picture() on the frames of a file `by` frames late (frame f shows what the file renders at f - by) and a track."""
    d = root / ('film_' + file.split('.')[0])
    if not d.is_dir():
        d.mkdir()
        scene_of.render(exe, more / file, str(d / '%04d.png'), 1, FRAMES)
    pics = {f: str(d / ('%04d.png' % (f - by))) for f in ALL if (d / ('%04d.png' % (f - by))).is_file()}
    assert len(pics) == FRAMES - by, len(pics)
    r = proofs.picture(pics, tr, width=W, jobs=2, keep=True, by='exposed', place=place)
    named = [x for x in r['rows'] if str(x['what']).startswith('target')]
    assert len(named) == 1, [x['what'] for x in r['rows']]
    return r, named[0]


def judged_late(name, file, geometry, contract='led', place=False):
    """(the result, the named row, the track) of the picture a frame late against the track of that file."""
    row, tr = track(name, file, contract, geometry, frames=ALL)
    return read_late(file, tr, place) + (tr,)


tell = lambda x: dict(verdict=x['verdict'], ok=x['ok'], led=x['led'], own_moves=x.get('own_moves'), shape_led=x['shape_led'], withheld=x.get('withheld'),
                      object_reads=x.get('object_reads'), by_geometry=x.get('by_geometry'), follows=(x.get('geometry') or {}).get('follows'))
rr_off, rn_off = judged('judge_less_off', 'less.blend', False)                                       # the right film: the key absent
rr_on, rn_on = judged('judge_less_on', 'less.blend', True)                                           # and on
la_off, lk_off, tk_off = judged_late('late_less_off', 'less.blend', False)                           # a frame late: the key absent
la_on, lk_on, tk_on = judged_late('late_less_on', 'less.blend', True)                                # the key alone: the thing is followed
la_both, lk_both, _ = judged_late('late_less_both', 'less.blend', True, place=True)                  # with "proof_place" too
la_bare, lk_bare = read_late('less.blend', without(tk_on, skip=('geometry',)))                       # the key's own track, every word of the key taken off it
lh_off, lj_off, _ = judged_late('late_lesshalf_off', 'less.blend', False, contract='half')           # a thing the key does not follow: the key absent
lh_place, lj_place, _ = judged_late('late_lesshalf_place', 'less.blend', False, contract='half', place=True)      # "proof_place" alone
lh_both, lj_both, _ = judged_late('late_lesshalf_both', 'less.blend', True, contract='half', place=True)          # both keys
lw_on, lx_on, _ = judged_late('late_wide_on', 'wide.blend', True)                                    # a shape that grows much, the key on: followed
for n_, x_ in (('the right film, the key absent', rn_off), ('the right film, the key on', rn_on), ('the key absent', lk_off), ('the key on', lk_on),
               ('both keys', lk_both), ('the key\'s track without the key\'s words', lk_bare), ('a thing the key does not follow, the key absent', lj_off),
               ('that thing, "proof_place" alone', lj_place), ('that thing, both keys', lj_both), ('a shape that grows much, the key on', lx_on)):
    print('withheld or not, a shape that grows a little, the picture a frame late: %s: %s | %s' % (n_, tell(x_), x_['why'][-260:]))
# the right film (the control of what follows): no failure and nothing withheld, the key absent or on
for x_, r_ in ((rn_off, rr_off), (rn_on, rr_on)):
    assert x_['ok'] is None and r_['ok'] is not False and x_['withheld'] == [] and 'withheld' not in r_ and x_['shape_led'] is True, (tell(x_), r_['ok'], r_.get('withheld'))
assert 'geometry' not in rn_off and rn_on['by_geometry'] is True and rn_on['geometry']['follows'] is True, (tell(rn_off), tell(rn_on))
# the key absent: withheld, as the rule says it (the row carries no word of the key, and its last words are the rule's)
for x_, r_ in ((lk_off, la_off), (lj_off, lh_off), (lj_place, lh_place)):
    assert x_['shape_led'] is True and 'geometry' not in x_ and 'by_geometry' not in x_ and 'proof_geometry' not in x_['why'], tell(x_)
    assert x_['ok'] is None and x_['verdict'] == 'cannot be told' and x_['withheld'] and set(x_['withheld']) <= set(THREE) and x_['object_reads'] == x_['withheld'][0], tell(x_)
    assert x_['why'].endswith(SAID) and all('%s: ' % k_ in x_['why'] for k_ in x_['withheld']) and r_.get('withheld') == 1, (x_['why'][-600:], r_.get('withheld'))
assert not any('geometry' in x for x in tk_off['regions']) and 'geometry' not in tk_off, 'the key absent: a word of the key in the track'
# the key's own track with every word of the key taken off it (the same paths; nothing for the check to read of the key): withheld, the failure's own words whole
assert 'geometry' not in lk_bare and 'by_geometry' not in lk_bare and lk_bare['shape_led'] is True and lk_bare['ok'] is None and lk_bare['verdict'] == 'cannot be told', tell(lk_bare)
assert lk_bare['withheld'] and lk_bare['withheld'][0] == lk_on['verdict'] == lk_bare['object_reads'] and lk_bare['why'].endswith(SAID) and la_bare.get('withheld') == 1, (
    tell(lk_bare), tell(lk_on), la_bare.get('withheld'))
assert not lk_on['verdict'].endswith('time') or ('%s: %s' % (lk_on['verdict'], lk_on['why'])) in lk_bare['why'], (lk_on['why'], lk_bare['why'][-700:])
# a thing the key follows (its middle stands, so it is still `shape_led`) keeps its failure: nothing of it is withheld
for x_, r_ in ((lk_on, la_on), (lk_both, la_both), (lx_on, lw_on)):
    assert x_['by_geometry'] is True and x_['geometry']['follows'] is True and x_['shape_led'] is True, tell(x_)
    assert x_['ok'] is False and x_['verdict'] in THREE and x_['withheld'] == [] and x_['object_reads'] is None and SAID not in x_['why'], tell(x_)
    assert r_['ok'] is False and 'withheld' not in r_, (r_['ok'], r_.get('withheld'))
assert lk_both['verdict'] == lk_on['verdict'], (tell(lk_both), tell(lk_on))                           # ("proof_place" reads the file against the data, and here they are one)
# a thing the key does not follow is withheld with both keys as with "proof_place" alone: the same kinds, the same words, and the key's reason after them
assert lj_both['by_geometry'] is False and lj_both['geometry']['follows'] is False and lj_both['geometry']['beside'] == ['BOB_marks'] and lj_both['shape_led'] is True, tell(lj_both)
assert lj_both['ok'] is None and lj_both['verdict'] == 'cannot be told' and lh_both.get('withheld') == 1, (tell(lj_both), lh_both.get('withheld'))
assert lj_both['withheld'] == lj_place['withheld'] and lj_both['object_reads'] == lj_place['object_reads'], (tell(lj_both), tell(lj_place))
assert lj_both['why'].startswith(lj_place['why']) and '("proof_geometry") it is not followed either' in lj_both['why'][len(lj_place['why']):], lj_both['why'][-500:]
print('withheld or not: the key absent: withheld (%s); the key\'s track without its words: withheld (%s); a thing the key follows: its failure stands (%s; with '
      '"proof_place" too: %s; a shape that grows much: %s); a thing it does not follow, both keys: withheld (%s)' % (
          ', '.join(lk_off['withheld']), ', '.join(lk_bare['withheld']), lk_on['verdict'], lk_both['verdict'], lx_on['verdict'], ', '.join(lj_both['withheld'])))

# ---------------------------------------------------------------- the key's way from a run's config to the task's list
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401  (the modules in the group folders of the install are found from here on)
import proofrun  # noqa: E402
no_run = root / 'no_run'
no_run.mkdir()
spec_off = proofrun.plan(no_run, dict(proof=True, proof_picture='exposed'))[0]
spec_on = proofrun.plan(no_run, dict(proof=True, proof_picture='exposed', proof_geometry=True))[0]
assert 'geometry' not in spec_off and spec_on.get('geometry') is True and {k: v for k, v in spec_on.items() if k != 'geometry'} == spec_off, (spec_off, spec_on)
for name, more_ in (('off', {}), ('on', dict(geometry=True))):       # from the list to the tracker: the proof of a shot, as the task runs it
    spec = dict(contract=str(more / 'contracts_led.json'), data=str(more / 'data'), fps=24, picture_by='exposed', telemetry=False, program_tests=False, width=W,
                jobs=2, shots=[dict(id=SHOT, blend=str(more / 'led.blend'), frames=FRAMES, frames_before=BEFORE,
                                    pictures={str(f): str(root / 'film_led' / ('%04d.png' % f)) for f in ALL})], **more_)
    (root / ('SPEC_%s.json' % name)).write_text(json.dumps(spec))
    proofs.all_of(root / ('SPEC_%s.json' % name), root / ('proof_' + name), log=lambda *a: None)
    tr_ = json.loads((root / ('proof_' + name) / ('track_%s.json' % SHOT)).read_text())
    pic_ = [r for r in json.loads((root / ('proof_' + name) / 'proof.json').read_text())['results'] if r.get('kind') == 'picture']
    assert len(pic_) == 1 and pic_[0].get('by') == 'exposed' and not pic_[0].get('error'), [(r.get('kind'), r.get('error')) for r in pic_]
    rows_ = [x for x in pic_[0]['rows'] if str(x['what']).startswith('target')]
    assert ('geometry' in tr_) is (name == 'on') and len(rows_) == 1 and rows_[0].get('by_geometry') is (True if name == 'on' else None), (
        name, 'geometry' in tr_, rows_[0].get('by_geometry'))
    assert rows_[0]['shape_led'] is (name == 'off'), (name, rows_[0]['shape_led'])
print('the key in the task\'s list ok: `geometry` only where the config asks for it; with it in the list the proof of a shot follows the thing by its geometry')
print('proof_geometry ok (%.0f s)' % (time.time() - t0))
