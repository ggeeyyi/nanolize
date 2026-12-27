# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""What a session of a run with one model tool is given of a login, and when it is taken back.

Everything here is made up: the site file (tests/more/_site_made.py), the two login files (their marks say so),
and bubblewrap, which is a stand-in that says what it was given (the places, the variables, the command) and runs
nothing. No real login is read and no model session is started.

The mode of a run is the one of its stamp (RUN/stamp.json, siteconf.made), and of nothing else: a run without the
file is a run of both tools whatever the site file says. pool/mkrun.py writes that file where this branch is
joined with the lines that do so; here the test writes it, as mkrun.py will. A process reads the stamp of a run
folder once and keeps it. This test plays several runs in the one folder of its fixture, which no program does,
so it says forget() where a new process would begin; part 6 shows first that without it the old answer stands.

1. hold.session_login(): for a run with both tools the copy of v0.1.0 (the whole file, refresh token blanked) and
   an untouched config.toml; with one tool the fields of needs.CODEX_KEPT alone (no stored key, no other field,
   no field planted inside `tokens`) and the line `forced_login_method = "chatgpt"` at the head of config.toml,
   once. A login that cannot be read, or that is an API key, gives no copy.
2. node/mkchome.py started by hand: as on v0.1.0 without the option, also when the shell holds C2V_TOKENS_ONLY
   with any value (`1`, `0`, a word, nothing: a name an earlier commit read; no program reads it now); with the
   word --tokens-only on its command line, after HOME_DIR or at the end as the node puts it, the fields of
   needs.CLAUDE_KEPT alone and no other entry of the file; a file without a login of a subscription is refused (4).
3. pool/mkrun.py. Nothing chosen: the seed holds the copy of v0.1.0 and what it prints is the old line alone.
   `models`: "codex": the seed holds `{}` and nothing of any login is in the run's folder; nothing of Claude Code
   is asked for (its login and its program are away); the old line says `(empty)` and one line after it says
   when a session gets its login. "claude": no login file at all, and the Codex login and package are away. What
   is missing is named before anything is made, with what to do; a word that is no mode is refused;
   --check-config reads no login.
4. pool/morehomes.py: by the run's mode; a run with one tool keeps `{}`; a run whose stamp cannot be read gets
   no homes and one sentence, no traceback.
5. hold.blank_left(), hold.blank_pool(), `hold.py POOL blank [all]`: the copies no session is using, told by
   the claims in RUN/q/run and by no clock (a copy written a second ago is blanked when no node holds its task;
   one written long ago is left when a node does); all of them with `all`. A run with both tools is never
   touched, and nothing of its folder is listed. A run whose stamp cannot be read is treated as a run with one
   tool and named. The homes of probes: on a site of both they are never touched; on a site with one tool the
   ones a kill left are blanked.
   The name a copy has while session_login() puts it in place (`.auth.json.new`: what a node killed between the
   write and the rename leaves) is blanked and counted like a copy, by the same rule of the claims. `hold.py POOL
   logins` counts the homes of the pool's probes in a line of their own and in its sum (hold.probes_left).
   Blanking opens no login to read: while copies are blanked in every place one can lie, an instrument sees
   every open of a login-named file, and each is for writing alone.
6. The node agent (its functions, as tests/more/pool_hold.py loads them, and three real agents with stand-in
   sessions). In a run with one tool: a session gets the reduced copy at its start, through the sandbox of that
   tool alone (`--tools=` is the first argument of the sandbox script), and sees no variable of the caller; a
   session of the other tool does not start; a session whose tool has no login of a subscription does not
   start (hold.NoLogin; the hold it leads to is tests/more/port_pm3_nologin.py); the copy is `{}` after the
   result, after a send-back (a refusal, of either tool), while a session waits for its next try, when a node
   that was killed has its task taken back, and when the node stops. A node that was killed leaves the copy:
   `hold.py POOL blank all` makes it `{}`. In a run with both tools every one of these is as on v0.1.0: the copy
   stays where v0.1.0 left it, and the command line of the sandbox has no `--tools=`.
   After a stop the login-named files of the run are counted by place and by SIZE alone (hold.logins_left,
   `hold.py POOL logins`; a blank one is two bytes; the count opens no such file, which an instrument holds it
   to; this part of the test, too, tells a blank copy by its size): the seed, a home made from the seed and a
   prepared home: blank; a session that was open when its node was stopped: none is left; a session that was
   cut by a kill: its one copy, in the place "sessions a node holds", until `blank all`.
   A node that stops blanks twice, and each is held alone (6f): the blank at the stop takes the login out of the
   home before the task is back in the queue, also when the task is held again at once, where the node's last
   look leaves the home alone; the last look blanks what a killed node left while this one ran, which the blank
   at the stop does not reach.
