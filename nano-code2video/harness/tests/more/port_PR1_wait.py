# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A run that waits for a person, on the backend `local`: its worker ends, and when the run is let go on a worker
starts again with nobody's command (pool/local.py, "Who starts the worker again"). Real programs, no model.

The programs are a copy of this tree's, byte for byte: the supply (`supply.py POOL auto`), the adapter and the local
job, node/head.sh, node/agent.py, gate.py, the launcher. One file of the copy is a stand-in: sched.py, the
scheduler the agent hosts. It hands out one render task. The first time it says that the render did not fit its
GPU: it puts the task's record aside, makes the run wait (gate.block, kind MemoryShort) and leaves with 2, as a
scheduler does. After a resume it hands the task out again and ends the run. The pools are test pools with one
pretended card (POOL/fake, PILOT_TEST_GPUS); the box is the stand-in of the made-up site, which runs nothing; no
session is started, no model is asked, no login is read.

1. Pool A. The supply is started (as `tools/launch.sh POOL supply` starts it; the launcher itself refuses the
   variable of pretended cards). By itself: a worker starts, the scheduler hands out the task, the task ends, the
   run waits. The worker ends by itself (node/agent.py: idle, and every run ended or waiting). The supply stays up
   and starts nothing; `job list` says that no job lives and that the pool's clocks stand still; `job supply`
   says that the supply runs.
