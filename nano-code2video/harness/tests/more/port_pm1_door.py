# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A run that waits because its stamp changed is let go on by `gate.py RUN --resume` only when its folder holds the
stamp of its start again.

A scheduler or a film whose stamp changes while it works stops and waits (lib.still_made, lib.stamp_wait: exit code
2, RUN/blocked.json with the kind StampChanged). The sentence of that wait tells the person to put the stamp back
and then to resume. Before this door, `gate.py RUN --resume` moved the marker without a look at the stamp.

1. The marker of such a wait carries the stamp of the start as its field `stamp`; its other fields are what they
   were.
2. `gate.py RUN --resume`, the real program, with the stamp still changed (another mode; another backend; gone; a
   file that says slurm and both; a file that is no stamp; a folder of that name; a link to nothing): one sentence
   (what the run was started as, what the file says now, the way on), exit code 1, and nothing in the run folder
   has changed: the marker is there byte for byte. With the stamp back: the reference's line, exit code 0, the
   marker moved. For a run of one tool and for a run of both tools on `local`.
3. A marker of that kind without the field, or with a field that is no stamp of a new mode: refused in its own
   sentence, also when the folder holds a stamp. Never let go on a guess.
4. A marker of another kind, a run that does not wait, and the marker shown without --resume: the output and the
   exit code of gate.py without the added lines, and lib is not loaded.
5. Plants: the door taken out; the door after the move of the marker; a wait whose marker lacks the field.
6. Two rows hold what they mean on a tree alone and on a joined one. By source: up to the move of the marker gate.py
   names the kind once and judges nothing itself; lines of another part after the move are not the door's. The
   output of a resume that goes on: the reference's one line and nothing else; only for a local run on a tree with
   the part that speaks after such a resume, that part's two lines follow. Each with plants.
No model session is started."""
import os
import re
import sys
os.environ['PILOT_NODE_NAME'] = 'nodeA-101'
for k in ('PILOT_NO_HOST', 'PILOT_FARM_ONLY', 'PILOT_FAKE'):
    os.environ.pop(k, None)
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'tests' / 'core'))
from fixture import *
import c2vtree  # noqa: E402,F401
import gate
import siteconf
from _port_pm1_facts import FACTS  # noqa: E402

py = sys.executable
root = root.resolve()
lib.pace = lambda *a, **kw: None
lib._beat = lambda: None                              # no heartbeat thread in a test
LOG = []
lib.log = lambda *a: LOG.append(' '.join(str(x) for x in a))
SL = lambda mode: dict(backend='slurm', models=mode)      # noqa: E731
LO = lambda mode: dict(backend='local', models=mode)      # noqa: E731
GATE = c2vtree.find('gate.py', tree)
src = GATE.read_text()
BLOCK = [ln for ln in src.split('\n') if ln.startswith(("        if marker.get('kind') == 'StampChanged':", '            import lib ', '            refused = lib.stamp_door(target, marker)',
                                                         '            if refused:', '                sys.exit(refused)'))]
assert len(BLOCK) == 5 and src.count('\n'.join(BLOCK) + "\n        was = resume(target) or {}\n") == 1, 'gate.py: the door is five added lines, right before the marker is moved: %s' % BLOCK
RESUME = "        was = resume(target) or {}\n"          # the move of the marker (the reference's line)
KIND = "        if marker.get('kind') == 'StampChanged':"


def judges_nothing(text):
    """What this row holds of gate.py's text: up to the move of the marker gate.py names the kind once, in the door, loads lib once, there, and names no
    stamp file and no keeper of stamps: the door judges nothing itself, its one question is lib.stamp_door. What stands after the move is not the door's and
    not this row's: another part may ask the keeper there for a reason of its own (the lines for a machine without a scheduler do)."""
    upto = text[:text.index(RESUME)]
    door = upto[upto.rindex(KIND):]
    assert door.count('StampChanged') == 1 and upto.count('StampChanged') == 1 and upto.count('import lib') == 1 and door.count('import lib') == 1 \
        and 'stamp.json' not in upto and 'siteconf' not in upto, 'gate.py names the kind once and judges nothing itself before it moves the marker: %s' % door.split('\n')[:6]


