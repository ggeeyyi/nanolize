# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Inside Blender (CPU, nothing played, nothing rendered): kit/channels.py written() and second_writers() on a small
rig that the kit's own bake() binds, with one more writer planted at a time.
Run by data_writers.py:  blender -b --factory-startup --python-exit-code 1 -P _data_writers.py -- KIT
Every case prints one line; the last line is WRITERS OK."""
import sys

import bpy
import numpy as np

KIT = sys.argv[sys.argv.index('--') + 1]
sys.path.insert(0, KIT)
import channels as C  # noqa: E402

RATE, N = 96.0, 24
T = np.arange(int(RATE) + 1) / RATE                  # one second of data: frames 1 to 25
PYTHON = 'bpy.context.scene.frame_current * 0'       # an expression that runs Python
CURVES = ('curve', 'NLA strip', 'driver')
DONE = []


class Objects:
    def __getitem__(self, name):                     # (the list of a file that was opened since is another list)
        return bpy.data.objects[name]


O = Objects()


def say(*a):
    print('WRITERS', *a, flush=True)


def empty(name, parent=None):
    ob = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = parent
    return ob


def mesh(name, parent=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = parent
    return ob


def lead(owner, path, channel):
    w = C._width(owner, path)
    return [(owner, path, i, channel) for i in (range(w) if w else [-1])]


def rig():
    """A camera on a plate on an arm on a cart on a base, a crane of three bones, a lamp with a shape, a material
    and a number of its own, a wall. Seven channels, keyed by the kit's own bake() and bake_pose(). Returns what
    they lead, as the lock has it: [(owner, property, component or -1, channel)], 18 components."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps, sc.frame_start, sc.frame_end = 24, 1, N
    cart = mesh('RIG_cart', empty('RIG_base'))
    plate = mesh('RIG_plate', empty('RIG_arm', cart))
    cam = bpy.data.objects.new('CAM_S1', bpy.data.cameras.new('CAM_S1'))
    sc.collection.objects.link(cam)
    cam.parent, sc.camera, cam.data.dof.use_dof = plate, cam, True
    crane = bpy.data.objects.new('RIG_crane', bpy.data.armatures.new('RIG_crane'))
    sc.collection.objects.link(crane)
    bpy.context.view_layer.objects.active = crane
    bpy.ops.object.mode_set(mode='EDIT')
    above = None
    for i, name in enumerate(('jib', 'tip', 'hook')):
        b = crane.data.edit_bones.new(name)
        b.head, b.tail, b.parent = (0, 0, i), (0, 0, i + 1), above
        above = b
    bpy.ops.object.mode_set(mode='OBJECT')
    lamp = mesh('PART_lamp')
    lamp.shape_key_add(name='Basis')
    swell = lamp.shape_key_add(name='swell')
    mat = bpy.data.materials.new('MAT_lamp')
    mat.use_nodes = True
    lamp.data.materials.append(mat)
    glow = mat.node_tree.nodes.new('ShaderNodeEmission')
    glow.name = 'glow'
    lamp['power'] = 1.0
    mesh('SET_wall')
    wave = np.sin(2 * np.pi * T)
    place = np.stack([T, 0 * T, 0.1 * wave], axis=1)
    jib = crane.pose.bones['jib']
    C.bake_pose(cart, place, np.stack([0 * T, 0 * T, 0.5 * wave], axis=1), RATE)
    C.bake_pose(jib, 0.1 * place, np.stack([np.cos(0.2 * wave), 0 * T, np.sin(0.2 * wave), 0 * T], axis=1), RATE)
    C.bake(cam.data, 'lens', 50 + 10 * wave, RATE)
    C.bake(cam.data.dof, 'aperture_fstop', 4 + wave, RATE)
    C.bake(swell, 'value', 0.5 + 0.5 * wave, RATE)
    C.bake(glow.inputs['Strength'], 'default_value', 2 + wave, RATE)
    C.bake(lamp, '["power"]', 1 + wave, RATE)
    return (lead(cart, 'location', 'cart') + lead(cart, 'rotation_euler', 'cart') + lead(jib, 'location', 'jib') + lead(jib, 'rotation_quaternion', 'jib')
            + lead(cam.data, 'lens', 'zoom') + lead(cam.data.dof, 'aperture_fstop', 'stop') + lead(swell, 'value', 'swell')
            + lead(glow.inputs['Strength'], 'default_value', 'glow') + lead(lamp, '["power"]', 'power'))


