# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The picture against the data, as exposed: the second part of proof_picture_exposed.py (kit/proofs.py shift2,
picture_exposed). numpy only: no Blender, no GPU, no ffmpeg needed.

    python proof_picture_exposed2.py TREE        exit 0 = pass

The rows of the mode stood in one file, which took more than 800 s alone on a slow node where one test of the
suite has 900 (tests/ckloop.sh). They stand in two files now, and none is dropped or says anything else. This part
makes its pictures and tracks with the lines of the first part (the material below: held to that file statement
for statement, so the two cannot come apart unseen) and goes on where the first ends:

  carried           a thing that something else carries: a right film through one owner reads inside, through two
                    it is not read; its own part a frame late in the pictures alone; a failure of the file stands
  place and time    the place in the pictures alone and the time of the row, each with its band; the moment a thing
                    passes its places and the places it has; depth and scatter
  the other side    the upper end of the band of a size, a made-up step that is not alike, the camera's part and a
                    lens beside the data at their floors, what a thing seen in few frames needs; SAME and the eight
                    pairs a thing is followed from, each with a case close on either side
  the parts         the parts of a thing's motion: one part reads inside, two are not read
  `proof_place`     where a named thing is, in the file: held to the data's path with the key, the earlier text
                    without it, each earlier outcome and the new one side by side
  a shape led       a named thing whose shape the data leads and whose object it does not move by itself: told and
                    owed, never a pass; what is withheld of such a row under a camera that travels (its place, its
                    size, its time), each by name, and what stands
Nothing here is about any film."""
import os
import sys
import tempfile
from pathlib import Path

import numpy as np

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree / 'kit'))
import proofs  # noqa: E402
import telemetry  # noqa: E402

rng = np.random.default_rng(7)
JOBS = max(1, min(4, len(os.sched_getaffinity(0))))
W, H, N = 480, 270, 60


def blobs(w, h, n, lo, hi, seed):
    r = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    img = np.zeros((h, w))
    for _ in range(n):
        cx, cy, s, a = r.uniform(0, w), r.uniform(0, h), r.uniform(lo, hi), r.uniform(-1, 1)
        x0, x1, y0, y1 = max(0, int(cx - 4 * s)), min(w, int(cx + 4 * s) + 1), max(0, int(cy - 4 * s)), min(h, int(cy + 4 * s) + 1)
        img[y0:y1, x0:x1] += a * np.exp(-0.5 * ((xx[y0:y1, x0:x1] - cx) ** 2 + (yy[y0:y1, x0:x1] - cy) ** 2) / s ** 2)
    return img


def moved(img, dx, dy):
    """The picture moved by (dx, dy) px, exactly (its spectrum turned)."""
    h, w = img.shape
    ky, kx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None, :]
    return np.fft.irfft2(np.fft.rfft2(img) * np.exp(-2j * np.pi * (kx * dx + ky * dy)), s=(h, w))


# ---------------------------------------------------------------- films
back = 0.5 + 0.12 * blobs(W + 64, H + 64, 2000, 1.5, 7.0, 3)
ball = 0.2 * blobs(41, 41, 60, 1.5, 4.0, 4)
R = 10.0
yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
tremble = np.cumsum(rng.normal(0, 0.12, (N, 2)) * (rng.random((N, 1)) < 0.5), axis=0)
tremble -= tremble.mean(axis=0)
tri = np.abs((15.0 * np.arange(N) + 2.0 * np.sin(np.arange(N) / 3.0)) % 760.0 - 380.0)     # to and fro, fifteen px a frame, never quite even
ball_at = np.stack([50.0 + tri, 205.0 + 20.0 * np.sin(np.arange(N) / 9.0)], axis=1)        # in the lower half: the upper regions hold the set alone
SIDE = 13
shape = ''.join('1' if ((a + 0.5) / SIDE * 2 - 1) ** 2 + ((b + 0.5) / SIDE * 2 - 1) ** 2 <= 1.0 else '0' for b in range(SIDE) for a in range(SIDE))


def frame(i, size=1.0, late=0, ball_late=0, with_ball=True, noise=0.002, seed=0, rad=R, hide=(), at=None, pan=None, lift=0.68):
    """at: the path of the thing where it is not ball_at; pan: a travel of the camera on top of its tremble; lift: how
    bright the thing is (the set around it is 0.5)."""
    j = min(max(i - late, 0), N - 1)
    cam = tremble[j] * size + (0.0 if pan is None else pan[j])
    img = moved(back, cam[0], cam[1])[32:32 + H, 32:32 + W].copy()
    if with_ball and i not in hide:
        jb = min(max(i - late - ball_late, 0), N - 1)
        c = (ball_at if at is None else at)[jb] + cam
        d2 = (xx - c[0]) ** 2 + (yy - c[1]) ** 2
        tex = np.zeros((H, W))
        x0, y0 = int(round(c[0])) - 20, int(round(c[1])) - 20
        sub = moved(ball, c[0] - round(c[0]), c[1] - round(c[1]))
        xa, ya, xb, yb = max(x0, 0), max(y0, 0), min(x0 + 41, W), min(y0 + 41, H)
        if xb > xa and yb > ya:
            tex[ya:yb, xa:xb] = sub[ya - y0:yb - y0, xa - x0:xb - x0]
        edge = np.clip(rad + 0.5 - np.sqrt(d2), 0.0, 1.0)
        img = img * (1 - edge) + (lift + tex) * edge
    return np.clip(img + np.random.default_rng(1000 * seed + i).normal(0, noise, img.shape), 0, 1)


def track(size_of_data=1.0, rad=R, surface=True, spread=(0.99, 1.01), file_ball=None, at=None, pan=None):
    """As `prooftrack.py --exposed` writes it: four regions that stand and one named thing, which is all at one depth
    and whose surface moves as one (a disc that does not turn). file_ball: what the saved file does with the thing's
    path where it is not what the data does. at, pan: as frame() has them."""
    path = lambda p: [[round(float(x), 4), round(float(y), 4)] for x, y in p]
    regs = []
    cam = tremble * size_of_data + (0.0 if pan is None else pan)
    for bi in range(2):
        for bj in range(2):
            box = [bj / 2, bi / 2, (bj + 1) / 2, (bi + 1) / 2]
            c = np.array([(box[0] + box[2]) / 2 * W, (box[1] + box[3]) / 2 * H])
            regs.append(dict(box=box, what='grid %s%d' % ('ab'[bi], bj + 1), things={'SET': 25}, file=path(c + cam), data=path(c + cam),
                             data_cam=path(c + cam), spread=list(spread)))
    by_data = (ball_at if at is None else at) + cam
    by_file = by_data if file_ball is None else file_ball(by_data)
    win = lambda p: [[round(float(x), 3), round(float(y), 3), rad] for x, y in p]
    regs.insert(0, dict(box=[0.4, 0.7, 0.5, 0.85], what='target BALL', things={'BALL': 9}, travels=True, file=path(by_file), data=path(by_data),
                        data_cam=path(by_data), window=dict(file=win(by_file), data=win(by_data)), seen=[1.0] * N, shape=[shape] * N, shape_side=SIDE,
                        parts=['BALL'], inner=0.0, depth=[1.0, 1.0],
                        surface=dict(file=path(by_file), data=path(by_data), data_cam=path(by_data), spread=[1.0, 1.0], scatter=0.0) if surface else None))
    far = path(np.array([W / 2, H / 2]) + cam)
    camera = dict(far=far, place=[[0.0, 0.0, 0.0]] * N, turn=[[1.0, 0, 0, 0, 1.0, 0, 0, 0, 1.0]] * N)
    return dict(shot='S1', frames=list(range(1, N + 1)), size=[W, H], fps=24.0, frames_before=0, exposure_middle=0.0, middle=N // 2, by='exposed',
                lens='plain', no_noise=True, notes=[], channels=dict(applied=['cam', 'ball']), camera=dict(file=camera, data=camera),
                exposure=dict(on=False, shutter=0.0, offsets=[0.0], rolling='NONE'), regions=regs)


tmp = tempfile.TemporaryDirectory()
root = Path(tmp.name)


def film(name, **how):
    d = root / name
    d.mkdir()
    pics = {}
    for i in range(N):
        g = (frame(i, **{k_: v_(i) if callable(v_) else v_ for k_, v_ in how.items()}) * 255.0 + 0.5).astype(np.uint8)      # a value may change with the frame
        telemetry.write_png(d / ('%04d.png' % (i + 1)), np.stack([g, g, g], axis=2))
        pics[i + 1] = str(d / ('%04d.png' % (i + 1)))
    return pics


def judged(pics, tr):
    r = proofs.picture(pics, tr, width=W, jobs=JOBS, keep=True, by='exposed')
    for row in r['rows']:
        f = lambda v: '-' if v is None else '%.3f' % v
        print('   %-12s %-34s agreement %s size %s +-%s late %s +-%s  %s | %s' % (
            row['what'], row['verdict'], f(row['agreement']), f(row['gain']), f(row['known']), f(row['late']), f(row['late_known']),
            row['paired'], row['why'][:150]))
    # the row is a guard: whatever the film, no thing the contract names has a pass and no shot has one
    assert r['ok'] is not True and not any(row['ok'] is True for row in r['rows'] if row['what'].startswith('target')), (r['ok'], r['says'])
    assert all(o['needs'] and 'proof_truth' in o['needs'] for o in r['owed'] if o['what'] != 'camera'), r['owed']
    return r, {row['what']: row for row in r['rows']}


RENDER = 'its places in the render itself, from render passes (the render against the data, "proof_truth")'


def along(row):
    """The most this row says of a named thing: every reading inside its limit with its band, one body, one owner. No
    verdict of it: it goes with the data's path, and is owed its places in the render."""
    return bool(row['ok'] is None and row['verdict'] == 'cannot be told' and row['reads_inside'] and row['follows_path'] and not row['which_body']
                and not row['which_late'] and 'it passes no thing by itself' in row['why'] and row['needs'] == RENDER)


