# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The look at the motion before it is fixed (config `motion_look`, lanework/motionlook.py) on a run of one local
machine (`backend: "local"`): a render of the look that did not fit the memory of its GPU.

The rule of such a run (docs/SITE.md, "GPU memory"; common/lib.py wait(), short(), MemoryShort): a code task with a
GPU whose render did not fit the GPU it had to itself has not merely failed. Its record is put aside, so that the
task is handed out anew, and lib.MemoryShort is raised: the scene stops and waits, and it runs the task again when
it goes on. The views of the look are such code tasks, and a look that fails inside is otherwise "left out": the
scene goes on with what stood before the look. This test holds the two apart. No GPU, no Blender and no session
here: the node's report of a task is written by the test, as tests/more/port_PR2_memory.py does it, and the look is
called as the scheduler calls it (Look.at_data, Look.at_plan) with the real lib.code_task and lib.wait.

0. A run that is not a run of one local machine (no stamp). The view's task ends with that receipt: it is a failed
   task, as it was. The look says "no view" and gives back what it was given; nothing is put aside, nothing is raised.
1. Station data, a run of one local machine (from here on in a child of this test, on a run made by pool/mkrun.py).
   The view's task ends with the receipt: Look.at_data() does not return. It lets the lib.MemoryShort of lib.wait()
   through to its caller, with the task's name and the numbers; no line says that the look was left out; the look's
   record does not say that it ended; the task's record lies aside and the task is in no journal.
2. The scene goes on: the same call again. The task is handed out anew, with a new record in the journal. This time
   it ends well and leaves no view: that is the look's own "no view", and the call returns.
3. What else goes wrong inside the look on such a run is "left out", as it was. A view's task that failed for
   another reason: "no view", the call returns. An error inside the look: the line "left out", the look ends
   "without a verdict", the caller's lists are as they were, the call returns. A refusal and a changed question
   go through to the caller, as they did.
