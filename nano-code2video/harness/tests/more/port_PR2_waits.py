# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Rule W at the five waits of the scheduler that cover more than one task or are counted apart from a task's own
clock: on one local machine such a wait stands still while a task of the run waits in the queue, and it is the
reference's wait everywhere else. The lines:

  qcact   checks/qcact.py wait_done()            the wait for a quality act with a limit of its own (`until`)
  closure checks/closure.py Closure.finish_step() the judges of a look at a finish (`closure_wait_min`)
  flow    common/flow.py Repairs.look()           the early look at a repair (`closure_wait_min`)
  pilots  checks/pilots.py close_look()           the close look before a fix stage (`pilot_close_wait_min`)
  gfx     lanework/lanerun.py Lanes._printed()    the director's answers before the graphics are printed (`gfx_wait_min`)

Each wait is run where it stands, on a wait whose limit is over (the config's 10 minutes, asked 11 minutes ago;
for gfx a wait of 0.6 s that the test sits out). The functions and methods are the tree's own; what a wait looks
at is put there by the test (a state file with judges that are still out, a task without a record), and the
steps around it that would ask judges or render are stand-ins that only say how they were called. No GPU, no
session.

A. A run without a stamp, on a site whose backend is `local` (every run of a cluster is such a run): each of the
   five is over at its limit, as the reference: qcact gives up, the closure records the look with its judges
   open, the flow settles nothing early (''), the close look takes its last step (`final`) and does not pause,
   gfx waits once and goes on.
B. A run of the backend `local`.
   0. Nothing waited in the queue: each of the five is over at its limit, exactly as in A. (The wait is not
      longer because the run is local; it is longer by what stood still.)
   1. A task of the run has waited in the queue since before the wait began, and waits still: each of the five
      goes on waiting. qcact waits for its task and takes the record when it comes; the closure records nothing
      and its state is as it was; the flow answers None; the close look takes a step that is not final and
      pauses; gfx looks again for its answers until they are there.
   2. hold.still() for that wait is the whole time since it began, and lib.stood() of the task is its own time
      in the queue: the numbers the five lines add.
The count's own check: every stand-in that says how it was called was called in A (the parent), in B0 and in B1
(the child; each process counts its own calls).

