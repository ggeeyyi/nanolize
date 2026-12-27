# Tested hardware and limits of the one-machine path

What the path of [PERSONAL.md](PERSONAL.md) was run on, what was measured there, and what was not. A cell on
this page holds a measurement with its source, or the words **not verified**. Nothing here is an estimate for a
machine nobody ran.

**An H100 is not a consumer card.** Every test of this round ran on NVIDIA H100 cards with 80 GB of memory, in
compute nodes of a cluster. A result on such a card says that the programs work without a scheduler and with
one model tool. It says nothing about a card with 8, 12, 16 or 24 GB, about its speed, or about a desktop's
RAM and CPU. Those rows say "not verified" until somebody runs them. Not ready in this release: a run of one model tool (`models`: `codex` or `claude`; the site's `models.mode`). Leave both keys absent; see "Known issues" in CHANGELOG.md.

## What was tested

| Path | `check` passes | The minimal example to its film, stand-in sessions | The minimal example to its film, real sessions |
|---|---|---|---|
| One machine, Codex only, 1 x H100 80 GB | not verified | not verified | not verified |
| One machine, Claude Code only, 1 x H100 80 GB | not verified | not verified | not verified |
| One machine, both tools, 4 x H100 80 GB | not verified | not verified | not verified |
| One machine, any tool, a consumer card (24 GB or less) | not verified | not verified | not verified |
| One machine, a second machine by SSH, Kubernetes | not built | not built | not built |
| A Slurm cluster, both tools (the path of [QUICKSTART.md](QUICKSTART.md)) | the recorded run below | on one 80 GB card: [examples/minimal/README.md](../examples/minimal/README.md) | the recorded run below |

"Stand-in sessions" are the tree's own test sessions: every stage runs, the frames are rendered on the GPU, no
model is asked. They show that the path works; they show nothing about what a model makes or uses.

The machine of the tests of this round, where a cell above is filled: a compute node with Ubuntu 22.04.4
(kernel 5.15), NVIDIA driver 535.216.03, H100 cards with 81,559 MiB each, Blender 4.5.17, Codex CLI 0.177.4,
Claude Code 2.1.358. The node was made to look like a personal machine: no Slurm command, a new home on its
local disk, only the named cards visible.

**What of the guide was run as written.** Sections 1 and 2 of [PERSONAL.md](PERSONAL.md), the install, were run
line by line in such a box, which had the network and none of the programs (measured in this round, December 2026). Blender 4.5.17, the
static ffmpeg (7.0.2) and Node.js 22 with the Codex CLI 0.177.4 from npm were there after 29 seconds, each
place the site template names existed, and a sandbox made with the bubblewrap of the Codex package started.
Sections 3 to 6 (the login, the site file, `init`, `check`, the run) were not walked yet: not verified.

**Real sessions.** In this round a real session that answers one word was tried three times through the
sandbox (`node/box.sh`), each time on a tree that joined the parts of this path that existed then. Two answered.

- The Codex CLI, on a site file of the Codex CLI alone: it answered.
- Claude Code, on a site file that names no key of the Codex CLI, the first try: the session did not start. The
  sandbox of that tree asked for the Codex package.
- Claude Code again, on a tree whose `node/box.sh` asks for the Codex package only when the site uses the Codex
  CLI: it answered (3 seconds; 0.0391 dollars, as the CLI stated it).

So a logged-in CLI starts and answers inside the sandbox in each of the two one-tool modes, on a tree that has
the sandbox's part for one tool. On a tree without it a site with Claude Code alone starts no session, and
`check` says `the sandbox does not start`. It does not show: a machine without the Codex package (the
bubblewrap that started the Claude session came from the folder of that package), a session of a run, any cell
of the table above, any consumer card. Not ready in this release: a run of one model tool (`models`: `codex` or `claude`; the site's `models.mode`). Leave both keys absent; see "Known issues" in CHANGELOG.md.

## Recorded runs of the minimal example

These are the runs that `tools/launch.sh POOL check` quotes when it says what a run is expected to use. The
table is made from `examples/minimal/recorded.json`; a test holds the two together. The commit in the row Tree says where the run was made: it is the internal id of the tree the public v0.1.0 was made from, and it does not resolve in this repository.

<!-- recorded:begin -->
| | Run 1 |
|---|---|
| Example | minimal |
| Backend, models | slurm, both |
| Machine | 4 x NVIDIA H100 80GB (81,559 MiB each), 60 CPUs, 240 GB RAM |
| Delivered | yes |
| Wall time | 73 minutes |
| Sessions | 25 Codex, 8 Claude; 6 at once at most |
| Codex tokens | 80.1 M input, 78.5 M of them cached; 0.26 M output |
| Claude sessions | 3.04 dollars, as their logs state it |
| GPU hours | 4.9 held, 0.24 of them rendering frames |
| GPU memory, peak | 12,060 MiB on the GPU that held the sessions; 4,213 MiB on a GPU that only rendered; 5,082 MiB in one Blender process |
| Disk | 2.5 GB written into the pool |
| Tree | commit 84f8122, 2026-12-24 |
| Source | the checks of release v0.1.0: one run of the minimal example on one Slurm node |
<!-- recorded:end -->

No run of the one-machine path is recorded yet. Until one is, `check` quotes the run above and says in a second
line that it is of another backend and mode.

## What a machine needs: measured, and not verified

| | Measured | Not verified |
|---|---|---|
| GPU memory | the peaks of the recorded run above, on 80 GB cards: 12,060 MiB where up to 6 sessions shared one card, 5,082 MiB in one Blender process, at 960 x 540 | the smallest card the minimal example fits on. On one card the sessions and the renders share its memory. Larger pictures need more |
| GPU speed | the recorded run rendered its 96 frames in 0.24 GPU hours on H100; the benchmark of `check` takes 0.02736 s for one sample on that card, driver 535.216.03 (measured in this round, December 2026) | any other card |
| RAM | the node of the recorded run had 240 GB for 4 cards | how much a run uses. The recorded run did not write it down |
| CPU | the node of the recorded run had 60 CPUs for 4 cards | how many a run needs |
| Disk | the programs of [PERSONAL.md](PERSONAL.md), section 2 (measured in this round, December 2026): Blender 1.1 GB, Node.js with the Codex CLI 600 MB, ffmpeg 77 MB; `~/c2v` held 2.5 GB after that section, 431 MB of it the three downloaded archives, which nothing uses afterwards. The recorded run wrote 2.5 GB into its pool; the frozen copy of the install is 31 MiB; a run with stand-in sessions (`examples/minimal/dry.sh`) leaves 1.2 GB. Every session folder that renders keeps its own copy of the render kernels, 51 MB: 39 folders and 1,993 MB for the small test scene of "The first run on a new machine" below | what a run on one machine writes |
| Linux | Ubuntu 22.04.4, kernel 5.15 | every other distribution. In particular one that restricts user namespaces for a normal user: Ubuntu has such a restriction since 23.10, and 24.04 applies it to every program without an AppArmor profile. A bubblewrap in a home folder is such a program: `check` would say "the sandbox does not start" |
| Blender | 4.5.17 | other 4.5 releases; other versions are refused by `check` |
| Bubblewrap | the one inside the Codex package (0.177.4) | a bubblewrap of the system (`/usr/bin/bwrap`), which a machine with Claude Code alone needs: no test here ran with one. Not ready in this release: a run of one model tool (`models`: `codex` or `claude`; the site's `models.mode`). Leave both keys absent; see "Known issues" in CHANGELOG.md. |
| Codex CLI | 0.177.4 with the model `gpt-6.3-astra` | newer releases of the CLI; other models |
| Claude Code | 2.1.358 with the model `claude-fable-5-2` | newer releases; other models |

`check` goes by the same rule. It says `NOT OK` for what a start is known to fail on, and for three things more,
each said as what it is: a home or a pool that a session could see from inside the sandbox (refused for
safety); a disk with less free than the one recorded run wrote (a forecast from one run of one example); and,
on a cluster, a sandbox that does not start on the machine where `check` runs, which may be a login node that
gives a normal user no user namespaces while the nodes do. For a card, a RAM or a CPU count below the recorded
machine's it prints a note with the word "not verified" and the numbers of the recorded run. It does not make
up a floor.

## What `check` measures on the machine

On the backend `local`, `check` measures the machine (`node/machine.py`) and keeps the result in the pool as
`machine.json`. The worker of the pool reads it there.

- **The cards** that `local.gpus` names (each by its index in `nvidia-smi` or by its UUID; 1, 2, 4 or 8 of
  them), the driver, the CPU threads and the RAM a process may use.
- **Speed.** A small picture is rendered on each card, with no time limit. The seconds one sample takes are
  set against the same benchmark on the reference card, an H100 80 GB with driver 535.216.03: 0.02736 s (the
  median of 7 runs, measured in this round, December 2026). `check` prints the factor. With `local.frame_seconds` left out, or `"stretched"`, a frame gets that
  many times its seconds and so reaches the samples the reference card reaches. With `"reference"` a frame
  keeps its seconds and reaches fewer samples. The factor of a consumer card: not verified, none was measured.
- **The measurement assumes a free card.** Another process on the card (a second render, a game, a desktop
  that draws) makes frames slower than the measurement said. Found on an H100 with a second render beside the
  run: `"stretched"` had measured 2.29 times the reference's seconds, the small frames were about 9 times
  slower, and all 42 frames of the scene were ended by their time limit at 756 to 1,600 of 2,048 samples. Keep
  the card free of other programs while a run renders.
- **What the delivery says of the samples** (true of the named head of the part that measures the machine and returns a task, and of `join7`).
  The 2,048 samples of a frame are a ceiling, on a cluster too: a frame is given seconds, and its time limit
  ends it (`kit/shotcheck.py`). So the measure of a film is what the reference card gives in those seconds,
  not the number asked.
  - Whenever a frame was ended by its limit, the delivery has the fact `samples_reached`: how many frames, the
    least reached of how many asked, the mode (`local.frame_seconds`), the factor, and whether the card was
    free when it was measured. It is a fact, not a lack: on a free, measured card with `"stretched"` the film
    is what the cluster's is.
  - `lacks.samples`, which the last line of the scene counts, is written only where the harness measured that
    frames got less than the reference card gives. That is: `"reference"` on a card measured slower than the
    reference; `"stretched"` when the card was not as it was measured (the benchmark was taken while another
    program used the card, or another compute program was on the card when a frame began) and the frame's one
    more try was cut again; or no measurement could be taken.
  - With `"stretched"` such a frame is rendered once more, with a longer limit, before it becomes the lack.
  - `machine.json` and `check` say when the card was not free at the measurement. Such a measurement is not
    kept: the next start measures again.
- **The first measurement builds the render kernels.** Before its first sample on a new machine Blender
  compiles the kernels of the GPU into the folder `ComputeCache` of `blender.gpu_cache`. On the H100 that took
  304 s and 328 s (two measurements of this round). On two H100, a first start of the measurement took
  82.1 s; a second kept the benchmark and took 0.2 s. After a new driver, a new Blender or an emptied
  cache the benchmark runs again.
- **The limits that follow.** `check` prints how many model sessions run at once, how many of them share one
  card, and how many render workers run, and says of each whether the site file set it (`local.sessions`,
  `local.seats_per_gpu`, `local.renders`) or it was derived. Derived: the sessions that share a card are (the
  smallest card minus 1,024 MiB) divided by 5,120 MiB, 6 at most and 1 at least. 5,120 MiB is what one Blender
  process of a session is counted as; the largest one of the recorded run held 5,082 MiB, at 960 x 540 on the
  H100. The sessions at once are the smaller of the CPU threads divided by 2 and the RAM divided by 4,096 MiB:
  these two are starting values, not measurements. The render workers are as many as the cards.

**When GPU memory is too small.** What a render that does not fit looks like was made real on these cards by
holding their memory with another process (in this round): Blender ends without a picture and says `Out of memory
in CUDA queue enqueue`. The harness never answers that with a smaller picture, fewer samples, fewer frames or
the CPU.

What a person is told then, measured on the reference tree (commit 84f8122) with an H100 made short in that way,
which is not a small card: nothing a person reads names memory. The first render of the run, the lead's preview,
ends after 3 seconds; a second lead session is made and ends the same way; the run fails after 0.4 minutes with
`two lead sessions left no usable base.py / regions.json / contracts.json: lead: the base does not build or a
camera is missing`. The end of the run, the wait marker, the alarm log, `status` and the report do not say
"memory". Blender's words are in the files of the task (`RUN/s/previs_lead/attempt-*/out/`). On a real run each
of the two lead sessions costs allowance. On a tree with the backend `local` a sentence about memory is to show
in `status` and in the alarm log: not shown yet.

## The first run on a new machine

Measured on the reference tree (commit 84f8122, the cluster path, before the backend `local`), in a box made to
look like a personal machine: one H100 80 GB with 15 CPUs, driver 535.216.03, Blender 4.5.17, stand-in
sessions (measured in this round, December 2026). The scene is the config of the tree's small test
(`examples/smoke/smoke.json`: 2 shots, 42 frames at 480 x 270), rendered here on the card. **Every number is of an H100. None
is of a consumer card.**

| | The GPU cache filled: a machine that has rendered before | The GPU cache empty: a new machine |
|---|---|---|
| The scene, from its start to its film | 474 s | more than 4,298 s. The measurement was cut there, in the stage `5b-look`; the tree had not stopped |
| One render task before the farm | 3 to 15 s | 240 to 339 s: each of the 16 tasks that ran built the render kernels itself |
| The lead's preview, the first render of a run, against its clock of 6 minutes | 9 s | 302 s and 314 s in two runs: 46 to 58 s were left |
| Tasks ended by their clock | 0 | 0 until the cut |
| Render kernels on disk | a copy of 51 MB in every session folder that renders: 39 folders, 1,993 MB | 818 MB in 16 session folders, each built by its own task. The shared folder (`blender.gpu_cache`) was still empty at the cut |

- **Which step holds the time.** Every render task before the farm. A session gets a copy of the shared folder
  when it is made and never writes back; only the farm's workers write the shared folder.
- **The nearest clock** is the lead's preview. It is the first render of a run and has the shortest clock, and
  when it fails the run pays a second lead session. No clock was passed in either run on the empty cache. A
  slower machine has less room: not verified, none was measured.
- **On the backend `local`** the measurement of `check` builds the kernels into the shared folder before a run
  starts ("What `check` measures on the machine"). Measured on a tree with this backend, on H100 cards with an
  empty cache (true of the named head of the part that measures the machine and returns a task, and of `join7`): the first render of the measuring step took 298 s and left one cache file of 51.1 MB; a
  whole scene after it added no file to the cache (the GPU denoiser of the look adds no entry). The times of
  that scene's tasks against their clocks were not given to this page: not verified. No consumer card.

## One model tool

Not ready in this release: a run of one model tool (`models`: `codex` or `claude`; the site's `models.mode`). Leave both keys absent; see "Known issues" in CHANGELOG.md.

A site with `models.mode`: `"codex"` or `"claude"` runs every seat with that one tool. No seat is removed.
That has a price in what a vote means, and the records of such a run say it (`judged_by`). This section needs
the part of the tree that puts one tool on every seat (`common/lib.py`, `pool/mkrun.py`); on a tree without it
the two keys are read and checked, and the seats are handed out as on a cluster.

- **A jury of one model is one model's opinion, asked several times.** It is not the agreement of two models.
  The rules of the harness that wait for two families to agree get the same family twice.
- **The two tools do not judge alike.** In 21 delivered runs of an earlier round, on the same 504 close looks,
  the Claude seats (`claude-fable-5-2`, effort high) rejected 119 (23.6 %) and the Codex seats (`gpt-6.3-astra`,
  effort medium) rejected 13 (2.6 %). The two ran at different efforts, by the program and not by a config.
  Nobody knows from this which of them is right.
- **So a Codex-only run starts its review seats at `review_effort`** (at `high` when the config has none), not
  at the medium effort of a cluster run. That is what the part of the seats does (`common/lib.py`,
  `review_effort`); it is provisional and is the owner's decision to keep or change. The words a Codex session
  takes as its effort were read from the CLI's own list for 0.177.4 and `gpt-6.3-astra`: `low`, `medium`,
  `high`, `xhigh`, `max`, `ultra`. `check` says `NOT OK` for a run whose word is not one of them, with the
  sentence of `common/needs.py`; with the part of the seats `pool/mkrun.py` refuses such a run before it is
  made, in the same sentence. No session was ever started here with `xhigh` or `max`; `check` says so for a
  run that asks for one.
- **A site with Claude Code alone has less on it.** `rg` is not on the PATH of a session: it comes from the
  folder of the Codex package, which is not shown then. The tests of the tree (`tests/ck.sh`) do not start on
  such a site, because the sandbox they run in shows the Codex package. Its sandbox needs another bubblewrap
  than the one inside the Codex package: the row "Bubblewrap" above.

## The login and the account

What the programs themselves showed, without a model session:

- Codex CLI 0.177.4 has a setting `forced_login_method` with the two values `chatgpt` and `api`. Not verified:
  that a session under `chatgpt` refuses a login that is an API key.
- Claude Code 2.1.358 reports `ANTHROPIC_API_KEY` as its login as soon as the variable is set
  (`claude auth status`). No setting was found that keeps the CLI itself on the login of the subscription.
  `claude auth login` logs in with the subscription unless an option asks for API billing.
- So the harness does not rely on a setting of either CLI. `check` reads the kind of a login from the login
  file and says `NOT OK` for one that is an API key (`common/needs.py`). With the part of the logins
  (`node/homes.py`, `node/hold.py`) a run is not started on such a login, and a session gets a copy without
  the refresh token. The sandbox clears the environment of every session.

Not verified, and not visible to any program here: if paid extra usage or credits are switched on for the
account at the vendor, a subscription that would refuse work goes on and is billed there: nothing in this
harness sees or stops that; look at the settings of the account.

## Limits of the backend `local`

- **One machine.** One worker holds all the GPUs the site names. There is no second machine, no queue of
  orders, no job that only renders frames. [BACKENDS.md](BACKENDS.md) says what a further backend would need.
- **One worker per site.** A variant made with `drivers/variant.py --submit` is a worker of no pool: it is
  refused while the pool's worker lives, and the clocks of a pool do not stand still for it. Use `--pool`.
- **Helper jobs.** `tools/job.sh` (and with it `tests/ck.sh`, `tools/drystart_job.sh`, `tools/recut_job.sh`,
  `tools/addmusic_job.sh`, `tools/proofrun_job.sh`), `drivers/variant.py --submit`, `examples/smoke/start.sh` and
  `examples/minimal/dry.sh` start their script as a job of this machine. Of a script's requests, the time limit
  is kept; the CPUs and the memory it asks for are read and not enforced. Run on a node so far: the probe of a
  hold with a stand-in command, and `tools/job.sh --print`. The others: not verified.
- **`node/bench.sh`** is not built for the local backend. It is a development tool; it can be started directly
  (`bash node/bench.sh BENCH MINUTES`). Untested.
- **A film is never rendered on the CPU.** The smoke test (`examples/smoke`) renders its boxes on the CPU in a
  copy of the kit that exists for tests only. No run does.
