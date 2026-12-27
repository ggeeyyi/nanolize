# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""`tools/launch.sh POOL stop`, `status` and `resume`: what they print and which programs they start.

A pool whose site file names no backend and no models mode must do here exactly what it did before the backend
`local` was built: the same lines, and not one program more. So every program the launcher or its children could
look up on PATH is wrapped by a stand-in that writes its name and arguments down and then runs the real one.

1. Nothing chosen. `stop` starts: readlink, dirname, dirname, readlink (the launcher's first lines), readlink twice
   (the pool's own site file), date, and `python3 INSTALL/pool/supply.py POOL cancel`; it prints what that program
   prints and the two lines of the launcher. `status` starts the same first six and then `supply.py POOL status` and
   `node/hold.py POOL status`, and prints their lines and `no alarm`. `resume RUN` starts the same first six, one
   more readlink (the run's folder) and `python3 INSTALL/gate.py RUN --resume`, and prints what that prints. (The
   lists are what the launcher of the reference does; this part of the test passes on the reference tree too,
   where it was also run.) The same three with SITE_ASKED, SITE_BACKEND=local and SITE_MODELS=codex in the
   caller's shell: the same exit code, lines and programs (a variable of the caller's shell chooses nothing).
2. Nothing chosen, but a run of the pool was made by a site that chose (RUN/stamp.json; a run of POOL/runs.txt, or
   a folder beside it): `stop` prints the lines and starts the programs of part 1, not one more. On a cluster `stop`
   returns while the nodes still end their sessions, so nothing may be done to their logins here. `status` of a
   launcher that says how a run was made (pool/precheck.py `status`, docs/PERSONAL.md: a run goes on as it was
   made, not as the site file says now) prints ONE line first, `run r1 was made as backend slurm, models codex`,
   and starts ONE program more, the python3 that says it, after the launcher's first six; both are held by their
   text here, and nothing else may be new. A launcher without that call: the lines and the programs of part 1.
3. The two defaults written out, `"backend": "slurm"` and `"models": {"mode": "both"}`: a default written out is
   the key left out. The same lines and the same programs as in part 1, not one more.
4. `"backend": "local"`: `stop` then waits for the pool's local jobs and says so, after the launcher's two lines;
   when none is left it looks whether node/hold.py has the verb that makes the login copies of the sessions empty,
   and calls it (tests/more/port_PR1_blank.py has the order with a worker that is slow to end, and one that does
   not end). `status` ends with the local jobs of the pool. `resume RUN` asks, after gate.py, whether a supply of
   the pool runs (tests/more/port_PR1_wait.py has what is said, and a run that goes on). No Slurm command is run.
5. `"backend": "local"`, a run of the pool has not ended and nothing will start a worker for it: who says the two
   lines after `tools/launch.sh POOL resume RUN`, and how often. gate.py says them for a run whose stamp says
   `local` and that waited, whoever started it (tests/more/port_PR1_gate.py has its own command by hand); the
   launcher of a local site asks `job supply` after gate.py, which says them too.
   KNOWN LIMIT (said twice): so behind that launcher such a run gets them twice: with no supply, with the pool
   stopped, with the pool named through a link, with the launcher under another name. That is kept: gate.py is
   never silenced, because every way to silence it that was tried left a case in which nobody said them.
   Once: a run that does not wait and a run without a stamp (gate.py does not ask; `job supply` says them); with a
   supply running, one line that says so and none of the two. The launcher of another pool: gate.py says the lines
   of the run's pool, `job supply` those of the launcher's pool. gate.py ending 1 (no run folder): the launcher
   ends with 1 and `job supply` is not asked. By hand, and under a parent that only has the words
   `launch.sh POOL resume`: once, by gate.py (the parent decides nothing). A site with a scheduler (the default
   written out, or nothing chosen) whose run is stamped `local`: once, by gate.py; the launcher starts the
   programs of part 1 and no `job` verb.
Parts 2 to 5 need the keys, so they are left out on a tree that does not have them."""
import json
import os
import re
import shutil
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

tmp = Path(tempfile.mkdtemp(prefix='port_PR1_stop-')).resolve()
made_path, made = _site_made.write(tmp / 'made', siteconf.KINDS)
log = tmp / 'started.log'
wrap = tmp / 'wrap'
wrap.mkdir()
NAMES = ('python3 date readlink dirname basename sed grep pgrep id tail cut env tr nohup cat ls sleep awk head find mkdir rm cp mv ln touch chmod stat wc '
         'sort uniq xargs tee hostname git nvidia-smi sbatch squeue scancel sacct srun').split()
for name in NAMES:
    real = sys.executable if name == 'python3' else shutil.which(name)
    body = 'exec "%s" "$@"' % real if real else 'exit 127'
    if name in ('sbatch', 'squeue', 'scancel', 'sacct', 'srun'):
        body = 'exit 0'                                  # a cluster that has nothing and takes everything
    (wrap / name).write_text('#!/bin/sh\nprintf \'%%s\\n\' "%s $*" >> "%s"\n%s\n' % (name, log, body))
    (wrap / name).chmod(0o755)
env = {k: v for k, v in os.environ.items() if not k.startswith(('PILOT_', 'SUPPLY_', 'SLURM_', 'SITE_', 'C2V_'))}
env.update(PATH='%s:%s' % (wrap, env.get('PATH', '/usr/bin:/bin')), PYTHONDONTWRITEBYTECODE='1', USER=env.get('USER') or 'person')
launcher = tree / 'tools' / 'launch.sh'


def pool_of(name, site):
    """A pool put together by hand: its install is this tree (links), with the pool's own copy of the site file."""
    pool = tmp / name
    (pool / 'install').mkdir(parents=True)
    for f in tree.iterdir():
        if f.name != 'site.json':
            os.symlink(f, pool / 'install' / f.name)
    (pool / 'install' / 'site.json').write_text(json.dumps(site, indent=1))
    return pool


def run(*cmd, site=None, more=None):
    """(exit code, what was printed, the programs that were started: name and arguments, in their order)
    site: the site file in force, for a program that is started without the launcher (which names the pool's own);
    more: variables the caller's shell holds."""
    if log.exists():
        log.unlink()
    p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, env=dict(dict(env, C2V_SITE=str(site)) if site else env, **(more or {})),
                       timeout=300, cwd=str(tmp))
    started = log.read_text().splitlines() if log.exists() else []
    return p.returncode, p.stdout + p.stderr, started