A message of this file that names a commit by its id names the tree its expectation was measured on: the internal id of the tree the public v0.1.0 was made from, which does not resolve in this repository."""
import base64
import json
import os
import shutil
import signal
import stat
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

made = Path(tempfile.mkdtemp(prefix='port_pm3_login-')).resolve()
M = made / 'site'
site_p, site = _site_made.write(M, siteconf.KINDS)
# bubblewrap: a stand-in that does to the environment what the real one does, waits if asked to, and says in one line
# what a session would have got. It starts nothing.
(M / 'made-tools' / 'bwrap').write_text('''#!%s
import json, os, sys, time
a, env, i, dst = sys.argv[1:], dict(os.environ), 0, []
TWO = ('--ro-bind', '--bind', '--dev-bind', '--symlink', '--setenv')
ONE = ('--proc', '--tmpfs', '--dir', '--chdir', '--unsetenv')
while i < len(a) and a[i].startswith('--'):
    o = a[i]
    if o == '--clearenv':
        env = {}
    elif o == '--setenv':
        env[a[i + 1]] = a[i + 2]
    elif o == '--unsetenv':
        env.pop(a[i + 1], None)
    elif o in TWO:
        dst.append(a[i + 2])
    elif o in ('--tmpfs', '--dir'):
        dst.append(a[i + 1])
    i += 3 if o in TWO else 2 if o in ONE else 1
time.sleep(float(os.environ.get('STANDIN_SLEEP') or 0))
print(json.dumps(dict(type='stand-in', env=sorted(env), values=sorted(env.values()), dst=dst, cmd=a[i:])), flush=True)
''' % sys.executable)
py = M / 'made-blender' / '4.5' / 'python' / 'bin'      # the nodes' Python of this made-up site: the one that runs this test
py.mkdir(parents=True)
(py / 'python3.11').write_text('#!/bin/sh\nexec "%s" "$@"\n' % sys.executable)
os.chmod(py / 'python3.11', 0o755)
(M / 'made-codex' / 'bin').mkdir()
(M / 'made-codex' / 'bin' / 'codex').write_text('#!/bin/sh\necho made-codex\n')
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
PAID = [v for names in needs.PAID.values() for v in names]
os.environ.update({v: 'sk-made-up-key' for v in PAID})      # the caller has every such variable set, all through this test
os.environ.update(BOX_TOOLS='claude', SITE_MODELS='claude')    # ... and two names that say nothing: which tools a sandbox shows is no variable's to say
CLAUDE_VARS = ['CLAUDE_CONFIG_DIR', 'DISABLE_AUTOUPDATER', 'CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC']
B = siteconf.HOME


def jwt(claims, mark):
    b = lambda o: base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip('=')      # noqa: E731
    return '%s.%s.%s' % (b(dict(alg='none')), b(claims), mark)


CODEX = dict(OPENAI_API_KEY='sk-made-up-key', last_refresh='2026-01-01T00:00:00Z', made_up_extra='MADE-UP-OTHER',
             tokens=dict(id_token=jwt(dict(sub='made-up-subject'), 'MADE-UP-ID'), access_token=jwt(dict(exp=NOW + 24 * 3600), 'MADE-UP-ACCESS'),
                         refresh_token='MADE-UP-REFRESH', account_id='made-account-id', made_up_new='MADE-UP-OTHER'))
CLAUDE = dict(claudeAiOauth=dict(accessToken='MADE-UP-CLAUDE-ACCESS', refreshToken='MADE-UP-CLAUDE-REFRESH', expiresAt=(NOW + 300 * 60) * 1000,
                                 refreshTokenExpiresAt=(NOW + 9e6) * 1000, scopes=['made:scope'], subscriptionType='made-max', made_up_new='MADE-UP-OTHER'),
              mcpOAuth=dict(other='MADE-UP-OTHER'))
BEFORE_CODEX = dict(CODEX, tokens=dict(CODEX['tokens'], refresh_token=''))      # the copy of v0.1.0: the whole file, the refresh token blanked
BEFORE_CLAUDE = dict(CLAUDE, claudeAiOauth={k: ('' if k == 'refreshToken' else v) for k, v in CLAUDE['claudeAiOauth'].items() if k != 'refreshTokenExpiresAt'})
ONE_CODEX, ONE_CLAUDE = needs.codex_copy(CODEX), needs.claude_copy(CLAUDE)
S = hold.SITE
CODEX_LOGIN, CLAUDE_LOGIN = Path(S.codex_login), Path(S.claude_login)
write(CODEX_LOGIN, CODEX)
write(CLAUDE_LOGIN, CLAUDE)
mode = lambda p: stat.S_IMODE(os.stat(p).st_mode)      # noqa: E731
rd = lambda p: json.loads(Path(p).read_text())         # noqa: E731
STAMP = lambda m: dict(backend='slurm', models=m)      # noqa: E731  (what mkrun.py writes into RUN/stamp.json for a run with one tool)
ONE_SITE = {}
for m in siteconf.TOOLS:                               # the same made-up site with one model tool: for the programs this test starts
    ONE_SITE[m] = {siteconf.ENV: str(M / ('site.%s.json' % m))}
    (M / ('site.%s.json' % m)).write_text(json.dumps(dict(site, models=dict(site['models'], mode=m)), indent=1))


def forget():
    """A new process begins: what this one kept of the stamps is dropped (hold's stand-in memory, or the tree's
    memories where this branch is joined with them)."""
    hold._one.clear()
    for mod, name in (('siteconf', '_made'), ('onemodel', '_made'), ('lib', '_MADE')):
        getattr(sys.modules.get(mod), name, {}).clear()


def marks(folder):
    """The marks of the made-up logins found in any file below a folder."""
    out = set()
    for p in Path(folder).rglob('*'):
        if p.is_file() and not p.is_symlink():
            text = p.read_text(errors='replace')
            out |= {m for m in MARKS if m in text}
    return out


class away:
    """Some files or folders are not there for a while."""

    def __init__(self, *paths):
        self.paths = [Path(p) for p in paths]

    def __enter__(self):
        for p in self.paths:
            os.rename(p, str(p) + '.away')

    def __exit__(self, *exc):
        for p in self.paths:
            os.rename(str(p) + '.away', p)


def tool(name, *args, ok=True, env=None):
    p = subprocess.run([sys.executable, str(c2vtree.find(name, tree))] + [str(a) for a in args], capture_output=True, text=True, env=dict(os.environ, **(env or {})))
    assert (p.returncode == 0) == ok, (name, args, p.returncode, p.stdout[-600:], p.stderr[-900:])
    return p


assert set(ONE_CODEX) == {'OPENAI_API_KEY', 'tokens', 'last_refresh'} and set(ONE_CODEX['tokens']) == {'id_token', 'access_token', 'account_id', 'refresh_token'}
assert set(ONE_CLAUDE) == {'claudeAiOauth'} and set(ONE_CLAUDE['claudeAiOauth']) == {'accessToken', 'expiresAt', 'scopes', 'subscriptionType', 'refreshToken'}

# ---------------------------------------------------------------- 1. the copy a Codex session gets at its start
TOML = homes.TOML % ('made-codex-model', 'high')
assert hold.FORCED == 'forced_login_method = "chatgpt"\n' and TOML.index('[') > 0
h = homes.write_home(made / 'h-both', b'{}', TOML)
assert hold.session_login(h) is True
assert rd(h / 'auth.json') == BEFORE_CODEX and (h / 'config.toml').read_text() == TOML and mode(h / 'auth.json') == 0o600, 'both tools: the copy of 84f8122'
h = homes.write_home(made / 'h-one', b'{}', TOML)
assert hold.session_login(h, tokens_only=True) is True
text = (h / 'auth.json').read_text()
assert rd(h / 'auth.json') == ONE_CODEX and mode(h / 'auth.json') == 0o600 and mode(h) == 0o700
assert 'MADE-UP-ACCESS' in text and 'MADE-UP-ID' in text and not [m for m in ('MADE-UP-REFRESH', 'sk-made-up-key', 'MADE-UP-OTHER') if m in text], text
assert (h / 'config.toml').read_text() == hold.FORCED + TOML, 'the line stands before the first table of config.toml'
assert hold.session_login(h, tokens_only=True) and (h / 'config.toml').read_text() == hold.FORCED + TOML, 'once'
assert rd(CODEX_LOGIN) == CODEX, 'the login itself is not written'
for bad in (None, dict(OPENAI_API_KEY='sk-made-up-key'), dict(tokens=dict(access_token='', refresh_token='MADE-UP-REFRESH'))):
    h = homes.write_home(made / ('h-bad-%s' % ('none' if bad is None else len(bad['OPENAI_API_KEY'] or '') if 'OPENAI_API_KEY' in bad else 'empty')), b'{}', TOML)
    if bad is None:
        with away(CODEX_LOGIN):
            assert hold.session_login(h, tokens_only=True) is False
    else:
        write(CODEX_LOGIN, bad)
        assert hold.session_login(h, tokens_only=True) is False, bad
    assert (h / 'auth.json').read_text() == '{}' and (h / 'config.toml').read_text() == TOML, 'no login: no copy, and nothing else is changed'
write(CODEX_LOGIN, CODEX)

# ---------------------------------------------------------------- 2. the copy a Claude session gets at its start
h = made / 'c-both'
p = tool('mkchome.py', h)
assert rd(h / '.credentials.json') == BEFORE_CLAUDE and mode(h / '.credentials.json') == 0o600 and 'claude login copied' in p.stdout, 'both tools: the copy of 84f8122'
h = made / 'c-one'
p = tool('mkchome.py', h, '--tokens-only')
text = (h / '.credentials.json').read_text()
assert rd(h / '.credentials.json') == ONE_CLAUDE and mode(h / '.credentials.json') == 0o600 and mode(h) == 0o700
assert 'MADE-UP-CLAUDE-ACCESS' in text and not [m for m in ('MADE-UP-CLAUDE-REFRESH', 'MADE-UP-OTHER') if m in text], text
assert not [m for m in MARKS if m in p.stdout + p.stderr], 'mkchome.py printed a part of the login'
OLD_NAME = 'C2V_TOKENS_ONLY'                            # a name an earlier commit read from the shell: by hand it says nothing, whatever it holds
assert OLD_NAME not in os.environ and not hasattr(hold, 'ONLY') and not hasattr(hold, 'copy_env')
for i, value in enumerate(('1', '0', 'yes', '')):
    h = made / ('c-var%d' % i)
    p = tool('mkchome.py', h, env={OLD_NAME: value})
    assert rd(h / '.credentials.json') == BEFORE_CLAUDE and mode(h / '.credentials.json') == 0o600, 'by hand, %s=%r in the shell and no word: the copy of 84f8122' % (OLD_NAME, value)
for i, words in enumerate((('--tokens-only',), ('--min-minutes', '45', '--tokens-only'))):      # the word, after HOME_DIR and where the node puts it
    h = made / ('c-word%d' % i)
    p = tool('mkchome.py', h, *words, env={OLD_NAME: '0'})
    assert (h / '.credentials.json').read_text() == text and mode(h / '.credentials.json') == 0o600, 'by hand with the word %s: the kept fields alone' % (words,)
write(CLAUDE_LOGIN, dict(claudeAiOauth=dict(accessToken='', expiresAt=(NOW + 300 * 60) * 1000), mcpOAuth=dict(other='MADE-UP-OTHER')))
p = tool('mkchome.py', made / 'c-none', '--tokens-only', ok=False)
assert p.returncode == 4 and 'holds no login of a subscription' in p.stdout and not (made / 'c-none').exists(), (p.returncode, p.stdout)
write(CLAUDE_LOGIN, CLAUDE)
assert tool('mkchome.py', made / 'c-short', '--tokens-only', '--min-minutes', '400', ok=False).returncode == 3
assert rd(CLAUDE_LOGIN) == CLAUDE

# ---------------------------------------------------------------- 3. a run is made
pool = made / 'pool'
pool.mkdir()
last = lambda p: p.stdout.strip().split('\n')[-1]      # noqa: E731
# How many homes a pool of a run of Codex sessions may make when 3 were asked for. Where this branch is joined with
# the lines that size such a run (homes.for_mode: the seats a Claude session sat on take homes too), their number
# and the one line pool/mkrun.py says about it; on this branch alone, the 3 that were asked for and no such line.
SIZED = hasattr(homes, 'for_mode')
CX = homes.for_mode(3, 'codex') if SIZED else 3
assert CX == (6 if SIZED else 3)
p = tool('mkrun.py', pool, 'plain', '--hi', '3', '--med', '3', '--hold')
assert last(p) == 'run %s: 3 + 3 homes, effort high, script sched.py (not registered yet)' % (pool / 'plain') and 'models' not in p.stdout, p.stdout
assert rd(pool / 'plain/homes/.seed/auth.json') == BEFORE_CODEX, 'nothing chosen: the seed of 84f8122'
with away(CLAUDE_LOGIN, S.claude):                  # a run of Codex sessions: nothing of Claude Code is on the machine
    p = tool('mkrun.py', pool, 'cx', '--hi', '3', '--med', '3', '--hold', '--config', json.dumps(dict(models='codex')))
assert p.stdout.strip().split('\n')[-2:] == [
    'run %s: 3 + 3 homes (empty), effort high, script sched.py (not registered yet)' % (pool / 'cx'),
    'run %s: models codex: no home holds a login; a session gets the login of the subscription when it starts and loses it when it ends' % (pool / 'cx')], p.stdout
sized = [x for x in p.stdout.strip().split('\n') if x.startswith('models mode codex')]
assert sized == (['models mode codex: every seat takes a home, so the pools may make %d + %d homes (3 + 3 were asked for)' % (CX, CX)] if SIZED else []), p.stdout
assert (pool / 'cx/homes/.seed/auth.json').read_bytes() == b'{}' and marks(pool / 'cx') == set(), marks(pool / 'cx')
assert homes.left(pool / 'cx', 'hi') == CX and homes.left(pool / 'cx', 'med') == CX
assert rd(pool / 'cx/config.json') == dict(models='codex')
with away(CODEX_LOGIN, S.codex_package):            # a run of Claude sessions: nothing of the Codex CLI is on the machine
    p = tool('mkrun.py', pool, 'cl', '--hi', '3', '--med', '3', '--hold', '--config', json.dumps(dict(models='claude')))
assert p.stdout.strip().split('\n')[-2:] == [
    'run %s: 3 + 3 homes (empty), effort high, script sched.py (not registered yet)' % (pool / 'cl'),
    'run %s: models claude: its sessions take no home; a session gets the login of the subscription when it starts' % (pool / 'cl')], p.stdout
assert not list((pool / 'cl').rglob('auth.json')) and not list((pool / 'cl').rglob('.credentials.json')) and marks(pool / 'cl') == set()
# what is missing is said before anything is made
with away(CODEX_LOGIN):
    p = tool('mkrun.py', pool, 'no1', '--hold', '--config', json.dumps(dict(models='codex')), ok=False)
    assert 'the run cannot start (models: codex): the login of Codex CLI (`logins.codex` of the site file) cannot be used: there is no file' in p.stderr, p.stderr
    assert '`codex login`' in p.stderr and 'Claude' not in p.stderr and not (pool / 'no1').exists()
    assert tool('mkrun.py', pool, 'no1', '--hold', '--config', json.dumps(dict(models='codex')), '--check-config').returncode == 0 and not (pool / 'no1').exists()
write(CODEX_LOGIN, dict(OPENAI_API_KEY='sk-made-up-key'))
p = tool('mkrun.py', pool, 'no2', '--hold', '--config', json.dumps(dict(models='codex')), ok=False)
assert 'is an API key, not the login of a subscription' in p.stderr and 'sk-made-up-key' not in p.stderr and not (pool / 'no2').exists(), p.stderr
write(CODEX_LOGIN, CODEX)
write(CLAUDE_LOGIN, dict(claudeAiOauth=dict(CLAUDE['claudeAiOauth'], expiresAt=(time.time() + 20 * 60) * 1000)))
p = tool('mkrun.py', pool, 'no3', '--hold', '--config', json.dumps(dict(models='claude')), ok=False)
assert 'the run cannot start (models: claude): the login of Claude Code (`logins.claude` of the site file) cannot be used: the login lasts 0.3 more hours' in p.stderr, p.stderr
assert 'Codex' not in p.stderr and not [m for m in MARKS if m in p.stderr] and not (pool / 'no3').exists()
write(CLAUDE_LOGIN, CLAUDE)
with away(S.codex_package):
    p = tool('mkrun.py', pool, 'no4', '--hold', '--config', json.dumps(dict(models='codex')), ok=False)
    assert 'Codex CLI is not found' in p.stderr and '`tools.codex_package`' in p.stderr and not (pool / 'no4').exists(), p.stderr
p = tool('mkrun.py', pool, 'no5', '--hold', '--config', json.dumps(dict(models='fable')), ok=False)      # a word that is no mode
assert '`models` must be one of' in p.stderr and not (pool / 'no5').exists(), p.stderr
# (a config whose older keys contradict its mode is refused by needs.refusals, tests/more/port_pm3_needs.py; the lines
# of pool/mkrun.py that ask it stand where the run's stamp is made, in the part of this work that writes the stamp)
assert needs.refusals(dict(models='codex', no_codex=True)) and needs.refusals(dict(models='claude', no_codex=False)) and not needs.refusals(dict(models='both', no_codex=True))

# ---------------------------------------------------------------- 4. homes are added
write(pool / 'cx' / siteconf.MADE, STAMP('codex'))
write(pool / 'cl' / siteconf.MADE, STAMP('claude'))
assert hold.run_mode(pool / 'cx') == 'codex' and hold.one_tool(pool / 'cl') == 'claude' and hold.run_mode(pool / 'plain') == 'both' and hold.one_tool(pool / 'plain') is None
with away(CLAUDE_LOGIN, S.claude):
    p = tool('morehomes.py', pool / 'cx', '--med', '2')
assert 'homes/med %d -> %d' % (CX, CX + 2) in p.stdout and (pool / 'cx/homes/.seed/auth.json').read_bytes() == b'{}' and marks(pool / 'cx') == set(), p.stdout
with away(CODEX_LOGIN):
    p = tool('morehomes.py', pool / 'cx', '--med', '2', ok=False)
    assert 'no homes were added (models: codex): the login of Codex CLI' in p.stderr and homes.left(pool / 'cx', 'med') == CX + 2, p.stderr
    p = tool('morehomes.py', pool / 'cl', '--med', '2')      # a run of Claude sessions: the Codex login is not read
assert not list((pool / 'cl').rglob('auth.json')) and marks(pool / 'cl') == set()
p = tool('morehomes.py', pool / 'plain', '--med', '2')
assert 'homes/med 3 -> 5' in p.stdout and rd(pool / 'plain/homes/.seed/auth.json') == BEFORE_CODEX, 'both tools: the seed is renewed as on 84f8122'
for i, text in enumerate(('{"models": "fable"}', 'no stamp {', '{"backend": "slurm"}')):      # a stamp that cannot be read: one sentence, nothing made
    tool('mkrun.py', pool, 'ur%d' % i, '--hi', '3', '--med', '3', '--hold')
    (pool / ('ur%d' % i) / siteconf.MADE).write_text(text)
    seed = (pool / ('ur%d' % i) / 'homes/.seed/auth.json').read_bytes()
    p = tool('morehomes.py', pool / ('ur%d' % i), '--med', '2', ok=False)
    assert p.stderr.strip().startswith('no homes were added: run ur%d: ' % i) and 'No task of it is started' in p.stderr and 'Traceback' not in p.stderr, p.stderr
    assert homes.left(pool / ('ur%d' % i), 'med') == 3 and (pool / ('ur%d' % i) / 'homes/.seed/auth.json').read_bytes() == seed
    assert not [m for m in MARKS if m in p.stdout + p.stderr]

# ---------------------------------------------------------------- 5. the copies that no session is using
bl = made / 'bl'
old = time.time() - 600


def plant(path, age=600.0, text=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text or json.dumps(ONE_CLAUDE if path.name == '.credentials.json' else ONE_CODEX))
    os.utime(path, (time.time() - age, time.time() - age))
    return path


def planted(r):
    """A run folder with a copy of a login in every place one can lie. Two of them belong to tasks a node holds."""
    files = dict(seed=plant(r / 'homes/.seed/auth.json'), made=plant(r / 'homes/.seed/made/hi-000001/auth.json'), prepared=plant(r / 'homes/hi/001/auth.json'),
                 done=plant(r / 's/a/home/auth.json'), busy=plant(r / 's/b/home/auth.json'), gpu=plant(r / 's/c/home/.credentials.json', age=1.0),
                 young=plant(r / 's/y/home/auth.json', age=1.0), replaced=plant(r / 's/d.old123/home/auth.json'), claude=plant(r / 's/e/home/.credentials.json'))
    (r / 'q/run').mkdir(parents=True, exist_ok=True)
    (r / 'q/run/c_b.json@nodeX-1').write_text('{}')          # a node holds the task b (its copy was written ten minutes ago) ...
    (r / 'q/run/g_c.json@nodeZ-2').write_text('{}')          # ... and another the GPU task c (its copy is a second old)
    (r / 'q/run/.take.nodeY.c_a.json').write_text('{}')      # (a task on its way back is not a task a node holds)
    (r / 'q/run/c_yy.json@nodeX-1').write_text('{}')         # (a task whose name only begins like y)
    return files


LEFT = ['claude', 'done', 'made', 'prepared', 'replaced', 'seed', 'young']      # what no session is using: a clock has no say (young: a second old)
blank = lambda fs: sorted(k for k, p in fs.items() if p.read_text() == '{}')      # noqa: E731
one, two = planted(bl / 'one'), planted(bl / 'two')
write(bl / 'one' / siteconf.MADE, STAMP('codex'))
listed = []
real_listdir = os.listdir
os.listdir = lambda *a: (listed.append(str(a[0]) if a else '.'), real_listdir(*a))[1]
assert hold.blank_left(bl / 'two') == 0 == hold.blank_left(bl / 'two', force=True) and blank(two) == [], 'a run with both tools is never touched'
assert not listed, 'a run with both tools: its folder was listed: %s' % listed
assert hold.blank_left(bl / 'one') == 7 and blank(one) == LEFT, blank(one)
os.listdir = real_listdir
assert rd(one['busy']) == ONE_CODEX and rd(one['gpu']) == ONE_CLAUDE, 'the homes of two tasks that nodes hold'
assert hold.blank_left(bl / 'one') == 0
assert hold.blank_left(bl / 'one', force=True) == 2 and blank(one) == sorted(one) and marks(bl / 'one') == set()
for i, text in enumerate(('{"models": "fable"}', 'no stamp {')):      # a stamp that cannot be read: never a run of both in silence
    bad = planted(bl / ('bad%d' % i))
    (bl / ('bad%d' % i) / siteconf.MADE).write_text(text)
    assert hold.one_tool(bl / ('bad%d' % i)) == hold.UNREAD and hold.blank_left(bl / ('bad%d' % i)) == 7 and blank(bad) == LEFT, (text, blank(bad))
    assert hold.unread(bl / ('bad%d' % i)).startswith('run bad%d: ' % i) and 'its copies of a login are blanked' in hold.unread(bl / ('bad%d' % i))
    try:
        hold.run_mode(bl / ('bad%d' % i))
        raise AssertionError('a stamp that cannot be read was given a mode')
    except ValueError:
        pass
    assert rd(bad['busy']) == ONE_CODEX and rd(bad['gpu']) == ONE_CLAUDE, 'the two copies of tasks that nodes hold: kept as in a run with one tool, not more'
    assert hold.blank_left(bl / ('bad%d' % i), force=True) == 2 and blank(bad) == sorted(bad) and marks(bl / ('bad%d' % i)) == set(), blank(bad)
assert {'bad0', 'bad1', 'one'} <= {p.name for p in hold.known()} and bl / 'two' not in hold.known(), hold.known()
# the pool: its runs with one tool. The homes of probes belong to the site: on a site of both nothing touches them
one, bad = planted(bl / 'one'), planted(bl / 'bad0')    # (both planted again: a run with one tool, and the run whose stamp cannot be read)
(bl / 'runs.txt').write_text('%s\n%s\n%s\n%s\n' % (bl / 'one', bl / 'two', bl / 'one', bl / 'bad0'))
probes = dict(old=plant(bl / 'holds/probe-codex-1/home/auth.json'), new=plant(bl / 'holds/probe-claude-2/home/.credentials.json', age=30.0))
assert hold.SITE.models_mode == 'both' and hold.site_tools() == hold.KINDS
assert hold.blank_pool(bl, runs=[]) == 0 == hold.blank_pool(bl, runs=[bl / 'two']) and blank(one) == [] == blank(bad)
assert hold.blank_pool(bl) == 14 and blank(probes) == [] and blank(two) == [] and blank(one) == LEFT == blank(bad), (blank(probes), blank(one), blank(bad))
p = tool('hold.py', bl, 'blank')
said = p.stdout.strip().split('\n')
assert said[0] == '0 login copies blanked (those that no session was using, in the runs with one model tool)', p.stdout
assert len(said) == 2 and said[1].startswith('run bad0: ') and 'is not the stamp of a run' in said[1], 'the run whose stamp cannot be read is named: %s' % p.stdout
p = tool('hold.py', bl, 'blank', 'all')
assert p.stdout.startswith('4 login copies blanked (every copy in the runs with one model tool)\n'), p.stdout
assert blank(probes) == [] and blank(one) == sorted(one) and blank(bad) == sorted(bad) and blank(two) == [] and marks(bl / 'one') == set() and marks(bl / 'bad0') == set()
assert tool('hold.py', bl, 'blank', 'some', ok=False).returncode != 0
p = tool('hold.py', bl, 'blank', env=ONE_SITE['codex'])      # a site with one tool: the home of a probe that a kill left, five minutes and more ago
assert p.stdout.startswith('1 login copy blanked (those that no session was using') and blank(probes) == ['old'], (p.stdout, blank(probes))
p = tool('hold.py', bl, 'blank', 'all', env=ONE_SITE['codex'])
assert p.stdout.startswith('1 login copy blanked (every copy') and blank(probes) == ['new', 'old'] and marks(bl / 'holds') == set(), (p.stdout, blank(probes))
plain = bl / 'plain-pool'
two2 = planted(plain / 'two')
(plain / 'runs.txt').write_text('%s\n' % (plain / 'two'))
pr = plant(plain / 'holds/probe-codex-1/home/auth.json')
assert hold.blank_pool(plain, force=True) == 0 and blank(two2) == [] and pr.read_text() != '{}', 'a pool of runs with both tools on a site of both is not touched'
assert tool('hold.py', plain, 'blank', 'all').stdout.strip() == '0 login copies blanked (every copy in the runs with one model tool)' and blank(two2) == []

# 5b. the name a copy has while it is put in place (session_login writes home/.auth.json.new, then renames it): a
# node killed between the two leaves the tokens there. It is blanked and counted like a copy, by the same rule
assert hold.LEFT == hold.LOGINS + ('.auth.json.new',)
two_bytes = lambda fs: sorted(k for k, f in fs.items() if os.path.getsize(f) == 2)      # noqa: E731  (blank, told by size: from here on no login-named file is opened to be looked at)
nw, nb = bl / 'nw', bl / 'nb'
left_new = dict(done=plant(nw / 's/a/home/.auth.json.new'), busy=plant(nw / 's/b/home/.auth.json.new'), both=plant(nb / 's/a/home/.auth.json.new'))
(nw / 'q/run').mkdir(parents=True)
(nw / 'q/run/c_b.json@nodeX-1').write_text('{}')         # a node holds the task b: it may be in the middle of that write
write(nw / siteconf.MADE, STAMP('codex'))
assert hold.logins_left(nw) == dict(seed=[0, 0], homes=[0, 0], held=[1, 1], sessions=[1, 1]), hold.logins_left(nw)
assert hold.blank_left(nw) == 1 and two_bytes(left_new) == ['done'], 'what no session is using; the one of a task a node holds is left'
assert hold.logins_left(nw) == dict(seed=[0, 0], homes=[0, 0], held=[1, 1], sessions=[1, 0])
assert hold.blank_left(nw, force=True) == 1 and two_bytes(left_new) == ['busy', 'done']
assert hold.blank_left(nb, force=True) == 0 and two_bytes(left_new) == ['busy', 'done'] and hold.logins_left(nb)['sessions'] == [1, 1], 'a run with both tools is never touched'
# ... and the homes of the pool's probes, which lie in no run: `logins` counts them in a line of their own
np_ = bl / 'np'
np_.mkdir()
(np_ / 'runs.txt').write_text('%s\n' % nw)
cut = plant(np_ / 'holds/probe-codex-9/home/auth.json', age=1.0)      # a probe that was killed a second ago
plant(np_ / 'holds/probe-claude-9/home/.credentials.json', text='{}')
assert hold.probes_left(np_) == [2, 2, 1] and hold.probes_left(nw) == [0, 0, 0]
said = tool('hold.py', np_, 'logins').stdout.strip().split('\n')
assert said == ['run nw (models: codex): seed 0, 0 not blank; homes for sessions to come 0, 0 not blank; sessions a node holds 1, 0 not blank; other sessions 1, 0 not blank',
                'probes (holds/probe-*/home): 2 homes, login-named files 2, 1 not blank',
                '4 login-named files in 1 run, 1 not blank (told by size: a blank one is 2 bytes; no file was opened; the files of the probes are among them)'], said
assert tool('hold.py', np_, 'blank', 'all').stdout.startswith('0 login copies blanked') and os.path.getsize(cut) > 2, 'a site of both: the homes of probes are not touched'
assert tool('hold.py', np_, 'blank', 'all', env=ONE_SITE['codex']).stdout.startswith('1 login copy blanked (every copy') and os.path.getsize(cut) == 2
assert tool('hold.py', np_, 'logins').stdout.strip().split('\n')[1:] == [
    'probes (holds/probe-*/home): 2 homes, login-named files 2, 0 not blank',
    '4 login-named files in 1 run, 0 not blank (told by size: a blank one is 2 bytes; no file was opened; the files of the probes are among them)']

# 5c. blanking opens no login to read. Copies lie in every place one can lie (planted(), the temporary name, the
# home of a probe); while they are blanked every open of a login-named file is seen, and each is for writing alone
how = []
sys.addaudithook(lambda e, a: how.append((str(a[0]), a[2])) if e == 'open' and len(a) > 2 and isinstance(a[0], (str, os.PathLike)) and str(a[0]).endswith(hold.LEFT) else None)
rw = planted(bl / 'rw')
rw.update(new=plant(bl / 'rw/s/a/home/.auth.json.new'), held_new=plant(bl / 'rw/s/b/home/.auth.json.new'), probe=plant(bl / 'holds/probe-codex-7/home/auth.json'),
          probe_new=plant(bl / 'holds/probe-codex-7/home/.auth.json.new'))
write(bl / 'rw' / siteconf.MADE, STAMP('claude'))
assert two_bytes(rw) == [] and len(how) == len(rw) and all(flags & os.O_ACCMODE == os.O_WRONLY for _, flags in how), 'the instrument does not see the copies being written: %s' % how
del how[:]
assert rw['done'].read_text() and len(how) == 1 and how[0][1] & os.O_ACCMODE == os.O_RDONLY, 'the instrument does not see a login-named file being opened to be read: %s' % how
del how[:]
hold.SITE = siteconf.Site(M / 'site.claude.json')        # (a site with one tool, for the homes of probes)
try:
    n = hold.blank_left(bl / 'rw') + hold.blank_pool(bl, runs=[bl / 'rw']) + hold.blank_pool(bl, force=True, runs=[bl / 'rw'])
finally:
    hold.SITE = S
assert n == len(rw) and two_bytes(rw) == sorted(rw), (n, len(rw), {k: os.path.getsize(f) for k, f in rw.items()})
assert len(how) == len(rw) and {name for name, _ in how} == {str(f) for f in rw.values()}, 'each copy is opened once, to be written: %s' % how
assert all(flags & os.O_ACCMODE == os.O_WRONLY for _, flags in how), 'a login-named file was opened to be read while copies were blanked: %s' % [x for x in how if x[1] & os.O_ACCMODE != os.O_WRONLY]
del how[:]
assert hold.logins_left(bl / 'rw') and hold.probes_left(bl) and not how, 'the count opened a login-named file: %s' % how

# ---------------------------------------------------------------- 6. the node agent
(root / 'runs.txt').write_text(str(run) + '\n')
homes.seed(run, b'{}', dict(hi=TOML, med=homes.TOML % ('made-codex-model', 'medium')), dict(hi=40, med=40))
DATA = tree / 'tests' / 'data' / 'pool'


def agent_head(pool):
    """The node agent's functions without its main loop (as tests/more/pool_hold.py loads it)."""
    old_argv = sys.argv
    sys.argv = ['agent.py', str(pool), '60']
    ns = {'__file__': str(c2vtree.find('agent.py', tree)), '__name__': 'agent_head'}
    exec(compile((c2vtree.find('agent.py', tree)).read_text().split('signal.signal(signal.SIGTERM')[0], str(c2vtree.find('agent.py', tree)), 'exec'), ns)
    sys.argv = old_argv
    return ns


