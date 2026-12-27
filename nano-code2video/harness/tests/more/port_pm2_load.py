# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Loading common/onemodel.py runs three imports that lib has loaded already, constants and definitions, and
nothing else.

Many programs load this module on the path of a run of both models (most of them through `import lib`), so what
its load does is listed, and held here so that it cannot grow in silence:

1. Its module level, read with ast, holds only:
     the docstring;
     `import sys`, `from pathlib import Path`, `import siteconf`, each once;
     assignments of a constant to one name: a string, a number, None, a tuple of constants; `dict(...)` with
     keyword constants only, under the two names NAMES and STRENGTH;
     definitions: a function without a decorator and without an annotation whose defaults are constants; a
     class without a base, a keyword or a decorator whose body is a docstring and such functions.
   Anything else fails: a call, an assignment of something computed, another import, an `if`, a `try`, a loop,
   a `with`, a decorator, a default or an annotation that is evaluated when the module loads, a statement in the
   body of a class. The check is shown its own plants first: the module's text with one such statement added
   must be refused, each of them (PLANTS).

2. In a fresh process with no site file in reach and no run (lib is not loaded), after the three imports the
   module makes (and c2vtree, which finds the programs by their flat names), `import onemodel`
     opens no file but its own source or its kept bytecode (Python's audit event `open`: every open of the
     process, by any door);
     loads no module but itself;
     asks nothing else of the file system than the import system does for any module: it lists the folders it
     searches, and it may make `__pycache__` beside the source and put the bytecode there.
   It is loaded twice, in two processes: the second finds what the first kept, where the tree can be written.
   The watch is shown plants by itself, where part 1 has no say: a copy of the module under another name, with
   a line at its end that opens another file, and one that imports a module nothing has loaded, are loaded the
   same way, and each is seen.

3. A READER that has not loaded lib (report.py: checks/closure.py loads this module while report.py loads
   closure) has not loaded siteconf either. There the load of onemodel is the load of siteconf and its own file,
   and nothing else: in a process that has loaded what report.py has loaded at that moment, `import onemodel`
   loads the modules that `import siteconf` alone loads there (siteconf and what siteconf imports and the
   process did not have yet), and itself; it opens the files those modules are loaded from, and its own. The two
   loads are made in two processes and compared; the last line names the modules.