def head(pool):
    inst = pool / 'install'
    return ['readlink -f %s' % launcher, 'dirname %s' % launcher, 'dirname %s' % launcher.parent, 'readlink -m %s' % pool,
            'readlink -f %s' % inst, 'readlink -f %s' % inst]


TWO = ['pool stopped: no node is ordered, the pool\'s jobs are cancelled, what ran went back to the queue.',
       'to go on later: move %s/stop.flag aside and start the supply again; the runs continue where they were.']

# ---------------------------------------------------------------- 1. nothing chosen: as before
pool = pool_of('plain', made)
inst = pool / 'install'
rc, said_status, started = run('bash', launcher, pool, 'status')
assert rc == 0, said_status
want = head(pool) + ['python3 %s/pool/supply.py %s status' % (inst, pool), 'python3 %s/node/hold.py %s status' % (inst, pool)]
assert started == want, 'status started\n%s\nnot\n%s' % ('\n'.join(started), '\n'.join(want))
rc, a, _ = run('python3', inst / 'pool' / 'supply.py', pool, 'status', site=inst / 'site.json')
rc, b, _ = run('python3', inst / 'node' / 'hold.py', pool, 'status', site=inst / 'site.json')
assert said_status == a + b + 'no alarm\n', 'status printed\n%s\nnot\n%s' % (said_status, a + b + 'no alarm\n')
rc, cancel, _ = run('python3', inst / 'pool' / 'supply.py', pool, 'cancel', site=inst / 'site.json')
assert rc == 0, cancel
rc, said_stop, started = run('bash', launcher, pool, 'stop')
assert rc == 0, said_stop
want_stop = head(pool) + ['date +%F %T', 'python3 %s/pool/supply.py %s cancel' % (inst, pool)]
assert started == want_stop, 'stop started\n%s\nnot\n%s' % ('\n'.join(started), '\n'.join(want_stop))
assert said_stop == cancel + TWO[0] + '\n' + TWO[1] % pool + '\n', 'stop printed\n%s' % said_stop
assert (pool / 'stop.flag').read_text().startswith('stopped by hand ')
run0 = pool / 'r0'                                       # a run folder that does not wait
(run0 / 'stage').mkdir(parents=True)
rc, said_resume, started = run('bash', launcher, pool, 'resume', run0)
want_resume = head(pool) + ['readlink -m %s' % run0, 'python3 %s/gate.py %s --resume' % (inst, run0)]
assert rc == 0 and started == want_resume, 'resume started\n%s\nnot\n%s' % ('\n'.join(started), '\n'.join(want_resume))
assert said_resume == 'r0 does not wait (no blocked.json)\n', said_resume
# The caller's shell holds the names the launcher itself uses for what a site chose: they decide nothing. Each
# command is run twice from the same state, without the variables and with them: the same exit code, lines and programs.
CALLER = dict(SITE_ASKED='1', SITE_BACKEND='local', SITE_MODELS='codex')
for words in (('status',), ('stop',), ('resume', run0), ('status',)):
    (pool / 'stop.flag').unlink(missing_ok=True)
    plain = run('bash', launcher, pool, *words)
    (pool / 'stop.flag').unlink(missing_ok=True)
    held = run('bash', launcher, pool, *words, more=CALLER)
    assert plain[0] == 0 and held == plain, '`%s` with SITE_ASKED, SITE_BACKEND=local, SITE_MODELS=codex in the caller\'s shell:\n%r\nwithout:\n%r' % (words[0], held, plain)
