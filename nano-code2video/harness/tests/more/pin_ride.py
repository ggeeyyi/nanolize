# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The direction of a thing that rides the data (kit/channels.py: `rides`, RIDE_RAD), and the rule it decides
(`data_match_ok`), held by behaviour: Blender on the CPU, nothing rendered. A carrier travels and turns as its
channel says, and a rider sits on it at the place the contract gives it.

- the carrier itself: turned 0.05 mrad away from where the data puts it, the lock holds (0.1 mrad is allowed);
  turned 0.15 mrad away, the lock does not hold, the report gives the angle and the sentence says so;
- the rider's place: the contract allows it 0.01 degrees (0.1745 mrad) from its offset, and 0.1 mrad on top is the
  measurement's own allowance. Turned 0.25 mrad from its offset it is in its place; turned 0.30 mrad it is not;
- in both cases that fail, `data_match_ok` is false and the two other rules of the data stay true: the rule is
  decided by what was found, and by nothing else.

    python pin_ride.py TREE        exit 0 = pass
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from _fitout_util import blender, work

(work / 'simulate.py').write_text('# a motion written down for the test\n')
out = blender(r'''
import channels as ch
s, obs = bpy.context.scene, bpy.data.objects
s.render.engine = 'CYCLES'
s.frame_end = 48
s.render.use_motion_blur = False
carrier = obs['Cube']
off = [.025, -.12, .025, 1.25, 0., .075]
WITHIN = [.001, .01]                               # metres and degrees a shot may place the rider from its offset
s.camera.parent = carrier
s.camera.location, s.camera.rotation_euler = off[:3], off[3:]
t = np.arange(-20, 981) / 480
z = t * 0
pose = np.column_stack([z, 2 * t, z, z, z, .3 * np.sin(1.4 * t)])      # it travels along y and turns about z
ch.save('data', 480, dict(root=pose), t0=-1 / 24, frames=48, meta=dict(program='simulate.py'))
shots = [dict(id='S1', frames=48)]
blk = ch.block(dict(rate=480, channels=[dict(name='root', kind='pose', to='Cube')],
                    rides=[dict(object='camera', on='root', offset=off, within=WITHIN)]), shots)[0]
con = dict(data=blk, shots=shots, fps=24)
first = ch.bind_shot(con, 'S1', 'data')
ch.bind_shot(con, 'S1', 'data', before=first)


def lock():
    rules = {}
    got = ch.lock(con, 'S1', 'data', rules)
    ride, = got['rides']
    return rules, ride, got['why']


rules, ride, why = lock()
assert rules == dict(data_match_ok=True, data_noise_ok=True, data_sampling_ok=True) and ride['ok'] is True and not why, (rules, ride, why)
assert ride['off_rad'] < 1e-5 and ride['carrier_off_rad'] < 1e-5 and ride['offset_off_deg'] < 1e-3, ride
print('PIN as bound', ride['off_rad'], ride['carrier_off_rad'], ride['offset_off_deg'])

# the carrier against its data: a turn the curves do not hold (0.1 mrad is allowed)
for turn, holds in ((.05e-3, True), (.15e-3, False)):
    carrier.delta_rotation_euler = (0, 0, turn)
    rules, ride, why = lock()
    said = [w for w in why if 'is not where the data puts it as the file plays' in w]
    assert abs(ride['carrier_off_rad'] - turn) < 1e-5, (turn, ride)
    assert rules['data_match_ok'] is holds and ride['ok'] is holds and bool(said) is not holds, (turn, rules, ride, why)
    assert rules['data_noise_ok'] is True and rules['data_sampling_ok'] is True, rules
    assert holds or len(why) == 1, why
    print('PIN carrier', turn, rules['data_match_ok'])
carrier.delta_rotation_euler = (0, 0, 0)

# the rider against the place the contract gives it: 0.01 degrees, and the measurement's own 0.1 mrad
for turn, holds in ((.25e-3, True), (.30e-3, False)):
    s.camera.rotation_euler = (off[3], off[4], off[5] + turn)
    rules, ride, why = lock()
    said = [w for w in why if 'from the place the contract gives it' in w]
    assert abs(math.radians(ride['offset_off_deg']) - turn) < 1e-5, (turn, ride)
    assert rules['data_match_ok'] is holds and ride['ok'] is holds and bool(said) is not holds, (turn, rules, ride, why)
    assert rules['data_noise_ok'] is True and rules['data_sampling_ok'] is True, rules
    assert holds or ('within 0.001 m and 0.01 degrees' in said[0] and len(why) == 1), why
    print('PIN rider', turn, rules['data_match_ok'])
''')
got = [line for line in out.splitlines() if line.startswith('PIN ')]
assert len(got) == 5, out[-1500:]
print('\n'.join(got))
print('The carrier holds at 0.05 mrad from its data and fails at 0.15; the rider holds at 0.25 mrad from its place and '
      'fails at 0.30; each failure sets data_match_ok false and nothing else.')
