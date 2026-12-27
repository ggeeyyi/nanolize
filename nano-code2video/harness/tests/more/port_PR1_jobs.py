# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The jobs of a machine without a scheduler (pool/backend.py, pool/local.py), with real processes and no model.

The supply's four requests go through supply.slurm as on a cluster and are answered on this machine:
1. sbatch starts `bash SCRIPT ARG...` at once. The id is the process id of that bash (so of a node agent that the
   script execs). The job sees C2V_LOCAL_JOB, the K=V of --export (a value may hold commas) and no SLURM_* variable,
   also when the caller has some. Its record is POOL/local/job-ID.json and carries the stamp of the site. A new
   machine gets its empty <blender.gpu_cache>/ComputeCache.
2. squeue lists it RUNNING with its name and mark; scancel --state=PENDING ends nothing (no local job is ever
   pending); a second worker is refused while one lives; a probe (--wrap) runs beside the worker.
3. scancel: the job gets SIGTERM, and what it had started in sessions of its own is ended with it, also a process
   that does not listen to SIGTERM. The record says how it ended.
4. A job that is killed, and a job whose supervisor is killed, leave nothing behind either.
5. -t is kept.
6. Rule B: the end of a worker opens POOL/hold.break, at the last sign of life the worker gave (its heartbeat
   POOL/nodes/NODE.json); the first heartbeat of the next worker closes it into POOL/holds/break-START-END.json,
   also for a worker that left no word; hold.shift() counts the break for every kind of task.
   (tests/more/port_PR1_break.py has the edges of the record.)