ag = agent_head(root)
assert ag['HPOOL'] == root and ag['ME'] == 'nodeA-101' and not ag['FAKE']


def queued(name, kind='codex', home='hi', owner=None):
    """A session of this run that a node has just taken from the queue: (its folder, its claim, its task)."""
    d = lib.new_session(name, 'Build it', 'author', pool=home, warm=False, agents=False)
    lib.submit(name, d, kind=kind, ngpu=0, minutes=30)
    fn = 'c_%s.json' % name
    dst = run / 'q/run' / ('%s@%s' % (fn, owner or ag['ME']))
    os.rename(run / 'q/todo' / fn, dst)
    return d, dst, json.loads(dst.read_text())


def started(name, kind='codex', home='hi'):
    """Start it as the node does (agent.launch) and wait for the stand-in to end: (folder, key, what the stand-in said)."""
    d, dst, task = queued(name, kind, home)
    key = (str(run), name)
    ag['launch'](key, task, dst.name, [], run)
    assert ag['running'][key]['proc'].wait(timeout=60) == 0, (d / 'log/stderr.txt').read_text()[-800:]
    return d, key, json.loads((d / 'log/events.jsonl').read_text().strip().split('\n')[-1])


class Ended:
    pid = 0

    def __init__(self, rc):
        self.rc = rc

    def poll(self):
        return self.rc


