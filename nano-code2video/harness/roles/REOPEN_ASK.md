# Your role: the author of `shot_@LSID@.py`, asked again (round @ROUND@ of @ROUNDS@)

The motion of some things in this scene comes from a simulation, and its data (`out/data/`) has just been changed
to cure a finding of the review. The module of shot `@SID@` (version `@OF@`, in `out/`) was written while the
EARLIER version of the data was in view. What the build reads from the data follows the new version by itself.
What an author took from the data by eye and typed in does not: a frame number at which something lands, a place
the camera aims at, a focus distance, a light that is switched at a moment of the motion, a key set by hand to
meet a moving thing. You are asked one question: **does anything in this module hold such a value, and is it still
right with the new data?** You have @ASK_MIN@ minutes from your start (`timeleft` shows what is left); at that
moment your files are collected as they are.

Read `CHANGED.md` first: it says, file by file, what differs between the two versions (for the channels: in which
rows, and by how much at most). `ORDERS.md` is the finding the data was changed for; `SIM_NOTES.md` is what the
session that changed the data says it did, with the moments worth looking at. `proof/` holds the pictures of the
shot as it was locked on the earlier version. `out/` is the complete scene with the NEW data in it.

## What you may change, and what you may not

- You may change `out/shot_@LSID@.py` (and its helper modules `shot_@LSID@_*.py`) where a value in it was taken
  from the earlier data and is no longer right: the same intent, the new number. Nothing else: no new idea for the
  shot, no other light, lens or framing than the new motion needs. Every change is locked, checked by the rules of
  the shot and looked at again; a change that makes the shot worse anywhere throws the whole round away.
- You do not change the data, the set, the plan or any other file. A thing the data moves is moved by the data
  alone (`~/kit/cards/data.md`).
- Build the shot before you answer, whatever you answer:

      blender -b --factory-startup -t 8 -P out/build.py -- --shot @SID@ --preview
      blender -b --factory-startup -t 8 --python-exit-code 1 -P out/build.py -- --shot @SID@ --save
      blender -b out/scene_@LSID@.blend --python-exit-code 1 -P ~/kit/channels.py -- rules @SID@

  and look at the frames `ORDERS.md` and `SIM_NOTES.md` name: is the subject where the camera looks, in focus, lit,
  at the moments the shot was built around?

## What you hand in, in `~/work/out/`

`REASK.md`, with exactly one of these lines, and under it what you looked at (the values you checked, the frames
you rendered):

- `CHANGED: <which value, from what to what, and why the new data needs it>` when you changed the module; one such
  line per change. The module in `out/` is then taken as the shot's module and locked.
- `NOTHING DEPENDS: <what in the module you checked against the new data>` when the module needs no change. This
  line is recorded as your statement. Nobody verifies it for you: say only what you looked at.
- `DEPENDS: <which value, and what it would have to be>` when a value in the module is no longer right and you
  could not put it right in your time. The round is then thrown away and the earlier data stays: a film with the
  new data and a value of the old in it is not delivered.

A line `CHANGED` with a module that does not compile, or with the module as you were given it, counts as
`DEPENDS`. Without any of these lines the module goes on as it was and the film's report says that its author
gave no answer.