# ---- one more writer
def curve(idb, path, i=0):
    """One more F-curve in the action of a datablock (in its own slot), with two keys."""
    ad = idb.animation_data or idb.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.new('X_other')
    try:
        fc = ad.action.fcurve_ensure_for_datablock(idb, path, index=i)
    except Exception:
        fc = ad.action.fcurves.new(path, index=i)
    C._write(fc, np.array([1.0, 24.0], dtype=np.float32), np.array([0.0, 1.0]))
    return fc


def driver(idb, path, i=0, expression=None):
    """A driver of a datablock under a path: the sum of the arm's height, or an expression."""
    ad = idb.animation_data or idb.animation_data_create()
    fc = ad.drivers.new(path, index=i)
    if expression:
        fc.driver.type, fc.driver.expression = 'SCRIPTED', expression
        return fc
    fc.driver.type = 'SUM'
    v = fc.driver.variables.new()
    v.type, v.targets[0].id, v.targets[0].data_path = 'SINGLE_PROP', O['RIG_arm'], 'location.z'
    return fc


def strip(idb, keep):
    """The action of a datablock in an NLA strip of it: a copy beside the action (keep), or the action itself moved."""
    ad = idb.animation_data
    act = ad.action.copy() if keep else ad.action
    own = getattr(ad, 'action_slot', None)           # the datablock's own slot, and the slot in its place in a copy
    slot = act.slots[[x.handle for x in ad.action.slots].index(own.handle)] if own is not None else None
    st = ad.nla_tracks.new().strips.new('X', 1, act)
    if slot is not None and hasattr(st, 'action_slot'):
        st.action_slot = slot
    if not keep:
        ad.action = None


def twin():
    """One more curve in the cart's own action under the binding's own path (made under another path, then named
    as the binding is)."""
    fc = C._bag(O['RIG_cart']).new('delta_location', index=0)
    C._write(fc, np.array([1.0, 24.0], dtype=np.float32), np.array([0.0, 1.0]))
    fc.data_path, fc.array_index = 'location', 0
    assert sum(1 for c in C._bag(O['RIG_cart']) if c.data_path == 'location' and c.array_index == 0) == 2


def alias(move):
    """The cart's location by another path of the cart itself: one more curve there, or the binding moved there."""
    O['RIG_cart']['me'] = O['RIG_cart']
    if move:
        C._find(O['RIG_cart'], 'location', 0).data_path = '["me"].location'
    else:
        curve(O['RIG_cart'], '["me"].location', 0)


def pointer(kind):
    """The wall reaches the cart through a pointer of its own; a curve of the wall follows it."""
    wall = O['SET_wall']
    if kind == 'constraint':
        c = wall.constraints.new('COPY_SCALE')
        c.name, c.target, c.mute, path = 'reach', O['RIG_cart'], True, 'constraints["reach"].target.location'
    elif kind == 'modifier':
        m = wall.modifiers.new('reach', 'HOOK')
        m.object, m.strength, path = O['RIG_cart'], 0.0, 'modifiers["reach"].object.location'
    else:
        wall['reach'], path = O['RIG_cart'], '["reach"].location'
    curve(wall, path, 2)
    return path


def node_curve():
    """A curve in the node tree of the lamp's material (a datablock inside another one) that reaches the cart."""
    tree = bpy.data.materials['MAT_lamp'].node_tree
    node = tree.nodes.new('ShaderNodeTexCoord')
    node.name, node.object = 'reach', O['RIG_cart']
    curve(tree, 'nodes["reach"].object.location', 0)
    assert tree.is_embedded_data and tree.name not in bpy.data.node_groups


def ik(bone, count):
    c = O['RIG_crane'].pose.bones[bone].constraints.new('IK')
    c.chain_count = count