judges_nothing(src)
LATER = RESUME + "        import siteconf\n        siteconf.made(target)\n"      # lines of another part after the move, as a tree joined with that part has them
judges_nothing(src.replace(RESUME, LATER) if 'siteconf' not in src else src)
SOURCE = [('the door itself asks the keeper', '            refused = lib.stamp_door(target, marker)', "            import siteconf\n            refused = lib.stamp_door(target, marker) or (siteconf.made(target) != marker.get('stamp') and 'no')"),
          ('the door itself looks at the stamp file', '            refused = lib.stamp_door(target, marker)', "            refused = None if (target / 'stamp.json').exists() else 'the stamp is gone'"),
          ('a line that names siteconf before the move of the marker', KIND, '        import siteconf\n' + KIND),
          ('a second place that names the kind before the move', KIND, "        kinds = ('StampChanged',)\n" + KIND)]


def variant(name, text):
    """gate.py with another text, in a copy of the tree made of links (it finds the install beside itself)."""
    d = root / name
    d.mkdir()
    for p in tree.iterdir():
        if p.name != 'gate.py':
            (d / p.name).symlink_to(p)
    (d / 'gate.py').write_text(text)
    return d / 'gate.py'


joined = '\n'.join(BLOCK) + '\n'
BEFORE = variant('gate_before', src.replace(joined, ''))      # gate.py without the added lines
AFTER = variant('gate_after', src.replace(joined + "        was = resume(target) or {}\n", "        was = resume(target) or {}\n" + joined))      # the door after the move
assert BEFORE.read_text().count('StampChanged') == 0 and AFTER.read_text().index('was = resume(target)') < AFTER.read_text().index('StampChanged')
WRAP = ('import os, runpy, sys\nsys.argv = sys.argv[1:]\nsys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0])))\n'
        'runpy.run_path(sys.argv[0], run_name="__main__")\nprint("LIB_LOADED", "lib" in sys.modules)\n')


def run_gate(r, *more, program=GATE, wrap=False):
    cmd = [py] + (['-c', WRAP] if wrap else []) + [str(program), str(r)] + list(more)
    return subprocess.run(cmd, capture_output=True, text=True, timeout=300)


def mk(name, cfg, made):
    r = root / name
    if made and made['backend'] != 'slurm' and cfg.get('backend') is None:
        cfg = dict(cfg, backend=made['backend'])      # (a run of another backend than slurm names it in its config, as every door that makes one writes it: siteconf.backend_held)
    for d in ('q/done', 'q/run', 'q/todo', 's', 'hand', 'lease', 'tasks', 'stage', 'set', 'reports'):
        (r / d).mkdir(parents=True)
    write(r / 'config.json', cfg)
    if made:
        write(r / 'stamp.json', made)
        if made['backend'] == 'local':                # (a run of one local machine, built by hand: the facts of its machine lie in the run)
            write(r / 'machine.json', FACTS)
    pin(r)
    return r


def start(r):
    """A new process starts on the run, as a scheduler does (lib.init)."""
    lib.C.CFG = None
    for x in (lib.C.SUB, lib.C.SAME, lib.C.CTL):
        x.clear()
    siteconf._made.clear()
    lib._MADE.clear()
    del LOG[:]
    lib.init(r)


def look_again(r):
    """The keeper is told to look, as a keeper that holds its answer to the file sees by itself."""
    try:
        siteconf.made(r, fresh=True)
    except (ValueError, OSError):
        pass


def waits(name, made, stage='3-set', change=None):
    """A run started with the stamp `made` whose stamp then goes (or is changed by `change`): where something would
    start the process is refused, and it stops and waits as the scheduler and the film do (lib.stamp_wait)."""
    r = mk(name, dict(frames=9, **({} if made['models'] == 'both' else dict(models=made['models']))), made)
    start(r)
    (change or (lambda run: (run / 'stamp.json').unlink()))(r)
    look_again(r)
    try:
        lib.still_made()
    except lib.StampChanged as exc:
        assert lib.stamp_wait(stage, exc) == gate.EXIT
        return r, exc
    raise AssertionError('%s: the stamp changed and nothing was refused' % name)


