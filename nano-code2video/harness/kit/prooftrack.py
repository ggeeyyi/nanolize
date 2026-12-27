# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Where the data puts the picture: the screen path of regions of a saved shot, once as the file moves them and once
as the data alone moves them. No render is needed for the paths.

  blender -b --disable-autoexec out/scene_s1.blend -P ~/kit/prooftrack.py -- --data out/data --contract out/contracts.json
          --shot S1 --out track.json [--frames 1:240 | 1,2,3] [--frames-before N] [--boxes '[[x0,y0,x1,y1], ...]']
          [--channels cam,arm] [--seconds 600]
          [--burst DIR --burst-frames A:B --burst-width 640 --burst-samples 16 --burst-seconds 600] [--exposed [--geometry]]

kit/proofs.py compares what this writes with the shifts it measures in rendered frames (`proofs.py frames`). A
picture can move for two reasons: the channels of the data, bound to things by the contract (block `data`), or
anything else in the file (a shake keyed afterwards, a curve with a noise modifier, an animation made by hand). So
two paths are written for every region of the frame:

  file   the saved file as it is: every frame is set and the region's points are brought to the screen
  data   every action and every NLA track in the file is taken off (things stay where the middle frame has them;
         parents, constraints and drivers stay), and at each frame only the bound channels are set, with the numbers
         read from the data folder at that frame's moment. Nothing of the file's own curves is in this path.

A region is a box of the frame: the ones given, else the shot's `targets` of the contract (a `box`, or the screen
box of the things a `part` names) and a 4 x 3 grid of the whole frame. In each box 25 rays leave the camera at the
middle frame; what a ray meets is followed on its thing (where it meets nothing: a point far away in the world).
The region's move from frame to frame is the median move of its points. A point follows its thing's placement,
not a deformation (a mesh bent by bones or by a modifier is followed as if it were rigid).

The clock is the scene's: frame f of a shot with N frames of earlier shots before it is the moment (N + f - 1) /
fps (--frames-before; default: counted from the contract). Where the shutter is open after the frame's moment
(motion blur that starts on the frame), the middle of the exposure is used, since that is where a blurred picture
sits. A frame the data does not cover gets no `data` place: nothing is guessed beyond the data's ends.

The camera is followed by itself as well (`camera` in what is written): 25 points that stand still in the world, far
away, and the camera's place, once as the file has them and once as the data alone has them. Where the two differ
from frame to frame, something that is not a bound channel turns or carries the camera. This needs no picture and
no region: it is exact, and a pane in front of the lens does not hide it.

--exposed (off unless asked for; kit/proofs.py asks when a scene's config says "proof_picture": "exposed") writes the
same two paths as the camera exposes them and as the picture shows them: every place is the mean over the open
shutter at the renderer's own moments, rays meet only what renders, a region of a named part is the thing itself
(the middle of its box, its size on the screen and how much of it is seen, frame by frame), and a region of the
grid says how alike its points are predicted to move. See exposed().

--geometry (off unless asked for, read only with --exposed; kit/proofs.py asks when a scene's config says
"proof_geometry": true) follows a thing by its geometry as it is evaluated at every state, where the data's side
changes that geometry: the middle and the reach of a named thing are those of the box of its evaluated geometry at
that state, and a point rides the evaluated surface it was met on. See "a thing by its geometry" below.

--burst renders consecutive frames of the file as it is (before anything is taken off), small and with few samples
on the CPU, for a shot of which no consecutive rendered frames exist: a sampled reel cannot show a fast movement.
Nothing is saved to the scene file. Prints lines that begin with PROOFTRACK."""
import json
import os
import re
import sys
import time
import traceback
from pathlib import Path

sys.pycache_prefix = '/dev/null'
sys.dont_write_bytecode = True

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import telemetry  # noqa: E402  (the reader of the data folder; numpy only)
import idpass  # noqa: E402  (its `clear`: the marks of a thing the count of what a camera sees looks through)

SUB = 5                    # rays a side in each region
FAR = 1.0e5                # metres along a ray that meets nothing
ROWS, COLS = 3, 4          # the grid of the whole frame, as kit/motionview.py has it
SMALL = 0.06               # a region is at least this share of the frame on each side: less cannot be measured in a picture


def to_view(sc, cam, point):
    """Where a world point lands in the picture. The bent lens of a small camera (kit/camlike.py, a shot with
    `camera_kind`) has a projection of its own, which world_to_camera_view does not know."""
    if cam.data.type == 'PANO' and cam.data.get('camlike_lens'):
        import camlike
        return camlike.to_view(sc, cam, point)
    return world_to_camera_view(sc, cam, point)


def options(argv):
    import argparse
    ap = argparse.ArgumentParser(prog='prooftrack.py')
    ap.add_argument('--data', required=True)
    ap.add_argument('--contract', required=True)
    ap.add_argument('--shot', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--frames')
    ap.add_argument('--frames-before', type=int)
    ap.add_argument('--boxes')
    ap.add_argument('--channels')
    ap.add_argument('--seconds', type=float, default=600.0)
    ap.add_argument('--lens-rays', action='store_true')
    ap.add_argument('--see', action='store_true')
    ap.add_argument('--burst')
    ap.add_argument('--burst-frames')
    ap.add_argument('--burst-width', type=int, default=640)
    ap.add_argument('--burst-samples', type=int, default=16)
    ap.add_argument('--burst-seconds', type=float, default=600.0)
    ap.add_argument('--exposed', action='store_true')
    ap.add_argument('--geometry', action='store_true')
    return ap.parse_args(argv)


def frame_list(text, n):
    """'3:40' or '1,2,3' as a list of frames inside the shot; nothing: every frame."""
    if not text:
        return list(range(1, n + 1))
    if ':' in text:
        a, b = (int(x) for x in text.split(':'))
        return list(range(max(1, a), min(n, b) + 1))
    return sorted({int(x) for x in text.split(',') if x.strip() and 1 <= int(x) <= n})


def shot_of(con, sid):
    """(the shot of the contract, the frames of the shots before it)."""
    before = 0
    for s in con.get('shots') or []:
        if str(s.get('id')).upper() == str(sid).upper():
            return s, before
        before += int(s.get('frames') or 0)
    return None, 0


def exposure_middle(sc):
    """How many frames after a frame's own moment the middle of its exposure lies (0 without motion blur)."""
    r = sc.render
    if not getattr(r, 'use_motion_blur', False):
        return 0.0
    pos = getattr(r, 'motion_blur_position', None) or getattr(getattr(sc, 'cycles', None), 'motion_blur_position', 'CENTER')
    return {'START': 0.5, 'END': -0.5}.get(pos, 0.0) * float(r.motion_blur_shutter)


def set_frame(sc, x):
    f = int(np.floor(x))
    sc.frame_set(f, subframe=float(x - f))


# ---------------------------------------------------------------- what a channel drives (the contract's words)
def _split(path):
    """A path from an object as (path of the thing that owns the property, the property, a component or None)."""
    m = re.fullmatch(r'(.*[^\]"\'])\[(\d+)\]', path)
    index = None
    if m:                                            # "location[2]": a component written into the path
        path, index = m.group(1), int(m.group(2))
    if path.endswith(('"]', "']")):                  # a custom property: modifiers["Nodes"]["Socket_2"]
        i = path.rfind('[')
        return path[:i].rstrip('.'), path[i:], index
    i = path.rfind('.')
    if i > path.rfind(']'):
        return path[:i], path[i + 1:], index
    return '', path, index


def resolve(ch):
    """The thing in the open file that a channel of the contract drives: (owner, property or None for a pose,
    components or None). `to` names an object, or "materials:Glass" another datablock; `bone` a pose bone of it.
    A LookupError says what is not there. Where the kit has its module for data (kit/channels.py), that module's
    own answer is taken, so that the check sets what a build keys."""
    mod = telemetry.reader()
    if mod is not None and hasattr(mod, 'target') and ch.get('to') and ch.get('kind'):
        return mod.target(ch)
    to = str(ch.get('to') or '')
    if ':' in to:
        kind, name = to.split(':', 1)
        coll = getattr(bpy.data, kind, None)
        idb = coll.get(name) if hasattr(coll, 'get') else None
    else:
        idb = bpy.data.objects.get(to)
    if idb is None:
        raise LookupError('%s: nothing of that name in the file' % (to or '(no `to`)'))
    owner = idb
    if ch.get('bone'):
        owner = idb.pose.bones.get(ch['bone']) if getattr(idb, 'pose', None) else None
        if owner is None:
            raise LookupError('%s has no pose bone %s' % (to, ch['bone']))
    if ch.get('kind') == 'pose':
        return owner, None, None
    head, prop, index = _split(str(ch.get('path') or ''))
    try:
        owner = owner.path_resolve(head) if head else owner
        owner.path_resolve(prop)
    except (ValueError, AttributeError, TypeError) as e:
        raise LookupError('%s has no %s (%s)' % (to, ch.get('path'), str(e)[:80]))
    return owner, prop, ch.get('index', index)


def plain_path(path):
    """A property's path without its component: location[0], location.x and location are one property."""
    return re.sub(r'(\[\d+\]|\.[xyzw])$', '', str(path).replace("'", '"'))


def led_path(idb, owner, prop):
    """The path of a property a channel leads, from its datablock, as a driver's variable names it."""
    head = ''
    if owner != idb:
        try:
            head = owner.path_from_id()
        except (ValueError, AttributeError):
            head = ''
    return plain_path(head + ('' if not head or str(prop).startswith('[') else '.') + str(prop))


def _continuous(q):
    """Quaternions w x y z of length one, each on the side of the one before it (q and -q are the same turn)."""
    q = np.array(q, np.float64)
    q /= np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-300)
    q[1:] *= np.cumprod(np.where((q[1:] * q[:-1]).sum(axis=1) < 0, -1.0, 1.0))[:, None]
    return q


def bound(con, D, only=None):
    """The channels the contract binds, each ready to be set: [{name, owner, parts: [(property, components, values)]}],
    and what was left out, with the reason."""
    use, out = [], dict(applied=[], held=[], free=[], not_found={})
    for ch in (con.get('data') or {}).get('channels') or []:
        name = ch.get('name')
        if ch.get('kind') == 'free' or not ch.get('to'):
            out['free'].append(name)
            continue
        if only and name not in only:
            out['held'].append(name)
            continue
        try:
            if name not in D:
                raise LookupError('the data has no channel of that name')
            owner, prop, index = resolve(ch)
            v = np.asarray(D[name], np.float64)
            if ch.get('kind') == 'pose':
                if v.ndim != 2 or v.shape[1] not in (6, 7):
                    raise LookupError('a pose channel is (N, 6) or (N, 7); this one is %s' % (v.shape,))
                if v.shape[1] == 7:
                    owner.rotation_mode = 'QUATERNION'
                    parts = [('location', None, v[:, :3]), ('rotation_quaternion', None, _continuous(v[:, 3:]))]
                else:
                    if owner.rotation_mode in ('QUATERNION', 'AXIS_ANGLE'):
                        owner.rotation_mode = 'XYZ'
                    parts = [('location', None, v[:, :3]), ('rotation_euler', None, np.unwrap(v[:, 3:], axis=0))]
            else:
                parts = [(prop, index, v)]
            use.append(dict(name=name, owner=owner, parts=parts))
            out['applied'].append(name)
        except LookupError as e:
            out['not_found'][str(name)] = str(e)
    return use, out


def put(owner, prop, index, v):
    """Write one sampled value into a property: a number, the first components, or the components `index` names."""
    v = np.atleast_1d(np.asarray(v, np.float64))
    if prop.startswith('['):                         # a custom property
        key = prop[1:-1].strip('"\'')
        cur = owner[key]
        if hasattr(cur, '__len__') and not isinstance(cur, str):
            for k, x in zip(index if isinstance(index, (list, tuple)) else range(len(v)) if index is None else [int(index)], v):
                cur[k] = float(x)
            owner[key] = cur
        else:
            owner[key] = float(v[0])
        return
    cur = getattr(owner, prop)
    if hasattr(cur, '__len__') and not isinstance(cur, str):
        for k, x in zip(index if isinstance(index, (list, tuple)) else range(len(v)) if index is None else [int(index)], v):
            cur[k] = float(x)
    else:
        setattr(owner, prop, float(v[0]))


