# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The sandbox shows a session the model tools its run uses and nothing of the other, and no variable of the
caller's shell (node/box.sh, node/box2.sh; and tests/box3.sh, the sandbox the tests run in, which shows no Claude
Code at all and binds the Codex package only where the site names one).

The site files are made up (tests/more/_site_made.py) and bubblewrap is a stand-in: one that prints the command line
it was given, and one that does to the environment what bubblewrap does (--clearenv, --setenv, --unsetenv) and
then runs the command, so that a stand-in session can print the names of its variables. No real sandbox is made
here: the tests themselves run inside one, where the machine's bubblewrap is hidden. No login is read and no
model session is started.

1. Nothing chosen: both tools, as before. The statement of v0.1.0 that binds the work folder, the session's home
   at ~/.codex and ~/.claude, the caches, Blender, the Codex package and the kit is found whole and in its order;
   the Claude binary is at ~/bin/claude; the variables are the nine of v0.1.0 and nothing is unset. `models.mode`
   "both" in the site file and --tools=both give the same command line, argument for argument. And so does a
   caller whose shell has SITE_MODELS and BOX_TOOLS set, to a mode or to any word: which tools are shown is said by
   the site file and by the argument --tools, and by no variable. (The command line of v0.1.0 itself is compared
   with this one, argument for argument, where both checkouts are at hand: the job script, not this test.)
2. `codex`, by the site file (`models.mode`) or for one run on a site with both (--tools=codex, given by the node
   agent): no ~/.claude, no ~/bin/claude, the path of the Claude binary is in no argument, and the three variables
   of Claude Code are not in the session's environment.
3. `claude`, the mirror: no ~/.codex, no ~/codex, the Codex package is in no argument and not in PATH. A site with
   Claude Code alone needs no Codex package on the machine at all.
4. A site with one tool cannot be widened, by --tools or by a variable, and a word that is no mode stops the
   sandbox (exit 78).
5. The variables of the caller. With every variable of needs.PAID set in the caller (ANTHROPIC_API_KEY,
   OPENAI_API_KEY, CODEX_API_KEY and the others), a stand-in session inside box.sh, box2.sh and tests/box3.sh sees
   none of them and no value of them, in any mode; what it does see is the list of v0.1.0, less the other tool's
   in a mode with one tool. The names box.sh passes on from the caller are read from the program: none is a key.
A message of this file that names a commit by its id names the tree its expectation was measured on: the internal id of the tree the public v0.1.0 was made from, which does not resolve in this repository."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
sys.path.insert(0, str(tree / 'tests' / 'more'))
import siteconf  # noqa: E402
import needs  # noqa: E402
import _site_made  # noqa: E402

tmp = Path(tempfile.mkdtemp(prefix='port_pm3_box-')).resolve()
B = siteconf.HOME
BOX, BOX2, BOX3 = c2vtree.find('box.sh', tree), c2vtree.find('box2.sh', tree), tree / 'tests' / 'box3.sh'
W, H, C = tmp / 'work', tmp / 'session-home', tmp / 'cache'
for d in (W / 'harness' / 'kit', H, C):
    d.mkdir(parents=True)
KIT = str((tree / 'kit').resolve())
SECRET = 'sk-made-up-key'
PAID = [v for names in needs.PAID.values() for v in names]
CLAUDE_VARS = ['CLAUDE_CONFIG_DIR', 'DISABLE_AUTOUPDATER', 'CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC']
BEFORE = ['HOME', 'USER', 'LANG', 'TERM', 'PATH'] + CLAUDE_VARS + ['PYTHONDONTWRITEBYTECODE']      # what box.sh of v0.1.0 sets

# A stand-in for bubblewrap that runs the command: what the real program does to the environment, and nothing else.
ENVBOX = '''#!%s
import os, sys
a, env, i = sys.argv[1:], dict(os.environ), 0
TWO = ('--ro-bind', '--bind', '--dev-bind', '--symlink', '--setenv')
ONE = ('--proc', '--tmpfs', '--dir', '--chdir', '--unsetenv')
NONE = ('--unshare-pid', '--unshare-ipc', '--die-with-parent', '--clearenv')
while i < len(a) and a[i].startswith('--'):
    o = a[i]
    if o not in TWO + ONE + NONE:
        sys.exit('stand-in bwrap: an option it does not know: ' + o)
    if o == '--clearenv':
        env = {}
    elif o == '--setenv':
        env[a[i + 1]] = a[i + 2]
    elif o == '--unsetenv':
        env.pop(a[i + 1], None)
    i += 3 if o in TWO else 2 if o in ONE else 1
os.execvpe(a[i], a[i:], env)
''' % sys.executable


