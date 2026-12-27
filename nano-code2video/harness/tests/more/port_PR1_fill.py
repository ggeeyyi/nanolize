# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A machine is measured, and its GPU cache filled, before the worker of a pool starts (pool/local.py), with real
processes, a stand-in for node/machine.py, no GPU and no model.

A session is given a copy of <blender.gpu_cache>/ComputeCache when it is made and never writes back, so on a new
machine every session that renders would build the render kernels again for itself. On the backend `local` the job
of a pool's worker therefore asks node/machine.py first (machine.refresh(POOL, the site's keys): its first render
builds the kernels into the shared folder) and lets the worker go when that has ended.

The test works on a copy of the programs of this install whose node/machine.py is a stand-in that does what the
module is said to do: it renders (here: sleeps) when the pool has no measurement that fits or the folder is empty,
and keeps what it has otherwise. So the test says the same before and after the real module is in the install.

1. A new machine. While the cache is filled the job is listed RUNNING, its record and `job list` say that the
   machine is being measured and for how long, and the worker has not started. Then the record says `filled`, how
   long it took and how long the first render took, and `job list` says these numbers; the worker starts after
   that and finds the kernels. The filling runs with the job's mark and without a SLURM_* variable; its output is
   in the job's log.
2. The next worker: the cache is there, nothing renders, and the break is closed at the worker's first heartbeat.
3. Another driver: the cache is filled again. A job that is cancelled while it fills never starts its worker; the
   process that filled, and what it had started in a session of its own, are ended; the break stays open.
4. The break is closed at the first heartbeat of the worker, after the filling: the time of the filling is inside it.
5. A machine that cannot be measured starts no worker: the record, the log and `job list` say why; the next order
   is refused with the reason and measures nothing; ten minutes later the machine is measured again. (In every
   row in which a worker must not start, the row waits for the end of the job or for a sign of a worker,
   whichever comes first: a worker that starts is an error by an assertion, at once, and a job that had to be
   killed is an error by its rc. Only a job that is neither let go nor ended is seen by the clock of the wait.)
   5b. A card with too little memory (the measuring render says "ran out of memory"): the sentence is in the
   record, the job's log, `job list` (the end of `tools/launch.sh POOL status`) and, once, in POOL/alarm.log; the
   job ends with rc 0 and `the machine cannot be used`; no worker process. The supply's next orders are refused
   with the sentence; after ten minutes one new measurement, and the same reason is not put in the alarm log
   again. A measurement made since (POOL/machine.json is newer) ends the wait at once.
   5c. The measuring cannot BEGIN, because its process cannot be started: no worker either. The job ends with
   rc 0 and `the machine cannot be used`; no worker process, no line of a worker, no heartbeat; the reason is in
   the record, in the job's log (one line, the supervisor's), in `job list` and, once, in POOL/alarm.log. The
   measurement the pool had, made for another driver, is not written again, and nothing was started that would
   go by it. The next order is refused with the sentence; ten minutes later the same cause starts no worker
   again and puts no line more in the alarm log; a measurement made since ends the wait. (When the order was not
   kept from starting its measuring process, the last line says NOT MADE with the reason. That is said only where
   the link was not taken away or the record says that the measuring began (`filling`, `filled`, `there`); in
   every other case the row asserts, first of all the words of the cause in the record the order answered with.)
   5d. The measuring cannot begin, because the job's log cannot be made or opened (a folder stands where the
   log is to be): no worker either; the record, `job list` and POOL/alarm.log say the reason; the supervisor,
   which has no log to say it in, ends as every supervisor does (no POOL/local/errors.log).
   5e. A stop that comes before the supervisor knows that the measuring cannot begin: the job is a cancelled job,
   as after any stop, not a machine that cannot be used. `how` is `cancelled`; no worker; the record and the
   job's log keep what happened to the measuring; no line in POOL/alarm.log; `job list` does not say that the
   last worker was not started; the next order is not refused. (When the stop was not sent, or the order was not
   kept from starting its measuring process, the last line says NOT MADE with the reason.)
   5f. The folder of the GPU cache cannot be made (a file stands where it is to be; the folder above it is closed
   to writing): the order is refused with the reason. No record of a job is left, no log, nothing is measured, no
   worker starts, no line in POOL/alarm.log; when the folder is there again the next order starts its worker.
   (For a user who can write in a closed folder, as root can, the last line says NOT MADE for the second case.)
   5g. ANOTHER reason is said in POOL/alarm.log right after a first (the last worker could not be used for one
   reason; ten minutes later the machine cannot be used for another). And a stop that comes AFTER the supervisor
   knew that the machine cannot be used does not rename the end: `how` stays `the machine cannot be used`, the job
   is ended KILL_WAIT after the supervisor knew (rc -9: this test holds the job's own process still, so it cannot
   leave by itself), and the next order is refused. (When the job had ended before the stop was sent, the last
   line says NOT MADE.)
   5h. A machine that nobody measured starts no worker. The process that measures answers `filled`, `there` or
   `failed`, never `not made` (that is said before any process starts, for three causes, and nowhere else). Five
   orders that START on such a machine: its node/machine.py cannot be loaded by the process that measures; the
   module measures without a render (no `bench`: nothing built the kernels, the speed is not known), and what it
   wrote is no measurement "since"; the measuring itself raises ImportError, which is not named "could not be
   loaded" and ends with its own words; the same in a pool that was measured EARLIER, for another driver (and, in
   a tree in which a site key names the cards, after the site file was given another card): no worker comes to
   work by the older facts and the older kernels, which stay as they were; node/machine.py is there when the
   supervisor looks and is gone when the process that measures loads it (that process is held at its very start
   by a sitecustomize of this test until the file is renamed away). Each time `failed`, `the machine cannot be
   used`, no worker ever; the reason is in the record, the job's log, POOL/alarm.log and `job list`; the next
   order is refused with the reason and with the moment, ten minutes after the end, at which the machine is
   measured again. (The last line says NOT MADE for the other card in a tree in which no site key names the
   cards, and for the file that is gone where the process was not held.)
6. A test pool (POOL/fake). In an install whose site table has no key `local.gpus` the module is not asked, and
   the record says why (not made in a tree whose supply asks for that key: the last line then says so). 6b. In an install that has the key the test pool is measured as a real pool is, to the end,
   before its worker starts. 6c. On pretended cards (PILOT_TEST_GPUS) it is not measured in either install.
7. `supply.py POOL job stop` ends a job that still fills.
8. A worker that is ordered from INSIDE another job. Until its supervisor lets it go, the worker's own process is a
   copy of the process that ordered it and shows that job's mark (C2V_LOCAL_JOB of the outer job). While the
   worker's cache is filled the outer job's supervisor is killed: the outer job is over, and the worker's process
   carries the mark of a job without a supervisor. The next request of anybody ends what the outer job left (a
   sleep in a session of its own) and leaves the worker's process alone: it is of the family of a job that lives (pool/local.py
   sweep()). The worker then starts when its cache is full, with its own mark.
9. No Slurm command is run; nothing is left."""
import ast
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
tmp = Path(tempfile.mkdtemp(prefix='port_PR1_fill-')).resolve()

# ---------------------------------------------------------------- a copy of the programs, with the stand-in module
inst = tmp / 'install'
inst.mkdir()
groups = ast.literal_eval(re.search(r'^GROUPS = (\(.*\))$', (tree / 'c2vtree.py').read_text(), re.M).group(1))
for f in tree.iterdir():
    if f.is_file():
        shutil.copy(f, inst / f.name)
    elif f.name in groups:                               # the programs: copied, so that node/machine.py can be the stand-in
        shutil.copytree(f, inst / f.name, ignore=shutil.ignore_patterns('__pycache__'))
    elif f.is_dir() and not f.name.startswith(('.', '__')):
        os.symlink(f, inst / f.name)                     # the texts and data of the install (roles, judge, kit, ...): as they are
(inst / 'node' / 'machine.py').write_text('''"""A stand-in for node/machine.py (tests/more/port_PR1_fill.py)."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

if os.environ.get('MADE_MACHINE') == 'noload' and sys.argv[2:4] == ['job', 'fill']:
    import made_up_module_of_no_install             # (the process that measures cannot load this module: it asks for one that no install has)


