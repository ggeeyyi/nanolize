# The site file

Everything that belongs to one cluster and one account is in one JSON file: the Slurm account and partitions, the
time limits of node orders, where Blender, ffmpeg, bubblewrap and the model CLIs are, the logins, and the default
models. No program has a built-in value for any of it. Without the file, or with a key missing, every program that
needs a site value stops with one message that says what to create.

## Where it is

1. the path in the environment variable `C2V_SITE`, else
2. `site.json` at the root of the checkout (beside `siteconf.py`). The file is not tracked by git (`.gitignore`), so a
   checkout that has it is still clean for `tools/launch.sh POOL init`.

To make one:

    cp site/site.example.json site.json        # then replace every <PLACEHOLDER>
    python3 siteconf.py                        # checks it: "site file ...: ok", or what is wrong

The template is refused as it is: a value that still holds a `<PLACEHOLDER>` is an error. A key that is not listed
below is an error too (a misspelt key would otherwise do nothing). Keys whose name begins with `_` are notes for
people and are not read. A path may begin with `~`: it is the home of whoever runs the program.

`python3 siteconf.py` checks only the shape of the file. Whether the paths exist is looked at by
`tools/launch.sh POOL check`, on the machine where it runs.

**One machine without a scheduler.** `site/site.local.example.json` is a second template: one Linux machine
with an NVIDIA GPU, the backend `local`, the Codex CLI as the one model tool. It has one placeholder, your home
folder. [PERSONAL.md](PERSONAL.md) walks through it and says what changes for Claude Code alone. Not ready in this release: a run of one model tool (`models`: `codex` or `claude`; the site's `models.mode`). Leave both keys absent; see "Known issues" in CHANGELOG.md.

## What must be on the cluster

- Slurm (`sbatch`, `squeue`, `scancel` on the login node) and nodes with NVIDIA GPUs that Cycles can use with CUDA.
- A filesystem that the login node and the compute nodes share, for the checkout, the pools and Blender.
- `python3` (3.8 or newer) on the login node and on the compute nodes: the shell programs call it to read the site
  file. Everything else on a node runs with Blender's own Python.
- A folder `/home` on the compute nodes: the sandbox puts an empty one in its place and makes the session's home
  `/home/c2v` in it. That name is a constant of the tree (roles and kit texts name it), not a setting.
- The folder shape `ROOT/exp/NAME` for the checkout: the asset library is looked for at `ROOT/assets`, pools are made
  at `ROOT/exp/NAMEruns/`, test and dry-start results at `ROOT/exp/v4ck/`. The variables `C2V_ROOT` and `BOX_ASSETS`
  (docs/CONFIG.md) move the last two.

## The keys

| key | what it is | example | without it, or wrong |
|---|---|---|---|
| `slurm.account` | the account every job is charged to (`sbatch -A`) | `"my_project"` | no node can be ordered: `sbatch` refuses every order of the supply and every job of `tools/job.sh` |
| `slurm.cpu_partitions` | partitions for jobs without a GPU, comma-separated: the probe that asks an account again while a hold is open, and the job scripts sent by `tools/job.sh` | `"cpu,short"` | a hold is never lifted by its probe; tests and dry starts cannot be submitted |
| `slurm.kinds` | for each of the 17 kinds of node (below): `request`, the `sbatch` options of one node of that kind (partitions, GPUs, CPUs, memory), and `minutes`, the longest time such a job may ask for | `{"gpu8": {"request": "-p gpu --gres=gpu:8 -c 64 --mem=400G", "minutes": 120}, ...}` | a kind that is missing stops every program; a request the cluster refuses makes the supply try that kind again later and use the other kinds meanwhile |
| `slurm.clock` | a file on a filesystem the login node sees. Every supply of the account takes turns on it, so that requests to the scheduler stay 2.2 s apart; the folder beside it also paces session starts across pools. Its folder must exist and be writable. `SUPPLY_STAMP` overrides it | `"/shared/me/c2v/.last_slurm_request"` | the supply cannot make a request |
| `slurm.job_logs` | the folder for the output files of test and dry-start jobs (`tools/job.sh` makes it) | `"/shared/me/c2v/job-logs"` | those jobs have nowhere to write |
| `blender.dir` | the folder of Blender 4.5 LTS: it holds the program `blender` and the folder `4.5/`. Its Python (`4.5/python/bin/python3.11`, with numpy) runs the node agent, the schedulers and the tools on the nodes; sessions see the folder as `~/blender` | `"/shared/apps/blender-4.5.17"` | no node starts (`node/head.sh` finds no Python); no render |
| `blender.gpu_cache` | a writable folder on the shared filesystem; the render workers keep their GPU compute cache in `ComputeCache/` below it | `"/shared/me/c2v/gpu-cache"` | farm workers fail to start (the folder is bound into their sandbox) |
| `tools.ffmpeg` | a static ffmpeg binary. The schedulers use it and sessions see it as `~/bin/ffmpeg` | `"/shared/apps/ffmpeg/ffmpeg"` | the programs fall back to `ffmpeg` on the `PATH` where they can; sessions have no `~/bin/ffmpeg` |
| `tools.codex_package` | the platform folder inside the Codex CLI npm package, the one that holds `bin/`, `codex-path/` and `codex-resources/`. Sessions see it as `~/codex` | `"~/.npm-global/lib/node_modules/@openai/codex/node_modules/@openai/codex-linux-x64/vendor/x86_64-unknown-linux-musl"` | the sandbox does not start |
| `tools.bwrap` | the bubblewrap binary that makes the sandbox of every session, code task and farm worker. The Codex package ships one in `codex-resources/bwrap`; a system `bwrap` works as well | `"/usr/bin/bwrap"` | nothing runs on a node |
| `tools.claude` | the Claude Code binary, or a link to it. Sessions see it as `~/bin/claude` | `"~/.local/bin/claude"` | Claude sessions cannot start (a run with `fable: false` needs none) |
| `tools.notes` | optional. A program that posts a note to the pool's owner: it is called with the text as its one argument and prints `ok`. Empty: nothing is posted | `""` | notes about holds, alarms and finished films stay in the pool's files |
| `logins.codex` | the `auth.json` of the Codex login. Each session home gets a copy with the refresh token blanked | `"~/.codex/auth.json"` | runs cannot be made (`pool/mkrun.py` stops; `--no-auth` makes empty homes for dry starts) |
| `logins.claude` | the `.credentials.json` of the Claude login. Each Claude session gets a copy with the refresh token blanked; its expiry time decides whether a session may start. `PILOT_CLAUDE_LOGIN` overrides the file read for the expiry | `"~/.claude/.credentials.json"` | Claude sessions wait behind a hold |
| `home` | the real home folder of the account, written out as an absolute path (`~` would be read as the home of each process that asks, and a process with a made-up `HOME`, a test for one, would look at another folder). The sandbox hides it from every session wherever it is (all of `/home` is hidden anyway; a home elsewhere, or one that is a link to elsewhere, gets an empty folder in its place). Its free space is watched: nothing writes there. When under 1 GB is free, `tools/launch.sh POOL check` says `NOT OK` for the home and ends with exit code 1, and a node writes an alarm into `POOL/alarm.log` and goes on taking sessions (`PILOT_HOME_MIN_GB`) | `"/users/me"` | the watch is silent; a real home outside `/home` that is not the folder named here stays readable for the sessions (logins, keys) unless `box.hide` covers it |
| `box.hide` | a list of folders that sessions must not see, besides `/home` and the real home (`home`), which the sandbox hides itself: the shared filesystems. A folder that does not exist on a node is skipped | `["/shared", "/scratch"]` | with an empty list sessions can read whatever the account can read on those filesystems |
| `box.aliases` | optional (left out: none). Earlier names of the session's home, each a folder below `/home`: the sandbox shows `/home/c2v` under these names as well (a link). It is for continuing (adopt, revise, relook) scenes that an install delivered when the session's home had another name: their code and their files name the kit and the assets by that path. A new site needs none | `[]` | such scenes cannot be continued: their modules do not find the kit or the assets |
| `models.codex` | the model of the Codex sessions when a run names none (`pool/mkrun.py --model`), and of the probe of a hold | `"gpt-..."` | — |
| `models.claude` | the model of the Claude sessions when a task names none, and of the probe of a hold | `"claude-..."` | — |
| `backend` | optional (left out: `"slurm"`). Where a pool's workers come from: `"slurm"`, the nodes the supply orders from the scheduler, or `"local"`, this machine, with no scheduler | `"local"` | a value that is neither is refused |
| `models.mode` | optional (left out: `"both"`). Which model tools the site has, installed and logged in: `"both"`, `"codex"` or `"claude"`. A run uses them all unless its config says less (`models`, [CONFIG.md](CONFIG.md)), and never one the site does not have. Not ready in this release: a run of one model tool (`models`: `codex` or `claude`; the site's `models.mode`). Leave both keys absent; see "Known issues" in CHANGELOG.md. What a run of one tool counts, records and says, and its limit: [ONEMODEL.md](ONEMODEL.md). NOT MADE: a whole scene in the mode `claude` has not been made with stand-in sessions (it stops at its first vote), and no one-model scene with real sessions | `"codex"` | a value that is none of the three is refused |
| `models.no_connectors` | optional (left out, or `null`: nothing is written, and a run decides by its own config and stamp). true or false: the connector switch of the runs made on this site whose config does not name `no_connectors` ([CONFIG.md](CONFIG.md)). `pool/mkrun.py` writes it into the config of such a run, so a later change of this key does not reach a run that exists. The probe of a hold (`node/hold.py`), a Claude request of the pool that belongs to no run, follows this key and the site's mode at the moment it asks | `true` | a value that is not true, false or `null` is refused |
| `local.state` | only with `backend`: `"local"`, and required there. A folder on this machine for what the pools of the site share: the start slots of sessions (`.starts`: all pools of the site pace their session starts together), the output of helper jobs (`job-logs`, where `tools/job.sh` writes) and their records (`jobs`). It stands where `slurm.clock` and `slurm.job_logs` stand on a cluster. A folder that is not there is made for this user alone. One that is there must be this user's, with no write right for the group or for others (another user of the machine could rename what lies in it): otherwise no job of this machine is started, and the request and `tools/launch.sh POOL status` say why | `"~/c2v/state"` | the site file is refused: a site without a scheduler must say where this goes |
| `local.gpus` | with `backend: "local"` only, and required there. The GPUs of this machine that the harness may use: 1, 2, 4 or 8 of them, each by its index in `nvidia-smi` or by its UUID. No other GPU is ever used (below: one local machine) | `[0]` or `["GPU-1a2b..."]` | refused: another number of GPUs, a GPU named twice, a GPU the machine does not have. In a site file without `backend: "local"` every `local.*` key is refused |
| `local.sessions` | optional. Model sessions at once on the machine, with or without a GPU. Left out: what the CPU threads and the memory carry (2 threads and 4 GB each; a starting value, not measured) | `2` | a value that is no whole number above 0 is refused |
| `local.seats_per_gpu` | optional. Sessions and code tasks that share one GPU at most. Left out: as many Blender processes of 5 GB as the smallest named GPU holds beside 1 GB, 6 at most | `1` | the same |
| `local.renders` | optional. Farm workers at once; each has a GPU to itself. Left out: one per named GPU | `1` | the same; more than GPUs is refused |
| `local.frame_seconds` | optional (left out: `"stretched"`). `"stretched"`: the seconds of a frame are multiplied by how much slower this GPU is than the reference card, so a frame has the samples the reference card gives, as far as that factor holds for the scene. `"reference"`: the seconds stay, and a slower GPU reaches fewer samples. In both, the delivery says when a time limit ended frames (the fact `samples_reached`) and names a loss (`lacks.samples`) where it is measured that frames got less than the reference card gives | `"reference"` | another value is refused |

A site with one model tool (`models.mode`: `"codex"` or `"claude"`) may leave out the three keys of the other tool:
with `"codex"` the keys `tools.claude`, `logins.claude` and `models.claude`, with `"claude"` the keys
`tools.codex_package`, `logins.codex` and `models.codex`. They are not asked for and never read, also when the file
still names them. `tools.bwrap` stays required: on a machine without the Codex package it names the bubblewrap of
the system. Without `models.mode`, and with `"both"`, all six are required. `common/needs.py` says what a run needs
of a tool: its program, its login file, how long the login must still last. Not ready in this release: a run of one model tool (`models`: `codex` or `claude`; the site's `models.mode`). Leave both keys absent; see "Known issues" in CHANGELOG.md.

With `"claude"`, two things to know (`needs.notes`). Where `tools.bwrap` names the file inside the Codex package, the
sandbox of a Claude session is started with that file: it works, and a machine without the Codex CLI names the
bubblewrap of the system. And a session has `rg` only where the system has one: on a site with both tools it is a
file of the Codex package, which a Claude session is not shown.

A site without a scheduler (`backend`: `"local"`) may leave out the whole group `slurm`. It is not asked for and
never read, also when the file still names it: no account, no partition, no request of a kind, no request clock.
The site then answers from `local.state`: the start slots are in `<local.state>/.starts`, helper jobs write to
`<local.state>/job-logs`. A worker of this machine has no end (the minutes of every kind are ten years). A key
of the group `local` in a site file whose backend is `slurm`, or left out, is refused like any unknown key.
`pool/backend.py` says what a backend is and how a further one is added; `pool/local.py` is the one for this
machine.

### The kinds of node (`slurm.kinds`)

The supply orders nodes by kind (`pool/supply.py`). The names are the program's: options such as `--sess-kind gpu8i:1,gpu8L:1`
and the order of the farm shapes use them. What a kind asks of Slurm is the site's.

| kinds | used for | the request must ask for |
|---|---|---|
| `gpu8`, `gpu4` | sessions, short jobs offered to every GPU partition | 8, 4 GPUs |
| `gpu8L`, `gpu4L` | sessions that need a long node: the long partitions only | 8, 4 GPUs |
| `gpu8i`, `gpu4i` | sessions, the partition for interactive work (it often starts a long node soonest) | 8, 4 GPUs |
| `farm8`, `farm4`, `farm2` | frames only, any partition, may be preempted | 8, 4, 2 GPUs |
| `farmA8`, `farmA4`, `farmA2` | frames only, every partition at once | 8, 4, 2 GPUs |
| `farmL8`, `farmL4`, `farmL2`, `farmL1` | frames only, the long partitions alone (for when the short one is at its limit of nodes per user) | 8, 4, 2, 1 GPUs |
| `cpu` | judges, reviewers, sound, schedulers | no GPU |

A cluster with one GPU partition gives every GPU kind the same partition. A cluster whose nodes have fewer than
eight GPUs cannot serve the kinds of eight: give them a request the cluster accepts (the supply counts the GPUs of
the name, so the node should have them), or leave them out of `--sess-kind` and `--farm-shapes`. `minutes` is the
most a job of that kind asks for; the supply asks for less when less is needed.

Nothing checks that a request asks for the GPUs of its kind: the supply plans with the number in the name
(`gpu8*` and `farm*8` 8, `gpu4*` and `farm*4` 4, `farm*2` 2, `farmL1` 1, `cpu` 0), whatever the node then has.

## One local machine

With `backend: "local"` the workers of a pool run on this machine. `node/machine.py` reads the keys `local.gpus`,
`local.sessions`, `local.seats_per_gpu`, `local.renders` and `local.frame_seconds`, measures the machine (the GPUs,
their memory, the driver, CPU threads, memory, and the time of one sample of a small benchmark picture on each GPU)
and keeps the result in `POOL/machine.json`. The check of the pool and the start of the local worker measure, where
the GPU compute cache below `blender.gpu_cache` is there or can be made; a run keeps a copy (`RUN/machine.json`)
and goes by it. Nothing below is entered on a cluster.

**What `python3 siteconf.py` says of the group `local`.** With `backend: "local"` a file that leaves `local.gpus` out,
or gives it as an empty list or as a value that is no list, is refused by `python3 siteconf.py`, in the sentence of
`node/machine.py`. Of the commands of `tools/launch.sh` only `init` runs `python3 siteconf.py` (before it makes the
pool, so no pool is made from such a file); the later commands of a pool read the copy that `init` took and do not run
it again. `python3 siteconf.py` alone checks the form of the file and this required key, not the values of the group:
how many GPUs are named, an entry that is neither an index nor a UUID, a GPU named twice, a limit that is no whole
number above 0, more render workers than GPUs, a `local.frame_seconds` that is neither word. A file with such a value
is taken by `python3 siteconf.py`; `node/machine.py` refuses it when a run is made (`pool/mkrun.py`) and when the
machine is measured. The check of the pool (`tools/launch.sh POOL check`, `pool/precheck.py`) measures the machine and
says the sentence of `node/machine.py` with what to do; where the GPU compute cache below `blender.gpu_cache` is not
there and cannot be made, it says that instead, does not measure the machine and says nothing of such a value. For its
one refusal, of the key that is not named, `siteconf.py` needs `c2vtree.py` and `node/machine.py` beside it, as in a
checkout and in a pool's install: a copy of `siteconf.py` laid alone in a folder still refuses that file (it ends with
1 and never says "ok"), but with Python's own error that names the module `c2vtree`, not with the one line. Every other
answer of `siteconf.py` (the other verbs, `check` of any other file, the module imported) needs the standard library
only, alone as in the tree.

**Every kind of node is the whole machine.** Whichever kind the supply asks for (the 17 kinds above), it stands
for all GPUs of `local.gpus`, and the one worker gets the limits as `PILOT_MAXPG`, `PILOT_PACK`, `PILOT_MAXSESS` and
`PILOT_RENDERS` ([CONFIG.md](CONFIG.md)). The worker plays every part: sessions, code tasks, frames.

**A task sees its GPUs and no other.** A task is given its GPUs by UUID in `CUDA_VISIBLE_DEVICES`, and its sandbox
has a new `/dev` with the driver's own files and the device files of those GPUs only (`node/box.sh`; a farm worker
the same). Another GPU of the machine cannot be listed or opened from inside. A task without a GPU gets `-1` and no
GPU's device file, as on a cluster. When the driver does not say which device file belongs to a GPU, the task gets
none: it fails, it is never given every GPU. Where the driver's files are is asked of the machine, once by every
process that needs them, and kept in no file (`node/machine.py`, `driver_files`): the driver's folder is the one
under `/proc/driver` that holds `gpus`, and its name is the name of the device files in `/dev`. Where more than one
folder holds `gpus`, it is the one whose `gpus` holds the file `information` of a card. Several such folders of which
not exactly one holds that file, or a name with a character other than letters, digits, `_` and `-`, are refused
with what was found: the machine is not measured and no task is started behind a fence that could not be made. A
machine where no folder holds `gpus` is left as it is (a test without GPUs), and the check says so.

**Two limits.** `local.sessions` bounds the model sessions, `local.renders` the farm workers. A code task (a render
that checks a scene) is neither; it takes a seat on a GPU (`local.seats_per_gpu`). A task that asks for a GPU to
itself never shares one here, however long it waits; while it waits no other task is seated on a GPU and no farm
worker is started, so it is not starved. A task that asks for more GPUs at once than `local.gpus` names ends at
once with that reason.

**Waiting is not work.** On one machine a task often waits for the GPU. That wait is added to the task's time, as
a hold on an account is: it cannot make a task, a stage or a run fail.

| clock | on a cluster | on `local` |
|---|---|---|
| a task's minutes (`deadline`, `hard`) | run from the hand-out; for a task with a GPU to itself from its start. A hold on the account and a wait for a person are added | the same, and the time the task sat in this machine's queue is added: the minutes measure execution. The record says how much the queue gave back (`waited_s`); the waits are in `RUN/queued.jsonl` |
| the queue time of a task with a GPU to itself (40 minutes) | the task is lost when no node starts it in that time | does not run out |
| the scheduler's waits for answers (`closure_wait_min`, `gfx_wait_min`, `pilot_motion_wait_min`, the close looks, the check of the frames) | run from the question | stand still while a task of the run waits in the queue |
| the farm: 30 minutes without a new frame while workers are on it | 30 minutes | 30 minutes times the factor of `RUN/frame_seconds.json` |
| the farm: four hours without a frame | four hours | stands still while no worker is on the farm (the GPUs are with the sessions). When every GPU has ended its work on the farm, that is said at once |
| the minutes of a code task with a GPU | as the scheduler sets them | times the factor (with `"stretched"`) |
| the seconds of a frame (`budget`, `view_s`, `reel_min`) | the config's | times the factor (with `"stretched"`); `RUN/frame_seconds.json` says what was asked and what is in force |
| the minutes of a model session | the config's | the config's: they are not stretched |
| a task that its worker held when the worker went | comes back with what is left of its time; given up when that is too little to start again (45 s for a code task, 240 s for a session) | comes back with its whole clock, twice at most, then as on a cluster. The time without a worker is added either way |

**A worker that went.** The worker of this machine can stop, be killed, or go with a restart of the machine. A
task it held goes back to the queue: the worker sends it back as it stops, or the next worker takes it back once
the old one has given no sign of life for two minutes. Such a task starts over: it gets a new work folder made
from its inputs, and a model session a new conversation. Its session home and its cache folder are the same; the
folder and the logs of the attempt that ended stay on the disk and are not shown to it. So on `local` it comes
back with its whole clock, twice at most (`RETURNS` in `node/hold.py`). From the third time on it has what was
left of its time when the worker went, as on a cluster, and a session with less than 240 s left is given up. The
time between the worker's last sign of life and the task's return is never taken from its clock. A model
session that starts over uses its tokens again.

Each return is a line of `RUN/queued.jsonl` with `why: "worker gone"`. A return with the whole clock also has
`again` (1 or 2). Every other return has `spent`: the seconds the task had worked for the worker that went. They
are not given back, and the worker's log says so in one line. The task's record carries `returned` (how often)
and `returned_s` (the seconds given back; they are part of its `waited_s`). The delivery says it all under
`returned` in `RUN/film/delivery.json`: how many tasks were started again with their whole clock, and in `past`
each task that came back with only the time it had left, how often, and the seconds that were not given back. So
a reader sees why a clock ran out on a machine that kept losing its worker. None of it is a loss of the film. The
frames of a farm are not such tasks: a rendered frame stays, and the frames a worker had taken go back to the
farm's queue.

A task that is sent back is started again only when enough of its time is left for a start (240 s for a session,
45 s for a code task, as on a cluster). A session whose whole clock is those 240 s is therefore not started again:
it is given up, its record says `lost`, and the scene goes on without its answer. Such a task is not counted
among those that were started again. The worker writes a line of `RUN/returned_lost.jsonl` for it, the delivery
names it under `returned` in a list of its own, `lost`, which is there only when it happened, and the scene's log
says it in a sentence of its own. `status` says how many times that happened. The list does not say what the film
lacks by it: that stands under `lacks`, in the words of the stage that needed the answer (a scene whose sound
session was given up goes out silent, and `lacks` says so).

One going of a worker is one return, however many lines say it. A worker that is killed while it stops, after
its line was written and before the task was back in the queue, leaves the claim to the next worker, and that
one writes a second line for the same claim: the same `start`, the same `again`. The task's count of returns
and its clock take the two lines once, and so does `returned` in the delivery: one return, with the seconds of
the longer line. The same holds for a task that is past its two returns and is killed in the same way: it has
two lines with `spent`, its clock takes them once, and `past` in the delivery counts one going (`times`), with the
seconds of the longer line (`given_s`, `spent_s`).

**The seconds of a frame.** A frame is rendered inside a number of seconds; the samples a shot asks for are the
most a frame may take. The reference card (`REFERENCE` in `node/machine.py`: an H100 with 80 GB) ends frames by
their time limit too, so a frame its limit ended is not by itself a loss. The measure is what the reference card
gives in the reference's seconds. The benchmark says how many times longer one sample takes on the slowest named
GPU: the `factor` (1.0 for a GPU within 3 % of the reference or faster; 3 % is the spread of the reference's own
measurements). With `"stretched"` a frame gets that many times its seconds and so has the samples the reference
card gives, as far as the factor holds for the scene. With `"reference"` a frame keeps its seconds. A machine
whose speed could not be measured is an error under `"stretched"`, never a factor of 1.

The scheduler of a scene takes these seconds at its start (`sched.py`, `local_start()`), after the stamp of the
run was looked at, and writes `RUN/frame_seconds.json` then. The checks of the config that read `reel_min` and
`budget` are made on what was asked and once more on what is in force. A run whose `stamp.json` is no stamp is
not started: one line on stderr ("stamp mismatch for RUN: ...") and the exit code 78, as for a run of another
install. A farm worker asks for the stamp of its run as the first thing of its work (`node/pworker.py`,
`local_start()`), not while its file is loaded; a `stamp.json` that is no stamp ends it with the same line and
the exit code 78 before it takes a frame.

**A run stays in the backend it began with.** A scheduler and a worker that began a run as `local` keep its waits
and its clocks as `local` to their own end, whatever happens to `RUN/stamp.json` afterwards (`node/hold.py`,
`STARTED`: what `local_run()` answered at the first question of the process, for each run folder). Where something
of the run would start on the machine, the stamp is asked again and must still say `local`:

- The worker of the machine starts nothing of a run whose stamp does not say `local`, at its first look or
  later: no task, no scheduler, no farm worker (`node/agent.py`, `local_refused()`). That is a run without a
  `stamp.json` in the pool of a local site, a run stamped by another backend, and a file that is no stamp. The
  worker writes one line to its log and one line to `POOL/alarm.log`, once for the run: "stamp mismatch for RUN:
  RUN/stamp.json is not there" (or: says the backend "slurm"; is no stamp), "and this is the worker of one local
  machine: it starts nothing of the run", and the way on. What already runs for the run goes on with the clocks
  it began with, and nothing is written into the run. The way on: put the file back as the run was made and
  start the worker again. A worker that has refused a run refuses it to the end of its life. The look that
  lets a run in is held as the worker's first answer for it. The words of a refusal are those of the process's
  first look at the run (`node/hold.py`, `says()`): asked a second time in one process that found no stamp at
  first, they may name what was held from that look and not what the folder holds now (a `local` stamp put there
  since is told as the backend "slurm"). No program asks twice: the worker keeps its first words
  (`local_refused()`) and a farm worker is a new process; and such a second answer is a refusal, never a start.
- A farm worker that the worker of the machine started gets the word `--local` on its command line
  (`node/pworker.py`). When its own look at the stamp does not say `local`, it ends before it takes a frame, with
  one line of the same kind and the exit code 78. The worker of the machine then refuses the run as above and
  does not count that end against the GPU. A worker of a cluster never gives the word.
- A scheduler that lives is stopped where it hands out a task, by the door of the start's own look at the stamp
  (not in this part). Until then its tasks wait in the queue, and waiting is waiting.

What this does not do: a scheduler that is started again on a run whose `stamp.json` is gone reads "no stamp",
and to these rules that is a run of a cluster. The config of a run does not say its backend.

What `RUN/film/delivery.json` says of it:

- The fact `samples_reached`, whenever a time limit ended a frame: how many frames, the least they reached of what
  they asked for, the mode, the factor, whether the GPU was free when it was measured (`measured_free`), how many
  of the frames shared the GPU with another compute program, how many were rendered twice, and the sentence above.
  The scene's log has one line. A fact is no loss.
- The loss `lacks.samples`, which the scene's last line counts, only where it is measured that frames got less
  than the reference card gives. With `"reference"`: on a GPU measured slower than the reference, or not measured,
  every frame its limit ended (you chose it; it is still said); on a GPU as fast as the reference, the frames its
  limit ended while another compute program was on the GPU. With `"stretched"`: a frame its limit ended on a GPU
  that was not as it was measured (in use by another program while it was measured, or with another compute
  program on it at that frame) is rendered once more, its limit times samples asked / samples reached and a tenth
  more, 4 times at most. A frame that the longer limit ends again is the loss; one the second render brought to
  its samples is not.
- A frame on a free, measured GPU is never rendered twice: a heavy scene costs what it costs on a cluster, times
  the factor.

The record of each frame (`FARM/records/*.jsonl`) has `samples`, `samples_reached`, `time_limit_s`, `try_s` (the
seconds of its last render alone), `others` (the other compute programs on the GPU after its render; `null`: not
known) and, when it was rendered twice, `first_try` (what the first render reached, its limit, the ground) and
`others_at`.

- `others` of a frame that was rendered twice is the reading after its FIRST render, and the record says so:
  `others_at` is `"first render"`. A frame rendered once has no `others_at`.
- Who else was on the GPU during a second render is NOT READ. The worker counts the other programs as the
  driver's list less its own program, and after a second render its own program is not on that list (measured on
  a real GPU), so a count taken then would be one too low.