def guarded(r, *names):
    """The shot of such things: no verdict, open, each of them owed (and nothing else)."""
    return bool(r['ok'] is None and r['open'] and [o['what'] for o in r['owed']] == list(names) and all(o['reads_inside'] and o['follows_path'] for o in r['owed'])
                and 'passes no thing by itself' in r['says'])


GRID = ('grid a1', 'grid a2', 'grid b1', 'grid b2')
inside = lambda row: proofs.GAIN[0] < row['gain'] - row['known'] and row['gain'] + row['known'] < proofs.GAIN[1]
# the films, tracks and paths of the first part that the rows below use again
right = film('right')
small = film('small3', size=0.7)
t7 = track()
t7['regions'][0] = dict(t7['regions'][0], seen=[1.0] * 7 + [0.0] * (N - 7))
swing = lambda t: np.stack([40 * np.sin(2 * np.pi * t / 37.0), 25 * np.sin(2 * np.pi * t / 53.0 + 1.0)], axis=1)
view = lambda lo, hi: [lo + (hi - lo) * i / 59.0 for i in range(60)]
T = np.arange(N, dtype=np.float64)
PAN = np.stack([200.0 * np.sin(T / 10.0), 12.0 * np.cos(T / 8.0)], axis=1)
REST = np.array([240.0, 135.0])
own_at = lambda t, size=1.0: size * np.stack([4.0 * np.sin(t / 5.0 + 1.0), 100.0 * np.sin(2.0 * np.pi * t / N)], axis=1)
stepped = lambda p: [None] + [[round(float(x), 4), round(float(y), 4)] for x, y in np.diff(p, axis=0)]
listed = lambda p: [[float(x), float(y)] for x, y in p]


def earned_read(late=0.0, size=1.0, sigma=0.0, part=None):
    """_own_earned() where every step is read with an error of `sigma` px, so that its bands are not nothing; part: the
    camera's steps where they are not the travel of PAN."""
    cam, o = np.diff(PAN + tremble, axis=0) if part is None else part, np.diff(own_at(T), axis=0)
    m = cam + np.diff(own_at(T - late, size), axis=0) + np.random.default_rng(8).normal(0, sigma, o.shape)
    return proofs._own_earned(m, cam + o, o, cam + o, 0.0, False, 3)


small_part = lambda amp: np.diff(3.0 * amp * np.stack([np.sin(T / 3.0), np.cos(T / 4.0)], axis=1), axis=0)


def ride_track(file_own=None, data_own=None, others=None, still=True, pan=None, rest=None, moved_by=None):
    """track() for a film under a camera that travels: `still_cam` as the tracker writes it (the regions that stand
    have no step of their own: the set stands in the world); others: what else the data moves in the shot; moved_by:
    the owners of channels through which the data moves the named thing, itself first and then what carries it."""
    pan, rest = PAN if pan is None else pan, REST if rest is None else rest
    data_own = own_at(T) if data_own is None else data_own
    file_own = data_own if file_own is None else file_own
    tr = track(at=rest + data_own, pan=pan, file_ball=lambda p: p - data_own + file_own)
    for reg in tr['regions']:
        named = reg['what'].startswith('target')
        st = dict(file=stepped(file_own if named else np.zeros((N, 2))), data=stepped(data_own if named else np.zeros((N, 2))))
        st['data_cam'] = st['data']
        if still:
            reg['still_cam'] = st
            if reg.get('surface'):
                reg['surface']['still_cam'] = st
        if named and others is not None:
            reg.update(others=list(others), others_n=len(others))
        if named and moved_by is not None:
            reg.update(moved_by=list(moved_by), moved_by_n=len(moved_by))
    return tr


ride_right = film('ride_right', at=REST + own_at(T), pan=PAN)
PAN2 = np.stack([80.0 * np.sin(T / 10.0), 40.0 * np.cos(T / 8.0)], axis=1)
REST2 = np.array([240.0, 205.0])
own2 = lambda t: np.stack([3.0 * np.sin(t / 5.0 + 1.0), 1.5 * np.sin(t / 4.0)], axis=1)
track2 = lambda **kw: ride_track(data_own=own2(T), pan=PAN2, rest=REST2, **kw)
late1 = film('ride2_late1', at=REST2 + own2(T - 1.0), pan=PAN2)
ride_still = film('ride2_still', at=np.tile(REST2, (N, 1)), pan=PAN2)
still2 = lambda **kw: ride_track(data_own=np.zeros((N, 2)), pan=PAN2, rest=REST2, **kw)


# ---------------------------------------------------------------- the material is the first part's
# Every statement above stands in proof_picture_exposed.py as it stands here, and in this order: a line of the
# material changed in one file alone fails here.
import ast  # noqa: E402

_here = ast.parse((tree / 'tests' / 'more' / 'proof_picture_exposed2.py').read_text()).body
_made = [ast.dump(_s) for _s in _here[1:[isinstance(_s, ast.Import) and _s.names[0].name == 'ast' for _s in _here].index(True)]]
_first = [ast.dump(_s) for _s in ast.parse((tree / 'tests' / 'more' / 'proof_picture_exposed.py').read_text()).body]
_at = -1
for _s in _made:
    assert _s in _first[_at + 1:], 'the material of this part is not that of proof_picture_exposed.py any more: %s' % _s[:300]
    _at = _first.index(_s, _at + 1)
print('the material ok: %d statements, each as proof_picture_exposed.py has it, in its order' % len(_made))


# A thing that something else carries: the data moves it through two owners of channels, one upon the other (its own, and that of what
# carries it, which is not the camera: the track's `moved_by`). With the camera held still the carrier's motion stays in the thing's own
# steps, and here it is some ten times the thing's own part: a frame of that part is inside every limit as a share of the two together.
carr = lambda t: np.stack([80.0 * np.sin(t / 10.0), 40.0 * np.cos(t / 8.0)], axis=1)       # the carrier's path: the data's, on time
STANDS = np.zeros((N, 2))                                                                  # the camera stands
carried = lambda **kw: ride_track(data_own=carr(T) + own2(T), pan=STANDS, rest=REST2, others=[], **kw)
carried_right = film('carried_right', at=REST2 + carr(T) + own2(T))
for owners, passes in ((['BALL'], True), (['CARRIER'], True), (['BALL', 'CARRIER'], False), (['CARRIER', 'CARRIER_2'], False), (['BALL', 'CARRIER', 'CARRIER_2'], False)):
    r, rows = judged(carried_right, carried(moved_by=owners))      # one owner (its own channel, or its carrier's alone): reads inside; more than one: which of them is late is owed
    tb = rows['target BALL']
    assert tb['own_moves'] is True and tb['exact'] == [] and tb['moved_by_n'] == len(owners) and not tb['which_body'], (owners, tb['why'])
    assert (guarded(r, 'target BALL') and along(tb)) if passes else \
        (r['ok'] is None and r['open'] and tb['ok'] is None and tb['verdict'] == 'cannot be told' and tb['which_late'] and tb['follows_path'] and not tb['reads_inside']), (
            owners, r['ok'], tb['verdict'], tb['why'])
    assert passes or tb['why'].startswith('goes with the data\'s path; which of the things that move it is late is not read: the data moves it by %s' % ' upon '.join(owners)), tb['why']
    assert passes or ([o['what'] for o in r['owed']] == ['target BALL'] and 'its place against its carrier\'s, body by body' in r['owed'][0]['needs']
                      and 'proof_truth' in r['owed'][0]['needs']), r['owed']
    assert not any(row['ok'] is False for row in r['rows']), [(row['what'], row['verdict']) for row in r['rows']]
print('carried ok: a right film of a thing moved through one owner reads inside; through two: %s' % tb['why'][:150])
# THE PICTURES show the thing's own part a frame late; its carrier is on time and the file is right
carried_late1 = film('carried_late1', at=REST2 + carr(T) + own2(T - 1.0))
r_old, rows_old = judged(carried_late1, carried())                # a track that does not say through what the data moves the thing: as the row was
assert along(rows_old['target BALL']) and rows_old['target BALL']['own_moves'] is True, (r_old['ok'], rows_old['target BALL']['why'])      # a wrong picture inside every limit
r, rows = judged(carried_late1, carried(moved_by=['BALL', 'CARRIER']))
tb = rows['target BALL']
assert r['ok'] is None and r['open'] and tb['ok'] is None and tb['verdict'] == 'cannot be told' and tb['which_late'] and tb['exact'] == [], (r['ok'], tb['verdict'], tb['why'])
assert 'which of the things that move it is late is not read: the data moves it by BALL upon CARRIER' in tb['why'] and not any(row['ok'] is False for row in r['rows']), tb['why']
print('carried ok: its own part a frame late in the pictures read inside where the track does not say what carries it; with it: %s' % tb['why'][:140])
carried_late3 = film('carried_late3', at=REST2 + carr(T) + own2(T - 3.0))      # three frames late beside it
r_old, rows_old = judged(carried_late3, carried())
r, rows = judged(carried_late3, carried(moved_by=['BALL', 'CARRIER']))
assert r['ok'] is None and r_old['ok'] is None and rows['target BALL']['ok'] is None and not any(row['ok'] is False for row in r['rows']), (r['ok'], r_old['ok'], rows['target BALL']['why'])
print('carried ok: three frames late in the pictures alone: %s (where the track does not say what carries it: %s)' % (rows['target BALL']['verdict'], rows_old['target BALL']['verdict']))
# a failure stands as it is: the FILE gives the thing and its carrier a frame late (the frames are the file's)
all_late = film('carried_all_late1', at=REST2 + carr(T - 1.0) + own2(T - 1.0))
r, rows = judged(all_late, carried(file_own=carr(T - 1.0) + own2(T - 1.0), moved_by=['BALL', 'CARRIER']))
tb = rows['target BALL']
assert r['ok'] is False and tb['ok'] is False and tb['verdict'] == 'moved by something else' and not tb['which_late'] and not tb['follows_path'], (r['ok'], tb['verdict'], tb['why'])
assert any('the camera held still' in x and 'later than the data does' in x for x in tb['exact']), tb['exact']
print('carried ok: a failure stands: %s' % tb['exact'][0][:110])