def refresh(pool, flat):
    f = Path(pool) / 'machine.json'
    cache = Path(os.path.expanduser(flat['blender.gpu_cache'])) / 'ComputeCache'
    driver = os.environ.get('MADE_DRIVER', 'd1')
    print('stand-in machine: job=%s slurm=%s' % (os.environ.get('C2V_LOCAL_JOB'), sorted(k for k in os.environ if k.startswith('SLURM_'))), flush=True)
    gate = os.environ.get('MADE_GATE')
    while gate and not os.path.exists(gate):        # (the test holds the measuring back until it has done something else first)
        time.sleep(0.05)
    if os.environ.get('MADE_MACHINE') == 'broken':
        raise SystemExit('c2v machine: no card of this machine can render (the stand-in says so)')
    if os.environ.get('MADE_MACHINE') == 'oom':
        raise SystemExit('c2v machine: the measuring render on card 0 failed: its output says the card ran out of memory (the stand-in says so)')
    if os.environ.get('MADE_MACHINE') == 'inside':   # (the measuring itself asks for a module that is not there)
        __import__(os.environ.get('MADE_MODULE') or 'made_up_module_of_no_install')
    if os.environ.get('MADE_MACHINE') == 'norender':
        facts = dict(BASE, version=1, at=time.time(), driver=driver, blender='made 4.5', bench=None)
        f.write_text(json.dumps(facts))             # measured (the cards, the limits), and nothing rendered
        return facts
    try:
        had = json.loads(f.read_text())
    except (OSError, ValueError):
        had = None
    if had and had.get('driver') == driver and cache.is_dir() and any(cache.iterdir()):
        return had                                  # a measurement that fits and a cache that is not empty: nothing renders
    cache.mkdir(parents=True, exist_ok=True)
    child = subprocess.Popen(['sleep', '600'], start_new_session=True)      # as Blender: a process in a session of its own
    (Path(pool) / 'render.pid').write_text(str(child.pid))
    t0 = time.time()
    time.sleep(float(os.environ.get('MADE_FILL_S', '3')))                   # the first render builds the kernels
    child.kill()
    child.wait()
    (cache / ('kernel-%s.bin' % driver)).write_text('x')
    facts = dict(BASE, version=1, at=time.time(), driver=driver, blender='made 4.5',
                 bench=dict(id='made', per_sample_s=0.01, first_s=round(time.time() - t0, 2), at=time.time()))
    f.write_text(json.dumps(facts))
    return facts


BASE = {}
''')

sys.path.insert(0, str(inst))
import c2vtree  # noqa: E402,F401
sys.path.insert(0, str(tree / 'tests' / 'more'))
import siteconf  # noqa: E402
import _site_made  # noqa: E402
import _port_PR1  # noqa: E402
import _local_lock  # noqa: E402
LOCK = _local_lock.take('port_PR1_fill')            # one test of the backend `local` at a time on a machine (tests/more/_local_lock.py)

if _port_PR1.cards(siteconf):
    # A tree that knows the cards of a local machine asks more of node/machine.py than refresh(): the supply asks
    # kinds() and worker_env(), a run and a worker read the facts. The stand-in stands in for the measuring alone:
    # the six other answers are the tree's own module's, and what the stand-in writes down as measured is whole
    # facts of a machine with one made-up card (tests/more/_port_PR2.py facts(1)), with the stand-in's driver and render in them.
    import importlib.util  # noqa: E402
    import _port_PR2  # noqa: E402
    spec = importlib.util.spec_from_file_location('machine', tree / 'node' / 'machine.py')
    sys.modules['machine'] = importlib.util.module_from_spec(spec)      # (the helper states its facts with the tree's own module)
    try:
        spec.loader.exec_module(sys.modules['machine'])
        whole = _port_PR2.facts(1)
    finally:
        del sys.modules['machine']                                      # the module of the copy stays the stand-in
    with open(inst / 'node' / 'machine.py', 'a') as f:
        f.write('''
import importlib.util
_spec = importlib.util.spec_from_file_location('machine_of_the_tree', %r)
_tree = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_tree)
kinds, worker_env, wanted, read, stretched, write = _tree.kinds, _tree.worker_env, _tree.wanted, _tree.read, _tree.stretched, _tree.write
BASE = json.loads(%r)
''' % (str(tree / 'node' / 'machine.py'), json.dumps(whole)))
made_path, made = _site_made.write(tmp / 'made', siteconf.KINDS)
state = tmp / 'state'
site = dict(made, backend='local', local=_port_PR1.group(siteconf, state))
del site['slurm']
(tmp / 'local.json').write_text(json.dumps(site))
called = tmp / 'slurm-calls.log'
for name in ('sbatch', 'squeue', 'scancel', 'sacct', 'srun'):
    f = tmp / 'made' / 'bin' / name
    f.write_text('#!/bin/sh\necho "%s $*" >> %s\nexit 127\n' % (name, called))
    f.chmod(0o755)
for k in list(os.environ):
    if k.startswith(('PILOT_', 'SUPPLY_', 'MADE_')):
        del os.environ[k]
os.environ.update({siteconf.ENV: str(tmp / 'local.json'), 'PATH': '%s:%s' % (tmp / 'made' / 'bin', os.environ.get('PATH', '/usr/bin:/bin')),
                   'SLURM_JOB_ID': '424242', 'USER': os.environ.get('USER') or 'person'})
import hold  # noqa: E402
import supply  # noqa: E402
LOADS = 'machine' in sys.modules                    # a tree whose supply loads node/machine.py itself when it starts (it asks it for the cards)
import local  # noqa: E402

assert supply.SITE.backend == 'local' and supply.SIM is None and Path(local.__file__).parent == inst / 'pool' and c2vtree.has('machine.py')
pool = tmp / 'pool'
(pool / 'log').mkdir(parents=True)
cache = tmp / 'made' / 'made-gpu-cache' / 'ComputeCache'
TAG = 'c2v:pool:0a1b2c'


def until(what, test, limit=40.0):
    t = time.time()
    while time.time() - t < limit:
        got = test()
        if got:
            return got
        time.sleep(0.2)
    raise AssertionError('not within %g s: %s' % (limit, what))


def text(p):
    try:
        return Path(p).read_text()
    except OSError:
        return ''


def rec(jid):
    try:
        return json.loads((pool / 'local' / ('job-%s.json' % jid)).read_text())
    except (OSError, ValueError):
        return {}


def fill(jid):
    return (rec(jid).get('cache') or {}).get('fill')


def queue():
    p = supply.slurm(['squeue', '-h', '-u', os.environ['USER'], '-o', '%i|%T|%j|%k'])
    assert p.returncode == 0, p.stderr
    return {x[0]: x[1:] for x in (line.split('|') for line in p.stdout.splitlines()) if len(x) == 4}


def mine():
    """What the queue lists of this test: the jobs of its own `local.state` (the list is the machine's: another test of
    this user may have left a job on it)."""
    ids = {str(j['job']) for j in local.jobs() if j['state'] == str(state)}
    return {k: v for k, v in queue().items() if k in ids}


def marked(jid):
    return [pid for pid in local._procs() if local._mark(pid) == str(jid)]


def alive(pid):
    try:
        return open('/proc/%d/stat' % pid).read().rsplit(')', 1)[1].split()[0] != 'Z'
    except OSError:
        return False


def order(_log=None, **env):
    for k in ('MADE_FILL_S', 'MADE_DRIVER', 'MADE_MACHINE', 'MADE_GATE', 'MADE_MODULE', 'MADE_HOLD'):
        os.environ.pop(k, None)
    os.environ.update(env)
    return supply.slurm(['sbatch', '--parsable', '-A', '', '-p', '', '--gres=gpu:8', '-c', '4', '--mem=5G', '-t', '600', '-J', 'c2v-gpu8', '--comment', TAG,
                         '-o', str(_log or pool / 'log' / 'node-%j.log'), '--export=ALL,PILOT_HOME=%s' % inst, str(node), str(pool), '600'])


def worker(**env):
    p = order(**env)
    assert p.returncode == 0 and p.stdout.strip().isdigit(), (p.returncode, p.stdout, p.stderr)
    return p.stdout.strip(), pool / 'log' / ('node-%s.log' % p.stdout.strip())


def beat(jid):
    try:
        return json.loads((pool / 'nodes' / ('made-%s.json' % jid)).read_text())['t']
    except (OSError, ValueError):
        return None


def cancel(jid):
    if (rec(jid).get('cache') or {}).get('fill') in ('filled', 'there', 'not made'):
        # Its worker was let go. It gives a heartbeat in a later second than its first, and the supervisor reads it:
        # the break this cancel opens then does not touch the break the worker ended (two that touch are one).
        f = until('the first sign of life of the worker of job %s' % jid, lambda: rec(jid).get('first'))
        until('a later heartbeat of job %s' % jid, lambda: (beat(jid) or 0) >= int(f) + 1)
        time.sleep(local.LOOK + 0.3)
    assert supply.slurm(['scancel', jid]).returncode == 0
    until('the end of job %s' % jid, lambda: rec(jid).get('end'))
    until('nothing of job %s to be left' % jid, lambda: not marked(jid), 20)
    until('job %s to be out of the queue' % jid, lambda: jid not in queue(), 20)      # its record has the end a moment before its supervisor is gone;
                                                                                    # until then a request for the next worker is refused ("is still ending")


def jobcmd(*words):
    return subprocess.run([sys.executable, '-B', str(inst / 'pool' / 'supply.py'), str(pool), 'job'] + list(words), capture_output=True, text=True, timeout=200)


# a stand-in for node/head.sh and the agent it execs: it says what the cache holds when it starts
node = tmp / 'node.sh'
node.write_text('''#!/bin/bash
echo "node job=${C2V_LOCAL_JOB:-none} fake=${PILOT_FAKE:-no} cache=$(ls %s | tr '\\n' ' ')"
mkdir -p "$1/nodes"
export BEAT="$1/nodes/made-$C2V_LOCAL_JOB.json"
exec bash -c 'trap "rm -f $BEAT; echo got TERM; exit 0" TERM
              while :; do date "+{\\"t\\": %%s.%%N}" > "$BEAT.tmp"; mv "$BEAT.tmp" "$BEAT"; sleep 1 & wait $!; done'
