# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The record of a break has exact edges (rule B: node/hold.py breaks(), pool/local.py), with real processes, a
stand-in for the node agent that writes every heartbeat it gives into a list, no GPU and no model.

A break is the time a pool on the backend `local` has no worker; none of its clocks runs in it, and the clocks of
the tasks are computed from its record. So the record must say the moments themselves:
  start   the last sign of life of the worker, its last heartbeat (POOL/nodes/NODE.json, field `t`), and not the
          moment somebody noticed that it was gone
  end     the first sign of life of the next worker, its first heartbeat, and not the moment its job was started
1. The first worker of a pool ends no break; its record gets `first`, its first heartbeat.
2. A stop by the person (the worker ends by itself and takes its heartbeat away): the break starts at its last
   heartbeat. While the next job runs and its worker has given no heartbeat yet, the break is open; it ends at
   that worker's first heartbeat, to the digit. hold.shift() counts the break, and nothing before or after it.
3. A cancel: the same.
4. A crash of the worker (kill -9; its heartbeat is left behind): the break starts at the heartbeat it left.
5. A crash of worker and supervisor at once (the machine went down; no record of an end): the break starts at the
   heartbeat the worker left, not at the moment the next job found it, and is open from the start of that job.
6. Two breaks that touch are one: a worker that gives one heartbeat and is gone leaves no second record; the break
   it had ended is open again with its start, and is closed as one record.
7. A worker that never gives a heartbeat and ends: the break stays open with its start.
8. A worker that runs NO_SIGN seconds without a heartbeat: the break is ended at the moment the worker was let go,
   and POOL/alarm.log says so; no clock stands still under a worker that works.
9. `supply.py POOL job list` (the end of `tools/launch.sh POOL status`) says how many tasks were started again
   after a break: the lines of RUN/queued.jsonl with `again` 1 are the tasks, every line with `again` is one such
   start, over the runs of POOL/runs.txt.
