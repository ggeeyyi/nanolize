# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Is this the same shot through the same camera? Reads, frame by frame, what a view or a version of a shot must
not change, and compares two readings.

As a module (meshview.py: the open file before and after it was changed):

    before = samecam.read(scene, groups, paths)
    ...
    problems = samecam.differ(before, samecam.read(scene, groups, paths))          # [] = the same

As a program (variant.py: a shot built again with another setting, against the file the film was rendered from):

    blender -b --disable-autoexec NEW.blend --python-exit-code 1 -P samecam.py -- LOCKED.blend SPEC REPORT.json

    SPEC  JSON: {"protect": ["camera", "shutter", "focus", "scene.render.fps", ...], "tolerance": 1e-6,
                 "frames": [FIRST, LAST], "resize": [W, H]}

    blender ... NEW.blend ... -P samecam.py -- --part JOB.json      (one of several processes that read one file:
                                                                     started by parts(), never by hand)

The report says `same` and lists every difference, and names the file it compared with by its digest
(`against_sha256`); the exit code is 1 when the two differ (or cannot be read).
With `resize`, a NEW.blend that is the same shot is saved again in its place at that size (the same shape of
picture): a version asked for smaller than the film is the film's build, rendered smaller. The report then has
`resized`, `was` and the file's new `blend_sha256`.

What is read is what kit/lookpass.py protects: the groups `camera`, `shutter` (motion blur of the scene, and which
objects take part in it, for the objects both files have: another setting may add or remove objects), `aperture`,
`focus`, and data paths `scene.<path>`, `camera.<path>`, `world.<path>`. `camera` is always compared: where it is,
its lens, shift, sensor and clipping, the shape of a pixel, the kind of a panoramic lens with its angles and the
numbers of a bent one. The frame range and the frame rate are part of every reading: a shot of another length is
another shot.

Every frame is read (`frames` in the SPEC, or frames= of read(), names a stretch of them; `most` asks for a sample
and is there for a quick look only). With motion blur on, the camera is also read at the moments within each frame
at which the renderer reads it (the two ends of the exposure and the steps between them): a key between two
frames that moves the camera while the shutter is open changes the picture. Numbers are compared with an absolute
tolerance, also far from the origin.

What a frame costs to read: a scene that moves its whole set every frame (wind in ten thousand trees) is slow to
step through, and a take has a thousand frames. So the camera is read in a scene that holds the camera alone, where
a step costs what the camera's own motion costs; what belongs to the scene and its world is read once when neither
is animated. At a few frames the camera is read both ways, and if the two do not agree to the last bit, or the
scene is animated, or a marker changes the camera, every frame is read in the whole scene. `how` in a reading says
which it was.

A shot built on other motion data than the film's (variant.py: a setting that says `"data": true`, in a scene
whose config has `variant_derived`). The SPEC then has `"data": {"sid": SHOT, "new": FOLDER, "old": FOLDER}`: the
folders that hold contracts.json, data/ and preview/build_report.json of the new file and of the film's (and
`"until"`: the file that holds the end of the task, rule 11). In a scene
led by data the kit derives two kinds of value from the data (kit/channels.py, bind_shot): the motion steps of
what hangs on a bound channel, and the properties the bound channels are keyed on, with the place of whatever
hangs on them. A variant with other data cannot have the film's numbers there. So, and only there, a value the kit
derives is held to the kit's own derivation for the file's own data instead of to the film's number (derive()):

1. motion steps of an object. A number is taken for the kit's only where the record of the kit's own writing says
   so: the build's report beside the file (preview/build_report.json: the shot's `data.steps`, what bind_shot
   says it raised, and to what) names the object and the file still has that number. That a number equals what
   some data needs proves nothing. Then (steps_rule), with the two flags equal:
     the kit wrote both numbers                    the new one must be what the new data needs: it passes;
     the kit wrote the new one, not the film's     the film shows the author's own number: it must be lower
                                                   (the kit raises, and only what is lower than the need);
     the kit wrote the film's, not the new one     the author's own number is under the film's and on no record:
                                                   the new one must be what the new data needs, and lower;
     the kit wrote neither                         the author's number in both: the film's, as always.
   A file whose record is missing is refused. Every object whose number differs from the film's and passes is
   written into the report with its numbers (`derived.steps`). The flags are compared with the film's, always.
2. the place of the camera and of the object the focus follows: where every object from it up to the root hangs
   plainly (PLAIN below) and a bound channel drives a component of one of them, the place is read as the own
   values of every object on that way (parent inverse, rotation mode, location, rotation, scale, delta transform,
   at every frame and every moment of the exposure) with each bound component replaced by the name of its
   channel, and these are compared with the film's: the thing sits on its carrier as in the film, and the same
   channels carry it. A way that is not plain is read as the world matrix, as always, and differs when the data
   moves it. A number of the lens or of the depth of field that a channel is bound to is read as that channel.
3. the new file must obey the three rules of the kit's lock with its own data (channels.lock: the bound curves are
   that data at every step, what rides still rides, the steps are at least what the data needs). A file that
   fails one, or a comparison in which they were not run, is never `same`.
4. a component that a channel leads is not compared with nothing: in each of the two files it must be that file's
   data, and nothing else may write it.
   a. One writer (second_writers(), read from the file, nothing is played): every datablock of the file is
      searched for an F-curve (its action, its NLA strips) or a driver whose path, followed from that datablock
      (through pointers too: `data.lens` from the object, `camera.parent.location` from the scene), ends at a
      led component. The binding is the one curve of the component in its own datablock under its own path;
      anything more is a second writer and is refused whatever it writes, also the same numbers: which of two
      writers Blender takes differs from one load of the file to the next. A constraint or a rigid body on a thing whose place a
      channel leads is refused the same way (switched on or not; for a led bone also an IK chain solved from a
      bone below it). A path that cannot be followed, or a driver whose expression runs Python, in or into a
      datablock that owns a led component: it cannot be told what it writes, and that is a refusal too. Another
      value of a thing the data leads, of the camera, or of an object on the camera's or the focus target's way
      to the root may be written from its own datablock only: a curve or a driver of another datablock that
      reaches it is refused for the same reason (Blender orders nothing between the two). What hangs a led
      thing on a parent is not a writer: it is listed (`derived.hang`), and compared with the film's wherever
      rule 2 reads a place.
   b. As the file plays (played()): at every frame that is compared, and at every moment within it at which
      anything of the two files is rendered (moments_of()), each led component is read from the evaluated file
      and must be the data at that time within the kit's own tolerance for a bound value (channels.tolerance, as
      channels.lock uses it at its three frames). A moment at which it is not is named with the component, the
      two values and the writers found for it. With led components the whole scene is stepped at every frame
      (not the camera alone).
      The moments: Cycles reads an object with motion steps s at 2 ** s + 1 moments spread evenly over the
      exposure, and the moments of fewer steps are among those of more. So both files are read at the moments
      of the largest motion steps that any object of either file has whose motion blur is on (the camera and
      what is hidden from the render too; 7 at most: 129 moments), over each file's own exposure, as the settings
      stand in the two files (a led file in which one of them is animated is refused: 7). The camera's
      own row is read at the camera's own moments, as without `data`. A thing on a led carrier is rendered at
      its own moments, not at the camera's: a carrier that is off between the camera's moments changes the
      picture where such a thing has more steps than the camera.
   c. Carried as in the film (carried()): the place of a led thing in the world cannot be the film's where the
      data differs, but everything in it that is not the data can. For every object or bone with a led place that
      both files have, at every frame that is compared and every moment of b: its place as the file
      plays (evaluated: parents, constraints, drivers, whatever moves what it hangs on), taken on the next thing
      above it that data leads, or in the world where there is none, must be where the film's carrier puts this
      file's own values (the film's place of the thing times the inverse of its own basis there, times its own
      basis here), within the kit's tolerance (channels.tolerance of that place over the shot); and its own
      values that no channel leads (parent inverse, rotation mode, location, rotation, scale, delta transform)
      must be the film's (the SPEC's tolerance). A chain of led joints passes; a parent that no data leads and
      that stands as in the film passes and is listed (`derived.hang`); one that this file moves is refused
      with the frame, the thing, the two places and the first thing on its way whose own place differs. A thing
      that hangs under another led thing than in the film's is refused. A moment at which the film's own basis
      of the thing has no size cannot be read and is counted (`derived.carried.unread`). A thing with a led
      place that one of the two files alone has is refused by name (`derived.carried.only`): nothing holds it
      to anything in the other file.
5. the two contracts lay the data on the file the same way (contracts(), before anything of the files is read):
   the same channels by name, each with the same `kind`, `to`, `bone`, `path` and `index`; the same `program`,
   `rate`, `handle`, `no_noise` and `rides`; the same shots with the same frames, led by the data or not alike.
   Only the values in the two data folders may differ (and text for people: `what`, `events`). A channel that
   one contract alone declares, in either direction, or one that is bound otherwise, is refused with the
   channel, the key and the side, and the comparison ends there: each file obeys its own contract, and two
   files that obey different contracts are not the same shot on other data. This is read by the comparison
   itself, so it holds at any size a variant is made at.
6. both files are rendered by Cycles: the moments of 4b are those at which Cycles reads a thing. A led file
   that another renderer renders is refused with the renderer's name (`derived.engine`): at which moments that
   one reads what the data leads is not known to the kit, and what cannot be told is never the same.
7. nothing in either file animates WHICH moments of a frame Cycles reads (moment_writers(), read from the file
   before a frame of either file is read). The moments of 4b are taken once from the settings as they stand
   (blur()) and are one set for all frames. They follow from the length of the exposure, the motion blur switch
   and the position of the shutter of a scene, from the motion blur switch of a view layer, its vector pass and
   whether it is rendered, and from the motion steps, the motion blur switch and the deformation motion switch
   of every object (the camera's too); the shutter curve of a scene weighs them. A led
   file in which an F-curve (an action, an NLA strip) or a driver of any datablock, by any path, switched on or
   not, whatever it holds or reads, writes one of these (or a value of such a name by a path that cannot be
   followed to a thing of the file) is refused by name with "cannot be told" (`derived.animated`), whether it is
   the new file or the film's, also when both do it alike: Cycles may then read a frame at other moments than
   the ones that are read here. (Taking the moments frame by frame would turn this refusal into a reading; the
   kit does not do it. Blender 4.5.17 lets nobody key or drive the switch of the render and plays no curve made
   by hand under it: it is refused all the same.) And a led file in which a view layer is rendered with its
   vector pass on and without motion blur (the switch of the render or its own is off) is refused by name with
   "cannot be told" (outside(), `derived.outside`): Cycles then reads the frame before and the frame after
   every frame, and the frame before the first and the one after the last are not among the frames compared.
8. what else says at which moments Cycles reads a frame, or how it weighs them, and is in no row of a frame, is
   the same plain value in both files (exposed(), read from the two files before a frame is read): the motion
   blur switch of every view layer that is rendered (where it is off Cycles reads a frame at its own time
   alone) and its vector pass, which view layers are rendered, the one layer a render from the interface is
   held to, time remapping, the frame step, and, where the shutter is protected, the shutter curve as Cycles
   samples it. A difference is refused by name (`derived.exposed`), on other data and on the film's, led or
   not. Where a switch is off in both files the moments of 4b are read all the same: that is more than Cycles
   reads, never less. And where another object is the scene's camera in one of the files, or the camera is not
   among the scene's objects, its motion steps and its two switches are held to the other file's camera's by
   themselves (differ()); a camera that changes inside the shot is refused as it always was.
9. everything that data leads is in what the comparison plays (unplayed(), read from each file before a frame
   is read). A file is played through ONE view layer (layer_of()): the one its window stood at when it was
   saved, which is what Blender hands a script of a file that it opens without an interface. A thing that this
   layer does not play (an object that only another layer holds and that nothing of this layer needs; a
   datablock that nothing of this layer uses) is moved by nothing there: what is read of it is the value that
   stands in the file, not what a render of its own layer shows. A led file in which a channel leads such a
   thing is refused by name with "cannot be told" (`derived.unplayed`), whether it is the new file or the
   film's, with the thing, the channel and the layer that is played (`derived.layer` names it for each file in
   every report). Not held: a thing that NO channel leads and that only another layer holds has its place
   compared in no layer (limit e).
10. what weighs a velocity is the same in both files (weighed(), read with the asking of limit b at every frame
   that is compared, as a render is handed the file): of a volume that is blurred along a velocity grid its
   `velocity_scale` and `velocity_unit`; of a mesh sequence cache the modifier's `velocity_scale` and its cache
   file's `velocity_name` and `velocity_unit`. For a thing that both files have, a difference at any frame is
   refused by name with the first frame and the two values; what was read is in the report of each file
   (`derived.weighed`). The velocity itself is not read (limit b), a thing that one file alone has is named
   and not held, and a file whose motion blur is off is not asked.
11. the comparison fits the time of its task, or says by name that it does not (Clock). `"until": FILE` in
   `data` names the file into which the node wrote the end of the task (variant.py: DEADLINE in the work
   folder). Rule 4 costs the frames by the moments of 4b in each of two files, and limit b's asking a render of
   every frame of each. From the third frame of every such pass on, and after every frame, what this process
   still has to read and to ask, at what a frame of the pass at hand has cost, is held against the time that
   is left (less 30 seconds for what follows the last frame). Where it does not fit, the comparison is refused
   there with "cannot be told" and the numbers: the frames and moments, what is still to do, what a frame
   costs, the time that is left. It is never made over fewer frames or moments instead, and it never passes. A
   file named that cannot be read as a time is refused too. Before the first frame the report already says, in
   one sentence, that the comparison had not ended: a task that is stopped at its end, which the estimate did
   not foresee, leaves that sentence and not a missing report. Without `until` no end is held (`derived.clock`
   says what was read, when the comparison began, how long it took, what a frame cost and how many frames were
   still to do: none, in a comparison that was made).
Everything else is compared with the film's exactly as without `data`. The report has `derived`: the rules, the
channels, the objects of 1, how the camera and the focus were read in each file, what 4 found in each file
(`writers`, `off`, `played`: components, places and moments read, `hang`, `record`), what 4c compared (`carried`:
things, moments, unread, only: led things one file alone has), what 5 found (`contracts`), the renderer of each
file (`engine`), the moments (`grid`: the largest motion steps of each file, the camera's, how many objects have
more than the camera, the moments read within a frame), and how many differences there are in all
(`differences`: objects, values of a frame, and led: sentences of 4; `problems` names the first twelve), what
7 found in each file (`animated`, `outside`: nothing, in a report that says `same`), what 8 read in each
(`exposed`), what 9 found in each (`unplayed`: nothing, in a report that says `same`; `layer`: the view layer
each file was played through), what 10 read in each (`weighed`), what 11 knew (`clock`), and by how many
processes each file was read (`read`).

