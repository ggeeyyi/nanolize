# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""What a picture can show of a motion: the evidence behind a verdict of "The picture against the data".

kit/proofs.py picture() measures how a box of the frame moves from one rendered frame to the next and holds that
against the step the data predicts. Whether these frames CAN show that step is another question; this file answers
it for each region and each pair of frames, before the verdict is believed, from three sides:

  the thing     where the track puts the region's points: inside the frame, inside the box that was made for the
                thing, a step the box can read, in front of whatever else is there; and whether the points of the
                region move alike (one step describes the box) and how much of the box the thing fills
  the picture   how fine a step this content can show at all, whoever reads it: the bound that the contrast in the
                box and the noise between two frames set (bound)
  the reader    what the check's reader returns for exactly the predicted steps painted on these very frames
                (painted), and whether a second reader built another way reads the frames alike (second)

Evidence(...) gathers them for a shot; its gate() leaves a region's verdict as the check gave it, or replaces it by
"cannot be told from this picture" with the reasons (`why`) and what would show it instead (`ask`). No limit of the
check is changed and none is added by taste: every number below is one of the check's own (SAME, GAIN, FOLLOWS,
LATE, the least count of pairs) or follows from how a shift is read in a box. A region that cannot be told has
ok = None, which the shot's verdict treats as "not confirmed" (it stays open, as loud as a failure): it is never
a pass.

Nothing here is used unless picture() is called with evidence=True (config `proof_evidence`, off by default).
Numpy only. Nothing here is about any film, any kind of thing or any kind of motion.

The numbers (measured on small samples; docs/PROOF.md "What the picture can show"):
  REACH  a step read by correlation in a box is known up to whole box sides: beyond half a side the nearer copy
         wins. Measured: right at 0.37 of the side, wrong in a quarter to a third of the pairs at 0.5, in all at 0.83.
  MAJOR  of two motions in one box a reader returns the one that holds more of the box: a thing must hold more
         than half of what is compared. Measured in a box that stands still: a thing with a texture of its own on
         37 % of the box was read right, on 13 % at 0.25 to 0.9 of its step, a plain shaded one on 37 % at 0.35.
  need() a right film read with a noise of s px a step against a predicted motion of p px rms agrees with it to
         1 / (1 + s^2 / (2 p^2)); for the check's SAME (0.9) that asks p >= 2.12 s. Below it a right film cannot
         reach "goes with the data", so nothing else may be concluded either.
  ALIKE  the size is judged to a tenth (GAIN): the points of a region must move alike to a tenth of their step.
