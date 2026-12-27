# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Is a master the pictures its film is declared to be (filmwork/masterframes.py; config `master_frames`, off by
default)? On a small scene made here: the
stage's own encode of the farm's pictures passes to the bit; films made wrong on purpose (a picture missing, twice,
a slip of one place, a retime, two pictures exchanged, pictures moved by a pixel, pictures of another version) are
each found, and named as what they are; a master that is the right pictures but not this install's encode is
neither passed nor failed, and its sentence says what was compared (number, times, order, place) and that the content
of each picture was not: a picture with a patch, pictures a little brighter, pictures of a version that is not on
disk are never passed and never called "the declared ones" (what is measured of them is said as numbers, whole and
in parts of a picture, with no verdict made of it); a master whose stream names another quality than the declared
one is NOT the declared film, with both numbers (the tag is read, not measured; compared as numbers; a stream
without a tag that can be read is not shown and not failed); the farm plan is held against the scene's contract (a
plan one frame short of the contract's shot with a film of the same pictures is to the bit the plan's pictures and
NOT the declared film, with the shot and the frame named; a run without a contract is never passed) and against the
proof's list (a picture the proof read that the film's list does not have is counted and named, and the statement is
False: with the plan equal to the contract, and with no contract at all); where a picture lies against a fresh
encode's is a finding only like against like (the encode made with the threads the stream names); the list of a
film of several scenes is read from its cut, and the film's sentence is about the cut: it names each scene's own
statement beside it (True, False, none on record) and says so where a scene's is False.
The rows on a master that holds the declared packets and tells a player something else of them (30 kinds of file
made by hand) are in tests/more/master_frames_told.py, on the same scene made by the same lines: in this file they
took half of its time, and the one file was too near the suite's limit of 900 s a test.
The rows on a film that holds prints of the graphics lane (config `design`) are in
tests/more/master_frames_prints.py, on the same scene made by the same lines.

Every encode of this test names its number of threads (THREADS). An encoder that is left to itself takes one and a
half times the CPUs the job was given, and what x264 keeps of a small difference, which picture it predicts from
which, follows that number: with it the counts below were other counts on a node with other CPUs (24 threads in a
job of 16 CPUs, 48 in one of 32). One encode is made as the stages make theirs, without the number, and must be
reproduced to the bit from the number its own stream names: that holds on every machine.
What cannot be made here says NOT MADE and is neither a pass nor a failure: no ffmpeg with libx264 that writes its
settings into the stream (the whole test: exit 3), and the one case whose outcome is the encoder's choice (a film
made of a version that differs by less than the encode keeps: its line reads NOT MADE where the encoder kept
nothing that can be told; what must hold of it whatever the encoder does is asserted).

    python master_frames.py TREE        exit 0 = pass, 3 = NOT MADE      (numpy and the static ffmpeg; no Blender)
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


