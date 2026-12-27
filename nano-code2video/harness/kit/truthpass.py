# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Where things are in the rendered picture, taken from the render itself: the passes kit/truth.py reads (docs/PROOF.md,
"The render against the data"). Runs in Blender.

  blender -b --factory-startup -P truthpass.py -- --blend SHOT.blend [--sha256 HEX] --kit KITDIR --data DATADIR --contract contracts.json
          --shot S1 --frames 1:240 [--frames-before N] [--mid F] --out CHUNK.npz [--state film,data] [--samples 32] [--sub 5]
          [--fields FIELDS.npz] [--no-solo]

The saved shot file is opened the way the farm's worker opens it (node/pworker.py: no Python of the file is run,
frame_set(f) per frame, the file's own camera and size). Nothing is saved to it. For every frame asked for, cheap
auxiliary renders of that scene state are made (no bounces, no lamps, no compositor, no denoiser):

  P1 geometry   1 sample through the pixel's middle, no motion blur, no depth of field: object index, depth, world
                position and the renderer's own motion vectors. Per object: pixels seen, their middle, the mean
                motion to the next and from the last frame.
  P2 coverage   N samples, no motion blur: the cryptomatte coverage of every object (edges counted by their share).
  P3 exposed    N samples with the file's own motion blur: the same coverage as the open shutter exposes it.
  solo          1 sample, each body alone before the camera (bodies whose screen boxes do not touch share a render):
                the pixels a body would fill with nothing before it, for the occluded share.

`film` is the file as it is. `data` is the same file with every action and NLA track taken off and only the bound
channels of the contract set from the data folder at the frame's moment (kit/prooftrack.py hold, bound, put: the
proof's own definition of "the data alone"); P1 and P2 are rendered of it too: the picture the data alone gives.
Where a channel leads where the camera is and none what its lens does, the data alone is seen through the lens as
the file has it at each moment (things are held against the data through one lens); what the file does to the lens
is kept by itself (meta data.optics, the arrays *_optics) and said in the camera's row. What the file moves by
curves on datablocks that no bound channel owns is listed (meta data.beside): what a deviating thing is moved by.
Beside the renders, the same things are projected without a render (world_to_camera_view of each body's origin and
box middle) at --sub moments across the exposure, in both states.

What is looked through: volumes (they have no surface), what the kit marks as before the lens or clear
(prooftrack.through). Those are hidden for every pass, and their names are written.

