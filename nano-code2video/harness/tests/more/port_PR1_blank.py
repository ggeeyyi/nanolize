# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""`tools/launch.sh POOL stop` on the backend `local` makes the login copies of the pool's sessions empty only when
nothing of the pool's jobs is left on this machine (tools/launch.sh, pool/local.py `job stop`), with real processes
and no model.

node/hold.py's verb `blank` takes the login away from the homes of the pool's sessions. It is safe only when no
session runs any more: a session that still ends may need its own login. So `stop` first waits for the end of the
pool's local jobs and of everything they started, and calls the verb after that; when a job has not ended within
the limit it does not call the verb and says which command to run later.

The verb is another part's. Here it is a stand-in: `python3 INSTALL/node/hold.py POOL blank all` writes down the
moment it was called and which processes of the pool's job were alive at that moment, and does nothing else. So the
test says the same in a tree with the verb and in one without.

1. A worker that is slow to end: its agent takes 3 s after SIGTERM, and a session of its own does not listen to
   SIGTERM at all (the supervisor ends it 10 s later). `stop` prints the launcher's lines, waits, says `all ended`
   and calls the verb once: after the end in the job's record, with no process of the job alive.
2. A worker that does not end (its supervisor is held with SIGSTOP, so nothing ends the job): `stop` waits its
   limit (local.KILL_WAIT + 75 s), says which job is still there, does NOT call the verb, and prints the command to
   run later. When the job has ended after all, that command finds nothing of it alive.
