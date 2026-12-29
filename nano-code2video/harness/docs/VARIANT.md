## Other views of a finished scene: a mesh view, one setting changed, a part again, side by side

This page is for whoever makes such a view with `drivers/variant.py`, declares settings for a scene, or changes the
programs. It is not a prompt: no session reads it (what sessions are told is `roles/SETTINGS.md`).

Nothing here is a rule about one film. A scene that uses none of it is made exactly as before: the same tasks,
the same prompts byte for byte, the same contract and records.

| config key (scene) | default | what it does |
|---|---|---|
| `settings` | none | `true`: whoever writes the contract is told to declare the scene's settings in `contracts.json`. An object: the settings the film wants (the block below), which are then in the handed contract whatever the lead wrote. Every other session that writes code or a program for the scene is told the settings whenever the handed contract has some. The scene's sessions get `kit/sets/build.py` as `out/build.py` and `kit/sets/settings.py` as `out/settings.py`. Without the key: no text, no block, and the kit's `build.py` alone, byte for byte as before |
| `variants` | none | a list of `drivers/variant.py` arguments without the run (`["mesh", "--view", "mesh"]` or one text); the folders are made after `7-film` and handed to the pool the scene runs in. A failure there never fails the scene |

Three films, and what each would ask of this:

- a lighthouse on a cove in fog (the test scene, `tests/more/_cove.py`): the mesh view beside the film for a
  making-of (`--view mesh --beside film --layout wipe`), and the same film on a clear day (`--set weather=clear`);
- a glacier front calving into a fjord, its ice computed by the scene's data program: `--set ice=thin`, declared
  with `"data": true`, gives a second film whose data is computed again and whose camera is the first film's;
- a clockmaker's bench with a hundred small parts: only the eight seconds in which the movement is assembled,
  as a mesh view on paper for a printed plate (`--view mesh --style paper --frames 97:288 --res 1920 1080`).

### 1. Settings (`kit/sets/settings.py`, `kit/sets/build.py`)

