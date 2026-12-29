# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The path of every run of today is as it was: a site of a cluster, a run without a stamp.

This text asks nothing of the programs that the reference (v0.1.0) does not have, so the same text runs on the
reference's tree and on a tree with the backend `local` in it, and what it leaves can be laid side by side
(PR2_KEEP below; a job outside this tree does it).

1. A whole stand-in scene of the reference (tests/more/_scene.py, the healthy case), in one process, with every
   call that process makes on files below its pool counted (an audit hook, from its first line):
   no RUN/queued.jsonl, no RUN/frame_seconds.json, no POOL/machine.json is made or asked for; the stamp of the
   run is asked for once at most (the one keeper, siteconf.made); the delivery has no key `returned`; no record of
   a task has `waited_s`, `returned`, `returned_s` or `gpu_mem`; no task has `back`, `returned`, `returned_s`.
2. A worker whose heartbeat has stopped: the next worker takes its task back (agent.orphans). The task is in the
   queue again exactly as the reference puts it there (the task, `attempt` one more), and orphans() asks for no
   stamp, writes no line of RUN/queued.jsonl and makes no call of hold.gone.
3. A worker that stops with a task (the lines of its stop in node/agent.py): the same.
4. A task whose time is over (it sat in the queue for 2000 s with one minute of time): the worker of a cluster
   does not take it, while it takes a task handed out beside it and has a free GPU again; the scheduler
   reports it lost (rc -9). No stamp is asked for, nothing of `local` is written.
5. A task whose time ran out while its run waited for a person after its claim: when it comes back to the
   worker's requeue() it is reported lost (rc -15) and is not put into the queue again. The same.

Rows 2 to 5 are the state the programs can reach with a run that has no stamp: the worker of a CLUSTER has it.
(The worker of one local machine takes nothing of such a run, tests/more/port_PR2_bound.py part B. Part A of
port_PR2_clock, port_PR2_return and port_PR2_twice asks the rules of node/hold.py about a run without a stamp
in the hands of a local worker, a state that no program reaches any more; what they ask is held for the state
that is reached by the rows here.)

What the counts here see, and what they do not. The calls are counted by Python's audit events (open, listdir,
scandir, mkdir, rename, remove and the like): a `stat` is no audit event. On a run without a stamp the keeper's
look at RUN/stamp.json is one stat and one lstat, so "asked for once at most" in row 1 can only see a stamp that
is opened; the look itself is counted by the job's trace (of that job, the reading by rows). Each
count is checked itself: a count that is empty where calls are certain fails its row. `not gone` in rows 2 to 5
is a hook on hold.gone: the worker of a cluster never calls it, so it cannot be seen to fire here; the hook is
held to the module the worker calls (ag['hold'] is hold), and the worker's own call through that name is shown
by its effect on a local site (port_PR2_return, port_PR2_twice).

