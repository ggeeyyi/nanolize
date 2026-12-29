# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The farm worker of one local machine and the frame its time limit ended (node/pworker.py: others(), again()).

No GPU and no Blender here: the two functions are taken from the worker's own text and run with a stand-in scene,
a stand-in render and a stand-in `nvidia-smi`. What a real card does (a second render beside the farm, the
second render of a frame, what it reaches) is measured in jobs on GPU nodes and is not claimed here.

1. others(): how many compute programs beside this one are on the worker's card, from what `nvidia-smi` lists
   after a render of the worker: its own program is one of the rows, so the count less one; the rows of another
   card do not count; no answer, or nothing listed where the worker itself must be, is "not known" (None).
2. again(), `local.frame_seconds` "stretched":
   - a frame its limit ended on a card that is as it was measured (measured free, nobody else on it) is NOT
     rendered again: the reference card ends frames by their limit too. A heavy scene costs what it costs.
   - another compute program on the card, or a card that was in use while it was measured: the frame is rendered
     ONCE more, the limit times samples asked / samples reached and a tenth more, 4 times at most, in a render
     session of its own; the limit, the kept session and the exposure are afterwards as they were; what the
     first render was comes back for the record, with the ground.
   - a frame that reached its samples, or that stopped before its limit by itself, is not rendered again.
   - a second render that does not finish is an error, and the scene's settings are as they were.
3. again(), "reference": never a second render (the site chose the seconds); who else was on the card is still
   noted for the record."""
import re
import stat
import sys
import tempfile
import textwrap
import time
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402
import machine  # noqa: E402

tmp = Path(tempfile.mkdtemp(prefix='port_PR2_again-'))
text = Path(c2vtree.find('pworker.py', tree)).read_text()


def source(name):
    """The text of a function of the worker's block for one local machine."""
    m = re.search(r'^    def %s\(.*?(?=^    def |^    [A-Z_]+ = |^\S)' % name, text, re.S | re.M)
    assert m, 'node/pworker.py has no function %s in its block for one local machine' % name
    return textwrap.dedent(m.group(0))


class Box:
    def __init__(self, **kw):
        self.__dict__.update(kw)


ROWS = tmp / 'rows.txt'
smi = tmp / 'smi.py'
smi.write_text('#!%s\nimport sys\ntext = open(%r).read()\nif text.startswith("FAIL"):\n    sys.exit(9)\nsys.stdout.write(text)\n' % (sys.executable, str(ROWS)))
smi.chmod(smi.stat().st_mode | stat.S_IXUSR)
machine.SMI_APPS = [str(smi)]
CARD, OTHER = 'GPU-00000001-1111-2222-3333-000000000001', 'GPU-00000002-1111-2222-3333-000000000002'


def on_card(*rows):
    ROWS.write_text(''.join('%s, %d, %d\n' % r for r in rows) if rows and rows[0] != 'FAIL' else ('FAIL' if rows else ''))


def worker(seconds='stretched', busy_then=False, gpu=CARD, finished=True, reach=None):
    """The names the two functions live among, with a scene whose render is a stand-in: each render notes the limit,
    the session and the exposure it ran with, and says it reached `reach` samples (the next number of the list)."""
    import subprocess
    sc = Box(cycles=Box(time_limit=5.0, samples=2048), render=Box(use_persistent_data=True), view_settings=Box(exposure=0.25), tags=0)
    sc.update_tag = lambda: setattr(sc, 'tags', sc.tags + 1)
    ns = dict(machine=machine, subprocess=subprocess, time=time, GPU=gpu, STATE={}, AGAIN=4.0, SECONDS=seconds, BUSY_THEN=busy_then, renders=[], logs=[], sc=sc)
    ns['log'] = lambda *a: ns['logs'].append(' '.join(str(x) for x in a))
    ns['np'] = Box(interp=lambda f, frames, stops: 0.5)

    def render(write_still=True):
        ns['renders'].append(dict(limit=sc.cycles.time_limit, kept=sc.render.use_persistent_data, exposure=sc.view_settings.exposure, tags=sc.tags))
        ns['STATE']['next'] = (reach or [2048]).pop(0)
        return {'FINISHED'} if finished else {'CANCELLED'}
    ns['bpy'] = Box(ops=Box(render=Box(render=render)))
    ns['hear'] = lambda: 'said'
    ns['heard'] = lambda said: ns['STATE'].update(said='Fra:1 | Sample %d/2048\n' % ns['STATE']['next'], try_s=7.5)
    for name in ('others', 'again'):
        exec(compile(source(name), 'pworker.py:' + name, 'exec'), ns)
    return ns


