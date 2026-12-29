# nano-code2video harness

The harness coordinates coding agents and Blender workers on a Slurm cluster or a single Linux machine with NVIDIA GPUs. A brief becomes a set of shot requirements, then editable Python code, Blender scene files and rendered frames. The scheduler tracks which version of each shot was reviewed and which one goes to the render farm.

**Research preview** · [Architecture](docs/ARCHITECTURE.md) · [Quick start](docs/QUICKSTART.md) · [Configuration](docs/CONFIG.md) · [Limitations](docs/LIMITATIONS.md)

The [Slurm quick start](docs/QUICKSTART.md) uses both Codex and Claude Code. For a single machine, see [local scheduling](docs/BACKENDS.md) and [tested hardware](docs/HARDWARE.md). The [single-tool guide](docs/PERSONAL.md) describes an experimental workflow. Keep both tools enabled in this candidate. Leave `models` in the run configuration and `models.mode` in the site file unset. See the [known issues](CHANGELOG.md#known-issues).

## How a scene moves through the harness

```mermaid
flowchart LR
    A[Brief] --> B[Shot requirements]
    B --> C[Build in parallel]
    C --> D[Assemble scene]
    D --> E[Render previews]
    E --> F{Review}
    F -->|Revise| G[Edit the shot]
    G --> E
    F -->|Select| H[Render frames]
    H --> I[Check and encode]
```

### Plan the work

The lead defines what each shot must show, how long it lasts and how the camera frames it. These requirements form a **shot contract**. Builders can work on separate assets while other sessions propose lighting and camera positions. An integrator brings their files together in one scene.

The [scene scheduler](sched.py) manages dependencies and deadlines. Each agent works in an isolated directory and hands off files. The [site settings](docs/SITE.md) select the available model tools and their defaults. The [run configuration](docs/CONFIG.md) controls roles, candidate counts and review options.

### Connect a preview to its source

A **lock** builds a candidate from its code, applies the shot contract and saves a Blender file. It also renders previews and records checksums. The [evidence checks](common/evidence.py) tie each preview to that specific version. If a required file is missing or has changed, the scheduler pauses the decision.

### Evaluation

Fresh reviewers compare candidate images without seeing the authors or their code. A close crop can expose a contact error that is hard to spot in a full frame. A sequence can reveal a break in motion that a still cannot show. The scheduler can send a finding back for repair and compare the revised shot with the previous version.

[Motion checks](docs/TIME.md) and [data checks](docs/PROOF.md) supplement visual review. A skipped check leaves the question open. Inspect the findings before accepting a shot.

### Render and assemble

The [render farm](docs/FARM.md) divides selected shots into frame ranges. GPU workers claim ranges from a shared queue. The harness checks the rendered frames, joins the soundtrack and verifies the encoded output. For a [multi-scene film](docs/FILM.md), a separate scheduler coordinates the scenes and their cuts.

## Parallelism and recovery

A **pool** shares compute capacity across runs. It keeps a snapshot of the code and site settings, so edits in the working checkout leave active runs unchanged. The supply process requests and releases Slurm jobs as demand changes, within the configured limits.

Each run keeps its task journal, queues, stage records and outputs together on shared storage. A replacement scheduler can resume from those records. When a check blocks progress, the run records the reason and the available recovery steps.

| Design question | Guide |
|---|---|
| How do workers claim tasks and hand back results? | [Scheduler and node agents](docs/ARCHITECTURE.md) |
| How can idle GPUs help with previews? | [Preview queue](docs/FLOW.md) |
| How does a finding reach the author of an asset? | [Repair rounds](docs/OWNER.md) |
| How can a camera or lighting change reuse a scene? | [Variants](docs/VARIANT.md) |
| How can I check that motion follows the data? | [Motion checks](docs/PROOF.md) |
| How do I review and reopen a shot? | [Intake](docs/INTAKE.md) and [review rounds](docs/REOPEN.md) |
| Where is each part implemented? | [Program map](docs/MAP.md) |

## Verification

The full suite includes 642 tests. [Split the tests across CPU jobs](docs/QUICKSTART.md#3-run-the-cpu-checks) and check each log for `RESULT PASS`. See the [v0.2.1 release notes](docs/releases/v0.2.1.md) for coverage and known issues.

## License

Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.

The nano code2video harness is licensed under the [Apache License 2.0](LICENSE). Bundled assets retain their own terms. See [NOTICE](NOTICE) for attribution and [third-party licenses](THIRD_PARTY_LICENSES.md) for details about assets and external software, including Blender.

Every source file carries the copyright line above and `SPDX-License-Identifier: Apache-2.0` at its head. A new source file starts with the same two lines.

## Acknowledgements

The harness uses Blender and Cycles for rendering, FFmpeg for encoding and bubblewrap for isolation. See [third-party software](THIRD_PARTY_LICENSES.md) for dependencies and terms. [Poly Haven](https://polyhaven.com/) and [ambientCG](https://ambientcg.com/) provide assets for the optional library.