def site_file(name, mode=None, drop=(), runs=False):
    """A made-up site in its own folder. mode: `models.mode`; drop: site keys left out; runs: its bubblewrap is the
    stand-in that runs the command. (path, folder, content)"""
    d = tmp / name
    p, site = _site_made.write(d, siteconf.KINDS)
    if mode is not None:
        site['models']['mode'] = mode
    for key in drop:
        group, _, k = key.partition('.')
        del site[group][k]
    p.write_text(json.dumps(site, indent=1))
    if runs:
        (d / 'made-tools' / 'bwrap').write_text(ENVBOX)
    return p, d, site


def box(script, site_p, d, more=None, cmd=('true',), tools=None):
    """The sandbox script with this site file; more: variables of the caller; tools: the argument --tools."""
    env = {'PATH': '%s:/usr/bin:/bin' % (d / 'bin'), siteconf.ENV: str(site_p)}
    env.update(more or {})
    return subprocess.run(['bash', str(script)] + (['--tools=' + tools] if tools else []) + [str(W), str(H), str(C)] + list(cmd),
                          capture_output=True, text=True, env=env, cwd=str(tmp))


def args(script, site_p, d, more=None, tools=None):
    p = box(script, site_p, d, more, tools=tools)
    assert p.returncode == 0, (script, p.stdout[-300:], p.stderr[-600:])
    return p.stdout.split('\n')[:-1]


def read(a):
    """(the places something is put at inside the sandbox, the environment the command gets) of a command line."""
    dst, env, i = [], None, 0
    while i < len(a):
        o = a[i]
        if o in ('--bind', '--ro-bind', '--dev-bind', '--symlink'):
            dst.append(a[i + 2])
            i += 3
        elif o in ('--tmpfs', '--dir', '--proc'):
            dst.append(a[i + 1])
            i += 2
        elif o == '--clearenv':
            env = {}
            i += 1
        elif o == '--setenv':
            env[a[i + 1]] = a[i + 2]
            i += 3
        elif o == '--unsetenv':
            env.pop(a[i + 1], None)
            i += 2
        else:
            i += 1
    return dst, env


def holds(a, part):
    return any(a[i:i + len(part)] == part for i in range(len(a) - len(part) + 1))


both_p, both_d, both = site_file('both')
said_p, said_d, _ = site_file('said-both', 'both')
codex_p, codex_d, codex = site_file('codex', 'codex', drop=siteconf.TOOL_KEYS['claude'])
claude_p, claude_d, claude = site_file('claude', 'claude', drop=siteconf.TOOL_KEYS['codex'])
shutil.rmtree(claude_d / 'made-codex')              # the machine with Claude Code alone has no Codex package at all
os.unlink(codex_d / 'made-tools' / 'claude')        # ... and the one with the Codex CLI alone no Claude binary

# ---------------------------------------------------------------- 1. nothing chosen: both tools, as before
for script in (BOX, BOX2):
    a = args(script, both_p, both_d)
    M = both_d
    # the statement of v0.1.0 (node/box.sh:44-47, node/box2.sh the same), with this site's values
    old = ['--bind', str(W), B + '/work', '--bind', str(H), B + '/.codex', '--bind', str(H), B + '/.claude',
           '--tmpfs', B + '/.codex/plugins', '--tmpfs', B + '/.codex/cache',
           '--bind', str(C / 'cache'), B + '/.cache', '--bind', str(C / 'nv'), B + '/.nv',
           '--ro-bind', str(M / 'made-blender'), B + '/blender', '--ro-bind', str(M / 'made-codex'), B + '/codex', '--ro-bind', KIT, B + '/kit']
    assert holds(a, old), (script.name, a)
    assert holds(a, ['--ro-bind', str(M / 'made-tools' / 'claude'), B + '/bin/claude']), a
    dst, env = read(a)
    assert a.count('--clearenv') == 1 and '--unsetenv' not in a and list(env) == BEFORE, (script.name, list(env))
    assert env['PATH'] == '%s/codex/bin:%s/codex/codex-path:%s/bin:%s/blender:%s/kit:/usr/local/bin:/usr/bin:/bin' % (B, B, B, B, B), env['PATH']
    assert env['CLAUDE_CONFIG_DIR'] == B + '/.claude' and env['HOME'] == B
    assert a[-1] == 'true'
    # the key written out as `both`, and the argument that says `both`: the same command line
    b = args(script, said_p, said_d)
    assert [x.replace(str(said_d), str(M)) for x in b] == a, 'models.mode "both" changes the command line of %s' % script.name
    assert args(script, both_p, both_d, tools='both') == a, '--tools=both changes the command line of %s' % script.name
    # a caller whose shell has the two names set: nothing chosen stays nothing chosen
    for word in ('codex', 'claude', 'both', 'fable', ''):
        assert args(script, both_p, both_d, dict(BOX_TOOLS=word, SITE_MODELS=word, SITE_BACKEND='local')) == a, \
            'a variable of the caller (%r) changes the command line of %s on a site that chose no mode' % (word, script.name)
