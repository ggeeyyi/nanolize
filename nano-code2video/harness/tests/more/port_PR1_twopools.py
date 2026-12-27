# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Two pools on one machine without a scheduler, and what a request of one of them ends (the bound of local.sweep()).

Stand-in workers: real processes, no model, no card, no Slurm command.

1. Two pools, A and B, each with a worker (two sites, each with a `local.state` of its own: one site has one worker
   at a time). Every request that reaches local.sweep() is made for pool A: the supply's `squeue`, a second worker
   (refused), `scancel` of A's worker, a new worker (its supervisor sweeps before it lets the job go), and
   `supply.py A job stop`. Afterwards pool B's worker, its supervisor, its session that listens and its session
   that does not are alive, with the process ids of before; B's record has no end; B's worker got no signal.
   (`squeue` lists the jobs of the whole machine; a supply takes its own by the mark, as on a cluster.)
2. ONE site, two pools: while B's worker lives, a worker for a third pool of B's site is refused with the sentence
   that names B's job. Nothing of it is started, B's worker is not touched.
3. What sweep() takes for its own, as it is today: every process of this user, in the PID namespace of the one who
   asks, whose environment holds C2V_LOCAL_JOB=N while no supervisor of a job N is alive, whichever pool, state
   folder or site N was a job of. It gets SIGTERM and, five seconds later, SIGKILL. So:
   - a process started by hand with C2V_LOCAL_JOB=N (N: a job that has ended) is ended by the next request of pool A;
   - whoever asks is not swept, nor what started it: a request of pool A that is made from inside what a job that is
     over left (a shell with that job's mark starts the request, which so carries the mark too) ends neither itself
     nor that shell, and does end a process with the same mark that did not start it;
   - when B's supervisor is killed, B's worker gets SIGTERM from the kernel and ends by itself; the two sessions it
     leaves are NOT ended by anything of pool B (nothing of B asks) and ARE ended by the next request of pool A;
   - a process without the variable, and a job of pool A that has its supervisor, live on;
   - a process id that belongs to another process by the time of the signal is not signalled: the sweep reads the
     mark of what it is about to end once more. (Made by hand: the first reading of one process without the variable
     is answered with the mark of a job that is over, the later ones truthfully.)
   - a job that starts WHILE a request sweeps lives on. The gap is made by hand: just before every reading of /proc
     that the request makes after its first, a job is started and is waited for until its process carries the mark.
     (A sweep that goes by a list of the jobs made before it reads the marks ends such a job: pool/local.py did,
     in an earlier version.)
   - the second signal, SIGKILL, goes only to a process that is still the one that was told to end: after the five
     seconds its start time and its mark are read again. Made by hand, twice. (a) A process of this test that does
     not listen to SIGTERM, whose first two readings are answered with the mark of a job that is over and the later
     ones truthfully (the id went to another process after the first signal): it lives on. (b) A marked process
     whose start time is answered wrongly in the look before the first signal (the id was another process's then):
     that sweep leaves it alone, the next one ends it. And (c) made for real where this user can have a PID
     namespace of its own, in which the test may choose the next process id: a marked process ends at SIGTERM, a
     process of the test's own takes its id inside the five seconds that another marked process keeps the sweep
     waiting, and lives on. (NOT MADE where `unshare` gives no such namespace: the last line then says so.)
     And (d) an id that names no process any more at that look (the process ended at SIGTERM and its parent took it
     out of the table: the id is free for any new process of the machine) gets no second signal. The signals the
     sweep sends are noted, and its look at the id. (NOT MADE in a run where the process was still in the table at
     that look, its parent being late: the row then says nothing about the second signal, and the last line says
     NOT MADE with the reason.)
4. The bound is the PID namespace: a process in another PID namespace that carries C2V_LOCAL_JOB=N and has no
   supervisor is seen in /proc by this one, is not listed by jobs() and is not ended by sweep(). (NOT MADE where
   `unshare` cannot make a PID namespace for this user.)
5. The lock of the tests (tests/more/_local_lock.py): a second taker does not get it while the first holds it and
   ends with the exit code 124 and ONE line on stderr that begins `NOT RUN` and names the holder; a taker that
   waits gets it when the holder is killed; a lock file that is a link is refused. The wait ends before a runner's
   limit for the test: 600 s under the 900 s of tests/ckloop.sh, and the limit minus 120 s (at least 5 s) under a
   shorter CK_LIMIT; a taker with the wait of the tree under `timeout LIMIT` ends by itself, with its line.
6. `supply.py POOL job stop` answers 0 only when a sweep after its last wait finds nothing and nothing it ended is
   left on this machine (on that answer the launcher's `stop` makes the login copies of the sessions empty):
   - a clean stop (no job of the pool, nothing a dead job left) makes ONE sweep and no look after it: the sweeps of
     a `job stop` asked in this process are counted;
   - a process a dead job left that is still in the process table after it was ended (a zombie of this test): the
     answer is 1 and names it; when it is gone the answer is 0;
   - what the value of local.SWEEPS is for. That stop is one round of `job stop` at its longest (the sweep waits
     out its seconds after SIGTERM, the stop its seconds after SIGKILL) and its seconds are measured. local.SWEEPS
     such rounds end inside the wait for the lock of these tests under the limit of tests/ckloop.sh for one test,
     and that wait inside that limit: a `job stop` at its worst does not make the test behind it end `NOT RUN`.
     (Not the digit: a value that fits passes, one that does not fails here.)
   - a process a dead job left that starts another one when it is told to end: the other one is ended too, by the
     next sweep of the same `job stop`, and is not alive at the answer 0;
   - one that starts another every time: after local.SWEEPS sweeps that each found one, the answer is 1 and names
     the one that is there.
7. No Slurm command is run; nothing is left."""
import atexit
import contextlib
import io
import json
import os
import re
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
LOCK = _local_lock.take('port_PR1_twopools')            # one test of the backend `local` at a time on a machine

tmp = Path(tempfile.mkdtemp(prefix='port_PR1_twopools-')).resolve()
made_path, made = _site_made.write(tmp / 'made', siteconf.KINDS)
SA, SB = tmp / 'state-a', tmp / 'state-b'
for name, state in (('a', SA), ('b', SB)):
    site = dict(made, backend='local', local=_port_PR1.group(siteconf, state))
    del site['slurm']
    (tmp / ('site-%s.json' % name)).write_text(json.dumps(site))
called = tmp / 'slurm-calls.log'
for name in ('sbatch', 'squeue', 'scancel', 'sacct', 'srun'):
    f = tmp / 'made' / 'bin' / name
    f.write_text('#!/bin/sh\necho "%s $*" >> %s\nexit 127\n' % (name, called))
    f.chmod(0o755)
for k in list(os.environ):
    if k.startswith(('PILOT_', 'SUPPLY_', 'SLURM_', 'SBATCH_')) or k == 'C2V_LOCAL_JOB':
        del os.environ[k]
os.environ.update({siteconf.ENV: str(tmp / 'site-a.json'), 'PATH': '%s:%s' % (tmp / 'made' / 'bin', os.environ.get('PATH', '/usr/bin:/bin')),
                   'USER': os.environ.get('USER') or 'person', 'PILOT_TEST_GPUS': '2'})
ENV_B = dict(os.environ, **{siteconf.ENV: str(tmp / 'site-b.json')})
import supply  # noqa: E402
import local  # noqa: E402

assert supply.SITE.backend == 'local' and supply.SIM is None and local.state_dir() == str(SA)
A, B, C = tmp / 'pool-a', tmp / 'pool-b', tmp / 'pool-c'
TAG = {A: 'c2v:poola:0a1b2c', B: 'c2v:poolb:0d4e5f', C: 'c2v:poolc:0a9b8c'}
for pool in (A, B, C):
    (pool / 'log').mkdir(parents=True)
    (pool / 'fake').write_text('')        # test pools on pretended cards: the machine is not measured, its cache not filled
ME = os.getpid()
STARTED = []                                            # what this test started by hand


def tidy():
    """A test that fails half way leaves no job behind for the tests that follow it on this machine."""
    if os.getpid() != ME:
        return
    for j in local.jobs():
        if j['state'] in (str(SA), str(SB)):
            local._kill(j['sup'], signal.SIGTERM)
    for p in STARTED:
        if p.poll() is None:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except OSError:
                pass


atexit.register(tidy)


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


def rec(pool, jid):
    try:
        return json.loads((pool / 'local' / ('job-%s.json' % jid)).read_text())
    except (OSError, ValueError):
        return {}


def alive(pid):
    p = local._procs().get(int(pid))
    return bool(p and p[1] != 'Z')


def marked(jid):
    """The processes that carry the mark of this job, without the one-second sleeps of the stand-in's heartbeat."""
    return sorted(pid for pid in local._procs() if local._mark(pid) == str(jid) and local._argv(pid) != ['sleep', '1'])


def family(jid):
    """The processes of a job that stay: those seen in three looks (the stand-in's heartbeat starts short ones every second)."""
    seen = None
    for _ in range(3):
        now = set(marked(jid))
        seen = now if seen is None else seen & now
        time.sleep(0.4)
    return sorted(seen)


def job_of(jid):
    return next((j for j in local.jobs() if j['job'] == int(jid)), None)


def cli(pool, *words, env=None, limit=180):
    """`supply.py POOL job WORDS` as a process of its own, under the site of `env`."""
    return subprocess.run([sys.executable, '-B', str(tree / 'pool' / 'supply.py'), str(pool), 'job'] + [str(w) for w in words],
                          capture_output=True, text=True, timeout=limit, env=env)


# a stand-in for node/head.sh and the agent it execs: a session that listens, one that does not, a heartbeat
node = tmp / 'node.sh'
node.write_text('''#!/bin/bash
echo "node job=${C2V_LOCAL_JOB:-none} pid=$$ pool=$1"
setsid sleep 600 &
setsid bash -c 'trap "" TERM; echo "deaf $$"; sleep 600' &
mkdir -p "$1/nodes"
export BEAT="$1/nodes/made-$C2V_LOCAL_JOB.json"
exec bash -c 'trap "rm -f $BEAT; echo got TERM; exit 0" TERM; echo "agent $$"
              while :; do date "+{\\"t\\": %s.%N}" > "$BEAT.tmp"; mv "$BEAT.tmp" "$BEAT"; sleep 1 & wait $!; done'
''')


def worker(pool, env=None):
    return cli(pool, 'submit', '--parsable', '-A', '', '-p', 'no-such-queue', '--gres=gpu:8', '-c', '4', '--mem=5G', '-t', '600', '-J', 'c2v-gpu8',
               '--comment', TAG[pool], '-o', pool / 'log' / 'node-%j.log', '--export=ALL,PILOT_HOME=%s' % tree, node, pool, '600', env=env)


def started(pool, env=None):
    p = worker(pool, env)
    assert p.returncode == 0 and p.stdout.strip().isdigit(), (p.returncode, p.stdout, p.stderr)
    jid = p.stdout.strip()
    log = pool / 'log' / ('node-%s.log' % jid)
    until('the log of worker %s' % jid, lambda: 'deaf' in text(log) and 'agent' in text(log))
    until('the family of worker %s' % jid, lambda: len(marked(jid)) >= 3)       # the agent, the session that listens, the one that does not
    return jid, log


def queue():
    p = supply.slurm(['squeue', '-h', '-u', os.environ['USER'], '-o', '%i|%T|%j|%k'])
    assert p.returncode == 0, p.stderr
    return {x[0]: x[1:] for x in (line.split('|') for line in p.stdout.splitlines()) if len(x) == 4}


def ended(pool, jid):
    until('job %s to be over' % jid, lambda: not job_of(jid) and not marked(jid) and rec(pool, jid).get('end'), 60)


# ---------------------------------------------------------------- 1. two pools with a worker each; every request is A's
jb, logb = started(B, ENV_B)
supb = job_of(jb)['sup']
famb = family(jb)
assert job_of(jb)['state'] == str(SB) and job_of(jb)['folder'] == str(B / 'local') and int(jb) in famb and len(famb) >= 3, (job_of(jb), famb)


def b_lives(after):
    assert alive(supb) and job_of(jb) and job_of(jb)['sup'] == supb and job_of(jb)['running'], 'after %s: the supervisor of pool B\'s worker: %s' % (after, job_of(jb))
    assert set(famb) <= set(marked(jb)) and all(alive(pid) for pid in famb), 'after %s: the processes of pool B\'s worker were %s and are %s' % (after, famb, marked(jb))
    assert rec(B, jb).get('end') is None and 'got TERM' not in text(logb), 'after %s: pool B\'s worker was told to end: %s %s' % (after, rec(B, jb), text(logb))


ja, loga = started(A)                                   # (another site: its own state folder, so a worker of its own)
assert job_of(ja)['state'] == str(SA) and job_of(ja)['folder'] == str(A / 'local')
b_lives('the start of a worker of pool A')
q = queue()                                             # the list is the machine's: both jobs, each with its mark
assert q.get(ja) == ['RUNNING', 'c2v-gpu8', TAG[A]] and q.get(jb) == ['RUNNING', 'c2v-gpu8', TAG[B]], q
b_lives('`squeue` of pool A')
p = worker(A)
assert p.returncode == 1 and 'this machine has one worker at a time and job %s ' % ja in p.stderr, (p.returncode, p.stdout, p.stderr)
b_lives('a second worker of pool A, refused')
p = supply.slurm(['scancel', ja])
assert p.returncode == 0, p.stderr
ended(A, ja)
assert rec(A, ja).get('how') == 'cancelled', rec(A, ja)
b_lives('`scancel` of pool A\'s worker')
ja2, loga2 = started(A)
assert rec(A, ja2).get('swept') == 0, rec(A, ja2)
b_lives('a new worker of pool A (its supervisor sweeps)')
assert supply.slurm(['scancel', ja2]).returncode == 0
ended(A, ja2)
p = cli(A, 'stop')
assert p.returncode == 0 and p.stdout.strip().splitlines()[0] == 'local jobs of the pool: all ended', (p.returncode, p.stdout, p.stderr)
b_lives('`supply.py A job stop`')

# ---------------------------------------------------------------- 2. one site, two pools: one worker at a time, the other is not touched
p = worker(C, ENV_B)
assert p.returncode == 1 and 'this machine has one worker at a time and job %s ' % jb in p.stderr, (p.returncode, p.stdout, p.stderr)
assert not list(C.glob('local/job-*.json')) and not [j for j in local.jobs() if j['folder'] == str(C / 'local')], 'a refused worker left something'
b_lives('a worker for a second pool of pool B\'s site, refused')

# ---------------------------------------------------------------- 3. what the sweep takes for its own
ja3, loga3 = started(A)                                 # a job of pool A that has its supervisor
fama3 = family(ja3)
plain = subprocess.Popen(['sleep', '600'], start_new_session=True)                                             # no variable
hand = subprocess.Popen(['sleep', '600'], env=dict(os.environ, C2V_LOCAL_JOB=ja), start_new_session=True)      # the number of a job that is over
# (a process shows its environment a moment after it was started: until then it shows none)
until('the process started by hand to show its mark', lambda: local._mark(hand.pid) == ja and local._argv(plain.pid) == ['sleep', '600'], 10)
STARTED += [plain, hand]
assert local._mark(plain.pid) is None and not job_of(ja)
t0 = time.time()
p = cli(A, 'cancel', '0')                               # a request of pool A that names no job: only its sweep works
assert p.returncode == 0, (p.returncode, p.stdout, p.stderr)
assert hand.wait(timeout=20) == -signal.SIGTERM, 'a process with C2V_LOCAL_JOB of a job without a supervisor was not ended by SIGTERM: %s' % hand.returncode
assert plain.poll() is None and set(fama3) <= set(marked(ja3)) and job_of(ja3)['running'], 'the sweep ended more than its own'
b_lives('a sweep of pool A that ended a process started by hand')

# whoever asks is never swept, nor what started it. A shell that carries the mark of a job that is over starts a request
# of pool A (so the request carries that mark too); a third process with the same mark stands beside them.
beside = subprocess.Popen(['sleep', '600'], env=dict(os.environ, C2V_LOCAL_JOB=ja), start_new_session=True)
until('the process beside to show its mark', lambda: local._mark(beside.pid) == ja, 10)
said = tmp / 'asked-from-inside.txt'
inside = subprocess.Popen(['bash', '-c', '"$@"; echo "rc $?" > "$0"; exec sleep 600', str(said), sys.executable, '-B', str(tree / 'pool' / 'supply.py'),
                           str(A), 'job', 'cancel', '0'], env=dict(os.environ, C2V_LOCAL_JOB=ja), start_new_session=True,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
STARTED += [beside, inside]
until('the answer to a request made from inside what a job that is over left', lambda: text(said).strip() or inside.poll() is not None, 60)
assert text(said).strip() == 'rc 0' and inside.poll() is None and local._mark(inside.pid) == ja, \
    ('a request of pool A made by a process that carries the mark of a job that is over was ended by its own sweep, or the shell that started it was '
     '(the request ended with: %r; the shell: %s)' % (text(said).strip(), inside.poll()))
assert beside.wait(timeout=20) == -signal.SIGTERM, 'the same request did not end the process with that mark which did not start it: %s' % beside.returncode
assert plain.poll() is None and set(fama3) <= set(marked(ja3)) and job_of(ja3)['running'], 'the sweep ended more than its own'
os.killpg(inside.pid, signal.SIGKILL)                   # (the next request of anybody else would end it: it carries the mark of a job that is over)
inside.wait(timeout=20)
print('3 ok (who asks): a request made from inside what a job that was over had left ended neither itself nor the shell that started it, '
      'and ended the process with the same mark beside them')

os.kill(supb, signal.SIGKILL)                           # pool B's supervisor is killed: nothing of pool B asks anything from here on
until('pool B\'s worker to end by itself', lambda: 'got TERM' in text(logb) and not alive(jb), 30)
until('what pool B\'s dead job left to be its two sessions', lambda: set(marked(jb)) == set(famb) - {int(jb)}, 10)
left = marked(jb)
assert not job_of(jb) and len(left) >= 2, ('what pool B\'s dead job left', left, famb)
time.sleep(3)
assert marked(jb) == left, 'what pool B\'s dead job left went away by itself: %s' % marked(jb)
t0 = time.time()
p = cli(A, 'cancel', '0')
took = time.time() - t0
assert p.returncode == 0, (p.returncode, p.stdout, p.stderr)
until('what pool B\'s dead job left to be ended by a request of pool A', lambda: not marked(jb), 15)
assert took >= 4.5, 'the session that does not listen was not given its five seconds: the request took %.1f s' % took
assert rec(B, jb).get('end') is None, rec(B, jb)        # (nobody wrote the end of that job: its supervisor is dead)
assert plain.poll() is None and set(fama3) <= set(marked(ja3)) and job_of(ja3)['running'], 'the sweep ended more than its own'

# a job that starts while a request sweeps: the gap, made by hand
real_procs, gap, inside = local._procs, [], []


def reading():
    """local._procs, with a job started and marked just before every reading after the first one of a request."""
    reading.n += 1
    if reading.n > 1 and not inside:
        inside.append(1)
        local._procs = real_procs                       # (the start reads /proc too: without a gap in it)
        try:
            p = supply.slurm(['sbatch', '--parsable', '-J', 'gap', '--wrap', 'sleep 600'])
            assert p.returncode == 0 and p.stdout.strip().isdigit(), (p.returncode, p.stdout, p.stderr)
            until('the job started in the gap to carry its mark', lambda: local._mark(int(p.stdout.strip())) == p.stdout.strip(), 20)
            gap.append(p.stdout.strip())
        finally:
            local._procs = reading
            inside.pop()
    return real_procs()


reading.n = 0
local._procs = reading
try:
    q = queue()                                         # the supply's `squeue`: the list, then the sweep
finally:
    local._procs = real_procs
assert gap, 'the request read /proc once only: no gap was made'
for g in gap:
    r = json.loads((SA / 'jobs' / ('job-%s.json' % g)).read_text())
    assert alive(g) and local._mark(int(g)) == g and job_of(g) and job_of(g)['running'] and r.get('end') is None, \
        ('a job that started while a request swept was ended (%d jobs were started in the gaps of one request: %s)' % (len(gap), gap), g, job_of(g), r)
assert supply.slurm(['scancel'] + gap).returncode == 0
until('the jobs started in the gaps to be over', lambda: not any(job_of(g) or alive(g) for g in gap), 60)
assert plain.poll() is None and set(fama3) <= set(marked(ja3)) and job_of(ja3)['running'], 'the sweep ended more than its own'

# a process id that is another process by the time of the signal: the first reading of `plain` says "a job that is over"
real_mark, asked = local._mark, []


def first_wrong(pid):
    if pid == plain.pid:
        asked.append(pid)
        if len(asked) == 1:
            return ja
    return real_mark(pid)


local._mark = first_wrong
try:
    swept = local.sweep()
finally:
    local._mark = real_mark
assert len(asked) >= 2 and plain.pid not in swept and plain.poll() is None, \
    ('a process whose id had been read as marked was signalled without a second look (looks at it: %d, ended: %s)' % (len(asked), swept))
assert set(fama3) <= set(marked(ja3)) and job_of(ja3)['running'], 'the sweep ended more than its own'

# the second signal goes only to what is still the process that was told to end
DEAF = 'import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); print("deaf", flush=True); time.sleep(600)'


def deaf(**env):
    p = subprocess.Popen([sys.executable, '-c', DEAF], env=dict(os.environ, **env), stdout=subprocess.PIPE, text=True, start_new_session=True)
    STARTED.append(p)
    assert p.stdout.readline().strip() == 'deaf'
    return p


# (a) the mark: the first two readings of a process without the variable say "a job that is over", the later ones the truth
taken, asked2 = deaf(), []


def two_wrong(pid):
    if pid == taken.pid:
        asked2.append(pid)
        if len(asked2) <= 2:
            return ja
    return real_mark(pid)


local._mark = two_wrong
t0 = time.time()
try:
    swept = local.sweep()
finally:
    local._mark = real_mark
assert taken.pid in swept and time.time() - t0 >= 4.5, ('the case was not made: the process was not told to end, or not waited for', swept, time.time() - t0)
time.sleep(0.5)
assert len(asked2) >= 3 and taken.poll() is None, ('a process whose id was read as marked at the first signal and not five seconds later got SIGKILL '
                                                 'without a second look (looks at it: %d, its end: %s)' % (len(asked2), taken.poll()))
taken.kill()
taken.wait(timeout=20)

# (b) the start time: the look the sweep takes the start times from says another one for a marked process
late = deaf(C2V_LOCAL_JOB=ja)
until('the marked process that does not listen to show its mark', lambda: local._mark(late.pid) == ja, 10)
true_procs, looks = local._procs, []


def another_start():
    got = true_procs()
    looks.append(1)
    if len(looks) == 2 and late.pid in got:
        p = got[late.pid]
        got[late.pid] = (p[0], p[1], p[2] - 1)
    return got


local._procs = another_start
try:
    swept = local.sweep()
finally:
    local._procs = true_procs
time.sleep(0.5)
assert late.pid in swept and len(looks) == 2 and late.poll() is None, ('a marked process whose id was another process\'s at the look before the first signal got SIGKILL: '
                                                                       'the start time was not read again (looks at /proc: %d, its end: %s)' % (len(looks), late.poll()))
swept = local.sweep()                                   # the next sweep is told the truth and ends it: SIGTERM, five seconds, SIGKILL
assert late.pid in swept and late.wait(timeout=20) == -signal.SIGKILL, (swept, late.returncode)

# (c) for real, in a PID namespace of this test's own: there it may choose the next process id
swap = tmp / 'swap.py'
swap.write_text(r'''"""(tests/more/port_PR1_twopools.py) The first process of a PID namespace of its own. A marked process ends at the sweep's
first signal; a process of this script takes its id while the sweep waits for a marked one that does not listen; what
the second signal does is printed."""
import json
import os
import subprocess
import sys
import threading
import time

sys.path.insert(0, sys.argv[1])
import c2vtree  # noqa: E402,F401
import local  # noqa: E402

out, why, z = dict(made=False), [], []
try:
    assert os.getpid() == 1, 'not the first process of a PID namespace (its id is %d)' % os.getpid()
    env = dict(os.environ, C2V_LOCAL_JOB='777777')
    x = subprocess.Popen(['sleep', '600'], env=env)
    y = subprocess.Popen([sys.executable, '-c', 'import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); print("deaf", flush=True); time.sleep(600)'],
                         env=env, stdout=subprocess.PIPE, text=True)
    assert y.stdout.readline().strip() == 'deaf'
    t0 = time.time()
    while not (local._mark(x.pid) == '777777' and local._mark(y.pid) == '777777'):
        assert time.time() - t0 < 10, 'the marks do not show'
        time.sleep(0.1)

    def take():
        try:
            x.wait()
            for _ in range(50):
                with open('/proc/sys/kernel/ns_last_pid', 'w') as f:
                    f.write(str(x.pid - 1))
                p = subprocess.Popen(['sleep', '600'])
                if p.pid == x.pid:
                    z.append(p)
                    return
                p.kill()
                p.wait()
            why.append('the id of the ended process was not given to a new one in 50 tries')
        except BaseException as e:
            why.append('%s: %s' % (type(e).__name__, e))

    t = threading.Thread(target=take)
    t.start()
    t0 = time.time()
    swept = local.sweep()
    took = time.time() - t0
    t.join(30)
    time.sleep(0.5)
    out = dict(made=bool(z), swept=swept, x=x.pid, y=y.pid, took=took, z_alive=bool(z) and z[0].poll() is None, y_end=y.poll())
except BaseException as e:
    why.append('%s: %s' % (type(e).__name__, e))
out['why'] = '; '.join(why)
print(json.dumps(out), flush=True)
os._exit(0)
''')
p = subprocess.run(['unshare', '-U', '-r', '-p', '-f', '--mount-proc', sys.executable, '-B', str(swap), str(tree)], capture_output=True, text=True, timeout=180)
try:
    got = json.loads(p.stdout.strip().splitlines()[-1])
except (ValueError, IndexError):
    got = dict(made=False, why='`unshare -U -r -p -f --mount-proc` ended with %s: %s' % (p.returncode, (p.stderr.strip().splitlines() or ['no word'])[-1][:200]))
if got.get('made'):
    assert got['x'] in got['swept'] and got['y'] in got['swept'] and got['took'] >= 4.5 and got['y_end'] == -signal.SIGKILL, ('the case was not made', got)
    assert got['z_alive'], ('a process of the test\'s own that had taken the id of a process ended by the first signal got the second signal, SIGKILL', got)
    hands = 'a process that took the id of one ended by the first signal, in a PID namespace of the test\'s own, lived on'
else:
    hands = 'NOT MADE here (%s): a real change of hands of a process id between the two signals' % (got.get('why') or 'no word')
assert set(fama3) <= set(marked(ja3)) and job_of(ja3)['running'], 'the sweep ended more than its own'

# (d) an id that names no process any more at the look before the second signal: nothing is sent to it. The case is
# made when the parent has taken the ended process out of the table by that look. The row notes the look itself, and
# what the id named when a signal went to it; in a run where the case was not made it asserts nothing about the
# second signal and says NOT MADE.
KEEPER = ('import os, subprocess, sys; p = subprocess.Popen(["sleep", "600"], env=dict(os.environ, C2V_LOCAL_JOB=sys.argv[1])); '
          'print(p.pid, flush=True); p.wait()')
keeper = subprocess.Popen([sys.executable, '-c', KEEPER, ja], stdout=subprocess.PIPE, text=True, start_new_session=True)   # (it takes its child out of the table at once)
STARTED.append(keeper)
gone = int(keeper.stdout.readline())
until('the marked process whose parent waits for it to show its mark', lambda: local._mark(gone) == ja, 10)
real_kill, real_same, sent, at_look = local._kill, local._same, [], []


def noted(pid, sig):
    sent.append((pid, sig, os.path.exists('/proc/%d' % pid)))          # (the third: whether the id named a process when the signal went)
    return real_kill(pid, sig)


def looked(pid, born, mark):
    if pid == gone:
        at_look.append(os.path.exists('/proc/%d' % pid))               # whether the id names a process at the look before the second signal
    return real_same(pid, born, mark)


local._kill, local._same = noted, looked
try:
    swept = local.sweep()
finally:
    local._kill, local._same = real_kill, real_same
assert gone in swept and (gone, signal.SIGTERM, True) in sent and keeper.wait(timeout=20) == 0 and not os.path.exists('/proc/%d' % gone), \
    ('the stand-in did not do its part: a marked process that ends at the first signal and is taken out of the table by its parent', swept, sent, keeper.poll())
killed = [s for s in sent if s[:2] == (gone, signal.SIGKILL)]
if at_look == [False] or [s for s in killed if not s[2]]:              # the case: no process at the look (or a second signal that in fact went to a free id)
    assert not killed, ('SIGKILL was sent to a process id that named no process at the look before it: the id of a process that ended at the first '
                        'signal is free for any new process of this machine (signals of the sweep, with what the id named then: %s; the look: %s)' % (sent, at_look))
    free = 'the second signal went to no id that named no process any more at the look before it'
else:
    free = 'NOT MADE here (%s): an id that names no process at the look before the second signal' % (
        'the process that ended at the first signal was still in the process table at that look: its parent had not taken it out when the sweep\'s wait ended'
        if at_look == [True] else 'the sweep looked at the id %d times before a second signal' % len(at_look))
assert set(fama3) <= set(marked(ja3)) and job_of(ja3)['running'], 'the sweep ended more than its own'

# ---------------------------------------------------------------- 4. the bound is the PID namespace
other = 'NOT MADE here (`unshare` made no PID namespace for this user): a marked process in another PID namespace'
box = subprocess.Popen(['unshare', '-U', '-r', '-p', '-f', 'env', 'C2V_LOCAL_JOB=%s' % ja, 'sleep', '600'], start_new_session=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
STARTED.append(box)
try:
    inner = until('the process in a PID namespace of its own', lambda: [pid for pid, v in local._procs().items()
                                                                        if v[0] == box.pid and local._argv(pid)[:1] == ['sleep']] or box.poll() is not None, 10)
except AssertionError:
    inner = True
if isinstance(inner, list) and local._ns(inner[0]) and local._ns(inner[0]) != local._ns():
    pid = inner[0]
    until('the process in the other PID namespace to show its mark', lambda: local._mark(pid) == ja, 10)
    p = cli(A, 'cancel', '0')
    assert p.returncode == 0 and alive(pid) and box.poll() is None, 'a process in another PID namespace was ended by the sweep'
    assert pid not in [j['sup'] for j in local.jobs()] and pid not in local.sweep()
    assert alive(pid), 'a process in another PID namespace was ended by the sweep'
    other = ('a process in another PID namespace that carries the mark of a job without a supervisor is seen in /proc with its mark, '
             'is not listed and is not ended by the sweep')
try:
    os.killpg(box.pid, signal.SIGKILL)
except OSError:
    pass
box.wait(timeout=20)

assert supply.slurm(['scancel', ja3]).returncode == 0
ended(A, ja3)
plain.kill()
plain.wait(timeout=20)

# ---------------------------------------------------------------- 5. the lock of the tests
lock = tmp / 'a.lock'
take = ('import sys, time; sys.path.insert(0, %r); import _local_lock; '
        '_local_lock.take(sys.argv[1], wait=None if sys.argv[2] == "-" else float(sys.argv[2]), path=sys.argv[3]); '
        'print("got", flush=True); time.sleep(float(sys.argv[4]))' % str(tree / 'tests' / 'more'))


def taker(who, wait, hold, path=lock):
    return subprocess.Popen([sys.executable, '-B', '-c', take, who, str(wait), str(path), str(hold)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


first = taker('first', 5, 600)
assert first.stdout.readline().strip() == 'got'
second = taker('second', 1, 0)
out, err = second.communicate(timeout=30)
assert second.returncode == 124 and out == '' and err.count('\n') == 1 and err.startswith('NOT RUN second: ') \
    and 'first, pid %d, since ' % first.pid in err and 'no result about the tree' in err, (second.returncode, out, err)
# the wait of the tree, under a runner's limit: the taker ends by itself before `timeout` ends it, and says why
LIMIT = 127
plain_env = {k: v for k, v in os.environ.items() if k != 'CK_LIMIT'}
waits = {limit: subprocess.run([sys.executable, '-B', '-c', 'import sys; sys.path.insert(0, %r); import _local_lock; print(_local_lock.WAIT)' % str(tree / 'tests' / 'more')],
                               capture_output=True, text=True, timeout=60, env=dict(plain_env, **({'CK_LIMIT': str(limit)} if limit else {}))).stdout.strip()
         for limit in (None, 900, 300, LIMIT, 60)}
assert waits == {None: '600.0', 900: '600.0', 300: '180.0', LIMIT: '7.0', 60: '5.0'}, ('the wait for the lock under a runner\'s limit', waits)
t0 = time.time()
p = subprocess.run(['timeout', str(LIMIT), sys.executable, '-B', '-c', take, 'limited', '-', str(lock), '0'], capture_output=True, text=True, timeout=LIMIT + 30,
                   env=dict(plain_env, CK_LIMIT=str(LIMIT)))
assert p.returncode == 124 and time.time() - t0 < LIMIT - 60 and p.stdout == '' and p.stderr.count('\n') == 1 and p.stderr.startswith('NOT RUN limited: ') \
    and 'for the 7 s this test waits (first, pid %d, since ' % first.pid in p.stderr, \
    ('a taker with the wait of the tree under `timeout %d`: it did not end by itself with its line' % LIMIT, p.returncode, time.time() - t0, p.stdout, p.stderr)
third = taker('third', 60, 0)
time.sleep(2)
assert third.poll() is None, 'a second taker got the lock while the first held it'
first.kill()                                            # a test that is killed gives the lock back
first.wait(timeout=20)
out, err = third.communicate(timeout=30)
assert third.returncode == 0 and out.strip() == 'got' and 'third waited ' in err, (third.returncode, out, err)
assert text(lock).startswith('third, pid %d, since ' % third.pid), text(lock)
(tmp / 'target').write_text('')
(tmp / 'link.lock').symlink_to(tmp / 'target')
linked = taker('linked', 1, 0, tmp / 'link.lock')
out, err = linked.communicate(timeout=30)
assert linked.returncode not in (0, None) and 'cannot be opened' in err and text(tmp / 'target') == '', (linked.returncode, out, err)
assert _local_lock.PATH == '/tmp/c2v-local-tests-%d.lock' % os.getuid() and text(_local_lock.PATH).startswith('port_PR1_twopools, pid %d, since ' % ME)
# tests/more/port_PR1_stop.py starts no local job, but its `stop` of a local pool sweeps: it takes the lock before that
src = text(tree / 'tests' / 'more' / 'port_PR1_stop.py')
assert 0 < src.find("LOCK = _local_lock.take('port_PR1_stop')") < src.find("run('bash', launcher, loc, 'stop')"), \
    'tests/more/port_PR1_stop.py asks for `job stop` of a local pool before it holds the lock of the tests of the backend'

# ---------------------------------------------------------------- 6. `job stop` answers 0 only when nothing a dead job left is there
def stop():
    p = cli(A, 'stop')
    lines = p.stdout.strip().splitlines()
    assert lines and lines[0].startswith('local jobs of the pool: all ended'), (p.returncode, p.stdout, p.stderr)
    return p.returncode, lines[0]


def counted_stop():
    """`job stop` of pool A asked in this process, as `supply.py A job stop` asks it: (its answer, its first line, the
    sweeps it made in their order: True for a sweep that ends what it finds, False for a look)."""
    real, calls, words = local.sweep, [], io.StringIO()

    def counting(end=True):
        calls.append(end)
        return real(end)

    local.sweep = counting
    try:
        with contextlib.redirect_stdout(words):
            rc = local.job(str(A), ['stop'])
    finally:
        local.sweep = real
    return rc, (words.getvalue().strip().splitlines() or [''])[0], calls


rc, line, sweeps = counted_stop()                       # a clean stop: no job of the pool lives, nothing a dead job left is there
assert rc == 0 and line == 'local jobs of the pool: all ended' and sweeps == [True], \
    ('a clean `job stop` made other sweeps than the one (True: a sweep, False: a look)', rc, line, sweeps)

zombie = subprocess.Popen(['sleep', '600'], env=dict(os.environ, C2V_LOCAL_JOB=ja), start_new_session=True)     # ended, and not taken out of the table by its parent
STARTED.append(zombie)
until('the process that will stay in the table to show its mark', lambda: local._mark(zombie.pid) == ja, 10)
t0 = time.time()
rc, line = stop()
round_s = time.time() - t0                              # one round of `job stop` at its longest, and a second sweep that finds nothing
assert rc == 1 and line == 'local jobs of the pool: all ended; 1 processes that dead jobs had left were ended; 1 of them are still there: [%d]' % zombie.pid, \
    ('`job stop` with a process that a dead job left still in the process table', rc, line)
assert zombie.wait(timeout=20) == -signal.SIGTERM
rc, line = stop()
assert rc == 0 and line == 'local jobs of the pool: all ended', (rc, line)

# What the value of local.SWEEPS is for. `job stop` gives up after that many rounds that each found something, and a
# round is as long as the one just measured when what it finds stays in the process table to the end of both waits
# (the stop said so itself: "still there"). A test of the backend holds the lock of these tests while its `job stop`
# runs; the test behind it waits for the lock as long as _local_lock says, and that wait ends before the limit a
# runner gives one test (tests/ckloop.sh). So local.SWEEPS rounds at their longest end inside that wait, and that wait
# inside that limit. With a bound that does not, one process that starts another every time it is told to end makes
# the test behind end `NOT RUN`, or run into the runner's limit.
m = re.search(r'^limit=\$\{CK_LIMIT:-(\d+)\}', text(tree / 'tests' / 'ckloop.sh'), re.M)
assert m, 'tests/ckloop.sh does not name its limit for one test as it did (a line that begins limit=${CK_LIMIT:-N}): this row has to be read again'
runner = float(m.group(1))
lock_wait, worst = _local_lock._wait(runner), local.SWEEPS * round_s
assert worst < lock_wait < runner, \
    ('local.SWEEPS = %d: that many rounds of `job stop` that each find something take %.0f s at their longest (one round, measured here: %.1f s). That is not '
     'inside the %.0f s a test waits for the lock of the tests of the backend, or that wait is not inside the %.0f s a runner gives one test'
     % (local.SWEEPS, worst, round_s, lock_wait, runner))

again = tmp / 'again.py'
again.write_text(r'''"""(tests/more/port_PR1_twopools.py) A process that starts another when it is told to end: `once` a sleep, `every` time
this script again. FILE lists the process ids, one a line; with `every` the next one listens before this one goes.
All of them are gone by themselves 120 s after the first began (AGAIN_UNTIL): a test that fails here leaves them
on the machine, where the next test's `job stop` would find them, and they must not live on without an end."""
import os
import signal
import subprocess
import sys
import time

pids, every = sys.argv[1], sys.argv[2] == 'every'
until = float(os.environ.setdefault('AGAIN_UNTIL', '%.1f' % (time.time() + 120)))


def on(*_):
    if time.time() >= until:
        os._exit(0)
    n = len(open(pids).read().split())
    nxt = subprocess.Popen([sys.executable, '-B', __file__, pids, 'every'] if every else ['sleep', '%d' % max(1, until - time.time())], start_new_session=True)
    if every:
        t0 = time.time()
        while len(open(pids).read().split()) == n and time.time() - t0 < 10:
            time.sleep(0.05)
    else:
        with open(pids, 'a') as f:
            f.write('%d\n' % nxt.pid)
    os._exit(0)


signal.signal(signal.SIGTERM, on)
with open(pids, 'a') as f:
    f.write('%d\n' % os.getpid())
time.sleep(max(0.0, until - time.time()))
''')


def left_behind(name, every):
    """A process with the mark of a job that is over and no parent that waits for it: (the file that lists it and what it starts, its id)."""
    pids = tmp / ('%s.pids' % name)
    pids.write_text('')
    subprocess.run(['bash', '-c', 'setsid "$0" -B "$1" "$2" "$3" > /dev/null 2>&1 < /dev/null &', sys.executable, str(again), str(pids), 'every' if every else 'once'],
                   env=dict(os.environ, C2V_LOCAL_JOB=ja), check=True, timeout=20)
    first = int(until('the process that starts another when it is told to end', lambda: text(pids).split(), 20)[0])
    until('it to show its mark', lambda: local._mark(first) == ja, 10)
    return pids, first


pids, first = left_behind('once', False)
rc, line = stop()
kids = [int(x) for x in text(pids).split()][1:]
assert len(kids) == 1, ('the process did not start another when it was told to end', text(pids))
assert not alive(kids[0]) and not marked(ja), \
    '`job stop` answered %d while a process lived that a dead job\'s process had started when it was told to end: %s (%s)' % (rc, marked(ja), line)
assert rc == 0 and line == 'local jobs of the pool: all ended; 2 processes that dead jobs had left were ended', (rc, line)

pids, first = left_behind('every', True)
rc, line = stop()
chain = [int(x) for x in text(pids).split()]
m = re.fullmatch(r'local jobs of the pool: all ended; (\d+) processes that dead jobs had left were ended; after (\d+) sweeps 1 more that a dead job left are there: \[(\d+)\]', line)
assert rc == 1 and m and int(m.group(1)) == int(m.group(2)) == local.SWEEPS == len(chain) - 1 and int(m.group(3)) == chain[-1] \
    and alive(chain[-1]) and local._mark(chain[-1]) == ja, ('`job stop` with a process that starts another every time it is told to end', rc, line, chain)
os.kill(chain[-1], signal.SIGKILL)                      # (at this signal it starts nothing)
until('the last of the chain to be gone', lambda: not alive(chain[-1]) and not marked(ja), 20)
rc, line = stop()
assert rc == 0 and line == 'local jobs of the pool: all ended', (rc, line)

# ---------------------------------------------------------------- 7. no scheduler was asked, nothing is left
assert not called.exists(), 'a Slurm command was run:\n%s' % text(called)
ids = {p.stem[4:] for p in tmp.rglob('job-*.json')}
assert ids == {ja, ja2, ja3, jb} | set(gap), ids
until('every job of this test to be over', lambda: not [j for j in local.jobs() if j['state'] in (str(SA), str(SB))], 30)
here = local._ns()
left = [(pid, local._mark(pid), ' '.join(local._argv(pid))[:300]) for pid in local._procs() if local._mark(pid) in ids and local._ns(pid) == here]
assert not left, ('processes of this test\'s jobs are left', left)
for pool in (A, B, C):
    assert not (pool / 'local' / 'errors.log').exists(), text(pool / 'local' / 'errors.log')
print('port_PR1_twopools: with a worker in each of two pools, `squeue`, a refused second worker, `scancel`, a new worker and `job stop` of '
      'pool A left pool B\'s supervisor, worker and two sessions alive with the process ids of before and sent the worker no signal; on one '
      'site a worker for a second pool is refused while the first pool\'s lives; the sweep of a request of pool A ended a process started '
      'by hand with C2V_LOCAL_JOB of a job that was over, and, after pool B\'s supervisor was killed, the two sessions pool B\'s job had '
      'left (SIGTERM, five seconds, SIGKILL), and nothing else; %d jobs that were started and marked between the readings of /proc of one '
      'request lived on; a process whose id was read as marked once and not the second time was left alone; the second signal left alone a process whose mark was '
      'gone after the first and one whose start time was another; %s; %s; %s; a clean `job stop` '
      'made one sweep; `job stop` answered 1 while a process a dead job had left was still in '
      'the process table, ended what such a process started when it was told to end, and answered 1 with the id after %d sweeps that each found '
      'one; %d rounds of `job stop` at their longest take %.0f s (one, measured: %.1f s), inside the %.0f s a test waits for the lock, and that '
      'inside the %.0f s of tests/ckloop.sh for one test; the lock of the tests kept a second taker out (exit code 124, one line that begins NOT RUN and names '
      'its holder), ended its wait before a runner\'s limit, came back from a killed holder and refused a link; no Slurm command was run'
      % (len(gap), free, hands, other, local.SWEEPS, local.SWEEPS, worst, round_s, lock_wait, runner))
