# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""One test of the backend `local` at a time on a machine: the lock such a test takes before it starts a job.

pool/local.py looks at every process of this user that the machine shows in its own PID namespace: jobs() lists
their supervisors, and sweep() ends every process that carries C2V_LOCAL_JOB=N while no supervisor of a job N is
alive. Two tests that start local jobs at the same moment directly on one machine (on a cluster: in two jobs of one
account on one node) therefore see each other's jobs, and the sweep of one ends what a dead job of the other left
on purpose. A test that starts local jobs, starts a process with C2V_LOCAL_JOB in its environment, or asks for a
sweep (`supply.py POOL job stop`, also through `tools/launch.sh POOL stop` on a local site), begins with

    import _local_lock
    LOCK = _local_lock.take('port_PR1_jobs')

and holds the lock until its process ends. The lock is an flock: a test that is killed gives it back.

- The lock is ONE file for this user on this machine, PATH below: not below TMPDIR, which differs from runner to
  runner, and not in /dev/shm. Its one line says who took it last.
- A sandbox with a /tmp and a PID namespace of its own (tests/ck.sh) has a lock of its own and needs no more:
  jobs() and sweep() end at the PID namespace.
- A test waits up to WAIT seconds: 600, and less under a runner that gives one test less than 720 s (CK_LIMIT, the
  variable of tests/ckloop.sh: its limit minus 120 s, at least 5 s). So the wait ends before a runner's limit for
  the test (900 s in tests/ckloop.sh), and the test itself can say why it did not run. (Every test that takes the
  lock waits its own WAIT seconds for a holder that never ends.)
- A test that did not get the lock ends with ONE line on stderr, its last, which begins with the words `NOT RUN`
  and names the test, the lock, the seconds and the holder; and with the exit code 124. That is no result about
  the tree: the test did not start. What a reader of a runner then sees:
    - a runner outside the tree (a lane of tests run directly on a machine): the exit code 124 together with a
      last line that begins `NOT RUN`. It counts such a run apart: not passed, not failed, not stopped at its limit.
    - tests/ckloop.sh knows three results (passed; the exit code 124, which it prints as `NAME FAIL N s (stopped at
      its limit of 900 s)` and counts under `timed out`; failed). It would print that line, the `NOT RUN` sentence
      among the six lines below it, `timed out 1` and RESULT FAIL: "stopped at its limit" is then not true (the
      test stopped at the lock's wait), and only the sentence tells the run from a failed tree. It does not meet
      this where it runs: in the sandbox of tests/ck.sh the lock is the sandbox's own and nobody else holds it.
- Nothing is printed when the lock is free; one line on stderr when the test had to wait.
- Whoever starts such a test must not hold the same lock around it (the test would wait for its own starter).

The lock's own test is part 5 of tests/more/port_PR1_twopools.py."""
import fcntl
import os
import stat
import sys
import time

PATH = '/tmp/c2v-local-tests-%d.lock' % os.getuid()


def _wait(limit=None):
    """The seconds a test waits for the lock: 600, and less under a runner whose limit for one test is short."""
    try:
        limit = float(os.environ.get('CK_LIMIT') or 900) if limit is None else float(limit)
    except ValueError:
        limit = 900.0
    return max(5.0, min(600.0, limit - 120.0))


WAIT = _wait()


def _open(path):
    try:
        fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    except OSError as e:
        raise SystemExit('_local_lock: the lock file %s cannot be opened (%s; a link is not followed): no test of the backend `local` '
                         'is started' % (path, e.strerror))
    st = os.fstat(fd)
    if st.st_uid != os.getuid() or not stat.S_ISREG(st.st_mode):
        os.close(fd)
        raise SystemExit('_local_lock: the lock file %s is not a plain file of this user: no test of the backend `local` is started' % path)
    return fd, st


def take(who, wait=None, path=None):
    """Take the lock for the test `who`; returns the open file (keep it: the lock goes when it is closed)."""
    path, wait, t0 = PATH if path is None else path, WAIT if wait is None else wait, time.time()
    while True:
        fd, st = _open(path)
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.time() - t0 > wait:
                    try:
                        holder = os.pread(fd, 300, 0).decode('utf-8', 'replace').strip()
                    except OSError:
                        holder = ''
                    os.close(fd)
                    print('NOT RUN %s: another test of the backend `local` held the lock %s for the %d s this test waits (%s). '
                          'This is no result about the tree: run the test again' % (who, path, wait, holder or 'it left no word'),
                          file=sys.stderr, flush=True)
                    raise SystemExit(124)               # (the one code tests/ckloop.sh does not count as a failed test; see above)
                time.sleep(0.5)
        try:                                            # (the file may have been removed and made again during the wait)
            now = os.stat(path, follow_symlinks=False)
            same = (now.st_dev, now.st_ino) == (st.st_dev, st.st_ino)
        except OSError:
            same = False
        if same:
            break
        os.close(fd)
    os.ftruncate(fd, 0)
    os.pwrite(fd, ('%s, pid %d, since %s\n' % (who, os.getpid(), time.strftime('%F %T'))).encode(), 0)
    if time.time() - t0 > 1:
        print('_local_lock: %s waited %.0f s for the lock %s' % (who, time.time() - t0, path), file=sys.stderr, flush=True)
    return fd
