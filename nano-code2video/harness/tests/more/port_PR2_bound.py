# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The backend's half of the binding (node/hold.py STARTED, begin(), local_run(), says(); node/agent.py
local_refused(), runs(), farm_workers()). No GPU and no Blender here; the farm worker's own refusal, with a real
Blender, is part F of port_PR2_worker.

The keeper of a run's stamp (siteconf.made) says what the file says now: when the file is gone it says "no stamp".
What binds a process is the holder: a process that began a run as `local` keeps every wait and every clock of it
as `local` to its end, and where something of the run would START on the machine the stamp must still say `local`.

A. The holder, in one living process (what a scheduler asks).
   1. hold.local_run() asks the keeper once for a run folder, however often it is asked.
   2. hold.begin(run, stamp) fills the holder from a stamp the caller holds: local_run() then asks nobody. An
      answer that is held stays.
   3. A local run on a machine that needs twice the time. Then RUN/stamp.json is taken away, with NO word to the
      keeper and NO word to the holder. The keeper says "no stamp" now. Every answer of the living process stays:
      hold.local_run, hold.still (what stood still), lib.frame_stretch and the minutes of a code task with a GPU,
      the kit's text of a new session, rule W (a claim writes its line, a wait is a wait) and the memory rule (a
      render that did not fit its GPU makes the scene wait). hold.says() says what the file does instead.
      On a tree whose lib has the door (lib.StampChanged: the other half of the binding, not this part's) nothing
      is STARTED once the stamp is not the one of the start. There the code task and the session the row asks
      about are started while the stamp is still there, the rules are asked about them after it went, and a
      start after it went must be refused and leave nothing behind. On a tree without the door they are started
      after the stamp went, as local: this part alone does not stop a living scheduler.
   4. The same with a stamp of another backend written over it (`slurm`, `both`). With a stamp that names
      another mode as well, and with a file that is no stamp: the holder stays and says() has the words. No
      session is started in those two rows: what a changed MODE does to a session that starts is the other
      half of the binding, the door of lib. The rules that need nothing started are asked by value under the
      stamp of another backend AND mode too: rule W (a wait is a wait, a claim writes its line) and the memory
      rule, about a code task that was started at the top of row 3, while the stamp was the one of the start
      (so on every tree, with the door of lib and without it, the row starts nothing).
   5. hold.STARTED.clear() plays "a new process begins": the next question is a first one.
   6. The words of a refusal, case by case (hold.says): no name there ("is not there"); a stamp that says `slurm`
      and `both` and a stamp of another backend and mode (both: says the backend "slurm"); a name that is no
      stamp (bytes that are no JSON, a folder, a link to nothing: "is no stamp (...)"); a local stamp (None).
      For "no file" and "`slurm` and `both`" the keeper answers {} alike, and siteconf.there() is asked which
      it is, once; in every other case it is not asked. Read from the text: no program of this part
      (node/hold.py, node/pworker.py, node/agent.py) looks at a stamp.json by itself; node/hold.py and
      node/pworker.py each ask siteconf.there() at one place.
B. The worker of one local machine (the agent loaded for a local site), a pool of seven runs.
   1. At its first look: a run without a stamp, a run stamped by another backend and a run whose stamp.json is
      no stamp are left out of runs(); the local runs stay. ONE line each in POOL/alarm.log, with the run, the
      file, what it says and the way on. A second and a third poll write nothing more.
      The look that let a local run in is held as this worker's first answer (no gap between that look and the
      first rule that asks).
   2. No task of a refused run is claimed; the local run's task is.
   3. No farm worker is started for a refused run whose farm has work; the local run's farm gets one.
   4. Later, in the living worker: the stamp of a local run is taken away (no word to the keeper or the holder).
      At the next poll the run is left out, with its one line; hold.local_run() of it is still True, so what
      already runs for it keeps its clocks (hold.gone writes its line).
   5. A farm worker of this machine ended with 78 (its own look at its start did not say `local`): the run is
      refused from then on, with its one line; the card is not blamed (no failure counted, not taken off the
      farm). A farm worker that ended with an error is counted against its card as on every backend.

