# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The picture against the data, as exposed (kit/proofs.py shift2, picture_exposed): what it reads, what it says
when it cannot tell, that a true deviation is still found, and every number the mode has of its own. numpy only:
no Blender, no GPU, no ffmpeg needed.

    python proof_picture_exposed.py TREE        exit 0 = pass

Pictures are made here: a set of random blobs that stands in the world, moved on the screen by a known path (a
camera's tremble), and a disc with its own pattern that crosses it. The track is written by hand, as
`prooftrack.py --exposed` writes it.

  the reader        shift2 reads a move of 0.03 to 0.4 px to within 3 %, where shift() reads 0.875 of a small one;
                    with a faint pattern that stands still on the screen it stays within 6 % and shift() does not
  a right film      the named thing goes with the data's path in every reading (size, time and place each inside
                    its limit with its band; `reads_inside`): the most this row says of a thing. It is no pass: the
                    thing is owed its places in the render and the shot has no verdict; the regions that are not
                    named go with the data too and earn nothing
  a guard           no film of this file, however right, gets a pass from this row (judged() holds it for every
                    one): it fails a shot or leaves it open. A picture in which the thing stands a fixed way off
                    its place in every frame reads inside every limit as well, which is why
  the shot          no named thing that the data moves: no verdict, however many regions go with the data; a named
                    thing that cannot be read: no verdict, and it is owed
  a small tremble   0.03 px a frame under heavy noise: its size is known several times less well, a region that
                    cannot tell says why, none fails
  another size      the picture moves at 0.7 of the data's size: not as expected; at 0.895 (outside GAIN by less than
                    the band): cannot be told, neither a pass nor a failure; at 0.95: goes with the data
  one frame late    the whole picture: "another time"; the thing alone, one frame late in a right picture: "another
                    time": it passes the places the data gives it a frame late
  made-up steps     every size that is believed has the reader shown on made-up steps of that size on the same
                    frames; a reader that returns 0.8 of every step gives "cannot be told", never "another size"
  the file          a file that moves the thing otherwise than the data (another size, another place, a frame late)
                    is "moved by something else" whatever the picture shows, with what the file does in words
  no thing          the thing is not in the picture: no verdict for the shot (a named thing is owed one)
  keys off          picture() without by='exposed' gives the result it gave: the track is not read otherwise
  the camera        its own row in three cases: a channel leads it and the file moves it otherwise (not as
                    expected, with its size in the picture); no channel leads it and the file moves it (no verdict,
                    owed: the shot cannot pass), or the contract leaves it to its author (said, nothing held)
  what may not show a region predicted from points on a surface that may show what is behind it: cannot be told,
                    with the share; the twin whose points all show themselves still fails
  the time          a region whose points move unlike each other is asked for its time over the whole shot only;
                    frames missing or shown again are told by the steps of two regions or more
  its own motion    a thing that goes with a camera's travel and whose own steps the file gives a frame late: as a
                    share of the steps in the picture that lies inside every limit; with the camera held still for
                    every step (the track's `still_cam`) it is "moved by something else"; LATE, GAIN and ADDED each
                    with a case on either side, as shares of the thing's own motion; a thing the data does not move
                    by itself: cannot be told, never a failure by a share of nothing and never a pass
  its own readings  hold for the thing's own motion as well: one moved thing under a camera that travels, a right file
                    and pictures in which the thing's own steps come a frame late: inside every limit as a share of
                    the steps in the picture, not told with the camera's part taken out of both sides (never a
                    failure); three frames late beside it; its own lag, size and place each with a case on either side
  which body        where the data moves other things in the shot too, a named thing that goes along its path is
                    "goes with the data's path; which body is not read": it is owed that, body by body; with one
                    moved thing the row reads inside (`reads_inside`), and is owed its places in the render
  the numbers       TELLS, ALIKE, HELD, FITS, _SOFT, STANDS, three standard errors, the rests of a lag, the band of
                    the place: each with a case on either side of it
  one by one        what "goes with the data" rests on, each with a film or steps that only it decides: the size
                    with its band from inside GAIN, the time with its band, the reader shown on a thing in its
                    window, a thing's own lag and own size with their bands (three standard errors), the camera's
                    part and a lens beside the data from 0.02 px; a thing that slips off its path in the pictures
                    alone fails ("another place") beyond the limit with its band; the moment a thing passes its
                    places is known to three standard errors, and a place tells it from 2 px; a shutter that rolls
                    and a thing seen in fewer than eight pairs are not told (the other side of each; the parts: the end)
