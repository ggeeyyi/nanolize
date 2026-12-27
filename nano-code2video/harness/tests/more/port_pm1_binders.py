# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A program that binds a run by hand holds the run to its stamp, as a start does.

Five programs work on a run without starting through lib.init: redo.py (check_election), drivers/second.py
(snapshot), drivers/proofrun.py (--collect), checks/pilots.py (its command) and checks/realcheck.py (its command).
A start holds the config of a run against its stamp (lib.stamp_checks). These five did not: a local run whose stamp
was gone was worked on as a run of slurm, and a run of slurm into whose folder a local stamp was laid as a local run.
Now each of them asks the one comparison (lib.stamp_held: the models mode and the backend) where it has the run's
config in hand, through lib.stamp_bound.

1. By source: the five places, and no sixth. Each has its check right where it binds (pilots.py: as the first
   statements of finish(), which its command calls with the config).
2. The three commands, as an operator starts them: a run of slurm and both and a local run with its witness go on;
   a run whose stamp is gone, is another one, or was laid in later is refused with one sentence and exit code 1,
   and nothing in the run's folder has changed. drivers/proofrun.py --collect has no config in hand: a run without
   a stamp is not looked at there (the corner), and no file is opened for it.
3. redo.py and drivers/second.py, by their own lines in a process of their own: the same cases.
4. No file call more on a run of slurm and both: each of the five up to the first moment after its check, against
   the same program with a check that does nothing; and pilots.finish in a process that started through lib.init,
   against checks/pilots.py without its two lines. By Python's count, and by strace where it runs.