How the local runs of this test are made: by pool/mkrun.py itself (tests/more/_port_PR2.py, made_local), under the
site file of a local machine: the run of part A on the fixture's own run folder before the first row, the case
`local` of A6 and the four local runs of part B each in a new folder. The stamp of each is mkrun's where this
tree's mkrun writes one, else siteconf.stamp() of the config mkrun wrote; the test writes no key into a config.
(Which of the two it is is ASSERTED by the helper, stamp_by: where this tree's mkrun.py names the stamp it writes,
the test lays none.)
Every other stamp of this test is hand-made ON PURPOSE and is the subject of its row: a stamp taken away or
written over under a living process (A3, A4, A5, B4, B5), the stamps whose words of refusal are read (A6), and the
runs the worker must refuse (B: no stamp, another backend's, bytes that are no stamp). Their printed lines say so."""
import ast
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

os.environ['PILOT_NODE_NAME'] = 'nodeB-202'
for k in ('PILOT_NO_HOST', 'PILOT_FARM_ONLY', 'PILOT_FAKE', 'PILOT_TEST_GPUS', 'PILOT_MAXSESS', 'PILOT_RENDERS', 'PILOT_MAXPG', 'PILOT_PACK'):
    os.environ.pop(k, None)
tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _port_PR2 as P  # noqa: E402
P.local_site(tree, gpus=[0, 1])
sys.path.insert(0, str(tree / 'tests' / 'core'))
from fixture import *  # noqa: E402,F401,F403
import c2vtree  # noqa: E402,F401
import hold  # noqa: E402
import siteconf  # noqa: E402
import machine  # noqa: E402
import simlane  # noqa: E402

lib.pace = lambda *a, **k: None
OTHER = dict(backend='slurm', models='codex')
RECEIPT = dict(step='task', limit=machine.WORD, measured=300.0, allowed=24564.0, unit='MiB', said='Error: Out of memory in CUDA queue enqueue (integrator_shade_surface)')
MEM = dict(total_mb=24564, peak_mb=24400, free_mb=300, card='TEST CARD 24GB', alone=True)
asked = []                                          # every question to the keeper: the run folder
real_made = siteconf.made
siteconf.made = lambda r, fresh=False: (asked.append(os.path.normpath(str(r))), real_made(r, fresh=fresh))[1]


def questions(r):
    return asked.count(os.path.normpath(str(r)))


# ---- A1. one question to the keeper
MADE = P.made_local(tree, run, pinned=True)         # the run of part A is a run of one local machine, as pool/mkrun.py makes one
LOCAL = lib.read_json(run / 'stamp.json')           # the stamp it was made with (the rows below give it to begin() and to the worker's runs)
assert LOCAL.get('backend') == 'local', LOCAL
print('the run of part A is ' + MADE, flush=True)
machine.write(root, P.facts(2, factor=2.0))
assert hold.STARTED == {} and questions(run) == 0
assert [hold.local_run(run), hold.local_run(str(run) + '/'), hold.local_run(run)] == [True, True, True] and questions(run) == 1, asked
assert hold.STARTED == {os.path.normpath(str(run)): True}, hold.STARTED

# ---- A2. begin()
given, plain = root / 'given', root / 'plain'
for r in (given, plain):
    r.mkdir()
assert hold.begin(given, dict(LOCAL)) is True and hold.local_run(given) is True and questions(given) == 0, 'begin() was given the stamp: nobody is asked'
assert hold.begin(plain, {}) is False and hold.local_run(plain) is False and questions(plain) == 0
assert hold.begin(run, {}) is True and hold.begin(plain, dict(LOCAL)) is False, 'an answer that is held stays'
print('A1, A2 ok: the keeper is asked once for a run folder; begin() fills the holder and nobody is asked; an answer that is held stays', flush=True)


# ---- A3. the stamp goes in the middle of a living process
DOOR = getattr(lib, 'StampChanged', None)           # a tree whose lib has the door (the other half of the binding): a start is refused once the stamp has changed


def starts(n):
    """What a living scheduler STARTS for a local run, for the n-th asking: a code task with a GPU and a session."""
    hold._cache.clear()
    lib.code_task('gpu%d' % n, [], 'true', ngpu=1, minutes=10)
    d = lib.new_session('sess%d' % n, 'a prompt', 'author', pool=None)
    return dict(minutes=lib.read_json(run / 'tasks' / ('gpu%d.json' % n))['minutes'],
                told=(d / 'work' / 'AGENTS.md').read_text() == machine.told((lib.KIT / 'AGENTS.md').read_text(), machine.read(run)) + simlane.agents(lib.KIT))


def rules(n):
    """What a living scheduler and worker ASK of a local run about the task gpu<n>: each answer."""
    hold._cache.clear()
    got = dict(local=hold.local_run(run), stretch=lib.frame_stretch())
    t = lib.read_json(run / 'tasks' / ('gpu%d.json' % n))
    old = dict(t, born=t['born'] - 500, deadline=t['deadline'] - 500, hard=t['hard'] - 500)       # it has sat in the queue for 500 s
    for p in (run / 'tasks' / ('gpu%d.json' % n), run / 'q/todo' / ('g_gpu%d.json' % n)):
        write(p, old)
    lib.C.SUB['gpu%d' % n] = old
    hold._cache.clear()
    now = time.time()
    got['waits'] = len(hold.waited(run, 'cmd', old['born'], now))
    got['still'] = hold.still(run, old['born']) >= 400                                             # its 500 s in the queue stood still
    lines = len((run / 'queued.jsonl').read_text().splitlines()) if (run / 'queued.jsonl').exists() else 0
    hold.claimed(run, old, now)                     # the node claims it: its wait in the queue is over and is written down
    got['claim_line'] = len((run / 'queued.jsonl').read_text().splitlines()) - lines if (run / 'queued.jsonl').exists() else 0
    (run / 'q/todo' / ('g_gpu%d.json' % n)).unlink()
    record(run / 's' / ('gpu%d' % n), rc=1, failure=RECEIPT, gpu_mem=MEM)
    try:
        lib.wait(['gpu%d' % n])
        got['memory'] = 'a failed task'
    except lib.MemoryShort as exc:
        got['memory'] = 'the scene waits' if 'the scene waits' in str(exc) and exc.gpu_mem == MEM else str(exc)
    return got


def refused(n):
    """A tree with the door: a start for a run whose stamp is not the one of the start. What was refused, and what was made all the same."""
    out = []
    for what, start in (('a code task', lambda: lib.code_task('gpu%d' % n, [], 'true', ngpu=1, minutes=10)),
                        ('a session', lambda: lib.new_session('sess%d' % n, 'a prompt', 'author', pool=None))):
        try:
            start()
            out.append('%s was started' % what)
        except DOOR as exc:
            assert str(run) in str(exc), exc
    made = [str(p.relative_to(run)) for p in (run / 'tasks' / ('gpu%d.json' % n), run / 'q/todo' / ('g_gpu%d.json' % n), run / 's' / ('gpu%d' % n),
                                              run / 's' / ('sess%d' % n)) if p.exists()]
    return out + made


def living(n):
    """Every answer of the living process, for the n-th asking. On a tree without the door the task and the session are started now,
    whatever has become of the stamp (this part alone does not stop a living scheduler). On a tree with the door they were started
    while the stamp was the one of the start (READY), and the rules are asked about them now."""
    got = READY.pop(n) if n in READY else starts(n)
    return dict(got, **rules(n))


WANT = dict(local=True, stretch=2.0, minutes=20, waits=1, still=True, told=True, claim_line=1, memory='the scene waits')
READY = {}
before = living(1)
assert before == WANT, 'a local run on a machine that needs twice the time: %s' % before
EARLY = starts(6)                                   # (for A4's row with another backend AND mode) started here on every tree: the stamp is the one of the start
assert EARLY == dict(minutes=WANT['minutes'], told=WANT['told']), EARLY
if DOOR:                                            # what the rows after the change ask about is started here, while the stamp is the one of the start
    READY.update({n: starts(n) for n in (2, 3)})
n = questions(run)
(run / 'stamp.json').unlink()                       # NO fresh=True and NO hold.STARTED.clear(): the process lives on
assert real_made(run) == {}, 'the keeper of this tree says what the file says now: no stamp'
after = living(2)
assert after == WANT, 'the stamp of a local run went in the middle and a living process changed what it does: %s' % {k: (WANT[k], v) for k, v in after.items() if v != WANT[k]}
assert hold.says(run) == 'is not there', hold.says(run)
if DOOR:
    assert refused(4) == [], 'the stamp of a local run went, and on a tree with the door of lib a start was not refused, or left something behind: %s' % refused(4)
print('A3 ok: the stamp was taken away in the middle (by hand, on purpose: a stamp that changes under a living process is the subject of A3 to A5): '
      'the keeper says "no stamp", and the living process answers as before: %s%s'
      % (after, '; the door of lib refuses a new code task and a new session, and nothing of them is made' if DOOR else ''), flush=True)

# ---- A4. another backend written over it; a file that is no stamp
write(run / 'stamp.json', dict(backend='slurm', models='both'))
assert real_made(run, fresh=True) == {} and living(3) == WANT and hold.says(run) == 'says the backend "slurm"', hold.says(run)
if DOOR:
    assert refused(5) == [], 'a stamp of another backend was written over it, and on a tree with the door of lib a start was not refused: %s' % refused(5)
# A stamp that names another MODE as well. What that does to a session or a task that is started NOW is the other
# half of the binding (the door of lib, not this part's): on a tree that holds the modes, a session started here
# would be seated by the new mode. So these rows start nothing: they ask the holder and says() alone.
write(run / 'stamp.json', OTHER)
hold._cache.clear()
assert real_made(run, fresh=True) == OTHER and hold.local_run(run) and lib.frame_stretch() == 2.0 and hold.still(run, time.time() - 3000) >= 400 \
    and hold.says(run) == 'says the backend "slurm"', (hold.says(run), hold.still(run, time.time() - 3000))
other = rules(6)                                    # the task gpu6 was started at the top of A3: nothing is started under this stamp
assert other == {k: WANT[k] for k in ('local', 'stretch', 'waits', 'still', 'claim_line', 'memory')}, \
    'a stamp of another backend AND mode was written over it, and a living process changed a rule that needs nothing started: %s' \
    % {k: (WANT.get(k), v) for k, v in other.items() if v != WANT.get(k)}
(run / 'stamp.json').write_bytes(b'\x00\xff this is no JSON')
try:
    real_made(run, fresh=True)                      # (the keeper holds "no stamp" to no file: it is told to read again, as after any writing in place)
    raise AssertionError('the keeper took a file that is no stamp for a stamp')
except ValueError:
    pass
assert hold.local_run(run) and hold.says(run).startswith('is no stamp (') and str(run / 'stamp.json') in hold.says(run), hold.says(run)
print('A4 ok: a stamp of another backend, and a file that is no stamp (each written over the run\'s stamp by hand, on purpose: the row\'s subject): '
      'the living process stays local, and says() has the words for a refusal; '
      'under a stamp of another backend AND mode the rules that need nothing started answer as before: %s' % other, flush=True)

# ---- A5. a new process begins
write(run / 'stamp.json', OTHER)
real_made(run, fresh=True)
hold.STARTED.clear()
assert hold.local_run(run) is False and hold.STARTED == {os.path.normpath(str(run)): False}
try:
    (run / 'stamp.json').write_bytes(b'{')
    real_made(run, fresh=True)
except ValueError:
    pass
hold.STARTED.clear()
try:
    hold.local_run(run)
    raise AssertionError('a stamp.json that is no stamp was taken for an answer')
except ValueError as exc:
    assert 'is not the stamp of a run' in str(exc) and hold.STARTED == {}, (exc, hold.STARTED)
print('A5 ok: hold.STARTED.clear() plays a new process; a file that is no stamp is no answer and nothing is held (the two stamps of this row are hand-made '
      'on purpose: another backend\'s, and bytes that are no stamp)', flush=True)

# ---- A6. the words of a refusal; who names the file
hold.STARTED.clear()
theres = []                                         # every question to siteconf.there: the run folder
real_there = siteconf.there
siteconf.there = lambda r: (theres.append(os.path.normpath(str(r))), real_there(r))[1]


def put_stamp(r, what):
    p = r / 'stamp.json'
    if isinstance(what, dict):
        write(p, what)
    elif isinstance(what, bytes):
        p.write_bytes(what)
    elif what == 'folder':
        p.mkdir()
    elif what == 'link to nothing':
        os.symlink(r / 'never-there', p)


WORDS = (('none', None, 'is not there', 1), ('both', dict(backend='slurm', models='both'), 'says the backend "slurm"', 1),
         ('other', dict(OTHER), 'says the backend "slurm"', 0), ('local', dict(LOCAL), None, 0), ('junk', b'\x00\xff this is no JSON', 'is no stamp (', 0),
         ('folder', 'folder', 'is no stamp (', 0), ('dangling', 'link to nothing', 'is no stamp (', 0))
for name, what, want, asks in WORDS:
    r = root / ('words-' + name)
    r.mkdir()
    if name == 'local':
        P.made_local(tree, r)                       # the one case that is a run as a door makes it: made by pool/mkrun.py
        assert lib.read_json(r / 'stamp.json') == what, (lib.read_json(r / 'stamp.json'), what)
    else:
        put_stamp(r, what)                          # hand-made on purpose: these stamps are the row's subject
    del theres[:]
    got = hold.says(r)
    assert (got is None) if want is None else (got == want or (want.endswith('(') and got.startswith(want) and str(r / 'stamp.json') in got)), \
        'the words of a refusal for a run whose stamp.json is "%s": %r, not %r' % (name, got, want)
    assert theres == [os.path.normpath(str(r))] * asks, 'siteconf.there() was asked %r for the case "%s", not %d times' % (theres, name, asks)
looking = ('_made_now', '_made_read', 'read_text', 'read_bytes', 'read_json', 'open', 'load', 'loads', 'exists', 'is_file', 'is_dir', 'stat', 'lstat', 'lexists',
           'is_symlink', 'isfile', 'access', 'readlink')
for prog, places in (('hold.py', 1), ('pworker.py', 1), ('agent.py', 0)):
    src = c2vtree.find(prog, tree).read_text()
    by_itself = [ast.unparse(n) for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call) and getattr(n.func, 'attr', getattr(n.func, 'id', None)) in looking
                 and re.search(r'siteconf\.MADE|stamp\.json', ast.unparse(n))]
    calls = [n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call) and ast.unparse(n.func) == 'siteconf.there']
    assert not by_itself, 'node/%s looks at a stamp.json by itself, past siteconf: %s' % (prog, by_itself)
    assert len(calls) == places, 'node/%s asks siteconf.there() at %d places, not %d' % (prog, len(calls), places)
