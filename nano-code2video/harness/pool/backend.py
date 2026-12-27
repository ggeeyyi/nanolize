# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Where the jobs of a pool run: the seam between the supply and whatever starts a worker.

The supply knows one way to get a worker: it sends a request and reads the answer (supply.slurm). With the site
key `backend` left out, or "slurm", the request is a Slurm command and nothing here is loaded. With another value
the same request, the same list of words, is handed to the adapter of that backend, here. So everything above the
seam (which worker is ordered and when, the ledger, the limits, the probe of a hold, taking orders back, `stop`)
is one program for every backend, and a backend is one function.

The contract of an adapter: request(cmd, timeout=60) -> an object with returncode, stdout, stderr.

  cmd = ['sbatch', ... '-J', NAME, '--comment', MARK, '-o', LOG, '--export=ALL,K=V,...', SCRIPT, ARG...]
        Start `bash SCRIPT ARG...` as one job: the K=V added to the environment of the caller, the output in LOG
        (`%j` in it is the id). stdout: the id, digits only. A job that could not be started: returncode not 0
        and the reason in stderr. Options that ask a cluster for resources (-A, -p, --gres, -c, --mem) may be
        ignored; `-t MINUTES` is the longest the job may live.
        The worker of a pool is such a job: SCRIPT is node/head.sh, ARG are POOL and MINUTES, MARK is the pool's
        mark (c2v:NAME:xxxxxx). The node agent names itself by SLURM_JOB_ID, else by its own process id
        (node/agent.py JOB), and the supply finds a worker by the id in the name of its heartbeat file (POOL/nodes/
        HOST-ID.json). So an adapter either sets SLURM_JOB_ID to the id it answers, or answers the process id of
        the agent, as `local` does.
  cmd = ['sbatch', ... '--wrap', CMDLINE]
        The same for `bash -c CMDLINE`: the probe of a hold (supply.Pool.probe, node/hold.py).
  cmd = ['squeue', '-h', '-u', USER, '-o', '%i|%T|%j|%k']
        stdout: one line `ID|STATE|NAME|MARK` for every job of this user that the backend still holds. STATE is
        a Slurm word: PENDING, RUNNING, or one of supply.OVER for a job that is ending.
  cmd = ['scancel', ID...]            end those jobs: each gets SIGTERM, time to put its tasks back, then the end
  cmd = ['scancel', '--state=PENDING', ID...]      only those that have not started

What an adapter must keep, because the programs above the seam count on it:
  - A job that ends, however it ends, takes everything it started with it. Slurm does that with the job's cgroup.
    The node agent starts its sessions, its render workers and the scheduler it hosts as sessions of their own:
    without this a killed worker leaves a scheduler behind that writes the tasks of its run lost.
  - SIGTERM first. The node agent puts its running tasks back into the queue when it gets SIGTERM, and that is
    what makes `stop` and a later start lose nothing.
  - The answer comes within `timeout` seconds; a request that could not be made answers with a returncode that
    is not 0, it does not raise.
  - What it starts sees the pool's folder, the install and the site file at the same paths as the caller.

Three more words an adapter may answer; without them the supply does what it does on a cluster:
  options(a, rest, kinds) -> a   the options `supply.py POOL auto` goes by, after the adapter has had its say
                                 (a: what supply.options made of the command line `rest`; kinds: supply.KINDS)
  job(folder, rest) -> exit code the words of `supply.py FOLDER job ...`, for the adapter's own processes and for
                                 the helpers that submit one job (tools/job.sh)
  unkept(pool) -> lines          what to tell a person when nothing will start a worker for a run that goes on
                                 (gate.py asks after a resume, for a run whose stamp names this backend); [] when
                                 something will

A further backend (SSH to named machines, Kubernetes) is: one more value in siteconf.BACKENDS, one more module
beside local.py with request(), one more line in ADAPTERS. Its request() turns the four requests into its own
(ssh HOST bash SCRIPT ..., a Job object) and keeps the four promises above. What it needs from the site file is
a group of its own, read as the group `local` is (siteconf.LOCAL). The rest of this install does not name a
backend: it asks siteconf.site().backend != 'slurm' where a cluster's habit has no meaning, and this module for
everything else. docs/BACKENDS.md says the same for people.

A library: supply.py has the command line."""
import siteconf
import local

ADAPTERS = {'local': local.request}             # backend: its request()
OPTIONS = {'local': local.options}              # backend: what `auto` may order (optional)
JOBS = {'local': local.job}                     # backend: the words of `supply.py FOLDER job ...` (optional)
UNKEPT = {'local': local.unkept}               # backend: the lines that say that nothing will start a worker (optional)


def name():
    """The backend of the site in force. Stops for one that has no adapter here."""
    b = siteconf.site().backend
    if b not in ADAPTERS:
        raise SystemExit('the site file names the backend `%s`: this install has an adapter for %s only (pool/backend.py)'
                         % (b, ', '.join('`%s`' % k for k in sorted(ADAPTERS))))
    return b


def request(cmd, timeout=60):
    """One request of the supply, answered by the adapter of the site's backend."""
    return ADAPTERS[name()](cmd, timeout)


def options(a, rest, kinds):
    """The options of `auto` on this backend."""
    b = name()
    return OPTIONS[b](a, rest, kinds) if b in OPTIONS else a


def job(folder, rest):
    """`supply.py FOLDER job ...` on this backend: the exit code."""
    b = name()
    if b not in JOBS:
        raise SystemExit('the backend `%s` has no jobs of its own to speak of' % b)
    return JOBS[b](folder, rest)


def unkept(pool, backend=None):
    """The lines that say that nothing will start a worker for this pool, or []. backend: the one to ask (gate.py
    names the backend of the run's stamp); without it, the site's."""
    b = name() if backend is None else backend
    return UNKEPT[b](pool) if b in UNKEPT else []
