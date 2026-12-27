# Backends: where the workers of a pool run

A pool gets its work done by workers. A worker is one process, the node agent (`node/agent.py`, started by
`node/head.sh`): it takes tasks from the pool's queue and starts the sessions, the renders and the scheduler of
a scene. The **backend** is what starts a worker and what ends it. It is one key of the site file
([SITE.md](SITE.md)):

| `backend` | A worker is | State |
|---|---|---|
| left out, or `"slurm"` | a job of a Slurm cluster. The supply orders nodes by kind (`slurm.kinds`) | the path of every measured run: [QUICKSTART.md](QUICKSTART.md), [SUPPLY.md](SUPPLY.md) |
| `"local"` | a process of this machine. No scheduler is asked | for one machine with NVIDIA GPUs: [PERSONAL.md](PERSONAL.md). What was tested, and on what: [HARDWARE.md](HARDWARE.md) |
| SSH to named machines | | **not built.** See "A further backend" below |
| Kubernetes | | **not built.** See "A further backend" below |

A value that is neither `"slurm"` nor `"local"` is refused when the site file is read. A site file without the
key is a cluster, and everything in the other documents about Slurm holds for it unchanged: nothing of this
page is loaded or run then.

This page says what is the same on every backend, what `local` does in place of a cluster, and what a further
backend would have to bring. The contract in the words of the programs is the head of `pool/backend.py`; the
backend of one machine is `pool/local.py`.

How far a statement of this page was shown is said with it. "A test with stand-in sessions" means a test of
the tree in which no model is asked and no login is read. **NOT VERIFIED** means that no run has shown it.

## What is the same on every backend

- The commands. `tools/launch.sh POOL init | check | scene | film | supply | status | pause | go | resume | stop`
  are the same ten words, and they mean the same.
- One harness. The scheduler, the node agent, the sandbox, the roles, the checks, the votes and the records are
  the same programs. No backend has a copy of its own of any of them.
- A pool runs from the frozen copy of a commit and keeps the site file it was made with. A run is pinned to its
  programs. `stop` puts what ran back into the queue, and a later start goes on from there.
- The supply (`pool/supply.py`) decides what is needed and when, on every backend. What changes is what stands
  behind its four requests: start a worker, start a helper (the probe of a hold), list what runs, end it.

## The backend `local`

One machine, no scheduler. The site file says `"backend": "local"` and has the group `local`; the group `slurm`
is left out, and it is not read if it is there. The keys are in [SITE.md](SITE.md), and
`site/site.local.example.json` is a file to start from. No Slurm command is run and no `SLURM_*` variable of
a scheduler is needed, from `init` to the film. One such variable is still set: the node agent gives each
render worker it starts a `SLURM_JOB_ID` (`node/agent.py`: the agent's own process id where no scheduler gave
it one), as on a cluster. Shown by a test with stand-in sessions on a machine that had no Slurm command:
`init`, `check`, `scene`, `supply`, `status`, `pause`, `go`, `resume` and `stop` of a test pool, to a complete
film, and no Slurm command was tried.

**One worker, and it is the whole machine.** On a cluster the supply orders nodes of 17 kinds: nodes for
sessions, nodes that only render frames, a small CPU node. On `local` there is one worker. It holds every GPU
that `local.gpus` names and does the work of all three: sessions, frames, and the scheduler of each scene. The
names of the kinds stay in the programs, but no kind asks for anything here. There is no request, no
partition, no account, and a worker has no end time: it runs until the runs of the pool have ended or the pool
is stopped. A second worker of the same site is refused. If the worker dies, the supply starts another within
about a minute (shown by a test with stand-in sessions in which the worker was killed during the shots: a new
one came by itself and no task was lost).

**What a person types.** The same commands as on a cluster:

```bash
tools/launch.sh POOL supply      # one process in the background; it starts the worker when work waits
tools/launch.sh POOL status      # ends with the jobs of this machine that belong to the pool
tools/launch.sh POOL stop        # the worker gets SIGTERM, puts its tasks back into the queue, and ends
```

`supply` needs no option here. The options that shape a cluster's supply (how many nodes, which kinds, how
long to wait in a queue) are refused by name. It still takes `--no-notify`, `--notify-quiet`, `--poll`,
`--probe` and `--max-claude`.

**A job of this machine.** What a cluster calls a job is here a process with a small supervisor
(`pool/local.py`): `bash SCRIPT ARGS` in a session of its own, with its output in a log file. Its id is its
process id. It carries `C2V_LOCAL_JOB=ID` in its environment, and so does everything it starts. The supervisor
waits for the job. When the job ends, however it ends, the supervisor ends everything the job started; on a
cluster the scheduler does that. If the supervisor itself is killed, the job is told to stop, and what is left
is found by its mark and ended at the next request. A worker, the probe of a hold and a helper job are all
such jobs.