# ---------------------------------------------------------------- the place and the time of the row, each with its band
# The place, in the pictures alone (the file is right). A thing whose travel is small keeps a narrow limit (ADDED of how
# far the data moves it about its mean place); pictures in which it slips a tenth of a pixel more every frame leave its
# path beyond that limit together with its band: "another place", a failure. At six hundredths the band still reaches
# the limit: not told, and no failure
near_at = np.array([240.0, 205.0]) + np.stack([4.0 * np.sin(T / 5.0 + 1.0), 15.0 * np.sin(2.0 * np.pi * T / N)], axis=1)
slip = lambda px: near_at + px * T[:, None] * np.array([1.0, 0.0])
r, rows = judged(film('slips10', at=slip(0.10)), track(at=near_at))
tb = rows['target BALL']
assert r['ok'] is False and tb['ok'] is False and tb['verdict'].endswith('another place') and 'it leaves the path the data gives it' in tb['why'], (tb['verdict'], tb['why'])
assert tb['place']['out'] and tb['place']['drift'] - tb['place']['band'] > tb['place']['limit'] and tb['exact'] == [], tb['place']
r, rows = judged(film('slips06', at=slip(0.06)), track(at=near_at))
t6 = rows['target BALL']
assert t6['ok'] is None and not t6['reads_inside'] and 'whether it keeps to the data\'s path is not told' in t6['why'], (t6['verdict'], t6['why'])
assert not t6['place']['out'] and not t6['place']['inside'] and t6['place']['drift'] > t6['place']['limit'] >= t6['place']['drift'] - t6['place']['band'], t6['place']
print('the place in the pictures ok: %.2f px off +-%.2f fails (limit %.2f); %.2f px off +-%.2f is not told' % (
    tb['place']['drift'], tb['place']['band'], tb['place']['limit'], t6['place']['drift'], t6['place']['band']))
# The time, with its band. Under a camera that swings evenly, pictures half a frame late read half a frame, and that
# reaches LATE together with its band and is not beyond it: whether the region is on time is not told. It is no pass
# (the reading alone would not keep it out everywhere), and no failure
r, rows = judged(film('half_late', pan=swing(T - 0.505)), track(pan=swing(T)))
edge = [rows[g] for g in GRID if rows[g]['late'] is not None and rows[g]['agreement'] is not None and rows[g]['agreement'] >= proofs.SAME and inside(rows[g])
        and abs(rows[g]['late']) - rows[g]['late_known'] <= proofs.LATE <= abs(rows[g]['late']) + rows[g]['late_known']]
assert len(edge) >= 2 and all(row['ok'] is None and 'whether it is on time is not told' in row['why'] for row in edge), [
    (rows[g]['verdict'], rows[g]['agreement'], rows[g]['late'], rows[g]['late_known'], rows[g]['why'][:60]) for g in GRID]
print('the time with its band ok: half a frame late reads %s: not told' % ', '.join('%.3f+-%.3f' % (row['late'], row['late_known']) for row in edge))
# When a thing passes its places is known to three standard errors of the median. A thing that is two thirds of a frame
# behind the data reads so at its places, and with that band it is not beyond LATE: not told, and no failure (with one
# standard error it would be one, on a reading that does not bear it)
ball_path = lambda t_: np.stack([50.0 + np.abs((15.0 * t_ + 2.0 * np.sin(t_ / 3.0)) % 760.0 - 380.0), 205.0 + 20.0 * np.sin(t_ / 9.0)], axis=1)
assert np.abs(ball_path(T) - ball_at).max() < 1e-9
r, rows = judged(film('behind', at=ball_path(T - 0.68)), track())
tb = rows['target BALL']
tv = tb['votes']
assert tb['ok'] is None and r['ok'] is None and tv['seen'] >= 8 and proofs.LATE < tv['when'] and tv['when'] - tv['when_band'] <= proofs.LATE, (tb['verdict'], tv)
assert 'the places it passes' in tb['why'] and not tb['reads_inside'], tb['why']
print('the moment a thing passes its places ok: %.2f frames late +-%.2f is not beyond LATE: %s' % (tv['when'], tv['when_band'], tb['why'][:60]))
# A place tells when the thing passes it only where the thing leaves it by 2 px at least between frames (and by its own
# size): a thing of 1.5 px that goes 1.8 px a frame has no such place, and so no moment of passing
tiny_at = np.array([180.0, 205.0]) + 1.8 * T[:, None] * np.array([1.0, 0.0])
r, rows = judged(film('tiny_thing', at=tiny_at, rad=1.5), track(at=tiny_at, rad=1.5))
tv = rows['target BALL']['votes']
assert tv['used'] >= 50 and tv['places'] == 0 and tv['seen'] == 0 and tv['when'] is None and rows['target BALL']['ok'] is None, (tv, rows['target BALL']['verdict'])
print('the places a thing passes ok: a thing of 1.5 px that goes 1.8 px a frame has none (%d pairs)' % tv['used'])

# what the tracker says of a thing's depth and of how its points go their own ways (two functions of kit/prooftrack.py
# that need no Blender; the file itself does)
src = (tree / 'kit' / 'prooftrack.py').read_text()
ns = dict(np=np)
for fn in ('depth_of', 'scatter_of'):
    at = src.index('def %s(' % fn)
    exec(src[at:src.index('\ndef ', at + 1)], ns)
assert ns['depth_of']([0.0, 0.0]) == [1.0, 1.0] and ns['depth_of']([0.05, 0.1, float('nan')]) == [round(1 / 1.1, 4), round(1 / 0.9, 4)]
assert ns['depth_of']([0.2, 1.0]) is None and ns['depth_of']([float('nan')]) is None
assert ns['depth_of']([0.3], [[0.98, 1.01], [float('nan'), float('nan')], [0.97, 1.04]]) == [0.97, 1.04] and ns['depth_of']([0.1], [[float('nan')] * 2]) == [round(1 / 1.1, 4), round(1 / 0.9, 4)]
one = np.cumsum(np.random.default_rng(7).normal(0, 1.0, (40, 1, 2)), axis=0) + np.random.default_rng(8).normal(0, 5.0, (1, 9, 2))
assert ns['scatter_of'](one) == 0.0 and ns['scatter_of'](one + np.cumsum(np.random.default_rng(9).normal(0, 1.0, (40, 9, 2)), axis=0)) > 0.5
print('depth and scatter ok')

# ---------------------------------------------------------------- the same places from their other side
# The cases above hold some places from one side only, or between two cases far apart: a change the other way, or a
# floor moved between the two cases, failed nothing. Each case here is made here and says what it made.
# The upper end of GAIN: a size that reads inside GAIN and not inside it together with its band is no pass there either.
r, rows = judged(film('inner_up', size=1.094), track())
upper = [rows[g] for g in GRID if rows[g]['gain'] is not None and rows[g]['agreement'] >= proofs.SAME and proofs.GAIN[0] < rows[g]['gain'] < proofs.GAIN[1]
         and rows[g]['gain'] + rows[g]['known'] >= proofs.GAIN[1]]
assert len(upper) >= 2 and all(row['ok'] is None and 'neither inside' in row['why'] for row in upper), [(rows[g]['verdict'], rows[g]['gain'], rows[g]['known']) for g in GRID]
print('the upper end of the band ok: 1.094 reads %s: cannot be told' % ', '.join('%.3f+-%.3f' % (row['gain'], row['known']) for row in upper))
# A made-up step read at its size and NOT alike. A reader that adds to every step a part across it (0.58 of it: the step
# turned by 30 degrees, at its full length along itself) reads the made-up step of a thing in its window at 1.0 of its
# size with an agreement of 0.857, under SAME. The film itself reads right through it (the window travels with the
# data: what is left to read there is next to nothing). The reader is not shown, and the row gives no size.
keep = proofs.shift2
TURN = float(np.tan(np.radians(30.0)))
proofs.shift2 = lambda a, b, **kw: (lambda x, y, alike: (x - TURN * y, y + TURN * x, alike))(*keep(a, b, **kw))
try:
    rt, rowst = judged(right, track())
finally:
    proofs.shift2 = keep