What it does not see: a file that is asked about without being opened (os.stat raises no audit event; the tests
port_pm2_start.py and the strace probes of the node jobs count those for the programs' questions), and what a
FUNCTION of the module does when it is called (the other tests of this part).

No session, no Blender.   python3 port_pm2_load.py TREE"""
import ast
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

IMPORTS = ('import sys', 'from pathlib import Path', 'import siteconf')
DICTS = ('NAMES', 'STRENGTH')
PLANTS = ("print('loaded')", 'len(TOOLS)', 'LATE = len(TOOLS)', 'LATE = TOOLS', "LATE = 'a' + 'b'", "LATE = '%s' % 1", 'LATE = (1, len(TOOLS))', 'LATE = [1, 2]',
          "LATE = {'a': 1}", "LATE = dict(a='b')", 'NAMES = dict(a=len(TOOLS))', "NAMES = dict({'a': 1})", 'A = B = 1', 'LATE: int = 1', "FIELD += 'x'",
          'import json', 'import os', 'import sys, os', 'from pathlib import Path, PurePath', 'from pathlib import *', 'import siteconf as other',
          'if TOOLS:\n    LATE = 1', 'try:\n    LATE = 1\nexcept Exception:\n    LATE = 2', 'for LATE in TOOLS:\n    pass', 'while False:\n    pass',
          'with open(__file__) as LATE:\n    pass', 'lambda: 0', 'del FIELD', 'assert TOOLS', 'global LATE',
          '@staticmethod\ndef late():\n    pass', 'def late(x=len(TOOLS)):\n    pass', 'def late(*, x=open):\n    pass', 'def late(x: int = 1):\n    pass',
          'def late() -> int:\n    pass', 'async def late():\n    pass', 'class Late(dict):\n    pass', 'class Late(metaclass=type):\n    pass',
          '@staticmethod\nclass Late:\n    pass', 'class Late:\n    LATE = 1', 'class Late:\n    print(1)', 'class Late:\n    def late(self, x=len(TOOLS)):\n        pass',
          'class Late:\n    class Inner:\n        pass')


def const(node):
    return isinstance(node, ast.Constant) or (isinstance(node, ast.Tuple) and all(const(e) for e in node.elts))


def imported(node):
    names = ', '.join(a.name + (' as ' + a.asname if a.asname else '') for a in node.names)
    return 'import ' + names if isinstance(node, ast.Import) else 'from %s%s import %s' % ('.' * node.level, node.module or '', names)


def defined(node):
    """'' for a function that runs nothing when the module loads, else what it runs."""
    a = node.args
    every = a.posonlyargs + a.args + a.kwonlyargs + [x for x in (a.vararg, a.kwarg) if x]
    if node.decorator_list:
        return 'a decorator'
    if not all(const(d) for d in a.defaults + [d for d in a.kw_defaults if d is not None]):
        return 'a default that is computed when the module loads'
    if node.returns is not None or any(x.annotation is not None for x in every):
        return 'an annotation, which is evaluated when the module loads'
    return ''


def level(source):
    """The module level of the text: ([(line, what is not listed)], how many statements of each listed kind)."""
    bad, kinds, lines = [], Counter(), source.split('\n')
    seen = []
    for i, n in enumerate(ast.parse(source).body):
        text = lines[n.lineno - 1].strip()[:80]
        if i == 0 and isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str):
            kinds['docstring'] += 1
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            if imported(n) in IMPORTS and imported(n) not in seen:
                kinds['import'] += 1
                seen.append(imported(n))
            else:
                bad.append((n.lineno, 'an import that is not one of %s, once: %s' % (', '.join('`%s`' % x for x in IMPORTS), imported(n))))
        elif isinstance(n, ast.Assign):
            name = n.targets[0].id if len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) else None
            if name and const(n.value):
                kinds['constant'] += 1
            elif name in DICTS and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Name) and n.value.func.id == 'dict' \
                    and not n.value.args and all(k.arg and const(k.value) for k in n.value.keywords):
                kinds['dict'] += 1
            else:
                bad.append((n.lineno, 'an assignment that is not of a constant to one name: ' + text))
        elif isinstance(n, ast.FunctionDef):
            why = defined(n)
            if why:
                bad.append((n.lineno, 'def %s has %s' % (n.name, why)))
            kinds['def'] += 1
        elif isinstance(n, ast.ClassDef):
            if n.bases or n.keywords or n.decorator_list:
                bad.append((n.lineno, 'class %s has a base, a keyword or a decorator' % n.name))
            for j, m in enumerate(n.body):
                if j == 0 and isinstance(m, ast.Expr) and isinstance(m.value, ast.Constant) and isinstance(m.value.value, str):
                    continue
                if not isinstance(m, ast.FunctionDef):
                    bad.append((m.lineno, 'class %s has a statement in its body that is no function: %s' % (n.name, lines[m.lineno - 1].strip()[:80])))
                elif defined(m):
                    bad.append((m.lineno, 'def %s.%s has %s' % (n.name, m.name, defined(m))))
            kinds['class'] += 1
        else:
            bad.append((n.lineno, 'a statement that is no import, no assignment of a constant and no definition (%s): %s' % (type(n).__name__, text)))
    if kinds['import'] != len(IMPORTS):
        bad.append((0, 'the three imports are not all there: %s' % seen))
    return bad, kinds


# the process that loads the module: its three imports are loaded before, as lib has loaded them; then every open is watched
CHILD = r'''
import json, os, sys
tree, name = sys.argv[1], sys.argv[2]
sys.path.insert(0, tree)
if len(sys.argv) > 3:
    sys.path.insert(0, sys.argv[3])
import c2vtree
if os.environ.get('PORT_PM2_READER'):       # what report.py has loaded when checks/closure.py loads the module
    import glob, re, time, contextlib, math, fcntl, pathlib
    import usage
    assert 'siteconf' not in sys.modules
else:                                       # what lib has loaded: the three imports of the module
    import pathlib, siteconf
assert name not in sys.modules and 'lib' not in sys.modules and not os.path.exists(os.environ['C2V_SITE'])
seen = []
def hook(event, args):
    if event == 'open' or event.split('.')[0] in ('os', 'shutil', 'glob', 'subprocess', 'socket', 'pathlib', 'tempfile', 'fcntl', 'mmap', 'ctypes', 'urllib', 'sqlite3'):
        seen.append([event, os.fsdecode(args[0]) if args and isinstance(args[0], (str, bytes, os.PathLike)) else repr(args[:1])])
sys.addaudithook(hook)
before = set(sys.modules)
mod = __import__(name)
got, new = list(seen), sorted(set(sys.modules) - before)
open(mod.__file__).close()
assert seen[len(got):] == [['open', mod.__file__]], 'the watch does not see an open: %s' % seen[len(got):]
print('OUT ' + json.dumps(dict(seen=got, new=new, file=mod.__file__, lib='lib' in sys.modules)))
'''


def load(tree, name='onemodel', folder=None, reader=False):
    """Load the module in a fresh process with no site file and no run: what the watch saw. reader: the process
    has loaded what report.py has loaded when closure loads the module, and not siteconf."""
    with tempfile.TemporaryDirectory(prefix='port_pm2_load-') as tmp:
        env = dict(os.environ, C2V_SITE=os.path.join(tmp, 'no', 'site.json'))
        env.pop('PORT_PM2_READER', None)
        if reader:
            env['PORT_PM2_READER'] = '1'
        p = subprocess.run([sys.executable, '-c', CHILD, str(tree), name] + ([str(folder)] if folder else []), capture_output=True, text=True, timeout=120, env=env, cwd=tmp)
    out = [x for x in p.stdout.split('\n') if x.startswith('OUT ')]
    assert p.returncode == 0 and len(out) == 1, 'the module %s was not loaded (rc %s):\n%s\n%s' % (name, p.returncode, p.stdout[-800:], p.stderr[-2000:])
    return json.loads(out[0][4:])


def foreign(got, name='onemodel'):
    """What the load did that is not listed: [what]. Listed: an open of the module's own source or of its kept
    bytecode; the import system's listing of the folders it searches; its making of __pycache__ and its putting
    the bytecode there; no module loaded but the module itself."""
    src = got['file']
    cache = os.path.join(os.path.dirname(src), '__pycache__')
    kept = os.path.join(cache, name + '.')
    bad = []
    for event, path in got['seen']:
        if event == 'open' and (path == src or path.startswith(kept)):
            continue
        if event in ('os.listdir', 'os.scandir'):
            continue
        if (event == 'os.mkdir' and path == cache) or (event in ('os.rename', 'os.remove', 'os.chmod') and path.startswith(kept)):
            continue
        bad.append('%s %s' % (event, path))
    if got['new'] != [name]:
        bad.append('it loaded other modules: %s' % [m for m in got['new'] if m != name])
    if got['lib']:
        bad.append('it loaded lib')
    return bad


tree = Path(sys.argv[1]).resolve()
FILE = tree / 'common' / 'onemodel.py'
source = FILE.read_text()
problems = []

# ---------------------------------------------------------------- 1. the module level
for plant in PLANTS:                                  # the check is shown its plants: each must be refused
    bad, _ = level(source.rstrip('\n') + '\n\n\n' + plant + '\n')
    assert bad and bad[-1][0] > len(source.split('\n')) - 1, 'the check of the module level passes this statement:\n%s' % plant
bad, kinds = level(source)
problems += ['module level, line %d: %s' % x for x in bad]
print('1. the module level of common/onemodel.py: %d statements: the docstring, %d imports (%s), %d constants, %d dict(...) of constants (%s), %d functions, '
      '%d class(es); not listed: %d. %d planted statements were each refused'
      % (sum(kinds.values()), kinds['import'], '; '.join(IMPORTS), kinds['constant'], kinds['dict'], ', '.join(DICTS), kinds['def'], kinds['class'], len(bad), len(PLANTS)), flush=True)

# ---------------------------------------------------------------- 2. what the load opens
with tempfile.TemporaryDirectory(prefix='port_pm2_load-plant-') as tmp:      # the watch is shown its plants: each must be seen
    other = tree / 'c2vtree.py'
    for name, line, want in (('port_pm2_planted_open', 'open(%r).close()' % str(other), 'open %s' % other),
                             ('port_pm2_planted_import', 'import colorsys', "it loaded other modules: ['colorsys']")):
        (Path(tmp) / (name + '.py')).write_text(source.rstrip('\n') + '\n\n\n' + line + '\n')
        seen = foreign(load(tree, name, tmp), name)
        assert want in seen, 'the watch of the load does not see the planted line `%s`: %s' % (line, seen)
loads = [load(tree), load(tree)]
for i, got in enumerate(loads):
    assert got['file'] == str(FILE), 'another file was loaded as onemodel: %s' % got['file']
    problems += ['load %d: %s' % (i + 1, x) for x in foreign(got)]
opened = [sorted({'its source' if p == str(FILE) else 'its kept bytecode' for e, p in got['seen'] if e == 'open'}) for got in loads]
print('2. `import onemodel` with no site file and no run, after sys, pathlib and siteconf: the first load opened %s, the second %s; %d and %d other '
      'questions to the file system, each a listing of a folder the import system searches or its keeping of the bytecode; no module loaded but '
      'onemodel; 2 planted lines (an open of another file, an import of another module) were each seen'
      % (' and '.join(opened[0]) or 'nothing', ' and '.join(opened[1]) or 'nothing', *[sum(e != 'open' for e, _ in got['seen']) for got in loads]), flush=True)

# ---------------------------------------------------------------- 3. a reader, which has not loaded siteconf
def files(got):
    """The module files a load opened: source and kept bytecode are one file."""
    out = set()
    for event, path in got['seen']:
        if event == 'open':
            d, name = os.path.split(path)
            out.add(os.path.join(os.path.dirname(d), name.split('.')[0] + '.py') if os.path.basename(d) == '__pycache__' else path)
    return out


mine, theirs = load(tree, reader=True), load(tree, 'siteconf', reader=True)
more = sorted(set(mine['new']) - set(theirs['new']) - {'onemodel'}) + sorted(files(mine) - files(theirs) - {str(FILE)})
other = [x for x in mine['seen'] if x[0] != 'open' and x[0] not in ('os.listdir', 'os.scandir', 'os.mkdir', 'os.rename', 'os.remove', 'os.chmod')]
if more or other or 'onemodel' not in mine['new'] or 'siteconf' not in theirs['new'] or mine['lib']:
    problems.append('in a reader the load of onemodel is more than the load of siteconf and its own file: %s' % (more + other))
print('3. in a reader (what report.py has loaded when closure loads the module; siteconf not among it): `import onemodel` loads %s; `import siteconf` '
      'alone loads %s there; the files opened are those of these modules' % (', '.join(mine['new']), ', '.join(theirs['new'])), flush=True)
assert not problems, 'the load of common/onemodel.py does what is not listed (tell the coordinator before this is changed):\n  ' + '\n  '.join(problems)
print('port_pm2_load ok: the module level of common/onemodel.py is %d statements, all of them the three imports, constants and definitions; where lib is '
      'loaded, loading it opens no file but its own (source or kept bytecode) and loads no other module; in a reader that has not loaded siteconf '
      '(report.py) it loads siteconf and what siteconf imports (%s) and nothing else'
      % (sum(kinds.values()), ', '.join(m for m in mine['new'] if m != 'onemodel')))
