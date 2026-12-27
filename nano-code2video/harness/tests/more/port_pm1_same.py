# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""What a caller and a counter of the tree before the modes find as they found it: the `main` of every program,
and the files the processes of a whole test look at.

1. No name of a program is bound again. A test of the tree before the modes takes `main` out of a driver and
   reaches the driver's own names through it (tests/more/data_regress.py: runpy.run_path(DRIVER)['main'], then
   main.__globals__['lib']). So, in every program of the tree that has a `main` at its top (the 62 of the tree
   before the modes are named here and must all be there): `main` is bound once, by a plain `def` with no
   decorator, nothing else at the top of the file binds the name, and no function declares it global. And no
   name that a `def` or a `class` binds at the top of one of the 62 is bound a second time there; the three
   names the tree before the modes binds twice are listed, and no other is. The rules are tried on planted
   sources first.
   THE JOIN (this part joined with the other parts of the tree): sched.py binds `wait` a second time there, with a def of
   its own that is lib.wait unless the config says `advice`. That one name is held beside the three, for the
   reason shown by a run in part 2 (WAIT): in a run whose config does not name `advice` the scheduler's `wait`
   takes what lib.wait takes, hands lib.wait the same arguments once, and gives back what it returns.
2. `main` taken as that test takes it, from the two programs that start with a made run and nothing else
   (sched.py and drivers/film.py; mkrun.py makes the runs, held): its name, its module, the file of its code, no
   closure, no wrapper, the names it runs in are the program's own (the program's `lib` and the function itself
   are among them), and every name the top of the program binds on the tree before the modes is one of them.
   The names the top of the program binds on this tree and not on that one are printed.
3. tests/more/second_farm.py, a test of the tree before the modes that makes second versions (starts of a scene
   scheduler, second.py, mkrun.py, redo.py), run whole with every process of it counted. The counter is loaded
   into each process as it starts, and the test must still pass. On a site of both tools:
   stamp.json   on the tree before the modes no call names such a file. Here a process asks about a run folder
                once, with at most two calls for a file that is not there: a scene scheduler asks about one
                folder (its run), second.py about two (the run it is made from and the new folder), and
                mkrun.py looks at its new folder with one call. Every call is one of these.
   config.json  a scene scheduler reads its run's config through lib.cfg() once, at the first question that is
                asked of it, and a scheduler that ends before any question does not read it that way. The
                start of the mode reads no config of its own: lib.start_mode takes the one the check of the
                install has just read. So the opens of a config.json are the number of the tree before the
                modes (FARM): 663 by the nine starts of a scene scheduler, and the same by all other
                processes.
On the tree before the modes this file holds the same rules and prints the same numbers."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'tests' / 'core'))
from fixture import *
import c2vtree  # noqa: E402,F401
import ast
import siteconf