siteconf.there = real_there
print('A6 ok: the words of a refusal in %d cases (the case `local` is a run made by pool/mkrun.py; the other %d are stamps hand-made on purpose, the row\'s '
      'subject); siteconf.there() is asked once where the keeper says {} and not at all elsewhere; no program of this part looks at a stamp.json by itself'
      % (len(WORDS), len(WORDS) - 1), flush=True)

# ---- B. the worker of one local machine
hold.STARTED.clear()
del asked[:]
POOLRUNS = {}


def make(name, stamp):
    """A run of the pool with one task in its queue. stamp: a dict, bytes that are no stamp, or None (no file).
    A run whose stamp is to be the one of a local run is made by pool/mkrun.py itself (its sched.json, its pin, its
    stamp). The others (no stamp, another backend's, bytes that are no stamp) are hand-made on purpose: they are
    what the worker must refuse."""
    r = root / name
    for sub in ('q/done', 'q/run', 'q/todo', 's', 'tasks', 'farm'):
        (r / sub).mkdir(parents=True)
    write(r / 'config.json', dict(res=[256, 144], frames=9, fable=False, view_s=1))
    if stamp == LOCAL:
        P.made_local(tree, r)
        assert lib.read_json(r / 'stamp.json') == LOCAL
    else:
        write(r / 'sched.json', dict(script='sched.py'))
        lib.release.pin(r, lib.read_json(r / 'config.json'))   # (the worker takes no run whose release does not hold: the reference's rule, before this one)
        if isinstance(stamp, dict):
            write(r / 'stamp.json', stamp)
        elif stamp is not None:
            (r / 'stamp.json').write_bytes(stamp)
    now = time.time()
    t = dict(name='t-' + name, kind='cmd', ngpu=0, question='q-' + name, dir=str(r / 's' / ('t-' + name)), born=now - 100, deadline=now + 3600, hard=now + 3630,
             minutes=60, grace=30)
    write(r / 'q/todo' / ('c_t-%s.json' % name), t)
    os.utime(r / 'q/todo' / ('c_t-%s.json' % name), (now - 100, now - 100))
    POOLRUNS[name] = r
    return r