10. No Slurm command is run; nothing is left."""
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
LOCK = _local_lock.take('port_PR1_break')            # one test of the backend `local` at a time on a machine (tests/more/_local_lock.py)

tmp = Path(tempfile.mkdtemp(prefix='port_PR1_break-')).resolve()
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
                   'SLURM_JOB_ID': '424242', 'USER': os.environ.get('USER') or 'person',
                   'PILOT_TEST_GPUS': '1'})       # a test pool on pretended cards: nothing is measured before the worker starts
import hold  # noqa: E402
import supply  # noqa: E402
import local  # noqa: E402

assert supply.SITE.backend == 'local' and supply.SIM is None
pool = tmp / 'pool'
(pool / 'log').mkdir(parents=True)
(pool / 'fake').write_text('')
TAG = 'c2v:pool:0a1b2c'
T0 = time.time()
BEAT = 1.5                                 # seconds between two heartbeats of the stand-in (the agent: 5)

# The stand-in for node/agent.py. As the agent, it writes its heartbeat whole, with the time `t`, and takes it away
# when it ends by itself (SIGTERM, or the person's stop: here the file POOL/stop). It appends every `t` it gave to
# POOL/beats-JOB.txt. MADE_DELAY: seconds before its first heartbeat. MADE_BEATS: how many it gives (then it only lives).
agent = tmp / 'agent.py'
agent.write_text('''import json, os, signal, sys, time
pool, job = sys.argv[1], os.environ['C2V_LOCAL_JOB']
stop = []
signal.signal(signal.SIGTERM, lambda *a: stop.append('TERM'))
os.makedirs(pool + '/nodes', exist_ok=True)
hb = '%s/nodes/made-%s.json' % (pool, job)
beats, n, due = open('%s/beats-%s.txt' % (pool, job), 'a'), int(os.environ.get('MADE_BEATS', '1000000')), time.time() + float(os.environ.get('MADE_DELAY', '0'))
print('agent %s starts' % job, flush=True)
while not stop and not os.path.exists(pool + '/stop'):
    if n > 0 and time.time() >= due:
        t = time.time()
        with open(hb + '.tmp', 'w') as f:
            json.dump(dict(t=t), f)
        os.replace(hb + '.tmp', hb)
        beats.write('%r\\n' % t)
        beats.flush()
        n, due = n - 1, t + ''' + repr(BEAT) + '''
    time.sleep(0.05)
try:
    os.unlink(hb)
except OSError:
    pass
print('agent %s ends by itself (%s)' % (job, stop[0] if stop else 'stop'), flush=True)
''')
node = tmp / 'node.sh'
node.write_text('#!/bin/bash\nexec %s -u %s "$1"\n' % (sys.executable, agent))


def until(what, test, limit=40.0):
    t = time.time()
    while time.time() - t < limit:
        got = test()
        if got:
            return got
        time.sleep(0.1)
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


def beats(jid):
    return [float(x) for x in text(pool / ('beats-%s.txt' % jid)).split()]


def queue():
    p = supply.slurm(['squeue', '-h', '-u', os.environ['USER'], '-o', '%i|%T|%j|%k'])
    assert p.returncode == 0, p.stderr
    return {x[0]: x[1:] for x in (line.split('|') for line in p.stdout.splitlines()) if len(x) == 4}


def marked(jid):
    return [pid for pid in local._procs() if local._mark(pid) == str(jid)]


def worker(**env):
    for k in ('MADE_DELAY', 'MADE_BEATS'):
        os.environ.pop(k, None)
    os.environ.update(env)
    p = supply.slurm(['sbatch', '--parsable', '-A', '', '-p', '', '--gres=gpu:1', '-c', '4', '--mem=5G', '-t', '600', '-J', 'c2v-gpu1', '--comment', TAG,
                      '-o', str(pool / 'log' / 'node-%j.log'), '--export=ALL,PILOT_HOME=%s' % tree, str(node), str(pool), '600'])
    assert p.returncode == 0 and p.stdout.strip().isdigit(), (p.returncode, p.stdout, p.stderr)
    return p.stdout.strip()


def ended(jid):
    until('the end of job %s' % jid, lambda: rec(jid).get('end'), 60)
    until('nothing of job %s to be left' % jid, lambda: not marked(jid) and jid not in queue(), 20)
    return rec(jid)


def seen(jid, n):
    """The worker of this job has given n heartbeats, the last of them in a later second than the one before it, and
    its supervisor has had the time to read the last."""
    until('%d heartbeats of job %s' % (n, jid), lambda: len(beats(jid)) >= n, 60)
    time.sleep(local.LOOK + 0.4)


def open_break():
    try:
        return json.loads((pool / hold.BREAK).read_text())
    except (OSError, ValueError):
        return None


def over():
    return sorted((pool / 'holds').glob('break-*.json'), key=lambda p: int(p.stem.split('-')[1]))


def shift(since, kind='codex'):
    hold._cache.clear()
    return hold.shift(pool, kind, since)


def listed():
    return subprocess.run([sys.executable, '-B', str(tree / 'pool' / 'supply.py'), str(pool), 'job', 'list'], capture_output=True, text=True, timeout=60).stdout


# ---------------------------------------------------------------- 1. the first worker of a pool ends no break
j1 = worker()
seen(j1, 3)
r = rec(j1)
assert r.get('first') == beats(j1)[0] and r.get('break_s') is None and r.get('pretend') == '1' and r['cache'].get('fill') == 'not made', (r, beats(j1))
assert open_break() is None and not over() and shift(T0) == 0.0

# ---------------------------------------------------------------- 2. a stop by the person
(pool / 'stop').write_text('')
t_stop = time.time()
r1 = ended(j1)
(pool / 'stop').unlink()
b = open_break()
assert 'ends by itself (stop)' in text(pool / 'log' / ('node-%s.log' % j1)) and r1.get('how') == 'ended' and r1.get('rc') == 0, r1
# its last heartbeat: the last it gave, or the one before when the last was given in the second before it ended
# (the supervisor looks once a second, and a worker that ends by itself takes its heartbeat away)
assert b['start'] in beats(j1)[-2:] and b['start'] == r1['sign'] and b['start'] <= t_stop + 0.2 and b['start'] < r1['end'], (b, beats(j1)[-3:], r1, t_stop)
assert b['by'] == 'local job %s' % j1 and 'ended' in b['why'], b
assert not (pool / 'nodes' / ('made-%s.json' % j1)).exists()
time.sleep(2.0)
assert abs(shift(T0) - (time.time() - b['start'])) < 1.0, 'an open break is counted up to now'
# the next job: started, listed, and no heartbeat of its worker for 4 s. The break is open all that time.
j2 = worker(MADE_DELAY='4')
t2 = time.time()
until('the second worker to live', lambda: 'agent %s starts' % j2 in text(pool / 'log' / ('node-%s.log' % j2)), 10)
time.sleep(2.0)
assert queue().get(j2) == ['RUNNING', 'c2v-gpu1', TAG] and not beats(j2), (queue(), beats(j2))
assert open_break() == b and not over(), 'the break was ended before the new worker gave a sign of life: %r %r' % (open_break(), over())
assert 'BREAK since' in listed() and 'first sign of life' in listed(), listed()
seen(j2, 2)
r2 = rec(j2)
assert open_break() is None and len(over()) == 1, (open_break(), over())
o = json.loads(over()[0].read_text())
assert o['start'] == b['start'] and o['end'] == beats(j2)[0] == r2['first'], (o, beats(j2), r2)        # to the digit
assert over()[0].name == 'break-%d-%d.json' % (int(o['start']), int(o['end'])) and o['end'] >= t2 + 3.5, (over(), t2)
assert r2['break_s'] == round(o['end'] - o['start'], 1), r2
assert 'BREAK since' not in listed(), listed()
length = o['end'] - o['start']                          # (shift reads the exact moments inside the file, not the whole seconds of its name)
assert abs(shift(T0) - length) < 1e-6, (shift(T0), o)
assert shift(o['end'] + 1.0) == 0.0 and shift(o['end']) == 0.0, 'time after the break was counted'
mid = (o['start'] + o['end']) / 2
assert abs(shift(mid) - (o['end'] - mid)) < 1e-6 and shift(mid, None) == shift(mid, 'cmd') == shift(mid), 'a clock set inside the break'
task = dict(name='t', kind='cmd', born=T0, minutes=1, grace=30, deadline=T0 + 60, hard=T0 + 90)
again = hold.claim_clock(pool, task, None, time.time())
assert abs(again['hard'] - task['hard'] - length) < 1e-3 and abs(again['deadline'] - task['deadline'] - length) < 1e-3, again

# ---------------------------------------------------------------- 3. a cancel
t_cancel = time.time()
assert supply.slurm(['scancel', j2]).returncode == 0
r2 = ended(j2)
b = open_break()
assert r2.get('how') == 'cancelled' and 'ends by itself (TERM)' in text(pool / 'log' / ('node-%s.log' % j2)), r2
assert b['start'] in beats(j2)[-2:] and b['start'] == r2['sign'] and o['end'] < b['start'] <= t_cancel + 0.5 < r2['end'] + 0.5, (b, beats(j2)[-3:], r2, t_cancel)
assert 'stopped' in b['why'] and b.get('joined') is None, b
assert len(over()) == 1

# ---------------------------------------------------------------- 4. a crash of the worker: the heartbeat it left
time.sleep(1.2)
j3 = worker()
seen(j3, 3)
assert len(over()) == 2 and json.loads(over()[1].read_text())['end'] == beats(j3)[0], over()
os.kill(int(j3), signal.SIGKILL)
t_kill = time.time()
r3 = ended(j3)
left = json.loads((pool / 'nodes' / ('made-%s.json' % j3)).read_text())['t']
b = open_break()
assert r3.get('rc') == -9 and r3.get('how') == 'ended', r3
assert b['start'] == left == beats(j3)[-1] == r3['sign'] and b['start'] <= t_kill, (b, left, beats(j3)[-2:], r3, t_kill)

# ---------------------------------------------------------------- 5. worker and supervisor at once: no word
time.sleep(1.2)
j4 = worker()
seen(j4, 2)
assert len(over()) == 3
sup = rec(j4)['supervisor']
os.kill(sup, signal.SIGSTOP)                            # (so that it cannot write the end of a worker it sees die)
os.kill(int(j4), signal.SIGKILL)
os.kill(sup, signal.SIGKILL)
t_down = time.time()
last4 = beats(j4)[-1]
time.sleep(3.0)                                         # the machine is down; nobody notices
assert rec(j4).get('end') is None and open_break() is None, 'a job that was killed with its supervisor wrote something'
j5 = worker(MADE_DELAY='3')
t5 = time.time()
r4 = rec(j4)
assert 'no word' in r4.get('how', '') and t5 - 5 <= r4.get('found') <= t5 and r4.get('sign') == max(last4, r4['alive']), (r4, last4)
b = open_break()                                        # open from the start of the job that found it, at the last sign of life
assert b and b['start'] == r4['sign'] and b['start'] <= t_down and r4['found'] - b['start'] >= 3.0, (b, r4, t_down)
assert b['by'] == 'local job %s' % j5 and 'without a word' in b['why'], b
seen(j5, 2)
assert open_break() is None and len(over()) == 4, (open_break(), over())
o5 = json.loads(over()[3].read_text())
assert o5['start'] == b['start'] and o5['end'] == beats(j5)[0] == rec(j5)['first'] and o5['end'] >= t5 + 2.5, (o5, beats(j5), t5)

# ---------------------------------------------------------------- 6. two breaks that touch are one
seen(j5, 3)
assert supply.slurm(['scancel', j5]).returncode == 0
ended(j5)
b6 = open_break()
time.sleep(1.2)
j6 = worker(MADE_BEATS='1')                             # one heartbeat, then nothing more
until('the one heartbeat of the sixth worker in its record', lambda: rec(j6).get('first'))
assert open_break() is None and len(over()) == 5, (open_break(), over())
o6 = json.loads(over()[4].read_text())
assert o6['start'] == b6['start'] and o6['end'] == beats(j6)[0] and len(beats(j6)) == 1, (o6, b6, beats(j6))
time.sleep(2.5)
os.kill(int(j6), signal.SIGKILL)                        # gone 2.5 s after its only sign of life
r6 = ended(j6)
b = open_break()
assert r6['sign'] == beats(j6)[0], r6
assert b['start'] == b6['start'] and b.get('joined') == 'break-%d-%d.json' % (int(o6['start']), int(o6['end'])), (b, b6, o6)
assert len(over()) == 4, 'the record of the break that the next one touches was kept beside it: %r' % over()
time.sleep(1.2)
j7 = worker()
seen(j7, 2)
assert open_break() is None and len(over()) == 5, (open_break(), over())
o7 = json.loads(over()[4].read_text())
assert o7['start'] == b6['start'] and o7['end'] == beats(j7)[0], (o7, b6, beats(j7))
inside = [json.loads(p.read_text()) for p in over()]
total = sum(x['end'] - x['start'] for x in inside)      # the exact moments, not the whole seconds of the names
assert abs(shift(T0) - total) < 1e-6 and not text(pool / 'alarm.log').count('counted by the whole seconds'), (shift(T0), total)

# ---------------------------------------------------------------- 7. a worker that never gives a sign and ends
seen(j7, 3)
assert supply.slurm(['scancel', j7]).returncode == 0
ended(j7)
b7 = open_break()
assert b7['start'] in beats(j7)[-2:], (b7, beats(j7)[-3:])
j8 = worker(MADE_BEATS='0')
until('the eighth worker to live', lambda: 'agent %s starts' % j8 in text(pool / 'log' / ('node-%s.log' % j8)), 10)
time.sleep(3.0)
assert open_break() == b7 and rec(j8).get('first') is None, (open_break(), rec(j8))
os.kill(int(j8), signal.SIGKILL)
r8 = ended(j8)
assert open_break() == b7 and len(over()) == 5 and r8.get('sign') is None and r8.get('first') is None, (open_break(), over(), r8)

# ---------------------------------------------------------------- 8. a worker that runs and never gives a sign
j9 = worker(MADE_BEATS='0')
t9 = time.time()
assert open_break() == b7
until('the alarm about a worker without a sign of life', lambda: 'has given no sign of life' in text(pool / 'alarm.log'), local.NO_SIGN + 20)
waited = time.time() - t9
r9 = until('the record of the ninth job to say it', lambda: rec(j9).get('no_sign') and rec(j9))
assert local.NO_SIGN - 1 <= waited < local.NO_SIGN + 6 and local.NO_SIGN <= r9['no_sign'] < local.NO_SIGN + 3, (waited, r9)
assert open_break() is None and len(over()) == 6 and queue().get(j9) == ['RUNNING', 'c2v-gpu1', TAG], (open_break(), over(), queue())
o9 = json.loads(over()[5].read_text())
assert o9['start'] == b7['start'] and r9['start'] <= o9['end'] <= r9['start'] + 2.0, (o9, b7, r9)        # ended at the moment the worker was let go
line = [x for x in text(pool / 'alarm.log').splitlines() if 'has given no sign of life' in x]
assert len(line) == 1 and line[0].split()[2].endswith('-%s' % j9) and 'is ended at its start' in line[0], line
t_c9 = time.time()
assert supply.slurm(['scancel', j9]).returncode == 0
r9 = ended(j9)
b9 = open_break()                                       # no heartbeat ever: the only sign of life the supervisor has is the end of the process
assert b9['start'] == r9['end'] and t_c9 <= b9['start'] and r9.get('sign') is None, (b9, r9, t_c9)

# ---------------------------------------------------------------- 9. `job list` counts the tasks that were started again after a break
assert 'started again' not in listed(), listed()
runs = [tmp / 'runs' / 'a run', tmp / 'runs' / 'b']
for run in runs:
    run.mkdir(parents=True)
(pool / 'runs.txt').write_text('%s\n\n%s\n%s\n%s\n' % (runs[0], runs[1], runs[0], tmp / 'runs' / 'gone'))    # (a run named twice counts once)
(runs[0] / 'queued.jsonl').write_text('{"task": "lead", "kind": "codex", "start": 1.0, "end": 2.0}\n')
assert 'started again' not in listed(), listed()
with open(runs[0] / 'queued.jsonl', 'a') as f:
    f.write('{"task": "snd", "kind": "codex", "start": 3.0, "end": 4.0, "again": 1}\n')
assert listed().splitlines()[-1] == '1 task was started again after a break', listed()
with open(runs[0] / 'queued.jsonl', 'a') as f:
    f.write('{"task": "snd", "kind": "codex", "start": 5.0, "end": 6.0, "again": 2}\nnot a record "again"\n{"task": "again", "again": 0}\n')
(runs[1] / 'queued.jsonl').write_text('{"task": "previs_lead", "again": 1}\n{"task": "late", "why": "worker gone"}\n')
assert listed().splitlines()[-1] == '2 tasks were started again after a break (3 times in all)', listed()

# ---------------------------------------------------------------- 10. nothing asked a scheduler, nothing is left
assert not called.exists(), 'a Slurm command was run:\n%s' % text(called)
# (the jobs of this test are those of its own `local.state`, and their numbers are in its records: another test of
# this user may run on this machine at the same time, and its jobs are not this test's to wait for)
until('every job of this test to be over', lambda: not [j for j in local.jobs() if j['state'] == str(state)], 30)
ids = {p.stem[4:] for p in tmp.rglob('job-*.json')}
left = [(pid, local._mark(pid), ' '.join(local._argv(pid))[:300]) for pid in local._procs() if local._mark(pid) in ids and local._ns(pid) == local._ns()]
assert ids and not left, ('processes of this test\'s jobs are left (pid, job, command line; jobs alive: %s)'
                                    % [(j['job'], j['folder']) for j in local.jobs()], left)
assert not (pool / 'local' / 'errors.log').exists(), text(pool / 'local' / 'errors.log')
import shutil  # noqa: E402
shutil.rmtree(tmp, ignore_errors=True)
print('port_PR1_break: 9 workers; a break began at the last heartbeat of its worker (a stop, a cancel, a kill, a kill with the supervisor) and '
      'ended at the first heartbeat of the next, to the digit; two that touched were one record; a worker without a sign of life left the '
      'break open, and after %d s ended it at its own start with an alarm; no Slurm command was run' % local.NO_SIGN)
