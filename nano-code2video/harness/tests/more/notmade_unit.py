# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The kit's
device setup in a real Blender that was started to save and to render nothing (config `compose_save_no_device`),
with the call in the base and with the call in a package. No session, no GPU."""
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'tests/core'))
from fixture import *

s = module()

# ---------------------------------------------------------------- the kit in a real Blender that renders nothing
shots = scene(s)
k = kit()
shutil.copyfile(tree / 'kit/cuda_setup.py', k / 'cuda_setup.py')         # this tree's own device setup, not the sandbox's CPU adapter
CALL = "    import sys; sys.path.insert(0, %r); import cuda_setup; cuda_setup.enable_cuda(bpy.context.scene)\n" % str(k)


def save(name, where, env=None):
    """The command of a save task (checks/compose.py save) on a copy of the set, with the device call put into `where`."""
    work = root / name
    shutil.copytree(s.SET, work / 'out')
    p = work / 'out' / where
    text = p.read_text()
    head = 'def build_base():\n' if where == 'base.py' else 'def build():\n'
    assert text.count(head) == 1
    p.write_text(text.replace(head, head + CALL))
    cmd = ['blender', '-b', '--factory-startup', '--disable-autoexec', '-t', '2', '--python-exit-code', '1', '-P', 'out/build.py',
           '-P', str(k / 'compose_scan.py'), '--', '--shot', 'S1', '--no-shot']
    env = dict({x: v for x, v in os.environ.items() if x != 'C2V_NO_RENDER'}, CUDA_VISIBLE_DEVICES='-1', PWD=str(work), **(env or {}))      # (Blender reads PWD)
    r = subprocess.run(cmd, cwd=work, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=120)
    return r.returncode, r.stdout, work / 'out'


rc, said, out = save('base_before', 'base.py')
assert rc != 0 and 'RuntimeError: no CUDA device found' in said and not (out / 'scene_s1.blend').exists(), said[-1500:]
rc, said, out = save('base_after', 'base.py', dict(C2V_NO_RENDER='1'))
assert rc == 0 and (out / 'scene_s1.blend').stat().st_size > 1000, said[-1500:]
note = lib.read_json(out / 'save_note.json')
assert note['device'] == ['no CUDA device found'] and 'renders nothing' in note['said'] and 'CUDA_SETUP no CUDA device found' in said, (note, said[-800:])
rep = lib.read_json(out / 'preview/build_report.json')
assert rep['base']['ok'] and [r['status'] for r in rep['packages']] == ['loaded'], rep
print('The device call in the base: the save ends at it as before; told that it renders nothing, it saves the set and keeps a note.')

rc, said, out = save('region_before', 'region_box.py')
rep = lib.read_json(out / 'preview/build_report.json')
assert rc == 0 and (out / 'scene_s1.blend').exists() and not (out / 'save_note.json').exists(), said[-1500:]       # it "ends well"
assert rep['packages'][0]['status'] == 'error, stand-ins kept' and 'no CUDA device found' in rep['packages'][0]['error'], rep['packages']
rc, said, out = save('region_after', 'region_box.py', dict(C2V_NO_RENDER='1'))
rep = lib.read_json(out / 'preview/build_report.json')
assert rc == 0 and rep['packages'][0]['status'] == 'loaded' and rep['packages'][0]['objects'] >= 1, rep['packages']
assert lib.read_json(out / 'save_note.json')['device'] == ['no CUDA device found']
print('The device call in a package: the save "ends well" on the stand-ins; told that it renders nothing, the package is built.')

# ---------------------------------------------------------------- anything that renders still stops without a device
code = ("import sys, types\nsys.path.insert(0, %r)\nimport bpy, cuda_setup\n"
        "try:\n    cuda_setup.enable_cuda(bpy.context.scene)\n    print('ENABLED')\nexcept RuntimeError as e:\n    print('STOPPED', e)\n" % str(k))


def setup(env, code=code):
    env = dict({x: v for x, v in os.environ.items() if x != 'C2V_NO_RENDER'}, CUDA_VISIBLE_DEVICES='-1', **env)
    return subprocess.run(['blender', '-b', '--factory-startup', '--python-expr', code], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=90).stdout


for env, want in ((dict(), 'STOPPED no CUDA device found'), (dict(C2V_NO_RENDER='0'), 'STOPPED no CUDA device found'), (dict(C2V_NO_RENDER='1'), 'ENABLED')):
    out = setup(env)
    assert want in out and ('CUDA_SETUP no CUDA device found' in out) == (want == 'ENABLED'), (env.get('C2V_NO_RENDER'), out[-800:])
# Only the missing device is a note. It is told by the library's own list of devices, never by the words of an error:
# a library whose refresh fails ends the task as it always did, also in a task that renders nothing and also when
# its error has the very words of the missing device; and the note is made of the library's empty list alone.
FAKE = ("import sys, types\nsys.path.insert(0, %r)\nimport bpy, cuda_setup\n"
        "class Prefs:\n    compute_device_type = None\n    devices = DEVICES\n    def refresh_devices(self):\n        if SAYS: raise RuntimeError(SAYS)\n"
        "ns = types.SimpleNamespace\nscene = bpy.context.scene\n"
        "cuda_setup.bpy = ns(context=ns(scene=scene, preferences=ns(addons={'cycles': ns(preferences=Prefs())})))\n"
        "try:\n    got = cuda_setup.enable_cuda(scene)\n    print('ENABLED', got, cuda_setup.NOTES, scene.cycles.device)\nexcept RuntimeError as e:\n    print('STOPPED', e, cuda_setup.NOTES)\n" % str(k))
for words in ('the driver did not answer', 'no CUDA device found'):
    for env in (dict(C2V_NO_RENDER='1'), dict()):
        out = setup(env, 'DEVICES, SAYS = [], %r\n' % words + FAKE)
        assert 'STOPPED %s []' % words in out and 'CUDA_SETUP' not in out, (words, env, out[-800:])
out = setup(dict(C2V_NO_RENDER='1'), 'DEVICES, SAYS = [], None\n' + FAKE)
assert "ENABLED [] ['no CUDA device found'] GPU" in out, out[-800:]
out = setup(dict(C2V_NO_RENDER='1'), "import types\nDEVICES, SAYS = [types.SimpleNamespace(type='CUDA', name='card 0', use=False), types.SimpleNamespace(type='OPTIX', name='card 0 rtx', use=True)], None\n" + FAKE)
assert "ENABLED ['card 0'] [] GPU" in out and 'CUDA_SETUP' not in out, out[-800:]             # a device is listed: it is switched on, no note
print('The device setup: a missing device stops whatever renders and is a note in a task that renders nothing; any error of the library stops both.')
text = (tree / 'kit/cuda_setup.py').read_text()
assert text.count('    if not names:\n        raise RuntimeError("no CUDA device found")\n') == 1      # the line the CPU adapters of the tests replace
print('notmade_unit ok')
