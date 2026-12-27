# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The keys of one local machine are read on the backend `local` and nowhere else, and without them every program
is as it was (siteconf.py LOCAL, pool/supply.py KINDS, pool/mkrun.py, node/agent.py, node/box.sh, sched.py).

A. The site file as it is (no `backend`: the cluster). The supply's table of kinds is the program's own (GPUs and
   limits per kind); the node agent has no machine, no limit on sessions or renders, a task that wants a card to
   itself takes the emptiest card after 90 s, a task that asks for more GPUs than this node has stays in the
   queue for another node, a farm worker gets its card by index, in the sandbox as it was;
   the scheduler writes no frame_seconds.json; mkrun does not look at `pilot_probe_gpu`. node/machine.py is not
   even loaded by any of them.
B. The keys. `local.gpus` and the other keys of the group are refused in a site file that does not say
   `backend: "local"`, and accepted in one that does.
C. A site file of one local machine with two cards (sessions 2, seats 2, renders 1).
   1. The supply: every kind is the whole machine (2 GPUs) with the worker's limits as PILOT_* variables; the
      request and the minutes of a kind stay the site's.
   2. mkrun refuses a config whose `pilot_probe_gpu` asks for more GPUs at once than the site names; it refuses a
      run on a machine whose speed was not measured when frame seconds are to be stretched, and takes it when the
      site keeps the reference seconds; a run of a measured pool keeps the facts (RUN/machine.json); a pool that
      was not measured yet still gets its run, without the file (the scheduler takes the facts at its start).
   3. The sandbox (node/box.sh, with a stand-in for bubblewrap that prints its arguments). On a node without the
      NVIDIA driver's folder the arguments are the cluster's. On a node with it: a new /dev, the driver's files,
      and the device file of a card only when CUDA_VISIBLE_DEVICES names that card by UUID; an index or -1 shows
      no card. On the cluster's site file a UUID changes nothing."""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

os.environ['PILOT_NODE_NAME'] = 'nodeA-101'
for k in ('PILOT_NO_HOST', 'PILOT_FARM_ONLY', 'PILOT_MAXSESS', 'PILOT_RENDERS', 'PILOT_MAXPG', 'PILOT_PACK', 'CUDA_VISIBLE_DEVICES'):
    os.environ.pop(k, None)
os.environ.update(PILOT_FAKE='1', PILOT_TEST_GPUS='2')
tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _port_PR2 as P  # noqa: E402
sys.path.insert(0, str(tree / 'tests' / 'core'))
from fixture import *  # noqa: E402,F401,F403
import c2vtree  # noqa: E402,F401
import hold  # noqa: E402
import siteconf  # noqa: E402
import supply  # noqa: E402

CLUSTER = Path(os.environ.get('C2V_SITE') or tree / 'site.json')
tmp = Path(tempfile.mkdtemp(prefix='port_PR2_site-'))
(root / 'runs.txt').write_text(str(run) + '\n')
todo = run / 'q' / 'todo'


def task(name, kind='cmd', ngpu=1, age=100, **more):
    now = time.time()
    t = dict(name=name, kind=kind, ngpu=ngpu, question='q-' + name, dir=str(run / 's' / name), born=now - age, deadline=now + 3600, hard=now + 3630,
             minutes=60 + age / 60, grace=30, **more)
    p = todo / (('g_' if ngpu else 'c_') + name + '.json')
    write(p, t)
    os.utime(p, (now - age, now - age))
    return t


def claim(ag):
    hold._cache.clear()
    ag['taken'].clear()
    ag['claim']()
    return [(t['name'], g) for t, g in ag['taken']]


class Proc:
    pid = 1

    def poll(self):
        return None


class Sub:
    """subprocess, but Popen starts nothing and keeps the command."""

    def __init__(self):
        self.started = []

    def __getattr__(self, name):
        return getattr(subprocess, name)

    def Popen(self, cmd, **kw):
        self.started.append(cmd)
        return Proc()


# ---- A. the cluster's site file: as it was
assert siteconf.site().backend == 'slurm' and not hold.local_run(run)
for name, (request, minutes, gpus, env) in supply.KINDS.items():
    want = {'PILOT_FARM_ONLY': '1'} if name.startswith('farm') else {'PILOT_MAXCPU': '30', 'PILOT_MAXCLAUDE': '10'} if name == 'cpu' else {}
    assert (request, minutes) == siteconf.site().kinds[name] and gpus == supply._GPUS[name] and env == want, (name, gpus, env)