Nothing here is about any film. From a thing that is carried on, the rows are in proof_picture_exposed2.py."""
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


# ---------------------------------------------------------------- the reader
base = blobs(256, 192, 500, 1.5, 6.0, 1)
still = 0.004 * blobs(256, 192, 3000, 0.7, 1.2, 2)          # a faint pattern that stands on the screen
for d in (0.03, 0.1, 0.4):
    a, b = base, moved(base, d, -0.5 * d)
    old, new = proofs.shift(a, b), proofs.shift2(a, b)
    assert abs(new[0] / d - 1) < 0.03 and abs(new[1] / (-0.5 * d) - 1) < 0.03, (d, new)
    if d <= 0.1:
        assert old[0] / d < 0.95, (d, old)                    # two rounds leave part of a small move unread
    new = proofs.shift2(a + still, b + still)
    assert abs(new[0] / d - 1) < 0.06, (d, new)
assert proofs.shift2(base, moved(base, 3.3, -2.2))[0] > 3.25
print('reader ok')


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
# a right film: the named thing reads inside every limit, and that is no pass: it is owed, and the shot has no verdict
right = film('right')
r, rows = judged(right, track())
assert guarded(r, 'target BALL') and r.get('by') == 'exposed', (r['ok'], r['owed'], r['says'])
tb = rows['target BALL']
assert along(tb) and inside(tb) and abs(tb['late']) + tb['late_known'] < proofs.LATE, (tb['verdict'], tb['why'], tb['gain'], tb['known'], tb['needs'])
assert tb['place'] and tb['place']['inside'] and not tb['place']['out'] and tb['place']['covered'] >= proofs.HELD * tb['votes']['used'], tb['place']
assert tb['votes']['places'] >= 8 and tb['votes']['seen'] >= 8 and abs(tb['votes']['when']) < 0.5, tb['votes']
assert tb['band'] and abs(tb['known'] - np.sqrt(sum(v * v for v in tb['band'].values()))) < 1e-9 and tb['exact'] == [], (tb['band'], tb['exact'])
assert tb['paired'] in ('all of it, against the points on its surface', 'its edge, against its middle'), tb['paired']
assert not any(row['ok'] is False for row in r['rows']), [(row['what'], row['verdict'], row['why']) for row in r['rows']]
assert rows['grid a1']['ok'] and rows['grid a2']['ok'] and inside(rows['grid a1']) and inside(rows['grid a2'])
print('right film ok: no verdict by this row alone; sizes %s' % ', '.join('%.3f+-%.3f' % (row['gain'], row['known']) for row in r['rows'] if row['ok'] or row['reads_inside']))
for row in r['rows']:                                    # no size without the reader shown on made-up steps of that size (kit/proofsee.py)
    if row['ok'] or row['reads_inside']:
        assert row['made'] is not None and proofs.GAIN[0] <= row['made'] <= proofs.GAIN[1] and row['made_agreement'] >= proofs.SAME, (row['what'], row['made'])
        assert row['travels'] or (row['limit'] is not None and row['limit'] <= row['rms_predicted'] * 1.5), (row['what'], row['limit'], row['rms_predicted'])
print('made-up steps ok: read at %s' % ', '.join('%.3f' % row['made'] for row in r['rows'] if row['ok'] or row['reads_inside']))
# why the row is a guard: pictures in which the thing stands a fixed way off its place in every frame (the file is right) have the
# same steps, and every reading of the row lies inside its limit as on the right film. It is no failure, and it must be no pass.
r, rows = judged(film('aside2', at=ball_at + np.array([0.0, 2.0])), track())
tb = rows['target BALL']
assert guarded(r, 'target BALL') and along(tb) and inside(tb), (r['ok'], tb['verdict'], tb['why'])
print('a guard ok: a thing 2 px off its place in every picture reads as the right film does (%s): no pass' % tb['why'][:90])
# a reader that is not shown to read a step gives no size, right or wrong: the same film with a reader that returns 0.8 of every step
keep = proofs.shift2
proofs.shift2 = lambda a, b, **kw: tuple(v * (0.8 if n < 2 else 1.0) for n, v in enumerate(keep(a, b, **kw)))
try:
    r8, rows8 = judged(right, track())
finally:
    proofs.shift2 = keep
assert r8['ok'] is not True and not any(row['verdict'].endswith('another size') for row in r8['rows']), [(row['what'], row['verdict']) for row in r8['rows']]
assert rows8['grid a1']['ok'] is None and 'made-up step' in rows8['grid a1']['why'], (rows8['grid a1']['verdict'], rows8['grid a1']['why'])
tb8 = rows8['target BALL']                               # ... and of a thing in its window (the step made up there is what a size wrong by TELLS would leave in it)
assert tb8['ok'] is None and not tb8['reads_inside'] and 'made-up step' in tb8['why'] and 'is not shown to tell a size' in tb8['why'], (tb8['verdict'], tb8['why'])
assert tb8['made'] is not None and tb8['made'] < proofs.GAIN[0] and tb8['made_agreement'] >= proofs.SAME, (tb8['made'], tb8['made_agreement'])
print('a reader not shown ok: %s' % rows8['grid a1']['why'][:150])

small = film('small3', size=0.7)
# the shot. No named thing that the data moves: regions that are not named go with the data and earn no pass
t0 = track()
r, rows = judged(right, dict(t0, regions=t0['regions'][1:]))
assert r['ok'] is None and r['open'] and sum(bool(rows[g]['ok']) for g in GRID) >= 2 and 'never passes one' in r['says'], (r['ok'], r['says'])
# ... and one of them can fail it
r, rows = judged(small, dict(t0, regions=t0['regions'][1:]))
assert r['ok'] is False and sum(rows[g]['verdict'].endswith('another size') for g in GRID) >= 2, r['says']
print('the shot ok: regions that are not named fail a shot and never pass one')

# a named thing that is read in a box that stands, and none of whose rays meet it (the track says so: `own` false):
# what the box shows goes with the data, and that is not the thing going with the data: no pass, and the thing is owed
tn = track()
tn['regions'][1] = dict(tn['regions'][1], what='target RIM', own=False, things={'PLATE': 20, 'BENCH': 5})
r, rows = judged(right, dict(tn, regions=tn['regions'][1:]))
rim = rows['target RIM']
assert rim['ok'] is None and rim['not_it'] and 'do not meet it' in rim['why'] and 'PLATE' in rim['why'], (rim['verdict'], rim['why'])
assert r['ok'] is None and [o_['what'] for o_ in r['owed']] == ['target RIM'], (r['ok'], r['owed'])
assert rim['led'] and 'render passes' in rim['needs'] and r['owed'][0]['needs'] == rim['needs'], rim['needs']
tn['regions'][1]['own'] = True                           # the same box with its rays on the thing: the thing reads inside, and is owed the render's places
r, rows = judged(right, dict(tn, regions=tn['regions'][1:]))
assert along(rows['target RIM']) and guarded(r, 'target RIM'), (rows['target RIM']['verdict'], rows['target RIM']['why'], r['says'])
r, rows = judged(small, dict(tn, regions=[dict(tn['regions'][1], own=False)] + tn['regions'][2:]))      # what it shows instead can still fail the shot
assert r['ok'] is False and rows['target RIM']['ok'] is False and 'do not meet it' in rows['target RIM']['why'], (rows['target RIM']['verdict'], rows['target RIM']['why'])
print('a named thing the rays do not meet ok: %s' % rim['why'][:120])

# a tremble near what the picture shows, under heavy noise: never a failure, a reason where it cannot tell, and the
# size is known less well than that of the larger motion
known = rows8 and min(row['known'] for row in judged(right, track())[0]['rows'] if not row['travels'])
tiny = track(size_of_data=0.35)
r, rows = judged(film('tiny', size=0.35, with_ball=False, noise=0.03), dict(tiny, regions=tiny['regions'][1:]))
assert r['ok'] is None and not any(row['ok'] is False for row in r['rows']), r['says']
assert all(row['led'] for row in r['rows']) and all(row['why'] for row in r['rows'] if row['ok'] is None), [(row['verdict'], row['why']) for row in r['rows']]
assert rows['grid a1']['known'] > 3 * known, (rows['grid a1']['known'], known)
print('small tremble ok: %s' % (rows['grid a1']['why'][:90] or rows['grid a1']['verdict']))

# the picture at another size. Far outside GAIN: a failure. Outside it by less than the band: cannot be told (the
# same reading with its band decides either way: it is no pass and no failure). Inside with its band: goes with the data
r, rows = judged(small, track())
assert r['ok'] is False, r['says']
assert sum(row['verdict'].endswith('another size') for row in r['rows']) >= 2, [(row['what'], row['verdict'], row['gain'], row['known']) for row in r['rows']]
assert all(row['gain'] + row['known'] < proofs.GAIN[0] for row in r['rows'] if row['verdict'].endswith('another size'))
print('another size ok: %s' % ', '.join('%.3f' % row['gain'] for row in r['rows'] if row['verdict'].endswith('another size')))
r, rows = judged(film('near', size=0.895), track())
near = [rows[g] for g in GRID if rows[g]['gain'] is not None and rows[g]['gain'] < proofs.GAIN[0] <= rows[g]['gain'] + rows[g]['known']]
assert near and all(row['ok'] is None and 'neither inside' in row['why'] for row in near), [(rows[g]['verdict'], rows[g]['gain'], rows[g]['known']) for g in GRID]
r, rows = judged(film('within', size=0.95), track())
assert sum(bool(rows[g]['ok']) and inside(rows[g]) for g in GRID) >= 2 and not any(rows[g]['ok'] is False for g in GRID), [(rows[g]['verdict'], rows[g]['gain']) for g in GRID]
# ... and from the inside: a size that reads inside GAIN and not inside it together with its band is no pass either
r, rows = judged(film('inner', size=0.908), track())
inner = [rows[g] for g in GRID if rows[g]['gain'] is not None and rows[g]['agreement'] >= proofs.SAME and proofs.GAIN[0] < rows[g]['gain'] < proofs.GAIN[1]
         and rows[g]['gain'] - rows[g]['known'] <= proofs.GAIN[0]]
assert len(inner) >= 2 and all(row['ok'] is None and 'neither inside' in row['why'] for row in inner), [(rows[g]['verdict'], rows[g]['gain'], rows[g]['known']) for g in GRID]
print('the band decides either way ok: 0.895 reads %s, 0.908 reads %s: cannot be told; 0.95 goes with the data' % (
    ', '.join('%.3f+-%.3f' % (row['gain'], row['known']) for row in near), ', '.join('%.3f+-%.3f' % (row['gain'], row['known']) for row in inner)))

# the picture one frame late
r, rows = judged(film('late', late=1), track())
assert r['ok'] is False and any(row['verdict'].endswith('another time') for row in r['rows']), [(row['what'], row['verdict'], row['why']) for row in r['rows']]
print('one frame late ok')

# the thing alone one frame late
r, rows = judged(film('ball_late', ball_late=1), track())
assert rows['target BALL']['verdict'].endswith('another time') and r['ok'] is False, (rows['target BALL']['verdict'], rows['target BALL']['why'], rows['target BALL']['votes'])
print('thing one frame late ok: %s' % rows['target BALL']['why'][:120])
# STANDS, from above: a faint thing under heavy grain, one frame late. What differs at its places is still STANDS times
# what differs in most pictures at many of them, and it is seen passing them a frame late (at twice STANDS it would be
# seen at one place or two, and nothing would say that it is late)
r, rows = judged(film('faint_late', ball_late=1, lift=0.53, noise=0.05), track())
tv = rows['target BALL']['votes']
assert rows['target BALL']['verdict'].endswith('another time') and r['ok'] is False and 16 <= tv['seen'] < tv['places'], (rows['target BALL']['verdict'], rows['target BALL']['why'], tv)
print('STANDS from above ok: a faint thing under grain is seen passing %d of %d places, a frame late' % (tv['seen'], tv['places']))

# the thing is not in the picture: the grid goes with the data, the shot has no verdict, the thing is owed one
# (STANDS: nothing stands out at the places the data gives it: it is not seen passing any)
no_ball = film('no_ball', with_ball=False)
r, rows = judged(no_ball, track())
assert rows['target BALL']['ok'] is None and r['ok'] is None and r['open'] and [o['what'] for o in r['owed']] == ['target BALL'], (rows['target BALL']['verdict'], r['ok'])
assert sum(bool(row['ok']) for row in r['rows']) >= 2 and 'NO VERDICT' in r['says'], r['says']
assert rows['target BALL']['votes']['seen'] == 0, rows['target BALL']['votes']
assert 'render passes' in rows['target BALL']['needs'] and all(row['needs'] is None for row in r['rows'] if row['ok'] is not None or not row['what'].startswith('target'))
print('no thing ok')

# a shutter that rolls: each line is exposed at another moment, which the track does not follow. The right film has no
# verdict in any region the data leads, and the named thing does not read inside
tr_roll = track()
tr_roll['exposure'] = dict(tr_roll['exposure'], rolling='TOP')
r, rows = judged(right, tr_roll)
led_rows = [row for row in r['rows'] if row['led']]
assert r['ok'] is None and len(led_rows) >= 3 and all(row['ok'] is None and 'the shutter of this file rolls (TOP)' in row['why'] for row in led_rows), [(row['what'], row['verdict'], row['why'][:60]) for row in r['rows']]
assert not rows['target BALL']['reads_inside'] and not rows['target BALL']['follows_path'] and rows['target BALL']['needs'] == RENDER, rows['target BALL']['needs']
print('a rolling shutter ok: %s' % rows['target BALL']['why'][:100])

# HELD: a thing that is hidden for three tenths of the shot is not followed; hidden for a tenth it is
r, rows = judged(film('hidden3', hide=range(20, 38)), track())
assert rows['target BALL']['ok'] is None and 'not followed' in rows['target BALL']['why'], (rows['target BALL']['verdict'], rows['target BALL']['why'])
r, rows = judged(film('hidden1', hide=range(27, 33)), track())
v = rows['target BALL']['votes']
assert v['measured'] >= proofs.HELD * v['used'] and 'not followed' not in rows['target BALL']['why'] and rows['target BALL']['ok'] is not False, (rows['target BALL']['why'], v)
print('HELD ok: hidden for a tenth, %d of %d pairs read: %s' % (v['measured'], v['used'], rows['target BALL']['verdict']))
# a thing the data has in the picture in seven frames only (six pairs of them): nothing is said of it from so few, right or wrong
t7 = track()
t7['regions'][0] = dict(t7['regions'][0], seen=[1.0] * 7 + [0.0] * (N - 7))
r, rows = judged(right, t7)
tb = rows['target BALL']
assert tb['ok'] is None and tb['votes']['used'] < 8 and 'pairs of frames only' in tb['why'] and not tb['reads_inside'] and r['ok'] is None, (tb['verdict'], tb['why'], tb['votes'])
print('a thing seen in few frames ok: %s' % tb['why'])

# _SOFT: a thing whose outline is finer than the reader is soft has no edge reading; without a surface to be held to it has no size
for rad, has in ((10.0, True), (9.0, False)):
    r, rows = judged(right if rad == R else film('rad%d' % rad, rad=rad), track(rad=rad, surface=False))
    tb = rows['target BALL']
    assert (tb['known'] is not None and tb['paired'] == 'its edge, against its middle') == has, (rad, tb['paired'], tb['known'], tb['why'])
    assert has or ('finer than the reader is soft' in tb['why'] and tb['ok'] is None), tb['why']
print('_SOFT ok: an outline of %.2f px a ray is read, of %.2f px not' % (2 * 10.0 / SIDE, 2 * 9.0 / SIDE))

# TELLS: a region whose points are predicted to move unlike each other by more than TELLS has no one motion: no size, right or wrong
r, rows = judged(small, track(spread=(1 - proofs.TELLS - 0.01, 1 + proofs.TELLS + 0.01)))
assert abs(proofs.TELLS - 0.5 * (proofs.GAIN[1] - proofs.GAIN[0])) < 1e-12
assert all(rows[g]['ok'] is None and 'unlike each other' in rows[g]['why'] for g in GRID), [(rows[g]['verdict'], rows[g]['why']) for g in GRID]
r, rows = judged(small, track(spread=(1 - proofs.TELLS + 0.01, 1 + proofs.TELLS - 0.01)))
assert sum(rows[g]['verdict'].endswith('another size') for g in GRID) >= 2, [(rows[g]['verdict'], rows[g]['why']) for g in GRID]
print('TELLS ok')

# the file against the data, through the same camera: no picture is read, and no picture reading replaces it
for name, fb, word in (('another size', lambda p: p[0] + 1.3 * (p - p[0]), 'times as far'), ('another place', lambda p: p + np.array([30.0, 0.0]), 'px (root mean square) from where'),
                       ('a frame late', lambda p: np.concatenate([p[:1], p[:-1]]), 'frames later')):
    r, rows = judged(right, track(file_ball=fb))
    tb = rows['target BALL']
    assert r['ok'] is False and tb['verdict'] == 'moved by something else' and any(word in e for e in tb['exact']), (name, tb['verdict'], tb['exact'], tb['why'])
print('the file ok: %s' % tb['exact'][0][:110])

# keys off: the same call without by= is the plain check, whatever the track is
plain = proofs.picture(film('right2'), track(), width=W, jobs=1, keep=True)
assert plain.get('by') is None and 'why' not in plain['rows'][0], plain['rows'][0].keys()

# ---------------------------------------------------------------- the numbers, one by one
# ALIKE and FITS, at the reader itself: two windows of one thing, which the reader is given without a search. Each
# gate has a pair that only it keeps out. FITS: the pattern on the thing is another one in the second window: the
# windows are still alike in part (the same outline), and the reader goes looking, further than FITS; and a thing
# that lies off the place the window is given is read as far as FITS and no further. ALIKE: grain that is another
# one in each picture leaves the reader where it is (far inside FITS) and the windows less and less alike.
other = 0.2 * blobs(41, 41, 60, 1.5, 4.0, 5)
BIG = 30.0
big = 0.2 * blobs(81, 81, 400, 1.5, 4.0, 4)
grains = [blobs(81, 81, 3000, 1.2, 2.5, seed) for seed in (11, 12)]
grains = [g * big.std() / g.std() for g in grains]


def window_pair(mix=1.0, off=0.0, grain=None):
    """The reader's row for one pair, and what the reader says is left between the two windows (px)."""
    rad, tex, lift = (R, (ball, mix * ball + np.sqrt(max(0.0, 1.0 - mix * mix)) * other), 0.68) if grain is None else (
        BIG, (big + grain * grains[0], big + grain * grains[1]), 0.5)
    half, pics = int(np.ceil(1.3 * rad)) + 8, []
    for t_, cx in zip(tex, (200.0, 200.0 + off)):
        edge = np.clip(rad + 0.5 - np.sqrt((xx - cx) ** 2 + (yy - 135.0) ** 2), 0.0, 1.0)
        full, h = np.zeros((H, W)), t_.shape[0] // 2
        full[135 - h:135 + h + 1, int(round(cx)) - h:int(round(cx)) + h + 1] = moved(t_, cx - round(cx), 0.0)
        pics.append(back[32:32 + H, 32:32 + W] * (1 - edge) + (lift + full) * edge)
    proofs._EV.update(regs=[dict(win=[[200.0, 135.0, rad]] * 2, use=[True, True], shape=[shape] * 2, side=SIDE, half=half)], wide=W)
    ex, ey, _al = proofs.shift2(proofs._cut(pics[0], 200.0, 135.0, half)[0], proofs._cut(pics[1], 200.0, 135.0, half)[0],
                                weights=proofs._outline(shape, SIDE, rad, half)[0], find=False)
    return proofs._ev_pair(pics[0], pics[1], 0, {})[0], float(np.hypot(ex, ey))