a3 = args(BOX3, both_p, both_d)
assert holds(a3, ['--bind', str(W), B + '/work', '--bind', str(H), B + '/.codex', '--tmpfs', B + '/.codex/plugins', '--tmpfs', B + '/.codex/cache',
                  '--bind', str(C / 'cache'), B + '/.cache', '--bind', str(C / 'nv'), B + '/.nv',
                  '--ro-bind', str(both_d / 'made-blender'), B + '/blender', '--ro-bind', str(both_d / 'made-codex'), B + '/codex',
                  '--bind', str(W / 'harness' / 'kit'), B + '/kit']), a3
assert [x.replace(str(said_d), str(both_d)) for x in args(BOX3, said_p, said_d)] == a3
assert args(BOX3, both_p, both_d, dict(BOX_TOOLS='codex', SITE_MODELS='codex')) == a3

# ---------------------------------------------------------------- 2. codex
for script in (BOX, BOX2):
    for what, p, d, tools in (('the site', codex_p, codex_d, None), ('the site, and the argument says both', codex_p, codex_d, 'both'),
                              ('one run on a site with both', both_p, both_d, 'codex')):
        a = args(script, p, d, tools=tools)
        dst, env = read(a)
        assert B + '/.codex' in dst and B + '/codex' in dst and B + '/work' in dst and B + '/kit' in dst, (what, dst)
        assert not [x for x in dst if x.startswith(B + '/.claude') or x == B + '/bin/claude'], (script.name, what, dst)
        assert not [x for x in a if 'made-tools/claude' in x], 'the Claude binary is named in the command line (%s, %s)' % (script.name, what)
        assert list(env) == [v for v in BEFORE if v not in CLAUDE_VARS], (script.name, what, list(env))
        assert '/codex/bin' in env['PATH'], env['PATH']
        assert holds(a, ['--bind', str(H), B + '/.codex', '--tmpfs', B + '/.codex/plugins', '--tmpfs', B + '/.codex/cache'])

# ---------------------------------------------------------------- 3. claude
for script in (BOX, BOX2):
    for what, p, d, tools in (('the site', claude_p, claude_d, None), ('the site, and the argument says both', claude_p, claude_d, 'both'),
                              ('one run on a site with both', both_p, both_d, 'claude')):
        a = args(script, p, d, tools=tools)
        dst, env = read(a)
        assert B + '/.claude' in dst and B + '/bin/claude' in dst and B + '/work' in dst and B + '/kit' in dst, (what, dst)
        assert not [x for x in dst if x.startswith(B + '/.codex') or x == B + '/codex'], (script.name, what, dst)
        assert not [x for x in a if 'made-codex' in x], 'the Codex package is named in the command line (%s, %s)' % (script.name, what)
        assert list(env) == BEFORE and 'codex' not in env['PATH'] and env['PATH'] == '%s/bin:%s/blender:%s/kit:/usr/local/bin:/usr/bin:/bin' % (B, B, B), env
        assert env['CLAUDE_CONFIG_DIR'] == B + '/.claude'
a = args(BOX3, claude_p, claude_d)                   # the sandbox of the tests on a machine without the Codex CLI: no package is bound
assert not [x for x in a if 'made-codex' in x] and B + '/codex' not in read(a)[0] and B + '/work' in read(a)[0] and B + '/kit' in read(a)[0], a
assert args(BOX3, claude_p, claude_d, dict(BOX_TOOLS='codex', SITE_MODELS='codex')) == a

