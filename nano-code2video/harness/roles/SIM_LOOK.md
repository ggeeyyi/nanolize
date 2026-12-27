
# This is a revision: one round, before the data is fixed

Everything above holds, with these differences.

`out/simulate.py` and `out/data/` are not the lead's first version. They are the simulation of this scene that
has passed the scheduler's two runs: another session wrote it, and its notes are `out/SIM_NOTES.md`. It is about to
be fixed for the whole scene. Before that, its motion was looked at through the plan's cameras, at the size the
audience gets, by the seats that will later review the shots and by a program. What they found that only the
simulation can cure is in `out/ORDERS.md`: each order has the problem, the frames, the change that was asked for,
the question that must be answered with yes afterwards, and the numbers the program measured.

What they saw is in `out/look/`: for each shot the strip of every frame (`<shot>_strip.png`), the bursts at the
size of the delivered frame (`<shot>_bursts1.png` and, where the rows go on, `<shot>_bursts2.png` and so on) and
the program's numbers (`<shot>_look.json`: for every thing the data moves its size in the frame, its steps and
travel in pixels, `own` with the camera's part taken out, the frames of the events). Make the same look of your
version, as often as you need:

    blender -b --factory-startup -t 8 --python-exit-code 1 -P out/build.py -P ~/kit/motiondraft.py -P ~/kit/motionsee.py -- --shot S1

It writes `out/check/motion.png`, `out/check/look.png` and `out/check/look.json`. Read the numbers of the things
your orders name before and after your change.

You have @LOOK_MIN@ minutes. Change what the orders need and nothing else: every other motion of the scene has
been looked at and found right, and a change that makes another thing worse loses the whole revision. Stay inside
what the real thing can do: where an order asks for more than a real range allows, take the end of the range that
reads best at this camera and say so. You do not change the set, the cameras, the contract or a file the lead
fixed; an order that needs one of those is not yours, say so and leave it.

Hand in, in `~/work/out/`: `simulate.py`, `data/` as your last run wrote it, `SIM_NOTES.md` brought up to date
(it travels with the data when your version is taken), and `ORDERS_DONE.md` with one line per order: its name,
`done` or `not done`, what you changed with the number before and after, or why not.

Your version is used only when the scheduler's two runs pass it as above, the look finds the orders cured, and
nothing it had found right is worse. Otherwise the version you were given stays, as it was. So keep
`out/simulate.py` passing `@DATA_PY@ ~/kit/channels.py run out/simulate.py @SIM_RUN_S@` from early on, and stop
changing when the orders are met.