How the local run of this test is made: part B is a CHILD of this test (`python3 THIS TREE local`;
tests/more/_port_PR2.py, child_of): a process, a fixture and a run folder of its own. There pool/mkrun.py itself
makes the run (made_local), under the site file of a local machine, before anything asks for its stamp, and the
run is registered in POOL/runs.txt after it is made (`mkrun.py --hold`: the one who made the run appends it).
Part A is the parent: the fixture's folder as a run without a stamp, registered. (Until this commit part B made
the SAME folder local and the name was taken out of runs.txt for mkrun.py: a road no real run takes on a tree
whose mkrun.py makes no run under a name its pool has had.) The stamp is mkrun's where this tree's mkrun
writes one, else siteconf.stamp() of the config mkrun wrote; the test writes no key into the config. Which of the
two it is is ASSERTED by the helper (stamp_by: where this tree's mkrun.py names the stamp it writes, the test
lays none); the line "B: the run of this child ..." says it."""
import json
import os
import sys
import time
from pathlib import Path

os.environ['PILOT_NODE_NAME'] = 'nodeA-101'
for k in ('PILOT_NO_HOST', 'PILOT_FARM_ONLY', 'PILOT_FAKE', 'PILOT_TEST_GPUS', 'PILOT_MAXSESS', 'PILOT_RENDERS', 'PILOT_MAXPG', 'PILOT_PACK'):
    os.environ.pop(k, None)
tree = Path(sys.argv[1]).resolve()
LOCAL = sys.argv[2:3] == ['local']                  # the child of this test: part B alone, in a process, on a fixture and a run of its own
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _port_PR2 as P  # noqa: E402
P.local_site(tree, gpus=[0])
sys.path.insert(0, str(tree / 'tests' / 'core'))
from fixture import *  # noqa: E402,F401,F403
import c2vtree  # noqa: E402,F401
import closure  # noqa: E402
import flow  # noqa: E402
import hold  # noqa: E402
import lanerun  # noqa: E402
import machine  # noqa: E402
import pilots  # noqa: E402
import qcact  # noqa: E402
import siteconf  # noqa: E402

lib.pace = lambda: None
machine.write(root, P.facts(1))
if LOCAL:                                           # the child: its run is a run of one local machine from its first moment, as pool/mkrun.py makes one
    MADE = P.made_local(tree, run, pinned=True)
(root / 'runs.txt').write_text(str(run) + '\n')     # registered (the child's run: once it is made, as after `mkrun.py --hold`)
AGO = 660.0                                         # the wait began 11 minutes ago; its limit is 10 minutes
CFG = dict(closure_wait_min=10, pilot_close_wait_min=10)
said, calls = [], dict(count=0, step=0, wait_for=0, nap=0)
log = lambda *a: said.append(' '.join(str(x) for x in a))


def fresh():
    hold._cache.clear()


# ---- the five waits, each run once where it stands. Each answers 'over' or 'waits'.
def w_qcact(name):
    """wait_done() for the task `name` with a limit of its own that is over. While it waits its pause brings the
    task's record (the task ended), so a wait that goes on ends with the record."""
    rec = dict(name=name, rc=0, end=time.time())
    done = run / 'q' / 'done' / (name + '.json')
    naps, real = [], time.sleep

    def nap(s):
        naps.append(s)
        calls['nap'] += 1
        write(done, rec)

    time.sleep = nap
    try:
        got = qcact.wait_done(name, until=time.time() - 1)
    finally:
        time.sleep = real
        done.unlink(missing_ok=True)
    assert (got, len(naps)) in ((None, 0), (rec, 1)), (got, naps)
    return 'waits' if got else 'over'


def w_closure(name):
    """finish_step() on a look whose judges were asked AGO seconds ago; two of them are still out."""
    c = closure.Closure(dict(CFG=CFG, RUN=str(run), log=log))
    f = c.finish_file('S1', 'look1')
    st = dict(stage='asked', asked_at=time.time() - AGO, elements=[], tag='S1a')
    f.parent.mkdir(parents=True, exist_ok=True)
    closure.write(f, st)

    def count(r, cfg, state):
        calls['count'] += 1
        return {}, {}, [], 2                        # (after, control, worse, judges still out)

    real, closure.finish_count = closure.finish_count, count
    try:
        got = c.finish_step('S1', 'look1')
    finally:
        closure.finish_count = real
    now = closure.read(f)
    f.unlink()
    if got is False:
        assert now == st, 'a look that still waits changed its state: %s' % now
        return 'waits'
    assert got is True and now['stage'] == 'done' and now['open'] == 2, now
    return 'over'


def w_flow(name):
    """Repairs.look() on an early look that was started AGO seconds ago; a judge of it has no record yet."""
    r = flow.Repairs(dict(CFG=CFG, RUN=run, log=log))
    f = pilots.state_file(run, 'S1', 'S1fix')
    f.parent.mkdir(parents=True, exist_ok=True)
    write(f, dict(stage='asked', elements=[dict(judges=[dict(name='cj_still_out')])]))
    got = r.look('S1', dict(dir=str(run / 's' / 'lock_S1a' / 'gen' / 'out')), dict(tag='S1fix', at=time.time() - AGO))
    f.unlink()
    assert got in ('', None), got
    return 'waits' if got is None else 'over'