def files(r):
    return {str(p.relative_to(r)): (p.read_bytes() if p.is_file() and not p.is_symlink() else None) for p in sorted(r.rglob('*')) if 'lease' not in p.parts}


def put(r, what):
    """The stamp.json of the run is made to be `what`: None (gone), a stamp, a text, 'folder', 'link'."""
    p = r / 'stamp.json'
    if p.is_symlink() or p.is_file():
        p.unlink()
    elif p.is_dir():
        p.rmdir()
    if what is None:
        return
    if what == 'folder':
        p.mkdir()
    elif what == 'link':
        p.symlink_to('nowhere')
    elif isinstance(what, dict):
        write(p, what)
    else:
        p.write_text(what)


def refused(r, made, says, program=GATE):
    """The row of a resume that must not go on: the sentence, the exit code, nothing changed in the run."""
    before = files(r)
    p = run_gate(r, '--resume', program=program)
    head = '%s is not resumed: the run was started as backend "%s", models "%s" and %s now says ' % (r, made['backend'], made['models'], r / 'stamp.json')
    tail = '; put %s back as the run was made: %s; then python3 %s %s --resume\n' % (r / 'stamp.json', json.dumps(made, sort_keys=True), GATE, r)
    assert p.returncode == 1 and p.stdout == '', 'the resume was not refused: rc %s, %r %r' % (p.returncode, p.stdout[-300:], p.stderr[-300:])
    after = files(r)
    assert after == before and (r / gate.MARKER).exists() and not (r / gate.PREVIOUS).exists() and not (r / gate.WAITED).exists(), \
        'the marker was moved, or something of the run changed: %s' % sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    assert p.stderr.count('\n') == 1 and p.stderr.startswith(head) and p.stderr.endswith(tail) and p.stderr[len(head):-len(tail)].startswith(says), 'another sentence: %r' % p.stderr
    return p.stderr


SPEAKS = 'backend.unkept(' in src[src.index(RESUME):]     # told by the tree: it has the part that speaks after a resume of a run made on a machine without a scheduler


def follows(r):
    """The lines after the reference's line when a resume goes on: exactly these. For a run that is not local: none, on every tree. For a local run: none on a
    tree without the part that speaks there; on a tree with it, that part's two lines, in its own words: its one function is asked here as gate.py asks it
    (backend.unkept, for the pool of the run and the backend of its stamp), after the resume, so in the state gate.py asked it in."""
    p = r / 'stamp.json'
    made = json.loads(p.read_text()) if p.is_file() else {}
    if not SPEAKS or made.get('backend', 'slurm') == 'slurm':
        return []
    import backend
    lines = [str(x) for x in backend.unkept(gate.pool_of(r), made['backend'])]
    assert len(lines) == 2, 'the part that speaks after a resume of a local run says %d lines here, not its two: %s' % (len(lines), lines)
    return lines


def goes_on(r, program=GATE):
    """The row of a resume that goes on: the reference's line, exit code 0, the marker moved as it was. The output is the reference's one line and nothing
    else; only for a local run on a tree with the part that speaks after such a resume, that part's two lines follow, and nothing else (follows)."""
    was = (r / gate.MARKER).read_bytes()
    p = run_gate(r, '--resume', program=program)
    want = ['%s: the marker is now %s; a node of the pool starts the scheduler again' % (r.name, gate.PREVIOUS)] + follows(r)
    assert p.returncode == 0 and p.stderr == '' and p.stdout == ''.join(x + '\n' for x in want), \
        'the resume did not go on: rc %s, %r %r (the lines asked for: %d)' % (p.returncode, p.stdout[-400:], p.stderr[-300:], len(want))
    assert not (r / gate.MARKER).exists() and (r / gate.PREVIOUS).read_bytes() == was and len((r / gate.WAITED).read_text().splitlines()) == 1, 'the marker was not moved as it was'


def planted(fn, what, word):
    try:
        fn()
    except AssertionError as exc:
        assert word in str(exc), 'the plant (%s) fails at another place: %s' % (what, str(exc)[:400])
        return 1
    raise AssertionError('the plant is not seen: %s' % what)


