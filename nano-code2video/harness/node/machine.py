# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The one machine of the backend `local`: its GPUs, what is measured on them, the limits that follow, and what a
session is told about it. Nothing here is read with the backend `slurm`.

A site file with `backend: "local"` names the GPUs the harness may use and, if it wants, three limits and one choice:

    local.gpus            [0] or ["GPU-..."]: 1, 2, 4 or 8 cards, each by its index in `nvidia-smi` or by its UUID
    local.sessions        model sessions at once on the machine, with or without a GPU
    local.seats_per_gpu   sessions that share one GPU
    local.renders         render workers at once (each has a GPU to itself)
    local.frame_seconds   "stretched" (also when left out) or "reference"

measure() reads the machine: the named cards (index, UUID, name, memory, device file), the driver, the CPU threads
and the memory this process may use, Blender, and with a short render benchmark the seconds one sample takes on
each card. A limit the site file leaves out is derived from these facts and says so. write() keeps the facts as
POOL/machine.json (the check of a pool, and the local job before its worker starts), to_run() copies them once into RUN/machine.json, so
the texts and the seconds of a run stay what they were when it was made.

Speed. A frame is rendered inside a number of seconds (kit/shotcheck.py), so a slower card reaches fewer samples.
REFERENCE is what the benchmark measured on the card the seconds were chosen on; `factor` is how many times longer
one sample takes here (never below 1). With `local.frame_seconds` "stretched" a frame gets that many times its
seconds (stretch()), so it reaches the samples the reference card reaches. "reference" keeps the seconds: frames
then have fewer samples, and the records say how many. The factor is what a card gave while it was measured:
benchmark() reads before and after what else used the card (load()), keeps the two readings with the result and
says whether the card was free (free()). Nothing is corrected for it. A measure of a card that was not free is
said as that (verdicts(), busy()) and is not kept: the next measure() renders again.

Memory. A render never shares its card with another task of the harness. A render whose own output says that the
card ran out of memory (memory_short()) is reported with the word WORD and with gpu_mem(): the size of the card
and the most that was seen in use. It is never answered by a smaller picture, fewer samples or fewer frames.

