# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The render against the data (kit/truth.py, drivers/truthrun.py, config `proof_truth`): what the passes' reader
says of made-up passes, what the record holds a shot to, how it goes with the picture's row, and that nothing of it
is there with the key off. numpy only: no Blender, no GPU, no ffmpeg.

    python proof_truth.py TREE        exit 0 = pass

The passes are made here as kit/truth.py load() gives them: four objects in a 640 x 360 picture; the data moves A
on a wide path, lets B stand and moves C, which is never in the picture; D is named by the contract and moved by
nothing.

  link A        a right file: A and B faithful, C too occluded to tell. A put 2 px off: deviates by 2 px. A moved at
                0.8 of the data's size inside the tolerance: deviates, by its motion. A thing before B that stands
                elsewhere in the two states moves the middle of what is seen of B: B stays faithful (its own box)
  the self-test the data read late on a few frames must come out as deviating, and what it leaves in place must not
  one lag       the lag the proof allows is ONE for a row: a film late by a constant part of a frame is the data's;
                frames (or pictures) on the data's path only at a lag of their own, three, two or one of them, a slow
                drift across the allowance, are not: the file's row deviates, the pictures' row earns no pass
  every picture a pictures' row with one picture that shows the thing away, or does not show it, by a reading that
                confirms itself earns no pass (over a tenth of the pictures fail the row, as before); pictures that
                say neither raise no alarm, and earn no pass either: a pass is earned by EVERY picture read (found,
                by the first look, within B_TOL of the state's path at the row's one lag); the camera's row the same
  a picture     where the file's shutter is open the maker renders the plain picture of the state late as well, and
  that does     the reader reads it like a delivered one: a picture in which that reading is not nearer the late
  not tell      place than the place on time does not tell where along its path the thing is. A row with one such
                picture has no verdict; the record passes the shot only with a row from outside that binds every
                such picture to the render of this file (passed, and holding each of them); absent, failed or
                short of one picture it is NO VERDICT, never a pass and never a fail
  the pictures  moving(): a right film passes with its bands; 0.7 of the size fails; every picture one frame late
                fails; one picture of another moment is "cannot be told", two fail; a motion under two pixels is
                "not told"; a thing that starts and stops is not read as half a frame late; find() gives a shift back
                and says when the best place is the last one it looked at
  the record    as expected only when earned: no self-test, part of the shot, a named thing untold or a thing the
                pictures do not show right take the pass away; "report" judges nothing
  with the      a named thing the picture's row could not judge is settled only by a faithful AND shown row; a row
  picture's row with a verdict is never changed; both forms of the row (as it is, and as exposed with `owed`)
  the bytes     a record of another shot file, of other data or of other pictures is not used
  the driver    started as it is (`truthrun.py RUN`, nothing else named) on a made run, with stand-ins for Blender
                and ffmpeg: it makes the passes itself, reads the delivered pictures with more than one process
                and leaves the shot's record; a program of the kit is one module however often it is asked for
  keys off      proofrun.plan() writes the list it wrote: no `truth` in it, no folder shown
Nothing here is about any film."""
import json
import sys
import tempfile
from pathlib import Path

import numpy as np

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401  (the modules in the group folders of the install are found from here on)
import proofrun  # noqa: E402
import truthrun  # noqa: E402

sys.path.insert(0, str(tree / 'kit'))
import truth  # noqa: E402

F, K, K0 = 48, 3, 1
NAMES = ['A', 'B', 'C', 'D']
SEEN = dict(A=400.0, B=900.0, C=0.0, D=300.0)
SUBS = np.array([-0.25, 0.0, 0.25])
BOX = np.array([(sx, sy) for sx in (-12, 12) for sy in (-8, 8) for _ in (0, 1)], np.float64)


def place(name, t, amp=1.0):
    t = np.asarray(t, np.float64)
    if name == 'A':
        return np.stack([320 + amp * 60 * np.cos(0.2 * t), 180 + amp * 40 * np.sin(0.2 * t)], axis=-1)
    at = dict(B=(100.0, 100.0), C=(500.0, 300.0), D=(50.0, 300.0))[name]
    return np.broadcast_to(np.array(at), t.shape + (2,)).copy()


def state(off=(0.0, 0.0), late=0.0, amp=1.0, size=1.0):
    """The arrays of one state: A read `late` frames late, put `off` px away, on a path `amp` times as wide, moving
    at `size` times the size about the path's middle."""
    f = np.arange(1, F + 1, dtype=np.float64)
    out = dict(n=np.zeros((F, 4)), cx=np.zeros((F, 4)), cy=np.zeros((F, 4)), an=np.zeros((F, K, 4, 5)), corner=np.zeros((F, 4, 8, 2)))
    for i, name in enumerate(NAMES):
        at = lambda t: (place(name, t + late, amp) - place(name, 0 * t, 0.0)) * (size if name == 'A' else 1.0) + place(name, 0 * t, 0.0) + \
                       (np.array(off) if name == 'A' else 0.0)
        p = at(f)
        out['n'][:, i] = SEEN[name]
        out['cx'][:, i], out['cy'][:, i] = p[:, 0], p[:, 1]
        for k in range(K):
            q = at(f + SUBS[k])
            out['an'][:, k, i, 0:2] = q
            out['an'][:, k, i, 2:4] = q
            out['an'][:, k, i, 4] = 5.0
        out['corner'][:, i] = p[:, None, :] + BOX[None]
    return out


def passes(film=None, teeth=True, parts=None):
    film, data = film or state(), state()
    meta = dict(members=dict(a=['A'], b=['B'], c=['C']), bodies=['a', 'b', 'c'], parts=parts or dict(NAMED_a=['A'], NAMED_free=['D']),
                groups=dict(A='a', B='b', C='c'), wide=[], size=[640, 360], data=dict(camera_led=False), camera=dict(type='PERSP'), notes=[],
                seconds=1.0, blend='shot.blend', shot='S1', file='shot.blend', threads=10, writers=[], writers_n=0)
    G = dict(meta=meta, metas=[meta], names=list(NAMES), tnames=list(NAMES), subs=SUBS, k0=K0, frames=np.arange(1, F + 1))
    for st, a in (('film', film), ('data', data)):
        G.update({st + '_n': a['n'], st + '_cx': a['cx'], st + '_cy': a['cy'], st + '_cov': a['n'].copy(), st + '_ccx': a['cx'], st + '_ccy': a['cy'],
                  st + '_an': a['an'], st + '_corner': a['corner']})
    G['film_solo'] = film['n'].copy()
    if teeth:                                              # the data read one frame late, on every eighth frame
        late, on = state(late=1.0), np.arange(F) % 8 == 3
        for key, a in (('n', late['n']), ('cx', late['cx']), ('cy', late['cy']), ('cov', late['n']), ('ccx', late['cx']), ('ccy', late['cy']),
                       ('an', late['an']), ('corner', late['corner'])):
            G['teeth_' + key] = np.where(on.reshape((F,) + (1,) * (a.ndim - 1)), a, np.nan)
    return G


norm2 = lambda v: np.sqrt((np.asarray(v, np.float64) ** 2).sum(axis=-1))


def result(G):
    with tempfile.TemporaryDirectory() as tmp:
        return truth.run(tmp, None, None, truth.TOL, 'made up', None, G=G, write=False)


def rows_of(res):
    return {r['body']: r for r in res['link_a']['bodies']}


# ---------------------------------------------------------------- the limits, by their numbers
LIMITS = dict(TOL=0.5, SAME=0.9, GAIN=(0.9, 1.1), LATE=0.5, FLOOR=0.02, MIN_PX=12.0, B_MIN_PX=30, B_SEARCH=12, B_ALIKE=0.5, B_TOL=1.0, B_GAIN=0.05,
              REACH=2.0, TELLS=0.1, HID=0.02)
for name, value in LIMITS.items():
    assert getattr(truth, name) == value, (name, getattr(truth, name), value)
import proofs  # noqa: E402
assert (truth.SAME, truth.GAIN, truth.LATE) == (proofs.SAME, proofs.GAIN, proofs.LATE)      # "the data's motion" is the proof's own
print('limits: %d numbers are the stated ones, and the three of the proof are the proof\'s' % len(LIMITS))

# the motion of a thing from frame to frame against the data's: every limit from both sides, by numbers written here
tt = np.arange(60.0)
base = np.stack([30 * np.cos(0.2 * tt), 20 * np.sin(0.2 * tt)], axis=1)
assert truth.motion(base, base)['ok'] is True
for gain, word in ((0.91, True), (0.89, False), (1.09, True), (1.11, False)):
    m = truth.motion(gain * base, base)
    assert m['ok'] is word and abs(m['size'] - gain) < 1e-9, (gain, m)
for c, word, lo, hi in ((1.0, True, 0.94, 0.96), (1.5, False, 0.88, 0.90)):                    # a motion the data does not have, on top: agreement 0.95 and 0.89
    m = truth.motion(base + c * np.stack([np.cos(1.7 * tt), np.sin(2.3 * tt)], axis=1), base)
    assert m['ok'] is word and lo < m['agreement'] < hi and abs(m['size'] - 1.0) < 0.01, (c, m)
fast = lambda late: np.stack([30 * np.cos(tt - late), 20 * np.sin(tt - late)], axis=1)
m = truth.motion(fast(0.4), fast(0.0))
assert m['ok'] is True and 0.36 < m['lag'] < 0.42, m
m = truth.motion(fast(0.6), fast(0.0))
assert m['ok'] is False and 'late' in m['why'] and 0.58 < m['lag'] < 0.64, m
m = truth.motion(fast(-0.6), fast(0.0))
assert m['ok'] is False and 'early' in m['why'], m
still = np.zeros((60, 2))
wob = lambda a: a * np.stack([np.cos(1.3 * tt), np.sin(1.3 * tt)], axis=1)
assert truth.motion(wob(0.016), still)['ok'] is True and truth.motion(wob(0.024), still)['ok'] is False      # 0.019 and 0.029 px a frame against data at rest
assert truth.motion(wob(0.016), wob(0.016))['moves'] is False and truth.motion(wob(0.024), wob(0.024))['moves'] is True
assert truth.motion(base[:6], base[:6])['moves'] is None    # five steps are too few to say
print('limits: the size, the agreement, the lag and the floor of a motion each hold from both sides')

# ---------------------------------------------------------------- link A and the self-test
res = result(passes())
a = rows_of(res)
assert a['a']['verdict'] == 'faithful' and a['a']['n'] < 1e-6 and a['a']['told'] == F, a['a']
assert a['b']['verdict'] == 'faithful', a['b']
assert a['c']['verdict'] == 'too occluded to tell' and a['c']['ok'] is None, a['c']
t = res['selftest']
assert t['ok'] is True and t['moved'] == 1 and t['caught'] == 1 and t['still'] >= 1 and t['still_called_deviating'] == 0, t
assert 5.0 < t['most_px'] < 6.5, t                          # a frame late on this path, half a frame of it allowed: half a frame's way (at most 6 px), known without a render
print('link A: a right file is faithful; the self-test shows its teeth (%.1f px)' % t['most_px'])
G = passes()                                               # a self-test in which a thing the late data leaves in place comes out as deviating: failed
for key in ('teeth_ccx', 'teeth_cx'):
    G[key] = G[key].copy()
    G[key][:, 1] += 0.7
res_blunt = result(G)
assert res_blunt['selftest']['ok'] is False and res_blunt['selftest']['still_called_deviating'] == 1, res_blunt['selftest']


def blunt(box_px, seen_px):
    """The self-test's state with B's own box `box_px` off and the middle of what is seen of it `seen_px` off."""
    G = passes()
    for key in ('teeth_ccx', 'teeth_cx'):
        G[key] = G[key].copy()
        G[key][:, 1] += seen_px
    G['teeth_corner'] = G['teeth_corner'].copy()
    G['teeth_corner'][:, 1, :, 0] += box_px
    return result(G)['selftest']


# "left in place" is under a tenth of TOL (0.05 px): 0.03 px counts and must not deviate; 0.3 px is neither moved nor left in place
assert blunt(0.03, 0.7)['ok'] is False and blunt(0.03, 0.7)['still_called_deviating'] == 1, blunt(0.03, 0.7)
t = blunt(0.3, 0.8)
assert t['ok'] is True and t['still_called_deviating'] == 0 and t['moved'] == 1 and t['caught'] == 1, t
t = blunt(0.75, 0.0)                                        # 0.75 px is moved (over TOL) and must be caught: two moved, two caught
assert t['ok'] is True and t['moved'] == 2 and t['caught'] == 2, t
G = passes()                                               # read late by 0.04 px only (under a tenth of TOL): nothing moved, nothing shown
for key in ('teeth_an', 'teeth_corner', 'teeth_cx', 'teeth_cy', 'teeth_ccx', 'teeth_ccy'):
    G[key] = np.where(np.isfinite(G[key]), G['data_' + key[6:]], np.nan) + (0.04 if key.endswith(('corner', 'x')) else 0.0)
assert result(G)['selftest']['ok'] is None, result(G)['selftest']

res_off = result(passes(film=state(off=(2.0, 0.0))))
r = rows_of(res_off)['a']
assert r['verdict'] == 'deviates' and 1.99 < r['n'] <= 2.0 and abs(r['strict']['max'] - 2.0) < 1e-6 and r['ok'] is False, r      # beside its path: no lag brings it back
assert rows_of(res_off)['b']['verdict'] == 'faithful'
print('link A: 2 px off -> deviates by %.2f px' % r['n'])

small_film, small_data = state(amp=0.02, size=0.8), state(amp=0.02)      # a path 1.2 px wide, moved at 0.8 of the size: never 0.5 px from the data's place
G = passes(film=small_film, teeth=False)
for key, v in (('n', small_data['n']), ('cx', small_data['cx']), ('cy', small_data['cy']), ('cov', small_data['n']), ('ccx', small_data['cx']),
               ('ccy', small_data['cy']), ('an', small_data['an']), ('corner', small_data['corner'])):
    G['data_' + key] = v
r = rows_of(result(G))['a']
assert r['verdict'] == 'deviates' and r['ok'] is False and r['corner']['max'] < truth.TOL and 'size' in r['why'], r
print('link A: 0.8 of the data\'s size inside the tolerance -> deviates (%s)' % r['why'][-60:])

G = passes()                                               # a thing before B: 1.5 % of it hidden, on one side in the file, on the other with the data alone
G['film_n'][:, 1] = G['film_cov'][:, 1] = 900.0 * 0.985
G['data_n'][:, 1] = G['data_cov'][:, 1] = 900.0 * 0.985
G['film_ccx'] = G['film_ccx'].copy()
G['film_ccx'][:, 1] += 0.7                                  # the middle of what is seen moves by more than the tolerance
G['film_cx'] = G['film_ccx']
r = rows_of(result(G))['b']
assert r['verdict'] == 'faithful' and r['ok'] is True and r['hidden_frames'] == F, r
print('link A: a thing before a body that stands elsewhere in the two states does not make the body deviate')

# the limits, each held from both sides (TOL; GAIN; HID and the room a hidden share gives the seen middle)
for off_px, word in ((0.45, 'faithful'), (0.55, 'deviates')):
    r = rows_of(result(passes(film=state(off=(off_px, 0.0)))))['a']
    assert r['verdict'] == word, (off_px, r)
for film_px, data_px, word in ((11.0, 11.0, 'too occluded to tell'), (13.0, 13.0, 'faithful'), (11.0, 13.0, 'too occluded to tell'), (13.0, 11.0, 'too occluded to tell')):
    G = passes()                                           # MIN_PX: what is seen of a thing in each state, under which its middle is not read
    for key in ('film_n', 'film_cov', 'data_n', 'data_cov', 'film_solo'):
        G[key] = G[key].copy()
        G[key][:, 0] = film_px if key.startswith('film') else data_px
    assert rows_of(result(G))['a']['verdict'] == word, (film_px, data_px, rows_of(result(G))['a'])
G = passes()                                               # its own box 0.75 px off while the middle of what is seen is the data's: the box decides
G['film_corner'] = G['film_corner'].copy()
G['film_corner'][:, 0, :, 0] += 0.75
r = rows_of(result(G))['a']
assert r['verdict'] == 'deviates' and 0.74 < r['n'] <= 0.75 + 1e-9 and 'box' in r['why'], r
G = passes(film=state(amp=0.02), teeth=False)              # the box in place at every frame and moving at 0.8 of the size, the seen middle as the data: the box's motion decides
d2 = state(amp=0.02)
for key, v in (('n', d2['n']), ('cx', d2['cx']), ('cy', d2['cy']), ('cov', d2['n']), ('ccx', d2['cx']), ('ccy', d2['cy']), ('an', d2['an']), ('corner', d2['corner'])):
    G['data_' + key] = v
G['film_an'] = state(amp=0.02, size=0.8)['an']
r = rows_of(result(G))['a']
assert r['verdict'] == 'deviates' and 'its own box lies within' in r['why'] and '0.800' in r['why'], r


def small(size):
    G = passes(film=state(amp=0.02, size=size), teeth=False)
    d = state(amp=0.02)
    for key, v in (('n', d['n']), ('cx', d['cx']), ('cy', d['cy']), ('cov', d['n']), ('ccx', d['cx']), ('ccy', d['cy']), ('an', d['an']), ('corner', d['corner'])):
        G['data_' + key] = v
    return rows_of(result(G))['a']


assert small(0.92)['verdict'] == 'faithful' and small(1.08)['verdict'] == 'faithful', small(0.92)      # inside GAIN
assert small(0.88)['verdict'] == 'deviates' and small(1.12)['verdict'] == 'deviates', small(0.88)      # outside it, and never TOL from the data's place


def seen_off(share, px):
    """B with `share` of it hidden in both states and the middle of what is seen of it `px` off in the file."""
    G = passes()
    G['film_n'][:, 1] = G['film_cov'][:, 1] = 900.0 * (1 - share)
    G['data_n'][:, 1] = G['data_cov'][:, 1] = 900.0 * (1 - share)
    G['film_ccx'] = G['film_ccx'].copy()
    G['film_ccx'][:, 1] += px
    G['film_cx'] = G['film_ccx']
    return rows_of(result(G))['b']


# the box is 24 x 16 px (28.84 across): a hidden share s can move the middle of what is seen by up to 2 s 28.84 px
assert seen_off(0.0, 0.7)['verdict'] == 'deviates', seen_off(0.0, 0.7)       # nothing hides it: the middle of what is seen is its place
assert seen_off(0.005, 0.7)['verdict'] == 'deviates', seen_off(0.005, 0.7)   # half a percent hidden: 0.29 px of room, not 0.7
assert seen_off(0.015, 0.7)['verdict'] == 'faithful', seen_off(0.015, 0.7)   # 1.5 percent: 0.87 px of room
assert seen_off(0.015, 1.0)['verdict'] == 'deviates', seen_off(0.015, 1.0)   # and not 1.0
assert seen_off(0.015, 5.0)['verdict'] == 'deviates', seen_off(0.015, 5.0)   # under HID hidden and far outside the room: its place
assert seen_off(0.025, 5.0)['verdict'] == 'faithful', seen_off(0.025, 5.0)   # over HID hidden: the box decides
print('link A: TOL, GAIN and the hidden share each hold from both sides')

# ---------------------------------------------------------------- the lag the proof allows (LATE, half a frame)
# A thing that lies on the data's path within half a frame of the frame's own moment is where the data puts it; the
# place is tested after that lag, and the lag found is a number on the row. Each side of the limit, by numbers.
t40 = np.arange(1, 41, dtype=np.float64)
ring = lambda t: np.stack([200 + 80 * np.cos(0.15 * t), 150 + 80 * np.sin(0.15 * t)], axis=-1)      # 12 px a frame
m1, p1 = truth.neighbours(dict(frames=t40.astype(int), x=ring(t40)), 'x')
ring_path = np.stack([m1, ring(t40), p1], axis=1)[:, :, None, :]
assert np.abs(m1[0] - ring(0.0)).max() < 0.3 and np.abs(p1[-1] - ring(41.0)).max() < 0.3 and np.abs(m1[1:] - ring(t40[:-1])).max() == 0      # the ends: from the three nearest frames
for late, far in ((0.25, 0.0), (0.45, 0.0), (-0.45, 0.0), (0.6, 1.2), (-0.6, 1.2), (1.0, 6.0)):
    near, s40 = truth.nearest(ring(t40 - late)[:, None, :], ring_path, 0.5)      # the film shows the data's state of `late` frames before
    assert np.abs(near[1:-1] - far).max() < 0.05 and near.max() < far + 0.3, (late, near)
    assert np.abs(-s40[1:-1] - np.clip(late, -0.5, 0.5)).max() < 0.01, (late, s40)
near, s40 = truth.nearest(np.broadcast_to(ring(t40[:1]), (40, 2))[:, None, :].copy(), np.broadcast_to(ring(t40[:1]), (40, 3, 1, 2)).copy(), 0.5)
assert near.max() == 0 and np.abs(s40).max() == 0           # a path that does not move: the frame's own moment
for late, word in ((0.25, 'faithful'), (0.4, 'faithful'), (-0.4, 'faithful'), (0.6, 'deviates'), (-0.6, 'deviates')):
    r = rows_of(result(passes(film=state(late=late))))['a']      # state(late): the file shows the data's state of `late` frames after (it is early)
    assert r['verdict'] == word and r['strict']['max'] > 2.0, (late, r)
    if word == 'deviates':                                 # by its place beyond the lag (0.1 of a frame: about a pixel), not only by the lag of its motion
        assert 0.7 < r['corner']['max'] < 1.4 and 'a corner of its own box' in r['why'], (late, r)
    if word == 'faithful':
        assert abs(r['lag'] + late) < 0.02 and r['lag_frames'] == F and r['corner']['max'] < truth.TOL and '%.2f frames %s' % (abs(late), 'early' if late > 0 else 'late') in r['why'], (late, r)
r = rows_of(result(passes()))['a']
assert r['lag'] == 0.0 and r['lag_frames'] == 0, r          # a right file: no lag is found
for turn in (1, -1):                                        # where the passes kept the data's own places half a frame before and after: those are the path
    G = passes(film=state(late=0.4))
    G['data_corner_lo'], G['data_corner_hi'] = state(late=-0.5 * turn)['corner'], state(late=0.5 * turn)['corner']
    G['meta'] = dict(G['meta'], data=dict(camera_led=False, lag=0.5))
    G['metas'] = [G['meta']]
    r = rows_of(result(G))['a']
    assert abs(r['lag'] + 0.4 * turn) < 0.01 and r['corner']['max'] < 0.02 and r['lag_frames'] == F, (turn, r)      # (turned round, the same place lies on the other side)
# The tree's own limit (kit/proofs.py: abs(late) >= LATE is "the data's motion at another time"): the data's path ends there.
# A file that lies on the path only at its end shows another moment; nearer than that it shows the data's.
for turn in (1, -1):
    for late, word in ((0.5, 'deviates'), (0.49, 'faithful'), (0.45, 'faithful')):
        G = passes(film=state(late=late * turn))
        G['data_corner_lo'], G['data_corner_hi'] = state(late=-0.5)['corner'], state(late=0.5)['corner']
        G['meta'] = dict(G['meta'], data=dict(camera_led=False, lag=0.5))
        G['metas'] = [G['meta']]
        r = rows_of(result(G))['a']
        assert r['verdict'] == word and r['strict']['max'] > 2.0 and r['corner']['max'] < 0.05, (turn, late, r)
        if word == 'deviates':
            assert r['ok'] is False and r['lag_limit'] == F and r['n'] > 2.0 and 'only at the end of that path, 0.50 frames %s' % ('early' if turn > 0 else 'late') in r['why'] \
                and 'the proof takes a lag of 0.5 frames or more for another moment' in r['why'], (turn, late, r)
        else:
            assert r['ok'] is not False and r['lag_limit'] == 0 and abs(r['lag'] + late * turn) < 0.01, (turn, late, r)
    r = rows_of(result(passes(film=state(late=0.5 * turn))))['a']      # passes that kept no path: the frames before and after say the same
    assert r['verdict'] == 'deviates' and r['lag_limit'] >= 1 and 'another moment' in r['why'], (turn, r)
rec_end = truth.record(result(passes(film=state(late=0.5))), passes()['meta'], 'S1', shot_frames=F)
assert rec_end['ok'] is False and [x for x in rec_end['rows'] if x['what'] == 'target NAMED_a'][0]['ok'] is False, rec_end['says']
slow_, sd_ = passes(film=state(late=0.5, amp=0.01)), state(amp=0.01)      # a thing that moves a tenth of a pixel a frame, half a frame late: in its place by the tolerance,
for key, v in (('n', sd_['n']), ('cx', sd_['cx']), ('cy', sd_['cy']), ('cov', sd_['n']), ('ccx', sd_['cx']), ('ccy', sd_['cy']), ('an', sd_['an']), ('corner', sd_['corner'])):
    slow_['data_' + key] = v                                # so the limit has nothing to say by its place (its motion is another question)
r = rows_of(result(slow_))['a']
assert r['lag_limit'] == 0 and r['strict']['max'] < truth.TOL, r
print('lag: a file half a frame late or more shows another moment (the proof\'s own limit), 0.49 of a frame late is the data\'s')

# The data's path at the data's own samples (the passes keep them: data_path_s, data_path): straight lines between them, as the
# data has them; the path has its corners there, and ends at its first and last sample.
kn_ = np.array([[-0.5, -0.25, 0.0, 0.25, 0.5], [-0.5, 0.0, 0.5, np.nan, np.nan], [np.nan] * 5])
pp_ = np.full((3, 5, 1, 2), np.nan)
pp_[0, :, 0, 0], pp_[0, :, 0, 1] = [0.0, 10.0, 12.0, 14.0, 30.0], 0.0
pp_[1, :3, 0, 0], pp_[1, :3, 0, 1] = [0.0, 4.0, 6.0], 1.0
ss_ = np.array([-0.5, -0.375, -0.25, 0.1, 0.5, 0.7, -0.9])
got = truth.at(pp_, np.tile(ss_, (3, 1)), kn_)
assert got.shape == (3, 7, 1, 2) and np.allclose(got[0, :, 0, 0], [0, 5, 10, 12.8, 30, 30, 0]) and np.allclose(got[0, :, 0, 1], 0.0), got[0]
assert np.allclose(got[1, :, 0, 0], [0, 1, 2, 4.4, 6, 6, 0]) and np.allclose(got[1, :, 0, 1], 1.0) and np.isnan(got[2]).all(), got[1]      # fewer samples at a frame; none
got = truth.at(pp_, np.array([0.1, 0.1, 0.1]), kn_)
assert got.shape == (3, 1, 2) and np.allclose(got[:2, 0, 0], [12.8, 4.4]), got
near, s_ = truth.nearest(np.array([[[10.0, 0.0]], [[5.0, 1.0]], [[1.0, 1.0]]]), pp_, 0.5, kn_)
assert np.allclose(near[:2], 0.0, atol=1e-3) and np.allclose(s_[:2], [-0.25, 0.25], atol=1e-3) and np.isnan(near[2]) and s_[2] == 0, (near, s_)
near, s_ = truth.nearest(np.array([[[40.0, 0.0]], [[-3.0, 1.0]], [[1.0, 1.0]]]), pp_, 0.5, kn_)       # beyond the last sample and before the first: the path's ends
assert np.allclose(near[:2], [10.0, 3.0]) and np.allclose(s_[:2], [0.5, -0.5]), (near, s_)


def bounce(t):
    """A path with a corner every second frame, a quarter of a frame before the frame's moment; straight between the corners."""
    t = np.asarray(t, np.float64)
    return np.stack([100.0 + 9.0 * t, 180.0 + 24.0 * np.abs(((0.5 * t + 0.125) % 2.0) - 1.0)], axis=-1)


def on_path(path, late=0.0, knots=None, ends=False, off=None, off_film=None):
    """The passes of a file that shows A on `path`, `late` frames late. knots: the passes kept the data's path at these
    moments about every frame (the data's own samples); ends: they kept its two ends only. off(t): how the middle of
    what is seen of A lies from the middle of its box (a thing that turns); off_film: the same in the file's state
    (default: as the data's)."""
    G = passes()
    f = np.arange(1, F + 1, dtype=np.float64)
    on = np.arange(F) % 8 == 3
    for key in list(G):
        if isinstance(G[key], np.ndarray) and key.split('_')[0] in ('film', 'data', 'teeth'):
            G[key] = G[key].copy()
    for st, dt in (('film', -late), ('data', 0.0), ('teeth', 1.0)):
        keep = on if st == 'teeth' else np.ones(F, bool)
        p = np.where(keep[:, None], path(f + dt), np.nan)
        o_ = (off_film if st == 'film' and off_film is not None else off)
        q_ = p if o_ is None else p + o_(f + dt)
        for kx, ky in (('cx', 'cy'), ('ccx', 'ccy')):
            G[st + '_' + kx][:, 0], G[st + '_' + ky][:, 0] = q_[:, 0], q_[:, 1]
        G[st + '_corner'][:, 0] = p[:, None, :] + BOX
        for k in range(K):
            q = np.where(keep[:, None], path(f + dt + SUBS[k]), np.nan)
            G[st + '_an'][:, k, 0, 0:2], G[st + '_an'][:, k, 0, 2:4] = q, q
    if knots is not None:
        kn = np.asarray(knots, np.float64)
        G['data_path_s'] = np.tile(kn, (F, 1))
        pts = np.repeat(G['data_corner'][:, None], len(kn), axis=1)      # frames, samples, objects, 8, 2: what stands still stands
        pts[:, :, 0] = path(f[:, None] + kn[None])[:, :, None, :] + BOX
        G['data_path'], G['data_path_whole'] = pts, pts.copy()
    if ends:
        for key, dt in (('lo', -0.5), ('hi', 0.5)):
            G['data_corner_' + key] = G['data_corner'].copy()
            G['data_corner_' + key][:, 0] = path(f + dt)[:, None, :] + BOX
    G['meta'] = dict(G['meta'], data=dict(camera_led=False, lag=0.5))
    G['metas'] = [G['meta']]
    return G


QUARTERS = (-0.5, -0.25, 0.0, 0.25, 0.5)
r = rows_of(result(on_path(bounce, knots=QUARTERS)))['a']
assert r['verdict'] == 'faithful' and r['lag'] == 0.0 and r['corner']['max'] == 0.0, r
for late in (0.25, -0.25, 0.4, -0.4):                       # a right file a quarter of a frame late: on the data's path, corners and all
    r = rows_of(result(on_path(bounce, late=late, knots=QUARTERS)))['a']
    assert r['verdict'] == 'faithful' and abs(r['lag'] - late) < 0.01 and r['corner']['max'] < 0.01 and r['strict']['max'] > 2.0 and r['lag_limit'] == 0, (late, r)
    assert r['motion']['ok'] is True and r['motion_box']['ok'] is True, (late, r)
r = rows_of(result(on_path(bounce, late=0.25, ends=True)))['a']      # the two ends alone: a curve through them cuts the corner (passes made before the samples were kept)
assert r['verdict'] == 'deviates' and 1.5 < r['corner']['max'] < 3.0, r
r = rows_of(result(on_path(bounce, late=0.25)))['a']       # and the frames before and after alone
assert r['verdict'] == 'deviates', r
for late in (0.5, -0.5):                                    # the limit is the same on the samples: the last of them is the end of the path
    r = rows_of(result(on_path(bounce, late=late, knots=QUARTERS)))['a']
    assert r['verdict'] == 'deviates' and r['lag_limit'] == F and 'another moment' in r['why'], (late, r)
tremble = lambda t: np.stack([200.0 + 0.3 * np.cos(1.5 * np.asarray(t, np.float64)), 150.0 + 0.3 * np.sin(1.5 * np.asarray(t, np.float64))], axis=-1)
for late, word in ((0.5, 'deviates'), (-0.5, 'deviates'), (0.4, 'faithful'), (-0.4, 'faithful')):
    # a thing that never leaves the tolerance of its place (0.3 px about it, four frames a round): the limit is not its place's to
    # hold. Its motion is held at the lag found only inside the limit; at the limit it is held at the frame's own moment
    r = rows_of(result(on_path(tremble, late=late, knots=QUARTERS)))['a']
    assert r['verdict'] == word and r['strict']['max'] < truth.TOL and r['lag_limit'] == 0 and abs(r['lag'] - late) < 0.01, (late, r)
    assert (r['ok'] is False and r['motion']['ok'] is False and 'but its motion is not the data\'s' in r['why']) if word == 'deviates' else (r['ok'] is True and r['motion']['ok'] is True), (late, r)
G = on_path(bounce, late=0.25, knots=QUARTERS)             # the passes keep two paths, and either holds a right file: the thing late before the frame's own camera,
del G['data_path_whole']
r = rows_of(result(G))['a']
assert r['verdict'] == 'faithful' and abs(r['lag'] - 0.25) < 0.01 and r['corner']['max'] < 0.01, r
G = on_path(bounce, late=0.25, knots=QUARTERS)             # or the whole state late, each point through the camera of its own moment
G['data_path'] = np.repeat(G['data_corner'][:, None], len(QUARTERS), axis=1)      # (before the frame's own camera it stands here: on that path nothing is late)
r = rows_of(result(G))['a']
assert r['verdict'] == 'faithful' and abs(r['lag'] - 0.25) < 0.01 and r['corner']['max'] < 0.01, r
G['data_path_whole'] = G['data_path']                      # (neither holds it: a quarter of a frame from its place)
assert rows_of(result(G))['a']['verdict'] == 'deviates'
r = rows_of(result(on_path(bounce, late=0.25, knots=(-0.5, 0.0, 0.5))))['a']      # samples that do not hold the corner: the file is not on the path they make
assert r['verdict'] == 'deviates', r
# A thing that turns: the middle of what is seen of it moves against its own box. A right file a quarter of a frame late shows the
# side the data shows a quarter of a frame earlier; the data's own renders of the neighbouring frames say how far that is.
turns = lambda t: 10.0 * np.stack([np.cos(0.3 * np.asarray(t, np.float64)), np.sin(0.3 * np.asarray(t, np.float64))], axis=-1)
shifted = lambda t: turns(t) + np.array([0.75, 0.0])
for late in (0.25, -0.25, 0.4):
    r = rows_of(result(on_path(bounce, late=late, knots=QUARTERS, off=turns)))['a']
    assert r['verdict'] == 'faithful' and abs(r['lag'] - late) < 0.01 and r['moment']['max'] < 0.1 and r['motion']['ok'] is True, (late, r)      # (a curve through three frames: to the third order)
    assert r['motion']['left'] < 0.05 and r['motion_box']['left'] < 1e-6, (late, r['motion'], r['motion_box'])      # its seen motion is held with the turn, its box's without: nothing is left of either
G = on_path(bounce, late=0.25, knots=QUARTERS, off=turns)
s_ = truth.body_series(G, ['A'], truth.LATE)
assert np.abs(norm2(s_['gt'] - (s_['dm'] + truth.lag_shift(s_)))[2:-2] - 0.75).max() < 0.02      # moved with its box alone the data's seen middle lies 0.75 px off: more than TOL
assert norm2(truth.turn_shift(s_))[2:-2].min() > 0.7 and norm2(truth.turn_shift(s_, None, np.arange(F) % 5 > 0)).max() > 0.7 \
    and (norm2(truth.turn_shift(s_, None, np.arange(F) % 5 > 0))[[4, 5, 6, 9, 10, 11]] == 0).all()        # not where it, or a neighbour, is not clear of what hides it
r = rows_of(result(on_path(bounce, late=0.25, knots=QUARTERS, off=turns, off_film=shifted)))['a']      # its seen middle 0.75 px beside where the data shows it, at the lag too
assert r['verdict'] == 'deviates' and 0.7 < r['n'] < 0.8 and 'its shape or what shows of it differs' in r['why'], r
r = rows_of(result(on_path(bounce, off=turns, off_film=shifted, knots=QUARTERS)))['a']
assert r['verdict'] == 'deviates' and abs(r['n'] - 0.75) < 1e-6, r
G = on_path(bounce, late=0.25, knots=QUARTERS, off=turns)   # a thing the picture's edge cuts shows less of itself, not another side: no turn is read there
reach_ = np.nanmax(G['data_corner'][:, 0, :, 0], axis=1)   # how far right the thing's own box reaches at every frame
G['meta'] = dict(G['meta'], size=[float(np.sort(reach_)[F // 2]), G['meta']['size'][1]])      # a picture that ends where half the frames have the box reach past it
G['metas'] = [G['meta']]
s_ = truth.body_series(G, ['A'], truth.LATE)
cut_ = ~s_['inside']
whole_ = ~cut_
whole_[:2] = whole_[-2:] = False
assert cut_.sum() >= F // 2 and whole_.sum() >= 3 and (norm2(truth.turn_shift(s_))[cut_] == 0).all() and norm2(truth.turn_shift(s_))[whole_].min() > 0.7, (cut_.sum(), whole_.sum())
assert (cut_ == ~np.all([(reach_ <= G['meta']['size'][0])[np.clip(np.arange(F) + k_, 0, F - 1)] for k_ in (-1, 0, 1)], axis=0))[1:-1].all()      # at the frame, the one before or the one after
print('lag: a late thing that turns is held against the side the data shows at that moment, where the picture holds the whole of it')
# the same for a place read in a picture (link B): the path a body's own box found, at the data's samples
f_ = np.arange(1, F + 1, dtype=np.float64)
rel_ = dict(own=((bounce(f_[:, None] + np.array(QUARTERS)[None]) - bounce(f_)[:, None])[:, :, None, :], np.tile(np.array(QUARTERS), (F, 1))))
d_ = bounce(f_ - 0.25) - bounce(f_)
e_, lag_ = truth.allowed(d_, bounce(f_), f_.astype(int), rel=rel_)
assert e_.max() < 0.01 and np.abs(lag_ - 0.25).max() < 0.01, (e_.max(), lag_)
e_, lag_ = truth.allowed(d_, bounce(f_), f_.astype(int))
assert e_.max() > 1.5, e_.max()
print('lag: the data\'s path is kept at the data\'s own samples: a right file a quarter of a frame late lies on it at a corner of the path too')

# ONE lag for a row. The proof allows a film to be late by under half a frame: one lag for the series (the picture's test
# measures one), not one for every frame. The row's lag is, of the lags its own frames were found at and 0, the one at which
# the most frames lie on one path of the data; a frame on that path only at another lag is not where the data has it.
sweep = lambda t: np.stack([100.0 + 9.0 * np.asarray(t, np.float64), 150.0 + 30.0 * np.sin(0.2 * np.asarray(t, np.float64))], axis=-1)      # 9 to 11 px a frame


def bumped(at, late=0.4, base=0.0):
    """The lag, frame by frame, of a film that is `base` frames late and `late` at the frames `at`."""
    a = np.full(F, float(base))
    a[list(at)] = late
    return a


for late in (0.25, -0.25, 0.4, -0.4):                       # what the allowance is for: late by a constant part of a frame, every frame at the row's lag
    r = rows_of(result(on_path(sweep, late=late, knots=QUARTERS)))['a']
    assert r['verdict'] == 'faithful' and r['ok'] is True and abs(r['lag_row'] - late) < 0.01 and r['lag_other'] == 0 and r['strict']['max'] > 2.0, (late, r)
r = rows_of(result(on_path(sweep, knots=QUARTERS)))['a']
assert r['verdict'] == 'faithful' and r['lag_row'] == 0.0 and r['lag_other'] == 0, r
for k in (3, 2, 1):                                         # on the path 0.4 of a frame late at three frames, at two, at one; at their own moment at the others
    r = rows_of(result(on_path(sweep, late=bumped(range(20, 20 + k)), knots=QUARTERS)))['a']
    assert r['verdict'] == 'deviates' and r['ok'] is False and r['lag_row'] == 0.0 and r['lag_other'] == k and r['corner']['max'] < truth.TOL, (k, r)
    assert 'only at another lag than the row\'s' in r['why'] and 'one lag for the series, not one for each frame' in r['why'] and 3.0 < r['n'] < 5.0, (k, r)
for size, px in ((0.2, 1.8), (0.1, 0.9)):                   # half the size, and a quarter of it: farther than the tolerance from the place at the row's lag
    r = rows_of(result(on_path(sweep, late=bumped(range(20, 23), size), knots=QUARTERS)))['a']
    assert r['verdict'] == 'deviates' and r['lag_other'] == 3 and abs(r['n'] - px) < 0.3 and 'only at another lag' in r['why'], (size, r)
r = rows_of(result(on_path(sweep, late=bumped(range(20, 23), 0.05), knots=QUARTERS)))['a']      # 0.45 px: inside the tolerance of the place itself, at the row's lag too.
assert r['verdict'] == 'faithful' and r['lag_other'] == 0 and r['lag_row'] == 0.0 and r['strict']['max'] < truth.TOL, r      # (the limit: what TOL does not hold, one lag does not either)
r = rows_of(result(on_path(sweep, late=bumped(range(20, 23), 0.45, base=0.25), knots=QUARTERS)))['a']      # a film a quarter of a frame late, three frames later still
assert r['verdict'] == 'deviates' and abs(r['lag_row'] - 0.25) < 0.01 and r['lag_other'] == 3 and 'only at another lag than the row\'s (0.25 frames late' in r['why'], r
r = rows_of(result(on_path(sweep, late=np.linspace(-0.4, 0.4, F), knots=QUARTERS)))['a']      # a slow drift across the allowance: no lag holds more than a few frames
assert r['verdict'] == 'deviates' and r['lag_other'] >= 0.8 * F and r['corner']['max'] < truth.TOL and 'only at another lag' in r['why'], r
r = rows_of(result(on_path(sweep, late=np.where(np.arange(F) < F // 2, 0.0, 0.4), knots=QUARTERS)))['a']      # one half at its own moment, the other late: one of them is the row's
assert r['verdict'] == 'deviates' and r['lag_other'] == F // 2 and r['lag_row'] == 0.0, r      # (of two lags as good the nearer to the frame's own moment)
r = rows_of(result(on_path(sweep, late=bumped(range(20, 23), 0.0, base=0.25), knots=QUARTERS)))['a']      # a film a quarter of a frame late, three frames on time: off the row's lag too
assert r['verdict'] == 'deviates' and abs(r['lag_row'] - 0.25) < 0.01 and r['lag_other'] == 3, r
for late, word in ((0.35, 'deviates'), (0.3, 'faithful')):  # about the row's lag the tolerance is the place's own: 0.9 px beyond it, 0.45 px
    r = rows_of(result(on_path(sweep, late=bumped(range(20, 23), late, base=0.25), knots=QUARTERS)))['a']
    assert r['verdict'] == word and r['lag_other'] == (3 if word == 'deviates' else 0) and abs(r['lag_row'] - 0.25) < 0.01, (late, r)
for k in (3, 1):                                            # a thing with no box of its own: the path of the middle of what is seen of it
    G = passes(film=state(late=-bumped(range(20, 20 + k))))
    for key in ('film_corner', 'data_corner', 'teeth_corner'):
        del G[key]
    r = rows_of(result(G))['a']
    assert r['verdict'] == 'deviates' and r['lag_other'] == k and r['lag_row'] == 0.0 and 'only at another lag' in r['why'], (k, r)
at_ = truth.at_lag(sweep(t40)[:, None, :], np.stack([sweep(t40 - 1), sweep(t40), sweep(t40 + 1)], axis=1)[:, :, None, :], 0.5)
assert np.abs(at_ - norm2(sweep(t40) - sweep(t40 + 0.5))).max() < 0.2, at_      # how far a thing lies from the path at ONE moment: here half a frame on (a curve through three frames)
p40 = np.stack([sweep(t40 - 1), sweep(t40), sweep(t40 + 1)], axis=1)[:, :, None, :]
late40 = np.where(np.arange(40) % 4 == 0, 0.3, 0.1)       # three frames in four 0.1 late, the fourth 0.3: the row's lag is the one the most frames lie at
near40, s40 = truth.nearest(sweep(t40 - late40)[:, None, :], p40, 0.5)
s_row, fit40, e40 = truth.single_lag(sweep(t40 - late40)[:, None, :], [(p40, 1.0)], s40, norm2(sweep(t40 - late40) - sweep(t40)), truth.TOL, truth.LATE)
assert abs(s_row + 0.1) < 0.01 and fit40.sum() == 30 and (~fit40 == (np.arange(40) % 4 == 0)).all() and np.abs(e40[~fit40] - 0.2 * norm2(sweep(t40 + 0.5) - sweep(t40 - 0.5))[~fit40]).max() < 0.1, (s_row, fit40.sum())
late40 = np.where(np.arange(40) % 4 == 0, 0.1, 0.3)       # the other way round: every lag the frames were found at is tried, not only the one nearest the frames' own moment
near40, s40 = truth.nearest(sweep(t40 - late40)[:, None, :], p40, 0.5)
s_row, fit40, e40 = truth.single_lag(sweep(t40 - late40)[:, None, :], [(p40, 1.0)], s40, norm2(sweep(t40 - late40) - sweep(t40)), truth.TOL, truth.LATE)
assert abs(s_row + 0.3) < 0.01 and fit40.sum() == 30 and (~fit40 == (np.arange(40) % 4 == 0)).all(), (s_row, fit40.sum())
r = rows_of(result(on_path(sweep, late=bumped(range(20, 23), 0.1, base=0.3), knots=QUARTERS)))['a']      # a file 0.3 of a frame late, three frames only 0.1 late: the row's lag is the 0.3
assert r['verdict'] == 'deviates' and abs(r['lag_row'] - 0.3) < 0.01 and r['lag_other'] == 3, r
s_row, fit40, e40 = truth.single_lag(sweep(t40)[:, None, :], [(p40, 1.0)], 0 * t40, 0 * t40, truth.TOL, truth.LATE)
assert s_row == 0.0 and fit40.all() and e40.max() == 0.0     # a right file: its own moment
s_row, fit40, e40 = truth.single_lag(sweep(t40 - 0.5)[:, None, :], [(p40, 1.0)], np.full(40, -0.5), norm2(sweep(t40 - 0.5) - sweep(t40)), truth.TOL, truth.LATE)
assert s_row == 0.0 and not fit40.any()                    # the end of the path is another moment: never a row's lag
print('one lag: a file late by a constant part of a frame is the data\'s; frames on the data\'s path only at a lag of their own (three, two, one; a drift) deviate, '
      'a bump inside the tolerance of the place does not')


def panned(st, pan, shift=0.0):
    """The arrays of a state before a camera that moves the whole picture by pan(t) (read `shift` frames after its moment)."""
    f = np.arange(1, F + 1, dtype=np.float64) + shift
    out = {k: v.copy() for k, v in st.items()}
    q = pan(f)
    out['cx'] += q[:, :1]
    out['cy'] += q[:, 1:]
    for k in range(K):
        qk = pan(f + SUBS[k])
        out['an'][:, k, :, 0:2] += qk[:, None, :]
        out['an'][:, k, :, 2:4] += qk[:, None, :]
    out['corner'] += q[:, None, None, :]
    return out


def coupled(late, pan, whole=False, kept=True):
    """A file that shows A as the data has it `late` frames after, before a camera that moves the picture: the camera at
    its own moment (a thing late or early before a camera that is not), or the whole state at the other moment, its
    camera too. kept: the passes kept the data's places half a frame before and after through the frame's own camera."""
    G = passes(film=panned(state(late=late), pan, late if whole else 0.0))
    on = np.arange(F) % 8 == 3
    for st, a in (('data', panned(state(), pan)), ('teeth', panned(state(late=1.0), pan))):
        for key, v in (('n', a['n']), ('cx', a['cx']), ('cy', a['cy']), ('cov', a['n']), ('ccx', a['cx']), ('ccy', a['cy']), ('an', a['an']), ('corner', a['corner'])):
            G[st + '_' + key] = v if st == 'data' else np.where(on.reshape((F,) + (1,) * (v.ndim - 1)), v, np.nan)
    if kept:
        G['data_corner_lo'], G['data_corner_hi'] = panned(state(late=-0.5), pan)['corner'], panned(state(late=0.5), pan)['corner']
        G['meta'] = dict(G['meta'], data=dict(camera_led=False, lag=0.5))
        G['metas'] = [G['meta']]
    return G


follow = lambda t: -0.97 * (place('A', t) - place('A', 0 * np.asarray(t, np.float64)))      # a camera that follows A: in the picture A hardly moves
G = coupled(0.3, follow)
s_ = truth.body_series(G, ['A'], truth.LATE)
assert truth.motion(s_['film_an'], s_['data_an'])['ok'] is False      # taken at the frame's own moment the picture's motion reads far later than the thing is
r = rows_of(result(G))['a']
assert r['verdict'] == 'faithful' and abs(r['lag'] + 0.3) < 0.02 and r['corner']['max'] < 0.05 and r['moment']['max'] < 0.1 and r['strict']['max'] > 3.0, r
assert r['motion']['ok'] is True and r['motion_box']['ok'] is True, r          # its motion is the data's at the lag found
assert rows_of(result(coupled(0.3, follow, kept=False)))['a']['verdict'] == 'deviates'      # the frames before and after alone, through their cameras, do not hold it
for kept in (True, False):                                  # the whole state late, its camera too: on the path of the frames before and after
    r = rows_of(result(coupled(0.3, follow, whole=True, kept=kept)))['a']
    assert r['verdict'] == 'faithful' and abs(r['lag'] + 0.3) < 0.03 and r['corner']['max'] < 0.1, (kept, r)
drift = lambda t: np.stack([-9.0 * np.asarray(t, np.float64), 0.0 * np.asarray(t, np.float64)], axis=-1)      # a camera that pans steadily
for pan, whole in ((follow, False), (drift, False), (drift, True)):
    r = rows_of(result(coupled(0.6, pan, whole=whole)))['a']
    assert r['verdict'] == 'deviates' and r['corner']['max'] > truth.TOL, (whole, r)
for whole in (False, True):
    r = rows_of(result(coupled(0.3, drift, whole=whole)))['a']
    assert r['verdict'] == 'faithful' and abs(r['lag'] + 0.3) < 0.03, (whole, r)
G = passes(film=state(late=0.4 * (-1.0) ** np.arange(F)))  # early at one frame and late at the next: in its place within the lag at every frame,
r = rows_of(result(G))['a']                                 # and its motion is not the data's at any one lag
assert r['verdict'] == 'deviates' and r['corner']['max'] < truth.TOL and r['motion_box']['ok'] is False, r      # and half of its frames are not at the row's
assert r['lag_other'] == F // 2 and abs(abs(r['lag_row']) - 0.4) < 0.02 and 'only at another lag than the row\'s' in r['why'], r
rec_lag = truth.record(result(passes(film=state(late=0.25))), passes()['meta'], 'S1', shot_frames=F)
row_lag = [x for x in rec_lag['rows'] if x['what'] == 'target NAMED_a'][0]
assert row_lag['ok'] is True and abs(row_lag['lag'] + 0.25) < 0.02 and 2.0 < row_lag['px_strict'] < 3.5, row_lag      # the lag and the distance without it are on the row
for late, word in ((0.4, 'faithful'), (0.6, 'deviates')):   # a thing with no box of its own: the path of the middle of what is seen of it
    G = passes(film=state(late=late))
    for key in ('film_corner', 'data_corner', 'teeth_corner'):
        del G[key]
    r = rows_of(result(G))['a']
    assert r['verdict'] == word and (r['moment']['max'] > truth.TOL) is (word == 'deviates'), (late, r)
d40 = lambda late: ring(t40 - late) - ring(t40)             # the delivered pictures: a place found `late` frames back on the state's path
e40, lag40 = truth.allowed(d40(0.4), ring(t40), t40.astype(int))
assert e40[1:-1].max() < 0.05 and np.abs(lag40[1:-1] - 0.4).max() < 0.01 and truth.norm(d40(0.4)).min() > 4.0, (e40, lag40)
e40, lag40 = truth.allowed(d40(0.7), ring(t40), t40.astype(int))
assert np.abs(e40[1:-1] - 2.4).max() < 0.05, e40            # 0.2 of a frame beyond the lag: 2.4 px
e40, lag40 = truth.allowed(d40(0.4)[10:20], ring(t40), t40.astype(int), use=np.arange(11, 21))
assert e40.max() < 0.05 and np.abs(lag40 - 0.4).max() < 0.01
ones = np.ones(40)
pan40 = np.stack([-9.0 * t40, 0 * t40], axis=1)             # a body before a camera that pans: the frames before and after lie along the pan,
rel40 = np.zeros((40, 3, 1, 2))                             # its own path through the frame's camera across it (6 px a frame, kept half a frame apart)
rel40[:, 0, 0, 1], rel40[:, 2, 0, 1] = -3.0, 3.0
own40 = np.stack([0 * t40, 0 * t40 - 1.8], axis=1)          # found 0.3 of a frame back on its own path
e40, lag40 = truth.allowed(own40, pan40, t40.astype(int), rel=dict(own=(rel40, 0.5)))
assert e40.max() < 0.01 and np.abs(lag40 - 0.3).max() < 0.01, (e40, lag40)
e40, lag40 = truth.allowed(own40, pan40, t40.astype(int))
assert e40.min() > 1.7 and np.abs(lag40).max() == 0, (e40, lag40)      # the pan's path alone does not hold it
e40, lag40 = truth.allowed(np.stack([2.7 + 0 * t40, 0 * t40], axis=1), pan40, t40.astype(int), rel=dict(own=(rel40, 0.5)))
assert e40.max() < 0.01 and np.abs(lag40 - 0.3).max() < 0.01, (e40, lag40)      # the whole picture 0.3 of a frame late: on the pan's path
e40, lag40 = truth.allowed(np.stack([0 * t40, 0 * t40 - 4.2], axis=1), pan40, t40.astype(int), rel=dict(own=(rel40, 0.5)))
assert np.abs(e40 - 1.2).max() < 0.01, e40                  # 0.7 of a frame back on its own path: 0.2 of a frame beyond the lag
_e, found, there, away = truth.placed(d40(0.4), 0.9 * ones, 0.3 * ones, 0 * ones, truth.allowed(d40(0.4), ring(t40), t40.astype(int))[0])
assert there[1:-1].all() and not away.any()
_e, found, there, away = truth.placed(d40(0.7), 0.9 * ones, 0.3 * ones, 0 * ones, truth.allowed(d40(0.7), ring(t40), t40.astype(int))[0])
assert away[1:-1].all() and not there.any()
_e, found, there, away = truth.placed(d40(0.4), 0.9 * ones, 0.3 * ones, 0 * ones)
assert away.all()                                          # without the lag: the place at the picture's own frame
G = passes()                                               # a camera the data leads, travelling 8.9 px a frame, in a file that shows the data's state of another moment
G['meta'] = dict(G['meta'], data=dict(camera_led=True), camera=dict(type='PERSP', lens=50.0, sensor_width=36.0))
G['metas'] = [G['meta']]


def cam_at(t):
    m = np.tile(np.eye(4), (len(t), 1, 1))
    m[:, 0, 3] = 0.05 * np.asarray(t)
    return m.reshape(len(t), 16)


f48 = np.arange(1, F + 1, dtype=np.float64)
G['film_an_cam'] = G['data_an_cam'] = np.stack([cam_at(f48 + sub) for sub in SUBS], axis=1)
X48 = (cam_at(f48[:1])[0].reshape(4, 4) @ np.array([0.0, 0.0, -5.0, 1.0]))[:3]
for late, word in ((0.25, 'faithful'), (0.4, 'faithful'), (-0.4, 'faithful'), (0.6, 'deviates'), (-0.6, 'deviates')):
    G['data_set'] = np.zeros((F, 5))
    G['data_set'][:, :2] = -(truth.through(cam_at(f48 - late), X48, G['meta']) - truth.through(cam_at(f48), X48, G['meta']))      # where the data's camera puts the scene, less where the file's did
    cam = result(G)['link_a']['camera']
    assert cam['verdict'] == word, (late, cam)
    if word == 'faithful':
        assert abs(cam['lag'] - late) < 0.02 and cam['lag_frames'] == F and cam['moment']['max'] < 0.05, (late, cam)
    else:
        assert 0.8 < cam['n'] < 1.0, (late, cam)           # 0.1 of a frame beyond the lag, at 8.9 px a frame
    if word == 'faithful':
        assert abs(cam['lag_row'] - late) < 0.02 and cam['lag_other'] == 0, (late, cam)      # one lag, every frame at it
for late, k in ((bumped(range(20, 23)), 3), (bumped(range(20, 21)), 1), (bumped(range(20, 23), 0.45, base=0.25), 3), (np.linspace(-0.4, 0.4, F), None)):
    G['data_set'] = np.zeros((F, 5))                       # the camera on its path late at three frames, at one; later still at three; drifting across the allowance
    G['data_set'][:, :2] = -(truth.through(cam_at(f48 - late), X48, G['meta']) - truth.through(cam_at(f48), X48, G['meta']))
    cam = result(G)['link_a']['camera']
    assert cam['verdict'] == 'deviates' and cam['ok'] is False and cam['moment']['max'] < truth.TOL and 'only at another lag than the row\'s' in cam['why'], (k, cam)
    assert (cam['lag_other'] == k and abs(cam['lag_row'] - late[0]) < 0.02) if k else cam['lag_other'] >= 0.8 * F, (k, cam)
G['data_set'] = np.zeros((F, 5))
G['data_set'][:, :2] = -(truth.through(cam_at(f48 - bumped(range(20, 23), 0.05)), X48, G['meta']) - truth.through(cam_at(f48), X48, G['meta']))
cam = result(G)['link_a']['camera']
assert cam['verdict'] == 'faithful' and cam['lag_other'] == 0, cam      # 0.44 px: inside the tolerance of the place itself
print('lag: a thing on the data\'s path within half a frame is in its place, with the lag on the row; 0.6 of a frame deviates')

# a camera the data leads that is in its place at every frame and does not move as the data says: a tremble half as large again
def shake_at(t, amp):
    m = np.tile(np.eye(4), (len(t), 1, 1))
    m[:, 0, 3] = amp * np.sin(2.1 * np.asarray(t))
    return m.reshape(len(t), 16)


for gain, word in ((1.0, 'faithful'), (1.05, 'faithful'), (1.5, 'deviates'), (0.5, 'deviates')):
    G['data_an_cam'] = np.stack([shake_at(f48 + sub, 0.002) for sub in SUBS], axis=1)
    G['film_an_cam'] = np.stack([shake_at(f48 + sub, 0.002 * gain) for sub in SUBS], axis=1)
    G['data_set'] = np.zeros((F, 5))
    G['data_set'][:, :2] = -(truth.through(shake_at(f48, 0.002), X48, G['meta']) - truth.through(shake_at(f48, 0.002 * gain), X48, G['meta']))
    cam = result(G)['link_a']['camera']
    assert cam['verdict'] == word and cam['moment']['max'] < truth.TOL, (gain, cam)      # 0.36 px of tremble: never half a pixel from its place
    if word == 'deviates':
        assert cam['ok'] is False and 'but' in cam['why'] and cam['motion']['ok'] is False, cam
print('camera: in its place and not moving as the data says deviates')

G = passes()                                               # a camera the data leads, and a lens the file changes beside the data
lens = dict(camera_led=True, optics=dict(as_the_file=True, led=False, held=[50.0, 0.0, 0.0, 6.0]))
G['meta'] = dict(G['meta'], data=lens, camera=dict(type='PERSP', lens=50.0, sensor_width=36.0))
G['metas'] = [G['meta']]
G['film_an_cam'] = G['data_an_cam'] = np.tile(np.eye(4).ravel(), (F, K, 1))
G['data_set'] = np.zeros((F, 5))
G['film_optics'] = np.tile(np.array([50.0, 0.0, 0.0, 6.0]), (F, K, 1))
res_cam = result(G)
assert res_cam['link_a']['camera']['verdict'] == 'faithful', res_cam['link_a']['camera']
for px, word in ((0.45, 'faithful'), (0.75, 'deviates')):      # TOL for the camera: the standing scene through the file's camera against the data's
    G['data_set'] = np.zeros((F, 5))
    G['data_set'][10:20, 0] = px
    cam = result(G)['link_a']['camera']
    assert cam['verdict'] == word and abs(cam['n'] - px) < 1e-9, (px, cam)
G['data_set'] = np.zeros((F, 5))
G['film_optics'] = G['film_optics'].copy()
G['film_optics'][:, :, 0] = np.linspace(50.0, 55.0, F)[:, None]
res_zoom = result(G)
cam = res_zoom['link_a']['camera']
assert cam['verdict'] == 'deviates' and cam['ok'] is False and 'lens' in cam['why'] and 30.0 < cam['n'] < 40.0, cam      # a tenth of half the diagonal
assert rows_of(res_zoom)['a']['verdict'] == 'faithful'      # the things are held against the data through the file's lens
rec = truth.record(res_zoom, G['meta'], 'S1', shot_frames=F)
assert rec['ok'] is False and rec['reach'] == 'shot' and [r for r in rec['rows'] if r['what'] == 'camera'][0]['reach'] == 'shot', rec['says']
def b_rows(**over):
    out = []
    for body in ('a', 'b', 'c'):
        row = dict(body=body, verdict='shown where the state has it', ok=True, n=0.2, why='made up')
        row.update(over.get(body, {}))
        out.append(row)
    return out


def with_b(res, **over):
    res = dict(res)
    res['link_b'] = dict(verdict='verified', why='', bodies=b_rows(**over),
                         scene=dict(verdict='shown where the state has it', ok=True, n=0.2, pictures=F, of=F, every=1, why='made up'))
    return res


BESIDE = [dict(kind='Camera', id='CAM_lens', curves=1, paths=['lens'])]
SAYS = {True: 'data.no_noise is true', 'bound': 'data.no_noise is "bound"', False: 'data.no_noise is false'}


def with_data(G, **data):
    G['meta'] = dict(G['meta'], data=data)
    G['metas'] = [G['meta']]
    return G


cam = result(with_data(G, beside_camera=BESIDE, **lens))['link_a']['camera']      # what moves the lens in the file is named on the camera's row
assert cam['ok'] is False and cam['beside'] == BESIDE and 'allowed' not in cam, cam
assert result(with_data(G, no_noise=True, **lens))['link_a']['camera']['ok'] is False      # true is the default: the camera is held to the data
for noise in ('bound', False):                              # a contract that leaves the camera to its author: said, not held against the shot
    res_free = result(with_data(G, beside_camera=BESIDE, no_noise=noise, **lens))
    cam = res_free['link_a']['camera']
    assert cam['verdict'] == 'the author\'s' and cam['ok'] is None and cam['allowed'] == SAYS[noise] and cam['beside'] == BESIDE, (noise, cam)
    assert res_free['link_a']['verdict'] == 'verified', res_free['link_a']['why']
    rec = truth.record(res_free, G['meta'], 'S1', shot_frames=F)
    crow = [r for r in rec['rows'] if r['what'] == 'camera'][0]
    assert rec['ok'] is None and rec['reach'] is None and crow['allowed'] == SAYS[noise] and 'reach' not in crow, (noise, rec['says'])
for noise, word in ((None, 'moved beside the data'), (True, 'moved beside the data'), ('bound', 'the author\'s'), (False, 'the author\'s')):
    # no channel leads the camera and the file moves it (here: its lens). Not the data alone: said at the camera's row with what moves it, and the
    # shot has no verdict by it, unless the contract leaves the camera to its author
    res_keyed = result(with_data(G, camera_led=False, beside_camera=BESIDE, **({} if noise is None else dict(no_noise=noise))))
    cam = res_keyed['link_a']['camera']
    assert cam['verdict'] == word and cam['ok'] is None and cam['led'] is False and cam['moves'] is True and cam['beside'] == BESIDE, (noise, cam)
    rec = truth.record(with_b(res_keyed), G['meta'], 'S1', shot_frames=F)
    crow = [r for r in rec['rows'] if r['what'] == 'camera'][0]
    if word == 'moved beside the data':
        assert cam['owes'] is True and 15.9 < cam['n'] < 16.1, cam      # from 50 to 55 a point half-way to the corner is carried 16 px
        assert rec['ok'] is None and rec['open'] is True and crow['led'] is False and crow['owes'] is True and crow['beside'] == BESIDE, rec['says']
        assert 'NO VERDICT: beside the data, where the contract does not speak: camera (moved by the file, led by no channel)' in rec['says'] and 'data.no_noise' in rec['needs'], (rec['says'], rec['needs'])
    else:
        assert 'owes' not in cam and cam['allowed'] == SAYS[noise], (noise, cam)
        assert rec['ok'] is True and crow['allowed'] == SAYS[noise] and crow['ok'] is None and 'owes' not in crow and 'author' in rec['says'], (noise, rec['says'])
G['film_optics'] = np.tile(np.array([50.0, 0.0, 0.0, 6.0]), (F, K, 1))      # the lens stands and the file carries the camera: the same
G['film_an_cam'] = np.stack([cam_at(f48 + sub) for sub in SUBS], axis=1)
cam = result(with_data(G, camera_led=False))['link_a']['camera']
assert cam['verdict'] == 'moved beside the data' and cam['ok'] is None and cam['owes'] is True and cam['beside'] == [] and 400.0 < cam['n'] < 440.0, cam      # 8.9 px a frame over 47 steps
assert 'owes' not in result(with_data(G, camera_led=False, no_noise='bound'))['link_a']['camera']
G['film_an_cam'] = np.tile(np.eye(4).ravel(), (F, K, 1))    # it stands still in the file: nothing to hold, and no row
res_still = result(with_data(G, camera_led=False))
cam = res_still['link_a']['camera']
assert cam['verdict'] == 'not told' and cam['ok'] is None and cam['moves'] is False and res_still['link_a']['verdict'] == 'verified', cam
assert not [r for r in truth.record(res_still, G['meta'], 'S1', shot_frames=F)['rows'] if r['what'] == 'camera']
G['data_set'] = np.full((F, 5), np.nan)                     # the data leads the camera and nothing was kept to hold it by: not told, a row that is owed
cam = result(with_data(G, camera_led=True))['link_a']['camera']
assert cam['verdict'] == 'not told' and cam['ok'] is None and cam.get('led') is not False, cam
assert result(passes())['link_a']['verdict'] == 'verified'
print('link A: a lens the file changes beside the data is the camera\'s deviation, not the things\'; a camera no channel leads that the file moves deviates '
      '(with what moves it), unless the contract leaves the camera to its author; one that stands still holds nothing')

# ---------------------------------------------------------------- what the file moves beside the data: the camera's three cases, a thing that changes within itself
def keyed_lens(**data):
    """A shot whose file changes the lens from 50 to 55 mm beside the data; data: what the contract says of the camera."""
    g = passes()
    g['meta'] = dict(g['meta'], data=dict(dict(optics=dict(as_the_file=True, led=False, held=[50.0, 0.0, 0.0, 6.0]), beside_camera=BESIDE), **data),
                     camera=dict(type='PERSP', lens=50.0, sensor_width=36.0))
    g['metas'] = [g['meta']]
    g['film_an_cam'] = g['data_an_cam'] = np.tile(np.eye(4).ravel(), (F, K, 1))
    g['data_set'] = np.zeros((F, 5))
    g['film_optics'] = np.tile(np.array([50.0, 0.0, 0.0, 6.0]), (F, K, 1))
    g['film_optics'][:, :, 0] = np.linspace(50.0, 55.0, F)[:, None]
    return g


def rec_of(g, extra=(), **kw):
    res = with_b(result(g))
    res['link_b']['bodies'] += [dict(body=b_, verdict='shown where the state has it', ok=True, n=0.2, why='made up') for b_ in extra]
    return truth.record(res, g['meta'], 'S1', shot_frames=F, **kw)


short = lambda r_: proofs._short(r_['says'])                # what the table at the top of PROOF.md shows of a record
crow = lambda r_: [x for x in r_['rows'] if x['what'] == 'camera'][0]
lone = lambda: dict(kind='camera', shot='S1', ok=None, open=False, verdict='moved by the data and by a steady move beside it', says='made up.')
# (i) a channel leads the camera and the file changes its lens on top: a deviation with its size, not as expected
r1 = rec_of(keyed_lens(camera_led=True))
c1 = crow(r1)
assert r1['ok'] is False and c1['verdict'] == 'deviates' and c1['ok'] is False and c1['led'] is True and 'owes' not in c1 and c1['beside'] == BESIDE, r1['says']
assert r1['says'].startswith('THE CAMERA DEVIATES by %.1f px: the file changes the lens beside the data (50.00 to 55.00; the data alone holds 50.00), no channel gives it. ' % c1['px']), r1['says'][:300]
assert 36.0 < c1['px'] < 37.5 and r1['head'] and short(r1).startswith(r1['head'].strip()) and len(r1['head']) < 400, (c1['px'], short(r1))
c = truth.camera_once(lone(), r1)                           # and the proof's own camera record says that statement, once, and fails with it
assert c['ok'] is False and c['says'].startswith('The one statement on this camera is the row "The render against the data" of this shot: deviates (%.1f px in the picture)' % c1['px']), c
# (ii) no channel leads it and the contract leaves it to its author: said, nothing held, nothing owed, no headline
for noise in ('bound', False):
    r2_ = rec_of(keyed_lens(camera_led=False, no_noise=noise))
    c2 = crow(r2_)
    assert r2_['ok'] is True and r2_['head'] == '' and c2['verdict'] == 'the author\'s' and c2['ok'] is None and c2['allowed'] == SAYS[noise] and 'owes' not in c2, (noise, r2_['says'])
    assert truth.camera_once(lone(), r2_)['says'] == 'made up.'
# (iii) no channel leads it, the contract does not leave it to its author, and the file moves it: moved beside the data, no verdict, never silent
r3 = rec_of(keyed_lens(camera_led=False))
c3 = crow(r3)
assert r3['ok'] is None and r3['open'] is True and c3['verdict'] == 'moved beside the data' and c3['ok'] is None and c3['owes'] is True and c3['led'] is False and c3['beside'] == BESIDE, r3['says']
assert r3['says'].startswith('THE CAMERA IS MOVED BESIDE THE DATA: no channel leads it, the file moves it (Camera CAM_lens: lens) and by that alone the picture over 16.0 px; '
                             'the contract does not leave it to its author. No verdict by it. '), r3['says'][:300]
assert short(r3).startswith(r3['head'].strip()) and len(r3['head']) < 400 and 'not as expected' not in r3['says'].lower(), short(r3)
rep3 = rec_of(keyed_lens(camera_led=False), judge=False)    # as a report too: the statement first, then that it is a report
assert rep3['ok'] is None and rep3['open'] is False and rep3['says'].startswith(r3['head'] + '(A report: ') and rep3['says'].endswith(r3['says'][len(r3['head']):]), rep3['says'][:400]
c = truth.camera_once(lone(), r3)
assert c['ok'] is None and c['says'].startswith('The one statement on this camera is the row "The render against the data" of this shot: moved beside the data (16.0 px in the picture): no verdict'), c
assert truth.BESIDE is None                                 # the owner's decision on case (iii), in one place: None, no verdict; False, it fails the shot
truth.BESIDE = False
try:
    r3f = rec_of(keyed_lens(camera_led=False))
    c3f = crow(r3f)
    assert r3f['ok'] is False and r3f['open'] is False and c3f['verdict'] == 'moved beside the data' and c3f['ok'] is False and 'owes' not in c3f and 15.9 < c3f['px'] < 16.1, r3f['says']
    assert 'Not as expected. ' in r3f['head'] and 'No verdict' not in r3f['head'] and 'held against the shot' in c3f['why'] and c3f['reach'] == 'shot', (r3f['head'], c3f)
    assert truth.camera_once(lone(), r3f)['ok'] is False
    assert rec_of(keyed_lens(camera_led=False, no_noise='bound'))['ok'] is True and rec_of(keyed_lens(camera_led=True))['ok'] is False      # the other two cases are as they were
finally:
    truth.BESIDE = None
print('the camera beside the data: led and moved besides, not as expected with its size; left to its author, nothing held; led by nothing and moved, '
      'no verdict, said first in the record and once in the proof; the decision on that case is one constant')


def inner(off_d=5.0, off_a=0.0, of=(('D', 'shape keys'),), kind='Key', rigid=False, **data):
    """Body a is A and D. The file shows D's box off_d px from where the data alone puts it, A's off_a px; of: the objects
    that the one datablock with curves beside the data belongs to, and as what; rigid: the passes also kept every
    object's box that does not change with its shape (in its place here); data: more of the passes' record."""
    g = passes(parts=dict(NAMED_a=['A']))
    if rigid:
        g['film_rigid'], g['data_rigid'] = g['film_corner'].copy(), g['data_corner'].copy()
    g['meta'] = dict(g['meta'], members=dict(a=['A', 'D'], b=['B'], c=['C']), groups=dict(A='a', B='b', C='c', D='a', E='a'),
                     data=dict(dict(g['meta']['data'], beside=[dict(id='D bend', kind=kind, curves=1, keys=10, paths=['key_blocks["bend"].value'], of=[list(x) for x in of])] if of else []), **data))
    g['metas'] = [g['meta']]
    g['film_corner'] = g['film_corner'].copy()
    g['film_corner'][:, 3, :, 0] += off_d
    g['film_corner'][:, 0, :, 0] += off_a
    return g


WITHIN = 'changes within itself beside the data'
a = rows_of(result(inner()))['a']                           # a part changes by a shape key no channel drives; the other part is where the data puts it
assert a['verdict'] == WITHIN and a['ok'] is None and a['owes'] is True and abs(a['n'] - 5.0) < 1e-6, a
assert a['within'] == dict(parts=1, of=2, names=['D'], rest=0.0, by=1) and a['beside'][0]['id'] == 'D bend' and 'no verdict by it' in a['why'] and 'its own motion is the data\'s' in a['why'], a
for why, g in (('the other part is not where the data puts it either', inner(off_a=2.0)), ('the other part is off by more than TOL', inner(off_a=0.51)),
               ('nothing beside the data is on it', inner(of=())), ('the contract says it rides the data', inner(riders=['D'])),
               ('what is beside the data is on another thing', inner(of=(('B', 'shape keys'),)))):
    r = rows_of(result(g))['a']
    assert r['verdict'] == 'deviates' and r['ok'] is False and 'within' not in r and 'owes' not in r, (why, r)
for late, word in ((0.4, WITHIN), (-0.4, WITHIN), (0.5, 'deviates'), (-0.5, 'deviates')):      # the witness itself half a frame late: another moment, so it says nothing for the thing
    g = inner()
    late_ = passes(film=state(late=late))
    for key in ('film_corner', 'film_an', 'film_cx', 'film_cy', 'film_ccx', 'film_ccy'):
        g[key] = g[key].copy()
        g[key][..., 0, :, :] if False else None
    g['film_corner'][:, 0] = late_['film_corner'][:, 0]
    g['film_an'][:, :, 0] = late_['film_an'][:, :, 0]
    for key in ('film_cx', 'film_cy', 'film_ccx', 'film_ccy'):
        g[key][:, 0] = late_[key][:, 0]
    g['data_corner_lo'], g['data_corner_hi'] = state(late=-0.5)['corner'], state(late=0.5)['corner']
    g['meta'] = dict(g['meta'], data=dict(g['meta']['data'], lag=0.5))
    g['metas'] = [g['meta']]
    r = rows_of(result(g))['a']
    assert r['verdict'] == word and (word != 'deviates' or (r['ok'] is False and 'within' not in r)), (late, r)
a = rows_of(result(inner(off_a=0.49)))['a']
assert a['verdict'] == WITHIN and 0.48 < a['within']['rest'] <= 0.49 + 1e-9, a      # (the lag the proof allows brings it a little nearer)
g = inner()                                                 # the other part in its place at every frame and moving at 0.8 of the data's size: its own motion is not the data's
for key in ('film_an', 'data_an', 'film_corner', 'data_corner', 'film_cx', 'film_cy', 'film_ccx', 'film_ccy', 'data_cx', 'data_cy', 'data_ccx', 'data_ccy'):
    g[key] = g[key].copy()
small_, data_ = state(amp=0.02, size=0.8), state(amp=0.02)
for st_, src in (('film', small_), ('data', data_)):
    g[st_ + '_an'][:, :, 0], g[st_ + '_corner'][:, 0] = src['an'][:, :, 0], src['corner'][:, 0]
    for k_, v_ in (('cx', src['cx']), ('cy', src['cy']), ('ccx', src['cx']), ('ccy', src['cy'])):
        g[st_ + '_' + k_][:, 0] = v_[:, 0]
a = rows_of(result(g))['a']
assert a['verdict'] == 'deviates' and 'within' not in a, a
# a part that hangs on something that curves of its own move: it moves with that, where the passes say that it hangs on it
on_e = dict(of=(('E', 'object'),), kind='Object')
assert rows_of(result(inner(carried=dict(E=['D']), **on_e)))['a']['verdict'] == WITHIN
assert rows_of(result(inner(**on_e)))['a']['verdict'] == 'deviates' and rows_of(result(inner(carried=dict(E=['B']), **on_e)))['a']['verdict'] == 'deviates'
assert 'beside' not in rows_of(result(inner(**on_e)))['a']      # and what carries no part of the thing is not named on its row
a = rows_of(result(inner(of=(('D', 'shape keys'), ('B', 'shape keys')))))['a']      # a datablock that another thing shares: this thing's parts only
assert a['verdict'] == WITHIN and a['within'] == dict(parts=1, of=2, names=['D'], rest=0.0, by=1), a
assert rows_of(result(inner(carried=dict(E=['D']), riders=['E'], **on_e)))['a']['verdict'] == 'deviates'
# every part changes. Passes that kept no box beside the one that changes with the shape: nothing shows its own motion, the deviation stands
all_ = (('A', 'shape keys'), ('D', 'data'))
assert rows_of(result(inner(of=all_)))['a']['verdict'] == 'deviates'
# passes with the box that does not change with the shape: the parts whose shape alone changes show the thing's place, turn and size
a = rows_of(result(inner(of=all_, rigid=True)))['a']
assert a['verdict'] == WITHIN and a['ok'] is None and a['owes'] is True and a['within'] == dict(parts=2, of=2, names=['A', 'D'], rest=0.0, by=0, still=2), a
assert 'whose shape alone changes are placed, turned and sized as the data says' in a['why'], a['why']
assert rows_of(result(inner(rigid=True)))['a']['within'] == dict(parts=1, of=2, names=['D'], rest=0.0, by=1, still=1)
g = inner(rigid=True)                                       # both witnesses speak: the part nothing else moves is in its place, the one whose shape changes is turned otherwise
g['film_rigid'][:, 3, :4, 0] += 0.75
r = rows_of(result(g))['a']
assert r['verdict'] == 'deviates' and r['ok'] is False and 'within' not in r, r
g = inner(of=all_, rigid=True)                              # the wrong twin: a part whose shape changes is also turned otherwise than the data says
g['film_rigid'][:, 3, :4, 0] += 0.75                        # (four corners of the box that does not change with its shape; its origin in its place)
assert rows_of(result(g))['a']['verdict'] == 'deviates' and rec_of(g, extra=['part NAMED_a'])['ok'] is False
g['film_rigid'][:, 3, :4, 0] -= 0.3
a = rows_of(result(g))['a']
assert a['verdict'] == WITHIN and 0.44 < a['within']['rest'] <= 0.45 + 1e-9, a
# a part that curves on the object itself move is no witness of the thing's own motion; one whose shape alone changes is
mixed = (('A', 'shape keys'), ('D', 'object'))
assert rows_of(result(inner(of=mixed, rigid=True)))['a']['within'] == dict(parts=2, of=2, names=['A', 'D'], rest=0.0, by=0, still=1)
assert rows_of(result(inner(of=mixed)))['a']['verdict'] == 'deviates'
assert rows_of(result(inner(of=mixed, rigid=True, carried=dict(D=['A']))))['a']['verdict'] == 'deviates'      # and not one that hangs on such a part
# every part is moved by curves on objects: what the thing's channel drives shows its own motion, by the box the passes gave it
def driven(owner='B', box=('B',), **kw):
    g_ = inner(of=(('A', 'object'), ('D', 'object')), kind='Object', rigid=True, owner_box=list(box), **kw)
    g_['meta'] = dict(g_['meta'], chans=dict(a=dict(owner=owner)))
    g_['metas'] = [g_['meta']]
    return g_
a = rows_of(result(driven()))['a']
assert a['verdict'] == WITHIN and a['ok'] is None and a['owes'] is True and a['within'] == dict(parts=2, of=2, names=['A', 'D'], rest=0.0, by=0, owner='B'), a
assert 'its place, turn and size are the data\'s' in a['why'] and 'what its channel drives (B)' in a['why'], a['why']
for why_, g_ in (('there is no such owner', driven(owner='Z')), ('no channel drives it', driven(owner=None)), ('the passes gave the owner no box', driven(box=())),
                 ('the contract says a part rides the data', driven(riders=['D'])), ('what the channel drives is itself moved by curves of its own', driven(owner='A'))):
    assert rows_of(result(g_))['a']['verdict'] == 'deviates', why_
g = inner(of=(('D', 'object'),), kind='Object')             # curves beside the data on what the channel itself drives: the thing's own motion, not a change within it
g['meta'] = dict(g['meta'], chans=dict(a=dict(owner='D')))
g['metas'] = [g['meta']]
assert rows_of(result(g))['a']['verdict'] == 'deviates'
g['meta'] = dict(g['meta'], chans=dict(a=dict(owner='A')))
g['metas'] = [g['meta']]
assert rows_of(result(g))['a']['verdict'] == WITHIN
g = driven()                                                # the wrong twin: the carrier's turn is off (its origin in its place, four corners of its box not)
g['film_rigid'][:, 1, :4, 0] += 0.75
assert rows_of(result(g))['a']['verdict'] == 'deviates' and rec_of(g, extra=['part NAMED_a'])['ok'] is False
g['film_rigid'][:, 1, :4, 0] -= 0.3
a = rows_of(result(g))['a']
assert a['verdict'] == WITHIN and 0.44 < a['within']['rest'] <= 0.45 + 1e-9, a
# the wrong twins of "changes within itself", by name: each reads "deviates" (or, the last, is no pass)
TWINS = dict(
    carrier_off=inner(off_a=2.0),                           # the thing's own motion is off: the parts nothing else moves are not where the data puts them
    rider_moved=inner(riders=['D']),                        # the contract says the part rides the data, and curves of its own move it
    rider_moved_by_what_it_hangs_on=inner(carried=dict(E=['D']), riders=['E'], **on_e),
    part_hung_on_another_thing=inner(of=(('B', 'object'),), kind='Object', carried=dict(B=['D'])),      # re-parented to something of another thing, which moves by itself
    part_moved_by_nothing_said=inner(of=()))               # re-parented to something that has no curves at all: nothing beside the data explains it
for name_, g_ in TWINS.items():
    r_ = rows_of(result(g_))['a']
    assert r_['verdict'] == 'deviates' and r_['ok'] is False and 'within' not in r_ and 'owes' not in r_, (name_, r_)
    assert rec_of(g_, extra=['part NAMED_a'])['ok'] is False, name_
r_ = rows_of(result(inner(carried=dict(E=['D']), **on_e)))['a']      # a part hung on a part of the same thing that moves by itself: no verdict, never a pass
assert r_['verdict'] == WITHIN and r_['ok'] is None and r_['owes'] is True, r_
# the record: a report with its size, first in what it says; the shot has no verdict by it; the named part of the thing keeps its own row
ri = rec_of(inner(), extra=['part NAMED_a'])
by = {r['what']: r for r in ri['rows']}
assert set(by) == {'target NAMED_a', 'body a', 'body b', 'body c'} and by['target NAMED_a']['ok'] is True and by['target NAMED_a']['shown_ok'] is True, sorted(by)
assert by['body a']['verdict'] == WITHIN and by['body a']['owes'] is True and by['body a']['within']['parts'] == 1 and '`rides`' in by['body a']['needs'] and by['body a']['beside'], by['body a']
assert ri['ok'] is None and ri['open'] is True and ri['reach'] is None, ri['says']
assert ri['says'].startswith('CHANGED WITHIN, BESIDE THE DATA (own motion: the data\'s): body a up to 5.0 px. No verdict by it. ') and short(ri).startswith(ri['head'].strip()), ri['says'][:300]
assert 'NO VERDICT: beside the data, where the contract does not speak: body a (changes within itself)' in ri['says'] and '1 change within themselves beside the data (body a by 5.00 px)' in ri['says'], ri['says']
assert rec_of(inner(off_d=0.0), extra=['part NAMED_a'])['ok'] is True      # the same shot without the change passes: the change alone withholds it
rd = rec_of(inner(of=()), extra=['part NAMED_a'])           # and a part of the thing that deviates fails the shot, though the named part of it is faithful
assert rd['ok'] is False and {r['what']: r for r in rd['rows']}['body a']['verdict'] == 'deviates' and rd['head'] == '', rd['says']
gc = keyed_lens(camera_led=False)                           # with a camera moved beside the data as well: both are in the short line
gi = inner(camera_led=False, beside_camera=BESIDE)
gi['meta'] = dict(gi['meta'], camera=gc['meta']['camera'])
gi['metas'] = [gi['meta']]
gi.update({k_: gc[k_] for k_ in ('film_an_cam', 'data_an_cam', 'film_optics')})
rb = rec_of(gi, extra=['part NAMED_a'])
assert rb['ok'] is None and rb['head'].startswith('THE CAMERA IS MOVED BESIDE THE DATA') and 'CHANGED WITHIN, BESIDE THE DATA' in rb['head'] and len(rb['head']) < 400, rb['head']
assert short(rb).startswith(rb['head'].strip()) and 'body a up to 5.0 px' in short(rb) and '16.0 px' in short(rb), short(rb)
truth.BESIDE = False
try:
    a = rows_of(result(inner()))['a']
    assert a['verdict'] == WITHIN and a['ok'] is False and 'owes' not in a and 'held against the shot' in a['why'], a
    rf = rec_of(inner(), extra=['part NAMED_a'])
    assert rf['ok'] is False and rf['reach'] == 'shot' and 'Not as expected. ' in rf['head'] and 'body a changes within itself beside the data by 5.00 px' in rf['says'], rf['says']
finally:
    truth.BESIDE = None
gl = passes()                                               # a rider the contract names that hangs on nothing its channel drives (the passes say so): a deviation
gl['meta'] = dict(gl['meta'], data=dict(gl['meta']['data'], riders_loose=[dict(object='LAMP', on='arm', to='RIG_arm')]))
rl = truth.record(with_b(result(gl)), gl['meta'], 'S1', shot_frames=F)
lr = {r['what']: r for r in rl['rows']}['rider LAMP']
assert rl['ok'] is False and rl['reach'] == 'shot' and lr['verdict'] == 'deviates' and lr['ok'] is False and lr['reach'] == 'shot' and 'rides arm' in lr['why'], rl['says']
assert truth.record(with_b(result(passes())), passes()['meta'], 'S1', shot_frames=F)['ok'] is True
# a lens that bends lines: what is seen of a thing went through it in both states, its box and the camera's row did not. Nothing passes by those
def bent(g_):
    g_['meta'] = dict(g_['meta'], camera=dict(type='PANO', panorama='FISHEYE_EQUISOLID'))
    g_['metas'] = [g_['meta']]
    return g_
rp = result(bent(passes()))
assert all(r_['ok'] is None for r_ in rp['link_a']['bodies']), [(r_['body'], r_['verdict']) for r_ in rp['link_a']['bodies']]
assert all(rows_of(rp)[b_]['verdict'] == 'not told' and rows_of(rp)[b_].get('lens') == 'bent' for b_ in ('a', 'b')), [(r_['body'], r_['verdict']) for r_ in rp['link_a']['bodies']]
assert truth.record(with_b(rp), bent(passes())['meta'], 'S1', shot_frames=F)['ok'] is None
assert all(rows_of(result(passes()))[b_]['ok'] is True for b_ in ('a', 'b'))       # (the same passes through a plain lens)
gb = bent(passes())                                         # a box off its place and what is seen of the thing in its place: not a deviation through this lens, and no pass
gb['film_corner'] = gb['film_corner'].copy()
gb['film_corner'][:, 0, :, 0] += 5.0
assert rows_of(result(gb))['a']['verdict'] == 'not told'
gb['meta'] = dict(gb['meta'], camera=dict(type='PERSP'))
gb['metas'] = [gb['meta']]
assert rows_of(result(gb))['a']['verdict'] == 'deviates'
a = rows_of(result(bent(passes(film=state(off=(3.0, 0.0))))))['a']      # what is seen of it 3 px from the data's, through the shot's own lens: a deviation of the picture
assert a['verdict'] == 'deviates' and a['ok'] is False and 2.9 < a['n'] <= 3.0 + 1e-9, a      # (the lag the proof allows brings it a little nearer)
assert rows_of(result(bent(inner())))['a']['verdict'] == 'not told' and rows_of(result(bent(inner(rigid=True))))['a']['verdict'] == 'not told'
for with_, word in ((True, 'not told'), (False, 'deviates')):      # what is seen of a thing away through this lens, and something beside the data on it: its boxes would
    gb = bent(passes(film=state(off=(3.0, 0.0))))          # have to tell its own motion from a change within it, and they were not brought through this lens
    gb['meta'] = dict(gb['meta'], members=inner()['meta']['members'], groups=inner()['meta']['groups'],
                      data=dict(gb['meta'].get('data') or {}, beside=inner()['meta']['data']['beside'] if with_ else []))
    gb['metas'] = [gb['meta']]
    r = rows_of(result(gb))['a']
    assert r['verdict'] == word and r['ok'] is (None if with_ else False) and 'within' not in r and (r.get('lens') == 'bent') == with_ \
        and ('not told from a change within itself' in r['why']) == with_, (with_, r)
cb = [r_ for r_ in [result(bent(keyed_lens(camera_led=True)))['link_a']['camera']]][0]
assert cb['verdict'] == 'not told' and cb['ok'] is None and cb['lens'] == 'bent', cb
st = truth.selftest(inner(off_d=0.0, of=(('A', 'shape keys'),)))      # the self-test judges the placing alone: the data read late moves A, which has a shape
assert st['ok'] is True and st['moved'] == 2 and st['caught'] == 2, st      # key beside the data on it, and D stands: there a box off its place is a deviation (the thing and its named part)
print('a thing that changes within itself beside the data: its own motion shown by the parts nothing else moves (or by its origins), a report with its size '
      'and no verdict; what the contract binds (a rider), an unexplained part, or a body whose other parts deviate stays a deviation')


# ---------------------------------------------------------------- the delivered pictures: the readings and their bands
rng = np.random.default_rng(5)


def series(n=120, amp=40.0, gain=1.0, shows=0, noise=0.05, one_off=(), rest=False, stops=False):
    """The rows link B keeps per picture for one body (frame, px, dx, dy, likeness in the best place, in the state's
    place, rim, likeness with the plain pictures of frames -2 -1 +1 +2, the place from two halves, the plain picture
    of its frame against those of the frame before and after) and the state's places."""
    f = np.arange(1, n + 1)
    S = np.stack([320 + amp * np.cos(0.15 * f), 180 + amp * np.sin(0.15 * f)], axis=1)
    if rest:
        S[:] = S[0]
    if stops:                                              # it moves on every other frame only
        S = S[(np.arange(n) // 2) * 2]
    d = (gain - 1.0) * (S - S.mean(axis=0)) + rng.normal(0, noise, (n, 2))
    v = np.zeros((n, 17))
    v[:, 0], v[:, 1], v[:, 2:4], v[:, 4], v[:, 5], v[:, 6] = f, 600, d, 0.96, 0.95, 0
    own, one, two = 0.95, 0.60, 0.35                       # how like the picture is to the plain picture of its own frame, of the next, of the one after
    like = {0: own, 1: one, 2: two}
    for j, k in enumerate((-2, -1, 1, 2)):
        v[:, 7 + j] = like[min(2, abs(k - shows))]          # `shows`: the pictures show the state of the frame so many frames away
    v[:, 5] = like[min(2, abs(shows))]
    for i in one_off:                                      # these pictures alone show the frame after
        v[i, 5], v[i, 7:11] = one, (two, two, own, one)
    v[:, 15] = v[:, 16] = 0.62                              # the state changes on both sides
    if rest:
        v[:, 7:11], v[:, 15:17] = own, 0.99
    if stops:                                              # as like the frame before (or after) as its own, by turns
        v[::2, 9], v[::2, 16] = own, 0.99
        v[1::2, 8], v[1::2, 15] = own, 0.99
    v[:, 11:13] = d + rng.normal(0, noise, (n, 2))
    v[:, 13:15] = d + rng.normal(0, noise, (n, 2))
    return v, {int(x): S[i] for i, x in enumerate(f)}


m = truth.moving(*series(), 1)
assert m['ok'] is True and m['size']['ok'] is True and m['moment']['ok'] is True, m
assert abs(m['size']['size'] - 1.0) < 0.02 and m['size']['band'] < 0.05 and abs(m['moment']['lag']) + m['moment']['band'] < truth.LATE, m
print('pictures: a right film: size %.3f +-%.3f, moment %+.2f +-%.2f frames' % (m['size']['size'], m['size']['band'], m['moment']['lag'], m['moment']['band']))
m = truth.moving(*series(gain=0.7), 1)
assert m['ok'] is False and m['size']['ok'] is False and abs(m['size']['size'] - 0.7) < 0.02, m
for gain, word in ((0.95, True), (1.05, True), (0.85, False), (1.15, False)):      # GAIN, with the band (three standard errors) inside or outside it
    m = truth.moving(*series(gain=gain), 1)
    assert m['size']['ok'] is word and m['size']['band'] < 0.02, (gain, m['size'])
m = truth.moving(*series(gain=0.9), 1)                      # on the limit: the band straddles it, nothing is said
assert m['size']['ok'] is None and m['size']['size'] - m['size']['band'] < truth.GAIN[0] < m['size']['size'] + m['size']['band'], m['size']
m = truth.moving(*series(gain=0.895, noise=0.2), 1)         # outside the limit by less than its band: not failed
assert m['size']['ok'] is None and 0.88 < m['size']['size'] < 0.9 < m['size']['size'] + m['size']['band'], m['size']


def beside(n, c):
    """The pictures show the state's motion and, on top, one the state does not have (c px)."""
    global rng
    rng = np.random.default_rng(7)
    v, sp = series(n=n, noise=0.02)
    extra = c * np.stack([np.cos(1.7 * v[:, 0]), np.sin(2.3 * v[:, 0])], axis=1)
    for cols in (slice(2, 4), slice(11, 13), slice(13, 15)):
        v[:, cols] += extra
    return truth.moving(v, sp, 1)['size']


m = beside(480, 1.5)
assert m['ok'] is True and 0.90 < m['agreement'] < 0.94, m  # agreement 0.92: the state's motion
m = beside(480, 2.2)
assert m['ok'] is False and 0.82 < m['agreement'] < 0.86 and 0.04 < m['band'] < 0.08 and 'not the state' in m['why'], m      # 0.84, the size known to 0.06: not the state's
m = beside(120, 2.2)
assert m['ok'] is None and 0.82 < m['agreement'] < 0.86 and 0.11 < m['band'] < 0.14, m       # the same over a quarter of the pictures: the size known to 0.12 only, not judged
rng = np.random.default_rng(5)
m = truth.moving(*series(amp=4.0, noise=0.3), 1)            # a size known to less than TELLS is not judged
assert m['size']['ok'] is None and 0.15 < m['size']['band'] < 0.3 and m['size']['reach'] > 7.9, m['size']
m = truth.moving(*series(amp=4.0, noise=0.1), 1)
assert m['size']['ok'] is True and 0.04 < m['size']['band'] < 0.09, m['size']
for amp, told in ((0.95, False), (1.05, True)):             # REACH: a place that ranges over 1.9 px, and over 2.1
    m = truth.moving(*series(amp=amp, noise=0.004), 1)
    assert ('size' in m['size']) is told and abs(m['size']['reach'] - 2 * amp) < 0.01 and (m['size']['ok'] is True) is told, (amp, m['size'])
rng = np.random.default_rng(11)                             # the band is three standard errors: the numbers of one fixed series
v11, s11 = series(amp=10.0, gain=0.95, noise=0.2)
m = truth.moving(v11, s11, 1)
x11, y11 = np.diff(s11_ := np.array([s11[k] for k in sorted(s11)]) + v11[:, 2:4], axis=0), np.diff(np.array([s11[k] for k in sorted(s11)]), axis=0)
x11, y11 = (x11 - x11.mean(axis=0)).ravel(), (y11 - y11.mean(axis=0)).ravel()
g11 = float((x11 * y11).sum() / (y11 * y11).sum())
se11 = float(np.sqrt(((x11 - g11 * y11) ** 2).sum() / (len(y11) - 1) / (y11 * y11).sum()))
assert abs(m['size']['size'] - g11) < 1e-9 and abs(m['size']['band'] - 3 * se11) < 1e-9 and 0.02 < 3 * se11 < 0.09, (m['size'], g11, se11)
lag_of = lambda a, b: 0.5 * (b - a) / (a + b)               # the likeness with the frame before (own - a) and after (own - b) gives this lag
for a, b, word in ((0.36, 0.04, True), (0.04, 0.36, True), (0.40, -0.036, False), (-0.036, 0.40, False)):      # LATE: 0.4 of a frame, and 0.6
    v, sp = series()
    v[:, 5], v[:, 8], v[:, 9] = 0.95, 0.95 - a, 0.95 - b
    m = truth.moving(v, sp, 1)
    assert m['moment']['ok'] is word and abs(abs(m['moment']['lag']) - abs(lag_of(a, b))) < 1e-6, (a, b, m['moment'])
for n_tell, due in ((11, False), (12, True)):               # the pictures that tell are counted: under a tenth of the 120 say nothing
    v, sp = series()
    v[n_tell:, 15:17] = 0.99
    assert (truth.moving(v, sp, 1)['moment'].get('due') is not False) is due, n_tell
v, sp = series(one_off=tuple(range(0, 120, 9)))             # 14 of 120 pictures show another frame: more than a tenth
assert truth.moving(v, sp, 1)['moment']['ok'] is False
for n_off, word in ((11, True), (14, False)):               # pictures 0.6 of a frame off without being clearly another frame's: a tenth of 120 may be
    v, sp = series()
    v[:n_off, 5], v[:n_off, 8], v[:n_off, 9] = 0.95, 0.95 - 0.40, 0.95 + 0.036
    m = truth.moving(v, sp, 1)
    assert m['moment']['ok'] is word and m['moment']['off'] == n_off and m['moment']['other'] == [], (n_off, m['moment'])
for near, word in ((0.35, True), (0.45, None)):             # the moment's band is three standard errors: twelve pictures tell, six at 0.05 of a frame and six at `near`
    v, sp = series()
    v[12:, 15:17] = 0.99
    v[:12, 5] = 0.95
    v[0:12:2, 8], v[0:12:2, 9] = 0.95 - 0.18, 0.95 - 0.22
    ab = {0.35: (0.06, 0.34), 0.45: (0.02, 0.38)}[near]
    v[1:12:2, 8], v[1:12:2, 9] = 0.95 - ab[0], 0.95 - ab[1]
    mo = truth.moving(v, sp, 1)['moment']
    med, mad = (0.05 + near) / 2, (near - 0.05) / 2
    assert mo['told'] == 12 and mo['off'] == 0 and abs(abs(mo['lag']) - med) < 1e-6 and abs(mo['band'] - 3 * 1.4826 * mad / np.sqrt(12)) < 1e-6, (near, mo)
    assert mo['ok'] is word and (med + mo['band'] < truth.LATE) is bool(word), (near, mo)      # 0.20 + 0.19 passes; 0.25 + 0.26 is not told (and is no failure)
rng = np.random.default_rng(5)
m = truth.moving(*series(shows=1), 1)
assert m['ok'] is False and m['moment']['ok'] is False and m['moment']['off'] == 120, m
m = truth.moving(*series(one_off=(50,)), 1)
assert m['ok'] is None and m['moment']['ok'] is None and m['moment']['other'] == [51], m
m = truth.moving(*series(one_off=(50, 90)), 1)
assert m['ok'] is False and m['moment']['other'] == [51, 91], m
lag2 = np.zeros(120, bool)                                  # the same two pictures, in their place only by the lag the proof allows:
lag2[[50, 90]] = True                                       # there the likeness in the state's own place is no evidence of another frame
m = truth.moving(*series(one_off=(50, 90)), 1, lag2)
assert m['moment']['ok'] is True and m['moment']['other'] == [], m
lag2[90] = False                                            # one of the two: one picture alone is not enough to say
m = truth.moving(*series(one_off=(50, 90)), 1, lag2)
assert m['moment']['ok'] is None and m['moment']['other'] == [91], m
m = truth.moving(*series(one_off=tuple(range(0, 120, 9))), 1, np.ones(120, bool))      # more than a tenth of the pictures at another moment fail as before
assert m['ok'] is False and m['moment']['ok'] is False, m
assert truth.by_lag([[1.5, 0.0], [0.6, 0.0], [1.5, 0.0], [0.0, 1.01]], [0.4, 0.1, 1.2, 1.0]).tolist() == [True, False, False, True]      # away at its own frame AND within B_TOL by the lag
m = truth.moving(*series(amp=0.6), 1)                       # a path 1.2 px wide: under REACH the size of a motion is not read from pictures
assert m['ok'] is None and m['size']['ok'] is None and m['size']['reach'] < truth.REACH, m
m = truth.moving(*series(rest=True), 1)
assert m['ok'] is True and m['moves'] is False, m          # at rest in the state: nothing is due, nothing is claimed
m = truth.moving(*series(stops=True), 1)
assert m['moment']['ok'] is not False, m                   # a thing that starts and stops: not "half a frame late"
print('pictures: 0.7 of the size and a frame late fail; one picture of another moment, and a motion under %.0f px, are not told' % truth.REACH)

yy, xx = np.mgrid[0:120, 0:160].astype(np.float64)
ref = sum(a * np.exp(-0.5 * ((xx - cx) ** 2 + (yy - cy) ** 2) / s ** 2) for a, cx, cy, s in rng.uniform([0.3, 20, 20, 2], [1, 140, 100, 6], (60, 4)))
mask = np.zeros(ref.shape, bool)
mask[30:90, 40:120] = True
pic = np.roll(np.roll(ref, 2, axis=0), 3, axis=1)
got = truth.find(pic, ref, mask, 6)
assert abs(got[0] - 3) < 0.2 and abs(got[1] - 2) < 0.2 and got[2] > 0.95 and not got[4], got
got = truth.find(np.roll(ref, 6, axis=1), ref, mask, 6)
assert got[4], got                                         # the best place is the last one looked at: no place
print('pictures: a shift of (3, 2) px is found; the rim of the search is not a place')
e, found, there, away = truth.placed(np.array([[0.8, 0.0], [1.5, 0.0], [1.5, 0.0], [0.2, 0.0], [1.5, 0.0]]), np.array([0.9, 0.9, 0.9, 0.4, 0.9]),
                                     np.array([0.8, 0.8, 0.87, 0.3, 0.8]), np.array([0, 0, 0, 0, 1]))
assert truth.B_TOL == 1.0 and truth.B_ALIKE == 0.5 and truth.B_GAIN == 0.05
assert list(found) == [True, True, True, False, False], found                 # alike enough, and not on the rim of the search
assert list(there) == [True, False, True, False, False], there                # within B_TOL, or as alike in the state's own place
assert list(away) == [False, True, False, False, False], away                 # elsewhere, and clearly more alike there
pan = np.stack([100.0 + np.arange(60.0), np.full(60, 50.0)], axis=1)          # the camera moves the picture by 1 px a frame
fr = np.arange(1, 61)
c = truth.camera_shown(pan, fr, list(fr), 0.2)
assert c['moves'] is True and c['told'] is True and abs(c['step'] - 1.0) < 1e-9, c
assert truth.camera_shown(pan, fr, list(fr), 0.8)['told'] is False            # 0.8 px could hide a moment more than LATE frames off
assert truth.camera_shown(100.0 + 0.3 * np.stack([np.sin(fr), np.cos(fr)], axis=1), fr, list(fr), 0.2)['told'] is False      # a tremble under REACH
assert truth.camera_shown(np.full((60, 2), 80.0), fr, list(fr), 0.2)['told'] is None                                         # the camera does not move the picture
swing = lambda amp: 100.0 + amp * np.stack([np.sin(2.0 * fr), np.zeros(60)], axis=1)
c = truth.camera_shown(swing(0.9), fr, list(fr), 0.05)      # 1.1 px a frame over 1.8 px: under REACH the size is not told, however near the scene lies
assert c['told'] is False and 1.7 < c['range'] < 1.9 and c['step'] > 1.0, c
c = truth.camera_shown(swing(1.5), fr, list(fr), 0.3)       # over 3.0 px with the scene 0.3 px off: the size to 0.2 only
assert c['told'] is False and 2.9 < c['range'] < 3.1, c
assert truth.camera_shown(swing(1.5), fr, list(fr), 0.1)['told'] is True
shown = [dict(body='a', ok=True, frames=40, verdict='shown where the state has it'), dict(body='b', ok=None, frames=40, verdict='shown in its place, its motion not told')]
scene = dict(ok=True, verdict='shown where the state has it', camera=dict(told=None))
assert truth.sum_b(shown[:1], scene)[0] == 'verified' and truth.sum_b(shown, scene)[0] == 'cannot be told'
assert truth.sum_b(shown[:1], dict(scene, camera=dict(told=False, why='made up')))[0] == 'cannot be told'
assert truth.sum_b(shown[:1] + [dict(body='c', ok=None, frames=0, verdict='cannot be told')], scene)[0] == 'verified'      # never in the picture: nothing to show
print('pictures: the placing rule, the camera\'s motion and the summary: a pass only where everything in the picture was told')


# ---------------------------------------------------------------- the record
G0 = passes()
rec = truth.record(with_b(result(G0)), G0['meta'], 'S1', shot_frames=F)
by = {r['what']: r for r in rec['rows']}
assert rec['kind'] == 'truth' and rec['ok'] is True and rec['open'] is False and rec['judges'] is True, rec['says']
assert set(by) == {'target NAMED_a', 'target NAMED_free', 'body b', 'body c'}, sorted(by)
assert by['target NAMED_a']['verdict'] == 'faithful' and by['target NAMED_a']['frames'] == F and by['target NAMED_a']['shown_ok'] is True
assert by['target NAMED_free']['verdict'] == 'not led by the data' and by['target NAMED_free']['led'] is False
assert by['body c']['verdict'] == 'too occluded to tell' and by['body c']['ok'] is None
for why, r2 in (('no self-test', truth.record(with_b(result(passes(teeth=False))), G0['meta'], 'S1', shot_frames=F)),
                ('part of the shot', truth.record(with_b(result(G0)), G0['meta'], 'S1', shot_frames=F + 12)),
                ('a named thing untold', truth.record(with_b(result(passes(parts=dict(NAMED_a=['A'], NAMED_c=['C'])))),
                                                      passes(parts=dict(NAMED_a=['A'], NAMED_c=['C']))['meta'], 'S1', shot_frames=F)),
                ('a named thing whose motion the pictures do not tell',
                 truth.record(with_b(result(G0), a=dict(verdict='shown in its place, its motion not told', ok=None)), G0['meta'], 'S1', shot_frames=F)),
                ('one named thing earned and another whose motion the pictures do not tell',
                 truth.record(with_b(result(passes(parts=dict(NAMED_a=['A'], NAMED_b=['B']))), b=dict(verdict='shown in its place, its motion not told', ok=None)),
                              passes(parts=dict(NAMED_a=['A'], NAMED_b=['B']))['meta'], 'S1', shot_frames=F)),
                ('no pictures held against the render', truth.record(result(G0), G0['meta'], 'S1', shot_frames=F)),
                ('no named thing the data moves', truth.record(with_b(result(passes(parts=dict(NAMED_free=['D'])))), passes(parts=dict(NAMED_free=['D']))['meta'], 'S1', shot_frames=F))):
    assert r2['ok'] is None and r2['open'] is True and 'NO VERDICT' in r2['says'] and r2['needs'], (why, r2['says'], r2.get('needs'))
G = passes()                                               # a self-test that was asked for and made no frame: not a pass, not a failure
for key in [k_ for k_ in G if k_.startswith('teeth_')]:
    G[key] = np.full_like(G[key], np.nan)
st = truth.selftest(G)
assert st['ok'] is None and st['frames'] == [] and st['why'] == 'no frame of the self-test was made', st
r2 = truth.record(with_b(result(G)), G['meta'], 'S1', shot_frames=F)
assert r2['selftest']['ok'] is None and r2['ok'] is None and r2['open'] is True and 'NO VERDICT' in r2['says'], r2['says']
G = passes()                                               # a self-test that had nothing to show: the data read "late" by nothing
on, same = np.arange(F) % 8 == 3, state()
for key, a in (('n', same['n']), ('cx', same['cx']), ('cy', same['cy']), ('cov', same['n']), ('ccx', same['cx']), ('ccy', same['cy']), ('an', same['an']), ('corner', same['corner'])):
    G['teeth_' + key] = np.where(on.reshape((F,) + (1,) * (a.ndim - 1)), a, np.nan)
r2 = truth.record(with_b(result(G)), G['meta'], 'S1', shot_frames=F)
assert r2['selftest']['ok'] is None and r2['ok'] is None and r2['open'] is True, r2['says']
for teeth, word in ((dict(ok=True, why='made up'), True), (dict(ok=False, why='made up'), None), (dict(ok=None, why='made up'), None), (None, None), ({}, None)):
    r2 = truth.record(dict(with_b(result(G0)), selftest=teeth), G0['meta'], 'S1', shot_frames=F)
    assert r2['ok'] is word and r2['open'] is (word is None), (teeth, r2['says'])
assert truth.record(with_b(res_blunt), G0['meta'], 'S1', shot_frames=F)['ok'] is None      # a self-test that failed: no pass
r2 = with_b(result(G0))
r2['link_b']['scene'] = dict(r2['link_b']['scene'], ok=False, verdict='shown away from where the state has it')
assert truth.record(r2, G0['meta'], 'S1', shot_frames=F)['ok'] is False                    # the standing scene away in the delivered pictures
r2 = truth.record(with_b(result(G0), b=dict(verdict='shown at another moment', ok=False, n=1.0)), G0['meta'], 'S1', shot_frames=F)
assert r2['ok'] is False                                                                   # a body that is no named thing can fail the shot
r2 = truth.record(with_b(result(G0), b=dict(verdict='shown in its place, its motion not told', ok=None)), G0['meta'], 'S1', shot_frames=F)
assert r2['ok'] is True                                                                    # and blocks nothing when it is not told
assert truth.record(with_b(result(G0)), G0['meta'], 'S1', shot_frames=F - 1)['ok'] is True and truth.record(with_b(result(G0)), G0['meta'], 'S1', shot_frames=F + 1)['ok'] is None
bad = truth.record(with_b(res_off), G0['meta'], 'S1', shot_frames=F)
assert bad['ok'] is False and 'deviates by 2.00 px' in bad['says'], bad['says']
assert bad['reach'] == 'shot' and [r for r in bad['rows'] if r['what'] == 'target NAMED_a'][0]['reach'] == 'shot', bad
assert [r for r in rec['rows'] if r['what'] == 'body c'][0]['needs'], rec['rows']
away = truth.record(with_b(result(G0), a=dict(verdict='shown at another moment', ok=False, n=1.0)), G0['meta'], 'S1', shot_frames=F)
assert away['ok'] is False, away['says']
rep = truth.record(with_b(result(G0)), G0['meta'], 'S1', judge=False, shot_frames=F)
assert rep['ok'] is None and rep['open'] is False and rep['judges'] is False and rep['would'] == 'as expected', rep
print('record: as expected only when the named things earn it; no self-test or one with nothing to show, part of a shot, a named thing untold or not shown, '
      'no named thing give NO VERDICT with what is needed; a failed row names its reach; report judges nothing')


# the camera: a named thing of every shot the data leads it in
def led_cam(**data):
    G = passes()
    G['meta'] = dict(G['meta'], data=dict(camera_led=True, **data), camera=dict(type='PERSP', lens=50.0, sensor_width=36.0))
    G['metas'] = [G['meta']]
    G['film_an_cam'] = G['data_an_cam'] = np.tile(np.eye(4).ravel(), (F, K, 1))
    G['data_set'] = np.zeros((F, 5))
    return G


def scene_b(res, **camera):
    res = with_b(res)
    res['link_b']['scene'] = dict(res['link_b']['scene'], camera=camera)
    return res


def crow_of(r):
    return [x for x in r['rows'] if x['what'] == 'camera'][0]


GL = led_cam()
r2 = truth.record(scene_b(result(GL), told=True), GL['meta'], 'S1', shot_frames=F)          # in the render where the data puts it, and the pictures tell its motion
assert r2['ok'] is True and crow_of(r2)['led'] is True and crow_of(r2)['ok'] is True and crow_of(r2)['shown_ok'] is True, r2['says']
r2 = truth.record(scene_b(result(GL), told=None), GL['meta'], 'S1', shot_frames=F)          # it does not move the picture: the standing scene in its place says it
assert r2['ok'] is True and crow_of(r2)['shown_ok'] is True, r2['says']
r2 = truth.record(scene_b(result(GL), told=False, why='made up'), GL['meta'], 'S1', shot_frames=F)      # its motion in the pictures is not told: unshown
assert r2['ok'] is None and r2['open'] is True and 'NO VERDICT' in r2['says'] and 'camera (shown in its place, its motion not told)' in r2['says'], r2['says']
assert crow_of(r2)['shown_ok'] is None and 'camera move' in r2['needs'] and 'exact' in r2['needs'], r2['needs']
GN = led_cam()
GN['data_set'] = np.full((F, 5), np.nan)                    # nothing was kept to hold it by: owed
r2 = truth.record(scene_b(result(GN), told=True), GN['meta'], 'S1', shot_frames=F)
assert r2['ok'] is None and r2['open'] is True and 'could not be told: camera' in r2['says'] and 'stand still' in r2['needs'], (r2['says'], r2['needs'])
GP = led_cam()
GP['data_set'][10:20, 0] = 0.75                             # in the file it is not where the data puts it: the shot fails by its camera
r2 = truth.record(scene_b(result(GP), told=True), GP['meta'], 'S1', shot_frames=F)
assert r2['ok'] is False and crow_of(r2)['ok'] is False and crow_of(r2)['reach'] == 'shot', r2['says']
for noise in ('bound', False):                              # a contract that leaves the camera to its author: the camera neither owes nor fails
    for G_, told in ((led_cam(no_noise=noise), False), (GN_ := led_cam(no_noise=noise), True), (led_cam(no_noise=noise), True)):
        if G_ is GN_:
            G_['data_set'] = np.full((F, 5), np.nan)
        r2 = truth.record(scene_b(result(G_), told=told, why='made up'), G_['meta'], 'S1', shot_frames=F)
        assert r2['ok'] is True and crow_of(r2)['allowed'] == SAYS[noise] and 'needs' not in crow_of(r2), (noise, told, r2['says'])
    GA = led_cam(no_noise=noise)
    GA['data_set'][10:20, 0] = 0.75
    r2 = truth.record(scene_b(result(GA), told=True), GA['meta'], 'S1', shot_frames=F)
    assert r2['ok'] is True and crow_of(r2)['verdict'] == 'the author\'s' and crow_of(r2)['ok'] is None and 'reach' not in crow_of(r2), (noise, r2['says'])
def cam_moves(late):
    """A camera the data leads that moves steadily to the side; the file's shows the data's of `late` frames after."""
    G = led_cam()
    f = np.arange(1, F + 1, dtype=np.float64)

    def mats(t):
        m = np.tile(np.eye(4), (len(t), 1, 1))
        m[:, 0, 3] = 0.05 * t
        return m.reshape(len(t), 16)
    G['film_an_cam'] = np.stack([mats(f + late + s) for s in SUBS], axis=1)
    G['data_an_cam'] = np.stack([mats(f + s) for s in SUBS], axis=1)
    X = (G['film_an_cam'][0, K0].reshape(4, 4) @ np.array([0.0, 0.0, -5.0, 1.0]))[:3]
    G['data_set'] = np.zeros((F, 5))
    G['data_set'][:, :2] = -(truth.through(G['film_an_cam'][:, K0], X, G['meta']) - truth.through(G['data_an_cam'][:, K0], X, G['meta']))
    G['data_set'][:, 4] = 9
    return G


for late, word in ((0.4, True), (-0.4, True), (0.5, False), (-0.5, False), (0.6, False)):      # the proof's limit holds for the camera as for a thing
    GC = cam_moves(late)
    c2 = result(GC)['link_a']['camera']
    assert (c2['verdict'] == 'faithful') is word and (word or c2['ok'] is False) and c2['moment']['max'] < (truth.TOL if abs(late) <= 0.5 else 9.0), (late, c2)
    assert (abs(late) == 0.5) == bool(c2.get('lag_limit')) and (abs(late) != 0.5 or 'another moment' in c2['why']), (late, c2)
    r2 = truth.record(scene_b(result(GC), told=True), GC['meta'], 'S1', shot_frames=F)
    assert r2['ok'] is word and crow_of(r2)['ok'] is word, (late, r2['says'])
# A lens that a channel leads, on a camera whose place no channel leads (a zoom in the data): the lens is the data's in the file and
# in the data alone, so it is no move of the file's own; the file's lens is held against the data's at every frame.


def lens_cam(film, data, led=True):
    G = passes()
    G['meta'] = dict(G['meta'], data=dict(camera_led=False, optics=dict(led=led, as_the_file=False, held=[35.0, 0.0, 0.0, 6.0])), camera=dict(type='PERSP', lens=35.0, sensor_width=36.0))
    G['metas'] = [G['meta']]
    G['film_an_cam'] = G['data_an_cam'] = np.tile(np.eye(4).ravel(), (F, K, 1))
    f = np.arange(1, F + 1, dtype=np.float64)
    opt = lambda mm: np.stack([np.stack([mm(f + s), 0 * f, 0 * f, 6.0 + 0 * f], axis=1) for s in SUBS], axis=1)
    G['film_optics'], G['data_optics'] = opt(film), opt(data)
    return G


zoom = lambda t: 35.0 + 15.0 * (np.asarray(t, np.float64) - 1.0) / (F - 1.0)
GZ = lens_cam(zoom, zoom)
cz = result(GZ)['link_a']['camera']
assert cz['verdict'] == 'not told' and cz['ok'] is None and not cz.get('owes') and cz['moves'] is False and cz['optics']['led'] is True and cz['optics']['px']['max'] == 0.0 \
    and 'a channel leads its lens' in cz['why'] and abs(cz['optics']['lens'][0] - 35.0) < 1e-6 and abs(cz['optics']['lens'][1] - 50.0) < 1e-6, cz
r2 = truth.record(result(GZ), GZ['meta'], 'S1', shot_frames=F)
assert r2['ok'] is not False and not [x for x in r2['rows'] if x['what'] == 'camera'], r2['says']      # no row of its own: it is no named thing, it owes nothing and fails nothing
for gain, bad in ((1.001, False), (0.999, False), (1.002, True), (0.998, True), (1.05, True)):      # half the picture's diagonal is 367 px: 0.1 % of the lens is 0.37 px at the corner
    GZ = lens_cam(lambda t: gain * zoom(t), zoom)
    cz = result(GZ)['link_a']['camera']
    assert (cz['verdict'] == 'deviates' and cz['ok'] is False) is bad and abs(cz['optics']['px']['max'] - abs(gain - 1.0) * 0.5 * np.hypot(640, 360)) < 1e-3, (gain, cz)
    r2 = truth.record(result(GZ), GZ['meta'], 'S1', shot_frames=F)
    assert (r2['ok'] is False) is bad and (not bad or ('the lens is not the data\'s' in cz['why'] and crow_of(r2)['ok'] is False and crow_of(r2)['reach'] == 'shot')), (gain, r2['says'])
GZ = lens_cam(zoom, lambda t: 35.0 + 0 * np.asarray(t, np.float64), led=False)      # no channel leads the lens and the file moves it: beside the data, as before
cz = result(GZ)['link_a']['camera']
assert cz['verdict'] == 'moved beside the data' and cz.get('owes') is True and 'optics' not in cz, cz
GZ = lens_cam(zoom, zoom)                                   # the lens is the data's, and the file moves the camera's place by itself: that is beside the data
GZ['film_an_cam'] = GZ['film_an_cam'].copy()
GZ['film_an_cam'][:, :, 3] = 0.01 * np.arange(F)[:, None]
cz = result(GZ)['link_a']['camera']
assert cz['verdict'] == 'moved beside the data' and cz.get('owes') is True, cz
print('lens: a lens that a channel leads is the data\'s; the file\'s is held against the data\'s at every frame, on a camera whose place no channel leads too')
GO = led_cam()                                              # the camera alone can earn the pass where the contract names nothing else the data moves
GO['meta'] = dict(GO['meta'], parts=dict(NAMED_free=['D']))
GO['metas'] = [GO['meta']]
assert truth.record(scene_b(result(GO), told=True), GO['meta'], 'S1', shot_frames=F)['ok'] is True
assert truth.record(scene_b(result(GO), told=False, why='made up'), GO['meta'], 'S1', shot_frames=F)['ok'] is None
print('record: a camera the data leads is a named thing: not told in the render or its motion not told by the pictures gives NO VERDICT; '
      'a contract that leaves the camera to its author holds nothing against it')

# ---------------------------------------------------------------- wrong films that passed on an earlier version (the bench's ten cells and the six inputs of its point 2)
# 1. bodies that look the same, bound to each other's data in the pictures (fastsmall marked wrongbind at P; swarm wrongbind at P)
pic3 = np.full((120, 160), 0.2)
idx3 = np.zeros((120, 160), np.int64)
stripes = 0.6 + 0.15 * (np.arange(16)[:, None] % 4 < 2) * np.ones((1, 16))
for k, (y, x, tex) in enumerate(((30, 30, stripes), (30, 100, stripes), (80, 60, 0.05 + 0.03 * (np.arange(16)[None, :] % 4 < 2) * np.ones((16, 1)))), 1):
    pic3[y:y + 16, x:x + 16] = tex                          # a and b: the same bright body twice; c: a dark one of the same outline
    idx3[y:y + 16, x:x + 16] = k
ids3 = [('a', np.array([1])), ('b', np.array([2])), ('c', np.array([3]))]
la = {(g, h): (c, nearer) for g, h, c, nearer in truth.look_alikes(pic3, idx3, ids3, 3)}
assert la[('a', 'b')][0] > 0.99 and la[('b', 'a')][0] > 0.99 and la[('a', 'c')][0] < truth.B_ALIKE and la[('c', 'a')][0] < truth.B_ALIKE and la[('c', 'b')][0] < truth.B_ALIKE, la
assert all(v[1] is None for v in la.values()), la          # no delivered picture: nothing is said of the tones
# a thing and a named part of it are one thing: they are not held against each other (a whole and its part cannot be bound to each other's data)
la2 = {(g, h) for g, h, _c, _n in truth.look_alikes(pic3, idx3, [('a', np.array([1])), ('part of a', np.array([1])), ('b', np.array([2])), ('c', np.array([3]))], 3)}
assert ('a', 'part of a') not in la2 and ('part of a', 'a') not in la2 and ('part of a', 'b') in la2 and ('a', 'b') in la2, la2
shown_row = lambda: dict(body='a', verdict='shown where the state has it', ok=True, n=0.2, why='made up')
r = truth.alikes(shown_row(), dict(b=[0.97, 0.99, 0.98], c=[0.1, 0.2, 0.1]))
assert r['ok'] is None and r['verdict'] == 'shown in its place, not told from b' and r['twin'] == dict(body='b', alike=0.99, pictures=3, apart=None, usual=0.98), r
assert 'likeness 0.99 in the most alike of 3 pictures, 0.98 in the usual one, and 0.50 counts as found' in r['why'], r['why']
for level, ok in ((truth.B_ALIKE, None), (truth.B_ALIKE - 0.01, True)):      # as like as what counts as found: not told apart; less: told
    assert truth.alikes(shown_row(), dict(b=[level] * 3))['ok'] is ok, level
    # the largest likeness over the pictures counts: the other is shown in its own pose, and bound to this body's data it takes this body's
    r = truth.alikes(shown_row(), dict(b=[0.1, level, 0.2, 0.1, 0.15]))
    assert r['ok'] is ok and r['twin']['alike'] == level and r['twin']['usual'] == 0.15, (level, r)
assert truth.alikes(shown_row(), dict(b=[0.47] * 23 + [0.88]))['ok'] is None and truth.alikes(shown_row(), dict(b=[0.47] * 24))['ok'] is True      # (the numbers of the measured films)
# two that look alike are told apart by their tones: in nine of ten pictures the tone under the outline is nearer its own than the other's
for said, ok in (([True] * 9 + [False], True), ([True] * 8 + [False] * 2, None), ([True] * 2, None), ([True] * 3, True), ([False] * 10, None), ([None] * 10, None),
                 ([True] * 9 + [False] + [None] * 5, True)):
    r = truth.alikes(shown_row(), dict(b=[(0.9, x) for x in said]))
    assert r['ok'] is ok and r['twin']['body'] == 'b', (said, r)
r = truth.alikes(shown_row(), dict(b=[(0.9, True)] * 10, c=[(0.8, False)] * 10))      # told from one and not from the other: not told
assert r['ok'] is None and r['twin']['body'] == 'c' and r['twin']['apart'] == 0.0, r
r = truth.alikes(shown_row(), dict(b=[(0.9, True)] * 10, c=[(0.2, False)] * 10))      # the other does not look like it at all: its tones do not matter
assert r['ok'] is True and r['twin'] == dict(body='b', alike=0.9, pictures=10, apart=1.0, usual=0.9), r
# a tone tells two bodies apart only where their surfaces differ in the file: of one surface, they differ by the light of their places
r = truth.alikes(shown_row(), dict(b=[(0.9, True)] * 10), None, ['b'])
assert r['ok'] is None and r['twin'] == dict(body='b', alike=0.9, pictures=10, apart=None, usual=0.9) and 'the two have the same surface in the file, so no tone tells them apart' in r['why'], r
assert truth.alikes(shown_row(), dict(b=[(0.9, True)] * 10), None, ['c'])['ok'] is True and truth.alikes(shown_row(), dict(b=[(0.9, True)] * 10), None, [])['ok'] is True
assert truth.alikes(shown_row(), dict(b=[(0.2, True)] * 10), None, ['b'])['ok'] is True      # unlike it in every picture: told, whatever the surfaces
r = truth.alikes(shown_row(), dict(b=[(0.9, True)] * 10, c=[(0.8, True)] * 10), None, ['c'])      # told from the one of another surface by its tone, not from the one of its own
assert r['ok'] is None and r['twin']['body'] == 'c' and r['twin']['apart'] is None, r
LOOK_S = dict(A=['s1', 'm1', 'k'], A2=['s2', 'm2', 'k'], B=['s3', 'm2', 'k'], C=['s1', 'm3', 'k'], D=['s1', 'm1', 'k'])
meta_s = lambda look, **mem: dict(members=mem, bodies=sorted(mem), parts={}, data=dict(look=look))
assert truth.same_surface(meta_s(LOOK_S, a=['A'], b=['B'], c=['C'], d=['D'])) == dict(a=['d'], b=[], c=[], d=['a'])
assert truth.same_surface(meta_s(LOOK_S, a=['A', 'A2'], b=['B'], c=['C'])) == dict(a=['b'], b=['a'], c=[])      # one object of the one has the surface of the other
assert truth.same_surface(meta_s({k_: v_ for k_, v_ in LOOK_S.items() if k_ != 'C'}, a=['A'], b=['B'], c=['C'])) == dict(a=['c'], b=['c'], c=['a', 'b'])      # no record of one: no tone tells it from any
assert truth.same_surface(dict(members=dict(a=['A'], b=['B']), bodies=['a', 'b'], parts={})) == dict(a=['b'], b=['a'])
assert truth.same_surface(meta_s({k_: v_ for k_, v_ in LOOK_S.items() if k_ != 'A2'}, a=['A', 'A2'], b=['B'], c=['C'])) == dict(a=['b', 'c'], b=['a'], c=['a'])      # one object of a body not read: the body is not read
# how a picture shows the plain picture's tones (grade), read off the standing scene; nothing is said beyond what the scene shows
tones3 = np.tile(np.linspace(0.2, 0.8, 160)[None, :], (120, 1))
g3 = truth.grade(0.5 * tones3 + 0.1, tones3, np.ones((120, 160), bool))
assert abs(truth.graded(g3, [0.3, 0.5, 0.7]) - 0.35) < 0.01 and truth.graded(g3, [0.05, 0.5]) is None and truth.graded(g3, [0.95]) is None and truth.graded(None, [0.5]) is None, g3
assert truth.graded(g3, [0.5] * 19 + [0.95]) is not None and truth.graded(g3, [0.5] * 9 + [0.95]) is None      # a tenth of the tones beyond the scene's: not said
assert truth.grade(tones3, tones3, np.zeros((120, 160), bool)) is None and truth.grade(np.full((120, 160), 0.5), np.full((120, 160), 0.5), np.ones((120, 160), bool)) is None
sm3 = truth.smooth(np.pad(np.ones((1, 1)), 3))
assert abs(sm3.sum() - 1.0) < 1e-6 and abs(sm3[3, 3] - 1 / 9.0) < 1e-6 and abs(sm3[2, 4] - 1 / 9.0) < 1e-6 and sm3[1, 3] == 0.0, sm3
# the row's own scatter: how far one picture must differ to speak against the thing
assert truth.clear([0.9] * 7, [True] * 7) == (None, truth.B_GAIN)
u3, bar3 = truth.clear([0.97, 0.98, 0.96, 0.97, 0.97, 0.98, 0.96, 0.97, 0.2], [True] * 8 + [False])
assert abs(u3 - 0.97) < 1e-9 and bar3 == truth.B_GAIN, (u3, bar3)
u3, bar3 = truth.clear([0.6, 0.9] * 6, [True] * 12)
assert abs(u3 - 0.75) < 1e-9 and abs(bar3 - truth.SURE * 1.4826 * 0.15) < 1e-9 and truth.SURE == 3.0, (u3, bar3)
halves3 = lambda *h: np.array([[0.0] * 11 + list(h) + [0.0, 0.0]])
assert truth.sure(halves3(0.2, 0.0, -0.2, 0.0))[0] and truth.sure(halves3(0.5, 0.0, -0.5, 0.0))[0] and not truth.sure(halves3(0.6, 0.0, -0.5, 0.0))[0] \
    and not truth.sure(halves3(np.nan, np.nan, np.nan, np.nan))[0]


# ---------------------------------------------------------------- the picture link on made-up pictures (every picture through _b_one)
H3, W3, N3 = 180, 240, 12


def soft3(a_, n_):
    k_ = np.ones(n_) / n_
    a_ = np.apply_along_axis(lambda v_: np.convolve(np.pad(v_, n_, mode='wrap'), k_, mode='same')[n_:-n_], 0, a_)
    return np.apply_along_axis(lambda v_: np.convolve(np.pad(v_, n_, mode='wrap'), k_, mode='same')[n_:-n_], 1, a_)


tex3 = soft3(soft3(np.random.default_rng(7).normal(size=(H3, W3)), 21), 21)
BACK3 = np.clip(0.45 + 0.15 * (tex3 - tex3.mean()) / tex3.std(), 0.05, 0.95)      # a backdrop of broad tones
BLOCK3 = 0.40 + 0.08 * np.where(np.add.outer(np.arange(16) // 8, np.arange(16) // 8) % 2, 1.0, -1.0)      # a and b: the same square of four fields
OTHER3 = 0.50 + 0.12 * np.where(np.arange(16)[:, None] // 8 % 2, 1.0, -1.0) * np.ones((1, 16))             # c: two bars
G3 = dict(meta=dict(members=dict(a=['A'], b=['B'], c=['C']), bodies=['a', 'b', 'c'], parts={},
                    data=dict(look=dict(A=['sa', 'ma', 'k'], B=['sb', 'mb', 'k'], C=['sc', 'mc', 'k']))),      # three things, each with a surface of its own in the file
          names=['A', 'B', 'C'], frames=np.arange(1, N3 + 1))
AT3 = lambda k_: dict(a=(40, 40 + 2 * k_), b=(100, 150 + 2 * k_), c=(140, 60 + 3 * k_))


def world3(mark=0.0, swap=False):
    """N3 plain pictures as a display shows them, and whose pixel is whose: a and b the same square (b `mark` brighter),
    c another; swap: a and b stand in each other's place."""
    pics, idx = np.zeros((N3, H3, W3)), np.zeros((N3, H3, W3), np.int64)
    for k_ in range(N3):
        pics[k_] = BACK3
        for i_, g_ in enumerate('abc'):
            y_, x_ = AT3(k_)[g_]
            looks = dict(a=BLOCK3, b=BLOCK3 + mark, c=OTHER3)[dict(a='b', b='a').get(g_, g_) if swap else g_]
            pics[k_, y_:y_ + 16, x_:x_ + 16] = looks
            idx[k_, y_:y_ + 16, x_:x_ + 16] = i_ + 1
    return pics, idx


def read3(plain, shown):
    """link_b: the plain pictures `plain` (with their index) held against the delivered pictures `shown`."""
    old = truth.read_gray
    truth.read_gray = lambda path, ff: shown[path - 1].astype(np.float32)
    try:
        rows, sc = truth.link_b(G3, np.arange(1, N3 + 1), dict(idx=plain[1].astype(np.uint16), ref=(plain[0] ** 2.2).astype(np.float32)),
                                {f_: f_ for f_ in range(1, N3 + 1)}, None)
    finally:
        truth.read_gray = old
    return {r_['body']: r_ for r_ in rows}, sc


W0, WM = world3(), world3(mark=0.12)
rows, sc = read3(W0, W0[0])                                 # the right film, a and b alike in every way: which is which is not told; c is
assert rows['c']['ok'] is True and rows['c']['verdict'] == 'shown where the state has it' and sc['ok'] is True, (rows['c'], sc['why'])
assert rows['a']['ok'] is None and rows['a']['verdict'] == 'shown in its place, not told from b' and rows['b']['verdict'] == 'shown in its place, not told from a', rows
assert rows['a']['twin']['alike'] > 0.9 and rows['a']['twin']['apart'] == 0.0 and rows['a']['twin']['pictures'] == 3, rows['a']['twin']
rows, sc = read3(WM, WM[0])                                 # b has a tone of its own: the right film tells them apart
assert rows['a']['ok'] is True and rows['b']['ok'] is True and rows['c']['ok'] is True, rows
assert rows['a']['twin']['alike'] >= truth.B_ALIKE and rows['a']['twin']['apart'] == 1.0 and rows['b']['twin']['apart'] == 1.0, (rows['a']['twin'], rows['b']['twin'])
kept3 = G3['meta']
for look3 in (dict(A=['sa', 'ma', 'k'], B=['sb', 'ma', 'k'], C=['sc', 'mc', 'k']), None):      # the two of ONE surface in the file, or no record of it: their tones are the light's, they tell nothing
    G3['meta'] = dict(kept3, data=dict(look=look3) if look3 else {})
    rows, sc = read3(WM, WM[0])
    assert rows['a']['ok'] is None and rows['b']['ok'] is None and rows['a']['twin']['apart'] is None and 'the same surface in the file' in rows['a']['why'], rows['a']
    assert rows['c']['ok'] is (True if look3 else None), rows['c']
G3['meta'] = kept3
rows, sc = read3(WM, world3(mark=0.12, swap=True)[0])       # the film of a file in which the two are bound to each other's data: each outline is found, no row passes
assert rows['a']['there'] == N3 and rows['b']['there'] == N3 and rows['a']['ok'] is None and rows['b']['ok'] is None, rows
assert rows['a']['verdict'] == 'shown in its place, not told from b' and rows['a']['twin']['apart'] == 0.0 and rows['c']['ok'] is True, rows['a']
# Two of the same thing in the file (the passes say what every thing is: its shape, its surface, the kinds of its channels). Bound to
# each other's data they give the same film, so which of them is shown where is not told by any picture and makes no difference to
# the film: they are read as a class. Every one of the class shown at its data's place: the rows pass, and say that.


def posed3():
    pics, idx = W0[0].copy(), W0[1].copy()
    for k_ in range(N3):
        y_, x_ = AT3(k_)['b']
        pics[k_, y_:y_ + 16, x_:x_ + 16] = OTHER3.T * 0.8 + 0.1 * BLOCK3      # b in another pose and another light: at this moment another side of it shows, in other tones
    return pics, idx


def gone3(g_):
    pics = W0[0].copy()
    for k_ in range(N3):
        y_, x_ = AT3(k_)[g_]
        pics[k_, y_:y_ + 16, x_:x_ + 16] = BACK3[y_:y_ + 16, x_:x_ + 16]     # the thing is not in the delivered pictures: the backdrop stands in its place
    return pics


WP = posed3()
LOOK3 = dict(A=['s1', 'm1', 'k1'], B=['s1', 'm1', 'k1'], C=['s2', 'm3', 'k1'])
old3 = G3['meta']
try:
    G3['meta'] = dict(old3, data=dict(look=LOOK3))
    assert truth.same_things(G3['meta']) == dict(a=['b'], b=['a'])
    for plain3 in (W0, WP):                                 # alike at every moment, or in different poses: the right film (and the film of the file with a and b bound to each other's data)
        rows, sc = read3(plain3, plain3[0])
        assert rows['a']['ok'] is True and rows['b']['ok'] is True and rows['c']['ok'] is True and sc['ok'] is True, rows
        assert rows['a']['verdict'] == 'shown where the state has it' and rows['a']['twin'] == dict(body='b', same='the file', others=1, not_shown=[]) \
            and rows['a']['why'].startswith('one of {a, b}: shown in its place; not told from b') and 'the film is the same either way' in rows['a']['why'] and rows['a']['there'] == N3, rows['a']
        assert 'twin' not in rows['c'] or rows['c']['twin'].get('same') != 'the file', rows['c']
    rows, sc = read3(W0, gone3('b'))                        # one of the class is not shown where the data has one: its row fails, and the other's does not pass
    assert rows['b']['ok'] is False and 'twin' not in rows['b'] and rows['c']['ok'] is True, rows['b']
    assert rows['a']['ok'] is None and rows['a']['verdict'] == 'shown in its place, not told from b' and rows['a']['twin']['not_shown'] == ['b'] \
        and 'not shown at its data\'s place' in rows['a']['why'] and rows['a']['there'] == N3, rows['a']
    for why, look in (('another surface', dict(LOOK3, B=['s1', 'm2', 'k1'])), ('another shape', dict(LOOK3, B=['s3', 'm1', 'k1'])),
                      ('led by another kind of channel', dict(LOOK3, B=['s1', 'm1', 'k2'])), ('one of them not read', {k_: v_ for k_, v_ in LOOK3.items() if k_ != 'B'})):
        G3['meta'] = dict(old3, data=dict(look=look))
        assert truth.same_things(G3['meta']) == {}, why
        rows, sc = read3(W0, W0[0])                         # not the same thing in the file: the pictures have to tell them apart, and these cannot
        assert rows['a']['ok'] is None and rows['a']['verdict'] == 'shown in its place, not told from b' and rows['a']['twin'].get('same') is None, (why, rows['a'])
        rows, sc = read3(WP, WP[0])                         # and these can, by their tones, where the two have surfaces of their own in the file
        if why == 'another surface':
            assert rows['a']['ok'] is True and rows['b']['ok'] is True and rows['a']['twin']['apart'] == 1.0, (why, rows['a'])
        else:                                               # of one surface, or with no record of it: the other tones are the light's and the pose's, they tell nothing
            assert rows['a']['ok'] is None and rows['b']['ok'] is None and rows['a']['twin']['apart'] is None and 'the same surface in the file' in rows['a']['why'], (why, rows['a'])
finally:
    G3['meta'] = old3
rows, sc = read3(WP, WP[0])                                 # three things with a surface each (the fixture's own record): the pictures of the moment speak
assert rows['a']['ok'] is True and rows['b']['ok'] is True and rows['a']['twin']['apart'] == 1.0, rows['a']
m3 = dict(members=dict(a=['A', 'A2'], b=['B2', 'B']), bodies=['a', 'b'], parts=dict(NAMED_a=['A'], NAMED_both=['A', 'A2']),
          data=dict(look=dict(A=['s1', 'm1', 'k1'], A2=['s2', 'm1', 'k1'], B=['s1', 'm1', 'k1'], B2=['s2', 'm1', 'k1'])))
assert truth.same_things(m3) == {'a': ['b'], 'b': ['a'], 'part NAMED_a': []} or truth.same_things(m3) == {'a': ['b'], 'b': ['a']}, truth.same_things(m3)      # things of several objects: object by object; a thing and its own part are one thing
m3b = dict(m3, parts=dict(NAMED_mix=['A', 'B2']))           # a named thing made of an object of each has the digests of either, and is neither: it shares an object with both
assert truth.same_things(m3b) == {'a': ['b'], 'b': ['a']}, truth.same_things(m3b)
row3 = lambda g_, ok=True: dict(shown_row(), body=g_, ok=ok, verdict='shown where the state has it' if ok else 'shown away from where the state has it' if ok is False else 'cannot be told')
rs3 = truth.one_of([row3('a'), row3('b'), row3('c')], dict(a=['b'], b=['a']))
assert [r_['ok'] for r_ in rs3] == [True, True, True] and rs3[0]['twin'] == dict(body='b', same='the file', others=1, not_shown=[]) and 'twin' not in rs3[2], rs3
for miss in (False, None):                                  # one of the class failed, or could not be told: the other does not pass; the failed row stays as it is
    rs3 = truth.one_of([row3('a'), row3('b', miss), row3('c')], dict(a=['b'], b=['a']))
    assert [r_['ok'] for r_ in rs3] == [None, miss, True] and rs3[0]['verdict'] == 'shown in its place, not told from b' and rs3[0]['twin']['not_shown'] == ['b'] \
        and 'twin' not in rs3[1] and rs3[1]['verdict'] == row3('b', miss)['verdict'], rs3
rs3 = truth.one_of([row3('a'), row3('b'), row3('d', None)], dict(a=['b', 'd'], b=['a', 'd'], d=['a', 'b']))      # a class of three, one not told
assert [r_['ok'] for r_ in rs3] == [None, None, None] and rs3[0]['twin'] == dict(body='b', same='the file', others=2, not_shown=['d']) and 'twin' not in rs3[2], rs3
rs3 = truth.one_of([row3('a'), row3('c')], dict(a=['z']))   # (one that has no row is not asked)
assert rs3[0]['ok'] is True and 'twin' not in rs3[0], rs3
r = truth.alikes(shown_row(), dict(b=[(0.9, False)] * 10), ['b'])      # the likeness of the moment is not asked of things that are the same in the file
assert r['ok'] is True and 'twin' not in r, r
r = truth.alikes(shown_row(), dict(b=[(0.9, False)] * 10, c=[(0.9, False)] * 10), ['b'])      # it is asked of every other
assert r['ok'] is None and r['twin']['body'] == 'c', r
print('pictures: things that are the same in the file are read as a class: every one shown at its data\'s place passes; one of them missing, and no other of them passes')

# ---------------------------------------------------------------- a thing that turns within the lag: the plain picture carried along the data's path
R5, V5, HW5, N5, Y5 = 16.0, 20.0, (150, 280), 12, 70.0
W5 = V5 / R5                                               # it rolls in the picture: a frame's travel is a frame's turn at its rim
tex5 = soft3(soft3(np.random.default_rng(11).normal(size=HW5), 21), 21)
BACK5 = np.clip(0.45 + 0.15 * (tex5 - tex5.mean()) / tex5.std(), 0.05, 0.95)
X5 = lambda k_: 22.0 + V5 * np.asarray(k_, np.float64)


def disc5(cx, cy, ang):
    """A picture with a disc of four fields and a ring, turned by ang, on the backdrop; and the disc's pixels."""
    Y_, X_ = np.mgrid[0:HW5[0], 0:HW5[1]] + 0.5
    u_, v_ = X_ - cx, Y_ - cy
    r_ = np.hypot(u_, v_)
    sec = (np.floor(((np.arctan2(v_, u_) - ang) % (2 * np.pi)) / (np.pi / 2)).astype(int) + (r_ > 9)) % 2
    edge = np.clip(R5 - r_ + 0.5, 0.0, 1.0)
    return BACK5 * (1 - edge) + np.where(sec == 1, 0.9, 0.15) * (1.0 - 0.3 * (r_ / R5) ** 2) * edge, r_ <= R5


def box5(cx, cy, ang, split=0.0):
    """The corners of the disc's box in the picture: a near face and a far one (split: the near face that far right, the far one left)."""
    k_ = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]], float) * R5
    rot = np.array([[np.cos(ang), -np.sin(ang)], [np.sin(ang), np.cos(ang)]])
    c_ = k_ @ rot.T + [cx, cy]
    return np.concatenate([c_ + [split, 0.0], c_ - [split, 0.0]])


sq5 = np.zeros((40, 40), np.float32)                        # the carrying itself: a move by whole pixels and a quarter turn about a middle between pixels are exact
sq5[10:30, 10:30] = 0.1 + np.random.default_rng(3).random((20, 20))
got5, om5 = truth.carry(sq5, sq5 > 0, np.array([20.0, 20.0]), np.eye(2), (3.0, 2.0))
assert np.abs(got5 - np.roll(np.roll(sq5, 2, axis=0), 3, axis=1)).max() < 1e-6 and (om5 == np.roll(np.roll(sq5 > 0, 2, axis=0), 3, axis=1)).all()
got5, om5 = truth.carry(sq5, sq5 > 0, np.array([20.0, 20.0]), np.array([[0.0, -1.0], [1.0, 0.0]]), (0.0, 0.0))      # what was right of the middle goes below it
assert np.abs(got5 - np.rot90(sq5, -1)).max() < 1e-6 and (om5 == (sq5 > 0)).all()
c5, t5, L5, fit5 = truth.flat_patch(box5(50.0, 40.0, 0.0), box5(55.0, 41.0, 0.3))
assert np.abs(c5 - [50.0, 40.0]).max() < 1e-9 and np.abs(t5 - [5.0, 1.0]).max() < 1e-9 and fit5 < 1e-9 \
    and np.abs(L5 - [[np.cos(0.3), -np.sin(0.3)], [np.sin(0.3), np.cos(0.3)]]).max() < 1e-9
assert abs(truth.flat_patch(box5(50.0, 40.0, 0.0), box5(55.0, 41.0, 0.3, split=3.0))[3] - 3.0) < 1e-9      # a box that turns another side to the camera is no flat patch
ref5, m5 = disc5(120.0, Y5, 0.0)
m5 = truth.grow(m5, 2)
KN5 = np.linspace(-0.5, 0.5, 17)
PATH5 = dict(own=(np.stack([box5(120.0 + V5 * s_, Y5, W5 * s_) for s_ in KN5]), KN5))
for late in (0.25, -0.25, 0.4):                             # the film a part of a frame late, inside the limit: the moved copy is less like it; the carried picture is it
    pic5 = disc5(120.0 - V5 * late, Y5, -W5 * late)[0]
    first5 = truth.find(pic5, ref5, m5, 12)
    got5 = truth.carried(pic5, ref5, m5, (first5[0], first5[1] + 1.5), box5(120.0, Y5, 0.0), PATH5)      # (the first reading taken 1.5 px off the path: a moved copy of a thing that turns reads so)
    assert got5[3] == 1 and got5[0] < 0.2 and abs(got5[1] - late) < 0.02 and got5[2] > 0.9 > first5[2], (late, first5, got5)
assert first5[2] < truth.B_ALIKE                            # (at 0.4 of a frame the moved copy does not find the thing at all)
for late in (0.55, -0.55, 0.7):                             # past the limit the path has ended: nothing is carried there, wherever the first reading began
    pic5 = disc5(120.0 - V5 * late, Y5, -W5 * late)[0]
    for d5 in (truth.find(pic5, ref5, m5, 12)[:2], (-V5 * late, 0.0), (-V5 * 0.45 * np.sign(late), 0.0)):
        got5 = truth.carried(pic5, ref5, m5, d5, box5(120.0, Y5, 0.0), PATH5)
        assert got5 is None or got5[2] < truth.B_ALIKE - 0.1, (late, d5, got5)      # (carried to a moment inside the lag it is not that picture)
    assert truth.carried(pic5, ref5, m5, (-V5 * late, 0.0), box5(120.0, Y5, 0.0), PATH5) is None, late
assert truth.carried(ref5, ref5, m5, (0.0, 0.8), box5(120.0, Y5, 0.0), PATH5) is None      # the nearest moment is the frame's own: nothing to carry
pic5 = disc5(120.0 - V5 * 0.25, Y5 + 2.0, -W5 * 0.25)[0]   # late and turned as the data turns it, and 2 px lower: the carried picture says how far
got5 = truth.carried(pic5, ref5, m5, truth.find(pic5, ref5, m5, 12)[:2], box5(120.0, Y5, 0.0), PATH5)
assert got5[3] == 1 and 1.8 < got5[0] < 2.2 and got5[2] > 0.9, got5
for split5, st5 in ((8.0, 2), (2.0, 1)):                    # a box whose faces part by 3.2 px to that moment (more than B_TOL) is no flat patch; by 0.8 px it is taken for one
    pic5 = disc5(120.0 - V5 * 0.4, Y5, -W5 * 0.4)[0]
    got5 = truth.carried(pic5, ref5, m5, (-8.0, 0.0), box5(120.0, Y5, 0.0), dict(own=(np.stack([box5(120.0 + V5 * k_, Y5, W5 * k_, split5 * k_) for k_ in KN5]), KN5)))
    assert got5[3] == st5 and (np.isnan(got5[0]) if st5 == 2 else got5[0] < 0.3), (split5, got5)


def over5(e_first, like_first, again):
    v_ = np.zeros((1, 23))
    v_[0, 2:4], v_[0, 4], v_[0, 17:23] = (7.0, 7.0), like_first, tuple(again) + (4.0, 0.5)
    v_, e_, lag_, turned_, held_ = truth.carry_over(v_, [e_first], [0.1])
    assert bool(held_[0]) == (tuple(v_[0, 2:4]) == (4.0, 0.5))                 # a picture the carried picture holds: its place is where that shows it
    return round(float(e_[0]), 3), round(float(lag_[0]), 3), round(float(v_[0, 4]), 3), bool(turned_[0])


nan5 = float('nan')
assert over5(1.5, 0.7, (0.3, 0.25, 0.9, 1)) == (0.3, 0.25, 0.9, False)        # off the path by the moved copy, on it by the carried picture
assert over5(1.5, 0.7, (0.8, 0.25, 0.9, 1)) == (0.8, 0.25, 0.9, False)        # (within B_TOL of the carried picture)
assert over5(1.5, 0.7, (0.3, 0.25, 0.65, 1)) == (1.5, 0.1, 0.7, False)        # the carried picture less like it than the moved copy: the thing did not turn so
assert over5(1.5, 0.7, (1.1, 0.25, 0.9, 1)) == (1.5, 0.1, 0.7, False)         # the carried picture more than B_TOL away
assert over5(1.5, 0.3, (0.3, 0.25, 0.45, 1)) == (1.5, 0.1, 0.3, False)        # the carried picture not found either
assert over5(0.4, 0.3, (0.3, 0.25, 0.9, 1)) == (0.3, 0.25, 0.9, False)        # not found by the moved copy, found by the carried picture
assert over5(0.4, 0.8, (0.9, 0.25, 0.95, 1)) == (0.4, 0.1, 0.8, False)        # in its place by the first reading: nothing is changed
assert over5(1.5, 0.7, (nan5, 0.25, nan5, 2)) == (1.5, 0.1, 0.7, True)          # no flat patch: the picture tells no place
assert over5(0.4, 0.8, (nan5, 0.25, nan5, 2)) == (0.4, 0.1, 0.8, False)         # (in its place by the first reading: told)
assert over5(1.5, 0.7, (nan5, nan5, nan5, 0)) == (1.5, 0.1, 0.7, False)
G5 = dict(meta=dict(members=dict(d=['D']), bodies=['d'], parts={}), names=['D'], frames=np.arange(1, N5 + 1))
PLAIN5 = [disc5(X5(k_), Y5, W5 * k_) for k_ in range(N5)]


def series5(box=True, split=0.0):
    kn_ = np.tile(KN5, (N5, 1))
    pts_ = np.stack([np.stack([box5(X5(k_ + s_), Y5, W5 * (k_ + s_), split * s_) for s_ in KN5]) for k_ in range(N5)])
    box0_ = np.stack([box5(X5(k_), Y5, W5 * k_) for k_ in range(N5)])
    sp = dict(gt=np.stack([X5(np.arange(N5)), np.full(N5, Y5)], axis=1), rel=dict(own=((pts_.mean(axis=2) - box0_.mean(axis=1)[:, None])[:, :, None, :], kn_)))
    return dict(sp, box=dict(own=(pts_, kn_)), box0=box0_) if box else sp


def read5(shown, sp):
    old = truth.read_gray
    truth.read_gray = lambda path, ff: shown[path - 1].astype(np.float32)
    try:
        rows, sc = truth.link_b(G5, np.arange(1, N5 + 1), dict(idx=np.stack([m_ for _p, m_ in PLAIN5]).astype(np.uint16), ref=(np.stack([p_ for p_, _m in PLAIN5]) ** 2.2).astype(np.float32)),
                                {f_: f_ for f_ in range(1, N5 + 1)}, None, series=dict(d=sp))
    finally:
        truth.read_gray = old
    return rows[0]


late5 = lambda late, dy=0.0, turn=True: [disc5(X5(k_ - late), Y5 + dy, W5 * (k_ - late if turn else k_))[0] for k_ in range(N5)]
r = read5(late5(0.0), series5())
assert r['ok'] is True and abs(r.get('lag', 0.0)) < 0.01, r
r = read5(late5(0.4), series5())                            # the right film 0.4 of a frame late: on the data's path, turned as the data turns it
assert r['ok'] is True and r['there'] == N5 and abs(r['lag'] - 0.4) < 0.03 and r['lag_frames'] == N5, r
assert abs(r['motion']['moment']['lag'] + 0.4) < 0.03 and r['motion']['moment']['ok'] is True, r['motion']      # each picture shows the state of 0.4 frames before its own
r = read5(late5(0.4), series5(box=False))                   # the same without the corners of the path (the reading as it was): a moved copy does not find it
assert r['ok'] is not True and r['there'] == 0, r
r = read5(late5(0.4, dy=3.0), series5())                    # late within the limit and 3 px beside the path: not on it
assert r['ok'] is not True and r['there'] == 0, r
r = read5(late5(0.5), series5())                            # at the limit: no pass (the moment's own reading, with its band, holds the limit)
assert r['ok'] is not True, r
r = read5(late5(0.6), series5())                            # past it: another moment, in no picture in its place
assert r['ok'] is not True and r['there'] == 0, r
r = read5(late5(0.4, turn=False), series5())                # moved late and not turned with it: the moved copy finds it on the path, no carried picture holds it,
assert r['ok'] is False and r['there'] == N5 and r['verdict'] == 'shown at another moment', r      # and the likeness under its outline speaks as before
r = read5(late5(0.4), series5(split=8.0))                   # the box turns another side to the camera within the lag found: these pictures tell no place
assert r['ok'] is None and r['verdict'] == 'cannot be told' and r['turned'] == N5 and r['away'] == 0 and 'turns another side' in r['why'], r
r = read5(late5(0.4), series5(split=2.0))
assert r['ok'] is True and 'turned' not in r, r
for split5, word5 in ((2.0, 'shown away from where the state has it'), (8.0, 'cannot be told')):
    r = read5(late5(0.25, dy=3.0), series5(split=split5))   # a quarter of a frame late and 3 px beside the path: away, where its box is a flat patch to that moment;
    assert r['verdict'] == word5 and r['there'] == 0 and r['away'] == (N5 if split5 == 2.0 else 0) and r.get('turned', 0) == (0 if split5 == 2.0 else N5), (split5, r)      # no place, and no other place, where it turns another side
    assert r['ok'] is (False if split5 == 2.0 else None) and ('turns another side' in r['why']) == (split5 == 8.0), (split5, r)
r = read5(late5(0.0, dy=3.0), series5(split=8.0))           # at the frame's own moment nothing turns: 3 px beside its place is away
assert r['ok'] is False and r['away'] == N5 and 'turned' not in r, r
print('pictures: a thing that turns within the lag is held against the plain picture carried along the data\'s path; another side turned to the camera tells no place')

# ---------------------------------------------------------------- what a thing is in the file (the pass program's digests, with a stand-in for Blender)
import importlib.util as _ilu
import types as _types

_names = ('bpy', 'bpy_extras', 'bpy_extras.object_utils', 'mathutils')
_kept = {k_: sys.modules.get(k_) for k_ in _names}
_cls = lambda n_: type(n_, (), {})
sys.modules.update({'bpy': _types.SimpleNamespace(types=_types.SimpleNamespace(Image=_cls('Image'), NodeTree=_cls('NodeTree'), ID=_cls('ID'), Object=_cls('Object'), PoseBone=_cls('PoseBone'))),
                    'bpy_extras': _types.SimpleNamespace(), 'bpy_extras.object_utils': _types.SimpleNamespace(world_to_camera_view=None), 'mathutils': _types.SimpleNamespace(Vector=None)})
try:
    _spec = _ilu.spec_from_file_location('truthpass_look', str(tree / 'kit' / 'truthpass.py'))
    tpass = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(tpass)
finally:
    for k_, v_ in _kept.items():
        if v_ is None:
            sys.modules.pop(k_, None)
        else:
            sys.modules[k_] = v_


class Seq6(list):
    def foreach_get(self, key, out):
        out[:] = np.array([getattr(x_, key) for x_ in self]).ravel()


def mesh6(verts, faces, mats=None, smooth=None, uv=None, name='m', extra=()):
    """A stand-in for a mesh: faces as rings of vertex numbers, stored in the order given."""
    o_ = lambda **kw: _types.SimpleNamespace(**kw)
    loops, polys, uvs = Seq6(), Seq6(), Seq6()
    for i_, f_ in enumerate(faces):
        polys.append(o_(loop_start=len(loops), loop_total=len(f_), material_index=(mats or [0] * len(faces))[i_], use_smooth=(smooth or [False] * len(faces))[i_]))
        for j_, v_ in enumerate(f_):
            loops.append(o_(vertex_index=v_))
            uvs.append(o_(uv=(uv[i_][j_] if uv else (0.0, 0.0))))
    return o_(vertices=Seq6(o_(co=tuple(v_)) for v_ in verts), loops=loops, polygons=polys, edges=[0] * 12, uv_layers=[o_(data=uvs, name='UVMap', active_render=True)] if uv else [],
              color_attributes=[], attributes=[o_(name=n_) for n_ in ('position',) + tuple(extra)], name_full=name, has_custom_normals=False, shape_keys=None)


CUBE6 = [(x_, y_, z_) for x_ in (-1.0, 1.0) for y_ in (-1.0, 1.0) for z_ in (-1.0, 1.0)]
FACES6 = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
MATS6 = [0, 1, 0, 1, 2, 2]
UV6 = [[(0.1 * i_ + 0.01 * j_, 0.2 * j_) for j_ in range(4)] for i_ in range(6)]
base6 = tpass.mesh_look(mesh6(CUBE6, FACES6, MATS6, uv=UV6))
perm6 = [5, 2, 0, 3, 1, 4]                                  # the same cube stored otherwise: its faces in another order, each ring begun at another corner, its vertices renumbered
turn6 = lambda ring, n_: tuple(ring[n_:]) + tuple(ring[:n_])
renum6 = [3, 7, 0, 5, 1, 6, 2, 4]
again6 = mesh6([CUBE6[renum6.index(i_)] for i_ in range(8)], [turn6(tuple(renum6[v_] for v_ in FACES6[i_]), 1 + i_ % 3) for i_ in perm6],
               [MATS6[i_] for i_ in perm6], uv=[list(turn6(UV6[i_], 1 + i_ % 3)) for i_ in perm6], name='another name')
assert tpass.mesh_look(again6) == base6
assert tpass.mesh_look(mesh6(CUBE6, [FACES6[0][::-1]] + FACES6[1:], MATS6, uv=UV6)) != base6                  # one face turned over
assert tpass.mesh_look(mesh6(CUBE6, [FACES6[0][::-1]] + FACES6[1:], MATS6, uv=[UV6[0][::-1]] + UV6[1:])) != base6      # (every corner with its own place in the surface's map: the ring alone runs the other way)
assert tpass.mesh_look(mesh6(CUBE6, FACES6, [1] + MATS6[1:], uv=UV6)) != base6                                # one face of another material
assert tpass.mesh_look(mesh6(CUBE6, FACES6, MATS6, smooth=[True] + [False] * 5, uv=UV6)) != base6             # one face smooth
assert tpass.mesh_look(mesh6([(-1.0, -1.0, -1.001)] + CUBE6[1:], FACES6, MATS6, uv=UV6)) != base6             # one corner elsewhere
assert tpass.mesh_look(mesh6(CUBE6, FACES6, MATS6, uv=[[(0.5, 0.5)] + UV6[0][1:]] + UV6[1:])) != base6        # one corner of the surface's map elsewhere
assert tpass.mesh_look(mesh6(CUBE6, FACES6, MATS6, uv=UV6, extra=('mine',))) != tpass.mesh_look(mesh6(CUBE6, FACES6, MATS6, uv=UV6, extra=('mine',), name='n2'))      # more on it than is read: the same only as itself
assert tpass.mesh_look(mesh6(CUBE6, FACES6, MATS6, uv=UV6, extra=('mine',))) == tpass.mesh_look(mesh6(CUBE6, FACES6, MATS6, uv=UV6, extra=('mine',)))


def ob6(loc=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0), parent=None, quat=(1.0, 0.0, 0.0, 0.0), mode='XYZ'):
    eye = [[1.0 if i_ == j_ else 0.0 for j_ in range(4)] for i_ in range(4)]
    return _types.SimpleNamespace(location=loc, rotation_mode=mode, rotation_euler=rot, rotation_quaternion=quat, rotation_axis_angle=(0.0, 0.0, 1.0, 0.0), scale=scale,
                                  parent=None if parent is None else _types.SimpleNamespace(name=parent), parent_type='OBJECT', parent_bone='', matrix_parent_inverse=eye,
                                  delta_location=(0.0, 0.0, 0.0), delta_rotation_euler=(0.0, 0.0, 0.0), delta_rotation_quaternion=(1.0, 0.0, 0.0, 0.0), delta_scale=(1.0, 1.0, 1.0))


POSE6, JOINT6 = [('pose', None, None)], [('value', 'rotation_euler', 1)]
assert tpass.own_placing(ob6(loc=(1.0, 2.0, 3.0), rot=(0.1, 0.2, 0.3)), POSE6) == tpass.own_placing(ob6(loc=(4.0, 5.0, 6.0), quat=(0.0, 1.0, 0.0, 0.0), mode='QUATERNION'), POSE6)      # a pose channel sets place and turn
assert tpass.own_placing(ob6(scale=(2.0, 2.0, 2.0)), POSE6) != tpass.own_placing(ob6(), POSE6)                 # its size is its own
assert tpass.own_placing(ob6(parent='P1'), POSE6) != tpass.own_placing(ob6(parent='P2'), POSE6)                # and what it hangs on
assert tpass.own_placing(ob6(rot=(0.1, 0.2, 0.3)), JOINT6) == tpass.own_placing(ob6(rot=(0.1, 0.9, 0.3)), JOINT6)      # a channel on one angle sets that angle,
assert tpass.own_placing(ob6(rot=(0.1, 0.2, 0.3)), [('value', 'rotation_euler[1]', None)]) == tpass.own_placing(ob6(rot=(0.1, 0.9, 0.3)), JOINT6)
assert tpass.own_placing(ob6(rot=(0.1, 0.2, 0.3)), JOINT6) != tpass.own_placing(ob6(rot=(0.1, 0.2, 0.4)), JOINT6)      # not the other two,
assert tpass.own_placing(ob6(loc=(1.0, 0.0, 0.0)), JOINT6) != tpass.own_placing(ob6(loc=(2.0, 0.0, 0.0)), JOINT6)      # and not where it hangs: two arms of one shape are two things
assert tpass.own_placing(ob6(loc=(1.0, 0.0, 0.0)), [('value', 'modifiers["m"].strength', None)]) != tpass.own_placing(ob6(loc=(2.0, 0.0, 0.0)), [('value', 'modifiers["m"].strength', None)])
assert tpass.own_placing(ob6(scale=(1.0, 2.0, 1.0)), [('value', 'scale', None)]) == tpass.own_placing(ob6(scale=(3.0, 1.0, 1.0)), [('value', 'scale', None)])
print('pass program: a mesh is the same mesh in whatever order it is stored; of a thing\'s own placing only what its channels set is left out')

moved3 = W0[0].copy()                                       # c shown 3 px further down in three of the twelve pictures: each half of its outline says so
for k_ in (3, 6, 9):
    y_, x_ = AT3(k_)['c']
    moved3[k_, y_:y_ + 19, x_:x_ + 16] = BACK3[y_:y_ + 19, x_:x_ + 16]
    moved3[k_, y_ + 3:y_ + 19, x_:x_ + 16] = OTHER3
rows, sc = read3(W0, moved3)
assert rows['c']['ok'] is False and rows['c']['verdict'] == 'shown away from where the state has it' and rows['c']['away'] == 3 and abs(rows['c']['n'] - 3.0) < 0.2, rows['c']
# the second look: when it is taken for the first
found3, weak3, edge3, off3 = (0.2, 0.1, 0.9, 0.9, 0.0), (0.2, 0.1, 0.4, 0.4, 0.0), (12.0, 0.0, 0.9, 0.3, 1.0), (3.0, 0.0, 0.6, 0.3, 0.0)
assert truth.settled(found3) and not truth.settled(weak3) and not truth.settled(edge3) and not truth.settled(off3)
assert truth.settled((3.0, 0.0, 0.9, 0.86, 0.0)) and not truth.settled((3.0, 0.0, 0.9, 0.85, 0.0)) and not truth.settled((3.0, 0.0, 0.52, 0.49, 0.0))      # no place stands out
assert truth.settled((1.0, 0.0, truth.B_ALIKE, 0.0, 0.0)) and not truth.settled((1.1, 0.0, 0.9, 0.0, 0.0))
assert truth.better(weak3, found3) and truth.better(edge3, found3) and truth.better(off3, (0.1, 0.0, 0.61, 0.61, 0.0))
assert not truth.better(off3, (0.1, 0.0, 0.6, 0.6, 0.0)) and not truth.better(weak3, None) and not truth.better(weak3, (0.1, 0.0, 0.49, 0.49, 0.0)) and not truth.better(weak3, edge3)
# noise in the delivered pictures: a thing the first look does not find is found by the second, on smoothed pictures; the standing scene on small ones
grain = np.random.default_rng(11).normal(scale=0.30, size=W0[0].shape)
snow = np.clip(W0[0] + grain, 0.0, 1.0)
mask3 = truth.grow(W0[1][0] == 3, 2)
first, second = truth.find(snow[0], W0[0][0], mask3), truth.find(truth.smooth(snow[0]), truth.smooth(W0[0][0]), mask3)
assert first[2] < truth.B_ALIKE <= second[2] and not second[4], (first, second)
rows, sc = read3(W0, snow)
# a second look takes an alarm away and earns no pass: found in every picture, in its place in none, lost in none
assert rows['c']['ok'] is None and rows['c']['verdict'] == 'cannot be told' and rows['c']['found'] == N3 and rows['c']['second'] == N3, rows['c']
assert rows['c']['there'] == 0 and rows['c']['lost'] == 0 and rows['c']['away'] == 0 and 'second look' in rows['c']['why'] and rows['c']['alike'] >= truth.B_ALIKE, rows['c']
raw3 = sc['_raw']['grid']
# the standing scene the same: the small pictures find every region, which takes the alarm away (no region away) and reads none in place
assert sc['ok'] is None and sc['regions_away'] == 0 and sc['regions_read'] == 0 and 'second look' in sc['why'], sc['why']
assert all(r_['second'] > 0 and r_['there'] + r_['second'] <= N3 for r_ in sc['regions']), sc['regions']
assert any((truth.norm(v_[:, 1:3]) > truth.B_TOL).mean() > 0.1 for v_ in raw3.values()), {k_: truth.norm(v_[:, 1:3]).round(1) for k_, v_ in raw3.items()}


# ---------------------------------------------------------------- the rows of the picture link, from made-up readings of every picture
GRID12 = ['%s%d' % (r_, c_) for r_ in 'abc' for c_ in range(1, 5)]
HERE, AWAY, LOST = (0.2, 0.1, 0.97, 0.97, 0.0, None), (3.0, 0.0, 0.95, 0.20, 0.0, None), (0.0, 0.0, 0.2, 0.2, 0.0, None)


def fed(bodies, grid=None, twins=(), n=40, series=None):
    """link_b on made-up readings of n pictures. bodies: {body: [(dx, dy, likeness, at the state's place, on the rim, the
    two halves or None: both where the whole is[, the likeness with the plain pictures of the frames -2 -1 +1 +2])] per
    [, what the plain picture carried along the path found (carry_over(): how far, the lag, its likeness, 1 for a flat
    patch, the place) or None[, whether the picture tells the thing's place along its path (tells(): 1, 0 or nan: not
    tested; the late step read, frames; how far it moves the thing, px)]])] per picture}; grid: {region: [(dx, dy, likeness, at the state's place, on the rim)]}, the
    twelve in place where not given; twins: what look_alikes() says, on every picture; series: the state's paths, as
    link_b takes them."""
    def row(g, f, r, long):
        out = (g, f, 400.0) + tuple(r[:5]) + tuple(r[6] if len(r) > 6 else (0.2, 0.2, 0.2, 0.2)) + tuple(r[5] or (0.0, 0.0, 0.0, 0.0)) + (0.2, 0.2)
        return out + (tuple(r[7]) if len(r) > 7 and r[7] is not None else (np.nan,) * 6) + (tuple(r[8]) if len(r) > 8 else (np.nan,) * 3)

    def one(f):
        bod = [row(g, f, rows[f - 1], any(len(r_) > 7 for r_ in rows)) for g, rows in bodies.items()]
        grd = [(k, f) + tuple((grid or {}).get(k, [(0.1, 0.0, 0.99, 0.99, 0.0)] * n)[f - 1]) for k in GRID12]
        return bod, grd, None, list(twins)
    old = truth._b_one
    truth._b_one = one
    try:
        rows, sc = truth.link_b(G0, np.arange(1, n + 1), dict(idx=None, ref=None), {f: f for f in range(1, n + 1)}, None, series=series)
    finally:
        truth._b_one = old
    return {r_['body']: r_ for r_ in rows}, sc


rows, sc = fed(dict(a=[HERE] * 40))
assert rows['a']['ok'] is True and rows['a']['verdict'] == 'shown where the state has it' and sc['ok'] is True and rows['b']['ok'] is None, (rows, sc['verdict'])
# shown where the state has it: nine of ten pictures, and none that shows it away or does not show it by a reading that confirms itself;
# shown away, not found: over a tenth of them
NOT_ALL = 'shown in its place, not in every picture'
rows, sc = fed(dict(a=[HERE] * 36 + [AWAY] * 4))
assert rows['a']['ok'] is None and rows['a']['verdict'] == NOT_ALL and rows['a']['there'] == 36 and rows['a']['away'] == 4 and rows['a']['few'] == 4, rows['a']
assert '4 of 40 pictures show it more than 1.0 px from where the state has it (up to 3.00 px)' in rows['a']['why'] and 'earns no pass' in rows['a']['why'], rows['a']['why']
r2 = truth.record(with_b(result(G0), a=rows['a']), G0['meta'], 'S1', shot_frames=F)      # and the shot has no verdict by it
assert r2['ok'] is None and r2['open'] is True and NOT_ALL in r2['says'] and 'in every picture' in r2['needs'], (r2['says'], r2['needs'])
for few in ([AWAY], [LOST], [AWAY, LOST]):                  # one such picture is enough
    rows, sc = fed(dict(a=[HERE] * (40 - len(few)) + few))
    assert rows['a']['ok'] is None and rows['a']['verdict'] == NOT_ALL and rows['a']['few'] == len(few), (few, rows['a'])
rows, sc = fed(dict(a=[HERE] * 36 + [AWAY[:5] + ((0.0, 0.0, 3.0, 0.0),)] * 4))      # pictures that say neither (the two halves of the outline do not agree) raise no alarm:
assert rows['a']['ok'] is not False and rows['a']['there'] == 36 and rows['a']['away'] == 0 and 'few' not in rows['a'], rows['a']      # nine of ten show it in its place,
assert rows['a']['ok'] is None and rows['a']['verdict'] == NOT_ALL and rows['a']['unsound'] == 4 and '4 found up to 3.00 px from it' in rows['a']['why'], rows['a']      # and no pass: every picture read earns it
rows, sc = fed(dict(a=[HERE] * 36 + [(0.0, 0.0, 0.2, 0.2, 0.0, None)] * 4), grid={k_: [(0.0, 0.0, 0.1, 0.1, 0.0)] * 40 for k_ in GRID12})
assert rows['a']['ok'] is not False and rows['a']['lost'] == 0, rows['a']      # nor pictures in which nothing else is found where the state has it (not found, not confirmed);
assert rows['a']['ok'] is None and rows['a']['verdict'] == NOT_ALL and rows['a']['unsound'] == 4 and '4 not found under its outline' in rows['a']['why'], rows['a']      # no pass by them
rows, sc = fed(dict(a=[HERE] * 35 + [AWAY] * 5))
assert rows['a']['ok'] is False and rows['a']['verdict'] == 'shown away from where the state has it', rows['a']
rows, sc = fed(dict(a=[HERE] * 35 + [LOST] * 5))
assert rows['a']['ok'] is False and rows['a']['verdict'] == 'not found where the state has it' and rows['a']['lost'] == 5, rows['a']
rows, sc = fed(dict(a=[HERE] * 36 + [LOST] * 4))
assert rows['a']['ok'] is None and rows['a']['verdict'] == NOT_ALL and rows['a']['lost'] == 4 and '4 do not show it under its outline' in rows['a']['why'], rows['a']
rows, sc = fed(dict(a=[HERE] * 35 + [AWAY] * 3 + [LOST] * 2))      # more away than not found: said as away
assert rows['a']['ok'] is False and rows['a']['verdict'] == 'shown away from where the state has it', rows['a']
rows, sc = fed(dict(a=[HERE] * 35 + [AWAY] * 2 + [LOST] * 3))
assert rows['a']['ok'] is False and rows['a']['verdict'] == 'not found where the state has it', rows['a']
unsure = AWAY[:5] + ((0.0, 0.0, 3.0, 0.0),)                 # a picture that says neither: a place away that the two halves do not agree on
rows, sc = fed(dict(a=[HERE] * 35 + [AWAY] * 4 + [unsure]))      # a tenth of the pictures away is not over a tenth, and 35 of 40 are not nine of ten
assert rows['a']['ok'] is None and rows['a']['verdict'] == 'cannot be told' and rows['a']['away'] == 4, rows['a']
rows, sc = fed(dict(a=[HERE] * 35 + [LOST] * 4 + [unsure]))
assert rows['a']['ok'] is None and rows['a']['verdict'] == 'cannot be told' and rows['a']['lost'] == 4, rows['a']
# not found counts only in a picture that is the state's otherwise: two regions of the standing scene, or another body, in place
nowhere = {k: [(0.0, 0.0, 0.1, 0.1, 0.0)] * 40 for k in GRID12}
rows, sc = fed(dict(a=[HERE] * 30 + [LOST] * 10), grid=nowhere)
assert rows['a']['ok'] is None and rows['a']['verdict'] == 'cannot be told' and rows['a']['lost'] == 0 and sc['ok'] is None, (rows['a'], sc['verdict'])
rows, sc = fed(dict(a=[HERE] * 30 + [LOST] * 10), grid=dict(nowhere, a1=[(0.1, 0.0, 0.99, 0.99, 0.0)] * 40))      # one region is not enough
assert rows['a']['ok'] is None and rows['a']['lost'] == 0, rows['a']
rows, sc = fed(dict(a=[HERE] * 30 + [LOST] * 10), grid=dict(nowhere, a1=[(0.1, 0.0, 0.99, 0.99, 0.0)] * 40, c4=[(0.1, 0.0, 0.99, 0.99, 0.0)] * 40))
assert rows['a']['ok'] is False and rows['a']['lost'] == 10, rows['a']
rows, sc = fed(dict(a=[HERE] * 30 + [LOST] * 10, b=[HERE] * 40), grid=nowhere)
assert rows['a']['ok'] is False and rows['a']['lost'] == 10 and rows['b']['ok'] is True, rows['a']
# another place is said only where each half of the outline says it too
rows, sc = fed(dict(a=[HERE] * 35 + [AWAY[:5] + ((0.0, 0.0, 3.0, 0.0),)] * 5))
assert rows['a']['ok'] is None and rows['a']['verdict'] == 'cannot be told' and rows['a']['away'] == 0, rows['a']
rows, sc = fed(dict(a=[HERE] * 35 + [AWAY[:5] + ((np.nan,) * 4,)] * 5))
assert rows['a']['ok'] is None and rows['a']['away'] == 0, rows['a']
rows, sc = fed(dict(a=[HERE] * 35 + [AWAY[:5] + ((0.4, 0.0, -0.4, 0.0),)] * 5))
assert rows['a']['ok'] is False and rows['a']['away'] == 5, rows['a']
# and only by more than the row's own scatter (noise in the pictures): a likeness that goes from 0.6 to 0.9 where the thing is in its place
noisy = [(0.2, 0.1, 0.6 + 0.15 * (k % 3), 0.6 + 0.15 * (k % 3), 0.0, None) for k in range(35)]      # usual 0.75, scatter 0.22, bar 0.67
weak = (3.0, 0.0, 0.80, 0.50, 0.0, None)                    # 0.30 more alike elsewhere: clear in clean pictures, not in these (the bar is 0.67)
rows, sc = fed(dict(a=noisy + [weak] * 5))
assert rows['a']['ok'] is None and rows['a']['verdict'] == 'cannot be told' and rows['a']['away'] == 0, rows['a']
rows, sc = fed(dict(a=[HERE] * 35 + [weak] * 5))
assert rows['a']['ok'] is False and rows['a']['away'] == 5, rows['a']
rows, sc = fed(dict(a=noisy + [(3.0, 0.0, 0.95, 0.20, 0.0, None)] * 5))      # 0.75 more alike elsewhere: clear in any
assert rows['a']['ok'] is False and rows['a']['away'] == 5, rows['a']
faint = (0.0, 0.0, 0.45, 0.45, 0.0, None)                   # not found, 0.30 under the usual 0.75: within the scatter of these pictures
rows, sc = fed(dict(a=noisy + [faint] * 5))
assert rows['a']['ok'] is None and rows['a']['lost'] == 0, rows['a']
rows, sc = fed(dict(a=[HERE] * 35 + [faint] * 5))
assert rows['a']['ok'] is False and rows['a']['lost'] == 5, rows['a']
rows, sc = fed(dict(a=noisy + [(0.0, 0.0, 0.05, 0.05, 0.0, None)] * 5))      # 0.70 under the usual: beyond it
assert rows['a']['ok'] is False and rows['a']['lost'] == 5, rows['a']
rows, sc = fed(dict(a=noisy + [(12.0, 0.0, 0.9, 0.45, 1.0, None)] * 5))      # best at the last place looked at: what counts is the likeness at the state's own place
assert rows['a']['ok'] is None and rows['a']['lost'] == 0, rows['a']
rows, sc = fed(dict(a=noisy + [(12.0, 0.0, 0.9, 0.05, 1.0, None)] * 5))
assert rows['a']['ok'] is False and rows['a']['lost'] == 5, rows['a']
rows, sc = fed(dict(a=[weak] * 40))                         # never in its place: no usual reading, B_GAIN stands
assert rows['a']['ok'] is False and rows['a']['away'] == 40, rows['a']
# a reading of the second look (smoothed or small pictures; the last number 2): found, away where it is away, never "there"
d6 = np.array([[0.2, 0.0], [0.2, 0.0], [3.0, 0.0], [3.0, 0.0], [0.2, 0.0], [0.2, 0.0]])
e_, found_, there_, away_ = truth.placed(d6, np.full(6, 0.9), np.array([0.2, 0.2, 0.2, 0.2, 0.9, 0.9]), np.array([0.0, 2.0, 0.0, 2.0, 1.0, 2.0]))
assert found_.tolist() == [True, True, True, True, False, True] and there_.tolist() == [True, False, False, False, True, False], (found_, there_)
assert away_.tolist() == [False, False, True, True, False, False], away_
AGAIN, AGAIN_AWAY = (0.2, 0.1, 0.97, 0.97, 2.0, None), (3.0, 0.0, 0.95, 0.20, 2.0, None)
rows, sc = fed(dict(a=[HERE] * 36 + [AGAIN] * 4))           # it earns no pass: the pass is the first look's, in every picture read,
assert rows['a']['ok'] is None and rows['a']['verdict'] == NOT_ALL and rows['a']['there'] == 36 and rows['a']['second'] == 4 and rows['a']['unsound'] == 4, rows['a']
assert '4 found only by a second look' in rows['a']['why'] and '36 of 40 pictures within 1.0 px' in rows['a']['why'], rows['a']['why']
rows, sc = fed(dict(a=[HERE] * 35 + [AGAIN] * 5))           # and five pictures that only the second look reads are not in that count
assert rows['a']['ok'] is None and rows['a']['verdict'] == 'cannot be told' and rows['a']['there'] == 35 and rows['a']['lost'] == 0 and 'second look' in rows['a']['why'], rows['a']
rows, sc = fed(dict(a=[AGAIN] * 40))
assert rows['a']['ok'] is None and rows['a']['found'] == 40 and rows['a']['there'] == 0, rows['a']
rows, sc = fed(dict(a=[HERE] * 35 + [AGAIN_AWAY] * 5))      # it can say "away" as the first look can (an alarm, no pass)
assert rows['a']['ok'] is False and rows['a']['away'] == 5, rows['a']
rows, sc = fed(dict(a=[HERE] * 40), grid=dict(b2=[(0.1, 0.0, 0.99, 0.99, 0.0)] * 35 + [(0.1, 0.0, 0.99, 0.99, 2.0)] * 5))      # a region the same
b2 = [r_ for r_ in sc['regions'] if r_['region'] == 'grid b2'][0]
assert sc['regions_read'] == 11 and b2['there'] == 35 and b2['second'] == 5 and b2['away'] == 0, b2
rows, sc = fed(dict(a=[HERE] * 40), grid={k_: [(0.1, 0.0, 0.99, 0.99, 2.0)] * 40 for k_ in GRID12})
assert sc['ok'] is None and sc['regions_read'] == 0 and 'second look' in sc['why'] and rows['a']['ok'] is True, sc['why']
# the standing scene away: a region away in three pictures or more and over a tenth of them
shifted = lambda k: [(0.1, 0.0, 0.99, 0.99, 0.0)] * (40 - k) + [(3.0, 0.0, 0.99, 0.2, 0.0)] * k
rows, sc = fed(dict(a=[HERE] * 40), grid=dict(b2=shifted(5)))
assert sc['ok'] is False and sc['verdict'] == 'shown away from where the state has it' and sc['regions_away'] == 1, sc['why']
rows, sc = fed(dict(a=[HERE] * 40), grid=dict(b2=shifted(4)))
assert sc['ok'] is not False and sc['regions_away'] == 0 and sc['regions_read'] == 12, sc['why']
assert abs(sc['n'] - 3.0) < 1e-6 and [r_ for r_ in sc['regions'] if r_['region'] == 'grid b2'][0]['shift']['n'] == 40, sc      # how far it lies: over every picture that names a place
assert 'few' not in sc                                     # (one region alone is not the standing scene away: something may stand before it),
assert sc['ok'] is None and sc['verdict'] == NOT_ALL and sc['unsound'] == 4 and sc['unsound_two'] == 0 and 'in 4 of 40 pictures (frames 37, 38, 39, 40) a region read does not show' in sc['why'], sc['why']
res_ = with_b(result(GL))                                  # and it earns the camera's row no pass: every picture read, in every region read
res_['link_b']['scene'] = {k_: v_ for k_, v_ in sc.items() if k_ != '_raw'}
r2 = truth.record(res_, GL['meta'], 'S1', shot_frames=F)
assert r2['ok'] is None and r2['open'] is True and crow_of(r2)['shown'] == NOT_ALL, (r2['says'], crow_of(r2))
rows, sc = fed(dict(a=[HERE] * 40), grid=dict(b2=shifted(1)))      # one picture, one region
assert sc['ok'] is None and sc['verdict'] == NOT_ALL and sc['unsound'] == 1 and sc['unsound_two'] == 0, sc['why']
rows, sc = fed(dict(a=[HERE] * 40), grid=dict(b2=[(0.1, 0.0, 0.99, 0.99, 0.0)] * 39 + [(0.1, 0.0, 0.99, 0.99, 2.0)]))      # one picture of one region read only by the second look
assert sc['ok'] is None and sc['verdict'] == NOT_ALL and sc['unsound'] == 1 and '1 found only by a second look' in sc['why'], sc['why']
rows, sc = fed(dict(a=[HERE] * 40), grid=dict(b2=[(0.1, 0.0, 0.99, 0.99, 0.0)] * 39 + [(1.3, 0.0, 0.99, 0.97, 0.0)]))      # one where no place stands out, 1.3 px off
assert sc['ok'] is None and sc['verdict'] == NOT_ALL and sc['unsound'] == 1 and '1 where no place stands out' in sc['why'], sc['why']
rows, sc = fed(dict(a=[HERE] * 40))                         # every region read in its place in every picture: the pass
assert sc['ok'] is True and 'unsound' not in sc, sc['why']
for k in (4, 1):                                            # two regions away in the same picture, in four pictures or in one: no pass
    rows, sc = fed(dict(a=[HERE] * 40), grid=dict(b2=shifted(k), c3=shifted(k)))
    assert sc['ok'] is None and sc['verdict'] == NOT_ALL and sc['few'] == k and sc['regions_away'] == 0 and sc['regions_read'] == 12, (k, sc['why'])
rows, sc = fed(dict(a=[HERE] * 40), grid=dict(b2=shifted(2), c3=shifted(4)[:38] + shifted(2)[:2]))      # two regions away, never in the same picture: no alarm,
assert sc['ok'] is None and 'few' not in sc and sc['verdict'] == NOT_ALL and sc['unsound'] == 4 and sc['unsound_two'] == 0, sc['why']      # and no pass (four pictures, each with one region)
weak12 = [(0.1, 0.0, 0.6 + 0.15 * (k % 3), 0.6 + 0.15 * (k % 3), 0.0) for k in range(38)] + [(3.0, 0.0, 0.8, 0.5, 0.0)] * 2      # another place by less than the region's own scatter
rows, sc = fed(dict(a=[HERE] * 40), grid=dict(b2=weak12, c3=weak12))
assert sc['ok'] is None and 'few' not in sc and sc['regions_read'] == 12 and sc['unsound'] == 2 and sc['unsound_two'] == 2, sc['why']      # no alarm by it, and no pass
rows, sc = fed(dict(a=[HERE] * 20), grid=dict(b2=shifted(4)[20:]), n=20)      # four of twenty: over a tenth
assert sc['ok'] is False and sc['regions_away'] == 1, sc['why']
rows, sc = fed(dict(a=[HERE] * 12), grid=dict(b2=shifted(2)[28:]), n=12)      # two of twelve: over a tenth, and two pictures are not three
assert sc['ok'] is True and sc['regions_away'] == 0, sc['why']
rows, sc = fed(dict(a=[HERE] * 40), grid=dict(b2=[(0.1, 0.0, 0.6 + 0.15 * (k % 3), 0.6 + 0.15 * (k % 3), 0.0) for k in range(35)] + [(3.0, 0.0, 0.8, 0.5, 0.0)] * 5))
assert sc['ok'] is True and sc['regions_away'] == 0, sc['why']     # a region too: another place only by more than its own scatter over the pictures
rows, sc = fed(dict(a=[HERE] * 40), grid=dict(b2=[(0.1, 0.0, 0.99, 0.99, 0.0)] * 35 + [(3.0, 0.0, 0.8, 0.5, 0.0)] * 5))
assert sc['ok'] is False and sc['regions_away'] == 1, sc['why']
# ONE lag for a row of the pictures too. A picture that shows the thing on the state's path only at a lag of its own (not at the
# row's: the one lag at which the most pictures lie on that path) does not show it where the state has it: it earns the row
# no pass, is not excused from "clearly another frame's picture", and is not counted as "shown away" (too few to say that).
path48 = ring(np.arange(1, F + 1, dtype=np.float64))       # 12 px a frame


def shown_late(late, rim=0.0, earlier=(), at0=0.2, n=40):
    """The readings of n pictures that show a thing on the ring `late` frames late (a number, or one a picture). earlier: the
    pictures that are more like the plain picture of the frame before than of their own; at0: how like the plain picture
    of its own frame a picture is in the state's place, where the thing is shown off it."""
    late = np.broadcast_to(np.asarray(late, np.float64), (n,))
    d = ring(t40[:n] - late) - ring(t40[:n])
    return [(d[k, 0], d[k, 1], 0.97, 0.97, 0.0, None) if norm2(d[k]) <= 0.5 else (d[k, 0], d[k, 1], 0.95, at0, rim, None, (0.2, 0.9, 0.2, 0.2) if k in earlier else (0.2, 0.2, 0.2, 0.2))
            for k in range(n)]


def lag40(at, late=0.4, base=0.0):
    a = np.full(40, float(base))
    a[list(at)] = late
    return a


on_ring = dict(a=dict(gt=path48))
rows, sc = fed(dict(a=shown_late(0.0)), series=on_ring)
assert rows['a']['ok'] is True and 'lag_other' not in rows['a'] and rows['a']['motion']['ok'] is True, rows['a']
for late in (0.25, -0.25, 0.4):                             # what the allowance is for: every picture late by the same part of a frame
    rows, sc = fed(dict(a=shown_late(late)), series=on_ring)
    assert rows['a']['ok'] is True and rows['a']['verdict'] == 'shown where the state has it' and abs(rows['a']['lag'] - late) < 0.01 and rows['a']['lag_frames'] == 40, (late, rows['a'])
    assert 'lag_other' not in rows['a'] and rows['a']['there'] == 40 and rows['a']['strict']['max'] > 2.5, (late, rows['a'])
for rim in (0.0, 2.0):                                      # at the first look, and as the second look reads such a picture
    for k in (3, 2, 1):                                     # three pictures 0.4 of a frame late on the path, two, one; the others at their own frame
        rows, sc = fed(dict(a=shown_late(lag40(range(20, 20 + k)), rim=rim)), series=on_ring)
        assert rows['a']['ok'] is None and rows['a']['verdict'] == 'shown in its place, not at one lag' and rows['a']['lag_other'] == k and rows['a']['lag_row'] == 0.0, (rim, k, rows['a'])
        assert rows['a']['away'] == 0 and rows['a']['there'] == (40 if rim == 0 else 40 - k) and 4.0 < rows['a']['n'] < 5.5 and 'one lag for the series, not one for each' in rows['a']['why'], (rim, k, rows['a'])
        r2 = truth.record(with_b(result(G0), a=rows['a']), G0['meta'], 'S1', shot_frames=F)      # and the shot has no verdict by it
        assert r2['ok'] is None and r2['open'] is True and 'not at one lag' in r2['says'] and 'one lag' in r2['needs'], (r2['says'], r2['needs'])
for size, k, word in ((0.2, 3, None), (0.1, 3, None), (0.05, 3, True)):      # half the size (2.4 px), a quarter (1.2 px); 0.6 px lies inside the tolerance of the place itself
    rows, sc = fed(dict(a=shown_late(lag40(range(20, 20 + k), size))), series=on_ring)
    assert rows['a']['ok'] is word and (rows['a'].get('lag_other') == k if word is None else 'lag_other' not in rows['a']), (size, rows['a'])
rows, sc = fed(dict(a=shown_late(lag40(range(20, 23), 0.45, base=0.25))), series=on_ring)      # a film a quarter of a frame late, three pictures later still
assert rows['a']['ok'] is None and rows['a']['lag_other'] == 3 and abs(rows['a']['lag_row'] - 0.25) < 0.01 and 'the row\'s (0.25 frames late' in rows['a']['why'], rows['a']
rows, sc = fed(dict(a=shown_late(np.linspace(-0.4, 0.4, 40))), series=on_ring)      # a slow drift across the allowance: no lag holds more than a few pictures
assert rows['a']['ok'] is None and rows['a']['verdict'] == 'shown in its place, not at one lag' and rows['a']['lag_other'] >= 30 and rows['a']['there'] == 40, rows['a']
# such a picture is evidence of its moment like any other: two that are clearly another frame's fail the row, one is not enough
rows, sc = fed(dict(a=shown_late(lag40(range(20, 23)), earlier=(20, 21, 22))), series=on_ring)
assert rows['a']['ok'] is False and rows['a']['verdict'] == 'shown at another moment' and rows['a']['motion']['moment']['other'] == [21, 22, 23], rows['a']
rows, sc = fed(dict(a=shown_late(lag40(range(20, 23)), earlier=(20, 21))), series=on_ring)
assert rows['a']['ok'] is False and rows['a']['verdict'] == 'shown at another moment' and rows['a']['motion']['moment']['other'] == [21, 22], rows['a']
rows, sc = fed(dict(a=shown_late(lag40(range(20, 23)), earlier=(20,))), series=on_ring)
assert rows['a']['ok'] is None and rows['a']['motion']['moment']['other'] == [21] and rows['a']['lag_other'] == 3, rows['a']
rows, sc = fed(dict(a=shown_late(0.25, earlier=(20, 21), at0=0.6)), series=on_ring)      # at the row's own lag the likeness in the state's place of the picture's frame is measured
assert rows['a']['ok'] is True and rows['a']['motion']['moment']['other'] == [] and rows['a']['motion']['moment']['ok'] is True and rows['a']['motion']['moment']['told'] == 40, rows['a']      # where the thing is allowed not to be
rows, sc = fed(dict(a=shown_late(lag40(range(20, 23), 0.45, base=0.25), earlier=(20, 21), at0=0.6)), series=on_ring)      # (not so in the pictures that are off the row's lag)
assert rows['a']['ok'] is False and rows['a']['verdict'] == 'shown at another moment' and rows['a']['motion']['moment']['other'] == [21, 22], rows['a']
rows, sc = fed(dict(a=shown_late(lag40(range(20, 23), 0.0, base=0.25))), series=on_ring)      # a film a quarter of a frame late, three pictures on time: off the row's lag too
assert rows['a']['ok'] is None and rows['a']['lag_other'] == 3 and abs(rows['a']['lag_row'] - 0.25) < 0.01, rows['a']
rows, sc = fed(dict(a=shown_late(lag40((20, 21), 0.31, base=0.25), earlier=(20, 21), at0=0.6)), series=on_ring)      # 0.7 px from the row's lag: at it, to B_TOL
assert rows['a']['ok'] is True and rows['a']['motion']['moment']['other'] == [] and 'lag_other' not in rows['a'], rows['a']
unsure = (3.0, 0.0, 0.95, 0.20, 0.0, (0.0, 0.0, 3.0, 0.0))  # found 3 px beside the path, the two halves of the outline do not agree: neither there nor away, and the one-lag rule has nothing to say of it
rows, sc = fed(dict(a=shown_late(0.0)[:37] + [(3.0 * np.cos(0.15 * t_), 3.0 * np.sin(0.15 * t_)) + unsure[2:] for t_ in (38, 39, 40)]), series=on_ring)      # (across the path: on it at no lag)
assert rows['a']['ok'] is not False and rows['a']['there'] == 37 and rows['a']['away'] == 0 and 'lag_other' not in rows['a'], rows['a']
assert rows['a']['ok'] is None and rows['a']['verdict'] == NOT_ALL and rows['a']['unsound'] == 3, rows['a']      # and they earn no pass
# a thing that turns, held on the path by the plain picture carried along it (carry_over()): the moment such a picture shows is the lag the
# carried picture found, at the ROW's lag only; off it the picture is evidence of its moment like any other
held_at = lambda late: [(0.0, 0.0, 0.3, 0.2, 0.0, None, (0.2, 0.9, 0.2, 0.2) if l_ else (0.2, 0.2, 0.2, 0.2), (0.1, l_, 0.95, 1.0) + tuple(ring(t40[k_] - l_) - ring(t40[k_]))) if l_ else HERE + ((0.2, 0.2, 0.2, 0.2),)
                        for k_, l_ in enumerate(late)]
rows, sc = fed(dict(a=held_at(np.full(40, 0.25))), series=on_ring)      # every picture held a quarter of a frame late: the data's
assert rows['a']['ok'] is True and abs(rows['a']['lag'] - 0.25) < 0.01 and rows['a']['motion']['moment']['other'] == [] and abs(rows['a']['motion']['moment']['lag'] + 0.25) < 0.01, rows['a']
rows, sc = fed(dict(a=held_at(lag40(range(20, 23)))), series=on_ring)      # three pictures held 0.4 of a frame late, the others at their own frame
assert rows['a']['ok'] is False and rows['a']['verdict'] == 'shown at another moment' and rows['a']['motion']['moment']['other'] == [21, 22, 23], rows['a']
e_, fit_, at_, r0_ = truth.row_lag(np.array([r_[:2] for r_ in shown_late(lag40(range(20, 23)))], np.float64), lag40(range(20, 23)), path48, np.arange(1, F + 1), np.arange(1, 41))
assert e_ == 0.0 and fit_.sum() == 37 and at_[20:23].min() > 4.0 and at_[fit_].max() == 0.0, (e_, fit_.sum(), at_[18:25])
assert (r0_ == 0).all()                                    # at the pictures' own moment the row's place is the state's own
e_, fit_, at_, r0_ = truth.row_lag(np.array([r_[:2] for r_ in shown_late(0.25)], np.float64), np.full(40, 0.25), path48, np.arange(1, F + 1), np.arange(1, 41))
assert abs(e_ - 0.25) < 0.01 and fit_.all() and np.abs(r0_ - 3.0).max() < 0.05, (e_, r0_)      # a quarter of a frame late: the row's place lies 3 px from the state's own
late_ = lag40(range(19, 40), late=0.125)                   # 21 pictures an eighth of a frame late (1.5 px), 19 at their own frame: the row's lag is the 21's, by the pictures' 1 px
e_, fit_, at_, r0_ = truth.row_lag(np.array([r_[:2] for r_ in shown_late(late_)], np.float64), late_, path48, np.arange(1, F + 1), np.arange(1, 41))
assert abs(e_ - 0.125) < 0.01 and fit_.sum() == 21 and not fit_[:19].any() and at_[:19].min() > 1.0, (e_, fit_.sum(), at_[:3])
ones = np.ones(4)                                          # off_row(): found, on the path by its own lag, not at the row's; "no place stands out" excuses only where the row's place is the state's own
assert truth.off_row(0.95 * ones, np.array([0.2, 0.93, 0.93, 0.2]), np.array([0.0, 0.0, 0.0, 1.0]), 0.1 * ones, 3.0 * ones, np.array([0.0, 0.0, 3.0, 0.0])).tolist() == [True, False, True, False]
assert truth.off_row(0.95 * ones, 0.2 * ones, 0 * ones, np.array([0.1, 3.0, 0.1, 0.1]), np.array([3.0, 3.0, 0.9, 1.1]), 0 * ones).tolist() == [True, False, False, True]
assert not truth.off_row(0.45 * ones, 0.2 * ones, 0 * ones, 0.1 * ones, 3.0 * ones, 0 * ones).any()      # not found: no place is said
assert truth.off_row(0.95 * ones, np.array([0.6, 0.89, 0.91, 0.49]), 0 * ones, 0.1 * ones, 3.0 * ones, 0 * ones).tolist() == [True, True, False, True]      # no place stands out: as alike in the state's place, to B_GAIN
# the standing scene: one lag for the camera, over all regions; a picture in which two regions or more lie on the camera's path
# only at a lag of their own does not show the scene where the state has it
pan48 = np.stack([-9.0 * np.arange(1, F + 1, dtype=np.float64), 0.0 * np.arange(F)], axis=1)      # the camera moves the standing scene 9 px a frame
late_region = lambda at, late=0.4, base=0.0: [(-9.0 * (-l_), 0.0, 0.99, 0.99 if abs(l_) * 9.0 <= 0.5 else 0.2, 0.0) for l_ in lag40(at, late, base)]
rows, sc = fed(dict(a=[HERE] * 40), grid={k_: late_region((), base=0.25) for k_ in GRID12}, series=dict(camera_px=pan48))
assert sc['ok'] is True and sc['regions_read'] == 12 and 'lag_other' not in sc, sc['why']      # every region a quarter of a frame late in every picture: the data's
for k in (3, 1):
    rows, sc = fed(dict(a=[HERE] * 40), grid=dict(b2=late_region(range(20, 20 + k)), c3=late_region(range(20, 20 + k))), series=dict(camera_px=pan48))
    assert sc['ok'] is None and sc['verdict'] == 'shown in its place, not at one lag' and sc['lag_other'] == k and sc['lag_row'] == 0.0 and sc['regions_read'] == 12, (k, sc['why'])
    res_ = with_b(result(GL))
    res_['link_b']['scene'] = {k_: v_ for k_, v_ in sc.items() if k_ != '_raw'}
    r2 = truth.record(res_, GL['meta'], 'S1', shot_frames=F)      # a camera the data leads, shown so: no verdict
    assert r2['ok'] is None and r2['open'] is True and crow_of(r2)['shown'] == 'shown in its place, not at one lag' and 'at one lag' in crow_of(r2)['needs'], (r2['says'], crow_of(r2))
rows, sc = fed(dict(a=[HERE] * 40), grid=dict(b2=late_region(range(20, 23))), series=dict(camera_px=pan48))
assert sc['ok'] is not False and 'lag_other' not in sc, sc['why']   # one region alone is not the camera at another lag: something stands before it, or the region is flat;
assert sc['ok'] is None and sc['verdict'] == NOT_ALL and sc['unsound'] == 3 and sc['unsound_two'] == 0, sc['why']      # the pass it does not earn: three pictures in which a region read is 3.6 px off the camera's path at its one lag
rows, sc = fed(dict(a=[HERE] * 40), grid=dict(b2=late_region(range(20, 23), 0.05), c3=late_region(range(20, 23), 0.05)), series=dict(camera_px=pan48))
assert sc['ok'] is True and 'lag_other' not in sc, sc['why']        # 0.45 px: inside the tolerance of the place itself
across = lambda k: [(0.1, 0.0, 0.99, 0.99, 0.0)] * (40 - k) + [(0.0, 3.0, 0.99, 0.2, 0.0)] * k      # away across the camera's path: on it at no lag
rows, sc = fed(dict(a=[HERE] * 40), grid=dict(b2=across(4), c3=across(4)), series=dict(camera_px=pan48))
assert sc['ok'] is None and sc['verdict'] == NOT_ALL and 'lag_other' not in sc and sc['regions_away'] == 0 and sc['few'] == 4, sc['why']      # the one-lag rule has nothing to say of them; they are
res_ = with_b(result(GL))                                  # too few to say "away", and a standing scene with such pictures earns no pass
res_['link_b']['scene'] = {k_: v_ for k_, v_ in sc.items() if k_ != '_raw'}
r2 = truth.record(res_, GL['meta'], 'S1', shot_frames=F)
assert r2['ok'] is None and r2['open'] is True and crow_of(r2)['shown'] == NOT_ALL and 'in every picture' in crow_of(r2)['needs'], (r2['says'], crow_of(r2))
rows, sc = fed(dict(a=shown_late(lag40(range(20, 23)), earlier=(20, 21, 22))[:39] + [AWAY]), series=on_ring)      # a row that failed stays failed
assert rows['a']['ok'] is False and rows['a']['verdict'] == 'shown at another moment' and rows['a']['away'] == 1, rows['a']
rows, sc = fed(dict(a=shown_late(lag40(range(20, 23)))[:39] + [AWAY]), series=on_ring)      # both said of one row: the lag's word stays, the count of the others is there
assert rows['a']['ok'] is None and rows['a']['verdict'] == 'shown in its place, not at one lag' and rows['a']['few'] == 1 and rows['a']['lag_other'] == 3, rows['a']
print('one lag: pictures that show a thing (or the standing scene) on the state\'s path only at a lag of their own earn no pass and are evidence of their moment; '
      'a film late by a constant part of a frame passes')
print('every picture: a row with a picture that shows the thing away, or does not show it, by a reading that confirms itself earns no pass; pictures that say neither take nothing')
# EVERY picture read earns the pass (every()): found, by the first look, within B_TOL of the state's path at the row's one lag
snd_, nf_, sec_, flat_, far_ = truth.every(np.array([0.9, 0.4, 0.9, 0.9, 0.9, 0.9, 0.9, truth.B_ALIKE]), np.array([0.2, 0.2, 0.2, 0.2, 0.88, 0.2, 0.88, 0.2]),
                                           np.array([0.0, 0.0, 1.0, 2.0, 0.0, 0.0, 0.0, 0.0]), np.array([0.3, 0.3, 0.3, 0.3, 1.3, 1.3, 0.3, truth.B_TOL]))
assert snd_.tolist() == [True, False, False, False, False, False, True, True], snd_      # (as alike in the state's own place and within B_TOL: sound; at B_ALIKE and at B_TOL: sound)
assert nf_.tolist() == [False, True, True, False, False, False, False, False] and sec_.tolist() == [False, False, False, True, False, False, False, False], (nf_, sec_)
assert flat_.tolist() == [False, False, False, False, True, False, False, False] and far_.tolist() == [False, False, False, False, False, True, False, False], (flat_, far_)
assert not truth.every([0.9], [0.2], [0.0], [truth.B_TOL + 0.01])[0][0] and not truth.every([truth.B_ALIKE - 0.01], [0.2], [0.0], [0.3])[0][0]
fl_ = truth.every([0.9, 0.9, truth.B_ALIKE + 0.04], [0.6, 0.9 - truth.B_GAIN, truth.B_ALIKE - 0.01], [0.0] * 3, [1.3] * 3)
assert not fl_[3].any() and fl_[4].all(), fl_               # the best place better by B_GAIN or more, or the state's own place under B_ALIKE: a place stands out, the picture is found further away
assert truth.every_why((nf_, sec_, flat_, far_), [0.3, 0.3, 0.3, 0.3, 1.3, 1.3, 0.3, 1.0]) == (
    '2 not found under its outline and 1 found only by a second look, on smoothed pictures and 1 found up to 1.30 px from it and '
    '1 as alike in the state\'s own place as in the best one (no place stands out: they do not tell the place to 1.0 px)')
FLAT_OFF = (1.3, 0.0, 0.95, 0.93, 0.0, None)                # found 1.3 px off, as alike in the state's own place: no place stands out
for one_, word_ in ((AWAY[:5] + ((0.0, 0.0, 3.0, 0.0),), '1 found up to 3.00 px from it'), (AGAIN, '1 found only by a second look'), (FLAT_OFF, 'no place stands out')):
    rows, sc = fed(dict(a=[HERE] * 39 + [one_]))             # one such picture is enough
    assert rows['a']['ok'] is None and rows['a']['verdict'] == NOT_ALL and rows['a']['unsound'] == 1 and 'few' not in rows['a'] and word_ in rows['a']['why'], (one_, rows['a'])
    assert '1 of 40 pictures do not show it, by the first look, within 1.0 px of the state\'s path at the row\'s one lag (frames 40)' in rows['a']['why'], rows['a']['why']
    assert '39 of 40 pictures within 1.0 px' in rows['a']['why'] and '40 of 40' not in rows['a']['why'], rows['a']['why']      # the sentence counts what the row read: no picture further off is "within"
    r2 = truth.record(with_b(result(G0), a=rows['a']), G0['meta'], 'S1', shot_frames=F)
    assert r2['ok'] is None and r2['open'] is True and NOT_ALL in r2['says'] and 'in every picture' in r2['needs'], (r2['says'], r2['needs'])
rows, sc = fed(dict(a=[HERE] * 35 + [FLAT_OFF] * 5))        # "no place stands out" keeps its one use: five such pictures are no alarm (five that confirm themselves are: above),
assert rows['a']['ok'] is None and rows['a']['verdict'] == NOT_ALL and rows['a']['away'] == 0 and rows['a']['there'] == 40 and rows['a']['unsound'] == 5, rows['a']      # and it earns no pass
assert '5 as alike in the state\'s own place as in the best one (no place stands out: they do not tell the place to 1.0 px)' in rows['a']['why'] and '35 of 40 pictures within 1.0 px' in rows['a']['why'], rows['a']['why']
rows, sc = fed(dict(a=[HERE] * 39 + [(0.9, 0.0, 0.95, 0.93, 0.0, None)]))      # the same picture 0.9 px off: within B_TOL, sound
assert rows['a']['ok'] is True and 'unsound' not in rows['a'] and '40 of 40 pictures within 1.0 px' in rows['a']['why'], rows['a']
print('every picture: a pass is earned by every picture read (found, by the first look, within %.1f px of the state\'s path at the row\'s one lag); one that is not found, found only by a second look, '
      'found further off, or in which no place stands out is enough for no verdict; the camera\'s row the same, by every region read' % truth.B_TOL)
# A PICTURE THAT DOES NOT TELL the thing's place along its path (tells()): the plain picture of the state late, read like a delivered one
raw9 = np.clip(ref / ref.max(), 0.0, 1.0)                   # (the plain pictures as the passes keep them; the reader's own is toned)
ref9 = truth.tone(raw9)
path9 = np.zeros((4, 3, 1, 2))                              # the thing's path from its place on time: 8 px a frame along x
path9[:, 0, 0, 0], path9[:, 2, 0, 0] = -8.0, 8.0
late9 = lambda *shifts: (np.array([0.5, 0.25, 0.125]), [np.roll(raw9, int(s_), axis=1) for s_ in shifts])      # the state 0.5, 0.25, 0.125 frames late: 4, 2 and 1 px back along the path
rel9 = dict(whole=(path9, 1.0))
got = truth.tells(late9(-4, -2, -1), ref9, mask, 6, rel9, 2)
assert got == (1.0, 0.25, 2.0), got                         # read at the first step that moves it MORE than B_TOL (0.125 of a frame moves it 1 px: not that one), and found at its late place
assert truth.tells(late9(0, -2, 0), ref9, mask, 6, rel9, 2)[0] == 1.0 and truth.tells(late9(-4, 0, -1), ref9, mask, 6, rel9, 2) == (0.0, 0.25, 2.0)      # that step's picture and no other
late12 = lambda *shifts: (np.array([0.5, 0.25]), [np.roll(raw9, int(s_), axis=1) for s_ in shifts])      # 12 px a frame: the state a quarter of a frame late lies 3 px back
rel12 = dict(whole=(path9 * 1.5, 1.0))
assert truth.tells(late12(-6, -1), ref9, mask, 6, rel12, 2) == (0.0, 0.25, 3.0) and truth.tells(late12(-6, -2), ref9, mask, 6, rel12, 2) == (1.0, 0.25, 3.0)      # read 1 px back: nearer its place on time; 2 px back: NEARER the late place
assert truth.tells(late9(-4, -3, -1), ref9, mask, 6, rel9, 2)[0] == 1.0 and truth.tells(late9(-4, -4, -1), ref9, mask, 6, rel9, 2)[0] == 1.0      # read beyond the late place, 1 px and 2 px: nearer it (no distance is asked)
assert truth.tells(late9(-4, -2, -1), np.zeros_like(ref9), mask, 6, rel9, 2) == (0.0, 0.25, 2.0)      # an outline without contrast finds no place: it does not tell
slow9 = dict(whole=(path9 / 8.0, 1.0))                      # 1 px a frame: no step moves it more than B_TOL
assert all(np.isnan(x_) for x_ in truth.tells(late9(-4, -2, -1), ref9, mask, 6, slow9, 2))      # not tested
assert all(np.isnan(x_) for x_ in truth.tells(None, ref9, mask, 6, rel9, 2)) and all(np.isnan(x_) for x_ in truth.tells(late9(-4, -2, -1), ref9, mask, 6, None, 2))      # no late pictures (the shutter is closed), no path kept
assert all(np.isnan(x_) for x_ in truth.tells(late9(-4, -2, -1), ref9, mask, 6, rel9, None))
assert truth.tells(late9(-4, -2, -1), ref9, mask, 6, dict(own=(path9, 1.0)), 2) == (1.0, 0.25, 2.0)      # the thing's own path where the passes keep no other,
assert all(np.isnan(x_) for x_ in truth.tells(late9(-4, -2, -1), ref9, mask, 6, dict(whole=(path9 / 8.0, 1.0), own=(path9, 1.0)), 2))      # the path through the camera of each moment where they do
with tempfile.TemporaryDirectory() as tmp_:                 # load_late(): whichever files of the folder hold them
    np.savez_compressed(Path(tmp_) / 'fields_a.npz', frames=np.array([3, 4]), refl=np.arange(80, dtype=np.float16).reshape(2, 2, 4, 5), lates=np.array([0.5, 0.25]))
    np.savez_compressed(Path(tmp_) / 'fields_b.npz', frames=np.array([5]), ref=np.zeros((1, 4, 5)))
    got = truth.load_late(tmp_)
    assert sorted(got) == [3, 4] and got[4][0].tolist() == [0.5, 0.25] and got[4][1].shape == (2, 4, 5) and float(got[4][1][0, 0, 0]) == 40.0, got
    (Path(tmp_) / 'fields_a.npz').unlink()
    assert truth.load_late(tmp_) == {}                       # passes of a file whose shutter is closed keep none
NOT_TOLD = 'shown in its place, not told along its path'
SAME4 = (0.2, 0.2, 0.2, 0.2)
TOLD, UNTOLD = HERE + (SAME4, None, (1.0, 0.25, 1.6)), HERE + (SAME4, None, (0.0, 0.25, 1.6))
rows, sc = fed(dict(a=[TOLD] * 40))
assert rows['a']['ok'] is True and rows['a']['tell'] == dict(tested=40, untold=0, beyond=0), rows['a']
rows, sc = fed(dict(a=[HERE] * 40))                         # not tested (the shutter is closed, or half a frame moves it under B_TOL): nothing is asked
assert rows['a']['ok'] is True and rows['a']['tell'] == dict(tested=0, untold=0, beyond=0), rows['a']
for k in (40, 4, 1):                                        # EVERY picture read must tell: one that does not is enough
    rows, sc = fed(dict(a=[TOLD] * (40 - k) + [UNTOLD] * k))
    assert rows['a']['ok'] is None and rows['a']['verdict'] == NOT_TOLD and rows['a']['tell'] == dict(tested=40, untold=k, beyond=0, only=True, frames=list(range(41 - k, 41))), (k, rows['a'])
    assert ('%d of 40 pictures do not tell its place along its path to 1.0 px' % k) in rows['a']['why'] and 'The picture link is no witness of where along its path it' in rows['a']['why'], rows['a']['why']
    assert 'the plain picture of the state 0.25 frames late, which moves it 1.6 to 1.6 px, is read nearer its place on time than its late place' in rows['a']['why'], rows['a']['why']
rows, sc = fed(dict(a=[TOLD] * 39 + [FLAT_OFF + (SAME4, None, (0.0, 0.25, 1.6))]))      # what a picture that does not tell reads says nothing either way: it waits for the binding row,
assert rows['a']['ok'] is None and rows['a']['verdict'] == NOT_TOLD and rows['a']['tell'] == dict(tested=40, untold=1, beyond=1, only=True, frames=[40]) and 'unsound' not in rows['a'], rows['a']
rows, sc = fed(dict(a=[TOLD] * 38 + [UNTOLD] + [FLAT_OFF + (SAME4, None, (1.0, 0.25, 1.6))]))      # a picture that TELLS and is read further off is the row's own lack: the binding row cannot settle it
assert rows['a']['ok'] is None and rows['a']['verdict'] == NOT_ALL and rows['a']['unsound'] == 1 and rows['a']['tell'] == dict(tested=40, untold=1, beyond=0, only=False, frames=[39]), rows['a']
rows, sc = fed(dict(a=[TOLD] * 38 + [FLAT_OFF + (SAME4, None, (0.0, 0.25, 1.6))] + [FLAT_OFF + (SAME4, None, (1.0, 0.25, 1.6))]))      # (and only the picture that tells is counted there)
assert rows['a']['unsound'] == 1 and '1 of 40 pictures do not show it' in rows['a']['why'] and '1 as alike in the state\'s own place' in rows['a']['why'] and rows['a']['tell']['beyond'] == 1, rows['a']
rows, sc = fed(dict(a=[TOLD] * 38 + [UNTOLD] + [AWAY + (SAME4, None, (0.0, 0.25, 1.6))]))      # one that shows it away by a reading that confirms itself stays what it was: no pass, not for the binding row
assert rows['a']['ok'] is None and rows['a']['verdict'] == NOT_ALL and rows['a']['few'] == 1 and rows['a']['tell']['only'] is False, rows['a']
rows, sc = fed(dict(a=[TOLD] * 30 + [UNTOLD] * 5 + [AWAY + (SAME4, None, (0.0, 0.25, 1.6))] * 5))      # the alarms are untouched: over a tenth of the pictures away fail the row
assert rows['a']['ok'] is False and rows['a']['verdict'] == 'shown away from where the state has it' and 'tell' not in rows['a'], rows['a']
late3_ = [r_[:6] + ((r_[6] if len(r_) > 6 else SAME4), None, (0.0, 0.25, 1.6)) for r_ in shown_late(lag40(range(20, 23)), earlier=(20, 21, 22))]
rows, sc = fed(dict(a=late3_), series=on_ring)             # a row that failed by what its pictures show stays failed, whether they tell or not
assert rows['a']['ok'] is False and rows['a']['verdict'] == 'shown at another moment', rows['a']
# the shot: the file's row passes on every frame, and every picture either tells and shows the thing in its place, or is bound to the
# render of this file at its frame by a row from OUTSIDE (the farm's record, the frame rendered again): passed, and holding each of them
rows, sc = fed(dict(a=[TOLD] * 37 + [UNTOLD] * 3))
res_ = with_b(result(G0), a=rows['a'])
farm_ = lambda ok, frames=None: dict(what='the frames rendered again (made up)', ok=ok, frames=frames, why='made up')
r2 = truth.record(res_, G0['meta'], 'S1', shot_frames=F)
assert r2['ok'] is None and r2['open'] is True and NOT_TOLD in r2['says'] and r2['binding'] == dict(asked=True, pictures=3, what=None, ok=None, present=False, held=False), (r2['says'], r2['binding'])
assert '3 pictures do not tell where along its path a thing is' in r2['says'] and 'no row binds the delivered pictures to the render of this file at their own frames' in r2['says'], r2['says']
assert 'the row of the file against the data is not that witness' in r2['says'] and 'no pass by them and no fail' in r2['says'] and 'the farm\'s record' in r2['needs'], (r2['says'], r2['needs'])
assert r2['joined'] is True and r2['joined_any'] is True       # (a report beside the verdict: what the file's own row would make of it; never the verdict)
for b_, want_, word_ in ((farm_(True), True, 'are bound to the render of this file at their own frames by the frames rendered again (made up)'), (farm_(True, [38, 39, 40]), True, 'are bound to'),
                         (farm_(True, list(range(1, 41))), True, 'are bound to'), (farm_(False), None, '(the frames rendered again (made up)) failed'),
                         (farm_(None), None, '(the frames rendered again (made up)) gave no verdict'), (farm_('yes'), None, 'gave no verdict'), (farm_(1), None, 'gave no verdict'),
                         (farm_(True, [38, 39]), None, 'does not hold 1 of them'), (farm_(True, []), None, 'does not hold 3 of them'), ({}, None, 'no row binds the delivered pictures')):
    r2 = truth.record(res_, G0['meta'], 'S1', shot_frames=F, binding=b_)
    assert r2['ok'] is want_ and r2['open'] is (want_ is None) and word_ in r2['says'] and r2['binding']['held'] is (want_ is True) and r2['binding']['asked'] is True, (b_, r2['ok'], r2['says'], r2['binding'])
    assert ('NO VERDICT' in r2['says']) is (want_ is None) and (want_ is None or 'no pass by them' not in r2['says']), (b_, r2['says'])
G2 = passes(parts=dict(NAMED_a=['A'], NAMED_b=['B'], NAMED_free=['D']))      # two named things
for more_, want_ in ((dict(), True), (dict(b=dict(verdict='shown away from where the state has it', ok=False)), False),      # it settles nothing else: another named thing whose row failed,
                     (dict(b=dict(verdict=NOT_ALL, ok=None)), None), (dict(b=dict(verdict='shown in its place, its motion not told', ok=None)), None)):      # or has no verdict for a reason of its own
    r2 = truth.record(with_b(result(G2), a=rows['a'], **more_), G2['meta'], 'S1', shot_frames=F, binding=farm_(True))
    assert r2['ok'] is want_ and r2['binding']['pictures'] == 3, (more_, r2['ok'], r2['says'])
    r2 = truth.record(with_b(result(G2), a=rows['a'], **more_), G2['meta'], 'S1', shot_frames=F)
    assert r2['ok'] is (False if want_ is False else None) and r2['joined'] is want_ and r2['joined_any'] is want_, (more_, r2['ok'], r2['joined'], r2['says'])
r2 = truth.record(with_b(result(passes(film=state(off=(2.0, 0.0)))), a=rows['a']), G0['meta'], 'S1', shot_frames=F, binding=farm_(True))      # the file's own row failed: it stays failed
assert r2['ok'] is False, r2['says']
r2 = truth.record(with_b(result(passes(teeth=False)), a=rows['a']), G0['meta'], 'S1', shot_frames=F, binding=farm_(True))      # no self-test: no verdict, with it too
assert r2['ok'] is None, r2['says']
r2 = truth.record(with_b(result(G0), a=rows['a']), G0['meta'], 'S1', shot_frames=F + 12, binding=farm_(True))      # part of the shot: the same
assert r2['ok'] is None, r2['says']
for b_ in (None, farm_(True), farm_(False), farm_(None)):  # where every picture tells nothing is asked of it: what it says changes nothing, a pass stays a pass
    r2 = truth.record(with_b(result(G0)), G0['meta'], 'S1', shot_frames=F, binding=b_)
    assert r2['ok'] is True and r2['binding'] is None and r2['joined'] is True and r2['joined_any'] is True, (b_, r2['says'])
    r2 = truth.record(with_b(result(G0), a=dict(verdict=NOT_ALL, ok=None)), G0['meta'], 'S1', shot_frames=F, binding=b_)      # and a shot without a verdict for another reason keeps none
    assert r2['ok'] is None and r2['binding'] is None and r2['joined'] is None and r2['joined_any'] is None, (b_, r2['says'])
rows1, sc = fed(dict(a=[TOLD] * 39 + [FLAT_OFF + (SAME4, None, (0.0, 0.25, 1.6))]))      # a picture that does not tell and is read further off: the binding row settles it,
r2 = truth.record(with_b(result(G0), a=rows1['a']), G0['meta'], 'S1', shot_frames=F, binding=farm_(True, [40]))
assert r2['ok'] is True and r2['binding']['pictures'] == 1, r2['says']
r2 = truth.record(with_b(result(G0), a=rows1['a']), G0['meta'], 'S1', shot_frames=F)
assert r2['ok'] is None and r2['joined'] is None and r2['joined_any'] is True, (r2['joined'], r2['joined_any'])      # and of the two reports only the looser takes the file's row for it
# the frames the record asks the row from outside for, as the driver lists them (drivers/truthrun.py asked()): from the reading's own rows, held to the
# record's count; where the two disagree there is no list, and it is said. The record keeps the count alone, so the driver says its rule again
# (asking()): the lines are held to the reader's own, and the two to each other on every cell of the trial (TRIAL_ASKS below)
import copy as _copy  # noqa: E402
import inspect as _inspect  # noqa: E402
for res_x, want_ in ((res_, [38, 39, 40]), (with_b(result(G0), a=rows1['a']), [40])):
    r2 = truth.record(res_x, G0['meta'], 'S1', shot_frames=F)
    assert truthrun.asked(r2, res_x) == (want_, None) and r2['binding']['pictures'] == len(want_), (truthrun.asked(r2, res_x), r2['binding'])
    assert [r_['what'] for r_ in truthrun.asking(r2['rows'])] == ['target NAMED_a'], truthrun.asking(r2['rows'])
    for b_ in (farm_(True), farm_(False), farm_(True, [1])):                       # whatever the row from outside says: the frames asked are the reading's
        assert truthrun.asked(truth.record(res_x, G0['meta'], 'S1', shot_frames=F, binding=b_), res_x) == (want_, None), b_
for res_x in (with_b(result(G0)), with_b(result(G0), a=dict(verdict=NOT_ALL, ok=None)), with_b(result(G0), a=dict(verdict='shown away from where the state has it', ok=False))):
    r2 = truth.record(res_x, G0['meta'], 'S1', shot_frames=F)                      # nothing asks (every picture tells; a row that lacks something else; a row that failed)
    assert r2['binding'] is None and truthrun.asked(r2, res_x) == (None, None) and truthrun.asking(r2['rows']) == [], (r2['binding'], truthrun.asked(r2, res_x))
r2 = truth.record(res_, G0['meta'], 'S1', shot_frames=F)
for less_ in ([38, 39], [38, 39, 40, 41], []):                                      # a reading whose rows name other frames than the record counted: a frame less, a frame more, none
    res_x = _copy.deepcopy(res_)
    [b_ for b_ in res_x['link_b']['bodies'] if b_['body'] == 'a'][0]['tell']['frames'] = less_
    got_ = truthrun.asked(r2, res_x)
    assert got_[0] is None and 'the frames are not listed' in got_[1] and '%d picture(s) of 1 row(s)' % len(less_) in got_[1] and 'the record counts 3' in got_[1], got_
for bind_, word_ in ((dict(r2['binding'], pictures=2), 'the record counts 2'), (dict(r2['binding'], pictures=4), 'the record counts 4')):      # a record that counts another number
    got_ = truthrun.asked(dict(r2, binding=bind_), res_)
    assert got_[0] is None and 'the frames are not listed' in got_[1] and word_ in got_[1], got_
got_ = truthrun.asked(dict(r2, binding=None), res_)                                # a record that asks for nothing where a row of the reading does,
assert got_[0] is None and 'the record counts none that asks' in got_[1], got_
got_ = truthrun.asked(dict(r2, rows=[dict(r_, shown_tell=None) for r_ in r2['rows']]), res_)      # and one that asks where no row does
assert got_[0] is None and '0 picture(s) of 0 row(s)' in got_[1] and 'the record counts 3' in got_[1], got_
got_ = truthrun.asked(dict(r2, binding=dict(r2['binding'], pictures=0), rows=[dict(r_, shown_tell=None) for r_ in r2['rows']]), res_)      # (also where it counts none: no empty list for a row that is not there)
assert got_[0] is None and '0 picture(s) of 0 row(s)' in got_[1] and 'the record counts 0' in got_[1], got_
for name_ in ('named', 'unshown', 'only'):                 # the driver's three lines ARE the reader's (kit/truth.py record()): one changed without the other fails here
    line_k = [l_.split('#')[0].strip() for l_ in _inspect.getsource(truth.record).splitlines() if l_.strip().startswith(name_ + ' = ')]
    line_d = [l_.split('#')[0].strip() for l_ in _inspect.getsource(truthrun.asking).splitlines() if l_.strip().startswith(name_ + ' = ')]
    assert len(line_k) == 1 and line_k == line_d, (name_, line_k, line_d)
# TRIAL_ASKS begin
# every distinct set of rows of the trial of record (5,666 records of cells: every set of the trial, the candidate and its column c9x), each row cut down to what the rule reads of it (allowed, owes, led,
# ok, shown_ok; what it is; pictures that do not tell as its only lack; "-": the row has no such key), with the record's own answer (does it ask the row
# from outside): the driver's rule gives that answer on every one of them
TRIAL_ASKS = json.loads('''{"rows":[["-",false,false,false,null,"other",false],["-",false,false,null,null,"target",false],["-",false,true,false,false,"target",false],["-",false,true,false,null,"camera",false],["-",false,true,false,null,"other",false],["-",false,true,false,null,"other",true],["-",false,true,false,null,"target",false],["-",false,true,false,null,"target",true],["-",false,true,false,true,"camera",false],["-",false,true,false,true,"other",false],["-",false,true,false,true,"target",false],["-",false,true,null,false,"camera",false],["-",false,true,null,false,"target",false],["-",false,true,null,null,"target",false],["-",false,true,null,true,"camera",false],["-",false,true,null,true,"target",false],["-",false,true,true,false,"camera",false],["-",false,true,true,false,"other",false],["-",false,true,true,false,"target",false],["-",false,true,true,null,"camera",false],["-",false,true,true,null,"other",false],["-",false,true,true,null,"target",false],["-",false,true,true,null,"target",true],["-",false,true,true,true,"camera",false],["-",false,true,true,true,"other",false],["-",false,true,true,true,"target",false],["-",true,false,null,null,"camera",false],["-",true,false,null,true,"camera",false],[false,false,true,false,null,"camera",false],[false,false,true,false,null,"other",false],[false,false,true,false,null,"target",false],[false,false,true,false,null,"target",true],[false,false,true,false,true,"camera",false],[false,false,true,false,true,"other",false],[false,false,true,false,true,"target",false],[false,false,true,null,null,"target",false],[false,false,true,true,false,"camera",false],[false,false,true,true,false,"other",false],[false,false,true,true,false,"target",false],[false,false,true,true,null,"camera",false],[false,false,true,true,null,"other",false],[false,false,true,true,null,"other",true],[false,false,true,true,null,"target",false],[false,false,true,true,null,"target",true],[false,false,true,true,true,"camera",false],[false,false,true,true,true,"other",false],[false,false,true,true,true,"target",false],[false,true,false,null,null,"camera",false],[false,true,false,null,true,"camera",false]],"sets":[[[0,2,3,6],false],[[0,2,6,19],false],[[0,3,6],false],[[0,3,18,21],false],[[0,3,21],false],[[0,6,19],false],[[0,6,19,21],false],[[0,8,10],false],[[0,10,23],false],[[0,10,25],false],[[0,18,19,21],false],[[0,19,21],false],[[0,23,25],false],[[0,25],false],[[1],false],[[1,23],false],[[3,6],false],[[3,10],false],[[3,21],false],[[3,22],true],[[4,5,6,7],false],[[4,6],false],[[4,6,9,10],false],[[4,6,10],false],[[4,6,10,24],false],[[5,7],false],[[6],false],[[6,7],false],[[6,7,10],false],[[6,8],false],[[6,8,10],false],[[6,10],false],[[6,10,14],false],[[6,10,20,21,24],false],[[6,10,23],false],[[6,10,26],false],[[6,14],false],[[6,19],false],[[6,21],false],[[6,23],false],[[6,24],false],[[6,26],false],[[7],false],[[7,8],false],[[7,8,10],false],[[7,10],false],[[7,10,23],false],[[7,19],false],[[7,21,22],true],[[7,22],true],[[7,23],false],[[7,25],false],[[8,10],false],[[8,21],false],[[9,10],false],[[9,24,25],false],[[10],false],[[10,14],false],[[10,19],false],[[10,23],false],[[10,23,25],false],[[10,24],false],[[10,25],false],[[10,26],false],[[11,12],false],[[11,12,13],false],[[12],false],[[12,14],false],[[13],false],[[13,14],false],[[13,14,15],false],[[13,21],false],[[14,15],false],[[16,18],false],[[16,18,21],false],[[16,18,25],false],[[16,21],false],[[17,18],false],[[17,18,20],false],[[17,18,20,21],false],[[17,18,21,24],false],[[17,20,21],false],[[18],false],[[18,19],false],[[18,19,21],false],[[18,20,21,24],false],[[18,20,21,25],false],[[18,21],false],[[18,21,23],false],[[18,22],true],[[18,23],false],[[18,23,25],false],[[18,24],false],[[18,25],false],[[18,26],false],[[19,21],false],[[19,21,25],false],[[19,22],true],[[19,25],false],[[20,21],false],[[20,21,24],false],[[20,21,24,25],false],[[20,21,25],false],[[21],false],[[21,22],true],[[21,22,25],true],[[21,23],false],[[21,23,25],false],[[21,24],false],[[21,25],false],[[21,25,26],false],[[21,25,27],false],[[21,26],false],[[21,27],false],[[22],true],[[22,23],true],[[22,23,25],true],[[22,25],true],[[23,25],false],[[24,25],false],[[25],false],[[25,26],false],[[25,27],false],[[28,30],false],[[28,30,31],false],[[28,31],false],[[28,42],false],[[28,43],true],[[29,30],false],[[29,30,33,34],false],[[29,30,34],false],[[29,30,34,45],false],[[30],false],[[30,31],false],[[30,31,34],false],[[30,32],false],[[30,34],false],[[30,34,47],false],[[30,39],false],[[30,42],false],[[30,44],false],[[30,47],false],[[31],false],[[31,32],false],[[31,32,34],false],[[32,34],false],[[32,42],false],[[33,34],false],[[34],false],[[34,44],false],[[34,46],false],[[34,47],false],[[35,42],false],[[36,38],false],[[36,38,42],false],[[36,38,46],false],[[36,42],false],[[37,38],false],[[37,38,40],false],[[37,38,40,42],false],[[37,40,42],false],[[38],false],[[38,39],false],[[38,39,42],false],[[38,42],false],[[38,42,44],false],[[38,44],false],[[38,46],false],[[38,47],false],[[39,42],false],[[39,42,43],true],[[39,42,46],false],[[39,43],true],[[39,46],false],[[40,41,42,43],true],[[40,42],false],[[40,42,45,46],false],[[40,42,46],false],[[41,42,43],true],[[41,43],true],[[42],false],[[42,43],true],[[42,43,46],true],[[42,43,46,47],true],[[42,44],false],[[42,44,46],false],[[42,46],false],[[42,46,47],false],[[42,46,48],false],[[42,47],false],[[42,48],false],[[43],true],[[43,44],true],[[43,44,46],true],[[43,46],true],[[44,46],false],[[45,46],false],[[46],false],[[46,47],false],[[46,48],false]]}''')
for set_x, asks_x in TRIAL_ASKS['sets']:
    rows_x = []
    for sig_x in (TRIAL_ASKS['rows'][i_] for i_ in set_x):
        row_x = {k_: v_ for k_, v_ in zip(('allowed', 'owes', 'led', 'ok', 'shown_ok'), sig_x[:5]) if v_ != '-'}
        rows_x.append(dict(row_x, what={'target': 'target X', 'camera': 'camera', 'other': 'body x'}[sig_x[5]], **(dict(shown_tell=dict(only=True)) if sig_x[6] else {})))
    assert bool(truthrun.asking(rows_x)) is asks_x, (set_x, asks_x, [r_['what'] for r_ in truthrun.asking(rows_x)])
assert len(TRIAL_ASKS['sets']) == 200 and sum(a_ for _s, a_ in TRIAL_ASKS['sets']) == 24, len(TRIAL_ASKS['sets'])
# TRIAL_ASKS end
# the shot's one digest made of the frames' own (one read of the files): the reader's digest_pictures() number, on the check value of the row's form
with tempfile.TemporaryDirectory() as tmp:
    two_ = {}
    for f_, text_ in ((1, b'a'), (2, b'b')):
        two_[f_] = str(Path(tmp) / ('%d.png' % f_))
        Path(two_[f_]).write_bytes(text_)
    each_ = truthrun.frame_digests(truth, two_)
    assert each_ == {1: 'ca978112ca1bbdcafac231b39a23dc4da786eff8147c4e72b9807785afee48bb', 2: '3e23e8160039594a33894f6564e1b1348bbd7a0088d42c4acb73eeaed59c009d'}, each_
    assert truthrun.shot_digest(each_) == truth.digest_pictures(two_) == '528fa36215683ea36af8cf578ba5c6212c6481aaca4c2cf2f458b12655905050', (truthrun.shot_digest(each_), truth.digest_pictures(two_))
    assert truthrun.shot_digest(truthrun.frame_digests(truth, {2: two_[2], 1: two_[1]})) == truth.digest_pictures(two_)      # by the frame's number, whatever the order given
    gone_ = {1: two_[1], 2: two_[2], 3: str(Path(tmp) / 'none.png')}                       # a file that cannot be read: the same number as the reader's, and not the two-picture one
    assert truthrun.frame_digests(truth, gone_)[3] is None and truthrun.shot_digest(truthrun.frame_digests(truth, gone_)) == truth.digest_pictures(gone_) != truth.digest_pictures(two_)
    Path(two_[2]).write_bytes(b'c')                                                # one picture exchanged: its own digest moves, the other's does not, and the shot's does
    assert truthrun.frame_digests(truth, two_)[1] == each_[1] and truthrun.frame_digests(truth, two_)[2] != each_[2] and truthrun.shot_digest(truthrun.frame_digests(truth, two_)) != truthrun.shot_digest(each_)
assert truthrun.frame_digests(truth, None) is None and truthrun.frame_digests(truth, {}) is None and truthrun.shot_digest(None) is None and truthrun.shot_digest({}) is None and truth.digest_pictures({}) is None
twelve_ = {f_: '%064x' % f_ for f_ in range(1, 13)}       # a record's frames are text keys: still by the frame's number (2 before 10)
assert truthrun.shot_digest({str(f_): d_ for f_, d_ in twelve_.items()}) == truthrun.shot_digest(twelve_) != truthrun.shot_digest({f_: twelve_[13 - f_] for f_ in twelve_})
print('a picture that does not tell: the late plain picture read like a delivered one says which; one such picture gives the row no verdict; the shot passes only with a row from outside '
      'that passed and holds every such picture; absent, failed, without a verdict or one picture short it is NO VERDICT')
print('the frames asked: the driver lists the frames whose picture the record asks the row from outside for, from the reading\'s own rows, only where their number is the '
      'record\'s; its rule is the reader\'s, line for line; one read of the delivered files gives a digest a frame and, of those, the shot\'s one (the reader\'s number)')
# the measures by name: a row's px says what it is measured on
r_ = truth.record(with_b(result(G0)), G0['meta'], 'S1', shot_frames=F)
assert 'a row\'s px is of the farthest corner of the thing\'s own box, or of the middle of what is seen of it, as the row says' in r_['says'], r_['says']
assert all(r__.get('by') in ('the farthest corner of its own box', 'the middle of what is seen of it') and ('[px: %s]' % r__['by']) in r__['why']
           for r__ in result(G0)['link_a']['bodies'] if r__.get('n') is not None), result(G0)['link_a']['bodies']
rows, sc = fed(dict(a=[HERE] * 40))
assert rows['a']['by'] == 'the shift of its picture under its outline' and '[px: the shift of its picture under its outline]' in rows['a']['why'], rows['a']
# what look_alikes() says of every picture reaches the row
kept_data = G0['meta']['data']
G0['meta']['data'] = dict(kept_data, look=dict(A=['s', 'm1', 'k'], B=['s', 'm2', 'k'], C=['s', 'm3', 'k']))      # three surfaces: tones can tell
rows, sc = fed(dict(a=[HERE] * 40, b=[HERE] * 40), twins=[('a', 'b', 0.9, False), ('b', 'a', 0.9, True)])
assert rows['a']['ok'] is None and rows['a']['verdict'] == 'shown in its place, not told from b' and rows['a']['twin']['apart'] == 0.0, rows['a']
assert rows['b']['ok'] is True and rows['b']['twin'] == dict(body='a', alike=0.9, pictures=40, apart=1.0, usual=0.9), rows['b']
rows, sc = fed(dict(a=[HERE] * 40, b=[HERE] * 40), twins=[('a', 'b', 0.9, False)] * 1, n=40)
rows1, _sc = fed(dict(a=[HERE] * 40, b=[HERE] * 40), twins=[])
assert rows1['a']['ok'] is True and rows1['b']['ok'] is True
G0['meta']['data'] = dict(kept_data, look=dict(A=['s', 'm1', 'k'], B=['s2', 'm1', 'k'], C=['s', 'm3', 'k']))     # a and b of one surface: their tones say nothing
rows, sc = fed(dict(a=[HERE] * 40, b=[HERE] * 40), twins=[('a', 'b', 0.9, False), ('b', 'a', 0.9, True)])
assert rows['a']['ok'] is None and rows['b']['ok'] is None and rows['b']['verdict'] == 'shown in its place, not told from a' and rows['b']['twin']['apart'] is None, rows['b']
G0['meta']['data'] = kept_data                             # passes that keep no record of the surfaces: the same
rows, sc = fed(dict(a=[HERE] * 40, b=[HERE] * 40), twins=[('a', 'b', 0.9, False), ('b', 'a', 0.9, True)])
assert rows['a']['ok'] is None and rows['b']['ok'] is None and rows['b']['twin']['apart'] is None, rows['b']
# one picture of the sample in which the other reads as this one is enough
G0['meta']['data'] = dict(kept_data, look=dict(A=['s', 'm1', 'k'], B=['s', 'm2', 'k'], C=['s', 'm3', 'k']))
one_alike = [[('a', 'b', 0.88 if f_ == 17 else 0.47, None)] for f_ in range(1, 41)]
old_one = truth._b_one
try:
    def one_f(f, _rows=dict(a=[HERE] * 40, b=[HERE] * 40)):
        bod = [(g_, f, 400.0) + tuple(r_[f - 1][:5]) + (0.2, 0.2, 0.2, 0.2) + (0.0, 0.0, 0.0, 0.0) + (0.2, 0.2) + (np.nan,) * 9 for g_, r_ in _rows.items()]
        return bod, [(k_, f, 0.1, 0.0, 0.99, 0.99, 0.0) for k_ in GRID12], None, one_alike[f - 1]
    truth._b_one = one_f
    rows17, _sc = truth.link_b(G0, np.arange(1, 41), dict(idx=None, ref=None), {f_: f_ for f_ in range(1, 41)}, None)
finally:
    truth._b_one = old_one
    G0['meta']['data'] = kept_data
rows17 = {r_['body']: r_ for r_ in rows17}
assert rows17['a']['ok'] is None and rows17['a']['twin']['alike'] == 0.88 and rows17['a']['twin']['usual'] == 0.47 and rows17['b']['ok'] is True, rows17['a']
r = truth.alikes(dict(shown_row(), verdict='shown away from where the state has it', ok=False), dict(b=[0.99]))
assert r['ok'] is False and r['verdict'] == 'shown away from where the state has it'      # a row that failed stays failed
assert truth.alikes(shown_row(), None)['ok'] is True and truth.alikes(shown_row(), {})['ok'] is True
r2 = truth.record(with_b(result(G0), a=dict(verdict='shown in its place, not told from b', ok=None)), G0['meta'], 'S1', shot_frames=F)
assert r2['ok'] is None and r2['open'] is True and 'a mark in the delivered pictures' in r2['needs'], (r2['says'], r2['needs'])
# 2. a tremble keyed by hand on a camera no channel leads, in the pictures only (pendulum and roll keyed, camshake 0.1 and 0.5 at P: 0.17 to 0.90 px):
#    the file moves the camera beside the data, so the shot has no verdict whatever the pictures show
GK = with_data(led_cam(), camera_led=False, beside_camera=[dict(kind='Object', id='CAM_S1', curves=7, paths=['location', 'rotation_quaternion'])])
GK['film_an_cam'] = np.stack([cam_at(f48 + sub) for sub in SUBS], axis=1)
for told in (True, None, False):
    r2 = truth.record(scene_b(result(GK), told=told, why='made up'), GK['meta'], 'S1', shot_frames=F)
    assert r2['ok'] is None and r2['open'] is True and crow_of(r2)['owes'] is True and crow_of(r2)['beside'][0]['id'] == 'CAM_S1', (told, r2['says'])
# 3. a camera the data leads that trembles under what the pictures can tell, shown a frame late or 1.3 times as large (tremble px0.02 camshift 1 at P
#    in four forms, px0.1 camscale 1.3 at P: 0.04 to 0.05 px from its place): its motion in the pictures is not told, so no verdict
fr = np.arange(1, 61, dtype=np.float64)
for amp in (0.02, 0.05, 0.1, 0.18, 0.9):
    c = truth.camera_shown(100.0 + amp * np.stack([np.sin(1.3 * fr), np.cos(1.3 * fr)], axis=1), fr, list(fr), 0.05)
    assert c['moves'] is True and c['told'] is False, (amp, c)
    r2 = truth.record(scene_b(result(GL), **c), GL['meta'], 'S1', shot_frames=F)
    assert r2['ok'] is None and r2['open'] is True and crow_of(r2)['shown'] == 'shown in its place, its motion not told', (amp, r2['says'])
# 4. no body's motion is told by the pictures (gears default and twins right, vibrate default right and scale 0.9, vibrate px0.05 scale 0.7): no verdict
untold = dict(verdict='shown in its place, its motion not told', ok=None)
r2 = truth.record(with_b(result(G0), a=untold, b=untold, c=untold), G0['meta'], 'S1', shot_frames=F)
assert r2['ok'] is None and r2['open'] is True and 'target NAMED_a (shown in its place, its motion not told)' in r2['says'], r2['says']
print('record: bodies that look the same are not told apart, a camera the file moves beside the data and a tremble the pictures cannot tell give NO VERDICT, never a pass')


# ---------------------------------------------------------------- with the picture's row
def pic_as_it_is():
    rows = [dict(what='target NAMED_a', agreement=0.31, ok=None), dict(what='grid a1', agreement=0.95, ok=True),
            dict(what='grid a2', agreement=0.22, ok=None), dict(what='grid a3', agreement=None, ok=None)]
    return dict(kind='picture', title='The picture against the data: S1', ok=None, open=True, rows=rows, says='made up.', table=dict(cols=[('what', 'what')], rows=rows))


def pic_exposed(first=True):
    rows = [dict(what='target T1', led=True, ok=first), dict(what='target NAMED_a', led=True, ok=None), dict(what='target T3', led=True, ok=None),
            dict(what='grid a1', led=True, ok=True), dict(what='grid a2', led=True, ok=True), dict(what='grid a3', led=True, ok=None), dict(what='grid a4', led=False, ok=None)]
    return dict(kind='picture', title='The picture against the data: S1', ok=None if first else False, open=bool(first), by='exposed', rows=rows, says='made up.')


def tr(ok=True, shown=True, judges=True, more=()):
    rows = [dict(what=w, led=True, verdict='faithful' if ok else 'too occluded to tell', px=0.01, frames=F, of=F, ok=ok, shown='shown where the state has it',
                 shown_px=0.2, shown_ok=shown) for w in ('target NAMED_a',) + tuple(more)]
    return dict(kind='truth', shot='S1', ok=True, judges=judges, rows=rows)


p = truth.compose(pic_as_it_is(), tr())                     # the one named thing is settled: the regions that are no named thing neither earn nor block
assert p['ok'] is True and p['settled'] == 1 and p['rows'][0]['settled']['by'] == 'truth' and p['rows'][0]['ok'] is None and p['owed_after'] == [], p
assert ('truth', 'the render passes say') in p['table']['cols'] and 'faithful' in p['rows'][0]['truth']
for t2 in (tr(shown=None), tr(ok=None), tr(judges=False)):  # not shown in the pictures; not told in the render; a report: nothing is settled,
    p = truth.compose(pic_as_it_is(), t2)                   # and a region that is no named thing and passed earns no pass
    assert p['ok'] is None and p['open'] is True and not p.get('settled') and 'settled' not in p['rows'][0], (t2, p)
p = truth.compose(pic_as_it_is(), tr(more=('grid a2',)))    # a region that is no named thing is never settled, whatever the passes say of that name
assert 'settled' not in p['rows'][2] and p['settled'] == 1, p
p = pic_as_it_is()
p['rows'][0]['agreement'] = None                            # a named thing the data does not move in the picture's row: not settled, and no pass
p = truth.compose(p, tr())
assert 'settled' not in p['rows'][0] and p['ok'] is None and not p['settled'], p
p = pic_as_it_is()
p['rows'][0]['ok'] = True                                   # a row that has a verdict is not marked: nothing is settled, nothing is changed
p = truth.compose(p, tr())
assert 'settled' not in p['rows'][0] and p['ok'] is None and not p['settled'], p
p = dict(pic_as_it_is(), ok=True, open=False)               # a verdict of the picture's record is never changed
p = truth.compose(p, tr())
assert p['ok'] is True and 'owed_after' not in p, p
p = dict(pic_as_it_is(), not_checked=True)                  # a record that could not be made stays that
p = truth.compose(p, tr())
assert p['ok'] is None and 'owed_after' not in p, p
p = dict(pic_as_it_is(), camera=dict(ok=False))             # the camera's own finding is bad: the shot fails
p = truth.compose(p, tr())
assert p['ok'] is False, p
p = pic_as_it_is()
p['rows'][2]['ok'] = False                                  # a region that is no named thing can still fail the shot
p = truth.compose(p, tr())
assert p['ok'] is False and p['settled'] == 1, p
p = pic_as_it_is()
for r in p['rows'][1:]:
    r['ok'] = True                                         # every region passed and the named thing is not told: no verdict
p = truth.compose(p, tr(shown=None))
assert p['ok'] is None and p['open'] is True, p
p = truth.compose(pic_exposed(), tr())                      # one of the two owed is settled: the other is still owed
assert p['ok'] is None and p['open'] is True and p['settled'] == 1 and p['owed_after'] == ['target T3'], p
p = truth.compose(pic_exposed(), tr(more=('target T3',)))
assert p['ok'] is True and p['open'] is False and p['settled'] == 2 and p['owed_after'] == [], p
p = truth.compose(pic_exposed(first=False), tr(more=('target T1', 'target T3')))      # a row that fails stays failed, and so does the shot
assert p['ok'] is False and p['rows'][0]['ok'] is False and 'disagree' in p['says'] and 'owed_after' not in p, p
ok, words = truth.both(truth.compose(pic_exposed(), tr(more=('target T3',))), tr())
assert ok is True and 'as expected' in words
# a record that does not itself say "as expected" makes no pass of the picture's row, whatever it settles
t2 = tr(more=('target T3',))
t2['rows'].append(dict(what='body other', led=True, verdict='deviates', px=3.0, ok=False, shown='shown where the state has it', shown_ok=True))
p = truth.compose(pic_exposed(), dict(t2, ok=False))
assert p['ok'] is None and p['settled'] == 2 and p['owed_after'] == ['the render: body other'] and 'stays without a verdict' in p['says'], p
p = truth.compose(pic_exposed(), dict(tr(more=('target T3',)), ok=None))
assert p['ok'] is None and p['settled'] == 2 and p['owed_after'] == ['the render: no verdict'], p
t2 = tr(more=('target T3',))
t2['rows'][1].update(shown='shown away from where the state has it', shown_ok=False)
p = truth.compose(pic_exposed(), dict(t2, ok=False))
assert p['ok'] is None and p['settled'] == 1 and p['owed_after'] == ['target T3', 'the render: target T3'], p
ok, words = truth.both(pic_exposed(), dict(tr(), ok=None))
assert ok is None and 'open' in words
one = [dict(what='target T')]                             # the rule itself, case by case: a pass is earned by a named row that passed, never left over
assert truth.shot_rule(one, [], []) is True and truth.shot_rule(one, [], [], True) is True
assert truth.shot_rule([], [], []) is None                 # nothing named passed: no verdict, whatever else there is
assert truth.shot_rule(one, one, []) is None               # a named thing not told: no verdict
assert truth.shot_rule(one, [], one) is False and truth.shot_rule([], one, one) is False      # anything failed: not as expected
assert truth.shot_rule(one, [], [], False) is False and truth.shot_rule([], [], [], False) is False      # the camera's own finding is bad
print('with the picture\'s row: settled only by a faithful and shown row; the named things earn the pass, any failed region fails; a verdict is never changed')


# one statement on a camera the file moves beside the data: the proof's camera record takes the truth row's finding, and says where it is from
steady = lambda: dict(kind='camera', shot='S1', ok=None, open=False, verdict='moved by the data and by a steady move beside it', says='made up.')
crow3 = lambda **kw: dict(kind='truth', shot='S1', ok=False, judges=True, rows=[dict(dict(what='camera', led=True, verdict='deviates', px=65.5, ok=False), **kw)])
c = truth.camera_once(steady(), crow3())
assert c['ok'] is False and c['truth']['verdict'] == 'deviates' and 'The render against the data' in c['says'] and '65.5 px' in c['says'], c
c = truth.camera_once(steady(), crow3(led=False, verdict='moved beside the data', ok=None, owes=True, px=12.4))      # owed: said once, still no verdict
assert c['ok'] is None and c['truth']['verdict'] == 'moved beside the data' and 'the contract owes its word' in c['says'], c
for cam_, tr_ in ((dict(steady(), ok=True, verdict='moved by the data alone'), crow3()), (dict(steady(), ok=False), crow3()),      # a verdict is never changed;
                  (steady(), dict(crow3(), judges=False)), (steady(), crow3(verdict='faithful', ok=True)), (steady(), dict(crow3(), rows=[])), (steady(), None)):
    c = truth.camera_once(cam_, tr_)                        # a report settles nothing; a faithful row, or none, says nothing new
    assert c['ok'] is cam_['ok'] and 'truth' not in c and c['says'] == 'made up.', (cam_, tr_, c)
assert truth.camera_once(None, crow3()) is None


def tr_cam(ok=True, shown=True, led=True, **kw):
    t = tr()
    t['rows'].append(dict(what='camera', led=led, verdict='faithful' if ok else 'deviates' if ok is False else 'not told', px=0.01, ok=ok, shown_ok=shown, **kw))
    return t


def pic_cam(verdict):
    return dict(pic_as_it_is(), camera=dict(verdict=verdict, ok=None))


BOUND = 'data.no_noise is "bound"'
for t2, pic, word, owed in (
        (tr_cam(), pic_as_it_is(), True, []),                                                    # the camera faithful and its motion shown
        (tr_cam(shown=None), pic_as_it_is(), None, ['camera']),                                  # its motion not told by the pictures
        (tr_cam(ok=None, shown=None), pic_as_it_is(), None, ['camera']),                         # not told in the render
        (tr_cam(shown=None), pic_cam('moved by the data alone'), True, []),                      # this row's own exact finding says it: never replaced
        (tr_cam(ok=None, shown=None), pic_cam('moved by the data alone'), True, []),
        (tr_cam(shown=None), pic_cam('moved by the data and by a steady move beside it'), None, ['camera']),
        (tr_cam(ok=False), pic_cam('moved by the data alone'), None, ['camera']),                # away in the passes (a lens the file changes: the exact row has no lens in it)
        (tr_cam(ok=None, shown=None, led=False, owes=True, beside=[dict(id='CAM')]), pic_as_it_is(), None, ['camera']),      # no channel leads it and the file moves it
        (tr_cam(ok=None, shown=None, led=False, owes=True), pic_cam('moved by the data and by a steady move beside it'), None, ['camera']),
        (tr_cam(ok=None, shown=None, led=False, allowed=BOUND), pic_as_it_is(), True, []),       # the contract leaves it to its author
        (tr_cam(ok=None, shown=None, allowed=BOUND), pic_as_it_is(), True, []),
        (tr_cam(ok=None, shown=None, led=False), pic_as_it_is(), True, [])):                     # no channel leads it and it stands still: no thing of this shot
    p = truth.compose(pic, t2)
    assert p['ok'] is word and p['owed_after'] == owed and p['settled'] == 1, (t2['rows'][-1], pic.get('camera'), p['ok'], p['owed_after'])
print('compose: the camera is a thing of the shot: away, not told or not shown it withholds the pass, unless the picture\'s own exact row says the data alone moves it')

# ---------------------------------------------------------------- the bytes a record was made of
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    blend, data = tmp / 'shot.blend', tmp / 'data'
    data.mkdir()
    blend.write_bytes(b'a saved shot')
    (data / 'channels.npz').write_bytes(b'the data')
    pics = {}
    for f in (1, 2, 3):
        pics[f] = str(tmp / ('%04d.png' % f))
        Path(pics[f]).write_bytes(b'picture %d' % f)
    assert truth.read(tmp / 'truth', 'S1', blend, data)['open'] is True          # no record: owed when it judges
    assert truth.read(tmp / 'truth', 'S1', blend, data, judge=False)['open'] is False
    (tmp / 'truth' / 'S1').mkdir(parents=True)
    made = dict({k: v for k, v in rec.items() if k != 'table'}, file_sha256=truth.digest(blend), data_sha256=truth.digest(data / 'channels.npz'),
                pictures_sha256=truth.digest_pictures(pics), pictures_frames=sorted(pics))
    (tmp / 'truth' / 'S1' / 'truth.json').write_text(json.dumps(made))
    got = truth.read(tmp / 'truth', 'S1', blend, data, pictures=pics)
    assert got['ok'] is True and got['table']['rows'] == got['rows'] and len(got['rows']) == 4, got
    assert truth.read(tmp / 'truth', 'S1', blend, data, judge=False, pictures=pics)['would'] == 'as expected'
    Path(pics[2]).write_bytes(b'rendered again')
    got = truth.read(tmp / 'truth', 'S1', blend, data, pictures=pics)
    assert got['ok'] is None and got['open'] is True and 'other delivered pictures' in got['says'], got
    blend.write_bytes(b'another saved shot')
    got = truth.read(tmp / 'truth', 'S1', blend, data)
    assert got['ok'] is None and 'another shot file' in got['says'] and got['needs'], got
    blend.write_bytes(b'a saved shot')
    assert truth.read(tmp / 'truth', 'S1', blend, data)['ok'] is True
    (data / 'channels.npz').write_bytes(b'other data')
    got = truth.read(tmp / 'truth', 'S1', blend, data)
    assert got['ok'] is None and got['open'] is True and 'other data' in got['says'], got
    print('bytes: a record of another shot file, of other data or of other pictures is not used')

    # ------------------------------------------------------------ keys off: the list is the one it was
    run = tmp / 'run'
    (run / 'hand').mkdir(parents=True)
    (run / 'hand' / 'contracts.json').write_text(json.dumps(dict(fps=24, shots=[dict(id='S1', frames=24)])))
    off, mounts_off = proofrun.plan(run, {})
    same, _m = proofrun.plan(run, dict(proof_truth=''))
    assert 'truth' not in off and off == same and not any(n == 'truth' for _d, n in mounts_off), off
    on, mounts_on = proofrun.plan(run, dict(proof_truth='judge'))
    assert on['truth'] == dict(mode='judge', dir=None) and {k: v for k, v in on.items() if k != 'truth'} == off, on
    (run / 'truth').mkdir()
    on, mounts_on = proofrun.plan(run, dict(proof_truth='report'))
    assert on['truth'] == dict(mode='report', dir='truth') and (str((run / 'truth').resolve()), 'truth') in mounts_on, (on, mounts_on)
    off2, mounts_off2 = proofrun.plan(run, {})
    assert off2 == off and mounts_off2 == mounts_off, 'a folder RUN/truth changes nothing with the key off'
    # ------------------------------------------------------------ where the cure of a failed row lies
    (run / 'set').mkdir()
    (run / 'set' / 'region.py').write_text("ob.data.shape_keys.name='MADE_response'\n")
    failed = dict(reach='shot', rows=[dict(what='target X', led=True, ok=False, reach='shot', beside=[dict(id='MADE_response', kind='Key', curves=3, keys=10)]),
                                      dict(what='target Y', led=True, ok=False, reach='shot', beside=[dict(id='OTHER', kind='Action', curves=1, keys=2)]),
                                      dict(what='target Z', led=True, ok=True, beside=[dict(id='MADE_response')])])
    got = truthrun.reach(run, failed)
    assert got['rows'][0]['reach'] == 'set' and 'set/region.py' in got['rows'][0]['reach_why'] and got['rows'][1]['reach'] == 'shot' and got['reach'] == 'shot', got
    assert 'reach' not in got['rows'][2]
    assert truthrun.reach(run, dict(reach='shot', rows=[dict(failed['rows'][0], reach='shot')]))['reach'] == 'set'
    print('reach: a failed row is the set\'s where the set\'s own program names what moves the thing beside the contract, the shot\'s otherwise')
# ---------------------------------------------------------------- the count the passes are made with, and the file itself
assert truth.PASS_THREADS == 10                           # the tree's count, as a number: not the job's, not the machine's
SEEN_W = ['curves of actions', 'curves of the actions of NLA strips', 'drivers', 'each followed from its datablock through pointers to the value it ends at']
NOT_SEEN_W = ['Python from a handler or a text block', 'a writer outside the file', 'a pointer that changes as the file plays', 'caches and modifiers',
              'nested NLA strips read but not tested']                # the limits of the kit's search, in its own words
BY_W = 'kit/channels.py written() and second_writers()'                         # the kit's one search of who writes what: the pass program has none of its own
assert tpass.WRITERS_SEEN == SEEN_W and tpass.WRITERS_NOT_SEEN == NOT_SEEN_W and tpass.WRITERS_BY == BY_W and tpass.ANIMATES == ('curve', 'NLA strip', 'driver')
assert not hasattr(tpass, 'writers') and not hasattr(tpass, 'datablocks') and not hasattr(tpass, 'curves_for') and not hasattr(tpass, 'written')
SEARCH_W = dict(by=BY_W, sees=SEEN_W, does_not_see=NOT_SEEN_W)
CAM7, SC7, OB7, MNT7 = 'Camera "CAM"', 'Scene "Scene"', 'Object "CAMOB"', 'Object "MOUNT"'       # things as the kit's search names them
W_LENS = dict(id=CAM7, path='lens', index=-1, by=[dict(kind='curve', id=CAM7, path='lens'), dict(kind='driver', id=SC7, path='camera.data.lens')])
W_MOUNT = dict(id=MNT7, path='location', index=0, by=[dict(kind='curve', id=MNT7, path='location'), dict(kind='curve', id=SC7, path='camera.parent.location')])
U_PY = dict(id=MNT7, path='pass_index', index=-1, kind='driver', by=MNT7, at='pass_index')                     # a driver whose expression runs Python
U_DEAD = dict(id=SC7, path=None, index=2, kind='driver', by=SC7, at='camera.data.nowhere')                    # a path that cannot be followed
B_DRV = dict(kind='driver', holder=MNT7, path='location', index=2, channel='body_a', component='Object "MOUNT" location[2]',
             text='Object "MOUNT" location[2] has a second writer beside channel body_a: a driver in the animation of Object "MOUNT" (location[2])')
B_CON = dict(kind='constraint', holder=MNT7, path='constraints["c"]', index=-1, channel='body_a', component=MNT7, text='Object "MOUNT" (channel body_a): a constraint on Object "MOUNT" (constraints["c"])')


def made(film=None, drop=(), cards=None, **over):
    """Passes as the pass program leaves them, with what it says of how they were made. cards: one meta a card."""
    g_ = passes(film=film)
    g_['meta'] = {k_: v_ for k_, v_ in dict(g_['meta'], writers_search=SEARCH_W, **over).items() if k_ not in drop}
    g_['metas'] = [dict(g_['meta'], **c_) for c_ in cards] if cards else [g_['meta']]
    return g_


film_row = lambda r_: [x_ for x_ in r_['rows'] if x_['what'] == 'the file']
r_ok, r_bad = rec_of(made()), rec_of(made(film=state(late=1.0)))
assert r_ok['ok'] is True and r_bad['ok'] is False and r_bad['reach'] == 'shot' and r_ok['reach'] is None
assert r_ok['made_with'] == dict(threads=[10], tree=10) and r_ok['file'] == dict(determined=True, searched=True, writers=[], beside=[], untold=[], search=BY_W, sees=SEEN_W, does_not_see=NOT_SEEN_W) and not film_row(r_ok)
# made with another count, or with none that is known: no verdict, whatever the passes show (not a pass, not a fail)
for t_ in (4, 1, 9, 11, 64, None):
    for film_ in (None, state(late=1.0)):
        r_ = rec_of(made(film=film_, threads=t_))
        assert r_['ok'] is None and r_['open'] is True and r_['made_with'] == dict(threads=[t_], tree=10), (t_, r_['says'])
        assert 'NO VERDICT: the passes were made with another thread count than the tree\'s (%s; the tree makes them with 10)' % ('no count named' if t_ is None else t_) in r_['says'], r_['says']
        assert 'drivers/truthrun.py' in r_['needs'] and '10 threads' in r_['needs'], r_['needs']
r_ = rec_of(made(drop=('threads',)))                       # passes made before the count was kept
assert r_['ok'] is None and r_['made_with']['threads'] == [None] and 'no count named' in r_['says']
r_ = rec_of(made(cards=[dict(threads=10), dict(threads=4)]))      # one card of several made otherwise
assert r_['ok'] is None and r_['made_with']['threads'] == [4, 10] and '(4, 10; the tree makes them with 10)' in r_['says'], r_['says']
r_ = rec_of(made(cards=[dict(threads=10), dict(threads=10)]))
assert r_['ok'] is True and r_['made_with']['threads'] == [10] and 'thread count' not in r_['says']
assert rec_of(made(film=state(late=1.0), cards=[dict(threads=10), dict(threads=10)]))['ok'] is False
# passes that do not say the file was searched for a second writer: no verdict
for g_ in (made(drop=('writers',)), made(cards=[dict(), dict(writers=None)])):
    if g_['metas'][-1].get('writers', 0) is None:
        del g_['metas'][-1]['writers']
    r_ = rec_of(g_)
    assert r_['ok'] is None and 'NO VERDICT: the passes do not say that the file was searched for a second writer.' in r_['says'] and 'thread count' not in r_['says'], r_['says']
    assert r_['file']['determined'] is None and r_['file']['searched'] is False and r_['made_with']['threads'] == [10]
r_ = rec_of(made(drop=('writers_search',), writers=[W_LENS], writers_n=1))      # a finding with no word on the search that made it: said so
assert r_['ok'] is False and r_['file']['search'] is None and 'Found by the pass program in the loaded file, no render; it reads what it does not say, and does not see what it does not say' in film_row(r_)[0]['why']
assert rec_of(made(film=state(late=1.0), drop=('writers',)))['ok'] is None
res_ = with_b(result(made()))                             # a reading that says nothing of how its passes were made (one made before this was kept)
del res_['made']
r_ = truth.record(res_, made()['meta'], 'S1', shot_frames=F)
assert r_['ok'] is None and r_['made_with'] == dict(threads=[None], tree=10) and 'no count named' in r_['says'] and r_['file']['determined'] is None, r_['says']
# a value of the file that more than one datablock writes: the file is not determined. A fail of the file, said first, kept apart,
# whatever the passes show and whatever they were made with
for film_, t_ in ((None, 10), (state(late=1.0), 10), (None, 4), (None, None), (state(late=1.0), 64)):
    r_ = rec_of(made(film=film_, threads=t_, writers=[W_LENS], writers_n=1))
    row_ = film_row(r_)
    assert r_['ok'] is False and r_['open'] is False and r_['reach'] == 'file' and len(row_) == 1, (t_, r_['says'])
    row_ = row_[0]
    assert row_['verdict'] == 'not determined: a second writer' and row_['ok'] is False and row_['reach'] == 'file' and row_['led'] is False and row_['objects'] == 1 and row_['writers'] == [W_LENS], row_
    assert 'Camera "CAM" lens, by a curve of Camera "CAM" (`lens`) and a driver of Scene "Scene" (`camera.data.lens`)' in row_['why'] and '1 value of the file is written by more than one datablock' in row_['why'], row_['why']
    assert r_['head'].startswith('THE FILE IS NOT DETERMINED: A SECOND WRITER of Camera "CAM" lens. Not as expected (a fail of the file). ') and r_['says'].startswith(r_['head']), r_['head']
    assert r_['file'] == dict(determined=False, searched=True, writers=[W_LENS], beside=[], untold=[], search=BY_W, sees=SEEN_W, does_not_see=NOT_SEEN_W) and 'NO VERDICT' not in r_['says'], r_['says']
    assert ('Found by kit/channels.py written() and second_writers() in the loaded file, no render; it reads curves of actions, curves of the actions of NLA strips, drivers, '
            'each followed from its datablock through pointers to the value it ends at, and does not see Python from a handler or a text block, a writer outside the file, '
            'a pointer that changes as the file plays, caches and modifiers, nested NLA strips read but not tested') in row_['why'], row_['why']
    clean_ = rec_of(made(film=film_, threads=t_))
    assert [x_ for x_ in r_['rows'] if x_['what'] != 'the file'] == clean_['rows']          # every other row says what it says without it
assert truthrun.reach(None, rec_of(made(writers=[W_LENS], writers_n=1)))['reach'] == 'file'
r_ = rec_of(made(cards=[dict(writers=[W_LENS], writers_n=1), dict(writers=[W_LENS], writers_n=1)]))      # every card finds it: said once
assert film_row(r_)[0]['objects'] == 1 and r_['file']['writers'] == [W_LENS]
r_ = rec_of(made(cards=[dict(), dict(writers=[W_MOUNT, W_LENS], writers_n=2)]))                           # one card's finding is the file's
assert r_['ok'] is False and film_row(r_)[0]['objects'] == 2 and r_['file']['writers'] == [W_MOUNT, W_LENS] and 'A SECOND WRITER of Object "MOUNT" location[0] and of 1 more value. ' in r_['head'], r_['head']
assert '2 values of the file are written by more than one datablock' in film_row(r_)[0]['why']
r_ = rec_of(made(writers=[W_LENS], writers_n=57))          # more found than are listed: the count is the pass program's
assert '57 values of the file are written' in film_row(r_)[0]['why'] and film_row(r_)[0]['objects'] == 57 and 'lens and of 56 more values. ' in r_['head'], r_['head']
m_ = truth.made_of([dict(threads=None, writers=[]), dict(threads=10, writers=[W_LENS], writers_n=1, untold=[U_PY], untold_n=1),
                    dict(threads=4, writers=[W_LENS, W_MOUNT], writers_n=2, untold=[U_PY, U_DEAD], untold_n=2, writers_search=SEARCH_W)])
assert m_ == dict(threads=[4, 10, None], writers=[W_LENS, W_MOUNT], writers_n=2, beside=[], beside_n=0, untold=[U_PY, U_DEAD], untold_n=2, searched=True, search=SEARCH_W), m_
assert truth.made_of([dict(threads=10)]) == dict(threads=[10], writers=[], writers_n=0, beside=[], beside_n=0, untold=[], untold_n=0, searched=False, search=None)
assert truth.made_of([dict(writers=[], beside=[B_DRV], beside_n=1), dict(writers=[], beside=[B_DRV, B_CON], beside_n=2)])['beside'] == [B_DRV, B_CON]
assert truth.made_of([dict(writers=[W_MOUNT, dict(W_MOUNT, index=1)])])['writers'] == [W_MOUNT, dict(W_MOUNT, index=1)]      # each component is a value
# a writer of which the kit's search cannot tell what it writes: cannot be told, never a pass; a fail that other rows find stays a fail
r_ = rec_of(made(untold=[U_PY], untold_n=1))
row_ = film_row(r_)
assert r_['ok'] is None and r_['open'] is True and r_['reach'] is None and len(row_) == 1 and not r_['head'].startswith('THE FILE'), r_['says']
row_ = row_[0]
assert row_['verdict'] == 'cannot be told: what a writer writes' and row_['ok'] is None and row_['reach'] == 'file' and row_['led'] is False and row_['objects'] == 1 and row_['writers'] == [U_PY], row_
assert 'of 1 writer of the file it cannot be told what it writes (a driver of Object "MOUNT" (`pass_index`): its expression runs Python, on Object "MOUNT" pass_index)' in row_['why'], row_['why']
assert 'Found by kit/channels.py written() and second_writers() in the loaded file, no render' in row_['why'] and 'no driver that runs Python' in row_['needs'] and row_['needs'] == r_['needs'], (row_['why'], r_['needs'])
assert 'NO VERDICT: of 1 writer of the file it cannot be told what it writes (the row `the file`).' in r_['says'], r_['says']
assert r_['file'] == dict(determined=None, searched=True, writers=[], beside=[], untold=[U_PY], search=BY_W, sees=SEEN_W, does_not_see=NOT_SEEN_W), r_['file']
assert [x_ for x_ in r_['rows'] if x_['what'] != 'the file'] == r_ok['rows']                # every other row says what it says without it
r_ = rec_of(made(untold=[U_DEAD, U_PY], untold_n=2))
assert r_['ok'] is None and film_row(r_)[0]['objects'] == 2 and 'of 2 writers of the file it cannot be told what they write (a driver of Scene "Scene" (`camera.data.nowhere`): its path cannot be followed; ' \
    'a driver of Object "MOUNT" (`pass_index`): its expression runs Python, on Object "MOUNT" pass_index)' in film_row(r_)[0]['why'], film_row(r_)[0]['why']
assert 'NO VERDICT: of 2 writers of the file it cannot be told what they write' in r_['says']
r_ = rec_of(made(untold=[U_PY], untold_n=57))              # more than are listed: the count is the pass program's
assert film_row(r_)[0]['objects'] == 57 and 'of 57 writers of the file it cannot be told what they write' in film_row(r_)[0]['why']
r_ = rec_of(made(film=state(late=1.0), untold=[U_PY], untold_n=1))
assert r_['ok'] is False and r_['reach'] == 'shot' and film_row(r_)[0]['ok'] is None and r_['file']['determined'] is None      # it takes a pass away, never a fail
r_ = rec_of(made(untold=[U_PY], untold_n=1, writers=[W_LENS], writers_n=1))
assert r_['ok'] is False and r_['reach'] == 'file' and [x_['verdict'] for x_ in film_row(r_)] == ['not determined: a second writer'] and r_['file']['untold'] == [U_PY] and r_['file']['determined'] is False
r_ = rec_of(made(untold=[U_PY], untold_n=1, threads=4))
assert r_['ok'] is None and 'another thread count' in r_['says'] and film_row(r_)[0]['verdict'] == 'cannot be told: what a writer writes'
r_ = rec_of(made(cards=[dict(), dict(untold=[U_DEAD], untold_n=1)]))                        # one card's finding is the file's
assert r_['ok'] is None and r_['file']['untold'] == [U_DEAD] and 'its path cannot be followed' in film_row(r_)[0]['why']
assert rec_of(made(untold=[], untold_n=0))['ok'] is True
# what the kit's search lists beside the binding of a channel of the contract (a driver, a strip, a constraint on what the data leads; switched on
# or not): refused, a fail of the file, said first, whatever the passes show (the state "the data alone" keeps such a writer: the passes cannot measure it)
for film_, t_ in ((None, 10), (state(late=1.0), 10), (None, 4)):
    r_ = rec_of(made(film=film_, threads=t_, beside=[B_DRV], beside_n=1))
    row_ = film_row(r_)
    assert r_['ok'] is False and r_['open'] is False and r_['reach'] == 'file' and len(row_) == 1 and 'NO VERDICT' not in r_['says'], (t_, r_['says'])
    row_ = row_[0]
    assert row_['verdict'] == 'a second writer of what the data leads' and row_['ok'] is False and row_['reach'] == 'file' and row_['led'] is False and row_['objects'] == 1 and row_['writers'] == [B_DRV], row_
    assert '1 writer beside the binding of what the data leads (%s): the value in the file is not the data\'s alone.' % B_DRV['text'] in row_['why'] and 'switched on or not' in row_['why'], row_['why']
    assert 'Found by kit/channels.py written() and second_writers() in the loaded file, no render' in row_['why']
    assert r_['head'].startswith('THE FILE HAS A SECOND WRITER OF WHAT THE DATA LEADS: %s. Not as expected (a fail of the file). ' % B_DRV['text']) and r_['says'].startswith(r_['head']), r_['head']
    assert r_['file']['beside'] == [B_DRV] and r_['file']['determined'] is True and r_['file']['writers'] == []
    assert [x_ for x_ in r_['rows'] if x_['what'] != 'the file'] == rec_of(made(film=film_, threads=t_))['rows']
assert truthrun.reach(None, rec_of(made(beside=[B_DRV], beside_n=1)))['reach'] == 'file'
r_ = rec_of(made(beside=[B_DRV, B_CON], beside_n=2))
assert film_row(r_)[0]['objects'] == 2 and '2 writers beside the binding of what the data leads (%s; %s)' % (B_DRV['text'], B_CON['text']) in film_row(r_)[0]['why'] and (B_DRV['text'] + ' and 1 more. ') in r_['head'], r_['head']
r_ = rec_of(made(beside=[B_CON], beside_n=57))
assert film_row(r_)[0]['objects'] == 57 and '57 writers beside the binding' in film_row(r_)[0]['why'] and ' and 56 more. ' in r_['head']
r_ = rec_of(made(beside=[B_DRV], beside_n=1, writers=[W_LENS], writers_n=1, untold=[U_PY], untold_n=1))      # with a value that is not determined: that is said, the rest is kept
assert r_['ok'] is False and [x_['verdict'] for x_ in film_row(r_)] == ['not determined: a second writer'] and r_['head'].startswith('THE FILE IS NOT DETERMINED') and r_['file']['beside'] == [B_DRV]
r_ = rec_of(made(beside=[B_DRV], beside_n=1, untold=[U_PY], untold_n=1))
assert r_['ok'] is False and [x_['verdict'] for x_ in film_row(r_)] == ['a second writer of what the data leads'] and r_['file']['untold'] == [U_PY] and r_['file']['determined'] is None
r_ = rec_of(made(cards=[dict(), dict(beside=[B_CON], beside_n=1)]))                         # one card's finding is the file's
assert r_['ok'] is False and r_['file']['beside'] == [B_CON]
assert rec_of(made(beside=[], beside_n=0))['ok'] is True
assert truth.made_of([dict(threads=10, writers=[]), dict(threads=10)])['searched'] is False
# where the cure lies: the set's own programs may own a failed row; a file that is not determined stays the file's
with tempfile.TemporaryDirectory() as tmp:
    run_ = Path(tmp)
    (run_ / 'set').mkdir()
    (run_ / 'set' / 'region.py').write_text("ob.data.shape_keys.name='MADE_response'\n")
    row_ = dict(what='target X', led=True, ok=False, reach='shot', beside=[dict(id='MADE_response', kind='Key', curves=3, keys=10)])
    assert truthrun.reach(run_, dict(reach='shot', rows=[dict(row_)]))['reach'] == 'set'
    got_ = truthrun.reach(run_, dict(reach='file', rows=[dict(row_), dict(what='the file', led=False, ok=False, reach='file')]))
    assert got_['reach'] == 'file' and got_['rows'][0]['reach'] == 'set' and got_['rows'][1]['reach'] == 'file', got_
    # the driver starts the passes' Blender with the tree's count where none is named, and with the one named
    fake_ = run_ / 'blender'
    fake_.write_text('#!/bin/sh\nfor a in "$@"; do echo "$a"; done > "%s/argv_$$.txt"\n' % tmp)
    fake_.chmod(0o755)
    loc_ = dict(frames=8, blend=str(run_ / 'shot.blend'), data=str(run_ / 'data'), contract=str(run_ / 'contracts.json'), shot='S1')
    for named_, want_ in ((None, '10'), (3, '3')):
        for old_ in run_.glob('argv_*.txt'):
            old_.unlink()
        n_, bad_, _s = truthrun.passes(None, loc_, run_ / 'work', [0, 1], tree / 'kit', fake_, threads=named_, log=lambda *_a: None)
        argvs_ = [p_.read_text().split('\n') for p_ in run_.glob('argv_*.txt')]
        assert n_ == 2 and bad_ == 0 and len(argvs_) == 2, (n_, bad_, argvs_)
        for a_ in argvs_:
            assert a_[a_.index('-t') + 1] == want_ and a_.index('-t') < a_.index('--') and a_.count('-t') == 1, a_
            assert '--lag' not in a_ and '--tell-px' not in a_, a_      # (named by the caller: shot() names the proof's lag and the pictures' px, below)
    # the row from outside (bound()): only one that says what it is, which frames it holds, and that it read THIS shot file and THESE pictures
    dest_ = run_ / 'dest'
    dest_.mkdir()
    assert truthrun.bound(dest_, 'f' * 64, 'p' * 64) is None      # absent
    row_ = dict(what='the frames rendered again', ok=True, frames=[1, 2, 3], why='made up', file_sha256='f' * 64, pictures_sha256='p' * 64)
    for over_, want_ in ((dict(), dict(what='the frames rendered again', ok=True, frames=[1, 2, 3], why='made up')), (dict(ok=False), dict(ok=False, frames=[1, 2, 3])), (dict(ok=None), dict(ok=None)),
                         (dict(ok='true'), dict(ok=None)), (dict(ok=1), dict(ok=None)), (dict(file_sha256='e' * 64), dict(ok=None, frames=[])), (dict(pictures_sha256='e' * 64), dict(ok=None, frames=[])),
                         (dict(file_sha256=None), dict(ok=None, frames=[])), (dict(frames=None), dict(ok=None, frames=[])), (dict(frames='all'), dict(ok=None, frames=[])),
                         (dict(frames=[1, True]), dict(ok=None, frames=[])), (dict(what=''), dict(ok=None, frames=[]))):
        (dest_ / 'binding.json').write_text(json.dumps(dict(row_, **over_)))
        got_ = truthrun.bound(dest_, 'f' * 64, 'p' * 64)
        assert all(got_[k_] == v_ for k_, v_ in want_.items()) and (got_['ok'] is True) is (not over_), (over_, got_)
    assert truthrun.bound(dest_, None, 'p' * 64)['ok'] is None and truthrun.bound(dest_, 'f' * 64, None)['ok'] is None      # a shot without delivered pictures (or without a file) is bound by nothing
    (dest_ / 'binding.json').write_text(json.dumps(dict(row_, file_sha256=None, pictures_sha256=None)))      # nor by a row that names no file and no pictures
    assert truthrun.bound(dest_, None, None)['ok'] is None and truthrun.bound(dest_, None, None)['frames'] == [], truthrun.bound(dest_, None, None)
    (dest_ / 'binding.json').write_text('{not json')
    got_ = truthrun.bound(dest_, 'f' * 64, 'p' * 64)
    assert got_['ok'] is None and got_['frames'] == [] and 'cannot be read' in got_['why'], got_
# the pass program: the count its Blender was started with
for argv_, want_ in ((['blender', '-b', '--factory-startup', '-t', '10', '-P', 'truthpass.py', '--', '--frames', '1:4'], 10), (['blender', '--threads', '7', '-b'], 7),
                     (['blender', '-b', '-P', 'x.py', '--', '-t', '10'], None), (['blender', '-b'], None), (['blender', '-t', 'many', '-b'], None), (['blender', '-b', '-t'], None),
                     (['blender', '-t', '0', '--', '-t', '10'], 0)):
    assert tpass.threads_given(argv_) == want_, (argv_, tpass.threads_given(argv_))


# the pass program reads the kit's one search of who writes what in a file (kit/channels.py written()): {value: [writer]},
# value = (thing, property, component), writer = (kind, datablock, path, told). What it makes of that answer:
own7 = ('curve', CAM7, 'lens', True)
LENS7 = lambda *by: [dict(id=CAM7, path='lens', index=-1, by=[dict(kind=k_, id=i_, path=q_) for k_, i_, q_, _t in (own7,) + by])]
assert tpass.second_writers({}) == ([], []) and tpass.second_writers({(CAM7, 'lens', -1): [own7]}) == ([], [])
for w_ in (('curve', SC7, 'camera.data.lens', True), ('driver', SC7, 'camera.data.lens', True), ('NLA strip', SC7, 'camera.data.lens', True), ('curve', OB7, 'data.lens', True)):
    assert tpass.second_writers({(CAM7, 'lens', -1): [own7, w_]}) == (LENS7(w_), []), w_          # a curve, a driver, a strip of another datablock, through its pointers
    assert tpass.second_writers({(CAM7, 'lens', -1): [w_, own7]})[0][0]['by'] == [dict(kind=w_[0], id=w_[1], path=w_[2]), dict(kind='curve', id=CAM7, path='lens')]      # the writers as the search lists them
three_ = [own7, ('driver', OB7, 'data.lens', True), ('curve', SC7, 'camera.data.lens', True)]
assert tpass.second_writers({(CAM7, 'lens', -1): three_}) == (LENS7(*three_[1:]), [])            # three of them: every one named
assert tpass.second_writers({(CAM7, 'shift_x', -1): [('curve', SC7, 'camera.data.shift_x', True)]}) == ([], [])      # one writer, in another datablock: one writer
assert tpass.second_writers({(CAM7, 'lens', -1): [('curve', SC7, 'camera.data.lens', True), ('driver', SC7, 'camera.data.lens', True)]}) == ([], [])      # two of one other datablock: one order
assert tpass.second_writers({(CAM7, 'lens', -1): [own7, ('driver', CAM7, 'lens', True), ('NLA strip', CAM7, 'lens', True), ('curve', CAM7, 'lens[1]', True)]}) == ([], [])      # writers within one datablock: played in one order
place_ = [('constraint', MNT7, 'constraints["c"]', True), ('rigid body', MNT7, 'rigid_body', True), ('constraint', OB7, 'pose.bones["b"].constraints["ik"]', True)]
assert tpass.second_writers({(MNT7, 'its place', -1): place_}) == ([], [])                       # what writes no property is no writer of a value
assert tpass.second_writers({(MNT7, 'location', 0): [('curve', MNT7, 'location', True), ('constraint', OB7, 'x', True)]}) == ([], [])
assert tpass.second_writers({(MNT7, 'its place', -1): [('constraint', MNT7, 'c', False)]}) == ([], [])      # (and is not asked what it writes)
t7 = {(MNT7, 'location', 0): [('curve', MNT7, 'location', True), ('curve', SC7, 'camera.parent.location', True)], (MNT7, 'location', 1): [('curve', MNT7, 'location', True)],
      (CAM7, 'lens', -1): [own7, ('curve', SC7, 'camera.data.lens', True)], (OB7, 'location', 0): [('curve', OB7, 'location', True)]}
got7 = tpass.second_writers(t7)
assert got7 == ([dict(id=CAM7, path='lens', index=-1, by=[dict(kind='curve', id=CAM7, path='lens'), dict(kind='curve', id=SC7, path='camera.data.lens')]), W_MOUNT], []), got7      # each component is a value; one order
assert tpass.second_writers(dict(reversed(list(t7.items())))) == got7
# what cannot be told: a path that cannot be followed (it stands under the datablock it leads into, with no property), a driver that runs Python
assert tpass.second_writers({(SC7, None, 2): [('driver', SC7, 'camera.data.nowhere', False)]}) == ([], [U_DEAD])
assert tpass.second_writers({(MNT7, 'pass_index', -1): [('driver', MNT7, 'pass_index', False)]}) == ([], [U_PY])
assert tpass.second_writers({(MNT7, 'pass_index', -1): [('driver', MNT7, 'pass_index', True)]}) == ([], [])
both7 = tpass.second_writers({(CAM7, 'lens', -1): [own7, ('driver', SC7, 'camera.data.lens', False)], (SC7, None, 2): [('driver', SC7, 'camera.data.nowhere', False)]})
assert both7 == (LENS7(('driver', SC7, 'camera.data.lens', False)), [dict(id=CAM7, path='lens', index=-1, kind='driver', by=SC7, at='camera.data.lens'), U_DEAD]), both7
assert tpass.second_writers({(CAM7, None, 0): [('curve', SC7, 'camera.data.nothing', False), ('curve', OB7, 'data.nothing', False)]})[0] == []      # two dead paths into one datablock write no value twice
assert len(tpass.second_writers({(CAM7, None, 0): [('curve', SC7, 'camera.data.nothing', False), ('curve', OB7, 'data.nothing', False)]})[1]) == 2
# where the search comes from: the kit's own module for data, by its file; a kit that has none says nothing (the passes then do not say the file was searched)
kit_mod7 = tpass.search_of(tree / 'kit')
assert kit_mod7.__name__ == 'c2v_truth_search' and callable(kit_mod7.written) and callable(kit_mod7.second_writers) and callable(kit_mod7.writer_text) and kit_mod7.ITS_PLACE == 'its place'
with tempfile.TemporaryDirectory() as tmp:
    kit7 = Path(tmp)
    assert tpass.search_of(kit7) is None
    (kit7 / 'channels.py').write_text('def load(folder):\n    return {}\n')
    assert tpass.search_of(kit7) is None
    written7 = 'def written():\n    return {(%r, "lens", -1): [("curve", %r, "lens", True), ("driver", %r, "camera.data.lens", True)]}\n' % (CAM7, CAM7, SC7)
    (kit7 / 'channels.py').write_text(written7)
    assert tpass.search_of(kit7) is None                   # half of the search is no search
    (kit7 / 'channels.py').write_text('def second_writers(leads, watched=()):\n    return []\n')
    assert tpass.search_of(kit7) is None
    (kit7 / 'channels.py').write_text(written7 + 'def second_writers(leads, watched=()):\n    return []\n')
    assert tpass.second_writers(tpass.search_of(kit7).written()) == ([W_LENS], [])
# what the channels of the contract lead, by the kit's own rule (target, _parts, _plan, _width): a stand-in for the kit's module
D7 = type('D7', (dict,), dict(rate=240.0, t0=0.5))
asked7 = []


def plan7(values, rate, idx, width, first, fps, t0, frames):
    asked7.append((values, rate, idx, width, first, t0, frames))
    if values == 'bad':
        raise ValueError('channels: 2 column(s) of data for one number')
    return None, ([int(i) for i in idx] if isinstance(idx, list) else [int(idx)] if idx is not None else list(range(width)) if width else [-1]), None, 0, 0


def target7(ch):
    if ch.get('to') == 'GONE':
        raise LookupError('GONE: nothing of that name in the file')
    return ch.get('to'), None if ch['kind'] == 'pose' else ch['path'], ch.get('index')


mod7 = _types.SimpleNamespace(load=lambda folder: D7(body_a='pose', zoom='lens', lost='x', odd='bad', part='part', one='one', free_one='f', nowhere='n') if folder == 'data' else D7() if folder == 'other' else [][0],
                              target=target7,
                              _parts=lambda ch, D, owner, prop, index: [(owner, 'location', 'loc', None), (owner, 'rotation_euler', 'rot', None)] if ch['kind'] == 'pose' else [(owner, prop, D[ch['name']], index)],
                              _width=lambda thing, path: 3 if path in ('location', 'rotation_euler', 'scale') else 0, _plan=plan7)
con7 = dict(data=dict(channels=[dict(name='body_a', kind='pose', to='BODY_a'), dict(name='zoom', kind='value', to='cameras:CAM', path='lens'), dict(name='free_one', kind='free', to='X', path='location', index=0),      # free: its author's, never asked
                               dict(name='absent', kind='value', to='BODY_b', path='location'), dict(name='lost', kind='value', to='GONE', path='x'), dict(name='nowhere', kind='value', path='x'),      # bound to nothing: never asked
                               dict(name='odd', kind='value', to='BODY_c', path='lens'), dict(name='part', kind='value', to='BODY_d', path='scale', index=[0, 2]),
                               dict(name='one', kind='value', to='BODY_e', path='location', index=1)]))
assert tpass.leads_of(mod7, con7, 'data') == [('BODY_a', 'location', 0, 'body_a'), ('BODY_a', 'location', 1, 'body_a'), ('BODY_a', 'location', 2, 'body_a'),
                                              ('BODY_a', 'rotation_euler', 0, 'body_a'), ('BODY_a', 'rotation_euler', 1, 'body_a'), ('BODY_a', 'rotation_euler', 2, 'body_a'),
                                              ('cameras:CAM', 'lens', -1, 'zoom'), ('BODY_d', 'scale', 0, 'part'), ('BODY_d', 'scale', 2, 'part'), ('BODY_e', 'location', 1, 'one')]
assert asked7[0] == ('loc', 240.0, None, 3, 1, 0.5, None) and asked7[2] == ('lens', 240.0, None, 0, 1, 0.5, None)      # the data's own rate and start; no window: every component the channel keys
assert tpass.leads_of(mod7, {}, 'data') == [] and tpass.leads_of(mod7, con7, None) == [] and tpass.leads_of(mod7, con7, 'other') == [] and tpass.leads_of(mod7, dict(data=dict()), 'data') == []
assert tpass.leads_of(mod7, None, 'data') == [] and tpass.leads_of(mod7, con7, '') == []      # no contract, no data folder: nothing is led, and nothing is asked
# The answer of the search is kept to the end of the pass program under names nothing else in it is given: what the meta
# says of the file (writers, untold, beside) is that answer and no other list of the program.
import ast as _ast
_main = next(n for n in _ast.parse((tree / 'kit' / 'truthpass.py').read_text()).body if isinstance(n, _ast.FunctionDef) and n.name == 'main')
# The plain pictures of the state late (the lines of the pass program themselves, run on made-up numbers): where the file's shutter is open,
# the lag the proof allows, halved down to the first lateness that moves the fastest thing 2 x tell_px or less; none where that lag moves it
# tell_px or less, or the shutter is closed. What the pass program takes for tell_px and for the lag when none is named is the reader's.
import types as _types
_opt = {n.args[0].value: {k.arg: k.value for k in n.keywords} for n in _ast.walk(_ast.parse((tree / 'kit' / 'truthpass.py').read_text()))
        if isinstance(n, _ast.Call) and getattr(n.func, 'attr', '') == 'add_argument' and n.args and isinstance(n.args[0], _ast.Constant)}
assert _ast.literal_eval(_opt['--tell-px']['default']) == truth.B_TOL and _ast.literal_eval(_opt['--lag']['default']) == truth.LATE == proofs.LATE, (_opt['--tell-px'], _opt['--lag'])
_lad = [n for n in _ast.walk(_main) if isinstance(n, _ast.If) and 'o.tell_px > 0' in _ast.unparse(n.test)]
assert len(_lad) == 1, len(_lad)


def ladder7(speed, lag=0.5, tell_px=1.0, blur=True, size=(640, 360)):
    an = np.zeros((4, 3, 2, 4))
    an[:, 1, 0, 2] = speed * np.arange(4)                  # the box middle of the fastest thing, frame by frame
    an[:, 1, 1, 3] = 0.5 * speed * np.arange(4)
    ns = dict(np=np, P=_types.SimpleNamespace(file=dict(motion_blur=blur)), o=_types.SimpleNamespace(tell_px=tell_px, lag=lag), K=3, F=4, k0=1, frames=[1, 2, 3, 4],
              rx=size[0], ry=size[1], fields={}, lates=[], vfast=0.0, stat=dict(film_an=an))
    exec(compile(_ast.Module([_lad[0]], []), 'truthpass.py', 'exec'), ns)
    return ns['lates'], ns['vfast'], ns['fields']


assert ladder7(24.0)[0] == [0.5, 0.25, 0.125, 0.0625] and ladder7(24.0)[1] == 24.0      # 12, 6, 3, 1.5 px: the last one moves it 2 px or less
assert ladder7(3.0)[0] == [0.5] and ladder7(4.0)[0] == [0.5] and ladder7(4.1)[0] == [0.5, 0.25]      # 1.5 px; 2.0 px; 2.05 px and then 1.025
assert ladder7(2.0)[0] == [] and ladder7(2.1)[0] == [0.5] and ladder7(0.0)[0] == []      # half a frame moves it 1 px or less: no late picture (nothing to tell to 1 px)
assert ladder7(24.0, blur=False)[0] == [] and ladder7(24.0, tell_px=0.0)[0] == [] and ladder7(24.0, lag=0.0)[0] == []      # the shutter is closed; not asked
for v_ in (2.1, 3.3, 5.0, 9.0, 17.0, 40.0, 333.0):          # the last step moves the fastest thing more than tell_px and no more than twice that: a thing a lag under the proof's can move beyond tell_px has a step
    l_ = ladder7(v_)[0]
    assert l_[0] == 0.5 and all(abs(a_ / b_ - 2.0) < 1e-12 for a_, b_ in zip(l_, l_[1:])) and 1.0 < l_[-1] * v_ <= 2.0, (v_, l_)
assert ladder7(6.0, lag=0.25)[0] == [0.25] and ladder7(6.0, tell_px=0.5)[0] == [0.5, 0.25, 0.125]      # from the lag named; to the px named
l_, v_, f_ = ladder7(1e6)                                   # no faster than the picture is wide across its corners
assert abs(v_ - np.hypot(640, 360)) < 1e-9 and len(l_) == 9 and f_['refl'].shape == (4, 9, 360, 640) and f_['refl'].dtype == np.float16 and f_['lates'].tolist() == l_, (v_, l_)
assert 'refl' not in ladder7(1.0)[2] and 'lates' not in ladder7(1.0)[2]
_given = {}
for _n in _ast.walk(_main):
    for _t in (_n.targets if isinstance(_n, _ast.Assign) else [_n.target] if isinstance(_n, (_ast.AugAssign, _ast.AnnAssign, _ast.For, _ast.comprehension)) else
               [i.optional_vars for i in _n.items if i.optional_vars is not None] if isinstance(_n, _ast.With) else []):
        for _m in _ast.walk(_t):
            if isinstance(_m, _ast.Name):
                _given[_m.id] = _given.get(_m.id, 0) + 1
assert {k: _given.get(k) for k in ('twice', 'untold', 'refused', 'search')} == dict(twice=2, untold=2, refused=2, search=1), _given      # once None, once the search's answer
_meta = next(n.value for n in _ast.walk(_main) if isinstance(n, _ast.Assign) and any(isinstance(t, _ast.Name) and t.id == 'meta' for t in n.targets))
_kw = {k.arg: _ast.unparse(k.value) for n in _ast.walk(_meta) if isinstance(n, _ast.Call) for k in n.keywords if k.arg}
assert (_kw['writers'], _kw['writers_n'], _kw['untold'], _kw['untold_n'], _kw['beside'], _kw['beside_n']) == (
    'twice[:40]', 'len(twice)', 'untold[:40]', 'len(untold)', 'refused[:40]', 'len(refused)'), _kw
# what the kit's search lists beside the bindings, as the row keeps it: what a led thing hangs on is no writer; what cannot be told is kept apart
F7 = [dict(kind='driver', holder=MNT7, path='location', index=2, channel='body_a', component='Object "MOUNT" location[2]', told=True, why=''),
      dict(kind='parent', holder=OB7, path='parent_type OBJECT', index=-1, channel='body_a', component=MNT7, told=True, why=''),
      dict(kind='constraint', holder=MNT7, path='constraints["c"]', index=-1, channel='body_a', component=MNT7, told=True, why=''),
      dict(kind='driver', holder=MNT7, path='pass_index', index=-1, channel=None, component=None, told=False, why='its expression runs Python'),
      dict(kind='curve', holder=SC7, path='camera.data.shift_x', index=-1, channel=None, component='Camera "CAM" shift_x', told=True, why='')]
assert tpass.beside_of(F7, lambda w_: 'T:' + w_['kind']) == [
    dict(kind='driver', holder=MNT7, path='location', index=2, channel='body_a', component='Object "MOUNT" location[2]', text='T:driver'),
    dict(kind='constraint', holder=MNT7, path='constraints["c"]', index=-1, channel='body_a', component=MNT7, text='T:constraint'),
    dict(kind='curve', holder=SC7, path='camera.data.shift_x', index=-1, channel=None, component='Camera "CAM" shift_x', text='T:curve')]
assert tpass.beside_of([]) == [] and tpass.beside_of(F7[1:2]) == [] and tpass.beside_of(F7[3:4]) == []
assert tpass.beside_of(F7[:1], kit_mod7.writer_text)[0]['text'] == B_DRV['text'] and tpass.beside_of(F7[2:3], kit_mod7.writer_text)[0]['text'] == B_CON['text']      # the sentence is the kit's own
print('made: the passes keep the thread count they were made with and no verdict goes with another; a value more than one datablock writes fails the file, said first and kept apart; '
      'what the kit\'s search lists beside a binding is refused; what it cannot tell is never a pass')
# ---------------------------------------------------------------- the driver as it is started: `truthrun.py RUN`, nothing else named
# A made run of one shot. A stand-in Blender writes the passes of the frames it is asked for (the made-up ones of this file, with a
# plain picture of the state and whose pixel is whose for the first twelve frames), a stand-in ffmpeg hands a delivered picture out
# and notes which process asked for it. The driver makes the passes itself and reads the delivered pictures with as many processes
# as it takes when none is named (half the machine's processors; two are named on a machine with fewer than four): the shot's record
# is written, every delivered picture was read once, by more than one process and never by the driver's own.
import os as _os
import pickle as _pickle
import subprocess as _sub
import siteconf as _siteconf  # noqa: E402
import _site_made  # noqa: E402  (a complete site file of made-up values, beside this file)

H8, W8, N8 = 360, 640, 12
g8 = made(file=dict(motion_blur=False, shutter=0.5, samples=32))       # with the file's own settings, as the pass program writes them (the report names them)
back8 = np.kron(np.random.default_rng(8).uniform(0.25, 0.65, (H8 // 8, W8 // 8)), np.ones((8, 8)))      # a backdrop of broad tones
SIZE8 = dict(A=(24, 16), B=(30, 30), D=(20, 15))          # about as many pixels as the passes say are seen of each (SEEN); C is never in the picture
yy8, xx8 = np.mgrid[0:32, 0:32]
TONE8 = dict(A=0.80 + 0.15 * ((xx8 // 6 + yy8 // 4) % 2), B=0.12 + 0.10 * ((xx8 // 5) % 2), D=0.45 + 0.30 * ((yy8 // 5) % 2))
plain8, idx8, late8 = np.zeros((N8, H8, W8)), np.zeros((N8, H8, W8), np.uint16), np.zeros((N8, H8, W8))
for k_ in range(N8):
    plain8[k_] = late8[k_] = back8
    for name_, (w_, h_) in SIZE8.items():
        cx_, cy_ = place(name_, float(k_ + 1))
        x_, y_ = int(round(cx_ - w_ / 2)), int(round(cy_ - h_ / 2))
        plain8[k_, y_:y_ + h_, x_:x_ + w_] = TONE8[name_][:h_, :w_]
        idx8[k_, y_:y_ + h_, x_:x_ + w_] = NAMES.index(name_) + 1
        cx_, cy_ = place(name_, float(k_ + 1) - 0.5)           # the state half a frame late (A lies 4 to 6 px back on its path)
        x_, y_ = int(round(cx_ - w_ / 2)), int(round(cy_ - h_ / 2))
        late8[k_, y_:y_ + h_, x_:x_ + w_] = TONE8[name_][:h_, :w_]
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    site8, _made8 = _site_made.write(tmp / 'site', _siteconf.KINDS)
    once8 = ('names', 'tnames', 'subs', 'k0')
    np.savez(tmp / 'world.npz', meta=np.array(json.dumps(g8['meta'])), names=np.array(g8['names']), tnames=np.array(g8['tnames']), subs=g8['subs'], k0=np.array(g8['k0']),
             frames=g8['frames'], f_frames=np.arange(1, N8 + 1), f_idx=idx8, f_ref=(plain8 ** 2.2).astype(np.float32), f_late=(late8 ** 2.2).astype(np.float32),
             **{k_: v_ for k_, v_ in g8.items() if k_ not in once8 + ('meta', 'metas', 'frames')})
    (tmp / 'pass.py').write_text("""import json, sys
import numpy as np
a = sys.argv
get = lambda k: a[a.index(k) + 1]
lo, hi = (int(x) for x in get('--frames').split(':'))
w = np.load(%r, allow_pickle=False)
once = ('names', 'tnames', 'subs', 'k0')
sel, fsel = (w['frames'] >= lo) & (w['frames'] <= hi), (w['f_frames'] >= lo) & (w['f_frames'] <= hi)
meta = dict(json.loads(str(w['meta'])), threads=int(get('-t')))      # as the pass program does: the count its Blender was started with
np.savez(get('--out'), meta=np.array(json.dumps(meta)), frames=w['frames'][sel], **{k: w[k] for k in once},
         **{k: w[k][sel] for k in w.files if k not in once + ('meta', 'frames', 'f_frames', 'f_idx', 'f_ref', 'f_late')})
import os
open(%r %% os.getpid(), 'w').write('\\n'.join(a))             # what it was started with
late = open(%r).read().strip() if os.path.isfile(%r) else ''      # a file whose shutter is open: the plain picture of the state half a frame late as well
upto = int(late.split()[-1]) if late.startswith('smear to ') else None      # ("smear to N": a smear in the frames up to N, the late place after)
refl = w['f_late'] if late == 'tells' else w['f_ref'] if upto is None else np.where((w['f_frames'] <= upto)[:, None, None], w['f_ref'], w['f_late'])
more = dict(refl=refl[fsel][:, None], lates=np.array([0.5])) if late else {}
np.savez(get('--fields'), frames=w['f_frames'][fsel], idx=w['f_idx'][fsel], ref=w['f_ref'][fsel], **more)
print('TRUTHPASS made up: frames %%d to %%d' %% (lo, hi))
""" % (str(tmp / 'world.npz'), str(tmp / 'argv8_%d.txt'), str(tmp / 'late.txt'), str(tmp / 'late.txt')))
    bl8, ff8 = tmp / 'site' / 'made-blender' / 'blender', tmp / 'site' / 'made-tools' / 'ffmpeg'
    bl8.write_text('#!/bin/sh\nexec "%s" "%s" "$@"\n' % (sys.executable, tmp / 'pass.py'))
    ff8.write_text('#!/bin/sh\necho "$PPID" >> "%s"\ncat "$7"\n' % (tmp / 'readers.txt'))      # ffmpeg -nostdin -v error -threads 1 -i FILE ...: the picture as it is, and who asked
    bl8.chmod(0o755)
    ff8.chmod(0o755)
    run8 = tmp / 'run'
    for d_ in ('hand', 'farm/out', 'set/data'):
        (run8 / d_).mkdir(parents=True)
    (run8 / 'hand' / 'contracts.json').write_text(json.dumps(dict(fps=24, shots=[dict(id='S1', frames=F, data=True)])))
    (run8 / 'config.json').write_text('{}')
    (run8 / 'farm' / 'scene_s1.blend').write_bytes(b'made up: a shot file')
    (run8 / 'set' / 'data' / 'channels.npz').write_bytes(b'made up: the data')
    (run8 / 'farm' / 'plan.json').write_text(json.dumps(dict(groups=[dict(sid='S1', blend=str(run8 / 'farm' / 'scene_s1.blend'), frames=F, version='v1')])))
    for k_ in range(N8):
        (run8 / 'farm' / 'out' / ('%04d.png' % (1001 + k_))).write_bytes(b'P5\n%d %d\n255\n' % (W8, H8) + np.round(plain8[k_] * 255).astype(np.uint8).tobytes())
    named8 = [] if (_os.cpu_count() or 2) // 2 > 1 else ['--jobs', '2']
    p8 = _sub.Popen([sys.executable, str(tree / 'drivers' / 'truthrun.py'), str(run8)] + named8, env=dict(_os.environ, C2V_SITE=str(site8), CUDA_VISIBLE_DEVICES='0,1'),
                    stdout=_sub.PIPE, stderr=_sub.STDOUT, text=True)
    said8 = p8.communicate(timeout=900)[0]
    left8 = run8 / 'truth' / 'S1' / 'truth.json'
    rec8 = json.loads(left8.read_text()) if left8.is_file() else {}
    assert p8.returncode == 0 and rec8.get('rows'), ('the driver as it is started (the passes made by itself, the delivered pictures read by more than one process) '
                                                    'left no record of the shot: exit %s: %s' % (p8.returncode, ' | '.join(said8.strip().splitlines()[-4:])[-700:]))
    readers8 = (tmp / 'readers.txt').read_text().split()
    assert sorted(p_.name for p_ in (run8 / 'truth' / 'S1').iterdir()) == ['TRUTH.md', 'passes.log', 'pictures.npz', 'truth.json', 'verdict.json'], sorted((run8 / 'truth' / 'S1').iterdir())
    assert len(readers8) == N8 and len(set(readers8)) > 1 and str(p8.pid) not in readers8, (len(readers8), len(set(readers8)), p8.pid)
    assert rec8['passes']['pictures'] == N8 and rec8['passes']['runs'] == 2 and rec8['passes']['cards'] == 2 and rec8['made_with'] == dict(threads=[10], tree=10), (rec8['passes'], rec8['made_with'])
    row8 = {r_['what']: r_ for r_ in rec8['rows']}
    assert rec8['ok'] is True and row8['target NAMED_a']['ok'] is True and row8['target NAMED_a']['verdict'] == 'faithful', (rec8['ok'], row8['target NAMED_a'])
    assert [row8[k_]['shown'] for k_ in ('target NAMED_a', 'body b', 'body c')] == ['shown where the state has it', 'shown where the state has it', 'cannot be told'], row8
    assert 'In the delivered pictures (%d of %d read)' % (N8, N8) in rec8['says'], rec8['says']
    argv8 = [p_.read_text().split('\n') for p_ in tmp.glob('argv8_*.txt')]
    assert len(argv8) == 2 and all(a_[a_.index('--lag') + 1] == str(float(truth.LATE)) and a_[a_.index('--tell-px') + 1] == str(float(truth.B_TOL)) for a_ in argv8), argv8      # the proof's lag, the pictures' px
    assert rec8['binding'] is None and 'tell' not in rec8['made_with'], rec8['binding']      # the shutter is closed: no late picture, nothing is asked of a row from outside
    pics8 = {k_ + 1: str(run8 / 'farm' / 'out' / ('%04d.png' % (1001 + k_))) for k_ in range(N8)}      # one digest a frame beside the shot's one, of the same read: the reader's own numbers
    assert rec8['pictures_frames'] == list(range(1, N8 + 1)) and rec8['pictures_each'] == {str(f_): truth.digest(pics8[f_]) for f_ in pics8}, (rec8['pictures_frames'], rec8.get('pictures_each'))
    assert rec8['pictures_sha256'] == truth.digest_pictures(pics8) == truthrun.shot_digest(rec8['pictures_each']) and 'binding_why' not in rec8, (rec8['pictures_sha256'], truth.digest_pictures(pics8))

    def again8(late, binding=None):
        """The driver once more on the same run: the file's shutter open (late: what the plain picture half a frame late shows), a row from outside or none."""
        (tmp / 'late.txt').write_text(late)
        b_ = run8 / 'truth' / 'S1' / 'binding.json'
        if b_.is_file():
            b_.unlink()
        if binding is not None:
            b_.write_text(json.dumps(binding))
        p_ = _sub.run([sys.executable, str(tree / 'drivers' / 'truthrun.py'), str(run8)] + named8, env=dict(_os.environ, C2V_SITE=str(site8), CUDA_VISIBLE_DEVICES='0,1'),
                      stdout=_sub.PIPE, stderr=_sub.STDOUT, text=True, timeout=900)
        assert p_.returncode == 0, p_.stdout[-700:]
        r_ = json.loads(left8.read_text())
        return r_, {x_['what']: x_ for x_ in r_['rows']}
    rec9, row9 = again8('tells')                           # every picture tells where along its path A is (the late picture is read at its late place): the pass, with nothing from outside
    assert rec9['ok'] is True and row9['target NAMED_a']['shown'] == 'shown where the state has it' and row9['target NAMED_a']['shown_tell'] == dict(tested=N8, untold=0, beyond=0), (rec9['says'], row9['target NAMED_a'])
    assert rec9['binding'] is None, rec9['binding']
    rec9, row9 = again8('smear')                           # the late picture is the picture on time (a smear): no picture tells, and no row binds them: NO VERDICT
    assert rec9['ok'] is None and row9['target NAMED_a']['ok'] is True and row9['target NAMED_a']['shown'] == 'shown in its place, not told along its path', (rec9['says'], row9['target NAMED_a'])
    assert row9['target NAMED_a']['shown_tell'] == dict(tested=N8, untold=N8, beyond=0, only=True) and row9['body b']['shown'] == 'shown where the state has it', row9      # (B stands: half a frame moves it nowhere, nothing is asked of it)
    assert rec9['binding'] == dict(asked=True, pictures=N8, what=None, ok=None, present=False, held=False, frames=list(range(1, N8 + 1))) and 'no row binds the delivered pictures to the render of this file' in rec9['says'], (rec9['binding'], rec9['says'])
    assert rec9['pictures_sha256'] == rec8['pictures_sha256'] and rec9['pictures_each'] == rec8['pictures_each'], (rec9['pictures_sha256'], rec8['pictures_sha256'])
    assert rec9['joined'] is True, rec9['joined']
    bind9 = dict(what='the frames rendered again (made up)', ok=True, frames=list(range(1, N8 + 1)), why='made up', file_sha256=rec9['file_sha256'], pictures_sha256=rec9['pictures_sha256'])
    for over_, want_, word_ in ((dict(), True, 'are bound to the render of this file at their own frames by the frames rendered again (made up)'), (dict(ok=False), None, 'failed'),
                                (dict(ok=None), None, 'gave no verdict'), (dict(frames=list(range(1, N8))), None, 'does not hold 1 of them'), (dict(file_sha256='0' * 64), None, 'gave no verdict'),
                                (dict(pictures_sha256='0' * 64), None, 'gave no verdict'), (dict(frames=None), None, 'gave no verdict')):
        rec9, row9 = again8('smear', dict(bind9, **over_))
        assert rec9['ok'] is want_ and word_ in rec9['says'] and rec9['binding']['held'] is (want_ is True) and rec9['binding']['present'] is True, (over_, rec9['ok'], rec9['says'][-500:], rec9['binding'])
        assert rec9['binding']['frames'] == list(range(1, N8 + 1)) and 'frames_why' not in rec9['binding'], rec9['binding']      # the frames asked: the same whatever the row from outside says
    rec9, row9 = again8('smear to 5')                      # a smear in five pictures only: those five frames are asked for, not every delivered one
    assert rec9['ok'] is None and row9['target NAMED_a']['shown_tell'] == dict(tested=N8, untold=5, beyond=0, only=True), (rec9['says'], row9['target NAMED_a'])
    assert rec9['binding'] == dict(asked=True, pictures=5, what=None, ok=None, present=False, held=False, frames=[1, 2, 3, 4, 5]) and len(rec9['pictures_each']) == N8, rec9['binding']
    for over_, want_, word_ in ((dict(frames=[1, 2, 3, 4, 5]), True, 'are bound to the render of this file'), (dict(frames=[1, 2, 3, 4]), None, 'does not hold 1 of them'),
                                (dict(frames=list(range(6, N8 + 1))), None, 'does not hold 5 of them')):
        rec9, row9 = again8('smear to 5', dict(bind9, **over_))
        assert rec9['ok'] is want_ and word_ in rec9['says'] and rec9['binding']['held'] is (want_ is True) and rec9['binding']['frames'] == [1, 2, 3, 4, 5], (over_, rec9['ok'], rec9['says'][-500:], rec9['binding'])
    (tmp / 'late.txt').unlink()
m8a, m8b = truthrun._module('truth', dict(kit=str(tree / 'kit'))), truthrun._module('truth', {})
assert m8a is m8b and m8a is sys.modules['c2v_kit_truth'], 'the driver loads one program of the kit twice: the functions of the first load are nobody\'s'
assert _pickle.loads(_pickle.dumps(m8a._b_one)) is m8a._b_one       # what a process that reads the pictures is handed
assert truthrun._module('proofs', {}) is truthrun._module('proofs', {}) and truthrun._module('proofs', {}) is not m8a
with tempfile.TemporaryDirectory() as tmp:
    for who_ in 'ab':                                      # the same name in another kit folder (an experiment arm) is another file: loaded, not taken for the one before
        (Path(tmp) / who_).mkdir()
        (Path(tmp) / who_ / 'made8.py').write_text('WHO = %r\n' % who_)
    assert [truthrun._module('made8', dict(kit=str(Path(tmp) / who_))).WHO for who_ in 'abba'] == list('abba')
    (Path(tmp) / 'half8.py').write_text('FIRST = 1\nraise RuntimeError("made up: stops half way")\n')
    for again_ in (0, 1):                                  # a load that did not finish is not kept as the module: asked again, it fails again
        try:
            truthrun._module('half8', dict(kit=tmp))
            raise AssertionError('a program of the kit that stopped while it was loaded was handed out as a module')
        except RuntimeError:
            assert 'c2v_kit_half8' not in sys.modules, again_
print('the driver: started as it is, it makes the passes itself, reads the delivered pictures with more than one process (%d here) and leaves the record; '
      'a program of the kit is one module however often it is asked for' % len(set(readers8)))
assert truthrun.mode({}) == '' and truthrun.mode(dict(proof_truth='judge')) == 'judge' and truthrun.mode(None) == ''
assert truthrun.chunks(1, 240, 8)[0] == (1, 30) and truthrun.chunks(1, 240, 8)[-1] == (211, 240) and truthrun.chunks(5, 7, 8) == [(5, 5), (6, 6), (7, 7)]
print('keys off: the list of the proof is the one it was')
print('PASS')