# ---------------------------------------------------------------- 4. never more than the site has; a word that is no mode
for script in (BOX, BOX2):
    for more in (None, dict(BOX_TOOLS='claude', SITE_MODELS='claude'), dict(BOX_TOOLS='both', SITE_MODELS='both')):
        a = args(script, codex_p, codex_d, more, tools='claude')
        assert B + '/.claude' not in read(a)[0] and B + '/.codex' in read(a)[0], 'a site with the Codex CLI alone was widened (%s)' % more
        assert args(script, codex_p, codex_d, more) == args(script, codex_p, codex_d), 'a variable of the caller changes the sandbox of a site with one tool'
    for more in (None, dict(BOX_TOOLS='codex', SITE_MODELS='codex'), dict(BOX_TOOLS='both', SITE_MODELS='both')):
        a = args(script, claude_p, claude_d, more, tools='codex')
        assert B + '/.codex' not in read(a)[0] and B + '/.claude' in read(a)[0], 'a site with Claude Code alone was widened (%s)' % more
    p = box(script, both_p, both_d, tools='fable')
    assert p.returncode == 78 and '--tools must be both, codex or claude (found fable)' in p.stderr and p.stdout == '', (p.returncode, p.stdout, p.stderr)

# ---------------------------------------------------------------- 5. the variables of the caller
KEYS = {v: SECRET for v in PAID}
KEYS.update(SOME_OTHER_VARIABLE='made-up-other', AWS_SECRET_ACCESS_KEY=SECRET, GH_TOKEN=SECRET, BOX_TOOLS='both', SITE_MODELS='both')
runs = {mode: site_file('runs-' + mode, None if mode == 'both' else mode, runs=True) for mode in ('both', 'codex', 'claude')}
seen = {}
for mode, (p, d, _) in runs.items():
    for script in (BOX, BOX2, BOX3):
        got = box(script, p, d, dict(KEYS, CUDA_VISIBLE_DEVICES='0'), cmd=('env',))
        assert got.returncode == 0, (mode, script.name, got.stderr[-600:])
        names = sorted(line.partition('=')[0] for line in got.stdout.split('\n') if '=' in line)
        assert not [n for n in names if n in KEYS], 'a session in %s (%s) sees %s' % (script.name, mode, [n for n in names if n in KEYS])
        assert SECRET not in got.stdout and 'made-up-other' not in got.stdout, 'a value of the caller reached a session in %s (%s)' % (script.name, mode)
        seen[mode, script.name] = names
        if script != BOX3:
            want = [v for v in BEFORE if not (mode == 'codex' and v in CLAUDE_VARS)] + ['CUDA_VISIBLE_DEVICES']
            assert names == sorted(want), (mode, script.name, names)
# one run on a site with both (--tools, as the node agent gives it): the same
p, d, _ = runs['both']
for tool in ('codex', 'claude'):
    got = box(BOX, p, d, KEYS, cmd=('env',), tools=tool)
    names = sorted(line.partition('=')[0] for line in got.stdout.split('\n') if '=' in line)
    assert got.returncode == 0 and not [n for n in names if n in KEYS] and 'BOX_TOOLS' not in names and SECRET not in got.stdout, (tool, names)
    assert ('CLAUDE_CONFIG_DIR' in names) == (tool == 'claude'), (tool, names)
# what box.sh hands on from the caller is a list in the program: no key is on it
for script in (BOX, BOX2):
    line = [ln for ln in script.read_text().splitlines() if ln.startswith('for v in ') and ln.rstrip().endswith('; do')]
    assert len(line) == 1, script.name
    passed = line[0][len('for v in '):].rsplit(';', 1)[0].split()
    assert 'CUDA_VISIBLE_DEVICES' in passed and not [v for v in passed if v in PAID or any(w in v.upper() for w in ('KEY', 'TOKEN', 'SECRET', 'AUTH', 'BASE_URL'))], passed

shutil.rmtree(tmp, ignore_errors=True)
print('port_pm3_box ok: both tools as on 84f8122 when nothing is chosen; codex and claude show one tool and nothing of the other (by the site '
      'and by --tools, never by a variable of the caller); a site with one tool is not widened; a stand-in session in box.sh, box2.sh and '
      'tests/box3.sh sees none of the %d variables of the caller in any mode (it sees: %s)' % (len(KEYS), ', '.join(seen['both', 'box.sh'])))
