# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The switches below the key of the look at the motion (config `motion_look_windows`, `motion_look_rows`,
`motion_look_traces`, `motion_look_frames`, `motion_look_data_events`; lanework/motionlook.py, kit/motionsee.py).
Sections 1 to 8: no scene, no Blender, the kit's own functions and the module's reading of a view. Section 9:
stand-in scenes with real views (_look_plug.py).

1. The keys: each is true or false, anything else stops a scene at its start with a sentence; more() names those
   that are on. The numbers the look takes from the strip are the strip's own (kit/motiondraft.py: the width of a
   window, the pictures across, the traces drawn and their columns), and the window the look places around a frame
   is the one the strip's own rule places. The strip's program is the base's file, byte for byte.
2. Windows: for every event its whole window (the frame - 4 to + 3) is whole in the strip or whole in the look's
   further pictures; a frame is pictured there once; nothing but such windows is pictured; with an event at every
   frame they hold at most the shot. Rows of eight in order; the pictures are packed inside what a seat gets as it
   is (px and bytes), every row whole in one picture, pixel for pixel; an event's number is in colour and a bar
   marks a frame that is not the neighbour of the one before; the rows of an earlier look's pictures stay apart; a
   row over the limits by itself is an error.
3. Rows for events: every event with a thing that no row shows is in exactly one row; its frames are those a burst
   takes around a moment (the frame - 3 to + 4); rows that meet are one run, a row every eight frames, so a frame is
   in one such row at most and all of them are at most the shot. The cut of such a row is no wider than a cut of
   the bursts whatever its length, and where the things travel too far for one cut it is around them at the event.
4. The least size of a change on the look's own strip (counted(), traced(), own_strip()), on a strip drawn by the
   kit's own sheet(): a rest that carries rounding is one level grey line with its range beside it; a keyed value
   whose whole range is under the line too, and it stays in the record, value for value; a slow creep that adds up
   over the line counts (as single steps where it is slower than the line in half a second, as one rise where it
   is not); a late start is drawn as late as it is; the tail of a body that settles counts once more, later than
   half a second, as one step alone; a channel nothing is keyed from counts whatever its size, and only rounding is
   taken out of it. The picture is the strip's down to its line of pixels; a trace is drawn where the strip draws
   it.
5. The lane: a view that made what was asked is taken, one that made less or more is not; planted views are
   refused. The seat gets the look's own strip under the strip's name, then the windows, then the bursts; the
   question says each, with no marker left; the table of the question is the same with the windows and the own
   strip, and names the rows for events. The question of a check names the windows of both versions. The orders
   of a revision session name what the folder of the look holds beyond the strip and the bursts.
6. With every key absent: the question of both seats and of a check is, byte for byte, the one the cards gave
   before they had the markers of the switches, and the pictures are the strip and the bursts.
7. Every frame (`motion_look_frames`): the pictures hold every frame of the shot once, in order, eight to a row,
   packed inside what a seat gets as it is; no bar stands before a frame (none is missing between two) and no
   number is in colour by itself (it rests on no list of events); with the windows too the windows have no
   pictures of their own, the question says that every window is whole in the pictures of every frame, and the
   numbers of the contract's events are in colour there. The card says that these pictures are coverage, not the
   size of the film. A view whose pictures do not hold every frame once is refused.