7. No Slurm command is run: stand-ins named sbatch, squeue, scancel, sacct, srun stand first on PATH and record
   every call."""
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
sys.path.insert(0, str(tree / 'tests' / 'more'))
import siteconf  # noqa: E402
import _site_made  # noqa: E402
import _port_PR1  # noqa: E402
import _local_lock  # noqa: E402
LOCK = _local_lock.take('port_PR1_jobs')            # one test of the backend `local` at a time on a machine (tests/more/_local_lock.py)

tmp = Path(tempfile.mkdtemp(prefix='port_PR1_jobs-')).resolve()
made_path, made = _site_made.write(tmp / 'made', siteconf.KINDS)
state = tmp / 'state'
site = dict(made, backend='local', local=_port_PR1.group(siteconf, state))
del site['slurm']
(tmp / 'local.json').write_text(json.dumps(site))
(tmp / 'made' / 'made-gpu-cache').rmdir()                 # a new machine: nothing has made the cache of GPU kernels yet
called = tmp / 'slurm-calls.log'
for name in ('sbatch', 'squeue', 'scancel', 'sacct', 'srun'):
    f = tmp / 'made' / 'bin' / name
    f.write_text('#!/bin/sh\necho "%s $*" >> %s\nexit 127\n' % (name, called))
    f.chmod(0o755)
for k in list(os.environ):
    if k.startswith(('PILOT_', 'SUPPLY_')):
        del os.environ[k]
os.environ.update({siteconf.ENV: str(tmp / 'local.json'), 'PATH': '%s:%s' % (tmp / 'made' / 'bin', os.environ.get('PATH', '/usr/bin:/bin')),
                   'SLURM_JOB_ID': '424242', 'SLURM_SUBMIT_DIR': '/nowhere', 'USER': os.environ.get('USER') or 'person'})
import hold  # noqa: E402
import supply  # noqa: E402
import local  # noqa: E402

assert supply.SITE.backend == 'local' and supply.SIM is None
pool = tmp / 'pool'
(pool / 'log').mkdir(parents=True)
(pool / 'fake').write_text('')            # a test pool on pretended cards: this machine is not measured and its GPU cache not
os.environ['PILOT_TEST_GPUS'] = '2'       # filled, with or without a site key that names the cards (port_PR1_fill.py has that)
TAG = 'c2v:pool:0a1b2c'
T0 = time.time()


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


def queue():
    p = supply.slurm(['squeue', '-h', '-u', os.environ['USER'], '-o', '%i|%T|%j|%k'])
    assert p.returncode == 0, p.stderr
    return {x[0]: x[1:] for x in (line.split('|') for line in p.stdout.splitlines()) if len(x) == 4}


def marked(jid):
    """The processes that carry the mark of this job."""
    return [pid for pid in local._procs() if local._mark(pid) == str(jid)]


def worker(script, minutes='600', mark=TAG, name='c2v-gpu8', extra=''):
    return supply.slurm(['sbatch', '--parsable', '-A', '', '-p', 'no-such-queue', '--gres=gpu:8', '-c', '4', '--mem=5G', '-t', minutes, '-J', name,
                         '--comment', mark, '-o', str(pool / 'log' / 'node-%j.log'), '--export=ALL,PILOT_HOME=%s,MADE=a,b%s' % (tree, extra),
                         str(script), str(pool), minutes])


# a stand-in for node/head.sh and the agent it execs: it starts, as the agent does, things in sessions of their own
node = tmp / 'node.sh'
node.write_text('''#!/bin/bash
echo "node job=${C2V_LOCAL_JOB:-none} pid=$$ slurm=${SLURM_JOB_ID:-none}${SLURM_SUBMIT_DIR:-} made=$MADE more=${MORE:-} pool=$1 min=$2 home=$PILOT_HOME"
setsid sleep 600 &
setsid bash -c 'trap "" TERM; echo "deaf $$"; sleep 600' &
mkdir -p "$1/nodes"
export BEAT="$1/nodes/made-$C2V_LOCAL_JOB.json"
exec bash -c 'trap "rm -f $BEAT; echo got TERM; exit 0" TERM; echo "agent $$"
              while :; do date "+{\\"t\\": %s.%N}" > "$BEAT.tmp"; mv "$BEAT.tmp" "$BEAT"; sleep 1 & wait $!; done'
''')
# (as node/agent.py: a heartbeat with the time `t`, written whole, and removed when the agent ends by itself)


def beat(jid):
    try:
        return json.loads((pool / 'nodes' / ('made-%s.json' % jid)).read_text())['t']
    except (OSError, ValueError):
        return None


# ---------------------------------------------------------------- 1. a worker starts
p = worker(node, extra=',MORE=x=1')
assert p.returncode == 0 and p.stdout.strip().isdigit(), (p.returncode, p.stdout, p.stderr)
j1 = p.stdout.strip()
log1 = pool / 'log' / ('node-%s.log' % j1)
until('the log of the first worker', lambda: 'deaf' in text(log1) and 'agent' in text(log1))
first = text(log1).splitlines()[0]
assert first == 'node job=%s pid=%s slurm=none made=a,b more=x=1 pool=%s min=600 home=%s' % (j1, j1, pool, tree), first
assert 'agent %s' % j1 in text(log1), 'the id is not the process id of what the script execs: %s' % text(log1)
r = rec(j1)
assert r.get('job') == int(j1) and r.get('name') == 'c2v-gpu8' and r.get('mark') == TAG and r.get('pool') == str(pool) and r.get('worker') is True, r
assert r.get('backend') == 'local' and r.get('models') == 'both' and r.get('log') == str(log1) and r.get('end') is None and r.get('alive'), r
cache = tmp / 'made' / 'made-gpu-cache' / 'ComputeCache'
assert cache.is_dir() and r.get('made') == [str(cache)], r
for made_here in (state, pool / 'local', cache.parent):   # the top folders this backend made are for this user alone
    assert made_here.stat().st_mode & 0o777 == 0o700, (made_here, oct(made_here.stat().st_mode))
assert r.get('cache', {}).get('fill') == 'not made' and 'stand-in sessions' in r['cache']['why'] and r.get('pretend') == '2', r
assert not (pool / hold.BREAK).exists() and r.get('break_s') is None, 'a first worker ends no break'
first1 = until('the first sign of life of the first worker in its record', lambda: rec(j1).get('first'))
assert r['start'] <= first1 <= time.time() and not (pool / hold.BREAK).exists() and not (pool / 'holds').exists(), rec(j1)

# ---------------------------------------------------------------- 2. it is listed; one worker at a time; a probe runs beside it
assert queue().get(j1) == ['RUNNING', 'c2v-gpu8', TAG], queue()
assert supply.slurm(['scancel', '--state=PENDING', j1]).returncode == 0
time.sleep(1.0)
assert queue().get(j1) == ['RUNNING', 'c2v-gpu8', TAG], 'scancel --state=PENDING ended a job that runs'
p = worker(node)
assert p.returncode != 0 and ('job %s' % j1) in p.stderr and 'one worker' in p.stderr, (p.returncode, p.stdout, p.stderr)
p = worker(node, mark='c2v::a-variant', name='c2v-variant')
assert p.returncode != 0 and ('job %s' % j1) in p.stderr, 'a worker of no pool was started beside the pool\'s'
p = supply.slurm(['sbatch', '--parsable', '-A', '', '-p', '', '-c', '2', '--mem=6G', '-t', '8', '-J', 'c2v-probe', '--comment', 'probe:pool',
                  '-o', str(pool / 'log' / 'probe-%j.log'), '--wrap', 'echo "probe job=$C2V_LOCAL_JOB word=%s"; exit 3' % 'ok'])
assert p.returncode == 0 and p.stdout.strip().isdigit(), (p.stdout, p.stderr)
jp = p.stdout.strip()
until('the end of the probe', lambda: rec(jp).get('end'))
assert text(pool / 'log' / ('probe-%s.log' % jp)).strip() == 'probe job=%s word=ok' % jp
assert rec(jp).get('rc') == 3 and rec(jp).get('how') == 'ended' and rec(jp).get('worker') is False and rec(jp).get('pool') is None, rec(jp)
assert not (pool / hold.BREAK).exists(), 'the end of a probe opened a break'
assert len(marked(j1)) >= 4, marked(j1)                 # the agent, its sleep, and the two sessions of their own

# ---------------------------------------------------------------- 3. scancel: SIGTERM, then everything it started
t_stop = time.time()
assert supply.slurm(['scancel', j1]).returncode == 0
until('the stand-in agent to hear SIGTERM', lambda: 'got TERM' in text(log1), 10)
until('the end of the first worker', lambda: rec(j1).get('end'), 40)
r = rec(j1)
assert r.get('how') == 'cancelled' and r.get('rc') == 0 and r.get('ended_too', 0) >= 2 and abs(r['stopped'] - t_stop) < 5, r
assert not marked(j1), 'left behind by a cancelled job: %s' % marked(j1)
until('the supervisor to be gone', lambda: j1 not in queue(), 10)
b = json.loads((pool / hold.BREAK).read_text())
assert b['start'] == r['sign'] and first1 < b['start'] <= t_stop + 1 and t_stop - b['start'] < 3, (b, r, t_stop)     # its last heartbeat
assert b['by'] == 'local job %s' % j1 and 'stopped' in b['why'], b
hold._cache.clear()
now = time.time()
assert hold.breaks(pool, now) == [(b['start'], now)]
for kind in ('codex', 'claude', 'cmd', None):          # every kind of task, and a clock over all kinds
    assert abs(hold.shift(pool, kind, T0) - (time.time() - b['start'])) < 1.0, kind
task = dict(name='t', kind='cmd', born=T0, minutes=1, grace=30, deadline=T0 + 60, hard=T0 + 90)
again = hold.claim_clock(pool, task, None, time.time())
assert abs(again['hard'] - task['hard'] - (time.time() - b['start'])) < 1.0 and again.get('restamp'), again

# ---------------------------------------------------------------- 6a. the next worker closes the break
time.sleep(2.2)
p = worker(node)
assert p.returncode == 0, p.stderr
j2 = p.stdout.strip()
t_start2 = time.time()
first2 = until('the first sign of life of the second worker', lambda: rec(j2).get('first'))
assert j2 != j1 and not (pool / hold.BREAK).exists()
over = sorted((pool / 'holds').glob('break-*.json'))
assert len(over) == 1, over
s1, e1 = [int(x) for x in over[0].stem.split('-')[1:]]
assert s1 == int(b['start']) and e1 == int(first2) and abs(e1 - t_start2) < 3 and e1 - s1 >= 2, (s1, e1, b, t_start2, first2)
assert json.loads(over[0].read_text())['end'] == first2 and json.loads(over[0].read_text())['start'] == b['start'], over[0].read_text()
assert abs(rec(j2).get('break_s') - (e1 - s1)) < 1.5, rec(j2)
hold._cache.clear()
assert abs(hold.shift(pool, 'codex', T0) - (e1 - s1)) < 1.5 and hold.shift(pool, 'codex', e1 + 1) == 0.0
log2 = pool / 'log' / ('node-%s.log' % j2)
until('the log of the second worker', lambda: 'deaf' in text(log2) and 'agent' in text(log2))

# ---------------------------------------------------------------- 4a. the supervisor is killed: the job stops as after a cancel
sup2 = rec(j2)['supervisor']
alive2 = until('a tick of the record after the worker\'s first heartbeat', lambda: rec(j2).get('alive') > first2 and rec(j2)['alive'], 30)
os.kill(sup2, signal.SIGKILL)
until('the job to hear of its supervisor\'s end', lambda: 'got TERM' in text(log2), 10)
assert rec(j2).get('end') is None, 'a supervisor that was killed wrote an end'
left = marked(j2)
assert left, 'the sessions of their own should still be there: nobody has ended them yet'
assert j2 not in queue(), 'a job without a supervisor is listed'       # (the request also ends what the dead job left)
until('what the dead job left to be ended', lambda: not marked(j2), 15)

# ---------------------------------------------------------------- 6b. a worker that left no word: the break starts at its last sign of life
time.sleep(1.5)
p = worker(node)
assert p.returncode == 0, p.stderr
j3 = p.stdout.strip()
r2 = rec(j2)
assert r2.get('end') == r2.get('alive') == r2.get('sign') and 'no word' in r2.get('how', ''), r2    # (its agent heard SIGTERM and took its heartbeat away)
first3 = until('the first sign of life of the third worker', lambda: rec(j3).get('first'))
over = sorted((pool / 'holds').glob('break-*.json'))
assert len(over) == 2, over
s2, e2 = [int(x) for x in over[1].stem.split('-')[1:]]
assert s2 == int(r2['alive']) and s2 >= int(alive2) and e2 == int(first3) >= s2 + 1 and not (pool / hold.BREAK).exists(), (s2, e2, r2, first3)
log3 = pool / 'log' / ('node-%s.log' % j3)
until('the log of the third worker', lambda: 'deaf' in text(log3) and 'agent' in text(log3))

# ---------------------------------------------------------------- 4b. the job itself is killed: its supervisor ends the rest
until('a heartbeat of the third worker in a later second than its first', lambda: (beat(j3) or 0) >= int(first3) + 1)
os.kill(int(j3), signal.SIGKILL)
until('the end of the third worker', lambda: rec(j3).get('end'), 40)
r = rec(j3)
assert r.get('how') == 'ended' and r.get('rc') == -9 and r.get('ended_too', 0) >= 2, r
assert not marked(j3), marked(j3)
b3 = json.loads((pool / hold.BREAK).read_text())
assert b3['by'] == 'local job %s' % j3 and b3['start'] == r['sign'] == beat(j3) and first3 <= b3['start'] <= r['end'], (b3, r, beat(j3))

# ---------------------------------------------------------------- 5. the time limit; a job that is no worker of a pool; #SBATCH lines
other = tmp / 'other.sh'
other.write_text('#!/bin/bash\n#SBATCH -c 8\n#SBATCH -t 0:03\n#SBATCH -J c2v-made\necho "other job=$C2V_LOCAL_JOB arg=$1"\nsleep 600\n')
p = supply.slurm(['sbatch', '--parsable', str(other), 'A'])
assert p.returncode == 0, p.stderr
jo = p.stdout.strip()
out = state / 'job-logs' / ('c2v-made-%s.out' % jo)
ro = state / 'jobs' / ('job-%s.json' % jo)
until('the time limit of a job', lambda: json.loads(text(ro) or '{}').get('end'), 30)
r = json.loads(ro.read_text())
assert r['how'] == 'time limit' and r['rc'] == -15 and 2.5 < r['end'] - r['start'] < 12 and r['name'] == 'c2v-made', r
assert text(out).strip() == 'other job=%s arg=A' % jo, text(out)
assert json.loads((pool / hold.BREAK).read_text())['by'] == 'local job %s' % j3, 'a job that is no worker touched the break'

# ---------------------------------------------------------------- the words of `supply.py FOLDER job ...`
env = dict(os.environ)
say = subprocess.run([sys.executable, '-B', str(tree / 'pool' / 'supply.py'), str(pool), 'job', 'list'], capture_output=True, text=True, env=env, timeout=60)
assert say.returncode == 0 and 'no local job of %s is alive' % pool in say.stdout and 'BREAK since' in say.stdout, say.stdout + say.stderr
say = subprocess.run([sys.executable, '-B', str(tree / 'pool' / 'supply.py'), str(pool), 'job', 'stop'], capture_output=True, text=True, env=env, timeout=120)
assert say.returncode == 0 and 'all ended' in say.stdout and 'stand still since' in say.stdout, say.stdout + say.stderr
sub = subprocess.run([sys.executable, '-B', str(tree / 'pool' / 'supply.py'), str(state), 'job', 'submit', '--parsable', '-t', '1', '--wrap', 'echo hello'],
                     capture_output=True, text=True, env=env, timeout=60)
assert sub.returncode == 0 and sub.stdout.strip().isdigit(), sub.stdout + sub.stderr
until('a job submitted by hand', lambda: text(state / 'job-logs' / ('wrap-%s.out' % sub.stdout.strip())).strip() == 'hello')

# ---------------------------------------------------------------- 7. nothing asked a scheduler, nothing is left
assert not called.exists(), 'a Slurm command was run:\n%s' % text(called)
# (the jobs of this test are those of its own `local.state`, and their numbers are in its records: another test of
# this user may run on this machine at the same time, and its jobs are not this test's to wait for)
until('every job of this test to be over', lambda: not [j for j in local.jobs() if j['state'] == str(state)], 30)
ids = {p.stem[4:] for p in tmp.rglob('job-*.json')}
left = [(pid, local._mark(pid), ' '.join(local._argv(pid))[:300]) for pid in local._procs() if local._mark(pid) in ids and local._ns(pid) == local._ns()]
assert ids and not left, ('processes of this test\'s jobs are left (pid, job, command line; jobs alive: %s)'
                                    % [(j['job'], j['folder']) for j in local.jobs()], left)
print('port_PR1_jobs: 3 workers, a probe and 2 other jobs ran as processes of this machine; cancel, kill of the job and kill of the supervisor left '
      'nothing behind; 2 breaks closed and 1 open; no Slurm command was run')
