# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The seam of the models mode is bound for the run a process works on, and for no other (lib.bind).

lib.seat and lib.codex_off are, in a run of both tools, the functions the tree had before the modes; a stamp that
names a mode puts another function under one of the two names (tests/more/port_pm1_seam.py, part 5). That only
holds when (a) every caller asks the two by their names at the moment of the call, and (b) every program that
makes a run its own reads that run's stamp before its first question. This file holds both, and what hangs on
them:

1. Nothing takes one of the two functions. No program and no test of the tree imports them from lib, keeps one in
   a table, a default argument or a partial, or reaches for one by getattr: they are called as lib.seat(...) and
   lib.codex_off(...), and inside common/lib.py by their bare names. The rule is tried on planted sources first.
2. Every program that sets the run of its process by hand (an attribute RUN is assigned) has `lib.own_stamp()` as
   the very next statement; lib.init has release.verify and start_mode there. These are six places, named here.
   The rule fails on a seventh place without the line, and on one of the six with the line taken out.
3. Each of the five commands, started as a process of its own on a run of Codex sessions only: at that line the
   seam is bound, and the first seat asked is Codex's. The same on a run of Claude sessions only (codex_off) and
   on a run of both tools (the tree's own functions, before and after). A scheduler's start (lib.init) in a
   process of its own does the same.
4. A film whose stamp says it must not start ends as a scene does: the node agent's own loop (node/agent.py
   host()) starts the driver of a film and of a scene whose config names a mode their run was not made in; both
   end with the one line and 78, nothing is written into the run but the term of the start and that line, and the
   agent logs the end and goes on as it does for a scene. (The driver is started with this test's Python, not the
   site's.) The same for a film whose stamp.json is no stamp, or names a mode this tree does not have. The film
   says one line inside its main(), before lib.init (lib.end_as_scene()); the end is then made by the start
   itself (lib.start_mode). The name `main` of no program is bound again for it, no line of drivers/film.py
   before the modes is changed, and every other error passes the start as it is.
5. The seats a config key names. There is ONE table of them, needs.SEAT_KEYS (common/needs.py), and one of the
   keys that act on one tool only (needs.NO_EFFECT): common/lib.py has none of its own and reads these two, in a
   run of one tool only. A run without a stamp loads common/needs.py at no point of its start, lib.say_mode
   included. The defaults are the programs' own, lib.seat_name reads a key
   as its program does, and each row of a record that carries such a seat's name gets `tool` from lib.sat_by in
   the statement after the row is made (the rows of the showrunner, the editor, the revision director, the two
   versions of a hero package; the research parts are in the seam test). In a run of both tools sat_by adds
   nothing."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'tests' / 'core'))
from fixture import *
import c2vtree  # noqa: E402,F401
import ast
import contextlib
import io
import re
import siteconf

SEAM = ('seat', 'codex_off')
LIB = c2vtree.find('lib.py', tree)
BASE = dict(res=[256, 144], frames=9, view_s=1)
SLURM = lambda mode: dict(backend='slurm', models=mode)      # noqa: E731
PROGRAMS = sorted(p for p in tree.rglob('*.py') if '__pycache__' not in p.parts and p.relative_to(tree).parts[0] != 'tests')
TESTS = sorted(p for p in (tree / 'tests').rglob('*.py') if '__pycache__' not in p.parts and not p.name.startswith(('port_', '_port')))
assert len(PROGRAMS) > 150 and len(TESTS) > 300 and LIB in PROGRAMS, (len(PROGRAMS), len(TESTS))


def parsed(text):
    t = ast.parse(text)
    for n in ast.walk(t):
        for c in ast.iter_child_nodes(n):
            c.parent = n
    return t


def inside(n):
    """The function a node stands in (None at the level of the module)."""
    while getattr(n, 'parent', None) is not None:
        n = n.parent
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            return n
    return None


def own_name(fn, name):
    """Whether a function has a name of its own with this spelling (an argument, or a name it assigns)."""
    a = fn.args
    args = [x.arg for x in a.posonlyargs + a.args + a.kwonlyargs + [y for y in (a.vararg, a.kwarg) if y]]
    return name in args or any(isinstance(m, ast.Name) and m.id == name and isinstance(m.ctx, ast.Store) for m in ast.walk(fn))


def held(text, is_lib=False):
    """Every place of a source text that takes lib.seat or lib.codex_off in another way than by calling it under
    its name: (line, what). is_lib: the text is common/lib.py, where the two are bare names."""
    t = parsed(text)
    libs = {'lib'} | {a.asname for n in ast.walk(t) if isinstance(n, ast.Import) for a in n.names if a.name == 'lib' and a.asname}
    out = []
    for n in ast.walk(t):
        called = isinstance(getattr(n, 'parent', None), ast.Call) and n.parent.func is n
        if isinstance(n, ast.ImportFrom) and n.module == 'lib' and any(a.name in SEAM + ('*',) for a in n.names):
            out.append((n.lineno, 'from lib import'))
        elif isinstance(n, ast.Attribute) and n.attr in SEAM and isinstance(n.value, ast.Name) and n.value.id in libs and not called:
            out.append((n.lineno, 'lib.%s %s' % (n.attr, 'assigned' if isinstance(n.ctx, ast.Store) else 'taken')))
        elif (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ('getattr', 'setattr', 'delattr') and len(n.args) > 1
              and isinstance(n.args[0], ast.Name) and n.args[0].id in libs and isinstance(n.args[1], ast.Constant) and n.args[1].value in SEAM):
            out.append((n.lineno, n.func.id))
        elif is_lib and isinstance(n, ast.Name) and n.id in SEAM and not called:
            fn = inside(n)
            if fn is None or not own_name(fn, n.id):
                out.append((n.lineno, 'name %s' % n.id))
    return sorted(out)


def by_hand(text):
    """Every statement of a source text that assigns an attribute RUN (the run of a process is lib.C.RUN): its line,
    the function it is in, and the two statements after it in its block."""
    t = parsed(text)
    out = []
    for n in ast.walk(t):
        for field in ('body', 'orelse', 'finalbody'):
            stmts = getattr(n, field, None)
            for i, st in enumerate(stmts if isinstance(stmts, list) else []):
                targets = st.targets if isinstance(st, ast.Assign) else [st.target] if isinstance(st, (ast.AugAssign, ast.AnnAssign)) else []
                if any(isinstance(x, ast.Attribute) and x.attr == 'RUN' and isinstance(x.ctx, ast.Store) for tg in targets for x in ast.walk(tg)):
                    out.append((st.lineno, getattr(inside(st), 'name', None), [ast.unparse(s) for s in stmts[i + 1:i + 3]]))
        if (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'setattr' and len(n.args) > 1
                and isinstance(n.args[1], ast.Constant) and n.args[1].value == 'RUN'):
            out.append((n.lineno, getattr(inside(n), 'name', None), ['(setattr)']))
    return sorted(out, key=lambda x: x[0])


def unbound(text, is_lib=False):
    """The places of by_hand() that do not read the stamp of the run they bind right away."""
    return [(line, fn) for line, fn, after in by_hand(text)
            if not (after[:1] == ['lib.own_stamp()'] or (is_lib and fn == 'init' and after == ['release.verify(C.RUN)', 'start_mode()']))]


# ---------------------------------------------------------------- 1. nothing takes one of the two functions
for text, what in (('from lib import seat\n', 'from lib import'), ('from lib import *\n', 'from lib import'),
                   ('import lib\nTABLE = dict(first=lib.seat)\n', 'lib.seat taken'),
                   ('import lib\n\ndef f(x, pick=lib.codex_off):\n    return pick()\n', 'lib.codex_off taken'),
                   ('import functools\nimport lib as L\npart = functools.partial(L.seat, "claude")\n', 'lib.seat taken'),
                   ('import lib\nmine = getattr(lib, "seat")\n', 'getattr'),
                   ('import lib\nlib.seat = lambda *a, **kw: "codex"\n', 'lib.seat assigned')):
    assert [w for _, w in held(text)] == [what], (text, held(text))
assert held('import lib\nx = lib.seat("claude", author=True)\ny = lib.codex_off()\nz = [lib.seat(m) for m in ("codex", "claude")]\n') == []
assert [w for _, w in held('keep = seat\n\ndef f():\n    return seat("a")\n\ndef g(seat):\n    return seat\n', True)] == ['name seat']
src = LIB.read_text()
table = [i + 1 for i, x in enumerate(src.split('\n')) if x.startswith('SEAT = dict(seat=seat, codex_off=codex_off)')]
assert len(table) == 1, table
assert held(src, True) == [(table[0], 'name codex_off'), (table[0], 'name seat')], 'common/lib.py: the two functions are kept in lib.SEAT and nowhere else: %s' % held(src, True)
for p in PROGRAMS:
    if p != LIB:
        assert held(p.read_text()) == [], 'a program takes lib.seat or lib.codex_off instead of calling it: %s %s' % (p.relative_to(tree), held(p.read_text()))
for p in TESTS:             # a test may stand in for one of them (in a run of both tools the bind leaves that alone); none keeps one
    taken = [x for x in held(p.read_text()) if x[1] != 'lib.seat assigned' and x[1] != 'lib.codex_off assigned']
    assert taken == [], 'a test keeps lib.seat or lib.codex_off: %s %s' % (p.relative_to(tree), taken)

# ---------------------------------------------------------------- 2. every run bound by hand reads its stamp at once
PLACES = {'checks/pilots.py': [None], 'checks/realcheck.py': ['main'], 'common/lib.py': ['init'], 'drivers/proofrun.py': ['_collect_task'],
          'drivers/second.py': ['snapshot'], 'redo.py': ['check_election']}
places = {}
for p in PROGRAMS:
    text, rel = p.read_text(), str(p.relative_to(tree))
    if by_hand(text):
        places[rel] = [fn for _, fn, _ in by_hand(text)]
    assert unbound(text, p == LIB) == [], '%s binds a run by hand and does not read its stamp in the next statement (lib.own_stamp()): %s' % (rel, unbound(text, p == LIB))
assert places == PLACES, 'the programs that set the run of their process: %s' % places
# the rule sees a place without the line: each of the five commands with its line taken out, a new place, a line that comes too late
for rel, (fn,) in PLACES.items():
    text = (tree / rel).read_text()
    if rel == 'common/lib.py':
        assert [f for _, f in unbound(text.replace('    release.verify(C.RUN)\n    start_mode()', '    release.verify(C.RUN)'), True)] == ['init']
        assert [f for _, f in unbound(text, False)] == ['init'], 'what lib.init has after the line counts in common/lib.py only'
        continue
    mine = [x for x in text.split('\n') if x.strip().startswith('lib.own_stamp()')]
    assert len(mine) == 1, (rel, mine)
    assert [f for _, f in unbound(text.replace(mine[0] + '\n', ''))] == [fn], (rel, unbound(text.replace(mine[0] + '\n', '')))
assert unbound('import lib\n\ndef late(run):\n    lib.C.RUN = run\n    return lib.seat("claude")\n') == [(4, 'late')]
assert unbound('import lib\nlib.C.RUN, lib.C.S = 1, 2\nprint(1)\nlib.own_stamp()\n') == [(2, None)]
assert unbound('import lib\nif True:\n    lib.C.RUN, lib.C.CFG = 1, {}\nlib.own_stamp()\n') == [(3, None)]
assert unbound("import lib\nsetattr(lib.C, 'RUN', 1)\nlib.own_stamp()\n") == [(2, None)]
assert unbound('import lib\nlib.C.RUN, lib.C.S = 1, 2\nlib.own_stamp()\n') == []
# the stamp of a run is read by siteconf.made, which keeps it: nobody reads the file's content by itself, and only the one
# that has just written a stamp asks again (fresh=True): lib.hand_stamp, the film that hands its stamp to a scene. Who
# looks whether the file is THERE, by itself, is a list, and nobody else does:
#   pool/mkrun.py, once, before it makes a run: it refuses a folder that brings one;
#   usage.py in stamp() and poolreport.py in run_numbers(), on a tree that has them there (the part that loads siteconf.py
#   only for a run that has a stamp): each by the keeper's own look, exists() or is_symlink(), BOTH in one test, and each
#   asks siteconf.made with ONE argument, once, after it. One of the two looks alone, a read of the content, a look in
#   another function or another program, a second argument: each fails the row below
LOOKS = ('_made_now', 'read_text', 'read_json', 'open', 'load', 'loads', 'exists', 'is_file', 'stat', 'lstat', 'rj', 'read', 'read_json_p', 'lexists', 'is_symlink', 'isfile', 'access',
         'is_dir', 'isdir', 'islink', 'read_bytes', 'getmtime', 'getsize', 'samefile')
NAMES_IT = r"siteconf\.MADE|stamp\.json"


def stamp_looks(t, where=False):
    """The calls in the parsed program t that look at a stamp.json by themselves: [their text] (where: [(the function the call stands in, its text)]). A call is one when
    the file is named in the call itself (`siteconf.MADE`, 'stamp.json'), or reaches it through a name that an
    assignment binds to an expression that names the file: in the same function, or at the top of the program.
    What this cannot see: a path handed to another function as an argument and looked at there; a name bound in
    another function or module; a file name put together from parts. siteconf.py is not asked: it is the keeper."""
    held = {}
    for n in ast.walk(t):
        value = getattr(n, 'value', None)
        if isinstance(n, (ast.Assign, ast.AnnAssign, ast.NamedExpr)) and value is not None and re.search(NAMES_IT, ast.unparse(value)):
            for target in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                held.setdefault(inside(n), set()).update(x.id for x in ast.walk(target) if isinstance(x, ast.Name))
    out = []
    for n in ast.walk(t):
        if isinstance(n, ast.Call) and getattr(n.func, 'attr', getattr(n.func, 'id', None)) in LOOKS:
            through = {x.id for x in ast.walk(n) if isinstance(x, ast.Name)} & (held.get(inside(n), set()) | held.get(None, set()))
            if re.search(NAMES_IT, ast.unparse(n)) or through:
                out.append((getattr(inside(n), 'name', None), ast.unparse(n)[:80]))
    return out if where else [text for _, text in out]


def made_asks(t, others=(), keeper=False):
    """The calls in the parsed program t that ask siteconf's `made` for more than the kept answer (more than one argument, or a keyword): (taken, left), each
    [(the function the call stands in, its text)]. `left`: the calls of a function NAMED made that are another module's, by what the program itself says.
    others: the modules of the tree that define a function `made` of their own (a def at their top level; never siteconf). keeper: t is siteconf.py itself.
    - `B.made(...)` is taken, whatever B is, with one exception: B is a name that imports of one of `others` bind in this program (`import notmade`,
      `import notmade as B`, `from pkg import notmade`) and that NOTHING ELSE in the program binds, at any depth: no assignment (`notmade = siteconf` in a
      function), no parameter, no name of a loop, a with, an except or a match, no def or class, no global or nonlocal line, no other import. Only then
      does the call surely name the other module's own function. So siteconf.made(...), a module under another name (`import siteconf as B`,
      `B = siteconf`), a longer way (lib.siteconf.made), a module that has no `made` of its own (it can only hand on siteconf's) and the name of another
      module that the program also binds by hand are all taken.
    - `N(...)` is taken where N is siteconf's function: brought in by `from siteconf import made`, also under another name (`... import made as N`), or
      bound to it by an assignment (`N = siteconf.made`, `N = made`, and `N = B.made` where an assignment bound B to the module: `B = siteconf`); in
      siteconf.py its own `made`. A bare `made` that the program binds by none of these is taken too, with one exception: the program defines `made` at its
      top level, or brings it in from one of `others` (`from notmade import made`), and binds the name in no other way.
    At first the rule took every call of a function named `made` with more than one argument or a keyword, whatever its module, and no call under
    another name. Then the exception held for a name that an import of `others` binds even where the program bound it again by hand (a plant of the independent review:
    `notmade = siteconf` in a function of a program that imports notmade; the call was left out). What it cannot see: getattr(siteconf, 'made'), the
    function handed on as an argument or kept in a table, a name bound in another module or through globals(), the arguments behind a star
    (siteconf.made(*(run, True)))."""
    site, other, mine, own, hand = set(), set(), {'made'} if keeper else set(), set(), set()      # hand: the names the program binds in any other way
    for n in ast.walk(t):
        if isinstance(n, ast.Import):
            for a in n.names:
                last, name = a.name.split('.')[-1], a.asname or a.name.split('.')[0]
                if last == 'siteconf' and (a.asname or a.name == 'siteconf'):
                    site.add(name)
                elif (last if a.asname else a.name) in others:
                    other.add(name)
                else:
                    hand.add(name)
        elif isinstance(n, ast.ImportFrom):
            for a in n.names:
                name, module = a.asname or a.name, (n.module or '').split('.')[-1]
                if a.name == 'siteconf':
                    site.add(name)
                elif a.name == 'made' and module == 'siteconf':
                    mine.add(name)
                elif a.name in others:
                    other.add(name)
                elif a.name == 'made' and module in others and name == 'made':
                    own.add(name)
                else:
                    hand.add(name)
        elif isinstance(n, ast.Name) and not isinstance(n.ctx, ast.Load):
            hand.add(n.id)
        elif isinstance(n, ast.arg):
            hand.add(n.arg)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if keeper or n.name != 'made' or not any(n is top for top in t.body):
                hand.add(n.name)
        elif isinstance(n, (ast.Global, ast.Nonlocal)):
            hand.update(n.names)
        elif isinstance(n, ast.ExceptHandler) or type(n).__name__ in ('MatchAs', 'MatchStar', 'MatchMapping'):
            hand.update(x for x in (getattr(n, 'name', None), getattr(n, 'rest', None)) if isinstance(x, str))
    if not keeper and any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.name == 'made' for n in t.body):
        own.add('made')
    grew = True
    while grew:                                       # a name an assignment binds to the module siteconf, or to siteconf's function
        grew = False
        for n in ast.walk(t):
            if isinstance(n, ast.Assign):
                names = {x.id for x in n.targets if isinstance(x, ast.Name)}
            elif isinstance(n, (ast.AnnAssign, ast.NamedExpr)) and isinstance(n.target, ast.Name):
                names = {n.target.id}
            else:
                continue
            v = n.value
            if isinstance(v, ast.Name) and v.id in site:
                to = site
            elif (isinstance(v, ast.Attribute) and v.attr == 'made' and isinstance(v.value, ast.Name) and v.value.id in site) or (isinstance(v, ast.Name) and v.id in mine):
                to = mine
            else:
                continue
            if names - to:
                to.update(names)
                grew = True
    sure = other - site - hand                        # the names that are another module's, and nothing else, in this program
    taken, left = [], []
    for n in ast.walk(t):
        if not (isinstance(n, ast.Call) and (len(n.args) > 1 or n.keywords)):
            continue
        f = n.func
        if isinstance(f, ast.Attribute) and f.attr == 'made':
            hit = not (isinstance(f.value, ast.Name) and f.value.id in sure)
        elif isinstance(f, ast.Name) and (f.id in mine or f.id == 'made'):
            hit = f.id in mine or 'made' not in own or 'made' in hand
        else:
            continue
        (taken if hit else left).append((getattr(inside(n), 'name', None), ast.unparse(n)))
    return taken, left


