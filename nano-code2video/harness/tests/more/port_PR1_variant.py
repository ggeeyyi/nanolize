# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""`drivers/variant.py RUN NAME ... --submit` on a cluster runs `sbatch` with the line of job(), as before; only a
site without a scheduler hands the same job to the adapter of its backend (drivers/variant.py, the branch after
`if opt['submit']`).

The variant itself is not made here: create(), describe() and left() of the driver are stand-ins that say "a variant
to be made, with frames to render". Everything after them is the driver's own: job() builds the line, and the
branch under test sends it. `sbatch` is a stand-in program that writes down its arguments and answers a job number.

1. A site that chose nothing (a cluster): `sbatch` is run once, with exactly the words of job() after its first;
   the driver prints `submitted job N`; pool/backend.py and pool/local.py are not loaded.
2. "backend": "slurm" written out: the same in every point.
3. The backend `local`: no `sbatch` program is run; the adapter gets one request, the line of job() with
   `--comment c2v::NAME` after its first word; the driver prints `started job N on this machine`. (The adapter is a
   stand-in here: tests/more/port_PR1_jobs.py starts real jobs through it.)
A tree without the site key `backend` runs part 1 and says so."""
import json
import os
import subprocess
import sys
import tempfile
import shutil
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
sys.path.insert(0, str(tree / 'tests' / 'more'))
import siteconf  # noqa: E402
import _site_made  # noqa: E402
import _port_PR1  # noqa: E402

tmp = Path(tempfile.mkdtemp(prefix='port_PR1_variant-')).resolve()
made_path, made = _site_made.write(tmp / 'made', siteconf.KINDS)
calls = tmp / 'sbatch-calls.jsonl'
stub = tmp / 'made' / 'bin' / 'sbatch'
stub.write_text('#!%s\nimport json, sys\nwith open(%r, "a") as f:\n    f.write(json.dumps(sys.argv[1:]) + "\\n")\nprint(4242)\n' % (sys.executable, str(calls)))
stub.chmod(0o755)
(tmp / 'case.py').write_text('''import contextlib, io, json, os, subprocess, sys
from unittest.mock import patch
tree, run, out = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, tree)
import c2vtree
import variant
import supply
v = variant.folder(run, 'v1')
# a kind of node that job() takes: with a GPU, not a farm-only one, long enough for a first task
kind = next(k for k, (res, most, gpus, env) in sorted(supply.KINDS.items()) if gpus and not env.get('PILOT_FARM_ONLY') and most >= variant.START_MIN + 1)
state = dict(state='to be made', to_render=3, tasks={}, longest_task_min=0.0)
asked = []


def request(cmd, timeout=60):
    asked.append(list(cmd))
    return subprocess.CompletedProcess(cmd, 0, '77\\n', '')


argv = [run, 'v1', '--view', variant.VIEWS[0], '--kind', kind, '--submit']
said = io.StringIO()
with patch.object(variant, 'create', lambda run, name, ask: (v, {}, 'made by the test')), patch.object(variant, 'describe', lambda plan, ask: 'described'), \\
        patch.object(variant, 'left', lambda v: state), contextlib.redirect_stdout(said):
    if os.environ.get('CASE_ADAPTER'):                  # the adapter of the site's backend, a stand-in: it writes the request down
        import backend
        with patch.object(backend, 'request', request):
            rc = variant.operator(argv)
    else:
        rc = variant.operator(argv)
with open(out, 'w') as f:
    json.dump(dict(rc=rc, said=said.getvalue().splitlines(), job=variant.job(v, kind, None, gpu=True, longest=0.0), asked=asked,
                   loaded=sorted(m for m in ('backend', 'local') if m in sys.modules)), f)
''')
env = {k: v for k, v in os.environ.items() if not k.startswith(('PILOT_', 'SUPPLY_', 'SLURM_', 'SITE_', 'C2V_'))}
env.update(PATH='%s:%s' % (tmp / 'made' / 'bin', env.get('PATH', '/usr/bin:/bin')), PYTHONDONTWRITEBYTECODE='1', USER=env.get('USER') or 'person')


def case(name, site, adapter=False):
    """One call of the driver in a process of its own, with this site file in force: (what it gave back, the sbatch calls)."""
    (tmp / (name + '.json')).write_text(json.dumps(site))
    if calls.exists():
        calls.unlink()
    run = tmp / name / 'run'
    run.mkdir(parents=True)
    e = dict(env, **{siteconf.ENV: str(tmp / (name + '.json'))})
    if adapter:
        e['CASE_ADAPTER'] = '1'
    p = subprocess.run([sys.executable, '-B', str(tmp / 'case.py'), str(tree), str(run), str(tmp / (name + '.out'))], env=e, capture_output=True, text=True, timeout=300)
    assert p.returncode == 0, (name, p.stdout[-2000:], p.stderr[-3000:])
    got = json.loads((tmp / (name + '.out')).read_text())
    return got, [json.loads(x) for x in calls.read_text().splitlines()] if calls.exists() else []


def cluster(name, site):
    got, ran = case(name, site)
    assert got['rc'] == 0 and got['said'][-1] == 'submitted job 4242', got
    assert got['job'][0] == 'sbatch' and ran == [got['job'][1:]], ('sbatch was not run once with the line of job()', ran, got['job'])
    assert '--comment' not in ran[0] and got['asked'] == [] and got['loaded'] == [], got
    return got


# ---------------------------------------------------------------- 1. nothing chosen
one = cluster('chose-nothing', made)
if not hasattr(siteconf, 'BACKENDS'):
    shutil.rmtree(tmp, ignore_errors=True)
    print('port_PR1_variant: on a cluster `variant.py --submit` runs sbatch once with the line of job() and prints `submitted job N` '
          '(this tree has no site key `backend`: parts 2 and 3 not made)')
    sys.exit(0)

# ---------------------------------------------------------------- 2. the default written out
two = cluster('slurm-written', dict(made, backend='slurm'))
same = [w.replace('slurm-written', 'chose-nothing') for w in two['job']]                # (the run folders have the names of the cases)
assert same == one['job'] and two['said'][-1] == one['said'][-1], (one, two)

# ---------------------------------------------------------------- 3. the backend `local`
site = dict(made, backend='local', local=_port_PR1.group(siteconf, tmp / 'state'))
del site['slurm']
got, ran = case('local', site, adapter=True)
assert got['rc'] == 0 and got['said'][-1] == 'started job 77 on this machine', got
assert ran == [] and got['asked'] == [got['job'][:1] + ['--comment', 'c2v::v1'] + got['job'][1:]], (ran, got)
assert not (tmp / 'state').exists()
shutil.rmtree(tmp, ignore_errors=True)
print('port_PR1_variant: on a cluster (nothing chosen, and "backend": "slurm" written out) `variant.py --submit` runs sbatch once with the '
      'line of job(), prints `submitted job N` and loads no adapter; on the backend local no sbatch is run and the adapter gets that line '
      'with `--comment c2v::NAME`')
