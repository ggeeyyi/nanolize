# Quick start

Begin with a short film rendered on a CPU node. Then try a real scene on four GPUs. [Review the cost estimates](#6-what-it-costs) before you launch real sessions.

This guide covers Slurm. For one machine, see [local scheduling](BACKENDS.md) and [hardware requirements](HARDWARE.md). The [single-tool walkthrough](PERSONAL.md) is experimental. Keep both tools enabled and leave `models` in the run configuration and `models.mode` in the site file unset. See the [known issues](../CHANGELOG.md#known-issues).

Run the setup commands on the login node. Set `ROOT` to an absolute path on storage that the login and compute nodes share. The examples use Bash.

## 1. What you need

| Requirement | Notes |
|---|---|
| A Slurm cluster | `sbatch`, `squeue`, `scancel`; GPU nodes (developed on H100, in shapes of 1, 2, 4 and 8 GPUs) and small CPU nodes; a file system shared by all of them |
| Linux with bubblewrap (`bwrap`) | every session, every Blender task and every farm worker runs in a sandbox; the one that ships inside the Codex CLI package will do |
| Blender 4.5 LTS | The [tested build](#tested-blender-environment) was 4.5.17 LTS. Compute nodes use the Python 3.11 interpreter and NumPy bundled with Blender. |
| `ffmpeg` | a static build, for sound and for the masters |
| Git with `subtree` and Python 3 (3.8 or newer) | on the login node for `tools/launch.sh` and the supply; on the nodes the shell programs use it to read the site file. Nothing is installed with `pip` |
| Codex CLI, logged in | Author, judge and reviewer sessions. The site file sets the default model. Use the run options `--effort` and `--med-effort` to set reasoning effort. |
| Claude Code, logged in | judges and reviewers of the second family, optional authors |
| The asset library (its content is optional) | CC0 material, about 25 GB, used only by runs whose config says `assets`; `tools/library_fetch.py` fills it from Poly Haven and ambientCG. Its folder `ROOT/assets` must exist all the same; it may be empty (section 2) |
| 1 GB free in the home folder | Below 1 GB, `tools/launch.sh POOL check` reports `NOT OK` and exits with status 1. A running node logs an alarm and continues accepting sessions. |

For the smoke test, the model logins and GPUs can wait. You still need a valid site configuration and
the directory named by `tools.codex_package`, which the sandbox mounts. The CPU job requests 24 cores and
48 GB of memory for up to 70 minutes. Check your cluster’s CPU accounting policy.

Each session gets a home folder of its own with a copy of the login whose refresh token is blanked, so no
session can rotate your login. The default real-session example uses quota on both accounts. Check
[model access requirements](LIMITATIONS.md#scope) for other configurations. Set spending limits on
each account and review how the pool handles [account holds](ARCHITECTURE.md#holds).

### Tested Blender environment

We tested the GPU rendering path with **Blender 4.5.17 LTS** on a Linux x86-64 Slurm cluster. Blender ran in background mode with Cycles using CUDA on NVIDIA H100 80 GB HBM3 GPUs. The tested build (`2f5ec98689b8`) bundles Python 3.11.15 and NumPy 1.26.4.

The [CPU smoke test](../examples/smoke/README.md) applies a [temporary patch](../examples/smoke/cpu-render.patch) to a separate checkout. The standard [render setup](../kit/cuda_setup.py) requires a CUDA device. Other Blender versions and GPU backends remain untested.

## 2. Get the tree and describe your site

The launcher freezes the entire Git checkout for each pool. Give it a standalone copy of the harness.
If you already have that copy at `ROOT/exp/c2v`, enter it and continue with the site configuration below.

For a first install, start at the root of a full nanolize checkout containing `nano-code2video/harness/`.
Set `ROOT` to a new absolute path on the shared filesystem. These commands use Git’s `subtree` extension
to create a local branch and clone it into a separate directory. Choose an unused branch name and
destination. For a repeat install, use the same new branch name on both Git command lines.

```bash
# Replace this example path with your shared directory.
ROOT=/path/to/shared/workspace
mkdir -p "$ROOT/exp" "$ROOT/assets"
git subtree split --prefix=nano-code2video/harness -b c2v-standalone
git clone --no-local --single-branch --branch c2v-standalone . "$ROOT/exp/c2v"
cd "$ROOT/exp/c2v"
```

The checkout lives at `ROOT/exp/NAME`: pools, test results and the frozen copies of the install are made beside
it under `ROOT/exp/`, and the sandbox looks for the asset library at `ROOT/assets`.

**Make the folder `ROOT/assets` even if you will never use the library.** `tools/launch.sh POOL check` looks
for it. On a new root without it the check prints `NOT OK` for the line "library of external material as the
sandbox will see it", exits 1, and `examples/minimal/start.sh` stops there. An empty folder satisfies the library check. Other checks run independently.

Everything that belongs to one cluster and one account is in one JSON file, the **site file**: the Slurm
account and partitions, what one node of each kind asks of Slurm and for how long, where Blender, `ffmpeg`,
bubblewrap and the two model CLIs are, the two logins, and the default models. No program has a built-in value
for any of it.

```bash
cp site/site.example.json site.json              # untracked; listed in .gitignore
"${EDITOR:-vi}" site.json                     # replace every placeholder using docs/SITE.md
python3 siteconf.py                              # checks the file and says which one is in force
```

The site file is found through the environment variable `C2V_SITE` (a path) or, without it, as `site.json` at
the root of the checkout. [docs/SITE.md](SITE.md) is its guide; `site/site.example.json` is the template, and
it is refused as long as a placeholder is left in it. `python3 siteconf.py` checks the shape of the file only;
whether the paths exist is checked later by `tools/launch.sh POOL check`.

For the example launchers, use `-p PARTITION` in `slurm.kinds.gpu4.request`. The shared setup script
reads that short option even for the CPU smoke test. A configuration using only `--partition=…` can pass
format validation and fail at launch.

**Protect shared data.** Check `box.hide` before running agents. The sandbox can read shared paths your
account can access unless you hide them. Keep the site file, credentials, session homes and raw logs private.

The site file groups the settings by purpose.

| Keys | What |
|---|---|
| `slurm.account`, `slurm.cpu_partitions`, `slurm.job_logs` | what every job is charged to, where jobs without a GPU go, where test jobs write their logs |
| `slurm.kinds` | for each kind of node the supply can order: `request`, the `sbatch` options of one such node, and `minutes`, the longest time it may ask for |
| `blender.dir`, `blender.gpu_cache` | Blender 4.5 LTS, and a writable folder for the render workers' GPU cache |
| `tools.ffmpeg`, `tools.bwrap`, `tools.codex_package`, `tools.claude` | the programs the sandbox brings to a session |
| `logins.codex`, `logins.claude`, `home` | the two login files (sessions get copies without the refresh token), and the real home folder as an absolute path: the sandbox hides it from every session, and its free space is watched |
| `box.hide` | the folders that sessions must not see besides `/home` and the real home, which the sandbox hides by itself: list the shared file systems here. With an empty list a session can read on them whatever your account can read |
| `box.aliases` | optional; earlier names of the session's home, only for continuing scenes that an earlier install delivered. A new site needs none |
| `models.codex`, `models.claude` | Default models for sessions that omit an explicit model. Set them to models available to your account. |

Inside the sandbox a session's home is always `/home/c2v`; that name is a constant of the tree, not a setting.

What is in the library is optional: no run reads it unless its config says `"assets": true`, and that is off
by default. To fill the folder, in a batch job and not on the login node:

```bash
python3 tools/library_fetch.py $ROOT/assets --list LIST_FILE     # one item a line: ph:<id> (Poly Haven) or acg:<Id> (ambientCG)
```

The tree ships the fetcher, not a list of items: which items a library holds is your choice.

### Why a clean Git checkout

A pool never runs your working tree. `launch.sh POOL init` copies the commit you are on (`git archive HEAD`)
to a folder beside the checkout, `ROOT/exp/NAME.POOLNAME`, and writes `POOL/install.json` with the commit and a
digest of every program. Each run is pinned to those digests; a node whose code differs refuses the run. So:

- commit before `init` (it refuses uncommitted changes), and
- keep working on the checkout while a pool runs: the pool has its own copy.

`site.json` is untracked and ignored, so it does not make the checkout dirty. `init` copies the site file into
the pool's install and records its digest: a pool keeps the site settings it was made with. To change the code
or the site file under a pool, commit and make a new pool.

## 3. Run the CPU checks

Each command below submits a separate CPU job. They use cluster time and no GPUs or model credits.
For a first installation, start with the [smoke example](../examples/smoke/README.md).
The other two commands exercise the repository layout and scheduler startup.

**The smoke example** goes one step further than the dry start: one scene from its lead to its film on one CPU
node, with stand-in sessions that write a small fixed scene of boxes, Cycles on the CPU, the real scheduler,
sandbox, votes, farm workers and encode.

```bash
examples/smoke/start.sh                          # from a clean checkout; submits one job, prints the log to watch
```

Allow about 11 minutes once the job has a node. Look for `SMOKE PASS` or `SMOKE FAIL` in the log.
The result folder under `ROOT/exp/smoke` contains two versions of a 42-frame clip, `film_1080.mp4` and
`film_4k.mp4`. This checks the pipeline with a fixed scene. It cannot assess model output.
[examples/README.md](../examples/README.md) describes all three examples, and
[examples/smoke/README.md](../examples/smoke/README.md) says what in the smoke test is real and what is not.

**Optional checks**

```bash
cd "$ROOT/exp/c2v"
tools/job.sh tests/ck.sh "$PWD" ck "tree_imports tree_names tree_pin"      # a chosen set of tests, in the sandbox
tools/job.sh tools/drystart_job.sh "$PWD" 40                               # the real start path, with stand-in sessions
```

`tools/job.sh` is `sbatch` with the account and the CPU partitions of the site file; `--print` shows the line
without submitting. The logs go to the folder `slurm.job_logs` of the site file.

**Tests.** `tests/ck.sh TREE [NAME] ["TEST TEST ..."]` runs tests in the sandbox, one after another. The third
argument picks them by file name without `.py`; a name that is no test is a failure. The log has one line per
test and ends with the verdict, `RESULT PASS: ran N, passed N, failed 0, timed out 0`; the exit code is 0 only
for `RESULT PASS`. The results are kept in `ROOT/exp/v4ck/NAME-JOBID/`.

Without a list the job takes every test of `tests/core/` and `tests/more/`, and **one job cannot finish them**.
For v0.2.1, the suite is 642 tests. Split the test names across several jobs. The harness does not automate this step.
Each job requests 60 minutes and stops its loop after 3,300 seconds. A single test can take up to 900 seconds.
If a job reaches its limit before a verdict, the last line starts with `RESULT FAIL: the run ended with rc 124`
and lists how many tests finished.

**Dry start.** `tools/drystart_job.sh TREE [MINUTES] [CONFIG]` runs the real start path with stand-in sessions
on one CPU node; its log ends with `DRY START PASS` or with what failed.

## 4. The minimal example: a complete film on one node of 4 GPUs

The brief asks for one four-second shot of a marble rolling across a desk (96 frames, 960 × 540).
A single four-GPU node runs the model sessions and renders the frames.

To test the configuration with stand-in sessions, run `examples/minimal/dry.sh`. This optional job
uses **one GPU** and no model credits. Allow about seven minutes including cleanup.

To prepare a real run without requesting a node, choose a new pool name.

```bash
examples/minimal/start.sh first
```

The script creates `$ROOT/exp/c2vruns/first`, checks the installation and prepares the `marble` run.
Review the estimate before executing the printed `supply` command. That command requests up to four
GPUs and starts sessions on both model accounts. To prepare and launch in a single step, use
`examples/minimal/start.sh NAME --go` with a **new** pool name. Reusing `first` will fail.

To prepare a different pool manually, use the following sequence. Substitute your own config for a different scene. The final command starts billable work.

```bash
I="$ROOT/exp/c2v"
P="$ROOT/exp/c2vruns/mine"
"$I/tools/launch.sh" "$P" init
"$I/tools/launch.sh" "$P" check
"$I/tools/launch.sh" "$P" scene marble "$P/install/examples/minimal/minimal.json" --hi 30 --med 80
read -r -a opts < "$P/install/examples/minimal/supply.opts"
"$I/tools/launch.sh" "$P" supply "${opts[@]}"
```

`check` must say `ok` on every line; it wants the Codex login to be valid for 8 more hours and the Claude login
for one more hour. If its one `NOT OK` is the line about the library, the folder `ROOT/assets` is missing:
`mkdir -p "$ROOT/assets"` (section 2), then `check` again. `scene` validates the config (a key that no program
reads is refused), pins the run and registers it; it starts nothing. `--hi` and `--med` are the numbers of session homes the run may ever use.
`supply` starts one background process that orders nodes. [examples/minimal/README.md](../examples/minimal/README.md)
explains the config key by key and the supply line option by option. A config holds only what differs from the
defaults; the brief is a plain text file named by `"scene"`:

```json
{"scene": "/path/to/brief.md", "res": [960, 540], "max_shots": 1, "min_shots": 1, "frames_total": 240}
```

This example configures a single shot. For a full example with session limits
and review settings, start from [the minimal configuration](../examples/minimal/minimal.json).

`scenes/` and `films/` hold example briefs; `@INSTALL@/scenes/corner.md` names a brief that ships with
the install. A film of several scenes uses `film` in place of `scene` ([docs/FILM.md](FILM.md)). All keys:
[docs/CONFIG.md](CONFIG.md).

## 5. Production settings

This example can reserve **up to 80 GPUs**. Review `examples/production/supply.opts` before launch.
The four `supply` options below limit concurrent work.

| Supply option | Limits |
|---|---|
| `--max-sess` | Slurm jobs for sessions, alive or on order |
| `--max-farm` | Slurm jobs for frames, alive or on order |
| `--farm-gpus` | GPUs for frames, over all such jobs |
| `--max-gpus` | GPUs of the pool in all (0: no such limit) |

```bash
I="$ROOT/exp/c2v"
P="$ROOT/exp/c2vruns/production"
"$I/tools/launch.sh" "$P" init
"$I/tools/launch.sh" "$P" check
"$I/tools/launch.sh" "$P" scene corner "$P/install/examples/production/production.json"
read -r -a opts < "$P/install/examples/production/supply.opts"
"$I/tools/launch.sh" "$P" supply "${opts[@]}"        # at most 80 GPUs
```

`examples/production/production.json` names a brief and nothing else: it is the tree's defaults, a team scene
of three shots at 3840 x 2160. What changes with the cluster is the supply line, not the config:
`supply.16.opts`, `supply.40.opts` and `supply.200.opts` beside it are the same supply for a cluster that
offers 16, 40 or 200 GPUs. [examples/production/README.md](../examples/production/README.md) says what each
supply option costs and when additional nodes help. Section 6 gives planning estimates for this configuration.

Start with the defaults. For multi-scene work, the [film profile](PROFILES.md) enables checks and lists
any that require explicit acceptance. Two optional settings are `"hard_versions": 3` to compare versions
of challenging packages and `"lock_queue": true` to let idle workers assist with lock renders. Both are
off by default. Review the [experimental options](../examples/production/EXPERIMENTAL.md) before enabling them.

## 6. What it costs

Use these figures to plan capacity. Queue times vary by cluster. GPU hours for rendering count only
time spent on frames. Allocated GPU hours also include model sessions and idle time on reserved nodes.
Model costs exclude GPU charges.

| Step | Time after scheduling | Compute | Model use |
|---|---|---|---|
| Selected tests | 3,300 s limit per loop | One CPU node per job | None |
| Dry start | Up to the requested limit | One CPU node | None |
| [Smoke example](../examples/smoke/README.md) | About 11 min plus cleanup | One 24-core CPU node | None |
| [Minimal example with stand-ins](../examples/minimal/README.md) | About 7 min including cleanup | One GPU | None |
| [Minimal example with real sessions](../examples/minimal/README.md#what-it-is-expected-to-use) | 80–105 min | Four GPUs, 5–8 allocated GPU hours | 120–160 million author input tokens plus Claude usage |
| [Production example](../examples/production/README.md), 360 frames at 4K | 2.2–2.8 h | About 11 render GPU hours, plus session and idle time | 0.75 billion author input tokens and about $13 in Claude usage |
| [Short trial B](TRIAL.md), 120 frames at 4K with research | 2.4–3.0 h | 20–63 allocated GPU hours | 0.75 billion Codex input tokens and about $46 in Claude usage |

The figures for real model sessions are estimates. Check your model rates, cache hit rate and GPU prices
before starting a pool. See [known limitations](LIMITATIONS.md) for factors that affect quality and cost.

`python3 trials/estimate.py CONFIG.json` scales a measured baseline to a config before you start.

### How to cap cost

- **Nodes.** The four supply options above are hard, whatever the runs ask for. Start small:
  `--max-sess 1 --farm-gpus 4 --max-farm 1 --max-gpus 8`.
- **The scene.** `res`, `frames_total`, `max_shots`, `shot_cands` (candidates per shot), `max_packages`, `dp`
  (camera proposals), `research` and `budget` (render seconds per frame the lock aims at) set how much work a
  scene is. `mode: "solo"` lets one session make the scene alone.
- **Sessions.** Options after the config go to `pool/mkrun.py`: `--hi N --med N` set how many session homes the run
  may ever use, which bounds its sessions. A run that has none left waits for a person; it takes no more.
  Experimental Codex-only runs can allocate twice that many homes because Codex also fills Claude's roles.
  `pool/mkrun.py` prints both counts. Keep both tools enabled for this release.
- **Clocks.** There is no budget in tokens or dollars inside the harness. A session uses its clock to the end as
  a rule, so the number of sessions times their minutes (`shot_min`, `build_min`, ..., `time_scale`) is what to
  watch. The table "What bounds the cost" in [examples/README.md](../examples/README.md) lists every bound.
- **The account.** Set a spend cap on the model accounts themselves. When an account refuses work, the pool
  holds that kind of session, tells you, and goes on when the account answers again.
- **By hand.** `pause` stops new sessions of one kind; `stop` cancels the pool's jobs. Neither deletes anything.

## 7. Watch a run, hold it, stop it

Use the path of the pool you created. This example watches `first` after you start its supply.

```bash
I="$ROOT/exp/c2v"
P="$ROOT/exp/c2vruns/first"
"$I/tools/launch.sh" "$P" status
python3 "$P/install/records.py" "$P/marble" summary
tail -f "$P/supply.out" "$P/marble/sched.log"
```

Press Ctrl+C to stop following the logs. Check `$P/alarm.log` if the pool is waiting for you.

Choose an action only when needed. Pausing new sessions leaves existing work running. The stop command cancels jobs for the whole pool.

| Action | Command |
|---|---|
| Hold new Codex sessions | `"$I/tools/launch.sh" "$P" pause codex "reason"` |
| Lift that hold | `"$I/tools/launch.sh" "$P" go codex` |
| Resume a blocked run after resolving the issue | `"$I/tools/launch.sh" "$P" resume "$P/marble"` |
| Cancel the pool’s jobs | `"$I/tools/launch.sh" "$P" stop` |

A run that stops to wait has `RUN/blocked.json` with the reason and the ways to go on, and one line in
`POOL/alarm.log`; it has not failed. Tools that act on a run come from the pool's own install, because the run
is pinned to it: `$P/install/restart.sh RUN` starts the scheduler again, `python3 $P/install/redo.py RUN --from
4-shots` takes a scene back to a stage, `python3 $P/install/gate.py RUN` shows what a waiting run waits for.

To go on after `stop`: move `$P/stop.flag` aside and start the supply again; the runs continue where they
were. Nothing is deleted by any of these commands.

## 8. Where the film lands

| File | What |
|---|---|
| `POOL/RUN/film/film_4k.mp4`, `film_1080.mp4` | the masters; `film_4k.mp4` has the size of `res` |
| `POOL/RUN/film/delivery.json` | When present, lists delivery details such as open findings or a missing check |
| `POOL/RUN/sched.log`, `events.jsonl` | the run in words; every event as one line |
| `POOL/RUN/report.json` | `python3 $P/install/report.py RUN`: tasks and minutes per stage |
| `POOL/pool_report.json` | `python3 $P/install/poolreport.py POOL`: nodes, GPU hours and model use of the pool |

If `delivery.json` exists, check what the run left unresolved. When motion verification is enabled, also
inspect `proof/PROOF.md` for `not checked` or `NO VERDICT`. See [known problems](LIMITATIONS.md#known-problems).
Model use per session comes from `python3 $P/install/usage.py RUN --out FILE.json`; it opens the sessions' own
logs, so run it in a job on a compute node.

## Next

- How the parts fit: [docs/ARCHITECTURE.md](ARCHITECTURE.md)
- Every setting: [docs/CONFIG.md](CONFIG.md)
- [Evaluation](../README.md#evaluation) and [known limitations](LIMITATIONS.md)
