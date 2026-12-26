# Smoke: the whole pipeline without a GPU and without a model

One scene goes from its lead to its film on one CPU node. Every session is a stand-in (`kit/fake.py`), so no
model is called, no login is read and no token is spent; everything around the sessions is the real thing.

    examples/smoke/start.sh            # from a clean git checkout; prints the job id and the log to watch

It submits one job (`examples/smoke/job.sh`, 24 cores, 48 GB, 70 minutes at most) to the CPU partitions of the
site file. Nothing else is ordered: the supply of the pool talks to its stand-in cluster.

| File | What |
|---|---|
| `start.sh` | the launcher: reads the site values, submits `job.sh` |
| `job.sh` | the job: a pool, one scene, one node, the checks; also used by `examples/minimal/dry.sh` on a GPU |
| `smoke.json` | the scene's config: two shots of 18 and 24 frames at 480 x 270, short clocks, a look pass, Claude seats on |
| `cpu-render.patch` | six lines of `kit/cuda_setup.py`: Cycles on the CPU where no CUDA device is found |

## What is real and what is not

Real: `tools/launch.sh init` (the frozen copy of the commit and its digest), `launch.sh scene` (the check of the
config keys, the release pin), the supply and its decisions, a node started the way Slurm starts one (a copy of
`node/head.sh`), the node agent, the scheduler it hosts, the queue, the sandbox around every session and every Blender
task, the kit's build, preview and lock programs, the blind votes, the look pass, the farm workers, the quality
check (started, never waited for), `ffmpeg`, the two masters and their read-back.

Not real:

- The sessions. The stand-in writes one small fixed scene (three piles of boxes) whatever the brief says, and
  its judges answer without looking. The smoke says nothing about what a model would make.
- The GPU. A production tree renders on CUDA only and stops where there is none. On a node without a GPU the job
  therefore works on a throwaway clone of your checkout with `cpu-render.patch` committed on top, and the node
  agent pretends four GPUs (`SMOKE_GPUS`). Your checkout is not changed, and the patch is never part of a pool
  that renders a film: `tools/drystart_job.sh` and `tests/ck.sh` make the same change to a copy of the kit.
- The cluster. The supply's orders go to its stand-in (`SUPPLY_DRY=1`); the one node is started by the job.
- A stand-in Claude judge leaves no receipt of the pictures it was sent: each is asked a second time and then
  left out, so the votes of the smoke are decided by the first family alone.

## What to expect

The job writes `OUT/smoke-JOBID.out`. For a checkout at `ROOT/exp/c2v`, `OUT` defaults to `ROOT/exp/smoke`.
Watch for the scene stages, the farm opening, and the final checks. The farm should render all 42 frames
across two shots. The job reads back both files and checks their frame count, dimensions and audio.
The smoke configuration renders at 480 × 270, so `film_4k.mp4` contains that resolution despite its name.
The second output, `film_1080.mp4`, is upscaled to 1920 × 1080.

**Success** is the last line `SMOKE PASS: ...` and exit code 0 of the job. **Failure** is `SMOKE FAIL: ...`, with
the failed checks marked `FAIL` above it and the last lines of the scheduler, the node, the farm workers and the
alarm file printed after them. A log that ends without either line means the job was cut (its time limit, a node
that went): that is a failure too.

What is left behind, in `OUT/smoke-JOBID/`:

| Path | What |
|---|---|
| `pool/smoke/film/film_1080.mp4`, `film_4k.mp4` | the film: 42 frames, 1.75 s, with its sound |
| `pool/smoke/film/delivery.json` | only when the scene went out without something it was asked to carry: what it lacks |
| `pool/smoke/sched.log` | the scene, stage by stage |
| `pool/smoke/stage/*.json` | the record of every stage |
| `pool/smoke/farm/out/` | the rendered frames |
| `pool/log/node-smoke-1.log`, `pool/supply.out`, `pool/alarm.log` | the node, the supply, the alarms |
| `report.json` | the checks of the job in one file |
| `pool/smoke/s/` | the folder of every session and every code task: its prompt, what it wrote, its log |
| `install/` | the frozen copy the pool ran from (the patched clone it was made from is removed at the end) |

Budget roughly 2 GB and 11,000 files per job, including Blender caches. The `result folder` line reports
actual usage. Choose an `OUT` location with enough space and file quota. The job retains `OUT/smoke-JOBID/`
until you remove it.

## How long

Allow about 11 minutes on a 24-core CPU node, plus queue time and pool cleanup. The scene timeout
defaults to 45 minutes (`MINUTES`) and the job limit is 70 minutes. The log reports time per stage.

## Other uses of the job

    sbatch -A ACCOUNT -p PARTITIONS -o OUT/NAME-%j.out examples/smoke/job.sh TREE OUT [CONFIG] [MINUTES] [NAME]

- another config: any scene config works whose keys the stand-in sessions can serve, for example the
  `trials/dry*.json` of the tree without their `"kit": "@KIT@"` line;
- on a GPU node (`--gres=gpu:1`): the tree is used as it is, without the patch, and the farm renders on the GPU.
  `examples/minimal/dry.sh` does this with the config of the minimal example.
- on a GPU node with the GPU hidden from the job (`CUDA_VISIBLE_DEVICES=-1`): the job takes the CPU path, but
  the node agent gives every farm worker a GPU number of its own, so the first worker still finds the card. The
  line `note the farm workers rendered on` says what each worker used.
