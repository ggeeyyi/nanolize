# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The ONE seam line of the join: lib.init hands the stamp of the start to the backend's holder.

    hold.begin(C.RUN, started_stamp())

It stands in lib.init, as the statement right after start_mode(). lib holds the stamp it read at the start
(started_stamp: it asks nobody); node/hold.py holds what local_run() answered at its first question (STARTED).
With the line the two holders are filled from ONE answer: a scheduler's start looks at the stamp once, and no
rule of the backend asks the keeper again in that process.

This test is for a tree that holds both halves (a join): lib.started_stamp of the part of the seats and hold.begin of
the machine's part. On a head that holds one half only it cannot pass, and it says which half is missing.

HOW THE RUNS ARE MADE. A run of one local machine (rows B, E, F) and a run of one model tool (row C) are made the
way such a run is made: by the tree's own pool/mkrun.py (--no-auth: no login, no session), in a pool of this
test, and the folder is as that command left it: its stamp, its config with whatever the command writes into it
beside what it was given, its pin, its homes. Nothing in it is written by hand. For a local run the process of
the case has a site file of one local machine in force (_port_PR2.local_site) BEFORE the first program of the
tree reads the site, and pool/mkrun.py runs on that same site; the run is made BEFORE this test sets its
counters. Two things are not an operator's road, both said here: --no-auth, and the facts of the machine: no
test can measure a real card, so the pool holds the facts a test states (_port_PR2.facts, POOL/machine.json)
before the run is made, and the command copies them into the run as it does for a measured pool. What the command
wrote is HELD, not only printed: the stamp it wrote (a local run: `local`, `both`; a run of one tool: `slurm` and
the tool), the facts in the run, and the key `backend` in the config (there for a local run on a tree whose start
holds the config against the stamp; never there for a run of the cluster): a command that wrote no stamp fails the
case, this test lays none in its place. A stamp that
changes AFTER the start (rows B, C, E, F) is changed by hand, on purpose: that is the fault the row is about.
The runs of row D (a stamp.json that is no stamp) and the two older runs of row C (no stamp; a stamp that says
`slurm` and `both`, which no command writes) are bare folders of tests/core/fixture.py, as before.

EVERY ROW RUNS. A row that fails says so in one line with its place in this file, and the rows after it still
run; the test fails at its end and names the rows. So a change of the seam line is shown by every row that sees
it, the text (row A) and the runs (rows B to G) apart.

A. By the text of common/lib.py: hold.begin is called once in the whole file, in init(), as the statement right
   after the one that calls start_mode(), with C.RUN and started_stamp() and nothing else.