N, S, X = make('nostamp', None), make('other', OTHER), make('junk', b'\x00\xff this is no JSON')
L, L2, L3, L4 = (make(n, LOCAL) for n in ('local', 'local2', 'local3', 'local4'))
(root / 'runs.txt').write_text(''.join(str(r) + '\n' for r in POOLRUNS.values()))
ag = P.agent(tree, root)
assert ag['LOCAL'] and ag['GPUS'] == [0, 1]
alarm_log = root / 'alarm.log'


def alarms():
    return [x for x in alarm_log.read_text().splitlines() if 'stamp mismatch' in x] if alarm_log.exists() else []


def names(rs):
    return [r.name for r in rs]


# 1. the first look, and two more polls
assert names(ag['runs']()) == ['local', 'local2', 'local3', 'local4'], names(ag['runs']())
first = alarms()
assert len(first) == 3, first
for r, words in ((N, 'is not there'), (S, 'says the backend "slurm"'), (X, 'is no stamp (')):
    mine = [x for x in first if 'stamp mismatch for %s: ' % r in x]
    assert len(mine) == 1 and '%s %s' % (r / 'stamp.json', words) in mine[0] and 'this is the worker of one local machine: it starts nothing of the run' in mine[0] \
        and 'To go on: put the file back as the run was made (backend "local") and start the worker of this machine again' in mine[0] and 'nodeB-202' in mine[0], (r.name, first)
