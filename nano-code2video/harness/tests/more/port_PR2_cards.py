# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""What the node agent's own launch() starts a task of one local machine with (node/agent.py), and when a card that
a farm was taken off gets work again (local_forgive()). No GPU, no model and no login here: the facts of the
machine are written by the test (four cards whose UUIDs are not their indexes), the tasks are made by lib as a
scheduler makes them, and the node's claim(), launch(), reap() and farm_workers() run as they stand. In A the
process is `true`. In D the test decides when each process exits.

A. launch(), the real one. (The other tests of port_PR2 seat a task with a stand-in for launch(), so none of them
   reads what a task is started with. The real-card rows do, on real cards.)
   1. claim() takes a code task with one card, a code task with two cards, a session with one card, a code
      task without a GPU and one more code task with one card: five tasks, so that claim() needs EVERY card of
      the machine (the cards it seated are the machine's four) and the mask of every card is read. Every task
      with cards is started with CUDA_VISIBLE_DEVICES = the UUIDs of exactly the
      cards the node seated it on, as POOL/machine.json names them, in that order; no value is an index (an index
      counts among the cards a process can see, and a sandbox with the device file of one card sees one). The
      task without a GPU is started with `-1`.
   2. launch() given the cards 2 and 0: the UUIDs of 2 and of 0, in that order.
   3. The count's own check: the hook on subprocess.Popen saw one start for every task, and each start names the
      sandbox of its task.
B. A card that a farm was taken off: its farm worker ended with 3 (a rejected frame, a card out of memory) or
   three times with an error. farm_workers() runs as it stands; the worker is a stand-in that has ended.
   1. While the run of that farm goes on the card stays off, round after round.
   2. Once that run has stopped (stop.flag), has failed (failed.flag) or waits for a person (blocked.json), the
      next round gives the card work again: it is out of `rejected`, its count of errors is gone and REJ does not
      name it. Each of the three, one after the other.
   3. A card that was taken off for ANOTHER run, which still goes on, stays off all that time; it comes back when
      its own run has ended.
C. The same on a site whose backend is `slurm` (a child of this test; the cards are the pretend cards of a
   plumbing test): every task is started with the reference's value, the indexes joined by commas, or `-1`; and
   a card that a farm was taken off stays off after its run has stopped, as the reference has it (nothing is
   forgiven on a cluster, where another node takes the frames).
D. Four local farm workers hold all four cards. Sessions without a GPU start and finish under those same
   workers, up to the session limit. A one-card session and a two-card command wait for enough workers to exit.

How the local run of this test is made: by pool/mkrun.py itself (tests/more/_port_PR2.py, made_local), on the
fixture's own run folder, before its first row; the other run of part B is made by mkrun too, in its own folder (in the child of part C, on a
cluster, no run has a stamp), under the site file of a local machine. Its stamp is
mkrun's where this tree's mkrun writes one, else siteconf.stamp() of the config mkrun wrote; the test writes no
key into the config. Which of the two it is is ASSERTED by the helper (stamp_by: where this
tree's mkrun.py names the stamp it writes, the test lays none); the line "the run ..." says it.

The local machine of this test names FOUR cards. Until its run was made by mkrun it named three: a machine that
node/machine.py wanted() refuses (`local.gpus` lists 1, 2, 4 or 8 GPUs), so that pool/mkrun.py makes no run on
it. With three cards the four tasks of A1 needed all three; with four cards they left the fourth to no task, so
A1 has a fifth task (`three`, one card) and holds that the cards claim() seated are all the cards of the machine.
The other rows are as they were: the cards 2 and 0 in A2, the cards 0 and 1 in B. The node of part C, on a
cluster, keeps its three pretend cards."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import patch

os.environ['PILOT_NODE_NAME'] = 'nodeA-101'
for k in ('PILOT_NO_HOST', 'PILOT_FARM_ONLY', 'PILOT_FAKE', 'PILOT_TEST_GPUS', 'PILOT_MAXSESS', 'PILOT_RENDERS', 'PILOT_MAXPG', 'PILOT_PACK'):
    os.environ.pop(k, None)
tree = Path(sys.argv[1]).resolve()
SITE = sys.argv[2] if len(sys.argv) > 2 else 'local'
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _port_PR2 as P  # noqa: E402
SITE0 = os.environ.get('C2V_SITE')                 # the site file in force when the test began (None: TREE/site.json)
CARDS = 4 if SITE == 'local' else 3                # a local machine names 1, 2, 4 or 8 cards (node/machine.py wanted()); the cluster's node: three pretend cards
if SITE == 'local':
    P.local_site(tree, gpus=list(range(CARDS)), sessions=4, seats_per_gpu=2, renders=CARDS)
else:
    os.environ.update(PILOT_FAKE='1', PILOT_TEST_GPUS='3')      # a cluster's node in a plumbing test: three pretend cards
sys.path.insert(0, str(tree / 'tests' / 'core'))
from fixture import *  # noqa: E402,F401,F403
import c2vtree  # noqa: E402,F401
import hold  # noqa: E402
import machine  # noqa: E402
import siteconf  # noqa: E402

LOCAL = SITE == 'local'
assert (siteconf.site().backend == 'local') is LOCAL, siteconf.site().backend
lib.pace = lambda: None
if LOCAL:
    MADE = P.made_local(tree, run, pinned=True)     # the run of this test is a run of one local machine, as pool/mkrun.py makes one
    print('the run of this test is ' + MADE, flush=True)
    siteconf.made(run, fresh=True)                 # (siteconf keeps the stamp of a run: this process asked before the stamp was there)
    hold.STARTED.clear()                           # (and node/hold.py holds its first answer for the life of a process: this test goes on as a new one)
    hold._cache.clear()
    machine.write(root, P.facts(CARDS))
    assert hold.local_run(run)
(root / 'runs.txt').write_text(str(run) + '\n')     # registered once it is made (`mkrun.py --hold`: the one who made the run appends it)
UUID = [P.uuid(i) for i in range(CARDS)]
assert all(u.startswith('GPU-') and u not in ('0', '1', '2', '3') for u in UUID) and len(set(UUID)) == CARDS

ag = P.agent(tree, root)
assert ag['LOCAL'] is LOCAL and ag['GPUS'] == list(range(CARDS)) and ag['local_masks']() is LOCAL, (ag['LOCAL'], ag['GPUS'])
launch = ag['launch_real']                          # node/agent.py's own launch(), as it stands
ag['start_slot'] = lambda: True                     # the spacing of session starts over a pool is not the subject here
real, started = ag['subprocess'], []


class Sub:
    """subprocess, with a Popen that starts `true` and keeps what launch() gave it."""
    def __getattr__(self, k):
        return getattr(real, k)

    def Popen(self, cmd, env=None, **kw):
        started.append((list(cmd), dict(env)))
        return real.Popen(['true'], stdin=real.DEVNULL, stdout=real.DEVNULL, stderr=real.DEVNULL)


ag['subprocess'] = Sub()
todo = run / 'q' / 'todo'


def queue(name, ngpu, session=False):
    """A task as a scheduler hands it out; it has been in the queue for 100 s."""
    if session:
        d = lib.new_session(name, 'a prompt', 'author', pool=None, warm=False)
        lib.submit(name, d, ngpu=ngpu, minutes=10)
    else:
        lib.code_task(name, [], 'true', ngpu=ngpu, minutes=10)
    p = todo / (('g_' if ngpu else 'c_') + name + '.json')
    old = time.time() - 100
    os.utime(p, (old, old))
    return p


def seen(name):
    """What the task was started with: (CUDA_VISIBLE_DEVICES, the cards the node seated it on)."""
    box = str(run / 's' / name)
    mine = [env for cmd, env in started if any(str(a).startswith(box + '/') for a in cmd)]
    assert len(mine) == 1, 'the task %s was started %d times (%d starts in all)' % (name, len(mine), len(started))
    return mine[0].get('CUDA_VISIBLE_DEVICES'), list(ag['running'][(str(run), name)]['gpus'])


def want(cards):
    if not cards:
        return '-1'
    return ','.join(UUID[g] for g in cards) if LOCAL else ','.join(str(g) for g in cards)


# ---- A. what a task is started with
ag['launch'] = launch
if LOCAL:
    for name, ngpu, session in (('one', 1, False), ('two', 2, False), ('sess', 1, True), ('none', 0, False), ('three', 1, False)):
        queue(name, ngpu, session)
    hold._cache.clear()
    ag['claim']()
    lost = sorted(p.name for p in (run / 'q' / 'done').iterdir())
    assert not lost and sorted(os.listdir(todo)) == [], 'claim() did not start the five tasks: done %s, still in the queue %s' % (lost, sorted(os.listdir(todo)))
    for name, ngpu in (('one', 1), ('two', 2), ('sess', 1), ('none', 0), ('three', 1)):
        value, cards = seen(name)
        assert len(cards) == ngpu and len(set(cards)) == ngpu, (name, cards)
        assert value == want(cards), 'the task %s sits on the card(s) %s and was started with CUDA_VISIBLE_DEVICES=%r, not with %r' % (name, cards, value, want(cards))
        assert ngpu == 0 or not any(x.strip().isdigit() for x in value.split(',')), 'the task %s was given a card by its index: %r' % (name, value)
    seated = sorted({g for n in ('one', 'two', 'sess', 'three') for g in seen(n)[1]})
    assert seated == list(range(CARDS)), ('claim() seated its tasks on the cards %s of a machine with %d cards: a card of the machine was given to no task'
                                          % (seated, CARDS))
    print('A1 ok: claim() and launch() started 5 tasks on every card of the machine (%s); each with the UUIDs of exactly its cards (one: %s; two: %s; a session: %s; '
          'three: %s), the task without a GPU with -1' % ((seated,) + tuple(seen(n)[1] for n in ('one', 'two', 'sess', 'three'))), flush=True)
else:
    for name, ngpu, session, cards in (('one', 1, False, [1]), ('sess', 1, True, [1]), ('none', 0, False, [])):
        p = queue(name, ngpu, session)
        dst = run / 'q' / 'run' / (p.name + '@nodeA-101')
        os.rename(p, dst)
        launch((str(run), name), lib.read_json(dst), dst.name, cards, run)
        value, got = seen(name)
        assert got == cards and value == want(cards), 'on a cluster the task %s on %s was started with %r; the reference: %r' % (name, cards, value, want(cards))

# 2. two cards, in the order they were given
p = queue('pair', 2)
dst = run / 'q' / 'run' / (p.name + '@nodeA-101')
os.rename(p, dst)
launch((str(run), 'pair'), lib.read_json(dst), dst.name, [2, 0], run)
value, cards = seen('pair')
assert cards == [2, 0] and value == want([2, 0]) and value == (UUID[2] + ',' + UUID[0] if LOCAL else '2,0'), value

# 3. the count's own check
names = ('one', 'two', 'sess', 'none', 'three', 'pair') if LOCAL else ('one', 'sess', 'none', 'pair')
assert len(started) == len(names) and all(len(seen(n)) == 2 for n in names), (len(started), names)
for r in ag['running'].values():
    r['proc'].wait()
    for f in r['fh']:
        f.close()
if LOCAL:
    print('A2 ok: launch() given the cards 2 and 0 names the UUIDs of 2 and 0, in that order', flush=True)
    print('A3 ok: the hook on subprocess.Popen saw %d starts, one for each task' % len(started), flush=True)
    for name in names:
        P.leave(ag, name)                         # release A's claims and its CPU slot before D
else:
    print('C-A ok: on a cluster the same tasks are started with the indexes of their cards, as the reference: %s; without a GPU -1'
          % sorted(set(env['CUDA_VISIBLE_DEVICES'] for cmd, env in started)), flush=True)
ag['subprocess'] = real
ag['running'].clear()
for g in ag['on_gpu']:
    ag['on_gpu'][g].clear()
ag['excl'].clear()


# ---- B. a card that a farm was taken off
class Ended:
    pid = 1

    def __init__(self, rc):
        self.rc = rc

    def poll(self):
        return self.rc


other = root / 'another-run'                        # a run that goes on to the end of B (the farm worker names it; no queue of it is read)
(other / 'q').mkdir(parents=True)
if LOCAL:
    P.made_local(tree, other)                       # (the other run of this pool is made by pool/mkrun.py too)
rounds = [0]


def ended_worker(g, r, rc):
    """The farm worker on card g, started for the run r, has ended with rc: one round of farm_workers()."""
    (r / 'farm' / 'workers').mkdir(parents=True, exist_ok=True)
    (r / 'farm' / 'logs').mkdir(parents=True, exist_ok=True)
    ag['workers'][g] = dict(proc=Ended(rc), wid='w%d' % g, log=open(r / 'farm' / 'logs' / ('w%d.log' % g), 'a'), farm=r / 'farm', began=time.time() - 5)
    again()
    assert g not in ag['workers']


def again():
    """One more round of the node's look at its farm workers. No farm is open, so none is started."""
    rounds[0] += 1
    ag['farm_workers']()
    assert ag['workers'] == {}, 'a farm worker was started although no farm is open'


off = lambda: (sorted(ag['rejected']), dict(ag['fails']), dict(ag['REJ']))
assert not ag['stopping'] and ag['T_END'] - time.time() > 600 and off() == ([], {}, {})
for i in range(3):                                  # card 1: three errors on the farm of the other run
    ended_worker(1, other, 4)
    assert ag['fails'] == {1: i + 1}
ended_worker(0, run, 3)                             # card 0: a rejected frame or a card out of memory, on the farm of this run
if not LOCAL:
    assert off() == ([0, 1], {1: 3}, {}), off()
    (run / 'stop.flag').write_text('stopped by the test\n')
    (other / 'stop.flag').write_text('stopped by the test\n')
    for i in range(3):
        again()
    assert off() == ([0, 1], {1: 3}, {}), 'on a cluster a card that a farm was taken off got work again after its run stopped: %s' % (off(),)
    (run / 'stop.flag').unlink()
    print('C-B ok: on a cluster a card that a farm was taken off stays off after its run has stopped, as the reference (%d rounds)' % rounds[0], flush=True)
    print('port_PR2_cards (cluster) ok')
    sys.exit(0)
assert off() == ([0, 1], {1: 3}, {0: run, 1: other}), off()
for i in range(3):
    again()
assert off() == ([0, 1], {1: 3}, {0: run, 1: other}), 'a card came back while the run of its farm goes on: %s' % (off(),)
print('B1 ok: a worker that ended with 3, and one that ended three times with an error: both cards are off, and stay off while their runs go on', flush=True)

for flag in ('stop.flag', 'failed.flag', 'blocked.json'):
    (run / flag).write_text('{}\n' if flag.endswith('.json') else 'by the test\n')
    again()
    assert off() == ([1], {1: 3}, {1: other}), 'the run has %s and its card did not come back at the next round (or the other card did): %s' % (flag, off())
    (run / flag).unlink()
    ended_worker(0, run, 3)                         # ... and it is taken off again while the run goes on
    again()
    assert off() == ([0, 1], {1: 3}, {0: run, 1: other}), (flag, off())
print('B2 ok: once its run has stopped, has failed or waits for a person, a card that the farm was taken off gets work again at the next round (each of the three)', flush=True)

(run / 'stop.flag').write_text('by the test\n')
again()
assert off() == ([1], {1: 3}, {1: other}), off()
(other / 'failed.flag').write_text('by the test\n')
again()
assert off() == ([], {}, {}), 'the other run has failed: its card comes back and its count of errors is gone: %s' % (off(),)
(run / 'stop.flag').unlink()
print('B3 ok: a card that was taken off for another run stays off until THAT run has ended; then its count of errors is gone too (%d rounds in all)' % rounds[0], flush=True)

# ---- C. the same on a cluster
p = subprocess.run([sys.executable, __file__, str(tree), 'cluster'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=300,
                   env={k: v for k, v in os.environ.items() if k != 'C2V_SITE'} if SITE0 is None else dict(os.environ, C2V_SITE=SITE0))
sys.stdout.write(p.stdout)
assert p.returncode == 0 and all(w in p.stdout for w in ('C-A ok', 'C-B ok', 'port_PR2_cards (cluster) ok')), 'the rows on a cluster: rc %d' % p.returncode
print('C ok: on a site whose backend is `slurm` the tasks are started with the reference\'s values and no card is forgiven', flush=True)


# ---- D. a whole session inside the lifetime of each of four farm workers (local only)
class Controlled:
    DEVNULL, STDOUT = subprocess.DEVNULL, subprocess.STDOUT

    class Popen:
        def __init__(self, cmd, env=None, **kw):
            self.rc = None
            self.cmd = list(cmd)
            if env is not None:                     # launch() passes env, farm_workers() sets the mask in the command
                started.append((self.cmd, {'CUDA_VISIBLE_DEVICES': env.get('CUDA_VISIBLE_DEVICES')}))

        def poll(self):
            return self.rc


def overlap():
    workers, running = ag['workers'], ag['running']
    assert (ag['RENDERS'], ag['MAXSESS'], ag['n_cpu']) == (4, 4, 0)
    for folder in ('workers', 'logs'):
        (run / 'farm' / folder).mkdir(parents=True, exist_ok=True)
    ag['farm_workers']()
    live = {g: w['proc'] for g, w in workers.items()}
    assert set(live) == {0, 1, 2, 3} and len(set(live.values())) == 4, live
    for g, proc in live.items():
        cmd = proc.cmd
        i = cmd.index('CUDA_VISIBLE_DEVICES')
        assert cmd[i - 1:i + 2] == ['--setenv', 'CUDA_VISIBLE_DEVICES', UUID[g]], (g, cmd)

    def check_workers():
        assert {g: w['proc'] for g, w in workers.items()} == live, 'a worker disappeared or was replaced'
        for g, proc in live.items():
            assert proc.poll() is None and ag['load'](g) == ag['MAXPG'] and not ag['on_gpu'][g], g

    def finish(*names):
        rows = [running[str(run), n] for n in names]
        for r in rows:
            assert r['proc'].poll() is None
            r['proc'].rc = 0
        ag['reap']()
        for name, r in zip(names, rows):
            rec = lib.read_json(run / 'q/done' / (name + '.json'))
            assert rec and rec['rc'] == 0 and rec['kind'] == r['task']['kind'] and rec['gpus'] == r['gpus'], (name, rec)
            assert rec['start'] is not None and rec['end'] is not None and rec['tries'] == 1, (name, rec)
            assert rec['generation'] == r['work'].name and (str(run), name) not in running, (name, rec)
            assert not (run / 'q/run' / r['file']).exists(), name
        check_workers()

    check_workers()
    models = ['judge%d' % i for i in range(5)]
    for name in models[:4]:
        queue(name, 0, session=True)
    fifth = queue(models[4], 0, session=True)
    pair = queue('gpu_pair', 2)
    gpu = queue('gpu_session', 1, session=True)

    def claim_busy(names, *waiting):
        ag['reap']()
        ag['claim']()
        ag['farm_workers']()
        check_workers()
        assert set(running) == {(str(run), n) for n in names} and ag['n_cpu'] == len(names), (list(running), ag['n_cpu'])
        assert set(todo.iterdir()) == {pair, gpu, *waiting}, sorted(os.listdir(todo))
        for name in names:
            r = running[str(run), name]
            assert r['task']['kind'] in hold.KINDS and r['proc'].poll() is None and seen(name) == ('-1', []), name

    # On one machine there is no CPU-only node to wait for. Give all five
    # sessions age zero, even on a busy test host.
    stamp = time.time()
    for name in models:
        os.utime(todo / ('c_' + name + '.json'), (stamp, stamp))
    with patch.object(time, 'time', return_value=stamp):
        claim_busy(models[:4], fifth)
    claim_busy(models[:4], fifth)                  # another poll cannot slip a fifth session in
    finish(models[0])
    claim_busy(models[1:])                         # exactly the freed session slot is filled
    finish(*models[1:])
    claim_busy([])                                 # even with every session slot free both GPU tasks still wait

    ag['farm_with_work'] = lambda: None            # no more chunks to take, but the workers still hold their cards
    claim_busy([])

    def release_card(g):
        live.pop(g).rc = 0
        ag['farm_workers']()
        ag['claim']()
        check_workers()

    release_card(2)
    assert seen('gpu_session') == (UUID[2], [2]) and set(todo.iterdir()) == {pair}
    assert running[str(run), 'gpu_session']['task']['kind'] in hold.KINDS and ag['on_gpu'][2] == {(str(run), 'gpu_session')}
    finish('gpu_session')
    ag['claim']()
    assert not running and pair.exists(), 'one free card cannot seat a two-card task'
    release_card(0)
    mask, cards = seen('gpu_pair')
    assert sorted(cards) == [0, 2] and mask == want(cards) and not list(todo.iterdir()), (mask, cards)
    assert all(ag['on_gpu'][g] == {(str(run), 'gpu_pair')} for g in cards)
    finish('gpu_pair')
    release_card(1)
    release_card(3)
    assert not workers and not running and not any(ag['on_gpu'].values()) and not list((run / 'q/run').iterdir())


# As in port_PR2_slots, supply the farm and its forecast. No host driver or device files are needed for masks.
with patch.dict(ag, subprocess=Controlled(), farm_with_work=lambda: run / 'farm', sessions_to_come=lambda: False, MAXCPU=10), \
        patch.object(machine, 'fence', return_value=[]):
    overlap()
print('D ok: five GPU-less sessions finished under the same four workers, four at a time. GPU work waited for one and two cards', flush=True)
print('port_PR2_cards ok')
