# Proof: evidence that the motion comes from the data, and that the data is physics

A scene may be led by data: a program (`out/simulate.py`) integrates something with a fixed step and writes
`out/data/`, and the things in the picture are keyed from those numbers. Three questions are then fair, and this
package answers each with something that can be shown:

| question | answer | where |
|---|---|---|
| Is the program a simulation, or a filter over noise? | test routines that run the program again with something changed | `kit/proofs.py`, card `kit/cards/proof.md` |
| Does the picture move as the data says? | the shift of the rendered frames, measured, against the shift the data predicts through the camera | `kit/proofs.py frames`, `kit/prooftrack.py` |
| Can a viewer see it? | a film of the curves, with the present moment marked, beside the picture | `kit/telemetry.py film` |

Nothing here knows what the scene is about. It works the same for a crane that lowers a load, a pinball run, a
pendulum clock, a boat at a quay.

## The proof run of a run

    tools/job.sh tools/proofrun_job.sh RUN                 # a finished run, or one whose shots are locked
    python3 drivers/proofrun.py RUN [--shot S1] [--no-program] [--no-picture] [--no-telemetry] [--burst N] [--out DIR] [--other-release]

One CPU job, no GPU, no model session; a few minutes. Do not run it on a login node. It writes `RUN/proof/`:

| file | what |
|---|---|
| `PROOF.md` | the report: one line per test, then each test with its sentence, its table and its plot |
| `proof.json` | every table as numbers and hashes of the data files and program |
| `proof/*.png` | the plots |
| `telemetry_<SHOT>/telemetry.mp4` | the telemetry film of the shot |
| `telemetry_<SHOT>/beside.mp4` | the run's film of that shot with the telemetry under it (or right of it) and the film's sound |
| `track_<SHOT>.json` | where the data, and where the saved file, put the regions of the frame at each frame |
| `state.json`, `done.json`, `proof.log` | the summary, and what the task printed |

What it does, in this order; a part that cannot run says why and the others go on:

1. **Which bytes.** The SHA-256 of `data/channels.npz`, `data/events.jsonl`, `data/META.json` and the program, as
   read from `RUN/set/`, and of every other file the pin names (what another package keeps beside the data), against
   the map the run pinned: the key `pin` of `RUN/data/choice.json`, or of `data` in the record of stage 2 (never a
   candidate's map). All four names must be pinned and be those bytes: a pin of a part, other bytes or a missing
   file are "not as expected", and everything after speaks of the bytes that were read.
2. **What the locks said**: `data_match_ok`, `data_noise_ok`, `data_sampling_ok` of the `check/check.json` of every
   led shot, each of which must be the literal `true`, and the lock's own pin (`data.pin`), which must be the run's.
3. **The program, twice**, the way the scene runs it: through the data lane's own function where the kit has it
   (`kit/channels.py run_program`: twice, each time from the folder above `out/`, the kit on its path, one thread;
   the same bytes both times), in a copy of the program's folder without its data (its neighbours of any kind, a
   module in a sub-folder, the scene's contract; no scene files or pictures); in a kit without the lane, the
   same by this package's own two runs. Then the data the film was made from against it: the same clock (rate,
   start), the same channels, the same events. Data marked `provisional` is reported and not judged.
4. **The tests of the program**: the places in its text that are named like a source of chance, with their lines (a
   report that says what it read: one file, by names; what it imports is not read, and a generator reached
   another way, a hash or a table does not show), two runs through `make()`, the step rates (the rate the data was made at is always among
   them and needs a finer one to stand against), and whatever the program declares in `PROOF`. The step rates are
   judged by how the difference from the finest run behaves, not by its share of the channel's range alone: a curve
   `converges` when the difference is within 2 % (rms) of the range and its fast part (what is faster than about a
   second) either shrinks with the step as the error of an integration does, or is under 5 % of the channel's own
   fast part. `converging` (it shrinks, but is more than 2 %) and `differs at moments` (a switch or a contact that
   falls a step earlier or later) are reports. A difference that neither shrinks nor is small (`statistics only`,
   `depends on the step`) is held against the program: numbers drawn at every step and added to a channel after
   the dynamics read so, however far the channel travels. What it cannot see: a draw under 5 % of the channel's
   own fast motion, and anything a program does the same way at every rate.
5. **The ranges the contract states** (`proof.ranges`).
6. **The camera against the data** and **the picture against the data**, for each shot the data leads: the camera
   of the saved file against the camera the data alone gives (exact, no picture), then the rendered frames.
7. **The telemetry film** of each such shot.

A test is "as expected" (a stated expectation was met), "not as expected", "did not run" (the evidence is missing:
a program that raises or cannot be driven, a led shot without a saved file or without frames, data that cannot be
read; it counts against the run like a failed expectation), "not checked" (the picture of a shot whose lens bends
lines), "NO VERDICT" (a check that owes a verdict could not
give one: the picture of a shot the data moves, with too little confirmed; what it was to show is then not shown,
and `state.json` and `proof.json` name it under `open`) or "a report" (nothing was stated: a reader judges).
What was left out on request (`--no-program` ...) is named at the head of the report. The exit code is 0 when the
report was written, whatever it says: read `ok`, `failed` and `open` of `state.json`, not the exit code.

The program of a run was written by a session, so the job runs it in the sandbox every task runs in (`node/box.sh`),
with the run read-only. `--no-box` runs it as it is. The work is done in a scratch folder of its own inside the
output folder; nothing else there is touched, except what an earlier proof published there (its report, plots,
tracks and telemetry films), which the new report replaces. A run that pinned its release is proven with that
install: another one is refused (exit 2) unless `--other-release` is given, and then the report says so.

## The picture against the data

    python3 kit/proofs.py frames RUN_OR_FOLDER --shot S1 [--channel cam] [--box x0,y0,x1,y1] [--out DIR] [--burst N]

For regions of the frame (the shot's `targets` of the contract and a 4 x 3 grid, or the boxes given) two paths on
the screen are computed in Blender, without rendering: `file`, the saved shot as it is, and `data`, the same shot
with every action and NLA track taken off and only the bound channels set, from the data folder, at each frame's
moment on the scene's clock. The rendered frames give a third: the shift of each region from one frame to the
next, by phase correlation (numpy). Both are compared on both axes, with the mean step taken out, at the frames'
own moments and at the data's own size: `agreement` is 2 a.b / (a.a + b.b), which is 1 only for the same motion, of
the same size, at the same time. The best lag and the size at it are given beside it; they excuse nothing. Per
region, the first that applies:

| verdict | means |
|---|---|
| nothing to compare | neither path moves here |
| moved, and not by the data | the `data` path does not move here and the picture agrees with the `file` path: a camera or a thing that no channel leads moves it. A report: the data claims nothing there, and this proof says nothing for that motion |
| moved by something else (not as expected) | the `file` path is not the `data` path (they differ by a tenth of the data's own motion or more: the column "the file adds"), or the picture agrees with the file and not with the data: something that is not a bound channel moves this region. A tremble keyed on top of the data shows this way however small it is against the data; so does a curve with a noise modifier or anything animated by hand in the region |
| the data's motion at another time (not as expected) | the picture agrees with the data once it is moved by half a frame or more, and clearly better than where it is |
| the data's motion at another size (not as expected) | the same motion (correlation 0.9 or more) but 0.9 times the data's size or less, or 1.1 times or more |
| goes with the data | agreement of 0.9 or more at the data's size. No more is said by a picture: alike in time and size, to within what the measurement holds |
| follows in part | less than that, and a correlation of 0.5 or more once the best lag and size are allowed: things cross the region, it turns, or the picture carries a motion that neither path gives. Not confirmed |
| does not follow | none of these: no evidence either way |

A shot is "not as expected" when one region is; "as expected" when at least half of the regions that the data
moves go with it; otherwise it has NO VERDICT: the sentence says that too little could be confirmed, and the
report's first table and the summary line name the shot. A motion that neither path gives (something outside the
file's objects, a shift in the compositor for one) is seen only as lost agreement: from about half of the data's
own motion a region no longer follows; below that it cannot be told from the tracker's own error. Every
frame of the shot is read (a finished run: all the farm's frames, each held to its receipt and to the digest of
the saved file the plan names); where fewer are read (a burst, a reel that was cut short) the sentence names the
frames and says SAMPLED. The thresholds above were calibrated on a test scene and synthetic frames.
Check their suitability for your production footage before relying on the verdict.

**The camera by itself.** Between the saved file and the data nothing has to be measured: `kit/prooftrack.py`
follows 25 points that stand still far away, and the camera's place, once as the file has them and once as the
bound channels alone give them (`camera` in the track). `proofs.camera_alone(track)` compares their steps from
frame to frame. What the file has beyond the data and that is faster than a move (a steady move beside the data
is taken out: the nearer of a running median and a local parabola over about a second) may be 2 % of the data's
own fast motion, or 0.00002 of the frame's width, 0.1 mm of place and 0.00002 rad of turning (the row of the
camera's turn; `CAM_FLOOR`). More, and the report's row "The camera
against the data: S1" reads "not as expected" (THE CAMERA IS MOVED BY SOMETHING THAT IS NOT THE DATA, with how
many times what may be) and the picture's row with it, whatever the regions say; where the contract's
`data.no_noise` is `"bound"` or false the camera is free and the same finding is a report. A camera that the file
moves steadily beside the data (a pan, a travel) and without a tremble is a report as well: not the data alone,
and for a reader to judge. This is the part that
excludes a tremble keyed by hand, a swing made larger and a camera a frame early or late in the file; it compares
the file with the data. Between the file and the rendered picture only the regions stand: "goes with the data".

A pane the camera carries (`c2v_before_lens`) and clear glass (a window) are looked through, not at, and the
track's notes name them. A lens that bends lines (a panoramic camera, the small camera of `camera_kind`) is not
projected here: the track says `lens: bent`, the picture's row reads "not checked", and the camera's row stands
alone (both of its paths go through the same plain projection, so the ratio to what may be stays right).

Only frames that follow each other are compared. A finished run has the farm's frames. A locked run has none. A
lock's reel is read when it holds every frame and its record names the SHA-256 of each (`check/reel.json` with
`every` 1 and `sha256`; a frame that is missing or is not those bytes is left out, and that is said); pictures a lock
made before a later finish of the shot are not used for the finished file; a reel of every 4th frame cannot
show a movement that turns several times a second, so it is never used: a burst of `--burst` frames (default 48)
is rendered for the check, 640 wide, 16 samples, on the CPU, where the bound channels move most. With motion blur
whose shutter opens on the frame, the middle of the exposure is compared.

