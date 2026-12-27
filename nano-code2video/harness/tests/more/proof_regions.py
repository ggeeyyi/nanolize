# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Where the check "the picture against the data" looks: the regions of the frame and the points it follows in each
(kit/prooftrack.py regions_of, points_of, far_points), held from both sides by what the kit GIVES for a made-up
scene. Each limit has things just inside it and just outside, and this file's own arithmetic (a pinhole) says where
every region and every point must be. A limit that is moved either way moves a region or a count, and this test fails.

    python proof_regions.py TREE        exit 0 = pass        (Blender for a few seconds on the CPU; nothing is rendered)

The scene: a camera that looks level along +y from 10 m; its frame is as wide as the distance (lens = sensor width).
A wall stands behind everything but the left quarter of the frame. Before it stand seven blocks, named by what they
are for the test. Nothing here is about any film or any kind of thing.

  the grid          twelve regions, four across and three down, each with its name
  the points        25 in every region, five a side, at the middle of each fifth of the region; a named thing keeps
                    only the points that meet it (15 of 25 on a slab that fills three of five rows, one on a small
                    thing), and all 25 when none meets it
  the least size    a region is 0.06 of the frame a side at least: a thing 0.059 wide gets 0.06, one 0.061 wide keeps
                    0.061, a small one gets 0.06 by 0.06 about its middle
  far away          a ray that meets nothing is followed to a point 100 km away, and so are the 25 rays that show how
                    the camera turns (the middle of the frame, 0.3 to 0.7)
  what is no region a thing that is not rendered, an entry that is no target; boxes that are given stand alone

This file pins today's standard and changes nothing.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

tree = Path(sys.argv.pop(1)).resolve()
sys.path[:0] = [str(tree), str(tree / 'kit')]
import proofs  # noqa: E402

RX, RY, CAM_Y = 640, 360, -10.0
# name: (the middle, the size along x, y, z), metres
WALL = ((1.6, 0.0, 0.0), (8.0, 0.1, 8.0))                 # its left edge is at 0.259 of the frame: the left quarter sees nothing
THINGS = dict(SPOT_a=((2.0, -1.0, 1.0), (0.06, 0.06, 0.06)),          # small both ways
              SLAB_b=((-0.5, -1.0, -1.2), (2.0, 0.1, 0.2)),           # wide and low
              NEAR_c=((0.0, -1.0, 1.9), (0.059 * 8.99, 0.02, 0.6)),   # 0.059 of the frame wide (its near face is 8.99 m away)
              OVER_d=((0.0, -1.0, -2.2), (0.061 * 8.99, 0.02, 0.6)),  # 0.061 of the frame wide
              GONE_e=((-4.0, -1.0, -2.0), (0.5, 0.5, 0.5)),           # not rendered
              PAIR_f1=((2.5, -1.0, -1.5), (0.05, 0.05, 0.05)),        # two small things with one name, a metre apart: no point of
              PAIR_f2=((3.5, -1.0, -1.5), (0.05, 0.05, 0.05)))        # the region about both meets either
GIVEN_BOX = [0.1, 0.1, 0.3, 0.2]
TARGETS = [dict(part='SPOT_'), dict(part='SLAB_'), dict(part='NEAR_'), dict(part='OVER_'), dict(part='GONE_'), dict(part='PAIR_'), dict(box=GIVEN_BOX),
           'no target']

INSIDE = r'''
import json, math, sys
import bpy
argv = sys.argv[sys.argv.index('--') + 1:]
tree, spec, out = argv[0], json.load(open(argv[1])), argv[2]
sys.path[:0] = [tree, tree + '/kit']
import prooftrack as pt
sc = bpy.context.scene
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
def block(name, at, size):
    x, y, z = (s / 2.0 for s in size)
    me = bpy.data.meshes.new(name)
    me.from_pydata([(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    me.update()
    ob = bpy.data.objects.new(name, me)
    ob.location = at
    sc.collection.objects.link(ob)
    return ob
for name, (at, size) in spec['things'].items():
    block(name, at, size).hide_render = name in spec['hidden']
cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM'))
cam.data.lens, cam.data.sensor_width, cam.data.sensor_fit = 36.0, 36.0, 'HORIZONTAL'
cam.data.clip_start, cam.data.clip_end = 0.05, 500.0
cam.location, cam.rotation_euler = (0.0, spec['cam_y'], 0.0), (math.pi / 2, 0.0, 0.0)
sc.collection.objects.link(cam)
sc.camera = cam
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = spec['size'][0], spec['size'][1], 100
sc.frame_set(1)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
eye = cam.matrix_world.translation.copy()
def told(pts):
    return dict(things=[p['thing'] for p in pts], places=pt.places(sc, dg, pts, *spec['size']).tolist(),
                far=[(p['world'] - eye).length if p.get('ob') is None and p.get('world') is not None else None for p in pts])
regs = pt.regions_of(sc, dg, dict(targets=spec['targets']), None)
res = dict(regions=[dict(told(pt.points_of(sc, dg, r)), box=[float(v) for v in r['box']], what=r['what'], part=r['part']) for r in regs],
           camera=told(pt.far_points(sc, dg)),
           given=[dict(box=[float(v) for v in r['box']], what=r['what'], part=r['part']) for r in pt.regions_of(sc, dg, dict(targets=spec['targets']), spec['given'])])
json.dump(res, open(out, 'w'))
'''


