# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Rule W of the backend `local`: waiting in the queue of one machine is waiting, not work (node/hold.py waited(),
still(), claimed(); node/agent.py claim(), requeue(); common/lib.py _hard(), stood()).

One machine has one card or a few. A task that is handed out while the card is busy sits in the queue, and on a
cluster that would use up its time: the scheduler reports a task lost 180 s after its deadline, and no node takes
a task whose time is over. On `local` the queue's seconds are spans behind hold.shift(), like a hold on an
account: both sides add them to the task's deadline.

A. A run without RUN/stamp.json (every run the backend `slurm` makes): every clock is as it was. waited() is [],
   still() and lib.stood() are 0, a task that sat in the queue for 2000 s with one minute of time is not taken
   by the node and is reported lost by the scheduler, a task that goes back to the queue gets no field `back`,
   a task whose time ran out while its run waited for a person after its claim is lost, and RUN/queued.jsonl is
   never written.
B. A run whose stamp says `local`:
   1. the same task (2000 s in the queue, one minute of time) is not lost: lib._hard() is its deadline plus the
      wait; the node takes it with the wait added (`shifted`), says how much of that the queue gave (`waited_s`)
      and writes the span to RUN/queued.jsonl; the scheduler gets its result. The wait of one task moves no
      clock of another task; a clock over the whole run (still()) stands still while any task waits.
   2. a task that goes back to the queue waits again from `back`: the second wait is added as the first was.
   3. a task whose time ran out while its run waited for a person after its claim goes back to the queue with
      that time.
   4. a task with a GPU to itself (its minutes start at the claim): unclaimed it is not lost by the queue;
      claimed, what stood still since the claim is added on the scheduler's side too.
   5. time that is a wait in the queue and a hold on the account at once counts once; what is given back is
      never more than the time since the task was born; `waited_s` is the part the holds did not give.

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
import gate  # noqa: E402
import hold  # noqa: E402
import siteconf  # noqa: E402
import machine  # noqa: E402

lib.pace = lambda: None
machine.write(root, P.facts(1))                    # the pool's machine was measured (the local job does that before the worker starts)
if LOCAL:                                           # the child: its run is a run of one local machine from its first moment, as pool/mkrun.py makes one
    MADE = P.made_local(tree, run, pinned=True)
(root / 'runs.txt').write_text(str(run) + '\n')     # registered (the child's run: once it is made, as after `mkrun.py --hold`)
now = float(int(time.time()))
near = lambda a, b, by=8: abs(a - b) < by


def fresh():
    hold._cache.clear()


def aged(name, seconds, **more):
    """The task as if it had been handed out so many seconds ago and had sat in the queue since."""
    t = lib.read_json(run / 'tasks' / (name + '.json'))
    t = dict(t, born=t['born'] - seconds, deadline=t['deadline'] - seconds, hard=t['hard'] - seconds, **more)
    for p in (run / 'tasks' / (name + '.json'), run / 'q/todo' / ('g_%s.json' % name)):
        write(p, t)
    lib.C.SUB[name] = t
    fresh()
    return t


def claim():
    """One round of the node's claims: the tasks it took."""
    fresh()
    ag['taken'].clear()
    ag['claim']()
    return [t for t, g in ag['taken']]


def queued():
    try:
        return [json.loads(x) for x in (run / 'queued.jsonl').read_text().splitlines()]
    except OSError:
        return None


ag = P.agent(tree, root)
assert ag['LOCAL'] and ag['GPUS'] == [0], 'the agent of a local site has the cards of machine.json: %s' % ag['GPUS']

