# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The lines of v0.1.0 that the one-tool modes changed, each held to what it did: a run of both tools on a site of
both gets the command lines, the copies and the records of before. And the default path asks the file system
for nothing new.

Everything here is made up: the site file (tests/more/_site_made.py), the two login files (their marks say so),
bubblewrap (a stand-in) and the sessions (this test answers in their place: no process of a model tool is started,
and the probe's "session" is a function of this test). No real login is read.

Four lines of the reference were changed: the definition of a function and its one call, and the two lines that
start node/mkchome.py; every other line of the work is an added line. Where a call of the reference had to carry
one more thing for a run with one tool, the reference's lines stand as they were and an added line or an added
branch carries it. For each such place: what it gives without a mode, what with one, and that the two are alike
apart from the one thing.
  node/hold.py   def session_login(home, tokens_only=False)       part 1    (changed: a definition)
  node/agent.py  launch(): session_login(..., tokens_only=...)    part 3    (changed: its call)
  node/hold.py   probe(): node/mkchome.py                         part 2    (changed: the word --tokens-only joins its command line on a site with one tool)
  node/agent.py  launch(): node/mkchome.py                        part 3    (changed: the same word in a run with one tool)
  node/agent.py  after_session(): the stand-in refusal of Claude  part 4    an added branch after the reference's
  usage.py       the --out file                                    tests/more/port_pm3_usage.py    added lines after the write
  drivers/proofrun.py  the command line of the sandbox            part 5    an added branch before the reference's `else`

1. hold.session_login(home): the whole file with the refresh token blanked, config.toml untouched; the same
   with tokens_only=False.
2. hold.probe() with a real-shaped start (no stand-in pool). On a site of both: the command line of mkchome.py
   has the five words of v0.1.0 and the call its two keywords (no environment is made for it), and the copy is
   the whole one also when the shell holds C2V_TOKENS_ONLY (a name of an earlier commit: no program reads it);
   the sandbox script is followed by the three folders, no `--tools=`; the Codex home
   holds the whole copy and the config.toml of before; nothing is recorded but the one line of probes.log. On a
   site with one tool: `--tools=KIND` first, the tokens of the subscription alone, the forced line, the same five
   words for mkchome.py and the sixth, `--tokens-only`, with the same two keywords; the record login_seen.json holds names, classes and counts and no value of a login,
   also when the CLI wrote a field of its own into the copy; the other tool is not asked; without the login of a
   subscription nothing is made or started. After every probe the copy is `{}`.
3. agent.launch() in a run of both: session_login is called for the whole copy (the keyword is False, also
   when the shell holds C2V_TOKENS_ONLY, SITE_MODELS, BOX_TOOLS and SITE_BACKEND), mkchome.py with the five
   words and the keywords of v0.1.0 (no environment is made for it; the whole copy, whatever the shell holds),
   the sandbox without `--tools=`. In a run with one tool: tokens_only, the same five words and `--tokens-only`
   as the sixth, the same keywords, `--tools=`.
4. agent.after_session() for a Claude session of a stand-in pool: nothing of the events is read, as on v0.1.0,
   with or without POOL/fake_refuse.claude in a run of both, and without it in a run of Claude sessions; in a
   run of Claude sessions with the flag the words of the stand-in are held against hold.refused and the result
   says a refusal, an error and one line about a limit. A real node (no stand-in) reads a real result as before.
5. drivers/proofrun.py: the sandbox of a proof run gets `--tools=` for a run whose stamp names one tool, and the
   command line of before for a run without a stamp or with the stamp of both; the two branches give the same
   command line apart from that word, the same environment and the same time limit, with and without a `kit`;
   a stamp that cannot be read ends it with one sentence before anything is made.
6. The default path. For a run of both tools, after the first look at its folder, none of the new functions asks
   the file system for anything (an instrument counts every open, stat, listing and start of a process; it is
   shown first that it sees the one look at RUN/stamp.json of a new folder). hold.session_login without the
   keyword makes the three calls of v0.1.0's function and no other, and writes its bytes.
A message of this file that names a commit by its id names the tree its expectation was measured on: the internal id of the tree the public v0.1.0 was made from, which does not resolve in this repository."""
import base64
import inspect
import json
import os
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

made = Path(tempfile.mkdtemp(prefix='port_pm3_lines-')).resolve()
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
assert str(CODEX_LOGIN).startswith(str(made)) and str(CLAUDE_LOGIN).startswith(str(made)), 'the logins this test would read are not the made-up ones'
write(CODEX_LOGIN, CODEX)
write(CLAUDE_LOGIN, CLAUDE)
hold.CLAUDE_LOGIN = CLAUDE_LOGIN
rd = lambda p: json.loads(Path(p).read_text())         # noqa: E731
STAMP = lambda m: dict(backend='slurm', models=m)      # noqa: E731  (what mkrun.py writes into RUN/stamp.json for a run with one tool)
ONE = {}
for m in siteconf.TOOLS:                               # the same made-up site with one model tool
    (M / ('site.%s.json' % m)).write_text(json.dumps(dict(site, models=dict(site['models'], mode=m)), indent=1))
    ONE[m] = siteconf.Site(M / ('site.%s.json' % m))
BOTH = hold.SITE
assert BOTH.models_mode == 'both'
BOX = str(c2vtree.find('box.sh', tree))
MKCHOME = str(c2vtree.find('mkchome.py', tree))
TOML = homes.TOML % ('made-codex-model', 'high')


def forget():
    """A new process begins: what this one kept of the stamps is dropped."""
    hold._one.clear()
    for mod, name in (('siteconf', '_made'), ('onemodel', '_made'), ('lib', '_MADE')):
        getattr(sys.modules.get(mod), name, {}).clear()
    hold._cache.clear()


# ---------------------------------------------------------------- 1. hold.session_login
assert str(inspect.signature(hold.session_login)) == '(home, tokens_only=False)'
for i, kw in enumerate(({}, dict(tokens_only=False))):
    h = homes.write_home(made / ('h%d' % i), b'{}', TOML)
    assert hold.session_login(h, **kw) is True
    assert rd(h / 'auth.json') == BEFORE_CODEX and (h / 'config.toml').read_text() == TOML, 'the copy of 84f8122: %s' % kw
h = homes.write_home(made / 'h-one', b'{}', TOML)
assert hold.session_login(h, tokens_only=True) and rd(h / 'auth.json') == ONE_CODEX and (h / 'config.toml').read_text() == hold.FORCED + TOML

# ---------------------------------------------------------------- 2. hold.probe
real_run = subprocess.run
calls = []
CONFIG = 'model = "%s"\nmodel_reasoning_effort = "low"\napproval_policy = "never"\nsandbox_mode = "danger-full-access"\n\n' \
         '[projects."%s/work"]\ntrust_level = "trusted"\n' % (S.codex_model, B)
RATE = dict(primary=dict(used_percent=1.0, window_minutes=300), secondary=dict(used_percent=2.0, window_minutes=10080))


def answer(argv, **kw):
    """In place of subprocess.run for hold.probe: mkchome.py runs as it is; the session is answered here, after a
    look at what it was given."""
    argv = [str(x) for x in argv]
    if MKCHOME in argv:
        calls.append(dict(argv=argv, kw=dict(kw)))
        return real_run(argv, **kw)
    home = Path(argv[argv.index(BOX) + (2 if argv[argv.index(BOX) + 1].startswith('--tools=') else 1) + 1])
    codex = 'codex' in argv
    name = 'auth.json' if codex else '.credentials.json'
    calls.append(dict(argv=argv, copy=rd(home / name), size=(home / name).stat().st_size, toml=(home / 'config.toml').read_text() if codex else None, input=kw.get('input'),
                      env=sorted(k for k in kw['env'] if k.startswith('BOX_'))))
    if codex:
        kw['stdout'].write('{"type":"thread.started","thread_id":"made-up"}\n{"type":"turn.completed","usage":{}}\n')
        rec = home / 'sessions/2026/12/24/rollout-made-up.jsonl'      # the record a Codex session keeps in its home
        rec.parent.mkdir(parents=True)
        rec.write_text('\n'.join(json.dumps(x) for x in (
            dict(type='session_meta', payload=dict(id='made-up')),
            dict(type='event_msg', payload=dict(type='token_count', rate_limits=RATE)),
            dict(type='event_msg', payload=dict(type='token_count', info=dict(a=1), rate_limits=RATE)))) + '\n')
        (home / name).write_text(json.dumps(dict(rd(home / name), written_by_the_cli='MADE-UP-OTHER', **{str(home / 'MADE-UP-OTHER'): 1,
                                                 jwt(dict(sub='x'), 'MADE-UP-OTHER'): 2})))      # the CLI writes fields of its own: a name, a path, a token
    else:
        kw['stdout'].write('{"type":"system","subtype":"init","apiKeySource":"none","model":"made-up"}\n'
                           '{"type":"result","subtype":"success","is_error":false,"result":"OK"}\n')
    kw['stdout'].flush()
    return subprocess.CompletedProcess(argv, 0)


def probed(pool, kind):
    """One probe: (its answer, the calls it made, its folder or None, the lines it added to probes.log)."""
    log = pool / 'holds' / 'probes.log'
    n0 = len(log.read_text().split('\n')) - 1 if log.exists() else 0
    before = set(pool.glob('holds/probe-*'))
    calls.clear()
    subprocess.run = answer
    try:
        res = hold.probe(pool, kind)
    finally:
        subprocess.run = real_run
    new = sorted(set(pool.glob('holds/probe-*')) - before)
    assert len(new) <= 1
    return res, list(calls), new[0] if new else None, (log.read_text().split('\n')[n0:-1] if log.exists() else [])


pp = made / 'probe-pool'
pp.mkdir()
SESSION = dict(codex=['codex', 'exec', '--dangerously-bypass-approvals-and-sandbox', '--skip-git-repo-check', '-C', B + '/work', '--json', '-'],
               claude=['claude', '-p', '--model', S.claude_model, '--no-session-persistence', '--dangerously-skip-permissions', '--output-format', 'stream-json',
                       '--verbose', '--tools', 'Read'])
ASK = 'Reply with the single word OK and nothing else.'
PY = S.blender_py if os.path.exists(S.blender_py) else sys.executable
# a site of both: as on v0.1.0
res, got, d, said = probed(pp, 'codex')
assert res == 'ok' and len(got) == 1, (res, got)
assert got[0]['argv'] == ['timeout', '-k', '10', '240', BOX, str(d / 'work'), str(d / 'home'), str(d / 'cache')] + SESSION['codex'], got[0]['argv']
assert got[0]['copy'] == BEFORE_CODEX and got[0]['toml'] == CONFIG and got[0]['input'] == ASK and got[0]['env'] == [], 'a site of both: the home of the probe of 84f8122'
assert (d / 'home/auth.json').read_text() == '{}' and not (d / 'log/login_seen.json').exists()
assert len(said) == 1 and said[0].endswith(' codex ok'), said
time.sleep(1.1)                                        # (a probe's folder is named by the second)
res, got, d, said = probed(pp, 'claude')
assert res == 'ok' and len(got) == 2, (res, got)
OLD_NAME = 'C2V_TOKENS_ONLY'                           # the variable of an earlier commit: no program of the tree reads it or sets it
assert OLD_NAME not in os.environ and not hasattr(hold, 'ONLY') and not hasattr(hold, 'copy_env')
for prog in sorted(p for g in ('.', 'tools') + tuple(c2vtree.GROUPS) for ext in ('*.py', '*.sh') for p in (tree / g).glob(ext)) + [tree / 'docs' / 'CONFIG.md']:
    assert OLD_NAME not in prog.read_text(), '%s names %s' % (prog.name, OLD_NAME)
KW = dict(capture_output=True, text=True)              # the keywords of the call of v0.1.0: the child gets this process's environment as it is
for planted in (False, True):                          # (the second time the shell of the node holds the old name: it says nothing)
    if planted:
        time.sleep(1.1)
        os.environ[OLD_NAME] = '1'
        res, got, d, said = probed(pp, 'claude')
        del os.environ[OLD_NAME]
    assert res == 'ok' and len(got) == 2, (res, got)
    assert got[0]['argv'] == [PY, MKCHOME, str(d / 'home'), '--min-minutes', '5'], got[0]['argv']
    assert got[0]['kw'] == KW, 'the call of mkchome.py on a site of both is not the call of 84f8122: %s' % sorted(got[0]['kw'])
    assert got[1]['argv'] == ['timeout', '-k', '10', '240', BOX, str(d / 'work'), str(d / 'home'), str(d / 'cache')] + SESSION['claude'], got[1]['argv']
    assert got[1]['copy'] == BEFORE_CLAUDE and got[1]['input'] == ASK and (d / 'home/.credentials.json').read_text() == '{}' and not (d / 'log/login_seen.json').exists()
    assert len(said) == 1 and said[0].endswith(' claude ok'), said
# a site with the Codex CLI alone
time.sleep(1.1)
hold.SITE = ONE['codex']
res, got, d, said = probed(pp, 'codex')
assert res == 'ok' and len(got) == 1, (res, got)
assert got[0]['argv'] == ['timeout', '-k', '10', '240', BOX, '--tools=codex', str(d / 'work'), str(d / 'home'), str(d / 'cache')] + SESSION['codex'], got[0]['argv']
assert got[0]['copy'] == ONE_CODEX and got[0]['toml'] == hold.FORCED + CONFIG and got[0]['input'] == ASK and got[0]['env'] == []
assert (d / 'home/auth.json').read_text() == '{}', 'the copy of the probe was not blanked'
seen = rd(d / 'log/login_seen.json')
for home, kind, which in ((made / 'h0', 'codex', 'whole'), (made / 'h-one', 'codex', 'tokens'), (pp, 'codex', 'none'), (d, 'codex', 'none')):
    assert hold.which_copy(home if home != d else d / 'home', kind) == which, (home, which)      # (told by the names in the home, not by a mode)
(made / 'h-two').mkdir()
(made / 'h-two' / 'auth.json').write_text(json.dumps(dict(ONE_CODEX, OPENAI_API_KEY='sk-made-up-key')))
assert hold.which_copy(made / 'h-two', 'codex') == 'whole', 'a copy with a stored key is not the narrow one'
for cred, which in ((BEFORE_CLAUDE, 'whole'), (ONE_CLAUDE, 'tokens'), (dict(ONE_CLAUDE, mcpOAuth={}), 'whole'), ({}, 'none')):
    (made / 'h-two' / '.credentials.json').write_text(json.dumps(cred))
    assert hold.which_copy(made / 'h-two', 'claude') == which, (cred, which)
assert seen == dict(kind='codex', copy='tokens', bytes=got[0]['size'], forced=True, events={'thread.started': 1, 'turn.completed': 1},
                    fields={'OPENAI_API_KEY': 'null', 'last_refresh': 'string', 'tokens': 'object', 'written_by_the_cli': 'string',
                            'other (%d characters)' % len(str(d / 'home' / 'MADE-UP-OTHER')): 'number', 'other (%d characters)' % len(jwt(dict(sub='x'), 'MADE-UP-OTHER')): 'number'},
                    token_fields=dict(id_token='string', access_token='string', account_id='string', refresh_token='empty'),
                    record=dict(files=1, lines=3, rate_limit_lines=2, rate_limit_keys=['primary', 'secondary'])), seen
assert len(said) == 2 and said[0].endswith(' codex ok') and ' codex login seen: {' in said[1] and json.loads(said[1].split(' login seen: ')[1]) == seen, said
for text in ((d / 'log/login_seen.json').read_text(), '\n'.join(said)):
    assert not [m for m in MARKS if m in text] and 'made-account-id' not in text and 'eyJ' not in text, 'the record of a probe holds a value of the login: %s' % text
    assert str(made) not in text and '/' not in text.replace('2026/', ''), 'the record of a probe holds a path: %s' % text
res, got, d, said = probed(pp, 'claude')
assert res == 'not asked: this site has no claude sessions (`models.mode`: codex)' and got == [] and d is None and said == [], (res, got, said)
os.rename(CODEX_LOGIN, str(CODEX_LOGIN) + '.away')
res, got, d, said = probed(pp, 'codex')
assert res == 'unclear: no login of a subscription for Codex CLI on this machine' and got == [] and d is None and said == [], (res, got, d, said)
os.rename(str(CODEX_LOGIN) + '.away', CODEX_LOGIN)
# a site with Claude Code alone
time.sleep(1.1)
hold.SITE = ONE['claude']
res, got, d, said = probed(pp, 'claude')
assert res == 'ok' and len(got) == 2, (res, got)
assert got[0]['argv'] == [PY, MKCHOME, str(d / 'home'), '--min-minutes', '5', '--tokens-only'], got[0]['argv']      # (the words of a site of both and one more ...)
assert got[0]['kw'] == KW, '... with the keywords of a site of both: %s' % sorted(got[0]['kw'])
assert got[1]['argv'] == ['timeout', '-k', '10', '240', BOX, '--tools=claude', str(d / 'work'), str(d / 'home'), str(d / 'cache')] + SESSION['claude'], got[1]['argv']
assert got[1]['copy'] == ONE_CLAUDE and (d / 'home/.credentials.json').read_text() == '{}'
seen = rd(d / 'log/login_seen.json')
assert got[1]['size'] > 20 and got[0].get('size') is None
assert seen == dict(kind='claude', copy='tokens', bytes=got[1]['size'], events={'system': 1, 'result': 1}, api_key_source=['none'], fields=dict(claudeAiOauth='object'),
                    token_fields=dict(accessToken='string', expiresAt='number', scopes='list', subscriptionType='string', refreshToken='empty')), seen
assert len(said) == 2 and not [m for m in MARKS if m in (d / 'log/login_seen.json').read_text() + '\n'.join(said)]
res, got, d, said = probed(pp, 'codex')
assert res == 'not asked: this site has no codex sessions (`models.mode`: claude)' and got == [] and d is None and said == []
hold.SITE = BOTH

# ---------------------------------------------------------------- 3. agent.launch
(root / 'runs.txt').write_text(str(run) + '\n')
homes.seed(run, b'{}', dict(hi=TOML, med=homes.TOML % ('made-codex-model', 'medium')), dict(hi=40, med=40))


def agent_head(fake=''):
    old_argv, sys.argv = sys.argv, ['agent.py', str(root), '60']
    old_fake = os.environ.pop('PILOT_FAKE', None)
    if fake:
        os.environ['PILOT_FAKE'] = fake
    src = c2vtree.find('agent.py', tree)
    ns = {'__file__': str(src), '__name__': 'agent_head'}
    exec(compile(src.read_text().split('signal.signal(signal.SIGTERM')[0], str(src), 'exec'), ns)
    sys.argv = old_argv
    os.environ.pop('PILOT_FAKE', None)
    if old_fake:
        os.environ['PILOT_FAKE'] = old_fake
    return ns


ag = agent_head()
assert ag['HPOOL'] == root and not ag['FAKE']
argvs, envs, kws, logins = [], [], [], []
real_popen, real_login = subprocess.Popen, hold.session_login


class Popen(real_popen):
    def __init__(self, argv, *a, **kw):
        argvs.append([str(x) for x in argv])
        envs.append(kw.get('env'))
        kws.append(sorted(kw))
        real_popen.__init__(self, argv, *a, **kw)


def session_login(home, *a, **kw):
    logins.append((a, kw))
    return real_login(home, *a, **kw)


def started(name, kind):
    """Start it as the node does (agent.launch): (its folder, its work copy, the command lines of that start)."""
    d = lib.new_session(name, 'Build it', 'author', pool='hi' if kind == 'codex' else None, warm=False, agents=False)
    lib.submit(name, d, kind=kind, ngpu=0, minutes=30)
    fn = 'c_%s.json' % name
    dst = run / 'q/run' / ('%s@%s' % (fn, ag['ME']))
    os.rename(run / 'q/todo' / fn, dst)
    key = (str(run), name)
    del argvs[:], envs[:], kws[:], logins[:]
    subprocess.Popen, hold.session_login = Popen, session_login
    try:
        ag['launch'](key, json.loads(dst.read_text()), dst.name, [], run)
    finally:
        subprocess.Popen, hold.session_login = real_popen, real_login
    r = ag['running'].pop(key)
    r['proc'].wait(timeout=60)
    for f in r['fh']:
        f.close()
    dst.unlink()
    return d, r['work'], list(argvs)


assert hold.one_tool(run) is None
d, work, a = started('b1', 'codex')
assert logins == [((), dict(tokens_only=False))] and rd(d / 'home/auth.json') == BEFORE_CODEX and (d / 'home/config.toml').read_text() == TOML, logins
assert len(a) == 1 and a[0][:3] == ['timeout', '-k', '10'] and a[0][4:9] == [BOX, str(work), str(d / 'home'), str(d / 'cache'), 'codex'], a
d, work, a = started('b2', 'claude')
assert logins == [] and len(a) == 2 and a[0][:4] == [ag['PY'], MKCHOME, str(d / 'home'), '--min-minutes'] and len(a[0]) == 5 and float(a[0][4]) >= 5, a[0]
RUN_KW = ['stderr', 'stdout', 'text']                  # what subprocess.run hands on of `capture_output=True, text=True`, the keywords of v0.1.0
assert envs[0] is None and kws[0] == RUN_KW, 'the call of mkchome.py in a run of both is not the call of 84f8122: %s' % kws[0]
assert a[1][4:9] == [BOX, str(work), str(d / 'home'), str(d / 'cache'), 'claude'] and rd(d / 'home/.credentials.json') == BEFORE_CLAUDE, a[1][:10]
assert not [x for one in a for x in one if x.startswith('--tools') or x == '--tokens-only']
both_words = [x.replace(str(d), 'SESSION') for x in a[0][:4]]
os.environ[OLD_NAME] = '1'                             # the shell of the node holds the old name: the words, the keywords and the copy of before
d, work, a = started('b3', 'claude')
del os.environ[OLD_NAME]
assert len(a) == 2 and len(a[0]) == 5 and envs[0] is None and kws[0] == RUN_KW and rd(d / 'home/.credentials.json') == BEFORE_CLAUDE, (a[0], kws[0])
PLANTED = {OLD_NAME: '1', 'SITE_MODELS': 'codex', 'BOX_TOOLS': 'codex', 'SITE_BACKEND': 'local'}
os.environ.update(PLANTED)                             # the same for the Codex copy: the keyword is never true in a run without a stamp
d, work, a = started('b4', 'codex')
for k in PLANTED:
    del os.environ[k]
assert logins == [((), dict(tokens_only=False))] and rd(d / 'home/auth.json') == BEFORE_CODEX and (d / 'home/config.toml').read_text() == TOML, \
    'a run without a stamp, a shell that holds %s: the call of 84f8122 and its copy: %s' % (sorted(PLANTED), logins)
assert len(a) == 1 and a[0][4:9] == [BOX, str(work), str(d / 'home'), str(d / 'cache'), 'codex'], a
write(run / siteconf.MADE, STAMP('codex'))
forget()
d, work, a = started('s1', 'codex')
assert logins == [((), dict(tokens_only=True))] and rd(d / 'home/auth.json') == ONE_CODEX and (d / 'home/config.toml').read_text() == hold.FORCED + TOML
assert len(a) == 1 and a[0][4:10] == [BOX, '--tools=codex', str(work), str(d / 'home'), str(d / 'cache'), 'codex'], a
write(run / siteconf.MADE, STAMP('claude'))
forget()
d, work, a = started('s2', 'claude')
assert len(a) == 2 and a[0][:4] == [ag['PY'], MKCHOME, str(d / 'home'), '--min-minutes'] and len(a[0]) == 6 and float(a[0][4]) >= 5 and a[0][5] == '--tokens-only', a[0]
assert [x.replace(str(d), 'SESSION') for x in a[0][:4]] == both_words and envs[0] is None and kws[0] == RUN_KW, 'the words of a run of both and one more, the same keywords'
assert a[1][4:10] == [BOX, '--tools=claude', str(work), str(d / 'home'), str(d / 'cache'), 'claude'] and rd(d / 'home/.credentials.json') == ONE_CLAUDE, a[1][:10]
(run / siteconf.MADE).unlink()
forget()

# ---------------------------------------------------------------- 4. agent.after_session, a Claude session
DATA = tree / 'tests' / 'data' / 'pool'
d = lib.new_session('r1', 'Judge it', 'author', pool=None, warm=False, agents=False)
(d / 'log').mkdir(parents=True, exist_ok=True)
(d / 'log' / 'events.jsonl').write_text((DATA / 'claude_refused.jsonl').read_text())
(d / 'inputs').mkdir(exist_ok=True)
r = dict(task=dict(name='r1', kind='claude', dir=str(d)), suffix='', work=d / 'inputs', run=run)
real = ag['after_session'](r)
assert real.get('refused') == "You've hit your usage limit." and real.get('is_error') is True and 'usage' in real, 'a real node reads the refusal: %s' % real
write(run / siteconf.MADE, STAMP('claude'))
forget()
(root / 'fake_refuse.claude').write_text('')
assert ag['after_session'](r) == real, 'a real node, a run of Claude sessions, the flag of the stand-in pools in the pool: the result of before'
(root / 'fake_refuse.claude').unlink()
(run / siteconf.MADE).unlink()
forget()
fake = agent_head('1')
assert fake['FAKE'] == '1' and fake['HPOOL'] == root
assert fake['after_session'](r) == {}, 'a stand-in pool: nothing of the events is read, as on 84f8122'
(root / 'fake_refuse.claude').write_text('')
assert fake['after_session'](r) == {}, 'a run of both: the flag of the one-tool modes has no say'
assert fake['command'](dict(kind='claude'), d, d / 'inputs')[0][0] == BOX and fake['command'](dict(kind='codex'), d, d / 'inputs')[0][0] == BOX
SAID = fake['FAKE_REFUSED']
assert hold.refused(SAID) and ag['LIMIT'].search(SAID), 'the words of the stand-in are no refusal for the pool: %r' % SAID
for m, read in (('claude', True), ('codex', False)):
    write(run / siteconf.MADE, STAMP(m))
    forget()
    got = fake['after_session'](r)
    assert got == (dict(is_error=True, refused=hold.refused(SAID), limit_lines=1) if read else {}), (m, got)
(root / 'fake_refuse.claude').unlink()
write(run / siteconf.MADE, STAMP('claude'))
forget()
assert fake['after_session'](r) == {}, 'a run of Claude sessions without the flag'
(run / siteconf.MADE).unlink()
forget()

# ---------------------------------------------------------------- 5. drivers/proofrun.py
import proofrun  # noqa: E402

boxed, how = [], []


def proof(name, stamp, kit=None):
    """proofrun.main for a made-up run, up to its sandbox: (its return value, the command line it gave the sandbox)."""
    r = made / 'proofs' / name
    (r / 'hand').mkdir(parents=True)
    (r / 'hand' / 'contracts.json').write_text('{}')
    if kit:
        (r / 'config.json').write_text(json.dumps(dict(kit=kit)))
    if stamp is not None:
        (r / siteconf.MADE).write_text(stamp if isinstance(stamp, str) else json.dumps(stamp))
    del boxed[:], how[:]
    saved = proofrun.plan, proofrun.stage_work, proofrun.gather, subprocess.run
    proofrun.plan = lambda *a, **kw: (dict(data='made-up'), [('/made-up/medium', 'medium')])
    proofrun.stage_work = lambda work, *a, **kw: (work / 'out').mkdir(parents=True)
    proofrun.gather = lambda *a, **kw: None
    subprocess.run = lambda argv, **kw: (boxed.append([str(x) for x in argv]), how.append(dict(kw)), subprocess.CompletedProcess(argv, 0))[2]
    try:
        rc = proofrun.main([str(r)])
    finally:
        proofrun.plan, proofrun.stage_work, proofrun.gather, subprocess.run = saved
    return rc, list(boxed), r


alike = {}
for name, stamp, tools in (('none', None, []), ('both', dict(backend='local', models='both'), []), ('codex', STAMP('codex'), ['--tools=codex']),
                           ('claude', STAMP('claude'), ['--tools=claude'])):
    rc, a, r = proof(name, stamp)
    assert rc == 1 and len(a) == 1, (name, rc, a)       # (1: this test's proof makes no report)
    work = Path(a[0][1 + len(tools)])
    assert a[0][:1 + len(tools)] == [BOX] + tools and work.name == 'work' and str(work).startswith(str(r / 'proof')), (name, a[0][:6])
    assert a[0][2 + len(tools):6 + len(tools)] == [str(work.parent / 'box' / 'home'), str(work.parent / 'box' / 'cache'), 'bash', '-c'] and len(a[0]) == 7 + len(tools), (name, a[0])
    assert not tools or a[0].count(tools[0]) == 1
    for kit in (None, '/made-up/kit'):                  # the branch of a run with one tool and the reference's: alike apart from the one word
        rc, a, r = proof(name + ('-kit' if kit else '-again'), stamp, kit)
        work = Path(a[0][1 + len(tools)])
        words = [x.replace(str(work.parent), 'SCRATCH') for x in a[0] if x not in tools]
        env = dict(how[0]['env'])
        rest = (words, sorted(how[0]), how[0]['timeout'], env.pop('BOX_RO'), env.pop('CUDA_VISIBLE_DEVICES'), env.pop('BOX_KIT', None),
                env == {k: v for k, v in os.environ.items() if k not in ('BOX_RO', 'CUDA_VISIBLE_DEVICES', 'BOX_KIT')})
        assert rest[3:] == ('/made-up/medium:medium', '-1', kit, True), (name, rest[3:])
        alike.setdefault(kit, rest)
        assert rest == alike[kit], 'the proof run of %s and of a run without a stamp differ in more than `--tools=`: %s, %s' % (name, rest, alike[kit])
rc, a, r = proof('bad', '{"backend": "slurm", "models": "fable"}')
assert rc == 2 and a == [] and not (r / 'proof').exists(), 'a stamp that cannot be read: %s %s' % (rc, a)

# ---------------------------------------------------------------- 6. the default path asks the file system for nothing new
SEEN, WATCH = [], [False]
EVENTS = ('open', 'os.listdir', 'os.scandir', 'glob.glob', 'pathlib.Path.glob', 'pathlib.Path.rglob', 'subprocess.Popen', 'os.mkdir', 'os.rename', 'os.remove')


def hook(event, args):
    if WATCH[0] and event in EVENTS:
        SEEN.append((event, str(args[0])[:300] if args else ''))


sys.addaudithook(hook)
real_stat, real_lstat = os.stat, os.lstat
os.stat = lambda p, *a, **kw: (SEEN.append(('os.stat', str(p))) if WATCH[0] else None, real_stat(p, *a, **kw))[1]
os.lstat = lambda p, *a, **kw: (SEEN.append(('os.lstat', str(p))) if WATCH[0] else None, real_lstat(p, *a, **kw))[1]


def watched(f, *a, **kw):
    """Call it; (what it returned, what it asked the file system for)."""
    del SEEN[:]
    WATCH[0] = True
    try:
        out = f(*a, **kw)
    finally:
        WATCH[0] = False
    return out, list(SEEN)


new = made / 'new-run'
(new / 'q/run').mkdir(parents=True)
(new / 's/x/home').mkdir(parents=True)
(new / 's/x/home/auth.json').write_text(json.dumps(ONE_CODEX))
(new / hold.GIVEN).write_text('{"task": "x", "kind": "codex", "born": 1, "start": 1, "end": 2}\n')
out, first = watched(hold.one_tool, new)
assert out is None and first and len(first) <= 2 and all(p == str(new / siteconf.MADE) for e, p in first), \
    'the instrument does not see the one look at a new run folder (Python %s): %s' % (sys.version.split()[0], first)
task = dict(name='x', kind='codex', born=time.time() - 600, minutes=30, grace=30)
now = time.time()
for what, f, args, want in (
        ('hold.one_tool', hold.one_tool, (new,), None), ('hold.run_mode', hold.run_mode, (new,), 'both'),
        ('hold.given', hold.given, (new, 'codex', 1, now), []), ('hold.given for the scene', hold.given, (new, None, 1, now), []),
        ('hold.give', hold.give, (root, new, task, now - 100, now), 0.0), ('hold.blank_left', hold.blank_left, (new,), 0),
        ('hold.blank_left, all', hold.blank_left, (new, True), 0), ('hold.blank_pool', hold.blank_pool, (root, False, [new]), 0),
        ('hold.blank_pool, no run', hold.blank_pool, (root, True, []), 0), ('hold.site_tools', hold.site_tools, (), hold.KINDS),
        ('hold.known', hold.known, (), []), ('agent.unread_stamp', ag['unread_stamp'], (new,), False),
        ('agent.left_logins', ag['left_logins'], ([new],), True), ('agent.left_logins at the end', ag['left_logins'], (hold.known(),), True)):
    out, asked = watched(f, *args)
    assert out == want and asked == [], '%s on a run of both: it returned %r and asked the file system for %s' % (what, out, asked)
assert rd(new / 's/x/home/auth.json') == ONE_CODEX, 'a run of both was touched'
# hold.session_login without the keyword: the calls of v0.1.0's function and no other (the login is read, the new
# file is written, it is put in place), and the bytes of v0.1.0's copy
h = homes.write_home(made / 'h-calls', b'{}', TOML)
out, asked = watched(hold.session_login, h)
assert out is True and asked == [('open', str(CODEX_LOGIN)), ('open', str(h / '.auth.json.new')), ('os.rename', str(h / '.auth.json.new'))], asked
assert rd(h / 'auth.json') == BEFORE_CODEX and (h / 'config.toml').read_text() == TOML and sorted(os.listdir(h)) == ['auth.json', 'config.toml'], sorted(os.listdir(h))
real_given, n_given = hold.given, []


def given(*a):
    out, asked = watched(real_given, *a)
    n_given.append(asked)
    return out


hold.given = given
hold.shift(root, 'codex', 1.0, run=new)
hold.given = real_given
assert n_given == [[]], 'the line of rule R in hold.shift, on a run of both: %s' % n_given
os.stat, os.lstat = real_stat, real_lstat

subprocess.run(['pkill', '-f', str(M / 'made-tools' / 'bwrap')], capture_output=True)
shutil.rmtree(made, ignore_errors=True)
print('port_pm3_lines ok: a run of both tools gets the copies, the command lines and the environments of 84f8122 (session_login, the probe, '
      'the start of a session, the proof run), whatever the shell holds; with one tool: the tokens alone, `--tools=` first, the same words '
      'apart from that, the probe\'s record without a value of a login; the stand-in refusal of Claude counts only with its flag in a run of '
      'Claude sessions; a run of both asks the file system for nothing after the first look')