''' % cache)
# (as node/agent.py: a heartbeat with the time `t`, written whole, and taken away when the agent ends by itself)


def first(jid):
    return until('the first sign of life of the worker of job %s' % jid, lambda: rec(jid).get('first'))


def unstarted_end(jid, log):
    """The end of a job whose worker must NOT start. The row waits for the end of the job or for a sign of a worker
    (its line in the job's log, its heartbeat), whichever comes first: a worker is an error at that moment, by an
    assertion, and not when a clock has run out. The wait is longer than KILL_WAIT, so a job that was not told to
    leave, which its supervisor then has to kill, is seen by its rc, not by a clock either. (A job that is neither
    let go nor ended shows nothing: only the clock of this wait sees it.) Returns the record."""
    until('the end of job %s, or a sign of a worker' % jid, lambda: rec(jid).get('end') or beat(jid) is not None or 'node job=' in text(log),
          local.KILL_WAIT + 20)
    assert beat(jid) is None and 'node job=' not in text(log), \
        ('a worker was started by a job whose machine cannot be used, or whose measuring could not begin (job %s)' % jid, rec(jid), text(log)[-400:])
    r = rec(jid)
    assert r.get('rc') == 0, ('the job of a machine that cannot be used did not leave by itself (job %s, rc %r): it was not told to' % (jid, r.get('rc')), r)
    return r


# ---------------------------------------------------------------- 1. a new machine
j1, log1 = worker(MADE_FILL_S='4')
t1 = time.time()
assert fill(j1) == 'filling' and rec(j1)['cache'].get('since'), rec(j1)
assert queue().get(j1) == ['RUNNING', 'c2v-gpu8', TAG], queue()
said = jobcmd('list').stdout
assert re.search(r'local job %s c2v-gpu8: the machine is being measured \(\d+ s so far; .*\); its worker starts when that is done' % j1, said), said
until('the filling to say that it runs', lambda: 'stand-in machine' in text(log1))
assert 'node job=' not in text(log1), 'the worker started before the cache was full: %s' % text(log1)
until('the cache to be full', lambda: fill(j1) == 'filled', 30)
r = rec(j1)
assert r['cache'].get('took_s') >= 3.9 and 3.9 <= r['cache'].get('first_s') <= 6 and r['cache'].get('driver') == 'd1', r
assert time.time() - t1 >= 3.5
until('the worker', lambda: 'node job=' in text(log1))
lines = text(log1).splitlines()
assert lines[0] == 'stand-in machine: job=%s slurm=[]' % j1, lines
assert lines[1].startswith('local job: the GPU cache of this machine') and 'filled after' in lines[1], lines
assert lines[2] == 'node job=%s fake=no cache=kernel-d1.bin ' % j1, lines
assert (pool / 'machine.json').exists() and not (pool / hold.BREAK).exists() and r.get('break_s') is None
said = jobcmd('list').stdout
# (whole facts say how the machine compares with the reference card, and the line then says it too: the made-up factor, 1)
TIMES = ', 1 times the reference card' if _port_PR1.cards(siteconf) else ''
assert re.search(r'local job %s c2v-gpu8: running; the machine was measured in [0-9.]+ s, its first render, which built the GPU kernels, took '
                 r'[0-9.]+ s; one sample takes 0\.01 s%s \(driver d1, Blender made 4\.5\)' % (j1, TIMES), said), said
assert first(j1) >= r['start'] + 3.9

# ---------------------------------------------------------------- 2. the next worker: nothing renders
cancel(j1)
b1 = json.loads((pool / hold.BREAK).read_text())
time.sleep(1.2)
j2, log2 = worker(MADE_FILL_S='300')                     # (what a render would take, if one were made)
until('the answer about the cache', lambda: fill(j2) == 'there', 20)
assert rec(j2)['cache'].get('took_s') < 10, rec(j2)
until('the second worker', lambda: 'node job=%s' % j2 in text(log2))
assert 'was full already' in text(log2), text(log2)
assert 'the machine was found measured in' in jobcmd('list').stdout, jobcmd('list').stdout
f2 = first(j2)
over = sorted((pool / 'holds').glob('break-*.json'))
assert len(over) == 1 and not (pool / hold.BREAK).exists(), over
assert [int(x) for x in over[0].stem.split('-')[1:]] == [int(b1['start']), int(f2)] and rec(j2).get('break_s') >= 1.0, (over, b1, rec(j2))

# ---------------------------------------------------------------- 3. another driver; cancelled while it fills
cancel(j2)
b2 = json.loads((pool / hold.BREAK).read_text())
(pool / 'render.pid').unlink()
j3, log3 = worker(MADE_FILL_S='600', MADE_DRIVER='d2')
render = int(until('the render of the filling', lambda: text(pool / 'render.pid').strip()))
assert fill(j3) == 'filling' and alive(render)
assert json.loads((pool / hold.BREAK).read_text())['start'] == b2['start'], 'the break was closed before the worker was let go'
time.sleep(1.0)
cancel(j3)
r = rec(j3)
assert r.get('how') == 'cancelled' and r['cache'].get('fill') == 'stopped', r
assert 'node job=' not in text(log3), 'a worker started after its job was cancelled: %s' % text(log3)
until('the render to be ended', lambda: not alive(render), 20)
assert j3 not in queue()
assert json.loads((pool / hold.BREAK).read_text())['start'] == b2['start'], 'a job that never had a worker moved the start of the break'
assert not list(cache.glob('kernel-d2*'))

# ---------------------------------------------------------------- 4. the break ends at the worker's first heartbeat, after the filling
t4 = time.time()
j4, log4 = worker(MADE_FILL_S='3', MADE_DRIVER='d2')
assert (pool / hold.BREAK).exists(), 'the break was closed while the cache was still being filled'
until('the cache to be full again', lambda: fill(j4) == 'filled', 30)
until('the fourth worker', lambda: 'node job=%s' % j4 in text(log4))
assert 'kernel-d2.bin' in text(log4), text(log4)
f4 = first(j4)
over = sorted((pool / 'holds').glob('break-*.json'))
assert len(over) == 2 and not (pool / hold.BREAK).exists(), over
s4, e4 = [int(x) for x in over[-1].stem.split('-')[1:]]
assert s4 == int(b2['start']) and e4 == int(f4) >= int(t4) + 2, (s4, e4, t4, b2, f4)
assert abs(rec(j4).get('break_s') - (e4 - s4)) < 1.5, rec(j4)

# ---------------------------------------------------------------- 5. a machine that cannot be measured: no worker
cancel(j4)
j5, log5 = worker(MADE_MACHINE='broken')
r = unstarted_end(j5, log5)
assert r['cache'].get('fill') == 'failed' and 'no card of this machine can render' in r['cache'].get('why', '') and r.get('how') == local.UNUSABLE, r
assert 'node job=' not in text(log5) and 'failed after' in text(log5) and 'no card of this machine can render' in text(log5), text(log5)
until('nothing of the job to be left', lambda: not marked(j5) and j5 not in queue(), 20)
said = jobcmd('list').stdout
assert ('the last worker was NOT started (job %s' % j5) in said and 'no card of this machine can render' in said, said
n = len(list((pool / 'local').glob('job-*.json')))
p = order(MADE_MACHINE='broken')                         # the supply's next round: refused with the reason, nothing is measured
assert p.returncode != 0 and local.UNUSABLE in p.stderr and 'no card of this machine can render' in p.stderr, (p.returncode, p.stdout, p.stderr)
assert len(list((pool / 'local').glob('job-*.json'))) == n and not mine(), 'a job was started, or left a record'
(pool / 'local' / ('job-%s.json' % j5)).write_text(json.dumps(dict(r, end=r['end'] - local.RETRY - 5)))      # ten minutes later
j5b, log5b = worker(MADE_DRIVER='d2')
until('the answer about the cache', lambda: fill(j5b) == 'there', 20)
until('the worker of a machine that can be used again', lambda: 'node job=%s' % j5b in text(log5b))
assert 'the last worker was NOT started' not in jobcmd('list').stdout
cancel(j5b)

# ---------------------------------------------------------------- 5b. a card with too little memory: said where a person reads it, once
def alarms():
    return [x for x in text(pool / 'alarm.log').splitlines() if local.UNUSABLE in x]


assert len(alarms()) == 1 and 'no card of this machine can render' in alarms()[0] and alarms()[0].split()[2].endswith('-%s' % j5), alarms()
j5c, log5c = worker(MADE_MACHINE='oom')
r = unstarted_end(j5c, log5c)
assert r.get('how') == local.UNUSABLE and r.get('rc') == 0 and r['cache'].get('fill') == 'failed', r
assert 'its output says the card ran out of memory' in r['cache'].get('why', ''), r
assert 'node job=' not in text(log5c) and 'ran out of memory' in text(log5c), text(log5c)
until('nothing of the job to be left', lambda: not marked(j5c) and j5c not in queue(), 20)
assert len(alarms()) == 2 and 'the worker of this machine was NOT started' in alarms()[1] and 'its output says the card ran out of memory' in alarms()[1], alarms()
assert re.match(r'\d{4}-\d\d-\d\d \d\d:\d\d:\d\d \S+-%s ' % j5c, alarms()[1]), alarms()[1]
said = jobcmd('list').stdout
assert ('the last worker was NOT started (job %s' % j5c) in said and 'its output says the card ran out of memory' in said, said
n = len(list((pool / 'local').glob('job-*.json')))
for i in range(3):                                       # the supply's next rounds: refused with the sentence; no job, nothing measured, no line more
    p = order(MADE_MACHINE='oom')
    assert p.returncode != 0 and 'its output says the card ran out of memory' in p.stderr, (p.returncode, p.stdout, p.stderr)
assert len(list((pool / 'local').glob('job-*.json'))) == n and not mine() and len(alarms()) == 2
(pool / 'local' / ('job-%s.json' % j5c)).write_text(json.dumps(dict(r, end=r['end'] - local.RETRY - 5)))     # ten minutes later, the same card
j5d, log5d = worker(MADE_MACHINE='oom')
unstarted_end(j5d, log5d)
assert rec(j5d).get('how') == local.UNUSABLE and 'node job=' not in text(log5d), rec(j5d)
until('nothing of the job to be left', lambda: not marked(j5d) and j5d not in queue(), 20)
assert len(alarms()) == 2, 'the same reason was put in the alarm log again:\n%s' % '\n'.join(alarms())
p = order(MADE_MACHINE='oom')
assert p.returncode != 0 and local.UNUSABLE in p.stderr, (p.returncode, p.stdout, p.stderr)
time.sleep(1.1)
os.utime(pool / 'machine.json')                          # the machine was measured since (as `tools/launch.sh POOL check` does): no ten minutes
j5e, log5e = worker(MADE_DRIVER='d2')
until('the answer about the cache', lambda: fill(j5e) == 'there', 20)
until('the worker of a machine that was measured again', lambda: 'node job=%s' % j5e in text(log5e))
cancel(j5e)

# ---------------------------------------------------------------- 5c. the measuring cannot BEGIN (its process cannot be started): no worker
# Made with no program line changed. For one order the python of this test is a link: the launcher, the supervisor
# and the measuring process are started with sys.executable (pool/local.py _submit, _start, _fill_start). A process
# is started by hand with the mark of a job that has no supervisor. The supervisor's sweep, which comes before it
# prepares the measuring, tells that process to end, and the process takes the link away first. So the supervisor,
# which runs, cannot start one more python (FileNotFoundError), while the worker's own process (`bash SCRIPT`)
# could start. The order of the two is the sweep's own: it goes on when the process by hand is gone or its wait
# has ended, and the link is taken away before either. No clock of this test decides it.
link = tmp / 'link' / 'python3'
link.parent.mkdir()
REAL = sys.executable
HAND = ('import os, signal, sys, time\n'
        'def end(*_):\n'
        '    os.unlink(sys.argv[1])\n'
        '    open(sys.argv[2], "w").close()\n'
        '    os._exit(0)\n'
        'signal.signal(signal.SIGTERM, end)\n'
        'open(sys.argv[3], "w").close()\n'
        'while True:\n'
        '    time.sleep(0.1)\n')
# (for part 5e) The same, and before it leaves it sends the signal of `scancel` to the process that told it to end,
# if that is the supervisor of a local job whose records are in the folder argv[4] (argv[6] is the word `job`).
HAND_STOP = ('import os, signal, sys\n'
             'signal.pthread_sigmask(signal.SIG_BLOCK, [signal.SIGTERM])\n'
             'open(sys.argv[3], "w").close()\n'
             'who = signal.sigwaitinfo([signal.SIGTERM]).si_pid\n'
             'os.unlink(sys.argv[1])\n'
             'try:\n'
             '    a = open("/proc/%d/cmdline" % who, "rb").read().split(b"\\0")\n'
             '    i = [os.path.basename(w) for w in a].index(b"supply.py")\n'
             '    if os.path.realpath(a[i + 1]) == os.path.realpath(sys.argv[4].encode()) and a[i + 2] == sys.argv[6].encode():\n'
             '        os.kill(who, signal.SIGTERM)\n'
             '        open(sys.argv[5], "w").close()\n'
             'except (OSError, ValueError, IndexError):\n'
             '    pass\n'
             'open(sys.argv[2], "w").close()\n'
             'os._exit(0)\n')
WHY, NO_LOG = 'the process that fills the cache could not be started', 'the log of the job could not be made or opened'
TOLD = tmp / 'link.told'                                 # (part 5e) left by the process by hand when it has sent the stop


def unstartable(_stop=False, **env):
    """One order of a worker whose measuring process cannot be started: what the order answered, and whether the
    case was made: the sweep of its supervisor made the process by hand take the link away, and no measuring began.
    _stop: the process by hand also stops that supervisor before it leaves (part 5e); it leaves the file TOLD when
    it has sent the signal."""
    taken, up = tmp / 'link.taken', tmp / 'link.up'
    for f in (link, taken, up, TOLD):
        if os.path.lexists(f):
            os.unlink(f)
    os.symlink(REAL, link)
    more = [HAND_STOP, str(link), str(taken), str(up), str(pool / 'local'), str(TOLD), local.VERB] if _stop else [HAND, str(link), str(taken), str(up)]
    hand = subprocess.Popen([REAL, '-B', '-c'] + more, env=dict(os.environ, **{local.MARK: '4999999'}),
                            stdin=subprocess.DEVNULL, start_new_session=True)      # (4999999 is the id of no process, so of no job that lives)
    until('the process by hand', up.exists)
    sys.executable = str(link)
    try:
        p = order(**env)
    finally:
        sys.executable = REAL
        if not taken.exists():
            hand.kill()                                  # (no sweep told it to end: it must not take the link away at a later one)
        hand.wait()
    assert p.returncode == 0 and p.stdout.strip().isdigit(), (p.returncode, p.stdout, p.stderr)
    jid = p.stdout.strip()
    # The case is NOT made only where the link was not taken away, or where the measuring did begin: a measuring that
    # began says `filling` in the job's record, and that record is written before the order answers. In every other
    # case the rows assert what the program must say (not_started): a program that lets the worker go under another
    # word, or says the cause in other words, does not pass as a case that was not made.
    return jid, pool / 'log' / ('node-%s.log' % jid), taken.exists() and fill(jid) not in ('filling', 'filled', 'there')


def not_started(jid, log, why):
    """The job of a worker whose measuring could not begin: its record says so, with the words of the cause, from
    the moment the order is answered; it ends by itself, no worker ever started, the reason is said."""
    c = rec(jid).get('cache') or {}
    assert c.get('fill') == 'failed' and why in c.get('why', ''), \
        ('the record of an order whose measuring could not begin does not say `failed` with the words of the cause (%s)' % why, c)
    r = unstarted_end(jid, log)
    assert r.get('how') == local.UNUSABLE and r.get('rc') == 0 and r['cache'].get('fill') == 'failed' and why in r['cache'].get('why', ''), r
    until('nothing of the job to be left', lambda: not marked(jid) and jid not in queue(), 20)
    assert r.get('first') is None and beat(jid) is None and 'node job=' not in text(log), \
        ('a worker started on a machine whose measuring could not begin', r, text(log))
    said = jobcmd('list').stdout
    assert ('the last worker was NOT started (job %s' % jid) in said and why in said, said
    return r


def went_on(jid, log):
    """An order that was NOT kept from starting its measuring process: the measuring ran. Where it let the worker
    go, the worker started and is ended here; where it did not, the job ends by itself. The record's word about
    the measuring says which; no moment at which this test happens to look does."""
    until('the measuring of an order that was not kept from starting it', lambda: fill(jid) not in (None, 'filling'), 60)
    if fill(jid) in ('filled', 'there', 'not made'):
        until('the worker of that order', lambda: 'node job=%s' % jid in text(log))
        cancel(jid)
    else:
        until('the end of the job of that order', lambda: rec(jid).get('end'), 20)
        until('nothing of that job to be left', lambda: not marked(jid) and jid not in queue(), 20)


def measured_for():
    return json.loads((pool / 'machine.json').read_text())['driver']


def kept():
    return (pool / 'machine.json').read_bytes(), os.stat(pool / 'machine.json').st_mtime_ns, sorted(f.name for f in cache.iterdir())


UNSTARTED, j5v, j5w = '', None, None
assert measured_for() == 'd2'
before, n_alarms = kept(), len(alarms())
j5u, log5u, made = unstartable(MADE_DRIVER='d3', MADE_FILL_S='2')       # the pool was measured for the driver d2; the machine's driver is another now
if not made:
    UNSTARTED = ('; NOT MADE here (the order was not kept from starting its measuring process: the record of its job says cache %s): a '
                 'measuring process that cannot be started' % json.dumps(rec(j5u).get('cache')))
    went_on(j5u, log5u)
else:
    r = not_started(j5u, log5u, WHY)
    lines = text(log5u).splitlines()
    assert len(lines) == 1 and lines[0].startswith('local job: the GPU cache of this machine') and ('failed after 0.0 s: ' + WHY) in lines[0], lines
    assert len(alarms()) == n_alarms + 1 and 'the worker of this machine was NOT started' in alarms()[-1] and WHY in alarms()[-1], alarms()
    assert alarms()[-1].split()[2].endswith('-%s' % j5u), alarms()[-1]
    # the measurement the pool had (for another driver): it was not written again, and no worker was started that would go by it
    assert kept() == before, ('the measurement of the pool or its cache was changed by a job whose measuring could not begin', kept(), before)
    n = len(list((pool / 'local').glob('job-*.json')))
    p = order(MADE_DRIVER='d3')                              # the supply's next round: refused with the sentence, nothing is started
    assert p.returncode != 0 and local.UNUSABLE in p.stderr and WHY in p.stderr, (p.returncode, p.stdout, p.stderr)
    assert len(list((pool / 'local').glob('job-*.json'))) == n and not mine() and len(alarms()) == n_alarms + 1
    (pool / 'local' / ('job-%s.json' % j5u)).write_text(json.dumps(dict(r, end=r['end'] - local.RETRY - 5)))     # ten minutes later, the same cause
    j5v, log5v, made = unstartable(MADE_DRIVER='d3', MADE_FILL_S='2')
    if not made:
        UNSTARTED = ('; NOT MADE here (the second order was not kept from starting its measuring process: the record of its job says cache %s): '
                     'that the same reason is not put in the alarm log again, and that a measurement made since ends the wait after a '
                     'measuring process that cannot be started' % json.dumps(rec(j5v).get('cache')))
        went_on(j5v, log5v)
    else:
        not_started(j5v, log5v, WHY)
        assert len(alarms()) == n_alarms + 1, 'the same reason was put in the alarm log again:\n%s' % '\n'.join(alarms())
        assert kept() == before, (kept(), before)
        p = order(MADE_DRIVER='d2')
        assert p.returncode != 0 and local.UNUSABLE in p.stderr and WHY in p.stderr, (p.returncode, p.stdout, p.stderr)
        time.sleep(1.1)
        os.utime(pool / 'machine.json')                      # the machine was measured since: no ten minutes
        j5w, log5w = worker(MADE_DRIVER='d2')
        until('the answer about the cache', lambda: fill(j5w) == 'there', 20)
        until('the worker of a machine that was measured again', lambda: 'node job=%s' % j5w in text(log5w))
        cancel(j5w)

# ---------------------------------------------------------------- 5d. the measuring cannot begin (the job's log cannot be opened): no worker
nolog = pool / 'log' / 'no-log'
nolog.mkdir()                                            # a folder stands where the log of the job is to be
n_alarms = len(alarms())
p = order(_log=nolog)
j5x = p.stdout.strip()
assert p.returncode == 0 and j5x.isdigit(), (p.returncode, p.stdout, p.stderr)
not_started(j5x, nolog, NO_LOG)
assert nolog.is_dir() and not list(nolog.iterdir()), list(nolog.iterdir())
assert len(alarms()) == n_alarms + 1 and 'the worker of this machine was NOT started' in alarms()[-1] and NO_LOG in alarms()[-1], alarms()
assert not (pool / 'local' / 'errors.log').exists(), 'the supervisor of a job whose log cannot be opened did not end as it should:\n%s' % text(pool / 'local' / 'errors.log')
nolog.rmdir()
time.sleep(1.1)
os.utime(pool / 'machine.json')                          # measured since: the next worker is not refused
j5y, log5y = worker(MADE_DRIVER=measured_for())
until('the answer about the cache', lambda: fill(j5y) == 'there', 20)
until('the worker after a job whose log could not be opened', lambda: 'node job=%s' % j5y in text(log5y))
cancel(j5y)

# ---------------------------------------------------------------- 5e. a stop that comes before the supervisor knows that the measuring cannot begin: a cancel
# Made as 5c, with one thing more. The process by hand, told to end by the sweep of the order's supervisor, takes
# the link away and then sends that supervisor the signal of `scancel`, before it leaves (HAND_STOP: it reads who
# sent its own signal, and sends only to a supervisor whose records are in this pool). The sweep goes on when the
# process by hand is gone or its wait has ended. So the stop is with the supervisor before it tries to start the
# measuring process, and before it reads that the measuring could not begin (pool/local.py: `elif fill is False`).
# What shows that the two came in this order: the record says cache `failed` with the reason of a process that
# could not be started AND how `cancelled`. A supervisor that reads that answer with no stop there says `the
# machine cannot be used`, and no later stop changes it.
STOPPED, j5t = '', None
WHAT = 'a stop that comes before the supervisor knows that the measuring cannot begin'
n_alarms, before = len(alarms()), kept()
j5s, log5s, made = unstartable(_stop=True, MADE_DRIVER=measured_for())
if not made:
    STOPPED = '; NOT MADE here (the order was not kept from starting its measuring process: the record of its job says cache %s): %s' % (
        json.dumps(rec(j5s).get('cache')), WHAT)
    went_on(j5s, log5s)
elif not TOLD.exists():
    STOPPED = '; NOT MADE here (the process by hand did not send the stop: what told it to end was not the supervisor of the order): %s' % WHAT
    not_started(j5s, log5s, WHY)                             # (the job then is the one of part 5c)
    time.sleep(1.1)
    os.utime(pool / 'machine.json')                          # measured since: the next worker is not refused
else:
    until('the end of the job', lambda: rec(j5s).get('end'), 20)
    r = rec(j5s)
    assert r.get('how') == 'cancelled', ('a stop that came before the supervisor knew that the measuring could not begin did not end the job as a cancel', r)
    assert r['cache'].get('fill') == 'failed' and WHY in r['cache'].get('why', '') and r.get('rc') in (0, -signal.SIGTERM) \
        and r.get('stopped') and r['stopped'] <= r['end'], r
    until('nothing of the job to be left', lambda: not marked(j5s) and j5s not in queue(), 20)
    assert r.get('first') is None and beat(j5s) is None and 'node job=' not in text(log5s), ('a worker started in a job that was stopped', r, text(log5s))
    lines = text(log5s).splitlines()
    assert len(lines) == 1 and lines[0].startswith('local job: the GPU cache of this machine') and ('failed after 0.0 s: ' + WHY) in lines[0], lines
    assert len(alarms()) == n_alarms, 'a job that was stopped was put in the alarm log as a machine that cannot be used:\n%s' % '\n'.join(alarms()[n_alarms:])
    said = jobcmd('list').stdout
    assert 'the last worker was NOT started' not in said, said
    assert kept() == before, ('the measurement of the pool or its cache was changed by a job that was stopped', kept(), before)
    j5t, log5t = worker(MADE_DRIVER=measured_for())          # the supply's next order: a stop is not a machine that cannot be used, nothing is refused
    until('the answer about the cache', lambda: fill(j5t) == 'there', 20)
    until('the worker after a job that was stopped', lambda: 'node job=%s' % j5t in text(log5t))
    cancel(j5t)

# ---------------------------------------------------------------- 5f. the folder of the GPU cache cannot be made: the order is refused, nothing is measured
# A job makes <blender.gpu_cache>/ComputeCache first of all when it is not there. Where it cannot be made the job
# is not prepared: the order is refused with the reason, no record of a job is left, nothing is measured and no
# worker starts. Made twice, with no program line changed: a file stands where the folder is to be; the folder
# above it is closed to writing (not made for a user who can write there all the same, as root can: the last line
# then says NOT MADE for it).
UNMADE = ''
aside = cache.with_name('ComputeCache.aside')
cache.rename(aside)


def unprepared(what, error):
    """One order while the folder of the cache cannot be made: it is refused with the reason, and nothing came of it."""
    def there():
        return (sorted(f.name for f in (pool / 'local').glob('job-*.json')), sorted(f.name for f in (pool / 'log').iterdir()),
                (pool / 'machine.json').read_bytes(), os.stat(pool / 'machine.json').st_mtime_ns, len(alarms()))
    was = there()
    p = order(MADE_DRIVER='d9', MADE_FILL_S='1')             # (a driver the pool was never measured for: a measuring that began would render)
    assert p.returncode != 0 and 'the job could not be prepared' in p.stderr and error in p.stderr, \
        ('the order of a job whose cache folder cannot be made (%s) was not refused with the reason' % what, p.returncode, p.stdout, p.stderr)
    until('nothing of the refused order to be left', lambda: not mine(), 20)
    # no record of a job, no log (the measuring and the worker write to the job's log), no measurement, no alarm; the folder was not made
    assert there() == was and not cache.is_dir(), ('something came of an order that was refused (%s)' % what, there(), was, cache.is_dir())


cache.write_text('')                                     # a file stands where the folder is to be
unprepared('a file stands in its place', 'FileExistsError')
cache.unlink()
above = cache.parent
mode = above.stat().st_mode & 0o7777
above.chmod(0o500)                                       # the folder above it is closed to writing
try:
    if os.access(above, os.W_OK):
        UNMADE = ('; NOT MADE here (this user can write in a folder that is closed to writing, as root can): an order that is refused because '
                  'the folder above the GPU cache cannot be written')
    else:
        unprepared('the folder above it cannot be written', 'PermissionError')
finally:
    above.chmod(mode)
aside.rename(cache)
j5f, log5f = worker(MADE_DRIVER=measured_for())              # the folder is there again: the next order is not refused
until('the answer about the cache', lambda: fill(j5f) == 'there', 20)
until('the worker after the folder of the cache was there again', lambda: 'node job=%s' % j5f in text(log5f))
cancel(j5f)

# ---------------------------------------------------------------- 5g. another reason is said; a stop after the pool knew does not rename the end
# The pool says in POOL/alarm.log that a machine cannot be used once for a reason, not again for the SAME reason
# (5b, 5c). ANOTHER reason is said, also right after a first: the last worker could not be used for one reason, and
# ten minutes later the machine cannot be used for another.
# Then the other way round from 5e: a stop that comes AFTER the supervisor knew that the machine cannot be used. The
# job stays what it was, `the machine cannot be used`; it is ended KILL_WAIT after the supervisor knew, and the next
# order is refused. The stop is put in between with no clock: the job's own process, which waits to be let go, is
# held still by this test (SIGSTOP) before the measuring may fail (the stand-in waits for a file), so it cannot
# leave when the supervisor closes its end; the stop is sent when the alarm log has the line of this job.
LATE = ''
NO_CARD, NO_MEMORY = 'no card of this machine can render', 'its output says the card ran out of memory'


def unusable_end(jid, log, words):
    """The job of a worker whose measuring failed: it ends by itself, no worker started; its record at the end."""
    r = unstarted_end(jid, log)
    assert r.get('how') == local.UNUSABLE and r.get('rc') == 0 and r['cache'].get('fill') == 'failed' and words in r['cache'].get('why', ''), r
    until('nothing of the job to be left', lambda: not marked(jid) and jid not in queue(), 20)
    assert r.get('first') is None and beat(jid) is None and 'node job=' not in text(log), (r, text(log))
    return r


def said_for(jid, words, n):
    return len(alarms()) == n and words in alarms()[-1] and alarms()[-1].split()[2].endswith('-%s' % jid)


n_alarms = len(alarms())
j5g, log5g = worker(MADE_MACHINE='broken')
r = unusable_end(j5g, log5g, NO_CARD)
assert said_for(j5g, NO_CARD, n_alarms + 1), alarms()[n_alarms:]
(pool / 'local' / ('job-%s.json' % j5g)).write_text(json.dumps(dict(r, end=r['end'] - local.RETRY - 5)))     # ten minutes later: another reason
j5h, log5h = worker(MADE_MACHINE='oom')
r = unusable_end(j5h, log5h, NO_MEMORY)
assert said_for(j5h, NO_MEMORY, n_alarms + 2), \
    'another reason, right after a first, was not said in the alarm log (the lines since the first):\n%s' % '\n'.join(alarms()[n_alarms:])
(pool / 'local' / ('job-%s.json' % j5h)).write_text(json.dumps(dict(r, end=r['end'] - local.RETRY - 5)))     # ten minutes later: a stop after the pool knew
gate = tmp / 'gate'
j5i, log5i = worker(MADE_MACHINE='broken', MADE_GATE=str(gate))      # the measuring waits for the file
os.kill(int(j5i), signal.SIGSTOP)                            # the job's own process (it waits to be let go) is held still
until('the process of the job to stand still', lambda: local._procs().get(int(j5i), (0, '', 0))[1] == 'T', 20)
gate.write_text('')
until('the pool to say that the machine cannot be used', lambda: said_for(j5i, NO_CARD, n_alarms + 3), 20)
assert supply.slurm(['scancel', j5i]).returncode == 0        # the stop, after the supervisor knew
if j5i not in queue():
    LATE = ('; NOT MADE here (the job had ended when the stop was sent): a stop that comes after the supervisor knew that the machine '
            'cannot be used')
until('the end of the job', lambda: rec(j5i).get('end'), local.KILL_WAIT + 30)
r = rec(j5i)
assert r.get('how') == local.UNUSABLE, ('a stop that came after the supervisor knew that the machine cannot be used renamed the end of the job', r)
assert r.get('rc') == -signal.SIGKILL and r['cache'].get('fill') == 'failed' and NO_CARD in r['cache'].get('why', ''), r
until('nothing of the job to be left', lambda: not marked(j5i) and j5i not in queue(), 20)
assert r.get('first') is None and beat(j5i) is None and 'node job=' not in text(log5i), (r, text(log5i))
assert len(alarms()) == n_alarms + 3, alarms()[n_alarms:]
p = order()                                                  # the supply's next round: refused, the stop made no cancelled job of it
assert p.returncode != 0 and local.UNUSABLE in p.stderr and NO_CARD in p.stderr, (p.returncode, p.stdout, p.stderr)
time.sleep(1.1)
os.utime(pool / 'machine.json')                              # measured since: the next worker is not refused
j5k, log5k = worker(MADE_DRIVER=measured_for())
until('the answer about the cache', lambda: fill(j5k) == 'there', 20)
until('the worker of a machine that was measured again', lambda: 'node job=%s' % j5k in text(log5k))
cancel(j5k)

# ---------------------------------------------------------------- 5h. a machine that nobody measured starts no worker
# The process that measures answers `filled`, `there` or `failed`, never `not made`: after `not made` the worker is
# let go, and `not made` is for the three causes that are known before any process starts (pool/local.py
# unmeasured()). Each order here STARTS on a machine whose measuring does not come about:
#   a. node/machine.py cannot be loaded by the process that measures (the stand-in asks, in that process alone, for
#      a module that no install has). In a tree whose supply loads the module itself when it starts, that process
#      ends there, before it can answer: the same end, said in the words of a process that left no answer.
#   b. the module measures and renders nothing (facts without `bench`). What it wrote is older than the end of the
#      job: it is no measurement "since", and the next order is refused.
#   c. the measuring itself raises ImportError. That is not "node/machine.py could not be loaded": the module was
#      loaded. It ends as every error of the measuring does, with its own words.
#   d. as c, in a pool that was measured EARLIER: for another driver than the machine has now and, in a tree in
#      which a site key names the cards, for a card the site file no longer names. A worker that started would
#      work by the older facts, on the older kernels. None starts, and both stay as they were.
#   e. node/machine.py is there when the supervisor looks and is gone when the process that measures loads it. No
#      clock orders the two: the process is held at its very start (a sitecustomize of this test, found by
#      PYTHONPATH, waits for a file in the process `supply.py POOL job fill` alone) until this test has renamed
#      the file away.
NO_MODULE, OLDER, AWAY = 'made_up_module_of_no_install', '', ''


def nobody_measured(kind, words, **env):
    """One order on a machine of this kind: `failed` with the reason, no worker, and the pool says why where a person
    reads it (one line of POOL/alarm.log, `job list`). The job, its log and its record at the end."""
    a0 = len(alarms())
    jid, log = worker(MADE_MACHINE=kind, **env)
    until('the answer about the measuring of a machine (%s)' % kind, lambda: fill(jid) not in (None, 'filling') or rec(jid).get('end'), 30)
    c = rec(jid).get('cache') or {}
    assert c.get('fill') == 'failed' and words in c.get('why', ''), \
        ('a machine that nobody measured (%s) was not answered with `failed` and the reason "%s": its worker is let go after any other answer' % (kind, words), c)
    return jid, log, not_started_said(jid, log, words, a0)


def not_started_said(jid, log, words, a0):
    r = unusable_end(jid, log, words)
    assert said_for(jid, words, a0 + 1), alarms()[a0:]
    said = jobcmd('list').stdout
    assert ('the last worker was NOT started (job %s' % jid) in said and words in said, said
    return r


def refused_for(r, words):
    """The supply's next round after the job with the record r: refused with the reason and with the moment, RETRY
    seconds after the end, at which the machine is measured again; no job, no record and no alarm line more."""
    n, a = len(list((pool / 'local').glob('job-*.json'))), len(alarms())
    p = order()
    again = 'measured again after %s' % time.strftime('%H:%M:%S', time.localtime(r['end'] + local.RETRY))
    assert p.returncode != 0 and local.UNUSABLE in p.stderr and words in p.stderr and again in p.stderr, (p.returncode, p.stdout, p.stderr, again)
    assert len(list((pool / 'local').glob('job-*.json'))) == n and not mine() and len(alarms()) == a, 'a job was started, or left a record, or a line'


def later(jid, r):
    (pool / 'local' / ('job-%s.json' % jid)).write_text(json.dumps(dict(r, end=r['end'] - local.RETRY - 5)))     # ten minutes later


before = kept()
NO_LOAD = 'ended without an answer' if LOADS else 'node/machine.py could not be loaded'
# a. the module cannot be loaded
j5l, log5l, r = nobody_measured('noload', NO_LOAD)
assert NO_MODULE in text(log5l) and (LOADS or (NO_MODULE in r['cache']['why'] and 'failed after' in text(log5l) and NO_LOAD in text(log5l))), (r, text(log5l))
assert 'stand-in machine' not in text(log5l) and kept() == before, 'a machine whose module could not be loaded was measured all the same, or its facts or its cache changed'
refused_for(r, NO_LOAD)
later(j5l, r)
# b. measured without a render
NO_RENDER = 'the machine was measured without a render'
j5m, log5m, r = nobody_measured('norender', NO_RENDER, MADE_DRIVER=measured_for())
assert 'its GPU cache was not filled and its speed is not known' in r['cache']['why'] and 'failed after' in text(log5m) and NO_RENDER in text(log5m), (r, text(log5m))
assert 'stand-in machine' in text(log5m) and json.loads((pool / 'machine.json').read_text()).get('bench') is None and kept()[2] == before[2], \
    'the case was not made: the stand-in did not measure without a render'
assert os.stat(pool / 'machine.json').st_mtime < r['end'], 'the case was not made: the facts without a render are not older than the end of the job'
refused_for(r, NO_RENDER)                                    # what a measuring without a render wrote is no measurement "since"
later(j5m, r)
(pool / 'machine.json').write_bytes(before[0])               # (the measurement the pool had, with its render, is put back for the rows below)
os.utime(pool / 'machine.json', ns=(before[1], before[1]))
assert kept() == before
# c. the measuring itself raises ImportError
j5n, log5n, r = nobody_measured('inside', NO_MODULE)
assert 'could not be loaded' not in r['cache']['why'] and 'ModuleNotFoundError' in r['cache']['why'], \
    ('an ImportError that the measuring itself raised was named "node/machine.py could not be loaded"', r['cache'])
assert 'stand-in machine' in text(log5n) and 'failed after' in text(log5n) and NO_MODULE in text(log5n) and kept() == before, (text(log5n), kept(), before)
refused_for(r, NO_MODULE)
later(j5n, r)
# d. a pool that was measured earlier
OTHER, j5o = 'another_made_up_module_of_no_install', None
was = [g.get('index') for g in json.loads(before[0]).get('gpus') or []]
if _port_PR1.cards(siteconf):
    now = [max(was) + 1]
    (tmp / 'local.json').write_text(json.dumps(dict(site, local=dict(site['local'], gpus=now))))
else:
    now = None
    OLDER = ('; NOT MADE in this tree (no site key names the cards of a machine, `local.gpus`): the order on a machine that nobody measured, in '
             'a pool that was measured earlier, after the site file was given another card (made with another driver alone)')
try:
    assert measured_for() != 'd7'
    j5o, log5o, r = nobody_measured('inside', OTHER, MADE_MODULE=OTHER, MADE_DRIVER='d7')
    assert kept() == before and measured_for() != 'd7' and os.stat(pool / 'machine.json').st_mtime < r['start'], \
        'the case was not made: the facts and the kernels of the pool are not the older ones, of another driver'
    assert now is None or [g['index'] for g in json.loads((pool / 'machine.json').read_text())['gpus']] == was != now, \
        'the case was not made: the facts of the pool are not of a card the site file no longer names'
    assert 'stand-in machine' in text(log5o) and 'failed after' in text(log5o) and OTHER in text(log5o), text(log5o)
    refused_for(r, OTHER)
    later(j5o, r)
finally:
    (tmp / 'local.json').write_text(json.dumps(site))
# e. the module is there at the supervisor's look and gone when the process that measures loads it
hold_at, gate2, aside = tmp / 'hold', tmp / 'gate2', inst / 'node' / 'machine.py.away'
held = Path(str(gate2) + '.held')
hold_at.mkdir()
(hold_at / 'sitecustomize.py').write_text('''import os
_gate = os.environ.get('MADE_HOLD')
if _gate and open('/proc/self/cmdline', 'rb').read().split(b'\\0')[4:6] == [b'job', b'fill']:
    import time
    open(_gate + '.held', 'w').close()              # the process that measures stands here, before it has loaded a module of the install
    while not os.path.exists(_gate):
        time.sleep(0.02)