ag = P.agent(tree, root)
assert not ag['LOCAL'] and ag['GPUS'] == [0, 1] and ag['MACHINE'] is None and (ag['MAXSESS'], ag['RENDERS'], ag['MAXPG'], ag['PACK']) == (0, 0, 6, 4)
for n in ('s1', 's2', 's3'):
    task(n, kind='codex')
got = claim(ag)
assert [n for n, g in got] == ['s1', 's2', 's3'], 'three sessions at once, as before: %s' % got
task('render')
card = claim(ag)[0][1]
task('four', ngpu=4)
task('own', age=500, excl=True, clock='start')
got = claim(ag)
assert got == [('own', card)], 'on a cluster a task that wants a card to itself takes the emptiest one after 90 s: %s' % got
assert ag['EXCL_WAIT'] == [0.0] and os.listdir(todo) == ['g_four.json'] and not (run / 'q/done/four.json').exists(), 'a task for a larger node stays in the queue'
(todo / 'g_four.json').unlink()
for n in ('s1', 's2', 's3', 'render', 'own'):
    P.leave(ag, n)
assert not (run / 'queued.jsonl').exists()
farm = run / 'farm'
for d in ('workers', 'logs', 'todo', 'bad'):
    (farm / d).mkdir(parents=True)
sub = ag['subprocess'] = Sub()
ag['farm_with_work'] = lambda: farm
ag['sessions_to_come'] = lambda: False
ag['farm_workers']()
assert len(sub.started) == 2, 'a farm worker on each empty GPU'
for g, cmd in enumerate(sub.started):
    assert cmd[cmd.index('CUDA_VISIBLE_DEVICES') + 1] == str(g) and '--dev' not in cmd, cmd
    assert 'began' not in ag['workers'][g]
ag['workers'].clear()
s = module('sched')
assert not (run / 'frame_seconds.json').exists() and s.CFG['view_s'] == 1 and not (run / 'machine.json').exists()
assert 'machine' not in sys.modules, 'node/machine.py was loaded on a site that is not local'
print('A ok: on the cluster\'s site file nothing of the local machine is entered', flush=True)


def site_file(name, data):
    p = tmp / name
    p.write_text(json.dumps(data))
    return p


# ---- B. the keys
base = json.loads(CLUSTER.read_text())
try:
    siteconf.read(site_file('half.json', dict(base, local=dict(gpus=[0], sessions=2))))
    raise AssertionError('the group `local` was taken in a site file that does not say backend local')
except siteconf.SiteError as exc:
    assert '`local.gpus` is no site key' in str(exc) and '`local.sessions` is no site key' in str(exc), exc
keep = os.environ.get('C2V_SITE')
LOCAL = P.local_site(tree, gpus=[0, 1], sessions=2, seats_per_gpu=2, renders=1)
if keep is None:
    del os.environ['C2V_SITE']
else:
    os.environ['C2V_SITE'] = keep
flat = siteconf.read(LOCAL)
assert flat['backend'] == 'local' and flat['local.gpus'] == [0, 1] and (flat['local.sessions'], flat['local.seats_per_gpu'], flat['local.renders']) == (2, 2, 1)
siteconf.read(site_file('mode.json', dict(json.loads(LOCAL.read_text()), local=dict(json.loads(LOCAL.read_text())['local'], frame_seconds='reference'))))
print('B ok: the keys of the group `local` belong to the backend local', flush=True)


# ---- C. one local machine
def py(code, *args, site=LOCAL, **env):
    e = dict(os.environ, C2V_SITE=str(site), **env)
    p = subprocess.run([sys.executable, '-B', '-c', 'import sys\nsys.path.insert(0, %r)\nimport c2vtree\n%s' % (str(tree), code), *map(str, args)],
                       env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=300)
    return p.returncode, p.stdout


# 1. the supply
rc, out = py('import json, supply\nprint(json.dumps({k: list(v) for k, v in supply.KINDS.items()}))')
assert rc == 0, out[-2000:]
kinds = json.loads(out.strip().split('\n')[-1])
assert set(kinds) == set(siteconf.KINDS) and len(kinds) == 17
said = flat['slurm.kinds']                          # what the reader of site files says of THIS site file (a tree that holds the launcher gives a local site kinds of its own)
for name, (request, minutes, gpus, env) in kinds.items():
    assert (request, minutes) == (said[name]['request'].strip(), said[name]['minutes']), 'the request and the minutes of a kind stay the site\'s: %s' % name
    assert gpus == 2 and env == dict(PILOT_MAXPG='2', PILOT_PACK='2', PILOT_MAXSESS='2', PILOT_RENDERS='1'), (name, gpus, env)