if not LOCAL:
    # ---- A. no stamp: every clock as it was
    assert not hold.local_run(run)
    # Since the commit of the binding a LOCAL worker never takes a task of a run without a stamp (node/agent.py
    # local_refused(); its rows are part B of port_PR2_bound). So part A holds the rules of node/hold.py, and the
    # worker's own lines behind hold.local_run(), on a state the programs no longer reach: the refusal is set aside
    # by name, and every line of part A asks what it asked before. (Part B is a process of its own: there the
    # refusal is in force as the worker has it.)
    # The state the programs DO reach, a cluster's worker and a run without a stamp, is held by port_PR2_default:
    # row 1 (a whole scene: no RUN/queued.jsonl, no record with `waited_s`, no task with `back`), rows 2 and 3 (a
    # task that goes back to the queue is there as the reference puts it, with its deadline), row 4 (a task whose
    # time is over is not taken and the scheduler reports it lost) and row 5 (a task whose time ran out while its
    # run waited for a person after its claim is reported lost).
    refusal, ag['local_refused'] = ag['local_refused'], lambda r, said=None: False
    lib.code_task('old', [], 'true', ngpu=1, minutes=1)
    t = aged('old', 2000)
    assert hold.waited(run, 'cmd', t['born'], now) == [] and hold.waited(run, None, 0, now) == []
    assert hold.still(run, now - 500) == 0.0 and lib.stood('old') == 0.0 and lib.frame_stretch() == 1.0
    assert hold.shift(root, 'cmd', t['born'], run=run) == 0 and lib._hard('old') == t['hard']
    assert hold.claim_clock(root, dict(t), run, now) == t, 'without a stamp the node holds the task to the deadline it was given'
    assert claim() == [], 'a task whose time is over is not taken'
    got = lib.wait(['old'])
    assert got['old'].get('lost') and got['old']['rc'] == -9, got
    lib.code_task('keep', [], 'true', ngpu=1, minutes=10)
    k = claim()
    assert [x['name'] for x in k] == ['keep'] and 'waited_s' not in k[0] and 'shifted' not in k[0], k
    assert ag['requeue'](run, k[0], 'g_keep.json', 'the test sends it back', need=20)
    back = lib.read_json(run / 'q/todo/g_keep.json')
    assert 'back' not in back and back['attempt'] == 1 and back['deadline'] == k[0]['deadline'], back
    P.leave(ag, 'keep')
    (run / 'q/todo/g_keep.json').unlink()
    # its time ran out while the run waited for a person after its claim: lost, as it was
    gate.block(run, '4-shots', 'a person is asked', ['-'])
    write(run / 'blocked.json', dict(lib.read_json(run / 'blocked.json'), at=now - 600))
    assert gate.resume(run)['stage'] == '4-shots'
    fresh()
    late = dict(k[0], deadline=now - 100, hard=now - 70)
    assert not ag['requeue'](run, late, 'g_keep.json', 'its node went', need=20)
    rec = lib.read_json(run / 'q/done/keep.json')
    assert rec['lost'] and rec['rc'] == -15 and not (run / 'q/todo/g_keep.json').exists(), rec
    assert queued() is None, 'a run without a stamp has no RUN/queued.jsonl'
    for n in ('old', 'keep'):
        (run / 'q/done' / (n + '.json')).unlink()
    (run / 'waited.jsonl').unlink()
    print('A ok: without a stamp every clock is as it was', flush=True)

    # ---- B. in a child of this test: a process, a fixture and a run folder of its own (tests/more/_port_PR2.py, child_of)
    P.child_of(__file__, tree, 'port_PR2_clock: part B ok (the child)')
    print('port_PR2_clock ok')
    sys.exit(0)

# ---- B. the stamp says local (the child: its run was made local by pool/mkrun.py above, before anything asked for its stamp)
print('B: the run of this child is ' + MADE, flush=True)
fresh()
assert hold.local_run(run)

# 1. one minute of time, 2000 s in the queue
now = float(int(time.time()))
lib.code_task('probe', [], 'true', ngpu=1, minutes=1)
assert machine.read(run) == machine.read(root), 'the run took the facts of the pool at its first use'
t = aged('probe', 2000)
w = hold.waited(run, 'cmd', t['born'], now)
assert len(w) == 1 and w[0][0] == t['born'] and near(w[0][1], now), w
assert hold.waited(run, 'cmd', t['born'] - 50, now) == [], 'the wait of this task is no wait of a task that was born at another moment'
assert near(hold.shift(root, 'cmd', t['born'], run=run), 2000) and hold.shift(root, 'cmd', t['born']) == 0
assert near(lib._hard('probe'), now + 90) and near(lib.stood('probe'), 2000), lib._hard('probe') - now
assert near(hold.still(run, now - 500), 500) and near(hold.still(run, now - 5000), 2000), 'a clock over the run stands still while a task waits'
k = claim()
assert [x['name'] for x in k] == ['probe'], 'the node did not take a task that had only waited: %s' % os.listdir(run / 'q/todo')
assert near(k[0]['hard'], now + 90) and near(k[0]['deadline'], now + 60) and near(k[0]['shifted'], 2000) and near(k[0]['waited_s'], 2000), k[0]
q = queued()
assert len(q) == 1 and (q[0]['task'], q[0]['kind'], q[0]['born'], q[0]['start']) == ('probe', 'cmd', t['born'], t['born']) and near(q[0]['end'], now), q
held = lib.read_json(run / 'q/run/g_probe.json@nodeA-101')
assert near(held['hard'], now + 90) and 'restamp' not in held and near(held['waited_s'], 2000), held
fresh()
assert hold.waited(run, 'cmd', t['born'], time.time()) == [(t['born'], q[0]['end'])], 'the wait is over: it is the line of RUN/queued.jsonl'
assert near(lib._hard('probe'), now + 90), 'the deadline does not move on while the task runs'
got = lib.wait(['probe'], tick=lambda: record(run / 's' / 'probe'))
assert got['probe'].get('rc') == 0 and not got['probe'].get('lost'), got
P.leave(ag, 'probe')
print('B1 ok: a task that waited 2000 s for the card with one minute of time ran and was not lost', flush=True)