def rigid(name):
    bpy.ops.rigidbody.world_add()
    bpy.context.view_layer.objects.active = O[name]
    O[name].select_set(True)
    bpy.ops.rigidbody.object_add(type='PASSIVE')
    assert O[name].rigid_body is not None


def bone_parent():
    O['RIG_cart'].parent, O['RIG_cart'].parent_type, O['RIG_cart'].parent_bone = O['RIG_crane'], 'BONE', 'hook'


# ---- what the two functions say
def rows(found):
    return [(w['kind'], w['holder'], w['path'], w['index'], w['channel'], w['component'], w['told'], w['why']) for w in found]


def agree(leads, found, table):
    """written() and second_writers() are one search: for every led component the writers of its value, less the
    binding, are the findings that name it; for every thing with a led place, what decides its place likewise."""
    seen = set()
    for owner, prop, i, channel in leads:
        name = C._name(prop)
        writers = table.get((C.called(owner), name, i), [])
        binding = ('curve', C.called(owner.id_data), C._full(owner, prop)[1], True)
        told = [w for w in found if w['kind'] in CURVES and w['channel'] == channel and w['component'] == C.called(owner, name, i)]
        assert len(told) == len(writers) - min(1, writers.count(binding)), (C.called(owner, name, i), writers, rows(told))
        for w in told:
            assert any(x[:2] == (w['kind'], w['holder']) and x[2] in (w['path'], w['path'] + '[1]') for x in writers), (rows([w]), writers)
        if name in C.PLACE and C.called(owner) not in seen:
            seen.add(C.called(owner))
            deciding = table.get((C.called(owner), C.ITS_PLACE, -1), [])
            told = [w for w in found if w['kind'] in ('constraint', 'rigid body') and w['component'] == C.called(owner)]
            assert sorted((w['kind'], w['holder'], w['path'], True) for w in told) == sorted(deciding), (deciding, rows(told))


PARENTS = [('parent', 'Object "RIG_base"', 'parent_type OBJECT', -1, 'cart', 'Object "RIG_cart"', True, ''),
           ('parent', 'Object "RIG_crane"', 'its armature', -1, 'jib', 'Object "RIG_crane" pose.bones["jib"]', True, '')]


def case(name, plant=None, expect=(), watched=None, parents=PARENTS, also=None, table=None):
    """The rig, one thing planted, and what second_writers() must say of it, word for word and in order: `expect`
    for what is refused, `parents` for what the led things hang on. watched: names of things given as watched
    (the answer without them must then be `also`). table: values that written() must have, with their writers."""
    leads = rig()
    said = plant() if plant else None
    sc = bpy.context.scene
    at, dirty = sc.frame_current, bpy.data.is_dirty
    things = [bpy.data.cameras[n[4:]] if n.startswith('cam:') else O[n] for n in watched or ()]
    found = C.second_writers(leads, things)
    refused, hang = [w for w in found if w['kind'] != 'parent'], [w for w in found if w['kind'] == 'parent']
    assert rows(refused) == list(expect), (name, rows(refused))
    assert rows(hang) == list(parents), (name, rows(hang))
    if watched is not None:
        assert rows([w for w in C.second_writers(leads) if w['kind'] != 'parent']) == list(also or ()), name
    assert rows(C.second_writers(leads, things)) == rows(found), name       # asked twice: the same answer
    w = C.written()
    assert w == C.written(), name
    for value, writers in (table or {}).items():
        assert sorted(w.get(value) or []) == sorted(writers), (name, value, w.get(value))
    agree(leads, C.second_writers(leads), w)
    assert sc.frame_current == at and bpy.data.is_dirty == dirty, name      # nothing played, nothing changed
    for x in found:
        assert isinstance(C.writer_text(x), str) and C.writer_text(x)
    DONE.append(name)
    say(name, len(refused), 'refused', len(hang), 'hung', len(w), 'values', said if said else '')
    return leads, found, w


def one(kind, holder, path, index, channel, component, told=True, why=''):
    return [(kind, holder, path, index, channel, component, told, why)]


CART0, LENS, CAM, SCENE = 'Object "RIG_cart" location[0]', 'Camera "CAM_S1" lens', 'Camera "CAM_S1"', 'Scene "Scene"'
JIB = 'Object "RIG_crane" pose.bones["jib"]'
DEAD, RUNS = 'its path cannot be followed', 'its expression runs Python'

