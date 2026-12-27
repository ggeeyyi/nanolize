# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The picture against the data through the bent lens of a small camera (kit/camlike.py kinds action, dash, security):
the rays of the proof's boxes through the lens's own model (kit/prooftrack.py --lens-rays, kit/proofs.py
predict(lens_rays=True); config `proof_lens`, off by default), and the projection kit/proofsee.py project() uses
before a frame exists. Blender on the CPU, no GPU.

    python proof_lens.py TREE        exit 0 = pass

  the rays       through the lens's model every point a box follows is seen at the place of the box it was cast
                 from (to a hundredth of a pixel); through the straight frame, as it was, the points of a bent
                 lens lie tens of pixels from their boxes; a straight lens is the same either way
  project()      numpy alone gives Blender's place for a straight lens (fits, shift, upright frames, a camera
                 without perspective) to a thousandth of a pixel and the kit's place for its bent lenses to a
                 twentieth
  the verdict    a track of a bent lens is "not checked", as it always was. One whose rays went through the lens
                 stays "not checked" too: NO region passes through a bent lens (a picture that moves exactly as
                 the data, which a plain lens passes), and none fails by its size or its moment (pictures a plain
                 lens fails for both). What it adds is no verdict of the picture: a file whose path is off the data's by the
                 check's own measure (ADDED, a tenth of the data's own motion) fails the region and the shot; half
                 of that measure does not
  the limits     on tracks whose pictures are not read (the moves they show are given): the paths' limit is ADDED
                 itself (1.05 of it fails, 0.95 of it does not; a plain lens the same), and the other half of
                 "moved by something else" (the picture goes with the file and not with the data, the file adding
                 half of ADDED) is a verdict of the picture: a plain lens fails it, a bent lens says nothing. The paths
                 are compared only over the pairs in which the picture gave a measurement (six at least: five give no
                 verdict), and a region fails only where the data moves it (a thing the data holds still and the file
                 moves is not failed): the sentence of the key says both
  a whole shot   the test scene of proof_picture.py with its camera given each of the kit's three bent lenses: the
                 right file does not fail and no region passes, key off and key on; the same file with the arm
                 keyed beside the data: off "not checked" as it always was, on the weight's region is moved by
                 something else and the shot fails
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
import telemetry  # noqa: E402

exe = proofs.find_blender()
assert exe, 'no blender on this node'
tmp = tempfile.TemporaryDirectory()
root = Path(tmp.name)

