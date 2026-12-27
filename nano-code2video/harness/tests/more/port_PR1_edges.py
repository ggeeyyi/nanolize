# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The edges of the break record of the backend `local`, its readers, the folder `local.state` and one line of
`status` (node/hold.py, pool/local.py), with real processes and no model.

1. A reader that lives across the opening and the end of a break. ONE process (as the supply is, and a scheduler
   may be) asks hold.shift() before a break, while another process opens it, ends it, opens a second one and ends
   that. The reader sees each change at most 5 s late (hold._breaks reads again every 5 s) and never later; after
   the end it counts the break to the digit. A reader that read the breaks once and kept them would never see one.
2. The moments are exact. hold.shift() counts a break by the moments inside its file, not by the whole seconds of
   its name: 99.25 s count 99.25; a clock set in the middle gets what is left, to the digit; a break of 0.75 s
   inside one whole second leaves a record and counts 0.75; one of 0.25 s across a second counts 0.25 (by the
   names they would count 99, nothing and 1). A file that cannot be
   read, or that says other seconds than its name, counts by its name, and POOL/alarm.log says so once.
3. An open break that cannot be read (POOL/hold.break is damaged) is ended without a record, and POOL/alarm.log says
   that its time is not given back. No file: nothing is said.
4. The folder of `local.state`. One that is there and that the group or others may write is refused: the request
   fails with a sentence, nothing is started, nothing is written into it, and `job list` (the launcher's `status`)
   says it. Without that right the job starts. One that is not there is made for this user alone (0700).
   And the number of a job: a process id that was a job of the folder before is never given again (its record is
   there), so a worker of this machine, whose name is HOST-ID, never gets the name of an earlier worker of its
   pool, also where process ids start low again. With a record planted for every id that can come next, the
   request is refused after eight tries and nothing is left; without them the next job gets a new id.
5. `job list` says the cards that were not free while the machine was measured, in the words of node/machine.py
   (busy(), from POOL/machine.json), and nothing for a machine whose cards were free. In a tree whose machine.py has
   no such function this part says NOT MADE.
6. No Slurm command is run; nothing is left."""
import json
import os
import shutil
import stat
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
LOCK = _local_lock.take('port_PR1_edges')            # one test of the backend `local` at a time on a machine (tests/more/_local_lock.py)

tmp = Path(tempfile.mkdtemp(prefix='port_PR1_edges-')).resolve()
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
    if k.startswith(('PILOT_', 'SUPPLY_', 'SLURM_', 'SITE_', 'C2V_')):
        del os.environ[k]
os.environ.update({siteconf.ENV: str(tmp / 'local.json'), 'PATH': '%s:%s' % (tmp / 'made' / 'bin', os.environ.get('PATH', '/usr/bin:/bin')),
                   'USER': os.environ.get('USER') or 'person', 'PYTHONDONTWRITEBYTECODE': '1', 'PILOT_TEST_GPUS': '1'})
import hold  # noqa: E402
import supply  # noqa: E402
import local  # noqa: E402

assert supply.SITE.backend == 'local' and supply.SIM is None
WHO = 'tests/more/port_PR1_edges.py'


def until(what, test, limit=40.0, pause=0.2):
    t = time.time()
    while time.time() - t < limit:
        got = test()
        if got:
            return got
        time.sleep(pause)
    raise AssertionError('not within %g s: %s' % (limit, what))


def text(p):
    try:
        return Path(p).read_text()
    except OSError:
        return ''


def mkpool(name):
    pool = tmp / name
    (pool / 'log').mkdir(parents=True)
    (pool / 'fake').write_text('')
    return pool


def fresh(pool, since, kind='codex'):
    """hold.shift() of this process with nothing remembered."""
    hold._cache.clear()
    return hold.shift(pool, kind, since)


def records(pool):
    return sorted(p.name for p in (pool / 'holds').glob('break-*.json')) if (pool / 'holds').is_dir() else []


def alarms(pool, word):
    return [x for x in text(pool / 'alarm.log').splitlines() if word in x]


def listed(pool):
    p = subprocess.run([sys.executable, '-B', str(tree / 'pool' / 'supply.py'), str(pool), 'job', 'list'], capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, (p.stdout, p.stderr)
    return p.stdout.splitlines()


# ---------------------------------------------------------------- 1. a reader that lives across a break
R = mkpool('reader')
(tmp / 'reader.py').write_text('''import os, sys
tree, pool = sys.argv[1], sys.argv[2]
sys.path.insert(0, tree)
import c2vtree
import hold
for line in sys.stdin:                  # one process, from before the first break to after the last: nothing is cleared
    print('%r %d' % (hold.shift(pool, 'codex', float(line)), os.getpid()), flush=True)
''')
reader = subprocess.Popen([sys.executable, '-B', str(tmp / 'reader.py'), str(tree), str(R)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
T0 = time.time() - 1000.0               # a clock that was set long before
pids = set()


def ask(since=T0):
    reader.stdin.write('%r\n' % since)
    reader.stdin.flush()
    value, pid = reader.stdout.readline().split()
    pids.add(pid)
    return float(value)


def seen(what, test):
    """Ask the reader until `test` holds for its answer; how long that took."""
    t = time.time()
    until(what, lambda: test(ask()), 12.0, 0.25)       # (a reader that kept what it read first never gets here)
    return time.time() - t


assert ask() == 0.0                                     # the reader has read: no break
s1 = time.time() - 30.0
assert hold.break_open(R, s1, 'made by the test', WHO)             # another process (this one) opens a break
late1 = seen('the reader to see the break that opened after its start', lambda v: v > 0)
assert late1 <= 6.0 and abs(ask() - (time.time() - s1)) < 0.5, (late1, ask(), time.time() - s1)      # an open break counts up to now
e1 = time.time()
assert abs(hold.break_close(R, e1) - (e1 - s1)) < 1e-9
late2 = seen('the reader to see the end of the break', lambda v: abs(v - (e1 - s1)) < 1e-6)
time.sleep(1.2)
assert late2 <= 6.0 and abs(ask() - (e1 - s1)) < 1e-6, (late2, ask(), e1 - s1)                       # and it stays what it was
s2 = time.time()
assert hold.break_open(R, s2, 'made by the test', WHO)
late3 = seen('the reader to see the second break', lambda v: v > (e1 - s1) + 0.2)
e2 = time.time()
hold.break_close(R, e2)
late4 = seen('the reader to see the end of the second break', lambda v: abs(v - ((e1 - s1) + (e2 - s2))) < 1e-6)
assert late3 <= 6.0 and late4 <= 6.0 and len(records(R)) == 2, (late3, late4, records(R))
assert abs(ask(s2 + (e2 - s2) / 2) - (e2 - s2) / 2) < 1e-6 and ask(e2) == 0.0       # a clock set inside the second break; one set at its end
reader.stdin.close()
assert reader.wait(timeout=30) == 0 and len(pids) == 1, pids
late = max(late1, late2, late3, late4)

# ---------------------------------------------------------------- 2. the moments are exact
S = float(int(time.time()) - 500)                       # (the fractions below are exact in a float of this size)


def closed(pool, start, end):
    assert hold.break_open(pool, start, 'made by the test', WHO)
    return hold.break_close(pool, end)


E = mkpool('exact')
assert closed(E, S + 0.25, S + 99.5) == 99.25 and records(E) == ['break-%d-%d.json' % (S, S + 99)], records(E)
assert fresh(E, T0) == 99.25, fresh(E, T0)                                          # (by the name it would be 99.0)
assert fresh(E, S + 49.75) == 49.75 and fresh(E, S + 99.5) == 0.0 and fresh(E, S + 99.0) == 0.5
assert fresh(E, T0, None) == fresh(E, T0, 'cmd') == fresh(E, T0)                    # for every kind of task
E2 = mkpool('inside')
assert closed(E2, S + 0.125, S + 0.875) == 0.75 and records(E2) == ['break-%d-%d.json' % (S, S)], records(E2)
assert fresh(E2, T0) == 0.75, fresh(E2, T0)                                         # inside one whole second: a record, and counted
E3 = mkpool('across')
assert closed(E3, S + 0.875, S + 1.125) == 0.25 and fresh(E3, T0) == 0.25, fresh(E3, T0)       # (by the name it would be 1.0)
assert not alarms(E, 'whole seconds') and not alarms(E2, 'whole seconds') and not alarms(E3, 'whole seconds')
D = mkpool('damaged')
(D / 'holds').mkdir()
bad = 'break-%d-%d.json' % (S, S + 10)
(D / 'holds' / bad).write_text('{"start": ')            # cut off
other = 'break-%d-%d.json' % (S + 20, S + 30)
(D / 'holds' / other).write_text(json.dumps(dict(start=S + 23.5, end=S + 44.0)))       # says other seconds than its name
for _ in range(3):
    assert fresh(D, T0) == 20.0, fresh(D, T0)           # both by their names, every time
said = alarms(D, 'counted by the whole seconds of its name')
assert len(said) == 2 and sum(bad in x for x in said) == 1 and sum(other in x for x in said) == 1, said     # once each in this process

# ---------------------------------------------------------------- 3. an open break that cannot be read
O = mkpool('open')
assert hold.break_close(O, time.time()) is None and not (O / 'alarm.log').exists()          # none is open: nothing is said
(O / hold.BREAK).write_text('{"start": 17')
assert hold.break_close(O, time.time()) is None and not (O / hold.BREAK).exists() and not records(O)
said = alarms(O, 'the open break of the pool cannot be read')
assert len(said) == 1 and 'NOT given back' in said[0] and hold.BREAK in said[0], text(O / 'alarm.log')
assert fresh(O, T0) == 0.0
assert closed(O, S, S + 4.5) == 4.5 and fresh(O, T0) == 4.5 and len(alarms(O, 'cannot be read')) == 1      # and it goes on

# ---------------------------------------------------------------- 4. the folder of `local.state`
def submit():
    """A helper job of this machine (as tools/job.sh submits one): its log and its record go below `local.state`."""
    return supply.slurm(['sbatch', '--parsable', '-t', '1', '-J', 'edges', '--wrap', 'echo hello'])


def mine():
    """The local jobs of this test: those of its own `local.state` (another test of this user may run on this machine)."""
    return [j for j in local.jobs() if j['state'] == str(state)]


def machine_lines(pool):
    return [x for x in listed(pool) if x.startswith(('machine: ', 'c2v machine: '))]


P = mkpool('status')
state.mkdir()
for mode in (0o777, 0o775, 0o1777, 0o757):
    os.chmod(state, mode)
    why = local.state_refused()
    assert why and str(state) in why and 'mode %04o' % mode in why and 'no job of this machine is started' in why, (mode, why)
    p = submit()
    assert p.returncode == 1 and p.stderr.strip() == 'local backend: ' + why and not p.stdout.strip(), (mode, p.returncode, p.stdout, p.stderr)
    assert os.listdir(state) == [] and not mine(), (mode, os.listdir(state), mine())
    assert why in listed(P), (mode, listed(P))
os.chmod(state, 0o755)                                  # this user's alone
assert local.state_refused() is None and not [x for x in listed(P) if 'local.state' in x], listed(P)
p = submit()
assert p.returncode == 0 and p.stdout.strip().isdigit(), (p.returncode, p.stdout, p.stderr)
until('the job to have run', lambda: text(state / 'job-logs' / ('edges-%s.out' % p.stdout.strip())).strip() == 'hello')
until('the job to be over', lambda: not mine(), 60)
shutil.rmtree(state)                                    # a folder that is not there is made for this user alone
p = submit()
assert p.returncode == 0 and stat.S_IMODE(os.stat(state).st_mode) == 0o700, (p.returncode, p.stderr, oct(os.stat(state).st_mode))
until('the second job to be over', lambda: not mine(), 60)
kept = sorted(os.listdir(state / 'jobs'))
assert len(kept) == 1 and kept[0].startswith('job-'), kept
me = os.getpid()
top = int(Path('/proc/sys/kernel/pid_max').read_text())
early = subprocess.Popen(['true'])                      # how fast this machine takes process ids (other jobs take them too)
early.wait()
time.sleep(0.5)
last = subprocess.Popen(['true'])                       # the ids that come next: process ids count up from the newest one
last.wait()
rate = ((last.pid - early.pid) % top) / 0.5
# (MANY ids: other jobs of a busy machine take process ids too while the eight tries run. With 1000 planted ids a job
# was started on a node that five other jobs shared; the look below now says which of the two it was.)
# As many as this machine takes in 30 s at the rate just measured, 30000 at least (measured once: 33214 ids in the seconds
# of this part, on a node shared with a job of fault tests).
MANY = min(300000, max(30000, int(rate * 30)))
planted = [f for f in (state / 'jobs' / ('job-%d.json' % ((last.pid + k) % top)) for k in range(MANY)) if not f.exists()]
for f in planted:
    f.write_text('{}')                                  # "this id was a job of this folder before"
p = submit()
if p.returncode == 0:                                   # which of the two it was: the record that did not refuse, or the ids that ran past
    got = state / 'jobs' / ('job-%s.json' % p.stdout.strip())
    raise AssertionError('a job was started with the id %s; newest id before: %d; its record was planted: %s (True: an id that was a job of '
                         'the folder before was given again; False: the machine\'s process ids ran past the %d planted ones during the tries)'
                         % (p.stdout.strip(), last.pid, got in planted, MANY))
assert p.returncode == 1 and p.stderr.strip() == 'not started: no process id that was not a job of %s before' % (state / 'jobs'), (p.returncode, p.stdout, p.stderr)
time.sleep(1)
assert not mine() and all(f.read_text() == '{}' for f in planted) and len(os.listdir(state / 'jobs')) == len(planted) + 1
assert not [pid for pid in local._procs() if any(str(tmp) in a for a in local._argv(pid)) and pid != me], 'a process of a refused start is left'
for f in planted:
    f.unlink()
p = submit()
assert p.returncode == 0 and p.stdout.strip().isdigit() and 'job-%s.json' % p.stdout.strip() not in kept, (p.stdout, p.stderr, kept, last.pid)
until('the third job to be over', lambda: not mine(), 60)

# ---------------------------------------------------------------- 5. `job list` and the cards that were not free
busy = 'NOT MADE here (node/machine.py of this tree has no function busy()): the cards that were not free in `job list`'
import machine  # noqa: E402
if hasattr(machine, 'busy'):
    def facts(free):
        return dict(version=machine.VERSION, limits={}, gpus=[dict(index=0, bench=dict(
            free=free, per_sample_s=0.0321, others=dict(before=dict(percent=37, programs=1, used_mb=2048), after=None)))])

    assert not machine_lines(P), listed(P)                                          # no POOL/machine.json: nothing
    (P / 'machine.json').write_text(json.dumps(facts(True)))
    assert machine.busy(machine.read(P)) == [] and not machine_lines(P), listed(P)
    (P / 'machine.json').write_text(json.dumps(facts(False)))
    want = machine.busy(machine.read(P))
    assert len(want) == 1 and want[0].startswith('GPU 0 was NOT FREE while it was measured') and '37 %' in want[0], want
    assert machine_lines(P) == ['machine: WARNING: ' + want[0]], listed(P)
    (P / 'machine.json').write_text('{"version": -1}')                              # not the facts of a machine: said, not hidden
    got = machine_lines(P)
    assert len(got) == 1 and got[0].startswith('c2v machine: ') and 'machine.json' in got[0], got
    busy = '`job list` says a card that was not free while the machine was measured in the words of machine.busy(), nothing for free cards'

# ---------------------------------------------------------------- 6. nothing asked a scheduler, nothing is left
assert not called.exists(), 'a Slurm command was run:\n%s' % text(called)
left = [(pid, local._mark(pid), ' '.join(local._argv(pid))[:300]) for pid in local._procs()
        if local._mark(pid) and any(str(tmp) in a for a in local._argv(pid))]
assert not left and not mine(), (left, mine())
shutil.rmtree(tmp, ignore_errors=True)
print('port_PR1_edges: ONE reader process saw a break another process opened, its end, a second break and its end, each at most %.1f s late '
      '(the limit is 5 s and the look) and then to the digit; breaks of 99.25 s, of 0.75 s inside one second and of 0.25 s across one count 99.25, '
      '0.75 and 0.25; a record that cannot be read or says other seconds counts by its name and the alarm log says so once; an open break that '
      'cannot be read is ended with one alarm line; a `local.state` that others may write (0777, 0775, 1777, 0757) is refused, nothing is '
      'started or written, `job list` says it; this user\'s own starts a job and a missing one is made 0700; an id that was a job of the '
      'folder before is not given again (with every next id taken the start is refused after eight tries); %s; no Slurm command was run'
      % (late, busy))
