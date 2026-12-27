# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""`python3 gate.py RUN --resume`, the command a run's marker names: what it asks and what it prints.

1. A run without a stamp (every run of a cluster). The output is the line of before, byte for byte. The process
   asks nothing more than before but the keeper of the stamp (siteconf.made): the calls at RUN/stamp.json are one
   exists and one is_symlink, and the file is never opened (with a stamp: one exists and one read, and the file is
   opened once; a read is one look, whichever call the keeper reads with, so the count holds for a keeper that
   reads through read_text and for one that reads through open); no site file is opened, though the shell names one that chose the backend `local`
   (the caller's shell decides nothing); /proc is not listed; no process is started; the modules backend, local,
   hold and supply are not loaded. The calls are written down: the last line of this test names the files the
   process opened. The same with a stamp that says `slurm` and `both`: a default written out is the key left out.
2. A run whose stamp names the backend `local`, in a pool whose run has not ended:
   a supply of the pool runs: the line of before, and nothing more;
   none runs: the line of before, then the two lines with the one command;
   the pool is stopped: the line of before, then the two lines that name the flag.
   The lines are those `supply.py POOL job supply` prints: one function says it (local.unkept).
3. The same run, and no site file in reach of the shell: the line of before, one line that says that the supply
   could not be asked for, exit 0: the resume itself is done.
4. A file that is no stamp: the line of before, then the keeper's sentence, exit 0.
No model is asked, no login is read, no job is started."""
import json
import os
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

tmp = Path(tempfile.mkdtemp(prefix='port_PR1_gate-')).resolve()
made_path, made = _site_made.write(tmp / 'made', siteconf.KINDS)
site = dict(made, backend='local', local=_port_PR1.group(siteconf, tmp / 'state'))
del site['slurm']
local_site = tmp / 'local.json'
local_site.write_text(json.dumps(site))
env = {k: v for k, v in os.environ.items() if not k.startswith(('PILOT_', 'SUPPLY_', 'SLURM_', 'SBATCH_', 'SITE_', 'C2V_'))}
env.update({siteconf.ENV: str(local_site), 'PYTHONDONTWRITEBYTECODE': '1', 'USER': env.get('USER') or 'person'})
LINE = 'mem: the marker is now previous-block.json; a node of the pool starts the scheduler again\n'
gate_py = tree / 'gate.py'


def mkpool(name, stamp=None):
    """A pool with one run, `mem`, that waits for a person. stamp: the text of RUN/stamp.json, or None for no file."""
    pool = tmp / name
    run = pool / 'mem'
    for d in ('q/todo', 'q/run', 'q/done', 'stage'):
        (run / d).mkdir(parents=True)
    (pool / 'runs.txt').write_text('%s\n' % run)
    (run / 'blocked.json').write_text(json.dumps(dict(state='WAITING', stage='1-lead', reason='made up for this test', at=time.time() - 50,
                                                      since=time.time() - 50, resume=['python3 %s %s --resume' % (gate_py, run)], kind='Refused', run='mem')))
    if stamp is not None:
        (run / 'stamp.json').write_text(stamp)
    return pool, run


def resume(run, **more):
    p = subprocess.run([sys.executable, '-B', str(gate_py), str(run), '--resume'], capture_output=True, text=True, timeout=120, env=dict(env, **more), cwd=str(tmp))
    assert not (run / 'blocked.json').exists() and (run / 'previous-block.json').exists(), (p.stdout, p.stderr)
    return p.returncode, p.stdout, p.stderr


# ---------------------------------------------------------------- 1. a run without a stamp: the line of before, and what is asked
watch = tmp / 'watch.py'
watch.write_text(r'''"""Runs a program as `python3 PROGRAM ARG...` and writes down what it asked (tests/more/port_PR1_gate.py)."""
import json
import os
import runpy
import sys
from pathlib import Path

events, looks = [], []
PROC = ('subprocess.Popen', 'os.system', 'os.exec', 'os.posix_spawn', 'os.spawn', 'os.fork', 'os.forkpty', 'pty.spawn')


def hook(ev, args):
    if ev in ('open', 'os.listdir', 'os.scandir') or ev in PROC:
        events.append([ev, str(args[0]) if args else ''])


sys.addaudithook(hook)
READS = ('read_text', 'read_bytes', 'open')    # one read of the file is one look, whichever of the three the keeper uses
inside = [0]
for m in ('exists', 'is_symlink', 'is_file') + READS:                          # (as the counter of tests/more/port_s0_kept.py)
    def counted(m=m, real=getattr(Path, m)):
        def f(self, *a, **k):
            mine = self.name == 'stamp.json'
            if mine and not inside[0]:                                         # (read_text opens the file itself: not counted twice)
                looks.append('read' if m in READS else m)
            inside[0] += mine
            try:
                return real(self, *a, **k)
            finally:
                inside[0] -= mine
        return f
    setattr(Path, m, counted())
out = sys.argv[1]
sys.argv = sys.argv[2:]
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0])))
try:
    runpy.run_path(sys.argv[0], run_name='__main__')
finally:
    got = dict(events=list(events), looks=list(looks), modules=sorted(m for m in sys.modules if m in ('backend', 'local', 'hold', 'supply', 'siteconf')))
    with open(out, 'w') as f:
        json.dump(got, f)
''')
opened = {}
for name, stamp, want in (('none', None, ['exists', 'is_symlink']),
                          ('written', json.dumps(dict(backend='slurm', models='both')), ['exists', 'read'])):
    pool, run = mkpool('p1-' + name, stamp)
    p = subprocess.run([sys.executable, '-B', str(watch), str(tmp / ('asked-%s.json' % name)), str(gate_py), str(run), '--resume'],
                       capture_output=True, text=True, timeout=120, env=env, cwd=str(tmp))
    assert p.returncode == 0 and p.stdout == LINE and not p.stderr, 'a run with %s stamp: %r %r' % (name, p.stdout, p.stderr)
    got = json.loads((tmp / ('asked-%s.json' % name)).read_text())
    assert got['looks'] == want, 'a run with %s stamp: the calls at stamp.json are %r, not %r' % (name, got['looks'], want)
    opens = [e[1] for e in got['events'] if e[0] == 'open' and os.path.basename(e[1]) == 'stamp.json']    # every opening, by whatever call
    assert opens == [str(run / 'stamp.json')] * (stamp is not None), 'a run with %s stamp: stamp.json was opened %d times: %r' % (name, len(opens), opens)
    assert got['modules'] == ['siteconf'], 'a run with %s stamp loaded %r' % (name, got['modules'])
    ev = [e for e in got['events'] if e[1] != str(tmp / ('asked-%s.json' % name))]
    bad = [e for e in ev if e[0] not in ('open', 'os.listdir', 'os.scandir')                               # a process
           or e[1] in (str(local_site), str(tree / 'site.json')) or e[1].endswith('/site.json')            # a site file
           or e[1] == '/proc' or e[1].startswith('/proc/')                                                 # a look for a supply
           or os.path.basename(e[1]) in ('local.py', 'backend.py', 'hold.py', 'supply.py')]
    assert not bad, 'a run with %s stamp asked more than the keeper: %r' % (name, bad)
    opened[name] = sorted({os.path.basename(e[1]) for e in ev if e[0] == 'open' and not e[1].endswith(('.py', '.pyc')) and '/lib/python' not in e[1]})
    assert (run / 'previous-block.json').exists() and not (run / 'blocked.json').exists()

# ---------------------------------------------------------------- 2. a run made on a machine without a scheduler
STAMP = json.dumps(dict(backend='local', models='both'))
standin = tmp / 'standin' / 'supply.py'                 # a process that looks like the supply of a pool, and does nothing
standin.parent.mkdir()
standin.write_text('import time\ntime.sleep(300)\n')


def job_supply(pool):
    p = subprocess.run([sys.executable, '-B', str(tree / 'pool' / 'supply.py'), str(pool), 'job', 'supply'], capture_output=True, text=True, timeout=120, env=env)
    assert p.returncode == 0, p.stderr
    return p.stdout


pool, run = mkpool('p2-supply', STAMP)
sup = subprocess.Popen([sys.executable, '-B', str(standin), str(pool), 'auto'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    time.sleep(1)
    rc, out, err = resume(run)
    assert rc == 0 and out == LINE and not err, (out, err)
    assert job_supply(pool) == 'the supply of this pool runs (pid %d): it starts a worker when work waits\n' % sup.pid
finally:
    sup.kill()
    sup.wait()

pool, run = mkpool('p2-none', STAMP)
NONE = ('no supply of this pool runs on this machine: nothing starts a worker, and 1 run of the pool has not ended (mem)\n'
        'to go on, run: tools/launch.sh %s supply\n' % pool)
rc, out, err = resume(run)
assert rc == 0 and out == LINE + NONE and not err, (out, err)
assert job_supply(pool) == NONE

pool, run = mkpool('p2-stopped', STAMP)
(pool / 'stop.flag').write_text('stopped by hand\n')
STOPPED = ('the pool is stopped (%s): nothing starts a worker, and 1 run of the pool has not ended (mem)\n'
           'to go on: move that flag aside, then run: tools/launch.sh %s supply\n' % (pool / 'stop.flag', pool))
rc, out, err = resume(run)
assert rc == 0 and out == LINE + STOPPED and not err, (out, err)
assert job_supply(pool) == STOPPED

# ---------------------------------------------------------------- 3. no site file in reach
pool, run = mkpool('p3', STAMP)
rc, out, err = resume(run, **{siteconf.ENV: str(tmp / 'no-such-site.json')})
lines = out.splitlines()
assert rc == 0 and not err and lines[0] + '\n' == LINE and len(lines) == 2, (rc, out, err)
assert lines[1].startswith('whether a supply of the pool runs on this machine could not be told: ') and 'no-such-site.json' in lines[1], lines

# ---------------------------------------------------------------- 4. a file that is no stamp
pool, run = mkpool('p4', '{"backend": "local"}')
rc, out, err = resume(run)
lines = out.splitlines()
assert rc == 0 and not err and lines[0] + '\n' == LINE and len(lines) == 2 and 'is not the stamp of a run' in lines[1], (rc, out, err)

shutil.rmtree(tmp, ignore_errors=True)
print('port_PR1_gate: `gate.py RUN --resume` on a run without a stamp prints the line of before and asks only the keeper of the stamp (2 calls at '
      'stamp.json; no site file, no look at /proc, no process, no module of a backend); on a run made on the backend local it adds the two '
      'lines of local.unkept() when no supply runs or the pool is stopped, and nothing when a supply runs. Files the process opened on a run '
      'without a stamp: %s; with `slurm` and `both` written out: %s' % (', '.join(opened['none']), ', '.join(opened['written'])))
