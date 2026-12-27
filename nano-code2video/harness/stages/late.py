# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""late.py: a fixing round after the farm (config `late_rounds`; absent or 0: off: no stage, no folder, no record
and no line; the scheduler's start only looks whether the run holds rounds of an earlier start, see recover).

Why. A finding that is raised on the farm's frames comes after the last station that can change anything: the
quality check of stage 6b-qc lists it and the scene ends with it. The one more render that stage has refuses every
farm whose pictures carry a film look, exchanges a frame before anybody has looked at the new one, and keeps the
exchange whatever the second look says.

What a late round does. It takes findings of the quality check that no planned moment explains, renders the frames
they name again WITH THE FARM ITSELF (the same queue, the same workers, the same checks of a picture, the same EXR
and look path), makes the finding's own test again on the new frames, and then keeps the new frames or puts the
earlier ones back:

    plan        which findings, which frames, what it may cost; refused when it does not fit the budget that is left
    manifest    name, size and sha256 of every file the farm holds of those frames (the picture and its receipt in
                farm/out, the farm's own picture in farm/plain, the EXR), and of farm/closed and farm/look.json;
                written and synced BEFORE the first rename
    set aside   those files leave the farm for RUN/late/r<k>/before/ by rename, one by one, each written into the
                round's journal of moves first. Nothing is deleted, nothing is rewritten
    render      chunks for exactly those frames go into farm/todo and farm/closed is taken away: the farm is open
                again and its workers take the chunks as they take any other
    finish      with a film look applied, the look's own pass for frames that come after it (lookfarm.more)
    same?       every new picture is compared with the earlier one by the tree's measure (qcact.same_picture). When
                every frame came back the same picture, the render is not the cause: the earlier frames go back
    verify      the same quality check on the frames as they now stand (task qc_late<k>): the finding is cured when
                no finding of its kind is left on its frames, and nothing is worse when the check finds nothing that
                it did not find before and that no planned moment explains, on ANY frame of the farm (the frames made
                again, the ones the film shows beside them, any other) or on none. No seat is asked to excuse one
    keep        only when cured and nothing worse. The earlier frames stay in RUN/late/r<k>/before/ for good. What
                the round's evidence does not hold is said with the keep: the tasks that read the earlier frames and
                are not made again (the measure of motion) are named in the stage record, the ledger and the delivery
    put back    in every other case (still there, worse, the same picture, a check that did not come, the round's
                time ended, a frame that failed): the new files go to RUN/late/r<k>/trial/, the earlier ones come
                back by rename and are checked against the manifest, byte for byte. A difference stops the scene

The fixed rules. A round is kept only when the finding's own test was made again on the new frames and says cured,
and nothing came out worse. Everything else is put back. The earlier version is never deleted. The budget
(`late_rounds`, `late_min`, `late_gpu_h`) bounds it; a finding that got no round, or whose round was put back,
stays left with its reason. No threshold is changed and no check is skipped; nothing names a scene or a thing.

Two kinds. Kind (a): the frames are made again from the same locked file. A finding whose frames come back as the
same picture needs the scene changed (the shot's author, or what the shot stands on). Kind (b) (config `late_fix`,
off when absent): the shot's author is asked by the fix stage's own round, the version the vote takes is locked,
the WHOLE shot is rendered again and the same rules decide (kept only on a clean check, else every earlier file
back, the farm's plan too). Without `late_fix` no station changes the scene after the farm, and the finding is left
with that reason. No round is made where a frame of the film is not
the farm's own picture: frames of a delivered scene, and a scene with graphics lanes (the film shows a frame with a
graphic printed on the EARLIER picture; the stage record names the lanes that are on, `lanes`, and every finding's
row says so in words).

A keep and the seats of stage 6b-qc. That stage asks one judge seat for each shot and kind of finding, and hands it
COPIES of three frames; a finding it reads as planned is `explained` in the ledger and is no finding of a round.
After a KEEP such an explanation may rest on a picture the film no longer shows: the seat was shown a frame that
was made again, or the finding's frames hold one. It does not stay `explained` in silence. The stage record and
the delivery name each such seat (`read_earlier.seats`: the three frames it was shown, by the rule qcact.seat()
itself uses, those of them that were made again, the findings it explained that rest on such a frame), and each
such finding is read on the frames as they now stand:
    the check after the round no longer finds it    `repair` by `late`, only when that check ran with the command
                (and so the limits) of stage 6b-qc's check; the reason says that it was no target of the round and
                which seat had explained it on the earlier picture. With another command it is left
    it finds it again    the stage's own question is asked AGAIN by qcact.seat() itself, of a new seat
                (qcj_l<k>_<shot>_<kind>) with copies of the frames as they stand, in the stage's own words and
                with no word that it was explained before, within the stage's own bounds (`qc_judge` seats in the
                run, `judge_min` minutes). planned: `explained` by the new seat. fault: left, by the new seat. No
                answer, cannot tell, or nobody asked (the bound of seats reached, no home, no picture): left,
                "explained on the earlier picture", with which of these it was
The round's verdict does not wait for a seat and is never changed by one: kept stays kept, and the finding that is
left is counted once like every other. After a put back the frames are the earlier ones again and nothing is asked.

A finding and its round are two things. The round's row says what ended it (`class`: cured, same picture, still,
worse, unverified, bounds). A finding that is not cured is `left`, and its own row says apart from that cause
whether its check was made again at all (`judged`, `finding`): a frame that never came back is a round ended by its
bound and a finding that is left and NOT VERIFIED, never one that was judged.

Records. RUN/late/r<k>/round.json is the round's journal (state: planned, set aside, rendering, verifying,
decided, closed), manifest.json what was set aside, moves.jsonl every rename, before/ the earlier files, trial/
the new files of a round that was put back, state/ copies of farm/closed and farm/look.json. stage/6c-late.json
says what each round did, which findings are left, and which rows of work stage 6b-qc left undone a kept round did
since (`answered`); film/delivery.json gets the same under `late`. A finding that is left is counted ONCE in the
scene's last line: by the closure's line when the scene has a ledger that closes, else by a line of its own
(`late:<id>`). The ledger item carries this stage's reason either way: as what became of it (`why`, by `late`) when
the finding had a round or was refused one by the budget; in a field of its own (`late`: state, reason) when it
got none, beside what the ledger says became of it, which this stage does not settle (remark). A stop at any
point is finished at the next start: a
round goes on from its state, and the film stage is not entered while a round is open (guard). A run that holds
rounds is not continued without the key: the start refuses and names the round (recover)."""
import hashlib
import json
import math
import os
import shutil
import subprocess
import time
from pathlib import Path

import numpy as np

import fq
import lib
import lookfarm
import qcact
import qcsort

PARTS = (('out', '.png'), ('out', '.json'), ('plain', '.png'), ('plain', '.json'), ('exr', '.exr'))
STATE_FILES = ('closed', 'look.json')
STATE_B = STATE_FILES + ('plan.json',)      # a round of kind (b) exchanges the shot's group in the farm's plan too
KEPT, BACK, NONE = 'kept', 'put back', 'not made'      # NONE: the author's change was not taken, no frame was touched
FIXABLE = ('same picture', 'still', 'length')          # why a round of kind (a) did not cure it or was not made: the shot's author can be asked
# What the review of a round of kind (b) says of the cause. A render that gave the same picture, a fault a render did not cure, a fault longer
# than single frames: the cause is in the scene's own files. One frame of which no render has come back (not_tried): nothing has shown where it is.
CAUSE_SHOWN = 'The cause is in the shot\'s own files.'
CAUSE_NOT_SHOWN = 'No frame was rendered again before this round (late_frames 0), so nothing has shown where the cause is.'
CAUSE_SOME = ('For %s no frame was rendered again before this round (late_frames 0), so nothing has shown where the cause is; '
              'for the other findings the cause is in the shot\'s own files.')
# ... and a conclusion names what it rests on (review_words). Of that one frame the review also says what stage 6b-qc's own render of it gave
# (TRIED6 beside the stage's reason; render6). Where that render gave no picture the check could read, a render WAS made: the review says so.
TRIED6 = '%s; stage 6b-qc rendered frame %d again: %s'
CAUSE_LOST = ('For %s the render made before this round gave no picture the check could read, and no late round may render a frame again '
              '(late_frames 0), so nothing has shown where the cause is')
CAUSE_NONE = 'for %s no frame was rendered again before this round (late_frames 0), so nothing has shown where the cause is'
CAUSE_REST = 'for the other findings the cause is in the shot\'s own files'
CLAIM_WAIT = 600        # seconds a round waits for a worker that still holds one of its chunks before it puts back
# What this file reads of stage 6b-qc's record (stage/6b-qc.json, written by qcact.py). The outcome of its one more
# render is read from the record's fields: again.frames[].state and again.exchanged. The frames of a row of work it
# left undone have no field: the row's sentence is read (AGAIN_LEFT), and tests/more/late_files.py holds both to
# the text of qcact.py.
LANE_NAMES = ('design', 'archive', 'people')    # the graphics lanes a scene may have on (lanerun.Lanes.on)
SAME_STATE = 'the same picture came back'       # again.frames[].state of a frame that was rendered again and is the same picture
AGAIN_LEFT = 'rendering again frames '          # left[].what of frames it wanted to render again and did not, followed by the list
# The finding's own state, apart from what ended its round: was its check made again?
NOT_JUDGED = 'left, not verified: its check was not made again on other frames than those stage 6b-qc read'
FINDING = {'still': 'left: the same check found it again on the frames the round made, and the earlier frames are back',
           'worse': 'left: the same check no longer found it on the frames the round made, but they were put back for what else it found; '
                    'the film shows the frames stage 6b-qc found it on',
           'fault': 'left: the check finds it on the frames as they stand after the round, and the seat that was asked again on them reads it as a fault'}
# `late_fix` in a run that has the closing standard on: refused at the start (validate). After a kept round of kind (b)
# the film is cut from the author's new version while the record of stage 5-fix still names the earlier one, and the
# standard reads that record: it would count closings that were asked of the earlier version for the one the film shows.
PAIR = ('late_fix cannot be on in a run with closure_standard %r: after a late round keeps a new version of a shot, the record '
        'of stage 5-fix still names the earlier one, and the closing standard would count what was asked of that version for the '
        'one the film shows')
# The same across starts (Late.validate): the folder is the fact, whatever `late_fix` says now. A run that HOLDS a round of kind (b)
# that was kept, or one that is not closed yet (a start finishes it, and it can end kept), is not started with the closing standard on.
HELD = ('closure_standard %r cannot be on in a run that holds late round %d of kind (b) (shot %s, %s): the record of stage 5-fix still '
        'names the earlier version, and the closing standard would count what was asked of that version for the one the film shows')
# `late_fix` in a run whose sound is made after the picture (`sound` "follow"): refused at the start (validate). That sound is made from
# inputs that are frozen once, when the farm opens (the sound lane: each shot's version, its events, its stills), and nothing makes it
# again after a round of kind (b) keeps another version of a shot: the film would show one version and sound as the other.
FOLLOW = ('late_fix cannot be on in a run with sound "follow": the sound is made from each shot\'s version as it stands when the farm '
          'opens, and after a late round keeps a new version of a shot nothing makes the sound again for the one the film shows')
# A finding a judge seat of stage 6b-qc explained, after a kept round made again a frame that explanation rests on
SEAT, SEAT_AGAIN = 'qcj_f_', 'qcj_l'            # the names of that stage's seats start so (qcact.Scene._farm: tag f); those of the seats asked again here (tag l<k>)
# A finding that got no round, in a film where a kept round made again a frame of its span: what the check after that round read
READ = {True: 'left: the same check, made again after late round %d, read its span with frames %s made again, and finds it again',
        False: 'left, not verified: the same check, made again after late round %d, read its span with frames %s made again, and no longer lists it as a finding that no '
               'planned moment explains; it was not a finding the round was made for, and this stage closes nothing but the findings a round was made for'}
CHANGED = 'left: the same check, made again on the frames as they stand after a kept late round, finds it and does not record it as it did before'
EARLIER_RECORD = 'explained before a kept late round changed it'     # the same, where the seat's pictures are still the film's and the check's record of the finding is not
EARLIER = 'explained on the earlier picture'    # how such a finding is left when nobody explains it on the frames as they now stand
NOT_READ = dict.fromkeys(('earlier picture', 'earlier record'), 'left, not verified: the check finds it on the frames as they stand after the round, and no seat has read it on them')


def on(cfg):
    try:
        return int((cfg or {}).get('late_rounds', 0) or 0) > 0
    except (TypeError, ValueError):
        return False


def validate(cfg):
    """What the scheduler's start refuses (ValueError) in the keys of the late round: a value that is no finite
    number of 0 or more, a count that is no whole number. A key that is absent keeps its default. `late_fix` beside
    the closing standard (`closure_standard` "report" or "act") is refused as a pair: see PAIR. `late_fix` beside the
    sound that is made after the picture (`sound` "follow") is refused as a pair: see FOLLOW."""
    cfg = cfg or {}
    for key in ('late_rounds', 'late_min', 'late_gpu_h', 'late_frames', 'late_wait_min', 'late_render_min'):
        v = cfg.get(key)
        if v is None:
            continue
        fine = not isinstance(v, bool) and isinstance(v, (int, float)) and math.isfinite(v) and v >= 0
        if fine and key in ('late_rounds', 'late_frames'):
            fine = v == int(v)
        if not fine:
            raise ValueError('%s must be a finite %snumber of 0 or more, not %r' % (key, 'whole ' if key in ('late_rounds', 'late_frames') else '', v))
    if cfg.get('late_fix') is not None and not isinstance(cfg['late_fix'], bool):
        raise ValueError('late_fix must be true or false, not %r' % (cfg['late_fix'],))
    if cfg.get('late_fix') is True and cfg.get('closure_standard', 'off') != 'off':
        raise ValueError(PAIR % (cfg['closure_standard'],))
    if cfg.get('late_fix') is True and cfg.get('sound', 'ambience') == 'follow':
        raise ValueError(FOLLOW)


def settings(cfg):
    cfg = cfg or {}
    gpu = cfg.get('late_gpu_h')
    return dict(rounds=int(cfg.get('late_rounds', 0) or 0), minutes=float(cfg.get('late_min', 30)), gpu_h=None if gpu is None else float(gpu),
                frames=int(cfg.get('late_frames', 8)), wait=60 * float(cfg.get('late_wait_min', 20)), fix=cfg.get('late_fix') is True,
                render=60 * float(cfg.get('late_render_min', 10)))


# ---------------------------------------------------------------- files: the manifest, the renames, the comparison
def _read(path, default=None):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return default


def _sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def _sync(path):
    """The file and the folder that names it are on the disk."""
    for p in (Path(path), Path(path).parent):
        fd = os.open(p, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def _publish(path, obj):
    """A JSON file that is whole or not there, and on the disk when this returns."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name('.%s.%d.tmp' % (path.name, os.getpid()))
    with open(tmp, 'w') as f:
        f.write(json.dumps(obj, indent=1, sort_keys=True))
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
    _sync(path)


