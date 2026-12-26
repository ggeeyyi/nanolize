# The short-scene trial

Use this five-second scene to try the production pipeline with real model sessions. Start from a
[clean standalone checkout](QUICKSTART.md#2-get-the-tree-and-describe-your-site) and configure
[your site](SITE.md). The commands below assume Bash and a checkout at `$ROOT/exp/c2v`.

```bash
I="$ROOT/exp/c2v"
P="$ROOT/exp/c2vruns/t1"
cd "$I"
```

## 1. What is run

The [tide pool brief](../trials/scenes/tidepool.md) calls for a fingertip touching water. Both versions
use three shots totaling 120 frames at 4K, up to eight packages, research, three camera proposals and
three candidates per shot. Plan review, pilots and quality checks report their findings.

| Choice | Configuration | Purpose |
|---|---|---|
| `a` | [short_a.json](../trials/short_a.json) | Run the base trial as `tide_a`. |
| `b` | [short_b.json](../trials/short_b.json) | Run `tide_b` with set reuse and up to eight extra frames at each end of each shot. |
| `ab` | Both | Run the two scenes in one pool. |

Both configurations enable the asset library. Check `$ROOT/assets` and the access settings in your
site file. Review [the supply limits](../trials/supply.opts) before starting. The pool allows up to
two session jobs, 24 GPUs in six frame jobs and 40 GPUs overall.

## 2. Before the start

The checks use no model credits or GPUs. The first two commands submit CPU jobs, which can incur
cluster charges. See [the CPU checks](QUICKSTART.md#3-run-the-cpu-checks) for the full test procedure.

```bash
tools/job.sh tests/ck.sh "$I" ck "tree_imports tree_names tree_pin"
tools/job.sh tools/drystart_job.sh "$I" 40
trials/start.sh rehearsal b --dry
SUPPLY_DRY=1 tools/launch.sh "$ROOT/exp/c2vruns/rehearsal" stop
```

The rehearsal uses empty session homes and a stand-in cluster. It continues even if the site check
fails, so resolve any warnings before a real launch. Pool names are single-use. The rehearsal leaves
its pool and frozen copy of the checkout beside the installation.

## 3. Start

Prepare a pool, check the site and print estimated usage without requesting nodes.

```bash
trials/start.sh t1 b
```

Review the estimate and confirm that the site checks pass. **Running the printed `supply` command
requests GPU nodes and starts paid model sessions.** To prepare and start a different pool in a single
step, use `trials/start.sh t2 b --go` with a fresh name and set `P="$ROOT/exp/c2vruns/t2"` for monitoring.

The launcher snapshots the current Git commit. It rejects uncommitted changes. Use the tools under
`$P/install` for operations tied to a specific run.

## 4. Watch, hold, resume, stop

```bash
tools/launch.sh "$P" status
python3 "$P/install/records.py" "$P/tide_b" summary
tail -f "$P/supply.out" "$P/tide_b/sched.log"
```

Press Ctrl+C to stop following the logs. Review `$P/alarm.log` and `$P/tide_b/blocked.json` before
resuming a blocked run. For trial A, substitute `tide_a` for `tide_b`.

| Action | Command |
|---|---|
| Hold new Codex sessions | `tools/launch.sh "$P" pause codex "reason"` |
| Lift the hold | `tools/launch.sh "$P" go codex` |
| Resume after resolving a block | `tools/launch.sh "$P" resume "$P/tide_b"` |
| Cancel jobs and stop the pool | `tools/launch.sh "$P" stop` |

Use `claude` in place of `codex` for Claude sessions. Account limits can trigger automatic holds.
See [pool monitoring and recovery](QUICKSTART.md#7-watch-a-run-hold-it-stop-it) for restart instructions.

## 5. What is measured, and against what

Check the run summary for completed stages and the scene's `film/` directory for the result.
Read `farm_need.json` for the current estimate of remaining work and `farm/handles/` for the extra
frames available for editing. The [farm guide](FARM.md) explains when workers skip those frames.

To compare resource use, run these commands on a compute node with access to the pool. Reading
session logs can use substantial memory and disk bandwidth. Keep raw logs and reports private.

```bash
python3 "$P/install/usage.py" "$P/tide_b" --out "$P/tide_b/usage.json"
python3 "$P/install/poolreport.py" "$P"
```

Runs in one pool share session nodes. Use the pool report for allocated GPU hours and the scene
records for work on individual shots. Trial B changes both set reuse and extra frames. One pair
of runs cannot isolate the effect of either setting.

## 6. What it will use

```bash
python3 trials/estimate.py trials/short_b.json
python3 trials/estimate.py trials/short_a.json trials/short_b.json
```

The estimator scales a baseline to the requested number of packages, shots and candidates. Trial B
can render up to 168 frames including handles. The following figures are planning estimates.

| Configuration | Codex input tokens | Codex | Fable | GPU hours | Elapsed time |
|---|---|---|---|---|---|
| B alone | 0.75 billion | $462 | $46 | 20–63 | 2.4–3.0 h |
| A and B sharing a pool | 1.50 billion | $923 | $92 | 39–73 | 2.4–3.2 h |

The dollar columns exclude GPU charges. The estimator assumes $8 per million uncached input tokens,
$0.40 per million cached input tokens and $40 per million output tokens for Codex. Fable usage is
scaled from the baseline. Set `--prices` and `--gpu-usd` to match your rates. The estimator prints
combined GPU hours for sequential runs. The table assumes concurrent runs sharing session nodes.

## 7. Changing the trial

Copy a configuration and edit only the settings you want to compare. Check the [configuration
reference](CONFIG.md), rerun the estimator and commit your changes before creating a new pool.
The trial launcher selects the bundled configurations by name. For a custom file, use the
[scene launch commands](QUICKSTART.md#5-production-settings) with the new file and your chosen limits.

## 8. What the dry start covers, and where it stops

`tools/drystart_job.sh` exercises pool creation, the scheduler, the sandbox, a blocked scene, resumption
and the opening of the frame farm on a single CPU node. It uses stand-in sessions and simulated GPU
capacity. Blender previews run on the CPU at 480 × 270. The check skips real model calls, CUDA rendering,
final encoding and multi-scene editing. To exercise encoding on a CPU, use the
[smoke example](../examples/smoke/README.md).
