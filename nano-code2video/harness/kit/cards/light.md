# light.md: light with an idea, at a price you have measured

Start by lighting the subject. Check that the brightest lamp or reflection does not pull attention
away from it. Vary the colour temperature of practical lights and preserve detail in the shadows.

1. **One idea, said in one sentence** in `LOOK.md` before you place a lamp: where the key light comes from in
   each shot and what causes it (the last sky in the west, the lamp over the counter, a window). Every other
   light is there to support that sentence or it goes.
2. **Ratios, in stops** (one stop is a factor of two in brightness; these are working targets, not laws):
   - the subject of a shot is 0.5 to 1 stop brighter than what surrounds it, and no other thing in the frame is
     brighter and more saturated than the subject, except the cores of lamps;
   - key to fill: 2 to 3 stops for dusk and night, 1 to 2 for daylight and bright interiors. More than 3 stops
     and whatever stands in the shade is lost, and with it the things the builders made;
   - nothing that the audience should read lies more than 4 stops under the key;
   - the lock step measures the share of the frame that is nearly black (under 2 % of display brightness) and
     nearly white (over 98 %): keep black under about a tenth of the frame and white to lamp cores and glints.
3. **Shadows that hold detail.** Fill comes from somewhere: the sky (a large, soft, cool source, 2 to 3 stops
   under the key), light bounced from a wall or the wet ground (a soft area light of the wall's colour, low),
   and a dim lamp of its own in every interior that a camera can see into. Do not raise the world's ambient
   until the frame is flat grey; put the fill where the things are.
4. **Practical lamps that glow without clipping.** Separate what the lamp looks like from what it casts: the
   visible bulb, tube or shade is an emissive material (`<ID>_EMIT_...`), set so that it is bright but keeps its
   colour after the view transform; the light on the things around it comes from a light object
   (`<ID>_LAMP_...`) of realistic size next to it (a bulb is a sphere of 3 cm, a tube an area light 60 or 120 cm
   long), set as strong as the picture needs. Light falls off with the square of the distance: a lamp 0.5 m
   over a counter lights it 16 times as strongly as the same lamp at 2 m.
5. **Many colours of light, and ages.** Approximate linear RGB for a colour temperature: 1900 K candle or oil
   (1, .22, .005); 2700 K old bulb (1, .39, .10); 3000 K bulb (1, .44, .16); 3500 K warm tube (1, .53, .27);
   4000 K (1, .62, .38); 5000 K cool tube (1, .78, .62), with a little extra green for a cheap one; 8000 K
   overcast dusk sky (.72, .79, 1); 12000 K deep dusk, a television (.55, .64, 1). Give lamps of one kind a
   spread with a fixed seed: plus or minus 300 K, plus or minus a third in strength; let one in ten be dead, one
   dim, one failing (`craft.flicker(lamp, .6)`). The wide shot should hold at least four clearly different
   light colours, and no two neighbouring windows the same.
6. **Wet and glossy ground** returns every lamp a second time. A reflection appears where the line from the
   camera to the mirror image of the lamp (the lamp, the same distance below the ground) crosses the ground: a
   low camera (0.3 to 1.2 m) stretches reflections towards itself. Put lit signs and lamps so that their
   reflections fall between camera and subject, and keep glossy bounces at 3 or more.
7. **Air.** A compositor mist pass can separate distant planes. For a starting point, try a 5 m start,
   31 m depth and quadratic falloff. For visible light around lamps, `filmlook.haze(scene, density=0.02)`
   adds bounded layers of haze. Try 0.01 for evening air, 0.02 after rain and 0.04 for mist. Halve the mist
   pass if you combine both methods. Keep the volume local to the shot. Time a frame with and without
   haze, then inspect a 1:1 crop around lamps for mottled noise before keeping the effect.
8. **Finish.** `filmlook.standard(scene, size)` adds motion blur and a lens layer with grain, halation
   and colour fringes. See `lens.md`. Compare the optional `filmlook.grade(scene)` with the original
   for contrast and saturation. Set exposure on the subject and check adjacent shots side by side.
   Keep differences within half a stop for shots in the same light.

**Budgeting a frame.** Time a representative frame at delivery resolution. Check whether the shot
reaches its target noise threshold before the time limit.

- For a small accent lamp under 4 W, try `lamp_obj.data.cycles.max_bounces = 1`. Use emissive materials
  for distant windows. Where a window only needs to glow, disable its light sampling with
  `mat.cycles.emission_sampling = 'NONE'`.
- A starting point for light paths is 5 total bounces (diffuse 2, glossy 3, transmission 4), caustics
  off, indirect clamp 5 and direct clamp 35. `filmlook.quality(scene, size)` raises glossy and
  transmission paths for close shots through liquid and glass. Add fill to brighten shadows.
- Check the cost of volumes and motion blur on the actual scene.
- Keep the compositor on the CPU. The GPU compositor can return black frames without an error.

**Check** on a 1920-wide frame of each shot and one 4K crop: is the subject found within a second; can you name
things in the darkest quarter of the frame; do lamps have a colour, not white holes; are there four light
colours; does the wet ground show at least three reflections; how many seconds did the frame take.
