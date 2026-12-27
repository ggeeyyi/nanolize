# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""An order that the supervisor refuses is over when the caller has its answer (pool/local.py _start(), refuse()).

A local job is started by a launcher, a short process: it forks the supervisor-to-be and prints what the supervisor
answers. A supervisor that refuses the job (refuse()) takes its record away, answers `no REASON` and then leaves.
Its command line stays in /proc until it has left, and jobs() lists every supervisor it finds there. So a caller
that looks at the jobs AT ONCE after a refusal, or orders again at once, could find the refused attempt still
listed: squeue names its id, and the next order is answered "is still ending: a moment later". On a machine whose
CPUs are busy that moment was seen to last up to 17 ms. The launcher therefore prints a `no` only when the
supervisor that gave it has left (at most local.LEAVE seconds later).

The refusal of this test: the site's `blender.gpu_cache` is a plain file, so no supervisor can make the folder of
the GPU kernels below it ("the job could not be prepared"). The moment is made long on purpose: a sitecustomize
of this test lets every supervisor stand still for a while at its very end, with its command line still in /proc.
Without the wait in the launcher the first row then fails at its first order, not by luck.

a. N orders, each made at once after the one before. After each, at once: no job of this test is listed (jobs(),
   squeue), no record is left, and the answer is the refusal's own sentence (never "is still ending"). Each order
   comes back only after its supervisor has left: it takes at least the time the supervisor stood still.
b. A supervisor that does not leave within local.LEAVE seconds is not waited for any longer: the caller has the
   same refusal after LEAVE seconds, and that supervisor is then still listed, as ending, until it has left.
c. An order that is taken comes back at once, as it did (the launcher waits after a `no` alone).
d. No Slurm command is run; nothing is left.