def step(folder, what, **row):
    """One line of the round's journal of moves (RUN/late/r<k>/moves.jsonl), on the disk before the move is made."""
    with open(Path(folder) / 'moves.jsonl', 'a') as f:
        f.write(json.dumps(dict(what=what, at=round(time.time(), 3), **row), sort_keys=True) + '\n')
        f.flush()
        os.fsync(f.fileno())


def _fid(name):
    """The frame a file of the farm belongs to (2006.png, 2006.json, 2006.exr)."""
    return int(str(name).split('.')[0])


def files_of(farm, fids):
    """Every file the farm holds of these frames: [(part, name, frame)]."""
    farm, out = Path(farm), []
    for fid in sorted(fids):
        for part, ext in PARTS:
            p = farm / part / ('%04d%s' % (fid, ext))
            if p.is_file() and not p.is_symlink():
                out.append((part, p.name, fid))
    return out


def manifest(farm, fids, state=STATE_FILES):
    """What a round is about to set aside, with the size and sha256 of every file, and the farm's state files
    (closed, look.json; for a round that changes the shot's version also plan.json)."""
    farm = Path(farm)
    rows = [dict(part=part, name=name, frame=fid, size=(farm / part / name).stat().st_size, sha256=_sha(farm / part / name)) for part, name, fid in files_of(farm, fids)]
    state = {n: dict(size=(farm / n).stat().st_size, sha256=_sha(farm / n)) for n in state if (farm / n).is_file()}
    return dict(frames=sorted(fids), files=rows, state=state, bytes=sum(r['size'] for r in rows), made=time.time())


def write_manifest(farm, folder, man):
    """The manifest and the copies of the state files are on the disk before anything is renamed."""
    farm, folder = Path(farm), Path(folder)
    (folder / 'state').mkdir(parents=True, exist_ok=True)
    for n in man['state']:
        if not (folder / 'state' / n).is_file():
            tmp = folder / 'state' / ('.%s.tmp' % n)
            shutil.copyfile(farm / n, tmp)
            os.replace(tmp, folder / 'state' / n)
        _sync(folder / 'state' / n)
    _publish(folder / 'manifest.json', man)


def set_aside(farm, folder, man):
    """The files of the manifest leave the farm for folder/before, by rename, each journaled first. Done again after
    a stop it moves what is still in the farm. Only called while the round's state is `planned`."""
    farm, folder = Path(farm), Path(folder)
    for row in man['files']:
        src, dst = farm / row['part'] / row['name'], folder / 'before' / row['part'] / row['name']
        if dst.exists():
            if src.exists():
                raise RuntimeError('late round: %s is in the farm and set aside at once' % src)
            continue
        if not src.exists():
            raise RuntimeError('late round: %s is gone, neither in the farm nor set aside' % src)
        dst.parent.mkdir(parents=True, exist_ok=True)
        step(folder, 'aside', part=row['part'], name=row['name'])
        os.rename(src, dst)


def put_back(farm, folder, man):
    """The new files of the round's frames go to folder/trial, the earlier ones come back from folder/before, by
    rename, each journaled first; then the two state files are as they were. Done again after a stop it goes on:
    a file that is still set aside has not come back yet, so what the farm holds under its name is the round's."""
    farm, folder = Path(farm), Path(folder)
    listed = {(r['part'], r['name']) for r in man['files']}
    for fid in man['frames']:
        for part, ext in PARTS:
            name = '%04d%s' % (fid, ext)
            cur, was = farm / part / name, folder / 'before' / part / name
            if cur.exists() and (was.exists() or (part, name) not in listed):
                dst, n = folder / 'trial' / part / name, 1
                while dst.exists():                 # a second file under one name (a worker that published late): kept beside the first
                    n += 1
                    dst = folder / 'trial' / part / ('%s.%d' % (name, n))
                dst.parent.mkdir(parents=True, exist_ok=True)
                step(folder, 'trial', part=part, name=name, to=dst.name)
                os.rename(cur, dst)
            if was.exists():
                step(folder, 'back', part=part, name=name)
                os.rename(was, cur)
    restore_state(farm, folder, man)


def restore_state(farm, folder, man, names=None):
    """The farm's state files as they were before the round, from the copies the round kept (all the manifest
    names, or `names`)."""
    farm, folder = Path(farm), Path(folder)
    for n in sorted(man['state']) if names is None else names:
        if n not in man['state']:
            continue
        cur = farm / n
        if cur.is_file() and _sha(cur) == man['state'][n]['sha256']:
            continue
        tmp = farm / ('.%s.late.tmp' % n)
        shutil.copyfile(folder / 'state' / n, tmp)
        os.replace(tmp, cur)
        _sync(cur)


def differences(farm, man, state=None, skip=()):
    """What the farm holds of the manifest's frames against the manifest: [] when it is the same byte for byte.
    state: the state files that are compared too (all the manifest names when not given). skip: frames that a
    later round took, which are that round's to answer for."""
    farm, bad = Path(farm), []
    state = sorted(man['state']) if state is None else state
    listed = {(r['part'], r['name']) for r in man['files']}
    for r in man['files']:
        p = farm / r['part'] / r['name']
        if _fid(r['name']) in skip:
            continue
        if not p.is_file():
            bad.append('%s/%s is missing' % (r['part'], r['name']))
        elif p.stat().st_size != r['size'] or _sha(p) != r['sha256']:
            bad.append('%s/%s is another file' % (r['part'], r['name']))
    for part, name, fid in files_of(farm, man['frames']):
        if (part, name) not in listed and fid not in skip:
            bad.append('%s/%s was not there before the round' % (part, name))
    for n in state:
        if n in man['state'] and (not (farm / n).is_file() or _sha(farm / n) != man['state'][n]['sha256']):
            bad.append('%s is not as it was' % n)
    return bad


def pixels(path, size, ff):
    """The picture as numbers from 0 to 1, rows from the top, by the scheduler's own decoder."""
    w, h = int(size[0]), int(size[1])
    p = subprocess.run([str(ff), '-nostdin', '-v', 'error', '-i', str(path), '-frames:v', '1', '-pix_fmt', 'rgb48le', '-f', 'rawvideo', '-'],
                       capture_output=True, timeout=180, check=True)
    if len(p.stdout) != w * h * 6:
        raise ValueError('%s is not a picture of %d x %d' % (path, w, h))
    return np.frombuffer(p.stdout, '<u2').reshape(h, w, 3).astype(np.float32) / 65535.0