IN_BLENDER = r'''
import json, math, sys
import bpy
import numpy as np
from mathutils import Vector
tree, out = sys.argv[sys.argv.index('--') + 1:][:2]
sys.path.insert(0, tree + '/kit')
import camlike, prooftrack, proofsee

sc = bpy.context.scene
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 4, 0), rotation=(math.pi / 2, 0, 0))
cam = bpy.data.objects.new('C', bpy.data.cameras.new('C'))
sc.collection.objects.link(cam)
sc.camera = cam
cam.location, cam.rotation_euler = (0.3, -2.0, 0.2), (math.radians(84), 0.02, math.radians(5))
rng = np.random.default_rng(3)
res = dict(rays={}, project={})


def now():
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    return dg, cam.evaluated_get(dg)


def off_box(lens_rays):
    """How far the points a box follows are seen from the places of the box they were cast from, px (largest)."""
    dg, ce = now()
    rx, ry = sc.render.resolution_x, sc.render.resolution_y
    worst = 0.0
    for box in ([0.0, 0.0, 0.25, 1 / 3], [0.75, 2 / 3, 1.0, 1.0], [0.25, 1 / 3, 0.5, 2 / 3]):
        pts = prooftrack.points_of(sc, dg, dict(box=box, part=None), None, lens_rays)
        k = 0
        for a in range(prooftrack.SUB):
            for b in range(prooftrack.SUB):
                u, v = box[0] + (box[2] - box[0]) * (a + 0.5) / prooftrack.SUB, box[1] + (box[3] - box[1]) * (b + 0.5) / prooftrack.SUB
                p = pts[k]
                k += 1
                assert p['ob'] is not None, 'a ray met nothing'
                q = prooftrack.to_view(sc, ce, p['ob'].evaluated_get(dg).matrix_world @ p['local'])
                worst = max(worst, math.hypot((q.x - u) * rx, ((1.0 - q.y) - v) * ry))
    return worst


def off_project():
    """project() of kit/proofsee.py against the place Blender / the kit gives, px (largest) over points in view."""
    dg, ce = now()
    cd = ce.data
    rx, ry = sc.render.resolution_x, sc.render.resolution_y
    c = dict(matrix=[list(r) for r in ce.matrix_world], type='ORTHO' if cd.type == 'ORTHO' else 'PERSP', lens=cd.lens, sensor_width=cd.sensor_width,
             sensor_height=cd.sensor_height, sensor_fit=cd.sensor_fit, shift_x=cd.shift_x, shift_y=cd.shift_y, ortho_scale=cd.ortho_scale)
    if cd.type == 'PANO' and cd.get('camlike_lens'):
        c['bent'] = json.loads(cd['camlike_lens'])
    worst, n = 0.0, 0
    P = np.stack([rng.uniform(-4, 4, 400), np.full(400, 4.0), rng.uniform(-3, 3, 400)], axis=1)
    px, depth = proofsee.project(P, c, (rx, ry))
    for i in range(len(P)):
        q = prooftrack.to_view(sc, ce, Vector(P[i]))
        if 0.02 < q.x < 0.98 and 0.02 < q.y < 0.98 and q.z > 0:
            worst, n = max(worst, math.hypot(q.x * rx - px[i][0], (1.0 - q.y) * ry - px[i][1])), n + 1
    assert n >= 20, n
    return worst


for name, (rx, ry, fit, sx, sy, kind) in dict(
        plain=(640, 360, 'AUTO', 0.0, 0.0, 'PERSP'), shifted=(640, 360, 'VERTICAL', 0.1, -0.05, 'PERSP'), upright=(360, 640, 'AUTO', -0.07, 0.03, 'PERSP'),
        across=(360, 640, 'HORIZONTAL', 0.0, 0.0, 'PERSP'), flat=(640, 360, 'AUTO', 0.05, 0.03, 'ORTHO')).items():
    cam.data = bpy.data.cameras.new(name)
    sc.render.resolution_x, sc.render.resolution_y = rx, ry
    cam.data.sensor_fit, cam.data.shift_x, cam.data.shift_y, cam.data.type, cam.data.ortho_scale = fit, sx, sy, kind, 9.0
    res['project'][name] = off_project()
    res['rays'][name] = [off_box(False), off_box(True)]
sc.render.resolution_x, sc.render.resolution_y = 640, 360
for kind in ('action', 'dash', 'security'):
    cam.data = bpy.data.cameras.new(kind)
    camlike._lens(sc, cam, camlike.preset(kind), {})
    assert cam.data.type == 'PANO' and cam.data.get('camlike_lens'), kind
    res['project'][kind] = off_project()
    res['rays'][kind] = [off_box(False), off_box(True)]
open(out, 'w').write(json.dumps(res))
'''