Prints lines that begin with TRUTHPASS. Writes one npz per call (and one with the per-pixel fields when --fields)."""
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
from mathutils import Vector


def log(*a):
    print('TRUTHPASS', time.strftime('%H:%M:%S'), *a, flush=True)


def options(argv):
    import argparse
    ap = argparse.ArgumentParser(prog='truthpass.py')
    ap.add_argument('--blend', required=True)
    ap.add_argument('--sha256')
    ap.add_argument('--kit', required=True)
    ap.add_argument('--search', help='the kit folder whose channels.py holds the search of who writes what in a file (default: --kit)')
    ap.add_argument('--data')
    ap.add_argument('--contract')
    ap.add_argument('--shot', default='S1')
    ap.add_argument('--frames', required=True)
    ap.add_argument('--frames-before', type=int)
    ap.add_argument('--mid', type=int)
    ap.add_argument('--out', required=True)
    ap.add_argument('--state', default='film,data')
    ap.add_argument('--samples', type=int, default=32)
    ap.add_argument('--sub', type=int, default=5)
    ap.add_argument('--fields')
    ap.add_argument('--no-solo', action='store_true')
    ap.add_argument('--track', help='a track of kit/prooftrack.py: the true motion of its regions is written too (at every moment across the exposure)')
    ap.add_argument('--phases', default='geo,sharp,exposed,solo,box,ref', help='which passes of the file\'s state are made')
    ap.add_argument('--no-persist', action='store_true', help='the renderer keeps nothing between renders (slow; for a cross-check)')
    ap.add_argument('--data-offset', type=float, default=0.0, help='the data is read this many frames later than the frame (a deviation put in on purpose)')
    ap.add_argument('--solo-most', type=int, default=6)
    ap.add_argument('--ref', type=int, default=0, help='samples of a plain picture of the file\'s state, with its lamps and bounces (0: none); it goes to --fields')
    ap.add_argument('--set-step', type=int, default=12, help='every so many pixels a point of the standing scene is kept, to bring through the data\'s camera')
    ap.add_argument('--teeth', type=int, default=0, help='the self-test: on so many frames (the ones where things move most) the data is read late and the passes are made of that state too')
    ap.add_argument('--teeth-px', type=float, default=1.0, help='how far the fastest thing should lie from the nearest allowed point of its path in the self-test (the lateness is chosen for it: 1, 2 or 4 frames)')
    ap.add_argument('--tell-px', type=float, default=1.0, help='px (kit/truth.py B_TOL; the driver passes it). Where the file\'s shutter is open the plain picture is also rendered of the state '
                    'late: by --lag, halved again and again down to the first lateness that moves the fastest thing twice this or less. The reader reads them like delivered pictures '
                    '(does a picture tell a thing\'s place along its path). 0: none')
    ap.add_argument('--lag', type=float, default=0.5, help='the lag the proof allows, in frames (kit/proofs.py LATE; the driver passes it): the corners of every box are also kept where the data '
                    'alone puts them this far before and after each frame, through the frame\'s own camera (no render), and the self-test reads the data later than this')
    ap.add_argument('--medium', help='the run\'s store of media (RUN/medium): a shot that plays a medium gets it per frame for the plain picture, as the farm\'s worker sets it')
    ap.add_argument('--tmp', default=os.environ.get('TMPDIR', '/tmp'))
    return ap.parse_args(argv)


def frame_list(text):
    if ':' in text:
        a, b = (int(x) for x in text.split(':'))
        return list(range(a, b + 1))
    return sorted({int(x) for x in text.split(',') if x.strip()})


# ---------------------------------------------------------------- reading a multilayer EXR
def read_exr(path):
    import OpenImageIO as oiio
    buf = oiio.ImageBuf(str(path))
    spec = buf.spec()
    a = np.asarray(buf.get_pixels(oiio.FLOAT))
    names = list(spec.channelnames)
    attrs = {}
    for p in spec.extra_attribs:
        try:
            attrs[p.name] = p.value
        except Exception:
            pass
    return a, names, attrs


def chan(a, names, layer, comps):
    """The channels LAYER.c of a multilayer picture, whatever the view layer is called."""
    out = []
    for c in comps:
        hit = [i for i, n in enumerate(names) if n.endswith('.%s.%s' % (layer, c)) or n == '%s.%s' % (layer, c)]
        if not hit:
            return None
        out.append(a[:, :, hit[0]])
    return np.stack(out, axis=-1)


def mm3(name):
    """MurmurHash3 (32 bit, seed 0) of a name as cryptomatte stores it: the bits of a float."""
    data = name.encode('utf-8')
    c1, c2, h = 0xcc9e2d51, 0x1b873593, 0
    n = len(data) // 4
    for i in range(n):
        k = int.from_bytes(data[4 * i:4 * i + 4], 'little')
        k = (k * c1) & 0xffffffff
        k = ((k << 15) | (k >> 17)) & 0xffffffff
        k = (k * c2) & 0xffffffff
        h ^= k
        h = ((h << 13) | (h >> 19)) & 0xffffffff
        h = (h * 5 + 0xe6546b64) & 0xffffffff
    tail, k = data[4 * n:], 0
    for i, b in enumerate(tail):
        k |= b << (8 * i)
    if tail:
        k = (k * c1) & 0xffffffff
        k = ((k << 15) | (k >> 17)) & 0xffffffff
        k = (k * c2) & 0xffffffff
        h ^= k
    h ^= len(data)
    h ^= h >> 16
    h = (h * 0x85ebca6b) & 0xffffffff
    h ^= h >> 13
    h = (h * 0xc2b2ae35) & 0xffffffff
    h ^= h >> 16
    exp = (h >> 23) & 255                              # the float must be a plain number: no zero, no infinity
    if exp in (0, 255):
        h ^= 1 << 23
    return h


# ---------------------------------------------------------------- the passes
class Passes:
    def __init__(self, sc, samples, tmp):
        self.sc, self.samples = sc, int(samples)
        self.tmp = Path(tmp) / ('truthpass-%d.exr' % os.getpid())
        r, c = sc.render, sc.cycles
        self.file = dict(motion_blur=bool(r.use_motion_blur), shutter=float(r.motion_blur_shutter),
                         position=str(getattr(r, 'motion_blur_position', None) or getattr(c, 'motion_blur_position', 'CENTER')),
                         filter_type=str(c.pixel_filter_type), filter_width=float(c.filter_width),
                         dof=bool(sc.camera.data.dof.use_dof) if sc.camera and sc.camera.data.dof else False,
                         samples=int(c.samples), seed=int(c.seed), animated_seed=bool(c.use_animated_seed), denoise=bool(c.use_denoising),
                         rolling=str(getattr(c, 'rolling_shutter_type', 'NONE')), res=[r.resolution_x, r.resolution_y, r.resolution_percentage],
                         layers=[vl.name for vl in sc.view_layers if vl.use])
        self.keep = {k: getattr(c, k) for k in ('max_bounces', 'diffuse_bounces', 'glossy_bounces', 'transmission_bounces', 'volume_bounces',
                                               'caustics_reflective', 'caustics_refractive')}
        self.dark = []                                     # objects hidden for the auxiliary passes that a plain picture needs back (lamps, volumes)
        self.ref_samples = 0
        r.use_compositing = False
        r.use_sequencer = False
        r.resolution_percentage = 100
        r.use_border = False
        r.use_persistent_data = True
        r.use_file_extension = True
        r.image_settings.file_format = 'OPEN_EXR_MULTILAYER'
        r.image_settings.color_depth = '32'
        r.image_settings.exr_codec = 'ZIP'
        c.use_adaptive_sampling = False
        c.use_denoising = False
        c.time_limit = 0
        for vl in sc.view_layers:
            try:
                vl.cycles.use_denoising = False
                vl.cycles.denoising_store_passes = False
            except Exception:
                pass
            for k in dir(vl):
                if k.startswith('use_pass_') and k != 'use_pass_combined':
                    try:
                        setattr(vl, k, False)
                    except Exception:
                        pass
            for k in dir(vl.cycles):
                if k.startswith('use_pass_'):
                    try:
                        setattr(vl.cycles, k, False)
                    except Exception:
                        pass
        self.vl = next((vl for vl in sc.view_layers if vl.use), sc.view_layers[0])

    def _set(self, kind):
        sc, r, c, vl, f = self.sc, self.sc.render, self.sc.cycles, self.vl, self.file
        geo, ref = kind == 'geo', kind == 'ref'
        r.use_motion_blur = f['motion_blur'] and kind in ('exposed', 'ref')
        if sc.camera and sc.camera.data.dof:
            sc.camera.data.dof.use_dof = f['dof'] and not geo
        c.samples = 1 if geo else self.ref_samples if ref else self.samples
        c.pixel_filter_type = 'BOX' if geo else f['filter_type']
        c.filter_width = 0.01 if geo else f['filter_width']
        vl.use_pass_z = vl.use_pass_position = vl.use_pass_vector = geo
        vl.use_pass_object_index = not ref
        vl.use_pass_cryptomatte_object = not geo and not ref
        if not geo and not ref:
            vl.pass_cryptomatte_depth = 6
        for k, v in self.keep.items():                     # a plain picture has the file's own light paths; every other pass none
            setattr(c, k, v if ref else (False if isinstance(v, bool) else 0))
        c.use_denoising = bool(ref and f['denoise'])
        try:
            vl.cycles.use_denoising = c.use_denoising
        except Exception:
            pass
        for ob in self.dark:
            ob.hide_render = not ref

    def render(self, kind):
        self._set(kind)
        self.sc.render.filepath = str(self.tmp)
        t = time.time()
        if 'FINISHED' not in bpy.ops.render.render(write_still=True):
            raise RuntimeError('not rendered')
        a, names, attrs = read_exr(self.tmp)
        try:
            os.unlink(self.tmp)
        except OSError:
            pass
        return a, names, attrs, time.time() - t


_NOT_LOOK = {'rna_type', 'name', 'label', 'location', 'location_absolute', 'width', 'width_hidden', 'height', 'dimensions', 'select', 'show_options', 'show_preview',
             'show_texture', 'hide', 'parent', 'color', 'use_custom_color', 'inputs', 'outputs', 'internal_links', 'type', 'warning_propagation', 'color_tag'}


def _plain(v):
    """A value of a node or of a socket as something to compare: numbers rounded, a datablock by what it is."""
    if v is None or isinstance(v, (bool, int, str)):
        return v
    if isinstance(v, float):
        return round(v, 5)
    if isinstance(v, bpy.types.Image):
        return ('image', v.name_full, v.filepath, getattr(v.colorspace_settings, 'name', ''))
    if isinstance(v, bpy.types.NodeTree):
        return ('tree', tree_look(v))
    if isinstance(v, bpy.types.ID):
        return ('id', type(v).__name__, v.name_full)
    try:
        return tuple(_plain(x) for x in v)
    except TypeError:
        return type(v).__name__


def tree_look(nt):
    """A node tree as text: its nodes by name with what is set on them, the values of the sockets nothing is linked to, its links."""
    nodes = []
    for n in sorted(nt.nodes, key=lambda n: n.name):
        props = []
        for pr in n.bl_rna.properties:
            k = pr.identifier
            if k in _NOT_LOOK or k.startswith('bl_'):
                continue
            try:
                props.append((k, _plain(getattr(n, k))))
            except Exception:
                props.append((k, '?'))
        ins = [(s.identifier, _plain(getattr(s, 'default_value', None))) for s in n.inputs if not s.is_linked]
        nodes.append((n.bl_idname, n.name, props, ins))
    links = sorted((l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier) for l in nt.links)
    return repr((nodes, links))


def _mix(a):
    """Rows of numbers as one 64-bit number each: for comparing sets of rows whatever their order."""
    a = np.ascontiguousarray(a)
    u = (a.view(np.uint32) if a.dtype == np.float32 else a).reshape(len(a), -1).astype(np.uint64)
    h = np.full(len(a), 0x9E3779B97F4A7C15, np.uint64)
    for j in range(u.shape[1]):
        h = (h ^ u[:, j]) * np.uint64(0x100000001B3)
        h ^= h >> np.uint64(29)
    return h


_MESH_KNOWN = {'position', 'material_index', 'sharp_face', 'sharp_edge', 'crease_edge', 'crease_vert', 'bevel_weight_edge', 'bevel_weight_vert'}


def mesh_look(d):
    """A mesh in its own space as bytes, whatever the order its faces, corners and vertices are stored in (two meshes built
    alike are stored in different orders): every face as the ring of its corners (where each is, its uv, its colour), with
    its material slot and whether it is smooth; the faces sorted; the vertices sorted. A mesh that carries anything else
    that a surface can read is the same only as the same datablock."""
    nv, nl, nf = len(d.vertices), len(d.loops), len(d.polygons)
    zero = np.float32(0.0)
    co = np.zeros(nv * 3, np.float32)
    d.vertices.foreach_get('co', co)
    co = np.round(co.reshape(-1, 3), 5) + zero             # (+ 0: a -0.0 is 0.0)
    lv = np.zeros(nl, np.int32)
    d.loops.foreach_get('vertex_index', lv)
    ls, lt, mi = np.zeros(nf, np.int32), np.zeros(nf, np.int32), np.zeros(nf, np.int32)
    d.polygons.foreach_get('loop_start', ls)
    d.polygons.foreach_get('loop_total', lt)
    d.polygons.foreach_get('material_index', mi)
    sm = np.zeros(nf, bool)
    d.polygons.foreach_get('use_smooth', sm)
    rows, layers = [co[lv]], []
    for uv in d.uv_layers:
        x = np.zeros(nl * 2, np.float32)
        uv.data.foreach_get('uv', x)
        rows.append(np.round(x.reshape(-1, 2), 5) + zero)
        layers.append(('uv', uv.name, bool(uv.active_render)))
    for ca in d.color_attributes:
        n = nv if ca.domain == 'POINT' else nl
        x = np.zeros(n * 4, np.float32)
        ca.data.foreach_get('color', x)
        x = np.round(x.reshape(-1, 4), 4) + zero
        rows.append(x[lv] if ca.domain == 'POINT' else x)
        layers.append(('colour', ca.name, ca.domain))
    known = _MESH_KNOWN | {n for _k, n, _x in layers}
    other = sorted(a.name for a in d.attributes if not a.name.startswith('.') and a.name not in known)
    if other or getattr(d, 'has_custom_normals', False) or getattr(d, 'shape_keys', None) is not None:
        layers.append(('its own', d.name_full, other))
    order = np.argsort(ls, kind='stable')
    if nf and nl:
        corner = _mix(np.concatenate(rows, axis=1))
        nxt = np.arange(nl) + 1
        nxt[ls + lt - 1] = ls
        face = np.add.reduceat(_mix(np.stack([corner, corner[nxt]], axis=1)), ls[order])
    else:
        face = np.zeros(nf, np.uint64)
    f = np.stack([face, mi[order].astype(np.uint64), sm[order].astype(np.uint64), lt[order].astype(np.uint64)], axis=1)
    return repr((nv, len(d.edges), nf, nl, layers)).encode() + f[np.lexsort(f.T[::-1])].tobytes() + co[np.lexsort(co.T[::-1])].tobytes()


def per_object(nt, depth=0):
    """Does a node tree read what is each object's own whatever it is (the random number of the object)?"""
    for n in nt.nodes:
        if n.bl_idname == 'ShaderNodeObjectInfo' and any(o.is_linked for o in n.outputs if o.identifier == 'Random'):
            return True
        sub = getattr(n, 'node_tree', None)
        if sub is not None and depth < 8 and per_object(sub, depth + 1):
            return True
    return False


_PLACING = re.compile(r'(location|rotation_euler|rotation_quaternion|rotation_axis_angle|scale)(?:\[(\d+)\])?')


def own_placing(ob, led):
    """What of an object's own placing no channel leads, as text: its place, turn and size with what the channels set
    taken out, what it hangs on and how. led: [(kind, path, index)] of the channels that drive this object."""
    rot = ob.rotation_quaternion if ob.rotation_mode == 'QUATERNION' else ob.rotation_axis_angle if ob.rotation_mode == 'AXIS_ANGLE' else ob.rotation_euler
    own = dict(location=[round(x, 4) for x in ob.location], rotation=[ob.rotation_mode] + [round(x, 4) for x in rot], scale=[round(x, 4) for x in ob.scale])
    for x in led:
        kind, path, index = (tuple(x) + (None, None, None))[:3]
        if kind == 'pose':                                 # a pose channel sets the place and the turn (and the way the turn is written)
            own['location'] = own['rotation'] = 'led'
            continue
        m = _PLACING.fullmatch(str(path or ''))
        if not m:
            continue
        k = 'rotation' if m.group(1).startswith('rotation') else m.group(1)
        i = index if index is not None else int(m.group(2)) if m.group(2) else None
        if own[k] == 'led':
            continue
        if i is None:
            own[k] = 'led'
        elif 0 <= int(i) < len(own[k]) - (k == 'rotation'):
            own[k][int(i) + (k == 'rotation')] = 'led'
    par = ob.parent
    return repr((sorted(own.items()), None if par is None else (par.name, ob.parent_type, ob.parent_bone),
                 [round(x, 4) for row in ob.matrix_parent_inverse for x in row],
                 [round(x, 4) for v in (ob.delta_location, ob.delta_rotation_euler, ob.delta_rotation_quaternion, ob.delta_scale) for x in v]))