AS_IT_IS = {}                                         # the programs of the tree, parsed once: {its name below the tree: the parsed program}
SAID = {}                                             # what the rule said of a program as it is: {(its name, the modules that define a `made`): (taken, left, looks)}


def asked(change=None):
    """The rule over every program of the tree (change: {a program: another text of it}, for a plant): (who asks siteconf.made for more than the kept answer,
    who looks at a stamp.json by itself: [(program, function, the call)], the calls of another module's `made` that were left out, the modules that define a
    `made` of their own, the parsed programs)."""
    change, trees = change or {}, {}
    for p in PROGRAMS:
        rel = str(p.relative_to(tree))
        if rel not in change and rel not in AS_IT_IS:
            AS_IT_IS[rel] = parsed(p.read_text())
        trees[rel] = parsed(change[rel]) if rel in change else AS_IT_IS[rel]
    assert not set(change) - set(trees), 'a plant names a program the tree does not have: %s' % sorted(set(change) - set(trees))
    by_name = {}
    for rel, t in trees.items():
        by_name.setdefault(Path(rel).stem, []).append(any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.name == 'made' for n in t.body))
    others = sorted(name for name, has in by_name.items() if all(has) and name != 'siteconf')
    asks, looks, left = [], [], []
    for rel, t in trees.items():
        key = (rel, tuple(others))
        if rel in change or key not in SAID:              # (a program as it is is asked once for each list of such modules; a changed one every time)
            said = made_asks(t, others, rel == 'siteconf.py') + ([] if rel == 'siteconf.py' else stamp_looks(t, True),)
            if rel in change:
                taken, out, found = said
            else:
                SAID[key] = said
        if rel not in change:
            taken, out, found = SAID[key]
        asks += [(rel, fn, text) for fn, text in taken]
        left += [(rel, fn, text) for fn, text in out]
        looks += [(rel, fn, text) for fn, text in found]
    return asks, looks, left, others, trees