BEND = r'''
import math
import sys
import bpy
tree, kind, plant = sys.argv[sys.argv.index('--') + 1:][:3]
sys.path.insert(0, tree + '/kit')
import camlike
sc = bpy.context.scene
camlike._lens(sc, sc.camera, camlike.preset(kind), {})
assert sc.camera.data.type == 'PANO'
if plant == 'plant':                                     # the arm's angle is the data's channel `swing`: every key gets a swing of its own beside it
    arm = bpy.data.objects['ARM']
    ad = arm.animation_data
    slot = getattr(ad, 'action_slot', None)
    if slot is not None and hasattr(ad.action, 'layers'):
        curves = [fc for layer in ad.action.layers for strip in layer.strips for fc in (strip.channelbag(slot).fcurves if strip.channelbag(slot) else [])]
    else:
        curves = list(ad.action.fcurves)
    hit = 0
    for fc in curves:
        if fc.data_path == 'rotation_euler' and fc.array_index == 1:
            for k in fc.keyframe_points:
                k.co.y += 0.2 * math.sin(1.3 * k.co.x)
                hit += 1
            fc.update()
    assert hit > 20, hit
bpy.ops.wm.save_mainfile()
'''


def blender(script, *args, blend=None):
    f = root / ('s%d.py' % int(time.time() * 1000))
    f.write_text(script)
    cmd = [exe, '-b'] + ([str(blend)] if blend else ['--factory-startup']) + ['--python-exit-code', '1', '-P', str(f), '--'] + [str(a) for a in args]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    assert p.returncode == 0, (p.stdout + p.stderr)[-1500:]


# ---------------------------------------------------------------- the rays and the projection
blender(IN_BLENDER, tree, root / 'res.json')
res = json.loads((root / 'res.json').read_text())
for name, (straight, bent) in res['rays'].items():
    print('%-9s the points of a box are seen %.3f px from it through the straight frame, %.4f px through the lens; project() is %.4f px from the kit' % (
        name, straight, bent, res['project'][name]))
    assert bent < 0.01, (name, bent)
    if name in ('action', 'dash', 'security'):
        assert straight > 10.0 and res['project'][name] < 0.05, (name, straight, res['project'][name])
    else:
        assert straight < 0.01 and res['project'][name] < 1e-3, (name, straight, res['project'][name])


# ---------------------------------------------------------------- the verdict of a bent track
def texture(h, w, seed=1):
    r = np.random.default_rng(seed)
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None, :]
    f = np.hypot(fy, fx)
    f[0, 0] = 1.0
    a = (r.normal(size=f.shape) + 1j * r.normal(size=f.shape)) / f
    a[0, 0] = 0
    t = np.fft.irfft2(a, s=(h, w))
    return np.clip((t - t.mean()) / t.std() * 0.15 + 0.5, 0, 1)


W, H, N = 160, 90, 13
steps = np.random.default_rng(2).normal(0, 1.0, (N - 1, 2))
base, place, pics = texture(H, W), np.zeros(2), {}
ky, kx = np.fft.fftfreq(H)[:, None], np.fft.rfftfreq(W)[None, :]
for i in range(N):
    img = np.fft.irfft2(np.fft.rfft2(base) * np.exp(-2j * np.pi * (kx * place[0] + ky * place[1])), s=(H, W))
    telemetry.write_png(str(root / ('%04d.png' % (i + 1))), np.repeat((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)[:, :, None], 3, 2))
    pics[i + 1] = str(root / ('%04d.png' % (i + 1)))
    if i < N - 1:
        place = place + steps[i]
path = (np.vstack([np.zeros((1, 2)), np.cumsum(steps, axis=0)]) + np.array([80.0, 45.0])).tolist()
track = dict(shot='S1', frames=list(range(1, N + 1)), size=[W, H], lens='bent',
             regions=[dict(box=[0.1, 0.1, 0.9, 0.9], what='grid a1', things={'SET': 25}, data=path, file=path)])


def film(scale=1.0, late=0, name='p'):
    """Pictures of the texture moved by the steps at `scale` of their size, `late` frames late."""
    place, out = np.zeros(2), {}
    moves = np.vstack([np.zeros((late, 2)), steps])[:N - 1] * scale
    for i in range(N):
        img = np.fft.irfft2(np.fft.rfft2(base) * np.exp(-2j * np.pi * (kx * place[0] + ky * place[1])), s=(H, W))
        f = root / ('%s%04d.png' % (name, i + 1))
        telemetry.write_png(str(f), np.repeat((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)[:, :, None], 3, 2))
        out[i + 1] = str(f)
        if i < N - 1:
            place = place + moves[i]
    return out


