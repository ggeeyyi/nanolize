#!/usr/bin/env python3
# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Where the things of a shot really are in the render, from the render itself, against where the data puts them.

    python3 kit/truth.py verdict DIR [--pictures 'PATTERN %04d' --offset 1000] [--out DIR/verdict] [--shot S1] [--report]
    python3 kit/truth.py compose proof.json truth.json [...]

A third witness beside the data and the picture's reader (docs/PROOF.md, "The render against the data"). DIR holds
what kit/truthpass.py wrote for a shot: cheap auxiliary renders of exactly the scene state the farm rendered (the
saved shot file, opened as the farm's worker opens it), and of the same file with the data alone (kit/prooftrack.py
hold, bound, put: the proof's own definition). No tracker and no lens model are in it. Two links:

  link A  the file's state against the data alone, per body (the objects under a thing a bound channel drives) and
          for a camera the data leads. Two witnesses per body: its own box (its eight corners through the camera,
          no render: nothing can stand before that) and the middle of what is seen of it (the render: its shape and
          everything else that makes the pixels). Faithful: the corners within TOL px at every frame, its motion
          the data's by the proof's own limits (SAME, GAIN, LATE of kit/proofs.py, on exact series), and the seen
          middles within TOL where nothing hides it. Deviates by N px. Too occluded to tell.
  link B  the delivered pictures against a plain picture of the file's state (the file's lamps and blur, few
          samples): each body's outline and twelve regions of the standing scene are looked for in the delivered
          picture. Shown where the state has it (to B_TOL px), shown away, not found, or cannot be told. Where a
          body is shown in its place, two readings of its motion, each with its band (moving()): the size of its
          motion in the pictures against the state's (GAIN, known to three standard errors; read only where its
          place ranges over REACH px), and which frame's state each picture shows (LATE). A reading passes only
          inside the limits with its band; outside with its band it fails; else "its motion not told".

What it cannot see: a motion under a pixel in the delivered pictures (its size and its moment are "not told"); two
things that look alike and were swapped; a grade (tones are not compared); what is put over the picture after the
render where it covers no body; the edit, the encode, the sound: the film file is not read, only the frames. A
thing that is in no pass (a volume) has no row. A body that has no box of its own and is partly hidden is "too
occluded to tell". The self-test (truthpass --teeth) shows on the shot itself that link A has teeth: the data read
late on a few frames must come out as deviating.

