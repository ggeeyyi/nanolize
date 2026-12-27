# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The node agent on one local machine (node/agent.py, the branches of the backend `local`): which cards it has,
how many sessions and renders run at once, who gets a card to itself, and what the record of a render says of the
card's memory. No GPU here: the facts of the machine are written by the test (two cards of 24 GB), the tasks are
task files, and launch() seats a task without starting it.

1. The start. The worker has the cards POOL/machine.json names and no other, and its limits from there
   (`local.seats_per_gpu`, `local.sessions`, `local.renders`). It measures nothing: without the file it stops with
   the reason. A plumbing test (PILOT_FAKE with PILOT_TEST_GPUS) has pretend cards and needs no file.
2. Two controls. Model sessions are bounded on the whole machine, with or without a GPU (`local.sessions`); a
   code task is not a session and is not held back by that limit; sessions share a card up to
   `local.seats_per_gpu`. When a session ends the next one is taken.
3. A card to itself. A task that asks for a GPU of its own never shares one on `local`, however long it has
   waited (on a cluster it takes the emptiest card after 90 s). While it waits no other task is seated on a GPU,
   and tasks without a GPU go on. When a card is empty it gets that card.
4. A task that asks for more GPUs at once than the machine has ends at once, with the reason.
5. Farm workers: at most `local.renders` at once; none is started while a task waits for a card of its own; the
   worker gets its card by UUID, and its sandbox gets a new /dev with the driver's files that exist and the device
   file of its card only (machine.fence; the driver's folder and files are stand-ins here). Its command ends
   with the word `--local`: it renders only for a run whose stamp says `local` (port_PR2_worker, part F).
6. Memory. The record of a code task with a GPU says what the card held (`gpu_mem`, from the node's log of
   nvidia-smi). A task that failed while its own output says the card ran out of memory carries the receipt
   `gpu_memory_short` with the card's size and what was free; one that failed for another reason does not, and
   neither does a session or a task without a GPU. A task that was short while the card could be shared goes back
   to the queue once, with the card to itself (`excl`, `alone`): the same command. One that had the card to
   itself is not sent back.

How the local run of this test is made: by pool/mkrun.py itself (tests/more/_port_PR2.py, made_local), on the
fixture's own run folder, before its first row, under the site file of a local machine. Its stamp is
mkrun's where this tree's mkrun writes one, else siteconf.stamp() of the config mkrun wrote; the test writes no
key into the config. Which of the two it is is ASSERTED by the helper (stamp_by: where this
tree's mkrun.py names the stamp it writes, the test lays none); the line "the run ..." says it."""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

os.environ['PILOT_NODE_NAME'] = 'nodeA-101'
for k in ('PILOT_NO_HOST', 'PILOT_FARM_ONLY', 'PILOT_FAKE', 'PILOT_TEST_GPUS', 'PILOT_MAXSESS', 'PILOT_RENDERS', 'PILOT_MAXPG', 'PILOT_PACK'):
    os.environ.pop(k, None)
tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _port_PR2 as P  # noqa: E402
P.local_site(tree, gpus=[0, 1], sessions=2, seats_per_gpu=2, renders=1)
sys.path.insert(0, str(tree / 'tests' / 'core'))
from fixture import *  # noqa: E402,F401,F403
import c2vtree  # noqa: E402,F401
import hold  # noqa: E402
import machine  # noqa: E402

MADE = P.made_local(tree, run, pinned=True)         # the run of this test is a run of one local machine, as pool/mkrun.py makes one
print('the run of this test is ' + MADE, flush=True)
(root / 'runs.txt').write_text(str(run) + '\n')     # registered once it is made (`mkrun.py --hold`: the one who made the run appends it)
FACTS = P.facts(2, sessions=2, seats_per_gpu=2, renders=1)
todo = run / 'q' / 'todo'


def task(name, kind='cmd', ngpu=1, age=100, **more):
    """A task file that has been in the queue for `age` seconds."""
    now = time.time()
    t = dict(name=name, kind=kind, ngpu=ngpu, question='q-' + name, dir=str(run / 's' / name), born=now - age, deadline=now + 3600, hard=now + 3630,
             minutes=60 + age / 60, grace=30, **more)
    p = todo / (('g_' if ngpu else 'c_') + name + '.json')
    write(p, t)
    os.utime(p, (now - age, now - age))
    return t


def claim():
    hold._cache.clear()
    ag['taken'].clear()
    ag['claim']()
    return [(t['name'], g) for t, g in ag['taken']]


def left():
    return sorted(n.split('_', 1)[1][:-5] for n in os.listdir(todo))


# ---- 1. the start
try:
    P.agent(tree, root)
    raise AssertionError('a worker started on a machine that was not measured')
except machine.MachineError as exc:
    assert 'was not measured' in str(exc) and 'machine.json' in str(exc), exc
os.environ.update(PILOT_FAKE='1', PILOT_TEST_GPUS='4')
fake = P.agent(tree, root)
assert fake['GPUS'] == [0, 1, 2, 3] and fake['MACHINE'] is None and not fake['local_masks']() and fake['LOCAL']
for k in ('PILOT_FAKE', 'PILOT_TEST_GPUS'):
    del os.environ[k]
machine.write(root, FACTS)
ag = P.agent(tree, root)
ag['start_slot'] = lambda: True                   # the spacing of session starts over a pool is not the subject here
assert ag['GPUS'] == [0, 1] and (ag['MAXPG'], ag['PACK'], ag['MAXSESS'], ag['RENDERS']) == (2, 2, 2, 1), (ag['MAXPG'], ag['PACK'], ag['MAXSESS'], ag['RENDERS'])
assert ag['local_masks']() and ag['MACHINE'] == json.loads(json.dumps(FACTS))
print('1 ok: the cards and the limits come from POOL/machine.json', flush=True)

# ---- 2. sessions at once, and code tasks beside them
seats = lambda: {g: len(v) for g, v in ag['on_gpu'].items()}
for n in ('s1', 's2', 's3'):
    task(n, kind='codex')
task('judge', kind='codex', ngpu=0)
task('render')
got = claim()
assert [n for n, g in got] == ['judge', 'render', 's1'] and left() == ['s2', 's3'], (got, left())
assert claim() == [] and left() == ['s2', 's3'], 'a third session was started beside two (one of them without a GPU)'
P.leave(ag, 's1')
assert [n for n, g in claim()] == ['s2'] and left() == ['s3'], 'one session ended: one more is taken'
P.leave(ag, 'judge')
assert [n for n, g in claim()] == ['s3'] and left() == []
assert sum(seats().values()) == 3 and max(seats().values()) <= 2, seats()
# a card has `local.seats_per_gpu` seats, whatever the limit on sessions is
ag['MAXSESS'] = 0
for n in ('s4', 's5'):
    task(n, kind='codex')
assert [n for n, g in claim()] == ['s4'] and left() == ['s5'] and seats() == {0: 2, 1: 2}, (seats(), left())
ag['MAXSESS'] = 2
for n in ('render', 's2', 's3', 's4'):
    P.leave(ag, n)
(todo / 'g_s5.json').unlink()
print('2 ok: at most two sessions at once on the machine, a code task is not counted, a card has two seats', flush=True)

# ---- 3. a card to itself
task('sess', kind='codex')
got = claim()
task('render')
got += claim()
assert sorted(g[0] for n, g in got) == [0, 1] and seats() == {0: 1, 1: 1}, 'a session on one card, a render on the other: %s' % got
on = dict((n, g[0]) for n, g in got)
task('a_own', age=500, excl=True, clock='start')
task('b_other', age=500)
task('cpu', ngpu=0, age=500)
got = claim()
assert got == [('cpu', [])] and left() == ['a_own', 'b_other'], 'a task that wants a card to itself shared one, or held up a task without a GPU: %s' % got
assert time.time() - ag['EXCL_WAIT'][0] < 5
P.leave(ag, 'sess')
got = claim()
assert got == [('a_own', [on['sess']])] and on['sess'] in ag['excl'] and left() == ['b_other'], got
assert ag['load'](on['sess']) == ag['MAXPG'], 'a card that is held alone has no seat left'
ag['EXCL_WAIT'][0] = time.time() - 31              # half a minute later
got = claim()
assert got == [('b_other', [on['render']])] and left() == [], 'the other task shares the card of the render, never the card that is held alone: %s' % got
for n in ('a_own', 'b_other', 'render', 'cpu'):
    P.leave(ag, n)
assert not ag['running'] and not ag['excl'] and all(not v for v in ag['on_gpu'].values())
print('3 ok: a card to itself is never shared, and it is not starved', flush=True)

# ---- 4. more GPUs than the machine has
task('four', ngpu=4)
assert claim() == [] and left() == []
rec = lib.read_json(run / 'q/done/four.json')
assert rec['lost'] and rec['rc'] == -15 and 'asks for 4 GPUs at once and this machine has 2' in rec['error'], rec
print('4 ok: a task that can never start here ends at once with the reason', flush=True)

# ---- 5. farm workers
farm = run / 'farm'
for d in ('workers', 'logs', 'todo', 'bad'):
    (farm / d).mkdir(parents=True)
started = []


class Proc:
    pid = 1

    def poll(self):
        return None


class Sub:
    """subprocess, but Popen starts nothing and keeps the command."""

    def __getattr__(self, name):
        return getattr(subprocess, name)

    def Popen(self, cmd, **kw):
        started.append(cmd)
        return Proc()


ag['subprocess'] = Sub()
ag['farm_with_work'] = lambda: farm
ag['sessions_to_come'] = lambda: False
dev = Path(tempfile.mkdtemp(prefix='port_PR2_slots-'))          # a driver's folder and device files that this test makes: two cards, one file of the driver's own
for i in (0, 1):
    (dev / 'proc' / str(i)).mkdir(parents=True)
    (dev / 'proc' / str(i) / 'information').write_text('GPU UUID: \t %s\nDevice Minor: \t %d\n' % (P.uuid(i), 240 + i))
    (dev / ('card%d' % (240 + i))).write_text('')
(dev / 'ctl').write_text('')
machine.driver_files()                                  # the machine is asked, once a process: what this test sets from here on stays
real = machine.PROC, machine.DEV, machine.DEV_OWN
machine.PROC, machine.DEV, machine.DEV_OWN = str(dev / 'proc'), str(dev / 'card%d'), (str(dev / 'ctl'), str(dev / 'absent'))
ctl, card = str(dev / 'ctl'), lambda g: str(dev / ('card%d' % (240 + g)))
ag['EXCL_WAIT'][0] = time.time()
ag['farm_workers']()
assert started == [], 'a farm worker was started while a task waits for a card of its own'
ag['EXCL_WAIT'][0] = 0.0
ag['farm_workers']()
ag['farm_workers']()
assert len(started) == 1 and len(ag['workers']) == 1, '`local.renders` is 1 and two GPUs are empty: %d workers' % len(started)
cmd = started[0]
g = list(ag['workers'])[0]
assert cmd[cmd.index('CUDA_VISIBLE_DEVICES') + 1] == P.uuid(g), 'the worker is given its card by UUID'
i = cmd.index('--dev')
assert cmd[i - 3:i + 2] == ['--dev-bind', '/dev', '/dev', '--dev', '/dev'], cmd[i - 3:i + 8]
assert cmd[i + 2:i + 8] == ['--dev-bind', ctl, ctl, '--dev-bind', card(g), card(g)] and cmd[i + 8] != '--dev-bind', cmd[i - 3:i + 10]
assert str(dev / 'absent') not in cmd and card(1 - g) not in cmd, 'only device files that exist are shown, and no card but its own'
assert ag['workers'][g]['began'] <= time.time()
assert cmd[-1] == '--local' and cmd.count('--local') == 1, 'the farm worker is told that the worker of one local machine started it: %s' % cmd[-4:]
plain = ag['local_farm_cmd'](['bwrap', '--dev-bind', '/dev', '/dev', '--setenv', 'CUDA_VISIBLE_DEVICES', '1', 'blender', '-b'], 1)
assert plain == ['bwrap', '--dev-bind', '/dev', '/dev', '--dev', '/dev', '--dev-bind', ctl, ctl, '--dev-bind', card(1), card(1), '--setenv', 'CUDA_VISIBLE_DEVICES', P.uuid(1),
                 'blender', '-b', '--local'], plain
machine.PROC = str(dev / 'no-such-folder')           # a machine without the driver's folder: the command gets the UUID and no new /dev
bare = ag['local_farm_cmd'](['bwrap', '--dev-bind', '/dev', '/dev', '--setenv', 'CUDA_VISIBLE_DEVICES', '1', 'blender', '-b'], 1)
assert bare == ['bwrap', '--dev-bind', '/dev', '/dev', '--setenv', 'CUDA_VISIBLE_DEVICES', P.uuid(1), 'blender', '-b', '--local'], bare
machine.PROC, machine.DEV, machine.DEV_OWN = real
ag['workers'].clear()
ag['subprocess'] = subprocess
print('5 ok: farm workers', flush=True)

# ---- 6. memory
(root / 'usage').mkdir(exist_ok=True)
t0 = float(int(time.time())) - 100
stamp = lambda t: time.strftime('%Y/%m/%d %H:%M:%S', time.localtime(t)) + '.123'
rows = [(t0 - 20, 0, 4000), (t0 - 20, 1, 9000), (t0 - 10, 0, 4100), (t0 - 10, 1, 9000), (t0, 0, 4200), (t0 + 10, 0, 23900), (t0 + 10, 1, 9100),
        (t0 + 20, 0, 24400), (t0 + 30, 0, 4100), (t0 + 60, 0, 30000)]
(root / 'usage' / 'nodeA-101.csv').write_text(''.join('%s, %d, 37 %%, %d MiB\n' % (stamp(t), c, mb) for t, c, mb in rows))
assert ag['local_usage']([0], t0, t0 + 25) == (4200, 24400) and ag['local_usage']([1], t0, t0 + 25) == (9000, 9100)
assert ag['local_usage']([0], t0 - 5000, t0 - 4000) == (None, None)
OOM = 'Fra:3 Mem:9000.00M | Sample 0/2048\nError: Out of memory in CUDA queue enqueue (integrator_shade_surface)\nBlender quit\n'


def ran(name, said, where='log', kind='cmd', gpus=(0,), rc=1, **more):
    """A task that this node ran from t0 to t0 + 25 and what it wrote: (record so far, the node's entry of it)."""
    d = run / 's' / name
    (d / 'log').mkdir(parents=True, exist_ok=True)
    (d / 'gen' / 'out').mkdir(parents=True, exist_ok=True)
    (d / 'log' / 'out.txt').write_text(said if where == 'log' else 'the command failed\n')
    (d / 'gen' / 'out' / 'build.log').write_text(said if where == 'build' else 'Blender 4.5\n')
    t = dict(name=name, kind=kind, ngpu=len(gpus), question='q-' + name, dir=str(d), born=t0 - 5, deadline=time.time() + 600, hard=time.time() + 630,
             minutes=20, grace=30, cmd='render', **more)
    return dict(rc=rc, end=t0 + 25), dict(task=t, gpus=list(gpus), start=t0, suffix='', work=d / 'gen', run=run, file='g_%s.json@nodeA-101' % name, proof=None)


for where in ('log', 'build'):
    rec, r = ran('short_' + where, OOM, where)
    ag['local_short'](rec, r)
    assert rec['gpu_mem'] == dict(total_mb=24564, peak_mb=24400, free_mb=24564 - 4200, card='TEST CARD 24GB', alone=False), rec
    f = rec['failure']
    assert (f['step'], f['limit'], f['measured'], f['allowed'], f['unit']) == ('task', machine.WORD, 24564 - 4200, 24564, 'MiB'), f
    assert f['said'] == 'Error: Out of memory in CUDA queue enqueue (integrator_shade_surface)', f
rec, r = ran('alone', OOM, excl=True)
ag['local_short'](rec, r)
assert rec['gpu_mem']['alone'] is True and rec['failure']['limit'] == machine.WORD
rec, r = ran('other', 'Traceback\nKeyError: the camera\n')
rec['failure'] = dict(step='build', limit='x')
ag['local_short'](rec, r)
assert rec['failure'] == dict(step='build', limit='x') and rec['gpu_mem'] == dict(total_mb=24564, peak_mb=24400, free_mb=24564 - 4200), rec
rec, r = ran('fine', OOM, rc=0)
ag['local_short'](rec, r)
assert 'failure' not in rec and rec['gpu_mem']['peak_mb'] == 24400, 'a task that ended well is not reported short, whatever a line of its log says'
for kind, gpus in (('codex', (0,)), ('cmd', ())):
    rec, r = ran('not_' + kind, OOM, kind=kind, gpus=gpus)
    ag['local_short'](rec, r)
    assert rec == dict(rc=1, end=t0 + 25), rec

# once more, with the card to itself
rec, r = ran('twice', OOM)
write(run / 'tasks' / 'twice.json', r['task'])
claim_file = run / 'q/run' / r['file']
write(claim_file, r['task'])
r['claim_stat'] = claim_file.stat()
key = (str(run), 'twice')
ag['running'][key] = r
ag['on_gpu'][0].add(key)
assert ag['local_alone'](key, r) is True
back = lib.read_json(todo / 'g_twice.json')
assert back['excl'] is True and back['alone'] is True and back['attempt'] == 1 and back['cmd'] == 'render' and abs(back['back'] - time.time()) < 5, back
assert back['question'] == r['task']['question'] and back['minutes'] == 20 and not claim_file.exists() and key not in ag['running'] and not ag['on_gpu'][0]
assert not (run / 'q/done/twice.json').exists(), 'the first attempt is not reported: the task is not over'
got = claim()
assert got == [('twice', [0])] or got == [('twice', [1])], got
again = ag['running'][key]
assert ag['local_alone'](key, dict(again, work=r['work'])) is False, 'a task that had the card to itself is not sent back a second time'
P.leave(ag, 'twice')
rec, r = ran('plain', 'Traceback\nKeyError: the camera\n')
assert ag['local_alone']((str(run), 'plain'), r) is False
rec, r = ran('sess', OOM, kind='codex')
assert ag['local_alone']((str(run), 'sess'), r) is False

# the log has a line for EVERY card of the machine, and the site may name few of them: what a card held when a task
# began, and its early peak, are found however many cards write to the log and however long the task ran.
# Card c holds 3000 + 100 c MiB and a little more every 10 s; 10 s into the task it holds 20000 + c, once.
many = []
for cards_in_log, named, seconds in ((2, [0, 1], 100), (1, [0], 3600), (8, [0, 1], 100), (8, [0], 100), (4, [3], 1000), (8, [7], 3600), (16, [3, 12], 3600),
                                     (64, [63], 600)):
    began = float(int(time.time())) - seconds
    (root / 'usage' / 'nodeA-101.csv').write_text(''.join(
        '%s, %d, 37 %%, %d MiB\n' % (stamp(began + s), c, 20000 + c if s == 10 else 3000 + 100 * c + s // 10 % 50)
        for s in range(-40, seconds + 1, 10) for c in range(cards_in_log)))
    ag['GPUS'] = list(named)                             # the cards the site names
    got = ag['local_usage'](named, began, began + seconds)
    ag['GPUS'] = [0, 1]
    assert got == (3000 + 100 * max(named), 20000 + max(named)), (
        'the log has %d cards, the site names %s, the task ran %d s: (in use when it began, the most in use) is read as %s; the log says %s'
        % (cards_in_log, named, seconds, got, (3000 + 100 * max(named), 20000 + max(named))))
    many.append('%d/%d' % (cards_in_log, len(named)))
print('6 ok: the memory of a card is read from a log of %s cards (in the log / named by the site)' % ', '.join(many), flush=True)
print('port_PR2_slots ok')
