# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The render worker on one local machine (node/pworker.py, the block "one local machine"): the record of a frame
says what the frame reached of the samples it asked for. With a real Blender on a CPU (the sandbox's copy of the
harness, whose kit falls back to the CPU; see tests/ck.sh): two small shots of 4 frames.

  S1  4 samples and no time limit: every frame reaches what it asked for
  S2  100,000 samples and a time limit of one second: every frame is ended by the limit, far below 100,000

A. The farm of a run without a stamp (a run of a cluster): the records of the frames have the fields they had
   and none of `samples_reached`, `time_limit_s`, `card`.
B. The farm of a run that was made on one local machine (RUN/stamp.json says `local`): each record also has
   `samples_reached` (the largest count of Blender's own status lines), `time_limit_s` (the limit of the scene),
   `card` (the devices Cycles rendered on), `try_s` (the seconds of its last render alone) and `others` (the
   other compute programs on its card; not known here). `samples` stays the whole number the scene asks for.
   S1: reached = asked. S2: reached < asked, and the render took at least its limit: that is how the scheduler
   knows that the limit ended the frame (sched.farm_samples). No frame is rendered twice: nothing says that
   the machine is not as it was measured. The worker's log still has Blender's status lines.
C. The same farm with `local.frame_seconds` "stretched" on a machine that is not as it was measured, twice: its
   facts say that the card was in use by another program while it was measured (RUN/machine.json); and, on a
   card measured free, `nvidia-smi` lists another compute program beside the worker's. Every frame of S2 is
   rendered ONCE more, with real renders. The record keeps the first render (`first_try`: what it reached in its
   limit of 1 s, the ground, the factor); the second had the limit times min(4, 1.1 x asked / reached), took that
   long and reached at least twice the samples: a render of its own, not the kept session's. The first render
   of the NEXT frame has the scene's limit of 1 s again. S1, whose frames reach their samples, is rendered once.
   What every render was given (its limit, its samples, a kept session or one of its own) is read from Blender at
   both ends of the render and compared exactly, with the pictures and their order; in B and D too. The seconds a
   render took by the wall clock are the machine's: they are printed, with no upper bound. One first render is
   held for 3.5 s by this test, and everything else must be as without that.
   For a frame rendered twice `others` is the reading after its FIRST render, and the record says so
   (`others_at: "first render"`); a frame rendered once has no such word. The worker does not ask who else is on
   the card when it holds no session there (after a second render): the stand-in notes every question.
D. With "reference": no frame is rendered twice; `others` is in every record.
E. The worker asks for the stamp of its run as the first thing of its work, not while its file is loaded (read
   from the text of node/pworker.py). The farm of a run whose stamp.json is no stamp (bytes that are no JSON, a
   field too many, a value that is no backend): the worker ends with the exit code 78 and ONE line, "stamp
   mismatch for RUN: ..." with the name of the file; no traceback; it took no frame, wrote no record and no
   picture, and the chunks wait as they were.
F. The word `--local` (the backend's half of the binding): the worker of one local machine gives it to every farm
   worker it starts. With the word, the farm of a run without a stamp and the farm of a run stamped by another
   backend are refused: the exit code 78 and ONE line with the run, the file, what it says and the way on; no
   frame is taken. The words are held case by case: no name there ("is not there"); a stamp that names another
   backend and mode, and a stamp that says `slurm` and `both` (both: says the backend "slurm"; for the second
   the keeper's answer is {} as for no file, and siteconf.there() tells them apart); a name that is no stamp
   (the keeper's own sentence, as in E). With the word, the farm of a local run is rendered as in B. Without
   the word nothing is refused (A: a cluster's worker never gives it).

`nvidia-smi` is a stand-in here (the renders are on a CPU). It lists the OTHER compute programs this test names,
and this worker's own program only while the worker holds a render session, as a real card was measured to do
(a Blender is on the driver's list after a render that keeps its session, and is not after a render
with a session of its own). A handler of Blender, given to the worker's Blender beside node/pworker.py, notes
after every render whether that render kept its session; the stand-in reads the note.

G. A frame whose render ran out of memory (the lines of main() after render_frame). A CPU has no memory to run
   out of in this way, so both signs of it are stand-ins: the shot is a scene without light, whose picture is
   black as the picture of such a render is, and a handler of Blender writes Cycles' own sentence ("Error: Out of
   memory in CUDA queue enqueue ...") to the standard output while the frame renders; `nvidia-smi` says a card
   of 24,564 MiB with 300 MiB free. The worker's lines are its own.
   1. A run without a stamp: as the reference, the frame is a rejected picture: FARM/bad says `black (mean ...)`
      with the frame and the worker and nothing else, the worker ends with 3 and its chunk is back in the queue.
   2. A local run: the reason is the memory, not the picture. FARM/bad says `gpu_memory_short` with the frame,
      the size of the card, what was free when the worker began, and the render's own words; the log has no
      "rejected"; the worker ends with 3, no frame is published, and its chunk is back in the queue.
   3. A local run whose render says nothing of memory: a black picture is a black picture (`black (mean ...)`).

What is not shown here: a card that really runs out of memory; that is tested on GPU nodes with a card made
short (the real-card rows mem300, mem800, farmmem).

How the local runs of this test are made: by pool/mkrun.py of the harness itself (tests/more/_port_PR2.py,
made_local), each in a new folder, under the site file of a local machine. That site file is in force for mkrun
alone: the farm workers of this test keep the site file the test began with, as before (node/pworker.py goes by
the stamp of its run, siteconf.made, and reads no backend from the site). The stamp of each run is mkrun's where
this tree's mkrun writes one, else siteconf.stamp() of the config mkrun wrote (which of the two is ASSERTED by the
helper, stamp_by: where this tree's mkrun.py names the stamp it writes, the test lays none); the test writes no
key into a config. The facts of the machine in a run (C, D) are written by the test: they are those rows' subject. The
stamps of E and of the four refused runs of F are hand-made ON PURPOSE and are the subject of their rows."""
import hashlib
import json
import os
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
harness = Path.home() / 'work' / 'harness'
assert (harness / 'node' / 'pworker.py').exists(), 'this test runs in the sandbox of tests/ck.sh'
assert (harness / 'node' / 'pworker.py').read_text() == (tree / 'node' / 'pworker.py').read_text() and (harness / 'node' / 'machine.py').read_text() == (tree / 'node' / 'machine.py').read_text()
sys.path.insert(0, str(tree))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import c2vtree  # noqa: E402,F401  (the modules in the group folders of the install are found from here on)
import farmprice as fp  # noqa: E402
import fq  # noqa: E402
import machine  # noqa: E402
import _port_PR2 as P  # noqa: E402

tmp = Path(tempfile.mkdtemp(prefix='port_PR2_worker-'))
LOCAL_SITE = P.local_site_file(tree, gpus=[0])      # the site file of a local machine: in force for pool/mkrun.py alone (made_local), not for this test's workers
MADE = []
N, RES, MANY = 4, [64, 36], 100000


def write(p, obj):
    Path(p).write_text(json.dumps(obj))


def read(p):
    return json.loads(Path(p).read_text())


def blender(*args, **env):
    p = subprocess.run(['blender', '-b', '--factory-startup', '-t', '4', '--python-exit-code', '1', *args], stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, timeout=800, env=dict(os.environ, **env))
    return p.returncode, p.stdout


(tmp / 'setup.py').write_text('''
import bpy, sys
out = sys.argv[sys.argv.index('--') + 1]
def shot(name, samples, limit, dark=False):
    bpy.ops.wm.read_factory_settings(use_empty=False)            # the cube, the camera and the lamp of a new file
    sc = bpy.context.scene
    if dark:                                                     # no lamp and no world: every picture is black
        for ob in list(bpy.data.objects):
            if ob.type == 'LIGHT':
                bpy.data.objects.remove(ob)
        sc.world = None
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.time_limit = limit
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.use_denoising = False
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = %d, %d, 100
    sc.frame_start, sc.frame_end = 1, %d
    bpy.ops.wm.save_as_mainfile(filepath=out + '/' + name)
shot('scene_s1.blend', 4, 0)
shot('scene_s2.blend', %d, 1.0)
shot('scene_dark.blend', 4, 0, True)
''' % (RES[0], RES[1], N, MANY))
rc, out = blender('-P', str(tmp / 'setup.py'), '--', str(tmp))
assert rc == 0, out[-3000:]


def farm_of(name, sids=('S1', 'S2'), local=False):
    """A farm with the two shots (or the shots named), one chunk each, as the scheduler opens one. local: its run
    is a run of one local machine, made by pool/mkrun.py of the harness itself (its sched.json, its pin, its stamp).
    Else the run has no stamp and is pinned here, as it was."""
    run = tmp / name
    farm = run / 'farm'
    for d in ('todo', 'claimed', 'done', 'dups', 'workers', 'slots', 'out', 'records', 'bad', 'logs', 'late'):
        (farm / d).mkdir(parents=True)
    groups = []
    for gi, sid in enumerate(sids):
        blend = tmp / ('scene_%s.blend' % sid.lower())
        groups.append(dict(sid=sid, blend=str(blend), expect_s=(2.0, 5.0)[gi], frames=N, length=N, pick=None, version=sid + 'a',
                           sha256=hashlib.sha256(blend.read_bytes()).hexdigest()))
        write(farm / 'todo' / fq.chunk_name(gi, gi, (8, 20)[gi]), dict(frames=[(gi + 1) * 1000 + f for f in range(1, N + 1)], group=[gi, sid]))
    write(farm / 'plan.json', dict(groups=groups, created=time.time(), chunks=len(sids), lost=[]))
    book = fp.Book(farm, groups, [(2.0, 'measured'), (5.0, 'measured')][:len(sids)], [(0, 1, N), (1, 1, N)][:len(sids)])
    write(farm / 'price.json', book.look())
    write(farm / 'open', time.time())
    write(run / 'config.json', dict(res=RES, frames=N))
    if local:
        MADE.append(P.made_local(harness, run, site=LOCAL_SITE))
        return farm
    write(run / 'sched.json', dict(script='sched.py'))
    pin = subprocess.run([sys.executable, '-B', '-c', 'import sys, json\nfrom pathlib import Path\nsys.path.insert(0, sys.argv[1])\nimport c2vtree, release\n'
                          'release.pin(Path(sys.argv[2]), json.loads(Path(sys.argv[2], "config.json").read_text()), "sched.py")',
                          str(harness), str(run)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    assert pin.returncode == 0, pin.stdout[-2000:]
    return farm


# `nvidia-smi` as the worker finds it here: a stand-in, so what the worker reads of its card is what this test wrote
# and not the node's. Asked for the compute programs it lists the OTHER programs APPS names (one row each) and, as a
# real card does, this worker's own program only while the worker holds a render session: HELD says
# whether its last render kept its session (HOOK, a handler of Blender, writes it after every render; before the
# first render the worker holds none). No file APPS: no answer, so who else is on the card is not known. Every
# question is noted in ASKED with what HELD said then. It answers nothing else.
APPS, HELD, ASKED = tmp / 'apps.txt', tmp / 'held.txt', tmp / 'asked.txt'
ROW = 'GPU-00000000-1111-2222-3333-000000000000, %d, 500'
(tmp / 'bin').mkdir()
(tmp / 'bin' / 'nvidia-smi').write_text('#!/bin/sh\ncase "$*" in *query-compute-apps*)\n  cat %s >> %s\n  [ -f %s ] || exit 0\n  cat %s\n'
                                        '  [ "$(cat %s)" = 1 ] && echo "%s"\n  exit 0;; esac\n' % (HELD, ASKED, APPS, APPS, HELD, ROW % 4999))
(tmp / 'bin' / 'nvidia-smi').chmod(0o755)
# What Blender is given for a render is read from Blender itself, at both ends of every render it makes: a line of EDGES for each end, in the order they come.
# PORT_PR2_HOLD names the picture whose first render HOOK holds for HOLD seconds: the pause of a busy machine, where this test wants it.
EDGES, HOLD = tmp / 'edges.jsonl', 3.5
HOOK = tmp / 'hook.py'
HOOK.write_text('''
import bpy, json, os, time
from bpy.app.handlers import persistent


def edge(at, scene):
    row = [at, os.path.basename(scene.render.filepath), scene.frame_current, scene.cycles.time_limit, scene.cycles.samples, scene.render.use_persistent_data]
    with open(%r, 'a') as out:
        out.write(json.dumps([time.time(), row]) + '\\n')
    return row[1]


@persistent
def begun(scene, *more):
    if edge('pre', scene) == os.environ.get('PORT_PR2_HOLD'):
        del os.environ['PORT_PR2_HOLD']                          # the second render of that frame is not held
        time.sleep(%r)


@persistent
def noted(scene, *more):
    edge('post', scene)
    open(%r, 'w').write('1\\n' if scene.render.use_persistent_data else '0\\n')


bpy.app.handlers.render_pre.append(begun)
bpy.app.handlers.render_post.append(noted)
''' % (str(EDGES), HOLD, str(HELD)))


def on_card(n):
    """From now on `nvidia-smi` lists n OTHER compute programs on the card beside the worker's own (None: no answer)."""
    if n is None:
        APPS.unlink(missing_ok=True)
    else:
        APPS.write_text(''.join(ROW % (4000 + i) + '\n' for i in range(n)))


on_card(None)


def asked():
    """What HELD said at every question the worker put to `nvidia-smi` since the last call of this."""
    got = ASKED.read_text().split() if ASKED.exists() else []
    ASKED.unlink(missing_ok=True)
    return got


def work(farm, word=(), **env):
    EDGES.unlink(missing_ok=True)
    env.setdefault('PATH', '%s:%s' % (tmp / 'bin', os.environ['PATH']))
    (farm / 'workers/w1.hb').touch()
    HELD.write_text('0\n')
    asked()
    rc, out = blender('-P', str(HOOK), '-P', str(harness / 'node' / 'pworker.py'), '--', '--farm', str(farm), '--wid', 'w1', '--deadline', str(time.time() + 780), '--idle', '4',
                      *word, **env)
    (farm.parent / 'worker.log').write_text(out)
    assert rc == 0 and 'nothing to do' in out, out[-4000:]
    assert os.listdir(farm / 'bad') == [] and sorted(os.listdir(farm / 'todo')) == [], out[-3000:]
    rows = [json.loads(x) for x in (farm / 'records/w1.jsonl').read_text().splitlines()]          # the worker's own records, as the scheduler reads them
    rows = [x for x in rows if x.get('kind') == 'frame' and x.get('published')]
    assert sorted(x['frame'] for x in rows) == [(gi + 1) * 1000 + f for gi in (0, 1) for f in range(1, N + 1)], rows
    return {sid: [x for x in rows if x['shot'] == sid] for sid in ('S1', 'S2')}, out


def given(recs):
    """The renders Blender made in the last work(), each from both its ends (EDGES), are exactly those the records tell of, in the order the frames were begun.
    The first render of a frame has the scene's own limit, whatever the frame before it was given, and keeps its session (`farm_persistent` is not set here).
    A second one has the longer limit and a session of its own, for a kept session goes on with the limit it was made with. How long a render took is not
    asked: a wrong limit is refused of a render that took no time, and a pause of the process changes nothing here."""
    want = []
    rows = [json.loads(x) for x in EDGES.read_text().splitlines()]
    for r in sorted(recs['S1'] + recs['S2'], key=lambda x: x['begin']):
        limit, asks = dict(S1=(0.0, 4), S2=(1.0, MANY))[r['shot']]
        tries = [(limit, True)]
        if 'first_try' in r:
            # The actual first render is contained in its receipt, which must
            # end before the retry starts. This also catches a stale try_s.
            pre, post, retry = (rows[len(want) + i][0] for i in range(3))
            assert post - pre <= r['first_try']['try_s'] <= retry - r['begin'], r
            longer = limit * min(4.0, 1.1 * asks / r['first_try']['samples_reached'])
            tries.append((struct.unpack('f', struct.pack('f', longer))[0], False))        # Blender holds it in single precision
        want += [[at, '%04d.w1.png' % r['frame'], r['frame'] % 1000, seconds, asks, kept] for seconds, kept in tries for at in ('pre', 'post')]
    got = [row for _, row in rows]
    assert got == want, 'Blender was given\n%s\nbut the records tell of\n%s' % ('\n'.join(map(str, got)), '\n'.join(map(str, want)))


NEW = ('samples_reached', 'time_limit_s', 'card', 'try_s', 'others')

# ---- A. the farm of a run without a stamp
recs, out = work(farm_of('cluster'))
for sid, want in (('S1', 4), ('S2', MANY)):
    for r in recs[sid]:
        assert r['samples'] == want and r['shot'] == sid and r['render_s'] > 0 and not [k for k in NEW if k in r], r
fields = set(recs['S1'][0])
print('A ok: in a run without a stamp the record of a frame has the fields it had: %s' % sorted(fields), flush=True)

# ---- B. the farm of a run that was made on one local machine
farm = farm_of('local', local=True)
print('B: the run of this farm, and of every local farm below, is ' + MADE[0], flush=True)
recs, out = work(farm)
for r in recs['S1']:
    assert set(r) == fields | set(NEW), sorted(set(r) ^ fields)
    assert (r['samples'], r['samples_reached'], r['time_limit_s']) == (4, 4, 0.0) and 'CPU' in r['card'], r
    assert 0 < r['try_s'] <= r['render_s'] and r['others'] is None, r
for r in recs['S2']:
    assert set(r) == fields | set(NEW), 'a frame its limit ended is not rendered twice when nothing says the machine is not as it was measured: %s' % sorted(set(r) ^ fields)
    assert r['samples'] == MANY and type(r['samples']) is int and 0 < r['samples_reached'] < MANY and r['time_limit_s'] == 1.0, r
    assert r['render_s'] >= r['try_s'] >= r['time_limit_s'], 'a frame that its time limit ended took at least the limit: %s' % r
assert 'Sample ' in out and 'Fra:' in out and 'rendered once more' not in out, 'the worker\'s log lost Blender\'s status lines'
given(recs)
print('B ok: S1 reached %s of 4 samples; S2 reached %s of %d in a limit of 1 s; no frame was rendered twice' % (
    [r['samples_reached'] for r in recs['S1']], [r['samples_reached'] for r in recs['S2']], MANY), flush=True)

# ---- C. the card was not as it was measured: "stretched" renders once more
def twice(name, free, programs, ground, others, hold=''):
    farm = farm_of(name, local=True)
    machine.write(farm.parent, P.facts(1, factor=1.0, mode='stretched', free=free))       # the facts of the machine are the row's subject: written by the test
    on_card(programs)
    recs, out = work(farm, PORT_PR2_HOLD=hold)
    given(recs)                                 # the limit of every render, exactly; the seconds it took are the machine's and are printed below
    for r in recs['S1']:
        assert set(r) == fields | set(NEW) and (r['samples'], r['samples_reached'], r['others']) == (4, 4, others), 'a frame that reached its samples is rendered once: %s' % r
    assert not [r for r in recs['S1'] if 'others_at' in r], 'a frame rendered once has no word on which render its reading is of'
    for r in recs['S2']:
        assert r['others'] == others, 'the record of a frame rendered twice holds the reading after its first render (%r), not a count taken when the worker ' \
                                      'is not on the list: %r' % (others, r['others'])
        assert set(r) == fields | set(NEW) | {'first_try', 'others_at'}, sorted(set(r) ^ fields)
        assert r['others_at'] == 'first render', 'the record of a frame rendered twice says which render `others` was read after: %s' % r
        first = r['first_try']
        by = min(4.0, 1.1 * MANY / first['samples_reached'])
        assert set(first) == {'samples_reached', 'time_limit_s', 'try_s', 'others', 'ground', 'by', 'most'}, first
        assert first['time_limit_s'] == 1.0 and 0 < first['samples_reached'] < MANY and 1.0 <= first['try_s'], 'the first render of every frame has the scene\'s own limit: %s' % first
        assert first['ground'] == ground and first['others'] == others and first['most'] == 4.0 and abs(first['by'] - by) < 1e-9, first
        assert abs(r['time_limit_s'] - by) < 1e-9 and r['try_s'] >= r['time_limit_s'] and r['render_s'] >= first['try_s'] + r['try_s'], \
            'the second render had the longer limit and took it; the frame cost both renders: %s' % r
        assert 2 * first['samples_reached'] <= r['samples_reached'] < MANY, 'the second render is a render of its own with the longer limit: %s then %s samples' % (
            first['samples_reached'], r['samples_reached'])
    assert out.count('rendered once more with a limit of') == N, out[-3000:]
    said = asked()
    assert len(said) == 2 * N and set(said) == {'1'}, 'the worker asks who else is on its card once a frame, after the render that keeps its session, ' \
                                                      'and never when it holds none: %s' % said
    for r in recs['S2']:
        if r['first_try']['try_s'] >= 3.0:
            print('First attempt crossed the old 3 s wall threshold', r['frame'], r['first_try'], flush=True)
    print('C observed (%s; first render held for %s s: %s), observed wall seconds: first renders %s, second renders %s' % (
        name, HOLD, hold or 'none', [round(r['first_try']['try_s'], 2) for r in recs['S2']], [round(r['try_s'], 2) for r in recs['S2']]), flush=True)
    return recs, out


# first the case of the two real rows that failed: another render is on the card at every frame
recs, out = twice('beside', True, 1, ['program'], 1)
assert '1 other compute program is on it now' in out, out[-3000:]
print('C ok: on a card measured free, with another compute program on it at the frame, every frame of S2 was rendered once more: first %s, then %s samples; `others` of a frame '
      'rendered twice is the reading after its first render (1) and says so; the worker did not ask when it held no session' % (
          [r['first_try']['samples_reached'] for r in recs['S2']], [r['samples_reached'] for r in recs['S2']]), flush=True)
recs, out = twice('twice', False, None, ['measure'], None, hold='2002.w1.png')
assert [r['first_try']['try_s'] >= HOLD for r in recs['S2'] if r['frame'] == 2002] == [True], \
    'the first render of frame 2002 was held for %s s and its record does not have them' % HOLD
assert 'it was in use by another program while it was measured' in out, out[-3000:]
print('C ok: on a card that was not free at the measure every frame of S2 was rendered once more: first %s, then %s samples, in %s s after %s s' % (
    [r['first_try']['samples_reached'] for r in recs['S2']], [r['samples_reached'] for r in recs['S2']],
    [round(r['try_s'], 1) for r in recs['S2']], [round(r['first_try']['try_s'], 1) for r in recs['S2']]), flush=True)

# ---- D. the same with "reference": a frame keeps its seconds
farm = farm_of('kept', local=True)
machine.write(farm.parent, P.facts(1, factor=1.0, mode='reference', free=False))
on_card(1)
recs, out = work(farm)
given(recs)
for r in recs['S1'] + recs['S2']:
    assert set(r) == fields | set(NEW) and r['others'] == 1, sorted(set(r) ^ fields)
assert set(asked()) == {'1'}
assert all(r['time_limit_s'] == 1.0 and r['samples_reached'] < MANY for r in recs['S2']) and 'rendered once more' not in out
print('D ok: with "reference" no frame is rendered twice; who else was on the card is in every record', flush=True)

# ---- E. a stamp.json that is no stamp: the worker does not start
import ast  # noqa: E402
top = ast.parse((tree / 'node' / 'pworker.py').read_text())


def outside(node):
    """The calls a statement makes when the file is loaded: not the ones inside a function or a class it defines."""
    for sub in ast.iter_child_nodes(node):
        if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        if isinstance(sub, ast.Call):
            yield sub
        yield from outside(sub)


at_load = [(c.lineno, ast.unparse(c.func)) for st in top.body if not isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
           for c in outside(st) if ast.unparse(c.func) in ('siteconf.made', 'hold.local_run', 'local_start')]
assert not at_load, 'node/pworker.py asks for the stamp of its run while it is loaded, before its work begins: %s' % at_load
main = next(st for st in top.body if isinstance(st, ast.FunctionDef) and st.name == 'main')
calls = [c.lineno for c in ast.walk(top) if isinstance(c, ast.Call) and ast.unparse(c.func) == 'local_start']
first, then = main.body[0], main.body[1]
assert len(calls) == 1 and isinstance(first, ast.Assign) and ast.unparse(first.value) == 'local_start()' and isinstance(then, ast.If) \
    and ast.unparse(then.test) == ast.unparse(first.targets[0]) and isinstance(then.body[-1], ast.Return) and ast.unparse(then.body[-1].value) == '78', \
    'main() asks first, once, and a line it gets ends the worker with 78 (calls of local_start at lines %s)' % calls
BAD = dict(bytes=b'\x00\xff this is no JSON', more=json.dumps(dict(backend='local', models='both', more=1)).encode(),
           value=json.dumps(dict(backend='cloud', models='both')).encode())
for name, bad in BAD.items():
    farm = farm_of('nostamp-' + name)
    (farm.parent / 'stamp.json').write_bytes(bad)
    todo = sorted(os.listdir(farm / 'todo'))
    (farm / 'workers/w1.hb').touch()
    rc, out = blender('-P', str(HOOK), '-P', str(harness / 'node' / 'pworker.py'), '--', '--farm', str(farm), '--wid', 'w1', '--deadline', str(time.time() + 780),
                      '--idle', '4', PATH='%s:%s' % (tmp / 'bin', os.environ['PATH']))
    assert rc == 78, 'the worker of a run whose stamp is no stamp (%s) ends with 78: rc %s\n%s' % (name, rc, out[-3000:])
    said = [x for x in out.split('\n') if 'stamp' in x]
    assert 'Traceback' not in out and len(said) == 1, 'ONE line, no traceback (%s): %s' % (name, out[-3000:])
    assert said[0].startswith('stamp mismatch for %s: ' % farm.parent) and str(farm.parent / 'stamp.json') in said[0], said[0]
    assert out.rstrip().split('\n')[-1].endswith('FARM w1 exit 78 frames 0'), out[-600:]
    assert sorted(os.listdir(farm / 'todo')) == todo and not os.listdir(farm / 'claimed') and not os.listdir(farm / 'out') and not os.listdir(farm / 'bad') \
        and not os.listdir(farm / 'done') and (farm / 'records/w1.jsonl').read_text() == '', 'the worker took or wrote something: %s' % out[-2000:]
print('E ok: nothing asks for the stamp while node/pworker.py is loaded; %d files that are no stamp (hand-made on purpose: bytes that are no JSON, a key more, '
      'a backend no site has; they are the row\'s subject): one line and 78, no traceback, no frame taken' % len(BAD), flush=True)

# ---- F. the word --local
for name, stamp, words in (('word-nostamp', None, 'is not there'), ('word-other', dict(backend='slurm', models='codex'), 'says the backend "slurm"'),
                           ('word-both', dict(backend='slurm', models='both'), 'says the backend "slurm"'), ('word-junk', b'\x00\xff this is no JSON', None)):
    farm = farm_of(name)
    if isinstance(stamp, bytes):
        (farm.parent / 'stamp.json').write_bytes(stamp)
    elif stamp:
        write(farm.parent / 'stamp.json', stamp)
    todo = sorted(os.listdir(farm / 'todo'))
    (farm / 'workers/w1.hb').touch()
    rc, out = blender('-P', str(HOOK), '-P', str(harness / 'node' / 'pworker.py'), '--', '--farm', str(farm), '--wid', 'w1', '--deadline', str(time.time() + 780),
                      '--idle', '4', '--local', PATH='%s:%s' % (tmp / 'bin', os.environ['PATH']))
    assert rc == 78, 'a farm worker with the word --local on a run whose stamp does not say local (%s) ends with 78: rc %s\n%s' % (name, rc, out[-3000:])
    said = [x for x in out.split('\n') if 'stamp mismatch' in x]
    assert 'Traceback' not in out and len(said) == 1, 'ONE line, no traceback (%s): %s' % (name, out[-3000:])
    if words is None:                               # a name that is no stamp: the keeper's own sentence, with or without the word
        assert said[0].startswith('stamp mismatch for %s: ' % farm.parent) and str(farm.parent / 'stamp.json') in said[0] and 'is not the stamp of a run' in said[0], said[0]
    else:
        assert said[0].startswith('stamp mismatch for %s: %s %s, and the worker of one local machine started this farm worker: no frame is rendered. To go on: put the file back'
                                  % (farm.parent, farm.parent / 'stamp.json', words)), said[0]
    assert out.rstrip().split('\n')[-1].endswith('FARM w1 exit 78 frames 0'), out[-600:]
    assert sorted(os.listdir(farm / 'todo')) == todo and not os.listdir(farm / 'claimed') and not os.listdir(farm / 'out') and not os.listdir(farm / 'bad') \
        and not os.listdir(farm / 'done') and (farm / 'records/w1.jsonl').read_text() == '', 'the worker took or wrote something: %s' % out[-2000:]
farm = farm_of('word-local', local=True)
on_card(None)
recs, out = work(farm, word=('--local',))
assert all(set(r) == fields | set(NEW) for r in recs['S1'] + recs['S2']) and 'stamp mismatch' not in out, 'with the word, the farm of a local run is rendered as without it'
print('F ok: with the word --local a run without a stamp, a run of another backend (also one stamped slurm and both) and a run whose stamp.json is no stamp (the '
      'stamps of these four hand-made on purpose: they are what the word must refuse; the farm that is rendered is of a run made by pool/mkrun.py) are refused in one '
      'line with 78 and no frame taken, each with its own words; a local run is rendered', flush=True)

# ---- G. a frame whose render ran out of memory
OOM = 'Error: Out of memory in CUDA queue enqueue (integrator_shade_surface)'
SAYS = tmp / 'says.py'
SAYS.write_text('''
import bpy
from bpy.app.handlers import persistent


@persistent
def says(scene, *more):
    print(%r, flush=True)


bpy.app.handlers.render_post.append(says)
''' % OOM)
(tmp / 'bin2').mkdir()
(tmp / 'bin2' / 'nvidia-smi').write_text('#!/bin/sh\ncase "$*" in *memory.total*) echo "GPU-00000000-1111-2222-3333-000000000000, 24564, 24264";; esac\nexit 0\n')
(tmp / 'bin2' / 'nvidia-smi').chmod(0o755)


def dark(name, local, says=True):
    """The farm of one shot without light, worked by one worker: (exit code, output, the files of FARM/bad, the farm).
    local: its run is a run of one local machine (made by pool/mkrun.py, farm_of); else it has no stamp."""
    farm = farm_of(name, sids=('DARK',), local=local)
    todo = sorted(os.listdir(farm / 'todo'))
    (farm / 'workers/w1.hb').touch()
    HELD.write_text('0\n')
    hooks = ['-P', str(HOOK)] + (['-P', str(SAYS)] if says else [])
    rc, out = blender(*hooks, '-P', str(harness / 'node' / 'pworker.py'), '--', '--farm', str(farm), '--wid', 'w1', '--deadline', str(time.time() + 780),
                      '--idle', '4', PATH='%s:%s' % (tmp / 'bin2', os.environ['PATH']))
    bad = [read(farm / 'bad' / n) for n in sorted(os.listdir(farm / 'bad'))]
    assert rc == 3 and out.rstrip().split('\n')[-1].endswith('FARM w1 exit 3 frames 0'), 'the worker of %s ends with 3 after its first frame: rc %s\n%s' % (name, rc, out[-3000:])
    assert len(bad) == 1 and bad[0]['frame'] == 1001 and bad[0]['wid'] == 'w1', bad
    assert sorted(os.listdir(farm / 'todo')) == todo and not os.listdir(farm / 'claimed') and not os.listdir(farm / 'out') and not os.listdir(farm / 'done'), \
        'the chunk of %s is not back in the queue as it was, or a frame was published: %s' % (name, out[-2000:])
    return out, bad[0]


out, bad = dark('dark-cluster', False)
assert set(bad) == {'frame', 'reason', 'wid'} and bad['reason'].startswith('black (mean '), 'a run without a stamp: a black frame is a rejected picture, as the reference: %s' % bad
assert 'frame 1001 rejected: black' in out and 'ran out of memory' not in out and OOM in out, out[-2000:]
out, bad = dark('dark-local', True)
assert bad['reason'] == machine.WORD == 'gpu_memory_short', \
    'a local run: the render said that the card ran out of memory, and the worker gave the picture as the reason: %s' % bad
assert set(bad) == {'frame', 'reason', 'wid', 'gpu_mem', 'said'} and bad['said'] == OOM, bad
mem = bad['gpu_mem']
assert (mem['total_mb'], mem['peak_mb'], mem['free_mb']) == (24564, 24264, 300) and 'card' in mem, mem
assert 'the GPU ran out of memory: ' + OOM in out and 'rejected' not in out, out[-2000:]
out, bad = dark('dark-quiet', True, says=False)
assert set(bad) == {'frame', 'reason', 'wid'} and bad['reason'].startswith('black (mean ') and 'frame 1001 rejected: black' in out and 'ran out of memory' not in out, \
    'a local run whose render said nothing of memory: a black picture is a black picture: %s' % bad
print('G ok: a black frame whose render said "out of memory": a rejected picture in a run without a stamp (the reference); in a local run the reason is `gpu_memory_short` '
      'with the card\'s size (%d MiB), what was free (%d MiB) and the render\'s words, the worker ends with 3 and the chunk is back; without those words a black picture stays one'
      % (mem['total_mb'], mem['free_mb']), flush=True)
print('port_PR2_worker ok')