def w_pilots(name):
    """close_look() for one shot whose look was started AGO seconds ago and is not recorded. While it waits its
    pause brings the look's text (the look was recorded), so a wait that goes on ends with that text."""
    f = pilots.state_file(run, 'S1', 'S1a')
    f.parent.mkdir(parents=True, exist_ok=True)
    write(f, dict(stage='asked', at=time.time() - AGO, tag='S1a'))
    fix = f.with_name('fix.md')
    finals, naps = [], []

    def step(r, sid, cfg, final=False, **kw):
        finals.append(final)
        calls['step'] += 1
        return 'asked'

    def nap(s):
        naps.append(s)
        calls['nap'] += 1
        fix.write_text('recorded while the look waited\n')

    keep = pilots.close_begin, pilots.close_step, pilots.fix_items
    pilots.close_begin = lambda r, sid, lock_out, shot, regions, cfg, **kw: dict(tag='S1a')
    pilots.close_step = step
    pilots.fix_items = lambda r, sid: 'written at the end of the wait\n'
    before = len(said)
    try:
        got = pilots.close_look(run, [(dict(id='S1'), run / 's' / 'lock_S1a' / 'gen' / 'out')], [], CFG, log=log, sleep=nap)
    finally:
        pilots.close_begin, pilots.close_step, pilots.fix_items = keep
        fix.unlink(missing_ok=True)
        f.unlink()
    assert said[before:] == [], 'close_look() left an error behind: %s' % said[before:]
    if finals == [True]:
        assert naps == [] and got == {'S1': 'written at the end of the wait\n'}, (naps, got)
        return 'over'
    assert finals == [False] and naps == [10] and got == {'S1': 'recorded while the look waited\n'}, (finals, naps, got)
    return 'waits'


def w_gfx(name):
    """Lanes._printed() with one answer of the director still out and a wait of 0.6 s, which the first wait_for()
    sits out. A wait that goes on looks again for the answer; at its second look the answer is there."""
    lanes_ = lanerun.Lanes(dict(CFG={}, RUN=str(run), log=log, S=str(run / 's')))
    looks = []

    def wait_for(names, until):
        looks.append((list(names), until - time.time()))
        calls['wait_for'] += 1
        if len(looks) == 1:
            time.sleep(max(0.0, until - time.time()) + 0.02)
            return []
        return list(names) if len(looks) >= 3 else []

    lanes_.collect = lambda: None
    lanes_.on = lambda lane=None: True
    lanes_.rec = lambda: dict(design=dict(asked=dict(q1=dict(name='answer_q1'))), people={}, archive={}, notes=[])
    lanes_.opt = lambda key: dict(gfx_wait_min=0.01)[key]
    lanes_.triggers = lambda: {}
    lanes_.wait_for = wait_for
    got = lanes_._printed(dict(groups=[]))
    assert got == {} and looks[0][0] == ['answer_q1'] and looks[0][1] <= 0.61, (got, looks)
    if len(looks) == 1:
        return 'over'
    assert len(looks) == 3 and all(n == ['answer_q1'] and 9 < left <= 10 for n, left in looks[1:]), looks
    return 'waits'


WAITS = (('qcact', w_qcact), ('closure', w_closure), ('flow', w_flow), ('pilots', w_pilots), ('gfx', w_gfx))


def all_five(name):
    fresh()
    out = {}
    for what, fn in WAITS:
        fresh()
        out[what] = fn(name)
    return out


def handed(name, ago=0.0, queued=False):
    """A code task with a GPU, handed out `ago` seconds ago. queued: it waits in the queue since; else a node took it
    at once (its claim is in q/run and it left no wait behind)."""
    lib.code_task(name, [], 'true', ngpu=1, minutes=60)
    t = lib.read_json(run / 'tasks' / (name + '.json'))
    t = dict(t, born=t['born'] - ago, deadline=t['deadline'] - ago, hard=t['hard'] - ago)
    todo = run / 'q' / 'todo' / ('g_%s.json' % name)
    for p in (run / 'tasks' / (name + '.json'), todo):
        write(p, t)
    lib.C.SUB[name] = t
    if not queued:
        os.rename(todo, run / 'q' / 'run' / (todo.name + '@nodeA-101'))
    fresh()
    return t