assert names(ag['runs']()) == ['local', 'local2', 'local3', 'local4'] and names(ag['runs']()) == ['local', 'local2', 'local3', 'local4'] and alarms() == first, \
    'one line for a run, not one a poll: %s' % alarms()
assert sorted(ag['REFUSED']) == sorted([N, S, X])
held = lambda r: hold.STARTED.get(os.path.normpath(str(r)))
assert [held(r) for r in (L, L2, L3, L4)] == [True] * 4 and [held(r) for r in (N, S, X)] == [None] * 3, \
    'what the worker starts, it starts as `local`: its own look is the first answer that is held, and of a refused run nothing is: %s' % hold.STARTED
print('B1 ok: a run without a stamp, a run of another backend and a run whose stamp is no stamp (the three hand-made on purpose: they are what the worker must '
      'refuse; the four local runs are made by pool/mkrun.py) are left out; one line each in POOL/alarm.log, and none more after two more polls', flush=True)

# 2. no task of theirs is claimed
ag['taken'].clear()
ag['claim']()
took = sorted(t['name'] for t, g in ag['taken'])
assert took == ['t-local', 't-local2', 't-local3', 't-local4'], took
for r in (N, S, X):
    assert os.listdir(r / 'q/todo') == ['c_t-%s.json' % r.name] and os.listdir(r / 'q/run') == [], (r.name, os.listdir(r / 'q/todo'), os.listdir(r / 'q/run'))
