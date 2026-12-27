# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""What a run needs of the model tools goes by its models mode (common/needs.py, siteconf.unused_keys).

Every site file and every login file here is made up, in a fresh folder: no real login is read and no model
session is started.

1. The site file. With `models.mode` `codex` the three keys of Claude Code may be left out (`tools.claude`,
   `logins.claude`, `models.claude`), with `claude` the three of the Codex CLI; the site then answers '' for them,
   also when the file still names them (a placeholder there is not even looked at). The keys of the tool the site
   does have stay required. Without the key, and with `both`, all six are required as before.
2. needs.of(): the tools, site keys, programs, logins and models of a mode; the mode of a run is the one of its
   config, and a run that asks for a tool its site does not have is refused.
3. needs.program(): found where the site file says, or a sentence that says what is wrong.
4. needs.login(): there, logged in to a subscription, how long it lasts, whether that is enough; a login that is
   an API key is no login; a file that is missing, is no JSON or holds no login says so. Nothing it returns holds
   a token or a part of one.
5. needs.missing(): only the tools of the mode are looked at. In `codex` a machine with nothing of Claude Code
   lacks nothing, and the reverse; in `both` everything of both tools is asked for.
6. needs.codex_copy(), needs.claude_copy(): the tokens of the subscription with the refresh token blanked, no
   stored API key and no other entry of the file.
7. needs.refusals(): a config whose mode and whose older keys contradict each other (`no_codex`, `authors`; also
   inside `scene_cfg` and `graphic_cfg`) is named in one sentence that holds both keys; what agrees, `both`,
   `hero_second` and `fable: false` pass.
8. Nothing chosen = as before. For a site file without the new keys (the made-up one, the same with `models.mode`
   "both", and the site file in force when this test runs, if it has none of them) `siteconf.py sh` and
   `siteconf.py check` print what the programs of v0.1.0 printed: the text is written out here from the site
   file, line by line, and compared byte for byte.
9. Added later. needs.login(tool, need=MINUTES) and needs.missing(..., need=):
   `enough` is asked with the caller's number (five hours, as before a start on one machine). The kind of a login
   comes from the file alone: with ANTHROPIC_API_KEY, OPENAI_API_KEY and CODEX_API_KEY set in this process the
   answers are the same, needs.shell_keys() names the variables (never a value) and needs.shell_note() is the one
   line of the check. needs.refusals(): `review_effort` with a word that a Codex session does not take is
   refused in `codex`, and is of no concern in `claude` and `both`. The table of the words (needs.CODEX_EFFORTS:
   the CLI version and the model they were read for) is pinned here; needs.effort_notes() says in one line each
   that a word was never started with, and that the site names another Codex model than the table's.
10. Added with the third commit. The copies keep a list of fields (needs.CODEX_KEPT, needs.CLAUDE_KEPT, pinned
   here) and nothing else: a field planted inside `tokens` and inside `claudeAiOauth`, as a vendor might add
   one, is left out. needs.EXTRA_USAGE is the one sentence about paid extra usage at the vendor.
11. Added with the fourth commit.
   needs.refusals(): a config that a run hands on (a key that ends in `_cfg`) is held to the run's mode at any
   depth, and its key is said with its whole path; a `models` there that names another mode is refused also in
   a run of both, which is refused nothing else. A key whose value is a seat's name (needs.SEAT_KEYS) is refused
   when it names the other tool and that is not the seat's default; the default written out, and the tool of
   the run, pass; `plan_readers` by entry; `closure_seat` and `plan_readers` have the default the run's `fable`
   gives. The names of needs.SEAT_KEYS are taken from the table of docs/CONFIG.md (a row whose default names a
   tool, or whose meaning names one and says who sits), each default is read where the tree defines it, and in a
   tree whose common/lib.py has SEAT_KEYS, CLAUDE_KEYS and CODEX_KEYS the tables are held equal.
   needs.no_effect(): the keys that do nothing in a mode, with their paths.
   needs.LASTS against the programs that own the two numbers (node/homes.py, tools/launch.sh).
   needs.PAID names three more variables; needs.ELSEWHERE is not in the notice of the shell.
   needs.login(): `stored_key` for a subscription login that also holds an API key, by the field's name alone.
   needs.notes(): the two facts of the mode `claude` on a site whose sandbox program is a file of the Codex
   package; nothing for `codex` and `both`.
   needs.hidden(), needs.hidden_roots(): held against the folders node/box.sh really hides (its command line
   for a made-up site, with the stand-in bubblewrap).