# ---- 1. a right file: every led value has one writer, the binding, and it is the curve the kit finds
leads, found, w = case('right')
assert len(leads) == 18 and len(w) == 18 and all(len(v) == 1 for v in w.values()), sorted(w)
for owner, prop, i, channel in leads:
    fc = C._find(owner, prop, i)
    assert fc is not None and w[(C.called(owner), C._name(prop), i)] == [('curve', C.called(owner.id_data), fc.data_path, True)], (C.called(owner), prop, i)
tree = C.called(bpy.data.materials['MAT_lamp'].node_tree)
assert tree.startswith('ShaderNodeTree "'), tree
for value, writer in {('Object "RIG_cart"', 'location', 0): ('curve', 'Object "RIG_cart"', 'location', True),
                      ('Object "RIG_cart"', 'rotation_euler', 2): ('curve', 'Object "RIG_cart"', 'rotation_euler', True),
                      (JIB, 'rotation_quaternion', 3): ('curve', 'Object "RIG_crane"', 'pose.bones["jib"].rotation_quaternion', True),
                      (CAM, 'lens', -1): ('curve', CAM, 'lens', True),
                      (CAM + ' dof', 'aperture_fstop', -1): ('curve', CAM, 'dof.aperture_fstop', True),
                      ('Key "Key" key_blocks["swell"]', 'value', -1): ('curve', 'Key "Key"', 'key_blocks["swell"].value', True),
                      (tree + ' nodes["glow"].inputs[1]', 'default_value', -1): ('curve', tree, 'nodes["glow"].inputs[1].default_value', True),
                      ('Object "PART_lamp"', '["power"]', -1): ('curve', 'Object "PART_lamp"', '["power"]', True)}.items():
    assert w[value] == [writer], (value, w.get(value))
assert [C.writer_text(x) for x in found] == ['Object "RIG_cart" (channel cart): it hangs on Object "RIG_base" (parent_type OBJECT)',
                                             JIB + ' (channel jib): it hangs on Object "RIG_crane" (its armature)'], [C.writer_text(x) for x in found]
# with the camera's way and the led things given as watched too, a right file is as clean
case('right, watched', watched=['cam:CAM_S1', 'CAM_S1', 'RIG_plate', 'RIG_arm', 'RIG_cart', 'RIG_base', 'RIG_crane', 'PART_lamp'])



def shared():
    """The camera object in the action of its camera data, with a slot of its own and a curve of its own there."""
    cam = O['CAM_S1']
    act = cam.data.animation_data.action
    cam.animation_data_create().action = act
    cam.animation_data.action_slot = act.slots.new('OBJECT', 'CAM_S1')
    fc = act.fcurve_ensure_for_datablock(cam, 'location', index=0)
    C._write(fc, np.array([1.0, 24.0], dtype=np.float32), np.array([0.0, 1.0]))
    return dict(slots=len(act.slots), action=act.name)


leads, found, w = case('an action shared by two datablocks, a slot each', shared,
                       table={(CAM, 'lens', -1): [('curve', CAM, 'lens', True)], ('Object "CAM_S1"', 'location', 0): [('curve', 'Object "CAM_S1"', 'location', True)]})
assert len(w) == 19 and all(len(v) == 1 and v[0][3] for v in w.values()), sorted(w.items())

# ---- 2. a curve or a driver of another datablock that reaches a led value through a pointer path
leads, found, w = case('lens from the scene, a curve', lambda: curve(bpy.context.scene, 'camera.data.lens'),
                       one('curve', SCENE, 'camera.data.lens', -1, 'zoom', LENS),
                       table={(CAM, 'lens', -1): [('curve', SCENE, 'camera.data.lens', True), ('curve', CAM, 'lens', True)]})