PR2_KEEP=folder   the counts of the calls of 1 to 5 and the scene's folder are left there (calls.json, scene/).
                  The suite's sandbox clears the environment: there the folder is the first line of a file
                  port_PR2_default.keep beside this test, if a job has put one there."""
import json
import os
import shutil
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

scene_env = dict(os.environ, CASE='healthy')        # the scene of 1 runs in the environment the suite gives every test
for k in ('KILL', 'CONFIG', 'PLUG', 'SIZE'):
    scene_env.pop(k, None)
for k in list(os.environ):
    if k.startswith('PILOT_') and k not in ('PILOT_FAKE', 'PILOT_FAKE_SLEEP'):
        del os.environ[k]
os.environ.update(PILOT_FAKE='1', PILOT_TEST_GPUS='1', PILOT_NODE_NAME='nodeA-101', PILOT_NO_HOST='1')
tree = Path(sys.argv[1]).resolve()
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
import _port_PR2 as P  # noqa: E402
sys.path.insert(0, str(tree / 'tests' / 'core'))
from fixture import *  # noqa: E402,F401,F403
import siteconf  # noqa: E402
import deliver  # noqa: E402
import gate  # noqa: E402
import hold  # noqa: E402

try:
    backend = siteconf.site().backend
except Exception:                                   # the reference: a site has no backend, it is a cluster
    backend = 'slurm'
assert backend == 'slurm', 'this test is about a site of a cluster'
MINE = ('queued.jsonl', 'frame_seconds.json', 'machine.json')          # files only the backend `local` makes or reads
FIELDS = ('waited_s', 'returned', 'returned_s', 'gpu_mem', 'back', 'again', 'spent')
EVENTS = ('open', 'os.listdir', 'os.scandir', 'os.rename', 'os.remove', 'os.mkdir', 'os.rmdir', 'os.utime', 'os.symlink', 'os.link', 'os.truncate', 'os.chmod')
keep = os.environ.get('PR2_KEEP')
if not keep and (here / 'port_PR2_default.keep').exists():
    keep = (here / 'port_PR2_default.keep').read_text().split('\n')[0].strip()
kept = {}


def norm(path):
    """The name of a file as it is counted: its last part, digits written N."""
    out, was = [], False
    for ch in os.path.basename(str(path).rstrip('/')) or '/':
        if ch.isdigit():
            if not was:
                out.append('N')
            was = True
        else:
            out.append(ch)
            was = False
    return ''.join(out)


# ---- 1. a whole stand-in scene of the reference's kind, its calls counted from its first line
pool = root / 'pool'
pool.mkdir()
scene = pool / 'scene'
count = pool.parent / 'calls-scene.json'
prog = '''
import atexit, json, os, runpy, sys
from collections import Counter
below, out, seen = sys.argv[1], sys.argv[2], Counter()
def hook(event, args):
    if event in %r and args and isinstance(args[0], (str, bytes, os.PathLike)):
        p = os.fspath(args[0])
        p = p.decode('utf-8', 'replace') if isinstance(p, bytes) else p
        if p.startswith(below):
            seen[event + ' ' + p[len(below):]] += 1
sys.addaudithook(hook)
atexit.register(lambda: open(out, 'w').write(json.dumps(seen)))      # (the scene changes sys.argv)
sys.argv = [sys.argv[3]] + sys.argv[4:]
runpy.run_path(sys.argv[0], run_name='__main__')
''' % (EVENTS,)
p = subprocess.run([sys.executable, '-Bu', '-c', prog, str(pool) + '/', str(count), str(here / '_scene.py'), str(tree), str(scene)], env=scene_env,
                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=900)
assert p.returncode == 0 and (scene / 'stop.flag').exists() and not (scene / 'failed.flag').exists(), p.stdout[-3000:]
calls = json.loads(count.read_text())
assert calls, 'the count of the scene\'s calls is empty: the hook that counts them never fired, and the rows below hold nothing'
by_name = Counter()
for key, n in calls.items():
    by_name[key.split(' ', 1)[0] + ' ' + norm(key.split(' ', 1)[1])] += n
kept['scene'] = dict(sorted(by_name.items()))
asked = {key: n for key, n in calls.items() if os.path.basename(key.split(' ', 1)[1]) in MINE}
assert not asked, 'the scene asked for files of the backend `local`: %s' % asked
stamps = {key: n for key, n in calls.items() if os.path.basename(key.split(' ', 1)[1]) == 'stamp.json'}
assert sum(stamps.values()) <= 1, 'the stamp of a run is asked for once in a process, by its one keeper: %s' % stamps
for name in MINE + ('stamp.json',):
    assert not list(pool.rglob(name)), 'a run of a cluster has no %s' % name
assert not list(scene.glob('q/done/.short.*')), 'no record was put aside for a GPU short of memory'
assert 'returned' not in deliver.read(scene / 'film')
for f in scene.rglob('delivery.json'):
    assert 'returned' not in json.loads(f.read_text()), f
looked = 0
for folder in ('q/done', 'tasks', 'q/todo', 'q/run'):
    for f in sorted((scene / folder).glob('*.json*')):
        try:
            o = json.loads(f.read_text())
        except (OSError, ValueError):
            continue
        looked += 1
        bad = [k for k in FIELDS if isinstance(o, dict) and k in o]
        assert not bad, 'a field of the backend `local` in %s: %s' % (f, bad)
tasks = len(list((scene / 'tasks').glob('*.json')))
assert tasks > 20 and looked >= 2 * tasks, (looked, tasks)
print('1 ok: a whole stand-in scene (%d tasks, %d calls on %d names below its pool): no file, field or call of the backend `local`; the stamp asked for %d time(s)'
      % (tasks, sum(calls.values()), len(by_name), sum(stamps.values())), flush=True)

# ---- 2 and 3. the worker of another node went; this worker stops
seen = None


def hook(event, args):
    if seen is not None and event in EVENTS and args and isinstance(args[0], (str, bytes, os.PathLike)):
        path = os.fspath(args[0])
        path = path.decode('utf-8', 'replace') if isinstance(path, bytes) else path
        if path.startswith(str(root)):
            seen[event + ' ' + norm(path)] += 1


sys.addaudithook(hook)
lib.pace = lambda *a, **k: None
(root / 'runs.txt').write_text(str(run) + '\n')
ag = P.agent(tree, root)
assert not ag.get('LOCAL') and ag['GPUS'] == [0], (ag.get('LOCAL'), ag['GPUS'])
gone = []
if hasattr(hold, 'gone'):                           # (a tree with the backend `local` in it)
    real = hold.gone
    hold.gone = lambda *a, **k: (gone.append(a), real(*a, **k))[1]
assert ag['hold'] is hold, 'the worker loaded another module `hold` than the one this test hooks: `not gone` below would hold nothing'
ME, DEAD = 'nodeA-101', 'nodeB-7'


def held(name):
    """A code task with 10 minutes that this node has claimed: (the task as its claim has it, the claim's file)."""
    lib.code_task(name, [], 'true', ngpu=1, minutes=10)
    for i in range(30):
        ag['taken'].clear()
        ag['claim']()
        if any(t['name'] == name for t, g in ag['taken']):
            break
        time.sleep(0.5)
    mine = run / 'q/run' / ('g_%s.json@%s' % (name, ME))
    assert mine.exists(), 'the node did not take %s: %s' % (name, os.listdir(run / 'q/todo'))
    return lib.read_json(mine), mine


def same_as_reference(name, task, what):
    back = lib.read_json(run / 'q/todo' / ('g_%s.json' % name))
    assert back == dict(task, attempt=int(task.get('attempt', 0)) + 1), '%s: the task is not back in the queue as the reference puts it there: %s' % (what, back)
    assert not gone, '%s: hold.gone was called on a site of a cluster' % what
    assert seen, '%s: the count of calls is empty: the hook that counts them never fired, and the lines below hold nothing' % what
    bad = [k for k in seen if k.split(' ', 1)[1] in MINE + ('stamp.json',)]
    assert not bad, '%s asked for %s' % (what, bad)
    for n in MINE + ('stamp.json',):
        assert not (run / n).exists() and not (root / n).exists(), n
    return dict(sorted(seen.items()))


task, mine = held('went')
for key, r in list(ag['running'].items()):
    ag['free'](key, r)
dead = run / 'q/run' / ('g_went.json@' + DEAD)
os.rename(mine, dead)
now = time.time()
os.utime(dead, (now - 150, now - 150))              # no sign of life for more than the two minutes of DEAD_AFTER
(run / 'q/agents').mkdir(exist_ok=True)
write(run / 'q/agents' / (DEAD + '.json'), dict(t=now - 153))
seen = Counter()
ag['orphans']()
kept['orphans'] = same_as_reference('went', task, 'orphans()')
seen = None
assert not dead.exists()
(run / 'q/todo/g_went.json').unlink()
print('2 ok: a task of a worker that went is taken back as on the reference (%d calls on %d names)' % (sum(kept['orphans'].values()), len(kept['orphans'])), flush=True)

# The taker went after moving a claim. A truncated todo cannot replace the
# readable takeover. The repaired cluster task keeps its original clock.
task, mine = held('taken')
for key, r in list(ag['running'].items()):
    ag['free'](key, r)
take = mine.rename(run / 'q/run/.take.other.node.g_taken.json')
os.utime(take, (now - 150, now - 150))
todo = run / 'q/todo/g_taken.json'
todo.write_bytes(b'{')
seen = Counter()
ag['orphans']()
identity = todo.stat()
ag['orphans']()
assert not take.exists() and os.path.samestat(identity, todo.stat())
same_as_reference('taken', task, 'interrupted cluster takeover')
seen = None
todo.unlink()

task, mine = held('stop')
seen = Counter()
P.stops(ag)
kept['stop'] = same_as_reference('stop', task, 'the stopping worker')
seen = None
assert not mine.exists()
print('3 ok: a worker that stops sends its task back as on the reference (%d calls on %d names)' % (sum(kept['stop'].values()), len(kept['stop'])), flush=True)

# ---- 4. a task whose time is over is not taken, and the scheduler reports it lost
def nothing_local(what):
    assert not gone, '%s: hold.gone was called on a site of a cluster' % what
    assert seen, '%s: the count of calls is empty: the hook that counts them never fired, and the lines below hold nothing' % what
    bad = [k for k in seen if k.split(' ', 1)[1] in MINE + ('stamp.json',)]
    assert not bad, '%s asked for %s' % (what, bad)
    for n in MINE + ('stamp.json',):
        assert not (run / n).exists() and not (root / n).exists(), n
    return dict(sorted(seen.items()))


lib.code_task('old', [], 'true', ngpu=1, minutes=1)
t = lib.read_json(run / 'tasks/old.json')
t = dict(t, born=t['born'] - 2000, deadline=t['deadline'] - 2000, hard=t['hard'] - 2000)      # as if it had been handed out 2000 s ago
for f in (run / 'tasks/old.json', run / 'q/todo/g_old.json'):
    write(f, t)
lib.C.SUB['old'] = t
hold._cache.clear()
(run / 'q/todo/g_stop.json').unlink()               # (the task of 3 is out of the way,
P.leave(ag, 'stop')                                 # and the seat it had on the worker that stopped is free)
twin, its = held('twin')                            # a task handed out beside it is taken: this worker takes tasks,
assert (run / 'q/todo/g_old.json').exists() and not list((run / 'q/run').glob('g_old.json@*'))
P.leave(ag, 'twin')                                 # and its GPU is free again: nothing but its time keeps the old task where it is
seen = Counter()
for i in range(3):
    ag['taken'].clear()
    ag['claim']()
    assert not ag['taken'] and (run / 'q/todo/g_old.json').exists() and not list((run / 'q/run').glob('g_old.json@*')), \
        'a task whose time is over was taken by the worker of a cluster: %s' % [x['name'] for x, g in ag['taken']]
got = lib.wait(['old'])
kept['over'] = nothing_local('a task whose time is over')
seen = None
assert got['old'].get('lost') and got['old']['rc'] == -9 and not (run / 'q/todo/g_old.json').exists(), got
assert not any(k in got['old'] for k in FIELDS), got
(run / 'q/done/old.json').unlink()
print('4 ok: a task whose time is over is not taken by the worker and is reported lost by the scheduler (%d calls on %d names)'
      % (sum(kept['over'].values()), len(kept['over'])), flush=True)

# ---- 5. its time ran out while the run waited for a person after its claim: lost
task, mine = held('late')
now = time.time()
gate.block(run, '4-shots', 'a person is asked', ['-'])
write(run / 'blocked.json', dict(lib.read_json(run / 'blocked.json'), at=now - 600))
assert gate.resume(run)['stage'] == '4-shots'
hold._cache.clear()
late = dict(task, deadline=now - 100, hard=now - 70)
seen = Counter()
assert not ag['requeue'](run, late, 'g_late.json', 'its node went', need=20), 'a task with no time left was put into the queue again'
kept['late'] = nothing_local('requeue() of a task whose time is over')
seen = None
rec = lib.read_json(run / 'q/done/late.json')
assert rec['lost'] and rec['rc'] == -15 and not (run / 'q/todo/g_late.json').exists() and not any(k in rec for k in FIELDS), rec
P.leave(ag, 'late')
print('5 ok: a task whose time ran out while its run waited for a person is reported lost by the worker (%d calls on %d names)'
      % (sum(kept['late'].values()), len(kept['late'])), flush=True)

if keep:
    Path(keep).mkdir(parents=True, exist_ok=True)
    (Path(keep) / 'calls.json').write_text(json.dumps(kept, indent=1))
    shutil.copytree(scene, Path(keep) / 'scene', symlinks=True)
print('port_PR2_default ok')