def ended(name, events, rc, age=5.0, tokens_only=True, kind='codex'):
    """A session of this node that has just ended with these events, its home holding the copy it was started with."""
    d, dst, task = queued(name, kind, 'hi' if kind == 'codex' else None)
    if kind == 'codex':
        assert hold.session_login(d / 'home', tokens_only=tokens_only)
    else:
        tool('mkchome.py', d / 'home', *(['--tokens-only'] if tokens_only else []))
    shutil.copyfile(DATA / events, d / 'log/events.jsonl') if (d / 'log').is_dir() else None
    t = time.time()
    key = (str(run), name)
    ag['running'][key] = dict(proc=Ended(rc), task=task, gpus=[], start=t - age, first=t - age, file=dst.name, fh=[],
                              claim_stat=dst.stat(), run=run, work=d / 'inputs', previous=None, tries=0, retry_at=None, suffix='', topups=0, passes=[])
    return d, key


todo = lambda: sorted(os.listdir(run / 'q/todo'))    # noqa: E731
copy = lambda d: (d / 'home/auth.json').read_text()  # noqa: E731
BOX = str(c2vtree.find('box.sh', tree))
argvs = []                                           # the command line of every session this process starts
real_popen = subprocess.Popen


class Popen(real_popen):
    def __init__(self, argv, *a, **kw):
        argvs.append([str(x) for x in argv])
        real_popen.__init__(self, argv, *a, **kw)