assert C.writer_text(found[0]) == LENS + ' has a second writer beside channel zoom: a curve in the animation of Scene "Scene" (camera.data.lens)', C.writer_text(found[0])
case('lens from the camera object, a curve', lambda: curve(O['CAM_S1'], 'data.lens'), one('curve', 'Object "CAM_S1"', 'data.lens', -1, 'zoom', LENS))
leads, found, w = case('lens from the scene, a driver', lambda: driver(bpy.context.scene, 'camera.data.lens'),
                       one('driver', SCENE, 'camera.data.lens', -1, 'zoom', LENS))
assert C.writer_text(found[0]) == LENS + ' has a second writer beside channel zoom: a driver in the animation of Scene "Scene" (camera.data.lens)', C.writer_text(found[0])
case('carrier from the scene, a curve', lambda: curve(bpy.context.scene, 'camera.parent.parent.parent.location', 0),
     one('curve', SCENE, 'camera.parent.parent.parent.location', 0, 'cart', CART0))
case('carrier from the arm, a driver', lambda: driver(O['RIG_arm'], 'parent.rotation_euler', 2),
     one('driver', 'Object "RIG_arm"', 'parent.rotation_euler', 2, 'cart', 'Object "RIG_cart" rotation_euler[2]'))
case('a component written into the path', lambda: curve(bpy.context.scene, 'camera.parent.parent.parent.location[1]', 0),
     one('curve', SCENE, 'camera.parent.parent.parent.location[1]', 1, 'cart', 'Object "RIG_cart" location[1]'))
for kind, path in (('constraint', 'constraints["reach"].target.location'), ('modifier', 'modifiers["reach"].object.location'), ('own', '["reach"].location')):
    more = [] if kind != 'constraint' else [('Object "SET_wall"', C.ITS_PLACE, -1)]
    leads, found, w = case('through a pointer: ' + kind, lambda: pointer(kind), one('curve', 'Object "SET_wall"', path, 2, 'cart', 'Object "RIG_cart" location[2]'))
    assert [v for v in w if v[1] == C.ITS_PLACE] == more, [v for v in w if v[1] == C.ITS_PLACE]
case('from a node tree inside a material', node_curve, one('curve', tree, 'nodes["reach"].object.location', 0, 'cart', CART0))
case('a bone from the scene', lambda: curve(bpy.context.scene, 'objects["RIG_crane"].pose.bones["jib"].rotation_quaternion', 2),
     one('curve', SCENE, 'objects["RIG_crane"].pose.bones["jib"].rotation_quaternion', 2, 'jib', JIB + ' rotation_quaternion[2]'))
case('a shape from the lamp', lambda: driver(O['PART_lamp'], 'data.shape_keys.key_blocks["swell"].value'),
     one('driver', 'Object "PART_lamp"', 'data.shape_keys.key_blocks["swell"].value', -1, 'swell', 'Key "Key" key_blocks["swell"] value'))
case('a number of its own from the scene', lambda: curve(bpy.context.scene, 'objects["PART_lamp"]["power"]'),
     one('curve', SCENE, 'objects["PART_lamp"]["power"]', -1, 'power', 'Object "PART_lamp" ["power"]'))

# ---- 3. two writers inside one datablock
case('a driver in the led datablock itself', lambda: driver(bpy.data.cameras['CAM_S1'], 'lens'), one('driver', CAM, 'lens', -1, 'zoom', LENS))
STRIPS = [('NLA strip', CAM, 'lens', -1, 'zoom', LENS, True, ''), ('NLA strip', CAM, 'dof.aperture_fstop', -1, 'stop', CAM + ' dof aperture_fstop', True, '')]
leads, found, w = case('an NLA strip beside the action', lambda: strip(bpy.data.cameras['CAM_S1'], True), STRIPS,
                       table={(CAM, 'lens', -1): [('curve', CAM, 'lens', True), ('NLA strip', CAM, 'lens', True)]})
assert C.writer_text(found[0]) == LENS + ' has a second writer beside channel zoom: a curve in an NLA strip of Camera "CAM_S1" (lens)', C.writer_text(found[0])
case('the action moved into an NLA strip', lambda: strip(bpy.data.cameras['CAM_S1'], False), STRIPS,       # the only writer, and it is not the binding
     table={(CAM, 'lens', -1): [('NLA strip', CAM, 'lens', True)]})
