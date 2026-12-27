# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Is a film of the pictures that stood there when its scene reached the proof's hand-out (filmwork/masterframes.py
record_pictures, held_pictures; config `master_frames`, off by default)? A proof is handed the names of the farm's
pictures; nothing of the base records a digest of what was handed. With the key the stage writes the digest of
every listed picture once, on the line directly before the hand-out (sched.py), and the scene's statement holds
each listed picture as it lies against that record. On the small scene of tests/more/master_frames.py (made here by
the same lines; one master, film_1080.mp4):

  the key        absent or off: nothing is read, no file. On: the record, {at, frames, list, pictures}
  the line       sched.py has it once, directly before proofrun.begin, after the look pass and stage 6b-qc
  written once   a scene started again finds the record and writes nothing, also where pictures were exchanged
                 in between (the stop between the record and the hand-out); with a hand-out and no record, or the
                 film stage ended and no record, none is made
  right films    the film as the stage left it: True, and the sentence says what the pictures were held against;
                 five pictures only touched (newer than the proof's list by their files' times, the same bytes):
                 True; the run copied without its times: True
  no record      a run with a proof and no record (made before the record was kept): no verdict, "nothing recorded
                 what was handed", the rows per shot the same, a line in the delivery; a record that cannot be
                 read, or does not name a listed picture: no verdict; a run without a proof and without a record:
                 as before (True, the statement says nothing of a hand-out)
  exchanged      five pictures exchanged after the record with their receipts written again and their files'
                 times set back, the film cut of the exchanged pictures: every master is the list to the bit,
                 every picture is as its receipt, no file is newer than the proof's list, and the statement is
                 False with the five frames named; the same in a run without a proof; with farm/look.json saying
                 the look was applied by hand after the record, or taken off (restore), the sentence says that,
                 its time, and when the proof's list was handed out against it; an order of the look BEFORE the
                 record is no such word
  after the cut  a picture exchanged after the film was cut, its receipt written again: False by the record
                 and by the master
  the limit      (printed, not asserted as right) pictures exchanged BEFORE the stage first reached the line: the
                 record is of the exchanged pictures. The record says the pictures as they stood when the stage
                 first reached that line, and no more.
  the record     is held against nothing (two limits, named and held as they are so that a change of either is
                 seen): in a run without a proof the record taken away after an exchange is made anew at the
                 restart, of the exchanged pictures: True; a record written again with the exchanged pictures'
                 digests: True, no line in the delivery. So a True says what it rests on: "the picture the run's
                 record names (film/masterframes_pictures.json, as it lies) ... itself held against nothing"; no
                 True says "recorded when the stage first reached".

Every encode names its number of threads (THREADS), as in tests/more/master_frames.py; what that file says of NOT
MADE holds here too.

    python master_frames_handed.py TREE        exit 0 = pass, 3 = NOT MADE      (numpy and the static ffmpeg; no Blender)