tbt = rowst['target BALL']
assert tbt['made'] is not None and proofs.GAIN[0] <= tbt['made'] <= proofs.GAIN[1] and tbt['made_agreement'] < proofs.SAME, (tbt['made'], tbt['made_agreement'])
assert tbt['agreement'] >= proofs.SAME and inside(tbt), (tbt['agreement'], tbt['gain'], tbt['known'])          # the film's own steps read right
assert tbt['ok'] is None and not tbt['reads_inside'] and 'is not shown to tell a size' in tbt['why'], (tbt['verdict'], tbt['why'])
assert not any(row['ok'] is False or row['verdict'].endswith('another size') for row in rt['rows']), [(row['what'], row['verdict']) for row in rt['rows']]
print('a made-up step that is not alike ok: read at %.3f of its size, agreement %.3f: %s' % (tbt['made'], tbt['made_agreement'], tbt['why'][-52:]))
# The two floors of 0.02 px, each with a case close on either side of it. The camera's part of the steps (_own_earned):
part_of = lambda amp: float(np.sqrt((small_part(amp) ** 2).sum(axis=1).mean()))
assert 0.0195 < part_of(0.022) < 0.02 < part_of(0.023) < 0.0206, (part_of(0.022), part_of(0.023))
got = earned_read(part=small_part(0.023))
assert got is not None and got[0] is True and abs(got[1]['camera_part'] - part_of(0.023)) < 1e-6, got
assert earned_read(part=small_part(0.022)) is None
print('the camera\'s part at its floor ok: %.4f px a step is taken out, %.4f px is not' % (part_of(0.023), part_of(0.022)))
# ... and a lens beside the data, at a corner of the picture (_lens_alone): the view narrower by 4.5e-5 and by 4.2e-5
corner_of = lambda less: 0.5 * float(np.hypot(W, H)) * (0.60 / (0.60 - less) - 1.0)
lens_less = lambda less: proofs._lens_alone(dict(size=[W, H], camera=dict(file=dict(view=view(0.60, 0.60 - less)), data=dict(view=view(0.60, 0.60)))))
assert 0.019 < corner_of(4.2e-5) < 0.02 < corner_of(4.5e-5) < 0.021, (corner_of(4.2e-5), corner_of(4.5e-5))
just = lens_less(4.5e-5)
assert just and abs(just['corner'] - corner_of(4.5e-5)) < 1e-6 and 'no channel gives it' in just['says'], just
assert lens_less(4.2e-5) is None
print('a lens beside the data at its floor ok: %.4f px at a corner is said, %.4f px is not' % (corner_of(4.5e-5), corner_of(4.2e-5)))
# What a thing seen in fewer than eight pairs of frames is said to need: a view in which it is in the picture. (Its
# verdict comes from the line that counts the pairs; that it is not "followed" from so few says what it is owed.)
r, rows = judged(right, t7)
tb = rows['target BALL']
assert tb['votes']['used'] < 8 and tb['ok'] is None and 'pairs of frames only' in tb['why'], (tb['votes'], tb['why'])
assert 'a view in which it is in the picture and not hidden' in tb['needs'] and 'more of its motion' not in tb['needs'] and tb['needs'].endswith(RENDER), tb['needs']
print('a thing seen in few frames, what it needs ok: %s' % tb['needs'][:52])
# ---------------------------------------------------------------- two numbers, each with a case close on either side
# SAME of the made-up step. The reader that turns every step (above: by 30 degrees, an agreement of 0.857) turns it by
# 24 degrees: the made-up step reads at its size with an agreement of 0.91, alike: the reader is shown, and the thing
# reads inside as it does through the reader itself. By 26 degrees: 0.894, not alike, and the row gives no size.
def turned(deg):
    turn = float(np.tan(np.radians(deg)))
    proofs.shift2 = lambda a, b, **kw: (lambda x, y, alike: (x - turn * y, y + turn * x, alike))(*keep(a, b, **kw))
    try:
        return judged(right, track())[1]['target BALL']
    finally:
        proofs.shift2 = keep


t24, t26 = turned(24.0), turned(26.0)
assert proofs.shift2 is keep and all(proofs.GAIN[0] <= x['made'] <= proofs.GAIN[1] and x['agreement'] >= proofs.SAME and inside(x) for x in (t24, t26)), (t24['made'], t26['made'])
assert proofs.SAME - 0.012 < t26['made_agreement'] < proofs.SAME <= t24['made_agreement'] < proofs.SAME + 0.012, (t24['made_agreement'], t26['made_agreement'])
assert along(t24) and 'is not shown' not in t24['why'], (t24['verdict'], t24['why'])
assert t26['ok'] is None and not t26['reads_inside'] and 'is not shown to tell a size' in t26['why'], (t26['verdict'], t26['why'])
print('a made-up step at SAME ok: an agreement of %.3f is alike (the thing reads inside), %.3f is not (no size)' % (t24['made_agreement'], t26['made_agreement']))
# The pairs from which a thing is followed: eight. Seen in eight frames (seven pairs) it is not followed: nothing is
# said of it and it is owed a view in which it is in the picture. Seen in nine (eight pairs, each of them read) it is
# followed: the row goes on to its size (too few steps to read one here) and it is owed more of its motion.
def seen_in(n):
    tn = track()
    tn['regions'][0] = dict(tn['regions'][0], seen=[1.0] * n + [0.0] * (N - n))
    return judged(right, tn)[1]['target BALL']


s8, s9 = seen_in(8), seen_in(9)
assert (s8['votes']['used'], s8['votes']['measured'], s9['votes']['used'], s9['votes']['measured']) == (7, 7, 8, 8), (s8['votes'], s9['votes'])
assert s8['ok'] is None and 'seen in 7 pairs of frames only' in s8['why'] and not s8['reads_inside'], (s8['verdict'], s8['why'])
assert 'a view in which it is in the picture and not hidden' in s8['needs'] and 'more of its motion' not in s8['needs'] and s8['needs'].endswith(RENDER), s8['needs']
assert s9['ok'] is None and 'pairs of frames only' not in s9['why'] and 'not followed' not in s9['why'] and 'its size is not read' in s9['why'] and not s9['reads_inside'], (s9['verdict'], s9['why'])
assert 'more of its motion in the picture' in s9['needs'] and 'a view in which it is in the picture' not in s9['needs'] and s9['needs'].endswith(RENDER), s9['needs']
print('followed from eight pairs ok: in 7 pairs: %s; in 8: %s' % (s8['why'], s9['needs'][:30]))
# ---------------------------------------------------------------- the parts of a thing's motion
# The parts of a thing's motion (the track's `moved_parts`: every channel, and every driver from a led value, through
# which the data moves the thing). One owner may hold two of them: a small part that comes late beside a large part
# that is on time is inside every limit. With two parts and more the row says which part is late is not read, and
# is owed the render's places alone; with one part it reads inside, as before; two owners are said first.
def with_parts(tr, parts):
    for reg in tr['regions']:
        if reg['what'].startswith('target'):
            reg.update(moved_parts=list(parts), moved_parts_n=len(parts))
    return tr


ONE, TWO = ['BALL: channel across'], ['BALL: channel across', 'BALL: driver of location from Scene["k"] (channel k)']
r, rows = judged(carried_right, with_parts(carried(moved_by=['BALL']), ONE))
tb = rows['target BALL']
assert guarded(r, 'target BALL') and along(tb) and tb['moved_parts_n'] == 1 and tb['moved_parts'] == ONE and not tb['which_part'], (tb['verdict'], tb['why'])
for pics in (carried_right, carried_late1):                 # the right film; and the pictures with the thing's own part a frame late, which read inside every limit
    r, rows = judged(pics, with_parts(carried(moved_by=['BALL']), TWO))
    tb = rows['target BALL']
    assert r['ok'] is None and r['open'] and tb['ok'] is None and tb['verdict'] == 'cannot be told' and tb['which_part'] and tb['follows_path'], (r['ok'], tb['verdict'], tb['why'])
    assert not tb['reads_inside'] and not tb['which_late'] and not tb['which_body'] and tb['moved_parts_n'] == 2 and tb['exact'] == [], (tb['why'], tb['exact'])
    assert tb['why'].startswith('goes with the data\'s path; which part of its motion is late is not read: the data moves it through 2 parts (%s)' % '; '.join(TWO)), tb['why']
    assert tb['needs'] == RENDER and [o['what'] for o in r['owed']] == ['target BALL'] and r['owed'][0]['follows_path'] and not r['owed'][0]['reads_inside'], (tb['needs'], r['owed'])
    assert not any(row['ok'] is False for row in r['rows']), [(row['what'], row['verdict']) for row in r['rows']]
    two_why = tb['why']
r, rows = judged(carried_right, with_parts(carried(moved_by=['BALL', 'CARRIER']), TWO))
tb = rows['target BALL']
assert tb['ok'] is None and tb['which_late'] and not tb['which_part'] and 'its place against its carrier\'s, body by body' in tb['needs'], (tb['why'], tb['needs'])
print('the parts of a thing\'s motion ok: one part reads inside; two: %s; two owners: %s' % (two_why[:112], tb['why'][:76]))
# ---------------------------------------------------------------- where a named thing is, in the file (`proof_place`)
# Off unless a run asks for it (config `proof_place`; picture(place=True)). With it the middle of a thing the contract
# names is held, in the saved file, to the data's PATH from the floor of 0.02 px, however far the data moves the thing
# (without it: from ADDED of that travel alone, so that a thing a fixed way beside its path, which moves as the data
# says, is not told). Apart: a lag inside LATE (the piece of the path half a frame to either side of each frame, by
# straight pieces) and what the path bends between two frames (an eighth of the change of its step). The file against
# the data is exact: no picture is read. First the measure by itself, with a case on either side of each of its three
# numbers; every path is made here, and none of the films of this file was used to choose a number.
FR = list(range(1, 41))
u = np.arange(40.0)
line = np.stack([6.0 * u, np.zeros(40)], axis=1)                              # a straight path, 6 px a frame
bow = lambda t=0.0: np.stack([6.0 * (u - t), 0.5 * (u - t) ** 2], axis=1)     # one that bends: its step changes by 1 px a frame; t frames late


def beside(F, D, frames=None):
    a = proofs._off_path(F, D, frames)
    return None if np.isfinite(a).sum() < 6 else float(np.sqrt((a[np.isfinite(a)] ** 2).mean()))


