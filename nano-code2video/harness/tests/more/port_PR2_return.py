# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A task whose worker went, on the backend `local` (node/hold.py gone(), the two calls in node/agent.py).

One machine has one worker. When it goes (a stop, a kill, a restart of the machine) a task it held comes back to
the queue, and it starts over: a new work folder from its inputs, a new conversation. So

A. A run without a stamp (every run of a cluster): gone() gives the task back as it is and writes nothing, and
   both calls in node/agent.py stand behind `if LOCAL:`.
B. A run made by `local`:
   1. a session with 6 minutes (the sound's case) that had worked 200 s when its worker went, and whose claim
      was taken back 30 s later, comes back with its WHOLE clock although only 130 s of it were left: one line of
      RUN/queued.jsonl from its claim to the requeue, with `again: 1`; the task carries `returned` and
      `returned_s`. A second time the same (`again: 2`). The third time the rule of every backend holds: only the
      time without a worker is given back, and with less than 240 s left the session is written off. That loss
      says so: its line has `spent` (the 200 s it had worked, not given back), and the worker's log has one line.
   2. a code task: two returns with its whole clock, the third with what is left plus the gap, and it runs on.
   3. the alternative as one constant (RETURNS = 0): a new worker after 30 s; the clock of the task moves by the
      whole gap and by nothing else, once, also when a hold on its account covers part of the gap.
   4. the worker stops itself (the lines of its stop in node/agent.py, no gap): the whole clock while the task has
      returns left; after that nothing is given back, and a line with an empty span and `spent` says so.
   5. a span that is still open at a claim (a hold; on the join a break, rule B) is counted up to the claim and
      not again when it closes.
   6. returns() counts what happened; the scheduler's last word (sched.returned_told) puts it into the delivery as
      a fact that is no loss, with the tasks that came back with only the time they had left, and says it in
      one line of the log.

How the local run of this test is made: part B is a CHILD of this test (`python3 THIS TREE local`;
tests/more/_port_PR2.py, child_of): a process, a fixture and a run folder of its own. There pool/mkrun.py itself
makes the run (made_local), under the site file of a local machine, before anything asks for its stamp, and the
run is registered in POOL/runs.txt after it is made (`mkrun.py --hold`: the one who made the run appends it).
Part A is the parent: the fixture's folder as a run without a stamp, registered. (Until this commit part B made
the SAME folder local and the name was taken out of runs.txt for mkrun.py: a road no real run takes on a tree
whose mkrun.py makes no run under a name its pool has had.) The stamp is mkrun's where this tree's mkrun
writes one, else siteconf.stamp() of the config mkrun wrote; the test writes no key into the config. Which of the
two it is is ASSERTED by the helper (stamp_by: where this tree's mkrun.py names the stamp it writes, the test
lays none); the line "B: the run of this child ..." says it."""
import json
import os
import re
import sys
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


def fresh():
    hold._cache.clear()


def lines(name=None):
    try:
        rows = [json.loads(x) for x in (run / 'queued.jsonl').read_text().splitlines()]
    except OSError:
        return None
    return [r for r in rows if name is None or r['task'] == name]


def hand_out(name, minutes, kind='cmd'):
    """A task in the journal and in the queue; kind codex: a model session with these minutes."""
    lib.code_task(name, [], 'true', ngpu=1, minutes=minutes)
    t = dict(lib.read_json(run / 'tasks' / (name + '.json')), kind=kind)
    for p in (run / 'tasks' / (name + '.json'), run / 'q/todo' / ('g_%s.json' % name)):
        write(p, t)
    lib.C.SUB[name] = t
    return t


WAITED = [0.0]                                         # the longest time a claim of this test took


def claim(name):
    """The node claims the task. A session that asks for one GPU is left for 6 s to a node whose GPU holds sessions
    already (node/agent.py pick(), `age < 6`, the rule of every backend, counted from the time of its file in
    q/todo), and its start may wait for a slot (0.7 s): so the test asks for 12 s. (With 6 s of tries it passed
    only where the calls themselves are slow, on the shared file system, and failed on a node's own disk.)"""
    t0 = time.time()
    for i in range(24):
        fresh()
        ag['taken'].clear()
        ag['claim']()
        got = [t for t, g in ag['taken'] if t['name'] == name]
        if got:
            WAITED[0] = max(WAITED[0], time.time() - t0)
            return got[0]
        time.sleep(0.5)
    raise AssertionError('the node did not take %s in %.1f s: %s' % (name, time.time() - t0, os.listdir(run / 'q/todo')))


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
    rows = [dict(r, born=r['born'] - by, start=r['start'] - by, end=r['end'] - by) if r['task'] == name else r for r in lines()]
    (run / 'queued.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    for key, r in ag['running'].items():
        if key[1] == name:
            r['task'] = task
    fresh()
    return task


def went(name, ran, gap):
    """As if another worker had claimed the task `ran + gap` seconds ago, had worked on it for `ran` seconds and had
    given its last sign of life `gap` seconds ago; then this node looks for the tasks of workers that are gone."""
    task = aged(name, ran + gap)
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


def stopped(name, ran):
    """As if this node had claimed the task `ran` seconds ago; then the node stops: the lines of its stop are run as
    they stand in node/agent.py."""
    task = aged(name, ran)
    assert [key[1] for key in ag['running']] == [name], 'only this task is running: %s' % list(ag['running'])
    now = time.time()
    P.stops(ag)
    assert not (run / 'q/run' / ('g_%s.json@%s' % (name, ME))).exists()
    P.leave(ag, name)
    return task, now


def told(name):
    """The lines of the worker's log on a return of this task, and the log is emptied."""
    got = [s for s in said if s.startswith('returned ' + name + ' ')]
    said.clear()
    return got


ag = P.agent(tree, root)
ag['DEAD_AFTER'] = 20.0                             # (a worker counts as gone after 120 s; the gaps of this test are 30 s)
said = []
ag['log'] = lambda *a: said.append(' '.join(str(x) for x in a))
assert ag['LOCAL'] and ag['GPUS'] == [0]

if not LOCAL:
    # ---- A. no stamp
    assert not hold.local_run(run)
    # Since the commit of the binding a LOCAL worker never takes a task of a run without a stamp (node/agent.py
    # local_refused(); its rows are part B of port_PR2_bound). So part A holds the rules of node/hold.py, and the
    # worker's own lines behind hold.local_run(), on a state the programs no longer reach: the refusal is set aside
    # by name, and every line of part A asks what it asked before. (Part B is a process of its own: there the
    # refusal is in force as the worker has it.)
    # The state the programs DO reach, a cluster's worker and a run without a stamp, is held by port_PR2_default:
    # row 1 (a whole scene: the delivery has no key `returned`, no record and no task has `returned` or
    # `returned_s`) and rows 2 and 3 (a worker that went, a worker that stops: hold.gone is not called, the task is
    # back as the reference puts it, no line of RUN/queued.jsonl).
    refusal, ag['local_refused'] = ag['local_refused'], lambda r, said=None: False
    t = hand_out('plain', 6)
    k = claim('plain')
    assert hold.gone(run, k, time.time() - 30, time.time()) is k and lines() is None, 'a run without a stamp: nothing is given back and nothing is written'
    assert hold.returns(run) == dict(tasks=0, names=[], returns=0, seconds=0.0, left=0, past=[], most=hold.RETURNS)
    P.leave(ag, 'plain')
    text = c2vtree.find('agent.py', tree).read_text().split('\n')
    calls = [i for i, line in enumerate(text) if 'hold.gone(' in line]
    assert len(calls) == 2 and all(text[i - 1].strip().startswith('if LOCAL:') for i in calls), 'node/agent.py asks hold.gone in two places, each behind `if LOCAL:`'
    print('A ok: a run without a stamp is as it was', flush=True)

    # ---- B. in a child of this test: a process, a fixture and a run folder of its own (tests/more/_port_PR2.py, child_of)
    P.child_of(__file__, tree, 'port_PR2_return: part B ok (the child)')
    print('port_PR2_return ok')
    sys.exit(0)

# ---- B. the stamp says local (the child: its run was made local by pool/mkrun.py above, before anything asked for its stamp)
print('B: the run of this child is ' + MADE, flush=True)
assert hold.local_run(run) and hold.RETURNS == 2

# 1. the sound's case: a session with 6 minutes
hand_out('snd', 6, kind='codex')
k = claim('snd')
assert 'returned' not in k and len(lines('snd')) == 1
for n, ran in ((1, 200), (2, 300)):
    task, now = went('snd', ran, 30)
    assert not (run / 'q/done/snd.json').exists(), 'a session with %d s of its 360 s left was written off: %s' % (360 - ran - 30, lib.read_json(run / 'q/done/snd.json'))
    back = lib.read_json(run / 'q/todo/g_snd.json')
    last = lines('snd')[-1]
    assert (last['why'], last['again']) == ('worker gone', n) and near(last['start'], now - ran - 30) and near(last['end'], now) and last['born'] == task['born'], last
    assert back['returned'] == n and near(back['returned_s'], sum(r['end'] - r['start'] for r in lines('snd') if r.get('again'))) and near(back['back'], now) and back['attempt'] == n, back
    assert near(lib._hard('snd'), now + 360 + task['grace']), 'the scheduler holds it to its whole clock from now: %+.0f s' % (lib._hard('snd') - now)
    line = told('snd')
    assert len(line) == 1 and 'with its whole clock, %d of at most 2 times' % n in line[0], line
    k = claim('snd')
    assert near(k['deadline'], time.time() + 360) and k['returned'] == n, 'it starts with its whole clock: %+.0f s' % (k['deadline'] - time.time())
    assert near(k['waited_s'], time.time() - k['born']), 'all of its time so far was waiting or work that it does over: %s' % k
    assert k['shifted'] <= time.time() - k['born'] + 1, 'more was given back than the time since the task was born'
said.clear()
task, now = went('snd', 200, 30)                    # the third time: what is left (360 - 230 s) and the 30 s without a worker
last = lines('snd')[-1]
assert last['why'] == 'worker gone' and 'again' not in last and near(last['start'], now - 30) and near(last['end'], now) and near(last['spent'], 200), last
line = told('snd')
assert len(line) == 1 and 'with the time it had left' in line[0] and '2 times at most' in line[0] and 'it had worked are not' in line[0], line
rec = lib.read_json(run / 'q/done/snd.json')
assert rec['lost'] and rec['rc'] == -15 and 'too little time left to restart' in rec['error'] and not (run / 'q/todo/g_snd.json').exists(), rec
got = hold.returns(run)
assert (got['tasks'], got['names'], got['returns'], got['left'], got['most']) == (1, ['snd'], 2, 1, 2) and near(got['seconds'], 230 + 330), got
assert len(got['past']) == 1 and (got['past'][0]['task'], got['past'][0]['times']) == ('snd', 1) and near(got['past'][0]['given_s'], 30) and near(got['past'][0]['spent_s'], 200), got
print('B1 ok: a session whose worker went came back twice with its whole clock; the third time it had what was left, and the record and the log say so', flush=True)

# 2. a code task with 10 minutes
hand_out('ren', 10)
k = claim('ren')
for n in (1, 2):
    task, now = went('ren', 100, 30)
    back = lib.read_json(run / 'q/todo/g_ren.json')
    assert back['returned'] == n and lines('ren')[-1]['again'] == n
    k = claim('ren')
    assert near(k['deadline'], time.time() + 600), k['deadline'] - time.time()
task, now = went('ren', 100, 30)
back = lib.read_json(run / 'q/todo/g_ren.json')
assert back['returned'] == 2 and 'again' not in lines('ren')[-1] and near(lines('ren')[-1]['spent'], 100) and not (run / 'q/done/ren.json').exists(), (back, lines('ren')[-1])
assert [p['task'] for p in hold.returns(run)['past']] == ['ren', 'snd']
k = claim('ren')
assert near(k['deadline'], time.time() + 600 - 100), 'the third time it has what was left, and the 30 s without a worker are not gone from it: %+.0f s' % (k['deadline'] - time.time())
P.leave(ag, 'ren')
print('B2 ok: a code task the same; after two returns it goes on with what is left', flush=True)

# 3. RETURNS = 0: only the time without a worker, the whole gap, once
hold.RETURNS = 0
hand_out('gap', 10, kind='codex')
k = claim('gap')
task, now = went('gap', 60, 30)
first, last = lines('gap')[0], lines('gap')[-1]
q0 = first['end'] - first['start']                  # its wait in the queue before its first start (agent.pick leaves a session up to 6 s for a GPU that holds sessions)
assert 'again' not in last and near(last['start'], now - 30, 2) and near(last['end'], now, 2) and near(last['spent'], 60, 3), last
back = lib.read_json(run / 'q/todo/g_gap.json')
assert 'returned' not in back and back['deadline'] == task['deadline'], back
since = lambda: time.time() - back['back']          # ... and it waits in the queue again from its requeue on
moved = hold.shift(root, 'codex', task['born'], run=run)
assert near(moved, q0 + 30 + since(), 3), 'its two waits in the queue and the gap, nothing else: %.1f (the first wait %.1f s)' % (moved, q0)
(root / 'holds').mkdir(exist_ok=True)               # a hold on its account covers 20 s of the gap and 10 s before it
held = root / 'holds' / ('codex-%d-%d.json' % (now - 40, now - 10))
held.write_text('{}')
fresh()
moved = hold.shift(root, 'codex', task['born'], run=run)
assert near(moved, q0 + 40 + since(), 3), 'time that is a hold and the gap counts once: %.1f (the first wait %.1f s)' % (moved, q0)
held.unlink()
k = claim('gap')
assert near(k['shifted'], q0 + 30 + time.time() - now, 3), 'the clock moved by the gap and by its waits in the queue: %.1f (the first wait %.1f s)' % (k['shifted'], q0)
assert near(k['deadline'] - task['deadline'], k['shifted'] - float(task.get('shifted') or 0), 1), 'its deadline moved by what was added since its first claim: %+.1f s' % (k['deadline'] - task['deadline'])
P.leave(ag, 'gap')
hold.RETURNS = 2
print('B3 ok: with RETURNS 0 the clock moves by the gap between the last sign of life and the requeue, once', flush=True)

# 4. the worker stops itself
hand_out('stop', 10)
k = claim('stop')
said.clear()
for n, ran in ((1, 400), (2, 100)):
    task, now = stopped('stop', ran)
    back, last = lib.read_json(run / 'q/todo/g_stop.json'), lines('stop')[-1]
    assert back['returned'] == n and last['again'] == n and near(last['end'] - last['start'], ran + 2), (back, last)      # (a stopping worker gives its tasks 2 s to end)
    assert near(back['returned_s'], sum(r['end'] - r['start'] for r in lines('stop') if r.get('again')), 1), back
    line = told('stop')
    assert len(line) == 1 and 'with its whole clock, %d of at most 2 times' % n in line[0], line
    k = claim('stop')
    assert near(k['deadline'], time.time() + 600), k['deadline'] - time.time()
task, now = stopped('stop', 100)                    # past its two returns: no time was without a worker, nothing is given back
back, last = lib.read_json(run / 'q/todo/g_stop.json'), lines('stop')[-1]
assert back['returned'] == 2 and 'again' not in last and last['start'] == last['end'] and near(last['end'], now, 4) and near(last['spent'], 100), (back, last)
line = told('stop')
assert len(line) == 1 and 'with the time it had left' in line[0] and ' 0 s without a worker given back' in line[0], line
k = claim('stop')
assert near(k['deadline'], time.time() + 600 - 100), 'it goes on with what was left: %+.0f s' % (k['deadline'] - time.time())
P.leave(ag, 'stop')
(run / 'q/todo/g_stop.json').unlink(missing_ok=True)
print('B4 ok: a worker that stops sends its task back with its whole clock, twice at most; after that it says what was not given back', flush=True)

# 5. a span that is open at the claim
now = float(int(time.time()))
write(root / 'hold.codex', dict(start=now - 50, why='the test', by='test'))
s = dict(name='open', kind='codex', ngpu=1, question='q', dir=str(run / 's' / 'open'), born=now - 100, deadline=now + 200, hard=now + 275, minutes=5, grace=75)
write(run / 'q/todo/g_open.json', s)
fresh()
c = hold.claim_clock(root, dict(s), run, now)
assert near(c['shifted'], time.time() - s['born'], 2) and near(c['deadline'], s['deadline'] + c['shifted'], 1), c      # it waited in the queue all its life: the hold adds nothing
(run / 'q/todo/g_open.json').unlink()
(run / 'queued.jsonl').write_text((run / 'queued.jsonl').read_text() + json.dumps(dict(task='open', kind='codex', born=s['born'], start=s['born'], end=now - 60)) + '\n')
fresh()                                             # ... now as if it had sat in the queue for 40 s only, and the hold had opened 10 s later
c = hold.claim_clock(root, dict(s), run, now)
at = time.time()
assert near(c['shifted'], 40 + at - (now - 50), 2), 'the open span counts up to the claim: %s' % c['shifted']
(root / 'hold.codex').unlink()
closed = root / 'holds' / ('codex-%d-%d.json' % (now - 50, int(at) + 1))
closed.write_text('{}')
fresh()
again = hold.claim_clock(root, dict(c), run, time.time())
assert again == c, 'the span closed a moment after the claim: nothing is added again'
closed.unlink()
(root / 'holds' / ('codex-%d-%d.json' % (now - 50, int(at) + 6))).write_text('{}')
fresh()
again = hold.claim_clock(root, dict(c), run, time.time())
assert near(again['shifted'] - c['shifted'], 6, 2) and near(again['deadline'] - c['deadline'], 6, 2), 'only the seconds after the claim are added when it closes later: %+.1f' % (again['shifted'] - c['shifted'])
assert again['shifted'] <= time.time() + 6 - s['born'] + 1
print('B5 ok: a span that is open at a claim counts up to the claim, and not again when it closes', flush=True)

# 6. the scheduler's last word: the delivery keeps it as a fact, not as a loss, and the log says it once
got = hold.returns(run)
assert (got['tasks'], got['names'], got['returns'], got['left']) == (3, ['ren', 'snd', 'stop'], 6, 4), got
assert [(p['task'], p['times']) for p in got['past']] == [('gap', 1), ('ren', 1), ('snd', 1), ('stop', 1)], got
(run / 'film').mkdir(exist_ok=True)
text = c2vtree.find('sched.py', tree).read_text()
a = text.index('def returned_told():')
word, facts = [], type('Deliver', (), dict(fact=staticmethod(lambda key, value: deliver.fact(key, value, where=run / 'film'))))
ns = dict(hold=hold, deliver=facts, log=word.append, RUN=run)
exec(compile(text[a:text.index('\ndef ', a + 5)], 'sched.py (returned_told)', 'exec'), ns)
ns['returned_told']()
r = deliver.read(run / 'film')
assert r['returned'] == got and r['lacks'] == {} and r['tasks'] == {}, r
assert len(word) == 1 and word[0].startswith('3 task(s) of this scene were started again with their whole clock') and '4 time(s) a task came back with only the time it had left' in word[0], word
m = re.search(r'snd \((\d+) s it had worked were not given back\)', word[0])
assert m and near(int(m[1]), 200), word
print('the longest claim of this test took %.1f s (a session on an empty GPU waits 6 s for a node that holds sessions: the rule of every backend)' % WAITED[0])
print('port_PR2_return: part B ok (the child)')