print('C1 ok: every kind is the whole machine', flush=True)


# 2. mkrun
def mkrun(pool, name, cfg, *opts, site=LOCAL):
    e = dict(os.environ, C2V_SITE=str(site))
    p = subprocess.run([sys.executable, '-B', str(tree / 'pool' / 'mkrun.py'), str(pool), name, '--hold', '--no-auth', '--hi', '1', '--med', '0',
                        '--config', json.dumps(cfg), *opts], env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=600)
    return p.returncode, p.stdout


import machine  # noqa: E402  (from here on the test itself writes facts)
pool = tmp / 'pool'
pool.mkdir()
rc, out = mkrun(pool, 'x', dict(pilot_probe_gpu=4), '--check-config')
assert rc != 0 and '`pilot_probe_gpu` asks for 4 GPUs at once for one task, and this machine has 2' in out, out[-1500:]
rc, out = mkrun(pool, 'x', dict(pilot_probe_gpu=4), '--check-config', site=CLUSTER)
assert rc == 0, 'on the cluster the key is not looked at: %s' % out[-1500:]
rc, out = mkrun(pool, 'x', dict(pilot_probe_gpu=2), '--check-config')
assert rc == 0, out[-1500:]
machine.write(pool, P.facts(2, factor=None))
rc, out = mkrun(pool, 'x', {}, '--check-config')
assert rc != 0 and 'was not measured against the reference card' in out and 'local.frame_seconds' in out, out[-1500:]
machine.write(pool, P.facts(2, factor=None, mode='reference'))
rc, out = mkrun(pool, 'x', {}, '--check-config')
assert rc == 0, out[-1500:]
assert not (pool / 'x').exists()
(pool / 'machine.json').unlink()
rc, out = mkrun(pool, 'early', {})
assert rc == 0 and (pool / 'early' / 'config.json').exists() and not (pool / 'early' / 'machine.json').exists(), out[-1500:]
machine.write(pool, P.facts(2, factor=2.0))
rc, out = mkrun(pool, 'made', {})
assert rc == 0 and machine.read(pool / 'made') == machine.read(pool), out[-1500:]
print('C2 ok: mkrun says at once what this machine cannot do, and a run keeps the facts of its machine', flush=True)

# 3. the sandbox
stub = tmp / 'bwrap'
stub.write_text('#!/bin/bash\nprintf \'%s\\n\' "$@"\n')
stub.chmod(0o755)
for d in ('w', 'h', 'c'):
    (tmp / d).mkdir()


def box(site, cuda, **more):
    data = json.loads(Path(site).read_text())
    data['tools'] = dict(data['tools'], bwrap=str(stub))
    e = dict(os.environ, C2V_SITE=str(site_file('box-%s' % Path(site).parent.name, data)))
    for k in ('CUDA_VISIBLE_DEVICES', 'SITE_BACKEND'):
        e.pop(k, None)
    if cuda is not None:
        e['CUDA_VISIBLE_DEVICES'] = cuda
    e.update(more)
    p = subprocess.run(['bash', str(tree / 'node' / 'box.sh'), str(tmp / 'w'), str(tmp / 'h'), str(tmp / 'c'), 'true'], env=e, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, timeout=120)
    assert p.returncode == 0, p.stdout[-2000:]
    return p.stdout.split('\n')


MADE_UP = 'GPU-0123abcd-0000-1111-2222-333344445555'
there = machine.driver_files() is None                 # whether this node shows a GPU driver's folder (node/machine.py asks the machine; without one no path is known)
cards = lambda args: sorted(a for a in args if there and a.startswith(machine.DEV[:-2]) and a[len(machine.DEV) - 2:].isdigit())      # the device files of cards
was = box(CLUSTER, '-1')
assert '--dev' not in was and not cards(was)
assert [a for a in box(CLUSTER, MADE_UP) if not a.startswith('GPU-')] == [a for a in was if a != '-1'], 'a UUID changed the sandbox on the cluster'
# a variable of the caller is no input: on a site that chose no backend, SITE_BACKEND=local in the environment changes no argument
for value in ('-1', '0', MADE_UP, None):
    assert box(CLUSTER, value, SITE_BACKEND='local') == box(CLUSTER, value), 'SITE_BACKEND=local of the caller changed the sandbox of a site without a backend (CUDA_VISIBLE_DEVICES %r)' % value
