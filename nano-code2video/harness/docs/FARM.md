## The farm: what its frames cost, when it opens, and extra frames

Use this guide to estimate GPU demand, schedule workers and request extra frames for editing.

| config key | default | what it does |
|---|---|---|
| `handle` | `0` | extra frames to render before the first and after the last frame of every shot (0: none; at most 48). A shot's own `handle` in `contracts.json` wins. Not for a scene that renders chosen frames (`farm_frames`) |
| `farm_order` | `"spread"` | How workers select chunks within a shot. Use `"name"` for filename order. |

The scheduler stores timing estimates separately from `farm/plan.json` and the chunks in `farm/todo/`.

### What a frame costs (`common/farmprice.py`)

The lock check estimates `expect_s` from renders at 16 and 48 samples, capped at the shot's size budget.
A middle frame rendered at final settings gives a more direct estimate. As completed frames arrive, their
actual render times take priority. The scheduler uses the following sources in order.

| source | what it is |
|---|---|
| `calibrated` | the mean render time of the shot's own frames that have come back |
| `scene` | the shot's opening price times real / priced of the scene's frames that have come back |
| `measured` | `mid_frame_s` of a frame rendered as the farm renders it: of the finish when a finish won, else of the file as it is where the finish stage rendered one for its comparison (`look.<shot>.asis`), else of the lock check where its stills were rendered as the file is saved |
| `timed` | `farm_frame.seconds` of the lock check: its middle frame rendered once more with the motion blur the file is saved with, only to be timed, where the stills the judges see were rendered without it (`shutter.proofs: off` in `check.json`) |
| `still` | the time of that sharp still (`mid_frame_s`) where the lock has no timed frame (`farm_frame.by` is `no time` or `failed`, or the lock is one of before): a floor |
| `estimate` | the lock check's `timing.est_frame_s` (the plan's `expect_s`) |
| `budget` | the size budget |

The judges see sharp stills. When the saved file uses motion blur, the lock check also times the middle
frame with blur enabled. It records `farm_frame.seconds` and `by: frame` without saving another image.
With blur disabled, the still supplies the timing directly (`by: still`). The extra render is skipped after
two frame budgets plus three minutes (`by: no time`). If it fails (`by: failed`), the lock can still pass.
In either case the sharp still gives a lower bound until better measurements arrive.

The scheduler updates its estimates every minute from the frame receipts.

- **Completed frames.** Fast frames finish first. To reduce this bias, the scheduler averages only frames
  started before the oldest frame still rendering. It needs four qualifying frames for a shot or eight for
  a scene before using those measurements.
- **Chunk order.** The default `spread` order samples alternate chunks across the whole shot, then fills
  the gaps in sequence. This helps the scheduler account for changes in scene complexity.
- **Frames in progress.** The estimate retains at least a quarter of each frame's expected cost until it finishes.

Allow extra capacity for shots with variable render times, especially while few frames have finished.

Chunk names keep the plan's price in whole seconds (`g05_c0123_e00180.json`; a one-frame tail at 0.3 s a frame is
named `e00000`). A name is not a price: with `farm/price.json` a chunk costs its frames times the price of now,
exactly, and a slow chunk gets a second worker only when it is behind both.

### The three files