# who may look whether a stamp.json is there, beside pool/mkrun.py: (program, function) -> (the keeper's own two looks as that function writes them, what it asks then)
LOOKERS = {('usage.py', 'stamp'): (('mark.exists()', 'mark.is_symlink()'), 'siteconf.made(r)'),
           ('poolreport.py', 'run_numbers'): (("(run / 'stamp.json').exists()", "(run / 'stamp.json').is_symlink()"), 'siteconf.made(run)')}


def keeper_after(t, fn, want, then):
    """For a function that looks whether a stamp.json is there: None when its two looks are ONE test, `A or B` with both, and the function asks the keeper
    once, after that test, with one argument and nothing more (the call `then`); else what is wrong."""
    fns = [n for n in t.body if isinstance(n, ast.FunctionDef) and n.name == fn]
    if len(fns) != 1:
        return 'the program has %d functions %s at its top' % (len(fns), fn)
    both = [n for n in ast.walk(fns[0]) if isinstance(n, ast.BoolOp) and isinstance(n.op, ast.Or) and [ast.unparse(v) for v in n.values] == list(want)]
    if len(both) != 1:
        return 'the two looks are not one test `%s or %s` in %s()' % (want[0], want[1], fn)
    calls = [n for n in ast.walk(fns[0]) if isinstance(n, ast.Call) and ast.unparse(n.func).split('.')[-1] == 'made']
    if [ast.unparse(n) for n in calls] != [then] or calls[0].keywords or len(calls[0].args) != 1 or calls[0].lineno <= both[0].lineno:
        return '%s() does not ask the keeper once, after its look, with one argument (`%s`): it asks %s' % (fn, then, [ast.unparse(n) for n in calls])
    return None


def kept_answer(change=None):
    """The row: one program asks siteconf.made for more than the kept answer; pool/mkrun.py looks whether a stamp.json is there; and the two reports of
    LOOKERS may, in their one function, by the keeper's own look, with the keeper asked after it. Returns (the calls of another module's `made` left out, the
    modules that define one, the lookers this tree has)."""
    asks, looks, left, others, trees = asked(change)
    reads = [(rel, text) for rel, _, text in looks]
    assert asks == [('common/lib.py', 'hand_stamp', 'siteconf.made(scene_run, fresh=True)')], 'who asks siteconf.made for more than the kept answer: %s' % asks
    rest = [(rel, text) for rel, fn, text in looks if (rel, fn) not in LOOKERS]
    assert rest == [('pool/mkrun.py', 'os.path.lexists(run / siteconf.MADE)')], 'a program reads a stamp.json by itself, past siteconf.made: %s' % reads
    has = []
    for (rel, fn), (want, then) in sorted(LOOKERS.items()):
        got = tuple(text for r, f, text in looks if (r, f) == (rel, fn))
        assert got in ((), want), 'a program reads a stamp.json by itself, past siteconf.made: %s() of %s looks %s; the keeper\'s own look there is %s, both, and nothing else: %s' \
            % (fn, rel, list(got), list(want), reads)
        if got:
            why = keeper_after(trees[rel], fn, want, then)
            assert why is None, 'a program reads a stamp.json by itself, past siteconf.made: %s: %s' % (rel, why)
            has.append('%s %s()' % (rel, fn))
    return left, others, has


def seen(change, word, what):
    """A plant: the row over the tree with one program's text changed must fail, at its own sentence, with `word` in it."""
    try:
        kept_answer(change)
    except AssertionError as exc:
        assert word in str(exc), 'the plant (%s) fails at another place: %s' % (what, str(exc)[:600])
        return 1
    raise AssertionError('the plant is not seen: %s' % what)


MADE_LEFT, MADE_OTHERS, LOOKS_HERE = kept_answer()
assert MADE_OTHERS or not MADE_LEFT, 'a call is left out on a tree where no module defines a `made` of its own: %s' % MADE_LEFT
# plants on the tree's own text. A program that asks the keeper for more, by the module's name and by the function brought in under another name: both seen.
# The same call of a module that defines a `made` of its own is not taken; without that def it is (a module can then only hand on siteconf's)
COMPOSE = (tree / 'checks' / 'compose.py').read_text()
A_PLANTS = seen({'checks/compose.py': COMPOSE + '\nimport siteconf\n\n\ndef planted(run):\n    return siteconf.made(run, fresh=True)\n'},
                "('checks/compose.py', 'planted', 'siteconf.made(run, fresh=True)')", 'checks/compose.py asks siteconf.made(run, fresh=True)')
