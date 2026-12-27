# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The supply on a machine without a scheduler, and the proof that a cluster's supply does not know of it.

A. The site key `backend` left out (a cluster, as always). In a fresh process:
   - supply.slurm() runs the scheduler's command itself, with the words it was given, through the shared clock: a
     stand-in named squeue is run, the modules backend and local are never loaded;
   - `supply.py POOL job ...` is no command, as before; `auto` takes every option;
   - hold.shift() reads no break: files named like one count for nothing.
B. `backend`: "local". In a fresh process:
   - the request of Pool.add and of Pool.probe reaches the adapter with the words a cluster gets (17 kinds, the
     probe), and local.spec_of() reads each: head.sh with the pool and the minutes, the environment of the kind,
     the worker's mark, the record in POOL/local; the probe as a command line, no worker;
   - `auto` orders exactly one worker: its options are those of one machine, and an option that shapes a
     cluster's supply is refused by name;
   - a dry run stays a dry run (SUPPLY_DRY: the stand-in cluster answers, nothing is started).

Nothing is started: the adapter's request is replaced where a job would begin."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
sys.path.insert(0, str(tree / 'tests' / 'more'))
import siteconf  # noqa: E402
import _site_made  # noqa: E402
import _port_PR1  # noqa: E402

tmp = Path(tempfile.mkdtemp(prefix='port_PR1_supply-')).resolve()
made_path, made = _site_made.write(tmp / 'made', siteconf.KINDS)
site = dict(made, backend='local', local=_port_PR1.group(siteconf, tmp / 'state'))
del site['slurm']
(tmp / 'local.json').write_text(json.dumps(site))
called = tmp / 'calls.log'
for name in ('sbatch', 'squeue', 'scancel'):
    f = tmp / 'made' / 'bin' / name
    f.write_text('#!/bin/sh\necho "%s $*" >> %s\necho "77|RUNNING|c2v-cpu|made"\n' % (name, called))
    f.chmod(0o755)
ENV = {k: v for k, v in os.environ.items() if not k.startswith(('PILOT_', 'SUPPLY_'))}
ENV['PATH'] = '%s:%s' % (tmp / 'made' / 'bin', ENV.get('PATH', '/usr/bin:/bin'))
ENV['USER'] = ENV.get('USER') or 'person'


def py(code, site_file, ok=True, **env):
    p = subprocess.run([sys.executable, '-B', '-c', 'import sys\nsys.path.insert(0, %r)\nimport c2vtree\n' % str(tree) + code], capture_output=True, text=True,
                       env=dict(ENV, **{siteconf.ENV: str(site_file)}, **env), cwd=str(tmp), timeout=300)
    assert (p.returncode == 0) == ok, 'rc %d\n%s' % (p.returncode, (p.stdout + p.stderr)[-2500:])
    return p.stdout + p.stderr


def cmd(args, site_file, ok=True, **env):
    p = subprocess.run([sys.executable, '-B'] + [str(a) for a in args], capture_output=True, text=True, env=dict(ENV, **{siteconf.ENV: str(site_file)}, **env),
                       cwd=str(tmp), timeout=300)
    assert (p.returncode == 0) == ok, 'rc %d\n%s' % (p.returncode, (p.stdout + p.stderr)[-2500:])
    return p.stdout + p.stderr


pool = tmp / 'pool'
(pool / 'holds').mkdir(parents=True)
(pool / 'log').mkdir()
(pool / 'hold.break').write_text(json.dumps(dict(start=1000.0, why='made', by='made')))
(pool / 'holds' / 'break-2000-2600.json').write_text('{}')

# ---------------------------------------------------------------- A. a cluster
out = py('''
import os, time
import supply, hold
p = supply.slurm(['squeue', '-h', '-u', os.environ['USER'], '-o', '%%i|%%T|%%j|%%k'])
assert p.returncode == 0 and p.stdout.strip() == '77|RUNNING|c2v-cpu|made', (p.returncode, p.stdout, p.stderr)
assert 'backend' not in sys.modules and 'local' not in sys.modules, 'a cluster\\'s supply loaded the adapters'
assert hold.breaks(%r, time.time()) == [] and hold.shift(%r, 'codex', 0.0) == 0.0 and hold.shift(%r, None, 0.0) == 0.0, 'a break counted on a cluster'
assert 'backend' not in sys.modules and 'local' not in sys.modules
a = supply.options(['--max-sess', '3', '--sess-kind', 'gpu4L:1', '--no-cpu'])
assert a['max_sess'] == 3 and a['chain'][0] == ('gpu4L', 1) and a['cpu'] is False, a
print('A ok')
''' % (str(pool), str(pool), str(pool)), made_path)
assert 'A ok' in out, out
assert called.read_text() == 'squeue -h -u %s -o %%i|%%T|%%j|%%k\n' % ENV['USER'], called.read_text()
called.unlink()
before = sorted(str(p) for p in pool.rglob('*'))
out = cmd([tree / 'pool' / 'supply.py', pool, 'job', 'list'], made_path, ok=False)
assert 'supply.py POOL add KIND' in out, out            # (the usage text: `job` is no command on a cluster)
assert sorted(str(p) for p in pool.rglob('*')) == before + [str(pool / 'supply.log')] or sorted(str(p) for p in pool.rglob('*')) == before, \
    sorted(str(p) for p in pool.rglob('*'))
assert not called.exists()

