# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Is a master the pictures its film is declared to be where the film holds prints of the graphics lane
(filmwork/masterframes.py; config `master_frames`, off by default)? With config `design` the film stage takes, for a
shot whose graphic was kept, the lane's print of each frame in the place of the farm's picture; `lanes/kept.json` is
the lane's index of those shots. On the small scene of tests/more/master_frames.py (made here by the same lines),
with prints and receipts of its first shot as kit/onpicture/onpic.py leaves them: the film is held against the
pictures its stage was given, to the bit, and its statement is never True (None, with the shots, the frames and
what was held of the prints; the rows per shot the same); so is a film of several scenes that takes the shot; the
run copied to another place holds its prints by their names inside the run; a print that cannot be held as the
lane's print of the tested picture (its receipt names another plate, its plate was exchanged, no receipt, no
print, "nothing printed" on another picture than its plate, a folder that is not in the run) is None "NOT SHOWN"
and no master is read; a print exchanged after the cut is found; the film of the farm's own pictures where the
stage was given the prints is found and its pictures are named as the version without the graphics; and where the
stage's own links are the farm's pictures of a shot the index names, no print is in the film; a farm picture of
such a shot that is not the picture the lane printed on (its print's receipt names another plate) is not held: no
verdict, by that digest and by no clock. The plate under a print exchanged after the stage reached the proof's
hand-out is False by the record of the pictures (filmwork/masterframes.py record_pictures), its frame named.

A run read WITHOUT the film stage's links (no film/seq) and with an index that names a shot: the film of the prints
reads as with the links (None, the sentence of a film that holds prints); the film of the farm's own pictures
reads no verdict (nothing tells whether the stage was given the prints), in a scene and in a film of several
scenes; a film that is neither list stays False; with the links there the film of the farm's own pictures where
the stage was given the prints stays False. LIMITS, printed and not asserted as right: the wrong film that this
rule gives no verdict (the lane was fine, the stage was given the prints, the master is without the graphics and
film/seq is gone: the same bytes on disk as the right film of a failed lane); and a copied run whose film stage
ran again in the copy (the links of the kept shot point at the print folder of the old place, the others into
the copy: two folders, and the statement reads False of a film that is its list to the bit).

Words: the sentence of a master that lies nearer to another version on disk counts encoded pictures and says
so, beside the number of files in which the two lists differ; "the film holds them without the graphics" is said
only where a master was shown to be that list; the sentence counts every print that cannot be held where the
record's list is cut at 200. Rows that were owed: a film/seq with more links than the list; a print that is a
link; a receipt that does not name its plate; the row of a shot whose print cannot be held says so; in a film of
several scenes the farm's own pictures are named as a version.

The tool a film is read with: the tree's own command on the right film with a site whose ffmpeg is not there
ends with 1 and says ok None, the tool's path named and the film NOT READ; with the tool there it ends with 0,
True; a tool that cannot be run or does not start: None; a file the tool ran on and could not read: False.

The scene, its masters and THREADS are those of tests/more/master_frames.py; what that file says of the encoder's
number of threads and of NOT MADE holds here too.

    python master_frames_prints.py TREE        exit 0 = pass, 3 = NOT MADE      (numpy and the static ffmpeg; no Blender)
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


top = Path(tempfile.mkdtemp(prefix='master_frames_prints-'))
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
        print('master_frames_prints: NOT MADE: %s' % ('the ffmpeg at hand (%s) cannot make the stage\'s encode: %s' % (FF, str(rec.get('error'))[-200:]) if rec['rc'] else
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

    # ---------------------------------------------------------------- 6. a shot whose pictures in the film are the graphics lane's prints
    # With config `design` the film stage takes, for a shot whose graphic was kept, the lane's print of each frame in the place of the
    # farm's picture; lanes/kept.json is the index the lane publishes of those shots. Such a film is held against the pictures its stage
    # was given, to the bit; a wrong master is found; and the statement is never True: where a print changed its picture is not measured
    runp = top / 'pool' / 'sceneP'
    shutil.copytree(run, runp, symlinks=True)
    lane_dir = runp / 'lanes' / 'printed' / 'S1'
    lane_dir.mkdir(parents=True)
    ON = list(range(5, N1 - 2))                                   # the frames of S1 a graphic lies on; on the others the print is the plate itself

    def receipt_of(f):
        return lane_dir / ('%04d.json' % (1000 + f))

    for f in range(1, N1 + 1):                                    # as kit/onpicture/onpic.py leaves a print and its receipt
        plate, dst = runp / 'farm' / 'out' / ('%04d.png' % (1000 + f)), lane_dir / ('%04d.png' % (1000 + f))
        if f in ON:
            img = picture(f - 1)
            img[20:44, 40:120] = (235, 235, 235)                  # the graphic: a bar of words
            png(dst, img)
        else:
            shutil.copyfile(plate, dst)
        receipt_of(f).write_text(json.dumps(dict(frame=1000 + f, shot='S1', f=f, sha256=digest(dst), kind='onpicture', printed=f in ON, plate_sha256=digest(plate))))
    (runp / 'lanes' / 'kept.json').write_text(json.dumps(dict(S1=dict(dir=str(lane_dir), says='THE WORDS', source='director'))))

    def link_p(prints_):
        """film/seq of the scene as sched.stage_film links it: the lane's prints of S1 (or, prints_ False, the farm's own pictures)."""
        for i, fid in enumerate(ids, 1):
            link = runp / 'film' / 'seq' / ('%06d.png' % i)
            link.unlink()
            os.symlink((lane_dir if prints_ and fid < 2000 else runp / 'farm' / 'out') / ('%04d.png' % fid), link)

    link_p(True)
    for old in (runp / 'film').glob('film_*.mp4'):
        old.unlink()
    real_p = runp / 'film' / 'film_1080.mp4'
    made = master.encode(FF, runp / 'film' / 'seq' / '%06d.png', runp / 'film' / 'sound.wav', real_p, N, 20, fade=fade, width=1920, threads=THREADS)
    assert made['rc'] == 0, made
    recp = mf.scene(runp, ff=FF, log=lambda *a: None)
    mp = recp['masters']['film_1080.mp4']
    # the master is the pictures its stage was given, to the bit; the statement is None and says why; it is never True
    assert mp['ok'] is True and mp['exact'] is True and recp['ok'] is None, (recp['ok'], mp['says'], recp['says'])
    assert recp['list']['prints'] == dict(S1=dict(dir=str(lane_dir), frames=N1, printed=len(ON))) and recp['list']['prints_unheld'] == [] and recp['list']['prints_not_taken'] == [], (
        recp['list']['prints'], recp['list']['prints_unheld'], recp['list']['prints_not_taken'])
    assert recp['list']['seq_is_list'] is True and recp['list']['tested'] == N and recp['list']['not_as_receipt'] == 0 and recp['list']['tested_not_listed'] == 0, recp['list']
    assert recp['list']['other_versions'] == ['plain', 'without the graphics'], recp['list']['other_versions']
    assert 'the pictures of every master (film_1080.mp4) are the pictures the film stage was given, through the declared steps, to the bit' in recp['says'], recp['says']
    assert "for shot S1 the film stage took the graphics lane's printed pictures in the place of the farm's (lanes/kept.json)" in recp['says'], recp['says']
    assert "these are the lane's prints of the tested pictures (%d frames, a graphic on %d of them; each print is the file its receipt names" % (N1, len(ON)) in recp['says'], recp['says']
    assert 'Where a print changed its picture was not compared: the film is NOT SHOWN to be the frames the proof read' in recp['says'], recp['says']
    assert 'the list has every picture the proof read (%d), %d of them as the lane\'s prints of them' % (N, N1) in recp['says'], recp['says']
    assert 'are the declared pictures' not in recp['says'] and mf.SOUND_NOT_HELD in recp['says'], recp['says']
    assert recp['what'] == ("the film holds the graphics lane's prints of the tested pictures: the masters are the pictures the film stage was given, to the bit; "
                            "where a print changed its picture was not compared"), recp['what']
    # a shot's identity stays that of the FARM's frames (what the dependency records name); per shot: S1 None with the reason, S2 True
    want = [[1000 + f, digest(runp / 'farm' / 'out' / ('%04d.png' % (1000 + f)))] for f in range(1, N1 + 1)]
    assert recp['list']['shots'][0]['is'] == hashlib.sha256(json.dumps(want, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    assert recp['list']['shots'][0].get('prints') == N1 and 'prints' not in recp['list']['shots'][1], recp['list']['shots']
    cp = mf.carry(recp)
    assert [(c['result'], c['content'], c['prints'], c['tested']) for c in cp] == [('frames:S1', None, N1, N1), ('frames:S2', True, 0, N2)], cp
    assert "the film holds the graphics lane's prints of these pictures (%d of %d)" % (N1, N1) in cp[0]['why'] and 'was not compared' in cp[0]['why'] and 'why' not in cp[1], cp
    print('a scene whose shot is in the film as the lane\'s prints: %s' % recp['says'][:330], flush=True)
    # with the key on: the record, and the delivery's line (the film is not shown to be the tested frames, and the line says why)
    got = mf.after_film(runp, dict(master_frames=True), ff=FF, log=lambda *a: None)
    assert (runp / 'film' / 'delivery.json').is_file(), ('the delivery has no line for a film that holds prints', got['ok'], got.get('what'))
    lacks = json.loads((runp / 'film' / 'delivery.json').read_text())['lacks']
    assert got['ok'] is None and [c['content'] for c in got['carry']] == [None, True] and lacks['master frames']['what'] == recp['what'] + mf.PICTURES_ONLY, lacks
    (runp / 'film' / 'masterframes.json').unlink()
    (runp / 'film' / 'delivery.json').unlink()

    # a film of several scenes that takes the kept shot (drivers/film.clips_of takes its prints): the same, in the cut's words
    film3 = top / 'pool' / 'film3' / 'film'
    film3.mkdir(parents=True)
    (film3 / 'edl.json').write_text(json.dumps(dict(clips=[dict(clip='P.S1', scene='sceneP', frames=N1, **{'from': 1, 'to': N1}),
                                                           dict(clip='P.S2', scene='sceneP', frames=12, **{'from': 3, 'to': 14})], frames=N1 + 12)))
    pics3 = [lane_dir / ('%04d.png' % (1000 + f)) for f in range(1, N1 + 1)] + [runp / 'farm' / 'out' / ('%04d.png' % (2000 + f)) for f in range(3, 15)]
    made = master.encode(FF, mf._links([str(x) for x in pics3], top / 'cut3seq'), None, film3 / 'film_1080.mp4', len(pics3), 20, fade=master.fades(len(pics3) / 24.0), width=1920,
                         threads=THREADS)
    assert made['rc'] == 0, made
    three = mf.cut(film3, top / 'pool', ff=FF, log=lambda *a: None)
    assert three['ok'] is None and three['masters']['film_1080.mp4']['ok'] is True and three['masters']['film_1080.mp4']['exact'] is True, three['says']
    assert three['list']['prints'] == {'P.S1': dict(dir=str(lane_dir), frames=N1, printed=len(ON))} and three['list']['prints_unheld'] == [], three['list']['prints']
    assert "are the pictures the cut was given, through the declared steps, to the bit; for clip P.S1 the cut took the graphics lane's printed pictures" in three['says'], three['says']
    assert "these are the lane's prints of the farm's pictures" in three['says'] and "the film is NOT SHOWN to be the cut's farm pictures" in three['says'], three['says']
    assert [(c['shot'], c['content'], c['prints']) for c in mf.carry(three)] == [('P.S1', None, N1), ('P.S2', True, 0)], mf.carry(three)
    print('a film of several scenes with that shot: %s' % three['says'][:200], flush=True)

    # the run copied to another place and the old place gone: the index names the old place, and the prints are held by their names inside the run
    runq = top / 'elsewhere' / 'sceneP'
    shutil.copytree(runp, runq, symlinks=True)
    os.rename(runp, top / 'pool' / 'sceneP.gone')
    try:
        recq = mf.scene(runq, ff=FF, log=lambda *a: None)
    finally:
        os.rename(top / 'pool' / 'sceneP.gone', runp)
    assert recq['ok'] is None and recq['masters']['film_1080.mp4']['exact'] is True and recq['list']['prints_unheld'] == [] and recq['list']['seq_is_list'] is True, (
        recq['says'], recq['list']['prints_unheld'], recq['list']['seq_is_list'])
    assert recq['list']['prints']['S1'] == dict(dir=str(lane_dir), frames=N1, printed=len(ON)) and recq['list']['seq_from'] == str(runp), (recq['list']['prints'], recq['list']['seq_from'])
    print('the same scene copied to another place, the old place gone: ok %s, its prints held by their names inside the run' % recq['ok'], flush=True)

    # a print that cannot be held as the lane's print of the tested picture: None "NOT SHOWN", and no master is read (no encode is made)
    def unheld_of(word, why_, change, undo):
        change()
        try:
            r_ = mf.scene(runp, ff=FF, log=lambda *a: None)
        except Exception as e:                                    # the statement gives its word of such a print; it does not break on it
            raise AssertionError((word, 'the statement breaks on a print that cannot be held', repr(e)))
        finally:
            undo()
        assert r_['ok'] is None and r_['masters'] == {} and len(r_['list']['prints_unheld']) == 1 and r_['list']['prints_unheld'][0][:2] == ['S1', 6], (word, r_['ok'], r_['list']['prints_unheld'])
        assert why_ in r_['list']['prints_unheld'][0][2] and 'S1 f6: ' + why_ in r_['says'] and 'NOT SHOWN; no master was read' in r_['says'], (word, r_['says'])
        assert 'cannot be held as the lane\'s prints of the tested pictures' in r_['says'] and 'to the bit' not in r_['says'], (word, r_['says'])
        assert r_['what'] == 'a print of the graphics lane cannot be held as the print of the tested picture: no master was read', (word, r_['what'])
        # the row of each shot says why it has no verdict: the print that cannot be held, not only that no master was read
        assert [c['content'] for c in mf.carry(r_)] == [None, None] and all(
            c['why'] == "a print of the graphics lane cannot be held as the print of the farm's picture: no master was read" for c in mf.carry(r_)), (word, mf.carry(r_))
        print('  a print %s: None, "%s"' % (word, why_), flush=True)

    rc6, pr6, pl6 = receipt_of(6), lane_dir / '1006.png', runp / 'farm' / 'out' / '1006.png'
    held_rc, held_pl = rc6.read_text(), pl6.read_bytes()
    doc6 = json.loads(held_rc)
    unheld_of('whose receipt names another plate', "the receipt of its print names another plate than the farm's picture",
              lambda: rc6.write_text(json.dumps(dict(doc6, plate_sha256='f' * 64))), lambda: rc6.write_text(held_rc))
    # the plate under a print exchanged after it was printed. The exchange is after the record of the pictures at the hand-out too: the farm's
    # picture is then not the recorded one, and the statement is False with the frame named (no master is read: the print is not held either)
    pl6.write_bytes((runp / 'farm' / 'plain' / '1006.png').read_bytes())
    try:
        r_ = mf.scene(runp, ff=FF, log=lambda *a: None)
    finally:
        pl6.write_bytes(held_pl)
    assert r_['ok'] is False and r_['masters'] == {} and r_['list']['prints_unheld'] == [['S1', 6, "the receipt of its print names another plate than the farm's picture"]], (
        r_['ok'], r_['list']['prints_unheld'], r_['says'])
    assert r_['list']['handed']['differ'] == [['S1', 6]] and '1 of the %d listed pictures is not the picture recorded when the stage first reached the proof\'s hand-out' % N in r_['says'] \
        and 'shot S1 frame 6' in r_['says'] and 'to the bit' not in r_['says'], (r_['list']['handed'], r_['says'])
    assert r_['what'] == "pictures of the list are not those recorded at the proof's hand-out", r_['what']
    assert [c['content'] for c in mf.carry(r_)] == [False, None] and 'frame 6 of this shot is not the picture recorded' in mf.carry(r_)[0]['why'], mf.carry(r_)
    print('  a print whose plate was exchanged after it was printed (and after the record of the pictures at the hand-out): False, the frame named', flush=True)
    # ... and exchanged BEFORE the stage reached the hand-out (the record is then of the exchanged picture): the print is of another plate, None
    held_record = (runp / 'film' / mf.HANDED).read_text()

    def exchange_before():
        pl6.write_bytes((runp / 'farm' / 'plain' / '1006.png').read_bytes())
        (runp / 'film' / mf.HANDED).unlink()
        assert mf.record_pictures(runp, dict(master_frames=True), log=lambda *a: None)['pictures']['farm/out/1006.png'] == digest(pl6)

    def exchange_back():
        pl6.write_bytes(held_pl)
        (runp / 'film' / mf.HANDED).write_text(held_record)
    unheld_of('whose plate was exchanged after it was printed, before the stage reached the hand-out', "the receipt of its print names another plate than the farm's picture",
              exchange_before, exchange_back)
    unheld_of('without a receipt', 'its print has no receipt', lambda: os.rename(rc6, str(rc6) + '.away'), lambda: os.rename(str(rc6) + '.away', rc6))
    unheld_of('that is not there', 'its print is not there', lambda: os.rename(pr6, str(pr6) + '.away'), lambda: os.rename(str(pr6) + '.away', pr6))

    def print_a_link():                                           # the print's own bytes behind a link: the lane writes files, a link is not its print
        os.rename(pr6, str(pr6) + '.real')
        os.symlink(str(pr6) + '.real', pr6)

    def print_a_file():
        pr6.unlink()
        os.rename(str(pr6) + '.real', pr6)
    unheld_of('that is a link to a file of the print\'s own bytes', 'its print is not there', print_a_link, print_a_file)
    unheld_of('whose receipt names the print and not its plate', 'its print has no receipt',
              lambda: rc6.write_text(json.dumps({k: v for k, v in doc6.items() if k != 'plate_sha256'})), lambda: rc6.write_text(held_rc))
    unheld_of('whose receipt says nothing was printed, and that is not its plate', 'the receipt of its print says that nothing was printed on it and names another picture than its plate',
              lambda: rc6.write_text(json.dumps(dict(doc6, printed=False))), lambda: rc6.write_text(held_rc))
    away = top / 'not_the_run' / 'S1'
    shutil.copytree(lane_dir, away)
    kept_text = (runp / 'lanes' / 'kept.json').read_text()
    (runp / 'lanes' / 'kept.json').write_text(json.dumps(dict(S1=dict(dir=str(away), says='THE WORDS', source='director'))))
    try:
        r_ = mf.scene(runp, ff=FF, log=lambda *a: None)
    finally:
        (runp / 'lanes' / 'kept.json').write_text(kept_text)
    assert r_['ok'] is None and r_['masters'] == {} and len(r_['list']['prints_unheld']) == N1 and 'the folder of its print is not in the run' in r_['says'], (r_['ok'], r_['says'])
    print('  a print in a folder that is not in the run: None, no master read', flush=True)

    # a print exchanged after the film was cut (its receipt left as it was): no longer the lane's print, and the film is not the list's pictures
    # the statement leaves nothing of its own behind: the folder it works in is gone when a master has been read, with other versions of the frames on
    # disk too (there the folder of a master that is the declared pictures to the bit stayed in the temp folder, with two encodes of the film in it)
    tmp_ = top / 'tmp_own'
    tmp_.mkdir()
    held_tmp, tempfile.tempdir = tempfile.tempdir, str(tmp_)
    try:
        r_ = mf.scene(runp, ff=FF, masters=['film_1080.mp4'], log=lambda *a: None)
    finally:
        tempfile.tempdir = held_tmp
    assert r_['masters']['film_1080.mp4']['exact'] is True and r_['list']['other_versions'] == ['plain', 'without the graphics'], (r_['says'], r_['list']['other_versions'])
    # (the row's ground: both versions were encoded and read, and the last picture of this master lies at 0 from the encode of the declared ones)
    assert r_['masters']['film_1080.mp4']['rows'][-1]['version_own'] == {'plain': 0.0, 'without the graphics': 0.0}, r_['masters']['film_1080.mp4']['rows'][-1]
    left_ = sorted(p.name for p in tmp_.iterdir())
    assert not left_, left_
    print('a master read with other versions of its frames on disk: nothing of the statement is left in the temp folder', flush=True)
    held_pr = pr6.read_bytes()
    pr6.write_bytes(held_pl)
    try:
        r_ = mf.scene(runp, ff=FF, log=lambda *a: None)
    finally:
        pr6.write_bytes(held_pr)
    assert r_['ok'] is False and r_['list']['not_as_receipt'] == 1 and r_['list']['prints_unheld'] == [] and r_['masters']['film_1080.mp4']['exact'] is False, (r_['ok'], r_['says'])
    assert 'are not the files their receipts name' in r_['says'] and mf.carry(r_)[0]['content'] is False, r_['says']
    print('a print exchanged after the cut: %s' % r_['says'][:150], flush=True)

    # a wrong master: the film of the farm's own pictures where the stage was given the prints (the graphics are not in it): FOUND, by name
    plainly_ = master.encode(FF, mf._links(mf.scene_list(runp), top / 'p_plain_seq'), runp / 'film' / 'sound.wav', top / 'p_plain.mp4', N, 20, fade=fade, width=1920, threads=THREADS)
    assert plainly_['rc'] == 0, plainly_
    held_m = real_p.read_bytes()
    real_p.write_bytes((top / 'p_plain.mp4').read_bytes())
    r_ = mf.scene(runp, ff=FF, log=lambda *a: None)
    mw = r_['masters']['film_1080.mp4']
    assert r_['ok'] is False and mw['ok'] is False and mw['exact'] is False, (r_['ok'], mw['says'])
    named = [x['k'] for x in mw['rows'] if x.get('version') == 'without the graphics']
    assert len([k for k in named if k in ON]) >= len(ON) - 4 and mw['mapping']['counts'].get('version', 0) >= len(named), (named, mw['mapping']['counts'])
    # the sentence counts what it counts: encoded pictures that lie nearer to the other version's encode, beside the files in which the two lists differ
    # (the frames a graphic lies on); it does not call that many pictures "not the declared ones"
    assert mw['mapping']['version_of'] == {'without the graphics': len(named)} and (mw.get('versions_differ') or {}).get('without the graphics') == len(ON), (
        mw['mapping']['version_of'], mw.get('versions_differ'))
    assert ('film_1080.mp4: %d of %d pictures are nearest to the declared picture of their own place and no nearer to another version on disk; NOT the declared film: ' % (
        sum(mw['mapping']['counts'].get(k, 0) for k in ('same', 'alike', 'encode')), N)) in mw['says'], mw['says']
    assert ('%d of its %d pictures lie nearer to the encode of another version of the frames that is on disk (without the graphics) than to the encode of the declared ones; '
            'that version differs from the declared list in %d of %d pictures (the first number counts encoded pictures' % (len(named), N, len(ON), N)) in mw['says'], mw['says']
    assert 'pictures that are not the declared ones' not in mw['says'] and mf.carry(r_)[0]['content'] is False, mw['says']
    print('the film of the farm\'s own pictures where the stage was given the prints: FOUND, %d of the %d pictures a graphic lies on named as the version without the graphics' % (
        len([k for k in named if k in ON]), len(ON)), flush=True)
    # ... and the same film where the stage's own links are the farm's pictures of that shot (the lane failed and the scene went on without it):
    # no print is in this film; it is the tested frames to the bit, and the record says what the index names
    link_p(False)
    r_ = mf.after_film(runp, dict(master_frames=True), ff=FF, log=lambda *a: None)
    # the True this rule keeps must come with a line in the delivery: no line (no film/delivery.json) fails this row by its own assert
    assert (runp / 'film' / 'delivery.json').is_file(), ('the delivery has no line for a kept shot whose prints were not taken (prints_not_taken)', r_['ok'], r_.get('what'))
    lacks = json.loads((runp / 'film' / 'delivery.json').read_text())['lacks']
    # ... and ONE link of that shot that is not the farm's picture: the rule does not hold, the shot is taken for printed as the index says,
    # and the film is never True by it (the stage's links are then not the list's)
    six = runp / 'film' / 'seq' / '000006.png'
    six.unlink()
    os.symlink(lane_dir / '1006.png', six)
    one = mf.scene(runp, ff=FF, log=lambda *a: None)
    link_p(True)
    real_p.write_bytes(held_m)
    (runp / 'film' / 'masterframes.json').unlink()
    (runp / 'film' / 'delivery.json').unlink()
    assert one['ok'] is False and one['list']['prints_not_taken'] == [] and one['list']['prints'].get('S1', {}).get('frames') == N1 and one['list']['seq_is_list'] is False, (
        one['ok'], one['list']['prints_not_taken'], one['list']['prints'], one['list']['seq_is_list'], one['says'][:300])
    assert 'prints_not_taken' not in str(one['what']) and 'are not the declared list' in one['says'], (one['what'], one['says'][:300])
    assert r_['ok'] is True and r_['list']['prints'] == {} and r_['list']['prints_not_taken'] == ['S1'] and r_['list']['seq_is_list'] is True, (r_['ok'], r_['says'], r_['list']['prints'])
    # the True this rule keeps is a True with a line in the delivery: what the index names and what the film holds
    assert r_['what'] == ("the graphics lane's index names S1 as kept, and the stage's own links are the farm's pictures of it: the film holds them without the graphics "
                          "(prints_not_taken)") and lacks['master frames']['what'] == r_['what'] + mf.PICTURES_ONLY, (r_['what'], lacks)
    assert "the graphics lane's index names S1 as kept, and the stage's own links are the farm's pictures of it: the film holds them without the graphics" in r_['says'], r_['says']
    assert [c['content'] for c in mf.carry(r_)] == [True, True] and 'are the declared pictures through the declared steps, to the bit' in r_['says'], r_['says']
    print('the index names a kept shot and the stage linked the farm\'s own pictures: no print in the film, ok %s, and the delivery says so; one link that is not the farm\'s: ok %s' % (
        r_['ok'], one['ok']), flush=True)
    assert digest(real_p) == hashlib.sha256(held_m).hexdigest(), 'the master was not put back'

    # ... and where one of the farm's pictures of that shot is not the picture the lane printed on (exchanged after the lane's print, its own receipt
    # written again; the stage linked the farm's own pictures and the film is the encode of them): the lane's print lies there and its receipt names
    # another plate. No verdict, by that digest: no clock is asked (the exchanged picture is given a time before the proof's list, `changed` 0)
    rcf6 = pl6.with_suffix('.json')
    older = (runp / 'proof' / 'SPEC.json').stat().st_mtime - 10  # the exchanged picture and its receipt carry a time before the proof's list: the clock sees nothing
    held_rcf, times = rcf6.read_text(), (older, older)
    link_p(False)
    try:
        pl6.write_bytes((runp / 'farm' / 'plain' / '1006.png').read_bytes())
        rcf6.write_text(json.dumps(dict(json.loads(held_rcf), sha256=digest(pl6))))
        os.utime(pl6, times)
        os.utime(rcf6, times)
        made = master.encode(FF, mf._links(mf.scene_list(runp), top / 'p_other_seq'), runp / 'film' / 'sound.wav', real_p, N, 20, fade=fade, width=1920, threads=THREADS)
        assert made['rc'] == 0, made
        after = mf.scene(runp, ff=FF, log=lambda *a: None)       # exchanged after the stage reached the hand-out: False by the record of the pictures
        (runp / 'film' / mf.HANDED).unlink()                     # exchanged before it: the record is of the exchanged picture, and holds it
        assert mf.record_pictures(runp, dict(master_frames=True), log=lambda *a: None)['frames'] == N
        r_ = mf.scene(runp, ff=FF, log=lambda *a: None)
    finally:
        pl6.write_bytes(held_pl)
        rcf6.write_text(held_rcf)
        (runp / 'film' / mf.HANDED).write_text(held_record)
        real_p.write_bytes(held_m)
        link_p(True)
    other = [['S1', 6, "the receipt of the lane's print of it names another plate than the farm's picture"]]
    assert r_['masters']['film_1080.mp4']['ok'] is True and r_['masters']['film_1080.mp4']['exact'] is True and r_['list']['not_as_receipt'] == 0 and r_['list']['changed'] == 0, (
        r_['masters']['film_1080.mp4']['says'], r_['list']['not_as_receipt'], r_['list']['changed'])
    assert r_['ok'] is None and r_['list']['prints_not_taken'] == ['S1'] and r_['list'].get('prints_not_taken_other') == other and r_['list']['handed']['differ'] == [], (
        'a farm picture that is not the one the lane printed on is held', r_['ok'], r_['list'].get('prints_not_taken_other'), r_['says'])
    assert "1 of the farm's pictures the film holds is not the picture the graphics lane printed on (shot S1 frame 6" in r_['says'] and 'NOT SHOWN' in r_['says'], r_['says']
    assert 'is not the one the graphics lane printed on' in r_['what'] and '(prints_not_taken)' in r_['what'], r_['what']
    assert [c['content'] for c in mf.carry(r_)] == [None, True] and 'frame 6 of this shot is not the picture the graphics lane printed on' in mf.carry(r_)[0]['why'], mf.carry(r_)
    assert after['ok'] is False and after['list']['handed']['differ'] == [['S1', 6]] and after['list'].get('prints_not_taken_other') == other and 'shot S1 frame 6' in after['says'], (
        after['ok'], after['list']['handed'], after['says'])
    print('the stage linked the farm\'s own pictures and one of them is not the picture the lane printed on: ok %s (exchanged before the stage reached the hand-out), '
          'ok %s (after it)' % (r_['ok'], after['ok']), flush=True)
    assert digest(real_p) == hashlib.sha256(held_m).hexdigest() and digest(pl6) == hashlib.sha256(held_pl).hexdigest(), 'the master or the picture was not put back'

    # ---------------------------------------------------------------- 7. a run read without the film stage's links (no film/seq)
    # The stage writes which pictures it was given nowhere but in its links. Without them a shot the index names is listed as the lane's
    # prints, as the index says, and nothing tells whether the stage was given them: it takes the farm's own pictures where the lane failed.
    # A master that is not the list with the prints is then held against the farm's own pictures too
    seq_dir, M1 = runp / 'film' / 'seq', 'film_1080.mp4'

    def no_seq(master_bytes):
        """The statement of the scene read without film/seq, its master those bytes."""
        os.rename(seq_dir, str(seq_dir) + '.away')
        real_p.write_bytes(master_bytes)
        try:
            return mf.scene(runp, ff=FF, log=lambda *a: None)
        finally:
            real_p.write_bytes(held_m)
            os.rename(str(seq_dir) + '.away', seq_dir)

    r_ = no_seq(held_m)                                           # the film of the prints: as with the links (None, the sentence of a film that holds prints)
    assert r_['ok'] is None and r_['list']['no_links'] is True and r_['list']['seq_is_list'] is None and r_['masters'][M1]['exact'] is True and r_['masters'][M1]['ok'] is True \
        and 'no_links' not in r_['masters'][M1] and r_['what'] == recp['what'], (r_['ok'], r_['list']['seq_is_list'], r_['what'], r_['says'][:300])
    r_ = no_seq((top / 'p_plain.mp4').read_bytes())               # the film of the farm's own pictures (the lane failed, the scene went on with them): no verdict
    mn = r_['masters'][M1]
    assert r_['ok'] is None and mn['ok'] is None and (mn.get('no_links') or {}).get('farm_ok') is True and mn['no_links']['farm_exact'] is True, (
        r_['ok'], mn['ok'], mn.get('no_links'), r_['says'][:400])
    assert ("film_1080.mp4: NOT SHOWN: the run has no links of the film stage (film/seq), and nothing else tells whether the stage was given the graphics lane's prints or the "
            "farm's own pictures. Held against the farm's own pictures: its packets are those of a fresh encode of them, to the bit. Held against the list with the lane's "
            "prints it is not that list (") in r_['says'], r_['says']
    assert r_['what'] == ("the run has no links of the film stage (film/seq): nothing tells whether the stage was given the graphics lane's prints or the farm's own pictures, "
                          "and a master was not found to differ from the farm's own"), r_['what']
    cn = mf.carry(r_)
    assert [c['content'] for c in cn] == [None, None] and all(c['why'] == (
        "the run has no links of the film stage (film/seq): nothing tells whether the stage was given the graphics lane's prints or the farm's own pictures, and a master "
        "(film_1080.mp4) was not found to differ from the farm's own") for c in cn), cn
    print('a run read without film/seq, the index names S1: the film of the prints ok None (as with the links); the film of the farm\'s own pictures ok %s: %s' % (
        r_['ok'], r_['what']), flush=True)
    print('LIMIT (named, not closed): the same bytes are left by a WRONG film: the lane was fine, the stage was given the prints, the master is without the graphics and '
          'film/seq is gone. It reads no verdict here (False before this rule), never True; nothing on this line catches it', flush=True)
    # a film that is neither list (the prints on some frames of the shot, the farm's own pictures on the others): False, as before
    mix = [dict(r) for r in mf.scene_list(runp)]
    for r in mix:
        if r['shot'] == 'S1' and r['f'] in ON[:len(ON) // 2]:
            r['path'] = str(lane_dir / Path(r['path']).name)
    made = master.encode(FF, mf._links(mix, top / 'p_mix_seq'), runp / 'film' / 'sound.wav', top / 'p_mix.mp4', N, 20, fade=fade, width=1920, threads=THREADS)
    assert made['rc'] == 0, made
    r_ = no_seq((top / 'p_mix.mp4').read_bytes())
    assert r_['ok'] is False and r_['masters'][M1]['ok'] is False and 'no_links' not in r_['masters'][M1] and r_['what'] == 'a master is not the frames the film is declared to be', (
        r_['ok'], r_['masters'][M1].get('no_links'), r_['what'], r_['says'][:400])
    print('  a film that is neither list (prints on %d frames of S1, the farm\'s own on the rest): ok %s' % (len(ON) // 2, r_['ok']), flush=True)
    # the same for a film of several scenes: without the cut's links no verdict; with links that say the cut was given the prints, False as before
    farm3 = [runp / 'farm' / 'out' / ('%04d.png' % (1000 + f)) for f in range(1, N1 + 1)] + pics3[N1:]
    made = master.encode(FF, mf._links([str(x) for x in farm3], top / 'cut3farm'), None, top / 'cut3farm.mp4', len(pics3), 20, fade=master.fades(len(pics3) / 24.0), width=1920,
                         threads=THREADS)
    assert made['rc'] == 0, made
    held3 = (film3 / M1).read_bytes()
    (film3 / M1).write_bytes((top / 'cut3farm.mp4').read_bytes())
    try:
        f_ = mf.cut(film3, top / 'pool', ff=FF, log=lambda *a: None)
        (film3 / 'seq').mkdir()
        for i, x in enumerate(pics3, 1):
            os.symlink(x, film3 / 'seq' / ('%06d.png' % i))
        g_ = mf.cut(film3, top / 'pool', ff=FF, log=lambda *a: None)
    finally:
        (film3 / M1).write_bytes(held3)
        shutil.rmtree(film3 / 'seq', ignore_errors=True)
    assert f_['ok'] is None and f_['list']['no_links'] is True and (f_['masters'][M1].get('no_links') or {}).get('farm_exact') is True and 'has no links of the film stage' in f_['what'], (
        f_['ok'], f_['masters'][M1].get('no_links'), f_['what'], f_['says'][:400])
    assert [c['content'] for c in mf.carry(f_)] == [None, None], mf.carry(f_)
    assert g_['ok'] is False and g_['list']['no_links'] is False and g_['list']['seq_is_list'] is True and g_['masters'][M1]['ok'] is False and 'no_links' not in g_['masters'][M1], (
        g_['ok'], g_['list']['seq_is_list'], g_['masters'][M1].get('no_links'), g_['says'][:400])
    # ... and its pictures are named as the version without the graphics, in the cut's sentence as in a scene's
    gv = g_['masters'][M1]
    assert g_['list']['other_versions'] == ['without the graphics'] and gv['mapping']['version_of'].get('without the graphics', 0) >= len(ON) - 4 \
        and gv.get('versions_differ') == {'without the graphics': len(ON)}, (g_['list']['other_versions'], gv['mapping']['version_of'], gv.get('versions_differ'))
    assert ('lie nearer to the encode of another version of the frames that is on disk (without the graphics) than to the encode of the declared ones; that version differs '
            'from the declared list in %d of %d pictures' % (len(ON), len(pics3))) in g_['says'], g_['says']
    print('a film of several scenes read without its links, its master the farm\'s own pictures: ok %s; with links that say the cut was given the prints: ok %s' % (
        f_['ok'], g_['ok']), flush=True)

    # ---------------------------------------------------------------- 8. LIMIT: a copied run whose film stage ran again in the copy
    # The links of the kept shot point at the print folder as the lane's record holds it (the OLD place), the others into the copy's farm/out:
    # two folders. linked() wants one folder for all links and reads False, of a film that is its list to the bit. Named, not cured; the row
    # asserts that the master is the list and that the statement is not True, and prints the word
    runc = top / 'copied' / 'sceneP'
    shutil.copytree(runp, runc, symlinks=True)
    for i, fid in enumerate(ids, 1):
        link = runc / 'film' / 'seq' / ('%06d.png' % i)
        link.unlink()
        os.symlink((lane_dir if fid < 2000 else runc / 'farm' / 'out') / ('%04d.png' % fid), link)
    two = mf.scene(runc, ff=FF, log=lambda *a: None)
    assert two['masters'][M1]['ok'] is True and two['masters'][M1]['exact'] is True and two['list']['prints'].get('S1', {}).get('frames') == N1 and two['ok'] is not True, (
        two['ok'], two['masters'][M1]['says'], two['list']['prints'])
    assert 'a master is not the frames' not in str(two['what']), two['what']      # no master is wrong here: the short word must not say one is
    print('LIMIT (named, not cured): a copied run whose film stage ran again in the copy (the kept shot\'s links at the old place, the others in the copy): '
          'the master is its list to the bit, seq_is_list %s, ok %s: %s' % (two['list']['seq_is_list'], two['ok'], two['what']), flush=True)

    # ---------------------------------------------------------------- 9. the tool a film is read with
    # The tree's own command on the right film (the scene without prints), with a site whose ffmpeg is not there: the film is not read, no
    # verdict, the tool's path named; the command ends with 1 (it ends with 0 for True alone)
    sys.path.insert(0, str(tree / 'tests' / 'more'))
    import _site_made  # noqa: E402
    import siteconf  # noqa: E402
    site_file, made_site = _site_made.write(top / 'site', siteconf.KINDS)
    gone = Path(made_site['tools']['ffmpeg'])
    gone.unlink()
    cmd = [sys.executable, '-B', str(tree / 'filmwork' / 'masterframes.py'), str(run), '--master', M1]

    def command(site):
        p_ = subprocess.run(cmd, env=dict(os.environ, C2V_SITE=str(site)), capture_output=True, text=True, timeout=900)
        try:
            return p_.returncode, json.loads(p_.stdout.strip().split('\n')[-1])
        except ValueError:
            raise AssertionError(('the command printed no record', p_.returncode, p_.stdout[-300:], p_.stderr[-600:]))

    rc0, last0 = command(site_file)
    not_there = 'the tool a film is read with (%s) is not there, or is no file that can be run' % gone
    assert rc0 == 1 and last0['ok'] is None and ('film_1080.mp4 was NOT READ: %s; no verdict is made of it' % not_there) in last0['says'], (rc0, last0)
    assert all(c['content'] is None and c['why'] == 'a master (film_1080.mp4) was not read: ' + not_there for c in last0['carry']), last0['carry']
    there = top / 'site' / 'site_there.json'
    there.write_text(json.dumps(dict(made_site, tools=dict(made_site['tools'], ffmpeg=FF))))
    rc1, last1 = command(there)
    assert rc1 == 0 and last1['ok'] is True and [c['content'] for c in last1['carry']] == [True, True], (rc1, last1)
    # ... a tool that is a file and cannot be run, and one that starts and ends with another code than 0: no verdict either
    no_x, fails = top / 'tool_no_x', top / 'tool_fails'
    no_x.write_text('#!/bin/sh\nexit 0\n')
    os.chmod(no_x, 0o644)
    fails.write_text('#!/bin/sh\nexit 3\n')
    os.chmod(fails, 0o755)
    for ff_, word in ((no_x, 'is not there, or is no file that can be run'), (fails, 'does not start (`-version` ends with 3)')):
        t_ = mf.scene(run, ff=str(ff_), masters=[M1], log=lambda *a: None)
        mt = t_['masters'][M1]
        assert t_['ok'] is None and mt['ok'] is None and mt['tool'] == str(ff_) and mt['not_read'] == 'the tool a film is read with (%s) %s' % (ff_, word) \
            and t_['what'] == 'a master was not read: ' + mt['not_read'], (t_['ok'], mt, t_['what'])
    # ... and a file the tool ran on and could not read: False, as before
    plain_m = run / 'film' / M1
    held_r = plain_m.read_bytes()
    plain_m.write_bytes(b'not a film ' * 400)
    try:
        bad_ = mf.scene(run, ff=FF, masters=[M1], log=lambda *a: None)
    finally:
        plain_m.write_bytes(held_r)
    assert bad_['ok'] is False and bad_['masters'][M1]['ok'] is False and 'not_read' not in bad_['masters'][M1] and 'film_1080.mp4 cannot be read as a film' in bad_['says'], (
        bad_['ok'], bad_['says'][:300])
    print('the command on the right film with a site whose ffmpeg is not there: exit %d, ok %s, "%s"; with the tool there: exit %d, ok %s; a tool that cannot be run or '
          'does not start: ok None; a file the tool could not read: ok %s' % (rc0, last0['ok'], not_there.replace(str(top), 'TMP'), rc1, last1['ok'], bad_['ok']), flush=True)

    # ---------------------------------------------------------------- 10. words, and rows that were owed
    # a film/seq with MORE links than the list: the links are not asked (their number is not the list's), the shot is listed as the index says,
    # and the statement is False by the links, in its sentence and in its short word
    link_p(False)
    extra = seq_dir / ('%06d.png' % (N + 1))
    os.symlink(runp / 'farm' / 'out' / ('%04d.png' % ids[-1]), extra)
    try:
        r_ = mf.scene(runp, ff=FF, log=lambda *a: None)
    finally:
        extra.unlink()
    assert r_['ok'] is False and r_['list']['seq_is_list'] is False and r_['list']['prints'].get('S1', {}).get('frames') == N1 and r_['list']['prints_not_taken'] == [], (
        r_['ok'], r_['list']['seq_is_list'], r_['list']['prints'], r_['list']['prints_not_taken'])
    assert r_['masters'][M1]['ok'] is True and r_['what'] == 'the pictures the film stage gave the encoder (film/seq) are not the declared list', (r_['masters'][M1]['says'], r_['what'])
    print('a film/seq with one link more than the list: the links are not asked, ok %s, "%s"' % (r_['ok'], r_['what']), flush=True)
    # "the film holds them without the graphics" is said only where a master was shown to be that list. Here the links are all the farm's and
    # the film holds the PRINTS of the shot (the master of the prints is left in place): no True, and neither the sentence nor the short word
    # says what the film holds
    r_ = mf.scene(runp, ff=FF, log=lambda *a: None)
    link_p(True)
    assert r_['ok'] is not True and r_['masters'][M1]['ok'] is not True and r_['list']['prints_not_taken'] == ['S1'] and r_['list']['prints'] == {}, (r_['ok'], r_['says'][:300])
    assert 'the film holds them without the graphics' not in r_['says'] and 'the film holds them without the graphics' not in str(r_['what']), (r_['what'], r_['says'])
    assert ("the graphics lane's index names S1 as kept, and the stage's own links are the farm's pictures of it (the links' word: no master was shown to be that list, and "
            "what the film holds of it is not said here)") in r_['says'] and '(prints_not_taken)' in r_['what'], (r_['what'], r_['says'])
    print('the links are the farm\'s and the film holds the prints: ok %s, and no sentence says that the film is without the graphics' % r_['ok'], flush=True)
    # the sentence counts EVERY print that cannot be held; the record's list holds the first 200 and the sentence says so (a shot of 240 frames
    # whose folder of prints is not in the run; no picture is needed: no master is read)
    runw = top / 'pool' / 'sceneW'
    (runw / 'farm').mkdir(parents=True)
    (runw / 'lanes').mkdir()
    (runw / 'farm' / 'plan.json').write_text(json.dumps(dict(groups=[dict(sid='S1', frames=240, length=240, pick=None, sha256='c' * 64)])))
    (runw / 'lanes' / 'kept.json').write_text(json.dumps(dict(S1=dict(dir=str(top / 'nowhere' / 'S1'), says='THE WORDS', source='director'))))
    w_ = mf.scene(runw, ff=FF, log=lambda *a: None)
    assert w_['ok'] is None and w_['masters'] == {} and w_['list'].get('prints_unheld_n') == 240 and len(w_['list']['prints_unheld']) == 200, (
        w_['ok'], w_['list'].get('prints_unheld_n'), len(w_['list']['prints_unheld']))
    assert "and 240 of them cannot be held as the lane's prints of the farm's pictures (S1 f1: the folder of its print is not in the run" in w_['says'] \
        and '; the record lists the first 200 of them)' in w_['says'] and '200 of them cannot be held' not in w_['says'], w_['says']
    print('a shot of 240 frames whose prints cannot be held: the sentence counts 240, the record lists the first 200 and the sentence says so', flush=True)
    print('PASS', flush=True)
finally:
    shutil.rmtree(top, ignore_errors=True)