"""
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

import numpy as np

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401  (the modules in the group folders of the install are found from here on)
import lib  # noqa: E402
import master  # noqa: E402
import masterframes as mf  # noqa: E402
import masterpeak  # noqa: E402

FF = next((p for p in (str(Path.home() / 'bin/ffmpeg'), os.environ.get('SITE_FFMPEG') or '', str(getattr(lib, 'FF', '') or '')) if p and Path(p).is_file()), 'ffmpeg')
lib.FF = FF
W, H, N1, N2 = 320, 180, 30, 18
THREADS = 24            # of every encode here (the number x264 takes by itself in a job of 16 CPUs; a picture of 180 lines takes 6 of them)
N = N1 + N2


def png(path, rgb):
    """An 8-bit RGB picture as a PNG file."""
    raw = b''.join(b'\x00' + row.tobytes() for row in np.ascontiguousarray(rgb, np.uint8))

    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data) & 0xffffffff)
    Path(path).write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', rgb.shape[1], rgb.shape[0], 8, 2, 0, 0, 0))
                           + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))


rng = np.random.default_rng(5)
fy, fx = np.fft.fftfreq(H)[:, None], np.fft.fftfreq(W)[None, :]
F = [np.fft.fft2(rng.normal(size=(H, W))) * np.exp(-(fx ** 2 + fy ** 2) / (2 * 0.06 ** 2)) for _ in range(3)]
yy, xx = np.mgrid[0:H, 0:W]


def picture(k, look=0.0):
    """Frame k of the scene: a ground that travels 0.7 px a frame with a disc that crosses it; look: another
    version of the same frame (a little brighter in its lower half, as a pass over the farm's pictures leaves it)."""
    out = np.zeros((H, W, 3))
    for c in range(3):
        out[..., c] = np.real(np.fft.ifft2(F[c] * np.exp(-2j * np.pi * (fx * 0.7 * k + fy * 0.2 * k)))) * 900 + 110
    disc = (xx - (40 + 5.0 * k)) ** 2 + (yy - (60 + 1.5 * k)) ** 2 < 14 ** 2
    out[disc] = (230, 200, 60)
    out += look * (yy[..., None] / float(H)) * 12.0
    return np.clip(out, 0, 255).round().astype(np.uint8)


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


top = Path(tempfile.mkdtemp(prefix='master_frames_handed-'))
try:
    # can it be made here at all? One small encode by the stage's own function must name its threads in its stream
    (top / 'probe').mkdir()
    for i in range(1, 7):
        png(top / 'probe' / ('%06d.png' % i), np.full((H, W, 3), 40 * i, np.uint8))
    try:
        rec = master.encode(FF, top / 'probe' / '%06d.png', None, top / 'probe.mp4', 6, 20, threads=THREADS)
    except OSError as e:
        rec = dict(rc=1, error=repr(e))
    named = mf.encoder(top / 'probe.mp4').get('threads') if rec['rc'] == 0 else None
    if not named:
        print('master_frames_handed: NOT MADE: %s' % ('the ffmpeg at hand (%s) cannot make the stage\'s encode: %s' % (FF, str(rec.get('error'))[-200:]) if rec['rc'] else
                                               'the encoder of %s writes no settings into its stream: "to the bit" cannot be asked of it' % FF), flush=True)
        sys.exit(3)
    run = top / 'pool' / 'sceneA'
    for d in ('farm/out', 'farm/plain', 'film/seq', 'proof', 'hand'):
        (run / d).mkdir(parents=True)
    groups = [dict(sid='S1', frames=N1, length=N1, pick=None, sha256='a' * 64), dict(sid='S2', frames=N2, length=N2, pick=None, sha256='b' * 64, handle=1)]
    (run / 'farm' / 'plan.json').write_text(json.dumps(dict(groups=groups)))
    (run / 'config.json').write_text(json.dumps(dict(fades=True)))
    deal = dict(fps=24, resolution=[W, H], shots=[dict(id='S1', frames=N1), dict(id='S2', frames=N2, handle=1)])          # the contract the farm was planned from
    (run / 'hand' / 'contracts.json').write_text(json.dumps(deal))
    k, ids, moments = 0, [], []
    for gi, g in enumerate(groups):
        for f in range(1 - int(g.get('handle') or 0), g['frames'] + 1 + int(g.get('handle') or 0)):
            fid = (gi + 1) * 1000 + f
            t = k + (f - 1) + (100 if gi else 0)                  # the second shot is another moment of the same ground
            for folder, look in (('out', 0.0), ('plain', 1.0)):
                p = run / 'farm' / folder / ('%04d.png' % fid)
                png(p, picture(t, look))
                p.with_suffix('.json').write_text(json.dumps(dict(frame=fid, shot=g['sid'], f=f, sha256=digest(p))))
            if 1 <= f <= g['frames']:
                ids.append(fid)
                moments.append(t)
        k += g['frames']
    for i, fid in enumerate(ids, 1):                              # as sched.stage_film links and encodes them
        os.symlink(run / 'farm' / 'out' / ('%04d.png' % fid), run / 'film' / 'seq' / ('%06d.png' % i))
    fade = master.fades(N / 24.0)
    master.save_wav(run / 'film' / 'sound.wav', np.zeros((N * master.PER_FRAME, 2), np.float32))
    CFG = dict(master_frames=True)
    quiet = lambda *a: None  # noqa: E731
    record = run / 'film' / mf.HANDED
    names = ['farm/out/%04d.png' % i for i in ids]

    # ---------------------------------------------------------------- 1. the key, and the record as the stage writes it
    assert mf.record_pictures(run, dict()) is None and mf.record_pictures(run, dict(master_frames=False)) is None, 'the key is off and the record was made'
    assert not record.exists() and not list((run / 'film').glob('*.json')), 'the key is off and something was written'
    stood = mf.record_pictures(run, CFG, log=quiet)
    assert record.is_file(), 'the record of the pictures at the hand-out was not written'
    doc = json.loads(record.read_text())
    assert stood == doc and doc['frames'] == N and list(doc['pictures']) == names, (doc.get('frames'), list(doc.get('pictures') or {})[:3])
    assert all(doc['pictures'][n] == digest(run / n) for n in names), 'the record does not hold the digests of the pictures'
    assert doc['list'] == hashlib.sha256(json.dumps(names, separators=(',', ':')).encode()).hexdigest() and doc['list'] not in doc['pictures'].values(), doc['list']
    assert not list((run / 'film').glob('*.part')), 'a part of the record was left behind'
    # the line in the scheduler: once, directly before the proof's hand-out, after the look pass and stage 6b-qc, before the film stage
    import proofrun  # noqa: E402
    assert mf.PROOF_TASK == proofrun.TASK, (mf.PROOF_TASK, proofrun.TASK)
    lines = (tree / 'sched.py').read_text().split('\n')
    at = [i for i, line in enumerate(lines) if 'masterframes.record_pictures' in line]
    assert len(at) == 1 and lines[at[0]].strip().startswith('aside(masterframes.record_pictures, RUN, CFG, log=log)'), (
        'sched.py does not call the record once, behind the key alone', [lines[i].strip()[:80] for i in at])
    after = next(line.strip() for line in lines[at[0] + 1:] if line.strip() and not line.strip().startswith('#'))
    assert after.startswith('proofrun.begin('), ('the record is not made directly before the proof\'s hand-out', after[:80])
    where = {word: next((i for i, line in enumerate(lines) if line.strip().startswith(word)), None) for word in (
        'lookfarm.apply(RUN', 'read = QCACT.farm()', "stage('7-film'")}
    assert None not in where.values() and where['lookfarm.apply(RUN'] < where['read = QCACT.farm()'] < at[0] < where["stage('7-film'"], (where, at)
    print('the record: %d pictures by their names inside the run, each with its digest; sched.py makes it once, directly before the proof\'s hand-out' % N, flush=True)

    # ---------------------------------------------------------------- 2. the hand-out and the film, as the stage goes on
    made = master.encode(FF, run / 'film' / 'seq' / '%06d.png', run / 'film' / 'sound.wav', run / 'film' / 'film_1080.mp4', N, 20, fade=fade, width=1920, threads=THREADS)
    assert made['rc'] == 0, made
    spec = run / 'proof' / 'SPEC.json'
    journal = run / 'tasks' / 'proof_scene.json'

    def hand_out(at_run=run):
        """As drivers/proofrun.py begin() leaves a hand-out: the list with its mounts, and the task's journal."""
        (at_run / 'proof').mkdir(exist_ok=True)
        (at_run / 'proof' / 'SPEC.json').write_text(json.dumps(dict(
            mounts=[[str(at_run / 'farm' / 'out'), 'frames']],
            shots=[dict(id=g['sid'], pictures=dict(pattern='frames/%04d.png', offset=(gi + 1) * 1000, frames=list(range(1, g['frames'] + 1)))) for gi, g in enumerate(groups)])))
        (at_run / 'tasks').mkdir(exist_ok=True)
        (at_run / 'tasks' / 'proof_scene.json').write_text('{}')

    # the hand-out is the journal AND a list that names its mounts (the condition under which proofrun.begin keeps a list)
    assert mf.handed_out(run) is False
    (run / 'tasks').mkdir()
    journal.write_text('{}')
    assert mf.handed_out(run) is False, 'a journal without a list is taken for a hand-out'
    journal.unlink()
    spec.write_text(json.dumps(dict(mounts=[[str(run / 'farm' / 'out'), 'frames']], shots=[])))
    assert mf.handed_out(run) is False, 'a list without the task\'s journal is taken for a hand-out'
    journal.write_text('{}')
    spec.write_text(json.dumps(dict(shots=[])))
    assert mf.handed_out(run) is False, 'a list that names no mounts is taken for a hand-out'
    hand_out()
    assert mf.handed_out(run) is True
    # a scene started again: the record is there, it is read and nothing is written
    was = (record.read_bytes(), os.stat(record).st_mtime_ns)
    assert mf.record_pictures(run, CFG, log=quiet) == stood and (record.read_bytes(), os.stat(record).st_mtime_ns) == was, 'the record was written again at a restart'

    # ---------------------------------------------------------------- 3. right films
    rec = mf.scene(run, ff=FF, log=quiet)
    hd = rec['list'].get('handed') or {}
    assert rec['ok'] is True and rec['masters']['film_1080.mp4']['exact'] is True and rec['what'] is None, (rec['ok'], rec['says'])
    assert hd.get('record') is True and hd.get('same') == N and hd.get('differ') == [] and hd.get('not_recorded') == [] and hd.get('look') is None, hd
    # the True says what it rests on: the record as it lies (not "the picture recorded when the stage first reached the hand-out": the file is held against nothing)
    RESTS = 'every listed picture is the picture the run\'s record names (film/%s, as it lies; %d, each by its digest): the record is the stage\'s word of the pictures as they stood before %s, and it is itself held against nothing'
    assert RESTS % (mf.HANDED, N, 'the proof\'s hand-out') in rec['says'], rec['says']
    assert 'recorded when the stage first reached' not in rec['says'], ('a True claims the moment of the record, which nothing holds', rec['says'])
    assert 'the list has every picture the proof read (%d)' % N in rec['says'] and rec['list']['changed'] == 0 and rec['list']['proof'] is True, rec['says']
    assert [c['content'] for c in mf.carry(rec)] == [True, True] and all('why' not in c for c in mf.carry(rec)), mf.carry(rec)
    assert sorted(p.name for p in (run / 'film').glob('*.json')) == [mf.HANDED], 'the statement wrote into the run'
    print('the film as the stage left it: ok %s; %s' % (rec['ok'], rec['says'][:330]), flush=True)
    # five pictures only touched: newer than the proof's list by their files' times, and the same bytes. The same pictures
    touched = [run / 'farm' / 'out' / ('%04d.png' % (1000 + f)) for f in range(3, 8)]
    for p in touched:
        os.utime(p, (os.stat(spec).st_mtime + 60, os.stat(spec).st_mtime + 60))
    rect = mf.scene(run, ff=FF, log=quiet)
    assert rect['ok'] is True and rect['list']['changed'] == 5 and rect['list']['handed']['same'] == N and rect['list']['handed']['differ'] == [], (
        'pictures that were only touched are not held', rect['ok'], rect['list']['changed'], rect['list']['handed'], rect['says'])
    assert [(c['content'], c['changed']) for c in mf.carry(rect)] == [(True, 5), (True, 0)], mf.carry(rect)
    print('five pictures only touched (newer than the proof\'s list, the same bytes): ok %s, changed %d by the clock' % (rect['ok'], rect['list']['changed']), flush=True)
    # the run copied without its files' times (every file new, in the copy's own order): the same pictures under the same names
    copy = top / 'copied' / 'sceneA'
    shutil.copytree(run, copy, symlinks=True, copy_function=shutil.copyfile)
    recc = mf.scene(copy, ff=FF, log=quiet)
    assert recc['ok'] is True and recc['list']['handed']['same'] == N and recc['list']['seq_from'] == str(run), (recc['ok'], recc['list']['handed'], recc['says'])
    print('the run copied without its times: ok %s, changed %d by the clock' % (recc['ok'], recc['list']['changed']), flush=True)

    # ---------------------------------------------------------------- 4. no record
    # a run with a proof and no record (made before the record was kept, or the key set after the hand-out): nothing recorded what was handed
    (copy / 'film' / mf.HANDED).unlink()
    assert mf.handed_out(copy) is True and mf.record_pictures(copy, CFG, log=quiet) is None and not (copy / 'film' / mf.HANDED).exists(), (
        'a record was made after the proof\'s list was handed out')
    got = mf.after_film(copy, CFG, ff=FF, log=quiet)
    assert got['ok'] is None and got['masters']['film_1080.mp4']['ok'] is True and got['masters']['film_1080.mp4']['exact'] is True, (
        'a run with a proof and no record of what was handed reads %s' % got['ok'], got['says'])
    assert got['list']['handed'] == dict(record=False) and 'nothing recorded what was handed' in got['says'] and 'NOT SHOWN' in got['says'], got['says']
    assert 'every listed picture is the picture' not in got['says'] and 'record names' not in got['says'], got['says']
    assert got['what'] == 'nothing recorded which pictures the proof was handed: whether the film is of those pictures was not shown', got['what']
    assert [c['content'] for c in got['carry']] == [None, None] and all('nothing recorded which pictures the proof was handed' in c['why'] for c in got['carry']), got['carry']
    lack = json.loads((copy / 'film' / 'delivery.json').read_text())['lacks']['master frames']
    assert lack['what'] == got['what'] + mf.PICTURES_ONLY and 'nothing recorded what was handed' in lack['why'], lack
    print('a run with a proof and no record: ok %s; in the delivery: %s' % (got['ok'], lack['what']), flush=True)
    # ... no hand-out and the film stage ended: none is made either
    (copy / 'tasks' / 'proof_scene.json').unlink()
    (copy / 'stage').mkdir()
    (copy / 'stage' / '7-film.json').write_text('{}')
    assert mf.handed_out(copy) is False and mf.record_pictures(copy, CFG, log=quiet) is None and not (copy / 'film' / mf.HANDED).exists(), (
        'a record was made after the film stage had ended')
    # ... a record that cannot be read, or that has no time, is no record
    rows_c = mf.scene_list(copy)
    mf.receipts(rows_c)
    for text in ('not a record', json.dumps(dict(pictures=doc['pictures'])), json.dumps(dict(at=doc['at'], pictures=[1, 2]))):
        (copy / 'film' / mf.HANDED).write_text(text)
        assert mf.held_pictures(copy, rows_c) == dict(record=False), text[:40]
    # ... a record that does not name a listed picture is not the record of this list: no verdict
    less = dict(doc, pictures={n: d for n, d in doc['pictures'].items() if n != 'farm/out/1005.png'})
    (copy / 'film' / mf.HANDED).write_text(json.dumps(less))
    recn = mf.scene(copy, ff=FF, log=quiet)
    assert recn['ok'] is None and recn['list']['handed']['not_recorded'] == [['S1', 5]] and recn['list']['handed']['same'] == N - 1, (recn['ok'], recn['list']['handed'])
    assert 'does not name 1 of the %d listed pictures (shot S1 frame 5)' % N in recn['says'] and 'NOT SHOWN' in recn['says'], recn['says']
    assert [c['content'] for c in mf.carry(recn)] == [None, True] and 'does not name frame 5 of this shot' in mf.carry(recn)[0]['why'], mf.carry(recn)
    (copy / 'film' / mf.HANDED).unlink()
    # ... a run without a proof and without a record: as before (the statement says nothing of a hand-out)
    (copy / 'proof' / 'SPEC.json').rename(top / 'SPEC.copy')
    rec0 = mf.scene(copy, ff=FF, log=quiet)
    assert rec0['ok'] is True and rec0['list']['proof'] is False and rec0['list']['handed'] == dict(record=False), (rec0['ok'], rec0['list']['handed'], rec0['says'])
    assert 'hand-out' not in rec0['says'] and 'the run has no proof\'s list to hold the film\'s against' in rec0['says'], rec0['says']
    print('a record that does not name a listed picture: ok %s; no proof and no record: ok %s' % (recn['ok'], rec0['ok']), flush=True)

    # ---------------------------------------------------------------- 5. pictures exchanged after the record
    # The stop between the record and the hand-out, or any order after the hand-out: five pictures of the first shot exchanged for another
    # version, their receipts written again, their files' times set back to those of the pictures they took the place of; the scene started
    # again (the record is there: nothing is written), the film cut of the pictures as they lie. Every master is the list to the bit, every
    # picture is as its receipt, no file is newer than the proof's list: only the record says that these are not the pictures that stood there
    held = {}
    for f in range(7, 12):
        p = run / 'farm' / 'out' / ('%04d.png' % (1000 + f))
        held[p] = (p.read_bytes(), p.with_suffix('.json').read_text(), (os.stat(p).st_atime, os.stat(p).st_mtime))
        p.write_bytes((run / 'farm' / 'plain' / p.name).read_bytes())
        p.with_suffix('.json').write_text(json.dumps(dict(json.loads(held[p][1]), sha256=digest(p))))
        os.utime(p, (held[p][2][0], os.stat(spec).st_mtime - 60))
        os.utime(p.with_suffix('.json'), (held[p][2][0], os.stat(spec).st_mtime - 60))
    for p in touched:
        os.utime(p, (os.stat(spec).st_mtime - 60, os.stat(spec).st_mtime - 60))
    assert mf.record_pictures(run, CFG, log=quiet) == stood and (record.read_bytes(), os.stat(record).st_mtime_ns) == was, 'the record was written again at a restart'
    right = (run / 'film' / 'film_1080.mp4').read_bytes()
    made = master.encode(FF, run / 'film' / 'seq' / '%06d.png', run / 'film' / 'sound.wav', run / 'film' / 'film_1080.mp4', N, 20, fade=fade, width=1920, threads=THREADS)
    assert made['rc'] == 0, made
    recx = mf.scene(run, ff=FF, log=quiet)
    hd = recx['list'].get('handed') or {}
    m = recx['masters']['film_1080.mp4']
    assert m['ok'] is True and m['exact'] is True and recx['list']['not_as_receipt'] == 0 and recx['list']['changed'] == 0 and recx['list']['seq_is_list'] is True, (
        m['says'], recx['list']['not_as_receipt'], recx['list']['changed'])
    assert recx['ok'] is False, ('pictures exchanged after the record, their receipts written again and their times set back: the statement reads %s' % recx['ok'], recx['says'])
    assert hd.get('differ') == [['S1', f] for f in range(7, 12)] and hd.get('differ_n') == 5 and hd.get('same') == N - 5 and hd.get('look') is None, hd
    assert '5 of the %d listed pictures are not the pictures recorded when the stage first reached the proof\'s hand-out (film/%s' % (N, mf.HANDED) in recx['says'], recx['says']
    assert 'shot S1 frames 7 to 11' in recx['says'] and 'look.json' not in recx['says'] and 'to the bit' not in recx['says'].split(mf.SOUND_NOT_HELD)[0], recx['says']
    assert recx['what'] == 'pictures of the list are not those recorded at the proof\'s hand-out', recx['what']
    cx = mf.carry(recx)
    assert [c['content'] for c in cx] == [False, True] and 'frames 7 to 11 of this shot are not the pictures recorded' in cx[0]['why'] and 'why' not in cx[1], cx
    print('five pictures exchanged after the record (receipts written again, times set back, the film cut of them): ok %s; %s' % (recx['ok'], recx['says'][:260]), flush=True)
    # what farm/look.json says of an order after the record is said with it: the look applied by hand, and the look taken off
    look = run / 'farm' / 'look.json'
    rows_r = mf.scene_list(run)
    mf.receipts(rows_r)
    look.write_text(json.dumps(dict(state='applied', task='c_look_1', at=doc['at'] - 30)))               # the scheduler's own pass, before the record
    assert mf.held_pictures(run, rows_r)['look'] is None and mf.held_pictures(run, rows_r)['differ_n'] == 5, 'an order of the look before the record is said as one after it'
    look.write_text(json.dumps(dict(state='restored', restored=N, restored_at=doc['at'] - 30)))
    assert mf.held_pictures(run, rows_r)['look'] is None, 'a restore before the record is said as one after it'
    # an order between the record and the hand-out (the stop between the two): the proof's list carries a time AFTER it, and the sentence says that
    between = doc['at'] + (os.stat(spec).st_mtime - doc['at']) / 2.0
    assert doc['at'] < between < os.stat(spec).st_mtime, (doc['at'], between, os.stat(spec).st_mtime)
    look.write_text(json.dumps(dict(state='applied', task='by hand', at=between)))
    said = mf._as_handed(dict(recx['list'], handed=mf.held_pictures(run, rows_r)))[0]
    assert 'after that order: which pictures the proof was handed is not recorded' in said and 'before that order' not in said, said
    order = os.stat(spec).st_mtime + 600
    look.write_text(json.dumps(dict(state='applied', task='by hand', at=order, look_id='x')))
    recg = mf.after_film(run, CFG, ff=FF, log=quiet)
    assert recg['ok'] is False and recg['list']['handed']['look_kind'] == 'applied by hand' and recg['list']['handed']['differ_n'] == 5, (recg['ok'], recg['list']['handed'])
    assert 'shot S1 frames 7 to 11; farm/look.json says the look was applied by hand at ' in recg['says'] and ', after the record; the proof\'s list (proof/SPEC.json) carries the time ' in recg['says'], recg['says']
    assert 'before that order: the proof was handed the pictures as recorded, and the film is of the pictures as that order left them' in recg['says'], recg['says']
    assert recg['what'] == 'pictures of the list are not those recorded at the proof\'s hand-out (the look was applied by hand after it)', recg['what']
    assert 'farm/look.json says the look was applied by hand' in recg['carry'][0]['why'] and recg['carry'][0]['content'] is False, recg['carry'][0]
    lack = json.loads((run / 'film' / 'delivery.json').read_text())['lacks']['master frames']
    assert lack['what'] == recg['what'] + mf.PICTURES_ONLY and 'farm/look.json says the look was applied by hand' in lack['why'], lack
    (run / 'film' / 'masterframes.json').unlink()
    (run / 'film' / 'delivery.json').unlink()
    print('  with the look applied by hand after the record: %s' % recg['what'], flush=True)
    look.write_text(json.dumps(dict(state='restored', restored=5, restored_at=order)))
    recr = mf.scene(run, ff=FF, log=quiet)
    assert recr['ok'] is False and recr['list']['handed']['look_kind'] == 'taken off', (recr['ok'], recr['list']['handed'])
    assert 'farm/look.json says the look was taken off and the farm\'s own pictures were put back (restore, 5 of them) at ' in recr['says'] and 'before that order' in recr['says'], recr['says']
    assert recr['what'] == 'pictures of the list are not those recorded at the proof\'s hand-out (the look was taken off after it)', recr['what']
    print('  with the look taken off after the record: %s' % recr['what'], flush=True)
    look.unlink()
    # the same in a run without a proof: the pictures are not those that stood there before the film
    spec.rename(top / 'SPEC.run')
    recp = mf.scene(run, ff=FF, log=quiet)
    (top / 'SPEC.run').rename(spec)
    assert recp['ok'] is False and recp['list']['proof'] is False and recp['list']['handed']['differ_n'] == 5 and 'shot S1 frames 7 to 11' in recp['says'], (recp['ok'], recp['says'])
    assert recp['what'] == 'pictures of the list are not those recorded at the line before the film' and 'this run has none' in recp['says'], (recp['what'], recp['says'])
    print('  the same in a run without a proof: ok %s' % recp['ok'], flush=True)

    # ---------------------------------------------------------------- 6. the limit, printed: exchanged BEFORE the stage first reached the line
    # A stop anywhere before the line, the same exchange, a restart: the record is then first made of the exchanged pictures, and the hand-out
    # is of the same. The record says the pictures as they stood when the stage first reached that line, and no more. Nothing is asserted of
    # the statement's word here: it is printed
    record.unlink()
    journal.unlink()
    late = mf.record_pictures(run, CFG, log=quiet)
    assert late is not None and all(late['pictures'][n] == digest(run / n) for n in names) and late['pictures'] != stood['pictures'], 'the record is not of the pictures as they stand'
    journal.write_text('{}')
    recl = mf.scene(run, ff=FF, log=quiet)
    print('LIMIT (named, not closed): the same five pictures exchanged BEFORE the stage first reached the line, the record first made of them: the statement reads ok %s '
          '(%d of %d pictures as recorded). What was exchanged before the line is held only where the check that judged the pictures records what it read (not built)' % (
              recl['ok'], recl['list']['handed'].get('same'), N), flush=True)
    # LIMIT (named, not closed; the verifier's `nd`): a run WITHOUT a proof. The first record is there and says False of the five exchanged
    # pictures; the record is TAKEN AWAY, the scene is started again, and record_pictures() makes a record of the pictures as they lie (no
    # hand-out, the film stage not ended: nothing tells it that a record was there before). The statement is then True of the exchanged
    # pictures, and its word says what it rests on. (With a proof the same hand gets None: section 4.)
    record.write_bytes(was[0])
    spec.rename(top / 'SPEC.run')
    journal.unlink()
    first = mf.scene(run, ff=FF, log=quiet)
    assert first['ok'] is False and first['list']['proof'] is False and first['list']['handed']['differ_n'] == 5, (first['ok'], first['says'])
    record.unlink()
    anew = mf.record_pictures(run, CFG, log=quiet)
    assert anew is not None and anew['pictures'] != stood['pictures'] and all(anew['pictures'][n] == digest(run / n) for n in names), 'no record was made anew of the pictures as they lie'
    recnd = mf.scene(run, ff=FF, log=quiet)
    (top / 'SPEC.run').rename(spec)
    journal.write_text('{}')
    assert recnd['ok'] is True and recnd['what'] is None and recnd['list']['handed']['same'] == N, (
        'the limit moved (a record taken away and made anew in a run without a proof): say so here and in docs/PROOF.md', recnd['ok'], recnd['says'])
    assert RESTS % (mf.HANDED, N, 'the line where a proof is handed out (this run has none)') in recnd['says'] and 'recorded when the stage first reached' not in recnd['says'], recnd['says']
    print('LIMIT (named, not closed): no proof, the record taken away after the exchange and made anew at the restart: ok %s; the word: %s' % (
        recnd['ok'], recnd['says'][recnd['says'].index('every listed picture'):][:230]), flush=True)
    # LIMIT (named, not closed; the verifier's `hr`): the hand that exchanges the five pictures also WRITES THE RECORD AGAIN: their digests in
    # it, its time as it was. The record is held against nothing, so every listed picture is the one it names: True, no line in the delivery.
    # What the row holds is the word: a True that rests on a file names the file and says that it is read as it lies
    record.write_text(json.dumps(dict(stood, pictures=dict(stood['pictures'], **{'farm/out/%04d.png' % (1000 + f): digest(run / 'farm' / 'out' / ('%04d.png' % (1000 + f)))
                                                                                  for f in range(7, 12)})), indent=1) + '\n')
    assert json.loads(record.read_text())['at'] == stood['at'] and json.loads(record.read_text())['pictures'] != stood['pictures']
    rech = mf.after_film(run, CFG, ff=FF, log=quiet)
    assert rech['ok'] is True and rech['what'] is None and rech['list']['handed']['same'] == N and rech['list']['proof'] is True, (
        'the limit moved (a record written again with the exchanged pictures): say so here and in docs/PROOF.md', rech['ok'], rech['says'])
    assert RESTS % (mf.HANDED, N, 'the proof\'s hand-out') in rech['says'] and 'recorded when the stage first reached' not in rech['says'], rech['says']
    assert not (run / 'film' / 'delivery.json').exists(), 'a statement that is True left a line in the delivery'
    (run / 'film' / 'masterframes.json').unlink()
    print('LIMIT (named, not closed): the record written again with the exchanged pictures\' digests: ok %s, no line in the delivery; the word names the record "as it lies"' % rech['ok'], flush=True)
    record.write_bytes(was[0])

    # ---------------------------------------------------------------- 7. a picture exchanged after the film was cut, its receipt written again
    for p, (data, receipt, times) in held.items():
        p.write_bytes(data)
        p.with_suffix('.json').write_text(receipt)
        os.utime(p, times)
    (run / 'film' / 'film_1080.mp4').write_bytes(right)
    back = mf.scene(run, ff=FF, log=quiet)
    assert back['ok'] is True and back['list']['handed']['same'] == N, ('the scene was not put back', back['ok'], back['says'])
    p = run / 'farm' / 'out' / '2004.png'
    p.write_bytes((run / 'farm' / 'plain' / '2004.png').read_bytes())
    p.with_suffix('.json').write_text(json.dumps(dict(json.loads(p.with_suffix('.json').read_text()), sha256=digest(p))))
    reca = mf.scene(run, ff=FF, log=quiet)
    assert reca['ok'] is False and reca['list']['not_as_receipt'] == 0 and reca['list']['handed']['differ'] == [['S2', 4]] and reca['masters']['film_1080.mp4']['exact'] is False, (
        reca['ok'], reca['list']['handed'], reca['says'])
    assert '1 of the %d listed pictures is not the picture recorded' % N in reca['says'] and 'shot S2 frame 4' in reca['says'], reca['says']
    assert [c['content'] for c in mf.carry(reca)][1] is False and 'frame 4 of this shot is not the picture recorded' in mf.carry(reca)[1]['why'], mf.carry(reca)
    print('a picture exchanged after the film was cut, its receipt written again: ok %s' % reca['ok'], flush=True)
    assert sorted(p.name for p in (run / 'film').glob('*.json')) == [mf.HANDED], sorted(p.name for p in (run / 'film').glob('*.json'))
    print('PASS', flush=True)
finally:
    shutil.rmtree(top, ignore_errors=True)