py = sys.executable
NEW = hasattr(lib, 'start_mode')                    # the tree before the modes has no start of the mode
# the programs of the tree before the modes (v0.1.0) that have a `main` at their top
PROGRAMS = '''
checks/realcheck.py common/ask.py configref.py drivers/adopt.py drivers/compare.py drivers/dnexp.py drivers/film.py
drivers/hero.py drivers/proofrun.py drivers/refonly.py drivers/relock.py drivers/relook.py drivers/second.py
drivers/variant.py filmwork/beats.py kit/animatic/build.py kit/archive/archive.py kit/archive/blendcheck.py
kit/build.py kit/cammount.py kit/channels.py kit/closeup/extract.py kit/closeup/look.py kit/compose_scan.py
kit/graphic/capture.py kit/graphic/facts.py kit/graphic/fonts.py kit/graphic/seq.py kit/lensfilm/lensfilm.py
kit/medium/bake.py kit/meshview.py kit/onpicture/onpic.py kit/onpicture/track.py kit/operate/look.py
kit/people/people.py kit/photostats.py kit/pilots/motion.py kit/proofs.py kit/prooftrack.py kit/qc/again.py
kit/qc/qc.py kit/reel.py kit/samecam.py kit/soundcheck.py kit/telemetry.py lanework/lookfarm.py node/hold.py
node/pworker.py pool/morehomes.py pool/notify.py pool/supply.py poolreport.py records.py redo.py report.py sched.py
tools/library_fetch.py tools/release/scan.py tools/release/selftest.py tools/release/snapshot.py trials/estimate.py
usage.py
'''.split()
# the names a `def` or a `class` binds at the top of one of them that are bound a second time there, on that tree
TWICE = '''
drivers/film.py:slate sched.py:code_task sched.py:stage
'''.split()
# THE JOIN (this part joined with the other parts of the tree). On the joined tree sched.py binds `wait` twice at its top: the import from lib and
# a def of its own ("lib.wait, and with config `advice` a look for what the sessions at work were not given"; `_wait = wait` keeps lib's just before it). Every
# `wait(` of the scheduler, and every hook that takes the scheduler's `wait`, gets that def. The entry stands for one reason, and the reason is shown by a run
# (part 2, the row WAIT), not taken from the text: in a run whose config does not name `advice`, `_wait` is lib.wait itself, the def takes exactly what lib.wait
# takes, and each call of it is one call of lib.wait with the same arguments, whose result it returns. On a tree with this part alone the name is bound once, and this
# entry fails the row there.
JOIN_TWICE = ['sched.py:wait']
# the names the top of sched.py and of drivers/film.py binds on that tree
NAMES = {'sched.py': '''
C CANDS CFG CLOSURE COMPOSE Count DPS DP_DIRS FARM FF FLOOR FMAX FREE FTOTAL HAND HERE JUDGE KIT KITX KIT_NEW LANES
LAYER_KEY LEAD_AGAIN LIVE LIVE2 LONG LOOKS LOOKV MEDIUM MOTION_LEFT MOTS NOTES NOW NPACK NoBallot OWNER PILOTS
PROTECT_ALWAYS PROTECT_GROUPS Path Q QCACT QUESTIONS REAL REF REVISE ROLES RUN RX RY Refused S SCENE_LINE SCENE_TEXT
SC_MIN SECOND SET SIM SIZES SOUND SURFS TERM TIME VIEWS _Context _context _stage ahead animatic answer aside asis_s
assetledger author blur_note budgets_text build_files build_keys builder_fill bullets c2vtree cam_pick cam_tasks
cam_vote camkind card_listed cards_list carry check_plan check_seats close_views closure code_task compare compiles
compose compulsory contextlib copy_into count courseuse crop_text cut cuts daily decide deliver drop_cams
drop_layers duration editsafe elect empty evidence failure farm_book farm_event farm_evidence farm_inputs
farm_layout farm_need farmprice figureplan files_of fill finish_best finish_open finish_plan finish_score
fix_refusal fix_verdict flow forecast forecast_from frame_text frametiles gate hand hand_over handle_of hard has_ref
hidden_card horizon jprompt json judge judged jumps_of keep_views kit_cards kit_libs kit_on kits lanerun layer_files
layer_tasks layer_vote lessnote lib lock lock_files lock_record lock_view locked log look_pick lookfarm main
materialbank math mediumlane min_authors mods_of moot motion_left motion_noted motion_told new_failures new_session
nframes norm_contracts norm_regions np ok_json os owner owner_stage pair_result photofloor picker picks pieces
piloted pilots pilots_end preferred price_of priced prod proof_id proofrun protect_of protectable qcact qcheck
qcsort r2_rule random re read_json realcheck ref_first require_authors reset_set rest_of review review_rest
review_text revise role runnames said same_note sample_text scene scout second second_family second_wave seen_less
session set_report set_task set_view shared_files shot_files shot_modules shutil shutter_number silent simlane
sound_ok soundlane spare stage stage_build stage_farm stage_film stage_finish stage_fix stage_lead stage_look
stage_ref stage_shots stage_solo standings stills_sharp strip_text submit subprocess surfaceview sync sys take tally
tell_silent time timejudge timeline tournament use_cams variant variants view_file views_text votes_for wait wave
ways_on write_json write_notes
'''.split(), 'drivers/film.py': '''
C CFG ENDED FF HERE HOLD JUDGE KIT MUSIC N PART POOL Path REF REV ROLES RUN SCALE SHARED ScenesBlocked TERM TEXT
_Context _context animatic beat_len beatlib c2vtree check_cut check_edl check_film_sound check_sound check_sources
clips_of code_task compiles cut default_edl deliver editsafe evidence fill film_timeline frame_of gate good_frame
has_music has_ref hold in_work json judge judge_cuts judged lanerun late_music lay lib log lookfarm main make_cut
master math music_end music_frames new_session np os pinned problem qcact quality re read_json read_wav required
revfilm scaled scene_frames scene_list shutil slate sound_offsets source_order stage stage_cut stage_edit
stage_music stage_ref stage_scenes stage_show submit subprocess sys time timelib used_runs variants wait wave
wave_now ways_on write_json
'''.split()}
# tests/more/second_farm.py on that tree, as this file printed it there: the starts of a scene scheduler, the opens
# of a config.json by them, and by all other processes of the test
FARM = dict(schedulers=9, config=663, others=85)