Who reads a file on its own data. Rule 4 steps the whole scene at every frame and every moment of 4b, in both
files: that is what finds a writer between frames, and it costs what the scene costs to step. A file is read in
ONE pass, frame after frame, by one process: what a file holds at a frame may hang on every frame played before
it (a value that a ring of drivers keeps, the state of a solver), in ways no reading of the file can list, and
only playing it shows them. `derived.read` says by how many processes each file was read and why.
`"parts": N` in the SPEC asks for N processes (tests and measurements; variant.py sets none): each loads the
file itself (shares(), parts()); the first reads the first share; every other plays the shot from its first
frame as one pass plays it, by the reading itself, keeps nothing of that, and then reads the last frame of the
share before its own (a seam) and its own share. So each process stands, at its seam, where one pass stands
there, and the last of them does a whole pass: several processes are no faster than one. Their readings are
taken for one (join()) only if at every seam the two processes read the same to the last bit: the row of the
frame, every led component, every place and own value of 4c at every moment of the frame, and where every object
of the scene is in the world. The report is then the report of one pass, bit for bit. Also where N are asked, a
file is read in ONE pass when
  - the search of 4a named a writer or something it cannot tell: what a load of such a file plays is not
    determined by the file, so a second load proves nothing about the first;
  - the file says that a frame hangs on the frames before it (in_order()): a rigid body world, a cloth, soft
    body, fluid, dynamic paint or particle modifier (baked or not), a simulation zone in geometry nodes, a driver
    that reads the value it writes (several loads of such a file would share a cache);
  - a seam differs: two processes that played the same frames did not read the same (what the file plays is
    then not determined by the file). This process has by then read the first share in order and reads on, which
    is the one pass.
Every process begins a reading the same way: the open file is evaluated once where it was saved, the lock's rules
are asked of it (they play it at a few frames), and then it is played.

What is not read, with `data` (the limits; none of them is a tolerance):
  a. what a file does between two moments of 4b. Cycles reads nothing there either (the branch's notes show it
     by rendering on the installed Blender: a change that lives between two moments of the largest steps
     renders as the file without it).
  b. what Cycles blurs along a velocity it finds on a thing, and not by what the file plays at the moments of
     the exposure: an attribute named `velocity` on a mesh, on a point cloud or on curves, or a velocity grid of
     a volume, on the thing's own data or on what its node tree or its instancing hands a renderer. Each file is
     asked as a render is handed it, at every frame that is compared, and every such thing is named for that
     file with the kind of data and the frames (`derived.velocity`), beside every fluid domain and every cache
     of a file by its modifier; none of them is refused, and a file whose motion blur is switched off or whose
     exposure has no length is not asked (by_velocity()): a reader of `same` sees what was not read.
  c. frames outside the frames that are compared.
  d. what the search for a second writer does not read (second_writers()): Python that runs from a handler or a
     script of the file, a writer outside the open file's datablocks.
  e. what only another view layer than the one played holds, where no channel leads it (rule 9): its place is
     compared in no layer, also where that other layer is rendered.