# ---------------------------------------------------------------- this file's own arithmetic: a pinhole
def seen(x, y, z):
    """Where a point of the world is in the frame: shares of its width and height from the top left."""
    d = y - CAM_Y
    return 0.5 + x / d, 0.5 - z / (d * RY / RX)


def extent(at, size):
    """The box about the eight corners of a block, as the frame shows them."""
    c = [seen(at[0] + a * size[0] / 2, at[1] + b * size[1] / 2, at[2] + k * size[2] / 2) for a in (-1, 1) for b in (-1, 1) for k in (-1, 1)]
    return [min(u for u, _ in c), min(v for _, v in c), max(u for u, _ in c), max(v for _, v in c)]


def about(box, wide=None, high=None):
    """The same box, made `wide` and `high` about its middle where one is given."""
    x0, y0, x1, y1 = box
    if wide is not None:
        x0, x1 = (x0 + x1 - wide) / 2, (x0 + x1 + wide) / 2
    if high is not None:
        y0, y1 = (y0 + y1 - high) / 2, (y0 + y1 + high) / 2
    return [x0, y0, x1, y1]


def rays(box, side=5, rows=None):
    """The places, in pixels, of side x side points at the middle of each part of a box (those of `rows` only)."""
    x0, y0, x1, y1 = box
    return [((x0 + (x1 - x0) * (a + 0.5) / side) * RX, (y0 + (y1 - y0) * (b + 0.5) / side) * RY) for a in range(side) for b in range(side)
            if rows is None or b in rows]