3. An install without the verb: `stop` waits, starts nothing more and prints nothing more.
4. In a tree that has the verbs themselves (`blank` and `logins` of node/hold.py; another part's): the verb is not a
   stand-in. A run with one model tool has six login-named files in the places the verb names (the seed, the homes
   for sessions to come, the home of a session a node holds, the home of another session). They are MADE UP here,
   they are no login, and nobody can read them (mode 0200): what is told about them is told by their size. The
   worker's session, which does not listen to SIGTERM, writes down the size of its own copy five times a second
   for as long as it lives. `stop`: the session never saw its copy empty; afterwards all six are two bytes, and
   `hold.py POOL logins` counts 6 files, 0 not blank (7 in a tree whose verbs also count the name `.auth.json.new`:
   one more made-up file with that name lies in the held session's home). In a tree without the verbs this part says NOT MADE.
5. No Slurm command is run; nothing is left."""
import json
import os
import re
import shutil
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
LOCK = _local_lock.take('port_PR1_blank')            # one test of the backend `local` at a time on a machine (tests/more/_local_lock.py)

tmp = Path(tempfile.mkdtemp(prefix='port_PR1_blank-')).resolve()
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

# the stand-in for the verb: `python3 .../node/hold.py POOL blank all` goes to spy.py, every other python3 is the real one
spied, pids = tmp / 'blank.log', tmp / 'pids'
(tmp / 'spy.py').write_text('''import json, sys, time
alive = []
for pid in open(%r).read().split():
    try:
        if open('/proc/%%s/stat' %% pid).read().rsplit(')', 1)[1].split()[0] != 'Z':
            alive.append(int(pid))
    except OSError:
        pass
with open(%r, 'a') as f:
    f.write(json.dumps(dict(t=time.time(), argv=sys.argv[1:], alive=alive)) + '\\n')
''' % (str(pids), str(spied)))
wrap = tmp / 'wrap'
wrap.mkdir()
# (the pool of part 4 is called `real`: its verb is the tree's own)
(wrap / 'python3').write_text('#!/bin/sh\ncase "$*" in\n  */real/install/node/hold.py\\ *) ;;\n  */node/hold.py\\ *\\ blank\\ all) exec "%s" "%s" "$@" ;;\nesac\n'
                              'exec "%s" "$@"\n' % (sys.executable, tmp / 'spy.py', sys.executable))
(wrap / 'python3').chmod(0o755)

for k in list(os.environ):
    if k.startswith(('PILOT_', 'SUPPLY_', 'SLURM_', 'SITE_', 'C2V_')):
        del os.environ[k]
os.environ.update({siteconf.ENV: str(tmp / 'local.json'), 'PATH': '%s:%s:%s' % (wrap, tmp / 'made' / 'bin', os.environ.get('PATH', '/usr/bin:/bin')),
                   'USER': os.environ.get('USER') or 'person', 'PYTHONDONTWRITEBYTECODE': '1',
                   'PILOT_TEST_GPUS': '1'})       # test pools on pretended cards: nothing is measured before a worker starts
import hold  # noqa: E402,F401
import supply  # noqa: E402
import local  # noqa: E402

assert supply.SITE.backend == 'local' and supply.SIM is None
launcher = tree / 'tools' / 'launch.sh'
KIND = sorted(supply.KINDS)[0]
TWO = ['pool stopped: no node is ordered, the pool\'s jobs are cancelled, what ran went back to the queue.',
       'to go on later: move %s/stop.flag aside and start the supply again; the runs continue where they were.']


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


def pool_of(name, verb):
    """A test pool put together by hand. Its install is this tree (links) with the pool's own site file; its
    node/hold.py is a copy that has the word `blank` (verb) or has it nowhere (no verb)."""
    pool = tmp / name
    inst = pool / 'install'
    (inst / 'node').mkdir(parents=True)
    for f in tree.iterdir():
        if f.name not in ('site.json', 'node'):
            os.symlink(f, inst / f.name)
    for f in (tree / 'node').iterdir():
        if f.name != 'hold.py':
            os.symlink(f, inst / 'node' / f.name)
    words = (tree / 'node' / 'hold.py').read_text()
    if verb and not re.search(r'\bblank\b', words):
        words += '\n# (tests/more/port_PR1_blank.py: this install has the verb blank)\n'
    if not verb:
        words = re.sub(r'\bblank\b', 'blnk', words)
    (inst / 'node' / 'hold.py').write_text(words)
    (inst / 'site.json').write_text(json.dumps(site, indent=1))
    (pool / 'log').mkdir()
    (pool / 'fake').write_text('')
    return pool


def rec(pool, jid):
    try:
        return json.loads((pool / 'local' / ('job-%s.json' % jid)).read_text())
    except (OSError, ValueError):
        return {}


def worker(pool, script):
    """A worker of the pool, started as the supply starts one and taken into the pool's ledger, so that
    `supply.py POOL cancel` (the launcher's `stop`) finds it."""
    P = supply.Pool(pool)
    p = supply.slurm(['sbatch', '--parsable', '-A', '', '-p', 'no-such-queue', '--gres=gpu:1', '-c', '4', '--mem=5G', '-t', '600', '-J', 'c2v-' + KIND, '--comment', P.tag,
                      '-o', str(pool / 'log' / 'node-%j.log'), '--export=ALL,PILOT_HOME=%s' % tree, str(script), str(pool), '600'])
    assert p.returncode == 0 and p.stdout.strip().isdigit(), (p.returncode, p.stdout, p.stderr)
    jid = p.stdout.strip()
    assert P.reconcile() and jid in [j['job'] for j in P.jobs], P.jobs
    until('the worker of job %s' % jid, lambda: 'node job=%s' % jid in text(pool / 'log' / ('node-%s.log' % jid)))
    return jid


def stop(pool):
    t = time.time()
    p = subprocess.run(['bash', str(launcher), str(pool), 'stop'], capture_output=True, text=True, timeout=400, cwd=str(tmp))
    return p.returncode, (p.stdout + p.stderr).splitlines(), t, time.time()


def calls():
    return [json.loads(x) for x in text(spied).splitlines()]


def gone(pool, jid):
    until('the end of job %s' % jid, lambda: rec(pool, jid).get('end'), 120)
    until('nothing of job %s to be left' % jid, lambda: not [pid for pid in local._procs() if local._mark(pid) == str(jid)]
          and not [j for j in local.jobs() if str(j['job']) == str(jid)], 60)


# a stand-in for node/head.sh and its agent: slow to end, with a session of its own that does not listen to SIGTERM
slow = tmp / 'slow.sh'
slow.write_text('''#!/bin/bash
setsid bash -c 'trap "" TERM; echo $$ > "$0/slow.pid"; exec sleep 600' "$1" &
echo "node job=$C2V_LOCAL_JOB"
exec bash -c 'trap "sleep 3; echo got TERM; exit 0" TERM; sleep 600 & wait'
''')
quick = tmp / 'quick.sh'
quick.write_text('#!/bin/bash\necho "node job=$C2V_LOCAL_JOB"\nexec bash -c \'trap "echo got TERM; exit 0" TERM; sleep 600 & wait\'\n')

# ---------------------------------------------------------------- 1. a worker that is slow to end
pool = pool_of('slow', True)
j1 = worker(pool, slow)
session = int(until('the session of its own', lambda: text(pool / 'slow.pid').strip()))
pids.write_text('%s %s %s' % (j1, rec(pool, j1)['supervisor'], session))
rc, lines, t0, t1 = stop(pool)
assert rc == 0, lines
i = lines.index(TWO[0])
assert lines[i + 1] == TWO[1] % pool and lines[i + 2] == 'local jobs of the pool: all ended', lines
assert not [x for x in lines if 'NOT made empty' in x], lines
r = rec(pool, j1)
assert r.get('how') == 'cancelled' and r.get('ended_too', 0) >= 1 and r['end'] - t0 >= 3, (r, t0)       # (the agent took its 3 s)
c = calls()
assert len(c) == 1 and c[0]['argv'] == [str(pool / 'install' / 'node' / 'hold.py'), str(pool), 'blank', 'all'], c
# the session that did not listen was ended 10 s after the agent's end (the `end` of the record): the verb came after that
assert c[0]['alive'] == [] and r['end'] + 10 <= c[0]['t'] <= t1, (c, r, t0, t1)
assert 'got TERM' in text(pool / 'log' / ('node-%s.log' % j1))
gone(pool, j1)

# ---------------------------------------------------------------- 2. a worker that does not end
pool2 = pool_of('held', True)
j2 = worker(pool2, quick)
sup = rec(pool2, j2)['supervisor']
pids.write_text('%s %s' % (j2, sup))
os.kill(sup, signal.SIGSTOP)                            # nothing ends the job now: its supervisor does not run
rc, lines, t0, t1 = stop(pool2)
os.kill(sup, signal.SIGCONT)
assert rc == 0, lines
i = lines.index(TWO[0])
assert lines[i + 2] == 'local jobs of the pool: still there: %s' % [int(j2)], lines
assert lines[-2] == 'a job of this pool has not ended yet: the copies of a login in the homes of its sessions are NOT made empty now.', lines
later = 'python3 %s/node/hold.py %s blank all' % (pool2 / 'install', pool2)
assert lines[-1] == 'when `python3 %s/pool/supply.py %s job list` shows no local job, run: %s' % (pool2 / 'install', pool2, later), lines
assert t1 - t0 >= local.KILL_WAIT + 75 and len(calls()) == 1, ('the verb was called while a job of the pool was there', t1 - t0, calls())
gone(pool2, j2)                                         # (its supervisor runs again and hears the cancel)
said = subprocess.run([sys.executable, '-B', str(pool2 / 'install' / 'pool' / 'supply.py'), str(pool2), 'job', 'list'], capture_output=True, text=True, timeout=60).stdout
assert 'no local job of %s is alive' % pool2 in said, said
p = subprocess.run(later.split(), capture_output=True, text=True, timeout=60)        # the command the launcher named
c = calls()
assert p.returncode == 0 and len(c) == 2 and c[1]['alive'] == [] and c[1]['argv'][1:] == [str(pool2), 'blank', 'all'], (p.stdout, p.stderr, c)

# ---------------------------------------------------------------- 3. an install without the verb
pool3 = pool_of('plain', False)
j3 = worker(pool3, quick)
rc, lines, t0, t1 = stop(pool3)
assert rc == 0, lines
i = lines.index(TWO[0])
assert lines[i + 2] == 'local jobs of the pool: all ended' and len(calls()) == 2, (lines, calls())
assert not [x for x in lines if 'blank all' in x or 'hold.py' in x or 'NOT made empty' in x], lines
gone(pool3, j3)

# ---------------------------------------------------------------- 4. the verb itself, in a tree that has it
real = 'NOT MADE here (node/hold.py of this tree has no verb `blank` and no verb `logins`): the count of the login copies after `stop` with the verb itself'
mine = {j1, j2, j3}
if all(re.search(r"what == '%s'" % v, text(tree / 'node' / 'hold.py')) for v in ('blank', 'logins')):
    pool4 = pool_of('real', True)
    run = pool4 / 'r1'
    (pool4 / 'runs.txt').write_text('%s\n' % run)         # the whole path, as pool/mkrun.py writes it
    copies = [run / 'homes' / '.seed' / 'auth.json', run / 'homes' / '.seed' / '.credentials.json',     # the seed
              run / 'homes' / '.seed' / 'made' / 'a' / 'auth.json', run / 'homes' / 'g' / 'h0' / '.credentials.json',     # homes for sessions to come
              run / 's' / 'L1' / 'home' / 'auth.json',                                                   # the session a node holds
              run / 's' / 'L2' / 'home' / 'auth.json']                                                   # another session
    if "'.auth.json.new'" in text(tree / 'node' / 'hold.py'):
        copies.append(run / 's' / 'L1' / 'home' / '.auth.json.new')     # the name a copy has while a node puts it in place (a tree whose verbs count it)
    n = len(copies)
    for c in copies:
        c.parent.mkdir(parents=True, exist_ok=True)
        c.write_text('{"made up": "by tests/more/port_PR1_blank.py: this is no login"}')
        c.chmod(0o200)
    (run / 'stamp.json').write_text(json.dumps(dict(backend='local', models='codex')))             # a run with one model tool
    (run / 'q' / 'run').mkdir(parents=True)
    (run / 'q' / 'run' / 'g_L1.json@node-of-this-test').write_text('{}')
    try:
        copies[0].read_text()
        closed = False                                      # (a user that reads without the read bit: root)
    except PermissionError:
        closed = True

    def logins(pool):
        p = subprocess.run([sys.executable, '-B', str(pool / 'install' / 'node' / 'hold.py'), str(pool), 'logins'], capture_output=True, text=True, timeout=60)
        m = re.match(r'(\d+) login-named files in (\d+) runs?, (\d+) not blank \(told by size', (p.stdout.strip().splitlines() or [''])[-1])
        assert p.returncode == 0 and m, (p.returncode, p.stdout, p.stderr)
        return [int(x) for x in m.groups()]

    assert logins(pool4) == [n, 1, n], logins(pool4)
    seen = tmp / 'seen.sh'                                  # as `slow`, and its session looks at the size of its own copy
    seen.write_text('''#!/bin/bash
setsid bash -c 'trap "" TERM; echo $$ > "$0/slow.pid"; while :; do stat -c %s "$0/r1/s/L1/home/auth.json" >> "$0/sizes.log"; sleep 0.2; done' "$1" &
echo "node job=$C2V_LOCAL_JOB"
exec bash -c 'trap "sleep 3; echo got TERM; exit 0" TERM; sleep 600 & wait'
''')
    j4 = worker(pool4, seen)
    mine.add(j4)
    until('the session of its own', lambda: text(pool4 / 'slow.pid').strip())
    before = len(calls())
    rc, lines, t0, t1 = stop(pool4)
    assert rc == 0, lines
    i = lines.index(TWO[0])
    assert lines[i + 2] == 'local jobs of the pool: all ended', lines
    said = [int(m.group(1)) for m in (re.match(r'(\d+) login cop(?:y|ies) blanked', x) for x in lines[i + 3:]) if m]
    assert said == [n] and len(calls()) == before, (lines, calls())                              # the verb itself answered, once, not the stand-in
    r = rec(pool4, j4)
    sizes = [int(x) for x in text(pool4 / 'sizes.log').split()]
    assert r.get('how') == 'cancelled' and r.get('ended_too', 0) >= 1, r
    # the session lived for 10 s after the agent's end and never saw its own copy empty
    assert len(sizes) >= 30 and min(sizes) > 2, ('the session saw its copy empty while it lived', sizes[-20:])
    assert [os.stat(c).st_size for c in copies] == [2] * n, [os.stat(c).st_size for c in copies]
    assert logins(pool4) == [n, 1, 0], logins(pool4)
    if closed:
        for c in copies:                                    # still closed to a reader: nothing above could have read one
            assert os.stat(c).st_mode & 0o777 == 0o200, c
        try:
            copies[4].read_text()
            raise AssertionError('a copy can be read')
        except PermissionError:
            pass
    gone(pool4, j4)
    real = ('with the verb itself, a run with one model tool and %d made-up login-named files%s%s: the session that did not listen never saw its copy '
            'empty (%d looks), after `stop` all %d were 2 bytes and `hold.py POOL logins` said %d files, 0 not blank; no home of a probe was made here'
            % (n, ' (one of them with the name .auth.json.new)' if n == 7 else '',
               ' that nobody could read' if closed else ' (NOT MADE: closed to a reader, this user reads without the read bit)', len(sizes), n, n))

# ---------------------------------------------------------------- 5. nothing asked a scheduler, nothing is left
assert not called.exists(), 'a Slurm command was run:\n%s' % text(called)
until('every job of this test to be over', lambda: not [j for j in local.jobs() if str(j['job']) in mine], 30)
assert not [pid for pid in local._procs() if local._mark(pid) in mine], 'processes of this test\'s jobs are left'
shutil.rmtree(tmp, ignore_errors=True)
print('port_PR1_blank: `stop` on the backend local called `hold.py POOL blank all` once, after a worker that was slow to end and its session were gone '
      '(none of its processes alive); with a worker that did not end within %d s it did not call it and printed the command to run later; an install '
      'without the verb was asked nothing; no Slurm command was run; %s' % (local.KILL_WAIT + 75, real))