# 2. back to the queue: it waits again from `back`
now = float(int(time.time()))
lib.code_task('again', [], 'true', ngpu=1, minutes=20)
k = claim()
assert [x['name'] for x in k] == ['again'] and 'waited_s' not in k[0], k
assert ag['requeue'](run, k[0], 'g_again.json', 'the test sends it back', need=20)
P.leave(ag, 'again')
back = lib.read_json(run / 'q/todo/g_again.json')
assert near(back['back'], time.time()) and back['attempt'] == 1, back
# ... as if it had been born 1000 s ago, had worked for 700 s and had been back in the queue for 300 s
(run / 'queued.jsonl').write_text(json.dumps(dict(task='again', kind='cmd', born=now - 1000, start=now - 1000, end=now - 999)) + '\n')
t = dict(back, born=now - 1000, deadline=now + 200, hard=now + 230, back=now - 300)
for p in (run / 'tasks/again.json', run / 'q/todo/g_again.json'):
    write(p, t)
lib.C.SUB['again'] = t
fresh()
assert near(hold.shift(root, 'cmd', t['born'], run=run), 301) and near(lib._hard('again'), now + 531)
k = claim()
assert [x['name'] for x in k] == ['again'] and near(k[0]['deadline'], now + 501) and near(k[0]['shifted'], 301) and near(k[0]['waited_s'], 301), k
q = queued()
assert len(q) == 2 and q[1]['start'] == now - 300 and near(q[1]['end'], now), q
P.leave(ag, 'again')
print('B2 ok: a task that went back to the queue waits again from there', flush=True)

# 3. its time ran out while the run waited for a person after its claim: it goes back with that time
now = float(int(time.time()))
gate.block(run, '4-shots', 'a person is asked', ['-'])
write(run / 'blocked.json', dict(lib.read_json(run / 'blocked.json'), at=now - 600))
assert gate.resume(run)['stage'] == '4-shots'
fresh()
late = dict(k[0], born=now - 700, deadline=now - 100, hard=now - 70, shifted=0)
late.pop('waited_s')
(run / 'queued.jsonl').write_text(json.dumps(dict(task='again', kind='cmd', born=now - 700, start=now - 700, end=now - 700)) + '\n')
fresh()
assert ag['requeue'](run, late, 'g_again.json', 'its node went', need=20), 'the wait for a person after its claim was taken from its time'
assert not (run / 'q/done/again.json').exists() and near(lib.read_json(run / 'q/todo/g_again.json')['back'], time.time())
(run / 'q/todo/g_again.json').unlink()
(run / 'waited.jsonl').unlink()
(run / 'queued.jsonl').unlink()
print('B3 ok: what stood still after the claim is not gone from the time of a task that goes back', flush=True)

# 4. a GPU of its own: the minutes start at the claim
now = float(int(time.time()))
lib.code_task('own', [], 'true', ngpu=1, minutes=1, excl=True)
t = aged('own', 4000)
assert t['clock'] == 'start' and t['hard'] < now - 1000, 'the queue time a task may have on a cluster (queue_min) is long over'
assert lib._hard('own') > now + 60, 'a task that waits for a GPU of its own is not lost by the queue'
k = claim()
assert [x['name'] for x in k] == ['own'] and near(k[0]['deadline'], now + 60) and near(k[0]['hard'], now + 90) and near(k[0]['waited_s'], 4000), k
assert near(lib._hard('own'), now + 90)
# ... as if it had been claimed 500 s ago, and the run had then waited for a person for 450 s
f = run / 'q/run/g_own.json@nodeA-101'
write(f, dict(lib.read_json(f), deadline=now - 440, hard=now - 410))
gate.block(run, '4-shots', 'a person is asked', ['-'])
write(run / 'blocked.json', dict(lib.read_json(run / 'blocked.json'), at=now - 450))
assert gate.resume(run)['stage'] == '4-shots'
fresh()
assert near(lib._hard('own'), now + 40, 10), 'the wait for a person after its claim counts on the side of the scheduler: %+.0f s' % (lib._hard('own') - now)
P.leave(ag, 'own')
(run / 'waited.jsonl').unlink()
print('B4 ok: a task with a GPU to itself', flush=True)

# 5. a wait in the queue and a hold on the account at once
now = float(int(time.time()))
(root / 'holds').mkdir(exist_ok=True)
(root / 'holds' / ('codex-%d-%d.json' % (now - 1500, now - 500))).write_text('{}')
s = dict(name='sess', kind='codex', ngpu=1, question='q', dir=str(run / 's' / 'sess'), born=now - 2000, deadline=now - 1940, hard=now - 1865, minutes=1, grace=75)
write(run / 'q/todo/g_sess.json', s)
fresh()
assert near(hold.shift(root, 'codex', s['born'], run=run), 2000), 'time that is a hold and a wait in the queue counts once'
assert near(hold.shift(root, 'codex', s['born']), 1000) and near(hold.shift(root, 'claude', s['born'], run=run), 2000)
c = hold.claim_clock(root, dict(s), run, now)
assert near(c['shifted'], 2000) and near(c['waited_s'], 1000) and near(c['hard'], now + 135), c
assert c['shifted'] <= time.time() - s['born'] + 1, 'more was given back than the time since the task was born'
(run / 'q/todo/g_sess.json').unlink()
fresh()
assert hold.waited(run, None, 0, time.time()) != [] and all(b <= time.time() for a, b in hold.waited(run, None, 0, time.time()))
print('port_PR2_clock: part B ok (the child)')
