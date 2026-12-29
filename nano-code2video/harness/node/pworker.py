# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Farm worker of the pilot: one Blender process on one GPU that pulls chunks of frames from the queue.

  blender -b --factory-startup -t 12 -P node/pworker.py -- --farm DIR --wid ID --deadline EPOCH

FARM/plan.json lists the shots: {"groups": [{"sid": "S1", "blend": PATH, "expect_s": seconds per frame}, ...]}.
A chunk is a list of frame ids; id = (group index + 1) * 1000 + frame number of the shot. The worker opens the
shot's saved file (Python in the file is not run), renders each frame with the file's own settings, checks the
picture and publishes it to FARM/out/ID.png; ID.json is written last and means "done".

A group with "handle": H also has extra frames before frame 1 and after the last (frame numbers 1-H .. 0 and
N+1 .. N+H, same id rule). They are for the cut of a film, wait in FARM/late/ and are rendered only when no frame of
a shot waits in this farm or in another farm of the pool. An extra frame is published only if the picture goes on
there as it does at that end of the shot (fq.handle_verdict); the first one that does not ends the shot's extra
frames, and that is written to FARM/handles/. Nothing about extra frames is a failure of this GPU or of the run.

Exit codes: 0 nothing left to do or time is up, 3 this GPU produced a rejected frame, 4 unexpected error."""
import argparse
import fcntl
import hashlib
import json
import os
import shutil
import socket
import sys

# Only source is release-pinned. Do not read or write adjacent timestamp caches.
sys.pycache_prefix = '/dev/null'
sys.dont_write_bytecode = True
import time
import traceback
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # the install root: c2vtree.py and the folders it answers for
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'kit'))
import c2vtree  # noqa: E402,F401  (the modules in the group folders of the install are found from here on)
import release
from fq import Queue, handle_verdict, MIN_MEAN, MIN_STD  # noqa: E402
import farmfit  # noqa: E402
import farmprice  # noqa: E402
import cuda_setup  # noqa: E402
import lookfarm  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument('--farm', type=Path, required=True)
p.add_argument('--wid', required=True)
p.add_argument('--deadline', type=float, required=True)
p.add_argument('--idle', type=float, default=25, help='seconds without work before the process ends')
p.add_argument('--local', action='store_true', help='the worker of one local machine started this process: it renders only for a run whose '
                                                    'stamp says `local` (node/agent.py gives the word; a cluster never does)')
A = p.parse_args(sys.argv[sys.argv.index('--') + 1:])

NODE, GPU, JOB = socket.gethostname(), os.environ.get('CUDA_VISIBLE_DEVICES', '?'), os.environ.get('SLURM_JOB_ID', '0')
# Verify exactly the configuration used for this worker. The scheduler's
# handoff cache belongs to lib.start_mode().
try:
    run_cfg = json.loads((A.farm.parent / 'config.json').read_text())
except (OSError, ValueError) as exc:
    raise release.Mismatch('release mismatch for %s: %s' % (A.farm.parent, exc)) from exc
release.verify(A.farm.parent, run_cfg)
PERSIST = run_cfg.get('farm_persistent', True) is not False
Q = Queue(A.farm, A.wid)
Q.lease = A.deadline                               # it claims only a chunk that fits the time this node has left (farmfit.py)
PLAN = json.loads((A.farm / 'plan.json').read_text())
if PLAN.get('kind') == 'proof':
    import lockqueue
    lockqueue.worker(A, PLAN)
    os._exit(0)
EARLY = PLAN.get('kind') == 'ahead'
if EARLY:
    import ahead
OWN = farmprice.own_handles(PLAN['groups'])       # per group: the pictures that are its extra frames and nobody else's
LOCAL = Path('/tmp/pworker')
LOCAL.mkdir(parents=True, exist_ok=True)
REC = open(A.farm / 'records' / f'{A.wid}.jsonl', 'a')
STATE = dict(group=None, frames=0)
LOOK = PLAN.get('look_after', False) if EARLY else lookfarm.worker_on(A.farm)


def log(*a):
    print(time.strftime('%H:%M:%S'), 'FARM', A.wid, *a, flush=True)


# ---------------------------------------------------------------- one local machine (the backend `local`)
# Nothing of this block runs on a cluster. On one machine the record of a frame also says what the frame reached of
# the samples it asked for, the seconds it was allowed, the card, and how many other compute programs were on the
# card; and a card that ran out of memory is the reason the worker ends with, in words and numbers, never a black
# picture or an error without a word. The frame is never rendered smaller, with fewer samples or on another
# device to get past it. A frame is rendered a second time in one case only (again()).
# ONE: the run of this farm was made on one local machine. Its stamp says so (RUN/stamp.json, siteconf.made); no
# site file and no variable of the environment is asked, and a run without a stamp is a run of a cluster. A
# stamp.json that is no stamp ends the worker before it takes a frame: one line ("stamp mismatch for RUN: ...") and
# the exit code 78, as the scheduler of such a run ends.
import siteconf  # noqa: E402
ONE = False                                         # until main() has asked (local_start): nothing asks for the stamp while this file is loaded


def local_start():
    """The first thing main() does: is this the farm of a run of one local machine (ONE)? None, or the one line that
    ends the worker when RUN/stamp.json is no stamp. For a local run the names of this block are made here, as
    names of the module: the card's memory before this worker put anything on it, the facts of the machine, and
    hear, heard, others, again, short. For every other run nothing of the block is made."""
    global ONE, MEM, AGAIN, FACTS, SECONDS, BUSY_THEN, ctypes, subprocess, machine, card_memory, hear, heard, others, again, short
    try:
        ONE = siteconf.made(A.farm.parent).get('backend') == 'local'
    except ValueError as exc:
        return 'stamp mismatch for %s: %s' % (A.farm.parent, exc)
    if A.local and not ONE:                         # (the binding) started on one local machine, and the stamp of the run does not say `local` now
        got, there = siteconf.made(A.farm.parent), siteconf.there(A.farm.parent)        # ({} is "no file" or "slurm and both": siteconf.there says which)
        return ('stamp mismatch for %s: %s %s, and the worker of one local machine started this farm worker: no frame is rendered. To go on: put '
                'the file back as the run was made (backend "local") and start the worker of this machine again'
                % (A.farm.parent, A.farm.parent / siteconf.MADE,
                   'says the backend "%s"' % got.get('backend', siteconf.BACKENDS[0]) if got or there else 'is not there'))
    if not ONE:
        return None
    import ctypes
    import subprocess
    import machine  # noqa: E402

    def card_memory():
        """(MiB of the card, MiB in use on it now, by every program), or None when `nvidia-smi` does not say."""
        try:
            rows = subprocess.run(['nvidia-smi', '--query-gpu=uuid,memory.total,memory.used', '--format=csv,noheader,nounits'],
                                  capture_output=True, text=True, timeout=30).stdout.splitlines()
            for row in rows:
                u, total, used = [x.strip() for x in row.split(',')]
                if u == GPU or len(rows) == 1:
                    return int(total), int(used)
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
        return None

    MEM = card_memory()                             # before this worker has put anything on the card
    AGAIN = 4.0                                     # the most the time limit of a second render is of the first's
    try:
        FACTS = machine.read(A.farm.parent) or {}   # the machine as the run was made on it (RUN/machine.json)
    except SystemExit:
        FACTS = {}
    SECONDS = FACTS.get('frame_seconds')            # `local.frame_seconds`
    # Was this worker's card in use by another program while the machine was measured (machine.free() said False)?
    BUSY_THEN = any((g.get('bench') or {}).get('free') is False for g in FACTS.get('gpus') or []
                    if g.get('uuid') == GPU or not GPU.startswith('GPU-'))

    def hear():
        """The beginning of a frame's render: what Blender writes from here on is kept (heard())."""
        STATE['began'] = time.time()
        return machine.Said().start()

    def heard(said):
        """The end of a frame's render: what Blender wrote meanwhile is kept for the record of the frame."""
        try:
            ctypes.CDLL(None).fflush(None)          # Blender writes its status lines from its own code
        except Exception:
            pass
        STATE['said'] = said.stop()
        STATE['try_s'] = time.time() - STATE.get('began', time.time())

    def others(kept=True):
        """How many compute programs beside this one hold memory on the card of this worker. Asked right after a
        render of this process: its own program is then one of those `nvidia-smi` lists, so the others are the
        count less one. (A sandbox with its own process numbers sees every compute program of its card, each by a
        number that is not the sandbox's own for it, so it cannot pick out its own: measured.) None when
        `nvidia-smi` does not say, or lists nothing where this process must be.
        Read only after the first render. With farm_persistent false that render releases its session,
        like a retry, so the worker itself is no longer counted."""
        try:
            got = subprocess.run(machine.SMI_APPS, capture_output=True, text=True, timeout=30)
        except (OSError, subprocess.SubprocessError):
            return None
        rows = [x.split(',')[0].strip() for x in got.stdout.splitlines() if x.strip()] if got.returncode == 0 else []
        mine = [u for u in rows if u == GPU] if GPU.startswith('GPU-') else rows
        if not kept:
            return len(mine) if got.returncode == 0 else None
        return len(mine) - 1 if mine else None

    def again(sc, f, keys):
        """After the first render of a frame: the one case in which a frame is rendered a second time.

        The seconds of a frame are what a frame is given; the samples it asks for are the most it may take. The
        reference card ends frames by their time limit too (kit/shotcheck.py), so a frame its limit ended is as
        the film is on a cluster, as long as this card is as it was measured: such a frame is never rendered twice.
        With `local.frame_seconds` "stretched" the card is known NOT to be as it was measured when it was in use by
        another program while it was measured (BUSY_THEN), or when another compute program is on it now (others()).
        A frame that its limit ended below its samples on such a card is rendered ONCE more, its limit multiplied
        by what the frame itself showed: samples asked / samples reached and a tenth more, AGAIN times at most.
        The second picture is the frame's, whatever it reached; the scheduler says a second end by the limit as a
        loss of the film (sched.farm_samples). Returns what the first render was, for the record of the frame
        (`first_try`), or None: no second render. STATE['others'] is what others() said after the FIRST render of
        the frame, also when it was rendered twice: who else was on the card during a second render is not read
        (see others()), and the record of such a frame says which reading it holds (`others_at`)."""
        STATE['others'] = n = others(sc.render.use_persistent_data)
        limit, asked, got = float(sc.cycles.time_limit), int(sc.cycles.samples), machine.reached(STATE.get('said'))
        ground = (['measure'] if BUSY_THEN else []) + (['program'] if n else [])
        if SECONDS != 'stretched' or not ground or not got or got >= asked or limit <= 0 or STATE['try_s'] < limit:
            return None
        by = min(AGAIN, 1.1 * asked / got)
        first = dict(samples_reached=got, time_limit_s=limit, try_s=STATE['try_s'], others=n, ground=ground, by=by, most=AGAIN)
        log('frame', f, 'was ended by its limit of %.1f s with %d of %d samples, and the card is not as it was measured (%s): '
            'rendered once more with a limit of %.1f s' % (limit, got, asked, ' and '.join(
                dict(measure='it was in use by another program while it was measured',
                     program='%s other compute program%s on it now' % (n, ' is' if n == 1 else 's are'))[x] for x in ground), limit * by))
        if keys:
            frames, stops = zip(*keys)
            exposure = sc.view_settings.exposure
            sc.view_settings.exposure = exposure + float(np.interp(f, frames, stops))
        kept = sc.render.use_persistent_data
        sc.cycles.time_limit = limit * by
        sc.render.use_persistent_data = False       # a render session of its own: a kept session does not take a
        sc.update_tag()                             # changed limit, and renders an unchanged scene in no time
        said = hear()
        try:
            if 'FINISHED' not in bpy.ops.render.render(write_still=True):
                raise RuntimeError('frame not rendered')
        finally:
            sc.cycles.time_limit = limit
            sc.render.use_persistent_data = kept
            sc.update_tag()
            if keys:
                sc.view_settings.exposure = exposure
            heard(said)
        return first

    def short(text, fid=None):
        """True when what the render said means that the card ran out of memory. Then that is written as the
        reason this card ends its work on the farm with (FARM/bad, as a rejected frame is), with the size of the
        card and what was free on it when this worker began: the scheduler stops and says so (sched.farm_refused)."""
        text = '%s\n%s' % (text or '', STATE.get('said') or '')
        if not machine.memory_short(text):
            return False
        mem = dict(machine.gpu_mem(MEM[0], (card_memory() or MEM)[1], free_mb=MEM[0] - MEM[1]), card=STATE.get('card')) if MEM else {}
        line = [x.strip() for x in text.split('\n') if machine.memory_short(x)][-1][:300]
        (A.farm / 'bad' / f'{NODE}-gpu{GPU}-{JOB}.json').write_text(json.dumps(dict(frame=fid, reason=machine.WORD, wid=A.wid, gpu_mem=mem, said=line)))
        log('the GPU ran out of memory:', line, json.dumps(mem))
        return True
    return None