def first(w, reached, seconds):
    """The worker's first render of a frame ended: it reached `reached` samples in `seconds`."""
    w['STATE'].update(said='Fra:1 | Sample %d/2048\nFra:1 | Sample 0/2048\n' % reached, try_s=seconds)


# ---------------------------------------------------------------- 1. who else is on the card
w = worker()
for rows, want in (([(CARD, 4711, 3900)], 0), ([(CARD, 4711, 3900), (CARD, 9, 516)], 1), ([(CARD, 1, 1), (CARD, 2, 2), (CARD, 3, 3)], 2),
                   ([(CARD, 4711, 3900), (OTHER, 5, 500)], 0), ([(OTHER, 5, 500)], None), ([], None), (['FAIL'], None)):
    on_card(*rows)
    assert w['others']() == want, (rows, w['others'](), want)
machine.SMI_APPS = [str(tmp / 'no-such-program')]
assert w['others']() is None, 'no `nvidia-smi`: not known'
machine.SMI_APPS = [str(smi)]
on_card((CARD, 4711, 3900), (OTHER, 5, 500))
assert worker(gpu='0')['others']() == 1, 'a worker that has its card by number sees one card: every row is that card\'s'
print('1. the other compute programs on the card are what `nvidia-smi` lists after a render, less the worker\'s own; no answer is "not known"')

# ---------------------------------------------------------------- 2. "stretched"
# a card that is as it was measured: never twice
on_card((CARD, 4711, 3900))
w = worker()
first(w, 700, 5.2)
assert w['again'](w['sc'], 7, None) is None and w['renders'] == [] and w['STATE']['others'] == 0 and w['logs'] == [], \
    'a frame its limit ended on a free, measured card is not rendered again: %r' % w['renders']
# another compute program on the card: once more, with the limit the frame itself showed
on_card((CARD, 4711, 3900), (CARD, 9, 3400))
w = worker(reach=[1900])
first(w, 700, 5.2)
got = w['again'](w['sc'], 7, None)
by = 1.1 * 2048 / 700
assert got == dict(samples_reached=700, time_limit_s=5.0, try_s=5.2, others=1, ground=['program'], by=by, most=4.0), got
assert len(w['renders']) == 1 and abs(w['renders'][0]['limit'] - 5.0 * by) < 1e-9 and w['renders'][0]['kept'] is False and w['renders'][0]['tags'] == 1, w['renders']
assert w['sc'].cycles.time_limit == 5.0 and w['sc'].render.use_persistent_data is True and w['sc'].tags == 2 and w['sc'].view_settings.exposure == 0.25, \
    'after the second render the limit and the kept session are as they were'
assert machine.reached(w['STATE']['said']) == 1900 and w['STATE']['try_s'] == 7.5 and w['STATE']['others'] == 1, w['STATE']
assert len(w['logs']) == 1 and 'frame 7 was ended by its limit of 5.0 s with 700 of 2048 samples' in w['logs'][0] and '1 other compute program is on it now' in w['logs'][0] \
    and 'rendered once more with a limit of %.1f s' % (5.0 * by) in w['logs'][0], w['logs']
# When the first render also released its session there is no worker to subtract.
for rows, want in (([], 0), ([(OTHER, 8, 100)], 0), ([(CARD, 9, 3400)], 1), (['FAIL'], None)):
    on_card(*rows)
    fresh = worker(reach=[1900])
    fresh['sc'].render.use_persistent_data = False
    first(fresh, 700, 5.2)
    retried = fresh['again'](fresh['sc'], 7, None)
    assert fresh['STATE']['others'] == want and bool(retried) == bool(want), (rows, retried)
    assert len(fresh['renders']) == int(bool(want)) and fresh['sc'].render.use_persistent_data is False