assert beside(line, line) < 1e-9 and beside(bow(), bow()) < 1e-9
assert abs(beside(line + [0.0, 0.021], line) - 0.021) < 1e-9 and abs(beside(line - [0.0, 0.019], line) - 0.019) < 1e-9          # beside a straight path: all of it
assert beside(line + [2.9, 0.0], line) < 1e-9 and beside(line - [2.9, 0.0], line) < 1e-9                 # along it: LATE of a step (3 px) is a lag, either way,
assert abs(beside(line + [3.1, 0.0], line) - 0.1) < 1e-9 and abs(beside(line - [3.1, 0.0], line) - 0.1) < 1e-9      # and what is beyond that is not
# the path that bends, itself a quarter and half a frame late: off the straight pieces by 0.094 and 0.125 px, which is its bend (0.125); 0.7 late is not
assert beside(bow(0.25), bow()) < 1e-9 and beside(bow(0.5), bow()) < 1e-9 and beside(bow(0.7), bow()) > 0.5, (beside(bow(0.25), bow()), beside(bow(0.5), bow()), beside(bow(0.7), bow()))
across = np.stack([-u / np.hypot(6.0, u), 6.0 / np.hypot(6.0, u)], axis=1)     # the way across that path, frame by frame
assert beside(bow() + 0.14 * across, bow()) < 0.02 < beside(bow() + 0.15 * across, bow()) < 0.03, (beside(bow() + 0.14 * across, bow()), beside(bow() + 0.15 * across, bow()))
assert beside(line + [0.0, 4.5], line, [2 * f for f in FR]) is None and beside((line + [0.0, 4.5])[:7], line[:7]) is None        # every other frame: no frame has its neighbours; seven frames: five are known
corner = np.concatenate([np.stack([6.0 * u[:20], np.zeros(20)], axis=1), np.stack([np.full(20, 114.0), 6.0 * (u[:20] + 1.0)], axis=1)])     # two straight legs and a turn at one frame
nudged = lambda i: np.where((np.arange(40) == i)[:, None], corner - [0.5, 0.0], corner)       # half a px off the second leg in one frame: the frame after the turn, or five frames on
assert beside(nudged(20), corner) < 1e-9 and abs(beside(nudged(25), corner) - 0.5 / np.sqrt(38.0)) < 1e-9, (beside(nudged(20), corner), beside(nudged(25), corner))     # the bend of a turn reaches the frames beside it
steps_of = lambda p: np.diff(p, axis=0)
said = lambda F, D, **kw: proofs._exact(steps_of(F), steps_of(D), listed(F), listed(D), 1.0, 3, 24, 1, **kw)
a_bit, less = said(line + [0.0, 0.021], line, path=FR), said(line + [0.0, 0.019], line, path=FR)
assert len(a_bit) == 1 and a_bit[0].startswith('the file puts it 0.021 px') and 'beside the path the data gives it' in a_bit[0] and less == [], (a_bit, less)
assert said(line + [0.0, 4.5], line) == [] and len(said(line + [0.0, 4.5], line, path=FR)) == 1          # no path handed (the key absent, or not the middle of a named thing): ADDED of the travel alone, as before
assert said((line + [0.0, 0.5])[:7], line[:7], path=FR[:7]) == [] and 'beside the path' in said((line + [0.0, 0.5])[:8], line[:8], path=FR[:8])[0]      # five frames with both neighbours say nothing, six do
far = said(line + [0.0, 40.0], line)
assert len(far) == 1 and 'from where the data puts it' in far[0] and said(line + [0.0, 40.0], line, path=FR) == far      # beyond ADDED of the travel: the words the row has always had, once
swing = lambda t=0.0: np.stack([40.0 * np.sin(2.0 * np.pi * (u - t) / 30.0), 3.0 * np.cos(4.0 * np.pi * (u - t) / 30.0)], axis=1)
assert said(swing(0.25), swing(), path=FR) == [] and any('later than the data does' in x for x in said(swing(1.0), swing(), path=FR))      # a file a quarter of a frame late is inside LATE, by its place too
got = {}
assert said(line + [0.0, 0.019], line, path=FR, found=got) == [] and abs(got['px'] - 0.019) < 1e-9 and got['frames'] == 38 and abs(got['most'] - 0.019) < 1e-9, got      # what was measured is handed back, said or not
got = {}
assert said(line + [0.0, 40.0], line, path=FR, found=got) == far and said(line + [0.0, 0.019], line, found=got) == [] and got == {}, got        # nothing where the older words speak, nor without a path
print('the file beside the data\'s path ok: %s' % a_bit[0])


def judged_place(pics, tr):
    """judged() with the key on: the place of a named thing in the file is held to the data's path."""
    r = proofs.picture(pics, tr, width=W, jobs=JOBS, keep=True, by='exposed', place=True)
    assert r.get('on_path') is True and r['ok'] is not True and not any(row['ok'] is True for row in r['rows'] if row['what'].startswith('target')), (r['ok'], r['says'])
    assert all('beside_path' in row for row in r['rows']) and all(row['beside_path'] is None for row in r['rows'] if not row['what'].startswith('target')), [(row['what'], row.get('beside_path')) for row in r['rows']]
    return r, {row['what']: row for row in r['rows']}


import json  # noqa: E402


def plain(r):
    """A result without what the key adds (`on_path`, a row's `beside_path` and its two), key for key; its table is the rows once more."""
    drop = lambda d: {k: v for k, v in d.items() if k not in ('on_path', 'beside_path', 'beside_path_most', 'beside_path_frames', 'table', 'rows')}
    return json.dumps(dict(drop(r), rows=[drop(row) for row in r['rows']]), sort_keys=True, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))


# A right film: the key changes nothing but its own two fields, and the named thing lies on its path (0 px).
r_off, rows_off = judged(ride_right, ride_track(others=[]))
r_on, rows_on = judged_place(ride_right, ride_track(others=[]))
assert 'on_path' not in r_off and not any(k.startswith('beside') for row in r_off['rows'] for k in row), sorted(r_off)
assert plain(r_on) == plain(r_off) and guarded(r_on, 'target BALL') and along(rows_on['target BALL']), (r_on['ok'], rows_on['target BALL']['why'])
assert rows_on['target BALL']['beside_path'] < 1e-9 and rows_on['target BALL']['beside_path_frames'] == N - 2, (rows_on['target BALL']['beside_path'], rows_on['target BALL']['beside_path_frames'])
print('the key on a right film ok: the same result, the thing %.3g px beside its path over %d frames' % (rows_on['target BALL']['beside_path'], rows_on['target BALL']['beside_path_frames']))
# A film of the file itself: the file puts the named thing 2 px beside its path in every frame (the data moves it 100 px
# and more; ADDED of that is far above 2 px) and the pictures are the file's. Its steps are the data's and every reading
# of the picture is inside. The key absent: no verdict, as every such film. The key on: its place in the file fails it.
aside = np.array([0.0, 2.0])
ride_aside = film('ride_aside', at=REST + own_at(T) + aside, pan=PAN)
r_off, rows_off = judged(ride_aside, ride_track(file_own=own_at(T) + aside, others=[]))
assert guarded(r_off, 'target BALL') and along(rows_off['target BALL']) and rows_off['target BALL']['exact'] == [], (r_off['ok'], rows_off['target BALL']['why'], rows_off['target BALL']['exact'])
r, rows = judged_place(ride_aside, ride_track(file_own=own_at(T) + aside, others=[]))
tb = rows['target BALL']
assert r['ok'] is False and tb['ok'] is False and tb['verdict'] == 'moved by something else' and not tb['follows_path'] and not tb['reads_inside'], (r['ok'], tb['verdict'], tb['why'])
assert len(tb['exact']) == 1 and tb['exact'][0].startswith('the middle of the thing: the file puts it') and 'beside the path the data gives it' in tb['exact'][0], tb['exact']
assert 1.0 < tb['beside_path'] <= tb['beside_path_most'] <= 2.0 + 1e-9, (tb['beside_path'], tb['beside_path_most'])
assert not any(row['ok'] is False for row in r['rows'] if row is not tb), [(row['what'], row['verdict']) for row in r['rows']]
# a region that is NOT a named thing, 2 px beside in the same way, is not held to its path (what the file does around a thing is held from ADDED, as it was)
tr = ride_track(others=[])
grid_a1 = next(reg for reg in tr['regions'] if reg['what'] == 'grid a1')
grid_a1['file'] = [[x, y + 2.0] for x, y in grid_a1['file']]
r, rows = judged_place(ride_right, tr)
assert rows['grid a1']['exact'] == [] and rows['grid a1']['beside_path'] is None and guarded(r, 'target BALL') and along(rows['target BALL']) and not any(row['ok'] is False for row in r['rows']), (rows['grid a1']['exact'], r['says'])
print('a named thing 2 px beside its path in the file ok: the key absent: %s; the key on: %s; a region that is no named thing: not held to it' % (
    rows_off['target BALL']['verdict'], tb['exact'][0][25:118]))