subprocess.Popen = Popen
n_sessions = lambda: sum(1 for a in argvs if a[:1] == ['timeout'])      # noqa: E731


def box_argv(d):
    """The command line of the sandbox script in the last start: after `timeout -k 10 SECONDS`."""
    a = argvs[-1]
    assert a[:3] == ['timeout', '-k', '10'] and a[4] == BOX, a[:6]
    return a[4:]


# 6a. both tools (no stamp): as on v0.1.0
assert hold.one_tool(run) is None
d, key, said = started('b1')
assert rd(d / 'home/auth.json') == BEFORE_CODEX and (d / 'home/config.toml').read_text() == TOML, 'both tools: the copy of 84f8122, config.toml untouched'
assert box_argv(d)[1:4] == [str(ag['running'][key]['work']), str(d / 'home'), str(d / 'cache')] and not [x for x in argvs[-1] if x.startswith('--tools')], \
    'both tools: the command line of the sandbox is not the one of 84f8122: %s' % argvs[-1][:9]
assert B + '/.codex' in said['dst'] and B + '/.claude' in said['dst'] and B + '/codex' in said['dst'] and B + '/bin/claude' in said['dst'], said['dst']
assert set(CLAUDE_VARS) <= set(said['env']) and said['cmd'][0] == 'codex' and 'BOX_TOOLS' not in said['env']
assert not [v for v in said['env'] if v in PAID] and 'sk-made-up-key' not in said['values'], 'a session sees a variable of the caller'
ag['reap']()
assert copy(d) == '{}' and lib.read_json(run / 'q/done/b1.json')['rc'] == 0 and key not in ag['running'], 'after a result the copy is blanked, as before'