4. Station plan, the same three: the receipt goes through as lib.MemoryShort, and hand/ and the lead's note are not
   touched; a task that failed for another reason is "no view"; an error inside is "left out"; both give back the
   plan they were given."""
import hashlib
import os
import sys
from pathlib import Path

for k in ('PILOT_FAKE', 'PILOT_TEST_GPUS'):
    os.environ.pop(k, None)
tree = Path(sys.argv[1]).resolve()
LOCAL = sys.argv[2:3] == ['local']                  # the child of this test: parts 1 to 4, in a process, on a fixture and a run of its own
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _port_PR2 as P  # noqa: E402
if LOCAL:
    P.local_site(tree, gpus=[0])
sys.path.insert(0, str(tree / 'tests' / 'core'))
from fixture import *  # noqa: E402,F401,F403
import c2vtree  # noqa: E402,F401
import hold  # noqa: E402
import machine  # noqa: E402
import motionlook  # noqa: E402

lib.pace = lambda *a, **k: None
RECEIPT = dict(step='task', limit=machine.WORD, measured=300.0, allowed=24564.0, unit='MiB', said='Error: Out of memory in CUDA queue enqueue (integrator_shade_surface)')
MEM = dict(total_mb=24564, peak_mb=24400, free_mb=300, card='TEST CARD 24GB', alone=True)
SHORT = dict(rc=1, failure=RECEIPT, gpu_mem=MEM)   # the node's report of a render that did not fit the GPU it had to itself
FAILED = dict(rc=1)                                 # the node's report of a task that failed for another reason
LEFT_OUT = 'motion look at station %s left out'
NO_VIEW = 'motion look: no view from %s'


def hidden(folder):
    return sorted(n for n in os.listdir(folder) if n.startswith('.short.'))


def aside():
    return len(hidden(run / 'q/done')), len(hidden(run / 'tasks'))


def ran(name, **rec):
    """A node took the task from the queue, ran it and reported this."""
    for pre in ('g_', 'c_'):
        (run / 'q/todo' / (pre + name + '.json')).unlink(missing_ok=True)
    return record(run / 's' / name, **rec)


def digest(folder):
    """The files of a folder, by name and bytes."""
    h = hashlib.sha256()
    for p in sorted(Path(folder).rglob('*')):
        if p.is_file():
            h.update(str(p.relative_to(folder)).encode() + b'\0' + p.read_bytes() + b'\0')
    return h.hexdigest()


said = []
log0 = lib.log


def log(*a):
    said.append(' '.join(str(x) for x in a))
    return log0(*a)


lib.log = log


class Refused(RuntimeError):                        # the scheduler's refusal is a class of this base
    pass


class Node:
    """The scheduler's code_task as the look is given it: lib.code_task, then the node's report. `report`: what
    the node says of the task (a dict of the record), or an error to raise in place of handing the task out."""

    def __init__(self, report):
        self.report, self.seen = report, []

    def __call__(self, name, files, cmd, **kw):
        if isinstance(self.report, BaseException):
            raise self.report
        d = lib.code_task(name, files, cmd, **kw)
        t = lib.read_json(run / 'tasks' / (name + '.json'))
        self.seen.append(dict(name=name, ngpu=t.get('ngpu'), born=t.get('born')))
        ran(name, **self.report)
        return d


class Sim:                                          # the simulation lane as the look reads it before its first view
    store = run / 'data'

    def plain(self):
        return []


cfg = dict(lib.read_json(run / 'config.json') or {}, data=True, motion_look='report', set_min=8, judge_min=4, fable=False)
CON = dict(fps=24, shots=[dict(id='S1', frames=9, size='wide', data=True)], data=dict(about='a stand-in: the look reads only that the block is there'))


def ns(node):
    return dict(CFG=cfg, RUN=run, NOW=dict(stage='2-build'), HAND=run / 'hand', S=run / 's', Refused=Refused, code_task=node, wait=lib.wait,
                files_of=lib.files_of)


def at_data(node, cand='sim_a'):
    """Look.at_data() as the simulation lane calls it for the candidate that is about to be taken. Gives (what it
    returned or None, what it raised or None, the caller's two lists after the call, the lines the look logged)."""
    (run / 's' / cand / 'work' / 'out').mkdir(parents=True, exist_ok=True)
    win, review, rows, runs = dict(name=cand, pin={}), dict(), [dict(name=cand)], {cand: run / 's' / cand}
    del said[:]
    try:
        got, exc = motionlook.Look(ns(node), 'data').at_data(Sim(), win, review, rows, runs), None
    except BaseException as e:                      # noqa: B902  what goes through to the caller is what this test reads
        got, exc = None, e
    return got, exc, (rows, runs), [s for s in said if 'motion look' in s]


def at_plan(node):
    """Look.at_plan() as the scheduler calls it after the previs of the lead's plan. Gives (what it returned or
    None, what it raised or None, the lead's note after the call, the lines the look logged)."""
    note = dict(hero='S1')
    given = (run / 's' / 'previs_lead', dict(rc=0), 'lead')
    del said[:]
    try:
        got, exc = motionlook.Look(ns(node), 'plan').at_plan('lead', given[1], run / 's' / 'lead', given[0], note, None), None
    except BaseException as e:                      # noqa: B902
        got, exc = None, e
    return got, exc, note, [s for s in said if 'motion look' in s], given


write(run / 'hand' / 'contracts.json', CON)

if not LOCAL:
    # ---- 0. no stamp: as it was
    assert not (run / 'stamp.json').exists() and not hold.local_run(run)
    node = Node(SHORT)
    got, exc, (rows, runs), lines = at_data(node)
    assert exc is None, ('a run without a stamp: the look let %r through' % (exc,))
    assert node.seen and node.seen[0]['name'] == 'look_sim_a_S1' and node.seen[0]['ngpu'] == 1, node.seen
    assert got[0] == dict(name='sim_a', pin={}) and got[1]['look']['why'] == 'no view' and 'ended' not in got[1]['look'], got
    assert any(NO_VIEW % 'look_sim_a_S1' in s for s in lines) and not any(LEFT_OUT % 'data' in s for s in lines), lines
    assert aside() == (0, 0) and (run / 'q/done/look_sim_a_S1.json').exists() and (run / 'tasks/look_sim_a_S1.json').exists()
    assert not (run / 'blocked.json').exists()
    print('0 ok: a run without a stamp: a view\'s task with the receipt is a failed task, the look says "no view" and returns', flush=True)

    # ---- 1 to 4. in a child of this test: a process, a fixture and a run folder of its own (tests/more/_port_PR2.py, child_of)
    P.child_of(__file__, tree, 'look_memory: parts 1 to 4 ok (the child)')
    print('look_memory ok')
    sys.exit(0)

# ---- 1. station data on a run of one local machine: the receipt goes through
MADE = P.made_local(tree, run, pinned=True)
print('1: the run of this child is ' + MADE, flush=True)
machine.write(root, P.facts(1, factor=2.0))
assert hold.local_run(run) and lib.frame_stretch() == 2.0, 'the run of this child is not a run of one local machine'
write(run / 'hand' / 'contracts.json', CON)

node = Node(SHORT)
got, exc, (rows, runs), lines = at_data(node)
assert node.seen and node.seen[0]['name'] == 'look_sim_a_S1' and node.seen[0]['ngpu'] == 1, node.seen     # the view is a code task with a GPU
assert isinstance(exc, lib.MemoryShort), ('the render of the look\'s view did not fit its GPU and the look did not let lib.MemoryShort through to its caller: '
                                          'it returned %r, raised %r, logged %s' % (got, exc, lines))
assert exc.task == 'look_sim_a_S1' and exc.gpu_mem == MEM and 'the scene waits' in str(exc) and exc.resume, (exc, exc.task, exc.gpu_mem, exc.resume)
assert not any(LEFT_OUT % 'data' in s for s in lines), ('the scene waits; the look is not left out', lines)
assert 'ended' not in (lib.read_json(run / 'motionlook' / 'data' / 'record.json') or {}), 'the look\'s record says that the look ended; it waits'
assert aside() == (1, 1) and not (run / 'q/done/look_sim_a_S1.json').exists() and not (run / 'tasks/look_sim_a_S1.json').exists(), aside()
first_born = node.seen[0]['born']
print('1 ok: station data: a view that did not fit its GPU goes through the look as lib.MemoryShort; the look is not left out, its task is put aside', flush=True)

# ---- 2. the scene goes on: the task is handed out anew
node = Node(dict(rc=0))
got, exc, (rows, runs), lines = at_data(node)
assert exc is None, ('the scene goes on and the look let %r through' % (exc,))
assert [x['name'] for x in node.seen] == ['look_sim_a_S1'] and node.seen[0]['born'] > first_born, ('the task was not handed out anew', node.seen, first_born)
assert (run / 'tasks/look_sim_a_S1.json').exists() and (run / 'q/done/look_sim_a_S1.json').exists() and aside() == (1, 1), aside()
assert got[0] == dict(name='sim_a', pin={}) and got[1]['look']['why'] == 'no view', got
assert any(NO_VIEW % 'look_sim_a_S1' in s for s in lines), lines
print('2 ok: when the scene goes on the view\'s task is handed out anew; a task that ends well without a view is "no view", as it was', flush=True)

# ---- 3. everything else is as it was
node = Node(FAILED)                                 # a view's task that failed for another reason
got, exc, (rows, runs), lines = at_data(node, 'sim_b')
assert exc is None and got[0] == dict(name='sim_b', pin={}) and got[1]['look']['why'] == 'no view', (got, exc)
assert any(NO_VIEW % 'look_sim_b_S1' in s for s in lines) and aside() == (1, 1) and (run / 'q/done/look_sim_b_S1.json').exists(), (lines, aside())

got, exc, (rows, runs), lines = at_data(Node(RuntimeError('a fault inside the look')), 'sim_c')
assert exc is None, ('an error inside the look is "left out"; the look let %r through' % (exc,))
assert got[0] == dict(name='sim_c', pin={}) and got[1]['look']['ended'] == 'without a verdict' and 'a fault inside the look' in got[1]['look']['why'], got
assert any(LEFT_OUT % 'data' in s and 'a fault inside the look' in s for s in lines), lines
assert rows == [dict(name='sim_c')] and runs == {'sim_c': run / 's' / 'sim_c'}, (rows, runs)
assert lib.read_json(run / 'motionlook' / 'data' / 'record.json').get('ended') == 'without a verdict'

for err in (Refused('a gate said no'), lib.QuestionChanged('journal mismatch: a stand-in')):
    got, exc, _, lines = at_data(Node(err), 'sim_d')
    assert exc is err and not any(LEFT_OUT % 'data' in s for s in lines), (got, exc, lines)
assert aside() == (1, 1) and not (run / 'blocked.json').exists()      # the stop file is the scheduler's to write, with what went through
print('3 ok: a task that failed for another reason is "no view", an error inside the look is "left out", a refusal and a changed question go through: as it was', flush=True)

# ---- 4. station plan
before = digest(run / 'hand')
node = Node(SHORT)
got, exc, note, lines, given = at_plan(node)
assert node.seen and node.seen[0]['name'] == 'look_plan_S1' and node.seen[0]['ngpu'] == 1, node.seen
assert isinstance(exc, lib.MemoryShort), ('station plan: the render of the look\'s view did not fit its GPU and the look did not let lib.MemoryShort through: '
                                          'it returned %r, raised %r, logged %s' % (got, exc, lines))
assert exc.task == 'look_plan_S1' and exc.gpu_mem == MEM and 'the scene waits' in str(exc), (exc, exc.task)
assert not any(LEFT_OUT % 'plan' in s for s in lines), lines
assert note == dict(hero='S1') and digest(run / 'hand') == before, (note, 'hand/ or the note was touched')
assert 'ended' not in (lib.read_json(run / 'motionlook' / 'plan' / 'record.json') or {})
assert aside() == (2, 2) and not (run / 'q/done/look_plan_S1.json').exists() and not (run / 'tasks/look_plan_S1.json').exists(), aside()

node = Node(FAILED)                                 # the scene goes on; this time the view's task fails for another reason
got, exc, note, lines, given = at_plan(node)
assert exc is None and got == (given[0], given[1], 'lead') and note == dict(hero='S1') and digest(run / 'hand') == before, (got, exc, note)
assert [x['name'] for x in node.seen] == ['look_plan_S1'] and any(NO_VIEW % 'look_plan_S1' in s for s in lines) and aside() == (2, 2), (node.seen, lines)

got, exc, note, lines, given = at_plan(Node(RuntimeError('a fault inside the look')))
assert exc is None and got == (given[0], given[1], 'lead') and note == dict(hero='S1') and digest(run / 'hand') == before, (got, exc, note)
assert any(LEFT_OUT % 'plan' in s and 'a fault inside the look' in s for s in lines), lines
assert lib.read_json(run / 'motionlook' / 'plan' / 'record.json').get('ended') == 'without a verdict'
for err in (Refused('a gate said no'), lib.QuestionChanged('journal mismatch: a stand-in')):
    got, exc, note, lines, given = at_plan(Node(err))
    assert exc is err and not any(LEFT_OUT % 'plan' in s for s in lines), (got, exc, lines)
print('4 ok: station plan: the receipt goes through as lib.MemoryShort with hand/ and the note untouched; the rest is "no view" or "left out", as it was', flush=True)
print('look_memory: parts 1 to 4 ok (the child)')