- `with_another_program` of the fact `samples_reached` counts by the same reading.

The measure says of itself whether it can be trusted. `POOL/machine.json` keeps for each GPU what else used it
before and after the benchmark (`bench.others`: per cent at work, memory in use, compute programs) and whether it
was free (`bench.free`; of all named GPUs: `bench.free` of the file). A GPU that worked 10 % or more for others, or
that held a compute program, was not free: the check's lines say so with the numbers. Nothing is corrected. Such
a measure is not kept: the next start of the pool's job, or its check, measures again. Close the other programs
first.

- A program of yours that stays on the GPU (a service, a second user) makes every check and every start of the
  pool's job render the benchmark again and warn. That is all it does. The benchmark takes about 80 s on the
  reference card once the GPU cache is filled, and about 180 s there while another render uses the GPU (both
  measured). A run made then keeps the factor that was measured with that program on the GPU.
- When the driver gives no whole reading, `bench.free` is `null`. The check says in one line that it is not known
  whether the GPU was free. Such a measure is kept and is not made again by itself (the check measures again when
  `POOL/machine.json` is not there).
- The reading is what the driver shows the harness. Started inside a container, the harness may be shown none of
  the compute programs that run outside it. Then only the per cent of work tells that a GPU was in use: a program
  that holds memory there and does not work is not seen.

