# One machine, one model subscription: from an empty machine to a first film

> **Experimental in v0.2.1.** Keep both model tools enabled. Leave `models` out of the run configuration
> and `models.mode` out of the site file. Single-tool mode is still under review.
> See the [known limitations](LIMITATIONS.md#features-under-review) and [changelog](../CHANGELOG.md).

Treat the commands below as a reference for the experimental workflow. For a first run, see the
[cluster quick start](QUICKSTART.md). The [local backend](BACKENDS.md) can also use both tools without Slurm.
An end-to-end run with real sessions on that setup is [unverified](HARDWARE.md).

This is the path for one person with

- one Linux machine with one NVIDIA GPU, **no Slurm**;
- a ChatGPT subscription that includes the Codex CLI, **no Claude account** and no API key.

It ends with the film of the minimal example: one 4-second shot at 960 x 540, made by the same harness that a
cluster runs. Section 9 describes the corresponding setup with Claude Code alone.

**Which tree this page is true of.** A tree that holds every part of this path; "The parts of this path" below
lists them. The test records call the first build with all these parts `join7`.
A tree that lacks the parts of one machine does not know the site key `local.gpus` or the site key
`local.state`: there `python3 siteconf.py` refuses the site file of section 4. That is the sign of such a
tree, not a fault in your file, and this page is not for it.

**On a machine without Slurm the site file must say `"backend": "local"`.** The template of section 4 says it.
Without that key the harness orders its workers from Slurm, as on a cluster, and nothing tells you that there
is no Slurm: `check` passes and names no scheduler, `supply` starts, no worker comes and no task is done, and
`status` and the alarm log say nothing about it. The one sign is in the file `supply.out` of the pool: lines
like `supply sbatch failed for cpu (2 in a row; not again for 120 s): FileNotFoundError(2, 'No such file or
directory')`. That is what the commands of the cluster path did on a machine with no Slurm command (measured on
the reference tree, commit 84f8122). This ID identifies the build used to prepare v0.1.0. It does not resolve
in the public repository. A tree that has every part of this path does the same with a site file
that lacks the key. That was measured too, on a machine with an H100, with no render and no model session, real
or stand-in: only what the commands say was read. It was measured on a trial build of such a tree, made to be
looked at; it was not measured again on the tree this page is delivered with. There `check` exited 0 and named
no scheduler, no worker came, the line of `supply.out` ended in `sbatch: command not found` or in
`FileNotFoundError`, `status` exited 0 and said nothing about it, and the alarm log stayed empty. It is a known
limit, not a fault that is being cured: the cluster path is left as it is. If you see such a line: put the key
into `site.json`, make a new pool, and `check` again.

Read [HARDWARE.md](HARDWARE.md) first. It says which machine this path was tested on and what is **not
verified**. In short: the tests ran on H100 cards with 80 GB; that says nothing about a consumer card. With
real model sessions only this was tried: a session of one word through the sandbox, three times. The Codex CLI
answered; Claude Code did not start the first time and answered the second ([HARDWARE.md](HARDWARE.md), "Real
sessions"). Not shown: a session of a run, a film made on this path with real sessions, a machine without the
Codex package (section 9), any consumer card. The cluster path is [QUICKSTART.md](QUICKSTART.md); nothing here
changes it.

**The parts of this path.** One machine without Slurm and one model tool are built from several parts of the
tree: the site's choice and the checks (`siteconf.py`, `pool/precheck.py`), the backend `local`
(`pool/local.py`), the measuring of the machine and the return of a task whose worker went (`node/machine.py`,
`node/hold.py`), the sandbox for one tool (`node/box.sh`), and the one-tool mode of the seats and the logins
(`common/lib.py`, `pool/mkrun.py`, `node/hold.py`). This page describes a tree that has all of them. Where a sentence of
[HARDWARE.md](HARDWARE.md) needs one of the parts, it says which.

## 1. What you need

| | |
|---|---|
| Linux on x86_64 | tested on Ubuntu 22.04. The sandbox is bubblewrap: a normal user must be allowed to make user namespaces |
| One NVIDIA GPU and its driver | `nvidia-smi` must list the card. Every frame is rendered with Cycles on CUDA; nothing is rendered without a card |
| A ChatGPT subscription with the Codex CLI | you log in once, with your account. No API key is used, anywhere |
| `git`, `python3` (3.8 or newer), `curl`, `tar` with `xz` | from your distribution. Nothing is installed with `pip` |
| Free disk | 2.5 GB for the programs of section 2, as measured; the pool of the one recorded run held another 2.5 GB. [HARDWARE.md](HARDWARE.md), "Disk", has the measurements |
| 1 GB free in your home folder | `check` says NOT OK below that. A worker that runs writes an alarm when the home falls below 1 GB, and goes on |

Check the first two now:

```bash
nvidia-smi --query-gpu=index,name,memory.total,driver_version --format=csv
git --version && python3 --version && curl --version | head -n 1
```

## 2. Install the programs

Nothing here needs root. Everything goes below one folder in your home, `~/c2v`. Keep it there: the sandbox
hides your home from every model session, so a session cannot read your pools, your logins or your files.

```bash
ROOT=$HOME/c2v
mkdir -p $ROOT/exp $ROOT/assets $ROOT/tools $ROOT/state $ROOT/gpu-cache
cd $ROOT/tools
```

The later sections use `$ROOT`. In a new terminal, set it again first: `ROOT=$HOME/c2v`.

Blender 4.5 LTS. 4.5.17 is the version that was tested:

```bash
curl -LO https://download.blender.org/release/Blender4.5/blender-4.5.17-linux-x64.tar.xz
tar -xf blender-4.5.17-linux-x64.tar.xz
mv blender-4.5.17-linux-x64 blender-4.5
```

A static `ffmpeg`:

```bash
curl -LO https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz
tar -xf ffmpeg-release-amd64-static.tar.xz
cp ffmpeg-*-amd64-static/ffmpeg ffmpeg
```

The Codex CLI, version 0.177.4 as tested. It is an npm package, so Node.js comes first; both go into
`~/c2v/tools/node` and touch nothing else on the machine:

```bash
NODE=$(curl -s https://nodejs.org/dist/latest-v22.x/SHASUMS256.txt | grep -o 'node-v[0-9.]*-linux-x64.tar.xz' | head -n 1)
curl -LO https://nodejs.org/dist/latest-v22.x/$NODE
mkdir -p node && tar -xf $NODE -C node --strip-components=1
PATH=$ROOT/tools/node/bin:$PATH npm install -g --prefix $ROOT/tools/node @openai/codex@0.177.4
PATH=$ROOT/tools/node/bin:$PATH codex --version
```

The bubblewrap that makes the sandbox comes inside the Codex package. Nothing more to install.

## 3. Log in with your subscription

```bash
PATH=$ROOT/tools/node/bin:$PATH codex login
```

Log in with your ChatGPT account. The CLI writes `~/.codex/auth.json`; that file is your login, and the site
file of the next step names it.

- **Do not use an API key.** Use a subscription login. `check` rejects a login file containing only an API key.
  If the file also contains a subscription login, `check` neither rejects the file nor warns about the key.
- If your shell has `OPENAI_API_KEY` or a similar variable set, it is **not used**: `check` names the variable in
  one line and goes on. No model session ever sees a variable of your shell. You need not unset it, and you
  should never set one for this.

Section 8 says what the harness does with the login, and what it cannot see of your account.

## 4. Get the tree and write the site file

The harness is the folder `nano-code2video/harness` of the repository you checked out, and a pool needs it as a
Git repository of its own. Make one, once, at the root of that checkout. The first line is the one of the
[quick start](QUICKSTART.md#2-get-the-tree-and-describe-your-site); the second writes a bare repository beside
your pools: `git subtree split --prefix=nano-code2video/harness -b c2v-standalone`, then
`git clone --bare --no-local --single-branch --branch c2v-standalone . $ROOT/exp/c2v.git`. Then check it out:

```bash
cd $ROOT/exp
git clone c2v.git c2v
cd c2v
```

Run the commands of this section from that folder, `$ROOT/exp/c2v`.

> **Single-tool example only.** The template sets `models.mode` to `"codex"`. For a normal run, use the
> two-tool configuration in the quick start and omit both `models.mode` and the run's `models` key.

Everything that belongs to this machine is in one file, the site file. A template for exactly this path is in
the tree; one value is yours to fill in, your home folder:

```bash
sed "s|<YOUR_HOME_FOLDER>|$HOME|" site/site.local.example.json > site.json
python3 siteconf.py                              # checks the file and says which one is in force
```

**Look at `"backend": "local"` first.** It is the first key of the template, and it must be in `site.json`. If
you write a site file by hand, or begin from the file of a cluster, write this key before any other: without
it no worker comes on this machine, and no command says why (the head of this page).

`site.json` is not tracked by git. What it says, and when to change it:

| Key | In the template | Change it when |
|---|---|---|
| `backend` | `"local"`: the workers of a pool are processes of this machine | never, on this path. Without the key the harness orders workers from Slurm, and nothing tells you that there is none (the head of this page) |
| `local.gpus` | `[0]`: the first card `nvidia-smi` lists | you want another card, or more (1, 2, 4 or 8 of them) |
| `local.state` | `~/c2v/state` | never |
| `blender.dir`, `blender.gpu_cache`, `tools.ffmpeg`, `tools.codex_package`, `tools.bwrap` | the places section 2 installed to | you installed elsewhere |
| `logins.codex` | `~/.codex/auth.json` | your Codex CLI keeps its login elsewhere (`CODEX_HOME`) |
| `home` | your home, written out by the `sed` line above | never |
| `box.hide` | `[]` | **you keep files outside your home that a model session must not read** (a second disk, a mounted share): list those folders. The sandbox hides `/home` and your home by itself; everything else on the machine a session can read as you can |
| `models.mode` | `"codex"` for the experimental Codex-only example | Omit for normal runs. |
| `models.codex` | `gpt-6.3-astra`, the model of the measured runs | your subscription does not offer it |

**Keep `models.mode`, and run `check` before a start.** A site file without `models.mode` asks for both model
tools. On a machine that has only one of them `check` refuses, in a sentence that names what is missing. A
start that skips `check` does not say it: `init`, `scene` and `supply` go through, and neither they nor the
alarm log nor the logs of the pool name the missing tool. What `status` then said was not the same on the two
machines that were tried. On a machine with the Codex CLI alone (the machine of this page) `status`, typed half
a minute after `supply`, said that the Claude login cannot be read. On a machine with Claude Code alone
`status`, typed half a minute and two minutes after `supply`, did not name the missing tool. Both were seen
with stand-in sessions, which need no model tool; what a real session does then is NOT VERIFIED. It is a known
limit of the mode with both tools on a personal machine. Run `check` first (section 5): it is the road this
page describes.

[SITE.md](SITE.md) explains every key.

## 5. Make a pool and check it

A pool is a folder that holds runs. It works from its own frozen copy of the commit you are on, so commit
before `init` if you changed anything.

```bash
I=$ROOT/exp/c2v
P=$ROOT/exp/c2vruns/first
$I/tools/launch.sh $P init
$I/tools/launch.sh $P check
```

`$I` is the checkout and `$P` the pool; the commands of section 6 use both.

`check` starts no model session and spends nothing of your subscription. It looks at what a start needs and
prints one line each. For its look inside the sandbox it makes a folder `check-...` below `$P/log` and removes
it again. A `check` that is killed leaves that folder (an empty home and the files of its questions, no
login); the next `check` removes it. It removes only a folder whose whole name has the shape a `check` gives
its folder; any other folder in `$P/log` stays. The shape is `check-MACHINE-NUMBER-NUMBER-xxxxxxxx` (the name
of the machine, the number of its PID namespace, the number of the process); `xxxxxxxx` is eight of the small
letters, the digits and `_`. Do not keep a folder of your own under such a name in `$P/log`: a `check` takes it
for one that a killed `check` left and removes it, after 15 minutes at the latest. An earlier tree named that
folder `check-` and eight characters; such a name is not removed, so a pool whose install was replaced by hand
keeps the old folder of a killed earlier `check` (an empty home and at most three files of its questions, no
login).

- the backend and the model tool of the pool: `backend local, models codex`. If no line of `check` says
  `backend local`, the site file of the pool did not choose it (the head of this page);
- the Codex CLI and its login: that it is the login of a subscription, and how long it still lasts (a start
  asks for 8 hours);
- on a tree that has the connector switch (section 9, "The connectors of your claude.ai account"): what a run
  made now gets, and why. The line begins `note   a run made here now`. With the Codex CLI alone it says that
  the switch is on and has nothing to act on;
- your home's free space, Blender, and the library of external material: the folder `~/c2v/assets` (it must
  exist; it may stay empty). The line says which folder a session will see and where the name came from: the
  folder beside the install, or `BOX_ASSETS` of this shell when you set it. A session gets the value of the
  shell that starts `supply`, so run `check` and `supply` from the same shell. `~/c2v/assets` lies inside your
  home, and the line says so: a session can read that folder and nothing above it. The sandbox shows a session
  whatever folder it is given as the library, so `check` refuses one that would show what the sandbox hides.
  It looks at the folder beside the install in the same way as at one that `BOX_ASSETS` names.
  The line is `NOT OK` when the folder, with every link followed, is or holds your home, the folder of a login
  that `site.json` names (also the folder its file leads into when that file is a link), the pool or a folder
  of `box.hide`, or lies inside the pool; and when `BOX_ASSETS` is a relative path (give an absolute path:
  `check` and a session would read it from different folders). A login that `site.json` does not name is not
  looked for: on a site of the Codex CLI alone the folder of a Claude Code login is not refused. So do not
  point `BOX_ASSETS` at a folder that holds a login, a key or anything else a session must not read: a session
  can read everything in that folder;
- the machine, measured: each GPU of `local.gpus` with its memory, the driver, the CPU threads, the RAM, and
  how fast the card renders. For the speed `check` renders a small benchmark picture on each card. From the
  measurement follow the limits it prints: how many sessions run at once, and how many share the card;
- from inside the sandbox, started once: that your home and the pool cannot be seen (said only when the library
  shows neither, the line above), Blender 4.5 and its Python, the CUDA device Cycles finds, `ffmpeg`, the Codex
  CLI;
- the disk; and RAM and CPUs where the machine has less than the machine of the recorded run.

**The first `check` on a new machine takes minutes.** Before its first sample Blender builds the render kernels
of the GPU, once, and keeps them in `~/c2v/gpu-cache`. A line says so before it begins; nothing is printed
while it builds. On the tested H100 the build took about 5 minutes. The measurement is kept in the pool
(`machine.json`), where the worker of the pool reads it, and a later `check` keeps it: it is back in seconds.
[HARDWARE.md](HARDWARE.md), "What `check` measures on the machine", has the numbers.

A line begins with `ok`, `NOT OK` or `note`. **`NOT OK` is something a start is known to fail on**, and the line
ends with what to do. Two lines are stricter than that. Your home or the pool can be seen from inside the
sandbox: a start would not fail, and it is refused for safety. The disk has less free than the one recorded run
wrote: that is a forecast from one run. Put it right and run `check` again; it exits 0 only when no line says
`NOT OK`. A `note`
that says "not verified" means: your machine is smaller than every machine a run was recorded on. That is not a
refusal and not a promise. [HARDWARE.md](HARDWARE.md) has what was measured.

**If the sandbox does not start.** The line is `NOT OK the sandbox does not start`, and it holds bubblewrap's
own words. On a personal Linux the usual cause is that the kernel gives a normal user no user namespaces;
bubblewrap then says `setting up uid map: Permission denied` or `No permissions to creating new namespace`.
Ubuntu 24.04 and later do this to every program that has no AppArmor profile, and the bubblewrap inside the
Codex package is such a program. Two ways on, neither tried in this round (the tested machine has Ubuntu
22.04): install the bubblewrap of your distribution (`sudo apt install bubblewrap`) and name it in `tools.bwrap`
of `site.json` (`/usr/bin/bwrap`); or allow user namespaces as your distribution documents it. A pool keeps
the site file it was made with, so make a new pool after a change of `site.json`, then `check` again.

## 6. Make the run and start it

```bash
$I/tools/launch.sh $P scene marble $P/install/examples/minimal/minimal.json --hi 30 --med 80
$I/tools/launch.sh $P check
```

`scene` makes the run `marble` and starts nothing. The brief is a glass marble that rolls across a desk
([examples/minimal/README.md](../examples/minimal/README.md) explains the config key by key). The second `check`
now also says what the run is expected to use, as an estimate with its source; section 7 says how to read it.

**If `scene` refuses the name.** On a pool whose site file chose a backend or one model tool, a run keeps a
record of that choice (`RUN/stamp.json`), and two refusals come with it, each in one sentence. A `scene`
command that died between writing that record and the run's `sched.json` leaves a folder that the next `scene`
of the same name refuses: remove that folder, or choose another name. And `scene` refuses a name that
`$P/runs.txt` already holds: choose another name. (True of the follow-up of the part with the one-tool mode,
and of `join7`.)

> Leave single-tool mode disabled for normal runs. The command below starts real sessions.

**The next command spends the allowance of your subscription.** Model sessions start within minutes.

```bash
$I/tools/launch.sh $P supply
```

`supply` needs no option on one machine, and the options that shape a cluster's supply are refused by name
([BACKENDS.md](BACKENDS.md)). It starts one process in the background, and that process starts
one worker on this machine when work waits. The worker holds the GPUs of `local.gpus` and does everything:
the sessions, the renders, the film. Both end by themselves when the run has ended.

Watch it:

```bash
$I/tools/launch.sh $P status                     # the worker, the run, holds, the last alarms
tail -f $P/marble/sched.log                      # the scene, stage by stage
cat $P/alarm.log                                 # what needs you
```

**If it does not go.** Two things that were made real on the reference tree (commit 84f8122), on an H100:

- *No worker comes and no task is done.* Look at `$P/supply.out`. A line that begins `supply sbatch failed for`
  means that the pool orders its workers from Slurm: its site file does not say `"backend": "local"` (the head
  of this page).
- *The run fails in its first minute* with `two lead sessions left no usable base.py / regions.json /
  contracts.json: lead: the base does not build or a camera is missing`. One cause that was made real is a card
  with too little free memory. Nothing you are shown names memory then: not the end of the run, not `status`,
  not the alarm log. Blender's own words (`Out of memory`) are in the files of the task, under
  `$P/marble/s/previs_lead/attempt-*/out/`. The run had paid two lead sessions by then. This was measured on an
  H100 whose memory another process held, not on a small card. On a tree with the backend `local` a sentence
  about memory is to show in `status` and in the alarm log: not shown yet.
  [HARDWARE.md](HARDWARE.md), "When GPU memory is too small".

Hold it or stop it:

```bash
$I/tools/launch.sh $P pause codex "why"          # no new Codex session starts
$I/tools/launch.sh $P go codex                   # lift it
$I/tools/launch.sh $P stop                       # the worker ends; what ran goes back to the queue
```

To go on after `stop`: move `$P/stop.flag` aside and run `supply` again. The run continues where it was.
Nothing is deleted by any of these commands.

A task that ran when the worker went (a `stop`, a kill, a restart of the machine) starts over when a worker is
there again. With the part of the tree that returns such a task (`RETURNS` in `node/hold.py`) it comes back with
its whole clock, at most two times; after that it gets back only the time without a worker. Each return is a
line of `RUN/queued.jsonl` (`again`), and the delivery lists it under `returned`: it is no loss of the film
([BACKENDS.md](BACKENDS.md)). A model session that starts over uses its tokens again. A task that is lost after
its two returns with the whole clock is told too: its line in `RUN/queued.jsonl` has `spent`, the seconds it
had worked and did not get back; the delivery has it under `returned`, `past`; the scene's log names it once
(true of the named head of the part that measures the machine and returns a task, and of `join7`).

**A run that waits for you.** A run can stop and wait for a person. A line with the word `BLOCKED` in
`$P/alarm.log` says why and how to go on. When you have done what it asks:

```bash
$I/tools/launch.sh $P resume $P/marble           # the run goes on
```

After that the scene goes on by itself: the supply that still runs starts a worker again at its next look
(every 30 s by default). If no supply of the pool is alive (it was stopped, or the machine was restarted while
the run waited), `status` and the `resume` command say so and name the one command to give,
`$I/tools/launch.sh $P supply`; with `$P/stop.flag` there, move the flag aside first. This paragraph is true
of the successor of the backend's part and of `join7`; it was not shown on a node when this page was written.

**If the machine went down during a run** (a power cut, a crash, a restart). Nothing is repaired by hand and
no flag is moved: nobody ran `stop`. In a new terminal:

```bash
ROOT=$HOME/c2v
I=$ROOT/exp/c2v
P=$ROOT/exp/c2vruns/first
$I/tools/launch.sh $P status                     # before `supply`: no local job of the pool is alive
$I/tools/launch.sh $P check                      # the login, the disk, the card; it measures the machine first
$I/tools/launch.sh $P supply                     # a new worker; the runs go on where they were
```

The first request of the new supply ends what dead jobs left; after a restart of the machine there is nothing
to end. What `status` says:

- Before `supply`: `no local job of P is alive`, and no line about a break. Nobody was there to write one.
- After `supply` has started the worker's job: `BREAK since MM-DD HH:MM:SS (a worker ended without a word: its
  last sign of life): none of the pool's clocks runs until a worker gives its first sign of life`. The break
  starts at the later of the dead worker's last heartbeat and the last tick of its job's record, never at the
  moment it was found. With the new worker's first heartbeat the line goes, and the break is kept as
  `$P/holds/break-START-END.json`.
- Then the last line of `status` is `N tasks were started again after a break`, with `(M times in all)` when
  one was started again more than once. It counts the lines with `again` in `RUN/queued.jsonl`, so it needs
  the part that returns a task (the paragraph above). If a task returns to the queue with too little time
  to restart, its record says `lost`. The preceding line reports those tasks separately. See [SITE.md](SITE.md).

The machine is measured before every first worker, also after a restart, and `status` says so while it lasts.
With `$P/machine.json` there, the same driver, the same Blender, the same cards and a GPU cache that is not
empty, nothing is rendered: 0.2 s. With a new driver or a new Blender, or when the cache folder was lost, it
is measured again: 347 s on an H100 with an empty cache, and no task starts before it ends.

These observations apply to builds that record interruptions on the `local` backend, including `join7`.
Tests with stand-in sessions stopped a worker and its supervisor together. A separate test simulated
power loss by stopping the sandbox that held the running agent. **Not verified:** these six lines on a machine that was really
restarted, and any of it with real model sessions. The two times are an H100's, not a consumer card's.

**The film:**

| File | What |
|---|---|
| `$P/marble/film/film_1080.mp4`, `film_4k.mp4` | the masters; `film_4k.mp4` has the size of the config's `res`, here 960 x 540 |
| `$P/marble/film/delivery.json` | what was delivered and what it lacks. Read it before you judge the film |
| `$P/marble/sched.log` | the run in words |

## 7. What it is expected to use

`check` prints the numbers of **one recorded run** of this example and says where they are from. They are an
estimate, not a limit and not a promise:

- The recorded run was made on a cluster node with 4 H100 cards and with both model tools
  ([HARDWARE.md](HARDWARE.md) has the whole record). It took 73 minutes and 33 model sessions.
- On one card the sessions and the renders share that card, so expect it to take longer. How much longer on
  your card is not verified.
- With one model tool no seat is removed ([CONFIG.md](CONFIG.md), `models`): the sessions the recorded run gave
  to Claude Code are Codex sessions here, and what they use comes out of your Codex allowance. This estimate is for the experimental setup.

When a run of this path has been recorded, `check` uses it and says so. Until then it says in a second line
that the numbers are of another backend or mode.

The record is the file `examples/minimal/recorded.json`. With the backend `local` a run on 1 or 2 cards has a
worker of that size: the one worker holds the cards that `local.gpus` names. Such a run with real sessions was
not shown (the head of this page). [examples/minimal/README.md](../examples/minimal/README.md) still says
that nobody has run this config with real sessions and that a run on fewer than 4 GPUs has no session kind of
its size: both sentences were written for the cluster path, before the record and this backend existed.

**The first run on a new machine.** Measured on the reference tree (commit 84f8122), on one H100 with 15 CPUs
and with stand-in sessions; nothing of this is of a consumer card. With an empty GPU cache every render task
before the farm built the render kernels itself: 240 to 339 s each, against 3 to 15 s on a machine that had
rendered before. The small test scene of the tree took more than 4,298 s that way (the measurement was cut
there) against 474 s. No task ran out of its time. The nearest clock is the first render of a run, the lead's
preview: it has 6 minutes and used 302 s and 314 s in two runs. A slower machine has less room, and when that
task fails the run pays a second lead session.

On this path the first `check` builds the kernels into `~/c2v/gpu-cache` (section 5), and a session starts
with a copy of that folder. Measured on a tree with the backend `local`, on H100 cards with an empty cache
(true of the named head of the part that measures the machine and returns a task, and of `join7`): the first render of the measuring step took 298 s and left one cache file of 51.1 MB, and a whole scene
after it added no file to the cache. The times of that scene's tasks against their clocks were not given to
this page, and nothing of it is of a consumer card: not verified. [HARDWARE.md](HARDWARE.md), "The first run
on a new machine", has the table.

## 8. Your login and your account: what the harness does, and what it cannot see

- **A session gets a copy of your login without the refresh token.** It can use the login and can never renew
  or change it. Nothing else the login file may hold is copied.
- **Where a copy of the login stays, and when it is blank.** A copy is blank when its file holds `{}`. The
  worker makes a session's copy blank when the session ends, and the copy of a hold's probe after its use.
  - *On a tree with the part of the logins* (`blank_pool` in `node/hold.py`; true of a join that holds it): a
    run with one model tool keeps a login only in the home of a session that runs. The worker gives it at the
    session's start and takes it back at its end, on a send-back, on a retry and when the worker stops. The
    copy a run makes its homes from and the homes no session took are blank from the start. What stays is the
    home of a session whose worker was killed or lost its power; the next worker makes it blank when it
    starts. After `stop`, the second line below makes every copy in the pool blank.
  - *On a tree without that part* these are not blank after a run or a `stop`: the copy the run makes its homes
    from (`homes/.seed/auth.json` in the run's folder), the home of a session that was open at the `stop`, and
    the home of a session cut by a kill or a power loss. Seen in one rehearsal with made-up logins: 97 of 100
    such files were blank after a `stop`, and the three others were of these kinds. The tree has no command
    for them. The first line below lists them; delete the files it lists when you will not go on with the
    run. What a run does that goes on without them was not tried.

  ```bash
  find $P -name auth.json -size +2c                # the copies of the login in the pool that are not blank
  python3 $P/install/node/hold.py $P blank all     # after `stop`, with the part of the logins: every copy is made blank
  ```
- **Only the login of a subscription is used.** No program of the tree reads an API key, and the sandbox clears
  the environment of every session.
- **A login ends.** `check` asks that the Codex login lasts 8 more hours. If it is shorter, log in again
  (the line of section 3), then `check` again.
  If a login ends while a run is going, its sessions are refused and the pool holds that tool: `status` shows
  the hold. Log in again on this machine; lift the hold with `go codex` if it is still there. (A login that
  ends in the middle of a run was not tried with a real login in this round.)
- **What the harness cannot see: paid extra usage.** If paid extra usage or credits are switched on for the
  account at the vendor, a subscription that would refuse work goes on and is billed there: nothing in this
  harness sees or stops that; look at the settings of the account. Do that before the first run.
- **One model judges its own work.** On this path the seats that judge and review are sessions of the same
  model that wrote. The records of a run say so (`judged_by`). A vote of these seats is one model's opinion,
  not the agreement of two models. [HARDWARE.md](HARDWARE.md), "One model tool", has the numbers.

## 9. The same with Claude Code alone

This experimental example assumes a Claude subscription and no Codex installation. Keep both tools
enabled for normal runs. Sections 1, 5, 6 and 7 still apply. Use `claude` with `pause` and `go`.

**Install** (in place of the Codex CLI of section 2; Blender and `ffmpeg` as there). Install Claude Code as
its own documentation says; the program is then usually at `~/.local/bin/claude`. The sandbox needs a bubblewrap
of the system, because the one of section 2 came inside the Codex package:

```bash
sudo apt install bubblewrap                      # Debian and Ubuntu; it is then /usr/bin/bwrap
```

**A system bubblewrap was not tested here.** Every test of this round ran with the bubblewrap inside the Codex
package, on a machine that has that package. A machine with Claude Code alone has no such package, so name the
bubblewrap of the system. `check` starts the sandbox once with the bubblewrap you named and says whether it
starts; if it does not, see section 5, "If the sandbox does not start".

**Log in** with your subscription. That is what `claude auth login` does when no option is given. Do not log
in with the option for API billing:

```bash
claude auth login
```

The CLI writes `~/.claude/.credentials.json`. A variable `ANTHROPIC_API_KEY` in your shell is not used by the
harness; `check` names it in one line. Claude Code itself reports that variable as its login as soon as it is
set (`claude auth status`). Whether a session you start by hand is then billed to the key was not verified
here; it is better not to have it set.

**The connectors of your claude.ai account.** A run has a setting `no_connectors`, the connector switch. When
it is on, the worker starts each Claude session of the run with `ENABLE_CLAUDEAI_MCP_SERVERS=false` in the
session's environment; the command line and the session's home stay as they are. It is meant to keep the
connectors of the claude.ai account your login belongs to out of the sessions of a run. A run made on the
backend `local` or with one model tool has the switch on unless something says otherwise:
`"no_connectors": false` in the config of a run turns it off for that run, and the same key in the group
`models` of `site.json` turns it off for the runs made on that site whose config does not name it
([CONFIG.md](CONFIG.md), [SITE.md](SITE.md)). `check` says in one line what a run made now gets, and why: the
line begins `note   a run made here now`. That Claude Code heeds that name was checked once by hand, with version
2.1.358; the tests do not cover a real session. (True of a tree that holds the connector switch of the part with
the one-tool mode, `connectors` in `siteconf.py`. A tree without it has no such setting, and `check` says no line
about it.)

**The site file.** Start from the same template and change the keys of the tool:

| Key | Value |
|---|---|
| `models.mode` | `"claude"` for this experimental example only. Omit for normal runs. |
| `tools.claude` | `~/.local/bin/claude` |
| `logins.claude` | `~/.claude/.credentials.json` |
| `models.claude` | the model of the Claude sessions; the measured runs used `claude-fable-5-2` |
| `tools.bwrap` | `/usr/bin/bwrap` |
| `tools.codex_package`, `logins.codex`, `models.codex` | take them out |

`check` asks that the Claude login lasts one more hour. A Claude login lasts about eight hours, so log in
shortly before a run.

The copy of the login in a session's home is `.credentials.json`. Section 8 says where a copy stays; its
first command line then looks for that name:

```bash
find $P -name .credentials.json -size +2c        # the copies of the Claude login in the pool that are not blank
```

**What a run with Claude Code alone does not have.**

- `rg` is not on the PATH of a session. It comes from the folder of the Codex package, and nothing of that
  package is shown to a session of such a run. No program of the harness calls `rg`.
- The tests of the tree (`tests/ck.sh`) do not start on such a site: the sandbox they run in shows the Codex
  package. That is about the tests of a developer, not about a run.

## Next

- What was tested, on what, and the limits: [HARDWARE.md](HARDWARE.md)
- The backends, and where SSH and Kubernetes would go: [BACKENDS.md](BACKENDS.md)
- Every key of the site file: [SITE.md](SITE.md); every setting of a run: [CONFIG.md](CONFIG.md)
- What does not work: [LIMITATIONS.md](LIMITATIONS.md)