A_PLANTS += seen({'checks/compose.py': COMPOSE + '\nfrom siteconf import made as kept\n\n\ndef planted(run):\n    return kept(run, fresh=True)\n'},
                 "('checks/compose.py', 'planted', 'kept(run, fresh=True)')", 'checks/compose.py asks through `from siteconf import made as kept`')
A_PLANTS += seen({'checks/compose.py': COMPOSE + '\nfrom siteconf import made\n\n\ndef planted(run):\n    return made(run, True)\n'},
                 "('checks/compose.py', 'planted', 'made(run, True)')", 'checks/compose.py asks through `from siteconf import made`, the second argument by its place')
A_PLANTS += seen({'checks/compose.py': COMPOSE + '\nimport siteconf as keeper\n\n\ndef planted(run):\n    return keeper.made(run, fresh=True)\n'},
                 "('checks/compose.py', 'planted', 'keeper.made(run, fresh=True)')", 'checks/compose.py asks through `import siteconf as keeper`')
A_PLANTS += seen({'checks/compose.py': COMPOSE + '\n\ndef planted(run):\n    return lib.made(run, fresh=True)\n'},
                 "('checks/compose.py', 'planted', 'lib.made(run, fresh=True)')", 'checks/compose.py asks through a module that has no `made` of its own')
A_PLANTS += seen({'pool/mkrun.py': (tree / 'pool' / 'mkrun.py').read_text() + '\n\ndef planted(run):\n    return (run / siteconf.MADE).read_text()\n'},
                 "('pool/mkrun.py', '(run / siteconf.MADE).read_text()')", 'pool/mkrun.py reads a stamp.json by itself')
# the name of another module bound again by hand (a plant of the independent review: on a tree where checks/compose.py imports a module with a `made` of its own, the call stood
# among those left out); and the module siteconf handed on by an assignment, then its function
A_PLANTS += seen({'checks/compose.py': COMPOSE + '\nimport siteconf\n\n\ndef planted(run):\n    notmade = siteconf\n    return notmade.made(run, fresh=True)\n'},
                 "('checks/compose.py', 'planted', 'notmade.made(run, fresh=True)')", 'checks/compose.py binds the name of another module to siteconf in a function')
A_PLANTS += seen({'checks/compose.py': COMPOSE + '\nimport siteconf\npm1_keeper = siteconf\npm1_ask = pm1_keeper.made\n\n\ndef planted(run):\n    return pm1_ask(run, fresh=True)\n'},
                 "('checks/compose.py', 'planted', 'pm1_ask(run, fresh=True)')", 'checks/compose.py asks through `B = siteconf`, then `N = B.made`')
assert A_PLANTS == 8, A_PLANTS
# who looks whether a stamp.json is there. The two reports, each with the tree's own text where the tree has the look there, else a made-up program of the
# same shape (so the rows are the same on a tree before that part): both hold together; then each way to break the rule, by one change of the text
U_MADE = ("from pathlib import Path\n\n\ndef stamp(runs):\n    each = {}\n    for r in runs:\n        mark = Path(r) / 'stamp.json'\n        if not (mark.exists() or mark.is_symlink()):\n"
          "            each[str(r)] = {}\n            continue\n        import siteconf\n        each[str(r)] = siteconf.made(r)\n    return each\n")
P_MADE = ("def run_numbers(run):\n    e = {}\n    if (run / 'stamp.json').exists() or (run / 'stamp.json').is_symlink():\n        import siteconf\n        e.update(siteconf.made(run))\n"
          "    return e\n")
U = (tree / 'usage.py').read_text() if 'usage.py stamp()' in LOOKS_HERE else U_MADE
P = (tree / 'poolreport.py').read_text() if 'poolreport.py run_numbers()' in LOOKS_HERE else P_MADE
BOTH = {'usage.py': U, 'poolreport.py': P}
assert kept_answer(BOTH)[2] == ['poolreport.py run_numbers()', 'usage.py stamp()'] and kept_answer({'usage.py': U})[2][-1:] == ['usage.py stamp()']


def swap(text, old, new):
    assert text.count(old) == 1, 'the text a plant changes stands %d times: %s' % (text.count(old), old)
    return text.replace(old, new)


L_PLANTS = 0
for what, change, word in (
        ('usage.stamp with one look alone', dict(BOTH, **{'usage.py': swap(U, 'mark.exists() or mark.is_symlink()', 'mark.exists()')}), "stamp() of usage.py looks ['mark.exists()']"),
        ('poolreport.run_numbers with one look alone', dict(BOTH, **{'poolreport.py': swap(P, " or (run / 'stamp.json').is_symlink()", '')}), 'run_numbers() of poolreport.py looks ["(run / \'stamp.json\').exists()"]'),
        ('usage.stamp with the other look alone', dict(BOTH, **{'usage.py': swap(U, 'mark.exists() or mark.is_symlink()', 'mark.is_symlink()')}), "stamp() of usage.py looks ['mark.is_symlink()']"),
        ('usage.stamp with the two looks in two tests', dict(BOTH, **{'usage.py': swap(U, 'mark.exists() or mark.is_symlink()', 'mark.exists() and mark.is_symlink()')}), 'the two looks are not one test `mark.exists() or mark.is_symlink()` in stamp()'),
        ('usage.stamp reading the content', dict(BOTH, **{'usage.py': swap(U, 'siteconf.made(r)', 'json.loads(mark.read_text())')}), "'mark.read_text()'"),
        ('poolreport.run_numbers reading the content', dict(BOTH, **{'poolreport.py': swap(P, 'siteconf.made(run)', "json.loads((run / 'stamp.json').read_text())")}), ".read_text()"),
        ('usage.stamp that does not ask the keeper', dict(BOTH, **{'usage.py': swap(U, 'siteconf.made(r)', '{}')}), 'stamp() does not ask the keeper once, after its look, with one argument (`siteconf.made(r)`): it asks []'),
        ('usage.stamp asking the keeper with a second argument', dict(BOTH, **{'usage.py': swap(U, 'siteconf.made(r)', 'siteconf.made(r, fresh=True)')}), "('usage.py', 'stamp', 'siteconf.made(r, fresh=True)')"),
        ('poolreport.run_numbers asking the keeper with a second argument', dict(BOTH, **{'poolreport.py': swap(P, 'siteconf.made(run)', 'siteconf.made(run, True)')}), "('poolreport.py', 'run_numbers', 'siteconf.made(run, True)')"),
        ('usage.stamp asking the keeper about another thing', dict(BOTH, **{'usage.py': swap(U, 'siteconf.made(r)', 'siteconf.made(runs)')}), "it asks ['siteconf.made(runs)']"),
        ('the look in another function of usage.py', dict(BOTH, **{'usage.py': U + "\n\ndef planted(r):\n    mark = Path(r) / 'stamp.json'\n    return mark.exists() or mark.is_symlink()\n"}), "('usage.py', 'mark.exists()'), ('usage.py', 'mark.is_symlink()')]"),
        ('the look in a new program', dict(BOTH, **{'report.py': (tree / 'report.py').read_text() + "\n\ndef planted(run):\n    return (Path(run) / 'stamp.json').exists() or (Path(run) / 'stamp.json').is_symlink()\n"}),
         "('report.py', \"(Path(run) / 'stamp.json').exists()\")")):
    L_PLANTS += seen(change, word, what)
