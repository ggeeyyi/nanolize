# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The patch of the smoke example fits the file it patches.

On a node without a GPU examples/smoke/job.sh works on a clone of the checkout and puts
examples/smoke/cpu-render.patch on it with `git apply`: six lines of kit/cuda_setup.py that render on the CPU where
no CUDA device is found. The patch is a diff with its context, and `git apply` takes it only where every context
line stands as the patch has it: a change of kit/cuda_setup.py beside that place leaves the patch behind, and the
smoke then ends before its pool is made ("does not apply to kit/cuda_setup.py"). The sandbox of the tests and the
rehearsal of a pool start replace the two lines as text and do not use the patch, so this test does:

1. the patch of the tree goes on a clone that holds the tree's kit/cuda_setup.py, by the two commands of the job
   (`git apply`, then the commit of the patched clone);
2. it changes the one line that raises into the six lines of the CPU fallback and nothing else, and the patched
   file compiles;
3. with a stand-in for Blender whose Cycles lists no CUDA device, and no C2V_NO_RENDER in the environment, the
   file of the tree stops ("no CUDA device found") and the patched file sets Cycles to the CPU and returns the
   name of the fallback; with a CUDA device listed both switch it on;
4. plants: a context line of the file moved, and a patch whose context is stale, are refused by the command of 1;
5. the three lines of the job that do this (the clone, `git apply`, the commit) stand in examples/smoke/job.sh as
   this test holds them, one after the other; run by bash on a checkout they leave the patched file in the clone,
   and with a patch whose context is stale they end with the words of the job.

What the patch has to do is written here and not read from the tree: the tree is read for the two files, and the
job for the three lines held here.
No Blender, no session, no GPU.

    python smoke_patch.py TREE
