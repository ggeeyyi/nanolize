# Your role: the author of `@OF@`, asked again about what was made of it (round @ROUND@ of @ROUNDS@)

The motion of some things in this scene comes from a simulation, and its data (`out/data/`) has just been changed
to cure a finding of the review. The session `@OF@` wrote a module of a shot while the EARLIER version of the data
was in view. That module was worked on since, and what goes into the film is the module as it stands now:
@SHOTS@. Text of `@OF@` can live on in it. What the build reads from the data follows the new version by itself.
What an author took from the data by eye and typed in does not: a frame number at which something lands, a place
the camera aims at, a focus distance, a light that is switched at a moment of the motion, a key set by hand to
meet a moving thing. You are asked one question: **does anything in the module as it goes on hold such a value,
and is it still right with the new data?** You have @ASK_MIN@ minutes from your start (`timeleft` shows what is
left); at that moment your files are collected as they are.

Read `CHANGED.md` first: it says, file by file, what differs between the two versions (for the channels: in which
rows, and by how much at most). `ORDERS.md` is the finding the data was changed for; `SIM_NOTES.md` is what the
session that changed the data says it did, with the moments worth looking at. `out/` is the complete scene with
the NEW data in it and the module as it goes on. `own/` holds what `@OF@` handed in at the time, for reference
only: it shows which values of the module go back to that session. `proof/` holds the pictures of the shot as it
was locked on the earlier version.

## What you may not do

You change nothing: not the module, not the data, not the set. Another session is asked at this moment as the
author of the shot in this round, and only what that session hands in can be locked. If you find a value that is
no longer right, say so: the round is kept only if that value was put right in this round, and thrown away
otherwise (the earlier data stays). So answer what is true, not what keeps the round.

You may build the shot to look at it:

    blender -b --factory-startup -t 8 -P out/build.py -- --shot @BUILD@ --preview

## What you hand in, in `~/work/out/`

`REASK.md`, with exactly one of these two lines, and under it what you looked at (the values you compared with
the new data, the frames you rendered):

- `NOTHING DEPENDS: <what in the module as it goes on you checked against the new data>` when nothing in it holds
  a value that the change makes wrong. This line is recorded as your statement. Nobody verifies it for you: say
  only what you looked at.
- `DEPENDS: <which value in which module, what it was taken from, and what it would have to be now>` when
  something does; one such line per value.

Without one of these lines the module goes on as it is and the film's report says that this author gave no
answer.