Only a scene whose config has `settings` has any of this. Such a scene is given two files beside its task
(`variant.given`): `out/build.py`, the build script that knows `--set` (it reads the settings and then runs the
kit's `build.py` unchanged), and `out/settings.py`, the module its code imports. Every other scene is given the
kit's `build.py` and nothing else: the kit has no module named `settings` on any path, and `kit/build.py` does not
know the word.

A scene whose build script is not the kit's own (another part of the harness made it: a scene led by data gets
the kit's script with a tail) keeps that script: `variant.given(KIT, CFG, base=THAT_SCRIPT)` gives it as
`out/build_base.py` beside the two files, and `out/build.py` runs it in the place of the kit's. Without `settings`
the same call returns that script as `out/build.py` and nothing else.

**Who is told** (`variant.settings_note`, called by `sched.role()` for every role text): a role that writes the
contract is told how to declare settings: its file name starts with `LEAD` or has `SOLO` in it (`LEAD.md`,
`SOLO.md`, a long take's `TAKESOLO.md`), or the config names it as `solo_role`. Every other role is told which
settings there are and how to read them, once the handed contract has some, because it writes code or a program
that must read them (builders, shot authors, the author of the data program `SIM.md`, a role another package
adds), except the roles in `variant.QUIET`, which write neither (judges, the sound session, the editor, ...). A
role text that does not go through `sched.role()` gets nothing: a package that builds its prompt elsewhere calls
`variant.settings_note(NAME, HAND/'contracts.json', CFG)` itself and appends the result.

A setting is a named value the same scene can be built again with. The contract declares them, beside `shots`:

    "settings": {"weather": {"default": "fog", "values": ["fog", "clear"], "what": "a bank of fog, or a clear day"},
                 "boat": true,
                 "ice": {"default": "thick", "values": ["thick", "thin"], "data": true}}

- `default` is the film. `values`, when given, are all the values there are; without it any value of the kind of
  the default is taken (a number for a number, true/false for a switch). `what` is a line for people.
  `"data": true` says that the setting changes what the scene's data program computes.
- Short forms: a list is the `values` with the first as default; a single value is a default.
  `settings.norm(block)` returns the block as every reader wants it, `{name: {default, what, data[, values]}}`,
  and what was wrong with it as written (an entry that cannot be used is left out and named; at most 12 settings).
  The scheduler puts the normalised block into the contract it hands on and the notes into the stage record
  (`settings`). A contract without the block is handed on untouched.
- Code reads a setting in one way: `import settings` and `settings.get('weather')`. That is the value given with
  `--set`, else the one in `C2V_SET`, else the default. A name the contract does not declare gives the caller's
  default and is reported.
- A build takes `--set NAME=VALUE`, more than once: `blender ... -P out/build.py -- --shot S1 --set weather=clear`
  (`--preview` without `--shot`, which builds every shot in a Blender of its own, passes it on). Programs outside Blender take the same flag anywhere on their
  line (`python3 out/simulate.py --set ice=thin`) and find the contract next to themselves.
- `C2V_SET='{"weather": "clear"}'` (a JSON object) is a convenience for a person at a shell. The harness never
  relies on it: `node/box.sh` starts tasks with an empty environment, so every command the harness writes carries
  `--set`.
- A `--set` that names a setting the contract does not have, or a value that is not among its `values`, ends the
  build at once with the reason. A variant that silently renders the film again is worse than none: when no build
  of any shot read any of the settings that were given another value (and none of them changes the data), the
  variant fails before the farm and names them.
- The report: `out/preview/build_report.json` has `settings`: `values` (all), `given` (those asked for),
  `unread` (declared, and no code of this build asked for them), `undeclared` (asked for by code, not in the
  contract). The build prints the same (`BUILD settings ...`), and a saved file carries the values as the scene
  property `c2v_settings`.
- A program that is not Blender (the data program) does `import settings` too: it finds `out/settings.py` beside
  itself, because the file is among the lock's files, and the contract next to it.
- A scene without the config key: the kit's `build.py` refuses `--set` as an unknown option, `build_report.json`
  has no `settings` entry, and a `settings.py` of the scene's own is an ordinary module of the scene.

What a setting may not do: move the camera, change its lens, shutter or focus, change the length of a shot, or
change the scene's data unless it says `"data": true`. `drivers/variant.py` checks each of these and refuses the variant.

### 2. The mesh view (`kit/meshview.py`)

    blender -b --disable-autoexec SHOT.blend --python-exit-code 1 -P meshview.py -- OUT.blend [SPEC]

The saved shot is opened and saved again under another name with every surface drawn as its mesh. Geometry,
camera and animation are not touched: every material keeps its slot and its displacement and gets one node group
in front of its output; the world becomes the ground colour. What the camera does is read before and after, frame
by frame (`kit/samecam.py`), and the file is not saved when anything differs. The file header lists every key of
SPEC; the ones a person reaches for:

- `style`: `lines` (the default: thin light lines on a dark ground, surfaces faintly shaded so that a form with
  few polygons still reads), `solid` (lit grey-blue surfaces with the mesh over them), `paper` (dark lines on a
  light ground).
- `accent`: name prefixes of objects and collections drawn in the accent colour. `drivers/variant.py` passes the
  `targets` of the shot's contract; `--accent A,B` gives a list, `--accent none` none.
- `blur`: `keep` (the default) or `off`. `dof`: `off` (the default: out of focus a line is a haze) or `keep`.
- `res`: another size of the same picture. Lines are as wide in the frame at every size (1 pixel of a 1920 wide
  frame, 2 at 3840).
- `samples`: 64 by default, which a line that moves during the exposure needs; 24 are enough with the blur off
  (`--samples N`).
- `post`: what becomes of the shot's compositor. `auto` (the default) keeps a lens distortion that lies on the path
  from the render to the one Composite output and nothing else; a compositor with more than one Composite output
  is refused (`--post off` or `--post keep` say what is meant). For a variant that gets the film's look after the
  farm the default is `off`: the lens comes from that pass, as the film's did.

Glass and water are drawn as lines only and show what is behind them where it is, not where the film shows it:
no refraction is traced, so what the film sees through a pane that bends light, a lens or water does not lie on
the film in this view (things on the glass and beside it do). Every object of the file with geometry is drawn,
also one that is hidden at the frame the file was saved at or is only the source of scattered copies, and a
surface without a material gets the plain one. Two check frames are rendered; a view whose check frame is black
or one tone is not admitted. Hair is drawn as a third of its strands,
darker towards the root. A volume is not drawn. Scattered copies are drawn like any mesh; where a mesh is so
dense in the frame that its lines would merge they are thinned in the shader, so a far forest is an even tone.
Far things fade towards the ground colour between `near` and `far`, taken from where things are in the frame.

**Why a wire shader and not Freestyle or Line Art.** The emission-only shader skips lighting calculations.
Resolution and sample count drive much of the render cost. Time a representative frame after loading the
scene. At 2.7 seconds per 4K frame, for example, allow about 45 GPU-minutes for 960 frames, or roughly
15 minutes on a four-GPU node with overhead. See "A long take at 4K" below for a slower example.

Freestyle and Line Art both compute their lines on the CPU from the whole view at every frame, so their
cost grows with the triangles in view where this one does not; both draw outlines and creases unless every edge
is marked; instanced scatter has to be made real for Line Art; and neither takes part in motion blur or lens
distortion, so their lines would not lie on the film's picture. The wire shader is the film's own render with
another surface: same camera, same shutter, same lens, pixel on pixel.

Its limit: Cycles draws the mesh it renders, which is triangles after every modifier. A quad shows its diagonal
and a subdivided surface shows its subdivided mesh.

### 3. `drivers/variant.py`

    python3 drivers/variant.py RUN NAME --view mesh [--style lines|solid|paper] [--accent A,B] [--blur off] [--dof keep]
                                            [--samples N] [--post auto|off|keep]
    python3 drivers/variant.py RUN NAME --set weather=clear [--set NAME=VALUE ...]
              both: [--frames A:B] [--shots S1,S2] [--res W H] [--look none] [--beside film|OTHER] [--layout pair|halves|wipe]
    python3 drivers/variant.py RUN NAME --beside film|OTHER [--layout ...] [--beside-width W]     (added to a variant that is there)
              to start it: [--submit] [--kind gpu4] [--minutes 120] [--pool POOL]
    python3 drivers/variant.py RUN NAME --plan ...     what would be built and rendered; nothing is written
    python3 drivers/variant.py RUN NAME --status       what is there and what is left

RUN is a scene run whose farm has rendered. `--frames A:B` counts the frames of the film from 1, both ends
included; `--shots` keeps whole shots. `--res` is another size of the same shape.

Nothing is written into the run's own folders. A variant is a small run of its own at `RUN/variants/NAME`, with
`drivers/variant.py` as its scheduler and its own pin (`release.sha256`). It holds:

| file | what |
|---|---|
| `ask.json` | what was asked, by whom |
| `plan.json` | what that means: shots, source files and digests, frames, the commands of the tasks, warnings |
| `q/ s/ tasks/ stage/ farm/` | the folders of a run; `farm/out/NNNN.png` are the frames with their receipts |
| `film/seq/`, `film/sound.wav`, `film/frames.json` | the frames in film order, the sound cut to them, which film frames they are |
| `sound/` | the variant's own mix (`ambience.wav`, `SOUND.json`, the tracks), when its settings change which tracks belong |
| `farm/exr/`, `farm/plain/`, `farm/look.json` | with the film's look: the scene-linear frames, the farm's own pictures, the record of the pass |
| `blocked.json` | the variant waits: why, and the ways on (`gate.py`) |
| `film_4k.mp4`, `film_1080.mp4` (or `film_<H>p.mp4`) | the masters, encoded and read back by `master.py` |
| `beside_<of>_<layout>.mp4`, `beside_<of>_<layout>_w<W>.mp4` | the side by side films (the second name for a width other than 1920) |
| `variant.json` | the record: what was made from what, digests, the checks, seconds per frame, GPU hours, notes |

**A view** (`--view mesh`) is made from the farm file of each shot (the file the film's frames were rendered
from): one code task a shot (`mk_<SID>`, one GPU) runs `meshview.py` in the sandbox with the film's folder
read-only. Its minutes are 25 and one more for every 40 frames the camera is compared over, and they count from
the moment a node starts it, not while it waits for one. The result is admitted only when its report says the
camera is the film's at every frame that is delivered, the source digest is the farm file's, the size and the
view are what was asked, and its check frames are neither black nor one tone.

**A setting** (`--set`) builds every shot again from the files its lock was built from (the seed of the lock
task), by the lock's own command with `--set` added and nothing else changed, and through the same finish when
the film's file was a finished one. Then `kit/samecam.py` compares the new file with the film's: the camera at
every frame that is delivered and at the moments of its exposure between frames (absolute tolerance 1e-6), with
its lens, sensor, shift, clipping and the picture's aspect, and every value the shot protects (`protect` of the
config, the contract and the fix or revision stage, as far as the scene scheduler itself keeps an entry;
`camera`, `shutter` and `focus` when nobody says otherwise), the frame range and the frame rate. A difference
fails the variant with the first differences in the message.

Nobody looks at a rebuilt shot before the farm, so it is admitted only as far as the film's own lock was. What
the film's build did and this one did not (the base, a region, a pass over the set, the shot's module) fails the
variant with the part and the reason the build gave (`build.py` reports such a failure and goes on, for an author
who then repairs it; a variant has none). Then everything the scene's own lock gate asks: the build report without
an error, the lock's check without errors, frames that are not black, a verdict on every technical rule, the data
rules; and every rule on the scene's data (`data_...`) that the film's lock passed must be passed again: one that
is gone or was not judged fails the variant. Any other rule the film's lock passed and this one fails
(`rules_lost`) is a note in `variant.json`. The record keeps the settings the build reported; a setting that was asked for and that no code of
a shot read is a note, and when that is true of every setting asked for in every shot the variant fails (see 1).
A variant at the film's own size is held to the scene's whole lock check as well (`evidence.lock` with the scene's
hand-over: the stills and, for a long take, its grid and its reel; the camera kind of the contract with its layer
or a pass after the farm; in a scene led by data the three data rules, the motion of the contract, and the
lock's own record of the data equal to the files it was built on and to the chosen version, file by file).
With `--res` the shot is built, timed and checked at the film's size, as the film's shots were, and
`samecam.py` saves it at the smaller size once it is the same shot; the file is saved again after the lock,
so the whole check above is not made for it.

**Data.** For a scene with `out/data` (`META.json` names its program):

- a setting that does not say `"data": true`: the shot is built on the film's own data files, and the data
  program is run with the setting in a copy of the lock's files without the data folder; both the files built on
  and the files the program wrote there must have the film's digests, file for file, or the variant fails (a
  program that ends well and writes nothing proves nothing: `wrote no data`). The files compared are everything
  that lies in `out/data` except `META.json` and `NOTES.md`: the two standard files and whatever a program wrote
  beside them. In a scene led by data the lock's files must still be the version the scene chose (every name of
  the stage record's `data.pin`);
