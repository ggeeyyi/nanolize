# Minimal: one complete film with real sessions, on one node of 4 GPUs

A film of one 4-second shot at 960 x 540, made the way a production scene is made: a lead plans it, builders make
the packages, lighting is voted on, a shot author films it, a fix session repairs what the review found, the farm
renders every frame, the quality check reads them, the film is encoded with its sound. Every stage of a team
scene is there; what is asked of each is the least the settings offer.

From the standalone checkout, create the asset directory with `mkdir -p "$ROOT/assets"` if it is missing.
The pool check requires the directory even though this example uses no external assets.

- **Test the config.** `examples/minimal/dry.sh` runs stand-in sessions on one GPU, with no model calls.
- **Prepare a real run.** `examples/minimal/start.sh marble` creates a new pool and prints an estimate. Run the printed `supply` command when you are ready to spend GPU time and model credits.
- **Launch immediately.** As an alternative, `examples/minimal/start.sh another-name --go` prepares and launches a new pool. Each name can be used only once.

| File | What |
|---|---|
| `brief.md` | the brief: a glass marble rolls across a wooden desk and stops against a book. One take, no person |
| `minimal.json` | the config: what differs from the tree's defaults, and nothing else |
| `supply.opts` | the options of the supply: one session job of 4 GPUs, no farm job, no CPU job, 4 GPUs in all |
| `start.sh` | init, check, scene, the estimate; with `--go` the supply |
| `dry.sh` | a dry start of `minimal.json` with stand-in sessions on one GPU (the job of `examples/smoke`) |

Allow about seven minutes on one 80 GB GPU for `dry.sh`, including cleanup. The stand-ins produce an
18-frame shot at 960 × 540. The job runs the scene stages, including `6b-qc`, and reads back both masters.
Budget about 1.2 GB and 4,000 files in `OUT/minimal-dry-JOBID/`. You can remove that folder after reviewing
the verdict. This dry start checks the configuration and pipeline without evaluating real model output.

## The config, key by key

| Key | Here | Default | Why |
|---|---|---|---|
| `scene` | `@INSTALL@/examples/minimal/brief.md` | `scenes/corner.md` | the brief; `@INSTALL@` is the pool's frozen copy |
| `res` | `[960, 540]` | `[3840, 2160]` | a sixteenth of the pixels: previews, locks and frames are that much cheaper |
| `max_shots`, `min_shots` | `1`, `1` | `3`, `3` | one shot |
| `frames_max`, `frames_total` | `96` | `192`, none | 4 seconds at most; under `take_from` (240), so the shot is no long take and has no reel |
| `frames_min` | `12` | `48` | the brief asks for the 96 frames; the floor is low only so that `dry.sh` can use this same file: the stand-in lead always plans a first shot of 18 frames, and a floor above 18 would stretch its plan but not its set, which stops the dry start in stage `1-lead` |
| `max_packages` | `3` | `14` | the lead splits the set into 2 or 3 packages: 2 or 3 builders and as many round-2 sessions |
| `shot_cands` | `1` | `2` | one author for the shot, no vote between candidates |
| `budget` | 20 s a frame for every size | 80 / 90 / 150 | what a lock aims at for a frame of this size |
| `view_s` | `20` | `40` | seconds of render time per preview picture |
| `lead_min`, `build_min`, `light_min`, `r2_min`, `shot_min`, `fix_min` | `12`, `18`, `18`, `10`, `25`, `12` | `17`, `28`, `34`, `16`, `22`, `10` | authoring time limits in minutes for this single shot |
| `set_min`, `lock_min` | `15`, `20` | `12`, `16` | time limits for set builds and preview renders |
| `frame_first`, `selfcheck` | `true` | `false` | reviewers prioritize the frame, and authors inspect the images before submission |
| `claude_effort`, `review_effort` | `"high"` | the CLI's default | effort for Claude and review sessions |
| `claude_topup` | `0` | `2` | no further pass for a Claude session that stops early |
| `pilots`, `plan_review` | `"off"` | `"report"` | the four pilots and the cold reading of the plan only report; off saves their judge calls and the wait for the close looks |
| `qc_act` | `"report"` | `"off"` | the scene waits (bounded) for the quality check of the farm's frames and writes down what it finds: stage `6b-qc` |