A limit: one benchmark picture stands for every scene. A GPU that is slower than it was measured for a cause the
harness does not look at (heat, the CPU, a scene that does not scale as the benchmark does) is not seen. The fact
`samples_reached` with the factor is then all a reader has.

**GPU memory.** A render that does not fit the memory of its GPU is never made smaller, never given fewer
samples or fewer frames, and never moved to the CPU.

- The record of every code task with a GPU says what the GPU held (`gpu_mem`: `total_mb`, `peak_mb`, `free_mb`);
  `FARM/gpu_mem.jsonl` has a line for every farm worker.
- A code task whose own output says that the GPU ran out of memory, while other tasks could share the GPU, runs
  once more with the GPU to itself: the same command, the same picture.
- If it had the GPU to itself, the scene stops and waits (`RUN/blocked.json`, kind `MemoryShort`, and a line in
  `POOL/alarm.log`). The sentence names the task, the GPU, its size, what was free when the render began, what
  other programs held, and the render's own words. `python3 gate.py RUN --resume` runs the task again with its
  whole time.
- The quality check's one more render of suspect frames (`qc_act: "act"`, task `qc_again`) goes by the same rule.
  When it did not fit its GPU, the scene stops and waits at stage `6b-qc` with that sentence. The suspect frames
  are not passed on as "not rendered again". `--resume` makes the stage again and the render runs again. A render
  that failed for another reason is recorded as on a cluster.