- a setting that says `"data": true`: the task is given no data files; the program runs first and writes them
  anew in the task's own folder. The film's data is never written over. The record has both sets of digests.

**Other data and the film's numbers (`variant_derived`)**

> **Experimental in v0.2.1.** Leave `variant_derived` unset. Only the JSON boolean `true` enables the
> behavior below. The harness accepts it without a warning and silently ignores other values, including
> `"true"`, `1`, `"yes"` and `null`. See the [changelog](../CHANGELOG.md) and “The limit of one order” below.
In a scene led by data the build derives two kinds of value from the data (`kit/channels.py`, `bind_shot`): the
motion steps of every rendered thing that hangs on a bound channel are raised to what that channel's data needs
inside an exposure, and whatever hangs on a bound thing (a camera on a mount, the object the focus follows) is
where the data puts it. A variant on other data cannot have the film's numbers there, and without the key the
comparison above asks for them: such a variant fails (`object X takes part in the motion blur otherwise`,
`frame N: camera differs`) although nobody changed a protected value. With the key, and only for a variant whose
setting changes the data, `samecam.py` is given the two data folders (`data` in its SPEC) and holds the new file,
in exactly these values, to the kit's own derivation for the new file's own data:

1. motion steps of an object. A number is taken for the kit's only where the record of the kit's own writing
   says so: the build's own report beside the file (`out/preview/build_report.json`, the shot's `data.steps`: what
   `bind_shot` says it raised, and to what) names the object, and the file still has that number. That a number
   equals what some data needs proves nothing. With the two flags equal: where the kit wrote both numbers, the
   new one passes (it is what the new data needs); where the kit wrote the new one and not the film's, the film
   shows the author's own number, and the new one passes when that is lower (the kit raises, and only what is
   lower than the need); where the kit wrote the film's and not the new one, the new one passes when it is what
   the new data needs and lower than the film's; where the kit wrote neither, the number is the author's and must
   be the film's, as always. A file whose record is not there is refused. The flags are compared with the film's;
2. the place of the camera and of the object the focus follows, where every object from it up to the root hangs
   plainly (a parent of type object that is not a curve path; no constraint, switched on or not; no driver; no
   rigid body) and a bound channel drives something on that way: the own values of every object on the way (parent
   inverse, rotation mode, location, rotation, scale, delta transform; at every frame and every moment of the
   exposure, tolerance 1e-6 as always) are compared with the film's, each bound component as the name of its
   channel. A way that is not plain is compared as the world matrix, as always, and so fails where the data
   moves it; the refusal then says which object makes the way not plain and what to do. A lens or depth-of-field
   number that a channel is bound to is compared as that channel;
3. the new file must obey the three rules of the kit's lock with its own data (`channels.lock`: the bound curves
   are that data at every step, what rides still rides, the steps are at least what the data needs). Without
   them the comparison is never `same`, and the variant's record is not admitted;