def hold(sc):
    """Take every action and every NLA track off every datablock of the file: things stay where the frame that is
    set has them. Returns how many datablocks had some."""
    n = 0
    seen = set()

    def off(idb):
        nonlocal n
        if idb is None or idb.as_pointer() in seen:
            return
        seen.add(idb.as_pointer())
        ad = getattr(idb, 'animation_data', None)
        if ad is not None and (ad.action is not None or len(ad.nla_tracks)):
            n += 1
            ad.action = None
            for tr in list(ad.nla_tracks):
                ad.nla_tracks.remove(tr)
        off(getattr(idb, 'node_tree', None))         # the nodes inside a material, a world, a light, a scene
        off(getattr(idb, 'shape_keys', None))
    for attr in dir(bpy.data):
        coll = getattr(bpy.data, attr, None)
        if isinstance(coll, bpy.types.bpy_prop_collection):
            for idb in coll:
                if isinstance(idb, bpy.types.ID):
                    off(idb)
    return n


def moved_by(idb):
    """What moves a datablock in the file by itself (what hold() takes off it): {"id", "kind", "curves", "paths", "nla"},
    or None where nothing does. For the camera's row of --exposed: what moves a camera beside the data is said with it."""
    ad = getattr(idb, 'animation_data', None)
    if ad is None or (ad.action is None and not len(ad.nla_tracks)):
        return None
    try:
        fcs = list(ad.action.fcurves) if ad.action is not None else []
    except Exception:                                # an action kept in layers
        fcs = [fc for layer in ad.action.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]
    return dict(ptr=idb.as_pointer(), id=idb.name, kind=type(idb).__name__, curves=len(fcs), nla=len(ad.nla_tracks),
                paths=sorted({str(fc.data_path) for fc in fcs})[:6])


# ---------------------------------------------------------------- regions and their points
def regions_of(sc, dg, shot, given, evaluated=False):
    """The boxes to follow: [{box, what, part}]. evaluated (--geometry): a named thing's box on the screen is taken from
    the box of each object's geometry as the depsgraph has it evaluated, read of the evaluated object itself."""
    out = []
    if given:
        return [dict(box=[float(v) for v in b], what='given', part=None) for b in given]
    cam = sc.camera.evaluated_get(dg)
    for t in (shot or {}).get('targets') or []:
        if not isinstance(t, dict):
            continue
        if isinstance(t.get('box'), (list, tuple)) and len(t['box']) == 4:
            out.append(dict(box=[float(v) for v in t['box']], what='target box', part=None))
        elif t.get('part'):
            xs, ys = [], []
            for ob in sc.objects:
                if ob.name.startswith(str(t['part'])) and not ob.hide_render:
                    mw = ob.evaluated_get(dg).matrix_world
                    for c in (ob.evaluated_get(dg).bound_box if evaluated else ob.bound_box):
                        q = to_view(sc, cam, mw @ Vector(c))
                        if q.z > 0:
                            xs.append(q.x)
                            ys.append(1.0 - q.y)
            if xs:
                x0, x1, y0, y1 = max(0.0, min(xs)), min(1.0, max(xs)), max(0.0, min(ys)), min(1.0, max(ys))
                if x1 - x0 < SMALL:
                    x0, x1 = max(0.0, (x0 + x1 - SMALL) / 2), min(1.0, (x0 + x1 + SMALL) / 2)
                if y1 - y0 < SMALL:
                    y0, y1 = max(0.0, (y0 + y1 - SMALL) / 2), min(1.0, (y0 + y1 + SMALL) / 2)
                if x1 > x0 and y1 > y0:
                    out.append(dict(box=[x0, y0, x1, y1], what='target %s' % t['part'], part=str(t['part'])))
    for i in range(ROWS):
        for j in range(COLS):
            out.append(dict(box=[j / COLS, i / ROWS, (j + 1) / COLS, (i + 1) / ROWS], what='grid %s%d' % ('abc'[i], j + 1), part=None))
    return out


def _clear(mat):
    """Does this material let the picture behind it through? The shader at its output is a Glass, Refraction or
    Transparent one, or a Principled one whose transmission is set over a half or whose alpha under a half."""
    nt = mat.node_tree if mat is not None and mat.use_nodes else None
    out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None) if nt is not None else None
    if out is None or not out.inputs['Surface'].is_linked:
        return False
    n = out.inputs['Surface'].links[0].from_node
    if n.type in ('BSDF_GLASS', 'BSDF_TRANSPARENT', 'BSDF_REFRACTION'):
        return True
    if n.type == 'BSDF_PRINCIPLED':
        t, a = n.inputs.get('Transmission Weight') or n.inputs.get('Transmission'), n.inputs.get('Alpha')
        return bool((t is not None and not t.is_linked and t.default_value >= 0.5) or (a is not None and not a.is_linked and a.default_value < 0.5))
    return False


def _veiled(mat):
    """May this material show what is behind it in part? Its surface is a mix or a sum of shaders with a see-through
    one among them (Transparent, Glass, Refraction), or a Principled one whose transmission or alpha a node drives,
    or lies between none and all. How much of the picture is then the surface and how much what is behind it the
    file does not say without being rendered. (What lets the picture through altogether is _clear().)"""
    nt = mat.node_tree if mat is not None and mat.use_nodes else None
    out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None) if nt is not None else None
    if out is None or not out.inputs['Surface'].is_linked:
        return False
    seen, todo = set(), [out.inputs['Surface'].links[0].from_node]
    while todo:
        n = todo.pop()
        if n.name in seen:
            continue
        seen.add(n.name)
        if n.type in ('MIX_SHADER', 'ADD_SHADER'):
            todo += [l.from_node for i in n.inputs if i.type == 'SHADER' for l in i.links]
        elif n.type in ('BSDF_GLASS', 'BSDF_TRANSPARENT', 'BSDF_REFRACTION'):
            return True
        elif n.type == 'BSDF_PRINCIPLED':
            t, a = n.inputs.get('Transmission Weight'), n.inputs.get('Alpha')
            t = n.inputs.get('Transmission') if t is None else t
            if (t is not None and (t.is_linked or t.default_value > 0.0)) or (a is not None and (a.is_linked or a.default_value < 1.0)):
                return True
    return False


def _face_material(ob, dg, index):
    """The material of the face a ray met (None where the thing has none, or is no mesh of faces)."""
    try:
        oe = ob.evaluated_get(dg)
        slots = oe.material_slots
        return slots[oe.data.polygons[index].material_index].material if len(slots) else None
    except Exception:
        return None


def through(ob):
    """Is this thing looked through and not at? A thing that belongs to the camera (a pane or a filter before the
    lens: the camera's kit marks it `c2v_before_lens`; it stands still in the frame whatever the camera does), and a
    thing of clear glass (a window: the picture shows what is behind it, and that moves otherwise than the glass):
    one its maker marked `c2v_clear`, water on or before a pane (`wet_layer` of kit/wet.py), as the count of what
    a camera sees looks through them (kit/idpass.py, CLEAR and WET), or one whose materials are clear."""
    if ob.get('c2v_before_lens') or idpass.clear(ob):
        return True
    mats = [m.material for m in ob.material_slots]
    return bool(mats) and all(_clear(m) for m in mats)


def lens_ray(sc, ce, u, v):
    """The ray of a place of the picture (u across, v down, 0 to 1) through the bent lens of the camera's kit:
    (origin, direction) in the world, or None for a camera that has no such lens (kit/camlike.py ray())."""
    if ce.data.type != 'PANO' or not ce.data.get('camlike_lens'):
        return None
    import camlike
    return camlike.ray(sc, ce, u, 1.0 - v)


