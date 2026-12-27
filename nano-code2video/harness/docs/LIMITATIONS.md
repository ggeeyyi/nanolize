# Limitations

## What "Research Preview" means

Results can vary with identical settings, and photorealism is not guaranteed. Follow the [evaluation guidance](../README.md#evaluation) when comparing runs. Check [release verification](releases/v0.1.0.md#how-this-release-was-verified) for the scope of testing on the public layout.

## Scope

| Requirement | What to check |
|---|---|
| Scheduling | The default Slurm backend and the CPU smoke test need a Slurm allocation. For one Linux machine, select the [local backend](BACKENDS.md) and check the [hardware limits](HARDWARE.md). SSH scheduling and Kubernetes support are not built. |
| Isolation | Bubblewrap hides `/home` and the real home directory. List other private paths under `box.hide` in the [site file](SITE.md). |
| Storage | The login node and all workers need a consistent shared view of the pool directory. Delayed visibility can disrupt scheduling. |
| Rendering | The tested setup used Blender 4.5.17 LTS, its bundled Python 3.11 and Cycles CUDA. The CPU fallback is for tests only. Other Blender versions, GPUs and clusters are unverified. |
| Model access | The default workflow requires paid access to Codex CLI and Claude Code. Author settings can restrict authors to one family. Mixed judging still needs both. Open-weight models are untested. |
| Installation and tests | Use a [standalone checkout](QUICKSTART.md#2-get-the-tree-and-describe-your-site). The harness has no installer or automatic test sharding. Split the suite across [CPU jobs](QUICKSTART.md#3-run-the-cpu-checks). |

## Features under review

Keep both model tools enabled. Single-tool operation, `proof_truth` and `variant_derived` are experimental and should stay disabled in this candidate. Local scheduling and single-tool operation are separate settings.

Local scheduling tests used stand-in sessions. A one-word request was tried three times through the sandbox, and two answered. Still not shown: a session of a run on this backend with real model tools. No test here ran with a system bubblewrap. On a Claude-only machine without the Codex package, `rg` is not on the PATH of a session and the harness tests (`tests/ck.sh`) do not start.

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

## Not verified for one machine without a scheduler

The path of [PERSONAL](PERSONAL.md) was tested on compute nodes made to look like a personal machine: no Slurm
command, a new home, only the named cards visible. They had Ubuntu 22.04, NVIDIA driver 535.216.03, Blender
4.5.17 and H100 cards with 80 GB. Every model session of these tests was a stand-in. [HARDWARE](HARDWARE.md) has
what was measured. Not verified, because the hardware or the permission was not there:

- **Consumer cards.** Every card was an H100. Not seen: a card with 8 to 24 GB, its memory, the time it takes
  to build the render kernels and to render against the clocks of the tasks, a card that also drives a display.
- **A card that is small in total.** A render that does not fit was made real only by holding the memory of an
  H100 with another process. A small card may behave differently. The case "the preview fits and the frames of
  the film do not" was not made.
- **A card that is busy.** The measurement of the machine assumes a free card. With a second render on the
  same H100 the frames were about 9 times slower than measured, and all 42 frames of a scene were ended by
  their time limit at 756 to 1,600 of 2,048 samples. The delivery then has the fact `samples_reached`, and
  `lacks.samples` where the harness measured that frames got less than the reference card gives
  ([HARDWARE](HARDWARE.md), "What `check` measures on the machine";
  true of the named head of the part that measures the machine and returns a task, and of `join7`).
  What the harness does not see: one benchmark scene stands for every scene, and a card that is slower than
  measured for a cause the harness does not look at (heat, the CPU, a scene that scales otherwise) is not
  seen. Keep the card free of other programs during a run. How a consumer card behaves that also drives a
  display: not verified.
- **A distribution that restricts user namespaces for a normal user.** The sandbox is bubblewrap and needs
  them. Ubuntu has such a restriction since 23.10. Only Ubuntu 22.04 with one driver was run.
- **Little RAM, little disk, few cores.** The nodes had far more of each than a desktop, and nothing was
  limited. A test box had 15 CPUs.
- **A real power cut.** A box was killed from outside: every process ends at once, and what was written stays
  written. No lost file content, no repair of a file system.
- **Sleep and wake** of a personal machine; **a network that drops** during a session; a second user on the
  machine.
- **An allowance that is really used up**, and a login that ends inside a session. The refusal of an account
  was a stand-in: the real words, their timing and what a CLI then does were not seen.
- **A run with real sessions** on this path, with either tool.
- Other builds of Blender and ffmpeg than the ones [HARDWARE](HARDWARE.md) names.
