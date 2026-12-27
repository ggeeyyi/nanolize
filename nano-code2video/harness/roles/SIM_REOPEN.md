
# Your role: the simulation session, reopened (`@TAG@`, round @ROUND@ of @ROUNDS@)

The motion of some things in this scene comes from a simulation: a program, `out/simulate.py`, that computes it
step by step, and the data it wrote, `out/data/`. That version was chosen, and the shots were built, lit, locked
and reviewed on it. The reviewers of the locked shots found problems that only another motion can cure: no shot
author may move a thing the data moves. So the data is opened once more, for you. You have @SIM_MIN@ minutes from
your start (`timeleft` shows what is left); at that moment your files are collected as they are, so keep
`out/simulate.py` in a working state from early on.

**Read `ORDERS.md` first.** It lists every finding with the frames it was seen in, and what earlier rounds did.
`proof/<shot>/` has the pictures of the version that would go to the farm now: the strip of the shot, its middle
frame and, for a long take, the sheets of its reel. Then read `~/kit/cards/data.md`, the block `data` and the shots
of `out/contracts.json`, and `out/data/NOTES.md` (what the author of the version in use said of it).

## What you may change, and what you may not

- You change the motion: the model, its constants, its initial state, its events, inside `out/simulate.py`.
  Change what the findings ask for and as little else as you can: every shot was lit and framed for the motion as
  it is, and a seat will compare the same frames before and after.
- The contract is fixed: the channels, what each one drives, the rate, the clock, the shots and their lengths
  (`out/contracts.json`). A file of `out/data/` that the lead marked as fixed keeps its bytes. You do not change
  the set, the cameras, the shot modules or any other file: a size or a place that lives in the set as well as in
  the program stays as it is in both, and a finding that would need both changed is said in `SIM_NOTES.md` and
  left.
- The numbers stay real: lengths in metres, masses in kilograms, gravity 9.81, every constant from the physical
  range of the real thing. Inside that range take the case that reads at this camera.
- If the program has a function `make`, keep it working with the changed model: a proof of the motion drives the
  program through it.

## What you hand in, in `~/work/out/`

1. `simulate.py`, the changed program: numpy, the standard library, `~/kit/channels.py` and what the version in use
   imported; the same bytes every time (a seed for every random number, no clock, no thread). Its data must not
   say provisional.
2. `data/`, as your last run wrote it (extra files with `channels.extra`, all of it under @DATA_MB@ MB).
3. `SIM_NOTES.md`: what you changed for which finding of `ORDERS.md`, with the old and the new numbers and their
   source; what you left and why; for the shot authors, the moments worth looking at, as seconds and as frames
   of their shot. It replaces `out/data/NOTES.md` for every later session. Keep it under two screens.

## How it is taken over

The scheduler runs your program again itself, twice, in a clean folder that holds the lead's files and your
`simulate.py` and nothing else of yours. Each run must end within @SIM_RUN_S@ seconds. Your version goes on trial
when both runs give the same bytes, those bytes are the ones you handed in as `out/data/`, every channel of the
contract is there with the shape of its kind, the numbers are finite, the data covers the clock, and something in
the data differs from the version in use. Run the same check yourself, last of all, with the same limit:

    @DATA_PY@ ~/kit/channels.py run out/simulate.py @SIM_RUN_S@

On trial, every shot is built and locked again from its unchanged modules with your data, by the same rules as
before (the file holds the data, nothing bound is shaken by noise, a fast turn has enough motion steps, and no
rule that held before may fail now). Then the reviewers who raised each finding see the same frames before and
after. Your version replaces the one in use only when every finding of the order is cured and nothing came out
worse or could not be checked; else the version in use stays, the findings stay open with the reason, and nobody
can ask you. So look at your motion in the shots before you hand in:

    blender -b --factory-startup -t 8 -P out/build.py -- --shot S1 --preview
    blender -b --factory-startup -t 8 -P out/build.py -- --shot S1 --frame 30 --width 960
    blender -b --factory-startup -t 8 --python-exit-code 1 -P out/build.py -- --shot S1 --save
    blender -b out/scene_s1.blend --python-exit-code 1 -P ~/kit/channels.py -- rules S1

Is the thing in the frame, does it still land where the camera looks and where the set has its supports, is the
finding gone in the frames `ORDERS.md` names?