top = Path(tempfile.mkdtemp(prefix='master_frames-'))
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
        print('master_frames: NOT MADE: %s' % ('the ffmpeg at hand (%s) cannot make the stage\'s encode: %s' % (FF, str(rec.get('error'))[-200:]) if rec['rc'] else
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
    for name, wide, crf in (('film_4k.mp4', None, 16), ('film_1080.mp4', 1920, 20)):
        rec = master.encode(FF, run / 'film' / 'seq' / '%06d.png', run / 'film' / 'sound.wav', run / 'film' / name, N, crf, fade=fade, width=wide, threads=THREADS)
        assert rec['rc'] == 0, rec
    # as the stage does when it first reaches the proof's hand-out (sched.py, config `master_frames`): the digest of every listed picture as it
    # stands, once (the rows on that record are in tests/more/master_frames_handed.py)
    assert mf.record_pictures(run, dict(master_frames=True), log=lambda *a: None)['frames'] == N
    (run / 'proof' / 'SPEC.json').write_text(json.dumps(dict(
        mounts=[[str(run / 'farm' / 'out'), 'frames']],
        shots=[dict(id=g['sid'], pictures=dict(pattern='frames/%04d.png', offset=(gi + 1) * 1000, frames=list(range(1, g['frames'] + 1)))) for gi, g in enumerate(groups)])))

    # ---------------------------------------------------------------- 1. the lists
    rows = mf.scene_list(run)
    assert [r['id'] for r in rows] == ids and rows[0]['shot'] == 'S1' and rows[-1] == dict(shot='S2', f=N2, id=2000 + N2, path=str(run / 'farm' / 'out' / ('%04d.png' % (2000 + N2))))
    read_by = mf.tested(run)
    assert len(read_by) == N and set(read_by) == {os.path.join('farm', 'out', '%04d.png' % i) for i in ids}, sorted(read_by)[:2]     # by their names inside the run
    assert all(mf.inside(run, r['path']) in read_by for r in rows) and mf.inside(run, top / 'probe.mp4') == os.path.realpath(top / 'probe.mp4')
    ident, off = mf.receipts([dict(r) for r in rows])
    assert off == 0 and len(ident) == 64
    print('lists: %d pictures in the scene\'s list, all of them read by the proof, all as their receipts say' % N, flush=True)

    # ---------------------------------------------------------------- 2. the delivered scene: to the bit
    rec = mf.scene(run, ff=FF, out=top / 'record.json', log=lambda *a: None)
    for name, m in rec['masters'].items():
        assert m['ok'] is True, (name, m['says'], m.get('exact'), m['encode'], m.get('encoder'), m.get('found'), m['mapping'], m['level'], m['px'])
    assert rec['ok'] is True and rec['list']['tested'] == N and rec['list']['seq_is_list'] is True and rec['list']['other_versions'] == ['plain'], rec['list']
    assert rec['list']['proof_place'] is None and rec['list']['seq_from'] is None, (rec['list']['proof_place'], rec['list']['seq_from'])   # the run in its own place
    # the statement is about the pictures, and says that the sound is not held by it
    assert 'the pictures of every master (film_1080.mp4, film_4k.mp4) are the declared pictures' in rec['says'] and mf.SOUND_NOT_HELD in rec['says'] and rec['sound'] == 'not held', rec['says']
    assert all('the pictures of the master are these pictures' in m['says'] and 'its sound is not held by this statement' in m['says'] for m in rec['masters'].values())
    assert 'its length and its presence, not its content' in mf.SOUND_NOT_HELD and 'master.check' in mf.SOUND_NOT_HELD, mf.SOUND_NOT_HELD
    assert rec['list'].get('contract') == dict(shots=2, frames=N) and rec['list'].get('contract_differs') == [] and rec.get('what') is None, (
        'the farm plan was not held against the contract', {k: v for k, v in rec['list'].items() if k != 'shots'})
    assert 'to the bit' in rec['says'] and 'the farm plan holds the contract\'s 2 shots, %d frames' % N in rec['says'], rec['says']
    assert rec['list'].get('tested_not_listed') == 0 and rec['list'].get('proof_differs') == [] and 'the list has every picture the proof read (%d)' % N in rec['says'], (
        'the list was not held against the proof\'s list', rec['says'])
    assert (rec['list'].get('handed') or {}).get('same') == N and 'every listed picture is the picture the run\'s record names (film/%s, as it lies; %d, each by its digest)' % (mf.HANDED, N) in rec['says'], (
        'the listed pictures were not held against the record of them at the hand-out', rec['list'].get('handed'), rec['says'])
    for name, m in rec['masters'].items():
        assert m['ok'] is True and m['exact'] is True and m['frames'] == N and m['times']['ok'], (name, m['says'], m['encode'], m.get('found'))
        # the stage's own master presents plainly: decoded as ffmpeg's defaults read it, it is the fresh encode's pictures at the size the
        # contract's resolution gives, and its index tells a player no more than the encode's (the sound's track aside)
        p_ = m.get('presentation') or {}
        assert p_.get('same') is True and p_.get('more') == [] and p_['shown']['pictures'] == N, (name, p_)
        assert p_['shown']['size'] == m['size'] == m['declared_size'] == rec['list']['sizes'][name], (name, p_['shown'], m['size'], m['declared_size'], rec['list']['sizes'])
        assert m['mapping']['counts'] == {'same': N} and not m['mapping']['runs'], m['mapping']
        # where the encode leaves the picture is the encode's own loss: reported, and the same as the fresh encode's. Outside the
        # fades it stays under the quarter pixel the encoder's own motion is told in (far under the one-pixel fault below); inside
        # them (little contrast: the encoder keeps its moved prediction of this travelling ground) it is larger
        steady = [float(np.hypot(*r['px'])) for r in m['rows'] if r.get('px_told') and 11 <= r['k'] <= N - 15]
        assert m['level']['ratio']['max'] == 1.0 and m['px']['against_fresh']['max'] == 0.0 and len(steady) == N - 25, (m['level'], m['px'])
        assert max(steady) < 0.25, (name, max(steady), steady)
        blank = m['mapping']['blank']                              # the pictures the fades have taken to black: both versions of them are one picture
        assert blank and set(blank) <= {1, N}, blank
        tell = [r for r in m['rows'] if r['version_told']['plain']]                       # where the encodes of the two versions are two pictures
        assert len(tell) >= N - 2 and len(tell) == N - m['mapping']['versions']['plain']['cannot_tell'], (len(tell), m['mapping']['versions'])
        assert all(r['versions']['plain'] == r['version_apart']['plain'] > r['version_own']['plain'] == 0.0 for r in tell), 'a picture is nearer to the other version'
        print('%s: %s' % (name, m['says']), flush=True)
        assert m['encoder']['threads'] == m['encode']['threads'] and m['encoder']['crf'] == float(mf.CRF[name]), (m['encoder'], m['encode'])
        assert m.get('quality') == dict(state='same', tag=float(mf.CRF[name]), declared=float(mf.CRF[name])), m.get('quality')      # the tag names the declared quality: nothing changes
        assert N // 3 <= m['px']['told'] < N, m['px']['told']        # the pictures the fades have emptied cannot show where they lie
        print('    encoded again with the %d threads the master names; loss of the encode %.2f levels (median); the picture lies %.4f px off at most outside the fades, '
              '%.3f px inside them (%d of %d pictures can show it)'
              % (m['encoder']['threads'], m['level']['master']['median'], max(steady), m['px']['whole']['max'], m['px']['told'], N), flush=True)
    assert json.loads((top / 'record.json').read_text())['ok'] is True
    assert rec['list']['sizes'] == {'film_4k.mp4': [W, H], 'film_1080.mp4': [1920, 1080], 'film_1080_no_music.mp4': [1920, 1080]}, rec['list']['sizes']
    rec_sha = {name: m['sha256'] for name, m in rec['masters'].items()}
    assert [p.name for p in (run / 'film').glob('*.json')] == [mf.HANDED], 'something was written into the run'      # (the record of the pictures at the hand-out alone)
    # per shot, named and identified as the dependency records name a shot's frames (the receipts' digests, by picture id)
    shots = rec['list']['shots']
    assert [(g['result'], g['first'], g['last'], g['frames'], g['tested'], g['as_receipts'], g['changed']) for g in shots] == [
        ('frames:S1', 1, N1, N1, N1, True, 0), ('frames:S2', N1 + 1, N, N2, N2, True, 0)], shots
    for gi, g in enumerate(groups):
        want = [[(gi + 1) * 1000 + f, json.loads((run / 'farm' / 'out' / ('%04d.json' % ((gi + 1) * 1000 + f))).read_text())['sha256']] for f in range(1, g['frames'] + 1)]
        assert shots[gi]['is'] == hashlib.sha256(json.dumps(want, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    rows_c = mf.carry(rec)
    assert [(c['result'], c['content'], c['frames'], c['tested'], c['contract'], c.get('tested_not_listed')) for c in rows_c] == [
        ('frames:S1', True, N1, N1, True, 0), ('frames:S2', True, N2, N2, True, 0)], rows_c
    for c in rows_c:
        assert 'why' not in c and set(c['masters']) == {'film_4k.mp4', 'film_1080.mp4'}
        for name, m in c['masters'].items():
            assert m['is'] == digest(run / 'film' / name) and m['exact'] is True and m['same'] == m['pictures'] == c['frames'], (name, m)
            assert 0 < m['px'] <= rec['masters'][name]['px']['whole']['max'] + 1e-4 and m['level'] > 0 and m['tile_px'] > 0, (name, m)     # the encode's own loss, per shot
    assert max(c['masters'][name]['px'] for c in rows_c for name in c['masters']) > 0.2       # (the fades of this scene: the largest loss is said, not hidden)
    print('per shot: %s' % '; '.join('%s is %s..., %d pictures at places %d to %d' % (g['result'], g['is'][:12], g['frames'], g['first'], g['last']) for g in shots), flush=True)

    # ---------------------------------------------------------------- 2b. the key: off it does nothing, on it writes the record
    assert mf.after_film(run, dict(), ff=FF) is None and mf.after_film(run, dict(master_frames=False), ff=FF) is None
    assert [p.name for p in (run / 'film').glob('*.json')] == [mf.HANDED], 'the key is off and something was written'
    got = mf.after_film(run, dict(master_frames=True), ff=FF, log=lambda *a: None)
    kept = json.loads((run / 'film' / 'masterframes.json').read_text())
    assert got['ok'] is True and kept['ok'] is True and [c['content'] for c in kept['carry']] == [True, True] and not (run / 'film' / 'delivery.json').exists()
    # a picture exchanged after the film was cut (its receipt left as it was): the film is no longer the list's pictures
    pic = run / 'farm' / 'out' / '1007.png'
    held = pic.read_bytes()
    pic.write_bytes((run / 'farm' / 'plain' / '1007.png').read_bytes())
    got = mf.after_film(run, dict(master_frames=True), ff=FF, log=lambda *a: None)
    lacks = json.loads((run / 'film' / 'delivery.json').read_text())['lacks']
    assert got['ok'] is False and got['list']['not_as_receipt'] == 1 and 'master frames' in lacks, (got['says'], lacks)
    assert got['carry'][0]['content'] is False and got['carry'][0]['changed'] == 1 and 'receipts' in got['carry'][0]['why'], got['carry'][0]
    assert got['carry'][1]['content'] is not True and got['carry'][1]['changed'] == 0, got['carry'][1]      # the other shot: no longer to the bit
    for name, m in got['masters'].items():
        assert m['exact'] is False and m['ok'] is not True and m['level']['ratio']['max'] > 1.5, (name, m['says'], m['level']['ratio'])
    print('a picture exchanged after the cut: %s' % lacks['master frames']['what'], flush=True)
    pic.write_bytes(held)
    got = mf.after_film(run, dict(master_frames=True), ff=FF, log=lambda *a: None)
    assert got['ok'] is True and 'master frames' not in json.loads((run / 'film' / 'delivery.json').read_text())['lacks']
    (run / 'film' / 'masterframes.json').unlink()
    (run / 'film' / 'delivery.json').unlink()

    # ---------------------------------------------------------------- 2c. the farm plan against the contract
    assert mf.contract(run) == [('S1', N1), ('S2', N2)] and mf.against_contract(run) == ([('S1', N1), ('S2', N2)], [])

    def differs_of(plan, shots=deal['shots'], name=[0]):
        """against_contract() of a folder that has only a plan and a contract (None: no contract file)."""
        name[0] += 1
        d = top / ('held%d' % name[0])
        (d / 'farm').mkdir(parents=True)
        (d / 'hand').mkdir()
        (d / 'farm' / 'plan.json').write_text(json.dumps(dict(groups=plan)))
        if shots is not None:
            (d / 'hand' / 'contracts.json').write_text(json.dumps(dict(shots=shots)))
        return mf.against_contract(d)
    g1, g2 = dict(sid='S1', frames=N1), dict(sid='S2', frames=N2)
    assert differs_of([g1, g2])[1] == []
    d = differs_of([g1, dict(g2, frames=N2 - 1)])[1]
    assert [x[0] for x in d] == ['S2'] and '1 to %d' % (N2 - 1) in d[0][1] and 'frame %d of the contract is not in the film' % N2 in d[0][1], d
    d = differs_of([dict(g1, frames=N1 - 3), g2])[1]
    assert [x[0] for x in d] == ['S1'] and 'frames %d to %d of the contract are not in the film' % (N1 - 2, N1) in d[0][1], d
    d = differs_of([g1, dict(g2, frames=N2 + 1)])[1]
    assert [x[0] for x in d] == ['S2'] and 'frame %d is in the film and not in the contract' % (N2 + 1) in d[0][1], d
    d = differs_of([g1])[1]
    assert [x[0] for x in d] == ['S2'] and 'is not in the farm plan' in d[0][1], d
    d = differs_of([g1, g2, dict(sid='S3', frames=4)])[1]
    assert [x[0] for x in d] == ['S3'] and 'is not in the contract' in d[0][1], d
    d = differs_of([g2, g1])[1]
    assert [x[0] for x in d] == [None] and 'order S2, S1' in d[0][1] and 'order S1, S2' in d[0][1], d
    assert differs_of([g1, g2], None) == (None, []) and differs_of([g1, g2], [dict(id='S1')]) == (None, []) and differs_of([g1, g2], []) == (None, [])
    # a shot named twice, in the contract or in the plan, is said with its name (the film would hold its frames twice, or the count of one of them)
    d = differs_of([g1, g2], deal['shots'] + [dict(id='S1', frames=N1)])[1]
    assert ('S1', 'shot S1 is named more than once in the contract') in d, d
    d = differs_of([g1, g2, g1])[1]
    assert ('S1', 'shot S1 is named more than once in the farm plan') in d, d
    # a farm plan one frame short of the contract's shot, and a film of the same pictures: to the bit the plan's pictures, NOT the declared film
    short = top / 'pool' / 'short'
    for d in ('farm', 'film', 'hand'):
        (short / d).mkdir(parents=True)
    os.symlink(run / 'farm' / 'out', short / 'farm' / 'out')
    (short / 'farm' / 'plan.json').write_text(json.dumps(dict(groups=[groups[0], dict(groups[1], frames=N2 - 1, length=N2 - 1)])))
    (short / 'config.json').write_text(json.dumps(dict(fades=True)))
    (short / 'hand' / 'contracts.json').write_text(json.dumps(deal))
    rows2 = mf.scene_list(short)
    assert len(rows2) == N - 1 and [r['id'] for r in rows2] == ids[:-1]
    made = master.encode(FF, mf._links(rows2, top / 'shortseq'), None, short / 'film' / 'film_1080.mp4', N - 1, 20, fade=master.fades((N - 1) / 24.0), width=1920, threads=THREADS)
    assert made['rc'] == 0, made
    rec2 = mf.scene(short, ff=FF, log=lambda *a: None)
    m2 = rec2['masters']['film_1080.mp4']
    assert m2['ok'] is True and m2['exact'] is True and m2['frames'] == N - 1, m2['says']                  # the film holds the plan's pictures, to the bit
    assert rec2['ok'] is False and rec2['list']['contract'] == dict(shots=2, frames=N) and len(rec2['list']['contract_differs']) == 1, (rec2['ok'], rec2['list'])
    assert rec2['what'] == 'the film is not the frames the contract names' and 'shot S2' in rec2['says'] and 'frame %d of the contract is not in the film' % N2 in rec2['says'], rec2['says']
    c2 = mf.carry(rec2)
    assert [(c['result'], c['content'], c['contract']) for c in c2] == [('frames:S1', True, True), ('frames:S2', False, False)], c2
    assert 'frame %d of the contract is not in the film' % N2 in c2[1]['why'] and 'why' not in c2[0], c2
    got = mf.after_film(short, dict(master_frames=True), ff=FF, log=lambda *a: None)
    lack = json.loads((short / 'film' / 'delivery.json').read_text())['lacks']['master frames']
    assert got['ok'] is False and lack['what'] == 'the film is not the frames the contract names' + mf.PICTURES_ONLY and 'shot S2' in lack['why'], lack
    assert mf.SOUND_NOT_HELD in lack['why'] and mf.SOUND_NOT_HELD in rec2['says'] and rec2['what'] + mf.PICTURES_ONLY == lack['what'], lack   # a False statement says it too
    print('a farm plan one frame short of the contract: %s' % rec2['says'], flush=True)
    # a run without a contract: its masters are the plan's pictures to the bit, and the statement is about the plan alone: never a pass
    paper = run / 'hand' / 'contracts.json'
    paper.unlink()
    rec3 = mf.scene(run, ff=FF, masters=['film_1080.mp4'], log=lambda *a: None)
    paper.write_text(json.dumps(deal))
    assert rec3['masters']['film_1080.mp4']['ok'] is True and rec3['ok'] is None and rec3['list']['contract'] is None, (rec3['ok'], rec3['says'])
    assert 'about the plan alone' in rec3['says'] and rec3['what'] and 'not held against the contract' in rec3['what'], (rec3['says'], rec3['what'])
    assert [(c['content'], c['contract']) for c in mf.carry(rec3)] == [(None, None), (None, None)] and all('not held against a contract' in c['why'] for c in mf.carry(rec3))
    print('a run without a contract: ok %s; %s' % (rec3['ok'], rec3['what']), flush=True)

    # ---------------------------------------------------------------- 2d. the film's list against the proof's list
    assert getattr(mf, 'against_proof', None), 'the film\'s list is not held against the proof\'s list'
    assert mf.against_proof(run, rows) == (0, [], [])
    assert mf.against_proof(run, rows[:-1]) == (1, [['S2', N2]], [('S2', 'shot S2: the proof read frame %d, which the film\'s list does not have' % N2)])
    n3, at3, d3 = mf.against_proof(run, rows[3:6] + rows[8:N1 + 2])
    assert n3 == 5 + N2 - 2 and at3[:5] == [['S1', 1], ['S1', 2], ['S1', 3], ['S1', 7], ['S1', 8]], (n3, at3)
    assert d3 == [('S1', 'shot S1: the proof read frames 1 to 3, 7 to 8, which the film\'s list does not have'),
                  ('S2', 'shot S2: the proof read frames 3 to %d, which the film\'s list does not have' % N2)], d3
    assert mf.against_proof(short, rows2) == (0, [], []), 'a run without a proof has nothing to hold the list against'
    # a run without a proof: nothing to hold the list against, and the sentence says so (it is not said to have every picture the proof read)
    sheet = run / 'proof' / 'SPEC.json'
    sheet.rename(top / 'SPEC.kept')
    rec7 = mf.scene(run, ff=FF, masters=['film_1080.mp4'], log=lambda *a: None)
    (top / 'SPEC.kept').rename(sheet)
    assert rec7['ok'] is True and rec7['list']['proof'] is False and rec7['list']['tested'] == 0 and rec7['list']['tested_not_listed'] == 0, (rec7['ok'], rec7['says'])
    assert 'the run has no proof\'s list to hold the film\'s against' in rec7['says'] and 'every picture the proof read' not in rec7['says'], rec7['says']
    # the plan equal to the contract, and the proof's list names a frame the plan does not have (the picture after the shot's last): the
    # masters are the list's pictures to the bit, and the film is NOT the declared film: it lacks a picture that was tested
    spec0 = sheet.read_text()
    doc = json.loads(spec0)
    doc['shots'][1]['pictures']['frames'].append(N2 + 1)
    sheet.write_text(json.dumps(doc))
    rec4 = mf.scene(run, ff=FF, masters=['film_1080.mp4'], log=lambda *a: None)
    sheet.write_text(spec0)
    assert rec4['masters']['film_1080.mp4']['ok'] is True and rec4['masters']['film_1080.mp4']['exact'] is True, rec4['masters']['film_1080.mp4']['says']
    assert rec4['list']['contract'] == dict(shots=2, frames=N) and rec4['list']['contract_differs'] == [], rec4['list']['contract_differs']
    assert rec4['ok'] is False and rec4['list']['tested_not_listed'] == 1 and rec4['list']['tested_not_listed_at'] == [['S2', N2 + 1]], (rec4['ok'], rec4['says'])
    assert rec4['what'] == 'the film lacks frames the proof read', rec4['what']
    assert 'the film lacks 1 picture that the proof read: shot S2: the proof read frame %d, which the film\'s list does not have' % (N2 + 1) in rec4['says'], rec4['says']
    c4 = mf.carry(rec4)
    assert [(c['content'], c['contract'], c['tested_not_listed']) for c in c4] == [(True, True, 0), (False, True, 1)], c4
    assert 'the proof read frame %d' % (N2 + 1) in c4[1]['why'] and 'why' not in c4[0], c4
    print('the plan is the contract\'s and the proof read one frame more: ok %s; %s' % (rec4['ok'], rec4['says']), flush=True)
    # the film and the plan one frame short of the shot, the proof's own list beside it naming every frame, and NO contract: False by the
    # proof's list alone (never "about the plan alone"); with the contract back, both are said
    (short / 'proof').mkdir()
    (short / 'proof' / 'SPEC.json').write_text(spec0)
    (short / 'hand' / 'contracts.json').unlink()
    rec5 = mf.scene(short, ff=FF, log=lambda *a: None)
    (short / 'hand' / 'contracts.json').write_text(json.dumps(deal))
    assert rec5['masters']['film_1080.mp4']['ok'] is True and rec5['list']['contract'] is None, (rec5['list']['contract'], rec5['says'])
    assert rec5['ok'] is False and rec5['list']['tested_not_listed'] == 1 and rec5['list']['tested_not_listed_at'] == [['S2', N2]], (rec5['ok'], rec5['says'])
    assert rec5['what'] == 'the film lacks frames the proof read' and 'the proof read frame %d' % N2 in rec5['says'] and 'about the plan alone' not in rec5['says'], rec5['says']
    rec6 = mf.scene(short, ff=FF, log=lambda *a: None)
    assert rec6['ok'] is False and rec6['what'] == 'the film is not the frames the contract names', (rec6['ok'], rec6['what'])
    assert 'frame %d of the contract is not in the film' % N2 in rec6['says'] and 'the film lacks 1 picture that the proof read' in rec6['says'], rec6['says']
    print('a film one frame short, no contract, the proof\'s list names the frame: ok %s; %s' % (rec5['ok'], rec5['says']), flush=True)

    # ---------------------------------------------------------------- 2e. the same run at another place
    # A copy of the run's folder as `cp -a` makes it: the proof's list names the pictures at the place the proof ran in and the film
    # stage's links point there. The copy is the same scene, so its statement is the one of the run in its place, with the old place
    # still there and with it gone; what the copy was held by is in the record. A frame the proof read that the list lacks is found
    # in the copy as in the run, and so are links that are not the list
    moved = top / 'moved' / 'sceneA'
    shutil.copytree(run, moved, symlinks=True)
    assert os.readlink(moved / 'film' / 'seq' / '000001.png') == str(run / 'farm' / 'out' / '1001.png')
    rows_m = mf.scene_list(moved)
    assert mf.tested(moved) == mf.tested(run) and sorted(mf.tested(moved))[0] == os.path.join('farm', 'out', '1001.png'), sorted(mf.tested(moved))[:2]
    assert mf.against_proof(moved, rows_m) == (0, [], []) and mf.against_proof(moved, rows_m[:-1])[:2] == (1, [['S2', N2]])
    for gone in (False, True):
        if gone:
            run.rename(top / 'pool' / 'elsewhere')
        try:
            rec8 = mf.scene(moved, ff=FF, masters=['film_1080.mp4'], log=lambda *a: None)
        finally:
            if gone:
                (top / 'pool' / 'elsewhere').rename(run)
        assert rec8['ok'] is True and rec8['masters']['film_1080.mp4']['exact'] is True, (gone, rec8['ok'], rec8['says'])
        assert rec8['list']['tested'] == N and rec8['list']['tested_not_listed'] == 0 and rec8['list']['seq_is_list'] is True, (gone, rec8['says'])
        assert rec8['list']['proof_place'] == str(run / 'farm' / 'out') and rec8['list']['seq_from'] == str(run), (gone, rec8['list']['proof_place'], rec8['list']['seq_from'])
        assert 'the list has every picture the proof read (%d)' % N in rec8['says'], rec8['says']
        assert [(c['content'], c['tested'], c['tested_not_listed']) for c in mf.carry(rec8)] == [(True, N1, 0), (True, N2, 0)], mf.carry(rec8)
    sheet_m = moved / 'proof' / 'SPEC.json'
    doc = json.loads(sheet_m.read_text())
    doc['shots'][1]['pictures']['frames'].append(N2 + 1)
    sheet_m.write_text(json.dumps(doc))
    rec9 = mf.scene(moved, ff=FF, masters=['film_1080.mp4'], log=lambda *a: None)
    sheet_m.write_text(spec0)
    assert rec9['ok'] is False and rec9['list']['tested_not_listed'] == 1 and rec9['list']['tested_not_listed_at'] == [['S2', N2 + 1]], (rec9['ok'], rec9['says'])
    # a run whose farm/out is a link to the folder that holds the pictures (a run adopted by links): its pictures have their names inside it all the same
    by_link = top / 'bylink' / 'sceneA'
    (by_link / 'farm').mkdir(parents=True)
    os.symlink(run / 'farm' / 'out', by_link / 'farm' / 'out')
    shutil.copyfile(run / 'farm' / 'plan.json', by_link / 'farm' / 'plan.json')
    (by_link / 'proof').mkdir()
    (by_link / 'proof' / 'SPEC.json').write_text(spec0)
    rows_l = mf.scene_list(by_link)
    assert mf.inside(by_link, rows_l[0]['path']) == os.path.join('farm', 'out', '1001.png') and mf.against_proof(by_link, rows_l) == (0, [], []), mf.against_proof(by_link, rows_l)[:2]
    assert mf.proof_place(by_link) is None                         # the same folder, through the link
    print('the run copied to another place, the old place there and gone: ok %s, %d of %d pictures the proof read are in the list by their names inside the run; '
          'a frame the proof read and the list lacks: ok %s' % (rec8['ok'], rec8['list']['tested'], N, rec9['ok']), flush=True)

    # the film stage's links: one that points at another picture, and links into two places, are not the declared list
    first = moved / 'film' / 'seq' / '000001.png'
    for to, why_ in ((run / 'farm' / 'out' / '1002.png', 'another picture'), (moved / 'farm' / 'out' / '1001.png', 'two places')):
        first.unlink()
        os.symlink(to, first)
        assert mf.linked(moved, sorted((moved / 'film' / 'seq').glob('*.png')), rows_m) == (False, None), why_
        rec10 = mf.scene(moved, ff=FF, masters=['film_1080.mp4'], log=lambda *a: None)
        assert rec10['ok'] is False and rec10['list']['seq_is_list'] is False, (why_, rec10['ok'], rec10['says'])
        assert 'the pictures the film stage gave the encoder (film/seq) are not the declared list' in rec10['says'], (why_, rec10['says'])
    print('links of the film stage that are not the list (another picture; two places): ok %s' % rec10['ok'], flush=True)

    # ---------------------------------------------------------------- 3. films made wrong on purpose
    oth = mf.versions(run, rows)
    got = got_faults = mf.faults(FF, rows, 20, fade, 1920, others=oth, span=None, threads=THREADS)
    a, b = N // 3, 2 * N // 3
    assert got['right']['ok'] is True and got['right']['exact'] is True, got['right']
    for name, f in got.items():
        print('  %-14s %-58s %s' % (name, f['wrong'], 'passes' if f['ok'] else 'FOUND: ' + '; '.join(f['found'])[:150] if f['ok'] is False else 'not told'), flush=True)
        assert name == 'right' or f['ok'] is False, (name, f)
    assert got['dropped']['runs'][0][0] == a + 1 and got['dropped']['runs'][0][2] == 1 and got['dropped']['times']['ok'], got['dropped']['runs']
    assert got['repeated']['runs'][0][0] == a + 2 and got['repeated']['runs'][0][2] == -1, got['repeated']['runs']
    assert got['repeated']['counts'].get('more') == 1, got['repeated']['counts']
    # (the first picture is black under the fade and the last one is its own: every picture between them is the next one, the fades' pictures too)
    assert got['slip']['runs'] == [(2, N - 1, 1)] and got['slip']['counts'] == {'same': 2, 'other': N - 2}, (got['slip']['runs'], got['slip']['counts'])
    offs = [r[2] for r in got['retime']['runs'] if r[2] is not None]
    assert offs == sorted(offs, reverse=True) and offs[-1] <= -3, got['retime']['runs']         # it falls behind, a place every ten pictures
    assert got['order']['counts'].get('other') == 2 and [r[:2] for r in got['order']['runs']] == [(a + 1, a + 1), (a + 2, a + 2)], got['order']
    s = got['shift']
    # a pixel of the frame is three at the width the 1080 master is read at (960 of 320); on this ground, which travels 0.7 px a
    # frame the same way, a picture moved by a pixel is nearer to the next one: those places may be named as that
    assert s['counts'].get('same', 0) >= N - (b - a) and set(s['counts']) <= {'same', 'other'}, s['counts']
    assert 2.7 < s['px']['whole']['max'] < 3.3 and s['px']['tiles_moved'] > 0, s['px']
    assert all(a + 1 <= r[0] and r[1] <= b and r[2] == 1 for r in s['runs']), s['runs']
    v = got['version plain']
    assert v['counts'].get('version') == b - a and v['counts'].get('same') == N - (b - a), v['counts']
    # two versions that differ by less than the encode loses: a level more in the lower third, and single pixels a level up (the
    # rounding of a faint ramp). What of such a difference reaches the decoded pictures is the encoder's choice (a step of one level
    # in a part of a picture that it predicts from the picture before is not coded at all; a picture after the exchanged ones is
    # predicted from them and can stay nearer to the other version's encode for as long as the encoder likes; a picture before them
    # is coded with what the encoder saw ahead). So the statement is held to what must be so whatever the encoder does: the right
    # film is never called the other version; the film made of the other version is never passed; its pictures are called nothing
    # but the declared ones or that version. Whether the film is FOUND, and in how many pictures, is reported and not asserted:
    # where the encoder kept nothing that can be told the line reads NOT MADE
    def near(t, how):
        if how == 'grain':
            return picture(t, 0.05)
        p = picture(t).astype(np.int16)
        p[2 * H // 3:] += 1
        return np.clip(p, 0, 255).astype(np.uint8)
    near_by = {}
    for how in ('even', 'grain'):
        (top / how).mkdir()
        for i, t in enumerate(moments, 1):
            png(top / how / ('%06d.png' % i), near(t, how))
        near_by[how] = [str(top / how / ('%06d.png' % i)) for i in range(1, N + 1)]
    m = mf.compare(FF, run / 'film' / 'film_1080.mp4', rows, 20, fade, 1920, others=near_by)
    mid = [r for r in m['rows'] if 11 <= r['k'] <= N - 15]
    loss = float(np.median([r['level'] for r in mid]))
    assert m['ok'] is True and m['mapping']['counts'] == {'same': N}, (m['says'], m['mapping']['counts'])
    for how in near_by:
        far = float(np.sqrt(np.mean((near(moments[N // 2], how).astype(np.float64) - picture(moments[N // 2])) ** 2)))
        assert 0 < far < 0.6 * loss, (how, far, loss)
        assert all(r['version_told'][how] and r['version_own'][how] == 0.0 < r['versions'][how] for r in mid), (how, [(r['k'], r['versions'][how]) for r in mid][:6])
    two = mf.faults(FF, rows, 20, fade, 1920, others=near_by, span=None, threads=THREADS)
    assert two['right']['ok'] is True and two['right']['counts'] == {'same': N}, two['right']
    for how in near_by:
        f = two['version ' + how]
        assert f['ok'] is not True and f['exact'] is False, (how, f['ok'], f['exact'])
        assert set(f['counts']) <= {'same', 'version'} and sum(f['counts'].values()) == N, (how, f['counts'])
        print('  a version under the loss of the encode (%s: %.2f levels from the declared pictures, the encode loses %.2f): %s' % (
            how, float(np.sqrt(np.mean((near(moments[N // 2], how).astype(np.float64) - picture(moments[N // 2])) ** 2))), loss,
            'FOUND, %d pictures named (%d exchanged)' % (f['counts'].get('version', 0), b - a) if f['ok'] is False else
            'NOT MADE: this encoder keeps nothing of the difference that can be told (%d of %d pictures read as the declared ones); the film is not passed'
            % (f['counts'].get('same', 0), N)), flush=True)

    # ---------------------------------------------------------------- 4. not this install's encode: the quality the stream names; what is said of the rest
    work = top / 'other'
    work.mkdir()
    # 4a. the quality the stream's own tag names against the declared one: read, not measured, and compared as numbers
    assert getattr(mf, 'quality', None), 'the quality the stream names is not held against the declared one'
    assert mf.quality(dict(crf=20.0), 20) == 'same' and mf.quality(dict(crf='20'), 20.0) == 'same' and mf.quality(dict(crf=20), '20.0') == 'same'
    assert mf.quality(dict(crf=23.0), 20) == 'differs' and mf.quality(dict(crf=19.5), 20) == 'differs'
    assert mf.quality({}, 20) == 'absent' and mf.quality(None, 20) == 'absent' and mf.quality(dict(crf=None), 20) == 'absent' and mf.quality(dict(crf='high'), 20) == 'absent'
    tag = b'\x00\x01x264 - core 164 r3095 baee400 - H.264/MPEG-4 AVC codec - options: cabac=1 ref=3 threads=%d lookahead_threads=4 crf=%s qcomp=0.60\x00\x80'
    for text, want in ((b'20', 'same'), (b'20.0', 'same'), (b'23.0', 'differs'), (b'2x.0', 'absent')):       # as a stream carries it
        (work / 'tag.bin').write_bytes(tag % (THREADS, text))
        e = mf.encoder(work / 'tag.bin')
        assert e.get('threads') == THREADS and mf.quality(e, 20.0) == want, (text, e, want)
    (work / 'tag.bin').write_bytes(b'no tag of an encoder in here')
    assert mf.encoder(work / 'tag.bin') == {} and mf.quality(mf.encoder(work / 'tag.bin'), 20) == 'absent'
    print('the quality a stream names: "20" is 20.0; 23 for 20 differs; no tag, or one that is no number: absent', flush=True)
    # the tag differs: the right pictures, encoded at another quality than the stage's. NOT the declared film, with both numbers
    made = master.encode(FF, run / 'film' / 'seq' / '%06d.png', None, work / 'film_1080.mp4', N, 17, fade=fade, width=1920, threads=THREADS)
    assert made['rc'] == 0, made
    m = mf.compare(FF, work / 'film_1080.mp4', rows, 20, fade, 1920, others=oth)
    assert m['exact'] is False and m['ok'] is False and m['quality'] == dict(state='differs', tag=17.0, declared=20.0), (m['ok'], m.get('quality'), m['says'])
    assert m['mapping']['counts'] == {'same': N} and m['level']['ratio']['max'] < 1.0, (m['says'], m['level'], m['px'])      # (every picture at its place, and nearer than the declared encode's)
    # (inside the fades the two encodes put the travelling ground at other places, by more than the floor: that is the encodes' loss, and it is no finding)
    assert m['px']['against_fresh']['max'] > mf.FLOOR and not m['px']['beyond']['pictures'] and np.hypot(*m['px']['offset']) < mf.FLOOR, m['px']
    assert m['found'] == ["the stream's own tag names crf 17, the stage encodes this master at crf 20 (the tag is read, not measured)"], m['found']
    assert 'NOT the declared film' in m['says'] and 'crf 17' in m['says'] and 'crf 20' in m['says'] and 'the tag is read, not measured' in m['says'], m['says']
    print('the right pictures at another quality: %s' % m['says'], flush=True)
    kept = (run / 'film' / 'film_1080.mp4').read_bytes()
    shutil.copyfile(work / 'film_1080.mp4', run / 'film' / 'film_1080.mp4')         # in a scene: what the delivery would be told, and the rows per shot
    got = mf.scene(run, ff=FF, masters=['film_1080.mp4'], log=lambda *a: None)
    (run / 'film' / 'film_1080.mp4').write_bytes(kept)
    assert got['ok'] is False and got['what'] == 'a master was not encoded at the declared quality' and 'crf 17' in got['says'] and 'crf 20' in got['says'], (got['ok'], got['what'], got['says'])
    assert [c['content'] for c in mf.carry(got)] == [False, False] and all('crf 17' in c['why'] for c in mf.carry(got)), mf.carry(got)

    def unsaid(text):
        """A sentence about a master whose packets are not the fresh encode's: it must not say that the pictures ARE the declared ones."""
        return 'are the declared ones' not in text and 'by content' not in text and 'declared frames by content' not in text
    # the tag absent: the scene's own master with the tag's bytes changed, so that the stream names no quality (and, the second, no encoder at all).
    # The pictures are the declared ones and nothing here can show it: NOT SHOWN, never failed, and the sentence says what was and was not compared
    assert kept.count(b' crf=20.0 ') >= 1 and kept.count(b'x264 - core') >= 1, 'the master carries no tag as x264 writes it'
    for name, data, threads in (('nonumber', kept.replace(b' crf=20.0 ', b' crf=2x.0 '), THREADS), ('notag', kept.replace(b'x264 - core', b'y264 - core'), None)):
        (work / (name + '.mp4')).write_bytes(data)
        m = mf.compare(FF, work / (name + '.mp4'), rows, 20, fade, 1920, others=oth)
        assert m['quality'] == dict(state='absent', tag=None, declared=20.0) and m['encoder'].get('threads') == threads, (name, m.get('quality'), m.get('encoder'))
        assert m['exact'] is False and m['ok'] is None and m['mapping']['counts'] == {'same': N}, (name, m['ok'], m['says'], m.get('found'))
        assert 'no tag of its encoder\'s quality that can be read' in m['says'] and 'the tag is read, not measured' in m['says'], m['says']
        assert 'NOT SHOWN to be the declared pictures' in m['says'] and 'NOT compared: whether each picture is the declared one itself' in m['says'] and unsaid(m['says']), m['says']
        assert 'no verdict made of it' in m['says'] and 'parts of a picture' in m['says'] and 1 <= m['level']['ratio_at'] <= N, (m['says'], m['level'])
        assert m['level']['parts'] == [4, 8] and 1 <= m['level']['part_ratio_at'][0] <= N and len(m['level']['part_ratio_at']) == 3, m['level']
        if threads:                                              # the same encode but for the tag's bytes: every picture as far from the declared one as the fresh encode's, whole and in parts
            assert m['level']['ratio']['max'] == 1.0 and m['level']['part_ratio']['max'] == 1.0, m['level']
        elif m['px']['beyond']['pictures']:                      # no number of threads to encode it again with: where a picture of a fade lies is said with why, and is no finding
            assert m['px'].get('beyond_not_judged') is True and 'the stream carries no tag of its encoder\'s threads that can be read' in m['says'], m['says']
        print('a stream whose tag %s: %s' % ('names no number for its quality' if threads else 'cannot be read at all', m['says']), flush=True)
    # wrong masters that no comparison of order, number, time or place can find: a patch in one picture, pictures a little brighter,
    # pictures of another version that the statement is not told of. Whether one is FOUND is the encoder's choice and is reported; what must
    # hold whatever it does: none is passed, and none is called the declared pictures
    base = mf.fresh(FF, mf._links(rows, top / 'right'), N, 1920, 1080, 20, fade, 1920, top, THREADS)
    assert base['rc'] == 0, base
    mid = N // 2

    def patched(t):
        q = picture(t).astype(np.int16)
        q[100:104, 170:174] = (q[100:104, 170:174] + 128) // 2      # a grey box, half clear, 4 px of 320 (24 px of the master), inside one of the 4 x 8 parts (row 2, column 4)
        return q.astype(np.uint8)

    def brighter(t):
        return np.clip(255.0 * (picture(t) / 255.0) ** (1 / 1.03), 0, 255).round().astype(np.uint8)
    (top / 'changed').mkdir()
    lists = {}
    for name, fn, places, wrong in (('patch', patched, [mid], 'picture %d has a grey box of 4 px near its middle' % (mid + 1)),
                                    ('brighter', brighter, list(range(mid, mid + 10)), 'pictures %d to %d are 3 %% brighter' % (mid + 1, mid + 10))):
        pics = [r['path'] for r in rows]
        for i in places:
            pics[i] = str(top / 'changed' / ('%s%03d.png' % (name, i)))
            png(pics[i], fn(moments[i]))
        lists[name] = (pics, wrong, places)
    lists['version not on disk'] = ([oth['plain'][i] if mid <= i < mid + 5 else r['path'] for i, r in enumerate(rows)],
                                    'pictures %d to %d are of another version, and the statement is not told of it' % (mid + 1, mid + 5), list(range(mid, mid + 5)))
    for name, (pics, wrong, places) in lists.items():
        tag = name.replace(' ', '_')
        dest = top / ('wrong_%s.mp4' % tag)
        assert master.encode(FF, mf._links(pics, top / ('in_' + tag)), None, dest, N, 20, fade=fade, width=1920, threads=THREADS)['rc'] == 0
        m = mf.compare(FF, dest, rows, 20, fade, 1920, work=top / ('cmp_' + tag), base=base, keep_rows=False)
        assert m['exact'] is False and m['ok'] is not True and unsaid(m['says']), (name, m['ok'], m['says'])
        if m['ok'] is None:
            assert 'NOT SHOWN to be the declared pictures' in m['says'] and 'NOT compared: whether each picture is the declared one itself' in m['says'], m['says']
        else:
            assert 'NOT the declared film' in m['says'], m['says']
        print('  %-20s %-76s %s; it lies %.3f times as far from the declared pictures as a fresh encode at most (picture %s)' % (
            name, wrong, 'FOUND' if m['ok'] is False else 'not shown to be the declared pictures, and said so', m['level']['ratio']['max'], m['level']['ratio_at']), flush=True)
        if name == 'brighter':                                   # what is measured of it is said with its place, as a number
            assert m['level']['ratio']['max'] > 1.2 and places[0] + 1 <= m['level']['ratio_at'] <= places[-1] + 1, m['level']
        if name == 'patch':                                      # a small part of one picture: hardly in the whole picture's number, plainly in the part's, with its place
            assert m['level']['part_ratio']['max'] > 1.5 > m['level']['ratio']['max'] and m['level']['part_ratio_at'] == [mid + 1, 2, 4], m['level']
            print('  %-20s in the part of the picture that holds it (row 2, column 4 of 4 x 8): %.3f times as far as a fresh encode; no verdict is made of it' % (
                '', m['level']['part_ratio']['max']), flush=True)
    print('the three changed masters (a patch, brighter pictures, a version that is not on disk): none is passed, none is called the declared pictures', flush=True)
    # the right pictures and the declared steps with another number of threads: not wrong. The statement reads the number from the stream
    # and makes those packets again (to the bit); held against a caller's encode with the stage's number it is never called wrong and
    # never called shown, and the sentence names the two numbers
    dest = top / 'threads.mp4'
    assert master.encode(FF, run / 'film' / 'seq' / '%06d.png', None, dest, N, 20, fade=fade, width=1920, threads=THREADS + 5)['rc'] == 0
    m = mf.compare(FF, dest, rows, 20, fade, 1920, work=top / 'cmp_threads', keep_rows=False)
    assert m['exact'] is True and m['ok'] is True and m['encoder']['threads'] == m['encode']['threads'] == THREADS + 5, (m['ok'], m['says'], m.get('encoder'))
    m = mf.compare(FF, dest, rows, 20, fade, 1920, work=top / 'cmp_threads2', base=base, keep_rows=False)
    assert m['exact'] is False and m['ok'] is None and 'NOT SHOWN to be the declared pictures' in m['says'] and unsaid(m['says']), (m['ok'], m['says'])
    assert 'made with %d threads, the master names %d' % (THREADS, THREADS + 5) in m['says'], m['says']
    print('the right pictures with %d threads: to the bit; against an encode with %d threads: not shown, and the two numbers said' % (THREADS + 5, THREADS), flush=True)
    # other packets AND another size than the declared one: the size the contract's resolution gives is held of every master, as the film
    # stage's own check holds it, so this master is failed, by that line and by nothing else. (Without a size it is not shown: the row
    # above. With the declared size it is not shown either: the files of block 2f that ffmpeg reads other headers of.)
    m = mf.compare(FF, dest, rows, 20, fade, 1920, work=top / 'cmp_threads3', base=base, keep_rows=False, size=[1920, 1088])
    assert m['exact'] is False and m['ok'] is False and m['declared_size'] == [1920, 1088] and m['size'] == [1920, 1080], (m['ok'], m['size'], m['found'])
    assert m['found'] == ['its first picture is 1920 x 1080 as ffmpeg\'s defaults read it, the declared size is 1920 x 1088'], m['found']
    assert 'NOT the declared film: its first picture is 1920 x 1080' in m['says'] and 'the declared size is 1920 x 1088' in m['says'], m['says']
    print('other packets and another size than the declared one (1920 x 1080 for 1920 x 1088): %s, by the size alone' % m['ok'], flush=True)
    # where a picture lies against the fresh encode's is a finding only like against like: asked of the rule itself, on records with one
    # picture that lies elsewhere than the fresh encode's (no encode in these rows: they are the same on every machine)
    def lies(named, made):
        rec_ = dict(problems=[], exact=False, mapping=dict(counts={'same': N}), px=dict(beyond=dict(pictures=1, max=0.442, fresh_max=0.21), offset=[0.0, 0.0]), px_at=960,
                    encoder=dict(threads=named) if named else {}, encode=dict(threads=made) if made else {})
        return mf.verdict(rec_), rec_
    ok_, r_ = lies(THREADS, THREADS)
    assert ok_ is False and len(r_['found']) == 1 and '1 pictures lie up to 0.442 px from the declared ones' in r_['found'][0] and not r_['px'].get('beyond_not_judged'), (ok_, r_)
    for named, made, words in ((THREADS, 34, 'the fresh encode was made with 34 threads and this stream names %d' % THREADS),
                               (None, 34, 'the stream carries no tag of its encoder\'s threads that can be read, and the fresh encode was made with 34 threads'),
                               (THREADS, None, 'the fresh encode was made with this machine\'s own number of threads and this stream names %d' % THREADS),
                               (None, None, 'the stream carries no tag of its encoder\'s threads that can be read, and the fresh encode was made with this machine\'s own number of threads')):
        ok_, r_ = lies(named, made)                              # never a pass, never a failure: no verdict, with the two numbers and why it could not be compared
        assert ok_ is None and r_['found'] == [] and r_['px'].get('beyond_not_judged') is True, (named, made, ok_, r_.get('found'))
        notes_ = r_.get('notes') or []
        assert len(notes_) == 1 and '1 pictures lie up to 0.442 px' in notes_[0] and '(0.210 px;' in notes_[0], (named, made, notes_)
        assert ('no verdict is made of it, it could not be compared like against like: ' + words) in notes_[0], (named, made, notes_)
    print('where a picture lies: a finding with the threads the stream names (%d and %d); with another number, or one that is not known, said and not judged' % (THREADS, THREADS), flush=True)
    # where a picture lies against the fresh encode's is like against like only with the stream's own number of threads: the scene's own master
    # (the right pictures) held against encodes with other numbers is never failed for where a picture of its fades lies; what is seen is said
    seen = []
    for t in (34, 12, 6):
        other = mf.fresh(FF, mf._links(rows, top / ('right%d' % t)), N, 1920, 1080, 20, fade, 1920, top / ('fresh%d' % t), t)
        assert other['rc'] == 0, other
        m = mf.compare(FF, run / 'film' / 'film_1080.mp4', rows, 20, fade, 1920, work=top / ('cmp_other%d' % t), base=other, keep_rows=False)
        assert m['exact'] is False and m['ok'] is None and not m['found'], (t, m['ok'], m['found'], m['says'])
        if m['px']['beyond']['pictures']:
            assert m['px'].get('beyond_not_judged') is True and ('no verdict is made of it, it could not be compared like against like: the fresh encode was made with '
                                                                 '%d threads and this stream names %d' % (t, THREADS)) in m['says'], m['says']
            seen.append('%d picture(s) up to %.3f px off against the encode with %d threads' % (m['px']['beyond']['pictures'], m['px']['beyond']['max'], t))
    print('the right master against encodes with 34, 12 and 6 threads: never failed for where a picture lies (%s)' % (
        '; '.join(seen) or 'NOT MADE: with this encoder no picture lay elsewhere; the rule is asked on records above'), flush=True)
    # ... and like against like it IS a finding: pictures moved by a pixel, encoded with the stream's own number of threads (the faults of section 3)
    assert any('px from the declared ones' in t for t in got_faults['shift']['found']) and not got_faults['shift']['px'].get('beyond_not_judged'), (
        'a film whose pictures were moved is not found by where they lie', got_faults['shift']['found'])
    # ... and without a tag that can be read, what does not rest on where a picture lies still fails: a picture missing (the number), two
    # pictures exchanged (the order). The masters are encoded as the stage does and the tag's bytes are changed, as above
    wrong_lists = mf.fault_lists(rows)
    for name, word in (('dropped', '%d pictures, the declared list has %d' % (N - 1, N)), ('order', 'pictures that are not the declared ones: 2 other')):
        pics = wrong_lists[name][0]
        dest = top / ('untagged_%s.mp4' % name)
        assert master.encode(FF, mf._links(pics, top / ('in_untagged_' + name)), None, dest, len(pics), 20, fade=fade, width=1920, threads=THREADS)['rc'] == 0
        data = dest.read_bytes()
        assert data.count(b'x264 - core') >= 1
        dest.write_bytes(data.replace(b'x264 - core', b'y264 - core'))
        m = mf.compare(FF, dest, rows, 20, fade, 1920, work=top / ('cmp_untagged_' + name), keep_rows=False)
        assert m['encoder'] == {} and m['exact'] is False and m['ok'] is False and word in m['found'], (name, m['ok'], m['found'])
        assert all('px from the declared ones' not in t for t in m['found']) and 'NOT the declared film' in m['says'], (name, m['found'])
        print('  no tag that can be read, %s: FOUND (%s)' % (wrong_lists[name][1], word), flush=True)
    # in a scene: the delivery's sentence and the rows per shot say the same and no more
    shutil.copyfile(work / 'nonumber.mp4', run / 'film' / 'film_1080.mp4')
    got = mf.after_film(run, dict(master_frames=True), ff=FF, log=lambda *a: None)
    lack = json.loads((run / 'film' / 'delivery.json').read_text())['lacks']['master frames']
    (run / 'film' / 'film_1080.mp4').write_bytes(kept)
    assert got['ok'] is None and got['masters']['film_1080.mp4']['ok'] is None and got['masters']['film_4k.mp4']['ok'] is True, got['says']
    assert 'not shown to be the frames the film is declared to be' in lack['what'] and 'the content of each picture was not' in lack['what'], lack
    assert unsaid(lack['what']) and unsaid(lack['why']) and unsaid(got['says']) and 'NOT SHOWN' in lack['why'], lack
    assert [c['content'] for c in got['carry']] == [None, None] and all('was not shown to be these pictures' in c['why'] and unsaid(c['why']) for c in got['carry']), got['carry']
    (run / 'film' / 'masterframes.json').unlink()
    (run / 'film' / 'delivery.json').unlink()
    print('in the delivery: %s' % lack['what'], flush=True)
    # the stage's encode names the number of threads only when asked ...
    one = master.encode(FF, run / 'film' / 'seq' / '%06d.png', None, work / 'one.mp4', N, 20, fade=fade, width=1920, threads=3)
    assert one['rc'] == 0 and mf.encoder(work / 'one.mp4')['threads'] == 3 and mf.encoder(run / 'film' / 'film_1080.mp4')['threads'] == THREADS
    # ... and a master made as every stage makes it carries the number this machine gave it: whatever that is, the statement reads it
    # from the stream and makes the same packets again
    auto = master.encode(FF, run / 'film' / 'seq' / '%06d.png', None, work / 'auto.mp4', N, 20, fade=fade, width=1920)
    m = mf.compare(FF, work / 'auto.mp4', rows, 20, fade, 1920)
    assert auto['rc'] == 0 and m['exact'] is True and m['ok'] is True and m['encoder']['threads'] == m['encode']['threads'] >= 1, (m['says'], m.get('encoder'), m['encode'])
    print('a master made without a number of threads (this machine gave it %d): to the bit' % m['encoder']['threads'], flush=True)
    m = mf.compare(FF, run / 'film' / 'film_1080.mp4', rows, 20, None, 1920)                 # the stage's fades left out of the declaration
    assert m['exact'] is False and m['ok'] is not True and m['mapping']['blank'], (m['says'], m['mapping'])
    print('a declaration without the fades: exact %s, ok %s, pictures without content %s' % (m['exact'], m['ok'], m['mapping']['blank'][:4]), flush=True)

    # ---------------------------------------------------------------- 5. a film of several scenes: the list is its cut
    film = top / 'pool' / 'film' / 'film'
    film.mkdir(parents=True)
    parts = [dict(clip='A.S2', scene='sceneA', frames=N2 + 1, **{'from': 0, 'to': N2}), dict(clip='A.S1', scene='sceneA', frames=12, **{'from': 5, 'to': 16})]
    (film / 'edl.json').write_text(json.dumps(dict(clips=parts, frames=N2 + 13)))
    cut = mf.film_list(film, top / 'pool')
    assert [r['id'] for r in cut] == list(range(2000, 2000 + N2 + 1)) + list(range(1005, 1017)), [r['id'] for r in cut]
    pat = mf._links(cut, top / 'cutseq')
    rec = master.encode(FF, pat, None, film / 'film_1080.mp4', len(cut), 20, fade=master.fades(len(cut) / 24.0), width=1920, threads=THREADS)
    assert rec['rc'] == 0, rec
    m = mf.compare(FF, film / 'film_1080.mp4', cut, 20, master.fades(len(cut) / 24.0), 1920)
    assert m['ok'] is True and m['exact'] is True, m['says']
    whole = mf.cut(film, top / 'pool', ff=FF, log=lambda *a: None)
    assert whole['ok'] is True and whole['list']['kind'] == 'film' and [(g['result'], g['shot'], g['frames']) for g in whole['list']['shots']] == [
        ('frames:S2', 'A.S2', N2 + 1), ('frames:S1', 'A.S1', 12)], (whole['says'], whole['list'])
    assert [c['content'] for c in mf.carry(whole)] == [True, True]
    # the size of a film's masters is the first clip's contract's, as drivers/film.make_cut gives it to the stage's check
    assert (whole['list'].get('sizes') or {}).get('film_1080.mp4') == [1920, 1080] == whole['masters']['film_1080.mp4'].get('declared_size'), whole['list'].get('sizes')
    # the film's sentence is about the cut, never about the scenes' contracts, and names each scene's OWN statement beside it
    assert whole['list'].get('scenes') == dict(sceneA=dict(record=False, ok=None, what='no statement on record')), whole['list'].get('scenes')
    assert "are the cut's pictures" in whole['says'] and 'declared pictures' not in whole['says'] and "was not held against the scenes' contracts" in whole['says'], whole['says']
    assert mf.SOUND_NOT_HELD in whole['says'], whole['says']
    assert "Each scene's own statement: sceneA None (no statement on record)" in whole['says'] and whole['what'] is None, (whole['says'], whole['what'])
    shutil.copyfile(top / 'record.json', run / 'film' / 'masterframes.json')                  # the scene's own statement of section 2, on record: True
    again = mf.cut(film, top / 'pool', ff=FF, log=lambda *a: None)
    (run / 'film' / 'masterframes.json').unlink()
    assert again['ok'] is True and again['list']['scenes'] == dict(sceneA=dict(record=True, ok=True, what=None)) and again['what'] is None, again['list']['scenes']
    assert "Each scene's own statement: sceneA True" in again['says'], again['says']
    # a film cut from the scene whose plan is a frame short of its contract (2c: its own statement is on record, False): the cut's pictures to
    # the bit, and the film's sentence says that the scene's statement is False
    film2 = top / 'pool' / 'film2' / 'film'
    film2.mkdir(parents=True)
    (film2 / 'edl.json').write_text(json.dumps(dict(clips=[dict(clip='B.S1', scene='short', frames=24, **{'from': 3, 'to': 26})], frames=24)))
    cut2 = mf.film_list(film2, top / 'pool')
    assert [r['id'] for r in cut2] == list(range(1003, 1027)), [r['id'] for r in cut2]
    made = master.encode(FF, mf._links(cut2, top / 'cut2seq'), None, film2 / 'film_1080.mp4', len(cut2), 20, fade=master.fades(len(cut2) / 24.0), width=1920, threads=THREADS)
    assert made['rc'] == 0, made
    two = mf.cut(film2, top / 'pool', ff=FF, log=lambda *a: None)
    assert two['ok'] is True and two['masters']['film_1080.mp4']['exact'] is True, two['says']
    assert two['list']['scenes'] == dict(short=dict(record=True, ok=False, what='the film is not the frames the contract names')), two['list']['scenes']
    assert "Each scene's own statement: short False (the film is not the frames the contract names)" in two['says'], two['says']
    assert two['what'] == 'the statement of scene short is False' and 'declared pictures' not in two['says'], (two['what'], two['says'])
    print('a film of several scenes: %s' % two['says'], flush=True)
    read_by = mf.tested(run)
    assert sum(1 for r in cut if os.path.join('farm', 'out', Path(r['path']).name) in read_by) == len(cut) - 1   # the extra frame before the shot was never read by the proof
    m = mf.compare(FF, film / 'film_1080.mp4', rows, 20, fade, 1920)                          # held against the scene's own list it is another film
    assert m['ok'] is False and m['mapping']['counts'].get('other', 0) > 20, m['says']
    print('a cut of two shots with an extra frame: its own list passes to the bit; the scene\'s list does not (%s)' % m['found'][0][:90], flush=True)
    print('PASS', flush=True)
finally:
    shutil.rmtree(top, ignore_errors=True)
