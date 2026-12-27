# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A run with one model tool whose tool has no login of a subscription: the pool's hold, not a try every minute.
And a run whose stamp cannot be read: said once, nothing of it started.

Everything here is made up: the site file (tests/more/_site_made.py), the two login files (their marks say so),
and bubblewrap, which is a stand-in that says what it was given and runs nothing. No real login is read and no
model session is started. The node agent is its functions without the main loop (as tests/more/pool_hold.py loads
them), not a stand-in pool: the lines that decide about a login run as on a real node.

1. A run of both tools (no stamp), measured first: what v0.1.0 does today when a login is missing. The Codex
   login is away: the session starts on the copy that was prepared with the run, and the log says so. The Claude
   login is away: the hold of the kind `login` opens (the expiry time cannot be read). None of the new functions
   is called (hold.has_login, hold.no_login, hold.login_error, needs.login: each is a trap here), no hold of the
   new kind opens, and the command line of the sandbox has no `--tools=`.
2. A run of Codex sessions (its stamp), the Codex login away: no session starts. The pool's hold of Codex
   sessions opens once, by `nologin`; its text names the tool, what is wrong and what to do, and no path, no mark
   of a login, nothing shaped like a token; the task lies in the queue byte for byte as it was, with nothing
   reported; its clock stands still. A probe reads the login file and asks no model: "refused" while the login
   is away (no home of a probe is made), "ok" when it is back, and then the next look of the node starts the
   session with the tokens of the subscription. The same when the file holds an API key, and when the login
   goes away between the node's look and the copy (the start itself raises hold.NoLogin). No process is started
   and nothing is paid at any point.
3. The same in a run of Claude sessions. A Claude login that is there and ends too soon is the wait of every
   run, as on v0.1.0 (the hold of the kind `login`), not this one.
4. A run whose stamp cannot be read: an ALARM once for the node, no task of it taken, the copies of a login in
   its folder blanked; a second look says nothing more; when the file is a stamp again the run goes on.