- The quality check waits for that render as long as the task has on this machine: `qc_again_min` times the
  measured factor (`minutes` in `RUN/tasks/qc_again.json`), plus 90 s. A render that did not come back by then is
  left, and the sentence names those minutes.
- Two limits. The scene goes on with the frames as they were, and the record of stage `6b-qc` names memory:
  (1) a render that ran out of memory while it shared its GPU, with less than 20 s of its time left, is not run
  again alone; the worker reports it lost and the record's `error` says why; (2) a render that runs again alone
  has only the time that was left to it. Its record says why it ran alone (`gpu_mem.alone_for`:
  `gpu_memory_short`), also when its time ends first (rc 124).
- A farm worker whose GPU runs out of memory ends with the reason `gpu_memory_short` (`FARM/bad`). When every
  GPU of the machine has ended its work on the farm, the scene waits in the same way; the frames that are
  rendered stay.

What makes a scene fit and changes no pixel: close the other programs on the GPU (`nvidia-smi` lists them; a
desktop and a browser hold memory); let fewer tasks share a GPU (`local.seats_per_gpu`: one Blender process of a
session held 3.9 to 5.1 GB on the reference card); name a larger GPU in `local.gpus`. Rendering in tiles is not
such a way: the kit renders a frame as one tile because a time limit counts for each tile, and at 3840 x 2160
tiles saved 0.1 to 0.4 GB of 4.0 GB in the scene that was measured.