case('another path of the same datablock', lambda: alias(False), one('curve', 'Object "RIG_cart"', '["me"].location', 0, 'cart', CART0),
     table={('Object "RIG_cart"', 'location', 0): [('curve', 'Object "RIG_cart"', 'location', True), ('curve', 'Object "RIG_cart"', '["me"].location', True)]})
case('the binding under another path', lambda: alias(True), one('curve', 'Object "RIG_cart"', '["me"].location', 0, 'cart', CART0),
     table={('Object "RIG_cart"', 'location', 0): [('curve', 'Object "RIG_cart"', '["me"].location', True)]})
case('one more curve under the binding\'s path', twin, one('curve', 'Object "RIG_cart"', 'location', 0, 'cart', CART0),
     table={('Object "RIG_cart"', 'location', 0): [('curve', 'Object "RIG_cart"', 'location', True)] * 2})
case('a curve of a single number with another index', lambda: curve(bpy.data.cameras['CAM_S1'], 'lens', 1), one('curve', CAM, 'lens', -1, 'zoom', LENS),
     table={(CAM, 'lens', -1): [('curve', CAM, 'lens', True), ('curve', CAM, 'lens[1]', True)]})
case('the binding with another index', lambda: setattr(C._find(bpy.data.cameras['CAM_S1'], 'lens', -1), 'array_index', 1), one('curve', CAM, 'lens', -1, 'zoom', LENS),
     table={(CAM, 'lens', -1): [('curve', CAM, 'lens[1]', True)]})
case('a driver in place of the binding', lambda: (C._bag(bpy.data.cameras['CAM_S1']).remove(C._find(bpy.data.cameras['CAM_S1'], 'lens', -1)),
                                                  driver(bpy.data.cameras['CAM_S1'], 'lens')) and None, one('driver', CAM, 'lens', -1, 'zoom', LENS),
     table={(CAM, 'lens', -1): [('driver', CAM, 'lens', True)]})

# ---- 4. what decides where a led thing is after its curves have written
leads, found, w = case('a constraint on a led object, switched off', lambda: setattr(O['RIG_cart'].constraints.new('COPY_ROTATION'), 'mute', True),
                       one('constraint', 'Object "RIG_cart"', 'constraints["Copy Rotation"]', -1, 'cart', 'Object "RIG_cart"'),
                       table={('Object "RIG_cart"', C.ITS_PLACE, -1): [('constraint', 'Object "RIG_cart"', 'constraints["Copy Rotation"]', True)]})
assert C.writer_text(found[0]) == 'Object "RIG_cart" (channel cart): a constraint on Object "RIG_cart" (constraints["Copy Rotation"])', C.writer_text(found[0])
case('a constraint on a led bone', lambda: O['RIG_crane'].pose.bones['jib'].constraints.new('LIMIT_ROTATION') and None,
     one('constraint', 'Object "RIG_crane"', 'pose.bones["jib"].constraints["Limit Rotation"]', -1, 'jib', JIB))
HOOK = ('constraint', 'Object "RIG_crane"', 'pose.bones["hook"].constraints["IK"]', -1, 'jib', JIB, True, '')
TIP = ('constraint', 'Object "RIG_crane"', 'pose.bones["tip"].constraints["IK"]', -1, 'jib', JIB, True, '')
case('an IK chain from below, to the root', lambda: ik('hook', 0), [HOOK],
     table={(JIB, C.ITS_PLACE, -1): [HOOK[:3] + (True,)], ('Object "RIG_crane" pose.bones["tip"]', C.ITS_PLACE, -1): [HOOK[:3] + (True,)],
            ('Object "RIG_crane" pose.bones["hook"]', C.ITS_PLACE, -1): [HOOK[:3] + (True,)]})