# ---- the rules
def targets(node):
    if isinstance(node, ast.Name):
        yield node.id
    elif isinstance(node, (ast.Tuple, ast.List)):
        for e in node.elts:
            yield from targets(e)
    elif isinstance(node, ast.Starred):
        yield from targets(node.value)


def top(body):
    """The statements at the top of a file, with those inside an if, a try, a with, a match or a loop there (not
    those inside a def or a class)."""
    for st in body:
        yield st
        if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        for field in ('body', 'orelse', 'finalbody'):
            yield from top(getattr(st, field, None) or [])
        for part in (getattr(st, 'handlers', None) or []) + (getattr(st, 'cases', None) or []):
            yield from top(part.body)


def binds(tree):
    """(name, how) for every binding at the top of a file: def, decorated def, class, import or assign."""
    out = []
    for st in top(tree.body):
        if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out.append((st.name, 'decorated def' if st.decorator_list else 'def'))
        elif isinstance(st, ast.ClassDef):
            out.append((st.name, 'class'))
        elif isinstance(st, (ast.Import, ast.ImportFrom)):
            out += [((a.asname or a.name).split('.')[0], 'import') for a in st.names]
        elif isinstance(st, ast.Assign):
            out += [(n, 'assign') for t in st.targets for n in targets(t)]
        elif isinstance(st, (ast.AugAssign, ast.AnnAssign, ast.For, ast.AsyncFor)):
            out += [(n, 'assign') for n in targets(st.target)]
        elif isinstance(st, (ast.With, ast.AsyncWith)):
            out += [(n, 'assign') for i in st.items if i.optional_vars is not None for n in targets(i.optional_vars)]
    return out


def main_rule(tree):
    """What is wrong with the `main` of a program: [] when a plain def binds it, once, and nothing else does."""
    how = [h for n, h in binds(tree) if n == 'main']
    wrong = [] if how == ['def'] else ['`main` is bound at the top by: %s' % ', '.join(how)]
    if any('main' in n.names for n in ast.walk(tree) if isinstance(n, ast.Global)):
        wrong.append('a function declares `main` global')
    return wrong


def twice(tree):
    """The names a def or a class binds at the top of a file that are bound more than once there."""
    b = binds(tree)
    return sorted(n for n in {n for n, h in b if h != 'import' and h != 'assign'} if sum(1 for m, _ in b if m == n) > 1)


def direct(tree):
    """The names the statements at the very top of a file bind when the file is run (not those inside an if, a
    try or a loop, which may not run)."""
    names, gone = set(), set()
    for st in tree.body:
        if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(st.name)
        elif isinstance(st, (ast.Import, ast.ImportFrom)):
            names |= {(a.asname or a.name).split('.')[0] for a in st.names if a.name != '*'}
        elif isinstance(st, ast.Assign):
            names |= {n for t in st.targets for n in targets(t)}
        elif isinstance(st, ast.AugAssign) or (isinstance(st, ast.AnnAssign) and st.value is not None):
            names |= set(targets(st.target))
        elif isinstance(st, ast.Delete):
            gone |= {n for t in st.targets for n in targets(t)}
    return sorted(names - gone)
# ---- end of the rules


# ---------------------------------------------------------------- 1. no name of a program is bound again
plain = 'def main():\n    return 0\n'
assert main_rule(ast.parse(plain)) == [] and twice(ast.parse(plain)) == []
plant = ast.parse(plain + '\n\nmain = lib.started(main)\n')                 # what data_regress.py found: the name bound again to a function of another file
assert main_rule(plant) == ['`main` is bound at the top by: def, assign'] and twice(plant) == ['main']
for bad in ('@wrap\n' + plain, plain + '\n\ndef f():\n    global main\n    main = f\n', plain + 'if x:\n    from y import main\n', plain + 'try:\n    main = 1\nexcept E:\n    pass\n',
            plain + 'for main in ():\n    pass\n', plain + plain, plain + 'with x as main:\n    pass\n'):
    assert main_rule(ast.parse(bad)), bad
assert twice(ast.parse('class A:\n    pass\n\n\ndef g():\n    pass\n\n\nA = g = 1\n')) == ['A', 'g'] and twice(ast.parse('x = 1\nx = 2\nimport x\n')) == []
programs = {str(p.relative_to(tree)): ast.parse(p.read_text()) for p in sorted(tree.rglob('*.py'))
            if '__pycache__' not in p.parts and p.relative_to(tree).parts[0] != 'tests'}
