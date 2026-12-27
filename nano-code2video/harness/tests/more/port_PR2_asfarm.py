# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The farm stage of a run that is not of one local machine keeps the reference's clocks.

On the backend `local` the farm stage (sched.py stage_farm) goes by other clocks while no worker is on the farm:
the four hours do not run, and it asks which GPUs of the machine have left the farm (farm_refused). Both are behind
one guard: the stamp of the run says `local` (hold.local_run). This test holds the guard from the side of a
cluster: the real stage_farm, on a real farm of one locked shot that no worker ever comes to, on a run without a
stamp and (in a child process) on a run stamped `slurm` and `both`. Its `time.sleep(5)` between two looks is the
only stand-in: it ends the look.

1. The farm opens and waits: progress.json holds `since`, the moment the farm opened. Nothing asks which GPUs of
   "this machine" have left the farm.
2. An hour without a worker: `since` is not moved. The four hours run on.
3. Four hours without a frame: the stage ends with the reference's error, "no GPU returned a frame of this farm
   for four hours", and `since` is set to now by that error.
4. A start after that error waits four hours anew: the look waits, `since` stays.

The same file runs laid over the reference's tree (v0.1.0) and holds word for word (the reference has no
farm_refused: that part of row 1 is left out by name). That is the proof that the values are the reference's."""
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

STAMPED = len(sys.argv) > 2 and sys.argv[2] == 'stamped'
TREE = Path(sys.argv[1]).resolve()                  # (the fixture goes to another folder: the child is given the whole path)
sys.path.insert(0, str(TREE / 'tests' / 'core'))
from fixture import *  # noqa: E402,F401,F403
import siteconf  # noqa: E402

what = 'a run without a stamp'
if STAMPED:
    what = 'a run stamped slurm and both'
    write(run / 'stamp.json', dict(backend='slurm', models='both'))
    siteconf.made(run, fresh=True)

# ---- a farm of one locked shot, as tests/core/06-authors.py makes it
s = module()
shots = scene(s)
s.CFG.update(mode='team', min_shot_authors=1)
m = deliver(s, rc=1)
d = capped_lock(s, [m])
assert not s.locked('S1a', 'S1')['valid']
record(s.S / 'S1a', kind='codex')
v = s.locked('S1a', 'S1')
assert v['valid'], logs(d)
write(run / 'stage/4-shots.json', {'shots': {'S1': dict(winner='S1a', candidates=[dict(name='S1a', valid=True)])}})
fx = dict(shots={'S1': dict(version='S1a', dir=v['dir'], blend=v['blend'])})
assert len(s.farm_inputs(shots, fx)['S1']) == 64


class Stop(Exception):
    pass


asked = []
if hasattr(s, 'farm_refused'):
    refused = s.farm_refused
    s.farm_refused = lambda *a: (asked.append(a), refused(*a))[1]
nap = time.sleep


def sleep(sec):
    if threading.current_thread() is threading.main_thread() and sec == 5:
        raise Stop
    nap(sec)


def look():
    """One look of the farm stage at its farm, and what ended it."""
    time.sleep = sleep
    try:
        s.stage_farm(fx)
    except Stop:
        return 'waits'
    except RuntimeError as e:
        return str(e)
    finally:
        time.sleep = nap
    return 'closed'


progress = s.FARM / 'progress.json'
# 1. the farm opens and waits
got = look()
assert got == 'waits' and (s.FARM / 'open').exists() and progress.exists(), '%s: the farm stage did not open its farm and wait: %s' % (what, got)
t0 = lib.read_stamp(s.FARM / 'open')
seen = lib.read_json(progress)
assert seen == dict(open=t0, frames=0, since=t0), seen
assert not asked, '%s: the farm stage asked which GPUs of "this machine" have left the farm (farm_refused%s): the clocks of one local machine' % (what, asked[0])
# 2. an hour without a worker
hour = dict(seen, since=t0 - 3600)
write(progress, hour)
got = look()
assert got == 'waits' and lib.read_json(progress) == hour, \
    '%s: after an hour without a worker the farm stage %s and progress.json says since %+.0f s (the reference: it waits, and `since` is not moved: the four hours run)' \
    % (what, got, lib.read_json(progress)['since'] - t0)
# 3. four hours without a frame
write(progress, dict(seen, since=t0 - 4 * 3600 - 60))
got = look()
assert re.fullmatch(r'no GPU returned a frame of this farm for four hours \(0/\d+ frames\)', got), \
    '%s: four hours without a frame, and the farm stage did not end with the reference\'s error: %s' % (what, got)
after = lib.read_json(progress)
assert after['open'] == t0 and after['frames'] == 0 and time.time() - 60 < after['since'] <= time.time(), after
# 4. a start after that error
got = look()
assert got == 'waits' and lib.read_json(progress) == after, (got, lib.read_json(progress), after)
assert not asked, '%s: the farm stage asked which GPUs of "this machine" have left the farm (farm_refused): %s' % (what, asked[:1])
print('1-4 (%s) ok: the farm of a run that is not local waits for a worker by the reference\'s clock: `since` is not moved after an hour, '
      'four hours end it with "no GPU returned a frame of this farm for four hours", a start after that waits anew%s'
      % (what, '; farm_refused was not asked' if hasattr(s, 'farm_refused') else ' (the reference: no farm_refused)'), flush=True)
if STAMPED:
    print('port_PR2_asfarm (stamped) ok')
    sys.exit(0)
if hasattr(siteconf, 'made'):
    p = subprocess.run([sys.executable, str(Path(__file__).resolve()), str(TREE), 'stamped'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=600)
    sys.stdout.write(p.stdout)
    assert p.returncode == 0 and 'port_PR2_asfarm (stamped) ok' in p.stdout, 'the rows on a run stamped slurm and both: rc %d' % p.returncode
else:
    print('the rows on a stamped run are not on this tree: it has no stamp (the reference)', flush=True)
print('port_PR2_asfarm ok')