on_card((CARD, 4711, 3900), (CARD, 9, 3400))
# the bound: 4 times
w = worker(reach=[900])
first(w, 100, 5.0)
got = w['again'](w['sc'], 8, None)
assert got['by'] == 4.0 and w['renders'][0]['limit'] == 20.0 and len(w['renders']) == 1, (got, w['renders'])
# the card was in use while it was measured, and nobody is on it now: the measure is the ground
on_card((CARD, 4711, 3900))
w = worker(busy_then=True, reach=[2048])
first(w, 1500, 5.4)
got = w['again'](w['sc'], 9, None)
assert got['ground'] == ['measure'] and got['others'] == 0 and abs(got['by'] - 1.1 * 2048 / 1500) < 1e-9 and len(w['renders']) == 1, got
assert 'it was in use by another program while it was measured' in w['logs'][0], w['logs']
on_card((CARD, 4711, 3900), (CARD, 9, 3400), (CARD, 10, 3400))
w = worker(busy_then=True, reach=[2048])
first(w, 1500, 5.4)
assert w['again'](w['sc'], 9, None)['ground'] == ['measure', 'program'] and '2 other compute programs are on it now' in w['logs'][0], w['logs']
# with the look's exposure keys: the second render gets the same exposure as the first, and it is put back
w = worker(reach=[2048])
first(w, 700, 5.2)
w['again'](w['sc'], 7, [(1, 0.0), (9, 1.0)])
assert w['renders'][0]['exposure'] == 0.75 and w['sc'].view_settings.exposure == 0.25, w['renders']
# no second render: the samples were reached; the frame stopped before its limit by itself; nothing is known of what it reached
for reached, seconds in ((2048, 5.3), (700, 4.6)):
    w = worker()
    first(w, reached, seconds)
    assert w['again'](w['sc'], 7, None) is None and w['renders'] == [], (reached, seconds, w['renders'])
w = worker()
w['STATE'].update(said='Saved: x.png\n', try_s=5.3)
assert w['again'](w['sc'], 7, None) is None and w['renders'] == []
# who is on the card is not known: no ground, no second render (not known is not "busy")
on_card()
w = worker()
first(w, 700, 5.2)
assert w['again'](w['sc'], 7, None) is None and w['renders'] == [] and w['STATE']['others'] is None
# a second render that does not finish
on_card((CARD, 4711, 3900), (CARD, 9, 3400))
w = worker(finished=False)
first(w, 700, 5.2)
try:
    w['again'](w['sc'], 7, [(1, 0.0), (9, 1.0)])
    raise AssertionError('a second render that did not finish was taken for a picture')
except RuntimeError as exc:
    assert 'frame not rendered' in str(exc)
assert w['sc'].cycles.time_limit == 5.0 and w['sc'].render.use_persistent_data is True and w['sc'].view_settings.exposure == 0.25
print('2. "stretched": never twice on a card that is as it was measured; once more, in a session of its own, with the limit the frame showed '
      '(4 times at most), when the card is not; the scene\'s settings are afterwards as they were')

# Check the clock and the limits together without depending on CPU throughput.
# Model a session which keeps the limit it opened with. A new one must see the
# longer limit, and it must never leak into the first attempt of the next frame.
def timed_attempts(keep):
    w = worker(busy_then=True)
    sc, state = w['sc'], w['STATE']
    sc.cycles.time_limit, sc.render.use_persistent_data = 1.0, keep
    limits = []
    now, cached = 0.0, None

    def render(write_still=True):
        nonlocal now, cached
        persistent = sc.render.use_persistent_data
        limit = cached if persistent and cached is not None else sc.cycles.time_limit
        cached = limit if persistent else None
        limits.append(limit)
        now += limit
        return {'FINISHED'}

    w['bpy'].ops.render.render = render
    w['time'] = Box(time=lambda: now)
    w['others'] = lambda kept: 0
    w['machine'] = Box(reached=machine.reached, Said=lambda: Box(start=lambda: Box(
        stop=lambda: 'Fra:1 | Sample %d/2048\n' % (100 * limits[-1]))))
    for name in ('hear', 'heard'):
        exec(compile(source(name), 'pworker.py:' + name, 'exec'), w)
    for frame in range(1, 5):
        said = w['hear']()
        render()
        w['heard'](said)
        got = w['again'](sc, frame, None)
        assert got and got['try_s'] == got['time_limit_s'] == 1.0 and got['samples_reached'] == 100, got
        assert state['try_s'] == 4.0 and machine.reached(state['said']) == 400, state
        assert sc.cycles.time_limit == 1.0 and sc.render.use_persistent_data is keep
    assert limits == [1.0, 4.0] * 4 and now == 20.0, limits


timed_attempts(True)
timed_attempts(False)

# ---------------------------------------------------------------- 3. "reference"
w = worker(seconds='reference', busy_then=True)
first(w, 700, 5.2)
assert w['again'](w['sc'], 7, None) is None and w['renders'] == [] and w['STATE']['others'] == 1, 'with "reference" a frame keeps its seconds: no second render'
print('3. "reference": no second render; who else was on the card is noted')
print('PASS')