for name in took:
    P.leave(ag, name)
print('B2 ok: the tasks of the four local runs were claimed; the task of each refused run waits where it was', flush=True)


# 3. no farm worker for a refused run
class Queue:
    """fq.Queue for this test: a farm that is open has a chunk this node can take."""

    def __init__(self, farm, who):
        self.farm = farm

    def takeable(self, t_end):
        return True


class Fq:
    def __getattr__(self, name):
        return getattr(ag_fq, name)

    Queue = Queue


ag_fq = ag['fq']
ag['fq'] = Fq()
ag['flow'] = type('Flow', (), dict(ready=staticmethod(lambda *a, **k: None), active=staticmethod(lambda f: True), slots=staticmethod(lambda *a: 0)))()
ag['ahead'] = type('Ahead', (), dict(ready=staticmethod(lambda *a, **k: None), active=staticmethod(lambda f: True)))()
write(N / 'farm' / 'open', time.time())
assert ag['farm_with_work']() is None, 'a farm of a run whose stamp does not say local was offered to a farm worker: %s' % ag['farm_with_work']()
write(L / 'farm' / 'open', time.time())
assert ag['farm_with_work']() == L / 'farm', ag['farm_with_work']()
(L / 'farm' / 'open').unlink()
print('B3 ok: the open farm of a refused run gets no worker; the open farm of a local run does', flush=True)