def record(**kw):
    kw.update(wid=A.wid, node=NODE, gpu=GPU, job=JOB)
    REC.write(json.dumps(kw) + '\n')
    REC.flush()


def stats(path):
    im = bpy.data.images.load(str(path), check_existing=False)
    try:
        w, h = im.size
        buf = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(buf)
    finally:
        bpy.data.images.remove(im)
    a = buf.reshape(h, w, 4)[::-1, :, :3]
    y = a @ np.array([.2126, .7152, .0722], np.float32)
    th, tw = 18, 32
    t = y[:h // th * th, :w // tw * tw].reshape(th, h // th, tw, w // tw).mean(axis=(1, 3))
    return dict(mean=float(y.mean()), std=float(y.std()), black=float((y < .01).mean()), white=float((y > .99).mean()),
                finite=bool(np.isfinite(y).all()), size=[w, h], thumb=[round(float(v), 4) for v in t.ravel()])


def open_group(gi):
    g = PLAN['groups'][gi]
    t = time.time()
    if 'sha256' in g:
        with open(g['blend'], 'rb') as source:
            if hashlib.file_digest(source, 'sha256').hexdigest() != g['sha256']:
                raise RuntimeError('farm file changed: ' + g['sid'])
    bpy.ops.wm.open_mainfile(filepath=g['blend'], use_scripts=False)
    sc = bpy.context.scene
    STATE.pop('medium', None)
    if sc.get('c2v_medium'):
        from medium import play
        STATE['medium'] = play.farm(sc, play.worker_store(A.farm.parent))
    dev = cuda_setup.enable_cuda(sc)
    if ONE:
        STATE['card'] = ', '.join(dev)
    r = sc.render
    r.compositor_device = 'CPU'
    r.use_persistent_data = True
    r.use_border = False
    r.resolution_percentage = 100
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.color_depth = '8'
    r.image_settings.compression = 15
    r.use_file_extension = True
    if LOOK:                               # the scene's lens layer stays out of the render; farm/exr/SID.json says how the shot is shown
        # Preserve the saved exposure for the worker PNG only. The pass meters the linear EXR.
        STATE['preview'] = []
        if sc.get('c2v_camlike'):
            import camlike
            STATE['preview'] = camlike.keyed(sc)
        view = lookfarm.open_shot(sc, A.farm, g['sid'])
        if EARLY:
            data = (A.farm / 'exr' / (g['sid'] + '.json')).read_bytes()
            if json.loads(data) != view:
                raise RuntimeError('changed view for ' + g['sid'])
            STATE['view_sha256'] = hashlib.sha256(data).hexdigest()
        if not view['lens_nodes_removed']:
            STATE['preview'] = []
    STATE.update(camera=sc.camera, size=[r.resolution_x, r.resolution_y])
    STATE['group'] = gi
    if not PERSIST:
        r.use_persistent_data = False
    log('opened', g['sid'], 'in %.1fs' % (time.time() - t), 'devices', dev, 'samples', sc.cycles.samples,
        'res', r.resolution_x, r.resolution_y)
    return time.time() - t


def fault(s, size, group, f):
    """Why a rendered picture is not accepted, or None. A frame the plan made black (`dark` of the shot's contract,
    which the farm's plan carries: qcsort.dark_plan; an extra frame beside the shot belongs to the passage that
    touches that end) is not taken for a failed render: it may be as dark and as flat as it is."""
    if s['size'] != size:
        return 'wrong size'
    if not s['finite']:
        return 'not finite'
    if any(a <= min(max(f, 1), group['length']) <= b for a, b in group.get('dark') or ()):
        return None
    if s['mean'] < MIN_MEAN:
        return 'black (mean %.5f)' % s['mean']
    if s['std'] < MIN_STD:
        return 'flat (std %.5f)' % s['std']
    return None


PUBLISHING = object()                  # a live publisher owns this frame. Give the chunk back, without rejecting the picture


def render_frame(fid, load_s, gi=None, extra=None):
    """Render, check and publish one picture. Returns None, PUBLISHING, or why the picture was rejected. gi: the group of the
    chunk (an extra frame before frame 1 has an id below its group's thousand). extra: for an extra frame, a dict with
    `edge` (the step between the two frames at that end of the shot), `inner` (thumbnail of the frame next to this
    one, towards the shot) and `thumbs` (where this frame's thumbnail goes)."""
    if gi is None:
        gi = fid // 1000 - 1
    f = fid - (gi + 1) * 1000
    sc = bpy.context.scene
    t0 = time.time()
    sc.frame_set(f)
    if STATE.get('medium'):
        from medium import play
        play.frame(STATE['medium'], f)
    if not sc.camera or sc.camera != STATE['camera']:
        raise RuntimeError('camera changed after frame_set')
    tmp = LOCAL / f'{fid:04d}.{A.wid}.png'
    tmp.unlink(missing_ok=True)
    sc.render.filepath = str(tmp)
    keys = STATE.get('preview')
    if keys:
        frames, stops = zip(*keys)
        exposure = sc.view_settings.exposure
        sc.view_settings.exposure = exposure + float(np.interp(f, frames, stops))
    said = hear() if ONE else None
    try:
        if 'FINISHED' not in bpy.ops.render.render(write_still=True):
            raise RuntimeError('frame not rendered')
    finally:
        if keys:
            sc.view_settings.exposure = exposure
        if said:
            heard(said)
    first = again(sc, f, keys) if ONE else None     # (one machine: a second render, in the one case again() says)
    t1 = time.time()
    s = stats(tmp)
    bad = fault(s, STATE['size'], PLAN['groups'][gi], f)
    rec = dict(kind='frame', frame=fid, shot=PLAN['groups'][gi]['sid'], f=f, begin=t0, render_s=t1 - t0, load_s=load_s,
               samples=sc.cycles.samples, **s)
    if ONE:                                         # what it reached of them, the seconds it was allowed, the card
        rec.update(samples_reached=machine.reached(STATE.get('said')), time_limit_s=float(sc.cycles.time_limit), card=STATE.get('card'))
        rec.update(try_s=STATE.get('try_s'), others=STATE.get('others'))       # the seconds of the render alone; who else was on the card
        if first:                                   # rendered twice: these are the second render's, and the first is kept
            rec.update(first_try=first, time_limit_s=first['time_limit_s'] * first['by'])
            rec['others_at'] = 'first render'       # ... but `others` was read after the first render, and says so
    if extra is not None:
        rec['handle'] = True
        if not bad:
            step = float(np.abs(np.array(s['thumb'], np.float32) - extra['inner']).mean())
            rec.update(step=step, edge=extra['edge'])
            bad = handle_verdict(extra['edge'], step)
            extra['thumbs'][f] = np.array(s['thumb'], np.float32)
        if bad:                                    # not shown, and nobody is blamed for it
            record(refused=bad, **rec)
            tmp.unlink(missing_ok=True)
            return bad
    if bad:
        record(rejected=bad, **rec)
        tmp.unlink(missing_ok=True)
        return bad
    # A slow chunk can have two workers. Lock one byte per frame, across the check and all
    # replacements. Process exit releases the lock. A missing receipt lets the next worker retry.
    with (A.farm / '.publish.lock').open('a') as lock:
        try:
            fcntl.lockf(lock, fcntl.LOCK_EX | fcntl.LOCK_NB, 1, fid)
        except BlockingIOError:
            # The owner might be suspended. Never hold another GPU waiting for it,
            # or write past it. A duplicate leaves the original claim alone.
            tmp.unlink(missing_ok=True)
            record(published=False, **rec)
            log('another worker is publishing', fid)
            return PUBLISHING
        return publish_frame(sc, fid, gi, tmp, rec)


def publish_frame(sc, fid, gi, tmp, rec):
    if Q.published(fid):
        record(published=False, **rec)
        tmp.unlink(missing_ok=True)
        return None
    release.verify(A.farm.parent)
    if LOOK:                               # the same render, scene-linear, published before the picture and its receipt
        if EARLY:
            rec['exr_bytes'], rec['exr_sha256'] = lookfarm.save_exr(sc, A.farm, fid, A.wid, LOCAL, digest=True)
            rec['view_sha256'] = STATE['view_sha256']
        else:
            rec['exr_bytes'] = lookfarm.save_exr(sc, A.farm, fid, A.wid, LOCAL)
    with tmp.open('rb') as fp:
        rec['sha256'] = hashlib.file_digest(fp, 'sha256').hexdigest()
    rec['blend_sha256'] = PLAN['groups'][gi].get('sha256')
    out = A.farm / 'out'
    shutil.copyfile(tmp, out / f'.{fid:04d}.{A.wid}.png')
    os.replace(out / f'.{fid:04d}.{A.wid}.png', out / f'{fid:04d}.png')
    tmp.unlink(missing_ok=True)
    rec.update(published=True, publish_at=time.time(), total_s=time.time() - rec['begin'] + rec['load_s'])
    # `begin` lets the scheduler tell which frames were begun together (the quick ones come back first: farmprice.cohort)
    keys = ('frame', 'shot', 'f', 'render_s', 'mean', 'std', 'size', 'sha256', 'blend_sha256', 'begin') + (('handle',) if rec.get('handle') else ())
    if PLAN.get('time') and not LOOK:
        import camlike
        rec['camera_ev'] = camlike.camera_ev(sc)
        keys += ('camera_ev',)
    (out / f'.{fid:04d}.{A.wid}.json').write_text(json.dumps({k: rec[k] for k in keys}))
    os.replace(out / f'.{fid:04d}.{A.wid}.json', out / f'{fid:04d}.json')
    record(**rec)
    STATE['frames'] += 1
    return None


def ends_there(gi):
    """The shot's own two frames at each end are published: its extra frames can be judged against them."""
    g = PLAN['groups'][gi]
    n, base = int(g['frames']), (gi + 1) * 1000
    return bool(OWN[gi]) and n >= 2 and all(Q.published(base + f) for f in (1, 2, n - 1, n))


def pose(f):
    """Where everything stands at frame f: the place of every object and the lens of the camera."""
    sc = bpy.context.scene
    sc.frame_set(f)
    cam = sc.camera
    return (np.array([[v for row in o.matrix_world for v in row] for o in sc.objects], np.float64).reshape(-1, 16),
            float(cam.data.lens) if cam is not None and cam.type == 'CAMERA' else 0.0)


def moved(a, b):
    """How many objects stand elsewhere in pose b than in pose a (the lens counts as one)."""
    if a[0].shape != b[0].shape:
        return 1
    return (int((np.abs(a[0] - b[0]).max(axis=1) > 1e-6).sum()) if len(a[0]) else 0) + int(abs(a[1] - b[1]) > 1e-6)


def extra_frames(chunk, load_s):
    """The extra frames of one shot, from the shot outwards and the two ends in turn. Stops at the first frame
    that does not go on as the shot does (only as many extra frames count as are there on both sides), and gives
    the chunk back when frames of a shot wait again, here ('body') or in another farm ('elsewhere'), or when time
    runs short ('time'). Returns one of those words, or 'done'.

    A frame is first asked where things stand, which costs no render: when objects or the camera move at that end of
    the shot and nothing at all moves into the extra frame, the animation ends with the shot (its keys hold their
    last value) and the frame is not rendered ('held'). What moves in other ways (a material, a shape) is judged on
    the rendered picture (fq.handle_verdict)."""
    gi = chunk.group
    g = PLAN['groups'][gi]
    n, base, out = int(g['frames']), (gi + 1) * 1000, A.farm / 'out'
    thumbs, poses = {}, {}

    def at(f):
        if f not in poses:
            poses[f] = pose(f)
        return poses[f]
    moves = {-1: moved(at(2), at(1)), 1: moved(at(n - 1), at(n))}

    def thumb(f):
        if f not in thumbs:
            name = f'{base + f:04d}.png'                # with config `film_look`: the farm's own picture, not the finished one
            thumbs[f] = np.array(stats(lookfarm.farm_picture(A.farm, name) if LOOK else out / name)['thumb'], np.float32)
        return thumbs[f]
    edge = {-1: float(np.abs(thumb(1) - thumb(2)).mean()), 1: float(np.abs(thumb(n - 1) - thumb(n)).mean())}
    per_frame = chunk.expect_s / max(1, len(chunk.frames))
    why = None
    for fid in chunk.frames:
        f = fid - base
        side = -1 if f < 1 else 1
        if fid not in OWN[gi]:                     # not an extra frame of this shot (a chunk or a plan written by hand):
            log('picture', fid, 'is not an extra frame of', g['sid'], ': left out')    # it could be another shot's picture
            continue
        if Q.published(fid):
            continue
        back = ('time' if not farmfit.fits(per_frame, A.deadline, time.time()) else 'body' if Q.body_waiting()
                else 'elsewhere' if Q.waiting_elsewhere() else None)
        if back:
            Q.release(chunk)
            log('extra frames of', g['sid'], 'given back at frame', f, ':', back)
            return back
        if moves[side] and not moved(at(f - side), at(f)):
            bad = 'held'
            record(kind='handle', frame=fid, shot=g['sid'], f=f, handle=True, refused=bad, moves_at_end=moves[side])
        else:
            bad = render_frame(fid, load_s, gi, extra=dict(edge=edge[side], inner=thumb(f - side), thumbs=thumbs))
            load_s = 0.0
            if bad is PUBLISHING:
                Q.release(chunk)
                return 'publishing'
        if bad:
            why = '%s at frame %d' % (bad, f)
            break
    Q.finish(chunk)
    Q.handle_note(gi, sid=g['sid'], asked=int(g.get('handle') or 0), why=why, edge=edge, moves=moves)
    log('extra frames of', g['sid'], 'ended:', why or 'all there')
    return 'done'


def main():
    said = local_start()                           # the backend `local`: is this a farm of one local machine (None on every other run)
    if said:                                       # RUN/stamp.json is no stamp: the worker does not start, in one line
        print(said, file=sys.stderr, flush=True)
        return 78
    if not PERSIST:
        log('farm_persistent is false: a fresh render session for each frame')
    Q.requeue_own()
    idle_since = None
    while True:
        if time.time() > A.deadline:
            log('time is up'); return 0
        if EARLY and ahead.pause(Q, A.deadline):
            return 0
        release.verify(A.farm.parent)
        chunk = Q.claim(prefer_group=STATE['group'])
        if chunk is None:                          # no frame of a shot to take: the extra frames, if this is their turn
            chunk = Q.claim_late(prefer_group=STATE['group'], ready=ends_there)
        if chunk is None:
            if (A.farm / 'closed').exists():
                log('queue closed'); return 0
            if Q.nofit:                            # frames wait and no chunk fits the time this node has left (the queue
                log('not enough time left for any chunk that waits'); return 0     # asked farmfit.py); the node starts no worker for them
            idle_since = idle_since or time.time()
            if time.time() - idle_since > A.idle:
                log('nothing to do'); return 0
            time.sleep(3)
            continue
        idle_since = None
        load_s = 0.0
        if STATE['group'] != chunk.group:
            load_s = open_group(chunk.group)
        log('chunk', chunk.base, 'frames', chunk.frames[0], '-', chunk.frames[-1], 'copy' if chunk.dup else '')
        if chunk.late:
            try:
                how = extra_frames(chunk, load_s)
            except Exception as e:                 # extra frames cost no GPU its place and no run a frame
                traceback.print_exc()
                Q.finish(chunk)
                Q.handle_note(chunk.group, sid=PLAN['groups'][chunk.group]['sid'], asked=int(PLAN['groups'][chunk.group].get('handle') or 0),
                              why='error: ' + repr(e)[:200])
                how = 'done'
            if how in ('elsewhere', 'time', 'publishing'):       # another farm's frames wait, or this node ends: leave
                return 0
            continue
        per_frame = chunk.expect_s / max(1, len(chunk.frames))
        for fid in chunk.frames:
            if Q.published(fid):
                continue
            if EARLY and ahead.pause(Q, A.deadline):
                Q.release(chunk)
                return 0
            if not farmfit.fits(per_frame, A.deadline, time.time()):      # this node ends before the frame would: the frames
                Q.release(chunk)                                          # that are done stay, the rest goes back to the queue
                log('not enough time left for frame', fid, ':', chunk.base, 'given back'); return 0
            bad = render_frame(fid, load_s, chunk.group)
            load_s = 0.0
            if bad is PUBLISHING:
                Q.release(chunk)
                return 0
            if bad and ONE and short('', fid):      # the card ran out of memory: that is the reason, not the picture
                Q.release(chunk)
                return 3
            if bad:
                Q.release(chunk)
                (A.farm / 'bad' / f'{NODE}-gpu{GPU}-{JOB}.json').write_text(json.dumps(dict(frame=fid, reason=bad, wid=A.wid)))
                log('frame', fid, 'rejected:', bad)
                return 3
        Q.finish(chunk)


try:
    rc = main()
except Exception:
    traceback.print_exc()
    rc = 4
    if ONE and short(traceback.format_exc()):       # the card ran out of memory: said as that, and this card ends its work here
        rc = 3
log('exit', rc, 'frames', STATE['frames'])
REC.close()
sys.stdout.flush()
os._exit(rc)
