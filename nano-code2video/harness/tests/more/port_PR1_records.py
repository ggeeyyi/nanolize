# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Two records that the backend `local` touches, and what they say for a cluster: the first line of a node's log
and the record of a pool's install.

1. node/head.sh, the line `node: job N on HOST, ...`. The line of the script is the reference's line, byte for
   byte, and what a node prints first is the text of before: the job number of Slurm when SLURM_JOB_ID is set, `?`
   without it, and not one line more. Only a worker of a machine without a scheduler (C2V_LOCAL_JOB set and no
   SLURM_JOB_ID) prints one more line after it, with the number of its local job.
2. POOL/install.json, written by `tools/launch.sh POOL init`. A site that chose nothing (no `backend`, no
   `models.mode`), or wrote the two defaults out, gets the record of before: the same seven fields and no other.
   A site that chose gets two more, `backend` and `models` (siteconf.stamp()): the record then says which backend
   and which model tools the pool was made for. (`init` runs `siteconf.py check` on the site file in force. The
   local site of this part is therefore one that the whole tree takes: `local.state`, and in a tree with the part
   that knows the cards of a local machine also a card, tests/more/_port_PR1.py.)"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
tmp = tempfile.TemporaryDirectory()
root = Path(tmp.name).resolve()
(root / 'bin').mkdir()
os.symlink(sys.executable, root / 'bin' / 'python3')            # the tools call python3
env = {k: v for k, v in os.environ.items() if not k.startswith(('PILOT_', 'SUPPLY_', 'SLURM_', 'SITE_', 'C2V_'))}
env.update(PATH='%s:%s' % (root / 'bin', env.get('PATH', '/usr/bin:/bin')), PYTHONDONTWRITEBYTECODE='1',
           GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_SYSTEM='/dev/null')
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
sys.path.insert(0, str(tree / 'tests' / 'more'))
import siteconf  # noqa: E402
import _site_made  # noqa: E402
import _port_PR1  # noqa: E402
import _local_lock  # noqa: E402
LOCK = _local_lock.take('port_PR1_records')            # one test of the backend `local` at a time on a machine (tests/more/_local_lock.py)


def run(*cmd, ok=True, more=None):
    p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, env=dict(env, **(more or {})), timeout=300)
    assert (p.returncode == 0) == ok, '%s\nrc %s\n%s\n%s' % (' '.join(map(str, cmd)), p.returncode, p.stdout[-3000:], p.stderr[-3000:])
    return p.stdout + p.stderr


# ---------------------------------------------------------------- 1. the first line of a node
BEFORE = ('echo "node: job ${SLURM_JOB_ID:-?} on $(hostname), $(nvidia-smi -L 2>/dev/null | wc -l) GPUs, $(nproc) CPUs, '
          'start $(date \'+%F %T\'), install $P"')
head = (tree / 'node' / 'head.sh').read_text()
lines = [x for x in head.splitlines() if x.startswith('echo "node: job ')]
assert lines == [BEFORE], 'the line is not the line of before:\n%s' % '\n'.join(lines)
local = 'C2V_LOCAL_JOB' in head                                 # (a tree of before does not know the variable: part 1 passes there too)

site_file, made = _site_made.write(root / 'site', siteconf.KINDS)
node_py = root / 'site' / 'made-blender' / siteconf.BLENDER_PY
node_py.parent.mkdir(parents=True)
node_py.write_text('#!/bin/bash\nexec %s "$@"\n' % sys.executable)
node_py.chmod(0o755)
stub = root / 'stub'                                            # an install whose agent only says who it is
(stub / 'node').mkdir(parents=True)
(stub / 'node' / 'agent.py').write_text('import sys\nprint("stub agent", *sys.argv[1:])\n')
shutil.copyfile(tree / 'siteconf.py', stub / 'siteconf.py')
shutil.copyfile(tree / 'c2vtree.py', stub / 'c2vtree.py')
shutil.copyfile(tree / 'node' / 'head.sh', stub / 'node' / 'head.sh')
host = subprocess.run(['hostname'], capture_output=True, text=True).stdout.strip()