have = sorted(rel for rel, t in programs.items() if any(n == 'main' and h.endswith('def') for n, h in binds(t)))
assert len(PROGRAMS) == 62 and not [f for f in PROGRAMS if f not in have], 'a program of the tree before the modes has lost its `main`: %s' % [f for f in PROGRAMS if f not in have]
wrong = {rel: main_rule(programs[rel]) for rel in have if main_rule(programs[rel])}
assert not wrong, 'the `main` of a program is not the one function its file defines: %s' % wrong
HELD = sorted(TWICE + JOIN_TWICE)


def twice_row(change=None):
    """The row: no name that a def or a class binds at the top of a program is bound again there, but the held ones (change: {a program: another text of
    it}, for a plant)."""
    again = sorted('%s:%s' % (rel, n) for rel in PROGRAMS for n in twice(ast.parse(change[rel]) if rel in (change or {}) else programs[rel]))
    assert again == HELD, 'a name that a def or a class binds at the top of a program is bound again there: %s' % sorted(set(again) ^ set(HELD))


def refused(fn, what, word):
    """A plant: fn() holds a row against a changed program, and must fail there with the row's own sentence (word)."""
    try:
        fn()
    except AssertionError as exc:
        assert word in str(exc), 'the plant (%s) fails at another place: %s' % (what, str(exc)[:400])
        return 1
    raise AssertionError('the plant is not seen: %s' % what)


twice_row()
# the row still refuses a name that the tables do not hold: one more name of lib that sched.py defines again (the very form of `wait`), a class of another
# program bound again, and the join's own entry on a sched.py that does not bind `wait` twice (the entry is no leave for the name: it must be so)
SCHED = (tree / 'sched.py').read_text()
WAIT_DEF = 'def wait(names, tick=None, every=30, progress=None):\n'
assert SCHED.count(WAIT_DEF) == 1 and 'sched.py:submit' not in HELD
t_plants = refused(lambda: twice_row({'sched.py': SCHED + '\n\ndef submit(*a, **kw):\n    return None\n'}), 'sched.py defines `submit` again', "['sched.py:submit']")
t_plants += refused(lambda: twice_row({'drivers/film.py': (tree / 'drivers/film.py').read_text() + '\n\nclass Reel:\n    pass\n\n\nReel = None\n'}),
                    'drivers/film.py binds a class again', "['drivers/film.py:Reel']")
t_plants += refused(lambda: twice_row({'sched.py': SCHED.replace(WAIT_DEF, 'def wait_too(names, tick=None, every=30, progress=None):\n')}),
                    'a sched.py that binds `wait` once', "['sched.py:wait']")
assert t_plants == 3, t_plants
print('MAIN %d programs have a `main` at their top (%d on the tree before the modes): each is bound once, by a plain def, and nothing binds it again; no other def or '
      'class of the %d is bound a second time (but the %d of the tree before the modes, and on the joined tree %s, see WAIT). Plants seen at the row: %d (sched.py '
      'defining `submit` again, a class of drivers/film.py bound again, a sched.py that binds `wait` once)'
      % (len(have), len(PROGRAMS), len(PROGRAMS), len(TWICE), ', '.join(JOIN_TWICE), t_plants))