assert L_PLANTS == 12, L_PLANTS
# the reader of the rule, on made-up programs: (the modules that define a `made` of their own, the program, what is taken, what is left)
OTHER = "import notmade\n\n\ndef f(run):\n    return notmade.made(run, 'compose', 1, pin=2)\n"
for others, text, want, want_left in (
        (['notmade'], OTHER, [], [('f', "notmade.made(run, 'compose', 1, pin=2)")]),
        ([], OTHER, [('f', "notmade.made(run, 'compose', 1, pin=2)")], []),      # no module of that name defines one: taken, as before
        (['notmade'], 'import notmade as n\nimport siteconf\nx = n.made(1, 2)\ny = siteconf.made(1, fresh=True)\n', [(None, 'siteconf.made(1, fresh=True)')], [(None, 'n.made(1, 2)')]),
        (['notmade'], 'from notmade import made\nx = made(1, 2)\n', [], [(None, 'made(1, 2)')]),
        (['notmade'], 'from notmade import made as m\nfrom siteconf import made\nx = m(1, 2)\ny = made(1, 2)\n', [(None, 'made(1, 2)')], []),
        (['notmade'], 'import notmade as siteconf\nimport siteconf\nx = siteconf.made(1, 2)\n', [(None, 'siteconf.made(1, 2)')], []),      # a name bound both ways: siteconf's
        (['notmade'], 'def made(run, source):\n    return 1\n\n\ndef g():\n    return made(1, 2)\n', [], [('g', 'made(1, 2)')]),      # the other module itself
        (['notmade'], 'class K:\n    def made(self, a, b):\n        return 1\n\n    def g(self):\n        return self.made(1, 2)\n', [('g', 'self.made(1, 2)')], []),      # a method: told apart by nothing here
        (['notmade'], 'from siteconf import *\nx = made(1, fresh=False)\n', [(None, 'made(1, fresh=False)')], []),
        (['notmade'], 'import siteconf\nask = siteconf.made\nagain = ask\n\n\ndef f(run):\n    return again(run, fresh=True), ask(run)\n', [('f', 'again(run, fresh=True)')], []),
        (['notmade'], 'import lib\nx = lib.siteconf.made(1, fresh=True)\ny = lib.made(1, 2)\nz = siteconf.made(1)\n', [(None, 'lib.siteconf.made(1, fresh=True)'), (None, 'lib.made(1, 2)')], []),
        (['notmade'], 'import notmade\nx = notmade.made(1)\ny = notmade.other(1, 2)\nz = kept(1, 2)\n', [], []),
        # the name of the other module bound again by hand, somewhere in the program: every call through that name is taken
        (['notmade'], 'import notmade\nimport siteconf\n\n\ndef f(run):\n    notmade = siteconf\n    return notmade.made(run, fresh=True)\n\n\ndef g(run):\n    return notmade.made(run, 1, pin=2)\n',
         [('f', 'notmade.made(run, fresh=True)'), ('g', 'notmade.made(run, 1, pin=2)')], []),
        (['notmade'], 'import notmade\n\n\ndef f(run, notmade):\n    return notmade.made(run, 2)\n', [('f', 'notmade.made(run, 2)')], []),
        (['notmade'], 'import notmade\nimport siteconf\nfor notmade in (siteconf, ):\n    x = notmade.made(1, 2)\n', [(None, 'notmade.made(1, 2)')], []),
        (['notmade'], 'import notmade\nwith open(1) as notmade:\n    x = notmade.made(1, 2)\n', [(None, 'notmade.made(1, 2)')], []),
        (['notmade'], 'import notmade\n\n\ndef f():\n    global notmade\n    return notmade.made(1, 2)\n', [('f', 'notmade.made(1, 2)')], []),
        (['notmade'], 'import notmade\nimport siteconf\ny = notmade.made(3, 4)\nx = (notmade := siteconf).made(1, 2)\n', [(None, 'notmade.made(3, 4)'), (None, '(notmade := siteconf).made(1, 2)')], []),
        (['notmade'], 'import notmade\ntry:\n    pass\nexcept Exception as notmade:\n    x = notmade.made(1, 2)\n', [(None, 'notmade.made(1, 2)')], []),
        (['notmade'], 'import notmade\nfrom lib import siteconf as notmade\nx = notmade.made(1, 2)\n', [(None, 'notmade.made(1, 2)')], []),
        (['notmade'], 'import notmade\nfrom other import thing as notmade\nx = notmade.made(1, 2)\n', [(None, 'notmade.made(1, 2)')], []),
        (['notmade'], 'import notmade as n\nimport notmade\n\n\ndef f(run):\n    return n.made(run, 1), notmade.made(run, 2)\n', [], [('f', 'n.made(run, 1)'), ('f', 'notmade.made(run, 2)')]),
        # the module siteconf handed on by an assignment, then its function
        (['notmade'], 'import notmade\nimport siteconf as s\nb = s\nask = b.made\nx = ask(1, fresh=True)\ny = notmade.made(1, 2)\n', [(None, 'ask(1, fresh=True)')], [(None, 'notmade.made(1, 2)')]),
        # a bare `made` of a module that defines one, bound again by hand there
        (['notmade'], 'def made(run, source):\n    return 1\n\n\ndef g(made):\n    return made(1, 2)\n', [('g', 'made(1, 2)')], []),
        (['notmade'], 'from notmade import made\n\n\ndef g(run):\n    made = pick()\n    return made(run, 2)\n', [('g', 'made(run, 2)')], [])):
    assert made_asks(parsed(text), others) == (want, want_left), (others, text, made_asks(parsed(text), others))
assert made_asks(parsed('def made(run, fresh=False):\n    return {}\n\n\ndef there(run):\n    return made(run, fresh=True)\n'), ['notmade'], keeper=True) == ([('there', 'made(run, fresh=True)')], [])
print('MADE who asks siteconf.made for more than the kept answer: common/lib.py hand_stamp alone, over %d programs. Modules of this tree that define a `made` of '
      'their own: %s; calls of theirs that the rule leaves out: %s. Plants seen at the row: %d (checks/compose.py asking siteconf.made(run, fresh=True); the same '
      'through `from siteconf import made as kept`, through `from siteconf import made` with the second argument by its place, through `import siteconf as '
      'keeper`, through a module with no `made` of its own; pool/mkrun.py reading a stamp.json by itself; the name of another module bound to siteconf in a '
      'function; `B = siteconf`, then `N = B.made`)'
      % (len(PROGRAMS), json.dumps(MADE_OTHERS), json.dumps(MADE_LEFT), A_PLANTS))
print('LOOKS who looks whether a stamp.json is there, by itself: pool/mkrun.py (lexists, before it makes a run); beside it on this tree: %s. Allowed there and '
      'nowhere else: usage.py stamp() and poolreport.py run_numbers(), each by exists() or is_symlink(), both in one test, with siteconf.made asked once after '
      'it, with one argument. Both held together, each with %s. Plants seen at the row: %d (one look alone, three ways; the two looks in two tests; the content '
      'read, in each; the keeper not asked; asked with a second argument, in each; asked about another thing; the look in another function; the look in a new '
      'program)' % (json.dumps(LOOKS_HERE), 'the tree\'s own text' if len(LOOKS_HERE) == 2 else 'a made-up program of the same shape where the tree has no look there', L_PLANTS))
# the rule sees a look through a name held in a variable (the text lib.still_made had before it asked the keeper's own question), at the top of a program, and
# through a walrus; and it does not take a name that only stands in a sentence
assert stamp_looks(parsed('def still_made():\n    file = C.RUN / siteconf.MADE\n    if now or os.path.lexists(file):\n        pass\n')) == ['os.path.lexists(file)']
assert stamp_looks(parsed("import os\nP = RUN / 'stamp.json'\ndef f():\n    return os.path.exists(P) or P.is_symlink()\n")) == ['os.path.exists(P)', 'P.is_symlink()']
assert stamp_looks(parsed('def f(run):\n    if (p := run / siteconf.MADE).exists():\n        return p.read_text()\n')) == ['(p := (run / siteconf.MADE)).exists()', 'p.read_text()']
assert stamp_looks(parsed("def f(run):\n    file = run / siteconf.MADE\n    return 'put %s back' % file, siteconf.there(run), siteconf.made(run)\n")) == []
assert stamp_looks(parsed('def f(run):\n    file = run / siteconf.MADE\ndef g(file):\n    return file.exists()\n')) == [], 'a name of another function is not this one (what the rule cannot see is said above)'
print('PLACES', json.dumps({rel: [line for line, _, _ in by_hand((tree / rel).read_text())] for rel in sorted(PLACES)}, sort_keys=True))

