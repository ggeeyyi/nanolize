# nature.md: woods, verges and undergrowth, from one plant to a kilometre (kit/flora/)

    import sys; sys.path.insert(0, "/home/c2v/kit"); from flora import scatter, trees, under, wind

| the shot needs | take | why |
|---|---|---|
| one plant, trunk or rock the camera passes within 2 m | a scan: `assets.model(name)` (cards/assets.md); many of it: `scatter.library(name)` | photographed detail, but few individuals: never a wood of them |
| trees of any height and age; ferns, grass, moss, stones, litter | `trees.make`, `under.make`: read `~/kit/flora/CARD_trees.md` and `~/kit/flora/CARD_under.md` | as many individuals as you ask for, three levels of detail each |
| the floor of one place, tens of metres across | `under.cover` (CARD_under.md) | recipes per habitat, placed at once |
| a route: hundreds of metres past a moving camera | `scatter.field`, below | density by rules, culled to the path, a measured budget |

**The calls.** A field is one object that instances, stored in the file: no Python on the farm. `wind.sway` moves it.

    G = scatter.Ground(ground_objects)        # the meshes the film is rendered on (or a function z(xy)): every builder the same
    spruces = [trees.make('spruce', seed=i, crowding=.35 + .08 * (i % 4)) for i in range(24)]
    wood = scatter.field('B_wood', [dict(name='spruce', of=spruces, weight=6, spacing=1.5), dict(name='birch', of=birches, weight=2, spacing=1.5)],
               G, 0.4 * scatter.slope(30, 45) * scatter.band(C, [(6.5, 9.5, .5), (9.5, 1e9, 1)], fade=2) * scatter.noise(70, 11, open=.1),
               zone=scatter.along(C, 0, 600, -100, 100), course=C, layer='wood', seed=7, align=0, lean=2.5, sink=.1)
    fern = scatter.field('B_fern', [ferns], G, 0.2 * scatter.gather(wood, 3, 1.5) * scatter.away(wood, .15), zone=..., course=C, seed=7, align=.5)
    scatter.backing('B_far', [wood], on=G, path=C)    # the far side: no daylight between the last trunks; `path`: no wall near the way
    scatter.keep(scatter.fields(), [cam], on=G)      # in the shot's module (`shot_<id>.py`), never in a region or in `base.py`
                                                     # (a camera the data leads has its keys only there): hides what the shot never sees
    scatter.check([cam], on=G); scatter.report()     # before the lock: keeps again if a camera or lens changed; the budget

- **Density** is things per m2 times rules: `slope(full_below, none_above)` degrees, `height(lo, hi)`, `hollow()`,
  `band(course, [(from_m, to_m, factor), ...])` by distance from a centre line, `kind(course, {'forest': 1})`,
  `noise(big_m, small_m, open=share left empty, sharp=0 for clumps with clearings)`, `painted(map, bounds)`,
  `exclude(box | circle | polygon | object, margin=)`, `away(field_or_points, radius)`, `gather(field, reach, gain)`.
  `spacing` costs up to half of what you ask near its limit; a band begins half its `fade` before its limit. On
  a course (give `course=C` beside its meshes: the pieces say where the road is, the course where water stands) nothing grows on the road or in standing water unless `land=False`.
- **The edge** of a wood along a way is other trees: `edge = [trees.make('birch', seed=i, light_from=0, crowding=.3)
  ...]`, then `scatter.edge(C, 10, edge, birches, name='birch', weight=2, spacing=2.2, lean_out=4, jitter=60)` in
  place of the kind's dict: within 10 m of the line the edge individuals, open side to the way, tops leaning out
  over it; beyond, the others. **The far side:** stems close a level view only after `scatter.depth(per_m2,
  trunk_m)` metres (480 a hectare: oak 166 m, spruce 263 m; 1,500: 53 and 84 m), so `backing` stands dark, torn
  walls behind the trees a camera can tell apart: free to render, to be hidden for a camera above the crowns.
- **Culling waits for the shot.** A region is built before its cameras are final, so a field is made whole;
  `keep` in the shot's module looks at every frame of the range and of the camera's keys, shutter included. It
  hides and never deletes: `keep` and `check` decide again for a changed camera. A thing counts up to 40 times
  its size from the path (a 0.4 m tuft 16 m; further for a long lens), is thinned from half of that, dropped
  where the ground hides it, and keeps one level of detail for the whole shot: nothing appears, goes or changes.
- **Several builders, one forest:** fields with the same `layer`, `seed` and ground in zones that touch are parts
  of one whole, in any order of building: no thing twice, no seam, no trunk nearer than the spacing across the
  border. Put the layers once in `base.py` as a dict, `NATURE = scatter.plan({...})` (a file in `out/` is not
  handed over and is refused); each builder calls `NATURE.field(name, layer, sources, G, zone=...)`.

**How much grows.** Multiply stems per square metre by 10,000 to get stems per hectare.
`spacing` sets the minimum distance between plants. For Sitka spruce, a summary of Forestry Commission yield
tables gives 2,500 planted stems per hectare. Unthinned stands retain roughly 2,300 at age 20, 1,400 at 50 and
1,050 at 75. Thinned stands can have 730 at 33, 420 at 48 and 270 at 78. For a target of about 1,470
stems per hectare, try a density of 0.45 with `spacing` of 1.4 to 1.6 m and check the resulting count.
For open old woods, aim for 270 to 480 stems per hectare. For the upper end, try 0.11 with 2.4 m
spacing. A thicket can have thousands. For a hedgerow, start with 4 to 6 plants per metre in two rows.
Use `under.mix` for low plants.

**What it costs.** Cull the fields to the shot path, then check the instance count. `report()` warns above
2 million. Time a representative build and render with the actual camera, foreground layers and weather.
`scatter.keep` evaluates the scene three times per frame, hiding everything except the camera carrier.
Its cost depends on the rig and the number of fields. Allow it to finish and run `scatter.check` again
if the camera or lens changes.

**Three mistakes that give a rendered landscape away.**
1. **Even spread.** One density everywhere and the wood starting like a wall. A real edge is graded: mown verge,
   long grass, bracken and bushes, young trees, then the stand, with clearings and clumps at two sizes: `band`
   for the grading, `noise(..., sharp=0, open=1 - cover)` for every low layer, `gather` and `away`.
2. **The same tree twice.** Two copies side by side at one size and turn are caught at once, and so is one green
   for all. `field` deals individuals, turns and sizes so that two things alike stand far apart (12 to 24 of a
   kind of tree: 25 to 44 m); make 6 to 8 of each low plant. `report()` prints the nearest two alike of every
   field, `repeats()` counts twins in a frame, `scatter.tint(materials)` shifts the colour from thing to thing.
3. **Clean ground and an end of the world.** Bare soil between upright plants, nothing dead, a line where the
   grass stops, sky between the trunks. Add litter, branches, stumps, stones and seedlings as layers, let trees
   `lean` and `sink`, fill the view between the trunks with young trees and bushes, close the far side (`backing`).