B. A local run, in a process of its own. After lib.init: the file RUN/stamp.json was read ONCE (counted twice
   over: the calls of the function by which the keeper looks at the file, and the opens of the file itself as
   Python's audit events name them); node/hold.py has asked the keeper not once; hold.STARTED holds the run as
   local before any rule asked; lib.started_stamp() says `local`. Then the rules ask (hold.local_run, three
   times): the keeper is still not asked by hold and the file is not read again. Then the stamp is taken away,
   with no word to the keeper and no word to a holder: both holders give the answer of the start.
C. A run without a stamp, and a run stamped `slurm`, `both` (every run of today), each in a process of its own:
   after lib.init hold.STARTED holds the run as not local, node/hold.py has asked the keeper not once, and the
   file was read once at most. Then a stamp `local` is put there by rename, with no word to anybody: both
   holders give the answer of the start (a run that began on a cluster does not turn local in a living process).
   The same for a run of the cluster with ONE model tool (`codex`; `claude`), made by pool/mkrun.py on the site
   of the tests: its stamp says `slurm` and that tool, and the holder holds it as NOT local (a run of one tool
   is not a run of one local machine: it keeps the cluster's clocks).
D. A run whose stamp.json is no stamp (`junk`: bytes that are no JSON; an empty file; a field too many; a value
   that is no backend), each in a process of its own, through the scheduler's main(): the start ends with 78 and
   ONE line "stamp mismatch for RUN: ..." (lib.init's: start_mode), no traceback. The seam line is not reached:
   nothing is held in hold.STARTED, no rule of the backend was asked, node/hold.py did not ask the keeper,
   RUN/frame_seconds.json is not there and nothing was started.
E. A local run whose stamp changes AFTER the start (it goes; a stamp of the other backend is put there by
   rename), through the scheduler's main(), with no word to the keeper or to a holder. The change is made at the
   first step of the scheduler's work (SIM.startup, replaced here), which then asks for a session as a stage
   would (lib.new_session). Up to that moment the start was a local one: the holder says local, the keeper was
   not asked by node/hold.py, RUN/frame_seconds.json says the seconds in force. After the change the clocks of
   the living scheduler are still those of `local` (hold.local_run, lib.frame_stretch), and the session is NOT
   made: the door of lib refuses it (StampChanged), main() ends with the exit code 2 and RUN/blocked.json holds
   the sentence "stamp changed for RUN: this process started the run as backend "local" ...". No session folder,
   no task in the queue. Never a scheduler that goes on under another backend in silence.
F. A local run given to lib.init THROUGH A LINK (a name that is not the folder's real one). lib binds the real
   folder (C.RUN = Path(run).resolve()), and the rules of the backend ask with that name: the holder holds the
   run under the name lib bound, the rules get the answer of the start and node/hold.py asks the keeper not
   once. (A line that named the run as init() was given it would hold it under the link's name.)
G. What happens AT the line, by a run (the six processes of rows B, C and F; each is started once, and a row that
   failed before it came to a case does not keep this row from it): hold.begin is entered ONCE in a start; it is entered after start_mode() has returned; between that return and its entry the keeper is asked
   not once (the line asks nobody: no statement stands between the two, and what it hands over is what lib
   holds); it is handed the folder lib bound and the stamp lib.started_stamp() says. And in a process of its
   own, a holder that fails: hold.begin is replaced by one that raises, and lib.init ends with that error (the
   line stands bare: an error of the holder is not passed over, the start does not go on without it).

WHAT ROW A ALONE HOLDS, by the text and by no run: that the line is the statement `hold.begin(C.RUN,
started_stamp())` word for word. Each property of it that a run can show has a row of its own (G: once, after
start_mode(), nobody asked between, the bound folder and lib's own stamp, not passed over; F: the bound folder
under a link). A line of other words that does the same in every run of today would pass rows B to G and fail
row A."""
import ast
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import traceback
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
here = Path(__file__).resolve().parent
LOCAL = dict(backend='local', models='both')
OTHER = dict(backend='slurm', models='both')
CASES = dict(local=LOCAL, none=None, slurm=OTHER)
TOOLS = ('codex', 'claude')                 # a run of the cluster with ONE model tool, made by pool/mkrun.py on the site of the tests
CFG = dict(res=[256, 144], frames=9, fable=False, view_s=1)      # what the bare run of tests/core/fixture.py has in its config.json: what pool/mkrun.py is given
RAISES = 'port_PR2_seam: the holder refuses'
BAD = dict(junk=b'\x00\xff this is no JSON', empty=b'', more=json.dumps(dict(LOCAL, more=1)).encode(),
           value=json.dumps(dict(backend='cloud', models='both')).encode())
CHANGED = ('gone', 'other')
LOCALS = ('local', 'link', 'raises') + CHANGED      # the runs of one local machine: made by pool/mkrun.py on a site of one local machine
MARK = 'port_PR2_seam child: '


def by_mkrun(F, cfg, facts=None):
    """A run made by the tree's own pool/mkrun.py (--no-auth) in the pool ROOT/pool, on the site this process has
    in force. facts: the facts of the machine as a test states them, laid into the pool before the run is made (a
    pool that was measured has them there; the command copies them into the run). Gives the run folder, its
    stamp as the command wrote it (None: no stamp.json), the keys the command put into config.json beside what it
    was given, and whether the run has a machine.json. The folder is read here with plain opens, before any
    counter of this test is set; the keeper of the stamp is not asked."""
    import c2vtree
    pool = F.root / 'pool'
    pool.mkdir()
    if facts is not None:
        import machine
        machine.write(pool, facts)
    env = {k: v for k, v in os.environ.items() if not k.startswith('PILOT_')}      # (nothing of a node agent's variables: the command as an operator's shell starts it)
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    p = subprocess.run([sys.executable, str(c2vtree.find('mkrun.py', tree)), str(pool), 'seam', '--no-auth', '--hi', '1', '--med', '1', '--config', json.dumps(cfg)],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env, timeout=300)
    run = pool / 'seam'
    assert p.returncode == 0 and os.path.exists(run / 'sched.json'), 'pool/mkrun.py made no run (rc %s):\n%s' % (p.returncode, p.stdout[-3000:])
    stamp = None
    if os.path.lexists(run / 'stamp.json'):
        with open(run / 'stamp.json') as f:
            stamp = json.load(f)
    with open(run / 'config.json') as f:
        kept = json.load(f)
    assert all(k in kept and kept[k] == v for k, v in cfg.items()), 'config.json of the run pool/mkrun.py made does not hold what it was given: %s' % kept
    return run, stamp, {k: kept[k] for k in sorted(set(kept) - set(cfg))}, os.path.exists(run / 'machine.json')


def child(case):
    """One process, one run, one start (lib.init leaves its own thread behind: this process ends by os._exit and
    the one that started it takes the folder away)."""
    sys.path.insert(0, str(here))
    sys.path.insert(0, str(tree / 'tests' / 'core'))
    site = None
    if case in LOCALS:
        import _port_PR2 as P
        site = P.local_site(tree)                   # a site file of one local machine is in force from here on: before the fixture, the first reader of the site, is imported
    import fixture as F
    import hold
    import siteconf
    lib, run = F.lib, F.run
    out = dict(case=case, root=str(F.root), site=str(site.parent) if site else None, halves=dict(lib=hasattr(lib, 'started_stamp'), hold=hasattr(hold, 'begin')))
    if not all(out['halves'].values()):
        return out
    given = None
    if case in BAD:
        (run / 'stamp.json').write_bytes(BAD[case])
    elif case in LOCALS:
        run, stamp, adds, facts = by_mkrun(F, CFG, P.facts(1, factor=2.0))
        assert stamp == LOCAL and facts, 'pool/mkrun.py on a site of one local machine, in a pool that has the facts of its machine, makes a run stamped ' \
            'local and both that holds those facts: stamp %s, machine.json %s' % (stamp, facts)
        door = hasattr(siteconf, 'backend_held')    # (a tree whose start holds the config of a run against its stamp: there the command names the backend in the config too)
        assert adds.get('backend') == ('local' if door else None), 'pool/mkrun.py on a site of one local machine %s: beside what it was given the ' \
            'config.json of the run holds %s' % ('names the backend `local` in the config of the run too (this tree holds the config against the stamp at a start)'
                                                 if door else 'puts no key `backend` into the config of the run (this tree has no start that holds it against the stamp)', adds)
        out.update(made=dict(stamp=stamp, adds=adds, site=siteconf.site().backend))
        if case == 'link':
            given = F.root / 'link'
            given.symlink_to(run)
    elif case in TOOLS:
        run, stamp, adds, facts = by_mkrun(F, dict(CFG, models=case))
        assert stamp == dict(backend='slurm', models=case) and not facts, 'pool/mkrun.py on the site of the tests makes a run of the one tool %s stamped slurm ' \
            'and that tool: stamp %s, machine.json %s' % (case, stamp, facts)
        assert 'backend' not in adds, 'pool/mkrun.py on the site of the tests puts no key `backend` into the config of a run of the cluster: %s' % adds
        out.update(made=dict(stamp=stamp, adds=adds, site=siteconf.site().backend))
    elif CASES[case] is not None:
        F.write(run / 'stamp.json', CASES[case])
    asked, reads, opens, rules = [], [], [], []
    reader = '_made_read' if hasattr(siteconf, '_made_read') else '_made_now'      # the function by which the keeper looks at the file (the later keeper's; the earlier one's)
    real_made, real_read = siteconf.made, getattr(siteconf, reader)

    def made(folder, *a, **k):
        asked.append(sys._getframe(1).f_globals.get('__name__'))          # which module asks the keeper
        return real_made(folder, *a, **k)

    def read(p):
        reads.append(str(p))
        return real_read(p)

    siteconf.made = made
    setattr(siteconf, reader, read)
    stamp_file = os.path.join(os.path.realpath(str(run)), 'stamp.json')
    sys.addaudithook(lambda event, args: opens.append(1) if event == 'open' and args and str(args[0]).endswith('stamp.json')
                     and os.path.realpath(str(args[0])) == stamp_file else None)
    out.update(reader=reader)
    real_rule = hold.local_run
    hold.local_run = lambda r: (rules.append(str(r)), real_rule(r))[1]
    hold.STARTED.clear()
    if case in BAD or case in CHANGED:
        return scheduler(case, F, hold, out, asked, rules, run)
    line = []                                       # what happens at the seam line, in the order it happens (row G)
    real_mode, real_begin = lib.start_mode, hold.begin

    def start_mode(*a, **k):
        got = real_mode(*a, **k)
        line.append(['start_mode returned', len(asked)])
        return got

    def begin(folder, stamp, *a, **k):
        line.append(['hold.begin entered', len(asked), str(folder), stamp == lib.started_stamp()])
        if case == 'raises':
            raise RuntimeError(RAISES)
        return real_begin(folder, stamp, *a, **k)

    lib.start_mode, hold.begin = start_mode, begin
    out.update(before=lib.started_stamp())
    if case == 'raises':
        try:
            lib.init(run)
            out.update(raised=None)
        except RuntimeError as exc:
            out.update(raised=str(exc))
        out.update(line=line, held=dict(hold.STARTED), bound=str(lib.C.RUN))
        return out
    lib.init(given or run)
    name = os.path.normpath(str(lib.C.RUN))
    out.update(name=name, given=str(given or run), given_real=os.path.realpath(str(given or run)), given_is_link=os.path.islink(str(given or run)),
               bound=str(lib.C.RUN), line=line,
               held=dict(hold.STARTED), by_hold=asked.count('hold'), by_all=len(asked), reads=len(reads), opens=len(opens), started=lib.started_stamp())
    out.update(answers=[hold.local_run(lib.C.RUN) for _ in range(3)], by_hold_after=asked.count('hold'), reads_after=len(reads), opens_after=len(opens))
    stamp = lib.C.RUN / 'stamp.json'
    if case in LOCALS:
        stamp.unlink()
    else:
        F.write(lib.C.RUN / 'stamp.json.new', LOCAL)
        os.replace(lib.C.RUN / 'stamp.json.new', stamp)
    out.update(file_now=stamp.exists(), started_later=lib.started_stamp(), rule_later=hold.local_run(lib.C.RUN),
               lib_later=hold._local(lib.started_stamp()))
    return out


def scheduler(case, F, hold, out, asked, rules, run):
    """The start of a scene's scheduler by its own main() (cases D and E), on the run folder `run`."""
    lib = F.lib
    s = F.module('sched', run)
    out.update(asked_at_load=len(rules))

    def step():                                     # the first step of the scheduler's work (in the place of SIM.startup)
        stamp = lib.C.RUN / 'stamp.json'
        out.update(at_step=dict(held=dict(hold.STARTED), name=os.path.normpath(str(lib.C.RUN)), by_hold=asked.count('hold'),
                                seconds=lib.read_json(lib.C.RUN / 'frame_seconds.json'), stretch=lib.frame_stretch(), started=lib.started_stamp()))
        if case == 'gone':
            stamp.unlink()
        else:
            F.write(lib.C.RUN / 'stamp.json.new', OTHER)
            os.replace(lib.C.RUN / 'stamp.json.new', stamp)
        out.update(after=dict(rule=hold.local_run(lib.C.RUN), stretch=lib.frame_stretch(), started=lib.started_stamp(), by_hold=asked.count('hold')))
        lib.new_session('probe', 'a prompt', 'code', pool=None)      # the first thing that would start: the door
        out.update(passed_the_door=True)

    if case in CHANGED:
        s.SIM.startup = step
    err, std = io.StringIO(), io.StringIO()
    with contextlib.redirect_stderr(err), contextlib.redirect_stdout(std):
        try:
            rc = s.main()
        except BaseException as exc:
            rc = '%s: %s' % (type(exc).__name__, exc)
    run = lib.C.RUN if lib.C.RUN is not None else run
    out.update(rc=rc, err=err.getvalue(), std=std.getvalue()[-3000:], run=str(run), held=dict(hold.STARTED), rules=len(rules), by_hold=asked.count('hold'),
               left={d: sorted(os.listdir(run / d)) if (run / d).is_dir() else [] for d in ('tasks', 'q/todo', 'q/run', 's')},
               seconds=(run / 'frame_seconds.json').exists(), marker=lib.read_json(run / 'blocked.json') if (run / 'blocked.json').exists() else None)
    return out


if len(sys.argv) > 2 and sys.argv[2] == 'child':
    got = child(sys.argv[3])
    sys.stdout.flush()
    os.write(1, (MARK + json.dumps(got) + '\n').encode())
    os._exit(0)


def start(case):
    p = subprocess.run([sys.executable, '-B', str(Path(__file__).resolve()), str(tree), 'child', case], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       text=True, timeout=600)
    rows = [line[len(MARK):] for line in p.stdout.split('\n') if line.startswith(MARK)]
    assert p.returncode == 0 and len(rows) == 1, (case, p.returncode, p.stdout[-1500:], p.stderr[-3000:])
    got = json.loads(rows[0])
    shutil.rmtree(got['root'], ignore_errors=True)
    if got.get('site'):
        shutil.rmtree(got['site'], ignore_errors=True)
    assert all(got['halves'].values()), 'this tree does not hold both halves of the seam (lib.started_stamp, hold.begin): %s' % got['halves']
    return got


FAILED = []


@contextlib.contextmanager
def row(letter):
    """One row. A row that fails is said in one line with its place in this file, and the rows after it still run."""
    try:
        yield
    except AssertionError as exc:
        mine = [str(f.lineno) for f in traceback.extract_tb(exc.__traceback__) if os.path.abspath(f.filename) == os.path.abspath(__file__)]
        FAILED.append(letter)
        print('%s FAILS at :%s: %s' % (letter, ' in :'.join(reversed(mine)), ' '.join(str(exc).split())[:4000]), flush=True)


def how(got):
    """How the run of a case was made, for the line of its row."""
    made = got['made']
    return 'made by pool/mkrun.py on a site whose backend is `%s`: stamp %s; the command put %s into config.json beside what it was given' \
        % (made['site'], json.dumps(made['stamp'], sort_keys=True), json.dumps(made['adds'], sort_keys=True) if made['adds'] else 'nothing')


def at_the_line(got, what):
    """Row G for one process: what happened at the seam line of its start."""
    line, n = got['line'], [x[1] for x in got['line']]
    assert [x[0] for x in line] == ['start_mode returned', 'hold.begin entered'], \
        '%s: in a start hold.begin is entered ONCE, and after start_mode() has returned: %s' % (what, [x[0] for x in line])
    assert n[0] == n[1], '%s: between the return of start_mode() and the entry of hold.begin the keeper is asked not once (the line asks nobody and no ' \
        'statement stands between): asked %d time(s)' % (what, n[1] - n[0])
    assert line[1][2] == got['bound'] and line[1][3] is True, \
        '%s: hold.begin is handed the folder lib bound (%s) and the stamp lib.started_stamp() says: it got %s, the stamp of lib: %s' % (what, got['bound'], line[1][2], line[1][3])


STARTS = {}                                         # the process of each case, started once
AT_THE_LINE = (('a local run', 'local'), ('a run without a stamp', 'none'), ('a run stamped slurm and both', 'slurm'),
               ('a run of the one tool codex', 'codex'), ('a run of the one tool claude', 'claude'), ('a local run given through a link', 'link'))


def process(case):
    """The process of a case, started once: rows B, C and F and row G read the same one. A row that fails before it
    comes to a case does not keep row G from it: row G asks for each of its six by itself."""
    if case not in STARTS:
        try:
            STARTS[case] = start(case)
        except AssertionError as exc:
            STARTS[case] = exc
    if isinstance(STARTS[case], AssertionError):
        raise AssertionError(*STARTS[case].args)
    return STARTS[case]


# ---- A. the text
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402
with row('A'):
    top = ast.parse(Path(c2vtree.find('lib.py', tree)).read_text())
    begins = [c for c in ast.walk(top) if isinstance(c, ast.Call) and ast.unparse(c.func) == 'hold.begin']
    init = next(st for st in top.body if isinstance(st, ast.FunctionDef) and st.name == 'init')
    at = [i for i, st in enumerate(init.body) if any(isinstance(c, ast.Call) and ast.unparse(c.func) == 'start_mode' for c in ast.walk(st))]
    assert len(at) == 1, 'lib.init calls start_mode() in one statement: %s' % at
    assert len(begins) == 1 and len(init.body) > at[0] + 1 and ast.unparse(init.body[at[0] + 1]) == 'hold.begin(C.RUN, started_stamp())', \
        'the seam line `hold.begin(C.RUN, started_stamp())` stands once in lib.py, as the statement of init() right after start_mode(): hold.begin at lines %s; ' \
        'after start_mode() stands `%s`' % ([c.lineno for c in begins], ast.unparse(init.body[at[0] + 1])[:120] if len(init.body) > at[0] + 1 else None)
    print('A ok: lib.init holds the seam line once, right after start_mode() (line %d)' % begins[0].lineno, flush=True)

# ---- B. a local run
with row('B'):
    got = process('local')
    assert got['before'] is None, 'lib.started_stamp() is None in a process that has started no run: %r' % (got['before'],)
    assert got['started'] == LOCAL, got
    assert got['held'] == {got['name']: True}, \
        'after lib.init the backend\'s holder holds the run as local, from the stamp lib read (the seam line), before any rule asked: %s' % got['held']
    assert got['by_all'] >= 1 and got['by_hold'] == 0 and got['reads'] == 1 and got['opens'] == 1, \
        'the start of a local run reads RUN/stamp.json ONCE and node/hold.py does not ask the keeper: the keeper read the file %d times (%s), the file was opened ' \
        '%d times, the keeper was asked %d times, %d of them by hold' % (got['reads'], got['reader'], got['opens'], got['by_all'], got['by_hold'])
    assert got['answers'] == [True, True, True] and got['by_hold_after'] == 0 and got['reads_after'] == 1 and got['opens_after'] == 1, \
        'the rules of the backend answer from the holder and ask nobody: %s' % got
    assert not got['file_now'] and got['started_later'] == LOCAL and got['rule_later'] is True and got['lib_later'] is True, \
        'the stamp went in the middle, and the two holders do not give the same answer, the one of the start: %s' % got
    print('B ok: a local run: the stamp is read once at the start, both holders are filled from that one answer, the rules ask nobody, '
          'and both keep the answer when the file goes (the run: %s)' % how(got), flush=True)

# ---- C. every run of today
with row('C'):
    for case in ('none', 'slurm'):
        got = process(case)
        assert got['before'] is None and got['held'] == {got['name']: False} and got['by_all'] >= 1 and got['by_hold'] == 0, got
        assert got['reads'] == 1 and got['opens'] == (1 if case == 'slurm' else 0), \
            'the start of a run %s looks at its stamp file once: the keeper looked %d times (%s), the file was opened %d times' % (case, got['reads'], got['reader'], got['opens'])
        assert got['answers'] == [False, False, False] and got['by_hold_after'] == 0 and got['reads_after'] == got['reads'] and got['opens_after'] == got['opens'], got
        assert got['file_now'] and got['started_later'] == got['started'] and got['rule_later'] is False and got['lib_later'] is False, \
            'a stamp `local` came in the middle of a run that began without one (%s), and a holder changed its answer: %s' % (case, got)
    tools = []
    for case in TOOLS:
        got = process(case)
        assert got['before'] is None and got['started'] == dict(backend='slurm', models=case), got
        assert got['held'] == {got['name']: False}, \
            'a run of the cluster with ONE model tool (%s) is held as NOT local after lib.init: %s' % (case, got['held'])
        assert got['by_all'] >= 1 and got['by_hold'] == 0 and got['reads'] == 1 and got['opens'] == 1, \
            'the start of a run of the one tool %s reads RUN/stamp.json ONCE and node/hold.py does not ask the keeper: the keeper read the file %d times ' \
            '(%s), the file was opened %d times, the keeper was asked %d times, %d of them by hold' \
            % (case, got['reads'], got['reader'], got['opens'], got['by_all'], got['by_hold'])
        assert got['answers'] == [False, False, False] and got['by_hold_after'] == 0 and got['reads_after'] == 1 and got['opens_after'] == 1, got
        assert got['file_now'] and got['started_later'] == got['started'] and got['rule_later'] is False and got['lib_later'] is False, \
            'a stamp `local` came in the middle of a run of the one tool %s, and a holder changed its answer: %s' % (case, got)
        tools.append('%s: %s' % (case, how(got)))
    print('C ok: a run without a stamp and a run stamped `slurm`, `both`: held as not local from the start, the keeper not asked by the backend, '
          'the file read once at most; a stamp that comes later changes neither holder. The same for a run of the cluster with ONE model tool, held as '
          'NOT local (%s)' % '; '.join(tools), flush=True)
# ---- D. a file that is no stamp
with row('D'):
    for case in BAD:
        got = start(case)
        lines = [x for x in got['err'].split('\n') if x.strip()]
        assert got['rc'] == 78, 'the start of a run whose stamp is no stamp (%s) ends with 78: %r, %s' % (case, got['rc'], got['err'][-1500:])
        assert 'Traceback' not in got['err'] and len(lines) == 1, 'ONE line, no traceback (%s): %s' % (case, got['err'][-1500:])
        assert lines[0].startswith('stamp mismatch for %s: ' % got['run']) and str(Path(got['run']) / 'stamp.json') in lines[0], lines[0]
        assert got['held'] == {} and got['rules'] == 0 and got['by_hold'] == 0 and got['asked_at_load'] == 0, \
            'a file that is no stamp (%s) stops the start in lib.init, before the seam line and before any rule of the backend: held %s, rules asked %d, ' \
            'the keeper asked by hold %d' % (case, got['held'], got['rules'], got['by_hold'])
        assert not got['seconds'] and not any(got['left'].values()) and got['marker'] is None, got
    print('D ok: %d files that are no stamp (`junk` and three more): one line and 78 from lib.init; nothing held, no rule of the backend asked, nothing started'
          % len(BAD), flush=True)

# ---- E. the stamp changes after the start
with row('E'):
    for case in CHANGED:
        got = start(case)
        at, after = got.get('at_step'), got.get('after')
        assert at and after, 'the scheduler of a local run did not reach the first step of its work (%s): rc %r, %s' % (case, got['rc'], got['err'][-2000:])
        assert at['held'] == {at['name']: True} and at['by_hold'] == 0 and at['started'] == LOCAL and at['stretch'] == 2.0, at
        assert at['seconds'] and at['seconds']['factor'] == 2.0 and at['seconds']['in_force'] != at['seconds']['asked'], at['seconds']
        assert after['rule'] is True and after['stretch'] == 2.0 and after['started'] == LOCAL and after['by_hold'] == 0, \
            'the stamp of a local run changed after the start (%s) and a clock of the living scheduler changed with it: %s' % (case, after)
        assert not got.get('passed_the_door'), 'a session was made for a run whose stamp changed after the start (%s)' % case
        assert got['rc'] == 2, 'a scheduler whose stamp changed after the start stops and waits, exit code 2 (%s): %r, %s' % (case, got['rc'], got['err'][-2000:])
        mark = got['marker']
        assert mark and mark.get('kind') == 'StampChanged' and mark['reason'].startswith('stamp changed for %s: this process started the run as backend "local"' % got['run']) \
            and (('nothing: the file is gone' if case == 'gone' else 'backend "slurm"') in mark['reason']) and mark.get('resume'), mark
        assert 'Traceback' not in got['err'] and not any(got['left'].values()), got
        assert got['held'] == {at['name']: True} and got['by_hold'] == 0, got
    print('E ok: the stamp of a local run goes, or names the other backend, after the start: the clocks of the living scheduler stay those of `local`, '
          'the next session is refused at the door of lib, main() ends with 2 and RUN/blocked.json says why (each run: %s)' % how(got), flush=True)

# ---- F. a local run given through a link
with row('F'):
    got = process('link')
    assert got['given_is_link'] and os.path.normpath(got['given']) != got['name'] and got['given_real'] == got['name'], \
        'this row gives the run to lib.init by a link to its folder, and lib binds the folder\'s real name: given %s (a link: %s; it leads to %s), ' \
        'bound %s' % (got['given'], got['given_is_link'], got['given_real'], got['name'])
    assert got['started'] == LOCAL and got['held'] == {got['name']: True}, \
        'a local run given to lib.init through a link is held under the name lib bound (%s), not under the name it was given (%s): %s' \
        % (got['name'], got['given'], got['held'])
    assert got['by_hold'] == 0 and got['reads'] == 1 and got['opens'] == 1 and got['answers'] == [True, True, True] and got['by_hold_after'] == 0 \
        and got['reads_after'] == 1 and got['opens_after'] == 1, \
        'the rules of the backend ask with the name lib bound and get the answer of the start; node/hold.py does not ask the keeper: asked by hold %d ' \
        'time(s) at the start and %d after the rules, answers %s, the keeper read the file %d time(s)' \
        % (got['by_hold'], got['by_hold_after'], got['answers'], got['reads_after'])
    assert not got['file_now'] and got['started_later'] == LOCAL and got['rule_later'] is True and got['lib_later'] is True, got
    print('F ok: a local run given to lib.init through a link: held under the name lib bound, the rules ask nobody, both holders keep the answer when '
          'the file goes (the run: %s)' % how(got), flush=True)

# ---- G. at the line, by a run
with row('G'):
    for what, case in AT_THE_LINE:
        at_the_line(process(case), what)
    got = start('raises')
    assert got['raised'] == RAISES and [x[0] for x in got['line']] == ['start_mode returned', 'hold.begin entered'] and got['held'] == {}, \
        'a hold.begin that raises ends lib.init with that error (the line stands bare, an error of the holder is not passed over): lib.init %s; ' \
        'at the line %s; held %s' % ('raised %r' % got['raised'] if got['raised'] else 'went on', [x[0] for x in got['line']], got['held'])
    print('G ok: at the seam line, in %d starts (%s): hold.begin is entered once, after start_mode() has returned, the keeper is asked not once between '
          'the two, and it is handed the folder lib bound and the stamp lib holds; a holder that raises ends lib.init with its error'
          % (len(AT_THE_LINE), '; '.join(x[0] for x in AT_THE_LINE)), flush=True)
if FAILED:
    sys.exit('port_PR2_seam FAILS: row%s %s' % ('s' if len(FAILED) > 1 else '', ', '.join(FAILED)))
print('port_PR2_seam ok')