def first(**ids):
    said = run('bash', stub / 'node' / 'head.sh', root / 'nodepool', '10', more=dict({siteconf.ENV: str(site_file)}, **ids))
    out = said.splitlines()
    assert out[-1] == 'stub agent %s 10' % (root / 'nodepool'), said
    m = re.fullmatch(r'node: job (\S+) on %s, \d+ GPUs, \d+ CPUs, start \d{4}-\d\d-\d\d \d\d:\d\d:\d\d, install %s' % (re.escape(host), re.escape(str(stub))), out[0])
    assert m, 'the first line of a node is not the text of before:\n%s' % said
    return m.group(1), out[1:-1]                                # (the job number it names, what the script says between that line and the agent)


assert first(SLURM_JOB_ID='4242') == ('4242', [])
assert first(SLURM_JOB_ID='4242', C2V_LOCAL_JOB='77') == ('4242', []), 'a job of a cluster says the job number of Slurm and not one line more'
assert first() == ('?', [])
done = ['a node on a cluster prints the lines of before, and the line of the script is the line of before']
if local:
    assert first(C2V_LOCAL_JOB='77') == ('?', ['node: local job 77 (a machine without a scheduler: pool/local.py)'])
    done.append('a worker of the backend local adds one line with the number of its local job')

# ---------------------------------------------------------------- 2. the record of a pool's install
FIELDS = {'commit', 'mode', 'source', 'install', 'programs', 'site', 'at'}
src = root / 'c2v' / 'exp' / 'inst'                             # the install: a git checkout (as tests/more/launch_start.py makes it)
shutil.copytree(tree, src, ignore=shutil.ignore_patterns('tests', '__pycache__', '.git'))
os.chmod(src / 'tools' / 'launch.sh', 0o755)
base = dict(made, home=str(root / 'account-home'))
(root / 'account-home').mkdir()
(src / 'site.json').write_text(json.dumps(base, indent=1))
run('git', 'init', '-q', src)
for words in (('add', '-A'), ('commit', '-q', '-m', 'the install')):
    run('git', '-C', src, '-c', 'user.name=test', '-c', 'user.email=test@example.invalid', '-c', 'core.fileMode=true', *words)
launch = src / 'tools' / 'launch.sh'


def record(name, site):
    """`launch.sh POOL init` of a new pool with this site file in force: what it said and POOL/install.json."""
    f = root / ('site-%s.json' % name)
    f.write_text(json.dumps(site, indent=1))
    pool = root / 'pools' / name
    said = run(launch, pool, 'init', '--at', root / ('copy-' + name), more={siteconf.ENV: str(f)})
    return said, json.loads((pool / 'install.json').read_text())


said_plain, rec = record('plain', base)
assert set(rec) == FIELDS, 'a pool of a site that chose nothing has another record than before: %s' % sorted(rec)
assert len(said_plain.strip().splitlines()) == 1 and said_plain.startswith('install of plain: frozen copy of '), said_plain
done.append('the install record of a site that chose nothing has the seven fields of before')
if hasattr(siteconf, 'stamp'):
    both = dict(base, backend='slurm', models=dict(base['models'], mode='both'))
    said, rec = record('said', both)
    assert set(rec) == FIELDS and len(said.strip().splitlines()) == 1, (sorted(rec), said)
    said, rec = record('codex', dict(base, models=dict(base['models'], mode='codex')))
    assert set(rec) == FIELDS | {'backend', 'models'} and (rec['backend'], rec['models']) == ('slurm', 'codex'), rec
    assert len(said.strip().splitlines()) == 1, said
    here = dict(base, backend='local', local=_port_PR1.group(siteconf, root / 'state'))
    del here['slurm']
    said, rec = record('local', here)
    assert set(rec) == FIELDS | {'backend', 'models'} and (rec['backend'], rec['models']) == ('local', 'both'), rec
    assert rec['mode'] == 'frozen' and rec['site'] and len(said.strip().splitlines()) == 1, (rec, said)
    assert not (root / 'state').exists(), '`init` made the folder of the local jobs'
    done.append('the two defaults written out give that record too; a site that chose says `backend` and `models` in it')
else:
    done.append('(this tree has no stamp of the two choices: the rest of part 2 not made)')
print('port_PR1_records: ' + '; '.join(done))