A message of this file that names a commit by its id names the tree its expectation was measured on: the internal id of the tree the public v0.1.0 was made from, which does not resolve in this repository."""
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

for k in list(os.environ):
    if k.startswith('PILOT_') or k in ('BOX_TOOLS', 'BOX_KIT', 'BOX_RO'):
        del os.environ[k]
os.environ['PILOT_NODE_NAME'] = 'nodeA-101'
tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
sys.path.insert(0, str(tree / 'tests' / 'more'))
import siteconf  # noqa: E402
import _site_made  # noqa: E402

made = Path(tempfile.mkdtemp(prefix='port_pm3_nologin-')).resolve()
M = made / 'site'
site_p, site = _site_made.write(M, siteconf.KINDS)
(M / 'made-tools' / 'bwrap').write_text('#!/bin/sh\n# stand-in: it starts nothing and says one line\necho \'{"type":"stand-in"}\'\n')
py = M / 'made-blender' / '4.5' / 'python' / 'bin'      # the nodes' Python of this made-up site: the one that runs this test
py.mkdir(parents=True)
(py / 'python3.11').write_text('#!/bin/sh\nexec "%s" "$@"\n' % sys.executable)
os.chmod(py / 'python3.11', 0o755)
os.environ[siteconf.ENV] = str(site_p)
os.environ['PATH'] = '%s:%s' % (M / 'bin', os.environ['PATH'])      # the shell programs call `python3`
sys.path.insert(0, str(tree / 'tests' / 'core'))
from fixture import *  # noqa: E402,F401,F403
import c2vtree  # noqa: E402,F401
import hold  # noqa: E402
import homes  # noqa: E402
import needs  # noqa: E402

lib.pace = lambda: None
NOW = time.time()
MARKS = ['MADE-UP-ACCESS', 'MADE-UP-ID', 'MADE-UP-REFRESH', 'sk-made-up-key', 'MADE-UP-OTHER', 'MADE-UP-CLAUDE-ACCESS', 'MADE-UP-CLAUDE-REFRESH']


def jwt(claims, mark):
    b = lambda o: base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip('=')      # noqa: E731
    return '%s.%s.%s' % (b(dict(alg='none')), b(claims), mark)


CODEX = dict(OPENAI_API_KEY='sk-made-up-key', last_refresh='2026-01-01T00:00:00Z', made_up_extra='MADE-UP-OTHER',
             tokens=dict(id_token=jwt(dict(sub='made-up-subject'), 'MADE-UP-ID'), access_token=jwt(dict(exp=NOW + 24 * 3600), 'MADE-UP-ACCESS'),
                         refresh_token='MADE-UP-REFRESH', account_id='made-account-id'))
CLAUDE = dict(claudeAiOauth=dict(accessToken='MADE-UP-CLAUDE-ACCESS', refreshToken='MADE-UP-CLAUDE-REFRESH', expiresAt=(NOW + 300 * 60) * 1000,
                                 scopes=['made:scope'], subscriptionType='made-max'), mcpOAuth=dict(other='MADE-UP-OTHER'))
API_KEY = dict(OPENAI_API_KEY='sk-made-up-key')
S = hold.SITE
CODEX_LOGIN, CLAUDE_LOGIN = Path(S.codex_login), Path(S.claude_login)
assert str(CODEX_LOGIN).startswith(str(made)) and str(CLAUDE_LOGIN).startswith(str(made)), 'the logins this test would read are not the made-up ones'
write(CODEX_LOGIN, CODEX)
write(CLAUDE_LOGIN, CLAUDE)
hold.CLAUDE_LOGIN = CLAUDE_LOGIN
TOML = homes.TOML % ('made-codex-model', 'high')
STAMP = lambda m: dict(backend='slurm', models=m)      # noqa: E731  (what mkrun.py writes into RUN/stamp.json for a run with one tool)
rd = lambda p: json.loads(Path(p).read_text())         # noqa: E731
todo = lambda: sorted(os.listdir(run / 'q/todo'))      # noqa: E731
(root / 'runs.txt').write_text(str(run) + '\n')
homes.seed(run, b'{}', dict(hi=TOML, med=homes.TOML % ('made-codex-model', 'medium')), dict(hi=40, med=40))
BOX = str(c2vtree.find('box.sh', tree))


class away:
    """A file is not there for a while."""

    def __init__(self, path):
        self.path = Path(path)

    def __enter__(self):
        os.rename(self.path, str(self.path) + '.away')

    def __exit__(self, *exc):
        os.rename(str(self.path) + '.away', self.path)


def forget():
    """A new process begins: what this one kept of the stamps and of its looks at the logins is dropped."""
    hold._one.clear()
    for mod, name in (('siteconf', '_made'), ('onemodel', '_made'), ('lib', '_MADE')):
        getattr(sys.modules.get(mod), name, {}).clear()
    fresh()


def fresh():
    hold._cache.clear()
    hold._login[0] = 0


old_argv, sys.argv = sys.argv, ['agent.py', str(root), '60']
src = c2vtree.find('agent.py', tree)
ag = {'__file__': str(src), '__name__': 'agent_head'}
exec(compile(src.read_text().split('signal.signal(signal.SIGTERM')[0], str(src), 'exec'), ag)
sys.argv = old_argv
ag['T_END'], ag['GPUS'] = time.time() + 7200, []
assert ag['HPOOL'] == root and ag['ME'] == 'nodeA-101' and not ag['FAKE']
logs = []
ag['log'] = lambda *a: logs.append(' '.join(str(x) for x in a))
ag['start_slot'] = lambda: True                      # (the spacing of starts over a pool is not what is looked at here)
argvs = []                                           # every process this test's process starts
real_popen = subprocess.Popen


class Popen(real_popen):
    def __init__(self, argv, *a, **kw):
        argvs.append([str(x) for x in argv])
        real_popen.__init__(self, argv, *a, **kw)


subprocess.Popen = Popen                             # (subprocess.run starts its process through this name too)
sessions = lambda: [a for a in argvs if a[:1] == ['timeout']]      # noqa: E731  (the starts of sessions among them)


def queue(name, kind='codex', minutes=30):
    d = lib.new_session(name, 'Build it', 'author', pool='hi' if kind == 'codex' else None, warm=False, agents=False)
    lib.submit(name, d, kind=kind, ngpu=0, minutes=minutes)
    return d, (run / 'q/todo' / ('c_%s.json' % name)).read_bytes()


def end_all():
    """The stand-in sessions that were started end; their claims and their records are put away."""
    for key, r in list(ag['running'].items()):
        if r['proc'] is not None:
            r['proc'].wait(timeout=60)
        for f in r['fh']:
            f.close()
        ag['running'].pop(key)
    ag['n_cpu'] = 0
    for sub in ('q/run', 'q/todo', 'q/done'):
        for p in (run / sub).iterdir():
            p.unlink()


def tool(*args):
    """hold.py as a person starts it (not counted among the processes of the node)."""
    subprocess.Popen = real_popen
    try:
        return subprocess.run([sys.executable, '-B', str(c2vtree.find('hold.py', tree))] + [str(a) for a in args], capture_output=True, text=True)
    finally:
        subprocess.Popen = Popen


def same(before, path):
    """The task in the queue is the one that was put there (its clock may have been moved on by the time of a hold)."""
    clock = ('deadline', 'hard', 'shifted', 'restamp')
    a, b = json.loads(before), rd(path)
    return {k: v for k, v in a.items() if k not in clock} == {k: v for k, v in b.items() if k not in clock}


def plain(text, what):
    """The text of a hold: no path, no mark of a login, nothing shaped like a token."""
    assert '/' not in text and str(made) not in text and not [m for m in MARKS if m in text], '%s names a path or a part of a login: %s' % (what, text)
    assert not re.search(r'[A-Za-z0-9_\-]{24,}|eyJ|sk-', text), '%s holds something shaped like a token: %s' % (what, text)


def trap(name):
    def f(*a, **kw):
        raise AssertionError('%s was called for a run of both tools' % name)
    return f


# ---------------------------------------------------------------- 1. a run of both tools: as on v0.1.0, measured
NEW = ('has_login', 'no_login', 'login_error')
real = {n: getattr(hold, n) for n in NEW}
real_login = needs.login
for n in NEW:
    setattr(hold, n, trap('hold.' + n))
needs.login = trap('needs.login')
assert hold.one_tool(run) is None and hold.known() == []
d, before = queue('b1')
with away(CODEX_LOGIN):                              # the Codex login is not there: v0.1.0 starts the session on its prepared copy
    ag['claim']()
assert len(sessions()) == 1 and sessions()[0][4] == BOX and sessions()[0][5] == str(ag['running'][(str(run), 'b1')]['work']) and \
    sessions()[0][6:8] == [str(d / 'home'), str(d / 'cache')] and not [x for x in sessions()[0] if x.startswith('--tools')], argvs
assert (d / 'home/auth.json').read_text() == '{}' and (d / 'home/config.toml').read_text() == TOML, 'both tools: the prepared copy and config.toml stay as they were made'
assert [x for x in logs if 'the login of b1 was not renewed: it starts with its prepared copy' in x], logs
assert not hold.held(root) and (run / 'q/run/c_b1.json@nodeA-101').exists()
end_all()
d, before = queue('b2', kind='claude')
with away(CLAUDE_LOGIN):                             # the Claude login is not there: v0.1.0 opens the hold of the kind `login`
    fresh()
    ag['claim']()
    h = hold.active(root, 'claude', fresh=True) or {}
    assert h.get('auto') == 'login' and 'the expiry time of the login cannot be read' in h['why'] and len(sessions()) == 1, h
    assert (run / 'q/todo/c_b2.json').read_bytes() == before
fresh()
time.sleep(1.1)
assert hold.login_watch(root, 'nodeA-101') == 'renewed' and not hold.held(root), 'both tools: the login is back and its hold ends, as on 84f8122'
ag['claim']()
assert len(sessions()) == 2 and sessions()[1][4] == BOX and not [x for x in sessions()[1] if x.startswith('--tools')] and 'claude' in sessions()[1]
assert set(rd(d / 'home/.credentials.json')) == {'claudeAiOauth', 'mcpOAuth'}, 'both tools: the whole file is copied, as on 84f8122'
end_all()
for n in NEW:
    setattr(hold, n, real[n])
needs.login = real_login
assert not list(root.glob('hold.*')) and not [x for x in logs if 'HOLD codex' in x]
n_both = len(argvs)

# ---------------------------------------------------------------- 2. a run of Codex sessions without the login of a subscription
write(run / siteconf.MADE, STAMP('codex'))
forget()
assert hold.one_tool(run) == 'codex'
d, before = queue('c1')
born = hold.born(rd(run / 'tasks/c1.json'))
logs.clear()
os.rename(CODEX_LOGIN, str(CODEX_LOGIN) + '.away')
ag['claim']()
h = hold.active(root, 'codex', fresh=True) or {}
assert h.get('auto') == hold.NOLOGIN and h.get('by') == 'nodeA-101', h
assert h['why'] == 'no login of a subscription for Codex CLI: the login file (`logins.codex` of the site file) is not there or cannot be read. ' \
                   'Log in with `codex login`, then: hold.py POOL probe codex', h['why']
plain(h['why'], 'the hold')
assert len(argvs) == n_both, 'something was started: %s' % argvs[n_both:]
assert todo() == ['c_c1.json'] and (run / 'q/todo/c_c1.json').read_bytes() == before and not os.listdir(run / 'q/run') and not os.listdir(run / 'q/done')
assert (d / 'home/auth.json').read_text() == '{}' and not (d / 'home/config.toml').read_text().startswith(hold.FORCED)
assert len([x for x in logs if x.startswith('HOLD codex sessions: no login of a subscription for Codex CLI')]) == 1, logs
assert hold.kind_of(h) == 'automatic, no login of a subscription: lifted by a probe when the login is there', hold.kind_of(h)
said = (root / 'alarm.log').read_text() if (root / 'alarm.log').exists() else ''
assert 'Claude sessions wait' not in said and 'codex login' not in said.replace('`codex login`', ''), 'the wait of a minute, again and again: %s' % said
for i in range(3):                                   # the node looks again: nothing more is opened, said or started
    fresh()
    ag['claim']()
assert len([x for x in logs if x.startswith('HOLD')]) == 1 and len(argvs) == n_both and len(list(root.glob('hold.*'))) == 1
assert (run / 'q/todo/c_c1.json').read_bytes() == before
time.sleep(1.2)
fresh()
assert hold.shift(root, 'codex', born) >= 1.0, 'the clock of the task does not stand still in the hold'
assert hold.probe(root, 'codex') == 'refused: no login of a subscription for Codex CLI on this machine' and hold.held(root) == {'codex'}
assert not list((root / 'holds').glob('probe-*')) and len(argvs) == n_both, 'the probe of a missing login made a home or started something'
p = tool(root, 'status')
line = [x for x in p.stdout.split('\n') if x.startswith('codex')]
assert len(line) == 1 and 'OPEN' in line[0] and '(automatic, no login of a subscription: lifted by a probe when the login is there)' in line[0], p.stdout + p.stderr
plain(line[0], 'hold.py POOL status')
p = tool(root, 'probe', 'codex')
assert p.stdout.strip() == 'refused: no login of a subscription for Codex CLI on this machine' and hold.held(root) == {'codex'}, p.stdout + p.stderr
write(CODEX_LOGIN, API_KEY)                          # a file with an API key is no login of a subscription either
assert hold.probe(root, 'codex').startswith('refused: no login of a subscription') and len(argvs) == n_both
os.unlink(CODEX_LOGIN)
os.rename(str(CODEX_LOGIN) + '.away', CODEX_LOGIN)   # the person logs in ...
assert hold.probe(root, 'codex') == 'ok' and not hold.held(root), 'the login is back and the probe did not lift the hold'
assert not list((root / 'holds').glob('probe-*')) and len(argvs) == n_both, 'the probe of a `nologin` hold asked a model'
fresh()
ag['claim']()                                        # ... and the node goes on
assert len(sessions()) == 3 and sessions()[2][4:6] == [BOX, '--tools=codex'] and sessions()[2][7:9] == [str(d / 'home'), str(d / 'cache')], argvs[n_both:]
copy = rd(d / 'home/auth.json')
assert copy == needs.codex_copy(CODEX) and 'OPENAI_API_KEY' in copy and not copy['OPENAI_API_KEY'] and (d / 'home/config.toml').read_text().startswith(hold.FORCED)
end_all()
# the file holds an API key: the text says so, and names no key
time.sleep(1.1)
d, before = queue('c2')
write(CODEX_LOGIN, API_KEY)
fresh()
n0 = len(argvs)
ag['claim']()
h = hold.active(root, 'codex', fresh=True) or {}
assert h.get('auto') == hold.NOLOGIN and 'holds an API key, not such a login' in h['why'] and len(argvs) == n0, h
plain(h['why'], 'the hold')
assert (run / 'q/todo/c_c2.json').read_bytes() == before and (d / 'home/auth.json').read_text() == '{}'
time.sleep(1.1)
assert hold.close_hold(root, 'codex', 'by-hand')
# the login goes between the node's look and the copy: the start itself refuses, and the task goes back as it was
hold.has_login = lambda kind: True
fresh()
logs.clear()
ag['claim']()
hold.has_login = real['has_login']
h = hold.active(root, 'codex', fresh=True) or {}
assert h.get('auto') == hold.NOLOGIN and len(argvs) == n0, (h, argvs[n0:])
assert [x for x in logs if x.startswith('launch failed c2 NoLogin(')] and len([x for x in logs if x.startswith('HOLD codex sessions:')]) == 1, logs
assert todo() == ['c_c2.json'] and same(before, run / 'q/todo/c_c2.json') and not os.listdir(run / 'q/run') and not os.listdir(run / 'q/done'), \
    'a session that could not be given its login was reported failed, or changed'
assert ag['n_cpu'] == 0 and not ag['running'] and ag['claude_wait'][0] == 0.0
write(CODEX_LOGIN, CODEX)
time.sleep(1.1)
assert hold.probe(root, 'codex') == 'ok' and not hold.held(root)
end_all()

# ---------------------------------------------------------------- 3. a run of Claude sessions
write(run / siteconf.MADE, STAMP('claude'))
forget()
assert hold.one_tool(run) == 'claude'
d, before = queue('k1', kind='claude')
logs.clear()
n0 = len(argvs)
for i, gone in enumerate((None, dict(mcpOAuth=dict(other='MADE-UP-OTHER')))):
    if gone is None:
        os.rename(CLAUDE_LOGIN, str(CLAUDE_LOGIN) + '.away')
    else:
        write(CLAUDE_LOGIN, gone)
    fresh()
    ag['claim']()
    h = hold.active(root, 'claude', fresh=True) or {}
    assert h.get('auto') == hold.NOLOGIN, 'a run of Claude sessions without a login: %s' % h
    assert h['why'] == 'no login of a subscription for Claude Code: the login file (`logins.claude` of the site file) %s. Log in with `claude auth login`, ' \
                       'then: hold.py POOL probe claude' % ('is not there or cannot be read' if gone is None else 'holds no such login'), h['why']
    plain(h['why'], 'the hold')
    assert len(argvs) == n0 and (run / 'q/todo/c_k1.json').read_bytes() == before and not (d / 'home/.credentials.json').exists()
    assert hold.probe(root, 'claude') == 'refused: no login of a subscription for Claude Code on this machine' and len(argvs) == n0
    assert hold.login_watch(root, 'nodeA-101') is None and hold.held(root) == {'claude'}, 'the watch of the login lifted a hold that is not its own'
    time.sleep(1.1)
    if gone is None:
        os.rename(str(CLAUDE_LOGIN) + '.away', CLAUDE_LOGIN)
        assert hold.close_hold(root, 'claude', 'by-hand')
write(CLAUDE_LOGIN, CLAUDE)
fresh()
assert hold.probe(root, 'claude') == 'ok' and not hold.held(root) and len(argvs) == n0
fresh()
ag['claim']()
assert len(sessions()) == 4 and sessions()[3][4:6] == [BOX, '--tools=claude'], argvs[n0:]
assert rd(d / 'home/.credentials.json') == needs.claude_copy(CLAUDE)
end_all()
# a login that is there and ends too soon: the wait of every run (the hold of the kind `login`), as on v0.1.0
time.sleep(1.1)
d, before = queue('k2', kind='claude', minutes=60)
write(CLAUDE_LOGIN, dict(CLAUDE, claudeAiOauth=dict(CLAUDE['claudeAiOauth'], expiresAt=(time.time() + 10 * 60) * 1000)))
fresh()
n0 = len(argvs)
ag['claim']()
h = hold.active(root, 'claude', fresh=True) or {}
assert h.get('auto') == 'login' and 'the login lasts 10 more minutes' in h['why'] and len(argvs) == n0 and (run / 'q/todo/c_k2.json').read_bytes() == before, h
write(CLAUDE_LOGIN, CLAUDE)
fresh()
time.sleep(1.1)
assert hold.login_watch(root, 'nodeA-101') == 'renewed' and not hold.held(root)
end_all()

# ---------------------------------------------------------------- 4. a stamp that cannot be read
# The task is put in the queue while the file is still a stamp. A scheduler asks the mode of its run when it makes
# a session (where this branch is joined with the seam), and under a file that is no stamp it makes none. So the
# task a node finds under such a file was made before the file went bad.
write(run / siteconf.MADE, STAMP('codex'))
forget()
d, before = queue('u1')
(run / siteconf.MADE).write_text('{"backend": "slurm", "models": "fable"}')
forget()
left = run / 's/u0/home/auth.json'                   # a copy of a login that lies in the run
left.parent.mkdir(parents=True)
left.write_text(json.dumps(needs.codex_copy(CODEX)))
logs.clear()
n0 = len(argvs)
alarm0 = (root / 'alarm.log').read_text() if (root / 'alarm.log').exists() else ''
for i in range(3):
    ag['claim']()
said = (root / 'alarm.log').read_text()[len(alarm0):].strip().split('\n')
assert len(said) == 1 and 'run %s: ' % run.name in said[0] and 'is not the stamp of a run' in said[0] and 'No task of it is started' in said[0], said
assert len([x for x in logs if x.startswith('ALARM')]) == 1 and len(argvs) == n0 and (run / 'q/todo/c_u1.json').read_bytes() == before, (logs, argvs[n0:])
assert left.read_text() == '{}' and hold.one_tool(run) == hold.UNREAD and not hold.held(root)
assert hold.give(root, run, rd(run / 'tasks/u1.json'), time.time() - 50, time.time()) == 0.0 and not (run / hold.GIVEN).exists()
write(run / siteconf.MADE, STAMP('codex'))           # the file is a stamp again: the run goes on, and the node may say it again another time
ag['claim']()
assert len(sessions()) == 5 and sessions()[4][4:6] == [BOX, '--tools=codex'] and str(run) not in ag['unread_runs'], argvs[n0:]
end_all()

subprocess.Popen = real_popen
subprocess.run(['pkill', '-f', str(M / 'made-tools' / 'bwrap')], capture_output=True)
shutil.rmtree(made, ignore_errors=True)
print('port_pm3_nologin ok: a run of both tools does what 84f8122 does when a login is missing (the prepared copy, the hold `login`) and calls '
      'none of the new functions; a run with one tool and no login of a subscription opens the pool\'s hold once (`nologin`), starts nothing, '
      'leaves the task byte for byte, and goes on after a probe that reads the file and asks no model; the text names no path and no token; '
      'a stamp that cannot be read is an alarm once, no task taken, the copies blanked')