Standard library only, and old Pythons can read it: the supply and the check import it with whatever `python3`
the machine has. in_blender() alone runs inside Blender (benchmark() starts it there)."""
import hashlib
import inspect
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import textwrap
import time
import tokenize
from pathlib import Path

VERSION = 1                       # of the facts: read() refuses a file of another version
FILE = 'machine.json'
COUNTS = (1, 2, 4, 8)             # how many cards `local.gpus` may name
FRAME_SECONDS = ('stretched', 'reference')      # the first is the one of a site file without the key
WORD = 'gpu_memory_short'         # the failure word of a render that did not fit its card
SEATS_MOST, PACK_MOST = 6, 4      # what a node takes per GPU and puts together on one today (PILOT_MAXPG, PILOT_PACK)
# GPU memory one Blender process of a session holds while it renders a check picture. Measured on the reference
# card with the minimal example at 960 x 540: 3,898 to 5,082 MiB per process. A consumer card was not measured.
PROCESS_MB = 5120
HEADROOM_MB = 1024                # of each card, left to whatever else uses it (a desktop)
# What one model session is counted as when `local.sessions` is derived. NOT measured: starting values.
SESSION_THREADS, SESSION_RAM_MB = 2, 4096
# The benchmark: samples of the two timed renders, the picture, the samples of the first render, the rounds.
BENCH = dict(low=128, high=768, size=(1920, 1080), warm=16, rounds=3)
# What the benchmark measured on the card the seconds of a frame were chosen on. `bench` is bench_id() of the
# benchmark it was measured with: a changed benchmark needs a new measurement (the module's test holds that).
REFERENCE = dict(card='NVIDIA H100 80GB HBM3', total_mb=81559, driver='535.216.03', blender='4.5.17 LTS',
                 bench='7a2c9a9833f1', per_sample_s=0.02736,
                 measured='2026-12-24: the median of 7 runs, each alone on one of two cards (0.02708 to 0.02743 s); '
                          'with both cards of the node busy 0.02736 to 0.02791 s'
                          '; measured again 2026-12-26 under the name above, on the same kind of card with the same driver and '
                          'Blender: the median of 7 runs alone 0.02740 s (0.02737 to 0.02744 s), with both cards busy 0.02720 '
                          'to 0.02745 s: the same reference, the value is kept')
SAME = 0.03                       # a card within this of the reference is as fast as it (the spread of the runs above)
# The config keys of a run that are render time handed to the kit: seconds of a frame (`budget`, by size of shot),
# seconds of a view (`view_s`), minutes of a reel (`reel_min`). stretched() multiplies them.
SECONDS = ('budget', 'view_s', 'reel_min')
SAMPLE = re.compile(r'\bSample (\d+)/(\d+)')      # Blender's status line of a render: samples done / samples asked
SMI = ['nvidia-smi', '--query-gpu=index,uuid,name,memory.total,memory.used,driver_version', '--format=csv,noheader,nounits']
# The paths of the GPU driver. They are not written out: driver_files() below asks the machine for them, once a process,
# and fills these three names. node/box.sh and node/agent.py ask fence() below, and the tests take the paths from here.
DRIVERS = '/proc/driver'                    # the kernel lists its drivers here: the GPU driver's folder is the one that holds `gpus` (driver_files)
DEVICES = '/dev'                            # ... and the name of that folder is the name of the driver's device files here
OWN = ('ctl', '-uvm', '-uvm-tools', '-modeset')         # the driver's own device files: its name with each of these endings
NAMED = re.compile(r'[A-Za-z0-9_-]+\Z')     # what the name of a driver's device files is made of (driver_files() takes no other name)
PROC = None                                 # one folder per card; `information` holds its UUID and the number N of its device file
DEV = None                                  # the device file of the card with that number (a text with %d)
DEV_OWN = None                              # the driver's own device files
_ASKED = []                                 # what driver_files() found in this process: [(a sentence or None, whether it is a refusal)]
KEYS = ('local.gpus', 'local.sessions', 'local.seats_per_gpu', 'local.renders', 'local.frame_seconds')
# What the output of a render says when the card ran out of memory (Cycles and the CUDA driver, Blender 4.5).
SHORT = re.compile(r'out of memory in (cu\w+|CUDA)|\(out of memory\)|out of GPU( and shared host)? memory|CUDA_ERROR_OUT_OF_MEMORY', re.I)
BULLET = '- This is a headless Linux compute node'      # kit/AGENTS.md: the sentences about the machine begin here
MEASURED = 'Measured on this kind of GPU, alone:'       # ... and this one says where the kit's costs were measured
WORDS = ('no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve')
# What else is on a card: how much of the last second it worked, the memory in use on it, by every program; and the
# compute programs that hold memory on it. BUSY: per cent of work from which a card that is measured was not free.
SMI_LOAD = ['nvidia-smi', '--query-gpu=uuid,utilization.gpu,memory.used', '--format=csv,noheader,nounits']
SMI_APPS = ['nvidia-smi', '--query-compute-apps=gpu_uuid,pid,used_memory', '--format=csv,noheader,nounits']
BUSY = 10
PAUSE = 2.0                       # seconds after the benchmark before the card is read again (`utilization.gpu` looks back a second)


class MachineError(SystemExit):
    """The machine cannot be used as the site file asks, or could not be measured. The message says why."""


def _stop(text):
    raise MachineError('c2v machine: ' + text)


def _out(argv, timeout=60, env=None):
    """(exit code, output) of a command; 127 and the reason when it could not be started or did not end."""
    try:
        p = subprocess.run([str(a) for a in argv], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True,
                           timeout=timeout, env=env)
        return p.returncode, p.stdout
    except (OSError, subprocess.SubprocessError) as exc:
        return 127, str(exc)


def driver_files():
    """Asks the machine where the files of its GPU driver are, and fills PROC, DEV and DEV_OWN with the answer. The
    kernel lists its drivers in DRIVERS. The GPU driver's folder is the one there that holds a folder `gpus`, and
    the name of that folder is the name of the driver's device files in DEVICES: the name and a number for each card,
    the name and each ending of OWN for the driver's own. Where more than one folder holds `gpus` (on a real node
    the part of the driver that manages memory has such a folder too), the driver's is the one among them whose
    `gpus` holds the file `information` of a card: the file that names the card's UUID and its device file
    (_minors). The machine is asked once a process (one listing of DRIVERS); what it said is kept in this process
    and in no file.
    Returns None when the three are known. Where no folder of DRIVERS holds `gpus` it returns the sentence that
    says so and the three stay None: such a machine has no driver's folder, and whoever asks does what it did
    without one. Several folders that hold `gpus` of which not exactly one holds a card's `information` (two do,
    or none does), and a folder whose name has a character that NAMED does not take, are refused (MachineError,
    with what was found): which device files are the cards' is then not known. It is never guessed, and never the
    first of two."""
    global PROC, DEV, DEV_OWN
    if not _ASKED:
        try:
            names, cannot = sorted(os.listdir(DRIVERS)), ''
        except OSError as exc:
            names, cannot = [], ' (it cannot be listed: %s)' % exc
        found = holders = [n for n in names if os.path.isdir(os.path.join(DRIVERS, n, 'gpus'))]
        if len(holders) > 1:
            found = [n for n in holders if _tells(os.path.join(DRIVERS, n, 'gpus'))]
        if len(holders) > 1 and len(found) != 1:
            _ASKED.append(('%d folders under %s hold `gpus` (%s), and the file `information` of a card is in %s of them%s: which of them is '
                           'the GPU driver\'s is not known, so the device files of the cards are not known. None of them is taken'
                           % (len(holders), DRIVERS, ', '.join(repr(n) for n in holders), len(found) or 'none',
                              ' (%s)' % ', '.join(repr(n) for n in found) if found else ''), True))
        elif found and not NAMED.match(found[0]):
            odd = ' '.join(repr(c) for c in sorted(set(re.sub(r'[A-Za-z0-9_-]', '', found[0]))))
            _ASKED.append(('the folder %r under %s holds `gpus`, and its name has a character that the name of a device file of a driver '
                           'does not have (%s; letters, digits, `_` and `-` are taken): the device files of the cards are not known. '
                           'The name is not used as it is' % (found[0], DRIVERS, odd), True))
        elif found:
            PROC = os.path.join(DRIVERS, found[0], 'gpus')
            DEV = os.path.join(DEVICES, found[0]) + '%d'
            DEV_OWN = tuple(os.path.join(DEVICES, found[0] + end) for end in OWN)
            _ASKED.append((None, False))
        else:
            _ASKED.append(('no folder under %s holds `gpus`%s: this machine shows no GPU driver\'s folder' % (DRIVERS, cannot), False))
    said, refused = _ASKED[0]
    if refused:
        _stop(said)
    return said


def _tells(folder):
    """Whether this folder `gpus` holds the file `information` of a card (driver_files)."""
    try:
        return any(os.path.isfile(os.path.join(folder, card, 'information')) for card in sorted(os.listdir(folder)))
    except OSError:
        return False


def _minors():
    """UUID -> N of /dev/nvidiaN for every card the driver knows ({} where the driver does not say)."""
    out = {}
    driver_files()
    if PROC is None:
        return out
    try:
        folders = sorted(os.listdir(PROC))
    except OSError:
        return out
    for f in folders:
        try:
            text = Path(PROC, f, 'information').read_text()
        except OSError:
            continue
        uuid = re.search(r'GPU UUID:\s*(\S+)', text)
        minor = re.search(r'Device Minor:\s*(\d+)', text)
        if uuid and minor:
            out[uuid.group(1)] = int(minor.group(1))
    return out


def cards(smi=None):
    """Every GPU the driver shows to this process, as `nvidia-smi` lists them:
    [dict(index, uuid, name, total_mb, used_mb, driver, minor)]. minor: the N of its device file /dev/nvidiaN, None
    when the driver does not say. smi: another command line than SMI (a test)."""
    rc, out = _out(smi or SMI)
    if rc != 0:
        _stop('`nvidia-smi` did not answer (%s): the backend `local` needs an NVIDIA GPU and its driver on this machine'
              % (out.strip().split('\n')[-1][:200] or 'exit code %d' % rc))
    minors, found = _minors(), []
    for line in out.splitlines():
        if not line.strip():
            continue
        f = [x.strip() for x in line.split(',')]
        try:
            used = int(float(f[4])) if re.match(r'[\d.]+$', f[4]) else 0       # some drivers do not say what is in use
            found.append(dict(index=int(f[0]), uuid=f[1], name=f[2], total_mb=int(float(f[3])), used_mb=used, driver=f[5], minor=minors.get(f[1])))
        except (IndexError, ValueError):
            _stop('`nvidia-smi` gave a line that is not index, uuid, name, memory.total, memory.used, driver_version: %r' % line[:200])
    return found


def wanted(flat):
    """The keys of the site's group `local` that are this module's, checked for their shape, from the flat keys of a
    site file (siteconf.site().flat): dict(gpus, sessions, seats_per_gpu, renders, frame_seconds). A limit the
    file leaves out is None."""
    gpus = flat.get('local.gpus')
    shape = '`local.gpus` must list 1, 2, 4 or 8 GPUs of this machine, each by its index in `nvidia-smi` (0) or by its UUID ("GPU-...")'
    if not isinstance(gpus, list) or len(gpus) not in COUNTS:
        _stop('%s (found %r)' % (shape, gpus))
    for g in gpus:
        if isinstance(g, bool) or not (isinstance(g, int) and g >= 0 or isinstance(g, str) and g.startswith('GPU-')):
            _stop('%s (found the entry %r)' % (shape, g))
    if len(set(map(str, gpus))) != len(gpus):
        _stop('`local.gpus` names a GPU twice: %r' % gpus)
    out = dict(gpus=list(gpus))
    for name in ('sessions', 'seats_per_gpu', 'renders'):
        v = flat.get('local.' + name)
        if v is not None and (isinstance(v, bool) or not isinstance(v, int) or v <= 0):
            _stop('`local.%s` must be a whole number above 0 (found %r)' % (name, v))
        out[name] = v
    if out['renders'] and out['renders'] > len(gpus):
        _stop('`local.renders` is %d and `local.gpus` names %d: a render worker has a GPU to itself, so there cannot be more of them than '
              'GPUs' % (out['renders'], len(gpus)))
    mode = flat.get('local.frame_seconds', FRAME_SECONDS[0])
    if mode not in FRAME_SECONDS:
        _stop('`local.frame_seconds` must be one of %s (found %r)' % (', '.join('"%s"' % m for m in FRAME_SECONDS), mode))
    out['frame_seconds'] = mode
    return out


def named(want, found=None):
    """The cards that `local.gpus` names, in the order written. want: the list of the site file; found: cards()."""
    found = cards() if found is None else found
    has = ', '.join('%d (%s, %s)' % (c['index'], c['name'], c['uuid']) for c in found) or 'none'
    out = []
    for w in want:
        hit = [c for c in found if (c['uuid'] == w if isinstance(w, str) else c['index'] == w)]
        if len(hit) != 1:
            _stop('`local.gpus` names the GPU %r and this machine shows no such GPU (it shows: %s)' % (w, has))
        if hit[0] in out:
            _stop('`local.gpus` names the GPU %d twice (%r)' % (hit[0]['index'], want))
        out.append(hit[0])
    return out


def _threads():
    try:
        return len(os.sched_getaffinity(0))
    except (AttributeError, OSError):
        return os.cpu_count() or 1


def _ram_mb():
    """The memory this process may use, in MiB: what the machine has, or the limit of its control group when that
    is less (a container, a job)."""
    most = None
    try:
        most = int(re.search(r'MemTotal:\s*(\d+)', Path('/proc/meminfo').read_text()).group(1)) // 1024
    except (OSError, AttributeError, ValueError):
        pass
    try:
        for line in Path('/proc/self/cgroup').read_text().splitlines():
            ids, ctl, path = line.split(':', 2)
            for f in ((Path('/sys/fs/cgroup') / path.lstrip('/') / 'memory.max',) if ctl == '' else
                      (Path('/sys/fs/cgroup/memory') / path.lstrip('/') / 'memory.limit_in_bytes',) if 'memory' in ctl.split(',') else ()):
                try:
                    v = f.read_text().strip()
                except OSError:
                    continue
                if v.isdigit() and int(v) // 2 ** 20 < (most or 2 ** 40):
                    most = int(v) // 2 ** 20
    except (OSError, ValueError):
        pass
    return most


def limits(want, gpus, cpu_threads, ram_mb):
    """The three limits in force: dict(sessions, seats_per_gpu, renders, source). A limit of the site file is
    taken as written; one it leaves out is derived, and `source` says which ("site" or "derived"):
      seats_per_gpu   as many Blender processes of PROCESS_MB as the smallest named card holds beside HEADROOM_MB,
                      SEATS_MOST at most and one at least
      sessions        what the CPU threads and the memory carry (SESSION_THREADS, SESSION_RAM_MB each), one at least
      renders         one per named GPU
    want: wanted(); gpus: named(); cpu_threads, ram_mb: of the machine (None: not known, not counted)."""
    small = min(g['total_mb'] for g in gpus)
    by_memory = max(1, min(SEATS_MOST, (small - HEADROOM_MB) // PROCESS_MB))
    by_machine = max(1, min((cpu_threads or 10 ** 6) // SESSION_THREADS, (ram_mb or 10 ** 9) // SESSION_RAM_MB))
    derived = dict(sessions=by_machine, seats_per_gpu=by_memory, renders=len(gpus))
    out = {k: want.get(k) or v for k, v in derived.items()}
    out['source'] = {k: 'site' if want.get(k) else 'derived' for k in derived}
    return out


# ---------------------------------------------------------------- the benchmark
def _scene(bpy):
    """The benchmark scene, made in the scene that is open; nothing is read from a file and the seed is fixed. A
    floor, 576 balls of five materials (metal, glass, coated paint, subsurface, chalk), one area lamp."""
    import random
    import bmesh
    from mathutils import Vector
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
        for x in list(coll):
            coll.remove(x)
    sc = bpy.context.scene
    rnd = random.Random(7)

    def mat(name, **kw):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        for k, v in kw.items():
            b.inputs[k].default_value = v
        return m
    mats = [mat('metal', **{'Base Color': (.8, .6, .3, 1), 'Metallic': 1.0, 'Roughness': .25}),
            mat('glass', **{'Transmission Weight': 1.0, 'Roughness': .05, 'IOR': 1.45}),
            mat('paint', **{'Base Color': (.7, .1, .1, 1), 'Roughness': .5, 'Coat Weight': 1.0}),
            mat('skin', **{'Base Color': (.8, .5, .4, 1), 'Subsurface Weight': 1.0, 'Subsurface Radius': (1.0, .4, .2)}),
            mat('chalk', **{'Base Color': (.8, .8, .8, 1), 'Roughness': .9})]
    balls = []
    for m in mats:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=4, radius=.5)
        for f in bm.faces:
            f.smooth = True
        me = bpy.data.meshes.new('ball_' + m.name)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(m)
        balls.append(me)
    for i in range(24):
        for j in range(24):
            o = bpy.data.objects.new('b%02d_%02d' % (i, j), balls[rnd.randrange(len(balls))])
            s = .6 + .8 * rnd.random()
            o.location, o.scale = (1.5 * (i - 11.5) + .4 * rnd.random(), 1.5 * (j - 11.5) + .4 * rnd.random(), .5 * s), (s, s, s)
            sc.collection.objects.link(o)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=40)
    floor = bpy.data.meshes.new('floor')
    bm.to_mesh(floor)
    bm.free()
    floor.materials.append(mats[4])
    sc.collection.objects.link(bpy.data.objects.new('floor', floor))
    lamp = bpy.data.lights.new('key', 'AREA')
    lamp.energy, lamp.size = 40000.0, 8.0
    lo = bpy.data.objects.new('key', lamp)
    lo.location = (6, -6, 14)
    lo.rotation_euler = (Vector((0, 0, 0)) - Vector(lo.location)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(lo)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    cam.location = (0, -26, 13)
    cam.rotation_euler = (Vector((0, 0, 0)) - Vector(cam.location)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 35
    sc.collection.objects.link(cam)
    sc.camera = cam
    world = sc.world or bpy.data.worlds.new('w')
    sc.world = world
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (.05, .06, .08, 1)
    r, c = sc.render, sc.cycles
    r.engine = 'CYCLES'
    r.resolution_x, r.resolution_y, r.resolution_percentage = BENCH['size'][0], BENCH['size'][1], 100
    # Every timed render is a render of its own. (With persistent data a second render of an unchanged scene ends at
    # once, whatever its samples: seen on an H100.)
    r.use_persistent_data, r.use_motion_blur = False, False
    c.seed, c.use_animated_seed = 0, False
    c.use_adaptive_sampling, c.use_denoising, c.time_limit = False, False, 0
    return sc


def _timed(bpy, sc, samples):
    """Seconds one render of the whole picture takes with this many samples."""
    sc.cycles.samples = samples
    t = time.time()
    if 'FINISHED' not in bpy.ops.render.render(write_still=False):
        raise RuntimeError('the benchmark picture was not rendered')
    return time.time() - t


def in_blender(out):
    """The benchmark itself, inside Blender, on the card(s) this process sees; the result goes to the file `out`.
    One render loads the kernels. Then, BENCH['rounds'] times, the picture with BENCH['low'] and with BENCH['high']
    samples: no time limit, no adaptive sampling, no denoiser. per_sample_s is (the quickest high - the quickest
    low) / (high - low): the seconds the card needs for one sample of the whole picture, without the time a render
    takes to begin (fixed_s). A slow card does fewer rounds."""
    import bpy
    import c2vtree
    sys.path.insert(0, str(c2vtree.ROOT / 'kit'))
    import cuda_setup                               # the kit's own choice of devices: what a session's render gets
    began = time.time()
    sc = _scene(bpy)
    names = cuda_setup.enable_cuda(sc)
    first = _timed(bpy, sc, BENCH['warm'])
    rounds = []
    for i in range(BENCH['rounds']):
        rounds.append([round(_timed(bpy, sc, BENCH['low']), 3), round(_timed(bpy, sc, BENCH['high']), 3)])
        if sum(rounds[-1]) > 90:
            break
    low, high = min(r[0] for r in rounds), min(r[1] for r in rounds)
    per = max((high - low) / (BENCH['high'] - BENCH['low']), 1e-6)
    rec = dict(per_sample_s=round(per, 6), fixed_s=round(max(low - BENCH['low'] * per, 0.0), 3), first_s=round(first, 2), rounds=rounds,
               devices=names, blender=bpy.app.version_string, took_s=round(time.time() - began, 1), at=round(time.time(), 1))
    Path(out).write_text(json.dumps(rec))


def load(smi=None, apps=None):
    """What is on each card this process sees, now, by every program: {uuid: dict(percent, used_mb, programs)}.
    percent: how much of the last second the card worked (`utilization.gpu`); used_mb: the memory in use on it;
    programs: how many compute programs hold memory on it. A number the driver does not give is None; {} when
    `nvidia-smi` does not answer. A reading: nothing is stopped by it. smi, apps: other command lines (a test).
    It is what the driver shows THIS process. Asked inside a container, the driver may list none of the programs
    that run outside it: `programs` is then 0 for a card that others hold, and only `percent` and `used_mb` tell."""
    def number(text):
        return int(float(text)) if re.match(r'[\d.]+$', text) else None
    rc, out = _out(smi or SMI_LOAD)
    if rc != 0:
        return {}
    got = {}
    for line in out.splitlines():
        f = [x.strip() for x in line.split(',')]
        if len(f) >= 3 and f[0]:
            got[f[0]] = dict(percent=number(f[1]), used_mb=number(f[2]), programs=None)
    rc, out = _out(apps or SMI_APPS)
    if rc == 0:
        for g in got.values():
            g['programs'] = 0
        for line in out.splitlines():
            f = [x.strip() for x in line.split(',')]
            if len(f) >= 2 and f[0] in got:
                got[f[0]]['programs'] += 1
    return got


def free(others):
    """Whether a card was free while it was measured, from its two readings of load(), dict(before, after): taken
    before the benchmark began and after it ended, so neither holds the benchmark itself. False when in one of
    them the card worked BUSY per cent or more or a compute program held memory on it; True when both readings say
    it did not; None when the driver gave no reading (not known is not "free")."""
    seen = [r for r in ((others or {}).get('before'), (others or {}).get('after')) if r]
    if any((r.get('percent') or 0) >= BUSY or (r.get('programs') or 0) > 0 for r in seen):
        return False
    return True if len(seen) == 2 and all(r.get('percent') is not None and r.get('programs') is not None for r in seen) else None


def _does(f):
    """What a function does, as text: the names, numbers, strings and signs of its code, statement after statement,
    and where a block begins and ends. Not in it, because none of them changes what runs: comments, blank lines,
    the spacing, and the docstring of a function or class (a string that is the first statement of its block). The
    kinds of Python's tokens are taken by their names; their numbers differ between versions of Python."""
    out, line, head, first = [], [], False, False
    for t in tokenize.generate_tokens(io.StringIO(inspect.getsource(f)).readline):
        kind = tokenize.tok_name[t.type]
        if kind == 'NEWLINE':
            if not (first and {k for k, s in line} == {'STRING'}):
                out.append(' '.join(s for k, s in line))
            head, first, line = bool(line) and line[0][1] in ('def', 'class', 'async'), False, []
        elif kind in ('INDENT', 'DEDENT'):
            out.append(kind)
            first = head and kind == 'INDENT'
        elif kind not in ('COMMENT', 'NL', 'ENDMARKER'):
            line.append((kind, t.string))
    return '\n'.join(out)