def differ(rgb, was):
    """How two pictures differ, in codes of 8 bits: the measure of the one more render (`against` of kit/qc/again.py:
    the largest mean difference of one block, a 32nd of the width by an 18th of the height). None when they cannot
    be compared. A test holds the two functions to the same numbers."""
    if was.shape != rgb.shape or not rgb.size:
        return None
    d = np.abs(rgb - was).max(axis=2) * 255.0
    h, w = d.shape
    th, tw = max(1, h // 18), max(1, w // 32)
    rows, cols = np.arange(0, h, th), np.arange(0, w, tw)
    total = np.add.reduceat(np.add.reduceat(d, rows, axis=0), cols, axis=1)
    tiles = total / np.outer(np.diff(rows, append=h), np.diff(cols, append=w))
    return dict(equal=bool(d.max() == 0), mean=round(float(d.mean()), 4), max=round(float(d.max()), 2), tile=round(float(tiles.max()), 4))


def compare(new, old, receipt, was, ff):
    """One frame that was made again against the earlier one: {same, against, sha256}. `same` is the answer of
    qcact.same_picture; a picture that cannot be compared is not the same."""
    try:
        ag = None if receipt.get('sha256') == was.get('sha256') else differ(pixels(new, receipt.get('size') or was['size'], ff), pixels(old, was['size'], ff))
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as e:
        return dict(same=False, against=None, error=repr(e)[:200], sha256=receipt.get('sha256'))
    return dict(same=bool(qcact.same_picture(dict(sha256=receipt.get('sha256'), against=ag), was)), against=ag, sha256=receipt.get('sha256'))


def first_receipts(run):
    """{name of a frame's receipt: the receipt it had before the first round that made the frame again and kept it}.
    The first check of the farm's frames (qcheck.py, task qc_scene) is bound to the frames it read; when the
    scheduler is started again after a kept round it must name those, not the ones the round put in their place.
    Rounds that are not closed are finished before anybody asks (Late.recover); a round that put back changed nothing."""
    out, run = {}, Path(run)
    for p in sorted(run.glob('late/r*/round.json'), key=lambda p: int(p.parent.name[1:]) if p.parent.name[1:].isdigit() else 0):
        j = _read(p)
        if not isinstance(j, dict) or j.get('state') != 'closed' or j.get('verdict') != KEPT:
            continue
        for fid in j.get('frames') or []:
            name = '%04d.json' % int(fid)
            was = _read(p.parent / 'before' / 'out' / name)
            if name not in out and isinstance(was, dict):
                out[name] = was
    return out


def first_plan(run):
    """The farm's plan as it was before the first round that locked a shot again and was kept (kind (b)): the path
    of that round's own copy, or None when no round changed the plan. The first check of the farm's frames was
    handed that plan and stays bound to it when the scheduler is started again (qcheck.begin)."""
    run = Path(run)
    for p in sorted(run.glob('late/r*/round.json'), key=lambda p: int(p.parent.name[1:]) if p.parent.name[1:].isdigit() else 0):
        j = _read(p)
        if isinstance(j, dict) and j.get('kind') == 'b' and j.get('state') == 'closed' and j.get('verdict') == KEPT and (p.parent / 'state' / 'plan.json').is_file():
            return p.parent / 'state' / 'plan.json'
    return None


# ---------------------------------------------------------------- the findings: which are taken, and what became of them
def _span(f):
    a, b = f['farm']
    return set(range(int(a), int(b) + 1))


def again6(qc):
    """What the one more render of stage 6b-qc gave, by its record's fields: (the frames that came back the same
    picture, the frames exchanged for another picture). A frame it only wanted (`again.asked`: with a film look, at
    its bound or when the render did not come it renders none) or whose render gave no valid picture is in neither."""
    again = qc.get('again') if isinstance((qc or {}).get('again'), dict) else {}
    return ({r.get('frame') for r in again.get('frames') or [] if isinstance(r, dict) and r.get('state') == SAME_STATE}, set(again.get('exchanged') or []))


def not_tried(t, klass, drawn, qc):
    """A finding that can go to the shot's author although nothing has shown where its cause is: it names ONE frame the
    farm rendered, no late round may render a frame again (`late_frames` 0: its class is `length` for that reason
    alone), and no picture of that frame came back from stage 6b-qc's one more render either (again6: the same two
    fields _targets reads). A longer fault is not one of single frames, and a frame whose render came back has shown
    what a render gives: of those the review of a round of kind (b) says the cause is in the shot's own files. Of
    this one it must not (review_words)."""
    same6, other6 = again6(qc)
    return klass == 'length' and len(_span(t) & drawn) == 1 and not _span(t) & (same6 | other6)


def render6(qc, frame):
    """What stage 6b-qc's one more render of this frame of the farm gave, for the review of a round of kind (b):
    (did it show what a render gives, the words), or None when the stage did not render the frame (its record has no
    row of it and did not exchange it). Shown: the same picture came back, or another came back, is in place and the
    check still finds the finding (again6). Not shown: an exchange that was taken back (a row `exchanged` whose frame
    is not in again.exchanged), and otherwise the row's own state (no valid picture came back)."""
    same6, other6 = again6(qc)
    again = qc.get('again') if isinstance((qc or {}).get('again'), dict) else {}
    row = next((r for r in again.get('frames') or [] if isinstance(r, dict) and r.get('frame') == frame), None)
    if frame in same6:
        return True, SAME_STATE
    if frame in other6:
        return True, 'another picture came back and the check still finds it'
    if row is None:
        return None
    return False, 'another picture came back and was not put in place' if row.get('state') == 'exchanged' else str(row.get('state'))


def seen6(held, drawn, qc):
    """{finding: (the frame's number in its shot, render6)} for each finding the stage holds back that names ONE frame
    the farm rendered which no late round may render again (not_tried's finding: class `length` with one frame) and
    which stage 6b-qc rendered again itself."""
    out = {}
    for fid, (t, klass, _) in held.items():
        one = _span(t) & drawn
        if klass == 'length' and len(one) == 1 and render6(qc, min(one)):
            out[fid] = (min(one) % 1000, render6(qc, min(one)))
    return out


def review_words(rows, blind=(), seen=None):
    """What the review of a round of kind (b) says was tried without the author and where the cause is: (tried, where).
    rows: [(finding, the stage's reason)]. blind: the findings whose one frame no picture has come back of (not_tried).
    seen: seen6. A conclusion names what it rests on. Of a finding in `seen` the render stage 6b-qc made and what came
    back stand beside the reason, so `CAUSE_SHOWN` is not said of one frame without the render it rests on; "no frame
    was rendered again" is said only of a finding nobody made a render of; and of a render that gave no picture the
    check could read the review says that (CAUSE_LOST). Without such a finding the words are those of every review."""
    seen = seen or {}
    name = lambda t: 'the %s at frame %d' % (str(t.get('kind')).replace('_', ' '), t['shot_frames'][0])
    tried = ' '.join(sorted({TRIED6 % (why, seen[t['id']][0], seen[t['id']][1][1]) if t['id'] in seen else why for t, why in rows}))
    dark = [t for t, _ in rows if t['id'] in blind]
    lost = [t for t in dark if t['id'] in seen]
    if not lost:
        return tried, CAUSE_SHOWN if not dark else CAUSE_NOT_SHOWN if len(dark) == len(rows) else CAUSE_SOME % ', '.join(name(t) for t in dark)
    parts = [CAUSE_LOST % ', '.join(name(t) for t in lost)]
    if len(lost) < len(dark):
        parts.append(CAUSE_NONE % ', '.join(name(t) for t in dark if t['id'] not in seen))
    if len(dark) < len(rows):
        parts.append(CAUSE_REST)
    return tried, '; '.join(parts) + '.'


def plan_frames(plan):
    """The frame ids the farm's plan holds: every frame of each shot, or only the chosen ones (`pick`). A finding
    may name a span between two chosen frames; a round renders again only what the farm rendered."""
    out = set()
    for gi, g in enumerate(plan['groups']):
        out.update((gi + 1) * 1000 + int(n) for n in (g.get('pick') or range(1, int(g['frames']) + 1)))
    return out


def round_frames(group, plan):
    """The frames one round renders again: those of its findings that the plan holds."""
    return sorted(set().union(*[_span(t) for t in group]) & plan_frames(plan))


def _key(f):
    return (f.get('kind'), f.get('shot'), tuple(f.get('farm') or f.get('shot_frames') or f.get('frames') or ()))


def record(f):
    """The check's own record of a finding, beside its kind, shot and frames: what it measured and where in the
    picture, as the check printed them."""
    return dict(measure=f.get('measure'), where=f.get('where'))


def judge(before, after, targets):
    """The finding's own test, made again. before, after: the findings of the same check on the frames before the
    round and on the frames as they now stand, each sorted by the rules (verdict). targets: the findings the round
    was made for.

    cured   no finding of a target's kind is left on any of its frames (explained or not: it is the same test)
    new     findings that no planned moment explains and that were not such findings before the round, WHEREVER
            they lie: on a frame that was made again, on the frame beside it, elsewhere in the shot, in another
            shot, or with no frame named. The frames that were not made again are the files they were, so what the
            same check newly finds anywhere is the round's doing (a measure across neighbouring frames or across a
            cut, a measure against the shot's own level) or the check does not repeat itself; neither is evidence
            for a keep. No finding is passed over for its distance from the frames that were made again.
    changed findings of a kind, shot and frames that were found before (so not new) whose record by the check is
            not the record it had: another measure, or another place in the picture. "Found before" does not hide
            that: each is returned with the record or records it had. The same finding is the one whose record is
            EQUAL; nothing is rounded and no limit is set here.
    Returns {cured, still: [ids of targets that are still there], new: [findings], changed: [(finding, [records before])]}."""
    still = [t.get('id') for t in targets if any(f.get('farm') and f.get('kind') == t.get('kind') and f.get('shot') == t.get('shot') and _span(f) & _span(t)
                                                 for f in after)]
    old = {_key(f) for f in before if f.get('verdict') == 'unexplained'}
    new = [f for f in after if f.get('verdict') == 'unexplained' and _key(f) not in old]
    was = {}
    for f in before:
        was.setdefault(_key(f), []).append(record(f))
    changed = [(f, was[_key(f)]) for f in after if _key(f) in was and record(f) not in was[_key(f)]]
    return dict(cured=not still, still=still, new=new, changed=changed)


def place(f, remade, held):
    """Where a finding lies against the frames a round made again: words for the record, never a reason to pass the
    finding over. held: the frames the farm's plan holds, which is the order the film shows them in."""
    if not f.get('farm'):
        return 'no frame of the farm named'
    span, remade, order = _span(f), set(remade), sorted(held)
    if span & remade:
        return 'on a frame that was made again'
    at = {x: i for i, x in enumerate(order)}
    beside = {x + d for x in remade for d in (-1, 1)} | {order[at[x] + d] for x in remade if x in at for d in (-1, 1) if 0 <= at[x] + d < len(order)}
    if span & beside:
        return 'on the frame the film shows beside one that was made again'
    if {x // 1000 for x in span} & {x // 1000 for x in remade}:
        return 'on another frame of the same shot'
    return 'in another shot'


def groups_of(targets):
    """Findings whose frames overlap in one shot go into one round: a round is kept or put back whole."""
    out = []
    for t in sorted(targets, key=lambda t: (t['farm'][0], t['farm'][1], str(t.get('id')))):
        for g in out:
            if g[0]['shot'] == t['shot'] and any(_span(x) & _span(t) for x in g):
                g.append(t)
                break
        else:
            out.append([t])
    return out


def ledger_id(t):
    """The ledger's name of a finding of the farm's frames: the one qcact.item gives it (also for a finding that
    names no frames, which is left with that reason and must have a name to be left under)."""
    return qcact.item('qc', t, 'address', 'left', None, None, None, 'farm_')['id']


def left_row(t, klass, why, seen=...):
    """One finding the stage leaves. `class` and `why` are the cause (what ended its last round, or why it got none);
    `state`, `judged` and `finding` are the finding's own: always left, and judged only when the same check was
    read on frames a round made (still, worse) or found it changed after a kept round (changed_left). Every other
    cause leaves it NOT VERIFIED.
    seen: the class of the round in which the check was read on such frames (still, worse), None when in none; not
    given: the cause itself. The two differ where a cause of that name comes without a round (stage 6b-qc's own
    render) or where a later round of kind (b) was not made after a round of kind (a) had read the check."""
    seen = klass if seen is ... else seen
    return dict(id=ledger_id(t), text=qcsort.sentence(t), **{'class': klass}, why=why, state='left', judged=seen in FINDING,
                finding=FINDING.get(seen) or NOT_READ.get(klass, NOT_JUDGED))


def remark(run, rows, log=print):
    """This stage's word on the findings it leaves WITHOUT a round, into their items of the ledger
    (RUN/findings.json), beside what became of them: the field `late` = {state, reason} (and `changed`, where a
    kept round changed how the check records the finding: both records, the round, its frames; `read` and `crop`,
    where a kept round made again a frame of its span: see reread and Late._crops, which also says which picture
    the item offers a seat from here on). rows: those rows of the
    stage record's `left`.

    What the ledger says became of such an item is not this stage's to say and is not touched: it is open, or a
    seat left it, and the closure's end gives its own reason, which stays word for word. closure.add() with the
    item's own description only brings an item up to date: no settlement, nothing in its history. An item that is
    not in the ledger is not made here. An item that carries the word of an earlier pass of this stage and is not
    among the rows (it had a round since, or the check does not find it now) loses it: `late` is None there.
    Returns what could not be written, as sentences ([] when all is written)."""
    bad = []
    try:
        import closure
        held = {x['id']: x for x in closure.items(run)}
        word, seen = {}, {}
        for x in rows:
            n = seen[x['id']] = seen.get(x['id'], 0) + 1       # the second of two findings of one kind at the same frames, as the ledger names it (qcact.ledger)
            word[x['id'] if n == 1 else '%s_%d' % (x['id'], n)] = dict(state=x['state'], reason='%s; the finding: %s' % (x['why'], x['finding']),
                                                                       **{k: x[k] for k in ('changed', 'read', 'crop') if x.get(k)})
        for fid in sorted(set(word) | {i for i, it in held.items() if it.get('late')}):
            it = held.get(fid)
            if it is None:
                bad.append('%s is not in the ledger: why this stage leaves it is in the stage record and the delivery only' % fid)
            elif it.get('late') != word.get(fid):
                source, shot, key = fid.split(':', 2)
                crop = (word.get(fid) or {}).get('crop')      # the picture a seat is shown of this item from here on: the one cut after the round, or none
                closure.add(run, source, shot, key, it.get('text'), level=it.get('level'), frames=it.get('frames'), version=it.get('version'), late=word.get(fid),
                            **({'pictures': [crop['now']] if crop.get('now') else []} if crop else {}))
    except Exception as e:
        log('late round: the ledger was not written:', repr(e)[:300])
        if rows:                                     # (with no row there was nothing of this pass to write)
            bad.append('the ledger was not written: %s' % repr(e)[:200])
    return bad


def named(found):
    """{the ledger's id: the finding} of the findings of the farm's check that no rule explains, named as
    qcact.ledger names them (the second of two of one kind at the same frames gets _2, in the check's order)."""
    out, seen = {}, {}
    for f in found or []:
        if f.get('verdict') == 'unexplained':
            i = ledger_id(f)
            n = seen[i] = seen.get(i, 0) + 1
            out[i if n == 1 else '%s_%d' % (i, n)] = f
    return out


def made_again(rounds):
    """{frame: the round that made it again and KEPT it} of a stage's rounds (their rows or journals). After a put
    back the farm holds the earlier files byte for byte: such a round made no frame of the film."""
    return {f: r['k'] for r in rounds or [] if r.get('verdict') == KEPT for f in r.get('frames') or []}


def changes(rounds):
    """{the ledger's id: [{round, made_again, before, after, place}]} of the findings a KEPT round changed: the same
    check found them before the round and after it at the same kind, shot and frames, and does not record them as
    it did (judge: changed; each kept round's check row holds them with both records). A round that was put back
    changed nothing the film shows."""
    out = {}
    for r in rounds or []:
        for c in (r.get('checks') or []) if r.get('verdict') == KEPT else []:
            for x in c.get('changed') or []:
                out.setdefault(x.get('ledger'), []).append(dict(round=r['k'], made_again=r.get('frames'), before=x.get('before'), after=x.get('after'), place=x.get('place')))
    return out


def changed_word(ch):
    """In words, for a reason: what kept rounds changed in the check's record of one finding (changes)."""
    return '; '.join('late round %s, which was kept, made frames %s again and the check after it does not record this finding as the check before it did (%s): before %s, after %s'
                     % (c['round'], c['made_again'], c.get('place'), json.dumps(c['before'], sort_keys=True), json.dumps(c['after'], sort_keys=True)) for c in ch)


def numbered(ids):
    """The ledger's names of findings given by their plain ids, in that order: the second of two of one kind at the
    same frames is `<id>_2` (qcact.ledger)."""
    seen, out = {}, []
    for i in ids:
        n = seen[i] = seen.get(i, 0) + 1
        out.append(i if n == 1 else '%s_%d' % (i, n))
    return out


def changed_left(left, chg):
    """A finding the stage leaves that a KEPT round changed (chg: changes) stays left, and its row says so: `changed`
    holds both records, the round and the frames it made again, and `why` says it in words (which is what the
    ledger item and the delivery carry). The check after that round found it on the frames as they stand: a row
    that was not verified until then is judged by that. left: rows of the stage record, not yet renamed."""
    for x, lid in zip(left, numbered([x['id'] for x in left])):
        if chg.get(lid):
            x.update(changed=chg[lid], why='%s. Changed by a kept round: %s' % (x['why'], changed_word(chg[lid])))
            if not x.get('judged'):
                x.update(judged=True, finding=CHANGED)
    return left


def reread(left, first, now, made):
    """The findings the stage leaves WITHOUT a judgement of their own, in a film where a kept round made again a
    frame of their span: the check after that round read that span, so the row says what it read (`read` = {round,
    frames, found}) and its sentence is the true one (READ), in place of "not made again on other frames than
    those stage 6b-qc read". left: rows of the stage record, not yet renamed; first, now: the findings of the
    stage's check before any round and after the last kept one, each named as the ledger names them (named);
    made: {frame: the round that made it again and kept it}. A row that a round of its own judged, or that a kept
    round changed, keeps its sentence. Nothing after a put back (made is empty)."""
    for x, lid in zip(left, numbered([x['id'] for x in left])):
        frames = sorted(_span(first[lid]) & set(made)) if (first.get(lid) or {}).get('farm') else []
        if frames:
            k = max(made[f] for f in frames)
            x['read'] = dict(round=k, frames=frames, found=lid in now)
            if not x.get('judged'):
                x.update(judged=lid in now, finding=READ[lid in now] % (k, frames))
    return left


def seat_before(it):
    """The settlement `explained` by a judge seat of stage 6b-qc that an item of the ledger has, or had before this
    stage settled it (a second pass of the stage finds its own word on the item): that settlement, or None."""
    for s in [it] + list(reversed(it.get('history') or [])):
        by = str(s.get('by') or '')
        if s.get('state') == 'explained' and by.startswith(SEAT):
            return s
        if by != 'late' and not by.startswith(SEAT_AGAIN):
            return None
    return None


def seats_earlier(first, held, made, sessions=None, changed=None):
    """The judge seats of stage 6b-qc whose explanation rests on a frame that a kept round made again since.
    first: the findings of that stage's check, sorted by the rules. held: {id: item} of the ledger. made: {frame:
    the round that made it again and kept it}. sessions: the folder of the run's sessions (RUN/s). changed: {id:
    what a kept round changed in the check's record of the finding} (changes).

    A seat answers for every finding of its shot and kind and is shown copies of three frames of the strongest
    (qcact.seat_top, qcact.seat_frames: the rule is asked there, not written here). The seat's findings are read
    from the ledger (its items `explained` by the seat); which of them it was shown is held against the question
    the seat was handed (its PROMPT.md names that finding in the check's words), where that file can be read. Per
    seat, in the order of their names: {seat, shown: the three frames, saw: those of them that were made again,
    findings: [{id, frames: the frames of its span that were made again, changed (where a kept round changed it)}]}.
    A finding is listed when its span holds such a frame, when a kept round changed how the check records it
    (whatever its frames: the seat explained another record), and every finding of a seat that was shown such a
    frame. Seats with none are not listed."""
    by_seat, out, changed = {}, [], changed or {}
    for lid, f in named(first).items():
        s = seat_before(held.get(lid) or {})
        if s and f.get('farm') and f.get('pics'):
            by_seat.setdefault(s['by'], []).append((lid, f))
    for name, rows in sorted(by_seat.items()):
        top, said = qcact.seat_top([f for _, f in rows]), None
        try:
            said = (Path(sessions) / name / 'PROMPT.md').read_text() if sessions else None
        except OSError:
            pass
        if said is not None and qcsort.sentence(top) not in said:      # the ledger does not hold every finding of the seat: the one its question names
            top = next((f for f in first or [] if f.get('pics') and (f.get('shot'), f.get('kind')) == (top.get('shot'), top.get('kind'))
                        and qcsort.sentence(f) in said), None)
        shown = [k for _, k in qcact.seat_frames(top)] if top else None
        saw = sorted({k for k in shown if k in made}) if shown else []
        fs = [dict(id=lid, frames=sorted(_span(f) & set(made)), **({'changed': changed[lid]} if changed.get(lid) else {})) for lid, f in rows
              if saw or shown is None or _span(f) & set(made) or changed.get(lid)]
        if fs:
            out.append(dict(seat=name, shown=shown, saw=saw, findings=fs))
    return out


def seat_basis(seat, x):
    """In words: what the explanation of one finding by a seat of stage 6b-qc rested on, for the reasons below."""
    rest = ['frames %s of its span were made again by a late round since' % x['frames']] if x.get('frames') else []
    if seat.get('saw'):
        rest.append('the seat was shown frames %s, made again since' % seat['saw'])
    if seat.get('shown') is None:
        rest.append('which frames the seat was shown cannot be read from its question')
    if x.get('changed'):
        rest.append(changed_word(x['changed']))
    return 'seat %s of stage 6b-qc had explained it %s (%s)' % (seat['seat'], 'on the earlier picture' if on_earlier(seat, x) else 'as the check recorded it then', '; '.join(rest))


def on_earlier(seat, x):
    """Did the seat's explanation of this finding rest on a picture the film no longer shows (or may have: what it
    was shown cannot be read)? Not so for a finding that only the check's record of it changed."""
    return bool(x.get('frames') or seat.get('saw') or seat.get('shown') is None)


def not_asked(reason):
    """Which of the causes a seat was not asked for, from the reason qcact.seat() gives: the bound of seats, no home
    for a seat whose answer decides nothing, no picture of a frame; any other is said as it is."""
    r = str(reason or '')
    return ('qc_judge' if 'qc_judge' in r else 'no home' if r.startswith('NoHome(') else 'no picture' if 'no picture of frame' in r else 'other')


def seat_word(seat, x, now, ruled, k, check, task0, same):
    """What becomes of one finding a seat of stage 6b-qc had explained, on the frames as they stand after late round
    k. now: the finding as the check after the round lists it and qcact.seat() left it (None: not found, or a rule
    explains it: ruled). check, task0: the check after the round and stage 6b-qc's; same: they ran with one command.
    Returns {state, by, why} and, for a finding that is left, class (fault: a seat read it on the new frames;
    earlier picture: nobody did; earlier record: nobody did, and the seat's pictures are still the film's: what a
    kept round changed is how the check records the finding) and what the seat said or why none was asked."""
    basis, (lead, klass) = seat_basis(seat, x), (EARLIER, 'earlier picture') if on_earlier(seat, x) else (EARLIER_RECORD, 'earlier record')
    limits = 'the check of stage 6b-qc made again on the frames that go out after late round %d (%s, with the command and so the limits of %s)' % (k, check, task0)
    if now is None and not same:
        return dict(state='left', by='late', **{'class': klass}, verdict='limits',
                    why='%s: %s. The check after late round %d (%s) %s, but it did not run with the command of stage 6b-qc\'s check (%s): its limits are not '
                        'shown to be the stage\'s, and that settles nothing' % (lead, basis, k, check, 'has a rule that explains it' if ruled else 'no longer finds it', task0))
    if now is None and ruled:
        e = ruled.get('event') or {}
        return dict(state='explained', by='late', verdict='rule',
                    why='%s finds it and its rule "%s" explains it by a planned moment (%s). It was NOT a finding the round was made for: %s'
                        % (limits, ruled.get('rule'), ' '.join(str(e.get('what') or '').split())[:200], basis))
    if now is None:
        return dict(state='repair', by='late', verdict='gone', why='%s no longer finds it. It was NOT a finding the round was made for: %s' % (limits, basis))
    st = now.get('seat') or {}
    v, name, said = st.get('verdict'), st.get('name'), ' '.join(str(st.get('reason') or '').split())
    if v == 'planned':                                # as stage 6b-qc takes it: explained by the seat, with the seat's reason
        return dict(state='explained', by=name, verdict=v, why=said)
    if v == 'fault':
        return dict(state='left', by=name, **{'class': 'fault'}, verdict=v,
                    why='the seat that was asked again on the frames as they stand after late round %d reads it as a fault (%s). The round is kept: what it was made '
                        'for is cured, and this finding was not its target; %s. No round of fixing follows: the cut\'s repair order can carry it' % (k, said, basis))
    if name:                                          # asked, and no reading of it: cannot tell, or no answer within the seat's time
        how = 'could not tell (%s)' % said if v == 'cannot tell' else 'gave no answer within its time (judge_min)'
        return dict(state='left', by='late', **{'class': klass}, verdict=v or 'no answer',
                    why='%s: %s. Asked again on the frames as they stand after late round %d, seat %s %s' % (lead, basis, k, name, how))
    why = st.get('reason') or 'the check after the round does not list it as a finding a seat is asked about (class %s, kind %s)' % (now.get('class'), now.get('kind'))
    return dict(state='left', by='late', **{'class': klass}, verdict='not asked', not_asked=not_asked(st.get('reason')),
                why='%s: %s. No seat was asked again on the frames as they stand after late round %d: %s' % (lead, basis, k, why))


def early_b(folder, j):
    """A round of kind (b) that still waits for its author has moved nothing: the stage goes on with it."""
    return j.get('kind') == 'b' and j.get('state') in ('planned', 'authored', 'decided') and not (folder / 'manifest.json').exists()


def again_frames(row):
    """The frames a row of stage 6b-qc's `left` names as not rendered again, or None for any other row."""
    what = str((row or {}).get('what') or '')
    if not what.startswith(AGAIN_LEFT):
        return None
    try:
        frames = json.loads(what[len(AGAIN_LEFT):])
    except ValueError:
        return None
    return frames if isinstance(frames, list) and frames and all(isinstance(x, int) and not isinstance(x, bool) for x in frames) else None


def undone(left, kept, held):
    """The rows of work stage 6b-qc left undone, after the rounds. kept: {frame: the round that made it again and
    kept it}; held: the frames of the farm's plan. A row that asks for frames to be rendered again is no open work
    for the frames a round rendered again and kept: it goes when every frame of it that the farm holds is such a
    frame, and names the rest when not. Any other row, and every row after a put back, stays as it is.
    Returns (the rows that stay, the rows a kept round answered)."""
    stay, answered = [], []
    for row in left or []:
        frames = again_frames(row)
        mine = sorted(f for f in frames or [] if f in kept)
        if not mine:
            stay.append(row)
            continue
        rounds = sorted({kept[f] for f in mine})
        said = 'frames %s were made again by late round %s and kept' % (mine, ', '.join(map(str, rounds)))
        answered.append(dict(what=row['what'], why=row.get('why'), frames=mine, rounds=rounds, said=said))
        rest = sorted(f for f in frames if f in held and f not in kept)
        if rest:
            stay.append(dict(row, what=AGAIN_LEFT + str(rest), why='%s; %s' % (row.get('why'), said)))
    return stay, answered


# ---------------------------------------------------------------- the scheduler's side
class Late:
    """The scheduler's side (sched.py). ns: the scheduler's names (RUN, FARM, HAND, CFG, RX, RY, QCACT, LANES, SOUND,
    Refused, code_task, wait, stage, log, farm_evidence)."""

    def __init__(self, ns):
        self.ns = ns

    def __getattr__(self, k):
        try:
            return self.ns[k]
        except KeyError:
            raise AttributeError(k)

    def validate(self):
        """The keys (validate), and the run's own record beside them: with the closing standard on, a run that holds a
        round of kind (b) that was kept or is not closed yet is refused (HELD), whatever `late_fix` says now. The
        journals are read only where `closure_standard` is not off."""
        validate(self.CFG)
        if self.CFG.get('closure_standard', 'off') != 'off':
            for k, _, j in self.rounds():
                if j.get('kind') == 'b' and (j.get('state') != 'closed' or j.get('verdict') == KEPT):
                    raise ValueError(HELD % (self.CFG['closure_standard'], k, j.get('shot'), 'kept' if j.get('state') == 'closed' else 'not closed: %s' % j.get('state')))

    def home(self):
        return self.RUN / 'late'

    def rounds(self):
        """The journals of the rounds this run has, in order: [(k, folder, journal)]."""
        out = []
        for p in sorted(self.home().glob('r*/round.json'), key=lambda p: int(p.parent.name[1:]) if p.parent.name[1:].isdigit() else 0):
            j = _read(p)
            if isinstance(j, dict) and p.parent.name[1:].isdigit():
                out.append((int(p.parent.name[1:]), p.parent, j))
        return out

    def note(self, folder, j, **more):
        j.update(more)
        lib.write_json(folder / 'round.json', j)
        return j

    # ---- the stage
    def recover(self, fx=None):
        """At a start of the scheduler, before anything reads the farm: a round that a stop interrupted is brought to
        its end from the state its journal has (kept, or put back); then the frames of every round are held against
        its record (guard), so that a start after anything touched them stops on the round's name and not on
        another check's words. Nothing in a run that holds no round.
        fx: the scene's shot records as the stages before the farm left them (a round of kind (b) needs them).
        A round of kind (b) that still waits for its author is open and has moved nothing: the stage goes on with
        it, and the guard of a start passes over it.

        The folder is the fact, whatever the key says now: a run that holds rounds and whose config no longer has
        the key is refused here, by the round's name. Nothing else would finish an open round (its frames are set
        aside: the farm's own check would fail on a missing file), check the frames before the film, or say in the
        delivery what the rounds did."""
        rounds = self.rounds()

        waiting = ['%d (%s)' % (k, j.get('state')) for k, _, j in rounds if j.get('state') != 'closed']
        if not on(self.CFG):
            if waiting:
                k, folder, j = next(x for x in rounds if x[2].get('state') != 'closed')
                held = ('the author of shot %s was asked and no frame of the farm has moved' % j.get('shot') if early_b(folder, j) else
                        'frames %s of the farm are on trial (%s)' % (j.get('frames'), folder))
                raise self.Refused('late round %s is open and `late_rounds` is not set in this run\'s config: %s and nothing '
                                   'finishes the round without the key. Put the key back: the round is then ended from its journal (kept, or the earlier frames '
                                   'put back byte for byte). The film is not cut before' % (', '.join(waiting), held))
            if rounds:
                raise self.Refused('this run holds late round %s and `late_rounds` is not set in its config: the frames the rounds left would not be checked '
                                   'before the film, and the delivery would not say what the rounds did. Put the key back'
                                   % ', '.join('%d (%s)' % (k, j.get('verdict')) for k, _, j in rounds))
            return
        if waiting:
            qc, plan, moments, qst, before, why = self._setup(None)
            if why:
                raise self.Refused('late round %s is open and cannot be finished: %s' % (', '.join(waiting), why))
            for k, folder, j in rounds:
                if j.get('state') != 'closed' and not early_b(folder, j):
                    self.log('late round %d: goes on from "%s" (the scheduler was started again)' % (k, j.get('state')))
                    j = self._round(k, folder, j, before, _read(self.FARM / 'plan.json'), moments, qst, fx)
                if j.get('verdict') == KEPT:
                    before = j['after']
        self.guard(start=True)                       # a frame changed behind a closed round is refused here, by the round's name, before any other check reads the farm

    def fx(self, fx):
        """The scene's shot records with the version every kept round of kind (b) locked: what the farm's plan names
        and what goes on to the film and the scene's end. `fx` itself when there is no such round."""
        rows = {j['shot']: j['row_after'] for _, _, j in self.rounds()
                if j.get('kind') == 'b' and j.get('state') == 'closed' and j.get('verdict') == KEPT} if on(self.CFG) else {}
        return dict(fx, shots=dict(fx['shots'], **rows)) if rows else fx

    def _setup(self, read):
        """What every round reads: the record of stage 6b-qc, the farm's plan, the planned moments, the settings of
        the check and its findings on the frames before any round. The last value says why there is none."""
        qc = _read(self.RUN / 'stage' / '6b-qc.json')
        if not isinstance(qc, dict) or qc.get('state') != 'done' or (read is not None and not ((read or {}).get('more') or {}).get('act')):
            return qc, None, None, None, None, 'stage 6b-qc has no finished reading of the check of the farm\'s frames (config qc_act): nothing names a frame to make again'
        plan, contract = _read(self.FARM / 'plan.json'), _read(self.HAND / 'contracts.json') or {}
        qst = qcact.settings(self.CFG)
        moments = qcsort.planned(contract, data=qcact.data_events(self.RUN))
        task0 = qc.get('report_task') or 'qc_scene'
        before = self.QCACT.report(task0, dict(qst, wait=0), dict(left=[]), plan)
        if before is None:
            return qc, plan, moments, qst, None, 'the report of the check (%s) cannot be read again' % task0
        self.QCACT.sort(before, moments, qst['margin'])
        return qc, plan, moments, qst, before, None

    def after_farm(self, farm, read, fx=None):
        """Stage 6c-late, after stage 6b-qc has read the check and before the film. Returns `read` (what
        qcheck.collect() is called with): after a kept round it names the check of the frames as they now stand."""
        if not on(self.CFG):
            return read
        rec = self.stage('6c-late', lambda: self._stage(farm, read, fx))
        self.guard()
        kept = [r for r in rec.get('rounds') or [] if r.get('verdict') == KEPT]
        if kept and read:
            more = dict(read.get('more') or {}, late_rounds=dict(
                record=str(self.RUN / 'stage' / '6c-late.json'), rounds=[{k: r.get(k) for k in ('k', 'verdict', 'findings', 'frames', 'check')} for r in rec['rounds']]))
            if rec.get('answered'):                  # work stage 6b-qc left undone that a kept round did since is not open work (its record stays as it was written)
                more['act'] = dict(more.get('act') or {}, left=rec['answered']['open'])
                more['late_rounds']['answered'] = rec['answered']['rows']
            read = dict(read, task=kept[-1]['check'], more=more)
        return read

    def guard(self, start=False):
        """Before the film is cut: no round is open, and the frames of every round are what its record says (the
        earlier files byte for byte after a put back; the files the round verified after a keep). A frame that a
        later round took is that round's to answer for. start: at a start of the scheduler (recover) a round of
        kind (b) that still waits for its author is open and has moved nothing (early): the stage goes on with it,
        and it is passed over here; every other round is held as before the film."""
        if not on(self.CFG):
            return
        rounds = [(k, folder, j, _read(folder / 'manifest.json')) for k, folder, j in self.rounds()]
        named = {}
        for i, (k, folder, j, man) in enumerate(rounds):
            if j.get('state') != 'closed':
                if start and early_b(folder, j):
                    continue
                raise self.Refused('late round %d is open (%s): the film is not cut from frames that are on trial' % (k, j.get('state')))
            if not man:
                continue
            later = set().union(*[set(x[2].get('frames') or []) for x in rounds[i + 1:] if x[3]])
            if j.get('kind') == 'b':                    # the farm's plan names the version the last round of the shot left: the new one after a keep, the earlier one after a put back
                named[j['shot']] = (k, j['group'] if j.get('verdict') == KEPT else j['group_before'])
            if j.get('verdict') == BACK:                # (look.json was as before when the round put back; the look's path may write it again at a later start)
                bad = differences(self.FARM, man, state=('closed',), skip=later)
            else:
                bad = ['%s/%s is not the file the round verified' % (r['part'], r['name']) for r in j.get('kept') or []
                       if _fid(r['name']) not in later and (not (self.FARM / r['part'] / r['name']).is_file() or _sha(self.FARM / r['part'] / r['name']) != r['sha256'])]
            if bad:
                raise self.Refused('late round %d: the farm\'s frames are not as the round left them: %s' % (k, '; '.join(bad[:6])))
        for sid, (k, want) in sorted(named.items()):
            if [g for g in (_read(self.FARM / 'plan.json') or {}).get('groups') or [] if g.get('sid') == sid] != [want]:
                raise self.Refused('late round %d: farm/plan.json does not name version %s for shot %s, which the round left' % (k, want.get('version'), sid))

    def told(self, closed=None):
        """At the scene's end, after the ledger was closed: the scene's delivery record says what the rounds did and
        what stays left. closed: what the closure's end returned (None: the scene has no ledger that closes).

        A finding that is left is counted once in the scene's last line. Where the ledger closed, its line
        (`closure`) counts what the ledger holds as left: for those (the ids of closed['left'], what that line was
        made from) no line is written here (`said: closure`), and the item carries this stage's reason (`why`,
        or the field `late` beside the closure's own reason for a finding that got no round). A finding the ledger
        holds in ANOTHER state when the scene ends (this stage gave it no round and did not settle it; the
        closure's end did, as it does without the key) is not left by the ledger's owner: no line of its own
        either, so the count is the count without the key, and its row says `said: ledger` with that state and who
        gave it. Without the closure's line, for a finding the ledger did not take, and for one the ledger holds
        as open or left that the closure's line did not count, the finding gets a line of its own (`late:<id>`):
        `said` is true of the ledger and of the delivery's lines. Every finding this stage left is under `late.left` either way; one that a kept
        round changed carries `changed` there, and its line says so."""
        import deliver
        if not on(self.CFG):
            return
        rec = _read(self.RUN / 'stage' / '6c-late.json') or {}
        left = rec.get('left') or []
        where = self.RUN / 'film'
        counted = {x.get('id') for x in (closed or {}).get('left') or [] if isinstance(x, dict)} if 'closure' in deliver.read(where)['lacks'] else set()     # what the closure's line counts
        held = {x.get('id'): x for x in (_read(self.RUN / 'findings.json') or {}).get('items') or [] if isinstance(x, dict)} if closed is not None else {}
        held = {i: x for i, x in held.items() if x.get('state') not in ('open', 'left')}      # settled otherwise by the ledger's owner; one it holds as left and did not count is said here
        said = lambda i: (dict(said='closure') if i in counted else dict(said='ledger', ledger=dict(state=held[i].get('state'), by=held[i].get('by'))) if i in held
                          else dict(said='late:%s' % i))
        deliver.block('late', dict(rounds=rec.get('rounds') or [], budget=rec.get('budget'), record=str(self.RUN / 'stage' / '6c-late.json'),
                                   left=[dict(x, **said(x.get('id'))) for x in left],
                                   **({k: rec[k] for k in ('read_earlier', 'why', 'lanes') if rec.get(k)}),
                                   **({'answered': rec['answered']['rows']} if rec.get('answered') else {})), where)
        for x in left:
            if x.get('id') in counted or x.get('id') in held:
                deliver.told('late:%s' % x.get('id'), where=where)
            else:
                deliver.told('late:%s' % x.get('id'), 'a finding of the farm\'s frames is left%s%s: %s' % ('' if x.get('judged') else ', not verified',
                                                                                                         ', changed by a kept late round' if x.get('changed') else '', x.get('text')),
                             '%s; the finding: %s' % (x.get('why'), x.get('finding')), where, **{k: x.get(k) for k in ('class', 'state', 'judged', 'changed') if k in x})
        early = rec.get('read_earlier') or {}
        if early.get('tasks'):                      # (a round of kind (b) made every frame of its shot again: the shot is named, not each frame)
            read = ' and '.join((['frames %s' % early['frames']] if early.get('frames') else [])
                                + (['every frame of %s' % ', '.join(early['shots'])] if early.get('shots') else []))
            deliver.told('late:read_earlier', 'checks that read %s before a late round exchanged them were not made again: %s' % (read, ', '.join(early['tasks'])),
                         'a late round makes again the check that found the finding (the quality check of the farm\'s frames), and no other; '
                         'these read the earlier frames', where, **{'class': 'unverified'})

    def _stage(self, farm, read, fx=None):
        st = settings(self.CFG)
        t0 = lib.read_stamp(self.RUN / 'stage' / '.6c-late.start')
        gpu_h = st['gpu_h'] if st['gpu_h'] is not None else float(farm.get('render_gpu_h') or 0)
        rec = dict(mode='ab' if st['fix'] else 'a', rounds=[], left=[], budget=dict(rounds=st['rounds'], min=st['minutes'], gpu_h=gpu_h, frames=st['frames']))
        qc, plan, moments, qst, before, why = self._setup(read)
        if why:
            rec['why'] = why
            self.log('late round:', why)
            return self._end(rec)
        targets, held = self._targets(before, qc, plan, st, rec)
        done, fixed, first = {}, {}, before          # {finding: the round of kind (a) it got}, {finding: the round of kind (b) it got}; the check's findings before any round

        def count(j, before):
            """One round into the record. Returns what the same check finds on the frames as they stand: after a KEEP the findings of the
            check that verified the round (the frames are another set now, and what follows is judged against that check), which is an
            EMPTY list when that check found nothing at all; after any other end the findings it was handed. A check that found nothing
            has answered: its empty list is never taken for a round that was not kept."""
            rec['rounds'].append(self._row(j))
            for fid in j['findings']:
                (fixed if j.get('kind') == 'b' else done)[fid] = j
            return j['after'] if j.get('verdict') == KEPT else before

        def used():
            return dict(rounds=len(rec['rounds']), min=sum(r.get('minutes') or 0 for r in rec['rounds']), gpu_h=sum(r.get('gpu_h') or 0 for r in rec['rounds']))

        for k, folder, j in self.rounds():           # rounds of an earlier start of this stage: an open one goes on, a closed one is counted
            if j.get('state') != 'closed':
                self.log('late round %d: goes on from "%s" (the scheduler was started again)' % (k, j.get('state')))
                j = self._round(k, folder, j, before, _read(self.FARM / 'plan.json'), moments, qst, fx)
            before = count(j, before)
        for group in groups_of([t for t in targets if t['id'] not in done]):
            waited = self._readers(t0 + st['wait'])
            if waited:
                rec['waited'] = sorted(set(rec.get('waited') or []) | set(waited))
            why = self._fits(group, plan, farm, st, used(), gpu_h, waited)
            if why:
                for t in group:
                    held[t['id']] = (t, 'bounds', why)
                continue
            k = max([x[0] for x in self.rounds()] or [0]) + 1
            j = self._plan(k, group, plan, farm, st, used())
            before = count(self._round(k, self.home() / ('r%d' % k), j, before, plan, moments, qst), before)
        # kind (b): what a render could not cure and the scene's own files cause goes to the shot's author; then the whole shot again
        why_not = {}
        cause = {t['id']: (t, done[t['id']].get('class'), 'late round %d: %s' % (done[t['id']]['k'], done[t['id']].get('reason')))
                 for t in targets if t['id'] in done and done[t['id']].get('verdict') != KEPT}
        cause.update(held)
        blind = {fid for fid, (t, klass, _) in held.items() if not_tried(t, klass, plan_frames(plan), qc)}      # no picture of their one frame has come back from a render
        seen = seen6(held, plan_frames(plan), qc)    # of such a frame: what stage 6b-qc's own render of it gave, for the review
        by_shot = {}
        for fid, (t, klass, why) in sorted(cause.items()):
            if st['fix'] and fx is not None and klass in FIXABLE and fid not in fixed:
                by_shot.setdefault(t['shot'], []).append((t, why))
        for sid, rows in sorted(by_shot.items()):
            waited = self._readers(t0 + st['wait'])
            plan = _read(self.FARM / 'plan.json')
            why = self._fits_b(sid, rows, plan, farm, st, used(), gpu_h, waited, self.fx(fx))
            if why:
                for t, _ in rows:
                    why_not[t['id']] = why
                continue
            k = max([x[0] for x in self.rounds()] or [0]) + 1
            j = self._plan_b(k, sid, rows, plan, st, used(), self.fx(fx), blind, seen)
            before = count(self._round(k, self.home() / ('r%d' % k), j, before, plan, moments, qst, fx), before)
        # What became of each finding that is not cured, in the order of the stage without rounds of kind (b): first those no
        # round of kind (a) was planned for (the check's order), then those the budget refused one, then those whose round did
        # not cure them. Without `late_fix` the rows are that stage's rows.
        every = [(fid, t) for fid, (t, _, _) in held.items()] + [(t['id'], t) for t in targets if t['id'] not in held]
        left = {}
        for fid, t in every:
            a, b = done.get(fid), fixed.get(fid)
            if (a and a.get('verdict') == KEPT) or (b and b.get('verdict') == KEPT):
                continue
            if b:
                left[fid] = (b.get('class'), 'late round %d: %s' % (b['k'], b.get('reason')))
            elif fid in why_not:
                left[fid] = (why_not[fid][0], '%s; the shot\'s author was not asked: %s' % (cause[fid][2], why_not[fid][1]))
            else:
                left[fid] = cause[fid][1:]
            seen = [j.get('class') for j in (a, b) if j and j.get('class') in FINDING]      # was the same check read on frames a round made?
            rec['left'].append(left_row(t, left[fid][0], left[fid][1], seen[-1] if seen else None))
        plan = _read(self.FARM / 'plan.json')
        # What the stage settles itself: a finding that had a round of either kind, whatever its verdict, or that the budget
        # refused a round of kind (a). Every other finding it leaves had no round planned for it (the shot's author not being
        # asked included): its item keeps what became of it and gets this stage's word beside it (remark).
        ids = {t['id'] for t in targets}
        own = list(targets) + [t for fid, t in every if fid in fixed and fid not in ids]      # (the targets in the check's order, as the stage without `late_fix` hands them on)
        kept = [r for r in rec['rounds'] if r.get('verdict') == KEPT]
        changed_left(rec['left'], changes(rec['rounds']))      # a left finding that a kept round changed stays left, and its row, its item and the delivery say so
        if kept:                                     # ... and one whose span holds a frame a kept round made again says what the check after the round read
            reread(rec['left'], named(first), named(before), made_again(rec['rounds']))
            self._crops(rec['left'], named(before), {ledger_id(t) for t in own})
        seats = self._seats(first, before, rec['rounds'], qc, plan, moments, qst)
        self._ledger(own, done, rec, plan, seats, fixed)
        seen = {}
        for x in rec['left']:                        # two findings of one kind at the same frames are two: the second is named as the ledger names it (qcact.ledger)
            n = seen[x['id']] = seen.get(x['id'], 0) + 1
            if n > 1:
                x['id'] = '%s_%d' % (x['id'], n)
        rows = [r for r in kept if r.get('read_earlier') or r.get('kind') == 'b']
        if rows:                                     # what the rounds' evidence does not hold, said once for the scene: the round made the finding's own check again, and no other
            shots = sorted({r['shot'] for r in rows if r.get('kind') == 'b'})      # (a round of kind (b) made every frame of its shot again: the shot is named, not each frame)
            rec['read_earlier'] = dict(rounds=[r['k'] for r in rows], frames=sorted(set().union(*[set(r['frames']) for r in rows if r.get('kind') != 'b'])),
                                       tasks=sorted(set().union(*[set(r.get('read_earlier') or []) for r in rows])), **({'shots': shots} if shots else {}))
        self._said(rec, seats)
        stay, answered = undone((((read or {}).get('more') or {}).get('act') or {}).get('left'), {f: r['k'] for r in kept for f in r['frames']}, plan_frames(plan))
        if answered:                                 # rows of work stage 6b-qc left undone that a kept round did since: what its line reads from now on
            rec['answered'] = dict(rows=answered, open=stay)
        return self._end(rec)

    def _end(self, rec):
        rec['budget']['used'] = dict(rounds=len(rec['rounds']), min=round(sum(r.get('minutes') or 0 for r in rec['rounds']), 2),
                                     gpu_h=round(sum(r.get('gpu_h') or 0 for r in rec['rounds']), 4))
        self.log('late round: %d round(s): %s; %d finding(s) left' % (len(rec['rounds']), [r.get('verdict') for r in rec['rounds']], len(rec['left'])))
        return rec

    def _row(self, j):
        keep = ('k', 'kind', 'findings', 'frames', 'state', 'verdict', 'class', 'reason', 'check', 'checks', 'same', 'minutes', 'gpu_h', 'files', 'bytes', 'before',
                'also_6b_qc', 'manifest_sha256', 'shot', 'author', 'base', 'read_earlier')
        return {k: j[k] for k in keep if k in j}

    def _targets(self, found, qc, plan, st, rec):
        """The findings a round of kind (a) may be made for, and those it may not with their class and reason:
        ([finding], {id: (finding, class, why)}), each in the check's order. rec: the stage's record, which names the
        graphics lanes when they are why no round is made (`lanes`).
        Without `late_fix` the classes are those of the stage without rounds of kind (b): `same picture` for what stage
        6b-qc rendered again and got back as it was, `no reach` for every other cause. With `late_fix` two causes that
        say the fault is in the scene's own files have classes of their own, for which the shot's author can be asked
        (FIXABLE): `length` (more frames than a round renders again; with `late_frames` 0 that is one frame too: see
        not_tried) and `still` (stage 6b-qc rendered it again, another picture came back and the check still finds it)."""
        said = {u.get('id'): u for u in qc.get('unexplained') or []}
        groups, out, held, drawn = plan['groups'], [], {}, plan_frames(plan)
        same6, other6 = again6(qc)                  # what the one more render of stage 6b-qc did, by the record's fields
        lanes = [x for x in LANE_NAMES if self.LANES.on(x)]      # which graphics lanes this scene has on (none: [])
        for f in found:
            if f.get('verdict') != 'unexplained' or f.get('id') not in said:
                continue
            why, klass = None, 'no reach'
            gi = f['farm'][0] // 1000 - 1 if f.get('farm') else -1
            if not f.get('farm') or not f.get('shot_frames'):
                why = 'the check names no frames of one shot of the farm'
            elif lanes:
                why = ('graphics lanes are on in this scene (%s): a frame of the film may be the farm\'s frame with a graphic printed on it, and that print was '
                       'made on the earlier picture. A frame made again would not be the frame the film shows' % ', '.join(lanes))
                rec['lanes'] = lanes                 # said once for the scene too: no round is made here, and for which lanes
            elif groups[gi].get('adopted'):
                why = 'the frames are those of a delivered scene: this farm did not render them'
            elif not _span(f) & drawn:
                why = 'none of the frames it names is a frame the farm rendered (the plan holds chosen frames only)'
            elif len(_span(f) & drawn) > st['frames']:
                n = len(_span(f) & drawn)            # (one frame is too many only with late_frames 0: the sentence does not call that "a fault of that length")
                why = 'it names %d frame%s, more than a late round renders again (late_frames %d)%s' % (
                    n, '' if n == 1 else 's', st['frames'], ': a fault of that length is not one of single frames' if n > 1 else '')
                if st['fix']:                        # with `late_fix`, what is longer than a late round renders again has a class of its own: the shot's
                    klass = 'length'                 # author can be asked (FIXABLE), for one frame too. Without the key the class is the one of the stage without rounds of kind (b)
            elif _span(f) & same6:
                why, klass = 'stage 6b-qc rendered it again and the same picture came back: the fault is in the scene, and no station after the farm can change the scene', 'same picture'
            elif _span(f) & other6:                   # (the finding is one of the check that read the exchanged frames: it is still found)
                why = 'stage 6b-qc rendered it again, another picture came back and the check still finds it: one more render does not cure it'
                if st['fix']:                        # (with `late_fix`: a class of its own, FIXABLE)
                    klass = 'still'
            if why:
                held[f['id']] = (f, klass, why)
            else:
                out.append(f)
        return out, held

    def _readers(self, until):
        """Tasks that read the farm's frames and have not ended (the measure of motion is handed out before stage
        6b-qc): a round waits for them, at most until `until`. Returns the names it waited for and did not get."""
        late = []
        for p in sorted((self.RUN / 'tasks').glob('*.json')):
            t = _read(p) or {}
            if not any(str(x).split(':')[0].startswith(str(self.FARM)) for x in t.get('ro') or []):
                continue
            if qcact.wait_done(p.stem, until) is None:
                late.append(p.stem)
        return late

    def _fits(self, group, plan, farm, st, used, gpu_h, waited):
        """Why this round is not started, or None."""
        if waited:
            return 'a task that reads the farm\'s frames had not ended after late_wait_min (%s): the frames are not exchanged under a reader' % ', '.join(waited)
        if used['rounds'] >= st['rounds']:
            return 'the budget of late rounds is used (late_rounds %d)' % st['rounds']
        fids, sid = round_frames(group, plan), group[0]['shot']
        n = len(fids)
        bare = [f for f in fids if not all((self.FARM / 'out' / ('%04d.%s' % (f, x))).is_file() for x in ('json', 'png'))]
        if bare:
            return 'the farm holds no picture of frames %s: there is nothing to set aside, to compare with or to put back' % bare
        per = float((farm.get('render_s_by_shot') or {}).get(sid) or plan['groups'][group[0]['farm'][0] // 1000 - 1].get('expect_s') or 0)
        need_h, need_min = n * per / 3600, n * per / 60 + 1
        if used['gpu_h'] + need_h > gpu_h + 1e-9:
            return 'the round needs about %.4g GPU hours and %.4g are left (late_gpu_h)' % (need_h, max(0.0, gpu_h - used['gpu_h']))
        if used['min'] + need_min > st['minutes']:
            return 'the round needs about %.1f minutes and %.1f are left (late_min)' % (need_min, max(0.0, st['minutes'] - used['min']))
        if os.stat(self.FARM).st_dev != os.stat(self.RUN).st_dev:
            return 'the farm and the run are not on one file system: a rename cannot set the frames aside'
        if not (self.FARM / 'closed').is_file():
            return 'the farm is not closed'
        return None

    def _fits_b(self, sid, rows, plan, farm, st, used, gpu_h, waited, fx):
        """Why a round of kind (b) is not started for this shot: (class, reason), or None. `bounds`: the budget does
        not hold it; `no reach`: this scene or this shot has nothing such a round could call."""
        if waited:
            return 'bounds', 'a task that reads the farm\'s frames had not ended after late_wait_min (%s): the frames are not exchanged under a reader' % ', '.join(waited)
        if used['rounds'] >= st['rounds']:
            return 'bounds', 'the budget of late rounds is used (late_rounds %d)' % st['rounds']
        g = [g for g in plan['groups'] if g['sid'] == sid][0]
        row = (fx.get('shots') or {}).get(sid) or {}
        if self.CFG.get('mode') == 'solo' or self.REVISE.on() or not row.get('version') or g.get('adopted'):
            return 'no reach', 'the scene has no fix stage whose author could be asked for this shot'
        if row.get('look'):
            return 'no reach', 'the shot goes on with a finish of stage 5b-look (%s); a new version would need that finish made again, which a late round does not do' % row['look']
        if row.get('reopen'):
            return 'no reach', 'the shot was locked again on reopened data; a fix on top of that is not made by a late round'
        n = len(g.get('pick') or range(int(g['frames'])))
        per = float((farm.get('render_s_by_shot') or {}).get(sid) or g.get('expect_s') or 0)
        workers = max(1, sum(1 for p in (self.FARM / 'workers').glob('*.hb') if lib.fresh(p, time.time())))
        need_h = n * per / 3600
        need_min = sum(float(self.CFG.get(x) or 0) for x in ('fix_min', 'lock_min', 'judge_min')) + n * per / 60 / workers + 1
        if used['gpu_h'] + need_h > gpu_h + 1e-9:
            return 'bounds', 'the round needs about %.4g GPU hours for the %d frames of the shot and %.4g are left (late_gpu_h)' % (need_h, n, max(0.0, gpu_h - used['gpu_h']))
        if used['min'] + need_min > st['minutes']:
            return 'bounds', 'the round needs about %.1f minutes (the author, the lock, the vote, %d frames on %d workers) and %.1f are left (late_min)' % (
                need_min, n, workers, max(0.0, st['minutes'] - used['min']))
        if os.stat(self.FARM).st_dev != os.stat(self.RUN).st_dev:
            return 'no reach', 'the farm and the run are not on one file system: a rename cannot set the frames aside'
        if not (self.FARM / 'closed').is_file():
            return 'no reach', 'the farm is not closed'
        return None

    def _plan_b(self, k, sid, rows, plan, st, used, fx, blind=(), seen=None):
        """The journal of a round of kind (b) for one shot, with the review its author gets. blind: the ids of the
        findings whose one frame no render has come back of (not_tried): of those the review does not say where the
        cause is. seen: what stage 6b-qc's own render of such a frame gave (seen6); the words are review_words'."""
        gi = [g['sid'] for g in plan['groups']].index(sid)
        g, row = plan['groups'][gi], fx['shots'][sid]
        fids = [(gi + 1) * 1000 + f for f in (g.get('pick') or range(1, int(g['frames']) + 1))]
        folder = self.home() / ('r%d' % k)
        folder.mkdir(parents=True, exist_ok=True)
        numbers = [1 + int(self.CFG.get('closure_rounds', 1) or 0), int(row.get('fix_round') or 0)]
        numbers += [int(p.stem[5:]) for p in (self.RUN / 'closure' / sid).glob('round*.json') if p.stem[5:].isdigit()]
        numbers += [int(p.name[len(sid) + 3:]) for p in (self.RUN / 's').glob(sid + 'fix*') if p.name[len(sid) + 3:].isdigit()]
        rnd = max(numbers) + 1                       # a number no round of the fix stage has or could have
        tried, where = review_words(rows, blind, seen)
        text = ('# Review of shot %s after the full render (round %d)\n\nThe whole shot was rendered and the quality check of the finished frames found:\n\n%s\n\n'
                'What was tried without you: %s\n\n%s To address in this fix: remove the cause of each finding above and '
                'change nothing else. Then the whole shot is rendered again and the same check is made again on the new frames. Your version is kept only if '
                'the check no longer finds these and finds nothing new; otherwise the film is cut from the frames it had.\n'
                % (sid, rnd, '\n'.join('- %s' % qcsort.sentence(t) for t, _ in rows), tried, where))
        began = time.time()
        j = dict(k=k, kind='b', state='planned', findings=[t['id'] for t, _ in rows], ledger=[ledger_id(t) for t, _ in rows], shot=sid, frames=fids,
                 targets=[{x: t.get(x) for x in ('id', 'kind', 'shot', 'farm', 'shot_frames')} for t, _ in rows],
                 began=began, deadline=began + 60 * max(0.0, st['minutes'] - used['min']), check='qc_late%d' % k, before=str(folder / 'before'),
                 author='%sfix%d' % (sid, rnd), base=row['version'], round=rnd, review=text, row_before=row, group_before=g,
                 also_6b_qc=[f for f in fids if (self.FARM / 'qc-before' / ('%04d.png' % f)).exists()], readers=self._read_earlier())
        self.log('late round %d: %s: the author of shot %s is asked (%s on %s); then the %d frames of the shot are rendered again'
                 % (k, ', '.join(j['ledger']), sid, j['author'], j['base'], len(fids)))
        return self.note(folder, j)

    def _author(self, k, folder, j, fx):
        """Kind (b), first half: the fix stage's own round for this one shot (closure.Closure.again: the author's
        session with the round's review, the lock, the rule checks, the blind vote). Nothing of the farm is touched."""
        import closure
        sid = j['shot']
        if not closure.spend(self.RUN, self.CFG, j['author']):
            return self.note(folder, j, state='decided', verdict=NONE, **{'class': 'bounds'}, checks=[],
                             reason='the scene has no author session left (closure_sessions %d)' % int(self.CFG.get('closure_sessions', 2)))
        shot = [s for s in _read(self.HAND / 'contracts.json')['shots'] if s['id'] == sid][0]
        win = ((_read(self.RUN / 'stage' / '4-shots.json') or {}).get('shots') or {}).get(sid, {}).get('winner')
        res = dict(shots={sid: json.loads(json.dumps(j['row_before']))})
        self.CLOSURE.again(j['round'], [(shot, dict(name=j['author'], base=j['base'], text=j['review']))], res, {sid: self.locked(win, sid)})
        row = res['shots'][sid]
        said = ([r for r in row.get('closure_rounds') or [] if r.get('version') == j['author']] or [{}])[-1].get('result') or 'the round was not made'
        if row.get('version') != j['author']:
            return self.note(folder, j, state='decided', verdict=NONE, **{'class': 'no fix'}, checks=[dict(name='the fix stage\'s round', result=said)],
                             reason='the author was asked (%s) and the version was not taken: %s' % (j['author'], said))
        return self.note(folder, j, state='authored', row_after=row, checks=[dict(name='the fix stage\'s round', result=said)])

    def _trial_b(self, k, folder, j, plan, fx):
        """Kind (b), second half begins: the version the vote took becomes the shot's group of the farm's plan, inside
        the round's manifest; every file of the shot's frames is set aside."""
        import ahead
        farm, sid = self.FARM, j['shot']
        if not j.get('group'):
            shots = _read(self.HAND / 'contracts.json')['shots']
            view = self.fx(fx)
            view = dict(view, shots=dict(view['shots'], **{sid: j['row_after']}))
            gi = [g['sid'] for g in plan['groups']].index(sid)
            names = dict(CFG=self.CFG, REVISE=self.REVISE, Refused=self.Refused, take=self.take, picks=self.picks)
            group = ahead.groups_for(names, shots, view, self.farm_inputs(shots, view))[gi]      # the scheduler's own gates and its own group
            if [group.get(x) for x in ('sid', 'frames', 'length', 'pick')] != [j['group_before'].get(x) for x in ('sid', 'frames', 'length', 'pick')]:
                raise RuntimeError('late round %d: the new version of %s has other frames than the farm rendered' % (k, sid))
            j = self.note(folder, j, group=group)
        man = _read(folder / 'manifest.json')
        if man is None:
            man = manifest(farm, j['frames'], state=STATE_B)
            write_manifest(farm, folder, man)
        set_aside(farm, folder, man)
        return self.note(folder, j, state='set aside', files=len(man['files']), bytes=man['bytes'], manifest_sha256=_sha(folder / 'manifest.json'))

    def _plan(self, k, group, plan, farm, st, used):
        fids = round_frames(group, plan)
        folder = self.home() / ('r%d' % k)
        folder.mkdir(parents=True, exist_ok=True)
        began = time.time()
        j = dict(k=k, kind='a', state='planned', findings=[t['id'] for t in group], ledger=[ledger_id(t) for t in group], shot=group[0]['shot'], frames=fids,
                 targets=[{x: t.get(x) for x in ('id', 'kind', 'shot', 'farm', 'shot_frames')} for t in group],
                 began=began, deadline=began + 60 * max(0.0, st['minutes'] - used['min']), check='qc_late%d' % k, before=str(folder / 'before'),
                 also_6b_qc=[f for f in fids if (self.FARM / 'qc-before' / ('%04d.png' % f)).exists()], readers=self._read_earlier())
        self.log('late round %d: %s, frames %s of shot %s are rendered again by the farm' % (k, ', '.join(j['ledger']), fids, j['shot']))
        return self.note(folder, j)

    # ---- one round, from whatever state its journal has
    def _round(self, k, folder, j, before, plan, moments, qst, fx=None):
        farm = self.FARM
        if j.get('kind') == 'b':
            if j['state'] in ('planned', 'authored') and fx is None:
                raise self.Refused('late round %d asks the author of shot %s and was not given the scene\'s shot records' % (k, j['shot']))
            if j['state'] == 'planned':
                j = self._author(k, folder, j, fx)
            if j['state'] == 'authored':
                j = self._trial_b(k, folder, j, plan, fx)
            if j['state'] == 'decided' and j['verdict'] == NONE:
                j = self.note(folder, j, state='closed', minutes=round((time.time() - j['began']) / 60, 2), gpu_h=0.0)
                self.log('late round %d: %s (%s)' % (k, j['verdict'], j['reason']))
            if j['state'] == 'closed':
                return j
            plan = dict(plan, groups=[j['group'] if g['sid'] == j['shot'] else g for g in plan['groups']])
        if j['state'] == 'planned':
            man = _read(folder / 'manifest.json')
            if man is None:
                man = manifest(farm, j['frames'])
                write_manifest(farm, folder, man)
            set_aside(farm, folder, man)
            j = self.note(folder, j, state='set aside', files=len(man['files']), bytes=man['bytes'], manifest_sha256=_sha(folder / 'manifest.json'))
        man = _read(folder / 'manifest.json')
        if j['state'] == 'set aside':
            if j.get('kind') == 'b':                    # the workers read the plan when they start: the new version is in it before the farm opens
                _publish(farm / 'plan.json', plan)
            (farm / 'closed').unlink(missing_ok=True)   # the farm is open again: its workers take what is queued
            self._chunks(k, folder, j, plan)
            # how long the frames are waited for: late_render_min, or three times the forecast of their render when that is longer; never past the round's own time
            g = plan['groups'][j['frames'][0] // 1000 - 1]
            workers = max(1, sum(1 for p in (farm / 'workers').glob('*.hb') if lib.fresh(p, time.time())))
            forecast = len(j['frames']) * float(g.get('expect_s') or 0) / workers
            j = self.note(folder, j, state='rendering', render_until=min(j['deadline'], time.time() + max(settings(self.CFG)['render'], 3 * forecast)))
        if j['state'] == 'rendering':
            got = self._wait(k, folder, j)
            self._close(k, folder, j, man)
            j = self.note(folder, j, state='verifying', rendered=got)
        if j['state'] == 'verifying':
            j = self.note(folder, j, state='decided', **self._verify(k, folder, j, man, before, plan, moments, qst))
        if j['state'] == 'decided':
            if j['verdict'] == KEPT:
                restore_state(farm, folder, man, names=('closed',))
                kept = [dict(part=p, name=n, sha256=_sha(farm / p / n)) for p, n, _ in files_of(farm, j['frames'])]
            else:
                put_back(farm, folder, man)
                bad = differences(farm, man)
                if bad:
                    raise RuntimeError('late round %d: the earlier frames are NOT back as they were: %s' % (k, '; '.join(bad[:8])))
                kept = None
            self.farm_evidence(_read(farm / 'plan.json')['groups'])      # the plan of this moment: the new version after a keep, the earlier one after a put back
            at = farm if j['verdict'] == KEPT else folder / 'trial'
            spent = sum(float((_read(at / 'plain' / ('%04d.json' % f)) or _read(at / 'out' / ('%04d.json' % f)) or {}).get('render_s') or 0) for f in j['frames'])
            j = self.note(folder, j, state='closed', kept=kept, minutes=round((time.time() - j['began']) / 60, 2), gpu_h=round(spent / 3600, 4))
            self.log('late round %d: %s (%s)' % (k, j['verdict'], j['reason']))
        return j

    def _chunks(self, k, folder, j, plan):
        """One chunk for every run of neighbouring frames, under names no chunk of the farm has; written once."""
        farm, gi = self.FARM, j['frames'][0] // 1000 - 1
        g = plan['groups'][gi]
        sizes = [len((_read(p) or {}).get('frames') or []) for p in sorted((farm / 'done').glob('g%02d_c*.json' % gi))[:8]]
        per = max(sizes) if any(sizes) else 4            # as many frames a chunk as the farm gave this shot
        runs = []
        for fid in j['frames']:
            if runs and fid == runs[-1][-1] + 1 and len(runs[-1]) < per:
                runs[-1].append(fid)
            else:
                runs.append([fid])
        names = []
        for i, ids in enumerate(runs):
            name = fq.chunk_name(gi, int(plan.get('chunks') or 0) + 1000 * k + i, float(g.get('expect_s') or 0) * len(ids))
            names.append(name)
            there = any((farm / d / name).exists() for d in ('todo', 'done')) or any(x.split('@')[0] == name for x in os.listdir(farm / 'claimed'))
            if not there:
                lib.write_json(farm / 'todo' / name, dict(frames=ids, group=[gi, g['sid']]))
        self.note(folder, j, chunks=names)

    def _wait(self, k, folder, j):
        """Until every frame of the round has its receipt in farm/out again, or the round's time has ended."""
        farm, last = self.FARM, 0.0
        queue = fq.Queue(farm, 'sched')
        while True:
            self.SOUND.step()
            got = [f for f in j['frames'] if (farm / 'out' / ('%04d.json' % f)).exists() or (farm / 'plain' / ('%04d.json' % f)).exists()]
            now = time.time()
            if len(got) == len(j['frames']) or now > j.get('render_until', j['deadline']):
                return got
            if now - last > 60:
                last = now
                alive = sum(1 for p in (farm / 'workers').glob('*.hb') if lib.fresh(p, now))
                self.log('late round %d: %d/%d frames, %d workers' % (k, len(got), len(j['frames']), alive))
                if not alive:
                    try:
                        queue.requeue_dead()
                    except OSError:
                        pass
            time.sleep(2)

    def _close(self, k, folder, j, man):
        """The farm is closed again as it was, and no chunk of the round is left where a worker could take it."""
        farm = self.FARM
        restore_state(farm, folder, man, names=('closed',))
        queue, until = fq.Queue(farm, 'sched'), time.time() + CLAIM_WAIT
        while True:
            for name in j.get('chunks') or []:
                if (farm / 'todo' / name).exists():
                    (folder / 'chunks').mkdir(exist_ok=True)
                    step(folder, 'chunk back', name=name)
                    os.rename(farm / 'todo' / name, folder / 'chunks' / name)
            held = [x for x in os.listdir(farm / 'claimed') if x.split('@')[0] in (j.get('chunks') or [])]
            if not held or time.time() > until:
                if held:
                    self.log('late round %d: a worker still holds %s; the round goes on, and the frames are checked again before the film' % (k, held))
                return
            try:
                queue.requeue_dead()
            except OSError:
                pass
            time.sleep(3)

    def _verify(self, k, folder, j, man, before, plan, moments, qst):
        """What the round found: {verdict, class, reason, same, checks, after}."""
        farm, checks, b = self.FARM, list(j.get('checks') or []), j.get('kind') == 'b'
        missing = [f for f in j['frames'] if f not in (j.get('rendered') or [])]
        if missing:
            return dict(verdict=BACK, **{'class': 'bounds'}, checks=checks,
                        reason='frames %s had not come back from the farm when the round stopped waiting for them (late_render_min, late_min)' % missing)
        look = lookfarm.recover_swap(farm) if (farm / 'look.json').is_file() else {}
        if look.get('state') == 'applied':             # the film's look on the new frames, by the look's own pass for frames that come after it
            lookfarm.more(self.RUN, farm, self.CFG, [self.RX, self.RY], task=self.code_task, wait=self.wait, log=self.log)
            now = _read(farm / 'look.json') or {}
            short = [f for f in j['frames'] if (_read(farm / 'out' / ('%04d.json' % f)) or {}).get('look_id') != now.get('look_id')]
            checks.append(dict(name='the look\'s pass', result='failed' if short else 'ok'))
            if short:
                return dict(verdict=BACK, **{'class': 'unverified'}, checks=checks, reason='the look\'s pass did not finish frames %s' % short)
        same = {}
        for f in j['frames']:
            name = '%04d' % f
            same[name] = compare(farm / 'out' / (name + '.png'), folder / 'before' / 'out' / (name + '.png'), _read(farm / 'out' / (name + '.json')) or {},
                                 _read(folder / 'before' / 'out' / (name + '.json')) or {}, lib.FF)
        broken = sorted(n for n, x in same.items() if x.get('error'))
        err = same[broken[0]]['error'] if broken else None
        whole = all(x['same'] for x in same.values())
        if b:                                           # a whole shot: the record says how many frames are another picture, not each one's numbers
            same = dict(frames=len(same), same=sum(1 for x in same.values() if x['same']), **({'error': {n: same[n]['error'] for n in broken[:8]}} if broken else {}))
        if broken:                                     # nobody can say what came back: that is not "another picture"
            return dict(verdict=BACK, **{'class': 'unverified'}, checks=checks, same=same,
                        reason='frames %s could not be compared with their earlier picture (%s)' % (', '.join(broken[:8]), err))
        if whole:
            return dict(verdict=BACK, **{'class': 'same picture'}, checks=checks, same=same,
                        reason='every frame of the author\'s version came back the same picture as before: the version changes nothing that is seen' if b else
                        'every frame came back the same picture: the render is not the cause, the fault is in the scene')
        try:
            self.farm_evidence(plan['groups'])
            checks.append(dict(name='the farm\'s evidence', result='ok'))
        except (ValueError, OSError, KeyError, TypeError) as e:
            checks.append(dict(name='the farm\'s evidence', result='failed'))
            return dict(verdict=BACK, **{'class': 'unverified'}, checks=checks, same=same, reason='the farm\'s check of its frames refused the new ones: %s' % repr(e)[:200])
        tmp = dict(left=[])
        wait = max(0.0, min(qst['wait'], j['deadline'] - time.time()))
        after = self.QCACT.report(j['check'], dict(qst, wait=wait), tmp, plan, second=True)
        if after is None:
            checks.append(dict(name=j['check'], result='no report'))
            return dict(verdict=BACK, **{'class': 'unverified'}, checks=checks, same=same,
                        reason='the check of the new frames did not come: %s' % '; '.join('%s: %s' % (x.get('what'), x.get('why')) for x in tmp['left']))
        self.QCACT.sort(after, moments, qst['margin'])
        res = judge(before, after, j['targets'])
        new = ['%s (%s)' % (qcsort.sentence(f), place(f, j['frames'], plan_frames(plan))) for f in res['new']]
        lid = {id(f): i for i, f in named(after).items()}
        changed = [dict(id=f.get('id'), ledger=lid.get(id(f)) or ledger_id(f), kind=f.get('kind'), shot=f.get('shot'), frames=f.get('shot_frames'), verdict=f.get('verdict'),
                        before=was, after=record(f), place=place(f, j['frames'], plan_frames(plan))) for f, was in res['changed']]      # found before, and not as the check records it now
        checks.append(dict(name=j['check'], result='cured' if res['cured'] and not res['new'] else 'not cured' if not res['cured'] else 'worse',
                           still=res['still'], new=new, changed=changed))
        keep = dict(checks=checks, same=same, after=after)
        if not res['cured']:
            return dict(keep, verdict=BACK, **{'class': 'still'}, reason='another picture came back and the same check still finds it (%s)' % ', '.join(map(str, res['still'])))
        if new:                                        # wherever it lies: on the frames made again, beside them or far from them
            return dict(keep, verdict=BACK, **{'class': 'worse'},
                        reason='after the round the same check finds what it did not find before and no planned moment explains (%d): %s' % (len(new), '; '.join(new)))
        return dict(keep, verdict=KEPT, **{'class': 'cured'}, read_earlier=j['readers'] if 'readers' in j else self._read_earlier(),
                    reason='another picture came back; the same check (%s) finds nothing of this kind on these frames, and nothing anywhere on the farm\'s frames '
                           'that it did not find before and that no planned moment explains%s' % (j['check'], '' if not changed else
                           '. %d finding(s) it found before it records differently now (another measure or place): named in the check\'s row, `changed`' % len(changed)))

    def _read_earlier(self):
        """What the evidence of a kept round does not hold: the tasks that were handed the farm's frames to read
        before the round (the list is taken when the round is planned, before anything moves) and are not made
        again. The round makes again the check that found the finding (the quality check of the farm's frames), and
        no other; after a keep these names go into the stage record, the ledger and the delivery, so that a keep
        never stands for a check that did not see the new frames."""
        own = ('qc_scene', qcact.TASK2, qcact.AGAIN)
        return sorted(p.stem for p in (self.RUN / 'tasks').glob('*.json') if p.stem not in own and not p.stem.startswith('qc_late')
                      and any(str(x).split(':')[0].startswith(str(self.FARM)) for x in (_read(p) or {}).get('ro') or []))

    def _said(self, rec, seats):
        """Into the stage record: the seats of stage 6b-qc that read the earlier picture and what became of what
        they explained (`read_earlier.seats`, `read_earlier.asked_again`), and the findings among it that are
        left, which are counted like every other left finding (their ids are the ledger's already)."""
        if not seats:
            return
        made = made_again(rec['rounds'])
        rec['left'] += seats['left']
        rec['read_earlier'] = dict(rec.get('read_earlier') or dict(rounds=sorted(set(made.values())), frames=sorted(made), tasks=[]),
                                   seats=seats['seats'], asked_again=seats['asked'])

    def _seats(self, first, after, rounds, qc, plan, moments, qst):
        """After a keep: what the judge seats of stage 6b-qc explained on a picture the film no longer shows, or
        of a finding the check records otherwise since (see seats_earlier), read on the frames as they now stand. first, after: the findings of the stage's check
        before any round and of the check after the last kept round, each sorted by the rules. A finding the
        check finds again is put to a new seat by qcact.seat() itself: the stage's own question and words, copies
        of the frames as they stand, the stage's own bounds (`qc_judge` seats in the run, `judge_min`), no word of
        the earlier answer. The rounds are closed before this: no answer here changes a verdict.
        Returns None when no explanation rests on a frame that was made again or on a record a kept round changed, else {seats: the rows for the
        record, asked: the tally of qcact.seat(), left: the rows of the findings that are left, items: what the
        ledger gets}."""
        made, kept = made_again(rounds), [r for r in rounds if r.get('verdict') == KEPT]
        if not made:                                  # no keep: the frames are the ones stage 6b-qc and its seats read; nothing is asked, nothing is said
            return None
        held = {x.get('id'): x for x in (_read(self.RUN / 'findings.json') or {}).get('items') or [] if isinstance(x, dict)}
        seats = seats_earlier(first, held, made, self.RUN / 's', changes(rounds))
        if not seats:
            return None
        k, check, task0 = kept[-1]['k'], kept[-1]['check'], qc.get('report_task') or 'qc_scene'
        cmds = [(_read(self.RUN / 'tasks' / (n + '.json')) or {}).get('cmd') for n in (task0, check)]
        same = bool(cmds[0]) and cmds[0] == cmds[1]   # the limits of the check are in its command line (qcheck.command)
        now, ruled = named(after), {ledger_id(f): f for f in after or [] if f.get('verdict') == 'explained'}
        found = {x['id']: json.loads(json.dumps(now[x['id']])) for s in seats for x in s['findings'] if x['id'] in now}      # copies: the round's record stays as it is
        tally = {}
        if found:
            folder = self.home() / ('r%d' % k) / 'seat'
            folder.mkdir(parents=True, exist_ok=True)
            shots = (_read(self.HAND / 'contracts.json') or {}).get('shots') or []
            qcact.seat(list(found.values()), shots, moments, dict(qst, judge_min=self.CFG['judge_min'], standard=self.CFG.get('closure_standard', 'off') != 'off'), tally, 'l%d' % k, folder, self.log)
        version = {g['sid']: g.get('version') or 'farm' for g in plan['groups']}
        base, left, items = named(first), [], []
        for s in seats:
            for x in s['findings']:
                f, was = found.get(x['id']), held.get(x['id']) or {}
                w = seat_word(s, x, f, None if f else ruled.get(x['id']), k, check, task0, same)
                row = dict(left_row(f or base[x['id']], w['class'], w['why']), id=x['id'], **({'changed': x['changed']} if x.get('changed') else {})) if w['state'] == 'left' else None
                why = '%s; the finding: %s' % (row['why'], row['finding']) if row else w['why']      # (a left finding's item carries its own state, as every item this stage leaves)
                it = qcact.item('qc', f or base[x['id']], was.get('level') or 'report', w['state'], w['by'], why, version.get(base[x['id']].get('shot'), 'farm'), 'farm_')
                items.append(dict(it, id=x['id'], key=x['id'].split(':', 2)[2]))
                if row:
                    left.append(row)
                x.update({a: w[a] for a in ('state', 'by', 'verdict', 'not_asked', 'why') if a in w}, found=f is not None,
                         **({'asked': f['seat']['name']} if f and (f.get('seat') or {}).get('name') else {}))
                self.log('late round %d: %s, which %s had explained before the round: %s by %s (%s)' % (k, x['id'], s['seat'], w['state'], w['by'], w['verdict']))
        return dict(seats=seats, asked=dict(check=check, limits='the command of %s' % task0 if same else 'not the command of %s' % task0, **(tally.get('judge') or {})),
                    left=left, items=items)

    def _crops(self, left, now, mine=()):
        """After a keep, for a finding that got no round, that nobody has settled, and whose picture of its place
        (the crop a seat of the closure is shown, `pictures`) was cut before a kept round made again a frame of its
        span: the picture is not offered as it is. Where the check after the round finds the finding again, the
        crop is cut again by qcact.crops() itself from the frames as they stand, into RUN/late/r<k>/crops/ (the
        earlier file is not touched); where it does not, no picture is offered. The row gets `crop` = {round,
        earlier, now, offered}, which remark() writes into the item's field `late` with the item's `pictures`.
        Nothing is settled here. left: rows after reread(); now: the findings of the check after the last kept
        round, named as the ledger names them; mine: the plain ids of the findings that had a round or were
        refused one by the budget. Those the stage settles itself in this pass (_ledger: left, by `late`, and the
        reason says what the check read): nobody is asked about them, so no picture is cut for them and their
        rows say nothing of one."""
        held = {x.get('id'): x for x in (_read(self.RUN / 'findings.json') or {}).get('items') or [] if isinstance(x, dict)}
        for x, lid in zip(left, numbered([x['id'] for x in left])):
            it, read = held.get(lid) or {}, x.get('read')
            if not read or it.get('state') != 'open' or x['id'] in mine:
                continue
            k, was = read['round'], (it.get('late') or {}).get('crop') or {}
            if was.get('round') == k:                 # (a second pass of the stage: the item has this round's word already)
                x['crop'] = was
                continue
            if not it.get('pictures'):
                continue
            crop = dict(round=k, earlier=it['pictures'], now=None)
            if read['found']:
                f, note = json.loads(json.dumps(now[lid])), {}
                folder = self.home() / ('r%d' % k) / 'crops'
                folder.mkdir(parents=True, exist_ok=True)
                crop['now'] = qcact.crops([f], folder, lib.FF, rec=note, log=self.log).get(f.get('id'))
                if not crop['now']:
                    crop['why'] = (note.get('crops') or {}).get('why') or 'the picture could not be cut again'
            crop['offered'] = ('the picture cut after late round %d, from the frames as they stand' % k if crop['now'] else
                               'none: a seat that is asked about this item is shown the pictures of the shot alone. The earlier picture of its place was cut '
                               'before late round %d made frames %s of its span again%s' % (k, read['frames'], '' if read['found'] else ', and the check after that round no longer lists the finding'))
            x['crop'] = crop
            self.log('late round %d: %s: the picture of its place is %s' % (k, lid, 'cut again' if crop['now'] else 'not offered'))

    def _ledger(self, targets, done, rec, plan, seats=None, fixed=None):
        """What became of each finding that had a round of either kind (done: kind (a), fixed: kind (b)), or was refused
        one by the budget, goes into the ledger by the quality check's own writer; so does what became of a finding a
        seat of stage 6b-qc had explained on a picture a kept round exchanged (_seats). A finding that got no round
        is not settled here: its item gets this stage's word beside what became of it (remark). targets: the
        findings the stage settles itself (_stage: own)."""
        version = {g['sid']: g.get('version') or 'farm' for g in plan['groups']}
        why_left = dict(zip(numbered([x['id'] for x in rec['left']]), ['%s; the finding: %s' % (x['why'], x['finding']) for x in rec['left']]))
        items, mine = [], {ledger_id(t) for t in targets}
        for t, lid in zip(targets, numbered([ledger_id(t) for t in targets])):      # (the second of two findings of one kind at the same frames has its own row and reason)
            j, v = done.get(t['id']), version.get(t.get('shot'), 'farm')
            if not (j and j.get('verdict') == KEPT):
                j = (fixed or {}).get(t['id'])      # (a round of kind (b) it got after that)
            if j and j.get('verdict') == KEPT:
                more = '; not made again on the new frames (they read the earlier ones): %s' % ', '.join(j['read_earlier']) if j.get('read_earlier') else ''
                items.append(qcact.item('qc', t, 'address', 'repair', 'late', 'late round %d: %s%s' % (j['k'], j['reason'], more), v, 'farm_'))
            elif lid in why_left:
                items.append(qcact.item('qc', t, 'address', 'left', 'late', why_left[lid], v, 'farm_'))
        bad = qcact.ledger(self.RUN, items, self.log) if items else []
        if seats and seats['items']:
            bad += qcact.ledger(self.RUN, seats['items'], self.log)
        bad += remark(self.RUN, [x for x in rec['left'] if x['id'] not in mine], self.log)
        if bad:
            rec['ledger'] = bad