"""
import numpy as np

PAIRS = 8                              # pairs of neighbouring frames a comparison is made of, at least (proofs.picture)
REACH = 0.5                            # of the box's side: the longest step a box can read
MAJOR = 0.5                            # of what is compared: the share a thing must hold
QUANT = (1.0 / 255.0) ** 2 / 12.0      # the variance that rounding to 8 bit leaves in a picture as read
PAINTED = 48                           # pairs on which the reader is tried on painted steps
SIZES = (0.02, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 4.0)      # px a step: the made-up steps the reader's limit is looked for with
TRIALS = 6                             # pairs of frames each size is tried on
SOFT = 1.0                             # px: the second reader looks at the frames a little softened
BAND = 3.0                             # standard errors of the size read: a pass has the size with this band inside the limits, a failure by the size has it beyond one

CANNOT = 'cannot be told from this picture'
WHY = dict(
    few='too few pairs of frames in which the picture can show this region\'s thing',
    left='the thing is outside the box that looks at it',
    out='the thing is outside the frame',
    far='the step is longer than a box of this size can read',
    hidden='the thing is behind something else',
    small='the thing fills too little of its box: the box mostly shows something else',
    apart='the points of the region do not move alike: one step does not describe the box',
    below='the predicted motion is finer than this content and this noise can show',
    reader='the check\'s reader does not return these steps even from a copy of the frames moved by exactly them',
    under='the predicted motion is under the least step this reader returns rightly on these frames (made-up steps)',
    readers='two readers of the same frames do not agree on what the check judges',
    band='the size read is not known finely enough for a verdict: with its band (three standard errors) it lies neither wholly inside the limits nor wholly beyond one of them',
    empty='the box holds no pixel of the picture as it is read',
)
ASK = dict(
    few='a longer stretch of frames in which the thing is in view, or the stretch where it moves most',
    left='a box that travels with the thing\'s predicted place and lies inside its outline, or an id pass of the thing (its coverage gives the middle to a few hundredths of a pixel)',
    out='the frames in which the thing is in the picture; none: the picture says nothing of it',
    far='a box that travels with the predicted place (what is left to read is small), or a larger box where the thing fills it',
    hidden='the frames in which it is in view, or an id pass of the thing rendered alone',
    small='a box inside the thing\'s outline that travels with it, a closer view of it (a border render: the map to the frame is exact), or an id pass',
    apart='smaller boxes (one per thing or per depth), or the points compared one by one',
    below='a closer or larger view of the same frames (border render at a higher resolution), the stretch where the motion is largest, or the data compared with the file alone',
    reader='a reader that is run until it stops changing and that weighs the picture\'s content; until then the size and the time read here prove nothing',
    under='the same as for a reader that fails on painted steps; or the stretch of the shot where the motion is above the limit',
    readers='frames whose noise is new in every frame (a seed that follows the frame), or a reader that weighs the picture\'s content: something stands still on the screen in this box or the reader has not settled',
    band='more pairs of frames in which the thing moves, or the stretch of the shot where it moves most',
    empty='a larger box, or the picture read at a larger size',
)


def need(same):
    """How many times its own noise a predicted motion must be for a right film to agree with it by `same`."""
    return float(np.sqrt(same / (2.0 * (1.0 - same))))


# ---------------------------------------------------------------- pictures
def _blur(a, s):
    if not s or not a.size:
        return a
    r = max(1, int(3 * s + 0.5))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / float(s)) ** 2)
    k /= k.sum()
    h, w = a.shape
    p = np.pad(a, ((r, r), (0, 0)), mode='edge')
    a = sum(k[i] * p[i:i + h] for i in range(2 * r + 1))
    p = np.pad(a, ((0, 0), (r, r)), mode='edge')
    return sum(k[i] * p[:, i:i + w] for i in range(2 * r + 1))


def moved(a, dx, dy, pad=16):
    """The picture a with its content moved by (dx, dy) px, to the right and down, between the pixels by its Fourier
    series. The picture is first carried on beyond its edges (mirrored, and faded to its mean so that the two
    sides meet), so nothing rings; what comes in at an edge is not the picture (callers leave a margin as wide as
    the move). pad=0: the picture is taken as one that repeats."""
    a = np.asarray(a, np.float64)
    p = np.pad(a, pad, mode='reflect') if pad else a
    h, w = p.shape
    if pad:
        ramp = 0.5 - 0.5 * np.cos(np.pi * (np.arange(pad) + 0.5) / pad)
        wy, wx = np.ones(h), np.ones(w)
        wy[:pad], wy[h - pad:], wx[:pad], wx[w - pad:] = ramp, ramp[::-1], ramp, ramp[::-1]
        mean = a.mean()
        p = mean + (p - mean) * wy[:, None] * wx[None, :]
    ky, kx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None, :]
    out = np.fft.irfft2(np.fft.rfft2(p) * np.exp(-2j * np.pi * (kx * dx + ky * dy)), s=(h, w))
    return out[pad:h - pad, pad:w - pad] if pad else out


def _fit(a, b, dx, dy):
    """b moved back by (dx, dy) against a, away from the edges: (what is left to move (2,), G the 2 x 2 sums of the
    gradients, the rest after that move, the count of pixels, the move that was taken out), or None where the box is
    too small for the move. Whole pixels are taken out by cutting (exact), the part between the pixels by the
    picture's Fourier series (moved()); eight pixels at every edge are left out, where that series is not the
    picture. The differences between neighbours that stand for the gradients are a little short of them, so one
    call returns a little too much of what is left: second() calls again until nothing is left."""
    if not np.isfinite(dx + dy):
        return None
    ix, iy = int(np.round(dx)), int(np.round(dy))
    fx, fy = dx - ix, dy - iy
    h, w = a.shape
    m = 8
    if min(h - abs(iy), w - abs(ix)) - 2 * m < 10:         # also a move as large as the box or larger: nothing of a is left in b to read
        return None
    A = a[max(0, -iy):h - max(0, iy), max(0, -ix):w - max(0, ix)]
    B = b[max(0, iy):h - max(0, -iy), max(0, ix):w - max(0, -ix)]
    if fx or fy:
        B = moved(B, -fx, -fy)
    A, B = A[m:A.shape[0] - m, m:A.shape[1] - m], B[m:B.shape[0] - m, m:B.shape[1] - m]
    mean = 0.5 * (A + B)
    gx, gy = 0.5 * (mean[1:-1, 2:] - mean[1:-1, :-2]), 0.5 * (mean[2:, 1:-1] - mean[:-2, 1:-1])
    e = (B - A)[1:-1, 1:-1]
    e = e - e.mean()                                       # a change of brightness is not a move
    G = np.array([[(gx * gx).sum(), (gx * gy).sum()], [(gx * gy).sum(), (gy * gy).sum()]])
    if G[0, 0] <= 0 or G[1, 1] <= 0 or np.linalg.det(G) <= 1e-9 * G[0, 0] * G[1, 1]:
        return None
    d = -np.linalg.solve(G, np.array([(gx * e).sum(), (gy * e).sum()]))
    return d, G, e + d[0] * gx + d[1] * gy, e.size, (ix + fx, iy + fy)


def second(a, b, start=(0.0, 0.0), rounds=4, soft=SOFT):
    """How far the content moved from a to b, read another way than proofs.shift(): least squares on the picture's
    gradients, so every place votes with its contrast (phase correlation gives every spatial frequency one vote, the
    weak ones too). It starts from `start` (the first reader's answer) and is good for what is left within about a
    pixel of it. (dx, dy) px, to the right and down; nan where the box holds nothing to read."""
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    if not a.size or a.shape != b.shape:                   # a box without a pixel has nothing to read
        return float('nan'), float('nan')
    a, b = _blur(a, soft), _blur(b, soft)
    dx, dy = float(start[0]), float(start[1])
    for _ in range(int(rounds)):
        got = _fit(a, b, dx, dy)
        if got is None:
            return float('nan'), float('nan')
        dx, dy = got[4][0] + float(got[0][0]), got[4][1] + float(got[0][1])
    return dx, dy


def bound(a, b, step):
    """How fine a step from a to b this content can show, whoever reads it: the least standard deviation of an
    unbiased reading of the step between two pictures that carry the same content and each its own noise,
    sqrt(2) * noise / sqrt(sum of squared gradients) on each axis (the full 2 x 2 form is used: a box with edges
    in one direction only says nothing along them). The noise is what is left between the two pictures once the
    step is taken out, never less than what rounding to 8 bit leaves; the gradients are those of the content alone
    (the noise's own are taken off). Returns (sx, sy, noise): px, px, grey levels of 0..1; inf where the content
    does not stand out of the noise. What stands still on the screen in both pictures counts as content here: it
    makes a reader wrong, not unsure, and that is what painted() and second() are for."""
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    got = _fit(a, b, float(step[0]), float(step[1]))
    if got is None:
        return float('inf'), float('inf'), float('nan')
    _d, G, rest, n, _out = got
    var = max(float((rest * rest).mean()) / 2.0, QUANT)    # of one picture
    own = n * var / 4.0                                    # the gradients of the pair's mean carry var / 4 of noise each
    G = G - np.eye(2) * own
    if np.linalg.eigvalsh(G)[0] <= 7.5 * np.sqrt(2.0 / n) * own:      # not out of the noise's own gradients by five of their standard errors
        return float('inf'), float('inf'), float(np.sqrt(var))
    cov = 2.0 * var * np.linalg.inv(G)
    return float(np.sqrt(cov[0, 0])), float(np.sqrt(cov[1, 1])), float(np.sqrt(var))


def painted(frame, box, step, shift):
    """What the reader `shift` returns for a known step: the box of one frame against the same frame with its
    content moved by exactly `step` px. Nothing else is in the way (no noise that changes, nothing that stands
    still, nothing that crosses), so this is the most the reader can confirm on this content. box: x0, y0, x1, y1 px."""
    x0, y0, x1, y1 = box
    m = int(np.ceil(max(abs(step[0]), abs(step[1])))) + 24
    h, w = frame.shape
    X0, Y0, X1, Y1 = max(0, x0 - m), max(0, y0 - m), min(w, x1 + m), min(h, y1 + m)
    part = np.asarray(frame[Y0:Y1, X0:X1], np.float64)
    other = moved(part, float(step[0]), float(step[1]), pad=min(16, min(part.shape) - 1))
    dx, dy, _peak = shift(part[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0], other[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0])
    return float(dx), float(dy)


def resolve(pairs, box, shift, gain_band, same, sizes=SIZES, seed=0):
    """The least step the reader `shift` returns rightly in this box of these frames, looked for with made-up steps:
    for each size, the second frame of each pair is moved by a step of that size in a direction drawn at random and
    read against the first; what the reader adds to its reading of the untouched pair is its answer to the made-up
    step. The frames' own bit depth, softness, noise from frame to frame and the box's size are all in it; what
    stands still on the screen moves with the made-up step and is NOT in it (second() is for that).
    pairs: [(a, b, m)] whole grey frames that follow each other and the reader's reading m = (dx, dy) of the box
    in them; box: x0, y0, x1, y1 px. Returns {sizes: [{size, gain, agreement, noise, ok}], limit}: gain = answer /
    made-up step by least squares, agreement = 2 a.b / (a.a + b.b), noise = rms of answer - gain x step (px), ok =
    the check's own rule for "goes with the data" (agreement >= same, gain inside gain_band); limit = the least
    size from which every larger size tried is ok (None: not even the largest)."""
    x0, y0, x1, y1 = box
    rng = np.random.default_rng(seed)
    rows = []
    for size in sizes:
        if size >= REACH * min(x1 - x0, y1 - y0):
            break
        made, got = [], []
        for a, b, m in pairs:
            ang = rng.uniform(0, 2 * np.pi)
            d = (size * np.cos(ang), size * np.sin(ang))
            mg = int(np.ceil(size)) + 24
            h, w = b.shape
            X0, Y0, X1, Y1 = max(0, x0 - mg), max(0, y0 - mg), min(w, x1 + mg), min(h, y1 + mg)
            part = np.asarray(b[Y0:Y1, X0:X1], np.float64)
            other = moved(part, d[0], d[1], pad=min(16, min(part.shape) - 1))[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0]
            r = shift(np.asarray(a[y0:y1, x0:x1], np.float64), other)
            made.append(d)
            got.append((r[0] - m[0], r[1] - m[1]))
        made, got = np.array(made).ravel(), np.array(got).ravel()
        if not len(made) or not np.isfinite(got).all():
            continue
        gain = float((got * made).sum() / (made * made).sum())
        agr = float(2 * (got * made).sum() / ((got * got).sum() + (made * made).sum()))
        rows.append(dict(size=float(size), gain=gain, agreement=agr, pairs=len(made) // 2, noise=float(np.sqrt(((got - gain * made) ** 2).mean())),
                         ok=bool(agr >= same and gain_band[0] <= gain <= gain_band[1])))
    limit = None
    for r in reversed(rows):
        if not r['ok']:
            break
        limit = r['size']
    return dict(sizes=rows, limit=limit)


# ---------------------------------------------------------------- the track
def track_side(reg, size, frames_at):
    """What the track alone says of each pair of frames of a region. reg: a region of the track (box in shares of
    the frame; `data`: its place at each frame in px of `size`, or None; `things`; `what`; and, where the tracker
    wrote it (kit/prooftrack.py --see), `see`: {hid: at each frame the share of its points behind something,
    spread: for each frame after the first how far the points' steps lie from their median step, px}).
    frames_at: [(index of the first frame of the pair in the track, of the second)]. Returns {can: (pairs,) bool,
    and the reason each pair fails for: left, out, far, hidden (bool arrays); cover: the share of the box's rays
    that met the named thing itself at the middle frame (things whose name begins with the part the contract
    names), None for a region that names none; spread, step: (pairs,) px}."""
    W, H = float(size[0]), float(size[1])
    x0, y0, x1, y1 = [float(v) for v in reg['box']]
    bx0, by0, bx1, by1 = x0 * W, y0 * H, x1 * W, y1 * H
    named = str(reg.get('what') or '').startswith('target ') and not str(reg.get('what')).startswith('target box')
    path, see = reg.get('data') or [], reg.get('see') or {}
    n = len(frames_at)
    out = {k: np.zeros(n, bool) for k in ('left', 'out', 'far', 'hidden')}
    step, spread = np.full(n, np.nan), np.full(n, np.nan)
    known = np.zeros(n, bool)
    for j, (i0, i1) in enumerate(frames_at):
        p0, p1 = (path[i0] if i0 < len(path) else None), (path[i1] if i1 < len(path) else None)
        if p0 is None or p1 is None:
            continue
        known[j] = True
        p = np.array([p0, p1], np.float64)
        out['out'][j] = bool((p[:, 0] < 0).any() or (p[:, 0] > W).any() or (p[:, 1] < 0).any() or (p[:, 1] > H).any())
        if named:
            out['left'][j] = bool((p[:, 0] < bx0).any() or (p[:, 0] > bx1).any() or (p[:, 1] < by0).any() or (p[:, 1] > by1).any())
        d = np.abs(p[1] - p[0])
        step[j] = float(np.hypot(d[0], d[1]))
        out['far'][j] = bool(d[0] >= REACH * (bx1 - bx0) or d[1] >= REACH * (by1 - by0))
        hid = see.get('hid')
        if isinstance(hid, list) and i1 < len(hid) and hid[i0] is not None and hid[i1] is not None:
            out['hidden'][j] = bool(max(hid[i0], hid[i1]) > MAJOR)
        sp = see.get('spread')
        if isinstance(sp, list) and i1 < len(sp) and i1 == i0 + 1 and sp[i1] is not None:
            spread[j] = float(sp[i1])
    things = reg.get('things') or {}
    rays = int(reg.get('rays') or 25)
    # of the box's rays, those that met the named thing itself: a box whose rays all met other things (a ring seen through, a
    # volume, a thing looked through) is listed with those other things and shows nothing of the one it is named after
    part = str(reg.get('what') or '')[len('target '):]
    cover = (sum(int(v) for k, v in things.items() if str(k).startswith(part)) / float(rays)) if named and things else None
    can = known & ~(out['left'] | out['out'] | out['far'] | out['hidden'])
    return dict(can=can, known=known, cover=cover, step=step, spread=spread, named=named, **out)


# ---------------------------------------------------------------- a shot
class Evidence:
    """The evidence of one shot's frames. files: the pictures in order (as proofs.measure() got them); pairs: the
    indices i of the neighbours (i, i + 1) in them; frames_at: for each of those the two frames' indices in the
    track; moves: what proofs.measure() returned; steps(ri): the predicted steps of region ri for those pairs, px of
    the pictures as read; P: the module proofs (its reader, its limits)."""

    def __init__(self, files, pairs, frames_at, track, moves, steps, P, width=960, ffmpeg=None, floor=0.02, log=None):
        self.P, self.track, self.pairs, self.floor = P, track, list(pairs), floor
        regs = track['regions']
        self.side = [track_side(r, track['size'], frames_at) for r in regs]
        self.steps = [np.asarray(steps(ri), np.float64).reshape(-1, 2) for ri in range(len(regs))]
        n = len(self.pairs)
        self.second = np.full((n, len(regs), 2), np.nan)
        self.sigma = np.full((n, len(regs), 2), np.nan)
        self.paint = np.full((n, len(regs), 2), np.nan)
        self.limit, self.empty = {}, set()
        led = [ri for ri in range(len(regs)) if np.isfinite(self.steps[ri]).all(axis=1).sum() >= 6
               and max(np.nanstd(self.steps[ri][:, 0]), np.nanstd(self.steps[ri][:, 1])) >= floor]
        self.led = led
        if not led or not n:
            return
        try_at = set(np.unique(np.linspace(0, n - 1, min(n, PAINTED)).astype(int)).tolist())
        keep_at = set(np.unique(np.linspace(0, n - 1, min(n, TRIALS)).astype(int)).tolist())
        kept = []
        ff = P.telemetry.find_ffmpeg(ffmpeg)
        prev, prev_i = None, None
        pixels = set()
        for j, i in enumerate(self.pairs):
            a = prev if prev_i == i else P.read_gray(files[i], width, ff)
            b = P.read_gray(files[i + 1], width, ff)
            prev, prev_i = b, i + 1
            if a.shape != b.shape:
                continue
            if j in keep_at:
                kept.append((a, b, i))
            for ri in led:
                x0, y0, x1, y1 = P._box_px(regs[ri]['box'], a.shape[1], a.shape[0])
                A, B = a[y0:y1, x0:x1], b[y0:y1, x0:x1]
                if not A.size:                             # no pixel to read in this pair (a picture that could not be read, a box off it)
                    continue
                pixels.add(ri)
                m = moves[i, ri, :2]
                if np.isfinite(m).all():
                    s = second(A, B, m)
                    self.second[j, ri] = s
                    if np.isfinite(s).all():
                        self.sigma[j, ri] = bound(A, B, s)[:2]
                p = self.steps[ri][j]
                if j in try_at and np.isfinite(p).all():
                    self.paint[j, ri] = painted(a, (x0, y0, x1, y1), p, P.shift)
        self.empty = set(led) - pixels                     # regions whose box held no pixel in any pair: no reader was asked, the gate says so
        for ri in led:
            got = [(a, b, moves[i, ri, :2]) for a, b, i in kept if np.isfinite(moves[i, ri, :2]).all() and a.size]
            if got and ri not in self.empty:
                self.limit[ri] = resolve(got, P._box_px(regs[ri]['box'], got[0][0].shape[1], got[0][0].shape[0]), P.shift, P.GAIN, P.SAME)

    def mask(self, ri, meas, slot_of):
        """The measured steps of region ri with the pairs in which the picture cannot show its thing taken out.
        meas: (slots, 2); slot_of: the slot of each pair."""
        out = np.array(meas, np.float64)
        for j, s in enumerate(slot_of):
            if not self.side[ri]['can'][j] and self.side[ri]['known'][j]:
                out[s] = np.nan
        return out

    def gate(self, ri, verdict, ok, cd, exact, slot_of, max_lag=3, band=None, sized=False):
        """The verdict of region ri as the check gave it (on the pairs that can show the thing), or CANNOT. cd: the
        comparison the verdict came from; exact: the verdict rests on the file's path against the data's, which
        no picture enters (it always stands); band: the standard error of the size in cd (proofs.size_band);
        sized: the verdict is a failure by the size alone ("the data's motion at another size"). A size is a
        verdict only with its band, BAND standard errors to either side: wholly inside the limits for a pass,
        wholly beyond one of them for a failure by the size. Returns (verdict, ok, what to add to the row; `led`:
        the data moves this region's thing)."""
        P, side = self.P, self.side[ri]
        n, slots = len(self.pairs), (max(slot_of) + 1 if len(slot_of) else 0)
        can = side['can']
        ev = dict(pairs=int(can.sum()), of=int(side['known'].sum()), cover=side['cover'])
        for k in ('left', 'out', 'far', 'hidden'):
            ev[k] = float(side[k][side['known']].mean()) if side['known'].any() else None
        if ri not in self.led:
            return verdict, ok, dict(evidence=ev, why='', ask='', led=False)
        why = []
        if ri in self.empty:
            why.append('empty')
        if ev['pairs'] < PAIRS:
            why.append('few')
            why += [k for k in ('left', 'out', 'far', 'hidden') if ev[k]]
        if side['cover'] is not None and side['cover'] <= MAJOR:
            why.append('small')
        pred = self.steps[ri]

        def series(x):
            out = np.full((slots, 2), np.nan)
            for j, s in enumerate(slot_of):
                if can[j]:
                    out[s] = x[j]
            return out
        p = series(pred)
        p0 = p - np.nanmean(p, axis=0) if np.isfinite(p).any() else p
        rms = np.sqrt(np.nanmean(p0 ** 2, axis=0)) if np.isfinite(p0).any() else np.array([0.0, 0.0])
        # the points of the region against each other
        sp = side['spread'][can & np.isfinite(side['spread'])]
        if len(sp) >= 6:
            alike = (P.GAIN[1] - P.GAIN[0]) / 2.0
            ev['spread'] = float(np.sqrt((sp ** 2).mean()))
            if ev['spread'] > alike * float(np.hypot(rms[0], rms[1])):
                why.append('apart')
        # the content and the noise
        sig = self.sigma[:, ri][can & np.isfinite(self.sigma[:, ri]).all(axis=1)]
        if len(sig):
            s = np.median(sig, axis=0)
            ev['bound'], ev['need'] = [float(s[0]), float(s[1])], need(P.SAME)
            if not any(rms[k] >= max(self.floor, need(P.SAME) * s[k]) for k in (0, 1)):
                why.append('below')
        elif ev['pairs'] >= PAIRS and ri not in self.empty:
            ev['bound'] = None
            why.append('below')
        # the reader on painted steps
        tried = can & np.isfinite(self.paint[:, ri]).all(axis=1)
        if tried.sum() >= 6:
            x, y = np.full((n, 2), np.nan), np.full((n, 2), np.nan)
            x[tried], y[tried] = self.paint[:, ri][tried], pred[tried]
            cr = P.compare(x[tried], y[tried], 0, self.floor)
            ev['reader'] = dict(gain=cr.get('gain'), agreement=cr.get('agreement'), pairs=int(tried.sum()))
            if cr.get('agreement') is not None and not (cr['agreement'] >= P.SAME and P.GAIN[0] <= cr['gain'] <= P.GAIN[1]):
                why.append('reader')
        lim = self.limit.get(ri)
        if lim is not None:
            ev['limit'], ev['limit_sizes'] = lim['limit'], lim['sizes']
            ev['predicted'] = float(np.hypot(rms[0], rms[1]))
            if lim['sizes'] and (lim['limit'] is None or ev['predicted'] < lim['limit']):
                why.append('under')
        # a second reader on the same frames
        cs = P.compare(series(self.second[:, ri]), p, max_lag, self.floor)
        if cs.get('agreement') is not None and cd.get('agreement') is not None:
            ev['second'] = dict(gain=cs.get('gain'), corr=cs.get('corr'), agreement=cs.get('agreement'), lag=cs.get('lag_fine'))
            inside = lambda g: P.GAIN[0] <= g <= P.GAIN[1]
            both = min(cs['corr'], cd['corr']) >= P.FOLLOWS
            if (both and inside(cs['gain']) != inside(cd['gain'])) or \
                    (both and (abs(cs.get('lag_fine') or 0.0) >= P.LATE) != (abs(cd.get('lag_fine') or 0.0) >= P.LATE)) or \
                    ((cs['agreement'] >= P.SAME) != (cd['agreement'] >= P.SAME) and max(cs['corr'], cd['corr']) >= P.FOLLOWS):
                why.append('readers')
        # a size is a verdict only with its band: the size read, BAND of its standard errors to either side. A pass has the whole band
        # inside the limits; a failure by the size has the whole band beyond one of them; a size between the two cannot be told
        if (ok is True or sized) and not exact:
            g = cd.get('gain')
            ev['band'] = b = None if band is None or g is None else [float(g - BAND * band), float(g + BAND * band)]
            if b is None or not ((P.GAIN[0] <= b[0] and b[1] <= P.GAIN[1]) if ok is True else (b[1] < P.GAIN[0] or b[0] > P.GAIN[1])):
                why.append('band')
        row = dict(evidence=ev, first=verdict, why='; '.join(WHY[k] for k in why), ask='; '.join(ASK[k] for k in why), why_keys=why, led=True)
        if ev.get('band'):                                 # the band a size was held to, as two plain numbers of the row
            row['band_low'], row['band_high'] = ev['band']
        if not why or exact or verdict in ('nothing to compare', 'moved, and not by the data'):
            if exact and why:                              # said by the file's path against the data's: stands, and the picture's part is named as weak
                row['why'] = 'the verdict rests on the file against the data, not on the picture; of the picture: ' + row['why']
            return verdict, ok, row
        return CANNOT, None, row


# ---------------------------------------------------------------- before a frame exists: how large is a motion in the picture
FLOOR = 0.02                           # px rms a step: under it the check compares nothing (proofs.compare)
READER_LIMIT = 0.3                     # px rms a step: from here the reader of proofs.shift() returned right films' steps rightly
#   where 0.3 comes from: made-up steps on clean, 8-bit and noisy frames read 0.88 of their size under 0.05 px, 0.92 at
#   0.1, 0.95 at 0.2, 0.995 at 0.5 (a right film fails GAIN under about 0.1 px by the reader alone, and under 0.3 px
#   once the open shutter and a fixed render seed take their shares); and in every real run so far the median size
#   read was 0.71 under 0.1 px a frame, 0.90 from 0.1 to 0.3, 0.99 from 0.3 to 1. A reader that settles and weighs the
#   content resolves down to FLOOR on textured regions; pass its limit to seen() when the check has one.
VIEWER_EVIDENCE = ('no limit is set here for what a viewer sees: it must come from answers, not from a guess. Sources: the judges\' own '
                   'findings in earlier runs ("never visibly lifts", "barely moves") against the travel in px, the size of the thing '
                   'and the seconds it lasted, which this function gives for the same shots; or a panel shown made-up motions of '
                   'known size. Until then only the numbers are reported.')


def project(points, camera, size):
    """World points in the picture: ((..., 2) px from the top left, x to the right and y down; (...) metres in front
    of the camera). points: (P, 3) or (T, P, 3). camera: {matrix: the camera's 4 x 4 to the world or (T, 4, 4),
    type 'PERSP' (default) or 'ORTHO', lens (mm), sensor_width (36), sensor_height (24), sensor_fit 'AUTO' |
    'HORIZONTAL' | 'VERTICAL', shift_x, shift_y, ortho_scale, pixel_aspect (x, y), and for the bent lens of
    kit/camlike.py bent: {k: five numbers, width_mm, height_mm} (the camera's property `camlike_lens`)}. size:
    (width, height) px. The straight lens is Blender's view plane rule; the bent one the kit's (camlike.to_view).
    Against Blender itself: tests/more/proof_lens.py."""
    P = np.asarray(points, np.float64)
    one = P.ndim == 2
    P = P[None] if one else P
    M = np.asarray(camera['matrix'], np.float64).reshape(-1, 4, 4)
    R = M[:, :3, :3] / np.linalg.norm(M[:, :3, :3], axis=1, keepdims=True)
    c = np.einsum('tji,tpj->tpi', R, P - M[:, None, :3, 3])
    W, H = float(size[0]), float(size[1])
    ax, ay = camera.get('pixel_aspect') or (1.0, 1.0)
    sx, sy = float(camera.get('shift_x') or 0.0), float(camera.get('shift_y') or 0.0)
    depth = -c[..., 2]
    bent = camera.get('bent')
    if bent:
        across = np.hypot(c[..., 0], c[..., 1])
        theta = np.arctan2(across, depth)
        k = [float(v) for v in bent['k']]
        rs = np.linspace(0.0, 1.02 * np.hypot(bent['width_mm'], bent['height_mm']) / 2.0, 4000)
        ths = np.maximum.accumulate(-(k[0] + k[1] * rs + k[2] * rs ** 2 + k[3] * rs ** 3 + k[4] * rs ** 4))
        r = np.interp(theta, ths, rs)
        safe = np.maximum(across, 1e-12)
        u = 0.5 + r * c[..., 0] / safe / bent['width_mm'] - sx
        v = 0.5 + r * c[..., 1] / safe / bent['height_mm'] - sy
    else:
        aspx, aspy = W * ax, H * ay
        fit = camera.get('sensor_fit') or 'AUTO'
        across_fit = (aspx >= aspy) if fit == 'AUTO' else fit == 'HORIZONTAL'
        ra = (1.0, aspy / aspx) if across_fit else (aspx / aspy, 1.0)
        if (camera.get('type') or 'PERSP') == 'ORTHO':
            s, X, Y = float(camera['ortho_scale']), c[..., 0], c[..., 1]
        else:
            sensor = float(camera.get('sensor_height') or 24.0) if fit == 'VERTICAL' else float(camera.get('sensor_width') or 36.0)
            s = sensor / float(camera['lens'])
            z = np.where(depth > 1e-9, depth, np.nan)
            X, Y = c[..., 0] / z, c[..., 1] / z
        u, v = 0.5 + (X - sx * s) / (ra[0] * s), 0.5 + (Y - sy * s) / (ra[1] * s)
    px = np.stack([u * W, (1.0 - v) * H], axis=-1)
    px[depth <= 0] = np.nan
    return (px[0], depth[0]) if one else (px, depth)


def _summary(place, moment, size, extent=None):
    W, H = float(size[0]), float(size[1])
    st, sm = np.diff(place, axis=0), np.diff(moment, axis=0)
    ok = np.isfinite(st).all(axis=1)
    rms = lambda x: float(np.sqrt((x ** 2).sum(axis=1).mean())) if len(x) else None
    out = dict(frames=int(len(place)), step_rms=None, step_rms_fast=None, step_max=None, travel=None, moment_rms_fast=None, extent=extent,
               inframe=float(np.mean((place[:, 0] >= 0) & (place[:, 0] <= W) & (place[:, 1] >= 0) & (place[:, 1] <= H))) if len(place) else None)
    if ok.sum() >= 2:
        s = st[ok]
        good = place[np.isfinite(place).all(axis=1)]
        q = good - good.mean(axis=0)
        out.update(step_rms=rms(s), step_rms_fast=rms(s - s.mean(axis=0)), step_max=float(np.hypot(s[:, 0], s[:, 1]).max()),
                   travel=float(np.ptp(q @ np.linalg.svd(q, full_matrices=False)[2][0])))
        okm = np.isfinite(sm).all(axis=1)
        if okm.sum() >= 2:
            out['moment_rms_fast'] = rms(sm[okm] - sm[okm].mean(axis=0))
    return out


def picture_motion(points, camera, size, frames, fps, rate, t0=0.0, frames_before=0, shutter=0.5, moments=9):
    """How a thing that the data moves will move in the picture, before any frame is rendered. points: (N, P, 3) the
    world places of P points of the thing (its origin alone is enough: P = 1) at the N rows of the data, `rate` rows
    a second from the moment t0; camera: as project() takes it, its matrix (4, 4) or one for each row (N, 4, 4);
    size: the picture (width, height) in px; frames: the shot's frame count; fps; frames_before: the frames of the
    shots before it; shutter: the share of a frame the shutter is open (centred on the frame's moment).
    Each frame's place is the mean over its open shutter (what a render shows; `moments` places joined by straight
    pieces), `moment` the place at the frame's own moment (what the check predicts today). Returns {place (F, 2)
    px, moment (F, 2), step_rms: px a step, both axes together; step_rms_fast: the same with the steady travel
    taken out (what the check compares); step_max; travel: from end to end along the main direction of the path,
    px; moment_rms_fast; extent: the thing's size in px (None for one point); inframe: share of the frames in which
    it is in the picture}. Frames the data does not reach have no place."""
    P = np.asarray(points, np.float64)
    P = P[:, None, :] if P.ndim == 2 else P
    M = np.asarray(camera['matrix'], np.float64).reshape(-1, 4, 4)
    cam = dict(camera, matrix=np.broadcast_to(M, (len(P), 4, 4)) if len(M) == 1 else M)
    px, _depth = project(P, cam, size)
    mid = np.nanmedian(px, axis=1)                         # (N, 2): the thing's place at each row of the data
    rows = np.arange(len(P), dtype=np.float64)

    def at(t):
        x = (np.asarray(t, np.float64) - t0) * rate
        out = np.stack([np.interp(x, rows, mid[:, 0]), np.interp(x, rows, mid[:, 1])], axis=-1)
        out[(x < 0) | (x > len(P) - 1)] = np.nan
        return out
    tf = (frames_before + np.arange(int(frames))) / float(fps)
    moment = at(tf)
    if shutter and moments > 1:
        offs = np.linspace(-0.5, 0.5, int(moments)) * float(shutter) / float(fps)
        w = np.ones(len(offs))
        w[0] = w[-1] = 0.5
        place = sum(wi * at(tf + o) for wi, o in zip(w, offs)) / w.sum()
    else:
        place = moment
    extent = float(np.nanmax(np.hypot(*(np.nanmax(px, axis=1) - np.nanmin(px, axis=1)).T))) if P.shape[1] > 1 else None
    return dict(place=place, moment=moment, **_summary(place, moment, size, extent))


def track_motion(track):
    """The same numbers for each region of a track that kit/prooftrack.py wrote for a saved shot (its `data` paths:
    the frames' moments, no open shutter): [{region, what, ...as picture_motion()}]."""
    out = []
    for i, reg in enumerate(track.get('regions') or []):
        p = np.array([[np.nan, np.nan] if q is None else q for q in reg.get('data') or []], np.float64).reshape(-1, 2)
        out.append(dict(region=i + 1, what=reg.get('what'), **_summary(p, p, track['size'])))
    return out


def seen(motion, limit=READER_LIMIT, viewer=None):
    """Can a motion of this size be told in the picture? Two answers that are kept apart:
      check   by the proof's picture test: 'nothing to compare' under FLOOR px rms a step (the check does not look),
              'below the limit of the reader' under `limit` (it looks and cannot size it: a verdict there proves
              nothing), else 'can be resolved' (where the thing also fills its box and stays in it: Evidence)
      viewer  by a person who watches the film: 'not set' unless a limit `viewer` is given, in px of travel from end
              to end; this file states none (VIEWER_EVIDENCE says what would set one)
    motion: what picture_motion() or one entry of track_motion() returned."""
    fast = motion.get('step_rms_fast')
    check = ('unknown' if fast is None else 'nothing to compare' if fast < FLOOR else 'below the limit of the reader' if fast < limit else 'can be resolved')
    out = dict(check=dict(verdict=check, step_rms_fast=fast, floor=FLOOR, limit=limit),
               viewer=dict(verdict='not set', travel=motion.get('travel'), step_max=motion.get('step_max'), extent=motion.get('extent'), limit=viewer,
                           needs=VIEWER_EVIDENCE))
    if viewer is not None and motion.get('travel') is not None:
        out['viewer'].update(verdict='can be seen' if motion['travel'] >= viewer else 'below the limit given for a viewer', needs='')
    return out