"""
import difflib
import os
import subprocess
import sys
import tempfile
import types
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
FILE = 'kit/cuda_setup.py'
PATCH = tree / 'examples/smoke/cpu-render.patch'
RAISES = '        raise RuntimeError("no CUDA device found")\n'
FALLBACK = ('        # SMOKE EXAMPLE ONLY (a node without a GPU): render on the CPU. Never part of a production tree.\n'
            '        scene = scene or bpy.context.scene\n'
            '        scene.render.engine = "CYCLES"\n'
            '        scene.cycles.device = "CPU"\n'
            '        scene.cycles.use_auto_tile = False\n'
            '        return ["CPU (fallback, smoke example)"]\n')
NO_FIT = 'examples/smoke/cpu-render.patch does not apply to kit/cuda_setup.py'      # the words the job ends with
tmp = tempfile.TemporaryDirectory()
root = Path(tmp.name).resolve()
env = dict({k: v for k, v in os.environ.items() if not k.startswith('GIT_')}, GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_SYSTEM='/dev/null')


def git(where, *a):
    p = subprocess.run(['git', '-C', str(where), *a], capture_output=True, text=True, env=env, timeout=120)
    return p.returncode, (p.stdout + p.stderr).strip()


def smoke_clone(name, data, patch):
    """A checkout that holds kit/cuda_setup.py with these bytes, and the job's two commands on it. Returns the
    patched text and None, or None and the words the job would end with."""
    src = root / name
    (src / 'kit').mkdir(parents=True)
    (src / FILE).write_bytes(data)
    for a in (('init', '-q'), ('add', '-A'), ('-c', 'user.name=test', '-c', 'user.email=test@example.invalid', 'commit', '-q', '-m', 'the checkout')):
        rc, said = git(src, *a)
        assert rc == 0, (a, said)
    rc, said = git(src, 'apply', str(patch))
    if rc != 0:
        return None, '%s: %s' % (NO_FIT, said)
    rc, said = git(src, '-c', 'user.name=smoke', '-c', 'user.email=smoke@localhost', 'commit', '-q', '-a', '-m', 'smoke example: Cycles on the CPU where there is no CUDA device')
    if rc != 0:
        return None, 'the patched clone could not be committed: ' + said
    return (src / FILE).read_bytes().decode('utf-8'), None


def call(source, kinds):
    """enable_cuda() of this source with a stand-in for Blender whose Cycles lists devices of these kinds, and no
    C2V_NO_RENDER in the environment. Returns what the call returned (or the words it stopped with), the scene and
    the devices."""
    ns = types.SimpleNamespace
    devices = [ns(type=k, name='%s %d' % (k, i), use=k != 'CUDA') for i, k in enumerate(kinds)]
    scene = ns(render=ns(engine=None), cycles=ns(device=None, use_auto_tile=None))
    bpy = types.ModuleType('bpy')
    bpy.context = ns(scene=scene, preferences=ns(addons={'cycles': ns(preferences=ns(compute_device_type=None, devices=devices, refresh_devices=lambda: None))}))
    mod = types.ModuleType('cuda_setup')
    kept, word = sys.modules.get('bpy'), os.environ.pop('C2V_NO_RENDER', None)
    sys.modules['bpy'] = bpy
    try:
        exec(compile(source, FILE, 'exec'), mod.__dict__)
        try:
            got = mod.enable_cuda(scene)
        except RuntimeError as e:
            got = 'STOPPED %s' % e
    finally:
        sys.modules.pop('bpy')
        if kept is not None:
            sys.modules['bpy'] = kept
        if word is not None:
            os.environ['C2V_NO_RENDER'] = word
    return got, scene, devices


# ---------------------------------------------------------------- 1. the patch goes on the file, the way the job puts it there
data = (tree / FILE).read_bytes()
text = data.decode('utf-8')
patched, why = smoke_clone('clone', data, PATCH)
assert why is None, why
print('1. examples/smoke/cpu-render.patch goes on a clone of kit/cuda_setup.py by `git apply`, and the patched clone is committed')

# ---------------------------------------------------------------- 2. what it changes
assert text.count(RAISES) == 1, 'kit/cuda_setup.py has the line that raises %d times' % text.count(RAISES)
assert patched == text.replace(RAISES, FALLBACK), 'the patch does not change the one line that raises into the six lines of the CPU fallback and nothing else:\n' + ''.join(
    difflib.unified_diff(text.replace(RAISES, FALLBACK).splitlines(True), patched.splitlines(True), 'expected', 'patched', n=1))[:3000]
compile(patched, FILE, 'exec')
print('2. it changes the line that raises into the six lines of the CPU fallback, nothing else; the patched file compiles')

# ---------------------------------------------------------------- 3. what the two files do where no CUDA device is listed
got, scene, devices = call(text, ['CPU'])
assert got == 'STOPPED no CUDA device found' and scene.cycles.device is None, (got, scene)
got, scene, devices = call(patched, ['CPU'])
assert got == ['CPU (fallback, smoke example)'], got
assert (scene.render.engine, scene.cycles.device, scene.cycles.use_auto_tile) == ('CYCLES', 'CPU', False) and [d.use for d in devices] == [False], (scene, devices)
for source in (text, patched):
    got, scene, devices = call(source, ['CPU', 'CUDA'])
    assert got == ['CUDA 1'] and (scene.render.engine, scene.cycles.device) == ('CYCLES', 'GPU') and [d.use for d in devices] == [False, True], (got, scene, devices)
print('3. no CUDA device listed: the file of the tree stops, the patched file renders on the CPU; a CUDA device listed: both switch it on')

# ---------------------------------------------------------------- 4. plants
lines = text.splitlines(True)
at = lines.index(RAISES)
assert at >= 7, at
moved = lines[:at - 7] + [lines[at - 2]] + lines[at - 7:at - 2] + lines[at - 1:]         # the line two above the one that raises, five lines higher
assert moved != lines and sorted(moved) == sorted(lines)
got, why = smoke_clone('moved', ''.join(moved).encode('utf-8'), PATCH)
assert got is None and why.startswith(NO_FIT), (why, got)
plines = PATCH.read_bytes().decode('utf-8').splitlines(True)
minus = [i for i, x in enumerate(plines) if x.startswith('-') and not x.startswith('---')]
assert len(minus) == 1 and plines[minus[0]] == '-' + RAISES and all(plines[i].startswith(' ') for i in (minus[0] - 2, minus[0] - 1)), minus
stale = plines[:minus[0] - 2] + ['     # a line that stood here in an earlier form of the file\n'] + plines[minus[0] - 1:]
(root / 'stale.patch').write_text(''.join(stale))
got, why = smoke_clone('stale', data, root / 'stale.patch')
assert got is None and why.startswith(NO_FIT), (why, got)
print('4. plants: a context line of the file moved, and a patch with a stale context line, are refused by `git apply`')

# ---------------------------------------------------------------- 5. the three lines of the job itself
JOB = ('  git -c pack.threads=1 clone -q --no-hardlinks "$TREE" "$SRC" || fail "the checkout could not be cloned"\n',
       '  git -C "$SRC" apply "$TREE/examples/smoke/cpu-render.patch" || fail "%s"\n' % NO_FIT,
       '  git -C "$SRC" -c user.name=smoke -c user.email=smoke@localhost commit -q -a -m "smoke example: Cycles on the CPU where there is no CUDA device" '
       '|| fail "the patched clone could not be committed"\n')
job = (tree / 'examples/smoke/job.sh').read_text()
assert job.count(''.join(JOB)) == 1, 'examples/smoke/job.sh does not hold the three lines of this test once, one after the other'


def job_lines(name, patch, lines=JOB):
    """A committed checkout that holds the tree's kit/cuda_setup.py and this patch, and these lines of the job on it
    by bash, with the job's own way to end. Returns the exit code, what was printed, and the clone's file (None:
    there is no clone)."""
    src, clone = root / name / 'checkout', root / name / 'clone'
    (src / 'kit').mkdir(parents=True)
    (src / 'examples/smoke').mkdir(parents=True)
    (src / FILE).write_bytes(data)
    (src / 'examples/smoke/cpu-render.patch').write_bytes(Path(patch).read_bytes())
    for a in (('init', '-q'), ('add', '-A'), ('-c', 'user.name=test', '-c', 'user.email=test@example.invalid', 'commit', '-q', '-m', 'the checkout')):
        rc, said = git(src, *a)
        assert rc == 0, (a, said)
    script = 'fail() { echo "SMOKE FAIL: $*"; exit 1; }\n' + ''.join(lines) + 'echo "the lines ended"\n'
    p = subprocess.run(['bash', '-c', script], capture_output=True, text=True, env=dict(env, TREE=str(src), SRC=str(clone)), timeout=120)
    return p.returncode, (p.stdout + p.stderr).strip(), (clone / FILE).read_bytes().decode('utf-8') if (clone / FILE).is_file() else None


rc, said, got = job_lines('job', PATCH)
assert rc == 0 and said.endswith('the lines ended') and got == patched, 'the three lines of the job on a checkout of the tree\'s file: exit %d, %s' % (rc, said[-600:])
rc, said, got = job_lines('job_stale', root / 'stale.patch')
assert rc == 1 and 'SMOKE FAIL: ' + NO_FIT in said and 'the lines ended' not in said and got == text, 'the three lines of the job with a stale patch: exit %d, %s' % (rc, said[-600:])
rc, said, got = job_lines('job_no_apply', PATCH, (JOB[0], JOB[2]))                       # plant: the lines without the one that applies the patch
assert rc == 1 and 'SMOKE FAIL: the patched clone could not be committed' in said and got == text, (rc, said[-600:])
other = job.replace(JOB[1], JOB[1].replace('git -C "$SRC" apply ', 'patch -d "$SRC" -p1 -s -i '))             # plant: a job that puts the patch on in another way
assert other != job and other.count(''.join(JOB)) == 0
print('5. the three lines of examples/smoke/job.sh (the clone, `git apply`, the commit) stand there as this test holds them; by bash they leave the patched file in the '
      'clone, and with a stale patch they end with the words of the job. Plants: without the line that applies, the commit ends the job; a job that applies in another '
      'way does not hold the lines')
print('smoke_patch ok')
