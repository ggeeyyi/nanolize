# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The pictures of the look at the motion (config `motion_look`): every picture a seat gets is one that the judge
path hands to both families of seats as it is, and a view is the look of one version of the data. No scene, no
Blender: the kit's own packing of the rows (kit/motionsee.py sheets()) and the module's reading of a view
(lanework/motionlook.py inspect()).

1. The limits of the kit are the judge path's (common/ask.py MAX_PX, MAX_BYTES), and the widest rows the kit cuts
   (eight cuts of MOST, four of twice that) are inside them.
2. Rows of the largest cuts, of noise (what a PNG packs worst): every row is whole in exactly one sheet, in its
   order, pixel for pixel (nothing scaled, nothing left out); every sheet is inside both limits; what the judge
   path makes of them for a Claude seat is the files themselves, unreduced (a Codex seat gets the files).
3. With the rows of an earlier look's sheets, no sheet holds rows of two of them.
4. A row that is over the limits by itself is an error, not a smaller picture.
5. inspect(): a view as the kit leaves it is taken. It is refused when a sheet or the strip is over a limit (planted:
   one pixel too wide, too many bytes), when a row is in no sheet, in two, or in another than it says, when a sheet
   is missing, when the look is of the form before the sheets, and when the view is of another version of the
   data than the one that is looked at (its pin).
6. The cards say what the strip shows, from the view's own timeline.json (strip_shows()): "every frame of the shot"
   only of a shot the kit draws whole (at most 32 frames); of a longer one how many of how many frames and which;
   that only the first 16 of the values that change have a trace, where more change. The question a seat gets
   (Look.ask) holds that sentence and no marker; neither card says "every frame of the shot" by itself. What is
   below the pictures is said from the same record: where no value of the data changes the card says that no
   trace is drawn (the kit draws none); the line of pixels is "through every frame" only of a shot with no more
   frames than the strip is wide, and the traces "over every frame" only of one with no more frames than a trace
   has columns; of a longer shot the card says how many. The kit's own expressions for both are held. Of a strip
   for which the sentence the card had before was true, a seat gets that sentence byte for byte. A record whose
   size is no pair with a whole number of pixels first (one number, three, a fraction, a boolean, no list) gives
   no width: the words are those of a record with no size.
7. The card says at which frame an event stands, and it is true of the kit: an event of the data is listed at the
   frame at or just before its moment (kit/motiondraft.py measure(), run here on data with events between frames,
   for a shot with and without frames before it; the same line in kit/motionsee.py), so a contract that names the
   next whole frame is one frame after it and never before it: the bound the card states is the one the rule gives.