def look_of(ob, placed, led, cache, index=0):
    """What an object is in the file whatever its pose, as three digests: its shape (its mesh in its own space, whatever the
    order the mesh is stored in; what of its own placing no channel leads where a channel places it, else where it hangs on
    what carries it), its surface (its materials, and what of the object they can read) and how the data leads the thing it
    belongs to (the kinds of the channels). Two things with the same three, bound to each other's data, give the same
    pictures. placed: a channel drives this object itself; led: [(kind, path, index)] of the channels; index: the object's
    own pass index in the file (the passes give every object another)."""
    import hashlib
    hs, hm = hashlib.sha1(), hashlib.sha1()
    d = ob.data
    hs.update(ob.type.encode())
    if ob.type == 'MESH' and d is not None:
        try:
            hs.update(mesh_look(d))
        except Exception as e:                             # not read that way: the same only as the same datablock
            hs.update(('%s %r' % (d.name_full, e)).encode())
    elif d is not None:
        hs.update(d.name_full.encode())                    # another kind of thing: the same only where it is the same datablock
    mods = []
    for m in ob.modifiers:
        props = []
        for pr in m.bl_rna.properties:
            k = pr.identifier
            if k in ('rna_type', 'name', 'show_viewport', 'show_in_editmode', 'show_on_cage', 'show_expanded', 'is_active', 'is_override_data', 'use_pin_to_last', 'execution_time', 'persistent_uid'):
                continue
            try:
                props.append((k, _plain(getattr(m, k))))
            except Exception:
                props.append((k, '?'))
        mods.append(props)
    hs.update(repr(mods).encode())
    if placed:
        hs.update(own_placing(ob, led).encode())
    else:
        hs.update(np.round(np.array(ob.matrix_local, np.float64), 4).tobytes())
    for sl in ob.material_slots:
        m = sl.material
        key = None if m is None else m.name_full
        if key not in cache:
            cache[key] = ('none', False) if m is None else (tree_look(m.node_tree), per_object(m.node_tree)) if m.use_nodes and m.node_tree is not None else \
                (repr((tuple(round(x, 5) for x in m.diffuse_color), round(m.roughness, 5), round(m.metallic, 5))), False)
        hm.update(cache[key][0].encode())
        if cache[key][1]:                                  # its surface reads what is this object's own: like no other object
            hm.update(ob.name.encode())
    hm.update(repr((tuple(round(x, 5) for x in ob.color), int(index), bool(ob.hide_render), bool(getattr(ob, 'is_holdout', False)), bool(getattr(ob, 'is_shadow_catcher', False)),
                    [bool(getattr(ob, k, True)) for k in ('visible_camera', 'visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_shadow')])).encode())
    return [hs.hexdigest()[:16], hm.hexdigest()[:16], hashlib.sha1(repr(sorted(led, key=repr)).encode()).hexdigest()[:16]]


def crypto_sums(a, names, attrs, hash_index, nobj):
    """Coverage of every object from the cryptomatte layers: (sum, sum x, sum y) per object index, and the share of
    coverage whose id is not an object's name."""
    h, w = a.shape[:2]
    xs, ys = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
    cov, sx, sy = np.zeros(nobj + 1), np.zeros(nobj + 1), np.zeros(nobj + 1)
    other = 0.0
    keys = np.array(sorted(hash_index), np.uint32)
    vals = np.array([hash_index[int(k)] for k in keys], np.int64)
    layers = sorted({n.rsplit('.', 1)[0] for n in names if 'CryptoObject' in n})
    for lay in layers:
        planes = {n.rsplit('.', 1)[1].lower(): a[:, :, i] for i, n in enumerate(names) if n.rsplit('.', 1)[0] == lay}
        for ci, cc in (('r', 'g'), ('b', 'a')):
            if ci not in planes or cc not in planes:
                continue
            ids = np.ascontiguousarray(planes[ci], np.float32).view(np.uint32).ravel()
            cv = planes[cc].ravel().astype(np.float64)
            on = cv > 0
            if not on.any():
                continue
            ids, cv, x, y = ids[on], cv[on], xs.ravel()[on], ys.ravel()[on]
            pos = np.searchsorted(keys, ids)
            pos = np.clip(pos, 0, len(keys) - 1)
            known = keys[pos] == ids
            other += float(cv[~known].sum())
            k = vals[pos[known]]
            cov += np.bincount(k, cv[known], nobj + 1)
            sx += np.bincount(k, cv[known] * x[known], nobj + 1)
            sy += np.bincount(k, cv[known] * y[known], nobj + 1)
    return cov, sx, sy, other


def index_sums(idx, nobj):
    h, w = idx.shape
    xs, ys = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
    k = idx.ravel()
    n = np.bincount(k, minlength=nobj + 1).astype(np.float64)
    sx = np.bincount(k, xs.ravel(), nobj + 1)
    sy = np.bincount(k, ys.ravel(), nobj + 1)
    return n, sx, sy


def box_px(box, w, h):
    """A box in shares of the frame as pixels, the way kit/proofs.py cuts it for its tracker."""
    x0, y0, x1, y1 = [float(v) for v in box]
    x0, x1 = sorted((int(round(x0 * w)), int(round(x1 * w))))
    y0, y1 = sorted((int(round(y0 * h)), int(round(y1 * h))))
    x0, y0 = max(0, min(x0, w - 16)), max(0, min(y0, h - 16))
    return x0, y0, max(x0 + 16, min(x1, w)), max(y0 + 16, min(y1, h))


def box_flows(vec, boxes):
    """What really moves in each box: per box the move to the next frame and the move from the frame before (px, y
    down), each as the mean under the tracker's own window and as the median of the box: (boxes, 8)."""
    h, w = vec.shape[:2]
    to_next = np.stack([-vec[:, :, 2], vec[:, :, 3]], axis=-1).astype(np.float64)      # Cycles: (place before - place now, place now - place after), y up
    from_last = np.stack([-vec[:, :, 0], vec[:, :, 1]], axis=-1).astype(np.float64)
    out = np.full((len(boxes), 8), np.nan)
    for k, b in enumerate(boxes):
        x0, y0, x1, y1 = box_px(b, w, h)
        win = np.outer(np.hanning(y1 - y0), np.hanning(x1 - x0))
        win /= win.sum()
        a, c = to_next[y0:y1, x0:x1], from_last[y0:y1, x0:x1]
        out[k] = (*(a * win[..., None]).sum(axis=(0, 1)), *(c * win[..., None]).sum(axis=(0, 1)),
                  *np.median(a.reshape(-1, 2), axis=0), *np.median(c.reshape(-1, 2), axis=0))
    return out


def curves_of(act):
    """The curves of an action, whichever way this Blender keeps them."""
    if act is None:
        return []
    try:
        return list(act.fcurves)
    except Exception:
        return [fc for layer in act.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]


def threads_given(argv=None):
    """The thread count this Blender was started with (`-t N` or `--threads N`, before `--`); None where none was named
    (Blender then takes what the machine has)."""
    argv = list(sys.argv if argv is None else argv)
    head = argv[:argv.index('--')] if '--' in argv else argv
    for i, a in enumerate(head[:-1]):
        if a in ('-t', '--threads'):
            try:
                return int(head[i + 1])
            except ValueError:
                return None
    return None


# The search for a second writer is the kit's one search of who writes what in a file (kit/channels.py written()): this
# program has no search of its own, it reads that answer. What the search reads and what it does not is kept with the
# passes and said in the record (the limits in the search's own words).
WRITERS_BY = 'kit/channels.py written() and second_writers()'
WRITERS_SEEN = ['curves of actions', 'curves of the actions of NLA strips', 'drivers', 'each followed from its datablock through pointers to the value it ends at']
WRITERS_NOT_SEEN = ['Python from a handler or a text block', 'a writer outside the file', 'a pointer that changes as the file plays', 'caches and modifiers',
                    'nested NLA strips read but not tested']
ANIMATES = ('curve', 'NLA strip', 'driver')              # the kinds of writer that write a value (a constraint or a rigid body writes no property)