# ---------------------------------------------------------------- 3. each place in a process of its own
CHILD = r'''
import json, runpy, sys, types
from pathlib import Path
tree, place, run = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
import lib
real = lib.own_stamp
own = lambda: lib.seat is lib.SEAT['seat'] and lib.codex_off is lib.SEAT['codex_off']
seen = dict(place=place, before=own())


def say():
    seen.update(run=str(lib.C.RUN), seat=lib.seat('claude'), writer=lib.seat('claude', author=True), codex=lib.seat('codex'), off=lib.codex_off(), own=own(),
                bound=lib.BOUND[0], names=[lib.seat.__name__, lib.codex_off.__name__], mode=lib.models_mode())
    print('PLACE ' + json.dumps(seen, sort_keys=True), flush=True)


def told():                                      # stands where lib.own_stamp is until the place's own line calls it
    lib.own_stamp = real
    seen.update(unbound=own(), stamp=real())
    say()
    raise SystemExit(0)


if place == 'init':                              # the start of a scheduler
    lib.init(run)
    say()
    raise SystemExit(0)
lib.own_stamp = told
if place in ('pilots', 'realcheck'):             # python3 checks/pilots.py RUN ; python3 checks/realcheck.py RUN
    sys.argv = [place + '.py', str(run)]
    runpy.run_path(str(c2vtree.find(place + '.py', tree)), run_name='__main__')
elif place == 'proofrun':                        # python3 drivers/proofrun.py RUN --collect
    import proofrun
    proofrun._collect_task(run)
elif place == 'redo':                            # python3 redo.py RUN --from 5-fix --by NAME
    sys.argv = ['redo.py', str(run), '--from', '5-fix', '--by', 'the editor']
    import redo
    redo.check_election(run, 'the editor', dict(shots={}))
elif place == 'second':                          # python3 drivers/second.py RUN ... : the copy mkrun.py made for the second version
    import second
    scene = types.SimpleNamespace(RUN=Path(sys.argv[4]), CFG=dict(research=False, data=False))
    second.snapshot(scene, run, run.parent / (run.name + '_dest'), 'Aa', 'the editor')
print('PLACE {"place": "%s", "never": true}' % place)
sys.exit(3)
'''
child = root / 'place.py'
child.write_text(CHILD)


def mk(name, cfg=None, made=None, script='sched.py', pool=root, bare=False, named=True):
    """A run folder with its config, its stamp if it has one, and its pin. bare: only what mkrun.py leaves for a copy.
    A run of one tool names its mode in its config, as every door that makes one writes it; named=False: the
    config is left as given (a stamp that was laid beside a run later)."""
    cfg = dict(BASE) if cfg is None else cfg
    if named and made is not None and made.get('models') in ('codex', 'claude') and cfg.get('models') is None:
        cfg = dict(cfg, models=made['models'])
    r = pool / name
    for d in ('q/done', 'q/run', 'q/todo', 's', 'lease', 'tasks', 'stage', 'reports') + (() if bare else ('hand', 'set')):
        (r / d).mkdir(parents=True)
    write(r / 'config.json', cfg)
    if made is not None:
        write(r / 'stamp.json', made)
    write(r / 'sched.json', dict(script=script))
    lib.release.pin(r, lib.read_json(r / 'config.json'), script)
    return r


def at(place, r, *more):
    got = subprocess.run([sys.executable, '-B', str(child), str(tree), place, str(r)] + [str(x) for x in more], capture_output=True, text=True, timeout=300)
    lines = [x for x in got.stdout.split('\n') if x.startswith('PLACE ')]
    assert got.returncode == 0 and len(lines) == 1, (place, r.name, got.returncode, got.stdout[-1500:], got.stderr[-3000:])
    return json.loads(lines[0][len('PLACE '):])


parent = mk('parent')
write(parent / 'stage/5-fix.json', {})
for n in ('1-lead', '2-build', '3-look', '4-shots'):
    write(parent / 'stage' / (n + '.json'), {})
WANT = dict(codex=dict(seat='codex', writer='codex', codex='codex', off=False, own=False, names=['_seat_codex', 'codex_off'], mode='codex'),
            claude=dict(seat='claude', writer='claude', codex='claude', off=True, own=False, names=['seat', '_codex_off_claude'], mode='claude'),
            both=dict(seat='claude', writer='claude', codex='codex', off=False, own=True, names=['seat', 'codex_off'], mode='both'))
for place in ('pilots', 'realcheck', 'proofrun', 'redo', 'second', 'init'):
    for mode in ('codex', 'claude', 'both'):
        made = None if mode == 'both' else SLURM(mode)
        r = mk('%s_%s' % (place, mode), made=made, bare=place == 'second')
        got = at(place, r, *([parent] if place == 'second' else []))
        want = dict(WANT[mode], place=place, before=True, run=str(r), bound=str(r))
        if place != 'init':
            want.update(unbound=True, stamp=made or {})       # until the place's own line: the tree's functions, in every mode
        assert got == want, 'a process that makes %s its run at %s: %s' % (r.name, place, {k: (got.get(k), want.get(k)) for k in set(got) | set(want) if got.get(k) != want.get(k)})
    print('PLACE %-9s a run of Codex sessions only: the first seat is Codex\'s; of Claude sessions only: codex_off; of both: the tree\'s own functions' % place)
# what the line is for: the same process without it (the run bound by hand, nothing asked) seats `claude` on a run of Codex sessions only
r = mk('by_hand', made=SLURM('codex'))
got = subprocess.run([sys.executable, '-B', '-c', 'import sys\nfrom pathlib import Path\nsys.path.insert(0, sys.argv[1])\nimport c2vtree, lib\n'
                      'lib.C.RUN = Path(sys.argv[2])\nprint("SEAT", lib.seat("claude"), lib.own_stamp().get("models"), lib.seat("claude"))\n', str(tree), str(r)],
                     capture_output=True, text=True, timeout=120)
assert got.returncode == 0 and 'SEAT claude codex codex' in got.stdout, (got.stdout, got.stderr[-2000:])

# ---------------------------------------------------------------- 4. a film that must not start ends as a scene does
real_checks = lib.stamp_checks
assert lib.ENDS == [False], 'no program says lib.end_as_scene() but a driver in its own main()'
try:
    for said in (False, True):                      # said: a driver that has said lib.end_as_scene(), as drivers/film.py does
        lib.ENDS[0] = said
        for exc in (RuntimeError('other'), lib.release.Mismatch('another install'), SystemExit(5)) + (() if said else (lib.StampMismatch('the one line'),)):
            def fails(run_cfg=None, exc=exc):           # called as the start calls the checks: with the config release.verify read, or None
                raise exc
            lib.stamp_checks = fails
            try:
                lib.start_mode()
            except BaseException as got:            # noqa: B036  (every one of them must pass the start as it is)
                assert got is exc
            else:
                raise AssertionError('lib.start_mode() kept %r' % exc)

    def fails(run_cfg=None):
        raise lib.StampMismatch('the one line')

    lib.stamp_checks, err = fails, io.StringIO()
    try:
        with contextlib.redirect_stderr(err):
            lib.start_mode()
    except SystemExit as got:
        assert type(got) is SystemExit and got.code == 78 and err.getvalue() == 'the one line\n', (got, err.getvalue())
    else:
        raise AssertionError('lib.start_mode() did not end on a StampMismatch in a driver that has said end_as_scene()')
finally:
    lib.stamp_checks, lib.ENDS[0] = real_checks, False
assert issubclass(lib.StampMismatch, lib.release.Mismatch) and issubclass(lib.release.Mismatch, SystemExit) and not hasattr(lib, 'started')
film_src = c2vtree.find('film.py', tree).read_text()
said = [(str(p.relative_to(tree)), text.count('lib.end_as_scene(')) for p in PROGRAMS for text in [p.read_text()] if 'lib.end_as_scene(' in text]
assert said == [('drivers/film.py', 1)] and LIB.read_text().count('\ndef end_as_scene():\n') == 1, 'one driver says it, once: %s' % said
assert re.search(r"\ndef main\(\):\n(?:    [^\n]*\n)+?    lib\.end_as_scene\(\)[^\n]*\n    lib\.init\(RUN, TERM\)\n", film_src), 'drivers/film.py says it inside main(), in the line before lib.init'
assert film_src.endswith("\n\n\nif __name__ == '__main__':\n    sys.exit(main())\n") and not re.search(r'^main\b\s*=', film_src, re.M), \
    'drivers/film.py: main is the function the file defines, and nothing binds the name again'
pool = root / 'pool'
(pool / 'nodes').mkdir(parents=True)
SAYS = 'stamp mismatch for %s: its config says `models`: "codex" and %s; a run starts only with the stamp it was made with, in the mode its config names\n'
NAME = '%s: %s names its scene run taken already, and a run that gets a stamp (%s) does not take the name of an earlier run of its pool; choose another film name\n'
cases = [(mk('film_none', dict(BASE, models='codex', scene_runs=[], film_text='A lamp on a desk.'), None, 'film.py', pool), 'it has no stamp.json (the stamp is gone, or the run was made as slurm, both)'),
         (mk('film_other', dict(BASE, models='codex', scene_runs=[], film_text='A lamp on a desk.'), SLURM('claude'), 'film.py', pool), 'its stamp says "claude"'),
         (mk('scene_none', dict(BASE, models='codex'), None, 'sched.py', pool), 'it has no stamp.json (the stamp is gone, or the run was made as slurm, both)')]