A row whose case could not be made (the sitecustomize was not loaded) says NOT MADE in the last line."""
import json
import os
import shutil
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
LOCK = _local_lock.take('port_local_refused')       # one test of the backend `local` at a time on a machine (tests/more/_local_lock.py)

tmp = Path(tempfile.mkdtemp(prefix='port_local_refused-')).resolve()
made_path, made = _site_made.write(tmp / 'made', siteconf.KINDS)
state = tmp / 'state'
site = dict(made, backend='local', local=_port_PR1.group(siteconf, state))
del site['slurm']
(tmp / 'local.json').write_text(json.dumps(site))
gpu_cache = tmp / 'made' / 'made-gpu-cache'
gpu_cache.rmdir()
gpu_cache.write_text('')                                  # a plain file where the folder of the GPU kernels should be made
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
import supply  # noqa: E402
import local  # noqa: E402

assert supply.SITE.backend == 'local' and supply.SIM is None
pool = tmp / 'pool'
(pool / 'log').mkdir(parents=True)
(pool / 'fake').write_text('')            # a test pool on pretended cards: this machine is not measured and its GPU cache not filled
os.environ['PILOT_TEST_GPUS'] = '2'
TAG = 'c2v:pool:0a1b2c'
WHY = 'the job could not be prepared'
N, SLOW = 10, 0.6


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


def records():
    return sorted(p.name for p in (pool / 'local').glob('job-*.json'))


def queue():
    p = supply.slurm(['squeue', '-h', '-u', os.environ['USER'], '-o', '%i|%T|%j|%k'])
    assert p.returncode == 0, p.stderr
    return {x[0]: x[1:] for x in (line.split('|') for line in p.stdout.splitlines()) if len(x) == 4}


def listed():
    """The jobs of this test that the machine lists now: (id, whether the job's own process is alive)."""
    return [(str(j['job']), j['running']) for j in local.jobs() if j['state'] == str(state)]


def mine():
    ids = {k for k, _ in listed()}
    return {k: v for k, v in queue().items() if k in ids}


def marked(jid):
    return [pid for pid in local._procs() if local._mark(pid) == str(jid)]


node = tmp / 'node.sh'                                    # a stand-in for node/head.sh: it says that it started, and stays
node.write_text('#!/bin/bash\necho "node job=${C2V_LOCAL_JOB:-none}"\nexec sleep 600\n')


def order():
    return supply.slurm(['sbatch', '--parsable', '-A', '', '-p', '', '--gres=gpu:8', '-c', '4', '--mem=5G', '-t', '600', '-J', 'c2v-gpu8', '--comment', TAG,
                         '-o', str(pool / 'log' / 'node-%j.log'), '--export=ALL,PILOT_HOME=%s' % tree, str(node), str(pool), '600'])


# Every supervisor of pool/local.py (supply.py FOLDER job ID ...) stands still at its very end: it has answered, it
# has nothing more to do, and its command line is in /proc for MADE_LEAVE_S seconds more. It leaves a file that says so.
slow_at, gate = tmp / 'slow', tmp / 'leave'
slow_at.mkdir()
(slow_at / 'sitecustomize.py').write_text('''import os
_gate = os.environ.get('MADE_LEAVE')
_a = open('/proc/self/cmdline', 'rb').read().split(b'\\0')
if _gate and _a[4:5] == [b'job'] and _a[5:6] and _a[5].isdigit():
    import atexit
    import time

    def _late():
        open('%s.%d' % (_gate, os.getpid()), 'w').close()
        time.sleep(float(os.environ.get('MADE_LEAVE_S') or 0))

    atexit.register(_late)
''')


def stood():
    return len(list(tmp.glob('leave.*')))


path_was = os.environ.get('PYTHONPATH')
os.environ['PYTHONPATH'] = os.pathsep.join(x for x in (str(slow_at), path_was) if x)
os.environ.update(MADE_LEAVE=str(gate), MADE_LEAVE_S=str(SLOW))
NOT_MADE = ''
try:
    # ------------------------------------------------------------ a. a refused order is over when the caller has its answer
    took = []
    for i in range(N):
        t = time.time()
        p = order()                                       # (from the second on: made at once after a refused one)
        took.append(time.time() - t)
        now, left = listed(), records()                   # the look AT ONCE
        assert p.returncode != 0 and 'is still ending' not in p.stderr and 'one worker at a time' not in p.stderr, \
            ('order %d, made at once after a refused one, was answered with the refused attempt before it' % i, p.returncode, p.stdout, p.stderr)
        assert WHY in p.stderr and 'NotADirectoryError' in p.stderr, (i, p.returncode, p.stdout, p.stderr)
        assert not now, ('a refused order was still listed when the caller had its answer (order %d; (id, its job alive)): %r; squeue: %r'
                         % (i, now, queue()))
        assert not left and not mine(), ('a refused order left a record, or a job in the queue (order %d)' % i, left, mine())
    assert not (pool / 'local' / 'errors.log').exists(), text(pool / 'local' / 'errors.log')
    if stood() == 0:
        NOT_MADE += ('; NOT MADE here (no supervisor stood still at its end: the sitecustomize of this test was not loaded): '
                     'the moment in which a refused order is still listed, made long; the wait of the launcher and its limit')
    else:
        assert stood() == N, 'of %d supervisors %d stood still at their end' % (N, stood())
        assert min(took) >= SLOW, ('a refused order came back before its supervisor had left (it stood still %g s)' % SLOW, took)

    # ------------------------------------------------------------ b. a supervisor that does not leave is not waited for longer than LEAVE
    if stood():
        os.environ['MADE_LEAVE_S'] = str(local.LEAVE + 8)
        t = time.time()
        p = order()
        took_b = time.time() - t
        now, left = listed(), records()
        assert p.returncode != 0 and WHY in p.stderr, (p.returncode, p.stdout, p.stderr)
        assert local.LEAVE <= took_b < local.LEAVE + 8, ('the launcher waited %.1f s for a supervisor that stands still %g s: its limit is %g s'
                                                       % (took_b, local.LEAVE + 8, local.LEAVE))
        assert len(now) == 1 and not now[0][1] and not left, ('after the limit the supervisor that has not left is listed, as ending, with no record', now, left)
        until('the supervisor that stood still to have left', lambda: not listed(), 30)
        assert stood() == N + 1 and not records(), (stood(), records())
finally:
    for k in ('MADE_LEAVE', 'MADE_LEAVE_S'):
        os.environ.pop(k, None)
    if path_was is None:
        del os.environ['PYTHONPATH']
    else:
        os.environ['PYTHONPATH'] = path_was

# ---------------------------------------------------------------- c. an order that is taken comes back at once
gpu_cache.unlink()                                        # the place of the GPU kernels can be made now
t = time.time()
p = order()
took_c = time.time() - t
assert p.returncode == 0 and p.stdout.strip().isdigit(), (p.returncode, p.stdout, p.stderr)
jid = p.stdout.strip()
assert took_c < local.LEAVE / 2, 'an order that was taken came back after %.1f s' % took_c
assert queue().get(jid, [None])[0] == 'RUNNING' and (gpu_cache / 'ComputeCache').is_dir(), (queue(), rec(jid))
until('the line of the worker', lambda: 'node job=%s' % jid in text(pool / 'log' / ('node-%s.log' % jid)))
assert supply.slurm(['scancel', jid]).returncode == 0
until('the end of job %s' % jid, lambda: rec(jid).get('end'))
until('nothing of job %s to be left' % jid, lambda: not marked(jid) and jid not in queue(), 30)

# ---------------------------------------------------------------- d. nothing asked a scheduler, nothing is left
assert not called.exists(), 'a Slurm command was run:\n%s' % text(called)
until('every job of this test to be over', lambda: not listed(), 30)
assert records() == ['job-%s.json' % jid], records()
left = [(pid, local._mark(pid), ' '.join(local._argv(pid))[:300]) for pid in local._procs() if local._mark(pid) == jid and local._ns(pid) == local._ns()]
assert not left, ('processes of this test\'s job are left (pid, job, command line)', left)
shutil.rmtree(tmp, ignore_errors=True)
print('port_local_refused: %d orders that their supervisor refused, each made at once after the one before: none was listed when the caller had its '
      'answer, none was answered "is still ending", none left a record%s; an order that was taken came back after %.1f s and ran; no Slurm command was run%s'
      % (N, '' if NOT_MADE else ' (each supervisor stood still %g s at its end, and the shortest order took %.2f s); a supervisor that stands still '
         'longer than the limit of %g s was waited for %.1f s and was then listed as ending until it had left' % (SLOW, min(took), local.LEAVE, took_b),
         took_c, NOT_MADE))