known = {u: machine.DEV % m for u, m in sorted(machine._minors().items()) if os.path.exists(machine.DEV % m)}       # the cards this test can see, with their device files
tried = ['-1', '0', None, MADE_UP] + list(known)[:2] + ([','.join(list(known)[:2])] if len(known) > 1 else [])
for value in tried:
    plain, got, fence = box(CLUSTER, value), box(LOCAL, value), machine.fence(value)
    i = next((k for k, (x, y) in enumerate(zip(plain, got)) if x != y), len(plain))
    assert got == plain[:i] + fence + plain[i:], 'on `local` the sandbox is the one of a cluster with machine.fence() added and nothing else (CUDA_VISIBLE_DEVICES %r): %s' % (value, got[i:i + 12])
    assert not fence or (fence[:2] == ['--dev', '/dev'] and i > plain.index('--dev-bind')), 'the new /dev is laid over the one the sandbox shows'
    assert box(LOCAL, value, SITE_BACKEND='slurm') == got, 'a variable of the caller took the fence away'
# when the fence cannot be made the task is not started: a `python3` that fails on the fence's call (-c) and passes every other call on
bad = tmp / 'badpy'
bad.mkdir()
(bad / 'python3').write_text('#!/bin/bash\nfor a in "$@"; do if [ "$a" = -c ]; then echo "stand-in: no python for the fence" >&2; exit 3; fi; done\nexec %s "$@"\n' % sys.executable)
(bad / 'python3').chmod(0o755)
data = json.loads(Path(LOCAL).read_text())
data['tools'] = dict(data['tools'], bwrap=str(stub))
e = dict(os.environ, C2V_SITE=str(site_file('box-refused', data)), PATH='%s:%s' % (bad, os.environ['PATH']), CUDA_VISIBLE_DEVICES=MADE_UP)
p = subprocess.run(['bash', str(tree / 'node' / 'box.sh'), str(tmp / 'w'), str(tmp / 'h'), str(tmp / 'c'), 'true'], env=e, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=120)
assert p.returncode == 78 and p.stdout == '' and 'the fence of the GPUs\' device files could not be made' in p.stderr and 'the task is not started' in p.stderr, (p.returncode, p.stdout[-300:], p.stderr[-600:])
e['C2V_SITE'] = str(site_file('box-not-refused', dict(json.loads(Path(CLUSTER).read_text()), tools=dict(json.loads(Path(CLUSTER).read_text())['tools'], bwrap=str(stub)))))
p = subprocess.run(['bash', str(tree / 'node' / 'box.sh'), str(tmp / 'w'), str(tmp / 'h'), str(tmp / 'c'), 'true'], env=e, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=120)
assert p.returncode == 0 and p.stdout.split('\n') == box(CLUSTER, MADE_UP), 'on a site without a backend the sandbox asks no fence: the same python3 changes nothing there'
if not (there and os.path.isdir(machine.PROC)):
    assert box(LOCAL, '-1') == was, 'a machine without the driver\'s folder is left as it is'
    print('C3 ok (this node has no GPU driver folder: the fence itself is not laid here; port_PR2_machine tests the rule, jobs on GPU nodes the fence)', flush=True)
else:
    for value in ('-1', '0', None, MADE_UP):
        assert '--dev' in box(LOCAL, value) and not cards(box(LOCAL, value)), 'a task that was given no card by UUID has a new /dev and no card in it (%r)' % value
    for u, dev in list(known.items())[:2]:
        assert cards(box(LOCAL, u)) == [dev, dev], 'a task that was given card %s has the device file of that card and of no other: %s' % (u, cards(box(LOCAL, u)))
    if len(known) > 1:
        a, b = list(known)[:2]
        assert cards(box(LOCAL, a + ',' + b)) == sorted([known[a]] * 2 + [known[b]] * 2)
    print('C3 ok: the sandbox shows the cards that were given by UUID and no other (%d cards of this node could be tried)' % min(2, len(known)), flush=True)
print('port_PR2_site ok')