# The two earlier cases of this file that the key turns, each with the key absent (the earlier row, as it is written
# above and as it stays) and with the key on, side by side.
# 1. The file gives the thing's own steps a frame late under a camera that travels some ten times as far, and the track
#    has no `still_cam`: every reading is inside. The key on: the thing is 0.301 px beside the data's path in the file.
late_file = lambda: track2(file_own=own2(T - 1.0), others=[], still=False)
r_off, rows_off = judged(late1, late_file())
r_on, rows_on = judged_place(late1, late_file())
off, on = rows_off['target BALL'], rows_on['target BALL']
assert r_off['ok'] is None and along(off) and off['exact'] == [] and off['own_moves'] is None and 'beside_path' not in off, (r_off['ok'], off['why'], off['exact'])       # the key absent: the earlier row, word for word
assert r_on['ok'] is False and on['ok'] is False and on['verdict'] == 'moved by something else' and not on['follows_path'] and on['own_moves'] is None, (r_on['ok'], on['verdict'], on['why'])
assert len(on['exact']) == 1 and on['exact'][0].startswith('the middle of the thing: the file puts it 0.301 px') and 'beside the path the data gives it' in on['exact'][0], on['exact']
assert abs(on['beside_path'] - 0.301) < 0.001 and not any(row['ok'] is False for row in r_on['rows'] if row is not on), (on['beside_path'], [(row['what'], row['verdict']) for row in r_on['rows']])
print('a frame late in the file, no `still_cam`: the key absent: %s (no verdict); the key on: %s, %.3f px beside the path' % (off['verdict'], on['verdict'], on['beside_path']))
# 2. A thing the data does not move by itself, under that camera; the file puts it 1.5 px aside (under ADDED of the path
#    in the picture). The key absent: the thing is not told. The key on: it is 0.825 px beside the data's path (where the
#    path runs the way the file is aside, that is a lag and not held). The file as the data: 0 px, and not told either way.
aside15 = np.zeros((N, 2)) + np.array([1.5, 0.0])
r_off, rows_off = judged(ride_still, still2(file_own=aside15, others=[]))
r_on, rows_on = judged_place(ride_still, still2(file_own=aside15, others=[]))
off, on = rows_off['target BALL'], rows_on['target BALL']
assert r_off['ok'] is None and off['ok'] is None and off['verdict'] == 'cannot be told' and off['own_moves'] is False and off['follows_path'] and 'beside_path' not in off, (r_off['ok'], off['verdict'], off['why'])
assert off['why'].startswith('the data does not move it by itself') and off['exact'] == [] and 'proof_truth' in off['needs'] and not any(row['ok'] is False for row in r_off['rows']), (off['why'], off['exact'])
assert r_on['ok'] is False and on['ok'] is False and on['verdict'] == 'moved by something else' and on['own_moves'] is False and not on['follows_path'], (r_on['ok'], on['verdict'], on['why'])
assert len(on['exact']) == 1 and on['exact'][0].startswith('the middle of the thing: the file puts it 0.825 px') and 'beside the path the data gives it' in on['exact'][0], on['exact']
assert abs(on['beside_path'] - 0.825) < 0.001 and not any(row['ok'] is False for row in r_on['rows'] if row is not on), (on['beside_path'], [(row['what'], row['verdict']) for row in r_on['rows']])
r_as, rows_as = judged_place(ride_still, still2(others=[]))
tb = rows_as['target BALL']
assert r_as['ok'] is None and tb['ok'] is None and tb['verdict'] == 'cannot be told' and tb['own_moves'] is False and tb['follows_path'] and tb['exact'] == [] and tb['beside_path'] < 1e-9, (tb['verdict'], tb['exact'], tb['beside_path'])
print('a thing the data does not move, 1.5 px aside in the file: the key absent: %s (not told); the key on: %s, %.3f px beside the path; the file as the data: %s' % (
    off['verdict'], on['verdict'], on['beside_path'], tb['verdict']))
# The key's way from a run's config to the task's list: written only where it is asked for.
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401  (the modules in the group folders of the install are found from here on)
import proofrun  # noqa: E402
no_run = root / 'no_run'
no_run.mkdir()
spec_off = proofrun.plan(no_run, dict(proof=True, proof_picture='exposed'))[0]
spec_on = proofrun.plan(no_run, dict(proof=True, proof_picture='exposed', proof_place=True))[0]
assert 'place' not in spec_off and spec_off.get('picture_by') == 'exposed' and spec_on.get('place') is True and {k: v for k, v in spec_on.items() if k != 'place'} == spec_off, (spec_off, spec_on)
print('the key in the task\'s list ok: `place` only where the config asks for it')
print('proof_picture_exposed2 ok')
# ---------------------------------------------------------------- a named thing whose shape the data leads
# A thing is followed by the placement of its objects. Where the data leads what changes its SHAPE (the track's
# `shaped_by`: a channel or a driver on its shape keys, its geometry or a number of a modifier; a modifier that reads
# another object the data moves) and does not move its object, the data's side has the thing standing: the row had
# "nothing to compare", the thing was not owed, and the shot read as if the data moved no named thing. Now the row
# says what leads the shape and that it does not follow it (`shape_led`), the thing is owed the render's places, and
# the shot's sentence names it. Nothing is measured, no verdict is made and none is taken away. Every track is made
# here; what the tracker writes of a file is held in proof_moved.py.
def with_shapes(tr, shapes, what='target'):
    for reg in tr['regions']:
        if reg['what'].startswith(what):
            reg.update(shaped_by=list(shapes), shaped_by_n=len(shapes))
    return tr


KEY, MOD = 'BALL: channel bulge, on its shape keys KEYS', 'BALL: its modifier Armature reads RIG, which the data moves'
TOLD = 'the data leads 1 thing that changes its shape (%s) and does not move where its object is; this proof follows a thing by the placement of its object alone' % KEY
OF_OBJECT = '; of its object this row reads: '
NAMES_IT = 'leads the shape of 1 thing the contract names whose object it does not move by itself (target BALL; this proof follows a thing by the placement of its object alone'
keep_tremble = tremble
tremble = np.zeros((N, 2))                               # the camera stands and does not tremble: the data moves no region by where things are
try:
    shape_moves = film('shape_moves', at=REST2 + carr(T))            # the pictures: the thing travels (its mesh does); its object stands, in the file and in the data
    shape_rests = film('shape_rests', at=np.tile(REST2, (N, 1)))     # the pictures: nothing moves at all
    stands = lambda **kw: ride_track(data_own=np.zeros((N, 2)), pan=STANDS, rest=REST2, others=[], **kw)
    tr_plain, tr_led, tr_two, tr_free, tr_rests = stands(), stands(), stands(), stands(file_own=carr(T)), stands()
finally:
    tremble = keep_tremble
# 1. No channel leads its shape (the track names nothing, as for a shape the film animates by itself): as it was. A
#    region that is no named thing is not told either, whatever its track says.
r0, rows0 = judged(shape_moves, with_shapes(tr_plain, [KEY], what='grid a1'))
t0 = rows0['target BALL']
assert t0['verdict'] == 'nothing to compare' and t0['ok'] is None and not t0['led'] and t0['needs'] is None and t0['shape_led'] is False and t0['object_reads'] is None, (t0['verdict'], t0['why'])
assert r0['ok'] is None and r0['open'] and r0['owed'] == [] and 'shape_led' not in r0 and r0['led'] == 0 and r0['untold'] == 0, (r0['ok'], r0['owed'], r0['says'])
assert 'the data moves the picture in 0 of them:' in r0['says'] and 'NO VERDICT' not in r0['says'] and 'shape' not in r0['says'], r0['says']
assert rows0['grid a1']['shape_led'] is False and rows0['grid a1']['verdict'] == rows0['grid a2']['verdict'] and rows0['grid a1']['shaped_by'] == [KEY], rows0['grid a1']['verdict']
# 2. A channel leads a shape key of its mesh: the thing is told and owed; every other row, the verdict and what
#    the record carries downstream are the same.
r1, rows1 = judged(shape_moves, with_shapes(tr_led, [KEY]))
t1 = rows1['target BALL']
assert t1['verdict'] == 'cannot be told' and t1['ok'] is None and not t1['led'] and t1['shape_led'] is True and t1['object_reads'] == 'nothing to compare', (t1['verdict'], t1['why'])
assert t1['why'].startswith(TOLD) and 'whether its shape moves in this shot is not measured' in t1['why'] and OF_OBJECT not in t1['why'], t1['why']
assert t1['needs'] == RENDER and not t1['follows_path'] and not t1['reads_inside'] and t1['shaped_by'] == [KEY] and t1['shaped_by_n'] == 1, (t1['needs'], t1['shaped_by'])
assert [o['what'] for o in r1['owed']] == ['target BALL'] and r1['owed'][0]['shape_led'] is True and r1['owed'][0]['shaped_by'] == [KEY] and r1['owed'][0]['needs'] == RENDER, r1['owed']
assert r1['shape_led'] == 1 and r1['led'] == 0 and r1['untold'] == 1 and NAMES_IT in r1['says'], r1['says']
assert 'NO VERDICT: 1 of the 1 things the contract names and the data moves have none (target BALL)' in r1['says'] and 'the data moves no thing the contract names' not in r1['says'], r1['says']
assert all((rows1[g]['verdict'], rows1[g]['ok'], rows1[g]['why'], rows1[g]['needs'], rows1[g]['led']) == (rows0[g]['verdict'], rows0[g]['ok'], rows0[g]['why'], rows0[g]['needs'], rows0[g]['led'])
           for g in GRID), [(rows1[g]['verdict'], rows0[g]['verdict']) for g in GRID]
assert (r0['ok'], r0['open']) == (r1['ok'], r1['open']) == (None, True) and r0['camera'] == r1['camera'], (r0['ok'], r1['ok'], r0['open'], r1['open'])
# ... downstream: the report's summary (what done.json and proof/state.json are made of) and the scene's last line
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401  (the modules in the group folders of the install are found from here on)
import proofrun  # noqa: E402
passed = dict(kind='program', title='A test that came out as expected', ok=True, says='as expected')
rep0, rep1 = proofs.report(root / 'rep_plain', [dict(passed), dict(r0)]), proofs.report(root / 'rep_led', [dict(passed), dict(r1)])
summary = lambda rep: {k_: rep[k_] for k_ in ('ok', 'tests', 'failed', 'not_run', 'open')}
assert summary(rep0) == summary(rep1) == dict(ok=True, tests=2, failed=[], not_run=[], open=[r1['title']]), (summary(rep0), summary(rep1))
assert proofrun.said(rep0) == proofrun.said(rep1) == ('the proof that was asked for gave no verdict on 1 of its 2 tests', r1['title']), (proofrun.said(rep0), proofrun.said(rep1))
print('a shape the data leads ok: without it: %s (not owed); with it: %s; the same verdict, the same report, the same last line (%s)' % (
    t0['verdict'], t1['why'][:150], proofrun.said(rep1)[0]))