(same, left_same), (changed, left_changed) = window_pair(mix=0.9), window_pair(mix=0.6)
assert np.isfinite(same[0]) and left_same < proofs.FITS and same[2] >= proofs.ALIKE, (same[:3], left_same)
assert not np.isfinite(changed[0]) and left_changed > proofs.FITS and changed[2] >= proofs.ALIKE, (changed[:3], left_changed)
left = {off: window_pair(off=off)[0] for off in (1.0, 2.5, 3.5, 5.0)}
assert all(np.isfinite(left[o][0]) and abs(left[o][0] - o) < 0.25 for o in (1.0, 2.5)), {o: v[:3] for o, v in left.items()}
assert not any(np.isfinite(left[o][0]) for o in (3.5, 5.0)) and 2.5 < proofs.FITS < 3.5, {o: v[:3] for o, v in left.items()}
print('FITS ok: 2.5 px left over is read (%.2f), 3.5 px is not; another pattern leaves %.1f px (alike %.2f) and is not read' % (left[2.5][0], left_changed, changed[2]))
(fine, left_fine), (coarse, left_coarse) = window_pair(grain=1.0), window_pair(grain=2.0)
assert np.isfinite(fine[0]) and fine[2] >= proofs.ALIKE and left_fine < proofs.FITS, (fine[:3], left_fine)
assert not np.isfinite(coarse[0]) and coarse[2] < proofs.ALIKE and left_coarse < proofs.FITS, (coarse[:3], left_coarse)
assert fine[2] - proofs.ALIKE < 0.2 and proofs.ALIKE - coarse[2] < 0.2, (fine[2], coarse[2])
print('ALIKE ok: two windows alike to %.2f are read, to %.2f are not (%.2f px left over: inside FITS)' % (fine[2], coarse[2], left_coarse))

# the lag, with its band. A smooth swing one frame late is beyond LATE with its band (a smooth path gives no correlation
# gain at the lag, so nothing else says it); on time it is inside; between whole frames it is read as it is
t = np.arange(120.0)
swing = lambda t: np.stack([40 * np.sin(2 * np.pi * t / 37.0), 25 * np.sin(2 * np.pi * t / 53.0 + 1.0)], axis=1)
st = np.diff(swing(t), axis=0)
noise = np.random.default_rng(3).normal(0, 0.02, st.shape)
for late in (1.0, 0.5, 1.4, 2.6, -1.0):
    lag, band, corr = proofs._lag(np.diff(swing(t - late), axis=0) + noise, st)
    assert abs(lag - late) < 0.1 and band < 0.2 and corr >= proofs.FOLLOWS, (late, lag, band, corr)
    assert (abs(lag) - band > proofs.LATE) == (abs(late) > 0.6), (late, lag, band)
lag0, band0, _c = proofs._lag(st + noise, st)
assert abs(lag0) + band0 < proofs.LATE, (lag0, band0)
# the rest a lag may leave. With no whole frames to try: a frame and a half (as far as the predicted steps' own change
# reaches); beside a whole number of frames: three quarters of a frame. Beyond that the steps tell no lag at all
late_of = lambda late, most: proofs._lag(np.diff(swing(t - late), axis=0) + noise, st, most)
assert abs(late_of(1.4, 0)[0] - 1.4) < 0.1 and abs(late_of(-1.4, 0)[0] + 1.4) < 0.1, (late_of(1.4, 0), late_of(-1.4, 0))
assert late_of(1.6, 0) == (None, None, None) and late_of(-1.6, 0) == (None, None, None), (late_of(1.6, 0), late_of(-1.6, 0))
assert abs(late_of(1.7, 1)[0] - 1.7) < 0.1 and late_of(1.8, 1) == (None, None, None), (late_of(1.7, 1), late_of(1.8, 1))
# a motion that repeats shows the same steps a whole turn later: that is not late
turn = np.tile(np.array([[3.0, 0.5], [-1.0, 2.0], [-2.0, -2.5]]), (40, 1))
lagr, bandr, _c = proofs._lag(turn + np.random.default_rng(4).normal(0, 0.02, turn.shape), turn)
assert abs(lagr) + bandr < proofs.LATE, (lagr, bandr)
# steps that hardly change tell no lag: whatever a few noisy steps happen to fit, it is never beyond LATE with its band
for seed in range(12):
    even = np.tile(np.array([[4.0, 1.0]]), (96, 1)) + 0.05 * np.sin(np.arange(96.0) / 30.0)[:, None]
    got = proofs._lag(even + np.random.default_rng(seed).normal(0, 0.05, even.shape), even)
    assert got[0] is None or not abs(got[0]) - got[1] > proofs.LATE, (seed, got)
