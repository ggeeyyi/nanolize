# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A run that is not of one local machine keeps the reference's clocks when time stood still behind it.

Rule W and the other lines of the backend `local` are each behind a guard: the stamp of the run says `local`
(hold.local_run), and for the node agent also the site (LOCAL). This test holds the guards from the side of a
cluster: the same places, on a run whose stamp does not say `local`, give the REFERENCE's values, value for
value. The ground is time that the reference's own rule counts (hold.shift), put behind the tasks by the test:

  a hold of the pool on the Codex account that is over       POOL/holds/codex-START-END.json, 200 s
  a wait of the run for a person that is over                RUN/waited.jsonl, 400 s

Rows, each on a run without a stamp and then on the same run stamped `slurm` and `both`:
1. The ground is there: hold.shift() counts 400 s for a code task, 600 s for a Codex session and for a clock
   over every kind. (So no row below is empty: a line that asked hold.shift() without its guard would move.)
2. hold.still() is 0.0, lib.stood() is 0.0 and hold.waited() is []: no wait of the scheduler is longer. (The
   reference has none of the three; its waits add nothing.)
3. lib._hard() of a claimed task whose clock starts on the node is what the node wrote, to the digit: the wait
   that came after its claim is not added.
4. hold.claim_clock() gives the reference's task: `deadline` and `hard` moved by hold.shift(), `shifted`,
   `restamp`, and no field more (no `waited_s`), for a code task and for a Codex session.
5. The node agent of a cluster (requeue): a task with 30 s of its time left is reported lost (rc -15, `lost`),
   although 400 s stood still behind it; a task with 300 s left goes back to the queue as it was, with one
   attempt more and no field more (no `back`).
6. The node agent of a cluster (farm_workers): a farm worker that ended with 78 counts against its card like any
   other error; no run is refused and no alarm is written.
Rows 1 to 4 are run again in a child process on a site whose backend is `local` (a run without a stamp there:
the guard is the stamp of the run). Rows 5 and 6 are a cluster's agent only: a local worker starts nothing of
such a run (port_PR2_bound).

The same file runs laid over the reference's tree (v0.1.0): there row 2 and the child are left out by name
(the reference has no hold.still, lib.stood, hold.waited and no backend `local`), and rows 1, 3, 4, 5 and 6
hold word for word. That is the proof that the values are the reference's."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

os.environ['PILOT_NODE_NAME'] = 'nodeA-101'
for k in ('PILOT_NO_HOST', 'PILOT_FARM_ONLY', 'PILOT_FAKE', 'PILOT_TEST_GPUS', 'PILOT_MAXSESS', 'PILOT_RENDERS', 'PILOT_MAXPG', 'PILOT_PACK'):
    os.environ.pop(k, None)
tree = Path(sys.argv[1]).resolve()
SITE = sys.argv[2] if len(sys.argv) > 2 else 'cluster'
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _port_PR2 as P  # noqa: E402
if SITE == 'local':
    P.local_site(tree, gpus=[0])
else:
    os.environ.update(PILOT_FAKE='1', PILOT_TEST_GPUS='3')      # a cluster's node in a plumbing test: three pretend cards
sys.path.insert(0, str(tree / 'tests' / 'core'))
from fixture import *  # noqa: E402,F401,F403
import c2vtree  # noqa: E402,F401
import hold  # noqa: E402
import siteconf  # noqa: E402

MINE = hasattr(hold, 'local_run')                   # a tree with this part; else the reference's
lib.pace = lambda: None
(root / 'runs.txt').write_text(str(run) + '\n')
now = float(int(time.time()))
near = lambda a, b: abs(a - b) < 0.01

