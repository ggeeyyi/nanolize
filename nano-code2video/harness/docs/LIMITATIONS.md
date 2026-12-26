# Limitations

## What "Research Preview" means

Results can vary with identical settings, and photorealism is not guaranteed. Follow the [evaluation guidance](../README.md#evaluation) when comparing runs. Check [release verification](releases/v0.1.0.md#how-this-release-was-verified) for the scope of testing on the public layout.

## Scope

| Requirement | What to check |
|---|---|
| Linux and Slurm | The launchers use `sbatch` and `squeue`. Even the CPU smoke test needs a Slurm allocation. |
| Isolation | Bubblewrap hides `/home` and the real home directory. List other private paths under `box.hide` in the [site file](SITE.md). |
| Storage | The login node and all workers need a consistent shared view of the pool directory. Delayed visibility can disrupt scheduling. |
| Rendering | The tested setup used Blender 4.5.17 LTS, its bundled Python 3.11 and Cycles CUDA. The CPU fallback is for tests only. Other Blender versions, GPUs and clusters are unverified. |
| Model access | The default workflow requires paid access to Codex CLI and Claude Code. Author settings can restrict authors to one family. Mixed judging still needs both. Open-weight models are untested. |
| Installation and tests | Use a [standalone checkout](QUICKSTART.md#2-get-the-tree-and-describe-your-site). The harness has no installer or automatic test sharding. Split the suite across [CPU jobs](QUICKSTART.md#3-run-the-cpu-checks). |

## Time and cost

Planning, package authoring, shot creation, fixes and sound depend on earlier work. More nodes can help with parallel tasks but cannot remove those dependencies. By default, one GPU renders the previews used to approve a shot. Sound can finish after the frame renders.

Use the [cost guide](QUICKSTART.md#6-what-it-costs) to plan a run. Allocated GPUs can sit idle between renders, and the first estimate of frame cost can request excess capacity. Concurrency limits do not cap model spending.

## Known problems

### Picture

- The lead sets the camera, subject pose and layout once. Review the plan early because later stages have limited scope to correct it.
- Palm contact can pass with a visibly incorrect grip. Inspect finger placement in the framed shot.
- The `medium` review uses a coarse motion strip and a single judge. Check the final volume in the shot's lighting.
- Motion data can lock before reviewers see it. A finding marked `DATA FIXED` may remain unresolved. Compare the delivered shot with the original review.

### Judging

- Close-up reviews can disagree. Reviewers have no shared calibration set for known defects. One failed detail can discard a preferred fix and unrelated corrections.
- Some geometry findings never reach the package author. Temporal findings can arrive after delivery. An unconfirmed verdict can discard an entire owner round, including when a reviewer times out or receives identical images.
- Without reference images the reference check can report `not checked`. A volume-only package may have no measurable image coverage or crop for comparison.
- A passing `proof.json` summary covers only checks that returned a verdict. Inspect `PROOF.md` for `not checked` and `NO VERDICT`. Lens distortion, small displacements and motion blur can affect comparisons. Review frames alongside the motion data.

### Scheduling

- The scheduler places CPU tasks by task count. Several multithreaded tasks can oversubscribe a small node. Short allocations can also trigger scheduler restarts and repeated logs.
- A session's allowance can start before the process launches. Late submissions can be discarded. Probe and frame inspection time limits can leave a complex scene only partly checked.
- A proof may finish after delivery or lack a CPU allocation long enough to start. Check the delivery record and collect outstanding results.

### Smaller defects

- A data change in a variant can change protected motion-blur settings. Check the comparison even if the log says the variant was made.
- A set can use the wrong resolution. Verify `resolution_ok` for the delivered version, especially after a rejected fix. Check loudness again after audio repair.
- Feedback to a replacement lead is limited to 1,200 characters.
- On a new root, `tools/launch.sh POOL check` reports `NOT OK` until `ROOT/assets` exists. An empty directory is sufficient.

## Experimental options

Enable these options selectively and check the result on your own scenes.

| Options | Guidance |
|---|---|
| `hard_versions`, `lock_queue` | Worth trying for difficult assets and preview latency, respectively. Gains on heavy scenes are uncertain. |
| `frame_tiles`, `asset_supply` | Usable for review and asset preparation. |
| `owner_rounds`, `compose` | Experimental. Inspect verdicts and the routing of geometry findings. |
| `medium`, `medium_repairs` | Keep the default repair allowance when enabling the medium stage. Check the final lighting and motion. |
| `outcome_notes`, `asset_scout`, `figure_kit` | Leave off by default. Review coverage, asset relevance and visual benefits remain uncertain. |
| `texture_check`, `texel_check`, `sim_cands` with `motion_review`, `time_preview_min` | Check that the preview resolution reveals the details you want to assess. Extra simulations and previews can increase latency. |
| `photo_floor`, `sound_library`, `asset_ledger`, `profile`, `accept_off`, `redo.py --from 5-fix`, `drivers/take.py --locks --only`, `drivers/second.py` | Coverage is limited to tests or dry starts. |

Untested combinations include `time_preview_min` with each of `lock_queue`, `owner_rounds`, `compose` and `outcome_notes`, as well as `lock_queue` with `medium` or `medium_repairs`, and `motion_review` with `figure_kit`. The updated `compose` and `owner_rounds` combination has test and dry-start coverage only.

The harness rejects `drivers/second.py` with `owner_rounds`, `redo.py --from 5-fix` with `compose`, and `kit/shotcheck.py --rules` as a source of lock pictures.

## Not proven for this release

- End-to-end verification with real sessions is pending for the exact public preview. Multi-scene tests on this layout use stand-in sessions. Treat example timings and costs as estimates.
- Run `pool_hold` and `pool_records` on nodes without visible GPUs. The earlier `launch_start` check failed on changed output. The default 900-second timeout can interrupt `real_restart`, which passed with a 2,400-second limit.
- The [release checklist](releases/v0.1.0.md#how-this-release-was-verified) distinguishes local checks from the full cluster suite and smoke test.