# 3. Whether the shape moves in this shot is not measured: pictures in which nothing moves read the same (the strict side).
r, rows = judged(shape_rests, with_shapes(tr_rests, [KEY]))
tb = rows['target BALL']
assert r['ok'] is None and tb['verdict'] == 'cannot be told' and tb['shape_led'] and tb['why'] == t1['why'] and [o['what'] for o in r['owed']] == ['target BALL'], (tb['verdict'], tb['why'])
# 4. Two things lead its shape, and a region beside it fails (the file adds a move of its own to a region the data
#    moves): the shot is not as expected, as it would be without the thing; the thing has no verdict and is told.
moved_reg = next(reg for reg in tr_two['regions'] if reg['what'] == 'grid b2')
sway = np.stack([1.5 * np.sin(T / 6.0), 1.0 * np.cos(T / 7.0)], axis=1)
by_hand_ = np.stack([3.0 * np.sin(T / 2.5), np.zeros(N)], axis=1)
moved_reg['data'] = moved_reg['data_cam'] = [[x + a, y + b] for (x, y), (a, b) in zip(moved_reg['data'], sway)]
moved_reg['file'] = [[x + a, y + b] for (x, y), (a, b) in zip(moved_reg['data'], by_hand_)]
moved_reg['still_cam'] = dict(file=stepped(sway + by_hand_), data=stepped(sway), data_cam=stepped(sway))      # (the camera stands: its steps are its own)
r, rows = judged(shape_moves, with_shapes(tr_two, [KEY, MOD]))
tb = rows['target BALL']
assert r['ok'] is False and not r['open'] and rows['grid b2']['ok'] is False and rows['grid b2']['verdict'] == 'moved by something else', (r['ok'], rows['grid b2']['verdict'], rows['grid b2']['why'])
assert tb['ok'] is None and tb['verdict'] == 'cannot be told' and tb['shape_led'] and tb['why'].startswith('the data leads 2 things that change its shape (%s; %s) and does not' % (KEY, MOD)), tb['why']
assert [o['what'] for o in r['owed']] == ['target BALL'] and r['led'] == 1 and r['shape_led'] == 1 and 'NO VERDICT' not in r['says'], (r['owed'], r['says'])
assert 'the data moves the picture in 1 of them by where things are, and leads the shape of 1 thing the contract names' in r['says'], r['says']
print('a shape the data leads ok: beside a region that fails the shot is %s, and the thing: %s' % ('not as expected', tb['why'][:60]))
# 5. The FILE moves its object by itself (no channel does) and the data leads its shape: what the row read of the
#    object is said after the telling, and the shot's count of what moves as the file says is as it was.
r, rows = judged(shape_moves, with_shapes(tr_free, [KEY]))
tb = rows['target BALL']
assert tb['ok'] is None and not tb['led'] and tb['verdict'] == 'cannot be told' and tb['shape_led'] and tb['object_reads'] in ('moved, and not by the data', 'does not follow'), (tb['verdict'], tb['object_reads'])
assert tb['why'].startswith(TOLD) and tb['why'].endswith(OF_OBJECT + tb['object_reads']) and tb['needs'] == RENDER, tb['why']
assert ('move as the file says where the data moves nothing' in r['says']) == (tb['object_reads'] == 'moved, and not by the data') and r['ok'] is None, r['says']
print('a shape the data leads ok: where the file moves its object by itself: ...%s' % tb['why'][-70:])
# 6. Under a camera that travels the data's side has the object standing in the world, and the row is `led` (the
#    camera's travel moves it in the picture). A film that reads inside said "the data does not move it by itself
#    here" and asked for a shot in which the data does; with a shape the data leads it is told, and that is said after.
r, rows = judged(ride_still, with_shapes(still2(others=[]), [KEY]))
tb = rows['target BALL']
assert r['ok'] is None and r['open'] and tb['ok'] is None and tb['led'] and tb['own_moves'] is False and tb['verdict'] == 'cannot be told' and tb['shape_led'], (r['ok'], tb['verdict'], tb['why'])
assert tb['why'].startswith(TOLD) and (OF_OBJECT + 'cannot be told: the data does not move it by itself here') in tb['why'] and tb['object_reads'] == 'cannot be told', tb['why']
assert tb['needs'] == RENDER and tb['follows_path'] and [o['what'] for o in r['owed']] == ['target BALL'] and r['owed'][0]['shape_led'] is True and r['shape_led'] == 1 and NAMES_IT in r['says'], (tb['needs'], r['says'])
print('a shape the data leads ok: under a camera that travels: ...%s' % tb['why'][200:330])
# ... and a failure of such a row stands, word for word (the file puts the object 40 px aside; nothing of it is about a shape)
aside40 = np.zeros((N, 2)) + np.array([0.0, 40.0])
r_a, rows_a = judged(ride_still, still2(file_own=aside40, others=[]))
r_b, rows_b = judged(ride_still, with_shapes(still2(file_own=aside40, others=[]), [KEY]))
ta, tb = rows_a['target BALL'], rows_b['target BALL']
assert r_a['ok'] is False and r_b['ok'] is False and ta['ok'] is False and tb['ok'] is False and ta['verdict'] == tb['verdict'] == 'moved by something else', (ta['verdict'], tb['verdict'], ta['why'])
assert tb['why'] == ta['why'] and tb['exact'] == ta['exact'] and tb['needs'] is None and ta['needs'] is None and tb['shape_led'] is True and tb['object_reads'] is None and ta['shape_led'] is False, (ta['why'], tb['why'])
assert r_a['owed'] == r_b['owed'] == [] and r_b['shape_led'] == 1 and 'shape_led' not in r_a, (r_a['owed'], r_b['owed'])
print('a shape the data leads ok: a failure of such a row stands: %s' % tb['why'][:110])
# 7. A thing the data moves by where it is AND by its shape reads as it did: the row follows its object, and the
#    track's list is carried and not acted on (a limit: what its shape does on top is not read).
r, rows = judged(carried_right, with_shapes(carried(moved_by=['BALL']), [KEY]))
tb = rows['target BALL']
assert guarded(r, 'target BALL') and along(tb) and tb['shape_led'] is False and tb['object_reads'] is None and tb['shaped_by'] == [KEY] and tb['own_moves'] is True, (tb['verdict'], tb['why'])
assert 'shape' not in tb['why'] and 'shape_led' not in r and 'leads the shape' not in r['says'] and 'shape_led' not in r['owed'][0], (tb['why'], r['says'])
print('a shape the data leads ok: a thing the data also moves by where it is reads as before: %s' % tb['why'][:60])
print('proof_picture_exposed2 ok (with the rows of a shape the data leads)')
# ---------------------------------------------------------------- a failure by its object's path or steps, withheld
# Under a camera that travels the row of a thing whose shape the data leads is `led`: its window goes along the path
# of the thing's OBJECT and its steps are held to the object's steps, while the picture shows its mesh where the
# data's shape puts it. A RIGHT film then read "the data's motion at another place" (the mesh beside the object's
# path), "at another size" (the mesh going against the camera's travel) or "at another time" (the mesh giving the
# camera's last step back: it is seen where its object was a frame earlier). On such a thing these three are
# withheld: no verdict, each comparison by name with what it read, the thing owed its places in the render. Never a
# pass. "Moved by something else" on such a row stands, so does a failure of what a box shows whose rays do not
# meet the thing, and the three stand on a thing whose shape the data does not lead (the control of each row: the
# same film, a track that names nothing).
PLACE_, SIZE_, TIME_ = "the data's motion at another place", "the data's motion at another size", "the data's motion at another time"
WITHHELD = " (withheld, not a failure: the picture shows its shape, and the path and the steps it is held to here are its object's)"


def both(pics, tr):
    """The same pictures and the same track, read without and with a shape the data leads."""
    r_a, rows_a = judged(pics, tr())
    r_b, rows_b = judged(pics, with_shapes(tr(), [KEY]))
    assert all((rows_b[g]['verdict'], rows_b[g]['ok'], rows_b[g]['why'], rows_b[g]['needs'], rows_b[g]['withheld']) == (
        rows_a[g]['verdict'], rows_a[g]['ok'], rows_a[g]['why'], rows_a[g]['needs'], []) for g in GRID), [(rows_a[g]['verdict'], rows_b[g]['verdict']) for g in GRID]
    assert r_a['camera'] == r_b['camera'] and 'withheld' not in r_a and 'shape_led' not in r_a and rows_a['target BALL']['withheld'] == [], (r_a.get('withheld'), r_a['says'])
    return r_a, rows_a['target BALL'], r_b, rows_b['target BALL']


def is_withheld(r_a, ta, r_b, tb, kinds):
    """The control fails by the first of `kinds`; with the shape the row has no verdict and names every one of them."""
    assert r_a['ok'] is False and not r_a['open'] and ta['ok'] is False and ta['verdict'] == kinds[0] and ta['shape_led'] is False and r_a['owed'] == [], (ta['verdict'], ta['why'])
    assert r_b['ok'] is None and r_b['open'] and tb['ok'] is None and tb['verdict'] == 'cannot be told' and tb['shape_led'] is True and tb['led'] and tb['own_moves'] is False, (
        r_b['ok'], tb['verdict'], tb['why'])
    assert tb['withheld'] == list(kinds) and tb['object_reads'] == kinds[0] and tb['needs'] == RENDER and not tb['reads_inside'], (tb['withheld'], tb['object_reads'], tb['needs'])
    assert tb['why'].startswith(TOLD) and tb['why'].endswith(WITHHELD) and (OF_OBJECT + kinds[0] + ': ' + ta['why']) in tb['why'], tb['why']      # the failure's own words and numbers, whole
    assert [o['what'] for o in r_b['owed']] == ['target BALL'] and r_b['owed'][0]['shape_led'] is True and r_b['owed'][0]['needs'] == RENDER, r_b['owed']
    assert r_b['withheld'] == 1 and r_b['shape_led'] == 1 and r_b['untold'] == r_a['untold'] + 1 and r_b['told'] == r_a['told'] - 1, (r_b.get('withheld'), r_b['untold'], r_a['untold'])
    said = 'what this row holds to the object of 1 of them is withheld, not failed: target BALL, %s' % ' and '.join(k_[len("the data's motion at "):] for k_ in kinds)
    assert said in r_b['says'] and 'NO VERDICT: 1 of the 1 things the contract names and the data moves have none (target BALL)' in r_b['says'], r_b['says']
    for k_ in ('place', 'gain', 'known', 'late', 'late_known', 'agreement', 'exact', 'votes'):      # what the row measured is what it measured
        assert tb[k_] == ta[k_], (k_, ta[k_], tb[k_])