# ---------------------------------------------------------------- 2. `main` as tests/more/data_regress.py takes it
TAKE = r'''import json, runpy, sys
from pathlib import Path
sys.argv = sys.argv[1:]
sys.path.insert(0, str(Path(sys.argv[0]).parent))
ns = runpy.run_path(sys.argv[0])
g = ns['main']
print('MAIN ' + json.dumps(dict(name=g.__name__, qualname=g.__qualname__, module=g.__module__, file=g.__code__.co_filename, code=g.__code__.co_name,
                                closure=g.__closure__ is not None, wrapped=hasattr(g, '__wrapped__'), own=g.__globals__.get('main') is g and ns['main'] is g,
                                lib=getattr(g.__globals__.get('lib'), '__name__', None), runs_as=g.__globals__.get('__name__'),
                                keys=sorted(k for k in g.__globals__ if isinstance(k, str)))))
'''
pool = root / 'pool'
pool.mkdir()
for rel, name, cfg in (('sched.py', 'child', dict(shared=[])), ('drivers/film.py', 'film', dict(scene_runs=['child'], film_text='A'))):
    driver = c2vtree.find(Path(rel).name, tree)
    p = subprocess.run([py, str(c2vtree.find('mkrun.py', tree)), str(pool), name, '--hold', '--no-auth', '--hi', '1', '--med', '0', '--script', Path(rel).name,
                        '--config', json.dumps(cfg)], capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stderr[-3000:]
    p = subprocess.run([py, '-c', TAKE, str(driver), str(pool / name)], capture_output=True, text=True, timeout=120)
    line = [x for x in p.stdout.split('\n') if x.startswith('MAIN ')]
    assert p.returncode == 0 and len(line) == 1, (p.returncode, p.stdout[-1500:], p.stderr[-3000:])
    got = json.loads(line[0][5:])
    keys = set(got.pop('keys'))
    assert got == dict(name='main', qualname='main', module='<run_path>', file=str(driver), code='main', closure=False, wrapped=False, own=True, lib='lib', runs_as='<run_path>'), \
        '%s: `main` is not the function the tree before the modes hands out: %s' % (rel, got)
    lost = sorted(set(NAMES[rel]) - keys)
    assert not lost, '%s: names of the tree before the modes that `main` no longer runs in: %s' % (rel, lost)
    added = sorted(set(direct(programs[rel])) - set(NAMES[rel]))
    assert set(added) <= keys, (rel, sorted(set(added) - keys))
    print('MAIN %-16s taken as tests/more/data_regress.py takes it: its name, module, file and names are the program\'s own; the %d names of the tree before the modes are '
          'all there; the top of the program binds on this tree and not on that one: %s' % (rel, len(NAMES[rel]), ', '.join(added) or 'nothing'))

# the row WAIT (the join's entry of JOIN_TWICE): the scheduler's `wait` in a run whose config does not name `advice`, by a run. The program is loaded as above,
# with the made run `child` (its config is the one of the row above; the scheduler reads it at its top, as every scheduler does). Then, in that process:
#   the config the scheduler holds has no key `advice`, and its ADVICE says off;
#   `_wait` is lib.wait itself (the same object);
#   the scheduler's `wait` takes what lib.wait takes (the same parameters, kinds and defaults);
#   each of 14 calls (the names alone; every choice of tick, every and progress by keyword; by position; all by keyword; the defaults written out) reaches
#   `_wait` once, with the arguments lib.wait would have bound from the same call (each the same object), and what `_wait` returns is returned.
# Seen there, `_wait` is a recorder for the 14 calls, put back after. A changed `wait` is refused at its own sentence (the plants below).
WAIT = r'''import inspect, json, runpy, sys
from pathlib import Path
plant = sys.argv[3] if len(sys.argv) > 3 else None
sys.argv = sys.argv[1:3]
sys.path.insert(0, str(Path(sys.argv[0]).parent))
ns = runpy.run_path(sys.argv[0])
G = ns['main'].__globals__
real = G['lib'].wait
if plant:
    exec(plant, G)                                  # a plant: the top of the program binds something else
wait, sig = G['wait'], inspect.signature(real)
out = dict(advice='advice' in G['CFG'], on=G['ADVICE'].on(), kept=G['_wait'] is real, takes=str(inspect.signature(wait)), lib_takes=str(sig), calls=[])
seen, BACK = [], object()


def recorder(*a, **kw):
    seen.append((a, kw))
    return BACK


def bound(a, kw):
    b = sig.bind(*a, **kw)
    b.apply_defaults()
    return dict(b.arguments)


NAMES, TICK, PROGRESS = ['a', 'b'], (lambda: None), (lambda done: None)
shapes = []
for given in range(8):
    kw = {}
    if given & 1:
        kw['tick'] = TICK
    if given & 2:
        kw['every'] = 5
    if given & 4:
        kw['progress'] = PROGRESS
    shapes.append(((NAMES, ), kw))
shapes += [((NAMES, TICK), {}), ((NAMES, TICK, 7), {}), ((NAMES, TICK, 7, PROGRESS), {}), ((), dict(names=NAMES)),
           ((), dict(names=NAMES, tick=TICK, every=1, progress=PROGRESS)), ((NAMES, None, 30, None), {})]
kept = G['_wait']
G['_wait'] = recorder
try:
    for a, kw in shapes:
        del seen[:]
        back = wait(*a, **kw)
        want = bound(a, kw)
        have = bound(*seen[0]) if len(seen) == 1 else {}
        same = sorted(want) == sorted(have) and all(want[k] is have[k] or (type(want[k]) is int and type(have[k]) is int and want[k] == have[k]) for k in want)
        out['calls'].append(dict(call='%d by position, by keyword: %s' % (len(a), ', '.join(sorted(kw)) or 'nothing'), reached=len(seen), same=same, back=back is BACK,
                                 differs=sorted(k for k in want if k not in have or not (want[k] is have[k] or want[k] == have[k]))))
finally:
    G['_wait'] = kept
print('WAIT ' + json.dumps(out))
'''
SCHED_PY = c2vtree.find('sched.py', tree)
assert 'advice' not in json.loads((pool / 'child' / 'config.json').read_text())


def wait_row(plant=None):
    """The row WAIT: the scheduler's `wait`, in a run whose config does not name `advice`, is answered as lib.wait with the same arguments (plant: a line that
    the process runs in the program's names after the program is loaded)."""
    p = subprocess.run([py, '-c', WAIT, str(SCHED_PY), str(pool / 'child')] + ([plant] if plant else []), capture_output=True, text=True, timeout=120)
    line = [x for x in p.stdout.split('\n') if x.startswith('WAIT ')]
    assert p.returncode == 0 and len(line) == 1, (p.returncode, p.stdout[-1500:], p.stderr[-3000:])
    got = json.loads(line[0][5:])
    assert got['advice'] is False and got['on'] is False, 'sched.py, a run whose config does not name `advice`: the scheduler holds the key: %s; its ADVICE says on: %s' % (got['advice'], got['on'])
    assert got['kept'] is True, 'sched.py: `_wait` is not lib.wait'
    assert got['takes'] == got['lib_takes'], 'sched.py: `wait` does not take what lib.wait takes: %s, lib.wait: %s' % (got['takes'], got['lib_takes'])
    bad = [c for c in got['calls'] if not (c['reached'] == 1 and c['same'] is True and c['back'] is True)]
    assert len(got['calls']) == 14 and not bad, 'sched.py, `advice` absent: a call of `wait` is not answered as lib.wait with the same arguments: %s' % bad
    return got


waited = wait_row()
W_DEF = 'def wait(names, tick=None, every=30, progress=None):\n    '
w_plants = refused(lambda: wait_row(W_DEF + 'return _wait(names, tick=tick, progress=progress)\n'), 'a `wait` that drops `every`', "'differs': ['every']")
w_plants += refused(lambda: wait_row(W_DEF + 'return _wait(names, tick=(lambda: tick and tick()), every=every, progress=progress)\n'), 'a `wait` that wraps the tick', "'differs': ['tick']")
w_plants += refused(lambda: wait_row(W_DEF + 'return _wait(names, tick=tick, every=min(every, 15), progress=progress)\n'), 'a `wait` that shortens the pause', "'differs': ['every']")
w_plants += refused(lambda: wait_row('def wait(names, tick=None, every=15, progress=None):\n    return _wait(names, tick=tick, every=every, progress=progress)\n'),
                    'a `wait` with another default', 'does not take what lib.wait takes')
w_plants += refused(lambda: wait_row(W_DEF + '_wait(names, tick=tick, every=every, progress=progress)\n    return _wait(names, tick=tick, every=every, progress=progress)\n'),
                    'a `wait` that waits twice', "'reached': 2")
w_plants += refused(lambda: wait_row(W_DEF + '_wait(names, tick=tick, every=every, progress=progress)\n    return {}\n'), 'a `wait` that returns something of its own', "'back': False")
w_plants += refused(lambda: wait_row('_wait = lambda names, tick=None, every=30, progress=None: lib.wait(names, tick=tick, every=every, progress=progress)\n'),
                    'a `_wait` that is not lib.wait', '`_wait` is not lib.wait')
w_plants += refused(lambda: wait_row("CFG['advice'] = True\n"), 'a scheduler that holds `advice`', 'the scheduler holds the key: True; its ADVICE says on: True')
assert w_plants == 8, w_plants
print('WAIT sched.py in a made run whose config does not name `advice` (the run of the row above): `_wait` is lib.wait itself; `wait` takes %s, as lib.wait; %d calls of '
      'it (the names alone, every choice of tick, every and progress by keyword, by position, all by keyword, the defaults written out) each reach lib.wait\'s place '
      'once with the arguments lib.wait binds from the same call, the same objects, and return what it returns. Plants seen: %d (a `wait` that drops `every`, wraps '
      'the tick, shortens the pause, has another default, waits twice, returns something of its own; a `_wait` that is not lib.wait; a scheduler that holds `advice`)'
      % (waited['takes'], len(waited['calls']), w_plants))

# ---------------------------------------------------------------- 3. a whole test of the tree before the modes, counted
# the counter: loaded by every process the test starts (Python imports sitecustomize from PYTHONPATH). It writes down
# each call that names a stamp.json or a config.json, with what of common/lib.py is on the stack, and the first
# call of lib.cfg() that is not the start's own.
COUNT = r'''
import os, sys
OUT = os.environ.get('PORT_PM1_COUNT')
if OUT:
    import builtins, io, time
    _open, _write, STD = os.open, os.write, os.path.dirname(os.__file__)
    state = dict(fd=None, pid=None, asked=False, hooked=False)

    def say(line):
        if state['pid'] != os.getpid():
            state['fd'] = _open(os.path.join(OUT, '%d.txt' % os.getpid()), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
            state['pid'] = os.getpid()
            argv = [a.replace('\n', ' ').replace('\t', ' ')[:300] for a in (getattr(sys, 'orig_argv', None) or sys.argv)]
            _write(state['fd'], ('A\t%.6f\t%s\n' % (time.time(), '\t'.join(argv))).encode())
        _write(state['fd'], (line + '\n').encode())

    def note(key, path, base):
        f, cfg, start, who = sys._getframe(2), 0, 0, []
        while f is not None:
            b, n = os.path.basename(f.f_code.co_filename), f.f_code.co_name
            cfg |= b == 'lib.py' and n == 'cfg'
            start |= b == 'lib.py' and n in ('stamp_checks', 'start_mode')
            if len(who) < 3 and not f.f_code.co_filename.startswith(STD):
                who.append('%s:%s' % (b, n))
            f = f.f_back
        say('\t'.join(('S' if base == 'stamp.json' else 'C', key, path, str(int(cfg)), str(int(start)), '<'.join(who) or '-')))

    def hook():
        lib = sys.modules.get('lib')
        if state['hooked'] or lib is None or not hasattr(lib, 'cfg') or getattr(getattr(lib, '__spec__', None), '_initializing', False):
            return
        state['hooked'] = True
        real = lib.cfg

        def cfg(key, default=None):
            if not state['asked']:
                f, own = sys._getframe(1), True
                for _ in range(8):
                    if f is None:
                        break
                    if os.path.basename(f.f_code.co_filename) == 'lib.py' and f.f_code.co_name in ('stamp_checks', 'start_mode', 'say_mode'):
                        own = False
                    f = f.f_back
                if own:
                    state['asked'] = True
                    g = sys._getframe(1)
                    say('Q\t%s:%s' % (os.path.basename(g.f_code.co_filename), g.f_code.co_name))
            return real(key, default)
        lib.cfg = cfg

    def watch(mod, name, key):
        real = getattr(mod, name)

        def call(*a, **kw):
            for x in a[:2]:
                if isinstance(x, (str, bytes, os.PathLike)):
                    try:
                        path = os.fsdecode(x)
                    except Exception:
                        continue
                    base = os.path.basename(path)
                    if base in ('stamp.json', 'config.json'):
                        note(key, path, base)
            hook()
            return real(*a, **kw)
        setattr(mod, name, call)
        return call
    for n in ('stat', 'lstat', 'access', 'open', 'listdir', 'scandir', 'rename', 'replace', 'unlink', 'remove', 'readlink'):
        watch(os, n, 'os.' + n)
    builtins.open = watch(io, 'open', 'open')
'''
count = root / 'count'
(count / 'out').mkdir(parents=True)
(count / 'sitecustomize.py').write_text(COUNT)
env = dict(os.environ, PORT_PM1_COUNT=str(count / 'out'), PYTHONPATH=os.pathsep.join([str(count)] + [x for x in [os.environ.get('PYTHONPATH')] if x]))
p = subprocess.run([py, str(tree / 'tests' / 'more' / 'second_farm.py'), str(tree)], env=env, capture_output=True, text=True, timeout=800)
assert p.returncode == 0, 'tests/more/second_farm.py does not pass with its processes counted:\n%s' % (p.stdout[-1500:] + p.stderr[-3000:])
procs = []
for f in (count / 'out').iterdir():
    rows = [x.split('\t') for x in f.read_text().split('\n') if x]
    argv = rows[0][2:]
    procs.append(dict(t=float(rows[0][1]), argv=argv, prog=next((Path(a).name for a in argv[1:] if a.endswith('.py')), '-c' if '-c' in argv else '?'),
                      stamps=[r for r in rows if r[0] == 'S'], configs=[r for r in rows if r[0] == 'C' and r[1] in ('open', 'os.open')],
                      asked=[r[1] for r in rows if r[0] == 'Q']))
procs.sort(key=lambda d: d['t'])
scheds = [d for d in procs if d['prog'] == '_scene.py']
others = [d for d in procs if d['prog'] != '_scene.py']
by_prog = lambda ds: ', '.join('%s %d' % (k, sum(1 for d in ds if d['prog'] == k)) for k in sorted({d['prog'] for d in ds}))      # noqa: E731
assert len(scheds) >= 5 and {'second.py', 'mkrun.py', 'second_farm.py'} <= {d['prog'] for d in others}, 'the counter is in every process of the test: %s' % by_prog(procs)

# stamp.json
both = False
try:
    both = siteconf.stamp({}) == {}
except (SystemExit, AttributeError):
    pass
calls = {}
for d in procs:
    d['folders'] = {}
    for _, key, path, *_ in d['stamps']:
        d['folders'].setdefault(os.path.dirname(path), []).append(key)
    for keys in d['folders'].values():
        calls[d['prog']] = calls.get(d['prog'], 0) + len(keys)
if not NEW:
    assert not calls, 'the tree before the modes names no stamp.json: %s' % calls
    print('STAMP second_farm: no call of its %d processes names a stamp.json (%s)' % (len(procs), by_prog(procs)))
elif both:
    for d in procs:
        for folder, keys in d['folders'].items():
            assert keys == ['os.lstat'] if d['prog'] == 'mkrun.py' else (len(keys) <= 2 and set(keys) <= {'os.stat', 'os.lstat'}), \
                'more than one look at the stamp.json of a run folder in one process, or more than two calls for a file that is not there: %s %s %s' % (d['argv'][1:], folder, keys)
        want = dict.fromkeys(['_scene.py', 'mkrun.py'], [0, 1]).get(d['prog'], [0, 2] if d['prog'] == 'second.py' else None)
        assert want is None or len(d['folders']) in want, 'a %s process asks about %d run folders: %s' % (d['prog'], len(d['folders']), sorted(d['folders']))
    said = '; '.join('%s: %d processes ask, %s' % (k, sum(1 for d in procs if d['prog'] == k and d['folders']),
                                                 ' + '.join('%d x %d folders x %d calls' % (n, a, b) for (a, b), n in sorted(
                                                     {(a, b): sum(1 for d in procs if d['prog'] == k and d['folders'] and (len(d['folders']), len(next(iter(d['folders'].values())))) == (a, b))
                                                      for a, b in {(len(d['folders']), len(next(iter(d['folders'].values())))) for d in procs if d['prog'] == k and d['folders']}}.items())))
                     for k in sorted(calls))
    print('STAMP second_farm: %d calls name a stamp.json, none on the tree before the modes. %s. Never more than one look at a run folder in a process, never more than two '
          'calls for a file that is not there' % (sum(calls.values()), said))
else:
    print('STAMP second_farm: this site makes no run of both tools; the bound of a run without a stamp is not this site\'s to show')

# config.json
total, rest, never = sum(len(d['configs']) for d in scheds), sum(len(d['configs']) for d in others), []
for i, d in enumerate(scheds, 1):
    by_cfg = [r for r in d['configs'] if r[3] == '1']
    assert len(by_cfg) <= 1, 'lib.cfg() reads the config of a run more than once in one scheduler: %s' % by_cfg
    assert not [r for r in d['configs'] if r[4] == '1'], 'the start of the mode opens a config.json by itself: %s' % [r for r in d['configs'] if r[4] == '1']
    assert bool(by_cfg) == bool(d['asked']), 'lib.cfg() reads the config at the first question that is asked of it, and only then: %s %s' % (by_cfg, d['asked'])
    if not by_cfg:
        never.append('start %d (%s%s)' % (i, Path(d['argv'][3]).name, ' --resume' if '--resume' in d['argv'] else ''))
got = dict(schedulers=len(scheds), config=total, others=rest)
print('CONFIG second_farm: %d starts of a scene scheduler open a config.json %d times; lib.cfg() reads the run\'s config once, at the first question, and never at the start; '
      '%d of them end before any question: %s. All other processes (%s): %d opens' % (len(scheds), total, len(never), ', '.join(never) or 'none', by_prog(others), rest))
assert got == FARM, 'tests/more/second_farm.py opens a config.json otherwise than on the tree before the modes: %s, there %s' % (got, FARM)
print('port_pm1_same ok')