4. a component that a channel leads is not compared with nothing. In each of the two files (the new one and the
   film's) it must be that file's data, and nothing else may write it:
   - one writer (`samecam.second_writers`, read from the file without playing it): every datablock of the file
     is searched for an F-curve (its action, its NLA strips) or a driver whose path, followed from that datablock
     and through pointers too (`data.lens` from the camera object, `camera.parent.location` from the scene, a
     constraint's target, a modifier's object, a custom pointer property), ends at a led component. The binding
     is the one curve of the component in its own datablock under its own path. Anything more is a second writer
     and is refused by name (the datablock, the path, the kind) whatever it writes, the same numbers too: which
     of two writers Blender takes differs from one load of a file to the next, so a reading can say "equal" while
     the renderer gets the other value. A constraint or a rigid body on a thing whose place a channel leads is
     refused the same way, switched on or not (for a led bone also an IK chain solved from a bone below it).
     Where it cannot be told what a writer writes (a path that cannot be followed, in or into a datablock that
     owns a led component; a driver there whose expression runs Python), that is a refusal too (`it cannot be
     told what ... writes`). Another value of a thing the data leads, of the camera, or of an object on the
     camera's or the focus target's way to the root may be written from its own datablock only: a curve or a
     driver of another datablock that reaches it is refused for the same reason (`is written from another
     datablock than its own`). What a led thing hangs on is no writer (the data is then its place on that
     parent): it is listed in the report (`derived.hang`);
   - as the file plays: at every frame that is compared, and at every moment within it at which anything of the
     two files is rendered, each led component is read from the evaluated file and must be the data at that time
     within the kit's own tolerance for a bound value (`channels.tolerance`, the lock's). A moment at which it is
     not is refused with the frame, the component, the two values and the writers found for it. The moments:
     Cycles reads an object with motion steps s at 2 ** s + 1 moments spread evenly over the exposure, the
     moments of fewer steps among those of more; so both files are read at the moments of the largest motion
     steps that any object of either file has whose motion blur is on (the camera and what is hidden from the
     render too), 129 moments a frame at the most, as the settings stand in the two files (a led file in
     which one of them is animated is refused: 7). A thing on a led carrier is rendered at its own moments, not
     at the camera's: what is off between the camera's moments changes the picture where such a thing has more
     steps than the camera (`frame 9.78125: Object "RIG_spin" is not carried as in the film's`). The camera's
     own row is read at the camera's own moments, as always. With led components the whole scene is stepped at
     every one of these moments, in both files (a writer can sit in any datablock), so the comparison costs
     frames x moments x what the scene costs to step (`derived.grid` in the report says how many moments; who
     pays it: the paragraph after this list). Measured on two shots of 48 frames whose things have 3 motion
     steps and whose cameras have 2 (the frame and 8 moments, where the camera's own moments are 4), read in
     one pass: 22 s against 4 s without the key, and 396 s against 31 s; the film's own shot of the heavier
     scene, 240 frames, compared with itself in one pass: 2,282 s against 39 s.
     The variant's task is given the minutes of the film's own lock and 15 more for the data program and the
     comparison (`MORE_MIN`). The comparison is told when its task ends and says by name where it does not
     fit (the task's time, below): it is never admitted short, and it is not cut without a sentence;
   - carried as in the film: the place of a led thing in the world cannot be the film's where the data differs,
     but everything in it that is not the data can. For every object or bone with a led place that both files
     have, at every frame that is compared and every one of those moments, its place as the file plays (with
     whatever moves what it hangs on: parents, constraints, drivers), taken on the next thing above it that data
     leads, or in the world where there is none, must be where the film's carrier puts this file's own values,
     within the kit's tolerance; and its own values that no channel leads (parent inverse, rotation mode,
     location, rotation, scale, delta transform) must be the film's. So a chain of led joints passes; a parent
     that no data leads and that stands as in the film passes and is listed (`derived.hang`), whatever object it
     is; one that the new file moves is refused with the frame, the thing, the two places and the first thing on
     its way whose own place differs (`frame 33: Object "RIG_spin" is not carried as in the film's: ...`). A
     thing hung under another led thing than in the film's is refused. What hangs on what a led thing hangs on
     is watched like the camera's way: a writer from another datablock is refused there too. A thing with a led
     place that one of the two files alone has is refused by name: nothing holds it to anything in the other;
5. the two contracts (`contracts.json` beside each file) lay the data on the file the same way, and this is read
   before anything of the files: the same channels by name, each with the same `kind`, `to`, `bone`, `path` and
   `index`; the same `program`, `rate`, `handle`, `no_noise` and `rides`; the same shots with the same frames,
   led by the data or not alike. Only the values in the two data folders may differ (and the text for people:
   `what`, `events`). A channel that one contract alone declares, in either direction, or one bound otherwise,
   is refused with the channel, the key and the side (`the two contracts: channel dip is declared by the
   film's contract only ...`), and the comparison ends there. Each file obeys its own contract; two files that
   obey different contracts are not one shot on other data. The comparison reads the two contracts itself, so
   this holds at any size a variant is made at; and the scheduler, which holds the contract beside a lock's
   file to the scene's own in its clock and its bindings only for a variant at the film's size (`changed data
   contract`), asks that of such a variant at every size;
6. both files are rendered by Cycles. The moments of 4 are those at which Cycles reads a thing; a led file that
   another renderer renders is refused with that renderer's name (`derived.engine`): at which moments it reads
   what the data leads is not known to the kit, and what cannot be told is never the same;
7. nothing in either file animates which moments of a frame Cycles reads. The moments of 4 are taken once, from
   the settings as they stand, and are one set for all frames; they follow from the length of the exposure, the
   motion blur switch and the position of the shutter of a scene, from the motion blur switch of a view layer,
   its vector pass and whether it is rendered, and from the motion steps, the motion blur switch and the
   deformation motion switch of every object (the camera's too); the shutter curve of a scene weighs them. A
   led file in which a curve of an action, a curve of an NLA strip or a driver of any datablock
   writes one of these (or a value of such a name by a path that cannot be followed to a thing of the file),
   switched on or not, whatever it holds or reads, is refused by name before a frame of either file is read
   (`cannot be told: in the file the length of the exposure of Scene "Scene" is written by a curve in the
   animation of Scene "Scene" (render.motion_blur_shutter): ...`; `derived.animated`), the new file and the
   film's alike, also when both do it the same way: Cycles may then read a frame at other moments than the ones
   the comparison reads. That is the price of the rule, and it is not small: a film that itself animates one of
   these values cannot have a variant admitted today, whatever the variant changes. None of the 24 delivered
   films does (their shot files were searched by this rule alone); in the verifier's two rigs every right pair
   that animates one of them alike in both files is refused by it: of the 29 right pairs of the one, 20 pass
   and 9 are refused (6 by this rule, 3 as before it); of the 48 right pairs of the other, 30 pass and 18 are
   refused (15 by this rule, by name; 3 are its void controls). Taking the
   moments frame by frame would turn this refusal into a reading; the kit does not do it. (Blender 4.5.17 lets nobody key or drive the motion blur switch of the render, time remapping, the
   frame step or the frame rate, and plays no curve made by hand under them; of these only the switch of the
   render is refused, because the moments follow from it. Rolling shutter is held at every frame as the file
   plays it, so it may be keyed, alike in both files: a keyed duration against a standing one is refused from
   the frame where the two part; a keyed TYPE has no row and is NOT VERIFIED.) A led file in which a view layer is rendered with its
   vector pass on and without motion blur (the switch of the render or the layer's own is off) is refused by
   name as well (`cannot be told: in the file the vector pass of view layer "ViewLayer" is rendered without
   motion blur: ...`; `derived.outside`): Cycles then reads the frame before and the frame after every frame,
   and the frame before the first and the one after the last are not among the frames that are compared;
8. what else says at which moments Cycles reads a frame, or how it weighs them, and is in no row of a frame, is
   the same plain value in both files: the motion blur switch of every view layer that is rendered (where it is
   off Cycles reads a frame at its own time alone) and its vector pass, which view layers are rendered, the one
   layer a render from the interface is held to, time remapping, the frame step, and, where the shutter is
   protected, the shutter curve as Cycles samples it (256 values, so its extension counts). A
   difference is refused by name before a frame is read (`the motion blur switch of view layer "ViewLayer" is
   not the same in the two files (true in the film's, false in the file): ...`; `derived.exposed`), on other
   data and on the film's, in a shot the data leads and in one it does not. Where a switch is off in both files
   the moments of 4 are read all the same: more than Cycles reads, never less. Where another object is the
   scene's camera in one of the files, or the camera is not among the scene's objects, its motion steps and its
   two switches are held to the other file's camera's by themselves (`the camera of the shot (CAM_S1 in the
   film's, CAM_B in the file) takes part in the motion blur otherwise ...`); a camera that changes inside the
   shot is refused as always. Without the key none of this is read.
9. Everything the data leads is in what the comparison plays. A file is played through ONE view layer: the one
   its window stood at when it was saved, which is what Blender hands a script of a file that it opens without
   an interface (shown by a file saved with its window at the second of two layers). A thing that this layer
   does not play (an object that only another layer holds and that nothing of this layer needs, a datablock
   that nothing of this layer uses) is moved by nothing there, and what is read of it is the value that stands
   in the file. A led file in which a channel leads such a thing cannot be told and is refused by name before a
   frame of either file is read, in the new file and in the film's (`cannot be told: in the file Object
   "RIG_dip", which channel dip leads, is not played by view layer "ViewLayer", the layer its window stood at
   when it was saved and through which the comparison plays it: ...`). Such a pair was refused before this rule
   as well, by rule 4 after every frame was read, in words that did not name the layer; a led thing whose data
   never changes may have read the same there and is refused now (no row shows that case). Stated limits: a
   thing that NO channel leads and that only another layer holds has its place compared in no layer, also
   where that layer is rendered; which layer Blender hands a script where the window names no layer of the
   scene is not shown by a run (by Blender's code: the first layer that is not rendered, or the first where all
   are). NOT VERIFIED: what carries a led thing held by another layer than the led thing; a layer that is not
   rendered being the one played. Without the key none of this is read.
10. What weighs a velocity is the same in both files. The velocity that Cycles blurs a thing along is not read
   (below), but the plain values that scale it are, with the same asking, at every frame that is compared and
   as a render is handed the file: of a volume that is blurred along a velocity grid its `velocity_scale` and
   `velocity_unit`; of a mesh sequence cache the modifier's `velocity_scale` and its cache file's
   `velocity_name` and `velocity_unit`. For a thing that both files have, a difference at any frame is refused
   by name with the first frame and the two values (`Object "PART_fogv": velocity_scale of its volume is not
   the same in the two files (1.0 in the film's, 0.5 in the file, at frame 1, the first of 12): ...`); a value
   that is keyed or driven is read as it plays, so alike in both files it is the same shot. A thing that one
   file alone has is named and not held, and a file whose motion blur is off is not asked. Not held: what
   else a cache file sets (its scale, its frame, what it reads), which changes the thing itself and not the
   weight of its velocity; a fluid domain's own velocity settings (NOT SHOWN by a render). Without the key
   none of this is read.

A refusal comes at the end of the variant's task: the comparison is its last command, after the data program, the
build, the shot's check and the reel. So a variant that is refused, also one that the two contracts refuse before
anything of the files is read, is refused after that work (about 3.5 minutes on a shot of 48 frames), not before.

What is not read on the data, said here and in the header of `kit/samecam.py` (none of these is a tolerance):
what a file does between two of those moments (Cycles reads nothing there either); what Cycles blurs along a
velocity it finds on a thing, and not by what the file plays at the moments of the exposure: an attribute named
`velocity` on a mesh, on a point cloud or on curves, or a velocity grid of a volume, on the thing's own data or
on what its node tree or its instancing hands a renderer. Each file is asked as a render is handed it, at every
frame that is compared, and every such thing is named for that file with the kind of data and the frames
(`derived.velocity`), beside every fluid domain and every cache of a file by its modifier; none of them is
refused, and a file whose motion blur is switched off or whose exposure has no length is not asked (the
variant's record names them too); frames outside the frames that are compared.

How the asking is done, and what it costs: a renderer of a few lines that renders nothing and walks what it is
handed is registered for the time of the asking and removed after it; the scene is rendered by it at the
smallest hundredth part of its size that Blender still renders (a picture of one pixel; sixteen each way where
the output is a movie), whole and not by its render border, without the compositor and the sequencer, into a
folder of its own that is removed (a file whose output is a movie: frame by frame, nothing written). What the
asking changes (the renderer, the three switches, the size, the output path, the frame range, the frame the file
stands at) is put back and read back, and a value that does not read as it did is an error, never a record; no
file is saved by it, and no byte on disk changes. Held against renders on Blender 4.5.17 (the branch's notes
name the runs): a thing is named exactly where a render shows the blur, but for these. Named with nothing to
see: a mesh whose own motion blur switch or deformation motion switch is off (the sentence says which switch; a
volume is blurred whatever its object's switch says); a volume with one or two of three grids of one number each
(`velocity_y` and `velocity_z` without `velocity_x`). Not named, and nothing to see: a velocity stored on
instances instead of on their geometry; curves that a mesh's node tree makes from the mesh (they reach a
renderer without attributes); a volume whose file names its grid otherwise than Blender looks for, or in other
letter case (`Velocity`); a cache of a file whose velocity the modifier scales by 0 or looks for under a name
the file does not have (the modifier is named all the same). For a volume the rule is stated as files are:
Blender finds the velocity grid of a volume anew whenever it loads the grids of its file, among the names
`velocity`, `vel` and `v`, as one grid of that name or as three grids of one number each whose names end in `x`,
`y`, `z`, in `.x`, `.y`, `.z` or in `_x`, `_y`, `_z` (`velocity_x`, `vel_x`, `vx`, `velocity.x` were each
rendered: blurred and named), so a name that was set for it by hand does not outlive the opening of the file (in
the session that set it Cycles blurs along that grid; in the file opened again it does not); the kit asks after
the grids are loaded, and names the grid Cycles blurs along in a file as it is opened, by the process that saved
it or by another. It costs 0.004 to 0.056 s a frame on 17 of the 24 delivered films, 0.14 and 0.31 s on two, and
1.0 to 1.2 s on the five of the heaviest scene: 4 to 5 minutes more for each of the two files of a shot of 240
frames. NOT VERIFIED for a velocity: curves that a node tree makes in any other way than that one; a velocity of
another type or domain than a vector on points; frames outside those compared; Python that runs with the file;
what a fluid domain hands a renderer (it is named by its modifier alone).

One line of the comparison has no row that fails when the line is broken, and is NOT VERIFIED by a test:
that a curve of another datablock under the same path text as a binding's is not taken for the binding (the
search for a second writer). No rig makes that case: a path is followed from the datablock that holds the
curve, and a binding's path is the led thing's own path from its own datablock, which names no pointer into
another datablock, so the same text followed from any other datablock ends at a thing of that other one.
That the place of a led thing is read from the file as it plays, and not from where the thing itself stands,
has a row of another kind: through the layer a file is played through, Blender writes the played place back
to the thing at every frame and every moment between two frames (the row shows it at three moments), so no
comparison of two files can tell the two readings apart; the row asks the kit through a second scene that
holds the thing and is played to another frame, which writes nothing back.

Who reads a file on its own data. One pass over such a file steps the whole scene at every frame and every one
of those moments, and ONE process makes it, frame after frame: what a file holds at a frame may hang on every
frame played before it (a value that a ring of drivers keeps, the state of a solver), in ways that no reading of
the file can list. Playing it shows what such a state does in the order it is played in, and in no other order
(the limit is said below). `derived.read` says by how many processes each file was read and why. Nothing deals
the frames out by itself, whatever the node has; there is no key for it.
`"parts": N` in the SPEC asks for N processes (tests and measurements; a scene's run sets none). Each loads the
file itself; the first reads the first share; every other plays the shot from its first frame as one pass plays
it, by the reading itself, keeps nothing of that, and then reads the last frame of the share before its own and
its own share. So every process stands, at the frame it shares with the one before it, where one pass stands
there, and the last of them does a whole pass: several processes are no faster than one. Their readings are
taken for one only if the two processes that read such a shared frame read it the same to the last bit (the row
of the frame, every led component, every place of rule 4, and where every object of the scene is in the world);
the report is then the report of one pass, bit for bit. Also where N are asked, a file is read in ONE pass when
- the search named a writer or something it cannot tell: what a load of such a file plays is not determined by
  the file, so one more load proves nothing about the first;
- the file holds a rigid body world, a cloth, soft body, fluid, dynamic paint or particle modifier (baked or
  not), a simulation zone in geometry nodes, or a driver that reads the value it writes: several loads of such
  a file would share a cache, or step a solver each on its own;
- a shared frame reads otherwise in the second process, which played the same frames before it: what the file
  plays is then not determined by the file, and the process that read the first share reads on, which is the
  one pass.
What was given up for this: the head before dealt the frames out to as many processes as the node had room for,
and every process but the first went straight to its own frames. A value that an early frame sets and a later
frame shows was lost that way: a wrong variant that one pass refuses was the same shot where three processes
read it (found by the verifier; the row of it is in the test). So every reading is now the reading of one
order, and a verdict no longer hangs on how many CPUs a node has. A play that only steps the scene and reads
nothing might bring part of the speed back; it is not built.

The limit of one order: the key is NOT READY for a file that keeps a state between frames. The comparison reads
a file in ONE order: the lock's rules go to the shot's first, middle and last frame and to the frames a ride is
measured at, and then every frame is played from the first on. The farm does not reach frames in that order. A
worker (`node/pworker.py`) keeps a shot's file open, takes chunks of frames (by default the first of them
spread over the shot) and goes to each frame by a jump. For a file whose state hangs on the frames evaluated
before (a value that is set once and kept, as a ring of drivers keeps it), the two differ, and the comparison
says `same` without a word that it did not see it. Shown by run (the branch's notes and the verifier's file
name the jobs):
- the latch (the row above): a thing is otherwise from frame 20 on WHERE a value was set at frame 3. One order
  from the first frame sees it and refuses; a process that goes straight to a later frame does not.
- its mirror: a thing is otherwise from frame 20 on UNLESS the value was set at frame 3. Played from the first
  frame the file is the film's at every frame, and the variant is called the same shot: in one pass and with
  three processes asked (the test's rig), and by the scheduler's own task (the verifier's run). A worker whose
  first chunk begins behind frame 3 renders frame 20 and the frames after it otherwise (in a copy of the test's
  rig made for the farm, at 256 x 144: about a third of the pixels of frame 20, none of frame 19); a worker
  that rendered frame 3 before renders them as played. So what a worker renders of such a file hangs on which
  chunks it took before. The worker is the base's, and no key is read there.
- a state that a LATE frame sets (the verifier's rig): the lock's rules have been to the last frame before the
  pass begins, so a file that comes unplayed is read with the state set, and is called the same shot where
  Blender itself, played from frame 1 to frame 20, shows it otherwise. On the scheduler's road this one was not
  made: the file the build leaves there already holds the state as it is loaded.
So `same` on the data says: read in this one order, the file plays as the film's. It does not say that the frame
a worker renders after a jump is that frame. Nothing in the kit tells a file that keeps such a state from one
that does not: the list above names solvers and a driver that reads the value it writes, and names neither a
ring of drivers nor anything else that holds a value. A comparison that read every frame in two orders (played
from the start, and after a jump) and refused a file in which the two differ would name it, at the price of
reading twice and of no variant at all for a film that keeps such a state. It is not built. No row of the test
pins the mirror as `same`.

The task's time. The comparison runs at the end of the variant's task, which has the minutes of the film's own
lock and 15 more (`MORE_MIN`); that is as it was. With the key on, the comparison is told where the end of its
task is written (`"until": "DEADLINE"` in the SPEC's `data`). The node writes that file into the work folder of
every task, with the key or without it, as it always did (the lock's own reel reads it); without the key the
SPEC has no `data`, names no such file, and the comparison opens none. From the third frame of every pass over a
file on, and after every frame, the comparison holds what it still has to read and to ask as a render, at what a
frame of the pass at hand has cost after its first, against the time that is left less 30 seconds; while the
film's file is read, the other file is counted with as many frames, and what was not measured yet counts as
nothing. Where that does not fit, the comparison is refused there by name, with the numbers (`cannot be told: the
comparison does not fit the time that its task has left. It is made over 240 frames at 9 moments each, in two
files. Still to do in this process: ...`). It is never made over fewer frames or moments instead, and it never
passes; a file that holds no time is refused too. Before the first frame the report already holds one sentence,
which says that the comparison had not ended: a task that is stopped at its end before the comparison (frames
that get slower after the last one counted, a node that others load) leaves that sentence, not a missing report.
`derived.clock` says the end that was read, when the comparison began, how long it took, what a frame cost and
how many frames were still to do. Where `parts` asks for several processes, this process counts its own share
only and waits for the others no longer than the task has time: a comparison whose other processes do not end
in time is refused by name as well, later than one pass would have said it.
Measured on the film's own shot of the heaviest scene, compared with itself (240 frames at 9 moments each, 25
led components; the branch's notes name the runs). In one pass, four such comparisons at a time on 32 CPUs:
3,731 s each, and `same`. That is what a scene's run does now; one such comparison alone on a node was not
measured on this head. On the head before, with the frames of each file dealt out to 7 processes on 60 CPUs that
each went straight to their own frames (given up, see above), it was 905 s: 6.0 s a frame read, and about 380 s
to ask the two files as a render at 0.8 s a frame, which one process does. There, told that its task ends 900 s
after it begins, the comparison was refused by name after 257 s, at the fourth frame asked of the film's file:
`Still to do in this process: 34 frames to read at 6.21 s each and 476 frames to ask as a render at 0.967 s
each, about 672 s in all; the task has 609 s left for it`. So this is a limit, stated with its numbers: in one
pass a shot of that scene needs about an hour of its task for the comparison, and where the task leaves less,
the variant is refused by name, not admitted and not cut. The minutes of the task do not follow the cost.

Everything else is compared with the film's as always, so a protected value changed by hand still fails; on the
data a frame's sentence names the first place where the two files differ (`frame 1: camera differs (its place, the
own values of the object 2 up its way to the root, location [0]: 0.0 against 0.001)`) instead of two matrices cut
short. The comparison's report (`derived`) and `variant.json` (`same_camera.derived`) name every object that
passed by 1 with its numbers (the film's, the variant's, what each data needs, what each record says the kit
wrote) and its channel, the channels, the rules, how the camera and the focus were read in each file, what 4
found in each file (`record`, `writers`, `off`, `played`: how many components and places at how many moments,
`hang`, `not_plain`), and what was compared of the carriers (`carried`: things, moments, moments that could not
be read, led things only one file has), what 5 found (`contracts`), the renderer of each file (`engine`), the
moments (`grid`: the largest motion steps of each file, the camera's, how many moments within a frame were read),
what is blurred along a velocity in each file (`velocity`), what 7 found in each file (`animated`, `outside`: nothing,
in a report that says `same`), what 8 read in each (`exposed`) and what 9 found in each (`unplayed`: nothing, in a
report that says `same`; `layer`: the view layer each file was played through), what 10 read in each
(`weighed`), what 11 knew of the task's time (`clock`) and by how many processes each file was read (`read`).
The variant's record is admitted only with
the record of both builds there, no writer, no moment off, the two contracts found the same, the plain values
of 8 found the same, no led thing in one file alone, Cycles in both files, nothing in either that animates
which moments Cycles reads, no led thing that the layer a file is played through does not play, and every led
component read and every carrier compared at every moment of the
largest motion steps of every frame. What stays refused with the key: an object whose own number of steps
lies between what the new data needs and what the film's data needs (the film shows the kit's number, not the
author's); a camera or focus target whose way to the root is not plain; a build whose report is not beside its
file. What the search does not read: Python that a file runs from a handler or a text (the kit opens every file
with `--disable-autoexec`, so such Python does not run in the kit's programs either), and a writer outside the
file's datablocks. A variant that leaves the data alone gets the plan and the comparison it had, byte for byte. A
variant that was planned before the key was set keeps its plan and fails as always; where the scene's config has
the key by then, the failure says so and what to do: ask for it under another name.

The program is started as the data lane starts it (`variant.DATA_PY`: one thread, the kit on the path, the folder
above `out/` as the place), because the same bytes need the same start.

**Sound.** The sound under a variant is the scene's track cut to its frames. Where the scene's sound was
delivered as tracks (`RUN/sound/SOUND.json` with `tracks`, the sound package) and a track belongs to a value of a
setting (`when`), a variant built with another value gets its own mix: `soundcheck.remix(RUN/sound,
RUN/variants/NAME/sound, {setting: value})` sums the tracks that belong to the variant's values with the film's
own gains and limiter, and that mix is cut to the frames. The record says so (`film.sound.mixed`: the tracks, the
values, the digests of the scene's files it was made from, the word of the sound check on it). Where nothing can
be mixed the sound is the film's and `mixed.why` says why: no track belongs to a setting, the install has no
`kit/soundcheck.py`, or the mix failed (then `notes` says in capitals that the sound is the film's). In a scene
whose sound is made after the picture (config sound "follow") a variant is cut only under the published mix that
the film's check found in the film (or under none where the scene may be silent), a mix that failed is no
reason to take the film's sound (the variant stops), and each of its masters goes through the peak policy of the
scene (`master_peak`), as the film's do. The tracks
themselves are never made again: for a setting that changes the scene's data the mix is of the tracks made for
the film's data, and the record says that too.

**The film's look.** A scene whose film got a look after its farm (config `film_look`, `lanework/lookfarm.py`) hands that
look to its variants: the variant's own config carries the look as an object and every `film_look_*` key of the
scene, its farm writes the scene-linear frames and leaves the lens layer of the shot file out as the film's farm
did, and the same pass lays the same look on them before the variant's film is cut, with the grain and the gate
weave of the scene's own frames (the seed is the scene's). A mesh view goes through the same pass, so its lines
are bent by the film's lens and lie on the film. A pass that fails does not deliver frames without the look: the
variant waits (`blocked.json`), and the pass can be tried again. `--look none` asks for the farm's own picture,
and the plan and the record say that it differs from the film by the look. A scene whose own film did not get its
look gives none to its variants, and says so. Where a shot of the film is filmed by a small camera (`camera_kind`),
the pass after the farm is that camera: it sets its exposure by the picture it is given. A variant made with a
setting is filmed by it again; a mesh view is not, because the camera would meter the mesh and not the film, so
it keeps the farm's own picture as with `--look none`, and its plan says so (the camera's bent lens is in the render
itself and stays; a lens layer of `film_look` on top of it is then not on the mesh view).

**Side by side** (`--beside film`, or the name of another variant of the run): `pair` is both whole pictures
next to each other, `halves` the left half of one and the right half of the other, `wipe` a border that travels
across the frame and back in eight seconds. The film's picture is the frame the film showed (`film/seq`, with
what was printed on it). Each picture is 1920 wide, or the variant's width when that is less, unless
`--beside-width` says otherwise; another width is another file. Beside another variant the side by side waits
for that variant's film. The sound is there once. It is encoded with ffmpeg on a node; no GPU is needed for a `--beside` added later (`--kind cpu`).

**How it is rendered.** Any node that is given the folder makes it: the node's agent hosts the variant's
scheduler, runs its code tasks in the sandbox and renders its frames with the farm worker on every GPU it has.

- One batch job: `drivers/variant.py` prints the `sbatch` line and `--submit` runs it (`node/variant_job.sh`). `--kind` names
  a kind of node of `pool/supply.py` (`supply.KINDS`, read from `slurm.kinds` of the site file, `docs/SITE.md`); that
  kind gives the partitions, the resources and the most minutes. The default is `gpu4`: four GPUs and, as the
  site file's template writes it, 60 CPUs, 240 GB, the site's GPU partitions, at most 120 minutes.
  `--minutes` asks for less. A second job beside the first adds its GPUs; a `farm*` kind renders frames only and
  makes nothing alone.
- A pool: `--pool POOL` adds the folder to `POOL/runs.txt` and the pool's nodes make it between their other work.
- Frames per chunk: a chunk is about four minutes of one GPU, `clamp(round(240 / seconds per frame), 2, 24)`
  frames: 24 frames of a mesh view, 6 of a 40-second frame. There is no fixed number of frames per job: a job
  renders what its time allows.
- Preemption: submit the job again. Stages that are done are not repeated, but none is taken on trust: the files
  a recorded stage made must still be there with their digests, made from a scene that is still the scene; a
  frame that has its receipt is not rendered again (a picture that was written and has no receipt yet is); the
  queue of chunks is made in one step, so no frame is ever in two chunks; chunks a dead worker held go back into
  the queue; a code task lost with its node is asked again under a new name (`mk_S1r1`), twice at most.
- A frame that two GPUs refuse closes the farm and stops the variant with the reason; one refusal does not.
- The cost in `variant.json` (`farm.gpu_hours`) counts every frame that has a receipt, also one whose worker wrote
  no line of its own (`frames_without_record`).
- The job starts no model session: `node/variant_job.sh` sets `PILOT_FAKE=1`, and a variant asks for code tasks and
  frames only.

**What is refused before anything is written**: a run without a farm plan; a setting or value the contract does
not have; a scene that declares no settings; `--res` of another shape or with an odd side; a style or a number of
samples the view does not have; a shot taken over from a delivered scene (leave it out with `--shots`); a farm
file that is gone; a lock that was not started by `out/build.py`; data that is not the version the scene chose;
settings that change the data together with settings that must not; a second request under a name that was asked
for otherwise; `--beside film` for a run that cut no film; a job that could not do what is left.

**A variant belongs to the film it was made from.** `plan.json` keeps under `inputs` what of the scene the
variant stands on (the farm's files of its shots, the order of the film, the contract, the protections, the
chosen data, the look, the keys of the config it reads). When any of it changes, the variant is `stale`: it is
not continued, not handed out as done, and nothing stands beside it. `redo.py` takes `RUN/variants` into the
redo's folder with the farm and the film they were made from. A variant whose own files were exchanged is
`broken`. A scheduler that finds either, or a look pass that failed, stops and waits (`blocked.json`, with the
ways on; `gate.py RUN/variants/NAME --resume` after a repair) and does not fail. `--status` says `to be made`,
`done`, `failed: ...`, `stale: ...`, `waiting: ...` or `broken: ...`; a request for a variant that is none of the
first two ends with exit status 1 and starts nothing. A variant that failed stays failed: ask for it under
another name (there is no `--again`).

**A long take at 4K.** A 960-frame mesh view at 3840 × 2160 needs one `mk` task and 40 chunks of 24 frames.
The task checks the camera at every frame and has a 49-minute limit from its start on a node. GPUs on nodes
that share the folder can render chunks in parallel. If a job ends early, the next job uses the existing
frame receipts to resume.

For example, at about four seconds per frame with 64 samples and motion blur, budget roughly 70 GPU-minutes
including overhead. That works out to about 18 minutes of rendering in a `gpu4` job (the default `--kind`)
or 9 minutes in a `gpu8` job or two concurrent `gpu4` jobs. Use `--submit` again to add the second job.
Allow around 25 minutes from the start of one `gpu4` job, including setup and encoding. These are estimates.

A run that rendered only chosen frames (`farm_frames`) has no film and no moment of its sound that belongs to
those frames: its variants are made of the same frames, one after the other, silent, and say so in `warnings`.
When the install is not the one the scene was pinned with, the plan and the record say so (`same_install`):
the shots are then built by other programs than the film's.

Use even dimensions for both sides of `--res`. For scenes with data, request data-changing settings
separately from changes that must preserve the data. A setting requested at its default grants no exemption.
For a comparison with another variant, make that variant first. Use a single width for each layout and
counterpart. On a changed source run, make a fresh request under another name.

### 4. Variants a scene asks for itself

    "variants": [["mesh", "--view", "mesh", "--beside", "film"], "clear --set weather=clear --res 1920 1080"]

After `7-film` the scheduler makes each folder and adds it to `runs.txt` of the pool the scene runs in. An entry
that cannot be made is a line in the scene's log (`variant ... LEFT OUT: why`) and the others go on. The scene
has ended well before any of it and its records do not wait for the variants. A scene outside a pool gets the
`sbatch` line in its log.

### 5. What it does not do

- The sound program is not run again: a variant's own sound is another mix of the tracks the film has (see
  Sound). A setting whose value needs a track the scene never made has none, and a setting that changes the data
  keeps the tracks of the film's data.
- The look pass of a variant is one CPU task, as the film's is.
- A variant that failed is not made again under its name (no `--again`).
- A scene taken over from a delivered one (`adopt`) has no files to build its shots from.
- A finish that was made in more than one step after the lock is refused (`made in more steps than this program
  repeats`); a lock and one finish are repeated.
- The mesh view shows triangles (see above), and a material that hides its surface by nodes this program does
  not know is drawn as a surface: `clear`, `hide` and `solid` in SPEC name materials by hand.