cases = [(r, SAYS % (r, why)) for r, why in cases]
# the other half: a stamp of one tool beside a config that names no mode (no door makes such a run: the stamp was laid there later)
LATE = 'stamp mismatch for %s: its stamp says "codex" and its config names no `models`; a run of one tool is made with both, so this stamp was put there later, ' \
       'and a run starts only as it was made\n'
for name, conf, script in (('scene_late', dict(BASE), 'sched.py'), ('film_late', dict(BASE, scene_runs=[], film_text='A lamp on a desk.'), 'film.py')):
    cases.append((mk(name, conf, SLURM('codex'), script, pool, named=False), None))
    cases[-1] = (cases[-1][0], LATE % cases[-1][0])
# a film with a stamp, one of whose scene runs has a name runs.txt holds from an earlier run (lib.names_held): the held scene is there, with nothing handed to it yet
cases.append((mk('film_name', dict(BASE, models='codex', scene_runs=['taken'], film_text='A lamp on a desk.'), SLURM('codex'), 'film.py', pool), None))
cases[-1] = (cases[-1][0], NAME % (cases[-1][0], pool / 'runs.txt', json.dumps(SLURM('codex'), sort_keys=True)))
# a film whose stamp.json is no stamp, and one whose stamp names a mode this tree does not have: the line is the keeper's own sentence (siteconf.made), as the checks give it
was = lib.C.RUN, lib.C.CFG
for name, text in (('film_nostamp', 'this is no stamp'), ('film_nomode', json.dumps(dict(backend='slurm', models='neither')))):
    r = mk(name, dict(BASE, scene_runs=[], film_text='A lamp on a desk.'), None, 'film.py', pool)
    (r / 'stamp.json').write_text(text)
    lib.C.RUN, lib.C.CFG = r, None
    siteconf._made.clear()
    lib._MADE.clear()
    try:
        lib.stamp_checks()
    except lib.StampMismatch as exc:
        assert str(exc).startswith('stamp mismatch for %s: ' % r) and '\n' not in str(exc), str(exc)
        cases.append((r, '%s\n' % exc))
    else:
        raise AssertionError('%s: not refused' % name)
    siteconf._made.clear()
    lib._MADE.clear()
lib.C.RUN, lib.C.CFG = was
write(pool / 'taken' / 'config.json', {})
(pool / 'runs.txt').write_text('%s\n' % (pool / 'taken') + ''.join('%s\n' % r for r, _ in cases))
listing = lambda r: {str(p.relative_to(r)): (p.read_bytes() if p.is_file() else None) for p in r.rglob('*')}      # noqa: E731
before = {r: listing(r) for r, _ in cases}
old = sys.argv
sys.argv = ['agent.py', str(pool), '30']
agent = c2vtree.find('agent.py', tree)
H = {'__file__': str(agent), '__name__': 'agent_head'}
exec(compile(agent.read_text().split('signal.signal(signal.SIGTERM')[0], str(agent), 'exec'), H)
sys.argv = old
said = []
H['log'] = lambda *a: said.append(' '.join(str(x) for x in a))
assert not H['NO_HOST'] and not H['FARM_ONLY'] and [r.name for r in H['runs']()] == [r.name for r, _ in cases], ([r.name for r in H['runs']()], said)
real_popen, cmds = subprocess.Popen, []


def spy(cmd, **kw):                                 # the node's own call; only the interpreter is this test's
    cmds.append([str(c) for c in cmd])
    return real_popen([sys.executable, '-B'] + [str(c) for c in cmd[1:]], **kw)


subprocess.Popen = spy
try:
    H['host']()
finally:
    subprocess.Popen = real_popen
assert [c[1:] for c in cmds] == [['-u', str(c2vtree.find('film.py' if r.name.startswith('film') else 'sched.py', tree)), str(r), '--term', '1'] for r, _ in cases], cmds
for r, _ in cases:
    assert H['scheds'][str(r)].wait(timeout=240) == 78, (r.name, H['scheds'][str(r)].returncode, (r / 'sched.out').read_text()[-3000:])
del said[:]
H['host']()                                         # the next pass of the node: it sees the three ends
assert sorted(said) == sorted('scheduler of %s ended rc 78' % r.name for r, _ in cases), said
assert H['scheds'] == {}, 'nothing is started again within the time a start has (the term is new)'
for r, line in cases:
    new = {k: v for k, v in listing(r).items() if before[r].get(k, 0) != v}
    assert new == {'lease/term-000001': H['ME'].encode(), 'sched.out': line.encode()}, (r.name, new)
    assert not (r / 'failed.flag').exists() and not (r / 'T0').exists()
assert sorted(p.name for p in (pool / 'taken').iterdir()) == ['config.json'], 'the scene of the film that was refused got nothing'
print('FILM a film and a scene whose stamp says they must not start, a film with a stamp whose scene\'s name runs.txt holds, a film whose stamp.json is no stamp and one '
      'whose stamp names a mode this tree does not have: the one line in sched.out, rc 78, nothing else written; the agent logs the end and goes on')

# ---------------------------------------------------------------- 5. the seats a config key names
import animatic  # noqa: E402
import closure  # noqa: E402
import lanerun  # noqa: E402
sc = module('sched', run)
film = module('film', mk('film_cfg', dict(BASE, scene_runs=[], film_text='A lamp on a desk.'), None, 'film.py'))
rev_src = c2vtree.find('revfilm.py', tree).read_text()
import needs  # noqa: E402
own = sorted(getattr(x, 'id', '') for node in ast.walk(ast.parse(LIB.read_text())) if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign))
             for x in (node.targets if isinstance(node, ast.Assign) else [node.target]) if getattr(x, 'id', '') in ('SEAT_KEYS', 'CLAUDE_KEYS', 'CODEX_KEYS', 'NO_EFFECT'))
assert own == [] and not [n for n in ('SEAT_KEYS', 'CLAUDE_KEYS', 'CODEX_KEYS', 'NO_EFFECT') if hasattr(lib, n)], \
    'common/lib.py has a table of the seat keys or of the keys of one tool beside the one of common/needs.py: %s' % own
assert LIB.read_text().count('needs.SEAT_KEYS[key]') == 1 and LIB.read_text().count('for key in needs.SEAT_KEYS:') == 1 and LIB.read_text().count('needs.NO_EFFECT[mode]') == 1 \
    and LIB.read_text().count('    import needs') == 2 and not re.search(r'^(import|from) needs\b', LIB.read_text(), re.M), \
    'lib.seat_names and lib.say_mode read the one table, and load common/needs.py inside themselves'
loads = {}
for name, cfg, made in (('table_both', dict(BASE), None), ('table_codex', dict(BASE, models='codex'), SLURM('codex')), ('table_claude', dict(BASE, models='claude'), SLURM('claude'))):
    got = subprocess.run([sys.executable, '-B', '-c', 'import sys\nfrom pathlib import Path\nsys.path.insert(0, sys.argv[1])\nimport c2vtree, lib\n'
                          'lib.C.RUN, lib.C.CFG = Path(sys.argv[2]), None\nlib.log = lambda *a: None\nlib.start_mode()\nat_start = "needs" in sys.modules\n'
                          'lib.say_mode()\nprint("NEEDS", lib.models_mode(), at_start, "needs" in sys.modules)\n', str(tree), str(mk(name, cfg, made))],
                         capture_output=True, text=True, timeout=120)
    assert got.returncode == 0 and 'NEEDS ' in got.stdout, (got.stdout, got.stderr[-2000:])
    loads[name] = got.stdout.split('NEEDS ', 1)[1].split()
assert loads['table_both'] == ['both', 'False', 'False'], 'a run without a stamp loads common/needs.py before lib.say_mode returns: %s' % loads['table_both']
assert loads['table_codex'] == ['codex', 'False', 'True'] and loads['table_claude'] == ['claude', 'False', 'True'], loads
print('ONE TABLE common/lib.py has no table of its own (SEAT_KEYS, CLAUDE_KEYS, CODEX_KEYS): lib.seat_names and lib.say_mode read needs.SEAT_KEYS and needs.NO_EFFECT; '
      'a run without a stamp: common/needs.py is not loaded when lib.say_mode returns; a run of one tool: loaded by lib.say_mode, not by the start')
