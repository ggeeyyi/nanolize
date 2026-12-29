# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""One going of a worker is one return, however many lines of RUN/queued.jsonl say it (node/hold.py _taken(), the
count that decides; returns(), the count the delivery shows).

The case. A worker of a `local` run stops while it holds a task. hold.gone() writes the task's line (`again: 1`,
from its claim to now), and the worker is killed before the next line of node/agent.py, requeue(), has put the
task back into the queue. The claim is still the dead worker's. The next worker takes it back (orphans()) and
hold.gone() writes a second line for the same claim. Counted by lines, the task would have used both of its
returns (RETURNS = 2) for one going of its worker, and the next time its worker went it would come back with only
the time it had left.

A. A run without a stamp (every run of a cluster) never reaches _taken(): the function is replaced by one that
   fails, and the stop of a worker and the taking back of a dead worker's task run as they stand in node/agent.py.
   The one call of _taken() in the tree stands in hold.gone(), behind `if not local_run(run): return task`, and
   node/agent.py calls hold.gone() in two places, each behind `if LOCAL:`. Nor does it reach returns(): the one
   program that asks it is sched.py, in returned_told(), and the one call of that stands behind
   `if hold.local_run(RUN):`; those two lines are run as they stand, and returned_told() is not called.
B. A run made by `local`, the kill planted between hold.gone()'s line and requeue() in the lines of the stop:
   1. the first line is written, the task is in no queue, the claim is still there;
   2. the next worker takes the claim back: a second line with the same `start` and the same `again: 1`; the task
      carries `returned: 1`; the two spans lie over each other and its clock counts them once (hold.shift, the
      scheduler's lib._hard, the deadline at its next claim: the whole clock, not more);
   3. its worker goes a second time: `again: 2`, the whole clock: it kept its second return;
   4. a third time: what was left, as the rule says (two goings came back whole, not three).
   5. The same kill at a task's second return: both lines say `again: 2`, the third going has what was left.
   6. What the delivery shows (hold.returns(), and the scheduler's last word as it stands in sched.py): the two
      tasks had four goings that came back whole, two of them said in two lines each: `returns` is 4, and
      `seconds` are those of the longer line of each going (the later line covers the earlier).
   7. The same kill at a task that is past its two returns: its third going has two lines with `spent` (the line
      of the stop, with no time without a worker, and the line of the worker that took the claim back). The clock
      holds it to what was left, once. The delivery's `past` counts that going once (`times` 1), with the numbers
      of the longer line; a fourth going, not killed, is a going of its own (`times` 2, three lines with `spent`).
   8. Kill the worker taking a claim back, before and after publication. Replay and repeated sweeps preserve
      the successor in the queue or running, the result of a timeout and a replacement journal.
C. What the added line of the join costs: the time of one hold.gone() on this disk, with a short and a long
   RUN/queued.jsonl (printed, not judged).

How the local run of this test is made: part B is a CHILD of this test (`python3 THIS TREE local`;
tests/more/_port_PR2.py, child_of): a process, a fixture and a run folder of its own. There pool/mkrun.py itself
makes the run (made_local), under the site file of a local machine, before anything asks for its stamp, and the
run is registered in POOL/runs.txt after it is made (`mkrun.py --hold`: the one who made the run appends it).
Part A is the parent: the fixture's folder as a run without a stamp, registered. (Until this commit part B made
the SAME folder local and the name was taken out of runs.txt for mkrun.py: a road no real run takes on a tree
whose mkrun.py makes no run under a name its pool has had.) The two runs of part C are made by mkrun
too, each in a new folder of the child's pool. The stamp is mkrun's where this tree's mkrun
writes one, else siteconf.stamp() of the config mkrun wrote; the test writes no key into the config. Which of the
two it is is ASSERTED by the helper (stamp_by: where this tree's mkrun.py names the stamp it writes, the test
lays none); the line "B: the run of this child ..." says it."""
import fcntl
import json
import os
import statistics
import sys
import textwrap
import time
from pathlib import Path

os.environ['PILOT_NODE_NAME'] = 'nodeA-101'
for k in ('PILOT_NO_HOST', 'PILOT_FARM_ONLY', 'PILOT_FAKE', 'PILOT_TEST_GPUS', 'PILOT_MAXSESS', 'PILOT_RENDERS', 'PILOT_MAXPG', 'PILOT_PACK'):
    os.environ.pop(k, None)
tree = Path(sys.argv[1]).resolve()
LOCAL = sys.argv[2:3] == ['local']                  # the child of this test: part B alone, in a process, on a fixture and a run of its own
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _port_PR2 as P  # noqa: E402
P.local_site(tree, gpus=[0])
sys.path.insert(0, str(tree / 'tests' / 'core'))
from fixture import *  # noqa: E402,F401,F403
import c2vtree  # noqa: E402,F401
import deliver  # noqa: E402
import hold  # noqa: E402
import machine  # noqa: E402
import siteconf  # noqa: E402

lib.pace = lambda: None
machine.write(root, P.facts(1, sessions=4, seats_per_gpu=4))
if LOCAL:                                           # the child: its run is a run of one local machine from its first moment, as pool/mkrun.py makes one
    MADE = P.made_local(tree, run, pinned=True)
(root / 'runs.txt').write_text(str(run) + '\n')     # registered (the child's run: once it is made, as after `mkrun.py --hold`)
near = lambda a, b, by=6: abs(a - b) < by
ME, DEAD = 'nodeA-101', 'nodeB-7'


class Killed(BaseException):
    """The worker is killed at this line."""


def fresh():
    hold._cache.clear()


def lines(name=None):
    try:
        rows = [json.loads(x) for x in (run / 'queued.jsonl').read_text().splitlines()]
    except OSError:
        return None
    return [r for r in rows if name is None or r['task'] == name]


def hand_out(name, minutes):
    """A code task with a GPU in the journal and in the queue."""
    lib.code_task(name, [], 'true', ngpu=1, minutes=minutes)
    t = dict(lib.read_json(run / 'tasks' / (name + '.json')), kind='cmd')
    for p in (run / 'tasks' / (name + '.json'), run / 'q/todo' / ('g_%s.json' % name)):
        write(p, t)
    lib.C.SUB[name] = t
    return t


def claim(name):
    """The node claims the task (12 s at most: node/agent.py pick() may leave a task a moment for another node)."""
    for i in range(24):
        fresh()
        ag['taken'].clear()
        ag['claim']()
        got = [t for t, g in ag['taken'] if t['name'] == name]
        if got:
            return got[0]
        time.sleep(0.5)
    raise AssertionError('the node did not take %s: %s' % (name, os.listdir(run / 'q/todo')))


def aged(name, by):
    """As if the task had been handed out and claimed `by` seconds earlier than it was: its claim, its journal, its
    lines of RUN/queued.jsonl and what this node holds of it."""
    mine = run / 'q/run' / ('g_%s.json@%s' % (name, ME))
    old = lambda t: dict(t, born=t['born'] - by, deadline=t['deadline'] - by, hard=t['hard'] - by)
    task = old(lib.read_json(mine))
    write(mine, task)
    journal = old(lib.read_json(run / 'tasks' / (name + '.json')))
    write(run / 'tasks' / (name + '.json'), journal)
    lib.C.SUB[name] = journal
    if lines() is not None:
        rows = [dict(r, born=r['born'] - by, start=r['start'] - by, end=r['end'] - by) if r['task'] == name else r for r in lines()]
        (run / 'queued.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    for key, r in ag['running'].items():
        if key[1] == name:
            r['task'] = task
    fresh()
    return task


def taken_back(name, by, gap):
    """`by` seconds later: as if the claim of the task were that of another worker, which gave its last sign of
    life `gap` seconds ago; then this node looks for the tasks of workers that are gone (orphans(), as it stands)."""
    task = aged(name, by)
    mine = run / 'q/run' / ('g_%s.json@%s' % (name, ME))
    for key, r in list(ag['running'].items()):
        if key[1] == name:
            ag['free'](key, r)
    dead = run / 'q/run' / ('g_%s.json@%s' % (name, DEAD))
    write(dead, task)
    mine.unlink()
    now = time.time()
    os.utime(dead, (now - gap, now - gap))
    (run / 'q/agents').mkdir(exist_ok=True)
    write(run / 'q/agents' / (DEAD + '.json'), dict(t=now - gap - 3))
    fresh()
    ag['orphans']()
    assert not dead.exists(), 'the claim of the worker that went was not taken back'
    return task, now


def went(name, ran, gap):
    """The worker that held the task worked on it for `ran` seconds and went; `gap` seconds later this node takes it back."""
    return taken_back(name, ran + gap, gap)


def stopped(name, ran, kill=False):
    """As if this node had claimed the task `ran` seconds ago; then the node stops: the lines of its stop are run as
    they stand in node/agent.py. kill: the worker is killed where those lines call requeue(), that is after
    hold.gone() and before the task is back in the queue."""
    task = aged(name, ran)
    assert [key[1] for key in ag['running']] == [name], 'only this task is running: %s' % list(ag['running'])
    real, calls = ag['requeue'], []

    def killed(*a, **kw):
        calls.append(a)
        raise Killed()
    if kill:
        ag['requeue'] = killed
    try:
        P.stops(ag)
    except Killed:
        pass
    finally:
        ag['requeue'] = real
    assert len(calls) == (1 if kill else 0), 'the lines of the stop reached requeue() %d times' % len(calls)
    claim_there = (run / 'q/run' / ('g_%s.json@%s' % (name, ME))).exists()
    assert claim_there == kill, 'the claim of a worker that %s' % ('was killed before requeue() is still there' if kill else 'stopped is gone')
    if not kill:
        P.leave(ag, name)
    return task, time.time()


ag = P.agent(tree, root)
ag['DEAD_AFTER'] = 20.0                             # (a worker counts as gone after 120 s; the gaps of this test are 30 s)
ag['log'] = lambda *a: None
assert ag['LOCAL'] and ag['GPUS'] == [0]

if not LOCAL:
    # ---- A. no stamp: the changed lines are not reached
    assert not hold.local_run(run)
    # Since the commit of the binding a LOCAL worker never takes a task of a run without a stamp (node/agent.py
    # local_refused(); its rows are part B of port_PR2_bound). So part A holds the rules of node/hold.py, and the
    # worker's own lines behind hold.local_run(), on a state the programs no longer reach: the refusal is set aside
    # by name, and every line of part A asks what it asked before. (Part B is a process of its own: there the
    # refusal is in force as the worker has it.)
    # The state the programs DO reach, a cluster's worker and a run without a stamp, is held by port_PR2_default:
    # rows 2 and 3 (a worker that went, a worker that stops: hold.gone is not called, so hold._taken is not
    # reached; the task is back as the reference puts it, without `returned` and `back`, with its deadline; no
    # line of RUN/queued.jsonl).
    refusal, ag['local_refused'] = ag['local_refused'], lambda r, said=None: False
    real_taken, reached = hold._taken, []


    def trap(*a, **kw):
        reached.append(a)
        raise AssertionError('hold._taken() was reached by a run without a stamp')


    hold._taken = trap
    try:
        hand_out('plain', 10)
        k = claim('plain')
        assert hold.gone(run, k, None, time.time()) is k and hold.gone(run, k, time.time() - 30, time.time()) is k
        task, now = stopped('plain', 100)               # the lines of the stop, as they stand
        back = lib.read_json(run / 'q/todo/g_plain.json')
        assert back and 'returned' not in back and 'back' not in back and back['deadline'] == task['deadline'], back
        k = claim('plain')
        task, now = went('plain', 100, 30)              # orphans(), as it stands
        back = lib.read_json(run / 'q/todo/g_plain.json')
        assert back and 'returned' not in back and back['deadline'] == task['deadline'], back
        (run / 'q/todo/g_plain.json').unlink()
    finally:
        hold._taken = real_taken
    assert not reached and lines() is None, 'a run without a stamp: _taken() is not asked and nothing is written'

# (by the text of the programs: asked in the parent and in the child; part B runs returned_told() and its call as they stand)
text = c2vtree.find('hold.py', tree).read_text()
a = text.index('\ndef gone(')
body = text[a:text.index('\ndef ', a + 5)]
assert text.count('_taken(') == 2 and body.count('_taken(') == 1 and body.index('if not local_run(run):\n        return task') < body.index('_taken('), \
    'node/hold.py asks _taken() in one place, in gone(), after the run was found to be one of `local`'
others = [str(p.relative_to(tree)) for p in sorted(tree.rglob('*.py')) if 'tests' not in p.relative_to(tree).parts and p.name != 'hold.py' and '_taken(' in p.read_text(errors='replace')]
assert not others, 'no other program asks hold._taken(): %s' % others
text = c2vtree.find('agent.py', tree).read_text().split('\n')
calls = [i for i, line in enumerate(text) if 'hold.gone(' in line]
assert len(calls) == 2 and all(text[i - 1].strip().startswith('if LOCAL:') for i in calls), 'node/agent.py asks hold.gone in two places, each behind `if LOCAL:`'
progs = [p for p in sorted(tree.rglob('*.py')) if 'tests' not in p.relative_to(tree).parts]
sched = Path(c2vtree.find('sched.py', tree)).resolve()
users = [(p.resolve(), p.read_text(errors='replace').count('hold.returns(')) for p in progs if 'hold.returns(' in p.read_text(errors='replace')]
assert users == [(sched, 1)], 'one program asks hold.returns(), once: %s' % users
SCHED = sched.read_text()
TOLD = SCHED.index('\ndef returned_told():')
TOLD = SCHED[TOLD:SCHED.index('\ndef ', TOLD + 5)]         # the function as it stands
assert 'hold.returns(' in TOLD and SCHED.count('returned_told') == 2, 'sched.py asks hold.returns() in returned_told(), and names that function where it is made and where it is called'
rows = SCHED.split('\n')
at = [i for i, line in enumerate(rows) if 'aside(returned_told)' in line]
assert len(at) == 1 and rows[at[0] - 1].strip().startswith('if hold.local_run(RUN):'), 'the one call of returned_told() stands behind the stamp of the run'
GUARD = compile(textwrap.dedent('\n'.join(rows[at[0] - 1:at[0] + 1])), 'sched.py (the call of returned_told)', 'exec')
if not LOCAL:
    called = []
    exec(GUARD, dict(hold=hold, RUN=run, aside=lambda f: f(), returned_told=lambda: called.append(1)))
    assert not called, 'a run without a stamp: the scheduler does not ask for the returns'
    print('A ok: a run without a stamp does not reach the count of returns (hold._taken, hold.returns); the stop and the taking back are as they were', flush=True)

    # ---- B. in a child of this test: a process, a fixture and a run folder of its own (tests/more/_port_PR2.py, child_of)
    P.child_of(__file__, tree, 'port_PR2_twice: part B ok (the child)')
    print('port_PR2_twice ok')
    sys.exit(0)

# ---- B. the stamp says local (the child: its run was made local by pool/mkrun.py above, before anything asked for its stamp)
print('B: the run of this child is ' + MADE, flush=True)
assert hold.local_run(run) and hold.RETURNS == 2

# 1. the worker stops and is killed after hold.gone()'s line, before requeue()
hand_out('one', 10)
k = claim('one')
task, t1 = stopped('one', 200, kill=True)
rows = lines('one')
assert len(rows) == 2 and 'why' not in rows[0] and (rows[1]['why'], rows[1]['again']) == ('worker gone', 1) and rows[1]['start'] == rows[0]['end'], rows
assert near(rows[1]['end'] - rows[1]['start'], 200 + 2) and near(rows[1]['end'], t1), rows[1]      # (a stopping worker gives its tasks 2 s to end)
assert not (run / 'q/todo/g_one.json').exists() and not (run / 'q/done/one.json').exists(), 'the task is in no queue and has no result'
print('B1 ok: killed after the line of hold.gone() and before requeue(): the line is there, the claim is still the dead worker\'s, the task is in no queue', flush=True)

# 2. 30 s later the next worker takes the claim back
task, now = taken_back('one', 30, 30)
rows = lines('one')
both = [r for r in rows if r.get('again')]
assert len(rows) == 3 and len(both) == 2, 'the record shows both lines: %s' % rows
assert [r['again'] for r in both] == [1, 1] and both[0]['start'] == both[1]['start'] == rows[0]['end'], 'two lines of one claim are one return: %s' % both
assert near(both[0]['end'], now - 30) and near(both[1]['end'], now), both
back = lib.read_json(run / 'q/todo/g_one.json')
assert back['returned'] == 1 and near(back['returned_s'], 232) and near(back['back'], now) and back['attempt'] == 1, back
life = time.time() - back['born']
moved = hold.shift(root, 'cmd', back['born'], run=run)
spans = sum(r['end'] - r['start'] for r in rows)
assert near(moved, life, 3) and spans - moved > 190, 'the two spans lie over each other and count once: the clock moved by %.1f s in a life of %.1f s; the lines sum to %.1f s' % (moved, life, spans)
assert near(lib._hard('one'), now + 600 + task['grace']), 'the scheduler holds it to its whole clock from now, not more: %+.0f s' % (lib._hard('one') - now)
k = claim('one')
assert near(k['deadline'], time.time() + 600) and k['returned'] == 1, 'it starts with its whole clock, once: %+.0f s' % (k['deadline'] - time.time())
assert k['shifted'] <= time.time() - k['born'] + 1, 'more was given back than the time since the task was born'
print('B2 ok: the next worker took it back: two lines with one `start` and `again: 1`, `returned: 1`, and the clock counts the time once', flush=True)

# 3. its worker goes a second time: it kept its second return
task, now = went('one', 100, 30)
last, back = lines('one')[-1], lib.read_json(run / 'q/todo/g_one.json')
assert last.get('again') == 2 and 'spent' not in last and back['returned'] == 2, 'the task keeps its second return: %s' % last
k = claim('one')
assert near(k['deadline'], time.time() + 600), 'the second time its worker went it has its whole clock: %+.0f s' % (k['deadline'] - time.time())
print('B3 ok: the second time its worker went the task came back with its whole clock (`again: 2`)', flush=True)

# 4. a third time: what was left
task, now = went('one', 100, 30)
last, back = lines('one')[-1], lib.read_json(run / 'q/todo/g_one.json')
assert 'again' not in last and near(last['spent'], 100) and back['returned'] == 2, (last, back)
k = claim('one')
assert near(k['deadline'], time.time() + 600 - 100), 'the third time it has what was left: %+.0f s' % (k['deadline'] - time.time())
P.leave(ag, 'one')
print('B4 ok: the third time it had what was left: two goings came back whole, not three', flush=True)

# 5. the same kill at a task's second return
hand_out('two', 10)
k = claim('two')
task, now = went('two', 100, 30)
assert lines('two')[-1]['again'] == 1
k = claim('two')
task, t1 = stopped('two', 150, kill=True)
task, now = taken_back('two', 30, 30)
both = [r for r in lines('two') if r.get('again') == 2]
back = lib.read_json(run / 'q/todo/g_two.json')
assert len(both) == 2 and both[0]['start'] == both[1]['start'] and not [r for r in lines('two') if 'spent' in r], 'both lines of the second going say `again: 2`: %s' % lines('two')
assert back['returned'] == 2, back
k = claim('two')
assert near(k['deadline'], time.time() + 600), 'the second going has its whole clock: %+.0f s' % (k['deadline'] - time.time())
task, now = went('two', 100, 30)
assert 'again' not in lines('two')[-1] and near(lines('two')[-1]['spent'], 100), lines('two')[-1]
P.leave(ag, 'two')
(run / 'q/todo/g_two.json').unlink(missing_ok=True)
print('B5 ok: the same at a second return: both lines say `again: 2`, the third going has what was left', flush=True)

# 6. what the delivery shows: four goings that came back whole, although six lines say `again`
rows = [r for r in lines() if r.get('again')]
goings = {}
for r in rows:
    goings[r['task'], r['start']] = max(goings.get((r['task'], r['start']), 0.0), r['end'] - r['start'])
assert len(rows) == 6 and len(goings) == 4, 'six lines with `again` for four goings: %s' % rows
got = hold.returns(run)
assert (got['tasks'], got['names'], got['returns'], got['most']) == (2, ['one', 'two'], 4, 2), 'four goings are four returns: %s' % got
assert near(got['seconds'], 232 + 130 + 130 + 182, 8) and near(got['seconds'], sum(goings.values()), 1), 'the seconds of the longer line of each going: %s (the six lines sum to %.0f s)' % (
    got['seconds'], sum(r['end'] - r['start'] for r in rows))
assert got['left'] == 2 and [(p['task'], p['times']) for p in got['past']] == [('one', 1), ('two', 1)] and all(near(p['spent_s'], 100) for p in got['past']), got
(run / 'film').mkdir(exist_ok=True)
word, facts = [], type('Deliver', (), dict(fact=staticmethod(lambda key, value: deliver.fact(key, value, where=run / 'film'))))
ns = dict(hold=hold, deliver=facts, log=word.append, RUN=run)
exec(compile(TOLD, 'sched.py (returned_told)', 'exec'), ns)
called = []
exec(GUARD, dict(hold=hold, RUN=run, aside=lambda f: (called.append(1), f()), returned_told=ns['returned_told']))
r = deliver.read(run / 'film')
assert called == [1] and r['returned'] == got and r['lacks'] == {}, r
assert len(word) == 1 and word[0].startswith('2 task(s) of this scene were started again with their whole clock') and '(4 return(s), %.0f s given back)' % got['seconds'] in word[0], word
print('B6 ok: the delivery says 2 tasks, 4 returns, %.0f s given back: each going once, with the seconds of its longer line (the six lines sum to %.0f s)' % (
    got['seconds'], sum(r['end'] - r['start'] for r in rows)), flush=True)

# 7. the same kill at a task that is past its two returns: two lines with `spent` for one going
hand_out('three', 10)
k = claim('three')
task, now = went('three', 100, 30)
k = claim('three')
task, now = went('three', 100, 30)
assert [r.get('again') for r in lines('three') if r.get('why')] == [1, 2], lines('three')
k = claim('three')
task, t1 = stopped('three', 150, kill=True)
task, now = taken_back('three', 30, 30)
rows = [r for r in lines('three') if 'spent' in r]
assert len(rows) == 2 and not [r for r in rows if r.get('again')] and lines('three')[-2:] == rows, 'the record shows both lines of the third going: %s' % lines('three')
assert near(rows[0]['end'] - rows[0]['start'], 0, 1) and near(rows[1]['end'] - rows[1]['start'], 30) and near(rows[0]['spent'], 152) and near(rows[1]['spent'], 152), rows
assert near(rows[1]['start'], rows[0]['end'], 2) and rows[1]['end'] > rows[0]['end'], 'the later line begins where the stopping worker wrote its own: %s' % rows
back = lib.read_json(run / 'q/todo/g_three.json')
assert back['returned'] == 2, back
k = claim('three')
assert near(k['deadline'], time.time() + 600 - 152), 'its clock holds it to what was left, once: %+.0f s' % (k['deadline'] - time.time())
got = hold.returns(run)
three = [p for p in got['past'] if p['task'] == 'three']
assert len(three) == 1 and three[0]['times'] == 1, 'one going past the returns is one time, although two lines say it: %s' % three
assert near(three[0]['given_s'], 30) and near(three[0]['spent_s'], 152), 'with the numbers of its longer line: %s (the two lines sum to %.0f s worked)' % (three, sum(r['spent'] for r in rows))
assert (got['tasks'], got['returns'], got['left']) == (3, 6, 3), got
once, twice = three[0]['spent_s'], sum(r['spent'] for r in rows)
task, now = went('three', 100, 30)                  # a fourth going, not killed
rows = [r for r in lines('three') if 'spent' in r]
got = hold.returns(run)
three = [p for p in got['past'] if p['task'] == 'three']
assert len(rows) == 3 and three[0]['times'] == 2 and near(three[0]['given_s'], 60) and near(three[0]['spent_s'], 252), 'a going after another claim is a going of its own: %s' % three
assert (got['tasks'], got['returns'], got['left']) == (3, 6, 4), got
P.leave(ag, 'three')
(run / 'q/todo/g_three.json').unlink(missing_ok=True)
del word[:]
exec(GUARD, dict(hold=hold, RUN=run, aside=lambda f: f(), returned_told=ns['returned_told']))
r = deliver.read(run / 'film')
assert r['returned'] == got and r['lacks'] == {}, r
assert len(word) == 1 and '4 time(s) a task came back with only the time it had left' in word[0] \
    and 'three (%.0f s it had worked were not given back)' % three[0]['spent_s'] in word[0], word
print('B7 ok: a task past its two returns, killed in the same way: two lines with `spent` are one going in the delivery (`times` 1, %.0f s worked; '
      'the two lines sum to %.0f s); a fourth going is a going of its own (`times` 2)' % (once, twice), flush=True)


# 8. The taker itself dies. Probe the locks without blocking on our own writer.
def interrupt_recovery(call, take, journal, after=False):
    real = ag['requeue']

    def killed(*a, **kw):
        if after:
            queued = real(*a, **kw)
            assert queued
        for path in (take, journal):
            with path.open() as other:
                try:
                    fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    continue
                raise AssertionError('takeover released %s too early' % path)
        raise Killed()

    ag['requeue'] = killed
    try:
        call()
    except Killed:
        pass
    else:
        raise AssertionError('the takeover never reached requeue')
    finally:
        ag['requeue'] = real


for state in ('todo', 'run', 'done', 'replaced', 'truncated'):
    name = 'interrupted_' + state
    base = 'g_%s.json' % name
    todo = run / 'q/todo' / base
    take = run / 'q/run' / ('.take.%s.%s' % (ME, base))
    journal = run / 'tasks' / (name + '.json')
    done = run / 'q/done' / (name + '.json')
    before = hold.returns(run)['returns']
    hand_out(name, 10)
    claim(name)
    interrupt_recovery(lambda: went(name, 100, 30), take, journal)
    assert take.exists() and lib._queued(name) and not todo.exists() and not done.exists()
    old = lib.read_json(take)
    with ag['owned_claim'](dict(run=run, task=old, file=base + '@' + DEAD, claim_stat=take.stat())) as owned:
        assert not owned, 'the old writer still owns the renamed claim'
    lib.submit(name, Path(old['dir']), kind='cmd', cmd=old['cmd'])
    assert not todo.exists(), 'replay replaced a pending takeover'
    if state == 'done':
        lib.finish_lost(name, time.time())
        keep = done
    elif state == 'replaced':
        write(journal, dict(lib.read_json(journal), born=time.time()))
        keep = journal
    else:
        write(run / 'q/agents' / (ME + '.json'), dict(t=time.time()))  # our own heartbeat must not strand an abandoned take
        if state == 'run':                               # an old takeover by a node whose name contains dots
            take = take.rename(take.with_name('.take.other.node.7.' + base))
            hb = run / 'q/agents/other.node.7.json'
            write(hb, dict(t=time.time()))
            waiting = lines(name)
            ag['orphans']()
            assert take.exists() and not todo.exists() and lines(name) == waiting
            hb.unlink()
        interrupt_recovery(ag['orphans'], take, journal, after=True)
        back = lib.read_json(todo)
        assert take.exists() and (back['attempt'], back['returned']) == (1, 1), back
        assert near(back['returned_s'], lines(name)[-1]['end'] - lines(name)[0]['end'], 1), back
        assert hold.returns(run)['returns'] == before + 1, lines(name)
        prior = take.stat()
        if state == 'truncated':
            todo.write_bytes(b'{"name":')
            ag['orphans']()
            back = lib.read_json(todo)
            assert not take.exists() and back and (back['attempt'], back['returned']) == (1, 1), back
            assert hold.returns(run)['returns'] == before + 1, lines(name)
        keep = todo
        if state == 'run':
            successor = claim(name)
            assert near(successor['deadline'], time.time() + 600) and successor['attempt'] == 1
            keep = run / 'q/run' / (base + '@' + ME)
        with ag['owned_claim'](dict(run=run, task=old, file=take.name, claim_stat=prior)) as owned:
            assert not owned, 'a stale taker could still publish over the successor'
    snapshot, identity, rows = keep.read_bytes(), keep.stat(), lines(name)
    for _ in range(2):
        fresh()
        ag['orphans']()
        assert not take.exists() and os.path.samestat(identity, keep.stat()) and keep.read_bytes() == snapshot
        assert todo.exists() == (state in ('todo', 'truncated')) and done.exists() == (state == 'done') and lines(name) == rows
    if state == 'replaced':
        assert not lib._queued(name), 'a stale takeover still blocks replay'
        lib.submit(name, Path(old['dir']), kind='cmd', cmd=old['cmd'])
        assert lib.read_json(todo) == lib.read_json(journal)
    P.leave(ag, name)
    todo.unlink(missing_ok=True)
print('B8 ok: interrupted takeovers survive replay and never charge or replace a successor on repeated sweeps', flush=True)

# A corrupted dead claim must not strand replay or be discarded on a live node.
for name, payload in [('empty', b''), ('partial', b'{"name":')]:
    task = hand_out(name, 10)
    base = 'g_%s.json' % name
    todo = run / 'q/todo' / base
    stale = run / 'q/run' / (base + '@' + DEAD if not payload else '.take.' + DEAD + '.' + base)
    todo.rename(stale)
    stale.write_bytes(payload)
    now = time.time()
    os.utime(stale, (now - 60, now - 60))
    beat = run / 'q/agents' / (DEAD + '.json')
    write(beat, dict(t=now))
    ag['orphans']()
    assert stale.exists() and lib._queued(name)
    write(beat, dict(t=now - 60))
    for _ in range(2):
        ag['orphans']()
    assert not stale.exists() and not lib._queued(name)
    preserved, = (run / 'q').glob('.damaged.*.' + stale.name)
    assert preserved.read_bytes() == payload
    for _ in range(2):
        lib.submit(name, Path(task['dir']), kind='cmd', cmd=task['cmd'])
        assert lib.read_json(todo) == task
    todo.unlink()
print('B9 ok: a damaged dead claim is preserved and replay uses its journal', flush=True)

# ---- C. what one hold.gone() costs on this disk
for n in (10, 5000):
    r2 = root / ('timing%d' % n)
    r2.mkdir()
    P.made_local(tree, r2)                          # (a run of this pool, made by pool/mkrun.py as the run above)
    now = time.time()
    t = dict(name='x', kind='cmd', born=now - 300, deadline=now + 300, hard=now + 345, minutes=10, grace=45)
    rows = [dict(task='other%d' % i, kind='cmd', born=now - 400, start=now - 400, end=now - 399) for i in range(n)]
    rows.append(dict(task='x', kind='cmd', born=t['born'], start=t['born'], end=now - 200))
    (r2 / 'queued.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    took = []
    for i in range(30):
        t0 = time.perf_counter()
        hold.gone(r2, t, None, time.time())
        took.append(time.perf_counter() - t0)
    assert len((r2 / 'queued.jsonl').read_text().splitlines()) == n + 31
    print('C: one hold.gone() with %d lines in RUN/queued.jsonl: median %.2f ms, longest %.2f ms (30 calls, the disk of this test)' % (
        n + 1, 1000 * statistics.median(took), 1000 * max(took)), flush=True)
print('port_PR2_twice: part B ok (the child)')
