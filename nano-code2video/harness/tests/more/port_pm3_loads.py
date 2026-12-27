# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""port: a run of slurm with both model tools loads common/needs.py nowhere (one model tool: where it is loaded).

common/needs.py is asked by four programs: node/hold.py, pool/mkrun.py, node/mkchome.py, pool/morehomes.py. Each
loads it inside the lines that ask it, and only a run or a site with ONE model tool reaches those lines. So a run
of slurm with both tools loads no module that v0.1.0 does not load. This test holds that for common/needs.py, by
run, on a made-up site (tests/more/_site_made.py) with made-up logins in a fresh folder. No real login is near it
and no session is started.

  La  node/mkchome.py as a run of both starts it (no option): not loaded. The control, with --tokens-only: loaded
  Lb  pool/mkrun.py makes a run of both tools: not loaded. The control, a run of one tool: loaded
  Lc  pool/morehomes.py adds homes to the run of both: not loaded. The control, to a run of one tool: loaded
  Lch the same start for the run of both loads neither node/hold.py nor common/ask.py (v0.1.0's does not): the
      run's stamp is asked first, and a run without one needs nothing of the hold. The control: a run with a stamp
  Ld  node/hold.py POOL status: not loaded
  Ldf the functions of node/hold.py a run of both reaches (site_tools, claude_expiry, session_login as a session
      of both gets its login, probe on a stand-in pool): not loaded. The control, site_tools on a site of one tool: loaded
  Le  the modules the scheduler and the node begin with (lib, hold, homes, usage, records), loaded: not loaded
  Lu  usage.py loaded by a reader (report.py, the node agent): no module of the tree but itself is loaded, so
      siteconf.py is not (v0.1.0's usage.py loads none); and usage.stamp of a run WITHOUT a stamp answers {} and
      still loads none. The control: usage.stamp of a run that has a stamp loads siteconf.py
  Lp  usage.py started as a program on a run without a stamp (every key absent): siteconf.py is NOT loaded, nor
      common/needs.py, and no group folder of the tree is listed (os.listdir is watched). STATED: of the tree's
      modules c2vtree.py alone is loaded, at the program's start, which v0.1.0's usage.py does not load (the
      words of a run with a stamp are in a group folder, and tests/more/tree_names.py holds that such a program
      begins its command line with it). The control: a run whose stamp says codex loads siteconf.py and
      common/needs.py, says its mode, and the group folders are listed
  Lt  by the text: no program file of the tree loads needs where the file is loaded (its top level, `try` blocks
      of it included; a block under an `if` and the body of a function are not the top level), and no road of such
      loads leads to it from sched.py, drivers/film.py, node/agent.py, pool/supply.py, report.py, usage.py; and
      usage.py leads to no siteconf.py by such loads

With the word --list after the tree nothing is asserted: the tree's own modules that each of La to Le loaded are
printed, one line a row (LOADED), and every module the process had loaded, the system's too (EVERY), so that two
trees can be laid side by side (the controls and Lt are left out, and a
function the tree does not have is not called).
A message of this file that names a commit by its id names the tree its expectation was measured on: the internal id of the tree the public v0.1.0 was made from, which does not resolve in this repository."""
import ast
import base64
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

for k in list(os.environ):
    if k.startswith('PILOT_') or k in ('BOX_TOOLS', 'BOX_KIT', 'BOX_RO'):
        del os.environ[k]
tree = Path(sys.argv[1]).resolve()
LIST = '--list' in sys.argv[2:]
sys.path.insert(0, str(tree))
sys.path.insert(0, str(tree / 'tests' / 'more'))
import siteconf  # noqa: E402
import _site_made  # noqa: E402
import c2vtree  # noqa: E402,F401

made = Path(tempfile.mkdtemp(prefix='port_pm3_loads-')).resolve()
M = made / 'site'
site_p, site = _site_made.write(M, siteconf.KINDS)
py = M / 'made-blender' / '4.5' / 'python' / 'bin'      # the nodes' Python of this made-up site: the one that runs this test
py.mkdir(parents=True)
(py / 'python3.11').write_text('#!/bin/sh\nexec "%s" "$@"\n' % sys.executable)
os.chmod(py / 'python3.11', 0o755)
(M / 'made-codex' / 'bin').mkdir()
(M / 'made-codex' / 'bin' / 'codex').write_text('#!/bin/sh\necho made-codex\n')
os.environ[siteconf.ENV] = str(site_p)
os.environ['PATH'] = '%s:%s' % (M / 'bin', os.environ['PATH'])      # the shell programs call `python3`
NOW = time.time()


def jwt(claims, mark):
    b = lambda o: base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip('=')      # noqa: E731
    return '%s.%s.%s' % (b(dict(alg='none')), b(claims), mark)


# made-up logins, written here and read by the tree's programs alone
CODEX = dict(OPENAI_API_KEY='sk-made-up-key', last_refresh='2026-01-01T00:00:00Z',
             tokens=dict(id_token=jwt(dict(sub='made-up-subject'), 'MADE-UP-ID'), access_token=jwt(dict(exp=NOW + 24 * 3600), 'MADE-UP-ACCESS'),
                         refresh_token='MADE-UP-REFRESH', account_id='made-account-id'))
CLAUDE = dict(claudeAiOauth=dict(accessToken='MADE-UP-CLAUDE-ACCESS', refreshToken='MADE-UP-CLAUDE-REFRESH', expiresAt=(NOW + 300 * 60) * 1000,
                                 refreshTokenExpiresAt=(NOW + 9e6) * 1000, scopes=['made:scope'], subscriptionType='made-max'))
Path(site['logins']['codex']).write_text(json.dumps(CODEX))
Path(site['logins']['claude']).write_text(json.dumps(CLAUDE))
ONE = {}
if not LIST:
    for m in siteconf.TOOLS:                           # the same made-up site with one model tool: for the controls
        ONE[m] = {siteconf.ENV: str(M / ('site.%s.json' % m))}
        (M / ('site.%s.json' % m)).write_text(json.dumps(dict(site, models=dict(site['models'], mode=m)), indent=1))

# What a program has loaded of the tree when it ends: printed by the process itself, below whatever the program printed.
TAIL = ('    import os\n'
        '    print("\\nMODULES " + " ".join(sorted(n for n, m in list(sys.modules.items()) if (getattr(m, "__file__", None) or "").startswith(TREE + os.sep))))\n'
        '    print("EVERY " + " ".join(sorted(sys.modules)))\n')
PROGRAM = 'import sys, runpy\nTREE = sys.argv[1]\nsys.argv = sys.argv[2:]\ntry:\n    runpy.run_path(sys.argv[0], run_name="__main__")\nfinally:\n' + TAIL
LINES = 'import sys\nfrom pathlib import Path\nTREE = sys.argv[1]\nsys.path.insert(0, TREE)\nimport c2vtree\ntry:\n%s\nfinally:\n' + TAIL


def ran(code, *args, ok=None if LIST else True, env=None):
    """The tree's modules a process had loaded at its end, and the process."""
    p = subprocess.run([sys.executable, '-B', '-c', code, str(tree)] + [str(a) for a in args], capture_output=True, text=True, env=dict(os.environ, **(env or {})), timeout=600)
    lines = [x for x in p.stdout.splitlines() if x.startswith('MODULES ')]
    EVERY[:] = [x for x in p.stdout.splitlines() if x.startswith('EVERY ')][-1:]
    assert ok is None or (p.returncode == 0) == ok, (args, p.returncode, p.stdout[-600:], p.stderr[-900:])
    assert len(lines) == 1, (args, p.returncode, p.stdout[-600:], p.stderr[-900:])
    return lines[0].split()[1:], p


def program(name, *args, **kw):
    return ran(PROGRAM, c2vtree.find(name, tree), *args, **kw)


def lines(text, *args, **kw):
    return ran(LINES % '\n'.join('    ' + x for x in text.split('\n')), *args, **kw)


pool = made / 'pool'
pool.mkdir()
rows, done, EVERY = [], [], []      # (EVERY: the last process's line of every module it had loaded, the system's too, for --list)


def row(name, mods, what):
    rows.append((name, mods, EVERY[0].split()[1:] if EVERY else []))
    if not LIST:
        assert 'needs' not in mods, '%s: %s: common/needs.py was loaded (%s)' % (name, what, ' '.join(mods))
        done.append('%s %s: common/needs.py is not loaded (%d modules of the tree are)' % (name, what, len(mods)))


def control(name, mods, what):
    assert 'needs' in mods, '%s, the control: %s: common/needs.py was NOT loaded, so the row above it would not see it either (%s)' % (name, what, ' '.join(mods))
    done[-1] += '; the control (%s): loaded' % what


# ---------------------------------------------------------------- La: the copy of the Claude login for a session
row('La', program('mkchome.py', made / 'c-both')[0], 'node/mkchome.py without an option, as a run of both tools starts it')
if not LIST:
    control('La', program('mkchome.py', made / 'c-one', '--tokens-only')[0], 'with --tokens-only')

# ---------------------------------------------------------------- Lb: a run is made
row('Lb', program('mkrun.py', pool, 'plain', '--hi', '3', '--med', '3', '--hold')[0], 'pool/mkrun.py makes a run of both tools')
if not LIST:
    control('Lb', program('mkrun.py', pool, 'cx', '--hi', '3', '--med', '3', '--hold', '--config', json.dumps(dict(models='codex')))[0], 'a run with `models`: "codex"')

# ---------------------------------------------------------------- Lc: homes are added
plain = program('morehomes.py', pool / 'plain', '--med', '2')[0]
row('Lc', plain, 'pool/morehomes.py adds homes to the run of both tools')
if not LIST:
    (pool / 'cx' / siteconf.MADE).write_text(json.dumps(dict(backend='slurm', models='codex')))      # (what mkrun.py writes for a run with one tool, where this branch is joined with those lines)
    stamped = program('morehomes.py', pool / 'cx', '--med', '2')[0]
    control('Lc', stamped, 'homes added to a run whose stamp says codex')
    # Lch: the run of both has no stamp, and node/hold.py (with common/ask.py, which it loads) is asked for a run with a stamp alone
    assert 'hold' not in plain and 'ask' not in plain, 'Lch: pool/morehomes.py for a run of both tools loaded node/hold.py or common/ask.py (%s)' % ' '.join(plain)
    assert 'hold' in stamped, 'Lch, the control: a run with a stamp: node/hold.py was NOT loaded (%s)' % ' '.join(stamped)
    done.append('Lch pool/morehomes.py for the run of both tools: node/hold.py and common/ask.py are not loaded; the control (a run whose stamp says codex): node/hold.py is loaded')

# ---------------------------------------------------------------- Ld: the hold
row('Ld', program('hold.py', pool, 'status')[0], 'node/hold.py POOL status')
calls = ['import hold, homes',
         'tools = hold.site_tools() if hasattr(hold, "site_tools") else None',
         'hold.claude_expiry()',
         'h = homes.write_home(Path(sys.argv[2]), b"{}", homes.TOML % ("made-codex-model", "high"))',
         'assert hold.session_login(h) is True',
         'pool2 = Path(sys.argv[3]); pool2.mkdir(); (pool2 / "fake").write_text("")',      # (a stand-in pool: the probe asks no model)
         'print("PROBE", hold.probe(pool2, "codex"))',
         'print("TOOLS", tools)']
mods, p = lines('\n'.join(calls), made / 'h-both', made / 'pool2')
row('Ldf', mods, 'the functions of node/hold.py a run of both reaches (site_tools, claude_expiry, session_login, probe on a stand-in pool)')
if not LIST:
    assert 'TOOLS %r' % (siteconf.TOOLS,) in p.stdout and 'PROBE ok' in p.stdout, p.stdout
    mods, p = lines('import hold\nprint("TOOLS", hold.site_tools())', env=ONE['codex'])
    assert "TOOLS ('codex',)" in p.stdout, p.stdout
    control('Ldf', mods, 'site_tools on a site whose `models.mode` is codex')

# ---------------------------------------------------------------- Le: the modules the scheduler and the node begin with
row('Le', lines('import lib, hold, homes, usage, records')[0], 'lib, hold, homes, usage and records, loaded')

# ---------------------------------------------------------------- Lu: a reader that loads usage.py
mods = lines('import usage')[0]
rows.append(('Lu', mods, EVERY[0].split()[1:] if EVERY else []))
if not LIST:
    assert mods == ['c2vtree', 'usage'], 'Lu: usage.py, loaded by a reader, loaded more of the tree than itself: %s' % ' '.join(mods)
    mods, p = lines('import usage\nprint("STAMP", usage.stamp([Path(sys.argv[2])]))', pool)
    assert mods == ['c2vtree', 'usage'] and 'STAMP {}' in p.stdout, 'Lu: usage.stamp of a folder without a stamp loaded more of the tree, or did not answer {}: %s; %s' % (
        ' '.join(mods), p.stdout[-300:])
    (made / 'stamped').mkdir()
    (made / 'stamped' / siteconf.MADE).write_text(json.dumps(dict(backend='slurm', models='codex')))
    mods, p = lines('import usage\nprint("STAMP", usage.stamp([Path(sys.argv[2])]))', made / 'stamped')
    assert 'siteconf' in mods and "STAMP {'backend': 'slurm', 'models': 'codex'}" in p.stdout, (mods, p.stdout[-300:])
    done.append('Lu usage.py loaded by a reader (report.py, the node agent): no module of the tree but itself is loaded; usage.stamp of a folder without a '
                'stamp answers {} and loads no module of the tree either; the control (usage.stamp of a folder with a stamp): siteconf.py is loaded there')

    # ------------------------------------------------------------ Lp: usage.py started as a program
    # As `python3 usage.py RUN` starts it: the folder of the file is first on sys.path. The tree's finder (c2vtree.py) lists the group
    # folders with os.listdir when a name is asked that the root does not have: that call is watched here, in the process itself.
    LISTS = ('import os, sys, runpy\nTREE = sys.argv[1]\nsys.argv = sys.argv[2:]\nsys.path[0] = os.path.dirname(sys.argv[0])\nSEEN = []\n'
             'def listed(p=".", real=os.listdir):\n    SEEN.append(os.path.abspath(os.fspath(p)))\n    return real(p)\nos.listdir = listed\n'
             'try:\n    runpy.run_path(sys.argv[0], run_name="__main__")\nfinally:\n'
             '    print("\\nLISTED " + " ".join(sorted({os.path.relpath(p, TREE) for p in SEEN if p.startswith(TREE + os.sep)})))\n' + TAIL)
    DATA = tree / 'tests' / 'data' / 'pool'

    def used(name, stamp=None):
        """A run as its node left it: one Codex session (made-up records of the tree's test data)."""
        r = made / name
        d = r / 's' / 'A'
        (d / 'log').mkdir(parents=True)
        (d / 'log' / 'events.jsonl').write_text((DATA / 'codex_ok.jsonl').read_text())
        f = d / 'home/sessions/2026/12/19/rollout-2026-12-19T10-00-00-0000.jsonl'
        f.parent.mkdir(parents=True)
        f.write_text((DATA / 'rollout.jsonl').read_text())
        (r / 'q/done').mkdir(parents=True)
        (r / 'q/done/A.json').write_text(json.dumps(dict(name='A', rc=0, kind='codex', start=NOW - 600, end=NOW, node='made-node')))
        (r / 'sched.json').write_text(json.dumps(dict(script='sched.py')))
        (r / 'config.json').write_text('{}')
        if stamp:
            (r / siteconf.MADE).write_text(json.dumps(stamp))
        return r

    def listed(run):
        mods, p = ran(LISTS, c2vtree.find('usage.py', tree), run)
        return mods, [x for x in p.stdout.splitlines() if x.startswith('LISTED')][-1].split()[1:], p.stdout

    mods, seen, text = listed(used('u-plain'))
    assert '1 runs, 1 session folders' in text, text[-600:]
    assert 'siteconf' not in mods and 'needs' not in mods, 'Lp: usage.py, started as a program on a run without a stamp, loaded %s' % ' '.join(mods)
    plain = sorted(m for m in mods if m not in ('usage', '__main__'))
    assert plain == ['c2vtree'], 'Lp: usage.py, started as a program on a run without a stamp: the modules of the tree it loaded are %s, not c2vtree alone' % ' '.join(mods)
    assert seen == [], 'Lp: usage.py, started as a program on a run without a stamp, listed group folders of the tree: %s' % ' '.join(seen)
    mods, seen, text = listed(used('u-codex', dict(backend='slurm', models='codex')))
    assert 'siteconf' in mods and 'needs' in mods and 'common' in seen and 'models: codex, backend: slurm' in text, (
        'Lp, the control: a run whose stamp says codex: siteconf.py or common/needs.py was not loaded, no group folder was seen listed, or the mode is '
        'not said (%s; %s; %s)' % (' '.join(seen), ' '.join(mods), text[-300:]))
    done.append('Lp usage.py started as a program on a run without a stamp: siteconf.py and common/needs.py are not loaded and no group folder of the tree '
                'is listed; STATED: of the tree\'s modules c2vtree.py alone is loaded (%s), which 84f8122\'s usage.py does not load; the control (a run whose '
                'stamp says codex): siteconf.py and common/needs.py are loaded, the mode is said, %d group folders are listed' % (' '.join(plain), len(seen)))

if LIST:
    for name, mods, every in rows:
        print('LOADED %s %s' % (name, ' '.join(mods)))
        print('EVERY %s %s' % (name, ' '.join(every)))
    sys.exit(0)


# ---------------------------------------------------------------- Lt: by the text
def loads(path):
    """The module names a file loads where it is loaded: `import` and `from` statements of its body, and of `try`
    blocks of it (their handlers and their else too). A block under an `if` and a function's body are not that."""
    out, todo = set(), list(ast.parse(Path(path).read_text()).body)
    while todo:
        node = todo.pop()
        if isinstance(node, ast.Import):
            out |= {a.name.split('.')[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            out.add(node.module.split('.')[0])
        elif isinstance(node, ast.Try):
            todo += node.body + node.orelse + node.finalbody + [x for h in node.handlers for x in h.body]
    return out


every = [p for p in sorted(tree.rglob('*.py')) if 'tests' not in p.relative_to(tree).parts and not any(x.startswith('.') or x == '__pycache__' for x in p.relative_to(tree).parts)]
files = {p.stem: p for p in every}
assert 'needs' in files and len(every) > 50, len(every)


def road(start):
    """Every module name the file START leads to by loads made where a file is loaded."""
    seen, todo = set(), [start]
    while todo:
        q = todo.pop()
        for name in loads(q) - seen:
            seen.add(name)
            if name in files:
                todo.append(files[name])
    return seen


# A file that loads common/needs.py where the file itself is loaded is a program of its own that asks it at every start. It is said by
# name in the row's line. None of the programs a run starts is such a file, and no other Python file of the tree leads to one by
# loads made where a file is loaded: so no run loads common/needs.py by loading another module. (The four programs of this part
# load it inside the lines that ask it.) This row reads Python files only: a shell file that names such a program in an `import`
# is said by name too, and what it does there is held by the rows of that shell file, not by this one.
STARTS = ('sched.py', 'drivers/film.py', 'node/agent.py', 'pool/supply.py', 'report.py', 'usage.py',
          'node/hold.py', 'pool/mkrun.py', 'pool/morehomes.py', 'node/mkchome.py', 'common/lib.py')
top = sorted(str(p.relative_to(tree)) for p in every if 'needs' in loads(p))
inside = sorted(str(p.relative_to(tree)) for p in every if p.stem != 'needs' and any(
    isinstance(n, ast.Import) and any(a.name == 'needs' for a in n.names) for n in ast.walk(ast.parse(p.read_text()))) and str(p.relative_to(tree)) not in top)
assert {'node/hold.py', 'pool/mkrun.py', 'node/mkchome.py', 'pool/morehomes.py'} <= set(inside), 'the four programs load it inside the lines that ask it: %s' % inside
for start in STARTS:
    seen = road(tree / start)
    assert 'needs' not in seen and len(seen) > 5, '%s: a road of loads leads to common/needs.py (%d modules)' % (start, len(seen))
led = sorted(str(p.relative_to(tree)) for p in every if str(p.relative_to(tree)) not in top and 'needs' in road(p))
assert led == [], 'a road of loads made where a file is loaded leads to common/needs.py from: %s' % led
assert 'siteconf' not in road(tree / 'usage.py'), 'usage.py: a road of loads made where a file is loaded leads to siteconf.py'
said = ', '.join(STARTS)
if top:
    shells = sorted(str(q.relative_to(tree)) for q in tree.rglob('*.sh') if 'tests' not in q.relative_to(tree).parts and any(
        re.search(r'\bimport\b[^\n#]*\b%s\b' % re.escape(Path(t).stem), q.read_text(errors='replace')) for t in top))
    done.append('Lt by the text: of the %d program files of the tree, %s loads common/needs.py where the file is loaded (a program of its own: no other Python file of '
                'the tree loads it where that file is loaded; shell files that name it in an `import`, which this row does not read: %s); '
                'from each of the other %d files, the programs a run starts among them (%s), no road of such loads leads to common/needs.py '
                '(%d load it inside a block or a function: %s)' % (len(every), ', '.join(top), ', '.join(shells) or 'none', len(every) - len(top), said, len(inside), ', '.join(inside)))
else:
    done.append('Lt by the text: none of the %d program files of the tree loads common/needs.py where the file is loaded, and from none of them does a road of such '
                'loads lead to it, the programs a run starts among them (%s) (%d load it inside a block or a function: %s)' % (len(every), said, len(inside), ', '.join(inside)))

done[-1] += '; usage.py leads to no siteconf.py by such loads'
for line in done:
    print(line)
print('PASS port_pm3_loads: %d rows' % len(done))