12. Added after an independent review (its findings N1 and N2).
   In a config handed on, the default of `closure_seat` and of `plan_readers` goes by the `fable` of the scene
   that gets the config: the one the config names; for `graphic_cfg` without one, the one of the `scene_cfg`
   beside it; else on. Never the film's: a film does not hand its `fable` on (the lines of drivers/film.py,
   common/lib.py and sched.py that say so are held here by their text). The independent review's eight films, each with what it must
   say; what each scene really has is put together here as film.py does it and agrees with the table.
   The sentence about a seat names the two tools the right way round: no session of the OTHER tool is started,
   the seat is sat by the tool of the RUN; two sentences are written out whole.
   A `models`: null in a config handed on names no mode and is not refused. A message of this file that names a commit by its id names the tree its expectation was measured on: the internal id of the tree the public v0.1.0 was made from, which does not resolve in this repository."""
import ast
import base64
import hashlib
import json
import os
import re
import shlex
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
import needs  # noqa: E402
import _site_made  # noqa: E402

IN_FORCE = os.environ.get('C2V_SITE') or str(tree / 'site.json')      # the site file of this test run, before any made-up one is put in force
tmp = Path(tempfile.mkdtemp(prefix='port_pm3_needs-'))
NOW = time.time()
SECRETS = ['MADE-UP-ACCESS', 'MADE-UP-REFRESH', 'MADE-UP-ID', 'sk-made-up-key', 'MADE-UP-CLAUDE-ACCESS', 'MADE-UP-CLAUDE-REFRESH', 'MADE-UP-OTHER-SERVICE']


def jwt(claims, mark):
    """A made-up token of the shape header.claims.signature; `mark` is in its signature so that a leak is seen."""
    b = lambda o: base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip('=')
    return '%s.%s.%s' % (b(dict(alg='none')), b(claims), mark)


def codex_login(hours=24.0, key=None, tokens=True):
    auth = dict(OPENAI_API_KEY=key, last_refresh='2026-01-01T00:00:00Z', made_up_extra='MADE-UP-OTHER-SERVICE')
    if tokens:
        auth['tokens'] = dict(id_token=jwt(dict(sub='made-up-subject'), 'MADE-UP-ID'),
                              access_token=jwt({'exp': NOW + hours * 3600, 'https://api.openai.com/auth': dict(chatgpt_plan_type='made-plan')}, 'MADE-UP-ACCESS'),
                              refresh_token='MADE-UP-REFRESH', account_id='made-account-id')
    return auth


def claude_login(minutes=300.0):
    return dict(claudeAiOauth=dict(accessToken='MADE-UP-CLAUDE-ACCESS', refreshToken='MADE-UP-CLAUDE-REFRESH', expiresAt=(NOW + minutes * 60) * 1000,
                                   refreshTokenExpiresAt=(NOW + 9e6) * 1000, scopes=['made:scope'], subscriptionType='made-max'),
                mcpOAuth=dict(other='MADE-UP-OTHER-SERVICE'))


def site_file(name, mode=None, drop=(), change=None):
    """A made-up site in its own folder, with `models.mode` and without the keys in `drop`. (path, folder)"""
    d = tmp / name
    p, site = _site_made.write(d, siteconf.KINDS)
    if mode is not None:
        site['models']['mode'] = mode
    for key in drop:
        group, _, k = key.partition('.')
        del site[group][k]
    if change:
        change(site)
    p.write_text(json.dumps(site, indent=1))
    return p, d


def use(p):
    os.environ[siteconf.ENV] = str(p)
    return siteconf.site()


def refused(p, *words):
    try:
        siteconf.read(p)
    except siteconf.SiteError as e:
        for w in words:
            assert w in str(e), (w, str(e)[:400])
        return str(e)
    raise AssertionError('%s was accepted' % p)


def clean(obj, what):
    text = json.dumps(obj, default=str)
    for s in SECRETS:
        assert s not in text, '%s holds a part of a login: %s' % (what, s)


# ---------------------------------------------------------------- 1. the site file
CODEX, CLAUDE = siteconf.TOOL_KEYS['codex'], siteconf.TOOL_KEYS['claude']
assert siteconf.TOOLS == ('codex', 'claude') and set(CODEX) | set(CLAUDE) <= set(siteconf.KEYS)
assert siteconf.unused_keys('codex') == CLAUDE and siteconf.unused_keys('claude') == CODEX
assert siteconf.unused_keys('both') == () and siteconf.unused_keys(None) == () and siteconf.unused_keys(['codex']) == ()
for mode, gone, kept in (('codex', CLAUDE, CODEX), ('claude', CODEX, CLAUDE)):
    p, d = site_file('one-' + mode, mode, drop=gone)
    s = use(p)
    assert s.models_mode == mode and all(s.flat[k] == '' for k in gone) and all(s.flat[k] for k in kept), (mode, s.flat)
    if mode == 'codex':
        assert (s.claude, s.claude_login, s.claude_model) == ('', '', '') and s.codex_package and s.codex_login and s.codex_model
    else:
        assert (s.codex_package, s.codex_login, s.codex_model) == ('', '', '') and s.claude and s.claude_login and s.claude_model
    sh = subprocess.run([sys.executable, str(tree / 'siteconf.py'), 'sh'], capture_output=True, text=True, env=dict(os.environ))
    assert sh.returncode == 0 and 'SITE_MODELS=%s\n' % mode in sh.stdout, sh.stdout + sh.stderr
    assert ("SITE_CLAUDE=''" in sh.stdout) == (mode == 'codex') and ("SITE_CODEX_PKG=''" in sh.stdout) == (mode == 'claude'), sh.stdout
    # the file may still name the other tool: what it says is not read, not even a placeholder
    full, _ = site_file('full-' + mode, mode, change=lambda site, gone=gone: [site[k.partition('.')[0]].__setitem__(k.partition('.')[2], '<made-up placeholder>') for k in gone])
    assert all(siteconf.read(full)[k] == '' for k in gone)
    for k in kept:                                  # the tool the site has: every key of it is asked for
        short, _ = site_file('short-%s-%s' % (mode, k.replace('.', '-')), mode, drop=gone + (k,))
        refused(short, '`%s` is missing' % k)
for mode in (None, 'both'):                         # no choice, or the choice `both`: all six, as before
    for k in CODEX + CLAUDE:
        short, _ = site_file('both-%s-%s' % (mode, k.replace('.', '-')), mode, drop=(k,))
        refused(short, '`%s` is missing' % k)
refused(site_file('bad-mode', 'neither')[0], '`models.mode` must be one of')

# ---------------------------------------------------------------- 2. what a mode needs
both_p, both_d = site_file('both', None)
s = use(both_p)
n = needs.of('both')
assert n['tools'] == ('codex', 'claude') and n['unused'] == () and n['keys'] == CODEX + CLAUDE and needs.of() == n == needs.of(None, {}), n
assert n['programs'] == dict(codex=s.codex_package, claude=s.claude) and n['logins'] == dict(codex=s.codex_login, claude=s.claude_login)
assert n['models'] == dict(codex='made-codex-model', claude='made-claude-model') and n['lasts'] == dict(codex=480.0, claude=60.0)
for mode, other in (('codex', 'claude'), ('claude', 'codex')):
    n = needs.of(None, dict(models=mode))           # a run may use less than its site has
    assert n == needs.of(mode) and n['mode'] == mode and n['tools'] == (mode,) and n['unused'] == (other,) and n['keys'] == siteconf.TOOL_KEYS[mode], n
    assert list(n['programs']) == list(n['logins']) == list(n['models']) == list(n['lasts']) == [mode], n
    assert needs.tools(mode) == (mode,)
assert needs.tools('both') == ('codex', 'claude')
for bad in ('fable', None, ''):
    try:
        needs.tools(bad)
        raise AssertionError('accepted the mode %r' % (bad,))
    except ValueError:
        pass
one_p, one_d = site_file('codex-site', 'codex', drop=CLAUDE)
use(one_p)
assert needs.of()['tools'] == ('codex',) and needs.of(None, dict(models='codex'))['mode'] == 'codex'
for more in ('both', 'claude'):                     # ... and never more
    try:
        needs.of(None, dict(models=more))
        raise AssertionError('a run with models %s was accepted on a site with codex alone' % more)
    except siteconf.SiteError as e:
        assert 'a run cannot use a tool its site does not have' in str(e), e

# ---------------------------------------------------------------- 3. the programs
s = use(both_p)
p = needs.program('codex')
assert not p['found'] and 'holds no bin/codex' in p['why'] and p['key'] == 'tools.codex_package' and p['name'] == 'Codex CLI', p
(both_d / 'made-codex' / 'bin').mkdir()
(both_d / 'made-codex' / 'bin' / 'codex').write_text('#!/bin/sh\necho made-codex\n')
assert needs.program('codex')['found'] and needs.program('codex')['why'] == ''
p = needs.program('claude')
assert p['found'] and p['path'] == os.path.realpath(s.claude) and p['key'] == 'tools.claude' and p['name'] == 'Claude Code', p
os.unlink(s.claude)
assert not needs.program('claude')['found'] and 'there is no file' in needs.program('claude')['why']
use(one_p)                                          # the tool a site does not have: its key is empty, and the answer says so
assert needs.program('claude')['why'] == '`tools.claude` of the site file is empty' and not needs.program('claude')['found']

# ---------------------------------------------------------------- 4. the logins
s = use(both_p)
for tool in ('codex', 'claude'):                    # no file yet
    l = needs.login(tool, now=NOW)
    assert not l['found'] and not l['logged_in'] and not l['enough'] and l['minutes'] is None and 'there is no file' in l['why'] and l['fix'], l
    assert needs.LOG_IN[tool] in l['fix']
Path(s.codex_login).write_text(json.dumps(codex_login(hours=24)))
l = needs.login('codex', now=NOW)
assert l['found'] and l['logged_in'] and l['enough'] and l['kind'] == 'subscription' and l['plan'] == 'made-plan' and abs(l['minutes'] - 24 * 60) < 0.01, l
assert l['why'] == '' and l['fix'] == '' and l['path'] == s.codex_login and l['key'] == 'logins.codex'
clean(l, 'the state of the Codex login')
Path(s.codex_login).write_text(json.dumps(codex_login(hours=24, key='sk-made-up-key')))      # a key beside the tokens: the tokens are the login
l = needs.login('codex', now=NOW)
assert l['logged_in'] and l['kind'] == 'subscription'
clean(l, 'the state of a Codex login with a stored key')
Path(s.codex_login).write_text(json.dumps(codex_login(hours=3)))
l = needs.login('codex', now=NOW)
assert l['logged_in'] and not l['enough'] and 'lasts 3.0 more hours and a start asks for 8' in l['why'] and 'renew' in l['fix'], l
Path(s.codex_login).write_text(json.dumps(codex_login(hours=-2)))
l = needs.login('codex', now=NOW)
assert l['logged_in'] and not l['enough'] and 'ended 120 minutes ago' in l['why'], l
Path(s.codex_login).write_text(json.dumps(codex_login(key='sk-made-up-key', tokens=False)))  # an API key and no tokens: no login here
l = needs.login('codex', now=NOW)
assert l['found'] and not l['logged_in'] and l['kind'] == 'api key' and 'is an API key' in l['why'] and 'codex login' in l['fix'], l
clean(l, 'the state of an API key login')
for text, word in (('{not json', 'is not JSON'), ('[1]', 'does not hold one JSON object'), ('{}', 'holds no login of a subscription'),
                   (json.dumps(dict(tokens=dict(access_token='no-token-at-all'))), 'holds no login of a subscription')):
    Path(s.codex_login).write_text(text)
    l = needs.login('codex', now=NOW)
    assert not l['logged_in'] and word in l['why'], (text, l)
Path(s.claude_login).write_text(json.dumps(claude_login(minutes=300)))
l = needs.login('claude', now=NOW)
assert l['found'] and l['logged_in'] and l['enough'] and l['kind'] == 'subscription' and l['plan'] == 'made-max' and abs(l['minutes'] - 300) < 0.01, l
clean(l, 'the state of the Claude login')
Path(s.claude_login).write_text(json.dumps(claude_login(minutes=20)))
l = needs.login('claude', now=NOW)
assert l['logged_in'] and not l['enough'] and 'a start asks for 1' in l['why'], l
Path(s.claude_login).write_text(json.dumps(dict(mcpOAuth=dict(other='MADE-UP-OTHER-SERVICE'))))
l = needs.login('claude', now=NOW)
assert l['found'] and not l['logged_in'] and 'holds no login of a subscription' in l['why'], l
clean(l, 'the state of a file without a Claude login')
try:
    needs.login('fable')
    raise AssertionError('a third tool')
except ValueError:
    pass

# ---------------------------------------------------------------- 5. what is missing, by the mode
# The machine of `both_d` now: a Codex CLI, no Claude Code (its file was removed above), no usable login of either.
Path(s.codex_login).write_text(json.dumps(codex_login(hours=24)))
os.unlink(s.claude_login)
m = needs.missing('both', now=NOW)
assert len(m) == 2 and 'Claude Code is not found' in m[0] and '`tools.claude`' in m[0] and 'the login of Claude Code' in m[1] and '`logins.claude`' in m[1], m
assert needs.missing('codex', now=NOW) == [] == needs.missing(None, dict(models='codex'), now=NOW), 'a Codex run lacks nothing on a machine without Claude Code'
m = needs.missing('claude', now=NOW)
assert len(m) == 2 and all('Codex' not in line for line in m), m
Path(s.codex_login).write_text(json.dumps(codex_login(hours=1)))
m = needs.missing('codex', now=NOW)
assert len(m) == 1 and 'the login of Codex CLI (`logins.codex` of the site file) cannot be used' in m[0] and 'To do: renew it' in m[0], m
clean(m, 'what is said to be missing')
# a site with Codex alone, whose file names nothing of Claude Code: nothing of it is asked for, whatever lies about
s = use(one_p)
(one_d / 'made-codex' / 'bin').mkdir()
(one_d / 'made-codex' / 'bin' / 'codex').write_text('#!/bin/sh\necho made-codex\n')
Path(s.codex_login).write_text(json.dumps(codex_login(hours=24)))
assert needs.missing(now=NOW) == [] and needs.of()['logins'] == dict(codex=s.codex_login)
# ... and the mirror: Claude Code alone, a file that names nothing of the Codex CLI
cl_p, cl_d = site_file('claude-site', 'claude', drop=CODEX)
s = use(cl_p)
assert len(needs.missing(now=NOW)) == 1 and 'the login of Claude Code' in needs.missing(now=NOW)[0]
Path(s.claude_login).write_text(json.dumps(claude_login(minutes=300)))
assert needs.missing(now=NOW) == [] and needs.of()['tools'] == ('claude',) and needs.of()['programs'] == dict(claude=s.claude)

# ---------------------------------------------------------------- 6. what a session is given of a login
full = codex_login(hours=24, key='sk-made-up-key')
c = needs.codex_copy(full)
assert set(c) == {'OPENAI_API_KEY', 'tokens', 'last_refresh'} and c['OPENAI_API_KEY'] is None and c['last_refresh'] == full['last_refresh'], sorted(c)
assert c['tokens'] == dict(full['tokens'], refresh_token='') and full['tokens']['refresh_token'] == 'MADE-UP-REFRESH', 'the copy has the tokens, and the original is not changed'
text = json.dumps(c)
assert 'MADE-UP-ACCESS' in text and all(x not in text for x in ('MADE-UP-REFRESH', 'sk-made-up-key', 'MADE-UP-OTHER-SERVICE')), 'no refresh token, no key, no other entry'
assert needs.codex_copy(codex_login(key='sk-made-up-key', tokens=False)) is None and needs.codex_copy({}) is None and needs.codex_copy(None) is None
assert needs.codex_copy(dict(tokens=dict(access_token=''))) is None
full = claude_login(minutes=300)
c = needs.claude_copy(full)
assert set(c) == {'claudeAiOauth'} and c['claudeAiOauth']['refreshToken'] == '' and 'refreshTokenExpiresAt' not in c['claudeAiOauth'], c
assert {k: v for k, v in c['claudeAiOauth'].items() if k != 'refreshToken'} == {k: v for k, v in full['claudeAiOauth'].items() if k not in ('refreshToken', 'refreshTokenExpiresAt')}
text = json.dumps(c)
assert 'MADE-UP-CLAUDE-ACCESS' in text and all(x not in text for x in ('MADE-UP-CLAUDE-REFRESH', 'MADE-UP-OTHER-SERVICE')) and full['claudeAiOauth']['refreshToken']
assert needs.claude_copy(dict(mcpOAuth=dict(other='x'))) is None and needs.claude_copy({}) is None and needs.claude_copy(None) is None

# ---------------------------------------------------------------- 7. a mode and the older keys
use(both_p)
for cfg in ({}, dict(no_codex=True), dict(no_codex=False, authors='claude'), dict(models='both', no_codex=True, authors='claude', fable=False),
            dict(models='claude'), dict(models='claude', no_codex=True, authors='claude'), dict(models='claude', fable=False, hero_second='claude'),
            dict(models='codex'), dict(models='codex', no_codex=False, authors='codex', hero_second='claude', fable=False),
            dict(models='codex', scene_cfg=dict(models='codex', no_codex=False), graphic_cfg=dict(fable=False))):
    assert needs.refusals(cfg) == [], (cfg, needs.refusals(cfg))
for cfg, words in ((dict(models='claude', no_codex=False), ('`models` is "claude"', '`no_codex` is false', 'leave `no_codex` out')),
                   (dict(models='codex', no_codex=True), ('`models` is "codex"', '`no_codex` is true', 'contradict')),
                   (dict(models='codex', authors='claude'), ('`models` is "codex"', '`authors` is "claude"', 'no Claude session may write')),
                   (dict(models='codex', scene_cfg=dict(no_codex=True)), ('`models` is "codex"', '`scene_cfg.no_codex` is true')),
                   (dict(models='claude', graphic_cfg=dict(no_codex=False)), ('`models` is "claude"', '`graphic_cfg.no_codex` is false')),
                   (dict(models='codex', scene_cfg=dict(models='claude')), ('`models` is "codex"', '`scene_cfg.models` is "claude"', 'leave `scene_cfg.models` out'))):
    r = needs.refusals(cfg)
    assert len(r) == 1 and all(w in r[0] for w in words), (cfg, r)
r = needs.refusals(dict(models='codex', no_codex=True, authors='claude'))
assert len(r) == 2, r
assert needs.refusals(dict(no_codex=True), 'codex') and needs.refusals(dict(no_codex=True), 'both') == [] and needs.refusals(None, 'codex') == []
use(one_p)                                          # the mode comes from the site: the sentence names the site's key
r = needs.refusals(dict(no_codex=True))
assert len(r) == 1 and 'the site has `models.mode`: "codex"' in r[0] and '`no_codex` is true' in r[0], r
assert needs.refusals(dict(authors='codex', fable=False)) == []
try:
    needs.refusals(dict(models='claude'))
    raise AssertionError('a run with a tool its site does not have')
except siteconf.SiteError as e:
    assert '`models`: "claude"' in str(e) and '`models.mode`: "codex"' in str(e), e


# ---------------------------------------------------------------- 8. nothing chosen: what v0.1.0 printed
def before(path):
    """What `siteconf.py sh` and `siteconf.py check` printed on v0.1.0 for this site file (one without the new keys)."""
    site = json.loads(Path(path).read_text())
    ex = lambda v: os.path.expanduser(v) if v else ''      # noqa: E731
    digest = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    one = [('SITE_FILE', str(path)), ('SITE_ACCOUNT', site['slurm']['account']), ('SITE_CPU_PARTITIONS', site['slurm']['cpu_partitions']),
           ('SITE_JOB_LOGS', ex(site['slurm']['job_logs'])), ('SITE_BLENDER', ex(site['blender']['dir'])),
           ('SITE_PY', ex(site['blender']['dir']) + '/4.5/python/bin/python3.11'), ('SITE_GPU_CACHE', ex(site['blender']['gpu_cache'])),
           ('SITE_FFMPEG', ex(site['tools']['ffmpeg'])), ('SITE_CODEX_PKG', ex(site['tools']['codex_package'])), ('SITE_BWRAP', ex(site['tools']['bwrap'])),
           ('SITE_CLAUDE', ex(site['tools']['claude'])), ('SITE_HOME', ex(site['home'])), ('SITE_NOTES', ex(site['tools']['notes'])),
           ('SITE_CODEX_LOGIN', ex(site['logins']['codex'])), ('SITE_CLAUDE_LOGIN', ex(site['logins']['claude'])), ('SITE_CLOCK', ex(site['slurm']['clock'])),
           ('SITE_CODEX_MODEL', site['models']['codex']), ('SITE_CLAUDE_MODEL', site['models']['claude']), ('SITE_DIGEST', digest)]
    lines = ['%s=%s' % (k, shlex.quote(v)) for k, v in one]
    lines.append('SITE_HIDE=(%s)' % ' '.join(shlex.quote(h) for h in site['box']['hide']))
    lines.append('SITE_ALIASES=(%s)' % ' '.join(shlex.quote(a) for a in site['box'].get('aliases', [])))
    kinds = len([k for k in site['slurm']['kinds'] if not k.startswith('_')])
    return '\n'.join(lines) + '\n', 'site file %s: ok (18 keys, %d kinds of node, digest %s)\n' % (path, kinds, digest[:12])


def printed(path, what):
    p = subprocess.run([sys.executable, str(tree / 'siteconf.py'), what], capture_output=True, text=True, env=dict(os.environ, **{siteconf.ENV: str(path)}))
    assert p.returncode == 0 and p.stderr == '', (what, p.stderr[-400:])
    return p.stdout


said_both, _ = site_file('said-both', 'both')
same = [both_p, said_both]
chosen = None
if Path(IN_FORCE).is_file():
    flat = json.loads(Path(IN_FORCE).read_text())
    chosen = 'backend' in flat or 'mode' in (flat.get('models') or {}) or 'local' in flat
    if not chosen:
        same.append(Path(IN_FORCE))
for p in same:
    want_sh, want_check = before(p)
    if p == said_both:                              # the file says `both`: its text differs by that key alone, what is printed does not
        assert json.loads(Path(p).read_text())['models']['mode'] == 'both'
    assert printed(p, 'sh') == want_sh, 'siteconf.py sh for %s is not what 84f8122 printed:\n%s\n-- wanted --\n%s' % (p, printed(p, 'sh'), want_sh)
    assert printed(p, 'check') == want_check, (printed(p, 'check'), want_check)
    assert siteconf.unused_keys(siteconf.Site(p).flat.get('models.mode')) == () and siteconf.Site(p).models_mode == 'both'

# ---------------------------------------------------------------- 9. asked with a number; the variables of the shell; review_effort
s = use(both_p)
Path(s.claude).write_text('#!/bin/sh\necho made-claude\n')        # (removed in section 3: the machine has both programs again)
Path(s.claude_login).write_text(json.dumps(claude_login(minutes=301)))
Path(s.codex_login).write_text(json.dumps(codex_login(hours=6)))
l = needs.login('claude', now=NOW, need=300)
assert l['enough'] and l['why'] == '' and l['fix'] == '' and abs(l['minutes'] - 301) < 0.01, l
l = needs.login('claude', now=NOW, need=302)
assert l['logged_in'] and not l['enough'] and 'lasts 5.0 more hours and a start asks for 5' in l['why'] and 'renew' in l['fix'], l
assert needs.login('claude', now=NOW)['enough'] and needs.login('claude', now=NOW, need=None) == needs.login('claude', now=NOW)
l = needs.login('codex', now=NOW)                   # six hours: not what a start asks for by itself (eight), enough for a caller that asks for five
assert not l['enough'] and 'a start asks for 8' in l['why'], l
assert needs.login('codex', now=NOW, need=300)['enough'] and not needs.login('codex', now=NOW, need=361)['enough']
assert needs.missing('codex', now=NOW, need=300) == [] and len(needs.missing('codex', now=NOW)) == 1
assert needs.missing('both', now=NOW, need=300) == [] and len(needs.missing('both', now=NOW, need=302)) == 1
assert 'the login of Claude Code' in needs.missing('both', now=NOW, need=302)[0] and 'a start asks for 5' in needs.missing('claude', now=NOW, need=302)[0]
clean(needs.missing('both', now=NOW, need=1e6), 'what is said to be missing when more is asked for than any login lasts')
# the variables of a shell: the answers of login() do not move, the names are told, no value is
assert needs.shell_keys({}) == [] and needs.shell_note({}) == ''
before_env = {tool: needs.login(tool, now=NOW) for tool in ('codex', 'claude')}
KEYS = dict(ANTHROPIC_API_KEY='sk-made-up-key', OPENAI_API_KEY='sk-made-up-key', CODEX_API_KEY='sk-made-up-key')
kept = {k: os.environ.get(k) for k in KEYS}
os.environ.update(KEYS)
try:
    for tool in ('codex', 'claude'):
        l = needs.login(tool, now=NOW)
        assert l == before_env[tool] and l['kind'] == 'subscription', (tool, l)
        clean(l, 'the state of a login with an API key in the shell')
    assert set(KEYS) <= set(needs.shell_keys()), needs.shell_keys()
    assert needs.shell_keys(KEYS) == sorted(KEYS) and needs.shell_keys(dict(ANTHROPIC_API_KEY='')) == []
    line = needs.shell_note(KEYS)
    assert line.startswith('ANTHROPIC_API_KEY, CODEX_API_KEY, OPENAI_API_KEY are set in this shell and are not used') and '\n' not in line, line
    assert needs.shell_note(dict(OPENAI_BASE_URL='http://made.up')).startswith('OPENAI_BASE_URL is set in this shell and is not used')
    clean([needs.shell_keys(), needs.shell_note()], 'what is said about the variables of the shell')
finally:
    for k, v in kept.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v
assert all(v in needs.PAID['codex'] + needs.PAID['claude'] for v in KEYS) and set(needs.PAID) == set(needs.TOOLS)
# `review_effort` in a run whose review seats are Codex sessions
# (the table as it was read from `codex debug models` of Codex CLI 0.177.4 for gpt-6.3-astra: a change of it is a change of this line)
assert needs.CODEX_EFFORTS == dict(cli='0.177.4', model='gpt-6.3-astra', words=('low', 'medium', 'high', 'xhigh', 'max', 'ultra'),
                                   started=('low', 'medium', 'high', 'ultra')), needs.CODEX_EFFORTS
assert set(needs.CODEX_EFFORTS['started']) <= set(needs.CODEX_EFFORTS['words'])
for word in needs.CODEX_EFFORTS['words']:
    assert needs.refusals(dict(models='codex', review_effort=word)) == [], word
for word in ('persistent', 'minimal', 'Ultra', 'none', 3):
    r = needs.refusals(dict(models='codex', review_effort=word))
    assert len(r) == 1 and '`models` is "codex"' in r[0] and '`review_effort` is %s' % json.dumps(word) in r[0], (word, r)
    assert '"low", "medium", "high", "xhigh", "max", "ultra"' in r[0] and 'leave `review_effort` out' in r[0], r
    assert needs.refusals(dict(models='claude', review_effort=word)) == [] == needs.refusals(dict(review_effort=word)), word
r = needs.refusals(dict(models='codex', scene_cfg=dict(review_effort='persistent')))
assert len(r) == 1 and '`scene_cfg.review_effort` is "persistent"' in r[0], r
# what the check says beside: a word of the catalog that no session was started with; a site that names another model
other_model = 'the effort words of a Codex session (low, medium, high, xhigh, max, ultra) were read for the model gpt-6.3-astra (Codex CLI 0.177.4); the site names made-codex-model'
for word in ('low', 'medium', 'high', 'ultra', None):
    n = needs.effort_notes(dict(models='codex', review_effort=word))
    assert len(n) == 1 and n[0].startswith(other_model), (word, n)      # (the made-up site names a made-up model)
for word in ('xhigh', 'max'):
    n = needs.effort_notes(dict(models='codex', review_effort=word))
    assert len(n) == 2 and n[0] == ('`review_effort` is "%s": the word is in the catalog of Codex CLI 0.177.4 for the model gpt-6.3-astra; '
                                    'no session was started with it here' % word) and n[1].startswith(other_model), n
    assert needs.effort_notes(dict(models='claude', review_effort=word)) == [] == needs.effort_notes(dict(review_effort=word))
n = needs.effort_notes(dict(models='codex', scene_cfg=dict(review_effort='max')))
assert len(n) == 2 and n[0].startswith('`scene_cfg.review_effort` is "max"'), n
same_p, _ = site_file('same-model', change=lambda site: site['models'].update(codex=needs.CODEX_EFFORTS['model']))
use(same_p)                                         # a site that names the model of the table: nothing to say about the model
assert needs.effort_notes(dict(models='codex')) == [] and len(needs.effort_notes(dict(models='codex', review_effort='xhigh'))) == 1
assert needs.effort_notes({}) == [] and needs.effort_notes(None, 'both') == [] and all('\n' not in x for x in n)
use(both_p)
assert needs.refusals(dict(models='codex', review_effort=None)) == [] == needs.refusals(dict(models='codex', review_effort=''))      # not set

# ---------------------------------------------------------------- 10. the copies keep a list of fields
assert needs.CODEX_KEPT == ('id_token', 'access_token', 'account_id') and needs.CLAUDE_KEPT == ('accessToken', 'expiresAt', 'scopes', 'subscriptionType', 'rateLimitTier')
full = codex_login(hours=24, key='sk-made-up-key')
full['tokens'].update(made_up_new_field='MADE-UP-OTHER-SERVICE', another=dict(deep='MADE-UP-OTHER-SERVICE'))
full['auth_mode'] = 'made-up-mode'
c = needs.codex_copy(full)
assert set(c) == {'OPENAI_API_KEY', 'tokens', 'last_refresh'} and list(c['tokens']) == ['id_token', 'access_token', 'account_id', 'refresh_token'], c
assert c['tokens']['refresh_token'] == '' and c['OPENAI_API_KEY'] is None and 'MADE-UP-OTHER-SERVICE' not in json.dumps(c) and 'MADE-UP-REFRESH' not in json.dumps(c)
assert {k: c['tokens'][k] for k in needs.CODEX_KEPT} == {k: full['tokens'][k] for k in needs.CODEX_KEPT}, 'the kept fields are the login\'s own'
assert list(needs.codex_copy(dict(tokens=dict(access_token='a.b.c')))['tokens']) == ['access_token', 'refresh_token'], 'a field the login lacks is not made up'
full = claude_login(minutes=300)
full['claudeAiOauth'].update(made_up_new_field='MADE-UP-OTHER-SERVICE', rateLimitTier='made-tier')
c = needs.claude_copy(full)
assert list(c) == ['claudeAiOauth'] and list(c['claudeAiOauth']) == ['accessToken', 'expiresAt', 'scopes', 'subscriptionType', 'rateLimitTier', 'refreshToken'], c
assert c['claudeAiOauth']['refreshToken'] == '' and c['claudeAiOauth']['rateLimitTier'] == 'made-tier' and 'MADE-UP-OTHER-SERVICE' not in json.dumps(c)
assert 'MADE-UP-CLAUDE-REFRESH' not in json.dumps(c) and 'refreshTokenExpiresAt' not in c['claudeAiOauth']
assert 'paid extra usage or credits' in needs.EXTRA_USAGE and 'nothing in this harness sees or stops that' in needs.EXTRA_USAGE and '\n' not in needs.EXTRA_USAGE

# ---------------------------------------------------------------- 11. the fourth commit
use(both_p)
R = needs.refusals
assert R({}, 'both') == [] and R(dict(no_codex=True, authors='claude', show_model='claude', scene_cfg=dict(models='both', hero_second='codex')), 'both') == []
for cfg, mode, path, value in ((dict(scene_cfg=dict(models='codex')), 'both', 'scene_cfg.models', 'codex'),
                               (dict(models='both', graphic_cfg=dict(models='claude')), 'both', 'graphic_cfg.models', 'claude'),
                               (dict(scene_cfg=dict(graphic_cfg=dict(models='codex'))), 'both', 'scene_cfg.graphic_cfg.models', 'codex'),
                               (dict(scene_cfg=dict(graphic_cfg=dict(models='both'))), 'codex', 'scene_cfg.graphic_cfg.models', 'both'),
                               (dict(models='claude', scene_cfg=dict(graphic_cfg=dict(scene_cfg=dict(models='codex')))), 'claude',
                                'scene_cfg.graphic_cfg.scene_cfg.models', 'codex'),
                               (dict(other_cfg=dict(models='claude')), 'codex', 'other_cfg.models', 'claude')):
    r = R(cfg, mode)
    assert len(r) == 1 and '`%s` is "%s"' % (path, value) in r[0] and 'leave `%s` out' % path in r[0] and ('`models` is "%s"' % mode in r[0]) == ('models' in cfg), (cfg, r)
assert 'the run uses both model tools and `scene_cfg.models` is "codex"' in R(dict(scene_cfg=dict(models='codex')), 'both')[0]
assert R(dict(scene_cfg=dict(models='codex', no_codex=True)), 'both') == R(dict(scene_cfg=dict(models='codex')), 'both'), 'a run of both is refused nothing but the mode handed on'
assert R(dict(scene='x', notes_cfg='not a config', scene_cfg=dict(graphic_cfg=dict(no_codex=True))), 'both') == []
r = R(dict(models='codex', scene_cfg=dict(graphic_cfg=dict(no_codex=True, authors='claude', review_effort='ultrathink'))))
assert len(r) == 3 and all('`scene_cfg.graphic_cfg.%s`' % k in x for k, x in zip(('no_codex', 'authors', 'review_effort'), r)), r
# the keys whose value is a seat's name: the table, from docs/CONFIG.md and from the programs
assert set(needs.SEAT_KEYS) == {'show_model', 'editor_model', 'revise_model', 'hero_second', 'gfx_model', 'archive_model', 'closure_seat', 'plan_readers'}
rows = {}
for line in (tree / 'docs' / 'CONFIG.md').read_text().split('\n'):
    m = re.match(r'\| `([A-Za-z0-9_.\-]+)` \| (.*?) \| (.*) \| ([^|]*) \| ([^|]*) \|\s*$', line)
    if m:
        rows[m.group(1)] = (m.group(2), m.group(3))
TOOL, WHO = re.compile(r'\b(claude|codex)\b', re.I), re.compile(r'\b(who|model of|family of)\b', re.I)
seats = sorted(k for k, (default, meaning) in rows.items() if TOOL.search(default) or (TOOL.search(meaning) and WHO.search(meaning)))
assert len(rows) > 300 and seats == sorted(needs.SEAT_KEYS), 'the rows of docs/CONFIG.md that name a seat are not the keys of needs.SEAT_KEYS: %s' % seats
assert 'authors' in rows and '"claude"' in rows['authors'][1], 'the ninth key, `authors` (its own rule in needs.refusals), has no such row'
for k, (default, fable) in needs.SEAT_KEYS.items():
    d, meaning = rows[k]
    in_doc = d.strip('`\'') if TOOL.search(d) else (re.search(r'default (codex|claude)\b', meaning) or [None, None])[1]
    assert in_doc == default and d in ("`'codex'`", "`'claude'`", '`(none)`'), (k, d, default)
    assert default is not None or ('`fable`' in meaning and fable), (k, meaning)
src = lambda rel: (tree / rel).read_text()             # noqa: E731
for rel, text in (('drivers/film.py', "editor_model='claude',"), ('drivers/film.py', "show_model='codex',"), ('sched.py', "hero_second='claude',"),
                  ('lanework/lanerun.py', "archive_model='codex')"), ('lanework/lanerun.py', "cfg.get('gfx_model', 'codex')"),
                  ('filmwork/revfilm.py', "cfg.get('revise_model', 'codex')"),
                  ('checks/closure.py', "cfg.get('closure_seat') or ('claude' if cfg.get('fable') else 'codex')"),
                  ('checks/animatic.py', "return ['claude'] if cfg.get('fable') else ['codex']"),
                  ('drivers/film.py', "CFG['show_model'] if (k == 0 and CFG['fable']) else 'codex'"), ('drivers/film.py', "CFG['editor_model'] if CFG['fable'] else 'codex'"),
                  ('sched.py', "CFG['hero_second'] if (CFG['fable'] or CFG['hero_second'] == 'codex') else 'codex'")):
    assert text in src(rel), 'the default of a seat key is not where needs.SEAT_KEYS read it: %s in %s' % (text, rel)
lib_tables = {}
for node in ast.parse(src('common/lib.py')).body:
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and getattr(node.targets[0], 'id', '') in ('SEAT_KEYS', 'CLAUDE_KEYS', 'CODEX_KEYS'):
        lib_tables[node.targets[0].id] = eval(compile(ast.Expression(node.value), 'lib.py', 'eval'), {'__builtins__': {}, 'dict': dict})
LIB = bool(lib_tables)
if LIB:
    assert lib_tables == dict(SEAT_KEYS=needs.SEAT_KEYS, CLAUDE_KEYS=needs.NO_EFFECT['codex'], CODEX_KEYS=needs.NO_EFFECT['claude']), \
        'common/lib.py and common/needs.py do not hold the same tables: %s' % lib_tables
# what is refused of them: the other tool, where it is not the default
TOOL_NAME = dict(codex='Codex CLI', claude='Claude Code')
assert needs.NAME == TOOL_NAME
for mode, other in (('codex', 'claude'), ('claude', 'codex')):
    for k, (default, _) in needs.SEAT_KEYS.items():
        for fable in (True, False):
            d = default or ('claude' if fable else 'codex')
            for value in ('codex', 'claude'):
                named = [value] if k == 'plan_readers' else value
                r = R(dict(models=mode, fable=fable, **{k: named}))
                want = value == other and value != d
                assert bool(r) == want and len(r) <= 1, (mode, k, fable, value, r)
                if want:
                    assert all(w in r[0] for w in ('`models` is "%s"' % mode, '`%s` names "%s"' % (k, other), 'the default of that seat is "%s"' % d,
                                                   'leave `%s` out' % k)), r
                    # the two tools, the right way round: none of the OTHER tool is started, the tool of the RUN sits (each said once)
                    assert 'and no %s session is started in this run' % TOOL_NAME[other] in r[0] and 'and is sat by %s)' % TOOL_NAME[mode] in r[0], r
                    assert r[0].count(TOOL_NAME[other]) == 1 == r[0].count(TOOL_NAME[mode]), r
                    deep = R(dict(models=mode, scene_cfg=dict(graphic_cfg=dict(fable=fable, **{k: named}))))     # handed on: the `fable` it names
                    assert len(deep) == 1 and '`scene_cfg.graphic_cfg.%s` names "%s": the default of that seat is "%s"' % (k, other, d) in deep[0], deep
    assert R(dict(models=mode, **{k: None for k in needs.SEAT_KEYS})) == [] and R(dict(models=mode, plan_readers=[])) == []
assert R(dict(models='codex', hero_second='claude', editor_model='claude', closure_seat='claude', plan_readers=['claude'])) == [], 'a default written out'
assert len(R(dict(models='codex', plan_readers=['codex', 'claude'], fable=False))) == 1 and R(dict(models='codex', plan_readers=['codex'], fable=False)) == []
assert len(R(dict(models='claude', fable=False, scene_cfg=dict(fable=True, closure_seat='codex')))) == 1, 'the `fable` of the config that holds the key counts'
# 12. A config handed on: the default of the two seats that follow `fable` goes by the `fable` of the scene that gets
# the config, never by the film's. The lines of v0.1.0 the rule was read from:
for rel, text in (('drivers/film.py', "            cfg.update(CFG.get('scene_cfg') or {})\n"),
                  ('drivers/film.py', "                cfg.update(dict(mode='solo', solo_role='GRAPHIC.md'), **(CFG.get('graphic_cfg') or {}))\n"),
                  ('common/lib.py', "    return dict(no_codex=True) if codex_off(film_cfg or {}) else {}\n"), ('sched.py', ' cards=True, fable=True, pool=')):
    assert text in src(rel), 'how a film hands a config to its scenes is not as needs._handed read it: %s in %s' % (text.strip(), rel)
film_py = src('drivers/film.py')
assert film_py.index("cfg.update(CFG.get('scene_cfg') or {})") < film_py.index("**(CFG.get('graphic_cfg') or {})") < film_py.index('cfg.update(lib.models_cfg(CFG))')
# The independent review's eight films: (mode, the film's config, a graphic scene?, the key refused and the default its sentence names; None: the film passes)
FILMS = (('codex', dict(models='codex', fable=False, scene_cfg=dict(closure_seat='claude')), False, None),
         ('claude', dict(models='claude', fable=False, scene_cfg=dict(closure_seat='codex')), False, ('scene_cfg.closure_seat', 'claude')),
         ('codex', dict(models='codex', scene_cfg=dict(fable=False), graphic_cfg=dict(closure_seat='claude')), True, ('graphic_cfg.closure_seat', 'codex')),
         ('codex', dict(models='codex', scene_cfg=dict(fable=False), graphic_cfg=dict(plan_readers=['claude'])), True, ('graphic_cfg.plan_readers', 'codex')),
         ('codex', dict(models='codex', fable=False, scene_cfg=dict(plan_readers=['claude'])), False, None),
         ('claude', dict(models='claude', fable=False, scene_cfg=dict(plan_readers=['codex'])), False, ('scene_cfg.plan_readers', 'claude')),
         ('codex', dict(models='codex', fable=False, scene_cfg=dict(fable=False, closure_seat='claude')), False, ('scene_cfg.closure_seat', 'codex')),
         ('claude', dict(models='claude', scene_cfg=dict(closure_seat='codex')), False, ('scene_cfg.closure_seat', 'claude')))
for mode, film, graphic, want in FILMS:
    other = 'claude' if mode == 'codex' else 'codex'
    scene = dict(fable=True)                            # what the scene has, put together as drivers/film.py does it (a scene run that says nothing)
    scene.update(film.get('scene_cfg') or {})
    scene.update((film.get('graphic_cfg') or {}) if graphic else {})
    has = 'claude' if scene.get('fable') else 'codex'  # the default of both keys, as checks/closure.py and checks/animatic.py take it (their text: above)
    asked = [k for k in ('closure_seat', 'plan_readers') if k in scene]
    by_rule = [k for k in asked if other in (scene[k] if isinstance(scene[k], list) else [scene[k]]) and other != has]
    assert len(asked) == 1 and bool(by_rule) == (want is not None) and (want is None or want == (('graphic_cfg.' if graphic else 'scene_cfg.') + asked[0], has)), (film, by_rule, want)
    r = R(film)
    assert (r == []) if want is None else (len(r) == 1 and '`%s` names "%s": the default of that seat is "%s"' % (want[0], other, want[1]) in r[0]), (film, r)
# beside the eight: the `fable` a graphic_cfg names goes before the one of the scene_cfg beside it; no scene_cfg beside it, or one that is no
# config: on; a null is off, as `cfg.get('fable')` is for the programs; the film's `fable` is never asked for a config handed on, and still
# is for the film's own keys; a graphic_cfg inside a scene_cfg (read by no program) is held to the rule with the `fable` it names, else on
assert R(dict(models='codex', scene_cfg=dict(fable=False), graphic_cfg=dict(fable=True, closure_seat='claude'))) == []
assert R(dict(models='codex', fable=False, graphic_cfg=dict(closure_seat='claude', plan_readers=['claude']))) == []
assert R(dict(models='codex', fable=False, scene_cfg='no config', graphic_cfg=dict(closure_seat='claude'))) == []
assert len(R(dict(models='codex', scene_cfg=dict(fable=None, closure_seat='claude')))) == 1 == len(R(dict(models='codex', scene_cfg=dict(fable=None), graphic_cfg=dict(plan_readers=['claude']))))
assert len(R(dict(models='codex', fable=False, closure_seat='claude', scene_cfg=dict(closure_seat='claude')))) == 1 and '`closure_seat` names' in R(
    dict(models='codex', fable=False, closure_seat='claude', scene_cfg=dict(closure_seat='claude')))[0]
r = R(dict(models='claude', scene_cfg=dict(fable=False, graphic_cfg=dict(closure_seat='codex'))))
assert len(r) == 1 and '`scene_cfg.graphic_cfg.closure_seat` names "codex": the default of that seat is "claude"' in r[0], r
assert R(dict(models='claude', scene_cfg=dict(fable=False, closure_seat='codex', graphic_cfg=dict(fable=False, closure_seat='codex')))) == []
# two sentences, whole
assert R(dict(models='claude', hero_second='codex')) == [
    '`models` is "claude" and `hero_second` names "codex": the default of that seat is "claude", and no Codex CLI session is started in this run; leave `hero_second` '
    'out (the seat keeps its default name and is sat by Claude Code), or make the run with `models`: "both"']
assert R(dict(scene_cfg=dict(show_model='claude')), 'codex') == [
    'the site has `models.mode`: "codex" and `scene_cfg.show_model` names "claude": the default of that seat is "codex", and no Claude Code session is started in this run; '
    'leave `scene_cfg.show_model` out (the seat keeps its default name and is sat by Codex CLI), or make the run with `models`: "both"']
# a `models`: null in a config handed on names no mode
for cfg, mode in ((dict(models='codex', scene_cfg=dict(models=None)), 'codex'), (dict(scene_cfg=dict(models=None)), 'both'),
                  (dict(models='claude', scene_cfg=dict(graphic_cfg=dict(models=None, no_codex=True))), 'claude'), (dict(graphic_cfg=dict(models=None)), 'claude')):
    assert R(cfg, mode) == [], (cfg, mode, R(cfg, mode))
assert len(R(dict(models='codex', show_model='claude', gfx_model='claude', archive_model='claude', revise_model='claude'))) == 4
assert len(R(dict(show_model='claude'), 'codex')) == 1 and R(dict(show_model='claude'), 'both') == []
# the keys without effect
assert needs.NO_EFFECT == dict(codex=('claude_effort', 'claude_topup', 'claude_cache_5m', 'judge_inline', 'judge_max_px'), claude=('topup', 'pool', 'home_reserve'))
assert needs.MKRUN_NO_EFFECT == dict(codex=(), claude=('--hi', '--med', '--ult', '--effort', '--med-effort', '--model'))
cfg = dict(topup=2, claude_effort='max', judge_inline=False, pool=None, scene_cfg=dict(home_reserve=3, claude_topup=1, graphic_cfg=dict(topup=0)))
assert needs.no_effect(cfg, 'claude') == ['topup', 'scene_cfg.home_reserve', 'scene_cfg.graphic_cfg.topup'], needs.no_effect(cfg, 'claude')
assert needs.no_effect(cfg, 'codex') == ['claude_effort', 'judge_inline', 'scene_cfg.claude_topup'] and needs.no_effect(cfg, 'both') == [] == needs.no_effect(None, 'codex')
assert needs.no_effect(dict(models='claude', topup=1)) == ['topup'] and R(dict(models='claude', **cfg)) == [] == R(dict(models='codex', **cfg))
# the two numbers of LASTS, where the programs have them
homes_py, launch_sh = src('node/homes.py'), src('tools/launch.sh')
assert needs.LASTS == dict(codex=8 * 60.0, claude=60.0)
assert "['exp'] - time.time()) / 3600\n    if left < 8:\n" in homes_py, 'node/homes.py no longer asks eight hours of the Codex login: needs.LASTS and that line go together'
assert "say(left >= 8, 'Codex login:" in launch_sh and "say(left is not None and left >= 60, 'Claude login:" in launch_sh, \
    'tools/launch.sh no longer asks eight hours and sixty minutes: needs.LASTS and those lines go together'
# the variables of a shell
assert set(needs.PAID['claude']) >= {'CLAUDE_CODE_OAUTH_TOKEN', 'CLAUDE_CODE_USE_FOUNDRY', 'AWS_BEARER_TOKEN_BEDROCK'}
assert needs.ELSEWHERE == dict(codex=('CODEX_HOME',), claude=('CLAUDE_CONFIG_DIR',)) and not set(needs.ELSEWHERE['codex'] + needs.ELSEWHERE['claude']) & {
    v for names in needs.PAID.values() for v in names}
assert needs.shell_keys(dict(CODEX_HOME='/made/up', CLAUDE_CONFIG_DIR='/made/up', CLAUDE_CODE_OAUTH_TOKEN='MADE-UP-ACCESS')) == ['CLAUDE_CODE_OAUTH_TOKEN']
clean(needs.shell_note(dict(CLAUDE_CODE_OAUTH_TOKEN='MADE-UP-ACCESS', AWS_BEARER_TOKEN_BEDROCK='sk-made-up-key')), 'the notice about the shell')
# a subscription login that also holds a stored API key
s = use(both_p)
Path(s.codex_login).parent.mkdir(parents=True, exist_ok=True)
for key, want in (('sk-made-up-key', True), (None, False), ('', False)):
    Path(s.codex_login).write_text(json.dumps(codex_login(hours=24, key=key)))
    got = needs.login('codex', now=NOW)
    assert (got['kind'], got['logged_in'], got['stored_key']) == ('subscription', True, want), got
    clean(got, 'the state of a login with a stored key')
Path(s.codex_login).write_text(json.dumps(codex_login(key='sk-made-up-key', tokens=False)))
got = needs.login('codex', now=NOW)
assert (got['kind'], got['logged_in'], got['stored_key']) == ('api key', False, False), got
Path(s.claude_login).parent.mkdir(parents=True, exist_ok=True)
Path(s.claude_login).write_text(json.dumps(claude_login()))
assert needs.login('claude', now=NOW)['stored_key'] is False and 'OPENAI_API_KEY' in needs.STORED_KEY and 'sk-' not in needs.STORED_KEY
# what a person should know about a mode on this site
assert needs.notes('both') == [] == needs.notes('codex') and needs.notes(None, dict(models='codex')) == []
n = needs.notes('claude')                          # the made-up site names a bubblewrap of its own: one fact, about `rg`
assert len(n) == 1 and '`rg`' in n[0] and 'Codex package' in n[0], n
pkg_p, pkg_d = site_file('claude-pkg', 'claude', drop=CODEX, change=lambda site: site['tools'].update(bwrap='/made/up/node_modules/@openai/codex-linux-x64/vendor/codex-resources/bwrap'))
n = needs.notes(site=use(pkg_p))
assert len(n) == 2 and '`tools.bwrap`' in n[0] and '/made/up/node_modules/@openai/codex-linux-x64/vendor/codex-resources/bwrap' in n[0] and 'command -v bwrap' in n[0], n
assert needs.notes(None, dict(models='claude')) == n
# what the sandbox hides: against the command line node/box.sh gives the stand-in bubblewrap for the made-up site
s = use(both_p)
for d in ('w', 'h', 'c'):
    (both_d / d).mkdir(exist_ok=True)
p = subprocess.run(['bash', str(c2vtree.find('box.sh', tree)), str(both_d / 'w'), str(both_d / 'h'), str(both_d / 'c'), 'true'], capture_output=True, text=True,
                   env={'PATH': '%s:/usr/bin:/bin' % (both_d / 'bin'), siteconf.ENV: str(both_p)}, cwd=str(tmp))
a = p.stdout.split('\n')
assert p.returncode == 0 and '--tmpfs' in a, (p.returncode, p.stderr[-400:])
emptied = [os.path.realpath(a[i + 1]) for i, x in enumerate(a) if x == '--tmpfs' and not (a[i + 1] + '/').startswith(siteconf.HOME + '/')]
roots = needs.hidden_roots()
assert len(emptied) >= 5 and set(emptied) == set(roots) and ('/run/munge' in roots) == os.path.isdir('/run/munge'), 'node/box.sh hides %s and needs.hidden_roots() says %s' % (sorted(emptied), sorted(roots))
assert roots[:3] == ['/tmp', '/var/tmp', '/home'] and os.path.realpath(s.home) in roots and os.path.realpath(s.hide[0]) in roots
for path, want in ((s.home, True), (s.home + '/.codex/auth.json', True), (s.hide[0] + '/x', True), ('/tmp', True), ('/tmp/a/b', True), ('/var/tmp/x', True),
                   ('/home', True), (siteconf.HOME + '/work', True), ('/run/munge/x', os.path.isdir('/run/munge')), ('/', False), ('/usr/bin/env', False), ('/tmpx', False), ('/homes/x', False), ('/opt/made/up', False)):
    assert needs.hidden(path) is want, (path, want)
(both_d / 'link-out').symlink_to('/usr/bin')
assert needs.hidden(both_d) and not needs.hidden(both_d / 'link-out' / 'env'), 'a path is resolved before it is judged'

shutil.rmtree(tmp, ignore_errors=True)
print('port_pm3_needs ok: the keys a one-tool site may leave out, what each mode needs, programs, logins (nothing secret returned), '
      'what is missing by the mode, the two login copies, the refusals of contradicting keys, a login asked with a number of minutes, '
      'the variables of the shell named and not used; a config handed on held to the run\'s mode at any depth, the %d seat keys of '
      'docs/CONFIG.md refused where they name the other tool and it is not their default (the tables of common/lib.py: %s; in a config handed on by the `fable` of the scene that gets it, '
      'eight films; the two tools of the sentence the right way round; a handed `models`: null passes), the keys '
      'without effect, LASTS where the programs have the numbers, a stored API key named, the notes of a mode, what the sandbox hides; '
      'sh and check as on 84f8122 for %d site files '
      'without a choice (%s)' % (len(needs.SEAT_KEYS), 'compared and equal' if LIB else 'not in this tree, not compared', len(same), 'the site file in force among them' if chosen is False else
                                 'the site file in force has made a choice and is not among them' if chosen else 'no site file in force was found'))