# 1. The place. The pictures: the thing slips 0.3 px more every frame off the path of its object, which stands in the
#    world; the camera travels. Without a shape the data leads: a failure, as it was. With one: withheld.
slips = film('ride2_slips', at=REST2 + 0.30 * T[:, None] * np.array([1.0, 0.0]), pan=PAN2)
r_a, ta, r_b, tb = both(slips, lambda: still2(others=[]))
assert ta['place']['out'] and 'it leaves the path the data gives it' in ta['why'] and "leave the data's path" in r_a['says'] and "leave the data's path" not in r_b['says'], (ta['place'], r_a['says'])
is_withheld(r_a, ta, r_b, tb, [PLACE_])
print('withheld ok: the place: without a shape the data leads it fails (%s); with one: ...%s' % (ta['why'][:60], tb['why'][-250:]))
# 2. The size. The pictures: the thing goes against the camera's swing, three tenths of it, so its steps in the picture
#    are 1.3 times the steps of its object; it also leaves the object's path, and both are named.
PAN3 = np.stack([20.0 * np.sin(T / 3.0), 10.0 * np.cos(T / 2.5)], axis=1)
still3 = lambda **kw: ride_track(data_own=np.zeros((N, 2)), pan=PAN3, rest=REST2, **kw)
wider = film('ride3_wider', at=REST2 + 0.3 * PAN3, pan=PAN3)
r_a, ta, r_b, tb = both(wider, lambda: still3(others=[]))
assert ta['gain'] - ta['known'] > proofs.GAIN[1] and 'the size reads' in ta['why'] and ta['place'] and ta['place']['out'], (ta['gain'], ta['known'], ta['place'], ta['why'])
is_withheld(r_a, ta, r_b, tb, [SIZE_, PLACE_])
assert (PLACE_ + ': it leaves the path the data gives it: ') in tb['why'] and tb['why'].index(SIZE_) < tb['why'].index(PLACE_), tb['why']
print('withheld ok: the size (%.2f +-%.2f) and the place (%.1f px +-%.1f, limit %.1f) of one row, each by name' % (
    ta['gain'], ta['known'], ta['place']['drift'], ta['place']['band'], ta['place']['limit']))
# 3. The time. The pictures show the thing where its object was seen a frame earlier: so does a RIGHT film in which
#    the data's shape gives the camera's last step back (made, under a camera that swings and does not turn: "its
#    steps come 1 frames late, known to +-0.021", four films of four). Its place is out as well; each is named, the
#    time first. Without a shape the data leads it is a failure, as it was.
pan_at = lambda t: np.stack([80.0 * np.sin(t / 10.0), 40.0 * np.cos(t / 8.0)], axis=1)
assert np.abs(pan_at(T) - PAN2).max() == 0.0
frame_late = film('ride2_frame_late', at=REST2 + pan_at(T - 1.0) - PAN2, pan=PAN2)
r_a, ta, r_b, tb = both(frame_late, lambda: still2(others=[]))
assert 'its steps come' in ta['why'] and 'frames late' in ta['why'] and abs(ta['late'] - 1.0) < 0.2 and ta['place']['out'], (ta['why'], ta['late'], ta['place'])
assert "show the data's motion at another time" in r_a['says'] and "show the data's motion at another time" not in r_b['says'], (r_a['says'], r_b['says'])
print('withheld: of the film a frame late the row names %s' % tb['withheld'])
is_withheld(r_a, ta, r_b, tb, [TIME_, PLACE_])
assert (PLACE_ + ': it leaves the path the data gives it: ') in tb['why'] and tb['why'].index(TIME_) < tb['why'].index(PLACE_), tb['why']
print('withheld ok: the time (%.2f frames late +-%.3f) and the place of one row, each by name: ...%s' % (ta['late'], ta['late_known'], tb['why'][-330:-110]))
# 4. "Moved by something else" on such a row stands (the file puts the object 40 px aside: exact, by the object's placement).
r_a, ta, r_b, tb = both(ride_still, lambda: still2(file_own=np.zeros((N, 2)) + np.array([0.0, 40.0]), others=[]))
assert r_a['ok'] is False and r_b['ok'] is False and ta['verdict'] == tb['verdict'] == 'moved by something else' and tb['why'] == ta['why'] and tb['exact'] == ta['exact'], (ta['verdict'], tb['verdict'])
assert tb['withheld'] == [] and tb['shape_led'] is True and 'withheld' not in r_b and r_b['owed'] == [], (tb['withheld'], r_b['owed'])
# ... and it stands where the place or the size of such a row is out as well. The file puts the object 40 px aside
#    and the pictures show the thing there, off its object's path (as in row 1) or going against the camera's swing
#    (as in row 2): the place reads out, in the second film the size too, and the row's word is the failure by the
#    object's placement, letter for letter as without a shape the data leads. Nothing is withheld.
aside = np.array([-40.0, 0.0])
slips_aside = film('ride2_slips_aside', at=REST2 + aside + 0.30 * T[:, None] * np.array([1.0, 0.0]), pan=PAN2)
wider_aside = film('ride3_wider_aside', at=REST2 + aside + 0.3 * PAN3, pan=PAN3)
for pics_, track_, size_too in ((slips_aside, still2, False), (wider_aside, still3, True)):
    r_a, ta, r_b, tb = both(pics_, lambda: track_(file_own=np.zeros((N, 2)) + aside, others=[]))
    assert ta['place'] and ta['place']['out'] and (not size_too or ta['gain'] - ta['known'] > proofs.GAIN[1]), (ta['place'], ta['gain'], ta['known'])
    assert r_a['ok'] is False and r_b['ok'] is False and ta['ok'] is False and tb['ok'] is False and ta['verdict'] == tb['verdict'] == 'moved by something else', (
        ta['verdict'], tb['verdict'], tb['why'])
    assert tb['why'] == ta['why'] and tb['exact'] == ta['exact'] and tb['place'] == ta['place'] and tb['gain'] == ta['gain'] and tb['known'] == ta['known'], (ta['why'], tb['why'])
    assert tb['withheld'] == [] and tb['object_reads'] is None and tb['needs'] is None and tb['shape_led'] is True and ta['shape_led'] is False, (
        tb['withheld'], tb['object_reads'], tb['needs'])
    assert 'withheld' not in r_b and 'withheld' not in r_b['says'] and r_a['owed'] == r_b['owed'] == [], (r_b.get('withheld'), r_b['owed'], r_b['says'])
    print('withheld ok: "moved by something else" stands where %s out as well (%.1f px off, +-%.1f, limit %.1f%s): %s' % (
        'the place and the size of such a row are' if size_too else 'the place of such a row is', ta['place']['drift'], ta['place']['band'], ta['place']['limit'],
        '; the size %.2f +-%.2f' % (ta['gain'], ta['known']) if size_too else '', tb['why'][:90]))
# 5. Nothing is withheld of a thing the data moves by where its object is, whatever leads its shape as well: the
#    file gives its own steps a frame late, and that is a failure as before.
r_a, ta, r_b, tb = both(late1, lambda: track2(file_own=own2(T - 1.0), others=[]))
assert r_b['ok'] is False and tb['ok'] is False and tb['verdict'] == ta['verdict'] == 'moved by something else' and tb['why'] == ta['why'] and tb['shape_led'] is False and tb['withheld'] == [], (
    tb['verdict'], tb['shape_led'])
print('withheld ok: "moved by something else" stands on such a row, and a thing the data moves by where it is has nothing withheld')
# 6. What a box shows whose rays do not meet the thing is not the thing's shape: where the named thing is read in a
#    box that stands and none of its rays meet it, the failure of what the box shows instead stands, whatever leads
#    the thing's shape (the pictures: every step at 0.7 of its size).
rest_ = stepped(np.zeros((N, 2)))


def unmet():
    tr = track()
    hid = dict(tr['regions'][1], what='target BALL', own=False, things={'PLATE': 20, 'BENCH': 5}, still_cam=dict(file=rest_, data=rest_, data_cam=rest_))
    return dict(tr, regions=[hid] + tr['regions'][2:])


(r_a, rows_a), (r_b, rows_b) = judged(small, unmet()), judged(small, with_shapes(unmet(), [KEY]))
ta, tb = rows_a['target BALL'], rows_b['target BALL']
assert ta['not_it'] and tb['not_it'] and tb['own_moves'] is False and tb['led'] and ta['shape_led'] is False and tb['shape_led'] is True, (tb['not_it'], tb['own_moves'], tb['shape_led'])
assert r_a['ok'] is False and r_b['ok'] is False and tb['ok'] is False and tb['verdict'] == ta['verdict'] == SIZE_ and tb['why'] == ta['why'] and 'do not meet it' in tb['why'], (tb['verdict'], tb['why'])
assert tb['withheld'] == [] and tb['object_reads'] is None and 'withheld' not in r_b and r_b['owed'] == [] and 'withheld' not in r_b['says'], (tb['withheld'], r_b['owed'], r_b['says'])
print('withheld ok: what a box shows whose rays do not meet the thing fails as it did: %s' % tb['why'][:110])
print('proof_picture_exposed2 ok (with the rows of what is withheld of a shape the data leads: its place, its size and its time)')
