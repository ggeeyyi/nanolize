# Production: the tree's defaults, and what to raise when more nodes are offered

The recommended configuration is the one the programs have built in. A production config therefore holds the
brief and whatever the film itself asks for, and nothing that tunes the pipeline:

    mkdir -p ROOT/assets          # once, for a checkout at ROOT/exp/c2v: the folder of the asset library; it may be empty
    tools/launch.sh POOL init
    tools/launch.sh POOL check
    tools/launch.sh POOL scene corner POOL/install/examples/production/production.json
    tools/launch.sh POOL supply $(cat POOL/install/examples/production/supply.opts)

The library is optional (`assets` is off by default), the folder is not: without `ROOT/assets`, `check` says
`NOT OK library of external material ...` and exits 1. Both model CLIs must be logged in (see
[examples/README.md](../README.md)).

| File | What |
|---|---|
| `production.json` | `{"scene": ...}`: the brief `scenes/corner.md` and every key at its default |
| `supply.opts` | the supply's default limits, written as the one number that caps them: 80 GPUs |
| `supply.16.opts`, `supply.40.opts`, `supply.200.opts` | the same supply for a cluster that offers 16, 40 or 200 GPUs |
| [`EXPERIMENTAL.md`](EXPERIMENTAL.md) | Optional settings, costs and limitations. The production example leaves these features disabled. |

For a scene of your own, copy `production.json` and name your brief in `"scene"`. For a film of several scenes,
see [docs/FILM.md](../../docs/FILM.md) and use `launch.sh POOL film NAME film.json`; `"profile": "film"`
([docs/PROFILES.md](../../docs/PROFILES.md)) turns on the checks that act and lists the ones left off.

## What the defaults are

A team scene of 3 shots of 120 frames at 3840 x 2160: one lead, up to 14 packages with a builder and a round-2
session each, two versions of the hero package, 2 lighting proposals and a blind vote, 2 candidates per shot and a
blind vote, a fix session per shot, the farm, the quality check (report only), the masters. Off by default: research
(`research`), camera proposals (`dp`), surface and motion passes, the look pass, the asset library, and every
switch of [EXPERIMENTAL.md](EXPERIMENTAL.md).

Run `python3 trials/estimate.py examples/production/production.json` from the harness root to plan capacity.
Allow roughly 0.75 billion author input tokens, 1.7 million output tokens, $13 in Claude usage and 2.2 to 2.8 hours.
These are estimates based on a 4K workload with high input caching. Check model prices and cache rates for your site.

**Frame count matters.** The estimator counts 120 frames for this config. The three shots total 360 frames,
so multiply the frame-rendering estimate by three. At the baseline average, plan for about 11 GPU hours
of rendering with motion blur, plus the time allocated to sessions and idle workers. Shot complexity can
change the render cost substantially.

## More nodes: what to raise, and what each costs

How much runs at once is set by the options of the supply, never by the config. Every option below is a hard
limit that counts every job the cluster may still hold.

| Option | Default | Raise it when | What one step costs |
|---|---|---|---|
| `--max-sess` | `2` | session tasks wait for a node (`launch.sh POOL status`; `supply.out` says "find no node with room") | one more session job: 8 GPUs (kind `gpu8`) for at most the minutes of its kind, so 16 to 32 GPU hours if it stays to its end. It takes 32 sessions (4 a GPU, 6 at most) |
| `--sess-kind` | `gpu8` | sessions work longer than the kind lasts, or its queue is slow | none by itself: it picks the shape and the queue. A list with limits (`gpu8i:1,gpu8L:1`) tries them in order |
| `--farm-gpus` | `64` | the farm takes longer than `--farm-minutes` although frames wait | nothing in GPU hours of rendering (frames x seconds a frame is fixed). Farm jobs are whole jobs: `trials/estimate.py` allows 2 GPU hours for their starts; a frames-only node leaves after a few idle minutes |
| `--max-farm` | `24` | `--farm-gpus` is not reached because the cluster only gives small jobs | none beyond the line above |
| `--farm-minutes` | `12` | lower it to finish the frames sooner | the supply asks for GPU time of the frames left / this many GPUs, within `--farm-gpus` |
| `--max-cpu` | `3` | lower it on a small cluster; the supply asks for a second CPU node when more than 80 CPU tasks wait, a third above 240, never more | a CPU job of 8 cores |
| `--max-gpus` | `0` (no limit of its own) | always set it: it is the one number that bounds the pool | – |
| `wave` (a film's config) | `0`: all scenes at once | lower it on a small cluster | scenes then run one after the other: the same tokens, a longer wall time |

Choose a supply file that fits your allocation. These limits describe maximum capacity.

| GPUs offered | File | Options |
|---|---|---|
| 16 | `supply.16.opts` | `--sess-kind gpu8L:1 --alt-kind gpu8i --max-sess 1 --farm-gpus 8 --max-farm 2 --max-gpus 16` |
| 40 | `supply.40.opts` | `--sess-kind gpu8i:1,gpu8L:1 --max-sess 2 --farm-gpus 24 --max-farm 6 --max-gpus 40` (the limits of the tree's `trials/supply.opts`) |
| 80 | `supply.opts` | `--max-gpus 80` (the defaults: 2 session jobs of 8, 64 GPUs for frames) |
| 200 | `supply.200.opts` | `--max-sess 4 --farm-gpus 160 --max-farm 40 --max-gpus 200` |

### Choosing capacity

- **Check where work is waiting.** A lead, a builder, an integrator and a shot author may need to run
  in sequence. Extra GPUs help only when there are tasks ready to use them.
- **Session capacity.** Raise `--max-sess` if independent packages or shot candidates are waiting for
  session nodes. Adding candidates also increases token usage.
- **Farm capacity.** Additional workers can shorten the render until every ready chunk has a worker.
  A node can accrue GPU hours while waiting for frames, so compare allocated time with render time.

See [the cost controls](../README.md) before increasing the pool limits.