2. `python3 INSTALL/gate.py RUN --resume`, and no other command. A worker starts by itself; the task that did not
   fit is handed out again, to that worker, and ends; the run ends; the worker ends. The shell that started the
   supply named a library in BOX_ASSETS: the sandbox of the task shows that folder as ~/assets (the worker has the
   environment of the supply, as a cluster's job has through `sbatch --export=ALL`).
3. The clocks. The break of the pool begins at the first worker's last sign of life and ends at the second
   worker's first; the run's wait is one line of RUN/waited.jsonl; hold.shift() counts the time from the moment
   the run began to wait to the second worker's first sign of life once.
4. Pool B: `tools/launch.sh POOL stop` while the run waits, then `tools/launch.sh POOL resume RUN`. The marker is
   moved, and the launcher says that the pool is stopped and which command goes on; `job list` says the same.
   KNOWN LIMIT (said twice): the run's stamp says `local` and it waited, so gate.py says the two lines and the
   launcher's `job supply` says them again. Twice is kept: it is the safe side of not at all.
   Nothing starts: the supply ends by itself, no job of the pool is started, and `tools/launch.sh POOL supply`
   refuses while the flag is there. With the flag moved aside `job list` names the one command; the supply is
   started again, and the run goes on and ends.
5. No Slurm command is run; nothing is left."""
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
tree = Path(sys.argv[1]).resolve()
tmp = Path(tempfile.mkdtemp(prefix='port_PR1_wait-')).resolve()

# ---------------------------------------------------------------- a copy of the programs, with the stand-in scheduler
inst = tmp / 'install'
inst.mkdir()
groups = ast.literal_eval(re.search(r'^GROUPS = (\(.*\))$', (tree / 'c2vtree.py').read_text(), re.M).group(1))
for f in tree.iterdir():
    if f.is_file():
        shutil.copy(f, inst / f.name)
    elif f.name in groups:                               # the programs: copied, so that sched.py can be the stand-in
        shutil.copytree(f, inst / f.name, ignore=shutil.ignore_patterns('__pycache__'))
    elif f.is_dir() and not f.name.startswith(('.', '__')):
        os.symlink(f, inst / f.name)                     # the texts and data of the install (roles, judge, kit, ...): as they are
REAL = ('pool/supply.py', 'pool/local.py', 'pool/backend.py', 'node/head.sh', 'node/agent.py', 'node/idle.py', 'node/hold.py', 'gate.py', 'tools/launch.sh')
for name in REAL:
    assert (inst / name).read_bytes() == (tree / name).read_bytes(), name
(inst / 'sched.py').write_text('''"""A stand-in for sched.py (tests/more/port_PR1_wait.py): one stage with one render task. The first time the
render "does not fit its GPU" and the run waits for a person; after a resume the task is handed out again."""
import json
import os
import sys
import time
from pathlib import Path

import c2vtree  # noqa: F401
import gate

run = Path(sys.argv[1]).resolve()
term = int(sys.argv[sys.argv.index('--term') + 1])
q, name = run / 'q', 'fit'
d = run / '1-lead' / name


def write(p, o):
    tmp = p.with_name('.%s.%d.tmp' % (p.name, os.getpid()))
    tmp.write_text(json.dumps(o))
    os.replace(tmp, p)


def say(text):
    with open(run / 'standin.log', 'a') as f:
        f.write('%.3f term %d %s\\n' % (time.time(), term, text))


again = (run / 'previous-block.json').exists()
say('starts after a resume' if again else 'starts')
write(run / 'lease' / 'hb', dict(t=time.time(), term=term))
(d / 'inputs').mkdir(parents=True, exist_ok=True)
(d / 'inputs' / 'ROLE').write_text('render\\n')
(run / 'tasks').mkdir(exist_ok=True)
now = time.time()
task = dict(name=name, dir=str(d), question='q%d' % term, kind='cmd', cmd='echo rendered', ngpu=1, born=now, deadline=now + 600, hard=now + 660)
write(run / 'tasks' / (name + '.json'), task)            # the journal, then the queue (lib.submit)
write(q / 'todo' / ('g_%s.json' % name), task)
say('handed out')
done = q / 'done' / (name + '.json')
while not done.exists():
    if (run / 'stop.flag').exists() or (run.parent / 'stop.flag').exists():
        say('stopped')
        sys.exit(0)
    write(run / 'lease' / 'hb', dict(t=time.time(), term=term))
    time.sleep(0.5)
rec = json.loads(done.read_text())
say('done rc %s node %s' % (rec.get('rc'), rec.get('node')))
if not again:                                            # the render did not fit: its record is put aside, the run waits
    stamp = int(time.time())
    os.replace(done, q / 'done' / ('.short.%s.%d' % (name, stamp)))
    os.replace(run / 'tasks' / (name + '.json'), run / 'tasks' / ('.short.%s.%d' % (name, stamp)))
    gate.block(run, '1-lead', 'GPU memory is short (a stand-in): the render of task %s does not fit its GPU' % name,
               ['free the card, then: python3 %s %s --resume' % (Path(gate.__file__).resolve(), run)], kind='MemoryShort')
    say('waits')
    os.unlink(run / 'lease' / 'hb')
    sys.exit(gate.EXIT)
write(run / 'stage' / '1-lead.json', dict(done=time.time()))
(run / 'stop.flag').write_text('done\\n')
say('ended')
''')

sys.path.insert(0, str(inst))
import c2vtree  # noqa: E402,F401
sys.path.insert(0, str(tree / 'tests' / 'more'))
import siteconf  # noqa: E402
import _site_made  # noqa: E402
import _port_PR1  # noqa: E402
import _local_lock  # noqa: E402
LOCK = _local_lock.take('port_PR1_wait')            # one test of the backend `local` at a time on a machine (tests/more/_local_lock.py)

made_path, made = _site_made.write(tmp / 'made', siteconf.KINDS)
site = dict(made, backend='local', local=_port_PR1.group(siteconf, tmp / 'state'))
del site['slurm']
(inst / 'site.json').write_text(json.dumps(site, indent=1))
py = Path(made['blender']['dir']) / siteconf.BLENDER_PY          # the nodes' Python (node/head.sh): here the one of this test
py.parent.mkdir(parents=True)
py.write_text('#!/bin/sh\nexec "%s" "$@"\n' % sys.executable)
py.chmod(0o755)
assert shutil.which('python3', path='/usr/local/bin:/usr/bin:/bin'), 'node/head.sh and node/box.sh call `python3` from /usr/local/bin:/usr/bin:/bin, and this machine has none there'
called = tmp / 'slurm-calls.log'
for name in ('sbatch', 'squeue', 'scancel', 'sacct', 'srun'):
    f = tmp / 'made' / 'bin' / name
    f.write_text('#!/bin/sh\necho "%s $*" >> %s\nexit 127\n' % (name, called))
    f.chmod(0o755)
for k in list(os.environ):
    if k.startswith(('PILOT_', 'SUPPLY_', 'SLURM_', 'SBATCH_', 'SITE_', 'C2V_')):
        del os.environ[k]
os.environ.update({siteconf.ENV: str(inst / 'site.json'), 'PATH': '%s:%s' % (tmp / 'made' / 'bin', os.environ.get('PATH', '/usr/bin:/bin')),
                   'USER': os.environ.get('USER') or 'person', 'PYTHONDONTWRITEBYTECODE': '1',
                   'PILOT_TEST_GPUS': '1'})       # test pools on a pretended card: nothing is measured before a worker starts
import hold  # noqa: E402
import gate  # noqa: E402
import local  # noqa: E402

assert siteconf.site().backend == 'local'
launcher = inst / 'tools' / 'launch.sh'
LINE = 'mem: the marker is now previous-block.json; a node of the pool starts the scheduler again'
TWO = ['pool stopped: no node is ordered, the pool\'s jobs are cancelled, what ran went back to the queue.',
       'to go on later: move %s/stop.flag aside and start the supply again; the runs continue where they were.']


def until(what, test, limit=60.0):
    t = time.time()
    while time.time() - t < limit:
        got = test()
        if got:
            return got
        time.sleep(0.25)
    raise AssertionError('not within %g s: %s\n%s' % (limit, what, state()))


def text(p):
    try:
        return Path(p).read_text()
    except OSError:
        return ''


def state():
    """What the pools say, for a failure's message."""
    out = []
    for pool in sorted(p for p in tmp.iterdir() if (p / 'runs.txt').exists()):
        out.append('--- %s: supply.log\n%s' % (pool.name, text(pool / 'supply.log')[-1500:]))
        out.append('--- %s: supply.out\n%s' % (pool.name, text(pool / 'supply.out')[-600:]))
        for f in sorted((pool / 'log').glob('node-*.log')):
            out.append('--- %s: %s\n%s' % (pool.name, f.name, text(f)[-1500:]))
        out.append('--- %s: mem/standin.log\n%s' % (pool.name, text(pool / 'mem' / 'standin.log')))
        out.append('--- %s: mem/sched.out\n%s' % (pool.name, text(pool / 'mem' / 'sched.out')[-600:]))
        out.append('--- %s: local/errors.log\n%s' % (pool.name, text(pool / 'local' / 'errors.log')[-600:]))
    return '\n'.join(out)


def mkpool(name):
    """A test pool with one run, `mem`, pinned to the copy as a run is (release.pin)."""
    pool = tmp / name
    (pool / 'log').mkdir(parents=True)
    (pool / 'fake').write_text('')
    os.symlink(inst, pool / 'install')
    run = pool / 'mem'
    for d in ('q/todo', 'q/run', 'q/done', 'q/agents', 'stage', 'lease'):
        (run / d).mkdir(parents=True)
    (run / 'config.json').write_text(json.dumps(dict(res=[256, 144], frames=9, fable=False, view_s=1)))
    (run / 'sched.json').write_text(json.dumps(dict(script='sched.py')))
    p = subprocess.run([sys.executable, '-B', '-c', 'import json, sys\nfrom pathlib import Path\nsys.path.insert(0, sys.argv[1])\nimport c2vtree, release\n'
                        'r = Path(sys.argv[2])\nrelease.pin(r, json.loads((r / "config.json").read_text()), "sched.py")', str(inst), str(run)],
                       capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stderr
    (pool / 'runs.txt').write_text('%s\n' % run)
    _port_PR1.stamp(run)                                # a run of this site: its stamp says `local`, as pool/mkrun.py writes it
    return pool, run


def supply(pool, **shell):
    """`supply.py POOL auto`, as `tools/launch.sh POOL supply` starts it (two-second rounds, no note to the owner).
    shell: variables the shell that starts it holds."""
    out = open(pool / 'supply.out', 'a')
    return subprocess.Popen([sys.executable, '-B', str(inst / 'pool' / 'supply.py'), str(pool), 'auto', '--poll', '2', '--no-notify'],
                            stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, cwd=str(tmp), start_new_session=True,
                            env=dict(os.environ, **shell))


def boxed(run):
    """The command lines the sandbox of the run's task was given: node/box.sh ends in the site's bwrap, which is a
    stand-in here that prints its arguments, one a line, into the task's output."""
    return [text(o).splitlines() for o in sorted((run / '1-lead' / 'fit' / 'log').glob('out*.txt'))]


def recs(pool):
    """The records of the pool's local jobs, in the order of their start."""
    out = []
    for f in (pool / 'local').glob('job-*.json'):
        try:
            out.append(json.loads(f.read_text()))
        except ValueError:
            pass
    return sorted(out, key=lambda r: r['start'])


def ended(pool, n):
    """The record of the pool's n-th job, once the job has ended and nothing of it lives."""
    r = until('the end of job %d of %s' % (n, pool.name), lambda: len(recs(pool)) >= n and recs(pool)[n - 1].get('end') and recs(pool)[n - 1], 120)
    until('nothing of job %s to be left' % r['job'], lambda: not [j for j in local.jobs() if j['job'] == r['job']]
          and not [pid for pid in local._procs() if local._mark(pid) == str(r['job'])], 60)
    return r


def said(pool, word):
    p = subprocess.run([sys.executable, '-B', str(inst / 'pool' / 'supply.py'), str(pool), 'job', word], capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, p.stderr
    return p.stdout.splitlines()


def launch(pool, *words):
    p = subprocess.run(['bash', str(launcher), str(pool)] + [str(w) for w in words], capture_output=True, text=True, timeout=300, cwd=str(tmp))
    return p.returncode, (p.stdout + p.stderr).splitlines()


def waits_once(pool, run, sup):
    """Parts 1 of both pools: a worker starts by itself, the task ends, the run waits, the worker ends by itself."""
    until('the run to wait for a person', lambda: (run / 'blocked.json').exists(), 150)
    marker = json.loads((run / 'blocked.json').read_text())
    assert marker['kind'] == 'MemoryShort' and marker['state'] == 'WAITING' and 'does not fit its GPU' in marker['reason'], marker
    r1 = ended(pool, 1)
    log = text(r1['log'])
    assert r1['how'] == 'ended' and r1['rc'] == 0 and r1.get('pretend') == '1' and r1.get('first'), r1
    assert 'scheduler of mem started here, term 1' in log and 'scheduler of mem ended rc 2' in log and re.search(r'agent \S+-%d ends' % r1['job'], log), log[-1500:]
    assert 'node: local job %d (a machine without a scheduler: pool/local.py)' % r1['job'] in log, log[:600]
    short = [n for n in os.listdir(run / 'q' / 'done') if n.startswith('.short.fit.')]
    assert len(short) == 1 and not (run / 'q' / 'done' / 'fit.json').exists(), os.listdir(run / 'q' / 'done')
    first = json.loads((run / 'q' / 'done' / short[0]).read_text())
    assert first['rc'] == 0 and first['node'].endswith('-%d' % r1['job']) and first['question'] == 'q1', first
    assert sup.poll() is None, 'the supply ended while a run of its pool waits for a person:\n' + state()
    return marker, r1


def goes_on(pool, run, r1):
    """Parts 2: a second worker of the pool, the task again, the end of the run and of the worker."""
    until('a second worker of %s, started by the supply' % pool.name, lambda: len(recs(pool)) >= 2, 150)
    until('the run to end', lambda: (run / 'stop.flag').exists(), 150)
    r2 = ended(pool, 2)
    done = json.loads((run / 'q' / 'done' / 'fit.json').read_text())
    assert done['rc'] == 0 and done['node'].endswith('-%d' % r2['job']) and done['question'] == 'q2', done
    assert r2['how'] == 'ended' and r2['rc'] == 0 and r2['job'] != r1['job'] and len(recs(pool)) == 2, recs(pool)
    lines = [x.split(' ', 1)[1] for x in text(run / 'standin.log').splitlines()]
    assert lines == ['term 1 starts', 'term 1 handed out', 'term 1 done rc 0 node %s' % json.loads(
        (run / 'q' / 'done' / [n for n in os.listdir(run / 'q' / 'done') if n.startswith('.short.')][0]).read_text())['node'], 'term 1 waits',
        'term 2 starts after a resume', 'term 2 handed out', 'term 2 done rc 0 node %s' % done['node'], 'term 2 ended'], lines
    assert 'scheduler of mem started here, term 2' in text(r2['log'])
    return r2


# ---------------------------------------------------------------- 1. the run waits, its worker ends, the supply stays
A, runA = mkpool('a')
assets = tmp / 'the library the shell names'
assets.mkdir()
(assets / 'made-up.hdr').write_text('made up')
supA = supply(A, BOX_ASSETS=str(assets))                # the shell that starts the supply names a library, as it may on a cluster
marker, r1 = waits_once(A, runA, supA)
while time.time() - r1['start'] < 70:                   # (the supply's ledger strikes a job that is gone when it is a minute old, as on a cluster)
    assert supA.poll() is None and len(recs(A)) == 1 and not [j for j in local.jobs() if j['folder'] == str(A / 'local')], state()
    time.sleep(2)
lines = said(A, 'list')
assert lines[0] == 'no local job of %s is alive' % A and lines[1].startswith('BREAK since ') and 'none of the pool\'s clocks runs' in lines[1], lines
assert not [x for x in lines if 'nothing starts a worker' in x], lines
assert said(A, 'supply') == ['the supply of this pool runs (pid %d): it starts a worker when work waits' % supA.pid]
assert '1 runs wait for a person (mem): no node is ordered; the supply stays up' in text(A / 'supply.log'), text(A / 'supply.log')[-1500:]

# ---------------------------------------------------------------- 2. the resume command of the marker, and nothing else
t_res = time.time()
p = subprocess.run([sys.executable, '-B', str(inst / 'gate.py'), str(runA), '--resume'], capture_output=True, text=True, timeout=60)
assert p.returncode == 0 and p.stdout == LINE + '\n' and not p.stderr, (p.stdout, p.stderr)
r2 = goes_on(A, runA, r1)
took = r2['start'] - t_res
assert took < 60, 'the second worker was started %.0f s after the resume\n%s' % (took, state())
# the worker has the BOX_ASSETS of the shell that started the supply (a cluster's job has it through sbatch --export=ALL):
# the sandbox of its task shows that folder as ~/assets
lines = boxed(runA)
assert lines and all(['--ro-bind', str(assets), '/home/c2v/assets'] in [w[i:i + 3] for i in range(len(w))] for w in lines), lines
assert text(A / 'supply.log').count('no node alive that can host a scheduler') >= 2, text(A / 'supply.log')[-1500:]      # (the supply's reason, both times)
supA.terminate()
supA.wait(timeout=60)

# ---------------------------------------------------------------- 3. the clocks
at = float(marker['at'])
over = [json.loads(f.read_text()) for f in sorted((A / 'holds').glob('break-*.json'))]
assert len(over) == 1, over
assert over[0]['start'] == r1['sign'] and over[0]['end'] == r2['first'], ('the break is not from the first worker\'s last sign of life to the second\'s first', over, r1, r2)
assert at - 6 <= over[0]['start'] <= at + 40 and t_res < over[0]['end'], (at, t_res, over)
w = gate.waits(runA)
assert len(w) == 1 and w[0][0] == at and abs(w[0][1] - t_res) < 5, (w, at, t_res)
last = json.loads((A / hold.BREAK).read_text())           # (the second worker has ended too: the break that is open now)
assert last['start'] == r2['sign'], (last, r2)
now = time.time()
shift = hold.shift(A, None, at, run=runA)
want = (r2['first'] - at) + (now - last['start'])       # the wait and the break touch: one span from the block to the new worker's first sign
assert abs(shift - want) < 2, ('hold.shift counts %.1f s since the run began to wait, not %.1f' % (shift, want), at, t_res, over, last)
assert abs(hold.shift(A, None, at) - ((r2['first'] - max(at, over[0]['start'])) + (now - last['start']))) < 2      # (without the run: the breaks alone)

# ---------------------------------------------------------------- 4. `stop` while the run waits: nothing starts
B, runB = mkpool('b')
supB = supply(B)
markerB, k1 = waits_once(B, runB, supB)
rc, lines = launch(B, 'stop')
i = lines.index(TWO[0])
assert rc == 0 and lines[i + 1] == TWO[1] % B and lines[i + 2] == 'local jobs of the pool: all ended', lines
rc, lines = launch(B, 'resume', runB)
flag = B / 'stop.flag'
STOPPED = ['the pool is stopped (%s): nothing starts a worker, and 1 run of the pool has not ended (mem)' % flag,
           'to go on: move that flag aside, then run: tools/launch.sh %s supply' % B]
assert rc == 0 and lines == [LINE] + STOPPED + STOPPED, lines            # KNOWN LIMIT (said twice): by gate.py, then by `job supply`
assert not (runB / 'blocked.json').exists() and (runB / 'previous-block.json').exists()
assert said(B, 'list')[-2:] == STOPPED and said(B, 'supply') == STOPPED, (said(B, 'list'), said(B, 'supply'))
until('the supply of a stopped pool to end by itself', lambda: supB.poll() is not None, 150)
time.sleep(5)
assert len(recs(B)) == 1 and not local.supplies(B) and not [j for j in local.jobs() if j['folder'] == str(B / 'local')], (recs(B), state())
rc, lines = launch(B, 'supply')
assert rc == 1 and lines == ['the pool is stopped (POOL/stop.flag): move the flag aside first'], lines
assert len(recs(B)) == 1 and not local.supplies(B)
os.rename(flag, B / 'stop.flag.aside')                  # the way on
assert said(B, 'list')[-2:] == ['no supply of this pool runs on this machine: nothing starts a worker, and 1 run of the pool has not ended (mem)',
                                'to go on, run: tools/launch.sh %s supply' % B], said(B, 'list')
supB2 = supply(B)
k2 = goes_on(B, runB, k1)
lines = boxed(runB)                                     # (a shell that named no library: that folder is not shown)
assert lines and not [w for w in lines if str(assets) in w], lines
supB2.terminate()
supB2.wait(timeout=60)

# ---------------------------------------------------------------- 5. nothing asked a scheduler, nothing is left
assert not called.exists(), 'a Slurm command was run:\n%s' % text(called)
mine = {str(r['job']) for pool in (A, B) for r in recs(pool)}
assert len(mine) == 4 and not [j for j in local.jobs() if str(j['job']) in mine] and not local.supplies(A) and not local.supplies(B)
assert not [pid for pid in local._procs() if local._mark(pid) in mine], 'processes of this test\'s jobs are left'
shutil.rmtree(tmp, ignore_errors=True)
print('port_PR1_wait: with the real supply, adapter, node/head.sh, node/agent.py and gate.py and a stand-in scheduler: a run that waits for a person '
      'lets its worker end and the supply stay; after `gate.py RUN --resume` alone a worker was started %.0f s later, the task that did not fit was '
      'handed out again to it and ended, the run ended; the break runs from the first worker\'s last sign of life to the second\'s first and '
      'hold.shift counts wait and break once; the sandbox of the task shows as ~/assets the folder the shell that started the supply named in '
      'BOX_ASSETS; after `stop` the resume starts nothing, the launcher (twice: a known limit) and `job list` name the command, and with the '
      'flag aside and the supply started again the run ended; no Slurm command was run' % took)