Left at their defaults, among others: `dp` 0, `surface` 0, `motion` 0, `look_pass` off, `research` off (no stage
`0-ref`), `owner_rounds` 0 (no stage `4-owner`), `hard_versions` 0, `sound` `"ambience"` (one sound session beside
the builders writes one track from the synopsis; it does not follow the picture, so the brief asks only
for the quiet of the room), `fable` on (Claude seats beside the Codex ones, and the second version of the hero package by
Claude), `assets` off (no library needed), the judges per comparison (2 Codex, 1 Claude).

Allow time for submission. Shorter session limits are untested, and late work can be discarded.

## The supply, capped at the GPUs given

    --sess-kind gpu4L:1 --alt-kind gpu4i --max-sess 1 --max-farm 0 --farm-gpus 0 --max-gpus 4 --no-cpu

- One session job of the kind `gpu4L` (4 GPUs; its partitions and its minutes are the site file's), a second
  kind of the same size in case the first does not start. `--max-sess 1`: never two at a time.
- `--max-farm 0 --farm-gpus 0`: no job for frames. The session node renders the 96 frames itself once its
  sessions have ended (a node gives the GPUs its sessions do not use to farm workers).
- `--no-cpu`: no CPU job. The session node also takes the judges, the reviewers and the scheduler.
- `--max-gpus 4`: the pool never holds more than 4 GPUs, whatever the runs ask for.

So the pool is one Slurm job, and its worst case is 4 GPUs for the minutes of that kind (in the template: 240,
16 GPU hours); the node leaves by itself when the scene has ended. If the job ends before the film (a queue that
gives a shorter node), the supply orders the next one and the scene goes on where it was.

**Fewer than 4 GPUs.** The session kinds of the tree are 4 and 8 GPUs; there is none of 1 or 2. `dry.sh` shows
that this config runs to its film on a single GPU with stand-in sessions (the stand-in's own scene: one shot of
18 frames), but a real run on 1 or 2 GPUs needs a session kind of that size, which this release does not have:
the number of GPUs of a kind is part of the programs (`pool/supply.py`), and the request of a kind in the site file
must ask for that number. With 4 GPUs, at most 16 to 24 sessions run at once, which is more
than this scene ever asks for.

## What it is expected to use

These estimates use timings and model usage from earlier ten-second shots at 960 × 540.
Actual charges depend on your accounts, cache hit rates and allocation time.

| Resource | Planning estimate |
|---|---|
| Wall time | 80–105 minutes |
| Author model | 120–160 million input tokens (about 98% cached) and 0.3–0.4 million output tokens |
| Model costs | About $75–105 for the author model at the rates in `trials/estimate.py`, plus $3–5 for Claude sessions |
| GPU hours | 5–8 allocated on one four-GPU node, including 0.3–0.8 for the final frames |
| Codex session homes | Up to 30 author and 80 judge sessions (`--hi 30 --med 80` in `start.sh`) |

For a conservative estimate, run `python3 trials/estimate.py examples/minimal/minimal.json`. It scales from a 4K workload without adjusting for the smaller frame size and shorter sessions. The harness does not enforce a monetary cap.

## While it runs, and after

    tools/launch.sh POOL status                 # nodes, orders, runs, holds, the last alarms
    tail -f POOL/marble/sched.log               # the scene, stage by stage
    tools/launch.sh POOL stop                   # stop: the job is cancelled, nothing is deleted

`POOL` is printed by `start.sh` (`<checkout>runs/NAME`). The film lands in `POOL/marble/film/` as `film_4k.mp4`
(here 960 x 540) and `film_1080.mp4`; `film/delivery.json` is written when the scene went out without something
it was asked to carry and says what; `sched.log` ends with `scene finished in N min`. A run that stops to wait
for a person writes `POOL/marble/blocked.json` and a line in `POOL/alarm.log`; `tools/launch.sh POOL resume
POOL/marble` lets it go on once what it names is put right.

Success: `POOL/marble/stop.flag` exists, `sched.log` ends with `scene finished`, both masters are in `film/`.
Failure: `POOL/marble/failed.flag` holds the reason. Waiting: `blocked.json`.