D = needs.SEAT_KEYS
assert sorted(D) == ['archive_model', 'closure_seat', 'editor_model', 'gfx_model', 'hero_second', 'plan_readers', 'revise_model', 'show_model']
assert D['hero_second'] == (sc.CFG['hero_second'], True) == ('claude', True)
assert D['show_model'] == (film.CFG['show_model'], True) and D['editor_model'] == (film.CFG['editor_model'], True)
assert D['gfx_model'] == (lanerun.DEFAULTS['gfx_model'], False) and D['archive_model'] == (lanerun.DEFAULTS['archive_model'], False)
assert D['revise_model'] == ('codex', True) and "cfg.get('fable') and cfg.get('revise_model', 'codex') == 'claude'" in rev_src
assert D['closure_seat'] == (None, True) and D['plan_readers'] == (None, True)

# the config keys whose value is the name of a seat are the eight of needs.SEAT_KEYS and `authors` (a rule of its own):
# every row of docs/CONFIG.md that names a model tool (in the key, its default or its meaning), or whose key is
# spelled like one of these, is sorted here by hand into one of two lists. A new such row fails this test until it is
# sorted: a tenth key that names a seat cannot arrive unseen.
NOT_SEATS = ('cam_judges', 'layer_judges', 'look_judges', 'motion_judges', 'pair_judges', 'gfx_judges', 'revise_judges', 'sound_judges',      # how many judges
             'claude_cache_5m', 'claude_effort', 'claude_topup', 'judge_inline', 'review_effort', 'topup', 'sim_cands',      # how a session of one tool works
             'fable', 'no_codex', 'models', 'codex',                                                                            # which tools a run uses
             'no_connectors')                                                                                                   # what a Claude session reaches through its login (the connector switch)
table = {}
for line in (tree / 'docs' / 'CONFIG.md').read_text().split('\n'):
    m = re.match(r'^\| `([a-z_0-9]+)` \| `([^|]*)` \| (.*?) \| ([^|]*) \| ([^|]*) \|$', line)
    if m:
        table[m[1]] = m[2] + ' ' + m[3]
assert len(table) > 250, len(table)
named = sorted(k for k, text in table.items() if re.search(r'codex|claude', k + ' ' + text, re.I) or re.search(r'(_model|_seat|_readers|_second)$|^authors$', k))
unsorted = sorted(set(named) - set(D) - {'authors'} - set(NOT_SEATS))
assert not unsorted, 'docs/CONFIG.md has a key that names a model tool and is not sorted: a seat\'s name (needs.SEAT_KEYS) or not (NOT_SEATS)? %s' % unsorted
assert sorted(set(D) | {'authors'}) == sorted(k for k in named if k not in NOT_SEATS) and len(set(D) | {'authors'}) == 9, sorted(k for k in named if k not in NOT_SEATS)
assert not set(NOT_SEATS) - set(table), sorted(set(NOT_SEATS) - set(table))


def bind_to(name, cfg, made=None):
    r = mk(name, cfg, made)
    lib.C.RUN, lib.C.S, lib.C.Q, lib.C.CFG = r, r / 's', r / 'q', None
    lib.own_stamp()
    return r


for i, cfg in enumerate((dict(BASE), dict(BASE, fable=False), dict(BASE, fable=True, hero_second='codex', show_model='claude', editor_model='codex', revise_model='claude',
                                                                  closure_seat='codex', gfx_model='claude', archive_model='claude'),
                         dict(BASE, fable=False, hero_second='claude', show_model='claude', editor_model='claude', revise_model='claude', closure_seat='claude',
                              gfx_model='claude', archive_model='claude'))):
    bind_to('names_%d' % i, cfg)
    c = dict(sc.CFG, **dict(film.CFG, **cfg))       # the config as the two drivers complete it
    assert lib.seat_name('hero_second') == (c['hero_second'] if (c['fable'] or c['hero_second'] == 'codex') else 'codex')      # sched.py, the two versions
    assert lib.seat_name('show_model') == (c['show_model'] if c['fable'] else 'codex')                                         # film.py, the first showrunner
    assert lib.seat_name('editor_model') == (c['editor_model'] if c['fable'] else 'codex')                                     # film.py, the editor
    assert lib.seat_name('revise_model') == ('claude' if (c.get('fable') and c.get('revise_model', 'codex') == 'claude') else 'codex')      # revfilm.py
    assert lib.seat_name('closure_seat') == closure.seat_model(cfg if 'fable' in cfg else dict(cfg, fable=True))               # closure.py (a scene's config has `fable`)
    assert lib.seat_name('gfx_model') == cfg.get('gfx_model', 'codex') and lib.seat_name('archive_model') == (cfg.get('archive_model') or 'codex')      # lanerun.py
    assert all(lib.seat_names(k) == [lib.seat_name(k)] for k in D if k != 'plan_readers')
    for readers in (None, ['codex'], ['claude', 'codex'], ['codex', 'codex', 'claude'], ['gpt'], [], 'claude'):      # animatic.py, the readers of the plan
        lib.C.CFG = None
        write(lib.C.RUN / 'config.json', dict(cfg, **({} if readers is None else dict(plan_readers=readers))))
        assert lib.seat_names('plan_readers') == animatic.readers(dict(c, **({} if readers is None else dict(plan_readers=readers)))), (cfg, readers)
# each row that carries such a seat's name: lib.sat_by is the statement after the row is made
ROWS = (('show_model', 'film.py', "res['tries'].append(dict(name=name, model=model, rc=rec.get('rc'), scenes=len(scenes)))", "lib.sat_by(res['tries'][-1], model, author=True)"),
        ('editor_model', 'film.py', "res['tries'].append(dict(name=name, model=model, rc=rec.get('rc'), valid=edl is not None, notes=notes))",
         "lib.sat_by(res['tries'][-1], model, author=True)"),
        ('revise_model', 'revfilm.py', "res['tries'].append(dict(name=name, model=model, rc=rec.get('rc'), valid=plan is not None, notes=notes))",
         "lib.sat_by(res['tries'][-1], model, author=True)"),
        ('hero_second', 'sched.py', "pieces=pieces(rep['views'], pid), pieces_before=before.get(pid), seen=ev)", "lib.sat_by(res['round2'][pid][tag or 'only'], model, author=True)"),
        ('hero_second', 'versions.py', "row = rows.setdefault(pid, {})[tag] = dict(session=nm, model=model, rc=rec.get('rc'), usable=False)", 'lib.sat_by(row, model, author=True)'),
        ('layers', 'sched.py', "added=lr.get('added'), error=(lr.get('error') or '')[-600:] or None)", 'lib.sat_by(info[t], layers[t][1], author=True)'))      # the passes of the surface and motion authors
JUDGES = c2vtree.has('onemodel.py')                 # the rows of the seats that judge are the rules of a run of one tool (common/onemodel.py), where the tree has them
if JUDGES:
    ROWS += (('plan_readers', 'animatic.py', "state['readers'].append(dict(name=name, model=model))", "onemodel.tools(state['readers'][-1])"),)
for key, name, row, mark in ROWS:
    lines = [x.strip() for x in c2vtree.find(name, tree).read_text().split('\n')]
    at_row = [i for i, x in enumerate(lines) if x == row or x.endswith(row)]
    assert len(at_row) == 1 and lines[at_row[0] + 1].startswith(mark), 'the row of %s in %s: %s' % (key, name, [lines[i:i + 2] for i in at_row])
sched_lines = c2vtree.find('sched.py', tree).read_text()
assert "res['round2'].setdefault(pid, {})[tag or 'only'] = dict(session=nm, model=model, rc=r2recs[nm].get('rc'), usable=ok, why=why,\n" in sched_lines
# what sat_by writes: the tool that sat, by the seat's name; nothing in a run of both tools
for mode, tools in (('codex', dict(codex='codex', claude='codex')), ('claude', dict(codex='claude', claude='claude'))):
    bind_to('rows_' + mode, dict(BASE), SLURM(mode))
    for name, tool in tools.items():
        assert lib.sat_by(dict(session='x', model=name), name, author=True) == dict(session='x', model=name, tool=tool), (mode, name)
        assert lib.sat_by(dict(model=name), name) == dict(model=name, tool=tool), (mode, name)
bind_to('rows_both', dict(BASE))
assert lib.seat is lib.SEAT['seat'] and lib.codex_off is lib.SEAT['codex_off']
for name in ('codex', 'claude'):
    assert lib.sat_by(dict(session='x', model=name), name, author=True) == dict(session='x', model=name)
print('ROWS the rows of %s carry `tool` in a run of one tool; the rows of the triage seat (closure_seat, checks/closure.py) and of the readers of the plan '
      '(plan_readers, checks/animatic.py) are rows of seats that judge: %s'
      % (', '.join(sorted({k for k, _, _, _ in ROWS})), 'common/onemodel.py writes `tool` on them' if JUDGES else 'this tree has no common/onemodel.py, which writes `tool` on them'))
print('PASS')