print('the lag ok: one frame late reads %.2f +-%.2f, on time %.3f +-%.3f' % tuple(proofs._lag(np.diff(swing(t - 1.0), axis=0) + noise, st)[:2] + (lag0, band0)))

# three standard errors, and more of them for few readings (_band)
vals = np.array([1.0, 1.2, 0.9, 1.1, 1.05, 0.95, 1.0, 1.1, 0.9, 1.0, 1.05])
se = np.sqrt((len(vals) - 1) / len(vals) * ((vals - vals.mean()) ** 2).sum())
assert abs(proofs._band(vals) / se - 3.96) < 0.01 and abs(proofs._band(vals[:4]) / np.sqrt(3 / 4 * ((vals[:4] - vals[:4].mean()) ** 2).sum()) - 9.22) < 0.01
assert proofs._band(vals[:2]) is None and abs(proofs._band(np.tile(vals, 100)) / np.sqrt((1099 / 1100) * ((np.tile(vals, 100) - vals.mean()) ** 2).sum()) - 3.0) < 0.01
g, e = proofs._size(0.93 * st + noise, st)
assert abs(g - 0.93) < 0.005 and 0 < 3 * e < 0.01, (g, e)
print('three standard errors ok')

# the place. A thing that leaves its path evenly is out of the limit; one that keeps to it is inside; what a picture
# read a little off adds (two steps with opposite signs) is known better than what does not undo itself; a reading that
# takes every step too small is the reader's (size_band), not the thing's
o = np.random.default_rng(5).normal(0, 0.05, (len(st) + 1, 2))
out, keeps, undone = proofs._place(st + noise + np.array([0.3, 0.0]), st), proofs._place(st + noise, st), proofs._place(st + np.diff(o, axis=0), st)
assert out['out'] and not out['inside'] and keeps['inside'] and not keeps['out'], (out, keeps)
assert undone['inside'] and undone['band'] < 0.5 * proofs._place(st + np.random.default_rng(6).normal(0, 0.05 * 2 ** 0.5, st.shape), st)['band'], undone
less = proofs._place(0.97 * st + noise, st, size_band=0.0), proofs._place(0.97 * st + noise, st, size_band=0.05)
assert less[1]['band'] > less[0]['band'] + 1.0 and abs(less[0]['drift'] - less[1]['drift']) < 1e-9, less
assert abs(out['limit'] - proofs.ADDED * np.sqrt(((np.cumsum(st, axis=0) - np.cumsum(st, axis=0).mean(axis=0)) ** 2).sum(axis=1).mean())) < 1e-6
print('the place ok: a drift of 0.3 px a frame is %.1f px off (limit %.1f), none %.2f +-%.2f' % (out['drift'], out['limit'], keeps['drift'], keeps['band']))

# the file against the data (_exact): each of its three findings on either side of the row's own limit
same = proofs._exact(st, st, [list(v) for v in swing(t)], [list(v) for v in swing(t)])
assert same == [], same
assert any('times as far' in x for x in proofs._exact(1.12 * st, st)) and not proofs._exact(1.08 * st, st)
assert any('frames later' in x for x in proofs._exact(np.diff(swing(t - 1.0), axis=0), st)) and not proofs._exact(np.diff(swing(t - 0.3), axis=0), st)
ext = np.sqrt(((swing(t) - swing(t).mean(axis=0)) ** 2).sum(axis=1).mean())
for off, found in ((1.2 * proofs.ADDED * ext, True), (0.8 * proofs.ADDED * ext, False)):
    got = proofs._exact(st, st, [list(v + np.array([off, 0.0])) for v in swing(t)], [list(v) for v in swing(t)])
    assert bool(got) == found and (not found or 'from where the data puts it' in got[0]), (off, got)
# a file that is late in a part of the shot only: on time over the whole of it, a frame late in that part; a file that
# is the data says nothing whatever the stretches; and without `per` the part is not asked (the whole shot only)
part = swing(t).copy()
part[45:76] = swing(t[45:76] - 1.0)
whole_only, by_part = proofs._exact(np.diff(part, axis=0), st), proofs._exact(np.diff(part, axis=0), st, per=24, first=1)
assert not any('frames later' in x for x in whole_only) and any('frames later than the data does in frames' in x for x in by_part), (whole_only, by_part)
assert not proofs._exact(st, st, per=24, first=1) and not proofs._exact(np.diff(swing(t - 0.3), axis=0), st, per=24, first=1)
print('the file against the data ok: %s' % by_part[0])

# a lens the data does not give is the camera's, said once at the camera's row (_lens_alone, from the track's two views);
# the same lens on both sides, or a track without it, says nothing
view = lambda lo, hi: [lo + (hi - lo) * i / 59.0 for i in range(60)]
said = proofs._lens_alone(dict(size=[W, H], camera=dict(file=dict(view=view(0.60, 0.50)), data=dict(view=view(0.60, 0.60)))))
assert said and 'no channel gives it' in said['says'] and abs(said['corner'] - 0.5 * np.hypot(W, H) * 0.2) < 1e-6 and said['frames'] == 59 and 'mm' not in said, said
assert proofs._lens_alone(dict(size=[W, H], camera=dict(file=dict(view=view(0.6, 0.5)), data=dict(view=view(0.6, 0.5))))) is None
assert proofs._lens_alone(dict(size=[W, H], camera=dict(file=dict(far=[]), data=dict(far=[])))) is None
# ... from 0.02 px at a corner of the picture: half a pixel there is said, five thousandths of one are not
half_px = proofs._lens_alone(dict(size=[W, H], camera=dict(file=dict(view=view(0.60, 0.5989)), data=dict(view=view(0.60, 0.60)))))
assert half_px and 0.4 < half_px['corner'] < 0.6 and 'no channel gives it' in half_px['says'], half_px
assert proofs._lens_alone(dict(size=[W, H], camera=dict(file=dict(view=view(0.60, 0.59999)), data=dict(view=view(0.60, 0.60))))) is None
# what neither the file nor the data puts in the picture is not held against the data (_in_picture): a frame counts
# where either of them has the place in the picture, a thing as far out as it reaches
inp = proofs._in_picture(dict(file=[[10.0, 10.0], [-50.0, 10.0], [-50.0, 10.0], None], data=[[10.0, 10.0], [-60.0, 10.0], [5.0, 10.0], None]), [W, H])
assert inp == [True, False, True, False] and proofs._in_picture(dict(file=[[-50.0, 10.0]]), [W, H], [60.0]) == [True], inp
print('the lens and the picture\'s frame ok: %s' % said['says'][:90])

# ---------------------------------------------------------------- the camera's own row (_camera_ruled)
# Three cases, told apart by the contract and the track alone. A channel leads the camera: the file has it as the data
# alone has it (as expected), or otherwise (NOT AS EXPECTED, with its size in the picture). No channel leads it and
# the file moves it: the contract leaves it to its author (said, nothing held), or it does not (no verdict, owed:
# the shot cannot pass). What camera_alone() fails stays failed.
eye = [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0]
ii = np.arange(N, dtype=np.float64)
pan = np.stack([0.25 * ii + 0.001 * ii ** 2, 0.1 * ii], axis=1)        # a move: nothing in it is faster than a move
mid = np.array([W / 2.0, H / 2.0])


def cam_track(file=None, data=None, led=None, no_noise=True, beside=None, regions=None, typ='PERSP'):
    """A track's camera part as `prooftrack.py --exposed` writes it. file, data: what each side has otherwise than a
    camera that stands with a lens of 50 mm: far (N x 2, px), place (N x 3, m), turn (N x 9), mm (N), shift (N x 2)."""
    def side(how):
        how = how or {}
        mm = np.asarray(how.get('mm', np.full(N, 50.0)), np.float64)
        sh = np.asarray(how.get('shift', np.zeros((N, 2))), np.float64)
        return dict(far=[[float(a), float(b)] for a, b in mid + np.asarray(how.get('far', np.zeros((N, 2))))],
                    place=[[float(v) for v in q] for q in np.asarray(how.get('place', np.zeros((N, 3))))],
                    turn=[list(q) for q in how.get('turn', [eye] * N)], view=[36.0 / m for m in mm],
                    optics=[[float(m), float(a), float(b), 6.0] for m, (a, b) in zip(mm, sh)])
    out = dict(shot='S1', frames=list(range(1, N + 1)), size=[W, H], fps=24.0, no_noise=no_noise, camera=dict(file=side(file), data=side(data)),
               camera_type=typ, camera_beside=beside or [], regions=regions or [])
    if led is not None:
        out['camera_led'] = dict(place=led.get('place', []), lens=led.get('lens', []))
    return out


ruled = lambda tr: proofs._camera_ruled(tr, proofs.camera_alone(tr))
keyed = np.linspace(107.72, 136.57, N)
# a channel leads the camera, the file follows it and changes the lens beside it (keys on the lens, no channel): NOT AS EXPECTED, with its size
c = ruled(cam_track(file=dict(far=pan, mm=keyed), data=dict(far=pan, mm=np.full(N, 122.26)), led=dict(place=['cam_pan']),
                    beside=[dict(kind='CAMERA', id='Camera', curves=1, nla=0, paths=['lens'])]))