def judged(pictures, tr):
    r = proofs.picture(pictures, tr, width=W, jobs=1, keep=False)
    return r, [x['ok'] for x in r['rows']]


plain, rays = dict(track, lens='plain'), dict(track, lens_rays=True)
a, _ = judged(pics, track)
assert a.get('not_checked') is True and a['ok'] is None and a['rows'][0]['ok'] is None and 'NOT CHECKED' in a['says'], (a.get('not_checked'), a['ok'])
# (iii) no region passes through a bent lens: the picture moves exactly as the data, and a plain lens passes it
c, oks = judged(pics, plain)
assert c['ok'] is True and oks == [True] and c['rows'][0]['verdict'] == 'goes with the data', (c['ok'], oks)
b, oks = judged(pics, rays)
assert b.get('not_checked') is True and b['ok'] is None and b.get('open') is False and oks == [None] and 'NOT CHECKED' in b['says'], (b.get('not_checked'), b['ok'], b.get('open'), oks)
print('a bent track: not checked; with its rays through the lens: not checked either, no region passes (a plain lens passes this picture)')
# (i) a right file does not fail: pictures a plain lens fails by their size and by their moment say nothing through a bent one
for what, pictures, word in (('0.7 of the size', film(scale=0.7, name='s'), "the data's motion at another size"), ('a frame late', film(late=1, name='l'), "the data's motion at another time")):
    c, oks = judged(pictures, plain)
    assert c['ok'] is False and c['rows'][0]['verdict'] == word, (what, c['ok'], c['rows'][0]['verdict'])
    b, oks = judged(pictures, rays)
    assert b['ok'] is None and b.get('not_checked') is True and b.get('open') is False and oks == [None], (what, b['ok'], oks)
    print('the picture at %s: a plain lens fails it (%s); through a bent lens, key on, the right file does not fail and nothing passes' % (what, word))
# (ii) a file whose path is off the data's by the check's own measure fails, whatever the picture shows; half the measure does not
beside = np.random.default_rng(7).normal(0, 1.0, (N - 1, 2))
own = float(np.sqrt(((steps - steps.mean(axis=0)) ** 2).sum(axis=1).mean()))
unit = float(np.sqrt(((beside - beside.mean(axis=0)) ** 2).sum(axis=1).mean()))
for share, fails in ((2.0 * proofs.ADDED, True), (0.5 * proofs.ADDED, False)):
    off_path = (np.vstack([np.zeros((1, 2)), np.cumsum(steps + beside * (share * own / unit), axis=0)]) + np.array([80.0, 45.0])).tolist()
    tr = dict(rays, regions=[dict(track['regions'][0], file=off_path)])
    b, oks = judged(pics, tr)
    if fails:
        assert b['ok'] is False and oks == [False] and b['rows'][0]['verdict'] == 'moved by something else' and b.get('not_checked') is True, (share, b['ok'], oks)
        assert 'MOVED BY SOMETHING ELSE' in b['says'] and 'NOT CHECKED' in b['says'], b['says'][:300]
        a, oks = judged(pics, dict(tr, lens_rays=False))   # the key off: as it always was, such a file is let through
        assert a['ok'] is None and a.get('not_checked') is True and oks == [None], (a['ok'], oks)
    else:
        assert b['ok'] is None and oks == [None] and b.get('not_checked') is True, (share, b['ok'], oks)
    print('a file that adds %.2f of the data\'s own motion: %s' % (share, 'the region and the shot fail, key on (key off: not checked)' if fails else 'no failure'))