def hidden(sc, dg, pts):
    """The share of the points that the camera cannot see at the frame that is set because something that renders
    stands between: a straight line from the camera to each point (through what is looked through, through()).
    None where no point has a place. A lens bends nothing here: the line from the camera's place to a point is
    the light's own way for every lens with one centre."""
    ce = sc.camera.evaluated_get(dg)
    mw = ce.matrix_world.copy()
    origin, ortho = mw.translation.copy(), ce.data.type == 'ORTHO'
    back = (mw.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
    n = hid = 0
    for p in pts:
        if p['ob'] is None and p['thing'].startswith('('):
            continue
        w = p['ob'].evaluated_get(dg).matrix_world @ p['local'] if p['ob'] is not None else p['world']
        start = w + back * max(0.0, (w - origin).dot(-back)) if ortho else origin
        d = w - start
        dist = d.length
        if dist < 1e-9:
            continue
        d, n, eps = d / dist, n + 1, 1e-3 * dist + 1e-4
        at, left = start, dist - eps
        for _ in range(8):
            hit, loc, _n, _i, ob, _m = sc.ray_cast(dg, at, d, distance=max(left, 0.0))
            if not hit or ob is None:
                break
            if through(ob) or ob.hide_render:
                left -= (loc - at).length + 1e-4
                at = loc + d * 1e-4
                continue
            hid += 1
            break
    return (hid / float(n)) if n else None


def spread_of(pos):
    """How far the steps of a region's points lie from their median step, for each frame after the first: the
    median distance in px (None where fewer than three points have both places). pos: (F, P, 2)."""
    out = [None]
    for i in range(1, len(pos)):
        both = np.isfinite(pos[i]).all(axis=1) & np.isfinite(pos[i - 1]).all(axis=1)
        if both.sum() < 3:
            out.append(None)
            continue
        st = pos[i][both] - pos[i - 1][both]
        out.append(round(float(np.median(np.hypot(*(st - np.median(st, axis=0)).T))), 4))
    return out


def points_of(sc, dg, reg, looked=None, lens_rays=False, shown=None, on=None):
    """What 25 rays through a box meet at the frame that is set: points that ride on their things. A ray goes on
    through what is looked through (through(); their names are added to the set `looked`). shown: a rule that
    says whether the picture shows a thing as a surface at all (rendered(); --exposed); a ray goes on through
    what it does not. on (--geometry): a rule that says where on its thing's evaluated surface a point lies
    (on_face()); the point then carries that as `on`."""
    ce = sc.camera.evaluated_get(dg)
    mw = ce.matrix_world.copy()
    tr, br, bl, tl = [Vector(v) for v in ce.data.view_frame(scene=sc)]
    origin, ortho = mw.translation.copy(), ce.data.type == 'ORTHO'
    x0, y0, x1, y1 = reg['box']
    pts = []
    for a in range(SUB):
        for b in range(SUB):
            u, v = x0 + (x1 - x0) * (a + 0.5) / SUB, y0 + (y1 - y0) * (b + 0.5) / SUB
            pc = tl + (tr - tl) * u + (bl - tl) * v
            bent = lens_ray(sc, ce, u, v) if lens_rays else None
            if bent is not None:
                start, d = bent
            elif ortho:
                start = mw @ Vector((pc.x, pc.y, 0.0))
                d = (mw.to_3x3() @ Vector((0.0, 0.0, -1.0))).normalized()
            else:
                start, d = origin, ((mw @ pc) - origin).normalized()
            hit, loc, _n, face, ob, mat = sc.ray_cast(dg, start, d)
            fm = None                                # --exposed: the material of the face met (a pane that is one face of a wall is looked through like a pane by itself)
            for _ in range(8 if shown is None else 24):   # a pane before the lens, a window: on to what the picture shows
                if not hit or ob is None:
                    break
                fm = _face_material(ob, dg, face) if shown is not None else None
                if not (through(ob) or (shown is not None and (not shown(ob) or (fm is not None and _clear(fm))))):
                    break
                if looked is not None:
                    looked.add(ob.name)
                hit, loc, _n, face, ob, mat = sc.ray_cast(dg, loc + d * 1e-4, d)
            if not hit or ob is None:
                pts.append(dict(thing='(nothing: far away)', ob=None, world=start + d * FAR))
                continue
            own = ob.evaluated_get(dg).matrix_world
            if all(abs(own[i][j] - mat[i][j]) < 1e-4 * max(1.0, abs(own[i][j])) for i in range(4) for j in range(4)):
                pts.append(dict(thing=ob.name, ob=ob, local=own.inverted() @ loc))
                if on is not None:
                    pts[-1]['on'] = on(ob.evaluated_get(dg), face, pts[-1]['local'])
            else:                                    # an instance: the point stays where it is in the world
                pts.append(dict(thing=ob.name + ' (instance)', ob=None, world=loc.copy()))
                if shown is not None:                # --exposed: unless what places the instance is found, and then it rides that
                    via = _instancer(dg, ob, mat)
                    if via is not None:
                        pts[-1].update(via=via, source=ob, local=mat.inverted() @ loc)
            fm = _face_material(ob, dg, face) if shown is not None else None
            if fm is not None and _veiled(fm):       # --exposed: the picture may show what is behind this surface, in part: the file does not say how much
                pts[-1]['veiled'] = True
    if reg.get('part'):                              # a named thing: follow it, not what stands behind it
        mine = [p for p in pts if p['thing'].startswith(reg['part'])]
        pts = mine or pts
    return pts


def _instancer(dg, ob, mat):
    """What places this instance of `ob` (met by a ray, with the placement `mat`): the thing that instances a
    collection, when the instance is where that thing, the collection's offset and the object's own placement put
    it (an instance in an instance, of a particle system or of geometry nodes: None, and its points stay where
    they are in the world)."""
    close = lambda m, n: all(abs(m[i][j] - n[i][j]) < 1e-4 * max(1.0, abs(m[i][j])) for i in range(4) for j in range(4))
    for inst in dg.object_instances:
        if not inst.is_instance or inst.instance_object is None or inst.parent is None or inst.instance_object.original != ob:
            continue
        if not close(inst.matrix_world, mat):
            continue
        par = inst.parent.original
        if getattr(par, 'instance_type', None) == 'COLLECTION' and par.instance_collection is not None and close(_through(dg, par, ob), mat):
            return par
        return None
    return None


def _through(dg, par, ob):
    """Where an object of an instanced collection is in the world now: the instancer's placement, the collection's
    offset taken off, the object's own placement."""
    return par.evaluated_get(dg).matrix_world @ Matrix.Translation(-par.instance_collection.instance_offset) @ ob.evaluated_get(dg).matrix_world


def _world(dg, p):
    """Where a point of points_of() is in the world now."""
    if p.get('via') is not None:
        return _through(dg, p['via'], p['source']) @ p['local']
    return p['ob'].evaluated_get(dg).matrix_world @ p['local'] if p['ob'] is not None else p['world']


def far_points(sc, dg, box=(0.3, 0.3, 0.7, 0.7), lens_rays=False):
    """Points that stand still in the world, far away, along 25 rays through the middle of the frame as the frame
    that is set has it. Nothing is looked for along the rays: a pane in front of the lens, a window or a wall
    is passed through. On the screen such a point moves only when the camera turns or its lens changes."""
    ce = sc.camera.evaluated_get(dg)
    mw = ce.matrix_world.copy()
    tr, br, bl, tl = [Vector(v) for v in ce.data.view_frame(scene=sc)]
    origin, ortho = mw.translation.copy(), ce.data.type == 'ORTHO'
    x0, y0, x1, y1 = box
    pts = []
    for a in range(SUB):
        for b in range(SUB):
            u, v = x0 + (x1 - x0) * (a + 0.5) / SUB, y0 + (y1 - y0) * (b + 0.5) / SUB
            pc = tl + (tr - tl) * u + (bl - tl) * v
            bent = lens_ray(sc, ce, u, v) if lens_rays else None
            if bent is not None:
                start, d = bent
            elif ortho:
                start, d = mw @ Vector((pc.x, pc.y, 0.0)), (mw.to_3x3() @ Vector((0.0, 0.0, -1.0))).normalized()
            else:
                start, d = origin, ((mw @ pc) - origin).normalized()
            pts.append(dict(thing='(a point far away)', ob=None, world=start + d * FAR))
    return pts


def places(sc, dg, pts, rx, ry):
    """Where the points are on the screen now: (P, 2) in pixels of the frame from the top left, nan behind the camera."""
    cam = sc.camera.evaluated_get(dg)
    out = np.full((len(pts), 2), np.nan)
    for k, p in enumerate(pts):
        w = _world(dg, p)
        q = to_view(sc, cam, w)
        if q.z > 0:
            out[k] = (q.x * rx, (1.0 - q.y) * ry)
    return out


def path_of(pos):
    """The path of a region from the places of its points over the frames, (F, P, 2): it starts at the median place
    and moves by the median move of the points that are seen at both frames. None where no point is seen."""
    out, cur = [], None
    for i in range(len(pos)):
        ok = np.isfinite(pos[i]).all(axis=1)
        if not ok.any():
            out.append(None)
            cur = None
            continue
        if cur is None or i == 0:
            cur = np.median(pos[i][ok], axis=0)
        else:
            both = ok & np.isfinite(pos[i - 1]).all(axis=1)
            cur = cur + np.median(pos[i][both] - pos[i - 1][both], axis=0) if both.any() else np.median(pos[i][ok], axis=0)
        out.append([round(float(cur[0]), 4), round(float(cur[1]), 4)])
    return out


# ---------------------------------------------------------------- a burst of consecutive frames
def burst(sc, folder, a, b, width, samples, seconds, log=print):
    """Render the frames a..b of the file as it is: small, few samples, on the CPU, the file's own motion blur. The
    noise of every frame is drawn anew (a pattern that stood still would read as a picture that does not move)."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    r = sc.render
    r.resolution_percentage = max(1, min(100, int(round(100.0 * width / max(r.resolution_x, 1)))))
    r.use_border = False
    r.use_persistent_data = True
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.color_depth = '8'
    r.image_settings.compression = 15
    if hasattr(r, 'compositor_device'):
        r.compositor_device = 'CPU'
    if r.engine == 'CYCLES':
        c = sc.cycles
        c.device = 'CPU'
        c.samples = int(samples)
        c.use_adaptive_sampling = False
        c.time_limit = 0
        c.use_denoising = False
        c.use_animated_seed = True
    t0, made = time.time(), {}
    for f in range(int(a), int(b) + 1):
        sc.frame_set(f)
        r.filepath = str(folder / ('%04d.png' % f))
        bpy.ops.render.render(write_still=True)
        if os.path.isfile(r.filepath):
            made[f] = r.filepath
        if time.time() - t0 > seconds:
            log('PROOFTRACK burst stopped at frame %d of %d..%d after %.0f s' % (f, a, b, time.time() - t0))
            break
    return dict(dir=str(folder), frames=sorted(made), engine=r.engine, samples=int(samples), percent=int(r.resolution_percentage),
                size=[int(r.resolution_x * r.resolution_percentage / 100), int(r.resolution_y * r.resolution_percentage / 100)],
                seconds=round(time.time() - t0, 1))


# ---------------------------------------------------------------- the picture as the camera exposes it (--exposed)
MOST_STEPS = 3             # the renderer's moments followed inside one exposure: 2 ** 3 + 1 at most


def as_rendered(sc):
    """Scene.ray_cast walks the file as a viewport shows it; the picture is what the renderer shows. Bring the
    first to the second for this process (nothing is saved): a thing or a collection is shown to the rays exactly
    when it is not hidden from the render, whatever its eye icon and its viewport switch say. Returns how many
    switches were changed. What stays different is named in docs/PROOF.md (modifiers that differ between viewport
    and render, displacement, hair, a switch that is keyed over the shot)."""
    n = 0
    for coll in bpy.data.collections:
        if coll.hide_viewport != coll.hide_render:
            coll.hide_viewport = coll.hide_render
            n += 1

    def layer(lc):
        nonlocal n
        if lc.hide_viewport:
            lc.hide_viewport = False
            n += 1
        for c in lc.children:
            layer(c)
    layer(bpy.context.view_layer.layer_collection)
    for ob in sc.objects:
        if ob.hide_viewport != ob.hide_render:
            ob.hide_viewport = ob.hide_render
            n += 1
        try:
            if ob.hide_get():
                ob.hide_set(False)
                n += 1
        except RuntimeError:                         # not in this view layer: the render does not have it either
            pass
    bpy.context.view_layer.update()
    return n


def rendered(sc):
    """A rule for points_of(): does the picture show this thing as a surface? Not a thing hidden from the render,
    not one the camera's rays do not see (Cycles: visible_camera off, a holdout), and not a mesh that carries a
    volume and no surface (a box of haze: the picture shows what is in and behind it)."""
    known = {}

    def volume_only(ob):
        mats = [m.material for m in getattr(ob, 'material_slots', ())]
        if not mats:
            return False
        for m in mats:
            nt = m.node_tree if m is not None and m.use_nodes else None
            out = next((x for x in nt.nodes if x.type == 'OUTPUT_MATERIAL' and x.is_active_output), None) if nt is not None else None
            if out is None or out.inputs['Surface'].is_linked or not out.inputs['Volume'].is_linked:
                return False
        return True

    def shown(ob):
        if ob.name not in known:
            known[ob.name] = not (ob.hide_render or not getattr(ob, 'visible_camera', True) or getattr(ob, 'is_holdout', False) or volume_only(ob))
        return known[ob.name]
    return shown


def _steps(ob):
    """At how many moments of an exposure the renderer reads this thing: 2 ** this + 1; 0: at the frame's own only."""
    c = getattr(ob, 'cycles', None)
    if c is None:
        return 1
    return int(c.motion_steps) if c.use_motion_blur else 0


def exposure(sc, things=()):
    """One exposure as the renderer takes it: the shutter's window around a frame (offsets in frames from the frame's
    own moment), the moments in it at which the things followed are read (2 ** steps + 1, the most any of them
    has, MOST_STEPS at most; between them the renderer draws straight pieces), the weight of each moment in the
    mean over the window (the straight pieces: half at both ends; times the file's shutter curve) and which of
    them is the frame's own moment. Without motion blur: that one moment."""
    r = sc.render
    on = bool(getattr(r, 'use_motion_blur', False)) and float(r.motion_blur_shutter) > 0
    pos = str(getattr(r, 'motion_blur_position', None) or getattr(getattr(sc, 'cycles', None), 'motion_blur_position', 'CENTER'))
    if not on:
        return dict(on=False, shutter=0.0, position=pos, steps=0, offsets=[0.0], weights=[1.0], own=0, rolling='NONE')
    s = float(r.motion_blur_shutter)
    first = {'START': 0.0, 'END': -s}.get(pos, -s / 2)
    steps = max(1, min(MOST_STEPS, max([_steps(ob) for ob in things] or [1])))
    n = 2 ** steps
    w = np.ones(n + 1)
    w[0] = w[-1] = 0.5
    try:
        cm = r.motion_blur_shutter_curve
        cm.initialize()
        w = w * np.array([max(0.0, float(cm.evaluate(cm.curves[0], j / n))) for j in range(n + 1)])
    except Exception:                                # no curve in this version: an even shutter
        pass
    if not w.sum() > 0:
        w = np.ones(n + 1)
    return dict(on=True, shutter=s, position=pos, steps=steps, offsets=[first + s * j / n for j in range(n + 1)],
                weights=[float(v) for v in w / w.sum()], own={'START': 0, 'END': n}.get(pos, n // 2),
                rolling=str(getattr(getattr(sc, 'cycles', None), 'rolling_shutter_type', 'NONE')))


def _joined(vals, steps, most, own):
    """Values at the 2 ** most + 1 moments of an exposure, (K, ...): what a renderer has at those moments that
    reads the thing at 2 ** steps + 1 of them and joins these by straight pieces (steps 0: the frame's own moment
    throughout)."""
    vals = np.asarray(vals, np.float64)
    k = vals.shape[0]
    if steps <= 0:
        return np.repeat(vals[own:own + 1], k, axis=0)
    if steps >= most or k < 3:
        return vals
    stride = 2 ** (most - steps)
    x = np.arange(k)
    lo = (x // stride) * stride
    hi = np.minimum(lo + stride, k - 1)
    t = ((x - lo) / float(stride)).reshape((k,) + (1,) * (vals.ndim - 1))
    return vals[lo] * (1 - t) + vals[hi] * t


def camera_state(sc, dg):
    """What a projection needs of the camera as it stands: its placement without scale (16 numbers) and three corners
    of its frame (9). Numbers, so that the renderer's straight pieces between two moments can be taken of them."""
    ce = sc.camera.evaluated_get(dg)
    return np.concatenate([np.array(ce.matrix_world.normalized(), np.float64).ravel(),
                           np.array([list(v) for v in ce.data.view_frame(scene=sc)[:3]], np.float64).ravel()])


def project(state, world, rx, ry, ortho=False, lens=None):
    """World points (P, 3) on the screen of a camera_state: (P, 2) in pixels from the top left, nan behind the
    camera. The arithmetic of bpy_extras.object_utils.world_to_camera_view, on numbers; lens: the bent lens of the
    camera's kit ({k, width_mm, height_mm, shift_x, shift_y}), projected by kit/proofsee.py project()."""
    if lens is not None:
        import proofsee
        return proofsee.project(np.asarray(world, np.float64).reshape(-1, 3), dict(matrix=state[:16].reshape(4, 4), bent=lens, shift_x=lens['shift_x'],
                                                                                    shift_y=lens['shift_y']), (rx, ry))[0]
    m, fr = state[:16].reshape(4, 4), state[16:].reshape(3, 3)
    rot = m[:3, :3] / np.maximum(np.linalg.norm(m[:3, :3], axis=0, keepdims=True), 1e-300)
    local = (np.asarray(world, np.float64).reshape(-1, 3) - m[:3, 3]) @ np.linalg.inv(rot).T
    z = -local[:, 2]
    k = np.ones(len(local)) if ortho else -z / fr[0, 2]
    with np.errstate(divide='ignore', invalid='ignore'):
        x = (local[:, 0] - fr[2, 0] * k) / ((fr[1, 0] - fr[2, 0]) * k)
        y = (local[:, 1] - fr[1, 1] * k) / ((fr[0, 1] - fr[1, 1]) * k)
    out = np.stack([x * rx, (1.0 - y) * ry], axis=1)
    out[~(z > 0)] = np.nan
    return out


def worlds(dg, pts):
    """Where the points are in the world now: (P, 3)."""
    out = np.empty((len(pts), 3))
    for k, p in enumerate(pts):
        out[k] = _world(dg, p)
    return out


def body_of(dg, obs):
    """What body() follows of a named thing: for each of its objects the middle of its box in the object's own
    coordinates, as the frame that is set has it, and how far the thing reaches from the middle of them all. Taken
    once: the thing is then followed by its placement, as the points of a region are (a change of shape moves
    neither)."""
    mids, corners = [], []
    for ob in obs:
        oe = ob.evaluated_get(dg)
        cs = [Vector(c) for c in oe.bound_box]
        mids.append((ob, sum(cs, Vector()) / 8.0))
        corners += [oe.matrix_world @ c for c in cs]
    c = sum((ob.evaluated_get(dg).matrix_world @ m for ob, m in mids), Vector()) / len(mids)
    return dict(mids=mids, reach=max((q - c).length for q in corners) / 3 ** 0.5)      # a box's corner is root three of its half side away


def body(dg, held):
    """The middle of a named thing in the world now and how far it reaches: (x, y, z, radius)."""
    c = sum((ob.evaluated_get(dg).matrix_world @ m for ob, m in held['mids']), Vector()) / len(held['mids'])
    return np.array([c.x, c.y, c.z, held['reach']], np.float64)


# ---------------------------------------------------------------- a thing by its geometry (--geometry, with --exposed)
# body() and a point of points_of() ride the placement of their object: what changes a thing's SHAPE (its mesh under
# a shape key, under bones, under a modifier) moves neither, and a thing the data moves that way stands on the data's
# side. With --geometry the same two are also read of the geometry as it is evaluated at every state:
#   the place   the middle of the box of each object's evaluated geometry at that state, in the object's own axes,
#               carried by the object's evaluated matrix at that state; the mean over the thing's objects. Its reach
#               (the window around it) is that of those boxes at that state.
#   a point     stays where it was met on the evaluated surface: the face a ray met, and the point's weights on that
#               face's corners; at every state it is where those corners then put it.
#   the state   is evaluated as the render has it: every modifier is on exactly when the render has it on
#               (modifiers_as_rendered(); as_rendered() does the same for things and collections).
# Both readings are taken at every state, on the file's side and on the data's side, and each object is then
# followed by its geometry exactly where the DATA'S side moves a corner of its box in the object's own axes by
# G_MOVES px or more over the frames followed (the row's own floor for "the data moves this"). Where it does not,
# the object is followed by its placement, as without the key: what the file alone does to a shape is not the
# data's, and it is told (`beside`), not followed. No kind of link, no type of modifier and nothing of a scene is
# looked at: only whether the box moves. An object whose box is the one it was gives the very numbers it gave
# without the key (the same arithmetic on the same values), so a thing whose geometry does not change reads the same.
G_MOVES = 0.02             # px: a corner of a box that the data's side moves this far in its object's own axes is moved by the data


def modifiers_as_rendered():
    """as_rendered() for what makes a thing's geometry: every modifier of every object is on for this process exactly
    when the render has it on (nothing is saved). Returns how many switches were changed. What stays different is
    what a modifier itself does otherwise in a render (its own levels for the render)."""
    n = 0
    for ob in bpy.data.objects:
        for mod in getattr(ob, 'modifiers', None) or ():
            try:
                if mod.show_viewport != mod.show_render:
                    mod.show_viewport = mod.show_render
                    n += 1
            except Exception:                        # a switch that cannot be written (a library's): it stays as it is
                pass
    bpy.context.view_layer.update()
    return n


def on_face(oe, face, local):
    """Where a point (in its object's own axes) lies on the evaluated surface of its object: the corners of the face
    a ray met and the point's weights on them, so that the point can be found again wherever those corners go; with
    how many vertices the surface has (a surface that is made anew with another count is not the same surface) and
    where the weights put the point now. None where the object has no evaluated mesh of faces, or where the weights
    do not give the point back (farther off than a quarter of the face is wide)."""
    try:
        from mathutils.interpolate import poly_3d_calc
        me = oe.data
        vs = list(me.polygons[face].vertices)
        cos = [me.vertices[v].co.copy() for v in vs]
        w = [float(x) for x in poly_3d_calc(cos, local)]
    except Exception:
        return None
    at = sum((c * x for c, x in zip(cos, w)), Vector())
    wide = max((a - b).length for a in cos for b in cos)
    if not (at - local).length <= 0.25 * wide + 1e-6:
        return None
    return dict(vs=vs, w=w, n=len(me.vertices), at=at)


def ridden(dg, p):
    """How far the place of a point on its thing's evaluated surface (on_face()) has moved in the thing's own axes
    since the point was taken: exactly nothing where the corners of its face are where they were. None for a point
    that has no such place, and where the surface is not the one it was (`lost` counts those states)."""
    on = p.get('on')
    if on is None:
        return None
    try:
        me = p['ob'].evaluated_get(dg).data
        if len(me.vertices) != on['n']:
            raise LookupError('another surface')
        now = sum((me.vertices[v].co * x for v, x in zip(on['vs'], on['w'])), Vector())
    except Exception:
        on['lost'] = on.get('lost', 0) + 1
        return None
    return now - on['at']


def worlds_ridden(dg, pts):
    """worlds() with every point on the evaluated surface it was met on: (P, 3). A point whose surface has not
    moved under it is where worlds() has it, to the last digit."""
    out = np.empty((len(pts), 3))
    for k, p in enumerate(pts):
        d = ridden(dg, p)
        out[k] = _world(dg, p) if d is None else p['ob'].evaluated_get(dg).matrix_world @ (p['local'] + d)
    return out


def boxes_of(dg, obs):
    """The box of each object's evaluated geometry in the object's own axes, as the state that is set has it: eight
    corners each."""
    return [[Vector(c) for c in ob.evaluated_get(dg).bound_box] for ob in obs]


def body_ridden(dg, held):
    """body() by the geometry as it is evaluated now: the middle of each object's box at this state, through the
    object's matrix at this state, and how far the boxes reach from the middle of them all at this state. An object
    whose box is the one body_of() took gives the number body() gives; where every box is, so is the reach."""
    mids, now, same = [], [], True
    for (ob, m), was in zip(held['mids'], held['boxes']):
        oe = ob.evaluated_get(dg)
        cs = [Vector(c) for c in oe.bound_box]
        if cs == was:
            mids.append(oe.matrix_world @ m)
        else:
            same = False
            mids.append(oe.matrix_world @ (sum(cs, Vector()) / 8.0))
        now.append((oe.matrix_world, cs))
    c = sum(mids, Vector()) / len(mids)
    reach = held['reach'] if same else max(((mw @ q) - c).length for mw, cs in now for q in cs) / 3 ** 0.5
    return np.array([c.x, c.y, c.z, reach], np.float64)


def travel_of(d):
    """How far a place goes over the frames, px: the diagonal of the box its path fills, (F, 2) or (F, P, 2) (then
    the largest over the P); 0 where fewer than two frames have it."""
    d = np.asarray(d, np.float64)
    d = d.reshape(d.shape[0], -1, 2)
    best = 0.0
    for p in range(d.shape[1]):
        ok = np.isfinite(d[:, p]).all(axis=1)
        if ok.sum() >= 2:
            best = max(best, float(np.hypot(*np.ptp(d[ok, p], axis=0))))
    return best


SHAPE = 13                 # rays a side through the square around a thing: its outline as the picture has it


def shape_of(sc, dg, part, cx, cy, rad, rx, ry, shown, lens_rays=False, at=None):
    """Which of SHAPE x SHAPE rays through the square around a thing's middle (cx, cy in px, half side rad) meet the
    thing first: what is looked through and what the picture does not show are passed. Returns (the share of the
    rays inside the thing's disc that meet it; the rays as a string, row by row from the top: 1 the thing, 2
    something that renders and stands before it (nearer than the thing's middle less its reach; at: the middle in
    the world and the reach), 0 anything else; and how deep its outline lies: for the rays that meet the thing
    beside one that does not, how far the thing's middle is from the camera along its view over how far the ray
    met the thing, the smallest and the largest (a camera with perspective shows what is nearer moving more by
    just that; None where no such ray, (1, 1) without perspective)), or (None, None, None) where the square is
    outside the frame."""
    ce = sc.camera.evaluated_get(dg)
    mw = ce.matrix_world.copy()
    tr, br, bl, tl = [Vector(v) for v in ce.data.view_frame(scene=sc)]
    origin, ortho = mw.translation.copy(), ce.data.type == 'ORTHO'
    met = total = 0
    bits, deep = [], {}
    fwd = (mw.to_3x3() @ Vector((0.0, 0.0, -1.0))).normalized()
    for b in range(SHAPE):
        for a in range(SHAPE):
            ux, uy = (a + 0.5) / SHAPE * 2 - 1, (b + 0.5) / SHAPE * 2 - 1
            u, v = (cx + ux * rad) / rx, (cy + uy * rad) / ry
            if not (0.0 <= u <= 1.0 and 0.0 <= v <= 1.0):
                bits.append('0')
                continue
            pc = tl + (tr - tl) * u + (bl - tl) * v
            through_lens = lens_ray(sc, ce, u, v) if lens_rays else None
            if through_lens is not None:
                start, d = through_lens
            elif ortho:
                start, d = mw @ Vector((pc.x, pc.y, 0.0)), (mw.to_3x3() @ Vector((0.0, 0.0, -1.0))).normalized()
            else:
                start, d = origin, ((mw @ pc) - origin).normalized()
            hit, loc, _n, _i, ob, _m = sc.ray_cast(dg, start, d)
            for _ in range(24):
                if not hit or ob is None or not (through(ob) or not shown(ob)):
                    break
                hit, loc, _n, _i, ob, _m = sc.ray_cast(dg, loc + d * 1e-4, d)
            mine = bool(hit and ob is not None and ob.name.startswith(part))
            before = bool(hit and ob is not None and not mine and at is not None and (loc - start).length < (Vector(at[0]) - start).length - at[1])
            bits.append('1' if mine else '2' if before else '0')
            if mine:
                deep[(a, b)] = (loc - origin).dot(fwd)
            if ux * ux + uy * uy <= 1.0:
                total += 1
                met += mine
    rim = (1.0, 1.0) if ortho else None
    if at is not None and not ortho:
        zm = (Vector(at[0]) - origin).dot(fwd)
        edge = [zm / z for (a, b), z in deep.items() if z > 0 and any((a2, b2) not in deep for a2, b2 in ((a - 1, b), (a + 1, b), (a, b - 1), (a, b + 1)))]
        if edge and zm > 0:
            rim = (min(edge), max(edge))
    return (met / total, ''.join(bits), rim) if total else (None, None, None)


def inner_of(pos, mid):
    """What a thing does in a window that travels with it: the steps of the points on its surface less the steps of
    its middle, px a frame (the median point, root mean square over the frames). A thing that only shifts: 0; one
    that turns, rolls or changes shape where it is: what a shift of its window cannot show."""
    st = np.diff(np.asarray(pos, np.float64), axis=0)
    cs = np.diff(np.asarray(mid, np.float64)[:, :2], axis=0)
    if st.shape[0] < 2 or st.shape[1] < 1:
        return None
    with np.errstate(all='ignore'):
        d = np.nanmedian(np.sqrt(((st - cs[:, None, :]) ** 2).sum(axis=2)), axis=1)
        d = d[np.isfinite(d)]
    return round(float(np.sqrt((d ** 2).mean())), 4) if len(d) else None


def scatter_of(pos):
    """How far the points of one thing are predicted to move apart from each other, step by step: at every step
    how far a point's step lies from the step of them all (the median over the points of the distance to their
    median step), root mean square over the steps, as a share of how much that median step itself changes over the
    shot (root mean square about its mean). 0: the points move as one, whatever they do (a face of a block that
    trembles). Near 1 and above: each goes its own way (the surface of a ball that rolls): what all of it shows is
    then not one step. sizes_of() does not see this (a point that goes round its thing still follows the thing's
    steps on the whole). None where the points' median step does not change."""
    st = np.diff(np.asarray(pos, np.float64), axis=0)
    if st.shape[0] < 6 or st.shape[1] < 2:
        return None
    with np.errstate(all='ignore'):
        med = np.nanmedian(st, axis=1)
        off = np.nanmedian(np.sqrt(((st - med[:, None, :]) ** 2).sum(axis=2)), axis=1)
        ok = np.isfinite(off) & np.isfinite(med).all(axis=1)
        if ok.sum() < 6:
            return None
        own = float(np.sqrt(((med[ok] - med[ok].mean(axis=0)) ** 2).sum(axis=1).mean()))
    return round(float(np.sqrt((off[ok] ** 2).mean())) / own, 4) if own > 1e-6 else None


def depth_of(reach, rims=None):
    """How much less or more than its middle the outline of a thing is predicted to move in the picture when the
    thing moves across the view: [the least, the most], as multiples of the middle's motion. From the rays that
    meet the thing at its outline, where there are any (rims: frame by frame the smallest and the largest of how
    far the middle is from the camera along its view over how far such a ray met the thing, shape_of(); the
    smallest and the largest over the frames). Else from its box: [1 / (1 + r), 1 / (1 - r)], r: how far the
    thing reaches from its middle (no point of it lies farther than the farthest corner of its box) as a share
    of how far its middle is from the camera along the camera's view (`reach`: that share frame by frame; the
    largest is taken; 0 for a camera without perspective). [1, 1]: a thing whose outline is at the depth of its
    middle as far as its motion in the picture goes. None where it is not known, or where the thing reaches as
    near as the camera itself."""
    if rims is not None:
        m = np.asarray(rims, np.float64).reshape(-1, 2)
        m = m[np.isfinite(m).all(axis=1)]
        if len(m):
            return [round(float(m[:, 0].min()), 4), round(float(m[:, 1].max()), 4)]
    r = np.asarray(reach, np.float64)
    r = r[np.isfinite(r)]
    if not len(r) or not float(r.max()) < 1.0:
        return None
    r = max(0.0, float(r.max()))
    return [round(1.0 / (1.0 + r), 4), round(1.0 / (1.0 - r), 4)]


def sizes_of(pos):
    """How alike the points of one region are predicted to move: each point's steps as a multiple of the region's
    own (the median step, both axes, the mean taken out, least squares); the 10th and 90th percentile over the
    points. [1, 1]: one rigid shift. A region whose points are predicted at 0.8 to 1.3 of its path (things at
    several depths before a camera that travels, things that move against each other) has no one size a picture
    could be held to. None where the region does not move."""
    st = np.diff(np.asarray(pos, np.float64), axis=0)
    if st.shape[0] < 6 or st.shape[1] < 2:
        return None
    with np.errstate(all='ignore'):
        med = np.nanmedian(st, axis=1)
        med0 = med - np.nanmean(med, axis=0)
        den = float(np.nansum(med0 ** 2))
        if not den > 1e-10:
            return None
        g = []
        for p in range(st.shape[1]):
            s0 = st[:, p] - np.nanmean(st[:, p], axis=0)
            ok = np.isfinite(s0).all(axis=1) & np.isfinite(med0).all(axis=1)
            if ok.sum() >= 6 and float((med0[ok] ** 2).sum()) > 0:
                g.append(float((s0[ok] * med0[ok]).sum() / (med0[ok] ** 2).sum()))
    return [round(float(np.percentile(g, 10)), 4), round(float(np.percentile(g, 90)), 4)] if len(g) >= 2 else None


def exposed(o, sc, con, shot, before, n, frames, notes, D, off, mid, t0, log=print):
    """--exposed: the same two paths (file, data) with three things that the plain track leaves out.
      the exposure  every place is the mean over the open shutter, taken at the moments at which the renderer
                    reads the thing and the camera, joined by straight pieces as the renderer joins them (a
                    picture with motion blur sits there, not at one moment)
      what renders  rays meet only what the picture shows (as_rendered, rendered)
      the things    a region of a named part is the thing itself: its path is the middle of its box, with the
                    size it has on the screen (`window`) and the share of it that nothing stands before
                    (`seen`), frame by frame, so that the picture can be read in a window that travels with it
    and for a region of the grid `spread`: how alike its points are predicted to move. A thing also carries
    `surface`: the paths of the points on it as a region has them (what all of it shows is held to them; and for
    the thing that turns where it stands its window does not travel: the box that stands is the instrument there),
    and `depth`: how much more or less than its middle its nearest and its farthest point are predicted to move
    (depth_of(): what its outline may differ from its middle by). The camera by itself is followed as before, at
    each frame's own moment."""
    r = sc.render
    rx, ry = r.resolution_x, r.resolution_y
    fps = r.fps / r.fps_base
    lens = None                                      # the bent lens of the camera's kit, where its own model is asked for (--lens-rays)
    if sc.camera.data.type == 'PANO' and o.lens_rays and sc.camera.data.get('camlike_lens'):
        lens = dict(json.loads(sc.camera.data['camlike_lens']), shift_x=float(sc.camera.data.shift_x), shift_y=float(sc.camera.data.shift_y))
    bent, ortho = sc.camera.data.type == 'PANO' and lens is None, sc.camera.data.type == 'ORTHO'
    switched = as_rendered(sc)
    geo = bool(getattr(o, 'geometry', False)) and not bent        # --geometry: a thing by its geometry as evaluated (not through a lens this check does not follow)
    G = '+g'                                         # the name of that second reading beside the first: 'file+g', 'data+g', 'data_cam+g'
    tags = ('', G) if geo else ('',)
    switched_mods = modifiers_as_rendered() if geo else 0
    shown = rendered(sc)
    set_frame(sc, mid + off)
    dg = bpy.context.evaluated_depsgraph_get()
    regs = regions_of(sc, dg, shot, json.loads(o.boxes) if o.boxes else None, **(dict(evaluated=True) if geo else {}))
    looked = set()
    for reg in regs:
        reg['pts'] = points_of(sc, dg, reg, looked, o.lens_rays, shown, **(dict(on=on_face) if geo else {}))
        reg['obs'] = [ob for ob in sc.objects if ob.name.startswith(reg['part']) and shown(ob)] if reg.get('part') else []
        reg['held'] = body_of(dg, reg['obs']) if reg['obs'] else None
        if geo and reg['obs']:
            reg['held']['boxes'] = boxes_of(dg, reg['obs'])
        things = {}
        for p in reg['pts']:
            things[p['thing']] = things.get(p['thing'], 0) + 1
        reg['things'] = things
        # of the points this region is predicted from: how many lie on a surface that shows itself for sure, and the things of the others
        reg['sure'] = dict(points=len(reg['pts']), sure=sum(1 for p in reg['pts'] if not p.get('veiled')),
                           veiled=sorted({p['thing'] for p in reg['pts'] if p.get('veiled')})[:8])
    if looked:
        notes.append('looked through and not at, or not in the picture: %s' % ', '.join(sorted(looked)[:40]))
    ex = exposure(sc, [sc.camera] + [p['ob'] for reg in regs for p in reg['pts'] if p['ob'] is not None] + [ob for reg in regs for ob in reg['obs']])
    offs, wts, own, most = ex['offsets'], np.array(ex['weights']), ex['own'], ex['steps']
    if ex['rolling'] != 'NONE':
        notes.append('the shutter of this file rolls (%s): each line of the picture is exposed at another moment, which the prediction does not follow' % ex['rolling'])
    if not bent:                                     # this file's own arithmetic against Blender's, once
        gap = [np.nanmax(np.abs(project(camera_state(sc, dg), worlds(dg, reg['pts']), rx, ry, ortho, lens) - places(sc, dg, reg['pts'], rx, ry)))
               for reg in regs if reg['pts']]
        gap = [g for g in gap if np.isfinite(g)]
        if gap and max(gap) > 0.01:
            notes.append('the projection of this check is %.3f px from Blender\'s own' % max(gap))
    cam = {key: dict(far=np.full((len(frames), 2), np.nan), place=np.full((len(frames), 3), np.nan), turn=np.full((len(frames), 9), np.nan),
                     view=np.full(len(frames), np.nan), optics=np.full((len(frames), 4), np.nan), pts=None, home=None) for key in ('file', 'data')}

    def camera_now(key, i, dg):                      # as in main(): the far points and the camera's place, at the frame's own moment
        c = cam[key]
        if not bent:                                 # how wide the camera sees, as a share of how far away (its lens): a change of it moves no far point's middle
            fr = sc.camera.evaluated_get(dg).data.view_frame(scene=sc)
            deep = abs(float(fr[0].z))
            if ortho or deep > 0:
                c['view'][i] = (max(float(v.x) for v in fr) - min(float(v.x) for v in fr)) / (1.0 if ortho else deep)
        if c['pts'] is not None and i > 0 and np.isfinite(c['far'][i - 1]).all():
            now = places(sc, dg, c['pts'], rx, ry)
            ok = np.isfinite(now).all(axis=1)
            if ok.any():
                c['far'][i] = c['far'][i - 1] + np.median(now[ok] - c['home'][ok], axis=0)
        if not np.isfinite(c['far'][i]).all():
            c['far'][i] = (rx / 2.0, ry / 2.0)
        c['pts'] = far_points(sc, dg, lens_rays=o.lens_rays)
        c['home'] = places(sc, dg, c['pts'], rx, ry)
        world = sc.camera.evaluated_get(dg).matrix_world
        c['place'][i] = world.translation
        c['turn'][i] = [v for row in world.to_quaternion().to_matrix() for v in row]
        cd = sc.camera.evaluated_get(dg).data            # its lens in the camera's own numbers: mm, the shift across and up, the width without perspective
        c['optics'][i] = (cd.lens, cd.shift_x, cd.shift_y, cd.ortho_scale)
    pos = {key + tag: [np.full((len(frames), len(reg['pts']), 2), np.nan) for reg in regs] for key in ('file', 'data') for tag in tags}
    win = {key + tag: [np.full((len(frames), 3), np.nan) for reg in regs] for key in ('file', 'data') for tag in tags}
    seen = {tag: [[None] * len(frames) for reg in regs] for tag in tags}
    shape = {tag: [[None] * len(frames) for reg in regs] for tag in tags}
    cam_steps = _steps(sc.camera)
    cams_file = [None] * len(frames)                 # the camera as the file has it, at every moment of every exposure
    small = 0.25 * min(rx, ry)                       # a thing larger than this is not followed by a window: it is a region
    for key in ['data_cam' + tag for tag in tags]:
        pos[key] = [np.full((len(frames), len(reg['pts']), 2), np.nan) for reg in regs]
        win[key] = [np.full((len(frames), 3), np.nan) for reg in regs]
    ends = {key + tag: [np.full(len(frames), np.nan) for reg in regs] for key in ('file', 'data', 'data_cam') for tag in tags}      # how far a thing reaches, as a share of how far it is
    rims = {tag: [np.full((len(frames), 2), np.nan) for reg in regs] for tag in tags}      # how deep a thing's outline lies, from the rays that meet it (shape_of)
    # The same places with the camera held still for the step: where the thing of the frame before would be seen through
    # THIS frame's camera (every moment of the exposure with the same moment of the frame before). A place less this is
    # the thing's own step, without what the camera's travel adds to it (`still_cam`): the file is held to the data by it.
    back = {key + tag: [np.full((len(frames), len(reg['pts']), 2), np.nan) for reg in regs] for key in ('file', 'data', 'data_cam') for tag in tags}
    wback = {key + tag: [np.full((len(frames), 2), np.nan) for reg in regs] for key in ('file', 'data', 'data_cam') for tag in tags}
    last = {key + tag: dict(i=None, w=[None] * len(regs), b=[None] * len(regs)) for key in ('file', 'data') for tag in tags}
    # --geometry: every object that is followed (the objects of the named things and those a point lies on), with its box as
    # the middle frame has it, and at every frame how far each corner of its box is from where that box would put it, in the
    # picture, on either side (`sh`): what the object's SHAPE does there, its placement apart.
    tracked = {}
    if geo:
        for reg in regs:
            for ob in reg['obs'] + [p['ob'] for p in reg['pts'] if p.get('on') is not None]:
                if ob.name not in tracked:
                    tracked[ob.name] = (ob, boxes_of(dg, [ob])[0])
    sh = {key: {n_: np.full((len(frames), 8, 2), np.nan) for n_ in tracked} for key in ('file', 'data')}

    def shape_now(key, i, dg):
        st = camera_state(sc, dg)
        for n_, (ob, was) in tracked.items():
            oe = ob.evaluated_get(dg)
            cs = [Vector(c) for c in oe.bound_box]
            if cs == was:
                sh[key][n_][i] = 0.0
            else:
                mw = oe.matrix_world
                sh[key][n_][i] = (project(st, np.array([list(mw @ c) for c in cs]), rx, ry, ortho, lens)
                                  - project(st, np.array([list(mw @ c) for c in was]), rx, ry, ortho, lens))

    def follow(key, i, f, state):
        """One frame: every moment of its exposure set, then joined and averaged. False where the data does not
        cover a moment (the frame then has no place). With --geometry every place is taken twice: by the placement
        of its object (as without the key) and by its geometry as evaluated at that moment (the names with G)."""
        cams, here, mids = [], {tag: [[] for _ in regs] for tag in tags}, {tag: [[] for _ in regs] for tag in tags}
        for j, oj in enumerate(offs):
            dg = state(f + oj)
            if dg is None:
                return False
            cams.append(camera_state(sc, dg))
            for k, reg in enumerate(regs):
                here[''][k].append(places(sc, dg, reg['pts'], rx, ry) if bent else worlds(dg, reg['pts']))
                if geo:
                    here[G][k].append(worlds_ridden(dg, reg['pts']))
                if reg['obs']:
                    b = body(dg, reg['held'])
                    if bent:
                        q = to_view(sc, sc.camera.evaluated_get(dg), Vector(b[:3]))
                        e = to_view(sc, sc.camera.evaluated_get(dg), Vector(b[:3]) + sc.camera.evaluated_get(dg).matrix_world.to_3x3().col[0].normalized() * b[3])
                        b = np.array([q.x * rx, (1 - q.y) * ry, abs(e.x - q.x) * rx, 1.0 if q.z > 0 else np.nan])
                    mids[''][k].append(b)
                    if geo:
                        mids[G][k].append(body_ridden(dg, reg['held']))
            if j == own:
                camera_now(key, i, dg)
                if geo:
                    shape_now(key, i, dg)
                if key == 'data':
                    for k, reg in enumerate(regs):
                        if reg['obs'] and not bent:
                            st = camera_state(sc, dg)
                            for tag in tags:
                                b = mids[tag][k][-1]
                                if tag and np.array_equal(b, mids[''][k][-1]):        # the same middle and reach: the same rays, not cast again
                                    seen[tag][k][i], shape[tag][k][i], rims[tag][k][i] = seen[''][k][i], shape[''][k][i], rims[''][k][i]
                                    continue
                                c = project(st, b[:3], rx, ry, ortho, lens)[0]
                                e = project(st, b[:3] + st[:16].reshape(4, 4)[:3, 0] * b[3], rx, ry, ortho, lens)[0]
                                if np.isfinite(c).all() and np.isfinite(e).all() and abs(e[0] - c[0]) <= small:
                                    seen[tag][k][i], shape[tag][k][i], rim = shape_of(sc, dg, reg['part'], c[0], c[1], abs(e[0] - c[0]), rx, ry, shown, o.lens_rays, (b[:3], float(b[3])))
                                    if rim is not None:
                                        rims[tag][k][i] = rim
        cams = _joined(np.array(cams), cam_steps, most, own)
        if key == 'file':
            cams_file[i] = cams
        for tag in tags:
            views = [(key + tag, cams)] + ([('data_cam' + tag, cams_file[i])] if key == 'data' and cams_file[i] is not None and not bent else [])
            prev = last[key + tag] if not bent and last[key + tag]['i'] is not None and frames[i] - frames[last[key + tag]['i']] == 1 else None      # the frame before, followed
            now = dict(i=i, w=[None] * len(regs), b=[None] * len(regs))
            for k, reg in enumerate(regs):
                if bent:
                    scr = np.array(here[tag][k])
                else:
                    w = np.array(here[tag][k])                                 # (moments, points, 3)
                    for p, pt in enumerate(reg['pts']):
                        if pt['ob'] is not None:
                            w[:, p] = _joined(w[:, p], _steps(pt['ob']), most, own)
                    now['w'][k] = w
                    for name, cs in views:                 # the data's things through the data's camera, and through the file's
                        scr = np.array([project(cs[j], w[j], rx, ry, ortho, lens) for j in range(len(offs))])
                        if len(reg['pts']):
                            pos[name][k][i] = np.tensordot(wts, scr, axes=(0, 0))
                            if prev is not None and prev['w'][k] is not None:      # the points of the frame before through this frame's camera
                                was = np.array([project(cs[j], prev['w'][k][j], rx, ry, ortho, lens) for j in range(len(offs))])
                                back[name][k][i] = np.tensordot(wts, was, axes=(0, 0))
                if bent and len(reg['pts']):
                    pos[key + tag][k][i] = np.tensordot(wts, scr, axes=(0, 0))
                if reg['obs']:
                    b = np.array(mids[tag][k])
                    if bent:
                        win[key + tag][k][i] = np.tensordot(wts, b[:, :3] * b[:, 3:4], axes=(0, 0))
                    else:
                        b = _joined(b, max(_steps(ob) for ob in reg['obs']), most, own)
                        now['b'][k] = b
                        for name, cs in views:
                            c = np.array([project(cs[j], b[j, :3], rx, ry, ortho, lens)[0] for j in range(len(offs))])
                            e = np.array([project(cs[j], b[j, :3] + cs[j][:16].reshape(4, 4)[:3, 0] * b[j, 3], rx, ry, ortho, lens)[0] for j in range(len(offs))])
                            win[name][k][i] = np.concatenate([np.tensordot(wts, c, axes=(0, 0)), [float(np.dot(wts, np.abs(e[:, 0] - c[:, 0])))]])
                            if prev is not None and prev['b'][k] is not None:      # its middle of the frame before through this frame's camera
                                was = np.array([project(cs[j], prev['b'][k][j, :3], rx, ry, ortho, lens)[0] for j in range(len(offs))])
                                wback[name][k][i] = np.tensordot(wts, was, axes=(0, 0))
                            q = []                         # how far it reaches as a share of how far its middle is from this camera along its view
                            for j in range(len(offs)):
                                m4 = cs[j][:16].reshape(4, 4)
                                z = -float(np.dot(b[j, :3] - m4[:3, 3], m4[:3, 2] / max(float(np.linalg.norm(m4[:3, 2])), 1e-300)))
                                q.append(0.0 if ortho else 3 ** 0.5 * b[j, 3] / z if z > 0 else np.nan)       # as far as the farthest corner of its box
                            ends[name][k][i] = float(np.dot(wts, q))
            last[key + tag] = now
        return True

    def file_state(x):
        set_frame(sc, x)
        return bpy.context.evaluated_depsgraph_get()
    done = 0
    for i, f in enumerate(frames):
        follow('file', i, f, file_state)
        done = i + 1
        if time.time() - t0 > 0.45 * o.seconds:
            notes.append('the file was followed for %d of %d frames: the time ran out' % (done, len(frames)))
            break
    log('PROOFTRACK file: %d frames, %d regions, %d moment(s) an exposure, %.1f s' % (done, len(regs), len(offs), time.time() - t0))
    made = None
    if o.burst:
        try:
            a, b = (int(x) for x in (o.burst_frames or '%d:%d' % (max(1, mid - 24), min(n, mid + 23))).split(':'))
            made = burst(sc, o.burst, a, b, o.burst_width, o.burst_samples, o.burst_seconds, log)
            log('PROOFTRACK burst: %d frames %s in %.0f s' % (len(made['frames']), 'x'.join(str(v) for v in made['size']), made['seconds']))
        except Exception as e:
            traceback.print_exc()
            made = dict(dir=str(o.burst), frames=[], error=repr(e)[:300])
    set_frame(sc, mid + off)
    chain, up = [sc.camera], sc.camera.parent        # the camera and what carries it
    while up is not None:
        chain.append(up)
        up = up.parent
    cam_moved = []                                   # what moves them and the lens in the file by itself, read before hold() takes it off
    for idb in chain + [sc.camera.data]:
        try:
            got = moved_by(idb)
        except Exception as e:
            got = dict(ptr=idb.as_pointer(), id=idb.name, kind=type(idb).__name__, curves=None, nla=None, paths=[], error=repr(e)[:120])
        if got:
            cam_moved.append(got)
    held = hold(sc)
    only = [x.strip() for x in o.channels.split(',') if x.strip()] if o.channels else None
    use, chans = bound(con, D, only)

    def data_state(x):
        t = float(telemetry.moment(x, fps, before))
        if not telemetry.holds(D, t):
            return None
        at = (t - D.t0) * D.rate
        for ch in use:
            for prop, index, values in ch['parts']:
                put(ch['owner'], prop, index, telemetry.sample(values, at))
            ch['owner'].id_data.update_tag()
        bpy.context.view_layer.update()
        return bpy.context.evaluated_depsgraph_get()
    outside, t1 = 0, time.time()
    for i, f in enumerate(frames[:done]):
        if not follow('data', i, f, data_state):
            outside += 1
            continue
        if time.time() - t1 > 0.45 * o.seconds:
            notes.append('the data was followed for %d of %d frames: the time ran out' % (i + 1, done))
            break
    if outside:
        notes.append('the data (%.3f s to %.3f s) does not cover the whole exposure of %d of the %d frames asked for: those have no place from the data' % (
            D.t0, D.end, outside, done))
    if not use:
        notes.append('no channel of the contract is bound to a thing in this file: the data moves nothing here')
    for name, why in sorted(chans['not_found'].items()):
        notes.append('channel %s is not bound here: %s' % (name, why))
    # --geometry: which objects are followed by their geometry. An object is, where the data's side moves a corner of its
    # box in the object's own axes (G_MOVES px over the frames followed) and its surface was the same surface at every
    # state. A named thing is, where that holds of one of its objects and of none of them the file alone moves the
    # shape (`beside`: not the data's) or the surface was lost; else all of it is followed by its placement, as without
    # the key, and the row says which of the three it was. The places taken by the geometry then stand in for the others.
    geometry, by_geometry = {}, set()
    if geo:
        lost = {}
        for reg in regs:
            for pt in reg['pts']:
                if pt['ob'] is not None and pt.get('via') is None and ((pt.get('on') or {}).get('lost') or pt.get('on') is None):
                    lost[pt['ob'].name] = lost.get(pt['ob'].name, 0) + 1
        moved = {key: {n_: travel_of(sh[key][n_][:done]) for n_ in tracked} for key in ('file', 'data')}
        led_shape = {n_ for n_ in tracked if moved['data'][n_] >= G_MOVES}
        by_geometry = {n_ for n_ in led_shape if n_ not in lost}
        for k, reg in enumerate(regs):
            if not reg['obs']:
                continue
            mine = [ob.name for ob in reg['obs']]
            beside = [n_ for n_ in mine if n_ not in led_shape and moved['file'][n_] >= G_MOVES]
            gone = [n_ for n_ in mine if n_ in led_shape and n_ in lost]
            follows = bool([n_ for n_ in mine if n_ in led_shape]) and not beside and not gone
            if not follows:
                by_geometry -= set(mine)
            geometry[k] = dict(follows=follows, led=[n_ for n_ in mine if n_ in led_shape][:8], beside=beside[:8], lost=gone[:8], moves=G_MOVES,
                               shape=dict(file=round(max(moved['file'][n_] for n_ in mine), 4), data=round(max(moved['data'][n_] for n_ in mine), 4)),
                               **(dict(beside_px=round(max(moved['file'][n_] for n_ in beside), 4)) if beside else {}))      # (of those objects alone)
        for k, reg in enumerate(regs):
            ride = np.array([pt.get('on') is not None and pt['ob'].name in by_geometry for pt in reg['pts']], bool)
            if ride.any():
                for name in ('file', 'data', 'data_cam'):
                    pos[name][k][:, ride] = pos[name + G][k][:, ride]
                    back[name][k][:, ride] = back[name + G][k][:, ride]
            if reg['obs'] and geometry[k]['follows']:
                for name in ('file', 'data', 'data_cam'):
                    win[name][k], wback[name][k], ends[name][k] = win[name + G][k], wback[name + G][k], ends[name + G][k]
                seen[''][k], shape[''][k], rims[''][k] = seen[G][k], shape[G][k], rims[G][k]
    elif getattr(o, 'geometry', False):
        notes.append('the lens of this camera bends lines: nothing is followed by its geometry (--geometry) through a lens this check does not follow')
    seen, shape, rims = seen[''], shape[''], rims['']

    def cells(a, digits=4):
        return [None if not np.isfinite(p).all() else [round(float(v), digits) for v in p] for p in a]

    def own_of(place, was):                          # the step of a region's points with the camera held still: the median over the points seen in both
        steps = []
        for i in range(len(place)):
            d = place[i] - was[i]
            ok = np.isfinite(d).all(axis=1)
            steps.append([round(float(v), 4) for v in np.median(d[ok], axis=0)] if ok.any() else None)
        return steps

    def still(a, b):                                 # {file, data, data_cam}: steps with the camera held still (entry f: from the frame before to frame f)
        return None if bent else dict(file=a('file'), data=a('data'), data_cam=a('data_cam') if b else None)
    chain_names = {ob.name for ob in chain}
    # The things a channel of the data moves, the camera's own chain apart, and per thing the owners of those channels.
    # Read from the bound channels: a channel leads a property of an object (the object owns it), of a part of an
    # object (a bone, a modifier: that part owns it), or of the data of objects (a mesh, its shape keys: every object
    # that uses that data is moved, and the data owns it). And from the drivers of the file: a driver that reads a
    # value a channel leads (wherever that value lives: a number of the scene belongs to no object), or the place of
    # a thing the data moves, moves the object whose property, data or shape keys it sets; the driver is an owner of
    # its own there, and what it sets is a led value in its turn. Per thing also the PARTS: every channel and every
    # such driver through which the data moves it, by name. No name and no kind of thing is looked at.
    # And per object what the data leads that changes its SHAPE and not where it is (`shapes`, for shaped_with()): a
    # channel, or such a driver, on its shape keys, on its geometry (the data of the object, where that is data that
    # can hold shape keys) or on a number of one of its modifiers. A thing is followed by the placement of its
    # objects (body_of()): what is in this list moves none of them, and the data's side has the thing standing.
    moved_things, movers, parts, led, data_moves, shapes = {}, {}, {}, [], set(), {}

    def shaped(ob, how):
        if how not in shapes.setdefault(ob.name, []):
            shapes[ob.name].append(how)

    def moves(ob, owner, part):
        new = ob.name not in data_moves
        data_moves.add(ob.name)                      # the camera's own chain too: a driver may read where it is
        if ob.name not in chain_names:
            new = new or owner not in movers.get(ob.name, ()) or part not in parts.get(ob.name, ())
            moved_things[ob.name] = ob
            movers.setdefault(ob.name, set()).add(owner)
            if part not in parts.setdefault(ob.name, []):
                parts[ob.name].append(part)
        return new
    for ch in use:
        idb = getattr(ch['owner'], 'id_data', ch['owner'])
        led += [(idb, led_path(idb, ch['owner'], prop), 'channel %s' % ch['name']) for prop, _, _ in ch['parts'] if prop]
        if isinstance(idb, bpy.types.Object):
            moves(idb, '' if ch['owner'] == idb else str(getattr(ch['owner'], 'name', '') or type(ch['owner']).__name__), 'channel %s' % ch['name'])
            if isinstance(ch['owner'], bpy.types.Modifier):
                shaped(idb, 'channel %s, a number of its modifier %s' % (ch['name'], ch['owner'].name))
        else:
            for user in sc.objects:
                if user.data is not None and (user.data == idb or getattr(user.data, 'shape_keys', None) == idb):
                    moves(user, str(getattr(idb, 'name', '') or type(idb).__name__), 'channel %s' % ch['name'])
                    if user.data != idb or hasattr(idb, 'shape_keys'):
                        shaped(user, 'channel %s, on its %s %s' % (ch['name'], 'shape keys' if user.data != idb else 'geometry', idb.name))

    def reads(var, t):
        """What of the data a driver's variable reads: (in words, the channel it comes from or None): a value a channel
        leads (itself, or through a driver before this one), or the place of a thing the data moves (itself or what
        carries it); None where neither."""
        if t.id is None:
            return None
        if var.type == 'SINGLE_PROP':
            path = plain_path(t.data_path)
            for idb, lp, name in led:
                if t.id == idb and (path == lp or path.startswith((lp + '.', lp + '[')) or lp.startswith((path + '.', path + '['))):
                    return '%s%s%s (%s)' % (idb.name, '' if lp.startswith('[') else '.', lp, name), name
        elif var.type in ('TRANSFORMS', 'LOC_DIFF', 'ROTATION_DIFF') and isinstance(t.id, bpy.types.Object):
            up = t.id
            while up is not None:
                if up.name in data_moves:
                    return 'where %s is' % t.id.name, 'where %s is' % t.id.name
                up = up.parent
        return None
    news = bool(led)
    while news:                                      # to the end of every chain of drivers: each round finds one more link, or none
        news = False
        for ob in sc.objects:
            for at, idb in enumerate((ob, ob.data, getattr(ob.data, 'shape_keys', None))):
                ad = getattr(idb, 'animation_data', None)
                for fc in (ad.drivers if ad is not None else ()):
                    for var in fc.driver.variables:
                        for t in var.targets:
                            src = reads(var, t)
                            if src is None:
                                continue
                            own = 'driver of %s' % plain_path(fc.data_path)
                            news = moves(ob, own, '%s from %s' % (own, src[0])) or news
                            if at == 2 or (at == 1 and hasattr(idb, 'shape_keys')) or (at == 0 and str(fc.data_path).startswith('modifiers[')):
                                shaped(ob, '%s from %s%s' % (own, src[0], '' if at == 0 else ', on its %s %s' % ('shape keys' if at == 2 else 'geometry', idb.name)))
                            link = (idb, plain_path(fc.data_path), src[1])
                            if link not in led:
                                led.append(link)
                                news = True

    def moved_with(obs):
        """Of what the data moves: the things that are not this thing (neither its objects nor what carries them: their
        parents in the file), the owners of channels through which the data moves THIS thing, one upon the other,
        itself first and then what carries it (the parts of one object that own channels count each, and so does a
        driver from a led value), and the parts of that motion: every channel and every such driver, each once."""
        mine = []
        for ob in obs:
            up = ob
            while up is not None:
                if up.name not in mine:
                    mine.append(up.name)
                up = up.parent
        by = ['%s%s' % (n_, ': %s' % b if b else '') for n_ in mine if n_ in moved_things for b in sorted(movers[n_])]
        through, once = [], set()
        for n_ in mine:
            for part in parts.get(n_, ()):
                if part not in once:
                    once.add(part)
                    through.append('%s: %s' % (n_, part))
        return sorted(n_ for n_ in moved_things if n_ not in mine), by, through

    def reads_of(mod):
        """The objects a modifier reads: every pointer of its own to an object, whatever the modifier is, and the objects
        among the inputs it was handed (the values kept under its own keys)."""
        found = []
        for prop in mod.bl_rna.properties:
            if prop.type == 'POINTER' and prop.identifier != 'rna_type':
                try:
                    v = getattr(mod, prop.identifier, None)
                except Exception:
                    v = None
                if isinstance(v, bpy.types.Object) and v not in found:
                    found.append(v)
        try:
            for key in mod.keys():
                if isinstance(mod[key], bpy.types.Object) and mod[key] not in found:
                    found.append(mod[key])
        except Exception:
            pass
        return found

    def shaped_with(obs):
        """What the data leads that changes this thing's SHAPE and not where its objects are, each once, as
        "OBJECT: what": the channels and drivers of `shapes`, and every modifier of one of its objects that reads
        another object the data moves (itself or what carries it: an object whose part a channel leads counts).
        Read from the file's structure alone: whether the shape then moves in this shot is not measured."""
        found = []
        for ob in obs:
            found += ['%s: %s' % (ob.name, how) for how in shapes.get(ob.name, ())]
            for mod in getattr(ob, 'modifiers', None) or ():
                for t in reads_of(mod):
                    up = t
                    while up is not None and up.name not in data_moves:
                        up = up.parent
                    if up is not None and t not in obs:
                        found.append('%s: its modifier %s reads %s, which the data moves%s' % (
                            ob.name, mod.name, t.name, '' if up == t else ' (carried by %s)' % up.name))
        return [how for i, how in enumerate(found) if how not in found[:i]]
    out = []
    through_file = not bent and any(c is not None for c in cams_file)
    for k, reg in enumerate(regs):
        row = dict(box=[round(float(v), 4) for v in reg['box']], what=reg['what'], things=reg['things'], sure=reg['sure'])
        if reg['obs']:                               # what else the data moves in this shot (another body on this thing's path would read the same),
            others, upon, through = moved_with(reg['obs'])        # through which owners of channels it moves this thing, one upon the other,
            row.update(others=others[:8], others_n=len(others), moved_by=upon[:8], moved_by_n=len(upon),        # and through which parts
                       moved_parts=through[:8], moved_parts_n=len(through))
            shapes_it = shaped_with(reg['obs'])                   # and what of the data changes its shape, which this track does not follow
            row.update(shaped_by=shapes_it[:8], shaped_by_n=len(shapes_it))
            if geo:                                               # (unless --geometry: what was followed by its geometry, and why not where it was not)
                row['geometry'] = geometry[k]
        rad = win['data'][k][:done, 2]
        own = bool(reg['pts']) and bool(reg.get('part')) and all(p['thing'].startswith(reg['part']) for p in reg['pts'])
        if reg['obs'] and np.isfinite(rad).any() and float(np.nanmax(rad)) <= small:
            # the thing itself: the middle of its box, its size, its outline and how much of it is seen
            row.update(file=cells(win['file'][k][:done, :2]), data=cells(win['data'][k][:done, :2]), travels=True,
                       data_cam=cells(win['data_cam'][k][:done, :2]) if through_file else None,
                       window=dict(file=cells(win['file'][k][:done], 3), data=cells(win['data'][k][:done], 3)), seen=seen[k][:done],
                       shape=shape[k][:done], shape_side=SHAPE, parts=[ob.name for ob in reg['obs']][:12],
                       still_cam=still(lambda key: cells(win[key][k][:done, :2] - wback[key][k][:done]), through_file),
                       surface=dict(file=path_of(pos['file'][k][:done]), data=path_of(pos['data'][k][:done]),
                                    data_cam=path_of(pos['data_cam'][k][:done]) if through_file else None,
                                    still_cam=still(lambda key: own_of(pos[key][k][:done], back[key][k][:done]), through_file),
                                    spread=sizes_of(pos['data'][k][:done]), scatter=scatter_of(pos['data'][k][:done])) if own else None,
                       inner=inner_of(pos['data'][k][:done], win['data'][k][:done]) if own else None,
                       depth=depth_of(ends['data_cam' if through_file else 'data'][k][:done], rims[k][:done]))
        else:
            row.update(file=path_of(pos['file'][k][:done]), data=path_of(pos['data'][k][:done]),
                       data_cam=path_of(pos['data_cam'][k][:done]) if through_file else None, spread=sizes_of(pos['data'][k][:done]),
                       still_cam=still(lambda key: own_of(pos[key][k][:done], back[key][k][:done]), through_file),
                       own=own if reg.get('part') else None)
        out.append(row)
    rides = []                                       # does the contract say this camera rides the data, or does it hang on a bound thing
    for e in (con.get('data') or {}).get('rides') or []:
        if isinstance(e, dict) and e.get('object') in ('camera', sc.camera.name) and (not e.get('shots') or str(o.shot) in [str(x) for x in e['shots']]):
            rides.append('the contract: on %s' % e.get('on'))
    led = {getattr(ch['owner'], 'id_data', ch['owner']).name for ch in use if hasattr(getattr(ch['owner'], 'id_data', ch['owner']), 'name')}
    up = sc.camera.parent
    while up is not None:
        if up.name in led:
            rides.append('the file: its parent %s is bound' % up.name)
            break
        up = up.parent
    # the channels that lead the camera: where it is (a channel on the camera or on what carries it) and what its lens does (a channel on
    # the camera's own data); and what moves it in the file by itself and is in no channel (`camera_beside`)
    owner_of = {}
    for ch in use:
        try:
            owner_of.setdefault(ch['owner'].id_data.as_pointer(), []).append(str(ch['name']))
        except Exception:
            pass
    cam_led = dict(place=sorted({n for ob in chain for n in owner_of.get(ob.as_pointer(), [])}), lens=sorted(owner_of.get(sc.camera.data.as_pointer(), [])))
    cam_beside = [{k_: v_ for k_, v_ in t.items() if k_ != 'ptr'} for t in cam_moved if t['ptr'] not in owner_of][:12]
    res = dict(shot=str(o.shot), frames=frames[:done], size=[rx, ry], fps=fps, frames_before=before, exposure_middle=off, middle=mid,
               data=dict(rate=D.rate, t0=D.t0, end=D.end), channels=chans, held=held, notes=notes, burst=made, seconds=round(time.time() - t0, 1),
               no_noise=(con.get('data') or {}).get('no_noise', True), lens='bent' if sc.camera.data.type == 'PANO' else 'plain', by='exposed', **(dict(lens_rays=True) if lens is not None else {}),
               exposure=dict(ex, switched=switched, camera_steps=cam_steps), camera_rides=rides, camera_led=cam_led, camera_beside=cam_beside,
               **(dict(geometry=dict(moves=G_MOVES, switched=switched_mods, objects=len(tracked), rides=sorted(by_geometry)[:40], rides_n=len(by_geometry))) if geo else {}),
               camera_type=str(sc.camera.data.type),
               camera={key: dict(far=cells(cam[key]['far'][:done]), place=cells(cam[key]['place'][:done], 6), turn=cells(cam[key]['turn'][:done], 7),
                                 view=[None if not np.isfinite(v) else round(float(v), 7) for v in cam[key]['view'][:done]],
                                 optics=cells(cam[key]['optics'][:done], 7))
                       for key in ('file', 'data')},
               regions=out)
    tmp = '%s.tmp%d' % (o.out, os.getpid())
    Path(tmp).write_text(json.dumps(res))
    os.replace(tmp, o.out)
    log('PROOFTRACK data: %d channel(s) set (%s), %d datablock(s) had their curves taken off, %.1f s in all' % (
        len(use), ', '.join(chans['applied']) or 'none', held, time.time() - t0))
    for line in notes:
        log('PROOFTRACK note: ' + line)
    return 0


# ---------------------------------------------------------------- the two passes
def main(argv, log=print):
    o = options(argv)
    t0 = time.time()
    sc = bpy.context.scene
    r = sc.render
    rx, ry = r.resolution_x, r.resolution_y
    fps = r.fps / r.fps_base
    con = json.loads(Path(o.contract).read_text())
    shot, before = shot_of(con, o.shot)
    if o.frames_before is not None:
        before = int(o.frames_before)
    n = int((shot or {}).get('frames') or sc.frame_end)
    frames = frame_list(o.frames, n)
    notes = []
    if sc.camera is None:
        raise RuntimeError('the scene has no camera')
    if sc.camera.data.type == 'PANO' and o.lens_rays and sc.camera.data.get('camlike_lens'):
        notes.append('the lens of this camera bends lines: the rays of the regions went through the lens\'s own model (kit/camlike.py), so each '
                     'region\'s path in the file is held against its path from the data; the picture part is not checked')
    elif sc.camera.data.type == 'PANO':
        notes.append('the lens of this camera bends lines (a panoramic camera): the regions are predicted through a plain lens, so the picture part is '
                     'not checked; the camera is compared by itself')
    D = telemetry.load(o.data)
    off = exposure_middle(sc)
    mid = frames[len(frames) // 2] if frames else (1 + n) // 2
    if o.exposed:                                   # the picture as the camera exposes it, and only what it shows
        return exposed(o, sc, con, shot, before, n, frames, notes, D, off, mid, t0, log)
    set_frame(sc, mid + off)
    dg = bpy.context.evaluated_depsgraph_get()
    regs = regions_of(sc, dg, shot, json.loads(o.boxes) if o.boxes else None)
    looked = set()
    for reg in regs:
        reg['pts'] = points_of(sc, dg, reg, looked, o.lens_rays)
        things = {}
        for p in reg['pts']:
            things[p['thing']] = things.get(p['thing'], 0) + 1
        reg['things'] = things
    if looked:
        notes.append('looked through and not at: %s' % ', '.join(sorted(looked)))
    # the camera by itself: what something that is not a bound channel does to it shows on these points and in its place
    cam = {key: dict(far=np.full((len(frames), 2), np.nan), place=np.full((len(frames), 3), np.nan), turn=np.full((len(frames), 9), np.nan),
                     pts=None, home=None) for key in ('file', 'data')}

    def camera_now(key, i, dg):
        """The far points are picked anew at every frame, along the rays of the camera as it stands then; where the
        points of the frame before are now is how the camera has turned since, whichever way it looks by now (points
        picked once would be behind a camera that has turned a quarter). `far` adds those steps up from the middle."""
        c = cam[key]
        if c['pts'] is not None and i > 0 and np.isfinite(c['far'][i - 1]).all():
            now = places(sc, dg, c['pts'], rx, ry)
            ok = np.isfinite(now).all(axis=1)
            if ok.any():
                c['far'][i] = c['far'][i - 1] + np.median(now[ok] - c['home'][ok], axis=0)
        if not np.isfinite(c['far'][i]).all():       # the first frame, a frame after one the data does not cover, a turn of more than a quarter
            c['far'][i] = (rx / 2.0, ry / 2.0)
        c['pts'] = far_points(sc, dg, lens_rays=o.lens_rays)
        c['home'] = places(sc, dg, c['pts'], rx, ry)
        world = sc.camera.evaluated_get(dg).matrix_world
        c['place'][i] = world.translation
        # how it is turned, as the nine numbers of a rotation: a roll about the line of sight moves the far points to
        # opposite sides by the same amount, so their middle stays where it is and `far` does not see it
        c['turn'][i] = [v for row in world.to_quaternion().to_matrix() for v in row]
    # the file as it is
    pos = {key: [np.full((len(frames), len(reg['pts']), 2), np.nan) for reg in regs] for key in ('file', 'data')}
    done = 0
    for i, f in enumerate(frames):
        set_frame(sc, f + off)
        dg = bpy.context.evaluated_depsgraph_get()
        for k, reg in enumerate(regs):
            pos['file'][k][i] = places(sc, dg, reg['pts'], rx, ry)
        camera_now('file', i, dg)
        done = i + 1
        if time.time() - t0 > 0.45 * o.seconds:
            notes.append('the file was followed for %d of %d frames: the time ran out' % (done, len(frames)))
            break
    log('PROOFTRACK file: %d frames, %d regions, %.1f s' % (done, len(regs), time.time() - t0))
    made = None
    if o.burst:
        try:
            a, b = (int(x) for x in (o.burst_frames or '%d:%d' % (max(1, mid - 24), min(n, mid + 23))).split(':'))
            made = burst(sc, o.burst, a, b, o.burst_width, o.burst_samples, o.burst_seconds, log)
            log('PROOFTRACK burst: %d frames %s in %.0f s' % (len(made['frames']), 'x'.join(str(v) for v in made['size']), made['seconds']))
        except Exception as e:
            traceback.print_exc()
            made = dict(dir=str(o.burst), frames=[], error=repr(e)[:300])
    hid = [[None] * len(frames) for _ in regs]
    # the data alone
    set_frame(sc, mid + off)
    held = hold(sc)
    only = [x.strip() for x in o.channels.split(',') if x.strip()] if o.channels else None
    use, chans = bound(con, D, only)
    outside, t1 = 0, time.time()
    for i, f in enumerate(frames[:done]):
        t = float(telemetry.moment(f + off, fps, before))
        if not telemetry.holds(D, t):
            outside += 1
            continue
        x = (t - D.t0) * D.rate
        for ch in use:
            for prop, index, values in ch['parts']:
                put(ch['owner'], prop, index, telemetry.sample(values, x))
            ch['owner'].id_data.update_tag()
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        for k, reg in enumerate(regs):
            pos['data'][k][i] = places(sc, dg, reg['pts'], rx, ry)
            if o.see:
                hid[k][i] = hidden(sc, dg, reg['pts'])
        camera_now('data', i, dg)
        if time.time() - t1 > 0.45 * o.seconds:
            notes.append('the data was followed for %d of %d frames: the time ran out' % (i + 1, done))
            break
    if outside:
        notes.append('the data (%.3f s to %.3f s) does not cover %d of the %d frames asked for: those have no place from the data' % (
            D.t0, D.end, outside, done))
    if not use:
        notes.append('no channel of the contract is bound to a thing in this file: the data moves nothing here')
    for name, why in sorted(chans['not_found'].items()):
        notes.append('channel %s is not bound here: %s' % (name, why))
    res = dict(shot=str(o.shot), frames=frames[:done], size=[rx, ry], fps=fps, frames_before=before, exposure_middle=off, middle=mid,
               data=dict(rate=D.rate, t0=D.t0, end=D.end), channels=chans, held=held, notes=notes, burst=made, seconds=round(time.time() - t0, 1),
               no_noise=(con.get('data') or {}).get('no_noise', True),
               lens='bent' if sc.camera.data.type == 'PANO' else 'plain',      # a lens that bends lines: the regions below are those of a plain lens
               **(dict(lens_rays=True) if o.lens_rays and sc.camera.data.type == 'PANO' and sc.camera.data.get('camlike_lens') else {}),      # unless their rays went through the lens
               **(dict(shutter=float(sc.render.motion_blur_shutter) if sc.render.use_motion_blur else 0.0) if o.see else {}),
               camera={key: dict(far=[None if not np.isfinite(p).all() else [round(float(v), 4) for v in p] for p in cam[key]['far'][:done]],
                                 place=[None if not np.isfinite(p).all() else [round(float(v), 6) for v in p] for p in cam[key]['place'][:done]],
                                 turn=[None if not np.isfinite(p).all() else [round(float(v), 7) for v in p] for p in cam[key]['turn'][:done]])
                       for key in ('file', 'data')},
               regions=[dict(box=[round(float(v), 4) for v in reg['box']], what=reg['what'], things=reg['things'],
                             file=path_of(pos['file'][k][:done]), data=path_of(pos['data'][k][:done]),
                             **(dict(rays=SUB * SUB, see=dict(hid=hid[k][:done], spread=spread_of(pos['data'][k][:done]))) if o.see else {}))
                        for k, reg in enumerate(regs)])
    tmp = '%s.tmp%d' % (o.out, os.getpid())
    Path(tmp).write_text(json.dumps(res))
    os.replace(tmp, o.out)
    log('PROOFTRACK data: %d channel(s) set (%s), %d datablock(s) had their curves taken off, %.1f s in all' % (
        len(use), ', '.join(chans['applied']) or 'none', held, time.time() - t0))
    for line in notes:
        log('PROOFTRACK note: ' + line)
    return 0


if __name__ == '__main__':
    rc = 1
    try:
        rc = main(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    except Exception:
        traceback.print_exc()
    sys.stdout.flush()
    os._exit(rc)