What changes the picture is the owner's choice, written in the run's config, and the harness never makes it by
itself: a lower resolution (`res`), fewer frames, a scene with less geometry or smaller textures, and
`local.frame_seconds: "reference"`.

All of this was measured on H100 cards with 80 GB, some of them made short of memory by another program. No
consumer card was tested.

## A pool keeps its site

`tools/launch.sh POOL init` copies the site file in force into the pool's frozen install (`INSTALL-COPY/site.json`)
and writes its digest (`site`, a SHA-256) into `POOL/install.json`. Every later command of that pool, its supply and
the nodes it orders read the copy. `launch.sh POOL check` says whether the copy is still the recorded one, and a node
that finds another site file in force than the one recorded leaves at once with a message. To change a value for a
pool that exists, make a new pool. `init --live` runs from the checkout itself and wants the file at
`CHECKOUT/site.json`.

The digest is of the file as it is written. A file that writes out `"backend": "slurm"` or `"mode": "both"` says
what a file without these keys says, and every program reads the two alike; but it is another file with another
digest, so a pool made with the one is not served under the other.

## Who reads it

- **Tools on the login node** (`tools/launch.sh`, `pool/mkrun.py`, `pool/supply.py`, `node/hold.py`, `pool/notify.py`): `import siteconf`.
- **Job scripts** (`tests/ck.sh`, `tools/drystart_job.sh`, `tools/recut_job.sh`, ...): a batch script cannot read a
  file in its `#SBATCH` lines, so they carry no account and no partition. Submit them with
  `tools/job.sh [sbatch options] SCRIPT [ARGS...]`, which adds `-A`, `-p` and the log folder from the site file
  (`tools/job.sh --print ...` shows the line). Inside, they take the nodes' Python from the site file.
