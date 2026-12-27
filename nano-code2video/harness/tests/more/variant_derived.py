# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Config `variant_derived`: a variant whose setting changes the scene's data is held, where the kit derives a
value from the data, to the kit's derivation for its own data, and to the film in everything else.

Without the key such a variant can never be made in a scene whose motion is led by data: the build gives every
object that hangs on a bound channel the motion steps that channel's data needs (kit/channels.py, bind_shot), a
camera that rides a channel is where that channel's data puts it, and the comparison with the film
(kit/samecam.py) asks both to be the film's numbers.

1. The plan (drivers/variant.py, no Blender). Without the key, and with any value but true, the plan of every
   variant is what it was. With it, a variant that leaves the data alone has the same plan to the last byte; a
   variant that changes the data gets the two data folders in the SPEC of its comparison (beside the lock's file
   and beside the film's lock; under a finish: `src` and a read-only `filmlock`), and the task that compares is
   marked, with whether the contract has the block `data`.
2. The record (variant.derived_record). A marked task is admitted only when its report shows the comparison on
   the data for this shot and, where the contract has the block, the three rules of the kit's lock all true.
3. The comparison (kit/samecam.py in Blender, a rig on a cart built twice by channels.bind_shot, once on the
   film's data and once on other data):
   a. the honest file on other data is `same` with `data` in the SPEC and is refused without it, with the
      sentences of today; the report names every object whose steps are the data's with the four numbers, and they
      are the numbers bind_shot itself reported;
   b. a protected value changed by hand in the file on other data is refused with the sentence of today: steps
      above the need, steps that are neither number, steps of a thing no channel carries, a flag, the camera's own
      offset on its carrier (a location, a delta, a parent inverse, the carrier's scale), a lens number no channel
      is bound to, the focus target's own offset, the shutter, the range;
   c. what only the rules of the lock can see is refused by them: steps left at the film's number below this
      data's need, a channel that is no longer bound (an object's, the lens's);
   d. a way from the camera to the root that is not plain (a constraint, also one switched off; a driver; a
      rigid body; a bone parent; a curve path) is read as the world matrix, in the new file alone and in both, and
      is refused as today; the focus target the same way;
   e. the stated limit: an own number of steps that lies above this data's need and under the film's is refused;
   f. without `data` in the SPEC the report has the keys it always had; a scene whose contract has no block
      `data` is compared number for number although `data` is given;
   g. the motion steps go by the record of the kit's own writing, not by equal numbers: an author's number that
      happens to be what the film's data needs, lowered by hand to what the new data needs, is refused; so is a
      thing hung on a carrier by hand with the steps the carrier's data needs, and a thing set by hand to the
      film's number where the kit wrote that number for the film's data; a file without the record is refused;
   h. (a shot of 48 frames, so that a change can lie between the frames the lock plays) a component a channel
      leads has one writer: a curve or a driver in another datablock that reaches it through a pointer path (from
      the camera object, the scene, the arm, a thing beside the camera; the lens, the carrier of the camera, the
      carrier of the focus target, the aperture), a curve in an NLA strip, the same numbers written twice, a
      second curve of the led datablock itself under another path, a constraint or a rigid body on a led thing,
      an IK chain that reaches a led bone are each refused by name, in the new file and in the film's; so is
      a curve of another datablock that writes another value of a led thing or of the camera's way; a
      path that cannot be followed and a driver that runs Python are refused in or into a led datablock and are
      nothing elsewhere; a parent of a led thing is listed and not refused;
   i. and it is the data as the file plays at every frame and every moment of an exposure: data that the file
      cannot hold at one frame (Blender clamps the lens) is refused with the frame and the two values, at a
      frame and at a moment inside an exposure that the lock does not play;
   j. what carries a led thing stands as in the film's: a parent that no data leads is listed and passes where it
      stands as in the film (also where the author moves it alike in both files, and where another object stands
      in its place); moved in the new file alone by a curve, by a constraint, by a driver, or swapped for an
      object that is in the film's place at frame 1 only, it is refused with the frame, the two places and the
      first thing on the way whose own place differs; a led thing hung under another led thing is refused; so
      are a led thing's own values that no channel leads;
   k. the writers that were right in the kit and had no row: a curve in an NLA strip inside a strip inside a
      strip, a curve of another datablock that writes the camera's data (the shift, the depth of field) or the
      focus target's way, a led thing's own size that changes after the first moment read; and a led component
      off by a tenth more than the kit's tolerance is refused where a tenth less passes;
   l. it is the data at every moment Cycles renders anything of the file at, not at the camera's moments alone:
      a carrier, a led thing's own size and the influence of the action that holds the data, each right at the
      camera's moments and off between them, are refused with the moment; in a file where a thing has more steps
      than the camera a fault at a moment of that thing's grid is refused, and a fault that lives between two
      moments of the largest steps of the file is the stated limit and is the same shot; where the film's file
      alone has the thing with the most steps, a carrier of the film's that is off at that thing's moments only
      is refused all the same (the moments are those of the largest steps of either file);
   m. no right file is refused by the finer grid: a thing with 7 steps beside a camera with 1, the most steps
      on a hidden thing, more steps in the variant's file alone or in the film's alone are each the same shot,
      and the record says the steps and the number of moments read;
   n. the two contracts are held against each other before anything is read: a channel only one of them declares
      (the variant's or the film's), a channel bound to another object, index, path, bone or kind, a channel
      declared twice, the block's rate, handle, noise, rides or program, the shots and which of them the data
      leads, a contract without the block, are each refused by words that name the channel, the key and the
      side, also for a variant made at a smaller size; a led thing that only one file has is refused by name;
   o. a file that another renderer than Cycles renders cannot be told and is refused by that renderer's name,
      though its twin by Cycles is the same shot; without `data` in the SPEC nothing changes for it;
   p. the things Cycles blurs along a velocity and not at those moments are named in the record of each file, as
      a render is handed the file at every frame that is compared: an attribute named velocity on the mesh, one
      that geometry nodes store on the mesh or on points that they make (at every frame; from frame 5 on only,
      and the frames are said; in a render but not in the view), on what a collection instances, on a thing
      hidden in the view, on curves; a volume of a file with a velocity grid (by the grid's own name, by the
      name Blender finds for it when it loads the file's grids, as three grids of one number each; not by a
      name set by hand, by other names or in other letter case), a cache of a file, a fluid domain; a thing
      whose own motion blur is off is named with that, and a volume without a file is not named. The asking
      leaves the open file as it found it (every plain setting read back, also with a render border; no byte
      on disk), a file that is not left so is an error; a file with a strip and a compositor that writes, and
      one whose output is a movie, are asked all the same and nothing is written; two files whose motion blur
      is off are not asked; and a smaller variant that is saved after the asking is the shot again;
   q. a file that animates WHICH moments of a frame Cycles reads cannot be told and is refused by name before a
      frame of either file is read: the length of the exposure, the position of the shutter, the motion blur
      switch of the render and of a view layer, an object's motion steps, motion blur switch and deformation
      motion switch (the camera's too), written by a curve (by Blender's own call or made by hand, in the
      thing's own action or from another datablock through a pointer, the value named in brackets, a path that
      cannot be followed, a curve that is switched off), by a curve of an NLA strip on a track that is switched
      off, or by a driver of each of Blender's five types (one of them switched off; one on a view layer's
      switch by Blender's own call); in the new file, in the film's, and in both alike (a right pair: the price
      of the rule), also where the curve holds the standing value at every frame. What is animated and is none
      of these (rolling shutter, a custom property of such a name, such a name on a thing that has no such
      value, another value of an object's Cycles settings) is the same shot, and rolling shutter is read as the
      file plays it at every frame: keyed in one file and standing at the first key's value in the other it is
      refused from the second frame on; without `data` and in a scene whose contract has no block nothing
      changes;
   r. what else says at which moments Cycles reads a frame is the same plain value in both files: the motion
      blur switch of a view layer that is rendered, off in the new file alone or in the film's alone, on other
      data, on the film's data and in a scene whose contract has no block, is refused by name (and is the same
      shot without `data`: the base does not read it); off in both it is the same shot, read at every moment
      all the same; a second view layer that one file alone renders is refused, one that is not rendered is
      nothing; a vector pass, the switch that holds a render from the interface to one layer, time remapping
      or a frame step in one file alone are each refused; a led file that renders a vector pass without motion
      blur is refused by name before a frame is read (the frames before the first and after the last are not
      compared), a file that no data leads is not; the deformation motion switch of one object alone is
      refused; a shutter curve whose points and handles are the same and that Cycles weighs otherwise outside
      its points alone (its extension; the rig says the 256 weights itself: the same between the points, less
      than 1 apart outside them) is refused with the number of places and the first of them, and is the same
      shot where the shutter is not protected; another object as the scene's camera with other motion steps is
      refused by that, and so is a camera that is not among the scene's objects (kept in the file by a fake
      user, or by a scene that is the scene's background) with other motion steps, while one that nothing
      keeps is not saved and the file cannot be compared; a second camera that one marker binds is the camera
      at every frame (the same shot; with other motion steps the object's row), and with a marker for each of
      two cameras the camera changes inside the shot and is refused as it always was, with the frame;
   s. a file is played through ONE view layer, the one its window stood at when it was saved. Of two rendered
      view layers that hold different things: a thing no channel leads in the other layer alone is the same
      shot (its place is compared in no layer); a LED thing in the other layer alone cannot be told and is
      refused by name before a frame is read, with the thing, the channel and the layer that is played, in the
      new file alone, in the film's alone and in both; where the window stood at the second layer, which holds
      the led thing, that layer is the one played and it is the same shot. The record is admitted only where
      neither file has such a thing;
   t. what weighs a velocity is the same in both files, read as a render is handed each file at every frame
      that is compared: a volume's velocity_scale and velocity_unit, a mesh sequence cache's velocity_scale and
      its cache file's velocity_name and velocity_unit. What was read is in the report of each file; each of
      the five in the variant's file alone is refused by name with the frame and the two values; a scale that
      is keyed alike in both files is the same shot (read at every frame), keyed in the variant's alone it is
      refused from the frame where the two part; a thing that one file alone has is named and not held.
   u. where a led thing is in the world is read as the file PLAYS it, not where the thing itself stands: through
      the layer a file is played through Blender writes the played place back to the thing at every moment (so
      no comparison can tell the two apart there, and the row says so), through a second scene that holds the
      thing and is played to another frame it does not, and the kit still says the played place.
   v. a file on its own data is read in ONE pass unless the SPEC asks for several processes (`parts`), whatever
      the node has, and the report says so. Where they are asked for, every process but the first plays the shot
      from its first frame as one pass plays it before it reads its own frames, and the report is the report of
      one pass to the last bit (also where more moments are read within a frame than the camera has): a value
      that a ring of drivers sets at an early frame and that shows at a later one (a wrong variant that one pass
      refuses) is refused at 1, 2 and 3 processes and where none is asked; a ring that counts every evaluation
      of a file stands, at the frame two processes share, where one pass stands, in the new file and in the
      film's; a file with a simulation, a driver that reads its own value or a second writer is read in one pass
      and the report says why; parts that are dropped, joined in another order or off by one bit at a shared
      frame are not joined.
   w. the comparison is told the end of its task (variant.py names the file the node writes it into, with the key
      on only) and fits it or says by name that it does not: with an end far off it is the comparison it was and
      the report says the end; with an end that has passed it is refused after its first frames with the frames,
      the moments, what is still to do and the time; a file that is no time is refused; what the reading and the
      asking still cost is counted for both files; and a comparison that is stopped before its end leaves a
      report that says so, not a missing one.
A row that asks for the same shot also asks what the rig said it made, so that it fails when its case is not made.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'core'))
from fixture import *  # noqa: E402,F401,F403
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _variant_util import blender  # noqa: E402
import c2vtree  # noqa: E402,F401
import evidence  # noqa: E402
import variant as V  # noqa: E402

# ---------------------------------------------------------------- 1. the plan
s = module()
scene(s, two=True)
con = json.loads((s.HAND / 'contracts.json').read_text())
con['settings'] = {'weather': {'default': 'rain', 'values': ['rain', 'dry']}, 'night': {'default': False, 'data': True}}
for d in (s.HAND, s.SET):
    write(d / 'contracts.json', con)
W, H = 256, 144


def carried_out(d, name, body):
    """Stand where a task's result would be: a generation with a file of that name."""
    shutil.copytree(d / 'inputs', d / 'gen')
    (d / 'work').unlink()
    (d / 'work').symlink_to('gen')
    (d / 'gen' / 'out' / name).write_bytes(body * 300)
    return d / 'work' / 'out' / name


def group(sid, blend, frames):
    return dict(sid=sid, blend=str(blend), expect_s=5.0, frames=frames, length=frames, pick=None, version=sid + 'a',
                sha256=hashlib.sha256(Path(blend).read_bytes()).hexdigest())


data = root / 'data'
data.mkdir()
for n, body in (('channels.npz', b'c' * 99), ('events.jsonl', b'{"t": 0}\n')):
    (data / n).write_bytes(body)
write(data / 'META.json', dict(program='simulate.py', rate=480.0))
(root / 'simulate.py').write_text('print("data")\n')
with_data = lib.files_of(s.SET) + [(data, 'out/data'), (root / 'simulate.py', 'out/simulate.py')]
m1 = deliver(s)
s.lock('S1a', 'S1', [m1], 'wide')
s.lock('S2a', 'S2', [], 'wide')
lock1 = s.code_task('lock_S1d', with_data, lib.read_json(run / 'tasks' / 'lock_S1a.json')['cmd'], minutes=8, excl=True)
b1 = carried_out(lock1, 'scene_s1.blend', b'one')
lock2 = s.code_task('lock_S2d', with_data, lib.read_json(run / 'tasks' / 'lock_S2a.json')['cmd'], minutes=8, excl=True)
carried_out(lock2, 'scene_s2.blend', b'two')
spec = dict(ambient=0.35, size='wide', protect=['camera', 'shutter', 'focus'])
fin = s.code_task('lk_S2_dim', [], "cd ~/work && mkdir -p out && blender -b --disable-autoexec src/scene_s2.blend -t 8 --python-exit-code 1 "
                  "-P ~/kit/lookpass.py -- '%s' out/scene_s2.blend S2 %d %d > out/log.txt 2>&1" % (json.dumps(spec), W, H),
                  minutes=10, excl=True, ro=['%s:src' % (lock2 / 'work' / 'out')])
b2 = carried_out(fin, 'scene_s2.blend', b'fin')
(run / 'farm').mkdir(parents=True, exist_ok=True)
write(run / 'farm' / 'plan.json', dict(groups=[group('S1', b1, 9), group('S2', b2, 12)], created=time.time()))
conf = lib.read_json(run / 'config.json')


def plan(name, *args, **key):
    """The plan of a variant, with the scene's config as it is or with `variant_derived` set to a value."""
    write(run / 'config.json', dict(conf, **key))
    try:
        return V.resolve(run, name, V.parse(list(args))[0])
    finally:
        write(run / 'config.json', conf)


NIGHT, DRY = ('night', '--set', 'night=true'), ('dry', '--set', 'weather=dry')
night, dry = plan(*NIGHT), plan(*DRY)
assert night['settings']['data'] and not dry['settings']['data']
for row in night['shots'] + dry['shots']:
    assert all('derived' not in m and '"data"' not in m['cmd'] and not any(x.endswith(':filmlock') for x in m['ro']) for m in row['make']), row['make']
for value in (False, None, 'true', 1, 'yes'):                        # only true switches it on
    assert plan(*NIGHT, variant_derived=value) == night and plan(*DRY, variant_derived=value) == dry, value
assert plan(*DRY, variant_derived=True) == dry                         # a variant that leaves the data alone: the same plan, whole
on = plan(*NIGHT, variant_derived=True)
assert {k: v for k, v in on.items() if k != 'shots'} == {k: v for k, v in night.items() if k != 'shots'}
one, = on['shots'][0]['make']                                          # the lock alone: the data lies beside the two files
was, = night['shots'][0]['make']
assert one['derived'] == dict(block=False) and {k: v for k, v in one.items() if k not in ('cmd', 'derived')} == {k: v for k, v in was.items() if k != 'cmd'}
assert one['cmd'].endswith("""-P samecam.py -- film/scene_s1.blend '{"data": {"new": "out", "old": "film", "sid": "S1", "until": "DEADLINE"}, "protect": ["camera", "shutter", "focus"]}' """
                           'out/samecam.json >> out/samecam.log 2>&1'), one['cmd']
assert one['cmd'].replace('"data": {"new": "out", "old": "film", "sid": "S1", "until": "DEADLINE"}, ', '') == was['cmd']
assert 'DEADLINE' not in was['cmd'] and 'until' not in was['cmd']         # (the key off: the task's end is named nowhere, and nothing reads it)
again, look = on['shots'][1]['make']                                   # a lock and a finish: the finish compares, the data lies beside the locks
was_again, was_look = night['shots'][1]['make']
assert again == was_again and 'samecam' not in again['cmd']
assert look['derived'] == dict(block=False) and look['ro'] == was_look['ro'] + ['%s:filmlock' % (run.resolve() / 's' / 'lock_S2d' / 'work' / 'out')], look['ro']
assert look['cmd'].replace('"data": {"new": "src", "old": "filmlock", "sid": "S2", "until": "DEADLINE"}, ', '') == was_look['cmd'] != look['cmd']
assert {k: v for k, v in look.items() if k not in ('cmd', 'derived', 'ro')} == {k: v for k, v in was_look.items() if k not in ('cmd', 'ro')}
# a scene led by data (the contract has the block `data`, the scene pinned a version): the mark says so
seed = run / 's' / 'lock_S1d' / 'inputs' / 'out'
write(run / 'stage' / '2-build.json', dict(data=dict(pin={n: V.digest(seed / n) for n in ('data/channels.npz', 'data/events.jsonl', 'data/META.json', 'simulate.py')})))
write(s.HAND / 'contracts.json', dict(con, data=dict(program='simulate.py', rate=480.0, channels=[dict(name='level', kind='free', what='')])))
led = plan(*NIGHT, variant_derived=True)['shots'][0]['make'][0]
assert led['derived'] == dict(block=True) and '"data": {"new": "out", "old": "film", "sid": "S1", "until": "DEADLINE"}' in led['cmd']
assert all('derived' not in m for m in plan(*NIGHT)['shots'][0]['make'])
write(s.HAND / 'contracts.json', con)
(run / 'stage' / '2-build.json').unlink()
print('1. the plan: the same without the key and for a variant that leaves the data alone; the data folders for one that changes it', flush=True)

# ---------------------------------------------------------------- 2. the record
TRUE = dict(data_match_ok=True, data_noise_ok=True, data_sampling_ok=True)
ROW = dict(object='PART_blade', film=1, variant=3, film_needs=1, variant_needs=3, channel='spin')
PLAYED = [dict(components=26, moments=27), dict(components=26, moments=27)]
LAYER = 'the motion blur switch of view layer "ViewLayer"'
LAID = {LAYER: True, 'the vector pass of view layer "ViewLayer"': False, 'the view layers that are rendered': ['ViewLayer'],
        'the one view layer that a render from the interface is held to': None, 'time remapping': [100, 100], 'the frame step': 1}      # what rule 8 reads of a file of the rig
good = dict(sid='S1', block=True, led=True, rules=TRUE, why=[], pin={}, channels=['cart', 'spin'], steps=[ROW, dict(ROW, object='PART_b'), dict(ROW, channel='dip')],
            camera=['own values', 'own values'], focus=[None, None], record=[True, True], played=PLAYED, writers=[[], []], off=[[], []], hang=[[], []],
            carried=dict(things=4, moments=27, unread=0, only=[]), contracts=dict(same=True, channels=7, shots=1, differ=[]), engine=['CYCLES', 'CYCLES'],
            velocity=[[], []], animated=[[], []], outside=[[], []], exposed=[LAID, LAID], unplayed=[[], []], layer=['ViewLayer', 'ViewLayer'], weighed=[[], []],
            grid=dict(steps=[1, 1], camera=[1, 1], above=[0, 0], moments=2, at=[-0.25, 0.25]))
rec = V.derived_record(evidence, dict(same=True, frames=9, exposure=2, derived=good), 'S1', True)
assert rec == dict(rules=TRUE, channels=['cart', 'spin'], steps=3, steps_by_channel=dict(spin=2, dip=1), camera=['own values', 'own values'], focus=[None, None], pin={},
                   played=PLAYED, carried=good['carried'], grid=dict(steps=[1, 1], moments=2), velocity=[[], []]), rec
EVERY = 'not held to its own data at every frame'
WHERE, BOUND = 'not held to its own data wherever it is rendered', 'not found to lay the data on the file the same way'
ALIKE = 'not found to be exposed the same way'
for bad, word in ((None, 'not compared on its own data'), (dict(good, sid='S2'), 'not compared on its own data'),
                  ({k: v for k, v in good.items() if k != 'steps'}, 'not compared on its own data'),
                  (dict(good, block=False), 'not compared on its own data'), (dict(good, rules='yes'), 'not compared on its own data'),
                  (dict(good, rules=None), 'the rules of the lock were not run'), (dict(good, rules={}), 'the rules of the lock were not run'),
                  (dict(good, rules=dict(TRUE, data_sampling_ok=False), why=['channel spin turns']), 'not what the kit derives from its own data: channel spin turns'),
                  (dict(good, rules=dict(TRUE, data_match_ok=None)), 'not what the kit derives'),
                  (dict(good, rules={k: v for k, v in TRUE.items() if k != 'data_noise_ok'}), 'not what the kit derives'),
                  # a shot the data leads: the record of both builds, no second writer, every led component read at every frame
                  (dict(good, record=[True, False]), EVERY), (dict(good, record=[None, True]), EVERY), ({k: v for k, v in good.items() if k != 'record'}, EVERY),
                  (dict(good, writers=[['a curve'], []]), EVERY), (dict(good, writers=[[], ['a driver']]), EVERY), ({k: v for k, v in good.items() if k != 'writers'}, EVERY),
                  (dict(good, off=[['frame 3'], []]), EVERY), (dict(good, off=[[], ['frame 3']]), EVERY), ({k: v for k, v in good.items() if k != 'off'}, EVERY),
                  ({k: v for k, v in good.items() if k != 'played'}, EVERY), (dict(good, played=PLAYED[:1]), EVERY),
                  (dict(good, played=[PLAYED[0], dict(components=26, moments=8)]), EVERY), (dict(good, played=[dict(components=26)] * 2), EVERY),
                  # and what carries every led thing compared with the film's at every frame
                  ({k: v for k, v in good.items() if k != 'carried'}, EVERY), (dict(good, carried=None), EVERY), (dict(good, carried=dict(things=4)), EVERY),
                  (dict(good, carried=dict(good['carried'], moments=8)), EVERY),
                  # the two contracts bind the same channels the same way; no led thing in one file alone; Cycles in both; every moment of the largest steps
                  ({k: v for k, v in good.items() if k != 'contracts'}, BOUND), (dict(good, contracts=dict(good['contracts'], same=False)), BOUND),
                  (dict(good, contracts=dict(good['contracts'], differ=['channel turn is declared by the film\'s contract only'])), BOUND),
                  (dict(good, contracts=True), BOUND), (dict(good, led=False, contracts=None), BOUND),
                  (dict(good, carried=dict(good['carried'], only=['Object "RIG_turn"'])), WHERE), (dict(good, carried={k: v for k, v in good['carried'].items() if k != 'only'}), WHERE),
                  (dict(good, engine=['CYCLES', 'BLENDER_EEVEE_NEXT']), WHERE), (dict(good, engine=['BLENDER_WORKBENCH', 'CYCLES']), WHERE),
                  ({k: v for k, v in good.items() if k != 'engine'}, WHERE), ({k: v for k, v in good.items() if k != 'grid'}, WHERE),
                  ({k: v for k, v in good.items() if k != 'velocity'}, WHERE), (dict(good, velocity=[[]]), WHERE),
                  # the plain values that say at which moments Cycles reads a frame are the same in the two files, led or not
                  ({k: v for k, v in good.items() if k != 'exposed'}, ALIKE), (dict(good, exposed=[LAID, dict(LAID, **{LAYER: False})]), ALIKE),
                  (dict(good, exposed=[dict(LAID, **{'time remapping': [100, 200]}), LAID]), ALIKE), (dict(good, exposed=[LAID]), ALIKE),
                  (dict(good, exposed=[{}, {}]), ALIKE), (dict(good, exposed=LAID), ALIKE), (dict(good, led=False, exposed=[LAID, {}]), ALIKE),
                  # nothing in either file animates which moments Cycles reads
                  ({k: v for k, v in good.items() if k != 'animated'}, WHERE), (dict(good, animated=None), WHERE), (dict(good, animated=[[]]), WHERE),
                  (dict(good, animated=[['the length of the exposure of Scene "Scene" is written by a curve'], []]), WHERE),
                  (dict(good, animated=[[], ['the number of motion steps of Object "SET_wall" is written by a driver']]), WHERE),
                  ({k: v for k, v in good.items() if k != 'outside'}, WHERE), (dict(good, outside=[[]]), WHERE),
                  (dict(good, outside=[['the vector pass of view layer "ViewLayer" is rendered without motion blur'], []]), WHERE),
                  (dict(good, outside=[[], ['the vector pass of view layer "ViewLayer" is rendered without motion blur']]), WHERE),
                  # every led thing is in what the view layer plays through which the file is played
                  ({k: v for k, v in good.items() if k != 'unplayed'}, WHERE), (dict(good, unplayed=[[]]), WHERE), (dict(good, unplayed=None), WHERE),
                  (dict(good, unplayed=[['Object "RIG_dip", which channel dip leads, is not played by view layer "ViewLayer"'], []]), WHERE),
                  (dict(good, unplayed=[[], ['Object "RIG_dip", which channel dip leads, is not played by view layer "ViewLayer"']]), WHERE),
                  # what weighs a velocity was read in both files
                  ({k: v for k, v in good.items() if k != 'weighed'}, WHERE), (dict(good, weighed=[[]]), WHERE), (dict(good, weighed=None), WHERE),
                  (dict(good, grid=dict(good['grid'], moments=1)), WHERE), (dict(good, grid=dict(good['grid'], moments=4)), WHERE),
                  (dict(good, grid=dict(good['grid'], steps=[1, 3])), WHERE), (dict(good, grid=dict(steps=[1, 1])), WHERE)):
    try:
        V.derived_record(evidence, dict(same=True, frames=9, exposure=2, derived=bad), 'S1', True)
    except ValueError as e:
        assert word in str(e), (bad, str(e))
    else:
        raise AssertionError('admitted: %r' % (bad,))
unled = dict(good, led=False, record=[None, None], played=[dict(components=0, moments=0)] * 2)       # a shot of the scene that the data does not lead
assert V.derived_record(evidence, dict(same=True, frames=9, exposure=2, derived=unled), 'S1', True)['played'] == unled['played']
free = dict(good, block=False, led=False, rules=None, steps=[], channels=[])       # a scene whose contract has no block: nothing is derived, no rules
assert V.derived_record(evidence, dict(derived=free), 'S1', False)['steps'] == 0
try:
    V.derived_record(evidence, dict(derived=free), 'S1', True)
except ValueError as e:
    assert 'not compared on its own data' in str(e)
else:
    raise AssertionError('a report without the block was admitted for a contract that has it')

# the scheduler (stage_make) with stand-in files of a finished task: a shot planned with the key is admitted only with
# that record; a shot planned without it is admitted as it always was, and its record has no such entry
write(s.HAND / 'contracts.json', dict(con, data=dict(program='simulate.py', rate=480.0, channels=[dict(name='level', kind='free', what='')])))
write(run / 'stage' / '2-build.json', dict(data=dict(pin={n: V.digest(seed / n) for n in ('data/channels.npz', 'data/events.jsonl', 'data/META.json', 'simulate.py')})))
SMALL = ('--set', 'night=true', '--shots', 'S1', '--res', '128', '72')
write(run / 'config.json', dict(conf, variant_derived=True))
v_on, p_on, _ = V.create(run, 'wired', V.parse(list(SMALL))[0])
write(run / 'config.json', conf)
v_off, p_off, _ = V.create(run, 'unwired', V.parse(list(SMALL))[0])
assert p_on['shots'][0]['make'][-1]['derived'] == dict(block=True) and 'derived' not in p_off['shots'][0]['make'][-1]
made = root / 'made' / 'out'
for d in ('check', 'preview', 'data'):
    (made / d).mkdir(parents=True)
(made / 'scene_s1.blend').write_bytes(b'new' * 400)
lens = dict(name='CAM_S1', lens=50.0)
write(made / 'preview' / 'build_report.json', dict(base=dict(ok=True), shots=[dict(id='S1', ok=True, camera=lens)], saved='scene_s1.blend',
                                                   settings=dict(values=dict(night=True))))
write(made / 'check' / 'check.json', dict(shot='S1', errors=[], rules={k: True for k in V.TECHNICAL}, as_delivered=dict(camera=lens),
                                          timing=dict(est_frame_s=2.0), blend_sha256=V.digest(made / 'scene_s1.blend')))
for n in V.DATA_FILES:
    (made / 'data' / n).write_text('data of the night')
HAND_CON = json.loads((s.HAND / 'contracts.json').read_text())
write(made / 'contracts.json', HAND_CON)                                 # the contract beside the lock's file: the scene's own
REPORT = dict(same=True, groups=['camera', 'shutter', 'focus'], paths=[], frames=9, tolerance=1e-6, against_sha256=p_on['shots'][0]['source_sha256'],
              resized=[128, 72], blend_sha256=V.digest(made / 'scene_s1.blend'), exposure=2)


class Seen(Exception):
    pass


def admitted(v, p, report):
    """What the scheduler records of the shot when its task ended with this report of the comparison."""
    write(made / 'samecam.json', report)
    got = {}

    def check(lib_, jobs, verify):
        got['info'] = verify('mk_S1', made)
        raise Seen()

    with patch.object(V, 'tasks_done', check):
        try:
            V.stage_make(lib, v, p, tree / 'kit')
        except Seen:
            return got['info']['camera']
    raise AssertionError('the stage went on without the task')


assert admitted(v_on, p_on, dict(REPORT, derived=good))['derived'] == rec
for bad, word in ((REPORT, 'not compared on its own data'), (dict(REPORT, derived=dict(good, sid='S2')), 'not compared on its own data'),
                  (dict(REPORT, derived=dict(good, rules=dict(TRUE, data_match_ok=False), why=['channel cart: no curve'])), 'not what the kit derives from its own data: channel cart'),
                  (dict(REPORT, derived=dict(good, rules=None)), 'the rules of the lock were not run'),
                  (dict(REPORT, derived=dict(good, writers=[['a curve'], []])), EVERY), (dict(REPORT, derived=dict(good, record=[True, None])), EVERY),
                  (dict(REPORT, derived=dict(good, played=[dict(components=26, moments=8)] * 2)), EVERY),
                  (dict(REPORT, derived=dict(good, carried=dict(good['carried'], only=['Object "RIG_turn"']))), WHERE),       # a smaller variant too (128 x 72)
                  (dict(REPORT, derived=dict(good, contracts=dict(same=False, channels=7, shots=1, differ=['channel turn']))), BOUND),
                  (dict(REPORT, derived=dict(good, engine=['BLENDER_EEVEE_NEXT', 'CYCLES'])), WHERE),
                  (dict(REPORT, derived=dict(good, animated=[[], ['the position of the shutter of Scene "Scene" is written by a driver']])), WHERE),
                  (dict(REPORT, derived=dict(good, exposed=[dict(LAID, **{LAYER: False}), LAID])), ALIKE),
                  (dict(REPORT, derived=good, same=False, problems=['frame 1: camera differs']), "is not the film's: frame 1: camera differs")):
    try:
        admitted(v_on, p_on, bad)
    except ValueError as e:
        assert word in str(e), (word, str(e))
    else:
        raise AssertionError('admitted: %r' % (bad,))
# The scheduler holds the contract beside the lock's file to the scene's in its clock and its bindings. The base's own line for that
# (`changed data contract`, in lock_ok) runs for a variant at the film's size only; a shot on other data is held to it at every size.
# Made smaller (128 x 72) with a contract that declares one channel more, none, binds one otherwise, has another rate, counts the shot's
# frames otherwise or has no block: not admitted, whatever the report of the comparison says. At the film's size: the same sentence, by
# the base's line. A variant planned without the key is admitted as always (the file is not read for it).
write(run / 'config.json', dict(conf, variant_derived=True))
v_full, p_full, _ = V.create(run, 'wiredfull', V.parse(['--set', 'night=true', '--shots', 'S1'])[0])
write(run / 'config.json', conf)
assert p_full['shots'][0]['make'][-1]['derived'] == dict(block=True) and list(p_full['resolution']) == list(p_full['source_resolution']) != [128, 72]
for change in (lambda c: c['data']['channels'].append(dict(name='more', kind='free', what='')), lambda c: c['data']['channels'].clear(),
               lambda c: c['data']['channels'][0].update(kind='pose', to='RIG_x'), lambda c: c['data'].update(rate=240.0),
               lambda c: c['shots'][0].update(frames=c['shots'][0]['frames'] + 1), lambda c: c.pop('data')):
    other = json.loads(json.dumps(HAND_CON))
    change(other)
    write(made / 'contracts.json', other)
    for v, p in ((v_on, p_on), (v_full, p_full)):
        try:
            admitted(v, p, dict(REPORT, derived=good))
        except ValueError as e:
            assert str(e) == 'changed data contract', str(e)
        else:
            raise AssertionError('admitted with another contract beside the file: %r' % (other.get('data'),))
    assert admitted(v_off, p_off, REPORT)['same'] is True
(made / 'contracts.json').unlink()
assert admitted(v_off, p_off, REPORT)['same'] is True                    # (planned without the key: no such file is asked for)
write(made / 'contracts.json', HAND_CON)
write(run / 'config.json', dict(conf, variant_derived=True))             # (planned with the key and refused: the sentence ends there, nothing is added)
try:
    admitted(v_on, p_on, dict(REPORT, derived=good, same=False, problems=['frame 1: camera differs']))
except ValueError as e:
    assert str(e).endswith("is not the film's: frame 1: camera differs"), str(e)
else:
    raise AssertionError('admitted a shot that is not the film\'s')
finally:
    write(run / 'config.json', conf)
# a variant on other data that was planned before the scene's config had the key fails with today's sentence; where the config has the key by
# then, the sentence also says what to do. Without the key: today's sentence, to the last letter.
TODAY = "the camera or a protected value is not the film's: object X takes part in the motion blur otherwise"
for key, tail in ((dict(variant_derived=True), TODAY + ' (this variant changes the scene\'s data and was planned before the scene\'s config had `variant_derived`: ask for it again '
                   'under another name, and it is held to its own data where the kit derives a value from the data, docs/VARIANT.md)'), ({}, TODAY), (dict(variant_derived='true'), TODAY)):
    write(run / 'config.json', dict(conf, **key))
    try:
        admitted(v_off, p_off, dict(REPORT, same=False, problems=['object X takes part in the motion blur otherwise']))
    except ValueError as e:
        assert str(e).endswith(tail), (key, str(e))
    else:
        raise AssertionError('admitted a shot that is not the film\'s')
    finally:
        write(run / 'config.json', conf)
cam = admitted(v_off, p_off, REPORT)                                     # planned without the key: the record of always
assert cam == dict(same=True, frames=9, groups=['camera', 'shutter', 'focus'], paths=[], tolerance=1e-6, how=None, exposure=2, resized=[128, 72]), cam
assert 'derived' not in admitted(v_off, p_off, dict(REPORT, derived=good))
write(s.HAND / 'contracts.json', con)
(run / 'stage' / '2-build.json').unlink()
print('2. the record: admitted only with the comparison on the data and the three rules true, by the scheduler too', flush=True)

# ---------------------------------------------------------------- 3. the comparison
k = kit()
work = root / 'derived'
work.mkdir()
(root / 'rig.py').write_text(r'''
import json, os, sys
import bpy
import numpy as np
from mathutils import Matrix
KIT, ROOT, SET = (sys.argv[sys.argv.index('--') + 1:] + ['main'])[:3]
sys.path.insert(0, KIT)
import channels

RATE, FPS, N = 384.0, 24, 48 if SET == 'x' else 12      # 16 steps a frame: an exposure of half a frame is 8 steps, from step to step
AT = 33                                  # (set x) a frame the lock does not play: it plays 1, 24, 48, and measures the ride at 1 5 10 14 18 22 27 31 35 39 44 48
CHANNELS = [dict(name='cart', kind='pose', to='RIG_cart', what=''), dict(name='spin', kind='pose', to='RIG_spin', what=''),
            dict(name='dip', kind='pose', to='RIG_dip', what=''), dict(name='mark', kind='pose', to='RIG_mark', what=''),
            dict(name='zoom', kind='value', to='CAM_S1', path='data.lens', what=''),
            dict(name='stop', kind='value', to='CAM_S1', path='data.dof.aperture_fstop', what=''), dict(name='level', kind='free', what='')]
CON = dict(fps=FPS, shots=[dict(id='S1', frames=N)],
           data=dict(program='simulate.py', rate=RATE, what='a rig on a cart', no_noise=True, handle=0, channels=CHANNELS,
                     rides=[dict(object='CAM_S1', on='cart')]))


def zig(t):
    """Up at every other step: the renderer sees it with 2 ** 3 pieces in an exposure and not with fewer."""
    return np.rint((t - t[0]) * RATE) % 2



def pose(t, x=0.0, y=0.0, z=0.0, rz=0.0):
    zero = 0 * t
    return np.stack([zero + x, zero + y, zero + z, zero, zero, zero + rz], axis=1)


def film(t):
    return dict(cart=pose(t, x=0.3 * t, rz=0.05 * t), spin=pose(t, x=2.0, z=1.0, rz=0.4 * t), dip=pose(t, x=-2.0, z=1.0 + 0.05 * zig(t)),
                mark=pose(t, y=3.0, z=1.0 + 0.1 * t), zoom=50.0 + 2.0 * t, stop=4.0 + 0.5 * t, level=t)


def other(t):
    return dict(cart=pose(t, x=0.3 * t + 0.002 * np.sin(9 * t), rz=0.05 * t + 0.001 * np.sin(7 * t)), spin=pose(t, x=2.0, z=1.0, rz=0.4 * t + 0.05 * zig(t)),
                dip=pose(t, x=-2.0, z=1.0 + 0.2 * t), mark=pose(t, y=3.0, z=1.0 + 0.12 * t), zoom=50.0 + 3.0 * t, stop=4.0 + 0.7 * t, level=t)


def dip(t, frame, half):
    """1 at that frame of the shot, falling to 0 `half` frames away."""
    return np.clip(1.0 - np.abs(t * FPS + 1.0 - frame) / half, 0.0, None)


def shaken(t):
    """The other data, with a cart that shakes inside every exposure: the camera on it needs the steps too."""
    return dict(other(t), cart=pose(t, x=0.3 * t + 0.002 * np.sin(9 * t) + 0.02 * zig(t), rz=0.05 * t + 0.001 * np.sin(7 * t)))


# the same scene with a crane between the cart and the arm: an armature whose bone `jib` a channel drives
CON_CRANE = dict(CON, data=dict(CON['data'], channels=CHANNELS + [dict(name='jib', kind='pose', to='RIG_crane', bone='jib', what='')]))
# the same scene with no channel on the camera's own data (the lens and the aperture are the author's)
CON_PLAIN = dict(CON, data=dict(CON['data'], channels=[c for c in CHANNELS if c['name'] not in ('zoom', 'stop')]))
# contracts that do not lay the data on the file as the film's does: without the channel of the dipping carrier, and with it bound to another thing
CON_NODIP = dict(CON, data=dict(CON['data'], channels=[c for c in CHANNELS if c['name'] != 'dip']))
CON_TO = dict(CON, data=dict(CON['data'], channels=[dict(c, to='RIG_dip2') if c['name'] == 'dip' else c for c in CHANNELS]))


def without(values, *names):
    return lambda t: {k: v for k, v in values(t).items() if k not in names}


def folder(name, values, con=CON):
    out = os.path.join(ROOT, name)
    os.makedirs(out)
    json.dump(con, open(os.path.join(out, 'contracts.json'), 'w'))
    open(os.path.join(out, 'simulate.py'), 'w').write('# stand-in\n')
    if values:
        P = channels.plan(out)
        t = P['t0'] + np.arange(P['steps']) / RATE
        channels.save(os.path.join(out, 'data'), RATE, values(t), [dict(t=0.1, kind='tick')], meta=dict(program='simulate.py', seed=1), fps=FPS, frames=N, t0=P['t0'])
    return out


FOLDER = dict(film=folder('film_out', film), var=folder('var_out', other), shake=folder('shake_out', shaken),
              filmc=folder('filmc_out', lambda t: dict(film(t), jib=pose(t, z=0.5, rz=0.3 * t)), CON_CRANE),
              varc=folder('varc_out', lambda t: dict(other(t), jib=pose(t, z=0.5, rz=0.35 * t)), CON_CRANE))
FOLDER.update(filmp=folder('filmp_out', without(film, 'zoom', 'stop'), CON_PLAIN), varp=folder('varp_out', without(other, 'zoom', 'stop'), CON_PLAIN),
              filmnd=folder('filmnd_out', without(film, 'dip'), CON_NODIP), varnd=folder('varnd_out', without(other, 'dip'), CON_NODIP),
              varto=folder('varto_out', other, CON_TO))
folder('bare_out', None, dict(fps=FPS, shots=CON['shots']))      # a scene whose contract has no block `data`
if SET == 'x':      # data that a file cannot hold: a lens under 1 mm at frame AT alone (far under, a little under, and so little that it is still
    def low(level, frame=AT, half=1.0):             # the data within the kit's tolerance), and at a moment inside the exposure of frame AT alone
        return lambda t: dict(other(t), zoom=(50.0 + 3.0 * t) * (1.0 - dip(t, frame, half)) + level * dip(t, frame, half))
    FOLDER.update(clamp=folder('clamp_out', low(-6.0)), clampsub=folder('clampsub_out', low(-6.0, AT + 0.25, 0.2)),
                  clampsmall=folder('clampsmall_out', low(0.98)), clampin=folder('clampin_out', low(0.998)))
    P = channels.plan(FOLDER['var'])                # the kit's own tolerance for that lens: data a tenth more than that under 1 mm, and a tenth less
    TOL = float(channels.tolerance(low(0.98)(P['t0'] + np.arange(P['steps']) / RATE)['zoom'])[0])
    FOLDER.update(clampover=folder('clampover_out', low(1.0 - 1.1 * TOL)), clampunder=folder('clampunder_out', low(1.0 - 0.9 * TOL)))


class Objects:
    def __getitem__(self, name):                    # (the list of a file that was opened since is another list)
        return bpy.data.objects[name]


O = Objects()


def empty(name, parent=None, loc=(0, 0, 0)):
    ob = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent, ob.location = parent, loc
    return ob


def mesh(name, parent=None, loc=(0, 0, 0), steps=None, hide=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent, ob.location, ob.hide_render = parent, loc, hide
    if steps:
        ob.cycles.motion_steps = steps                # the author's own number
    return ob


def rig():
    """What the scene's own code makes: a camera on a plate on an arm on a cart, things on three turning carriers."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps, sc.render.engine = FPS, 'CYCLES'
    sc.frame_start, sc.frame_end = 1, N
    sc.render.use_motion_blur, sc.render.motion_blur_shutter = True, 0.5
    plate = mesh('RIG_plate', empty('RIG_arm', empty('RIG_cart'), (0, -4, 1.5)), (0, 0, 0.1), hide=True)
    cam = bpy.data.objects.new('CAM_S1', bpy.data.cameras.new('CAM_S1'))
    sc.collection.objects.link(cam)
    cam.parent, cam.rotation_euler, sc.camera = plate, (1.2, 0, 0), cam
    spin = empty('RIG_spin')
    mesh('PART_blade', spin, (0.5, 0, 0))
    mesh('PART_own2', spin, (-0.5, 0, 0), steps=2)
    mesh('PART_dip', empty('RIG_dip'))
    target = mesh('PART_mark', empty('RIG_mark'), (0, 0, 0.2), steps=4)
    mesh('SET_wall', None, (0, 6, 0), steps=2)
    cam.data.dof.use_dof, cam.data.dof.focus_object, cam.data.dof.aperture_fstop = True, target, 4.0
    return sc


def constraint(name='RIG_plate'):
    O[name].constraints.new('COPY_ROTATION').mute = True          # switched off: it moves nothing, and the way is still not plain


def driver():
    fc = O['RIG_plate'].driver_add('location', 0)
    fc.driver.type = 'SUM'
    v = fc.driver.variables.new()
    v.type, v.targets[0].id, v.targets[0].data_path = 'SINGLE_PROP', O['RIG_arm'], 'location.x'


def rigid(name='RIG_plate'):
    bpy.ops.rigidbody.world_add()
    bpy.context.view_layer.objects.active = O[name]
    O[name].select_set(True)
    bpy.ops.rigidbody.object_add(type='PASSIVE')
    assert O[name].rigid_body is not None


def bone():
    ob = bpy.data.objects.new('RIG_skel', bpy.data.armatures.new('RIG_skel'))
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = O['RIG_arm']
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT')
    b = ob.data.edit_bones.new('b')
    b.head, b.tail = (0, 0, 0), (0, 0, 1)
    bpy.ops.object.mode_set(mode='OBJECT')
    O['RIG_plate'].parent, O['RIG_plate'].parent_type, O['RIG_plate'].parent_bone = ob, 'BONE', 'b'


def path():
    cu = bpy.data.curves.new('RIG_rail', 'CURVE')
    cu.dimensions, cu.use_path = '3D', True
    sp = cu.splines.new('POLY')
    sp.points.add(1)
    sp.points[0].co, sp.points[1].co = (0, 0, 0, 1), (0, 1, 0, 1)
    ob = bpy.data.objects.new('RIG_rail', cu)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent, ob.hide_render = O['RIG_arm'], True
    O['RIG_plate'].parent = ob


def crane():
    ob = bpy.data.objects.new('RIG_crane', bpy.data.armatures.new('RIG_crane'))
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = O['RIG_cart']
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT')
    b = ob.data.edit_bones.new('jib')
    b.head, b.tail = (0, 0, 0), (0, 0, 1)
    bpy.ops.object.mode_set(mode='OBJECT')
    O['RIG_arm'].parent = ob                          # on the armature itself, not on its bone: a plain way


def many():
    for i in range(14):                              # more things on the turning carrier than a report names
        mesh('PART_z%02d' % i, O['RIG_spin'], (0.1 * i, 0.5, 0))


def steps(name, n):
    O[name].cycles.motion_steps = n


def more(name, attr, i, by):
    v = getattr(O[name], attr)
    v[i] += by


def other_things():
    bpy.data.objects.remove(O['SET_wall'])
    mesh('SET_fence', None, (0, 7, 0))
    return sorted(o.name for o in bpy.data.objects if o.name.startswith('SET_'))


def curves_of(name):
    """What writes a datablock in its own animation, for a build to say what it made: the paths of its curves and of its drivers."""
    ad = holder(name).animation_data
    bag = channels._bag(holder(name))
    return dict(curves=sorted('%s[%d]' % (fc.data_path, fc.array_index) for fc in (bag or [])),
                drivers=sorted('%s[%d]' % (fc.data_path, fc.array_index) for fc in (ad.drivers if ad else [])))


BUILT = {}


def record(name, data, con, rep):
    """What a build leaves beside its file: the contract, the program, the data, and its own report with what
    bind_shot said of the shot (preview/build_report.json, as kit/build.py writes it)."""
    out = os.path.join(ROOT, name + '.rec')
    os.makedirs(os.path.join(out, 'preview'))
    json.dump(con, open(os.path.join(out, 'contracts.json'), 'w'))
    open(os.path.join(out, 'simulate.py'), 'w').write('# stand-in\n')
    os.symlink(os.path.join(FOLDER[data], 'data'), os.path.join(out, 'data'))
    other_shot = dict(id='S0', ok=True, data=dict(led=True, steps=dict(cart=dict(steps=7, raised=[o.name for o in bpy.data.objects]))))
    json.dump(dict(shots=[other_shot, dict(id='S1', ok=True, data=rep)]), open(os.path.join(out, 'preview', 'build_report.json'), 'w'))


def build(name, data, before=None, after=None, con=CON):
    """As build.py of a data-led scene: the rig, the channels bound, the scene's own module, the channels bound
    again with the steps, the build's report. `after`: what somebody changed in the file by hand after that."""
    rig()
    before_said = before() if before else None
    there = os.path.join(FOLDER[data], 'data')
    rep = channels.bind_shot(con, 'S1', there)
    rep = channels.bind_shot(con, 'S1', there, before=rep)
    assert not rep['errors'] and not rep['waiting'] and len(rep['bound']) == len(con['data']['channels']) - 1, rep
    record(name, data, con, rep)
    said = after() if after else None
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, name + '.blend'), compress=True)
    BUILT[name] = dict(data=data, steps={c: e['steps'] for c, e in rep.get('steps', {}).items()}, raised={c: e['raised'] for c, e in rep.get('steps', {}).items()},
                       objects={o.name: int(o.cycles.motion_steps) for o in bpy.data.objects}, said=said if isinstance(said, (dict, list, str)) else None,
                       before=before_said if isinstance(before_said, (dict, list, str)) else None)


# ---- set x: who else writes what a channel leads (a shot of 48 frames; the change lies around frame AT)
def curve_of(owner, path, i=0):
    fc = channels._find(owner, path, i)
    assert fc is not None, (owner, path, i)
    return fc


def bumped(src, by, half=1.5):
    """The keys of a bound curve, with `by` more at frame AT falling to nothing `half` frames away."""
    co = np.empty(2 * len(src.keyframe_points), dtype=np.float32)
    src.keyframe_points.foreach_get('co', co)
    x, y = co[0::2].astype(np.float64), co[1::2].astype(np.float64)
    return x, y + by * np.clip(1.0 - np.abs(x - AT) / half, 0.0, None)


def holder(name):
    return bpy.context.scene if name == 'scene' else O[name] if isinstance(name, str) else name


def own_action(idb):
    ad = idb.animation_data or idb.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.new('X_foreign')
    return ad


def foreign_curve(name, path, i, src, by):
    """An F-curve in the action of another datablock that writes a led value through a pointer path."""
    idb = holder(name)
    ad = own_action(idb)
    try:
        fc = ad.action.fcurve_ensure_for_datablock(idb, path, index=i)
    except Exception:
        fc = ad.action.fcurves.new(path, index=i)
    channels._write(fc, *bumped(src(), by))
    return fc


def foreign_driver(name, path, i, src, by):
    """A driver in another datablock that writes a led value through a pointer path: it reads a helper that
    carries the bound curve's keys with the change."""
    idb, helper, fc = holder(name), empty('X_helper'), None
    channels._write(channels._curve(helper, 'location', 0), *bumped(src(), by))
    for cand in (('frame_step',), ('gravity', 0), ('audio_volume',)):       # any value of the holder that takes a driver: the path is set afterwards
        try:
            fc = idb.driver_add(*cand)
            break
        except Exception as e:
            print('driver_add %r: %r' % (cand, e))
    fc.driver.type = 'SUM'
    v = fc.driver.variables.new()
    v.type = 'SINGLE_PROP'
    v.targets[0].id, v.targets[0].data_path = helper, 'location[0]'
    fc.data_path, fc.array_index = path, i


def into_strip(name):
    """The action of a datablock, moved into an NLA strip of it."""
    ad = holder(name).animation_data
    act, slot = ad.action, getattr(ad, 'action_slot', None)
    st = ad.nla_tracks.new().strips.new('X', 0, act)
    if slot is not None and hasattr(st, 'action_slot'):
        st.action_slot = slot
    ad.action = None


def lens_driver(path):
    """A driver in the camera data itself that reads the arm (0)."""
    fc = O['CAM_S1'].data.driver_add(path)
    fc.driver.type = 'SUM'
    v = fc.driver.variables.new()
    v.type, v.targets[0].id, v.targets[0].data_path = 'SINGLE_PROP', O['RIG_arm'], 'location.x'


def python_driver(expression):
    fc = O['RIG_spin'].driver_add('pass_index')       # (a value that nothing here compares)
    fc.driver.type, fc.driver.expression = 'SCRIPTED', expression
    return dict(simple=bool(fc.driver.is_simple_expression))


def dead_curve(name, path):
    """A curve whose path leads nowhere, in the own action of a datablock."""
    idb = holder(name)
    if channels._bag(idb) is None:
        if name == 'scene':                         # (any value of it that takes a key)
            idb.keyframe_insert('gravity', index=0, frame=1.0)
        else:
            idb.keyframe_insert('hide_render', frame=1.0)
    channels._bag(idb).new(path, index=0)


def mesh_carrier():
    """The carrier of the dipping thing as a mesh, so that it can be a rigid body."""
    old = O['RIG_dip']
    old.name = 'RIG_dip_old'
    new = mesh('RIG_dip', hide=True)
    for child in list(old.children):
        child.parent = new
    bpy.data.objects.remove(old)


def pointer(kind):
    """A thing beside the camera that reaches the cart through a pointer of its own: a constraint's target, a
    modifier's object, a custom pointer property. Returns the path from it to the cart's location."""
    wall = O['SET_wall']
    if kind == 'constraint':
        c = wall.constraints.new('COPY_SCALE')
        c.name, c.target, c.mute = 'reach', O['RIG_cart'], True
        return 'constraints["reach"].target.location'
    if kind == 'modifier':
        m = wall.modifiers.new('reach', 'HOOK')
        m.object = O['RIG_cart']
        m.strength = 0.0
        return 'modifiers["reach"].object.location'
    wall['reach'] = O['RIG_cart']
    return '["reach"].location'


def node_curve():
    """A curve in the node tree of a material (a datablock that lives inside another one) that reaches the cart
    through the pointer of a node."""
    mat = bpy.data.materials.new('X_mat')
    mat.use_nodes = True
    node = mat.node_tree.nodes.new('ShaderNodeTexCoord')
    node.name, node.object = 'reach', O['RIG_cart']
    O['SET_wall'].data.materials.append(mat)
    foreign_curve(mat.node_tree, 'nodes["reach"].object.location', 0, CART, 0.05)
    return dict(inside=bool(mat.node_tree.is_embedded_data), listed=mat.node_tree.name in bpy.data.node_groups)


def alias():
    """A second curve in the cart's own action that reaches its location by another path of the same datablock."""
    O['RIG_cart']['me'] = O['RIG_cart']
    foreign_curve('RIG_cart', '["me"].location', 0, CART, 0.05)


def twin():
    """One more curve in the cart's own action under the binding's own path (made under another path, then
    named as the binding is), with the binding's numbers."""
    fc = channels._bag(O['RIG_cart']).new('delta_location', index=0)
    channels._write(fc, *bumped(CART(), 0.0))
    fc.data_path, fc.array_index = 'location', 0
    return dict(twins=sum(1 for c in channels._bag(O['RIG_cart']) if c.data_path == 'location' and c.array_index == 0))


def moved():
    """The cart's own curve under another path of the same datablock: the only writer, and it is not the binding."""
    O['RIG_cart']['me'] = O['RIG_cart']
    CART().data_path = '["me"].location'


def driven():
    """A driver on the lens in the camera's own data in place of the binding: the only writer, and it is not the binding."""
    channels._bag(O['CAM_S1'].data).remove(LENS())
    lens_driver('lens')


LENS = lambda: curve_of(O['CAM_S1'].data, 'lens')
CART = lambda: curve_of(O['RIG_cart'], 'location')
if SET == 'x':
    build('film', 'film')
    build('var', 'var')
    build('x_curve_lens_object', 'var', after=lambda: foreign_curve('CAM_S1', 'data.lens', 0, LENS, 3.0))
    build('x_curve_lens_scene', 'var', after=lambda: foreign_curve('scene', 'camera.data.lens', 0, LENS, 3.0))
    build('x_driver_lens_scene', 'var', after=lambda: foreign_driver('scene', 'camera.data.lens', 0, LENS, 3.0))
    build('x_curve_cart_scene', 'var', after=lambda: foreign_curve('scene', 'camera.parent.parent.parent.location', 0, CART, 0.05))
    build('x_curve_cart_arm', 'var', after=lambda: foreign_curve('RIG_arm', 'parent.location', 0, CART, 0.05))
    build('x_curve_cart_wall', 'var', before=lambda: setattr(O['SET_wall'], 'parent', O['RIG_cart']),
          after=lambda: foreign_curve('SET_wall', 'parent.location', 0, CART, 0.05))
    build('x_driver_cart_scene', 'var', after=lambda: foreign_driver('scene', 'camera.parent.parent.parent.location', 0, CART, 0.05))
    build('x_curve_mark_scene', 'var', after=lambda: foreign_curve('scene', 'camera.data.dof.focus_object.parent.location', 2,
                                                                   lambda: curve_of(O['RIG_mark'], 'location', 2), 0.2))
    build('x_curve_stop_object', 'var', after=lambda: foreign_curve('CAM_S1', 'data.dof.aperture_fstop', 0,
                                                                    lambda: curve_of(O['CAM_S1'].data.dof, 'aperture_fstop'), 2.0))
    build('x_same_numbers', 'var', after=lambda: foreign_curve('scene', 'camera.data.lens', 0, LENS, 0.0))
    build('x_nla', 'var', after=lambda: (foreign_curve('scene', 'camera.data.lens', 0, LENS, 3.0), into_strip('scene')))
    for kind in ('constraint', 'modifier', 'custom'):
        build('x_via_' + kind, 'var', after=lambda: foreign_curve('SET_wall', pointer(kind), 0, CART, 0.05))
    build('x_via_nodes', 'var', after=node_curve)
    build('x_alias', 'var', after=alias)
    build('x_twin', 'var', after=twin)
    build('x_alias_alone', 'var', after=moved)
    build('x_driver_alone', 'var', after=driven)
    build('x_python', 'var', after=lambda: python_driver('bpy.context.scene.frame_current * 0 + 1'))
    build('x_simple', 'var', after=lambda: python_driver('frame * 0 + 1'))
    build('x_dead_near', 'var', after=lambda: dead_curve('RIG_spin', 'nothing.here'))
    build('x_dead_into', 'var', after=lambda: dead_curve('scene', 'camera.data.nothing'))
    build('x_dead_far', 'var', after=lambda: (dead_curve('SET_wall', 'nothing.here'), curves_of('SET_wall'))[1])
    build('x_constraint', 'var', after=lambda: constraint('RIG_spin'))
    build('x_rigid', 'var', before=mesh_carrier, after=lambda: rigid('RIG_dip'))
    build('film_base', 'film', before=lambda: setattr(O['RIG_spin'], 'parent', empty('RIG_base')))
    build('var_base', 'var', before=lambda: setattr(O['RIG_spin'], 'parent', empty('RIG_base')))
    build('film_x', 'film', after=lambda: foreign_curve('scene', 'camera.data.lens', 0, LENS, 0.0))
    # a value on the camera's way that no channel leads, written from two datablocks: the arm's own height, keyed in the arm and from the scene
    build('film_keyed', 'film', before=lambda: (O['RIG_arm'].keyframe_insert('location', index=2, frame=1.0), curves_of('RIG_arm'))[1])
    build('var_keyed', 'var', before=lambda: (O['RIG_arm'].keyframe_insert('location', index=2, frame=1.0), curves_of('RIG_arm'))[1])
    build('x_unbound_twice', 'var', before=lambda: O['RIG_arm'].keyframe_insert('location', index=2, frame=1.0),
          after=lambda: foreign_curve('scene', 'camera.parent.parent.location', 2, lambda: curve_of(O['RIG_arm'], 'location', 2), 0.05))

    def once(by):                                   # the same value written from the scene alone: the arm's height, level but for frame AT
        fc = foreign_curve('scene', 'camera.parent.parent.location', 2, CART, 0.0)
        x = np.arange(1, N + 1, dtype=np.float64)
        channels._write(fc, x, 1.5 + by * (x == AT))
    build('x_unbound_once', 'var', after=lambda: once(0.05))
    build('film_once', 'film', after=lambda: once(0.0))
    # a led thing off the camera's way: another value of it (its scale) written from the scene
    def led_scale():
        bpy.context.scene['spin'] = O['RIG_spin']
        fc = foreign_curve('scene', '["spin"].scale', 2, CART, 0.0)
        channels._write(fc, np.array([1.0, N]), np.array([1.0, 1.0]))       # the number it has
    build('x_led_scale', 'var', after=led_scale)

    # what carries a led thing (rule 4c): the turning carrier on a thing that no data leads
    def spike(ob, by):                              # a curve of the object's own: nothing but at frame AT, and back within a tenth of a frame
        x = np.array([1.0, AT - 0.1, AT, AT + 0.1, N])
        channels._write(channels._curve(ob, 'location', 0), x, by * (x == AT))

    def drift(ob):                                  # a curve of the object's own: from where it stands at frame 1, a centimetre a frame
        x = np.array([1.0, N])
        channels._write(channels._curve(ob, 'location', 0), x, 0.01 * (x - 1.0))

    def on_base(name='RIG_base'):
        O['RIG_spin'].parent = empty(name)

    def by_constraint():
        spike(empty('X_helper'), 0.05)
        O['RIG_base'].constraints.new('COPY_LOCATION').target = O['X_helper']

    def by_driver():
        spike(empty('X_helper'), 0.05)
        fc = O['RIG_base'].driver_add('location', 0)
        fc.driver.type = 'SUM'
        v = fc.driver.variables.new()
        v.type, v.targets[0].id, v.targets[0].data_path = 'SINGLE_PROP', O['X_helper'], 'location[0]'

    def base_foreign():                             # the parent that no data leads, written from another datablock: the number it has
        O['SET_wall']['base'] = O['RIG_base']
        fc = foreign_curve('SET_wall', '["base"].location', 1, CART, 0.0)
        channels._write(fc, np.array([1.0, N]), np.array([0.0, 0.0]))
    build('x_parent_foreign', 'var', before=on_base, after=base_foreign)
    build('x_parent_curve', 'var', before=on_base, after=lambda: spike(O['RIG_base'], 0.05))
    build('x_parent_small', 'var', before=on_base, after=lambda: spike(O['RIG_base'], 2.5e-5))
    build('x_parent_within', 'var', before=on_base, after=lambda: spike(O['RIG_base'], 2e-6))
    build('x_parent_constraint', 'var', before=on_base, after=by_constraint)
    build('x_parent_driver', 'var', before=on_base, after=by_driver)
    build('x_parent_swap', 'var', before=lambda: on_base('RIG_base2'), after=lambda: drift(O['RIG_base2']))
    build('x_parent_alias', 'var', before=lambda: on_base('RIG_base2'))
    build('film_base_moves', 'film', before=on_base, after=lambda: drift(O['RIG_base']))
    build('var_base_moves', 'var', before=on_base, after=lambda: drift(O['RIG_base']))
    build('x_under', 'var', before=lambda: setattr(O['RIG_spin'], 'parent', O['RIG_dip']))
    build('x_led_delta', 'var', after=lambda: more('RIG_spin', 'delta_location', 2, 0.001))
    build('x_led_size', 'var', after=lambda: more('RIG_spin', 'scale', 2, 0.001))

    def crane_ik():                                 # the crane with a bone below the led one, and an IK chain solved from it
        crane()
        ob = O['RIG_crane']
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.mode_set(mode='EDIT')
        b = ob.data.edit_bones.new('tip')
        b.head, b.tail, b.parent = (0, 0, 1), (0, 0, 2), ob.data.edit_bones['jib']
        bpy.ops.object.mode_set(mode='OBJECT')
    build('film_crane', 'filmc', before=crane_ik, con=CON_CRANE)
    build('var_crane', 'varc', before=crane_ik, con=CON_CRANE)
    build('x_ik', 'varc', before=crane_ik, con=CON_CRANE, after=lambda: O['RIG_crane'].pose.bones['tip'].constraints.new('IK'))
    build('x_ik_short', 'varc', before=crane_ik, con=CON_CRANE, after=lambda: setattr(O['RIG_crane'].pose.bones['tip'].constraints.new('IK'), 'chain_count', 1))
    build('var_clamp', 'clamp')
    build('var_clampsub', 'clampsub')
    build('var_clampsmall', 'clampsmall')
    build('var_clampin', 'clampin')
    build('x_longer', 'var', after=lambda: setattr(bpy.context.scene, 'frame_end', N + 4))       # frames the data does not reach
    build('x_driver_own', 'var', after=lambda: lens_driver('lens'))

    def ring():
        """Two empties that drive each other's place: each evaluation reads what the one before it left."""
        pair = [bpy.data.objects.new(n, None) for n in ('X_ring_a', 'X_ring_b')]
        for o, other, text in zip(pair, pair[::-1], ('v + 1 + frame * 0', 'v + frame * 0')):
            bpy.context.scene.collection.objects.link(o)
            fc = o.driver_add('location', 0)
            fc.driver.type, fc.driver.expression = 'SCRIPTED', text
            v = fc.driver.variables.new()
            v.name, v.type, v.targets[0].id, v.targets[0].data_path = 'v', 'SINGLE_PROP', other, 'location.x'
        return dict(simple=all(o.animation_data.drivers[0].driver.is_simple_expression for o in pair))

    def self_read():
        """A driver on a value that nothing here compares, which reads that value."""
        fc = O['RIG_spin'].driver_add('pass_index')
        fc.driver.type = 'SUM'
        v = fc.driver.variables.new()
        v.type, v.targets[0].id, v.targets[0].data_path = 'SINGLE_PROP', O['RIG_spin'], 'pass_index'

    build('x_ring', 'var', after=ring)
    build('film_ring', 'film', after=ring)
    build('x_self', 'var', after=self_read)

    def latch(at, shows):
        """MV3's shape (L1 of its file on d8f5b24), made anew from its words: two empties with a value of their own each, held in a ring by two
        drivers. Once the file is evaluated at frame `at` the value is 1, and it stays 1 while the file is played on. A third driver, on the
        size of RIG_spin (which no channel leads), makes it 5 % taller from frame `shows` on where the value is 1. Played from its first frame
        the file is not the film's from `shows` on; a process that loads it and goes to a frame behind `at` never sets the value. Nothing is
        evaluated here before the file is saved: the values lie in the file as 0."""
        pair = [bpy.data.objects.new(n, None) for n in ('X_latch_a', 'X_latch_b')]
        made = []
        for o in pair:
            bpy.context.scene.collection.objects.link(o)
            o['kept'] = 0.0
        for o, other, text in zip(pair, pair[::-1], ('1.0 if v > 0.5 or (frame > %s and frame < %s) else 0.0' % (at - 0.3, at + 0.3), 'v + frame * 0')):
            made.append(o.driver_add('["kept"]'))
            made[-1].driver.type, made[-1].driver.expression = 'SCRIPTED', text
            v = made[-1].driver.variables.new()
            v.name, v.type, v.targets[0].id, v.targets[0].data_path = 'v', 'SINGLE_PROP', other, '["kept"]'
        made.append(O['RIG_spin'].driver_add('scale', 2))
        made[-1].driver.type, made[-1].driver.expression = 'SCRIPTED', '1.05 if v > 0.5 and frame > %s else 1.0' % (shows - 0.5)
        v = made[-1].driver.variables.new()
        v.name, v.type, v.targets[0].id, v.targets[0].data_path = 'v', 'SINGLE_PROP', pair[0], '["kept"]'
        return dict(simple=[bool(fc.driver.is_simple_expression) for fc in made], at=[at, shows], saved=int(bpy.context.scene.frame_current),
                    lie=[float(o['kept']) for o in pair])

    build('x_latch', 'var', after=lambda: latch(3, 20))

    def latch_more(kind, at=3, shows=20):
        """Four more of the latch's kind (the verifier's words; made from them, not from its tool). The value that frames `at` and `at` + 1 set
        and that stays set while the file is played on is held by a ring inside ONE empty (two values of its own), by a ring of THREE empties,
        by a ring of two values of the SCENE (no object is added), by a ring through the display size of two empties (no custom value at
        all). RIG_spin is 5 % taller from frame `shows` on where a value of the ring is set. Nothing is evaluated here before the file is
        saved: the values lie in the file unset."""
        sc = bpy.context.scene

        def empty(n):
            o = bpy.data.objects.new(n, None)
            sc.collection.objects.link(o)
            return o

        if kind == 'one':
            o = empty('X_latch1')
            o['kept'], o['seen'] = 0.0, 0.0
            ring = [(o, '["kept"]', 'OBJECT'), (o, '["seen"]', 'OBJECT')]
        elif kind == 'three':
            ring = [(empty('X_latch3_' + n), '["kept"]', 'OBJECT') for n in 'abc']
            for o, _, _ in ring:
                o['kept'] = 0.0
        elif kind == 'scene':
            sc['kept_a'], sc['kept_b'] = 0.0, 0.0
            ring = [(sc, '["kept_a"]', 'SCENE'), (sc, '["kept_b"]', 'SCENE')]
        else:
            ring = [(empty('X_latchs_' + n), 'empty_display_size', 'OBJECT') for n in 'ab']
        low, made = 1.0 if kind == 'size' else 0.0, []          # (unset: 0, or the display size 1; set: one more)

        def reads(fc, text, sources):
            fc.driver.type, fc.driver.expression = 'SCRIPTED', text
            for i, (idb, path, id_type) in enumerate(sources):
                v = fc.driver.variables.new()
                v.name, v.type = 'v%d' % i, 'SINGLE_PROP'
                v.targets[0].id_type = id_type
                v.targets[0].id, v.targets[0].data_path = idb, path
            made.append(fc)

        for k, (idb, path, _) in enumerate(ring):                # the first reads the last, every other the one before it
            reads(idb.driver_add(path), 'v0 + frame * 0' if k else '%s if v0 > %s or (frame > %s and frame < %s) else %s' % (low + 1, low + 0.5, at - 0.3, at + 1.3, low),
                  [ring[k - 1]])
        reads(O['RIG_spin'].driver_add('scale', 2),
              '1.05 if max(%s) > %s and frame > %s else 1.0' % (', '.join('v%d' % i for i in range(len(ring))), low + 0.5, shows - 0.5), ring)
        return dict(simple=[bool(fc.driver.is_simple_expression) for fc in made], at=[at, shows], saved=int(sc.frame_current), ring=len(ring))

    for kind in ('one', 'three', 'scene', 'size'):
        build('x_latch_' + kind, 'var', after=lambda kind=kind: latch_more(kind))

    def latch_order(at=3, then=8, shows=20):
        """A state that hangs on the ORDER of the frames before (the verifier's words: that a later process plays the frames before its own in
        order had no row). A first value is set at frames `at` and `at` + 1 and kept, as latch_more() keeps one; a second is set at frames
        `then` and `then` + 1 ONLY WHERE the first is set, and kept. RIG_spin is 5 % taller from frame `shows` on where the second is set.
        Played from its first frame the file is not the film's from `shows` on; played last frame first, the second value is never set.
        Nothing is evaluated here before the file is saved: the values lie in the file as 0."""
        sc, made = bpy.context.scene, []
        a, a2, b, b2 = obs = [bpy.data.objects.new('X_order_' + n, None) for n in ('a', 'a2', 'b', 'b2')]
        for o in obs:
            sc.collection.objects.link(o)
            o['kept'] = 0.0

        def reads(fc, text, sources):
            fc.driver.type, fc.driver.expression = 'SCRIPTED', text
            for i, o in enumerate(sources):
                v = fc.driver.variables.new()
                v.name, v.type, v.targets[0].id, v.targets[0].data_path = 'v%d' % i, 'SINGLE_PROP', o, '["kept"]'
            made.append(fc)

        reads(a.driver_add('["kept"]'), '1.0 if v0 > 0.5 or (frame > %s and frame < %s) else 0.0' % (at - 0.3, at + 1.3), [a2])
        reads(a2.driver_add('["kept"]'), 'v0 + frame * 0', [a])
        reads(b.driver_add('["kept"]'), '1.0 if v0 > 0.5 or (max(v1, v2) > 0.5 and frame > %s and frame < %s) else 0.0' % (then - 0.3, then + 1.3), [b2, a, a2])
        reads(b2.driver_add('["kept"]'), 'v0 + frame * 0', [b])
        reads(O['RIG_spin'].driver_add('scale', 2), '1.05 if max(v0, v1) > 0.5 and frame > %s else 1.0' % (shows - 0.5), [b, b2])
        return dict(simple=[bool(fc.driver.is_simple_expression) for fc in made], at=[at, then, shows], saved=int(sc.frame_current))

    build('x_latch_order', 'var', after=latch_order)

    def self_place():
        """A driver on the wall's place that reads the wall's place."""
        fc = O['SET_wall'].driver_add('location', 0)
        fc.driver.type = 'SUM'
        v = fc.driver.variables.new()
        v.type, v.targets[0].id, v.targets[0].transform_type = 'TRANSFORMS', O['SET_wall'], 'LOC_X'

    build('x_self_place', 'var', after=self_place)
    build('x_world', 'var', after=lambda: rigid('SET_wall'))
    build('x_cloth', 'var', after=lambda: O['SET_wall'].modifiers.new('sim', 'CLOTH'))

    def zone():
        """Geometry nodes on the wall whose group holds, one group down, a simulation zone."""
        inner, outer = (bpy.data.node_groups.new(n, 'GeometryNodeTree') for n in ('X_inner', 'X_outer'))
        inner.nodes.new('GeometryNodeSimulationInput').pair_with_output(inner.nodes.new('GeometryNodeSimulationOutput'))
        outer.nodes.new('GeometryNodeGroup').node_tree = inner
        O['SET_wall'].modifiers.new('nodes', 'NODES').node_group = outer

    build('x_zone', 'var', after=zone)

    def both():                                     # a value of the camera that no channel leads, with a curve and a driver in its own datablock
        O['CAM_S1'].data.keyframe_insert('shift_x', frame=1.0)
        lens_driver('shift_x')
        return curves_of(O['CAM_S1'].data)
    build('film_both', 'film', before=both)
    build('var_both', 'var', before=both)

    def meta():                                     # a second writer in a strip inside a strip inside a strip (the NLA editor's own operator makes them)
        sc = bpy.context.scene
        foreign_curve('scene', 'camera.data.lens', 0, LENS, 3.0)
        into_strip('scene')
        sc.animation_data.nla_tracks[0].strips[0].select = True
        win = bpy.context.window_manager.windows[0]
        area = win.screen.areas[0]
        area.type = 'NLA_EDITOR'
        with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=next(r for r in area.regions if r.type == 'WINDOW')):
            for _ in range(2):
                assert bpy.ops.nla.meta_add() == {'FINISHED'}
        top = sc.animation_data.nla_tracks[0].strips[0]
        return dict(kinds=[top.type, top.strips[0].type, top.strips[0].strips[0].type], action=[top.action is not None, top.strips[0].strips[0].action is not None])
    build('x_meta', 'var', after=meta)

    def keep(name, path, value):                    # a value that no channel leads, written from another datablock: the number it has
        fc = foreign_curve(name, path, 0, CART, 0.0)
        channels._write(fc, np.array([1.0, N]), np.array([value, value]))
    build('film_plain', 'filmp', con=CON_PLAIN)     # no channel on the camera's own data: its lens, its shift, its depth of field are the author's
    build('var_plain', 'varp', con=CON_PLAIN)
    build('x_cam_shift', 'varp', con=CON_PLAIN, after=lambda: keep('scene', 'camera.data.shift_x', 0.0))
    build('x_dof_ratio', 'varp', con=CON_PLAIN, after=lambda: keep('CAM_S1', 'data.dof.aperture_ratio', 1.0))
    build('x_focus_way', 'var', after=lambda: keep('scene', 'camera.data.dof.focus_object.location', 0.0))       # the thing the focus follows, not led itself

    def later(ob, path, i, by):                     # a curve of the object's own on a value no channel leads: as it stands, but for frame AT
        x = np.array([1.0, AT - 1.0, AT, AT + 1.0, N])
        channels._write(channels._curve(ob, path, i), x, float(getattr(ob, path)[i]) + by * (x == AT))
    build('x_led_size_later', 'var', after=lambda: later(O['RIG_spin'], 'scale', 2, 0.001))
    build('var_clampover', 'clampover')
    build('var_clampunder', 'clampunder')

    # between the moments the camera is read at (the camera of this rig has motion steps 1: the frame and a quarter of a frame before and after
    # it), at moments at which things on the turning carrier are rendered (their motion steps are 3 and more)
    def between(fc, v0, by):                        # as it stands at those three moments of every frame 10 to 39, `by` more an eighth before and after
        pts = [q for f in range(10, 40) for q in ((f - 0.25, v0), (f - 0.125, v0 + by), (float(f), v0), (f + 0.125, v0 + by), (f + 0.25, v0))]
        channels._write(fc, np.array([q[0] for q in pts]), np.array([q[1] for q in pts]))

    def influence(whole):
        """The influence of the action that carries the turning carrier's data, keyed in that same action: no second
        writer of anything. (An NLA track with a strip far outside the shot, whose action writes a number of the
        carrier's own, makes Blender lay the action over the track with its influence.)"""
        ob = O['RIG_spin']
        ob['far'] = 0.0
        act = bpy.data.actions.new('X_far')
        channels._write(act.fcurves.new('["far"]'), np.array([0.0, 10.0]), np.array([0.0, 0.0]))
        st = ob.animation_data.nla_tracks.new().strips.new('far', 1000, act)
        if hasattr(st, 'action_slot') and len(getattr(act, 'slots', ())):
            st.action_slot = act.slots[0]
        fc = foreign_curve(ob, 'animation_data.action_influence', 0, CART, 0.0)
        if whole:
            channels._write(fc, np.array([AT - 1.0, AT, AT + 1.0]), np.array([1.0, 0.5, 1.0]))
        else:
            between(fc, 1.0, -0.5)
        sc, got = bpy.context.scene, []
        for x in [AT - 0.25 + i / 16.0 for i in range(9)]:       # what the file then plays over one exposure, in the order a renderer asks
            sc.frame_set(int(x), subframe=x - int(x))
            got.append(float(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).location[0]))
        sc.frame_set(1)
        return dict(off=max(abs(v - 2.0) for v in got))
    build('x_sub_carrier', 'var', before=on_base, after=lambda: between(channels._curve(O['RIG_base'], 'location', 0), 0.0, 0.05))
    build('x_sub_scale', 'var', after=lambda: between(channels._curve(O['RIG_spin'], 'scale', 2), 1.0, 0.05))
    build('x_influence_sub', 'var', after=lambda: influence(False))
    build('x_influence_whole', 'var', after=lambda: influence(True))

    # the same carrier with a thing on the turning carrier that the camera sees (these files are also rendered: tools of the branch)
    def seen(frame=20):
        """A small bright solid on the turning carrier, three metres before the lens at that frame, with 4 motion steps."""
        sc = bpy.context.scene
        sc.frame_set(frame)
        graph = bpy.context.evaluated_depsgraph_get()
        cam, spin = (O[n].evaluated_get(graph).matrix_world.copy() for n in ('CAM_S1', 'RIG_spin'))
        sc.frame_set(1)
        me, r = bpy.data.meshes.new('PART_seen'), 0.15
        me.from_pydata([(r, 0, 0), (-r, 0, 0), (0, r, 0), (0, -r, 0), (0, 0, r), (0, 0, -r)], [],
                       [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)])
        mat = bpy.data.materials.new('MAT_seen')
        mat.use_nodes = True
        glow = mat.node_tree.nodes.new('ShaderNodeEmission')
        glow.inputs['Strength'].default_value = 5.0
        mat.node_tree.links.new(glow.outputs[0], mat.node_tree.nodes['Material Output'].inputs['Surface'])
        me.materials.append(mat)
        ob = bpy.data.objects.new('PART_seen', me)
        sc.collection.objects.link(ob)
        ob.parent, ob.location = O['RIG_spin'], (spin.inverted() @ cam @ Matrix.Translation((0.0, 0.0, -3.0))).translation
        ob.cycles.motion_steps = 4

    def fine(fc, v0, by):                           # as it stands at every one of the 17 moments of every exposure 10 to 39 (every 32nd of a frame),
        pts = [q for f in range(10, 40) for k in range(-8, 8) for q in ((f + k / 32.0, v0), (f + (k + 0.5) / 32.0, v0 + by))]      # `by` more halfway between two
        pts += [(f + 0.25, v0) for f in range(10, 40)]
        pts.sort()
        channels._write(fc, np.array([q[0] for q in pts]), np.array([q[1] for q in pts]))
    build('film_seen', 'film', before=on_base, after=seen)
    build('var_seen', 'var', before=on_base, after=seen)
    build('x_seen_sub', 'var', before=on_base, after=lambda: (seen(), between(channels._curve(O['RIG_base'], 'location', 0), 0.0, 0.05)))
    build('x_seen_fine', 'var', before=on_base, after=lambda: (seen(), fine(channels._curve(O['RIG_base'], 'location', 0), 0.0, 0.05)))
    # a film's file that alone has the thing with the most motion steps (5), and whose carrier is off at moments of that thing's grid only
    build('film_seen_fine', 'film', before=lambda: (on_base(), mesh('SET_extra', None, (0, 8, 0), steps=5)),
          after=lambda: (seen(), fine(channels._curve(O['RIG_base'], 'location', 0), 0.0, 0.05)))
    json.dump(BUILT, open(os.path.join(ROOT, 'built.json'), 'w'))
    print('RIG OK')
    sys.exit(0)


def hang_on():
    """A thing of the set hung by hand on the turning carrier, with the steps that carrier's data needs."""
    wall, spin = O['SET_wall'], O['RIG_spin']
    bpy.context.view_layer.update()
    world = wall.matrix_world.copy()
    wall.parent = spin
    wall.matrix_parent_inverse = spin.matrix_world.inverted()
    wall.matrix_world = world
    wall.cycles.motion_steps = 3


build('film', 'film')
build('var', 'var')
build('var_shake', 'shake')
build('same', 'film', after=other_things)
build('steps_high', 'var', after=lambda: steps('PART_blade', 6))
build('steps_neither', 'var', after=lambda: steps('PART_blade', 2))
build('steps_film', 'var', after=lambda: steps('PART_own2', 2))
build('wall', 'var', after=lambda: steps('SET_wall', 3))
build('steps_own_lowered', 'var', after=lambda: steps('PART_mark', 1))
build('flag', 'var', after=lambda: setattr(O['PART_blade'].cycles, 'use_deform_motion', False))
build('blur_off', 'var', after=lambda: setattr(O['PART_blade'].cycles, 'use_motion_blur', False))
build('offset', 'var', after=lambda: more('RIG_arm', 'location', 0, 0.001))
build('delta', 'var', after=lambda: more('CAM_S1', 'delta_location', 2, 0.001))
build('parentinv', 'var', after=lambda: setattr(O['RIG_plate'], 'matrix_parent_inverse', Matrix.Translation((0.001, 0, 0))))
build('carrier_scale', 'var', after=lambda: more('RIG_cart', 'scale', 0, 0.001))
build('turn', 'var', after=lambda: more('CAM_S1', 'rotation_euler', 0, 0.001))
build('delta_turn', 'var', after=lambda: more('RIG_plate', 'delta_rotation_euler', 2, 0.001))
build('delta_scale', 'var', after=lambda: more('RIG_arm', 'delta_scale', 0, 0.001))
build('mode', 'var', after=lambda: setattr(O['CAM_S1'], 'rotation_mode', 'ZXY'))      # a turn about one axis: the same place, written otherwise
build('lens', 'var', after=lambda: setattr(O['CAM_S1'].data, 'shift_x', 0.01))
build('focus_offset', 'var', after=lambda: more('PART_mark', 'location', 0, 0.001))
build('unbound', 'var', after=lambda: O['RIG_cart'].animation_data_clear())
build('unbound_lens', 'var', after=lambda: O['CAM_S1'].data.animation_data_clear())
build('shutter', 'var', after=lambda: setattr(bpy.context.scene.render, 'motion_blur_shutter', 0.4))
build('shorter', 'var', after=lambda: setattr(bpy.context.scene, 'frame_end', N - 1))
for kind in (constraint, driver, rigid, bone, path):
    build('film_' + kind.__name__, 'film', before=kind)
    build('var_' + kind.__name__, 'var', before=kind)
build('var_focus_constraint', 'var', before=lambda: constraint('PART_mark'))
build('film_free', 'film', before=lambda: setattr(O['CAM_S1'].data.dof, 'focus_object', O['SET_wall']))
build('var_free', 'var', before=lambda: setattr(O['CAM_S1'].data.dof, 'focus_object', O['SET_wall']))
build('film_crane', 'filmc', before=crane, con=CON_CRANE)
build('var_crane', 'varc', before=crane, con=CON_CRANE)
build('var_crane_moved', 'varc', before=crane, after=lambda: more('RIG_crane', 'location', 0, 0.001), con=CON_CRANE)
build('film_many', 'film', before=many)
build('var_many', 'var', before=many)
build('film_off', 'film', before=lambda: setattr(O['PART_blade'].cycles, 'use_motion_blur', False))
build('var_off', 'var', before=lambda: setattr(O['PART_blade'].cycles, 'use_motion_blur', False), after=lambda: steps('PART_blade', 3))
build('film_mid', 'film', before=lambda: mesh('PART_mid', O['RIG_dip'], (0.3, 0, 0), steps=2))
build('var_mid', 'var', before=lambda: mesh('PART_mid', O['RIG_dip'], (0.3, 0, 0), steps=2))
# the author's own number, equal to what the film's data needs for the dipping carrier
build('film_eq', 'film', before=lambda: mesh('PART_eq', O['RIG_dip'], (0.3, 0, 0), steps=3))
build('var_eq', 'var', before=lambda: mesh('PART_eq', O['RIG_dip'], (0.3, 0, 0), steps=3))
build('var_eq_lowered', 'var', before=lambda: mesh('PART_eq', O['RIG_dip'], (0.3, 0, 0), steps=3), after=lambda: steps('PART_eq', 1))
build('hang_on', 'var', after=hang_on)
build('steps_dip_film', 'var', after=lambda: steps('PART_dip', 3))
build('film_dip_high', 'film', after=lambda: steps('PART_dip', 5))        # the film's file with numbers changed after its build: not the kit's any more
build('film_blade_high', 'film', after=lambda: steps('PART_blade', 5))
build('film_blur_hand', 'film', after=lambda: setattr(O['PART_dip'].cycles, 'use_motion_blur', False))
build('var_blur_hand', 'var', after=lambda: setattr(O['PART_dip'].cycles, 'use_motion_blur', False))
# the two contracts do not lay the data on the file the same way: a channel that one of them alone declares, a channel bound to another thing
build('x_nodip', 'varnd', con=CON_NODIP)             # (the build leaves the dipping carrier unmoved)
build('film_nodip', 'filmnd', con=CON_NODIP)
build('x_to', 'varto', before=lambda: empty('RIG_dip2'), con=CON_TO)
build('x_gone', 'var', after=lambda: bpy.data.objects.remove(O['RIG_dip']))        # the same contracts, and a led thing that one file alone has
build('film_gone', 'film', after=lambda: bpy.data.objects.remove(O['RIG_dip']))
# right files that are read at many moments: a thing with 7 motion steps (the camera has 1), a thing hidden from the render with the most
# steps, a thing with more steps than anything of the film's that the variant alone has
build('film_seven', 'film', before=lambda: mesh('PART_seven', O['RIG_spin'], (0.2, 0.2, 0), steps=7))
build('var_seven', 'var', before=lambda: mesh('PART_seven', O['RIG_spin'], (0.2, 0.2, 0), steps=7))
build('film_hidden', 'film', before=lambda: mesh('SET_hidden', None, (0, 9, 0), steps=6, hide=True))
build('var_hidden', 'var', before=lambda: mesh('SET_hidden', None, (0, 9, 0), steps=6, hide=True))
build('var_extra', 'var', before=lambda: mesh('SET_extra', None, (0, 8, 0), steps=5))
build('film_extra', 'film', before=lambda: mesh('SET_extra', None, (0, 8, 0), steps=5))


def engine(name='BLENDER_WORKBENCH'):
    bpy.context.scene.render.engine = name


build('x_engine', 'var', after=engine)               # another renderer: the moments it reads a thing at are not known to the kit
build('film_engine', 'film', after=engine)
build('same_engine', 'film', after=lambda: (other_things(), engine()))


def velocity():
    """Things that Cycles blurs along a velocity it finds on them, not by what the file plays at the moments of the
    exposure: an attribute named velocity (on the mesh itself; stored on the mesh by a node tree as the file plays;
    on points that a node tree makes, at every frame, from frame 5 on only, and in a render but not in the view),
    a volume of a file with a velocity grid, a cache of a file, a fluid domain. A mesh and a volume whose own
    motion blur is off are among them; a volume without a file is there too, and has nothing of the kind."""
    said = {}
    mesh('PART_vel', None, (0.3, 7, 0)).data.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT')
    off = mesh('PART_vel_off', None, (0.6, 7, 0))
    off.data.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT')
    off.cycles.use_motion_blur, off.cycles.motion_steps = False, 6       # (more motion steps than anything else of the file has: Cycles reads none of them)
    said['off'] = [bool(off.cycles.use_motion_blur), int(off.cycles.motion_steps)]
    mesh('PART_cache', None, (0.9, 7, 0)).modifiers.new('cache', 'MESH_SEQUENCE_CACHE')
    fog = bpy.data.objects.new('PART_fog', bpy.data.volumes.new('PART_fog'))
    bpy.context.scene.collection.objects.link(fog)
    try:
        tank = mesh('PART_tank', None, (1.2, 7, 0))
        m = tank.modifiers.new('tank', 'FLUID')
        m.fluid_type = 'DOMAIN'
        m.domain_settings.cache_type = 'ALL'         # (nothing is simulated as the frames are stepped)
        said['tank'] = True
    except Exception as e:
        said['tank'] = repr(e)

    def tree(name, points=False, late=False, view=False):
        """A node tree that stores `velocity` on what it is handed, or on points that it makes of it; late: from frame 5 on only;
        view: in a render only (the tree asks whether it is the view)."""
        t = bpy.data.node_groups.new(name, 'GeometryNodeTree')
        for way in ('INPUT', 'OUTPUT'):
            t.interface.new_socket('Geometry', in_out=way, socket_type='NodeSocketGeometry')
        a, b, store = t.nodes.new('NodeGroupInput'), t.nodes.new('NodeGroupOutput'), t.nodes.new('GeometryNodeStoreNamedAttribute')
        store.data_type, store.domain = 'FLOAT_VECTOR', 'POINT'
        store.inputs['Name'].default_value = 'velocity'
        src = a.outputs[0]
        if points:
            made = t.nodes.new('GeometryNodeMeshToPoints')
            t.links.new(src, made.inputs['Mesh'])
            src = made.outputs['Points']
        t.links.new(src, store.inputs['Geometry'])
        end = store.outputs['Geometry']
        if late:
            clock, cmp, sw = t.nodes.new('GeometryNodeInputSceneTime'), t.nodes.new('FunctionNodeCompare'), t.nodes.new('GeometryNodeSwitch')
            cmp.data_type, cmp.operation, sw.input_type = 'FLOAT', 'GREATER_THAN', 'GEOMETRY'
            cmp.inputs[1].default_value = 4.5
            t.links.new(clock.outputs['Frame'], cmp.inputs[0])
            t.links.new(cmp.outputs[0], sw.inputs['Switch'])
            t.links.new(src, sw.inputs['False'])
            t.links.new(end, sw.inputs['True'])
            end = sw.outputs[0]
        if view:
            isv, sw = t.nodes.new('GeometryNodeIsViewport'), t.nodes.new('GeometryNodeSwitch')
            sw.input_type = 'GEOMETRY'
            t.links.new(isv.outputs[0], sw.inputs['Switch'])
            t.links.new(end, sw.inputs['False'])
            t.links.new(src, sw.inputs['True'])
            end = sw.outputs[0]
        t.links.new(end, b.inputs[0])
        return t

    try:
        mesh('PART_nodes', None, (1.5, 7, 0)).modifiers.new('made', 'NODES').node_group = tree('X_velocity')
        mesh('PART_points', None, (1.8, 7, 0)).modifiers.new('made', 'NODES').node_group = tree('X_points', points=True)
        mesh('PART_late', None, (2.1, 7, 0)).modifiers.new('made', 'NODES').node_group = tree('X_late', points=True, late=True)
        m = mesh('PART_render', None, (2.4, 7, 0)).modifiers.new('made', 'NODES')
        m.node_group, m.show_viewport = bpy.data.node_groups['X_points'], False       # (the modifier is on in a render only)
        mesh('PART_isview', None, (3.9, 7, 0)).modifiers.new('made', 'NODES').node_group = tree('X_isview', points=True, view=True)
        said['nodes'] = True
    except Exception as e:
        said['nodes'] = repr(e)
    try:                                             # a mesh in a collection that an empty instances (the mesh is in no collection of the scene),
        inner = mesh('PART_inner', None, (3.0, 7, 0))                                 # a mesh that the view does not show, curves (hair)
        inner.data.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT')
        col = bpy.data.collections.new('COL_inner')
        for c in list(inner.users_collection):
            c.objects.unlink(inner)
        col.objects.link(inner)
        inst = bpy.data.objects.new('PART_inst', None)
        inst.instance_type, inst.instance_collection, inst.location = 'COLLECTION', col, (0, 0, 0.5)
        bpy.context.scene.collection.objects.link(inst)
        unseen = mesh('PART_unseen', None, (3.3, 7, 0))
        unseen.data.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT')
        unseen.hide_viewport = True
        hair = bpy.data.hair_curves.new('PART_hair')
        hair.add_curves([4, 4])
        hair.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT')
        strands = bpy.data.objects.new('PART_hair', hair)
        bpy.context.scene.collection.objects.link(strands)
        strands.location = (3.6, 7, 0)
        said['more'] = True
    except Exception as e:
        said['more'] = repr(e)
    try:
        try:
            import openvdb as vdb
        except ImportError:
            import pyopenvdb as vdb
        def fog(name, grid, setting=None):
            """A volume of a file with a density grid and a velocity grid of that name (three names: three grids of one number each, for
            x, y and z); setting: the name the volume's own setting gives its velocity grid (Blender takes a name for it only of a grid
            that is loaded)."""
            d, w, n = vdb.FloatGrid(), vdb.Vec3SGrid(), 4
            d.copyFromArray(np.full((n, n, n), 1.0, dtype=np.float32))
            w.copyFromArray(np.full((n, n, n, 3), 1.0, dtype=np.float32))
            d.name, grids = 'density', [d]
            if isinstance(grid, str):
                w.name = grid
                grids.append(w)
            else:
                for one in grid:
                    grids.append(vdb.FloatGrid())
                    grids[-1].copyFromArray(np.full((n, n, n), 1.0, dtype=np.float32))
                    grids[-1].name = one
            path = os.path.join(ROOT, name + '.vdb')
            if not os.path.exists(path):
                vdb.write(path, grids=grids)
            vol = bpy.data.volumes.new(name)
            vol.filepath = path
            if setting:
                vol.grids.load()
                vol.velocity_grid = setting
            ob = bpy.data.objects.new(name, vol)
            bpy.context.scene.collection.objects.link(ob)
            return ob, str(vol.velocity_grid)

        fog('PART_fogv', 'velocity')[0].cycles.use_motion_blur = False               # the grid Cycles takes by its name; the object's own switch off
        said['fogs'] = [fog('PART_fogo', 'vel2')[1], fog('PART_fogs', 'vel2', 'vel2')[1], fog('PART_foga', 'velocity', 'density')[1], fog('PART_fogl', 'vel')[1]]
        for name, grid in (('PART_fogx', ('velocity_x', 'velocity_y', 'velocity_z')), ('PART_fogw', ('vx', 'vy', 'vz')), ('PART_fogn', ('wind_x', 'wind_y', 'wind_z')),
                           ('PART_fogz', ('velocity_y', 'velocity_z')), ('PART_fogc', 'Velocity')):
            fog(name, grid)
        said['fogv'] = True
    except Exception as e:
        said['fogv'] = repr(e)
    try:                                             # a mesh with the attribute, written to an Alembic file by Blender's own export and read back through
        src = mesh('PART_abc', None, (1.5, 7, 0))    # a mesh sequence cache with a cache file (Blender's own import); the first mesh is removed
        src.data.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', [0.0, 0.0, 1.0] * 3)
        path = os.path.join(ROOT, 'part_abc.abc')
        for o in bpy.context.scene.objects:
            try:
                o.select_set(o == src)
            except RuntimeError:
                pass
        bpy.context.view_layer.objects.active = src
        if not os.path.exists(path):
            bpy.ops.wm.alembic_export(filepath=path, start=1, end=2, selected=True, as_background_job=False)
        bpy.data.objects.remove(src)
        had = set(bpy.data.objects)
        bpy.ops.wm.alembic_import(filepath=path, set_frame_range=False, always_add_cache_reader=True, as_background_job=False)
        new = [o for o in bpy.data.objects if o not in had and o.type == 'MESH'][0]
        new.name = 'PART_abc'
        m = next(m for m in new.modifiers if m.type == 'MESH_SEQUENCE_CACHE')
        said['abc'] = dict(modifier=m.name, name=str(m.cache_file.velocity_name), unit=str(m.cache_file.velocity_unit), scale=float(m.velocity_scale),
                           volume=str(bpy.data.volumes['PART_fogv'].velocity_unit))
    except Exception as e:
        said['abc'] = repr(e)
    return said


def weigh():
    """Other plain values that weigh a velocity than the film's: a volume's scale and another volume's unit, a cache's scale, and of a cache with
    a file its scale and its file's name for the velocity and unit."""
    bpy.data.volumes['PART_fogv'].velocity_scale = 0.5
    bpy.data.volumes['PART_foga'].velocity_unit = 'SECOND'
    O['PART_cache'].modifiers['cache'].velocity_scale = 2.0
    m = next(m for m in O['PART_abc'].modifiers if m.type == 'MESH_SEQUENCE_CACHE')
    m.velocity_scale, m.cache_file.velocity_name = 3.0, 'other'
    m.cache_file.velocity_unit = 'FRAME' if m.cache_file.velocity_unit == 'SECOND' else 'SECOND'
    return dict(unit=str(m.cache_file.velocity_unit))


def weigh_keyed():
    """A volume's velocity scale keyed by Blender's own call: 1 at the first frame of the shot, 2 at the last."""
    v, said = bpy.data.volumes['PART_fogv'], {}
    try:
        for f, x in ((1, 1.0), (N, 2.0)):
            v.velocity_scale = x
            said[str(f)] = bool(v.keyframe_insert('velocity_scale', frame=f))
        v.velocity_scale = 1.0
    except Exception as e:
        said['error'] = repr(e)
    return said


def weigh_driven():
    """A volume's velocity scale under a driver, by Blender's own call: the value stands at 1 in the file as it is saved, and the driver, which
    reads a number that the volume's object holds, makes it 3 at every frame."""
    ob, v, said = O['PART_fogv'], bpy.data.volumes['PART_fogv'], {}
    try:
        ob['weight'] = 3.0
        fc = v.driver_add('velocity_scale')
        fc.driver.type = 'SUM'
        var = fc.driver.variables.new()
        var.type, var.targets[0].id, var.targets[0].data_path = 'SINGLE_PROP', ob, '["weight"]'
        v.velocity_scale = 1.0
        said = dict(driver=str(fc.driver.type), reads=float(ob['weight']), stands=float(v.velocity_scale))
    except Exception as e:
        said['error'] = repr(e)
    return said


def post():
    """What a render of the scene would do after its picture: a strip in the sequencer (a render then shows the strip, not the scene) and a
    compositor that writes a file of its own beside the files."""
    sc, said = bpy.context.scene, {}
    try:
        ed = sc.sequence_editor_create()
        strips = ed.strips if hasattr(ed, 'strips') else ed.sequences
        try:
            strips.new_effect(name='card', type='COLOR', channel=1, frame_start=1, length=N)
        except TypeError:
            strips.new_effect(name='card', type='COLOR', channel=1, frame_start=1, frame_end=N + 1)
        said['strips'] = len(strips)
    except Exception as e:
        said['strips'] = repr(e)
    try:
        sc.use_nodes = True
        nt = sc.node_tree
        out, src = nt.nodes.new('CompositorNodeOutputFile'), next((n for n in nt.nodes if n.type == 'R_LAYERS'), None) or nt.nodes.new('CompositorNodeRLayers')
        out.base_path = os.path.join(ROOT, 'post_out')
        nt.links.new(src.outputs[0], out.inputs[0])
        card = nt.nodes.new('CompositorNodeImage')   # ... and a picture that the file holds, which the node writes whatever was rendered
        card.image = bpy.data.images.new('POST_card', 8, 8)
        out.file_slots.new('card')
        nt.links.new(card.outputs[0], out.inputs[-1])
        said['nodes'] = sorted(n.type for n in nt.nodes)
    except Exception as e:
        said['nodes'] = repr(e)
    return dict(said, compositing=bool(sc.render.use_compositing), sequencer=bool(sc.render.use_sequencer))


def still():
    bpy.context.scene.render.use_motion_blur = False


def curve_far():
    """A curve made by hand in the animation of ANOTHER scene, which reaches the shutter curve of the shot's scene through a pointer: the
    other scene has the shot's scene as its background."""
    far = bpy.data.scenes.new('FAR')
    far.background_set = bpy.context.scene
    path = 'background_set.render.motion_blur_shutter_curve.curves[0].points[0].location'
    ad = own_action(far)
    try:
        fc = ad.action.fcurve_ensure_for_datablock(far, path)
    except Exception:
        fc = ad.action.fcurves.new(path)
    for f in (1, N):
        fc.keyframe_points.insert(f, 0.0)
    return dict(path=str(fc.data_path), scene=bpy.context.scene.name, scenes=sorted(x.name for x in bpy.data.scenes))


build('film_velocity', 'film', before=velocity)
build('var_velocity', 'var', before=velocity)
build('var_velocity_post', 'var', before=velocity, after=post)
build('var_velocity_w', 'var', before=velocity, after=weigh)
build('film_velocity_key', 'film', before=velocity, after=weigh_keyed)
build('var_velocity_key', 'var', before=velocity, after=weigh_keyed)
build('var_velocity_drv', 'var', before=velocity, after=weigh_driven)
build('var_velocity_movie', 'var', before=velocity, after=lambda: (setattr(bpy.context.scene.render.image_settings, 'file_format', 'FFMPEG'),
                                                                  dict(format=str(bpy.context.scene.render.image_settings.file_format),
                                                                       movie=bool(bpy.context.scene.render.is_movie_format)))[1])
build('film_velocity_still', 'film', before=lambda: (still(), velocity())[1])          # (the motion blur is off before the channels are bound)
build('var_velocity_still', 'var', before=lambda: (still(), velocity())[1])


# ---- q. what animates WHICH moments of a frame Cycles reads
def keys(struct, prop, pairs):
    """Keys on a value by Blender's own call: [(frame, value)]. The file is left with the value it had."""
    was = getattr(struct, prop)
    for f, v in pairs:
        setattr(struct, prop, v)
        assert struct.keyframe_insert(prop, frame=f), (struct, prop)
    setattr(struct, prop, was)


def by_hand(name, path, pairs=((1, 1.0), (N, 1.0))):
    """A curve made by hand in the own action of a datablock, under any path."""
    idb = holder(name)
    ad = own_action(idb)
    try:
        fc = ad.action.fcurve_ensure_for_datablock(idb, path)
    except Exception:
        fc = ad.action.fcurves.new(path)
    for f, v in pairs:
        fc.keyframe_points.insert(f, v)
    return fc


def driven(struct, prop, kind, mute=False):
    """A driver of one of Blender's types on a value, by Blender's own call. It reads the x of the arm."""
    fc = struct.driver_add(prop)
    fc.driver.type, fc.mute = kind, mute
    v = fc.driver.variables.new()
    v.type, v.targets[0].id, v.targets[0].data_path = 'SINGLE_PROP', O['RIG_arm'], 'location.x'
    if kind == 'SCRIPTED':
        fc.driver.expression = v.name + ' + 0'
    return str(fc.driver.type) + (' switched off' if fc.mute else '')


def moment_keys():
    sc = bpy.context.scene
    keys(sc.render, 'motion_blur_shutter', ((1, 0.5), (N, 0.3)))                 # in the scene's own action
    keys(sc.render, 'motion_blur_position', ((1, 'CENTER'), (N, 'START')))
    keys(O['SET_wall'].cycles, 'motion_steps', ((1, 2), (N, 5)))                 # in the object's own action
    keys(O['PART_blade'].cycles, 'use_motion_blur', ((1, True), (N, False)))
    by_hand('scene', 'render.use_motion_blur')                                    # Blender keys no such value: a curve made by hand
    by_hand('scene', 'camera.cycles.motion_steps').mute = True                    # from another datablock, through a pointer; and switched off
    by_hand('scene', 'objects["PART_dip"].cycles.use_motion_blur')
    by_hand('PART_own2', 'cycles["motion_steps"]')                                # the value named in brackets
    by_hand('PART_mark', '["cycles"]["motion_steps"]')
    by_hand('RIG_arm', 'gone.cycles.motion_steps')                                # a path that cannot be followed, with such a name
    by_hand('scene', 'view_layers[0].use_motion_blur')                            # the switch of a view layer, its vector pass, whether it is rendered
    by_hand('scene', 'view_layers[0].use_pass_vector', ((1, 0.0), (N, 0.0)))
    by_hand('scene', 'view_layers[0].use')
    by_hand('scene', 'render.motion_blur_shutter_curve.curves[0].points[0].location', ((1, 0.0), (N, 0.0)))      # a point of the shutter curve
    keys(O['PART_dip'].cycles, 'use_deform_motion', ((1, True), (N, False)))
    try:
        group = O['PART_mark'].path_resolve('["cycles"]')
        return dict(group=[type(group).__name__, getattr(getattr(group, 'bl_rna', None), 'identifier', None)])
    except Exception as e:
        return dict(group=repr(e))


def moment_drivers():
    sc = bpy.context.scene
    return [driven(sc.render, 'motion_blur_shutter', 'AVERAGE'), driven(sc.render, 'motion_blur_position', 'MIN'),
            driven(O['SET_wall'].cycles, 'motion_steps', 'SUM'), driven(O['PART_blade'].cycles, 'use_motion_blur', 'SCRIPTED'),
            driven(O['CAM_S1'].cycles, 'motion_steps', 'MAX', mute=True)]


def len_keyed():
    keys(bpy.context.scene.render, 'motion_blur_shutter', ((1, 0.5), (N, 0.5)))       # the standing value at every frame: no picture changes


def len_strip():
    len_keyed()
    into_strip('scene')
    ad = bpy.context.scene.animation_data
    ad.nla_tracks[0].mute = True                                                  # and the track is switched off
    return dict(action=ad.action is not None, tracks=len(ad.nla_tracks), muted=bool(ad.nla_tracks[0].mute))


def right_things():
    """What is animated and is none of the values that say at which moments Cycles reads a frame."""
    sc, wall = bpy.context.scene, O['SET_wall']
    sc.cycles.rolling_shutter_type = 'TOP'
    keys(sc.cycles, 'rolling_shutter_duration', ((1, 0.1), (N, 0.4)))
    wall['motion_steps'] = 3                                                      # a custom property of such a name
    assert wall.keyframe_insert('["motion_steps"]', frame=1)
    by_hand('scene', 'cycles.motion_steps')                                       # the scene's own Cycles settings have no such value
    by_hand('SET_wall', 'cycles.use_camera_cull', ((1, 0.0), (N, 0.0)))           # another value of an object's Cycles settings
    by_hand('SET_wall', 'gone.cycles.use_camera_cull')                            # a path that cannot be followed, with another name


def layer_off():
    bpy.context.scene.view_layers[0].use_motion_blur = False


def layer_more(rendered, vector=False):
    """A second view layer; rendered or not, its motion blur switch is off (vector: and its vector pass on)."""
    layer = bpy.context.scene.view_layers.new('Two')
    layer.use, layer.use_motion_blur, layer.use_pass_vector = rendered, False, vector
    return [[x.name, bool(x.use), bool(x.use_motion_blur), bool(x.use_pass_vector)] for x in bpy.context.scene.view_layers]


def shutter_curve(extend='HORIZONTAL'):
    """A shutter curve whose points do not reach the two ends of the exposure and are joined by straight lines (vector handles): between the
    first and the last of them the curve is the same whatever its extension is, outside them Cycles weighs by the extension."""
    curve = bpy.context.scene.render.motion_blur_shutter_curve
    points = curve.curves[0].points
    points[0].location, points[len(points) - 1].location = (0.3, 1.0), (0.7, 0.8)
    for p in points:
        p.handle_type = 'VECTOR'
    curve.extend = extend
    curve.update()
    curve.initialize()
    return dict(points=[[round(x, 4) for x in p.location] for p in points], extend=str(curve.extend), handles=[str(p.handle_type) for p in points],
                weights=[float(curve.evaluate(curve.curves[0], i / 255.0)) for i in range(256)])


build('q_keys', 'var', after=moment_keys)
build('q_curve_far', 'var', after=curve_far)
build('q_drivers', 'var', after=moment_drivers)
build('q_strip', 'var', after=len_strip)
build('var_len', 'var', after=len_keyed)
build('film_len', 'film', after=len_keyed)
build('same_len', 'film', after=lambda: (other_things(), len_keyed()))
build('var_right', 'var', after=right_things)
build('film_right', 'film', after=right_things)
# ---- r. the plain values that say at which moments Cycles reads a frame
build('var_layer', 'var', after=layer_off)
build('film_layer', 'film', after=layer_off)
build('same_layer', 'film', after=lambda: (other_things(), layer_off()))
build('var_two', 'var', after=lambda: layer_more(True))
build('var_unused', 'var', after=lambda: layer_more(False))
build('var_vec_two', 'var', after=lambda: layer_more(True, vector=True))       # the SECOND layer is rendered with the vector pass and without blur
build('film_vec_two', 'film', after=lambda: layer_more(True, vector=True))
build('var_remap', 'var', after=lambda: setattr(bpy.context.scene.render, 'frame_map_new', 200))
build('var_step', 'var', after=lambda: setattr(bpy.context.scene, 'frame_step', 2))
build('var_vector', 'var', after=lambda: setattr(bpy.context.scene.view_layers[0], 'use_pass_vector', True))
build('film_vector', 'film', after=lambda: setattr(bpy.context.scene.view_layers[0], 'use_pass_vector', True))


def vector_bare(render=False):
    """The vector pass of the view layer on, and no motion blur: the layer's own switch off, or the render's."""
    sc = bpy.context.scene
    sc.view_layers[0].use_pass_vector = True
    if render:
        sc.render.use_motion_blur = False
    else:
        sc.view_layers[0].use_motion_blur = False


for name, data in (('var_vec', 'var'), ('film_vec', 'film'), ('same_vec', 'film')):
    build(name, data, after=vector_bare)
build('var_vec_render', 'var', after=lambda: vector_bare(True))
build('film_vec_render', 'film', after=lambda: vector_bare(True))
build('var_deform', 'var', after=lambda: setattr(O['PART_mark'].cycles, 'use_deform_motion', False))
build('var_single', 'var', after=lambda: setattr(bpy.context.scene.render, 'use_single_layer', True))


def camera_two(steps=6, first=False):
    """A second camera at the place of the first, with motion steps of its own, that a marker at frame 6 binds. With that marker alone Blender
    takes its camera at every frame of the shot (before the marker too). first: another marker at frame 1 binds the first camera, so the
    camera of the scene changes inside the shot, at frame 6."""
    sc = bpy.context.scene
    two = bpy.data.objects.new('CAM_B', O['CAM_S1'].data)
    sc.collection.objects.link(two)
    two.parent, two.rotation_euler = O['CAM_S1'].parent, O['CAM_S1'].rotation_euler
    two.cycles.motion_steps = steps
    if first:
        sc.timeline_markers.new('open', frame=1).camera = O['CAM_S1']
    sc.timeline_markers.new('cut', frame=6).camera = two
    at = {}
    for f in (1, 5, 6, 12):
        sc.frame_set(f)
        at[str(f)] = sc.camera.name
    sc.frame_set(1)
    return dict(camera=sc.camera.name, at=at)


def camera_other(steps, blur=True, deform=True):
    """Another object at the place of the shot's camera, on its data, is the scene's camera (its motion steps and its two switches as given)."""
    sc = bpy.context.scene
    two = bpy.data.objects.new('CAM_B', O['CAM_S1'].data)
    sc.collection.objects.link(two)
    two.parent, two.rotation_euler, two.cycles.motion_steps, sc.camera = O['CAM_S1'].parent, O['CAM_S1'].rotation_euler, steps, two
    two.cycles.use_motion_blur, two.cycles.use_deform_motion = blur, deform
    return dict(camera=sc.camera.name, was=[bool(O['CAM_S1'].cycles.use_motion_blur), bool(O['CAM_S1'].cycles.use_deform_motion), int(O['CAM_S1'].cycles.motion_steps)],
                now=[bool(two.cycles.use_motion_blur), bool(two.cycles.use_deform_motion), int(two.cycles.motion_steps)])


build('var_cam_other', 'var', after=lambda: camera_other(6))
build('var_cam_alike', 'var', after=lambda: camera_other(1))
build('var_cam_blur', 'var', after=lambda: camera_other(1, blur=False))
build('var_cam_deform', 'var', after=lambda: camera_other(1, deform=False))
def layer_driver():
    """A driver, by Blender's own call, on the motion blur switch of the view layer; it gives the standing value."""
    fc = bpy.context.scene.view_layers[0].driver_add('use_motion_blur')
    fc.driver.type, fc.driver.expression = 'SCRIPTED', '1'
    return dict(type=str(fc.driver.type), path=fc.data_path)


build('q_layer_driver', 'var', after=layer_driver)


def camera_out(steps=None, keep=None):
    """The scene's camera is taken out of the scene's collections: it stays the scene's camera, and is not among the scene's objects.
    keep: what holds the object in the file when it is saved: nothing, a 'fake' user, or the collection of another scene that is this
    scene's background 'set'."""
    sc, cam = bpy.context.scene, O['CAM_S1']
    for c in list(cam.users_collection):
        c.objects.unlink(cam)
    if keep == 'fake':
        cam.use_fake_user = True
    elif keep == 'set':
        back = bpy.data.scenes.new('BACK')
        back.collection.objects.link(cam)
        sc.background_set = back
    if steps:
        cam.cycles.motion_steps = steps
    return dict(among=cam.name in sc.objects, camera=sc.camera.name, steps=int(cam.cycles.motion_steps))


for keep in (None, 'fake', 'set'):
    tag = '_' + keep if keep else ''
    build('film_cam_out' + tag, 'film', after=lambda: camera_out(None, keep))
    build('var_cam_out' + tag, 'var', after=lambda: camera_out(None, keep))
    build('var_cam_out3' + tag, 'var', after=lambda: camera_out(3, keep))


def roll_standing():
    sc = bpy.context.scene
    sc.cycles.rolling_shutter_type, sc.cycles.rolling_shutter_duration = 'TOP', 0.1


build('film_roll', 'film', after=roll_standing)


def layers_two(*names, fault=None):
    """A second view layer that is rendered and holds more things than the first: the things named are moved into a collection that the first
    layer leaves out."""
    sc = bpy.context.scene
    col = bpy.data.collections.new('COL_two')
    sc.collection.children.link(col)
    for n in names:
        for c in list(O[n].users_collection):
            c.objects.unlink(O[n])
        col.objects.link(O[n])
    two = sc.view_layers.new('Two')
    sc.view_layers[0].layer_collection.children['COL_two'].exclude = True
    if fault:
        fault()
    for layer in sc.view_layers:
        layer.update()
    return dict(window=bpy.context.view_layer.name, first=sorted(n for n in names if n in sc.view_layers[0].objects), two=sorted(n for n in names if n in two.objects),
                rendered=[layer.name for layer in sc.view_layers if layer.use])


build('film_lay', 'film', after=lambda: layers_two('SET_wall'))
build('var_lay', 'var', after=lambda: layers_two('SET_wall'))
build('film_lay_led', 'film', after=lambda: layers_two('RIG_dip', 'PART_dip'))
build('var_lay_led', 'var', after=lambda: layers_two('RIG_dip', 'PART_dip'))
build('x_lay_led', 'var', after=lambda: layers_two('RIG_dip', 'PART_dip', fault=lambda: more('RIG_dip', 'delta_location', 2, 0.05)))


def crane_apart():
    """The crane as an armature that nothing hangs on and that hangs on nothing: its bone `jib` is led all the same."""
    ob = bpy.data.objects.new('RIG_crane', bpy.data.armatures.new('RIG_crane'))
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT')
    b = ob.data.edit_bones.new('jib')
    b.head, b.tail = (0, 0, 0), (0, 0, 1)
    bpy.ops.object.mode_set(mode='OBJECT')


build('film_lay_bone', 'filmc', before=crane, after=lambda: layers_two('SET_wall'), con=CON_CRANE)
build('var_lay_bone_in', 'varc', before=crane, after=lambda: layers_two('SET_wall'), con=CON_CRANE)
build('var_lay_bone', 'varc', before=crane_apart, after=lambda: layers_two('RIG_crane'), con=CON_CRANE)


def window_two():
    """The file's window stands at the second view layer when the file is saved."""
    bpy.context.window.view_layer = bpy.context.scene.view_layers['Two']


build('film_lay_win', 'film', after=lambda: layers_two('RIG_dip', 'PART_dip', fault=window_two))
build('var_lay_win', 'var', after=lambda: layers_two('RIG_dip', 'PART_dip', fault=window_two))
build('film_cam2', 'film', after=camera_two)
build('var_cam2', 'var', after=camera_two)
build('var_cam2_more', 'var', after=lambda: camera_two(7))
build('film_cam3', 'film', after=lambda: camera_two(first=True))
build('var_cam3', 'var', after=lambda: camera_two(first=True))
build('film_curve', 'film', after=shutter_curve)
build('var_curve', 'var', after=shutter_curve)
build('var_curve_ext', 'var', after=lambda: shutter_curve('EXTRAPOLATED'))
for name, said in (('norise', dict(led=True, steps={})), ('unled', dict(led=False))):       # records beside the film's data that name no object, or no led shot
    os.makedirs(os.path.join(ROOT, name + '.rec', 'preview'))
    for n in ('contracts.json', 'simulate.py', 'data'):
        os.symlink(os.path.join(ROOT, 'film.rec', n), os.path.join(ROOT, name + '.rec', n))
    json.dump(dict(shots=[dict(id='S1', ok=True, data=said)]), open(os.path.join(ROOT, name + '.rec', 'preview', 'build_report.json'), 'w'))
os.makedirs(os.path.join(ROOT, 'swapped.rec'))       # the record of the build on the other data, beside the film's data
for n in ('contracts.json', 'simulate.py', 'preview'):
    os.symlink(os.path.join(ROOT, 'var.rec', n), os.path.join(ROOT, 'swapped.rec', n))
os.symlink(os.path.join(FOLDER['film'], 'data'), os.path.join(ROOT, 'swapped.rec', 'data'))
os.makedirs(os.path.join(ROOT, 'twice.rec', 'preview'))       # the variant's record, where another channel had raised one of its objects to less before
for n in ('contracts.json', 'simulate.py', 'data'):
    os.symlink(os.path.join(ROOT, 'var.rec', n), os.path.join(ROOT, 'twice.rec', n))
said = json.load(open(os.path.join(ROOT, 'var.rec', 'preview', 'build_report.json')))
said['shots'][-1]['data']['steps'] = dict(cart=dict(steps=2, raised=['PART_blade']), **said['shots'][-1]['data']['steps'])
json.dump(said, open(os.path.join(ROOT, 'twice.rec', 'preview', 'build_report.json'), 'w'))
json.dump(BUILT, open(os.path.join(ROOT, 'built.json'), 'w'))
print('RIG OK')
''')
assert 'RIG OK' in blender('--factory-startup', '-P', root / 'rig.py', '--', k, work)
built = json.loads((work / 'built.json').read_text())
work_x = root / 'derived_x'                                                # the same rig over 48 frames: who else writes what a channel leads (3h, 3i)
work_x.mkdir()
assert 'RIG OK' in blender('--factory-startup', '-P', root / 'rig.py', '--', k, work_x, 'x')
BUILT = {work: built, work_x: json.loads((work_x / 'built.json').read_text())}
PROTECT = ['camera', 'shutter', 'focus', 'aperture']
OLD_KEYS = {'same', 'against', 'problems', 'groups', 'paths', 'tolerance', 'against_sha256', 'frames', 'range', 'how', 'exposure'}
OBJECT = 'object %s takes part in the motion blur otherwise ([True, %s, %d] against [True, %s, %d])'


def compare(name, against='film', data=True, folders=None, work=work, resize=None, parts=None, until=None):
    """The report of samecam.py for NAME.blend against AGAINST.blend; with `data`, each on the data it was built on
    and with the record of its own build (the folder NAME.rec that the rig left beside it). resize: the size a
    smaller variant asks for (the file is then saved again at that size when it is the same shot). parts: read by
    that many processes (else in one pass, by one). until: the file that holds the end of the
    task (rule 11)."""
    rep = work / (name + '.json')
    rep.unlink(missing_ok=True)
    spec = dict(protect=PROTECT, **(dict(resize=resize) if resize else {}), **(dict(parts=parts) if parts else {}))
    if data:
        new, old = folders or (name + '.rec', against + '.rec')
        spec['data'] = dict(sid='S1', new=str(work / new), old=str(work / old), **(dict(until=str(until)) if until else {}))
    log = blender('--disable-autoexec', work / (name + '.blend'), '-P', k / 'samecam.py', '--', work / (against + '.blend'), json.dumps(spec), rep, ok=None)
    r = json.loads(rep.read_text())
    assert ('SAMECAM same' in log) == r['same'] and ('SAMECAM DIFFERENT' in log) != r['same'], log[-1500:]
    if any(p.startswith(CONTRACT) for p in r['problems']):                 # refused by the two contracts: nothing of the files was read
        assert set(r) == {'same', 'against', 'problems', 'groups', 'paths', 'tolerance', 'against_sha256', 'derived'} and set(r['derived']) == {'sid', 'contracts'}, sorted(r)
    elif data and 'animated' in r.get('derived', {}) and 'grid' not in r['derived']:     # refused by what animates the moments or by a plain value that
        d = r['derived']                                                   # differs: no frame of either file was read
        assert set(r) == {'same', 'against', 'problems', 'groups', 'paths', 'tolerance', 'against_sha256', 'derived'}, sorted(r)
        assert set(d) == {'sid', 'contracts', 'animated', 'outside', 'exposed', 'unplayed', 'layer'} and d['contracts']['same'] is True and not r['same'], d
        assert (any(d['animated']) or any(d['outside']) or any(d['unplayed'])) == any(p.startswith(TOLD[:19]) for p in r['problems']), r['problems']
        assert len(d['unplayed']) == 2 and len(d['layer']) == 2 and all(isinstance(n, str) and n for n in d['layer']), d
        assert (d['exposed'][0] != d['exposed'][1]) == any(UNLIKE[:35] in p and not p.startswith('the shutter curve') for p in r['problems']), r['problems']
    elif any(p.startswith(TIME) for p in r['problems']):                   # refused by the task's time: what the clock knew
        assert set(r) == {'same', 'against', 'problems', 'groups', 'paths', 'tolerance', 'against_sha256', 'derived'} and not r['same'], sorted(r)
        assert set(r['derived']) == {'sid', 'contracts', 'clock'} and set(r['derived']['clock']) == {'until', 'began', 'took', 'cost', 'left'}, r['derived']
    elif not any('could not be compared' in p for p in r['problems']):     # the keys of the report: what it always had, and `derived` with `data` only
        more = {'resized', 'was', 'blend_sha256'} if resize and r['same'] else set()
        assert (set(r) == OLD_KEYS | {'derived'} | more) if data else (set(r) == OLD_KEYS | more), sorted(r)
    if data and 'grid' in r.get('derived', {}):                            # what is in every report on the data: the contracts, the renderer, the moments
        d, n = r['derived'], r['frames']
        g = d['grid']
        assert d['contracts']['same'] is True and d['contracts']['differ'] == [] and len(d['engine']) == 2 and len(d['velocity']) == 2, d
        assert d['animated'] == [[], []] and d['outside'] == [[], []], d   # nothing animates which moments Cycles reads, in a file that was read,
        assert d['unplayed'] == [[], []] and len(d['layer']) == 2 and all(isinstance(n, str) and n for n in d['layer']), d     # every led thing is played,
        assert len(d['weighed']) == 2 and all(isinstance(x, list) for x in d['weighed']), d['weighed']    # what weighs a velocity was read in each file,
        assert set(d['clock']) == {'until', 'began', 'took', 'cost', 'left'} and (d['clock']['until'] is None) == (until is None) and len(d['read']) == 2, (d['clock'], d['read'])
        assert d['exposed'][0] == d['exposed'][1] and LAYER in d['exposed'][0], d['exposed']      # and the plain values of rule 8 are the same
        assert g['moments'] == len(g['at']) and g['at'] == sorted(g['at']) and 0.0 not in g['at'] and len(g['steps']) == 2, g
        q = d['played'][0]                                                 # (the new file's own frames; the film's may have others)
        assert q['components'] == 0 or q['moments'] == n * (1 + g['moments']), (d['played'], n, g['moments'])
    return r


CONTRACT = 'the two contracts: '
TIME = ('cannot be told: the comparison does not fit the time that its task has left', 'cannot be told: the end of the task could not be read')
TOLD = ('cannot be told: in %s %s: Cycles may then read a frame at moments that change from frame to frame, and the comparison reads every frame at the moments '
        'of the settings as they stand')
UNLIKE = ' is not the same in the two files (%s in the film\'s, %s in the file): Cycles reads or weighs the moments of a frame by it'


def refused(name, *words, against='film', only=None, **more):
    """NAME is refused with the data given; every word is in a problem; `only`: every problem has one of these."""
    r = compare(name, against, **more)
    assert not r['same'] and all(any(w in p for p in r['problems']) for w in words), (name, r['problems'])
    assert only is None or all(any(w in p for w in only) for p in r['problems']), (name, r['problems'])
    return r


# a. the honest file on other data
F, V_ = built['film'], built['var']
fast_v, fast_f = V_['steps'].get('spin', 1), F['steps'].get('dip', 1)
assert fast_v == 3 and fast_f == 3 and set(F['steps']) == {'dip'} and set(V_['steps']) == {'spin'}, (F['steps'], V_['steps'])
assert [(F['objects'][n], V_['objects'][n]) for n in ('PART_blade', 'PART_own2', 'PART_dip', 'PART_mark', 'SET_wall', 'CAM_S1')] == [
    (1, fast_v), (2, fast_v), (fast_f, 1), (4, 4), (2, 2), (1, 1)], (F['objects'], V_['objects'])
r = compare('var')
assert r['same'] and r['problems'] == [] and r['frames'] == 12 and r['groups'] == PROTECT, r
d = r['derived']
assert d['sid'] == 'S1' and d['block'] and d['led'] and d['rules'] == TRUE and d['why'] == [] and d['channels'] == ['cart', 'dip', 'mark', 'spin', 'stop', 'zoom'], d
NONE = dict(objects=0, values=0, led=0)
assert d['differences'] == NONE
assert d['camera'] == ['own values', 'own values'] and d['focus'] == ['own values', 'own values'] and sorted(d['pin']) == sorted(
    ['data/channels.npz', 'data/events.jsonl', 'data/META.json', 'simulate.py']), d
assert sorted(d['steps'], key=lambda e: e['object']) == [                 # the numbers are the ones bind_shot reported when it built the two files,
    dict(object='PART_blade', film=1, variant=fast_v, film_needs=1, variant_needs=fast_v, film_wrote=None, variant_wrote=fast_v, channel='spin'),      # and wrote
    dict(object='PART_dip', film=fast_f, variant=1, film_needs=fast_f, variant_needs=1, film_wrote=fast_f, variant_wrote=None, channel='dip'),
    dict(object='PART_own2', film=2, variant=fast_v, film_needs=1, variant_needs=fast_v, film_wrote=None, variant_wrote=fast_v, channel='spin')], d['steps']
assert F['raised'] == dict(dip=['PART_dip']) and sorted(V_['raised']['spin']) == ['PART_blade', 'PART_own2'], (F['raised'], V_['raised'])
# rule 4 on the honest file: the records are there, nobody else writes, 26 led components read at 12 frames and at the 16 moments of each exposure
# at which anything of the two files is rendered (the thing with the most motion steps has 4: 2 ** 4 + 1 moments, the frame among them); the
# camera itself (1 step) is read at 2 of them, as before
assert d['record'] == [True, True] and d['writers'] == [[], []] and d['off'] == [[], []] and d['hang'] == [[], []] and d['not_plain'] == [[], []], d
assert d['played'] == [dict(components=26, moments=12 * 17, places=4)] * 2 and r['how'] == ['the whole scene at every frame'] * 2, (d['played'], r['how'])
assert d['carried'] == dict(things=4, moments=12 * 17, unread=0, only=[]), d['carried']       # and what carries the 4 led things compared with the film's (4c)
assert d['grid'] == dict(steps=[4, 4], camera=[1, 1], above=[4, 4], moments=16, at=[-0.25 + i / 32 for i in range(17) if i != 8]) and r['exposure'] == 2, d['grid']
assert d['contracts'] == dict(same=True, channels=7, shots=1, differ=[]) and d['engine'] == ['CYCLES', 'CYCLES'] and d['velocity'] == [[], []], d
r = refused('var', OBJECT % ('PART_blade', True, 1, True, fast_v), OBJECT % ('PART_dip', True, fast_f, True, 1), OBJECT % ('PART_own2', True, 2, True, fast_v),
            ': camera differs', ': exposure differs', ': focus differs', data=False)       # without the key: as today
VALUES = 45                                                               # the values of a frame that differ; the count line has them and the objects it named
assert r['problems'][-1] == '... %d differences in all' % (3 + VALUES), r['problems']
r = compare('var_shake')                                                  # a carrier that shakes: the camera's own steps are the data's too,
assert r['same'] and r['exposure'] == 8, r                                # and the camera is read at the moments those steps give
assert built['var_shake']['steps'] == dict(spin=3, cart=3) and built['var_shake']['objects']['CAM_S1'] == 3
assert sorted((e['object'], e['film'], e['variant'], e['film_needs'], e['variant_needs'], e['channel']) for e in r['derived']['steps']) == [
    ('CAM_S1', 1, 3, 1, 3, 'cart'), ('PART_blade', 1, 3, 1, 3, 'spin'), ('PART_dip', 3, 1, 3, 1, 'dip'), ('PART_own2', 2, 3, 1, 3, 'spin')], r['derived']['steps']
refused('var_shake', OBJECT % ('CAM_S1', True, 1, True, 3), data=False)
r = compare('var_many', against='film_many')                              # more objects than a report names: every one is in the record
assert r['same'] and len(r['derived']['steps']) == 17 and r['derived']['differences'] == NONE, r['derived']
r = refused('var_many', against='film_many', data=False)                  # without the key the report of always: twelve named, and counted as twelve
assert len(r['problems']) == 13 and all(p.startswith('object PART_') for p in r['problems'][:12]) and r['problems'][12] == '... %d differences in all' % (12 + VALUES), r['problems']
r = refused('var_many', against='film_many', folders=('bare_out', 'bare_out'))
assert r['problems'][12] == '... %d differences in all' % (12 + VALUES) and r['derived']['differences'] == dict(objects=17, values=VALUES, led=0), r
print('3a. the honest file on other data: the same shot on its data, refused against the film\'s numbers', flush=True)

# b. a protected value changed by hand: the sentence of today
r = refused('steps_high')
assert r['problems'] == [OBJECT % ('PART_blade', True, 1, True, 6)] and r['derived']['differences'] == dict(objects=1, values=0, led=0), r
assert refused('wall')['problems'] == [OBJECT % ('SET_wall', True, 2, True, 3)]
r = refused('steps_own_lowered')                                          # the author's own number, lowered to what the data needs: not the film's
assert r['problems'] == [OBJECT % ('PART_mark', True, 4, True, 1)] and r['derived']['rules'] == TRUE, r['problems']
assert refused('flag')['problems'] == [OBJECT % ('PART_blade', True, 1, False, fast_v)]
r = refused('blur_off', 'object PART_blade takes part in the motion blur otherwise ([True, True, 1] against [False, True, 3])')
r = refused('var_off', 'object PART_blade takes part in the motion blur otherwise ([False, True, 1] against [False, True, 3])', 'data_sampling_ok',
            against='film_off')                                           # its blur off in both files, its steps set by hand to what the data needs:
assert 'PART_blade' not in [e['object'] for e in r['derived']['steps']], r['derived']['steps']      # the kit raises nothing there, the number is the film's
r = refused('steps_neither', OBJECT % ('PART_blade', True, 1, True, 2), 'data_sampling_ok')
assert len(r['problems']) == 2, r['problems']
for name in ('offset', 'delta', 'parentinv', 'turn', 'delta_turn', 'delta_scale', 'mode', 'lens'):
    r = refused(name, 'frame 1: camera differs', 'frame 1: exposure differs', only=(': camera differs', ': exposure differs', '... 24 differences in all'))
    assert r['derived']['rules'] == TRUE and len(r['problems']) == 13 and r['derived']['differences'] == dict(objects=0, values=24, led=0), (name, r['problems'])
OWN = 'frame %s: %s is not as in the film\'s in its own values that no channel leads (%s'
r = refused('carrier_scale', 'frame 1: camera differs', 'frame 1: exposure differs', OWN % ('1', 'Object "RIG_cart"', 'scale [0]: 1.0 against 1.00'),
            only=(': camera differs', ': exposure differs', 'in its own values that no channel leads', '... 25 differences in all'))       # a led thing: said of it too (4c)
assert r['derived']['rules'] == TRUE and len(r['problems']) == 13 and r['derived']['differences'] == dict(objects=0, values=24, led=1), r['problems']
# the sentence names the first place where the two differ (not a matrix cut short): the object on the way, the value, the two numbers
r = refused('offset', 'frame 1: camera differs (its place, the own values of the object 2 up its way to the root, location [0]: 0.0 against 0.001')
r = refused('mode', 'frame 1: camera differs (its place, the own values of the thing itself, rotation mode: "XYZ" against "ZXY")')
r = refused('lens', 'frame 1: camera differs (shift_x: 0.0 against 0.00999')
refused('lens', 'frame 1: exposure differs (moment 1 of the exposure, shift_x: 0.0 against 0.00999')
r = refused('focus_offset', 'frame 1: focus differs', only=(': focus differs',))
assert len(r['problems']) == 12 and r['derived']['rules'] == TRUE, r['problems']
refused('shutter', ': shutter differs')
assert refused('shorter')['problems'][0].startswith('frame range or rate: [1, 12, 24.0] against [1, 11, 24.0]')
for name in ('steps_high', 'wall', 'flag', 'blur_off', 'offset', 'lens', 'focus_offset', 'shutter', 'shorter'):      # and without the key
    refused(name, data=False)
print('3b. a protected value changed by hand in the file on other data: refused with the sentence of today', flush=True)

# c. what the rules of the lock alone can see
RULE = 'the file is not what the kit derives from its own data (%s): '
r = refused('steps_film')                                                 # the film's number, kept by hand where this data needs more
assert len(r['problems']) == 1 and r['problems'][0].startswith(RULE % 'data_sampling_ok') and 'PART_own2 has 2' in r['problems'][0], r['problems']
assert r['derived']['rules'] == dict(TRUE, data_sampling_ok=False) and len(r['derived']['steps']) == 2
for name, channels in (('unbound', ('cart',)), ('unbound_lens', ('zoom', 'stop'))):
    r = refused(name)                                                     # and what it led is not the data as the file plays: said per component
    assert r['problems'][0].startswith(RULE % 'data_match_ok') and len(r['problems']) > 1, (name, r['problems'])
    assert all(p.startswith('the file: frame ') and any('is not the data of channel %s as the file plays' % c in p for c in channels) for p in r['problems'][1:]), r['problems']
    assert r['derived']['rules'] == dict(TRUE, data_match_ok=False) and r['derived']['off'][1] == [] and r['derived']['writers'] == [[], []], r['derived']
print('3c. steps under the need, a channel no longer bound: refused by the rules of the lock', flush=True)

# d. a way that is not plain is read as the world matrix, and refused as today
for kind in ('constraint', 'driver', 'rigid', 'bone', 'path'):
    r = refused('var_' + kind, ': camera differs')
    assert r['derived']['camera'] == ['world matrix', 'own values'], (kind, r['derived']['camera'])
    r = refused('var_' + kind, ': camera differs', against='film_' + kind)
    assert r['derived']['camera'] == ['world matrix', 'world matrix'] and r['derived']['focus'] == ['own values', 'own values'], (kind, r['derived'])
NOT_PLAIN = 'was read as its world matrix, which the data moves, because its way to the root is not plain ('
r = refused('var_constraint', against='film_constraint', only=(': camera differs', ': exposure differs', '... ', NOT_PLAIN))
assert r['derived']['rules'] == TRUE, r['derived']                        # nothing but the camera's place, which the data moves; and the report says why
assert r['problems'][0].startswith('the file: the place of CAM_S1 ' + NOT_PLAIN + 'RIG_plate has a constraint (Copy Rotation; switched on or not)); hang it on'), r['problems'][:2]
assert r['problems'][1].startswith('the film\'s file: the place of CAM_S1 ' + NOT_PLAIN), r['problems'][:2]
for kind, word in (('driver', 'RIG_plate has a driver (location)'), ('rigid', 'RIG_plate is a rigid body'), ('bone', 'RIG_plate hangs on RIG_skel by a parent of type BONE'),
                   ('path', 'RIG_plate hangs on the path of the curve RIG_rail')):
    r = refused('var_' + kind, 'the file: the place of CAM_S1 ' + NOT_PLAIN + word + ')')
    assert r['derived']['not_plain'] == [['CAM_S1: ' + word], []], r['derived']['not_plain']
r = refused('var_constraint', 'frame 1: camera differs (its place, read as own values on what the data carries in one file and as the world matrix in the other')
r = refused('var_focus_constraint', ': focus differs', only=(': focus differs', NOT_PLAIN))
assert r['derived']['focus'] == ['world matrix', 'own values'] and r['derived']['camera'] == ['own values', 'own values'], r['derived']
assert r['problems'][0].startswith('the file: the place of PART_mark ' + NOT_PLAIN + 'PART_mark has a constraint'), r['problems'][0]
r = compare('var_free', against='film_free')                              # a focus target that no channel reaches: its world matrix, as always
assert r['same'] and r['derived']['focus'] == ['world matrix', 'world matrix'] and r['derived']['camera'] == ['own values', 'own values'], r
# an armature on the way whose bone a channel drives: the armature's own place is not that channel's
r = compare('var_crane', against='film_crane')
assert r['same'] and r['derived']['camera'] == ['own values', 'own values'] and 'jib' in r['derived']['channels'], r
assert r['derived']['hang'] == [['Object "RIG_crane" pose.bones["jib"] (channel jib): it hangs on Object "RIG_crane" (its armature)']] * 2, r['derived']['hang']
r = refused('var_crane_moved', 'frame 1: camera differs', against='film_crane',
            only=(': camera differs', ': exposure differs', '... 25 differences in all', 'is not carried as in the film'))
assert r['derived']['rules'] == TRUE, r['derived']                        # the armature carries the led bone too: said of the bone (4c)
assert r['problems'][0].startswith('frame 1: Object "RIG_crane" pose.bones["jib"] is not carried as in the film\'s: on Object "RIG_cart" it is at (') and r['problems'][0].endswith(
    '; the first on its way whose own place differs: Object "RIG_crane"'), r['problems'][0]
print('3d. a constraint, a driver, a rigid body, a bone parent, a curve path on the way: the world matrix, refused as today', flush=True)

# e. the stated limit: an own number between the two needs
assert built['film_mid']['objects']['PART_mid'] == fast_f and built['var_mid']['objects']['PART_mid'] == 2
r = refused('var_mid', against='film_mid')
BY_RECORD = ': by the records of the two builds the kit wrote %s on the film\'s and %s on this one, whose data needs %s'
assert r['problems'] == [OBJECT % ('PART_mid', True, fast_f, True, 2) + BY_RECORD % (fast_f, 'no number', 1)], r['problems']
print('3e. an own number of steps between the two needs: refused (the film shows the kit\'s number)', flush=True)

# f. without `data`: the report of always; a contract without the block: number for number
assert built['same']['said'] == ['SET_fence'], built['same']['said']     # (the film's file with another thing of the set than the film's: the case is made)
r = compare('same', data=False)
assert r['same'] and r['problems'] == [] and r['frames'] == 12, r
r = compare('same')                                                       # the film's own data on both sides: nothing is held to anything
assert r['same'] and r['derived']['steps'] == [] and r['derived']['camera'] == ['own values', 'own values'], r
r = compare('same', folders=('bare_out', 'bare_out'))
assert r['same'] and r['derived'] == dict(sid='S1', block=False, led=False, rules=None, why=[], pin=None, channels=[], steps=[], camera=['world matrix', 'world matrix'],
                                          focus=['world matrix', 'world matrix'], differences=NONE, record=[None, None], played=[dict(components=0, moments=0, places=0)] * 2,
                                          writers=[[], []], off=[[], []], hang=[[], []], not_plain=[[], []], carried=dict(things=0, moments=0, unread=0, only=[]),
                                          contracts=dict(same=True, channels=0, shots=1, differ=[]), engine=['CYCLES', 'CYCLES'], velocity=[[], []],
                                          animated=[[], []], outside=[[], []], exposed=[LAID, LAID], unplayed=[[], []], layer=['ViewLayer', 'ViewLayer'],
                                          weighed=[[], []], grid=r['derived']['grid'], read=[None, None], clock=r['derived']['clock']), r['derived']
assert r['how'] == ['the camera alone, checked against the whole scene at 6 frames'] * 2, r['how']       # nothing is led: read as without data
r = refused('var', OBJECT % ('PART_blade', True, 1, True, fast_v), ': camera differs', folders=('bare_out', 'bare_out'))
assert r['derived']['block'] is False and r['derived']['steps'] == [] and r['derived']['differences'] == dict(objects=3, values=VALUES, led=0), r['derived']
refused('var', 'could not be compared', folders=('var.rec', 'nothing_there'))
r = refused('offset', data=False)                                         # and a frame that differs is said as always: the two values, cut at 160 letters
said = next(p for p in r['problems'] if p.startswith('frame 1: camera differs'))
assert said.startswith('frame 1: camera differs ([[[') and ' against [[[' in said and len(said) < 360, said
print('3f. without `data` the report of always; a contract without the block: number for number', flush=True)

# g. the motion steps go by the record of the kit's own writing
assert BUILT[work]['film_eq']['objects']['PART_eq'] == 3 == BUILT[work]['var_eq']['objects']['PART_eq'] and 'PART_eq' not in BUILT[work]['film_eq']['raised']['dip']
r = compare('var_eq', against='film_eq')                                  # the honest twin: the author's 3 in both files, the kit raised it in neither
assert r['same'] and 'PART_eq' not in [e['object'] for e in r['derived']['steps']], r
r = refused('var_eq_lowered', against='film_eq')                          # lowered by hand to what this data needs: the kit wrote neither number
assert r['problems'] == [OBJECT % ('PART_eq', True, 3, True, 1)] and r['derived']['rules'] == TRUE, r['problems']
r = refused('hang_on')                                                    # hung by hand on the carrier, with the steps its data needs: the kit did not write them
assert r['problems'] == [OBJECT % ('SET_wall', True, 2, True, 3)] and r['derived']['rules'] == TRUE, r['problems']
r = refused('steps_dip_film')                                             # the film's number by hand, where the kit wrote it for the film's data and none here
assert r['problems'] == [OBJECT % ('PART_dip', True, fast_f, True, fast_f) + BY_RECORD % (fast_f, 'no number', 1)] and r['derived']['rules'] == TRUE, r['problems']
assert r['derived']['differences'] == dict(objects=1, values=0, led=0)
NO_RECORD = 'the record of the kit\'s own writing (preview/build_report.json, the shot\'s data) is not beside it'
r = refused('var', 'the file: ' + NO_RECORD, 'the film\'s file: ' + NO_RECORD, OBJECT % ('PART_blade', True, 1, True, fast_v), OBJECT % ('PART_dip', True, fast_f, True, 1),
            OBJECT % ('PART_own2', True, 2, True, fast_v), folders=('var_out', 'film_out'))      # the folders of the data alone: no record of a build
assert r['derived']['record'] == [False, False] and r['derived']['steps'] == [] and r['derived']['differences'] == dict(objects=3, values=0, led=2), r['derived']
assert compare('var', folders=('twice.rec', 'film.rec'))['same']          # two channels raised one object, to 2 and then to 3: the kit's number is the highest
r = refused('var', 'the film\'s file: ' + NO_RECORD, folders=('var.rec', 'film_out'))
assert r['derived']['record'] == [True, False] and not any(p.startswith('the file: ') for p in r['problems']), r['problems']
r = refused('var', OBJECT % ('PART_blade', True, 1, True, fast_v), folders=('swapped.rec', 'film.rec'))      # a record that says 3 beside data that needs 1:
assert r['problems'][0].startswith('the file is not what the kit derives from its own data ('), r['problems']       # the number is not what this data needs
# the film's file with a number that is not the one its record says the kit wrote: the author's (or somebody's), and the standard as always
assert refused('var', against='film_dip_high')['problems'] == [OBJECT % ('PART_dip', True, 5, True, 1)]
# the kit raised it for this data, but the film's own number is not lower: the kit raises only what is lower
assert refused('var', against='film_blade_high')['problems'] == [OBJECT % ('PART_blade', True, 5, True, fast_v) + BY_RECORD % ('no number', fast_v, fast_v)]
# the film's own data built again, beside a record that says the kit wrote nothing: the 3 is then somebody's, and the film's 3 was the kit's
assert refused('same', folders=('norise.rec', 'film.rec'))['problems'] == [OBJECT % ('PART_dip', True, fast_f, True, fast_f) + BY_RECORD % (fast_f, 'no number', fast_f)]
r = refused('same', 'the file: ' + NO_RECORD, folders=('unled.rec', 'film.rec'))        # a record whose shot is not led by data is no record of this file
assert r['derived']['record'] == [False, True], r['derived']['record']
# the blur of a thing the kit had raised, switched off by hand in both files: nothing needs steps there, and the number left is not the kit's for this data
r = refused('var_blur_hand', 'object PART_dip takes part in the motion blur otherwise ([False, True, %d] against [False, True, 1])' % fast_f + BY_RECORD % (fast_f, 'no number', 'none'),
            against='film_blur_hand')
print('3g. the steps by the record of the kit\'s own writing: an equal number proves nothing', flush=True)

# h. a component a channel leads has one writer
X = BUILT[work_x]
r = compare('var', work=work_x)
d = r['derived']
ALL = 48 * 17                                                             # 48 frames, each at its own time and at the 16 other moments of its exposure
assert r['same'] and r['frames'] == 48 and d['rules'] == TRUE and d['played'] == [dict(components=26, moments=ALL, places=4)] * 2, (r['problems'], d['played'])
assert d['carried'] == dict(things=4, moments=ALL, unread=0, only=[]), d['carried']
assert d['writers'] == [[], []] and d['off'] == [[], []] and d['hang'] == [[], []] and d['record'] == [True, True], d
SECOND, LED = '%s has a second writer beside channel %s: %s', ('has a second writer', 'is not the data of channel', '... ')
CAM, SCENE = 'Object "CAM_S1"', 'Scene "Scene"'
for name, component, channel, writer in (
        ('x_curve_lens_object', 'Camera "CAM_S1" lens', 'zoom', 'a curve in the animation of %s (data.lens)' % CAM),
        ('x_curve_lens_scene', 'Camera "CAM_S1" lens', 'zoom', 'a curve in the animation of %s (camera.data.lens)' % SCENE),
        ('x_driver_lens_scene', 'Camera "CAM_S1" lens', 'zoom', 'a driver in the animation of %s (camera.data.lens)' % SCENE),
        ('x_curve_cart_scene', 'Object "RIG_cart" location[0]', 'cart', 'a curve in the animation of %s (camera.parent.parent.parent.location[0])' % SCENE),
        ('x_curve_cart_arm', 'Object "RIG_cart" location[0]', 'cart', 'a curve in the animation of Object "RIG_arm" (parent.location[0])'),
        ('x_curve_cart_wall', 'Object "RIG_cart" location[0]', 'cart', 'a curve in the animation of Object "SET_wall" (parent.location[0])'),
        ('x_driver_cart_scene', 'Object "RIG_cart" location[0]', 'cart', 'a driver in the animation of %s (camera.parent.parent.parent.location[0])' % SCENE),
        ('x_curve_mark_scene', 'Object "RIG_mark" location[2]', 'mark', 'a curve in the animation of %s (camera.data.dof.focus_object.parent.location[2])' % SCENE),
        ('x_curve_stop_object', 'Camera "CAM_S1" dof aperture_fstop', 'stop', 'a curve in the animation of %s (data.dof.aperture_fstop)' % CAM),
        ('x_same_numbers', 'Camera "CAM_S1" lens', 'zoom', 'a curve in the animation of %s (camera.data.lens)' % SCENE),
        ('x_nla', 'Camera "CAM_S1" lens', 'zoom', 'a curve in an NLA strip of %s (camera.data.lens)' % SCENE),
        ('x_via_constraint', 'Object "RIG_cart" location[0]', 'cart', 'a curve in the animation of Object "SET_wall" (constraints["reach"].target.location[0])'),
        ('x_via_modifier', 'Object "RIG_cart" location[0]', 'cart', 'a curve in the animation of Object "SET_wall" (modifiers["reach"].object.location[0])'),
        ('x_via_custom', 'Object "RIG_cart" location[0]', 'cart', 'a curve in the animation of Object "SET_wall" (["reach"].location[0])'),
        ('x_alias', 'Object "RIG_cart" location[0]', 'cart', 'a curve in the animation of Object "RIG_cart" (["me"].location[0])')):
    text = SECOND % (component, channel, writer)
    r = refused(name, 'the file: ' + text, work=work_x, only=LED)         # by name, whatever the file plays in this load (two writers race)
    assert r['derived']['writers'] == [[text], []] and r['derived']['differences']['led'] >= 1, (name, r['derived']['writers'])
assert X['x_via_nodes']['said'] == dict(inside=True, listed=False), X['x_via_nodes']['said']       # a datablock inside another one, not in the file's own lists
r = refused('x_via_nodes', 'the file: ' + SECOND % ('Object "RIG_cart" location[0]', 'cart', 'a curve in the animation of ShaderNodeTree "'),
            '(nodes["reach"].object.location[0])', work=work_x, only=LED)
assert len(r['derived']['writers'][0]) == 1, r['derived']['writers']
assert X['x_twin']['said'] == dict(twins=2), X['x_twin']['said']         # two curves of one datablock under one path: one is the binding, the other is not
r = refused('x_twin', work=work_x)
assert r['problems'] == ['the file: ' + SECOND % ('Object "RIG_cart" location[0]', 'cart', 'a curve in the animation of Object "RIG_cart" (location[0])')], r['problems']
for name, text in (                                                       # the only writer of a led component, and not the binding: named all the same
        ('x_alias_alone', SECOND % ('Object "RIG_cart" location[0]', 'cart', 'a curve in the animation of Object "RIG_cart" (["me"].location[0])')),
        ('x_driver_alone', SECOND % ('Camera "CAM_S1" lens', 'zoom', 'a driver in the animation of Camera "CAM_S1" (lens)'))):
    r = refused(name, 'the file: ' + text, work=work_x)
    assert r['derived']['writers'] == [[text], []], (name, r['derived']['writers'])
r = refused('x_same_numbers', work=work_x)                                # the same numbers written twice: nothing plays otherwise, and it is refused
assert r['problems'] == ['the file: ' + SECOND % ('Camera "CAM_S1" lens', 'zoom', 'a curve in the animation of %s (camera.data.lens)' % SCENE)], r['problems']
assert r['derived']['rules'] == TRUE and r['derived']['off'] == [[], []]
r = refused('var', 'the film\'s file: ' + SECOND % ('Camera "CAM_S1" lens', 'zoom', 'a curve in the animation of %s (camera.data.lens)' % SCENE), against='film_x', work=work_x)
assert r['derived']['writers'][0] == [] and len(r['problems']) == 1, r['problems']       # in the film's file: nothing can be held to it
# a value on the camera's way that no channel leads: keyed in its own datablock it is the author's, and compared with the film's as always;
# written from another datablock (beside its own curve, or alone; the same numbers as the film's or not) it is refused by name, in either file
FOREIGN = 'is written from another datablock than its own'
TWICE = 'Object "RIG_arm" location[2] %s: a curve in the animation of %s (camera.parent.parent.location[2])' % (FOREIGN, SCENE)
assert X['var_keyed']['before'] == X['film_keyed']['before'] == dict(curves=['location[2]'], drivers=[]), X['var_keyed']['before']       # (the case is made)
assert compare('var_keyed', against='film_keyed', work=work_x)['same']
r = refused('x_unbound_twice', 'the file: ' + TWICE, against='film_keyed', work=work_x, only=(FOREIGN, ': camera differs', ': exposure differs', '... '))
assert r['derived']['writers'] == [[TWICE], []], r['derived']['writers']
r = refused('x_unbound_once', 'the file: ' + TWICE, work=work_x, only=(FOREIGN, ': camera differs', ': exposure differs', '... '))
assert r['derived']['writers'] == [[TWICE], []], r['derived']['writers']
r = refused('var', 'the film\'s file: ' + TWICE, against='film_once', work=work_x)
assert r['problems'] == ['the film\'s file: ' + TWICE] and r['derived']['writers'] == [[], [TWICE]], r['problems']
r = refused('x_led_scale', work=work_x)                                   # another value of a thing the data leads, off the camera's way
assert r['problems'] == ['the file: Object "RIG_spin" scale[2] %s: a curve in the animation of %s (["spin"].scale[2])' % (FOREIGN, SCENE)], r['problems']
r = refused('x_led_size', work=work_x)                                    # and changed by hand: its own values that no channel leads are the film's (4c)
assert len(r['problems']) == 1 and r['problems'][0].startswith(OWN % ('1', 'Object "RIG_spin"', 'scale [2]: 1.0 against 1.00')), r['problems']
r = refused('x_led_delta', OWN % ('1', 'Object "RIG_spin"', 'delta location [2]: 0.0 against 0.001'), work=work_x)       # (a delta the lock refuses too)
assert len(r['problems']) == 2 and r['problems'][0].startswith(RULE % 'data_match_ok') and 'its delta location offsets the data' in r['problems'][0], r['problems']
for name, word in (('x_constraint', 'Object "RIG_spin" (channel spin): a constraint on Object "RIG_spin" (constraints["Copy Rotation"])'),
                   ('x_rigid', 'Object "RIG_dip" (channel dip): a rigid body on Object "RIG_dip" (rigid_body)')):
    r = refused(name, 'the file: ' + word, work=work_x)                   # on a thing whose place a channel leads, off the camera's way too
    assert word in r['derived']['writers'][0], (name, r['derived']['writers'])
assert refused('x_constraint', work=work_x)['problems'] == ['the file: Object "RIG_spin" (channel spin): a constraint on Object "RIG_spin" (constraints["Copy Rotation"])']
assert compare('var_crane', against='film_crane', work=work_x)['same']    # a led bone with a bone below it
IK = 'the file: Object "RIG_crane" pose.bones["jib"] (channel jib): a constraint on Object "RIG_crane" (pose.bones["tip"].constraints["IK"])'
assert refused('x_ik', against='film_crane', work=work_x)['problems'] == [IK]       # an IK chain solved from the bone below reaches the led bone
assert compare('x_ik_short', against='film_crane', work=work_x)['same']   # a chain of one bone does not
CANNOT = 'the file: it cannot be told what %s writes (%s): %s'
assert X['x_python']['said'] == dict(simple=False) and X['x_simple']['said'] == dict(simple=True)
r = refused('x_python', work=work_x)
assert r['problems'] == [CANNOT % ('a driver in the animation of Object "RIG_spin"', 'pass_index', 'its expression runs Python')], r['problems']
assert compare('x_simple', work=work_x)['same']                           # a driver that needs no Python, on a value no channel leads: nothing
r = refused('x_dead_near', work=work_x)
assert r['problems'] == [CANNOT % ('a curve in the animation of Object "RIG_spin"', 'nothing.here[0]', 'its path cannot be followed')], r['problems']
r = refused('x_dead_into', work=work_x)
assert r['problems'] == [CANNOT % ('a curve in the animation of %s' % SCENE, 'camera.data.nothing[0]', 'its path cannot be followed')], r['problems']
assert X['x_dead_far']['said'] == dict(curves=['hide_render[0]', 'nothing.here[0]'], drivers=[]), X['x_dead_far']['said']      # (the case is made)
assert compare('x_dead_far', work=work_x)['same']                         # a dead path in a datablock that owns nothing led, leading into none: nothing
r = refused('x_driver_own', work=work_x)                                  # a driver on a led value in its own datablock: the lock says it, and so does the search
assert SECOND % ('Camera "CAM_S1" lens', 'zoom', 'a driver in the animation of Camera "CAM_S1" (lens)') in r['derived']['writers'][0], r['derived']['writers']
assert X['var_both']['before'] == X['film_both']['before'] == dict(curves=['shift_x[0]'], drivers=['shift_x[0]']), X['var_both']['before']        # (made)
assert compare('var_both', against='film_both', work=work_x)['same']      # a curve and a driver of ONE datablock on a value no channel leads: Blender's own order
print('3h. a second writer of what a channel leads, from any datablock and by any pointer: refused by name', flush=True)

# j. what carries a led thing stands as in the film's (rule 4c)
r = compare('var_base', against='film_base', work=work_x)                 # a led thing on a parent that no data leads and that stands as in the film: listed
HANG = 'Object "RIG_spin" (channel spin): it hangs on Object "%s" (parent_type OBJECT)'
assert r['same'] and r['derived']['hang'] == [[HANG % 'RIG_base'], [HANG % 'RIG_base']] and r['derived']['writers'] == [[], []], r['derived']
assert compare('var_base_moves', against='film_base_moves', work=work_x)['same']       # a parent that the author moves, in both files alike
r = compare('x_parent_alias', against='film_base', work=work_x)           # another object in the parent's place that stands as the film's: by what it does
assert r['same'] and r['derived']['hang'] == [[HANG % 'RIG_base2'], [HANG % 'RIG_base']], r['derived']['hang']
r = refused('x_parent_foreign', against='film_base', work=work_x)          # the parent that no data leads, written from another datablock (the number it has)
assert r['problems'] == ['the file: Object "RIG_base" location[1] %s: a curve in the animation of Object "SET_wall" (["base"].location[1])' % FOREIGN], r['problems']
CARRY = 'frame %s: Object "RIG_spin" is not carried as in the film\'s: in the world it is at (%s) in the file, and would be at (2, 0, 1) if what carries it stood as in the film\'s (x of its place: 2 against 2.0'
BASE = '; the first on its way whose own place differs: Object "RIG_base"'
for name in ('x_parent_curve', 'x_parent_constraint', 'x_parent_driver'):      # moved by a curve of its own, by a constraint, by a driver: at frame 33 alone
    r = refused(name, CARRY % ('33', '2.05, 0, 1'), against='film_base', work=work_x)
    assert len(r['problems']) == 1 and r['problems'][0].endswith(BASE) and '; at 7 of %d moments read)' % ALL in r['problems'][0], (name, r['problems'])       # (back within a tenth of a frame)
    assert r['derived']['rules'] == TRUE and r['derived']['off'] == [[], []] and r['derived']['differences'] == dict(objects=0, values=0, led=1), (name, r['derived'])
r = refused('x_parent_small', 'frame 33: Object "RIG_spin" is not carried as in the film\'s', against='film_base', work=work_x)
assert len(r['problems']) == 1 and ', 3.' in r['problems'][0] and ' times what is allowed; at 5 of %d moments read)' % ALL in r['problems'][0], r['problems']       # 25 micrometres
assert compare('x_parent_within', against='film_base', work=work_x)['same']       # 2 micrometres: within the kit's tolerance for a place 2 m out
r = refused('x_parent_swap', CARRY % ('1.03125', '2.00031, 0, 1'), against='film_base', work=work_x)       # another parent, in the film's place up to frame 1 only
assert len(r['problems']) == 1 and '; at %d of %d moments read); it hangs on Object "RIG_base2" in the file and on Object "RIG_base" in the film\'s; nothing on its way' % (
    ALL - 9, ALL) in r['problems'][0], r['problems']
r = refused('x_under', 'Object "RIG_spin" hangs under Object "RIG_dip" in the file and under nothing that data leads in the film\'s: other data carries it', work=work_x)
print('3j. what carries a led thing: as in the film it passes and is listed, moved by a curve, a constraint, a driver or swapped it is refused', flush=True)

# i. and it is the data as the file plays, at every frame and at every moment of an exposure
for name, frame, n in (('var_clamp', '33', 7), ('var_clampsub', '33.25', 1)):       # (under 1 mm for a ninth of a frame around frame 33; at one moment alone)
    r = refused(name, 'the file: frame %s: Camera "CAM_S1" lens is not the data of channel zoom as the file plays: 1 in the file, -' % frame, work=work_x)
    assert len(r['problems']) == 1 and '(at %d of %d moments read)' % (n, ALL) in r['problems'][0], r['problems']
    assert r['derived']['rules'] == TRUE and r['derived']['writers'] == [[], []] and r['derived']['off'][1] == [] and r['derived']['differences'] == dict(objects=0, values=0, led=1), r['derived']
r = refused('var_clampsmall', 'the file: frame 33: Camera "CAM_S1" lens is not the data of channel zoom as the file plays: 1 in the file, 0.98', work=work_x)
assert len(r['problems']) == 1 and ', 3.' in r['problems'][0] and ' times what is allowed (at 1 of %d moments read)' % ALL in r['problems'][0], r['problems']
# just outside what is allowed (1.1 times) is refused, just inside (0.9 times) passes: the measure is the kit's own tolerance, and not twice it
r = refused('var_clampover', 'the file: frame 33: Camera "CAM_S1" lens is not the data of channel zoom as the file plays: 1 in the file, 0.99', work=work_x)
assert len(r['problems']) == 1 and 1.05 < float(r['problems'][0].split(' in the data, ')[1].split(' times what is allowed')[0]) < 1.15, r['problems']
assert compare('var_clampunder', work=work_x)['same']
assert compare('var_clampin', work=work_x)['same']                        # 2 thousandths of a millimetre under: inside the kit's tolerance for this channel
r = refused('var', 'the film\'s file: frame 33: Camera "CAM_S1" lens is not the data of channel zoom as the file plays: 1 in the file, -', against='var_clamp', work=work_x)
assert len(r['problems']) == 1 and r['derived']['off'][0] == [] and len(r['derived']['off'][1]) == 1, r['problems']       # and the film's file is held to it too
r = refused('x_longer', 'frame range or rate: [1, 48, 24.0] against [1, 52, 24.0]', 'read at other frames', work=work_x)       # a shot made longer by hand:
off = r['derived']['off'][0]                                              # past the data's end no led component can be held to it, and the first such moment is named
assert len(off) == 26 and all(float(p[6:p.index(':')]) <= 50.03125 for p in off), off[:3]    # (frame 50.03125 is the first moment past the data's last step)
assert any(p.startswith('frame 50.03125: ') and ' in the file, and the data does not reach this moment (at ' in p for p in off), off[:3]
print('3i. data the file cannot hold at one frame or one moment of an exposure: refused with the frame and the two values', flush=True)

# k. the search for a writer: a strip inside a strip, the camera's own data, the way of the thing the focus follows
assert X['x_meta']['said'] == dict(kinds=['META', 'META', 'CLIP'], action=[False, True]), X['x_meta']['said']
META = SECOND % ('Camera "CAM_S1" lens', 'zoom', 'a curve in an NLA strip of %s (camera.data.lens)' % SCENE)
r = refused('x_meta', 'the file: ' + META, work=work_x, only=LED)
assert r['problems'][0] == 'the file: ' + META and r['derived']['writers'] == [[META], []], r['problems']
r = compare('var_plain', against='film_plain', work=work_x)               # no channel on the camera's data: the lens and the depth of field are the author's
assert r['same'] and r['derived']['channels'] == ['cart', 'dip', 'mark', 'spin'] and r['derived']['played'][0]['components'] == 24, r['derived']
for name, text in (('x_cam_shift', 'Camera "CAM_S1" shift_x %s: a curve in the animation of %s (camera.data.shift_x)' % (FOREIGN, SCENE)),
                   ('x_dof_ratio', 'Camera "CAM_S1" dof aperture_ratio %s: a curve in the animation of %s (data.dof.aperture_ratio)' % (FOREIGN, CAM))):
    r = refused(name, against='film_plain', work=work_x)                  # a value of the camera's data that no channel leads, written from another datablock
    assert r['problems'] == ['the file: ' + text] and r['derived']['writers'] == [[text], []], (name, r['problems'])
r = refused('x_focus_way', work=work_x)                                   # and a value of the thing the focus follows (it is not led itself, its carrier is)
assert r['problems'] == ['the file: Object "PART_mark" location[0] %s: a curve in the animation of %s (camera.data.dof.focus_object.location[0])' % (FOREIGN, SCENE)], r['problems']
print('3k. a writer in a strip inside a strip, a foreign writer of the camera\'s data and of the focus target: refused by name', flush=True)

# l. between the camera's moments: what the data leads and what carries it are read at every moment at which anything of the two files is rendered
r = refused('x_sub_carrier', CARRY % ('9.78125', '2.0125, 0, 1'), against='film_base', work=work_x)       # the carrier that no data leads, 5 cm off an eighth of a
assert len(r['problems']) == 1 and r['problems'][0].endswith(BASE) and '; at %d of %d moments read)' % (30 * 14, ALL) in r['problems'][0], r['problems']       # frame away
assert r['derived']['rules'] == TRUE and r['derived']['writers'] == [[], []] and r['derived']['off'] == [[], []], r['derived']
r = refused('x_sub_scale', work=work_x)                                   # the led carrier's own size, in its own action
assert len(r['problems']) == 1 and r['problems'][0].startswith(OWN % ('9.78125', 'Object "RIG_spin"', 'scale [2]: 1.0 against 1.0125')), r['problems']
r = refused('x_led_size_later', work=work_x)                              # its own size at a later moment only (it is as the film's at frame 1)
assert len(r['problems']) == 1 and r['problems'][0].startswith(OWN % ('32.03125', 'Object "RIG_spin"', 'scale [2]: 1.0 against 1.00003')), r['problems']
NOT_DATA = ': Object "RIG_spin" location[0] is not the data of channel spin as the file plays'
for name in ('x_influence_sub', 'x_influence_whole'):                     # the influence of the action that carries the data, keyed in that action: no second
    assert X[name]['said']['off'] > 0.1, X[name]['said']                  # writer, and the led values are not the data where the influence is not 1
    r = refused(name, NOT_DATA, work=work_x)
    assert r['derived']['writers'] == [[], []] and r['derived']['off'][1] == [] and r['derived']['differences']['led'] >= 1, (name, r['derived'])
    first = float(next(q for q in r['derived']['off'][0] if NOT_DATA in q)[6:].split(':')[0])
    assert (9.75 < first < 10.0 and first != 9.75) if name == 'x_influence_sub' else 32.0 < first <= 33.0, (name, first)       # between the camera's moments
r = compare('var_seen', against='film_seen', work=work_x)                 # the same carrier with a thing on it that the camera sees
assert r['same'] and r['derived']['grid']['steps'] == [4, 4] and r['derived']['grid']['moments'] == 16, r
r = refused('x_seen_sub', CARRY % ('9.78125', '2.0125, 0, 1'), against='film_seen', work=work_x)
assert len(r['problems']) == 1 and r['problems'][0].endswith(BASE), r['problems']
# the stated limit: what a file does between two moments of the largest motion steps of the two files is not read. (Nothing is rendered there
# either: the three files are rendered by the branch's own tool, on the installed Blender, and the last renders as the honest one.)
assert compare('x_seen_fine', against='film_seen', work=work_x)['same']
# the moments are those of the largest steps of EITHER file: a film's file that alone has a thing with 5 steps, and whose carrier is off at
# that thing's moments only (halfway between two of the 17 moments of the variant's own largest steps), is not the film of the right variant
r = refused('var_seen', 'frame 9.765625: Object "RIG_spin" is not carried as in the film\'s', against='film_seen_fine', work=work_x)
assert len(r['problems']) == 1 and r['derived']['grid']['steps'] == [4, 5] and r['derived']['grid']['moments'] == 32, (r['problems'], r['derived']['grid'])
print('3l. off between the camera\'s moments (a carrier, a led thing\'s own size, the influence of the action): refused with the moment', flush=True)

# m. right files read at many moments: 7 motion steps on one thing (the camera has 1), the most steps on a thing hidden from the render, a
# thing of more steps that the variant alone has, and one that the film alone has
for name, against, steps, above in (('var_seven', 'film_seven', [7, 7], [5, 5]), ('var_hidden', 'film_hidden', [6, 6], [5, 5]), ('var_extra', 'film', [5, 4], [5, 4]),
                                    ('var', 'film_extra', [4, 5], [4, 5])):
    r = compare(name, against=against)
    g = r['derived']['grid']
    assert r['same'] and r['problems'] == [] and g['steps'] == steps and g['camera'] == [1, 1] and g['above'] == above and g['moments'] == 2 ** max(steps), (name, r['problems'], g)
    assert r['derived']['played'] == [dict(components=26, moments=12 * (1 + 2 ** max(steps)), places=4)] * 2 and r['exposure'] == 2, r['derived']['played']
    assert r['derived']['carried'] == dict(things=4, moments=12 * (1 + 2 ** max(steps)), unread=0, only=[]), r['derived']['carried']
print('3m. right files with 7 steps on a thing, with the most steps on a hidden thing, with more steps in one file alone: the same shot', flush=True)

# n. the two contracts lay the data on the file the same way, or nothing is compared (at a smaller size too)
ONLY_CON = CONTRACT + 'channel dip is declared by %s contract only ({"bone": null, "index": null, "kind": "pose", "path": null, "to": "RIG_dip"}): the two files are not led by the same channels'
r = refused('x_nodip')                                                    # the variant's contract does not declare a channel of the film's
assert r['problems'] == [ONLY_CON % 'the film\'s'] and r['derived'] == dict(sid='S1', contracts=dict(same=False, channels=7, shots=1, differ=[(ONLY_CON % 'the film\'s')[len(CONTRACT):]])), r
r = refused('var', against='film_nodip')                                  # the film's contract does not declare a channel of the variant's
assert r['problems'] == [ONLY_CON % 'the file\'s'] and r['derived']['contracts']['channels'] == 6, r
r = refused('x_to')                                                       # the same channel, bound to another thing
assert r['problems'] == [CONTRACT + 'channel dip is bound otherwise in the two contracts: `to` is "RIG_dip2" in the file\'s contract and "RIG_dip" in the film\'s'], r['problems']


def beside(name, change, base='var'):
    """A record like BASE.rec with its contract changed: the folder a comparison is given for the variant."""
    d = work / (name + '.rec')
    d.mkdir()
    for f in (work / (base + '.rec')).iterdir():
        if f.name != 'contracts.json':
            (d / f.name).symlink_to(f)
    c = json.loads((work / (base + '.rec') / 'contracts.json').read_text())
    change(c)
    (d / 'contracts.json').write_text(json.dumps(c))
    return name + '.rec'


def channel(name, **more):
    def change(c):
        c['data']['channels'] = [dict(x, **more) if x['name'] == name else x for x in c['data']['channels']]
    return change


OTHER = CONTRACT + 'channel %s is bound otherwise in the two contracts: `%s` is %s in the file\'s contract and %s in the film\'s'
BLOCK = CONTRACT + 'data.%s is %s in the file\'s contract and %s in the film\'s'
for tag, change, text in (
        ('index', channel('zoom', index=0), OTHER % ('zoom', 'index', '0', 'null')),
        ('path', channel('stop', path='data.dof.focus_distance'), OTHER % ('stop', 'path', '"data.dof.focus_distance"', '"data.dof.aperture_fstop"')),
        ('bone', channel('cart', bone='b'), OTHER % ('cart', 'bone', '"b"', 'null')),
        ('kind', channel('level', kind='value'), OTHER % ('level', 'kind', '"value"', '"free"')),
        ('rate', lambda c: c['data'].update(rate=192.0), BLOCK % ('rate', '192.0', '384.0')),
        ('handle', lambda c: c['data'].update(handle=2), BLOCK % ('handle', '2', '0')),
        ('noise', lambda c: c['data'].update(no_noise='bound'), BLOCK % ('no_noise', '"bound"', 'true')),
        ('rides', lambda c: c['data'].update(rides=[]), BLOCK % ('rides', '[]', '[{"object": "CAM_S1", "on": "cart"}]')),
        ('program', lambda c: c['data'].update(program='sim2.py'), BLOCK % ('program', '"sim2.py"', '"simulate.py"')),
        ('twice', lambda c: c['data']['channels'].append(dict(c['data']['channels'][0])), CONTRACT + 'channel cart is declared 2 times in the file\'s contract and 1 times in the film\'s'),
        ('frames', lambda c: c['shots'][0].update(frames=13), CONTRACT + 'the shots of the two contracts (their names, their frames, which of them the data leads) differ: '
         '[["S1", 13, null]] in the file\'s contract and [["S1", 12, null]] in the film\'s'),
        ('unled', lambda c: c['shots'][0].update(data=False), CONTRACT + 'the shots of the two contracts (their names, their frames, which of them the data leads) differ: '
         '[["S1", 12, false]] in the file\'s contract and [["S1", 12, null]] in the film\'s'),
        ('block', lambda c: c.pop('data'), CONTRACT + 'the block `data` is in the film\'s contract only')):
    r = refused('var', folders=(beside('con_' + tag, change), 'film.rec'))
    assert r['problems'][0] == text and (len(r['problems']) == 1 or tag == 'block') and 'frames' not in r, (tag, r['problems'])
r = refused('var', folders=('var.rec', beside('con_film_index', channel('zoom', index=0), 'film')))       # and the film's contract the other one
assert r['problems'] == [OTHER % ('zoom', 'index', 'null', '0')], r['problems']


def words(c):
    c['data'].update(what='the same rig, said otherwise', events=['a tick', 'a tock'])
    c['data']['channels'] = [dict(x, what='said otherwise') for x in c['data']['channels']]


assert compare('var', folders=(beside('con_words', words), 'film.rec'))['same']       # what is text for people may differ
# a smaller variant: the comparison itself holds the two contracts against each other, whatever size is asked for
for name in ('var', 'x_nodip'):
    shutil.copy(work / (name + '.blend'), work / (name + '_small.blend'))
    (work / (name + '_small.rec')).symlink_to(work / (name + '.rec'))
r = compare('var_small', resize=[64, 36])
assert r['same'] and r['resized'] == [64, 36] and r['was'] == [1920, 1080] and r['derived']['contracts']['same'] is True, r
was = hashlib.sha256((work / 'x_nodip_small.blend').read_bytes()).hexdigest()
r = refused('x_nodip_small', resize=[64, 36])
assert r['problems'] == [ONLY_CON % 'the film\'s'] and 'resized' not in r and hashlib.sha256((work / 'x_nodip_small.blend').read_bytes()).hexdigest() == was, r
# the same contracts, and a thing with a led place that one file alone has: refused by name, in either direction
ONE = 'Object "RIG_dip" has a place that data leads in %s only: in the other file no channel leads it, and nothing holds it to anything there'
r = refused('x_gone', ONE % 'the film\'s file')
assert r['derived']['carried']['only'] == ['Object "RIG_dip"'] and r['derived']['contracts']['same'] is True and r['derived']['rules']['data_match_ok'] is False, r['derived']
r = refused('var', ONE % 'the file', against='film_gone')
assert r['derived']['carried']['only'] == ['Object "RIG_dip"'] and r['derived']['rules'] == TRUE and r['derived']['differences']['led'] >= 1, r['derived']
print('3n. the two contracts: a channel only one declares (either way), a channel bound otherwise, the block\'s own keys, the shots; a led thing in one file only', flush=True)

# o. another renderer: the moments it reads a thing at are not known to the kit, and what cannot be told is never a pass
ENGINE = '%s: it is rendered by BLENDER_WORKBENCH, not by Cycles: at which moments within a frame that renderer reads what the data leads is not known to the kit'
r = refused('x_engine', ENGINE % 'the file')
assert r['derived']['engine'] == ['BLENDER_WORKBENCH', 'CYCLES'] and r['derived']['differences']['led'] >= 1, r['derived']
r = refused('var', ENGINE % 'the film\'s file', against='film_engine')
assert r['derived']['engine'] == ['CYCLES', 'BLENDER_WORKBENCH'] and not any(q.startswith('the file: ') for q in r['problems']), r['problems']
r = refused('same_engine', ENGINE % 'the file')                           # the film's own data in both files
assert r['problems'] == [ENGINE % 'the file' + ', so it cannot be told whether the file plays its data wherever it is rendered'], r['problems']
assert compare('same_engine', data=False)['same']                         # without `data` nothing of this is read: the report of always
assert compare('same_engine', folders=('bare_out', 'bare_out'))['same']   # and in a scene whose contract has no block nothing is led
print('3o. a file that another renderer renders: cannot be told, refused by the renderer\'s name; nothing changes without `data`', flush=True)

# p. what Cycles blurs along a velocity is named in the record, for each file, as a RENDER is handed the file at every frame that is compared
assert {k: v for k, v in built['var_velocity']['before'].items() if k != 'abc'} == dict(tank=True, nodes=True, more=True, fogv=True, off=[False, 6],
                                                                                        fogs=['velocity', 'vel2', 'density', 'velocity']), built['var_velocity']['before']
ATTR, MADE, EVERY = ' with an attribute named velocity (POINT, FLOAT_VECTOR)', ' on what it makes or instances', ', at every frame that is compared'
VELOCITY = sorted(['Object "PART_cache": a cache of a file (modifier cache)', 'Object "PART_tank": a fluid domain (modifier tank)',
                   'Object "PART_vel": Mesh' + ATTR + EVERY,                                      # the thing's own data
                   'Object "PART_vel_off": Mesh' + ATTR + ' (its own motion blur switched off)' + EVERY,       # ... named with what its switch says
                   'Object "PART_nodes": Mesh' + ATTR + EVERY,                                    # stored by a node tree on the mesh
                   'Object "PART_points": PointCloud' + ATTR + MADE + EVERY,                      # ... on points that the tree makes: another kind of data
                   'Object "PART_late": PointCloud' + ATTR + MADE + ', at frames 5 to 12',        # ... from frame 5 on only: the frames are said
                   'Object "PART_render": PointCloud' + ATTR + MADE + EVERY,                      # ... by a modifier that is on in a render only
                   'Object "PART_isview": PointCloud' + ATTR + MADE + EVERY,                      # ... by a tree that asks whether it is the view
                   'Object "PART_inst": Mesh' + ATTR + MADE + ' (Object "PART_inner")' + EVERY,   # in a collection that an empty instances
                   'Object "PART_unseen": Mesh' + ATTR + EVERY,                                   # a thing the view does not show
                   'Object "PART_hair": Curves' + ATTR + EVERY,                                   # curves
                   'Object "PART_fogv": Volume with the grid velocity (its own motion blur switched off)' + EVERY,      # a volume: the grid by its name,
                   'Object "PART_fogl": Volume with the grid vel' + EVERY,                        # ... the grid that the volume's own setting names,
                   'Object "PART_foga": Volume with the grid velocity' + EVERY,                   # ... the grid by its name, whatever was set by hand,
                   'Object "PART_fogx": Volume with the grids velocity_x, velocity_y, velocity_z' + EVERY,       # ... three grids of one number each, by
                   'Object "PART_fogw": Volume with the grids vx, vy, vz' + EVERY,                # their names or as Blender finds them (v + x, y, z),
                   'Object "PART_fogz": Volume with the grids velocity_y, velocity_z' + EVERY])   # ... and two of the three alone (named; not blurred)
# (Blender finds the velocity grid of a volume anew whenever it loads the grids of its file, among the names velocity, vel and v: a name that
# was set by hand does not outlive the opening of the file. So PART_fogl, whose file names the grid vel, is named by the volume's own setting as
# it reads after the grids are loaded; PART_foga, set by hand to its density grid, reads velocity again; and PART_fogs, whose file names the grid
# vel2 and which was set by hand to vel2, is NOT named, like PART_fogo, the same file with nothing set, and PART_fog, a volume without a file.
# Nor are PART_fogn, three grids of one number each under names Blender does not look for, and PART_fogc, a grid named Velocity)
ABC = built['var_velocity']['before']['abc']                             # (the cache with a file: its modifier's name and what Blender gave its settings)
assert isinstance(ABC, dict) and ABC['scale'] == 1.0 and ABC['name'] and ABC['unit'] in ('SECOND', 'FRAME') and ABC['volume'] in ('SECOND', 'FRAME'), ABC
VELOCITY = sorted(VELOCITY + ['Object "PART_abc": Mesh' + ATTR + EVERY, 'Object "PART_abc": a cache of a file (modifier %s)' % ABC['modifier']])
# and what weighs each of them (rule 10): of every volume that is named its scale and unit, of every cache its modifier's scale and its file's two
WEIGHED = sorted(['Object "%s": velocity_%s of its volume %s' % (n, k, v) + EVERY
                  for n in ('PART_fogv', 'PART_fogl', 'PART_foga', 'PART_fogx', 'PART_fogw', 'PART_fogz') for k, v in (('scale', 1.0), ('unit', ABC['volume']))] +
                 ['Object "PART_cache": velocity_scale of modifier cache 1.0' + EVERY, 'Object "PART_abc": velocity_scale of modifier %s 1.0' % ABC['modifier'] + EVERY,
                  'Object "PART_abc": velocity_name of the cache file of modifier %s %s' % (ABC['modifier'], ABC['name']) + EVERY,
                  'Object "PART_abc": velocity_unit of the cache file of modifier %s %s' % (ABC['modifier'], ABC['unit']) + EVERY])
disk = [hashlib.sha256((work / n).read_bytes()).hexdigest() for n in ('var_velocity.blend', 'film_velocity.blend')]
r = compare('var_velocity', against='film_velocity')
assert r['same'] and r['derived']['velocity'] == [VELOCITY, VELOCITY], (r['problems'], r['derived']['velocity'])
assert r['derived']['weighed'] == [WEIGHED, WEIGHED], r['derived']['weighed']
# (PART_vel_off, whose own motion blur is off, has 6 motion steps and nothing else has more than 4: the moments are those of 4 steps, because Cycles
# reads a thing whose motion blur is off at none of its steps)
assert r['derived']['grid']['steps'] == [4, 4] and r['derived']['grid']['moments'] == 2 ** 4, r['derived']['grid']
assert disk == [hashlib.sha256((work / n).read_bytes()).hexdigest() for n in ('var_velocity.blend', 'film_velocity.blend')]       # no byte of either file on disk
r = compare('var_velocity')                                               # (things the variant alone has: named, and held to nothing)
assert r['same'] and r['derived']['velocity'] == [VELOCITY, []] and r['derived']['weighed'] == [WEIGHED, []], (r['problems'], r['derived']['velocity'], r['derived']['weighed'])
# the asking leaves the open file as it found it: every plain setting of the scene, of its render, of the picture's format, of Cycles and of every
# view layer, the names of every datablock and the renderers that are registered read the same after it as before. And a file that is NOT left as it
# was found is an error, never a record: Python of the session sets a value of the render whenever the frame changes, so what the asking puts back
# is not what it reads back
(work / 'asked.py').write_text("""import bpy, json, sys
sys.path.insert(0, sys.argv[sys.argv.index('--') + 1])
import samecam


def plain(name, struct):
    out = {}
    for p in struct.bl_rna.properties:
        if p.identifier != 'rna_type' and p.type not in ('POINTER', 'COLLECTION'):
            try:
                v = getattr(struct, p.identifier)
            except Exception as e:
                v = repr(e)
            out[name + '.' + p.identifier] = sorted(v) if isinstance(v, (set, frozenset)) else list(v) if hasattr(v, '__len__') and not isinstance(v, str) else v
    return out


def snap(sc):
    out = dict(camera=sc.camera.name, **plain('scene', sc), **plain('render', sc.render), **plain('image', sc.render.image_settings), **plain('cycles', sc.cycles))
    for layer in sc.view_layers:
        out.update(plain('layer ' + layer.name, layer))
    out.update({'data.' + k: sorted(x.name_full for x in getattr(bpy.data, k)) for k in dir(bpy.data) if isinstance(getattr(bpy.data, k), bpy.types.bpy_prop_collection)})
    out['engines'] = sorted(str(getattr(c, 'bl_idname', c.__name__)) for c in bpy.types.RenderEngine.__subclasses__() if getattr(c, 'is_registered', False))
    return out


fog = bpy.data.volumes[bpy.data.objects['PART_fogv'].data.name]      # the volume as the file holds it, before anything of the file is played:
cold = [bool(fog.grids.is_loaded), len(fog.grids)]                  # Blender has not loaded its grids yet, and velocity_on() loads them
grid = samecam.velocity_on(fog)
sc = bpy.context.scene
sc.frame_set(3, subframe=0.25)
r = sc.render                 # a render border that leaves a picture of 96 by 54 at the file's size, and of no pixel at a hundredth of it
r.use_border, r.use_crop_to_border, r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = True, True, 0.5, 0.55, 0.5, 0.55
was = snap(sc)
import glob, os, tempfile
folders = len(glob.glob(os.path.join(tempfile.gettempdir(), 'samecam_ask_*')))
ok = samecam.by_velocity(sc, range(1, 13))
now = snap(sc)
gaps = samecam.by_velocity(sc, [1, 2, 3, 7, 8, 12])
folders = len(glob.glob(os.path.join(tempfile.gettempdir(), 'samecam_ask_*'))) - folders
bpy.app.handlers.frame_change_post.append(lambda scene, *a: setattr(scene.render, 'resolution_percentage', 37))
try:
    said = samecam.by_velocity(sc, range(1, 13))
except ValueError as e:
    said = str(e)
print('ASKED ' + json.dumps(dict(ok=ok, gaps=gaps, folders=folders, said=said, cold=cold, grid=grid, read=len(was), frame=[sc.frame_current, round(sc.frame_subframe, 4)], engine=was['render.engine'],
                                 border=[now['render.use_border'], now['render.use_crop_to_border'], [round(now['render.border_' + k], 4) for k in ('min_x', 'max_x', 'min_y', 'max_y')]],
                                 differs=sorted(k for k in set(was) | set(now) if was.get(k) != now.get(k)))))
""")
log = blender('--disable-autoexec', work / 'var_velocity.blend', '-P', work / 'asked.py', '--', k)
said = json.loads(log[log.index('ASKED ') + 6:].splitlines()[0])
print('   (the file after it was asked: %s values read, %s differ; a file that a handler changes: %s)' % (said['read'], said['differs'], said['said']), flush=True)
assert said['ok'] == VELOCITY and said['differs'] == [] and said['read'] > 300 and said['frame'] == [3, 0.25] and said['engine'] == 'CYCLES', said
assert said['cold'] == [False, 0] and said['grid'] == 'Volume with the grid velocity', (said['cold'], said['grid'])      # (grids not loaded yet: loaded, and named)
assert said['border'] == [True, True, [0.5, 0.55, 0.5, 0.55]], said['border']        # (asked whole, with a render border that a hundredth of the size leaves no pixel of)
assert said['said'] == 'the file was not left as it was found after it was asked as a render (resolution_percentage)', said
# (frames that are not one stretch: each stretch is asked, the frames between are not, and the frames are said; no folder of pictures is left)
assert said['gaps'] == sorted(t.replace(', at frames 5 to 12', ', at frames 7 to 8, 12') for t in VELOCITY) and said['folders'] == 0, (said['gaps'], said['folders'])
# a file with a strip in its sequencer and a compositor that writes a file: asked all the same (the scene, not the strip), and nothing is written
assert built['var_velocity_post']['said'] == dict(strips=1, nodes=sorted(built['var_velocity_post']['said']['nodes']), compositing=True, sequencer=True) and \
    'OUTPUT_FILE' in built['var_velocity_post']['said']['nodes'], built['var_velocity_post']['said']
# (the case is made: a renderer that renders nothing, with the compositor left on, makes this file write into the folder its node names)
(work / 'post.py').write_text('''import bpy, json, os, sys
class Nothing(bpy.types.RenderEngine):
    bl_idname, bl_label = 'TEST_NOTHING', 'renders nothing'

    def render(self, depsgraph):
        pass


bpy.utils.register_class(Nothing)
sc = bpy.context.scene
r = sc.render
r.engine, r.use_sequencer, r.resolution_percentage, r.filepath, sc.frame_start, sc.frame_end = 'TEST_NOTHING', False, 10, sys.argv[-1] + '/', 1, 1
bpy.ops.render.render(animation=True)
print('POST ' + json.dumps(dict(compositing=bool(r.use_compositing), wrote=sorted(os.listdir(sys.argv[-2])) if os.path.isdir(sys.argv[-2]) else None)))
''')
log = blender('--disable-autoexec', work / 'var_velocity_post.blend', '-P', work / 'post.py', '--', work / 'post_out', work / 'post_probe')
made = json.loads(log[log.index('POST ') + 5:].splitlines()[0])
print('   (the compositor of the file, left on under a renderer that renders nothing, writes: %s)' % made['wrote'], flush=True)
assert made['compositing'] is True and made['wrote'], made
shutil.rmtree(work / 'post_out')
r = compare('var_velocity_post', against='film_velocity')
assert r['same'] and r['derived']['velocity'] == [VELOCITY, VELOCITY] and not (work / 'post_out').exists(), (r['problems'], r['derived']['velocity'], (work / 'post_out').exists())
# a file whose output is a movie: asked frame by frame at a size a movie may have, no movie is written
assert built['var_velocity_movie']['said'] == dict(format='FFMPEG', movie=True), built['var_velocity_movie']['said']       # (the case is made)
r = compare('var_velocity_movie', against='film_velocity')
print('   (a file whose output is a movie: %s)' % ('SAME' if r['same'] else r['problems'][:3]), flush=True)
assert r['same'] and r['derived']['velocity'] == [VELOCITY, VELOCITY], (r['problems'], r.get('derived', {}).get('velocity'))
# a file whose motion blur is switched off is not asked: Cycles blurs nothing in it
r = compare('var_velocity_still', against='film_velocity_still')
print('   (two files whose motion blur is off: %s)' % ('SAME' if r['same'] else r['problems'][:3]), flush=True)
assert r['same'] and r['derived']['velocity'] == [[], []] and r['exposure'] == 0, (r['problems'], r.get('derived', {}).get('velocity'), r.get('exposure'))
# a smaller variant is SAVED by the comparison after it was asked: the saved file is the shot again, rendered by Cycles, with the same things named
shutil.copy(work / 'var_velocity.blend', work / 'var_velocity_small.blend')
(work / 'var_velocity_small.rec').symlink_to(work / 'var_velocity.rec')
r = compare('var_velocity_small', against='film_velocity', resize=[64, 36])
assert r['same'] and r['resized'] == [64, 36] and r['derived']['velocity'] == [VELOCITY, VELOCITY], (r['problems'], r['derived'].get('velocity'))
assert r['blend_sha256'] == hashlib.sha256((work / 'var_velocity_small.blend').read_bytes()).hexdigest() != disk[0]
r = compare('var_velocity_small', against='film_velocity')
print('   (the smaller file that was saved, compared again: %s)' % ('SAME' if r['same'] else r['problems'][:3]), flush=True)
assert r['same'] and r['frames'] == 12 and r['derived']['engine'] == ['CYCLES', 'CYCLES'] and r['derived']['velocity'] == [VELOCITY, VELOCITY], (r['problems'], r.get('derived'))
print('3p. things blurred along a velocity: asked as a render is handed each file, named with the kind of data and the frames; the file is left as it was found', flush=True)

# q. what animates WHICH moments of a frame Cycles reads: the grid is one set for all frames, so it cannot be told, and it is refused by name
CURVE, STRIP, DRIVER = 'a curve in the animation of', 'a curve in an NLA strip of', 'a driver in the animation of'
SCENE, UNKNOWN = 'Scene "Scene"', 'a value named motion_steps of what the path cannot be followed to as a thing of the file'
LEN, POS = 'the length of the exposure of ' + SCENE, 'the position of the shutter of ' + SCENE
STEPS, SWITCH = 'the number of motion steps of Object "%s"', 'the motion blur switch of Object "%s"'


def by(what, how, holder, path):
    return '%s is written by %s %s (%s)' % (what, how, holder if holder == SCENE else 'Object "%s"' % holder, path)


def told(new=(), old=()):
    return [TOLD % ('the file', t) for t in sorted(new)] + [TOLD % ('the film\'s file', t) for t in sorted(old)]


def nothing_read(r, new=(), old=()):
    """Refused by these findings and by nothing else; the report has what was found in each file, and no frame."""
    assert r['problems'] == told(new, old), r['problems']
    assert r['derived'] == dict(sid='S1', contracts=dict(same=True, channels=7, shots=1, differ=[]), animated=[sorted(new), sorted(old)],
                                outside=[[], []], exposed=[LAID, LAID], unplayed=[[], []], layer=['ViewLayer', 'ViewLayer']), r['derived']


KEYS = [by(LEN, CURVE, SCENE, 'render.motion_blur_shutter'), by(POS, CURVE, SCENE, 'render.motion_blur_position'),
        by(STEPS % 'SET_wall', CURVE, 'SET_wall', 'cycles.motion_steps'), by(SWITCH % 'PART_blade', CURVE, 'PART_blade', 'cycles.use_motion_blur'),
        by('the motion blur switch of the render of ' + SCENE, CURVE, SCENE, 'render.use_motion_blur'),
        by(STEPS % 'CAM_S1', CURVE, SCENE, 'camera.cycles.motion_steps'), by(SWITCH % 'PART_dip', CURVE, SCENE, 'objects["PART_dip"].cycles.use_motion_blur'),
        by(STEPS % 'PART_own2', CURVE, 'PART_own2', 'cycles["motion_steps"]'), by(UNKNOWN, CURVE, 'PART_mark', '["cycles"]["motion_steps"]'),
        by(UNKNOWN, CURVE, 'RIG_arm', 'gone.cycles.motion_steps'),
        by('the motion blur switch of Scene "Scene" view_layers["ViewLayer"]', CURVE, SCENE, 'view_layers[0].use_motion_blur'),
        by('the vector pass of Scene "Scene" view_layers["ViewLayer"]', CURVE, SCENE, 'view_layers[0].use_pass_vector'),
        by('the rendering switch of Scene "Scene" view_layers["ViewLayer"]', CURVE, SCENE, 'view_layers[0].use'),
        by('the shutter curve of ' + SCENE, CURVE, SCENE, 'render.motion_blur_shutter_curve.curves[0].points[0].location'),
        by('the deformation motion switch of Object "PART_dip"', CURVE, 'PART_dip', 'cycles.use_deform_motion')]
FAR = built['q_curve_far']['said']                                        # the shutter curve written from ANOTHER datablock through a pointer: by name too
assert FAR == dict(path='background_set.render.motion_blur_shutter_curve.curves[0].points[0].location', scene='Scene', scenes=['FAR', 'Scene']), FAR
nothing_read(refused('q_curve_far'), ['the shutter curve of %s is written by %s Scene "FAR" (%s)' % (SCENE, CURVE, FAR['path'])])
r = refused('q_keys')                                                     # each of them, keyed: by Blender's own call, by hand, through a pointer
assert sorted(r['derived']['animated'][0]) == sorted(KEYS), (built['q_keys']['said'], sorted(set(KEYS) ^ set(r['derived']['animated'][0])))
nothing_read(r, KEYS)
assert built['q_drivers']['said'] == ['AVERAGE', 'MIN', 'SUM', 'SCRIPTED', 'MAX switched off'], built['q_drivers']['said']
nothing_read(refused('q_drivers'), [                                      # a driver of each type Blender has, by where it writes (what it reads is not asked)
    by(LEN, DRIVER, SCENE, 'render.motion_blur_shutter'), by(POS, DRIVER, SCENE, 'render.motion_blur_position'),
    by(STEPS % 'SET_wall', DRIVER, 'SET_wall', 'cycles.motion_steps'), by(SWITCH % 'PART_blade', DRIVER, 'PART_blade', 'cycles.use_motion_blur'),
    by(STEPS % 'CAM_S1', DRIVER, 'CAM_S1', 'cycles.motion_steps')])
assert built['q_strip']['said'] == dict(action=False, tracks=1, muted=True), built['q_strip']['said']
nothing_read(refused('q_strip'), [by(LEN, STRIP, SCENE, 'render.motion_blur_shutter')])       # in a strip of a track that is switched off
ONE = [by(LEN, CURVE, SCENE, 'render.motion_blur_shutter')]
nothing_read(refused('var_len'), ONE)                                     # a curve that holds the standing value at every frame: whatever it holds
nothing_read(refused('var', against='film_len'), old=ONE)                 # in the film's file alone
nothing_read(refused('var_len', against='film_len'), ONE, ONE)            # in both files alike: a right pair that cannot be told (the price of the rule)
nothing_read(refused('same_len'), ONE)                                    # the film's own data in both files
assert compare('same_len', data=False)['same']                            # without `data` nothing of this is read: the report of always
r = compare('same_len', folders=('bare_out', 'bare_out'))                 # and in a scene whose contract has no block nothing is led
assert r['same'] and r['derived']['led'] is False and r['derived']['animated'] == [[], []], r['derived']
assert compare('same', against='film_len', folders=('bare_out', 'bare_out'))['same']       # (the film's file is the keyed one)
refused('var_len', OBJECT % ('PART_blade', True, 1, True, fast_v), ': camera differs', data=False)       # the file on other data, without the key: as today
r = compare('var_right', against='film_right')                            # animated, and none of the five: the same shot, read at every moment
assert r['same'] and r['derived']['animated'] == [[], []] and r['derived']['played'] == [dict(components=26, moments=12 * 17, places=4)] * 2, r
refused('var_right', ': shutter differs')                                 # (rolling shutter keyed in one file alone is the protected value of always)
print('3q. what animates which moments Cycles reads (the exposure, the shutter, an object\'s steps and switch; keyed, in a strip, driven): refused by name', flush=True)

# r. the plain values that say at which moments Cycles reads a frame, and are in no row of a frame: the same in both files, or refused by name
def unlike(r, *differ, exposed=None):
    """Refused by these differences and by nothing else, before a frame is read."""
    assert r['problems'] == [what + UNLIKE % (film, new) for what, film, new in differ], r['problems']
    assert r['derived']['animated'] == [[], []] and r['derived']['outside'] == [[], []] and (exposed is None or r['derived']['exposed'] == exposed), r['derived']
    assert r['derived']['unplayed'] == [[], []] and r['derived']['layer'] == ['ViewLayer', 'ViewLayer'], r['derived']


OFF, RENDERED = dict(LAID, **{LAYER: False}), 'the view layers that are rendered'
unlike(refused('var_layer'), (LAYER, 'true', 'false'), exposed=[OFF, LAID])                     # off in the file on other data alone
unlike(refused('var', against='film_layer'), (LAYER, 'false', 'true'), exposed=[LAID, OFF])     # off in the film's file alone
unlike(refused('same_layer'), (LAYER, 'true', 'false'))                                         # on the film's own data
unlike(refused('same_layer', folders=('bare_out', 'bare_out')), (LAYER, 'true', 'false'))       # and in a scene whose contract has no block
assert compare('same_layer', data=False)['same']                          # without `data` it is not read: the report of always (the base's own gap)
r = compare('var_layer', against='film_layer')                            # off in both: the same shot, and every moment is read all the same
assert r['same'] and r['derived']['exposed'] == [OFF, OFF] and r['derived']['played'] == [dict(components=26, moments=12 * 17, places=4)] * 2, r['derived']
unlike(refused('var_two'), ('the motion blur switch of view layer "Two"', 'not rendered', 'false'), ('the vector pass of view layer "Two"', 'not rendered', 'false'),
       (RENDERED, '["ViewLayer"]', '["Two", "ViewLayer"]'))
assert built['var_unused']['said'] == [['ViewLayer', True, True, False], ['Two', False, False, False]], built['var_unused']['said']       # (the case is made)
r = compare('var_unused')                                                 # a view layer that is not rendered is nothing
assert r['same'] and r['derived']['exposed'] == [LAID, LAID], r['derived']['exposed']
unlike(refused('var_remap'), ('time remapping', '[100, 100]', '[100, 200]'))
unlike(refused('var_step'), ('the frame step', '1', '2'))
VECTOR = 'the vector pass of view layer "ViewLayer"'
unlike(refused('var_vector'), (VECTOR, 'false', 'true'))
r = compare('var_vector', against='film_vector')                          # on in both, with motion blur: Cycles renders no vector pass then; the same shot
assert r['same'] and r['derived']['outside'] == [[], []] and r['derived']['exposed'][0][VECTOR] is True, r['derived']
# the vector pass without motion blur, in a led file: Cycles reads the frame before and after every frame, and two of them are outside the frames compared
BARE = VECTOR + ' is rendered without motion blur'
OUTSIDE = ('cannot be told: in %s %s: Cycles then reads the frame before and the frame after every frame, and the frame before the first and the one after '
           'the last are not among the frames that are compared')
VEC = dict(LAID, **{LAYER: False, VECTOR: True})
r = refused('var_vec', against='film_vec')                                # in both files alike: a right pair that cannot be told
assert r['problems'] == [OUTSIDE % ('the file', BARE), OUTSIDE % ('the film\'s file', BARE)], r['problems']
assert r['derived'] == dict(sid='S1', contracts=dict(same=True, channels=7, shots=1, differ=[]), animated=[[], []], outside=[[BARE], [BARE]], exposed=[VEC, VEC],
                            unplayed=[[], []], layer=['ViewLayer', 'ViewLayer']), r['derived']
BARE_TWO = 'the vector pass of view layer "Two" is rendered without motion blur'       # the SECOND of two rendered layers has the pass and no blur: named too
assert built['var_vec_two']['said'] == built['film_vec_two']['said'] == [['ViewLayer', True, True, False], ['Two', True, False, True]], built['var_vec_two']['said']
r = refused('var_vec_two', against='film_vec_two')
assert r['problems'] == [OUTSIDE % ('the file', BARE_TWO), OUTSIDE % ('the film\'s file', BARE_TWO)] and r['derived']['outside'] == [[BARE_TWO], [BARE_TWO]], r
r = refused('var_vec_render', against='film_vec_render')                  # the switch of the render off: the same
assert r['problems'] == [OUTSIDE % ('the file', BARE), OUTSIDE % ('the film\'s file', BARE)] and r['derived']['exposed'] == [dict(LAID, **{VECTOR: True})] * 2, r
r = refused('var', against='film_vec')                                    # in the film's file alone: told, and the two plain values that differ
assert r['problems'] == [OUTSIDE % ('the film\'s file', BARE), LAYER + UNLIKE % ('false', 'true'), VECTOR + UNLIKE % ('true', 'false')], r['problems']
r = refused('same_vec', against='film_vec')                               # the film's own data in both files
assert r['problems'] == [OUTSIDE % ('the file', BARE), OUTSIDE % ('the film\'s file', BARE)], r['problems']
assert compare('same_vec', against='film_vec', data=False)['same']        # without `data` nothing of this is read: the report of always
r = compare('same_vec', against='film_vec', folders=('bare_out', 'bare_out'))      # in a scene whose contract has no block nothing is led: not refused
assert r['same'] and r['derived']['led'] is False and r['derived']['outside'] == [[], []], r['derived']
# the deformation motion switch of one object, alone, in one file: the object's row of always
r = refused('var_deform')
assert len(r['problems']) == 1 and r['problems'][0].startswith('object PART_mark takes part in the motion blur otherwise ([True, True, 4] against [True, False, 4])'), r['problems']
unlike(refused('var_single'), ('the one view layer that a render from the interface is held to', 'none', '"ViewLayer"'))
# another object is the scene's camera, at the same place: its motion steps and switches are held to the film's camera's by themselves
OTHER_CAM = 'the camera of the shot (CAM_S1 in the film\'s, CAM_B in the file) takes part in the motion blur otherwise ([True, True, 1] against [True, True, 6])'
r = refused('var_cam_other', OTHER_CAM)
print('   (another object as the camera, 6 motion steps: %s)' % r['problems'][:3], flush=True)
assert r['derived']['differences']['objects'] == 1, r['derived']['differences']
assert built['var_cam_other']['said'] == dict(camera='CAM_B', was=[True, True, 1], now=[True, True, 6]), built['var_cam_other']['said']
assert built['var_cam_alike']['said'] == dict(camera='CAM_B', was=[True, True, 1], now=[True, True, 1]), built['var_cam_alike']['said']       # (the case is made)
r = compare('var_cam_alike')
print('   (another object as the camera, the steps of the film\'s: %s)' % ('same' if r['same'] else r['problems'][:3]), flush=True)
assert r['same'] and r['problems'] == [] and r['frames'] == 12, r['problems']
# ... with the film's steps and ONE of its two switches off: each is held by itself too
for name, now in (('var_cam_blur', [False, True, 1]), ('var_cam_deform', [True, False, 1])):
    assert built[name]['said'] == dict(camera='CAM_B', was=[True, True, 1], now=now), built[name]['said']
    r = refused(name, 'the camera of the shot (CAM_S1 in the film\'s, CAM_B in the file) takes part in the motion blur otherwise ([True, True, 1] against %s)' % now)
    print('   (another object as the camera, a switch of its own off, %s: %s)' % (name, r['problems'][:2]), flush=True)
    assert r['derived']['differences']['objects'] == 1, r['derived']['differences']
# a camera that is not among the scene's objects: no object's row holds it, so it is held by itself. Three ways to have one: the object is in
# no collection and nothing else holds it (Blender does not save it: the file has no camera and cannot be compared), a fake user holds it, a
# scene that is this scene's background holds it
NO_CAMERA = ["could not be compared: ValueError('the scene has no camera')"]
OUT_CAM = 'the camera of the shot (CAM_S1 in the film\'s, CAM_S1 in the file) takes part in the motion blur otherwise ([True, True, 1] against [True, True, 3])'
for keep in ('', '_fake', '_set'):
    said = [built[n + keep]['said'] for n in ('film_cam_out', 'var_cam_out', 'var_cam_out3')]
    assert said == [dict(among=False, camera='CAM_S1', steps=1)] * 2 + [dict(among=False, camera='CAM_S1', steps=3)], said
    r, r3 = compare('var_cam_out' + keep, against='film_cam_out' + keep), compare('var_cam_out3' + keep, against='film_cam_out' + keep)
    print('   (a camera outside the scene\'s collections, kept by %s: the same steps: %s; 3 steps against 1: %s)' % (
        keep[1:] or 'nothing', 'SAME' if r['same'] else r['problems'][:3], 'SAME' if r3['same'] else r3['problems'][:3]), flush=True)
    if not keep:
        assert not r['same'] and not r3['same'] and r['problems'] == r3['problems'] == NO_CAMERA, (r['problems'], r3['problems'])
    else:
        assert r['same'] and r['problems'] == [] and r['frames'] == 12, r['problems']
        assert not r3['same'] and r3['problems'] == [OUT_CAM] and r3['derived']['differences']['objects'] == 1, (r3['problems'], r3['derived']['differences'])
# rolling shutter keyed in one file and standing at the first key's value in the other: read from the file as it plays at every frame
r = refused('var_right', against='film_roll', only=(': shutter differs', '... '))
print('   (rolling shutter keyed against standing: %s)' % r['problems'][:2], flush=True)
assert not any(q.startswith('frame 1:') for q in r['problems']) and r['problems'][0].startswith('frame 2: shutter differs ([5]: 0.1') and \
    r['problems'][1].startswith('frame 3: shutter differs ([5]: 0.1'), r['problems']
# a DRIVER on the motion blur switch of a view layer (Blender 4.5.17 lets it be driven, and Cycles follows it frame by frame)
path = built['q_layer_driver']['said']['path']
assert built['q_layer_driver']['said'] == dict(type='SCRIPTED', path='view_layers["ViewLayer"].use_motion_blur'), built['q_layer_driver']['said']
nothing_read(refused('q_layer_driver'), [by('the motion blur switch of Scene "Scene" view_layers["ViewLayer"]', DRIVER, SCENE, path)])
# two rendered view layers that hold different things. The kit plays a file through ONE of them: the one its window stood at when it was saved
# (here the first). A thing that no channel leads and that the second layer alone holds: the same shot (its place is compared in no layer)
TWO = dict(window='ViewLayer', first=[], rendered=['ViewLayer', 'Two'])
assert built['var_lay']['said'] == built['film_lay']['said'] == dict(TWO, two=['SET_wall']), built['var_lay']['said']
assert built['var_lay_led']['said'] == built['film_lay_led']['said'] == built['x_lay_led']['said'] == dict(TWO, two=['PART_dip', 'RIG_dip']), built['var_lay_led']['said']
r = compare('var_lay', against='film_lay')
assert r['same'] and r['derived']['exposed'][0]['the view layers that are rendered'] == ['Two', 'ViewLayer'], (r['problems'], r['derived']['exposed'])
assert r['derived']['unplayed'] == [[], []] and r['derived']['layer'] == ['ViewLayer', 'ViewLayer'], r['derived']
# a second camera that ONE marker binds, with more motion steps than anything else: Blender takes that camera at every frame of the shot, so
# nothing changes inside it; its steps are among the moments, and with other steps in the variant it is the object's row of always
ONE_MARKER = dict(camera='CAM_B', at={'1': 'CAM_B', '5': 'CAM_B', '6': 'CAM_B', '12': 'CAM_B'})
assert built['film_cam2']['said'] == built['var_cam2']['said'] == built['var_cam2_more']['said'] == ONE_MARKER, built['var_cam2']['said']
r = compare('var_cam2', against='film_cam2')
assert r['same'] and r['problems'] == [] and r['derived']['grid']['steps'] == [6, 6] and r['derived']['played'][0]['moments'] == 12 * 65, (r['problems'], r['derived']['grid'])
r = refused('var_cam2_more', against='film_cam2')
print('   (one marker, other motion steps on its camera: %s)' % r['problems'][:2], flush=True)
assert len(r['problems']) == 1 and r['problems'][0].startswith('object CAM_B takes part in the motion blur otherwise ([True, True, 6] against [True, True, 7])'), r['problems']
# TWO markers, the first camera from frame 1 and the second from frame 6: the camera of the scene changes inside the shot, in both files alike,
# and that is refused as it always was, with the frame
TWO_MARKERS = dict(camera='CAM_S1', at={'1': 'CAM_S1', '5': 'CAM_S1', '6': 'CAM_B', '12': 'CAM_B'})
assert built['film_cam3']['said'] == built['var_cam3']['said'] == TWO_MARKERS, built['var_cam3']['said']
r = compare('var_cam3', against='film_cam3')
assert not r['same'] and r['problems'] == ["could not be compared: ValueError('the camera changes inside the shot (frame 6)')"], r['problems']
# the shutter curve: the same points and handles in both files (the first at 0.3, the last at 0.7 of the exposure), and another extension in
# the variant's. The rig itself says what the two curves weigh at the 256 places Cycles samples: the same between the first and the last point,
# less than 1 apart and more than the tolerance outside them
f, v = built['film_curve']['said'], built['var_curve_ext']['said']
off = [abs(a - b) for a, b in zip(f['weights'], v['weights'])]
far = [i for i, d in enumerate(off) if d > 1e-6]
assert f == built['var_curve']['said'] and v['points'] == f['points'] and f['points'][0] == [0.3, 1.0] and f['points'][-1] == [0.7, 0.8] and \
    v['handles'] == f['handles'] == ['VECTOR'] * len(f['points']) and [f['extend'], v['extend']] == ['HORIZONTAL', 'EXTRAPOLATED'], (f['points'], v['points'], f['handles'], v['handles'])
assert far and all(not 0.3 <= i / 255.0 <= 0.7 for i in far) and max(off) < 1.0 and len(off) == 256, (far, max(off), f['weights'][::15], v['weights'][::15])
print('   (the shutter curve under another extension: %d of 256 places differ, all outside its two points, by %.4f at most)' % (len(far), max(off)), flush=True)
assert compare('var_curve', against='film_curve')['same']                 # the same curve in both files
r = refused('var_curve_ext', against='film_curve')                        # the same points, weighed otherwise beyond them: not a row of a frame, refused here
assert len(r['problems']) == 1 and r['problems'][0].startswith('the shutter curve as Cycles weighs the exposure by it (at %d of 256 places, the first at %s of the exposure)' % (
    len(far), round(far[0] / 255.0, 4))) and r['problems'][0].endswith(UNLIKE[UNLIKE.index('): '):]) and r['derived']['exposed'] == [LAID, LAID], r['problems']
PROTECT.remove('shutter')                                                 # where the shutter is not protected its curve is not held either
assert compare('var_curve_ext', against='film_curve')['same']
PROTECT.insert(1, 'shutter')
print('3r. the plain values that say at which moments Cycles reads a frame (a view layer\'s switch, time remapping, the shutter curve as sampled): the same, or refused', flush=True)

# s. a LED thing that the layer through which the file is played does not play: cannot be told, refused by name before a frame is read
LOST = 'Object "RIG_dip", which channel dip leads, is not played by view layer "ViewLayer"'
UNPLAYED = ('cannot be told: in %s %s, the layer its window stood at when it was saved and through which the comparison plays it: what that layer does not play '
            'is read as it stands in the file, not as the data leads it')


def unheld(r, new=(), old=(), layer=('ViewLayer', 'ViewLayer')):
    """Refused by these led things that are not played and by nothing else; the report has what was found in each file, and no frame."""
    assert r['problems'] == [UNPLAYED % ('the file', t) for t in new] + [UNPLAYED % ('the film\'s file', t) for t in old], r['problems']
    d = r['derived']
    assert {k: v for k, v in d.items() if k != 'exposed'} == dict(sid='S1', contracts=dict(same=True, channels=7, shots=1, differ=[]), animated=[[], []],
                                                                  outside=[[], []], unplayed=[list(new), list(old)], layer=list(layer)), d
    assert d['exposed'][0] == d['exposed'][1] and d['exposed'][0]['the view layers that are rendered'] == ['Two', 'ViewLayer'], d['exposed']


unheld(refused('var_lay_led', against='film_lay'), new=[LOST])            # in the file on other data alone (the film's led thing is in the first layer)
unheld(refused('var_lay', against='film_lay_led'), old=[LOST])            # in the film's file alone
for name in ('var_lay_led', 'x_lay_led'):                                 # in both files alike, a right pair and one with a fault: neither is read
    unheld(refused(name, against='film_lay_led'), new=[LOST], old=[LOST])
# the window stood at the SECOND layer when the file was saved, and that layer holds the led thing: it is the layer played, and it is the same shot
WIN = dict(TWO, window='Two', two=['PART_dip', 'RIG_dip'])
assert built['var_lay_win']['said'] == built['film_lay_win']['said'] == WIN, built['var_lay_win']['said']
r = compare('var_lay_win', against='film_lay_win')
print('   (the window at the second layer, which holds the led thing: %s, played through %s)' % ('SAME' if r['same'] else r['problems'][:2], r['derived'].get('layer')), flush=True)
assert r['same'] and r['frames'] == 12 and r['derived']['unplayed'] == [[], []] and r['derived']['layer'] == ['Two', 'Two'], (r['problems'], r['derived'].get('layer'))
unheld(refused('var_lay_win', against='film_lay_led'), old=[LOST], layer=('Two', 'ViewLayer'))      # ... against a film's file whose window stood at the first
# a led BONE whose armature the layer played does not hold (the armature hangs on nothing and nothing of that layer hangs on it): named as the
# bone, before a frame is read; the right twin, whose armature the layer plays, is the same shot
LOST_BONE = 'Object "RIG_crane" pose.bones["jib"], which channel jib leads, is not played by view layer "ViewLayer"'
assert built['var_lay_bone']['said'] == dict(TWO, two=['RIG_crane']), built['var_lay_bone']['said']
assert built['film_lay_bone']['said'] == built['var_lay_bone_in']['said'] == dict(TWO, two=['SET_wall']), built['film_lay_bone']['said']
r = compare('var_lay_bone_in', against='film_lay_bone')
assert r['same'] and 'jib' in r['derived']['channels'] and r['derived']['unplayed'] == [[], []], (r['problems'], r['derived'].get('unplayed'))
r = refused('var_lay_bone', against='film_lay_bone')
print('   (a led bone whose armature the played layer does not hold: %s)' % r['problems'], flush=True)
assert r['problems'] == [UNPLAYED % ('the file', LOST_BONE)] and r['derived']['unplayed'] == [[LOST_BONE], []] and 'grid' not in r['derived'], (r['problems'], r['derived'])
print('3s. a led thing that the view layer through which a file is played does not play: cannot be told, refused by name with the layer', flush=True)

# t. what weighs a velocity: each of the five plain values in the variant's file alone is refused by name, with the frame and the two values
HEAVY = ': %s is not the same in the two files (%s in the film\'s, %s in the file, at frame %d, the first of %d): the velocity that Cycles blurs the thing along is weighed by it'
OTHER = 'FRAME' if ABC['unit'] == 'SECOND' else 'SECOND'
assert built['var_velocity_w']['said'] == dict(unit=OTHER), built['var_velocity_w']['said']
r = refused('var_velocity_w', against='film_velocity')
print('   (what weighs a velocity, other in the variant: %s)' % r['problems'], flush=True)
assert r['problems'] == ['Object "PART_abc"' + HEAVY % ('velocity_name of the cache file of modifier %s' % ABC['modifier'], ABC['name'], 'other', 1, 12),
                         'Object "PART_abc"' + HEAVY % ('velocity_scale of modifier %s' % ABC['modifier'], 1.0, 3.0, 1, 12),
                         'Object "PART_abc"' + HEAVY % ('velocity_unit of the cache file of modifier %s' % ABC['modifier'], ABC['unit'], OTHER, 1, 12),
                         'Object "PART_cache"' + HEAVY % ('velocity_scale of modifier cache', 1.0, 2.0, 1, 12),
                         'Object "PART_foga"' + HEAVY % ('velocity_unit of its volume', ABC['volume'], 'SECOND', 1, 12),
                         'Object "PART_fogv"' + HEAVY % ('velocity_scale of its volume', 1.0, 0.5, 1, 12)], r['problems']
assert r['derived']['weighed'][1] == WEIGHED and 'Object "PART_fogv": velocity_scale of its volume 0.5' + EVERY in r['derived']['weighed'][0], r['derived']['weighed']
# a volume's scale keyed by Blender's own call, 1 at the first frame and 2 at the last: alike in both files it is read at every frame and is the same
# shot; in the variant's file alone it is refused from the frame where the two part (the second)
assert built['film_velocity_key']['said'] == built['var_velocity_key']['said'] == {'1': True, '12': True}, built['var_velocity_key']['said']
TURNS = 'Object "PART_fogv": velocity_scale of its volume changes from frame to frame (1.0 at frame 1, 2.0 at frame 12, another value than at the frame before at 11 frames)'
r = compare('var_velocity_key', against='film_velocity_key')
print('   (a volume\'s velocity scale keyed alike in both files: %s)' % ('SAME' if r['same'] else r['problems'][:2]), flush=True)
assert r['same'] and TURNS in r['derived']['weighed'][0] and r['derived']['weighed'][0] == r['derived']['weighed'][1], (r['problems'], r['derived']['weighed'])
r = refused('var_velocity_key', against='film_velocity')
print('   (keyed in the variant alone: %s)' % r['problems'], flush=True)
assert len(r['problems']) == 1 and r['problems'][0].startswith('Object "PART_fogv": velocity_scale of its volume is not the same in the two files (1.0 in the film\'s, 1.0') \
    and ', at frame 2, the first of 11): ' in r['problems'][0], r['problems']
# a volume's scale under a driver in the variant's file: the value stands at 1 in the file, as in the film's, and plays 3 at every frame. It is read
# as it plays, and refused from the first frame
assert built['var_velocity_drv']['said'] == dict(driver='SUM', reads=3.0, stands=1.0), built['var_velocity_drv']['said']       # (the case is made)
r = refused('var_velocity_drv', against='film_velocity')
print('   (driven in the variant alone: %s)' % r['problems'], flush=True)
assert r['problems'] == ['Object "PART_fogv"' + HEAVY % ('velocity_scale of its volume', 1.0, 3.0, 1, 12)], r['problems']
assert 'Object "PART_fogv": velocity_scale of its volume 3.0' + EVERY in r['derived']['weighed'][0] and r['derived']['weighed'][1] == WEIGHED, r['derived']['weighed']
# ... and it is read as it PLAYS, not as the datablock stands. Once a file was played Blender has written the driven value into the datablock
# too, and the two are one; so the datablock is put back to 1 by hand in the session and the file is asked before it is played again
(work / 'drv.py').write_text("""import bpy, json, sys
sys.path.insert(0, sys.argv[sys.argv.index('--') + 1])
import samecam
v, sc, heavy = bpy.data.volumes['PART_fogv'], bpy.context.scene, {}
v.velocity_scale = 1.0
stood = float(v.velocity_scale)
samecam.by_velocity(sc, [sc.frame_current], heavy)
print('DRIVEN ' + json.dumps(dict(stood=stood, drivers=len(v.animation_data.drivers), read=list(heavy.get('Object "PART_fogv"', {}).get('velocity_scale of its volume', {}).values()))))
""")
log = blender('--disable-autoexec', work / 'var_velocity_drv.blend', '-P', work / 'drv.py', '--', k)
said = json.loads(log[log.index('DRIVEN ') + 7:].splitlines()[0])
print('   (a driven scale asked before the file is played: the datablock stands at %s, the kit reads %s)' % (said['stood'], said['read']), flush=True)
assert said == dict(stood=1.0, drivers=1, read=[3.0]), said
print('3t. what weighs a velocity (a volume\'s scale and unit, a cache\'s scale, its file\'s name and unit): the same at every frame, or refused by name', flush=True)

# ---- 3u. where a led thing is in the world: as the file plays it, not where the thing itself stands
# The cart is led by data and moves when the file is played. Through the layer the file is played through, Blender writes the played place back to
# the thing itself at every frame and every moment between two frames: there the two are one and the same, which is why no comparison of two files
# can tell which of them the kit reads. A second scene that holds the cart and is played to another frame writes nothing back: the cart itself
# still stands where the file's own scene left it, and the kit must say where that second scene plays it.
(work / 'stood.py').write_text("""import bpy, json, sys
sys.path.insert(0, sys.argv[sys.argv.index('--') + 1])
import numpy as np
import samecam

flat = lambda m: [float(x) for x in np.array(m, dtype=np.float64).reshape(-1)]
sc = bpy.context.scene
cart = bpy.data.objects['RIG_cart']
sc.frame_set(1)
samecam.graph_of(sc)
first, back = flat(cart.matrix_world), []
for f, part in ((7, 0.0), (7, 0.25), (12, 0.0)):
    sc.frame_set(f, subframe=part)
    graph = samecam.graph_of(sc)
    back.append([flat(cart.matrix_world), flat(cart.evaluated_get(graph).matrix_world), flat(samecam.world_of(cart, graph))])
sc.frame_set(1)
samecam.graph_of(sc)
other = bpy.data.scenes.new('OTHER')
other.collection.objects.link(cart)
other.frame_set(7)
far = other.view_layers[0].depsgraph
there = cart.evaluated_get(far)
print('STOOD ' + json.dumps(dict(first=first, back=back, stands=flat(cart.matrix_world), played=flat(there.matrix_world), evaluated=bool(there.is_evaluated),
                                 kit=flat(samecam.world_of(cart, far)), frames=[sc.frame_current, other.frame_current])))
""")
log = blender('--disable-autoexec', work / 'var.blend', '-P', work / 'stood.py', '--', k)
said = json.loads(log[log.index('STOOD ') + 6:].splitlines()[0])
at7 = said['back'][0][1]
assert said['first'] != at7 and at7 != said['back'][1][1] != said['back'][2][1], said          # (the cart moves when the file is played, between two frames too)
assert all(stands == played == kit for stands, played, kit in said['back']), said['back']        # through the played layer the thing stands where it is played
# the case is made: the second scene plays the cart at frame 7, the cart itself stands at frame 1
assert said['frames'] == [1, 7] and said['evaluated'] and said['stands'] == said['first'] and said['played'] == at7 != said['stands'], said
assert said['kit'] == said['played'], (said['kit'], said['played'], said['stands'])             # ... and the kit says where it is played
print('   (the cart through a second scene at frame 7: played at x %.4f, the thing itself stands at x %.4f, the kit says x %.4f)'
      % (said['played'][3], said['stands'][3], said['kit'][3]), flush=True)
print('3u. where a led thing is in the world: as the file plays it, also where Blender does not write the place back to the thing', flush=True)

# ---- 3v. a file on its own data is read in one pass; by several processes where the SPEC asks for them, each playing the frames before its own: the same report, to the last bit
def bare(r):
    """(a report without what is its own run's: by how many processes each file was read, and the clock; who read it)"""
    d = dict(r['derived'])
    read = d.pop('read')
    d.pop('clock')
    return dict(r, derived=d), read



ONE, MANY = dict(parts=1, why='one process was asked for'), dict(parts=3, why=None)
for name, against in (('var', 'film'), ('var_base', 'film_base'), ('var_crane', 'film_crane'), ('x_longer', 'film'), ('var_clampsmall', 'film'),
                      ('var_clampsub', 'film'), ('x_parent_curve', 'film_base'), ('x_parent_small', 'film_base'), ('x_parent_swap', 'film_base'),
                      ('x_led_size', 'film'), ('x_under', 'film'), ('var_seen', 'film_seen'), ('x_seen_sub', 'film_seen'), ('x_sub_carrier', 'film_base'),
                      ('x_influence_sub', 'film')):         # (the last four: more moments within a frame than the camera has)
    (one, by1), (many, by3) = (bare(compare(name, against, work=work_x, parts=n)) for n in (1, 3))
    assert by1 == [ONE, ONE] and by3 == [MANY, MANY], (name, by1, by3)
    assert one == many, (name, [key for key in one if one[key] != many[key]], [key for key in one['derived'] if one['derived'][key] != many['derived'][key]])
# not asked (the real road: variant.py sets no `parts`): ONE pass, whatever the node has, and the report says so. This test's Blender runs with four
# threads; the row is made only on a node that gives the test CPUs for two such processes at least (where the head before dealt the frames out)
NOT_ASKED = dict(parts=1, why='one process: no more were asked for (a process that reads a later part plays every frame before it first: several are no faster than one)')
CPUS = len(os.sched_getaffinity(0))
r = compare('var', work=work_x)
print('   (not asked, on a node that gives this test %d CPUs: %s)' % (CPUS, r['derived']['read']), flush=True)
assert CPUS >= 8, ('the row is not made: the node gives this test %d CPUs, not enough for two processes of four threads' % CPUS)
assert r['same'] and r['derived']['read'] == [NOT_ASKED, NOT_ASKED], r['derived']['read']
assert bare(r)[0] == bare(compare('var', work=work_x, parts=3))[0]
two, by2 = bare(compare('var', work=work_x, parts=2))                     # the right file at two processes too: the report of one pass
assert by2 == [dict(parts=2, why=None)] * 2 and two == bare(r)[0], by2
assert compare('var', work=work_x, data=False, parts=3) == compare('var', work=work_x, data=False)      # without data nothing is read in parts
# a file whose state at a frame hangs on the frames played before it is read in ONE pass, and the report says why
HANGS = ': a frame of such a file hangs on the frames played before it'
for name, why in (('x_world', 'scene Scene has a rigid body world' + HANGS), ('x_cloth', 'SET_wall has a modifier that is simulated (CLOTH)' + HANGS),
                  ('x_zone', 'SET_wall has geometry nodes with a simulation zone (nodes)' + HANGS),
                  ('x_self', 'a driver of Object "RIG_spin" reads the value it writes (pass_index)' + HANGS),
                  ('x_self_place', 'a driver of Object "SET_wall" reads the value it writes (location)' + HANGS)):
    r = compare(name, work=work_x, parts=3)                               # what the file itself says: a simulation, a driver that reads its own value
    assert r['same'] and r['derived']['read'] == [dict(parts=1, why=why), MANY], (name, r['problems'], r['derived']['read'])
# a value that an early frame sets and a later frame shows (the review's case L1: read by three processes that each went straight to their own frames, this
# wrong variant was the same shot): refused where one process reads, where two and three do, and where none is asked, with the report of one pass
(work_x / 'latch.py').write_text("""import bpy, json, sys
sc, ob = bpy.context.scene, bpy.data.objects


def now():
    g = bpy.context.evaluated_depsgraph_get()
    return [round(float(ob['RIG_spin'].evaluated_get(g).scale[2]), 4), float(ob['X_latch_a'].evaluated_get(g)['kept'])]


out = dict(saved=sc.frame_current, lie=[float(ob[n]['kept']) for n in ('X_latch_a', 'X_latch_b')])
sc.frame_set(22)
out['jump'] = now()                                 # straight to a frame behind the two: the value was never set
for f in range(1, 23):
    sc.frame_set(f)
out['played'] = now()                               # played from the first frame: set at the third, shown from the 20th
print('LATCH ' + json.dumps(out))
""")
log = blender('--disable-autoexec', work_x / 'x_latch.blend', '-P', work_x / 'latch.py')
said = json.loads(log[log.index('LATCH ') + 6:].splitlines()[0])
print('   (the latch, in Blender itself: %s; as it was built: %s)' % (said, X['x_latch']['said']), flush=True)
assert X['x_latch']['said'] == dict(simple=[True, True, True], at=[3, 20], saved=said['saved'], lie=[0.0, 0.0]) and said['saved'] not in (3, 20), X['x_latch']['said']
assert said['lie'] == [0.0, 0.0] and said['jump'] == [1.0, 0.0] and said['played'] == [1.05, 1.0], said       # (the case is made)
LATCH = 'frame 20: Object "RIG_spin" is not as in the film\'s in its own values that no channel leads (scale [2]: 1.0 against 1.0499'
seen = {}
for n in (None, 1, 3, 2):                                 # (three first: that is where the head before said `same`)
    r = refused('x_latch', LATCH, work=work_x, **(dict(parts=n) if n else {}))
    seen[n], by = bare(r)
    assert by == [NOT_ASKED if n is None else ONE if n == 1 else dict(parts=n, why=None)] * 2, (n, by)
    assert len(r['problems']) == 1 and r['problems'][0].startswith(LATCH), (n, r['problems'])
assert seen[None] == seen[1] == seen[2] == seen[3], [k for k in seen[1] if seen[1][k] != seen[3][k]]
print('   (the latch at 1, 2, 3 processes and not asked: %s)' % seen[3]['problems'], flush=True)
# four more of its kind: the ring inside one empty, of three empties, of two values of the scene, through the display size of two empties
(work_x / 'latch2.py').write_text("""import bpy, json, sys
sc, ob = bpy.context.scene, bpy.data.objects
kind = sys.argv[sys.argv.index('--') + 1]


def ring(of):
    if kind == 'one':
        return [float(of(ob['X_latch1'])[k]) for k in ('kept', 'seen')]
    if kind == 'three':
        return [float(of(ob['X_latch3_' + n])['kept']) for n in 'abc']
    if kind == 'scene':
        return [float(of(sc)[k]) for k in ('kept_a', 'kept_b')]
    return [float(of(ob['X_latchs_' + n]).empty_display_size) for n in 'ab']


def now():
    g = bpy.context.evaluated_depsgraph_get()
    return [round(float(ob['RIG_spin'].evaluated_get(g).scale[2]), 4), max(ring(lambda idb: idb.evaluated_get(g)))]


out = dict(saved=sc.frame_current, lie=ring(lambda idb: idb))
sc.frame_set(22)
out['jump'] = now()                                 # straight to a frame behind the two: the value was never set
for f in range(1, 23):
    sc.frame_set(f)
out['played'] = now()                               # played from the first frame: set at the third, shown from the 20th
print('LATCH ' + json.dumps(out))
""")
for kind, links, low in (('one', 2, 0.0), ('three', 3, 0.0), ('scene', 2, 0.0), ('size', 2, 1.0)):
    name = 'x_latch_' + kind
    log = blender('--disable-autoexec', work_x / (name + '.blend'), '-P', work_x / 'latch2.py', '--', kind)
    said = json.loads(log[log.index('LATCH ') + 6:].splitlines()[0])
    print('   (the latch of kind %s, in Blender itself: %s; as it was built: %s)' % (kind, said, X[name]['said']), flush=True)
    assert X[name]['said'] == dict(simple=[True] * (links + 1), at=[3, 20], saved=said['saved'], ring=links) and said['saved'] not in (3, 4, 20), X[name]['said']
    assert said['lie'] == [low] * links and said['jump'] == [1.0, low] and said['played'] == [1.05, low + 1], said       # (the case is made)
    more = {}
    for n in (3, None):                                       # where the head before said `same`, and the real road
        r = refused(name, LATCH, work=work_x, **(dict(parts=n) if n else {}))
        more[n], by = bare(r)
        assert by == [dict(parts=n, why=None) if n else NOT_ASKED] * 2, (name, n, by)
        assert len(r['problems']) == 1 and r['problems'][0].startswith(LATCH), (name, n, r['problems'])
    assert more[3] == more[None], (name, [k for k in more[3] if more[3][k] != more[None][k]])
print('   (four more of the latch\'s kind at 3 processes and not asked: refused as one pass refuses them)', flush=True)
# a state that hangs on the ORDER of the frames before: a second value is set at frames 8 and 9 only where a first was set at frames 3 and 4. A
# process that reads a later part plays the frames before its own in order, as one pass does; played last frame first, the second value is never
# set, the thing is nowhere taller, and three such processes would call this wrong variant the same shot
(work_x / 'latch3.py').write_text("""import bpy, json, sys
sc, ob = bpy.context.scene, bpy.data.objects
how = sys.argv[sys.argv.index('--') + 1]


def now():
    g = bpy.context.evaluated_depsgraph_get()
    return [round(float(ob['RIG_spin'].evaluated_get(g).scale[2]), 4)] + [float(ob['X_order_' + n].evaluated_get(g)['kept']) for n in ('a', 'b')]


out = dict(saved=sc.frame_current, lie=[float(ob['X_order_' + n]['kept']) for n in ('a', 'a2', 'b', 'b2')])
sc.frame_set(22)
out['jump'] = now()                                 # straight to a frame behind all of it: neither value was set
for f in (list(range(1, 23)) if how == 'order' else list(range(15, 0, -1)) + [22]):
    sc.frame_set(f)
out['played'] = now()                               # in order: both are set, taller. Frames 15 to 1 last first, then frame 22: the first alone is set
print('LATCH ' + json.dumps(out))
""")
said = {}
for how in ('order', 'back'):
    log = blender('--disable-autoexec', work_x / 'x_latch_order.blend', '-P', work_x / 'latch3.py', '--', how)
    said[how] = json.loads(log[log.index('LATCH ') + 6:].splitlines()[0])
print('   (the latch that hangs on the order, in Blender itself: %s; as it was built: %s)' % (said, X['x_latch_order']['said']), flush=True)
assert X['x_latch_order']['said'] == dict(simple=[True] * 5, at=[3, 8, 20], saved=said['order']['saved']) and said['order']['saved'] not in (3, 4, 8, 9, 20), X['x_latch_order']['said']
assert said['order'] == dict(saved=said['order']['saved'], lie=[0.0] * 4, jump=[1.0, 0.0, 0.0], played=[1.05, 1.0, 1.0]), said       # (the case is made:
assert said['back'] == dict(said['order'], played=[1.0, 1.0, 0.0]), said                    # in order it is taller; last frame first it is not)
more = {}
for n in (3, None):
    r = refused('x_latch_order', LATCH, work=work_x, **(dict(parts=n) if n else {}))
    more[n], by = bare(r)
    assert by == [dict(parts=n, why=None) if n else NOT_ASKED] * 2, (n, by)
    assert len(r['problems']) == 1 and r['problems'][0].startswith(LATCH), (n, r['problems'])
assert more[3] == more[None], [k for k in more[3] if more[3][k] != more[None][k]]
print('   (the latch that hangs on the order, at 3 processes and not asked: refused as one pass refuses it)', flush=True)
# a ring of two drivers that counts every evaluation of the file (each adds 1 to where two empties stand; where every object stands is held at a
# seam): nothing in the file says it. Every process plays the frames before its own as one pass does, so at a seam the two stand to the last bit
# where one pass stands, and the readings are joined. One evaluation more or fewer in a process, anywhere before its seam, and they are not
assert X['x_ring']['said'] == X['film_ring']['said'] == dict(simple=True), (X['x_ring']['said'], X['film_ring']['said'])
r = compare('x_ring', work=work_x, parts=3)
assert r['same'] and r['derived']['read'] == [MANY, MANY], (r['problems'], r['derived']['read'])
one, by1 = bare(compare('x_ring', work=work_x, parts=1))
assert by1 == [ONE, ONE] and bare(r)[0] == one
r = compare('x_ring', against='film_ring', work=work_x, parts=3)          # the ring in the film's file too (rule 9 evaluates that file once before it is read)
assert r['same'] and r['derived']['read'] == [MANY, MANY], (r['problems'], r['derived']['read'])
r = refused('x_curve_lens_scene', work=work_x, parts=3)                   # a second writer: nothing says what one more load plays, so one pass
assert r['derived']['read'] == [dict(parts=1, why='the search named a writer: with it nothing says that one more load of the file plays the same'), MANY]
# the join itself: the readings of three processes are the one reading; a part dropped, parts in another order, one bit at a seam: no joined reading
(root / 'join.py').write_text(r'''
import importlib.util, os, sys, tempfile
import bpy
import numpy as np
spec = importlib.util.spec_from_file_location('samecam', sys.argv[sys.argv.index('--') + 1] + '/samecam.py')
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)
rng = np.random.default_rng(7)
todo, times = list(range(3, 15)), [-0.25, 0.25]
m = 1 + len(times)
moments = [x for f in todo for x in [f] + [f + t for t in times]]
M = len(moments)


def runs(rows):                             # as played() keeps the own values: where they change
    out = []
    for i, row in enumerate(rows):
        if not out or out[-1][1] != row:
            out.append((i, row))
    return out


own = [[None, 'XYZ', [0.0, i // 7, 0.0]] for i in range(M)]
whole = dict(frames={f: dict(camera=[f, 0.5 * f], pixel=[1.0, 1.0]) for f in todo}, moments=moments, names=['a', 'b', 'thing', 'between'],
             got=[rng.random(M), rng.random(M)], rel=[rng.random((M, 4, 4))], basis=[rng.random((M, 4, 4))], own=[runs(own)],
             locals=[rng.random((M, 4, 4))], notes={'CAM': 'why'})
every = rng.random((M, 5, 16))              # where every object is, at each moment


def share(frames, first=False):             # what one process reads: these frames, after the last frame of the share before where it is not the first
    fs = frames if first else [frames[0] - 1] + frames
    a, b = todo.index(fs[0]) * m, (todo.index(fs[-1]) + 1) * m
    return dict(frames={f: whole['frames'][f] for f in fs}, moments=moments[a:b], names=list(whole['names']), notes=dict(whole['notes']),
                own=[runs(own[a:b])], every=[(moments[i], every[i].tobytes()) for f in ([] if first else fs[:1]) + fs[-1:] for i in range(todo.index(f) * m, todo.index(f) * m + m)],
                **{key: [v[a:b].copy() for v in whole[key]] for key in ('got', 'rel', 'basis', 'locals')})


deal = [todo[:4], todo[4:8], todo[8:]]
seams = [None, deal[0][-1], deal[1][-1]]
raws = lambda: [share(d, k == 0) for k, d in enumerate(deal)]
out, why = S.join(raws(), seams, todo, times)
assert why is None and list(out['frames'].items()) == list(whole['frames'].items()) and out['moments'] == moments, why
assert out['own'] == whole['own'] and out['notes'] == whole['notes'] and len(out['own'][0]) == 6
assert all(len(out[key]) == len(whole[key]) and all(a.tobytes() == b.tobytes() for a, b in zip(out[key], whole[key])) for key in ('got', 'rel', 'basis', 'locals'))
JUMP, GAP = 'frame %d reads otherwise in a second process that played the same frames before it', 'the parts did not join to every frame and every moment once and in order'


def wrong(parts, cuts=seams, word=GAP):
    out, why = S.join(parts, cuts, todo, times)
    assert out is None and why.startswith(word), why


three = raws()
wrong(three[:2], seams[:2])                                 # the last part dropped
wrong([three[0], three[2]], [None, seams[2]], JUMP % seams[2])      # the middle part dropped
wrong([three[0], three[2], three[1]], [None, seams[2], seams[1]], JUMP % seams[2])       # in another order
wrong([three[1], three[2]], seams[1:])                      # the first part dropped
wrong([three[0], three[1], share(deal[2][:-1])])            # a part that did not read its last frame
for key in ('got', 'rel', 'basis', 'locals'):               # one bit at a seam, in each thing that is read there
    for k in (1, 2):
        at = (m - 1) * (1 if key == 'got' else 16)
        bent = raws()
        flat = bent[k][key][0].reshape(-1)
        flat[at] = np.nextafter(flat[at], 2.0)
        wrong(bent, word=JUMP % seams[k])
        bent, at = raws(), m * (1 if key == 'got' else 16)  # (and one bit behind the seam is that part's own reading: joined)
        flat = bent[k][key][0].reshape(-1)
        flat[at] = np.nextafter(flat[at], 2.0)
        assert S.join(bent, seams, todo, times)[1] is None
bent = raws()
bent[1]['every'][m - 1] = (bent[1]['every'][m - 1][0], every[0].tobytes())
wrong(bent, word=JUMP % seams[1])                           # an object that nothing reads stands elsewhere at the seam
bent = raws()
bent[2]['frames'][seams[2]] = dict(bent[2]['frames'][seams[2]], pixel=[1.0, 2.0])
wrong(bent, word=JUMP % seams[2])                           # the row of the seam's frame
bent = raws()
bent[1]['own'][0][0] = (0, [None, 'XYZ', [0.0, 5, 0.0]])
wrong(bent, word=JUMP % seams[1])                           # an own value at the seam
bent = raws()
bent[1]['names'] = bent[1]['names'][::-1]
wrong(bent, word='part 2 did not read the same things')
# how the frames are dealt out: every frame once, in order, no share empty; a writer named by the search: one pass
for count, n in ((48, 3), (48, 5), (240, 8), (7, 7), (5, 100), (2, 2)):
    deal, why = S.shares(dict(writers=[]), list(range(1, count + 1)), n)
    assert why is None and [f for d in deal for f in d] == list(range(1, count + 1)) and len(deal) == min(n, count) and all(deal), (count, n, deal)
assert S.shares(dict(writers=[]), list(range(1, 49)), 1) == ([list(range(1, 49))], 'one process was asked for')
for asked in (None, 0):                                     # not asked: one pass, whatever the file and the node are
    for held in (dict(writers=[]), dict(writers=['x has a second writer'])):
        deal, why = S.shares(held, list(range(1, 49)), asked)
        assert deal == [list(range(1, 49))] and why.startswith('one process: no more were asked for'), (asked, why)
assert not hasattr(S, 'room') and not hasattr(S, 'PART')    # (nothing counts the node's CPUs and memory any more)
deal, why = S.shares(dict(writers=['x has a second writer']), list(range(1, 49)), 3)
assert deal == [list(range(1, 49))] and why.startswith('the search named a writer'), why
# a process that fails: said, nothing of it is taken, what this process read stays, and no folder of the parts is left
ROOT = sys.argv[sys.argv.index('--') + 2]
tempfile.tempdir = os.path.join(ROOT, 'parts_tmp')
os.mkdir(tempfile.tempdir)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, 'plain.blend'))
held, frames = dict(lead=[], carry=[], locals={}, moments=[], notes={}, every=[], seams=()), {}
why = S.parts(held, [[1, 2], [3, 4]], lambda f: dict(row=f), frames, dict(groups=['camera'], paths=[], times=[], moments=None,
                                                                               data=dict(sid='S1', folder=os.path.join(ROOT, 'nowhere'))))
assert why.startswith('the process that read part 2 of 2 failed (exit 1): '), why
assert frames == {1: dict(row=1), 2: dict(row=2)} and os.listdir(tempfile.tempdir) == [], (frames, os.listdir(tempfile.tempdir))
print('JOIN OK')
''')
assert 'JOIN OK' in blender('--factory-startup', '-P', root / 'join.py', '--', k, root)
print('3v. read in one pass where no more is asked; by several processes that each play the frames before their own: the same report to the last bit, '
      'a value set at an early frame and shown at a later one refused at 1, 2, 3 and where none is asked', flush=True)

# ---- 3w. the task's time (rule 11): the comparison fits it, or says by name that it does not
DEAD = work / 'DEADLINE'
DEAD.write_text(str(int(time.time()) + 3600))                           # an hour: the comparison it was, and the report says the end it was told
plain, r = compare('var'), compare('var', until=DEAD)
assert r['same'] and r['derived']['clock']['until'] == float(DEAD.read_text()) and set(r['derived']['clock']['cost']) == {'read', 'ask'}, r['derived']['clock']
assert plain['same'] and plain['derived']['clock']['until'] is None and bare(plain)[0] == bare(r)[0]
assert r['derived']['clock']['left'] == 0 == plain['derived']['clock']['left'], (r['derived']['clock'], plain['derived']['clock'])       # every frame was counted
r = compare('var', work=work_x, parts=3, until=DEAD)                    # read by three processes: this one's own share is what its clock counts
assert r['same'] and r['derived']['read'] == [MANY, MANY] and r['derived']['clock']['left'] == 0, (r['problems'], r['derived']['read'], r['derived']['clock'])
DEAD.write_text(str(int(time.time()) - 5))                              # the end has passed: refused at the third frame of the film's file, with the numbers
r = compare('var', until=DEAD)
SHORT = ('cannot be told: the comparison does not fit the time that its task has left. It is made over 12 frames at %d moments each, in two files. Still to do in this '
         'process: 21 frames to read at ' % (1 + plain['derived']['grid']['moments']))
print('   (a task whose end has passed: %s)' % r['problems'], flush=True)
assert len(r['problems']) == 1 and r['problems'][0].startswith(SHORT) and r['problems'][0].endswith(
    ' s each and 24 frames to ask as a render at a cost that is not measured yet (counted as nothing), about %s s in all; the task has no time left for it (it ends at %s, '
    'and 30 s before that are kept for what follows the last frame). The comparison is not made over fewer frames or moments instead'
    % (r['problems'][0].split(', about ')[1].split(' s in all')[0], time.strftime('%H:%M:%S', time.localtime(float(DEAD.read_text()))))), r['problems']
assert r['derived']['clock']['until'] == float(DEAD.read_text()) and set(r['derived']['clock']['cost']) == {'read'} and r['derived']['clock']['left'] == 45, r['derived']['clock']
for text, word in (('soon', 'could not convert string to float'), ('nan', 'nan is no time'), ('-7', '-7.0 is no time'), (None, 'No such file')):
    DEAD.unlink()                                                       # a file that is no time, and no file: refused, not taken for no end
    if text is not None:
        DEAD.write_text(text)
    r = compare('var', until=DEAD)
    assert len(r['problems']) == 1 and r['problems'][0].startswith('cannot be told: the end of the task could not be read (%s: ' % DEAD) and word in r['problems'][0] \
        and r['problems'][0].endswith('whether the comparison fits the time of its task is not known') and r['derived']['clock']['until'] is None, r['problems']
# a comparison that is stopped before its end leaves a report that says so. The end of the task is named as a pipe that nobody writes into: the
# comparison waits there, after its first sentence was written and before a frame is read, and is stopped
os.mkfifo(work / 'NEVER')
rep = work / 'stopped.json'
spec = dict(protect=PROTECT, data=dict(sid='S1', new=str(work / 'var.rec'), old=str(work / 'film.rec'), until=str(work / 'NEVER')))
proc = subprocess.Popen(['blender', '-b', '-t', '4', '--python-exit-code', '1', '--disable-autoexec', str(work / 'var.blend'), '-P', str(k / 'samecam.py'), '--',
                         str(work / 'film.blend'), json.dumps(spec), str(rep)], stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
try:
    left, t0 = None, time.time()
    while left is None and proc.poll() is None and time.time() - t0 < 90:
        time.sleep(0.05)
        try:
            left = json.loads(rep.read_text())
        except (OSError, ValueError):
            pass
    time.sleep(3.0)                                                     # (it goes on to the pipe and waits there)
    assert proc.poll() is None, proc.returncode
finally:
    proc.kill()
    proc.wait()
left = json.loads(rep.read_text())
print('   (a comparison that was stopped: %s)' % left['problems'], flush=True)
assert left['same'] is False and len(left['problems']) == 1 and left['problems'][0].startswith('cannot be told: the comparison had not ended when this was read (it began at ') \
    and left['problems'][0].endswith('a task that ends before the comparison does leaves this sentence') and 'derived' not in left, left
# the clock itself, with a clock of its own in place of the machine's: what is still to read and to ask is counted for both files, at what a frame of
# the pass at hand cost after its first; the reserve; nothing is held before the third frame of a pass, or without an end
(root / 'clock.py').write_text(r'''
import importlib.util, sys
spec = importlib.util.spec_from_file_location('samecam', sys.argv[sys.argv.index('--') + 1] + '/samecam.py')
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)
ROOT = sys.argv[sys.argv.index('--') + 2]
real, now = S.time.time, [1000.0]
S.time.time = lambda: now[0]
NEW, FILM = S.SIDES
END = S.time.strftime('%H:%M:%S', S.time.localtime(2000.0))
with open(ROOT + '/END', 'w') as f:
    f.write('2000')


def clock(path=ROOT + '/END'):
    now[0] = 1000.0
    c = S.Clock(path)
    c.size = 'SIZE. '
    c.plan('ask', FILM, 10)
    c.plan('ask', NEW, 10)
    return c


def frames(c, n, each):
    for i in range(n):
        now[0] += each
        try:
            c.frame()
        except S.Refused as e:
            return i + 1, e.args[0]
    return None


# 20 s a frame to read: at the third frame 7 + 10 frames are left, 340 s of the 910 the task has: it fits, to the last frame
c = clock()
assert c.end == 2000.0 and c.unread is None
c.begin('read', FILM, 10, NEW)
assert frames(c, 10, 20.0) is None and c.cost == dict(read=20.0) and c.left == {('ask', FILM): 10, ('ask', NEW): 10, ('read', FILM): 0, ('read', NEW): 10}, (c.cost, c.left)
# 30 s a frame to ask: nothing is held at its first two frames; at the third (1290 s) 7 + 10 frames are left to ask, 510 s, and 10 to read, 200 s:
# 710 s against the 680 that are left less the reserve
c.begin('ask', FILM, 10)
assert frames(c, 2, 30.0) is None
SAID = ('cannot be told: the comparison does not fit the time that its task has left. SIZE. Still to do in this process: 10 frames to read at 20.00 s each and '
        '17 frames to ask as a render at 30.00 s each, about 710 s in all; the task has 680 s left for it (it ends at %s, and 30 s before that are kept for '
        'what follows the last frame). The comparison is not made over fewer frames or moments instead' % END)
got = frames(c, 1, 30.0)
assert got == (1, [SAID]), got
assert c.record() == dict(until=2000.0, began=1000.0, took=290.0, cost=dict(read=20.0, ask=30.0), left=27), c.record()
# at 28 s a frame to ask it fits there (17 x 28 + 200 = 676 s against 686), and to the last frame that is asked of the film's file
c = clock()
c.begin('read', FILM, 10, NEW)
frames(c, 10, 20.0)
c.begin('ask', FILM, 10)
assert frames(c, 3, 28.0) is None and c.left[('ask', FILM)] == 7
# the new file is read slower than the film's was: its own cost counts from its second frame on (40 s: 7 x 40 + 10 x 28 = 560 against 2000 - 30 - 1600)
assert frames(c, 7, 28.0) is None
c.begin('read', NEW, 10)
got = frames(c, 10, 40.0)
assert got is not None and got[0] == 3 and ' 7 frames to read at 40.00 s each and 10 frames to ask as a render at 28.00 s each, about 560 s in all; the task has 370 s left ' in got[1][0], got
# a pass that gets slower after its third frame is refused at the frame where it no longer fits (80 s a frame by then: 16 x 80 against 710)
c = clock()
c.begin('read', FILM, 10, NEW)
assert frames(c, 3, 20.0) is None
got = frames(c, 7, 200.0)
assert got is not None and got[0] == 1 and ' 16 frames to read at 80.00 s each ' in got[1][0] and ', about 1280 s in all; the task has 710 s left ' in got[1][0], got
# a process that waits for the others while its own share is read: refused when the time is over, and it says what it waits for
c = clock()
c.begin('read', FILM, 4, NEW)
frames(c, 4, 1.0)
c.left[('read', NEW)] = c.left[('ask', FILM)] = c.left[('ask', NEW)] = 0
c.check(waits='; it waits for X')
now[0] = 1971.0
try:
    c.check(waits='; it waits for X')
    got = None
except S.Refused as e:
    got = e.args[0][0]
assert got and ', about 0 s in all; it waits for X; the task has no time left for it (it ends at ' in got, got
# without an end nothing is held, whatever a frame costs; a file that is no time leaves its sentence
c = clock(None)
c.begin('read', FILM, 10, NEW)
assert c.end is None and frames(c, 10, 5000.0) is None and c.record()['until'] is None
for text in ('soon', 'inf', '0'):
    with open(ROOT + '/BAD', 'w') as f:
        f.write(text)
    c = clock(ROOT + '/BAD')
    assert c.end is None and c.unread.startswith('cannot be told: the end of the task could not be read (%s/BAD: ' % ROOT), (text, c.unread)
# while a file is asked as a render: its first three frames are asked by themselves, and a refusal at the third is raised there, before the others
# are asked, with the file left as it was found (every frame that is asked costs 30 s of this clock)
import os, tempfile
import bpy
sc, hits, jobs = bpy.context.scene, [], []
bpy.app.handlers.render_pre.append(lambda scene, *a: hits.append(scene.frame_current))
bpy.app.handlers.render_init.append(lambda *a: jobs.append(1))


class Slow(S.Clock):
    def frame(self):
        now[0] += 30.0
        S.Clock.frame(self)


now[0] = 1000.0
c = Slow(ROOT + '/END')
c.plan('ask', NEW, 40)
state = lambda: (sc.render.engine, sc.frame_start, sc.frame_end, sc.frame_current, sc.render.resolution_percentage, sc.render.filepath, sc.render.use_compositing)
was = state()
try:
    S.by_velocity(sc, range(1, 13), None, (c, FILM))
    got = None
except S.Refused as e:
    got = e.args[0][0]
assert got and (' 0 frames to read at a cost that is not measured yet (counted as nothing) and 49 frames to ask as a render at 30.00 s each, about 1470 s in all; '
                'the task has 880 s left ') in got, got
assert hits == [1, 2, 3] and len(jobs) == 1 and state() == was and not hasattr(bpy.types, 'C2V_SAMECAM_ASK'), (hits, jobs, state(), was)
# ... and a refusal at a later frame ends the asking at that frame: 4 s a frame fit to the fifth frame (35 x 4 = 140 s against 950), the sixth
# takes 900 s, and the frames after it are not asked


class Stall(S.Clock):
    def frame(self):
        now[0] += 4.0 if self.at[1] < 5 else 900.0
        S.Clock.frame(self)


del hits[:], jobs[:]
now[0] = 1000.0
c = Stall(ROOT + '/END')
c.plan('ask', NEW, 28)
try:
    S.by_velocity(sc, range(1, 13), None, (c, FILM))
    got = None
except S.Refused as e:
    got = e.args[0][0]
assert got and ' 34 frames to ask as a render at 183.20 s each, about 6229 s in all; the task has 50 s left for it ' in got, got
assert hits == [1, 2, 3, 4, 5, 6] and len(jobs) == 2 and state() == was and not hasattr(bpy.types, 'C2V_SAMECAM_ASK'), (hits, jobs, state(), was)


class Count(S.Clock):
    calls = 0

    def frame(self):
        self.calls += 1
        S.Clock.frame(self)


# told no end, the frames are asked in one go; and a frame counts once on the clock though two view layers are rendered of it
sc.view_layers.new('Two')
del hits[:], jobs[:]
c = Count(None)
assert S.by_velocity(sc, range(1, 13), None, (c, FILM)) == [] and hits == list(range(1, 13)) and len(jobs) == 1 and c.calls == 12 and c.record()['left'] == 0, (hits, jobs, c.calls)
del hits[:], jobs[:]
now[0] = 1000.0
c = Count(ROOT + '/END')                                 # (with an end that it fits: the first three by themselves, then the others)
assert S.by_velocity(sc, range(1, 13), None, (c, FILM)) == [] and hits == list(range(1, 13)) and len(jobs) == 2 and c.calls == 12, (hits, jobs, c.calls)
# while it waits for the processes that read the other parts: the other process never ends (its contract is a pipe that nobody writes into) and the
# task's time is over: refused, the process is stopped and the folder of the parts is removed
blocked = os.path.join(ROOT, 'blocked')
os.mkdir(blocked)
os.mkfifo(os.path.join(blocked, 'contracts.json'))
tempfile.tempdir = os.path.join(ROOT, 'clock_tmp')
os.mkdir(tempfile.tempdir)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, 'clock.blend'))
now[0] = 5000.0
c = S.Clock(ROOT + '/END')
held, read = dict(lead=[], carry=[], locals={}, moments=[], notes={}, every=[], seams=()), {}
try:
    S.parts(held, [[1, 2], [3, 4]], lambda f: dict(row=f), read, dict(groups=['camera'], paths=[], times=[], moments=None, data=dict(sid='S1', folder=blocked)), c)
    got = None
except S.Refused as e:
    got = e.args[0][0]
assert got and '; it waits for the process that reads part 2 of 2 of the file; the task has no time left for it (it ends at ' in got, got
assert read == {1: dict(row=1), 2: dict(row=2)} and os.listdir(tempfile.tempdir) == [], (read, os.listdir(tempfile.tempdir))
# an error of the render itself stays an error while a file is asked (the scene has no camera left to render by; a refusal of rule 11 is the
# only error that is taken for the end of the asking), and the file is left as it was found
sc.camera = None
for o in [o for o in bpy.data.objects if o.type == 'CAMERA']:
    bpy.data.objects.remove(o)
now[0] = 1000.0
was = state()
try:
    S.by_velocity(sc, range(1, 13), None, (Count(ROOT + '/END'), FILM))
    got = None
except RuntimeError as e:
    got = str(e)
assert got and 'amera' in got and state() == was and not hasattr(bpy.types, 'C2V_SAMECAM_ASK'), (got, state(), was)
# (Blender ends a session in the background with an error code when its last render was broken off: the scene gets a camera again and is asked
# once more, whole, which also shows that the asking works again after an error)
again = bpy.data.objects.new('CAM_again', bpy.data.cameras.new('CAM_again'))
sc.collection.objects.link(again)
sc.camera = again
del hits[:]
assert S.by_velocity(sc, range(1, 4)) == [] and hits == [1, 2, 3], hits
print('CLOCK OK')
''')
assert 'CLOCK OK' in blender('--factory-startup', '-P', root / 'clock.py', '--', k, root)
print('3w. the task\'s time: with an end far off the comparison it was; refused by name with the numbers where it does not fit; a stopped one leaves its sentence', flush=True)
print('ok')
