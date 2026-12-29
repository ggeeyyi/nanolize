# Changelog

All notable changes to this project are written down in this file. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html). While the major version is 0, any release may change
settings, file formats and prompts.

## Unreleased

### v0.2.1

This candidate improves recovery of interrupted tasks and prevents workers from publishing the same frame concurrently. The suite is 642 tests. See the [release notes](docs/releases/v0.2.1.md) for changes and verification scope.

### v0.2.0

This candidate adds local scheduling, motion checks and additional review rounds. See the [release notes](docs/releases/v0.2.0.md) and [known issues](#known-issues) before enabling experimental settings.

### Added

- Set `backend: "local"` on a Linux machine with NVIDIA GPUs. The `local.*` options control storage, GPU selection, session capacity, render workers and frame timing. Local `job submit` and `tools/job.sh` implement eight Slurm options and accept thirteen resource settings without enforcing them. Unsupported options stop submission with exit code 2. See [backends](docs/BACKENDS.md), [setup](docs/PERSONAL.md) and [tested hardware](docs/HARDWARE.md).
- [Single-tool operation](docs/ONEMODEL.md) is experimental. Keep both model tools enabled and leave the run's `models` and the site's `models.mode` unset.
- [Motion checks](docs/PROOF.md) cover picture placement, geometry, lens behavior and master frames. `picture_origin` and `motion_look` support additional reviews with `motion_look_frames` and `motion_look_data_events`. At scene startup, invalid values for `proof_picture`, `proof_place`, `proof_geometry`, `proof_lens`, `proof_evidence`, `proof_truth` and `master_frames` are rejected. A null value leaves the corresponding setting unset. See also [variants](docs/VARIANT.md).
- [Intake](docs/INTAKE.md) and [review rounds](docs/REOPEN.md) add `intake`, `checks_record`, the `closure_*` checks, `reopen_rounds`, `reopen_ask`, `reopen_min`, `reopen_report`, `late_rounds`, `late_fix`, `proof_at`, `advice` and [dependency tracking](docs/DEPS.md). The scheduler rejects `late_fix` with `sound: "follow"` because it cannot regenerate late sound after a shot changes. At scene startup, `deps` must be a boolean.
- `reopen_report` records findings that remain open after the ledger closes. It records problems left to the data only when `closure` is `report` or `act`. With `advice` enabled, the scheduler preserves unreadable late notes beside their replacement, logs a warning and records a finding at the end of the scene.
- The [configuration reference](docs/CONFIG.md) lists 424 settings, up from 365 in v0.1.1. The suite is 642 tests. One test checks the documented suite size against the files the test runner selects.

### Changed

- New workflows require explicit configuration. `closure_cure` defaults to `flag` and `reopen_ask` defaults to true when `reopen_rounds` is active.
- Unless explicitly configured, `no_connectors` is enabled for the local backend and single-tool runs. Slurm runs with both tools retain the v0.1.1 default. A variant inherits the scene's connector choice when the configuration or stamp specifies it. This affects its startup message and `connectors.json`. A variant starts no sessions.
- `pool/mkrun.py` refuses to start a run in a directory containing `stamp.json` without `sched.json`. Startup also rejects malformed stamps and stamps that select local or single-tool operation without matching configuration. The scheduler exits with status 78 and other drivers with status 1.
- The local GPU benchmark identifier now tracks benchmark behavior across comment edits. Existing pools rerun the benchmark once on their next refresh. The reference GPU measurement stayed the same.
- `SCENE.md` adds a `short` row to the table of events in its operator section. The scheduler leaves that section out of the text supplied to scene sessions, so that text is the same as in v0.1.1.
- The v0.1.1 test `no_connectors` is removed. `port_pm1_connectors` covers the connector setting on its own and with the new modes.

### Known issues

Keep both tools enabled. Leave `proof_truth`, `proof_evidence` and `variant_derived` unset. The issues below, except the last, affect specific optional settings. Reviewers used stand-in sessions or inspected the code where indicated.

- **Single-tool mode.** A standalone scene can name a single tool in `models`. A film cannot select one tool in its own configuration. The site setting is the only supported location for that choice in a film.
- **Proof checks.** `proof_evidence` can turn a failure or missing verdict into a pass on the same frames. With motion blur and a rolling shutter, `proof_picture: "exposed"` can return no verdict on a motion mismatch that the default check catches.
- **Closing a finding.** `closure_standard` can count fewer rejections as a successful fix when a second panel gives no answers. An empty repeat vote can confirm a fix or reverse a refusal: a judge of the second panel who answers “cannot tell” on every item is still counted as a judge, so with `closure_refuse_repeat` one judge's pass beside such answers takes a refusal back, and the record of `closure_repeat` lists such judges. `closure_second_judges` scales by the configured ratio even when the actual panel size differs. With `closure_verify: "act"`, only the first of two answers from the same judge for one finding counts. With `closure_repeat` and `closure_standard`, a second panel's result stays on a finding when a later version of the shot is reviewed, so a fix in that later version can be reported as closed on evidence from two panels that judged the earlier version. The finding's status stays the same.
- **Labels and evidence.** `closure_label` can misread a number near “lens” as a reason to reject a label, or infer work from a line that mentions the finding number. Code review also identified two possible gaps. A general data statement can support one judge's dismissal under `closure_data_facts` and `closure_standard: "act"`, and an unrecognized settlement signature can leave no record.
- **Check records.** `checks_record` can miss a check that outlasts its caller. Interrupting the two writes can leave a dismissible open item. If two shots share a cause, checking the first can clear the second's record.
- **Early checks and advice.** `proof_at` can miss a task that ends after its final check. After a retained reopen round the early phases rerun on the new data, but the scheduler looks at the rerun only as it starts it: unless `proof_at` includes `farm`, that run may never read the rerun's report, so a rerun that fails or does not finish leaves no record and the finding the round closed gets no `seen_again`. With `advice` and no `intake`, posting an early finding can remove it from the final report even when nobody receives it. After late notes are recovered from an unreadable record, messages for active sessions can miss sessions that started before recovery.
- **Repeating stages.** After a retained reopen round with `look_pass` false, `redo.py --from 6-farm` moves the credit tasks away without rerunning them or clearing the ledger entries. `redo.py --from 7-film` keeps them. A restart between ledger closure and `reopen_report` can preserve the ledger's earlier reason for a finding. Its status and counts stay the same. `redo.py --from 5-fix` moves `RUN/findings.json` to the redo folder and does not restore it. In tests with stand-in sessions, two kinds of entries written before the fix stage were then missing from the repeated scene. With `checks_record`, the record that a candidate's lock was not made was lost: the first delivery reported one check not made, and the delivery after the redo reported nothing. With `motion_look: "act"` and `closure`, a finding from the motion look at the data stage was lost with the judge's answer on it. Both settings are off by default. Without them nothing was lost, including with `closure`, the `closure_*` settings or `reopen_rounds`. v0.1.1 has neither setting, and the same test on v0.1.1 with its default settings and with `closure` lost nothing.
- **Dependencies.** Interrupting a stage between its own record and the dependency update can leave a gap after restart, including a missing final check on the masters. A synthetic truncated log line also caused the next entry to be lost. These cases were tested in isolation. Film stages and the hero, variant, compare, dnexp, refonly and relook drivers treat any nonempty string, including `"off"`, as enabled. Enabling `deps` also adds `film/delivery.json` to scenes.
- **Motion review.** With `motion_look: "act"` at the plan stage, the plan review can still describe the first draft after a revision. Restarting mid-revision remains unverified. Code inspection found that with `closure` off and no positive `owner_rounds`, a changed shot may go unjudged. The scene can exit successfully and report `not_judged` only in the motion review record and log.
- **Runs of earlier versions.** A run made by v0.1.0 or v0.1.1 does not continue under v0.2.0: each run is pinned to the programs that made it. `gate.py RUN --resume` does not check that pin. See the [release notes](docs/releases/v0.2.0.md#known-issues).

### v0.1.1

Two optional compatibility settings are disabled by default. See the [release notes](docs/releases/v0.1.1.md) for verification details.

### Added

- Set `no_connectors` in the [run configuration](docs/CONFIG.md) or `models.no_connectors` in the [site file](docs/SITE.md) to keep account connectors out of Claude sessions. The run configuration overrides the site setting. Set it before launch. Tasks already assigned retain their connector state, and a film's setting takes precedence over `scene_cfg` and `graphic_cfg`.
- Enable `compose_save_no_device` with `compose` to save an assembled scene for inspection on a worker without a CUDA device. In a save task, device setup then returns an empty list and writes a note beside the file. The composition check reads that note only when the option is on. Other tasks still require a device.
- The suite is 484 tests. New coverage includes the two switches, the [CPU smoke example](examples/smoke/README.md) patch and its application, and the test counts in the documentation.

### Changed

- `tools/launch.sh POOL check` now explains the existing low-space behavior. With less than 1 GB free in the home directory, the check reports `NOT OK` and exits with status 1. A running node logs an alarm and continues accepting sessions.
- `film_cut`, `fit_login`, `pool_hold` and `pool_records` now tolerate temporary directory names, clock changes and GPU visibility on the test host.

### Known issues

- With `compose_save_no_device` enabled, build code that renders inside a save task uses the CPU where device setup finds no CUDA device. Setting `C2V_NO_RENDER=1` manually when starting Blender can also change how missing devices are handled. The harness sets it only for save tasks with `compose_save_no_device` enabled.
- One manual check with Claude Code 2.1.358 confirmed that `no_connectors` disabled the account's connectors. Full runs with real model sessions and the save option on a GPU node remain unverified.
- A run made by v0.1.0 does not continue under v0.1.1: each run is pinned to the programs that made it, and the scheduler and nodes of another version refuse it without writing to it. `gate.py RUN --resume` does not check that pin, so release a waiting run with the `gate.py` of the pool that made it. See the [release notes](docs/releases/v0.1.1.md#known-issues).
- With `qc_act: "act"`, stage `6b-qc` can replace farm frames after the film's motion measure (`pilot_motion`) has read them. The measure is not rerun and no record says so. This is unchanged from v0.1.0.
- If the scheduler stops between two adjacent writes in `write_notes` (`sched.py`), after it marks a shot's reviewer as read (`RUN/notes/.done_<shot>`) and before it writes that reviewer's notes, the next start skips the reviewer: its notes never reach `RUN/notes/`, and no log line or record says so. This is unchanged from v0.1.0.

### v0.1.0 research preview

See the [draft release notes](docs/releases/v0.1.0.md) for scope, known issues and verification status.

### Added

- The harness: a scheduler for one scene (`sched.py`) and for a film of several scenes (`drivers/film.py`), the node
  supply for Slurm (`pool/supply.py`), the node agent (`node/agent.py`), the bubblewrap sandbox around every session and
  every Blender task (`node/box.sh`), the frame farm (`common/fq.py`, `node/pworker.py`), blind votes with receipts, identical-pair
  handling and control pairs (`common/ask.py`), holds for accounts that refuse work (`node/hold.py`), gates that stop a run
  to wait for a person (`gate.py`), and the records and reports of a run (`records.py`, `report.py`,
  `poolreport.py`, `usage.py`).
- `tools/launch.sh`, the entry point of a pool: `init`, `check`, `scene`, `film`, `supply`, `status`, `pause`,
  `go`, `resume`, `stop`. A pool runs from a frozen copy of one commit, and every run is pinned to its digests.
- The kit that sessions see (`kit/`), the role and judge texts (`roles/`, `judge/`), and `SCENE.md`, the text
  every scene session receives.
- A site file for everything that belongs to one cluster and one account (`site/site.example.json`,
  `siteconf.py`, [docs/SITE.md](docs/SITE.md)), and `tools/job.sh`, which submits the job scripts with its values.
- Three examples: `examples/smoke` (no GPU, no model), `examples/minimal` (one node of 4 GPUs), `examples/production`.
- Documents: [README.md](README.md), [docs/QUICKSTART.md](docs/QUICKSTART.md),
  [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [evaluation](README.md#evaluation),
  [docs/LIMITATIONS.md](docs/LIMITATIONS.md), beside the reference pages
  [docs/CONFIG.md](docs/CONFIG.md) and [docs/MAP.md](docs/MAP.md) and the guides of the single abilities.
- 477 tests in `tests/core/` and `tests/more/`, run in the sandbox by Slurm jobs (`tests/ck.sh` runs the tests
  it is given, one after another; the whole suite needs several jobs side by side), and
  the dry start, which rehearses the real start path with stand-in sessions (`tools/drystart_job.sh`).
- A standalone [Apache-2.0 license](LICENSE), [copyright and asset notices](NOTICE), [third-party terms](THIRD_PARTY_LICENSES.md), `VERSION` and release tooling in `tools/release/`.
- The NVIDIA copyright line and `SPDX-License-Identifier: Apache-2.0` at the head of every source file: the
  Python and shell programs, the scripts of the two pages and the pages themselves.

### Experimental

See [experimental options](docs/LIMITATIONS.md#experimental-options) for evidence and compatibility limits.

- `hard_versions`, `lock_queue`: optional asset comparisons and shared preview rendering.
- `owner_rounds`, `compose`, `medium` with `medium_repairs`, `figure_kit`, `frame_tiles`, `outcome_notes`,
  `asset_scout`, `asset_supply`, `asset_ledger`, `texture_check`, `texel_check`, `sim_cands` with
  `motion_review`, `time_preview_min`, `photo_floor`, `sound_library`, `profile` and `accept_off`.
- Operator commands `redo.py --from 5-fix`, `drivers/take.py --locks --only`, `drivers/second.py`.
- The film lanes of [docs/LANES.md](docs/LANES.md) (graphics on the picture, design sequences, archive
  material, people) and the other views of [docs/VARIANT.md](docs/VARIANT.md).

### Changes in this preview

- The repository layout was reorganised. The programs moved from the root into
  folders by what they do (`pool/`, `node/`, `drivers/`, `common/`, `stages/`, `lanework/`, `filmwork/`,
  `checks/`). The root retains the documents, license, `sched.py`, `siteconf.py`,
  `c2vtree.py` and the commands an operator types. Every program keeps its flat import name through
  `c2vtree.py`. The commands of the Quick Start, paths inside the sandbox, file names in a run, config keys and
  prompts are unchanged; a program that moved is started by its new path. [docs/MAP.md](docs/MAP.md) has the
  place of every program.
- Machine-specific constants moved from the code into the site file. The home folder inside the sandbox is the
  constant `/home/c2v`.
- A medium whose coarse motion is refused is repaired in a small author session before the plan is discarded
  (`medium_repairs`, default 2; 0 restores the earlier behaviour). Only reached with `medium` on.
- With `compose` and `owner_rounds` both on, the lock made in an owner round gets its assembled-geometry
  measurement before it is judged. Only reached with both on.

### Known issues

See [known problems](docs/LIMITATIONS.md#known-problems) for review gaps, scheduling constraints and verification limits.