# 6b. a run of Codex sessions
write(run / siteconf.MADE, STAMP('codex'))
assert hold.one_tool(run) is None and hold.run_mode(run) == 'both', 'the stamp of a run folder is read once in a process and kept'
forget()
assert hold.one_tool(run) == 'codex' and hold.run_mode(run) == 'codex' and hold.SITE.models_mode == 'both', 'the mode is the stamp, not the site'
d, key, said = started('s1')
assert rd(d / 'home/auth.json') == ONE_CODEX and (d / 'home/config.toml').read_text() == hold.FORCED + TOML and mode(d / 'home/auth.json') == 0o600
assert box_argv(d)[1:5] == ['--tools=codex', str(ag['running'][key]['work']), str(d / 'home'), str(d / 'cache')] and argvs[-1].count('--tools=codex') == 1, argvs[-1][:9]
assert B + '/.codex' in said['dst'] and B + '/codex' in said['dst'], said['dst']
assert not [x for x in said['dst'] if x.startswith(B + '/.claude') or x == B + '/bin/claude'], 'the sandbox of a Codex run shows something of Claude Code: %s' % said['dst']
assert not [v for v in said['env'] if v in PAID + CLAUDE_VARS + ['BOX_TOOLS']] and 'sk-made-up-key' not in said['values'], said['env']
assert said['cmd'][0] == 'codex'
ag['reap']()
assert copy(d) == '{}' and lib.read_json(run / 'q/done/s1.json')['rc'] == 0
dc, dst, task = queued('c1', kind='claude', home=None)      # a Claude session in this run: it does not start, and no login is copied for it
if task['kind'] != 'claude':                        # (where this branch is joined with the seam, the scheduler's side has made it a Codex session already:
    task = dict(task, kind='claude')                #  the task the node must refuse is then written by hand, as a file that got into the queue some other way)
    dst.write_text(json.dumps(task))
try:
    ag['launch']((str(run), 'c1'), task, dst.name, [], run)
    raise AssertionError('a Claude session was started in a run made with models codex')
except RuntimeError as e:
    assert 'a claude session in a run made with models: codex: it is not started' in str(e), e
assert not (dc / 'home/.credentials.json').exists() and (str(run), 'c1') not in ag['running']
dst.unlink()
n_started = n_sessions()
for i, gone in enumerate((None, dict(OPENAI_API_KEY='sk-made-up-key'), dict(tokens=dict(access_token='', refresh_token='MADE-UP-REFRESH')))):
    dn, dst, task = queued('n%d' % i)                # no login of a subscription at the start: the session does not start
    if gone is None:
        os.rename(CODEX_LOGIN, str(CODEX_LOGIN) + '.away')
    else:
        write(CODEX_LOGIN, gone)
    try:
        ag['launch']((str(run), 'n%d' % i), task, dst.name, [], run)
        raise AssertionError('a Codex session was started without the login of a subscription (%s)' % i)
    except hold.NoLogin as e:
        assert e.kind == 'codex' and str(e) == 'no login of a subscription for Codex CLI', e
    assert copy(dn) == '{}' and (str(run), 'n%d' % i) not in ag['running'] and n_sessions() == n_started, 'a session was started'
    dst.unlink()
    if gone is None:
        os.rename(str(CODEX_LOGIN) + '.away', CODEX_LOGIN)
write(CODEX_LOGIN, CODEX)
# it waits for its next try: the copy is blanked for the time between
d, key = ended('r0', 'codex_hung.jsonl', 124)
assert rd(d / 'home/auth.json') == ONE_CODEX
ag['reap']()
assert ag['running'][key]['proc'] is None and ag['running'][key]['retry_at'] > time.time() and copy(d) == '{}', 'a session that waits for its next try keeps no login'
ag['running'].pop(key)
os.unlink(run / 'q/run' / ('c_r0.json@' + ag['ME']))
# the account says no: the session goes back into the queue and its copy is blanked
time.sleep(1.1)
d, key = ended('w0', 'codex_refused.jsonl', 1)
ag['reap']()
assert 'c_w0.json' in todo() and not (run / 'q/done/w0.json').exists() and key not in ag['running'] and copy(d) == '{}', 'a session that was sent back keeps no login'
assert hold.held(root) == {'codex'}
# a node that was killed: the task it held is taken back by another node, and the copy it left is blanked then
d, dst, task = queued('o1', owner='gone-9')
assert hold.session_login(d / 'home', tokens_only=True)
os.utime(dst, (old, old))
assert hold.blank_pool(root) == 0 and rd(d / 'home/auth.json') == ONE_CODEX, 'while the claim stands the home is left alone'
ag['orphans']()
assert 'c_o1.json' in todo() and not dst.exists() and copy(d) == '{}', 'the copy a killed node left is blanked when its task is taken back'
# what no session is using, when a node starts or ends
x = plant(run / 's/x9/home/auth.json', age=1.0)
assert ag['left_logins']([]) is True and x.read_text() != '{}'
assert run in hold.known() and ag['left_logins'](hold.known()) is True      # (what a node does when it ends; when it starts: the runs it has read)
assert x.read_text() == '{}' and marks(run) == set(), marks(run)
assert hold.close_hold(root, 'codex', 'by-hand')