# 4. later, in the living worker
assert hold.local_run(L) is True
(L / 'stamp.json').unlink()                         # NO fresh=True and NO hold.STARTED.clear(): the worker lives on
assert names(ag['runs']()) == ['local2', 'local3', 'local4'], names(ag['runs']())
late = [x for x in alarms() if x not in first]
assert len(late) == 1 and 'stamp mismatch for %s: %s is not there' % (L, L / 'stamp.json') in late[0], late
assert names(ag['runs']()) == ['local2', 'local3', 'local4'] and len(alarms()) == 4
assert hold.local_run(L) is True, 'the worker lives on: what runs for the run keeps the clocks it began with'
now = time.time()
t = dict(name='held', kind='cmd', born=now - 300, deadline=now + 300, hard=now + 345, minutes=10, grace=45)
hold.claimed(L, t, now - 200)
back = hold.gone(L, t, None, now)
rows = [r for r in (json.loads(x) for x in (L / 'queued.jsonl').read_text().splitlines()) if r.get('task') == 'held']
assert back.get('returned') == 1 and len(rows) == 2 and rows[1].get('why') == 'worker gone' and rows[1].get('again') == 1, (back, rows)
print('B4 ok: the stamp of a local run went while the worker lived (taken away by hand, on purpose: the row\'s subject): left out at the next poll, one line; '
      'a task that was running for it still comes back by rule W', flush=True)


# 5. a farm worker of this machine ended with 78
class Ended:
    pid = 1

    def __init__(self, rc):
        self.rc = rc

    def poll(self):
        return self.rc


def ended_worker(g, r, rc):
    (r / 'farm' / 'workers').mkdir(parents=True, exist_ok=True)
    (r / 'farm' / 'logs').mkdir(parents=True, exist_ok=True)
    ag['workers'][g] = dict(proc=Ended(rc), wid='w%d' % g, log=open(r / 'farm' / 'logs' / ('w%d.log' % g), 'a'), farm=r / 'farm', began=time.time() - 5)
    ag['stopping'] = True                            # (farm_workers() then ends after it has looked at the workers that ended)
    try:
        ag['farm_workers']()
    finally:
        ag['stopping'] = False


assert hold.says(L2) is None and L2 not in ag['REFUSED']
ended_worker(0, L2, 78)
assert 0 not in ag['workers'] and L2 in ag['REFUSED'] and ag['fails'] == {} and ag['rejected'] == set() and ag['REJ'] == {}, (ag['REFUSED'], ag['fails'], ag['rejected'], ag['REJ'])
new = [x for x in alarms() if 'stamp mismatch for %s: ' % L2 in x]
assert len(new) == 1 and 'did not say `local` when a farm worker of this machine began' in new[0] and str(L2 / 'farm' / 'logs' / 'w0.log') in new[0], new
assert names(ag['runs']()) == ['local3', 'local4'] and len(alarms()) == 5
(L4 / 'stamp.json').unlink()                        # the farm worker's look came first: the worker's own question says the same
ended_worker(0, L4, 78)
new = [x for x in alarms() if 'stamp mismatch for %s: ' % L4 in x]
assert len(new) == 1 and '%s is not there' % (L4 / 'stamp.json') in new[0] and ag['fails'] == {} and ag['rejected'] == set(), new
ended_worker(1, L3, 4)
assert ag['fails'] == {1: 1} and L3 not in ag['REFUSED'] and names(ag['runs']()) == ['local3'] and len(alarms()) == 6, (ag['fails'], names(ag['runs']()))
print('B5 ok: a farm worker that ended with 78 at its start: its run is refused with one line and the card is not blamed (the stamp of the run `local4` was '
      'taken away by hand before, on purpose); one that ended with an error counts against its card', flush=True)
siteconf.made = real_made
print('port_PR2_bound ok')
