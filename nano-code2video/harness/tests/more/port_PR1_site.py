# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The site file of a machine without a scheduler (siteconf.py, docs/SITE.md): `backend`: "local".

1. With the key left out, and with "slurm" written out, a site file is read as it always was: the same values, the
   same lines of `siteconf.py sh`, no stamp; every key of the group `slurm` is demanded; a key of the group `local`
   is refused as an unknown key.
2. With "local" the group `slurm` may be left out, and is not read when it is there (also when it still holds the
   placeholders of the template). `local.state` is demanded. The site then answers: no account, no partitions, the
   request clock and the job logs below `local.state`, every kind of node with an empty request and no end.
3. What the shell programs get: SITE_BACKEND is there only for a site that chose, the job logs are those of
   `local.state`; tools/job.sh shows a job of this machine where a cluster's site shows an sbatch line; the
   launchers of the examples get their values without a partition. The local site of this part is one that every
   program of the tree takes: `local.state`, and in a tree with the part that knows the cards of a local machine
   also a card (tests/more/_port_PR1.py). There `siteconf.py check` refuses a local site that names none; the
   reader of part 2 demands `local.state` alone, in every tree.

Nothing is started here."""
import json
import os
import shlex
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

tmp = Path(tempfile.mkdtemp(prefix='port_PR1_site-')).resolve()
made_path, made = _site_made.write(tmp / 'made', siteconf.KINDS)
M = tmp / 'made'
ENV = dict(os.environ, PATH='%s:%s' % (M / 'bin', os.environ.get('PATH', '/usr/bin:/bin')))


def site_file(name, **change):
    """The made-up site with these top-level groups changed (a value None: the group is left out)."""
    s = json.loads(json.dumps(made))
    for k, v in change.items():
        if v is None:
            s.pop(k, None)
        else:
            s[k] = v
    p = tmp / (name + '.json')
    p.write_text(json.dumps(s, indent=1))
    return p


def read(p):
    """(the Site, None) or (None, the refusal)."""
    siteconf._site.clear()
    os.environ[siteconf.ENV] = str(p)
    try:
        return siteconf.site(), None
    except SystemExit as e:
        return None, str(e)


def sh(p, *cmd, ok=True, cwd=None):
    q = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, env=dict(ENV, **{siteconf.ENV: str(p)}), cwd=str(cwd or tmp), timeout=120)
    assert (q.returncode == 0) == ok, '%s: rc %d\n%s' % (' '.join(str(c) for c in cmd)[:200], q.returncode, (q.stdout + q.stderr)[-1500:])
    return q.stdout


# ---------------------------------------------------------------- 1. absent and "slurm": as it always was
plain, why = read(made_path)
assert plain and plain.backend == 'slurm' and siteconf.stamp() == {}, why
want = dict(account=plain.account, cpu=plain.cpu_partitions, clock=plain.clock, logs=plain.job_logs, kinds=plain.kinds)
assert want['account'] == 'made-account' and want['clock'] == str(M / 'made-clock' / 'last_request') and len(want['kinds']) == 17, want
lines = sh(made_path, sys.executable, '-B', tree / 'siteconf.py', 'sh')
assert 'SITE_BACKEND' not in lines and 'SITE_MODELS' not in lines, lines
said, why = read(site_file('said', backend='slurm'))
assert said and siteconf.stamp() == {} and dict(account=said.account, cpu=said.cpu_partitions, clock=said.clock, logs=said.job_logs, kinds=said.kinds) == want, why
assert sh(tmp / 'said.json', sys.executable, '-B', tree / 'siteconf.py', 'sh').replace(str(tmp / 'said.json'), str(made_path)).replace(said.digest, plain.digest) == lines, \
    'a site that says "slurm" gives the shell programs other lines than one that says nothing'
for name, change in (('no-slurm', dict(slurm=None)), ('no-slurm-said', dict(slurm=None, backend='slurm'))):
    s, why = read(site_file(name, **change))
    assert s is None and all('`slurm.%s` is missing' % k in why for k in ('account', 'cpu_partitions', 'clock', 'job_logs', 'kinds')), why
for name, change in (('stray', dict(local=dict(state=str(tmp / 'st')))), ('stray-said', dict(backend='slurm', local=dict(state=str(tmp / 'st'))))):
    s, why = read(site_file(name, **change))
    assert s is None and '`local.state` is no site key' in why, why
s, why = read(site_file('other', backend='kubernetes'))
assert s is None and '`backend` must be one of' in why, why

# ---------------------------------------------------------------- 2. "local"
state = tmp / 'state'
for name, change in (('local-bare', dict(backend='local', slurm=None, local=dict(state=str(state)))),
                     ('local-kept', dict(backend='local', local=dict(state=str(state) + '/'))),
                     ('local-template', dict(backend='local', local=dict(state=str(state)),
                                             slurm=dict(account='<account>', cpu_partitions='<partitions>', clock='<file>', job_logs='<folder>', kinds={})))):
    s, why = read(site_file(name, **change))
    assert s and s.backend == 'local', (name, why)
    assert (s.account, s.cpu_partitions) == ('', ''), (name, s.account, s.cpu_partitions)
    assert s.clock == str(state / '.last_request') and s.job_logs == str(state / 'job-logs'), (name, s.clock, s.job_logs)
    assert set(s.kinds) == set(siteconf.KINDS) and all(v == ('', siteconf.LOCAL_MINUTES) for v in s.kinds.values()), (name, s.kinds)
    assert siteconf.stamp() == dict(backend='local', models='both'), siteconf.stamp()
    assert (s.blender, s.codex_login, s.claude_login, s.home) == (plain.blender, plain.codex_login, plain.claude_login, plain.home), name
assert siteconf.LOCAL_MINUTES >= 10 * 365 * 24 * 60, 'a worker of this machine has no end'
for name, loc, word in (('local-none', None, '`local.state` is missing'), ('local-empty', dict(state=''), '`local.state` is empty'),
                        ('local-number', dict(state=3), '`local.state` must be a string'), ('local-rel', dict(state='state'), 'by its full path'),
                        ('local-holder', dict(state='<folder>'), 'placeholder'), ('local-more', dict(state=str(state), queue='x'), '`local.queue` is no site key')):
    s, why = read(site_file(name, backend='local', slurm=None, local=loc))
    assert s is None and word in why, (name, why)
# another part's key of the group (it adds it to siteconf.LOCAL): checked when it is there, not demanded by this reader
siteconf.LOCAL['local.made'] = (int, False)
s, why = read(site_file('local-other-absent', backend='local', slurm=None, local=dict(state=str(state))))
assert s and 'local.made' not in s.flat, why
s, why = read(site_file('local-other', backend='local', slurm=None, local=dict(state=str(state), made=4)))
assert s and s.flat['local.made'] == 4, why
for name, v, word in (('local-other-string', 'four', '`local.made` must be a whole number'), ('local-other-bool', True, '`local.made` must be a whole number')):
    s, why = read(site_file(name, backend='local', slurm=None, local=dict(state=str(state), made=v)))
    assert s is None and word in why, (name, why)
del siteconf.LOCAL['local.made']
assert siteconf.LOCAL_NEEDED == ('local.state',)
s, why = read(site_file('local-home', backend='local', slurm=None, local=dict(state='~/c2v-made-state')))
assert s and s.clock == os.path.expanduser('~/c2v-made-state/.last_request'), why      # ~ is read when it is used, as in the other paths

# ---------------------------------------------------------------- 3. the shell programs
# (not the file of part 2 with `local.state` alone: what `siteconf.py check` asks of a local site beyond the reader is
# another part's to say, and in a tree with that part it wants a card named. _port_PR1.group() gives the group
# `local` as this tree asks for it; in a tree without that part it is `local.state` alone, as before.)
loc = site_file('local-asked', backend='local', slurm=None, local=_port_PR1.group(siteconf, state))
lines = sh(loc, sys.executable, '-B', tree / 'siteconf.py', 'sh')
got = dict(l.split('=', 1) for l in lines.splitlines() if '=' in l)
assert got['SITE_BACKEND'] == 'local' and got['SITE_ACCOUNT'] == "''" and got['SITE_CPU_PARTITIONS'] == "''", lines
assert got['SITE_JOB_LOGS'] == str(state / 'job-logs') and got['SITE_CLOCK'] == str(state / '.last_request'), lines
assert 'ok (' in sh(loc, sys.executable, '-B', tree / 'siteconf.py', 'check')
# tools/job.sh: an sbatch line on a cluster, a job of this machine without one; nothing is started by --print
script = tree / 'tests' / 'ck.sh'
shown = shlex.split(sh(made_path, 'bash', tree / 'tools' / 'job.sh', '--print', script, 'X', 'ck'))       # (it prints with %q)
assert shown[:5] == ['sbatch', '-A', 'made-account', '-p', 'madeq-a,madeq-b'], shown
shown = shlex.split(sh(loc, 'bash', tree / 'tools' / 'job.sh', '--print', '-t', '7', script, 'X', 'ck'))
assert shown[0] == 'python3' and shown[1].endswith('/pool/supply.py') and shown[2:5] == [str(state / 'job-logs'), 'job', 'submit'], shown
assert 'sbatch' not in shown and '-A' not in shown and '-p' not in shown, shown
assert shown[5:] == ['-o', str(state / 'job-logs' / 'ck-%j.out'), '-t', '7', str(script), 'X', 'ck'], shown
assert not state.exists(), '--print made %s' % state
# examples/site.sh: the values without a partition (a cluster's site gives the partitions of its kind gpu4)
probe = 'set -eu; . "$1/examples/site.sh" "$1"; echo "B=${SITE_BACKEND:-none} G=${SITE_GPU_PARTITIONS:-none} A=${SITE_ACCOUNT:-none} PY=$SITE_PY F=$C2V_SITE"'
out = sh(loc, 'bash', '-c', probe, 'x', tree).strip()
assert out == 'B=local G=none A=none PY=%s F=%s' % (plain.blender_py, loc), out
out = sh(made_path, 'bash', '-c', probe, 'x', tree).strip()
assert out == 'B=none G=madeq-gpu4,madeq-any A=made-account PY=%s F=%s' % (plain.blender_py, made_path), out
print('port_PR1_site: absent and "slurm" read as before (17 kinds, no stamp, the same shell lines); "local" needs local.state and reads no slurm key; '
      'job.sh and the example launchers name no scheduler there')