# 6c. the same endings in a run with both tools: the copy stays where v0.1.0 left it
(run / siteconf.MADE).unlink()
forget()
assert hold.one_tool(run) is None and hold.known() == []
d, key = ended('r1', 'codex_hung.jsonl', 124, tokens_only=False)
ag['reap']()
assert ag['running'][key]['proc'] is None and rd(d / 'home/auth.json') == BEFORE_CODEX, 'both tools: a session that waits for its next try keeps its copy'
ag['running'].pop(key)
os.unlink(run / 'q/run' / ('c_r1.json@' + ag['ME']))
time.sleep(1.1)
d, key = ended('w1', 'codex_refused.jsonl', 1, tokens_only=False)
ag['reap']()
assert 'c_w1.json' in todo() and rd(d / 'home/auth.json') == BEFORE_CODEX and not (run / hold.GIVEN).read_text().count('"w1"'), 'both tools: a send-back as on 84f8122'
d, dst, task = queued('o2', owner='gone-9')
assert hold.session_login(d / 'home')
os.utime(dst, (old, old))
ag['orphans']()
assert 'c_o2.json' in todo() and rd(d / 'home/auth.json') == BEFORE_CODEX
ag['left_logins']([run])
ag['left_logins'](hold.known())
assert rd(d / 'home/auth.json') == BEFORE_CODEX, 'both tools: nothing is swept'
assert hold.close_hold(root, 'codex', 'by-hand')
for fn in todo():                                    # (the queue is emptied for what follows)
    os.unlink(run / 'q/todo' / fn)
for name in ('r1', 'w1', 'o2'):          # (the copies v0.1.0 leaves: taken away here, for the count at the end)
    (run / 's' / name / 'home/auth.json').write_text('{}')

# 6d. a run of Claude sessions
write(run / siteconf.MADE, STAMP('claude'))
forget()
d, key, said = started('k1', kind='claude', home=None)
assert rd(d / 'home/.credentials.json') == ONE_CLAUDE and mode(d / 'home/.credentials.json') == 0o600 and not (d / 'home/auth.json').exists()
assert box_argv(d)[1:5] == ['--tools=claude', str(ag['running'][key]['work']), str(d / 'home'), str(d / 'cache')] and argvs[-1].count('--tools=claude') == 1, argvs[-1][:9]
assert B + '/.claude' in said['dst'] and B + '/bin/claude' in said['dst'], said['dst']
assert not [x for x in said['dst'] if x.startswith(B + '/.codex') or x == B + '/codex'], 'the sandbox of a Claude run shows something of the Codex CLI: %s' % said['dst']
assert not [v for v in said['env'] if v in PAID + ['BOX_TOOLS']] and 'sk-made-up-key' not in said['values'] and 'CLAUDE_CONFIG_DIR' in said['env'], said['env']
assert said['cmd'][0] == 'claude' and 'codex' not in ' '.join(x for x in said['values'] if x.startswith('/'))
ag['reap']()
assert (d / 'home/.credentials.json').read_text() == '{}', 'after the session the copy is blanked'
ag['running'].pop(key, None)
dx, dst, task = queued('x1', home=None)              # a Codex session in this run does not start
if task['kind'] != 'codex':                         # (joined with the seam, the scheduler's side has made it a Claude session already: written by hand, as above)
    task = dict(task, kind='codex')
    dst.write_text(json.dumps(task))
try:
    ag['launch']((str(run), 'x1'), task, dst.name, [], run)
    raise AssertionError('a Codex session was started in a run made with models claude')
except RuntimeError as e:
    assert 'a codex session in a run made with models: claude: it is not started' in str(e), e
dst.unlink()
n_started = n_sessions()
for i, gone in enumerate((None, dict(claudeAiOauth=dict(accessToken='', expiresAt=(NOW + 300 * 60) * 1000), mcpOAuth=dict(other='MADE-UP-OTHER')))):
    dn, dst, task = queued('m%d' % i, kind='claude', home=None)      # no login of a subscription for Claude Code: no session
    if gone is None:
        os.rename(CLAUDE_LOGIN, str(CLAUDE_LOGIN) + '.away')
    else:
        write(CLAUDE_LOGIN, gone)
    try:
        ag['launch']((str(run), 'm%d' % i), task, dst.name, [], run)
        raise AssertionError('a Claude session was started without the login of a subscription (%s)' % i)
    except hold.NoLogin as e:
        assert e.kind == 'claude' and str(e) == 'no login of a subscription for Claude Code', e
    assert not (dn / 'home/.credentials.json').exists() and n_sessions() == n_started, 'a session was started'
    dst.unlink()
    if gone is None:
        os.rename(str(CLAUDE_LOGIN) + '.away', CLAUDE_LOGIN)
write(CLAUDE_LOGIN, CLAUDE)
# the Claude account says no, and a Claude session waits for its next try: no copy stays in its home
time.sleep(1.1)
d, key = ended('kw', 'claude_refused.jsonl', 1, kind='claude')
assert rd(d / 'home/.credentials.json') == ONE_CLAUDE
ag['reap']()
assert 'c_kw.json' in todo() and key not in ag['running'] and (d / 'home/.credentials.json').read_text() == '{}', 'a Claude session that was sent back keeps no login'
assert hold.held(root) == {'claude'} and hold.close_hold(root, 'claude', 'by-hand')
CUT = made / 'claude_cut.jsonl'                      # a Claude session that ended before its first answer (made up: the first line of a recorded one)
CUT.write_text((DATA / 'claude_refused.jsonl').read_text().split('\n')[0] + '\n')
d, key = ended('kr', CUT, 124, kind='claude')
assert rd(d / 'home/.credentials.json') == ONE_CLAUDE
ag['reap']()
assert ag['running'][key]['proc'] is None and (d / 'home/.credentials.json').read_text() == '{}', 'a Claude session that waits for its next try keeps no login'
ag['running'].pop(key)
for p in list((run / 'q/run').iterdir()) + list((run / 'q/todo').iterdir()):
    p.unlink()
assert marks(run) == set(), marks(run)
subprocess.Popen = real_popen

# 6e. real node agents with stand-in sessions: a node that stops, in a run with one tool and in a run with both; a node that is killed
ENV = dict(os.environ, PILOT_FAKE='1', PILOT_TEST_GPUS='0', PILOT_NO_HOST='1', STANDIN_SLEEP='40')


