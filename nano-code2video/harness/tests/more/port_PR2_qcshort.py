# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The quality act's one more render of suspect frames (checks/qcact.py again(), the task `qc_again`, its only task
with a GPU) when that render does not fit the memory of its GPU. No GPU here: the render is a stand-in, and what a
real card does is measured in jobs on GPU nodes.

On the reference a render task that failed, for whatever reason, is recorded as "not rendered again: the render
task failed (rc N)" and the scene goes on with the frames as they were. The quality act waits for its tasks by
qcact.wait_done(), not by lib.wait(), so the rule of lib.wait() and of the farm (a render that is short of GPU
memory with the card to itself: the scene STOPS AND WAITS) was not asked there. Now it is, behind the stamp of the
run: on a `local` run again() gives the record of the failed task to lib.short(), and _stage() lets
lib.MemoryShort through to the scheduler.

The scene of every row is the one of the reference's test qcact_scene.py (two shots of 60 frames on a farm; the
kit's own check, run for real, doubts frame 1015, a flash that nothing plans, and frame 2020, a black frame), read
by Scene.farm() with `qc_act: "act"`. The render task is handed out by the real queue code and played by this file
as a node plays it: the command line of the task sends Blender's output to out/again.log of the attempt, and the
record of its end is the worker's (node/agent.py publish(): its fields and failure.record(); on the worker of one
local machine also local_short() of the tree, which reads that log and writes the receipt `gpu_memory_short`).