# ---- the ground: time that stood still, behind every task of this test
(root / 'holds').mkdir(exist_ok=True)
(root / 'holds' / ('codex-%d-%d.json' % (now - 900, now - 700))).write_text('{}')
(run / 'waited.jsonl').write_text(json.dumps({'from': now - 600, 'to': now - 200, 'stage': '2-build', 'by': None}) + '\n')
BORN = now - 1000
code = dict(name='code', kind='cmd', question='q-code', ngpu=1, born=BORN, minutes=30, grace=45, deadline=BORN + 1800, hard=BORN + 1845, dir=str(run / 's' / 'code'))
codex = dict(code, name='codex', kind='codex', question='q-codex', dir=str(run / 's' / 'codex'))
OWN_HARD = now - 800 + 600 + 45                     # a task whose 10 minutes began when a node claimed it 800 s ago: what the node wrote
lib.C.SUB['own'] = dict(name='own', kind='cmd', question='q-own', ngpu=1, clock='start', minutes=10, grace=45, born=BORN, deadline=BORN + 600, hard=BORN + 645)
write(run / 'q' / 'run' / 'g_own.json@nodeB-7', dict(lib.C.SUB['own'], deadline=OWN_HARD - 45, hard=OWN_HARD))


def rows(what):
    hold._cache.clear()
    # 1. the ground
    got = (hold.shift(root, 'cmd', BORN, run=run), hold.shift(root, 'codex', BORN, run=run), hold.shift(root, None, BORN, run=run))
    assert all(near(a, b) for a, b in zip(got, (400.0, 600.0, 600.0))), 'the ground of this test (hold.shift) is not 400, 600, 600 s: %s' % (got,)
    # 2. no wait of the scheduler is longer
    if MINE:
        assert not hold.local_run(run)
        assert hold.still(run, BORN) == 0.0, '%s: hold.still() is %r although the run is not local' % (what, hold.still(run, BORN))
        lib.C.SUB['code'] = code
        assert lib.stood('code') == 0.0 and lib.stood('own') == 0.0, '%s: lib.stood() is %r although the run is not local' % (what, (lib.stood('code'), lib.stood('own')))
        del lib.C.SUB['code']
        assert hold.waited(run, None, 0, now) == [] and hold.waited(run, 'cmd', BORN, now) == []
    # 3. a claimed task whose clock starts on the node
    assert lib._hard('own') == OWN_HARD, '%s: lib._hard() of a claimed task whose clock starts on the node is %r, and the node wrote %r' % (what, lib._hard('own'), OWN_HARD)
    # 4. the clock a node holds a task to when it claims it
    for t, sh in ((code, 400.0), (codex, 600.0)):
        got = hold.claim_clock(root, dict(t), run, now)
        want = dict(t, deadline=t['deadline'] + got.get('shifted', 0), hard=t['hard'] + got.get('shifted', 0), shifted=got.get('shifted'), restamp=True)
        assert near(got.get('shifted', 0), sh) and got == want, \
            '%s: hold.claim_clock() of a %s task is not the reference\'s task: fields more %s, fields less %s, %s' \
            % (what, t['kind'], sorted(set(got) - set(want)), sorted(set(want) - set(got)), got)
    return got


def state(stamp):
    if stamp is None:
        (run / 'stamp.json').unlink(missing_ok=True)
    else:
        write(run / 'stamp.json', stamp)
    if hasattr(siteconf, 'made'):
        siteconf.made(run, fresh=True)             # (siteconf keeps the stamp of a run)
    if MINE:
        hold.STARTED.clear()                       # (and node/hold.py holds its first answer for the life of a process: this test goes on as a new one)
    hold._cache.clear()


STATES = (('a run without a stamp', None),) + ((('a run stamped slurm and both', dict(backend='slurm', models='both')),) if hasattr(siteconf, 'made') else ())
for what, stamp in STATES:
    state(stamp)
    rows(what)
state(None)
where = 'local site' if SITE == 'local' else 'cluster'
print('1-4 (%s) ok: behind 200 s of a hold and 400 s of a wait for a person, on %s: %sthe node\'s own hard of a claimed task is kept to the digit, '
      'and a claim moves a task by hold.shift() and adds no field' % (where, ' and '.join(w for w, s in STATES),
                                                                    'hold.still() and lib.stood() are 0.0, ' if MINE else '(the reference: no hold.still, no lib.stood) '), flush=True)
