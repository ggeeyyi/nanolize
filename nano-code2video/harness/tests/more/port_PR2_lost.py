# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A task that was sent back after its worker went and was then NOT started again: it is not counted as started
again (node/hold.py lost() and returns(), the two calls in node/agent.py, the scheduler's last word on the returned
tasks in sched.py, `job list` of pool/local.py).

On one local machine a task whose worker went is sent back with its whole clock (node/hold.py gone()). The worker
then puts it into the queue only when enough of its time is left for a start (node/agent.py requeue(): 240 s for
a session, 45 s for a code task, the rule of every backend), and records it lost when less is left. A session
whose whole clock is those 240 s has, when it is sent back, 240 s less the moment between the two calls: it is
not started again. gone() has written its line by then, and three places count such lines: hold.returns() for the
scene's last word and the delivery's `returned`, and `job list` (the end of `status`).

B. (first, in a child: a run made local by pool/mkrun.py itself, tests/more/_port_PR2.py) four histories, each
   made by the worker's own lines (orphans(), the lines of its stop) on the files of a run:
   1. the loss is the only thing that happened: a session with 4 minutes, its worker gone 3 s into it;
   2. one task was started again and one was not: a session with 8 minutes and one with 4;
   3. a task that was started again twice and was lost at its third going, with only the time it had left;
   4. the worker's own stop: a session with 4 minutes that was running when the worker stopped.
   Of each: WHAT WAS DECIDED is as it always was (the worker's lines `returned ...` then `lost ...` or `requeued
   ...`, the record with rc -15 and `lost`, the lines of RUN/queued.jsonl; printed as lines `DECISION`, without a
   number that changes from run to run, so that the lines of two trees can be laid side by side), and WHAT IS
   COUNTED is what happened, in all three places: a task that was not started again is in none of `tasks`,
   `names`, `returns` and `seconds`, it is named under `lost` with the clock it was sent back with, the last word
   says it in a sentence of its own (also when nothing else happened), and `job list` counts it apart. What is
   counted wrongly is gathered and said at the end, the count beside what became of the task.
   5. what reads RUN/queued.jsonl to decide (the claim a task is held by and its returns so far, the waits of the
      queue) gives the same with the worker's file of the lost goings and without it, and no line of another kind
      stands in RUN/queued.jsonl.
A. (then the parent) a run without a stamp, as every run of a cluster: hold.lost() writes nothing and returns()
   is what it was, without a key `lost`; a worker whose site is not one local machine does not reach hold.lost()
   at either call although its requeue() recorded the task lost (a code task with a few seconds of its time left).
C. from files alone: the lines of a run made before the worker wrote its file read as they read (the same keys,
   no `lost`); the same lines with the worker's line for one of the four tasks: three are counted, with their
   seconds, and the fourth is named apart."""
import json
import os
import re
import subprocess
import sys
import tempfile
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

lib.pace = lambda: None
machine.write(root, P.facts(1, sessions=4, seats_per_gpu=4))
if LOCAL:                                           # the child: its run is a run of one local machine from its first moment, as pool/mkrun.py makes one
    MADE = P.made_local(tree, run, pinned=True)
(root / 'runs.txt').write_text(str(run) + '\n')     # registered (the child's run: once it is made, as after `mkrun.py --hold`)
near = lambda a, b, by=6: abs(a - b) < by
ME, DEAD = 'nodeA-101', 'nodeB-7'
MARKS = 'returned_lost.jsonl'                       # the worker's file of the goings after which a task was not started again
KEYS = {'tasks', 'names', 'returns', 'seconds', 'left', 'past', 'most'}
NOT_AGAIN = 'went back to the queue after their worker went and were NOT started again'


def fresh():
    hold._cache.clear()


def lines(name=None):
    try:
        rows = [json.loads(x) for x in (run / 'queued.jsonl').read_text().splitlines()]
    except OSError:
        return None
    return [r for r in rows if name is None or r['task'] == name]


def marks():
    try:
        return [json.loads(x) for x in (run / MARKS).read_text().splitlines()]
    except OSError:
        return []


def hand_out(name, minutes, kind='cmd'):
    """A task in the journal and in the queue; kind codex: a model session with these minutes."""
    lib.code_task(name, [], 'true', ngpu=1, minutes=minutes)
    t = dict(lib.read_json(run / 'tasks' / (name + '.json')), kind=kind)
    for p in (run / 'tasks' / (name + '.json'), run / 'q/todo' / ('g_%s.json' % name)):
        write(p, t)
    lib.C.SUB[name] = t
    return t


def claim(name):
    """The node claims the task (a session that asks for one GPU may be left for 6 s to a node whose GPU holds
    sessions already, and its start may wait for a slot: the test asks for 12 s)."""
    t0 = time.time()
    for i in range(24):
        fresh()
        ag['taken'].clear()
        ag['claim']()
        got = [t for t, g in ag['taken'] if t['name'] == name]
        if got:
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
    if lines() is not None:                         # (a run without a stamp has no such file, and none is made for it here)
        rows = [dict(r, born=r['born'] - by, start=r['start'] - by, end=r['end'] - by) if r['task'] == name else r for r in lines()]
        (run / 'queued.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    for key, r in ag['running'].items():
        if key[1] == name:
            r['task'] = task
    fresh()
    return task


def went(name, ran, gap):
    """As if another worker had claimed the task `ran + gap` seconds ago, had worked on it for `ran` seconds and had
    given its last sign of life `gap` seconds ago; then this node looks for the tasks of workers that are gone
    (orphans(), as it stands in node/agent.py)."""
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


def decided(row, name):
    """What the worker decided of this task at its last going, in words without a number that changes from run to
    run: its own lines, the record, the queue, the lines of RUN/queued.jsonl. Printed, and returned as (the worker's
    lines, lost or not)."""
    mine = [re.sub(r'\d+(\.\d+)? s\b', 'N s', s) for s in said if s.split(' ')[:2] in (['returned', name], ['lost', name], ['requeued', name])]
    said.clear()
    rec = lib.read_json(run / 'q/done' / (name + '.json')) if (run / 'q/done' / (name + '.json')).exists() else None
    back = (run / 'q/todo' / ('g_%s.json' % name)).exists()
    kinds = ['again %d' % r['again'] if r.get('again') else 'spent' if 'spent' in r else 'gone' if r.get('why') else 'claim' for r in lines(name)]
    print('DECISION %s %s: the worker said: %s; its record: %s; in the queue again: %s; its lines of RUN/queued.jsonl: %s' % (
        row, name, ' | '.join(mine) or '-', 'none' if rec is None else 'rc %s, lost %s, %s' % (rec.get('rc'), rec.get('lost'), str(rec.get('error'))[-40:]),
        back, ', '.join(kinds)), flush=True)
    return mine, bool(rec and rec.get('lost')), back


TOLD = c2vtree.find('sched.py', tree).read_text()
TOLD = TOLD[TOLD.index('def returned_told():'):]
TOLD = compile(TOLD[:TOLD.index('\ndef ', 5)], 'sched.py (the last word on the returned tasks, as it stands)', 'exec')


def last_word():
    """The scheduler's last word on the returned tasks, run as it stands in sched.py: (the lines of the log, the
    delivery's record after it)."""
    (run / 'film').mkdir(exist_ok=True)
    deliver.fact('returned', None, where=run / 'film')
    word, facts = [], type('Deliver', (), dict(fact=staticmethod(lambda key, value: deliver.fact(key, value, where=run / 'film'))))
    ns = dict(hold=hold, deliver=facts, log=word.append, RUN=run)
    exec(TOLD, ns)
    ns['returned_told']()
    return word, deliver.read(run / 'film')


def job_list():
    """The lines of `supply.py POOL job list` (the end of `tools/launch.sh POOL status`)."""
    p = subprocess.run([sys.executable, '-B', str(tree / 'pool' / 'supply.py'), str(root), 'job', 'list'], capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, '`job list` of the pool ended with %d: %s' % (p.returncode, (p.stdout + p.stderr)[-2000:])
    return p.stdout.splitlines()


WRONG = []                                          # what is counted otherwise than it happened: said at the end, all of it


def counted(row, again, not_again, left=()):
    """After a history: the three places that count, against what happened so far in this run. again: {task: how
    many times it was started again with its whole clock}; not_again: [(task, 'whole' or 'left')] of the goings
    after which the task was NOT started again, by name; left: the tasks that came back with only the time they
    had left (they stay counted there, whatever became of them)."""
    fresh()
    got = hold.returns(run)
    print('COUNT %s: hold.returns() says tasks %s, names %s, returns %s, %.0f s given back, left %s, lost %s; what happened: started again %s, not started again %s' % (
        row, got['tasks'], got['names'], got['returns'], got['seconds'], got['left'], got.get('lost'), again or '{}', [n for n, c in not_again] or '[]'), flush=True)

    def check(ok, text):
        if not ok:
            WRONG.append('%s: %s' % (row, text))
    assert KEYS <= set(got) and got['most'] == 2, got
    check((got['tasks'], got['names'], got['returns']) == (len(again), sorted(again), sum(again.values())),
          'hold.returns() counts as started again with their whole clock: tasks %d, names %s, returns %d; what was started again: %s' % (
              got['tasks'], got['names'], got['returns'], again or 'nothing'))
    check([(x.get('task'), x.get('clock')) for x in got.get('lost') or []] == sorted(not_again),
          'hold.returns() names as not started again (`lost`): %s; what was not started again: %s' % (got.get('lost'), sorted(not_again)))
    check(sorted(p['task'] for p in got['past']) == sorted(left) and got['left'] == len(left), 'the tasks that came back with what they had left: %s' % got['past'])
    whole_lines = [r for r in lines() if r.get('again')]
    spans = {}
    for r in whole_lines:                               # (one going is one return: its longer line)
        spans[r['task'], r['start']] = max(spans.get((r['task'], r['start']), 0.0), r['end'] - r['start'])
    gone = {(m['task'], m['claim']) for m in marks()}
    check(near(got['seconds'], sum(v for k, v in spans.items() if k not in gone), 1),
          'the seconds given back to tasks that were started again: %.1f, and the lines of those goings sum to %.1f' % (
              got['seconds'], sum(v for k, v in spans.items() if k not in gone)))
    word, r = last_word()
    told = word[0] if word else ''
    check(len(word) == (1 if again or not_again or left else 0), 'the last word is one line when something happened: %s' % word)
    check(r.get('returned') == (got if again or not_again or left else None), 'the delivery\'s `returned` is what hold.returns() gave: %s' % r.get('returned'))
    head = '%d task(s) of this scene were started again with their whole clock after their worker went (%d return(s), ' % (len(again), sum(again.values()))
    if again or left:
        check(told.startswith(head) and ('given back): %s' % (', '.join(sorted(again)) or '-')) in told, 'the last word on the tasks that were started again: %s' % told)
    else:
        check('were started again with their whole clock' not in told, 'nothing was started again, and the last word says: %s' % told)
    if not_again:
        tail = told.split(NOT_AGAIN)[1] if NOT_AGAIN in told else ''
        check(('%d task(s) of this scene %s' % (len({n for n, c in not_again}), NOT_AGAIN)) in told and all(
            ('%s (sent back with %s' % (n, 'its whole clock' if c == 'whole' else 'only the time it had left')) in tail for n, c in not_again),
            'the last word names the tasks that were not started again, apart, with the clock they were sent back with: %s' % (told or 'no line'))
    else:
        check(NOT_AGAIN not in told, 'every task was started again, and the last word says: %s' % told)
    said_list = job_list()
    a = [s for s in said_list if 'started again after a break' in s]
    n, times = len(again), sum(again.values())
    want = ['%d task%s started again after a break%s' % (n, ' was' if n == 1 else 's were', '' if times == n else ' (%d times in all)' % times)] if times else []
    check(a == want and (not want or said_list[-1] == want[0]), '`job list` says of the tasks that were started again: %s; what happened: %s' % (a or 'no line', want or 'no line'))
    b = [s for s in said_list if 'NOT started again' in s]
    want = ['%d time%s a task went back to the queue after a break and was NOT started again: too little of its time was left (its record says lost)' % (
        len(not_again), '' if len(not_again) == 1 else 's')] if not_again else []
    check(b == want, '`job list` says of the tasks that were not started again: %s; what happened: %s' % (b or 'no line', want or 'no line'))
    return got


ag = P.agent(tree, root)
ag['DEAD_AFTER'] = 20.0                             # (a worker counts as gone after 120 s; the gaps of this test are 30 s)
said = []
ag['log'] = lambda *a: said.append(' '.join(str(x) for x in a))
assert ag['LOCAL'] and ag['GPUS'] == [0]

if LOCAL:
    # ---- B. the stamp says local (the child: its run was made local by pool/mkrun.py above, before anything asked for its stamp)
    print('B: the run of this child is ' + MADE, flush=True)
    assert hold.local_run(run) and hold.RETURNS == 2

    # 1. the loss is the only thing that happened
    hand_out('crit', 4, kind='codex')
    claim('crit')
    said.clear()
    before = len(lines())
    task, now = went('crit', 3, 30)
    mine, lost, back = decided('B1', 'crit')
    last = lines('crit')[-1]
    assert len(mine) == 2 and mine[0].startswith('returned crit with its whole clock, 1 of at most 2 times: ') and mine[1] == 'lost crit node %s stopped answering' % DEAD, mine
    assert lost and not back and len(lines()) == before + 1 and (last['why'], last['again']) == ('worker gone', 1) and near(last['end'] - last['start'], 33), (lost, back, last)
    rec = lib.read_json(run / 'q/done/crit.json')
    assert rec['rc'] == -15 and 'too little time left to restart' in rec['error'], rec
    counted('B1', {}, [('crit', 'whole')])
    print('B1 done: a session with 4 minutes whose worker went 3 s into it was sent back with its whole clock and recorded lost', flush=True)

    # 2. one task was started again and one was not
    hand_out('w01', 8, kind='codex')
    claim('w01')
    hand_out('snd', 4, kind='codex')
    claim('snd')
    said.clear()
    task, now = went('w01', 3, 30)
    mine, lost, back = decided('B2', 'w01')
    assert len(mine) == 2 and mine[0].startswith('returned w01 with its whole clock, 1 of at most 2 times: ') and mine[1] == 'requeued w01 node %s stopped answering attempt 2' % DEAD, mine
    assert back and not lost and lines('w01')[-1]['again'] == 1
    task, now = went('snd', 3, 30)
    mine, lost, back = decided('B2', 'snd')
    assert len(mine) == 2 and mine[0].startswith('returned snd with its whole clock, 1 of at most 2 times: ') and mine[1] == 'lost snd node %s stopped answering' % DEAD, mine
    assert lost and not back and lines('snd')[-1]['again'] == 1
    k = claim('w01')
    assert near(k['deadline'], time.time() + 480) and k['returned'] == 1, 'it starts again with its whole clock: %+.0f s' % (k['deadline'] - time.time())
    P.leave(ag, 'w01')
    counted('B2', {'w01': 1}, [('crit', 'whole'), ('snd', 'whole')])
    print('B2 done: of two sessions whose worker went, the one with 8 minutes was started again and the one with 4 minutes was not', flush=True)

    # 3. started again twice, lost at its third going with only the time it had left
    hand_out('six', 6, kind='codex')
    claim('six')
    for n, ran in ((1, 200), (2, 300)):
        said.clear()
        task, now = went('six', ran, 30)
        mine, lost, back = decided('B3', 'six')
        assert len(mine) == 2 and ('with its whole clock, %d of at most 2 times' % n) in mine[0] and mine[1].startswith('requeued six ') and back and not lost, mine
        k = claim('six')
        assert near(k['deadline'], time.time() + 360) and k['returned'] == n, k
    said.clear()
    task, now = went('six', 200, 30)
    mine, lost, back = decided('B3', 'six')
    last = lines('six')[-1]
    assert len(mine) == 2 and 'with the time it had left' in mine[0] and mine[1] == 'lost six node %s stopped answering' % DEAD and lost and not back, mine
    assert 'again' not in last and near(last['spent'], 200) and near(last['end'] - last['start'], 30), last
    counted('B3', {'w01': 1, 'six': 2}, [('crit', 'whole'), ('six', 'left'), ('snd', 'whole')], left=['six'])
    print('B3 done: a session that was started again twice was lost at its third going, which gave it only the time it had left', flush=True)

    # 4. the worker's own stop
    hand_out('judge', 4, kind='codex')
    claim('judge')
    said.clear()
    task, now = stopped('judge', 3)
    mine, lost, back = decided('B4', 'judge')
    last = lines('judge')[-1]
    assert len(mine) == 2 and mine[0].startswith('returned judge with its whole clock, 1 of at most 2 times: ') and mine[1] == 'lost judge node %s stopped' % ME, mine
    assert lost and not back and last['again'] == 1 and near(last['end'] - last['start'], 5), last      # (a stopping worker gives its tasks 2 s to end)
    got = counted('B4', {'w01': 1, 'six': 2}, [('crit', 'whole'), ('judge', 'whole'), ('six', 'left'), ('snd', 'whole')], left=['six'])
    print('B4 done: a session with 4 minutes that was running when its worker stopped was sent back with its whole clock and recorded lost', flush=True)

    # 5. what reads RUN/queued.jsonl to decide is as it was
    assert all(set(r) <= {'task', 'kind', 'born', 'start', 'end', 'why', 'again', 'spent'} for r in lines()), 'a line of another kind stands in RUN/queued.jsonl'
    kinds = sorted('again' if r.get('again') else 'spent' if 'spent' in r else 'claim' for r in lines())
    assert kinds.count('again') == 6 and kinds.count('spent') == 1 and kinds.count('claim') == 8, 'RUN/queued.jsonl holds the claims and the goings, nothing else: %s' % kinds
    six = lib.read_json(run / 'tasks/six.json')

    def read():
        fresh()
        return hold._taken(run, six), hold._taken(run, dict(name='w01', born=lines('w01')[0]['born'])), sorted(hold._queue(run), key=str)
    with_file = read()
    if (run / MARKS).exists():
        os.rename(run / MARKS, run / 'aside.jsonl')
        without = read()
        os.rename(run / 'aside.jsonl', run / MARKS)
        assert with_file == without, 'the claim and the returns of a task, or the waits of the queue, differ with the worker\'s file of the lost goings: %s / %s' % (with_file, without)
    assert with_file[0][1] == 2 and with_file[1][1] == 1, 'the returns so far of the two tasks that were started again: %s' % (with_file[:2],)
    print('B5 done: the claim and the returns of a task and the waits of the queue are read from RUN/queued.jsonl alone, which holds the lines it always held', flush=True)

    # the worker's file: one line for each going after which the task was not started again, with the claim that going was of
    found = sorted((m['task'], m['claim']) for m in marks())
    wanted = sorted((n, [r for r in lines(n) if not r.get('why')][-1]['end']) for n in ('crit', 'snd', 'six', 'judge'))
    if found != wanted:
        WRONG.append('the worker\'s file RUN/%s names %s; the goings after which a task was not started again, by their claims: %s' % (MARKS, found or 'nothing', wanted))
    assert not WRONG, 'COUNTED OTHERWISE THAN IT HAPPENED (%d):\n  %s' % (len(WRONG), '\n  '.join(WRONG))
    print('port_PR2_lost: part B ok (the child)')
    sys.exit(0)

# ---- B. first, in a child of this test: a process, a fixture and a run folder of its own (tests/more/_port_PR2.py, child_of)
P.child_of(__file__, tree, 'port_PR2_lost: part B ok (the child)')

# ---- A. no stamp (this process: the fixture's folder as a run without a stamp)
assert not hold.local_run(run)
# (A worker of one local machine takes no task of a run without a stamp, node/agent.py local_refused(): as in
# port_PR2_return the refusal is set aside by name here, so that the worker's own lines can be run on such a run.)
ag['local_refused'] = lambda r, said=None: False
# (The rows of "a cluster" set the worker's own flag LOCAL by name for the lines of the going: it is the worker of this
# test, loaded for one local machine, that runs them with a cluster's flag. A cluster's own worker on a run without a
# stamp is held by port_PR2_default, rows 2 and 3.)
real, reached = hold.lost, []
hold.lost = lambda *a, **kw: (reached.append(a), real(*a, **kw))[1]
try:
    for site_local in (True, False):
        for how in ('went', 'stopped'):
            name = 'late_%s_%s' % (how, 'local' if site_local else 'cluster')
            hand_out(name, 10)                          # a code task with 10 minutes whose worker goes when a few seconds of them are left
            claim(name)
            ag['LOCAL'] = site_local                    # False: the worker of a cluster
            del reached[:]
            task, now = went(name, 570, 30) if how == 'went' else stopped(name, 590)
            ag['LOCAL'] = True
            rec = lib.read_json(run / 'q/done' / (name + '.json'))
            assert rec['lost'] and rec['rc'] == -15 and not (run / 'q/todo' / ('g_%s.json' % name)).exists(), rec
            assert len(reached) == (1 if site_local else 0), 'hold.lost() was asked %d times by a worker whose site is %s' % (len(reached), 'one local machine' if site_local else 'a cluster')
            assert lines() is None and not (run / MARKS).exists(), 'a run without a stamp: nothing is written'
finally:
    hold.lost = real
    ag['LOCAL'] = True
k = dict(name='plain', kind='codex', born=time.time() - 50)
assert hold.lost(run, k, time.time()) is None and not (run / MARKS).exists()
assert hold.returns(run) == dict(tasks=0, names=[], returns=0, seconds=0.0, left=0, past=[], most=hold.RETURNS)
print('A ok: a run without a stamp is as it was: nothing is written, the count has its seven keys; a cluster\'s worker does not ask', flush=True)

# ---- C. from files alone
tmp = Path(tempfile.mkdtemp(prefix='port_PR2_lost-'))
T0 = 1798349000.0
rows, claims = [], {'snd': T0 + 443.6, 'w01': T0 + 445.7, 'w02': T0 + 445.7, 'w03': T0 + 445.7}
for i, name in enumerate(sorted(claims)):
    rows.append(dict(task=name, kind='codex', born=T0 + 439 + i, start=T0 + 439 + i, end=claims[name]))
for i, name in enumerate(sorted(claims)):
    rows.append(dict(task=name, kind='codex', born=T0 + 439 + i, start=claims[name], end=T0 + 581.5 + i / 1000, why='worker gone', again=1))
(tmp / 'queued.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
span = lambda names: round(sum(r['end'] - r['start'] for r in rows if r.get('again') and r['task'] in names), 1)
fresh()
assert hold.returns(tmp) == dict(tasks=4, names=['snd', 'w01', 'w02', 'w03'], returns=4, seconds=span(claims), left=0, past=[], most=2), hold.returns(tmp)
(tmp / MARKS).write_text(json.dumps(dict(task='snd', kind='codex', born=T0 + 439, claim=claims['snd'], end=T0 + 581.6, why='too little time left to restart')) + '\n')
fresh()
got = hold.returns(tmp)
assert got == dict(tasks=3, names=['w01', 'w02', 'w03'], returns=3, seconds=span(('w01', 'w02', 'w03')), left=0, past=[], most=2,
                   lost=[dict(task='snd', clock='whole', seconds=span(('snd',)))]), got
print('C ok: the lines of a run made before read as they read; with the worker\'s line for one of four tasks, three are counted and the fourth is named apart')
print('port_PR2_lost ok')