c. The keys absent (this process: the cluster's site file, a run without a stamp). The render fails and its output
   says that the card ran out of memory. lib.short() is NOT asked (the calls are counted); the record of stage
   6b-qc is the reference's: left "rendering again frames [1015, 2020]: the render task failed (rc 1)", both
   findings "not rendered again: the render task failed (rc 1)", the frames as they were, the scene goes on.
d. The same in a child under the site file of a local machine, the run still without a stamp: the same record,
   lib.short() not asked. The key is the stamp of the run, not the site. (No worker of a local machine takes a
   task of such a run: this row holds the guard, it is not a road of a real run.)
b. A local run (a child; the run made by pool/mkrun.py itself): the render fails for another reason (a Python
   error in its log). The worker's record has what the card held and no receipt; the stage's record is the
   reference's, as in row c; nothing is put aside; the scene goes on.
a. The same local run, the stage made again: the render fails and its output says that the card ran out of
   memory. Scene.farm() ends with lib.MemoryShort. The sentence names GPU memory, the task, the card, its size,
   what was free and what other programs held, and the render's own words. Nothing is recorded as "the render task
   failed" or "not rendered again" (no record of the stage, no ledger, no file of the quality act says so); no
   frame of the farm is touched; the task's record and journal are put aside. The scene's marker, written as
   sched.main() writes it (gate.block), has the kind `MemoryShort`, the stage 6b-qc, the numbers and the task.
a2. The scene goes on (gate.resume): the stage is made again, the same task is handed out anew with its whole
   time, the card has room now: frame 1015 comes back as another picture and is exchanged, frame 2020 comes back
   the same, the second look is made, nothing is left.
s. The same as row a with another exit code: the render said that the card ran out of memory and was then ended
   by a signal (139, a shell's word for it). The receipt is written for every exit code but 0, and the scene
   waits in the same way: the rule does not go by the exit code 1.

t. The act's wait, by the clock of this test (the clock of checks/qcact.py is the test's: what its sleep() is
   asked to wait passes in a moment). Rows c and d, a run without a stamp, the render never comes back: the act
   gives up 20 min + 90 s after the hand-out (`qc_again_min`), with the reference's sentence "the render had not
   come back 20 min after it was handed out (qc_again_min)". The wait is the reference's, and its END is held to
   the second: not before 20 min + 90 s after the hand-out (a millisecond is left for the arithmetic of the
   clock) and under 2 s after, by the clock at the end of the last sleep the wait asked for. A wait that ends
   90 s early or late is seen.
e. A local run on a machine whose GPU needs 1.3 times the reference's time: lib.submit() gave the task 26 minutes
   (RUN/tasks/qc_again.json). The render comes back 24 min after the hand-out: the act is still waiting (the
   config's bound ended at 21.5 min), reads it, frame 1015 is exchanged, nothing is left.
f. The same, the render never comes back: the act gives up 26 min + 90 s after the hand-out and its sentence
   names the 26 minutes the task had on this machine. The END of this wait is held as in row t: not before the
   task's own 26 min + 90 s (the 90 s are the time for the record of a task that was ended at its last minute).
r1. A local run, a stated limit: the first attempt ran out of memory while it shared the card with under 20 s of
   its time left. The worker's own lines (local_alone -> requeue) report it lost, without a receipt. The scene goes
   on, and the stage's sentence carries the record's own words, which name `gpu_memory_short`.
r2. A local run, a stated limit: the attempt that ran alone after that was ended by its clock (rc 124). Its record
   says why it ran alone (`gpu_mem.alone_for`, written by local_short()); the scene goes on, and the stage's
   sentence says that GPU memory was short while it shared the GPU.

How the local run is made: by pool/mkrun.py itself (tests/more/_port_PR2.py, made_local) on the child's own run folder, before anything asks for
its stamp. The stamp is mkrun's where this tree's mkrun writes one, else siteconf.stamp() of the config mkrun wrote (stamp_by asserts which); no key is written into a config.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

os.environ['PILOT_NODE_NAME'] = 'nodeA-101'
for k in ('PILOT_NO_HOST', 'PILOT_FARM_ONLY', 'PILOT_FAKE', 'PILOT_TEST_GPUS', 'PILOT_MAXSESS', 'PILOT_RENDERS', 'PILOT_MAXPG', 'PILOT_PACK'):
    os.environ.pop(k, None)
tree = Path(sys.argv[1]).resolve()
MODE = (sys.argv[2:3] or ['cluster'])[0]            # cluster: this test (rows c, t); site: its first child (rows d, t); local: its second child (rows b, a, a2, s, e, f, r1, r2)
assert MODE in ('cluster', 'site', 'local'), MODE
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _port_PR2 as P  # noqa: E402
if MODE != 'cluster':
    P.local_site(tree, gpus=[0])
sys.path.insert(0, str(tree / 'tests' / 'core'))
from fixture import *  # noqa: E402,F401,F403  (a private run: lib.C.RUN, run, write, record, execute, root, ff)

import numpy as np  # noqa: E402
import c2vtree  # noqa: E402,F401
import evidence  # noqa: E402
import failure  # noqa: E402
import gate  # noqa: E402
import hold  # noqa: E402
import machine  # noqa: E402
import qcact  # noqa: E402
import qcheck  # noqa: E402
import siteconf  # noqa: E402

lib.pace = lambda *a, **k: None
NODE = os.environ['PILOT_NODE_NAME']
if MODE == 'local':                                 # the run of this child is a run of one local machine from its first moment, as pool/mkrun.py makes one
    machine.write(root, P.facts(1, factor=1.3))     # the pool's machine was measured (the local job does that before the worker starts): 1.3 times the reference's time for a sample
    MADE = P.made_local(tree, run, pinned=True)
    (root / 'runs.txt').write_text(str(run) + '\n')
    print('the run of this child is ' + MADE, flush=True)
    ag = P.agent(tree, root)
    assert ag['LOCAL'] and ag['GPUS'] == [0], 'the agent of a local site has the cards of machine.json: %s' % ag['GPUS']
assert siteconf.site().backend == ('slurm' if MODE == 'cluster' else 'local'), siteconf.site().backend
assert hold.local_run(run) is (MODE == 'local'), 'the first question for the stamp, as the scheduler asks it at its start'

said = []
note = lambda *a: said.append(' '.join(str(x) for x in a))     # noqa: E731
W, H, N = 384, 216, 60
rng = np.random.default_rng(7)
OOM = 'Fra:15 Mem:23900.00M | Sample 0/2048\nError: Out of memory in CUDA queue enqueue (integrator_shade_surface)\nBlender quit\n'
OTHER = 'Traceback (most recent call last):\nKeyError: the camera\nBlender quit\n'
USAGE = ((-20, 4000), (-10, 4100), (0, 4200), (10, 23900), (20, 24400), (30, 4100), (60, 30000))     # what `nvidia-smi` saw in use on the card (MiB), by the seconds from the render's start
HELD = dict(total_mb=24564, peak_mb=24400, free_mb=24564 - 4200)     # what the card held, by USAGE: the record of every GPU code task of a local worker
MEM = dict(HELD, alone_for='gpu_memory_short', card='TEST CARD 24GB', alone=True)       # ... of an attempt that ran alone and was short again
WHY = 'the render task failed (rc 1)'               # the reference's words for a render task that failed (checks/qcact.py again())


# ---------------------------------------------------------------- the scene of qcact_scene.py (the reference's test)
def field(seed, w=W + 400, h=H + 200):
    r = np.random.default_rng(seed)
    coarse = r.uniform(40, 170, (h // 40 + 2, w // 40 + 2, 3))
    img = np.kron(coarse, np.ones((40, 40, 1)))[:h, :w]
    for _ in range(3):
        img = (img + np.roll(img, 9, 0) + np.roll(img, -9, 0) + np.roll(img, 9, 1) + np.roll(img, -9, 1)) / 5.0
    for _ in range(60):
        x, y, a, b = r.integers(0, w - 30), r.integers(0, h - 30), r.integers(6, 30), r.integers(6, 30)
        img[y:y + b, x:x + a] += r.uniform(-45, 45, 3)
    return np.clip(img, 5, 250)


def take(seed, n, noise=1.5, speed=4):
    base, out = field(seed), []
    for t in range(n):
        f = base[60:60 + H, 100:100 + W].copy()
        f[150:162, 20 + speed * t:32 + speed * t] = (210, 190, 60)         # a small thing that crosses the picture
        f += rng.normal(0, noise, f.shape)
        out.append(np.clip(np.rint(f), 0, 255).astype(np.uint8))
    return out


def lift(img, box, by):
    y0, y1, x0, x1 = box
    img[y0:y1, x0:x1] = np.clip(img[y0:y1, x0:x1].astype(int) + by, 0, 255)


def write_frames(frames, pattern, first=1):
    Path(pattern).parent.mkdir(parents=True, exist_ok=True)
    for i, f in enumerate(frames):
        subprocess.run([ff, '-nostdin', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-i', 'pipe:0', '-frames:v', '1',
                        '-vf', 'scale=%d:%d' % (W, H), '-threads', '1', str(pattern) % (first + i)], input=f.tobytes(), check=True)


class Off:
    @staticmethod
    def on(*a):
        return False


def stage(name, fn):                                # as lib.stage keeps a stage: made once, then read; a stage that raises leaves no record (common/lib.py stage())
    p = run / 'stage' / (name + '.json')
    if p.exists():
        return lib.read_json(p)
    res = fn()
    write(p, res)
    return res


def hidden(folder):
    return sorted(n for n in os.listdir(folder) if n.startswith('.short.'))


def redo(*names):
    """What redo.py does with a stage that is made again: its record and the journal of its tasks are moved away."""
    (run / 'stage' / '6b-qc.json').unlink(missing_ok=True)
    k = len(list(root.glob('redo*')))
    for n in names:
        for src in (run / 'tasks' / (n + '.json'), run / 'q' / 'done' / (n + '.json'), run / 's' / n, run / 'q' / 'todo' / ('c_%s.json' % n), run / 'q' / 'todo' / ('g_%s.json' % n)):
            if src.exists():
                (root / ('redo%d' % k) / src.parent.name).mkdir(parents=True, exist_ok=True)
                src.rename(root / ('redo%d' % k) / src.parent.name / src.name)


# ---------------------------------------------------------------- the node that takes the render task
def taken(name, d):
    """A node took the task from the queue and began an attempt (agent.fresh_work): the folder of the attempt."""
    for pre in ('g_', 'c_'):
        (run / 'q/todo' / (pre + name + '.json')).unlink(missing_ok=True)
    w = Path(tempfile.mkdtemp(prefix='attempt-', dir=d))
    shutil.copytree(d / 'inputs', w, dirs_exist_ok=True, symlinks=True)
    (w / 'out').mkdir(exist_ok=True)
    return w


def failed(name, d, words, rc=1, alone=False):
    """The render ended with rc and these words in its output. The record of its end is the worker's for an attempt
    that failed (node/agent.py publish(): its fields and failure.record()); on the worker of one local machine
    local_short() of the tree adds what the card held and, when the task's own output says so, the receipt.
    alone: the attempt is the second one, with the card to itself (a render that is short while it shares the
    card is sent back once: local_alone(), port_PR2_slots row 6)."""
    t = lib.read_json(run / 'tasks' / (name + '.json'))
    assert t['kind'] == 'cmd' and t['ngpu'] == 1 and t['cmd'].endswith('> out/again.log 2>&1'), t
    w = taken(name, d)
    (w / 'out' / 'again.log').write_text(words)      # the command line of the task sends Blender's output here
    t0 = float(int(time.time()))
    rec = dict(name=name, question=t['question'], node=NODE, gpus=[0], rc=rc, start=t0, end=t0 + 25, kind=t['kind'], tries=1, attempt=int(alone),
               **failure.record(w, rc, t))
    if MODE == 'local':
        usage(t0)
        ag['local_short'](rec, dict(task=dict(t, excl=True, alone=True, attempt=1) if alone else dict(t), gpus=[0], start=t0, suffix='', work=w, run=run,
                                    file='g_%s.json@%s' % (name, NODE), proof=None))
    write(run / 'q/done' / (name + '.json'), rec)
    return rec


def usage(t0):
    """The node's own log of `nvidia-smi` around a render that began at t0 (USAGE)."""
    (root / 'usage').mkdir(exist_ok=True)
    (root / 'usage' / (NODE + '.csv')).write_text(''.join('%s.123, 0, 37 %%, %d MiB\n' % (time.strftime('%Y/%m/%d %H:%M:%S', time.localtime(t0 + s)), mb)
                                                          for s, mb in USAGE))


def lost_short(name, d):
    """The first attempt ran out of memory while it shared the card, and under 20 s of its time were left: the
    worker's own lines (node/agent.py local_alone() -> requeue()) do not send it back, they report it lost."""
    t = lib.read_json(run / 'tasks' / (name + '.json'))
    w = taken(name, d)
    (w / 'out' / 'again.log').write_text(OOM)
    t0 = float(int(time.time()))
    usage(t0)
    late = dict(t, deadline=time.time() + 5, hard=time.time() + 35)
    claim = run / 'q/run' / ('g_%s.json@%s' % (name, NODE))
    write(claim, late)
    key, r = (str(run), name), dict(task=late, gpus=[0], start=t0, first=t0, suffix='', work=w, run=run, file=claim.name, proof=None, tries=0, claim_stat=claim.stat())
    ag['running'][key] = r
    ag['on_gpu'][0].add(key)
    assert ag['local_alone'](key, r) is True and not claim.exists() and key not in ag['running']


def rendered(name, d):
    """The render ended well: the stand-in of qcact_scene.py (RENDER: the picture each frame comes back as)."""
    w = taken(name, d)
    spec = lib.read_json(w / 'spec.json')
    for g in spec['groups']:
        for f in g['frames']:
            fid = (g['index'] + 1) * 1000 + f
            dst = w / 'out' / 'frames' / ('%04d.png' % fid)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(RENDER[fid], dst)
            write(dst.with_suffix('.json'), dict(frame=fid, shot=g['sid'], f=f, sha256=evidence.digest(dst), size=spec['size'], blend_sha256=g['sha256'], qc_again=True))
    (d / 'work').unlink()
    (d / 'work').symlink_to(w.name)
    record(d)


class Clock:
    """The clock of checks/qcact.py in this test: time() is the real clock plus what sleep() was asked to wait, so
    the minutes of the act's wait pass in a moment. What a node does later (DUE: the moment by this clock, what it
    does then) is done when the clock has passed it. Every other name is the real module's."""
    def __init__(self):
        self.ahead, self.due, self.ended = 0.0, [], None

    def over(self, minutes):
        """The END of the act's wait for the one more render: the seconds from `minutes` + 90 s after the hand-out of
        the task to the end of the last sleep the wait asked for (qcact.wait_done() sleeps up to its limit and
        not past it, so that is the moment it gave up)."""
        return self.ended - qcact.born(run, qcact.AGAIN) - (60 * minutes + 90)

    def time(self):
        return time.time() + self.ahead

    def sleep(self, seconds):
        self.ahead += seconds
        self.ended = self.time()
        for row in [x for x in self.due if self.time() >= x[0]]:
            self.due.remove(row)
            row[1]()

    def __getattr__(self, k):
        return getattr(time, k)


CLOCK = qcact.time = Clock()
PLAY, RENDER = dict(render=OOM), {}                 # PLAY['render']: None: it renders at once; words: it fails with them in its output; ('alone', words, rc): the
#                                                     attempt that ran alone fails so; ('lost',): lost_short(); ('back', minutes or None): it renders and comes back then, or never


def consumer(name, files, cmd, **kw):
    """lib.code_task, and then the task is carried out at once: the kit for a check, the node above for the render."""
    d = lib.code_task(name, files, cmd, **kw)
    if (run / 'q' / 'done' / (name + '.json')).exists():
        return d
    how = PLAY['render']
    if name != qcact.AGAIN:
        execute(d)
    elif how is None:
        rendered(name, d)
    elif isinstance(how, str):
        failed(name, d, how)
    elif how[0] == 'alone':
        failed(name, d, how[1], rc=how[2], alone=True)
    elif how[0] == 'lost':
        lost_short(name, d)
    elif how[1] is not None:
        CLOCK.due.append((qcact.born(run, name) + 60 * how[1], lambda: rendered(name, d)))
    return d


asked = []                                          # every question of the quality act to lib.short()
_short = lib.short


def short(n, rec):
    asked.append(n)
    return _short(n, rec)


lib.short = short
farm = run / 'farm'
CFG = dict(judge_min=1, qc_act='act', qc_wait_min=3, qc_judge=0)
QC = qcact.Scene(dict(RUN=run, FARM=farm, HAND=run / 'hand', S=run / 's', CFG=CFG, RX=W, RY=H, code_task=consumer, stage=stage, log=note,
                      farm_evidence=lambda groups: evidence.farm(farm / 'out', groups, [W, H]), REVISE=Off, LANES=Off))
s1, s2 = take(5, N), take(6, N)
clean_15 = s1[14].copy()
lift(s1[14], (40, 80, 200, 260), 14)                  # S1 frame 15: one frame flashes in one place, nothing is planned there
for t in range(40, N):
    lift(s1[t], (100, 150, 60, 130), 9)               # S1 from frame 41: a level steps and stays: the lamp
lift(s2[27], (40, 80, 200, 260), 14)                  # S2 frame 28: a flash that is planned
s2[19][:] = 0                                         # S2 frame 20: a black frame
write_frames(s1, farm / 'out' / '%04d.png', 1001)
write_frames(s2, farm / 'out' / '%04d.png', 2001)
groups = []
for gi, sid in enumerate(('S1', 'S2')):
    blend = root / 'locks' / sid / ('scene_%s.blend' % sid.lower())
    blend.parent.mkdir(parents=True)
    blend.write_bytes(sid.encode() * 500)
    groups.append(dict(sid=sid, frames=N, blend=str(blend), sha256=evidence.digest(blend), version=sid + 'b'))
    for f in range(1, N + 1):
        p = farm / 'out' / ('%04d.png' % ((gi + 1) * 1000 + f))
        write(p.with_suffix('.json'), dict(frame=(gi + 1) * 1000 + f, shot=sid, f=f, sha256=evidence.digest(p), size=[W, H], blend_sha256=groups[-1]['sha256']))
write(farm / 'plan.json', dict(groups=groups))
evidence.farm(farm / 'out', groups, [W, H])
write(run / 'hand' / 'contracts.json', dict(fps=24, shots=[
    dict(id='S1', frames=N, title='the lamp room', intent='the keeper lights the lamp', events=[dict(frame=41, what='the lamp comes on')]),
    dict(id='S2', frames=N, title='the gallery', intent='the far light is seen from the gallery', events=[dict(frame=28, what='the beam of the far light passes', shows='flash')])]))
first_sha = {k: evidence.digest(farm / 'out' / ('%04d.png' % k)) for k in (1015, 2020)}
assert qcheck.begin(run, farm, run / 'hand' / 'contracts.json', CFG, task=consumer, log=note) == 'qc_scene'       # the kit's check of the farm's frames, run for real


def untouched():
    return all(evidence.digest(farm / 'out' / ('%04d.png' % k)) == v for k, v in first_sha.items()) and not (farm / 'qc-before').exists()


def as_reference(r):
    """The record of stage 6b-qc after a render task that failed, as the reference writes it; and the scene goes on."""
    assert r is not None and r['state'] == 'done' and r['passes'] == 1 and r['spent']['frames_again'] == 2, r
    a = r['again']
    assert a['asked'] == [1015, 2020] and a['frames'] == [] and a['exchanged'] == [], a
    assert [x for x in r['left'] if x['what'].startswith('rendering again')] == [dict(what='rendering again frames [1015, 2020]', why=WHY)], r['left']
    assert sorted((u['kind'], u['shot'], u.get('again')) for u in r['unexplained']) == [
        ('black_frame', 'S2', 'not rendered again: ' + WHY), ('flash', 'S1', 'not rendered again: ' + WHY)], r['unexplained']
    assert untouched(), 'the frames of the farm stay as they were'
    assert (run / 'q/done/qc_again.json').exists() and (run / 'tasks/qc_again.json').exists() and not hidden(run / 'q/done') and not hidden(run / 'tasks'), 'nothing is put aside'
    assert not (run / 'blocked.json').exists() and not (run / 'failed.flag').exists(), 'the scene goes on'


def again(how, first=False):
    """Stage 6b-qc made again (what redo.py does), from the farm's first renders, with the render task played `how`:
    (the record of the stage or None, what Scene.farm() raised or None, the seconds the act's clock went ahead)."""
    if not first:
        if (farm / 'qc-before').exists():
            for name in ('1015.png', '1015.json'):
                shutil.copyfile(farm / 'qc-before' / name, farm / 'out' / name)
            shutil.rmtree(farm / 'qc-before')
        redo('qc_again', 'qc_scene2')
        (run / 'findings.json').unlink(missing_ok=True)
        shutil.rmtree(run / 'qcact' / 'farm', ignore_errors=True)       # (what the row before wrote is taken away: every file read after this was written by this row)
    asked.clear()
    CLOCK.due.clear()
    CLOCK.ahead, CLOCK.ended, PLAY['render'], e = 0.0, None, how, None
    try:
        QC.farm()
    except lib.MemoryShort as exc:
        e = exc
    return lib.read_json(run / 'stage' / '6b-qc.json'), e, CLOCK.ahead


def left(r):
    return [x for x in r['left'] if x['what'].startswith('rendering again')]


def goes_on(r, why):
    """The render was not read: the stage's record says why, the frames are as they were, and the scene goes on."""
    assert left(r) == [dict(what='rendering again frames [1015, 2020]', why=why)], left(r)
    assert r['state'] == 'done' and r['passes'] == 1 and r['again']['exchanged'] == [] and untouched(), r
    assert not (run / 'blocked.json').exists() and not (run / 'failed.flag').exists() and not hidden(run / 'q/done') and not hidden(run / 'tasks')


if MODE != 'local':
    # ---- c (the keys absent) and d (a local site, a run without a stamp): as the reference
    row = 'c' if MODE == 'cluster' else 'd'
    r, e, went = again(OOM, first=True)
    assert e is None and asked == [], ('row %s: a run without a stamp: the quality act asked lib.short() for its failed render task (%s). The rule of a `local` run was '
                                       'reached with the keys absent' % (row, asked))
    done = lib.read_json(run / 'q/done/qc_again.json')
    assert done['rc'] == 1 and 'failure' not in done and 'gpu_mem' not in done and 'Out of memory' in next((run / 's/qc_again').glob('attempt-*/out/again.log')).read_text(), done
    as_reference(r)
    # ---- t. the act's wait is the reference's: a render that never comes back
    r, e, went = again(('back', None))
    assert left(r) == [dict(what='rendering again frames [1015, 2020]', why='the render had not come back 20 min after it was handed out (qc_again_min)')], \
        'row %s: a run without a stamp: the sentence of a render that did not come back is not the reference\'s: %s' % (row, left(r))
    assert 20 * 60 + 90 - 120 <= went <= 20 * 60 + 90 + 3, 'row %s: a run without a stamp: the act waited %.0f s, the reference waits 20 min + 90 s' % (row, went)
    over = CLOCK.over(20)
    assert -0.001 <= over < 2, ('row %s: a run without a stamp: the act\'s wait ended %.3f s from the end of the reference\'s wait, 20 min + 90 s after the hand-out '
                           '(under 0: it gave up early)' % (row, over))
    assert lib.read_json(run / 'tasks/qc_again.json')['minutes'] == 20 and asked == [] and e is None
    goes_on(r, 'the render had not come back 20 min after it was handed out (qc_again_min)')
    if MODE == 'site':
        print('d ok: under the site file of a local machine a run without a stamp is as the reference: "%s", lib.short() not asked; the wait and its sentence too' % WHY, flush=True)
        print('port_PR2_qcshort: row d ok (the child under the site file of a local machine)')
        sys.exit(0)
    print('c ok: the keys absent: a render task whose output says out of memory is "%s", the scene goes on, lib.short() is not asked' % WHY, flush=True)
    print('t ok: the keys absent: the act gives up %.0f s after the hand-out (20 min + 90 s), with the reference\'s sentence; its wait ended %.3f s after 20 min + 90 s'
          % (went, over), flush=True)
    P.child_of(__file__, tree, 'port_PR2_qcshort: row d ok (the child under the site file of a local machine)', mode='site')
    # ---- the rows of a local run in a child of this test: a process, a fixture and a run folder of its own (tests/more/_port_PR2.py, child_of)
    P.child_of(__file__, tree, 'port_PR2_qcshort: rows b, a, a2, s, e, f, r1, r2 ok (the child)')
    print('port_PR2_qcshort ok')
    sys.exit(0)

# ---- b. a local run: the render failed for another reason: as the reference
r, e, went = again(OTHER, first=True)
done = lib.read_json(run / 'q/done/qc_again.json')
assert e is None and done['rc'] == 1 and 'failure' not in done and done['gpu_mem'] == HELD, done
as_reference(r)
print('b ok: a local run: a render task that failed for another reason is "%s" and the scene goes on, as on the reference' % WHY, flush=True)

# ---- a. the same run, the stage made again: the render does not fit its GPU with the GPU to itself
r, e, went = again(('alone', OOM, 1))
assert e is not None or not [x for x in r['left'] if WHY in x['why']], \
    'a local run: the one more render did not fit its GPU, and it was recorded as a failed task and the scene went on with the frames as they were: %s' % r['left']
assert e is not None, 'a local run: the one more render did not fit its GPU, and the stage of the quality act kept that to itself: the scene went on: %s' % r['left']
assert r is None, 'the stage that stopped left a record'
text = str(e)
for words in ('GPU memory is short', 'task qc_again', 'TEST CARD 24GB, 24564 MiB', '20364 MiB were free on it when the render began', '4200 MiB were held by other programs',
              'Out of memory in CUDA queue enqueue', 'Nothing is rendered smaller, with fewer samples, with fewer frames or on the CPU', 'the scene waits'):
    assert words in text, (words, text)
assert e.gpu_mem == MEM and e.task == 'qc_again' and e.only and len(e.resume) == 2 and '--resume' in e.resume[0] and 'docs/SITE.md' in e.resume[1], (e.gpu_mem, e.resume)
assert asked == ['qc_again'], asked
assert not (run / 'q/done/qc_again.json').exists() and not (run / 'tasks/qc_again.json').exists() and 'qc_again' not in lib.C.SUB
assert len(hidden(run / 'q/done')) == 1 and len(hidden(run / 'tasks')) == 1, 'the record and the journal of the task are put aside: it is handed out anew when the scene goes on'
before = lib.read_json(run / 'tasks' / hidden(run / 'tasks')[0])
told = [str(p) for p in list((run / 'qcact').rglob('*.json')) + list((run / 'stage').glob('*.json')) + [run / 'findings.json']
        if p.is_file() and any(w in p.read_text(errors='replace') for w in ('the render task failed', 'not rendered again'))]
assert told == [] and untouched(), 'nothing says "the render task failed" or "not rendered again", and no frame of the farm is touched: %s' % told
assert gate.block(run, '6b-qc', e, list(e.resume), kind=type(e).__name__, gpu_mem=e.gpu_mem, task=e.task) == gate.EXIT       # as sched.main() does with lib.MemoryShort
mark = lib.read_json(run / 'blocked.json')
assert (mark['kind'], mark['gpu_mem'], mark['task'], mark['stage']) == ('MemoryShort', MEM, 'qc_again', '6b-qc') and mark['reason'] == ' '.join(text.split()), mark
assert 'GPU memory is short' in (gate.pool_of(run) / 'alarm.log').read_text()
print('a ok: a local run: the one more render that does not fit its GPU makes the scene wait, with the numbers; nothing is recorded as a failed render', flush=True)

# ---- a2. the scene goes on: the stage is made again, the task runs again with its whole time
assert gate.resume(run)['stage'] == '6b-qc'
hold._cache.clear()
write_frames([clean_15], root / 'render' / '%04d.png', 1015)          # the render gives S1 frame 15 without the fault ...
RENDER.update({1015: root / 'render' / '1015.png', 2020: farm / 'out' / '2020.png'})          # ... and S2 frame 20 as it was
PLAY['render'] = None
QC.farm()
r = lib.read_json(run / 'stage' / '6b-qc.json')
a = r['again']
assert a['exchanged'] == [1015] and [(x['frame'], x['state']) for x in a['frames']] == [(1015, 'exchanged'), (2020, 'the same picture came back')], a
assert r['state'] == 'done' and r['passes'] == 2 and r['left'] == [] and r['spent']['frames_again'] == 2, r
now = lib.read_json(run / 'tasks/qc_again.json')
assert now['born'] > before['born'] and now['minutes'] == before['minutes'] and now['question'] == before['question'] and 'attempt' not in now, (before, now)
assert asked == ['qc_again'] and len(hidden(run / 'q/done')) == 1 and len(hidden(run / 'tasks')) == 1
assert evidence.digest(farm / 'out' / '1015.png') == evidence.digest(root / 'render' / '1015.png') != first_sha[1015]
assert evidence.digest(farm / 'qc-before' / '1015.png') == first_sha[1015] and evidence.digest(farm / 'out' / '2020.png') == first_sha[2020]
print('a2 ok: the scene goes on: the same task is handed out anew with its whole time, frame 1015 is rendered again and exchanged', flush=True)
for folder in (run / 'q/done', run / 'tasks'):         # (the task that was put aside is not part of the rows below)
    for n in hidden(folder):
        (folder / n).unlink()

# ---- s. as row a with another exit code: the render said out of memory and was then ended by a signal (139)
r, e, went = again(('alone', OOM, 139))
assert e is not None and r is None, ('a local run: the one more render said that its GPU ran out of memory and ended with the exit code 139, not 1, and the scene '
                                     'went on with the frames as they were: %s (lib.short() asked for: %s)' % (r and left(r), asked))
assert asked == ['qc_again'] and 'GPU memory is short' in str(e) and e.task == 'qc_again' and e.gpu_mem == MEM, (asked, str(e)[:200], e.gpu_mem)
assert len(hidden(run / 'q/done')) == 1 and len(hidden(run / 'tasks')) == 1 and untouched() and not (run / 'q/done/qc_again.json').exists()
aside = lib.read_json(run / 'q/done' / hidden(run / 'q/done')[0])
assert aside['rc'] == 139 and aside['failure']['limit'] == machine.WORD and aside['gpu_mem'] == MEM, aside
print('s ok: a local run: a render that said out of memory and ended with the exit code 139 makes the scene wait as well: the rule does not go by the exit code 1', flush=True)
for folder in (run / 'q/done', run / 'tasks'):
    for n in hidden(folder):
        (folder / n).unlink()

# ---- e. the act waits for the task's own minutes: 20 x 1.3 = 26; the render comes back at 24 min
r, e, went = again(('back', 24))
own = lib.read_json(run / 'tasks/qc_again.json')['minutes']
assert abs(own - 26) < 1e-6 and lib.frame_stretch() == 1.3, own
assert e is None and left(r) == [], 'a local run: a render that was within its own minutes (%s; it came back at 24 min) was given up: %s' % (own, left(r))
a = r['again']
assert a['exchanged'] == [1015] and [(x['frame'], x['state']) for x in a['frames']] == [(1015, 'exchanged'), (2020, 'the same picture came back')] and r['left'] == [] and r['passes'] == 2, r
assert 24 * 60 - 120 <= went <= 24 * 60 + 3 and went > 20 * 60 + 90, 'the act read the render %.0f s after the hand-out' % went
print('e ok: a local run, factor 1.3: the task has %g minutes; the render came back %.0f s after the hand-out and was read: frame 1015 exchanged' % (own, went), flush=True)

# ---- f. the same, the render never comes back: the sentence names the task's own minutes
r, e, went = again(('back', None))
SAID = 'the render had not come back 26 min after it was handed out (the minutes of the task on this machine; qc_again_min is 20)'
assert e is None and left(r) == [dict(what='rendering again frames [1015, 2020]', why=SAID)], left(r)
assert 26 * 60 + 90 - 120 <= went <= 26 * 60 + 90 + 3, 'the act waited %.0f s; the task had 26 min, and 90 s more' % went
over = CLOCK.over(26)
assert -0.001 <= over < 2, ('a local run: the act\'s wait ended %.3f s from the task\'s own 26 min + 90 s after the hand-out (under 0: it gave up early; the 90 s are '
                       'the time for the record of a task that was ended at its last minute)' % over)
goes_on(r, SAID)
assert sorted(u.get('again') for u in r['unexplained']) == ['not rendered again: ' + SAID] * 2 and asked == [], r['unexplained']
print('f ok: a local run: a render that did not come back in its own 26 minutes + 90 s (%.0f s) is left, and the sentence names them; the wait ended %.3f s after 26 min + 90 s'
      % (went, over), flush=True)

# ---- r1. a stated limit: short of memory while it shared the card, too little time left to run alone: reported lost; the sentence names memory
r, e, went = again(('lost',))
done = lib.read_json(run / 'q/done/qc_again.json')
assert e is None and done['rc'] == -15 and done['lost'] and 'failure' not in done and 'gpu_memory_short' in done['error'] and 'too little time left' in done['error'], done
assert left(r) and left(r)[0]['why'] == 'the render task failed (rc -15): ' + done['error'] and 'ran out of memory' in left(r)[0]['why'], \
    'a local run: the worker reported the render lost because its GPU ran out of memory, and the stage\'s sentence does not say so: %s' % left(r)
goes_on(r, 'the render task failed (rc -15): ' + done['error'])
assert asked == ['qc_again']
print('r1 ok: a local run: "%s"; the scene goes on' % left(r)[0]['why'], flush=True)

# ---- r2. a stated limit: the attempt that ran alone was ended by its clock: the record says why it ran alone; the sentence names memory
r, e, went = again(('alone', 'Fra:15 Mem:9000.00M | Sample 512/2048\n', 124))
done = lib.read_json(run / 'q/done/qc_again.json')
assert done['rc'] == 124 and done['failure']['limit'] == 'clock', done
assert done['gpu_mem'] == dict(HELD, alone_for=machine.WORD), 'the record of an attempt that ran alone does not say that it ran alone because GPU memory was short: %s' % done['gpu_mem']
SAID = 'the render task failed (rc 124); it ran with the GPU to itself, in the time it had left, because GPU memory was short while it shared the GPU (gpu_memory_short)'
assert e is None and left(r) == [dict(what='rendering again frames [1015, 2020]', why=SAID)], left(r)
goes_on(r, SAID)
assert asked == ['qc_again']
print('r2 ok: a local run: "%s"; the scene goes on' % SAID, flush=True)
print('port_PR2_qcshort: rows b, a, a2, s, e, f, r1, r2 ok (the child)')