8. The data's events (`motion_look_data_events`): the key is refused without the windows or the rows for events.
   What the two read is every event the contract places and one entry a frame of ALL the data's events, whether
   the table lists them or not (events_read()), each with the things that move most at its frame; the contract's
   colour stands where both place an event (marks_of()). With an event at every frame the rows for events are the
   shot's own frames once and the pictures of windows hold at most the shot. A view that was asked for the data's
   events says their frames; one that does not, or whose rows read another source, or whose pictures of every
   frame do not say the data's frames as its windows do, is refused. The question says
   both sources (the windows, the colours, the rows, the table's lines by source, a check, the orders); the
   record's table of events is not touched.
9. Scenes with the real views: without a switch the view task gets no file for them and the look has none of
   their keys; with the windows and the own strip the record of the look as it was is the same and the seats get
   the own strip (its pictures are not held byte for byte here: two scenes of the stand-in world do not always
   render a shot to the same pixels; one view with and without the switches is the line's job with real views);
   with the rows for events the rows of the look as it was come first, unchanged, and every event the contract
   places is in a row at the size of the film or named as in none. In a scene whose shots are longer than a strip shows, with an event in every eight frames, the view makes
   the pictures of the windows itself and ends as a view does: they hold the whole window of every event the strip
   does not show whole, each frame once, inside the limits; the record names them, the seat gets them and the
   question says them. With every frame alone the seats get the pictures of every frame of the shot, with no bar
   and no number in colour, and the record of the look as it was is the same; with every frame and the windows on
   the longer shots no window has a picture of its own and the number of an event's frame is in colour. With the
   data's events the record's table of events, and the question's table up to its rows, are those of the scene
   without a switch; the windows say the frames of the data's events and keep the contract's apart; the rows for
   events list the contract's events and then one entry a frame of the data's; where both place an event the
   number is orange, where only the data holds one it is blue (the stand-in's shots of 12 frames may hold no event of
   the data; the longer shots hold some, alone at a frame, and the rows above are held on them: with the windows and
   the rows, and with every frame too)."""
import hashlib
import inspect
import json
import os
import re
import sys
import types

import numpy as np

import _look as L
from _look import rj

sys.path.insert(0, str(L.tree / 'kit'))
import ask  # noqa: E402
import channels  # noqa: E402  (the kit's data lane: allowance())
import motionlook  # noqa: E402
import motionsee  # noqa: E402
import telemetry  # noqa: E402
from kit import motiondraft  # noqa: E402  (the strip's own program)

base = L.root('look_more')
print(base, flush=True)
INK, DIM, AXIS, BG = telemetry.DARK['text'], telemetry.DARK['dim'], telemetry.DARK['axis'], telemetry.DARK['bg']
BLUE, ORANGE = telemetry.SERIES[0], telemetry.SERIES[1]
rng = np.random.default_rng(11)
KEYS = ('motion_look_windows', 'motion_look_rows', 'motion_look_traces')
ALL = dict(windows=True, rows=True, traces=True)
MOST, BURST = motionsee.MOST, motionsee.BURST

# ---------------------------------------------------------------- 1. the keys, and the strip's own numbers
ok = dict(data=True, mode='team', motion_look='report')
for cfg in [dict(ok), dict(ok, **dict.fromkeys(KEYS, True)), dict(ok, **dict.fromkeys(KEYS, False)), dict(mode='solo', motion_look_windows=True)] \
        + [dict(ok, **{key: v}) for key in KEYS for v in (True, False)]:
    motionlook.validate(cfg)
for key in KEYS:
    for bad in (1, 0, 'true', 'on', None, [True]):
        try:
            motionlook.validate(dict(ok, **{key: bad}))
        except ValueError as e:
            assert '"%s" is true or false' % key in str(e), str(e)
        else:
            raise AssertionError('accepted: %s = %r' % (key, bad))
assert motionlook.more({}) == {} == motionlook.more(dict(ok)) == motionlook.more(dict(ok, **dict.fromkeys(KEYS, False)))
assert motionlook.more(dict(ok, **dict.fromkeys(KEYS, True))) == ALL, 'more() does not name the switches that are on'
assert [motionlook.more(dict(ok, **{key: True})) for key in KEYS] == [dict(windows=True), dict(rows=True), dict(traces=True)]
sig = inspect.signature
assert motionsee.WINDOW == sig(motiondraft.windows).parameters['width'].default, 'a window of the look is not as wide as a window of the strip'
assert motionsee.ACROSS == sig(motiondraft.strip).parameters['across'].default, 'the look lays other pictures across than the strip'
assert motionsee.TRACES == motionlook.TRACES and 'traces = varying[:%d]' % motionsee.TRACES in inspect.getsource(motiondraft.sheet), 'the look draws another number of traces than the strip'
assert 'x = np.arange(w - %d)' % motionlook.TRACE_MARGIN in inspect.getsource(motiondraft.sheet) and 'x = np.arange(W - %d)' % motionlook.TRACE_MARGIN in inspect.getsource(motionsee.own_strip), \
    'a trace of the look has another number of columns than a trace of the strip'
assert motionsee.MORE == 'look_more.json' and "(out / MORE).is_file()" in inspect.getsource(motionsee.look), 'the look reads its switches from another place'
for n in list(range(1, 70)) + [96, 240, 1000]:
    for f in range(1, n + 1):
        a, z = motionsee.window_of(f, n)
        assert motiondraft.windows(n, [f], rows=1) == list(range(a, z + 1)), 'the look places another window around frame %d of %d than the strip: %r' % (f, n, (a, z))
BASE_STRIP = 'fd9a36f751db48e0b76a4cc80c459e48990135a4ff979ebb2b713cb18d1260ad'      # kit/motiondraft.py of the base (layout/v0.1.0, 84f8122)
assert hashlib.sha256((L.tree / 'kit/motiondraft.py').read_bytes()).hexdigest() == BASE_STRIP, \
    'kit/motiondraft.py is not the base\'s file: the strip that lanework/motionrank.py shows too is the owner\'s to change, and the look draws its own'
print('1 ok: the keys are true or false; the look\'s window, pictures across, traces and columns are the strip\'s own; the strip\'s program is the base\'s file', flush=True)

# ---------------------------------------------------------------- 2. windows
with_more = 0
for _ in range(500):
    n = int(rng.integers(33, 400))
    ev = sorted({int(f) for f in rng.integers(1, n + 1, int(rng.integers(0, 13)))})
    shown = motiondraft.windows(n, ev + [int(f) for f in rng.integers(1, n + 1, int(rng.integers(0, 6)))])
    frames, whole = motionsee.windows_more(n, shown, ev)
    assert frames == sorted(set(frames)) and all(1 <= f <= n for f in frames) and len(frames) <= n, 'a frame is pictured twice, or outside the shot'
    want = set()
    for f in ev:
        a, z = motionsee.window_of(f, n)
        w = set(range(a, z + 1))
        assert (w <= set(shown)) == (f in whole), 'the look says of a window that the strip shows it whole when it does not, or the other way: frame %d of %d' % (f, n)
        assert w <= set(shown) or w <= set(frames), 'an event has its whole window neither in the strip nor in the further pictures: frame %d of %d' % (f, n)
        want |= set() if f in whole else w
    assert set(frames) == want, 'frames are pictured that are no window of an event'
    with_more += bool(frames)
assert with_more > 300, with_more
assert motionsee.windows_more(24, list(range(1, 25)), [3, 20, 0, 99]) == ([], [3, 20])           # a shot the strip shows whole; an event outside the shot is none
every = motionsee.windows_more(96, motiondraft.windows(96, list(range(1, 97))), list(range(1, 97)))[0]
assert len(every) <= 96 and set(every) | set(motiondraft.windows(96, list(range(1, 97)))) == set(range(1, 97)), 'with an event at every frame the windows are not the shot'
FR = list(range(5, 13)) + list(range(20, 30)) + [40]
wr = motionsee.window_rows(FR, {7: 'plan', 24: 'plan', 40: 'data'})
assert [r['frames'] for r in wr] == [FR[i:i + 8] for i in (0, 8, 16)] and [r['starts'] for r in wr] == [[5], [20], [40]] and [r['events'] for r in wr] == [{7: 'plan'}, {24: 'plan'}, {40: 'data'}], wr


def wrows(frames, events=None, w=240, h=135, noise=True):
    rows = motionsee.window_rows(frames, events or {})
    for r in rows:
        r['pics'] = [rng.integers(0, 256, (h, w, 3), dtype=np.uint8) if noise else np.full((h, w, 3), 40 + f % 100, np.uint8) for f in r['frames']]
    return rows


rows = wrows(list(range(1, 41)) + list(range(50, 106)), {9: 'plan', 30: 'data', 51: 'plan'})      # 12 rows of noise (what a PNG packs worst)
made = motionsee.window_sheets(rows, 'S1   windows around events', telemetry)
assert [r['frames'] for _, _, part in made for r in part] == [r['frames'] for r in rows], 'a row of windows is not whole in exactly one picture, in its order'
folder = base / 'seat'
folder.mkdir()
names = []
for i, (image, data, part) in enumerate(made, 1):
    assert image.shape[1] <= ask.MAX_PX and image.shape[0] <= ask.MAX_PX and len(data) <= ask.MAX_BYTES, 'a picture of windows is over what a seat gets as it is: %r, %d bytes' % (image.shape, len(data))
    names.append('S1_windows%d.png' % i)
    (folder / names[-1]).write_bytes(data)
    back = telemetry.read_png(folder / names[-1])[..., :3]
    assert back.shape[:2] == image.shape[:2] == (26 + len(part) * (135 + 24), 8 * 240)
    for j, r in enumerate(part):                                  # the place window_sheet() gives a row: a line of words, then the pictures with their numbers
        y = 26 + j * (135 + 24)
        for x, (f, p) in enumerate(zip(r['frames'], r['pics'])):
            assert np.array_equal(back[y:y + 135, x * 240:(x + 1) * 240], p), 'a picture of a window is not the draft\'s, pixel for pixel: frame %d' % f
            number = back[y + 135 + 4:y + 135 + 18, x * 240 + 8:x * 240 + 8 + 12 * len(str(f))]
            ink = dict(plan=ORANGE, data=BLUE).get(r['events'].get(f), INK)
            assert (number == ink).all(-1).any() and not any((number == c).all(-1).any() for c in (ORANGE, BLUE, INK) if c != ink), 'the number of frame %d has another colour' % f
            bar = back[y + 135 + 3:y + 135 + 19, x * 240 + 1:x * 240 + 4]
            assert (bar == (INK if f in r['starts'] else BG)).all(), 'the bar before frame %d' % f
assert len(made) > 2, [len(part) for _, _, part in made]
line, receipt = ask.first_message('a question', folder, names)
for x in receipt['pictures']:                                     # a Claude seat: the file itself, not a reduced copy
    assert x['reduced'] is False and x['sent_sha256'] == x['sha256'] == hashlib.sha256((folder / x['name']).read_bytes()).hexdigest(), x
flat = wrows(list(range(1, 49)), noise=False)
assert [[r['frames'][0] for r in part] for _, _, part in motionsee.window_sheets(flat, 'S1', telemetry)] == [[1, 9, 17, 25, 33, 41]]
like = [[1, 9], [17, 25, 33], [41]]
assert [[r['frames'][0] for r in part] for _, _, part in motionsee.window_sheets(flat, 'S1', telemetry, like)] == like
assert [[r['frames'][0] for r in part] for _, _, part in motionsee.window_sheets(flat[:1] + flat[2:], 'S1', telemetry, like)] == [[1], [17, 25, 33], [41]]
for bad in (wrows(list(range(1, 9)), h=ask.MAX_PX, noise=False), wrows(list(range(1, 9)), h=1500)):
    try:
        motionsee.window_sheets(bad, 'S1', telemetry)
    except ValueError as e:
        assert 'over the limits of a picture by itself' in str(e), str(e)
    else:
        raise AssertionError('packed: a row of windows over the limits')
print('2 ok: every event has its whole window in the strip or in the further pictures (%d of 500 shots have some), a frame once; 12 rows of noise are %d pictures of %s rows, '
      'each inside %d px and %d bytes, every row pixel for pixel, an event\'s number in colour; a row over the limits is an error'
      % (with_more, len(made), '/'.join(str(len(part)) for _, _, part in made), ask.MAX_PX, ask.MAX_BYTES), flush=True)

# ---------------------------------------------------------------- 3. rows for events
some = 0
for _ in range(800):
    n = int(rng.integers(1, 200))
    events = []
    for _ in range(int(rng.integers(0, 14))):
        thing = [None, 'a', 'b'][int(rng.integers(0, 3))]
        events.append(dict(frame=int(rng.integers(1, n + 1)), thing=thing, at='A' if thing and rng.random() < 0.3 else None))
    parts, none = motionsee.event_rows(events, n)
    mine = [i for i, e in enumerate(events) if e['thing'] and not e['at']]
    assert none == [i for i, e in enumerate(events) if not e['thing']]
    frames = [f for p in parts for f in range(p['frames'][0], p['frames'][1] + 1)]
    assert frames == sorted(set(frames)) and all(1 <= f <= n for f in frames) and len(frames) <= n, 'a frame is in two rows for events, or outside the shot'
    assert all(1 <= p['frames'][1] - p['frames'][0] + 1 <= BURST for p in parts), 'a row for events is longer than a burst'
    assert sorted(i for p in parts for i in p['events']) == mine, 'an event with a thing that no row shows is not in exactly one row (or one that a row shows got another)'
    assert all(p['frames'][0] <= events[i]['frame'] <= p['frames'][1] for p in parts for i in p['events'])
    want = set()
    for i in mine:
        first = motionsee.burst_at(np.zeros((n, 4)), n, None, [events[i]['frame']])      # the frames a burst takes around a moment
        want |= set(range(first, min(n, first + BURST - 1) + 1))
    assert set(frames) == want, 'the rows for events are not the frames a burst takes around each: the frame - 3 to + 4'
    some += bool(parts)
assert some > 500, some
parts, none = motionsee.event_rows([dict(frame=10, thing='a', at=None), dict(frame=13, thing='b', at=None), dict(frame=60, thing='a', at='B'), dict(frame=70, thing=None, at=None)], 96)
assert parts == [dict(frames=[7, 14], events=[0, 1]), dict(frames=[15, 17], events=[])] and none == [3], (parts, none)      # the frames after an event go on in a row of their own
parts, _ = motionsee.event_rows([dict(frame=f, thing='a', at=None) for f in range(1, 97)], 96)
assert [p['frames'] for p in parts] == [[i, i + 7] for i in range(1, 97, 8)], 'with an event at every frame the rows for events are not the shot once'
SIZE = (1920, 1080)
stay = np.tile(np.array([900.0, 500.0, 940.0, 540.0]), (96, 1))
place, over = motionsee.event_cut(stay[None], 20, 27, [23], SIZE)
assert not over and motionsee.within(stay[22], place) and place[2] - place[0] <= MOST
fast = np.stack([np.array([100.0 + 220 * i, 500.0, 140.0 + 220 * i, 540.0]) for i in range(96)])      # 220 px a frame: eight frames do not fit a cut
whole, _ = motionsee.cut(fast[0:8], 1, SIZE)
place, over = motionsee.event_cut(fast[None], 1, 8, [1], SIZE)
assert over and not motionsee.within(fast[0], whole) and motionsee.within(fast[0], place) and motionsee.within(fast[1], place), \
    'the cut of a row for an event is not around the thing at the event where it travels too far for one cut: %r' % (place,)
for a, z in ((1, 1), (1, 2), (3, 5), (10, 17)):
    place, _ = motionsee.event_cut(fast[None], a, z, [a], SIZE)
    assert place[2] - place[0] <= MOST and place[3] - place[1] <= 2 * MOST, 'a short row for events is cut wider than a cut of the bursts: %r' % (place,)
two = np.stack([stay, stay + 60.0])
place, over = motionsee.event_cut(two, 20, 27, [23], SIZE)
assert not over and motionsee.within(two[0, 22], place) and motionsee.within(two[1, 22], place)
assert not motionsee.within(np.full(4, np.nan), place) and motionsee.event_cut(np.full((1, 96, 4), np.nan), 1, 8, [1], SIZE) == (None, False)
planned = [dict(row='A', frames=[1, 8], cut=[800, 400, 1000, 600]), dict(row='B', frames=[20, 27], cut=[0, 0, 200, 200])]
assert motionsee.shown_in(planned, 4, stay[3]) == 'A' and motionsee.shown_in(planned, 9, stay[8]) is None and motionsee.shown_in(planned, 22, stay[21]) is None
assert [motionsee.letter(i) for i in (0, 15, 25, 26, 27, 51, 52)] == ['A', 'P', 'Z', 'AA', 'AB', 'AZ', 'BA'] and all(motionsee.letter(i) == 'ABCDEFGHIJKLMNOP'[i] for i in range(16))
print('3 ok: every event with a thing that no row shows is in exactly one row for events, the frames a burst takes around it; rows that meet are one run, a frame once, '
      'at most the shot (%d of 800 shots have some); the cut is no wider than a cut of the bursts and is around the thing at the event where it travels too far' % some, flush=True)

# ---------------------------------------------------------------- 4. the least size of a change, on the look's own strip
N, FPS = 96, 24
t = np.arange(N)
rest = 1e-13 * np.where(t % 2, 1.0, -1.0)                         # the rounding a sampler leaves on a value at rest
VALUES = dict(
    still=1.0 + rest,                                             # a body at rest
    nano=0.5 + 3e-7 * np.sin(t / 7.0),                            # a keyed value whose whole range is under the line (0.6 micrometres)
    creep=np.linspace(0.0, 5.1e-6, N),                            # 5 micrometres in four seconds: under the line in every step and in half a second
    rise=np.linspace(0.0, 2.4e-5, N),                             # 24 micrometres in four seconds: under the line in a step, over it in half a second
    late=np.where(t < 40, rest, 0.01 * (t - 39)),                 # at rest up to frame 40, then a centimetre a frame
    tail=np.where(t <= 20, 1.0 - 0.01 * t, 0.8 - 5e-8 * np.minimum(t - 20, 40)),      # falls for 20 frames, then settles by 2 micrometres over 40
    swing=np.sin(t / 5.0),
    torque=4e-7 * (1.0 - t / (N - 1.0)),                          # nothing is keyed from it (kind free): real, and its whole range is under a millionth
    flicker=0.3 + np.where(t % 3 == 0, np.spacing(0.3), 0.0))     # nothing is keyed from it: rounding alone
VALUES.update({'c%d' % i: np.cos(t / (3.0 + i)) for i in range(10)})
FREE = {'torque', 'flicker'}
columns = [dict(channel=name, component=0, unit='N m' if name in FREE else 'm', values=v.tolist(), signed_rate=(np.diff(v) * FPS).tolist(), directions=motiondraft.turns(v),
                extent=float(np.ptp(v)), peak_rate=float(np.max(abs(np.diff(v) * FPS)))) for name, v in VALUES.items()]
columns.insert(3, dict(channel='fixed', component=0, unit='m', values=[2.0] * N, signed_rate=[0.0] * (N - 1), directions=motiondraft.turns(np.full(N, 2.0)), extent=0.0, peak_rate=0.0))
tl = dict(shot='S1', before=0, fps=FPS, frames=N, columns=columns, events=[])
pics = []
for i in range(N):
    p = np.full((135, 240, 3), 30, np.uint8)
    p[40:90, 2 * i:2 * i + 30] = (200, 180, 60)
    pics.append(p)
strip = motiondraft.sheet(pics, tl, [dict(frame=30)])              # the kit's own strip of this shot
con = dict(data=dict(channels=[dict(name=name, kind='free' if name in FREE else 'value') for name in list(VALUES) + ['fixed']]))
kept = json.dumps(tl, sort_keys=True)
image, said = motionsee.strip_more(strip, tl, con, telemetry, channels.allowance)
assert json.dumps(tl, sort_keys=True) == kept, 'the look\'s own strip changed the record of the strip'
changing = [c['channel'] for c in columns if c['extent'] > 0]
assert [x['channel'] for x in said['traces']] == changing and len(changing) == 19 and [x['drawn'] for x in said['traces']] == [True] * 16 + [False] * 3, said['traces']
assert said['run'] == 12, said['run']
by = {x['channel']: x for x in said['traces']}
rows = {r['channel']: r for r in motionsee.traced(columns, FREE, said['run'], channels.allowance)}
T = motionsee.TRACES
H, W = strip.shape[:2]
top = H - 44 - 50 * T                                             # where the strip writes the line of words above its traces
assert image.shape == strip.shape and np.array_equal(image[:top], strip[:top]), 'the look\'s own strip is not the strip\'s picture down to its line of pixels'
col = lambda f: (f - 1) * (W - 464 - 1) / (N - 1.0)               # noqa: E731  (the column of a trace at which frame f stands)


def band(img, name):
    """The part of a strip in which the trace of a value is drawn (its 1456 columns, 45 rows)."""
    y = top + 32 + 50 * changing.index(name)
    return img[y:y + 45, 448:448 + W - 464, :3]


def inks(img, name, a, z):
    """The colours of a trace in the columns a to z."""
    part = band(img, name)[:, int(a):int(z) + 1].reshape(-1, 3)
    return {tuple(int(v) for v in c) for c in part[(part != BG).any(-1)]}


def stretches(img, name, ink):
    """How many stretches of columns of a trace have this colour."""
    has = (band(img, name) == ink).all(-1).any(0)
    return int(has[0]) + int(np.count_nonzero(has[1:] & ~has[:-1]))


def label(img, name):
    y = top + 32 + 50 * changing.index(name)
    return img[y + 28:y + 42, 8:440, :3]


for name in ('still', 'nano', 'flicker'):                         # no change that counts: one level grey line, its range beside it
    assert by[name]['counted'] == 0 and by[name]['level'] and by[name]['first'] is None, '%s: a value with no change that counts is not level: %r' % (name, by[name])
    b = band(image, name)
    assert inks(image, name, 0, W - 465) == {tuple(DIM)} and (b[20:23] == DIM).all() and (b[:20] == BG).all() and (b[23:] == BG).all(), '%s is not drawn as one level grey line' % name
    assert (label(image, name) != BG).any() and (label(strip, name) == BG).all(), 'the range of %s is not written beside its level line' % name
    full = (band(strip, name) != BG).any(-1).any(1)
    assert full[0] and full[39], 'the strip as it is does not draw %s over the whole height of its band' % name      # (what the base's strip does today)
assert by['still']['keyed'] and by['nano']['keyed'] and by['nano']['extent'] < by['nano']['line'] < 2e-6 and abs(by['nano']['extent'] - 6e-7) < 1e-8, by['nano']
assert next(c for c in tl['columns'] if c['channel'] == 'nano')['values'] == VALUES['nano'].tolist(), 'a value under the line is not in the record, value for value'
assert not by['flicker']['keyed'] and not by['torque']['keyed'] and 0 < by['flicker']['extent'] <= 2 * np.spacing(0.3), 'a channel nothing is keyed from is read as keyed: %r' % (by['flicker'],)
x = by['creep']                                                   # under the line in every step: what has added up counts, every 19 steps
assert x['counted'] == 5 and not x['level'] and int(np.count_nonzero(rows['creep']['sign'])) == 5 and set(rows['creep']['sign'].tolist()) == {0, 1}, \
    'a slow creep that adds up over the line does not count as single steps: %r' % (x,)
assert stretches(image, 'creep', BLUE) == 5 and stretches(image, 'creep', ORANGE) == 0 and stretches(strip, 'creep', BLUE) == 1
x, s = by['rise'], rows['rise']['sign']                           # over the line every four steps: one rise from its first counted change to its last
at = np.flatnonzero(s)
assert x['counted'] == 23 and len(at) > 23 and (s[at[0]:at[-1] + 1] == 1).all() and at[0] == 3, 'a slow rise is not drawn as one rise: %r' % (x,)
assert stretches(image, 'rise', BLUE) == 1 and stretches(image, 'rise', ORANGE) == 0
x = by['late']
assert x['first'] == 41 and x['counted'] == N - 40, 'a late start is not counted from the frame it starts at: %r' % (x,)
assert inks(image, 'late', 0, np.floor(col(40))) == {tuple(DIM)} and inks(image, 'late', np.floor(col(40)) + 1, W - 465) == {tuple(BLUE)}, \
    'a late start is not drawn as late as it is: grey up to frame 40, blue from the step to frame 41'
assert inks(strip, 'late', 0, np.floor(col(39))) >= {tuple(BLUE), tuple(ORANGE)}, 'the strip as it is does not colour the rounding of the rest'      # (today)
x, s = by['tail'], rows['tail']['sign']                           # the tail of a body that settles: once more, 25 frames after the fall, one step alone
assert x['counted'] == 21 and s[:20].tolist() == [-1] * 20 and np.flatnonzero(s[20:]).tolist() == [24] and s[44] == -1, \
    'the settling tail does not count once more, as one step alone, later than half a second: %r %r' % (x, np.flatnonzero(s).tolist())
assert stretches(image, 'tail', ORANGE) == 2 and stretches(strip, 'tail', ORANGE) == 1 and len(motiondraft.turns(VALUES['tail'])) == 2
assert inks(image, 'tail', np.floor(col(45)) + 1, np.ceil(col(46)) - 1) == {tuple(ORANGE)} and inks(image, 'tail', np.ceil(col(21)) + 1, np.floor(col(45))) == {tuple(DIM)}
x = by['torque']                                                  # nothing is keyed from it: it counts whatever its size
assert not x['keyed'] and x['counted'] == N - 1 and not x['level'] and x['extent'] < 1e-6 and x['line'] < 1e-20, 'a free channel is held against the line of a key: %r' % (x,)
assert inks(image, 'torque', 0, W - 465) == {tuple(ORANGE)}
as_keyed = {r['channel']: r for r in motionsee.traced(columns, set(), said['run'], channels.allowance)}
assert as_keyed['torque']['level'] and as_keyed['flicker']['level'] and as_keyed['swing']['counted'] == rows['swing']['counted']
for name in ('creep', 'rise', 'late', 'tail', 'swing', 'torque', 'c0', 'c6'):      # a trace is drawn where the strip draws it
    assert np.array_equal((band(image, name) != BG).any(-1), (band(strip, name) != BG).any(-1)), 'the trace of %s is not where the strip draws it' % name
sign, k = motionsee.counted([0.0, 0.5, 0.5, 2.5, 2.4, 0.0], 1.0, 12)
assert (sign.tolist(), k) == ([0, 0, 1, 0, -1], 2), (sign.tolist(), k)      # held against where it last counted: 0 -> 2.5 counts at 2.5, 2.5 -> 0.0 at 0.0
print('4 ok: the look\'s own strip is the strip down to its line of pixels; a rest with rounding, a keyed value under the line (%.1e of %.2e) and a free channel that only rounds '
      'are level with their range beside them; a creep counts as %d single steps, a slow rise as one rise; a late start is blue from frame %d; the settling tail counts once '
      'more, at frame 46; a free channel of range %.0e counts every step' % (by['nano']['extent'], by['nano']['line'], by['creep']['counted'], by['late']['first'], by['torque']['extent']),
      flush=True)

# ---------------------------------------------------------------- 5. the lane
PIN = {'simulate.py': 'a' * 64, 'data/channels.npz': 'b' * 64}
SHOT = dict(id='S1', frames=N, intent='An intent.')
EVENTS = [30, 52, 70, 90]
DATA = [12, 30, 53, 54, 77]                                      # where the data holds events in the views with `data` (30: the contract places one there too)
cards = {name: (L.tree / 'judge' / name).read_text() for name in ('MOTIONLOOK.md', 'MOTIONLOOK_CHECK.md')}
before = {name: text.replace('@WINDOWS@', '').replace('@ROWS@', '') for name, text in cards.items()}      # the cards as they were before the switches had markers
assert cards['MOTIONLOOK.md'].count('@WINDOWS@') == 1 == cards['MOTIONLOOK.md'].count('@ROWS@') == cards['MOTIONLOOK_CHECK.md'].count('@WINDOWS@') and '@ROWS@' not in cards['MOTIONLOOK_CHECK.md'], \
    'a card does not have the markers of the switches once'


def burst_row(x, count=BURST):
    return dict(letter=x, label='bound T%s  frames 1 to %d  cut 1:1 at (0, 0) 96 x 96 of 1920 x 1080' % (x, count), frames=list(range(1, count + 1)),
                pics=[np.full((96, 96, 3), 40 + 20 * i, np.uint8) for i in range(count)])


def view(name, asked=ALL, change=None, shift=0, was=None):
    """A view folder as kit/motiondraft.py and kit/motionsee.py leave it, with what the switches `asked` add (made by the
    kit's own functions) and one planted change. shift: the events stand so many frames later. was: the windows of the
    look before (the look after a change pictures its frames, as the kit does with out/look_before.json)."""
    d = base / name
    check = d / 'work/out/check'
    check.mkdir(parents=True)
    line = dict(json.loads(kept), pin=PIN, size=list(strip.shape[1::-1]), shown=tl['shown'])
    telemetry.write_png(check / 'motion.png', strip)
    sheets = []
    for i, (im, data, letters) in enumerate(motionsee.sheets([burst_row(x) for x in 'ABC'], INK, AXIS, BG, telemetry), 1):
        (check / ('look%d.png' % i)).write_bytes(data)
        sheets.append(dict(file='look%d.png' % i, size=list(im.shape[1::-1]), bytes=len(data), rows=letters))
    bursts = [dict(row=x, thing='T' + x, kind='bound', frames=[1, 8], cut=[0, 0, 96, 96], larger=False, sheet=1) for x in 'AB']
    bursts.append(dict(row='C', thing='TA', kind='event', frames=[49, 56], cut=[0, 0, 96, 96], larger=False, sheet=1, events=[52 + shift]) if asked.get('rows')
                  else dict(row='C', thing='TC', kind='bound', frames=[1, 8], cut=[0, 0, 96, 96], larger=False, sheet=1))
    look = dict(shot='S1', frames=N, fps=FPS, size=[1920, 1080], pin=PIN, camera={}, things=[], events=[], bursts=bursts, sheets=sheets,
                limits=dict(px=motionsee.SHEET_PX, bytes=motionsee.SHEET_BYTES))
    held = dict(data=DATA) if asked.get('data') else {}          # (with the data's events: the frames at which the data holds one)
    both = {f: 'data' for f in DATA} if asked.get('data') else {}
    both.update({f + shift: 'plan' for f in EVENTS})          # (the contract's colour where both place an event)
    if asked.get('frames'):
        own = both if asked.get('windows') else {}
        ers = motionsee.window_rows(list(range(1, N + 1)), own, bars=False)
        for r in ers:
            r['pics'] = [pics[f - 1] for f in r['frames']]
        listed = []
        for i, (im, data, part) in enumerate(motionsee.window_sheets(ers, 'S1   every frame of the shot', telemetry), 1):
            (check / ('frames%d.png' % i)).write_bytes(data)
            listed.append(dict(file='frames%d.png' % i, size=list(im.shape[1::-1]), bytes=len(data), rows=[r['frames'] for r in part]))
        look['every_frame'] = dict(frames=N, events=sorted(f for f in own if own[f] == 'plan'), sheets=listed, **(held if asked.get('windows') else {}))
    if asked.get('windows'):
        marks = both
        frames, whole = motionsee.windows_more(N, tl['shown'], marks)
        frames = [] if asked.get('frames') else was['frames'] if was else frames
        wrs = motionsee.window_rows(frames, marks)
        for r in wrs:
            r['pics'] = [pics[f - 1] for f in r['frames']]
        listed = []
        for i, (im, data, part) in enumerate(motionsee.window_sheets(wrs, 'S1   windows', telemetry, [[r[0] for r in x['rows']] for x in was['sheets']] if was else [[f] for f in frames[::8]]), 1):      # (a row a picture here)
            (check / ('windows%d.png' % i)).write_bytes(data)
            listed.append(dict(file='windows%d.png' % i, size=list(im.shape[1::-1]), bytes=len(data), rows=[r['frames'] for r in part]))
        look['windows'] = dict(width=8, events=sorted(f for f in marks if marks[f] == 'plan'), whole_in_strip=whole, frames=frames, sheets=listed,
                               **({'every_frame': True} if asked.get('frames') else {}), **held)
    if asked.get('rows'):
        look['rows_for_events'] = dict(frames=8, events=[dict(frame=30 + shift, kind='hit', source='plan', thing='TA', turn=3.0, at='A'),
                                                         dict(frame=52 + shift, kind='hit', source='plan', thing='TA', turn=2.0, at=None, row='C'),
                                                         dict(frame=70 + shift, kind='hit', source='plan', thing='TB', turn=1.0, at=None, outside='C'),
                                                         dict(frame=90 + shift, kind='hit', source='plan', thing=None, turn=None, at=None)])
        if asked.get('data'):                                      # one entry a frame of the data's events, after the contract's
            look['rows_for_events']['events'] += [dict(frame=12, kind='contact', source='data', thing='TB', turn=1.5, at='B', count=1),
                                                  dict(frame=30, kind='contact', source='data', thing='TA', turn=3.0, at='A', count=2),
                                                  dict(frame=53, kind='contact', source='data', thing='TA', turn=2.5, at=None, row='C', count=1),
                                                  dict(frame=54, kind=None, source='data', thing='TA', turn=2.2, at=None, row='C', count=1),
                                                  dict(frame=77, kind='contact', source='data', thing=None, turn=None, at=None, count=3)]
            bursts[2]['events'] = [52 + shift, 53, 54]
    if asked.get('traces'):
        data = telemetry.png_bytes(image, 6)
        (check / 'look_strip.png').write_bytes(data)
        look['strip'] = dict(file='look_strip.png', size=list(image.shape[1::-1]), bytes=len(data), **said)
    if asked:
        look['more'] = dict(asked)
    if change:
        change(check, look, line)
    (check / 'look.json').write_text(json.dumps(look))
    (check / 'timeline.json').write_text(json.dumps(line))
    return d, look


d, look = view('all')
assert tl['shown'] == list(range(1, 25)) + list(range(26, 34)), tl['shown']      # (the strip's four windows of this shot: the planned frame 30, then the first turns)
assert look['windows']['whole_in_strip'] == [30] and look['windows']['frames'] == list(range(48, 56)) + list(range(66, 74)) + list(range(86, 94)) and len(look['windows']['sheets']) == 3
k = motionlook.inspect(d / 'work/out', SHOT, PIN, ALL)
assert k == look
got = motionlook.pictures(d, k, 'S1')
assert [name for _, name in got] == ['S1_strip.png', 'S1_windows1.png', 'S1_windows2.png', 'S1_windows3.png', 'S1_bursts1.png'], [name for _, name in got]
assert [src.name for src, _ in got] == ['look_strip.png', 'windows1.png', 'windows2.png', 'windows3.png', 'look1.png'], 'a seat does not get the look\'s own strip under the strip\'s name'
assert [name for _, name in motionlook.pictures(d, k, 'S1', 'BEFORE_')] == ['BEFORE_S1_strip.png', 'BEFORE_S1_windows1.png', 'BEFORE_S1_windows2.png', 'BEFORE_S1_windows3.png', 'BEFORE_S1_bursts1.png']
assert motionlook.window_names(k, '', 'AFTER') == ['AFTER_windows1.png', 'AFTER_windows2.png', 'AFTER_windows3.png']
assert motionlook.digests(d, k, 'S1') == [hashlib.sha256(src.read_bytes()).hexdigest() for src, _ in got] and len(set(motionlook.digests(d, k, 'S1'))) == 5
d0, plain = view('plain', {})
k0 = motionlook.inspect(d0 / 'work/out', SHOT, PIN)
assert k0 == plain and not any(key in plain for key in ('more', 'windows', 'strip', 'rows_for_events'))
assert [(src.name, name) for src, name in motionlook.pictures(d0, k0, 'S1')] == [('motion.png', 'S1_strip.png'), ('look1.png', 'S1_bursts1.png')]
for name, folder_, asked in (('more than asked', d, None), ('more than asked', d, dict(windows=True)), ('more than asked', d, dict(ALL, traces=False)), ('less than asked', d0, ALL),
                             ('less than asked', d0, dict(rows=True))):
    try:
        motionlook.inspect(folder_ / 'work/out', SHOT, PIN, asked)
    except ValueError as e:
        assert 'the look is not the one that was asked for' in str(e), str(e)
    else:
        raise AssertionError('taken as a view: a look that made %s (%r)' % (name, asked))
for asked in (dict(windows=True), dict(rows=True), dict(traces=True), dict(windows=True, traces=True)):
    dd, _ = view('one_' + '_'.join(asked), asked)
    kk = motionlook.inspect(dd / 'work/out', SHOT, PIN, asked)
    assert [key for key in ('windows', 'rows_for_events', 'strip') if key in kk] == [dict(windows='windows', rows='rows_for_events', traces='strip')[key] for key in ALL if key in asked], asked
noise = lambda w, h: rng.integers(0, 256, (h, w, 3), dtype=np.uint8)      # noqa: E731


def put(check, name, img):
    telemetry.write_png(check / name, img)
    return dict(size=list(img.shape[1::-1]), bytes=(check / name).stat().st_size)


WORD = 'the pictures of the windows do not hold every frame of the windows once, in order'
PLANTED = dict(
    frame_twice=(lambda c, k, t: k['windows'].update(frames=k['windows']['frames'][:8] + k['windows']['frames'][:8] + k['windows']['frames'][16:]), WORD),
    frame_order=(lambda c, k, t: k['windows'].update(frames=k['windows']['frames'][::-1]), WORD),
    frame_outside=(lambda c, k, t: k['windows'].update(frames=[0] + k['windows']['frames'][1:]), WORD),
    frame_in_no_picture=(lambda c, k, t: k['windows']['sheets'][1].update(rows=[k['windows']['sheets'][1]['rows'][0][:7]]), WORD),
    row_in_two=(lambda c, k, t: k['windows']['sheets'][1].update(rows=k['windows']['sheets'][0]['rows'] + k['windows']['sheets'][1]['rows']), WORD),
    windows_name=(lambda c, k, t: k['windows']['sheets'][2].update(file='windows.png'), WORD),
    windows_no_file=(lambda c, k, t: (c / 'windows2.png').unlink(), 'windows2.png'),
    windows_px=(lambda c, k, t: k['windows']['sheets'][0].update(put(c, 'windows1.png', telemetry.canvas(ask.MAX_PX + 1, 300, BG))), 'windows1.png is over what a seat gets as it is'),
    windows_bytes=(lambda c, k, t: k['windows']['sheets'][0].update(put(c, 'windows1.png', noise(1900, 700))), 'windows1.png is over what a seat gets as it is'),
    strip_other_size=(lambda c, k, t: k['strip'].update(put(c, 'look_strip.png', telemetry.canvas(1920, 500, BG))), 'the look\'s own strip is not of the size of the strip'),
    strip_other_name=(lambda c, k, t: k['strip'].update(file='motion2.png'), 'the look\'s own strip is not of the size of the strip'),
    strip_no_file=(lambda c, k, t: (c / 'look_strip.png').unlink(), 'look_strip.png'))
for name, (change, word) in PLANTED.items():
    dd, _ = view('planted_' + name, ALL, change)
    try:
        motionlook.inspect(dd / 'work/out', SHOT, PIN, ALL)
    except (ValueError, OSError) as e:
        assert word in str(e), (name, str(e))
    else:
        raise AssertionError('taken as a view: %s' % name)


def filled(which):
    def fill(card, **kw):
        """A card with its markers filled as common/lib.py fill() fills them; a marker that is left stays in the text."""
        text = which[card]
        for key, value in dict(kw, SCENE_LINE='A scene.').items():
            text = text.replace('@%s@' % key, str(value))
        return text
    return fill


def seat_of(which):
    asked = []
    return asked, types.SimpleNamespace(station='data', cfg=dict(fable=True, judge_min=6), ns=dict(jprompt=filled(which), judge=lambda *a, **kw: asked.append(a), judged=lambda seats, minutes: {}))


def asked_of(d, k, which=cards):
    """The question both seats of a look get about this view (Look.ask), as it is sent, and the pictures with it."""
    asked, seat = seat_of(which)
    motionlook.Look.ask(seat, 'r0', {'S1': SHOT}, {'S1': (d, k)})
    assert len(asked) == 2 and asked[0][1] == asked[1][1] and asked[0][2] == asked[1][2], [a[0] for a in asked]
    assert not re.findall(r'@[A-Z][A-Z_0-9]*@', asked[0][1]), 'a marker of the card is left in the question: %s' % re.findall(r'@[A-Z][A-Z_0-9]*@', asked[0][1])
    return asked[0][1], asked[0][2]


text, given = asked_of(d, k)
q = ' '.join(text.split())
assert given == got, 'the seats do not get the look\'s own strip, the windows and the bursts'
assert ('- The windows: S1_windows1.png, S1_windows2.png and S1_windows3.png. For every event the contract places whose own window (the frames from four before it to three after it) '
        'the strip does not show whole, that window whole, small like the strip\'s pictures: 24 frames of the shot (frames 48 to 55, 66 to 73 and 86 to 93), row after row in order, '
        'eight to a row, each with its frame number.') in q, 'the question does not say what the windows show: %s' % q[q.find('- The windows'):][:700]
assert 'The rows go on from one picture to the next. The contract\'s event at frame 30 has its whole window in the strip. - The bursts:' in q, q[q.find('The rows go on'):][:300]
assert 'A row named `event` is cut around the thing whose own motion changes most at an event the contract places and that no other row shows at this size' in q, 'the question does not say what a row for events is'
assert ('A trace is blue (rising) or orange (falling) only where its value has changed by more than its least size since it last counted a change, and grey elsewhere') in q \
    and 'no more than 12 frames apart' in q and '(3 of the 16 traces here). - The windows' in q, 'the question does not say how the look\'s own strip draws its traces: %s' % q[q.find('A trace is'):][:900]
assert 'Row C of the bursts (in S1_bursts1.png): TA, frames 49 to 56, the part of the frame from (0, 0) to (96, 96); a row for the contract\'s event at frame 52.' in q, q[q.find('Row C'):][:300]
assert ('The events the contract places, at the size of the film: row A shows the event at frame 30; row C shows the event at frame 52. Events the contract places that no row shows at '
        'the size of the film: frame 70 (the thing whose motion changes most there, TB, is outside the cut of row C); frame 90 (nothing the data moves changes its motion there inside '
        'the frame).') in q, 'the table does not say which events the rows show: %s' % q[q.find('The events the contract places'):][:700]
both = dict(look)
for key in ('windows', 'strip', 'more'):
    both.pop(key)
assert motionlook.table(both) == motionlook.table(look), 'the table of the question is another with the windows and the look\'s own strip'
assert motionlook.windows_shown(dict(windows=dict(events=[5], whole_in_strip=[5], frames=[], sheets=[])), 'S1') \
    == '\n- The strip shows the frames from four before to three after every event the contract places: there is no further picture of windows.'
assert motionlook.windows_shown(dict(windows=dict(events=[], whole_in_strip=[], frames=[], sheets=[])), 'S1') == '\n- The contract places no event in this shot: there is no further picture of windows.'
assert motionlook.windows_shown(plain, 'S1') == '' == motionlook.rows_shown(plain) == motionlook.traces_shown(plain) == motionlook.windows_both(plain, plain) and motionlook.unshown(plain) == []
assert motionlook.runs_of([5, 6, 7, 9, 12, 13]) == '5 to 7, 9 and 12 to 13'
# a revision session: ORDERS.md names what out/look/ holds beyond the strip and the bursts, and is as it was without the switches
orders = []
seat = types.SimpleNamespace(dir=base / 'orders', orders_text=lambda n, rows: 'ORDERS\n')
for name, shown_ in (('all', (d, k)), ('plain', (d0, k0))):
    seat.dir = base / ('orders_' + name)
    files = motionlook.Look.material(seat, 1, [], {'S1': shown_})
    orders.append((seat.dir / 'r1/ORDERS.md').read_text())
    assert [n for _, n in files] == ['out/ORDERS.md'] + ['out/look/' + n for _, n in motionlook.pictures(*shown_, 'S1')] + ['out/look/S1_look.json'], files
assert orders[1] == 'ORDERS\n', 'without the switches the orders of a revision session are not as they were'
assert orders[0].startswith('ORDERS\n\nWhat `out/look/` holds beyond the strip and the bursts:\n\n- `S1_windows1.png`, `S1_windows2.png`, `S1_windows3.png`: shot S1, '), \
    'the orders of a revision session do not name what the folder of the look holds beyond the strip and the bursts: %s' % orders[0][:300]
assert '- `S1_strip.png`: its traces are drawn with a least size' in orders[0] and '- In the bursts of shot S1 a row named `event`' in orders[0] and orders[0].count('\n- ') == 3
# a check: the windows of both versions, by name
d1, look1 = view('after', ALL, shift=1, was=look['windows'])      # the change moved every event one frame: the look after shows the frames of the look before
k1 = motionlook.inspect(d1 / 'work/out', SHOT, PIN, ALL)
assert k1['windows']['frames'] == look['windows']['frames'] and k1['windows']['events'] == [f + 1 for f in EVENTS] and [x['rows'] for x in k1['windows']['sheets']] == [x['rows'] for x in look['windows']['sheets']]


def check_of(d0_, k0_, d1_, k1_, which=cards):
    asked, seat = seat_of(which)
    motionlook.Look.check(seat, 1, [], {'S1': (d0_, k0_)}, {'S1': (d1_, k1_)}, {'S1': SHOT}, 'sim_a')
    assert len(asked) == 2 and asked[0][1] == asked[1][1] and not re.findall(r'@[A-Z][A-Z_0-9]*@', asked[0][1]), [a[0] for a in asked]
    return asked[0][1], [name for _, name in asked[0][2]]


text, names = check_of(d, k, d1, k1)
qc = ' '.join(text.split())
assert names == ['BEFORE_strip.png', 'BEFORE_windows1.png', 'BEFORE_windows2.png', 'BEFORE_windows3.png', 'BEFORE_bursts1.png',
                 'AFTER_strip.png', 'AFTER_windows1.png', 'AFTER_windows2.png', 'AFTER_windows3.png', 'AFTER_bursts1.png'], names
assert ('- The windows as it was (BEFORE_windows1.png, BEFORE_windows2.png and BEFORE_windows3.png) and as it is now (AFTER_windows1.png, AFTER_windows2.png and AFTER_windows3.png): '
        'the same 24 frames of both versions (frames 48 to 55, 66 to 73 and 86 to 93), small like the strip\'s pictures') in qc, 'the question of a check does not name the windows: %s' % qc[qc.find('- The windows'):][:600]
print('5 ok: a view that made what was asked is taken, one that made less or more is not, %d planted views are refused; the seats get the look\'s own strip, the windows and the bursts, '
      'and the question says each with no marker left; the table is the same but for the rows for events; a check names the windows of both versions' % len(PLANTED), flush=True)

# ---------------------------------------------------------------- 6. with every key absent
text0, given0 = asked_of(d0, k0)
assert given0 == motionlook.pictures(d0, k0, 'S1') and [name for _, name in given0] == ['S1_strip.png', 'S1_bursts1.png']
assert text0 == asked_of(d0, k0, before)[0], 'with every key absent the question of a look is not, byte for byte, the one the card gave before the switches'
assert not any(word in text0 for word in ('windows', 'least size', 'named `event`', 'at the size of the film')), 'with every key absent the question speaks of a switch'
d2, _ = view('plain_after', {}, lambda c, k, t: k['sheets'][0].update(put(c, 'look1.png', noise(300, 200))))
k2 = motionlook.inspect(d2 / 'work/out', SHOT, PIN)
textc, namesc = check_of(d0, k0, d2, k2)
assert textc == check_of(d0, k0, d2, k2, before)[0] and namesc == ['BEFORE_strip.png', 'BEFORE_bursts1.png', 'AFTER_strip.png', 'AFTER_bursts1.png'], \
    'with every key absent the question of a check is not, byte for byte, the one the card gave before the switches'
print('6 ok: with every key absent the questions of a look and of a check are byte for byte those of the cards before the switches; the pictures are the strip and the bursts', flush=True)

# ---------------------------------------------------------------- 7. every frame of the shot
EVERY = dict(frames=True)
assert motionlook.more(dict(ok, motion_look_frames=True)) == EVERY and motionlook.more(dict(ok, motion_look_frames=False)) == {}, 'more() does not name the switch of every frame'
assert motionlook.more(dict(ok, **dict.fromkeys(KEYS, True), motion_look_frames=True)) == dict(ALL, frames=True)
for bad in (1, 'true', None):
    try:
        motionlook.validate(dict(ok, motion_look_frames=bad))
    except ValueError as e:
        assert '"motion_look_frames" is true or false' in str(e), str(e)
    else:
        raise AssertionError('accepted: motion_look_frames = %r' % (bad,))
for n in (1, 7, 8, 9, 12, 96, 97, 240):
    ers = motionsee.window_rows(list(range(1, n + 1)), {}, bars=False)
    assert [f for r in ers for f in r['frames']] == list(range(1, n + 1)) and all(len(r['frames']) == 8 for r in ers[:-1]) and 1 <= len(ers[-1]['frames']) <= 8, n
    assert not any(r['starts'] or r['events'] for r in ers), 'a picture of every frame has a bar or a number in colour by itself'
de, looke = view('every', EVERY)
ke = motionlook.inspect(de / 'work/out', SHOT, PIN, EVERY)
assert ke == looke and [len(x['rows']) for x in ke['every_frame']['sheets']] == [11, 1] and [f for x in ke['every_frame']['sheets'] for r in x['rows'] for f in r] == list(range(1, N + 1)), \
    [len(x['rows']) for x in ke['every_frame']['sheets']]
gote = motionlook.pictures(de, ke, 'S1')
assert [(src.name, name) for src, name in gote] == [('motion.png', 'S1_strip.png'), ('frames1.png', 'S1_frames1.png'), ('frames2.png', 'S1_frames2.png'), ('look1.png', 'S1_bursts1.png')], \
    'the seats do not get the pictures of every frame after the strip: %s' % [name for _, name in gote]
assert motionlook.frame_names(ke, '', 'AFTER') == ['AFTER_frames1.png', 'AFTER_frames2.png'] and motionlook.frame_names(plain, 'S1') == [] and motionlook.frames_shown(plain, 'S1') == ''
for x in ke['every_frame']['sheets']:
    back = telemetry.read_png(de / 'work/out/check' / x['file'])[..., :3]
    assert back.shape[0] <= ask.MAX_PX and back.shape[1] <= ask.MAX_PX and x['bytes'] <= ask.MAX_BYTES
    for j, r in enumerate(x['rows']):
        y = 26 + j * (135 + 24)
        for i, f in enumerate(r):
            assert np.array_equal(back[y:y + 135, i * 240:(i + 1) * 240], pics[f - 1]), 'a picture of every frame is not the draft\'s, pixel for pixel: frame %d' % f
            label = back[y + 135 + 3:y + 135 + 19, i * 240:(i + 1) * 240]
            assert (label[:, 1:4] == BG).all() and not any((label == c).all(-1).any() for c in (ORANGE, BLUE)) and (label == INK).all(-1).any(), \
                'a picture of every frame has a bar before frame %d, or its number in colour' % f
text, given = asked_of(de, ke)
q = ' '.join(text.split())
assert given == gote
assert ('- Every frame: S1_frames1.png and S1_frames2.png. Every frame of the shot once (96 frames), small like the strip\'s pictures, row after row in order, eight to a row, each with '
        'its frame number. The rows go on from one picture to the next. These pictures are for coverage: no frame of the shot is unseen. They do not show a motion at the size of the '
        'film: a frame is 240 px wide here and 1920 px wide in the film. - The bursts:') in q, 'the question does not say what the pictures of every frame are: %s' % q[q.find('- Every frame'):][:700]
assert 'is orange' not in q and 'The windows' not in q
both = dict(looke)
both.pop('every_frame'), both.pop('more')
assert motionlook.table(both) == motionlook.table(looke), 'the table of the question is another with the pictures of every frame'
dw, lookw = view('every_windows', dict(frames=True, windows=True))      # with the windows: no window has a picture of its own; the events' numbers are in colour
kw = motionlook.inspect(dw / 'work/out', SHOT, PIN, dict(frames=True, windows=True))
assert kw['windows']['frames'] == [] == kw['windows']['sheets'] and kw['windows']['every_frame'] is True and kw['every_frame']['events'] == EVENTS
assert [name for _, name in motionlook.pictures(dw, kw, 'S1')] == ['S1_strip.png', 'S1_frames1.png', 'S1_frames2.png', 'S1_bursts1.png']
back = telemetry.read_png(dw / 'work/out/check/frames1.png')[..., :3]
for f in range(1, 89):
    j, i = divmod(f - 1, 8)
    number = back[26 + j * 159 + 135 + 4:26 + j * 159 + 135 + 18, i * 240 + 8:i * 240 + 8 + 12 * len(str(f))]
    assert (number == (ORANGE if f in EVENTS else INK)).all(-1).any() and not (number == (INK if f in EVENTS else ORANGE)).all(-1).any(), 'the number of frame %d has another colour' % f
q = ' '.join(asked_of(dw, kw)[0].split())
assert ('a frame is 240 px wide here and 1920 px wide in the film. The number of a frame at which the contract places an event is orange. - The windows: the pictures of every frame hold the frames '
        'from four before to three after every event the contract places (the contract\'s events at frames 30, 52, 70 and 90). - The bursts:') in q, \
    'with every frame pictured the question does not say where the windows are: %s' % q[q.find('wide in the film'):][:600]
assert 'there is no further picture of windows' not in q, 'the question says that the strip shows every window'
WORDE = 'the pictures of every frame do not hold every frame of the shot once, in order'
PLANTED_E = dict(
    frame_missing=(lambda c, k, t: k['every_frame']['sheets'][1].update(rows=[k['every_frame']['sheets'][1]['rows'][0][:7]]), WORDE),
    row_twice=(lambda c, k, t: k['every_frame']['sheets'][1].update(rows=k['every_frame']['sheets'][0]['rows'][-1:] + k['every_frame']['sheets'][1]['rows']), WORDE),
    no_picture=(lambda c, k, t: k['every_frame'].update(sheets=[]), WORDE),
    no_record=(lambda c, k, t: k.pop('every_frame'), 'the look is not the one that was asked for'),
    other_name=(lambda c, k, t: k['every_frame']['sheets'][0].update(file='frames.png'), WORDE),
    frames_no_file=(lambda c, k, t: (c / 'frames2.png').unlink(), 'frames2.png'),
    frames_px=(lambda c, k, t: k['every_frame']['sheets'][1].update(put(c, 'frames2.png', telemetry.canvas(ask.MAX_PX + 1, 185, BG))), 'frames2.png is over what a seat gets as it is'))
for name, (change, word) in PLANTED_E.items():
    dd, _ = view('planted_' + name, EVERY, change)
    try:
        motionlook.inspect(dd / 'work/out', SHOT, PIN, EVERY)
    except (ValueError, OSError) as e:
        assert word in str(e), (name, str(e))
    else:
        raise AssertionError('taken as a view: %s' % name)
for folder_, asked in ((de, None), (de, dict(windows=True)), (d0, EVERY), (d, dict(ALL, frames=True))):
    try:
        motionlook.inspect(folder_ / 'work/out', SHOT, PIN, asked)
    except ValueError as e:
        assert 'the look is not the one that was asked for' in str(e), str(e)
    else:
        raise AssertionError('taken as a view: a look that made other than %r' % (asked,))
text, names = check_of(de, ke, dw, kw)
qc = ' '.join(text.split())
assert names == ['BEFORE_strip.png', 'BEFORE_frames1.png', 'BEFORE_frames2.png', 'BEFORE_bursts1.png', 'AFTER_strip.png', 'AFTER_frames1.png', 'AFTER_frames2.png', 'AFTER_bursts1.png'], names
assert ('- Every frame as it was (BEFORE_frames1.png and BEFORE_frames2.png) and as it is now (AFTER_frames1.png and AFTER_frames2.png): every frame of the shot once') in qc, \
    'the question of a check does not name the pictures of every frame: %s' % qc[qc.find('- Every frame'):][:400]
seat.dir = base / 'orders_every'
motionlook.Look.material(seat, 1, [], {'S1': (de, ke)})
assert '- `S1_frames1.png`, `S1_frames2.png`: shot S1, every frame of the shot once' in (seat.dir / 'r1/ORDERS.md').read_text(), 'the orders of a revision session do not name the pictures of every frame'
print('7 ok: the pictures of every frame hold the %d frames once in order (%s rows a picture), pixel for pixel, with no bar and no number in colour by themselves; with the windows too '
      'no window has a picture of its own and the events\' numbers are orange; the question says coverage, not the size of the film; %d planted views are refused'
      % (N, '/'.join(str(len(x['rows'])) for x in ke['every_frame']['sheets']), len(PLANTED_E)), flush=True)

# ---------------------------------------------------------------- 8. the data's events
WITH = dict(windows=True, rows=True, data=True)
assert motionlook.more(dict(ok, motion_look_windows=True, motion_look_data_events=True)) == dict(windows=True, data=True), 'more() does not name the switch of the data\'s events'
assert motionlook.more(dict(ok, motion_look_windows=True, motion_look_data_events=False)) == dict(windows=True)
for good in (dict(motion_look_windows=True), dict(motion_look_rows=True), dict(motion_look_windows=True, motion_look_rows=True, motion_look_frames=True)):
    motionlook.validate(dict(ok, motion_look_data_events=True, **good))
for alone in ({}, dict(motion_look_traces=True), dict(motion_look_frames=True), dict(motion_look_windows=False, motion_look_rows=False)):
    try:
        motionlook.validate(dict(ok, motion_look_data_events=True, **alone))
    except ValueError as e:
        assert '"motion_look_data_events" widens what "motion_look_windows" and "motion_look_rows" read: it needs one of them' in str(e), str(e)
    else:
        raise AssertionError('accepted: motion_look_data_events alone (%r)' % (alone,))
for bad in (1, 'true', None):
    try:
        motionlook.validate(dict(ok, motion_look_windows=True, motion_look_data_events=bad))
    except ValueError as e:
        assert '"motion_look_data_events" is true or false' in str(e), str(e)
    else:
        raise AssertionError('accepted: motion_look_data_events = %r' % (bad,))
assert "more.get('data') and not (more.get('windows') or more.get('rows'))" in inspect.getsource(motionsee.look), 'the kit takes the data\'s events without the windows or the rows for events'
# what the windows and the rows read: the contract's events of the table, then ONE entry a frame of ALL the data's events, in the table or not
plan_e = [dict(frame=f, what='w') for f in (7, 40, 40)]
data_e = [dict(frame=int(f), kind='contact' if i % 3 else 'slide', t=float(f) / 24) for i, f in enumerate(sorted(rng.integers(1, 241, 300)))] + [dict(frame=7, kind='contact', shows='x')]
tab, left_ = motionsee.listed(plan_e, data_e, 240)
assert len(tab) == motionsee.EVENTS == 80 and sum(left_.values()) == len(plan_e) + len(data_e) - 80, 'the table is not the %d events it was' % motionsee.EVENTS
kept_tab = json.dumps(tab)
calls = []
read = motionsee.events_read(tab, data_e, lambda f: calls.append(f) or [dict(thing='T%d' % f, inside=True)])
assert json.dumps(tab) == kept_tab, 'reading the data\'s events changes the table'
frames_d = sorted({e['frame'] for e in data_e})
assert [e['frame'] for e in read if e['source'] == 'plan'] == [7, 40, 40] and read[:3] == [e for e in tab if e['source'] == 'plan'], 'the contract\'s events are not read first, as the table has them'
assert [e['frame'] for e in read if e['source'] == 'data'] == frames_d and len(frames_d) > len({e['frame'] for e in tab if e['source'] == 'data'}), \
    'the look reads only the data\'s events the table lists: %d of %d frames' % (len([e for e in read if e['source'] == 'data']), len(frames_d))
assert calls == frames_d and all(e['moves'] == [dict(thing='T%d' % e['frame'], inside=True)] for e in read if e['source'] == 'data'), 'an event of the data past the table has no things of its own frame'
assert sum(e['count'] for e in read if e['source'] == 'data') == len(data_e) and next(e for e in read if e['source'] == 'data' and e['frame'] == 7)['count'] == 1 + sum(1 for e in data_e[:-1] if e['frame'] == 7)
marks_ = motionsee.marks_of(read)
assert marks_[7] == 'plan' == marks_[40] and all(marks_[f] == 'data' for f in frames_d if f not in (7, 40)) and sorted(marks_) == sorted(set(frames_d) | {7, 40}), 'where both place an event the mark is not the contract\'s'
assert motionsee.marks_of([e for e in tab if e['source'] == 'plan']) == {7: 'plan', 40: 'plan'}
# the bound: with an event at every frame the rows for events are the shot's own frames once, and the pictures of windows hold at most the shot
for n in (12, 40, 96, 240):
    parts, none_ = motionsee.event_rows([dict(frame=f, thing='T', at=None) for f in range(1, n + 1)], n)
    assert [f for part in parts for f in range(part['frames'][0], part['frames'][1] + 1)] == list(range(1, n + 1)) and len(parts) == -(-n // 8) and not none_, \
        'with an event at every frame the rows for events are not the shot\'s own frames once: %d frames' % n
    more_f, whole_ = motionsee.windows_more(n, motiondraft.windows(n, []), {f: 'data' for f in range(1, n + 1)})
    assert more_f == sorted(set(more_f)) and len(more_f) <= n and set(more_f) <= set(range(1, n + 1)), 'with an event at every frame the pictures of windows hold more than the shot'
# a view with the data's events
dv, lookv = view('with_data', WITH)
kv = motionlook.inspect(dv / 'work/out', SHOT, PIN, WITH)
assert kv == lookv and kv['windows']['events'] == EVENTS and kv['windows']['data'] == DATA and kv['windows']['whole_in_strip'] == [12, 30], kv['windows']
assert kv['windows']['frames'] == list(range(48, 58)) + list(range(66, 81)) + list(range(86, 94)), kv['windows']['frames']      # (52: 48 to 55; 53, 54: to 57; 70: 66 to 73; 77: 73 to 80; 90)
for folder_, asked in ((dv, dict(windows=True, rows=True)), (d, dict(ALL, data=True)), (dv, None)):
    try:
        motionlook.inspect(folder_ / 'work/out', SHOT, PIN, asked)
    except ValueError as e:
        assert 'the look is not the one that was asked for' in str(e), str(e)
    else:
        raise AssertionError('taken as a view: a look that made other than %r' % (asked,))
PLANTED_D = dict(
    no_data_list=(lambda c, k, t: k['windows'].pop('data'), 'the windows do not say the frames of the data\'s events as they were asked to'),
    data_twice=(lambda c, k, t: k['windows'].update(data=[12, 12, 30]), 'the windows do not say the frames of the data\'s events as they were asked to'),
    data_outside=(lambda c, k, t: k['windows'].update(data=[0, 12]), 'the windows do not say the frames of the data\'s events as they were asked to'),
    other_source=(lambda c, k, t: k['rows_for_events']['events'][-1].update(source='other'), 'the rows for events read other events than they were asked to'))
for name, (change, word) in PLANTED_D.items():
    dd, _ = view('planted_' + name, WITH, change)
    try:
        motionlook.inspect(dd / 'work/out', SHOT, PIN, WITH)
    except (ValueError, OSError) as e:
        assert word in str(e), (name, str(e))
    else:
        raise AssertionError('taken as a view: %s' % name)
dd, _ = view('planted_data_unasked', dict(windows=True, rows=True), lambda c, k, t: k['rows_for_events']['events'].append(dict(frame=12, source='data', thing=None, turn=None, at=None, count=1)))
try:
    motionlook.inspect(dd / 'work/out', SHOT, PIN, dict(windows=True, rows=True))
except ValueError as e:
    assert 'the rows for events read other events than they were asked to' in str(e), str(e)
else:
    raise AssertionError('taken as a view: data_unasked')
# the numbers in the pictures of windows: orange where the contract places an event, blue where only the data holds one
for x in kv['windows']['sheets']:
    back = telemetry.read_png(dv / 'work/out/check' / x['file'])[..., :3]
    for j, r in enumerate(x['rows']):
        for i, f in enumerate(r):
            number = back[26 + j * 159 + 135 + 4:26 + j * 159 + 135 + 18, i * 240 + 8:i * 240 + 8 + 12 * len(str(f))]
            ink = ORANGE if f in EVENTS else BLUE if f in DATA else INK
            assert (number == ink).all(-1).any() and not any((number == c).all(-1).any() for c in (ORANGE, BLUE, INK) if c != ink), 'with the data\'s events the number of frame %d has another colour' % f
text, given = asked_of(dv, kv)
q = ' '.join(text.split())
assert ('For every event the contract places or the data holds whose own window (the frames from four before it to three after it) the strip does not show whole, that window whole') in q, \
    'the question does not say that the windows read the data\'s events: %s' % q[q.find('- The windows'):][:500]
assert ('The number of a frame at which the contract places an event is orange, that of a frame at which only the data holds one is blue; a bar before a number') in q, \
    'the question does not say which number is blue: %s' % q[q.find('The number of a frame'):][:300]
assert 'The contract\'s event at frame 30 and the data\'s events at frames 12 and 30 have their whole window in the strip. - The bursts:' in q, \
    'the question does not say whose windows the strip shows whole: %s' % q[q.find('whole window in the strip') - 200:][:400]
assert 'at an event the contract places or the data holds and that no other row shows at this size' in q, 'the question does not say that the rows for events read the data\'s events'
assert ('Row C of the bursts (in S1_bursts1.png): TA, frames 49 to 56, the part of the frame from (0, 0) to (96, 96); a row for the contract\'s event at frame 52 and the data\'s events at '
        'frames 53 to 54.') in q, 'the table does not say which source the events of a row are: %s' % q[q.find('Row C'):][:300]
assert ('The events the contract places and the events the data holds, at the size of the film: row A shows the contract\'s event at frame 30 and the data\'s event at frame 30; row B shows the '
        'data\'s event at frame 12; row C shows the contract\'s event at frame 52 and the data\'s events at frames 53 to 54. Events that no row shows at the size of the film: the '
        'contract\'s event at frame 70 (the thing whose motion changes most there, TB, is outside the cut of row C); the contract\'s event at frame 90 (nothing the data moves changes its '
        'motion there inside the frame); the data\'s event at frame 77 (nothing the data moves changes its motion there inside the frame).') in q, \
    'the table does not say which events of the data the rows show: %s' % q[q.find('The events the contract places'):][:900]
dr, lookr = view('rows_only', dict(windows=True, rows=True))      # the same view without the data's events: the table up to its rows is the same
tv, tr = motionlook.table(kv), motionlook.table(lookr)
assert tv[:tv.find('Row A of the bursts')] == tr[:tr.find('Row A of the bursts')] and kv['events'] == lookr['events'], 'with the data\'s events the table of the question is another before its rows'
assert motionlook.windows_shown(dict(more=dict(data=True), windows=dict(events=[5], data=[9], whole_in_strip=[5, 9], frames=[], sheets=[])), 'S1') \
    == '\n- The strip shows the frames from four before to three after every event the contract places or the data holds: there is no further picture of windows.'
assert motionlook.windows_shown(dict(more=dict(data=True), windows=dict(events=[], data=[], whole_in_strip=[], frames=[], sheets=[])), 'S1') \
    == '\n- The contract places no event in this shot and the data holds none: there is no further picture of windows.'
assert motionlook.said_both([5], [7, 8, 9, 20]) == 'the contract\'s event at frame 5 and the data\'s events at frames 7 to 9 and 20' and motionlook.said_both([], [3]) == 'the data\'s event at frame 3'
# every frame with the windows and the data's events: both colours, and the windows are said for both sources
de2, looke2 = view('every_data', dict(frames=True, windows=True, data=True))
ke2 = motionlook.inspect(de2 / 'work/out', SHOT, PIN, dict(frames=True, windows=True, data=True))
assert ke2['every_frame']['events'] == EVENTS and ke2['every_frame']['data'] == DATA and ke2['windows']['frames'] == []
for name, asked_, change in (('every_no_data', dict(frames=True, windows=True, data=True), lambda c, k, t: k['every_frame'].pop('data')),
                             ('every_other_data', dict(frames=True, windows=True, data=True), lambda c, k, t: k['every_frame'].update(data=[12])),
                             ('every_data_unasked', dict(frames=True, windows=True), lambda c, k, t: k['every_frame'].update(data=[12]))):
    dd, _ = view('planted_' + name, asked_, change)
    try:
        motionlook.inspect(dd / 'work/out', SHOT, PIN, asked_)
    except (ValueError, OSError) as e:
        assert 'the pictures of every frame do not say the frames of the data\'s events as the windows do' in str(e), (name, str(e))
    else:
        raise AssertionError('taken as a view: %s' % name)
back = telemetry.read_png(de2 / 'work/out/check/frames1.png')[..., :3]
for f in range(1, 89):
    j, i = divmod(f - 1, 8)
    number = back[26 + j * 159 + 135 + 4:26 + j * 159 + 135 + 18, i * 240 + 8:i * 240 + 8 + 12 * len(str(f))]
    ink = ORANGE if f in EVENTS else BLUE if f in DATA else INK
    assert (number == ink).all(-1).any() and not any((number == c).all(-1).any() for c in (ORANGE, BLUE, INK) if c != ink), 'with every frame and the data\'s events the number of frame %d has another colour' % f
q = ' '.join(asked_of(de2, ke2)[0].split())
assert ('The number of a frame at which the contract places an event is orange, that of a frame at which only the data holds one is blue. - The windows: the pictures of every frame hold the '
        'frames from four before to three after every event the contract places or the data holds (the contract\'s events at frames 30, 52, 70 and 90 and the data\'s events at frames 12, 30, '
        '53 to 54 and 77). - The bursts:') in q, 'with every frame and the data\'s events the question does not say both sources: %s' % q[q.find('The number of a frame'):][:600]
# a check and the orders of a revision session say both sources
dv1, lookv1 = view('with_data_after', WITH, shift=1, was=lookv['windows'])
kv1 = motionlook.inspect(dv1 / 'work/out', SHOT, PIN, WITH)
qc = ' '.join(check_of(dv, kv, dv1, kv1)[0].split())
assert ('around events as the contract placed them and the data held them before the change. An orange number is a frame at which the contract of that version places an event, a blue '
        'number one at which only its data holds one.') in qc, 'the question of a check does not say both sources: %s' % qc[qc.find('around events as'):][:400]
seat.dir = base / 'orders_data'
motionlook.Look.material(seat, 1, [], {'S1': (dv, kv)})
orders_d = (seat.dir / 'r1/ORDERS.md').read_text()
assert ('of every event the contract places or the data holds that the strip does not show whole' in orders_d and 'a blue number one at which only the data holds one' in orders_d
        and 'a row named `event` shows an event the contract places or the data holds at the size of the delivered frame' in orders_d), 'the orders of a revision session do not say both sources'
print('8 ok: the data\'s events are refused without the windows or the rows for events; the look reads the contract\'s events and one entry a frame of all %d events of the data (%d frames; '
      'the table lists %d events), each with the things of its own frame, and the table is not touched; with an event at every frame the rows for events are the shot\'s frames once; '
      'a view says the frames of the data\'s events, %d planted views are refused; the question, a check and the orders say both sources; a number is blue where only the data holds an event'
      % (len(data_e), len(frames_d), len(tab), len(PLANTED_D) + 4), flush=True)

# ---------------------------------------------------------------- 9. scenes with the real views
plug = dict(target=400000, findings=dict(plan=[], data=[L.DATA_FINDING]), events=[2, 6, 11])      # the plan places three events in each shot
config = dict(L.BASE, **L.TARGETS, motion_look='report', motion_look_at=['data'])
runs = dict(none={}, two=dict(motion_look_windows=True, motion_look_traces=True), all=dict.fromkeys(KEYS, True), every=dict(motion_look_frames=True),
            data=dict(motion_look_windows=True, motion_look_rows=True, motion_look_data_events=True),
            both=dict(motion_look_frames=True, motion_look_windows=True, motion_look_data_events=True))
seen = {}
for name, keys in runs.items():
    run = base / ('scene_' + name)
    L.killed(run, dict(config, **keys), plug, 'before_3-look')
    rec = L.record(run, 'data')
    assert sorted(rec.get('shots') or {}) == ['S1', 'S2'], 'a view of the scene %s was not taken: %s' % (name, rec.get('why') or sorted(rec.get('shots') or {}))
    for sid in ('S1', 'S2'):
        s = rec['shots'][sid]
        v = run / 's' / s['view']
        look = rj(run / s['look'])
        check = v / 'work/out/check'
        seen[name, sid] = dict(s=s, k=look, more=v / 'inputs/out/look_more.json', check=check, text=(run / 's' / ('mlook_sim_a_%s_codex' % sid) / 'PROMPT.md').read_text(),
                               seat=L.folder(run / 's' / ('mlook_sim_a_%s_codex' % sid) / 'work'),
                               files={p.name: L.sha(p) for p in sorted(check.glob('*.png'))}, line=rj(check / 'timeline.json'))
for sid in ('S1', 'S2'):
    a, b, c, y, g, h = (seen[name, sid] for name in runs)
    # without a switch: no file for the view, none of the keys, the strip as the seat's strip
    assert not a['more'].exists() and not any(key in a['k'] for key in ('more', 'windows', 'strip', 'rows_for_events', 'every_frame')) and 'windows' not in a['s'] and 'more' not in a['s'], sorted(a['k'])
    assert a['s']['strip'].endswith('check/motion.png') and sorted(a['files']) == ['look1.png', 'motion.png'] and a['seat']['%s_strip.png' % sid] == a['files']['motion.png'], a['files']
    # the windows and the own strip: the record of the look as it was is the same (less the bytes of its pictures: two scenes of the stand-in world do not
    # always render a shot to the same pixels: seen on the base's own draft of S2. Byte for byte it is held on one view by the real views of the line)
    assert rj(b['more']) == dict(windows=True, traces=True) == b['k']['more'] == b['s']['more'] and rj(c['more']) == ALL == c['k']['more'], (rj(b['more']), b['k']['more'])
    same = lambda k: dict({key: v for key, v in k.items() if key not in ('seconds', 'more', 'windows', 'strip', 'rows_for_events', 'every_frame')},      # noqa: E731
                          sheets=[{key: v for key, v in x.items() if key != 'bytes'} for x in k['sheets']])
    assert same(b['k']) == same(a['k']), 'with the windows and the own strip the record of the look as it was is another: %s' % [key for key in a['k'] if a['k'][key] != b['k'].get(key)]
    assert b['line'] == a['line'] and sorted(n for n in b['files'] if n != 'look_strip.png') == sorted(a['files']), 'with the windows and the own strip the strip or the bursts are other pictures'
    alike = b['files']['motion.png'] == a['files']['motion.png'] and b['files']['look1.png'] == a['files']['look1.png']      # (said, not held: see above)
    w = b['k']['windows']                                         # a shot of 12 frames: the strip shows every frame, so no further picture
    assert w['frames'] == [] == w['sheets'] and w['events'] == w['whole_in_strip'] and w['events'] and b['s']['windows'] == [], w
    assert 'there is no further picture of windows' in b['text'] and 'S1_windows' not in b['text'] and 'there is no further picture' not in a['text']
    st = b['k']['strip']
    assert st['file'] == 'look_strip.png' and st['size'] == b['line']['size'] and b['s']['strip'].endswith('check/look_strip.png') and st['run'] == max(2, round(b['k']['fps'] / 2)), st
    assert b['seat']['%s_strip.png' % sid] == b['files']['look_strip.png'] != b['files']['motion.png'], 'the seat of a look with the own strip got another strip'
    assert [x['channel'] for x in st['traces']] == [x['channel'] for x in b['line']['columns'] if x['extent'] > 0] and st['traces'] and 'only where its value has changed by more than its least size' in b['text']
    assert 'least size' not in a['text'] and 'named `event`' not in a['text'] and 'named `event`' not in b['text'] and 'named `event`' in c['text']
    # the rows for events: the rows of the look as it was first, unchanged; every event of the contract in a row or named as in none
    rows_a, rows_c = a['k']['bursts'], c['k']['bursts']
    old = [r for r in rows_c if r['kind'] != 'event']
    assert [{key: v for key, v in r.items() if key != 'sheet'} for r in old] == [{key: v for key, v in r.items() if key != 'sheet'} for r in rows_a] and rows_c[:len(old)] == old, \
        'with the rows for events the rows of the look as it was are others'
    ev = c['k']['rows_for_events']['events']
    assert [e['frame'] for e in ev] == [e['frame'] for e in c['k']['events'] if e['source'] == 'plan'] and ev, ev
    for e in ev:
        assert not e['thing'] or e.get('at') or e.get('row') or e.get('outside'), e
        row = next((r for r in rows_c if r['row'] == (e.get('at') or e.get('row'))), None)
        assert not (e.get('at') or e.get('row')) or (row['frames'][0] <= e['frame'] <= row['frames'][1] and (row['kind'] == 'event') == bool(e.get('row'))), (e, row)
    new = [r for r in rows_c if r['kind'] == 'event']
    assert c['k']['rows_for_events']['frames'] == sum(r['frames'][1] - r['frames'][0] + 1 for r in new) <= 12 and all(r['row'] in [x for s in c['k']['sheets'] for x in s['rows']] for r in new)
    assert 'The events the contract places, at the size of the film: ' in c['text'] and 'at the size of the film: ' not in b['text']
    seen[sid] = (len(old), len(new), [x.get('at') or x.get('row') or '-' for x in ev], 'the same pixels' if alike else 'other pixels')
    # every frame alone: the record of the look as it was is the same; the seats get the pictures of every frame; no bar and no number in colour (it rests on no list)
    assert rj(y['more']) == dict(frames=True) == y['k']['more'] and same(y['k']) == same(a['k']) and y['line'] == a['line'] and 'windows' not in y['k'], 'with every frame the record of the look as it was is another'
    assert sorted(n for n in y['files'] if not n.startswith('frames')) == sorted(a['files']), 'with every frame the strip or the bursts are other pictures'
    ef = y['k']['every_frame']
    assert ef['frames'] == 12 and [x['rows'] for x in ef['sheets']] == [[list(range(1, 9)), [9, 10, 11, 12]]] and ef['sheets'][0]['size'] == [1920, 26 + 2 * (135 + 24)] and ef['events'] == [], \
        'the pictures of every frame of a shot of 12 frames are not one picture of two rows, or they name events by themselves: %s' % ef
    assert y['s']['every_frame'] == [y['s']['look'].replace('look.json', 'frames1.png')], y['s']
    assert y['seat']['%s_frames1.png' % sid] == y['files']['frames1.png'] and y['seat']['%s_strip.png' % sid] == y['files']['motion.png'], 'the seat of a look with every frame did not get its pictures'
    back = telemetry.read_png(y['check'] / 'frames1.png')[..., :3]
    for f in (1, 6, 9, 12):                                       # (the contract places an event at frame 6)
        j, i = divmod(f - 1, 8)
        label = back[26 + j * 159 + 135 + 3:26 + j * 159 + 135 + 19, i * 240:(i + 1) * 240]
        assert (label[:, 1:4] == BG).all() and not any((label == c).all(-1).any() for c in (ORANGE, BLUE)) and (label == INK).all(-1).any(), \
            'by itself a picture of every frame has a bar before frame %d, or its number in colour' % f
    q = ' '.join(y['text'].split())
    assert ('- Every frame: %s_frames1.png. Every frame of the shot once (12 frames)' % sid) in q and 'is orange' not in q and 'The windows' not in q, \
        'the question of a look with every frame alone does not say its pictures, or says windows: %s' % q[q.find('- Every frame'):][:500]
    # the data's events with the windows and the rows for events: the record's table of events and the question's table up to its rows are those of the scene
    # without a switch; the windows say the frames of the data's events and keep the contract's apart; the rows list the contract's events, then the data's
    gk = g['k']
    assert rj(g['more']) == dict(windows=True, rows=True, data=True) == gk['more'], gk.get('more')
    assert gk['events'] == a['k']['events'] and gk.get('events_not_listed') == a['k'].get('events_not_listed'), 'with the data\'s events the record\'s table of events is another'
    ta, tg = motionlook.table(a['k']), motionlook.table(gk)
    assert 'Row A of the bursts' in ta and tg[:tg.find('Row A of the bursts')] == ta[:ta.find('Row A of the bursts')], 'with the data\'s events the table of the question is another before its rows'
    of_data = sorted({x['frame'] for x in gk['events'] if x['source'] == 'data'})      # (the stand-in's data holds fewer events than the table lists: all of them are in it;
    wd = gk['windows']                                             # a shot of 12 frames may hold none: the longer shots below hold some)
    assert wd['events'] == [2, 6, 11] and wd['data'] == of_data, \
        'with the data\'s events the windows do not name the frames of the data\'s events, or do not keep the contract\'s apart: %s' % wd
    evd = gk['rows_for_events']['events']
    assert [(x['frame'], x['source']) for x in evd] == [(f, 'plan') for f in (2, 6, 11)] + [(f, 'data') for f in of_data] and all(x.get('count', 0) >= 1 for x in evd if x['source'] == 'data'), \
        'with the data\'s events the rows for events do not list the contract\'s events and then one entry a frame of the data\'s: %s' % evd
    assert all(not x['thing'] or x.get('at') or x.get('row') or x.get('outside') for x in evd), evd
    assert 'the contract places or the data holds' in g['text'] and 'the data holds' not in c['text'] and 'the events the data holds, at the size of the film' in g['text'], \
        'the question of a look with the data\'s events does not say both sources'
    # every frame, the windows and the data's events: the number of a frame is orange where the contract places an event, blue where only the data holds one
    hk = h['k']
    assert hk['every_frame']['events'] == [2, 6, 11] and hk['every_frame'].get('data') == of_data == hk['windows'].get('data') and hk['windows']['frames'] == [], \
        'with every frame, the windows and the data\'s events the pictures of every frame do not say the events of both sources: %s' % {key: v for key, v in hk['every_frame'].items() if key != 'sheets'}
    back = telemetry.read_png(h['check'] / 'frames1.png')[..., :3]
    for f in range(1, 13):
        j, i = divmod(f - 1, 8)
        number = back[26 + j * 159 + 135 + 4:26 + j * 159 + 135 + 18, i * 240 + 8:i * 240 + 8 + 12 * len(str(f))]
        ink = ORANGE if f in (2, 6, 11) else BLUE if f in of_data else INK
        assert (number == ink).all(-1).any() and not any((number == col).all(-1).any() for col in (ORANGE, BLUE, INK) if col != ink), \
            'with every frame, the windows and the data\'s events the number of frame %d has another colour (the contract\'s %s, the data\'s %s)' % (f, [2, 6, 11], of_data)
    seen['data', sid] = (of_data, [x.get('at') or x.get('row') or '-' for x in evd if x['source'] == 'data'])
# shots longer than a strip shows (40 frames; a strip shows 32) with an event in every eight frames: the windows of the events are the whole shot, so the strip
# cannot show them all whole and the view makes pictures of windows itself
LONG, AT = 40, [1, 8, 15, 22, 29, 36, 40]
run = base / 'scene_long'
os.environ['FRAMES'] = str(LONG)                                 # (_scene.py: the length of the stand-in shots)
try:
    L.killed(run, dict(config, **dict.fromkeys(KEYS, True)), dict(plug, events=AT), 'before_3-look')
except AssertionError as e:
    raise AssertionError('in shots longer than a strip shows the scene does not get past the views of the look: %s' % str(e)[-3000:]) from None
finally:
    del os.environ['FRAMES']
rec = L.record(run, 'data')
assert sorted(rec.get('shots') or {}) == ['S1', 'S2'], 'a view of a shot longer than a strip shows was not taken: %s' % (rec.get('why') or sorted(rec.get('shots') or {}))
for sid in ('S1', 'S2'):
    s = rec['shots'][sid]
    check = run / 's' / s['view'] / 'work/out/check'
    k, line = rj(run / s['look']), rj(check / 'timeline.json')
    w, shown = k['windows'], set(line['shown'])
    assert k['frames'] == LONG == line['frames'] and len(shown) < LONG and w['events'] == AT and w['width'] == 8, (k['frames'], len(shown), w['events'])
    window = {f: set(range(motionsee.window_of(f, LONG)[0], motionsee.window_of(f, LONG)[1] + 1)) for f in AT}
    whole = [f for f in AT if window[f] <= shown]
    need = sorted({x for f in AT if f not in whole for x in window[f]})
    assert w['whole_in_strip'] == whole and w['frames'] == need and len(need) >= 8, 'the pictures of the windows are not the whole window of every event the strip does not show whole: %s' % w
    assert [f for sh in w['sheets'] for row in sh['rows'] for f in row] == need and all(len(row) <= 8 for sh in w['sheets'] for row in sh['rows']), \
        'the pictures the view made do not hold the frames of the windows once, in order, eight to a row: %s' % w['sheets']
    for i, sh in enumerate(w['sheets'], 1):
        p = check / sh['file']
        assert sh['file'] == 'windows%d.png' % i and p.stat().st_size == sh['bytes'] <= motionsee.SHEET_BYTES and max(sh['size']) <= motionsee.SHEET_PX, sh
        assert list(telemetry.read_png(p).shape[1::-1]) == sh['size'], 'a picture of windows is not of the size the record says'
    assert sorted(p.name for p in check.glob('windows*.png')) == [sh['file'] for sh in w['sheets']], sorted(p.name for p in check.glob('windows*.png'))
    # the view ends as a view does: the record of the look as it was is whole, with the shot's shutter, the bursts and the own strip
    assert isinstance(k['shutter'], (int, float)) and not isinstance(k['shutter'], bool) and k['sheets'] and k['bursts'] and k['strip']['size'] == line['size'], sorted(k)
    assert not [n for n in k['notes'] if 'stopped' in n], k['notes']
    # the record names them, the seat gets them under their names, the question says them
    names = motionlook.window_names(k, sid)
    seat = run / 's' / ('mlook_sim_a_%s_codex' % sid)
    got, text = L.folder(seat / 'work'), (seat / 'PROMPT.md').read_text()
    assert [(run / p).resolve() for p in s['windows']] == [(check / sh['file']).resolve() for sh in w['sheets']], s['windows']
    assert names and [got.get(n) for n in names] == [L.sha(check / sh['file']) for sh in w['sheets']], 'the seat did not get the pictures of the windows under their names: %s' % sorted(got)
    assert all(n in text for n in names) and 'For every event the contract places whose own window' in text and 'there is no further picture of windows' not in text, \
        'the question does not say the pictures of the windows'
    ev = k['rows_for_events']['events']
    assert [e['frame'] for e in ev] == AT and all(not e['thing'] or e.get('at') or e.get('row') or e.get('outside') for e in ev), ev
    seen['long', sid] = (len(need), len(w['sheets']), max(sh['bytes'] for sh in w['sheets']), len(whole), len([b for b in k['bursts'] if b['kind'] == 'event']))
    seen['long_k', sid] = k
# the same shots with every frame and the windows: no window has a picture of its own, and the number of an event's frame is in colour
run = base / 'scene_long_every'
os.environ['FRAMES'] = str(LONG)
try:
    L.killed(run, dict(config, motion_look_frames=True, motion_look_windows=True), dict(plug, events=AT), 'before_3-look')
except AssertionError as e:
    raise AssertionError('with every frame of shots longer than a strip shows the scene does not get past the views of the look: %s' % str(e)[-3000:]) from None
finally:
    del os.environ['FRAMES']
rec = L.record(run, 'data')
assert sorted(rec.get('shots') or {}) == ['S1', 'S2'], 'with every frame a view of a shot longer than a strip shows was not taken: %s' % (rec.get('why') or sorted(rec.get('shots') or {}))
for sid in ('S1', 'S2'):
    s = rec['shots'][sid]
    check = run / 's' / s['view'] / 'work/out/check'
    k = rj(run / s['look'])
    w, ef = k['windows'], k['every_frame']
    assert k['more'] == dict(windows=True, frames=True) and w['frames'] == [] == w['sheets'] and w['every_frame'] is True and w['events'] == AT == ef['events'], \
        'with every frame pictured a window has a picture of its own, or the events are not said: %s' % w
    assert ef['frames'] == LONG and [f for x in ef['sheets'] for r in x['rows'] for f in r] == list(range(1, LONG + 1)), 'the pictures of every frame do not hold the %d frames once, in order: %s' % (LONG, ef['sheets'])
    assert sorted(p.name for p in check.glob('windows*.png')) == [] and sorted(p.name for p in check.glob('frames*.png')) == [x['file'] for x in ef['sheets']], sorted(p.name for p in check.glob('*.png'))
    for x in ef['sheets']:
        assert (check / x['file']).stat().st_size == x['bytes'] <= motionsee.SHEET_BYTES and max(x['size']) <= motionsee.SHEET_PX, x
    back = telemetry.read_png(check / 'frames1.png')[..., :3]
    for f in (1, 2, 8, 9, 15, 16):
        j, i = divmod(f - 1, 8)
        number = back[26 + j * 159 + 135 + 4:26 + j * 159 + 135 + 18, i * 240 + 8:i * 240 + 8 + 12 * len(str(f))]
        assert (number == (ORANGE if f in AT else INK)).all(-1).any() and not (number == (INK if f in AT else ORANGE)).all(-1).any(), \
            'with every frame and the windows the number of frame %d has another colour' % f
    seat = run / 's' / ('mlook_sim_a_%s_codex' % sid)
    got, q = L.folder(seat / 'work'), ' '.join((seat / 'PROMPT.md').read_text().split())
    names = motionlook.frame_names(k, sid)
    assert names and [got.get(n) for n in names] == [L.sha(check / x['file']) for x in ef['sheets']] and not [n for n in got if 'windows' in n], \
        'the seat did not get the pictures of every frame under their names, or got pictures of windows: %s' % sorted(got)
    assert [(run / p).resolve() for p in s['every_frame']] == [(check / x['file']).resolve() for x in ef['sheets']] and s['windows'] == [], s
    assert ('the pictures of every frame hold the frames from four before to three after every event the contract places' in q
            and 'The number of a frame at which the contract places an event is orange.' in q and 'there is no further picture of windows' not in q), \
        'with every frame pictured the question does not say where the windows are: %s' % q[q.find('- Every frame'):][:700]
    seen['long_every', sid] = (len(ef['sheets']), max(x['bytes'] for x in ef['sheets']))
# the longer shots with the windows, the rows for events and the data's events: in the pictures of windows the contract's numbers are orange, the data's alone blue
run = base / 'scene_long_data'
os.environ['FRAMES'] = str(LONG)
try:
    L.killed(run, dict(config, motion_look_windows=True, motion_look_rows=True, motion_look_data_events=True), dict(plug, events=AT), 'before_3-look')
except AssertionError as e:
    raise AssertionError('with the data\'s events of shots longer than a strip shows the scene does not get past the views of the look: %s' % str(e)[-3000:]) from None
finally:
    del os.environ['FRAMES']
rec = L.record(run, 'data')
assert sorted(rec.get('shots') or {}) == ['S1', 'S2'], 'with the data\'s events a view of a shot longer than a strip shows was not taken: %s' % (rec.get('why') or sorted(rec.get('shots') or {}))
for sid in ('S1', 'S2'):
    s = rec['shots'][sid]
    check = run / 's' / s['view'] / 'work/out/check'
    k, line = rj(run / s['look']), rj(check / 'timeline.json')
    w, shown = k['windows'], set(line['shown'])
    of_data = sorted({x['frame'] for x in k['events'] if x['source'] == 'data'})
    assert of_data and [x for x in of_data if x not in AT], 'the longer shots have no event of the data alone: %s' % of_data
    kl = seen['long_k', sid]                                     # (the same shots with the windows, the rows for events and the own strip, without the data's events)
    assert k['events'] == kl['events'] and k.get('events_not_listed') == kl.get('events_not_listed'), 'with the data\'s events the record\'s table of events is another'
    tl_, tk = motionlook.table(kl), motionlook.table(k)
    assert 'Row A of the bursts' in tl_ and tk[:tk.find('Row A of the bursts')] == tl_[:tl_.find('Row A of the bursts')], 'with the data\'s events the table of the question is another before its rows'
    assert w['events'] == AT == kl['windows']['events'] and w['data'] == of_data and 'data' not in kl['windows'], \
        'with the data\'s events the windows do not name the frames of the data\'s events, or do not keep the contract\'s apart: %s' % {key: v for key, v in w.items() if key != 'sheets'}
    window = {f: set(range(motionsee.window_of(f, LONG)[0], motionsee.window_of(f, LONG)[1] + 1)) for f in set(AT) | set(of_data)}
    need = sorted({x for f in window if not window[f] <= shown for x in window[f]})
    assert w['frames'] == need and w['whole_in_strip'] == sorted(f for f in window if window[f] <= shown), 'with the data\'s events the pictures of the windows are not the whole window of every event of either source: %s' % w
    assert [f for sh in w['sheets'] for row in sh['rows'] for f in row] == need
    for sh in w['sheets']:
        back = telemetry.read_png(check / sh['file'])[..., :3]
        assert (check / sh['file']).stat().st_size == sh['bytes'] <= motionsee.SHEET_BYTES and max(sh['size']) <= motionsee.SHEET_PX, sh
        for j, row in enumerate(sh['rows']):
            for i, f in enumerate(row):
                number = back[26 + j * 159 + 135 + 4:26 + j * 159 + 135 + 18, i * 240 + 8:i * 240 + 8 + 12 * len(str(f))]
                ink = ORANGE if f in AT else BLUE if f in of_data else INK
                assert (number == ink).all(-1).any() and not any((number == col).all(-1).any() for col in (ORANGE, BLUE, INK) if col != ink), \
                    'in the pictures of windows of a real view the number of frame %d has another colour (the contract\'s %s, the data\'s %s)' % (f, AT, of_data)
    evd = k['rows_for_events']['events']
    assert [(x['frame'], x['source']) for x in evd] == [(f, 'plan') for f in AT] + [(f, 'data') for f in of_data] and all(x.get('count', 0) >= 1 for x in evd if x['source'] == 'data'), \
        'with the data\'s events the rows for events do not list the contract\'s events and then one entry a frame of the data\'s: %s' % evd
    assert [(x['frame'], x.get('thing'), x.get('turn')) for x in evd if x['source'] == 'plan'] == [(x['frame'], x.get('thing'), x.get('turn')) for x in kl['rows_for_events']['events']], \
        'with the data\'s events the rows read the contract\'s events otherwise than without them'
    assert all(not x['thing'] or x.get('at') or x.get('row') or x.get('outside') for x in evd), evd
    new = [b for b in k['bursts'] if b['kind'] == 'event']
    assert k['rows_for_events']['frames'] == sum(b['frames'][1] - b['frames'][0] + 1 for b in new) <= LONG and len({f for b in new for f in range(b['frames'][0], b['frames'][1] + 1)}) == k['rows_for_events']['frames'], \
        'the rows for events of both sources hold a frame twice, or more than the shot'
    text = (run / 's' / ('mlook_sim_a_%s_codex' % sid) / 'PROMPT.md').read_text()
    assert 'For every event the contract places or the data holds whose own window' in text and 'that of a frame at which only the data holds one is blue' in text
    seen['long_data', sid] = (of_data, len(need), len(w['sheets']), len(new), k['rows_for_events']['frames'])
# the longer shots with every frame, the windows and the data's events: no window has a picture of its own; in the pictures of every frame the contract's numbers
# are orange and the data's alone blue
run = base / 'scene_long_every_data'
os.environ['FRAMES'] = str(LONG)
try:
    L.killed(run, dict(config, motion_look_frames=True, motion_look_windows=True, motion_look_data_events=True), dict(plug, events=AT), 'before_3-look')
except AssertionError as e:
    raise AssertionError('with every frame and the data\'s events of shots longer than a strip shows the scene does not get past the views of the look: %s' % str(e)[-3000:]) from None
finally:
    del os.environ['FRAMES']
rec = L.record(run, 'data')
assert sorted(rec.get('shots') or {}) == ['S1', 'S2'], 'with every frame and the data\'s events a view of a shot longer than a strip shows was not taken: %s' % (rec.get('why') or sorted(rec.get('shots') or {}))
for sid in ('S1', 'S2'):
    s = rec['shots'][sid]
    check = run / 's' / s['view'] / 'work/out/check'
    k = rj(run / s['look'])
    w, ef = k['windows'], k['every_frame']
    of_data = seen['long_data', sid][0]
    assert k['more'] == dict(windows=True, frames=True, data=True) and w['frames'] == [] == w['sheets'] and w['events'] == AT == ef['events'] and ef.get('data') == of_data == w.get('data'), \
        'with every frame, the windows and the data\'s events the pictures of every frame do not say the events of both sources: %s' % {key: v for key, v in ef.items() if key != 'sheets'}
    assert [f for x in ef['sheets'] for r in x['rows'] for f in r] == list(range(1, LONG + 1)) and sorted(p.name for p in check.glob('windows*.png')) == []
    for x in ef['sheets']:
        back = telemetry.read_png(check / x['file'])[..., :3]
        for j, row in enumerate(x['rows']):
            for i, f in enumerate(row):
                number = back[26 + j * 159 + 135 + 4:26 + j * 159 + 135 + 18, i * 240 + 8:i * 240 + 8 + 12 * len(str(f))]
                ink = ORANGE if f in AT else BLUE if f in of_data else INK
                assert (number == ink).all(-1).any() and not any((number == col).all(-1).any() for col in (ORANGE, BLUE, INK) if col != ink), \
                    'with every frame, the windows and the data\'s events the number of frame %d has another colour (the contract\'s %s, the data\'s %s)' % (f, AT, of_data)
    q = ' '.join((run / 's' / ('mlook_sim_a_%s_codex' % sid) / 'PROMPT.md').read_text().split())
    assert ('The number of a frame at which the contract places an event is orange, that of a frame at which only the data holds one is blue.' in q
            and 'the pictures of every frame hold the frames from four before to three after every event the contract places or the data holds' in q), \
        'with every frame and the data\'s events the question does not say both sources: %s' % q[q.find('- Every frame'):][:700]
print('9 ok: ten scenes with real views. Without a switch the view gets no file and the look has none of their keys; with the windows and the own strip the record of the look as it '
      'was is the same (S1: %s as in the scene without a switch, S2: %s) and the seat gets the own strip; with the rows for events the old rows stand first, unchanged (S1: %d old, %d for '
      'events, the contract\'s events in rows %s; S2: %d, %d, %s); with every frame the seats get one picture of the 12 frames. In shots of %d frames with events at %s the view made '
      'the pictures of the windows and ended as a view does (S1: %d frames in %d picture(s), %d bytes at most, %d of the events whole in the strip, %d rows for events; S2: %d, %d, %d, '
      '%d, %d)' % (seen['S1'][3], seen['S2'][3], *seen['S1'][:2], '/'.join(seen['S1'][2]), *seen['S2'][:2], '/'.join(seen['S2'][2]), LONG, AT, *seen['long', 'S1'], *seen['long', 'S2']), flush=True)
print('     with every frame and the windows on the same shots no window has a picture of its own and the events\' numbers are orange (S1: %d picture(s) of every frame, %d bytes at most; '
      'S2: %d, %d); with every frame alone no number is in colour' % (*seen['long_every', 'S1'], *seen['long_every', 'S2']), flush=True)
print('     with the data\'s events the record\'s table and the question\'s table up to its rows are those of the scene without a switch; the data holds events at frames %s (S1) and %s (S2), '
      'in rows %s and %s; where both place an event the number is orange. On the longer shots: the data\'s events at %s (S1) and %s (S2); %d and %d frames in %d and %d picture(s) of windows, '
      'blue where only the data holds an event; %d and %d rows for events of %d and %d frames; with every frame too the pictures of every frame have both colours'
      % (seen['data', 'S1'][0], seen['data', 'S2'][0], '/'.join(seen['data', 'S1'][1]), '/'.join(seen['data', 'S2'][1]), seen['long_data', 'S1'][0], seen['long_data', 'S2'][0],
         seen['long_data', 'S1'][1], seen['long_data', 'S2'][1], seen['long_data', 'S1'][2], seen['long_data', 'S2'][2], seen['long_data', 'S1'][3], seen['long_data', 'S2'][3],
         seen['long_data', 'S1'][4], seen['long_data', 'S2'][4]), flush=True)
print('look_more ok')