''')
path_was, a0 = os.environ.get('PYTHONPATH'), len(alarms())
os.environ['PYTHONPATH'] = os.pathsep.join(x for x in (str(hold_at), path_was) if x)
try:
    j5q, log5q = worker(MADE_HOLD=str(gate2), MADE_DRIVER=measured_for())
    until('the process that measures to be held at its start, or its answer', lambda: held.exists() or fill(j5q) != 'filling', 30)
    if held.exists():
        until('the record to say that the machine is being measured', lambda: fill(j5q) == 'filling', 20)
        assert c2vtree.has('machine.py'), 'the case was not made: the module was not there when the supervisor looked'
        (inst / 'node' / 'machine.py').rename(aside)
    gate2.write_text('')
    until('the answer about the measuring of a machine whose module is gone', lambda: fill(j5q) not in (None, 'filling') or rec(j5q).get('end'), 30)
    c = rec(j5q).get('cache') or {}
finally:
    if aside.exists():
        aside.rename(inst / 'node' / 'machine.py')
    if path_was is None:
        del os.environ['PYTHONPATH']
    else:
        os.environ['PYTHONPATH'] = path_was
if not held.exists():
    AWAY = ('; NOT MADE here (the process that measures was not held at its start: the sitecustomize of this test was not loaded; the record '
            'of its job says cache %s): an order whose node/machine.py is gone when the process that measures loads it' % c.get('fill'))
    if c.get('fill') in ('filled', 'there'):
        until('the worker', lambda: 'node job=%s' % j5q in text(log5q))
        cancel(j5q)
    else:
        until('the end of the job', lambda: rec(j5q).get('end'), 20)
        until('nothing of the job to be left', lambda: not marked(j5q) and j5q not in queue(), 20)
        later(j5q, rec(j5q))
else:
    assert c.get('fill') == 'failed' and NO_LOAD in c.get('why', ''), \
        ('a machine whose module was gone when it was to be loaded was not answered with `failed` and the reason "%s": its worker is let go after any '
         'other answer' % NO_LOAD, c)
    r = not_started_said(j5q, log5q, NO_LOAD, a0)
    assert "No module named 'machine'" in text(log5q) and (LOADS or "No module named 'machine'" in r['cache']['why']), (r, text(log5q))
    assert 'stand-in machine' not in text(log5q) and kept() == before, 'a machine whose module was gone was measured all the same, or its facts or its cache changed'
    refused_for(r, NO_LOAD)
    later(j5q, r)
time.sleep(1.1)
os.utime(pool / 'machine.json')                              # measured since: the next worker is not refused
j5p, log5p = worker(MADE_DRIVER=measured_for())
until('the answer about the cache', lambda: fill(j5p) == 'there', 20)
until('the worker of a machine that was measured again', lambda: 'node job=%s' % j5p in text(log5p))
assert 'the last worker was NOT started' not in jobcmd('list').stdout
cancel(j5p)

# ---------------------------------------------------------------- 6. a test pool
# The rule looks at the site table of the install (siteconf.LOCAL). The copy is given each of the two tables in
# turn by one line at its end, so that the test says the same in an install with the key `local.gpus` and without.
conf = inst / 'siteconf.py'
conf_text = conf.read_text()
(pool / 'fake').write_text('')
(pool / 'machine.json').unlink()
if _port_PR1.cards(siteconf):
    # The supply of this tree asks node/machine.py for the cards the site names (`local.gpus`, at its load): an
    # install whose site table has no such key cannot be made from this tree. That install is tested in a tree
    # whose supply does not ask (the one that has the backend alone).
    j6, NO_KEY = None, ('; NOT MADE in this tree (its supply asks for the site key `local.gpus`): a test pool of an install whose site table has '
                        'no such key is not measured')
else:
    NO_KEY = ''
    conf.write_text(conf_text + "\nLOCAL.pop('local.gpus', None)        # (port_PR1_fill.py: an install whose site table has no key for the cards)\n")
    j6, log6 = worker(MADE_MACHINE='broken')
    assert fill(j6) == 'not made' and 'stand-in sessions' in rec(j6)['cache']['why'] and '`local.gpus`' in rec(j6)['cache']['why'], rec(j6)
    until('the sixth worker', lambda: 'node job=%s fake=1' % j6 in text(log6))
    assert 'stand-in machine' not in text(log6) and not (pool / 'machine.json').exists()
    assert 'the machine was not measured (stand-in sessions' in jobcmd('list').stdout, jobcmd('list').stdout
    cancel(j6)

# 6b. an install that has the key: the test pool is measured to the end before its worker starts
conf.write_text(conf_text + "\nLOCAL.setdefault('local.gpus', (list, False))        # (port_PR1_fill.py: an install whose site table has the key)\n")
for f in cache.glob('kernel-*'):
    f.unlink()                                           # a new machine again
j6b, log6b = worker(MADE_FILL_S='4')
t6 = time.time()
assert fill(j6b) == 'filling', rec(j6b)
assert 'the machine is being measured' in jobcmd('list').stdout, jobcmd('list').stdout
until('the measuring to say that it runs', lambda: 'stand-in machine' in text(log6b))
assert 'node job=' not in text(log6b), 'the worker of a test pool started before the machine was measured: %s' % text(log6b)
until('the cache to be full', lambda: fill(j6b) == 'filled', 30)
until('the worker of the test pool', lambda: 'node job=%s fake=1' % j6b in text(log6b))
lines = text(log6b).splitlines()
assert lines[0].startswith('stand-in machine') and 'filled after' in lines[1] and lines[2].startswith('node job=%s fake=1 cache=kernel-' % j6b), lines
assert rec(j6b)['cache'].get('took_s') >= 3.9 and time.time() - t6 >= 3.5 and (pool / 'machine.json').exists(), rec(j6b)
assert first(j6b) >= rec(j6b)['start'] + 3.9, rec(j6b)
cancel(j6b)
j6c, log6c = worker(MADE_MACHINE='oom')                  # ... and a machine that cannot be used starts no worker of a test pool either
unstarted_end(j6c, log6c)
assert rec(j6c).get('how') == local.UNUSABLE and 'node job=' not in text(log6c), rec(j6c)
until('nothing of the job to be left', lambda: not marked(j6c) and j6c not in queue(), 20)
time.sleep(1.1)
os.utime(pool / 'machine.json')

# 6c. pretended cards: there is no card to measure, in either install
os.environ['PILOT_TEST_GPUS'] = '2'
(pool / 'machine.json').unlink()
j6d, log6d = worker(MADE_MACHINE='broken')
assert fill(j6d) == 'not made' and 'pretended cards' in rec(j6d)['cache']['why'] and rec(j6d).get('pretend') == '2', rec(j6d)
until('the worker on pretended cards', lambda: 'node job=%s fake=1' % j6d in text(log6d))
assert 'stand-in machine' not in text(log6d) and not (pool / 'machine.json').exists()
cancel(j6d)
del os.environ['PILOT_TEST_GPUS']
conf.write_text(conf_text)
(pool / 'fake').unlink()

# ---------------------------------------------------------------- 7. `job stop` ends a job that still fills
(pool / 'render.pid').unlink()
j7, log7 = worker(MADE_FILL_S='600', MADE_DRIVER='d3')
render = int(until('the render of the filling', lambda: text(pool / 'render.pid').strip()))
t7 = time.time()
p = jobcmd('stop')
assert p.returncode == 0 and 'all ended' in p.stdout and time.time() - t7 < 60, (p.returncode, p.stdout, p.stderr, time.time() - t7)
r = rec(j7)
assert r.get('end') and r.get('how') == 'cancelled' and r['cache'].get('fill') == 'stopped' and 'node job=' not in text(log7), (r, text(log7))
until('the render to be ended', lambda: not alive(render), 20)

# ---------------------------------------------------------------- 8. a worker ordered from inside a job whose supervisor is then killed
def sup(jid):
    return next((j['sup'] for j in local.jobs() if j['job'] == int(jid)), None)


(pool / 'render.pid').unlink()
for k in ('MADE_FILL_S', 'MADE_DRIVER', 'MADE_MACHINE'):
    os.environ.pop(k, None)
os.environ.update(MADE_FILL_S='12', MADE_DRIVER='d4')
inner = tmp / 'inner.id'
words = [sys.executable, '-B', inst / 'pool' / 'supply.py', pool, 'job', 'submit', '--parsable', '-A', '', '-p', '', '--gres=gpu:8', '-c', '4', '--mem=5G',
         '-t', '600', '-J', 'c2v-gpu8', '--comment', TAG, '-o', pool / 'log' / 'node-%j.log', '--export=ALL,PILOT_HOME=%s' % inst, node, pool, '600']
p = supply.slurm(['sbatch', '--parsable', '-J', 'outer', '--wrap',
                  '%s > %s 2>&1; setsid sleep 600 & wait' % (' '.join(shlex.quote(str(w)) for w in words), shlex.quote(str(inner)))])
assert p.returncode == 0 and p.stdout.strip().isdigit(), (p.returncode, p.stdout, p.stderr)
outer = p.stdout.strip()
j8 = until('the id of the worker that job %s ordered' % outer, lambda: text(inner).strip().isdigit() and text(inner).strip(), 40)
log8 = pool / 'log' / ('node-%s.log' % j8)
until('the measuring for the worker that was ordered inside a job', lambda: fill(j8) == 'filling' and 'stand-in machine' in text(log8), 20)
sup_outer, sup8 = sup(outer), sup(j8)
rest = [pid for pid in marked(outer) if local._argv(pid) == ['sleep', '600']]
assert sup_outer and sup8 and len(rest) == 1 and local._mark(int(j8)) == outer, \
    ('the case was not made: the process of a worker ordered inside job %s does not show that job\'s mark while it is held back' % outer, sup_outer, sup8, rest, local._mark(int(j8)))
os.kill(sup_outer, signal.SIGKILL)
until('job %s to be over' % outer, lambda: sup(outer) is None and not alive(int(outer)), 20)
assert alive(rest[0]) and alive(int(j8)) and local._mark(int(j8)) == outer and fill(j8) == 'filling', \
    ('the case was not made', alive(rest[0]), alive(int(j8)), local._mark(int(j8)), fill(j8))
q = queue()                                             # a request of anybody: the list, then the sweep
until('what the job that is over had left to be ended by the request', lambda: not alive(rest[0]), 15)
assert q.get(j8) == ['RUNNING', 'c2v-gpu8', TAG] and alive(int(j8)) and sup(j8) == sup8 and 'node job=' not in text(log8), \
    ('the process of a worker that was ordered from inside a job that is over was taken for what that job left, while its machine was measured',
     q, alive(int(j8)), sup(j8), text(log8))
until('the cache to be full for the worker that was ordered inside a job', lambda: fill(j8) == 'filled', 40)
until('the worker that was ordered inside a job', lambda: 'node job=%s ' % j8 in text(log8))
assert local._mark(int(j8)) == j8 and 'kernel-d4.bin' in text(log8), (local._mark(int(j8)), text(log8))
first(j8)
cancel(j8)
until('nothing with the mark of the outer job to be left', lambda: not marked(outer), 20)

# ---------------------------------------------------------------- 9. no scheduler was asked, nothing is left
assert not called.exists(), 'a Slurm command was run: %s' % text(called)
assert not mine() and not any(marked(j) for j in (j1, j2, j3, j4, j5, j5b, j5u, j5v, j5w, j5x, j5y, j5s, j5t, j5f, j5g, j5h, j5i, j5k, j5l, j5m, j5n, j5o, j5q, j5p, j6, j6b, j6c, j6d, j7, j8, outer) if j)
assert not (pool / 'local' / 'errors.log').exists(), text(pool / 'local' / 'errors.log')
shutil.rmtree(tmp, ignore_errors=True)
print('port_PR1_fill: a new machine was measured and its cache filled before its worker started (4 s, recorded, said by `job list`), in a real '
      'pool and in a test pool; a full cache was kept; a job cancelled or stopped while it filled started no worker and left nothing; a break '
      'ended at the first heartbeat of the worker; a worker ordered from inside a job whose supervisor was killed while the worker\'s cache was '
      'filled was left alone by the next request, which ended what that job had left, and started when the cache was full; a measuring that '
      'could not begin (%sthe job\'s log could not be opened) started no worker, and the pool said why%s; an order whose folder for the GPU '
      'cache could not be made (a file stood in its place%s) was refused with the reason, and nothing was measured; another reason was said in '
      'the alarm log right after a first%s; a machine that nobody measured (its module could not be loaded; it measured without a render; '
      'its measuring raised ImportError, also in a pool that was measured earlier for another driver%s%s) was answered with `failed`, started '
      'no worker and said why, and the next order was refused; no Slurm command was run' % (
          '' if UNSTARTED else 'its process could not be started, with an older measurement of the pool left as it was; ',
          '' if STOPPED else '; a stop that came before the supervisor knew that the measuring could not begin ended the job as a cancelled job, '
                             'and the next order was not refused',
          '' if UNMADE else '; the folder above it was closed to writing',
          '' if LATE else '; a stop that came after the supervisor knew that the machine cannot be used did not rename the end of the job, '
                          'and the next order was refused',
          '' if OLDER else ' and a card the site file no longer names',
          '' if AWAY else '; its module was gone when the process that measures was to load it')
      + UNSTARTED + STOPPED + UNMADE + LATE + OLDER + AWAY + NO_KEY)
