# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The wait for the motion measure after the film (sched.py: pilots_end), and the stamp of the run.

The reference waits for the record of the task `pilot_motion` at most `pilot_motion_wait_min` minutes: it looks
at the record's file, pauses 2 s, and looks again. On one local machine the measure may have waited in the queue
of the one GPU. What stood still is not part of the wait (rule W, hold.still), so a local run waits on by that.

A. A run without a stamp and a run stamped `slurm` (every run of today): pilots_end() looks at the record's file
   exactly as often as the reference's lines do, waits exactly as long, and does not ask hold.still. Both ways
   the wait can end: the record is there (one look, no pause), and the record never comes (a look before every
   pause and the last one).
A2. The same two runs UNDER THE SITE FILE OF A LOCAL MACHINE, in a child of this test (`python3 THIS TREE nostamp`:
   that site file is in force from the child's first line; the run is never made local): the same rows with the
   same assertions as A. So the wait goes by the stamp of the RUN and not by the site in force: a scheduler that
   asked the site would wait on by hold.still here.
B. A run of one local machine, in a child of this test: the site file of a local machine is in force from the
   child's first line (as on such a machine), and the run is made by pool/mkrun.py itself on the fixture's own run
   folder (tests/more/_port_PR2.py, made_local): its stamp is mkrun's where this tree's mkrun writes one, else
   siteconf.stamp() of the config mkrun wrote (which of the two is ASSERTED by the helper, stamp_by: where this
   tree's mkrun.py names the stamp it writes, the test lays none); the test writes no key into the config. The record is there: the
   second wait asks once (two looks) and nothing pauses. The record never comes: the wait goes on by what
   hold.still says stood still since the wait began, and no longer.
The stamp `slurm` of part A is hand-made on purpose: no door writes a stamp for `slurm` and `both` (siteconf.stamp()
is {} then), and the row's subject is that a stamp which says so changes nothing.

A look is `Path.exists` on RUN/q/done/pilot_motion.json: a `stat`, which the audit count of port_PR2_default
does not see. The clock of this test is its own (the scheduler's `time` is replaced for these calls): nothing
sleeps. hold.still is replaced by a count that answers STILL seconds; what it adds up from is port_PR2_clock's."""
import sys
import time as real_time
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
MODE = (sys.argv[2:3] or ['parent'])[0]            # `local`: the child of part B; `nostamp`: the child of part A2; else the test itself
LOCAL = MODE == 'local'
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _port_PR2 as P  # noqa: E402
if MODE != 'parent':                                # both children: the site file of a local machine, from their first line
    P.local_site(tree, gpus=[0])
sys.path.insert(0, str(tree / 'tests' / 'core'))
import fixture as F  # noqa: E402
import hold  # noqa: E402
import siteconf  # noqa: E402

run = F.run
WAIT_MIN, PAUSE, STILL = 0.1, 2, 4.0               # the wait of the config (6 s), the pause of the loop, what stood still (a local run)
done = run / 'q' / 'done' / 'pilot_motion.json'


class Clock:
    """The scheduler's `time` for this test: a clock of its own; a pause moves it and nothing sleeps."""

    def __init__(self):
        self.now, self.pauses = float(int(real_time.time())), []         # (whole seconds: the sums below are exact)

    def time(self):
        return self.now

    def sleep(self, s):
        self.pauses.append(s)
        self.now += s

    def __getattr__(self, name):
        return getattr(real_time, name)


def reference(there):
    """What the lines of the reference do (v0.1.0, sched.py pilots_end): (looks at the record's file, seconds waited)."""
    t, looks = 0.0, 0
    while True:
        looks += 1                                  # `not (Q / 'done' / 'pilot_motion.json').exists()`
        if there or not t < 60 * WAIT_MIN:          # `and time.time() < limit`
            return looks, t
        t += PAUSE                                  # `time.sleep(2)`


s = F.module('sched')
looks, stills, finished = [], [], []
real_exists = Path.exists


def exists(self, *a, **kw):
    if str(self) == str(done):
        looks.append(1)
    return real_exists(self, *a, **kw)


Path.exists = exists
hold.still = lambda r, since: (stills.append((str(r), since)), STILL)[1]
s.piloted = lambda *names: True
s.pilots.finish = lambda r, cfg, log=None: (finished.append(str(r)), 'said')[1]
s.log = lambda *a, **kw: None
s.CFG['pilot_motion_wait_min'] = WAIT_MIN
F.write(run / 'tasks' / 'pilot_motion.json', dict(name='pilot_motion'))


def end(there):
    """One call of pilots_end(): (looks at the record's file, seconds waited, the pauses, what hold.still was asked, the wait's beginning)."""
    if there:
        F.write(done, dict(name='pilot_motion', rc=0))
    elif done.exists():
        done.unlink()
    del looks[:], stills[:], finished[:]
    s.time = clock = Clock()
    t0 = clock.now
    try:
        s.pilots_end()
    finally:
        s.time = real_time
    assert finished == [str(run)], 'what the pilots found is taken in once, after the wait: %s' % finished
    return len(looks), clock.now - t0, clock.pauses, list(stills), t0


def today(row, where):
    """The rows of part A, under the site file in force: a run without a stamp, then the same run stamped `slurm`."""
    for stamp in (None, dict(backend='slurm', models='both')):
        if stamp:
            F.write(run / 'stamp.json', stamp)      # hand-made on purpose: no door writes this stamp; the row is about what it changes (nothing)
        hold.STARTED.clear()                        # (node/hold.py holds its first answer for the life of a process: each case here is a new one)
        assert siteconf.made(run, fresh=True).get('backend', 'slurm') == 'slurm' and not hold.local_run(run)
        for there in (True, False):
            n, waited, pauses, asked, t0 = end(there)
            assert (n, waited) == reference(there), ('a run %s looks at the record of the motion measure %d times in %.0f s; the reference %s'
                                                     % ('stamped slurm' if stamp else 'without a stamp', n, waited, reference(there)))
            assert asked == [] and set(pauses) <= {PAUSE}, (asked, pauses)
    print('%s ok: %s, a run without a stamp and a run stamped `slurm` (that stamp hand-made on purpose: no door writes one, and the row is about what it changes): '
          '%d look when the record is there, %d looks in %.0f s when it never comes, as the reference; hold.still is not asked'
          % (row, where, reference(True)[0], reference(False)[0], reference(False)[1]), flush=True)


if MODE == 'parent':
    # ---- A. every run of today, under the site file this test was started with
    today('A', 'under the site file of this test (backend %s)' % siteconf.site().backend)
    Path.exists = real_exists
    # ---- A2. the same under the site file of a local machine: a child, whose run is never made local
    P.child_of(__file__, tree, 'A2 ok: ', mode='nostamp')
    # ---- B. a run of one local machine: a child
    P.child_of(__file__, tree, 'B ok: ')
    print('port_PR2_pilots ok')
elif MODE == 'nostamp':
    assert siteconf.site().backend == 'local' and hold.SITE.backend == 'local', 'the child of A2 stands under the site file of a local machine: %s' % siteconf.site().backend
    assert not (run / 'stamp.json').exists() and not hold.local_run(run), 'the run of A2 has no stamp and is never made local'
    today('A2', 'UNDER THE SITE FILE OF A LOCAL MACHINE (backend %s)' % siteconf.site().backend)
    Path.exists = real_exists
else:
    MADE = P.made_local(tree, run, pinned=True)
    hold.STARTED.clear()
    assert siteconf.made(run, fresh=True).get('backend') == 'local' and hold.local_run(run)
    n, waited, pauses, asked, t0 = end(True)
    assert (n, waited, pauses, asked) == (reference(True)[0] + 1, 0.0, [], []), (n, waited, pauses, asked)
    n, waited, pauses, asked, t0 = end(False)
    base = reference(False)
    assert waited == base[1] + STILL and n == base[0] + 1 + int(STILL / PAUSE), \
        'a local run waits on by what stood still (%.0f s) and no longer: %d looks in %.0f s; the reference %s' % (STILL, n, waited, base)
    assert asked and all(r == str(run) and abs(since - t0) < 1e-3 for r, since in asked), \
        'what stood still is counted from the beginning of the wait: %s (the wait began at %r)' % (asked, t0)
    print('B ok: a local run (%s): two looks when the record is there; when it never comes the wait is %.0f s and what stood still since it began '
          '(%.0f s), %d looks' % (MADE, base[1], STILL, n), flush=True)
    Path.exists = real_exists