def node(name, session, tokens_only, sig, left=None, late=None, again=False):
    """A real agent takes the stand-in session `session`; the session's home is given a copy as a real start gives
    it; the agent gets the signal. Returns the session's folder when the agent is gone. left: a copy of a login
    that a killed node left in the run before this one started, and what it must hold when this node has taken
    its first task (a node looks for such copies once, before it takes anything). late: where a copy is put that
    a killed node leaves while this one runs, after that look. again: the task is held a second time when the
    signal comes (the claim of another node, as when the task is taken again at once)."""
    d = lib.new_session(session, 'Build it', 'author', pool='hi', warm=False, agents=False)
    lib.submit(session, d, kind='codex', ngpu=0, minutes=30)
    proc = subprocess.Popen([sys.executable, '-B', str(c2vtree.find('agent.py', tree)), str(root), '60'], env=dict(ENV, PILOT_NODE_NAME=name),
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    claim = run / 'q/run' / ('c_%s.json@%s' % (session, name))
    limit = time.time() + 60
    while not claim.exists() and time.time() < limit and proc.poll() is None:
        time.sleep(0.2)
    assert claim.exists(), 'the agent %s did not take %s (rc %s)\n%s' % (name, session, proc.poll(), ''.join(p.read_text()[-1500:] for p in (root / 'log').glob('*%s*' % name)))
    if left is not None:
        assert proc.poll() is None and left[0].read_text() == left[1], \
            'a node that starts: the copy a killed node left holds %s (the look at the start of a node)' % left[0].read_text()[:30]
    if late is not None:
        plant(late, age=1.0)
    time.sleep(1.0)                                  # (the stand-in session is running)
    assert hold.session_login(d / 'home', tokens_only=tokens_only)
    if again:
        (run / 'q/run' / ('c_%s.json@nodeG-9' % session)).write_text(claim.read_text())
    proc.send_signal(sig)
    proc.wait(timeout=60)
    return d, claim


write(run / siteconf.MADE, STAMP('codex'))             # (each node below is a process of its own: it reads the stamp as it finds it)
forget()                                               # (and this process, which makes the sessions, plays a scheduler started after the stamp was written)
d, claim = node('nodeS-1', 'z1', True, signal.SIGTERM, left=(plant(run / 's/w3/home/auth.json', age=1.0), '{}'))
assert todo() == ['c_z1.json'] and not claim.exists() and copy(d) == '{}', 'a node that stops takes the login out of the homes of its sessions (%s)' % copy(d)[:40]
os.unlink(run / 'q/todo/c_z1.json')
(run / siteconf.MADE).unlink()
forget()
w3 = plant(run / 's/w3/home/auth.json', age=1.0)
d, claim = node('nodeS-2', 'z2', False, signal.SIGTERM, left=(w3, json.dumps(ONE_CODEX)))
assert todo() == ['c_z2.json'] and not claim.exists() and rd(d / 'home/auth.json') == BEFORE_CODEX, 'both tools: a node that stops leaves the copy, as on 84f8122'
assert rd(w3) == ONE_CODEX, 'both tools: a node looked for copies when it started or ended'
w3.write_text('{}')
os.unlink(run / 'q/todo/c_z2.json')
(d / 'home/auth.json').write_text('{}')
write(run / siteconf.MADE, STAMP('codex'))
forget()
# After a stop, counted as a person can count on a real pool: by the SIZE of the login-named files and nothing else
# (a blank one is `{}`, two bytes). The count opens none of them (hold.logins_left, `hold.py POOL logins`).
tool('hold.py', root, 'blank', 'all')                # (what the parts above left in this folder: they played several runs in it)
spare = [homes.take(run, 'med'), homes.write_home(run / 'homes/med/001', b'{}', TOML)]      # homes for sessions to come: one made from the seed, one prepared
size = lambda d: os.path.getsize(Path(d) / 'auth.json')      # noqa: E731  (from here on this test, too, tells a blank copy by its size)
opened = []
sys.addaudithook(lambda e, a: opened.append(str(a[0])) if e == 'open' and a and str(a[0]).endswith(hold.LOGINS) else None)
d4, claim4 = node('nodeS-4', 'z4', True, signal.SIGTERM)      # a session that was open when its node was stopped
assert opened, 'the instrument does not see a login-named file being opened'
del opened[:]
left = hold.logins_left(run)
assert not opened, 'the count opened a login-named file: %s' % opened
assert left['seed'] == [1, 0] and left['homes'] == [2, 0] and left['sessions'][0] >= 5 and size(d4 / 'home') == 2 and [size(h) for h in spare] == [2, 2], left
assert [v[1] for v in left.values()] == [0, 0, 0, 0] and left['held'] == [0, 0], 'after a stop a login-named file of a run with one tool is not blank: %s' % left
os.unlink(run / 'q/todo/c_z4.json')
plant(spare[1] / 'auth.json')                        # (a home for a session to come that is not blank is seen in its place)
assert hold.logins_left(run) == dict(left, homes=[2, 1]), hold.logins_left(run)
(spare[1] / 'auth.json').write_text('{}')
d, claim = node('nodeS-3', 'z3', True, signal.SIGKILL)      # a session that was cut: its node was killed (a break, a power loss)
assert claim.exists() and size(d / 'home') > 2, 'a node that is killed blanks nothing'
del opened[:]
cut = hold.logins_left(run)
assert cut == dict(left, held=[1, 1]) and not opened, 'after a kill: the one copy of the session that was cut, and no other: %s' % cut
p = tool('hold.py', root, 'logins')
said = p.stdout.strip().split('\n')
assert said == ['run %s (models: codex): seed %d, 0 not blank; homes for sessions to come %d, 0 not blank; sessions a node holds 1, 1 not blank; other sessions %d, 0 not blank' % (
    run.name, left['seed'][0], left['homes'][0], left['sessions'][0]),
    'probes (holds/probe-*/home): 0 homes, login-named files 0, 0 not blank',      # (this pool asked its account by stand-in probes alone: they make no home)
    '%d login-named files in 1 run, 1 not blank (told by size: a blank one is 2 bytes; no file was opened; the files of the probes are among them)' % (sum(v[0] for v in cut.values()))], said
assert hold.probes_left(root) == [0, 0, 0] and not opened, (hold.probes_left(root), opened)
assert tool('hold.py', root, 'blank').stdout.startswith('0 login copies blanked') and size(d / 'home') > 2, 'its claim stands: left alone'
assert hold.logins_left(run) == cut and not opened
p = tool('hold.py', root, 'blank', 'all')
assert p.stdout.startswith('1 login copy blanked (every copy') and size(d / 'home') == 2, p.stdout
assert hold.logins_left(run) == dict(left, held=[1, 0]), 'after `blank all` on the stopped pool: %s' % hold.logins_left(run)
assert tool('hold.py', root, 'logins').stdout.strip().endswith(', 0 not blank (told by size: a blank one is 2 bytes; no file was opened; the files of the probes are among them)')
subprocess.run(['pkill', '-f', str(M / 'made-tools' / 'bwrap')], capture_output=True)      # (the stand-in session the killed node left)
claim.unlink()                                       # (the claim of the node that was killed: its copy is blank by now)

# 6f. A node that stops blanks in two places, and neither is the other's spare. Each is held alone here: take one
# away and one of these two fails (both away: the stop above fails).
# The blank at the stop: the task is held again when the signal comes, so the node's last look leaves that home
# alone (blank_left: the copy of a task a node holds). The login has left the home all the same.
d5, claim5 = node('nodeS-5', 'z5', True, signal.SIGTERM, again=True)
again5 = run / 'q/run/c_z5.json@nodeG-9'
assert todo() == ['c_z5.json'] and not claim5.exists() and again5.exists(), (todo(), os.listdir(run / 'q/run'))
assert size(d5 / 'home') == 2, 'a node that stops: the login is out of the home when the task goes back to the queue, not only at the last look'
again5.unlink()
os.unlink(run / 'q/todo/c_z5.json')
# The last look: a copy that a killed node left while this node ran. The look at the start is over, the blank at the
# stop takes the homes of this node's own sessions: only the look at the end finds it.
w6 = run / 's/w6/home/auth.json'
d6, claim6 = node('nodeS-6', 'z6', True, signal.SIGTERM, late=w6)
assert todo() == ['c_z6.json'] and not claim6.exists() and size(d6 / 'home') == 2
assert os.path.getsize(w6) == 2, 'a node that ends: what a killed node left while it ran is blanked by its last look'
os.unlink(run / 'q/todo/c_z6.json')

shutil.rmtree(made, ignore_errors=True)
print('port_pm3_login ok: the copies of 84f8122 for a run with both tools, and its sandbox command line; for a run with one tool the kept fields '
      'alone, `{}` in the seed, the login given at a start through the sandbox of that tool (--tools= first) and blanked after a result, a send-back, '
      'a retry, a node that stops (its blank at the stop and its last look, each alone) and a task taken back from a killed node; no start without '
      'the login of a subscription; what no session is using is told by the claims, not by a clock; what a kill leaves is blanked by `hold.py POOL '
      'blank all`, the name a copy has while it is put in place among it; no login is opened to be read when copies are blanked; the homes of '
      'probes are counted; a stamp that cannot be read is said; mkchome.py takes the word on its command line and reads no variable for it; no '
      'session saw one of %d variables of the caller' % len(PAID))
