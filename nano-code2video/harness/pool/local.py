# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The backend `local`: the jobs of a pool are processes of this machine. No scheduler is asked, no Slurm command
is run and no SLURM_* variable of a scheduler is needed. This module reads none and sets none: it takes those of
its caller out of the environment of what it starts. One such variable is still set, further on: the node agent
gives each render worker it starts a SLURM_JOB_ID (node/agent.py: the agent's own process id where no scheduler
gave it one), as on a cluster. backend.py has the contract this module keeps; docs/BACKENDS.md says the same for
people.

A job. `sbatch ... SCRIPT ARG...` starts `bash SCRIPT ARG...` at once, in a session of its own: the environment of
the caller without its SLURM_* and SBATCH_* variables, plus the K=V of --export, plus C2V_LOCAL_JOB=ID; the output
in the file of -o. The id is the process id of that bash. node/head.sh ends in `exec python agent.py`, so the id of
a worker is the process id of its node agent, the one its heartbeat is named with. A job is never PENDING: it
runs, or it could not be started and the request says why. `-t` is kept: a job that lives longer is ended.

The supervisor. Every job is the child of a small process that waits for it and does four things.
  1. It is what `squeue` lists. Its command line is `python -B INSTALL/pool/supply.py FOLDER job ID NAME MARK STATE
     LIMIT ...`, so the jobs of this user are read from /proc, with no file that could go stale. A job whose
     own process has ended while the supervisor still tidies up is COMPLETING.
  2. `scancel` sends the supervisor SIGTERM. It sends the job SIGTERM (the node agent then puts its running tasks
     back into the queue), waits KILL_WAIT seconds for it, and ends it.
  3. When the job has ended, however it ended, it ends everything the job started and that is still there. It can,
     because it has asked the kernel to be given the orphans of its family (PR_SET_CHILD_SUBREAPER): the sessions,
     the render workers and the scheduler of a node agent are sessions of their own and would otherwise be left
     behind by an agent that was killed. On a cluster the job's cgroup does this.
  4. It keeps the record of the job, FOLDER/job-ID.json: what was started, the stamp of the site, `alive` (a time,
     renewed every TICK seconds: the job's last sign of life), and at the end `end`, `rc`, `how`, `ended_too` (the
     processes it had to end). FOLDER is POOL/local for a job whose log is in POOL/log, and <local.state>/jobs for
     any other job.
Only processes of this user and of this PID namespace are ever listed, signalled or ended: a box on the same host
keeps its own jobs.
If the supervisor itself is killed the job gets SIGTERM from the kernel (PR_SET_PDEATHSIG) and stops as after a
`scancel`; what it leaves behind is found by the mark C2V_LOCAL_JOB in its environment and ended by the next
request (sweep): SIGTERM, and five seconds later SIGKILL for a process that is still the same one (its start time
and its mark are read again: an id that has gone to another process meanwhile is left alone). If the machine goes
down nothing is left to end, and the record keeps the last sign of life.