def search_of(kit):
    """The kit's own module for data (channels.py in the folder `kit`) where it holds the search of the open file for who
    writes what (written(), second_writers()), else None (the passes then do not say the file was searched)."""
    import importlib.util
    path = Path(kit) / 'channels.py'
    if not path.is_file():
        return None
    spec = importlib.util.spec_from_file_location('c2v_truth_search', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod if hasattr(mod, 'written') and hasattr(mod, 'second_writers') else None


def leads_of(mod, con, data):
    """What the channels of the contract lead in the open file, as the kit's lock has them: [(owner, property,
    component; -1: a single number, channel)], by the kit's own target(), _parts(), _plan() and _width(). A channel that
    is bound to nothing in this file, or that the data folder does not hold, leads nothing here."""
    out = []
    if not con or not data:
        return out
    D = mod.load(data)
    for ch in (con.get('data') or {}).get('channels') or []:
        if ch.get('kind') == 'free' or not ch.get('to') or ch.get('name') not in D:
            continue
        try:
            owner, prop, index = mod.target(ch)
            for thing, path, values, idx in mod._parts(ch, D, owner, prop, index):
                out += [(thing, path, i, ch['name']) for i in mod._plan(values, D.rate, idx, mod._width(thing, path), 1, 24.0, D.t0, None)[1]]
        except (LookupError, ValueError):
            continue
    return out


def beside_of(found, text=str):
    """What the kit's search lists beside the bindings of the contract's channels (second_writers(leads)), as this row
    keeps it: every finding that writes what the data leads or decides the place of a thing it leads (a curve, an NLA
    strip, a driver, a constraint, a rigid body; switched on or not): [{"kind", "holder", "path", "index", "channel",
    "component", "text"}]. What a led thing hangs on is no writer; what cannot be told is in `untold` already."""
    return [dict(kind=str(w['kind']), holder=str(w['holder']), path=str(w['path']), index=int(w['index']), channel=None if w['channel'] is None else str(w['channel']),
                 component=None if w['component'] is None else str(w['component']), text=str(text(w))) for w in found if w['kind'] != 'parent' and w['told']]


def second_writers(table):
    """What the kit's search says of the file itself. table: its answer, {value: [writer]}, value = (thing, property,
    component; -1: a single number), writer = (kind, datablock, path, told). Returns (twice, untold).
    twice: the values that the animation of more than one datablock writes, each with all its writers: [{"id": the
    thing, "path": the property, "index": the component, "by": [{"kind", "id": the datablock, "path"}]}]. Blender plays
    the animation of two datablocks in an order of its own (it goes with the thread count of the load, and with two
    threads or more it is not the same from load to load), so the file does not determine such a value: a render of it
    is one of several films.
    untold: the writers of which the search cannot tell what they write (a path that cannot be followed to its end, a
    driver whose expression runs Python): [{"id", "path" (None: the path leads nowhere), "index", "kind", "by", "at":
    the writer's own path}]. What cannot be told is never a pass.
    Not listed: two writers within one datablock's animation (they are played in one order, its curves and strips
    before its drivers: the file determines the value and the passes measure what they give), and what writes no
    property (a constraint, a rigid body: played after the thing's own values, and measured the same way)."""
    twice, untold = [], []
    for (thing, prop, comp), ws in table.items():
        moved = [w for w in ws if w[0] in ANIMATES]
        for kind, idb, path, told in moved:
            if not told:
                untold.append(dict(id=str(thing), path=None if prop is None else str(prop), index=int(comp), kind=str(kind), by=str(idb), at=str(path)))
        if prop is not None and len({w[1] for w in moved}) > 1:
            twice.append(dict(id=str(thing), path=str(prop), index=int(comp), by=[dict(kind=str(k), id=str(i), path=str(q)) for k, i, q, _t in moved]))
    return (sorted(twice, key=lambda e: (e['id'], e['path'], e['index'])),
            sorted(untold, key=lambda e: (e['id'], str(e['path']), e['index'], e['by'], e['at'])))


def moved_by(idb):
    """What moves a datablock in the file: {"id", "kind", "curves", "keys", "nla", "paths"}, or None when nothing does."""
    ad = getattr(idb, 'animation_data', None)
    if ad is None or (ad.action is None and not len(ad.nla_tracks)):
        return None
    fcs = curves_of(ad.action)
    return dict(ptr=idb.as_pointer(), id=idb.name, kind=type(idb).__name__, curves=len(fcs), keys=max([len(fc.keyframe_points) for fc in fcs] or [0]),
                nla=len(ad.nla_tracks), paths=sorted({str(fc.data_path) for fc in fcs})[:6])


def hold(sc, keep=(), took=None):
    """kit/prooftrack.py hold(), but the datablocks in `keep` stay as they are: every action and NLA track is taken
    off every other datablock of the file. Returns how many had some; took: a list that gets one entry for each
    ({"ptr", "id", "kind", "curves", "keys", "nla"}: what in the file moved things before the data alone does)."""
    n, seen = 0, set()
    keep = {k.as_pointer() for k in keep if k is not None}

    def off(idb):
        nonlocal n
        if idb is None or idb.as_pointer() in seen:
            return
        seen.add(idb.as_pointer())
        ad = getattr(idb, 'animation_data', None)
        if idb.as_pointer() not in keep and ad is not None and (ad.action is not None or len(ad.nla_tracks)):
            n += 1
            if took is not None:
                try:
                    took.append(moved_by(idb))
                except Exception as e:
                    took.append(dict(ptr=idb.as_pointer(), id=idb.name, kind=type(idb).__name__, curves=None, keys=None, nla=None, error=repr(e)[:120]))
            ad.action = None
            for tr in list(ad.nla_tracks):
                ad.nla_tracks.remove(tr)
        off(getattr(idb, 'node_tree', None))
        off(getattr(idb, 'shape_keys', None))
    for attr in dir(bpy.data):
        coll = getattr(bpy.data, attr, None)
        if isinstance(coll, bpy.types.bpy_prop_collection):
            for idb in coll:
                if isinstance(idb, bpy.types.ID):
                    off(idb)
    return n


# ---------------------------------------------------------------- main
def main(argv):
    o = options(argv)
    t0 = time.time()
    if o.sha256:
        import hashlib
        with open(o.blend, 'rb') as fp:
            if hashlib.file_digest(fp, 'sha256').hexdigest() != o.sha256:
                raise RuntimeError('the shot file is not the one the farm rendered: ' + o.blend)
    bpy.ops.wm.open_mainfile(filepath=o.blend, use_scripts=False)
    sc = bpy.context.scene
    search = search_of(o.search or o.kit)                  # the file as it was loaded, before anything is taken off it
    twice = untold = refused = None                        # (kept under names of their own to the end: the meta is made of them)
    if search:
        twice, untold = second_writers(search.written())
        refused = beside_of(search.second_writers(leads_of(search, json.loads(Path(o.contract).read_text()) if o.contract else {}, o.data)), search.writer_text)
    for e in (refused or [])[:8]:
        log('beside the binding: ' + e['text'])
    for e in (twice or [])[:8]:
        log('more than one datablock writes %s %s%s: %s' % (e['id'], e['path'], '[%d]' % e['index'] if e['index'] >= 0 else '', '; '.join('%s of %s (%s)' % (w['kind'], w['id'], w['path']) for w in e['by'])))
    for e in (untold or [])[:8]:
        log('it cannot be told what a %s of %s writes (%s)' % (e['kind'], e['by'], e['at']))
    if search is None:
        log('the kit has no search of who writes what in a file (channels.py written()): the passes do not say the file was searched')
    sys.path.insert(0, o.kit)
    import cuda_setup
    import prooftrack
    import telemetry
    notes = []
    medium = None
    if sc.get('c2v_medium'):
        if o.medium and Path(o.medium).is_dir():
            from medium import play
            medium = (play, play.farm(sc, Path(o.medium)))
            notes.append('the shot plays a medium (c2v_medium): set per frame from %s for the plain picture, as the farm\'s worker does' % o.medium)
        else:
            notes.append('the shot plays a medium (c2v_medium): the farm sets it per frame from the run\'s store, this pass does not (no --medium)')
    dev = cuda_setup.enable_cuda(sc)
    r = sc.render
    rx, ry = r.resolution_x, r.resolution_y
    fps = r.fps / r.fps_base
    frames = frame_list(o.frames)
    states = [s.strip() for s in o.state.split(',') if s.strip()]
    con = json.loads(Path(o.contract).read_text()) if o.contract else {}
    shot, before = prooftrack.shot_of(con, o.shot)
    if o.frames_before is not None:
        before = int(o.frames_before)
    nshot = int((shot or {}).get('frames') or sc.frame_end)
    mid = o.mid if o.mid is not None else list(range(1, nshot + 1))[nshot // 2]
    cam = sc.camera
    if cam is None:
        raise RuntimeError('the scene has no camera')
    off = prooftrack.exposure_middle(sc)
    P = Passes(sc, o.samples, o.tmp)
    shutter = P.file['shutter'] if P.file['motion_blur'] else 0.0
    nsub = max(1, int(o.sub)) if shutter > 0 else 1
    subs = (np.linspace(-0.5, 0.5, nsub) * shutter + off) if nsub > 1 else np.array([off])
    k0 = int(np.argmin(np.abs(subs - off)))
    log('opened %s in %.1f s; devices %s; %dx%d; file: %s' % (o.blend, time.time() - t0, dev, rx, ry, json.dumps(P.file)))

    # every object of the file gets a number of its own (an instance carries its source's)
    objs = sorted(bpy.data.objects, key=lambda ob: ob.name)
    file_index = {ob.name: int(ob.pass_index) for ob in bpy.data.objects}      # the file's own, before the passes number the objects
    for i, ob in enumerate(objs):
        ob.pass_index = i + 1
    nobj = len(objs)
    index_of = {ob.name: i + 1 for i, ob in enumerate(objs)}
    hash_index = {mm3(ob.name): i + 1 for i, ob in enumerate(objs)}
    in_scene = {ob.name for ob in sc.objects}
    hidden_before = sorted(ob.name for ob in sc.objects if ob.hide_render)
    looked = []
    import idpass
    for ob in sc.objects:
        if ob.type == 'LIGHT':
            if not ob.hide_render:
                P.dark.append(ob)
            ob.hide_render = True
        elif not ob.hide_render and (ob.type == 'VOLUME' or idpass.volume_only(ob) or prooftrack.through(ob)):
            ob.hide_render = True
            looked.append(ob.name)
            P.dark.append(ob)
    P.ref_samples = int(o.ref)

    # the bodies: every object under the thing a bound channel drives, counted for the nearest such thing above it
    owner_of, owner_bone, chans = {}, {}, {}
    for ch in (con.get('data') or {}).get('channels') or []:
        name = ch.get('name')
        if ch.get('kind') == 'free' or not ch.get('to'):
            continue
        try:
            owner, _prop, _index = prooftrack.resolve(ch)
        except LookupError as e:
            notes.append('channel %s is not bound here: %s' % (name, e))
            continue
        idb = owner.id_data
        if not isinstance(idb, bpy.types.Object):
            chans[name] = dict(owner=getattr(idb, 'name', '?'), kind='not an object')
            continue
        if isinstance(owner, bpy.types.PoseBone):
            owner_bone.setdefault((idb.name, owner.name), []).append(name)
            chans[name] = dict(owner=idb.name, bone=owner.name)
        else:
            owner_of.setdefault(idb.name, []).append(name)
            chans[name] = dict(owner=idb.name)
    deform = {}
    for (arm, _b), names in owner_bone.items():
        deform.setdefault(arm, []).extend(names)

    def group_of(ob):
        seen = 0
        cur = ob
        while cur is not None and seen < 64:
            if cur.name in owner_of:
                return '+'.join(owner_of[cur.name])
            for md in getattr(cur, 'modifiers', []):
                if md.type == 'ARMATURE' and md.object is not None and md.object.name in deform:
                    return 'bones of %s' % md.object.name
            par = cur.parent
            if par is not None and cur.parent_type == 'BONE' and (par.name, cur.parent_bone) in owner_bone:
                return '+'.join(owner_bone[(par.name, cur.parent_bone)])
            if cur.name in deform:
                return 'bones of %s' % cur.name
            cur, seen = par, seen + 1
        return ''
    group = {ob.name: group_of(ob) for ob in sc.objects}
    renderable = [ob for ob in sc.objects if ob.type in ('MESH', 'CURVE', 'SURFACE', 'META', 'FONT', 'CURVES', 'POINTCLOUD') and not ob.hide_render]
    members = {}
    for ob in renderable:
        if group[ob.name]:
            members.setdefault(group[ob.name], []).append(ob)
    wide = {g for g, m in members.items() if len(m) > 0.5 * max(1, len(renderable))}      # a group that is most of the scene is the scene, not a body in it
    bodies = sorted(g for g in members if g not in wide)
    parts = {}
    for t in (shot or {}).get('targets') or []:
        if isinstance(t, dict) and t.get('part'):
            parts[str(t['part'])] = [ob.name for ob in renderable if ob.name.startswith(str(t['part']))]
    track = [ob for ob in sc.objects if group[ob.name] and group[ob.name] not in wide]     # projected without a render
    # what every such object is in the file whatever its pose (as the file was saved): things that are the same, bound to each
    # other's data, give the same pictures, and no picture tells which of them it shows
    kinds_of = {ch.get('name'): (ch.get('kind'), ch.get('path'), ch.get('index')) for ch in (con.get('data') or {}).get('channels') or []}
    looks, seen_mat = {}, {}
    for ob in track:
        try:
            led_by = [kinds_of.get(n, (n,)) for n in group[ob.name].split('+')] if not group[ob.name].startswith('bones of ') else [('bones',)]
            looks[ob.name] = look_of(ob, ob.name in owner_of, led_by, seen_mat, file_index.get(ob.name, 0))
        except Exception as e:                             # not read: the object has no entry, and nothing is said of it by this
            notes.append('what %s is in the file was not read: %r' % (ob.name, e))
    track += [bpy.data.objects[n] for n in owner_of if n in in_scene and bpy.data.objects[n] not in track]
    tnames = [ob.name for ob in track]
    # Beside every tracked object's own box (which changes with its shape) a box that does not: its box as it stood at the file's
    # first frame, carried by the object's own placing alone. It shows the object's place, turn and size whatever its shape does.
    # What a channel drives and has no faces of its own (an empty) gets the box around what hangs on it, in the owner's own frame:
    # carried by the owner alone it shows the owner's place, turn and size where every part is moved by something of its own.
    own_box, faces = {}, {ob.name for ob in renderable}
    keep_f = (sc.frame_current, sc.frame_subframe)
    sc.frame_set(sc.frame_start)
    dg0 = bpy.context.evaluated_depsgraph_get()
    rigid_loc = np.array([[list(v) for v in ob.bound_box] for ob in track], dtype=np.float64).reshape(len(track), 8, 3)
    for k, ob in enumerate(track):
        mem = members.get('+'.join(owner_of.get(ob.name) or [])) if ob.name not in faces else None
        if not mem:
            continue
        inv = np.array(ob.evaluated_get(dg0).matrix_world.inverted())
        pts = np.array([inv @ (np.array(m.evaluated_get(dg0).matrix_world) @ np.array(list(c) + [1.0])) for m in mem for c in m.bound_box])[:, :3]
        lo, hi = pts.min(axis=0), pts.max(axis=0)
        if np.isfinite(lo).all() and np.isfinite(hi).all() and float((hi - lo).max()) > 1e-9:
            own_box[k] = rigid_loc[k] = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    sc.frame_set(keep_f[0], subframe=keep_f[1])
    log('%d objects, %d renderable, %d channel(s) bound to objects, bodies: %s; most of the scene: %s; looked through: %s' % (
        nobj, len(renderable), len(chans), ', '.join('%s(%d)' % (g, len(members[g])) for g in bodies), sorted(wide), looked[:12]))

    F, S, K = len(frames), len(subs), len(track)
    is_body = np.zeros(nobj + 1, bool)
    for g in bodies:
        for ob in members[g]:
            is_body[index_of[ob.name]] = True
    set_pts = {}
    res = dict(frames=np.array(frames), subs=subs, k0=k0, names=np.array([ob.name for ob in objs]), tnames=np.array(tnames))
    stat = {}

    def arr(key, shape, fill=np.nan, dtype=np.float32):
        stat[key] = np.full(shape, fill, dtype)
        return stat[key]

    def project(i, key):
        """The origin and the box middle of every tracked object on the screen now (px from the top left), and its depth."""
        dg = bpy.context.evaluated_depsgraph_get()
        ce = cam.evaluated_get(dg)
        out = stat[key]
        for k, ob in enumerate(track):
            mw = ob.evaluated_get(dg).matrix_world
            q = world_to_camera_view(sc, ce, mw.translation)
            bb = ob.bound_box
            c = mw @ (sum((Vector(v) for v in bb), Vector()) / 8.0)
            q2 = world_to_camera_view(sc, ce, c)
            out[i[0], i[1], k] = (q.x * rx, (1.0 - q.y) * ry, q2.x * rx, (1.0 - q2.y) * ry, q.z)
        stat[key + '_cam'][i[0], i[1]] = [v for row in ce.matrix_world for v in row]
        stat[key.replace('_an', '_optics')][i[0], i[1]] = (ce.data.lens, ce.data.shift_x, ce.data.shift_y, ce.data.ortho_scale)
        if i[1] == k0 and K:                               # the eight corners of every tracked object's own box, at the frame's moment: its turn and size show there
            mats = np.array([[list(row) for row in ob.evaluated_get(dg).matrix_world] for ob in track])            # K, 4, 4
            loc = np.array([[list(v) for v in ob.bound_box] for ob in track])                                        # K, 8, 3
            pv = np.array(ce.calc_matrix_camera(dg, x=rx, y=ry, scale_x=r.pixel_aspect_x, scale_y=r.pixel_aspect_y)) @ np.array(ce.matrix_world.inverted())
            for name, lc in (('_corner', loc), ('_rigid', rigid_loc)):      # its own box as it is now, and the box that does not change with its shape
                X = np.einsum('kij,kcj->kci', mats, np.concatenate([lc, np.ones((K, 8, 1))], axis=2))                # K, 8, 4 in the world
                c = X @ pv.T
                with np.errstate(invalid='ignore', divide='ignore'):
                    px = np.where(c[..., 3] > 1e-9, (c[..., 0] / c[..., 3] + 1) / 2 * rx, np.nan)
                    py = np.where(c[..., 3] > 1e-9, (1 - (c[..., 1] / c[..., 3] + 1) / 2) * ry, np.nan)
                stat[key.replace('_an', name)][i[0]] = np.stack([px, py], axis=-1)
        return dg

    def camera_matrix():
        """The camera as it stands now: world to clip space."""
        dg = bpy.context.evaluated_depsgraph_get()
        ce = cam.evaluated_get(dg)
        return np.array(ce.calc_matrix_camera(dg, x=rx, y=ry, scale_x=r.pixel_aspect_x, scale_y=r.pixel_aspect_y)) @ np.array(ce.matrix_world.inverted())

    def corners(pv, loc=None):
        """The eight corners of every tracked object's own box as the scene stands now (loc: of other boxes in the
        objects' own frames), through the camera matrix pv (which may be the camera of another moment): px (K, 8, 2)."""
        dg = bpy.context.evaluated_depsgraph_get()
        mats = np.array([[list(row) for row in ob.evaluated_get(dg).matrix_world] for ob in track])
        loc = np.array([[list(v) for v in ob.bound_box] for ob in track]) if loc is None else loc
        c = np.einsum('kij,kcj->kci', mats, np.concatenate([loc, np.ones((K, 8, 1))], axis=2)) @ pv.T
        with np.errstate(invalid='ignore', divide='ignore'):
            px = np.where(c[..., 3] > 1e-9, (c[..., 0] / c[..., 3] + 1) / 2 * rx, np.nan)
            py = np.where(c[..., 3] > 1e-9, (1 - (c[..., 1] / c[..., 3] + 1) / 2) * ry, np.nan)
        return np.stack([px, py], axis=-1)

    def cam_check(pos, hit):
        """The world position the renderer wrote for a pixel, brought to the screen through the camera as it stands now:
        how far from the pixel's own middle it lands (px)."""
        dg = bpy.context.evaluated_depsgraph_get()
        ce = cam.evaluated_get(dg)
        proj = np.array(ce.calc_matrix_camera(dg, x=rx, y=ry, scale_x=r.pixel_aspect_x, scale_y=r.pixel_aspect_y))
        view = np.array(ce.matrix_world.inverted())
        ys, xs = np.nonzero(hit[::7, ::7])
        ys, xs = ys * 7, xs * 7
        if not len(ys):
            return (np.nan,) * 4
        X = np.concatenate([pos[ys, xs].astype(np.float64), np.ones((len(ys), 1))], axis=1)
        c = X @ (proj @ view).T
        px = (c[:, 0] / c[:, 3] + 1) / 2 * rx
        py = (1 - (c[:, 1] / c[:, 3] + 1) / 2) * ry
        d = np.stack([px - (xs + 0.5), py - (ys + 0.5)], axis=1)
        e = np.sqrt((d ** 2).sum(axis=1))
        return float(np.median(d[:, 0])), float(np.median(d[:, 1])), float(np.percentile(e, 95)), float(e.max())

    def do_geo(i, f, key, vectors):
        """P1 of the state that is set, at frame slot i."""
        a, names, attrs, s1 = P.render('geo')
        idx = np.rint(chan(a, names, 'IndexOB', 'X')[:, :, 0]).astype(np.int64)
        idx[(idx < 0) | (idx > nobj)] = 0
        pos = chan(a, names, 'Position', 'XYZ')
        vec = chan(a, names, 'Vector', 'XYZW')
        dep = chan(a, names, 'Depth', 'Z')
        if os.environ.get('TRUTH_DEBUG'):
            np.savez_compressed(os.path.join(os.environ['TRUTH_DEBUG'], 'dbg_%s_%04d.npz' % (key, f)), idx=idx.astype(np.int32),
                                dep=dep[:, :, 0] if dep is not None else 0, pos=pos if pos is not None else 0, comb=chan(a, names, 'Combined', 'RGBA'))
        n, sx, sy = index_sums(idx, nobj)
        stat[key + '_n'][i] = n[1:]
        with np.errstate(invalid='ignore', divide='ignore'):
            stat[key + '_cx'][i] = sx[1:] / n[1:]
            stat[key + '_cy'][i] = sy[1:] / n[1:]
        if dep is not None:
            d = np.bincount(idx.ravel(), np.where(np.isfinite(dep[:, :, 0]) & (dep[:, :, 0] < 1e9), dep[:, :, 0], 0).ravel().astype(np.float64), nobj + 1)
            with np.errstate(invalid='ignore', divide='ignore'):
                stat[key + '_depth'][i] = d[1:] / n[1:]
        if pos is not None:
            stat[key + '_camcheck'][i] = cam_check(pos, idx > 0)
            if key == 'film':                              # points of the scene that is no body, as the film's camera sees them
                st = max(2, int(o.set_step))
                sub_i = idx[st // 2::st, st // 2::st]
                ys, xs = np.nonzero((sub_i > 0) & ~is_body[sub_i])
                ys, xs = ys * st + st // 2, xs * st + st // 2
                set_pts[i] = (xs, ys, pos[ys, xs].astype(np.float64))
        if vectors and vec is not None:
            for c in range(4):
                v = np.bincount(idx.ravel(), vec[:, :, c].ravel().astype(np.float64), nobj + 1)
                with np.errstate(invalid='ignore', divide='ignore'):
                    stat[key + '_vec'][i, :, c] = v[1:] / n[1:]
        return idx, vec, dep, s1

    def set_through(i):
        """The kept points of the standing scene of frame slot i through the camera as it stands now: how far from
        where the film's camera put them (median dx, dy, 95th and largest distance in px, points)."""
        if i not in set_pts or not len(set_pts[i][0]):
            return (np.nan,) * 4 + (0,)
        xs, ys, X = set_pts[i]
        dg = bpy.context.evaluated_depsgraph_get()
        ce = cam.evaluated_get(dg)
        proj = np.array(ce.calc_matrix_camera(dg, x=rx, y=ry, scale_x=r.pixel_aspect_x, scale_y=r.pixel_aspect_y))
        view = np.array(ce.matrix_world.inverted())
        c = np.concatenate([X, np.ones((len(X), 1))], axis=1) @ (proj @ view).T
        px = (c[:, 0] / c[:, 3] + 1) / 2 * rx
        py = (1 - (c[:, 1] / c[:, 3] + 1) / 2) * ry
        d = np.stack([px - (xs + 0.5), py - (ys + 0.5)], axis=1)
        e = np.sqrt((d ** 2).sum(axis=1))
        return float(np.median(d[:, 0])), float(np.median(d[:, 1])), float(np.percentile(e, 95)), float(e.max()), len(e)

    def do_cov(i, key, kind):
        """P2 (kind 'sharp') or P3 ('exposed') of the state that is set."""
        a2, names2, attrs2, s2 = P.render(kind)
        if not stat.get('_manifest'):
            stat['_manifest'] = True
            man = next((v for k, v in attrs2.items() if 'manifest' in k.lower() and 'object' in str(attrs2.get(k.rsplit('/', 1)[0] + '/name', 'object')).lower()), None)
            try:
                man = json.loads(man) if man else {}
                same = sum(1 for n, hx in man.items() if hash_index.get(int(hx, 16)) == index_of.get(n))
                log('cryptomatte manifest: %d names, %d with the hash this pass computes; layers: %s' % (
                    len(man), same, sorted({n.rsplit('.', 1)[0] for n in names2 if 'Crypto' in n})))
            except Exception as e:
                log('cryptomatte manifest not read: %r' % (e,))
        cov, cx, cy, other = crypto_sums(a2, names2, attrs2, hash_index, nobj)
        k = ('_cov', '_ccx', '_ccy') if kind == 'sharp' else ('_ecov', '_ecx', '_ecy')
        stat[key + k[0]][i] = cov[1:]
        with np.errstate(invalid='ignore', divide='ignore'):
            stat[key + k[1]][i] = cx[1:] / cov[1:]
            stat[key + k[2]][i] = cy[1:] / cov[1:]
        if kind == 'sharp':
            stat[key + '_other'][i] = other
        return s2

    def do_solo(i, key):
        """Every body alone before the camera; bodies whose screen boxes do not touch share a render."""
        t = time.time()
        dg = bpy.context.evaluated_depsgraph_get()
        ce = cam.evaluated_get(dg)
        boxes = {}
        for g in bodies:
            xs, ys = [], []
            for ob in members[g]:
                mw = ob.evaluated_get(dg).matrix_world
                for c in ob.bound_box:
                    q = world_to_camera_view(sc, ce, mw @ Vector(c))
                    if q.z > 0:
                        xs.append(q.x * rx)
                        ys.append((1.0 - q.y) * ry)
            if xs and max(xs) > 0 and min(xs) < rx and max(ys) > 0 and min(ys) < ry:
                boxes[g] = (min(xs) - 2, min(ys) - 2, max(xs) + 2, max(ys) + 2)
        rounds = []
        for g in sorted(boxes, key=lambda g: -(boxes[g][2] - boxes[g][0]) * (boxes[g][3] - boxes[g][1])):
            b = boxes[g]
            for rd in rounds:
                if all(b[2] < boxes[h][0] or b[0] > boxes[h][2] or b[3] < boxes[h][1] or b[1] > boxes[h][3] for h in rd):
                    rd.append(g)
                    break
            else:
                rounds.append([g])
        was = {ob.name: ob.visible_camera for ob in sc.objects}
        try:
            for rd in rounds[:o.solo_most]:
                keep = {ob.name for g in rd for ob in members[g]}
                for ob in sc.objects:
                    want = was[ob.name] and ob.name in keep
                    if ob.visible_camera != want:
                        ob.visible_camera = want
                a4, names4, _at, _s = P.render('geo')
                sidx = np.rint(chan(a4, names4, 'IndexOB', 'X')[:, :, 0]).astype(np.int64)
                sidx[(sidx < 0) | (sidx > nobj)] = 0
                sn = np.bincount(sidx.ravel(), minlength=nobj + 1)[1:]
                for g in rd:
                    for ob in members[g]:
                        stat[key + '_solo'][i, index_of[ob.name] - 1] = sn[index_of[ob.name] - 1]
        finally:
            for ob in sc.objects:
                if ob.visible_camera != was[ob.name]:
                    ob.visible_camera = was[ob.name]
        stat[key + '_solo_rounds'][i] = len(rounds)
        return time.time() - t

    def fresh():
        """What the renderer kept of the scene is thrown away: no kind of pass starts from what another kind left
        (a render with motion vectors after one without them, and the other way, is not made anew by itself)."""
        if persist:
            r.use_persistent_data = False
            r.use_persistent_data = True

    persist = not o.no_persist
    r.use_persistent_data = persist
    phases = {x.strip() for x in o.phases.split(',') if x.strip()}
    boxes, box_names = [], []
    if o.track:
        tr = json.loads(Path(o.track).read_text())
        boxes = [reg['box'] for reg in tr.get('regions') or []]
        box_names = [reg.get('what') or '' for reg in tr.get('regions') or []]
    for key in states + (['teeth'] if o.teeth > 0 and 'data' in states else []):
        arr(key + '_an', (F, S, K, 5))
        arr(key + '_an_cam', (F, S, 16), dtype=np.float64)
        arr(key + '_optics', (F, S, 4), dtype=np.float64)   # the lens, its shift across and up, the width of a camera without perspective
        arr(key + '_corner', (F, K, 8, 2))
        arr(key + '_rigid', (F, K, 8, 2))
        for k in ('_n', '_cx', '_cy', '_depth', '_cov', '_ccx', '_ccy'):
            arr(key + k, (F, nobj))
        arr(key + '_camcheck', (F, 4))
        arr(key + '_other', (F,))
    if 'film' in states:
        arr('film_vec', (F, nobj, 4))
        for k in ('_ecov', '_ecx', '_ecy', '_solo'):
            arr('film' + k, (F, nobj))
        arr('film_solo_rounds', (F,))
    if boxes and 'film' in states and 'box' in phases:
        arr('film_box', (F, S, len(boxes), 8), dtype=np.float64)
    fields = {} if o.fields else None
    tell_info = {}                                         # the plain pictures of the state late: the steps, the fastest thing, what they cost
    if fields is not None and 'geo' in phases and 'film' in states:
        fields.update(idx=np.zeros((F, ry, rx), np.uint16), vec=np.zeros((F, ry, rx, 4), np.float16), depth=np.zeros((F, ry, rx), np.float16))
    if fields is not None and o.ref > 0 and 'ref' in phases and 'film' in states:
        fields['ref'] = np.zeros((F, ry, rx), np.float16)
    if 'data' in states:
        arr('data_set', (F, 5))

    # ---- the file as it is, the way the farm's worker sets each frame; one kind of pass at a time over all frames
    def set_film(f):
        sc.frame_set(f)
        if sc.camera != cam:
            raise RuntimeError('camera changed after frame_set')

    if 'film' in states:
        t1 = time.time()
        for i, f in enumerate(frames):
            for j, s in enumerate(subs):
                if j != k0 or off:
                    prooftrack.set_frame(sc, f + s)
                    project((i, j), 'film_an')
            if not off:
                sc.frame_set(f)
                project((i, k0), 'film_an')
        secs = dict(project=time.time() - t1)
        if 'geo' in phases:
            fresh()
            t = time.time()
            for i, f in enumerate(frames):
                set_film(f)
                idx, vec, dep, _s = do_geo(i, f, 'film', True)
                if fields is not None and 'idx' in fields:
                    fields['idx'][i] = idx
                    if vec is not None:
                        fields['vec'][i] = vec
                    if dep is not None:
                        fields['depth'][i] = np.clip(dep[:, :, 0], 0, 6e4)
            secs['geo'] = time.time() - t
        if 'sharp' in phases:
            fresh()
            t = time.time()
            for i, f in enumerate(frames):
                set_film(f)
                do_cov(i, 'film', 'sharp')
            secs['sharp'] = time.time() - t
        if P.file['motion_blur'] and 'exposed' in phases:
            fresh()
            t = time.time()
            for i, f in enumerate(frames):
                set_film(f)
                do_cov(i, 'film', 'exposed')
            secs['exposed'] = time.time() - t
        if not o.no_solo and bodies and 'solo' in phases:
            fresh()
            t = time.time()
            for i, f in enumerate(frames):
                set_film(f)
                do_solo(i, 'film')
            secs['solo'] = time.time() - t
        if fields is not None and 'ref' in fields:           # a plain picture of this state: the file's lamps, bounces, blur and focus, few samples
            # Where the file's shutter is open, the same picture of the state LATE as well: by the lag the proof allows, halved
            # again and again down to the first lateness that moves the fastest thing 2 x tell_px or less (so a thing that a lag
            # under the proof's can move more than tell_px has a step that moves it between once and twice that). The fastest
            # thing: as the self-test below takes it (the box middles of the tracked objects, frame to frame), in the file's
            # state, and no faster than the picture is wide across its corners. The reader reads these like delivered pictures.
            lates, vfast = [], 0.0
            if P.file['motion_blur'] and o.tell_px > 0 and o.lag > 0 and K and F > 1:
                an = stat['film_an'][:, k0, :, 2:4].astype(np.float64)
                step = np.diff(np.asarray(frames, np.float64))
                with np.errstate(invalid='ignore', divide='ignore'):
                    vfast = float(min(np.nan_to_num(np.sqrt((np.diff(an, axis=0) ** 2).sum(axis=-1)) / step[:, None], posinf=0.0).max(), np.hypot(rx, ry)))
                if o.lag * vfast > o.tell_px:
                    lates = [float(o.lag)]
                    while lates[-1] * vfast > 2.0 * o.tell_px:
                        lates.append(lates[-1] / 2.0)
                    fields['refl'] = np.zeros((F, len(lates), ry, rx), np.float16)
                    fields['lates'] = np.array(lates)
            tell_info.update(lates=lates, fastest_px_a_frame=vfast, px=o.tell_px, shutter_open=bool(P.file['motion_blur']))
            fresh()
            t, t_late = time.time(), 0.0
            for i, f in enumerate(frames):
                set_film(f)
                if medium:
                    medium[0].frame(medium[1], f)
                a, names_, _attrs, _s = P.render('ref')
                rgb = chan(a, names_, 'Combined', 'RGB')
                fields['ref'][i] = np.clip(rgb @ np.array([.2126, .7152, .0722], np.float32), 0, 6e4)
                tl = time.time()
                for kl, dl in enumerate(lates):              # the whole state that much late (the camera and the lamps too), as the file plays it
                    prooftrack.set_frame(sc, f - dl)
                    a, names_, _attrs, _s = P.render('ref')
                    fields['refl'][i, kl] = np.clip(chan(a, names_, 'Combined', 'RGB') @ np.array([.2126, .7152, .0722], np.float32), 0, 6e4)
                t_late += time.time() - tl
            P._set('sharp')
            secs['ref'] = time.time() - t
            if lates:
                secs['ref_late'] = t_late
                tell_info['seconds'] = round(t_late, 1)
        if 'film_box' in stat:                               # the true motion of the proof's regions, at every moment across the exposure
            fresh()
            t = time.time()
            for i, f in enumerate(frames):
                for j, s in enumerate(subs):
                    if j == k0 and not off:
                        set_film(f)
                    else:
                        prooftrack.set_frame(sc, f + s)
                    a, names_, _attrs, _s = P.render('geo')
                    stat['film_box'][i, j] = box_flows(chan(a, names_, 'Vector', 'XYZW'), boxes)
            secs['box'] = time.time() - t
        log('film: %d frames in %.1f s (%s); camera check px, median dx dy, 95th, largest: %s; pixels with a surface: %d..%d' % (
            F, time.time() - t1, ', '.join('%s %.1f' % kv for kv in secs.items()),
            np.round(np.nanmax(np.abs(stat['film_camcheck']), axis=0), 4).tolist() if 'geo' in phases else '-',
            int(np.nansum(stat['film_n'], axis=1).min()), int(np.nansum(stat['film_n'], axis=1).max())))

    # ---- the data alone: curves off, the bound channels set from the data folder
    info = {}
    if 'data' in states and o.data:
        t1 = time.time()
        D = telemetry.load(o.data)
        prooftrack.set_frame(sc, mid + off)
        chain, cur = [], cam
        while cur is not None and len(chain) < 64:
            chain.append(cur)
            cur = cur.parent
        rides = {str(x.get('object')) for x in (con.get('data') or {}).get('rides') or [] if isinstance(x, dict)}
        cam_led = any(ob.name in owner_of or ob.name in deform for ob in chain) or cam.name in rides
        # what the lens does in the file at every moment (its length, its shift): the film's passes kept it; without them it is read here, before the curves go
        if 'film' in states:
            file_optics = stat['film_optics'].copy()
        else:
            file_optics = np.full((F, S, 4), np.nan)
            for i, f in enumerate(frames):
                for j, s in enumerate(subs):
                    prooftrack.set_frame(sc, f + s)
                    ce = cam.evaluated_get(bpy.context.evaluated_depsgraph_get())
                    file_optics[i, j] = (ce.data.lens, ce.data.shift_x, ce.data.shift_y, ce.data.ortho_scale)
            prooftrack.set_frame(sc, mid + off)
        own = {}                                           # which object a datablock belongs to, and as what
        for ob in bpy.data.objects:
            for idb, role in ((ob, 'object'), (ob.data, 'data'), (getattr(ob.data, 'shape_keys', None), 'shape keys')):
                if idb is not None:
                    own.setdefault(idb.as_pointer(), []).append((ob.name, role))
            for md in ob.modifiers:
                if getattr(md, 'node_group', None) is not None:
                    own.setdefault(md.node_group.as_pointer(), []).append((ob.name, 'nodes'))
        took = []
        if cam_led:
            held = hold(sc, took=took)
        else:                                              # no channel leads the camera: it stays the file's, and nothing is said about it
            held = hold(sc, keep=chain + [cam.data], took=took)
            notes.append('no channel leads the camera: in the state "the data alone" the camera stays as the file moves it, everything else is held')
        held_optics = (float(cam.data.lens), float(cam.data.shift_x), float(cam.data.shift_y), float(cam.data.ortho_scale))
        use, cinfo = prooftrack.bound(con, D, None)
        led_ids = set()
        for ch in use:
            try:
                led_ids.add(ch['owner'].id_data.as_pointer())
            except Exception:
                pass
        lens_led = cam.data.as_pointer() in led_ids
        # A channel leads where the camera is and none what its lens does: the data alone is then seen through the lens as the file
        # has it at each moment (the things are held against the data through one lens; what the file does to the lens is said
        # by itself: info["optics"]). A lens a channel leads is the data's.
        same_lens = bool(cam_led and not lens_led)
        fo = file_optics[np.isfinite(file_optics).all(axis=2)]
        info = dict(held=held, channels=cinfo, rate=D.rate, t0=D.t0, end=D.end, offset=o.data_offset, camera_led=bool(cam_led),
                    optics=dict(as_the_file=same_lens, led=bool(lens_led), held=list(held_optics),
                                lens=[float(fo[:, 0].min()), float(fo[:, 0].max())] if len(fo) else None,
                                shift_x=[float(fo[:, 1].min()), float(fo[:, 1].max())] if len(fo) else None,
                                shift_y=[float(fo[:, 2].min()), float(fo[:, 2].max())] if len(fo) else None))
        # what moved things in the file and is in no channel of the contract: the curves taken off datablocks no bound channel owns
        in_body = {n for n, g in group.items() if g}
        beside = []
        for t in took:
            who = [(n, role) for n, role in own.get(t['ptr'], []) if n in in_body]
            if t['ptr'] not in led_ids and who:
                beside.append(dict(id=t['id'], kind=t['kind'], curves=t['curves'], keys=t['keys'], nla=t['nla'], paths=t.get('paths'), of=[list(x) for x in who[:12]]))
        info['beside'] = beside[:400]
        info['riders'] = sorted({cam.name if n == 'camera' else n for n in rides})      # what the contract says rides the data: nothing of its own may move it
        loose = []
        for x in (con.get('data') or {}).get('rides') or []:
            if not isinstance(x, dict) or (x.get('shots') and str(o.shot) not in [str(s) for s in x['shots']]):
                continue
            ob, on = cam if x.get('object') == 'camera' else bpy.data.objects.get(str(x.get('object'))), str(x.get('on'))
            c = chans.get(on) or next((v for v in chans.values() if v.get('owner') == on and 'kind' not in v), None)      # "on": a pose channel, or the object one drives
            top = bpy.data.objects.get(c['owner']) if c and 'kind' not in c else None
            if ob is None or top is None:
                continue
            p, hangs = ob, False                           # the tree's own rule (kit/channels.py _chain): up its parents to what the channel drives
            while p is not None and not hangs:
                hangs = (p.parent == top and p.parent_type == 'BONE' and p.parent_bone == c['bone']) if c.get('bone') else p == top
                p = p.parent
            if not hangs:                                  # it is in the file, and so is what it should ride: it hangs on nothing of that
                loose.append(dict(object=ob.name, on=on, to=top.name + ('/' + c['bone'] if c.get('bone') else '')))
        info['riders_loose'] = loose
        movers, carried = {n for b in beside for n, role in b['of'] if role == 'object'}, {}
        for ob in bpy.data.objects:                        # what hangs on a part that curves of its own move: it moves with that part
            p = ob.parent if ob.name in in_body else None
            while p is not None:
                if p.name in movers and group.get(p.name) == group.get(ob.name):
                    carried.setdefault(p.name, []).append(ob.name)
                p = p.parent
        info['carried'] = {k: v[:400] for k, v in carried.items()}
        info['owner_box'] = sorted(tnames[k] for k in own_box)      # the owners whose box here is that of what hangs on them
        info['look'] = looks                               # per object: [its shape, its surface, how the data leads its thing] as digests
        # the same for the camera: what the file moves it by (its own curves, those of what carries it, its lens) that no
        # bound channel owns. Taken off where a channel leads the camera; kept, and said, where none does.
        cam_ptrs = {c.as_pointer() for c in chain} | {cam.data.as_pointer()}
        beside_cam = [t for t in took if t['ptr'] in cam_ptrs and t['ptr'] not in led_ids]
        if not cam_led:
            for idb in chain + [cam.data]:
                try:
                    t = moved_by(idb)
                except Exception:
                    t = None
                if t:
                    beside_cam.append(t)
        info['beside_camera'] = [{k: v for k, v in t.items() if k != 'ptr'} for t in beside_cam[:40]]
        info['no_noise'] = (con.get('data') or {}).get('no_noise', True) if isinstance(con, dict) else True      # the contract: true (the default) holds the camera to the data too
        covered = np.zeros(F, bool)

        def optics(i, j):
            if same_lens and np.isfinite(file_optics[i, j]).all():
                cam.data.lens, cam.data.shift_x, cam.data.shift_y, cam.data.ortho_scale = (float(v) for v in file_optics[i, j])
                cam.data.update_tag()

        def put(t):
            x = (t - D.t0) * D.rate
            for ch in use:
                for prop, index, values in ch['parts']:
                    prooftrack.put(ch['owner'], prop, index, telemetry.sample(values, x))
                ch['owner'].id_data.update_tag()
            bpy.context.view_layer.update()

        def when(f, s):
            return float(telemetry.moment(f + s + o.data_offset, fps, before))
        def state(i, j):
            f, s = frames[i], subs[j]
            if not cam_led:                                # the file's camera at that moment
                prooftrack.set_frame(sc, f + s)
            optics(i, j)
            put(when(f, s))
        for i, f in enumerate(frames):
            covered[i] = telemetry.holds(D, when(f, subs[k0]))
            for j, s in enumerate(subs):
                if telemetry.holds(D, when(f, s)):
                    state(i, j)
                    project((i, j), 'data_an')
        if K and o.lag > 0:
            # The data's path about each frame, for the lag the proof allows: where the data alone puts the corners of every
            # box up to `lag` frames before and after the frame's moment. The data is a series of samples with straight lines
            # between them, so its path has a corner at every sample (a bounce is one): the path is kept at the data's own
            # samples within that time and at its two ends (at most PATH points; evenly thinned beyond that, and said), seen
            # through the camera of the frame's own moment (a thing that is late is late before a camera that is not) and
            # through the camera of the point's own moment (the whole state late). No render.
            PATH = 17
            arr('data_corner_lo', (F, K, 8, 2))
            arr('data_corner_hi', (F, K, 8, 2))
            arr('data_rigid_lo', (F, K, 8, 2))
            arr('data_rigid_hi', (F, K, 8, 2))
            arr('data_path_s', (F, PATH), dtype=np.float64)   # the points' moments: frames after the frame's own (nan: none)
            arr('data_path', (F, PATH, K, 8, 2))
            arr('data_path_whole', (F, PATH, K, 8, 2))
            arr('data_path_set', (F, PATH, 5))               # the standing scene through the data's camera of the points' moments (set_through())
            arr('data_rigid_path', (F, PATH, K, 8, 2))
            thinned = 0
            for i, f in enumerate(frames):
                if not covered[i]:
                    continue
                state(i, k0)
                pv0 = camera_matrix()
                t_0 = when(f, subs[k0])
                per = when(f, subs[k0] + 1.0) - t_0          # the data's seconds in one frame
                x0, x1 = sorted(((t_0 - o.lag * per - D.t0) * D.rate, (t_0 + o.lag * per - D.t0) * D.rate))
                inner = [((n_ / D.rate + D.t0) - t_0) / per for n_ in range(int(np.ceil(x0 + 1e-9)), int(np.floor(x1 - 1e-9)) + 1)] if per else []
                inner = sorted(d for d in inner if 1e-6 < abs(d) < o.lag - 1e-6)
                if len(inner) > PATH - 2:
                    inner, thinned = [inner[int(round(q))] for q in np.linspace(0, len(inner) - 1, PATH - 2)], thinned + 1
                for j, dt in enumerate(sorted([-o.lag, o.lag] + inner)):
                    tl = when(f, subs[k0] + dt)
                    if not telemetry.holds(D, tl):
                        continue
                    if not cam_led:                        # the file's camera at the point's own moment (for the whole state late)
                        prooftrack.set_frame(sc, f + subs[k0] + dt)
                    put(tl)
                    stat['data_path_s'][i, j] = dt
                    stat['data_path'][i, j] = c_ = corners(pv0)
                    stat['data_rigid_path'][i, j] = r_ = corners(pv0, rigid_loc)
                    stat['data_path_whole'][i, j] = corners(camera_matrix())
                    if cam_led:                            # the path of the camera's own row: where the data's camera of that moment puts the standing scene
                        stat['data_path_set'][i, j] = set_through(i)
                    if dt in (-o.lag, o.lag):
                        stat['data_corner_lo' if dt < 0 else 'data_corner_hi'][i] = c_
                        stat['data_rigid_lo' if dt < 0 else 'data_rigid_hi'][i] = r_
            info['lag'] = o.lag
            info['lag_path'] = dict(most=PATH, thinned_frames=thinned, rate=D.rate)
        secs = dict(project=time.time() - t1)
        fresh()
        t = time.time()
        for i, f in enumerate(frames):
            if covered[i]:
                state(i, k0)
                do_geo(i, f, 'data', False)
                if cam_led:
                    stat['data_set'][i] = set_through(i)
        secs['geo'] = time.time() - t
        fresh()
        t = time.time()
        for i, f in enumerate(frames):
            if covered[i]:
                state(i, k0)
                do_cov(i, 'data', 'sharp')
        secs['sharp'] = time.time() - t
        if not covered.all():
            notes.append('the data does not cover %d of the frames asked for' % int((~covered).sum()))
        if o.teeth > 0 and covered.any():
            # the self-test: on a few frames the data is read late, so the passes are shown a deviation whose size is known
            t = time.time()
            an = stat['data_an'][:, k0, :, 2:4].astype(np.float64)
            fast = np.nan_to_num(np.sqrt((np.diff(an, axis=0) ** 2).sum(axis=-1))).max(axis=1) if K and F > 1 else np.zeros(max(F - 1, 0))
            pick = []
            for i in (int(v) for v in np.argsort(-fast)):
                if covered[i] and all(abs(i - j) >= 2 for j in pick):
                    pick.append(i)
                if len(pick) >= o.teeth:
                    break
            vmax = float(fast[pick].max()) if pick else 0.0
            late = next((v for v in (1.0, 2.0, 4.0) if v > o.lag and (v - o.lag) * vmax >= o.teeth_px), max(4.0, 2.0 * o.lag))

            def late_state(i):
                f = frames[i]
                tl = float(telemetry.moment(f + subs[k0] + o.data_offset + late, fps, before))
                if not telemetry.holds(D, tl):
                    return False
                if not cam_led:
                    prooftrack.set_frame(sc, f + subs[k0])
                optics(i, k0)
                put(tl)
                return True
            made = []
            for i in sorted(pick):
                if late_state(i):
                    project((i, k0), 'teeth_an')
                    made.append(i)
            fresh()
            for i in made:
                late_state(i)
                do_geo(i, frames[i], 'teeth', False)
            fresh()
            for i in made:
                late_state(i)
                do_cov(i, 'teeth', 'sharp')
            info['teeth'] = dict(frames=[int(frames[i]) for i in made], late=late, beyond=o.lag, fastest_px_a_frame=vmax)
            secs['teeth'] = time.time() - t
        log('data: %d frames in %.1f s (%s); %d datablocks had their curves taken off; channels set: %s; pixels with a surface: %d..%d' % (
            F, time.time() - t1, ', '.join('%s %.1f' % kv for kv in secs.items()), held, ', '.join(cinfo['applied']),
            int(np.nansum(stat['data_n'], axis=1).min()), int(np.nansum(stat['data_n'], axis=1).max())))

    cd = cam.data
    camera = dict(name=cam.name, type=str(cd.type), lens=float(cd.lens), sensor_width=float(cd.sensor_width), sensor_height=float(cd.sensor_height),
                  sensor_fit=str(cd.sensor_fit), shift=[float(cd.shift_x), float(cd.shift_y)], panorama=str(getattr(cd, 'panorama_type', '')) if cd.type == 'PANO' else None)
    meta = dict(blend=o.blend, shot=o.shot, threads=threads_given(), **(dict(writers=twice[:40], writers_n=len(twice), untold=untold[:40], untold_n=len(untold), beside=refused[:40], beside_n=len(refused),
                                                                           writers_search=dict(by=WRITERS_BY, sees=WRITERS_SEEN, does_not_see=WRITERS_NOT_SEEN)) if search else {}), size=[rx, ry], fps=fps, camera=camera, ref=int(o.ref), frames_before=before, mid=mid, exposure_middle=off, file=P.file, samples=o.samples,
                states=states, groups={n: g for n, g in group.items() if g}, bodies=bodies, wide=sorted(wide), parts=parts, chans=chans,
                looked=looked, hidden_in_file=hidden_before, notes=notes, data=info, tell=tell_info, seconds=round(time.time() - t0, 1), boxes=boxes, box_names=box_names, phases=sorted(phases),
                members={g: [ob.name for ob in m] for g, m in members.items() if g not in wide})
    tmp = o.out + '.tmp%d.npz' % os.getpid()
    stat.pop('_manifest', None)
    np.savez_compressed(tmp, meta=json.dumps(meta), **res, **stat)
    os.replace(tmp, o.out)
    if fields:
        tmp = o.fields + '.tmp%d.npz' % os.getpid()
        np.savez_compressed(tmp, frames=np.array(frames), **fields)
        os.replace(tmp, o.fields)
    log('written %s in %.1f s' % (o.out, time.time() - t0))
    for line in notes:
        log('note: ' + line)
    return 0


if __name__ == '__main__':
    rc = 1
    try:
        rc = main(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    except Exception:
        traceback.print_exc()
    sys.stdout.flush()
    os._exit(rc)