5. Plants.
No model session is started."""
import os
import sys
os.environ['PILOT_NODE_NAME'] = 'nodeA-101'
for k in ('PILOT_NO_HOST', 'PILOT_FARM_ONLY', 'PILOT_FAKE'):
    os.environ.pop(k, None)
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'tests' / 'core'))
from fixture import *
import c2vtree  # noqa: E402,F401
import ast
import re
import shutil
import siteconf

py = sys.executable
root = root.resolve()
SL = lambda mode: dict(backend='slurm', models=mode)      # noqa: E731
LO = lambda mode: dict(backend='local', models=mode)      # noqa: E731
A = 'its config says `backend`: %s and %s; a run starts only with the stamp it was made with, by the backend its config names'
GONE = 'no stamp.json says so (the file is gone, or it says slurm and both)'
SAYS = 'its stamp says backend "%s"'
B = ('its stamp says backend "local" and its config names no `backend`; a local run is made with both, so either this stamp was put there later or the run was made '
     'by a tree of before the key `backend`, and this command works on a run only as a start would take it')
B_START = ('its stamp says backend "local" and its config names no `backend`; a local run is made with both, so this stamp was put there later, and a run starts only '
           'as it was made')
M_GONE = ('its config says `models`: "codex" and it has no stamp.json (the stamp is gone, or the run was made as slurm, both); a run starts only with the stamp it was '
          'made with, in the mode its config names')
M_LAID = ('its stamp says "codex" and its config names no `models`; a run of one tool is made with both, so either this stamp was put there later or the run was made by a '
          'tree of before that rule, and this command works on a run only as a start would take it')
M_LAID_START = 'its stamp says "codex" and its config names no `models`; a run of one tool is made with both, so this stamp was put there later, and a run starts only as it was made'
ENV = {k: v for k, v in os.environ.items() if k not in ('ENABLE_CLAUDEAI_MCP_SERVERS', 'C2V_NO_CONNECTORS')}
LINE = 'lib.stamp_bound('
PLACES = {'redo.py': 'check_election', 'drivers/second.py': 'snapshot', 'drivers/proofrun.py': '_collect_task', 'checks/pilots.py': None, 'checks/realcheck.py': 'main'}


def planted(fn, what, word):
    """A plant: fn() holds a row against a tree whose line was taken out, and must fail there (word: of that row's own sentence)."""
    try:
        fn()
    except AssertionError as exc:
        assert word in str(exc), 'the plant (%s) fails at another place: %s' % (what, str(exc)[:400])
        return 1
    raise AssertionError('the plant is not seen: %s' % what)


# ---------------------------------------------------------------- 1. by source: the five places, and no sixth
def code_lines(text):
    """The lines of a program without their comments and without empty lines (a `#` inside a string is not looked for: none of the lines held here has one)."""
    return [ln.split('  #')[0].rstrip() for ln in text.split('\n') if ln.strip() and not ln.strip().startswith('#')]


def binders(progs):
    """{program: [the function that binds a run by hand]}: where a program outside the library says lib.own_stamp() as a statement of its own."""
    out = {}
    for rel, text in sorted(progs.items()):
        t = ast.parse(text)
        for n in ast.walk(t):
            for c in ast.iter_child_nodes(n):
                c.up = n
        for n in ast.walk(t):
            if isinstance(n, ast.Expr) and ast.unparse(n.value) == 'lib.own_stamp()':
                f = n
                while not isinstance(f, (ast.FunctionDef, ast.Module)):
                    f = f.up
                out.setdefault(rel, []).append(f.name if isinstance(f, ast.FunctionDef) else None)
    return out


def held(progs):
    """The rule: every place that binds a run by hand has its check. The statement after lib.own_stamp() is lib.stamp_bound(), or (checks/realcheck.py) the read of
    the run's config and then lib.stamp_bound(cfg); checks/pilots.py binds in its command, which calls finish() once with the config, and the first statements
    of finish() are `import lib` and lib.stamp_bound(cfg)."""
    found = binders(progs)
    assert found == {rel: [fn] for rel, fn in PLACES.items()}, 'the programs that bind a run by hand are not the five this row knows; a new one gets its check and a row here: %s' \
        % (sorted(set(found) ^ set(PLACES)) or found)
    for rel in PLACES:
        lines = code_lines(progs[rel])
        at = [i for i, ln in enumerate(lines) if ln.strip() == 'lib.own_stamp()']
        assert len(at) == 1, rel
        after = [ln.strip() for ln in lines[at[0] + 1:at[0] + 3]]
        if rel == 'checks/realcheck.py':
            ok = after == ["cfg = read(run / 'config.json') or {}", 'lib.stamp_bound(cfg)']
        elif rel == 'checks/pilots.py':
            fin = [n for n in ast.parse(progs[rel]).body if isinstance(n, ast.FunctionDef) and n.name == 'finish']
            body = [ast.unparse(s) for s in fin[0].body[1:3]] if len(fin) == 1 else []
            calls = [ln.strip() for ln in lines[at[0] + 1:] if 'finish(' in ln]
            ok = body == ['import lib', 'lib.stamp_bound(cfg)'] and isinstance(fin[0].body[3], ast.Try) and calls == ["out = finish(RUN, read(RUN / 'config.json') or {}, ask=nobody)"]
        else:
            ok = after[0] == 'lib.stamp_bound()'
        assert ok and progs[rel].count(LINE) == 1, '%s binds a run by hand and does not hold it to its stamp right there (lib.stamp_bound): %s' % (rel, after)


PROGS = {str(p.relative_to(tree)): p.read_text() for p in sorted(tree.rglob('*.py'))
         if p.relative_to(tree).parts[0] not in ('tests', 'docs') and '__pycache__' not in p.parts and str(p.relative_to(tree)) != 'common/lib.py'}
held(PROGS)
n_src = 0
for rel in PLACES:
    cut = '\n'.join(ln for ln in PROGS[rel].split('\n') if LINE not in ln)
    n_src += planted(lambda: held(dict(PROGS, **{rel: cut})), '%s without its check' % rel, 'does not hold it to its stamp right there' if rel != 'checks/pilots.py' else 'does not hold it')
n_src += planted(lambda: held(dict(PROGS, **{'drivers/sixth.py': 'import lib\n\n\ndef late(run):\n    lib.C.RUN = run\n    lib.own_stamp()\n    return run\n'})),
                 'a sixth program that binds a run by hand', 'are not the five this row knows')
moved = PROGS['checks/pilots.py'].replace('    import lib\n    lib.stamp_bound(cfg)', '    import lib', 1).replace('        save(run, d)\n', '        save(run, d)\n        lib.stamp_bound(cfg)\n', 1)
assert moved.count(LINE) == 1 and moved != PROGS['checks/pilots.py']
n_src += planted(lambda: held(dict(PROGS, **{'checks/pilots.py': moved})), 'checks/pilots.py with its check below the first write', 'does not hold it')
src_lib = c2vtree.find('lib.py', tree).read_text()
assert src_lib.count('siteconf.backend_held(') == 1 and src_lib.count('    why = stamp_held(run_cfg, made)') == 1 and src_lib.count('    why = stamp_held(run_cfg, made, bound=True)') == 1, \
    'common/lib.py: one comparison (stamp_held, which asks siteconf.backend_held once), asked by a start (stamp_checks) and by a program that binds by hand (stamp_bound)'
print('SOURCE the programs outside the library that bind a run by hand (lib.own_stamp() as a statement): %s. Each holds the run to its stamp right there: '
      'lib.stamp_bound() is the next statement (checks/realcheck.py: after the read of the config, with it; checks/pilots.py: the first statements of finish(), '
      'which its command calls once with the config). The library has one comparison, lib.stamp_held, asked by lib.stamp_checks and lib.stamp_bound. Plants seen: '
      '%d (each of the five without its check; a sixth program that binds by hand; pilots.py with its check below the first write)' % (', '.join(sorted(PLACES)), n_src))

# ---------------------------------------------------------------- the runs and the cases
HB = dict(res=[256, 144], frames=9, view_s=1)


def hb(name, more=None, made=None, bare=False, contract=False):
    """A run folder as a program that binds by hand finds it: its config, its stamp if it has one, its pin. No scheduler has started it. bare: only what
    mkrun.py leaves for a copy. The config is what the case says: nothing is added to it. contract: with an (empty) hand/contracts.json, which the command of
    drivers/proofrun.py asks for before anything else."""
    r = root / name
    for d in ('q/done', 'q/run', 'q/todo', 's', 'lease', 'tasks', 'stage', 'reports') + (() if bare else ('hand', 'set')):
        (r / d).mkdir(parents=True)
    write(r / 'config.json', dict(HB, **(more or {})))
    if made is not None:
        write(r / 'stamp.json', made)
    write(r / 'sched.json', dict(script='sched.py'))
    if contract:
        write(r / 'hand' / 'contracts.json', {})
    lib.release.pin(r, lib.read_json(r / 'config.json'), 'sched.py')
    return r


def listing(r):
    return sorted((str(p.relative_to(r)), p.lstat().st_size if p.is_file() else -1, p.lstat().st_mtime_ns) for p in r.rglob('*'))


# tag, what the config names more, the stamp, why it must not go on (None: it goes on), in words
CASES = [('c1', {}, None, None, 'slurm and both, nothing named'),
         ('c2', dict(backend='local'), LO('both'), None, 'local, with its witness and its stamp'),
         ('c3', dict(backend='local'), None, A % ('"local"', GONE), 'local, the stamp gone'),
         ('c4', dict(backend='local', models='claude'), SL('claude'), A % ('"local"', SAYS % 'slurm'), 'local and claude, the stamp now slurm and claude'),
         ('c7', {}, LO('both'), B, 'slurm, a local stamp laid into its folder'),
         ('m3', dict(models='codex'), None, M_GONE, 'slurm and codex, the stamp gone'),
         ('m7', {}, SL('codex'), M_LAID, 'slurm and both, a stamp of codex laid into its folder')]

# the one comparison, asked both ways: the same runs are refused; the first reason of each kind has the same words; the second (a stamp beside a config that
# names nothing) is worded for a program that binds by hand so that it is true of both ways such a run can come about, and a start's words are not changed
for tag, more, made, why, said in CASES:
    cfg = dict(HB, **more)
    at_start, by_hand = lib.stamp_held(cfg, made or {}), lib.stamp_held(cfg, made or {}, bound=True)
    assert by_hand == why and (at_start is None) == (why is None), (tag, at_start, by_hand)
    assert at_start == {B: B_START, M_LAID: M_LAID_START}.get(why, why), 'the sentence of a start for a run of %s is not what it was: %s' % (said, at_start)
assert lib.stamp_held(dict(HB), {}) is None and siteconf.backend_held(dict(HB), LO('both'), True) == B and siteconf.backend_held(dict(HB), LO('both')) == B_START

# ---------------------------------------------------------------- 2. the three commands, as an operator starts them
COMMANDS = {'pilots': ['checks/pilots.py', '{run}'], 'realcheck': ['checks/realcheck.py', '{run}'], 'proofrun': ['drivers/proofrun.py', '{run}', '--collect']}
# a program run from its own text with a change (a plant): the text is compiled under the program's own path and run as its command
RUNNER = r"""
import sys
path, plant = sys.argv[1], sys.argv[2]
src = open(path).read()
LINE = 'lib.stamp_bound('
if plant == 'noline':                               # (plant) the program without its check
    lines = [ln for ln in src.split('\n') if LINE in ln]
    assert len(lines) == 1, lines
    src = src.replace(lines[0] + '\n', '')
elif plant == 'late':                               # (plant, checks/pilots.py) the check below the first write of finish()
    a, b = '    import lib\n    lib.stamp_bound(cfg)', "        save(run, d)\n        return dict(tally=d['tally'], contract_notes=len(d['contract_notes']))\n"
    assert src.count(a) == 1 and src.count(b) == 1, (src.count(a), src.count(b))
    src = src.replace(a, '    import lib').replace(b, b.replace('\n', '\n        lib.stamp_bound(cfg)\n', 1))
else:
    assert plant == '', plant
sys.argv = [path] + sys.argv[3:]
exec(compile(src, path, 'exec'), {'__name__': '__main__', '__file__': path})
"""
(root / 'runner.py').write_text(RUNNER)
N_RUN = [0]


def command(place, more, made, plant=''):
    """The command of `place` on a new run folder of this case: (exit code, stdout, stderr, the run, whether anything in its folder changed)."""
    N_RUN[0] += 1
    r = hb('k%d_%s' % (N_RUN[0], place), more, made, contract=place == 'proofrun')
    words = [w.format(run=r) for w in COMMANDS[place]]
    before = listing(r)
    q = subprocess.run([py, '-B'] + ([str(tree / words[0])] if not plant else [str(root / 'runner.py'), str(tree / words[0]), plant]) + words[1:], capture_output=True, text=True,
                       timeout=300, env=ENV, cwd=str(root))
    return q.returncode, q.stdout, q.stderr, r, listing(r) != before


NOT_SEEN = []


def command_row(place, tag, more, made, why, said, plant=''):
    rc, out, err, r, changed = command(place, more, made, plant)
    if why is None or (place == 'proofrun' and made is None):      # it goes on (drivers/proofrun.py --collect has no config in hand: a run without a stamp is not looked at)
        assert 'stamp mismatch' not in out + err and rc == BASE[place][0], 'the command of %s on a run of %s does not go on as on a run of slurm and both: exit code %s, %s' \
            % (place, said, rc, (out + err)[-300:])
        if why is not None and not plant:             # NOT SEEN there: said by name, not passed in silence
            NOT_SEEN.append('%s (%s)' % (tag, said))
        return
    assert rc == 1 and err == 'stamp mismatch for %s: %s\n' % (r, why) and out == '', \
        'the command of %s on a run of %s is not refused with the one sentence and exit code 1: exit code %s, stdout %r, stderr %r' % (place, said, rc, out[-200:], err[-400:])
    assert not changed, 'the command of %s on a run of %s is refused, and something in the run\'s folder changed before that' % (place, said)


BASE = {place: command(place, {}, None)[:3] for place in COMMANDS}      # what each command does on a run of slurm and both: the measure of "it goes on"
for place in COMMANDS:
    assert 'stamp mismatch' not in BASE[place][1] + BASE[place][2] and 'Traceback' not in BASE[place][2] and BASE[place][0] in (0, 1), (place, BASE[place])
assert 'is not a run' not in BASE['proofrun'][1], 'the command of drivers/proofrun.py reaches its collect step on this test\'s run folder'


# on a run of slurm and both each command gives the bytes it gave without its check: exit code, stdout, stderr, and every file of the run's folder
def outcome(place, plant=''):
    rc, out, err, r, changed = command(place, {}, None, plant)
    files = {str(p.relative_to(r)): p.read_bytes().replace(str(r).encode(), b'@RUN@').replace(r.name.encode(), b'@NAME@') for p in sorted(r.rglob('*')) if p.is_file()}
    for name in sorted(files):                        # what differs between two processes by its nature, beside the run's own name: the moment a record was saved
        if name == 'film/delivery.json':              # (filmwork/deliver.py writes `at`, the time of the save)
            rec = json.loads(files[name])
            assert isinstance(rec.get('at'), (int, float)), rec
            files[name] = json.dumps(dict(rec, at='@AT@'), sort_keys=True).encode()
    return rc, out.replace(str(r), '@RUN@').replace(r.name, '@NAME@'), err.replace(str(r), '@RUN@').replace(r.name, '@NAME@'), files


n_bytes = {}
for place in COMMANDS:
    mine, ref = outcome(place), outcome(place, 'noline')
    other = sorted(k for k in set(mine[3]) | set(ref[3]) if mine[3].get(k) != ref[3].get(k))
    assert mine[:3] == ref[:3] and not other, 'the command of %s on a run of slurm and both does not give the bytes it gives without its check: exit codes %s and %s, stdout %s, ' \
        'stderr %s, files that differ: %s' % (place, mine[0], ref[0], 'equal' if mine[1] == ref[1] else 'differs', 'equal' if mine[2] == ref[2] else 'differs', other[:6])
    n_bytes[place] = len(ref[3])
n_cmd, n_cmd_plants = 0, 0
for place in COMMANDS:
    for tag, more, made, why, said in CASES:
        command_row(place, tag, more, made, why, said)
        n_cmd += 1
    for tag in ('c3', 'c7', 'm3') if place != 'proofrun' else ('c4', 'c7', 'm7'):
        case = [c for c in CASES if c[0] == tag][0]
        n_cmd_plants += planted(lambda: command_row(place, *case, plant='noline'), 'the command of %s without its check, %s' % (place, case[4]), 'is not refused with the one sentence')
case = [c for c in CASES if c[0] == 'c3'][0]
n_cmd_plants += planted(lambda: command_row('pilots', *case, plant='late'), 'checks/pilots.py with its check below the first write of finish()', 'something in the run\'s folder changed before that')
rc, out, err, r, changed = command('pilots', {}, None)
assert rc == 0 and changed, 'the command of checks/pilots.py writes its tally into a run it works on (so a refusal below that write would be seen)'
assert NOT_SEEN == ['c3 (local, the stamp gone)', 'm3 (slurm and codex, the stamp gone)'], NOT_SEEN
print('COMMANDS python3 checks/pilots.py RUN, python3 checks/realcheck.py RUN and python3 drivers/proofrun.py RUN --collect, each started as an operator starts it, on '
      '%d runs each (%s). A run of slurm and both and a local run with its witness go on as before (the same exit code, no such sentence). The others are refused: '
      'exit code 1, nothing on stdout, on stderr the one sentence `stamp mismatch for RUN: ...` with the words of the one comparison, and no entry of the run\'s '
      'folder has another size or time than before the command. The newly refused case (the config says codex, the stamp is gone) is refused by checks/pilots.py '
      'and checks/realcheck.py. NOT SEEN by drivers/proofrun.py --collect: %s. It has no config in hand where it binds, and it opens none for a run without a '
      'stamp, so a run whose stamp is gone goes on in it as a run of slurm and both (it copies a report and starts nothing). On a run of slurm and both each '
      'command gives the bytes it gives without its check: the same exit code, stdout and stderr, and every file of the run\'s folder byte for byte (%s; taken '
      'out of what is compared: the run\'s own name, and the time `at` in film/delivery.json, which is the moment of the save). Plants '
      'seen: %d (each command without its check, on three refused runs, the newly refused one among them where it is seen; checks/pilots.py with its check below '
      'the first write of finish(): the run\'s folder changed before the refusal)'
      % (len(CASES), '; '.join(c[4] for c in CASES), '; '.join(NOT_SEEN), ', '.join('%s %d files' % (k, v) for k, v in n_bytes.items()), n_cmd_plants))

# ---------------------------------------------------------------- 3 and 4. each place by its own lines, in a process of its own
BIND = r"""
import builtins, io, json, os, runpy, sys, time, types
from pathlib import Path
tree, place, mode, run = Path(sys.argv[1]), sys.argv[2], sys.argv[3], Path(sys.argv[4])
more = sys.argv[5:]
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
import lib
lib.pace = lambda *a, **kw: None
LINE = 'lib.stamp_bound('
seen, events, on, got = [], [], [False], dict(place=place, checks=0)


def first(a):
    return os.fsdecode(a[0]) if a and isinstance(a[0], (str, bytes, os.PathLike)) else None


def watch(mod, name):
    real = getattr(mod, name)

    def call(*a, **kw):
        if on[0]:
            seen.append([name, first(a)])
        return real(*a, **kw)
    setattr(mod, name, call)


for n in ('stat', 'lstat', 'access', 'open', 'listdir', 'scandir', 'mkdir', 'rename', 'replace', 'unlink', 'chmod', 'readlink'):
    watch(os, n)
watch(builtins, 'open')
watch(io, 'open')


def hook(name, args):
    if on[0] and (name == 'open' or name.split('.')[0] in ('os', 'tempfile', 'shutil', 'pathlib', 'glob')):
        events.append([name, first(args)])


sys.addaudithook(hook)


def mark(word):                                     # a call the kernel sees and that names nothing of the run: the window of a trace
    try:
        os.lstat('/c2v-bind-' + word)
    except OSError:
        pass


def done():
    on[0] = False
    mark('end')
    print('BIND ' + json.dumps(dict(got, seen=seen, events=events, pid=os.getpid()), sort_keys=True), flush=True)
    os._exit(0)


real = lib.stamp_bound


def bound(*a, **kw):                                # stands where lib.stamp_bound is: the check of the place, and the first moment after it
    got['checks'] += 1
    got.update(given=bool(a), held=lib.C.CFG is not None, bound=str(lib.C.RUN))
    if mode == 'reads':                             # (plant) a check that opens the run's config
        open(lib.C.RUN / 'config.json').close()
    if mode != 'before':                            # before: the same program with a check that does nothing
        try:
            real(*a, **kw)
        except SystemExit as exc:
            got['refused'] = str(exc)
            done()
    got['passed'] = True
    done()


lib.stamp_bound = bound


lib.was_here = done                                 # (plant) where the check of a program stood: the first moment after it, and no check was asked


def program(name):
    # The module of a program, from its own text; noline (plant): the text without its check. Where the check stood the child ends, as it ends after a check:
    # the lines below it are not this row's matter.
    path = str(c2vtree.find(name + '.py', tree))
    src = open(path).read()
    if mode == 'noline':
        lines = [ln for ln in src.split('\n') if LINE in ln]
        assert len(lines) == 1, lines
        src = src.replace(lines[0], lines[0][:lines[0].index(LINE)] + 'lib.was_here()')
    mod = types.ModuleType(name)
    mod.__file__ = path
    exec(compile(src, path, 'exec'), mod.__dict__)
    return mod


end = 'returned'
mark('begin')
on[0] = mode in ('mine', 'before', 'reads')
try:
    if place in ('pilots', 'realcheck'):          # python3 checks/pilots.py RUN ; python3 checks/realcheck.py RUN
        sys.argv = [place + '.py', str(run)]
        runpy.run_path(str(c2vtree.find(place + '.py', tree)), run_name='__main__')
    elif place == 'proofrun':                     # python3 drivers/proofrun.py RUN --collect
        import proofrun
        proofrun._collect_task(run)
    elif place == 'redo':                         # python3 redo.py RUN --from 5-fix --by NAME
        sys.argv = ['redo.py', str(run), '--from', '5-fix', '--by', 'the editor']
        program('redo').check_election(run, 'the editor', dict(shots={}))
    elif place == 'second':                       # python3 drivers/second.py RUN ... : the copy mkrun.py made, and the config of the scene it is copied from
        scene = types.SimpleNamespace(RUN=Path(more[0]), CFG=dict(dict(research=False, data=False), **json.loads(more[1])))
        program('second').snapshot(scene, run, run.parent / (run.name + '_dest'), 'Aa', 'the editor')
except SystemExit as exc:
    end = 'exit %s' % (exc.code,)
got['end'] = end
done()
"""
(root / 'bind.py').write_text(BIND)
STRACE = shutil.which('strace')
N_BIND = [0]


def bind(place, mode, more=None, made=None, strace=None):
    """The place, by its own lines in a process of its own, on a new run folder of this case: what the child says (and the kernel's file calls, or None)."""
    N_BIND[0] += 1
    name = 'b%d_%s' % (N_BIND[0], place)
    if place == 'second':                             # the scene it copies from has the config in hand; the copy (what mkrun.py left) has the stamp
        parent = hb(name + '_parent')
        for n in ('1-lead', '2-build', '3-look', '4-shots', '5-fix'):
            write(parent / 'stage' / (n + '.json'), {})
        r = hb(name, None, made, bare=True)
        args = [str(parent), json.dumps(more or {})]
    else:
        r, args = hb(name, more, made), []
    cmd, log = [py, '-B', str(root / 'bind.py'), str(tree), place, mode, str(r)] + args, root / (name + '.strace')
    if strace:
        cmd = [strace, '-f', '-qq', '-s', '4096', '-e', 'trace=file,getdents64', '-o', str(log)] + cmd
    q = subprocess.run(cmd, capture_output=True, text=True, timeout=300, env=ENV, cwd=str(root))
    if strace and (q.returncode != 0 or not log.exists()):
        return None                                   # strace does not run here (no ptrace in this box): the caller says so
    lines = [x for x in q.stdout.split('\n') if x.startswith('BIND ')]
    assert q.returncode == 0 and len(lines) == 1, (place, mode, q.returncode, q.stdout[-1500:], q.stderr[-3000:])
    got = json.loads(lines[0][len('BIND '):])
    # what differs between two processes by its nature: the run's own name (and the name of the scene it copies from), and the process number in a name
    norm = lambda x: re.sub(r'(?<![0-9])%d(?![0-9])' % got['pid'], '@PID@', str(x).replace(str(r), '@RUN@').replace(name, '@NAME@'))      # noqa: E731
    got['seen'], got['events'], got['run'], got['kernel'] = [(n, norm(x)) for n, x in got['seen']], [(n, norm(x)) for n, x in got['events']], str(r), None
    if strace:
        text = log.read_text(errors='replace').split('\n')
        at = [i for i, ln in enumerate(text) if '/c2v-bind-begin' in ln or '/c2v-bind-end' in ln]
        assert len(at) == 2, 'the two marks of the trace: %s' % at
        got['kernel'] = []
        for ln in text[at[0] + 1:at[1]]:
            m = re.match(r'(?:\d+\s+)?(\w+)\((.*)', ln)
            if m:                                     # (a line that is no call: a signal, the end of a process)
                named = re.search(r'"((?:[^"\\]|\\.)*)"', m.group(2))
                got['kernel'].append((m.group(1), norm(named.group(1)) if named else None))
    return got


def line_row(place, tag, more, made, why, said, mode='line'):
    g = bind(place, mode, more, made)
    assert g['checks'] == 1 and g['bound'] == g['run'], '%s on a run of %s: its own lines do not reach the check of the run it bound: %s' % (place, said, {k: g[k] for k in g if k not in ('seen', 'events')})
    if why is None:
        assert g.get('passed') and 'refused' not in g, '%s on a run of %s does not go on: %s' % (place, said, g.get('refused'))
    else:
        assert g.get('refused') == 'stamp mismatch for %s: %s' % (g['run'], why), '%s on a run of %s is not refused with the one sentence: %s' % (place, said, g.get('refused') or 'it goes on')
    return g


n_line = 0
for place in ('redo', 'second'):
    for tag, more, made, why, said in CASES:
        g = line_row(place, tag, more, made, why, said)
        assert g['held'] and not g['given'], '%s gives lib the config where it binds, and the check takes that one: %s' % (place, (g['held'], g['given']))
        n_line += 1
n_line_plants = 0
for place in ('redo', 'second'):
    for tag in ('c3', 'm3'):
        case = [c for c in CASES if c[0] == tag][0]
        n_line_plants += planted(lambda: line_row(place, *case, mode='noline'), '%s without its check, %s' % (place, case[4]), 'do not reach the check')
for place, given, held_ in (('pilots', True, False), ('realcheck', True, False), ('proofrun', False, False)):      # the three commands hand the check what they have: the config they read, or nothing
    g = line_row(place, *CASES[0])
    assert (g['given'], g['held']) == (given, held_), (place, g['given'], g['held'])
print('LINES redo.py (check_election) and drivers/second.py (snapshot), each by its own lines in a process of its own, to the first moment after the check, on %d '
      'runs each: the check is reached once, for the run the place bound, with the config the place gave lib; the same runs go on and the same are refused, with '
      'the same sentence, as at a start. drivers/second.py binds the copy it works on, with the config of the scene it copies from: in the whole command the lines '
      'before (lib.same_stamp, pool/mkrun.py) end a copy whose stamp is not its scene\'s first (by reading). The second reason (a stamp beside a config that '
      'names nothing) has the words of a program that binds by hand, true of a stamp put there later and of a run made by a tree of before the rule; a start\'s '
      'two sentences are what they were. Plants seen: %d (each without its check, on a local run whose stamp is gone and on the newly refused run whose config '
      'says codex: the lines no longer reach it)' % (len(CASES), n_line_plants))


# 4. no file call more on a run of slurm and both
def first_other(a, b):
    """Where two lists of calls part: the place, and the call of each there."""
    at = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return 'at %d: %s and %s' % (at, a[at] if at < len(a) else 'nothing', b[at] if at < len(b) else 'nothing')


def count_row(place, which='mine', strace=None):
    mine, before = bind(place, which, strace=strace), bind(place, 'before', strace=strace)
    if strace and (mine is None or before is None):
        return None
    assert mine['checks'] == before['checks'] == 1, place
    keys = ('kernel',) if strace else ('seen', 'events')
    for k in keys:
        assert mine[k] == before[k] and len(before[k]) >= 1, '%s makes a file call more, or another one, with its check than with a check that does nothing, on a run of slurm ' \
            'and both: %d and %d %s (%s)' % (place, len(mine[k]), len(before[k]), k, first_other(mine[k], before[k]))
    return [len(before[k]) for k in keys]


counts, n_count_plants, kernel = {}, 0, {}
for place in ('redo', 'second', 'proofrun', 'pilots', 'realcheck'):
    counts[place] = count_row(place)
    n_count_plants += planted(lambda: count_row(place, 'reads'), '%s with a check that opens the run\'s config' % place, 'makes a file call more')
    kernel[place] = count_row(place, strace=STRACE) if STRACE else None
    if kernel[place] is not None:
        n_count_plants += planted(lambda: count_row(place, 'reads', strace=STRACE), '%s with a check that opens the run\'s config, by the kernel\'s count' % place, 'makes a file call more')
by_kernel = ('by strace (file calls and getdents64 between two marks, -f): %s calls of the kernel, equal call for call and name for name'
             % ', '.join('%s %d' % (p, k[0]) for p, k in kernel.items())) if all(k is not None for k in kernel.values()) else \
    'strace %s: NO count of the kernel\'s calls is made by this row here' % ('does not run in this test\'s box' if STRACE else 'is not in this test\'s box')

# pilots.finish in a process that started through lib.init (the scheduler's call at the end of a scene), against checks/pilots.py without its two lines
FINISH = r"""
import builtins, io, json, os, sys, types
from pathlib import Path
tree, run, which = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
import lib
lib.pace = lambda *a, **kw: None
lib._beat = lambda: None
lib.log = lambda *a: None
path = str(c2vtree.find('pilots.py', tree))
src = open(path).read()
TWO = '    import lib\n    lib.stamp_bound(cfg)'
assert src.count(TWO) == 1
tail = src[src.index(TWO) + len(TWO):].split('\n', 1)
if which == 'before':                               # checks/pilots.py without its two lines
    src = src.replace(TWO + tail[0] + '\n', '')
elif which == 'reads':                              # (plant) a check that reads the run's config
    src = src.replace(TWO, "    import lib\n    lib.stamp_bound(read(Path(run) / 'config.json'))")
assert ('lib.stamp_bound(' in src) == (which != 'before')
mod = types.ModuleType('pilots_under_test')
mod.__file__ = path
exec(compile(src, path, 'exec'), mod.__dict__)
lib.init(run)                                       # a scheduler's start
cfg = lib.read_json(run / 'config.json')
seen, events, on = [], [], [False]


def first(a):
    return os.fsdecode(a[0]) if a and isinstance(a[0], (str, bytes, os.PathLike)) else None


def watch(m, name):
    real = getattr(m, name)

    def call(*a, **kw):
        if on[0]:
            seen.append([name, first(a)])
        return real(*a, **kw)
    setattr(m, name, call)


for n in ('stat', 'lstat', 'access', 'open', 'listdir', 'scandir', 'mkdir', 'rename', 'replace', 'unlink', 'chmod', 'readlink'):
    watch(os, n)
watch(builtins, 'open')
watch(io, 'open')


def hook(name, args):
    if on[0] and (name == 'open' or name.split('.')[0] in ('os', 'tempfile', 'shutil', 'pathlib', 'glob')):
        events.append([name, first(args)])


sys.addaudithook(hook)


def mark(word):
    try:
        os.lstat('/c2v-bind-' + word)
    except OSError:
        pass


mark('begin')
on[0] = True
out = mod.finish(run, cfg, log=lambda *a: None)
on[0] = False
mark('end')
print('FINISH ' + json.dumps(dict(out=out, seen=seen, events=events, pid=os.getpid(), kept=sorted(lib._MADE)), sort_keys=True), flush=True)
os._exit(0)
"""
(root / 'finish.py').write_text(FINISH)


def finish(which, strace=None):
    N_BIND[0] += 1
    name = 'f%d' % N_BIND[0]
    r = hb(name)
    cmd, log = [py, '-B', str(root / 'finish.py'), str(tree), str(r), which], root / (name + '.strace')
    if strace:
        cmd = [strace, '-f', '-qq', '-s', '4096', '-e', 'trace=file,getdents64', '-o', str(log)] + cmd
    q = subprocess.run(cmd, capture_output=True, text=True, timeout=300, env=ENV, cwd=str(root))
    if strace and (q.returncode != 0 or not log.exists()):
        return None
    lines = [x for x in q.stdout.split('\n') if x.startswith('FINISH ')]
    assert q.returncode == 0 and len(lines) == 1, (which, q.returncode, q.stdout[-1500:], q.stderr[-3000:])
    got = json.loads(lines[0][len('FINISH '):])
    assert 'error' not in got['out'] and got['kept'] == [str(r)], (which, got['out'], got['kept'])
    norm = lambda x: re.sub(r'(?<![0-9])%d(?![0-9])' % got['pid'], '@PID@', str(x).replace(str(r), '@RUN@'))      # noqa: E731
    got['seen'], got['events'], got['kernel'] = [(n, norm(x)) for n, x in got['seen']], [(n, norm(x)) for n, x in got['events']], None
    if strace:
        text = log.read_text(errors='replace').split('\n')
        at = [i for i, ln in enumerate(text) if '/c2v-bind-begin' in ln or '/c2v-bind-end' in ln]
        assert len(at) == 2, 'the two marks of the trace: %s' % at
        got['kernel'] = []
        for ln in text[at[0] + 1:at[1]]:
            m = re.match(r'(?:\d+\s+)?(\w+)\((.*)', ln)
            if m:
                named = re.search(r'"((?:[^"\\]|\\.)*)"', m.group(2))
                got['kernel'].append((m.group(1), norm(named.group(1)) if named else None))
    return got


def finish_row(which='mine', strace=None):
    mine, before = finish(which, strace), finish('before', strace)
    if strace and (mine is None or before is None):
        return None
    keys = ('kernel',) if strace else ('seen', 'events')
    for k in keys:
        assert mine[k] == before[k] and len(before[k]) >= 2, 'pilots.finish in a process that started through lib.init makes a file call more, or another one, than checks/pilots.py ' \
            'without its two lines, on a run of slurm and both: %d and %d %s (%s)' % (len(mine[k]), len(before[k]), k, first_other(mine[k], before[k]))
    return [len(before[k]) for k in keys]


f_counts = finish_row()
n_fin_plants = planted(lambda: finish_row('reads'), 'a finish() whose check reads the run\'s config', 'makes a file call more')
f_kernel = finish_row(strace=STRACE) if STRACE else None
if f_kernel is not None:
    n_fin_plants += planted(lambda: finish_row('reads', strace=STRACE), 'a finish() whose check reads the run\'s config, by the kernel\'s count', 'makes a file call more')
print('COUNT no file call more on a run of slurm and both. Each of the five places by its own lines, from the start of its command to the first moment after its '
      'check, against the same program with a check that does nothing: equal call for call (wrapped os calls and audit events of Python: %s); %s. pilots.finish in '
      'a process that started through lib.init, as the scheduler calls it at the end of a scene, against checks/pilots.py without its two lines: equal call for '
      'call, %d wrapped os calls and %d audit events%s. Plants seen: %d (a check that opens the run\'s config, at each place and in finish(), by Python\'s count%s). '
      'The count takes out of the names it compares the run\'s own name and the process number in a temporary name, and nothing else'
      % ('; '.join('%s %d and %d' % (p, c[0], c[1]) for p, c in counts.items()), by_kernel, f_counts[0], f_counts[1],
         ', and %d calls of the kernel by strace' % f_kernel[0] if f_kernel is not None else '; no count of the kernel\'s calls here',
         n_count_plants + n_fin_plants, ' and by the kernel\'s' if f_kernel is not None else ''))
print('port_pm1_binders ok')