corner = (1.0 - 107.72 / 122.26) * 0.5 * np.hypot(W, H)      # where the data's lens puts a corner, the file's puts it this far inwards
assert c['ok'] is False and c['verdict'] == 'deviates' and c['led'] and c['led_by'] == ['channel cam_pan'], (c['verdict'], c['says'])
assert 'NOT AS EXPECTED' in c['says'] and '107.72 to 136.57 mm' in c['says'] and 'the data alone holds 122.26 mm' in c['says'] and 'CAMERA Camera: lens' in c['says'], c['says']
assert abs(c['lens']['corner'] - corner) < 1e-6 and abs(c['px'] - corner) < 1e-6 and c['lens']['mm']['file'] == [107.72, 136.57], (c['lens'], corner)
res_c = proofs.camera_result(c, 'S1')
assert res_c['ok'] is False and not res_c['open'] and res_c['verdict'] == 'deviates', res_c
print('the camera, led and moved otherwise ok: %s' % c['says'][:230])
# ... the same lens on a channel, and the file follows it: a right film, whatever the lens does
zoom = np.linspace(50.0, 70.0, N)
c = ruled(cam_track(file=dict(mm=zoom), data=dict(mm=zoom), led=dict(lens=['zoom'])))
assert c['verdict'] == 'moved by the data alone' and c['ok'] is None and c['led'] and 'lens' not in c and proofs.camera_result(c)['ok'] is True, (c['verdict'], c['says'])
# ... a channel leads the lens and the file has another: the channel is named
c = ruled(cam_track(file=dict(mm=np.full(N, 50.0)), data=dict(mm=zoom), led=dict(lens=['zoom'])))
assert c['ok'] is False and c['verdict'] == 'deviates' and 'where the data alone has it at 50 to 70 mm (channel zoom leads the lens)' in c['says'], c['says']
# ... a lens shifted beside the data moves all of the picture alike: counted with the zoom
c = ruled(cam_track(file=dict(far=pan, shift=np.tile([0.01, 0.0], (N, 1))), data=dict(far=pan), led=dict(place=['cam_pan'])))
assert c['ok'] is False and abs(c['lens']['corner'] - 0.01 * W) < 1e-6, c['lens']
# ... its place and its turn, each on either side of its floor (CAM_PLACE m; CAM_FLOOR, as 2 sin(angle / 2))
for off, found in ((2.0 * proofs.CAM_PLACE, True), (0.5 * proofs.CAM_PLACE, False)):
    c = ruled(cam_track(file=dict(far=pan, place=np.tile([off, 0.0, 0.0], (N, 1))), data=dict(far=pan), led=dict(place=['cam_pan'])))
    assert (c['verdict'] == 'deviates') == found and (c['ok'] is False) == found and (not found or 'm from where the data alone has it' in c['says']), (off, c['verdict'], c['says'])
for ang, found in ((2.0 * proofs.CAM_FLOOR, True), (0.5 * proofs.CAM_FLOOR, False)):
    rot = [float(v) for v in np.array([[np.cos(ang), -np.sin(ang), 0.0], [np.sin(ang), np.cos(ang), 0.0], [0.0, 0.0, 1.0]]).ravel()]
    c = ruled(cam_track(file=dict(far=pan, turn=[rot] * N), data=dict(far=pan), led=dict(place=['cam_pan'])))
    assert (c['verdict'] == 'deviates') == found and (not found or 'degrees from how the data alone has it' in c['says']), (ang, c['verdict'], c['says'])
# no channel leads the camera and the file moves it (a move, nothing faster): NO VERDICT, owed, with what moves it
by_hand = [dict(kind='OBJECT', id='Camera', curves=3, nla=0, paths=['location'])]
c = ruled(cam_track(file=dict(far=pan), led=dict(), beside=by_hand))
assert c['ok'] is None and c['verdict'] == 'moved beside the data' and c['owes'] and not c['led'] and 'NO VERDICT' in c['says'] and 'OBJECT Camera: location' in c['says'], c['says']
assert 'no_noise' in c['needs'] and 'channel' in c['needs'] and c['beside'] == by_hand, c['needs']
res_c = proofs.camera_result(c, 'S1')
assert res_c['ok'] is None and res_c['open'], res_c
print('the camera moved beside the data ok: %s' % c['says'][:200])
# ... which the contract may leave to its author: said, nothing held, nothing owed; and so the deviation of a led camera
for nn in ('bound', False):
    c = ruled(cam_track(file=dict(far=pan), led=dict(), beside=by_hand, no_noise=nn))
    assert c['ok'] is None and c['verdict'] == 'the author\'s' and not c.get('owes') and not proofs.camera_result(c)['open'], (nn, c['says'])
    c = ruled(cam_track(file=dict(far=pan, mm=keyed), data=dict(far=pan, mm=np.full(N, 122.26)), led=dict(place=['cam_pan']), no_noise=nn))
    assert c['ok'] is None and c['verdict'] == 'the author\'s' and '107.72 to 136.57 mm' in c['says'], (nn, c['says'])
# ... a camera that stands in the file and in the data has nothing said of it, led or not
c = ruled(cam_track(led=dict()))
assert c['verdict'] == 'moved by the data alone' and not c['led'] and not c.get('owes') and proofs.camera_result(c)['ok'] is True, c
# what camera_alone() fails stays failed, with its own words first (a tremble no channel gives, under no_noise true)
shake = np.random.default_rng(11).normal(0, 0.2, (N, 2))
c = ruled(cam_track(file=dict(far=pan + shake), data=dict(far=pan), led=dict(place=['cam_pan'])))
assert c['ok'] is False and c['verdict'] == 'moved by something else' and c['says'].startswith('THE CAMERA IS MOVED BY SOMETHING THAT IS NOT THE DATA') and ' Also: ' in c['says'], c['says']
# a track made before the tracker wrote what leads the camera: led where the data alone moves it
old_track = cam_track(file=dict(far=pan, mm=keyed), data=dict(far=pan, mm=np.full(N, 122.26)))
c = ruled(old_track)
assert 'camera_led' not in old_track and c['verdict'] == 'deviates' and c['led_by'] == ['the data alone moves it'], (c['verdict'], c.get('led_by'))
# ... beyond the floors of the camera's row only: a camera the data leaves standing, to rounding, is not led (the file pans it: owed)
breath = lambda size: np.cumsum(np.random.default_rng(12).normal(0, 1.0, (N, 2)), axis=0) * size
for size, word in ((0.2 * proofs.CAM_FLOOR * W, 'moved beside the data'), (5.0 * proofs.CAM_FLOOR * W, 'deviates')):
    c = ruled(cam_track(file=dict(far=pan + breath(size)), data=dict(far=breath(size))))
    assert c['verdict'] == word and c['led'] == (word == 'deviates'), (size, c['verdict'], c.get('led_by'))
print('the camera\'s three cases ok')

# the shot under such a camera. One film (the set, the thing, and a camera that pans by hand), three contracts:
# no channel leads the camera and the contract holds it (no_noise true): the thing goes with the data's path and
# the shot has NO VERDICT, the thing and the camera are owed; the contract leaves it to its author: no verdict, the
# thing alone is owed; a channel leads the camera and the file moves it besides: NOT AS EXPECTED. The rows are the
# same rows in all three.
keep_tremble = tremble
tremble = pan
try:
    by_pan, tp = film('pan'), track()
finally:
    tremble = keep_tremble
path4 = lambda p: [[round(float(x), 4), round(float(y), 4)] for x, y in p]
for reg in tp['regions']:                                # the data alone has the camera standing: the camera's move is in `data_cam` and `file` only
    reg['data'] = path4(np.array(reg['data']) - pan)
    if reg.get('surface'):
        reg['surface']['data'] = path4(np.array(reg['surface']['data']) - pan)
    if reg.get('window'):
        reg['window']['data'] = [[round(float(x - a), 3), round(float(y - b), 3), r_] for (x, y, r_), (a, b) in zip(reg['window']['data'], pan)]
tp['camera'] = cam_track(file=dict(far=pan))['camera']
tp.update(camera_type='PERSP', camera_beside=by_hand, camera_led=dict(place=[], lens=[]))
r_held, rows_held = judged(by_pan, tp)
r_auth, rows_auth = judged(by_pan, dict(tp, no_noise='bound'))
r_led, rows_led = judged(by_pan, dict(tp, camera_led=dict(place=['cam_pan'], lens=[])))
assert along(rows_auth['target BALL']) and guarded(r_auth, 'target BALL') and r_auth['camera']['verdict'] == 'the author\'s', (rows_auth['target BALL']['why'], r_auth['says'])
assert r_held['ok'] is None and r_held['open'] and along(rows_held['target BALL']) and r_held['camera']['verdict'] == 'moved beside the data', r_held['says']
assert [o_['what'] for o_ in r_held['owed']] == ['target BALL', 'camera'] and 'no_noise' in r_held['owed'][-1]['needs'] and r_held['says'].startswith('THE CAMERA IS MOVED BESIDE THE DATA'), r_held['owed']
assert r_led['ok'] is False and not r_led['open'] and r_led['camera']['verdict'] == 'deviates' and along(rows_led['target BALL']), r_led['says']
assert [row['verdict'] for row in r_held['rows']] == [row['verdict'] for row in r_auth['rows']] == [row['verdict'] for row in r_led['rows']]
assert abs(r_held['camera']['px'] - float(np.hypot(*pan[-1]))) < 0.01, (r_held['camera']['px'], pan[-1])
assert not any(rows_held[g]['led'] for g in GRID), [(rows_held[g]['led'], rows_held[g]['verdict']) for g in GRID]
print('the shot under a camera moved beside the data ok: no verdict, the thing and the camera owed; its author\'s: no verdict, the thing owed; led: not as expected (%.1f px)' % r_held['camera']['px'])