case('an IK chain from below, three bones', lambda: ik('hook', 3), [HOOK])
leads, found, w = case('an IK chain from below that ends under the led bone', lambda: ik('hook', 2))
assert (JIB, C.ITS_PLACE, -1) not in w and ('Object "RIG_crane" pose.bones["tip"]', C.ITS_PLACE, -1) in w, sorted(v for v in w if v[1] == C.ITS_PLACE)
case('two IK chains from below: the nearer first', lambda: (ik('hook', 0), ik('tip', 2)) and None, [TIP, HOOK])
leads, found, w = case('a rigid body on a led object', lambda: rigid('RIG_cart'), one('rigid body', 'Object "RIG_cart"', 'rigid_body', -1, 'cart', 'Object "RIG_cart"'))
assert C.writer_text(found[0]) == 'Object "RIG_cart" (channel cart): a rigid body on Object "RIG_cart" (rigid_body)', C.writer_text(found[0])
leads, found, w = case('a constraint and a rigid body on things no channel leads',
                       lambda: (O['SET_wall'].constraints.new('COPY_ROTATION'), rigid('RIG_plate'), O['RIG_crane'].pose.bones['tip'].constraints.new('LIMIT_ROTATION')) and None,
                       table={('Object "SET_wall"', C.ITS_PLACE, -1): [('constraint', 'Object "SET_wall"', 'constraints["Copy Rotation"]', True)],
                              ('Object "RIG_plate"', C.ITS_PLACE, -1): [('rigid body', 'Object "RIG_plate"', 'rigid_body', True)]})
assert len(w) == 21, sorted(w)
case('a constraint on a thing with a led number that is no place', lambda: O['PART_lamp'].constraints.new('COPY_ROTATION') and None)

# ---- 5. what a thing with a led place hangs on: listed, up to the next thing that data leads, and not refused
case('the crane on the plate', lambda: setattr(O['RIG_crane'], 'parent', O['RIG_plate']),
     parents=PARENTS + [('parent', 'Object "RIG_plate"', 'parent_type OBJECT', -1, 'jib', JIB, True, ''),
                        ('parent', 'Object "RIG_arm"', 'parent_type OBJECT', -1, 'jib', JIB, True, '')])
case('the cart on a bone of the crane', bone_parent,
     parents=[('parent', 'Object "RIG_crane" pose.bones["hook"]', 'parent_type BONE', -1, 'cart', 'Object "RIG_cart"', True, ''),
              ('parent', 'Object "RIG_crane" pose.bones["tip"]', 'its parent bone', -1, 'cart', 'Object "RIG_cart"', True, ''), PARENTS[1]])

case('the cart on a thing whose led number is no place', lambda: setattr(O['RIG_cart'], 'parent', O['PART_lamp']),
     parents=[('parent', 'Object "PART_lamp"', 'parent_type OBJECT', -1, 'cart', 'Object "RIG_cart"', True, ''), PARENTS[1]])

# ---- 6. a value of a thing that a caller watches, written from another datablock; from its own it is nothing
SHIFT = one('curve', SCENE, 'camera.data.shift_x', -1, None, CAM + ' shift_x')
leads, found, w = case('a watched value from the scene', lambda: (curve(bpy.context.scene, 'camera.data.shift_x'), curve(bpy.data.cameras['CAM_S1'], 'shift_y')) and None,
                       SHIFT, watched=['cam:CAM_S1'], table={(CAM, 'shift_x', -1): [('curve', SCENE, 'camera.data.shift_x', True)],
                                                             (CAM, 'shift_y', -1): [('curve', CAM, 'shift_y', True)]})
assert C.writer_text(found[0]) == CAM + ' shift_x is written from another datablock than its own: a curve in the animation of Scene "Scene" (camera.data.shift_x)', C.writer_text(found[0])
case('a watched thing from the scene, a component', lambda: driver(bpy.context.scene, 'camera.parent.parent.location', 1),
     one('driver', SCENE, 'camera.parent.parent.location', 1, None, 'Object "RIG_arm" location[1]'), watched=['RIG_arm'])
case('a led value from the scene is one finding, watched or not', lambda: curve(bpy.context.scene, 'camera.data.lens'),
     one('curve', SCENE, 'camera.data.lens', -1, 'zoom', LENS), watched=['cam:CAM_S1'], also=one('curve', SCENE, 'camera.data.lens', -1, 'zoom', LENS))