# ---------------------------------------------------------------- 1. the marker carries the stamp of the start
r, exc = waits('one', SL('codex'))
marker = lib.read_json(r / gate.MARKER)
assert marker['stamp'] == SL('codex') and marker['kind'] == 'StampChanged' and marker['state'] == 'WAITING' and marker['stage'] == '3-set', marker
assert marker['resume'] == [lib.stamp_way(r, SL('codex'))] == exc.resume and marker['reason'] == ' '.join(str(exc).split()), marker
assert sorted(marker) == sorted(['state', 'stage', 'reason', 'at', 'since', 'resume', 'run', 'kind', 'stamp']), sorted(marker)
print('MARKER a run that waits because its stamp changed: RUN/blocked.json has the kind StampChanged and the field `stamp` %s, the stamp of the start; its other fields '
      'are the ones gate.block writes (%s)' % (json.dumps(marker['stamp'], sort_keys=True), ', '.join(k for k in marker if k != 'stamp')))

# ---------------------------------------------------------------- 2. the stamp still changed; the stamp back
STATES = [('gone', None, 'nothing: the file is gone'), ('another mode', SL('claude'), 'backend "slurm", models "claude"'),
          ('another backend', LO('codex'), 'backend "local", models "codex"'), ('a file that says slurm and both', SL('both'), 'backend "slurm", models "both"'),
          ('a file that is no stamp', '{"backend": "sl', 'what is no stamp ('), ('a stamp of a mode this tree does not have', '{"backend": "slurm", "models": "fable"}', 'what is no stamp ('),
          ('a folder of that name', 'folder', 'what is no stamp ('), ('a link to nothing', 'link', 'what is no stamp (')]
said = {}
for what, state, says in STATES:
    put(r, state)
    said[what] = refused(r, SL('codex'), says)
put(r, SL('codex'))
goes_on(r)
print('RESUME a run started as slurm, codex, that waits: gate.py RUN --resume is refused with one sentence and exit code 1, and no file of the run changes, while its '
      'stamp.json is: %s. With the stamp back it goes on: the reference\'s line, exit code 0, the marker moved byte for byte' % '; '.join(w for w, _, _ in STATES))
print('SENTENCE', said['gone'].strip().replace(str(root), '@ROOT@').replace(str(tree), '@TREE@'))
# a run of both tools on `local`: the marker carries the stamp of the start (and the config its witness of the backend)
r2, _ = waits('local', LO('both'), stage='film')
for what, state, says in (('gone', None, 'nothing: the file is gone'), ('slurm and both written out', SL('both'), 'backend "slurm", models "both"'), ('local, codex', LO('codex'), 'backend "local", models "codex"')):
    put(r2, state)
    refused(r2, LO('both'), says)
put(r2, LO('both'))
goes_on(r2)
# another change than "gone" at the stop itself: the run started as local, claude; its file then says slurm, claude
r3, exc3 = waits('moved', LO('claude'), change=lambda run: write(run / 'stamp.json', SL('claude')))
assert 'now says backend "slurm", models "claude"' in str(exc3) and lib.read_json(r3 / gate.MARKER)['stamp'] == LO('claude')
refused(r3, LO('claude'), 'backend "slurm", models "claude"')
put(r3, LO('claude'))
goes_on(r3)
print('RESUME the same for a run of both tools on local (stamp gone; slurm and both written out; another mode) and for a run whose backend changed under it: refused '
      'until the folder holds the stamp of the start, then let go on. The wait of a film is written by the same function (lib.stamp_wait), with the film\'s stage')
for rel in ('sched.py', 'drivers/film.py'):
    text = (tree / rel).read_text()
    assert text.count('lib.stamp_wait(') == 1 and len(re.findall(r'\n    except lib\.StampChanged as (\w+):[^\n]*\n        return lib\.stamp_wait\([^\n]*, \1\)\n', text)) == 1, '%s: the handler of a changed stamp' % rel