# ---------------------------------------------------------------- B. this machine
out = py('''
import json, os
import supply, backend, local, siteconf
assert supply.SITE.backend == 'local' and supply.ACCOUNT == '' and supply.CPU_QUEUES == ''
seen = []
backend.ADAPTERS['local'] = lambda cmd, timeout=60: (seen.append(list(cmd)), local.res(0, '%%d\\n' %% (5000 + len(seen))))[1]
supply.nap = lambda s: None
pool = supply.Pool(%r)
head = str(c2vtree.find('head.sh', supply.V2))
for kind in siteconf.KINDS:
    jid = pool.add(kind, why='test')
    assert jid == str(5000 + len(seen)), (kind, jid)
    c = seen[-1]
    gpus, env = supply.KINDS[kind][2:]
    minutes = supply.KINDS[kind][1]
    assert c[:4] == ['sbatch', '--parsable', '-A', ''] and c[-3:] == [head, str(pool.dir), str(minutes)], c
    assert c[c.index('-J') + 1] == 'c2v-' + kind and c[c.index('--comment') + 1] == pool.tag and c[c.index('-t') + 1] == str(minutes), c
    s = local.spec_of(c)
    assert s['script'] == head and s['args'] == [str(pool.dir), str(minutes)] and s['wrap'] is None, s
    assert s['name'] == 'c2v-' + kind and s['mark'] == pool.tag and s['worker'] and s['pool'] == str(pool.dir), s
    assert s['folder'] == str(pool.dir / 'local') and s['log'] == str(pool.dir / 'log' / 'node-%%j.log') and s['inherit'], s
    assert s['env'] == dict(env, PILOT_HOME=str(supply.V2)) and s['limit'] == minutes * 60 and s['unset'] == [], s
    assert s['state'] == %r and s['supply'] == str(c2vtree.find('supply.py', supply.V2)), s
assert [j['kind'] for j in pool.jobs] == list(siteconf.KINDS) and all(j['minutes'] == siteconf.LOCAL_MINUTES for j in pool.jobs)
pool.probe('codex')
c = seen[-1]
assert c[:6] == ['sbatch', '--parsable', '-A', '', '-p', ''] and c[c.index('-J') + 1] == 'c2v-probe' and c[c.index('--comment') + 1] == 'probe:' + pool.dir.name, c
s = local.spec_of(c)
assert s['wrap'] == c[c.index('--wrap') + 1] and s['wrap'].endswith(' %%s probe codex' %% pool.dir) and s['script'] is None and not s['worker'], s
assert s['pool'] is None and s['folder'] == str(pool.dir / 'local') and s['limit'] == 480 and s['log'] == str(pool.dir / 'log' / 'probe-%%j.log'), s
# a test pool: its worker runs stand-in sessions and takes no start slot of the real pools
(pool.dir / 'fake').write_text('')
os.environ['PILOT_STARTS'] = '/made/starts'
s = local.spec_of(seen[0])
assert s['env'].get('PILOT_FAKE') == '1' and s['unset'] == ['PILOT_STARTS'], s
(pool.dir / 'fake').unlink()
# what `auto` goes by on one machine
a = backend.options(supply.options([]), [], supply.KINDS)
first = next(k for k in siteconf.KINDS if supply.KINDS[k][2] and not k.startswith('farm'))
assert a['chain'] == [(first, 1)] and a['max_sess'] == 1 and a['max_pending_sess'] == 1 and a['max_farm'] == 0 and a['farm_gpus'] == 0, a
assert a['cpu'] is False and a['max_gpus'] == 0 and a['check'] <= 0.5 and a['notify'] is True, a
a = backend.options(supply.options(['--no-notify', '--poll', '5', '--probe', '3']), ['--no-notify', '--poll', '5', '--probe', '3'], supply.KINDS)
assert a['notify'] is False and a['poll'] == 5.0 and a['probe'] == 3.0 and a['max_sess'] == 1, a
for odd in (['--max-sess', '3'], ['--sess-kind', 'gpu4L:1'], ['--no-cpu'], ['--max-farm', '2'], ['--farm-gpus', '8'], ['--max-gpus', '4']):
    try:
        backend.options(supply.options(odd), odd, supply.KINDS)
    except SystemExit as e:
        assert odd[0] in str(e) and 'one worker' in str(e), e
    else:
        raise AssertionError('%%s was taken on a machine without a scheduler' %% odd[0])
print('B ok', len(seen))
''' % (str(pool), str(tmp / 'state')), tmp / 'local.json')
assert 'B ok 18' in out, out
out = cmd([tree / 'pool' / 'supply.py', pool, 'auto', '--max-sess', '3'], tmp / 'local.json', ok=False)
assert '--max-sess' in out and 'one worker' in out, out
# a dry run stays a dry run on every backend
out = py('''
import supply
assert supply.SIM is not None
pool = supply.Pool(%r)
jid = pool.add('gpu8', why='dry')
assert jid == '900001' and supply.SIM.jobs[jid]['state'] == 'PENDING', (jid, supply.SIM.jobs)
assert 'backend' not in sys.modules and 'local' not in sys.modules
print('dry ok')
''' % str(pool), tmp / 'local.json', SUPPLY_DRY='1')
assert 'dry ok' in out, out
assert not called.exists() and not (tmp / 'state').exists() and not (pool / 'local').exists(), 'something was started, or a scheduler was asked'
print('port_PR1_supply: a cluster\'s supply runs its own commands and loads no adapter; on `local` 17 kinds and the probe reach the adapter with the '
      'words a cluster gets; `auto` keeps one worker; a dry run stays dry')