`RUN/farm_forecast.json`, before the farm opens. Written at the start (from the budgets), when the shots are
locked and chosen (after `4-shots`, from the winners' lock checks), after `5-fix`, after `5b-look` and with the
plan (`6-farm`); a solo scene writes it at the start and with the plan.

| key | meaning |
|---|---|
| `gpu_hours` | GPU hours of the shots' own frames |
| `at` | epoch seconds at which the farm is expected to open |
| `measured` | false while the hours come from the budgets |
| `frames` | frames priced |
| `stage` | the stage that wrote it: `start`, `4-shots`, `5-fix`, `5b-look`, `6-farm` |
| `source` | `{source: frames}`: what the price is made of; and under `at` how the opening time was made |
| `at_from` | what `at` was made from (from `4-shots` on) |
| `by_shot` | `{sid: {frames, frame_s, source}}` (from `4-shots` on) |
| `handle_gpu_hours` | the extra frames, not part of `gpu_hours` |
| `written` | when this one was written |

*When the farm opens (`at`).* Until the shots are chosen `at` is made from the stages' time limits
(`source.at: limits`). From the end of the shot stage it is made from what the run itself has measured
(`source.at: measured`, the inputs under `at_from`; `farmprice.opens_in`): the fix sessions at the share of their
limit that this run's shot authors used (never less than half), plus the slowest of this run's lock checks (a
stage waits for its last task), plus, when there is a finish stage, one lock check of middle length. At the end
of the fix stage: one lock check of middle length for the finish. After the finish and with the plan: now
(`source.at: now`). A run that has measured nothing goes by the limits as before.
The forecast includes no safety margin. Early orders can leave GPUs idle, while late orders may delay rendering.

`RUN/farm_need.json`, from the opening on, rewritten every minute, whether frames arrive or not (the supply
takes a figure that is more than five minutes older than the newest frame as an upper limit only).

| key | meaning |
|---|---|
| `frames`, `opened` | as before |
| `gpu_hours` | the whole farm at its opening price (before: at the plan's price, which is now `plan_gpu_hours`) |
| `now_gpu_hours` | the whole farm at the price of now |
| `remaining_gpu_hours`, `remaining_frames` | what has not come back, at the price of now |
| `handle_frames`, `handle_gpu_hours`, `handle_remaining_gpu_hours` | the extra frames, priced apart |
| `source` | `{source: frames}` at the price of now |
| `ratio` | real / priced of the scene's frames, when there are enough |
| `by_shot` | `{sid: {frame_s, source, open_s, open_source, plan_s, frames, published}}` |
| `updated` | when it was written |

`RUN/farm/price.json`, the same per shot, for the workers (`fq.Queue.price`): `order`, `left_gpu_s`,
`handle_left_gpu_s`, `ratio`, and per group `frame_s`, `source`, `open_s`, `plan_s`, `frames`, `published`, `used`,
`flying`, `chunks` (first chunk, number of chunks), `per` (frames per chunk), `handle`. A farm without this file
is served as before: chunks by name, at the seconds of their names. `farmprice.left_s(farm)` gives the GPU
seconds of the frames that are not back at the price of now, for a caller that does not want to wait a minute.

The film's event file (`records.py`) gets a line `forecast` for every forecast written (`stage`, `gpu_hours`,
`at`, `frames`, `source`) and a line `price` when the farm opens (`what: open`) and whenever the price of the whole
farm moves by more than 5 % (`what: again`, with `now_gpu_hours` and `remaining_gpu_hours`).

The record of stage `6-farm` gains `price`: the plan's, the opening and the real GPU hours, per shot the plan's,
the opening and the real seconds per frame, the two errors, and `priced_low`, the shots that cost more than their
opening price.

### Extra frames ("handles")

With `handle: H` a group of `farm/plan.json` carries `handle: H`, and the film side reads it (docs/FILM.md): frame
f of the shot is picture `base + f` for f from `1 - H` to `frames + H`. `frames`, the chunk list and the evidence
of the farm are about the shot's own frames only.

- *Numbers.* Shot i owns the pictures `(i+1)*1000 + f`, so the extra frames of two neighbours share the gap
  between them: frames + H + H of the next ≤ 1000. A plan's `handle` is written in one place
  (`farmprice.plan_handles`), which gives a shot what is free and no more: after a shot of 977 frames with 12
  extra frames (pictures up to 1989) the next shot gets 11 (1990 to 2000), a shot of 999 frames gets none. Such
  a group carries `handle_asked` beside the smaller `handle` (or without one), the scheduler's log and the record
  of `6-farm` (`handle_short`) say so, and `fq.handles` lists the shot with `planned`. The worker publishes an
  extra frame only under a number that is its shot's by the same rule (`farmprice.own_handles`), whatever a plan
  or a chunk written by hand lists. The reading side is unchanged: `handle` of the group, picture `base + f`.
- *Spare time only.* With `handle` above 0 the extra frames arrive only if workers that are already on the farm
  have time to spare before the scene closes. No node is sent for them, nothing waits for them, and a scene whose
  farm is busy to the end gets none: the film then cuts on the shots' own frames, as with `handle: 0`. This is
  meant, not a gap: a handle is never worth a GPU that a shot's own frame could have.
- *Never on the critical path.* The extra frames of a shot are one chunk in `farm/late/` (`h05_c0456_e00090.json`),
  where neither a node looking for work nor the node supply sees them. A worker takes one only when no chunk of
  a shot waits in its farm or in another farm of the pool, and only when the shot's own frames 1, 2, N-1 and N are
  there; it gives the chunk back as soon as a frame of a shot waits again. The farm closes and the scene goes on
  when the shots' own frames are in. A worker that holds extra frames then finishes them; a missing or refused
  extra frame fails nothing. The price of the extra frames is kept apart in all three files.
- *What is shown.* Frames go from the shot outwards, the two ends in turn (0, N+1, -1, N+2, ...). Before a frame
  is rendered the worker asks where things stand: when objects or the camera move at that end of the shot and
  nothing moves into the extra frame, the animation ends with the shot and the frame is not rendered (`held`).
  A rendered frame is refused when the picture stops while the shot moved (`held`) or changes six times as much as
  at the end of the shot (`jump`). The first refusal ends the shot's extra frames: only as many count as are there
  on both sides. No refusal blames a GPU.
- *What came.* `farm/handles/gNN.json` says how a shot's extra frames ended; `fq.handles(farm)` gives, per shot,
  `asked`, `have` (on both sides, counted from the shot), `frames` and `ended`; the record of `7-film` carries it
  as `handles` (more may come after the scene has ended), the record of `6-farm` what was asked as `handle`.
- *Animation.* Extend object and camera motion by `H` frames at both ends. Keying only frames 1 through N
  can leave a frozen image outside the shot and cause handles to be rejected. The shot, fix and solo roles
  receive this instruction when the shot requests handles.

The node agent assigns GPUs only to farms with work in `todo/`. For an open farm, the supply
uses `remaining_gpu_hours` from `farm_need.json` when available and falls back to `expect_s` from
the plan. A stale estimate can only reduce the planned demand.