# (ii, at the measure itself) and (iv): on tracks whose pictures are not read. The reader of the pictures (proofs.measure) is replaced by the
# moves the pictures are to show, so every number that reaches the rule is known and a limit can be asked from just above and just under
N2 = 41
steps2 = np.random.default_rng(21).normal(0, 1.0, (N2 - 1, 2))
beside2 = np.random.default_rng(22).normal(0, 1.0, (N2 - 1, 2))


def spread(x):
    return float(np.sqrt(((x - x.mean(axis=0)) ** 2).sum(axis=1).mean()))


def way(moves):
    return (np.vstack([np.zeros((1, 2)), np.cumsum(moves, axis=0)]) + np.array([80.0, 45.0])).tolist()


def told(file_moves, shown, lens='bent', lens_rays=True, data_moves=None):
    """picture() of a track of one region: the data moves it by steps2 (or data_moves), the file by file_moves, the pictures show
    `shown` (a row without numbers: a pair in which the picture gave no measurement)."""
    tr = dict(shot='S1', frames=list(range(1, N2 + 1)), size=[W, H], lens=lens,
              regions=[dict(box=[0.1, 0.1, 0.9, 0.9], what='grid a1', things={'SET': 25}, data=way(steps2 if data_moves is None else data_moves), file=way(file_moves))])
    if lens_rays:
        tr['lens_rays'] = True
    m = np.concatenate([np.asarray(shown, np.float64)[:, None, :], np.ones((len(shown), 1, 1))], axis=2)
    kept, proofs.measure = proofs.measure, (lambda files, boxes, width=960, jobs=None, ffmpeg=None: (m, (W, H)))
    try:
        r = proofs.picture({f: 'not-read-%04d.png' % f for f in tr['frames']}, tr, width=W, jobs=1, keep=False)
    finally:
        proofs.measure = kept
    return r, [x['ok'] for x in r['rows']]


def adds(share):
    """The file's moves: the data's and, beside them, `share` of the data's own motion."""
    return steps2 + beside2 * (share * spread(steps2) / spread(beside2))


# the limit of the paths is ADDED, and it is asked from both sides: 1.05 of it fails the region and the shot, 0.95 of it fails nothing
for share, fails in ((1.05 * proofs.ADDED, True), (0.95 * proofs.ADDED, False)):
    b, oks = told(adds(share), steps2)
    assert abs(b['rows'][0]['added'] - share * spread(steps2)) < 1e-9, (share, b['rows'][0]['added'], share * spread(steps2))
    if fails:
        assert b['ok'] is False and oks == [False] and b['rows'][0]['verdict'] == 'moved by something else' and b.get('not_checked') is True, (share, b['ok'], oks)
    else:
        assert b['ok'] is None and oks == [None] and b.get('not_checked') is True and b.get('open') is False, (share, b['ok'], oks)
    a, oks = told(adds(share), steps2, lens_rays=False)            # the key off: not checked on either side
    assert a['ok'] is None and a.get('not_checked') is True and oks == [None], (share, a['ok'], oks)
    c, oks = told(adds(share), steps2, lens='plain', lens_rays=False)   # a plain lens has the same limit: the rule is the base's, at the base's measure
    assert (c['ok'], oks) == ((False, [False]) if fails else (True, [True])), (share, c['ok'], oks)
    print('a file that adds %.3f of the data\'s own motion (%.2f of the limit): %s' % (share, share / proofs.ADDED, 'the region and the shot fail' if fails else 'no failure'))

