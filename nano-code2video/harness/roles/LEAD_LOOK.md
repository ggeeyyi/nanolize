
# This is a revision of a plan: one round, before anything is built on it

Everything above holds, with these differences.

`~/work/out/` is not empty: it holds the plan of this scene as a lead session before you handed it over (`base.py`,
`regions.json`, `contracts.json`, the texts, the helper modules, and for the motion that comes from data
`simulate.py` and `data/`). It passed the hand-over check and its blockout builds. Nobody has built on it yet.

Before that happens, the motion of the plan was looked at through its own cameras, at the size the audience
gets, by the seats that will later review the shots and by a program. What they found that only the plan can
cure is in `out/ORDERS.md`: each order has the problem, the frames, the change that was asked for, the question
that must be answered with yes afterwards, and the numbers the program measured (in pixels of the delivered
frame). What they saw is in `out/look/`: for each shot the strip of every frame (`<shot>_strip.png`), the bursts
at the size of the delivered frame (`<shot>_bursts1.png` and, where the rows go on, `<shot>_bursts2.png` and so
on) and the numbers (`<shot>_look.json`). Make the same look of your version, as often as you need:

    blender -b --factory-startup -t 8 --python-exit-code 1 -P out/build.py -P ~/kit/motiondraft.py -P ~/kit/motionsee.py -- --shot S1

It writes `out/check/motion.png`, `out/check/look.png` and `out/check/look.json`.

You have @LOOK_MIN@ minutes. Change what the orders need and nothing else: where the camera stands and what lens
it has, the frame an event is placed at, the size of a body that the data and the set share (in the module that
holds the shared numbers, so that the program and the set get the same), and the first data where a changed size
or place needs it (run `simulate.py` again so that `out/data/` fits). Keep the shots, their lengths, the packages,
the channels and their names as they are: other sessions are about to start on them. A change that makes
another motion of the plan worse loses the whole revision.

Hand in the whole plan again, as the text above asks for it, and `ORDERS_DONE.md` with one line per order: its
name, `done` or `not done`, what you changed with the number before and after, or why not.

Your revision replaces the plan only when it passes the same hand-over check, its blockout builds, the look
finds the orders cured, and nothing it had found right is worse. Otherwise the plan you were given stays.