The record of a job lies by its log file. The log of a pool's job is in `POOL/log`, and its record is
`POOL/local/job-ID.json`. The rule looks at the folder only: any job whose log is in a folder named `log` has its
record in the folder `local` beside that folder. So a helper job started with `-o SOMEWHERE/log/FILE` has its
record in `SOMEWHERE/local/job-ID.json` (the folder is made), and `job list` and `job stop` of `SOMEWHERE` see it.
The record of every other job is `<local.state>/jobs/job-ID.json`.
Its fields: `job`, `name`, `mark`, `log`, `script` or `wrap`, `args`, `pool`, `worker`, `limit_s`,
`host`, `state` (the site's `local.state`), `supervisor`, `start`, `alive` (the last sign of life, renewed
every 10 seconds), `backend`, `models`, `swept`, `made` (folders the job had to make), `cache` (below),
`break_s` (the break this start ended), and at the end `end`, `rc`, `how` (`ended`, `cancelled`, `time limit`,
`the machine cannot be used`, or `no word ...`), `ended_too`, `stopped`. A folder this backend has to make is
made for this user alone (mode 0700) at its top.

### The GPU cache of a new machine

A session gets a copy of `<blender.gpu_cache>/ComputeCache` when it is made. It never writes back. On a new
machine that folder is empty, and every session that renders would build the render kernels again for itself,
about five minutes each time.

So the job of a pool's worker fills the folder once, before the worker takes its first task. It asks
`node/machine.py` to measure the machine; the first render of that measurement builds the kernels into the
shared folder. The job also makes the empty folder when it is not there. While this lasts, `status` shows the
job as "filling the GPU cache of this machine (its worker starts when that is done)". The record of the job
gets, for example:

    "cache": {"fill": "filled", "took_s": 372.1, "first_s": 293.5, "driver": "535.216.03", "blender": "4.5.17 LTS"}

These are the numbers of the one real fill of this round (December 2026): one H100 80 GB, a new machine with
an empty cache, a real Blender, no model. The kernels were 2 files of 51.1 MB together. A second worker found
them, wrote `"fill": "there"` after 0.2 s and rendered nothing.

`fill` is `filled` (built now), `there` (the folder was full for this driver, this Blender and these cards:
nothing was rendered), `not made` (with `why`), `failed`, or `stopped` (the job was cancelled while it filled;
its worker never started).

`not made` has three cases: an install without `node/machine.py`; a test pool on pretended cards (PILOT_FAKE with
PILOT_TEST_GPUS: there is no card to measure); a test pool of an install whose site table has no key `local.gpus`
(no site file can name a card there). In every other pool, real or test, the machine is measured. The process
that measures never answers `not made`: it answers `filled`, `there` or `failed`.

`failed` means the machine cannot be used as it is: no card, no Blender, a render that did not come. It also
means that nobody measured the machine: `node/machine.py` could not be loaded (`why` on the head of the
backend's part: "node/machine.py could not be loaded: ..."; a joined tree says it in other words, see the next
paragraph), or it measured without a render (`why`: "the machine was measured without a render (no `bench`
in POOL/machine.json): its GPU cache was not filled and its speed is not known"), or the measuring ended with an
error (`why` is the error). And it means that the measuring could not begin: its process could not be started
(`why`: "the process that fills the cache could not be started: ..."), or the job's log could not be made or
opened (`why`: "the log of the job could not be made or opened: ..."). In each of these cases the worker is not
started, because its sessions would only fail, or would work on a machine that nobody measured. The job ends
with `how`: `the machine cannot be used`. `why` in the record, the job's log (where there is one) and
`tools/launch.sh POOL status` say the reason, and one line of `POOL/alarm.log` says it once (not again for the
same reason). Where the measuring could not begin, a `POOL/machine.json` that was there is left as it was: it is
not used and not written. The supply's next orders are refused with the reason; ten minutes later the machine
is measured once more. A measurement made in between (`tools/launch.sh POOL check` measures the machine at
once; `POOL/machine.json` is then newer) ends the ten minutes. What a measuring without a render wrote into
`POOL/machine.json` is not such a measurement: the next order is still refused.

This paragraph and the one before it are true of a tree that holds the named head of the backend's part. One
`why` is that head's own. In a tree that joins it with the other parts the supply loads `node/machine.py`
itself at its start, and the words "node/machine.py could not be loaded" are not reached. Where the module
cannot be loaded there, the record was seen to say "the process that fills the cache ended without an answer
(wait status 256): see the job's log", or there is no record and the order is refused with the error of the
import. The worker is not started either way. Before the named head a job whose measuring could not begin, or
whose machine nobody measured, started its worker unmeasured (the second kind was written as `not made`).
Shown by tests with stand-in sessions: a machine that
cannot be used, with a stand-in for the measurement; a machine that nobody measured, with a stand-in for
`node/machine.py`. With a real machine that fails, or whose `node/machine.py` cannot be loaded: NOT VERIFIED.