# ---------------------------------------------------------------- a region predicted from what the picture may not show
# The track says of every region how many of the points it is predicted from lie on a surface that shows itself for
# sure (`sure`); the others lie on one whose material mixes in a see-through shader. Under PARTLY of them: the picture
# is not held to this prediction, right or wrong ("cannot be told", with the share; a named thing is owed). From
# PARTLY up it is held as any region: the twin whose points are all sure still fails when the picture moves wrongly.
# What the file does against the data (exact, no picture) stands in every case.
def paned(points_sure, file_as=None):
    tv = track()
    g = dict(tv['regions'][1], what='target PANE', own=True, things={'PANE': 25}, sure=dict(points=25, sure=points_sure, veiled=['PANE'] if points_sure < 25 else []))
    if file_as is not None:
        g['file'] = path4(file_as(np.array(g['file'])))
    return dict(tv, regions=[g] + tv['regions'][2:])


r, rows = judged(right, paned(2))
pane = rows['target PANE']
assert pane['ok'] is None and pane['veiled'] and 'only 2 of the 25 points' in pane['why'] and '0.08 of the region' in pane['why'] and 'PANE' in pane['why'], (pane['verdict'], pane['why'])
assert r['ok'] is None and [o_['what'] for o_ in r['owed']] == ['target PANE'] and 'surface by surface' in pane['needs'] and 'render passes' in pane['needs'], (r['owed'], pane['needs'])
r, rows = judged(small, paned(2))                        # the picture is not held to it, right or wrong ...
assert rows['target PANE']['ok'] is None and rows['target PANE']['veiled'], (rows['target PANE']['verdict'], rows['target PANE']['why'])
r, rows = judged(small, paned(25))                       # ... and the twin whose points all show themselves fails when it moves wrongly
assert rows['target PANE']['ok'] is False and rows['target PANE']['verdict'].endswith('another size') and not rows['target PANE']['veiled'] and r['ok'] is False, rows['target PANE']['why']
r, rows = judged(right, paned(25))
assert along(rows['target PANE']) and guarded(r, 'target PANE'), (rows['target PANE']['verdict'], rows['target PANE']['why'])
for n_sure, is_veiled in ((12, True), (13, False)):      # PARTLY, on either side
    r, rows = judged(right, paned(n_sure))
    assert rows['target PANE']['veiled'] == is_veiled and (not rows['target PANE']['reads_inside']) == is_veiled and (n_sure < proofs.PARTLY * 25) == is_veiled, (n_sure, rows['target PANE']['verdict'])
    assert ('surface by surface' in rows['target PANE']['needs']) == is_veiled, rows['target PANE']['needs']
r, rows = judged(right, paned(2, file_as=lambda p: p[0] + 1.3 * (p - p[0])))      # the file against the data stands
assert rows['target PANE']['ok'] is False and rows['target PANE']['verdict'] == 'moved by something else' and r['ok'] is False, (rows['target PANE']['verdict'], rows['target PANE']['why'])
print('a region predicted from what may not show ok: %s' % pane['why'][:200])