# ---------------------------------------------------------------- 3. a marker without the field
r4, _ = waits('older', SL('codex'))
whole = lib.read_json(r4 / gate.MARKER)
SENT = '%s is not resumed: it waits because its stamp changed, and its marker does not carry the stamp the run was started with' % r4
FIELDS = [('no field', None), ('a word', 'codex'), ('an empty object', {}), ('slurm and both', SL('both')), ('a backend this tree does not have', dict(backend='moon', models='codex')),
          ('one key', dict(backend='slurm')), ('a key more', dict(SL('codex'), more=1)), ('a list', ['slurm', 'codex'])]
for what, field in FIELDS:
    rec = {k: v for k, v in whole.items() if k != 'stamp'}
    if field is not None:
        rec['stamp'] = field
    for state in (None, SL('codex')):                 # also when the folder holds the stamp: the marker cannot say that it is the one of the start
        put(r4, state)
        write(r4 / gate.MARKER, rec)
        before = files(r4)
        p = run_gate(r4, '--resume')
        assert p.returncode == 1 and p.stdout == '' and p.stderr.count('\n') == 1 and p.stderr.startswith(SENT), (what, state, p.returncode, p.stderr[-400:])
        assert files(r4) == before and not (r4 / gate.PREVIOUS).exists(), what
write(r4 / gate.MARKER, whole)
put(r4, SL('codex'))
goes_on(r4)
print('OLDER a marker of the kind StampChanged whose field `stamp` is not the stamp of a new mode (%s): refused in its own sentence, with the stamp gone and with a stamp '
      'in the folder; the marker stays byte for byte. With the field back the run goes on' % '; '.join(w for w, _ in FIELDS))

# ---------------------------------------------------------------- 4. every other wait: gate.py as it was
def other(name, kind, **more):
    r = mk(name, dict(frames=9), None)
    (r / 'stage').mkdir(exist_ok=True)
    if kind != 'none':
        gate.block(r, '4-shots', 'shot S2 has one author', ['add an author', 'or take the shot out'], **(dict(kind=kind) if kind else {}), **more)
    return r


same = lambda p, r: (p.returncode, p.stdout.replace(r.name, '@RUN@').replace(str(r), '@PATH@'), p.stderr.replace(r.name, '@RUN@').replace(str(r), '@PATH@'))      # noqa: E731
n_same = 0
for i, (kind, more, args) in enumerate([('Refused', {}, ('--resume',)), (None, {}, ('--resume',)), ('NoHome', {}, ('--resume',)), ('ScenesBlocked', dict(state='WAITING_FOR_SCENES', scenes=['a']), ('--resume',)),
                                        ('none', {}, ('--resume',)), ('none', {}, ()), ('Refused', {}, ()), ('StampLike', dict(stamp=SL('codex')), ('--resume',))]):
    a, b = other('o%da' % i, kind, **more), other('o%db' % i, kind, **more)
    pa, pb = run_gate(a, *args, wrap=True), run_gate(b, *args, program=BEFORE, wrap=True)
    assert pa.stdout.endswith('LIB_LOADED False\n') and pb.stdout.endswith('LIB_LOADED False\n'), (kind, args, pa.stdout[-200:], pa.stderr[-300:])
    out_a, out_b = same(pa, a), same(pb, b)
    if not args and kind != 'none':                   # the marker shown: the moment it was written differs between the two runs
        strip = lambda t: '\n'.join(ln for ln in t[1].split('\n') if '"at"' not in ln and '"since"' not in ln)      # noqa: E731
        assert out_a[0] == out_b[0] == 0 and strip(out_a) == strip(out_b) and out_a[2] == out_b[2], (kind, out_a, out_b)
    else:
        assert out_a == out_b, 'gate.py %s for a marker of the kind %s is not gate.py without the added lines: %s / %s' % (' '.join(args), kind, out_a, out_b)
    assert sorted(p.name for p in a.iterdir()) == sorted(p.name for p in b.iterdir()), (kind, args)
    n_same += 1