### Stop, a break, and going on

`tools/launch.sh POOL stop` writes the stop flag, cancels the pool's jobs and waits until they have ended. The
worker gets SIGTERM, puts its running tasks back into the queue, and ends.

From the moment the worker ends, the pool has a **break**: no worker, so no clock of a task runs. The file
`POOL/hold.break` says since when and why. The break ends with the first sign of life of the next worker; it
is then kept as `POOL/holds/break-START-END.json`. A worker or a supervisor that was killed, and a machine
that went down, leave no word: there the break starts at the later of the dead worker's last heartbeat and the
last tick of its job's record, never at the moment it was found. Until the next supply has started a worker's
job, `tools/launch.sh POOL status` says `no local job of POOL is alive` and nothing of a break; then it says
`BREAK since MM-DD HH:MM:SS` with the reason, until the new worker's first heartbeat
([PERSONAL.md](PERSONAL.md), "If the machine went down during a run").

To go on: move `POOL/stop.flag` aside and start the supply again. The runs continue where they were.

**A worker that went.** A task that ran when its worker went (a stop, a kill, a restart of the machine) goes
back to the queue and starts over: a new work folder, and for a model session a new conversation that uses its
tokens again. With the part of the tree that returns such a task (`RETURNS` in `node/hold.py`) it comes back
with its whole clock, at most two times. From the third time on it gets back only the time without a worker,
and goes on with what was left of its clock, as on a cluster. Each return is a line of `RUN/queued.jsonl` with
`why: "worker gone"`; a return with the whole clock also has `again` (1 or 2). The task's record carries
`returned`, and the delivery lists it under `returned` in `RUN/film/delivery.json`: it is no loss of the film.
A task that is lost after its two returns with the whole clock is told too: its line in `RUN/queued.jsonl` has
`spent`, the seconds it had worked and did not get back; the delivery's `returned` has `past`, a list with
the task, how many times it came back, and the seconds given and spent (`task`, `times`, `given_s`,
`spent_s`); the scene's log names it once (true of the named head of the part that measures the machine and returns a task, and of `join7`).
A tree without that part gives the task back with the time it had left; the runs below are of such a tree.
With real model sessions: NOT VERIFIED.

What was shown, all with stand-in sessions: after a `stop` by hand a task that went back to the queue keeps
the time it had left; a worker killed during the shots, a supply that was killed, and a scheduler killed while
frames rendered each went on to a complete film. NOT VERIFIED: that a task of a worker that was killed keeps
its time after a long break, and any of this with real model sessions.

On a cluster there is no break: its rule is the one it had.

### Helper jobs

| Helper | On `local` | Shown |
|---|---|---|
| the probe of a hold | a job of this machine beside the worker | with a stand-in command |
| `tools/job.sh [options] SCRIPT ARGS` (and with it `tests/ck.sh`, `tools/drystart_job.sh`, `tools/recut_job.sh`, `tools/addmusic_job.sh`, `tools/proofrun_job.sh`) | `python3 pool/supply.py <local.state>/job-logs job submit ...`. Of a script's requests `-J`, `-o` and `-t` are kept; `-c` and `--mem` are read and not enforced; an option that would not be carried out is refused (the table of options below) | `tools/job.sh --print`. A real start: NOT VERIFIED |
| `drivers/variant.py --submit` | a job of this machine, but it is a worker: it is refused while the pool's worker lives. Use `--pool` on one machine | NOT VERIFIED |
| `examples/smoke/start.sh`, `examples/minimal/dry.sh` | start the example as a job of this machine and say how to watch it and how to stop it | NOT VERIFIED |
| `node/bench.sh` | not built for this backend. It needs no scheduler: `bash node/bench.sh BENCH MINUTES` | untested |

The words of `python3 pool/supply.py FOLDER job ...`:

| Word | What it does |
|---|---|
| `submit [options] SCRIPT [ARG...]` | starts a job of this machine at once; prints its id. Its options are in the next table |
| `cancel ID...` | ends those jobs (SIGTERM first) |
| `list` | the jobs of the pool FOLDER that live, and its break if one is open |
| `stop` | waits until the jobs of the pool FOLDER have ended; ends what dead jobs left |
| `start`, `fill`, `ID ...` | the backend's own processes; not for people |

The options of `sbatch` that `job submit` takes, on its command line and in the `#SBATCH` lines of the script:

| Options | What `job submit` does |
|---|---|
| `-J` `--job-name` `--comment` `-o` `--output` `--export` `--wrap` `-t` `--time` `-D` `--chdir` `--parsable` | carried out |
| `-A` `--account` `-p` `--partition` `-q` `--qos` `-N` `--nodes` `-n` `--ntasks` `-c` `--cpus-per-task` `--mem` `--mem-per-cpu` `--gres` `-G` `--gpus` `-w` `--nodelist` `-x` `--exclude` `-C` `--constraint` | read and not enforced: they say what a job asks of a cluster's supply, and one machine has what it has |
| every other option, among them `-H` `--hold` `--begin` `--dependency` `--array` `--test-only` `--wait` `-e` `--error` | refused: one sentence names the option, the exit code is 2, and no job is started |

A job of this machine starts at once and once, and nobody waits for its end. An option that asks for something
else is refused and never dropped: dropped, `-H` would start the job that was to be held. An option that takes
no value (`--nice`) does not take the script for its value. The supply's own requests (a worker, the probe of a
hold) are read by the same rules, and there no option is refused: the supply writes them itself, in the form
it writes them for a cluster.

### A test pool

A pool that holds the file `POOL/fake` is a test pool. Its worker runs stand-in sessions only (`kit/fake.py`):
no model is asked and no login is read. Renders are real, on the cards of the machine. So the machine is
measured, and its GPU cache filled, before the worker of a test pool starts, exactly as for a real pool (the
three cases of `not made` in "The GPU cache of a new machine" are the exceptions).

### What of a cluster has no part here

The clock that keeps requests to the scheduler apart. The account, the partitions and the request of a kind.
Orders that wait in a queue, and what the queue delivered lately. The lead ahead of a render farm. Jobs that
only render frames and may be preempted. A CPU node beside the GPU nodes. A node that hands its work on before
its time is up. None of these is half used: the supply's options for them are refused.

What stays, because one worker needs it as much as many: the heartbeats, the queue of tasks, tasks that go
back to the queue when a worker ends, the terms by which a scheduler that died is started again, the holds on
an account and their probe.

### Limits

- One machine, one worker, one user. Other users of the machine are not seen and not touched.
- A scheduler that is started more than 12 times in 6 hours fails its run, as on a cluster. Many kills in a
  short time reach that.
- `-c` and `--mem` of a job are not enforced.
- `drivers/variant.py --submit` has no break of its own: the clocks of a pool do not stand still for it.
- More limits, and what was tested on which hardware: [HARDWARE.md](HARDWARE.md), "Limits of the backend
  `local`".

## A further backend

**SSH to named machines and Kubernetes are not built and not tested. Nothing in this release depends on them.**
This section is the place where one would be added.

A backend is one function, `request(cmd, timeout)`. It gets the words the supply would give to Slurm and
answers with `returncode`, `stdout` and `stderr` (`pool/backend.py` has the exact form of each):

| Request | In the supply's words | What the backend does |
|---|---|---|
| start a script as one job, with a name, a mark, a log file and variables | `sbatch ... -J NAME --comment MARK -o LOG --export=ALL,K=V,... SCRIPT ARG...` | starts `bash SCRIPT ARG...` and answers its id |
| the same for one command line | the same with `--wrap CMDLINE` | the job is `bash -c CMDLINE`: the probe of a hold |
| list the jobs of this user it still holds | `squeue -h -u USER -o '%i|%T|%j|%k'` | one line `ID|STATE|NAME|MARK` each |
| end these jobs | `scancel [--state=PENDING] ID...` | each gets SIGTERM, time to put its tasks back, then the end |

and it keeps four promises:

1. A job that ends, however it ends, takes everything it started with it.
2. SIGTERM comes first, so that the node agent can put its running tasks back into the queue.
3. An answer comes within the timeout; a request that could not be made answers with an error, it does not
   raise.
4. What it starts sees the pool's folder, the install and the site file at the same paths as the caller.

To add one: one more value in `siteconf.BACKENDS`, one more module beside `pool/local.py` with its `request()`,
one more line in `ADAPTERS` of `pool/backend.py`, and a group of its own in the site file for what it needs
(the names of the machines, a namespace), read as the group `local` is.

What such a backend would still have to solve, because the programs above it count on a cluster's habits:

- **One file system.** The pool, the frozen install and the site file are read by the supply and by every
  worker at the same paths (promise 4). The queue is a folder of files that workers take by renaming. Machines
  reached by SSH, or pods, need a file system they all share. The homes of the sessions are folders of the pool
  and go with it.
- **One clock.** Heartbeats carry the writer's time and are compared with the reader's.
- **The logins.** A worker reads the login files the site file names, on the machine it runs on.
- **The supply runs on one machine** and is looked for there.

None of this is promised to work beyond one machine. It was not tried.