# ---------------------------------------------------------------- no one motion: the time over the whole shot only
# A region whose points are predicted to move unlike each other by more than TELLS has no one size (above). The one
# shift the reader returns is a mean of them, and its share of the predicted step changes as what is in the box
# changes: within a second of steps that change evenly that reads as a lag. So such a region is asked for its time
# over the whole shot only, and no stretch of it is: a film that is a frame late throughout is still told.
wide_spread = (1 - proofs.TELLS - 0.01, 1 + proofs.TELLS + 0.01)
late1 = film('late1', late=1)
r, rows = judged(late1, track(spread=wide_spread))
assert all(rows[g]['late_by_stretch'] == [] for g in GRID), [(g, rows[g]['late_by_stretch']) for g in GRID]
assert any(rows[g]['verdict'].endswith('another time') and 'the whole shot' in rows[g]['why'] for g in GRID) and r['ok'] is False, [(rows[g]['verdict'], rows[g]['why']) for g in GRID]
assert all(rows[g]['ok'] is None and 'unlike each other' in rows[g]['why'] for g in GRID if not rows[g]['verdict'].endswith('another time')), [(rows[g]['verdict'], rows[g]['why']) for g in GRID]
r, rows = judged(right, track(spread=wide_spread))       # and a right film gives such a region no time to fail on
assert not any(rows[g]['ok'] is False for g in GRID) and all(rows[g]['late_by_stretch'] == [] for g in GRID), [(rows[g]['verdict'], rows[g]['why']) for g in GRID]
half = film('half', late=lambda i: int(i >= N // 2))     # either side of TELLS on one film (late in its second half): stretches are read, or are not
r, rows = judged(half, track())
assert any(rows[g]['late_by_stretch'] for g in GRID), [(g, rows[g]['late_by_stretch']) for g in GRID]
r, rows = judged(half, track(spread=wide_spread))
assert all(rows[g]['late_by_stretch'] == [] for g in GRID) and not any(rows[g]['ok'] is False for g in GRID), [(g, rows[g]['verdict'], rows[g]['late_by_stretch']) for g in GRID]
print('no one motion: the time over the whole shot only ok')

# ---------------------------------------------------------------- frames missing, or shown again (_jumps)
# An even move has the same steps before and after a jump in time: no lag over a stretch tells it. The steps do: one
# step is some frames' worth more than predicted (frames are missing) or less (a frame is shown again), and it is not
# given back. It counts where two regions or more say it of the same frames, and more than half of those that could.
even = np.tile(np.array([[4.0, 1.0]]), (96, 1)) + 0.3 * np.sin(np.arange(96.0) / 30.0)[:, None]


def region_rows(n, at=None, by=0.0, given_back=False, noise=0.05, tells=None, boxes=None):
    out = []
    for q in range(n):
        m = even + np.random.default_rng(40 + q).normal(0, noise, even.shape)
        if at is not None and (tells is None or q in tells):
            m[at] += by * even[at]
            if given_back:
                m[at + 1] -= by * even[at + 1]
        out.append(dict(led=True, veiled=False, gain=1.0, ok=None, _meas=m, _pred=even.copy(), box=boxes[q] if boxes else None))
    return out


hits = proofs._jumps(region_rows(3, at=40, by=3.0), first=1)          # three frames missing between two pictures
assert len(hits) == 1 and (hits[0]['first'], hits[0]['last']) == (41, 42) and len(hits[0]['rows']) == 3 and hits[0]['of'] == 3, hits and (hits[0]['first'], hits[0]['last'], hits[0]['of'])
assert all(abs(f_ - 3.0) < 0.1 and b_ < 0.2 for _r, (_lo, _hi, f_, b_) in hits[0]['rows']), [h_[1] for h_ in hits[0]['rows']]
hits = proofs._jumps(region_rows(3, at=40, by=-1.0), first=1)         # one picture shown again
assert len(hits) == 1 and all(abs(f_ + 1.0) < 0.1 for _r, (_lo, _hi, f_, b_) in hits[0]['rows']), hits
assert proofs._jumps(region_rows(3), first=1) == []                   # a right film
assert proofs._jumps(region_rows(3, at=40, by=3.0, given_back=True), first=1) == []       # a picture read off: the next step gives it back
assert proofs._jumps(region_rows(3, at=40, by=3.0, tells=(0,)), first=1) == []            # one region alone
assert len(proofs._jumps(region_rows(3, at=40, by=3.0, tells=(0, 1)), first=1)) == 1      # two of three
assert proofs._jumps(region_rows(5, at=40, by=3.0, tells=(0, 1)), first=1) == []          # two of five that could tell it
assert proofs._jumps(region_rows(3, at=40, by=0.4), first=1) == []                        # under LATE: not a jump
side_by_side = [[0.0, 0.0, 100.0, 100.0], [100.0, 0.0, 200.0, 100.0], [200.0, 0.0, 300.0, 100.0]]
within = [[0.0, 0.0, 100.0, 100.0], [20.0, 20.0, 80.0, 80.0], [200.0, 0.0, 300.0, 100.0]]
assert len(proofs._jumps(region_rows(3, at=40, by=3.0, boxes=side_by_side), first=1)) == 1                # three parts of the picture
hits = proofs._jumps(region_rows(3, at=40, by=3.0, tells=(0, 1), boxes=within), first=1)                  # a box and one inside it are one part: one witness
assert hits == [], [(h_['first'], h_['last'], h_['apart'], h_['of']) for h_ in hits]
hits = proofs._jumps(region_rows(3, at=40, by=3.0, boxes=within), first=1)                                # ... and with the third, two
assert len(hits) == 1 and hits[0]['apart'] == 2 and hits[0]['of'] == 2 and len(hits[0]['rows']) == 3, [(h_['first'], h_['last'], h_['apart'], h_['of']) for h_ in hits]
bend = np.stack([4.0 * np.cos(np.arange(96.0) / 12.0), 4.0 * np.sin(np.arange(96.0) / 12.0)], axis=1)      # a path that bends: the step ends on it further on
curved = []
for q in range(3):
    m_ = bend + np.random.default_rng(60 + q).normal(0, 0.05, bend.shape)
    m_[40] = bend[40] + bend[41] + bend[42]                # two frames missing
    curved.append(dict(led=True, veiled=False, gain=1.0, ok=None, _meas=m_, _pred=bend.copy()))
hits = proofs._jumps(curved, first=1)
assert len(hits) == 1 and all(abs(f_ - 2.0) < 0.15 for _r, (_lo, _hi, f_, b_) in hits[0]['rows']), [h_['rows'] and [x[1] for x in h_['rows']] for h_ in hits]
# it is the picture's own step against all that is predicted of it (`_read`, `_full`), not the picture less the camera's own move against the
# data alone (`_meas`, `_pred`): a camera of the file that adds a step to both leaves a right film right, and hides no picture shown again
with_cam = region_rows(3, at=40, by=-1.0)
for q_, clean in zip(with_cam, region_rows(3)):
    q_['_read'], q_['_full'] = clean['_meas'] + even, clean['_pred'] + even
assert proofs._jumps(with_cam, first=1) == []
with_cam = region_rows(3)
for q_, again in zip(with_cam, region_rows(3, at=40, by=-1.0)):
    q_['_read'], q_['_full'] = again['_meas'], again['_pred']
assert len(proofs._jumps(with_cam, first=1)) == 1
quiet = region_rows(3, at=40, by=3.0)
for q_ in quiet[1:]:
    q_['led'] = False                                    # regions the data does not move tell no time
assert proofs._jumps(quiet, first=1) == []
print('frames missing or shown again ok')


# ---------------------------------------------------------------- a thing's own motion: the camera held still
# A camera that travels (about 14 px a frame) and one thing that goes with it and moves by itself as well (about 7 px
# a frame, a hundred px up and down). What the camera adds is the same in the file and in the data: held to the
# steps in the picture, the thing's own steps a frame late lie inside every limit. The track's `still_cam` has every
# step with the camera held still.
T = np.arange(N, dtype=np.float64)
PAN = np.stack([200.0 * np.sin(T / 10.0), 12.0 * np.cos(T / 8.0)], axis=1)
REST = np.array([240.0, 135.0])
own_at = lambda t, size=1.0: size * np.stack([4.0 * np.sin(t / 5.0 + 1.0), 100.0 * np.sin(2.0 * np.pi * t / N)], axis=1)
stepped = lambda p: [None] + [[round(float(x), 4), round(float(y), 4)] for x, y in np.diff(p, axis=0)]
listed = lambda p: [[float(x), float(y)] for x, y in p]


def own_case(file_own, data_own=None):
    """(_exact() on the steps in the picture, _exact_own() on the thing's own steps) for a file that gives the thing
    `file_own` by itself where the data gives it `data_own`, both under the same camera."""
    data_own = own_at(T) if data_own is None else data_own
    cam = PAN + tremble
    f, d = REST + file_own + cam, REST + data_own + cam
    in_picture = proofs._exact(np.diff(f, axis=0), np.diff(d, axis=0), listed(f), listed(d), 1.0, 3, 24, 1)
    by_itself, moves = proofs._exact_own(np.diff(file_own, axis=0), np.diff(data_own, axis=0), listed(f), listed(d), stepped(data_own), 1.0, 3, 24, 1)
    return in_picture, by_itself, moves


said, own_said, moves = own_case(own_at(T))                # the file as the data: nothing either way
assert said == [] and own_said == [] and moves is True, (said, own_said, moves)
for late_, found in ((1.0, True), (0.6, True), (0.4, False), (-0.6, True), (-0.4, False)):      # LATE, on the thing's own steps
    said, own_said, _ = own_case(own_at(T - late_))
    assert said == [], (late_, said)                       # as a share of the steps in the picture: inside every limit
    assert any('later' in x or 'earlier' in x for x in own_said) == found, (late_, own_said)
    assert not found or any(('later' if late_ > 0 else 'earlier') in x for x in own_said), (late_, own_said)
for size_, found in ((0.86, True), (0.94, False), (1.06, False), (1.14, True)):               # GAIN
    said, own_said, _ = own_case(own_at(T, size_))
    assert not any('times as far' in x for x in said), (size_, said)      # the size of the steps in the picture stays inside GAIN
    assert any('times as far' in x for x in own_said) == found, (size_, own_said)
its = float(np.sqrt(((np.diff(own_at(T), axis=0) - np.diff(own_at(T), axis=0).mean(axis=0)) ** 2).sum(axis=1).mean()))
shake = np.random.default_rng(11).normal(0, 1.0, (N, 2))
shake[1:] -= shake[1:].mean(axis=0)
shake[1:] /= float(np.sqrt((shake[1:] ** 2).sum(axis=1).mean()))
for share, found in ((0.12, True), (0.08, False)):                                              # ADDED, of the thing's own steps
    extra = np.concatenate([np.zeros((1, 2)), np.cumsum(share * its * shake[1:], axis=0)])     # steps the data does not have
    extra -= extra.mean(axis=0)
    said, own_said, _ = own_case(own_at(T) + extra)
    assert not any('adds' in x for x in said), (share, said)
    assert any('the file adds' in x for x in own_said) == found, (share, own_said)
far = own_at(T) - own_at(T).mean(axis=0)
far = float(np.sqrt((far ** 2).sum(axis=1).mean()))        # how far the data moves the thing by its own steps, about its mean place
for share, found in ((0.12, True), (0.08, False)):                                              # ADDED, of how far it goes by itself
    said, own_said, _ = own_case(own_at(T) + np.array([share * far, 0.0]))
    assert said == [], (share, said)
    assert any('by its own steps' in x for x in own_said) == found, (share, own_said)
# a thing the data does not move by itself: no share of nothing is a limit, whatever the file does to it
for file_own, data_own in ((np.zeros((N, 2)), np.zeros((N, 2))), (np.zeros((N, 2)) + np.array([1.5, 0.0]), np.zeros((N, 2))), (0.001 * own_at(T - 1.0), 0.001 * own_at(T))):
    said, own_said, moves = own_case(file_own, data_own)
    assert said == [] and own_said == [] and moves is False, (said, own_said, moves)
assert proofs._exact_own(np.zeros((4, 2)), np.zeros((4, 2)))[1] is None                          # too few steps: not known
print('own motion, the numbers ok: LATE, GAIN and ADDED as shares of it')


def earned(late=0.0, size=1.0, slips=0.0, alike_all=0.0, place=False):
    """_own_earned() on steps made here: a picture that shows the camera's part as the data has it and the thing's own
    steps `late` frames late, at `size`, with `slips` px more every frame."""
    cam, o = np.diff(PAN + tremble, axis=0), np.diff(own_at(T), axis=0)
    m = cam + np.diff(own_at(T - late, size), axis=0) + np.array([slips, 0.0])
    return proofs._own_earned(m, cam + o, o, cam + o, alike_all, place, 3), proofs._place(m, cam + o, size_band=alike_all, shown=cam + o)


assert earned()[0][0] is True and earned(place=True)[0][0] is True
for late_, yes in ((0.4, True), (0.6, False), (-0.4, True), (-0.6, False), (1.0, False)):      # its own lag, inside LATE with its band
    got, _ = earned(late=late_)
    assert got[0] is yes and (yes or any('frames late' in x for x in got[2])), (late_, got)
for size_, yes in ((0.94, True), (0.86, False), (1.06, True), (1.14, False)):                 # its own size, inside GAIN with its band
    got, _ = earned(size=size_)
    assert got[0] is yes and (yes or any('size of its own steps' in x for x in got[2])), (size_, got)
for alike_, yes in ((0.02, True), (0.06, False)):          # what the reader may miss of every step alike is that many times more of the own step
    got, _ = earned(alike_all=alike_)
    assert got[0] is yes and got[1]['size_known'] > 1.5 * alike_ and (yes or any('size of its own steps' in x for x in got[2])), (alike_, got)
for slips_, yes in ((0.15, True), (0.3, False)):          # its place, inside ADDED of how far the data moves it by its OWN steps
    got, in_picture = earned(slips=slips_, place=True)
    assert in_picture['inside'], (slips_, in_picture)      # as a share of the path in the picture it lies inside either way
    assert got[0] is yes and got[1]['place']['drift'] == in_picture['drift'] and got[1]['place']['band'] == in_picture['band'], (slips_, got, in_picture)
    assert got[1]['place']['limit'] < 0.5 * in_picture['limit'] and (yes or any('off its path' in x for x in got[2])), (slips_, got)
own_only = np.diff(own_at(T), axis=0)
assert proofs._own_earned(own_only, own_only, own_only) is None          # no camera's part: the readings are the ones that passed


def earned_read(late=0.0, size=1.0, sigma=0.0, part=None):
    """_own_earned() where every step is read with an error of `sigma` px, so that its bands are not nothing; part: the
    camera's steps where they are not the travel of PAN."""
    cam, o = np.diff(PAN + tremble, axis=0) if part is None else part, np.diff(own_at(T), axis=0)
    m = cam + np.diff(own_at(T - late, size), axis=0) + np.random.default_rng(8).normal(0, sigma, o.shape)
    return proofs._own_earned(m, cam + o, o, cam + o, 0.0, False, 3)


# the bands count. A lag that reads inside LATE and not inside it together with its band is not earned; nor is a size
# that reads inside GAIN and not inside it together with three standard errors (with one it would be)
got = earned_read(late=0.42, sigma=0.1)
assert got[0] is False and abs(got[1]['late']) < proofs.LATE <= abs(got[1]['late']) + got[1]['late_known'] and any('frames late' in x for x in got[2]), got
got = earned_read(size=0.91, sigma=0.3)
assert got[0] is False and got[1]['size'] - got[1]['size_known'] <= proofs.GAIN[0] < got[1]['size'] - got[1]['size_known'] / 3.0, got
assert any('size of its own steps' in x for x in got[2]) and earned_read(size=0.915, sigma=0.3)[0] is True, got
# the camera's part is taken out from 0.02 px a step: a part of a quarter of a pixel is, one of a hundredth is not
small_part = lambda amp: np.diff(3.0 * amp * np.stack([np.sin(T / 3.0), np.cos(T / 4.0)], axis=1), axis=0)
got = earned_read(part=small_part(0.3))
assert got is not None and got[0] is True and 0.02 < got[1]['camera_part'] < 0.5, got
assert earned_read(part=small_part(0.01)) is None
print('own motion, a pass is earned on it ok: the lag, the size and the place, each on either side')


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
# one moved thing, a right film, a camera whose travel is twice the thing's own step: it reads inside, on the thing's own motion too
r, rows = judged(ride_right, ride_track(others=[]))
tb = rows['target BALL']
assert guarded(r, 'target BALL') and along(tb) and tb['own_moves'] is True and tb['exact'] == [], (r['ok'], tb['verdict'], tb['why'])
ow = tb['own_read']
assert ow and 5.0 < tb['own_step'] < 10.0 and ow['camera_part'] > 1.5 * tb['own_step'], (tb['own_step'], ow)      # the camera's travel outweighs it
assert abs(ow['late']) + ow['late_known'] < proofs.LATE and proofs.GAIN[0] < ow['size'] - ow['size_known'] and ow['size'] + ow['size_known'] < proofs.GAIN[1], ow
assert ow['place']['inside'] and ow['place']['limit'] < tb['place']['limit'] and ow['camera_part'] > 2.0, (ow['place'], tb['place'])
print('own motion ok: one moved thing on a right film reads inside (its own steps %.3f frames late +-%.3f, size %.3f +-%.3f, %.2f px off its path +-%.2f, limit %.2f)' % (
    ow['late'], ow['late_known'], ow['size'], ow['size_known'], ow['place']['drift'], ow['place']['band'], ow['place']['limit']))
# the data moves other things in the shot too: the row tells the path, not the body
r, rows = judged(ride_right, ride_track(others=['OTHER_A', 'OTHER_B']))
tb = rows['target BALL']
assert r['ok'] is None and r['open'] and tb['ok'] is None and tb['verdict'] == 'cannot be told' and tb['follows_path'] and tb['which_body'] and not tb['reads_inside'], (r['ok'], tb['verdict'], tb['why'])
assert tb['why'].startswith('goes with the data\'s path; which body is not read') and 'OTHER_A' in tb['why'], tb['why']
assert [o['what'] for o in r['owed']] == ['target BALL'] and r['owed'][0]['follows_path'] and 'body by body' in r['owed'][0]['needs'] and 'proof_truth' in r['owed'][0]['needs'], r['owed']
print('which body ok: %s' % tb['why'][:120])

# The same with a camera whose travel is some ten times the thing's own step (about 6 px a frame against half a px): as shares of the steps in
# the picture a frame of the thing's own steps is inside every limit, in the file and in the pictures.
PAN2 = np.stack([80.0 * np.sin(T / 10.0), 40.0 * np.cos(T / 8.0)], axis=1)
REST2 = np.array([240.0, 205.0])
own2 = lambda t: np.stack([3.0 * np.sin(t / 5.0 + 1.0), 1.5 * np.sin(t / 4.0)], axis=1)
track2 = lambda **kw: ride_track(data_own=own2(T), pan=PAN2, rest=REST2, **kw)
late1 = film('ride2_late1', at=REST2 + own2(T - 1.0), pan=PAN2)
# THE FILE gives the thing's own steps a frame late (the frames are the file's)
r_old, rows_old = judged(late1, track2(file_own=own2(T - 1.0), others=[], still=False))      # a track without `still_cam`: as the row was
assert along(rows_old['target BALL']) and rows_old['target BALL']['exact'] == [] and rows_old['target BALL']['own_moves'] is None, (r_old['ok'], rows_old['target BALL']['why'])      # inside every limit, on a wrong file
r, rows = judged(late1, track2(file_own=own2(T - 1.0), others=[]))
tb = rows['target BALL']
assert r['ok'] is False and tb['verdict'] == 'moved by something else' and tb['ok'] is False, (r['ok'], tb['verdict'], tb['why'])
assert any('the camera held still' in x and 'later than the data does' in x for x in tb['exact']), tb['exact']
assert not any(row['ok'] is False for row in r['rows'] if row['what'] != 'target BALL'), [(row['what'], row['verdict']) for row in r['rows']]
r, rows = judged(late1, track2(file_own=own2(T - 1.0), others=['OTHER_A']))      # a failure stands as it is where the data moves other things too
assert r['ok'] is False and rows['target BALL']['verdict'] == 'moved by something else' and not rows['target BALL']['follows_path'], rows['target BALL']['verdict']
print('own motion ok: a frame late in the file under a camera that travels is %s' % tb['exact'][0][:110])
# THE PICTURES show the thing's own steps a frame late and the file is right (one moved thing): as a share of the steps in the picture that
# reads inside every limit; on the thing's own motion it does not. It is never a failure of this row (the failing half is not built).
r_old, rows_old = judged(late1, track2(others=[], still=False))
assert along(rows_old['target BALL']), (r_old['ok'], rows_old['target BALL']['why'])      # a wrong picture inside every limit
r, rows = judged(late1, track2(others=[]))
tb = rows['target BALL']
assert r['ok'] is None and r['open'] and tb['ok'] is None and tb['verdict'] == 'cannot be told' and tb['follows_path'] and tb['exact'] == [], (r['ok'], tb['verdict'], tb['why'])
assert 'its own motion is not told' in tb['why'] and tb['own_read'] and not tb['which_body'] and not tb['reads_inside'] and not tb['own_read']['place']['inside'], tb['why']
assert [o['what'] for o in r['owed']] == ['target BALL'] and 'proof_truth' in r['owed'][0]['needs'] and 'more of its own motion' in r['owed'][0]['needs'], r['owed']
assert not any(row['ok'] is False for row in r['rows']), [(row['what'], row['verdict']) for row in r['rows']]
print('own motion ok: a frame late in the pictures alone read inside without `still_cam`; with it: %s' % tb['why'][-230:])
late3 = film('ride2_late3', at=REST2 + own2(T - 3.0), pan=PAN2)      # three frames late beside it
r_old, rows_old = judged(late3, track2(others=[], still=False))
r, rows = judged(late3, track2(others=[]))
assert r['ok'] is None and r_old['ok'] is None and rows['target BALL']['ok'] is None and not any(row['ok'] is False for row in r['rows']), (r['ok'], r_old['ok'], rows['target BALL']['why'])
print('own motion ok: three frames late in the pictures alone: %s (without `still_cam`: %s)' % (rows['target BALL']['verdict'], rows_old['target BALL']['verdict']))
# what that costs: the right twin of this film. The thing moves 2.4 px about its place by itself, so ADDED of that is a quarter of a pixel, and a
# place read by summing steps is not known that well: it does not read inside, and nothing is done to win that back.
right2 = film('ride2_right', at=REST2 + own2(T), pan=PAN2)
r_old, rows_old = judged(right2, track2(others=[], still=False))
r, rows = judged(right2, track2(others=[]))
tb = rows['target BALL']
assert along(rows_old['target BALL']) and r['ok'] is None and tb['verdict'] == 'cannot be told' and tb['follows_path'] and not tb['reads_inside'] and 'its own motion is not told' in tb['why'], (
    r_old['ok'], r['ok'], tb['why'])
assert not tb['own_read']['place']['inside'] and tb['own_read']['place']['limit'] < 0.5 and not any(row['ok'] is False for row in r['rows']), tb['own_read']
print('own motion ok: the right twin under that camera does not read inside: %s' % tb['why'][-150:])
# a thing the data does not move by itself, under the same camera: the picture goes with the camera's travel, the thing is not told
ride_still = film('ride2_still', at=np.tile(REST2, (N, 1)), pan=PAN2)
still2 = lambda **kw: ride_track(data_own=np.zeros((N, 2)), pan=PAN2, rest=REST2, **kw)
for file_own in (None, np.zeros((N, 2)) + np.array([1.5, 0.0])):       # the file as the data; the file puts it 1.5 px aside (under ADDED of the path in the picture)
    r, rows = judged(ride_still, still2(file_own=file_own, others=[]))
    tb = rows['target BALL']
    assert r['ok'] is None and tb['ok'] is None and tb['verdict'] == 'cannot be told' and tb['own_moves'] is False and tb['follows_path'], (r['ok'], tb['verdict'], tb['why'])
    assert tb['why'].startswith('the data does not move it by itself') and tb['exact'] == [] and 'proof_truth' in tb['needs'], (tb['why'], tb['exact'], tb['needs'])
    assert not any(row['ok'] is False for row in r['rows']), [(row['what'], row['verdict']) for row in r['rows']]
r_old, rows_old = judged(ride_still, still2(others=[], still=False))
assert along(rows_old['target BALL']), (r_old['ok'], rows_old['target BALL']['why'])              # without `still_cam` the row read inside on the camera's travel alone
print('no motion of its own ok: %s' % tb['why'][:120])
print('proof_picture_exposed ok (its second part: proof_picture_exposed2.py)')