r5, _ = waits('shown5', SL('codex'))
p5, p5b = run_gate(r5, wrap=True), run_gate(r5, program=BEFORE, wrap=True)
assert p5.returncode == 0 and p5.stdout == p5b.stdout and p5.stdout.endswith('LIB_LOADED False\n') and json.loads(p5.stdout[:p5.stdout.rindex('LIB_LOADED')])['stamp'] == SL('codex'), p5.stdout[-300:]
print('OTHER %d cases of a marker of another kind (Refused, no kind, NoHome, a film that waits for scenes, a kind of another name that carries a field `stamp`), a run '
      'that does not wait, and the marker shown without --resume: the output, the exit code and the files are those of gate.py without the added lines, and lib is not '
      'loaded. A waiting marker of the kind StampChanged is shown as before, with its field' % n_same)

# ---------------------------------------------------------------- 5. plants
r6, _ = waits('p_out', SL('codex'))
n = planted(lambda: refused(r6, SL('codex'), 'nothing: the file is gone', program=BEFORE), 'the door taken out', 'the resume was not refused')
r7, _ = waits('p_after', SL('codex'))
n += planted(lambda: refused(r7, SL('codex'), 'nothing: the file is gone', program=AFTER), 'the door after the move of the marker', 'the marker was moved')
real_block = gate.block
gate.block = lambda *a, **kw: real_block(*a, **{k: v for k, v in kw.items() if k != 'stamp'})
try:
    r8, _ = waits('p_field', SL('codex'))
finally:
    gate.block = real_block
put(r8, SL('codex'))
n += planted(lambda: goes_on(r8), 'a wait whose marker lacks the field', 'the resume did not go on')
print('PLANTS seen: %d (gate.py without the door lets a run go on whose stamp is gone; the door after the move refuses but the marker is gone; a wait written without the '
      'field is not let go on even with the stamp back)' % n)
# the by-source row and the output of a resume that goes on, each held against a gate.py with another text
n_src = sum(planted(lambda: judges_nothing(src.replace(old, new)), what, 'judges nothing itself before it moves the marker') for what, old, new in SOURCE if src.count(old) == 1)
assert n_src == len(SOURCE)
FIRST = variant('gate_first', src.replace("the marker is now %s; a node of the pool", "the marker now is %s; a node of the pool"))      # the reference's line with other words
MORE = variant('gate_more', src.replace("    else:\n        print(json.dumps(marker, indent=1))", "        print('one line more')\n    else:\n        print(json.dumps(marker, indent=1))"))      # one line after everything a resume says
assert FIRST.read_text() != src and MORE.read_text().count("print('one line more')") == 1
n_out = 0
for name, made, program, what in (('p_first', SL('codex'), FIRST, 'the reference\'s line with other words'), ('p_first_local', LO('both'), FIRST, 'the reference\'s line with other words, a local run'),
                                  ('p_more', SL('codex'), MORE, 'a second line after a resume of a run that is not local'),
                                  ('p_more_local', LO('both'), MORE, 'a line more after everything a resume of a local run says (%s)' % ('a third line after the two of the part that speaks there' if SPEAKS else
                                                                                                                                   'a second line: this tree has no part that speaks there'))):
    rp, _ = waits(name, made)
    put(rp, made)
    n_out += planted(lambda: goes_on(rp, program=program), what, 'the resume did not go on')
print('SOURCE gate.py up to the move of the marker names the kind once and loads lib once, both in the door, and names no stamp file and no keeper of stamps; what '
      'stands after the move is another part\'s (a text with `import siteconf` and a question to the keeper after the move passes; this tree %s). Plants seen: %d '
      '(the door itself asks the keeper; the door itself looks at stamp.json; a line that names siteconf before the move; a second place that names the kind)'
      % ('has such lines' if 'siteconf' in src else 'has none', n_src))
print('OUTPUT a resume that goes on says the reference\'s one line and nothing else. Only for a local run on a tree with the part that speaks after such a resume '
      '(told by gate.py\'s own text: %s) that part\'s two lines follow, as its own function says them, and nothing else. Plants seen: %d (the first line with other '
      'words, for a run of slurm and for a local run; one line more after everything, for a run of slurm and for a local run: %s)'
      % ('this tree has it' if SPEAKS else 'this tree has none, so nothing follows', n_out, 'a third line after the two' if SPEAKS else 'a second line where none may follow'))
print('port_pm1_door ok')