- **Nodes** (`node/head.sh`, `node/agent.py`): the supply orders them with the environment of its own process, and the install
  it names holds the pool's copy.
- **The sandbox** (`node/box.sh`): reads the site file for what it shows a session (`~/blender`, `~/codex`, `~/bin/ffmpeg`,
  `~/bin/claude`) and what it hides.
- **Sessions** need nothing of it: inside the sandbox every path is under `/home/c2v`, the same on every site, and
  the site file is not visible there.
- **The reports of a run** (`usage.py RUN`, `report.py RUN`, `poolreport.py`) do not read the site file. Each asks
  `siteconf.py` one question, the stamp a run was made with (`siteconf.made`: `RUN/stamp.json`, the backend and the
  models mode of a run that was made with one of its own), and looks for that file: two calls for each run folder a
  process asks about. `usage.py` loads `siteconf.py` only for a run that has the file. NAMED LIMIT of the one-tool
  modes, not cured: `report.py` and `poolreport.py` load `siteconf.py` for every run, also for a run made by `slurm`
  and `both`, which has no stamp; and `usage.py RUN` loads `c2vtree.py` at its start for every run (the words it
  prints for a run with a stamp are in a group folder). The tree before these modes loaded neither in these
  programs and did not look for the file. The output for a run without a stamp is as it was.
- **Tests** (`tests/ck.sh`): the sandbox of the tests clears the environment, so `ck.sh` copies the site file in
  force to the copied tree and the test loop names it in `C2V_SITE`.

`python3 siteconf.py sh` prints the values as shell assignments, `python3 siteconf.py digest` the digest,
`python3 siteconf.py path` the file in force.