class Regions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        exe = proofs.find_blender()
        assert exe, 'no blender on this node'
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        (root / 'inside.py').write_text(INSIDE)
        (root / 'spec.json').write_text(json.dumps(dict(things=dict(THINGS, WALL=WALL), hidden=['GONE_e'], cam_y=CAM_Y, size=[RX, RY], targets=TARGETS,
                                                         given=[[0.2, 0.2, 0.4, 0.4]])))
        p = subprocess.run([exe, '-b', '--factory-startup', '--python-exit-code', '1', '-P', str(root / 'inside.py'), '--', str(tree), str(root / 'spec.json'),
                            str(root / 'out.json')], capture_output=True, text=True, timeout=600)
        assert p.returncode == 0 and (root / 'out.json').is_file(), (p.stdout + p.stderr)[-3000:]
        cls.got = json.loads((root / 'out.json').read_text())
        cls.by = {r['what']: r for r in cls.got['regions']}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def near(self, got, want, tol, what):
        self.assertEqual(len(got), len(want), what)
        for g, w in zip(got, want):
            for a, b in zip(g, w) if isinstance(w, (list, tuple)) else ((g, w),):
                self.assertLess(abs(a - b), tol, '%s: %s against %s' % (what, g, w))

    # ------------------------------------------------------------ the regions
    def test_the_regions_and_their_order(self):
        names = [r['what'] for r in self.got['regions']]
        grid = ['grid %s%d' % (row, col) for row in 'abc' for col in (1, 2, 3, 4)]
        self.assertEqual(names, ['target SPOT_', 'target SLAB_', 'target NEAR_', 'target OVER_', 'target PAIR_', 'target box'] + grid,
                         'the contract\'s targets in their order (a thing that is not rendered and an entry that is no target give none), then the grid')
        self.assertEqual([r['part'] for r in self.got['regions']], ['SPOT_', 'SLAB_', 'NEAR_', 'OVER_', 'PAIR_'] + [None] * 13)

    def test_the_grid_is_four_across_and_three_down(self):
        for i, row in enumerate('abc'):
            for j in range(4):
                self.near([self.by['grid %s%d' % (row, j + 1)]['box']], [[j / 4, i / 3, (j + 1) / 4, (i + 1) / 3]], 1e-12, 'grid %s%d' % (row, j + 1))

    def test_a_box_that_is_given_is_taken_as_it_is(self):
        self.near([self.by['target box']['box']], [GIVEN_BOX], 1e-12, 'a target with a box')
        self.assertEqual([(r['what'], r['box'], r['part']) for r in self.got['given']], [('given', [0.2, 0.2, 0.4, 0.4], None)],
                         'boxes given on the command line stand alone: no target, no grid')

    def test_the_least_size_of_a_region(self):
        spot, slab, near, over = (extent(*THINGS[k]) for k in ('SPOT_a', 'SLAB_b', 'NEAR_c', 'OVER_d'))
        self.assertAlmostEqual(near[2] - near[0], 0.059, places=9)
        self.assertAlmostEqual(over[2] - over[0], 0.061, places=9)
        self.assertLess(spot[2] - spot[0], 0.01)
        self.assertLess(slab[3] - slab[1], 0.05)
        self.near([self.by['target NEAR_']['box']], [about(near, wide=0.06)], 1e-6, 'a thing 0.059 of the frame wide: 0.06 about its middle')
        self.near([self.by['target OVER_']['box']], [over], 1e-6, 'a thing 0.061 of the frame wide: as it is')
        self.near([self.by['target SPOT_']['box']], [about(spot, wide=0.06, high=0.06)], 1e-6, 'a small thing: 0.06 by 0.06 about its middle')
        self.near([self.by['target SLAB_']['box']], [about(slab, high=0.06)], 1e-6, 'a wide low thing: its width, 0.06 high')

    # ------------------------------------------------------------ the points
    def test_25_points_in_every_region_of_the_grid(self):
        for name, r in self.by.items():
            if name.startswith('grid') or name == 'target box':
                self.assertEqual(len(r['things']), 25, name)
                self.near(r['places'], rays(r['box']), 0.01, 'the points of %s: five a side, at the middle of each fifth' % name)

    def test_a_named_thing_keeps_the_points_that_meet_it(self):
        slab = self.by['target SLAB_']
        self.assertEqual(slab['things'], ['SLAB_b'] * 15, 'the slab fills the three middle rows of five: 15 of the 25 points')
        self.near(slab['places'], rays(slab['box'], rows=(1, 2, 3)), 0.01, 'the points on the slab')
        spot = self.by['target SPOT_']
        self.assertEqual(spot['things'], ['SPOT_a'], 'a small thing in a region of the least size: the middle point alone meets it')
        self.near(spot['places'], [rays(spot['box'])[12]], 0.01, 'the point on the small thing')

    def test_a_thing_that_fills_its_region(self):
        self.assertEqual(self.by['target NEAR_']['things'], ['NEAR_c'] * 25)
        self.assertEqual(self.by['target OVER_']['things'], ['OVER_d'] * 25)

    def test_a_region_whose_thing_no_point_meets_keeps_them_all(self):
        pair = self.by['target PAIR_']
        a, b = extent(*THINGS['PAIR_f1']), extent(*THINGS['PAIR_f2'])
        self.near([pair['box']], [about([a[0], min(a[1], b[1]), b[2], max(a[3], b[3])], high=0.06)], 1e-6, 'one region about all the things of the name')
        self.assertEqual(pair['things'], ['WALL'] * 25, 'no point meets either thing: the 25 points stay, on what stands behind')
        self.near(pair['places'], rays(pair['box']), 0.01, 'the points of that region')

    # ------------------------------------------------------------ far away
    def test_a_ray_that_meets_nothing(self):
        a1 = self.by['grid a1']
        self.assertEqual(a1['things'], ['(nothing: far away)'] * 25)
        self.near(a1['far'], [1.0e5] * 25, 1.0, 'followed to a point 100 km along the ray')
        b2 = self.by['grid b2']
        self.assertEqual(set(b2['things']), {'WALL'})
        self.assertEqual(b2['far'], [None] * 25)

    def test_the_points_that_show_the_camera_turn(self):
        cam = self.got['camera']
        self.assertEqual(cam['things'], ['(a point far away)'] * 25)
        self.near(cam['far'], [1.0e5] * 25, 1.0, '100 km away: what is before them is not looked at')
        self.near(cam['places'], rays([0.3, 0.3, 0.7, 0.7]), 0.01, 'through the middle of the frame, 0.3 to 0.7 each way')


if __name__ == '__main__':
    unittest.main(verbosity=1)