Numpy only at import; reads pictures with ffmpeg."""
import glob
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

TOL = 0.5            # px: a body whose two middles lie closer at every frame is in the data's place
SAME, GAIN, LATE = 0.9, (0.9, 1.1), 0.5      # the proof's own limits (kit/proofs.py) for "the data's motion": agreement, size, frames late
FLOOR = 0.02         # px a frame (rms): under it a series does not move (the kit's own floor)
MIN_PX = 12.0        # px of coverage under which a body's middle is not read
B_MIN_PX = 30        # px a body must show for the delivered picture to be searched for it
B_SEARCH = 12        # px searched each way
B_ALIKE = 0.5        # likeness (correlation under the outline) from which a place counts as found
B_TOL = 1.0          # px: the delivered picture shows the body where the state has it
B_GAIN = 0.05        # likeness: a place counts as another place only when it is this much more alike than the state's own place
REACH = 2.0          # px a body's place must range over in the pictures read for the size of its motion to be read from them: under it the reader's own bias (where in a pixel the thing lies) is as large as the motion
TELLS = 0.1          # how far a size must be known to be judged (half the width of GAIN)
BESIDE = None        # a camera no channel leads that the file moves, where the contract does not leave the camera to its author: None, the shot has no verdict by it; False, it fails the shot. The owner's decision, made in this one place
SURE = 3.0           # scatters of a row's own likeness by which one picture must differ to speak against the thing (clear())
HID = 0.02           # share of a body that is hidden, or by which what is seen of it differs between the two states, from which its seen middle is not its place
PASS_THREADS = 10    # threads of the Blender that makes the passes: this number, whatever the machine or the job has. Which of two writers of one value a load plays goes with it,
#                      so the passes are made with one count, the record keeps it, and passes made with another give no verdict


def load_late(folder):
    """The plain pictures of the state late (kit/truthpass.py makes them where the file's shutter is open), whichever
    files of the folder hold them: {frame: (how late each is, frames; the pictures)}."""
    out = {}
    for f in sorted(glob.glob(str(Path(folder) / '*fields_*.npz'))):
        z = np.load(f)
        if 'refl' in z.files and 'lates' in z.files:
            a, lates = z['refl'], np.asarray(z['lates'], np.float64)
            for i, fr in enumerate(z['frames']):
                out[int(fr)] = (lates, a[i])
    return out


def load(folder, prefix='chunk'):
    files = sorted(glob.glob(str(Path(folder) / (prefix + '_*.npz'))))
    if not files:
        raise SystemExit('no %s_*.npz in %s' % (prefix, folder))
    zs = [np.load(f, allow_pickle=False) for f in files]
    meta = json.loads(str(zs[0]['meta']))
    out = dict(meta=meta, names=[str(x) for x in zs[0]['names']], tnames=[str(x) for x in zs[0]['tnames']], subs=zs[0]['subs'], k0=int(zs[0]['k0']))
    frames = np.concatenate([z['frames'] for z in zs])
    order = np.argsort(frames)
    out['frames'] = frames[order]
    for k in zs[0].files:
        if k in ('meta', 'names', 'tnames', 'subs', 'k0', 'frames'):
            continue
        out[k] = np.concatenate([z[k] for z in zs])[order]
    out['metas'] = [json.loads(str(z['meta'])) for z in zs]
    return out


def shutter_weights(n):
    """Weights of n moments spread evenly from the opening to the closing of the shutter, for the mean over the open
    time (the two ends count half: the moments are the ends of n - 1 equal parts)."""
    if n < 2:
        return np.ones(1)
    w = np.ones(n)
    w[0] = w[-1] = 0.5
    return w / w.sum()


def neighbours(G, key):
    """G[key] at the frame before and at the frame after, frame by frame (nan where the frames do not follow each
    other, or there is none): as kept in G (key_m1, key_p1: a selection of frames carries them along) or made here."""
    if key + '_m1' in G:
        return G[key + '_m1'], G[key + '_p1']
    a = np.asarray(G[key], np.float64)
    f = np.asarray(G['frames'])
    m1, p1 = np.full(a.shape, np.nan), np.full(a.shape, np.nan)
    if len(f) > 1:
        i = np.nonzero(np.diff(f) == 1)[0]
        m1[i + 1], p1[i] = a[i], a[i + 1]
    if len(f) > 2:                                         # at the ends of a run of frames: the parabola through the three nearest frames, one frame on
        j = np.nonzero((np.diff(f)[:-1] == 1) & (np.diff(f)[1:] == 1))[0]          # j, j + 1, j + 2 follow each other
        first = j[~np.isin(j, i + 1)]                      # j has no frame before it
        m1[first] = 3.0 * a[first] - 3.0 * a[first + 1] + a[first + 2]
        last = j[~np.isin(j + 2, i)] + 2                   # j + 2 has no frame after it
        p1[last] = 3.0 * a[last] - 3.0 * a[last - 1] + a[last - 2]
    return m1, p1


def at(path, s, h=1.0):
    """Where the data has the points of a thing `s` frames after each frame's own moment. path: (F, 3, C, 2), the
    points `h` frames before the frame's moment, at it and `h` frames after; s: (F,) or (F, S). Through the three a
    parabola; where one side is missing a straight line through the two there are; the frame itself where both
    are. Returns (F, C, 2) or (F, S, C, 2).
    h an array (F, P): the moments (frames after the frame's own, ascending, nan after the last) of the P points of
    path (F, P, C, 2): the data's own samples, with straight lines between them as the data has them; beyond the
    first and the last point the path ends."""
    path = np.asarray(path, np.float64)
    if isinstance(h, np.ndarray):
        kn = np.asarray(h, np.float64)
        s = np.asarray(s, np.float64)
        s2 = s[:, None] if s.ndim == 1 else s
        nv = np.isfinite(kn).sum(axis=1)
        j = (np.where(np.isfinite(kn), kn, np.inf)[:, None, :] <= s2[:, :, None]).sum(axis=2) - 1      # the last point at or before s
        j = np.clip(j, 0, np.maximum(nv - 2, 0)[:, None])
        j1 = np.minimum(j + 1, kn.shape[1] - 1)
        rows = np.arange(len(kn))[:, None]
        k0_, k1_ = kn[rows, j], kn[rows, j1]
        with np.errstate(invalid='ignore', divide='ignore'):
            w = np.clip(np.where(k1_ > k0_, (s2 - k0_) / (k1_ - k0_), 0.0), 0.0, 1.0)
        a, b = path[rows, j], path[rows, j1]
        out = a + w[..., None, None] * (b - a)
        out[nv < 2] = np.nan
        return out[:, 0] if s.ndim == 1 else out
    a, b, c = path[:, 0], path[:, 1], path[:, 2]
    fa, fc = np.isfinite(a).all(axis=-1)[..., None], np.isfinite(c).all(axis=-1)[..., None]
    with np.errstate(invalid='ignore'):
        v = np.where(fa & fc, (c - a) / 2.0, np.where(fc, c - b, np.where(fa, b - a, 0.0)))
        q = np.where(fa & fc, (c - 2.0 * b + a) / 2.0, 0.0)
    s = np.asarray(s, np.float64) / float(h)
    if s.ndim == 1:
        return b + s[:, None, None] * v + (s ** 2)[:, None, None] * q
    return b[:, None] + s[:, :, None, None] * v[:, None] + (s ** 2)[:, :, None, None] * q[:, None]


def nearest(p, path, late, h=1.0):
    """The lag the proof allows: for every frame the moment within `late` frames of its own at which the data's path
    (at(), its three points `h` frames apart) lies nearest to where the film has the points of a thing, by the
    largest distance of a point. p: (F, C, 2).
    Returns (that distance (F,), the moment s (F,): the film shows the data's state of s frames later; so it is
    -s frames late). Where the path does not move, s is 0."""
    p, path = np.asarray(p, np.float64), np.asarray(path, np.float64)
    F = len(p)
    if not F:
        return np.zeros(0), np.zeros(0)

    def dist(s):                                           # s: (F, S) -> (F, S)
        out = np.full(s.shape, np.nan)
        n = max(1, int(2e6 // max(1, s.shape[1] * p.shape[1])))
        for i in range(0, F, n):
            with np.errstate(invalid='ignore'):
                e = np.sqrt(((p[i:i + n, None] - at(path[i:i + n], s[i:i + n], h[i:i + n] if isinstance(h, np.ndarray) else h)) ** 2).sum(axis=-1))
            e = np.where(np.isfinite(e), e, -1.0).max(axis=-1)
            out[i:i + n] = np.where(e < 0, np.nan, e)
        return out
    s = np.tile(np.linspace(-late, late, 41), (F, 1))
    step = late / 20.0
    rows = np.arange(F)
    for _ in range(5):
        g = dist(s) + 1e-9 * np.abs(s)                     # of moments that are as near, the frame's own
        j = np.argmin(np.where(np.isfinite(g), g, np.inf), axis=1)
        best = s[rows, j]
        s = np.clip(best[:, None] + np.linspace(-step, step, 11)[None], -late, late)
        step /= 5.0
    g = dist(best[:, None])[:, 0]
    return g, np.where(np.isfinite(g), best, 0.0)


def at_lag(p, path, s, h=1.0):
    """How far the points of a thing lie from the data's path at ONE moment for every frame: p (F, C, 2); path, h as
    at() takes them; s: frames after each frame's own moment. (F,): the largest distance of a point, nan where the
    path is not known at that moment."""
    p = np.asarray(p, np.float64)
    with np.errstate(invalid='ignore'):
        e = np.sqrt(((p - at(path, np.full(len(p), float(s)), h)) ** 2).sum(axis=-1))
    e = np.where(np.isfinite(e), e, -1.0).max(axis=-1)
    return np.where(e < 0, np.nan, e)


def single_lag(p, paths, found, strict, tol, late):
    """One lag for a row. The proof allows a film to be late by under `late` frames: ONE lag for the series (the
    picture's test measures one), not one for every frame. A thing that lies on the data's path at each frame, at a
    moment of that frame's own, is not late: at some frames it is elsewhere.
    p: (F, C, 2) the points of the thing frame by frame; paths: [(path, h)] the data's paths of those points around
    each frame's moment (at()); found: (F,) the moment nearest() found frame by frame (s: frames after the frame's
    own; the thing is -s late there); strict: (F,) how far it lies from the data's place at the frame's own moment.
    The row's moment: of the moments its own frames were found at, and the frames' own (0), the one at which the
    most frames lie within tol of one path; of two as good the nearer to 0. The end of the path (`late` frames or
    more) is another moment and is not tried. Returns (that moment s; fit (F,): the frames within tol of that path at
    that moment; how far each lies there (F,)). A frame at which the path is not known tells no lag: it fits where
    it is within tol at its own moment."""
    strict = np.asarray(strict, np.float64)
    with np.errstate(invalid='ignore'):
        fit0 = strict <= tol
    best = (int(fit0.sum()), 0.0, fit0, strict)
    found = np.asarray(found, np.float64)
    cand = np.unique(np.round(found[np.isfinite(found) & (np.abs(found) < late - 1e-9)], 3))
    cand = cand[cand != 0.0]
    cand = cand[np.argsort(np.abs(cand), kind='stable')]
    for path, h in paths or []:
        for s in cand:
            e = at_lag(p, path, s, h)
            e = np.where(np.isfinite(e), e, strict)
            with np.errstate(invalid='ignore'):
                fit = e <= tol
            if int(fit.sum()) > best[0]:
                best = (int(fit.sum()), float(s), fit, e)
    return best[1], best[2], best[3]


def body_series(G, members, late=None):
    """The series of one body: dict of arrays over the frames. late: the lag that is allowed (frames): then `corner`
    is how far the body's own box lies from the nearest point of the data's path within that lag (`corner_strict`:
    from the data's place at the frame itself; `lag_s`: the moment found), and `dm_path` holds the data's seen middle
    at the frame before, at the frame and after."""
    names, tn = G['names'], G['tnames']
    ii = np.array([names.index(n) for n in members if n in names], int)
    tt = [tn.index(n) for n in members if n in tn]
    F = len(G['frames'])
    k0 = G['k0']

    def mid(cov, cx, cy):
        c = np.nan_to_num(G[cov][:, ii]).astype(np.float64)
        s = c.sum(axis=1)
        with np.errstate(invalid='ignore', divide='ignore'):
            x = (c * np.nan_to_num(G[cx][:, ii])).sum(axis=1) / s
            y = (c * np.nan_to_num(G[cy][:, ii])).sum(axis=1) / s
        return s, np.stack([x, y], axis=1)
    out = {}
    out['seen'], out['p1'] = mid('film_n', 'film_cx', 'film_cy')
    out['cov'], out['gt'] = mid('film_cov', 'film_ccx', 'film_ccy')
    if 'film_ecov' in G and np.isfinite(G['film_ecov']).any():
        out['ecov'], out['gte'] = mid('film_ecov', 'film_ecx', 'film_ecy')
    else:
        out['ecov'], out['gte'] = out['cov'], out['gt']
    solo = G['film_solo'][:, ii]
    out['solo'] = np.where(np.isfinite(solo).any(axis=1), np.nansum(solo, axis=1), np.nan)
    with np.errstate(invalid='ignore', divide='ignore'):
        out['occluded'] = np.clip(1.0 - out['seen'] / out['solo'], 0.0, 1.0)
    if 'data_cov' in G:
        out['dcov'], out['dm'] = mid('data_cov', 'data_ccx', 'data_ccy')
        out['dseen'], out['dp1'] = mid('data_n', 'data_cx', 'data_cy')
        if late:
            side = []
            for j in (0, 1):
                H = {k: neighbours(G, k)[j] for k in ('data_cov', 'data_ccx', 'data_ccy')}
                c = np.nan_to_num(H['data_cov'][:, ii]).astype(np.float64)
                w = c.sum(axis=1)
                with np.errstate(invalid='ignore', divide='ignore'):
                    side.append(np.stack([(c * np.nan_to_num(H['data_ccx'][:, ii])).sum(axis=1) / w, (c * np.nan_to_num(H['data_ccy'][:, ii])).sum(axis=1) / w], axis=1))
            out['dm_path'] = np.stack([side[0], out['dm'], side[1]], axis=1)[:, :, None, :]
    # without a render: the box middles of the members, weighted by what is seen of each (all alike where nothing is seen)
    if tt:
        w = np.nan_to_num(G['film_cov'][:, [names.index(tn[t]) for t in tt]]).astype(np.float64) + 1e-6
        w /= w.sum(axis=1, keepdims=True)
        for st in ('film', 'data'):
            if st + '_an' not in G:
                continue
            a = G[st + '_an'][:, :, tt, 2:4].astype(np.float64)                 # frames, moments, members, 2
            p = (a * w[:, None, :, None]).sum(axis=2)                          # frames, moments, 2
            out[st + '_an'] = p[:, k0]
            out[st + '_an_exp'] = (p * shutter_weights(p.shape[1])[None, :, None]).sum(axis=1) - p[:, k0]      # what the open shutter adds to the moment
            out[st + '_an_depth'] = (G[st + '_an'][:, k0, tt, 4].astype(np.float64) * w).sum(axis=1)
        if 'film_corner' in G:                             # how far the body reaches in the picture: across the corners of its members' own boxes
            c = G['film_corner'][:, tt].astype(np.float64).reshape(F, -1, 2)
            with np.errstate(invalid='ignore'), __import__('warnings').catch_warnings():
                __import__('warnings').simplefilter('ignore')
                out['extent'] = np.sqrt(((np.nanmax(c, axis=1) - np.nanmin(c, axis=1)) ** 2).sum(axis=1))
        if 'film_corner' in G and 'data_corner' in G:      # how far the corners of the members' own boxes lie apart in the two states (their turn and size too)
            d = G['film_corner'][:, tt].astype(np.float64) - G['data_corner'][:, tt].astype(np.float64)             # frames, members, 8, 2
            e = np.sqrt((d ** 2).sum(axis=-1)).reshape(F, -1)
            out['corner'] = np.where(np.isfinite(e).any(axis=1), np.nanmax(np.where(np.isfinite(e), e, -1.0), axis=1), np.nan)
            if late:
                flat = lambda x: np.asarray(x)[:, tt].astype(np.float64).reshape(F, -1, 2)
                mid, paths = flat(G['data_corner']), []

                def sampled(key):
                    """The path as the passes kept it at the data's own samples: its points with the frame's own moment put in
                    among them (F, P + 1, C, 2), and their moments (F, P + 1)."""
                    kn = np.asarray(G['data_path_s'], np.float64)
                    pts = np.asarray(G[key])[:, :, tt].astype(np.float64).reshape(F, kn.shape[1], -1, 2)
                    kn = np.concatenate([kn, np.where(np.isfinite(kn).any(axis=1), 0.0, np.nan)[:, None]], axis=1)
                    pts = np.concatenate([pts, mid[:, None]], axis=1)
                    order = np.argsort(np.where(np.isfinite(kn), kn, np.inf), axis=1)
                    return np.take_along_axis(pts, order[:, :, None, None], axis=1), np.take_along_axis(kn, order, axis=1)
                dense = 'data_path_s' in G and np.isfinite(np.asarray(G['data_path_s'])).any()
                if dense and 'data_path' in G:
                    # as the passes kept it: the corners where the data alone puts them at the data's own samples up to that far
                    # before and after the frame's moment, through the frame's own camera (exact: the data's path has its corners
                    # there; and a thing can be late before a camera that is not)
                    paths.append(('own',) + sampled('data_path'))
                elif 'data_corner_lo' in G and np.isfinite(flat(G['data_corner_lo'])).any():
                    # passes that kept the two ends only: a curve through them and the frame's own moment
                    m1, p1, h = G['data_corner_lo'], G['data_corner_hi'], float((G['meta'].get('data') or {}).get('lag') or late)
                    paths.append(('own', np.stack([flat(m1), mid, flat(p1)], axis=1), h))
                if dense and 'data_path_whole' in G:                # the whole state late, its camera too: each point through the camera of its own moment
                    paths.append(('whole',) + sampled('data_path_whole'))
                else:                                               # or: the data's places at the frame before and after, each through its own frame's camera
                    m1, p1 = neighbours(G, 'data_corner')
                    paths.append(('whole', np.stack([flat(m1), mid, flat(p1)], axis=1), 1.0))
                near, at_s, kind = np.full(F, np.nan), np.zeros(F), np.zeros(F, int)
                out['rel'] = {}
                for ki, (name, pts, h) in enumerate(paths, 1):
                    n_, s_ = nearest(flat(G['film_corner']), pts, late, h)
                    with np.errstate(invalid='ignore'), __import__('warnings').catch_warnings():
                        __import__('warnings').simplefilter('ignore')      # how the thing as a whole moves in the picture along that path, from its own moment
                        out['rel'][name] = (np.nanmean(pts - mid[:, None], axis=2)[:, :, None, :], h)
                    out.setdefault('box', {})[name] = (pts, h)      # the corners themselves along that path, and at the frame's own moment (box0): how the box turns
                    take = np.isfinite(n_) & ~(n_ >= near)        # the nearer of the two paths; the first where they are as near
                    near, at_s, kind = np.where(take, n_, near), np.where(take, s_, at_s), np.where(take, ki, kind)
                out['box0'] = mid
                out['film_box'] = flat(G['film_corner'])           # the file's own corners: held against the path at the row's one lag (single_lag())
                out['path_by'] = ' or '.join(('the data\'s own samples up to %g frames before and after' % late if isinstance(h, np.ndarray) else 'the data %g frames before and after' % h)
                                             + (', through the frame\'s camera' if name == 'own' else ', each through the camera of its own moment') for name, _p, h in paths)
                if 'dm_path' in out:
                    # how the data's seen middle lies from the middle of its own box, at the frame before, at the frame and after
                    # (the data's own renders): a thing that turns shows another side of itself (turn_shift())
                    m1c, p1c = neighbours(G, 'data_corner')
                    with np.errstate(invalid='ignore'), __import__('warnings').catch_warnings():
                        __import__('warnings').simplefilter('ignore')
                        bm = np.stack([np.nanmean(flat(m1c), axis=1), np.nanmean(mid, axis=1), np.nanmean(flat(p1c), axis=1)], axis=1)
                    out['off_path'] = out['dm_path'] - bm[:, :, None, :]
                    # (only where the picture holds the whole of it at all three: what the picture's edge cuts shows less of itself, not another side)
                    rx, ry = (G['meta'].get('size') or (np.inf, np.inf))[:2]
                    with np.errstate(invalid='ignore'):
                        out['inside'] = np.all([(np.isfinite(c).all(axis=(1, 2)) & (c[..., 0] >= 0).all(axis=1) & (c[..., 0] <= rx).all(axis=1) &
                                                 (c[..., 1] >= 0).all(axis=1) & (c[..., 1] <= ry).all(axis=1)) for c in (flat(m1c), mid, flat(p1c))], axis=0)
                out['corner_strict'] = out['corner']
                better = np.isfinite(near) & np.isfinite(out['corner']) & (near < out['corner'])
                out['corner'] = np.where(better, near, out['corner'])
                out['lag_s'] = np.where(better, at_s, 0.0)
                out['lag_kind'] = np.where(better, kind, 0)
    return out


def lag_shift(s, lag=None):
    """How far the data's place of a body moves in the picture when the data is read at the lag found for it (the
    series of body_series with a box of its own): (F, 2). lag: one lag for every frame (s frames after each frame's
    own moment), along the path most frames were found on; default: at each frame the lag found there."""
    F = len(s['lag_s'])
    out = np.zeros((F, 2))
    kinds = list(s['rel'])
    if lag is not None:
        used = s['lag_kind'][s['lag_kind'] > 0]
        ki = int(np.bincount(used).argmax()) if len(used) else 1
        rel, h = s['rel'][kinds[ki - 1]]
        return np.nan_to_num(at(rel, np.full(F, float(lag)), h)[:, 0])
    for ki, name in enumerate(kinds, 1):
        rel, h = s['rel'][name]
        m = s['lag_kind'] == ki
        if m.any():
            out[m] = np.nan_to_num(at(rel, s['lag_s'], h)[:, 0])[m]
    return out


def turn_shift(s, lag=None, clear=None):
    """How far the data's seen middle moves against the middle of its own box when the data is read at the lag found
    for a body (lag_shift() moves it with the box; a thing that turns, or whose shape the data changes, also shows
    another side): from the data's own renders at the frame before, at the frame and after, a curve through the
    three. (F, 2); nothing (0) where one of the three is missing, where the thing is not clear of what hides it at the
    frame and at both neighbours (clear: (F,) bool), since there the seen middle moves by what stands before it, and
    where the picture does not hold the whole of its boxes at all three (its edge cuts the thing: less of it is seen,
    not another side). lag: one lag for every frame; default: at each frame the lag found there."""
    F = len(s['lag_s'])
    if 'off_path' not in s:
        return np.zeros((F, 2))
    p = np.asarray(s['off_path'], np.float64)
    ok = np.isfinite(p).all(axis=(1, 2, 3))
    if 'inside' in s:
        ok &= np.asarray(s['inside'], bool)
    if clear is not None:
        c = np.asarray(clear, bool)
        ok &= c & np.r_[c[:1], c[:-1]] & np.r_[c[1:], c[-1:]]
    out = at(p, s['lag_s'] if lag is None else np.full(F, float(lag)), 1.0)[:, 0] - p[:, 1, 0]
    out[~ok] = 0.0
    return np.nan_to_num(out)


def load_fields(folder, keys=('idx', 'ref')):
    """The per-pixel fields of a shot, whichever files of the folder hold them: (frames all keys share, {key: array})."""
    got = {k: {} for k in keys}
    for f in sorted(glob.glob(str(Path(folder) / '*fields_*.npz'))):
        z = np.load(f)
        for k in keys:
            if k in z.files:
                a = z[k]
                for i, fr in enumerate(z['frames']):
                    got[k][int(fr)] = a[i]
    got = {k: v for k, v in got.items() if v}
    if not got:
        return None, {}
    frames = sorted(set.intersection(*(set(v) for v in got.values())))
    return np.array(frames), {k: np.stack([v[f] for f in frames]) for k, v in got.items()}


def read_gray(path, ff):
    p = subprocess.run([ff, '-nostdin', '-v', 'error', '-threads', '1', '-i', str(path), '-frames:v', '1', '-pix_fmt', 'gray', '-f', 'image2pipe', '-c:v', 'pgm', '-'],
                       capture_output=True, timeout=180)
    m = re.match(rb'P5\s+(\d+)\s+(\d+)\s+(\d+)\s', p.stdout)
    if p.returncode or not m:
        raise ValueError('cannot read %s: %s' % (path, p.stderr.decode('utf-8', 'replace')[-160:]))
    w, h = int(m[1]), int(m[2])
    return np.frombuffer(p.stdout, np.uint8, w * h, m.end()).reshape(h, w).astype(np.float32) / 255.0


def stats(e):
    e = np.asarray(e, np.float64)
    e = e[np.isfinite(e)]
    if not len(e):
        return dict(n=0, median=None, p95=None, max=None)
    return dict(n=int(len(e)), median=float(np.median(e)), p95=float(np.percentile(e, 95)), max=float(e.max()))


def norm(v):
    return np.sqrt((np.asarray(v, np.float64) ** 2).sum(axis=-1))


def motion(film, data):
    """Two series of places (frames, 2), nan where not read: is the motion from frame to frame the same. The kit's
    compare() in short (agreement 2 a.b / (a.a + b.b), size a.b / b.b, the lag of the best correlation), on steps
    between neighbouring frames that both series have."""
    a, b = np.diff(np.asarray(film, np.float64), axis=0), np.diff(np.asarray(data, np.float64), axis=0)
    n = len(a)

    def at(lag):
        x, y = (a[lag:], b[:n - lag]) if lag >= 0 else (a[:n + lag], b[-lag:])
        ok = np.isfinite(x).all(axis=1) & np.isfinite(y).all(axis=1)
        if ok.sum() < 6:
            return None, None
        x, y = x[ok], y[ok]
        return (x - x.mean(axis=0)).ravel(), (y - y.mean(axis=0)).ravel()
    x, y = at(0)
    if x is None:
        return dict(n=0, moves=None)
    ra, rb = float(np.sqrt((x * x).mean() * 2)), float(np.sqrt((y * y).mean() * 2))
    out = dict(n=int(len(x) // 2), rms_film=ra, rms_data=rb, left=float(np.sqrt(((x - y) ** 2).mean() * 2)))
    if rb < FLOOR:
        out.update(moves=False, ok=ra < FLOOR, why='at rest in the data' + ('' if ra < FLOOR else ', the film moves it by %.3f px a frame (rms)' % ra))
        return out
    cor = lambda u, v: float((u * v).sum() / np.sqrt((u * u).sum() * (v * v).sum())) if (u * u).sum() > 0 and (v * v).sum() > 0 else 0.0
    cs = {}
    for lag in range(-3, 4):
        u, v = at(lag)
        if u is not None:
            cs[lag] = cor(u, v)
    best = max(cs, key=lambda k: (cs[k], -abs(k)))
    fine = float(best)
    if best - 1 in cs and best + 1 in cs:
        den = cs[best - 1] - 2 * cs[best] + cs[best + 1]
        fine = best + (0.5 * (cs[best - 1] - cs[best + 1]) / den if den < 0 else 0.0)
    agree, gain = float(2 * (x * y).sum() / ((x * x).sum() + (y * y).sum())), float((x * y).sum() / (y * y).sum())
    out.update(moves=True, agreement=agree, size=gain, corr=cs[0], lag=fine, corr_at_lag=cs[best])
    late = abs(fine) >= LATE and cs[best] - cs[0] >= 0.02
    if late:
        out.update(ok=False, why='its motion is the data\'s %.2f frames %s' % (abs(fine), 'late' if fine > 0 else 'early'))
    elif cs[0] >= SAME and not GAIN[0] <= gain <= GAIN[1]:
        out.update(ok=False, why='its motion is the data\'s at %.3f times the size' % gain)
    elif agree < SAME:
        out.update(ok=False, why='its motion is not the data\'s (agreement %.2f, size %.2f)' % (agree, gain))
    else:
        out.update(ok=True, why='its motion is the data\'s (agreement %.4f, size %.4f)' % (agree, gain))
    return out


# ---------------------------------------------------------------- link A
def within(G, mem, mine, view, tol=TOL, moved=None, owner=None):
    """A thing that the file shows elsewhere than the data alone does: is it its own motion that deviates, or does
    the thing change within itself beside the data (a part of it moved by curves of its own, a shape changed by
    shape keys, by its data or by nodes)? The contract speaks of what its channels drive, of what carries that and
    of what `rides` names: a deviation there stands. Of a part or a shape that no channel drives it does not speak.
    mine: the datablocks with curves beside the data on members of this thing, or on what carries members within it
    (meta data.beside, each with `of`: [object, as what]); meta data.carried: what hangs on an object that curves
    of its own move; data.riders: the objects the contract's `rides` names; owner: what the thing's channel drives.
    Returns None (its own motion is not shown to be the data's, or the contract binds what changes: the deviation
    stands), or what shows that its own motion is the data's, place, turn and size: {"parts": the members that
    change, "of", "rest": the largest distance (px) of a corner of a witness's box from the data's (after the lag
    the proof allows; and the witness's motion is the data's), "by": the members nothing beside the data is on
    (their own boxes), "still": the members whose shape alone changes (the box that does not change with the shape:
    film_rigid, data_rigid of the passes), "owner": where every member is moved by curves on objects, what the
    channel drives, by the box the passes gave it (data.owner_box: the box around what hangs on it, carried by the
    owner alone)}. Passes without those boxes have the first witness alone."""
    data = G['meta'].get('data') or {}
    tn = list(G['tnames'])
    changed = {n for b in mine for n, _role in b.get('of') or [] if n in mem}
    movers = {n for b in mine for n, role in b.get('of') or [] if role == 'object'}
    hung = {c for n in movers for c in (data.get('carried') or {}).get(n) or []}      # what hangs on a part that moves by itself moves with it
    changed |= {c for c in hung if c in mem}
    if not changed or (changed | movers) & set(data.get('riders') or []) or owner in movers:
        # nothing beside the data is on it; or on a thing the contract says rides the data (nothing of its own may move that); or on
        # what the channel itself drives (then it is the thing's own motion that the file changes)
        return None
    out = dict(parts=len(changed), of=len(mem), names=sorted(changed)[:8])
    rigid = 'film_rigid' in G and 'data_rigid' in G
    rest = [n for n in mem if n not in changed and n in tn]
    still = [n for n in mem if n in changed and n not in movers and n not in hung and n in tn] if rigid else []
    by_owner = not rest and not still and rigid and owner in tn and owner in (data.get('owner_box') or [])
    Gr = None
    if still or by_owner:                                  # the boxes that do not change with the shape, and the objects' own origins as their middles
        Gr = {k: v for k, v in G.items() if not (k.startswith('data_corner') or k.startswith('data_path'))}
        Gr.update(film_corner=G['film_rigid'], data_corner=G['data_rigid'], **{'data_corner_' + k: G['data_rigid_' + k] for k in ('lo', 'hi') if 'data_rigid_' + k in G})
        if 'data_rigid_path' in G and 'data_path_s' in G:
            Gr.update(data_path=G['data_rigid_path'], data_path_s=G['data_path_s'])
        for st in ('film_an', 'data_an'):
            if st in G:
                Gr[st] = np.array(G[st], dtype=np.float64)
                Gr[st][..., 2:4] = Gr[st][..., 0:2]
    worst = []
    for names, g_ in ((rest, G), ([owner] if by_owner else still, Gr)):
        if not names:
            continue
        sr = body_series(g_, names, LATE)
        if 'corner' not in sr:
            return None
        rc = np.where(view, sr['corner'], np.nan)
        if not np.isfinite(rc).any() or float(np.nanmax(rc)) > tol:
            return None
        if 'lag_s' in sr and 'corner_strict' in sr:        # within the tolerance only at the end of the data's path: another moment, as on the thing's own row
            with np.errstate(invalid='ignore'):
                st = np.where(view, sr['corner_strict'], np.nan)
                if (np.isfinite(st) & (st > tol) & (np.abs(sr['lag_s']) >= LATE - 1e-9)).any():
                    return None
        if moved is not None and 'data_an' in sr:
            lag = 0.0
            if 'lag_s' in sr and 'corner_strict' in sr:
                with np.errstate(invalid='ignore'):
                    late = np.isfinite(rc) & (np.where(view, sr['corner_strict'], np.nan) - rc > 0.1 * tol)
                lag = float(np.median(sr['lag_s'][late])) if late.any() else 0.0
            sh = lag_shift(sr, lag) if lag and 'rel' in sr else 0.0
            if moved(np.where(view[:, None], sr['film_an'], np.nan), np.where(view[:, None], sr['data_an'] + sh, np.nan)).get('ok') is False:
                return None
        worst.append(float(np.nanmax(rc)))
    if not worst:
        return None                                        # nothing shows the thing's own motion
    return dict(out, rest=max(worst), by=len(rest), **(dict(still=len(still)) if still else {}), **(dict(owner=owner) if by_owner else {}))


def bodies_of(meta):
    """What is judged: every body (the objects under a thing a bound channel drives), and of a thing the contract
    names (`part`) the objects that are in such a body, where they are not one of the bodies as a whole. A named
    thing that no channel moves is not judged: "the data alone" says nothing of where it should be."""
    out = [(g, meta['members'][g]) for g in meta['bodies']]
    led = {n for _g, m in out for n in m}
    for part, mem in (meta.get('parts') or {}).items():
        mem = [n for n in mem if n in led]
        if mem and not any(set(mem) == set(m) for _g, m in out):
            out.append(('part ' + part, mem))
    return out


def link_a(G, tol=TOL, min_px=MIN_PX, steps=True):
    """Rows per body, the camera's row (or None), and the series. steps=False: the frames do not follow each other
    (the self-test), so only the placing is judged and no motion from frame to frame."""
    moved = motion if steps else (lambda film, data: dict(n=0, moves=None))
    meta = G['meta']
    frames = G['frames']
    rows, series = [], {}
    has_data = 'data_cov' in G and np.isfinite(G['data_cov']).any()
    beside = (meta.get('data') or {}).get('beside') or []  # curves the file has on datablocks no bound channel owns (truthpass)
    groups = meta.get('groups') or {}
    # A lens that bends lines (a panoramic camera): what is seen of a thing went through that lens in both states (renders), so a
    # deviation read there is one of the picture. The boxes and the camera's own row were brought through a plain lens: their px
    # are not the picture's. So through such a lens nothing is passed and nothing is failed by them.
    pano = (meta.get('camera') or {}).get('type') == 'PANO'
    Gv = G if not pano else {k: v for k, v in G.items() if not (k.endswith('_an') or '_corner' in k or '_rigid' in k)}
    for g, mem in bodies_of(meta):
        s = body_series(Gv, mem, LATE)
        if has_data and not ((s['cov'] >= min_px) & (s['dcov'] >= min_px)).any() and ((s['seen'] >= min_px) & (s['dseen'] >= min_px)).any():
            # no coverage in the sharp pass (a thing light passes through) but an outline in the pass of first surfaces: read by that
            s = dict(s, cov=s['seen'], gt=s['p1'], dcov=s['dseen'], dm=s['dp1'], ecov=np.zeros_like(s['seen']))
            s.pop('dm_path', None)
        series[g] = s
        seen = s['cov'] >= min_px
        row = dict(body=g, objects=len(mem), frames=int(len(frames)), frames_seen=int(seen.sum()),
                   seen_px=float(np.median(s['seen'][seen])) if seen.any() else 0.0,
                   occluded=float(np.nanmedian(s['occluded'][seen])) if seen.any() and np.isfinite(s['occluded'][seen]).any() else None,
                   occluded_max=float(np.nanmax(s['occluded'])) if np.isfinite(s['occluded']).any() else None)
        if 'film_an' in s:
            row['speed'] = stats(norm(np.diff(s['film_an'], axis=0)))
        if not has_data:
            row.update(verdict='not told', why='no state "the data alone" was rendered', ok=None)
            rows.append(row)
            continue
        dseen = s['dcov'] >= min_px
        both = seen & dseen
        d = np.where(both[:, None], s['gt'] - s['dm'], np.nan)
        clear = np.isfinite(s['occluded']) & (s['occluded'] <= HID)      # nothing stands before it in the file's state (the solo pass)
        if 'dm_path' in s:
            # The proof allows a lag of LATE frames: a thing is where the data puts it when it lies on the data's path within
            # that lag. Its own box says at which moment (lag_s); the middle of what is seen of it is held against the data's
            # at that moment. A thing with no box of its own: the nearest point of the path of its seen middle.
            if 'lag_s' not in s:
                _near, s['lag_s'] = nearest(s['gt'][:, None, :], s['dm_path'], LATE)
                dl = np.where(both[:, None], s['gt'] - at(s['dm_path'], s['lag_s'])[:, 0], np.nan)
            else:                                          # the data's seen middle, moved as its box moves to the moment the box found,
                # and against its box as the data's own renders of the neighbouring frames say (a thing that turns shows another side)
                dl = np.where(both[:, None], s['gt'] - (s['dm'] + lag_shift(s) + turn_shift(s, None, clear)), np.nan)
            with np.errstate(invalid='ignore'):
                d = np.where((norm(dl) < norm(d))[:, None], dl, d)
        e = norm(d)
        s['d_moment'] = d
        one = (seen & (s['dcov'] < 1.0)) | (dseen & (s['cov'] < 1.0))            # in the picture in one state only
        place = norm(s['film_an'] - s['data_an']) if 'data_an' in s else np.full(len(frames), np.nan)
        corner = np.where(seen | dseen, s['corner'], np.nan) if 'corner' in s else np.full(len(frames), np.nan)
        row['corner'] = stats(corner)
        if 'lag_s' in s:                                   # the lag found, where allowing it changes what is read (frames; + late, - early)
            strict = np.where(seen | dseen, s['corner_strict'], np.nan) if 'corner_strict' in s else norm(np.where(both[:, None], s['gt'] - s['dm'], np.nan))
            after = corner if 'corner_strict' in s else norm(d)
            with np.errstate(invalid='ignore'):
                matters = np.isfinite(strict) & np.isfinite(after) & (strict - after > 0.1 * tol)
            row.update(lag=float(-np.median(s['lag_s'][matters])) if matters.any() else 0.0, lag_frames=int(matters.sum()), strict=stats(strict))
            # The proof takes a lag of LATE frames or more for another moment (kit/proofs.py: abs(late) >= LATE). The data's path
            # ends there: a frame that lies within the tolerance only at the end of the path is not on what is allowed.
            with np.errstate(invalid='ignore'):
                limit = np.isfinite(strict) & np.isfinite(after) & (strict > tol) & (after <= tol) & (np.abs(s['lag_s']) >= LATE - 1e-9)
            row['lag_limit'] = int(limit.sum())
            # One lag for the row (single_lag()): a frame that lies on the data's path only at a moment of its own, not at the row's,
            # is not on what the proof allows. Its own box where it has one, else the middle of what is seen of it.
            if s.get('box') and 'film_box' in s and 'corner_strict' in s:
                s_row, fits, _at = single_lag(s['film_box'], list(s['box'].values()), s['lag_s'], s['corner_strict'], tol, LATE)
            elif 'dm_path' in s and 'box' not in s:
                s_row, fits, _at = single_lag(s['gt'][:, None, :], [(s['dm_path'], 1.0)], s['lag_s'], strict, tol, LATE)
            else:
                s_row, fits = 0.0, None
            if fits is not None:
                with np.errstate(invalid='ignore'):
                    other = np.isfinite(strict) & np.isfinite(after) & (after <= tol) & ~fits
                row.update(lag_row=float(-s_row), lag_other=int(other.sum()))
        # Its motion is held against the data's at the one lag found (the median over the frames where allowing it changed what
        # was read): a thing a quarter of a frame late moves as the data says, a quarter of a frame late. One lag for the shot: a
        # thing that is early at one frame and late at the next does not move as the data says.
        one_lag = -row['lag'] if row.get('lag_frames') and abs(row['lag']) < LATE - 1e-9 else 0.0
        sh = 0.0 if not one_lag else lag_shift(s, one_lag) if 'rel' in s else np.nan_to_num(at(s['dm_path'], np.full(len(frames), one_lag))[:, 0] - s['dm'])
        # (the middle of what is seen also moves against the box where the thing turns: turn_shift(); the box's own motion below does not)
        mo = moved(np.where(both[:, None], s['gt'], np.nan), np.where(both[:, None], s['dm'] + sh + (turn_shift(s, one_lag, clear) if one_lag and 'rel' in s else 0.0), np.nan))
        row.update(told=int(both.sum()), moment=stats(e), place=stats(place), in_one_state_only=int(one.sum()), motion=mo,
                   cov_differs=stats(np.where(both, np.abs(s['cov'] - s['dcov']) / np.maximum(s['cov'], 1.0), np.nan)))
        if 'data_an_exp' in s:
            row['exposed'] = stats(norm(np.where((both & (s['ecov'] >= min_px))[:, None], s['gte'] - (s['dm'] + s['data_an_exp']), np.nan)))
        big = e > tol
        # Two witnesses. Its own box (no render): where the file puts the thing against where the data alone puts it; nothing
        # can stand before that. What is seen of it (the render): its shape and everything else that makes the pixels, but
        # the middle of what is seen moves when a thing before it moves, and what is not led by the data stands still in
        # the state "the data alone". So the box decides its placing; the seen middle decides where nothing hides it.
        view = seen | dseen
        own = np.isfinite(corner).any()
        cmax = float(np.nanmax(corner)) if own else None
        mo_an = moved(np.where(view[:, None], s['film_an'], np.nan), np.where(view[:, None], s['data_an'] + sh, np.nan)) if own and 'data_an' in s else {}
        row['motion_box'] = mo_an
        occ = s['occluded']                                # the share of it that is hidden in the file's state (the solo pass); nan where that was not made
        dc = np.abs(s['cov'] - s['dcov']) / np.maximum(np.maximum(s['cov'], s['dcov']), 1.0)
        ext = np.nan_to_num(s['extent']) if 'extent' in s else np.zeros(len(frames))
        room = (2.0 * np.nan_to_num(occ) + dc) * ext       # how far a thing before it, standing elsewhere in the other state, can move the middle of what is seen
        hid = (np.nan_to_num(occ) > HID) | (dc > HID) | (both & ~np.isfinite(occ)) | (np.nan_to_num(e, nan=np.inf) <= room)
        row['hidden_frames'] = int((hid & view).sum())
        emax = float(np.nanmax(e)) if both.any() else None
        if not both.any() and not one.any():
            row.update(verdict='too occluded to tell', n=None, ok=None,
                       why='never %d px in the picture; its own box lies %s px from where the data alone puts it (no render)' % (
                           int(min_px), '-' if cmax is None else 'up to %.3f' % cmax))
        elif own and cmax > tol:
            cb = corner > tol
            row.update(verdict='deviates', n=cmax, ok=False,
                       why='a corner of its own box lies up to %.2f px from where the data alone puts it (%d of %d frames, first: %d; no render); the middle of what is seen of it %s px' % (
                           cmax, int(cb.sum()), int(view.sum()), int(frames[np.argmax(cb)]), '-' if emax is None else 'up to %.2f' % emax))
        elif row.get('lag_limit'):
            lg = float(-np.median(s['lag_s'][limit]))
            row.update(verdict='deviates', n=float(np.nanmax(strict[limit])), ok=False,
                       why='at %d of %d frames it lies within %.2f px of the data\'s path only at the end of that path, %.2f frames %s: the proof takes a lag of %.1f frames or more for '
                           'another moment; at those frames\' own moment it lies up to %.2f px from the data\'s place (first: frame %d)' % (
                               int(limit.sum()), int(view.sum()), tol, abs(lg), 'late' if lg > 0 else 'early', LATE, float(np.nanmax(strict[limit])), int(frames[np.argmax(limit)])))
        elif row.get('lag_other'):
            row.update(verdict='deviates', n=float(np.nanmax(strict[other])), ok=False,
                       why='at %d of %d frames it lies within %.2f px of the data\'s path only at another lag than the row\'s (%.2f frames %s: the lag at which the most frames lie on '
                           'that path): the proof allows one lag for the series, not one for each frame; at those frames\' own moment it lies up to %.2f px from the data\'s place '
                           '(first: frame %d)' % (int(other.sum()), int(view.sum()), tol, abs(row['lag_row']), 'late' if row['lag_row'] > 0 else 'early',
                                                  float(np.nanmax(strict[other])), int(frames[np.argmax(other)])))
        elif own and mo_an.get('ok') is False:
            row.update(verdict='deviates', n=cmax, ok=False, why='its own box lies within %.2f px of the data\'s at every frame (most %.3f px), but %s' % (tol, cmax, mo_an['why']))
        elif one.any() or big.any():
            bad = one | (both & big)
            what = ('the middle of what is seen of it lies up to %.2f px from the data\'s (%d of %d frames, first: %d)' % (float(np.nanmax(e[both & big])), int((both & big).sum()), int(both.sum()), int(frames[np.argmax(both & big)]))
                    if (both & big).any() else 'it is in the picture in one of the two states only at %d frame(s) (first: %d)' % (int(one.sum()), int(frames[np.argmax(one)])))
            if (bad & ~hid).any():
                row.update(verdict='deviates', n=float(np.nanmax(e[both & big])) if (both & big).any() else None, ok=False,
                           why=what + (', and nothing hides it there' if own else '') + ('; its own box is the data\'s (most %.3f px): its shape or what shows of it differs' % cmax if own else ''))
            elif own:
                row.update(verdict='faithful', n=cmax, ok=True,
                           why='placed as the data says (its own box, most %.3f px, no render; %s); %s, all of them frames where part of it is hidden: what stands before it is not where the state "the data alone" has it' % (
                               cmax, mo_an.get('why') or 'too few steps to compare its motion', what))
            else:
                row.update(verdict='too occluded to tell', n=None, ok=None, why=what + ', all of them frames where part of it is hidden, and it has no box of its own to go by')
        elif mo.get('ok') is False and not (hid & both).any():
            row.update(verdict='deviates', n=emax, ok=False, why='within %.2f px of the data\'s place at every frame (most %.3f px), but %s' % (tol, emax, mo['why']))
        elif mo.get('ok') is False and not own:
            row.update(verdict='too occluded to tell', n=None, ok=None,
                       why='within %.2f px of the data\'s place at every frame (most %.3f px); the middle of what is seen of it moves otherwise (%s) while part of it is hidden, and it has no box of its own to go by' % (tol, emax, mo['why']))
        else:
            note = ''
            if row.get('lag_frames'):
                note = '; on the data\'s path %.2f frames %s (the proof allows %.1f): at the frame\'s own moment it lies up to %.2f px from the data\'s place by %s (%d frames)' % (
                    abs(row['lag']), 'late' if row['lag'] > 0 else 'early', LATE, row['strict']['max'],
                    'the farthest corner of its own box' if 'corner_strict' in s else 'the middle of what is seen of it', row['lag_frames'])
            if mo.get('ok') is False:
                note += '; the middle of what is seen of it moves otherwise by up to %.3f px while part of it is hidden (%d frames)' % (emax, int((hid & both).sum()))
            row.update(verdict='faithful', n=emax, ok=True, why='%d frames read, most %.3f px; %s%s' % (
                int(both.sum()), emax, (mo_an.get('why') if own and mo.get('ok') is False else mo.get('why')) or 'too few steps to compare its motion', note))
        if row.get('n') is not None:                       # what this row's px is measured on, in the row's own words
            row['by'] = ('the farthest corner of its own box' if (own and row['n'] == cmax) or ((row.get('lag_limit') or row.get('lag_other')) and 'corner_strict' in s)
                         else 'the middle of what is seen of it')
            row['why'] = '%s [px: %s]' % (row.get('why') or '', row['by'])
        if pano and row.get('ok') is True:
            row.update(verdict='not told', ok=None, lens='bent',
                       why='the shot\'s lens bends lines: the middle of what is seen of it, through that lens in both states, lies where the data alone puts it (%s), but its box, '
                           'which shows its turn and its size, was not brought through that lens' % row['why'])
        if row.get('ok') is False and beside:              # a thing that deviates: what the file has on it that the contract does not name
            grp, hangs = {groups.get(n) for n in mem} - {None}, (meta.get('data') or {}).get('carried') or {}
            mine = [b for b in beside if any(n in mem or (groups.get(n) in grp and not set(hangs.get(n) or []).isdisjoint(mem)) for n, _role in b.get('of') or [])]
            if mine:
                row['beside'] = [dict(id=b.get('id'), kind=b.get('kind'), curves=b.get('curves'), keys=b.get('keys')) for b in mine[:8]]
                row['why'] += '; in the file and in no channel of the contract: ' + ', '.join(
                    '%s %s (%s curves, up to %s keys)' % (b.get('kind'), b.get('id'), b.get('curves'), b.get('keys')) for b in mine[:3]) + (
                    ' and %d more' % (len(mine) - 3) if len(mine) > 3 else '')
                ch = meta.get('chans') or {}                # what the thing's channel drives: the body's own, or that of the one body a named part lies in
                own_by = (ch.get(g) or ch.get(str(g).split('+')[0]) or (ch.get(next(iter(grp))) if len(grp) == 1 else None) or
                          (ch.get(str(next(iter(grp))).split('+')[0]) if len(grp) == 1 else None) or {}).get('owner')
                inner = within(G, mem, mine, view, tol, moved, own_by) if steps and not pano else None      # (the self-test judges the placing alone: there a box off its place is a deviation)
                if pano:                                   # its boxes would have to tell its own motion from a change within it: not through this lens
                    row.update(verdict='not told', ok=None, lens='bent', why='the shot\'s lens bends lines, so its own motion is not told from a change within itself: ' + row['why'])
                if inner:
                    # Its own motion is the data's and it changes within itself by what no channel of the contract owns: the same
                    # kind of finding as a camera moved beside the data. Said with its size; the decision is BESIDE's.
                    bits = (['the %d of its %d parts that nothing but the data moves lie where the data alone puts them' % (inner['by'], inner['of'])] if inner['by'] else []) + (
                        ['the %d whose shape alone changes are placed, turned and sized as the data says (their boxes as they stood at the first frame, carried by their own placing)' % inner['still']]
                        if inner.get('still') else []) + (
                        ['what its channel drives (%s) carries the box of the thing where the data alone puts it: its place, turn and size are the data\'s, and every one of its parts '
                         'is moved by something of its own' % inner['owner']] if inner.get('owner') else [])
                    shows = '%s (a corner of their boxes most %.3f px away; no render)' % (' and '.join(bits), inner['rest'])
                    row.update(verdict='changes within itself beside the data', ok=BESIDE, within=inner, **(dict(owes=True) if BESIDE is None else {}))
                    row['why'] = ('its own motion is the data\'s: %s. Within itself it changes beside the data (%d of its %d parts): %s. The contract speaks of what its channels drive, of what '
                                  'carries that and of what `rides` names, not of these, so %s' % (
                                      shows, inner['parts'], inner['of'], row['why'], 'the shot has no verdict by it' if BESIDE is None else 'this is held against the shot'))
        rows.append(row)
    cam = None
    led = (meta.get('data') or {}).get('camera_led')
    noise = (meta.get('data') or {}).get('no_noise', True)     # the contract's data.no_noise: true (the default) holds the camera to the data too
    author = noise is not True                             # "bound" or false: the camera is left to its author
    allowed_by = 'data.no_noise is %s' % json.dumps(noise)
    bc = (meta.get('data') or {}).get('beside_camera') or []   # what moves the camera in the file and is in no channel (truthpass)
    bent = (meta.get('camera') or {}).get('type') not in (None, 'PERSP')
    if has_data and led and (bent or ('data_set' in G and np.isfinite(G['data_set'][:, 0]).any())) and 'data_an_cam' in G and 'film_an_cam' in G:
        ds = G['data_set'] if 'data_set' in G else np.full((len(frames), 5), np.nan)
        e = norm(ds[:, :2])
        cam = dict(body='camera (the standing scene through it)', moment=stats(e), spread=stats(ds[:, 2]), points=int(np.nanmedian(ds[:, 4])) if np.isfinite(ds[:, 4]).any() else 0)
        # the motion of the picture by the camera alone: a point of the world before the lens, through the film's camera and through the data's
        k0 = G['k0']
        mf, md = G['film_an_cam'][:, k0], G['data_an_cam'][:, k0]
        dep = np.nan_to_num(G['film_depth'][0]) if 'film_depth' in G else np.zeros(1)
        wgt = np.nan_to_num(G['film_n'][0]) if 'film_n' in G else np.zeros(1)
        ok = (dep > 0) & (wgt > 0)
        D = float(np.average(dep[ok], weights=wgt[ok])) if ok.any() else 5.0
        X = (mf[0].reshape(4, 4) @ np.array([0.0, 0.0, -D, 1.0]))[:3]
        pf, pd = through(mf, X, meta), through(md, X, meta)
        mo = moved(pf, pd) if pf is not None else dict(n=0, moves=None)
        cam['motion'] = mo
        if bent:                                           # the lens bends lines: the kept points of the scene were brought through a plain lens, so they say nothing here;
            e = norm(pf - pd)                              # a point before the lens through the film's camera and through the data's, both by the same plain lens, does
            cam.update(body='camera (a point before it, through a plain lens: the shot\'s lens bends lines)', moment=stats(e), points=1)
        if pd is not None:                                 # the lag the proof allows: how the data's camera moves the standing scene from the frame before to the frame after
            e0 = norm(pf - pd if bent else -ds[:, :2])
            cpath, ckn, cdata = camera_path(G, pd, frames, held=not bent)
            crel = dict(camera=(cpath, ckn))
            e, lag = allowed(pf - pd if bent else -ds[:, :2], None, frames, rel=crel)
            cam.update(moment=stats(e), lag=float(np.median(lag[lag != 0])) if (lag != 0).any() else 0.0, lag_frames=int((lag != 0).sum()))
            with np.errstate(invalid='ignore'):            # within the tolerance only at the end of the path: a lag of LATE or more is another moment
                at_end = np.isfinite(e0) & np.isfinite(e) & (e0 > tol) & (e <= tol) & (np.abs(lag) >= LATE - 1e-9)
            dc = np.asarray(pf - pd if bent else -ds[:, :2], np.float64)       # one lag for the camera's row too (single_lag())
            s_cam, fits, _at = single_lag(dc[:, None, :], lag_paths(dc, None, frames, rel=crel), -lag, e0, tol, LATE)
            with np.errstate(invalid='ignore'):
                other = np.isfinite(e0) & np.isfinite(e) & (e <= tol) & ~fits
            # Where the path is no data. Before a moment the data does not hold, and at the ends of a run of frames where the
            # passes hold no path (camera_path()), there is nothing to hold a lag against. A frame whose moment at the row's one
            # lag lies there, and that is not on the path at that lag, is not judged for the lag, and the row says so; it deviates
            # all the same where it lies further from the data's place at its own moment than a lag under LATE frames carries the
            # standing scene there.
            unj = ~cdata[:, 0 if s_cam < 0 else 1] & bool(s_cam) & np.isfinite(e0) & (e0 > tol) & ~fits
            reach = np.zeros(len(e0))
            if unj.any():
                reach = norm(at(lag_paths(dc, pd, frames)[0][0], np.full(len(dc), np.sign(s_cam) * LATE), 1.0)[:, 0])
                with np.errstate(invalid='ignore'):
                    unj &= e0 <= reach + tol
            at_end, other = at_end & ~unj, other & ~unj
            e = np.where(unj, np.nan, e)
            cam.update(lag_row=float(-s_cam), lag_other=int(other.sum()))
        else:
            e0, at_end, other, unj = e, np.zeros(len(e), bool), np.zeros(len(e), bool), np.zeros(len(e), bool)
        big = e > tol
        if at_end.any() and not big.any():
            cam.update(verdict='deviates', ok=False, n=float(np.nanmax(e0[at_end])), lag_limit=int(at_end.sum()),
                       why='at %d of %d frames the standing scene lies within %.2f px of where the data\'s camera puts it only at the end of the data\'s path, %.1f frames from the '
                           'frame\'s moment: the proof takes a lag of %.1f frames or more for another moment; at those frames\' own moment it lies up to %.2f px away (first: frame %d)' % (
                               int(at_end.sum()), int(np.isfinite(e).sum()), tol, LATE, LATE, float(np.nanmax(e0[at_end])), int(frames[np.argmax(at_end)])))
        elif big.any():
            cam.update(verdict='deviates', ok=False, n=float(np.nanmax(e)), why='%d of %d frames over %.2f px (first: frame %d)' % (int(big.sum()), int(np.isfinite(e).sum()), tol, int(frames[np.argmax(big)])))
        elif other.any():
            cam.update(verdict='deviates', ok=False, n=float(np.nanmax(e0[other])),
                       why='at %d of %d frames the standing scene lies within %.2f px of where the data\'s camera puts it only at another lag than the row\'s (%.2f frames %s: the lag at '
                           'which the most frames lie on the data\'s path): the proof allows one lag for the series, not one for each frame; at those frames\' own moment it lies up to '
                           '%.2f px away (first: frame %d)' % (int(other.sum()), int(np.isfinite(e).sum()), tol, abs(cam['lag_row']), 'late' if cam['lag_row'] > 0 else 'early',
                                                              float(np.nanmax(e0[other])), int(frames[np.argmax(other)])))
        elif mo.get('ok') is False:
            cam.update(verdict='deviates', ok=False, n=float(np.nanmax(e)), why='the standing scene lies within %.2f px of where the data\'s camera puts it (most %.3f px), but %s' % (tol, float(np.nanmax(e)), mo['why']))
        else:
            cam.update(verdict='faithful', ok=True, n=float(np.nanmax(e)), why='the standing scene lies where the data\'s camera puts it, most %.3f px; %s' % (float(np.nanmax(e)), mo.get('why') or ''))
        if unj.any():                                      # said in the row: never a silent pass
            cam.update(lag_unjudged=int(unj.sum()),
                       why=cam['why'] + '; frame %s not judged for the lag (%.2f frames %s): the passes hold no path of the data\'s camera %s that frame\'s moment. It lies %.2f px from the '
                                        'data\'s place at its own moment; a lag under %.1f frames carries the standing scene up to %.2f px there' % (
                                            ', '.join(str(int(x)) for x in frames[unj][:4]), abs(cam['lag_row']), 'late' if cam['lag_row'] > 0 else 'early',
                                            'before' if cam['lag_row'] > 0 else 'after', float(np.nanmax(e0[unj])), LATE, float(np.nanmax(reach[unj]))))
        op = (meta.get('data') or {}).get('optics') or {}
        if op.get('as_the_file') and op.get('held') and 'film_optics' in G:
            # The lens: a channel leads where the camera is and none what its lens does, so the things above were held against the
            # data through the lens as the file has it. What the file does to the lens is a difference from the data alone (which
            # holds it as the middle frame has it), said here: how far it moves a corner of the picture.
            L, held = G['film_optics'][:, k0].astype(np.float64), [float(v) for v in op['held']]
            rx, ry = meta['size']
            typ = (meta.get('camera') or {}).get('type')
            with np.errstate(invalid='ignore', divide='ignore'):
                zoom = L[:, 0] / held[0] - 1.0 if typ == 'PERSP' else held[3] / L[:, 3] - 1.0 if typ == 'ORTHO' else np.zeros(len(L))
            eo = np.abs(zoom) * 0.5 * float(np.hypot(rx, ry)) + np.hypot(L[:, 1] - held[1], L[:, 2] - held[2]) * max(rx, ry)
            if np.isfinite(eo).any():
                lo, hi = (float(np.nanmin(L[:, 0])), float(np.nanmax(L[:, 0]))) if typ != 'ORTHO' else (float(np.nanmin(L[:, 3])), float(np.nanmax(L[:, 3])))
                cam['optics'] = dict(lens=[lo, hi], held=held[0] if typ != 'ORTHO' else held[3], px=stats(eo))
                if float(np.nanmax(eo)) > tol:
                    if bc:
                        cam['beside'] = bc[:8]
                    cam.update(verdict='deviates', ok=False, n=max(float(cam.get('n') or 0.0), float(np.nanmax(eo))),
                               why='the file changes the lens beside the data (%.2f to %.2f%s; the data alone holds %.2f): no channel gives it, and by it alone a corner of the picture '
                                   'moves up to %.1f px (%d of %d frames over %.2f px). The things are held against the data through the lens as the file has it; where the camera is: %s' % (
                                       lo, hi, ' mm' if typ == 'PERSP' else '', cam['optics']['held'], float(np.nanmax(eo)), int((eo > tol).sum()), int(np.isfinite(eo).sum()), tol, cam.get('why') or '-'))
        if pano and cam.get('ok') is not None:
            cam.update(verdict='not told', ok=None, lens='bent',
                       why='the shot\'s lens bends lines: the file\'s camera and the data\'s were held against each other through a plain lens (most %.3f px of that lens), '
                           'and those are not px of the picture: %s' % (float(cam.get('n') or 0.0), cam.get('why') or ''))
        if author:
            # The contract leaves the camera to its author ("bound", or false): what the file does to it beside the data is said
            # and not held against the shot, and the camera is no named thing of such a shot (it neither earns nor owes).
            cam['allowed'] = allowed_by
            if cam.get('ok') is False:
                cam.update(verdict='the author\'s', ok=None, why='the contract leaves the camera to its author (%s), so this is said and not held against the shot: %s' % (allowed_by, cam.get('why') or ''))
        series['camera'] = dict(d_moment=ds[:, :2])
    elif has_data and led is False:
        mv = None
        lens_led = bool(((meta.get('data') or {}).get('optics') or {}).get('led'))
        if 'film_an_cam' in G:                             # does the file move it (its place, its turn, its lens)
            m = G['film_an_cam'][:, G['k0']]
            fin = np.isfinite(m).all(axis=1)
            mv = bool(fin.sum() > 1 and float(np.abs(m[fin] - m[fin][0]).max()) > 1e-7)
            if 'film_optics' in G and not lens_led:        # (a lens that a channel leads is moved by the data, in the file as in the data alone: no move of the file's own)
                o_ = G['film_optics'][:, G['k0']]
                fo = np.isfinite(o_).all(axis=1)
                mv = mv or bool(fo.sum() > 1 and float(np.abs(o_[fo] - o_[fo][0]).max()) > 1e-7)
        if mv and not author:
            # What the file moves beside the data is a deviation from the data alone, the camera like any thing, and it is said
            # here with what moves it. Whether it is allowed is the contract's question: one that leaves the camera to its
            # author says so ("bound", or false) and then nothing is held against the shot. This contract does not (true, the
            # default), and nothing in the data says where this camera should be: the shot has no verdict (`owes`), as the
            # proof's own camera row calls a steady move beside the data a report for a reader and not a pass.
            cam = dict(body='camera', verdict='moved beside the data', ok=BESIDE, n=None, moves=True, led=False, beside=bc[:8], **(dict(owes=True) if BESIDE is None else {}),
                       why='no channel leads the camera and the file moves it%s: not the data alone. The contract does not leave the camera to its author (data.no_noise is true; '
                           '"bound" or false would), so %s' % (
                               ' (%s)' % ', '.join('%s %s: %s' % (b.get('kind'), b.get('id'), ', '.join(b.get('paths') or []) or '%s curves' % b.get('curves')) for b in bc[:3]) if bc else '',
                               'the shot has no verdict by it' if BESIDE is None else 'this is held against the shot'))
        else:
            cam = dict(body='camera', verdict='the author\'s' if mv else 'not told', ok=None, n=None, moves=mv, led=False, **(dict(allowed=allowed_by, beside=bc[:8]) if mv else {}),
                       why='no channel leads the camera' + ('; the file moves it, which the contract leaves to the camera\'s author (%s)' % allowed_by if mv else
                                                            '; it stands still in the file' if mv is False else ''))
        if lens_led and 'film_optics' in G and 'data_optics' in G:
            # A channel leads the lens of a camera whose place no channel leads. The state "the data alone" has the lens the data
            # gives at every moment, and every thing above was held against the data through the lens of its own frame. Here the
            # lens itself, exact (no render): the file's against the data's at every frame, as px at the picture's corner.
            eo = lens_px(G['film_optics'][:, G['k0']], G['data_optics'][:, G['k0']], meta)
            if np.isfinite(eo).any():
                Lf = G['film_optics'][:, G['k0'], 3 if (meta.get('camera') or {}).get('type') == 'ORTHO' else 0].astype(np.float64)
                cam['optics'] = dict(led=True, lens=[float(np.nanmin(Lf)), float(np.nanmax(Lf))], px=stats(eo))
                if (eo > tol).any() and cam.get('ok') is not False:
                    cam.update(verdict='deviates', ok=False, n=float(np.nanmax(eo)), reach_lens=True,
                               why='a channel leads the lens, and in the file the lens is not the data\'s at %d of %d frames (up to %.2f px at the picture\'s corner; first: frame %d); %s' % (
                                   int((eo > tol).sum()), int(np.isfinite(eo).sum()), float(np.nanmax(eo)), int(frames[np.argmax(eo > tol)]), cam.get('why') or ''))
                else:
                    cam['why'] = (cam.get('why') or '') + '; a channel leads its lens: the file\'s is the data\'s at every frame (%.2f to %.2f%s, most %.3f px at the picture\'s corner)' % (
                        cam['optics']['lens'][0], cam['optics']['lens'][1], '' if (meta.get('camera') or {}).get('type') == 'ORTHO' else ' mm', float(np.nanmax(eo)))
    elif has_data and led:
        # The data leads the camera and nothing was kept to hold it by: not told, and owed (the camera is a named thing of the shot).
        cam = dict(body='camera', verdict='not told', ok=None, n=None, **(dict(allowed=allowed_by) if author else {}),
                   why='the data leads the camera, and no point of a standing scene was kept to hold it by (nothing in the picture stands still, or the passes were made without it)')
    if 'film_an_cam' in G:                                 # how the camera alone moves the standing scene in the picture (a point before the lens), for what the pictures show of it
        try:
            k0 = G['k0']
            mf = G['film_an_cam'][:, k0]
            first = next((m for m in mf if np.isfinite(m).all()), None)
            if first is not None:
                dep = np.nan_to_num(G['film_depth'][0]) if 'film_depth' in G else np.zeros(1)
                wgt = np.nan_to_num(G['film_n'][0]) if 'film_n' in G else np.zeros(1)
                okd = (dep > 0) & (wgt > 0)
                D = float(np.average(dep[okd], weights=wgt[okd])) if okd.any() else 5.0
                X = (first.reshape(4, 4) @ np.array([0.0, 0.0, -D, 1.0]))[:3]
                cp = through(mf, X, meta)
                if cp is not None and 'film_optics' in G and (meta.get('camera') or {}).get('type') == 'PERSP':
                    L = G['film_optics'][:, k0, 0]
                    L0 = float(L[np.isfinite(L)][0]) if np.isfinite(L).any() else None
                    if L0:                                 # the lens too: a point half-way to the corner moves with it
                        rx, ry = meta['size']
                        cp = cp + (np.nan_to_num(L / L0, nan=1.0) - 1.0)[:, None] * np.array([rx / 4.0, ry / 4.0])
                series['camera_px'] = cp
        except Exception:
            pass
    if cam and cam.get('verdict') == 'moved beside the data' and series.get('camera_px') is not None:
        cp = np.asarray(series['camera_px'], np.float64)   # how far the file's own move of the camera carries the picture
        fin = np.isfinite(cp).all(axis=1)
        if fin.sum() > 1:
            cam['n'] = float(np.max(np.ptp(cp[fin], axis=0)))
            cam['why'] = 'by it alone the picture moves over %.1f px in the shot: ' % cam['n'] + cam['why']
    return rows, cam, series


def lens_px(L, ref, meta):
    """How far a lens other than `ref` moves a corner of the picture (px), frame by frame. L, ref: (F, 4) or (4,): the lens
    (mm), its shift across and up, the width of a camera without perspective."""
    L, ref = np.asarray(L, np.float64), np.asarray(ref, np.float64)
    rx, ry = meta['size']
    typ = (meta.get('camera') or {}).get('type')
    with np.errstate(invalid='ignore', divide='ignore'):
        zoom = L[..., 0] / ref[..., 0] - 1.0 if typ == 'PERSP' else ref[..., 3] / L[..., 3] - 1.0 if typ == 'ORTHO' else np.zeros(L.shape[:-1])
    return np.abs(zoom) * 0.5 * float(np.hypot(rx, ry)) + np.hypot(L[..., 1] - ref[..., 1], L[..., 2] - ref[..., 2]) * max(rx, ry)


def selftest(G, tol=TOL):
    """The teeth of link A, shown on this very shot: on a few frames the passes were also made of the data read late
    (truthpass --teeth), later than the lag the proof allows: a deviation whose size is known without a render. Every
    body that this puts more than `tol` from the nearest allowed point of the data's path must come out as deviating,
    and no body that it leaves in place (within a tenth of `tol`). It tests the placing: the frames do not follow each
    other, so the motion from frame to frame is not part of it. None when no such frames were made."""
    if 'teeth_an' not in G:
        return None
    k0, F = G['k0'], len(G['frames'])
    sel = np.isfinite(G['teeth_an'][:, k0]).any(axis=(1, 2)) if G['teeth_an'].shape[2] else np.isfinite(G['teeth_cov']).any(axis=1)
    info = (G['meta'].get('data') or {}).get('teeth') or {}
    lates = sorted({(m.get('data') or {}).get('teeth', {}).get('late') for m in G.get('metas') or [] if (m.get('data') or {}).get('teeth')} - {None})
    out = dict(frames=[int(f) for f in G['frames'][sel]], late=lates or [info.get('late')])
    if not sel.any():
        return dict(out, ok=None, why='no frame of the self-test was made')
    T = {}
    for k, v in G.items():
        if k.startswith('film_') or k.startswith('teeth_'):
            continue
        T[k] = v[sel] if isinstance(v, np.ndarray) and k not in ('subs',) and len(v) == F and v.ndim >= 1 and k != 'k0' else v
    for k, v in G.items():
        if k.startswith('teeth_'):
            T['film_' + k[6:]] = v[sel]
    for k in ('data_corner', 'data_cov', 'data_ccx', 'data_ccy'):      # the data's path about each of these frames (the lag the proof allows), from the whole shot
        if k in G:
            m1, p1 = neighbours(G, k)
            T[k + '_m1'], T[k + '_p1'] = m1[sel], p1[sel]
    T['film_solo'] = G['film_solo'][sel] if 'film_solo' in G else np.full_like(T['film_cov'], np.nan)      # what hides a thing in the file's state hides it here
    rows, _cam, _series = link_a(T, tol, steps=False)       # these frames do not follow each other: the placing is what is tested
    moved, still = [], []
    for r in rows:
        if r.get('ok') is None:
            continue
        far = (r.get('corner') or {}).get('max')
        far = far if far is not None else (r.get('place') or {}).get('max')
        if far is None:
            continue
        if far > tol:
            moved.append((r, far))
        elif far < 0.1 * tol:
            still.append((r, far))
    caught = [r for r, _f in moved if r['verdict'] == 'deviates']
    wrong = [r for r, _f in still if r['verdict'] == 'deviates']
    out.update(moved=len(moved), caught=len(caught), still=len(still), still_called_deviating=len(wrong), most_px=max([f for _r, f in moved] or [0.0]),
               missed=[r['body'] for r, _f in moved if r['verdict'] != 'deviates'][:8], rows=[dict(body=r['body'], put_off_by=f, verdict=r['verdict'], n=r.get('n')) for r, f in moved + still])
    if not moved:
        out.update(ok=None, why='read %s frame(s) late, nothing lies more than %.2f px from the data\'s path within the %.1f frame the proof allows: the self-test has nothing to show%s' % (
            '/'.join(str(v) for v in out['late']), tol, LATE, ' (the data must be read later than the proof allows: make the passes again)' if all((v or 0) <= LATE for v in out['late']) else ''))
    elif len(caught) == len(moved) and not wrong:
        out.update(ok=True, why='the data read %s frame(s) late on %d frames (the proof allows %.1f) puts %d of the bodies up to %.1f px from the nearest allowed point of their paths: all %d come out as deviating, and none of the %d it leaves in place' % (
            '/'.join(str(v) for v in out['late']), int(sel.sum()), LATE, len(moved), out['most_px'], len(caught), len(still)))
    else:
        out.update(ok=False, why='the data read late puts %d bodies more than %.2f px from their places and %d of them come out as deviating (missed: %s); %d of the %d it leaves in place come out as deviating' % (
            len(moved), tol, len(caught), ', '.join(out['missed']) or 'none', len(wrong), len(still)))
    return out


def through(mats, X, meta):
    """A point of the world through camera matrices (frames, 16) and a plain lens: px (frames, 2). For a camera whose
    lens bends lines the plain lens is one of 90 degrees across the frame: the two cameras are then held against each
    other through the same lens, which is what counts (the px are that lens's, not the picture's)."""
    c = meta.get('camera') or {}
    rx, ry = meta['size']
    if c.get('type') != 'PERSP' or not c.get('lens') or not c.get('sensor_width'):
        fpx = max(rx, ry) / 2.0
    else:
        fpx = max(rx, ry) * c['lens'] / c['sensor_width'] if c.get('sensor_fit') != 'VERTICAL' else ry * c['lens'] / c['sensor_height']
    out = np.full((len(mats), 2), np.nan)
    for i, m in enumerate(mats):
        if not np.isfinite(m).all():
            continue
        q = np.linalg.inv(m.reshape(4, 4)) @ np.array([X[0], X[1], X[2], 1.0])
        if q[2] < 0:
            out[i] = (rx / 2 + fpx * q[0] / -q[2], ry / 2 - fpx * q[1] / -q[2])
    return out


def sum_a(rows, cam):
    allr = rows + ([cam] if cam else [])
    bad = [r for r in allr if r.get('ok') is False]
    good = [r for r in allr if r.get('ok') is True]
    if bad:
        w = max(bad, key=lambda r: r.get('n') or 0)
        return 'failed', '%d of %d deviate; most: %s by %s px' % (len(bad), len(allr), w['body'], '-' if w.get('n') is None else '%.2f' % w['n'])
    if good:
        return 'verified', '%d faithful (most %.3f px), %d not told' % (len(good), max(r.get('n') or 0 for r in good), len(allr) - len(good))
    return 'cannot be told', 'no body could be read'


# ---------------------------------------------------------------- link B
def tone(ref):
    """The plain picture as a display shows it, nearly (the standard curve); likeness below does not depend on gain."""
    return np.clip(np.asarray(ref, np.float32), 0.0, 1.0) ** (1.0 / 2.2)


def grow(mask, n=2):
    m = mask.copy()
    for _ in range(n):
        g = m.copy()
        g[1:] |= m[:-1]
        g[:-1] |= m[1:]
        g[:, 1:] |= m[:, :-1]
        g[:, :-1] |= m[:, 1:]
        m = g
    return m


def smooth(a):
    """The picture with every pixel the mean of the 3 x 3 around it (the edge repeated)."""
    p = np.pad(np.asarray(a, np.float32), 1, mode='edge')
    h, w = a.shape
    return sum(p[i:i + h, j:j + w] for i in range(3) for j in range(3)) / 9.0


def find(pic, ref, mask, search=B_SEARCH):
    """Where `pic` is most like `ref` under `mask`: (dx, dy, likeness there, likeness at no shift, on the rim). dx, dy: how
    far the content of pic lies from where ref has it (px, x right, y down). On the rim: the best place is the last one
    looked at, so no place was found. None when the outline has no contrast."""
    h, w = ref.shape
    ys, xs = np.nonzero(mask)
    if not len(ys):
        return None
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    S = int(search)
    T = ref[y0:y1, x0:x1].astype(np.float64)
    M = mask[y0:y1, x0:x1].astype(np.float64)
    n = M.sum()
    T = (T - (T * M).sum() / n) * M
    tt = (T * T).sum()
    if tt / n < 1e-5:
        return None
    pad = np.pad(pic.astype(np.float64), S, mode='edge')
    I = pad[y0:y1 + 2 * S, x0:x1 + 2 * S]
    win = np.lib.stride_tricks.sliding_window_view(I, T.shape)                  # (2S+1, 2S+1, h, w)
    num = np.einsum('uvhw,hw->uv', win, T)
    s1 = np.einsum('uvhw,hw->uv', win, M)
    s2 = np.einsum('uvhw,uvhw,hw->uv', win, win, M)
    den = np.sqrt(np.maximum(tt * (s2 - s1 * s1 / n), 1e-12))
    c = num / den
    iy, ix = np.unravel_index(int(np.argmax(c)), c.shape)

    def sub(v, i):
        if i <= 0 or i >= len(v) - 1:
            return 0.0
        p, q, s = v[i - 1], v[i], v[i + 1]
        d = p - 2 * q + s
        return 0.0 if abs(d) < 1e-12 else float(np.clip(0.5 * (p - s) / d, -0.5, 0.5))
    return ix - S + sub(c[iy, :], ix), iy - S + sub(c[:, ix], iy), float(c[iy, ix]), float(c[S, S]), float(ix in (0, 2 * S) or iy in (0, 2 * S))


_B = {}


def alike(a, b, mask):
    """The likeness of two pictures under a mask, nothing moved (nan without contrast)."""
    x, y = a[mask].astype(np.float64), b[mask].astype(np.float64)
    if len(x) < 8:
        return np.nan
    x, y = x - x.mean(), y - y.mean()
    den = np.sqrt((x * x).sum() * (y * y).sum())
    return float((x * y).sum() / den) if den > 1e-12 else np.nan


def moving(v, s_place, step, lagged=None, lag_at=None):
    """What the delivered pictures say of one body's motion, each reading with its band. v: its rows per picture
    (frame, px, dx, dy, likeness in the best place, in the state's place, rim, likeness with the plain pictures of
    frames -2 -1 +1 +2, the place from two halves of the outline, the likeness of the plain picture of its frame
    with those of the frame before and after); s_place: {frame: the state's place}; step: frames
    between pictures. Returns {"moves", "size", "moment", "ok", "why"}: ok True when every reading that is due lies
    inside the proof's limits with its band, False when one lies outside with its band, None when one cannot be told.

      size    the steps of where the pictures show it against the steps of the state (SAME, GAIN), known to three
              standard errors from what is left over; due where its middle moves (FLOOR px a frame)
      moment  which frame's state each picture shows: the likeness with the plain pictures of the frames before and
              after against its own (LATE); due where the state under its outline changes from frame to frame
    lagged: the pictures in which the thing is in its place only by the lag the proof allows (away from the state's
    place at the picture's own frame, on its path within the lag). There the likeness in the state's own place is
    measured where the thing is allowed not to be: such a picture alone is no evidence of another frame's state.
    (More than a tenth of the pictures at another moment fail as before.) Only the pictures at the ROW's one lag are
    given here (row_lag()): a picture that is on the state's path at a lag of its own is evidence like any other.
    lag_at: per picture, the moment the plain picture carried along the data's path was found at (frames after the
    picture's own; nan where no carried picture holds it: carry_over()): that picture shows the thing in its place and
    turned as the data has it at that moment, which is the moment it shows; the likeness under the outline of its own
    frame says nothing of it."""
    f, at0, peak, rim = v[:, 0].astype(int), v[:, 5], v[:, 4], v[:, 6]
    good = (peak >= B_ALIKE) & (rim == 0)
    out = dict(moves=False, ok=True, why=[])
    # the reading's own scatter, from the two halves
    hd = v[:, 11:13] - v[:, 13:15]
    hok = np.isfinite(hd).all(axis=1)
    noise = float(np.sqrt((hd[hok] ** 2).sum(axis=1).mean()) / 2.0) if hok.sum() >= 6 else None
    out['scatter'] = noise
    # the moment, picture by picture
    lm, lp = v[:, 8], v[:, 9]
    den = lm - 2 * at0 + lp
    near = np.where(np.isfinite(v[:, 7:11]), v[:, 7:11], -1.0)
    kb = np.array([-2, -1, 1, 2])[near.argmax(axis=1)]
    other = near.max(axis=1) >= at0 + B_GAIN               # another frame's state is clearly more like it
    curved = np.isfinite(den) & (den <= -B_GAIN) & (at0 >= B_ALIKE)
    if v.shape[1] >= 17:                                   # only where the state under the outline changes on both sides: a thing that starts or stops at this
        with np.errstate(invalid='ignore'):                # frame is as like the frame before (or after) as its own, and the curve would say half a frame
            curved &= (v[:, 15] < at0 - B_GAIN) & (v[:, 16] < at0 - B_GAIN)
    with np.errstate(invalid='ignore', divide='ignore'):
        lag = np.where(other, kb, np.where(curved, np.clip(0.5 * (lm - lp) / den, -1, 1), np.nan))
    if lag_at is not None:
        held = np.isfinite(np.asarray(lag_at, np.float64))
        lag, other = np.where(held, lag_at, lag), other & ~held
    told = np.isfinite(lag)
    mom = dict(told=int(told.sum()), pictures=int(len(v)))
    if told.sum() >= max(6, 0.1 * len(v)):
        off = told & (np.abs(lag) >= LATE)
        med = float(np.median(lag[told]))
        band = float(3 * 1.4826 * np.median(np.abs(lag[told] - med)) / np.sqrt(told.sum()))
        mom.update(lag=med, band=band, off=int(off.sum()))
        clear = told & other                              # pictures that are clearly more like the plain picture of another frame than of their own
        if lagged is not None:
            clear &= ~np.asarray(lagged, bool)
        mom['other'] = [int(x) for x in f[clear][:12]]
        if off.sum() > 0.1 * told.sum():
            mom.update(ok=False, why='%d of %d pictures show the state of another frame (%+.1f frames at the median of those; first: frame %d)' % (
                int(off.sum()), int(told.sum()), float(np.median(lag[off])), int(f[np.argmax(off)])))
        elif clear.sum() >= 2:
            mom.update(ok=False, why='%d of %d pictures are clearly more like the state of another frame than of their own (frames %s; %+d frames at the first)' % (
                int(clear.sum()), int(told.sum()), ', '.join(str(int(x)) for x in f[clear][:6]), int(kb[np.argmax(clear)])))
        elif clear.sum() == 1:
            mom.update(ok=None, why='the picture of frame %d is more like the state of frame %d than of its own; one picture is not enough to say, and the other %d show their own frame' % (
                int(f[np.argmax(clear)]), int(f[np.argmax(clear)] + kb[np.argmax(clear)]), int(told.sum()) - 1))
        elif abs(med) + band < LATE:
            mom.update(ok=True, why='each picture shows the state of its own frame (%+.2f +-%.2f frames over %d pictures)' % (med, band, int(told.sum())))
        else:
            mom.update(ok=None, why='which frame\'s state the pictures show is known only to %+.2f +-%.2f frames' % (med, band))
        out['moves'] = True
    else:
        mom.update(ok=None, due=False, why='the state under its outline hardly changes from frame to frame (%d of %d pictures could tell)' % (int(told.sum()), len(v)))
    out['moment'] = mom
    # the size of its motion: where the pictures show it against where the state has it
    S = np.array([s_place.get(int(x), (np.nan, np.nan)) for x in f], np.float64)
    D = np.where(good[:, None], S + v[:, 2:4], np.nan)
    x, y = np.diff(D, axis=0), np.diff(S, axis=0)
    ok = np.isfinite(x).all(axis=1) & np.isfinite(y).all(axis=1) & (np.diff(f) == step)
    size = dict(steps=int(ok.sum()))
    if ok.sum() >= 6:
        x, y = (x[ok] - x[ok].mean(axis=0)).ravel(), (y[ok] - y[ok].mean(axis=0)).ravel()
        yy = float((y * y).sum())
        rms = float(np.sqrt(yy / ok.sum())) / step
        size.update(rms_state=rms)
        reach = float(np.nanmax(np.nanmax(S, axis=0) - np.nanmin(S, axis=0))) if np.isfinite(S).any() else 0.0
        size.update(reach=reach)
        if rms >= FLOOR and reach < REACH:
            out['moves'] = True
            size.update(due=True, ok=None, why='its place ranges over %.2f px in the pictures read (it moves %.3f px a frame): under %.0f px the size of a motion is not read from pictures' % (reach, rms, REACH))
        elif rms >= FLOOR:
            gain = float((x * y).sum() / yy)
            left = x - gain * y
            band = float(3 * np.sqrt((left * left).sum() / max(1, len(y) - 1) / yy))
            agree = float(2 * (x * y).sum() / ((x * x).sum() + yy))
            cor = float((x * y).sum() / np.sqrt((x * x).sum() * yy)) if (x * x).sum() > 0 else 0.0
            size.update(size=gain, band=band, agreement=agree, corr=cor, due=True)
            out['moves'] = True
            if gain - band > GAIN[1] or gain + band < GAIN[0]:
                size.update(ok=False, why='its motion in the pictures is %.3f +-%.3f times the state\'s (%.3f px a frame)' % (gain, band, rms))
            elif GAIN[0] <= gain - band and gain + band <= GAIN[1] and agree >= SAME:      # a band inside GAIN is at most TELLS wide
                size.update(ok=True, why='its motion in the pictures is the state\'s: %.3f +-%.3f times the size, agreement %.3f' % (gain, band, agree))
            elif noise is not None and agree < SAME and float(np.sqrt((left * left).mean())) > 3 * np.sqrt(2.0) * noise and band <= TELLS:
                size.update(ok=False, why='its motion in the pictures is not the state\'s (agreement %.2f, size %.3f +-%.3f); what is left over, %.3f px a step, is more than three times the reading\'s own scatter (%.3f px)' % (
                    agree, gain, band, float(np.sqrt((left * left).mean())), np.sqrt(2.0) * noise))
            else:
                size.update(ok=None, why='the size of its motion in the pictures is known only to %.3f +-%.3f (agreement %.2f; it moves %.3f px a frame)' % (gain, band, agree, rms))
        else:
            size.update(due=False, ok=None, why='its middle is at rest in the state (%.3f px a frame)' % rms)
    else:
        size.update(due=False, ok=None, why='too few pictures that follow each other')
    out['size'] = size
    due = [d for d in (mom, size) if d.get('due', True) and 'ok' in d]
    if any(d['ok'] is False for d in due):
        out['ok'] = False
    elif any(d['ok'] is None for d in due):
        out['ok'] = None
    out['why'] = '; '.join(d['why'] for d in (size, mom) if d.get('why') and (d.get('due', True) or not due))
    return out


def allowed(d, place, frames, use=None, rel=None):
    """The lag the proof allows, for a place read in a picture. d: (n, 2) how far the thing was found from where the
    state has it at the picture's frame; place: (F, 2) where the state has it at every frame of `frames`; use: the
    frames of the n pictures (default: all of `frames`). Returns (how far it lies from the nearest point of the
    state's path within LATE frames of the picture's own (n,), the lag found in frames, + late (n,); 0 where
    allowing it changes nothing)). rel: the paths a body's own box found for it (body_series `rel`: how the thing
    moves in the picture when the data is read before and after the frame's moment, through the frame's own camera
    and through the neighbours'): a picture may show the thing late before a camera that is not, or the whole state
    late; the nearer counts."""
    d = np.asarray(d, np.float64).reshape(-1, 2)
    e = norm(d)
    if (place is None and not rel) or not len(d):
        return e, np.zeros(len(d))
    paths = lag_paths(d, place, frames, use, rel)
    near, s = np.full(len(d), np.nan), np.zeros(len(d))
    for path, h in paths:
        n_, s_ = nearest(d[:, None, :], path, LATE, h)
        take = np.isfinite(n_) & ~(n_ >= near)
        near, s = np.where(take, n_, near), np.where(take, s_, s)
    with np.errstate(invalid='ignore'):
        better = np.isfinite(near) & (near < e - 1e-6)
    return np.where(better, near, e), np.where(better, -s, 0.0)


def beyond(frames, s):
    """The frames whose moment `s` frames after their own lies beyond the frames a path is known from: the first frame
    of a run of frames for a moment before it (s < 0: a late film), the last for one after it. lag_paths() goes on
    there with a parabola through the three nearest frames, which is no data."""
    f = np.asarray(frames)
    if not s:
        return np.zeros(len(f), bool)
    return ~np.isin(f - 1, f) if s < 0 else ~np.isin(f + 1, f)


def camera_path(G, pd, frames, held=True):
    """The path the camera's row of link A is held against: how the data's camera moves the standing scene in the
    picture around each frame's moment, from its place at that moment. Returns (path (F, P, 1, 2), the moments of its
    points (F, P): frames after the frame's own, ascending, nan after the last; data (F, 2) bool: whether the path
    is the data's own before and after the frame's moment).
    Where the passes hold it (`data_path_set`, at the moments `data_path_s`; held: asked for): where the data's
    camera of each of those moments puts the kept points of the standing scene, less where the data's camera of the
    frame's own moment puts them; a frame is on that path at a moment when the scene through the camera of that
    moment is the film's. Elsewhere: one point before the lens (pd: (F, 2), through the data's camera frame by frame)
    on the parabola through the frame before, the frame and the frame after, at 17 moments up to LATE frames each
    way; that is the data's own only between frames that follow each other (beyond(): at the ends of a run the
    parabola goes on through the three nearest frames, which is no data)."""
    F = len(frames)
    s = np.linspace(-LATE, LATE, 17)
    par = lag_paths(np.zeros((F, 2)), pd, frames)[0][0]
    with np.errstate(invalid='ignore'):
        pts = at(par, np.tile(s, (F, 1)), 1.0)[:, :, 0]
    kn = np.tile(s, (F, 1))
    data = np.stack([~beyond(frames, -1.0), ~beyond(frames, 1.0)], axis=1)
    if held and all(k in G for k in ('data_path_set', 'data_path_s', 'data_set')):
        k2 = np.asarray(G['data_path_s'], np.float64)
        st = np.asarray(G['data_path_set'], np.float64)[:, :, :2] - np.asarray(G['data_set'], np.float64)[:, None, :2]
        ok = np.isfinite(k2) & np.isfinite(st).all(axis=-1)
        has = ok.any(axis=1)
        if has.any():
            k2 = np.concatenate([np.where(ok, k2, np.nan), np.zeros((F, 1))], axis=1)
            st = np.concatenate([np.where(ok[:, :, None], st, np.nan), np.zeros((F, 1, 2))], axis=1)
            order = np.argsort(np.where(np.isfinite(k2), k2, np.inf), axis=1)
            k2, st = np.take_along_axis(k2, order, axis=1), np.take_along_axis(st, order[:, :, None], axis=1)
            P = max(kn.shape[1], k2.shape[1])
            wide = lambda a: np.concatenate([a, np.full((F, P - a.shape[1]) + a.shape[2:], np.nan)], axis=1)
            kn, pts, k2, st = wide(kn), wide(pts), wide(k2), wide(st)
            kn, pts = np.where(has[:, None], k2, kn), np.where(has[:, None, None], st, pts)
            with np.errstate(invalid='ignore'):
                data = np.where(has[:, None], np.stack([(k2 < 0).any(axis=1), (k2 > 0).any(axis=1)], axis=1), data)
    return pts[:, :, None, :], kn, data


def lag_paths(d, place, frames, use=None, rel=None):
    """The paths allowed() holds a place against, for the n places d read in pictures: [(path (n, P, 1, 2): how the
    state moves the thing in the picture around each picture's moment, from its place at that moment; the moments of
    its points: one step h, or (n, P))]. place, frames, use, rel: as allowed() takes them."""
    d = np.asarray(d, np.float64).reshape(-1, 2)
    if (place is None and not rel) or not len(d):
        return []
    at_f = {int(f): i for i, f in enumerate(frames)}
    idx = np.array([at_f.get(int(f), -1) for f in (frames if use is None else use)], int)
    ok = idx >= 0
    paths = []
    if place is not None:
        place = np.asarray(place, np.float64)
        m1, p1 = neighbours(dict(frames=np.asarray(frames), x=place), 'x')
        path = np.full((len(d), 3, 1, 2), np.nan)
        path[:, 1, 0] = 0.0
        path[ok, 0, 0], path[ok, 2, 0] = (m1 - place)[idx[ok]], (p1 - place)[idx[ok]]
        paths.append((path, 1.0))
    for r, h in (rel or {}).values():
        r = np.asarray(r, np.float64)
        path = np.full((len(d),) + r.shape[1:], np.nan)
        if isinstance(h, np.ndarray):                      # at the data's own samples: the points' moments go with them
            hh = np.full((len(d), h.shape[1]), np.nan)
            hh[ok] = h[idx[ok]]
        else:
            path[:, 1, 0], hh = 0.0, h
        path[ok] = r[idx[ok]]
        paths.append((path, hh))
    return paths


def row_lag(d, lag, place, frames, use=None, rel=None):
    """One lag for a row of the picture link (single_lag()). d: (n, 2) where each picture shows the thing, from the
    state's place at the picture's own frame; lag: the lag allowed() (and carry_over()) found picture by picture
    (+ late); place, frames, use, rel: as allowed() takes them. Returns (the row's lag, + late: the one lag at which
    the most pictures lie within B_TOL of one path of the state; fit (n,): the pictures on that path at that lag; how
    far each picture lies from that path at that lag (n,); how far the state's place at the picture's own frame lies
    from its place at the row's lag (n,), on the nearest of its paths). The proof allows the series one lag, not each
    picture its own: a picture that lies on the state's path only at another lag than the row's is held, like any
    other, by how far it lies at the row's."""
    d = np.asarray(d, np.float64).reshape(-1, 2)
    paths = lag_paths(d, place, frames, use, rel)
    s_row, fit, e_row = single_lag(d[:, None, :], paths, -np.asarray(lag, np.float64), norm(d), B_TOL, LATE)
    r0 = np.zeros(len(d))
    if s_row:
        with np.errstate(invalid='ignore'):
            r0 = np.nan_to_num(np.nanmin(np.stack([np.nan_to_num(at_lag(np.zeros((len(d), 1, 2)), path, s_row, h), nan=np.inf) for path, h in paths]), axis=0), posinf=0.0)
    return float(-s_row), fit, e_row, r0


def tells(late, ref, mask, search, rel, fi):
    """The reading tested on itself, for one thing in one picture. late: (how late, frames; the plain pictures of the
    state that much late: the whole state, the camera too) or None; ref: the plain picture of the state on time; mask,
    search: as the first look reads a delivered picture; rel: the state's paths of the thing from its place on time
    (`whole`: through the camera of each moment; `own` where the passes keep no other); fi: the frame's place in them.
    The late picture of the first step that moves the thing more than B_TOL is read like a delivered picture. The
    picture TELLS the thing's place along its path when that reading lies nearer the late place than the place on
    time. Returns (1.0: tells, 0.0: does not, nan: not tested, where no step moves it more than B_TOL or the path is
    not kept; that step, frames; how far it moves the thing, px)."""
    path = (rel or {}).get('whole') or (rel or {}).get('own')
    if late is None or path is None or fi is None:
        return np.nan, np.nan, np.nan
    lates, pics = late
    pp, h = path
    for k in np.argsort(lates):
        with np.errstate(invalid='ignore'):
            want = at(np.asarray(pp, np.float64)[fi][None], np.array([[-float(lates[k])]]), h[fi][None] if isinstance(h, np.ndarray) else h)[0, 0, 0]
        if not np.isfinite(want).all() or np.hypot(want[0], want[1]) <= B_TOL:
            continue
        r = find(tone(pics[k]), ref, mask, search)
        if r is None:
            return 0.0, float(lates[k]), float(np.hypot(want[0], want[1]))
        return float(np.hypot(r[0] - want[0], r[1] - want[1]) < np.hypot(r[0], r[1])), float(lates[k]), float(np.hypot(want[0], want[1]))
    return np.nan, np.nan, np.nan


def every(peak, at0, rim, e_row):
    """The pictures that earn a row its pass: found (B_ALIKE, not at the rim of the search), by the first look, within
    B_TOL of the state's path at the row's ONE lag (e_row, of row_lag()). Returns (sound (n,); the others by what they
    are, each (n,): not found; found only by a second look; found further away while the state's own place is as alike
    as the best one (no place stands out: such a picture does not tell the place to B_TOL); found further away)."""
    peak, at0, rim = np.asarray(peak, np.float64), np.asarray(at0, np.float64), np.asarray(rim)
    found = (peak >= B_ALIKE) & (rim != 1)
    flat = (at0 >= B_ALIKE) & (peak - at0 < B_GAIN)
    with np.errstate(invalid='ignore'):
        near = np.asarray(e_row, np.float64) <= B_TOL
    sound = found & (rim != 2) & near
    second = found & (rim == 2)
    return sound, ~found, second, found & ~second & ~near & flat, found & ~second & ~near & ~flat


def every_why(kinds, e_row):
    """What the pictures that earn no pass are, in words (every())."""
    nf, second, flat, far = kinds
    return ' and '.join(x for x in (
        '%d not found under its outline' % int(nf.sum()) if nf.any() else '',
        '%d found only by a second look, on smoothed pictures' % int(second.sum()) if second.any() else '',
        '%d found up to %.2f px from it' % (int(far.sum()), float(np.nanmax(np.asarray(e_row, np.float64)[far]))) if far.any() else '',
        '%d as alike in the state\'s own place as in the best one (no place stands out: they do not tell the place to %.1f px)' % (int(flat.sum()), B_TOL) if flat.any() else '') if x)


def off_row(peak, at0, rim, e_own, e_row, r0):
    """The pictures that show a thing on the state's path only at a lag of their own: found, within B_TOL of the path by
    the picture's own lag (e_own, of allowed()), and not within B_TOL of it at the row's one lag (e_row, r0: of
    row_lag()). A picture in which the state's own place is as alike as any (no place stands out) says nothing where
    that place is the row's too (r0 within B_TOL); where the row's lag puts the thing elsewhere, the likeness in the
    place of the picture's own frame does not show it there."""
    peak, at0 = np.asarray(peak, np.float64), np.asarray(at0, np.float64)
    found = (peak >= B_ALIKE) & (np.asarray(rim) != 1)
    flat = (at0 >= B_ALIKE) & (peak - at0 < B_GAIN)
    with np.errstate(invalid='ignore'):
        return found & (np.asarray(e_own) <= B_TOL) & (np.asarray(e_row) > B_TOL) & ~(flat & (np.asarray(r0) <= B_TOL))


def carry(ref, mask, c0, L, t):
    """A plain picture and an outline carried as a flat patch: what lies at c0 + u goes to c0 + t + L u (x right, y down,
    in pixels from the picture's top left corner; the middle of pixel [i, j] is at (j + 0.5, i + 0.5)). Returns the
    carried picture (the values under the carried outline; 0 elsewhere) and the carried outline."""
    h, w = ref.shape
    ys, xs = np.nonzero(mask)
    out, om = np.zeros(ref.shape, np.float32), np.zeros(ref.shape, bool)
    if not len(ys):
        return out, om
    L = np.asarray(L, np.float64)
    c0, t = np.asarray(c0, np.float64), np.asarray(t, np.float64)
    box = np.array([[xs.min(), ys.min()], [xs.max() + 1, ys.min()], [xs.min(), ys.max() + 1], [xs.max() + 1, ys.max() + 1]], np.float64)
    to = (box - c0) @ L.T + c0 + t
    x0, x1 = int(max(np.floor(to[:, 0].min()) - 1, 0)), int(min(np.ceil(to[:, 0].max()) + 1, w))
    y0, y1 = int(max(np.floor(to[:, 1].min()) - 1, 0)), int(min(np.ceil(to[:, 1].max()) + 1, h))
    if x1 <= x0 or y1 <= y0:
        return out, om
    X, Y = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
    src = (np.stack([X, Y], axis=-1) - c0 - t) @ np.linalg.inv(L).T + c0 - 0.5          # where each pixel of the carried picture comes from (array places)
    sx, sy = src[..., 0], src[..., 1]
    ix, iy = np.floor(sx).astype(int), np.floor(sy).astype(int)
    inside = (ix >= 0) & (iy >= 0) & (ix < w - 1) & (iy < h - 1)
    ix, iy = np.clip(ix, 0, w - 2), np.clip(iy, 0, h - 2)
    fx, fy = sx - ix, sy - iy
    r = ref.astype(np.float64)
    val = (r[iy, ix] * (1 - fx) + r[iy, ix + 1] * fx) * (1 - fy) + (r[iy + 1, ix] * (1 - fx) + r[iy + 1, ix + 1] * fx) * fy
    near = mask[np.clip(np.rint(sy).astype(int), 0, h - 1), np.clip(np.rint(sx).astype(int), 0, w - 1)] & inside
    out[y0:y1, x0:x1] = np.where(near, val, 0.0)
    om[y0:y1, x0:x1] = near
    return out, om


def flat_patch(box0, box):
    """How a box moves in the picture, as a flat patch would: its middle at first (2,), the move of its middle t (2,), the
    turn and size L (2, 2) that takes its corners about the middle at first (box0: (C, 2)) nearest to those after (box),
    and how far the corners after lie from that at most (px): a box that turns another side to the camera is no flat patch."""
    a, b = np.asarray(box0, np.float64), np.asarray(box, np.float64)
    ok = np.isfinite(a).all(axis=1) & np.isfinite(b).all(axis=1)
    if ok.sum() < 3:
        return None
    a, b = a[ok], b[ok]
    ca, cb = a.mean(axis=0), b.mean(axis=0)
    X, Y = a - ca, b - cb
    if np.linalg.matrix_rank(X) < 2:
        return None
    M = np.linalg.lstsq(X, Y, rcond=None)[0]               # X @ M = Y: M is the transpose of L
    if abs(np.linalg.det(M)) < 1e-6:
        return None
    return ca, cb - ca, M.T, float(norm(Y - X @ M).max())


def carried(pic, ref, mask, d, box0, paths, search=3, rounds=4):
    """The place of a thing read once more, for a picture that the first reading puts off the state's path: the plain
    picture under the thing's outline is carried along the data's path as a flat patch (its box's place, its turn in the
    picture and its size at that moment) and the delivered picture held against that. A thing that turns within the lag the
    proof allows is not a moved copy of itself; a moved copy finds it a little off its path. d: (2,) where the first
    reading found it; box0: (C, 2) the corners of its boxes at the frame's own moment; paths: {name: ((P, C, 2) the corners
    along the path, (P,) their moments or the one step h of three points)}.
    Returns None where there is nothing to carry (no path, or the nearest moment is the frame's own, or the path's end:
    the proof takes a lag of LATE or more for another moment), else (how far the picture lies from the carried one (px),
    the lag (frames, + late), the likeness, 1, where the picture shows the thing from the state's own place (dx, dy)),
    or (nan, the lag, nan, 2, nan, nan) where the box's motion to that moment is no flat patch's to within B_TOL (it
    turns another side to the camera): then this picture tells no place."""
    d = np.asarray(d, np.float64).reshape(2)
    best = None
    for pts, h in (paths or {}).values():
        pts = np.asarray(pts, np.float64)
        kn = np.asarray(h, np.float64)[None] if isinstance(h, np.ndarray) else float(h)      # the moments of the path's points, or the one step of its three
        with np.errstate(invalid='ignore'), __import__('warnings').catch_warnings():
            __import__('warnings').simplefilter('ignore')
            rel = (np.nanmean(pts, axis=1) - np.nanmean(box0, axis=0))[None, :, None, :]
        n_, s_ = nearest(d[None, None, :], rel, LATE, kn)
        if np.isfinite(n_[0]) and (best is None or n_[0] < best[0]):
            best = (float(n_[0]), float(s_[0]), pts, kn, rel)
    if best is None or abs(best[1]) < 1e-6:
        return None
    _n, sk, pts, kn, rel = best
    out = None
    for _k in range(rounds):
        if abs(sk) >= LATE - 1e-9:
            return None
        fp = flat_patch(box0, at(pts[None], np.array([sk]), kn)[0])
        if fp is None:
            return None
        c0, t, L, fit = fp
        if fit > B_TOL:
            return (np.nan, -sk, np.nan, 2.0, np.nan, np.nan)
        rw, mw = carry(ref, mask, c0, L, t)
        r2 = find(pic, rw, mw, search)
        if r2 is None or r2[4]:
            return None
        out = (float(np.hypot(r2[0], r2[1])), -sk, float(r2[2]), 1.0, float(t[0] + r2[0]), float(t[1] + r2[1]))
        n_, s_ = nearest((t + np.array(r2[:2]))[None, None, :], rel, LATE, kn)      # where on the path the picture lies by this reading
        if not np.isfinite(n_[0]) or abs(float(s_[0]) - sk) < 0.01:
            break
        sk = float(s_[0])
    return out


def carry_over(v, e, lag):
    """What the carried readings (carried(); the last six columns of a body's rows) change in what the first reading and
    allowed() said: a picture off the path (e > B_TOL), or one in which the moved copy does not find the thing (likeness
    under B_ALIKE), is on the path where the plain picture carried to a moment within the lag is found (B_ALIKE) within
    B_TOL of the delivered one and is at least as like it as the moved copy was (a thing that did not turn as the data
    turns it is less like the carried picture, and stays as it was read). Returns (the rows, with the carried picture's
    likeness and the place it shows the thing in where it counts; e; lag; turned: the pictures off the path in which
    the box's motion to the moment found is no flat patch's, which tell no place; held: the pictures the carried
    picture holds on the path, whose moment is the lag it found)."""
    v = np.array(v, np.float64)
    e, lag = np.array(e, np.float64), np.array(lag, np.float64)
    if v.ndim != 2 or v.shape[1] < 23 or not len(v):
        return v, e, lag, np.zeros(len(e), bool), np.zeros(len(e), bool)
    c = v[:, 17:23]
    with np.errstate(invalid='ignore'):
        off = (e > B_TOL) | (v[:, 4] < B_ALIKE)
        ok = off & (c[:, 3] == 1) & (c[:, 0] <= B_TOL) & (c[:, 2] >= B_ALIKE) & (c[:, 2] >= v[:, 4])
        turned = off & (c[:, 3] == 2)
    v[:, 4] = np.where(ok, c[:, 2], v[:, 4])
    v[:, 2:4] = np.where(ok[:, None], c[:, 4:6], v[:, 2:4])
    return v, np.where(ok, c[:, 0], e), np.where(ok, c[:, 1], lag), turned, ok


def same_things(meta, bods=None):
    """The bodies that are one and the same thing in the file whatever their pose: {body: [the others]}. The passes keep
    for every object under a thing the data moves three digests (`look`): its shape, its surface, and the kinds of the
    channels that lead its thing. Two bodies whose objects have the same digests and share no object are the same
    thing: bound to each other's data they give the same pictures. Passes without that record say nothing here."""
    look = (meta.get('data') or {}).get('look') or {}
    sig = {}
    for g, mem in (bodies_of(meta) if bods is None else bods):
        if mem and all(n in look for n in mem):
            sig[g] = (sorted(tuple(look[n]) for n in mem), set(mem))
    out = {}
    for g, (s, m) in sig.items():
        for h, (s2, m2) in sig.items():
            if h != g and s == s2 and not (m & m2):
                out.setdefault(g, []).append(h)
    return out


def one_of(rows, same):
    """Things that are the same thing in the file (same_things()), read as a class. Bound to each other's data they give
    the same film, picture for picture (measured on rendered films: the two differ by what two renders of one film
    differ by), so no picture tells which of them it shows, and it makes no difference to the film. Where every one of
    a class has one of the class shown at its data's place (its own row passed: found there, its motion inside the
    limits), the rows pass and say that. Where the row of one of them failed or could not be told, one of the class is
    not shown where the data has one: then which of them is shown where is a question, and no picture answers it; the
    rows of the others that would pass are not told. A failed row stays failed. rows: the body rows of link B, changed
    in place; same: {body: [the others of its class]}."""
    by = {r['body']: r for r in rows}
    was = {g: r.get('ok') for g, r in by.items()}
    for g, r in by.items():
        mates = [h for h in (same or {}).get(g) or [] if h in by]
        if not mates or was[g] is not True:
            continue
        out = [h for h in mates if was[h] is not True]
        r['twin'] = dict(body=mates[0], same='the file', others=len(mates), not_shown=out[:8])
        of = ', '.join(sorted([g] + mates)[:8]) + (' and %d more' % (len(mates) - 7) if len(mates) > 7 else '')
        if not out:
            r['why'] = ('one of {%s}: shown in its place; not told from %s (the same thing in the file: the same shape, the same surface, led by channels of the same kind), '
                        'and every one of them has one shown at its data\'s place: the film is the same either way; %s' % (of, mates[0], r.get('why') or ''))
        else:
            r.update(verdict='shown in its place, not told from %s' % mates[0], ok=None,
                     why='one of {%s}, which are the same thing in the file: one of them is shown at this one\'s place, but %s %s not shown at %s (%s): '
                         'which of them is shown where is not told by any picture; %s' % (
                             of, ', '.join(out[:3]) + (' and %d more' % (len(out) - 3) if len(out) > 3 else ''), 'is' if len(out) == 1 else 'are',
                             'its data\'s place' if len(out) == 1 else 'their data\'s places', '; '.join('%s: %s' % (h, by[h].get('verdict')) for h in out[:3]), r.get('why') or ''))
    return rows


def same_surface(meta, bods=None):
    """The bodies no tone tells from one another: {body: [the others]} whose surface in the file is, on one object at
    least, this body's own (the passes' `look`: per object its shape, its surface, how the data leads it), and those of
    which the passes keep no such record. Under the outlines of two such bodies the plain tones differ by the light of
    their two places only: bound to each other's data each would show the tone of the place, not its own."""
    look = (meta.get('data') or {}).get('look') or {}
    sig = {g: {look[n][1] for n in mem} if mem and all(n in look for n in mem) else None for g, mem in (bodies_of(meta) if bods is None else bods)}
    return {g: [h for h, s2 in sig.items() if h != g and (s is None or s2 is None or bool(s & s2))] for g, s in sig.items()}


def alikes(row, others, same=None, skin=None):
    """A body that another body looks like to this reading. others: {other body: [(likeness, nearer) per picture]}
    (look_alikes()). The reading takes a thing for found where the delivered picture under its outline is B_ALIKE like
    the plain one. Where the plain picture with another body put in its place is that like it under the same outline,
    pictures in which the two are bound to each other's data would read the same, unless their tones tell them apart:
    in nine of ten pictures the tone under the outline is nearer to what the state's own body gives than to what the
    other would give (nearer; both through the picture's own grade). Else a row that would pass is not told (its place
    is shown, which of the two is shown is not). A row that failed stays failed.
    The likeness that counts is the LARGEST over the pictures asked. Each of them shows the other body in its own pose;
    bound to this body's data it takes this body's pose, which the sample need not show. One picture in which it reads
    as this one shows that the reading can take the one for the other (measured on rendered films: balls of one make
    and two sizes, each rolling its own way, read 0.47 as the usual likeness and 0.88 as the largest; in the film that
    binds them to each other's data the one reads as the other in 96 of 96 pictures, likeness 0.89).
    same: the bodies that are the same thing as this one in the file (same_things()): those are not asked here. The
    film is the same whichever of them stands where, and they are read as a class (one_of()).
    skin: the others no tone tells from this one (same_surface()): what the tones say of those does not count."""
    others = {g2: c for g2, c in (others or {}).items() if g2 not in (same or [])}
    worst = None
    for g2, c in (others or {}).items():
        c = [x if isinstance(x, (tuple, list)) else (x, None) for x in c]
        if not c:
            continue
        like = float(np.max([x[0] for x in c]))
        said = [x[1] for x in c if x[1] is not None] if g2 not in (skin or []) else []
        apart = float(np.mean(said)) if len(said) >= 3 else None
        told = like < B_ALIKE or (apart is not None and apart >= 0.9)
        cand = (not told, like, g2, len(c), apart, float(np.median([x[0] for x in c])))
        if worst is None or cand[:2] > worst[:2]:
            worst = cand
    if worst is None:
        return row
    row['twin'] = dict(body=worst[2], alike=worst[1], pictures=worst[3], apart=worst[4], usual=worst[5])
    if worst[0] and row.get('ok') is True:
        row.update(verdict='shown in its place, not told from %s' % worst[2], ok=None,
                   why='%s looks the same to this reading (the plain picture with %s put under its outline: likeness %.2f in the most alike of %d pictures, %.2f in the usual one, '
                       'and %.2f counts as found; %s): which of the two the pictures show here is not told; %s' % (
                           worst[2], worst[2], worst[1], worst[3], worst[5], B_ALIKE,
                           'the two have the same surface in the file, so no tone tells them apart' if worst[2] in (skin or []) else
                           'the tone under the outline is nearer its own than the other\'s in %s of them, and nine of ten are needed' % (
                               'none that could say' if worst[4] is None else '%.0f %%' % (100 * worst[4])), row.get('why') or ''))
    return row


def by_lag(d, e):
    """The pictures in which a thing is in its place only by the lag the proof allows: found more than B_TOL from the
    state's place at the picture's own frame (d), and within B_TOL of its path within the lag (e, of allowed())."""
    with np.errstate(invalid='ignore'):
        return (norm(np.asarray(d, np.float64).reshape(-1, 2)) > B_TOL) & (np.asarray(e, np.float64) <= B_TOL)


def placed(d, peak, at0, rim, e=None):
    """Of the places found for one thing over the pictures: how far (px), found (alike, and a place of its own: not the
    last one looked at), there (found within B_TOL, or the state's own place is as alike as any), away (found elsewhere,
    and clearly more alike there than in the state's own place). e: how far, where it was made with the lag the proof
    allows (allowed()); else the distance from the state's place at the picture's own frame. rim: 1, the best place is
    the last one looked at (not found); 2, the reading is of the second look (smoothed or small pictures): found, and
    away where it is away, but never "there": a second look takes an alarm away, it earns no pass."""
    e = norm(d) if e is None else e
    rim = np.asarray(rim)
    found = (peak >= B_ALIKE) & (rim != 1)
    flat = (at0 >= B_ALIKE) & (peak - at0 < B_GAIN)
    there = ((found & (e <= B_TOL)) | flat) & (rim != 2)
    away = found & (e > B_TOL) & ~flat
    return e, found, there, away


def grade(pic, ref, still):
    """How the delivered picture shows the tones of the plain one, read off the standing scene: the median delivered
    tone for each of 32 steps of the plain tone that 50 pixels or more have. (steps, tones), or None with fewer than
    two such steps. Between the steps a line; beyond them nothing is said (graded())."""
    x, y = ref[still].ravel()[::3].astype(np.float64), pic[still].ravel()[::3].astype(np.float64)
    if len(x) < 100:
        return None
    k = np.clip((x * 32).astype(int), 0, 31)
    n = np.bincount(k, minlength=32)
    at = [i for i in range(32) if n[i] >= 50]
    if len(at) < 2:
        return None
    order = np.argsort(k, kind='stable')
    cuts = np.cumsum(n)
    return (np.array([np.median(x[order[cuts[i] - n[i]:cuts[i]]]) for i in at]), np.array([np.median(y[order[cuts[i] - n[i]:cuts[i]]]) for i in at]))


def clear(peak, there):
    """How far a picture's reading must lie from the row's usual one to speak against the thing. The likeness over the
    pictures that show the thing in its place has a scatter of its own (noise in the delivered pictures, most on what
    moves fast): (the usual likeness, the bar), the bar SURE such scatters and B_GAIN at least. With fewer than eight
    pictures showing it in its place there is no usual reading: (None, B_GAIN)."""
    p = np.asarray(peak, np.float64)[np.asarray(there, bool)]
    if len(p) < 8:
        return None, B_GAIN
    usual = float(np.median(p))
    return usual, max(B_GAIN, SURE * 1.4826 * float(np.median(np.abs(p - usual))))


def graded(g, tones):
    """The mean delivered tone the grade gives for these plain tones; None where a tenth of them or more lie beyond what
    the standing scene shows."""
    t = np.asarray(tones, np.float64)
    if g is None or not len(t) or np.mean((t < g[0][0]) | (t > g[0][-1])) >= 0.1:
        return None
    return float(np.mean(np.interp(t, g[0], g[1])))


def settled(r):
    """A reading of find() that needs no second look: found, in the state's own place (within B_TOL) or with no place
    standing out (the state's own place as alike as any, to B_GAIN)."""
    return bool(r[2] >= B_ALIKE and not r[4] and (np.hypot(r[0], r[1]) <= B_TOL or (r[3] >= B_ALIKE and r[2] - r[3] < B_GAIN)))


def better(r, r2):
    """Whether the second look r2 (smoothed or small pictures) is taken for the first, r: it finds the thing, and the
    first did not, or the second is the more alike."""
    return bool(r2 is not None and r2[2] >= B_ALIKE and not r2[4] and (r[2] < B_ALIKE or r[4] or r2[2] > r[2]))


def sure(v):
    """The pictures in which the reading itself confirms the place it found for a body: each half of the outline's pixels,
    alone, finds the thing within B_TOL of where the other half finds it, and, where that is not the state's own place,
    each half alone is B_GAIN more alike there than in the state's own place (the rows of _b_one(): the halves are
    kept only then). Where the halves do not say so (noise in the picture, or a thing that is as alike all along a line
    as in one place) the place is not known well enough to be called another place: such a picture says neither
    "there" nor "away"."""
    h = np.asarray(v, np.float64)[:, 11:15]
    with np.errstate(invalid='ignore'):
        return np.isfinite(h).all(axis=1) & (norm(h[:, 0:2] - h[:, 2:4]) <= B_TOL)


def look_alikes(ref, idx, ids, nobj, pic=None, gr=None):
    """Which bodies this reading could take for one another in a plain picture: for every body the likeness of the
    picture under its own outline with the same picture in which another body of about its size is put in its place
    (the other's own pixels, before this body's own backdrop; up to six others; the best place within 3 px). With the
    delivered picture: nearer, whether the tone it has under the body's pixels is nearer to what the grade gives for
    the body's own plain tones than for the other's (None where the grade does not reach). A thing and a named part of
    it (they share objects) are not held against each other. [(body, other, likeness, nearer)]."""
    h, w = ref.shape
    info = []
    for g, a in ids:
        look = np.zeros(nobj + 2, bool)
        look[a] = True
        mask = look[idx]
        px = int(mask.sum())
        if px < B_MIN_PX or px > 40000:
            continue
        ys, xs = np.nonzero(mask)
        info.append((g, mask, px, float(xs.mean()), float(ys.mean()), (int(ys.min()), int(ys.max()), int(xs.min()), int(xs.max()))))
    masks = {g: mask for g, mask, *_rest in info}
    objs = {g: set(np.atleast_1d(a).tolist()) for g, a in ids}      # a thing and a named part of it share objects: they are one thing, not two that could be bound to each other's data
    out = []
    for g, mask, px, cx, cy, (y0, y1, x0, x1) in info:
        m = grow(mask, 2)
        for _d, g2, cx2, cy2 in sorted((abs(float(np.log(p2 / px))), g2, cx2, cy2) for g2, _m2, p2, cx2, cy2, _b in info
                                       if g2 != g and 0.5 <= p2 / px <= 2.0 and not (objs[g] & objs[g2]))[:6]:
            sx, sy = int(round(cx2 - cx)), int(round(cy2 - cy))
            if y0 + sy < 5 or y1 + sy >= h - 5 or x0 + sx < 5 or x1 + sx >= w - 5:
                continue                                   # the other lies at the frame's edge: the outline does not fit on it
            moved = np.roll(np.roll(ref, -sy, axis=0), -sx, axis=1)
            both = mask | np.roll(np.roll(masks[g2], -sy, axis=0), -sx, axis=1)
            swap = ref.copy()
            swap[both] = moved[both]
            r = find(swap, ref, m, 3)
            if r is None:
                continue
            own, other = graded(gr, ref[mask]), graded(gr, ref[masks[g2]])
            seen = float(pic[mask].mean()) if pic is not None else None
            out.append((g, g2, r[2], None if own is None or other is None else bool(abs(seen - own) < abs(seen - other))))
    return out


def along(pic, ref, mask, cp, frames, f, search=B_SEARCH):
    """A thing that find() did not find within `search` px of the state's own place, looked for once more along the
    state's own path: windows of half the search, set along the paths allowed() holds a place against (cp: the body's
    (place, rel, ...) as link_b() keeps them; frames: the frames of those paths; f: the picture's frame), from the
    frame's own moment outwards as far as LATE frames, each further than half the search from the ones before it and
    reaching beyond the first look. Returns (dx, dy, likeness) from the state's own place, or None: not found there
    either, or found where no lag under LATE frames puts it (more than B_TOL from the path, or at its end: a lag of
    LATE or more is another moment)."""
    gt_, rel_ = cp[0], cp[1]
    S = max(2, int(search) // 2)
    lags = np.linspace(-LATE, LATE, 41)
    lags = lags[np.argsort(np.abs(lags), kind='stable')]
    best, looked = None, []
    for path, h in lag_paths(np.zeros((1, 2)), gt_, frames, [f], rel=rel_):
        with np.errstate(invalid='ignore'):
            c = at(path, lags[None, :], h)[0, :, 0]
        for q in c:
            if not np.isfinite(q).all() or np.hypot(q[0], q[1]) <= search - S or any(np.hypot(q[0] - o[0], q[1] - o[1]) <= S for o in looked):
                continue
            looked.append(q)
            ox, oy = int(round(q[0])), int(round(q[1]))
            r = find(np.roll(np.roll(pic, -oy, axis=0), -ox, axis=1), ref, mask, S)
            if r is not None and r[2] >= B_ALIKE and not r[4] and (best is None or r[2] > best[2]):
                best = (ox + r[0], oy + r[1], r[2])
    if best is None:
        return None
    e, lag = allowed(np.array([[best[0], best[1]]]), gt_, frames, [f], rel=rel_)
    return best if e[0] <= B_TOL and abs(lag[0]) < LATE - 1e-9 else None


def scene_regions(still):
    """The twelve regions of the standing scene (3 x 4), each 8 px inside its cell, every second pixel of what stands
    still there: [(name, mask, (y0, y1, x0, x1))]. A region with under 200 such pixels is none."""
    h, w = still.shape
    out = []
    for gy in range(3):
        for gx in range(4):
            y0, y1, x0, x1 = gy * h // 3 + 8, (gy + 1) * h // 3 - 8, gx * w // 4 + 8, (gx + 1) * w // 4 - 8
            m = np.zeros_like(still)
            m[y0:y1:2, x0:x1:2] = still[y0:y1:2, x0:x1:2]
            if m.sum() >= 200:
                out.append(('%s%d' % ('abc'[gy], gx + 1), m, (y0, y1, x0, x1)))
    return out


def vec_steps(v):
    """The render's motion vectors of some pixels, (n, 4) as Cycles gives them (place before - place now, place now -
    place after; x right, y up), as the two steps of the picture, x right and y down: (to the frame before (2,), to
    the frame after (2,)), the median over the pixels."""
    med = np.median(np.asarray(v, np.float64).reshape(-1, 4), axis=0)
    return np.array([med[0], -med[1]]), np.array([-med[2], med[3]])


def scene_paths(folder, frames, body_any):
    """How the camera alone carries each region of the standing scene to the frame before and to the frame after: the
    render's own motion vectors (the passes' `vec` field, a vector a pixel, made with the plain picture's state) over
    the region's standing pixels that lie somewhere in the world (a depth; the backdrop has none and no vector), the
    median. {region: (F, 3, 2)}: [to the frame before, 0, to the frame after] in px (x right, y down), nan at a frame
    where the region has under 200 such pixels; {} where the passes keep no such field.
    One path for the whole standing scene (a point before the lens) is the path of every region only for a camera
    that turns. A camera that travels carries what is near further than what is far, and a film that is late shows
    each region late along its own path."""
    at = {int(f): i for i, f in enumerate(frames)}
    out = {}
    for fn in sorted(glob.glob(str(Path(folder) / '*fields_*.npz'))):
        z = np.load(fn)
        if 'vec' not in z.files or 'idx' not in z.files or 'frames' not in z.files:
            continue
        vec, idx = z['vec'], z['idx']
        dep = z['depth'] if 'depth' in z.files else None
        for j, fr in enumerate(z['frames']):
            i = at.get(int(fr))
            if i is None:
                continue
            still = ~grow(body_any[idx[j].astype(np.int64)], 3)
            if dep is not None:
                with np.errstate(invalid='ignore'):
                    still &= np.isfinite(dep[j]) & (dep[j] > 0) & (dep[j] < 5e4)
            for name, m, _box in scene_regions(still):
                a, b = vec_steps(vec[j][m])
                if np.isfinite(a).all() and np.isfinite(b).all():
                    out.setdefault(name, np.full((len(frames), 3, 2), np.nan))[i] = [a, [0.0, 0.0], b]
    return out


def region_path(own, cpath, frames):
    """The path a lag moves one region of the standing scene along, frame by frame: (F, 3, 1, 2), [to the frame
    before, 0, to the frame after] from its place at the frame's own moment. The region's own path (scene_paths())
    at the frames where the passes give it; at the others the one path of the camera (cpath: where the camera alone
    puts a point before the lens, frame by frame). None where neither is known."""
    r = np.full((len(frames), 3, 1, 2), np.nan)
    if cpath is not None:
        cp = np.asarray(cpath, np.float64)
        m1, p1 = neighbours(dict(frames=np.asarray(frames), x=cp), 'x')
        r[:, 0, 0], r[:, 2, 0] = m1 - cp, p1 - cp
    if own is not None:
        own = np.asarray(own, np.float64)
        ok = np.isfinite(own).all(axis=(1, 2))
        r[ok, 0, 0], r[ok, 2, 0] = own[ok, 0], own[ok, 2]
    if not np.isfinite(r[:, [0, 2]]).any():
        return None
    r[:, 1, 0] = 0.0
    return r


def _b_one(f):
    """One delivered picture against the plain picture of its frame: [(body, frame, px, dx, dy, likeness, at rest)], [(region, frame, dx, dy, likeness, at rest)], sizes if they differ."""
    B = _B
    try:
        pic = read_gray(B['pictures'][f], B['ff'])
    except (ValueError, OSError, subprocess.SubprocessError):
        return [], [], None, []
    i = B['where'][f]
    idx = B['idx'][i].astype(np.int64)
    ref = tone(B['ref'][i])
    if pic.shape != ref.shape:
        return [], [], (pic.shape, ref.shape), []
    h, w = ref.shape
    nobj, search = B['nobj'], B['search']
    bod, grd, cache = [], [], {}
    still = ~grow(B['body_any'][idx], 3)
    gr = grade(pic, ref, still) if f in B.get('twin_at', ()) else None      # how this picture shows the plain picture's tones
    for g, a in B['ids']:
        look = np.zeros(nobj + 2, bool)
        look[a] = True
        mask = look[idx]
        px = int(mask.sum())
        if px < B_MIN_PX:
            continue
        if px > 40000:                                     # a body that fills much of the frame: a quarter of its pixels will do
            keep = np.zeros_like(mask)
            keep[::2, ::2] = True
            r = find(pic, ref, grow(mask, 2) & keep, min(search, 6))
        else:
            r = find(pic, ref, grow(mask, 2), search)
        p_, r_, sm = pic, ref, (lambda a: a)
        if r is not None and px <= 40000 and not settled(r):
            # not found, or found elsewhere: once more with both pictures smoothed. Noise in single pixels hides a small thing
            # from the first look, or shows it a place that is barely alike, and not from this one; a thing that is not there
            # is not found by either, one that is elsewhere by both. The more alike of the two is taken; what is read of the
            # thing in this picture (its place, the frames around, the two halves) is then read from the same pictures.
            if 'soft' not in cache:
                cache['soft'] = (smooth(pic), smooth(ref))
            r2 = find(cache['soft'][0], cache['soft'][1], grow(mask, 2), search)
            if better(r, r2):
                r, (p_, r_), sm = r2[:4] + (2.0,), cache['soft'], smooth
        if r is not None and px <= 40000 and (r[2] < B_ALIKE or r[4] == 1):
            # not found within the search by either look: a fast thing a part of a frame late lies further than that from its own
            # frame's place. Looked for once more along the state's own path, as far as a lag under LATE frames carries it (along());
            # in the plain pictures, then in the smoothed. A second look as the one above: it takes "not found" away and earns no pass.
            cp_, m_ = (B.get('paths') or {}).get(g), grow(mask, 2)
            if cp_ is not None and f in (B.get('gwhere') or {}):
                r3 = along(pic, ref, m_, cp_, B['gframes'], f, search)
                if r3 is not None:
                    r, (p_, r_), sm = r3 + (r[3], 2.0), (pic, ref), (lambda a: a)
                else:
                    if 'soft' not in cache:
                        cache['soft'] = (smooth(pic), smooth(ref))
                    r3 = along(cache['soft'][0], cache['soft'][1], m_, cp_, B['gframes'], f, search)
                    if r3 is not None:
                        r, (p_, r_), sm = r3 + (r[3], 2.0), cache['soft'], smooth
        if r is not None:
            pic_, ref_ = pic, ref
            m = grow(mask, 2)
            pic, ref = p_, r_
            near = []
            beside = {}
            for k in (-2, -1, 1, 2):                       # is this the picture of its own frame: the plain pictures of the frames around, under the same outline
                j = B['where'].get(f + k)
                rk = sm(tone(B['ref'][j])) if j is not None else None
                near.append(alike(pic, rk, m) if rk is not None else np.nan)
                if abs(k) == 1:                            # and how like the plain picture of its own frame those of the frame before and after are: a side
                    beside[k] = alike(ref, rk, m) if rk is not None else np.nan      # on which the state does not change tells nothing of the moment
            half = [np.nan] * 4
            if r[2] >= B_ALIKE and r[4] != 1:              # the place once more from each half of the outline's pixels: how far the two lie apart is the reading's own scatter
                odd = (np.add.outer(np.arange(h), np.arange(w)) % 2).astype(bool)
                ox, oy = int(round(r[0])), int(round(r[1]))
                sh = np.roll(np.roll(pic, -oy, axis=0), -ox, axis=1)
                ra, rb = find(sh, ref, m & odd, 2), find(sh, ref, m & ~odd, 2)
                if ra is not None and rb is not None and not ra[4] and not rb[4]:
                    half = [ra[0], ra[1], rb[0], rb[1]]
                    if np.hypot(r[0], r[1]) > B_TOL:       # a place away from the state's own: only where each half alone says it is the more alike place
                        a0, b0 = alike(pic, ref, m & odd), alike(pic, ref, m & ~odd)
                        if not (ra[2] - a0 >= B_GAIN and rb[2] - b0 >= B_GAIN):
                            half = [np.nan] * 4
            again = (np.nan, np.nan, np.nan, 0.0, np.nan, np.nan)
            cp = (B.get('paths') or {}).get(g)
            fi = (B.get('gwhere') or {}).get(f)
            if cp is not None and fi is not None and r[4] != 1:
                gt_, rel_, box_, box0_ = cp
                e_, _l = allowed(np.array([[r[0], r[1]]]), gt_, B['gframes'], [f], rel=rel_)
                if (e_[0] > B_TOL or r[2] < B_ALIKE) and box_ and box0_ is not None:      # off the state's path by a moved copy, or not found by one: once more with the plain picture carried along that path
                    got_ = carried(pic, ref, m, (r[0], r[1]), box0_[fi], {k: (p[fi], h[fi] if isinstance(h, np.ndarray) else h) for k, (p, h) in box_.items()})
                    again = got_ or again
            tell = (np.nan, np.nan, np.nan)                 # does this picture tell the thing's place along its path (tells()): read as the first look reads it
            if cp is not None and (B.get('late') or {}).get(f) is not None:
                tell = tells(B['late'][f], ref_, (m & keep) if px > 40000 else m, min(search, 6) if px > 40000 else search, cp[1], fi)
            bod.append((g, f, px) + r + tuple(near) + tuple(half) + (beside[-1], beside[1]) + again + tell)
            pic, ref = pic_, ref_
    for name, m, (y0, y1, x0, x1) in scene_regions(still):
        r = find(pic, ref, m, 6)
        if r is not None and not settled(r):           # not found in place within 6 px: looked for up to 32 px away on pictures a quarter the size
            q = lambda a: a[:h // 4 * 4, :w // 4 * 4].reshape(h // 4, 4, w // 4, 4).mean(axis=(1, 3))
            m4 = np.zeros((h // 4, w // 4), bool)
            m4[y0 // 4 + 1:y1 // 4 - 1, x0 // 4 + 1:x1 // 4 - 1] = True
            r4 = find(q(pic), q(ref), m4, 8)
            if better(r, r4):
                r = (4 * r4[0], 4 * r4[1], r4[2], r4[3], 2.0)          # how alike at the state's own place: from the same small pictures as the best place
        if r is not None:
            grd.append((name, f) + r)
    return bod, grd, None, look_alikes(ref, idx, B['ids'], nobj, pic, gr) if f in B.get('twin_at', ()) else []


def link_b(G, fframes, fields, pictures, ff, step=None, search=B_SEARCH, most=64, jobs=1, series=None, folder=None):
    """Rows per body and for the grid of the standing scene. pictures: {frame: file of the delivered picture}."""
    meta = G['meta']
    names = G['names']
    where = {int(f): i for i, f in enumerate(fframes)}
    use = [f for f in sorted(pictures) if f in where]
    step = step or max(1, len(use) // most)
    use = use[::step]
    bods = bodies_of(meta)
    ids = [(g, np.array([names.index(n) + 1 for n in mem if n in names])) for g, mem in bods]
    nobj = len(names)
    body_any = np.zeros(nobj + 2, bool)
    for _g, a in ids:
        body_any[a] = True
    _B.update(pictures=pictures, ff=ff, where=where, idx=fields['idx'], ref=fields['ref'], nobj=nobj, search=search, ids=ids, body_any=body_any,
              twin_at=set(use[::4]),                       # on every fourth picture: could another body be taken for this one
              gframes=G['frames'], gwhere={int(f): i for i, f in enumerate(G['frames'])}, late=load_late(folder) if folder else {},
              paths={g: (sp['gt'] if 'gt' in sp else None, sp.get('rel'), sp.get('box'), sp.get('box0')) for g, sp in (series or {}).items() if isinstance(sp, dict) and sp.get('box')})
    if jobs and jobs > 1 and len(use) > 1:
        import multiprocessing
        with multiprocessing.get_context('fork').Pool(min(int(jobs), len(use))) as pool:
            parts = pool.map(_b_one, use)
    else:
        parts = [_b_one(f) for f in use]
    got = {g: [] for g, _m in bods}
    grid = {}
    size = None
    twin = {}
    for bod, grd, sz, tw in parts:
        size = sz or size
        for g, g2, c, nearer in tw:
            twin.setdefault(g, {}).setdefault(g2, []).append((c, nearer))
        for r in bod:
            got[r[0]].append(r[1:])
        for r in grd:
            grid.setdefault(r[0], []).append(r[1:])
    # A verdict against the pictures needs evidence in the pictures: a thing found elsewhere (alike, and away), or a thing
    # not found under its outline in pictures that are the state's otherwise (two regions of the standing scene, or another
    # body, found in place). A plain backdrop or other tones are no evidence: they give "cannot be told".
    scene, scene_at, regions = [], {}, {}
    cpath = (series or {}).get('camera_px')                # how the camera alone moves the standing scene (a point before the lens): the path a lag moves it along,
    spath = scene_paths(folder, G['frames'], body_any) if folder else {}      # and each region's own path, where the passes keep the render's motion vectors
    at_g = {int(f): i for i, f in enumerate(G['frames'])}
    for k, v in sorted(grid.items()):
        v = np.array(v)
        rk = region_path(spath.get(k), cpath, G['frames'])
        rel = dict(scene=(rk, 1.0)) if rk is not None else None
        e, _lag = allowed(v[:, 1:3], None, G['frames'], v[:, 0], rel=rel)
        rr = np.full((len(v), 3, 1, 2), np.nan)            # the path of each reading, for the camera's one lag over all regions
        if rk is not None:
            ix = np.array([at_g.get(int(f), -1) for f in v[:, 0]], int)
            rr[ix >= 0] = rk[ix[ix >= 0]]
        e, found, there, away = placed(v[:, 1:3], v[:, 3], v[:, 4], v[:, 5], e)
        said = there | away                                # every picture that names a place: how far the region lies is read from all of them,
        away &= v[:, 3] - v[:, 4] >= clear(v[:, 3], there)[1]      # another place counts against it only by more than the region's own scatter over the pictures
        regions[k] = (v, _lag, e, clear(v[:, 3], there)[1], rr)
        for f, ok in zip(v[:, 0], there):
            scene_at[int(f)] = scene_at.get(int(f), 0) + int(ok)
        scene.append(dict(region='grid ' + k, frames=len(v), found=int(found.sum()), there=int(there.sum()),
                          away=int(away.sum()), shift=stats(e[said]), alike=float(np.median(v[:, 3])), second=int((v[:, 5] == 2).sum())))
    # One lag for the camera (row_lag()), over all regions together. A region that a picture shows on the camera's path
    # only at a lag of the picture's own (off_row()): a picture with two such regions or more does not show the
    # standing scene where the state has it. (One region alone is not the camera: something may stand before it.)
    cam_lag, other_at, e_cam = 0.0, {}, None
    if regions and (cpath is not None or spath):
        rv = np.concatenate([r[0] for r in regions.values()])
        rr = np.concatenate([r[4] for r in regions.values()])
        cam_lag, _fit, e_cam, r0_cam = row_lag(rv[:, 1:3], np.concatenate([r[1] for r in regions.values()]), None, np.arange(len(rv)), np.arange(len(rv)), rel=dict(scene=(rr, 1.0)))
        i = 0
        for v, _lag, e_own, bar, _rr in regions.values():
            other = off_row(v[:, 3], v[:, 4], v[:, 5], e_own, e_cam[i:i + len(v)], r0_cam[i:i + len(v)])
            i += len(v)
            for f in v[other, 0]:
                other_at[int(f)] = other_at.get(int(f), 0) + 1
    other_pics = sorted(f for f, n in other_at.items() if n >= 2)
    away_at = {}                                           # and the pictures in which two regions or more are shown away, lag or no lag
    for v, _lag, e_own, bar, _rr in regions.values():      # (as "away" is said of a region: found, a place that stands out, by more than its own scatter)
        for f in v[placed(v[:, 1:3], v[:, 3], v[:, 4], v[:, 5], e_own)[3] & (v[:, 3] - v[:, 4] >= bar), 0]:
            away_at[int(f)] = away_at.get(int(f), 0) + 1
    away_pics = sorted(f for f, n in away_at.items() if n >= 2)
    sa = [r['alike'] for r in scene]
    far = [r for r in scene if r['away'] >= 3 and r['away'] > 0.1 * r['frames']]
    read = [r for r in scene if r['there'] >= 0.9 * r['frames']]      # in place in nine of ten pictures, at the first look (such a region is never one of `far`)
    # Every picture of every region read (every()): found by the first look within B_TOL of the camera's path at the
    # camera's one lag. The pictures in which a region read is not, and what those region-pictures are.
    un_at, un_kinds, i = {}, np.zeros(4, int), 0
    for k, (v, _lag, e_own, bar, _rr) in regions.items():
        e1 = e_cam[i:i + len(v)] if e_cam is not None else e_own
        i += len(v)
        if not any(r['region'] == 'grid ' + k for r in read):
            continue
        ok, *kinds = every(v[:, 3], v[:, 4], v[:, 5], e1)
        un_kinds += [int(x.sum()) for x in kinds]
        for f in v[~ok, 0]:
            un_at[int(f)] = un_at.get(int(f), 0) + 1
    un_pics = sorted(un_at)
    body_at, arr, eb, lagb, turned, held, lagrow, fitb, erow, r0b = {}, {}, {}, {}, {}, {}, {}, {}, {}, {}
    same = same_things(meta, bods)                         # bodies that are one thing in the file: no picture tells which of them it shows
    skin = same_surface(meta, bods)                        # bodies of one surface in the file: no tone tells them apart
    for g, _mem in bods:
        v = arr[g] = np.array(got[g], np.float64) if got[g] else np.zeros((0, 26))
        sp = (series or {}).get(g)
        eb[g], lagb[g] = allowed(v[:, 2:4], sp['gt'] if sp is not None and 'gt' in sp else None, G['frames'], v[:, 0], rel=(sp or {}).get('rel'))      # the lag the proof allows
        v, eb[g], lagb[g], turned[g], held[g] = carry_over(v, eb[g], lagb[g])      # and the plain picture carried along the path, for a thing that turns within that lag
        arr[g] = v
        lagrow[g], fitb[g], erow[g], r0b[g] = row_lag(v[:, 2:4], lagb[g], sp['gt'] if sp is not None and 'gt' in sp else None, G['frames'], v[:, 0], rel=(sp or {}).get('rel'))      # one lag for the row
        for f in v[placed(v[:, 2:4], v[:, 4], v[:, 5], v[:, 6], eb[g])[2], 0] if len(v) else []:
            body_at[int(f)] = body_at.get(int(f), 0) + 1
    rows = []
    for g, _mem in bods:
        v = arr[g]
        row = dict(body=g, frames=int(len(v)))
        if not len(v):
            row.update(verdict='cannot be told', ok=None, n=None, why='never %d px in the picture, or no contrast under its outline' % B_MIN_PX)
            rows.append(row)
            continue
        peak, at0 = v[:, 4], v[:, 5]
        e, found, there, away = placed(v[:, 2:4], peak, at0, v[:, 6], eb[g])
        usual, bar = clear(peak, there)
        away &= sure(v) & (peak - at0 >= bar)              # another place is said only where the reading confirms itself, by more than the row's own scatter
        away &= ~turned[g]                                 # and not where its box turns another side within the lag found: a moved copy does not show where such a thing is
        if turned[g].any():
            row['turned'] = int(turned[g].sum())
        if (lagb[g] != 0).any():                           # where allowing the proof's lag changes what is read: the lag found (frames, + late)
            row.update(lag=float(np.median(lagb[g][lagb[g] != 0])), lag_frames=int((lagb[g] != 0).sum()), strict=stats(norm(v[:, 2:4])))
        known = np.array([scene_at.get(int(f), 0) >= 2 or body_at.get(int(f), 0) - int(t) >= 1 for f, t in zip(v[:, 0], there)])
        lost = known & ~found                              # not found, in a picture that is the state's otherwise,
        if usual is not None:                              # and less alike than the row's own scatter leaves a picture that does show it
            lost &= usual - np.where(v[:, 6] != 1, peak, at0) >= bar
        lost &= ~turned[g]                                 # (a thing whose box turns another side within the lag found is not looked for by a moved or carried copy)
        # At the row's one lag (row_lag()): the pictures that show it on the state's path only at a lag of their own
        # (off_row()). No reading of such a picture has to confirm itself: a pass is earned by every picture, and these
        # do not earn it. They do not count toward "shown away" (that is said of the place by the picture's own lag);
        # they take the row's pass.
        other = off_row(peak, at0, v[:, 6], eb[g], erow[g], r0b[g])
        row.update(alike=float(np.median(peak)), alike_at_rest=float(np.median(at0)), found=int(found.sum()), there=int(there.sum()), second=int((v[:, 6] == 2).sum()),
                   away=int(away.sum()), lost=int(lost.sum()), shift=stats(e[there | away]), px=float(np.median(v[:, 1])))
        if there.sum() >= 0.9 * len(v):
            near, *kinds = every(peak, at0, v[:, 6], erow[g])     # the pictures that earn the pass: by the first look, within B_TOL of the path at the row's one lag
            row.update(verdict='shown where the state has it', ok=True, n=float(np.percentile(erow[g][near], 95)) if near.any() else None,
                       why='%d of %d pictures within %.1f px (median %.2f), likeness %.2f%s%s' % (
                           int(near.sum()), len(v), B_TOL, float(np.median(erow[g][near])) if near.any() else 0.0, row['alike'], '',
                           '; on the state\'s path %.2f frames %s in %d pictures (the proof allows %.1f; at the picture\'s own frame up to %.2f px away)' % (
                               abs(row['lag']), 'late' if row['lag'] > 0 else 'early', row['lag_frames'], LATE, row['strict']['max']) if row.get('lag_frames') else ''))
            sp = (series or {}).get(g)
            if sp is not None and 'gt' in sp:             # the place is shown: now its motion, each reading with its band
                mv = moving(v, {int(fr): sp['gt'][i] for i, fr in enumerate(G['frames'])}, step, by_lag(v[:, 2:4], eb[g]) & fitb[g], np.where(held[g] & fitb[g], -lagb[g], np.nan))
                row['motion'] = mv
                if mv['ok'] is False:
                    bad = mv['moment'] if mv['moment'].get('ok') is False else mv['size']
                    row.update(verdict='shown at another moment' if bad is mv['moment'] else 'shown moving otherwise', ok=False, n=bad.get('lag') if bad is mv['moment'] else bad.get('size'),
                               why=bad['why'] + '; ' + row['why'])
                elif mv['ok'] is None:
                    row.update(verdict='shown in its place, its motion not told', ok=None, why=mv['why'] + '; ' + row['why'])
                elif mv['moves']:
                    row['why'] = mv['why'] + '; ' + row['why']
                else:
                    row['why'] = 'at rest in the state: ' + mv['why'] + '; ' + row['why']
            if other.any() and row['ok'] is not False:
                # in its place in nine of ten pictures, and in some on the state's path only at a lag of their own: no pass by those
                # (they are too few to say it is shown away; where two of them are clearly another frame's picture, the row failed above)
                row.update(verdict='shown in its place, not at one lag', ok=None, n=float(np.max(norm(v[other, 2:4]))), lag_row=lagrow[g], lag_other=int(other.sum()),
                           why='%d of %d pictures show it on the state\'s path only at another lag than the row\'s (%.2f frames %s, the lag at which the most pictures lie on that path; '
                               'frames %s: %s frames, up to %.2f px from the state\'s place at the picture\'s own frame): the proof allows one lag for the series, not one for each '
                               'picture, so these do not show it where the state has it, and they are too few to say it is shown away; %s' % (
                                   int(other.sum()), len(v), abs(lagrow[g]), 'late' if lagrow[g] > 0 else 'early', ', '.join(str(int(x)) for x in v[other, 0][:6]),
                                   ', '.join('%+.2f' % x for x in lagb[g][other][:6]), float(np.max(norm(v[other, 2:4]))), row['why']))
            if (away.any() or lost.any()) and row['ok'] is not False:
                # in its place in nine of ten pictures, and some pictures say otherwise, each by a reading that confirms itself: a
                # tenth of the pictures or fewer do not fail the row, and a row with one such picture earns no pass
                few = away | lost
                row.update(verdict=row['verdict'] if other.any() else 'shown in its place, not in every picture', ok=None, few=int(few.sum()),
                           why='%s (frames %s): a tenth of the pictures or fewer, too few to say it is shown away or not found, and a row with such a picture earns no pass; %s' % (
                               ' and '.join(x for x in ('%d of %d pictures show it more than %.1f px from where the state has it (up to %.2f px)' % (
                                   int(away.sum()), len(v), B_TOL, float(np.max(e[away]))) if away.any() else '',
                                   '%d do not show it under its outline while the standing scene or another body is where the state has it' % int(lost.sum()) if lost.any() else '') if x),
                               ', '.join(str(int(x)) for x in v[few, 0][:6]), row['why']))
            untold = v[:, 23] == 0                         # the pictures that do not tell its place along its path (tells())
            un = ~near & ~untold                           # asked of every picture that tells, and of those not tested (nothing there moves it beyond B_TOL)
            kinds = [k & ~untold for k in kinds]
            if un.any() and row['ok'] is not False:
                # in its place in nine of ten pictures, and not every picture read shows it there by the first look at the row's
                # one lag: a pass is earned by every picture read, and the row says what the others are
                row.update(verdict=row['verdict'] if row['ok'] is None else 'shown in its place, not in every picture', ok=None, unsound=int(un.sum()),
                           why='%d of %d pictures do not show it, by the first look, within %.1f px of the state\'s path at the row\'s one lag (frames %s): %s. A pass is earned by every '
                               'picture read, and these are too few to say it is shown away or not found; %s' % (
                                   int(un.sum()), len(v), B_TOL, ', '.join(str(int(x)) for x in v[un, 0][:6]), every_why(kinds, erow[g]), row['why']))
            row['tell'] = dict(tested=int(np.isfinite(v[:, 23]).sum()), untold=int(untold.sum()), beyond=int((untold & ~near).sum()))
            if untold.any() and row['ok'] is not False:
                # in its place in every picture by the reading, and in some the reading is no witness of where along its path
                # it is: no pass by those. The other witness is named.
                row['tell'].update(only=row['ok'] is True, frames=[int(x) for x in v[untold, 0]])
                row.update(verdict='shown in its place, not told along its path' if row['ok'] is True else row['verdict'], ok=None,
                           why='%d of %d pictures do not tell its place along its path to %.1f px (frames %s; %d tested; %d of them are not read within that of the state\'s path at the row\'s '
                               'one lag either, which such a picture cannot say): the file\'s shutter is open, and the plain picture of the state %s '
                               'frames late, which moves it %.1f to %.1f px, is read nearer its place on time than its late place. The picture link is no witness of where along its path it '
                               'is in those pictures: its own row of the file against the data holds that, and that the delivered pictures are renders of this file at their own moments '
                               'rests on the farm\'s record; %s' % (
                                   int(untold.sum()), len(v), B_TOL, ', '.join(str(int(x)) for x in v[untold, 0][:6]), row['tell']['tested'], row['tell']['beyond'],
                                   '/'.join('%g' % x for x in sorted(set(v[untold, 24].tolist()))), float(v[untold, 25].min()), float(v[untold, 25].max()), row['why']))
            alikes(row, twin.get(g), same.get(g), skin.get(g))
        elif (away | lost).sum() > 0.1 * len(v) and away.sum() >= lost.sum():
            row.update(verdict='shown away from where the state has it', ok=False, n=float(np.percentile(e[away], 95)),
                       why='%d of %d pictures show it more than %.1f px away (median %.2f, 95th %.2f px; first: frame %d)%s' % (
                           int(away.sum()), len(v), B_TOL, float(np.median(e[away])), float(np.percentile(e[away], 95)), int(v[np.argmax(away), 0]),
                           '; %d more do not show it within %d px' % (int(lost.sum()), search) if lost.any() else ''))
        elif (away | lost).sum() > 0.1 * len(v):
            row.update(verdict='not found where the state has it', ok=False, n=None,
                       why='%d of %d pictures do not show it under its outline within %d px (likeness %.2f), while the standing scene or another body is where the state has it (first: frame %d)' % (
                           int(lost.sum()), len(v), search, row['alike'], int(v[np.argmax(lost), 0])))
        else:
            row.update(verdict='cannot be told', ok=None, n=None,
                       why='not found in its place in %d of %d pictures (likeness %.2f), and those do not speak against it: nothing else in them is found where the state has it, '
                           'or the place found is not confirmed by each half of the outline, or the reading differs from the row\'s usual one (%s) by less than its own scatter allows (%.2f)%s' % (
                               int((~there).sum()), len(v), row['alike'], 'none' if usual is None else '%.2f' % usual, bar,
                               '; %d of them found only by a second look, on smoothed pictures, which earns no pass' % int((v[:, 6] == 2).sum()) if (v[:, 6] == 2).any() else '') + (
                               '; in %d its box turns another side to the camera within the lag found (a moved or carried copy of the plain picture does not show where such a thing is)' % row['turned']
                               if row.get('turned') else ''))
        if row.get('n') is not None:                       # what this row's px is measured on, in the row's own words
            row['by'] = 'the shift of its picture under its outline'
            row['why'] = '%s [px: %s]' % (row.get('why') or '', row['by'])
        rows.append(row)
    one_of(rows, same)                                     # things that are the same in the file, as a class
    ss = [r['shift']['p95'] for r in read]
    sc = dict(regions=scene, alike=float(np.median(sa)) if sa else None, shift=float(np.max(ss)) if ss else None, pictures=len(use), every=int(step), of=len(pictures),
              regions_read=len(read), regions_away=len(far), size_differs=size)
    if not scene:
        sc.update(verdict='cannot be told', ok=None, why='no region of the standing scene to read')
    elif far:
        w = max(far, key=lambda r: r['shift']['p95'] or 0)
        sc.update(verdict='shown away from where the state has it', ok=False, n=w['shift']['p95'],
                  why='%d of %d regions of the standing scene lie more than %.1f px away in over a tenth of the pictures (%s: %d of %d pictures, 95th %.2f px)' % (
                      len(far), len(scene), B_TOL, w['region'], w['away'], w['frames'], w['shift']['p95']))
    elif read and other_pics:
        sc.update(verdict='shown in its place, not at one lag', ok=None, n=sc['shift'], lag_row=cam_lag, lag_other=len(other_pics),
                  why='in %d of %d pictures (frames %s) two or more regions of the standing scene lie on the camera\'s path only at another lag than the usual one (%.2f frames %s, the lag '
                      'at which the most readings lie on that path): the proof allows one lag for the series, not one for each picture, so these do not show the standing scene where '
                      'the state has it, and they are too few to say it is shown away; %d of %d regions read in nine of ten pictures or more' % (
                          len(other_pics), len(use), ', '.join(str(f) for f in other_pics[:6]), abs(cam_lag), 'late' if cam_lag > 0 else 'early', len(read), len(scene)))
    elif read and away_pics:
        sc.update(verdict='shown in its place, not in every picture', ok=None, n=sc['shift'], few=len(away_pics),
                  why='in %d of %d pictures (frames %s) two or more regions of the standing scene lie more than %.1f px from where the state has them: too few pictures to say it is '
                      'shown away (a region away in over a tenth of them is needed), and a standing scene with such a picture earns no pass; %d of %d regions read in nine of ten '
                      'pictures or more' % (len(away_pics), len(use), ', '.join(str(f) for f in away_pics[:6]), B_TOL, len(read), len(scene)))
    elif read and un_pics:
        sc.update(verdict='shown in its place, not in every picture', ok=None, n=sc['shift'], unsound=len(un_pics), unsound_two=sum(1 for n in un_at.values() if n >= 2),
                  why='in %d of %d pictures (frames %s) a region read does not show the standing scene, by the first look, within %.1f px of the camera\'s path at the camera\'s one '
                      'lag (%d readings of a region: %d not found, %d found only by a second look, %d found further away, %d where no place stands out; in %d of these pictures two '
                      'regions or more). A pass is earned by every picture read, and these are too few to say the standing scene is shown away; %d of %d regions read in nine of '
                      'ten pictures or more' % (len(un_pics), len(use), ', '.join(str(f) for f in un_pics[:6]), B_TOL, int(un_kinds.sum()), un_kinds[0], un_kinds[1], un_kinds[3],
                                                un_kinds[2], sum(1 for n in un_at.values() if n >= 2), len(read), len(scene)))
    elif read:
        sc.update(verdict='shown where the state has it', ok=True, n=sc['shift'], why='%d of %d regions read in nine of ten pictures or more' % (len(read), len(scene)))
    else:
        sc.update(verdict='cannot be told', ok=None, why='no region of the standing scene is like the plain picture of the state in nine of ten pictures (likeness %.2f): too little to read there, or other tones%s' % (
            sc['alike'], '; %d regions were found only by a second look, on small pictures, which earns no pass' % sum(1 for r in scene if r['second'] > 0.1 * r['frames'])
            if any(r['second'] > 0.1 * r['frames'] for r in scene) else ''))
    sc['camera'] = camera_shown((series or {}).get('camera_px'), G['frames'], use, sc.get('shift') if sc.get('ok') is True else None)
    sc['_raw'] = dict(bodies=arr, grid={k: np.array(v) for k, v in grid.items()})
    return rows, sc


def camera_shown(cp, frames, use, shift):
    """What the delivered pictures say of the camera's motion. cp: where the camera alone puts a point of the standing
    scene in the picture at each frame (link_a's series "camera_px"); use: the frames whose pictures were read;
    shift: how far the standing scene lies from the state's in those pictures (the largest 95th percentile of a
    region), or None when it was not read in place. The standing scene found in place in every picture says how
    large the camera's motion is in them only as far as that motion reaches: over a range of R px a size that is
    off by g leaves up to g*R/2 px, and a moment that is off by k frames leaves k times the step. So the size is
    told when 2*shift/R is within TELLS and R at least REACH, the moment when shift is within LATE steps.
    {"moves", "range", "step", "told", "why"}; told None where the camera does not move the picture."""
    if cp is None:
        return dict(moves=None, told=None, why='the camera\'s own motion in the picture is not known')
    at = {int(f): i for i, f in enumerate(frames)}
    idx = [at[int(f)] for f in use if int(f) in at]
    p = np.asarray(cp, np.float64)[idx] if idx else np.zeros((0, 2))
    p = p[np.isfinite(p).all(axis=1)]
    if len(p) < 3:
        return dict(moves=None, told=None, why='too few pictures to say how the camera moves the picture')
    full = np.asarray(cp, np.float64)
    full = full[np.isfinite(full).all(axis=1)]
    rng = float(np.max(np.ptp(p, axis=0)))
    stp = float(np.sqrt(np.mean(np.sum(np.diff(full, axis=0) ** 2, axis=1)))) if len(full) > 1 else 0.0      # px a frame
    out = dict(moves=bool(stp >= FLOOR), range=rng, step=stp)
    if not out['moves']:
        out.update(told=None, why='the camera does not move the picture (%.3f px a frame)' % stp)
    elif shift is None:
        out.update(told=False, why='the standing scene was not read in place: nothing is said of the camera\'s motion in the pictures')
    elif rng >= REACH and 2.0 * shift <= TELLS * rng and shift <= LATE * stp:
        out.update(told=True, why='the camera moves the picture over %.1f px (%.2f px a frame) and the standing scene lies within %.2f px of the state\'s in every picture read: '
                                  'its size is the state\'s to %.3f, its moment to %.2f frames' % (rng, stp, shift, 2.0 * shift / rng, shift / stp))
    else:
        out.update(told=False, why='the camera moves the picture over %.1f px (%.2f px a frame), the standing scene lies within %.2f px of the state\'s: too little to tell the size '
                                   '(to %.2f; %.2f is needed) or the moment (to %.2f frames; %.2f is needed) of the camera\'s motion in the pictures' % (
                                       rng, stp, shift, 2.0 * shift / max(rng, 1e-9), TELLS, shift / max(stp, 1e-9), LATE))
    return out


def sum_b(rows, sc):
    allr = rows + [dict(sc, body='the standing scene')]
    bad = [r for r in allr if r.get('ok') is False]
    good = [r for r in allr if r.get('ok') is True]
    if bad:
        w = max(bad, key=lambda r: r.get('n') or 1e9)
        return 'failed', '%d of %d not as the state has them; e.g. %s: %s' % (len(bad), len(allr), w['body'], w['verdict'] + ('' if w.get('n') is None or 'away' not in w['verdict'] else ' (%.1f px)' % w['n']))
    untold = [r for r in rows if r.get('ok') is None and (r.get('frames') or 0) > 0]      # in the picture, and its place or its motion not told
    camera = sc.get('camera') or {}
    if good and any(r.get('ok') for r in rows) and not untold and camera.get('told') is not False:
        return 'verified', '%d shown where the state has them, %d not told' % (len(good), len(allr) - len(good))
    if good and any(r.get('ok') for r in rows):
        return 'cannot be told', '%d shown where the state has them; not told: %s' % (len(good), '; '.join(
            ([', '.join('%s (%s)' % (r['body'], r['verdict']) for r in untold[:4])] if untold else []) + (['the camera\'s motion (%s)' % camera.get('why')] if camera.get('told') is False else [])))
    return 'cannot be told', 'no body could be read in the delivered pictures'


def fmt(v, d=3):
    return '-' if v is None else ('%.*f' % (d, v))


def report(label, G, a_rows, cam, b_rows, sc, tol):
    meta = G['meta']
    L = ['# The render against the data: %s' % label, '',
         'Shot file `%s`, %d frames, %d x %d; motion blur %s (shutter %s), samples %s.' % (
             meta['blend'], len(G['frames']), meta['size'][0], meta['size'][1], meta['file']['motion_blur'], meta['file']['shutter'], meta['file']['samples']), '']
    va, wa = sum_a(a_rows, cam)
    L += ['## Link A: the film\'s state against the data alone: **%s** (%s)' % (va, wa), '',
          'Faithful: the two coverage middles lie within %.2f px at every frame both are read (%d px of coverage or more).' % (tol, int(MIN_PX)), '',
          '| body | verdict | px | frames read / seen / all | seen px | occluded (median / most) | speed px a frame (median / most) | film - data at the moment (median / 95th / most) | as exposed (median / most) | its box\'s corners, no render (most) | why |',
          '|---|---|---|---|---|---|---|---|---|---|---|']
    for r in a_rows + ([cam] if cam else []):
        g = lambda k, f: fmt((r.get(k) or {}).get(f))
        L.append('| %s | %s | %s | %s / %s / %s | %s | %s / %s | %s / %s | %s / %s / %s | %s / %s | %s | %s |' % (
            r['body'], r['verdict'], fmt(r.get('n')), r.get('told', '-'), r.get('frames_seen', '-'), r.get('frames', '-'), fmt(r.get('seen_px'), 0),
            fmt(r.get('occluded'), 2), fmt(r.get('occluded_max'), 2), g('speed', 'median'), g('speed', 'max'), g('moment', 'median'), g('moment', 'p95'), g('moment', 'max'),
            g('exposed', 'median'), g('exposed', 'max'), g('corner', 'max') if (r.get('corner') or {}).get('max') is not None else g('place', 'max'), r.get('why', '')))
    if b_rows is not None:
        vb, wb = sum_b(b_rows, sc)
        L += ['', '## Link B: the delivered pictures against a plain picture of the film\'s state: **%s** (%s)' % (vb, wb), '',
              'The standing scene (%d pictures, 12 regions without the bodies): likeness %s, largest 95th-percentile shift of a region %s px: %s%s.' % (
                  sc.get('pictures') or 0, fmt(sc.get('alike'), 2), fmt(sc.get('shift'), 2), sc.get('verdict'), (' (%s)' % sc['why']) if sc.get('why') else ''), '',
              '| body | verdict | px | pictures | found | within %.1f px | likeness (best place / at rest) | shift where found (median / 95th / most) | why |' % B_TOL, '|---|---|---|---|---|---|---|---|---|']
        for r in b_rows:
            g = lambda k, f: fmt((r.get(k) or {}).get(f), 2)
            L.append('| %s | %s | %s | %d | %s | %s | %s / %s | %s / %s / %s | %s |' % (
                r['body'], r['verdict'], fmt(r.get('n'), 2), r['frames'], r.get('found', '-'), r.get('there', '-'), fmt(r.get('alike'), 2), fmt(r.get('alike_at_rest'), 2),
                g('shift', 'median'), g('shift', 'p95'), g('shift', 'max'), r.get('why', '')))
    return L


def made_of(metas):
    """How the passes were made and what the file itself says, over every load of it (one a card): the thread counts
    their Blender was started with (None: none was named, or passes made before the count was kept); the values of
    the file that more than one datablock writes, what writes or places a thing the data leads beside its binding, and
    the writers of which it cannot be told what they write (the kit's search of the file as the pass program read it;
    no render), each once.
    searched: every load made that search; search: what that search sees and does not see, as the pass program says it."""
    threads = sorted({m.get('threads') for m in metas}, key=lambda t: (t is None, t or 0))

    def once(name, key):
        seen, out = set(), []
        for m in metas:
            for w in m.get(name) or []:
                if key(w) not in seen:
                    seen.add(key(w))
                    out.append(w)
        return out
    twice = once('writers', lambda w: (w.get('id'), w.get('path'), w.get('index')))
    untold = once('untold', lambda w: (w.get('id'), w.get('path'), w.get('index'), w.get('by'), w.get('at')))
    beside = once('beside', lambda w: (w.get('kind'), w.get('holder'), w.get('path'), w.get('index'), w.get('channel')))
    return dict(threads=threads, writers=twice, writers_n=max([int(m.get('writers_n') or 0) for m in metas] + [len(twice)]),
                beside=beside, beside_n=max([int(m.get('beside_n') or 0) for m in metas] + [len(beside)]),
                untold=untold, untold_n=max([int(m.get('untold_n') or 0) for m in metas] + [len(untold)]), searched=all('writers' in m for m in metas),
                search=next((m['writers_search'] for m in metas if m.get('writers_search')), None))


def run(gt, pictures=None, ff=None, tol=TOL, label='', out=None, G=None, write=True, jobs=1, most=64):
    """The two links of one shot. pictures: {frame: file} or None. Returns the result (and writes verdict.json, TRUTH.md)."""
    G = G or load(gt)
    a_rows, cam, series = link_a(G, tol)
    teeth = selftest(G, tol)
    if teeth is None and glob.glob(str(Path(gt) / 'teeth_*.npz')):      # made by a pass of its own
        teeth = selftest(load(gt, 'teeth'), tol)
    b_rows = sc = raw = None
    note = None
    if pictures:
        fframes, fields = load_fields(gt)
        if fframes is None or 'ref' not in fields or 'idx' not in fields:
            note = 'no plain picture of the state was rendered (truthpass --ref): link B not run'
        else:
            b_rows, sc = link_b(G, fframes, fields, pictures, ff, jobs=jobs, series=series, most=most or len(pictures), folder=gt)      # most 0: every picture
            raw = sc.pop('_raw')
    va, wa = sum_a(a_rows, cam)
    res = dict(label=label, dir=str(gt), tol=tol, frames=int(len(G['frames'])), size=G['meta']['size'], file=G['meta']['file'],
               link_a=dict(verdict=va, why=wa, bodies=a_rows, camera=cam), notes=sorted({n for m in G['metas'] for n in m['notes']}) + ([note] if note else []),
               seconds=float(sum(m['seconds'] for m in G['metas'])), selftest=teeth, made=made_of(G['metas']))
    if b_rows is not None:
        vb, wb = sum_b(b_rows, sc)
        res['link_b'] = dict(verdict=vb, why=wb, bodies=b_rows, scene=sc)
    if write:
        out = Path(out or Path(gt) / 'verdict')
        out.mkdir(parents=True, exist_ok=True)
        (out / 'verdict.json').write_text(json.dumps(res, indent=1))
        if raw:                                            # per picture: frame, (px,) dx, dy, likeness there, likeness in place, on the rim
            np.savez_compressed(out / 'pictures.npz', **{'body ' + k: v for k, v in raw['bodies'].items()}, **{'grid ' + k: v for k, v in raw['grid'].items()})
        (out / 'TRUTH.md').write_text('\n'.join(report(label or str(gt), G, a_rows, cam, b_rows, sc, tol) + (['', '## The self-test of link A: **%s**' % {True: 'passed', False: 'FAILED', None: 'not shown'}[teeth.get('ok')], '', teeth.get('why') or ''] if teeth else [])) + '\n')
    res['_series'] = series
    return res


# ---------------------------------------------------------------- the record of the proof, and how it goes with the picture's row
COLS = [('what', 'what'), ('objects', 'objects'), ('verdict', 'in the render, against the data alone'), ('px', 'px (what it is measured on: `why`)'), ('frames', 'frames read'),
        ('of', 'of'), ('shown', 'in the delivered pictures, against a plain picture of that state'), ('shown_px', 'px (the shift of its picture)'), ('why', 'why')]
WORDS = {True: 'as expected', False: 'not as expected', None: 'no verdict'}


def digest(path):
    """sha256 of a file, or None."""
    import hashlib
    try:
        with open(path, 'rb') as fp:
            return hashlib.file_digest(fp, 'sha256').hexdigest()
    except OSError:
        return None


def digest_pictures(pictures):
    """One sha256 over the delivered pictures {frame: file} (each frame's number and the sha256 of its file), or None."""
    import hashlib
    if not pictures:
        return None
    h = hashlib.sha256()
    for f in sorted(pictures):
        h.update(('%d:%s\n' % (int(f), digest(pictures[f]))).encode())
    return h.hexdigest()


def record(res, meta, sid=None, judge=True, shot_frames=None, binding=None):
    """The result of run() as one record of the proof (kit/proofs.py report()): a row for every thing the contract
    names (`what`: "target NAME", the name the picture's row gives it), for every other body the data moves ("body
    CHANNEL") and for a camera the data leads. Per row: `verdict` (faithful / deviates / too occluded to tell / not
    led by the data / not in the render), `px` (the largest distance from the data's place at any frame read, or the
    size of the deviation), `frames` read `of` the shot's, `ok`; and what the delivered pictures show of it against a
    plain picture of the same state: `shown`, `shown_px`, `shown_ok`.

    The record's verdict: not as expected when a thing the data moves deviates in the render, or the delivered
    pictures show a thing or the standing scene away from where that render has it, at another moment or moving
    otherwise. As expected is earned, never left over, and earned by the things the contract names: at least one
    named thing the data moves, every one of them faithful in the render AND shown there in the delivered pictures
    with the readings of its motion inside the limits (a body that is no named thing earns nothing; it can still
    fail the shot), the passes cover the whole shot (shot_frames), and the self-test was made and showed its teeth.
    Else no verdict, and with judge=True that is owed (`open`). judge=False: the record is a report (`ok` None,
    never owed, `judges` False); `would` says what it would have said.

    A picture that does not tell a thing's place along its path (the file's shutter is open; `shown_tell` of its row) is
    no witness of that place. Such a picture has to be bound to the render of THIS file's state at its frame by a row of
    another witness: `binding`, dict(what=its name, ok=True / False / None, frames=None (every picture) or the frames it
    holds, why=...), or None where there is none. Passed, and holding every such picture: those rows count as shown, and
    the verdict names the witness. Failed, without a verdict, not holding them, or absent: NO VERDICT, with the count of
    those pictures and the missing witness by name; never a pass, and never a fail by this record. The row of the file
    against the data is never that witness: it reads the file, not a delivered picture (`joined` reports what taking it
    would give, and changes nothing).

    For whoever acts on a row: a failed row carries `reach` ("shot": where a cure lies unless a later reader knows
    better; drivers/truthrun.py sets "set" where the set's own programs name the thing that moves it) and, where
    the file moves the thing by curves no channel of the contract owns, `beside` (those datablocks). A row that
    owes a verdict carries `needs`: what would settle it."""
    a_rows = {r['body']: r for r in res['link_a']['bodies']}
    lb = res.get('link_b') or {}
    b_rows = {r['body']: r for r in lb.get('bodies') or []}
    members, parts, groups, wide = meta['members'], meta.get('parts') or {}, meta.get('groups') or {}, set(meta.get('wide') or [])
    rows, used = [], set()

    def row(what, key, objects, **kw):
        a, b = a_rows.get(key) or {}, b_rows.get(key) or {}
        out = dict(what=what, led=True, objects=objects, body=key, verdict=a.get('verdict'), px=a.get('n'), frames=a.get('told'), of=a.get('frames'), ok=a.get('ok'),
                   why=a.get('why'), shown=b.get('verdict'), shown_px=b.get('n'), shown_ok=b.get('ok'), shown_why=b.get('why'))
        if a.get('lag_frames'):                            # the lag found, where allowing the proof's lag changed what was read (frames, + late), and the distance without it
            out.update(lag=a.get('lag'), px_strict=(a.get('strict') or {}).get('max'))
        if b.get('lag_frames'):
            out.update(shown_lag=b.get('lag'), shown_px_strict=(b.get('strict') or {}).get('max'))
        out.update(kw)
        if b.get('tell'):                                  # the pictures that do not tell its place along its path (the file's shutter is open): how many, of how many tested
            out['shown_tell'] = {k: x for k, x in b['tell'].items() if k != 'frames'}
        if a.get('within'):                                # its own motion is the data's and it changes within itself beside the data
            out.update(within=a['within'], beside=a.get('beside'), **(dict(owes=True) if a.get('owes') else {}))
        if out['led'] and out['ok'] is False:              # in the render it is not where the data puts it: the shot file's binding of it
            out['reach'] = 'shot'
            if a.get('beside'):
                out['beside'] = a['beside']
        elif out.get('owes'):
            out['needs'] = 'the contract\'s word on what changes within this thing beside the data: a channel that drives it, or the thing named in `rides` (then nothing of its own may move it)'
        elif out['led'] and out['ok'] is None:
            out['needs'] = 'a view of this thing in which it is in the picture and not hidden (%d px of it or more), or a box of its own to go by' % int(MIN_PX)
        elif out['led'] and lb and out['shown_ok'] is None and 'not told from' in str(out['shown']):
            out['needs'] = 'a mark in the delivered pictures that tells it from the body that looks the same under its outline; or the farm\'s record that these pictures were rendered from this file\'s bytes'
        elif out['led'] and lb and out['shown_ok'] is None and (b.get('tell') or {}).get('only'):
            out['needs'] = ('for where along its path it is in the pictures that do not tell it: this thing\'s own row of the file against the data (exact), and the farm\'s record that the '
                            'delivered pictures are renders of this file at their own frames; or pictures rendered with the shutter closed')
        elif out['led'] and lb and out['shown_ok'] is None and 'not in every picture' in str(out['shown']):
            out['needs'] = 'delivered pictures that show it where the state has it in every picture that shows it at all; or a reading of these pictures by the picture\'s own row'
        elif out['led'] and lb and out['shown_ok'] is None and 'not at one lag' in str(out['shown']):
            out['needs'] = ('delivered pictures that show it on the state\'s path at one lag (the proof allows the series one lag under %g frames, not each picture its own); or a '
                            'reading of these pictures by the picture\'s own row' % LATE)
        elif out['led'] and lb and out['shown_ok'] is None:
            out['needs'] = ('a motion of it in the delivered pictures that reaches %g px or more (the size of a smaller motion cannot be read from them), or a reading of it by '
                            'the picture\'s own row' % REACH) if 'not told' in str(out['shown']) else 'the thing in the delivered pictures with %d px of it or more and some contrast under its outline' % B_MIN_PX
        rows.append(out)
    for part, objs in parts.items():
        led = [n for n in objs if groups.get(n) and groups[n] not in wide]
        if not objs:
            row('target ' + part, None, 0, led=False, verdict='not in the render', ok=None, why='no object of this name is rendered as a surface (a volume, or a thing that is looked through)')
        elif not led:
            row('target ' + part, None, len(objs), led=False, verdict='not led by the data', ok=None, why='no channel of the contract moves it: the data says nothing of where it should be')
        else:
            near = max(members, key=lambda g: len(set(members[g]) & set(led))) if members else None
            key = 'part ' + part if 'part ' + part in a_rows else near
            used.add(key)
            if near is not None and 2 * len(set(members[near]) & set(led)) >= len(members[near]) and (
                    key == near or (a_rows.get(near) or {}).get('ok') == (a_rows.get(key) or {}).get('ok')):
                used.add(near)                             # the body is this named thing, or most of it, and says the same: one row
            row('target ' + part, key, len(led))
    for g in meta['bodies']:
        if g not in used and g in a_rows:
            row('body ' + g, g, len(members[g]))
    for x in (meta.get('data') or {}).get('riders_loose') or []:
        # The contract says this object rides a channel ("nothing of its own moves it, it hangs on what the channel drives"), and
        # in the file it hangs on nothing that channel drives: the data does not move it. A deviation, with no size to give.
        rows.append(dict(what='rider ' + str(x.get('object')), led=True, objects=1, body=None, verdict='deviates', px=None, frames=None, of=res['frames'], ok=False, reach='shot',
                         why='the contract says it rides %s (what moves %s); in the file it hangs on nothing that channel drives: the data does not move it' % (x.get('on'), x.get('to')),
                         shown=None, shown_px=None, shown_ok=None, shown_why=None))
    # The file itself. A value that the animation of more than one datablock writes is not determined by the file: a
    # load plays the one writer or the other (it goes with the thread count of the load, and with two threads or more
    # not repeatably). The passes are one load of the file and the farm's frames another: neither says which film the
    # file is. Found in the file, not in a render, so it is the same finding whatever the passes were made with. A fail
    # of the file, said first and kept apart (`reach`: "file"). The search is the kit's one search of who writes what
    # (kit/channels.py written(); `file.search` names it, `file.sees` and `file.does_not_see` say what it reads and
    # what it does not: no row is no word on what it does not read). A writer of which that search cannot tell what it
    # writes (a path that cannot be followed, a driver whose expression runs Python) is "cannot be told": never a pass.
    # What that search lists beside the binding of a channel of the contract (second_writers() over what the channels
    # lead: a driver, an NLA strip, one more curve, a constraint, a rigid body on what the data leads; switched on or
    # not) is refused as the kit's lock refuses it, a fail of the file too: the state "the data alone" of the passes
    # keeps a driver and a constraint, so the passes cannot measure what such a writer does.
    made = res.get('made') or {}
    twice = made.get('writers') or []
    dark = made.get('untold') or []
    side = made.get('beside') or []
    search = made.get('search') or {}                      # which search of the file the passes made, what it sees and what it does not
    name = lambda w: '%s %s%s' % (w.get('id'), w.get('path'), '[%s]' % w.get('index') if (w.get('index') or 0) >= 0 and w.get('index') is not None else '')
    reads = 'Found by %s in the loaded file, no render; it reads %s, and does not see %s' % (
        search.get('by') or 'the pass program', ', '.join(search.get('sees') or []) or 'what it does not say', ', '.join(search.get('does_not_see') or []) or 'what it does not say')
    if twice:
        many = max(int(made.get('writers_n') or 0), len(twice))       # (the pass program lists the first of them)
        rows.append(dict(what='the file', led=False, objects=many, body=None, verdict='not determined: a second writer', px=None, frames=None, of=res['frames'], ok=False, reach='file',
                         writers=twice[:8], shown=None, shown_px=None, shown_ok=None, shown_why=None,
                         why='%d value%s of the file %s written by more than one datablock (%s): which of them a load of the file plays is not determined by the file '
                             '(it goes with the thread count of the load); a render of it is one of several films. %s' % (
                                 many, '' if many == 1 else 's', 'is' if many == 1 else 'are',
                                 '; '.join('%s, by %s' % (name(w), ' and '.join('a %s of %s (`%s`)' % (b.get('kind'), b.get('id'), b.get('path')) for b in (w.get('by') or [])[:3]))
                                           for w in twice[:3]) + (' and %d more' % (len(twice) - 3) if len(twice) > 3 else ''), reads)))
    elif side:
        more = max(int(made.get('beside_n') or 0), len(side))
        rows.append(dict(what='the file', led=False, objects=more, body=None, verdict='a second writer of what the data leads', px=None, frames=None, of=res['frames'], ok=False, reach='file',
                         writers=side[:8], shown=None, shown_px=None, shown_ok=None, shown_why=None,
                         why='%d writer%s beside the binding of what the data leads (%s): the value in the file is not the data\'s alone. Refused as the kit\'s search lists it for the '
                             'channels of the contract (second_writers()), switched on or not: the state "the data alone" of these passes keeps such a writer, so they cannot measure what '
                             'it does. %s' % (more, '' if more == 1 else 's', '; '.join(str(w.get('text')) for w in side[:3]) + (' and %d more' % (len(side) - 3) if len(side) > 3 else ''), reads)))
    elif dark:
        some = max(int(made.get('untold_n') or 0), len(dark))
        rows.append(dict(what='the file', led=False, objects=some, body=None, verdict='cannot be told: what a writer writes', px=None, frames=None, of=res['frames'], ok=None, reach='file',
                         writers=dark[:8], shown=None, shown_px=None, shown_ok=None, shown_why=None, needs='a file of which every writer can be told: a path that ends at a value, no driver that runs Python',
                         why='of %d writer%s of the file it cannot be told what %s (%s): the file does not say what plays there. %s' % (
                             some, '' if some == 1 else 's', 'it writes' if some == 1 else 'they write',
                             '; '.join('a %s of %s (`%s`): %s' % (w.get('kind'), w.get('by'), w.get('at'), 'its path cannot be followed' if w.get('path') is None else 'its expression runs Python, on %s' % name(w))
                                       for w in dark[:3]) + (' and %d more' % (len(dark) - 3) if len(dark) > 3 else ''), reads)))
    cam, sc = res['link_a'].get('camera'), lb.get('scene') or {}
    if cam and (cam.get('led') is not False or cam.get('moves') or cam.get('ok') is False):
        # The camera's row. A camera the data leads is a named thing of the shot: it earns and owes like one. A camera no
        # channel leads has a row when the file moves it: a deviation (`beside`: what moves it), unless the contract leaves
        # the camera to its author (then the row says so and holds nothing); and when its lens, which a channel leads, is not
        # the data's in the file.
        cs = sc.get('camera') or {}
        untold = sc.get('ok') is True and cs.get('told') is False      # the standing scene is in place, the camera's motion in the pictures is not told
        crow = dict(what='camera', led=cam.get('led') is not False, objects=1, body='camera', verdict=cam['verdict'], px=cam.get('n'), frames=(cam.get('moment') or {}).get('n'),
                    of=res['frames'], ok=cam.get('ok'), why=cam.get('why'), shown='shown in its place, its motion not told' if untold else sc.get('verdict'), shown_px=sc.get('n'),
                    shown_ok=None if untold else sc.get('ok'), shown_why=cs.get('why') if untold else sc.get('why'), **(dict(reach='shot') if cam.get('ok') is False else {}),
                    **(dict(lag=cam.get('lag')) if cam.get('lag_frames') else {}), **(dict(beside=cam['beside']) if cam.get('beside') else {}),
                    **(dict(owes=True) if cam.get('owes') else {}),
                    **(dict(allowed=cam['allowed']) if cam.get('allowed') else {}))
        if crow['led'] and crow['ok'] is True and lb and crow['shown_ok'] is None and not crow.get('allowed'):
            crow['needs'] = ('a camera move that the delivered pictures can tell: one that carries the picture over %g px or more, with the standing scene found within a tenth of that '
                             'and within half a frame\'s step of where the state has it; or the camera\'s own row of the proof (the file against the data, exact)' % REACH) if untold else \
                            ('delivered pictures that show the standing scene on the camera\'s path at one lag (the proof allows the series one lag under %g frames, not each picture '
                             'its own); or the camera\'s own row of the proof (the file against the data, exact)' % LATE) if 'not at one lag' in str(crow['shown']) else \
                            'delivered pictures that show the standing scene where the state has it in every picture; or the camera\'s own row of the proof (the file against the data, exact)' \
                            if 'not in every picture' in str(crow['shown']) else 'regions of the standing scene with contrast in the delivered pictures'
        elif crow['led'] and crow['ok'] is None and not crow.get('allowed'):
            crow['needs'] = 'things that stand still in the picture to hold the camera by, or the camera\'s own row of the proof (the file against the data, exact)'
        elif crow.get('owes'):
            crow['needs'] = 'the contract\'s word on the camera: a channel that leads it, or `data.no_noise` "bound" or false (the camera is its author\'s)'
        rows.append(crow)
    led = [r for r in rows if r['led']]
    # the things the contract names, and the camera where the data leads it and the contract does not leave it to its author
    # (and a camera no channel leads that the file moves, where the contract does not say it is its author's: `owes`)
    named = [r for r in rows if not r.get('allowed') and (r.get('owes') or (r['led'] and (r['what'].startswith('target') or r['what'] == 'camera')))]
    bad = [r for r in rows if r['ok'] is False and (r['led'] or r['what'] == 'camera')]
    away = [r for r in led if r['shown_ok'] is False]
    good = [r for r in led if r['ok'] is True]
    owed = [r for r in named if r['ok'] is None]
    unshown = [r for r in named if r['ok'] is True and r['shown_ok'] is not True]      # faithful in the render, and the delivered pictures do not say so of it
    earned = [r for r in named if r['ok'] is True and r['shown_ok'] is True]
    teeth = res.get('selftest') or {}
    part = bool(shot_frames) and int(res['frames']) < int(shot_frames)
    # The passes are made with one thread count, the tree's (PASS_THREADS; the driver starts their Blender with it). Passes
    # made with another, or that do not say with which, give no verdict: a verdict is not to go with that count.
    counts = made.get('threads') or [None]
    searched = bool(made.get('searched'))                  # every load of the file searched it for a second writer
    as_tree = list(counts) == [PASS_THREADS] and searched
    # The rows whose only lack is pictures that do not tell the thing's place along its path, those pictures, and whether a
    # row of another witness binds every one of them to the render of this file (`binding`).
    only = [r for r in unshown if (r.get('shown_tell') or {}).get('only')]
    untold = sorted({int(f) for r in only for f in ((b_rows.get(r['body']) or {}).get('tell') or {}).get('frames') or []})
    unheld = [f for f in untold if binding and binding.get('frames') is not None and f not in {int(x) for x in binding['frames']}]
    held = bool(only) and bool(binding) and binding.get('ok') is True and not unheld
    if twice or side:
        ok = False
    elif not as_tree:
        ok = None
    elif bad or away or sc.get('ok') is False:
        ok = False
    elif dark or teeth.get('ok') is not True or owed or [r for r in unshown if not (held and r in only)] or not (earned or (held and only)) or part:
        ok = None
    else:
        ok = True
    # A report beside the verdict, which it does not change: what the verdict would be if, in the pictures that do not tell a
    # thing's place along its path, the thing's own row of the file against the data were taken for it (`joined`).
    joined_any = True if ok is None and only and as_tree and not (dark or teeth.get('ok') is not True or owed or part or len(only) < len(unshown)) else ok
    joined = ok if joined_any is True and ok is None and any((r.get('shown_tell') or {}).get('beyond') for r in only) else joined_any
    most = max([r['px'] or 0.0 for r in good] or [0.0])
    shown = [r for r in led if r['shown_ok'] is True]
    says = 'From render passes of the saved shot file (%d frames, %d x %d). In the render, against the same file with the data alone: %d of the %d things the data moves ' \
           'are where the data puts them (most %.3f px over the frames read; a row\'s px is of the farthest corner of the thing\'s own box, or of the middle of what is seen of it, as the row says)%s%s.' % (
               res['frames'], res['size'][0], res['size'][1], len(good), len(led), most,
               ''.join(', %s %s by %s px (%s)' % (r['what'], 'changes within itself beside the data' if r.get('within') else 'deviates', '-' if r['px'] is None else '%.2f' % r['px'],
                                                     (r['why'] or '')[:160]) for r in bad[:3]),
               (', %d could not be told (%s)' % (len([r for r in led if r['ok'] is None and not r.get('within')]), ', '.join(
                   r['what'] for r in led if r['ok'] is None and not r.get('within'))[:160]) if [r for r in led if r['ok'] is None and not r.get('within')] else '') +
               (', %d change within themselves beside the data (%s)' % (len([r for r in led if r['ok'] is None and r.get('within')]), ', '.join(
                   '%s by %.2f px' % (r['what'], r['px'] or 0.0) for r in led if r['ok'] is None and r.get('within'))[:200]) if [r for r in led if r['ok'] is None and r.get('within')] else ''))
    if lb:
        says += ' In the delivered pictures (%s of %s read%s), against a plain picture of that state: %d of %d are shown where the render has them (to %.1f px of the shift of a thing\'s picture under its outline), ' \
                'with the size and the moment of their motion inside the proof\'s limits where those can be read%s; the standing scene: %s.' % (
            sc.get('pictures', '-'), sc.get('of', '-'), '' if int(sc.get('every') or 1) == 1 else ', every %s: a single picture between them that shows another moment is not seen' % _nth(sc['every']),
            len(shown), len(led), B_TOL, ''.join(', %s: %s' % (r['what'], r['shown']) for r in away[:3]), sc.get('verdict') or 'not read')
    else:
        says += ' The delivered pictures were not held against the render (no plain picture of the state was made, or no pictures were given).'
    if teeth:
        says += ' Self-test: %s.' % (teeth.get('why') or '')
    else:
        says += ' No self-test was made (truthpass --teeth).'
    if part:
        says += ' The passes cover %d of the shot\'s %d frames.' % (res['frames'], int(shot_frames))
    head = ''
    if cam and cam.get('led') is False and cam.get('moves') and not cam.get('allowed'):
        # never silent: what the file does to a camera no channel leads comes first, where the proof's short lines show it
        head = 'THE CAMERA IS MOVED BESIDE THE DATA: no channel leads it, the file moves it%s%s; the contract does not leave it to its author. %s ' % (
            ' (%s)' % '; '.join('%s %s: %s' % (b.get('kind'), b.get('id'), ', '.join(b.get('paths') or []) or '%s curves' % b.get('curves')) for b in (cam.get('beside') or [])[:3])[:40]
            if cam.get('beside') else '', '' if cam.get('n') is None else ' and by that alone the picture over %.1f px' % cam['n'],
            'No verdict by it.' if cam.get('ok') is None else 'Not as expected.')
    elif cam and cam.get('led') is not False and cam.get('ok') is False:
        op = cam.get('optics') or {}
        head = 'THE CAMERA DEVIATES by %.1f px: %s. ' % (cam.get('n') or 0.0, (
            'the file changes the lens beside the data (%.2f to %.2f; the data alone holds %.2f), no channel gives it' % (op['lens'][0], op['lens'][1], op['held'])
            if op and (op.get('px') or {}).get('max') is not None and op['px']['max'] > res['tol'] else (cam.get('why') or '')[:160]))
    if twice:                                              # never silent, and first: the file does not say which film it is
        head = 'THE FILE IS NOT DETERMINED: A SECOND WRITER of %s%s. Not as expected (a fail of the file). ' % (
            name(twice[0]), ' and of %d more value%s' % (many - 1, '' if many == 2 else 's') if many > 1 else '') + head
    elif side:                                             # never silent, and first: what the data leads has another writer in the file
        head = 'THE FILE HAS A SECOND WRITER OF WHAT THE DATA LEADS: %s%s. Not as expected (a fail of the file). ' % (
            str(side[0].get('text'))[:200], ' and %d more' % (more - 1) if more > 1 else '') + head
    inner = sorted([r for r in rows if r.get('within')], key=lambda r: -(r['px'] or 0.0))
    if inner:                                              # the same for a thing that changes within itself beside the data
        few = inner[:2 if head else 3]
        head += 'CHANGED WITHIN, BESIDE THE DATA (own motion: the data\'s): %s%s. %s ' % (
            ', '.join('%s up to %.1f px' % (r['what'][:20], r['px'] or 0.0) for r in few), ' and %d more' % (len(inner) - len(few)) if len(inner) > len(few) else '',
            'No verdict by it.' if inner[0]['ok'] is None else 'Not as expected.')
    says = head + says
    if cam and cam.get('led') is False and cam.get('moves') and not cam.get('allowed'):
        pass
    elif cam and cam.get('ok') is None and cam.get('moves'):
        says += ' The file moves the camera and no channel leads it; the contract leaves the camera to its author (%s): nothing is held against the shot for it.' % cam.get('allowed')
    needs = None
    if ok is None and not as_tree:
        how = ', '.join('no count named' if t is None else '%d' % t for t in counts)
        says += (' NO VERDICT: the passes were made with another thread count than the tree\'s (%s; the tree makes them with %d), and no verdict goes with that count.' % (how, PASS_THREADS)
                 if list(counts) != [PASS_THREADS] else ' NO VERDICT: the passes do not say that the file was searched for a second writer.')
        needs = 'the passes made by drivers/truthrun.py (their Blender runs with %d threads, whatever the job has)' % PASS_THREADS
    elif ok is None:
        why = ('of %d writer%s of the file it cannot be told what %s (the row `the file`)' % (some, '' if some == 1 else 's', 'it writes' if some == 1 else 'they write') if dark else
               'the self-test did not show its teeth' if teeth.get('ok') is False else 'no self-test was made' if not teeth else
               'the self-test had nothing to show its teeth on (the data read late moves nothing by more than the tolerance)' if teeth.get('ok') is None else
               'beside the data, where the contract does not speak: ' + ', '.join(
                   '%s (%s)' % (r['what'], 'moved by the file, led by no channel' if r['what'] == 'camera' else 'changes within itself') for r in owed[:6]) if owed and all(r.get('owes') for r in owed) else
               'named things the data moves that could not be told: ' + ', '.join(r['what'] for r in owed[:6]) if owed else
               'the contract names no thing the data moves that these passes read: a pass is earned by named things only' if not named else
               'the delivered pictures were not held against the render: no named thing is shown there' if not lb else
               'named things that are where the data puts them in the render, of which the delivered pictures do not say so: ' + ', '.join(
                   '%s (%s)' % (r['what'], r['shown'] or 'not read') for r in unshown[:6]) if unshown else
               'no named thing the data moves could be read' if not earned else 'the passes do not cover the whole shot')
        says += ' NO VERDICT: %s.' % why
        if only and not held:                              # never silent: the pictures that do not tell, and the witness that is missing
            says += ' %d picture%s not tell where along its path a thing is (the file\'s shutter is open: %s), and %s: no pass by them and no fail.' % (
                len(untold), ' does' if len(untold) == 1 else 's do', ', '.join(r['what'] for r in only[:4]),
                'no row binds the delivered pictures to the render of this file at their own frames (the farm\'s record of what it rendered, or the same frames rendered again from the '
                'locked file; the row of the file against the data is not that witness)' if not binding else
                'the row that is to bind the delivered pictures to the render of this file (%s) %s' % (
                    binding.get('what'), 'failed' if binding.get('ok') is False else 'gave no verdict' if binding.get('ok') is not True else 'does not hold %d of them' % len(unheld)))
        needs = ('a file of which every writer can be told: a path that ends at a value, no driver that runs Python' if dark else
                 'the self-test (truthpass --teeth) on frames where the data moves things' if teeth.get('ok') is not True else
                 '; '.join(sorted({r['needs'] for r in owed + unshown if r.get('needs')})) or
                 ('the passes with a plain picture of the state (--ref) and the delivered pictures' if not lb else 'the passes of every frame of the shot' if part else
                  'a thing the contract names that the data moves'))
    if held and ok is True:                                # the witness is named in the verdict
        says += ' %d picture%s not tell where along its path a thing is (the file\'s shutter is open: %s); the delivered pictures are bound to the render of this file at their own frames by %s%s.' % (
            len(untold), ' does' if len(untold) == 1 else 's do', ', '.join(r['what'] for r in only[:4]), binding.get('what'), ' (%s)' % str(binding['why'])[:200] if binding.get('why') else '')
    out = dict(kind='truth', title='The render against the data%s' % (': ' + str(sid) if sid else ''), shot=sid, ok=ok, open=ok is None, judges=True, says=says, head=head, rows=rows,
               needs=needs, reach='file' if twice or side else 'shot' if bad else None, joined=joined, joined_any=joined_any,
               binding=dict(asked=bool(only), pictures=len(untold), what=(binding or {}).get('what'), ok=(binding or {}).get('ok'), present=bool(binding), held=held) if only else None,
               made_with=dict(threads=list(counts), tree=PASS_THREADS, **(dict(tell=meta['tell']) if meta.get('tell') else {})), file=dict(determined=False if twice else None if dark or not searched else True, searched=searched, writers=twice[:8], beside=side[:8], untold=dark[:8],
                        search=search.get('by'), sees=search.get('sees'), does_not_see=search.get('does_not_see')),
               tol=res['tol'], shown_tol=B_TOL, selftest=teeth or None, link_a=res['link_a']['verdict'], link_b=lb.get('verdict'), frames=res['frames'], size=res['size'],
               notes=res.get('notes'), seconds=res.get('seconds'), shot_frames=int(shot_frames) if shot_frames else None,
               pictures=dict(read=sc.get('pictures'), of=sc.get('of'), every=sc.get('every')) if lb else None, table=dict(cols=COLS, rows=rows))
    return out if judge else as_report(out)


def _nth(n):
    return {2: 'second', 3: 'third', 4: 'fourth', 5: 'fifth'}.get(int(n), '%dth' % int(n))


def as_report(rec):
    """The record as a report: it says what it found and judges nothing."""
    rec = dict(rec)
    if rec.get('judges'):
        head = rec.get('head') or ''                       # what the file moves beside the data stays first: the proof's short lines show the start
        rec.update(would=WORDS[rec.get('ok')], ok=None, open=False, judges=False,
                   says='%s(A report: `proof_truth` is "report", this row judges nothing; it would say "%s".) %s' % (head, WORDS[rec.get('ok')], (rec.get('says') or '')[len(head):]))
    return rec


def read(folder, sid, blend=None, data=None, judge=True, pictures=None):
    """The record that drivers/truthrun.py left for a shot (FOLDER/<SID>/truth.json), for the proof's report. It is
    taken only when it was made of the shot file, the data and the delivered pictures the proof reads (their sha256
    are in it; pictures: {frame: file}). A record that is not there, or of other bytes, is said so: no verdict, and
    with judge=True one that is owed."""
    title = 'The render against the data: %s' % sid
    none = lambda why: dict(kind='truth', title=title, shot=sid, ok=None, open=bool(judge), judges=bool(judge), rows=[], says=why,
                            needs='the passes of this shot file (drivers/truthrun.py RUN, in a job with a GPU)')
    path = Path(folder) / str(sid) / 'truth.json' if folder else None
    if path is None or not path.is_file():
        return none('The render passes of this shot are not there (RUN/truth/%s/truth.json): `python3 drivers/truthrun.py RUN`, in a job with a GPU, makes them.' % sid)
    try:
        rec = json.loads(path.read_text())
    except ValueError as e:
        return none('The record of the render passes could not be read: %r.' % (e,))
    if not isinstance(rec, dict) or rec.get('kind') != 'truth' or not isinstance(rec.get('rows'), list):
        return none('The record of the render passes is not one (RUN/truth/%s/truth.json).' % sid)
    if blend and rec.get('file_sha256') != digest(blend):
        return none('The render passes were made of another shot file than the one this proof reads: they are not used.')
    if data and rec.get('data_sha256') != digest(Path(data) / 'channels.npz'):
        return none('The render passes were made with other data than this proof reads: they are not used.')
    if pictures and rec.get('pictures_sha256'):
        mine = {int(f): pictures.get(int(f)) for f in rec.get('pictures_frames') or []}
        if not all(mine.values()) or digest_pictures(mine) != rec['pictures_sha256']:
            return none('The render passes were held against other delivered pictures than this proof reads (rendered again since?): they are not used.')
    rec['table'] = dict(cols=COLS, rows=rec['rows'])
    return rec if judge else as_report(rec)


def _led(r):
    return bool(r.get('led')) if 'led' in r else r.get('agreement') is not None


def shot_rule(passed, owed, failed, camera_ok=None):
    """The one rule of a shot's verdict over its rows. passed: the rows of the things the contract names (and the
    data moves) that passed; owed: those that are not told; failed: every row that failed, named or not. Not as
    expected (False) when anything failed or the camera's own finding is bad; as expected (True) when every named
    thing passed and there is at least one: a pass is earned, never left over; else no verdict (None)."""
    return False if failed or camera_ok is False else True if passed and not owed else None


def camera_once(camera, tr):
    """One statement on a camera the file moves beside the data. The proof's own camera record (kit/proofs.py
    camera_result()) calls a steady move beside the data a report, with no verdict; the truth record's camera row
    holds the same move against the data alone (deviates, by so many px, with what moves it) or says that the
    contract owes its word on it. Where the truth record judges and the camera record has no verdict, the camera
    record takes the truth row's finding and says which record it comes from; it fails only where that row fails.
    A camera record that has a verdict is never changed. Returns the camera record."""
    tc = next((r for r in tr.get('rows') or [] if r.get('what') == 'camera'), None) if isinstance(tr, dict) else None
    if not isinstance(camera, dict) or not isinstance(tc, dict) or not tr.get('judges') or camera.get('ok') is not None:
        return camera
    if tc.get('ok') is not False and not tc.get('owes'):
        return camera
    camera['truth'] = dict(verdict=tc.get('verdict'), px=tc.get('px'), beside=tc.get('beside'), ok=tc.get('ok'))
    camera['says'] = 'The one statement on this camera is the row "The render against the data" of this shot: %s%s%s. What this record reads as a move beside the data ' \
                     'is that move; it is judged there, from the render passes, not here. %s' % (
        tc.get('verdict') or '-', '' if tc.get('px') is None else ' (%.1f px in the picture)' % tc['px'],
        '' if tc.get('ok') is False else ': no verdict, the contract owes its word on the camera', camera.get('says') or '')
    if tc.get('ok') is False:
        camera.update(ok=False, open=False)
    return camera


def compose(pic, tr):
    """The picture's record of a shot (kit/proofs.py picture(), or the row made as exposed) with the truth record of
    the same shot. Two questions stay two: the truth record says whether each thing is in the render where the data
    puts it; the picture's row says whether the delivered picture moves as the data says. What this changes, and
    only when the truth record judges and the picture's row is without a verdict:

      a row of a thing the contract names and the data moves that the picture's row could not judge (`ok` None) is
      settled when the truth row of the same name is faithful AND the delivered pictures show the thing where that
      render has it, its motion read inside the limits: `settled` on the row.

    The shot's verdict is then made by one rule: not as expected when any region failed (named or not) or the
    camera's own finding is bad; as expected when every thing the contract names that the data moves has a row
    that passed, by the picture's own reading or settled here, and there is at least one; else no verdict, the
    named things that are still not told in `owed_after`. A region that is no named thing earns nothing and blocks
    nothing; it can fail the shot. A truth record that does not itself say "as expected" makes no pass here: the
    rows it settles stay settled, the row gets no verdict from them, and what the record holds against the shot
    (or still owes) is named in `owed_after` as "the render: ...".

    A row that has a verdict is never changed: "not as expected" stays, and where the passes say faithful and shown
    the row says that the two disagree. Regions that are no named thing are not settled here. Returns pic."""
    if not isinstance(pic, dict) or not isinstance(tr, dict) or not isinstance(pic.get('rows'), list) or not isinstance(tr.get('rows'), list):
        return pic
    by = {r.get('what'): r for r in tr['rows']}
    settled, apart = [], []
    for r in pic['rows']:
        t = by.get(r.get('what'))
        if t is None or not str(r.get('what') or '').startswith('target'):
            continue
        r['truth'] = '%s%s%s' % (t.get('verdict') or '-', '' if t.get('px') is None else ' (%.3f px, %s frames)' % (t['px'], t.get('frames')),
                                 '' if not t.get('shown') else '; delivered: ' + t['shown'] + ('' if t.get('shown_px') is None else ' (%.2f px)' % t['shown_px']))
        if not tr.get('judges'):
            continue
        fine = t.get('ok') is True and t.get('shown_ok') is True
        if fine and _led(r) and r.get('ok') is None:
            r['settled'] = dict(by='truth', px=t.get('px'), frames=t.get('frames'), shown_px=t.get('shown_px'))
            settled.append(r)
        elif fine and r.get('ok') is False:
            apart.append(r)
    if isinstance(pic.get('table'), dict) and not any(k == 'truth' for k, _h in pic['table'].get('cols') or []):
        pic['table']['cols'] = list(pic['table']['cols']) + [('truth', 'the render passes say')]
    if not tr.get('judges'):
        return pic
    if apart:
        pic['says'] = (pic.get('says') or '') + ' The render passes disagree on %s: there the thing is where the data puts it in the render, and the delivered pictures show it ' \
                                                'where the render has it; this row\'s finding stands.' % ', '.join(r['what'] for r in apart[:4])
    pic['settled'] = len(settled)
    if not settled or pic.get('ok') is not None or pic.get('not_checked'):
        return pic
    rows = pic['rows']
    named = [r for r in rows if _led(r) and str(r.get('what') or '').startswith('target')]
    passed = [r for r in named if r.get('ok') is True or r.get('settled')]
    other = [r for r in rows if r.get('ok') is False]
    owed = [r for r in named if r.get('ok') is None and not r.get('settled')]
    cam = pic.get('camera') if isinstance(pic.get('camera'), dict) else {}
    tc = by.get('camera')
    if isinstance(tc, dict) and not tc.get('allowed') and (tc.get('led') or tc.get('owes')):
        # The camera is a thing of this shot (the data leads it, or the file moves it beside the data). The pass is withheld
        # where the passes found it away, and where they could not tell it or the delivered pictures do not show its motion,
        # unless this row's own exact finding (the file against the data, no picture in it) says the data alone moves it.
        fine = tc.get('ok') is True and tc.get('shown_ok') is True
        exact = cam.get('verdict') == 'moved by the data alone'
        if tc.get('ok') is False or not (fine or exact):
            owed = owed + [dict(what='camera')]
    if tr.get('ok') is not True:
        # The record itself does not say "as expected": a thing in it deviates or is shown otherwise, or it owes something.
        # Its settled rows make no pass of this row; what it says is said once, by the record.
        held = [t['what'] for t in tr['rows'] if t.get('ok') is False or t.get('shown_ok') is False]
        owed = owed + [dict(what='the render: ' + (', '.join(held[:4]) if held else 'no verdict'))]
    ok = shot_rule(passed, owed, other, cam.get('ok'))
    pic.update(ok=ok, open=ok is None and bool(pic.get('open', True)), owed_after=[r['what'] for r in owed])
    pic['says'] = (pic.get('says') or '') + ' With the render passes: %d named thing(s) this row could not judge are settled there (%s): in the render where the data puts them, ' \
                                            'and shown there in the delivered pictures. %s' % (
        len(settled), ', '.join(r['what'] for r in settled[:6]),
        'The shot: as expected (every one of the %d things the contract names that the data moves has a row that passed: %d by this row, %d by the passes; no region failed).' % (
            len(named), len(passed) - len(settled), len(settled)) if ok else
        'The shot: not as expected (%s).' % ', '.join(str(r.get('what')) for r in other[:6]) if ok is False else
        'The shot stays without a verdict: still not told: %s.' % ', '.join(r['what'] for r in owed[:6]))
    return pic


def both(pic, tr):
    """The shot's verdict from the two records, in words: (ok, sentence). Both questions answered, or the open one named."""
    a, b = (tr or {}).get('ok'), (pic or {}).get('ok')
    if (tr or {}).get('judges') is False:
        a = None
    if a is False or b is False:
        return False, 'not as expected: %s' % '; '.join(x for x in ('the render against the data' if a is False else '', 'the picture against the data' if b is False else '') if x)
    if a is True and b is True:
        return True, 'as expected: in the render every thing is where the data puts it, and the delivered picture moves as the data says'
    return None, 'no verdict: %s' % '; '.join(x for x in ('the render against the data is open' if a is None else 'the render is as the data says',
                                                         'the picture against the data is open' if b is None else 'the delivered picture moves as the data says') if x)


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(prog='truth.py', description='The verdict of the render passes of one shot (kit/truthpass.py), and its record for the proof.')
    sub = ap.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('verdict', help='the two links of one shot from the passes in DIR; writes verdict.json, TRUTH.md, truth.json')
    a.add_argument('gt')
    a.add_argument('--pictures', help='a pattern with %%d for the picture\'s number')
    a.add_argument('--pictures-json', help='a file {frame: picture}')
    a.add_argument('--offset', type=int, default=0, help='picture number = frame + offset')
    a.add_argument('--out')
    a.add_argument('--tol', type=float, default=TOL)
    a.add_argument('--jobs', type=int, default=1)
    a.add_argument('--label', default='')
    a.add_argument('--shot')
    a.add_argument('--blend', help='the shot file the passes were made of (its sha256 goes into the record)')
    a.add_argument('--data', help='the data folder the passes were made with')
    a.add_argument('--report', action='store_true', help='the record judges nothing')
    a.add_argument('--most', type=int, default=0, help='pictures read at most, evenly spread (default 0: every picture)')
    a.add_argument('--shot-frames', type=int, help='the frames of the whole shot (a record of fewer gives no pass)')
    a.add_argument('--ffmpeg', default=os.environ.get('SITE_FFMPEG') or os.environ.get('FF'))
    c = sub.add_parser('compose', help='a proof.json with the truth records of its shots: what the picture\'s rows and the shots come to (prints; writes nothing unless --out)')
    c.add_argument('proof')
    c.add_argument('truth', nargs='+', help='truth.json of the shots')
    c.add_argument('--out')
    o = ap.parse_args(argv)
    if o.cmd == 'verdict':
        G = load(o.gt)
        pics = None
        if o.pictures_json:
            pics = {int(k): v for k, v in json.loads(Path(o.pictures_json).read_text()).items()}
        elif o.pictures:
            pics = {int(f): o.pictures % (int(f) + o.offset) for f in G['frames'] if os.path.isfile(o.pictures % (int(f) + o.offset))}
        res = run(o.gt, pics, o.ffmpeg, o.tol, o.label, o.out, G=G, jobs=o.jobs, most=o.most)
        rec = record(res, G['meta'], o.shot or G['meta'].get('shot'), judge=not o.report, shot_frames=o.shot_frames)
        rec.update(file_sha256=digest(o.blend or G['meta']['blend']), data_sha256=digest(Path(o.data) / 'channels.npz') if o.data else None, made=time.time(),
                   pictures_sha256=digest_pictures(pics), pictures_frames=sorted(pics) if pics else None)
        out = Path(o.out or Path(o.gt) / 'verdict')
        (out / 'truth.json').write_text(json.dumps({k: v for k, v in rec.items() if k != 'table'}, indent=1) + '\n')
        print(rec['title'], '->', WORDS[rec['ok']] if rec.get('judges') else 'a report (would say: %s)' % rec.get('would'))
        print(rec['says'])
        return 0
    proof = json.loads(Path(o.proof).read_text())
    trs = {}
    for p in o.truth:
        t = json.loads(Path(p).read_text())
        trs[str(t.get('shot'))] = t
    for r in proof.get('results') or []:
        if r.get('kind') != 'picture' or str(r.get('shot') or r.get('name')) not in trs:
            continue
        t = trs[str(r.get('shot') or r.get('name'))]
        before = WORDS[r.get('ok')] if r.get('ok') is not None or r.get('open') else 'not judged'
        compose(r, t)
        ok, words = both(r, t)
        print('%s: the picture\'s row %s -> %s (settled %s, still owed %s); the render: %s; the shot: %s' % (
            r.get('title'), before, WORDS[r.get('ok')], r.get('settled', 0), r.get('owed_after', '-'), WORDS[t.get('ok')], words))
        r['shot_verdict'] = dict(ok=ok, says=words)
    if o.out:
        Path(o.out).write_text(json.dumps(proof, indent=1) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