Limits: a region is followed as a rigid thing (a mesh bent by bones is followed by its object's placement); a
panoramic camera is projected as a plain one; a region where things move against each other reads "in part". The
mean shift of a region is taken out before the comparison, so a steady camera move beside the data changes
nothing; a move that speeds up and slows down, keyed by hand, is motion the data does not give: in a region the data
also moves it reads "moved by something else", whether it is a camera or one thing in the region. The check cannot
tell a tremble added on purpose from a thing that is rightly animated by hand: it names the region and what is in it.

### As exposed (`"proof_picture": "exposed"`; off unless a run's config asks)

The row above has one way to look (the shift of a box that stands in the frame, by phase correlation) and judges
with it what that way cannot measure. Four defects follow from this, each shown on delivered films and on made
samples: it predicts the place at one moment of a frame where the picture is the mean over the open shutter (a
tremble of 20 Hz at a shutter of 0.5 shows at 0.74 to 0.80 of its size, outside `GAIN` by construction); its reader
leaves an eighth of a move under a quarter pixel unread and lets a faint pattern that stands on the screen (a
renderer with a fixed seed) pull the answer to zero, so an honest film reads 0.6 to 0.8 and is called "another
size"; a thing that travels leaves its box, so no fast thing is ever confirmed, and the shot passes or fails on
the regions around it; and a camera move that no channel gives is "moved by something else" wherever the data also
moves a little, although the camera's own row calls the same move a report. With the key set the row is made by
`picture_exposed()` from a track made with `prooftrack.py --exposed`. No limit of the row above is changed (`SAME`,
`GAIN`, `LATE`, `ADDED`, `FOLLOWS`, `PARTLY`, the floor of 0.02 px).

**A guard, not a judge: with this key alone no led shot earns a pass from this row.** The row fails a shot (a
region, a named thing or the camera is not as expected) or leaves it without a verdict, and says what it read. It
never says "as expected". Its readings are steps, from one frame to the next, along the path the data gives a
thing, and three things are not in them: where the thing is (a thing that stands a fixed way off its place in
every picture has the same steps), which body is on that path, and which part of the thing's motion comes when
(below: "Which body", "A thing that something else carries", "The parts of a thing's motion", "What is not cured
in these counts"). So a named
thing whose readings all lie inside their limits reads "cannot be told: goes with the data's path, step by step"
(`reads_inside`, `follows_path`) and is owed its places in the render itself (`needs`). A pass for the object and thus for the shot requires the separate render check
(`proof_truth`, “The render against the data”). Leave that experimental check disabled in v0.2.0.
On its own, this row can flag problems and leaves a correct shot without a verdict.

What a run does with a shot this row leaves without a verdict (what the plain row's NO VERDICT has always done;
nothing waits for the proof and nothing fails because of it):

| where | what happens |
|---|---|
| `kit/proofs.py` `picture_exposed()` | the test's `ok` is false or none, never true; `open` is true where it is none; `owed` lists every thing the contract names and the data moves, each with `why` and `needs` |
| `kit/proofs.py` `report()` | the first table of `PROOF.md` reads "NO VERDICT" for "The picture against the data: SHOT", and `proof.json` names the test under `open`; the report's own `ok` stays true unless another test failed |
| `drivers/proofrun.py` `_note()`, from `collect()`, which `sched.py` calls once after stage `7-film` and which never waits | `RUN/proof/state.json` has `state: done`, `ok`, `failed`, and `open` with the tests that were owed a verdict |
| `drivers/proofrun.py` `said()` | the sentence "the proof that was asked for gave no verdict on N of its M tests", with the tests' names |
| `filmwork/deliver.py` `told()`, `last()` | the sentence is in `RUN/film/delivery.json` under `lacks.proof`, and the scene's last line reads "THIS SCENE LACKS 1 THING IT WAS ASKED TO CARRY: (1) the proof that was asked for gave no verdict on ...". The film is delivered and the scene's exit code is what it was |

So with `"proof": true` and `"proof_picture": "exposed"` and no render channel, every scene with a shot the data
leads ends with that line, right film or not, unless the row failed the shot (then the line reads "the proof that
was asked for did not come out as expected", with the tests that failed).

**What is predicted.** The data's things seen through the camera of the saved file, as the exposure averages them:
every place is the mean over the shutter's window (its length, position and curve read from the file) at the
moments at which the renderer reads the thing and the camera (2 ** motion_steps + 1, straight pieces between; a
thing without motion blur at the frame's own moment). So a camera move that no channel gives is IN the prediction.
Whether the camera may move as it does is one question with one answer, the camera's own row (below, "The
camera's own row, in three cases"). The track says whether the camera rides the data (`camera_rides`: the
contract's `rides`, or a bound parent); the lock holds a riding camera to its place. What the file adds to the
THINGS (the file's path less the data's through the same camera) is held to `ADDED` as before: "moved by something
else".

**Where it looks.** Rays meet only what the picture shows: a thing hidden from the render, one the camera's rays
do not see, a holdout and a mesh that carries only a volume are passed (the viewport's switches are brought to the
render's for the tracker's process, nothing is saved), and so is a face whose own material is clear, whatever the
other materials of its mesh are. A point on an instance of a collection rides what places
the instance. A surface whose material MIXES a see-through shader in (a mix or a sum of shaders with a transparent,
glass or refraction part; a transmission or an alpha that is linked or lies between none and all) may show what is
behind it, and the file does not say how much of the picture is the surface: a ray stops on it as before, and the
point is marked (`veiled`); every region carries how many of its points show themselves for sure (`sure`:
`points`, `sure`, and the names of the veiled things). A thing the contract names (`targets`, `part`) that is smaller than a quarter of the frame is read
in a window that travels with the middle of its box and has its outline (13 x 13 rays, frame by frame; `seen` is
the share of its disc that nothing stands before: a frame with under half of the most is not used). The other
regions stand as before; each carries `spread`, how unlike its points are predicted to move.

**What it reads with.** `shift2()`: phase correlation repeated until it stands, then least squares on the gradients
of both pictures after a blur of 1.5 px, with gain and offset of brightness and Tukey's weights. It reads 1.000 of
a known move from 0.02 px up and stays within a few per cent with a faint still pattern; `shift()` is not touched.

**The file against the data comes first, and no picture reading replaces it.** Wherever the track has both paths
(the points of a region, the middle of a thing, the points on its surface), the saved file is held to the data
through the same camera, exactly and without any picture (`_exact()`): the file moves it at another time (`LATE`,
by `_lag()`), at another size (`GAIN`, where the steps are the same motion: `SAME`), puts it off the data's place
by `ADDED` of how far the data moves it about its mean place (and by the floor of 0.02 px), or adds steps the
data does not have (`ADDED` of the data's steps, as before). For motion above the 0.02 px floor
(`led`), these discrepancies produce “moved by something else”. The `exact` field explains the
discrepancy even when the picture appears correct.

If the data holds an object still and the file moves it, `exact` still records the comparison. The
row reports “moved, and not by the data” when the picture follows the file, or “does not follow”
or “nothing to compare” otherwise. This adds no failure to the shot. Even a named object in
this case stays out of `owed`. See “What this does not do” below.

A file that is
late in a part of the shot only is on time over the whole of it: where the whole shot says nothing, every
stretch of about a second is asked the same, one after the other a step on (both sides are exact, so many trials
find nothing that is not there). Only the frames in which the file or the data puts the place in the picture
count for these three (a thing as far out as it reaches): what neither puts in the picture is not the picture's
to be held against the data.

**Where it is, in the file (`"proof_place": true`; off unless a run's config asks; read only as exposed).** A
thing that stands a fixed way beside its path moves as the data says and is not where the data says, and `ADDED`
of a long travel is many px: the limit above does not tell it, and the row says nothing of where a thing is. With
this key the middle of a thing the contract names is held to more in the saved file: to the data's PATH, from
the floor alone. The check requires a named object with its own tracking window. The window radius
can be at most a quarter of the shorter frame dimension. Larger objects tracked as regions still use
`ADDED`. Their `beside_path` is `null`, the only indication that this check did not apply. An object
held still by the data cannot fail this check either. Inside `ADDED`, the check compares the center
of the object in the file against the path
the data gives it, frame by frame (`_off_path()`; both sides exact, no picture is read): beside it by 0.02 px or
more (root mean square over the frames that have the frame before and the frame after, six of them at least) is
"moved by something else": "the file puts it N px beside the path the data gives it". Two things are apart, so
that no file inside the row's other limits fails by this one: a lag inside `LATE` (each place is held to the
piece of the path half a frame to either side of its own frame, by straight pieces), and what the path may bend
between two frames (an eighth of the largest change of its step about that frame: how far a path of that bend
leaves the straight piece). The three numbers are the row's own floor, the row's own `LATE` and that eighth,
which is geometry; none was chosen on a film. What it leaves unsaid: a thing ahead of or behind its place ALONG
its path by less than `LATE` of its step, and, on a path that bends, a thing beside it by less than that
eighth. Regions that are not a named thing, the points on a thing's surface and a thing's own steps are held as
before. The row then has `beside_path` (what was measured, px, root mean square), `beside_path_most` (the most
in one frame) and `beside_path_frames` (the frames it is known in), null where nothing was measured, and the
result `on_path`. **It is a verdict the row did not have, which is why it has its own key:** a file that puts a
named thing a fixed way beside its path read "cannot be told" (no verdict, the thing owed) and fails with it. It
passes nothing. Without the key no line of it runs, and the result is the one `"proof_picture": "exposed"`
alone gives, key for key.

**A thing's own motion: the camera held still.** Where a camera travels, what it adds to every step of a thing is
the same in the file and in the data, and it can be several times the thing's own step. The limits above are
shares of the steps in the picture, so a thing whose own channel comes a frame late under such a camera lies
inside every one of them (on bench units made for this: a thing that steps 5.9 px a frame by itself and 14.4 px
by the camera's travel, its own channel one frame late in the file: the file adds 0.40 px a step where the limit
is 1.41, its steps read 0.03 frames late, and the row passed it; the plain row has the same limits and does not
fail it either). The tracker therefore also writes every step with the camera held still (`still_cam`: a place
less where the thing of the frame before is seen through the camera of THIS frame, every moment of the exposure
with the same moment of the frame before; for the file, for the data, and for the data through the camera of the
file), and `_exact_own()` holds the file's own steps to the data's own steps through the same camera: at another
time (`LATE`), at another size (`GAIN`, where they are the same motion: `SAME`), steps the data does not have
(`ADDED` of how much the data changes the thing's own step), and its place off the data's by `ADDED` of how far
the data moves the thing by its own steps about its mean place (the sum of them; the gap itself is the one read
above, through one camera). Every limit and the floor of 0.02 px are the row's own: only the camera's part leaves
what they are a share of. What it finds is "moved by something else", and the row's `exact` says "the camera held
still" with it. The rules above stay beside it (nothing that failed passes); under a camera that stands the two
read the same. Where the data does not change a thing's own steps (under the floor with the camera held still:
the row's `own_moves` is false) no limit is a share of nothing: nothing more is held, and a named thing whose
readings lie inside their limits reads "cannot be told: the data does not move it by itself here" (the picture goes with the camera's
travel, and that says nothing of the thing; `follows_path` says the path was read). A track without `still_cam`
(an older one; a lens that bends lines without `proof_lens`) is judged as before.

**The readings must hold for the thing's own motion as well.** The readings of a named thing (its lag, its size,
its place) are shares of the steps in the picture too, so under a camera that travels a picture in which the
thing's own steps come a frame late reads on time (a made film: one moved thing, a camera at 6 px a frame, the
thing half a px a frame by itself, the file right, the frames those of a film with the thing's own steps a frame
late: steps 0.02 frames late known to 0.11, 0.70 px off its path known to 3.2 where the limit was 6.5: inside
every limit).
Where the camera's part of a thing's steps (the predicted step less the data's own step) is over the floor, the
same three readings are therefore taken with the camera's part taken out of both sides (`_own_earned()`): the
own lag must lie inside `LATE` with its band; the own size inside `GAIN` with its band (three standard errors and
what the reader may miss of every step alike, which is a share of the step in the picture and so that many times
more of the own step); the place, with the drift and the band it has, inside `ADDED` of how far the data moves
the thing by its OWN steps about its mean place. What is not inside reads "cannot be told: goes with the data in
the picture, the camera's travel included; ... its own motion is not told", with each reading and its limit (the
row's `own_read`), and `needs` asks for more of its own motion in the picture. This never makes a failure: no
right film fails by it. Under a camera whose travel is many times the thing's own motion the own readings are
known too coarsely (the right twin of the film above moves 2.4 px about its place by itself: `ADDED` of that is a
quarter of a pixel, and it reads "its own motion is not told"); with a thing that moves a hundred px by itself
under a camera at twice its step the right film reads inside (`reads_inside`). The failing half (an own reading
beyond its limit together with its band is "not as expected") is not built.

**Which body.** The readings of a named thing say that the picture goes along the path the data gives it. Where
the data moves other things in the shot as well (the track's `others`: the objects that bound channels move, and
those that a driver moves from a value the data leads, apart from the thing itself, what carries it and the
camera's own chain), another of them on this path would read the
same, and the row cannot tell which body it follows. A named thing whose readings lie inside their limits then
reads "goes with the data's path; which body is not read" (`which_body`, `follows_path`), owed with `needs`:
which body the picture shows on this path, body by body, from the render's own places (`proof_truth`). Telling
two bodies apart by their outlines is not built. What `others` does not count is said below ("What is not cured
in these counts").

**A thing that something else carries.** "The camera held still" takes the camera out of a thing's steps and
nothing else. Where the data moves a named thing through more than one owner of channels, one upon the other
(the thing itself and what carries it, or two things that carry it), the motion of what carries it stays in the
thing's own steps, and a part of it that comes late under a carrier that is on time lies inside every limit as a
share of the two together, as it did under a camera. Which of them is late is not read by this row. So a named
thing whose readings lie inside their limits and that is moved through more than one owner reads "goes with the
data's path; which of the things that move it is late is not read: the data moves it by A upon B" (`which_late`,
`follows_path`), owed with `needs`: its place against its carrier's, body by body, from the render's own places
(`proof_truth`). A thing moved through one owner (its own channel alone, or one carrier's alone) reads inside
(`reads_inside`) where its readings do, and that is no pass either (the guard, above). This never makes a
failure; it uses no number.
How "more than one owner, one upon the other" is read (the tracker, `moved_with()`; the track's `moved_by`, in
that order: the thing first, then what carries it): from the contract and the file alone, never from a name or a
kind of object. The contract's channels that are bound say what the data leads: each leads a property of an
object (that object owns the channel), of a part of an object (a bone, a modifier: that part owns it, so two
bones of one object are two owners), or of the data of objects (a mesh, its shape keys: every object that uses
that data is moved, and the data owns it). The thing's objects are the ones the contract's target names, as for
its region; what carries them is their chain of parents in the file. The owners that count for the thing are
those of its objects and of that chain, the camera's own chain apart; owners elsewhere in the shot are the
`others` of the paragraph before.
A driver counts as well, read from the file in the same way: a driver whose variable reads a value a channel
leads (wherever that value lives: a number of the scene belongs to no object), or the place of a thing the data
moves (the thing itself or what carries it, the camera's chain included), moves the object whose property, data
or shape keys it sets. There the driver is an owner of its own ("NAME: driver of PROPERTY"), and what it sets is
a led value in its turn, to the end of every chain of drivers. A driver that reads a number no channel leads, or
a property of the same name on another datablock, moves nothing in this count.

**The parts of a thing's motion.** One owner may hold several parts of a thing's motion: two channels on one
object (two values of its place; a place and a turn), or a channel and a driver. The track names them
(`moved_parts`, in the order of `moved_by`: every channel through which the data moves the thing or what carries
it, as "NAME: channel C", and every such driver, as "NAME: driver of PROPERTY from WHAT IT READS (channel C)",
each once). A small part that comes late beside a large part that is on time lies inside every limit as a share
of the two together, exactly as a late thing under a carrier does, and the row does not read the parts apart. So
a named thing whose readings lie inside their limits and that the data moves through two parts or more (and one
owner: more owners are said first) reads "goes with the data's path; which part of its motion is late is not
read: the data moves it through N parts (...)" (`which_part`, `follows_path`), owed its places in the render
itself (`needs`). With one part it reads inside (`reads_inside`). This never makes a failure; it uses no number.
Reading each part by itself (each held still in turn) is not built: a part of a tenth of a pixel a step is at
the reader's noise.

**A shape the data leads.** The tracker follows a thing by the placement of its objects (`body_of()`). Shape keys,
a modifier, a mesh held by the bones of another object change where a thing's surface is and move none of its
objects: on the data's side such a thing stands, whatever the data does to it. So the track also says, per named
region, what of the data changes the thing's SHAPE (`shaped_by`, the first eight, and `shaped_by_n`), read from the
file's structure alone and with no kind of thing looked for by name: a channel of the contract on its shape keys or
on its geometry (the object's data, where that is data that can hold shape keys), as "NAME: channel C, on its shape
keys KEYS"; a channel on a number of one of its modifiers ("NAME: channel C, a number of its modifier M"); a driver
that reads a value the data leads (to the end of every chain, as for owners) and sets its shape keys, its geometry
or a number of a modifier ("NAME: driver of PROPERTY from WHAT IT READS"); and a modifier of one of its objects that
reads another object the data moves, itself or through what carries it (the modifier's own pointers to objects and
the objects among the inputs it was handed: "NAME: its modifier M reads OTHER, which the data moves").
A named thing with one such entry or more that the data does not move by where its object is (the row is not led;
or, under a camera that travels, it is led and its own steps with the camera held still are none: `own_moves`
False) is `shape_led`. Where its row has no verdict it reads "cannot be told: the data leads N things that change
its shape (...) and does not move where its object is; this proof follows a thing by the placement of its object
alone, so how the data moves this thing is not read here (whether its shape moves in this shot is not measured)",
and after that "of its object this row reads: ..." with what the row said before (`object_reads`; left out where
that was "nothing to compare"). It is owed its places in the render itself and nothing else (`needs`), it counts
among the things the contract names and the data moves, and it is in `owed` with `shape_led` and `shaped_by`. The
shot's sentence then says that the data moves the picture in so many regions "by where things are, and leads the
shape of N things the contract names whose objects it does not move by itself", and NO VERDICT is said with the
things owed also where the data moves no region at all. Nothing is measured, and this makes no verdict: a row with no verdict stays
so, a row that fails stays word for word and carries the flag only (but for the three failures withheld, below), and
the result has `shape_led` (how many) only where there is such a thing. Only
this file reads `owed`; `ok`, `open` and `says` are what travels on to the record of a run. Its limits, each by
name:
- *Told too often.* A thing whose `shaped_by_n` is 1 or more and whose mesh does not move in this shot (the value
  the data leads rests here) still reads "cannot be told": whether the shape moves is not measured, and the row
  errs to the strict side.
- *A shape nothing of the data leads.* A thing whose shape only the file's own animation changes (keys on its
  shape keys that no channel sets, a modifier that reads an object only the file moves) is not `shape_led` and
  reads as before: on the data's side nothing moves it, and it is owed nothing.
- *A thing that travels and is shaped.* A thing the data moves by where its object is, and whose shape it also
  leads, reads as before: its row is held to its object's path and the flag is not set. What its shape does is not
  read.
- *The link itself.* A link in the file that passes on only part of what it should (a constraint or a driver at
  0.8 of its carrier's way) cannot be told from the structure of the judged file, and where the thing only follows
  (the data does not move its object) no row of this proof holds it.
- *Three failures of a right film, withheld.* Under a camera that travels the row of such a thing is led (the
  camera moves its picture): its window travels along the path of the thing's OBJECT and its steps are held to the
  object's steps, while the picture shows the mesh where the data's shape puts it. So a RIGHT film was failed in
  three ways. By its place: where the shape carries the mesh farther off the object's path than the limit (`ADDED`
  of how far the data moves the thing about its mean place) and what is known of the place, "the data's motion at
  another place" (13.9 px known to +-9.29 against a limit of 4 px on two made films: a key, and a bone behind an
  armature's modifier, that slide the mesh +-0.112 m under a camera at 0.3 of its travel). By its size: where the
  shape moves the mesh against the camera's travel, a quarter of it, the thing's steps in the picture are 1.25
  times its object's, "the data's motion at another size" (1.19 known to +-0.058 on a made film). By its time:
  where the shape gives the camera's last step back, the mesh is seen where its object was seen a frame earlier,
  "the data's motion at another time" (1 frame late, known to +-0.021, over the whole shot: four made films of
  four under a camera that swings and does not turn). On a `shape_led` thing these three are withheld: where they
  are the row's only failures the row has no verdict, reads the telling, then "of its object this row reads:" with
  each withheld comparison by name and what it read, whole (`withheld` on the row, the names; the result's
  `withheld` and the shot's sentence say of how many things), and the thing is owed its places in the render
  itself. It is never a pass. "Moved by something else" on such a row stands (exact, by the object's placement); a
  jump that the regions say together stands (frames missing from the pictures or shown again: it is read after
  this); the failure of what a box shows whose rays do not meet the thing stands (that is not the thing's shape);
  and the three stand on every thing whose shape the data does not lead. What this gives up, the worst first.
  *A true catch.* A film in which such a thing is all that the picture holds (no ground, nothing else that a
  region could follow) and whose PICTURES show the camera a frame late while the file is right was failed by this
  row's time, for a true reason (0.74 frames late, known to +-0.11, and 1.4, known to +-0.25, on a made film), and
  now has no failing row: no verdict, the thing owed. (The base check has no verdict on that film either; with a
  set around the thing the regions fail it, and where the file itself has the camera late the camera's own row
  does.) *The rest.* A wrong film of such a thing that this row caught only by the thing's place, size or time
  against its object is no longer failed by the thing's own row. On the made films with the shape right, a set
  around the thing and the camera's channel a frame late or at 0.8 of its way the shot still fails: in the file by
  the camera's own row, in the pictures by the regions around the thing.
  With a faster camera the same right films read no verdict before (too few pairs, a wider limit, or the thing not
  followed), with a smaller reach they read inside. The base with every key off fails the right film of the slide
  at the camera's full travel and the full reach, in a region beside the thing ("the data's motion at another
  size").
- *A shape that widens.* A key, or a bone's own size, that makes the thing wider about its middle (to 1.42 times)
  read no verdict on seven made right films, under a camera that stands and one that travels; nothing of that
  width is read.
The cure is to follow such a thing by its evaluated geometry; that is not built.

**By its geometry (`"proof_geometry": true`; off unless a run's config asks; read only as exposed).** With this key
the tracker follows a thing by its geometry as it is evaluated at every state (`kit/prooftrack.py`, "a thing by its
geometry"), and the cure named in the line above is built for the things it follows. Three things are read of the
evaluated state, on the file's side and on the data's side alike, at every moment of every exposure:
- *The place.* The middle of the box of each object's evaluated geometry at that state, in the object's own axes,
  carried by the object's evaluated matrix at that state; the mean over the thing's objects (`body_ridden()`).
- *The points.* A point on a thing stays where it was met on the evaluated surface: the face a ray met and the
  point's weights on that face's corners; at every state it is where those corners then put it (`on_face()`,
  `ridden()`). The middle and the points are taken by the same rule, so a row cannot have its middle travel and
  its points stand.
- *The window.* How far the boxes reach from that middle at that state: the window around the thing is the thing's
  at every state, not the one of the frame the regions were taken at.
The state is evaluated as the render has it: every modifier is on exactly when the render has it on
(`modifiers_as_rendered()`; a modifier shown in viewports only moves nothing here, one shown in the render only
does). Nothing of a scene, no kind of link and no type of modifier is looked for: an object is followed by its
geometry exactly where the DATA'S side moves a corner of its box, in the object's own axes, by 0.02 px or more
over the frames followed (`G_MOVES`, the row's own floor for "the data moves this"); a named thing is, where that
holds of one of its objects and of none of them the file alone changes the shape. Everything else is followed by
its placement, as without the key, and an object whose box is the box it was gives the very numbers it gave
without the key (the same arithmetic on the same values): a track of things whose geometry does not change is the
track without the key, entry for entry. What was done is on the named thing's row: `geometry` (`follows`; `led`,
the objects whose box the data moves; `beside`, those whose shape the file alone changes (`beside_px`: how far, of
those alone; only where there is one); `lost`, those whose
surface is not the same surface at every state; `shape.file` and `shape.data`, how far a corner goes in its own
axes on either side, px), `by_geometry` (yes or no) and `geometry_px` (`shape.data`); the track has `geometry`
(`moves`, `switched`: how many modifier switches were brought to the render's, `rides`: the objects followed so).
What the row then says, with no limit moved and no verdict of its own:
- *A thing the key follows* is held to the data like a thing the data moves by where it is: in the file (the
  middle of the thing and the points on its surface, the camera held still where the camera travels) and in the
  picture (the window travels with the mesh). It is led, it is not `shape_led`, it is owed like every named thing,
  and it passes nothing. A film with its shape a frame late in the file reads "moved by something else"; the
  right film reads what a right film of a thing that travels reads.
- *A thing the key follows whose middle does not move by the data* (its box grows or shrinks about its middle; or
  under a camera that travels its own steps with the camera held still are none) stays `shape_led`, with the words
  of the paragraph before and, added to them, "by its geometry as evaluated at every state ("proof_geometry") it
  is followed (the data's side moves a corner of its box N px in its own axes), and what this row holds of it (its
  middle; the points on its surface where its middle stands) does not move by the data: what its shape does about
  its middle is not read". No verdict, owed.
- *Nothing is withheld of a thing the key follows.* The three failures withheld of a `shape_led` thing (above) are
  said of its object's path and steps. A thing the key follows is held to its own shape: where its row fails by
  time, size or place the failure stands, `withheld` is empty. A thing the key does not follow, and every thing
  with the key absent, is withheld as before, word for word.
- *A thing the key does not follow* stays `shape_led` where it was, with the reason added: "the file alone changes
  the shape of NAME (... px in its own axes; the data's side ... px), which is not the data's"; "the surface of
  NAME is not the same surface at every state"; or "the data's side moves no corner of its box in its own axes in
  this shot". No verdict, owed.
Its limits, each by name:
- *A shape that changes inside a standing box.* Only the box is asked whether the data moves the shape: a mesh
  that the data changes inside a box that stays (a wave along a strip, a bulge between fixed ends) is not followed
  and reads as without the key.
- *What is not a mesh.* A point is found again on a mesh of faces. A curve, a metaball, text and the instances a
  thing makes of other things have a box and no surface of faces to ride: where the data's side moves such a box
  and a ray met the thing, it is told as `lost` and followed by its placement as a whole; where no ray met it, by
  its box alone. Read in the code; no film was made of any of them.
- *A surface made anew.* Where a modifier gives the mesh another count of vertices at another state the surface is
  not the same surface: `lost`, followed by its placement.
- *The file alone.* What the file's own animation does to a shape is not the data's: it is told (`beside`) and not
  followed; whether the file may do it is not this row's to say.
- *The link at part strength.* A link in the file that passes on only part of what it should (0.8 of its
  carrier's way) is the same link on the file's side and on the data's side: where the check has the shown file
  the two sides go through it alike, and the row cannot tell it (no verdict, as without the key).
- *The exposure of a changing shape.* The moments of an exposure are joined by the steps of the OBJECT
  (`_steps()`); a shape that changes inside an open shutter with the render's deformation blur off is followed as
  if it blurred.
- *What a modifier does otherwise in a render* (its own levels for the render) is not brought over: only its
  switch is.
- *A bent lens.* Through a lens this check does not follow nothing is followed by its geometry (a note says so).
- *Several objects, some led.* A named thing of several objects of which the file alone changes one is followed
  by its placement as a whole.
`proofs.py frames` (the standing frame check) does not take the key.

**What is not cured in these counts.** Each of the first four was a wrong film that read inside every limit
on an earlier version, where a thing that read inside still passed (the verifier's films: one moved thing, one counted
owner). None can pass now, because the row passes nothing; what each is today:
- *Parts through one owner.* Named, not read: the parts are counted (`moved_parts`) and a thing moved through
  two or more is owed by that name (the paragraph before). Which part is late is still not told (a late part of
  0.07 to 0.115 px a step beside an own step of 5.5 to 6 px read "on time").
- *A value that belongs to no object.* Counted where a DRIVER moves a thing from it (the paragraph on owners):
  such a thing is among `others`, or among the named thing's owners and parts. A value that reaches a thing
  another way (a modifier's input that an object's own channel does not own, a node group, a script) is in no
  count.
- *A constant offset.* A thing that stands a fixed way off its place in every picture has the data's steps (17.5
  px off in every frame read "on time"); see the end of this section for the file's side. In the FILE, and only
  with `"proof_place": true`, the middle of a named thing that is read in a window of its own is held to the
  data's path from the floor ("Where it is, in the file", above). In the PICTURE alone (the file is right, the frames are another film's) it is not
  read with any key.
- *A thing on the camera's own chain* (carried by what carries the camera) is left out of both counts with that
  chain; a late part of its motion read inside (the plain row passes that film too).
- *A body the file moves by itself.* `others` are the things that the data moves. A body that the file's own
  keys move along the named thing's path is not among them. Read in the code (`kit/prooftrack.py`, `moves()`); no
  film was made of it.
- *A thing that follows another by a constraint, by a bone of another object (an armature's modifier), by a
  hook or by a node group* and not by a parent or a driver is counted neither as carried nor among `others` (the
  other is among `others` if a channel leads it). A child of a thing the data moves, with no channel of its own,
  is not among `others` either.

**The camera's own row, in three cases.** Because the regions are held to the data as seen through the camera of
the file, what the file does to the camera beside the data is said in one place, the camera's row
(`_camera_ruled()`), from numbers that are exact on both sides (no picture is read): the findings of
`camera_alone()` (the steps of the far points, the place and the turn, file against data alone), the camera's
place and turn frame by frame (their own floors: `CAM_PLACE` m, `CAM_FLOOR` as 2 sin(angle / 2)), and its lens
(`_lens_alone()`: how wide it sees and its shift, frame by frame; the size of a difference is how far it alone
moves a corner of the picture, with the row's floor of 0.02 px; `camera.lens` has both ranges, in mm for a
perspective camera, `corner`, and in how many frames). The track says what leads the camera (`camera_led`: the
bound channels on the camera or on what carries it, and those on its lens; `camera_rides`) and what moves it in
the file and is in no channel (`camera_beside`: the datablocks with curves or strips of their own, and their
paths). The cases are told apart by the contract and the track, never by the scene:

| what leads the camera | what the file does | the contract | the camera's row | the shot |
|---|---|---|---|---|
| a channel (on it, on what carries it, on its lens), or it rides the data | has it where the data alone has it | any | moved by the data alone: as expected | by its things |
| a channel | moves it otherwise, or besides (a keyed lens, a second move, an offset) | `data.no_noise` true (the default) | `deviates`: NOT AS EXPECTED, with what the file does and its size in the picture (`camera.px`: the most, over the regions and frames, between the data's things through the two cameras; the lens's `corner`) | not as expected |
| a channel | the same | `"bound"` or false | `the author's`: said, nothing held | by its things |
| none | moves it | `"bound"` or false | `the author's`: said, nothing held | by its things |
| none | moves it | true | `moved beside the data`: NO VERDICT, owed (`camera.owes`, `camera.needs`: the contract's word on the camera), with what moves it and its size in the picture | never passes: no verdict, the camera in `owed` |

What `camera_alone()` fails (something faster than a move that is not the data's, under `no_noise` true) stays
failed in every case, with its own words first. A lens on a channel that the file follows is a right film
whatever the lens does: the prediction takes the camera of each moment, lens included. A camera that stands in
the file and in the data has nothing said of it.

**What it reads with, and whether the reader can read a step of this size here.** Before any size is believed,
right or wrong, the reader is tried on made-up steps painted on the region's own frames (`kit/proofsee.py`, the
same file `proof_evidence` uses, here with `shift2()` as the reader). A region that stands:
`proofsee.resolve()` on `proofsee.TRIALS` pairs spread over the shot, with steps of the region's own predicted size
and of the sizes proofsee tries (0.02 to 4 px); the size is believed only where the step of its own size and every
larger one comes back inside `GAIN` with an agreement of `SAME` (the table has what came back and from which step
the reader reads rightly). A thing in its window: in every second pair the step that a size wrong by `TELLS` would
leave in the window is painted on the second window (`proofsee.moved()`), and what the reader adds for it must be
inside `GAIN` with an agreement of `SAME`. Where the reader is not shown to return such a step the region reads
"cannot be told" and says what came back. What the reader missed of the made-up step is part of the band of the
size. What stands still on the screen moves with a made-up step and is not in this trial: the quarters and the
weights are for that.

**Three readings, each with how far it is known.** A band is three standard errors (for a few readings made by
leaving out one stretch at a time: what three standard errors are at Student's odds, `_band()`), and its parts
are added as squares; the row carries them by name (`band`).

*The size* (least squares at lag 0). A region that stands: the steps themselves; how unlike its four quarters read
beyond their own errors; half the width of `spread` (how unlike its points are predicted to move); what the reader
missed of a made-up step. A region whose points are predicted to move unlike each other by more than `TELLS` has
no one motion: no size, right or wrong. A thing in its window is held to the data in two ways, and each carries
what the data's own geometry says it cannot know. *All of it, against the points on its surface*: they lie where
the picture shows the thing (nearer than its middle), but they are one step only where they move alike (`spread`)
and together (`scatter`: the surface of a ball that rolls goes its own ways); only where every ray to the thing
meets it. *Its edge, against its middle*: the outline goes with the thing however its surface turns; but it may
lie nearer or farther than the middle (`depth`: how much less and how much more than its middle the places on
its outline are predicted to move, from how far away the rays that meet the thing at its outline find it; where
no such ray is known, from how far its box reaches and how far away it is), and something that is
fixed to the thing or passes it moves otherwise at one place of the outline (the four quarters of the edge are
read one by one, as a region's quarters are; how far they read apart is in the band); only where the outline is
not finer than the reader is soft (`_SOFT`, 1.5 px a ray). The way that is known better is used (`paired`); where
both are there and lie further apart than their bands allow, the rest is added to both.

*The time.* How late the measured steps come against the predicted ones (`_lag()`): for every whole number of
frames a fit of the steps to the predicted ones moved by that number and a rest between frames (from how the
predicted steps themselves change, which is what tells a smooth path a frame late). No whole frames is the answer
wherever that fit agrees with itself; a whole number is believed only where it leaves less than no lag does by
more than leaving out one stretch at a time changes (a motion that repeats shows the same steps a whole turn
later, and that is not late; nor is a number that a few noisy steps happen to fit). The band: the same with one
stretch left out at a time. It is read for the whole shot, and second by second: a stretch can only say that it
is beyond `LATE` with its band (steps that hardly change tell no lag; what they would hide is a thing off its
path, which the place reads). A region that stands and whose points are predicted to move unlike each other by
more than `TELLS` is asked for its time over the whole shot only (the one shift the reader returns is a mean of
them, and its share of the predicted step changes as what is in the box changes: within a second, under a lens
that zooms, that read as a lag of most of a frame on a right film). Frames missing from the pictures, or shown again, are a jump in time that no lag over
a stretch tells where the motion is even (`_jumps()`; the steps before and after are the same steps). What it
leaves is in one step. For every region the data moves, pair by pair, the measured step (both axes) is held
against the data's path from that frame on, at the size the region reads just before (the median of the eight
pairs before it that are no such step themselves; it must lie inside `GAIN`: a region that does not read the
data's motion there tells no time). How far a step is known: three times its scatter from one pair to the next
(from the differences of neighbours, so that what lasts, a size or a lag, is not in it). A pair counts as *frames
missing* where the measured step ends on the data's path further on (up to eight frames, as long as the path
does not turn back, and no farther from it than the scatter allows) and that place, less what the scatter allows
along the path, is more than `LATE` frames beyond the step the data gives; as *a frame shown again* where the
measured step is nothing (inside the scatter) and the data's step, less the scatter, is more than `LATE` of
itself. Pairs that follow each other with one sign are one jump; it stands where neither the pair before nor the
pair after takes it back (a picture read a little off is in two steps with opposite signs: their sum is the
data's). A film's time is every region's: it counts where two regions or more that show other parts of the
picture (their boxes do not meet: a thing's window and the box around it are one witness) say it of the same
frames with the same sign, and they are more than half of the regions that could tell it there (whose scatter
there is under the jump less `LATE`); those regions read "at another time" with the frames (`jump`: frames, by,
known, regions, of). The row says what it sees: "goes on to where the data has it N frames later" or "stands
although the data moves it"; frames missing or shown again do that, and so does a thing that is not where the
data has it (its window then shows what stands behind it). And, for a thing that goes
further in a frame than its own size while the picture around it stands: WHEN it passes the place the data gives it for each frame (what differs at that place over
seven pictures from what the place mostly shows, where it stands out `STANDS` times; the median over the places,
its band from their scatter).

*The place* (a thing in its window; `_place()`). What the measured steps add to the predicted ones, summed from
frame to frame over each stretch read without a gap: how far the thing has moved off since the stretch began,
against `ADDED` of how far the data moves it about its mean place. How far it is known: from the scatter of the
single steps' differences (what of them goes with the predicted steps or with their change is another size or
another time and is taken out first; a picture read a little off is in two steps with opposite signs and does not
add up; what does not undo itself adds up like a walk), and what the reader may miss of every step alike (the
band of the size without the steps' own scatter, times how far the data has moved the thing).

**Three answers per region, and the same reading with its band decides either way.** A region "goes with the
data", and a named thing reads inside (`reads_inside`, which is no pass: the guard, above), only
when agreement is `SAME` or more and the size, the time and (of a thing) the place each lie inside their limit
together with their band: size - band and size + band inside `GAIN`; |lag| + band under `LATE` for the whole shot
(or for the places it passes) with no stretch and no other reading of the time beyond it; drift + band under its
limit over stretches that hold `HELD` of the pairs. A reading that lies beyond its limit together with its band is
the failure it names: "at another time" (a lag from the steps counts at a correlation of `FOLLOWS` there; if the
steps and the places disagree it cannot be told), "at another size", "at another place". Anything else is "cannot
be told", with the reading, its band and the limit in the column "why". There is no margin beside the band: a
size of 0.89 known to 0.02 is no failure and no pass.

**The instrument follows what the data says the thing does.** A thing that travels is read in a window that
travels with it: its step is the step of the window and what is left inside it (up to `FITS`: as far as the
reader, which does not search there, is soft either way; and only where the two windows are `ALIKE`); a frame in
which less than `PARTLY` of the most of it is seen is not used; `HELD` of the pairs in which it is seen must be
read, else it is not followed and that is said. What stands before the thing (a ray that meets something nearer)
is left out of its outline with the line between the two. A thing the data turns or reshapes where it stands (its
middle rests, its surface moves) is read in the box that stands, held to the paths of the points on its surface.
A named thing that is read in a box and that none of the box's rays meet (the track's `own`) is not what the box
shows: what it shows can fail the shot as any region can, and is never the thing going with the data (`not_it`).
A region is not predicted from what the picture may not show: where fewer than `PARTLY` of the points it is
predicted from show themselves for sure (`sure`; the others lie on a surface that mixes a see-through shader in),
the picture is not held to this prediction, right or wrong: "cannot be told", with the share and the surfaces
(`veiled`), and for a named thing `needs` asks for what the picture shows there surface by surface, or for the
render's own places. What the file does against the data (exact) stands, and from `PARTLY` up the region is held
as any other: a pane that fills its region and moves wrongly fails.

**The shot.** Not as expected when any region is, or the camera. Never as expected (the guard, above). Else NO
VERDICT, and the result carries every thing the contract names and the data moves, by where it is or by its
shape alone ("A shape the data leads", above) (`owed`: region, what, box,
instrument, why, `follows_path`, `reads_inside`, and `needs`: what would settle it), for whoever has another
instrument: the places of bodies from render passes (`proof_truth`) settle a named row, and with the named rows
the shot. A camera that is owed a word of the contract (`moved beside the data`) is in `owed` too, as `what:
"camera"` with its `needs`. A region that is not named can fail a shot and never passes one; nothing passes on the
regions around a thing. The fields a reader of the record may rely on:
`rows[i].what`, `.ok`, `.led`, `.agreement`, `.band`, `.exact`, `.depth`, `.paired`, `.needs`, `.not_it`, `.sure`,
`.veiled`, `.jump`, `.own_moves`, `.own_step`, `.own_read`, `.others`, `.others_n`, `.moved_by`, `.moved_by_n`,
`.moved_parts`, `.moved_parts_n`, `.follows_path`, `.reads_inside`, `.which_body`, `.which_late`, `.which_part`, and with
`"proof_place": true` `.beside_path`, `.beside_path_most`, `.beside_path_frames` and the result's `on_path`; `by`, `ok`,
`open`, `owed` (with `.follows_path`, `.reads_inside`), `not_checked`, `camera` (`.verdict`, `.ok`, `.led`, `.led_by`, and
where the file does something to the camera beside the data `.finds`, `.px`, `.beside`, `.lens`, `.owes`, `.needs`).

Of a shape the data leads: `rows[i].shaped_by`, `.shaped_by_n`, `.shape_led`, `.object_reads`, `.withheld`;
`owed[i].shape_led`, `.shaped_by` (only on such a thing); the result's `shape_led` and `withheld` (only where there
is one).

With `"proof_geometry": true`, on a named thing's row only: `rows[i].geometry` (`.follows`, `.led`, `.beside`, `.lost`,
`.moves`, `.shape.file`, `.shape.data`, and `.beside_px` where `.beside` names an object), `.by_geometry`, `.geometry_px`.

**The numbers.** No limit of the row is changed. `TELLS` is half the width of `GAIN`, `ALIKE` is `PARTLY`, `HELD`
is `FOLLOWS`, `FITS` is twice `_SOFT`, the share of a region's points that must show themselves for sure is
`PARTLY`, a jump in time is held to `LATE`, and the camera's row has the floors of `camera_alone()` and of the
row: none is a number of its own. The mode's own numbers are `_SOFT` (1.5 px,
the reader's blur), `STANDS` (4), the three pictures before and after one in which a thing is looked for at its
place, three standard errors for every band, and the rests a lag may leave (a frame and a half without whole
frames, three quarters of a frame with them). `tests/more/proof_picture_exposed.py` has a case on either side of
each. What the two gates of the pair reader keep out, measured on the 68,339 pairs of a thing in its window in
the right samples of the bench (there the window travels with the thing, so what is left over is the reader's
own error or the thing's surface turning under it): beyond `FITS` 24 % of the pairs, median left over 5.7 px;
inside `FITS` and under `ALIKE` 2.6 %, median 2.1 px, 97 % of them over half a pixel; inside both 73.5 %, median
0.28 px. Neither number is a knee of that measurement: inside `FITS` the error falls steadily as the windows are
more alike (median 1.9 px at 0.5 to 0.6, 0.8 px at 0.9 to 0.95, 0.07 px from 0.98), and a stricter `ALIKE` would
read fewer pairs more exactly (0.9: 52.6 % of the pairs, median 0.13 px). That was not tried in a pass of the
bench; what remains of wrong readings is in the band of the size (the steps themselves, three standard errors),
which is why a thing read coarsely reads "cannot be told" and not a wrong size. On made pairs: another pattern
on the thing leaves 4.4 px (not read), the same pattern 1.9 px (read); a thing 2.5 px off the place it is given
is read to 0.02 px, 3.5 px off is not read; grain that differs between the two pictures leaves the reader within
0.7 px and makes the windows alike to 0.60 (read) and 0.32 (not read).

**What it costs.** The tracker follows every moment of every exposure and the reader is tried on made-up steps.
On short narrow shots the check takes about three times as long (median 28 s to 85 s a cell, 3.0 times cell by
cell and 3.3 in the sum, the verifier's run on that earlier version; 3.8 in the sum against the base's seconds under another
load). On seven delivered films of 240 frames it adds 5 to 30 minutes a shot for this row (286 to 1,774 s in two
runs on that version): 4.0 to 6.1 times with fourteen processes on a node (112 to 525 s without, 503 to 2,299 s
with), 5.9 to 12.4 times with seven (25 to 225 s without, 311 to 1,883 s with). The longest shot took 31 and 38
minutes; `proof_min` gives the whole proof task 60. Not measured: whether a scene with several led shots fits
`proof_min` with the key on. The tracker is 38 to 92 % of the time with the key: those shots are longer and wider
than the bench's and have more named things.
The tracker is given three times the time of the plain one (`track_s`); where that runs out the frames it
did not reach are not judged and the row says how many were followed. The steps with the camera held still add
one more projection of every point and no evaluation of the scene; they were not measured apart.

A lens that bends lines: with `"proof_lens": true` as well, the rays of the regions and of a thing's outline go
through the lens's own model (`prooftrack.py --lens-rays`) and the places are projected by `proofsee.project()`
with the camera's `camlike_lens`; the tracker holds that projection against the kit's own once and says so in the
track's notes where they differ by more than 0.01 px.

With both `"proof_picture": "exposed"` and `"proof_lens": true`, the picture check uses the same
rules as for a plain lens. A region can fail on size, timing or position. An unnamed region can
follow the data, but a named object cannot earn a pass here. The shot either fails or has no
verdict, without `not_checked`. The tracker's note that “the picture part is not checked” is
misleading in this combination. Without `proof_lens`, a bent-lens shot still reads “not checked”.

The suite does not cover these two settings together. The thresholds do not account for lens
model error, which can reach 1.8 px in the corners of a portrait frame. Whether that error can
fail a correct film remains untested.

What this does not see at all (one reason why the row passes nothing): an offset of a thing in the PICTURE that
is there from the first frame on, and a jump while the thing is not read (the picture is read by its steps, and
these move no step that is read). The file's own offset against the data is held from `ADDED` of how far the data
moves the thing about its mean place (`_exact()`, `_exact_own()`), not from the floor: on the verifier's films a
file that puts a thing 4.5 px aside in every frame is not failed by this row (17.5 px aside on another film is).
With `"proof_place": true` the middle of a named thing that is read in a window of its own is held to the data's
path from the floor instead (a lag inside `LATE` and the bend of the path between frames apart); everything else
the file has (a region that is no named thing, a named thing that is read as a region, the points on a thing's
surface, a thing's own steps) stays held from `ADDED`.
The failing half of
the picture's side of a thing's own motion is not built: pictures in which a thing's own steps come late under a
camera that travels (a right file with the frames of another film) do not read inside, and they are not failed by
this row either where the steps in the picture lie inside their limits: the render channel is what tells. A
thing that another thing the data moves carries: its step with the camera held still is
taken in the world, so it is the carrier's step and its own together, and its own part a frame late under a
carrier that moves much more lies inside the limits as a share of both, as it did under a camera: such a thing
is owed that by name (the paragraph on a thing that something else carries), and a file that gives its
own part late is not failed by this row either. A lens that
bends lines without `proof_lens`: the track has no `still_cam` and the picture part is not checked, as before.

What this does not do, and says so in the row instead of passing: a shutter that rolls (every line at another
moment: cannot be told); a thing that only turns where
it stands, and one whose points move unlike each other by more than `TELLS` (things that turn against each
other, a thing that tumbles in place): no size from a shift, its parts could be named one by one; a thing whose pattern turns under it faster
than `FITS` a frame, or that is small beside the reader's blur, or hidden for more than a fifth of the time it
should be seen: not followed; a place that is read by summing steps is known too coarsely to read inside for a thing that
moves less than a pixel about its place (a tremble: the limit is a tenth of that); a region that stands and that
the data moves by under half a pixel a step: its band held the truth in fewer of the right samples than three
standard errors promise (no false failure was seen there; it earns nothing, being no named thing); regions the
data does not move stay reports, and a named thing in one of them is owed nothing by this row (the data's side has
it standing: there is nothing to hold it to, and it is not among `owed`; that is so where the file moves it as
well: what the file does there is listed in the row's `exact` and fails nothing) unless the data leads what changes its
shape ("A shape the data leads", above: owed, by that name); a thing whose visibility is keyed, modifiers that
differ between viewport and render, and instances made by particles or geometry nodes are followed as before. In
all of these but a thing the data does not move at all, the named thing is owed a verdict and the render channel
can give it. Also not told: frames missing from the pictures where the
data's path turns within them, or where fewer than two parts of the picture read the data's motion just before
(a thing alone in the picture: its time over a stretch is read as before, its jump is not); a region most of whose
points lie on a surface that mixes a see-through shader in (`veiled`: cannot be told, whatever the surface in fact
shows); a second writer of a value that a channel leads is seen only as far as the tracker's own load of the
file shows it: for the data's side the tracker takes actions and NLA tracks off, not drivers, so under a driver
the data's side is what the driver gives (the row then reads the file against that: not as expected, and the
number it names for the data is the driver's, not the channel's), and a curve in another datablock that writes
the value through a pointer shows where it wins over the channel in that load and not where it loses; what moves
the camera from a datablock outside its own chain of parents is not named (`beside` names the camera's, its
parents' and its lens's own animation only). Considered and not taken: a correction factor for the
shutter (it is a filter of the data, not a gain); widening `GAIN` (a limit loosened); a margin beside the band
(the base's 0.02 of correlation let a measured lag pass); calling a keyed camera move a failure in every region
(the contract allows it to a free camera) or excusing it by a tolerance (it is now predicted, and judged in one
place); "stands still where the data moves a thing" as a failure (a hidden thing would fail a right film);
passing a thing whose band is wider than the limit because the reading itself is near 1 (a band is not moved to
make a right film pass).

## The render against the data

> **Experimental in v0.2.0.** Leave `proof_truth` unset. The harness accepts `"report"` and `"judge"`
> without warning. The empty string disables the check and `null` acts like an omitted key.
> Other values stop the scene at startup. See the [changelog](../CHANGELOG.md).

Optional, apart from the proof run, off by default (config `proof_truth`). The picture's row reads the delivered
picture with a tracker. Where the tracker and the data disagree, neither says which of the two is wrong, and a
thing that turns, changes shape, is small, hidden or moves under a pixel gets no verdict from it. This step is a
third witness that needs no tracker and no lens model: where every thing is in the render itself.

    tools/job.sh -p GPU_PARTITION --gres=gpu:8 tools/truthrun_job.sh RUN      # a node with cards; the run is only read
    python3 drivers/truthrun.py RUN [--shot S1] [--out DIR] [--phases geo,sharp,solo,ref] [--teeth 16] [--keep]
    "proof_truth": "report"                                                   # config.json; "" (default), "report" or "judge"

**The passes** (`kit/truthpass.py`, one Blender per card, the frames split among them). The saved shot file the
farm's plan names is opened as the farm's worker opens it (no Python of the file is run, `frame_set(f)` per frame,
its own camera and size; a file of other bytes than the farm rendered is refused), and for every frame of the shot
cheap renders of that scene state are made, with no bounces, no compositor and no denoiser.

Their Blender runs with 10 threads: `PASS_THREADS` in `kit/truth.py`, which `drivers/truthrun.py` `passes()` gives
it (`-t 10`), whatever the job or the machine has. Which of two writers of one value a load of a file plays goes
with the thread count of the load (below), so a verdict must not go with it. The pass program writes the count it
was started with into each pass file (`threads`), the record carries it (`made_with`: the counts of the passes and
the tree's), and passes made with another count, or with none recorded, give no verdict, whatever they show.

Right after the file is loaded, before anything is taken off it, the pass program asks the kit's one search of
who writes what in a file (`kit/channels.py` `written()` and `second_writers()`;
the program loads it by its path, `--search`; no render, no frame change) and keeps its answer in each
pass file:

- `writers`, `writers_n`: the values that the animation of more than ONE datablock writes (the pass program's
  `second_writers(table)` over `written()`: curves of actions, curves of the actions of NLA strips, drivers, each
  followed from its datablock through pointers to the value it ends at), each with all its writers;
- `beside`, `beside_n`: what the search lists beside the binding of a channel of the contract
  (`channels.second_writers(leads)`; the leads are the components the contract's channels are keyed on, found as
  the kit's lock finds them, `leads_of()`): a curve, an NLA strip or a driver that ends at a led component, a
  constraint or a rigid body on a thing whose place a channel leads, switched on or not. What a led thing hangs
  on (`parent`) is no writer and is not kept;
- `untold`, `untold_n`: the writers of which the search cannot tell what they write (a path that cannot be
  followed, a driver whose expression runs Python);
- `writers_search`: which search made the answer (`by`), what it reads (`sees`) and what it does not
  (`does_not_see`).

The search does not see, in its owner's words: Python from a handler or a text block; a writer outside the file;
a pointer that changes as the file plays; caches and modifiers; nested NLA strips read but not tested. An empty
answer says nothing about those. Passes that do not say the file was searched (a kit without the search) give no
verdict.

The passes themselves:

| pass | what | for |
|---|---|---|
| `geo` | 1 sample through the pixel's middle: object index, depth, world position | which object each pixel shows; the outlines the delivered pictures are searched with |
| `sharp` | the cryptomatte coverage of every object, no motion blur | per object: pixels seen (edges by their share) and the middle of what is seen |
| `solo` | each body alone before the camera | the share of it that something hides |
| `ref` | a plain picture with the file's lamps and blur, few samples (a medium the shot plays is set per frame, as on the farm) | what the delivered pictures are held against |
| `ref`, the state late (`--tell-px`, with `ref`; only where the file's shutter is open) | the same plain picture of the WHOLE state late (bodies, camera, lamps), by the lag the proof allows (`--lag`, 0.5), halved again and again down to the first lateness that moves the fastest thing 2 x `--tell-px` or less (`refl`, `lates` in the fields; the driver passes the reader's 1 px; the fastest thing by its box middle from frame to frame, no faster than the picture is wide across its corners). None where half a frame moves the fastest thing 1 px or less | the reading tested on itself: does a picture tell where along its path a thing is ("A picture that does not tell") |
| the data alone | `geo` and `sharp` of the same file with every action taken off and only the bound channels set from the data (`kit/prooftrack.py` hold, bound, put: the proof's own definition) | where the data alone puts every thing |
| what was taken off | the datablocks whose curves no bound channel owns, with the objects they move (`beside`) | what the file moves a thing by beside the contract, named on the row of a thing that deviates |
| the lens | focal length, shift and scale of the camera at every moment, in both states | a camera whose place a channel leads and whose lens none does is looked through as the file has it, and what the file does to the lens is the camera row's own finding |
| no render | each object's origin, the middle and the eight corners of its box through the camera, at moments across the exposure, in both states | a place nothing can stand before |
| the data's path (`--lag`, no render) | the corners of each box as the data alone has them at the data's own samples up to half a frame before and after the frame's moment (`data_path_s`; `data_path` through the frame's own camera, `data_path_whole` each through the camera of its own moment), and at the two ends (the driver passes the proof's `LATE`) | the lag the proof allows |
| what every thing is (`look`, no render) | for every object under a thing the data moves, three digests: its shape (the mesh as a set of faces, whatever order it is stored in, with its modifiers), its surface (its materials' node trees, colour, visibility), and the kinds of the channels that lead its thing together with what of its own placing they do not set | things that are the same thing in the file, read as a class |
| what the contract binds beside its channels, and what hangs on what | the objects the contract's `rides` names (`riders`); those of them that hang on nothing their channel drives (`riders_loose`: up the parents to what the channel drives, the tree's own rule in `kit/channels.py`); for every object that curves of its own move beside the data, the objects of the same thing that hang on it (`carried`) | a thing that changes within itself beside the data, told from one whose own motion deviates; a rider taken off what the data drives |
| the box that does not change with the shape (no render) | each object's box as it stood at the file's first frame, carried by the object's own placing alone, through the camera, in both states and on the data's path (`film_rigid`, `data_rigid`); for what a channel drives and has no faces of its own, the box around what hangs on it, carried by that owner alone (`owner_box`) | an object's place, turn and size whatever its shape does; a thing's own motion where every one of its parts is moved by something of its own |
| what moves the camera | the datablocks with curves on the camera, its lens and what carries it that no bound channel owns (`beside_camera`), and the contract's `data.no_noise` | the camera's row |
| `--teeth N` | on N frames where things move most, the data read one, two or four frames late (later than the lag the proof allows by more than the tolerance), as a third state | the self-test |

`exposed` (the coverage as the open shutter exposes it) and `box` add tables for a reader and about as much time
again; the verdict does not read them. `--phases geo,sharp,ref` leaves `solo` out (about half the time): then no
thing is known to be unhidden and only its own box speaks for it.

**What is read** (`kit/truth.py`, numpy). A body is the objects under one bound channel of the contract; a thing
the contract names (`shots[].targets[].part`) has a row under that name, `target NAME`, the name the picture's row
gives it; every other body the data moves has a row `body CHANNEL`; a camera the data leads has the row `camera`.
Two links, each with its own verdict per row:

1. *The file's state against the data alone.* Its own box decides the placing: `faithful` when its corners lie
   within 0.5 px of the data's at every frame it is in the picture (the largest distance and the number of frames
   are in the row) and its motion from frame to frame is the data's by the proof's own limits (agreement 0.9, size
   0.9 to 1.1, half a frame); `deviates` by N px otherwise. The proof allows a lag of half a frame, and so does
   the placing, no more and no less: a thing is held against the nearest point of the data's path between half a
   frame before and half a frame after its own moment. Two paths count, the nearer of them: the data read earlier
   or later through the frame's own camera (a thing late before a camera that is not), and the data's places at
   the frames before and after through their cameras (the whole state late, its camera too). Where that changed
   what was read the row carries the lag found (`lag`, frames, + late) and the distance at the frame's own moment
   (`px_strict`); a thing 0.6 of a frame late deviates by what lies beyond the half frame. The limit is the
   proof's own (`kit/proofs.py`: a lag of `LATE` or more is "the data's motion at another time"): the path ends
   half a frame before and after, and a frame that lies within the tolerance only at an end of it shows another
   moment and deviates (`lag_limit`, the number of such frames); 0.49 of a frame late is the data's. The path is
   kept at the data's own samples, straight between them, so a corner of the data's path is a corner of it; passes
   that kept only its two ends, or nothing, are read with a curve through the ends or through the frames before
   and after. One lag for the row: the proof allows the series one lag (the picture's test measures one), not
   each frame its own. The row's lag (`lag_row`, frames, + late) is, of the moments its own frames were found at
   and the frames' own, the one at which the most frames lie within the tolerance of one path of the data; of
   two as good the nearer to the frames' own (`single_lag()`). A frame that lies on the data's path only at
   another lag than the row's (`lag_other`, the number of such frames) is not where the proof allows it, and the
   row `deviates` by how far it lies from the data's place at its own moment. So a thing late by one part of a
   frame under half, the same at every frame, is the data's; a thing moved along its own path at single frames,
   each within the half frame, is not. Its motion is then
   held against the data's at that one lag (the median of the frames where it mattered): a thing that is early
   at one frame and late at the next is in its place at every frame and does not move as the data says. A lag
   at the limit is no lag to hold the motion at: there it is held at the frame's own moment, so a thing that
   never leaves the tolerance of its place (a tremble of a third of a pixel) and is half a frame late fails by
   its motion. The
   middle of what is seen of a thing that turns moves against its own box; at the lag found it is held against
   the side the data's own renders of the frames before and after show (`turn_shift()`), where the thing is clear
   of what hides it and its box lies inside the picture at all three frames (a thing the picture's edge cuts
   shows less of itself, not another side). The
   middle of what is seen of it speaks too, but only
   where nothing hides it: a thing before it that stands elsewhere in the other state moves that middle by up to
   (twice the hidden share + the share by which what is seen differs) x the body's reach, and a distance within
   that is no evidence. A body that is never 12 px in the picture, or that has no box of its own and is partly
   hidden, is `too occluded to tell`. A named thing no channel moves is `not led by the data`; one that is in no
   pass (a volume, a thing that is looked through) is `not in the render`. A row that deviates names what the
   file moves the thing by that no channel of the contract owns (`beside`: the datablock, its kind, its curves).
   A thing that `changes within itself beside the data`: the contract speaks of what its channels drive, of what
   carries that, and of what `rides` names; of a part or a shape that no channel drives it does not speak. So a
   row that would deviate is asked what deviates. Where datablocks with curves beside the data sit on parts of
   the thing (a part's own curves, shape keys, its data, a node group; a part that hangs on such a part counts
   with it), something has to show that the thing's own motion is the data's, its place, its turn and its size,
   after the lag the proof allows and with the data's motion: the parts that nothing but the data moves, by
   their own boxes (`by`); the parts whose shape alone changes, by the box that does not change with the shape
   (`still`); and where every part is moved by curves on objects, what the thing's channel drives, by the box the
   passes gave it (`owner`). Then it changes within itself: a report with its size (`px`: how far a corner of a
   part's box lies from the data's; `within`: how many parts, and what showed its own motion), no verdict, and
   the shot has none by it (`owes`). It stays `deviates` where a witness deviates, where there is none (passes
   that kept no such boxes have the first kind alone), where nothing beside the data is on the thing, where the
   curves beside the data are on what the channel itself drives (that is the thing's own motion), and where the
   contract binds what changes: a channel drives it (then it is not beside the data), or `rides` names it
   (nothing of its own may move a rider). A rider the contract names that hangs on nothing its channel drives has
   a row of its own, `rider NAME`, which deviates: it was taken off what the data moves. The self-test judges
   the placing alone.
   Through a lens that bends lines (a panoramic camera) what is seen of a thing went through that lens in both
   states, so a deviation read there is one of the picture and fails the row; the boxes and the camera's own row
   were brought through a plain lens, whose px are not the picture's, so nothing passes and nothing fails by
   them: such rows read `not told` (`lens: bent`) and the shot has no verdict, as the picture test's "not
   checked". A lens that a channel moves, a shifted lens and pixels that are not square are in the camera's own
   matrix at every moment of every frame, in both states, and so in every box and every point; the plain picture
   and the outlines are rendered through them. A lens that a channel leads is the data's, on a camera whose
   place no channel leads too: the file's lens is held against the data's at every frame, and a difference is
   the camera row's deviation, not a move of the file's own.
   The camera's row: the standing scene through the file's camera against the data's (0.5 px, after one lag for
   its row, found the same way), its motion by the same limits, and the lens: where the file changes the lens and no channel gives it,
   the row deviates by as far as that alone moves a corner of the picture, and names what moves it (`beside`). A
   camera the data leads of which nothing was kept to hold it by is `not told`. A camera no channel leads that
   stands still in the file has no row. One that the file moves (its place, its turn or its lens) is `moved
   beside the data`: not the data alone, said at the camera's row with what moves it (`beside`: the datablock,
   its curves, their paths) and how far that alone carries the picture. Nothing in the data says where such a
   camera should be, so the row has no verdict and the shot has none by it (`owes`), as the proof's own camera
   row calls a steady move beside the data a report for a reader and never a pass. The contract decides whether
   the move is allowed: where `data.no_noise` is `"bound"` or false the camera is left to its author, the row
   reads `the author's` with `allowed` (the key and its value) for a camera of either kind, and nothing is held
   against the shot. Three cases, then, told apart by the contract and the record: (i) a channel leads the camera
   and the file moves it otherwise or besides (a keyed lens on top): `deviates`, with its size, not as expected;
   (ii) the contract leaves the camera to its author: `the author's`, nothing held, nothing owed; (iii) no
   channel leads it, the contract does not leave it to its author, and the file moves it: `moved beside the
   data`, no verdict. Whether case (iii), and a thing that changes within itself, should fail the shot instead
   is one constant (`BESIDE` in `kit/truth.py`: None, no verdict; False, not as expected), the owner's decision.
2. *The delivered pictures against the plain picture of that state.* Each body's outline and twelve regions of
   the standing scene are looked for in the delivered picture (12 px each way; likeness under the outline).
   `shown where the state has it`: within 1 px in nine of ten pictures, of the nearest point of the state's path
   within the same half frame (`shown_lag`, `shown_px_strict` on the row), and, for the pass, in EVERY picture
   read by the first look within 1 px of that path at the row's one lag ("Every picture read", below), each of
   them a picture that tells where along its path the thing is ("A picture that does not tell"). The 1 px is of
   the shift of the thing's picture under its outline ("Two measures"). One lag for the row here too
   (`row_lag()`): of the lags its own pictures were found at, and none, the one at which the most pictures lie
   within that 1 px of one path of the state (`lag_row`). A picture that is found on the state's path only at a
   lag of its own, more than 1 px from the path at the row's (`off_row()`; `lag_other`, the number of such
   pictures), takes the row's pass away: `shown in its place, not at one lag`, no verdict. Such a picture is no
   evidence of `shown away`, and it is not excused from "clearly another frame's" (below). A picture in which
   the state's own place is as alike as any other says nothing where that place is the row's too. The camera
   has one lag over all the regions of the standing scene together; a picture in which two regions or more lie
   on the camera's path only at a lag of their own takes the camera row's pass the same way. A thing that turns within that lag is
   no moved copy of the plain picture, and a moved copy reads it a pixel or more off its path or does not find
   it. For such a picture the plain picture is carried along the data's path to the moment found: the thing's
   box at the frame's moment and at that moment give a flat patch (a move, a turn and a stretch in the picture),
   and the delivered picture is held against the carried one. Within 1 px, found, and at least as alike as the
   moved copy: the picture shows the thing in its place at that lag, and that lag is the moment it shows. The
   path ends at the limit, and nothing is carried past it. Where the corners of the box do not go to that moment
   as a flat patch (they part by more than 1 px: the thing turns another side to the camera within the lag) such
   a picture tells no place and no other place either (`turned` on the row): `cannot be told`, never a pass.
   Then two readings of its motion, each with
   its band: the size of its motion in the pictures against the state's (limits 0.9 to 1.1; known to three
   standard errors; read only where its place ranges over 2 px or more, because under that the reader's own bias
   is as large as the motion), and which frame's state each picture shows (the likeness with the plain pictures of
   the frames before and after; limit half a frame; read only where the state under the outline changes on both
   sides). A reading passes only when it lies inside the limits with its band. Outside them with its band the
   row is `shown moving otherwise` or `shown at another moment`; two pictures that are clearly another frame's
   fail, one alone is not enough to say (a picture in which the thing is in its place only by the row's lag is not
   counted among those two: there the likeness is measured where the thing is allowed not to be; a picture that
   is in its place only by a lag of its own is counted; more than a
   tenth of the pictures at another moment fail whatever the lag). Else `shown in its place, its motion not
   told`. Things that are the same thing in the file (the passes' `look`: the same shape, the same surface, led
   by channels of the same kind, sharing no object) are read as a class. Bound to each other's data they give
   the same film: measured on three kinds of the bench, the film of the file with two such things bound to
   each other's data differs from the right film by no more than two renders of one file differ (the largest
   difference of a pixel 1 of 255 in two of the kinds; in the third 4 and 21 of 255, where two renders of that
   one file differ by 21, the mean under 0.0001). So no picture tells which of them it shows, and nothing in
   the film depends on it. Where every one of the class
   has one of the class shown at its data's place (its own row passed), the rows pass and say so (`twin` with
   `same: "the file"`; "one of {..}: shown in its place; not told from X; the film is the same either way").
   Where one of them is not shown at its data's place (its row failed or could not be told) the others that
   would pass read `shown in its place, not told from X`; a row that failed stays failed. The first link still
   tells them apart, object by object: a file that binds them to each other's data deviates there.
   Other bodies that look the same: on every fourth picture every other body of about a body's size (half to
   twice its pixels, the six nearest in size, none that lies at the frame's edge) is put in its place in the
   plain picture (the other's own pixels, before this body's own backdrop); where that is as like the plain
   picture under the outline as what counts as found (0.5) in ANY of those pictures, pictures in which the two
   were bound to each other's data would read the same. The largest likeness counts, not the usual one: each
   picture shows the other body in its own pose, and bound to this body's data it takes this body's pose, which
   the sample need not show. (Measured on the bench: balls of one make and two sizes, each rolling its own
   way, read 0.47 as the usual likeness over 24 pictures and 0.88 as the largest; in the film that binds them
   to each other's data the one reads as the other in 96 of 96 pictures, likeness 0.89, and with the usual
   likeness that row had passed.) Their tones can still tell them apart, where their surfaces differ in the
   file (the passes' `look`): the tone the delivered picture has under the body's pixels is held against what
   the picture's own grade (read off the standing scene) gives for the body's plain tones and for the other's;
   where it is nearer its own in nine of ten such pictures the row stands. Two bodies with a surface in common
   in the file, or of which the passes keep no such record, are not told apart by a tone: under their two
   outlines the plain tones differ by the light of the two places only, and bound to each other's data each
   would show the tone of its place. (This last rule comes from reasoning: it is not shown by a cell of a
   wrong binding on any bench, only by a made-up picture in the tree's test.) Else a row that would pass reads `shown in its place, not told
   from OTHER` (`twin` on the row, with `alike`, the largest likeness, `usual`, and `apart`, the share of
   pictures whose tone said its own): no verdict, never a pass. A match
   of an outline alone does not say which body the outline is of. A thing found elsewhere
   is `shown away`; one not found under its outline, in pictures where the scene or another body is in place,
   `not found`; a plain backdrop or other tones are no evidence: `cannot be told`. The camera's own motion in
   the pictures is told only where it moves the picture over 2 px or more and the standing scene lies near
   enough to tell its size to 0.1 and its moment to half a frame; else the camera row says `its motion not told`
   and this link gives the shot no pass.

What a picture can hold against a thing. Noise in the delivered pictures (most on what moves fast and is blurred)
makes single pictures read a small thing badly, so three rules keep noise from being read as a deviation. None of
them can make a pass: (a) a thing that is not found in its place at the first look is looked for once more with
both pictures smoothed (3 x 3), a region of the standing scene on pictures a quarter the size; the more alike of
the two looks is taken, and the likeness at the state's own place is read from the same pictures as the best
place. A reading of the second look says "found" (so the picture is not one that lost the thing) and "away"
where it is away, with the confirmations of (b) and (c); it never says "there": the nine in ten pictures that
pass a row, or read a region, are the first look's. (b) A place away counts only where each half of the
outline's pixels, alone, is more alike there than in the state's own place: it can only take an "away" off a
picture. (c) A picture speaks against a thing (away, or not found) only where its reading differs from the
row's usual one by more than three times the row's own scatter over the pictures that show the thing in its
place (`SURE`; never less than the 0.05 that counts as more alike; with fewer than eight such pictures there is
no usual reading and the 0.05 stands): it can only take an "away" or a "not found" off a picture. The look-alike
rule can only take a pass away. Its cost is on right films: where another body fits a body's outline in some picture
and no tone tells the two apart, a right film reads no verdict where the usual likeness had let it pass (on
the bench among others films of ballistic, figure, occlude, roll and pendulum bodies, and a carried body
against its carrier); that is not repaired by lowering the 0.5 or by naming a scene. Pictures that these rules silence count for nothing: with fewer than nine in ten
showing the thing in its place the row reads `cannot be told`. How far a region lies from its place is read
over every picture that names a place for it, the ones away among them.

Every picture. Nine in ten pictures are what a row needs so that the silenced ones do not cost it its reading;
they are not a licence for a picture that speaks against the thing. A row with ANY picture that shows the thing
away, or does not find it, by a reading that confirms itself under (a) to (c), earns no pass: `shown in its
place, not in every picture` (`few`, the number of such pictures; the frames are in the reason), no verdict.
Over a tenth of the pictures the row fails as before (`shown away`, `not found`); a row that failed stays
failed. For the camera: a picture in which two regions or more of the standing scene are away takes the camera
row's pass the same way (one region alone is a thing in the scene, not the camera). The rule can only take a
pass away. The cost, measured on the bench (960 units, 1,579 readings, 325 of them of right films): one right film loses
its pass, 115 to 114. It is a view rendered with one sample a pixel; 1 of its 96 pictures reads a body 1.05 px
from its place, by a reading that confirms itself. No wrong film gains a pass and no right film gets an alarm,
there or on the planted cells, the faults, the lens family and the second-writer families: every other reading
is the same word, or a pass of a wrong film taken away.

Every picture read. The nine in ten are the gate of the pass branch and what the alarms count against; they do
not earn the pass. Inside that branch every picture read must itself show the thing: found, by the first look,
within 1 px of the state's path at the row's ONE lag (`every()`). A picture that is not found, that only the
second look finds, that is found further off, or in which the state's own place is as alike as the best one
further off ("no place stands out": that rule keeps its one use, it takes an alarm away, and it earns no pass)
leaves the row `shown in its place, not in every picture` (`unsound`, the number of such pictures; the reason
says what they are and names their frames): no verdict. The row's sentence counts the pictures within 1 px by
this same rule, so it never says more than the row read. The camera's row the same, for every region of the
standing scene that is read: one picture in which one such region is not in its place by this rule is enough
(`unsound`; `unsound_two`, the pictures in which two regions or more say so). The alarms (`shown away`, `not
found`, `at another moment`, `moving otherwise`) are untouched, a row that failed stays failed: the rule can only
take a pass away. Why it is there: on films with the shutter closed, bodies 0.1125 of a frame late on three
pictures were read "up to 1.90 px away" in those three and the row passed by its nine in ten (the verifier's films
`campan.s0.mv3.bump3_0.1125`, `bump9_0.1125`, offered as the pictures of the right file).
On the trial (the same reader with the late pictures not read, so this rule, "no place stands out" and "one lag"
alone, against the commit before; 1,568 units, 2,678 cells: the bench of 960, the planted cells, the faults, the
lens family, the second-writer families, the farm and ride sets and the verifier's first film set): 8 right films lose the
pass by it and no film late by a constant part of a frame; 5 wrong films that passed as the pictures of the
right file have no verdict (`campan.s0.mv3.bump3_0.1125`, `slowlarge.s0.mv3.bump1_0.45`, `bump2_0.45`,
`bump3_0.45`, `campan.s0.default.lagc_half`); no wrong film gains a pass and no right film alarms. The camera's
row takes 4 of the 8: `follow.s0.sh05.right` (28 of 96 pictures), `follow.s0.shift.right` (1 picture, a region not
found), `campan.s0.small.right` (5 pictures, not found), `follow.s0.noisy.right` (1 picture, no place stands out);
each reads `shown in its place, not in every picture` and needs "delivered pictures that show the standing scene
where the state has it in every picture; or the camera's own row of the proof (the file against the data,
exact)". The other 4 are one fast small film in four views (`fastsmall.s0.sh1.right`, `sh1_test`, `blur`,
`lowcon`): one picture of 48 in which no place stands out for one body, and the other body, the same thing in
the file, is then `not told from` it.

A picture that does not tell. With the file's shutter open a fast small thing is a streak in the plain picture
and in the delivered one (measured: a ball 10 px across, a streak of 24 px). The reading looks under the thing's
sharp outline at the frame's moment (`find()`); that outline lies inside the streak, and the picture under it is
the same whether the thing is on time or several px late along its path. Bodies 0.1125 of a frame late on three
pictures, 3.6 to 3.8 px by the middle of the body, were read 0.67 and 0.69 px from their place, and the row
passed (the verifier's films `fastsmall.s0.mv3.bump3_0.1125`, `bump4_0.1125`, as the pictures of the right file). Such a
picture is no witness of where along its path the thing is, in either direction.
So the reading is tested on itself, on the shot's own pictures. Where the shutter is open the passes hold the
plain picture of the state late as well (the table above). For each thing in each picture the reader takes the
late picture of the first step that moves THAT thing more than 1 px along its path (the path through the camera
of each moment, the thing's own where the passes keep no other), reads it exactly as the first look reads a
delivered picture, and asks one thing, with no number in it: is the place read nearer the late place than the
place on time (`tells()`)? Where it is not, the picture does not tell where along its path the thing is. Not
tested: a thing that no step moves more than 1 px, a file whose shutter is closed. The row carries `tell`
(`tested`, `untold`, `beyond`: of the pictures that do not tell, those read further than 1 px off, which such a
picture cannot say either; `frames`).
A pass needs EVERY picture read to tell. One that does not leaves the row `shown in its place, not told along
its path`: no verdict, with how many, which frames, the step read and how far it moves the thing, and the other
witness by name. Nothing else is asked of a picture that does not tell. A row that failed stays failed, and the
alarms are untouched (a picture that does not tell can still be one of those that show the thing away).
The shot (`record()`): the file's row passes on every frame; and every picture either tells and shows the thing
within 1 px at the row's one lag, or is bound to the render of THIS file's state at its own frame by a row of
ANOTHER witness that passed. That row comes from outside (`binding` of `record()`: what it is; passed, failed or
no verdict; the frames it holds). The driver reads it from `RUN/truth/SHOT/binding.json` (`bound()`) and takes it
only where it says what it is, which frames it holds, and names the shot file and the delivered pictures it read
by the SHA-256 this record has of them; else the row is present and has no verdict. The row of the file against
the data is never that witness: it reads the file, not a delivered picture. Passed, and holding every picture
that does not tell: the shot can pass, and the verdict names the witness. Absent, failed, without a verdict, or
short of one picture: NO VERDICT, with the number of pictures that do not tell and what is missing; never a pass
by them and never a fail. Where every picture tells, what such a row says changes nothing. No program of this
tree makes that row today, so today a right film whose pictures do not tell has NO VERDICT at the shot.
Beside the verdict the record reports what the file's own row would make of it (`joined`: every picture that
does not tell taken as shown, where each of them is also read within 1 px; `joined_any`: without that
condition). They are reports for a reader of the table and never the verdict: taken as the verdict they pass a
wrong film (below).
Things that are a class: where a member's pictures do not tell, the other members read `not told from X`, as the
class rule has it, and the row from outside does not give those back. That is stricter than the rule above and
is not built.
Measured before it was built, on the late pictures of right films with the shutter open (7,254 tested
pictures): the share of pictures that do not tell goes with the streak over the thing's own length: under 0.10 of
it 1 %, 0.10 to 0.25 9 %, 0.25 to 0.5 15 %, 0.5 to 0.75 54 %, 0.75 to 1 72 %, 1 and over 98 to 100 %. The rule as
it stands (every picture read must tell; the first step beyond 1 px) took the pictures' pass from 39 of the 41
such films that passed on this bench, and from 4 of the verifier's 4. Other forms were measured and not taken: the first step beyond 2 px (36 of 41; no source
for 2 px), nine in ten pictures telling (28 of 41; a picture that does not tell is no witness, so nine in ten is
no rule), the outline carried along the path (it flags 573 of the 2,452 pictures that do not tell and 322 of the
4,802 that do), the rendered streak as the outline (89 and 157), a limit on the streak over the length (no source
for a number).
On the trial, as built: of 101 right films with the shutter open in which a step moves a named thing more than
1 px, 60 passed before and 4 pass now (`tumble.s0.default.roll16_right`, `roll30_right`, `slowlarge.s0.blur.right`,
`slowlarge.s0.film.right`): 56 lose the pass by it (4 of them with the class rule, 1 with "every picture"), 41 had
none before. A shot whose only lack is such pictures asks for the row from outside: 137 cells in all (right
films, films late by a constant part of a frame, wrong films), 3,274 pictures. That is what the rule claims and
what it costs today: a right film with a fast small thing and an open shutter is not passed by its pictures
alone. By it 2 wrong films that passed as the pictures of the right file have no verdict
(`fastsmall.s0.mv3.bump3_0.1125`, `bump4_0.1125`), and 11 films late by a constant part of a frame lose the pass
(2 of them with the class rule).

Two measures, one pixel grid (the render's own pixels, square). The file's row holds its 0.5 px on the FARTHEST
of the eight corners of the thing's own box, where the thing has a box of its own, and else on the middle of what
is seen of it. The pictures' row holds its 1 px, and the two rules above hold theirs, on the SHIFT OF THE THING'S
PICTURE under its outline, which is the motion of the middle of its corners. The two are not one number: a ball
that spins as it flies moves its corners about twice as far as its middle (measured 7.0 to 7.8 px against 3.6 to
3.8 px on the same pictures). Every row says which it is (`by`, and "[px: ...]" at the end of its reason), the
table's heads say it, and so does the record's first sentence.

**The self-test.** On the frames of `--teeth` the data is read late, a deviation whose size is known without a
render. Every body this puts more than 0.5 px from its place must come out as deviating, and none that it leaves
within 0.05 px. It is made on the shot itself, every time. A self-test that was not made, that failed, or that
moved nothing far enough to show anything gives the record no pass.

**The record** (`RUN/truth/<SHOT>/truth.json`; `TRUTH.md` for a reader; `verdict.json`, `pictures.npz`,
`passes.log`: five files a shot; the passes themselves, a few hundred MB, are taken away). `kind: "truth"`, the
rows above (`what`, `led`, `verdict`, `px`, `frames`, `of`, `ok`, `shown`, `shown_px`, `shown_ok`, the reasons),
`selftest`, `binding` (what the row from outside was, where the shot asked for one: `asked`, `pictures`, `what`,
`ok`, `present`, `held`; and `frames`, written by the driver: which frames those pictures are), the reports
`joined` and `joined_any`, `made_with` (the thread count, and `tell`: the
late pictures' steps, the fastest thing and their seconds in the FIRST card's run of frames; the other cards'
runs can have other ladders, which the reader takes frame by frame from the passes), and the SHA-256 of the shot
file, of the data and of the delivered pictures it was made of. Its
verdict: *not as expected* when the file is not determined (a row `the file`: `not determined: a second writer`)
or carries a writer beside the binding of what the data leads (a row `the file`: `a second writer of what the
data leads`), whatever else the passes show and whatever thread count they were made with: found in the file,
not in a render; when a thing the data moves deviates, or the pictures show a thing or the standing scene
away, at another moment or moving otherwise. Where the search cannot tell what a writer of the file writes (a row
`the file`: `cannot be told: what a writer writes`) the record is never a pass: *no verdict*, unless another row
fails it. Passes made with another thread count than the tree's 10, or that do
not say with which, or that do not say the file was searched for a second writer: *no verdict*, whatever they
show (`made_with`, `file`). *As expected* is
earned, never left over: every thing the contract names that the data moves is faithful AND shown in the delivered
pictures where the render has it with its motion read inside the limits, in every picture read and each of them a
picture that tells (or bound by a row from outside that passed and holds it), there is at least one such thing,
the passes cover the whole shot, and the self-test was made and showed its teeth. The camera is a named thing of every
shot the data leads it in (unless the contract leaves it to its author): not told in the render, or its motion not
told by the pictures, and the shot has no verdict; the same where the file moves a camera no channel leads and
the contract does not leave it to its author, and where a thing changes within itself beside the data. A body
that is no named thing earns nothing and blocks nothing; it can fail the shot, and it keeps its own row where
it says otherwise than the named part of it. What the file moves beside the data is never silent: the record's
`says` begins with it (`head`: "THE FILE IS NOT DETERMINED: A SECOND WRITER of ..." or "THE FILE HAS A SECOND WRITER
OF WHAT THE DATA LEADS: ...", first of all; "THE CAMERA IS
MOVED BESIDE THE DATA ...", "THE CAMERA DEVIATES by N px ...",
"CHANGED WITHIN, BESIDE THE DATA ...", each with its size in the picture), so the short line of the table at
the top of PROOF.md shows it, in a report too.
Else *no verdict*, with what would give one (`needs`). A row that failed carries `reach`: "shot", or "set" where
the set's own program (`RUN/set/*.py`) names the datablock that moves the thing beside the contract (`reach_why`);
the record's `reach` is "set" when every failed row is the set's, and "file" where the file is not determined
or has a writer beside a binding (the set's programs do not change that: it is a fail of the file, counted apart). A report (`proof_truth: "report"`) carries
`judges: false`.

**What the record holds of the pictures it read.** One digest for the shot, `pictures_sha256` (the SHA-256 over
one line "frame:SHA-256 of its file" for every delivered frame, ascending by the frame's number: the number
`kit/truth.py digest_pictures()` gives), with the frames it covers (`pictures_frames`); and one digest a frame,
`pictures_each` ({frame: the SHA-256 of its file}). Its keys are text and stand in the order of the frames'
NUMBERS: a reader that makes the shot's digest from them orders them as numbers, not as text.
When they are taken: AFTER the reading, by ONE read of the files. The reader never holds a picture's bytes: every
picture is decoded by ffmpeg, which opens the file itself (`read_gray()`), in the reading processes
(`link_b()`). When they are done the driver (`drivers/truthrun.py shot()`) reads every file once more
(`frame_digests()`), makes the shot's digest from those same digests (`shot_digest()`), holds the row from
outside to it and writes both. A file exchanged between the reading and that read is therefore recorded by
bytes that were not read, and nothing notices. The kit's own command (`kit/truth.py verdict`) writes
`pictures_sha256` and `pictures_frames` by a read of its own, and no digest a frame.
What it covers: ALL delivered pictures of the shot that were found (the farm's frames of the shot,
`kit/proofs.py locate()`), read or not. With `--most N` the reader takes every k-th picture, and a frame the
passes do not hold is not read; both are in the digest all the same.
What a later reader gets from it: the proof takes the record only when the pictures it reads itself give the
same digest over the listed frames (`read()`); one picture changed since, and the record is "held against other
delivered pictures than this proof reads" and is not used, so the shot is owed its verdict. `read()` does not
say WHICH frame changed: it holds the shot's one digest. A reader that wants to know holds each file to
`pictures_each`.
The digest a frame costs no further read (the shot's digest took each file's SHA-256 before, and dropped it): 64
characters a frame in `truth.json` (17 KB for 240 frames). The read itself, measured on a delivered run (240
pictures of 960 x 540, 167 MB): 0.9 s the first time, 0.3 s the second; not measured at 3840 x 2160. To take the
digests from the very bytes that were read, the reading process would have to read the file, hash it and hand
those bytes to ffmpeg: a change of the reader, not built.
When the record is there: only after the operator's step (`drivers/truthrun.py RUN`, after the farm). A scene's
own run does not make it: it begins the proof task, makes the film, then collects the proof (`sched.py`:
`proofrun.begin`, stage `7-film`, `proofrun.collect`), and nothing there makes the passes. At the film stage
`RUN/truth/<SHOT>/truth.json` is not there unless an operator ran the step in between. A second reader can rely
on it only later, and has to hold it to the bytes it reads itself, as `read()` does.
Who makes the record: two ways, for the owner; nothing of it is changed here. (i) The operator's step, as today:
`drivers/truthrun.py RUN` on a node with cards after the farm. The scene never waits for it and no film is held
by it; until it has run the proof reports the record as missing. (ii) The scene makes the passes and the record
itself behind a key. It would stand where the proof task begins (`sched.py`: after `lookfarm.apply` and stage
`6b-qc`, so that `farm/out` holds the pictures that are delivered; beside `proofrun.begin`, before
`proofrun.collect`, which would wait for it), as a card task of the scene's own. What it costs, measured as the
operator's step on delivered runs with 8 cards to itself: a shot of 240 frames at 960 x 540 takes the driver 523 to 1,141 s on six of the seven runs and 4,702 s on the
seventh (`motbase/mb_fig`, 1,823 objects), 3,481 to 35,506 card-seconds (the table above), of which the late
pictures are 42 to 61 %. Not measured: the same inside a scene's own
run (the cards shared with the scene's other tasks, what the wait does to the time of the film), on fewer cards,
and at 3840 x 2160.

**In the proof** (`proof_truth`; `drivers/proofrun.py` reads `RUN/truth`, which is shown to the task read-only).
`""`: nothing is read, the proof is the one it was. `"report"`: each led shot gets the row "The render against the
data: SHOT" with the table, the picture's table gets a column with what the passes say of each named thing, and
nothing is judged. `"judge"`: the row has the record's verdict; a record that is missing or of other bytes than the
proof reads is owed a verdict (NO VERDICT); and the two rows are put together (`kit/truth.py compose()`):

- the two questions stay two. The render row answers "is the thing in the render where the data puts it"; the
  picture's row keeps the question only the delivered picture can answer, "does the picture move as the data says";
- a thing the contract names, that the data moves, and that the picture's row could not judge is *settled* when
  its render row is faithful AND the delivered pictures show it where the render has it, with the size and the
  moment of its motion read inside the limits (`settled` on the row);
- the shot's verdict is then made by one rule (`shot_rule()`), and only when the picture's record had none: not as
  expected when any region failed, named or not, or the camera's own finding is bad; as expected when every
  thing the contract names that the data moves has a row that passed, by the picture's own reading or settled
  here, and there is at least one; else no verdict, with the named things still not told in `owed_after`. A
  region of the grid earns nothing and blocks nothing; it can fail the shot;
- a truth record that does not itself say "as expected" (a thing in it deviates or is shown otherwise, or it
  owes something) makes no pass of the picture's row: the rows it settles stay settled, the row has no verdict,
  and `owed_after` names what the record holds (`the render: ...`);
- one statement on the camera: where the proof's own camera record has no verdict (a steady move beside the
  data, "a report") and the truth record's camera row holds that move against the data alone, the camera record
  takes the truth row's finding and says that it comes from the row "The render against the data"
  (`truth` on the camera record); it fails only where that row fails. A camera record that has a verdict is
  never changed (`camera_once()`);
- the camera withholds that pass (`camera` in `owed_after`) where its render row deviates, where the file moves
  it beside the data, and where it is not told or its motion is not shown, unless the picture's own exact finding
  (the file against the data) says the data alone moves it: an exact row is never replaced by a picture row. A
  camera the contract leaves to its author, and one no channel leads that stands still, withhold nothing;
- a row that has a verdict is never changed. Where the passes say faithful and shown and the picture's row says
  "not as expected", the row says that the two disagree, and its finding stands;
- regions of the grid are not settled: they are no thing.

**What it cannot see.** A file that is not determined beyond what the search reads. Where two writers set one
value, which of them a render plays goes with the render's thread count and can change from one load of the file
to the next (measured on an earlier version of this row, six wrong films whose file carries a second writer,
each checked four times with the check's own Blender at 1, 2, 4, 10 and 64 threads: caught / passed / no verdict
of 24 were 24/0/0, 24/0/0, 22/0/2, 20/0/4 and 18/4/2). The passes are a render of the file, as the farm's frames
are, and are only as determined as the file is. So the count is fixed (above), and a file in which the search
finds such a value does not pass and does not get "no verdict" in silence: the record has a row `the file`,
`not determined: a second writer`, with the value and its writers; it is not as expected (`ok` false, `reach`:
"file": a fail of the file, counted apart from the fails of a film), said first in the record's words, whatever
the passes show and whatever count they were made with (`file`: `determined`, `searched`, `writers`, `beside`,
`untold`, `search`, `sees`, `does_not_see`). On four kinds of plant (a curve in the scene's action through
a pointer path to the lens, a curve in the camera object's action, a driver in the scene, a scene curve on what
carries the camera) the search flags 48 of 48 planted files, none of 2,627 files without a plant (the files of
two benches) and none of the 7 delivered shot files. What the search does not read (above) it does not
find: such a file is rendered as it loads, and the row is only as determined as that. The row does not make the
passes twice and holds no two makes against each other (the frames of a shot are split among the cards, each a
load of its own, read for its own frames only).

A writer inside the led thing's OWN datablock (a driver on a led value, an NLA strip beside the action, a
constraint on a led object) is not a case of "not determined": one datablock, one order. Whether the passes
measure such a writer was asked by planted cells (a right unit of the bench, a led body's height moved by 0.15
within its own datablock, each plant with a right twin that leaves the value where the data has it). By the
measurement alone the strip was caught (the body deviates), but the driver and the constraint PASSED in the
file: the state "the data alone" of the passes keeps drivers and constraints, so the file's state and the
data's are one picture and nothing is measured; all three were caught in the delivered pictures of a right
file; the three twins passed. So the row does not rest on the measurement there: what
`channels.second_writers(leads)` lists beside a binding is refused (`a second writer of what the data leads`,
a fail of the file), switched on or not, by the same rule as the kit's lock. With it the three plants are
caught in the file and in the pictures. The cost: the three right twins are refused as files too (a right FILE
refused for a second writer that leaves the value where the data has it; not a false alarm of a tracker, and
never read as a pass). On the 7 delivered shot files the search lists no writer beside a binding, only what led
things hang on.
Two bodies that are not the same thing in the file and never show a like pose in the sampled pictures: the
look-alike row asks the other body as the sample shows it, and does not see that it would read as this one in
this one's pose; others at the frame's edge, or outside half to twice this body's size, are not asked. A thing that moves under a pixel a frame and is half a frame late: it is
within the tolerance of its place, and its motion says another moment only where the proof's own rule does (the
agreement at the lag better by 0.02); a slow, smooth move half a frame late passes here as it does there.
Where the one lag stops was asked by planted cells (right units of the bench with the binding itself moved, the
film rendered from that file; each film offered once as the file's own pictures and once as the pictures of the
right file). A binding 0.4 of a frame along its own path on one, two or three pictures (the camera's; a body's
before a camera that travels with it; a body's that crosses the picture's height and a fast small one, each also
under a rolling shutter): caught in the file in all 28 cells; as the pictures of the right file 8 are caught
(`shown at another moment`) and 20 have no verdict (`not at one lag`; `not in every picture` in the 4 where the
0.4 of a frame is 0.87 px in the picture; where the shutter is open or the bodies are one class also `not told
along its path`, `not told from` its like), none passes. The camera's binding on three pictures at half that size
(0.7 to 1.1 px in the picture): caught in the file, no verdict in the pictures (`not in every picture`); at a
quarter (0.4 to 0.6 px): caught in the file, passed by the pictures. At or inside the pictures' 1 px the pictures
do not see a move, the file does (0.5 px): the table "Wrong films that pass inside the pictures' 1 px" below; at
0.3 and 0.35 of a frame the pictures give no verdict. A body 3.5 px beside its path on one or three pictures of 96: caught in the file,
no verdict in the pictures (`not in every picture`). A lag that drifts from 0.4 of a frame early to 0.4 late
over the shot: caught in the file, no verdict in the pictures. None of these films passes as the file's own
pictures. The rolling shutter needs no lag by a body's height: six right films under it (read-out 16 and 30 ms;
a body that crosses 0.68 of the picture's height at 9 px a frame, a fast small one that crosses half of it)
pass, and their bumped twins read as above. A camera alone a quarter of a frame late, the whole shot, before
bodies that are on time: the file's rows of the bodies fail (a corner up to 2.75 px from the data's place),
because every row has its own lag and a body seen through the late camera lies on no one path of the data. The
tree's standard states no lag between rows; this row is stricter than the standard there, and whether such a
film is a right one is the owner's question. The whole state late by one constant part of a frame under half,
the case the allowance is for (14 films: a quarter of a frame early, a quarter and 0.4 late): the file's row
passes 12 and fails 2, both at the shot's first frame alone (a camera that travels with a body, 0.53 and 0.95
px: the passes do not hold the data's path before the first frame, it is extended from the first three frames);
the pictures' row passes none, 9 have no verdict (a late film is read by the second look, which confirms no
place) and 5 fail (a camera that travels sideways moves the near and the far regions of the standing scene by
different amounts at a lag, and all regions are held against one path; a fast small body 0.4 of a frame late
lies beyond the 12 px search; a body that turns as it goes is read further along its path than it is, a cause
read only in part). Those 7 are false alarms on right films: a limit of this row as it stands. A
thing that turns another side to the camera within the lag found: its pictures tell no place (above). A motion
under a pixel in the delivered pictures: its place is confirmed, its size and its
moment are "not told" (the picture's own row, read over many frames, is the witness for that). Two things that
look alike and were swapped: in the file the passes see it (each object has its own index); in pictures that
were made from another state than the file they cannot, the pictures of the swapped film are then the right
film's pictures. The rows of such bodies read "not told from OTHER" and the shot has no verdict (the witness is
that the delivered pictures were rendered from the file the passes read: the farm's own record of the file's
bytes). The likeness does not depend on gain, so bodies that differ only in how bright they are against the
same backdrop look the same to it. Whether a change the file gives a thing within itself beside the contract (a shape
key, a node tree, a part's own curves) was meant: the row says it with its size and has no verdict; the contract
has to bind it (a channel, or `rides`) before it can be judged. A thing that is one object, what its channel
drives, moved by curves on the object itself beside the data: that is its own motion and the row deviates. A
part taken off the thing and hung on something the data does not move is no part of the thing any more: where
the contract names it (`rides`, or a target) its row says so (deviates, or "not led by the data"); where nothing
names it, nothing here holds it. A rider or a part that a constraint or a driver moves: those stay in the state
"the data alone", so the two states agree; the tree's own check of riders (`kit/channels.py`) holds them. Passes
kept from before `data.carried` and the boxes that do not change with the shape were written do not say what
hangs on a part that moves by itself, nor show a thing all of whose parts change: such things read as
deviating. Through a lens that bends lines nothing is passed (above). Whether a camera move the file makes beside the data was
meant: the contract says so (`data.no_noise`), the passes cannot. A grade: tones are not compared. What is put over the picture after
the render where it covers no body and no region read. The edit, the retime, the encode and the sound: the frames
are read, not the film file (the telemetry film beside the run's film, and a check of the film file against the
frames, are the witnesses for those). A thing that is a volume has no row. With "every Nth picture" (`--most`), a
single picture between them.

**Wrong films that pass inside the pictures' 1 px.** Six films of the trial in which a thing was moved by less
than the pictures' own bound (bodies or the camera late on a few pictures; a small shape a frame late), offered
as the pictures of the right file (so the file's row reads the right file and passes). Every picture of theirs
is found by the first look within 1 px of the state's path, the shutter is closed (every picture tells), and the
row passes: the pictures' side cannot tell such a film from the right one by its own bound, and it does not ask
for the row from outside. Offered as the file's own pictures every one is caught by the file's row. A wrong film
that passes and is NOT inside the pictures' 1 px would be a fault of this row, not a limit; the trial has none.

| film (as the pictures of the right file) | what was planted | read in the pictures: the largest shift of the thing's picture in a single picture, px (limit 1.0) | the file's row on the same film as the file's own pictures: farthest corner, px (limit 0.5) | at the two sites | asks for the row from outside |
|---|---|---|---|---|---|
| `slowlarge.s0.mv3.bump3_0.1125` | bodies 0.1125 of a frame late on 3 pictures | BODY_a 0.12, BODY_b 0.31 | BODY_b 0.68 | P: passes; F: caught | no |
| `slowlarge.s0.mv3.bump3_0.225` | bodies 0.225 of a frame late on 3 pictures | BODY_a 0.24, BODY_b 0.68 | BODY_a 0.56, BODY_b 1.36 | P: passes; F: caught | no |
| `slowlarge.s0.mv3.bump9_0.1125` | bodies 0.1125 of a frame late on a tenth of the pictures | BODY_a 0.16, BODY_b 0.33 | BODY_b 0.72 | P: passes; F: caught | no |
| `slowlarge.s0.mv3.bump9_0.225` | bodies 0.225 of a frame late on a tenth of the pictures | BODY_a 0.30, BODY_b 0.71 | BODY_a 0.64, BODY_b 1.44 | P: passes; F: caught | no |
| `campan.s0.default.lagc_quarter` | the camera's binding 0.1 of a frame late on 3 pictures | BODY_a 0.59, BODY_b 0.50, camera 0.25 | BODY_a 0.58, BODY_b 0.52 | P: passes; F: caught | no |
| `follow.s0.rigt_skin_t0.3_r0.08.tshift_1` | the bone that shapes the thing one frame late | BODY_c 0.76, camera 0.16 | BODY_c 0.68 | P: passes; F: caught | no |

Two ways to hold them, for the owner; neither is built here. (i) The row from outside is looked at only where a
shot asks for it (as built): these films stay the limit of the pictures' side. (ii) That row is made for every
shot and its `failed` stands as a verdict of its own in its own check: a row that renders the locked file again
would call such a picture "another" by itself (a measurement at 0.1125 of a frame: the smallest signal 44
times the largest floor), whether or not this record asks. One job with the row `picture_origin` over these films is to measure
(ii); it is not run yet.

**A named thing with no channel of its own** (the verifier's probe: one named thing moved through a link, a constraint, a
driver, a bone parent, or by its mesh; wrong films: the channel a frame late and at 0.8 of its size, and the link
itself at 0.8 with the channel exactly the data's; each as the file's own pictures and as the pictures of the
right file). This row gives such a thing a data's place only where a bound channel reaches it; elsewhere its row
is `not led by the data` and the shot has no verdict. It never takes the thing's place through the link of the
judged file, so a wrong link is not passed, and not caught either.

| how the thing is moved | right film | channel late or at 0.8 (4 cells) | the link at 0.8 (2 cells) |
|---|---|---|---|
| a channel of its own (the control) | passes | 4 caught | - |
| the parent bone of a led armature | passes | 4 caught | - |
| a constraint whose own number the data leads | passes | 4 caught | - |
| an armature modifier under a led bone (its mesh) | passes | 4 caught | - |
| a constraint to a led thing; a child-of constraint | no verdict (2 films) | no verdict (8) | no verdict (2; one kind) |
| a driver from a led thing; a driver from a number of the scene | no verdict (2 films) | no verdict (8) | no verdict (4) |
| a shape key through a driver; a modifier through a driver | no verdict (2 films) | no verdict (8) | no verdict (4) |
| a shape key the data leads | no verdict | no verdict (4) | - |

54 wrong cells: 16 caught, 38 no verdict, none passes; 11 right films: 4 pass, 7 no verdict. With the pictures' row
beside this one, the cells that get no verdict from either are the 3 where the link itself is at 0.8 offered as the
file's own pictures and the 16 wrong cells of the two shape keys and the modifier through a driver; the armature
modifier is seen by this row alone, the constraints and the drivers by the pictures' row alone.
Why the armature modifier has a data's place and a shape key has none: the place is that of the evaluated object
(the data's values put on the channel's owner, the scene updated, the eight corners of the box of the evaluated
geometry through the camera); which things get one is a rule of membership (`kit/truthpass.py group_of()`): the
channel's owner is the thing or stands above it by `parent`; the thing carries an armature modifier whose armature
has a bone a channel drives; it is parented to such a bone; it is that armature. A channel whose owner is not an
object (a shape key, a number of the scene) forms no group, and a thing that reads a led object through a driver
or a constraint is not under it. The same box would move with a shape key; that was not run.
In the 45 cells without a verdict the record's sentence does not say that the named thing was not judged: it
counts "0 of the 0 things the data moves" and gives the self-test as the reason. The row says it (`not led by the
data`); the sentence and `needs` do not. They should name every thing the contract names that no channel moves as
owed and not told by this record, never a pass and never a failure (as the pictures' row says of a thing its mesh shapes),
with what would give a verdict (a channel of its own, or `rides`): not built, a change of the reader of its own.

**A named thing whose shape the data leads, under a camera the data moves** (the cells: the shape is moved by a
bone under an armature modifier or by a shape key, the bone or the key led by a channel; the camera travels by a
channel of its own; right films, and the shape's channel a frame late, as the file's own pictures and as the
pictures of the right file).

| how the shape is led | right film | a frame late, as the file's own pictures | a frame late, as the pictures of the right file |
|---|---|---|---|
| a bone under an armature modifier, full travel and reach | passes | caught (4.23 px, farthest corner) | caught (shown away, 3.21 px) |
| the same, travel 0.3 and reach 0.08 | passes | caught (0.68 px, farthest corner) | passes: read up to 0.76 px in a single picture, inside the pictures' 1 px (the table above) |
| a shape key the data leads (four sizes of travel and reach) | no verdict (4 films) | no verdict (4) | no verdict (4) |

18 cells: 6 right films, 2 pass and 4 have no verdict (`not led by the data`), none fails and none alarms; 12
wrong cells, 3 caught, 8 no verdict, 1 passes, inside the pictures' 1 px.

**The pictures that tell: what the test does not see.** The late picture is the WHOLE state late (bodies, camera
and lamps together): the test asks about lateness along the path and nothing else. Only the first look is
tested. The camera's row has no such test (the standing scene has no late picture of its own: "Every picture
read" is all it has). A medium the shot plays is not set late. Not tested: a thing that half a frame moves under
1 px, and any thing with the shutter closed (such a picture is taken to tell). Things that are a class: a member
whose pictures do not tell leaves the others `not told from` it, and a row from outside that passed does not give
those back (seen on `cross.s0.default.roll16_right`): stricter than the shot's rule, as built. The record holds
the NUMBER of pictures it asks the row from outside for (`binding.pictures`) and, written by the driver, WHICH
frames they are (`binding.frames`): the frames in which a picture does not tell, of the rows that ask
(`verdict.json`: `link_b.bodies[k].tell.frames`), listed only where their number is the record's own. Where the
two disagree no list is given and `binding.frames_why` says so (`binding_why` where the record asks for nothing
and the rows of the reading do). Which rows ask is the reader's rule (`kit/truth.py record()`); the driver says
it again in the same three lines (`drivers/truthrun.py asking()`), and a test holds the two together, on the
lines themselves and on every row set of the trial. The kit's own command (`kit/truth.py verdict`) writes the
count and no list. The delivered picture is what the
proof reads (`RUN/farm/out`); where a look pass rewrote it, a row that binds only the worker's picture
(`farm/plain`) does not bind what was read: the row `picture_origin` says "no verdict" for such a shot, which this record takes
as present, without a verdict, never a pass.

**Cost**, measured on delivered runs of 240 frames at 960 x 540 on 8 cards: 4.5 to 9 minutes for the passes (0.6
to 1.2 card-hours a shot; `solo` is half of it), 10 to 30 seconds to read all 240 delivered pictures on 40 cores.
The late plain pictures (only where the file's shutter is open and half a frame moves the fastest thing more than
1 px): they are plain pictures and cost as such. Measured on the seven delivered runs (one shot of 240 frames
at 960 x 540 each), each alone on a node with 8 cards by the driver as it is started, against the commit before,
which made no late picture:

| run | the driver, s (before) | the passes, card-seconds (before) | of them the late pictures | the plain picture on time | the ladder of the first card's run | the late pictures of a card's run, in plain pictures on time | pictures the record asks the row from outside for |
|---|---|---|---|---|---|---|---|
| `rellay/rel_marbles` | 994 (543) | 6,940 (3,908) | 3,226 | 332 | 10 steps, down to 0.00098 of a frame (fastest thing 1,101 px a frame, the cap) | 9.6 to 9.8 | 13 |
| `relpre/rel_kettle` | 883 (386) | 4,724 (2,630) | 2,097 | 989 | 2 steps, down to 0.25 of a frame (fastest thing 5.5 px a frame) | 0.0 to 3.0 | 34 |
| `relpre/rel_marbles` | 673 (495) | 4,532 (3,472) | 1,889 | 198 | 10 steps, down to 0.00098 of a frame (fastest thing 1,101 px a frame, the cap) | 9.4 to 9.8 | 14 |
| `relc2/rel_marbles` | 1,085 (596) | 7,474 (4,009) | 3,475 | 359 | 10 steps, down to 0.00098 of a frame (fastest thing 1,101 px a frame, the cap) | 8.8 to 9.9 | 13 |
| `motbase/mb_arm` | 1,141 (602) | 7,748 (3,968) | 3,785 | 386 | 10 steps, down to 0.00098 of a frame (fastest thing 1,101 px a frame, the cap) | 9.7 to 9.9 | 1 |
| `motbase/mb_clock` | 523 (253) | 3,481 (1,818) | 1,672 | 191 | 8 steps, down to 0.00391 of a frame (fastest thing 367 px a frame) | 7.7 to 9.8 | 240 |
| `motbase/mb_fig` | 4,702 (2,548) | 35,506 (18,434) | 21,776 | 2,189 | 10 steps, down to 0.00098 of a frame (fastest thing 1,101 px a frame, the cap) | 9.9 to 10.0 | 3 |

The seven together: 70,405 card-seconds against 38,238 (1.84 times), of them 37,920 for the late pictures; the
driver 10,001 s against 5,423. Without the late pictures the passes cost what they did (`relpre/rel_kettle`: 2,627 card-seconds against
2,630). A step of the ladder costs a little less than one plain picture of that scene (0.94 to 0.99 of it by the
cards' own seconds), so the late pictures cost the ladder's length times the plain picture, and the plain picture
is 9 % of the other passes on `rellay/rel_marbles` and 38 % on `relpre/rel_kettle`. The driver's seconds are the
slowest card's. The ladder is made for a card's run of frames (an eighth of the shot here) from the fastest thing
in those frames (`kit/truthpass.py`: the box middles of the tracked objects, frame to frame, in the file's state,
and no faster than the picture's diagonal a frame): no late picture where half a frame moves nothing 1 px (the
last card's run of `rel_kettle`), ten a frame at most at this size. On five of the seven the ladder is the longest a picture of this size can have (the cap: no thing counts as
faster than the picture's diagonal a frame, 1,101 px): what moves fastest there is no body but the camera's own
object or what it rides on, a box of no size at the camera's own place, whose depth is zero but for rounding
(-5.1e-7 to +5.1e-7) and whose projected point so passes the program's `w > 1e-9` on some frames and jumps from
frame to frame. The self-test's frames (where something moves fastest) are chosen by the same jumps. The tests
read far fewer steps than are made: on six of the runs 2,517 late pictures (a frame and a step) of the 12,240
made, none finer than 1/64 of a frame; 47 % of the late pictures are at steps finer than any step a test of their
run reads.
How the two readings compare: the same job form (8 cards, 96 processors), the same script and environment, the
driver started the same way, another node. In the reading of the commit before, other steps ran on the node
beside two of the runs (`rellay/rel_marbles` for 2 of its 9 minutes, `relpre/rel_marbles` for 6.7 of its 8.3), so
for those two the ratio is not of like with like (`relpre/rel_marbles` without its late pictures: 2,643
card-seconds now, 3,472 then); the others ran alone both times. `motbase/mb_fig` was read on another job and node than the other six (alone on its node, the
same script, tree and environment), because the two jobs that read the six were by then running other steps of
this work and a cost is measured alone on a node; its ladder has 10 steps on each of its 8 cards (the late
pictures of a card's run are 9.9 to 10.0 plain pictures on time). The logs of both readings say "1
processors here": that is `nproc` obeying OMP_NUM_THREADS=1 of the job's environment, set the same in both, and
no limit; the eight Blenders had the node's 96 processors and used about 2.6 each.
Corrected: this cost was first given as "about +6 % a step", from one scene of the bench (48
frames, a ladder of four: 38.5 s to 47.5 s for the passes). By the delivered runs a step is one plain picture,
which is 9 to 38 % of the other passes, and a card's run has up to ten.
Proposed and NOT in this tree (a key of its own, for the owner's review): a thing counts for the fastest move
only where something of its box can be in the picture, and the ladder of a card's run ends at the finest step at
which the reader would read some body of its own list on the data's path, asked of the reader's own code before
the passes are made. Projected from the kept data of six of the runs, with no render: late pictures 12,240 to
7,290, their card-seconds 16,144 to 9,940, every one of the 5,926 tests at the step and px it has today (0
coarser, 0 finer), the passes at most 0.89 of today's card-seconds. That is a projection, not a measurement.
The price on right films as the second reader counted it at the shot, on the version before this one (the verifier,
its own runs): bench 1 passes 78 of 361 right films (the base 34); no baseline is confirmed by the row;
`mb_clock` reads NOT AS EXPECTED. This change can only lower that count:
on this trial 59 of the 157 right films that passed before lose the pass (8 by "every picture" alone, 51 by
pictures that do not tell), 98 of 425 pass.
At 3840 x 2160 the passes were not measured. An estimate only: sixteen times the pixels, so up to sixteen times
the card time (10 to 19 card-hours a shot of 240 frames) when they are made at the delivery's size, which is what
the step does today.
The delivered frames, the film and every file of the run stay as they are: the step reads the run and writes
`RUN/truth` only.

**Impact and alternatives.** With the key off no line of the proof, of a prompt or of a run changes. With `judge`
a proof can fail or stay open where it passed, by design: a thing the data moves that the render puts elsewhere is
now seen whether or not a tracker can follow it. The step is the operator's command, run after the farm and before
the proof run (a scene's own proof task does not wait for it: it reports the record as missing, and
`python3 drivers/proofrun.py RUN` after the passes makes the report with it). Two other places were weighed and
not built: a second task with a card that the scene hands out beside the proof task, which the proof task waits
for (no operator, but the scene then owns a card task whose failure must never hold a film); and the passes made
by the farm's worker in the same Blender that renders the frame (the cheapest and the surest that it is the same
state, but it changes the farm's worker, the one program whose output is the delivered picture).

**A right film whose pictures do not tell: the alternatives, for the owner.** Measured, not proposed.
1. As built: every picture read must tell, else the shot has NO VERDICT and names the missing witness. Price on
   the trial: 56 of the 60 right films with an open shutter that passed (the verifier's 4 of 4), and 11 films late by a
   constant part of a frame.
2. The file's row stands in for the pictures that do not tell (`joined`; without the condition that each is read
   within 1 px: `joined_any`). The record reports both and neither is the verdict: as the verdict `joined` passes
   2 wrong films (`fastsmall.s0.mv3.bump3_0.1125` and `bump4_0.1125`:
   pictures 0.1125 of a frame late on three frames, offered as the pictures of the right file; the file is right, so its row passes, and it has read no delivered picture). Not offered as
   acceptable.
3. The farm's record as the witness: it says what the worker was ASKED to render (frame, shot, the plan's file
   digest, the picture's SHA-256), never what it rendered (a reading of the farm). A row over records alone can
   fail or be absent; it cannot pass anything for these pictures.
4. The frames rendered again from the locked file and held against the delivered ones by the base's own rule
   (`kit/qc/again.py`: a block's mean difference <= 0.75 codes and no pixel at 255). Measured on two of
   the verifier's films (a fast small body with the shutter open, a camera pan with it closed; pictures 0.1125 of a frame
   late on three frames; two nodes): the right file rendered again differs from itself by 0.005 codes in the worst
   block with a fixed seed and no limit, 0.060 to 0.097 where a time limit or the noise threshold ends the render,
   no pixel by more than 1 code, 48 of 48 pairs "the same"; the late picture against the repeat of the right file
   3.1 to 7.7 codes (shutter open: the pictures this reader cannot tell) and 21 to 23 (closed), 24 of 24
   "another". It is to be built as a row of its own (`picture_origin`, its own key) whose result comes to
   this record as `binding.json`. Its limits: it cannot catch what the same renderer and the same file reproduce
   (a setting in the locked file that moves time: only the file's row holds that); the look pass is not part of it
   (above); not shown: other scenes, a smaller lateness, 4K, other cards, cards that stop at different sample
   counts.

## The character of the picture's motion

    python3 kit/proofs.py character DATA --camera cam --fov 100 --points 960,540,far 1060,935,1.0 [--carrier body]
            [--frames A:B --frames-before N | --seconds A:B] [--fps 24] [--rate 30] [--size 1920x1080]
            [--reference PACK] [--cutoff 1 --bands 1:2,2:4,4:8,8:] [--out DIR]

How a point of the picture moves, as an eye judges it (the table of `proofs.character(track, fps)`): the swing
faster than once a second as RMS, 99th percentile and largest; the share of its power in bands; its likeness to
itself after 0.1 and 0.2 s; kurtosis; the line it lies along; the
range of the slow part; the step from frame to frame; and the same for each half of the take. The track is either
predicted from the data with numpy alone (a camera's pose channel, a field of view, points with depths: seconds,
before anything is built or rendered) or measured on frames by the picture check. `proofs.compare_character(a, b)`
sets two beside each other with words on what differs, as shares of the picture height; it never passes or fails
anything.

**The table describes motion, and the proof does not judge by it.** No row of it is "as expected" or not, and
nothing in the proof passes or fails on likeness to footage. A comparison with measured footage is a report a
film may ask for (its pack holds a measured film, or `--reference`).
The split and the bands are taken from no film: the split is once a second (`cutoff`, the same second the
camera's comparison and the step rates use for "fast"), the bands are octaves from the split up to half the
pictures a second, the fastest swing a row of pictures can show (1-2, 2-4, 4-8 and above 8 at 24 or 30). A film
that wants others states them (`bands=[(lo, hi), ...]`, `--cutoff`, `--bands`).

The method is plain (the fitted line taken out, a plain transform, the part under the split slow and the rest
fast, a Hann window for the bands), so the same numbers can be computed for any footage. A pack with
`clip/measure/shift_<region>.npy` (the steps from frame to frame as its tracker gave them: place(i) -
place(i + 1), down counted positive) and a `measure.json` beside them that states `fps` and `height` of that film
(without the statement nothing is set beside, and the log says so: no rate is assumed for footage) is found by
the proof run in `RUN/ref` (or config `ref`). The report then
has, for the region of each led shot that goes with the data best: what the data predicts, what the frames show,
the two beside each other, and the measured track, brought to the reference's rate, beside each region of the
reference film.

Limits: a track under 2 s says nothing. The proof run measures on stretches of at most 120 frames in a row
(5 s at 24), where the bands are coarse; the command on the data gives the whole take. Moments are sampled, not the
mean over an open shutter. Ranges, the largest step and the kurtosis are made by one or two events and grow with
the length of a take.

## The telemetry film

    python3 kit/telemetry.py film DATA_FOLDER --frames 1:240 --out DIR [--frames-before N] [--beside FILM.mp4]
            [--channels a,b[2]] [--gauges lever] [--events contact] [--window 8] [--size 1920x1080] [--place under|right]

A strip chart that scrolls under a fixed mark for the present moment, one row per channel with its value now, a
bar for each gauge, and a lane of event ticks with their kinds. Alone it is 1920 x 1080; with `--beside` it is a
band under the film (1920 x 480) or a panel right of it, joined with the film's own sound. Frame f of a shot with
N frames of earlier shots before it is the moment (N + f - 1) / fps of the scene (`--frames-before N`); where the
data does not reach, the curves end and the value shows `-`. No plotting library: `kit/telemetry.py` draws into
NumPy arrays and writes PNG files. FFmpeg encodes the video.

## What the picture can show (`proof_evidence`, `proof_lens`; both off by default)

A verdict on a region of the picture is worth what the frames can show of that region's thing. `kit/proofsee.py`
asks that first, for each region and each pair of frames, and `kit/proofs.py picture(evidence=True)` uses it:

- the thing: the place the track predicts is inside the frame, inside the box that was made for a named thing, and
  the step is shorter than half the box (a correlation in a box cannot read more); with `--see` the tracker also
  writes how much of the region's points are behind something and how far their steps lie apart. Pairs that fail
  are left out of the comparison; fewer than 8 left: nothing can be told.
- the picture: the least step the content and the noise of the box can show, whoever reads it (sqrt(2) x noise /
  sqrt(sum of squared gradients)); the predicted motion must be 2.12 times that (what agreement 0.9 asks of a right
  film).
- the reader: the predicted steps painted on the frames themselves, and made-up steps of 0.02 to 4 px, read by the
  check's own reader: where it does not return them by the check's own rule (agreement 0.9, size 0.9 to 1.1) its
  verdict on the real frames proves nothing (`limit` in the row is the least step it resolves there); and a second
  reader built another way (least squares on gradients) must agree with it on what is judged.

A region without the evidence reads `cannot be told from this picture`, with `why` and `ask` (a box that travels
with the thing, an id pass, a closer border render, frames with a new seed, a longer stretch). It counts as not
confirmed. A size is a verdict only with its band, three of its standard errors to either side: a row passes with
the whole band inside the limits, it fails as "the data's motion at another size" with the whole band beyond one
of them, and a size between the two cannot be told. A named region's `cover` counts the rays that hit the named thing; a region whose box held no pixel in any
pair says so. With the key on a shot passes only when every thing the contract names that the data moves has a
row that passed: regions that are no named thing never earn a pass, one failing row fails the shot, and otherwise
the shot has no verdict (`named` in the result: `things`, `passed`, `owed`). What the file's paths say against the
data's ("moved by something else" by the paths) does not rest on what the picture shows of the thing: it is asked
first, on every pair of frames in which the picture gave a measurement (six at least), in the regions the data
moves, and stands.
No limit above is changed.

`proof_lens`: the kit's bent lens (`camera_kind` action, dash, security) is a Cycles polynomial fisheye in the
render itself; `kit/camlike.py` has its model both ways. With the key on the boxes' rays go through `camlike.ray`
(`prooftrack.py --lens-rays`) and the track says `lens_rays`. With `proof_picture` unset, the picture alone
cannot pass or fail a region through a bent lens. The shot stays “not checked” unless the path
comparison fails. With `proof_lens` enabled, the check compares each region's path in the file
with its path from the data through the same rays. A region the file moves beside the data
fails the shot (the first half of “moved by something else”, where
the file adds a tenth of the data's own motion or more). Two limits: the two paths are compared only
over the pairs of frames in which the picture gave a measurement (six at least), and a region fails only where the
data moves it in the picture, so a thing that the data holds still and the file moves is not failed by the key; a
file that adds less than a tenth (a thing moved aside without a change of its steps, a path 1.05 times as large
under a standing camera) stays "not checked". A file that is the data's cannot fail by it,
and nothing passes by it: a wrong camera or a wrong lens in the film alone, with a right file, is not seen here
(that is for a check that reads the render). The model is the render to 0.04 px in a landscape frame; in an
upright frame its corners are off by up to 1.8 px (security). A panoramic camera that is not the kit's stays
"not checked" without that comparison. For the kit's lens, adding `"proof_picture": "exposed"`
to `"proof_lens": true` also enables picture verdicts, as described under “A lens that bends lines”
in “As exposed”.

Before a frame exists: `proofsee.picture_motion()` gives a target's motion in the picture (px a step, travel,
size, share of the frames in view) from the data's places and a camera, with the open shutter's share, and
`proofsee.seen()` says whether the check can resolve it (FLOOR 0.02 px: not looked at; READER_LIMIT 0.3 px: the
present reader). What a viewer can see is a second limit, which this package does not state.

## From the tested frames to the film (`master_frames`, off by default)

The proof reads the farm's frames (`farm/out`; its list names that folder as the run lay when the proof was handed
out); the film is encoded from them in the film stage. Between
the two nothing but that name joins them, and the stage's own check of a master (`master.check`) counts its pictures
and reads its tags and its size. `filmwork/masterframes.py` says, for each master, whether its PICTURES are the frames the film
is declared to be. It is a statement about the pictures: the sound of a master is not held by it, and its sentence
and the delivery's line say so. What holds the sound is the film stage's own check, once, right after the encode
(`master.check` with the sound: a sound stream is there, it has 2,000 sample pairs for every picture, it is not
silent when its source was not): its length and its presence, not its content, and nothing reads the sound of a
master again after its stage. For the pictures:

- the declared list: every frame of every group of `farm/plan.json`, in the plan's order (a scene's own film), or
  `film/edl.json` (a film of several scenes, extra frames of a shot included); each picture with the SHA-256 of
  its file, what its receipt names, and whether the proof named it;
- the list against the contract: a scene's farm plan is held against the shots of `hand/contracts.json` (the same
  shots in the same order, of each the frames 1 to the number the contract names). A plan one frame short gives a
  film that is the plan's pictures to the bit and is not the declared film: the statement is then false and names
  the shot and the frame. A run without a contract is never true (its sentence says that it is about the plan
  alone); a film's list is its cut: its statement is about the cut and never about the scenes' contracts, and its
  sentence names each scene's own statement beside it (true, false, none on record), read from the scene's
  `film/masterframes.json`; where a scene's is false the film's sentence says so;
- the list against the proof's list: every picture of the farm that the proof read (`proof/SPEC.json`) must be in
  the scene's list. A picture the proof read that the list does not have is counted (`tested_not_listed`) and
  named by shot and frame, and the statement is false: the film lacks a frame that was tested, whatever the plan
  and the contract say (a film and a plan one frame short, with no contract, are false by this alone). A run
  without a proof has nothing to hold the list against, and its sentence says so; a film's cut is not held against
  the scenes' proofs (a cut may leave frames out);
- the pictures as they stood at the hand-out: a proof is handed the NAMES of the farm's pictures and reads them
  when its task runs; neither its list nor its record holds a digest of a picture. With the key the stage writes
  the SHA-256 of every listed picture once, on the line directly before the proof's hand-out (after the look
  pass and stage 6b-qc; with or without a proof), into `RUN/film/masterframes_pictures.json`, and a scene's
  statement holds each listed picture as it lies against that record. Equal: held, whatever the files' times say
  (a run that was copied or touched reads as it did). Not equal: the statement is false and names the frames;
  where `farm/look.json` says that the look was applied or taken off after the record (`lookfarm.py apply RUN`
  by hand after a failed pass, `lookfarm.py restore RUN`), the sentence says that, its time, and whether the
  proof's list carries a time before that order: the film is then of the pictures as that order left them and
  the proof was handed the pictures as recorded, which is the order's doing and not a fault of the encode. A
  run with a proof and no record (made before the record was kept, or the key set after the hand-out) is never
  true: null, "nothing recorded what was handed". A run without a proof and without a record reads as before.
  The record is written once: a scene that is started again reads it and writes nothing; where it is not there
  and the proof's list was already handed out, or the film stage has ended, none is made; a redo that takes the
  film away takes the record with it. The files' times decide nothing: `changed` in the record counts the files
  newer than the proof's list, a fact and no ground. Limits, by name: the record says the pictures as they stood
  when the stage first reached that line, and no more; what was exchanged before it is held only where the check
  that judged the pictures records what it read (the seam with the proof's record and with stage 6b-qc's: not
  built). So a stop before that line, an exchange with the receipts written again, and a restart leave a record
  of the exchanged pictures, and the statement is true of them. It is the stage's word about what was handed
  and not the proof's about what it read: a picture exchanged between the hand-out and the proof's reading and
  put back before the film is not seen. After an order by hand that changes `farm/out` the proof is not handed
  out again (not built). The record itself is held against nothing: it is read as it lies. Two limits follow,
  by name, each held by a row as it is: a hand that exchanges pictures and WRITES THE RECORD AGAIN with their
  digests reads true, with no line in the delivery; and in a run WITHOUT a proof a hand that exchanges pictures
  and TAKES THE RECORD AWAY gets, at the next start, a record made anew of the exchanged pictures, and true
  (with a proof no record is made again and the statement is null). By the rule of `node/box.sh` (the file
  system is shown read-only, a task writes its own work folder) no session and no code task can write the
  file: these are hands outside the run (no row of this package tries it). So what the record confirms says
  what it rests on, "every listed picture is the picture the run's record names
  (film/masterframes_pictures.json, as it lies; N, each by its digest): the record is the stage's word of the
  pictures as they stood before the proof's hand-out, and it is itself held against nothing". It stands
  last in a sentence, after the sound's: the delivery's line keeps the first 900 characters of a sentence and
  the whole sentence is in `RUN/film/masterframes.json`;
- names inside the run: the film's list, the proof's list and the links the film stage gave the encoder (`film/seq`)
  are held against each other by the NAME a picture has inside the run (`farm/out/1001.png`: its path counted
  from the run's folder, no link followed), not by the place the run lies in. A run that was moved, copied,
  adopted or read from an archive holds the same pictures under the same names and reads as it did; the folder
  the proof's list names, where it is not this run's `farm/out` as it lies now, is said in the record and never
  judged. A link of `film/seq` is read by where it points, and that place by its name: the link of picture k
  must point at a file whose path ends with the name the list has for picture k, and all links into one and
  the same folder. Limits of that rule: links into a folder that holds OTHER pictures under the same names are
  taken for the list (no true follows from the links: a master is true only by packets that equal a fresh encode
  of the list's own files), and the proof's pictures are held by their names, not by their bytes; links into two
  folders are not the list whatever those folders hold, so a right film made that way is refused, never passed.
  One way a run comes to that, named and not cured: a copied run whose film stage ran again in the copy, with one
  shot kept by the graphics lane and one not. The links of the kept shot point at the print folder as the lane's
  record holds it (the old place), the others into the copy's `farm/out`: two folders, and the statement is false
  of a film that is its list to the bit (the row in `tests/more/master_frames_prints.py` prints it);
- the quality: x264 writes the quality it encoded at into its stream (`crf=`). Where that tag is there and names
  another number than the stage encodes this master at (compared as numbers), the master was not made by the
  declared steps: the statement is false with both numbers, whatever its pictures are. Where the stream carries
  no tag that can be read, nothing is known of it: the master is not shown, and the sentence says so. The tag is
  read, not measured;
- `exact`: the list is encoded once more with the stage's own encode and the number of threads the master's
  encoder wrote into the file (an x264 stream depends on that number), and the packets of the two picture streams
  are compared. Equal packets: the pictures of the master are those pictures through the declared steps (one scale for the whole
  frame, the colour conversion, the fades, the encode), to the bit, with no tolerance;
- the presentation: equal packets say what the file holds. What a player shows of it the file also tells beside
  the packets, in its index: an edit list, a matrix, a cropping or a stereo box, a second picture track. A master
  is true only where its presentation is the plain one (the decoded pictures in order, whole, once), read two
  ways beside equal packets, each like against like with the fresh encode. The file decoded as ffmpeg's defaults
  read it (its edit list, its matrix and its cropping applied) must give the pictures the encode gives so, in
  number, times, size and pixels: else the statement is false, with both numbers and sizes. And the file's own
  index, read from its bytes whether or not ffmpeg applies it, must say of the picture track what the encode's
  says (the movie header's rate and matrix; the track header's matrix, its size and whether the track is switched
  on; the edit list; the sample entry and every box in it) and hold no box and no track that the encode's does not
  hold (the tables that say where the packets lie aside): else the master is not shown (null), and the sentence
  names what the file tells. The sample entries are read whole: the entry held against the encode's is the one
  the track's chunks use, and a track with another number of entries than the encode's one (by the table's count
  or by what it holds), or whose chunks name another entry or more than one, is not shown, an entry that no
  chunk uses included (a player reports what it says). The lengths the movie, track and media header state are
  held against what the samples of the picture track hold: a header that states less than the samples by more
  than its rounding, or states none, where the encode's does not, is not shown. The rounding is one tick of the
  file's movie scale and one of its media scale, and never more than half a picture at the rate the stage's own
  encoder is told (`LENGTH_PART` of `1 / master.FPS`; read from no file). A file states its own scales, and one
  that states a movie scale of one tick a second buys no second of rounding by it: no header that states one
  picture less than the samples hold, or less than that, is passed, whatever scale the file states. The seconds
  of an edit are held by the same bound. The picture track's own two headers (track and media) are held the other
  way too: one that states MORE than the samples by more than that rounding is not shown. The movie header is
  held only where it states less (a movie is longer than its pictures where its sound is): a movie header that
  states more reads true. The movie's time scale itself is held against nothing (a right file of another muxer
  states another). The price of the bound: a right film whose file states a movie scale coarser than half a
  picture, and whose length is no whole number of its ticks, reads no verdict (null) and never true: its headers
  and its edit round by more than the bound, whichever way they round. The sentence on a length gives what the
  header says and what the samples hold in seconds to three places, and the difference in the header's own ticks
  with its scale ("127 of 1,536,000 ticks a second short"): two lengths that print alike would tell a reader
  nothing. The fixed part of
  the sample entry is held field by field (its size, resolution, depth, the name its encoder wrote of itself, the
  pictures a sample, the data reference, the bytes that name nothing) and the sentence names the field that
  differs and none that is equal. A master encoded by another build of the encoder reads no verdict (null): its
  sample entry names another encoder, where nothing else of the file differs, and it is not shown to be this
  install's encode; nothing is widened to take it. (A master of other packets is not shown in any case; what its index tells is put
  into its sentence all the same.) The size of the first picture as ffmpeg's defaults read it is held against the size
  the contract's resolution gives, as the film stage's own check holds it. These readings take a true away and
  never give one. A film in fragments, or one of another container under the name `.mp4`, does not have the
  plain index of the stage's encode and is never true: a right film in such a file is refused, not passed (no row
  of the tests makes such a file). Not read: the text of the
  movie's metadata, the file's brands; of the track header its layer,
  alternate group and volume; the media header's language, the handler's name, the graphics mode of `vmhd`, the
  data reference (each of these boxes is held by its presence alone); a second track of sound; what a particular
  player does of its own; and what a player makes of what the stage's own encode tells it too (its edit list of
  the whole length, its colour box). Limits of the rows on these readings, by name: no row is on a film in
  fragments or in Matroska; the chunk table of two entries is made by adding a row to the encode's own table, and
  the sample entry of another build of the encoder by writing that build's name into a copy of the encode (no
  second install of ffmpeg is used by the tests); a MOVIE header that states more than the samples is not told
  (the picture track's own two headers are), and the movie's time scale is held against nothing; a right film at
  a movie scale coarser than half a picture whose length is no whole number of its ticks reads no verdict; layer
  and alternate group are not read; and where the film stage finds a master of another size than the contract's,
  with `finish_retry` 0 it has no second try (`filmwork/deliver.py`);
- whether or not the packets are equal, what else is compared: the number of pictures, the time of every picture
  (k / 24 s), the nearest declared picture to every decoded one (a picture missing, twice, a place early or late,
  two exchanged), whether it is nearer to the same encode of another version of the frame that is still on disk
  (`farm/plain`, `farm/qc-before`; asked where the encodes of the two versions lie further apart than the master
  lies from the nearer; the sentence then says how many ENCODED pictures of the master lie nearer to the other
  version's encode, and beside it in how many files the two lists differ: an encode carries a changed picture
  into the pictures around it, so the first number is the larger, and neither says "that many pictures are not
  the declared ones"), and where the picture lies against the encoder's input in px, whole and in tiles. A
  picture that lies elsewhere than the fresh encode's is a finding only like against like: when the fresh encode
  was made with the number of threads the stream names. With another number (a stream whose tag cannot be read, an
  encode a caller made with its own number) x264 leaves a picture of little contrast, one inside a fade, at
  another place by more than the floor (a right master of 24 threads against an encode of 34: one picture 0.442
  px off where the encode's largest is 0.377); that is then said with its numbers and the reason, and no verdict
  is made of it: the master is not shown, never passed. The price: a master with no readable tag of its threads
  whose pictures are moved, their number and order right, is not shown and not failed (a picture missing, twice
  or out of place still fails without the tag). What
  is NOT compared without equal packets: whether a picture is the declared one itself. A picture changed by less
  than it differs from its neighbours (a patch in it, another brightness, a version that is not on disk) is
  nearest to its own place and lies where it should;
- what the encode itself costs, in the units a check of motion works in (`level`, `px`): no verdict is made of
  it. A verdict about motion smaller than what the encode moves a picture by is a verdict about the farm's
  frames, not about the master;
- a film that holds prints of the graphics lane (config `design`: for a shot whose graphic was kept the film
  stage takes the lane's print of each frame in the place of the farm's picture, and `lanes/kept.json` is the
  lane's index of those shots; a film of several scenes takes them the same way). The list holds the prints where
  the stage took them (by the index, and by the stage's own links where it left them: a shot the index names
  whose links are all the farm's pictures holds no print; the record names it in `prints_not_taken`, and the
  sentence says "the film holds them without the graphics" only where every master read was shown to be that
  list: the links say what the stage was given, not what the film holds), so a master is held against the pictures its stage was
  given, to the bit, and a wrong master is found (the farm's own pictures of such a shot are one more version on
  disk, "without the graphics"). What is held of a print: it is the file its receipt names, and the receipt names
  the farm's picture as it lies now, the one the proof read, as its plate. What is NOT compared: where and how
  much a print changed its picture (the lane verifies that once, when it prints). So such a statement is never
  true: it is null, and the sentence names the shots, the frames and what was held. A print that is not there or
  not in the run, that has no receipt, whose receipt names another plate, or says that nothing was printed and
  names another picture than its plate: null, "NOT SHOWN", and no master is read (the sentence counts every such
  print; the record's list holds the first 200 and `prints_unheld_n` the number). Where the stage's links are the
  farm's own pictures of a shot the index names and the lane's print of one lies there with its receipt, the
  receipt's plate is held against the farm's picture as it lies: a picture that is not the one the lane printed
  on is not held (null, `prints_not_taken_other`), by that digest and by no clock; where the lane left no print
  or no receipt the shot stands on the farm's receipts like any other. A run read WITHOUT the stage's links (no
  `film/seq`): the stage writes which pictures it was given nowhere else, so a shot the index names is listed as
  the lane's prints, as the index says, and nothing tells whether the stage was given them (it takes the farm's
  own pictures where the lane failed). A master that is the list with the prints reads as with the links (null,
  above). A master that is not that list is held against the farm's own pictures of the same frames too, the
  prints as one more version on disk: where that finds no difference there is no verdict (null: "nothing else
  tells whether the stage was given the graphics lane's prints or the farm's own pictures"), never true; a master
  that is neither list stays false. Limit, by name: ONE wrong film reads no verdict by this rule where it read
  false before: the lane was fine, the stage was given the prints, the master is without the graphics, and
  `film/seq` is gone. On disk it is the right film of a failed lane, and nothing on this line tells the two
  apart. NOT VERIFIED on a film of a
  real run: the rows are on a scene the test makes, with prints and receipts as `kit/onpicture/onpic.py` leaves
  them.

`ok` is true (the packets are those of a fresh encode, the plan is the contract's and the list has every picture
the proof read, and each master's file presents its pictures plainly: to the bit), false (a difference was found,
and which) or null: NOT SHOWN. Either the film holds prints of the graphics lane (above), or the run has a proof
and no record of the pictures as they stood at its hand-out (above), or the run has no links of the film stage and
its master is not the list with the prints (above), or the tool a film is read with (the site's ffmpeg) is not
there or does not start (it is tried once before a film is read; the film is then NOT READ, the sentence and the
record's `tool` name its path; a film the tool ran on and could not read is false), or the packets are the
encode's and the file's index tells a player more than
the encode's does (the sentence names it; what a player shows of it was not compared), or the packets are not
those of this install's encode; the
number, times, order and place of the pictures are right, and the content of each picture was not compared. The
sentence says that and no more, with what was measured and no verdict made of it: how many times as far the
master lies from the declared pictures as a fresh encode does (the median, the most, and in which picture; the
same in the 4 x 8 parts of a picture, where a patch in one picture shows and the whole picture hardly does), and
what the stream names of itself (no quality that can be read; another number of threads than the encode it was
held against). No limit is set on those numbers here.
`python3 filmwork/masterframes.py RUN
[--selftest]` reads a finished run and writes nothing into it, and ends with 0 where `ok` is true and with 1 for
false and for null alike (a film that was not read for want of the tool: 1); `--selftest` also encodes films made wrong on purpose
from the same pictures (a picture dropped, repeated, a slip of one place, a retime of 0.9, two exchanged, a
pixel's shift, another version) and says what the statement finds of each. With `"master_frames": true` the scene
writes the record of the pictures before the proof's hand-out (`RUN/film/masterframes_pictures.json`) and
does it after its film stage: `RUN/film/masterframes.json` (per shot a row `frames:<sid>`, with the identity the
dependency records give the shot's frames, in `carry`), and one sentence in `film/delivery.json` when the plan is
not the contract's, when the list lacks a picture the proof read, when a listed picture is not the recorded one,
when a master is not its frames, or when it was
not shown to be them (the sentence says what was compared and what was not). Tests: `tests/more/master_frames.py`, and
`tests/more/master_frames_told.py` for the files that hold the declared packets and tell a player something else,
`tests/more/master_frames_prints.py` for a film that holds prints of the graphics lane,
`tests/more/master_frames_handed.py` for the record of the pictures at the hand-out.

## Whether the delivered pictures are the render of their file (`picture_origin`, off by default)

The film is the listed pictures (`master_frames`), each listed picture is the file its receipt names, and the proof
says that the file's state is the data's. None of the three says that a PICTURE is what the renderer makes of that
file at that frame: a picture rendered at another time of the shot, under a receipt that names the right frame, gets
through all three wherever the picture does not tell where along its path a thing is (the file's shutter is open).
`filmwork/pictureorigin.py` is that link, as a check of its own beside the others. It decides nothing about a shot:
it writes a row that a reader of the proof may take.

It holds the frames it is HANDED and names them; never every frame by itself. Handed are the frames a truth row
asks for (`RUN/truth/<SHOT>/verdict.json`: the pictures of the things whose only lack is that they do not tell where
the thing is), the frames of config `picture_origin_frames` and, on the command line, `--frames`. Two levels:

| level | what is read | what the row can say |
|---|---|---|
| `"records"` | the receipt beside each delivered picture, the farm worker's journal, the farm plan and the shot's file as it lies | failed (a record names another file or another frame, a picture is not its receipt's, is a link or has another size) or absent: records that agree are not a witness of the render |
| `"render"` | the same, then the frames rendered again from the plan's file by `kit/qc/again.py` (the farm worker's lines; one card task), each held against the delivered picture by `checks/qcact.py same_picture()` | NOT OFFERED at this head (next paragraph): failed by a record as at `"records"`, else absent with the sentence that the level is not offered. As built: passed, failed or absent |

**Level `"render"` is not offered at this head.** With the key at `"render"` the records are read as at level
`"records"`, nothing is rendered again, no task is handed out, and a shot whose records agree has no verdict (`ok`
null) with the sentence `level "render" is not offered at this head: no frame was rendered again and nothing is said
of the pictures (offered again when the repeat by the time column of the worker's log is in)`; the delivery has its
line. Why: a frame that the render's time limit ended comes back at another sample count each time, and the rule
then read a RIGHT film false (a verifier's runs: the same file on the same card in the same job, two of five
readings true); where a frame's render came back black the row passed on the other frames; and a row laid by hand in
`RUN/pictureorigin/plan.json` with state "passed" was taken as it lay. Until the repeat by the time column is in,
everything this section says of a render (the second row of the table, "passed", "failed" by a picture, the bound
of frames, the cost, the task, the plan of the hand-out, the three command lines) describes lines that stay in the
file and that NO program of the tree calls (`plan(again=True)`; sections 4 to 7 of the test keep them from rotting
and say nothing about a run). A state that lies in a file of the run is not taken: `collect()` reads the rows from
the run's records when it is called and does not read `RUN/pictureorigin/plan.json` back (`begin()` still writes
it, a record of what was read then); `read()` says passed only of a row it judged itself from frames that came
back; the command line reads no plan from a file (`--spec` and `--again` end it with 2). A value of the key that is
none of its words still raises in both calls (the scheduler goes on), and `collect()` first writes the delivery's
line (`picture origin`) with the value, so that a reader of the run finds it said.

The measure and the bound are the quality check's own for "the same picture" (no block of the picture differs by
more than `SAME_TILE` codes on average and no pixel by the whole range); this module has no number in the
comparison. A shot's row is one of three states:

| state | when | `ok` in the row |
|---|---|---|
| passed | every frame the row holds came back as the delivered picture | `true` |
| failed | a frame came back as another picture, or a record names another file or frame; the frames are named | `false` |
| absent | with its reason: no frame was handed; a frame has no receipt or no picture; the delivered pictures carry the film look (`film_look`); graphics lanes are on, or a lane kept the shot; a continued scene (its frames were adopted); chosen frames only; the shot's file is not there or has no digest; the bound of frames was reached; no card rendered the frames | `null` |

Absent is never a pass, a frame that was not handed is not claimed, and a frame that did not come back as the
task's own (for that frame, that file and that size) is not held and not failed. With `film_look` the delivered
picture is the look pass's, which no render of the file gives: the row says absent (the repeat against `farm/plain`
with the pass held separately is not built).

The row is one file per shot, `RUN/truth/<SHOT>/binding.json` (with `--out OUT`: `OUT/<SHOT>/binding.json`), in the
form a reader of an outside row takes: `what` (what was done: at level "render" at this head, that the records
were read and no frame was rendered again; as built, the witness with the bound it read), `ok`, `frames` (the
SHOT's own frame numbers the row holds; none where `ok` is null), `why`, `file_sha256` (the shot's file) and
`pictures_sha256`, one digest over ALL delivered pictures of the shot (`RUN/farm/out`: for each frame in ascending
order the line `<frame>:<sha256 of the picture>`), so that a row made of another file or of other pictures can be
told from this shot's.

The cost is stated per shot before anything is rendered: a frame costs what the farm paid for it (the mean of the
shot's published frames in the farm's journal). `picture_origin_most` (48) bounds the frames of one scene: shots are
taken whole, in the plan's order, while they fit, and a shot left out is absent with that reason.

In a scene at this head nothing is handed out at either level: after the film the rows, the record
`RUN/film/pictureorigin.json` and the delivery's line are written from the run's records as they lie then. As
built (not offered):
in a scene (`"picture_origin": "render"`) the task is handed out when the pictures are final (after the look pass,
the quality check's exchange and the proof's hand-out) and read after the film: the rows, the record
`RUN/film/pictureorigin.json`, and one line in `film/delivery.json` where a shot that was handed frames failed or
was not held. What was planned (`RUN/pictureorigin/plan.json`) holds the digests of the delivered pictures as they
lay at the hand-out. A scheduler that starts again keeps the plan and the task and writes neither again: a picture
exchanged afterwards is not the one planned, and its frame is not held whatever its receipt says by then. Nothing
waits for the task beyond its minutes (`picture_origin_min`, 20) and nothing fails because of it. A redo from the
farm or from before it takes the task away with that farm and the next pass plans again; the rows of the old farm
lie in `RUN/truth` until the new ones are written, with the old pictures' digest in them. On a finished run, at
this head, `python3 filmwork/pictureorigin.py RUN --level records [--frames S1:28-30 ...] [--out OUT]` (or `--level
render`, which reads the same and says that it is not offered); without `--out` nothing is written into the run. As
built (not offered):

    python3 filmwork/pictureorigin.py RUN --level render --spec SPEC.json [--frames S1:28-30 ...]
    blender -b --factory-startup -t 12 --python-exit-code 1 -P kit/qc/again.py -- SPEC.json AGAIN
    python3 filmwork/pictureorigin.py RUN --level render --spec SPEC.json --again AGAIN [--out OUT]

What a passed row does not say: that the file is right (that is the proof's); that another renderer gives the same
picture; anything of a frame it does not name. What it cannot catch: a change that the same file renders the same
way again; a picture so little late that no block of it differs by more than the quality check's bound; and a
picture exchanged between the hand-out and the task's reading and put back before the scene reads (the repeat
program records how the pictures differ, not which picture it read). Test: `tests/more/picture_origin.py` (a run
made of bytes, the task's part played by the test: the way through a pool's task has not been run in a real scene;
sections 3b and 8 are the rows of what this head offers).

## In a scene

    "proof": true            config.json; default false
    "proof_min": 60          minutes the task may take; it waits for the film for at most half of them
    "proof_evidence": false  true: a region is judged only where the frames can show its thing (below); default false
    "proof_lens": false      true: through the bent lens of a small camera the file's paths are held against the data's; default false
    "master_frames": false   true: each master is held against the frames the film is declared to be (above); default false
    "picture_origin": false  "records" or "render": the delivered pictures are held against a render of their locked files at the frames handed (above; "render" is not offered at this head: it reads as "records" and says so); default false
    "proof_truth": ""        NOT READY, leave it absent. "report" or "judge": the proof reads the render passes of RUN/truth (see "The render against the data")

The card `proof.md` is listed where sessions get the list of cards, in a scene with `proof` and in every scene
led by data (config `data`) whether or not `proof` is set; the same switch holds for `must_cards`. Without either
switch no prompt of a team or a solo scene changes by a byte, also when `must_cards` names the card (a card of that
name in a kit of an experiment, which is not this package's, stays listed). With `proof` a scene whose contract has
the block `data` gets one CPU task (`proof_scene`, run with the run's own kit) when the farm's frames are admitted.
It does its work, waits for the film, and puts the telemetry beside it. Nothing waits for it and nothing fails
because of it. `RUN/proof/state.json` says what became of it:

| state | means |
|---|---|
| `done` | the report of the task as it was asked is in `RUN/proof/`; `ok` and `failed` say what it found |
| `late` | the task had not ended when the scene looked: `python3 drivers/proofrun.py RUN --collect` reads it later |
| `not started` | the scene ended with the task still in the queue, and no worker will take it: run `python3 drivers/proofrun.py RUN` (the operator's command) on the finished run |
| `invalid` | there is an answer but not to this question: the contract, the data or the program changed since it was asked, the answer is of another attempt, or its summary and its report disagree. The old report is set aside (`RUN/proof-before-*`) and nothing says `done` |

A redo from the farm or from the shots (`redo.py`) takes `RUN/proof` away with the farm it spoke of.

**Restarting a scene reuses the original proof settings.** While the `proof_scene` task exists,
the harness reads `RUN/proof/SPEC.json` from the first start. Changes to `proof_picture`, `proof_place`,
`proof_geometry`, `proof_lens`, `proof_evidence`, `proof_truth` and `proof_summary` have no effect
on this task, and no warning appears. A redo that removes `RUN/proof` regenerates the specification
from the current configuration.

### The summary in three states (`proof_summary: "three"`; off when absent)

How the summary is formed without the key: each row of the report is in one of six states, and `ok` is "no test
failed":

| row | `ok` | counted in | means |
|---|---|---|---|
| as expected | `true` | - | a stated expectation was met |
| not as expected | `false` | `failed` | it was not |
| did not run | `false` with `error` | `failed`, `not_run` | the evidence is missing; counted like a failed expectation |
| NO VERDICT | `null` with `open` | `open` | a verdict was owed and could not be given |
| not checked | `null` with `not_checked` | nowhere | the lens of the shot bends lines: the picture part says nothing |
| a report | `null` | nowhere | a description for a reader |

`ok` is `null` when no row has a verdict, else `true` when `failed` is empty. So a report whose picture test was
"not checked", or whose picture test passed on half of its regions while the other named motions gave no evidence,
reads `ok: true`; and the scene's last line is silent for it.

With `proof_summary: "three"` the summary is `state`: **verified**, **failed** or **not verified**
(`kit/proofs.py three_way`), and `ok` is `true` for verified only:

- failed: a row is not as expected or did not run;
- not verified: nothing failed, and something could not be checked: a row with NO VERDICT, a picture that was not
  checked, a test that gave no verdict, or a picture test that passed while a motion the contract names gave no
  evidence either way. Each is listed with its reason and with the evidence that would settle it (`not_verified`);
- verified: every row that owes a verdict is as expected, and every named motion was seen to go with the data.

`PROOF.md` begins with the summary and a table of every motion the contract names (verified, failed, could not be
told); `proof.json`, `done.json` and `RUN/proof/state.json` carry `state`, `not_verified` and `motions`; the row
`proof` of `film/delivery.json` says "could not verify N of its tests" with the reasons where today it says nothing.
The rows of the report and their verdicts are unchanged: only the summary and what `ok` means differ. What reads
`ok`: the scheduler's note and the scene's last line (`proofrun._note`, `said`), the operator's command, and the
admission check that the report and its completion summary agree (`_admitted`).

### The proof earlier, and before the scene is delivered (`proof_at`; off when absent)

    "proof_at": ["data", "lock", "farm"]     any of the three; needs "proof": true
    "proof_wait_min": 0                      minutes the end of the scene waits for the farm phase
    "proof_burst": 48                        frames the lock phase renders for its picture test
    "proof_resolve": {...}                   a viewer's limit for the sizes; no default

Each phase is a CPU task of its own that does not wait for the film; its report is in `RUN/proof_at/<phase>/`.
Each phase adds findings to the ledger. The `proof` entry in the delivery record contains the farm
verdict before the scene ends. Findings from `data` and `lock` appear there only when `intake` or
`closure` is enabled. A phase speaks of
the frames it saw, and only the farm phase is carried over to the film, with a statement that the film's pictures
are those frames byte for byte (`RUN/proof_at/farm/carry.json`). Each phase also states how large the motion the
data gives each named part is in the picture of the camera it has (a row "The size of the led motion in the
picture", a description: the proof does not pass or fail by it). The late report above stays as it is. All of it:
[INTAKE.md](INTAKE.md), section 3.

The contract may say what the proof shows (optional field, kept as written where it is written):

    "proof": {"ranges": [{"channel": "body", "index": 2, "of": "acceleration", "measure": "rms", "between": [1, 6], "unit": "m/s2"}],
              "telemetry": {"channels": ["body[2]", "speed"], "gauges": ["lever"], "events": ["contact"], "window": 8,
                            "title": "...", "place": "under"}}

Without `telemetry` the panel shows the first six channels and, as gauges, the `value` channels of `data`.

## What a program gives the tests

One function, `make(rate=480.0, **changes) -> (state, step, read)`, and optionally a dictionary `PROOF` that
states what should come out. See `kit/cards/proof.md` for the protocol. `python3 kit/proofs.py run
out/simulate.py` writes `out/PROOF.md`; run alone like this, a test that names no rate runs at the program's own
(its `RATE`, else the default of its `rate`, else 480).


### Example declarations

    PROOF = dict(seconds=8.0, rates=(240, 480, 960),
        ringdown=[dict(change=dict(push=None, x0=0.05), channel='x', expect=dict(hz=(1.9, 2.1), zeta=(0.04, 0.06)))],
        sweep=[dict(input='push', output='x', f0=0.5, f1=8.0, amp=1.0, expect=dict(peaks=1))],
        step=[dict(input='push', output='x', step=1.0, at=1.0)],
        cause=[dict(change=dict(bump=None), at=2.0, moves=['x', 'tilt'], still=['lamp'], what='the bump taken away'),
               dict(change=dict(push=None, bump=None), rest=['x', 'tilt'], what='every input held')],
        ranges=[dict(channel='x', measure='absmax', between=(0.0, 0.3), unit='m', what='how far it travels')])

**Single routines** (each returns its table and keeps it; `proofs.report('out')` writes all that was kept):

    import sys; sys.path.insert(0, "/home/c2v/kit"); import proofs
    r = proofs.runner('out/simulate.py')(rate=480, seconds=6, push=None, x0=0.05)     # one run: r['x'], r.rate, r.t
    proofs.ringdown(r['x'], 480)         # hz, zeta by a fit and by the decrement; says so when it is not one mode
    f, p = proofs.spectrum(r['x'], 480)  # Welch; proofs.bands(x, rate, [(0, 2), (2, 8)]): where the motion is
    proofs.converge('out/simulate.py'); proofs.cause('out/simulate.py', dict(bump=None), dict(at=2.0, moves=['x']))
    proofs.no_hidden_noise(open('out/simulate.py').read()); proofs.ranges('out/data', [dict(channel='x', measure='rms', between=(1, 6))])
