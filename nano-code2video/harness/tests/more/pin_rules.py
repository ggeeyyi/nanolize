# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Four rules of the lock (kit/shotcheck.py), each held by behaviour, in Blender on a small scene: one lock that is
just inside all four, then four locks that are each just outside ONE of them. A lock outside a rule must fail that
rule, name it in `rules_failed`, and change no other rule.

- `fps_ok`: the saved file plays at the contract's frames per second, within a thousandth of a frame per second:
  24.0005 holds, 24.002 fails;
- `resolution_ok`: the saved file has the contract's picture size exactly: one pixel wider fails;
- `motion_ok`: at least three things move in the picture: three hold, two fail;
- `time_ok`: 64 samples over the whole frame fit into the budget of one frame. The lock measures what a sample
  costs with three renders (4, 16 and 48 samples); here a stand-in clock makes every sample of those three cost
  30 seconds, so the budget alone decides: a budget of 64 and a half samples holds, one of 63 and a half fails.

    python pin_rules.py TREE        exit 0 = pass
"""
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'tests/core'))
from fixture import *

PER = 30.0                                                 # seconds the stand-in clock gives one sample
INSIDE, OUTSIDE = 2 + 64.5 * PER, 2 + 63.5 * PER           # budgets of a frame (2 s of it are kept back by the lock)
PINNED = ('fps_ok', 'resolution_ok', 'motion_ok', 'time_ok')

s = module()
scene(s)
(s.SET / 'region_more.py').write_text("""
import bpy
def build():
    for name, x in (('MORE_left', -1.1), ('MORE_right', 1.1)):
        bpy.ops.mesh.primitive_cube_add(size=0.6, location=(x, 0, 0))
        bpy.context.object.name = name
""")
CLOCK = s.SET / 'clock.py'                                 # runs in the lock's Blender before the check: its three timing renders cost PER a sample
CLOCK.write_text("""
import bpy, time
real, ahead, left = time.time, [0.0], [3]
time.time = lambda: real() + ahead[0]
def tick(scene, *more):
    if left[0] > 0:
        left[0] -= 1
        ahead[0] += %r * scene.cycles.samples
bpy.app.handlers.render_post.append(tick)
""" % PER)
SHOT = """
import bpy
def apply():
    sc = bpy.context.scene
    sc.render.fps_base = sc.render.fps / %(fps)r
    sc.render.resolution_x = %(width)d
    for name in %(moving)r:
        o = bpy.data.objects[name]
        for f, z in ((1, 0.0), (9, 0.3)):
            o.location.z = z
            o.keyframe_insert('location', frame=f)
"""
THINGS = ['BOX_test', 'MORE_left', 'MORE_right']


def lock(name, fps=24.0005, width=256, moving=3, budget=INSIDE):
    for d in (s.HAND, s.SET):
        write(d / 'contracts.json', dict(shots=[dict(id='S1', frames=9, size='wide', intent='three boxes rise', subject=[0, 0, 0])],
                                         resolution=[256, 144], fps=24))
        write(d / 'regions.json', [dict(id='BOX'), dict(id='MORE')])
    m = s.SET / 'shot_s1.py'
    m.write_text(SHOT % dict(fps=fps, width=width, moving=THINGS[:moving]))
    real = s.code_task

    def clocked(n, files, cmd, **kw):                      # the lock's own command, with the clock before the check and the budget of this case
        cmd, k = re.subn(r'-P ~/kit/shotcheck\.py -- (\S+) \S+ (\d+ \d+ \w+)', r'-P out/clock.py -P ~/kit/shotcheck.py -- \1 %r \2 64' % budget, cmd)
        assert k == 1, cmd
        return real(n, files + [(CLOCK, 'out/clock.py')], cmd, **kw)
    s.code_task = clocked
    try:
        d = s.lock(name, 'S1', [m], 'wide')
    finally:
        s.code_task = real
    c = lib.read_json(execute(d) / 'check/check.json')
    assert not c['errors'], c['errors']
    return c


def reads(c):
    return dict(fps=round(c['as_delivered']['fps'], 5), size=c['as_delivered']['resolution'][:2], things=c['moving']['things'],
                samples=c['timing']['samples_within_budget'])


base = lock('S1a')
assert all(base['rules'][k] is True for k in PINNED), {k: base['rules'][k] for k in PINNED}
assert not set(PINNED) & set(base['rules_failed']), base['rules_failed']
assert reads(base) == dict(fps=24.0005, size=[256, 144], things=3, samples=64), reads(base)
print('just inside all four: ok', reads(base))


def outside(name, rule, **change):
    c = lock(name, **change)
    moved = sorted(k for k in set(base['rules']) | set(c['rules']) if base['rules'].get(k) != c['rules'].get(k))
    assert c['rules'][rule] is False and rule in c['rules_failed'], (rule, reads(c), c['rules_failed'])
    assert moved == [rule], (rule, moved)
    return reads(c)


r = outside('S1b', 'fps_ok', fps=24.002)
assert r == dict(reads(base), fps=24.002), r
print('two thousandths of a frame per second off: fps_ok fails alone: ok')

r = outside('S1c', 'resolution_ok', width=257)
assert r == dict(reads(base), size=[257, 144]), r
print('one pixel wider than the contract: resolution_ok fails alone: ok')

r = outside('S1d', 'motion_ok', moving=2)
assert r == dict(reads(base), things=2), r
print('two things move, not three: motion_ok fails alone: ok')

r = outside('S1e', 'time_ok', budget=OUTSIDE)
assert r == dict(reads(base), samples=63), r
print('63 samples fit into the budget, not 64: time_ok fails alone: ok')
print('pin_rules: ok')