# (iv) the other half of "moved by something else" is a verdict of the picture (it goes with the file from FOLLOWS on and with the data under
# it): through a bent lens it judges nothing. A file that adds half of ADDED, pictures that show part of the data's motion and the file's
# addition many times over: a plain lens fails the region by that half, through a bent lens with the key on nothing fails and nothing passes
# The same is asked just under the paths' limit (0.95 of ADDED): there the first line that holds the paths against the limit must say "not off"
# by itself, or the picture's half would fail through a bent lens (the pictures show the file's addition as large as half the data's motion)
for share in (0.5, 0.95):
    part = adds(share * proofs.ADDED) - steps2
    part = part - part.mean(axis=0)
    fits = []
    for c_ in np.linspace(0.4, 1.0, 6001):
        shown = c_ * steps2 + (5.0 / share) * part
        ag, agf = proofs.compare(shown, steps2).get('agreement'), proofs.compare(shown, adds(share * proofs.ADDED)).get('agreement')
        if ag is not None and agf is not None and agf >= proofs.FOLLOWS > ag:
            fits.append((shown, ag, agf))
    assert fits, 'no pictures go with the file and not with the data'
    shown, ag, agf = fits[len(fits) // 2]                              # the middle of the stretch that fits: both sides clear of FOLLOWS
    assert agf - proofs.FOLLOWS > 0.005 and proofs.FOLLOWS - ag > 0.005, (ag, agf)
    c, oks = told(adds(share * proofs.ADDED), shown, lens='plain', lens_rays=False)
    assert c['ok'] is False and oks == [False] and c['rows'][0]['verdict'] == 'moved by something else', (c['ok'], oks, c['rows'][0]['verdict'])
    assert c['rows'][0]['added'] < proofs.ADDED * spread(steps2) and c['rows'][0]['agreement_file'] >= proofs.FOLLOWS > c['rows'][0]['agreement'], c['rows'][0]
    b, oks = told(adds(share * proofs.ADDED), shown)
    assert b['ok'] is None and oks == [None] and b.get('not_checked') is True and b.get('open') is False and 'NOT CHECKED' in b['says'], (b['ok'], oks, b['says'][:300])
    assert 'MOVED BY SOMETHING ELSE' not in b['says'], b['says'][:300]
    a, oks = told(adds(share * proofs.ADDED), shown, lens_rays=False)
    assert a['ok'] is None and a.get('not_checked') is True and oks == [None], (a['ok'], oks)
    print('pictures that go with the file (%.4f) and not with the data (%.4f), the file adding %.2f of the limit: a plain lens fails the region; '
          'through a bent lens, key on or off, not checked' % (agf, ag, share))

# (v) the two limits of what the key adds, as its words state them. The paths are compared only over the pairs of frames in which the picture
# gave a measurement, six of them at least: a file that adds three times ADDED fails with six such pairs and has no verdict with five (a plain
# lens the same: the limit is the base's). And a region fails only where the data moves it: a thing that the data holds still and the file
# moves is not failed, with the key or without it
for pairs_, fails in ((6, True), (5, False)):
    shown = steps2.copy()
    shown[pairs_:] = np.nan
    b, oks = told(adds(3.0 * proofs.ADDED), shown)
    c, oks_c = told(adds(3.0 * proofs.ADDED), shown, lens='plain', lens_rays=False)
    if fails:
        assert b['ok'] is False and oks == [False] and b['rows'][0]['verdict'] == 'moved by something else' and b.get('not_checked') is True, (pairs_, b['ok'], oks)
        assert (c['ok'], oks_c) == (False, [False]), (pairs_, c['ok'], oks_c)
    else:
        assert b['ok'] is None and oks == [None] and b['rows'][0]['added'] is None and b.get('not_checked') is True and b.get('open') is False, (
            pairs_, b['ok'], oks, b['rows'][0]['added'])
        assert c['ok'] is None and oks_c == [None] and c['rows'][0]['added'] is None, (pairs_, c['ok'], oks_c)
    print('a file that adds three times the limit, %d pairs with a measurement: %s' % (pairs_, 'the region and the shot fail' if fails else 'no verdict'))
still = np.zeros_like(steps2)
for lens, rays in (('bent', True), ('bent', False), ('plain', False)):
    b, oks = told(beside2, beside2, lens=lens, lens_rays=rays, data_moves=still)
    assert b['ok'] is None and oks == [None] and b['rows'][0]['verdict'] == 'moved, and not by the data', (lens, rays, b['ok'], oks, b['rows'][0]['verdict'])
    assert 'MOVED BY SOMETHING ELSE' not in b['says'], b['says'][:300]
    if rays:                                                       # ... and the sentence of the key says the two limits, and not "without the picture"
        assert b.get('not_checked') is True and b.get('open') is False, (b.get('not_checked'), b.get('open'))
        assert 'over the pairs of frames in which the picture gave a measurement (six at least)' in b['says'] and \
            'a thing the data holds still and the file moves is not failed' in b['says'] and 'without the picture' not in b['says'], b['says']
print('a thing the data holds still and the file moves: not failed, through a bent lens (key on or off) and through a plain one')

# ---------------------------------------------------------------- a whole shot through each of the kit's bent lenses
t0 = time.time()
run = scene_of.build(exe, sys.executable, root / 'shot', 'S2')
for kind in ('action', 'dash', 'security'):
    here = root / kind / 'out'
    shutil.copytree(run, here)
    blender(BEND, tree, kind, 'right', blend=proofs.locate(here, 'S2')['blend'])
    off = proofs.frames_check(here, 'S2', out=root / kind / 'off', burst=40, burst_width=320, burst_samples=4, keep=False)
    on = proofs.frames_check(here, 'S2', out=root / kind / 'on', burst=40, burst_width=320, burst_samples=4, keep=False, lens_rays=True)
    assert off.get('not_checked') is True and off['ok'] is None, (kind, off.get('not_checked'), off['ok'])
    oks = [r['ok'] for r in on['rows']]
    assert on.get('not_checked') is True and on['ok'] is None and on.get('open') is False, (kind, on.get('not_checked'), on['ok'], on.get('open'))
    assert len(oks) >= 8 and all(v is None for v in oks), (kind, oks)          # (i) the right file does not fail, (iii) and no region passes
    assert 'in none of the' in on['says'] and 'NOT CHECKED' in on['says'], on['says'][:400]
    print('%-9s the right file: off not checked; on not checked, %d regions, none passes and none fails (the picture alone would say: %s)' % (
        kind, len(oks), ', '.join(sorted({r['verdict'] for r in on['rows']}))))
here = root / 'planted' / 'out'
shutil.copytree(run, here)
blender(BEND, tree, 'action', 'plant', blend=proofs.locate(here, 'S2')['blend'])
off = proofs.frames_check(here, 'S2', out=root / 'planted' / 'off', burst=40, burst_width=320, burst_samples=4, keep=False)
on = proofs.frames_check(here, 'S2', out=root / 'planted' / 'on', burst=40, burst_width=320, burst_samples=4, keep=False, lens_rays=True)
print('four files built and checked twice each in %.0f s' % (time.time() - t0))
print('planted, off:', off['says'][-260:])
print('planted, on: ', on['says'][-420:])
assert off.get('not_checked') is True and off['ok'] is None, (off.get('not_checked'), off['ok'])       # as it always was: let through
failed = [r for r in on['rows'] if r['ok'] is False]
assert on['ok'] is False and on.get('not_checked') is True and failed, (on['ok'], on.get('not_checked'), [r['verdict'] for r in on['rows']])
assert all(r['verdict'] == 'moved by something else' for r in failed) and any('BOB' in str(r['what']) for r in failed), [(r['what'], r['verdict']) for r in failed]
assert not any(r['ok'] for r in on['rows']), [(r['what'], r['ok']) for r in on['rows']]
assert (on.get('camera') or {}).get('ok') is not False, on.get('camera')       # the camera is the data's: the regions' paths alone tell
print('the arm keyed beside the data, through the lens: %d of %d regions are moved by something else (%s); the shot fails' % (
    len(failed), len(on['rows']), ', '.join(str(r['what']) for r in failed)))
print('proof_lens: ok')
