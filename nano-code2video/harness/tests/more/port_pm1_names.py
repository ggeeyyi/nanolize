# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The name of a run and its stamp: the three doors that give a name to a run (pool/mkrun.py, drivers/second.py, a
film for its scenes), and the order in which a second version gets its stamp.

The stamp of a run (RUN/stamp.json) is kept for the life of a process by the run's folder (siteconf.made), and a
kept "no stamp" is never asked again: that is what keeps a run of both tools at one look. So a supply that lives
has an answer for every name it has seen, and two things must not happen: a folder must not bring a stamp of its
own, and a run that gets a stamp must not come under a name the pool has held before.

1. A folder that holds a stamp.json and no sched.json is no run, and mkrun.py leaves no stamp it did not write:
   it refuses the folder in one sentence before anything is made, whatever the mode of the new run. (A run of both
   tools writes no stamp, so the old file would have been the run's: it would have started as a run of one tool.)
   No tree before the modes writes a file of that name, so nothing that was made before the modes can make this
   refusal fire. The look is one call on RUN/stamp.json in mkrun.py's process: a run of both tools names the file
   in no other call and opens POOL/runs.txt once, to add its line, as the tree before the modes does; a run of
   one tool names it once more, when it puts its stamp in place, and reads runs.txt once before that.
2. A name POOL/runs.txt already holds (lib.names_held), at each door, both ways, with a supply that lives through
   it (supply.Pool in a process of its own, which has looked at the pool before):
   both tools -> removed -> a run with a stamp under the same name: REFUSED in one sentence that says to choose
   another name, nothing is made, and the supply says what it said. This is the only thing that holds this way:
   no keeper sees a stamp that appears after it has kept "no stamp".
   a run with a stamp -> removed -> asked about while it is not there -> a run with a stamp again (the same mode
   or another): REFUSED the same way, by the same line: the name is one runs.txt holds.
   a run with a stamp -> removed -> both tools under the same name: the run is made as the tree before the modes
   makes it, and reads nothing for the rule. What the supply that lived through it then says is the keeper's half
   (siteconf.made holds a kept answer that names a mode to its file): this test asks the keeper of its tree
   whether it does, holds the supply to the answer of a supply that starts now where it does, and says NOT HELD
   ON THIS TREE in its output where it does not.
   The doors: mkrun.py (the run it makes); second.py (the final name of the second version; the folder it worked
   in is removed, as after every refused second version); a film that has a stamp, at its start, before any of
   its scenes is made (a scene the film made itself before a restart is its own, and is not refused).
3. second.py, the command itself (second.main with the real mkrun.py; only the copy of the parent's work, which
   is not this test's matter, is a stand-in): one second.py process asks about two run folders, its parent and
   the new folder, each with one look (two calls); the new folder is first asked about AFTER mkrun.py has
   returned, never before, and its stamp is complete, the parent's own, before the folder has its final name."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'tests' / 'core'))
from fixture import *
import c2vtree  # noqa: E402,F401
import builtins
import io
import time as real_time
import siteconf

lib.pace = lambda *a, **kw: None
lib.log = lambda *a: None
py = sys.executable
SLURM = lambda mode: dict(backend='slurm', models=mode)
Mismatch = lib.release.Mismatch
def forget():
    """A new process, as far as the stamps go: the keeper (siteconf.made) keeps nothing after this, and the seam has not started a run yet (lib._MADE)."""
    siteconf._made.clear()
    lib._MADE.clear()
pool = root / 'pool'
pool.mkdir()
book = root / 'book.txt'
# mkrun.py in a process that writes down every call that names a stamp.json or a runs.txt, in order
WATCH = r'''
import builtins, io, os, runpy, sys
book, seen = sys.argv[1], []
def watch(mod, name, key):
    real = getattr(mod, name)
    def call(*a, **kw):
        for x in list(a) + list(kw.values()):
            if isinstance(x, (str, bytes, os.PathLike)) and os.path.basename(os.fsdecode(x)) in ('stamp.json', 'runs.txt'):
                how = (a[1] if len(a) > 1 and isinstance(a[1], str) else kw.get('mode', 'r')) if key == 'open' else ''
                seen.append(' '.join(w for w in (key, os.path.basename(os.fsdecode(x)), how) if w))
        return real(*a, **kw)
    setattr(mod, name, call)
for n in ('stat', 'lstat', 'access', 'open', 'listdir', 'scandir', 'rename', 'replace', 'unlink', 'remove', 'readlink'):
    watch(os, n, 'os.' + n)
watch(builtins, 'open', 'open')
watch(io, 'open', 'open')
sys.argv = sys.argv[2:]
try:
    runpy.run_path(sys.argv[0], run_name='__main__')
finally:
    with io.open(book, 'w') as f:
        f.write('\n'.join(seen))
'''
# a supply that lives: supply.Pool in a process of its own; for each line it is sent it looks at the pool and answers
SUPPLY = r'''
import importlib.util, json, sys
from pathlib import Path
tree, pool = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
spec = importlib.util.spec_from_file_location('test_supply', c2vtree.find('supply.py', tree))
sup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sup)
P = sup.Pool(str(pool))
P.log = lambda *a: None
for line in sys.stdin:
    served = sorted(r.name for r in P.runs())
    print(json.dumps(dict(served=served, no_codex=bool(P.no_codex()), stamps={n: P.stamp(pool / n) for n in line.split()})), flush=True)
'''
(root / 'supply_at.py').write_text(SUPPLY)


class Supply:
    def __init__(self, where):
        self.p = subprocess.Popen([py, '-B', str(root / 'supply_at.py'), str(tree), str(where)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)

    def says(self, *names):
        """What the supply says now: the runs it serves, no_codex(), and the stamp it holds for each of the names."""
        self.p.stdin.write(' '.join(names) + '\n')
        self.p.stdin.flush()
        line = self.p.stdout.readline()
        assert line, 'the supply has ended'
        return json.loads(line)

    def end(self):
        self.p.stdin.close()
        assert self.p.wait(timeout=60) == 0


def new_says(where, *names):
    """What a supply that starts now says."""
    s = Supply(where)
    try:
        return s.says(*names)
    finally:
        s.end()


def mkrun(where, name, cfg, *more):
    """mkrun.py as a command; what it named of the two files is in mkrun.seen afterwards."""
    cmd = [py, '-c', WATCH, str(book), str(c2vtree.find('mkrun.py', tree)), str(where), name, '--no-auth', '--hi', '2', '--med', '3', '--config', json.dumps(cfg)]
    p = subprocess.run(cmd + list(more), capture_output=True, text=True)
    mkrun.seen = [x for x in book.read_text().split('\n') if x]
    return p


def stamp_of(cfg):
    """What this site makes of a config (None: the site refuses it)."""
    try:
        return siteconf.stamp(cfg)
    except SystemExit:
        return None


def one_line(p, *words):
    assert p.returncode != 0 and p.stderr.strip().count('\n') == 0 and all(w in p.stderr for w in words), (p.returncode, p.stderr, words)


def refused(fn, exc, *words):
    try:
        fn()
    except exc as e:
        assert all(w in str(e) for w in words) and '\n' not in str(e), (str(e), words)
        return str(e)
    raise AssertionError('not refused: %s' % (words,))


def judge(door, lived, new, holds):
    """A run of both tools has come under the name of a removed run that had a stamp: the supply that lived through it
    against one that starts now. Equal where the keeper of the tree holds a kept answer that names a mode to its file."""
    if lived == new:
        print('supply         %-10s stamp -> removed -> both tools under the same name: the supply that lived through it says what one that starts now says' % door)
        return
    assert not holds, 'the keeper of this tree holds a kept answer to its file, and the supply that lived through %s says %s where one that starts now says %s' % (door, lived, new)
    print('supply         %-10s stamp -> removed -> both tools under the same name: NOT HELD ON THIS TREE. Its keeper (siteconf.made) answers from memory for a folder whose '
          'stamp.json has gone: the supply that lived through it says %s where one that starts now says %s. The run itself was made as it always was'
          % (door, json.dumps(lived, sort_keys=True), json.dumps(new, sort_keys=True)))


listing = lambda: sorted((str(x.relative_to(root)), x.read_bytes() if x.is_file() and not x.is_symlink() else None) for x in root.rglob('*') if x != book)
lines = lambda where: [x.strip() for x in (where / 'runs.txt').read_text().split('\n') if x.strip()] if (where / 'runs.txt').exists() else []
both, one = stamp_of({}) == {}, [m for m in ('claude', 'codex') if stamp_of(dict(models=m)) == SLURM(m)]
modes = ([{}] if stamp_of({}) is not None else []) + [dict(models=m) for m in one]
assert modes, 'this site makes a run of some mode'
probe = root / 'probe'                              # does the keeper of this tree hold a kept answer that names a mode to its file?
probe.mkdir()
write(probe / 'stamp.json', SLURM('claude'))
assert siteconf.made(probe) == SLURM('claude')
(probe / 'stamp.json').unlink()
HELD = siteconf.made(probe) == {}
forget()

# ---------------------------------------------------------------- 1. a folder that brings a stamp.json
for i, (what, text) in enumerate((('the stamp of a run of Claude sessions only', json.dumps(SLURM('claude'))), ('a stamp of both tools', json.dumps(SLURM('both'))),
                                  ('a file that is no stamp', 'not a stamp'), ('a link to nowhere', None))):
    r = pool / ('left_%d' % i)
    r.mkdir()
    if text is None:
        os.symlink('nowhere', r / 'stamp.json')
    else:
        (r / 'stamp.json').write_text(text)
    before = listing()
    for cfg in modes:
        for more in ((), ('--check-config',), ('--hold',)):
            p = mkrun(pool, r.name, cfg, *more)
            one_line(p, str(r), 'stamp.json', 'no sched.json', 'remove the folder or choose another name')
            assert mkrun.seen == ['os.lstat stamp.json'], 'one look at the file, and nothing after it: %s' % mkrun.seen
    assert listing() == before, 'a folder that brings a stamp.json: nothing is made in it and the file is left as it was (%s)' % what
    print('mkrun refused  a folder that holds %s and no sched.json, in %d modes, also with --check-config and --hold' % (what, len(modes)))
empty = pool / 'empty'                              # a folder with nothing in it (second.py makes one for mkrun.py) is a name like any other
empty.mkdir()
p = mkrun(pool, 'empty', modes[0])
assert p.returncode == 0 and (empty / 'sched.json').exists(), p.stderr
p = mkrun(pool, 'empty', modes[0])                  # a run: the sentence of the tree before the modes, before any look at a stamp
one_line(p, '%s exists already' % empty)
assert mkrun.seen == [], mkrun.seen
if both:
    p = mkrun(pool, 'plain', {})
    assert p.returncode == 0 and not (pool / 'plain' / 'stamp.json').exists(), p.stderr
    assert mkrun.seen == ['os.lstat stamp.json', 'open runs.txt a'], 'a run of both tools: one look at RUN/stamp.json; runs.txt is opened once, to add the run: %s' % mkrun.seen
    p = mkrun(pool, 'plain_held', {}, '--hold')
    assert p.returncode == 0 and mkrun.seen == ['os.lstat stamp.json'], (p.stderr, mkrun.seen)
    print('mkrun both     names RUN/stamp.json in one call (os.lstat) and POOL/runs.txt in one (the append); with --hold in none')
for m in one:
    p = mkrun(pool, 'first_' + m, dict(models=m))
    assert p.returncode == 0 and json.loads((pool / ('first_' + m) / 'stamp.json').read_text()) == SLURM(m), p.stderr
    at = {x: mkrun.seen.index(x) for x in ('os.lstat stamp.json', 'os.replace stamp.json', 'open runs.txt a')}
    read = [i for i, x in enumerate(mkrun.seen) if x == 'open runs.txt r']
    assert at['os.lstat stamp.json'] == 0 and len(read) == 1 and read[0] < at['os.replace stamp.json'] < at['open runs.txt a'], \
        'a run of one tool: the look, runs.txt read once, the stamp put in place whole, then the line in runs.txt: %s' % mkrun.seen
    assert [x for x in mkrun.seen if x.endswith('stamp.json')] == ['os.lstat stamp.json', 'os.replace stamp.json'], mkrun.seen
    print('mkrun %-8s names RUN/stamp.json in one call before it writes (os.lstat) and once to put the stamp in place; POOL/runs.txt is read once before that' % m)

# ---------------------------------------------------------------- 3. (and the door of 2.) second.py as a command
SECOND = r'''
import builtins, io, json, os, subprocess, sys, types
from pathlib import Path
tree, run, name, more = Path(sys.argv[1]), Path(sys.argv[2]).resolve(), sys.argv[3], sys.argv[4:]
sys.path.insert(0, str(tree))
sys.argv = ['second.py', str(run), name, '--version', 'lock_Aa', '--by', 'the editor', '--no-auth'] + more      # the command takes RUN first, like sched.py
import c2vtree  # noqa: E402,F401
import siteconf
events, quiet = [], []
def watch(mod, n, key):
    real = getattr(mod, n)
    def call(*a, **kw):
        for x in list(a) + list(kw.values()):
            if not quiet and isinstance(x, (str, bytes, os.PathLike)) and os.path.basename(os.fsdecode(x)) in ('stamp.json', 'runs.txt'):
                p = Path(os.fsdecode(x))
                events.append(['look', key, 'runs.txt' if p.name == 'runs.txt' else 'parent' if p.parent == run else 'new'])
        return real(*a, **kw)
    setattr(mod, n, call)
for n in ('stat', 'lstat', 'access', 'open', 'listdir', 'scandir'):
    watch(os, n, 'os.' + n)
watch(builtins, 'open', 'open')
watch(io, 'open', 'open')
import second
sys.modules['sched'] = types.SimpleNamespace(RUN=run, CFG=dict(research=False, data=False))      # `import sched as scene` in make(): the scene's scheduler is not this test's matter
second.idle.ended = lambda r: True                  # the parent is a stopped scene
second.snapshot = lambda scene, tmp, dest, version, by: events.append(['copy', tmp.name])      # the copy of the parent's work
second.records.manual = lambda *a, **kw: None
real_run, real_rename = subprocess.run, os.rename
def mkrun(cmd, *a, **kw):
    events.append(['mkrun starts', str(cmd[3])])
    got = real_run(cmd, *a, **kw)
    events.append(['mkrun returned', str(cmd[3])])
    return got
def rename(a, b, *more, **kw):
    if Path(b) == run.parent / name:                # the moment the folder gets its final name
        quiet.append(1)
        events.append(['named', sorted(n for n in os.listdir(a) if 'stamp' in n), siteconf._made_now(Path(a) / siteconf.MADE)])
        del quiet[:]
    return real_rename(a, b, *more, **kw)
subprocess.run, os.rename = mkrun, rename
try:
    second.main()
finally:
    subprocess.run, os.rename = real_run, real_rename
    print('SECOND ' + json.dumps(events))
'''
(root / 'second_at.py').write_text(SECOND)


def second(parent, name, *more):
    """second.py PARENT NAME --version lock_Aa --by ... as a command: (the process, what it did in order)."""
    got = subprocess.run([py, '-B', str(root / 'second_at.py'), str(tree), str(parent), name] + list(more), capture_output=True, text=True, timeout=300)
    out = [x for x in got.stdout.split('\n') if x.startswith('SECOND ')]
    assert len(out) == 1, (got.returncode, got.stdout[-1500:], got.stderr[-3000:])
    ev = json.loads(out[0][len('SECOND '):])
    return got, ev, [e[0] if e[0] != 'look' else 'look ' + e[2] for e in ev]


parents = {}
for parent_cfg in ([{}] if both else []) + [dict(models=m) for m in one]:
    mode = parent_cfg.get('models', 'both')
    assert mkrun(pool, 'parent_' + mode, parent_cfg).returncode == 0
    parent, made = pool / ('parent_' + mode), stamp_of(parent_cfg)
    parents[mode] = parent
    got, ev, kinds = second(parent, 'other_' + mode, '--hold')
    assert got.returncode == 0, (got.returncode, got.stdout[-1500:], got.stderr[-3000:])
    back = kinds.index('mkrun returned')
    assert kinds.count('mkrun starts') == kinds.count('mkrun returned') == kinds.count('copy') == kinds.count('named') == 1, kinds
    again = [e[1] for e in ev if e[0] == 'look' and e[2] == 'parent'][2:]      # past the one look at the parent
    assert kinds.count('look new') == 2 and again == (['os.stat'] if made and HELD else []), \
        'one second.py process asks about two run folders, each with one look of two calls; a keeper that holds a kept stamp to its file (HELD) asks the file of a ' \
        'parent that has a stamp once more, by one os.stat, when second.py asks about the parent again (lib.same_stamp): %s' % [e[1:] for e in ev if e[0] == 'look']
    assert not again or kinds.index('mkrun returned') < len(kinds) - 1 - kinds[::-1].index('look parent') < kinds.index('look new'), kinds
    assert 'look new' not in kinds[:back], 'the folder of the new run is asked about only after mkrun.py has returned: %s' % kinds
    assert kinds.index('look parent') < kinds.index('mkrun starts') and kinds.count('look new') == kinds[back:kinds.index('copy')].count('look new'), \
        'the parent before mkrun.py; the stamp mkrun.py wrote before anything is copied: %s' % kinds
    assert kinds.index('copy') < kinds.index('named'), kinds
    named = [e for e in ev if e[0] == 'named'][0]
    assert named[1:] == [['stamp.json'] if made else [], made], 'the stamp of a second version is complete, and its parent\'s, before the folder has its final name: %s' % named
    listed = [e[1] for e in ev if e[0] == 'look' and e[2] == 'runs.txt']
    assert listed == (['os.stat', 'open'] if made else []) and (not made or back < kinds.index('look runs.txt') < kinds.index('copy')), \
        'a second version without a stamp reads nothing of runs.txt (it is held: not registered); one with a stamp reads it once, before anything is copied: %s' % kinds
    dest = pool / ('other_' + mode)
    assert dest.is_dir() and ((dest / 'stamp.json').exists() == bool(made)) and siteconf.made(dest) == made and str(dest) not in lines(pool)
    assert not [x for x in pool.iterdir() if x.name.startswith('.other_')], 'the folder mkrun.py worked in has its final name'
    print('second.py      parent %-13s asks about 2 run folders (the parent before mkrun.py, the new folder after it returned and before the copy), 2 calls each%s; '
          'at its final name the stamp of the new run is %s' % ('parent_%s:' % mode, ', and one os.stat more of the parent\'s stamp (this tree\'s keeper holds a kept stamp to its file)' if again else '',
                                                                json.dumps(made, sort_keys=True) if made else 'none, as the parent\'s'))

# ---------------------------------------------------------------- 2. a name runs.txt holds, at each door, with a supply that lives
if both and one:
    m = one[0]
    lived = Supply(pool)
    # ---- mkrun.py: both tools -> removed -> a run with a stamp under the same name
    assert mkrun(pool, 'n1', {}).returncode == 0 and str(pool / 'n1') in lines(pool)
    s = lived.says('n1')
    assert 'n1' in s['served'] and s['stamps'] == dict(n1={}), 'the supply has looked at the run: it has no stamp: %s' % s
    shutil.rmtree(pool / 'n1')                      # the run is removed; its line stays in runs.txt, and the supply lives on
    was, before, listed = lived.says('n1'), listing(), lines(pool)
    for cfg in [dict(models=x) for x in one]:
        for more in ((), ('--check-config',), ('--hold',)):
            p = mkrun(pool, 'n1', cfg, *more)
            one_line(p, str(pool / 'n1'), 'runs.txt', 'choose another name', json.dumps(SLURM(cfg['models']), sort_keys=True))
            assert 'os.replace stamp.json' not in mkrun.seen and 'open runs.txt a' not in mkrun.seen, mkrun.seen
    assert listing() == before and lines(pool) == listed and not (pool / 'n1').exists(), 'a name the pool\'s list holds, asked for with a stamp: nothing is made'
    assert lived.says('n1') == was == new_says(pool, 'n1')
    p = mkrun(pool, 'n', dict(models=m))            # a name is a whole line of the list: `n` is not `n1`
    assert p.returncode == 0, p.stderr
    p = mkrun(pool, 'n1', {})                       # the same name for a run of both tools: as the tree before the modes
    assert p.returncode == 0 and not (pool / 'n1' / 'stamp.json').exists() and mkrun.seen == ['os.lstat stamp.json', 'open runs.txt a'], (p.stderr, mkrun.seen)
    print('refused        mkrun.py   both tools -> removed -> a run with a stamp under the same name (%s): one sentence, nothing made, the supply that lived through it '
          'says what it said; a run of both tools takes the name and reads nothing for it' % ', '.join(one))
    # ---- mkrun.py: a run with a stamp -> removed -> both tools under the same name
    assert mkrun(pool, 'n2', dict(models=m)).returncode == 0
    s = lived.says('n2')
    assert 'n2' in s['served'] and s['stamps'] == dict(n2=SLURM(m)), 'the supply has looked at the run: its stamp: %s' % s
    shutil.rmtree(pool / 'n2')
    p = mkrun(pool, 'n2', {})
    assert p.returncode == 0 and not (pool / 'n2' / 'stamp.json').exists() and mkrun.seen == ['os.lstat stamp.json', 'open runs.txt a'], (p.stderr, mkrun.seen)
    assert (pool / 'n2' / 'config.json').read_text() == json.dumps({}, indent=1)
    judge('mkrun.py', lived.says('n2'), new_says(pool, 'n2'), HELD)
    # ---- mkrun.py: a run with a stamp -> removed -> asked about while it is not there -> a run with a stamp again, of the same mode or another. A process that
    # asked while the folder had no stamp says "no stamp" for the rest of its life, with every keeper: only the refusal holds this, as it holds the first case
    assert mkrun(pool, 'n3', dict(models=m)).returncode == 0
    assert lived.says('n3')['stamps'] == dict(n3=SLURM(m))
    shutil.rmtree(pool / 'n3')
    was, before, listed = lived.says('n3'), listing(), lines(pool)      # the supply asks about the name while no folder stands there
    for cfg in [dict(models=x) for x in one]:
        for more in ((), ('--check-config',), ('--hold',)):
            p = mkrun(pool, 'n3', cfg, *more)
            one_line(p, str(pool / 'n3'), 'runs.txt', 'choose another name', json.dumps(SLURM(cfg['models']), sort_keys=True))
            assert 'os.replace stamp.json' not in mkrun.seen and 'open runs.txt a' not in mkrun.seen, mkrun.seen
    assert listing() == before and lines(pool) == listed and not (pool / 'n3').exists() and lived.says('n3') == was, 'a name the pool\'s list holds, asked for with a stamp: nothing is made'
    print('refused        mkrun.py   a run with a stamp -> removed -> asked about -> a run with a stamp again under the same name (%s): one sentence, nothing made, the supply '
          'that lived through it says what it said' % ', '.join(one))
    # ---- second.py: both tools -> removed -> a second version with a stamp under the same name
    assert mkrun(pool, 'v1', {}).returncode == 0
    assert lived.says('v1')['stamps'] == dict(v1={})
    shutil.rmtree(pool / 'v1')
    was, before, listed = lived.says('v1'), listing(), lines(pool)
    for x in one:
        for more in ((), ('--hold',)):
            got, ev, kinds = second(parents[x], 'v1', *more)
            last = [t for t in got.stderr.strip().split('\n') if t.strip()][-1]
            assert got.returncode == 2 and all(w in last for w in ('error: ', str(pool / 'v1'), 'runs.txt', 'choose another name', json.dumps(SLURM(x), sort_keys=True))), \
                (got.returncode, got.stderr[-1500:])
            assert 'copy' not in kinds and 'named' not in kinds and kinds.count('mkrun returned') == 1 and kinds.count('look runs.txt') == 2, kinds
    assert listing() == before and lines(pool) == listed and not (pool / 'v1').exists(), \
        'a second version with a stamp under a name the pool\'s list holds: nothing is left, the folder it worked in is removed: %s' % sorted(set(listing()) ^ set(before))[:6]
    assert lived.says('v1') == was == new_says(pool, 'v1')
    print('refused        second.py  both tools -> removed -> a second version with a stamp under the same name (%s): one sentence, nothing left, the supply that lived '
          'through it says what it said' % ', '.join(one))
    # ---- second.py: a run with a stamp -> removed -> a second version of both tools under the same name
    assert mkrun(pool, 'v2', dict(models=m)).returncode == 0
    assert lived.says('v2')['stamps'] == dict(v2=SLURM(m))
    shutil.rmtree(pool / 'v2')
    got, ev, kinds = second(parents['both'], 'v2')
    assert got.returncode == 0 and (pool / 'v2').is_dir() and not (pool / 'v2' / 'stamp.json').exists(), (got.returncode, got.stderr[-1500:])
    assert [e[1] for e in ev if e[0] == 'look' and e[2] == 'runs.txt'] == ['os.stat', 'open'] and kinds.index('named') < kinds.index('look runs.txt'), \
        'a second version without a stamp reads runs.txt once, where the tree before the modes reads it: to register the run (variant.register): %s' % kinds
    assert lines(pool).count(str(pool / 'v2')) == 1
    judge('second.py', lived.says('v2'), new_says(pool, 'v2'), HELD)
    lived.end()

    # ---- a film, in this process (film.py's own stage_scenes; the supply lives in a process of its own, on the film's pool)
    sys.path.insert(0, str(tree / 'tests' / 'more'))
    import _film  # noqa: E402

    class Clock:
        looks = 0

        def sleep(self, _):
            Clock.looks += 1
            assert Clock.looks < 40, 'the film waits for scenes that have ended'

        def __getattr__(self, k):
            return getattr(real_time, k)

    class Named:
        """While it is on: every call of this process that names a runs.txt."""
        def __enter__(self):
            self.calls, self.real = [], []
            for mod, name in [(os, n) for n in ('stat', 'lstat', 'access', 'open')] + [(builtins, 'open'), (io, 'open')]:
                real = getattr(mod, name)

                def call(*a, _real=real, _key=name, **kw):
                    self.calls += [_key for x in list(a) + list(kw.values()) if isinstance(x, (str, bytes, os.PathLike)) and os.path.basename(os.fsdecode(x)) == 'runs.txt']
                    return _real(*a, **kw)
                self.real.append((mod, name, real))
                setattr(mod, name, call)
            return self

        def __exit__(self, *exc):
            for mod, name, real in reversed(self.real):
                setattr(mod, name, real)

    def start_film():
        """The checks of the start of the film's scheduler (lib.init: start_mode; the film ends on what they raise: the line and 78)."""
        lib.C.RUN, lib.C.S, lib.C.Q, lib.C.CFG = run, run / 's', run / 'q', None
        forget()
        with Named() as net:
            lib.stamp_checks()
        return net.calls

    # both tools -> removed -> a scene of a film that has a stamp, under the same name
    assert mkrun(root, 'A', {}).returncode == 0 and lines(root) == [str(root / 'A')]
    lived = Supply(root)
    assert lived.says('A')['stamps'] == dict(A={})
    shutil.rmtree(root / 'A')
    f, show, sc = _film.film_run([[8], [8]], cfg=dict(models=m))
    write(run / 'stamp.json', SLURM(m))
    (run / 'scenes').mkdir(exist_ok=True)
    for i, name in enumerate('AB', 1):
        (run / 'scenes' / ('%d.md' % i)).write_text('A lamp on a desk. It is night.\n\nThe second paragraph.\n')
    assert start_film() == ['stat', 'open'], 'a scene this film has made itself (its config names the film\'s own scene text: a restart of the film) is the film\'s'
    for name in 'AB':
        write(root / name / 'config.json', {})      # held scenes as mkrun.py made them: the film has handed them nothing yet
    was, before = lived.says('A', 'B'), listing()
    said = refused(start_film, Mismatch, str(run), 'runs.txt', 'its scene run A ', 'choose another film name', json.dumps(SLURM(m), sort_keys=True))
    assert issubclass(lib.StampMismatch, Mismatch) and listing() == before and lines(root) == [str(root / 'A')], 'the film is refused at its start: nothing is made, no scene has its stamp'
    assert lived.says('A', 'B') == was == new_says(root, 'A', 'B')
    print('refused        a film     both tools -> removed -> a scene of a film with a stamp (%s) under the same name: one sentence at the film\'s start, before any scene is '
          'made; the supply that lived through it says what it said. A scene the film made itself before a restart is not refused' % m)
    lived.end()
    # a run with a stamp -> removed -> a scene of a film of both tools, under the same name
    (run / 'stamp.json').unlink()
    assert mkrun(root, 'qA', dict(models=m)).returncode == 0
    lived = Supply(root)
    assert lived.says('qA')['stamps'] == dict(qA=SLURM(m))
    shutil.rmtree(root / 'qA')
    f, show, sc = _film.film_run([[8], [8]], prefix='q')
    for name in ('qA', 'qB'):
        write(root / name / 'config.json', {})
    assert start_film() == [], 'a film without a stamp reads nothing of runs.txt at its start'
    f.time = Clock()
    res = f.stage_scenes(show)
    assert all(v['state'] == 'done' for v in res['scenes'].values()) and {str(root / 'qA'), str(root / 'qB')} <= set(lines(root)), (res, lines(root))
    assert not (root / 'qA' / 'stamp.json').exists() and 'models' not in lib.read_json(root / 'qA' / 'config.json'), 'the scene of a film of both tools is made as it always was'
    judge('a film', lived.says('qA'), new_says(root, 'qA'), HELD)
    lived.end()
else:
    print('this site does not make both a run of both tools and a run of one tool: the cases of a name that comes again are not run here')
print('PASS')