OVER = {what: 'over' for what, fn in WAITS}
STILL = {what: 'waits' for what, fn in WAITS}
seen = lambda: dict(calls)

if not LOCAL:
    # ---- A. no stamp: the reference's waits, also with a task that has waited in the queue for 2000 s
    assert siteconf.site().backend == 'local' and not hold.local_run(run)
    handed('old', 2000, queued=True)
    assert hold.still(run, time.time() - AGO) == 0.0 and lib.stood('old') == 0.0
    got = all_five('old')
    assert got == OVER, 'a run without a stamp: a wait went on past its limit: %s' % got
    a = seen()
    assert a == dict(count=1, step=1, wait_for=1, nap=0), a
    (run / 'q' / 'todo' / 'g_old.json').unlink()
    print('A ok: without a stamp each of the five waits is over at its limit, as the reference, although a task has waited in the queue for 2000 s: %s' % sorted(got), flush=True)

    # ---- B. in a child of this test: a process, a fixture and a run folder of its own (tests/more/_port_PR2.py, child_of)
    P.child_of(__file__, tree, 'port_PR2_waits: part B ok (the child)')
    print('port_PR2_waits ok')
    sys.exit(0)

# ---- B. a run of the backend `local` (the child: its run was made local by pool/mkrun.py above, before anything asked for its stamp)
print('B: the run of this child is ' + MADE, flush=True)
fresh()
assert hold.local_run(run)
assert siteconf.site().backend == 'local'           # (the child is under the site file of a local machine, as its parent)
assert seen() == dict(count=0, step=0, wait_for=0, nap=0), seen()      # the stand-ins count the calls of THIS process: part A's pass (1, 1, 1, 0) is the parent's

# 0. nothing waited in the queue
handed('quick')
assert hold.still(run, time.time() - AGO) == 0.0 and lib.stood('quick') == 0.0
got = all_five('quick')
assert got == OVER, 'a local run in which nothing waited in the queue: a wait went on past its limit: %s' % got
b0 = seen()
assert b0 == dict(count=1, step=1, wait_for=1, nap=0), b0      # (one pass; with part A in the same process it was 2, 2, 2, 0)
print('B0 ok: a local run, nothing waited in the queue: each of the five is over at its limit, exactly as without a stamp', flush=True)

# 1. a task of the run waits in the queue since before the wait began
handed('probe', 2000, queued=True)
got = all_five('probe')
assert got == STILL, 'a local run with a task that waits in the queue: a wait did not stand still: %s' % got
b1 = seen()
assert b1 == dict(count=2, step=2, wait_for=4, nap=2), b1      # (the second pass adds 1, 1, 3, 2, as before; with part A in the same process it was 3, 3, 5, 2)
print('B1 ok: a local run, a task waits in the queue since before the wait began: each of the five goes on waiting: %s' % sorted(got), flush=True)

# 2. the numbers the five lines add
fresh()
since = time.time() - AGO
still, stood = hold.still(run, since), lib.stood('probe')
assert abs(still - AGO) < 5 and abs(stood - 2000) < 5, (still, stood)
(run / 'q' / 'todo' / 'g_probe.json').unlink()
fresh()
assert hold.still(run, since) == 0.0, 'the task is out of the queue and left no wait behind: nothing stood still'
got = all_five('quick')
assert got == OVER, got
print('B2 ok: hold.still() of such a wait is the time since it began (%.0f s of %.0f) and lib.stood() of the task its own time in the queue (%.0f s); '
      'with the task out of the queue each wait is over again' % (still, AGO, stood), flush=True)
assert not [x for x in said if 'pilot close' in x or 'left out' in x], said
print('count ok: the stand-ins that say how they were called: %s' % json.dumps(seen(), sort_keys=True), flush=True)
print('port_PR2_waits: part B ok (the child)')
