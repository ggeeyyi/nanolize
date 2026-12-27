# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Does a master whose packets are the declared film's also PRESENT them plainly (filmwork/masterframes.py; config
`master_frames`, off by default)? Equal packets say what a file holds; what a player shows of it the file also tells
beside them, in its index. On the small scene of tests/more/master_frames.py (made here by the same lines): the rule
itself, asked with made-up records; 53 kinds of file: the plain copy, 49 others that hold the packets of the delivered
master and tell a player something else of them (written into the index by hand, or by ffmpeg's own copy): none of the 49
may read True; and three that state what the rule lets pass (read True, and printed as NOT HELD). Among the 49 a second
sample entry (one the chunks use, one no chunk uses, one the table's count does not name) and headers that state less than
the samples hold, or, in the picture track, more: the sample entries are read whole and the stated lengths are held against
the samples, by a rounding that is never more than half a picture at the rate the stage's encoder is told, whatever scale
the file states (one tick a second, four, 24); and a sample entry that names another encoder (what another build of the
encoder writes): the sentence names the field that differs and none that is equal. And the limit of that bound, on a right
film of the first shot alone: restated at one tick a second it reads no verdict, never True. Seen in the
decode as ffmpeg's defaults give it: False, with what was found; told and not seen there: None, "NOT SHOWN", and the
sentence names what the file tells; and the delivered master exchanged for such a file, with the key on.

These rows were block 2f of tests/more/master_frames.py and are here as they were there, in a file of their own for
the clock alone: the one file took 739 to 841 s by itself, under the suite's limit of 900 s a test. The scene, its
masters and THREADS are those of that file (the lines that make them are the same lines); what that file says of
the encoder's number of threads and of NOT MADE holds here too.

    python master_frames_told.py TREE        exit 0 = pass, 3 = NOT MADE      (numpy and the static ffmpeg; no Blender)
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


top = Path(tempfile.mkdtemp(prefix='master_frames_told-'))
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
        print('master_frames_told: NOT MADE: %s' % ('the ffmpeg at hand (%s) cannot make the stage\'s encode: %s' % (FF, str(rec.get('error'))[-200:]) if rec['rc'] else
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

    # what block 2f took from the blocks before it in tests/more/master_frames.py: the scene's list (block 1) and the masters as the
    # stage left them (block 2 reads the same digests from the statement's record)
    rows = mf.scene_list(run)
    rec_sha = {name: digest(run / 'film' / name) for name in ('film_4k.mp4', 'film_1080.mp4')}

    # ---------------------------------------------------------------- 2f. the right packets in a file that a player shows otherwise
    # Equal packets say what a file holds. What a player shows of it the file also tells beside them, in its index. Each file below holds
    # the packets of the delivered master and tells a player something else of them (written into the index by hand, or by ffmpeg's own
    # copy): none may read True. Seen in the decode as ffmpeg's defaults give it: False, with what was found. Told and not seen there:
    # None, "NOT SHOWN", and the sentence names what the file tells. Like against like: the stage's own encode tells none of it.
    # First the rule itself, asked with made-up records (no file in these rows): equal packets are True only where the presentation was
    # read and is the plain one; a problem beside equal packets (a count, a time, the size, another decode) fails; what is told is not shown
    plain_ = dict(same=True, more=[], problem=None)
    for r_, want_ in ((dict(problems=[], exact=True, presentation=plain_), True),
                      (dict(problems=['3 pictures share their time with another'], exact=True, presentation=plain_), False),
                      (dict(problems=[], exact=True, presentation=dict(plain_, more=['a box the encode does not write'])), None),
                      (dict(problems=['another decode'], exact=True, presentation=dict(plain_, more=['a box the encode does not write'])), False),
                      (dict(problems=[], exact=True), None)):                                   # the presentation not read: not shown
        assert mf.verdict(r_) is want_ and r_['found'] == r_['problems'], (r_, want_)
    print('equal packets: True with a plain presentation; a problem beside them False; a file that tells more, or was not read, None', flush=True)
    real_m = run / 'film' / 'film_1080.mp4'
    of_master = masterpeak.picture_hash(real_m, FF)
    plainly = mf.fresh(FF, mf._links(rows, top / 'told_declared'), N, 1920, 1080, 20, fade, 1920, top / 'told_fresh', THREADS)
    assert plainly['rc'] == 0 and plainly['picture_sha256'] == of_master[0], plainly
    ix = plainly['index']
    assert ix['tracks'] == ['vide'] and ix['track'] == dict(enabled=True, in_movie=True, matrix=[1, 0, 0, 0, 1, 0, 0, 0, 1], width=1920.0, height=1080.0), ix
    assert ix['movie']['rate'] == 1.0 and ix['movie']['matrix'] == [1, 0, 0, 0, 1, 0, 0, 0, 1] and len(ix['edits']) == 1 and ix['entry']['kind'] == 'avc1', ix
    assert mf.tells(mf.index(real_m), ix) == [] and mf.index(real_m)['tracks'] == ['vide', 'soun'], (mf.tells(mf.index(real_m), ix), mf.index(real_m))
    for x_ in (ix, mf.index(real_m)):                            # a plain file: ONE sample entry, the one every chunk uses, and no header that states less than the samples hold
        assert x_.get('entries') and x_.get('lengths'), 'the index does not read the sample entries whole, or not the lengths the headers state'
        l_ = x_['lengths']
        assert (x_['entries']['said'], x_['entries']['found'], x_['entry_used']) == (1, 1, [1]) and x_['entry']['kind'] == 'avc1', (x_['entries'], x_['entry_used'])
        assert abs(l_['samples'] - N / 24.0) < 1e-9 and all(l_[h] is not None and l_[h] >= l_['samples'] - l_['tick'] for h in ('movie', 'track', 'media')), l_
        assert all(l_[h] <= l_['samples'] + min(l_['tick'], 0.5 / master.FPS) for h in ('track', 'media')), l_      # ... and none of the picture track's own two says more
    p = subprocess.run([FF, '-y', '-nostdin', '-v', 'error', '-i', str(real_m), '-c', 'copy', str(top / 'told_copy.mp4')], capture_output=True, text=True, timeout=600)
    assert p.returncode == 0, p.stderr[-300:]
    copy = (top / 'told_copy.mp4').read_bytes()                  # the same streams in a file whose index lies behind the packets: a change of it moves no packet

    def spots(b, *path):
        """[(start, start of the content, end)] of the boxes along a path of kinds in the bytes of an mp4: the first of each kind, or the
        n-th for (kind, n); the boxes of a sample entry `avc1` lie behind its 78 fixed bytes."""
        out, a, end = [], 0, len(b)
        for kind in path:
            kind, nth = kind if isinstance(kind, tuple) else (kind, 1)
            while True:
                assert a + 8 <= end, (path, kind)
                size, k = struct.unpack('>I4s', b[a:a + 8])
                assert 8 <= size <= end - a, (path, kind, size)
                nth -= k == kind.encode()
                if not nth:
                    break
                a += size
            out.append((a, a + 8, a + size))
            a, end = a + 8 + (8 if kind == 'stsd' else 78 if kind == 'avc1' else 0), a + size
        return out

    def grown(b, path, extra):
        """The file with the bytes `extra` put at the end of the last box of the path, and every box around them grown by their length."""
        at = spots(b, *path)
        out = bytearray(b)
        out[at[-1][2]:at[-1][2]] = extra
        for start, _, _ in at:
            struct.pack_into('>I', out, start, struct.unpack('>I', out[start:start + 4])[0] + len(extra))
        return bytes(out)

    def header(b, matrix=None, size=None, flags=None):
        """The file with numbers of its picture track's header written over: the matrix (nine numbers), [width, height], the flags."""
        c = spots(b, 'moov', 'trak', 'tkhd')[-1][1]
        o, out = c + (36 if b[c] == 1 else 24), bytearray(b)
        if matrix:
            out[o + 16:o + 52] = struct.pack('>9i', *[int(round(v * (1 << 30 if i % 3 == 2 else 1 << 16))) for i, v in enumerate(matrix)])
        if size:
            out[o + 52:o + 60] = struct.pack('>2I', size[0] << 16, size[1] << 16)
        if flags is not None:
            out[c + 1:c + 4] = flags.to_bytes(3, 'big')
        return bytes(out)

    def edits(b, entries):
        """The file with the edit list of its picture track made these entries [(duration, media time)], each at rate 1."""
        at = spots(b, 'moov', 'trak', 'edts', 'elst')
        c, end = at[-1][1], at[-1][2]
        assert b[c] == 0, 'an edit list of version %d' % b[c]
        new = b[c:c + 4] + struct.pack('>I', len(entries)) + b''.join(struct.pack('>Iihh', d, t, 1, 0) for d, t in entries)
        out = bytearray(b)
        out[c:end] = new
        for start, _, _ in at:
            struct.pack_into('>I', out, start, struct.unpack('>I', out[start:start + 4])[0] + len(new) - (end - c))
        return bytes(out)

    def box(kind, data):
        return struct.pack('>I4s', 8 + len(data), kind) + data

    def over(b, path, at, data):
        """The file with `data` written over the bytes at `at` of the content of the box at the path."""
        c = spots(b, *path)[-1][1]
        return b[:c + at] + data + b[c + at + len(data):]
    assert spots(copy, 'moov')[0][2] == len(copy) and copy[spots(copy, 'moov', 'trak', 'mdia', 'hdlr')[-1][1] + 8:][:4] == b'vide', 'the copy is not laid out as expected'
    c_ = spots(copy, 'moov', 'trak', 'edts', 'elst')[-1][1]
    assert copy[c_] == 0 and struct.unpack('>I', copy[c_ + 4:c_ + 8])[0] == 1, 'the muxer wrote another edit list than one entry'
    dur, first = struct.unpack('>Ii', copy[c_ + 8:c_ + 16])         # the one edit the muxer writes: the whole length, from the first picture
    tick = struct.unpack('>I', copy[spots(copy, 'moov', 'trak', 'mdia', 'mdhd')[-1][1] + 12:][:4])[0]      # the picture track's own ticks a second
    entry = ('moov', 'trak', 'mdia', 'minf', 'stbl', 'stsd', 'avc1')

    def entries(b, second=True, more=b'', colr=None, said=None, used=None, last=None):
        """The file with a SECOND sample entry in its picture track (the first again, with the boxes `more` at its end and the numbers
        `colr` (primaries, transfer, matrix) in its colour box); `said`: the number of entries the table states; `used`: the entry
        every row of the chunk table names; `last`: the entry its last chunks name alone (a row is added where the table has one)."""
        table, first = spots(b, *entry[:-1])[-1], spots(b, *entry)[-1]
        out = bytearray(b)
        if second:
            e = bytearray(b[first[0]:first[2]])
            if colr:
                a_ = 8 + 78                                      # the boxes of the entry lie behind its 78 fixed bytes
                while e[a_ + 4:a_ + 8] != b'colr':
                    a_ += struct.unpack('>I', e[a_:a_ + 4])[0]
                    assert a_ + 8 <= len(e), 'the sample entry has no colour box'
                assert bytes(e[a_ + 8:a_ + 12]) == b'nclx', 'a colour box of another kind'
                e[a_ + 12:a_ + 18] = struct.pack('>3H', *colr)
            e += more
            struct.pack_into('>I', e, 0, len(e))
            out = bytearray(grown(b, entry[:-1], bytes(e)))
        if said is not None:
            struct.pack_into('>I', out, table[1] + 4, said)
        path = entry[:-2] + ('stsc',)
        c2 = spots(bytes(out), *path)[-1][1]
        rows_ = struct.unpack('>I', out[c2 + 4:c2 + 8])[0]
        assert rows_ >= 1, 'a chunk table without a row'
        if used is not None:
            for i in range(rows_):
                struct.pack_into('>I', out, c2 + 16 + i * 12, used)
        if last is not None and rows_ == 1:                      # one row for every chunk: a second row from the second chunk on, of the same size
            chunks = struct.unpack('>I', out[spots(bytes(out), *(entry[:-2] + ('stco',)))[-1][1] + 4:][:4])[0]
            assert chunks >= 2 and struct.unpack('>I', out[c2 + 8:c2 + 12])[0] == 1, 'the picture track has one chunk'
            out = bytearray(grown(bytes(out), path, struct.pack('>3I', 2, struct.unpack('>I', out[c2 + 12:c2 + 16])[0], last)))
            struct.pack_into('>I', out, c2 + 4, 2)
        elif last is not None:
            struct.pack_into('>I', out, c2 + 16 + (rows_ - 1) * 12, last)
        return bytes(out)

    def length(b, movie=None, track=None, media=None):
        """The file with the length its movie, track or media header states made that share of it ('none': stated as not known)."""
        out = bytearray(b)
        for share, path, at in ((movie, ('moov', 'mvhd'), 16), (track, ('moov', 'trak', 'tkhd'), 20), (media, ('moov', 'trak', 'mdia', 'mdhd'), 16)):
            c2 = spots(b, *path)[-1][1]
            assert b[c2] == 0, 'a header of version %d' % b[c2]
            if share is not None:
                struct.pack_into('>I', out, c2 + at, 0xffffffff if share == 'none' else int(struct.unpack('>I', b[c2 + at:c2 + at + 4])[0] * share))
        return bytes(out)
    def there(b, *path):
        """The last box of the path as spots() gives it, or None where the file has none."""
        try:
            return spots(b, *path)[-1]
        except AssertionError:
            return None

    def scaled(b, scale, movie=None, track=None, edit=None):
        """The file restated in a movie time scale of `scale` ticks a second: the scale in its movie header, and every length that is
        counted in the movie's scale (the movie header's, each track header's, every edit's) as the ticks that hold the seconds it
        stated, rounded UP as ffmpeg's muxer rounds them. `movie`, `track`, `edit`: the ticks that the movie header, the picture
        track's header and its ONE edit state instead. No packet moves and no box changes its size."""
        out = bytearray(b)
        c = spots(b, 'moov', 'mvhd')[-1][1]
        assert b[c] == 0, 'a movie header of version %d' % b[c]
        was = struct.unpack('>I', b[c + 12:c + 16])[0]

        def put(at, ticks=None):
            struct.pack_into('>I', out, at, -(-struct.unpack('>I', b[at:at + 4])[0] * scale // was) if ticks is None else ticks)
        struct.pack_into('>I', out, c + 12, scale)
        put(c + 16, movie)
        n = 1
        while there(b, 'moov', ('trak', n)):
            t = spots(b, 'moov', ('trak', n), 'tkhd')[-1][1]
            assert b[t] == 0, 'a track header of version %d' % b[t]
            put(t + 20, track if n == 1 else None)
            e = there(b, 'moov', ('trak', n), 'edts', 'elst')
            if e:
                count = struct.unpack('>I', b[e[1] + 4:e[1] + 8])[0]
                assert b[e[1]] == 0 and not (n == 1 and edit is not None and count != 1), 'an edit list of version %d with %d edits' % (b[e[1]], count)
                for i in range(count):
                    put(e[1] + 8 + i * 12, edit if n == 1 else None)
            n += 1
        assert n > 1 and b[spots(b, 'moov', 'trak', 'mdia', 'hdlr')[-1][1] + 8:][:4] == b'vide', 'the first track is not the picture track'
        return bytes(out)
    c_ = spots(copy, 'moov', 'mvhd')[-1][1]
    mscale = struct.unpack('>I', copy[c_ + 12:c_ + 16])[0]        # the copy's own movie ticks a second
    mwhole = N * mscale // 24                                     # the ticks of that scale that hold what the samples hold
    part = 0.5 / master.FPS                                       # half a picture at the rate the stage's encoder is told: the most a rounding may be, whatever a file states
    within = 1 + mscale // tick                                   # the copy's own rounding in its movie ticks: one tick of its movie scale and one of its picture track's
    beyond = within + 1
    assert mwhole * 24 == N * mscale and within / float(mscale) - 1e-12 <= 1.0 / mscale + 1.0 / tick < beyond / float(mscale) - 1e-9 and beyond / float(mscale) < part, (
        'the copy states scales these rows are not made for', mscale, tick)
    print('the copy states %d movie ticks a second and %d of its picture track: its own rounding is %d of its movie ticks, %.7f s' % (
        mscale, tick, within, 1.0 / mscale + 1.0 / tick), flush=True)
    # what the copy's three headers state, in their own ticks, and what its samples hold in the picture track's; the clause a length's
    # sentence ends with is made here from those whole numbers, not from the module's seconds
    mv_, tk_, md_ = (struct.unpack('>I', copy[spots(copy, *p_)[-1][1] + a_:][:4])[0]
                     for p_, a_ in ((('moov', 'mvhd'), 16), (('moov', 'trak', 'tkhd'), 20), (('moov', 'trak', 'mdia', 'mdhd'), 16)))
    swhole = N * tick // 24
    assert swhole * 24 == N * tick, (N, tick)
    print('the copy\'s headers state, in their own ticks: movie %d and track %d of %d a second (the samples: %d), media %d of %d a second (the samples: %d)' % (
        mv_, tk_, mscale, mwhole, md_, tick, swhole), flush=True)
    by_ = lambda d_, scale_: ' (%s of %s ticks a second %s)' % (format(abs(d_), ',d'), format(scale_, ',d'), 'short' if d_ < 0 else 'more')
    assert by_(-127, 1536000) == ' (127 of 1,536,000 ticks a second short)' and by_(24576, 12288) == ' (24,576 of 12,288 ticks a second more)'
    depth_, ref_ = ix['entry']['fields']['depth'], ix['entry']['fields']['data_reference']
    assert depth_ != 32 and ref_ != 2, (depth_, ref_)
    st3d = box(b'st3d', bytes(4) + b'\x02')
    two_ = '2 sample entries in the picture track (the encode\'s: 1): '
    uses_ = 'the chunks of the picture track use sample entry %s (the encode\'s: 1)'
    half_ = 'the %s header says a length of '
    ours_ = ix['entry']['fields']['encoder']                     # the name this install's encoder writes of itself into the sample entry
    theirs_ = 'Lavc63.1.102 libx264' if ours_ != 'Lavc63.1.102 libx264' else 'Lavc63.24.100 libx264'      # as another build of the encoder writes it
    named_ = 'the sample entry avc1 is not the encode\'s avc1: the encoder\'s name "%s" (the encode\'s: "%s")' % (theirs_, ours_)
    assert ours_ and 'x264' in ours_ and len(ours_) <= 31, ours_
    p = subprocess.run([FF, '-y', '-nostdin', '-v', 'error', '-i', str(real_m), '-i', str(top / 'probe.mp4'), '-map', '0:v:0', '-map', '0:a:0', '-map', '1:v:0', '-c', 'copy',
                        str(top / 'told_second.mp4')], capture_output=True, text=True, timeout=600)
    assert p.returncode == 0, p.stderr[-300:]
    second = (top / 'told_second.mp4').read_bytes()
    p = subprocess.run([FF, '-y', '-nostdin', '-v', 'error', '-i', str(real_m), '-i', str(top / 'probe.mp4'), '-map', '1:v:0', '-map', '0:v:0', '-map', '0:a:0', '-c', 'copy',
                        str(top / 'told_before.mp4')], capture_output=True, text=True, timeout=600)
    assert p.returncode == 0, p.stderr[-300:]
    # the file; what the statement must read of it (True, False, None; 'not True' where it is ffmpeg's choice whether the decode shows it or
    # whether it reads other headers of the file); a word its sentence must hold where its packets are the master's; and what the file's own
    # index must tell beside the encode's ('' nothing, None: it cannot be read), whatever ffmpeg makes of the file
    kinds = [
        ('the streams copied, nothing else', copy, True, None, ''),
        ('turned by a quarter', header(copy, matrix=(0, 1, 0, -1, 0, 0, 0, 0, 1)), False, 'its first picture is 1080 x 1920', 'the track header\'s matrix: 0 1 0 / -1 0 0 / 0 0 1'),
        ('turned by a half', header(copy, matrix=(-1, 0, 0, 0, -1, 0, 0, 0, 1)), False, 'other pixels or other times', 'the track header\'s matrix: -1 0 0 / 0 -1 0 / 0 0 1'),
        ('mirrored', header(copy, matrix=(-1, 0, 0, 0, 1, 0, 0, 0, 1)), 'not True', 'matrix: -1 0 0 / 0 1 0 / 0 0 1', 'the track header\'s matrix: -1 0 0 / 0 1 0 / 0 0 1'),
        ('upside down', header(copy, matrix=(1, 0, 0, 0, -1, 0, 0, 0, 1)), 'not True', 'matrix: 1 0 0 / 0 -1 0 / 0 0 1', 'the track header\'s matrix: 1 0 0 / 0 -1 0 / 0 0 1'),
        ('sheared (a matrix that is no turn and no flip)', header(copy, matrix=(1, 0.25, 0, 0, 1, 0, 0, 0, 1)), 'not True', 'matrix: 1 0.25 0', 'the track header\'s matrix: 1 0.25 0 / 0 1 0 / 0 0 1'),
        ('half as large in its track header', header(copy, size=(960, 540)), 'not True', 'the track header\'s size: 960 x 540', 'the track header\'s size: 960 x 540 (the encode\'s: 1920 x 1080)'),
        ('narrow in its track header alone', header(copy, size=(960, 1080)), 'not True', 'the track header\'s size: 960 x 1080', 'the track header\'s size: 960 x 1080 (the encode\'s: 1920 x 1080)'),
        ('its picture track switched off', header(copy, flags=2), 'not True', 'enabled False', 'the track header: enabled False, in the movie True (the encode\'s: True, True)'),
        ('at twice the rate in its movie header', over(copy, ('moov', 'mvhd'), 20, struct.pack('>i', 2 << 16)), 'not True', 'the movie header: rate 2', 'the movie header: rate 2, matrix 1 0 0 / 0 1 0 / 0 0 1 (the encode\'s: rate 1,'),
        ('an edit list that ends at the half', edits(copy, [(dur // 2, first)]), False, 'as ffmpeg\'s defaults show the file it is not the declared film', 'the edit list: %.3f s from %d (the encode\'s: %.3f s from %d)' % (N / 48.0, first, N / 24.0, first)),
        ('an edit list longer than the film', edits(copy, [(dur * 2, first)]), 'not True', 'the edit list', 'the edit list: %.3f s from %d (the encode\'s:' % (N / 12.0, first)),
        ('an edit list that begins half a second in', edits(copy, [(dur - dur // 4, first + tick // 2)]), False, None, 'the edit list: %.3f s from %d' % (N / 32.0, first + tick // 2)),
        ('an edit list that shows the first half twice', edits(copy, [(dur // 2, first), (dur // 2, first)]), False, None, 'the edit list: %.3f s from %d, %.3f s from %d' % (N / 48.0, first, N / 48.0, first)),
        ('an empty edit (a delay at the start)', edits(copy, [(dur // 4, -1), (dur, first)]), 'not True', None, 'the edit list: %.3f s from -1, %.3f s from %d' % (N / 96.0, N / 24.0, first)),
        ('a clean aperture: the middle half', grown(copy, entry, box(b'clap', struct.pack('>8I', 960, 1, 1080, 1, 0, 1, 0, 1))), 'not True', 'clap', 'boxes in the picture track that the encode does not write: mdia/minf/stbl/stsd/avc1/clap'),
        ('a clean aperture off the middle', grown(copy, entry, box(b'clap', struct.pack('>4I4i', 960, 1, 1080, 1, 200, 1, 0, 1))), 'not True', 'clap', 'boxes in the picture track that the encode does not write: mdia/minf/stbl/stsd/avc1/clap'),
        ('stereo, side by side', grown(copy, entry, box(b'st3d', bytes(4) + b'\x02')), None, 'st3d', 'boxes in the picture track that the encode does not write: mdia/minf/stbl/stsd/avc1/st3d'),
        ('a mastering display', grown(copy, entry, box(b'mdcv', struct.pack('>8H2I', 34000, 16000, 13250, 34500, 7500, 3000, 15635, 16450, 10000000, 50))), 'not True', 'mdcv', 'avc1/mdcv'),
        ('spherical', grown(copy, entry, box(b'sv3d', box(b'svhd', bytes(5)) + box(b'proj', box(b'prhd', bytes(16)) + box(b'equi', bytes(20))))), 'not True', 'sv3d', 'avc1/sv3d'),
        ('a box of a kind nobody knows in its track', grown(copy, ('moov', 'trak'), box(b'zzzz', bytes(8))), None, 'zzzz', 'boxes in the picture track that the encode does not write: zzzz'),
        ('other colours named in its sample entry', over(copy, entry + ('colr',), 4, struct.pack('>H', 9)), 'not True', 'the box `colr` of the sample entry', 'the box `colr` of the sample entry is not the encode\'s'),
        ('another size in its sample entry', over(copy, entry, 24, struct.pack('>2H', 960, 1080)), 'not True', 'the sample entry avc1', 'the sample entry avc1 is not the encode\'s avc1: its size 960 x 1080 (the encode\'s: 1920 x 1080)'),
        ('a box of its own behind the film', copy + box(b'uuid', bytes(24)), None, 'uuid', 'boxes in the file beside the film that the encode does not write: uuid'),
        ('a box of its own in the movie', grown(copy, ('moov',), box(b'meta', bytes(4))), 'not True', 'meta', 'boxes in the movie that the encode does not write: meta'),
        ('bytes behind its last box', copy + b'\xff' * 12, None, 'its index could not be read', None),
        ('a second picture track behind the film\'s', second, None, '2 picture tracks', '2 picture tracks'),
        ('a track of text beside the film', over(second, ('moov', ('trak', 3), 'mdia', 'hdlr'), 8, b'text'), 'not True', 'neither picture nor sound: text', 'a track that is neither picture nor sound: text'),
        ('a second picture track before the film\'s', (top / 'told_before.mp4').read_bytes(), False, None, '2 picture tracks'),
        # the sample entries read WHOLE: a second entry, whether the chunks use it or not, and what the table's count says of them
        ('a second sample entry that every chunk uses: the first again with a stereo box', entries(copy, more=st3d, said=2, used=2), None, 'sample entry 2', two_),
        ('a second sample entry that every chunk uses, with other colours named in it (BT.2020, PQ)', entries(copy, colr=(9, 16, 9), said=2, used=2), None, 'the box `colr` of the sample entry', uses_ % 2),
        ('a second sample entry with a stereo box that no chunk uses', entries(copy, more=st3d, said=2), None, '2 sample entries', two_),
        ('a second sample entry that the count of the table does not name', entries(copy, more=st3d), 'not True', 'a count of 1 sample entries and 2 of them', 'a count of 1 sample entries and 2 of them in the picture track'),
        ('a count of two sample entries and one of them', entries(copy, second=False, said=2), 'not True', 'a count of 2 sample entries and 1 of them', 'a count of 2 sample entries and 1 of them in the picture track'),
        ('chunks that name a sample entry that is not there', entries(copy, second=False, used=2), 'not True', 'use sample entry 2', uses_ % 2),
        ('a second sample entry, the first again, that the last chunks use', entries(copy, said=2, last=2), 'not True', 'use sample entry 1, 2', uses_ % '1, 2'),
        ('another encoder named in its sample entry, as another build of the encoder writes it',
         over(copy, entry, 42, bytes([len(theirs_)]) + theirs_.encode() + bytes(31 - len(theirs_))), None, 'the encoder\'s name "%s"' % theirs_, named_),
        # the lengths the headers state, held against what the samples hold
        ('half the length in its movie header and its track header', length(copy, movie=0.5, track=0.5), None, half_ % 'movie', half_ % 'track'),
        ('half the length in its movie header alone', length(copy, movie=0.5), 'not True', half_ % 'movie', half_ % 'movie'),
        ('half the length in its track header alone', length(copy, track=0.5), 'not True', half_ % 'track', half_ % 'track'),
        ('half the length in its media header alone', length(copy, media=0.5), 'not True', half_ % 'media', half_ % 'media'),
        ('no length stated in its movie header', length(copy, movie='none'), 'not True', 'the movie header states no length', 'the movie header states no length (the encode\'s: %.3f s)' % ix['lengths']['movie']),
        # the scale the FILE states buys no rounding beyond half a picture at the rate the stage's encoder is told (a movie scale of one tick a
        # second is a tick of a whole second); the picture track's own two headers are held the other way too; and the three rows that
        # read True say what the rule does not hold
        ('one tick a second as its movie scale, its movie and track header one second of the two', scaled(copy, 1, movie=N // 48, track=N // 48), None, half_ % 'movie', half_ % 'track'),
        ('four ticks a second as its movie scale, its movie and track header one tick short (six pictures)', scaled(copy, 4, movie=N // 6 - 1, track=N // 6 - 1), None, half_ % 'movie', half_ % 'track'),
        ('24 ticks a second as its movie scale, its movie and track header one tick short (ONE picture)', scaled(copy, 24, movie=N - 1, track=N - 1), None, half_ % 'movie', half_ % 'track'),
        ('one tick a second as its movie scale, every length whole', scaled(copy, 1), True, None, ''),
        ('its movie header short by its own rounding and one tick more', over(copy, ('moov', 'mvhd'), 16, struct.pack('>I', mwhole - beyond)), None, half_ % 'movie', half_ % 'movie'),
        ('its movie header short by its own rounding', over(copy, ('moov', 'mvhd'), 16, struct.pack('>I', mwhole - within)), True, None, ''),
        ('twice the length in its track header alone', length(copy, track=2.0), 'not True', half_ % 'track', half_ % 'track'),
        ('twice the length in its media header alone', length(copy, media=2.0), 'not True', half_ % 'media', half_ % 'media'),
        ('twice the length in its movie header alone (held only where it says less)', length(copy, movie=2.0), True, None, ''),
        # the sample entry's depth and its data reference, read from the file's own bytes
        ('another depth in its sample entry', over(copy, entry, 74, struct.pack('>H', 32)), 'not True', 'the sample entry avc1',
         'the sample entry avc1 is not the encode\'s avc1: its depth 32 (the encode\'s: %d)' % depth_),
        ('another data reference named in its sample entry', over(copy, entry, 6, struct.pack('>H', 2)), 'not True', 'the sample entry avc1',
         'the sample entry avc1 is not the encode\'s avc1: its data reference 2 (the encode\'s: %d)' % ref_),
    ]
    whole, wrong = {}, []                                         # the kinds the whole statement is asked of (compare()); the others: its two readings and the rule
    for i, (word, data, want, says_, tells_) in enumerate(kinds):
        dest = top / ('told_%02d.mp4' % i)
        dest.write_bytes(data)
        idx = mf.index(dest)                                      # what the file's own index tells, whatever ffmpeg makes of the file
        told_ = None if idx is None else '; '.join(mf.tells(idx, ix))
        if not (told_ is None if tells_ is None else told_ is not None and (told_ == '' if tells_ == '' else tells_ in told_)):
            wrong.append((word, 'its index must tell', tells_, told_))
        try:
            same = masterpeak.picture_hash(dest, FF) == of_master
        except RuntimeError:
            same = False
        if i < 3 or want is False or word.startswith(('stereo', 'bytes behind')) or not same:
            m = whole[word] = mf.compare(FF, dest, rows, 20, fade, 1920, work=top / ('cmp_told_%02d' % i), base=plainly, keep_rows=False, size=[1920, 1080])
            ok_, text, p_ = m['ok'], m['says'], m.get('presentation')
            if bool(m.get('exact')) is not same:
                wrong.append((word, 'exact', m.get('exact'), same))
        else:
            p_ = mf.presentation(FF, dest, plainly)
            r_ = dict(master=dest.name, declared=N, problems=[p_['problem']] if p_['problem'] else [], exact=True, presentation=p_, mapping=dict(counts={'same': N}))
            ok_ = r_['ok'] = mf.verdict(r_)
            text = mf.says(r_)
        bad = []
        if not (ok_ is not True if want == 'not True' else ok_ is want):
            bad.append('reads %s, must read %s' % (ok_, want))
        if same and says_ and says_ not in text:
            bad.append('its sentence lacks "%s"' % says_)
        if want is True and not (same and p_['same'] is True and p_['more'] == [] and 'to the bit' in text):
            bad.append('a plain copy does not read as plain')
        if want is not True and 'to the bit' in text:
            bad.append('its sentence says "to the bit"')
        if same and ok_ is None and not (p_['same'] is True and p_['more'] and 'NOT SHOWN to be the declared film as a player shows it' in text and p_['more'][0] in text):
            bad.append('not shown, and its sentence does not name what the file tells')
        if same and ok_ is False and not (p_['same'] is False and p_['problem'] and p_['problem'] in text):
            bad.append('failed, and not by what ffmpeg\'s defaults show of it')
        if not same and ok_ is None and idx is not None and mf.tells(idx, ix) and not (
                'beside its packets the file tells a player what the stage\'s own encode does not (' + mf.tells(idx, ix)[0]) in text:
            bad.append('other packets, not shown, and its sentence does not name what the file tells')
        wrong += [(word, t, text) for t in bad]
        print('the master\'s packets in a file with %s: %s%s (%s)' % (word, ok_, ' BUT ' + '; '.join(bad) if bad else '',
                                                                   'its packets are the master\'s' if same else 'ffmpeg reads other packets, times or headers of it'), flush=True)
    assert not wrong, wrong
    # the same kinds, every sentence of each: the entry that is read is the one the chunks use; an entry no chunk uses is told by the
    # count alone; a header is told by its own name, with both lengths
    words_ = [k[0] for k in kinds]
    told_of = lambda word: mf.tells(mf.index(top / ('told_%02d.mp4' % words_.index(word))), ix)
    t_ = told_of('a second sample entry that every chunk uses: the first again with a stereo box')
    assert len(t_) == 3 and t_[0].startswith(two_ + 'avc1 [') and t_[0].endswith('st3d]') and t_[0].count('avc1 [') == 2 and t_[0].count('st3d') == 1, t_
    assert t_[1:] == [uses_ % 2, 'boxes in the picture track that the encode does not write: mdia/minf/stbl/stsd/avc1/st3d'], t_
    t_ = told_of('a second sample entry that every chunk uses, with other colours named in it (BT.2020, PQ)')
    assert len(t_) == 3 and t_[0].startswith(two_) and t_[1:] == [uses_ % 2, 'the box `colr` of the sample entry is not the encode\'s'], t_
    t_ = told_of('a second sample entry with a stereo box that no chunk uses')
    assert len(t_) == 1 and t_[0].startswith(two_ + 'avc1 [') and t_[0].endswith('st3d]'), t_
    t_ = told_of('a second sample entry that the count of the table does not name')
    assert len(t_) == 1 and t_[0].startswith('a count of 1 sample entries and 2 of them in the picture track (the encode\'s: 1): avc1 [') and t_[0].endswith('st3d]'), t_
    t_ = told_of('a count of two sample entries and one of them')
    assert len(t_) == 1 and t_[0].startswith('a count of 2 sample entries and 1 of them in the picture track (the encode\'s: 1): avc1 [') and 'st3d' not in t_[0], t_
    assert told_of('chunks that name a sample entry that is not there') == [uses_ % 2]
    t_ = told_of('a second sample entry, the first again, that the last chunks use')
    assert len(t_) == 2 and t_[0].startswith(two_) and t_[1] == uses_ % '1, 2', t_
    # every sentence on a length: what the header says and what the samples hold, in seconds to three places, and the difference in the
    # header's own ticks with its scale (two lengths that print alike tell a reader nothing)
    says_len = lambda h, s_: 'the %s header says a length of %.3f s, the samples of the picture track hold %.3f s' % (h, s_, N / 24.0)
    stated_ = dict(movie=(mv_, mscale, mwhole), track=(tk_, mscale, mwhole), media=(md_, tick, swhole))      # header: its ticks, its scale, the samples in that scale
    says_part = lambda h, share: says_len(h, int(stated_[h][0] * share) / float(stated_[h][1])) + by_(int(stated_[h][0] * share) - stated_[h][2], stated_[h][1])
    t_ = told_of('half the length in its movie header and its track header')
    assert t_ == [says_part('movie', 0.5), says_part('track', 0.5)] and t_[0].startswith(half_ % 'movie') and t_[1].startswith(half_ % 'track'), (t_, says_part('movie', 0.5))
    for h_ in ('movie', 'track', 'media'):
        t_ = told_of('half the length in its %s header alone' % h_)
        assert t_ == [says_part(h_, 0.5)] and t_[0].startswith(half_ % h_) and ('the samples of the picture track hold %.3f s (' % (N / 24.0)) in t_[0], (h_, t_)
    assert told_of('no length stated in its movie header') == ['the movie header states no length (the encode\'s: %.3f s)' % ix['lengths']['movie']]
    # the rows on the scale a file states and on a header that says more: every sentence, with both lengths and the difference in ticks
    for word, s_, scale_ in (('one tick a second as its movie scale, its movie and track header one second of the two', N // 48 / 1.0, 1),
                             ('four ticks a second as its movie scale, its movie and track header one tick short (six pictures)', (N // 6 - 1) / 4.0, 4),
                             ('24 ticks a second as its movie scale, its movie and track header one tick short (ONE picture)', (N - 1) / 24.0, 24)):
        assert told_of(word) == [says_len('movie', s_) + by_(-1, scale_), says_len('track', s_) + by_(-1, scale_)], (word, told_of(word))
    t_ = told_of('its movie header short by its own rounding and one tick more')
    assert t_ == [says_len('movie', (mwhole - beyond) / float(mscale)) + by_(-beyond, mscale)], t_
    alike_ = '%.3f' % ((mwhole - beyond) / float(mscale)) == '%.3f' % (N / 24.0)
    assert t_[0].count(' s, ') == 1 and t_[0].count(' s (') == 1 and t_[0].endswith(' (%s of %s ticks a second short)' % (format(beyond, ',d'), format(mscale, ',d'))), t_
    print('a header short by its rounding and one tick more is told with both lengths and the difference in its own ticks (the two lengths print %s here): %s' % (
        'ALIKE' if alike_ else 'apart', t_[0]), flush=True)
    for h_ in ('track', 'media'):
        t_ = told_of('twice the length in its %s header alone' % h_)
        assert t_ == [says_part(h_, 2.0)] and t_[0].endswith(' more)'), (h_, t_)
    # a record that names no scale for its lengths (made by hand, or by an older index): the sentence as it was, both lengths and no more
    other = json.loads(json.dumps(ix))
    del other['lengths']['scales']
    other['lengths']['movie'] = ix['lengths']['samples'] - 1.0
    assert mf.tells(other, ix) == [says_len('movie', N / 24.0 - 1.0)], mf.tells(other, ix)
    assert mf.index(top / 'told_00.mp4')['lengths']['scales'] == dict(movie=mscale, track=mscale, media=tick), mf.index(top / 'told_00.mp4')['lengths']
    assert told_of('another depth in its sample entry') == ['the sample entry avc1 is not the encode\'s avc1: its depth 32 (the encode\'s: %d)' % depth_]
    assert told_of('another data reference named in its sample entry') == ['the sample entry avc1 is not the encode\'s avc1: its data reference 2 (the encode\'s: %d)' % ref_]
    assert mf.LENGTH_PART == 0.5, mf.LENGTH_PART
    print('NOT HELD, and read True above: the movie\'s time scale itself (one tick a second with every length whole; the master\'s here states %d, the encode\'s %d); '
          'a movie header that says MORE than the pictures hold (it is held only where it says less: a movie is longer than its pictures where its sound is); '
          'a header short by its own rounding' % (mf.index(real_m)['movie']['scale'], ix['movie']['scale']), flush=True)
    # a sample entry of another build of the encoder: one sentence, the field that differs by its name, and no word of a field that is equal
    t_ = told_of('another encoder named in its sample entry, as another build of the encoder writes it')
    assert t_ == [named_] and not any(w in t_[0] for w in ('size', 'resolution', 'depth')), t_
    words_of = dict(mf.ENTRY_FIELDS)
    assert sorted(words_of) == sorted(ix['entry']['fields']) and mf.index(top / 'told_00.mp4')['entry']['fields'] == ix['entry']['fields'], ix['entry']['fields']
    for k_, v_ in dict(size=[960, 1080], resolution=[96.0, 96.0], depth=32, encoder='another', frames=2, data_reference=2, other='ff').items():
        other = json.loads(json.dumps(ix))                       # the same asked with made-up records, field by field
        other['entry']['fields'][k_], other['entry']['fixed'] = v_, 'ff' + ix['entry']['fixed'][2:]
        t_ = mf.tells(other, ix)
        assert len(t_) == 1 and t_[0].startswith('the sample entry avc1 is not the encode\'s avc1: ' + words_of[k_] + ' ') and '(the encode\'s: ' in t_[0] and not any(
            w in t_[0] for kk, w in words_of.items() if kk != k_), (k_, t_)
    other = json.loads(json.dumps(ix))
    other['entry']['kind'] = 'hev1'
    assert mf.tells(other, ix) == ['the sample entry hev1 is not the encode\'s avc1: its kind'], mf.tells(other, ix)
    # the rule of the lengths, asked with made-up records: a header may lie under the samples by its rounding (a tick of the movie's scale
    # and one of the media's) and no further; a header of the picture track that states MORE than the samples by more than that rounding
    # is told too, the movie header is not (a movie is longer than its pictures where its sound is); chunks that use two entries are
    # told as two
    l_ = ix['lengths']
    for h_ in ('movie', 'track', 'media'):
        for under, n_ in ((0.5, 0), (1.0, 0), (2.5, 1), (40.0, 1), (-1.0, 0), (-40.0, 0 if h_ == 'movie' else 1)):
            other = json.loads(json.dumps(ix))
            other['lengths'][h_] = l_['samples'] - under * l_['tick']
            assert len(mf.tells(other, ix)) == n_ and all(x.startswith(half_ % h_) for x in mf.tells(other, ix)), (h_, under, mf.tells(other, ix))
            assert mf.tells(other, other) == [] and mf.tells(ix, other) == [], (h_, under)       # like against like: an encode that is short itself tells nothing of it
    other = json.loads(json.dumps(ix))
    other['entry_used'] = [1, 2]
    assert mf.tells(other, ix) == [uses_ % '1, 2'], mf.tells(other, ix)
    other['entry_used'] = None
    assert mf.tells(other, ix) == [uses_ % 'none (the track has no chunk table)'], mf.tells(other, ix)
    other['entry_used'] = []
    assert mf.tells(other, ix) == [uses_ % 'none'], mf.tells(other, ix)
    # THE BAR, asked with made-up records: no header that states one picture less than the samples hold, or less than that, passes,
    # whatever tick the record of the judged file claims for itself (a file states its own scales). Half a picture at the rate the stage's
    # encoder is told is the most a rounding may be; under it the file's own tick decides, as before
    for tick_ in (0.0, 1e-4, l_['tick'], 0.01, part, 1 / 24.0, 0.25, 1.0, 60.0, 1e9):
        for h_ in ('movie', 'track', 'media'):
            for pictures_, n_ in ((1.0, 1), (2.0, 1), (24.0, 1), (0.6, 1), (0.4, 0 if tick_ >= 0.4 / 24 else 1),
                                  (-1.0, 0 if h_ == 'movie' else 1), (-0.6, 0 if h_ == 'movie' else 1), (-0.4, 0 if h_ == 'movie' or tick_ >= 0.4 / 24 else 1)):
                other = json.loads(json.dumps(ix))
                other['lengths'].update({'tick': tick_, h_: l_['samples'] - pictures_ / 24.0})
                t_ = mf.tells(other, ix)
                assert len(t_) == n_ and all(x.startswith(half_ % h_) for x in t_), (tick_, h_, pictures_, t_)
                assert mf.tells(other, other) == [], (tick_, h_, pictures_)                    # like against like
    # where the bound comes from: the rate the stage's encoder is TOLD, never a file. The same two records, and only that rate changed: at
    # half the rate half a picture is twice as long, and a header three quarters of a picture short passes
    other = json.loads(json.dumps(ix))
    other['lengths'].update(tick=1.0, movie=l_['samples'] - 0.75 / 24.0)
    assert len(mf.tells(other, ix)) == 1, mf.tells(other, ix)
    kept_ = master.FPS
    try:
        master.FPS = kept_ // 2
        assert mf.tells(other, ix) == [], ('the bound does not follow the rate the stage\'s encoder is told', mf.tells(other, ix))
    finally:
        master.FPS = kept_
    assert len(mf.tells(other, ix)) == 1 and master.FPS == 24, mf.tells(other, ix)

    def line_of(path, text):
        at_ = [i for i, x in enumerate(Path(path).read_text().splitlines(), 1) if text in x]
        assert len(at_) == 1, (str(path), text, at_)
        return '%s:%d' % (Path(path).resolve().relative_to(tree) if tree in Path(path).resolve().parents else Path(path).name, at_[0])
    print('the most a rounding may be: half a picture, %.5f s, at the rate the stage\'s encoder is told: read at %s, set at %s, handed to the encoder at %s; no file is asked' % (
        part, line_of(mf.__file__, 'LENGTH_PART / float(master.FPS)'), line_of(master.__file__, 'FPS, RATE = '), line_of(master.__file__, "'-framerate', str(FPS)")), flush=True)
    # the seconds of an edit, the same bound: the same edit in another scale is the same edit (below); an edit a tick of a coarse scale off
    # is another, where that tick is more than half a picture
    for scale_, ticks_, n_ in ((1, N // 24, 0), (1, N // 24 - 1, 1), (1, N // 24 + 1, 1), (4, N // 6, 0), (4, N // 6 - 1, 1), (24, N - 1, 1), (24, N, 0)):
        other = json.loads(json.dumps(ix))
        other['movie']['scale'], other['edits'] = scale_, [[ticks_] + ix['edits'][0][1:]]
        t_ = mf.tells(other, ix)
        assert len(t_) == n_ and all(x.startswith('the edit list: ') for x in t_), (scale_, ticks_, t_)
    print('the sample entries read whole and the stated lengths held against the samples: every sentence as it must read', flush=True)
    # THE LIMIT, printed: a RIGHT film whose file states a movie scale coarser than half a picture, and whose length is no whole number of
    # its ticks, reads NO verdict and never True: its headers and its edit round by more than the bound, whichever way they round. A film
    # of the first shot alone (30 pictures, 1.25 s) made as the stage makes a master, then restated at one tick a second: by hand both ways, and
    # by ffmpeg's own muxer where it takes a movie scale
    few = rows[:N1]
    fade_few = master.fades(N1 / 24.0)
    pattern_few = mf._links(few, top / 'told_declared_few')
    master.save_wav(top / 'sound_few.wav', np.zeros((N1 * master.PER_FRAME, 2), np.float32))
    rec = master.encode(FF, pattern_few, top / 'sound_few.wav', top / 'told_few.mp4', N1, 20, fade=fade_few, width=1920, threads=THREADS)
    assert rec['rc'] == 0 and (N1 / 24.0) % 1, rec
    plainly_few = mf.fresh(FF, pattern_few, N1, 1920, 1080, 20, fade_few, 1920, top / 'told_fresh_few', THREADS)
    assert plainly_few['rc'] == 0, plainly_few
    right_few = (top / 'told_few.mp4').read_bytes()
    up_, down_ = -(-N1 // 24), N1 // 24                           # its length in whole seconds, rounded up and down
    made = [('as the stage made it', right_few, True, ()),
            ('restated at one tick a second, every length rounded up as the muxer rounds', scaled(right_few, 1), None,
             ('the track header says a length of %.3f s' % up_, 'the edit list: %.3f s' % up_)),
            ('restated at one tick a second, its movie and track header rounded down', scaled(right_few, 1, movie=down_, track=down_), None,
             ('the movie header says a length of %.3f s' % down_, 'the track header says a length of %.3f s' % down_))]
    p = subprocess.run([FF, '-y', '-nostdin', '-v', 'error', '-i', str(top / 'told_few.mp4'), '-c', 'copy', '-movie_timescale', '1', str(top / 'told_few_muxed.mp4')],
                       capture_output=True, text=True, timeout=600)
    if p.returncode == 0 and ((mf.index(top / 'told_few_muxed.mp4') or {}).get('movie') or {}).get('scale') == 1:
        made.append(('copied by ffmpeg\'s own muxer at one tick a second', (top / 'told_few_muxed.mp4').read_bytes(), 'not True', ()))
    else:
        print('the muxer of this ffmpeg takes no movie time scale: the row of its own copy at one tick a second is NOT MADE here (%s)' % p.stderr.strip()[-120:], flush=True)
    for i, (word, data, want, lacks_) in enumerate(made):
        dest = top / ('told_few_%d.mp4' % i)
        dest.write_bytes(data)
        m = mf.compare(FF, dest, few, 20, fade_few, 1920, work=top / ('cmp_told_few_%d' % i), base=plainly_few, keep_rows=False, size=[1920, 1080])
        more_ = (m.get('presentation') or {}).get('more')
        assert m['exact'] is True and (m['ok'] is not True if want == 'not True' else m['ok'] is want), (word, m['ok'], m.get('exact'), m['says'])
        if want is True:
            assert m['presentation']['same'] is True and more_ == [] and 'to the bit' in m['says'], (word, more_, m['says'])
        else:
            assert 'to the bit' not in m['says'] and (m['ok'] is False or (more_ and all(any(x.startswith(w) for x in more_) for w in lacks_))), (word, more_, m['says'])
        print('a right film of %.2f s %s: %s%s' % (N1 / 24.0, word, m['ok'], '' if want is True else ' (never True: %s)' % ('; '.join(more_ or []) or m['says'][:200])), flush=True)
    # the same edit in a movie of another time scale (the muxer takes the scale from the tracks it has: a sound's rate) is the same edit; one
    # that is longer by two ticks of the coarser scale is another
    other = json.loads(json.dumps(ix))
    other['movie']['scale'] = ix['movie']['scale'] * 48
    other['edits'] = [[e[0] * 48] + e[1:] for e in ix['edits']]
    assert mf.tells(other, ix) == [] and mf.tells(ix, other) == [], (mf.tells(other, ix), ix['movie'], ix['edits'])
    other['edits'][0][0] += 48 * 2 + 1
    assert len(mf.tells(other, ix)) == 1 and mf.tells(other, ix)[0].startswith('the edit list: '), mf.tells(other, ix)
    for word in ('turned by a quarter', 'turned by a half', 'an edit list that ends at the half'):
        m = whole[word]                                           # equal packets, and False by what ffmpeg's defaults show of the file
        assert m['exact'] is True and m['presentation']['same'] is False and any('as ffmpeg\'s defaults show the file it is not the declared film' in t for t in m['found']), (word, m['found'])
    m = whole['turned by a quarter']                              # the size, as the stage's own check holds it
    assert m['size'] == [1080, 1920] and m['declared_size'] == [1920, 1080] and m['presentation']['shown']['size'] == [1080, 1920], (m['size'], m['presentation'])
    assert 'its first picture is 1080 x 1920 as ffmpeg\'s defaults read it, the declared size is 1920 x 1080' in m['found'], m['found']
    m = whole['an edit list that ends at the half']
    assert 0 < m['presentation']['shown']['pictures'] < N == m['presentation']['encode']['pictures'], m['presentation']
    assert '%d pictures of 1920 x 1080, where the stage\'s own encode of the declared pictures gives %d pictures of 1920 x 1080' % (m['presentation']['shown']['pictures'], N) in m['says'], m['says']
    # without the size the statement still fails the quarter turn by its decode; with another declared size the right master fails
    m = mf.compare(FF, top / 'told_01.mp4', rows, 20, fade, 1920, work=top / 'cmp_told_nosize', base=plainly, keep_rows=False)
    assert m['ok'] is False and m['declared_size'] is None and not any('the declared size' in t for t in m['found']), m['found']
    m = mf.compare(FF, real_m, rows, 20, fade, 1920, work=top / 'cmp_told_size', base=plainly, keep_rows=False, size=[1920, 1088])
    assert m['exact'] is True and m['ok'] is False and m['found'] == ['its first picture is 1920 x 1080 as ffmpeg\'s defaults read it, the declared size is 1920 x 1088'], m['found']
    # in a scene: the delivery's line and the rows per shot say what was found, and never that the content of the pictures was not compared
    held = real_m.read_bytes()
    try:
        real_m.write_bytes(dict((k[0], k[1]) for k in kinds)['stereo, side by side'])
        got = mf.after_film(run, dict(master_frames=True), ff=FF, log=lambda *a: None)
        lack = json.loads((run / 'film' / 'delivery.json').read_text())['lacks']['master frames']
        assert got['ok'] is None and got['masters']['film_1080.mp4']['ok'] is None and got['masters']['film_4k.mp4']['ok'] is True, got['says']
        assert lack['what'] == ('a master holds the declared pictures and its file tells a player more than the stage\'s own encode does: what a player shows of it was not '
                                'compared' + mf.PICTURES_ONLY) and mf.SOUND_NOT_HELD in lack['why'], lack
        assert 'NOT SHOWN to be the declared film as a player shows it' in lack['why'] and 'st3d' in lack['why'] and 'the content of each picture was not' not in lack['why'], lack
        assert [c['content'] for c in got['carry']] == [None, None], got['carry']
        assert all('film_1080.mp4' in c['why'] and 'tells a player more than the stage\'s own encode does' in c['why'] and 'its packets are not' not in c['why'] for c in got['carry']), got['carry']
        print('in the delivery: %s' % lack['what'], flush=True)
        real_m.write_bytes(dict((k[0], k[1]) for k in kinds)['turned by a quarter'])
        got = mf.scene(run, ff=FF, masters=['film_1080.mp4'], log=lambda *a: None)
        assert got['ok'] is False and got['what'] == 'a master is not the frames the film is declared to be', (got['ok'], got['what'])
        assert 'its first picture is 1080 x 1920 as ffmpeg\'s defaults read it, the declared size is 1920 x 1080' in got['says'], got['says']     # the size the contract's resolution gives
        assert [c['content'] for c in mf.carry(got)] == [False, False], mf.carry(got)
        # a second sample entry that the chunks use, and headers that state half the length: equal packets, the decode as the encode's,
        # and the scene's statement is None with what the file tells, never True
        for word, lacks_ in (('a second sample entry that every chunk uses: the first again with a stereo box', ('2 sample entries in the picture track', uses_ % 2, 'avc1/st3d')),
                             ('half the length in its movie header and its track header', (half_ % 'movie', half_ % 'track'))):
            real_m.write_bytes(dict((k[0], k[1]) for k in kinds)[word])
            got = mf.scene(run, ff=FF, masters=['film_1080.mp4'], log=lambda *a: None)
            m_ = got['masters']['film_1080.mp4']
            assert got['ok'] is None and m_['ok'] is None and m_['exact'] is True and m_['presentation']['same'] is True, (word, got['ok'], m_.get('exact'), got['says'])
            assert 'NOT SHOWN to be the declared film as a player shows it' in got['says'] and all(x in got['says'] for x in lacks_) and 'to the bit' not in m_['says'], (word, got['says'])
            assert [c['content'] for c in mf.carry(got)] == [None, None], (word, mf.carry(got))
            print('in a scene, the master exchanged for a file with %s: %s' % (word, got['ok']), flush=True)
    finally:
        real_m.write_bytes(held)
    (run / 'film' / 'masterframes.json').unlink()
    (run / 'film' / 'delivery.json').unlink()
    assert digest(real_m) == rec_sha['film_1080.mp4'], 'the master was not put back'

    print('PASS', flush=True)
finally:
    shutil.rmtree(top, ignore_errors=True)