8. The question of a check (Look.check) says each strip from its own view: the strip as it was from the record of the
   look before the change, the strip as it is now from the record of the look after it. Two views of one shot whose
   strips picture other frames (the moments moved with the change): the question names the frames of each, and
   not the frames of the one for the other."""
import hashlib
import json
import sys

import numpy as np

import _look as L

sys.path.insert(0, str(L.tree / 'kit'))
import ask  # noqa: E402
import motionlook  # noqa: E402
import motionsee  # noqa: E402
import telemetry  # noqa: E402

base = L.root('look_sheets')
print(base, flush=True)
INK, DIM, BG = telemetry.DARK['text'], telemetry.DARK['axis'], telemetry.DARK['bg']
rng = np.random.default_rng(7)
PX, BYTES, MOST, BURST = motionsee.SHEET_PX, motionsee.SHEET_BYTES, motionsee.MOST, motionsee.BURST


def row(letter, count, w, h, noise=True):
    pics = [rng.integers(0, 256, (h, w, 3), dtype=np.uint8) if noise else np.full((h, w, 3), 40 + 20 * i, np.uint8) for i in range(count)]
    return dict(letter=letter, label='target T%s  frames 1 to %d  cut 1:1 at (0, 0) %d x %d of 1920 x 1080' % (letter, count, w, h), frames=list(range(1, count + 1)), pics=pics)


def pack(rows, like=()):
    return motionsee.sheets(rows, INK, DIM, BG, telemetry, like)


# ---------------------------------------------------------------- 1. the limits
assert (PX, BYTES) == (ask.MAX_PX, ask.MAX_BYTES), ((PX, BYTES), (ask.MAX_PX, ask.MAX_BYTES))
assert 8 + BURST * (MOST + 4) <= ask.MAX_PX and 8 + BURST // 2 * (2 * MOST + 4) <= ask.MAX_PX and 26 + 2 * MOST + 22 + 8 <= ask.MAX_PX
print('1 ok: the kit packs for %d px and %d bytes, the limits of the judge path; a row of eight cuts of %d px is %d px wide' % (PX, BYTES, MOST, 8 + BURST * (MOST + 4)), flush=True)

# ---------------------------------------------------------------- 2. the largest rows, of noise
rows = [row('ABCDEFGH'[i], BURST if i % 2 == 0 else BURST // 2, MOST if i % 2 == 0 else 2 * MOST, 2 * MOST if i < 4 else 96 + 24 * i) for i in range(8)]
made = pack(rows)
assert [x for _, _, letters in made for x in letters] == list('ABCDEFGH') and len(made) > 2, [letters for _, _, letters in made]
folder = base / 'seat'
folder.mkdir()
names = []
for i, (image, data, letters) in enumerate(made, 1):
    assert image.shape[1] <= ask.MAX_PX and image.shape[0] <= ask.MAX_PX and len(data) <= ask.MAX_BYTES, (i, image.shape, len(data))
    names.append('S1_bursts%d.png' % i)
    (folder / names[-1]).write_bytes(data)
    back = telemetry.read_png(folder / names[-1])
    assert back.shape[:2] == image.shape[:2] and ask.size_of(data) == (image.shape[1], image.shape[0])
    y = 6
    for r in (r for r in rows if r['letter'] in letters):         # the place sheet() gives a row: a line of words, the cuts, their frames
        y += 22
        x = 8
        for p in r['pics']:
            assert np.array_equal(back[y:y + p.shape[0], x:x + p.shape[1], :3], p), (i, r['letter'])
            x += p.shape[1] + 4
        y += max(p.shape[0] for p in r['pics']) + 26
line, receipt = ask.first_message('a question', folder, names)
assert [x['name'] for x in receipt['pictures']] == names and len(names) == len(made)
for x in receipt['pictures']:                                     # a Claude seat: the file itself, not a reduced copy
    assert x['reduced'] is False and x['sent_sha256'] == x['sha256'] == hashlib.sha256((folder / x['name']).read_bytes()).hexdigest() and x['media_type'] == 'image/png', x
print('2 ok: 8 rows of noise at the largest cuts are %d sheets of at most %d x %d px and %d bytes; every row once, in order, pixel for pixel; a Claude seat is sent the files as they are'
      % (len(made), max(m[0].shape[1] for m in made), max(m[0].shape[0] for m in made), max(len(m[1]) for m in made)), flush=True)

# ---------------------------------------------------------------- 3. the rows of an earlier look's sheets stay apart
small = [row(x, BURST, 96, 96, noise=False) for x in 'ABCDEFGH']
assert [letters for _, _, letters in pack(small)] == [list('ABCDEFGH')]
like = [['A', 'B', 'C'], ['D', 'E'], ['F', 'G', 'H']]
assert [letters for _, _, letters in pack(small, like)] == like
assert [letters for _, _, letters in pack(small[:2] + small[3:], like)] == [['A', 'B'], ['D', 'E'], ['F', 'G', 'H']]      # a row the new look does not have
print('3 ok: with an earlier look\'s sheets the rows are packed as that look had them', flush=True)

# ---------------------------------------------------------------- 4. a row over the limits by itself
for bad, word in ((row('A', BURST + 1, MOST, 96, noise=False), 'row A'), (row('B', BURST, MOST, ask.MAX_PX, noise=False), 'row B'), (row('C', BURST, MOST, 1500), 'row C')):
    try:
        pack(small[3:5] + [bad])
    except ValueError as e:
        assert word in str(e) and 'over the limits of a sheet by itself' in str(e), str(e)
    else:
        raise AssertionError('packed: a row over the limits (%s)' % word)
print('4 ok: a row that is too wide, too high or too heavy for a sheet is an error; no smaller picture is made of it', flush=True)

# ---------------------------------------------------------------- 5. what a view must be
PIN = {'simulate.py': 'a' * 64, 'data/channels.npz': 'b' * 64}
SHOT = dict(id='S1', frames=12)


def view(name, change=None):
    """A view folder as kit/motiondraft.py and kit/motionsee.py leave it (out/check), with one planted change."""
    d = base / name
    check = d / 'work/out/check'
    check.mkdir(parents=True)
    strip = telemetry.canvas(640, 360, BG)
    telemetry.write_png(check / 'motion.png', strip)
    packed = pack([row(x, BURST, 96, 96, noise=False) for x in 'ABCDE'], [['A', 'B'], ['C', 'D', 'E']])
    sheets = []
    for i, (image, data, letters) in enumerate(packed, 1):
        (check / ('look%d.png' % i)).write_bytes(data)
        sheets.append(dict(file='look%d.png' % i, size=list(image.shape[1::-1]), bytes=len(data), rows=letters))
    bursts = [dict(row=x, thing='T' + x, kind='target', frames=[1, 8], cut=[0, 0, 96, 96], larger=False, sheet=1 if x in 'AB' else 2) for x in 'ABCDE']
    look = dict(shot='S1', frames=12, fps=24, size=[1920, 1080], pin=PIN, camera={}, things=[], events=[], bursts=bursts, sheets=sheets, limits=dict(px=PX, bytes=BYTES))
    line = dict(shot='S1', frames=12, pin=PIN, size=[640, 360])
    if change:
        change(check, look, line)
    (check / 'look.json').write_text(json.dumps(look))
    (check / 'timeline.json').write_text(json.dumps(line))
    return d, look


def picture(check, look, line, which, image):
    """Put another picture in the place of the strip or of sheet 1, with its true size in the record."""
    telemetry.write_png(check / which, image)
    if which == 'motion.png':
        line['size'] = list(image.shape[1::-1])
    else:
        look['sheets'][0].update(size=list(image.shape[1::-1]), bytes=(check / which).stat().st_size)


def other(look, **kw):
    look['bursts'][2].update(kw)


d, look = view('good')
k = motionlook.inspect(d / 'work/out', SHOT, PIN)
assert k == look and [name for _, name in motionlook.pictures(d, k, 'S1')] == ['S1_strip.png', 'S1_bursts1.png', 'S1_bursts2.png']
assert [name for _, name in motionlook.pictures(d, k, 'S1', 'BEFORE_')] == ['BEFORE_S1_strip.png', 'BEFORE_S1_bursts1.png', 'BEFORE_S1_bursts2.png']
assert motionlook.sheet_names(k, '', 'AFTER') == ['AFTER_bursts1.png', 'AFTER_bursts2.png'] and motionlook.spoken(motionlook.sheet_names(k, 'S1')) == 'S1_bursts1.png and S1_bursts2.png'
assert motionlook.digests(d, k, 'S1') == [hashlib.sha256(src.read_bytes()).hexdigest() for src, _ in motionlook.pictures(d, k, 'S1')]
noise = lambda w, h: rng.integers(0, 256, (h, w, 3), dtype=np.uint8)
PLANTED = dict(
    sheet_px=(lambda c, k, t: picture(c, k, t, 'look1.png', telemetry.canvas(ask.MAX_PX + 1, 300, BG)), 'look1.png is over what a seat gets as it is'),
    sheet_bytes=(lambda c, k, t: picture(c, k, t, 'look1.png', noise(1900, 700)), 'look1.png is over what a seat gets as it is'),
    strip_px=(lambda c, k, t: picture(c, k, t, 'motion.png', telemetry.canvas(640, ask.MAX_PX + 1, BG)), 'motion.png is over what a seat gets as it is'),
    strip_bytes=(lambda c, k, t: picture(c, k, t, 'motion.png', noise(1900, 700)), 'motion.png is over what a seat gets as it is'),
    row_in_none=(lambda c, k, t: k['sheets'][1].update(rows=['C', 'D']), 'do not hold every row once'),
    row_in_two=(lambda c, k, t: k['sheets'][1].update(rows=['B', 'C', 'D', 'E']), 'do not hold every row once'),
    row_elsewhere=(lambda c, k, t: other(k, sheet=1), 'do not hold every row once'),
    order=(lambda c, k, t: k['sheets'][1].update(rows=['D', 'C', 'E']), 'do not hold every row once'),
    no_file=(lambda c, k, t: (c / 'look2.png').unlink(), 'look2.png'),
    old_form=(lambda c, k, t: (k.pop('sheets'), k.update(sheet=[960, 500])), 'incomplete look'),
    sheet_name=(lambda c, k, t: k['sheets'][1].update(file='look.png'), 'incomplete look'),
    other_pin_look=(lambda c, k, t: k.update(pin=dict(PIN, **{'simulate.py': 'c' * 64})), 'wrong motion look'),
    other_pin_strip=(lambda c, k, t: t.update(pin=dict(PIN, **{'data/channels.npz': 'c' * 64})), 'wrong motion look'),
    other_shot=(lambda c, k, t: k.update(shot='S2'), 'wrong motion look'),
    other_length=(lambda c, k, t: t.update(frames=10), 'wrong motion look'))
for name, (change, word) in PLANTED.items():
    d, _ = view(name, change)
    try:
        motionlook.inspect(d / 'work/out', SHOT, PIN)
    except (ValueError, OSError) as e:
        assert word in str(e), (name, str(e))
    else:
        raise AssertionError('taken as a view: %s' % name)
d, _ = view('another_version')                                    # a whole view, of another version of the data than the one that is looked at
try:
    motionlook.inspect(d / 'work/out', SHOT, dict(PIN, **{'simulate.py': 'd' * 64}))
except ValueError as e:
    assert 'wrong motion look' in str(e), str(e)
else:
    raise AssertionError('taken as a view: the look of another version of the data')
print('5 ok: a view as the kit leaves it is taken; %d planted views are refused, and so is the view of another version of the data' % len(PLANTED), flush=True)

# ---------------------------------------------------------------- 6. the cards say what the strip shows
import inspect  # noqa: E402
import re  # noqa: E402
import types  # noqa: E402

from kit import motiondraft  # noqa: E402  (the strip's own rule: windows(); the traces of sheet())

assert 'traces = varying[:%d]' % motionlook.TRACES in inspect.getsource(motiondraft.sheet), 'the kit draws another number of traces than the card says'
MOMENTS = [5, 9, 16, 20, 30, 34, 42, 46, 57, 61, 70, 74]


def strip_view(name, n, moments, changing, wide=None):
    """A view whose timeline.json is the kit's for a shot of n frames with these moments and so many values that change;
    wide: the strip is a picture so many pixels wide (the kit's is 1920)."""
    def change(check, look, line):
        line.update(frames=n, shown=motiondraft.windows(n, moments), columns=[dict(channel='c%d' % i, component=0, extent=1.0 if i < changing else 0.0) for i in range(changing + 2)])
        look.update(frames=n)
        if wide:
            picture(check, look, line, 'motion.png', telemetry.canvas(wide, 64, BG))
    return view(name, change)


LONG = '32 of the 96 frames of the shot (frames 1 to 8, 12 to 19, 26 to 33 and 38 to 45; no other frame is pictured in it)'
BELOW = 'through every frame of the shot and the traces of the data over every frame'      # what the card said after "a line of pixels" before it was filled from the record
WAS = ('- @STRIP@ shows @SHOWN@, small, row after row in order, each with its frame number; below them a line of pixels\n'
       '  through every frame of the shot and the traces of the data over every frame@TRACES@.\n')      # the card's two lines before, with the marker they had
STRIPS = dict(                                                    # name: (frames, moments, values that change, the frames in words, what is below them in words)
    whole=(32, [5, 20], 3, 'every frame of the shot (32)', BELOW),
    long=(96, MOMENTS, 15, LONG, BELOW),
    sixteen=(96, MOMENTS, 16, LONG, BELOW),
    many=(96, MOMENTS, 18, LONG, BELOW + ' (of the 18 values of the data that change the first 16 have a trace)'),
    joined=(40, [5, 13, 30], 1, '24 of the 40 frames of the shot (frames 1 to 16 and 26 to 33; no other frame is pictured in it)', BELOW))
cards = {name: (L.tree / 'judge' / name).read_text() for name in ('MOTIONLOOK.md', 'MOTIONLOOK_CHECK.md')}


def filled(card, **kw):
    """A card with its markers filled as common/lib.py fill() fills them; a marker that is left stays in the text."""
    text = cards[card]
    for key, value in dict(kw, SCENE_LINE='A scene.').items():
        text = text.replace('@%s@' % key, str(value))
    return text


assert all('every frame of the shot' not in ' '.join(text.split()) for text in cards.values()), 'a card says "every frame of the shot" by itself'
assert '@SHOWN@' in cards['MOTIONLOOK.md'] and '@BELOW@' in cards['MOTIONLOOK.md'] and '@BEFORE_SHOWN@' in cards['MOTIONLOOK_CHECK.md'] and '@AFTER_SHOWN@' in cards['MOTIONLOOK_CHECK.md']
assert not any(x in ' '.join(text.split()) for text in cards.values() for x in ('the traces of the data', 'through every frame', 'over every frame')), \
    'a card says by itself, not from the view\'s record, what the line of pixels runs through or what the traces run over'


def asked_of(d, n):
    """The question both seats of a look get about this view (Look.ask), as it is sent."""
    asked = []
    seat = types.SimpleNamespace(station='data', cfg=dict(fable=True, judge_min=6), ns=dict(
        jprompt=filled, judge=lambda *a, **kw: asked.append(a), judged=lambda seats, minutes: {}))
    motionlook.Look.ask(seat, 'r0', {'S1': dict(id='S1', frames=n, intent='An intent.')}, {'S1': (d, motionlook.inspect(d / 'work/out', dict(id='S1', frames=n), PIN))})
    assert len(asked) == 2 and asked[0][1] == asked[1][1], [a[0] for a in asked]
    assert not re.findall(r'@[A-Z][A-Z_0-9]*@', asked[0][1]), 'a marker of the card is left in the question: %s' % re.findall(r'@[A-Z][A-Z_0-9]*@', asked[0][1])
    return asked[0][1]


question = lambda d, n: ' '.join(asked_of(d, n).split())                  # noqa: E731  (the same in one line)
for name, (n, moments, changing, frames, below) in STRIPS.items():
    d, k = strip_view('strip_' + name, n, moments, changing)
    assert motionlook.strip_shows(d) == (frames, below), (name, motionlook.strip_shows(d))
    q = question(d, n)
    said = '- S1_strip.png shows %s, small, row after row in order, each with its frame number; below them a line of pixels %s. - The bursts:' % (frames, below)
    assert said in q, (name, q[q.find('- S1_strip'):][:500])
    # a strip of which the sentence the card had was true (no more frames than a trace has columns, a value that changes): the seat gets that sentence, byte for byte
    line = WAS.replace('@STRIP@', 'S1_strip.png').replace('@SHOWN@', frames).replace('@TRACES@', below[len(BELOW):])
    assert below.startswith(BELOW) and asked_of(d, n).count(line) == 1, 'the sentence on the strip is not, byte for byte, the one the card had: %s' % name
    assert (n <= 32) == ('shows every frame of the shot' in q), name
UNSAID = '; the view does not say which values of the data change, so nothing is said here of their traces'
d, _ = view('strip_unsaid')                                       # a view whose record does not say which frames, nor which values change: the card does not claim any
assert motionlook.strip_shows(d) == ('some of the frames of the shot (the view does not say which)', 'through every frame of the shot' + UNSAID), \
    'of a view that does not say which values change the card says more than that: %s' % motionlook.strip_shows(d)[1]
for bad in (dict(shown=[]), dict(shown=[1, 2, 2]), dict(shown=[0, 1]), dict(shown=[1, 13]), dict(shown='all')):
    d, _ = view('strip_bad%d' % len(list(base.glob('strip_bad*'))), lambda check, look, line: line.update(bad))
    assert motionlook.strip_shows(d)[0].startswith('some of the frames'), bad
# what is below the pictures, from the record. The kit's own expressions (kit/motiondraft.py sheet()): the line of pixels has one column a pixel of the strip, the
# column x showing the frame x * n // w; a trace is TRACE_MARGIN columns narrower; a trace is drawn of a value that changes and of no other
source = inspect.getsource(motiondraft.sheet)
assert 'a[np.arange(w) * n // w, row]' in source, 'the kit takes the line of pixels from other frames than the card says'
assert 'x = np.arange(w - %d)' % motionlook.TRACE_MARGIN in source, 'a trace of the kit has another number of columns than the card says'
assert "varying = [c for c in timeline['columns'] if c['extent'] > 0]" in source and 'for c in traces:' in source, 'the kit draws a trace of other values than those that change'
W, T = 1920, 1920 - motionlook.TRACE_MARGIN
LINE, OVER = 'through every frame of the shot', ' and the traces of the data over every frame'
part = lambda n: ' and the traces of the data over the shot, each %d columns wide for its %d frames (not every frame has a column of its own)' % (T, n)  # noqa: E731
some = lambda n: 'through %d of the %d frames of the shot, evenly spaced (the strip is %d pixels wide)' % (W, n, W)  # noqa: E731
LINES = dict(                                                     # name: (frames, values that change, what is below the pictures in words)
    none=(96, 0, LINE + '; no value of the data changes in this shot, so no trace is drawn'),
    one=(96, 1, LINE + OVER),
    trace_edge=(T, 2, LINE + OVER),
    trace_over=(T + 1, 2, LINE + part(T + 1)),
    line_edge=(W, 2, LINE + part(W)),
    line_over=(W + 1, 2, some(W + 1) + part(W + 1)),
    longer=(2400, 18, some(2400) + part(2400) + ' (of the 18 values of the data that change the first 16 have a trace)'),
    longer_none=(2400, 0, some(2400) + '; no value of the data changes in this shot, so no trace is drawn'))
for name, (n, changing, below) in LINES.items():
    d, _ = strip_view('line_' + name, n, MOMENTS, changing, wide=W)
    assert motionlook.strip_shows(d)[1] == below, (name, motionlook.strip_shows(d)[1])
    drawn = len(set((np.arange(W) * n // W).tolist()))             # the frames of which the kit's line of pixels has a column
    assert (drawn == n) == ('through every frame of the shot' in below) and (drawn == n or 'through %d of the %d frames' % (drawn, n) in below), (name, drawn)
    assert (n <= T and changing > 0) == ('over every frame' in below) and (changing > 0) == ('the traces of the data' in below), name
    q = question(d, n)
    assert '; below them a line of pixels %s. - The bursts:' % below in q, (name, q[q.find('- S1_strip'):][:600])
for name, change, below in (                                      # a record that does not say how wide the strip is, or says a width no trace fits
        ('no_size', lambda check, look, line: (line.update(frames=96, shown=motiondraft.windows(96, MOMENTS), columns=[dict(channel='c', component=0, extent=1.0)]), line.pop('size')),
         'over the shot (the view does not say through how many of its frames) and the traces of the data over the shot (the view does not say over how many of its frames)'),
        ('narrow', lambda check, look, line: (line.update(frames=96, shown=motiondraft.windows(96, MOMENTS), columns=[dict(channel='c', component=0, extent=1.0)]),
                                              picture(check, look, line, 'motion.png', telemetry.canvas(motionlook.TRACE_MARGIN, 64, BG))),
         LINE + ' and the traces of the data over the shot (the view does not say over how many of its frames)')):
    d, _ = view('line_' + name, change)
    assert motionlook.strip_shows(d)[1] == below, (name, motionlook.strip_shows(d)[1])
# a record whose size is a list that is no pair with a whole number of pixels first (the kit writes [width, height]: kit/motiondraft.py render()), or no list:
# no width is read out of it, and the words are those of a record with no size
NO_SIZE = 'over the shot (the view does not say through how many of its frames) and the traces of the data over the shot (the view does not say over how many of its frames)'
SIZES = ([1920], [1920, 1764, 3], [1920.0, 1764], [1920.5, 1764], [True, 1764], [], ['1920', 1764], [0, 1764], [-1920, 1764], [None, 1764], 1920, '1920x1764', None, dict(w=1920))
for i, size in enumerate(SIZES):
    d, _ = view('line_size%d' % i, lambda check, look, line: line.update(frames=96, shown=motiondraft.windows(96, MOMENTS), columns=[dict(channel='c', component=0, extent=1.0)], size=size))
    assert motionlook.strip_shows(d)[1] == NO_SIZE, 'a width is read out of a size that is no pair with a whole number of pixels first: %r -> %s' % (size, motionlook.strip_shows(d)[1])
# nor out of a pair whose second entry is no whole number of pixels (a size is two whole numbers or it is no size; a view with such a size is refused before any
# card is written, common/evidence.py png(): this holds strip_shows() read by itself)
HEIGHTS = ([1920, 1764.5], [1920, 1764.0], [1920, '1764'], [1920, 0], [1920, -1764], [1920, None], [1920, True])
for i, size in enumerate(HEIGHTS):
    d, _ = view('line_height%d' % i, lambda check, look, line: line.update(frames=96, shown=motiondraft.windows(96, MOMENTS), columns=[dict(channel='c', component=0, extent=1.0)], size=size))
    assert motionlook.strip_shows(d)[1] == NO_SIZE, 'a width is read out of a size whose height is no whole number of pixels: %r -> %s' % (size, motionlook.strip_shows(d)[1])
d, _ = view('line_size_pair', lambda check, look, line: line.update(frames=96, shown=motiondraft.windows(96, MOMENTS), columns=[dict(channel='c', component=0, extent=1.0)], size=[1920, 1764]))
assert motionlook.strip_shows(d)[1] == LINE + OVER, motionlook.strip_shows(d)[1]      # (the same record with the size the kit writes: the width is read)
print('6 ok: the cards say what the strip shows (%s); the question of both seats holds it, with no marker left; "every frame of the shot" stands only where the kit draws every frame; '
      'what is below the pictures is said from the record (%s): no trace where no value changes, the line through every frame up to %d frames, a trace over every frame up to %d; '
      'where the sentence the card had was true (%d strips) a seat gets it byte for byte; %d sizes that are no pair with a whole number of pixels first and %d whose height is no whole number of pixels give no width'
      % (', '.join(STRIPS), ', '.join(LINES), W, T, len(STRIPS), len(SIZES), len(HEIGHTS)), flush=True)

# ---------------------------------------------------------------- 7. the card says at which frame an event stands
import math  # noqa: E402

import channels  # noqa: E402  (the kit's data lane)

EVENT = ("An event is listed at the frame of its instant: frame f shows the shot's second (f - 1) / fps, and an event of the data stands at the frame at or just "
         "before its moment; a blow that starts a motion therefore shows as the change from that frame to the next, and where the contract places an event one frame "
         "after the data's frame both can name the same moment; a larger difference, or the contract's frame before the data's, is not explained by this.")
card = ' '.join(cards['MOTIONLOOK.md'].split())
assert 'An event is listed at the frame of its instant' in card, 'the card does not say at which frame an event is listed'
m = re.search(r"where the contract places an event (\w+) frames? after the data's frame both can name the same moment; a larger difference, or the contract's frame "
              r"before the data's, is not explained by this\.", card)
assert m, 'the card does not bound the difference it explains'
bound = dict(one=1, two=2, three=3).get(m.group(1))
FPS, N, SECONDS = 24, 40, 2.0
moments = sorted({0.0, 0.25, 0.26, 7 / 24, 7 / 24 + 1e-6, 0.99, 1.0, 1.0001, 1.9} | {round(float(x), 6) for x in rng.uniform(0.0, 1.95, 60)})
folder = base / 'events_data'
channels.save(folder, 240, {'rim': np.linspace(0.0, 1.0, int(SECONDS * 240) + 1)}, events=[dict(t=t, kind='tick') for t in moments], seconds=SECONDS, fps=FPS, frames=N,
              meta=dict(program='simulate.py', channels=dict(rim=dict(unit='rad', what='a rim'))))
D = channels.load(folder)
between = 0
for before in (0, 7):                                             # a first shot, and a shot with seven frames of earlier shots before it
    line = motiondraft.measure(D, dict(fps=FPS, data=dict(channels=[dict(name='rim', kind='angle')])), dict(id='S1', frames=N, before=before))
    listed = {e['t']: e['frame'] for e in line['events']}
    most = 0
    for t in moments:
        real = t * FPS - before + 1                               # kit/channels.py shot(): "an event at second t happens at the shot's frame t * fps - before + 1"
        if not 1 <= real < N + 1:
            assert t not in listed, (before, t)
            continue
        f = listed[t]
        assert f == math.floor(real) and (f - 1 + before) / FPS <= t < (f + before) / FPS, \
            'the kit lists an event at another frame than the card says (not the frame at or just before its moment): second %r, frame %r of %r' % (t, f, real)
        between += real != f
        most = max(most, math.ceil(real) - f)                     # a contract that names the next whole frame: so many frames after the data's
    assert most == 1 == bound, 'the card bounds the difference otherwise than the kit\'s rule gives: the card says %s, the rule gives %d' % (m.group(1), most)
assert between >= 100, between
assert "int(np.floor(e['t'] * fps - before)) + 1" in inspect.getsource(motiondraft.measure), 'the strip lists a data event by another rule than the card says'
assert "int(np.floor(e['t'] * tl['fps'] - before)) + 1" in inspect.getsource(motionsee.look), 'the look lists a data event by another rule than the strip'
assert 't * fps - before + 1' in ' '.join(inspect.getsource(channels.shot).split()) and "e['t'] * me['fps'] - me['before'] + 1" in (L.tree / 'roles' / 'SHOT.md').read_text()
assert EVENT in q and EVENT in card, 'the question of a seat does not hold the card\'s sentence on the frame of an event'
print('7 ok: the card says an event stands at the frame at or just before its moment; the kit lists %d events between two frames so, with and without frames before the shot; '
      'the next whole frame is one frame after and never before: the bound the card states' % between, flush=True)

# ---------------------------------------------------------------- 8. a check says each strip from its own view
LATER = '32 of the 96 frames of the shot (frames 12 to 19, 23 to 30, 37 to 44 and 49 to 56; no other frame is pictured in it)'
d0, _ = strip_view('check_before', 96, MOMENTS, 3)
d1, _ = strip_view('check_after', 96, [f + 11 for f in MOMENTS], 3, wide=800)      # the change moved the moments: another strip, of other frames
k0, k1 = (motionlook.inspect(d / 'work/out', dict(id='S1', frames=96), PIN) for d in (d0, d1))
assert motionlook.strip_shows(d0)[0] == LONG and motionlook.strip_shows(d1)[0] == LATER, (motionlook.strip_shows(d0)[0], motionlook.strip_shows(d1)[0])
assert motionlook.digests(d0, k0, 'S1') != motionlook.digests(d1, k1, 'S1')
asked = []
seat = types.SimpleNamespace(station='data', cfg=dict(fable=True, judge_min=6), ns=dict(
    jprompt=filled, judge=lambda *a, **kw: asked.append(a), judged=lambda seats, minutes: {}))
out, rest, other = motionlook.Look.check(seat, 1, [], {'S1': (d0, k0)}, {'S1': (d1, k1)}, {'S1': dict(id='S1', frames=96)}, 'sim_a')
assert (out, rest, other) == ({}, [], dict(said_of=[], not_judged=['S1'], same_pictures=[])), (out, rest, other)
assert len(asked) == 2 and asked[0][1] == asked[1][1] and asked[0][3] == 'motionlook_check_schema.json', [a[0] for a in asked]
assert not re.findall(r'@[A-Z][A-Z_0-9]*@', asked[0][1]), 'a marker of the card is left in the question of a check: %s' % re.findall(r'@[A-Z][A-Z_0-9]*@', asked[0][1])
q = ' '.join(asked[0][1].split())
assert '- BEFORE_strip.png shows %s as it was, AFTER_strip.png %s as it is now: small, row after row, each with its frame number.' % (LONG, LATER) in q, \
    'the question of a check does not say each strip from its own view: %s' % q[q.find('- BEFORE_strip'):][:700]
assert q.count(LONG) == 1 and q.count(LATER) == 1, (q.count(LONG), q.count(LATER))
assert [name for _, name in asked[0][2]][:1] == ['BEFORE_strip.png'] and 'AFTER_strip.png' in [name for _, name in asked[0][2]], [name for _, name in asked[0][2]]
print('8 ok: the question of a check says the strip as it was from the view before (frames 1 to 8, ...) and the strip as it is now from the view after (frames 12 to 19, ...), '
      'each once, for both seats, with no marker left', flush=True)
print('look_sheets ok')
