# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Before the data is fixed: what the plan's camera shows of a motion, as numbers and at the size the review reads.

    blender -b --factory-startup -t 8 --python-exit-code 1 -P out/build.py -P ~/kit/motiondraft.py -P ~/kit/motionsee.py -- --shot S1

It runs after kit/motiondraft.py in the same Blender: the lead's blockout as out/build.py set it up for the shot,
with the data of out/data keyed in, seen through the shot's camera. motiondraft.py has written the strip of every
frame (out/check/motion.png, 240 px wide) and out/check/timeline.json. A strip of that size shows when things move
and which way; it cannot show a thing of twenty pixels. This file adds, for the review before the lock
(lanework/motionlook.py, config `motion_look`):

  out/check/look.json   for every thing the plan names (the shot's `targets` by their `part`, and what every channel
                        of the block `data` is bound `to`, with everything that hangs on it) its box in the picture
                        at every frame, in pixels of the size the review reads (`resolution` of the contract), and
                        from it: the step from frame to frame (rms, the part that is not steady travel, the
                        largest), the travel from end to end, its size, the share of the frames in which it is in
                        the frame, which edge of the frame cuts it, how much of it is inside the frame and from
                        which frame to which, the area of its outline, and how its surface
                        moves about its middle (a thing that turns in place); `own`: the same path with the
                        camera's part taken out (against a point that stays where the thing was at first: in the
                        world, or, where the thing and the camera ride one rig, on that rig: `against`); the same
                        inside a target's `window`; the camera by itself (`far`: a point far away on its axis, what
                        its turning does; `near`: one as far away as the things are, what its turning and its travel
                        do to them); the events of the plan and of the data with their frames and the things whose
                        own motion changes most there; `unbound`: the channels that move nothing of this file
                        (a flow, a force, what a package's figure or medium reads): numbers without a picture here
  out/check/look1.png   bursts: for the things that are targets, and then the bound things that travel most, eight
  (look2.png, ...)      consecutive frames around the moment of their fastest step (four wider ones where a thing
                        travels too far), cut out of the frame at 1:1 (one pixel of the cut is one pixel of the
                        review's frame), with the shot's own shutter. Rows are lettered; look.json says which thing,
                        which frames and which place each row shows. The rows go on from one sheet to the next:
                        a sheet holds as many rows as stay inside SHEET_PX on its long side and SHEET_BYTES (over
                        either, the judge path hands one family of seats a scaled picture: common/ask.py), every
                        row is whole in exactly one sheet and none is scaled or left out; look.json lists the
                        sheets (`sheets`: file, size, bytes, rows). With a file out/look_before.json (the
                        look.json of an earlier look of the same shot) the rows are that look's: the same things,
                        frames and places, and a sheet holds no rows of two of that look's sheets, so that two
                        versions of a motion can be laid side by side

With a file out/look_more.json beside the contract ({"windows": true, "rows": true, "traces": true, "frames": true,
"data": true}, any of them; lanework/motionlook.py writes it for the config keys `motion_look_windows`,
`motion_look_rows`, `motion_look_traces`, `motion_look_frames`, `motion_look_data_events`) the look makes more, and
look.json says so (`more`). Without the file nothing below is made and every file above is as it is without it,
byte for byte; kit/motiondraft.py and its strip are never changed.

  out/check/windows1.png   `windows`: for every event the contract places whose own window of the strip (the frame
  (windows2.png, ...)      - 4 to + 3: motiondraft.py windows()) is not whole in the strip, that window whole, in
                           the draft's own pictures, eight to a row in order with their frame numbers. Windows
                           that meet are one run: a frame is pictured once, so these pictures hold at most the
                           shot. As many rows to a picture as stay inside SHEET_PX and SHEET_BYTES. look.json
                           `windows`: the events, those whose window the strip shows whole, the frames, the
                           pictures with their rows. After a change (out/look_before.json) the frames and the
                           pictures are those of the look before
  rows of kind `event`     `rows`: after the rows above, a row at 1:1 for every event the contract places that no
  in look1.png, ...        row shows at that size (the thing whose own motion changes most at the event is not
                           inside the cut of a row at that frame): the frame - 3 to + 4, cut around that thing,
                           no wider than a cut of the bursts; where it travels too far for one cut, around it at
                           the event and the frame after. Rows that meet are one run, a row every eight frames:
                           a frame is in one such row at most, so they are at most the shot. look.json
                           `rows_for_events`: every event of the contract with the row that shows it (`at`: a
                           row as above, `row`: a row for events), or `outside` (its thing is not inside the cut
                           of its row), or no thing (nothing the data moves changes its motion there in the frame)
  out/check/look_strip.png `traces`: the strip (motion.png) as it is down to its line of pixels, its traces drawn
                           again by the changes that count: a step counts once the value is further than the
                           line from where it last counted a change (what has added up, not the single step);
                           the line of a value the file keys is kit/channels.py allowance() (a millionth and four
                           steps of single precision: nearer than that the file holds one value), of a channel
                           of kind `free` four steps of double precision (rounding alone). Between two counted
                           changes of one sign no more than half a second apart the trace keeps its colour; a
                           trace with no counted change is one level grey line with its range beside it.
                           look.json `strip`: for every value that changes its line, how many changes counted,
                           whether it is level, the frame of the first. timeline.json is not changed. Limits: a
                           scene built at a scale where a micrometre is a motion is drawn level; a creep slower
                           than the line in half a second is drawn as single steps, not as one rise
  out/check/frames1.png    `frames`: every frame of the shot once, in the draft's own pictures, eight to a row in
  (frames2.png, ...)       order with their frame numbers, as many rows to a picture as stay inside SHEET_PX and
                           SHEET_BYTES. It rests on no list of events: it is coverage, not detail (the draft is
                           240 px wide). look.json `every_frame`: the frames, the pictures with their rows. With
                           `windows` too no window gets a picture of its own (`windows.every_frame`: every
                           window is whole in these) and the number of an event's frame is in colour here
  (no file of its own)     `data`, with `windows` or `rows`: what those two read is every event the contract
                           places AND every event of the data (out/data/events.jsonl: all of them, whether the
                           table of look.json lists them or not; the table is not changed and stays at EVENTS).
                           One rule places and joins both: a window around the frame of each, a row at 1:1 for
                           each that no row shows so, windows and rows that meet are one run. So the most a shot
                           costs is its own frames once in the draft's pictures and once at 1:1. The number of a
                           frame at which only the data holds an event is blue. look.json: `windows.data` (the
                           frames at which the data holds an event; `windows.events` stays the contract's),
                           `every_frame.data`, and in `rows_for_events.events` one entry a frame of the data's
                           events (`source`: data, `count`: how many of its events stand at that frame)

Nothing here judges: no number is a limit and none is compared with one, except that a target's own `min_px` of
the contract is written beside the size (it counts covered pixels of a 3840 x 2160 frame; the box here is an upper
bound of that). The numbers have the names of kit/proofsee.py's picture_motion() where that file exists.
Nothing here is about any film, any kind of thing or any kind of motion. Prints lines that begin with MOTIONLOOK.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

BURST = 8                  # consecutive frames in a row of the sheet
ROWS = 8                   # rows of the sheet at most
SHEET_PX = 1920            # px: the long side of a sheet at most, and
SHEET_BYTES = 3500000      # its file at most: what the judge path sends as it is (common/ask.py MAX_PX, MAX_BYTES; a test holds them equal)
LEAST, MOST = 96, 234      # px: the side of a cut, at least and at most (eight of them side by side with their gaps stay inside SHEET_PX)
SAMPLES = 16               # a still of the blockout: enough for an edge, nothing of the finish
OBJECTS = 60               # of one thing, at most: the things that hang on a rig can be a whole set
POINTS = 48                # of one object, at most: corners of its mesh, spread over it (its box for what is no mesh)
AROUND = 2                 # frames on each side of an event in which what moves is looked for
EVENTS = 80                # events listed at most
SHORT = 16                 # a phase of a process of the plan of at most so many frames gets a row of cuts (and at most ROWS // 2 of them)
WIDE = 8                   # a box more than so many frames wide is no box: the thing is around the camera
UHD = 3840.0
QUIET = 0.25               # px a frame in a frame 960 wide: a stretch of half a second in which nothing the data moves stirs more
                           # than this is listed as quiet (a description of the shot; nothing is refused by it)
WINDOW = 8                 # frames of a window of the strip, the frame - 4 to + 3 (kit/motiondraft.py windows(); a test holds the two equal)
ACROSS = 8                 # pictures of the draft side by side in a row of the strip (kit/motiondraft.py strip(); a test holds the two equal)
MORE = 'look_more.json'    # beside the contract: what the look makes beyond the look as it is; absent: nothing of it
TRACES = 16                # traces on the strip at most (kit/motiondraft.py sheet(); a test holds the two equal)


def summary(box, size, window=None):
    """box: (F, 4) px x0, y0, x1, y1 of a thing at every frame (nan where it is behind the camera or not there);
    size: (width, height) of the picture. window: [first, last] frames (from 1) or None for the whole shot."""
    W, H = float(size[0]), float(size[1])
    b = np.asarray(box, np.float64).reshape(-1, 4)
    if window:
        b = b[max(0, int(window[0]) - 1):int(window[1])]
    out = dict(frames=int(len(b)), seen=0, step_rms=None, step_rms_fast=None, step_max=None, travel=None, extent=None, width=None, height=None,
               box_uhd=None, inframe=None, whole_in_frame=None)
    ok = np.isfinite(b).all(axis=1)
    out['seen'] = int(ok.sum())
    if not ok.any():
        return out
    place = np.stack([(b[:, 0] + b[:, 2]) / 2, (b[:, 1] + b[:, 3]) / 2], axis=1)
    w, h = (b[:, 2] - b[:, 0])[ok], (b[:, 3] - b[:, 1])[ok]
    inside = ok & (place[:, 0] >= 0) & (place[:, 0] <= W) & (place[:, 1] >= 0) & (place[:, 1] <= H)
    whole = ok & (b[:, 0] >= 0) & (b[:, 2] <= W) & (b[:, 1] >= 0) & (b[:, 3] <= H)
    out.update(extent=float(np.median(np.maximum(w, h))), width=float(np.median(w)), height=float(np.median(h)),
               box_uhd=float(np.median(w * h) * (UHD / W) ** 2), inframe=float(inside.mean()), whole_in_frame=float(whole.mean()))
    st = np.diff(place, axis=0)
    good = np.isfinite(st).all(axis=1)
    if good.sum() >= 2:
        s = st[good]
        rms = lambda x: float(np.sqrt((x ** 2).sum(axis=1).mean()))
        p = place[ok]
        q = p - p.mean(axis=0)
        out.update(step_rms=rms(s), step_rms_fast=rms(s - s.mean(axis=0)), step_max=float(np.hypot(s[:, 0], s[:, 1]).max()),
                   travel=float(np.ptp(q @ np.linalg.svd(q, full_matrices=False)[2][0])))
    return out


def steps(box):
    """The step of a thing's place from each frame to the next, px ((F - 1,), nan where a place is missing)."""
    b = np.asarray(box, np.float64).reshape(-1, 4)
    place = np.stack([(b[:, 0] + b[:, 2]) / 2, (b[:, 1] + b[:, 3]) / 2], axis=1)
    st = np.diff(place, axis=0)
    return np.hypot(st[:, 0], st[:, 1])


def around(box, frame, k=AROUND):
    """What a thing does in the frames frame - k .. frame + k: dict(travel: px between the two ends, step: the
    largest step, turn: how much its step changes at the frame, px a frame: a contact, a release, a stop), or None
    where it has no place there."""
    b = np.asarray(box, np.float64).reshape(-1, 4)
    a, z = max(1, int(frame) - k), min(len(b), int(frame) + k)
    part = b[a - 1:z]
    if len(part) < 2 or not np.isfinite(part).all():
        return None
    place = np.stack([(part[:, 0] + part[:, 2]) / 2, (part[:, 1] + part[:, 3]) / 2], axis=1)
    st = np.diff(place, axis=0)
    i = int(frame) - a                                   # the steps that arrive at the frame and those that leave it
    before, after = st[:max(i, 1)], st[max(i, 1):]
    turn = float(np.hypot(*(after.mean(axis=0) - before.mean(axis=0)))) if len(before) and len(after) else 0.0
    return dict(travel=float(np.hypot(*(place[-1] - place[0]))), step=float(np.hypot(st[:, 0], st[:, 1]).max()), turn=turn)



def surface(points, centre):
    """How the surface of a thing moves about its middle: points (F, P, 2) px, centre (F, 2). The rms step of a point
    beside the step of the middle, and the largest travel of a point about the middle from the first frame to any
    other. A ball that turns in place has these and no travel; a picture shows them only where the surface has marks."""
    p = np.asarray(points, np.float64) - np.asarray(centre, np.float64)[:, None, :]
    ok = np.isfinite(p).all(axis=(1, 2))
    if ok.sum() < 2 or p.shape[1] < 2:
        return dict(surface_rms=None, surface_travel=None)
    q = p[ok]
    st = np.diff(q, axis=0)
    return dict(surface_rms=float(np.sqrt((st ** 2).sum(axis=2).mean())), surface_travel=float(np.hypot(*(q - q[0]).transpose(2, 0, 1)).max()))


def spin(points, centre):
    """The rms step of a thing's surface about its middle from each frame to the next: (F - 1,) px a frame, nan where
    it is not known. points (F, P, 2), centre (F, 2)."""
    p = np.asarray(points, np.float64) - np.asarray(centre, np.float64)[:, None, :]
    if p.shape[0] < 2 or p.shape[1] < 2:
        return np.full(max(0, p.shape[0] - 1), np.nan)
    with np.errstate(invalid='ignore'):
        return np.sqrt((np.diff(p, axis=0) ** 2).sum(axis=2).mean(axis=1))


def spin_around(st, frame, k=AROUND):
    """What a thing's surface does in the frames frame - k .. frame + k (st: spin()): dict(spin: its largest step
    there, px a frame; turn: how much its step changes at the frame), or None where it is not known."""
    a, z = max(1, int(frame) - k), min(len(st) + 1, int(frame) + k)
    part = np.asarray(st, np.float64)[a - 1:z - 1]
    if not len(part) or not np.isfinite(part).all():
        return None
    i = max(int(frame) - a, 1)
    before, after = part[:i], part[i:]
    return dict(spin=float(part.max()), turn=float(abs(after.mean() - before.mean())) if len(before) and len(after) else 0.0)


def outline(points, size):
    """The area, px, of the outline of some points of the picture (their convex hull), inside the frame."""
    p = np.asarray(points, np.float64).reshape(-1, 2)
    p = p[np.isfinite(p).all(axis=1)]
    if len(p) < 3:
        return 0.0
    p = np.unique(np.clip(p, 0, [float(size[0]), float(size[1])]), axis=0)
    if len(p) < 3:
        return 0.0
    def half(q):
        h = []
        for x in q:
            while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (x[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (x[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(x)
        return h
    h = np.array(half(p)[:-1] + half(p[::-1])[:-1])
    return float(abs(np.dot(h[:, 0], np.roll(h[:, 1], -1)) - np.dot(h[:, 1], np.roll(h[:, 0], -1))) / 2) if len(h) >= 3 else 0.0


def edges(box, points, size, window=None):
    """Where a thing stands against the frame: the share of its frames in which each edge cuts it; how much of it
    is inside (the share of its points, over the frames, and at the frame where most of it is in); the first and
    the last frame at which any of it is inside. points: (F, P, 2). window: [first, last] frames or None."""
    W, H = float(size[0]), float(size[1])
    b = np.asarray(box, np.float64).reshape(-1, 4)
    p = np.asarray(points, np.float64)
    a, z = (max(0, int(window[0]) - 1), int(window[1])) if window else (0, len(b))
    b, p = b[a:z], p[a:z]
    ok = np.isfinite(b).all(axis=1)
    if not ok.any() or p.shape[1] == 0:
        return dict(cut_by=None, first_in=None, last_in=None, inside=None, inside_most=None)
    c = b[ok]
    part = ((p[..., 0] >= 0) & (p[..., 0] <= W) & (p[..., 1] >= 0) & (p[..., 1] <= H)).mean(axis=1)      # nan compares false: outside
    at = np.flatnonzero(part > 0)
    return dict(cut_by=dict(top=float((c[:, 1] < 0).mean()), bottom=float((c[:, 3] > H).mean()), left=float((c[:, 0] < 0).mean()),
                            right=float((c[:, 2] > W).mean())),
                first_in=int(at[0]) + 1 + a if len(at) else None, last_in=int(at[-1]) + 1 + a if len(at) else None,
                inside=float(part.mean()), inside_most=float(part.max()))


def stir(paths, points, boxes, size):
    """How much the things stir in the picture from each frame to the next: (F - 1,) px a frame, the largest over
    the things of the step of a thing's middle with the camera's part taken out (paths: own() of each thing) and of
    the rms step of its surface about its middle (points: (F, P, 2), or None for a thing followed by its own place).
    A thing counts in a step when some of it is inside the frame at one of the step's two frames; nan where none does."""
    W, H = float(size[0]), float(size[1])
    n = len(paths[0]) if len(paths) else 0
    out = np.full(max(0, n - 1), np.nan)
    for path, p, box in zip(paths, points, boxes):
        b = np.asarray(box, np.float64).reshape(-1, 4)
        c = np.stack([(b[:, 0] + b[:, 2]) / 2, (b[:, 1] + b[:, 3]) / 2], axis=1)
        m = np.asarray(path, np.float64).reshape(-1, 4)[:, :2]
        st = np.hypot(*np.diff(m, axis=0).T)
        q = c[:, None, :] if p is None else np.asarray(p, np.float64)
        if p is not None:
            with np.errstate(invalid='ignore'):
                st = np.fmax(st, np.sqrt((np.diff(q - c[:, None, :], axis=0) ** 2).sum(axis=2).mean(axis=1)))
        inside = ((q[..., 0] >= 0) & (q[..., 0] <= W) & (q[..., 1] >= 0) & (q[..., 1] <= H)).any(axis=1)      # nan compares false: outside
        out = np.fmax(out, np.where(inside[:-1] | inside[1:], st, np.nan))
    return out


def quiet(st, least, run):
    """The stretches [first frame, last frame] of at least `run` frames in which every step stays under `least` px
    (st: stir(); step i leads from frame i + 1 to frame i + 2). A step of which nothing is known ends a stretch."""
    spans, a = [], None
    for i, v in enumerate(list(st) + [np.nan]):
        if np.isfinite(v) and v < least:
            a = i if a is None else a
        else:
            if a is not None and i - a + 1 >= run:
                spans.append([a + 1, i + 1])
            a = None
    return spans


def own(box, still):
    """The path of a thing with the camera's part taken out: its place less the place of a point that stays where the
    thing was at first (still: (F, 2); in the world, or on the rig the thing shares with the camera), as a box of no size."""
    b = np.asarray(box, np.float64).reshape(-1, 4)
    s = np.asarray(still, np.float64).reshape(-1, 2)
    c = np.stack([(b[:, 0] + b[:, 2]) / 2, (b[:, 1] + b[:, 3]) / 2], axis=1) - s
    ok = np.isfinite(c).all(axis=1)
    if ok.any():
        c = c + s[np.flatnonzero(ok)[0]]
    return np.concatenate([c, c], axis=1)


def burst_at(box, n, window=None, events=(), count=BURST):
    """The first frame of the `count` frames to show of a thing: around an event inside its window where there is one,
    else around its fastest step there, else the middle."""
    a, z = (max(1, int(window[0])), min(n, int(window[1]))) if window else (1, n)
    mid = next((int(f) for f in events if a <= int(f) <= z), None)
    if mid is None:
        s = steps(box)[a - 1:max(a, z - 1)]
        mid = a + int(np.nanargmax(s)) if len(s) and np.isfinite(s).any() else (a + z) // 2
    return max(1, min(n - count + 1, mid - count // 2 + 1))


def cut(box, first, size, count=BURST):
    """The place of the frame to cut out for frames first .. first + count - 1: around the thing wherever it is in
    them, with half its size in air, at least LEAST px a side and at most what `count` cuts side by side leave of a
    sheet (MOST for eight). (x0, y0, x1, y1) whole px, clipped; and whether the thing did not fit."""
    W, H = int(size[0]), int(size[1])
    most = MOST * BURST // count
    b = np.asarray(box, np.float64).reshape(-1, 4)[first - 1:first - 1 + count]
    b = b[np.isfinite(b).all(axis=1)]
    if not len(b):
        return None, False
    x0, y0, x1, y1 = b[:, 0].min(), b[:, 1].min(), b[:, 2].max(), b[:, 3].max()
    air = 0.5 * float(np.median(np.maximum(b[:, 2] - b[:, 0], b[:, 3] - b[:, 1]))) + 8
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    w, h = x1 - x0 + 2 * air, y1 - y0 + 2 * air
    over = w > most or h > 2 * MOST
    w, h = min(most, max(LEAST, w)), min(2 * MOST, max(LEAST, h))
    w, h = min(w, W), min(h, H)
    ax = int(round(min(max(cx - w / 2, 0), W - w)))
    ay = int(round(min(max(cy - h / 2, 0), H - h)))
    return (ax, ay, ax + int(round(w)), ay + int(round(h))), bool(over)


def burst_of(box, n, size, window=None, events=()):
    """Eight frames where the thing stays inside a cut, four wider ones where it travels too far for that."""
    for count in (BURST, BURST // 2):
        first = burst_at(box, n, window, events, count)
        place, over = cut(box, first, size, count)
        if place and (not over or count == BURST // 2):
            return dict(frames=[first, first + count - 1], cut=list(place), larger=over)
    return None


def in_phase(path, turns, box, area, span):
    """What a thing does inside a part of the frame (area: x0, y0, x1, y1 px) in the frames span = [first, last]:
    dict(share: of those frames in which its box touches the area, travel, step_max, step_rms of its own path (path:
    own()), spin_max, spin_rms of its surface (turns: spin() or None)), or None where it never touches the area."""
    a, z = int(span[0]), int(span[1])
    b = np.asarray(box, np.float64).reshape(-1, 4)[a - 1:z]
    with np.errstate(invalid='ignore'):
        touch = (b[:, 2] >= area[0]) & (b[:, 0] <= area[2]) & (b[:, 3] >= area[1]) & (b[:, 1] <= area[3])
    if not touch.any():
        return None
    m = np.asarray(path, np.float64).reshape(-1, 4)[a - 1:z, :2]
    m = m[np.isfinite(m).all(axis=1)]
    st = np.hypot(*np.diff(m, axis=0).T) if len(m) > 1 else np.zeros(0)
    sp = np.asarray(turns, np.float64)[a - 1:z - 1] if turns is not None else np.zeros(0)
    sp = sp[np.isfinite(sp)]
    return dict(share=float(touch.mean()), travel=float(np.hypot(*(m[-1] - m[0]))) if len(m) > 1 else None,
                step_max=float(st.max()) if len(st) else None, step_rms=float(np.sqrt((st ** 2).mean())) if len(st) else None,
                spin_max=float(sp.max()) if len(sp) else None, spin_rms=float(np.sqrt((sp ** 2).mean())) if len(sp) else None)


def phase_cut(area, size, count=BURST):
    """The place to cut out for a part of the frame: the part itself with a margin where it fits a row of the sheet,
    else its middle; at least LEAST px a side. (x0, y0, x1, y1) whole px, and whether the part did not fit."""
    W, H = int(size[0]), int(size[1])
    most = MOST * BURST // count
    w, h = area[2] - area[0] + 16, area[3] - area[1] + 16
    over = w > most or h > 2 * MOST
    w, h = min(most, max(LEAST, w), W), min(2 * MOST, max(LEAST, h), H)
    cx, cy = (area[0] + area[2]) / 2, (area[1] + area[3]) / 2
    ax, ay = int(round(min(max(cx - w / 2, 0), W - w))), int(round(min(max(cy - h / 2, 0), H - h)))
    return (ax, ay, ax + int(round(w)), ay + int(round(h))), bool(over)


def phase_frames(span, n, steps=None, count=BURST):
    """The `count` consecutive frames to show of a phase [first, last]: all of it where it is that short (with the
    frames beside it), else the frames around the largest of `steps` (per step of the shot, or None: its middle)."""
    a, z = int(span[0]), int(span[1])
    count = min(count, n)
    mid = (a + z) // 2
    if steps is not None and z > a:
        part = np.asarray(steps, np.float64)[a - 1:z - 1]
        if len(part) and np.isfinite(part).any():
            mid = a + int(np.nanargmax(part))
    first = a - (count - (z - a + 1)) // 2 if z - a + 1 <= count else mid - count // 2 + 1
    first = max(1, min(n - count + 1, first))
    return [first, first + count - 1]


def sheets(rows, ink, dim, bg, telemetry, like=()):
    """rows: [dict(letter, label, frames, pics)] -> [(picture, its PNG file, the letters of its rows)]: the rows in
    their order, as many to a picture as stay inside SHEET_PX on both sides and SHEET_BYTES as a file. Every row is
    whole in exactly one picture, at 1:1. `like`: the rows of each sheet of an earlier look; no picture here holds
    rows of two of them. A row that is over the limits by itself is an error: nothing is scaled or left out."""
    group = {letter: i for i, letters in enumerate(like) for letter in letters}

    def one(part):
        image = sheet(part, ink, dim, bg, telemetry)
        data = telemetry.png_bytes(image, 6)
        return image, data, max(image.shape[:2]) <= SHEET_PX and len(data) <= SHEET_BYTES

    made, part, last = [], [], None
    for r in rows:
        if part and group.get(r['letter']) == group.get(part[0]['letter']):
            got = one(part + [r])
            if got[2]:
                part, last = part + [r], got
                continue
        if part:
            made.append((last[0], last[1], [x['letter'] for x in part]))
        last = one([r])
        if not last[2]:
            raise ValueError('row %s of the bursts is over the limits of a sheet by itself: %d x %d px, %d bytes'
                             % (r['letter'], last[0].shape[1], last[0].shape[0], len(last[1])))
        part = [r]
    if part:
        made.append((last[0], last[1], [x['letter'] for x in part]))
    return made


def sheet(rows, ink, dim, bg, telemetry):
    """rows: [dict(letter, label, frames, pics)] -> one picture: a line of words, the cuts side by side, their frames."""
    width = max([8 + sum(p.shape[1] + 4 for p in r['pics']) for r in rows] + [960])
    height = sum(26 + max(p.shape[0] for p in r['pics']) + 22 for r in rows) + 8
    out = telemetry.canvas(width, height, bg)
    y = 6
    for r in rows:
        telemetry.text(out, 8, y, '%s   %s' % (r['letter'], r['label']), ink, 2)
        y += 22
        x, h = 8, max(p.shape[0] for p in r['pics'])
        for f, p in zip(r['frames'], r['pics']):
            out[y:y + p.shape[0], x:x + p.shape[1]] = p
            telemetry.text(out, x + 2, y + h + 3, str(f), dim, 2)
            x += p.shape[1] + 4
        y += h + 26
    return out


def listed(plan, data, n, most=EVENTS):
    """The events to list: every one the plan names, then those of the data that say what they show or sound, then
    the others in time until `most`; and how many of which kind are not listed."""
    rows = [dict(frame=int(e['frame']), kind=e.get('kind'), what=e.get('what'), shows=e.get('shows'), source='plan')
            for e in plan if isinstance(e, dict) and type(e.get('frame')) is int and 1 <= e['frame'] <= n]
    told = [e for e in data if e.get('shows') or e.get('sound')]
    rest = [e for e in data if not (e.get('shows') or e.get('sound'))]
    left = {}
    for e in told + rest:
        if len(rows) < most:
            rows.append(dict({k: e[k] for k in ('frame', 'kind', 't', 'shows', 'sound', 'strength') if e.get(k) is not None}, source='data'))
        else:
            left[str(e.get('kind'))] = left.get(str(e.get('kind')), 0) + 1
    return sorted(rows, key=lambda e: (e['frame'], e['source'])), left


# ---------------------------------------------------------------- beyond the look as it is: only with out/look_more.json
def letter(i):
    """The name of row i (from 0): A to Z, then AA, AB, ..."""
    s, i = '', i + 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def window_of(f, n, width=WINDOW):
    """The window the strip's own rule places around frame f of a shot of n frames (kit/motiondraft.py windows()):
    [first, last], the frame - 4 to + 3, kept inside the shot."""
    i = max(1, min(n - width + 1, int(f) - width // 2))
    return [i, min(n, i + width - 1)]


def windows_more(n, shown, frames, width=WINDOW):
    """The frames a look pictures beyond the strip's, for events at `frames`: the whole window of every event whose
    window is not whole in the strip already (`shown`: the frames the strip pictures). Where windows meet they are
    one run of neighbours, so a frame of the shot is pictured at most once here, and all of them together are at
    most the shot. Returns (the frames in order, the events whose window the strip shows whole)."""
    shown, got, whole = set(shown), set(), []
    for f in sorted({int(f) for f in frames if 1 <= int(f) <= n}):
        a, z = window_of(f, n, width)
        if all(x in shown for x in range(a, z + 1)):
            whole.append(f)
        else:
            got.update(range(a, z + 1))
    return sorted(got), whole


def window_rows(frames, events, across=ACROSS, bars=True):
    """Frames (those of windows_more(), or every frame of a shot) as rows of `across` in order: [dict(frames, starts:
    the frames that are not the neighbour of the one before (none with bars=False), events: {frame: who places an
    event there})]."""
    have = set(frames)
    return [dict(frames=frames[i:i + across], starts=[f for f in frames[i:i + across] if bars and f - 1 not in have],
                 events={f: events[f] for f in frames[i:i + across] if f in events}) for i in range(0, len(frames), across)]


def window_sheet(rows, title, telemetry, across=ACROSS):
    """rows: window_rows() with `pics` (the draft's pictures of the frames) -> one picture: a line of words, then the
    rows as the strip lays its own (each picture with its frame number below it). The number of a frame at which an
    event stands is in colour (orange: the contract places it; blue: the data); a bar stands before the number of a
    frame that is not the neighbour of the frame before it."""
    h, w, _ = rows[0]['pics'][0].shape
    out = telemetry.canvas(across * w, 26 + len(rows) * (h + 24), telemetry.DARK['bg'])
    telemetry.text(out, 8, 6, title, telemetry.DARK['text'], 2)
    ink = dict(plan=telemetry.SERIES[1], data=telemetry.SERIES[0])
    for j, r in enumerate(rows):
        y = 26 + j * (h + 24)
        for i, (f, rgb) in enumerate(zip(r['frames'], r['pics'])):
            x = i * w
            out[y:y + h, x:x + w] = rgb
            if f in r['starts']:
                out[y + h + 3:y + h + 19, x + 1:x + 4] = telemetry.DARK['text']
            telemetry.text(out, x + 8, y + h + 4, str(f), ink.get(r['events'].get(f), telemetry.DARK['text']), 2)
    return out


def window_sheets(rows, title, telemetry, like=()):
    """rows: window_rows() with `pics` -> [(picture, its PNG file, its rows)]: the rows in their order, as many to a
    picture as stay inside SHEET_PX and SHEET_BYTES (as sheets() packs the rows of the bursts): every row whole in
    one picture, none scaled, none left out. `like`: the first frames of the rows of each picture of an earlier look;
    no picture here holds rows of two of them. A row over the limits by itself is an error."""
    group = {f: i for i, firsts in enumerate(like) for f in firsts}

    def one(part):
        image = window_sheet(part, title, telemetry)
        data = telemetry.png_bytes(image, 6)
        return image, data, max(image.shape[:2]) <= SHEET_PX and len(data) <= SHEET_BYTES

    made, part, last = [], [], None
    for r in rows:
        if part and group.get(r['frames'][0]) == group.get(part[0]['frames'][0]):
            got = one(part + [r])
            if got[2]:
                part, last = part + [r], got
                continue
        if part:
            made.append((last[0], last[1], part))
        last = one([r])
        if not last[2]:
            raise ValueError('the row of windows from frame %d is over the limits of a picture by itself: %d x %d px, %d bytes'
                             % (r['frames'][0], last[0].shape[1], last[0].shape[0], len(last[1])))
        part = [r]
    if part:
        made.append((last[0], last[1], part))
    return made


def events_read(table, data, moves_at):
    """What the windows and the rows for events read with `data`: the events of the table that the contract places
    (the table lists every one of them), then one entry a frame at which the data holds an event: ALL of the data's
    events (data: [dict(frame, kind, ...)]), whether the table lists them or not, each with the things whose own
    motion changes most at its frame (moves_at(frame): as the table has them) and how many of the data's events
    stand there."""
    held = {}
    for e in data:
        held.setdefault(int(e['frame']), []).append(e.get('kind'))
    return [e for e in table if e['source'] == 'plan'] + [
        dict(frame=f, kind=', '.join(sorted({str(x) for x in held[f] if x is not None})) or None, source='data', count=len(held[f]), moves=moves_at(f)) for f in sorted(held)]


def marks_of(read):
    """{frame: who places an event there} of the events the windows read: the contract where both do."""
    marks = {e['frame']: 'data' for e in read if e['source'] == 'data'}
    marks.update({e['frame']: 'plan' for e in read if e['source'] == 'plan'})
    return marks


def event_rows(events, n, count=BURST):
    """The frames to cut at the size of the film for the events that no row shows at that size. events: [dict(frame,
    thing, at)]; thing: the one whose own motion changes most at the event and that is in the frame there, or None;
    at: the row, of those that are planned already, that shows the thing at that frame, or None. An event with `at`
    is shown; every other event with a thing gets the frames a burst takes around a moment (the frame - 3 to + 4,
    inside the shot: burst_at()). Where those meet they are one run of neighbours, cut into parts of at most `count`
    frames: a frame of the shot is in at most one part, so all the parts together are at most the shot. Returns
    (parts: [dict(frames=[first, last], events=[index, ...])], none: the indices of the events with no thing)."""
    wanted, none, mine = set(), [], []
    for i, e in enumerate(events):
        f = int(e['frame'])
        if not e.get('thing'):
            none.append(i)
        elif not e.get('at'):
            mine.append(i)
            first = max(1, min(n - count + 1, f - count // 2 + 1))
            wanted.update(range(max(1, first), min(n, first + count - 1) + 1))
    parts, run = [], []
    for f in sorted(wanted) + [None]:
        if run and (f is None or f != run[-1] + 1):
            for a in range(0, len(run), count):
                part = run[a:a + count]
                parts.append(dict(frames=[part[0], part[-1]], events=[i for i in mine if part[0] <= int(events[i]['frame']) <= part[-1]]))
            run = []
        if f is not None:
            run.append(f)
    return parts, none


def shown_in(rows, frame, box):
    """The row, of rows [dict(row, frames, cut)], that shows frame `frame` with the middle of `box` inside its cut; or None."""
    return next((r['row'] for r in rows if r['frames'][0] <= frame <= r['frames'][1] and within(box, r['cut'])), None)


def within(box, place):
    """Is the middle of a thing's box (x0, y0, x1, y1; nan where it is not in the frame) inside a cut?"""
    b = np.asarray(box, np.float64)
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    return bool(np.isfinite(b).all() and place[0] <= cx <= place[2] and place[1] <= cy <= place[3])


def event_cut(boxes, a, z, at, size):
    """The place to cut for a row of the frames a .. z for events at the frames `at`. boxes: (things, frames, 4), the
    boxes of the things of those events. Around the things in every frame of the row where that is no wider than a
    cut of the bursts (cut(): MOST for a row of eight, whatever the length of this row); else around them at the
    frames of the events and the frame after each (a blow that starts a motion shows as the change from its frame to
    the next), and the things leave that cut in the other frames. Returns (place, whether they leave it) as cut()."""
    b = np.asarray(boxes, np.float64).reshape(-1, np.shape(boxes)[-2], 4)
    with np.errstate(invalid='ignore'):
        both = np.concatenate([np.fmin.reduce(b[..., :2]), np.fmax.reduce(b[..., 2:])], axis=1)
    place, over = cut(both[a - 1:z], 1, size)
    near = sorted({f for e in at for f in (int(e), int(e) + 1) if a <= f <= z})
    if place and over and near:
        got, _ = cut(both[[f - 1 for f in near]], 1, size)
        place = got or place
    return place, over


def counted(values, line, run):
    """The changes of a value that count, with a least size. A step counts once the value is further than `line`
    (one number, or one a value: how far a value may be from another and still be that value) from where the value
    last counted a change: what has ADDED UP is held against the line, not the single step, so a slow creep counts
    as soon as it has added up to it. Between two counted changes of one sign that are no more than `run` steps
    apart the value keeps that sign (a slow rise is drawn as one rise). Returns (the sign of every step, -1, 0 or 1,
    (N - 1,); how many changes counted)."""
    v = np.asarray(values, np.float64).reshape(-1)
    line = np.broadcast_to(np.asarray(line, np.float64), v.shape)
    sign, anchor = np.zeros(max(0, len(v) - 1), int), 0
    for i in range(1, len(v)):
        d = v[i] - v[anchor]
        if abs(d) > line[anchor]:
            sign[i - 1], anchor = (1 if d > 0 else -1), i
    at = np.flatnonzero(sign)
    for a, b in zip(at[:-1], at[1:]):
        if sign[a] == sign[b] and b - a <= run:
            sign[a:b] = sign[a]
    return sign, int(len(at))


def traced(columns, free, run, allowance):
    """The values of a timeline that change, each with the changes that count (counted()). columns: timeline.json
    `columns`; free: the names of the channels from which nothing of the file is keyed (kind `free`: a force, a flow).
    The line of a value the file keys is `allowance` (kit/channels.py allowance(): how far a key may be from the
    value it holds and still be that value, a millionth and four steps of single precision); of a free channel four
    steps of the data's own double precision, so only rounding is taken out there. A value with no counted change is
    `level`. Nothing of `columns` is changed."""
    out = []
    for c in columns:
        if not c['extent'] > 0:
            continue
        v = np.asarray(c['values'], np.float64)
        keyed = c['channel'] not in free
        line = np.asarray(allowance(v), np.float64) if keyed else 4.0 * np.spacing(np.abs(v))
        sign, k = counted(v, line, run)
        at = np.flatnonzero(sign)
        out.append(dict(channel=c['channel'], component=c['component'], unit=c.get('unit'), keyed=keyed, extent=float(c['extent']),
                        line=float(np.max(line)), counted=k, level=k == 0, first=int(at[0]) + 2 if len(at) else None, sign=sign, values=v))
    return out


def own_strip(strip, rows, n, telemetry):
    """The look's own strip: the strip's picture (kit/motiondraft.py sheet()) as it is down to its line of pixels,
    and below it the same traces drawn again by the changes that count (rows: traced(), the first that the strip
    draws). A trace is blue where its value rises and orange where it falls by a change that counts, grey elsewhere;
    a trace with no counted change is one level grey line in the middle of its band, and the label says its range."""
    out = np.array(np.asarray(strip)[..., :3], dtype=np.uint8, copy=True)
    H, W = out.shape[:2]
    y = H - 44 - 50 * len(rows)                              # where the strip writes the line of words above its traces
    out[y:] = telemetry.DARK['bg']
    ink, dim = telemetry.DARK['text'], telemetry.DARK['dim']
    telemetry.text(out, 8, y, 'Value   /   each trace spans its own range     blue rising   orange falling   grey: no change that counts', ink, 2)
    y += 32
    colors = np.array([dim, *telemetry.SERIES[:2]])
    x = np.arange(W - 464)
    for r in rows:
        telemetry.text(out, 8, y + 8, '%s[%d]' % (r['channel'], r['component']), ink, 2)
        if r['level'] or n < 2:
            telemetry.text(out, 8, y + 28, ('level: range %.3g %s' % (r['extent'], r['unit'] or ''))[:36], dim, 2)
            level, col = np.full(len(x), 0.5), colors[np.zeros(len(x), int)]
        else:
            v = r['values']
            level = np.interp(x, np.linspace(0, len(x) - 1, n), (v - v.min()) / r['extent'])
            step = np.clip(np.ceil(x * (n - 1) / max(1, len(x) - 1) - 1e-9).astype(int) - 1, 0, n - 2)      # a step belongs to its arrival frame
            col = colors[np.asarray(r['sign'])[step]]
        for dy in range(3):
            out[y + dy + np.rint((1 - level) * 39).astype(int), x + 448] = col
        y += 50
    return out


def strip_more(strip, tl, con, telemetry, allowance):
    """The look's own strip of a view and what the look's record says of it. strip: the strip's picture; tl: its
    timeline.json; con: the contract (its data channels of kind `free` are those nothing of the file is keyed from);
    allowance: kit/channels.py allowance(). Returns (the picture (own_strip()), dict(run: the steps over which a
    direction is kept, half a second; traces: one a value that changes, in the timeline's order, with its line, how
    many changes counted, whether it is level, the frame of its first counted change and whether it is drawn))."""
    free = {ch['name'] for ch in (con.get('data') or {}).get('channels') or [] if isinstance(ch, dict) and ch.get('kind') == 'free'}
    run = max(2, int(round(float(tl['fps']) / 2)))
    rows = traced(tl['columns'], free, run, allowance)
    image = own_strip(strip, rows[:TRACES], int(tl['frames']), telemetry)
    return image, dict(run=run, traces=[dict({key: r[key] for key in ('channel', 'component', 'unit', 'keyed', 'extent', 'line', 'counted', 'level', 'first')},
                                             drawn=i < TRACES) for i, r in enumerate(rows)])


def look():
    import bpy
    kit = Path(__file__).resolve().parent
    if str(kit) not in sys.path:
        sys.path.insert(0, str(kit))
    import prooftrack
    import telemetry
    from mathutils import Vector
    from qc import qc_media
    t0 = time.time()
    out = Path('out').resolve()
    con = json.loads((out / 'contracts.json').read_text())
    tl = json.loads((out / 'check' / 'timeline.json').read_text())
    more = json.loads((out / MORE).read_text()) if (out / MORE).is_file() else {}
    if (not isinstance(more, dict) or any(key not in ('windows', 'rows', 'traces', 'frames', 'data') or type(v) is not bool for key, v in more.items())
            or (more.get('data') and not (more.get('windows') or more.get('rows')))):      # (`data` widens what the windows and the rows for events read)
        raise ValueError('out/%s is not what the look can make: %r' % (MORE, more))
    sid, n = tl['shot'], int(tl['frames'])
    shot = next(s for s in con['shots'] if s['id'] == sid)
    sc = bpy.context.scene
    r = sc.render
    W, H = (int(v) for v in (con.get('resolution') or (1920, 1080))[:2])
    r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100
    notes = []
    if sc.camera is None:
        raise ValueError('the look has no camera for ' + sid)
    bent = sc.camera.data.type == 'PANO'

    def shown(ob):
        return ob.type in ('MESH', 'CURVE', 'SURFACE', 'META', 'FONT', 'VOLUME', 'POINTCLOUD', 'CURVES') and not ob.hide_render

    sc.frame_set(1)
    dg = bpy.context.evaluated_depsgraph_get()

    def points_of(name):
        """Places on an object, in its own space: corners of its mesh spread over it, else the corners of its box."""
        eo = bpy.data.objects[name].evaluated_get(dg)
        me = eo.data if eo.type == 'MESH' else None
        if me is not None and len(me.vertices) >= 8 and not bent:
            co = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get('co', co)
            co = co.reshape(-1, 3)
            return co[np.unique(np.linspace(0, len(co) - 1, min(len(co), POINTS)).astype(int))].astype(np.float64)
        return np.array([list(c) for c in eo.bound_box], np.float64)

    things, unbound = [], []
    for i, t in enumerate(shot.get('targets') or []):
        if isinstance(t, dict) and t.get('part'):
            obs = [ob.name for ob in sc.objects if ob.name.startswith(str(t['part'])) and shown(ob)]
            things.append(dict(name=str(t['part']), kind='target', target=i, objects=obs[:OBJECTS], found=bool(obs), window=t.get('window'),
                               mode=t.get('mode'), min_px=t.get('min_px'), what=t.get('what'), more=max(0, len(obs) - OBJECTS)))
    for ch in (con.get('data') or {}).get('channels') or []:
        to = str(ch.get('to') or '').split('.')[0].split('[')[0]
        ob = bpy.data.objects.get(to) if to else None
        if ob is None:                                         # a channel that moves nothing of this file: a number without a picture
            unbound.append(dict(channel=ch['name'], to=ch.get('to'), what=ch.get('what')))
            continue
        if ob == sc.camera or sc.camera in ob.children_recursive:
            # the camera hangs on it: what this channel does shows as the camera's own motion (`camera` below), not as a thing
            notes.append('the camera rides %s (channel %s)' % (ob.name, ch['name']))
            things.append(dict(name=ob.name, kind='carrier', channel=ch['name'], objects=[], found=True))
            continue
        obs = [o.name for o in [ob] + list(ob.children_recursive) if shown(o)]
        things.append(dict(name=ob.name, kind='bound', channel=ch['name'], objects=obs[:OBJECTS], found=True, origin=ob.name,
                           what=ch.get('what'), more=max(0, len(obs) - OBJECTS)))
    local = {name: points_of(name) for t in things for name in t['objects']}
    # What is still beside a thing, for this camera: the world, unless the thing and the camera ride the same rig (a
    # wheel in a cab the camera sits in): then the nearest rig that carries both. `own` is a thing's motion against it.
    def up(ob):
        while ob is not None:
            yield ob
            ob = ob.parent
    rides = [o.name for o in up(sc.camera)]
    for t in things:
        first = bpy.data.objects.get(t.get('origin') or (t['objects'] or [''])[0])
        t['against'] = next((o.name for o in up(first.parent) if o.name in rides), None) if first is not None else None

    def project(world, cam, dgf):
        """World places (N, 3) -> px (N, 2) from the top left, and which of them are in front of the camera."""
        if bent:                                               # the bent lens of a small camera has its own rule (kit/camlike.py)
            px, ok = np.full((len(world), 2), np.nan), np.zeros(len(world), bool)
            for i, p in enumerate(world):
                q = prooftrack.to_view(sc, cam, Vector(p))
                if q.z > 0:
                    px[i], ok[i] = (q.x * W, (1 - q.y) * H), True
            return px, ok
        V = np.array(cam.matrix_world.inverted())
        P = np.array(cam.calc_matrix_camera(dgf, x=W, y=H, scale_x=r.pixel_aspect_x, scale_y=r.pixel_aspect_y))
        v = np.c_[world, np.ones(len(world))] @ V.T
        c = v @ P.T
        w = np.where(np.abs(c[:, 3]) > 1e-12, c[:, 3], np.nan)
        return np.stack([(c[:, 0] / w * 0.5 + 0.5) * W, (1 - (c[:, 1] / w * 0.5 + 0.5)) * H], axis=1), -v[:, 2] > 1e-6

    # the rule above against Blender's own, once, on the first frame: where they differ the slow one is used for all
    cam = sc.camera.evaluated_get(dg)
    probe = np.array([list(cam.matrix_world @ Vector((x, y, -5.0))) for x in (-1.0, 0.0, 1.0) for y in (-0.5, 0.0, 0.5)])
    mine, _ = project(probe, cam, dg)
    theirs = np.array([[q.x * W, (1 - q.y) * H] for q in (prooftrack.to_view(sc, cam, Vector(p)) for p in probe)])
    if not bent and not np.allclose(mine, theirs, atol=0.05):
        notes.append('the fast projection differs from Blender\'s by %.2f px: the slow one is used' % float(np.abs(mine - theirs).max()))
        bent = True                                            # (only the name of the switch: every point through to_view)
    # ---- every frame: the points of every thing, its origin, and a far point for the camera by itself
    boxes = np.full((len(things), n, 4), np.nan)
    origin = np.full((len(things), n, 2), np.nan)
    still = np.full((len(things), n, 2), np.nan)               # a point that stays where each thing was at first
    anchor = np.full((len(things), 3), np.nan)                 # in the world, or in the space of the rig it shares with the camera
    spans = [[] for _ in things]
    pts = [np.full((n, sum(len(local[o]) for o in t['objects']), 2), np.nan) for t in things]
    far = np.full((n, 4), np.nan)
    far_point = np.array([list(cam.matrix_world @ Vector((0.0, 0.0, -1.0e4)))])
    near, near_point = np.full((n, 4), np.nan), None
    for f in range(1, n + 1):
        sc.frame_set(f)
        dgf = bpy.context.evaluated_depsgraph_get()
        cam = sc.camera.evaluated_get(dgf)
        q, ok = project(far_point, cam, dgf)
        if ok[0]:
            far[f - 1] = (q[0, 0], q[0, 1], q[0, 0], q[0, 1])
        for k, t in enumerate(things):
            if t.get('origin'):
                mw = np.array(bpy.data.objects[t['origin']].evaluated_get(dgf).matrix_world)
                q, ok = project(mw[:3, 3][None], cam, dgf)
                if ok[0]:
                    origin[k, f - 1] = q[0]
                if f == 1:
                    anchor[k] = mw[:3, 3]
            if not t['objects']:
                continue
            world = []
            for name in t['objects']:
                mw = np.array(bpy.data.objects[name].evaluated_get(dgf).matrix_world)
                world.append(local[name] @ mw[:3, :3].T + mw[:3, 3])
            if f == 1:
                at = 0
                for w in world:
                    spans[k].append((at, at + len(w)))
                    at += len(w)
                anchor[k] = np.concatenate(world).mean(axis=0)
            q, ok = project(np.concatenate(world), cam, dgf)
            if ok.all():                                       # a thing that is partly behind the camera has no box
                x0, y0, x1, y1 = q[:, 0].min(), q[:, 1].min(), q[:, 0].max(), q[:, 1].max()
                if x1 - x0 <= WIDE * W and y1 - y0 <= WIDE * H:
                    boxes[k, f - 1] = (x0, y0, x1, y1)
                    pts[k][f - 1] = q
        have = np.isfinite(anchor).all(axis=1)
        if f == 1 and have.any():                              # a point on the camera's axis as far away as the things are
            eye = np.array(cam.matrix_world)[:3, 3]
            away = float(np.median(np.linalg.norm(anchor[have] - eye, axis=1)))
            near_point, near_m = np.array([list(cam.matrix_world @ Vector((0.0, 0.0, -away)))]), away
        if near_point is not None:
            q, ok = project(near_point, cam, dgf)
            if ok[0]:
                near[f - 1] = (q[0, 0], q[0, 1], q[0, 0], q[0, 1])
        now = anchor.copy()
        for k, t in enumerate(things):
            if t.get('against') and have[k]:
                m = np.array(bpy.data.objects[t['against']].evaluated_get(dgf).matrix_world)
                if f == 1:
                    anchor[k] = np.linalg.solve(m, np.append(anchor[k], 1.0))[:3]
                now[k] = m[:3, :3] @ anchor[k] + m[:3, 3]
        if have.any():
            q, ok = project(now[have], cam, dgf)
            q[~ok] = np.nan
            still[np.flatnonzero(have), f - 1] = q
    t1 = time.time()
    mine = np.full((len(things), n, 4), np.nan)                # every thing's path with the camera's part taken out
    turns = [None] * len(things)                               # and the steps of its surface about its middle
    for k, t in enumerate(things):
        if t['kind'] == 'carrier':
            continue
        have = np.isfinite(boxes[k]).all(axis=1)
        t['by'] = 'box' if have.mean() >= 0.9 else 'origin' if t.get('origin') else 'box'
        if t['by'] == 'origin':                                # a rig with a whole set on it, or with nothing: its own place is what moves
            size_of = summary(boxes[k], (W, H)) if have.any() else {}
            boxes[k] = np.concatenate([origin[k], origin[k]], axis=1)
            t['whole'] = dict(summary(boxes[k], (W, H)), extent=size_of.get('extent'), width=size_of.get('width'), height=size_of.get('height'),
                              box_uhd=size_of.get('box_uhd'))
        else:
            centre = np.stack([(boxes[k][:, 0] + boxes[k][:, 2]) / 2, (boxes[k][:, 1] + boxes[k][:, 3]) / 2], axis=1)
            t['whole'] = dict(summary(boxes[k], (W, H)), **surface(pts[k], centre))
        mine[k] = own(boxes[k], still[k])
        turns[k] = spin(pts[k], np.stack([(boxes[k][:, 0] + boxes[k][:, 2]) / 2, (boxes[k][:, 1] + boxes[k][:, 3]) / 2], axis=1)) if t['by'] == 'box' else None
        t['own'] = {key: v for key, v in summary(mine[k], (W, H)).items() if key in ('seen', 'step_rms', 'step_rms_fast', 'step_max', 'travel')}
        t.update(edges(boxes[k], pts[k], (W, H)) if t['by'] == 'box' else dict(cut_by=None, first_in=None, last_in=None, inside=None, inside_most=None))
        middle = min(n, n // 2 + 1) - 1
        t['area'] = round(sum(outline(pts[k][middle][a:z], (W, H)) for a, z in spans[k]), 1) if t['by'] == 'box' and spans[k] else None
        if t.get('window'):
            t['in_window'] = summary(boxes[k], (W, H), t['window'])
            t['own_in_window'] = {key: v for key, v in summary(mine[k], (W, H), t['window']).items() if key in ('seen', 'step_rms', 'step_max', 'travel')}
            if t['by'] == 'box':
                t['edges_in_window'] = edges(boxes[k], pts[k], (W, H), t['window'])
        # the box at every frame, to a tenth of a pixel: whoever asks a later question of this motion reads it here
        t['path'] = [None if not np.isfinite(b).all() else [round(float(v), 1) for v in b] for b in boxes[k]]
    # ---- how much of the frame moves, and where in the shot nothing does
    seen = [k for k, t in enumerate(things) if t['kind'] != 'carrier' and t['found'] and (t['by'] == 'box' or t.get('objects'))]
    st = stir([mine[k] for k in seen], [pts[k] if things[k]['by'] == 'box' and pts[k].shape[1] else None for k in seen], [boxes[k] for k in seen], (W, H))
    least, run = QUIET * W / 960.0, max(2, int(round(float(tl['fps']) / 2)))
    still_spans = quiet(st, least, run)
    movers_ = [t for t in things if t['kind'] == 'bound' and t.get('area') and ((t['own'].get('travel') or 0) >= 1 or (t['whole'].get('surface_travel') or 0) >= 1)]
    moving = dict(things=len(movers_), share=round(sum(t['area'] for t in movers_) / float(W * H), 4))
    quiet_ = dict(least=round(least, 3), run=run, spans=still_spans, share=round(sum(b - a + 1 for a, b in still_spans) / float(n), 3),
                  stir=[None if not np.isfinite(v) else round(float(v), 2) for v in st])
    camera = dict(far=summary(far, (W, H)), near=summary(near, (W, H)), near_m=round(near_m, 4) if near_point is not None else None, rides=[t['name'] for t in things if t['kind'] == 'carrier'], lens='bent' if sc.camera.data.type == 'PANO' else 'plain',
                  path=[None if not np.isfinite(b).all() else [round(float(b[0]), 2), round(float(b[1]), 2)] for b in far])
    # ---- the events of the plan and of the data, and the things whose motion changes most at each
    before = int(tl.get('before') or 0)
    data_events = []
    try:
        for line in (out / 'data' / 'events.jsonl').read_text().splitlines():
            e = json.loads(line) if line.strip() else None
            if isinstance(e, dict) and isinstance(e.get('t'), (int, float)):
                f = int(np.floor(e['t'] * tl['fps'] - before)) + 1
                if 1 <= f <= n:
                    data_events.append(dict(e, frame=f))
    except (OSError, ValueError):
        data_events = [dict(e) for e in tl.get('events') or []]
    events, left = listed(shot.get('events') or [], data_events, n)
    # (a rig with nothing on it has no picture: its numbers stand with the thing, and it is not listed at an event or in a phase)
    movers = [(k, t) for k, t in enumerate(things) if t['kind'] != 'carrier' and t['found'] and t.get('whole', {}).get('seen')
              and (t['by'] == 'box' or t.get('objects'))]

    def moves_at(frame):
        """The three things whose own motion changes most at a frame, as the table lists them."""
        found = []
        for i_, thing_ in movers:
            near_ = around(mine[i_], frame)
            if near_:
                box_ = boxes[i_, frame - 1]
                mx, my = (box_[0] + box_[2]) / 2, (box_[1] + box_[3]) / 2
                spin_ = spin_around(turns[i_], frame) if turns[i_] is not None else None
                found.append(dict(thing=thing_['name'], turn=round(near_['turn'], 2), travel=round(near_['travel'], 2), step=round(near_['step'], 2),
                                  spin=round(spin_['spin'], 2) if spin_ else None, spin_turn=round(spin_['turn'], 2) if spin_ else None,
                                  inside=bool(0 <= mx <= W and 0 <= my <= H)))
        return sorted(found, key=lambda m: -max(m['turn'], m['spin_turn'] or 0.0))[:3]

    for e in events:
        e['moves'] = moves_at(e['frame'])
        c = around(near if near_point is not None else far, e['frame'])
        if c:
            e['camera'] = dict(turn=round(c['turn'], 3), travel=round(c['travel'], 3), step=round(c['step'], 3))
    # what the windows and the rows for events read (the switches below): the events the contract places; with `data` every event of the data too, one
    # entry a frame, whether the table above lists it or not (the table and its length are the record's form and stay)
    read = events_read(events, data_events, moves_at) if more.get('data') else [e for e in events if e['source'] == 'plan']
    # ---- the processes of the plan: what the things do in the box of each during each of its phases
    phases = []
    for i, pr in enumerate(shot.get('processes') or []):
        bx = pr.get('box') if isinstance(pr, dict) else None
        if not (isinstance(bx, list) and len(bx) == 4 and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in bx)):
            continue
        area = [min(1.0, max(0.0, float(bx[0]))) * W, min(1.0, max(0.0, float(bx[1]))) * H, min(1.0, max(0.0, float(bx[2]))) * W, min(1.0, max(0.0, float(bx[3]))) * H]
        if area[2] - area[0] < 2 or area[3] - area[1] < 2:
            continue
        for ph in pr.get('phases') or []:
            fr = ph.get('frames') if isinstance(ph, dict) else None
            if not (isinstance(fr, list) and len(fr) == 2 and all(type(v) is int for v in fr) and 1 <= fr[0] <= fr[1] <= n):
                continue
            inside = []
            for k, t in movers:
                m = in_phase(mine[k], turns[k], boxes[k], area, fr)
                if m:
                    inside.append(dict(thing=t['name'], k=k, **{key: (None if v is None else round(v, 2)) for key, v in m.items()}))
            inside.sort(key=lambda m: -max(m['step_max'] or 0.0, m['spin_max'] or 0.0))
            phases.append(dict(process=i + 1, what=' '.join(str(pr.get('what') or '').split())[:200], phase=' '.join(str(ph.get('phase') or '').split())[:80],
                               frames=[int(fr[0]), int(fr[1])], box=[int(round(v)) for v in area], things=inside[:8]))
    # ---- bursts: the short phases of the plan's processes first, the targets, then the bound things that travel most; a rig followed by its own place is on the strip
    order = [k for k, t in enumerate(things) if t['kind'] == 'target' and t['found'] and t['by'] == 'box']
    rest = [k for k, t in enumerate(things) if t['kind'] == 'bound' and t['by'] == 'box' and t['objects'] and t['whole']['travel'] is not None
            and (t['whole']['inframe'] or 0) > 0 and (t['whole']['extent'] or 0) <= 2 * MOST and t['own']['travel'] is not None]
    order += sorted(rest, key=lambda k: -max(things[k]['own']['travel'] or 0.0, things[k]['whole'].get('surface_travel') or 0.0))
    frames_of_events = [e['frame'] for e in events if e['source'] == 'plan']
    plan = []
    for ph in phases:
        if ph['frames'][1] - ph['frames'][0] + 1 <= SHORT and len(plan) < ROWS // 2:
            top = ph['things'][0]['k'] if ph['things'] else None
            st = None
            if top is not None:
                c = np.asarray(mine[top], np.float64)[:, :2]
                st = np.hypot(*np.diff(c, axis=0).T)
                if turns[top] is not None:
                    st = np.fmax(st, turns[top])
            place, over = phase_cut(ph['box'], (W, H))
            ph['row'] = 'ABCDEFGHIJKLMNOP'[len(plan)]
            plan.append(dict(frames=phase_frames(ph['frames'], n, st), cut=list(place), larger=over, row=ph['row'], kind='phase',
                             thing='process %d, %s' % (ph['process'], ph['phase'])))
    for ph in phases:
        for m in ph['things']:
            m.pop('k')
    for k in order:
        t = things[k]
        b = burst_of(boxes[k], n, (W, H), t.get('window'), frames_of_events if t['kind'] == 'target' else ())
        if b and len(plan) < ROWS:
            plan.append(dict(b, row='ABCDEFGHIJKLMNOP'[len(plan)], thing=t['name'], kind=t['kind']))
    for_events = None
    if more.get('rows'):                                       # a row at the size of the film for every event of the plan that no row shows so
        index = {t['name']: k for k, t in movers}
        asked = []
        for e in read:
            m = next((m for m in e.get('moves') or [] if m['inside']), None)      # the thing whose own motion changes most there, in the frame
            asked.append(dict(frame=e['frame'], kind=e.get('kind'), source=e['source'], thing=m['thing'] if m else None,
                              turn=max(m['turn'], m['spin_turn'] or 0.0) if m else None,
                              at=shown_in(plan, e['frame'], boxes[index[m['thing']], e['frame'] - 1]) if m else None,
                              **({'count': e['count']} if e['source'] == 'data' else {})))
        parts, _ = event_rows(asked, n)
        names, end = [], None
        for part in parts:
            a, z = part['frames']
            first = sorted(part['events'], key=lambda i: -asked[i]['turn'])
            # (a part with no event of its own holds the frames after the events of the part before it: the same things)
            names = list(dict.fromkeys(asked[i]['thing'] for i in first)) or (names if end == a - 1 else [])
            end = z
            for some in ([names, names[:1]] if len(names) > 1 else [names] if names else []):
                at_frames = [asked[i]['frame'] for i in part['events'] if asked[i]['thing'] in some]
                place, over = event_cut(np.stack([boxes[index[name]] for name in some]), a, z, at_frames, (W, H))
                inside = {i: place is not None and within(boxes[index[asked[i]['thing']], asked[i]['frame'] - 1], place) for i in part['events']}
                if place and all(inside.values()):             # (else: the things of its events do not fit one cut: the one whose motion changes most)
                    break
            if not names or not place:
                continue
            row = letter(len(plan))
            plan.append(dict(frames=[a, z], cut=list(place), larger=over, row=row, thing=' and '.join(some), kind='event',
                             events=sorted({asked[i]['frame'] for i in part['events']}) if more.get('data') else sorted(asked[i]['frame'] for i in part['events'])))
            for i in part['events']:                             # is the thing of each event inside this cut at its frame?
                asked[i]['row' if inside[i] else 'outside'] = row
            names = list(some)
        for_events = dict(events=asked, frames=sum(b['frames'][1] - b['frames'][0] + 1 for b in plan if b['kind'] == 'event'))
    try:                                                       # a look made again after a change shows what the look before showed:
        before_look = json.loads((out / 'look_before.json').read_text())      # the same things, frames and places, row by row
    except (OSError, ValueError):
        before_look = None
    if before_look and not (before_look.get('shot') == sid and before_look.get('size') == [W, H]):
        before_look = None
    if before_look:
        plan = [dict(row=b['row'], thing=b['thing'], kind=b['kind'], frames=[int(v) for v in b['frames']], cut=[int(v) for v in b['cut']],
                     larger=bool(b.get('larger')), like=True, **({'events': [int(v) for v in b['events']]} if b.get('kind') == 'event' else {}))
                for b in before_look.get('bursts') or []
                if (b.get('kind') in ('phase', 'event') or any(t['name'] == b['thing'] and t['kind'] == b['kind'] for t in things))
                and 1 <= int(b['frames'][0]) <= int(b['frames'][1]) <= n]
        plan = [b for b in plan if b['kind'] != 'event'][:ROWS] + [b for b in plan if b['kind'] == 'event' and more.get('rows')]
        if for_events:                                         # where each event of the plan as it is now stands in the rows of the look before
            for e in for_events['events']:
                for key in ('row', 'outside'):
                    e.pop(key, None)
                box = boxes[index[e['thing']], e['frame'] - 1] if e['thing'] else None
                e['at'] = shown_in([b for b in plan if b['kind'] != 'event'], e['frame'], box) if e['thing'] else None
                if e['thing'] and not e['at']:
                    e['row'] = shown_in([b for b in plan if b['kind'] == 'event'], e['frame'], box)
                    if not e['row']:
                        e.pop('row')
            for_events['frames'] = sum(b['frames'][1] - b['frames'][0] + 1 for b in plan if b['kind'] == 'event')
        notes.append('the bursts are those of the look before: the same things, frames and places')
    for ph in phases:                                          # which row shows a phase, in the sheet as it is made
        ph['row'] = next((b['row'] for b in plan if b['kind'] == 'phase' and b['thing'] == 'process %d, %s' % (ph['process'], ph['phase'])), None)
    rows, made = [], 0
    try:
        import cuda_setup
        cuda_setup.enable_cuda(sc)
        if r.engine == 'CYCLES':
            sc.cycles.samples = SAMPLES
            sc.cycles.use_denoising = False
            sc.cycles.use_adaptive_sampling = False
        r.use_border, r.use_crop_to_border, r.use_persistent_data = True, True, True
        r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.color_depth = 'PNG', 'RGB', '8'
        r.use_file_extension, r.use_overwrite = True, True
        (out / 'look').mkdir(exist_ok=True)
        for b in plan:
            x0, y0, x1, y1 = b['cut']
            r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0 / W, x1 / W, 1 - y1 / H, 1 - y0 / H
            files = []
            for f in range(b['frames'][0], b['frames'][1] + 1):
                sc.frame_set(f)
                r.filepath = str(out / 'look' / ('%s_%04d' % (b['row'], f)))
                bpy.ops.render.render(write_still=True)
                files.append(out / 'look' / ('%s_%04d.png' % (b['row'], f)))
            head = telemetry.read_png(files[0])
            wh = (int(head.shape[1]), int(head.shape[0]))
            pics = qc_media.read_images(qc_media.ffmpeg(), files, wh)
            if any(p is None for p in pics):
                raise ValueError('a cut of row %s is missing' % b['row'])
            b['size'] = list(wh)
            t = next((t for t in things if t['name'] == b['thing'] and t['kind'] == b['kind']), None)
            s = (t.get('in_window') or t['whole']) if t else {}
            label = '%s  %s  frames %d to %d  cut 1:1 at (%d, %d) %d x %d of %d x %d%s%s' % (
                b['kind'], b['thing'], b['frames'][0], b['frames'][1], x0, y0, wh[0], wh[1], W, H,
                '   size %.0f x %.0f px' % (s['width'], s['height']) if s.get('width') is not None else '',
                '' if not b['larger'] else '   (the middle of its box)' if b['kind'] == 'phase' else '   (it leaves the cut)')
            if b['kind'] == 'event':
                label += '   events at %s' % ', '.join(str(f) for f in b['events']) if b['events'] else '   after the events of the row before'
            rows.append(dict(letter=b['row'], label=label, frames=list(range(b['frames'][0], b['frames'][1] + 1)), pics=pics))
            made += len(files)
    except Exception as e:                                      # the numbers stand without the pictures; the look says which it has
        import traceback
        traceback.print_exc()
        notes.append('the bursts stopped: %s' % repr(e)[:300])
    check = out / 'check'
    check.mkdir(exist_ok=True)
    for old in check.glob('look[0-9]*.png'):                     # of a look made here before
        old.unlink()
    listed_sheets = []
    for i, (image, data, letters) in enumerate(sheets(rows, telemetry.DARK['text'], telemetry.DARK['axis'], telemetry.DARK['bg'], telemetry,
                                                      [s['rows'] for s in (before_look or {}).get('sheets') or []]), 1):
        (check / ('look%d.png' % i)).write_bytes(data)
        listed_sheets.append(dict(file='look%d.png' % i, size=list(image.shape[1::-1]), bytes=len(data), rows=letters))
        for b in plan:
            if b['row'] in letters:
                b['sheet'] = i
    for t in things:
        if t['kind'] == 'target' and not t['found']:
            notes.append('no object of this file is named %s: the blockout does not show this target by name' % t['name'])
    beyond = {}
    for old in list(check.glob('windows[0-9]*.png')) + list(check.glob('frames[0-9]*.png')) + [check / 'look_strip.png']:      # of a look made here before
        if old.is_file():
            old.unlink()
    marks = marks_of(read)                                     # the frames at which an event stands, and who places it
    of_plan, of_data = sorted({e['frame'] for e in read if e['source'] == 'plan'}), sorted(e['frame'] for e in read if e['source'] == 'data')
    beside = dict(data=of_data) if more.get('data') else {}      # (in the records below: the frames at which the data holds an event)

    def small(frames, marks, title, name, was, bars=True):
        """Pictures of the draft's own frames, eight to a row in order, as out/check/<name><i>.png: [dict(file, size,
        bytes, rows)]. was: the same record of the look before (no picture here holds rows of two of its pictures)."""
        rows_s, made_s = window_rows(frames, marks, bars=bars), []
        if rows_s:
            files = [out / 'draft' / ('f%04d.png' % f) for f in frames]
            head = telemetry.read_png(files[0])
            pics = qc_media.read_images(qc_media.ffmpeg(), files, (int(head.shape[1]), int(head.shape[0])))
            if any(p is None for p in pics):
                raise ValueError('a frame of the draft is missing for the pictures %s' % name)
            for i, wrow in enumerate(rows_s):
                wrow['pics'] = pics[i * ACROSS:(i + 1) * ACROSS]
            like = [[r[0] for r in s['rows']] for s in (was or {}).get('sheets') or []]
            for i, (image, data, part) in enumerate(window_sheets(rows_s, title, telemetry, like), 1):
                (check / ('%s%d.png' % (name, i))).write_bytes(data)
                made_s.append(dict(file='%s%d.png' % (name, i), size=list(image.shape[1::-1]), bytes=len(data), rows=[r['frames'] for r in part]))
        return made_s

    if more.get('windows'):                                    # a window for every event of the plan: the frames the strip does not show whole
        was = (before_look or {}).get('windows')
        frames, whole = windows_more(n, tl['shown'], marks)
        if was:                                                # the frames of the look before, in its pictures
            frames = [int(f) for f in was['frames'] if 1 <= int(f) <= n]
        if more.get('frames'):                                 # every frame of the shot is pictured: no window needs a picture of its own
            frames = []
        title = ('%s   windows around events: the frame - %d to + %d      orange number: the contract places an event at this frame      bar: not the '
                 'neighbour of the frame before' % (sid, WINDOW // 2, WINDOW - WINDOW // 2 - 1))
        if more.get('data'):
            title = ('%s   windows around events: frame - %d to + %d   orange number: the contract places an event there   blue: only the data holds one   '
                     'bar: no neighbour before' % (sid, WINDOW // 2, WINDOW - WINDOW // 2 - 1))
        beyond['windows'] = dict(width=WINDOW, events=of_plan, whole_in_strip=whole, frames=frames, sheets=small(frames, marks, title, 'windows', was),
                                 **({'every_frame': True} if more.get('frames') else {}), **beside)
        if was and frames:
            notes.append('the windows are those of the look before: the same frames in the same pictures')
    if more.get('frames'):                                     # every frame of the shot once: coverage, whatever the lists of events hold
        inked = marks if more.get('windows') else {}           # (the numbers of the events are in colour only with the windows: by itself this rests on no list)
        title = '%s   every frame of the shot: f1 to f%d%s%s' % (sid, n, '      orange number: the contract places an event at this frame' if inked else '',
                                                                 '      blue number: only the data holds one there' if inked and more.get('data') else '')
        beyond['every_frame'] = dict(frames=n, events=of_plan if inked else [], sheets=small(list(range(1, n + 1)), inked, title, 'frames', (before_look or {}).get('every_frame'), bars=False),
                                     **(beside if more.get('windows') else {}))
    if more.get('traces'):                                     # the strip with its traces drawn by the changes that count
        import channels
        image, said = strip_more(telemetry.read_png(check / 'motion.png'), tl, con, telemetry, channels.allowance)
        data = telemetry.png_bytes(image, 6)
        (check / 'look_strip.png').write_bytes(data)
        beyond['strip'] = dict(file='look_strip.png', size=list(image.shape[1::-1]), bytes=len(data), **said)
    if for_events:
        beyond['rows_for_events'] = for_events
    if more:
        beyond['more'] = more
    res = dict(shot=sid, frames=n, fps=tl['fps'], size=[W, H], pin=tl.get('pin'), camera=camera, things=things, unbound=unbound, events=events, events_not_listed=left,
               moving=moving, quiet=quiet_, phases=phases,
               bursts=[b for b in plan if any(x['letter'] == b['row'] for x in rows)], sheets=listed_sheets,
               limits=dict(px=SHEET_PX, bytes=SHEET_BYTES), samples=SAMPLES,
               shutter=r.motion_blur_shutter if r.use_motion_blur else 0, notes=notes,
               seconds=dict(follow=round(t1 - t0, 1), bursts=round(time.time() - t1, 1), all=round(time.time() - t0, 1)), stills=made, **beyond)
    (check / 'look.json').write_text(json.dumps(res, allow_nan=False))
    print('MOTIONLOOK %s: %d things, %d events, %d rows (%d stills) on %d sheet(s), follow %.1f s, bursts %.1f s' % (
        sid, len(things), len(events), len(rows), made, len(listed_sheets), t1 - t0, time.time() - t1))
    for line in notes:
        print('MOTIONLOOK note: ' + line)


if __name__ == '__main__':
    look()
