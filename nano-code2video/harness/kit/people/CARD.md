# people: distant and middle-distance figures that move like people

**Size limit: between 40 and 250 pixels of figure height on a 2160-line frame** (2 % to 12 % of the frame
height). Above 250 px the simple limbs, mitten hands, missing faces and lack of cloth folds become visible.
Below 40 px the silhouette may be hard to read. **Close hands, faces and bodies are out of scope.**
Choose a detailed rig for a close-up.
`people.py check` measures every figure in the saved shot and fails the shot above the limit.
Size on screen: pixels = focal length in pixels x 1.76 / distance. At 35 mm on 4K: 200 px at 32 m, 100 px at 65 m.

**When.** A wide or medium-wide shot of a place where people work or pass, when the director asked for them.
A set without them can read as a model; a stiff figure is worse than none, which is why these move with
captured motion: every clip is a recording of a person, retargeted to a 22-bone figure, with the planted feet
pinned so that they do not slide.

**The contract.** The lead writes the `"people"` block of `contracts.json`: roles (who), counts, tags of the
actions (`walk`, `stand`, `wait`, ... as the library offers them), paths or spots in scene coordinates, the
shots each role appears in, and the clothes' colours from the film's bible (see the top of
`~/kit/people/people.py`). Nothing about who they are is built into the kit.

    import sys; sys.path.insert(0, "/home/c2v/kit/people"); import people, figures
    rep = people.add(contract["people"], shot="S2")       # after the set and the lamps exist; all or nothing
    figures.action_names(["walk"])                        # what the library has for a tag
    figures.hold(prop, arm, "hand.R"); figures.camera_only(prop)      # a prop on a bone; a glowing one is camera-only

    blender -b out/scene_s2.blend --disable-autoexec --python-exit-code 1 -P ~/kit/people/people.py -- check out/contracts.json --shot S2

**What `add` does for you.**
- Motion is keyframes on bones and objects (walks repeat with the Cycles F-curve modifier): no driver, no
  constraint, nothing needs Python on the farm.
- Each walker moves along its path at exactly the speed of its clip, scaled by its height. Never key a walker
  by hand or stretch a path so that he "arrives on time": change the start point or the speed range.
- Corners of a path are rounded to arcs of 6 m radius (`"corner_radius"` of a role changes it; where the
  stretches beside a corner are short the arc is tighter). The whole figure turns about its middle, so a
  planted foot can slide in a bend. Use wide bends and check the feet at the intended camera distance.
  For a tight turn, reduce the projected size of the figure and check the slide limits below.
- Each figure gets its own clip (while the library has more), phase, speed, height (1.62 to 1.86 m), outline
  (build, shoulders, hips, head) and clothes; a figure that would read as a copy of another is drawn again.
  Two figures in step with one silhouette are the first thing a viewer sees.
- **Lights.** Lamps with a receiver set ignore every object that is not in it: a new figure next to a lit
  wall may receive only bounced light and appear nearly black. `add` puts each figure into the receiver and
  blocker sets of the ground it stands on. If nothing is under a figure, it stops and asks for
  `figures.link_lights(parts, like=<object>)`.
- If any figure cannot be built, the ones already made are removed again: no half crowd is left in the file.

**Props and light.** Use `figures.camera_only(prop)` for a glowing prop such as a lamp lens or a screen.
The camera still sees the glow. If the prop must illuminate a surface, add a small lamp object. Keep
cloth albedo under 0.5 so that a brightly lit figure does not overwhelm a dark frame.

**Checks to run** (the last is the one that counts: it runs on the saved shot, with that shot's camera and
frames, not on the set at build time).
1. `people.py check`: no drivers or constraints; every figure lit like its ground; glowing props camera-only;
   pixel height inside the limit at the first, middle and last frame; planted feet of walkers slide at most
   3 px of a 2160-line frame at the figure's size in the picture, and 20 mm is always allowed (so a far
   figure may take a tighter bend than a near one; a wrong path speed fails at any size); no sole more than
   15 mm under the figure's ground level, no figure more than 30 mm above or under the floor beneath it; no
   two figures alike.
2. A strip of eight frames of the shot at full size, then the clip at speed: people are judged in motion.
3. Two figures whose paths cross merge into one blob for some frames: look at the first and last frame of
   each and move a path.

**Cost.** Budget about 7,100 to 7,750 triangles per figure. Measure render time on a representative
frame with the intended crowd size and lighting.

**The library** lies outside the tree (`~/assets/mocap`: clips, their licence manifest, recipes, baked
actions) and is made with `~/kit/people/library.py`. A clip without a licence record is not baked. One-shot
actions end (the figure holds its last pose): start them so that they fill the shot.

**Unsupported.** The kit does not model two figures carrying a shared load, pushing a cart, climbing
stairs, individual fingers, facial features or cloth deformation.