if SITE == 'local':
    print('port_PR2_asref (local site) ok')
    sys.exit(0)

# ---- 5, 6. the node agent of a cluster
ag = P.agent(tree, root)
assert not ag.get('LOCAL') and ag['GPUS'] == [0, 1, 2]
alarm_log = root / 'alarm.log'
alarms = lambda: alarm_log.read_text() if alarm_log.exists() else ''


class Ended:
    pid = 1

    def __init__(self, rc):
        self.rc = rc

    def poll(self):
        return self.rc


for what, stamp in STATES:
    state(stamp)
    tag = 'a' if stamp is None else 'b'
    # 5. a task that was running on a node that went
    t = time.time()
    late = dict(code, name='late_' + tag, question='q-late', deadline=t + 30, hard=t + 75)
    assert ag['requeue'](run, dict(late), 'g_%s.json' % late['name'], 'its node went') is False, \
        '%s: a task with 30 s left went back to the queue (the reference reports it lost: 400 s that stood still behind it are not its time)' % what
    rec = lib.read_json(run / 'q' / 'done' / (late['name'] + '.json'))
    assert rec['rc'] == -15 and rec['lost'] is True and 'too little time left to restart' in rec['error'] and not (run / 'q' / 'todo' / ('g_%s.json' % late['name'])).exists(), rec
    soon = dict(code, name='soon_' + tag, question='q-soon', deadline=t + 300, hard=t + 345)
    assert ag['requeue'](run, dict(soon), 'g_%s.json' % soon['name'], 'its node went') is True
    back = lib.read_json(run / 'q' / 'todo' / ('g_%s.json' % soon['name']))
    assert back == dict(soon, attempt=1), '%s: a task that went back to the queue is not the reference\'s: fields more %s, %s' % (what, sorted(set(back) - set(soon) - {'attempt'}), back)
    # 6. a farm worker that ended with 78
    (run / 'farm' / 'workers').mkdir(parents=True, exist_ok=True)
    (run / 'farm' / 'logs').mkdir(parents=True, exist_ok=True)
    ag['fails'].clear()
    ag['rejected'].clear()
    before = alarms()
    ag['workers'][2] = dict(proc=Ended(78), wid='w2', log=open(run / 'farm' / 'logs' / 'w2.log', 'a'), farm=run / 'farm', began=time.time() - 5)
    ag['farm_workers']()
    assert 2 not in ag['workers'] and ag['fails'] == {2: 1} and ag['rejected'] == set(), \
        '%s: a farm worker of a cluster that ended with 78 did not count against its card as any error does: fails %s' % (what, ag['fails'])
    assert alarms() == before and not ag.get('REFUSED') and 'stamp mismatch' not in alarms(), '%s: a cluster\'s agent refused a run or wrote an alarm: %s' % (what, alarms()[len(before):])
print('5-6 (cluster) ok: on %s the agent of a cluster reports a task with 30 s left lost, puts one with 300 s left back as it was, '
      'and counts a farm worker that ended with 78 against its card; no run is refused' % ' and '.join(w for w, s in STATES), flush=True)

# ---- the same rows 1 to 4 on a site whose backend is `local`
if MINE and hasattr(siteconf, 'LOCAL'):
    p = subprocess.run([sys.executable, __file__, str(tree), 'local'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=300)
    sys.stdout.write(p.stdout)
    assert p.returncode == 0 and '1-4 (local site) ok' in p.stdout and 'port_PR2_asref (local site) ok' in p.stdout, 'the rows on a local site: rc %d' % p.returncode
else:
    print('the rows on a local site are not on this tree: it has no backend `local` (the reference)', flush=True)
print('port_PR2_asref ok')