def bench_id():
    """The name of the benchmark as it stands: a digest of its settings and of what the three functions that are it
    do (_does()). A comment or a docstring that is worded anew leaves the name; a statement that changes gives a new
    one. Two results can be compared only when they carry the same name."""
    text = '\n'.join([json.dumps(BENCH, sort_keys=True)] + [_does(f) for f in (_scene, _timed, in_blender)])
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def benchmark(gpus, blender, cache=None, threads=None, timeout=3600):
    """Run the benchmark on each of these cards (dicts of cards()), all at once, as a farm uses them: one Blender
    per card that sees that card alone. Returns {uuid: result of in_blender()}. blender: the program; cache: the
    site's `blender.gpu_cache`. The renders of the harness share its folder ComputeCache: the farm writes it and
    every session starts with a copy of it. The benchmark writes it too (and makes the folder), so on a new
    machine, or after a new driver or Blender, the kernels are built here once, before any task has a clock: the
    first render of the benchmark is that build (`first_s`, minutes on a new machine) and is not timed.
    Each result also gets `others`, dict(before, after): what load() said of its card before the renders began
    and PAUSE seconds after the last of them ended, and `free`: free() of the two.
    The Blenders write into a folder of the benchmark's own under the folder for temporary files. It is taken away
    when the cards are measured, and also when the benchmark stops with what it found (Blender could not be
    started, a card did not render): a machine that cannot be measured is measured again later, and each time
    would leave one folder more."""
    import c2vtree
    before = load()
    tmp = Path(tempfile.mkdtemp(prefix='c2v-bench-'))
    threads = threads or max(2, min(8, _threads() // max(1, len(gpus))))
    code = 'import sys; sys.path.insert(0, %r); import c2vtree; import machine; machine.in_blender(%%r)' % str(c2vtree.ROOT)
    jobs = []
    for g in gpus:
        env = dict(os.environ, CUDA_VISIBLE_DEVICES=g['uuid'])
        if cache:
            env['CUDA_CACHE_PATH'] = os.path.join(cache, 'ComputeCache')
            os.makedirs(env['CUDA_CACHE_PATH'], exist_ok=True)
        out, log = tmp / ('%d.json' % g['index']), (tmp / ('%d.log' % g['index'])).open('w')
        try:
            p = subprocess.Popen([str(blender), '-b', '--factory-startup', '-t', str(threads), '--python-exit-code', '1',
                                  '--python-expr', code % str(out)], stdout=log, stderr=subprocess.STDOUT, env=env)
        except OSError as exc:
            shutil.rmtree(tmp, ignore_errors=True)  # the benchmark's folder goes at this end too
            _stop('the benchmark could not start Blender (%s): %s' % (blender, exc))
        jobs.append((g, out, log, p))
    got, end = {}, time.time() + timeout
    for g, out, log, p in jobs:
        try:
            rc = p.wait(timeout=max(1.0, end - time.time()))
        except subprocess.TimeoutExpired:
            p.kill()
            rc = 'none after %d s' % timeout
        log.close()
        said = Path(log.name).read_text(errors='replace')
        try:
            rec = json.loads(out.read_text()) if rc == 0 else None
        except (OSError, ValueError):
            rec = None
        if rec is None or len(rec.get('devices') or []) != 1:
            for _, _, _, q in jobs:
                if q.poll() is None:
                    q.kill()
            shutil.rmtree(tmp, ignore_errors=True)  # ... and at this one: what the Blender wrote is in `said`
            _stop('the benchmark did not render on GPU %d (%s): exit code %s%s; the end of its output: %s'
                  % (g['index'], g['name'], rc, ', and its output says the card ran out of memory' if memory_short(said) else '',
                     ' | '.join(said.strip().split('\n')[-4:])[-600:]))
        got[g['uuid']] = rec
    time.sleep(PAUSE)                               # (the benchmark's own work is out of the reading)
    after = load()
    for uuid, rec in got.items():
        rec['others'] = dict(before=before.get(uuid), after=after.get(uuid))
        rec['free'] = free(rec['others'])
    for f in tmp.iterdir():
        f.unlink()
    tmp.rmdir()
    return got


# ---------------------------------------------------------------- the facts
def _blender_version(blender):
    rc, out = _out([blender, '--version'], timeout=300) if os.path.isfile(str(blender)) else (127, '')
    m = re.match(r'Blender (\S.*)', out.strip().split('\n')[0]) if rc == 0 and out.strip() else None
    return m.group(1).strip() if m else None


def _kept(before, gpus, driver, blender, cache):
    """The benchmark of facts measured before, when it is this benchmark on these cards with this driver and
    this Blender, and the GPU cache it filled still holds something: {uuid: result}. Else None."""
    try:
        if (before['bench']['id'] == bench_id() and before['driver'] == driver and before['blender'] == blender
                and all(g.get('bench') for g in before['gpus']) and (not cache or os.listdir(os.path.join(cache, 'ComputeCache')))):
            old = {g['uuid']: g['bench'] for g in before['gpus']}
            if set(old) == {g['uuid'] for g in gpus}:
                return old
    except (KeyError, TypeError, OSError):
        pass
    return None


def measure(flat, before=None, bench='auto', found=None):
    """The facts of this machine for the site whose flat keys are `flat` (siteconf.site().flat): the dict that
    write() keeps as machine.json.
      before   the facts measured earlier (read(POOL)), or None
      bench    'auto': run the benchmark unless `before` has this benchmark for these cards, this driver and this
               Blender and the site's GPU cache is not empty (so a new driver, a new Blender or an emptied cache
               builds the kernels again, here), and also when `before` measured a card that was not free then
               (free() False: such a measure is not kept); True: run it; False: never run it (`factor` is then
               None unless `before` has it)
      found    cards() (a test gives its own)
    Fields: version, at, host, gpus [index, uuid, name, total_mb, used_mb, minor, bench], all_gpus (cards the
    machine shows), driver, cpu_threads, ram_mb, blender, gpu_cache (is the site's ComputeCache folder there),
    frame_seconds, limits {sessions, seats_per_gpu, renders, source}, memory {process_mb, headroom_mb},
    bench {id, low, high, size, per_sample_s: of the slowest card, first_s: the longest first render, at, free:
    False when a card was in use by another program while it was measured, True when none was, None when the
    driver did not say; the readings are in each card's own `bench` (`others`, `free`)} or None,
    factor (1.0 for a card that is as fast as the reference or faster, within SAME; else how many times longer
    one sample takes on the slowest named card; None: not measured against the reference),
    reference (REFERENCE)."""
    want = wanted(flat)
    found = cards() if found is None else found
    gpus = named(want['gpus'], found)
    driver = gpus[0]['driver']
    program = os.path.join(os.path.expanduser(flat.get('blender.dir') or ''), 'blender')
    cache = os.path.expanduser(flat.get('blender.gpu_cache') or '')
    version = _blender_version(program)
    threads, ram = _threads(), _ram_mb()
    results = _kept(before, gpus, driver, version, cache) if bench in ('auto', False) else None
    if results is not None and bench == 'auto' and any(r.get('free') is False for r in results.values()):
        results = None                              # measured on a card another program used: rendered again
    if results is None and bench:
        results = benchmark(gpus, program, cache)
    facts = dict(version=VERSION, at=round(time.time(), 1), host=socket.gethostname(),
                 gpus=[dict(index=g['index'], uuid=g['uuid'], name=g['name'], total_mb=g['total_mb'], used_mb=g['used_mb'], minor=g['minor'],
                            bench=(results or {}).get(g['uuid'])) for g in gpus],
                 all_gpus=len(found), driver=driver, cpu_threads=threads, ram_mb=ram, blender=version,
                 gpu_cache=bool(cache) and os.path.isdir(os.path.join(cache, 'ComputeCache')), frame_seconds=want['frame_seconds'],
                 limits=limits(want, gpus, threads, ram), memory=dict(process_mb=PROCESS_MB, headroom_mb=HEADROOM_MB),
                 bench=None, factor=None, reference=dict(REFERENCE))
    if results:
        slow = max(r['per_sample_s'] for r in results.values())
        facts['bench'] = dict(id=bench_id(), low=BENCH['low'], high=BENCH['high'], size=list(BENCH['size']), per_sample_s=slow,
                              first_s=max(r.get('first_s', 0) for r in results.values()),
                              at=max(r.get('at', 0) for r in results.values()))
        was = [r.get('free') for r in results.values()]
        facts['bench']['free'] = False if False in was else None if None in was else True
        if facts['bench']['id'] == REFERENCE['bench']:
            ratio = slow / REFERENCE['per_sample_s']
            facts['factor'] = 1.0 if ratio <= 1 + SAME else round(ratio, 3)
    return facts


def write(folder, facts):
    """Keep the facts as FOLDER/machine.json (a pool or a run), whole or not at all."""
    p = Path(folder) / FILE
    tmp = p.with_name('.%s.%d' % (FILE, os.getpid()))
    tmp.write_text(json.dumps(facts, indent=1, sort_keys=True) + '\n')
    os.replace(str(tmp), str(p))
    return p


def read(folder):
    """The facts kept in FOLDER/machine.json, None when the file is not there. A file that is there and is not
    the facts of this version is an error, never "no facts"."""
    p = Path(folder) / FILE
    if not p.exists():
        return None
    try:
        facts = json.loads(p.read_text())
    except ValueError as exc:
        _stop('%s is not JSON (%s)' % (p, exc))
    if not (isinstance(facts, dict) and facts.get('version') == VERSION and facts.get('gpus') and isinstance(facts.get('limits'), dict)):
        _stop('%s does not hold the facts of a machine in version %d: measure again (the check of the pool does)' % (p, VERSION))
    return facts


def refresh(pool, flat, bench='auto', found=None):
    """Measure this machine and keep the facts in POOL/machine.json: the check and every start of the worker.
    The benchmark of the file that is there is kept while it fits (measure())."""
    try:
        before = read(pool)
    except MachineError:
        before = None
    facts = measure(flat, before=before, bench=bench, found=found)
    write(pool, facts)
    return facts


def to_run(pool, run):
    """Copy the pool's facts into a run that is being made, once: the run keeps the machine it was made on."""
    facts = read(pool)
    if facts is None:
        _stop('%s has no %s: the machine was not measured yet (the check of the pool and the start of its worker do it)' % (pool, FILE))
    if not (Path(run) / FILE).exists():
        write(run, facts)
    return facts


def stretch(facts):
    """By how much the seconds of a frame are multiplied on this machine. 1.0 with `local.frame_seconds`
    "reference". With "stretched": the measured factor, or None when no benchmark was compared with the
    reference: the caller must not render then as if it were 1."""
    return 1.0 if facts.get('frame_seconds') == 'reference' else facts.get('factor')


def _up(v, f):
    return int(-(-v * f // 1)) if isinstance(v, int) else v * f


def stretched(cfg, facts):
    """The config of a run with its render times as this machine needs them: the values of the keys SECONDS
    multiplied by stretch() (whole numbers stay whole, rounded up). The same dict when nothing changes. A run of a
    machine whose speed was not measured cannot be given its seconds: that is an error, never a factor of 1.
    facts: read(RUN)."""
    if not facts:
        _stop('a run of the backend `local` takes the seconds of a frame from RUN/%s, and the run has none' % FILE)
    f = stretch(facts)
    if f is None:
        _stop('the speed of this machine was not measured against the reference card, so the seconds of a frame cannot be stretched: '
              'run the check of the pool again (it measures), or choose `local.frame_seconds` "reference" in the site file, which keeps '
              'the seconds and records that frames have fewer samples')
    if f == 1.0:
        return cfg
    out = dict(cfg)
    for k in SECONDS:
        v = out.get(k)
        if isinstance(v, dict):
            out[k] = {a: _up(b, f) for a, b in v.items()}
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            out[k] = _up(v, f)
    return out


# ---------------------------------------------------------------- what the worker and the supply are given
def kinds(flat):
    """S2, the one table: how many GPUs each of the 17 kinds of node stands for on this site's machine. One
    machine has one worker, and it plays every part (sessions, frames, the scheduler's host): whichever kind the
    supply orders is the whole machine, with every named GPU."""
    import siteconf
    n = len(wanted(flat)['gpus'])
    return {k: n for k in siteconf.KINDS}


def worker_env(flat, facts=None):
    """The limits of the one worker as the variables the node agent reads (PILOT_*). With `facts` (read(POOL)):
    all of them, derived ones too. Without: only what the site file says; the worker derives the rest when it
    measures the machine at its start.
      PILOT_MAXPG, PILOT_PACK   sessions that share one GPU (`local.seats_per_gpu`)
      PILOT_MAXSESS             model sessions at once on the machine (`local.sessions`)
      PILOT_RENDERS             render workers at once (`local.renders`)"""
    lim = facts['limits'] if facts else wanted(flat)
    out = {}
    if lim.get('seats_per_gpu'):
        out.update(PILOT_MAXPG=str(lim['seats_per_gpu']), PILOT_PACK=str(min(PACK_MOST, lim['seats_per_gpu'])))
    if lim.get('sessions'):
        out['PILOT_MAXSESS'] = str(lim['sessions'])
    if lim.get('renders'):
        out['PILOT_RENDERS'] = str(lim['renders'])
    return out


def card(facts, index):
    """The named card with this index."""
    for g in facts['gpus']:
        if g['index'] == index:
            return g
    _stop('GPU %r is not one of the GPUs of this machine that `local.gpus` names (%s)' % (index, [g['index'] for g in facts['gpus']]))


def visible(facts, indexes):
    """What CUDA_VISIBLE_DEVICES is for a task that was given these GPUs: their UUIDs. An index would count among
    whatever cards the process can see; a UUID names one card or none."""
    return ','.join(card(facts, i)['uuid'] for i in indexes)


def device_files(facts, indexes):
    """The device files of these GPUs, /dev/nvidiaN: what a sandbox shows of the cards when a task has these and
    no other. None when the driver did not say which file belongs to a card."""
    minors = [card(facts, i)['minor'] for i in indexes]
    driver_files()
    return None if DEV is None or any(m is None for m in minors) else [DEV % m for m in minors]


def fence(visible):
    """The arguments that give a bubblewrap sandbox a new /dev which holds, of the GPUs, only the device files of
    the cards that `visible` names by UUID (a value of CUDA_VISIBLE_DEVICES), beside the usual devices and the
    driver's own files. It is what keeps a task of the backend `local` to its cards: one machine has no job whose
    device list does it (node/box.sh for a task, node/agent.py for a farm worker). A value that is no UUID of a
    card here (-1, nothing, an index) names no card, and the task has none. [] on a machine without the driver's
    folder (a test without GPUs): the sandbox is left as it is. The driver's paths are asked of the machine
    (driver_files()): where it cannot tell them (two driver's folders, a name that is none) the fence is not made, and
    the caller starts nothing behind it (MachineError)."""
    driver_files()
    if PROC is None or not os.path.isdir(PROC):
        return []
    minors, files = _minors(), [d for d in DEV_OWN if os.path.exists(d)]
    for u in str(visible or '').split(','):
        d = DEV % minors[u] if u.startswith('GPU-') and u in minors else None
        if d and d not in files and os.path.exists(d):
            files.append(d)
    return ['--dev', '/dev'] + [x for d in files for x in ('--dev-bind', d, d)]


# ---------------------------------------------------------------- memory
def memory_short(text):
    """Whether the output of a render says that the card ran out of memory. Only the render's own words count:
    `nvidia-smi` reports the size of a card, not what is free for this render."""
    return bool(SHORT.search(text or ''))


def reached(text):
    """The samples a frame reached, from what Blender wrote while it rendered: the largest count of its status
    lines (`Sample 193/2048`; the last line of a frame says 0 again). None when the text has no such line."""
    got = [int(a) for a, b in SAMPLE.findall(text or '')]
    return max(got) if got else None


class Said:
    """What a process writes to its standard output between start() and stop(), kept as `text` and passed on to
    where it was going, so a log is as it was. Blender writes its status lines from its own code, not through
    Python: a render inside these two calls leaves in `text` how many samples it reached (reached()) and what it
    said of its end (memory_short())."""
    text = ''

    def start(self):
        sys.stdout.flush()
        self.keep, self.tmp = os.dup(1), tempfile.TemporaryFile()
        os.dup2(self.tmp.fileno(), 1)
        return self

    def stop(self):
        if getattr(self, 'tmp', None) is None:
            return self.text
        sys.stdout.flush()
        os.dup2(self.keep, 1)
        os.close(self.keep)
        self.tmp.seek(0)
        data = self.tmp.read()
        self.tmp.close()
        self.tmp = None
        if data:
            os.write(1, data)
        self.text = data.decode('utf-8', 'replace')
        return self.text


def gpu_mem(total_mb, peak_mb, free_mb=None, scene_mb=None):
    """The field `gpu_mem` of the record of a render: the size of its card and the most that was seen in use on
    it while the render ran, by every process. When they are known also `free_mb`, what was free on the card when
    the render began, and `scene_mb`, what Cycles said it held on the card (the `Mem:` of its last status line).
    A render that did not fit needed more than `free_mb`; how much more is known only once it has fitted."""
    out = dict(total_mb=int(total_mb), peak_mb=int(peak_mb))
    if free_mb is not None:
        out['free_mb'] = int(free_mb)
    if scene_mb is not None:
        out['scene_mb'] = int(scene_mb)
    return out


# ---------------------------------------------------------------- what people and sessions are told
def _mb(n):
    return '{:,} MiB'.format(int(n))


def verdicts(facts):
    """[(level, sentence)] about the measured machine, for the check: 'ok' facts and 'warn' for what may bite.
    Nothing here stops a start; a missing GPU or a bad key has stopped measure() before."""
    lim, ref, out = facts['limits'], facts['reference'], []
    out.append(('ok', '%d of the %d GPUs of this machine are named in `local.gpus`; driver %s; %s CPU threads; %s of memory; Blender %s'
                % (len(facts['gpus']), facts['all_gpus'], facts['driver'], facts['cpu_threads'],
                   _mb(facts['ram_mb']) if facts['ram_mb'] else 'an unknown amount', facts['blender'] or 'not found')))
    for g in facts['gpus']:
        b = g.get('bench')
        out.append(('ok', 'GPU %d: %s, %s, %s%s' % (g['index'], g['name'], _mb(g['total_mb']), g['uuid'],
                                                 ', one sample of the benchmark picture in %.4f s (its first render took %.0f s)'
                                                 % (b['per_sample_s'], b.get('first_s', 0)) if b else '')))
        if b and b.get('free') is False:
            out.append(('warn', _busy(g)))
        if b and 'free' in b and b['free'] is None:                 # (facts of before this field have no such key: nothing is said)
            out.append(('warn', 'GPU %d: whether it was free while it was measured is NOT KNOWN: the driver did not give both readings '
                        'whole (`nvidia-smi`, before the benchmark and after it: how much the card worked, and the compute programs '
                        'that held memory on it). Its %.4f s for one sample is kept as it was measured: nothing is corrected, and it '
                        'is not measured again by itself. If another program used the card then, the card alone is faster than that'
                        % (g['index'], b['per_sample_s'])))
        if g['used_mb'] > HEADROOM_MB:
            out.append(('warn', 'GPU %d: %s were in use by other programs when it was measured; the harness counts on all of the card but %s'
                        % (g['index'], _mb(g['used_mb']), _mb(HEADROOM_MB))))
        if g['total_mb'] - HEADROOM_MB < PROCESS_MB:
            out.append(('warn', 'GPU %d has %s; one Blender process of a session held up to %s on the reference card: a render may not fit. '
                        'A render that does not fit ends with `%s` and the numbers; it is never made smaller'
                        % (g['index'], _mb(g['total_mb']), _mb(PROCESS_MB), WORD)))
        if g['minor'] is None:
            said = driver_files()                   # asked first: where the folder is there the question fills PROC and answers None
            # What the line says a task gets is what fence() gives it: no new /dev on a machine without the driver's folder;
            # where the folder is there, the device files of the cards it names when the task starts, and no other.
            out.append(('warn', 'GPU %d: the driver does not say which device file is its own (%s), so %s' % (g['index'], said or PROC, (
                'a task is kept to its GPU by CUDA_VISIBLE_DEVICES alone' if not fence(g['uuid']) else
                'a task that is given this GPU gets its device file only if the driver names it when the task starts; otherwise the '
                'task has no GPU and fails. It is never given every GPU'))))
    small = min(g['total_mb'] for g in facts['gpus'])
    fit = max(1, (small - HEADROOM_MB) // PROCESS_MB)
    out.append(('ok', 'limits: %d model sessions at once (%s), %d sessions share one GPU (%s), %d render workers at once (%s)'
                % (lim['sessions'], lim['source']['sessions'], lim['seats_per_gpu'], lim['source']['seats_per_gpu'], lim['renders'],
                   lim['source']['renders'])))
    if lim['seats_per_gpu'] > fit:
        out.append(('warn', '`local.seats_per_gpu` is %d; by the measured %s per Blender process a card of %s holds %d'
                    % (lim['seats_per_gpu'], _mb(PROCESS_MB), _mb(small), fit)))
    if not facts['gpu_cache']:
        out.append(('warn', 'the GPU cache of the site (`blender.gpu_cache`/ComputeCache) is not there: the benchmark fills it, and it '
                    'did not run. Until it has, every session builds the GPU kernels for itself, which takes minutes each time'))
    f = facts.get('factor')
    if f is None:
        out.append(('warn', 'speed: not measured against the reference card (%s): %s' % (ref['card'], 'the benchmark did not run'
                    if not facts.get('bench') else 'the benchmark is not the one the reference was measured with')))
    elif facts['frame_seconds'] == 'stretched':
        out.append(('ok', 'speed: one sample takes %.2f times as long as on the reference card (%s, %.4f s). `local.frame_seconds` is '
                    '"stretched": a frame gets %.2f times its seconds and so reaches the samples the reference card reaches; the '
                    'renders of a scene take about %.2f times as long' % (f, ref['card'], ref['per_sample_s'], f, f)))
    else:
        out.append(('warn' if f > 1 else 'ok', 'speed: one sample takes %.2f times as long as on the reference card (%s, %.4f s). '
                    '`local.frame_seconds` is "reference": a frame keeps its seconds%s' % (
                        f, ref['card'], ref['per_sample_s'], ' and reaches about 1/%.2f of the samples; every record of a frame says '
                        'how many' % f if f > 1 else '')))
    return out


def _busy(g):
    def one(r, when):
        if not r:
            return '%s the benchmark the driver gave no reading' % when
        work = 'the card worked %d %% of the time' % r['percent'] if r.get('percent') is not None else 'how much the card worked is not known'
        n = r.get('programs')
        held = ('%d compute program%s held memory on it' % (n, '' if n == 1 else 's')) if n is not None else 'its compute programs are not known'
        return '%s the benchmark %s, %s%s' % (when, work, held, ' (%s in use)' % _mb(r['used_mb']) if r.get('used_mb') is not None else '')
    o, f = g['bench'].get('others') or {}, g['bench']['per_sample_s']
    return ('GPU %d was NOT FREE while it was measured: %s; %s. Its %.4f s for one sample, and the factor that follows from it, are '
            'what the card gave then, not what it gives alone: nothing is corrected. Measure again when the card is free (the next '
            'start of the pool\'s job or its check does: a measure of a card that was not free is not kept)'
            % (g['index'], one(o.get('before'), 'before'), one(o.get('after'), 'after'), f))


def busy(facts):
    """The sentences about the cards that were not free while they were measured, one per card ([]: none is
    known to have been in use). For whoever shows the state of a pool or of a run (verdicts() has them too)."""
    return [_busy(g) for g in (facts or {}).get('gpus') or [] if (g.get('bench') or {}).get('free') is False]


def lines(facts):
    """The verdicts as lines for people."""
    return ['machine: %s%s' % ('WARNING: ' if level == 'warn' else '', text) for level, text in verdicts(facts)]


def _count(n):
    return WORDS[n] if 0 <= n < len(WORDS) else str(n)


def told(text, facts):
    """S12: the text of kit/AGENTS.md with the sentences that state the machine as fact made true of this one.
    Two places: the first point (the card, the driver, the CPU threads, who shares the GPU) and the point that
    says on which card the kit's costs were measured. A text that no longer has them is an error, so that a
    changed kit cannot leave a false sentence in a session's text without a word. facts: read(RUN)."""
    if not facts:
        _stop('a session of the backend `local` is told about its machine from RUN/%s, and the run has none' % FILE)
    start = text.find(BULLET)
    end = text.find('\n- ', start + 1)
    if start < 0 or end < 0 or MEASURED not in text[end:]:
        _stop('kit/AGENTS.md no longer has the sentences about the machine that machine.told() makes true of a local machine '
              '(`%s ...` and `%s`)' % (BULLET, MEASURED))
    models = sorted({(g['name'], g['total_mb']) for g in facts['gpus']})
    lim, f, ref = facts['limits'], facts.get('factor'), facts['reference']
    if len(models) == 1:
        gpu = 'one %s GPU with %s of memory' % (models[0][0], _mb(models[0][1]))
    else:
        gpu = 'one GPU, which is one of these: %s' % '; '.join('%s with %s of memory' % (n, _mb(m)) for n, m in models)
    others = lim['seats_per_gpu'] - 1
    if others:
        share = ('**You share the GPU with up to %s other session%s of the team**, each running its own check renders. A render that '
                 'takes 10 seconds alone takes longer when the others render too' % (_count(others), 's' if others > 1 else ''))
    else:
        share = '**No other session of the team uses the GPU while you have it**, and the others wait for it in turn'
    bullet = ('- This is a headless Linux machine: no display and no window system. You have %s (driver %s), and the machine has %s CPU '
              'threads for all sessions together. %s, and every Blender process holds about 4 GB of GPU memory while it runs. Keep '
              'check renders small and short, never leave a Blender process running in the background, and do not read anything into '
              'a single slow render: time it twice. `nvidia-smi` shows only your GPU. When a render stops because the GPU is out of '
              'memory, say so with the numbers; do not make the picture smaller, lower its samples or leave frames out to get past it.'
              % (gpu, facts['driver'], facts['cpu_threads'], share))
    speed = ('one sample takes about %.1f times as long on your GPU' % f if f and f >= 1.05 else 'your GPU is about as fast' if f
             else 'how fast your GPU is beside it was not measured')
    measured = ('Measured on one %s, alone (%s; the seconds and the GPU memory in the cards and READMEs of the kit were measured on '
                'that card too):' % (ref['card'], speed))
    rest = text[end:].replace(MEASURED, measured, 1)
    a = rest.rfind('\n- ', 0, rest.find(measured)) + 1          # the point that holds the sentence, set again
    b = rest.find('\n- ', a)
    b = len(rest) if b < 0 else b
    return text[:start] + _wrap(bullet) + rest[:a] + _wrap(rest[a:b]) + rest[b:]


def _wrap(point):
    """One point of the kit's text, set as the kit sets its points."""
    return textwrap.fill(' '.join(point.split()), width=112, subsequent_indent='  ', break_long_words=False, break_on_hyphens=False)