The worker of a pool (MARK c2v:NAME:xxxxxx; its first argument is the pool).
  - One at a time on a site: it holds every GPU the site names. A second one is refused with the id of the first.
    (A variant made by `variant.py --submit` is a worker of no pool, MARK c2v::NAME, and counts.)
  - It has no end: its MINUTES are what the site's table of kinds says, ten years.
  - The break (rule B, node/hold.py breaks()): the time the pool has no worker, in which none of its clocks runs.
    A worker's sign of life is its heartbeat, POOL/nodes/NODE.json, field `t` (node/agent.py writes it every 5 s);
    the supervisor reads it once a second. A break starts at the last heartbeat the worker gave, whether the
    person stopped it, it was cancelled, it reached its time limit or it was killed: the supervisor writes
    POOL/hold.break when the job has ended. It ends at the first heartbeat of the next worker: that worker's
    supervisor closes it into POOL/holds/break-START-END.json and puts `first` into the job's record. So a job
    that still measures the machine, or whose worker never gives a sign, leaves the break open. For a worker that
    left no word (killed with its supervisor, the machine went down) the break starts at the later of the
    heartbeat it left and the last tick of its record, never at the moment the next job found it. Two breaks
    that touch are one. A worker that runs NO_SIGN seconds without any heartbeat: the break ends at the moment it
    was let go and POOL/alarm.log says so, so that no clock stands still under a worker that works.
  - A pool with the file POOL/fake is a test pool (node/hold.py: its probe asks no model). Its worker is started
    with PILOT_FAKE=1 and without PILOT_STARTS: every session is the stand-in, no model is asked, no login is
    read, and it takes no start slot from the pools that do real work.
  - A job makes the empty folder <blender.gpu_cache>/ComputeCache if it is not there (a session's home is given a
    copy of it, common/lib.py; on a cluster the first render worker made it long ago).
  - The machine is measured, and its GPU cache filled, before the worker starts. A session gets a copy of that
    folder when it is made and never writes back, so on a new machine every session that renders would build the
    render kernels again for itself (about five minutes each), on its own clock. The job of a pool's worker
    therefore asks node/machine.py first (machine.refresh(POOL, the site's keys): the measuring of this machine,
    whose first render builds the kernels into the shared folder), in a process of its own, `supply.py POOL job
    fill`, and lets the worker go when that has ended: no task is taken before. machine.refresh renders only when
    the pool has no measurement, or the folder is empty or was filled for another driver, Blender or set of
    cards. The record gets `cache`: {fill: filled | there | not made | failed | stopped, took_s, first_s,
    per_sample_s, factor, driver, blender, why}; while it lasts, fill is `filling` with `since`, the job is
    listed as RUNNING and `job list` says that the machine is being measured and for how long; afterwards it
    says the numbers. A test pool renders on the cards of the machine as a real pool does, and is measured in the
    same way. Not made (unmeasured(): decided before any process is started, and said nowhere else): in an install
    without node/machine.py; in a test pool whose cards are pretended (PILOT_FAKE with PILOT_TEST_GPUS: there is no
    card to measure); in a test pool of an install whose site table has no key `local.gpus` (no site file can name
    a card there). The process that measures answers `filled`, `there` or `failed`, never `not made`. Failed
    (machine.MachineError: no card, no Blender, a render that did not come, a card with too little memory; or
    node/machine.py could not be loaded, or it measured without a render, or its measuring ended with an error; or
    the measuring could not begin: its process could not be started, or the job's log could not be made or opened):
    the worker is NOT started, since its sessions would only fail, or would work on a machine that nobody measured
    (on cards, limits and a speed of an earlier day, or with a cache that nothing filled); the job ends
    with how `the machine cannot be used`, the record, the job's log (where there is one), `job list` and
    POOL/alarm.log say why, and a new worker is refused for RETRY seconds, so that the supply measures again
    every ten minutes and not at every round.

What of a cluster's machinery has no part here, and is not half used. The shared clock of requests (nothing waits
on <local.state>/.last_request; the start slots of sessions beside it are used as on a cluster). The account, the
partitions and the request of a kind: they are in the request and are not read. Orders that wait in a queue, what
the queue delivered lately, the lead ahead of a farm, frames-only jobs that may be preempted, a CPU node beside
the GPU nodes, a node that hands its work on before its time is up: options() takes these out of `auto`, which
then keeps exactly one worker and asks for the jobs that live at every round. What stays, because one worker
needs it as much as many: heartbeats, the queue of tasks, tasks that go back to the queue when a worker ends, the
terms by which a scheduler that died is started again, the holds and their probe.

Who starts the worker again. The supply (`supply.py POOL auto`, started by `tools/launch.sh POOL supply`) and
nobody else: a supervisor ends with its job. When the only run of a pool stops to wait for a person, its worker
ends by itself (node/agent.py), the supply stays up and orders nothing, and when the run is let go on it orders a
node at its next look, which on this machine is a new local job (supply.py, the rules of a cluster). So a run goes
on after its marker's resume command with no other command, as long as the supply lives. It does not live after
`tools/launch.sh POOL stop`, or after the machine was started again: unkept() says so, with the one command, in
`job list` (the launcher's `status`), in `job supply` (the launcher's `resume`) and, for a run whose stamp names
this backend, in the resume command of the marker (gate.py). The launcher's `resume` of such a run that waited
says them twice, once from each: a known limit, kept, because twice is the safe side of not at all.

A library: supply.py has the command line (`supply.py FOLDER job ...`, job() below)."""
import ctypes
import json
import os
import re
import select
import shlex
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

import c2vtree
import hold
import idle
import siteconf

VERB = 'job'                 # supply.py FOLDER job ...
MARK = 'C2V_LOCAL_JOB'       # in the environment of everything a local job starts: the id of the job
KILL_WAIT = 30.0             # seconds a job has between SIGTERM and its end (Slurm's KillWait)
SWEEPS = 3                   # `job stop`: how many sweeps in a row may find something that a dead job left, before it gives up
TICK = 10.0                  # seconds between two signs of life in a job's record
LOOK = 1.0                   # seconds between two looks at the heartbeat of a job's worker
NO_SIGN = 120.0              # seconds a worker may run without a heartbeat before the break it should end is ended for it (node/agent.py DEAD_AFTER)
RETRY = 600.0                # seconds before a machine that could not be measured is measured again
LEAVE = 10.0                 # seconds the launcher gives a supervisor that refused the job to leave, before the caller has the refusal
UNUSABLE = 'the machine cannot be used'      # `how` of the job of a worker that was never let go for that reason
FLAGS = {'--parsable', '--exclusive', '--requeue', '--no-requeue', '--hold', '-H', '--wait', '-W', '--overcommit', '-O', '--oversubscribe',
         '-s', '--contiguous', '--no-kill', '-k', '--quiet', '-Q', '--verbose', '-v', '--test-only', '--ignore-pbs', '--reboot',
         '--spread-job', '--use-min-nodes', '--nice', '--get-user-env', '--propagate', '--help', '-h', '--usage', '--version', '-V'}
#                                                    sbatch options that take no value, or one only after `=`; every other option takes one
WORDS = {'-J': 'name', '--job-name': 'name', '--comment': 'mark', '-o': 'log', '--output': 'log', '--export': 'export', '--wrap': 'wrap',
         '-t': 'time', '--time': 'time', '-D': 'chdir', '--chdir': 'chdir'}       # the options a local job goes by
SIZES = ('-A', '--account', '-p', '--partition', '-q', '--qos', '-N', '--nodes', '-n', '--ntasks', '-c', '--cpus-per-task', '--mem', '--mem-per-cpu',
         '--gres', '-G', '--gpus', '-w', '--nodelist', '-x', '--exclude', '-C', '--constraint')       # what a job asks of a cluster's supply: `job submit` reads these and enforces none
KEEP = ('--no-notify', '--notify-quiet', '--poll', '--probe', '--max-claude')     # the options of `auto` that mean something on one machine
POOL_MARK = re.compile(r'c2v:[^:]+:[0-9a-f]{6}$')                                 # supply.Pool.tag


def res(rc, out='', err=''):
    """An answer in the shape of supply.Res."""
    return subprocess.CompletedProcess([], rc, out, err)


def state_dir():
    """<local.state> of the site in force."""
    return os.path.abspath(os.path.expanduser(siteconf.site().flat['local.state']))


def state_refused(path=None):
    """Why the folder of `local.state` cannot be used, or None. It holds the records and the logs of this machine's
    jobs. A folder that is there and belongs to another user, or that the group or others may write, is refused:
    somebody else on this machine could rename what lies in it, or put a link in its place. A folder that is not
    there is made for this user alone (_mkdir). Only the folder itself is looked at, not the ones above it."""
    path = state_dir() if path is None else path
    try:
        st = os.stat(path)
    except OSError:
        return None
    if st.st_uid == os.getuid() and not st.st_mode & 0o022:
        return None
    return ('the folder of the site key `local.state`, %s, is not this user\'s alone (mode %04o, owner uid %d): another user of this '
            'machine could rename or replace what lies in it. Take that right away (chmod go-w %s) or name another folder in the '
            'site file; no job of this machine is started' % (path, st.st_mode & 0o7777, st.st_uid, path))


def _mkdir(path):
    """Make a folder, and the folders above it that are not there. The topmost one that has to be made is made for
    this user alone (0700): on a machine that others use too, /tmp is theirs as well, and nothing below a folder of
    this backend is for them (records, logs, the cache). A folder that is there is left as it is."""
    path = os.path.abspath(path)
    if os.path.isdir(path):
        return
    top = path
    while not os.path.isdir(os.path.dirname(top)) and os.path.dirname(top) != top:
        top = os.path.dirname(top)
    try:
        os.mkdir(top, 0o700)
    except FileExistsError:                             # (made by somebody else in this moment: it is theirs)
        pass
    os.makedirs(path, exist_ok=True)


# ---------------------------------------------------------------- what /proc says

def _procs():
    """{pid: (parent, state letter, start time in clock ticks)} of every process this machine shows."""
    out = {}
    for name in os.listdir('/proc'):
        if not name.isdigit():
            continue
        try:
            with open('/proc/%s/stat' % name, 'rb') as f:
                text = f.read().decode('ascii', 'replace')
            f = text[text.rindex(')') + 2:].split()
            out[int(name)] = (int(f[1]), f[0], int(f[19]))
        except (OSError, ValueError, IndexError):
            continue
    return out


def _argv(pid):
    try:
        with open('/proc/%d/cmdline' % pid, 'rb') as f:
            return [a.decode('utf-8', 'replace') for a in f.read().split(b'\0')[:-1]]
    except OSError:
        return []


def _mark(pid):
    """The job a process says it belongs to (C2V_LOCAL_JOB in its environment), or None. Only the processes of this
    user can be asked."""
    try:
        with open('/proc/%d/environ' % pid, 'rb') as f:
            for item in f.read().split(b'\0'):
                if item.startswith(MARK.encode() + b'='):
                    return item[len(MARK) + 1:].decode('ascii', 'replace')
    except OSError:
        pass
    return None


def _same(pid, born, mark):
    """Whether this id still names the process that was looked at before: its start time (clock ticks) and its mark.
    An id alone does not say it: when a process has ended, its id is free for any other process of the machine."""
    try:
        with open('/proc/%d/stat' % pid, 'rb') as f:
            text = f.read().decode('ascii', 'replace')
        return int(text[text.rindex(')') + 2:].split()[19]) == born and _mark(pid) == mark
    except (OSError, ValueError, IndexError):
        return False


def _ns(pid='self'):
    """The PID namespace of a process (None when it cannot be asked). Only the processes of this one are this
    machine's: a box on the same host has its own ids, and its jobs are not ours to list or to end."""
    try:
        return os.readlink('/proc/%s/ns/pid' % pid)
    except OSError:
        return None


def _family(root, procs):
    """Every process below `root`: its children, theirs, and so on."""
    kids = {}
    for pid, p in procs.items():
        kids.setdefault(p[0], []).append(pid)
    out, todo = [], [root]
    while todo:
        for k in kids.get(todo.pop(), []):
            out.append(k)
            todo.append(k)
    return out


def jobs(procs=None):
    """The local jobs of this user that have a supervisor, read from /proc: [dict(job, sup, folder, name, mark, state,
    limit, running, born)]. running: the job's own process is alive; born: when the supervisor started (clock ticks)."""
    procs = _procs() if procs is None else procs
    out, me, here = [], os.getuid(), _ns()
    for pid in procs:
        a = _argv(pid)
        i = next((i for i, w in enumerate(a[:-1]) if os.path.basename(w) == 'supply.py'), None)
        if i is None or len(a) < i + 8 or a[i + 2] != VERB or not a[i + 3].isdigit():
            continue
        try:
            if os.stat('/proc/%d' % pid).st_uid != me or _ns(pid) != here:
                continue
        except OSError:
            continue
        w = procs.get(int(a[i + 3]))
        out.append(dict(job=int(a[i + 3]), sup=pid, folder=a[i + 1], name=a[i + 4], mark=a[i + 5], state=a[i + 6], limit=a[i + 7],
                        running=bool(w and w[0] == pid and w[1] != 'Z'), born=procs[pid][2]))
    return out


def _kill(pid, sig):
    try:
        os.kill(pid, sig)
        return True
    except OSError:
        return False


def sweep(end=True):
    """End what dead jobs left behind: every process of this user that carries the mark of a job that has no
    supervisor any more. (A supervisor ends its own family; this is for a supervisor that was killed.) Returns the
    processes that were ended. end=False: only the look; returns what a sweep would end now.
    Two looks at /proc, in this order: first the marks, then the supervisors. A job's own process carries its mark
    only from the moment its supervisor lets it go, and a supervisor is listed (jobs()) before that moment. So a
    mark seen in the first look belongs to a job whose supervisor, if it lives, is in the second: a job that starts
    while somebody sweeps is never taken for what a dead job left. (A list of the jobs made BEFORE the marks are
    read does not give that: a job started between the two would be marked and not in the list.) What a dead job
    left is taken at this sweep or at the next one: its mark stays, and no supervisor of it comes back."""
    here = _ns()
    marks = {}
    for pid in _procs():
        m = _mark(pid)
        if m and _ns(pid) == here:
            marks[pid] = m
    procs = _procs()
    live = jobs(procs)
    ids = {str(j['job']) for j in live}
    safe = {os.getpid()}
    p = os.getpid()
    while p in procs and procs[p][0] not in safe:      # whoever asks is never swept, nor what it was started by
        p = procs[p][0]
        safe.add(p)
    for j in live:
        safe.add(j['sup'])
        safe.update(_family(j['sup'], procs))
    # (looked at once more: the process id may belong to another process by now)
    left = [pid for pid, m in marks.items() if pid in procs and pid not in safe and m not in ids and _mark(pid) == m]
    if not end:
        return left
    for pid in left:
        _kill(pid, signal.SIGTERM)
    t0 = time.time()
    while left and time.time() - t0 < 5 and any(os.path.exists('/proc/%d' % pid) for pid in left):
        time.sleep(0.2)
    # (and looked at once more before the second signal: in these seconds a process that ended at the first may have
    # given its id to another process of this user. Only what is still the process that was told to end is ended.)
    for pid in left:
        if _same(pid, procs[pid][2], marks[pid]):
            _kill(pid, signal.SIGKILL)
    return left


# ---------------------------------------------------------------- the request, read

def _order(cmd, said=None):
    """What an sbatch command line asks for: the options a local job goes by, the script and its arguments.
    `said`, a list, gets every option that was read, kept or not."""
    o, i = dict(args=[]), 1
    while i < len(cmd):
        w = cmd[i]
        if w == '--' or not w.startswith('-') or w == '-':
            rest = cmd[i + 1:] if w == '--' else cmd[i:]
            if rest:
                o['script'], o['args'] = rest[0], list(rest[1:])
            break
        if w.startswith('--'):
            key, eq, val = w.partition('=')
            if not eq and key not in FLAGS:
                i += 1
                val = cmd[i] if i < len(cmd) else ''
        else:
            key, val = w[:2], w[2:]
            if not val and key not in FLAGS:
                i += 1
                val = cmd[i] if i < len(cmd) else ''
        if key in WORDS:
            o[WORDS[key]] = val
        if said is not None:
            said.append(key)
        i += 1
    return o


def _in_script(path, said=None):
    """The options a job script names for itself in its #SBATCH lines (sbatch reads them; the command line wins)."""
    o = {}
    try:
        with open(path, errors='replace') as f:
            for n, line in enumerate(f):
                if line.startswith('#SBATCH'):
                    o.update({k: v for k, v in _order(['sbatch'] + shlex.split(line[7:], comments=True), said).items() if k != 'args'})
                elif n and line.strip() and not line.startswith('#'):
                    break
    except (OSError, ValueError):
        pass
    return o


def _export(text):
    """--export=ALL,K=V,...: (does the job get the caller's environment, {K: V}). A piece that is not NAME=VALUE
    belongs to the value before it, so a value may hold commas (CUDA_VISIBLE_DEVICES=0,1); before the first K=V it
    is ALL, NONE or the name of a variable of the caller."""
    inherit, env, last = text is None, {}, None
    for piece in (text or '').split(','):
        k, eq, v = piece.partition('=')
        if eq and re.match(r'[A-Za-z_][A-Za-z0-9_]*$', k):
            env[k], last = v, k
        elif last is not None:
            env[last] += ',' + piece
        elif piece == 'ALL':
            inherit = True
        elif piece and piece != 'NONE' and piece in os.environ:
            env[piece] = os.environ[piece]
    return inherit, env


def _seconds(text):
    """sbatch -t: MINUTES, M:S, H:M:S, D-H, D-H:M, D-H:M:S. 0: no limit (also for a word that is none of these)."""
    try:
        days, _, rest = text.rpartition('-') if '-' in text else ('0', '', text)
        n = [int(x) for x in rest.split(':')]
        if '-' in text:
            n = (n + [0, 0])[:3]
        elif len(n) == 1:
            return n[0] * 60
        elif len(n) == 2:
            n = [0] + n
        return ((int(days) * 24 + n[0]) * 60 + n[1]) * 60 + n[2]
    except (ValueError, IndexError, AttributeError):
        return 0


def spec_of(cmd):
    """The job an sbatch command line asks for, as the launcher and the supervisor need it."""
    o = _order(cmd)
    if o.get('wrap') is None and not o.get('script'):
        raise ValueError('no script and no --wrap in the request')
    if o.get('wrap') is None:
        o = dict(_in_script(o['script']), **o)
    name = o.get('name') or ('wrap' if o.get('wrap') is not None else os.path.basename(o['script']))
    state = state_dir()
    refused = state_refused(state)
    if refused:
        raise ValueError(refused)
    log = o.get('log') or os.path.join(state, 'job-logs', '%x-%j.out')
    log = os.path.abspath(os.path.join(o.get('chdir') or os.getcwd(), log.replace('%x', name)))
    folder = os.path.join(os.path.dirname(os.path.dirname(log)), 'local') if os.path.basename(os.path.dirname(log)) == 'log' else os.path.join(state, 'jobs')
    inherit, env = _export(o.get('export'))
    mark = o.get('mark') or ''
    worker = mark.startswith('c2v:')
    pool = os.path.abspath(o['args'][0]) if worker and POOL_MARK.match(mark) and o.get('args') else None
    unset = []
    if pool and os.path.exists(os.path.join(pool, 'fake')):        # a test pool: stand-in sessions, and no start slot of the real pools
        env.setdefault('PILOT_FAKE', '1')
        unset.append('PILOT_STARTS')
    return dict(name=name, mark=mark, log=log, folder=folder, state=state, inherit=inherit, env=env, unset=unset, wrap=o.get('wrap'),
                script=None if o.get('wrap') is not None else os.path.abspath(os.path.join(o.get('chdir') or os.getcwd(), o['script'])),
                args=o['args'] if o.get('wrap') is None else [], limit=_seconds(o.get('time') or ''), cwd=o.get('chdir') or os.getcwd(),
                worker=worker, pool=pool, supply=str(c2vtree.find('supply.py')))


# ---------------------------------------------------------------- the adapter (backend.py)

def request(cmd, timeout=60):
    """One request of the supply, answered on this machine. The contract is in backend.py."""
    try:
        if cmd and cmd[0] == 'sbatch':
            return _submit(cmd, timeout)
        if cmd and cmd[0] == 'squeue':
            live = jobs()
            sweep()
            return res(0, ''.join('%d|%s|%s|%s\n' % (j['job'], 'RUNNING' if j['running'] else 'COMPLETING', j['name'], j['mark']) for j in live))
        if cmd and cmd[0] == 'scancel':
            ids = {w for w in cmd[1:] if w.isdigit()}
            live = jobs()
            if '--state=PENDING' not in cmd:           # (no local job is ever PENDING)
                for j in live:
                    if str(j['job']) in ids:
                        _kill(j['sup'], signal.SIGTERM)
            sweep()
            return res(0)
    except (OSError, ValueError) as e:
        return res(1, '', 'local backend: %s' % (e,))
    return res(1, '', 'not a scheduler command')


def _held(spec, live):
    """The worker that holds this site's GPUs, when `spec` asks for another one."""
    return next((j for j in live if spec['worker'] and j['mark'].startswith('c2v:') and j['state'] == spec['state']), None)


def _one(j):
    """Why a second worker is not started."""
    if not j['running']:
        return 'job %d (%s, %s), the worker this machine had, is still ending: a moment later' % (j['job'], j['name'], j['mark'])
    return ('this machine has one worker at a time and job %d (%s, %s) is it; stop its pool first, or add the work to that pool'
            % (j['job'], j['name'], j['mark']))


def _submit(cmd, timeout):
    spec = spec_of(cmd)
    j = _held(spec, jobs())
    if j:
        return res(1, '', 'not started: ' + _one(j))
    for _ in range(8):
        try:
            p = subprocess.run([sys.executable or 'python3', '-B', spec['supply'], spec['folder'], VERB, 'start'], input=json.dumps(spec),
                               capture_output=True, text=True, timeout=timeout, start_new_session=True)
        except subprocess.TimeoutExpired:
            return res(124, '', 'no answer within %d s' % timeout)
        word, _, text = p.stdout.strip().partition(' ')
        if word == 'ok' and text.isdigit():
            return res(0, text + '\n')
        if word != 'again':                             # (again: the process id had been a job of this folder before)
            return res(1, '', 'not started: %s' % (text or p.stderr.strip()[-300:] or 'the launcher said nothing'))
    return res(1, '', 'not started: no process id that was not a job of %s before' % spec['folder'])


def options(a, rest, kinds):
    """What `supply.py POOL auto` goes by on one machine: exactly one worker, of the first kind of the table that
    runs sessions; no CPU node, no frames-only job, no limit to wait behind; the jobs that live are asked for at
    every round (the request costs nothing here), so a worker that died is seen within a minute and started again.
    The options that shape a cluster's supply are refused, so that nobody believes they did something."""
    odd = [w for w in rest if w.startswith('--') and w not in KEEP]
    if odd:
        raise SystemExit('on the backend `local` the supply keeps one worker on this machine and takes no option that shapes a cluster\'s '
                         'supply: %s (it takes: %s)' % (' '.join(odd), ' '.join(KEEP)))
    kind = next((k for k, v in kinds.items() if v[2] and not v[3].get('PILOT_FARM_ONLY')), None)
    if kind is None:
        raise SystemExit('on the backend `local` no kind of node of this site runs sessions on a GPU (the kinds: %s)' % ' '.join(kinds))
    a.update(chain=[(kind, 1)], sess_kind='%s:1' % kind, alt_kind=kind, max_sess=1, max_pending_sess=1, max_farm=0, farm_gpus=0, cpu=False,
             max_gpus=0, check=min(a['check'], 0.5))
    return a


# ---------------------------------------------------------------- the launcher and the job (supply.py FOLDER job start)

def _prctl(option, value):
    try:
        return ctypes.CDLL(None, use_errno=True).prctl(option, value, 0, 0, 0) == 0
    except (OSError, AttributeError):
        return False


def _env(spec):
    """The environment of the job: the caller's without its SLURM_* and SBATCH_* variables (or none of it), plus the
    K=V of --export, without what a test pool must not have."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(('SLURM_', 'SBATCH_'))} if spec['inherit'] else {}
    env.update(spec['env'])
    for k in spec['unset']:
        env.pop(k, None)
    return env


def _run_job(spec, go, parent):
    """(the job's own process, forked by the supervisor-to-be) Wait for the word, then become `bash SCRIPT ARG...`."""
    try:
        os.setsid()
        if os.read(go, 1) != b'g':                      # the supervisor did not let it go: nothing was started
            os._exit(0)
        os.close(go)
        me = os.getpid()
        log = spec['log'].replace('%j', str(me))
        _mkdir(os.path.dirname(log))
        fd = os.open(log, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
        os.dup2(fd, 1)
        os.dup2(fd, 2)
        os.dup2(os.open(os.devnull, os.O_RDONLY), 0)
        env = _env(spec)
        env[MARK] = str(me)
        env.setdefault('PATH', '/usr/local/bin:/usr/bin:/bin')
        _prctl(1, signal.SIGTERM)                       # PR_SET_PDEATHSIG: a job whose supervisor is killed stops as after a cancel
        if os.getppid() != parent:
            os._exit(0)
        os.chdir(spec['cwd'])
        argv = ['bash', '-c', spec['wrap']] if spec['wrap'] is not None else ['bash', spec['script']] + list(spec['args'])
        os.execvpe('bash', argv, env)
    except BaseException as e:                          # (also SystemExit: this process must never return into the launcher's code)
        try:
            os.write(2, ('local job: could not start: %r\n' % (e,)).encode())
        except OSError:
            pass
        os._exit(127)


def _start(spec):
    """(the launcher, a short process) Fork the supervisor-to-be, which forks the job, held back, and then becomes
    the supervisor; print what the supervisor answers: `ok ID`, `again`, or `no REASON`. A `no` is printed when the
    supervisor that gave it has left (it leaves by itself: refuse()), so that the caller, which may look at the
    jobs at once or order again at once, does not find the refused attempt still listed (jobs()). A supervisor
    that has not left LEAVE seconds after its answer is not waited for: the answer is printed as it is."""
    go_r, go_w = os.pipe()
    ans_r, ans_w = os.pipe()
    sup = os.fork()
    if sup == 0:
        try:
            null = os.open(os.devnull, os.O_RDWR)
            for fd in (0, 1, 2):
                os.dup2(null, fd)                       # the caller waits for the end of the launcher's output: none of it is kept open
            os.close(ans_r)
            _prctl(36, 1)                               # PR_SET_CHILD_SUBREAPER: the orphans of this family come to this process
            me = os.getpid()
            w = os.fork()
            if w == 0:
                os.close(go_w)
                os.close(ans_w)
                _run_job(spec, go_r, me)
            os.close(go_r)
            _mkdir(spec['state'])
            _mkdir(spec['folder'])
            try:
                fd = os.open(os.path.join(spec['folder'], 'job-%d.json' % w), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
            except FileExistsError:                     # this id was a job of the folder before: its record is kept, another id is tried
                os.write(ans_w, b'again\n')
                os._exit(0)
            now, env = time.time(), _env(spec)
            rec = dict(job=w, name=spec['name'], mark=spec['mark'], log=spec['log'].replace('%j', str(w)), script=spec['script'], wrap=spec['wrap'],
                       args=spec['args'], pool=spec['pool'], worker=spec['worker'], limit_s=spec['limit'], state=spec['state'], host=socket.gethostname(),
                       supervisor=me, start=now, alive=now, **siteconf.stamp())
            if env.get('PILOT_FAKE') and env.get('PILOT_TEST_GPUS'):
                rec['pretend'] = env['PILOT_TEST_GPUS']     # stand-in sessions on pretended cards (node/agent.py): no card of this machine is used
            os.write(fd, json.dumps(rec, indent=1).encode())
            os.close(fd)
            for fd in (go_w, ans_w):
                os.set_inheritable(fd, True)
            os.execv(sys.executable, [sys.executable, '-B', spec['supply'], spec['folder'], VERB, str(w), spec['name'], spec['mark'], spec['state'],
                                      str(spec['limit']), str(go_w), str(ans_w)])
        except BaseException as e:
            try:
                os.write(ans_w, ('no %r\n' % (e,)).encode())
            except OSError:
                pass
            os._exit(1)
    os.close(go_r)
    os.close(go_w)
    os.close(ans_w)
    text, t0 = b'', time.time()
    while not text.endswith(b'\n') and time.time() - t0 < 50:
        if select.select([ans_r], [], [], 1.0)[0]:
            got = os.read(ans_r, 4096)
            if not got:
                break
            text += got
    if text.startswith(b'no '):
        t1 = time.time()
        while time.time() - t1 < LEAVE and time.time() - t0 < 50:
            try:
                if os.waitpid(sup, os.WNOHANG)[0]:
                    break
            except OSError:
                break
            time.sleep(0.002)
    print(text.decode('utf-8', 'replace').strip() or 'no the supervisor did not answer')
    return 0


# ---------------------------------------------------------------- the supervisor (supply.py FOLDER job ID NAME MARK STATE LIMIT GO ANS)

def _write(path, rec):
    tmp = '%s.%d.tmp' % (path, os.getpid())
    with open(tmp, 'w') as f:
        f.write(json.dumps(rec, indent=1))
    os.replace(tmp, path)


def _read(path):
    try:
        with open(path) as f:
            r = json.load(f)
        return r if isinstance(r, dict) else None
    except (OSError, ValueError):
        return None


def _sign(pool, since):
    """The latest sign of life a worker of this pool gave at the moment `since` or later: the field `t` of its
    heartbeat POOL/nodes/NODE.json (node/agent.py writes the file every 5 s, whole, and removes it when it ends by
    itself), or None. A site has one worker at a time, so a heartbeat that is not older than the moment a job's
    worker was let go is that worker's."""
    best = None
    try:
        names = os.listdir(os.path.join(pool, 'nodes'))
    except OSError:
        return None
    for n in names:
        if n.endswith('.json') and not n.startswith('.'):
            t = (_read(os.path.join(pool, 'nodes', n)) or {}).get('t')
            if isinstance(t, (int, float)) and not isinstance(t, bool) and t >= since and (best is None or t > best):
                best = float(t)
    return best


def _no_word(folder, rec, live, now):
    """The workers of this pool that ended without a word (killed with their supervisors, or the machine went
    down): their records get the end they did not write. Returns the latest of their last signs of life, or None
    when none of them had a worker that gave one. The last sign of life of such a worker is the later of the
    heartbeat it left behind and the last tick of its record, and not earlier than its first heartbeat."""
    last, ids = None, {j['job'] for j in live}
    for name in os.listdir(folder):
        if not re.match(r'job-\d+\.json$', name):
            continue
        r = _read(os.path.join(folder, name))
        if not r or r.get('end') is not None or r.get('job') in ids or r.get('mark') != rec['mark'] or not r.get('alive'):
            continue
        more = dict(end=float(r['alive']), rc=None, how='no word: its last sign of life (found by job %d)' % rec['job'], found=now)
        if r.get('first') is not None or r.get('no_sign') is not None:      # its worker had begun: the break before it was over
            begun = float(r.get('first') or r['alive'])
            more['sign'] = max(begun, float(r['alive']), min(now, _sign(r['pool'], begun) or 0.0))
            last = max(last or 0.0, more['sign'])
        _write(os.path.join(folder, name), dict(r, **more))
    return last


def _unusable(folder, mark, now):
    """The latest worker of this pool, if it was never let go because the machine could not be used: its record."""
    last = None
    for name in os.listdir(folder):
        if re.match(r'job-\d+\.json$', name):
            r = _read(os.path.join(folder, name))
            if r and r.get('mark') == mark and r.get('worker') and r.get('end') and (last is None or r.get('start', 0) > last.get('start', 0)):
                last = r
    return last if last and last.get('how') == UNUSABLE else None


def _alarm(pool, job, text):
    """One line in POOL/alarm.log, in the form of a node's own alarms (node/agent.py alarm): the date, who, the text.
    `tools/launch.sh POOL status` shows the last five, and the notes program sends every new line."""
    try:
        with open(os.path.join(pool, 'alarm.log'), 'a') as f:
            f.write('%s %s-%d %s\n' % (time.strftime('%F %T'), socket.gethostname(), job, text))
    except OSError:
        pass


def _measured_since(pool, t):
    """Whether this machine was measured after the moment t: POOL/machine.json is newer (node/machine.py writes it
    when a measurement succeeds; `tools/launch.sh POOL check` makes one at once)."""
    try:
        return os.path.getmtime(os.path.join(pool, 'machine.json')) > t
    except OSError:
        return False


def unmeasured(rec):
    """Why the job of this pool's worker does not measure the machine before its worker starts; None when it does.
    A real pool is measured. A test pool (stand-in sessions) renders on the cards of the machine as a real pool
    does and is measured too, unless its cards are pretended, or this install has no site key that names the
    cards (then no site file can say which to measure)."""
    if not c2vtree.has('machine.py'):
        return 'node/machine.py, which measures a machine and fills its cache, is not in this install'
    if rec.get('pretend'):
        return 'stand-in sessions on pretended cards (PILOT_FAKE with PILOT_TEST_GPUS): there is no card to measure'
    if (os.environ.get('PILOT_FAKE') or os.path.exists(os.path.join(rec['pool'], 'fake'))) and 'local.gpus' not in siteconf.LOCAL:
        return 'stand-in sessions (a test pool), and this install has no site key that names the cards (`local.gpus`): the machine is not measured'
    return None


def _fill_line(c):
    """The line of the job's log about the measuring of the machine: the `cache` of the job's record, in words."""
    return 'local job: the GPU cache of this machine (<blender.gpu_cache>/ComputeCache): %s after %.1f s%s' % (
        dict(filled='filled', there='was full already').get(c['fill'], c['fill']), c['took_s'], ': %s' % c['why'] if c.get('why') else '')


def _fill_start(rec):
    """(the supervisor of a pool's worker) Start the process that measures this machine and so fills its GPU cache,
    before the worker is let go. Returns (the process, the end its answer comes from, when). None: this machine is
    not to be measured (`not made`), and the worker may start. False: the measuring could not begin (`failed`: the
    job's log could not be made or opened, or the process could not be started), and the worker must NOT start.
    The two are never one answer. rec['cache'] says which, and why."""
    pool = rec['pool']
    why = unmeasured(rec)
    if why:
        rec['cache'] = dict(fill='not made', why=why)
        return None
    r, w = os.pipe()
    log = None
    try:
        env = {k: v for k, v in os.environ.items() if not k.startswith(('SLURM_', 'SBATCH_'))}
        env[MARK] = str(rec['job'])
        _mkdir(os.path.dirname(rec['log']))
        with open(rec['log'], 'ab') as log:
            p = subprocess.Popen([sys.executable, '-B', str(c2vtree.find('supply.py')), pool, VERB, 'fill', str(w)], env=env, cwd='/',
                                 stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, pass_fds=(w,), start_new_session=True,
                                 preexec_fn=lambda: _prctl(1, signal.SIGTERM))      # (it stops with a supervisor that is killed)
    except OSError as e:
        os.close(r)
        rec['cache'] = dict(fill='failed', took_s=0.0, why='%s: %r' % (
            'the process that fills the cache could not be started' if log else 'the log of the job could not be made or opened', e))
        if log:                                         # (no measuring process is there to say it in the job's log)
            try:
                with open(rec['log'], 'a') as f:
                    f.write(_fill_line(rec['cache']) + '\n')
            except OSError:
                pass
        return False
    finally:
        os.close(w)
    os.set_blocking(r, False)
    rec['cache'] = dict(fill='filling', since=time.time())
    return p, r, time.time()


def _fill_read(fill, status):
    """What the process that filled the cache answered: the `cache` of the job's record."""
    p, r, t0 = fill
    text = b''
    try:
        while True:
            got = os.read(r, 65536)
            if not got:
                break
            text += got
    except OSError:                                     # (nothing more to read now)
        pass
    os.close(r)
    p.returncode = status                               # (the supervisor has waited for it: nothing is left for Popen to wait for)
    try:
        out = json.loads(text.decode('utf-8', 'replace'))
        assert isinstance(out, dict) and out.get('fill')
    except (ValueError, AssertionError):
        out = dict(fill='failed', why='the process that fills the cache ended without an answer (wait status %s): see the job\'s log' % status)
    out.setdefault('took_s', round(time.time() - t0, 1))
    return out


def _fill(pool, fd):
    """(supply.py POOL job fill FD: a process of the job of a pool's worker, before the worker is let go) Measure
    this machine (node/machine.py), which fills its GPU cache when it has to, and answer on FD what was done."""
    t0, out = time.time(), dict(fill='failed')
    try:
        try:
            import machine                              # node/machine.py: the facts of this machine, POOL/machine.json
        except ImportError as e:                        # (the import alone: an ImportError of the measuring itself keeps its own words)
            raise SystemExit('node/machine.py could not be loaded: %s' % (e,))
        facts = machine.refresh(pool, siteconf.site().flat) or {}
        bench = facts.get('bench') or {}
        if not bench:                                   # nothing rendered: nothing built the kernels, and the speed of the machine is not known
            out['why'] = ('the machine was measured without a render (no `bench` in POOL/machine.json): its GPU cache was not filled and its '
                          'speed is not known')
        else:                                           # a benchmark of this very call rendered, and its first render built the kernels
            out = dict(fill='filled' if float(bench.get('at') or 0) >= t0 - 1 else 'there', first_s=bench.get('first_s'),
                       per_sample_s=bench.get('per_sample_s'), factor=facts.get('factor'))
        out.update(driver=facts.get('driver'), blender=facts.get('blender'))
    except SystemExit as e:                             # machine.MachineError: a machine that cannot be used, with the reason; or the one above
        out['why'] = str(e)
    except Exception as e:
        out['why'] = repr(e)
    out['took_s'] = round(time.time() - t0, 1)
    print(_fill_line(out), flush=True)
    try:
        os.write(fd, json.dumps(out).encode())
    except OSError:
        pass
    return 1 if out['fill'] == 'failed' else 0


def _supervise(folder, a):
    job, name, mark, state, limit, go, ans = int(a[0]), a[1], a[2], a[3], float(a[4]), int(a[5]), int(a[6])
    me, path = os.getpid(), os.path.join(folder, 'job-%d.json' % job)
    _prctl(36, 1)
    os.chdir('/')                                       # (it holds no folder of the caller busy)
    stop = []
    signal.signal(signal.SIGTERM, lambda *_: stop.append(time.time()))
    signal.signal(signal.SIGINT, lambda *_: stop.append(time.time()))
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    rec = _read(path) or dict(job=job, name=name, mark=mark, start=time.time())

    def answer(text):
        try:
            os.write(ans, (text + '\n').encode())
            os.close(ans)
        except OSError:
            pass

    def refuse(text):                                   # the job was never let go: it reads the end of the pipe and leaves
        os.close(held.pop())
        try:
            os.unlink(path)
        except OSError:
            pass
        answer('no ' + text)
        os.waitpid(job, 0)
        return 0

    held = [go]                                         # the end of the pipe the job waits on, until it is used
    gone = []                                           # the moment the worker of a pool was let go

    def close_break(end):                               # from the moment `end` on the pool has a worker
        try:
            took = hold.break_close(rec['pool'], end)
            if took is not None:
                rec['break_s'] = round(took, 1)         # the break this worker ends: no clock of the pool ran in it
        except OSError as e:                            # (the break stays open: the clocks stand still, no task loses time)
            rec['break_error'] = repr(e)
        try:
            _write(path, rec)
        except OSError:
            pass

    def let_go():
        if held:
            fd = held.pop()
            try:
                os.write(fd, b'g')
            except OSError:
                pass
            os.close(fd)
            if rec.get('pool'):
                gone.append(time.time())

    live = jobs()
    mine = next((j for j in live if j['sup'] == me), None)
    if rec.get('worker'):
        # One worker on a site. Two that start at the same moment both see each other here (each is in /proc under
        # its last command line before it looks): the one that started later gives way.
        first = [j for j in live if j['sup'] != me and j['mark'].startswith('c2v:') and j['state'] == state
                 and (mine is None or (j['born'], j['sup']) < (mine['born'], me))]
        if first:
            return refuse(_one(first[0]))
    now = time.time()
    try:
        rec['swept'] = len(sweep())
        cache = os.path.join(siteconf.site().gpu_cache, 'ComputeCache')
        if siteconf.site().gpu_cache and not os.path.isdir(cache):
            _mkdir(cache)
            rec['made'] = [cache]                       # a new machine: no render worker has made it yet, and a session's home is given a copy of it
        last = _no_word(folder, rec, live, now) if rec.get('pool') else None
        if last is not None:                            # the break began at the last sign of life of a worker that left no word
            hold.break_open(rec['pool'], last, 'a worker ended without a word: its last sign of life', 'local job %d' % job)
        rec.update(alive=now, supervisor=me)
        fill, bad = None, None
        if rec.get('pool') and rec.get('worker'):
            bad = _unusable(folder, mark, now)
            if bad and now - bad['end'] < RETRY and not _measured_since(rec['pool'], bad['end']) and unmeasured(rec) is None:
                return refuse('%s (job %d, %s): %s. It is measured again after %s; `tools/launch.sh POOL check` measures it at once' % (
                    UNUSABLE, bad['job'], time.strftime('%H:%M:%S', time.localtime(bad['end'])), str((bad.get('cache') or {}).get('why'))[:300],
                    time.strftime('%H:%M:%S', time.localtime(bad['end'] + RETRY))))
            fill = _fill_start(rec)
        _write(path, rec)
    except Exception as e:
        return refuse('the job could not be prepared: %r' % (e,))
    answer('ok %d' % job)
    status, how, sent, tick = None, None, None, now
    sign, looked = None, 0.0                            # the last heartbeat of this job's worker, and when it was last looked for

    def unusable():                                     # the machine could not be measured (`failed`): its worker is never let go
        nonlocal how, sent
        how, sent = UNUSABLE, time.time()
        why = str(rec['cache'].get('why'))
        if not (bad and str((bad.get('cache') or {}).get('why')) == why):      # said once, not every ten minutes for the same reason
            _alarm(rec['pool'], job, 'the worker of this machine was NOT started: %s: %s' % (UNUSABLE, why[:600]))
        if held:
            os.close(held.pop())

    if fill is None:                                    # the machine is not to be measured (`not made`): the worker starts
        let_go()
    elif fill is False:                                 # the measuring could not begin: as after a measuring that failed, no worker
        fill = None
        if not stop:
            unusable()
    while status is None:
        try:
            while True:
                pid, st = os.waitpid(-1, os.WNOHANG)
                if pid == job:
                    status = st
                if fill is not None and pid == fill[0].pid:         # the measuring has ended: the worker starts, unless the machine cannot be used
                    rec['cache'], fill = _fill_read(fill, st), None
                    if rec['cache'].get('fill') == 'failed' and sent is None and not stop:
                        unusable()                      # (its sessions would only fail)
                    elif sent is None and not stop:
                        try:
                            _write(path, rec)
                        except OSError:
                            pass
                        let_go()                        # (a break that is open stays open until this worker's first heartbeat)
                if pid == 0:
                    break
        except ChildProcessError:
            status = -1 if status is None else status    # (no child left at all)
        if status is not None:
            break
        now = time.time()
        if sent is None and (stop or (limit and now - rec['start'] > limit)):
            how, sent = ('cancelled' if stop else 'time limit'), now
            if fill is not None:                        # its worker is never let go: the job reads the end of the pipe and leaves
                _kill(fill[0].pid, signal.SIGTERM)
                os.close(fill[1])
                rec['cache'], fill = dict(fill='stopped', took_s=round(now - fill[2], 1)), None
            if held:
                os.close(held.pop())
            _kill(job, signal.SIGTERM)
        elif sent is not None and now - sent > KILL_WAIT:
            _kill(job, signal.SIGKILL)
        if gone and now - looked >= LOOK:               # the worker's own sign of life
            looked = now
            t = _sign(rec['pool'], gone[0])
            if t is not None:
                sign = t
                if rec.get('first') is None:            # its first: the break that was open ends here
                    rec['first'] = t
                    close_break(t)
            elif sign is None and rec.get('no_sign') is None and now - gone[0] > NO_SIGN:
                rec['no_sign'] = round(now - gone[0], 1)        # a worker that runs and says nothing: no clock stands still under it
                _alarm(rec['pool'], job, 'the worker of this machine has given no sign of life (POOL/nodes) %d s after its start: the break it '
                                         'should have ended is ended at its start' % (now - gone[0]))
                close_break(gone[0])
        if now - tick >= TICK:
            tick = now
            rec['alive'] = now
            try:
                _write(path, rec)
            except OSError:
                pass
        time.sleep(0.25)
    end = time.time()
    if gone:                                            # the heartbeat a killed worker left (one that ends by itself removes its own)
        sign = max(sign or 0.0, _sign(rec['pool'], gone[0]) or 0.0) or None
    rc = None if status == -1 else -os.WTERMSIG(status) if os.WIFSIGNALED(status) else os.WEXITSTATUS(status)
    how = how or 'ended'
    since = stop[0] if stop else sent if sent is not None else end
    if rec.get('pool'):
        try:                                            # rule B: since its worker's last sign of life the pool has no worker and none of its clocks runs
            hold.break_open(rec['pool'], end if sign is None else sign, 'the worker of this machine %s (job %d, rc %s)' % (
                'was stopped' if how == 'cancelled' else 'reached its time limit' if how == 'time limit' else
                'was not started: ' + UNUSABLE if how == UNUSABLE else 'ended', job, rc), 'local job %d' % job)
        except OSError:
            pass
    # everything the job started and left: SIGTERM, then the end
    ended, t0, hard = set(), time.time(), False
    while True:
        try:
            while os.waitpid(-1, os.WNOHANG)[0]:
                pass
        except ChildProcessError:
            pass
        left = _family(me, _procs())
        if not left or time.time() - t0 > 60:
            break
        hard = hard or time.time() - t0 > 10
        for pid in left:
            if hard or pid not in ended:
                _kill(pid, signal.SIGKILL if hard else signal.SIGTERM)
                ended.add(pid)
        time.sleep(0.25)
    rec.update(alive=end, end=end, rc=rc, how=how, ended_too=len(ended), stopped=since if how != 'ended' else None, sign=sign)
    try:
        _write(path, rec)
    except OSError:
        pass
    return 0


# ---------------------------------------------------------------- supply.py FOLDER job ...

def _measured(c, now):
    """What `job list` says of the measuring of the machine by a job: the `cache` of its record, in words."""
    if c.get('fill') == 'filling':
        return ('the machine is being measured (%d s so far; on a new machine, or after a new driver or Blender, the first render builds the '
                'GPU kernels: minutes); its worker starts when that is done' % (now - float(c.get('since') or now)))
    if c.get('fill') in ('filled', 'there'):
        speed = '' if c.get('per_sample_s') is None else '; one sample takes %.4g s%s' % (
            c['per_sample_s'], '' if c.get('factor') is None else ', %.3g times the reference card' % c['factor'])
        return 'running; the machine was %s in %s s%s%s (driver %s, Blender %s)' % (
            'measured' if c['fill'] == 'filled' else 'found measured', c.get('took_s'),
            ', its first render, which built the GPU kernels, took %s s' % c.get('first_s') if c['fill'] == 'filled' else '', speed,
            c.get('driver'), c.get('blender'))
    return 'running; the machine was not measured (%s)' % str(c.get('why') or c.get('fill'))[:200] if c else 'running'


def _busy(pool):
    """The sentences about the cards that were not free while this machine was measured, as the check of the pool
    says them (node/machine.py, busy(): from the facts kept in POOL/machine.json). [] for a folder without the
    file, when no card is known to have been in use, and in an install whose machine.py has no such function."""
    if not c2vtree.has('machine.py') or not os.path.exists(os.path.join(pool, 'machine.json')):
        return []
    import machine
    if not hasattr(machine, 'busy'):
        return []
    try:
        return ['machine: WARNING: %s' % x for x in machine.busy(machine.read(pool))]
    except SystemExit as exc:                           # (machine.read: a file that is not the facts of this version)
        return [str(exc)]


def _again(pool):
    """(tasks, returns, lost): how many tasks of this pool's runs were started again with their whole clock after a
    break, and how often in all; and how many times a task went back after a break and was NOT started again. The
    part that keeps the clocks (node/hold.py, rule W) writes one line of RUN/queued.jsonl for each return with the
    whole clock, with the field `again`: 1 for a task's first, 2 for its second; and one line of
    RUN/returned_lost.jsonl (hold.LOST) for each going after which the worker did not put the task into the queue
    again, too little of its time being left: the line of such a going is no return and is not counted as one. The
    runs are those of POOL/runs.txt. A run without such a line, as every run of a cluster, counts nothing."""
    tasks = returns = lost = 0
    try:
        runs = dict.fromkeys(x.strip() for x in open(os.path.join(pool, 'runs.txt')).read().split('\n'))
    except OSError:
        return 0, 0, 0
    for run in runs:
        if not run:
            continue
        gone = set()                                    # (task, the claim of the worker that went): the goings that ended the task
        try:
            with open(os.path.join(run, hold.LOST)) as f:
                for line in f:
                    try:
                        o = json.loads(line)
                        gone.add((o.get('task'), o.get('claim')))
                    except (ValueError, AttributeError):
                        continue
        except OSError:
            pass
        lost += len(gone)
        try:
            with open(os.path.join(run, 'queued.jsonl')) as f:
                for line in f:
                    if '"again"' in line:
                        try:
                            o = json.loads(line)
                            n = o.get('again')
                        except (ValueError, AttributeError):
                            continue
                        if gone and (o.get('task'), o.get('start')) in gone:
                            continue
                        tasks, returns = tasks + (n == 1), returns + bool(n)
        except OSError:
            pass
    return tasks, returns, lost


def supplies(pool):
    """The processes of this user on this machine that are the supply of this pool (`supply.py POOL auto ...`)."""
    pool, out, me, here = os.path.realpath(pool), [], os.getuid(), _ns()
    for pid in _procs():
        a = _argv(pid)
        i = next((i for i, w in enumerate(a[:-2]) if os.path.basename(w) == 'supply.py'), None)
        if i is None or a[i + 2] != 'auto' or os.path.realpath(a[i + 1]) != pool:
            continue
        try:
            if os.stat('/proc/%d' % pid).st_uid == me and _ns(pid) == here:
                out.append(pid)
        except OSError:
            pass
    return out


def unkept(pool):
    """The lines that say that nothing will start a worker for this pool, or []: a run of the pool has not ended (one
    that waits for a person has not), and the pool is stopped (POOL/stop.flag: a supply that still lives orders
    nothing and ends) or no supply of the pool lives on this machine. The one place that says it: `job list`,
    `job supply` and the resume command of a run's marker all ask here."""
    pool = os.path.abspath(pool)
    live = [r.name for r in idle.listed(pool, live=True)]
    flag = os.path.join(pool, 'stop.flag')
    if not live or not (os.path.exists(flag) or not supplies(pool)):
        return []
    what = '%d run%s of the pool %s not ended (%s)' % (len(live), '' if len(live) == 1 else 's', 'has' if len(live) == 1 else 'have', ', '.join(live[:6]))
    if os.path.exists(flag):
        return ['the pool is stopped (%s): nothing starts a worker, and %s' % (flag, what),
                'to go on: move that flag aside, then run: tools/launch.sh %s supply' % pool]
    return ['no supply of this pool runs on this machine: nothing starts a worker, and %s' % what,
            'to go on, run: tools/launch.sh %s supply' % pool]


def _said(folder):
    """The lines of `job list`: the local jobs whose records are in FOLDER/local (FOLDER a pool) or in FOLDER."""
    folder = os.path.abspath(folder)
    recs = (os.path.join(folder, 'local'), folder)
    out = []
    for j in sorted(jobs(), key=lambda j: j['job']):
        if os.path.abspath(j['folder']) in recs:
            r = _read(os.path.join(j['folder'], 'job-%d.json' % j['job'])) or {}
            what = 'ending' if not j['running'] else _measured(r.get('cache') or {}, time.time())
            out.append('local job %d %s: %s since %s, log %s' % (j['job'], j['name'], what,
                                                                time.strftime('%m-%d %H:%M', time.localtime(r.get('start', 0))), r.get('log', '?')))
    if not out:
        out.append('no local job of %s is alive' % folder)
        bad = None
        if os.path.isdir(recs[0]):
            for mark in {(_read(os.path.join(recs[0], n)) or {}).get('mark') for n in os.listdir(recs[0]) if re.match(r'job-\d+\.json$', n)}:
                bad = bad or (_unusable(recs[0], mark, time.time()) if mark and POOL_MARK.match(mark) else None)
        if bad:
            out.append('the last worker was NOT started (job %d, %s): %s: %s' % (
                bad['job'], time.strftime('%m-%d %H:%M', time.localtime(bad['end'])), UNUSABLE, str((bad.get('cache') or {}).get('why'))[:400]))
    out += _busy(folder)
    refused = state_refused()
    if refused:
        out.append(refused)
    b = _read(os.path.join(folder, hold.BREAK))
    if b:
        out.append('BREAK since %s (%s): none of the pool\'s clocks runs until a worker gives its first sign of life; the supply starts a '
                   'worker when work waits' % (time.strftime('%m-%d %H:%M:%S', time.localtime(float(b.get('start') or 0))), b.get('why')))
    out += unkept(folder)
    tasks, returns, lost = _again(folder)
    if lost:
        out.append('%d time%s a task went back to the queue after a break and was NOT started again: too little of its time was left (its record says lost)'
                   % (lost, '' if lost == 1 else 's'))
    if returns:
        out.append('%d task%s started again after a break%s' % (tasks, ' was' if tasks == 1 else 's were',
                                                                '' if returns == tasks else ' (%d times in all)' % returns))
    return out


def _untaken(rest):
    """Why `job submit` starts nothing for these words, or None. A job of this machine starts at once and once, and
    nobody waits for it: an option that asks for something else (a held job, a later start, a job after another, an
    array, a test of the request, a wait for the end), and every other option that would not be carried out, is
    named and refused. Dropped in silence, `-H` would start the job that was to be held. The options that are
    carried out are WORDS and --parsable; what a job asks of a cluster's supply (SIZES) is read and not enforced.
    The #SBATCH lines of the script are held to the same: sbatch reads them too."""
    said, lines = [], []
    o = _order(['sbatch'] + list(rest), said)
    if o.get('wrap') is None and o.get('script'):
        _in_script(o['script'], lines)
    odd = [k for k in said if k not in WORDS and k not in SIZES and k != '--parsable']
    odd += ['%s (a #SBATCH line of %s)' % (k, o['script']) for k in lines if k not in WORDS and k not in SIZES and k != '--parsable']
    if not odd:
        return None
    return ('not started: `job submit` on the backend `local` starts a job at once and takes no option it does not carry out: %s (it carries out: %s; '
            'it reads, and enforces none of, what a job asks of a cluster\'s supply: %s)' % (', '.join(odd), ' '.join(list(WORDS) + ['--parsable']), ' '.join(SIZES)))


def job(folder, rest):
    """The words of `supply.py FOLDER job ...` on this backend:
      submit [options] SCRIPT [ARG...]          start a job of this machine at once; prints its id. Carried out: -J, -o,
                                                -t, -D, --comment, --export, --wrap, --parsable. Read and not enforced:
                                                what a job asks of a cluster's supply (SIZES). Every other option of
                                                sbatch is refused by name, on the command line and in a #SBATCH line of
                                                the script: nothing starts, exit 2
      cancel ID...                              end those jobs (SIGTERM first)
      list                                      the local jobs of the pool FOLDER that live, and its break if one is open
      stop                                      wait until the jobs of the pool FOLDER have ended (at most KILL_WAIT + 75 s), end
                                                what dead jobs left, and look again: what a process started while it was being
                                                ended is ended too, at most SWEEPS times; exit 0 only when a sweep after the last
                                                wait finds nothing and nothing that was ended is left on this machine
      supply                                    say whether a supply of the pool FOLDER runs on this machine, and when none
                                                does while a run has not ended, the command that starts one
      start, fill, ID ...                       the launcher, the measuring of the machine and the supervisor of one job:
                                                started by this module only"""
    word = rest[0] if rest else ''
    if word == 'start':
        return _start(json.loads(sys.stdin.read()))
    if word == 'fill' and len(rest) == 2 and rest[1].isdigit():
        return _fill(os.path.abspath(folder), int(rest[1]))
    if word.isdigit() and len(rest) >= 7:
        try:
            return _supervise(os.path.abspath(folder), rest)
        except Exception:                               # its output goes nowhere: what went wrong is kept beside the records
            import traceback
            with open(os.path.join(os.path.abspath(folder), 'errors.log'), 'a') as f:
                f.write('%s supervisor of job %s:\n%s\n' % (time.strftime('%F %T'), word, traceback.format_exc()))
            return 1
    if word == 'submit':
        no = _untaken(rest[1:])
        if no:
            print(no, file=sys.stderr)
            return 2
        p = request(['sbatch'] + rest[1:])
        if p.returncode:
            print(p.stderr.strip(), file=sys.stderr)
        else:
            print(p.stdout.strip() if '--parsable' in rest else 'Started local job %s' % p.stdout.strip())
        return p.returncode
    if word == 'cancel':
        return request(['scancel'] + rest[1:]).returncode
    if word == 'list':
        print('\n'.join(_said(folder)))
        return 0
    if word == 'supply':
        lines, pids = unkept(folder), supplies(folder)
        if pids and not lines:
            lines = ['the supply of this pool runs (pid %s): it starts a worker when work waits' % ', '.join(str(p) for p in pids)]
        if lines:
            print('\n'.join(lines))
        return 0
    if word == 'stop':
        recs, t0 = os.path.join(os.path.abspath(folder), 'local'), time.time()
        for j in jobs():                                # a worker that has not started yet (its cache is being filled) sees no flag
            if os.path.abspath(j['folder']) == recs and ((_read(os.path.join(recs, 'job-%d.json' % j['job'])) or {}).get('cache') or {}).get('fill') == 'filling':
                _kill(j['sup'], signal.SIGTERM)
        while time.time() - t0 < KILL_WAIT + 75 and any(os.path.abspath(j['folder']) == recs for j in jobs()):
            time.sleep(1)
        still = [j['job'] for j in jobs() if os.path.abspath(j['folder']) == recs]
        left, more = [], []
        for n in range(SWEEPS):                         # a sweep that finds nothing is the end: a clean stop makes one, as before
            found, t1 = sweep(), time.time()
            if not found:
                break
            left += found
            while time.time() - t1 < 10 and any(os.path.exists('/proc/%d' % pid) for pid in found):
                time.sleep(0.2)                         # (sweep has sent SIGKILL: a moment until they are gone)
            if n == SWEEPS - 1:
                more = sweep(end=False)                 # found SWEEPS times in a row: what is there now is named, for a person to look at
        here = [pid for pid in left if os.path.exists('/proc/%d' % pid)]
        print('local jobs of the pool: %s%s%s%s' % ('still there: %s' % still if still else 'all ended',
                                                   '; %d processes that dead jobs had left were ended' % len(left) if left else '',
                                                   '; %d of them are still there: %s' % (len(here), here) if here else '',
                                                   '; after %d sweeps %d more that a dead job left are there: %s' % (SWEEPS, len(more), more) if more else ''))
        b = _read(os.path.join(os.path.abspath(folder), hold.BREAK))
        if b:
            print('the pool\'s clocks stand still since %s (%s) until its next worker starts'
                  % (time.strftime('%F %T', time.localtime(float(b.get('start') or 0))), hold.BREAK))
        return 1 if still or here or more else 0        # 0: no job of the pool and nothing a job started is left on this machine
    print(job.__doc__, file=sys.stderr)
    return 2