(pool / 'stop.flag').unlink(missing_ok=True)
(pool / 'stop.flag').write_text('stopped by hand (this test)\n')
done = ['nothing chosen: `stop`, `status` and `resume` print the lines of before and start the programs of before, not one more, also when the '
        'caller\'s shell holds SITE_ASKED, SITE_BACKEND=local and SITE_MODELS=codex']

if hasattr(siteconf, 'BACKENDS'):
    verb = bool(re.search(r'\bblank\b', (tree / 'node' / 'hold.py').read_text()))       # (as grep -w)
    # ------------------------------------------------------------ 2. a run that was made by a site that chose
    (pool / 'stop.flag').unlink()
    (pool / 'r1').mkdir()
    (pool / 'r1' / 'stamp.json').write_text(json.dumps(dict(backend='slurm', models='codex')))
    rc, said, started = run('bash', launcher, pool, 'stop')            # the folder is not named in POOL/runs.txt: no run of the pool
    assert rc == 0 and started == want_stop and said == said_stop, 'a stamp outside POOL/runs.txt changed `stop`:\n%s\n%s' % (said, '\n'.join(started))
    (pool / 'stop.flag').unlink()
    (pool / 'runs.txt').write_text('\n%s\n' % (pool / 'r1'))
    rc, cancel2, _ = run('python3', inst / 'pool' / 'supply.py', pool, 'cancel', site=inst / 'site.json')
    assert rc == 0, cancel2
    said_stop2 = cancel2 + TWO[0] + '\n' + TWO[1] % pool + '\n'
    rc, said, started = run('bash', launcher, pool, 'stop')
    assert rc == 0 and started == want_stop and said == said_stop2, 'stop of a pool on a cluster with a stamped run:\n%s\n%s' % (said, '\n'.join(started))
    rc, said, started = run('bash', launcher, pool, 'status')
    rc2, a2, _ = run('python3', inst / 'pool' / 'supply.py', pool, 'status', site=inst / 'site.json')
    rc2, b2, _ = run('python3', inst / 'node' / 'hold.py', pool, 'status', site=inst / 'site.json')
    if 'precheck.status(' in launcher.read_text():                     # this launcher says how a run was made
        k = len(head(pool))
        told = 'python3 -B -c import sys; sys.path.insert(0, sys.argv[1]); import c2vtree, precheck; sys.stdout.write(precheck.status(sys.argv[2])) %s %s' % (inst, pool)
        line = 'run r1 was made as backend slurm, models codex\n'
        assert rc == 0 and started == want[:k] + [told] + want[k:], 'status of a pool with a stamped run started\n%s\nnot\n%s' % (
            '\n'.join(started), '\n'.join(want[:k] + [told] + want[k:]))
        assert said == line + a2 + b2 + 'no alarm\n', 'status of a pool with a stamped run printed\n%s\nnot\n%s' % (said, line + a2 + b2 + 'no alarm\n')
        (pool / 'r1' / 'stamp.json').rename(pool / 'r1' / 'stamp.aside')   # the same run without its record: nothing is said, nothing more is started
        rc, said, started = run('bash', launcher, pool, 'status')
        (pool / 'r1' / 'stamp.aside').rename(pool / 'r1' / 'stamp.json')
        assert rc == 0 and started == want and said == a2 + b2 + 'no alarm\n', 'status of a pool whose run has no stamp:\n%s\n%s' % (said, '\n'.join(started))
        done.append('a pool on a cluster with a run that has a stamp: `stop` as before; `status` says first `%s` and starts the one program that says it, '
                    'nothing else is new; without the stamp nothing is said' % line.strip())
    else:
        assert rc == 0 and started == want and said == a2 + b2 + 'no alarm\n', (said, started)
        done.append('a pool on a cluster with a run that has a stamp: the lines and the programs of before')

    # ------------------------------------------------------------ 3. the two defaults written out: the keys left out
    named = pool_of('named', dict(made, backend='slurm', models=dict(made.get('models') or {}, mode='both')))
    rc, said, started = run('bash', launcher, named, 'status')
    assert rc == 0 and said == said_status.replace(str(pool), str(named)), said
    assert started == [w.replace(str(pool), str(named)) for w in want], 'status with the defaults written out started\n%s' % '\n'.join(started)
    rc, said, started = run('bash', launcher, named, 'stop')
    assert rc == 0 and said == said_stop.replace(str(pool), str(named)), said
    assert started == [w.replace(str(pool), str(named)) for w in want_stop], 'stop with the defaults written out started\n%s' % '\n'.join(started)
    (named / 'r0' / 'stage').mkdir(parents=True)
    rc, said, started = run('bash', launcher, named, 'resume', named / 'r0')
    assert rc == 0 and said == said_resume and started == [w.replace(str(pool), str(named)) for w in want_resume], (said, started)
    done.append('"backend": "slurm" and "mode": "both" written out: the lines and the programs of a site that chose nothing')

    # ------------------------------------------------------------ 4. "backend": "local"
    # From here on this test asks for `job stop`, which ends what dead jobs left on this machine (the sweep): so it
    # takes the lock of the tests of the backend, as a test that starts local jobs does (tests/more/_local_lock.py).
    import _local_lock
    LOCK = _local_lock.take('port_PR1_stop')
    site = dict(made, backend='local', local=_port_PR1.group(siteconf, tmp / 'state'))
    del site['slurm']
    loc = pool_of('local', site)
    rc, said, started = run('bash', launcher, loc, 'status')
    assert rc == 0 and said.rstrip().endswith('no local job of %s is alive' % loc), said
    assert started[-1] == 'python3 %s/pool/supply.py %s job list' % (loc / 'install', loc), started
    rc, said, started = run('bash', launcher, loc, 'stop')
    lines = said.splitlines()
    i = lines.index(TWO[0])
    assert rc == 0 and lines[i + 1] == TWO[1] % loc and lines[i + 2] == 'local jobs of the pool: all ended', said
    k = started.index('python3 %s/pool/supply.py %s job stop' % (loc / 'install', loc))
    more = ['grep -q -w blank %s/node/hold.py' % (loc / 'install')] + (['python3 %s/node/hold.py %s blank all' % (loc / 'install', loc)] if verb else [])
    assert started[k + 1:] == more, 'after the wait for the local jobs `stop` started\n%s' % '\n'.join(started[k + 1:])
    assert not [w for w in started if w.split()[0] in ('sbatch', 'squeue', 'scancel', 'sacct', 'srun')], started
    (loc / 'r0' / 'stage').mkdir(parents=True)
    rc, said, started = run('bash', launcher, loc, 'resume', loc / 'r0')
    assert rc == 0 and said == said_resume, said             # (no run of the pool has not ended: nothing more is said)
    k = started.index('python3 %s/gate.py %s --resume' % (loc / 'install', loc / 'r0'))       # (then the site file is read, as in `stop`)
    assert k < len(started) - 1 and started[-1] == 'python3 %s/pool/supply.py %s job supply' % (loc / 'install', loc), started
    assert not [w for w in started if w.split()[0] in ('sbatch', 'squeue', 'scancel', 'sacct', 'srun')], started
    done.append('on the backend local `stop` waits for the local jobs after the launcher\'s lines, then asks node/hold.py for its verb `blank` (%s), '
                '`status` ends with the local jobs, and `resume` asks after gate.py whether a supply runs' % ('there: called' if verb else 'not in this tree: not called'))

    # ------------------------------------------------------------ 5. the two lines about a supply: who says them, and how often
    LINE = 'mem: the marker is now previous-block.json; a node of the pool starts the scheduler again\n'
    NOT_ENDED = 'nothing starts a worker, and 1 run of the pool has not ended (mem)\n'
    TWICE = 2        # KNOWN LIMIT (said twice): behind the launcher of a local site, for a waited run stamped `local`: gate.py, then `job supply`

    def none(pool):
        return 'no supply of this pool runs on this machine: %sto go on, run: tools/launch.sh %s supply\n' % (NOT_ENDED, pool)

    def waiting(name, stamped=True, waits=True, of=None):
        """A pool (of the local site, or of the site `of`) with one run, `mem`, that has not ended: it waits for a
        person (or not), and its stamp says `local` (or it has none)."""
        pool = pool_of(name, site if of is None else of)
        r = pool / 'mem'
        for d in ('q/todo', 'q/run', 'q/done', 'stage'):
            (r / d).mkdir(parents=True)
        (pool / 'runs.txt').write_text('%s\n' % r)
        if waits:
            (r / 'blocked.json').write_text(json.dumps(dict(
                state='WAITING', stage='1-lead', reason='made up for this test', at=time.time() - 50, since=time.time() - 50,
                resume=['python3 %s %s --resume' % (pool / 'install' / 'gate.py', r)], kind='Refused', run='mem')))
        if stamped:
            _port_PR1.stamp(r)
        return pool, r

    def asked(started, pool, r, supply=True):
        """Whether the launcher of this pool started gate.py once, in the words of the reference, and (on a machine
        without a scheduler) `job supply` once, last; on a site with a scheduler no `job` verb at all."""
        inst = pool / 'install'
        gate_py, verb = 'python3 %s/gate.py %s --resume' % (inst, r), 'python3 %s/pool/supply.py %s job supply' % (inst, pool)
        mine = [w for w in started if w.startswith(('python3 %s/gate.py ' % inst, 'python3 %s/pool/supply.py ' % inst))]
        return mine == [gate_py, verb] and started[-1] == verb if supply else mine == [gate_py] and started[-1] == gate_py

    def resumed(pool, r, named=None, by=None):
        """What `tools/launch.sh POOL resume RUN` prints on a machine without a scheduler."""
        rc, said, started = run('bash', by or launcher, named or pool, 'resume', r)
        assert rc == 0 and asked(started, pool, r), (rc, said, started)
        return said

    # First, the case in which silence would leave a person waiting: a site with a scheduler (the default written
    # out, or nothing chosen) and a run whose stamp says `local`. The launcher asks no `job supply` there, and
    # gate.py says the lines: once, and never nobody.
    for name, of in (('l-slurm', dict(made, backend='slurm')), ('l-nothing', made)):
        pool, r = waiting(name, of=of)
        rc, said, started = run('bash', launcher, pool, 'resume', r)
        assert started == head(pool) + ['readlink -m %s' % r, 'python3 %s/gate.py %s --resume' % (pool / 'install', r)], (
            'a site with a scheduler, a run stamped local: `resume` started\n%s' % '\n'.join(started))
        assert rc == 0 and said == LINE + none(pool), 'a site with a scheduler, a run stamped local:\n%s' % said
    # KNOWN LIMIT (said twice). A run whose stamp says `local` and that waited, resumed by the launcher of a local
    # site: gate.py says the two lines, and the launcher's `job supply` says them again.
    pool, r = waiting('l-none')
    said = resumed(pool, r)
    assert said == LINE + none(pool) * TWICE, 'a stamped run that waited, no supply:\n%s' % said
    assert not (r / 'blocked.json').exists() and (r / 'previous-block.json').exists()
    said = resumed(pool, r)                                  # the same run a second time: it does not wait any more, gate.py asks nothing
    assert said == 'mem does not wait (no blocked.json)\n' + none(pool), 'a stamped run that does not wait, no supply:\n%s' % said
    pool, r = waiting('l-stopped')
    flag = pool / 'stop.flag'
    flag.write_text('stopped by hand (this test)\n')
    said = resumed(pool, r)
    assert said == LINE + ('the pool is stopped (%s): %sto go on: move that flag aside, then run: tools/launch.sh %s supply\n' % (flag, NOT_ENDED, pool)) * TWICE, (
        'a stamped run that waited, the pool stopped:\n%s' % said)
    pool, r = waiting('l-link')                              # the pool named by a relative path that goes through a link
    os.symlink(pool, tmp / 'l-by-link')
    said = resumed(pool, r, named='l-by-link')
    assert said == LINE + none(pool) * TWICE, 'the pool named by a relative path through a link:\n%s' % said
    pool, r = waiting('l-spelled')                           # the launcher under another name (a link)
    os.symlink(launcher, tmp / 'go.sh')
    said = resumed(pool, r, by=tmp / 'go.sh')
    assert said == LINE + none(pool) * TWICE, 'the launcher under another name:\n%s' % said
    # Once. With a supply running: one line that says so, from `job supply`, and none of the two.
    pool, r = waiting('l-supply')
    standin = tmp / 'standin' / 'supply.py'                  # a process that looks like the supply of the pool, and does nothing
    standin.parent.mkdir()
    standin.write_text('import time\ntime.sleep(300)\n')
    sup = subprocess.Popen([sys.executable, '-B', str(standin), str(pool), 'auto'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(1)
        said = resumed(pool, r)
        assert said == LINE + 'the supply of this pool runs (pid %d): it starts a worker when work waits\n' % sup.pid, 'a stamped run that waited, a supply running:\n%s' % said
    finally:
        sup.kill()
        sup.wait()
    pool, r = waiting('l-nostamp', stamped=False)            # a run without a stamp: gate.py does not ask; `job supply` says them
    said = resumed(pool, r)
    assert said == LINE + none(pool), 'a run without a stamp that waited, no supply:\n%s' % said
    # The launcher of another pool: gate.py says the lines of the run's pool, `job supply` those of the launcher's pool.
    other, _ = waiting('l-other', waits=False)
    pool, r = waiting('l-mine')
    rc, said, started = run('bash', launcher, other, 'resume', r)
    assert rc == 0 and asked(started, other, r), (rc, said, started)
    assert said == LINE + none(pool) + none(other), 'the launcher of another pool:\n%s' % said
    # gate.py ends not 0: the launcher ends there with its code (`set -e`), and `job supply` is not asked.
    rc, said, started = run('bash', launcher, pool, 'resume', pool / 'nothing')
    assert rc == 1 and said == '%s is not a run folder\n' % (pool / 'nothing'), 'a folder that is no run: exit %d\n%s' % (rc, said)
    assert asked(started, pool, pool / 'nothing', supply=False), started
    # By hand, the marker's own command: once, by gate.py. Who the parent is decides nothing: a parent with the words
    # `launch.sh POOL resume` that asks nothing after the command gets the lines from gate.py as every caller does.
    pool, r = waiting('l-hand')
    rc, said, started = run('python3', pool / 'install' / 'gate.py', r, '--resume', site=pool / 'install' / 'site.json')
    assert rc == 0 and said == LINE + none(pool), 'by hand:\n%s' % said
    rc, said, started = run('python3', pool / 'install' / 'pool' / 'supply.py', pool, 'job', 'supply', site=pool / 'install' / 'site.json')
    assert rc == 0 and said == none(pool), '`job supply` by hand:\n%s' % said
    fake = tmp / 'made-launcher' / 'launch.sh'
    fake.parent.mkdir()
    fake.write_text('#!/bin/bash\n# made up by tests/more/port_PR1_stop.py\npython3 "$GATE" "$RUN" --resume\n')
    pool, r = waiting('l-words')
    by = dict(GATE=str(pool / 'install' / 'gate.py'), RUN=str(r))
    rc, said, started = run('bash', fake, pool, 'resume', site=pool / 'install' / 'site.json', more=by)
    assert rc == 0 and said == LINE + none(pool), 'a parent with the words `launch.sh POOL resume`:\n%s' % said
    done.append('on the backend local the two lines that say that nothing will start a worker after `resume`: KNOWN LIMIT (said twice): behind '
                'the launcher for a run stamped local that waited (no supply; the pool stopped; the pool named through a link; the launcher '
                'under another name), once by gate.py and once by `job supply`; once, by `job supply`, for a run that does not wait and for a '
                'run without a stamp; with a supply running one line says so; the launcher of another pool: gate.py says the run\'s pool and '
                '`job supply` the launcher\'s; gate.py ending 1 ends the launcher with 1 and `job supply` is not asked; by hand, and under a '
                'parent with the words `launch.sh POOL resume`: once, by gate.py; on a site with a scheduler (written out, or nothing chosen) '
                'a run stamped local: once, by gate.py, and the launcher starts no program more')
else:
    done.append('(this tree has no site key `backend`: parts 2 to 5 not made)')
shutil.rmtree(tmp, ignore_errors=True)
print('port_PR1_stop: ' + '; '.join(done))
