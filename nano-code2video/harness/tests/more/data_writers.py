# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""kit/channels.py written() and second_writers(): who writes a value as a file plays, read from the open file alone.
Inside Blender on the CPU (_data_writers.py); nothing is played, nothing is rendered, no model session.

A rig is bound by the kit's own bake() and bake_pose() (an object's place, a bone's, a lens, an aperture, a shape
key, a node socket, a number of an object's own: 18 components of seven channels), and one thing is planted at a time.

1. A right file: written() has every led value with exactly one writer, the curve that the kit's own _find() finds;
   second_writers() refuses nothing, with and without the things a caller watches, and lists what the two led
   places hang on. So with an action that two datablocks share, a slot each.
2. A curve or a driver of another datablock that reaches a led value through a pointer path is named with its
   datablock, its path and its kind: the lens from the scene (a curve, a driver) and from the camera object, the
   carrier from the scene and from the arm, with the component written into the path, through a constraint's
   target, a modifier's object and a pointer property, from the node tree inside a material, a bone, a shape key
   and an object's own number from another datablock.
3. Two writers inside one datablock: a driver on the led value, an NLA strip beside the action, the action moved
   into a strip, another path of the same datablock (one more curve, and the binding itself moved there), one more
   curve under the binding's own path, a curve of a single number with another index (beside the binding, and
   the binding itself), a driver in place of the binding.
4. What decides where a led thing is after its curves have written: a constraint (also switched off) on a led
   object and on a led bone, an IK chain from a bone below that reaches the led bone (not one that ends under
   it; two chains nearest first), a rigid body. On a thing no channel leads, and on a thing whose led value is no
   place, they are in written() and are not refused.
5. What a thing with a led place hangs on is listed up to the next thing that data leads, an armature and a bone
   parent too, and is not a refusal.
6. A value of a watched thing that no channel leads is listed when another datablock writes it, and only when the
   thing is given as watched; a curve of its own datablock is nothing.
7. What cannot be told is said so and is never silence: a path that cannot be followed, in a led datablock or
   leading into one; a driver whose expression runs Python, in a led datablock or on a thing of one. Elsewhere
   both are in written() with told False and are not refused; a simple expression is told.
In every case written() and second_writers() agree (the writers of a led value, less the binding, are the
findings that name it), the answer is the same when asked twice, and the file stands at the frame it stood at."""
import subprocess
import sys
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
p = subprocess.run(['blender', '-b', '--factory-startup', '-t', '4', '--python-exit-code', '1', '-P', str(tree / 'tests' / 'more' / '_data_writers.py'),
                    '--', str(tree / 'kit')], capture_output=True, text=True, timeout=800)
lines = [x for x in p.stdout.splitlines() if x.startswith('WRITERS')]
print('\n'.join(lines))
assert p.returncode == 0 and lines and lines[-1] == 'WRITERS OK', p.stdout[-4000:] + p.stderr[-3000:]
assert 'WRITERS 48 cases' in lines, lines[-2:]
print('data_writers ok')
