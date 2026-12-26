# lens.md: focus, movement and optical effects

**Protect visible detail.** Set focus and exposure so the subject and nearby objects are easy to
identify. Compare the full composition with a crop at delivery resolution. A wide aperture can
separate the subject from the background while hiding details needed to understand the scene.

    import sys; sys.path.insert(0, "/home/c2v/kit"); import filmlook      # read its header and docstrings

1. **Depth of field.** Checked floors: not wider than f/2.8 in a wide shot, f/2.0 in a medium shot, f/1.8 in a
   close shot. Real lenses for these sizes are used well above the floor: `filmlook.dof(camera, 'wide')` keeps
   the f-stop in a real range (wide f/4 to f/11, medium f/2.8 to f/8, close f/4 to f/11) and returns the f-stop
   and the sharp zone in metres at the present focus distance. Know the sharp zone before you choose. With a
   blur circle of 0.024 mm on the 36 mm sensor (2.5 pixels at 4K), for lens f mm, f-stop N, focus distance s:
   - far subjects: everything from half the hyperfocal distance H = f x f / (N x 0.024) mm is sharp. 28 mm at
     f/4: H = 8.2 m; focused there, the frame is sharp from 4.1 m to the horizon;
   - near subjects: the zone is about 2 x N x 0.024 x s x s / (f x f). 35 mm at f/2.8 focused at 3 m: 1.0 m.
     50 mm at f/4 focused at 0.5 m: 19 mm; at f/8: 38 mm. A bowl is 150 mm across: a close shot needs f/8 to
     f/11, or more distance, and the focus on the nearest important surface, not on the centre of the object.
   Set the focus by distance or by an empty at the subject (`dof.focus_object`). Inspect a 1:1 crop.
   Excessive blur can make a wide view look miniature. Keep the subject and nearby details sharp
   and let only the far background go soft.
2. **The move.** Slow and motivated: over 120 frames a push of 0.2 to 0.6 m in a wide shot, 0.1 to 0.3 m in a
   medium one, a few centimetres or a slow focus shift in a close one. A move that starts and stops inside the
   shot (Bezier keys) reads as a demonstration; a shot cut from a longer move has constant speed: set the keys'
   interpolation to `LINEAR`. Stay inside `camera_zone`, keep `subject` in frame, and keep the focal length
   within 30 % of `lens_mm`; real primes are 24, 28, 35, 50, 85 mm.
3. **A hand, or a tripod that is not perfectly still.** A camera that is mathematically still is another mark of
   a render. One pixel of a 4K frame is 0.0094 / f radians (0.00027 at 35 mm):
   `craft.sway(cam, 'rotation_euler', 0, amplitude=.0015, frames_per_swing=35, seed=1)` and the same with index
   2 and another seed give a drift of about 5 pixels: a heavy tripod. 0.004 is a held camera; more is a fault.
   If the camera aims through a Track To constraint, sway its location by 2 to 4 mm instead.
4. **Motion blur.** `filmlook.motion_blur(scene)` opens the shutter for half the frame interval
   (180 degrees). Without blur, movement above about 20 pixels per frame can strobe. Compare playback
   and stills separately. Previews and lock proofs omit motion blur. The film keeps the shutter setting
   fixed at lock. The contract's `shutter` takes precedence, followed by the file's setting and then
   half the frame interval.
5. **Lens and stock.** `filmlook.lens(scene)` adds, in the compositor, just before the output: grain (0.05 of the
   pixel's brightness: seen at 100 %, not on the whole frame; different on every frame), halation (a red-orange
   glow around lamps and bright reflections), colour fringes towards the corners and a slight barrel
   distortion; softness and vignette are off by default (pass `vignette=0.22` if the look has none of its own).
   Inspect grain at 100 % and stay at or below its default to preserve fine detail. Leave softness off.
   Apply the layer once in `look.py` so all shots share the same camera response. Calling it again
   replaces the existing layer. Halation appears where highlights exceed white, so give lamp cores
   an emission well above 1. `filmlook.standard(scene, size)` combines the lens layer and motion blur.
6. **Grade.** The optional `filmlook.grade(scene)` applies a gentler contrast curve and saturation 0.88.
   If the scene looks oversaturated, compare both versions side by side at full frame size. Check
   whether the subject still stands out and the brightest colours retain detail.
7. **Sampling by shot size.** `filmlook.quality(scene, 'close')` (or `'wide'`, `'medium'`) sets light paths,
   noise threshold and denoising for the shot size: more glossy and transmission bounces where the camera looks
   through liquid, glass and steam. Call it in the shot package. Leave the sample count and the time limit
   alone. The lock step sets the time limit to the shot's budget. If a close shot runs out of time
   before the noise clears, simplify the liquid, glass or steam and check the result again.

**What a frame costs.** Time representative frames at delivery resolution and check how many samples
fit the budget. Pay particular attention to out-of-focus highlights, glass, liquids and volumes, where
noise can persist longest.

**Check before you hand in**: a 1:1 crop of the subject (sharp over its whole depth?), a 1:1 crop of the
background (can things still be told apart?), frames 1 and 120 (does the move read, does the subject stay in
frame?), and the seconds of a 1920-wide frame with and without each effect you added.