# ---- 7. what cannot be told: a path that cannot be followed, a driver that runs Python; in or into a led datablock
leads, found, w = case('a dead path in a led datablock', lambda: (curve(O['RIG_cart'], 'nowhere.at_all'), curve(O['RIG_crane'], 'pose.nowhere')) and None,
                       one('curve', 'Object "RIG_cart"', 'nowhere.at_all', 0, None, None, False, DEAD)
                       + one('curve', 'Object "RIG_crane"', 'pose.nowhere', 0, None, None, False, DEAD),
                       table={('Object "RIG_cart"', None, 0): [('curve', 'Object "RIG_cart"', 'nowhere.at_all', False)],
                              ('Object "RIG_crane"', None, 0): [('curve', 'Object "RIG_crane"', 'pose.nowhere', False)]})
assert C.writer_text(found[0]) == 'it cannot be told what a curve in the animation of Object "RIG_cart" writes (nowhere.at_all[0]): its path cannot be followed', C.writer_text(found[0])
case('a dead path that leads into a led datablock', lambda: driver(bpy.context.scene, 'camera.data.nowhere.at_all', 2),
     one('driver', SCENE, 'camera.data.nowhere.at_all', 2, None, None, False, DEAD), table={(CAM, None, 2): [('driver', SCENE, 'camera.data.nowhere.at_all', False)]})
case('dead paths elsewhere', lambda: (curve(bpy.context.scene, 'camera.nowhere'), curve(O['SET_wall'], 'nowhere'), curve(bpy.context.scene, 'nowhere[3].at')) and None,
     table={('Object "CAM_S1"', None, 0): [('curve', SCENE, 'camera.nowhere', False)], ('Object "SET_wall"', None, 0): [('curve', 'Object "SET_wall"', 'nowhere', False)],
            (SCENE, None, 0): [('curve', SCENE, 'nowhere[3].at', False)]})
leads, found, w = case('a driver that runs Python in a led datablock', lambda: dict(simple=bool(driver(O['RIG_cart'], 'pass_index', 0, PYTHON).driver.is_simple_expression)),
                       one('driver', 'Object "RIG_cart"', 'pass_index', -1, None, None, False, RUNS),
                       table={('Object "RIG_cart"', 'pass_index', -1): [('driver', 'Object "RIG_cart"', 'pass_index', False)]})
assert C.writer_text(found[0]) == 'it cannot be told what a driver in the animation of Object "RIG_cart" writes (pass_index): its expression runs Python', C.writer_text(found[0])
case('a driver that runs Python in a led datablock, on another thing', lambda: driver(O['RIG_cart'], 'parent.pass_index', 0, PYTHON) and None,
     one('driver', 'Object "RIG_cart"', 'parent.pass_index', -1, None, None, False, RUNS),
     table={('Object "RIG_base"', 'pass_index', -1): [('driver', 'Object "RIG_cart"', 'parent.pass_index', False)]})
case('a driver that runs Python on a led datablock, from elsewhere', lambda: (pointer('constraint'), driver(O['SET_wall'], 'constraints["reach"].target.pass_index', 0, PYTHON)) and None,
     one('curve', 'Object "SET_wall"', 'constraints["reach"].target.location', 2, 'cart', 'Object "RIG_cart" location[2]')
     + one('driver', 'Object "SET_wall"', 'constraints["reach"].target.pass_index', -1, None, None, False, RUNS))
case('a driver that runs Python elsewhere, and a simple expression in a led datablock',
     lambda: dict(simple=bool(driver(O['RIG_cart'], 'pass_index', 0, 'frame * 2').driver.is_simple_expression), python=not driver(O['SET_wall'], 'pass_index', 0, PYTHON).driver.is_simple_expression),
     table={('Object "SET_wall"', 'pass_index', -1): [('driver', 'Object "SET_wall"', 'pass_index', False)],
            ('Object "RIG_cart"', 'pass_index', -1): [('driver', 'Object "RIG_cart"', 'pass_index', True)]})
case('a driver that runs Python on a led value: a second writer by name', lambda: driver(bpy.data.cameras['CAM_S1'], 'lens', 0, PYTHON) and None,
     one('driver', CAM, 'lens', -1, 'zoom', LENS), table={(CAM, 'lens', -1): [('curve', CAM, 'lens', True), ('driver', CAM, 'lens', False)]})

say('%d cases' % len(DONE))
print('WRITERS OK')