PLAIN: an object hangs plainly when its place is its own values on its parent's place and nothing else: no parent
or a parent of type OBJECT that is not a curve with a path, no constraint (switched on or not), no driver on the
object, no rigid body. A constraint (a follow-path too), a driver, a rigid body, a bone parent, a vertex parent
or a curve path each make the way not plain."""
import hashlib
import json
import math
import os
import pickle
import re
import shutil
import subprocess
import sys
import tempfile
import time

import bpy
import numpy as np

GROUPS = ('camera', 'shutter', 'aperture', 'focus')
MOST = 0                                            # every frame
PROBES = 6                                          # frames at which the camera alone is checked against the whole scene
STEPS_MOST = 3                                      # motion steps of the camera that are followed (2 ** 3 intervals)
STEPS_ALL = 7                                       # the most motion steps an object can have (Cycles: 2 ** 7 + 1 moments of an exposure)
ENGINE = 'CYCLES'                                   # the renderer whose moments of an exposure the kit knows (moments_of)
MOMENTS = {'RenderSettings': {'motion_blur_shutter': 'the length of the exposure', 'use_motion_blur': 'the motion blur switch of the render',
                              'motion_blur_position': 'the position of the shutter'},
           'ViewLayer': {'use_motion_blur': 'the motion blur switch', 'use_pass_vector': 'the vector pass', 'use': 'the rendering switch'},
           'CyclesObjectSettings': {'motion_steps': 'the number of motion steps', 'use_motion_blur': 'the motion blur switch',
                                    'use_deform_motion': 'the deformation motion switch'}}
# what sets WHICH moments of a frame Cycles reads a file at (rule 7), by the kind of thing that holds it: what blur() reads once
SHUTTER_CURVE = 'render.motion_blur_shutter_curve'  # ... and every path that begins so, or goes on so behind a pointer (how the moments are weighed)
BINDS = ('kind', 'to', 'bone', 'path', 'index')     # what binds a channel of a contract to the file
BLOCK = ('program', 'rate', 'handle', 'no_noise', 'rides')      # what else of a contract's block `data` says how the data is laid on the file
TMP = 'SAMECAM_ALONE'
HELD = 'held by the data'                           # the first entry of a place that is read as own values (place())
RULES = ('data_match_ok', 'data_noise_ok', 'data_sampling_ok')      # the rules of the kit's lock for a data-led shot
RECORD = ('preview', 'build_report.json')           # the build's own report, beside contracts.json and data/
PLACE = ('location', 'rotation_euler', 'rotation_quaternion', 'rotation_axis_angle', 'scale')      # what a constraint or a rigid body overrides
SIMULATED = ('CLOTH', 'SOFT_BODY', 'FLUID', 'DYNAMIC_PAINT', 'PARTICLE_SYSTEM')      # modifiers whose state at a frame comes from the frame before
ZONES = ('GeometryNodeSimulationInput', 'GeometryNodeSimulationOutput')
FIRST = 3                                           # frames of a pass after which its cost is held against the task's time (the first one loads: not counted)
RESERVE = 30.0                                      # seconds before the task's end that are kept for what follows the last frame: the differences, the report, a resize
SIDES = ('the file', 'the film\'s file')            # the two files, as the sentences call them


def plain(v):
    """A value as plain numbers and texts."""
    if isinstance(v, (bool, int, float, str)) or v is None:
        return v
    try:
        return [plain(x) for x in v]
    except TypeError:
        return repr(v)


def split(protect):
    """A protection list as (groups, data paths); `camera` is always among the groups. ValueError for an entry that is
    neither."""
    groups, paths = ['camera'], []
    for e in protect or []:
        if e in GROUPS:
            if e not in groups:
                groups.append(e)
        elif isinstance(e, str) and '.' in e and e.split('.')[0] in ('scene', 'camera', 'world'):
            if e not in paths:
                paths.append(e)
        else:
            raise ValueError('not a protectable value: %r' % (e,))
    return groups, paths


def frames_of(scene, most=MOST, frames=None):
    a, b = scene.frame_start, scene.frame_end
    if frames:                                      # a stretch of the shot: [first, last]
        a, b = max(a, int(frames[0])), min(b, int(frames[-1]))
    n = b - a + 1
    if n <= most or most < 2:
        return list(range(a, b + 1))
    return sorted({a + round(i * (n - 1) / (most - 1)) for i in range(most)})


def animated(block):
    ad = getattr(block, 'animation_data', None) if block is not None else None
    return bool(ad and (ad.action or len(ad.drivers) or len(ad.nla_tracks)))


def exposure(scene, cam):
    """The moments within a frame, as parts of a frame from its own time, at which the renderer reads the camera
    besides the frame itself. [] without motion blur."""
    r = scene.render
    if not r.use_motion_blur or r.motion_blur_shutter <= 0:
        return []
    length = float(r.motion_blur_shutter)
    first = {'CENTER': -length / 2, 'START': 0.0, 'END': -length}.get(r.motion_blur_position, -length / 2)
    parts = 2 ** max(1, min(STEPS_MOST, int(getattr(cam.cycles, 'motion_steps', 1))))
    return [t for t in (first + length * i / parts for i in range(parts + 1)) if abs(t) > 1e-9]


VELOCITY_GRIDS = ('velocity', 'velocity_x', 'velocity_y', 'velocity_z')      # the grids of a volume that Cycles takes for a velocity by their own names
ASKED = ('engine', 'use_compositing', 'use_sequencer', 'use_border', 'filepath', 'resolution_percentage')     # what by_velocity() changes of the render's settings
ASKED_SCENE = ('frame_start', 'frame_end', 'frame_step')        # ... and of the scene's, while it asks; each is put back and read back


def velocity_on(data):
    """What a datablock that a renderer is handed carries for Cycles to blur a thing along, as a phrase; None where
    it carries nothing of the kind. An attribute named `velocity` (on a mesh, a point cloud or curves; whatever its
    domain and type), or a grid of a volume that is named `velocity`, `velocity_x`, `velocity_y`, `velocity_z` or as
    the volume's own settings name its velocity grids (the volume's grids are loaded for the frame the file is at)."""
    kind = data.bl_rna.identifier
    if kind == 'Volume':
        if not data.grids.is_loaded:
            data.grids.load()
        there = {g.name for g in data.grids}
        names = set(VELOCITY_GRIDS) | {data.velocity_grid, data.velocity_x_grid, data.velocity_y_grid, data.velocity_z_grid}
        hit = sorted(there & (names - {''}))
        return 'Volume with the grid%s %s' % ('s' if len(hit) > 1 else '', ', '.join(hit)) if hit else None
    names = getattr(data, 'attributes', None)
    a = names.get('velocity') if names is not None else None
    return '%s with an attribute named velocity (%s, %s)' % (kind, a.domain, a.data_type) if a is not None else None


def handed(graph):
    """{thing of the file: {phrase}} for everything that the depsgraph hands a renderer now and that carries a
    velocity (velocity_on()): the thing's own data as it is evaluated, and what a node tree or an instancing of
    the thing makes beside it (points, curves, instances of a mesh, of an object, of a collection), held to the
    thing of the file that it comes from. The thing's own motion blur switch and deformation motion switch are
    said where one is off, as they are handed (Cycles blurs a volume along its velocity whatever they say)."""
    out = {}
    for inst in graph.object_instances:
        ob = inst.object
        what = velocity_on(ob.data) if ob.data is not None else None
        if what is None:
            continue
        top = inst.parent if inst.is_instance and inst.parent is not None else ob
        src = top.original if top.original is not None else top
        if inst.is_instance:
            what += ' on what it makes or instances' + (' (%s)' % called(ob.original) if ob.original is not None and ob.original.name_full != src.name_full else '')
        off = [text for text, on in (('motion blur', top.cycles.use_motion_blur), ('deformation motion', top.cycles.use_deform_motion)) if not on]
        out.setdefault(called(src), set()).add(what + (' (its own %s switched off)' % ' and '.join(off) if off else ''))
    return out


def weighed(graph):
    """{thing of the file: {what: value}}: the plain values by which a velocity is weighed (rule 10), as the
    depsgraph hands them to a renderer now. Of a volume with a velocity grid (velocity_on()): its `velocity_scale`
    and `velocity_unit`, which Cycles reads when it takes the grid. Of a mesh sequence cache: the modifier's
    `velocity_scale` and its cache file's `velocity_name` and `velocity_unit`, by which Blender makes the
    attribute that Cycles blurs along (whether the cache hands a velocity now or not: a scale of 0 or a name
    the file does not have takes it away). Held to the thing of the file that it comes from, as handed()."""
    out = {}
    for inst in graph.object_instances:
        ob, how = inst.object, {}
        if ob.data is not None and ob.data.bl_rna.identifier == 'Volume' and velocity_on(ob.data) is not None:
            how.update({'velocity_scale of its volume': float(ob.data.velocity_scale), 'velocity_unit of its volume': str(ob.data.velocity_unit)})
        for m in ob.modifiers:
            if m.type == 'MESH_SEQUENCE_CACHE':
                how['velocity_scale of modifier %s' % m.name] = float(m.velocity_scale)
                if m.cache_file is not None:
                    how.update({'velocity_name of the cache file of modifier %s' % m.name: str(m.cache_file.velocity_name),
                                'velocity_unit of the cache file of modifier %s' % m.name: str(m.cache_file.velocity_unit)})
        if how:
            first = inst.parent if inst.is_instance and inst.parent is not None else ob         # the thing of the file that it comes from
            src = first.original if first.original is not None else first
            tail = ' (%s)' % called(ob.original) if inst.is_instance and ob.original is not None and ob.original.name_full != src.name_full else ''
            out.setdefault(called(src), {}).update({what + tail: value for what, value in how.items()})
    return out


def weighed_record(weights, frames):
    """What weighed() read of a file over the frames asked, as sorted sentences: `Object "X": velocity_scale of its
    volume 1.0, at every frame that is compared`; a value that changes is told with its first and last value
    and how many frames it changes at."""
    out, frames = [], sorted({int(f) for f in frames})
    for thing, how in weights.items():
        for what, at in how.items():
            values = [at[f] for f in sorted(at)]
            turns = sum(1 for a, b in zip(values, values[1:]) if a != b)
            if not turns:
                where = 'every frame that is compared' if sorted(at) == frames else 'frames ' + ', '.join(
                    '%d' % a if a == b else '%d to %d' % (a, b) for a, b in stretches(at))
                out.append('%s: %s %s, at %s' % (thing, what, values[0], where))
            else:
                out.append('%s: %s changes from frame to frame (%s at frame %d, %s at frame %d, another value than at the frame before at %d frames)' % (
                    thing, what, values[0], min(at), values[-1], max(at), turns))
    return sorted(out)


def weighed_differ(new, old, tol):
    """Rule 10: what weighs a velocity, for every thing that both files have, at every frame both were asked at:
    a difference as a sentence with the first frame, how many frames and the two values."""
    out = []
    for thing in sorted(set(new) & set(old)):
        for what in sorted(set(new[thing]) & set(old[thing])):
            a, b = new[thing][what], old[thing][what]
            off = [f for f in sorted(set(a) & set(b)) if not close(a[f], b[f], tol)]
            if off:
                out.append('%s: %s is not the same in the two files (%s in the film\'s, %s in the file, at frame %d, the first of %d): the velocity '
                           'that Cycles blurs the thing along is weighed by it' % (thing, what, b[off[0]], a[off[0]], off[0], len(off)))
    return out


def stretches(frames):
    """Sorted whole numbers as stretches: [1, 2, 3, 7] -> [(1, 3), (7, 7)]."""
    out = []
    for f in sorted(set(frames)):
        if out and f == out[-1][1] + 1:
            out[-1] = (out[-1][0], f)
        else:
            out.append((f, f))
    return out


def by_velocity(scene, frames, weights=None, clock=None):
    """The record of what Cycles blurs along a velocity it finds on a thing, and not by what the file plays at the
    moments of the exposure: an attribute named `velocity` on a mesh, on a point cloud or on curves, or a velocity
    grid of a volume, on the thing's own data or on what its node tree or its instancing hands a renderer. Each file
    is asked as a render is handed it, at every frame that is compared, and every such thing is named for that file
    with the kind of data and the frames (`derived.velocity`), beside every fluid domain and every cache of a file
    by its modifier; none of them is refused, and a file whose motion blur is switched off or whose exposure has no
    length is not asked (main(): Cycles blurs nothing along a velocity there). Sorted sentences: `Object "X":
    PointCloud with an attribute named velocity (POINT, FLOAT_VECTOR) on what it makes or instances, at frames 6
    to 12`.

    The file is asked as a RENDER is handed it, at every one of `frames` (the frames that are compared): a thing
    may carry a velocity in a render and not in the view (a modifier or a thing switched for renders only, a node
    tree that asks which it is), on geometry of another kind than its own (points, curves or instances that its
    node tree makes), and at some frames only. For that a renderer of a few lines, which renders nothing and
    walks what it is handed (handed()), is registered for the time of this call and removed after it; the scene
    is rendered by it at the smallest hundredth part of its size that Blender still renders (a picture of one
    pixel; sixteen each way where the output is a movie), whole and not by its render border, without the
    compositor and the sequencer, each stretch of frames as one animation whose pictures (of no content) go to a
    folder of their own that is removed after (a file whose output is a movie: frame by frame as stills, nothing
    written). The render's engine, the three switches, the size, the output path, the scene's frame range and
    step and the frame the file stands at are put back and READ back: a value that does not read as it did is an
    error, not a record. The file on disk is not touched.

    Beside these, from the file as it stands: every fluid domain and every cache of a file (a mesh sequence
    cache), by its modifier, whether it hands a velocity at the frames asked or not (a cache that does is named
    by the attribute as well).

    weights: a dict that is filled with what weighs a velocity at every frame asked (rule 10, weighed()):
    {thing: {what: {frame: value}}}. clock: (the task's Clock, this file): every frame that is asked is counted on
    it (rule 11); with a clock that has an end, the first FIRST frames are asked as an animation of their own, so
    that what a frame costs is known, and held against the task's time, before the others are asked; and a
    refusal at any later frame ends the asking at that frame."""
    found, seen, late = {}, [], []

    class Ask(bpy.types.RenderEngine):
        bl_idname, bl_label = 'C2V_SAMECAM_ASK', 'samecam asks'

        def render(self, depsgraph):
            f = int(depsgraph.scene.frame_current)
            for thing, what in handed(depsgraph).items():
                for text in what:
                    found.setdefault((thing, text), set()).add(f)
            if weights is not None:
                for thing, how in weighed(depsgraph).items():
                    for what, value in how.items():
                        weights.setdefault(thing, {}).setdefault(what, {})[f] = value
            if clock and not late and seen[-1:] != [f]:        # a frame is counted once, however many view layers are rendered of it
                seen.append(f)
                try:
                    clock[0].frame()
                except Refused as e:                # what is raised in here does not reach the caller: kept, and raised when the render returns,
                    late.append(e)                  # which an error told to the render makes it do here, before another frame is asked
                    self.report({'ERROR'}, 'samecam asks no further (rule 11)')

    frames = sorted({int(f) for f in frames})
    r = scene.render

    def state():
        return ([getattr(r, k) for k in ASKED] + [getattr(scene, k) for k in ASKED_SCENE], (scene.frame_current, scene.frame_subframe),
                {im.name for im in bpy.data.images})

    def ask(**how):
        try:
            bpy.ops.render.render(**how)
        except RuntimeError:                        # (the error by which a refusal of rule 11 ends the render; any other is the caller's)
            if not late:
                raise
        if late:
            raise late[0]

    was, folder = state(), tempfile.mkdtemp(prefix='samecam_ask_')
    if clock:
        clock[0].begin('ask', clock[1], len(frames))
    bpy.utils.register_class(Ask)
    try:
        r.engine, r.use_compositing, r.use_sequencer, r.use_border = Ask.bl_idname, False, False, False
        least = 16 if r.is_movie_format else 1              # the smallest picture Blender renders: one pixel, sixteen each way for a movie
        r.resolution_percentage = min(100, max(1, -(-100 * least // min(r.resolution_x, r.resolution_y))))
        if r.is_movie_format:
            for f in frames:
                scene.frame_set(f)
                ask()
        else:
            r.filepath, scene.frame_step = os.path.join(folder, 'ask_'), 1
            runs = stretches(frames)
            if clock and clock[0].end is not None and runs and runs[0][1] - runs[0][0] >= FIRST:       # the first frames by themselves (rule 11)
                runs[:1] = [(runs[0][0], runs[0][0] + FIRST - 1), (runs[0][0] + FIRST, runs[0][1])]
            for a, b in runs:
                scene.frame_start = a               # (Blender moves the last frame up with it where it must; then the last is set)
                scene.frame_end = b
                ask(animation=True)
    finally:
        for k, v in zip(ASKED, was[0]):
            setattr(r, k, v)
        for k, v in zip(ASKED_SCENE, was[0][len(ASKED):]):                 # the first frame, the last, the step
            setattr(scene, k, v)
        scene.frame_set(was[1][0], subframe=was[1][1])
        bpy.utils.unregister_class(Ask)
        for im in [im for im in bpy.data.images if im.name not in was[2] and im.type == 'RENDER_RESULT']:
            bpy.data.images.remove(im)
        shutil.rmtree(folder, ignore_errors=True)
    now = state()
    if now != was:
        raise ValueError('the file was not left as it was found after it was asked as a render (%s)' % ', '.join(
            [k for k, a, b in zip(ASKED + ASKED_SCENE, was[0], now[0]) if a != b] + (['the frame'] if now[1] != was[1] else []) +
            (['an image'] if now[2] != was[2] else [])))
    out = []
    for (thing, text), at in found.items():
        runs = stretches(at)
        where = 'every frame that is compared' if sorted(at) == frames else 'frame%s %s' % (
            's' if len(at) > 1 else '', ', '.join('%d' % a if a == b else '%d to %d' % (a, b) for a, b in runs))
        out.append('%s: %s, at %s' % (thing, text, where))
    for o in bpy.data.objects:
        for m in o.modifiers:
            if m.type == 'FLUID' and m.fluid_type == 'DOMAIN':
                out.append('%s: a fluid domain (modifier %s)' % (called(o), m.name))
            elif m.type == 'MESH_SEQUENCE_CACHE':
                out.append('%s: a cache of a file (modifier %s)' % (called(o), m.name))
    return sorted(out)


def moment_writers():
    """Rule 7 of the header: what animates WHICH moments of a frame Cycles reads the open file at, as sentences
    (sorted; none in a file that can be compared). Every F-curve (an action, an NLA strip) and every driver of
    every datablock (curves_of()) whose path, followed from its datablock, ends at one of MOMENTS: a scene's length
    of the exposure, motion blur switch or shutter position, a view layer's motion blur switch, vector pass or
    switch that renders it, an object's motion steps, motion blur switch or deformation motion switch (also where
    the path names the value as ["its name"]); and every one whose path lies in the shutter curve of a scene: in
    the scene's own animation, or in another datablock's through a pointer to the scene.
    A path that cannot be followed to a thing of the file (it leads nowhere, or into a bare group of properties)
    and ends at one of those names is among them: it cannot be told what it writes. Switched on or not, whatever
    it holds, whatever a driver reads. Read from the file; nothing is played or changed."""
    how = {'curve': 'a curve in the animation of', 'NLA strip': 'a curve in an NLA strip of', 'driver': 'a driver in the animation of'}
    names = {n for table in MOMENTS.values() for n in table}
    out = []
    for idb in datablocks():
        for kind, fc in curves_of(idb):
            head, prop, _ = path_parts(fc.data_path)
            name = prop[2:-2] if prop.startswith('["') else prop
            at = fc.data_path.find(SHUTTER_CURVE)   # the shutter curve (its points, their handles, its extension): in a scene's own animation,
            if at == 0 or (at > 0 and fc.data_path[at - 1] == '.'):       # or from another datablock through a pointer to the scene
                try:
                    whose = idb.path_resolve(fc.data_path[:at - 1]) if at else idb
                    of = called(whose) if whose.bl_rna.identifier == 'Scene' else None
                except Exception:
                    of = None
                out.append('the shutter curve of %s is written by %s %s (%s)' % (
                    of or 'what the path cannot be followed to as a thing of the file', how[kind], called(idb), fc.data_path))
                continue
            try:
                owner = idb.path_resolve(head) if head else idb
                what = owner.bl_rna.identifier
                table, of = MOMENTS.get(what, {}), called(owner if what == 'ViewLayer' else owner.id_data)
            except Exception:
                what = None
            if what is None or what == 'PropertyGroup':       # not a thing of the file, as far as the path can be followed: by its name then
                table, of = {n: 'a value named %s' % n for n in names}, 'what the path cannot be followed to as a thing of the file'
            if name in table:                       # by where it writes: what a driver reads, and of which type it is, is not asked
                out.append('%s of %s is written by %s %s (%s)' % (table[name], of, how[kind], called(idb), fc.data_path))
    return sorted(out)


def outside(scene):
    """Rule 7 of the header, its last part: the view layers of the open file for which Cycles reads the frame before
    and the frame after every frame, as sentences: a layer that is rendered with its vector pass on and without
    motion blur (the motion blur switch of the render or the layer's own is off). Plain values; nothing is played."""
    blurred = bool(scene.render.use_motion_blur)
    return ['the vector pass of view layer "%s" is rendered without motion blur' % layer.name for layer in scene.view_layers
            if layer.use and layer.use_pass_vector and not (blurred and layer.use_motion_blur)]


def exposed(scene, groups):
    """Rule 8 of the header: what says at which moments Cycles reads a frame of the open file, or how it weighs
    them, and is neither in the shutter's row of a frame (scene_row()) nor in an object's row (read(): object_blur):
    ({what: plain value}, the shutter curve as Cycles samples it: 256 values, or None where the shutter is not
    protected). Plain values of the file as it stands; nothing is played, and no setting of the file is changed
    (the curve's table is made, as Cycles makes it before it samples)."""
    r = scene.render
    out = {'the motion blur switch of view layer "%s"' % layer.name: bool(layer.use_motion_blur) for layer in scene.view_layers if layer.use}
    out.update({'the vector pass of view layer "%s"' % layer.name: bool(layer.use_pass_vector) for layer in scene.view_layers if layer.use})
    out['the view layers that are rendered'] = sorted(layer.name for layer in scene.view_layers if layer.use)
    out['the one view layer that a render from the interface is held to'] = bpy.context.view_layer.name if r.use_single_layer else None
    out['time remapping'] = [int(r.frame_map_old), int(r.frame_map_new)]
    out['the frame step'] = int(scene.frame_step)
    weights = None
    if 'shutter' in groups:
        curve = r.motion_blur_shutter_curve
        curve.initialize()
        weights = [float(curve.evaluate(curve.curves[0], i / 255.0)) for i in range(256)]
    return out, weights


def exposed_differ(new, old, tol):
    """The sentences of rule 8 for exposed() of the new file and of the film's ([] where they are the same)."""
    def say(k, v):
        return json.dumps(v) if v is not None else 'none' if k.startswith('the one ') else 'not rendered'

    out = [(k, say(k, old[0].get(k)), say(k, new[0].get(k))) for k in sorted(set(new[0]) | set(old[0])) if new[0].get(k) != old[0].get(k)]
    if new[1] is not None and old[1] is not None:
        off = [i for i, (a, b) in enumerate(zip(old[1], new[1])) if not close(a, b, tol)]
        if off:
            out.append(('the shutter curve as Cycles weighs the exposure by it (at %d of 256 places, the first at %s of the exposure)' % (
                len(off), round(off[0] / 255.0, 4)), json.dumps(round(old[1][off[0]], 6)), json.dumps(round(new[1][off[0]], 6))))
    return ['%s is not the same in the two files (%s in the film\'s, %s in the file): Cycles reads or weighs the moments of a frame by it' % t for t in out]


def led_by(folder, sid):
    """Does the contract beside a file say that motion data leads the shot (as derive() takes it)?"""
    with open(os.path.join(str(folder), 'contracts.json')) as f:
        con = json.load(f)
    return bool(isinstance(con, dict) and con.get('data')) and kit_channels()._mapping(con, sid) is not None


def blur(scene):
    """How the open file is exposed, for a file that is compared on its own motion data: dict(engine, on, first,
    length: the exposure as parts of a frame from the frame's own time, steps: the largest motion steps of any object
    of the file whose motion blur is on (the camera and what is hidden from the render too; at most STEPS_ALL; 1
    where there is none), above: how many objects have more steps than the camera).
    Read once, as the settings stand at the frame the file is at: a led file that animates one of them is refused
    before this is asked (rule 7 of the header, moment_writers())."""
    r = scene.render
    length = float(r.motion_blur_shutter)
    on = bool(r.use_motion_blur and length > 0)
    things = [o for o in bpy.data.objects if o.cycles.use_motion_blur]
    steps = [max(1, min(STEPS_ALL, int(o.cycles.motion_steps))) for o in things]
    cam = max(1, int(scene.camera.cycles.motion_steps)) if scene.camera is not None else 1
    return dict(engine=str(r.engine), on=on, length=length, steps=max(steps or [1]), camera=cam, above=sum(1 for n in steps if n > cam),
                first={'CENTER': -length / 2, 'START': 0.0, 'END': -length}.get(r.motion_blur_position, -length / 2))


def moments_of(looks, times=()):
    """The moments within a frame, as parts of a frame from its own time and besides the frame itself, at which
    Cycles reads any thing of the files looked at (blur() of each). Cycles reads an object with motion steps s at
    2 ** s + 1 moments spread evenly over the exposure, the two ends and the frame's own time among them; the moments
    of fewer steps are among those of more. So the moments of the largest steps that any object of any of the files
    has, over each file's own exposure, are all the moments at which anything of them is read. `times` (the
    camera's own moments: exposure()) are among them in any case. Sorted."""
    steps = max([x['steps'] for x in looks] or [1])
    out = set(times)
    for x in looks:
        if x['on']:
            out |= {x['first'] + x['length'] * i / 2 ** steps for i in range(2 ** steps + 1)}
    return sorted(t for t in out if abs(t) > 1e-9)


def contracts(new, old):
    """Rule 5 of the header: the contracts beside the two files (FOLDER/contracts.json of the new file and of the
    film's) held against each other in what lays the data on the file. Returns dict(same, channels: how many the
    film's contract declares, shots, differ: one sentence for everything that differs, each naming the channel or
    the key and the side). Nothing but the two contracts is read."""
    sides = []
    for folder in (new, old):
        with open(os.path.join(str(folder), 'contracts.json')) as f:
            con = json.load(f)
        con = con if isinstance(con, dict) else {}
        raw = con.get('data') if isinstance(con.get('data'), dict) else None
        chans = {}
        for c in (raw or {}).get('channels') or []:
            if isinstance(c, dict):
                bind = dict(kind=c.get('kind'), to=c['to'].strip() if isinstance(c.get('to'), str) else c.get('to'), bone=c.get('bone') or None,
                            path=c['path'].strip() if isinstance(c.get('path'), str) else c.get('path'), index=c.get('index'))
                chans.setdefault(str(c.get('name')), []).append(bind)
        block = None if raw is None else dict(program=raw.get('program', 'simulate.py'), rate=raw.get('rate'), handle=raw.get('handle') or 0,
                                              no_noise=raw.get('no_noise', True), rides=raw.get('rides'))
        shots = [[str(x.get('id')), x.get('frames'), x.get('data')] if isinstance(x, dict) else x for x in con.get('shots') or []]
        sides.append(dict(has=raw is not None, channels=chans, block=block, shots=shots))
    a, b = sides                                    # a: the file's contract, b: the film's
    out = []
    if a['has'] != b['has']:
        out.append('the block `data` is in %s contract only' % ('the file\'s' if a['has'] else 'the film\'s'))
    for name in sorted(set(a['channels']) | set(b['channels'])):
        x, y = a['channels'].get(name), b['channels'].get(name)
        if x is None or y is None:
            out.append('channel %s is declared by %s contract only (%s): the two files are not led by the same channels' % (
                name, 'the file\'s' if y is None else 'the film\'s', json.dumps((x or y)[0], sort_keys=True)))
        elif len(x) != len(y):
            out.append('channel %s is declared %d times in the file\'s contract and %d times in the film\'s' % (name, len(x), len(y)))
        elif x != y:
            n = next(i for i, (p, q) in enumerate(zip(x, y)) if p != q)
            out.append('channel %s is bound otherwise in the two contracts: %s' % (name, '; '.join(
                '`%s` is %s in the file\'s contract and %s in the film\'s' % (k, json.dumps(x[n][k]), json.dumps(y[n][k])) for k in BINDS if x[n][k] != y[n][k])))
    for k in BLOCK if a['has'] and b['has'] else ():
        if a['block'][k] != b['block'][k]:
            out.append('data.%s is %s in the file\'s contract and %s in the film\'s' % (k, json.dumps(a['block'][k])[:120], json.dumps(b['block'][k])[:120]))
    if a['shots'] != b['shots']:
        out.append('the shots of the two contracts (their names, their frames, which of them the data leads) differ: %s in the file\'s contract and %s in the film\'s' % (
            json.dumps(a['shots'])[:160], json.dumps(b['shots'])[:160]))
    return dict(same=not out, channels=len(b['channels']), shots=len(b['shots']), differ=out)


def kit_channels():
    """kit/channels.py, the module the build bound the data with: in the sandbox's kit, or beside this file."""
    import importlib.util
    for folder in ('/home/c2v/kit', os.path.dirname(os.path.abspath(__file__))):
        path = os.path.join(folder, 'channels.py')
        if os.path.isfile(path):
            spec = importlib.util.spec_from_file_location('kit_channels', path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module
    raise ValueError('kit/channels.py is neither in the kit nor beside samecam.py')


def key_of(owner):
    """A name for the thing that owns a property, the same in a file and in its evaluated copy."""
    idb = owner.id_data
    return (type(idb).__name__, idb.name_full, '' if owner == idb else owner.path_from_id())


def path_parts(path):
    """An animation path as (the path of the thing that owns the property, the property, a component written into
    the path or None): 'data.dof.aperture_fstop', 'pose.bones["a"].location', 'modifiers["N"]["Socket_2"]'."""
    m = re.fullmatch(r'(.*[^\]"\'])\[(\d+)\]', path)
    index = None
    if m:
        path, index = m.group(1), int(m.group(2))
    if path.endswith(('"]', "']")):                  # a custom property
        i = path.rfind('[')
        return path[:i].rstrip('.'), path[i:].replace("'", '"'), index
    i = path.rfind('.')
    if i > path.rfind(']'):
        return path[:i], path[i + 1:], index
    return '', path, index


def datablocks():
    """Every datablock of the open file, the node trees that live inside another one too."""
    for prop in bpy.data.bl_rna.properties:
        if prop.type != 'COLLECTION':
            continue
        for idb in getattr(bpy.data, prop.identifier):
            yield idb
            tree = getattr(idb, 'node_tree', None)
            if tree is not None and getattr(tree, 'is_embedded_data', False):
                yield tree


def curves_of(idb):
    """Everything that animates from a datablock: [(kind, F-curve)], kind 'curve' (its action, in its own slot),
    'NLA strip' (the action of a strip, nested strips too) or 'driver'. Switched on or not."""
    ad = getattr(idb, 'animation_data', None)
    if ad is None:
        return []

    def bag(action, slot):
        if action is None:
            return []
        if slot is None or not hasattr(action, 'layers'):
            return list(action.fcurves)
        return [fc for layer in action.layers for part in layer.strips for b in [part.channelbag(slot)] if b is not None for fc in b.fcurves]

    def strips(some):
        for st in some:
            yield st
            yield from strips(st.strips)

    out = [('curve', fc) for fc in bag(ad.action, getattr(ad, 'action_slot', None))]
    for track in ad.nla_tracks:
        for st in strips(track.strips):
            out += [('NLA strip', fc) for fc in bag(st.action, getattr(st, 'action_slot', None))]
    return out + [('driver', fc) for fc in ad.drivers]


def struct_key(thing):
    """The same for one thing of the file however it was reached (None: not a thing a property can belong to)."""
    try:
        return (thing.as_pointer(), thing.bl_rna.identifier)
    except AttributeError:
        return None


def called(owner, path='', index=-1):
    """A thing of the file, or a component of one of its properties, by name: 'Object "RIG_cart" location[0]'."""
    idb = owner.id_data
    text = '%s "%s"' % (idb.bl_rna.identifier, idb.name_full)
    if owner != idb:
        text += ' ' + owner.path_from_id()
    return text + (' ' + path if path else '') + ('[%d]' % index if index >= 0 else '')


def leads_into(idb, path, ids):
    """Does a path that cannot be followed to its end lead, as far as it can be followed from its datablock, into a
    datablock that owns a led component?"""
    cut = len(path)
    while cut > 0:
        cut = max(path.rfind('.', 0, cut), path.rfind('[', 0, cut))
        if cut <= 0:
            return False
        try:
            thing = idb.path_resolve(path[:cut])
        except Exception:
            continue
        return struct_key(getattr(thing, 'id_data', None)) in ids
    return False


def above(thing):
    """What a thing hangs on, nearest first: [(the thing above, how the one below hangs on it)]. A bone hangs on its
    parent bone or else on its armature; an object on its parent, or on the bone of it that it is parented to."""
    out, o = [], thing
    while True:
        if isinstance(o, bpy.types.PoseBone):
            step = (o.parent, 'its parent bone') if o.parent is not None else (o.id_data, 'its armature')
        elif o.parent is None:
            return out
        elif o.parent_type == 'BONE' and getattr(o.parent, 'pose', None) is not None and o.parent_bone in o.parent.pose.bones:
            step = (o.parent.pose.bones[o.parent_bone], 'parent_type BONE')
        else:
            step = (o.parent, 'parent_type ' + o.parent_type)
        out.append(step)
        o = step[0]


def second_writers(leads, watched=()):
    """Who, besides the binding, writes a value that motion data leads, or moves the thing it leads. Read from the
    open file; nothing is played and nothing is changed. kit/channels.py can call it with what its lock has.

    leads: [(owner, property, component or -1 for a single number, channel)], the components the channels are
    keyed on (owner: an object, a pose bone, camera or light data, a shape key, a node socket: channels.target).
    watched: other things of the file (objects, camera data: whatever a caller reads as the file plays) whose values
    may be written from their own datablock only: a curve or a driver of another datablock that reaches a value of
    one of them is listed too (channel None). Blender orders the animation of a datablock before what is computed
    from that datablock, and nothing else: when a value written from elsewhere arrives differs from load to load.
    Returns a list of dict(kind, holder, path, index, channel, component, told, why):
      'curve', 'NLA strip', 'driver'   an F-curve or a driver of datablock `holder` whose `path`, followed from
                                     that datablock, ends at a led component. The binding is the curve of the
                                     component in its own datablock's action under the component's own path (what
                                     channels._find finds); every other is listed, one that reaches the component
                                     by another path of the same datablock too, and one more curve under the
                                     binding's own path.
      'constraint', 'rigid body'     on a thing whose location, rotation or scale a channel leads: it decides
                                     where the thing is after the curves have written. Switched on or not. For a
                                     led bone also an IK constraint of a bone below it whose chain reaches it.
      'parent'                       what a thing with a led place hangs on, up to the next thing above it that
                                     data leads: not a writer (the data is then the thing's place on it); listed
                                     so that a caller can hold it to something (samecam: to the film's, rule 4c).
    told False (`why` says it): what it writes cannot be told from the file. A curve or a driver whose path cannot
    be followed, in a datablock that owns a led component or leading into one; a driver whose expression runs
    Python (not a simple expression) in such a datablock or on such a thing.
    What the search does not read: Python that runs from a handler or a script of the file (the kit opens files
    with --disable-autoexec), and a writer outside the open file's datablocks."""
    led, ids, found, held, bound = {}, set(), [], set(), {}
    for owner, prop, index, channel in leads:
        base = '' if owner == owner.id_data else owner.path_from_id()       # the binding's own path, as channels._full writes it
        full = prop if not base else base + prop if prop.startswith('[') else base + '.' + prop
        led.setdefault(struct_key(owner), []).append((path_parts(prop)[1], int(index), channel, owner, full))
        ids.add(struct_key(owner.id_data))
    watch = {struct_key(thing): thing for thing in watched if thing is not None}
    placed = {struct_key(owner) for owner, prop, index, channel in leads if path_parts(prop)[1] in PLACE}

    def note(kind, holder, path, index, channel=None, component=None, told=True, why=''):
        found.append(dict(kind=kind, holder=called(holder), path=path, index=index, channel=channel, component=component, told=told, why=why))

    for idb in datablocks():
        for kind, fc in curves_of(idb):
            path = fc.data_path
            try:
                head, prop, i = path_parts(path)
                thing = idb.path_resolve(head) if head else idb
                value = thing.path_resolve(prop)
                key = struct_key(thing)
            except Exception:
                key = None
            if key is None:
                if struct_key(idb) in ids or leads_into(idb, path, ids):
                    note(kind, idb, path, fc.array_index, told=False, why='its path cannot be followed')
                continue
            wide = hasattr(value, '__len__') and not isinstance(value, str)
            i, hit = (fc.array_index if i is None else i) if wide else -1, False
            for name, at, channel, owner, full in led.get(key, ()):
                if name != prop or (at >= 0 and at != i):
                    continue
                hit = True
                if not (kind == 'curve' and struct_key(idb) == struct_key(owner.id_data) and path == full and fc.array_index == max(0, at)):
                    note(kind, idb, path, at, channel, called(owner, name, at))
                elif bound.setdefault((key, name, at), fc.as_pointer()) != fc.as_pointer():
                    note(kind, idb, path, at, channel, called(owner, name, at))      # one more curve under the binding's own path
            if key in watch and not hit and struct_key(idb) != struct_key(thing.id_data):       # a value of a watched thing that no channel
                note(kind, idb, path, i, None, called(thing, prop, i))                           # leads, written from another datablock
            python = kind == 'driver' and fc.driver.type == 'SCRIPTED' and not fc.driver.is_simple_expression
            if python and not hit and (struct_key(idb) in ids or struct_key(thing.id_data) in ids):
                note(kind, idb, path, i, told=False, why='its expression runs Python')
    for owner, prop, index, channel in leads:
        if path_parts(prop)[1] not in PLACE or struct_key(owner) in held:
            continue
        held.add(struct_key(owner))
        for c in getattr(owner, 'constraints', ()):
            note('constraint', owner.id_data, ('' if owner == owner.id_data else owner.path_from_id() + '.') + 'constraints["%s"]' % c.name, -1, channel, called(owner))
        for bone in getattr(owner, 'children_recursive', ()) if isinstance(owner, bpy.types.PoseBone) else ():
            for c in bone.constraints:              # a chain solved from a bone below: it turns the bones of its chain after the curves have written
                if c.type in ('IK', 'SPLINE_IK'):
                    chain, b = [], bone
                    while b is not None and (not c.chain_count or len(chain) < c.chain_count):
                        chain.append(b.name)
                        b = b.parent
                    if owner.name in chain:
                        note('constraint', owner.id_data, bone.path_from_id() + '.constraints["%s"]' % c.name, -1, channel, called(owner))
        if getattr(owner, 'rigid_body', None) is not None:
            note('rigid body', owner.id_data, 'rigid_body', -1, channel, called(owner))
        if isinstance(owner, (bpy.types.Object, bpy.types.PoseBone)):
            for thing, how in above(owner):
                if struct_key(thing) in placed:     # from there on the data of another channel carries it
                    break
                note('parent', thing, how, -1, channel, called(owner))
    return found


def writer_text(w):
    """A finding of second_writers() as a plain sentence."""
    what = {'curve': 'a curve in the animation of', 'NLA strip': 'a curve in an NLA strip of', 'driver': 'a driver in the animation of',
            'constraint': 'a constraint on', 'rigid body': 'a rigid body on', 'parent': 'it hangs on'}[w['kind']]
    at = w['path'] + ('[%d]' % w['index'] if w['index'] >= 0 else '')
    if not w['told']:
        return 'it cannot be told what %s %s writes (%s): %s' % (what, w['holder'], at, w['why'])
    if w['kind'] in ('constraint', 'rigid body', 'parent'):
        return '%s (channel %s): %s %s (%s)' % (w['component'], w['channel'], what, w['holder'], at)
    if w['channel'] is None:
        return '%s is written from another datablock than its own: %s %s (%s)' % (w['component'], what, w['holder'], at)
    return '%s has a second writer beside channel %s: %s %s (%s)' % (w['component'], w['channel'], what, w['holder'], at)


def kit_wrote(folder, sid):
    """{object: the motion steps the kit itself wrote on it when the open file was built}, by the build's own record
    in FOLDER (RECORD: the shot's `data.steps`, what channels.bind_shot reports: per channel the number and the
    objects it raised to it; the highest where several channels raised one). None where the folder has no such
    record of this shot."""
    try:
        with open(os.path.join(folder, *RECORD)) as f:
            shots = json.load(f).get('shots') or []
        data = next(e['data'] for e in shots if str(e.get('id')).upper() == str(sid).upper())
        if not isinstance(data, dict) or data.get('led') is not True:
            return None
        out = {}
        for st in (data.get('steps') or {}).values():
            raised = set(st['raised'])
            for o in bpy.data.objects:
                if o.name in raised:
                    out[o.name_full] = max(out.get(o.name_full, 0), int(st['steps']))
        return out
    except (OSError, ValueError, KeyError, TypeError, AttributeError, StopIteration):
        return None


def derive(scene, data):
    """What the kit derived from the motion data in the open file. data: {'sid': SHOT, 'folder': the folder that
    holds contracts.json, data/ and the build's report}. Returns dict(block, led, bound, need, by, rules, why, pin,
    lead, clock, writers, hang, wrote, record):
      bound  {(key_of(owner), property, component or -1): channel} for every component a bound channel is keyed on
      need   {object: steps} what bind_shot gives an object that hangs on a bound channel: the most that any
             of its channels needs inside the exposure, for objects with their motion blur on, with the scene's on
      by     {object: the channel that needs it}
      rules  the verdicts of channels.lock on this file with this data; None where the contract has no data block
             (the kit derives nothing in such a scene, and nothing of the file is read otherwise than without data)
      lead   the led components as played() reads them: [dict(owner, path, index, channel, name, col: the data's
             column, tol: channels.tolerance of it, got: the value at every moment read; judge() adds moments, off,
             first, worst)]; clock: the data's clock
      writers, hang   the sentences of second_writers(): what is refused, and what a led thing hangs on
      wrote  kit_wrote(): {object: steps} by the build's record; record: is that record there
      notes  {thing: why its way to the root is not plain}, for a camera or focus target that place() read as the
             world matrix for that reason
      carry  rule 4c, one entry for every object or bone with a led place: dict(thing, name, on: the next thing
             above it that data leads or None, under: its name, way: the names of what lies between, rel, basis,
             own: what played() reads at every moment); locals: {name: dict(thing, rows)} for what lies between
    The file is left at the frame it was at."""
    folder = str(data['folder'])
    with open(os.path.join(folder, 'contracts.json')) as f:
        con = json.load(f)
    out = dict(block=bool(isinstance(con, dict) and con.get('data')), led=False, bound={}, need={}, by={}, rules=None, why=[], pin=None,
               lead=[], clock=None, writers=[], hang=[], wrote={}, record=None, notes={}, carry=[], locals={}, moments=[], tolerance=None,
               seams=(), every=[])
    if not out['block']:
        return out
    ch = kit_channels()
    sid, there = data['sid'], os.path.join(folder, 'data')
    m = ch._mapping(con, sid)
    out['led'] = m is not None
    if m is not None:
        D, on = ch.load(there), ch._shutter_state()['on']
        out['clock'] = dict(rate=D.rate, t0=D.t0, fps=m['fps'], before=m['before'], at=ch.at)
        for c in con['data']['channels']:
            if c['kind'] == 'free':
                continue
            try:
                owner, prop, index = ch.target(c)
            except LookupError:                     # bound to nothing in this file: the lock's rule says so below
                continue
            for o, path, values, idx in ch._parts(c, D, owner, prop, index):
                cols, idxs = ch._plan(values, D.rate, idx, ch._width(o, path), 1, m['fps'], D.t0, None, m['before'])[:2]
                tol = ch.tolerance(cols)
                for n, i in enumerate(idxs):
                    out['bound'][(key_of(o), path, i)] = c['name']
                    out['lead'].append(dict(owner=o, path=path, index=i, channel=c['name'], name=called(o, path, i), col=cols[:, n], tol=float(tol[n]), got=[]))
            hang = ch._hangs(owner) if on else []
            if hang:                                # as bind_shot: the steps this channel needs, for all that hangs on it
                n = min(ch.MAX_STEPS, ch._exposed(c, D, m, owner, prop, index)['steps'])
                for o in hang:
                    if o.cycles.use_motion_blur and n > out['need'].get(o.name_full, 0):
                        out['need'][o.name_full], out['by'][o.name_full] = n, c['name']
        out['tolerance'], places = ch.tolerance, {}
        for e in out['lead']:                       # rule 4c: every object or bone with a led place, and what it hangs on
            if path_parts(e['path'])[1] in PLACE and isinstance(e['owner'], (bpy.types.Object, bpy.types.PoseBone)):
                places.setdefault(struct_key(e['owner']), e['owner'])
        between = []
        for o in places.values():
            way = [t for t, how in above(o)]
            n = next((i for i, t in enumerate(way) if struct_key(t) in places), None)
            out['carry'].append(dict(thing=o, name=called(o), on=None if n is None else way[n], under=None if n is None else called(way[n]),
                                     way=[called(t) for t in way[:n]], rel=[], basis=[], own=[]))
            for t in way[:n]:
                between.append(t)
                out['locals'].setdefault(called(t), dict(thing=t, rows=[]))
        cam = scene.camera                          # what is read as the file plays beside the led components: the things the data leads, what
        watched = [cam.data, cam.data.dof] + [e['owner'] for e in out['lead']] + between      # they hang on, the camera's way and the focus target's
        for top in (cam, cam.data.dof.focus_object):
            while top is not None:
                watched.append(top)
                top = top.parent
        found = second_writers([(e['owner'], e['path'], e['index'], e['channel']) for e in out['lead']], watched)
        out['writers'] = [writer_text(w) for w in found if w['kind'] != 'parent']
        out['hang'] = [writer_text(w) for w in found if w['kind'] == 'parent']
        for e in out['lead']:                       # who else writes a component, for the sentence of a frame at which it is not the data
            e['also'] = [writer_text(w) for w in found if w['told'] and w['kind'] != 'parent' and w['component'] == e['name']]
        wrote = kit_wrote(folder, sid)
        out['wrote'], out['record'] = wrote or {}, wrote is not None
    rules = {}
    rep = ch.lock(con, sid, there, rules)
    out.update(rules={k: rules.get(k) is True for k in RULES}, why=[str(w) for w in rep.get('why') or []], pin=rep.get('pin'))
    return out


def played(held, graph, x, seam=False):
    """Rule 4b at one moment: the scene stands at frame x (a frame, or a moment of its exposure) and `graph` is its
    evaluated state. Every led component is read there and kept (held['lead']: got); judge() holds what was read
    against the data. seam: the moment belongs to a frame that two processes read (parts()): where every object of
    the scene is in the world is kept too."""
    for e in held['lead']:
        owner = e['owner']
        idb = owner.id_data
        try:
            there = idb.evaluated_get(graph)
            thing = there if owner == idb else there.path_resolve(owner.path_from_id())
        except Exception:                           # not in the evaluated scene: the file's own value, as it stands at this moment
            thing = owner
        value = thing.path_resolve(e['path'])
        e['got'].append(float(value if e['index'] < 0 else value[e['index']]))
    held['moments'].append(x)
    if seam:
        held['every'].append((x, np.array([o.evaluated_get(graph).matrix_world for o in graph.scene.objects], dtype=np.float64).tobytes()))
    for c in held['carry']:                         # rule 4c: where the thing is, on the next led thing above it or in the world, and its own values
        there = world_of(c['thing'], graph)
        if c['on'] is not None:
            try:
                there = np.linalg.solve(world_of(c['on'], graph), there)
            except np.linalg.LinAlgError:           # what it hangs under has no size at this moment: nothing can be said of this moment
                there = np.full((4, 4), np.nan)
        c['rel'].append(there)
        c['basis'].append(np.array(evaluated(c['thing'], graph).matrix_basis, dtype=np.float64))
        row = plain(own_row(c['thing'], graph, held['bound']))
        if not c['own'] or c['own'][-1][1] != row:  # (kept where it changes: most own values stand still)
            c['own'].append((len(c['rel']) - 1, row))
    for a in held['locals'].values():
        a['rows'].append(local_of(a['thing'], graph))


def judge(held):
    """Rule 4b over all that played() read: every led component against the data at every moment. Kept in
    held['lead']: moments read, moments off, the first of them, the worst in units of the tolerance."""
    clock = held['clock']
    for e in held['lead']:
        e.update(moments=0, off=0, first=None, worst=0.0)
        for x, got in zip(held['moments'], e['got']):
            try:
                want = float(clock['at'](e['col'], clock['rate'], (clock['before'] + x - 1.0) / clock['fps'], clock['t0']))
            except ValueError:                      # the data does not reach this moment
                want = float('nan')
            over = abs(got - want) / e['tol']
            over = over if over == over else float('inf')      # no number: off, without measure
            e['moments'] += 1
            if over > 1.0:
                e['off'] += 1
                if e['first'] is None:
                    e['first'] = [x, got, want]
            e['worst'] = max(e['worst'], over)


def evaluated(thing, graph):
    """An object or a bone as the file plays it now."""
    idb = thing.id_data
    there = idb.evaluated_get(graph)
    return there if thing == idb else there.path_resolve(thing.path_from_id())


def world_of(thing, graph):
    """Where an object or a bone is in the world as the file plays it now (4 x 4)."""
    idb = thing.id_data
    there = np.array(idb.evaluated_get(graph).matrix_world, dtype=np.float64)
    return there if thing == idb else there @ np.array(evaluated(thing, graph).matrix, dtype=np.float64)


def local_of(thing, graph):
    """Where an object or a bone is on what it hangs on as the file plays it now (4 x 4): an object on its parent (in
    the world where it has none), a bone on its parent bone (in its armature where it has none)."""
    e = evaluated(thing, graph)
    if thing == thing.id_data:
        return np.array(e.matrix_local, dtype=np.float64)
    here = np.array(e.matrix, dtype=np.float64)
    if e.parent is None:
        return here
    try:
        return np.linalg.solve(np.array(e.parent.matrix, dtype=np.float64), here)
    except np.linalg.LinAlgError:
        return np.full((4, 4), np.nan)


def led_report(held):
    """What rule 4 found in one file: dict(writers, off, hang, played, record, not_plain) of plain values, and what
    differ() holds against the other file by rule 4c: carry {thing: dict(under, way, rel, basis: arrays of one 4 x 4
    for every moment read, tol: the kit's tolerance for rel, own)}, locals {thing: array}, moments."""
    off = []
    judge(held)
    for e in held['lead']:
        if e['off']:
            x, got, want = e['first']
            said = '%.9g in the data, %.3g times what is allowed' % (want, e['worst']) if want == want else 'and the data does not reach this moment'
            off.append('frame %.9g: %s is not the data of channel %s as the file plays: %.9g in the file, %s (at %d of %d moments read)%s' % (
                x, e['name'], e['channel'], got, said, e['off'], e['moments'], ''.join('; ' + w for w in e['also'])))
    carry = {}
    for c in held['carry']:
        rel = np.array(c['rel'], dtype=np.float64).reshape(-1, 4, 4)
        flat = rel.reshape(-1, 16)
        flat = flat[np.isfinite(flat).all(axis=1)]
        carry[c['name']] = dict(under=c['under'], way=c['way'], rel=rel, basis=np.array(c['basis'], dtype=np.float64).reshape(-1, 4, 4), own=c['own'],
                                tol=held['tolerance'](flat).reshape(4, 4) if len(flat) else np.ones((4, 4)))
    return dict(writers=list(held['writers']), off=off, hang=list(held['hang']), record=held['record'],
                played=dict(components=len(held['lead']), moments=max([e['moments'] for e in held['lead']] or [0]), places=len(carry)),
                not_plain=['%s: %s' % kv for kv in sorted(held['notes'].items())],
                carry=carry, locals={k: np.array(a['rows'], dtype=np.float64).reshape(-1, 4, 4) for k, a in held['locals'].items()}, moments=list(held['moments']))


def not_plain(o):
    """Why the place of an object is not its own values on its parent's place and nothing else ('' where it is:
    PLAIN in the header)."""
    par, ad = o.parent, o.animation_data
    if par is not None and o.parent_type != 'OBJECT':
        return '%s hangs on %s by a parent of type %s' % (o.name_full, par.name_full, o.parent_type)
    if par is not None and par.type == 'CURVE' and par.data.use_path:
        return '%s hangs on the path of the curve %s' % (o.name_full, par.name_full)
    if len(o.constraints):
        return '%s has a constraint (%s; switched on or not)' % (o.name_full, ', '.join(c.name for c in o.constraints))
    if ad and len(ad.drivers):
        return '%s has a driver (%s)' % (o.name_full, ', '.join(sorted({d.data_path for d in ad.drivers})))
    if o.rigid_body is not None:
        return '%s is a rigid body' % o.name_full
    return ''


def hangs_plainly(o):
    """Is the place of an object its own values on its parent's place and nothing else? (PLAIN in the header.)"""
    return not not_plain(o)


def own_row(o, graph, bound):
    """The own values of one object that give its place on its parent's: [parent inverse, rotation mode, location,
    rotation, scale, delta location, delta rotation, delta scale], as the file plays them now; a component a bound
    channel is keyed on is 'data:CHANNEL'. A bone: [None, rotation mode, location, rotation, scale]."""
    e, key = evaluated(o, graph), key_of(o)
    mode = e.rotation_mode
    turn = {'QUATERNION': 'rotation_quaternion', 'AXIS_ANGLE': 'rotation_axis_angle'}.get(mode, 'rotation_euler')
    if o != o.id_data:                               # a bone has no parent inverse and no delta transform
        paths, row = ('location', turn, 'scale'), [None, mode]
    else:
        paths = ('location', turn, 'scale', 'delta_location', 'delta_rotation_quaternion' if mode == 'QUATERNION' else 'delta_rotation_euler', 'delta_scale')
        row = [[list(x) for x in o.matrix_parent_inverse] if o.parent is not None else None, mode]
    for path in paths:
        row.append(['data:' + bound[(key, path, i)] if (key, path, i) in bound else v for i, v in enumerate(e.path_resolve(path))])
    return row


def place(ob, graph=None, held=None):
    """Where a thing is: its world matrix. With `held` (derive) and a plain way up to the root on which a bound
    channel drives something: [HELD, the own values of every object from the thing to the root]."""
    world = [list(x) for x in ob.matrix_world]
    if not held or not held['bound']:
        return world
    way, o = [], ob.original
    while o is not None:
        way.append(o)
        o = o.parent
    if not all(hangs_plainly(o) for o in way):
        held['notes'][ob.name_full] = next(why for why in map(not_plain, way) if why)      # said where the place then differs (differ)
        return world
    rows = [own_row(o, graph, held['bound']) for o in way]
    if not any(isinstance(v, str) for row in rows for part in row[2:] for v in part):
        return world                                # nothing of the data reaches it: the film's place, number for number
    return [HELD, rows]


def number(owner, name, held=None):
    """A number of the camera's data; with `held`, the name of the channel that is keyed on it."""
    if held and (key_of(owner), name, -1) in held['bound']:
        return 'data:' + held['bound'][(key_of(owner), name, -1)]
    return getattr(owner, name)


def lens_row(ob, graph=None, held=None):
    lens = ob.data
    return [place(ob, graph, held), lens.type, number(lens, 'lens', held), number(lens, 'ortho_scale', held), number(lens, 'shift_x', held),
            number(lens, 'shift_y', held), lens.sensor_fit, number(lens, 'sensor_width', held), number(lens, 'sensor_height', held),
            number(lens, 'clip_start', held), number(lens, 'clip_end', held)]


def layer_of(scene):
    """The view layer through which a file is played: the context's, which is the layer that the file's window
    stood at when the file was saved (Blender hands it to a script of a file opened without an interface); of
    another scene than the context's, its first."""
    return bpy.context.view_layer if scene == bpy.context.scene else scene.view_layers[0]


def graph_of(scene):
    layer = layer_of(scene)
    layer.update()
    return layer.depsgraph


def unplayed(scene, folder, sid):
    """Rule 9: what motion data leads in the open file and the view layer through which the file is played does
    not play, as sorted sentences (`Object "RIG_dip", which channel dip leads, is not played by view layer
    "ViewLayer"`); empty where the contract beside the file says that no data leads the shot. A thing is played
    when the layer's evaluated state holds it: an object of the layer, or one that a thing of the layer needs (a
    parent, a target), and every datablock those use. Read before a frame is read; the file is left at the frame
    it was at."""
    if not led_by(folder, sid):
        return []
    with open(os.path.join(str(folder), 'contracts.json')) as f:
        con = json.load(f)
    ch, graph, found = kit_channels(), graph_of(scene), {}
    for c in con['data']['channels']:
        if c['kind'] == 'free':
            continue
        try:
            owner = ch.target(c)[0]
        except LookupError:                         # bound to nothing in this file: the lock's rule says so (derive())
            continue
        if not owner.id_data.evaluated_get(graph).is_evaluated:
            found.setdefault(called(owner), []).append(str(c['name']))
    return sorted('%s, which channel%s %s lead%s, is not played by view layer "%s"' % (
        thing, 's' if len(names) > 1 else '', ', '.join(sorted(names)), '' if len(names) > 1 else 's', layer_of(scene).name) for thing, names in found.items())


def camera_row(scene, cam, f, groups, paths, times, held=None, moments=None):
    """What is read of the camera at frame f, in SCENE (the shot's own, or one that holds the camera alone). The
    scene is left at frame f when there are no moments within the frame, else at the last of them. held: derive()
    of a file that is compared on its own data; moments: for such a file, the moments within the frame at which
    what the data leads is read (moments_of: `times` are among them); the camera's own row is read at `times`."""
    scene.frame_set(f)
    graph = graph_of(scene)
    if held and held['lead']:                       # rule 4b: what the data leads, as the file plays at this frame
        played(held, graph, f, f in held['seams'])
    ob = cam.evaluated_get(graph)
    lens, d = ob.data, ob.data.dof
    row = dict(camera=lens_row(ob, graph, held))
    if lens.type == 'PANO':
        row['panorama'] = [lens.panorama_type, lens.fisheye_fov, lens.fisheye_lens, lens.latitude_min, lens.latitude_max,
                           lens.longitude_min, lens.longitude_max, lens.fisheye_polynomial_k0, lens.fisheye_polynomial_k1,
                           lens.fisheye_polynomial_k2, lens.fisheye_polynomial_k3, lens.fisheye_polynomial_k4]
    if 'aperture' in groups:
        row['aperture'] = [d.use_dof, number(d, 'aperture_fstop', held), d.aperture_blades, number(d, 'aperture_ratio', held),
                           number(d, 'aperture_rotation', held)]
    if 'focus' in groups:                           # where the focus lies is a decision only while depth of field is on
        target = d.focus_object
        row['focus'] = [number(d, 'focus_distance', held), None if target is None else
                        [target.name_full, d.focus_subtarget, place(target.evaluated_get(graph), graph, held)]] if d.use_dof else None
    for entry in paths:
        if entry.startswith('camera.'):
            row[entry] = plain(ob.path_resolve(entry[7:]))
    led = bool(held and held['lead'])
    if times:
        row['exposure'] = []
    for t in moments if led and moments is not None else times:
        whole = math.floor(f + t)
        scene.frame_set(whole, subframe=f + t - whole)
        graph = graph_of(scene)
        if led:                                     # and at every moment at which anything of the two files is rendered
            played(held, graph, f + t, f in held['seams'])
        if t in times:                              # the camera, at the moments the renderer reads the camera at
            row['exposure'].append(lens_row(cam.evaluated_get(graph), graph, held))
    return {k: plain(v) for k, v in row.items()}


def scene_row(scene, groups, paths):
    """What is read of the scene and its world at the frame the scene is at."""
    sc = scene.evaluated_get(graph_of(scene))
    r, c = sc.render, sc.cycles
    row = dict(pixel=[r.pixel_aspect_x, r.pixel_aspect_y])
    if 'shutter' in groups:
        curve = r.motion_blur_shutter_curve
        row['shutter'] = [r.use_motion_blur, r.motion_blur_shutter, r.motion_blur_position,
                          [[list(p.location), p.handle_type] for p in curve.curves[0].points] if curve else [],
                          c.rolling_shutter_type, c.rolling_shutter_duration]
    for entry in paths:
        root, _, path = entry.partition('.')
        if root in ('scene', 'world'):
            row[entry] = plain((sc if root == 'scene' else sc.world).path_resolve(path))
    return {k: plain(v) for k, v in row.items()}


def alone(scene, cam):
    """A scene that holds the camera and nothing else. What the camera hangs on (parents, the targets of its
    constraints and drivers) is evaluated with it, because it depends on them; the rest of the set is not."""
    tmp = bpy.data.scenes.new(TMP)
    tmp.collection.objects.link(cam)
    target = cam.data.dof.focus_object
    if target is not None and target.name not in tmp.collection.objects:
        tmp.collection.objects.link(target)
    tmp.camera = cam
    tmp.frame_start, tmp.frame_end = scene.frame_start, scene.frame_end
    a, b = scene.render, tmp.render
    b.fps, b.fps_base, b.frame_map_old, b.frame_map_new = a.fps, a.fps_base, a.frame_map_old, a.frame_map_new
    return tmp


def in_order():
    """Why the open file must be read in ONE pass, frame after frame ('' where nothing in it says so): what makes
    the state at a frame hang on the frames played before it. A simulation that runs as the file plays or reads a
    cache (a rigid body world; a cloth, soft body, fluid, dynamic paint or particle modifier, baked or not; a
    simulation zone in geometry nodes), and a driver that reads the value it writes (it gets the value of the
    evaluation before). Several loads of such a file would share a cache, or step a solver each on its own. What
    this cannot see (a ring of drivers or constraints through several things, whatever else keeps a state from one
    evaluation to the next) needs no name here: a process that reads a later part plays every frame before it first
    (parts(), read())."""
    def zone(tree, seen):
        if tree is None or tree.name_full in seen:
            return False
        seen.add(tree.name_full)
        return any(n.bl_idname in ZONES or zone(getattr(n, 'node_tree', None), seen) for n in tree.nodes)

    for sc in bpy.data.scenes:
        if sc.rigidbody_world is not None:
            return 'scene %s has a rigid body world' % sc.name_full
    for o in bpy.data.objects:
        for m in o.modifiers:
            if m.type in SIMULATED:
                return '%s has a modifier that is simulated (%s)' % (o.name_full, m.type)
            if m.type == 'NODES' and zone(m.node_group, set()):
                return '%s has geometry nodes with a simulation zone (%s)' % (o.name_full, m.name)
    for idb in datablocks():
        for kind, fc in curves_of(idb):
            if kind != 'driver':
                continue
            try:
                head, prop, i = path_parts(fc.data_path)
                mine = (struct_key(idb.path_resolve(head) if head else idb), prop)
            except Exception:
                continue
            for v in fc.driver.variables:
                for t in v.targets:
                    if t.id is None:
                        continue
                    try:
                        if v.type == 'TRANSFORMS':  # the place of a thing, read by a driver on a value of that place
                            bone = t.id.pose.bones.get(t.bone_target) if t.bone_target and getattr(t.id, 'pose', None) else None
                            read = (struct_key(bone or t.id), prop if prop in PLACE or prop.startswith('delta_') else None)
                        elif v.type == 'SINGLE_PROP':
                            head, name, _ = path_parts(re.sub(r'\.[xyzw]$', '', t.data_path))      # (location.x: a component by its letter)
                            read = (struct_key(t.id.path_resolve(head) if head else t.id), name)
                        else:
                            continue
                    except Exception:
                        continue
                    if read == mine:
                        return 'a driver of %s reads the value it writes (%s)' % (called(idb), fc.data_path)
    return ''


def threads():
    """The threads this Blender was started with (-t), 0 where it was left to take every CPU."""
    args = sys.argv[:sys.argv.index('--')] if '--' in sys.argv else sys.argv
    return next((int(b) for a, b in zip(args, args[1:]) if a in ('-t', '--threads') and b.isdigit()), 0)


def shares(held, todo, asked=None):
    """How the frames of a file that is read on its own data are dealt out to processes: ([the frames of each, in
    order], None), or ([todo], why the file is read in one pass). asked: the SPEC's `parts` (tests and
    measurements). Not asked: ONE pass. A process that reads a later part must first play every frame before it
    as one pass plays it (parts()), or a state that an earlier frame left in the file is lost; the last process
    then does a whole pass, so several are no faster than one and nothing deals them out by itself. Where they are
    asked for, they read only a file in which the search found no second writer and nothing it cannot tell (only
    then what a load plays does not hang on the load) and in which nothing says that several loads would share a
    cache or a solver (in_order())."""
    if not asked:
        return [todo], 'one process: no more were asked for (a process that reads a later part plays every frame before it first: several are no faster than one)'
    if held['writers']:
        return [todo], 'the search named a writer: with it nothing says that one more load of the file plays the same'
    why = in_order()
    if why:
        return [todo], why + ': a frame of such a file hangs on the frames played before it'
    n = min(int(asked), len(todo))
    if n < 2:
        return [todo], 'one process was asked for'
    cut = [round(i * len(todo) / n) for i in range(n + 1)]
    return [todo[a:b] for a, b in zip(cut, cut[1:])], None


def forget(held):
    """Drop all that played() and place() kept of the frames read so far (what raw_of() takes of `held`): for a
    process that played the frames before its own (read(play=)). The file stays where the playing left it."""
    for e in held['lead']:
        e['got'] = []
    for c in held['carry']:
        c['rel'], c['basis'], c['own'] = [], [], []
    for a in held['locals'].values():
        a['rows'] = []
    held['moments'], held['every'], held['notes'] = [], [], {}


def raw_of(held, frames):
    """All that one process read of a file on its own data, as plain values and arrays: the rows of its frames and
    what played() kept."""
    return dict(frames=frames, moments=list(held['moments']), names=[e['name'] for e in held['lead']] + [c['name'] for c in held['carry']] + list(held['locals']),
                got=[np.array(e['got'], dtype=np.float64) for e in held['lead']],
                rel=[np.array(c['rel'], dtype=np.float64).reshape(-1, 4, 4) for c in held['carry']],
                basis=[np.array(c['basis'], dtype=np.float64).reshape(-1, 4, 4) for c in held['carry']], own=[list(c['own']) for c in held['carry']],
                locals=[np.array(a['rows'], dtype=np.float64).reshape(-1, 4, 4) for a in held['locals'].values()],
                notes=dict(held['notes']), every=list(held['every']))


def join(raws, shared, todo, within):
    """The readings of several processes as the one reading of the file. raws: raw_of() of each, in the order of
    their frames; every one after the first begins with the last frame of the one before it (a seam), which both
    reached by playing the shot from its first frame, each in its own load of the file. At a seam the two must
    have read the same to the last bit: the row of the frame, every led component, every place and own value of
    rule 4c at every moment of the frame, and where every object of the scene is in the world. Then two loads of
    the file played it the same in all that is read here, the second reading of the seam is dropped and the rest is
    put behind what came before. Returns (raw, None), or (None, why): a seam that differs (the file is then read in
    one pass), or a joined reading that does not hold every frame and every moment once and in order. within: the
    moments within a frame at which what the data leads was read (read()'s `moments`, or its `times`)."""
    m, out = 1 + len(within), None
    for k, raw in enumerate(raws):
        if out is None:
            out = dict(raw, frames=dict(raw['frames']), own=[list(o) for o in raw['own']], notes=dict(raw['notes']))
            continue
        seam = shared[k]
        if raw['names'] != out['names'] or len(raw['moments']) < m or len(out['moments']) < m:
            return None, 'part %d did not read the same things as the part before it' % (k + 1)
        now = lambda rows, i: [row for at, row in rows if at <= i][-1]
        n = len(out['moments'])
        same = (raw['frames'].get(seam) == out['frames'].get(seam) and raw['moments'][:m] == out['moments'][-m:]
                and all(a[:m].tobytes() == b[-m:].tobytes() for key in ('got', 'rel', 'basis', 'locals') for a, b in zip(raw[key], out[key]))
                and all(now(a, i) == now(b, n - m + i) for a, b in zip(raw['own'], out['own']) for i in range(m))
                and raw['every'][:m] == out['every'][-m:] and len(raw['every']) >= m)
        if not same:
            return None, ('frame %d reads otherwise in a second process that played the same frames before it: what this file plays is not '
                          'determined by the file' % seam)
        for key in ('got', 'rel', 'basis', 'locals'):
            out[key] = [np.concatenate([b, a[m:]]) for a, b in zip(raw[key], out[key])]
        for rows, mine in zip(raw['own'], out['own']):
            mine.extend((n + at - m, row) for at, row in rows if at >= m)
        out['moments'] = out['moments'] + raw['moments'][m:]
        out['frames'].update((f, row) for f, row in raw['frames'].items() if f != seam)
        out['notes'].update(raw['notes'])
        out['every'] = raw['every']
    if (list(out['frames']) != list(todo) or out['moments'] != [x for f in todo for x in [f] + [f + t for t in within]]
            or any(len(a) != len(out['moments']) for key in ('got', 'rel', 'basis', 'locals') for a in out[key])):
        return None, 'the parts did not join to every frame and every moment once and in order'
    return out, None


def parts(held, deal, whole, frames, spec, clock=None):
    """A file on its own data read by several processes (deal: the frames of each, shares()). This process reads
    the first share (whole(f): the row of a frame, put into `frames`), while one more Blender for every other
    share, started as this one was (the same program, file and threads, no scripts of the file), loads the file
    again, plays every frame of the shares before its own as one pass plays them (read(play=): the reading itself,
    of which it keeps nothing), and then reads the last frame of the share before its own and its own
    (read(only=)). spec: what they are told (groups, paths, times, data, moments). Returns None when the readings
    are joined (join()): `frames` and `held` are then what one pass over the file leaves. Else why they are not:
    `frames` and `held` then hold what this process read, and the caller reads on from there, which is the one
    pass. clock: the task's Clock (rule 11), by which this process waits for the others no longer than the task
    has time."""
    folder, crew = tempfile.mkdtemp(prefix='samecam-'), []
    try:
        each = threads()
        try:
            for k in range(1, len(deal)):
                job = os.path.join(folder, 'part%d' % k)
                with open(job + '.json', 'w') as f:
                    json.dump(dict(spec, play=[f for share in deal[:k] for f in share][:-1], only=[deal[k - 1][-1]] + deal[k], out=job + '.raw'), f)
                cmd = ([bpy.app.binary_path, '-b', '--disable-autoexec', bpy.data.filepath] + (['-t', str(each)] if each else [])
                       + ['--python-exit-code', '1', '-P', os.path.abspath(__file__), '--', '--part', job + '.json'])
                with open(job + '.log', 'w') as log:
                    crew.append((job, subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT)))
        except OSError as e:
            return 'no more processes could be started: %r' % (e,)
        held['seams'] = (deal[0][-1],)
        for f in deal[0]:
            frames[f] = whole(f)
        raws = [raw_of(held, frames)]
        for k, (job, p) in enumerate(crew):
            while clock is not None and p.poll() is None:       # (refused where the task's time ends before the process does)
                try:
                    p.wait(timeout=1.0)
                except subprocess.TimeoutExpired:
                    clock.check(waits='; it waits for the process that reads part %d of %d of the file' % (k + 2, len(deal)))
            if p.wait() != 0 or not os.path.isfile(job + '.raw'):
                with open(job + '.log', errors='replace') as log:
                    return 'the process that read part %d of %d failed (exit %s): %s' % (k + 2, len(deal), p.returncode, log.read()[-300:].strip())
            with open(job + '.raw', 'rb') as f:
                raws.append(pickle.load(f))
        raw, why = join(raws, [None] + [share[-1] for share in deal[:-1]], [f for share in deal for f in share],
                        spec['times'] if spec['moments'] is None else spec['moments'])
        if why:
            return why
        frames.update(raw['frames'])
        for e, got in zip(held['lead'], raw['got']):
            e['got'] = [float(v) for v in got]
        for c, rel, basis, own in zip(held['carry'], raw['rel'], raw['basis'], raw['own']):
            c['rel'], c['basis'], c['own'] = list(rel), list(basis), own
        for a, rows in zip(held['locals'].values(), raw['locals']):
            a['rows'] = list(rows)
        held['moments'] = raw['moments']
        held['notes'].update(raw['notes'])
        return None
    finally:
        for job, p in crew:
            if p.poll() is None:
                p.kill()
                p.wait()
        shutil.rmtree(folder, ignore_errors=True)


def read(scene, groups=GROUPS, paths=(), most=MOST, frames=None, times=None, data=None, moments=None, asked=None, only=None, clock=None, play=()):
    """{'range': [first, last, fps], 'camera': name, 'how': ..., 'frames': {frame: {group or path: value}}} of the
    open file. frames: [first, last] to read a stretch of the shot only. times: the moments within a frame to read
    the camera at (default: those of this file's own exposure); two files are compared at the same moments, so a
    shutter that a shot does not protect may differ without the camera's path being called another. data: {'sid',
    'folder'} of a file that is compared on its own motion data (derive(); the reading then has `derived`).
    moments: for such a file, the moments within a frame at which what the data leads is read (moments_of() of the
    two files that are compared; default: `times`). Such a file, when data leads it, is read in one pass by this
    process, or by several where they are asked for (asked: how many; shares(), parts()); derived['read'] says how
    many read it, and why where it was one. only: this process is one of them: these frames, in this order, and what is
    returned is raw_of() of it; play: the frames of the shot before them, which it reads first as one pass reads
    them and of which it keeps nothing, so that the file stands at its first frame as it stands there in one pass.
    clock: (the task's Clock, this file, the file that is still to come or None): every frame that this process
    reads of the whole scene is counted on it (rule 11)."""
    cam = scene.camera
    if cam is None:
        raise ValueError('the scene has no camera')
    keep = scene.frame_current
    if data:                                        # every process begins a reading the same way, and so stands where one pass stands: the open
        graph_of(scene)                             # file evaluated once where it was saved (rule 9 has asked the film's file there already:
    held = derive(scene, data) if data else None    # nothing is evaluated twice), then the lock's rules, which play it (derive())
    todo = frames_of(scene, most, frames) if only is None else list(only)
    out = dict(range=[scene.frame_start, scene.frame_end, scene.render.fps / scene.render.fps_base], camera=cam.name, frames={})
    times = exposure(scene, cam) if times is None else list(times)
    out['times'] = times
    if held is not None:
        moments = sorted(set(moments) | set(times)) if moments is not None else None
        out['derived'] = dict({k: held[k] for k in ('block', 'led', 'need', 'by', 'rules', 'why', 'pin', 'wrote')}, channels=sorted(set(held['bound'].values())),
                              engine=str(scene.render.engine), read=None)
    if 'shutter' in groups and scene.render.use_motion_blur:
        out['object_blur'] = {o.name_full: [bool(o.cycles.use_motion_blur), bool(o.cycles.use_deform_motion), int(o.cycles.motion_steps)]
                              for o in scene.objects}
        if held is not None:                        # the camera of the shot by itself: it may be another object in the other file (differ)
            out['derived']['shot_camera'] = [cam.name_full, [bool(cam.cycles.use_motion_blur), bool(cam.cycles.use_deform_motion), int(cam.cycles.motion_steps)]]
    world = scene.world
    moving = (animated(scene) or animated(world) or animated(getattr(world, 'node_tree', None))
              or any(m.camera is not None for m in scene.timeline_markers) or scene.rigidbody_world is not None
              or bool(held and held['lead']))       # what the data leads is read as the whole file plays (rule 4b)

    def whole(f):
        row = camera_row(scene, cam, f, groups, paths, times, held, moments)
        if times or moments:
            scene.frame_set(f)
        if scene.camera != cam:
            raise ValueError('the camera changes inside the shot (frame %d)' % f)
        row.update(scene_row(scene, groups, paths))
        return row

    def counted(f):                                 # ... as a frame of the pass that the task's clock counts (rule 11)
        row = whole(f)
        if clock:
            clock[0].frame()
        return row

    if only is not None:                            # one of several processes: its frames, the first of them the seam with the one before
        for f in play:                              # ... after every frame before them, read as one pass reads it: what a frame leaves in the
            whole(f)                                # file for the frames after it (a value a ring of drivers keeps) is then there as in one pass
        forget(held)
        held['seams'] = (todo[0], todo[-1])
        return raw_of(held, {f: whole(f) for f in todo})
    tmp = None
    try:
        if not moving and len(todo) > PROBES:
            try:
                tmp = alone(scene, cam)
                probes = sorted({todo[round(i * (len(todo) - 1) / (PROBES - 1))] for i in range(PROBES)})
                full = {f: whole(f) for f in probes}
                fixed = {k: v for k, v in full[probes[0]].items() if k == 'pixel' or k == 'shutter' or k.startswith(('scene.', 'world.'))}
                if any({k: v for k, v in full[f].items() if k in fixed} != fixed for f in probes):
                    raise ValueError('the scene changes though nothing in it is animated')
                for f in todo:
                    row = camera_row(tmp, cam, f, groups, paths, times, held)
                    if f in full and dict(row, **fixed) != full[f]:
                        raise ValueError('the camera alone reads otherwise than in its scene (frame %d)' % f)
                    out['frames'][f] = dict(row, **fixed)
                out['how'] = 'the camera alone, checked against the whole scene at %d frames' % len(probes)
            except Exception as e:                  # whatever does not hold there: the slow way, which is the scene itself
                out['frames'], out['quick_refused'] = {}, repr(e)[:200]
        if not out['frames']:
            if clock:
                clock[0].begin('read', clock[1], len(todo), clock[2])
            if held and held['lead']:               # by several processes where the file and the node allow it, else in one pass
                deal, one = shares(held, todo, asked)
                if one is None:
                    if clock:                       # this process reads the first share; the others read theirs beside it
                        clock[0].plan('read', clock[1], len(deal[0]), clock[2])
                    one = parts(held, deal, counted, out['frames'], dict(groups=list(groups), paths=list(paths), times=times, data=data, moments=moments),
                                clock and clock[0])
                    if one and clock:               # not joined: this process reads on, and the rest is its own
                        clock[0].plan('read', clock[1], len(todo) - len(out['frames']), clock[2])
                out['derived']['read'] = dict(parts=1 if one else len(deal), why=one)
            for f in todo:
                if f not in out['frames']:
                    out['frames'][f] = counted(f)
            out['how'] = 'the whole scene at every frame'
    finally:
        if tmp is not None:
            bpy.data.scenes.remove(tmp)
        scene.frame_set(keep)
    if held is not None:
        out['derived'].update(led_report(held))
    return out


def close(a, b, tol):
    if isinstance(a, bool) or isinstance(b, bool) or isinstance(a, str) or isinstance(b, str) or a is None or b is None:
        return a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b or abs(a - b) <= tol
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(close(x, y, tol) for x, y in zip(a, b))
    return a == b


LENS = ('its place', 'the kind of lens', 'lens', 'ortho_scale', 'shift_x', 'shift_y', 'sensor_fit', 'sensor_width', 'sensor_height', 'clip_start', 'clip_end')
OWN = ('parent inverse', 'rotation mode', 'location', 'rotation', 'scale', 'delta location', 'delta rotation', 'delta scale')


def spot(key, a, b, tol):
    """Where two values of a reading of one frame differ first: (the place in words, the two values there). key: the
    group or path the values belong to; the camera's row and a place read as own values are named part by part."""
    words, kind = [], key
    while isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        i = next((i for i, (x, y) in enumerate(zip(a, b)) if not close(x, y, tol)), None)
        if i is None:
            break
        if kind == 'exposure':
            words.append('moment %d of the exposure' % (i + 1))
            kind = 'camera'
        elif kind == 'camera':
            words.append(LENS[i] if i < len(LENS) else 'value %d' % i)
            kind = 'place' if i == 0 else ''
        elif kind == 'focus':
            words.append('the focus distance' if i == 0 else 'what the focus follows')
            kind = '' if i == 0 else 'target'
        elif kind == 'target':
            words.append(('its name', 'its subtarget', 'its place')[i] if i < 3 else 'value %d' % i)
            kind = 'place' if i == 2 else ''
        elif kind == 'place' and a[:1] == [HELD]:
            kind = 'way'
        elif kind == 'place':
            words.append('the world matrix, row %d' % (i + 1))
            kind = ''
        elif kind == 'way':
            words.append('the own values of the thing itself' if i == 0 else 'the own values of the object %d up its way to the root' % i)
            kind = 'own'
        elif kind == 'own':
            words.append(OWN[i] if i < len(OWN) else 'value %d' % i)
            kind = ''
        else:
            words.append('[%d]' % i)
        a, b = a[i], b[i]
    if kind == 'place' and isinstance(a, list) and isinstance(b, list):
        words.append('read as own values on what the data carries in one file and as the world matrix in the other')
    elif kind == 'way' and isinstance(a, list) and isinstance(b, list):
        words.append('%d objects on the way to the root against %d' % (len(a), len(b)))
    return ', '.join(words).replace(', [', ' ['), a, b


def steps_rule(old, new, need_new, wrote_old, wrote_new):
    """Rule 1 of the header for one object of a file with other data. old, new: [use_motion_blur, use_deform_motion,
    motion_steps] in the film's file and in the new one; need_new: what the new file's data needs for it (derive;
    None where it hangs on no bound channel or its motion blur is off); wrote_old, wrote_new: the number the record
    of each file's build says the kit wrote on it (kit_wrote; None: it wrote none). Returns True: the row passes
    by the rule; False: it is refused by it (also where the two rows are equal); None: the kit wrote neither
    number, or a flag differs: the film's row is the standard, as without data."""
    kit_old = wrote_old is not None and wrote_old == old[2]
    kit_new = wrote_new is not None and wrote_new == new[2] == need_new
    if old[:2] != new[:2] or not (kit_old or kit_new):
        return None
    if kit_old and kit_new:
        return True
    if kit_new:
        return old[2] < new[2]                      # the film shows the author's number, and the kit raised it for this data
    return need_new == new[2] < old[2]              # the author's number is under the film's: what this data needs, and lower


def carried(name, film, new, moments, there_film, there_new, tolerance):
    """Rule 4c for one object or bone with a led place that both files have: (sentences, moments at which nothing
    could be said). film, new: its entries of `carry` in the two readings (led_report); there_film, there_new: the
    `locals` of the two readings; moments: the frames and moments both were read at."""
    out = []
    if film['under'] != new['under']:
        return ['%s hangs under %s in the file and under %s in the film\'s: other data carries it' % (
            name, new['under'] or 'nothing that data leads', film['under'] or 'nothing that data leads')], 0
    marks = sorted({i for i, row in film['own']} | {i for i, row in new['own']})       # its own values that no channel leads, wherever one changes
    rows = [dict(film['own']), dict(new['own'])]
    for m in marks:
        x, y = (side[max(i for i in side if i <= m)] for side in rows)
        if not close(x, y, tolerance):
            where, p, q = spot('own', x, y, tolerance)
            out.append('frame %.9g: %s is not as in the film\'s in its own values that no channel leads (%s: %s against %s)' % (
                moments[m], name, where or 'as a whole', json.dumps(p)[:80], json.dumps(q)[:80]))
            break
    # where it is: what carries it in the film's file (its place there with its own values taken out), under its own values in this file
    rel, basis = new['rel'], new['basis']
    ok = np.isfinite(film['rel']).all(axis=(1, 2)) & np.isfinite(rel).all(axis=(1, 2)) & (np.linalg.cond(film['basis']) < 1e9)
    want = np.zeros_like(rel)
    want[ok] = film['rel'][ok] @ np.linalg.inv(film['basis'][ok]) @ basis[ok]
    over = np.abs(rel - want) / new['tol']
    over[~ok] = 0.0
    bad = (over > 1.0).any(axis=(1, 2))
    if bad.any():
        m = int(np.argmax(bad))
        r, c = (int(v) for v in np.unravel_index(int(np.argmax(over[m])), (4, 4)))
        text = ('frame %.9g: %s is not carried as in the film\'s: %s it is at (%s) in the file, and would be at (%s) if what carries it stood as in the film\'s '
                '(%s: %.9g against %.9g, %.3g times what is allowed; at %d of %d moments read)') % (
            moments[m], name, 'on %s' % new['under'] if new['under'] else 'in the world', ', '.join('%.6g' % v for v in rel[m][:3, 3]),
            ', '.join('%.6g' % v for v in want[m][:3, 3]), '%s of its place' % 'xyz'[r] if c == 3 and r < 3 else 'its turn or size, row %d column %d' % (r + 1, c + 1),
            want[m][r, c], rel[m][r, c], over[m][r, c], int(bad.sum()), len(moments))
        if film['way'] != new['way']:
            text += '; it hangs on %s in the file and on %s in the film\'s' % (' on '.join(new['way']) or 'nothing', ' on '.join(film['way']) or 'nothing')
        first = next((t for t in new['way'] if t in there_film and t in there_new and not np.allclose(there_new[t][m], there_film[t][m], rtol=0.0, atol=float(new['tol'].min()))), None)
        text += ('; the first on its way whose own place differs: %s' % first if first else
                 '; nothing on its way that both files have stands otherwise by itself: what it hangs on, how, or its parent inverse differs')
        out.append(text)
    return out, int((~ok).sum())


def differ(a, b, tolerance=0.0, most=12, held=None, tally=None):
    """What differs between two readings, as texts (at most `most`, then a count). [] when they are the same shot.
    Two readings with `derived` (read(..., data=...): a file on other motion data against the film's) are compared
    by the four rules of the header; held: a list that gets one entry for every object whose motion steps differ
    from the film's and pass by rule 1; tally: a dict that gets how many objects, how many values of a frame and
    how many sentences of rule 4 differ in all, and `carried`: what rule 4c compared."""
    out, objects, led, hung = [], 0, 0, None
    if a['range'] != b['range']:
        out.append('frame range or rate: %s against %s' % (a['range'], b['range']))
    if sorted(a['frames']) != sorted(b['frames']):
        out.append('read at other frames')
        return out
    da, db = a.get('derived'), b.get('derived')
    if (da is None) != (db is None):
        out.append('one of the two files was read on its motion data and the other was not')
        return out
    if db is not None and db['block'] and not (db['rules'] and all(db['rules'].get(k) is True for k in RULES)):
        out.append('the file is not what the kit derives from its own data (%s): %s' % (
            ', '.join(k for k in RULES if not (db['rules'] or {}).get(k)), '; '.join(db.get('why') or ['the rules of the lock were not run'])[:400]))
    by_record = db is not None and db['led']        # rule 1 is read from the records of the two builds
    if db is not None:
        for which, d in (('the file', db), ('the film\'s file', da)):
            texts = list(d['writers']) + list(d['off'])
            if d['led'] and d.get('engine') != ENGINE:      # another renderer: what cannot be told is never a pass
                texts.append('it is rendered by %s, not by Cycles: at which moments within a frame that renderer reads what the data leads is not known to '
                             'the kit, so it cannot be told whether the file plays its data wherever it is rendered' % d.get('engine'))
            if by_record and d['record'] is not True:
                texts.append('the record of the kit\'s own writing (%s, the shot\'s data) is not beside it: no motion steps can be taken for the kit\'s' % '/'.join(RECORD))
            led += len(texts)
            out += ['%s: %s' % (which, t) for t in texts[:max(0, most - len(out))]]
        both = sorted(set(da['carry']) & set(db['carry']))       # rule 4c: every thing with a led place that both files have
        only = sorted(set(da['carry']) ^ set(db['carry']))
        hung = dict(things=len(both), moments=len(db['moments']), unread=0, only=only[:most])
        texts = ['%s has a place that data leads in %s only: in the other file no channel leads it, and nothing holds it to anything there' % (
            name, 'the file' if name in db['carry'] else 'the film\'s file') for name in only]
        if da['moments'] != db['moments']:
            texts += ['the two files were not read at the same moments: what carries a led thing cannot be compared'] if both else []
        else:
            for name in both:
                some, unread = carried(name, da['carry'][name], db['carry'][name], db['moments'], da['locals'], db['locals'], tolerance)
                texts += some
                hung['unread'] += unread
        led += len(texts)
        out += texts[:max(0, most - len(out))]
    aa, bb = a.get('object_blur') or {}, b.get('object_blur') or {}
    for name in sorted(aa.keys() & bb.keys()):      # an object only one of them has was added or taken away by the setting
        rule = steps_rule(aa[name], bb[name], db['need'].get(name), da['wrote'].get(name), db['wrote'].get(name)) if by_record else None
        if rule is True or (rule is None and aa[name] == bb[name]):
            if aa[name] != bb[name] and held is not None:       # the numbers a reader checks the rule with
                held.append(dict(object=name, film=aa[name][2], variant=bb[name][2], film_needs=da['need'].get(name), variant_needs=db['need'].get(name),
                                 film_wrote=da['wrote'].get(name), variant_wrote=db['wrote'].get(name), channel=db['by'].get(name)))
            continue
        objects += 1
        if len(out) < most:
            out.append('object %s takes part in the motion blur otherwise (%s against %s)' % (name, aa[name], bb[name]) + ('' if rule is None else (
                ': by the records of the two builds the kit wrote %s on the film\'s and %s on this one, whose data needs %s' % (
                    da['wrote'].get(name, 'no number'), db['wrote'].get(name, 'no number'), db['need'].get(name, 'none')))))
    ca, cb = (da or {}).get('shot_camera'), (db or {}).get('shot_camera')
    if ca and cb and ca[1] != cb[1] and (ca[0] != cb[0] or ca[0] not in aa or cb[0] not in bb):     # the camera of the shot where no row above holds it:
        text = 'the camera of the shot (%s in the film\'s, %s in the file) takes part in the motion blur otherwise (%s against %s)' % (ca[0], cb[0], ca[1], cb[1])
        objects, out = objects + 1, out + [text][:max(0, most - len(out))]      # another object in one of the files, or one not among the scene's objects
    n = rows = len(out)
    for f in sorted(a['frames']):
        ra, rb = a['frames'][f], b['frames'][f]
        for key in sorted(set(ra) | set(rb)):
            if key not in ra or key not in rb or not close(ra[key], rb[key], tolerance):
                n += 1
                if len(out) < most and db is not None and key in ra and key in rb:      # on the data: the first place where the two differ, by name
                    where, x, y = spot(key, ra[key], rb[key], tolerance)
                    out.append('frame %d: %s differs (%s: %s against %s)' % (f, key, where or 'as a whole', json.dumps(x)[:160], json.dumps(y)[:160]))
                elif len(out) < most:
                    out.append('frame %d: %s differs (%s against %s)' % (f, key, json.dumps(ra.get(key))[:160], json.dumps(rb.get(key))[:160]))
    if db is not None and n > rows:                 # a place that was read as the world matrix because its way is not plain: say so first
        notes = ['%s: the place of %s was read as its world matrix, which the data moves, because its way to the root is not plain (%s); hang it on what '
                 'the data carries by plain parenting, without constraint, driver or rigid body, and it is held to its own values there'
                 % (which, text.split(': ', 1)[0], text.split(': ', 1)[1]) for which, d in (('the file', db), ('the film\'s file', da)) for text in d['not_plain']]
        out[:0] = notes
    if tally is not None:
        tally.update(objects=objects, values=n - rows, led=led, carried=hung)
    if n > most:
        out.append('... %d differences in all' % n)
    return out


class Refused(Exception):
    """The comparison ends with these sentences: before the files are read, or by rule 11 while they are."""


class Clock:
    """Rule 11: the time that the task of the comparison has, and what the comparison still has to do in it.
    path: the file into which the node wrote the end of the task (seconds of the epoch; variant.py names it in the
    SPEC as `until` of `data`), or None: a comparison that is told no end is held to none; a file that cannot be
    read as a time leaves the sentence `unread`, with which main() refuses. What is still to do is
    counted in frames of THIS process: frames to read (the rest of the file at hand and, while the film's file is
    read, as many of the other one) and frames to ask as a render (by_velocity()). A frame costs what the frames of
    the pass at hand have cost after its first (which loads); a cost that is not measured yet counts as nothing.
    From the FIRST-th frame of every pass on, after every frame, what is still to do at these costs is held against
    the time that is left less RESERVE, and where it does not fit the comparison is refused there with the numbers
    ("cannot be told"). It is never made over fewer frames or moments instead, and it never passes."""

    def __init__(self, path=None):
        self.end, self.began, self.left, self.cost, self.at, self.size, self.unread = None, time.time(), {}, {}, None, '', None
        if path:
            try:
                with open(path) as f:
                    end = float(f.read().strip())
                if not math.isfinite(end) or end <= 0:
                    raise ValueError('%r is no time' % (end,))
                self.end = end
            except (OSError, ValueError) as e:      # (main() refuses with it)
                self.unread = ('cannot be told: the end of the task could not be read (%s: %r): whether the comparison fits the time of its task '
                               'is not known' % (path, e))

    def plan(self, kind, side, n, then=None):
        """n frames of this process are still to do: kind ('read' or 'ask') of the file `side`. then: the file that
        is still to come, which is counted with as many."""
        self.left[(kind, side)] = n
        if then is not None:
            self.left[(kind, then)] = n

    def begin(self, kind, side, n, then=None):
        """A pass begins (plan(), and its frames are counted from here)."""
        self.plan(kind, side, n, then)
        self.at = [(kind, side), 0, None]

    def frame(self):
        """A frame of the pass at hand is done."""
        key, n, t0 = self.at
        now, n = time.time(), n + 1
        self.left[key] = max(0, self.left[key] - 1)
        if n == 1:
            t0 = now
        else:
            self.cost[key[0]] = (now - t0) / (n - 1)
        self.at = [key, n, t0]
        if n >= FIRST:
            self.check(now)

    def check(self, now=None, waits=''):
        """Refused where what is still to do does not fit the time that is left. waits: what this process waits for
        while it has nothing to do itself (the processes that read the other parts of a file)."""
        if self.end is None:
            return
        now = time.time() if now is None else now
        todo = {k: sum(n for (kind, _), n in self.left.items() if kind == k) for k in ('read', 'ask')}
        need, have = sum(todo[k] * self.cost.get(k, 0.0) for k in todo), self.end - RESERVE - now
        if need > have:
            cost = {k: ('%.2f s each' if self.cost[k] >= 1 else '%.3f s each') % self.cost[k] if k in self.cost else 'a cost that is not measured yet (counted as nothing)'
                    for k in todo}
            raise Refused(['cannot be told: the comparison does not fit the time that its task has left. %sStill to do in this process: %d frames '
                           'to read at %s and %d frames to ask as a render at %s, about %d s in all%s; the task has %s for it (it ends at %s, and '
                           '%g s before that are kept for what follows the last frame). The comparison is not made over fewer frames or moments '
                           'instead' % (self.size, todo['read'], cost['read'], todo['ask'], cost['ask'], math.ceil(need), waits,
                                        '%d s left' % have if have >= 0 else 'no time left', time.strftime('%H:%M:%S', time.localtime(self.end)), RESERVE)])

    def record(self):
        """What the report keeps of it: the task's end as it was read, when the comparison began, how long it has
        taken, what a frame cost, and how many frames this process still had to read or to ask (none, at the end
        of a comparison that was made)."""
        return dict(until=self.end, began=round(self.began, 1), took=round(time.time() - self.began, 1), cost={k: round(v, 3) for k, v in self.cost.items()},
                    left=sum(self.left.values()))

def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def resize(path, size):
    """Save the file again at another size of the same shape. Returns what was done."""
    bpy.ops.wm.open_mainfile(filepath=path, use_scripts=False)
    r = bpy.context.scene.render
    was = [r.resolution_x, r.resolution_y]
    if abs(size[0] * was[1] - size[1] * was[0]) > 0.01 * size[1] * was[0]:
        raise ValueError('%d x %d is another shape of picture than %d x %d' % (size[0], size[1], was[0], was[1]))
    r.resolution_x, r.resolution_y, r.resolution_percentage = size[0], size[1], 100
    bpy.context.preferences.filepaths.save_version = 0           # no copy of the old file beside it
    bpy.ops.wm.save_mainfile(compress=True)
    return dict(resized=size, was=was, blend_sha256=sha(path))


def main():
    a = sys.argv[sys.argv.index('--') + 1:]
    if a[0] == '--part':                            # one of several processes that read a file on its own data (parts())
        with open(a[1]) as f:
            job = json.load(f)
        raw = read(bpy.context.scene, job['groups'], job['paths'], times=job['times'], data=job['data'], moments=job['moments'], only=job['only'],
                   play=job['play'])
        with open(job['out'], 'wb') as f:
            pickle.dump(raw, f)
        sys.exit(0)
    other, spec, report = a[0], json.loads(a[1]), a[2]
    rep = dict(same=False, against=other, problems=[])
    mine = bpy.data.filepath
    clock = None
    try:
        groups, paths = split(spec.get('protect'))
        most, tol, part = int(spec.get('most') or MOST), float(spec.get('tolerance', 1e-6)), spec.get('frames')
        rep.update(groups=groups, paths=paths, tolerance=tol, against_sha256=sha(other))     # which file it was compared with
        data = spec.get('data')                     # a shot on other motion data than the film's: each file is read on its own
        if data:
            with open(report, 'w') as f:            # rule 11: what a task that ends before the comparison does leaves behind, by name
                json.dump(dict(rep, problems=['cannot be told: the comparison had not ended when this was read (it began at %s and writes what it '
                                              'finds here at its end): a task that ends before the comparison does leaves this sentence'
                                              % time.strftime('%H:%M:%S')]), f, indent=1)
            bind = contracts(data['new'], data['old'])       # rule 5: the same channels, bound the same way, before anything is read
            if not bind['same']:
                rep['derived'] = dict(sid=data['sid'], contracts=bind)
                raise Refused(['the two contracts: ' + t for t in bind['differ']])
            scene = bpy.context.scene
            if scene.camera is None:
                raise ValueError('the scene has no camera')
            moving = [moment_writers() if led_by(data['new'], data['sid']) else []]      # rule 7, before a frame of either file is read
            beyond = [outside(scene) if led_by(data['new'], data['sid']) else []]
            laid = [exposed(scene, groups)]         # rule 8
            lost, through = [unplayed(scene, data['new'], data['sid'])], [layer_of(scene).name]      # rule 9
            times, looks = exposure(scene, scene.camera), [] if moving[0] else [blur(scene)]
            bpy.ops.wm.open_mainfile(filepath=other, use_scripts=False)      # the film's file first: the moments are those of both files
            moving.append(moment_writers() if led_by(data['old'], data['sid']) else [])
            beyond.append(outside(bpy.context.scene) if led_by(data['old'], data['sid']) else [])
            laid.append(exposed(bpy.context.scene, groups))
            lost.append(unplayed(bpy.context.scene, data['old'], data['sid']))
            through.append(layer_of(bpy.context.scene).name)
            unlike = exposed_differ(laid[0], laid[1], tol)
            unlike += ['cannot be told: in %s %s, the layer its window stood at when it was saved and through which the comparison plays it: what that '
                       'layer does not play is read as it stands in the file, not as the data leads it' % (side, t)       # rule 9, with what rule 8 found
                       for side, found in zip(('the file', 'the film\'s file'), lost) for t in found]
            if any(moving) or any(beyond) or unlike:        # the moments may not be one set for all frames, lie outside the frames compared, or are not
                rep['derived'] = dict(sid=data['sid'], contracts=bind, animated=moving, outside=beyond, exposed=[x[0] for x in laid])      # the same in the two
                rep['derived'].update(unplayed=lost, layer=through)                                                                        # files; or a led thing is not played
                raise Refused(['cannot be told: in %s %s: Cycles may then read a frame at moments that change from frame to frame, and the comparison '
                               'reads every frame at the moments of the settings as they stand' % (side, t)
                               for side, found in zip(('the file', 'the film\'s file'), moving) for t in found] +
                              ['cannot be told: in %s %s: Cycles then reads the frame before and the frame after every frame, and the frame before the '
                               'first and the one after the last are not among the frames that are compared' % (side, t)
                               for side, found in zip(('the file', 'the film\'s file'), beyond) for t in found] + unlike)
            looks.append(blur(bpy.context.scene))
            grid = moments_of(looks, times)
            clock = Clock(data.get('until'))        # rule 11: the task's end, before a frame is read
            if clock.unread:
                raise Refused([clock.unread])
            count = len(frames_of(bpy.context.scene, most, part))
            clock.size = 'It is made over %d frames at %d moments each, in two files. ' % (count, 1 + len(set(grid) | set(times)))
            for side, look in zip(SIDES, looks):
                clock.plan('ask', side, count if look['on'] else 0)
            old = read(bpy.context.scene, groups, paths, most, part, times=times, data=dict(sid=data['sid'], folder=data['old']), moments=grid,
                       asked=spec.get('parts'), clock=(clock, SIDES[1], SIDES[0]))
            heavy = [{}, {}]                        # rule 10: what weighs a velocity, of the new file and of the film's
            along = [None, by_velocity(bpy.context.scene, old['frames'], heavy[1], (clock, SIDES[1])) if looks[1]['on'] else []]      # asked as a render is handed
            bpy.ops.wm.open_mainfile(filepath=mine, use_scripts=False)                                                         # each file, at the frames read of it
            new = read(bpy.context.scene, groups, paths, most, part, times=times, data=dict(sid=data['sid'], folder=data['new']), moments=grid,
                       asked=spec.get('parts'), clock=(clock, SIDES[0], None))
            along[0] = by_velocity(bpy.context.scene, new['frames'], heavy[0], (clock, SIDES[0])) if looks[0]['on'] else []
        else:
            new = read(bpy.context.scene, groups, paths, most, part)
            bpy.ops.wm.open_mainfile(filepath=other, use_scripts=False)
            old = read(bpy.context.scene, groups, paths, most, part, times=new['times'])     # at the same moments of each frame
        rep['frames'] = len(new['frames'])
        rep['range'] = new['range']
        rep['how'] = [new.get('how'), old.get('how')]
        rep['exposure'] = len(next(iter(new['frames'].values())).get('exposure') or []) if new['frames'] else 0
        held, tally = ([], {}) if data else (None, None)
        rep['problems'] = differ(old, new, tol, held=held, tally=tally)
        if data:
            rep['problems'] += weighed_differ(heavy[0], heavy[1], tol)       # rule 10
        rep['same'] = not rep['problems']
        hung = tally.pop('carried', None) if data else None
        if data:
            def how(reading, key):                  # how a place was read in a file: by its own values on what the data carries, or as the world matrix
                row = next(iter(reading['frames'].values()), {}).get(key)
                spot = row[0] if key == 'camera' else (row[1] or [None, None, None])[2] if row else None
                return None if spot is None else 'own values' if spot[:1] == [HELD] else 'world matrix'
            rep['derived'] = dict(sid=data['sid'], block=new['derived']['block'], led=new['derived']['led'], rules=new['derived']['rules'],
                                  why=new['derived']['why'], pin=new['derived']['pin'], channels=new['derived']['channels'], steps=held,
                                  camera=[how(new, 'camera'), how(old, 'camera')], focus=[how(new, 'focus'), how(old, 'focus')], differences=tally, carried=hung,
                                  contracts=bind, engine=[x['engine'] for x in looks], velocity=along, animated=moving, outside=beyond,
                                  exposed=[x[0] for x in laid],
                                  unplayed=lost, layer=through,
                                  weighed=[weighed_record(heavy[0], new['frames']), weighed_record(heavy[1], old['frames'])],
                                  clock=clock.record(),
                                  grid=dict(steps=[x['steps'] for x in looks], camera=[x['camera'] for x in looks], above=[x['above'] for x in looks],
                                            moments=len(grid), at=grid))
            for key in ('record', 'played', 'writers', 'off', 'hang', 'not_plain', 'read'):     # rule 4 and the records, of the new file and of the film's
                rep['derived'][key] = [new['derived'][key], old['derived'][key]]
    except Refused as e:
        rep['problems'] += e.args[0]
        if clock is not None and 'derived' not in rep:      # refused by rule 11: what the clock knew
            rep['derived'] = dict(sid=data['sid'], contracts=bind, clock=clock.record())
    except Exception as e:
        rep['problems'].append('could not be compared: %r' % (e,))
    if rep['same'] and spec.get('resize'):
        try:
            rep.update(resize(mine, [int(x) for x in spec['resize']]))
        except Exception as e:
            rep['same'] = False
            rep['problems'].append('could not be saved at another size: %r' % (e,))
    with open(report, 'w') as f:
        json.dump(rep, f, indent=1)
    print('SAMECAM', 'same' if rep['same'] else 'DIFFERENT', '; '.join(rep['problems'][:4]))
    sys.exit(0 if rep['same'] else 1)


if __name__ == '__main__':
    main()
