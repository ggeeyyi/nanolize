# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""What a picture can show of a motion (kit/proofsee.py), and the verdict "cannot be told from this picture" of
"The picture against the data" (kit/proofs.py picture(evidence=True); config `proof_evidence`, off by default).

    python proof_evidence.py TREE        exit 0 = pass          (numpy only: no Blender, no ffmpeg needed)

  the parts      a picture moved between its pixels and back is the picture; the second reader returns made-up
                 steps of 0.03 to 2.3 px to 3 %; the bound of a textured pair is the spread of an efficient reader
                 to a factor of two and is infinite for a flat one; the least step a reader resolves is found with
                 made-up steps (a reader that returns 7/8 of small steps: 0.5 px; an exact one: the smallest tried)
  the track      a thing that leaves its box, the frame, steps longer than half the box, hides, fills a tenth of
                 its box: each pair and each region says so
  off = as it was  picture() without evidence returns what it always returned (no key of this package in it)
  a right film   with evidence on, a right film is never "not as expected": a fine tremble that the reader at
                 hand cannot size reads "cannot be told" (or "goes with the data" with a reader that can), with
                 the reasons and what to ask for; the shot is open, not passed
  a wrong film   where the evidence is there (steps of a pixel, at 0.7 of the data's size) the verdict "at
                 another size" stands with evidence on: nothing is excused. A size beyond a limit by less than
                 its band (three standard errors) is neither a pass nor a failure: it cannot be told
  a thing that leaves its box   reads "cannot be told", asks for a box that travels with it
  the gate       each reason for "cannot be told" and each number of the gate, alone, on a made-up region: one
                 change to either side of the number flips the answer (PAIRS, MAJOR, the spread a size allows, need(),
                 the reader on painted steps, the least step it resolves, two readers, BAND); an exact verdict stands
  the shot       it passes only on the things its contract names: a region that is no named thing earns no pass, a
                 named thing that cannot be told leaves the shot without a verdict, a row that fails fails it; what
                 the file adds to the data stands also where the picture can show next to nothing of the thing; the
                 pairs in which a thing is hidden are left out of the comparison; a picture that cannot be read
  before a frame exists   picture_motion() gives a target's motion in px from places and a camera (the open
                 shutter takes its share of a fast motion), seen() keeps the check's limit and a viewer's apart
Nothing here is about any film."""
import sys
import tempfile
import types
from pathlib import Path

import numpy as np

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree / 'kit'))
import proofs  # noqa: E402
import proofsee as ps  # noqa: E402
import telemetry  # noqa: E402

rng = np.random.default_rng(11)


def texture(h, w, seed=1, soft=0.0):
    """A picture with a natural spectrum (1 / f), periodic, 0..1."""
    r = np.random.default_rng(seed)
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None, :]
    f = np.hypot(fy, fx)
    f[0, 0] = 1.0
    a = (r.normal(size=f.shape) + 1j * r.normal(size=f.shape)) / f * np.exp(-2 * (np.pi * soft) ** 2 * f * f)
    a[0, 0] = 0
    t = np.fft.irfft2(a, s=(h, w))
    return np.clip((t - t.mean()) / t.std() * 0.15 + 0.5, 0, 1)


def moved_exact(a, dx, dy):
    """A periodic picture moved by its Fourier series (exact for the pictures of texture())."""
    return ps.moved(a, dx, dy, pad=0)


# ---------------------------------------------------------------- the parts
A = texture(120, 160)
there = np.abs(moved_exact(moved_exact(A, 0.3, -0.2), -0.3, 0.2) - A).max()      # all but the one frequency of two pixels comes back
assert there < 1e-2, there
gap = np.abs(ps.moved(A, 0.3, -0.2) - moved_exact(A, 0.3, -0.2))[24:-24, 24:-24].max()      # a picture that does not repeat: right away from its edges
assert gap < 1e-2, gap
print("moved: there and back %.4f, against a picture that repeats %.4f" % (there, gap))
for d in ((0.03, -0.02), (0.4, 0.25), (2.3, -1.1)):
    B = moved_exact(A, *d)
    first = proofs.shift(A, B)
    got = ps.second(A, B, first[:2])
    assert abs(got[0] - d[0]) <= 0.03 * abs(d[0]) + 2e-3 and abs(got[1] - d[1]) <= 0.03 * abs(d[1]) + 2e-3, (d, got)
    p = ps.painted(A, (20, 20, 140, 100), d, lambda a, b: ps.second(a, b, proofs.shift(a, b)[:2]) + (1.0,))
    assert abs(p[0] - d[0]) <= 0.05 * abs(d[0]) + 3e-3, (d, p)
# the bound against the spread of an efficient reader, with noise new in each picture
sigma, d = 0.01, (0.2, 0.1)
errs = []
for i in range(40):
    r = np.random.default_rng(100 + i)
    a, b = A + r.normal(0, sigma, A.shape), moved_exact(A, *d) + r.normal(0, sigma, A.shape)
    errs.append(np.array(ps.second(a, b, d, soft=0.0)) - d)
    if i == 0:
        bx, by, noise = ps.bound(a, b, d)
spread = np.std(np.array(errs), axis=0)
assert 0.5 * sigma < noise < 2 * sigma, noise
assert 0.5 * bx < spread[0] < 3 * bx and 0.5 * by < spread[1] < 3 * by, (bx, by, spread)
flat = np.full((60, 80), 0.5)
r = np.random.default_rng(5)
assert ps.bound(flat + r.normal(0, 0.01, flat.shape), flat + r.normal(0, 0.01, flat.shape), (0, 0))[0] == float('inf')
assert abs(ps.need(0.9) - 2.1213) < 1e-3
print('parts: the second reader, the bound (%.4f px against a spread of %.4f), a flat picture' % (bx, spread[0]))


# the band of a size (proofs.size_band): the standard error of compare()'s gain. It is what the gain of many films with the same
# motion and other noise spreads by; no band from fewer pairs than compare() takes a gain from; none where the data moves nothing
rb = np.random.default_rng(11)
pp = rb.normal(0, 1.0, (60, 2))
gains, bands = [], []
for _ in range(300):
    mm = 0.95 * pp + rb.normal(0, 0.25, pp.shape)
    gains.append(proofs.compare(mm, pp)['gain'])
    bands.append(proofs.size_band(mm, pp))
told = float(np.mean(bands)) / float(np.std(gains))
assert 0.85 < told < 1.15, (told, float(np.mean(bands)), float(np.std(gains)))
assert abs(float(np.mean(bands)) - 0.25 / np.sqrt(((pp - pp.mean(axis=0)) ** 2).sum())) < 0.1 * float(np.mean(bands)), np.mean(bands)
gap = mm.copy()
gap[5:] = np.nan
assert proofs.size_band(mm[:5], pp[:5]) is None and proofs.size_band(gap, pp) is None and proofs.compare(mm[:5], pp[:5])['gain'] is None
assert proofs.size_band(mm[:6], pp[:6]) is not None and proofs.compare(mm[:6], pp[:6])['gain'] is not None
assert proofs.size_band(mm, np.ones_like(pp)) is None and abs(proofs.size_band(mm, pp + 7.0) - proofs.size_band(mm, pp)) < 1e-9      # the mean is no motion
print('parts: the band of a size is the spread of the size over 300 films (%.2f of it; %.4f)' % (told, float(np.mean(bands))))

# the least step a reader resolves, with readers whose answer is known
def exact(a, b):
    return ps.second(a, b, proofs.shift(a, b)[:2]) + (1.0,)


def short(a, b):
    x, y, _ = exact(a, b)
    k = 0.875 if np.hypot(x, y) < 0.3 else 1.0
    return k * x, k * y, 1.0


F = [texture(120, 160, seed=s) for s in (2, 3, 4)]
pairs = [(f, f, (0.0, 0.0)) for f in F]
lim_short = ps.resolve(pairs, (16, 16, 144, 104), short, proofs.GAIN, proofs.SAME)
lim_exact = ps.resolve(pairs, (16, 16, 144, 104), exact, proofs.GAIN, proofs.SAME)
assert lim_short['limit'] == 0.5 and [r['ok'] for r in lim_short['sizes']][:4] == [False] * 4, lim_short
assert lim_exact['limit'] == ps.SIZES[0], lim_exact
print('resolve: a reader that returns 7/8 of small steps resolves from %.2f px, an exact one from %.2f px' % (lim_short['limit'], lim_exact['limit']))

# ---------------------------------------------------------------- the track
W, H = 320, 180
path = [[100.0 + 8.0 * i, 90.0] for i in range(12)]
reg = dict(box=[0.25, 0.3, 0.45, 0.7], what='target BODY_a', things={'BODY_a': 2}, data=path, rays=25,
           see=dict(hid=[0.0] * 6 + [1.0] * 6, spread=[None] + [0.1] * 11))
side = ps.track_side(reg, (W, H), [(i, i + 1) for i in range(11)])
assert side['named'] and abs(side['cover'] - 0.08) < 1e-9
assert side['left'].tolist() == [False] * 5 + [True] * 6, side['left']         # the box ends at 144 px
assert side['hidden'].tolist() == [False] * 5 + [True] * 6 and not side['far'].any() and not side['out'].any()
assert side['can'].sum() == 5
far = ps.track_side(dict(reg, data=[[10.0 + 40.0 * i, 90.0] for i in range(12)]), (W, H), [(i, i + 1) for i in range(11)])
assert far['far'].all() and far['out'][-3:].all() and not far['out'][:6].any(), (far['far'], far['out'])
grid = ps.track_side(dict(reg, what='grid a1'), (W, H), [(i, i + 1) for i in range(11)])
assert grid['cover'] is None and not grid['left'].any()
print('track: left its box, left the frame, steps too long, hidden, cover')


# ---------------------------------------------------------------- picture(), off and on
def film(folder, steps, n, seed=7, body=None, noise=0.0):
    """Frames of a textured picture whose content moves by `steps` (n - 1, 2) px, as 8-bit PNG files. noise: of each
    frame, new in each."""
    folder.mkdir(parents=True, exist_ok=True)
    base, place, pics = texture(H, W, seed=seed), np.zeros(2), {}
    r = np.random.default_rng(seed + 1000)
    for i in range(n):
        img = moved_exact(base, place[0], place[1])
        if noise:
            img = img + r.normal(0, noise, img.shape)
        if body is not None:
            yy, xx = np.mgrid[0:H, 0:W]
            img = np.where((xx - body[i][0]) ** 2 + (yy - body[i][1]) ** 2 <= 36, 0.95, img)
        telemetry.write_png(str(folder / ('%04d.png' % (i + 1))), np.repeat((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)[:, :, None], 3, 2))
        pics[i + 1] = str(folder / ('%04d.png' % (i + 1)))
        if i < n - 1:
            place = place + steps[i]
    return pics


def track_of(steps, n, box=(0.1, 0.1, 0.9, 0.9), what='grid a1', start=(160.0, 90.0), things=None, see=None):
    p = np.vstack([np.zeros((1, 2)), np.cumsum(steps, axis=0)]) + np.array(start)
    reg = dict(box=list(box), what=what, things=things or {'SET': 25}, data=p.tolist(), file=p.tolist())
    if see:
        reg.update(rays=25, see=see)
    return dict(shot='S1', frames=list(range(1, n + 1)), size=[W, H], lens='plain', regions=[reg])


tmp = tempfile.TemporaryDirectory()
root = Path(tmp.name)
N = 49
tremble = rng.normal(0, 0.03, (N - 1, 2))
large = rng.normal(0, 1.0, (N - 1, 2))

pics = film(root / 'fine', tremble, N)
off = proofs.picture(pics, track_of(tremble, N), width=W, jobs=1, keep=False)
on = proofs.picture(pics, track_of(tremble, N), width=W, jobs=1, keep=False, evidence=True)
row0, row1 = off['rows'][0], on['rows'][0]
assert 'evidence' not in off and not any(k in row0 for k in ('evidence', 'why', 'ask', 'first')), sorted(row0)
assert on['evidence'] is True and row1['first'] == row0['verdict'], (row1['first'], row0['verdict'])
print('a right film, a tremble of 0.03 px: off "%s" (size %.3f); on "%s" (%s)' % (row0['verdict'], row0['gain'], row1['verdict'], row1['why'] or 'evidence enough'))
assert row1['ok'] is not False, row1['verdict']                                # a right film is never "not as expected" once the evidence is asked for
if row0['ok'] is False:                                                        # the reader at hand cannot size it: said, with what to ask for
    assert row1['verdict'] == ps.CANNOT and row1['ok'] is None and on['ok'] is None and on['open'] is True, (row1['verdict'], on['ok'], on.get('open'))
    assert set(row1['why_keys']) & {'reader', 'under', 'readers'} and row1['ask'], row1['why_keys']
    assert 'CANNOT BE TOLD' in on['says']
ev = row1['evidence']
assert ev['pairs'] == N - 1 and ev['bound'][0] < 0.01 and ev['second']['gain'] and abs(ev['second']['gain'] - 1) < 0.05, ev
assert ev['limit_sizes'] and ev['reader']['pairs'] >= 6

NAMED = dict(what='target SET', things={'SET': 25})         # a thing the contract names, on every ray of its box
pics = film(root / 'right', large, N)
on = proofs.picture(pics, track_of(large, N, **NAMED), width=W, jobs=1, keep=False, evidence=True)
assert on['rows'][0]['verdict'] == 'goes with the data' and on['ok'] is True and not on['rows'][0]['why'], (on['rows'][0]['verdict'], on['rows'][0]['why'])
assert on['named'] == dict(things=['target SET'], passed=['target SET'], owed=[]) and on['open'] is False and 'has a row that passed' in on['says'], on['named']
band = on['rows'][0]['evidence']['band']
assert proofs.GAIN[0] <= band[0] < on['rows'][0]['gain'] < band[1] <= proofs.GAIN[1], band
off = proofs.picture(pics, track_of(large, N, **NAMED), width=W, jobs=1, keep=False)
assert off['rows'][0]['verdict'] == 'goes with the data' and abs(off['rows'][0]['gain'] - on['rows'][0]['gain']) < 1e-9 and 'named' not in off
print('a right film, steps of a pixel, a named thing: goes with the data, with and without evidence (size %.3f, with its band %.3f to %.3f)' % (
    on['rows'][0]['gain'], band[0], band[1]))
# the same film in a region that is no named thing: the row passes, the shot does not (without the key it does, as it always did)
on = proofs.picture(pics, track_of(large, N), width=W, jobs=1, keep=False, evidence=True)
off = proofs.picture(pics, track_of(large, N), width=W, jobs=1, keep=False)
assert on['rows'][0]['verdict'] == 'goes with the data' and on['rows'][0]['ok'] is True and on['ok'] is None and on['open'] is True, (on['rows'][0]['verdict'], on['ok'])
assert on['named'] == dict(things=[], passed=[], owed=[]) and 'names no thing that the data moves' in on['says'] and off['ok'] is True
print('the same film in a region that is no named thing: no verdict for the shot with evidence on')

pics = film(root / 'wrong', 0.7 * large, N)
on = proofs.picture(pics, track_of(large, N), width=W, jobs=1, keep=False, evidence=True)
assert on['rows'][0]['verdict'] == "the data's motion at another size" and on['ok'] is False and not on['rows'][0]['why'], (on['rows'][0]['verdict'], on['rows'][0]['why'])
assert on['rows'][0]['evidence']['band'][1] < proofs.GAIN[0], on['rows'][0]['evidence']['band']       # the whole band lies beyond the limit
print('a wrong film (0.7 of the size, steps of a pixel): caught with evidence on (size %.3f)' % on['rows'][0]['gain'])
# a size beyond the limit by less than its band (0.895 of the data's against a limit of 0.9, read to 0.0025): without the key it
# is failed as "another size"; with it the size cannot be told, from either side of the limit the same
pics = film(root / 'edge', 0.895 * large, N)
off = proofs.picture(pics, track_of(large, N, **NAMED), width=W, jobs=1, keep=False)
on = proofs.picture(pics, track_of(large, N, **NAMED), width=W, jobs=1, keep=False, evidence=True)
edge = on['rows'][0]
assert off['rows'][0]['verdict'] == "the data's motion at another size" and off['ok'] is False, (off['rows'][0]['verdict'], off['rows'][0]['gain'])
assert edge['verdict'] == ps.CANNOT and edge['why_keys'] == ['band'] and edge['first'] == "the data's motion at another size" and on['ok'] is None, (edge['verdict'], edge.get('why_keys'))
assert edge['evidence']['band'][0] < proofs.GAIN[0] < edge['evidence']['band'][1] and edge['gain'] < proofs.GAIN[0], (edge['gain'], edge['evidence']['band'])
print('a size beyond the limit by less than its band (%.3f, band %.3f to %.3f): off "%s", on "%s"' % (
    edge['gain'], edge['evidence']['band'][0], edge['evidence']['band'][1], off['rows'][0]['verdict'], edge['verdict']))


def join(*tracks):
    """One track with the regions of several."""
    out = dict(tracks[0])
    out['regions'] = [r for t in tracks for r in t['regions']]
    return out


# two named things in one right film: one that the picture shows, one that fills a tenth of its box. No verdict, and the one owed is named
two = join(track_of(large, N, box=(0.05, 0.1, 0.5, 0.9), **NAMED), track_of(large, N, box=(0.5, 0.1, 0.95, 0.9), what='target BODY_b', things={'BODY_b': 2, 'SET': 23}))
on = proofs.picture(film(root / 'right', large, N), two, width=W, jobs=1, keep=False, evidence=True)
assert [r['verdict'] for r in on['rows']] == ['goes with the data', ps.CANNOT] and on['rows'][1]['why_keys'] == ['small'], [(r['verdict'], r.get('why_keys')) for r in on['rows']]
assert on['ok'] is None and on['open'] is True and on['named']['owed'] == ['target BODY_b'] and '1 of 2 have none (BODY_b)' in on['says'], (on['ok'], on['named'], on['says'][-300:])
# ... and a named thing that passes beside a region that fails: the shot fails
bad = join(track_of(large, N, box=(0.05, 0.1, 0.5, 0.9), **NAMED), track_of(large / 0.7, N, box=(0.5, 0.1, 0.95, 0.9)))
on = proofs.picture(film(root / 'right', large, N), bad, width=W, jobs=1, keep=False, evidence=True)
assert [r['ok'] for r in on['rows']] == [True, False] and on['ok'] is False and on['open'] is False, [(r['verdict'], r['ok']) for r in on['rows']]
print('two named things, one that cannot be told: no verdict; a named thing that passes beside a region that fails: the shot fails')

# a thing that crosses a set that stands still, in a box that stands still
still = np.zeros((N - 1, 2))
go = np.stack([12.0 + 4.0 * np.sin(0.7 * np.arange(N - 1)), np.zeros(N - 1)], axis=1)     # 8 to 16 px a frame: through the box in five frames
places = np.vstack([np.zeros((1, 2)), np.cumsum(go, axis=0)]) + np.array([40.0, 90.0])
pics = film(root / 'thing', still, N, body=places)
tr = track_of(go, N, box=(0.4, 0.3, 0.6, 0.7), what='target BODY_a', start=(40.0, 90.0), things={'BODY_a': 1})
off = proofs.picture(pics, tr, width=W, jobs=1, keep=False)
on = proofs.picture(pics, tr, width=W, jobs=1, keep=False, evidence=True)
r1 = on['rows'][0]
assert off['rows'][0]['ok'] is not True
assert r1['verdict'] == ps.CANNOT and {'few', 'left', 'small'} <= set(r1['why_keys']) and 'travels' in r1['ask'], (r1['verdict'], r1['why_keys'])
assert on['ok'] is None and on['open'] is True
print('a thing that leaves its box: off "%s"; on "%s": %s' % (off['rows'][0]['verdict'], r1['verdict'], r1['why']))

# what the file adds to the data is said by the paths, not by the picture: it stands whatever the evidence
tr = track_of(tremble, N)
tr['regions'][0]['file'] = (np.array(tr['regions'][0]['data']) + np.cumsum(rng.normal(0, 0.05, (N, 2)), axis=0)).tolist()
on = proofs.picture(film(root / 'added', tremble, N), tr, width=W, jobs=1, keep=False, evidence=True)
assert on['rows'][0]['verdict'] == 'moved by something else' and on['ok'] is False, on['rows'][0]['verdict']
print('the file adds to the data: stands with evidence on')
# the same where the picture can show next to nothing of the thing (it leaves its box after five frames): the file's path against
# the data's needs no picture, so the verdict is the one without the key, and the shot fails
tr = track_of(go, N, box=(0.4, 0.3, 0.6, 0.7), what='target BODY_a', start=(40.0, 90.0), things={'BODY_a': 1})
tr['regions'][0]['file'] = (np.array(tr['regions'][0]['data']) + np.cumsum(rng.normal(0, 3.0, (N, 2)), axis=0)).tolist()
pics = film(root / 'thing', still, N, body=places)
off = proofs.picture(pics, tr, width=W, jobs=1, keep=False)
on = proofs.picture(pics, tr, width=W, jobs=1, keep=False, evidence=True)
assert off['rows'][0]['verdict'] == 'moved by something else' and off['ok'] is False
assert on['rows'][0]['verdict'] == 'moved by something else' and on['rows'][0]['ok'] is False and on['ok'] is False and on['open'] is False, (on['rows'][0]['verdict'], on['ok'])
assert on['rows'][0]['evidence']['pairs'] < ps.PAIRS and on['rows'][0]['why'].startswith('the verdict rests on the file against the data'), on['rows'][0]['why']
for key in ('added', 'agreement', 'gain', 'corr'):
    assert abs(on['rows'][0][key] - off['rows'][0][key]) < 1e-12, key      # the row is the row without the key
print('the file adds to the data and the thing leaves its box: "%s" with evidence on, as without (the file adds %.2f px a step)' % (on['rows'][0]['verdict'], on['rows'][0]['added']))

# the pairs in which the thing is hidden say nothing: a film that follows the data while the thing is in view and stands still behind
# what hides it goes with the data on the pairs that can show it. Without the mask those pairs would count against it.
half = N // 2
shown = np.vstack([large[:half], np.zeros((N - 1 - half, 2))])
hid = [0.0] * (half + 1) + [1.0] * (N - half - 1)
pics = film(root / 'hidden', shown, N)
tr = track_of(large, N, see=dict(hid=hid, spread=[None] + [0.0] * (N - 1)), **NAMED)
off = proofs.picture(pics, tr, width=W, jobs=1, keep=False)
on = proofs.picture(pics, tr, width=W, jobs=1, keep=False, evidence=True)
assert off['rows'][0]['ok'] is not True, off['rows'][0]['verdict']
assert on['rows'][0]['verdict'] == 'goes with the data' and on['ok'] is True and on['rows'][0]['evidence']['pairs'] == half, (on['rows'][0]['verdict'], on['rows'][0]['why'], on['rows'][0]['evidence']['pairs'])
print('a thing hidden for half of the shot: off "%s"; on "%s" on the %d pairs that show it' % (off['rows'][0]['verdict'], on['rows'][0]['verdict'], half))

# a picture that cannot be read (no pixel in it): nothing breaks, and the pairs it is in are not read
pics = film(root / 'gap', large, N)
keep_gray = proofs.read_gray
proofs.read_gray = lambda path, width, ff=None: np.zeros((0, 0)) if str(path).endswith('0020.png') else keep_gray(path, width, ff)
try:
    E = ps.Evidence([pics[f] for f in sorted(pics)], list(range(N - 1)), [(i, i + 1) for i in range(N - 1)], track_of(large, N, **NAMED),
                    np.concatenate([large, np.ones((N - 1, 1))], axis=1)[:, None, :], lambda ri: large, proofs, W)
finally:
    proofs.read_gray = keep_gray
assert not E.empty and np.isfinite(E.second[:, 0]).all(axis=1).sum() == N - 3, (E.empty, np.isfinite(E.second[:, 0]).all(axis=1).sum())
assert np.isnan(ps.second(np.zeros((0, 5)), np.zeros((0, 5)))).all()
print('a picture that cannot be read: its two pairs are not read, the other %d are' % (N - 3))

# a step as large as the box (a wild first reading, or what the second reader's own rounds run to where a box's gradients all but
# lie on one line): nothing of the one picture is left in the other, so there is nothing to read. No reading, and nothing breaks
rr = np.random.default_rng(5)
qa, qb = rr.random((32, 48)), rr.random((32, 48))
for st in ((48.3, 0.0), (0.0, 32.4), (-60.2, 40.1), (47.4, 0.0), (0.2, -31.3), (60.2, 0.0), (-60.2, 0.0), (0.0, 40.1), (0.0, -40.1), (60.0, 0.0), (500.5, 0.3),
           (0.3, -500.5), (30.3, 0.0), (0.0, 14.2)):
    assert np.isnan(ps.second(qa, qb, st)).all() and ps.bound(qa, qb, st)[:2] == (float('inf'), float('inf')), st
assert np.isfinite(ps.second(qa, qa, (0.0, 0.0))).all() and np.isfinite(ps.second(np.tile(qa, (2, 2)), np.tile(qa, (2, 2)), (21.7, 0.0), rounds=1)).all()     # a step that leaves enough of the box is read
assert np.isnan(ps.second(rr.random((40, 40)), rr.random((41, 40)))).all()          # two pictures of two sizes are no pair
wild = np.concatenate([large, np.ones((N - 1, 1))], axis=1)[:, None, :].copy()
wild[7, 0, :2] = (2000.3, -0.4)
Ew = ps.Evidence([pics[f] for f in sorted(pics)], list(range(N - 1)), [(i, i + 1) for i in range(N - 1)], track_of(large, N, **NAMED), wild, lambda ri: large, proofs, W)
assert not np.isfinite(Ew.second[7, 0]).any() and not np.isfinite(Ew.sigma[7, 0]).any() and np.isfinite(Ew.second[:, 0]).all(axis=1).sum() == N - 2, Ew.second[:, 0]
print('a first reading as large as the box: that pair has no second reading, the other %d have' % (N - 2))

# ... and where no picture can be read at all the region holds no pixel in any pair: it is named `empty`, and no reader is tried on it
proofs.read_gray = lambda path, width, ff=None: np.zeros((0, 0))
try:
    E0 = ps.Evidence([pics[f] for f in sorted(pics)], list(range(N - 1)), [(i, i + 1) for i in range(N - 1)], track_of(large, N, **NAMED),
                     np.concatenate([large, np.ones((N - 1, 1))], axis=1)[:, None, :], lambda ri: large, proofs, W)
finally:
    proofs.read_gray = keep_gray
assert E0.led == [0] and E0.empty == {0} and 0 not in E0.limit and not np.isfinite(E0.second).any() and not np.isfinite(E0.paint).any(), (E0.empty, E0.limit)
print('no picture that can be read: the region is named empty, no reader is tried')

# the numbers of the gate that are counts of samples: each is what the text says (a change of the number changes these)
on = proofs.picture(film(root / 'long', rng.normal(0, 1.0, (60, 2)), 61), track_of(rng.normal(0, 1.0, (60, 2)), 61, **NAMED), width=W, jobs=1, keep=False, evidence=True)
e = on['rows'][0]['evidence']
assert ps.PAINTED == 48 and e['reader']['pairs'] == 48, e['reader']                # the reader is tried on painted steps on 48 pairs of the 60
assert ps.TRIALS == 6 and e['limit_sizes'] and all(r['pairs'] == 6 for r in e['limit_sizes']), e['limit_sizes']     # each made-up size on 6 pairs
assert [r['size'] for r in e['limit_sizes']] == [v for v in ps.SIZES if v < ps.REACH * 144] == list(ps.SIZES) == [0.02, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 4.0]
B1 = moved_exact(A, 0.4, 0.25) + np.random.default_rng(3).normal(0, 0.02, A.shape)
assert ps.SOFT == 1.0 and ps.second(A, B1) == ps.second(A, B1, soft=1.0) and ps.second(A, B1) != ps.second(A, B1, soft=0.5) and ps.second(A, B1) != ps.second(A, B1, soft=2.0)
print('the counts: painted steps on %d pairs, each made-up size on %d, the second reader softened by %.1f px' % (e['reader']['pairs'], e['limit_sizes'][0]['pairs'], ps.SOFT))


# ---------------------------------------------------------------- the gate, one reason at a time
def gate(n=48, can=None, cover=1.0, spread=0.01, sigma=0.001, paint=1.0, second=1.0, limit=0.02, verdict='goes with the data', ok=True, exact=False,
         band=0.001, led=True, empty=False, size=1.0, sized=False):
    """The gate on a made-up region of n pairs whose predicted steps are known (about a pixel rms on each axis). Everything a picture
    would have given is given here: which pairs can show the thing, the share of the box it holds, how far its points' steps lie
    apart, what the content and the noise can show (sigma), what the reader returned on painted steps (paint times the step), a second
    reader (second times the measured), the least step the reader resolves, the standard error of the size. Returns (verdict, ok, row)."""
    r = np.random.default_rng(21)
    pred = r.normal(0, 1.0, (n, 2))
    meas = size * pred
    can = np.ones(n, bool) if can is None else np.arange(n) < can
    E = ps.Evidence.__new__(ps.Evidence)
    E.P, E.pairs, E.floor, E.track = proofs, list(range(n)), 0.02, None
    E.side = [dict(can=can, known=np.ones(n, bool), cover=cover, spread=np.full(n, float(spread)), step=np.hypot(pred[:, 0], pred[:, 1]), named=True,
                   **{k: np.zeros(n, bool) for k in ('left', 'out', 'far', 'hidden')})]
    E.steps = [pred]
    E.sigma = np.full((n, 1, 2), float(sigma))
    E.paint = (paint * pred)[:, None, :]
    E.second = (second * meas)[:, None, :]
    E.limit = {0: dict(limit=limit, sizes=[dict(size=0.02, ok=True)])}
    E.led, E.empty = ([0] if led else []), ({0} if empty else set())
    masked = np.where(can[:, None], meas, np.nan)
    return E.gate(0, verdict, ok, proofs.compare(masked, pred), exact, list(range(n)), band=band, sized=sized) + (pred[can],)


def why(**kw):
    return gate(**kw)[2].get('why_keys')


v, ok, row, pred = gate()
rms = float(np.hypot(*np.std(pred, axis=0)))               # the predicted motion of the region, px rms a step
assert (v, ok, row['why_keys'], row['led']) == ('goes with the data', True, [], True), (v, ok, row['why_keys'])
# PAIRS: eight pairs that can show the thing are enough, seven are not
assert ps.PAIRS == 8 and 'few' not in why(can=8) and why(can=7)[0] == 'few' and gate(can=7)[0] == ps.CANNOT
# MAJOR: the thing must hold more than half of its box, and be hidden in no more than half of its points
assert ps.MAJOR == 0.5 and why(cover=0.52) == [] and why(cover=0.5) == ['small'] and why(cover=0.48) == ['small']
T = [(i, i + 1) for i in range(11)]
assert not ps.track_side(dict(reg, see=dict(hid=[0.5] * 12, spread=[None] * 12)), (W, H), T)['hidden'].any()
assert ps.track_side(dict(reg, see=dict(hid=[0.52] * 12, spread=[None] * 12)), (W, H), T)['hidden'].all()
# of the rays of a named thing's box only those on the thing itself count: a box whose rays all met other things shows nothing of it
assert ps.track_side(dict(reg, things={'PLATE': 20, 'BODY_b': 5}), (W, H), T)['cover'] == 0.0
assert ps.track_side(dict(reg, things={'BODY_a rim': 10, 'BODY_a.001': 4, 'PLATE': 11}), (W, H), T)['cover'] == 14 / 25.0
# REACH: a step of half the box's side or more cannot be read (the box of `reg` is 64 px wide)
assert ps.REACH == 0.5 and not ps.track_side(dict(reg, data=[[100.0 + 31.0 * i, 90.0] for i in range(12)], box=[0.0, 0.3, 0.2, 0.7]), (W, H), T)['far'].any()
assert ps.track_side(dict(reg, data=[[100.0 + 32.0 * i, 90.0] for i in range(12)], box=[0.0, 0.3, 0.2, 0.7]), (W, H), T)['far'].all()
# the points of the region must move alike to a tenth of their step (half the width of GAIN)
alike = (proofs.GAIN[1] - proofs.GAIN[0]) / 2.0 * rms
assert why(spread=0.9 * alike) == [] and why(spread=1.1 * alike) == ['apart']
# need(): the predicted motion must be need(SAME) times what the content and the noise can show
least = float(np.std(pred, axis=0).max()) / ps.need(proofs.SAME)
assert why(sigma=0.95 * least) == [] and why(sigma=1.05 * least) == ['below']
# the reader on painted steps must return them inside the check's own limits
assert why(paint=0.92) == [] and why(paint=0.85) == ['reader'] and why(paint=1.15) == ['reader']
# the least step the reader resolves on these frames: the predicted motion must not lie under it
assert why(limit=0.9 * rms) == [] and why(limit=1.1 * rms) == ['under'] and why(limit=None) == ['under']
# two readers of the same frames must agree on what the check judges (here: is the size inside the limits)
assert why(second=0.95) == [] and why(second=0.8) == ['readers']
# BAND: a size is a verdict only with three of its standard errors to either side. A pass has the whole band inside the limits ...
assert ps.BAND == 3.0 and why(band=0.032) == [] and why(band=0.035) == ['band'] and why(band=None) == ['band'] and why(size=1.05, band=0.02) == ['band']
assert gate(band=0.035)[:2] == (ps.CANNOT, None) and gate(band=0.032)[2]['evidence']['band'] == [1.0 - 3 * 0.032, 1.0 + 3 * 0.032]
# ... and a failure by the size has the whole band beyond one limit: a size that its band carries back inside is no failure either
SIZE = "the data's motion at another size"
fails = lambda size, band: gate(size=size, verdict=SIZE, ok=False, band=band, sized=True)
near = lambda got, want: all(abs(x - y) < 1e-9 for x, y in zip(got, want))
assert fails(0.85, 0.016)[:2] == (SIZE, False) and fails(0.85, 0.016)[2]['why_keys'] == [] and near(fails(0.85, 0.016)[2]['evidence']['band'], [0.85 - 3 * 0.016, 0.85 + 3 * 0.016])
assert fails(0.85, 0.017)[:2] == (ps.CANNOT, None) and fails(0.85, 0.017)[2]['why_keys'] == ['band']
assert near((fails(0.85, 0.017)[2]['band_low'], fails(0.85, 0.017)[2]['band_high']), (0.85 - 3 * 0.017, 0.85 + 3 * 0.017)) and 'band_low' not in gate(band=None)[2]
assert fails(1.15, 0.016)[:2] == (SIZE, False) and fails(1.15, 0.017)[:2] == (ps.CANNOT, None) and fails(0.7, None)[:2] == (ps.CANNOT, None)
assert fails(0.7, 0.06)[:2] == (SIZE, False) and fails(0.7, 0.07)[:2] == (ps.CANNOT, None) and fails(1.6, 0.16)[:2] == (SIZE, False)
# (only the size has a band: a row that fails for another reason is not asked for one, and an exact row never)
assert why(size=0.7, verdict="the data's motion at another time", ok=False, band=0.5) == [] and why(size=0.7, verdict='does not follow', ok=None, band=0.5) == []
assert gate(size=0.85, verdict='moved by something else', ok=False, exact=True, band=0.5, sized=False)[:2] == ('moved by something else', False)
# a box without a pixel
assert why(empty=True) == ['empty']
# a verdict that rests on the file against the data stands whatever the picture shows; a region the data does not move is not gated
v, ok, row, _ = gate(verdict='moved by something else', ok=False, exact=True, cover=0.1, can=3)
assert (v, ok) == ('moved by something else', False) and row['why_keys'][:1] == ['few'] and row['why'].startswith('the verdict rests on the file'), (v, ok, row['why'])
v, ok, row, _ = gate(verdict='moved, and not by the data', ok=None, led=False, cover=0.1)
assert (v, ok, row['led'], row['why']) == ('moved, and not by the data', None, False, ''), (v, ok, row)
assert set(ps.WHY) == set(ps.ASK) == {'few', 'left', 'out', 'far', 'hidden', 'small', 'apart', 'below', 'reader', 'under', 'readers', 'band', 'empty'}
print('the gate: every reason alone, and each number from both sides (PAIRS %d, MAJOR %.1f, REACH %.1f, alike %.2f of the step, need %.2f, BAND %.0f)' % (
    ps.PAIRS, ps.MAJOR, ps.REACH, (proofs.GAIN[1] - proofs.GAIN[0]) / 2.0, ps.need(proofs.SAME), ps.BAND))

# ---------------------------------------------------------------- before a frame exists
rate, fps, frames = 480.0, 24.0, 48
T0 = -1.0 / fps                                         # the data begins a frame before the shot, as a scene's does
t = T0 + np.arange(int((frames + 2) / fps * rate) + 1) / rate
cam = dict(matrix=np.array([[1, 0, 0, 0], [0, 0, -1, -5.0], [0, 1, 0, 0], [0, 0, 0, 1.0]]), lens=50.0, sensor_width=36.0)   # looks along +y
slow = np.stack([0.2 * np.sin(2 * np.pi * 0.5 * t), np.zeros_like(t), np.zeros_like(t)], axis=1)
fast = np.stack([0.0004 * np.sin(2 * np.pi * 20.0 * t), np.zeros_like(t), np.zeros_like(t)], axis=1)
px, depth = ps.project(np.array([[0.0, 0.0, 0.0], [0.36, 0.0, 0.0]]), cam, (960, 540))
assert np.allclose(px[0], (480, 270)) and abs(px[1][0] - 480 - 0.36 / 5.0 * 50.0 / 36.0 * 960) < 1e-6 and np.allclose(depth, 5.0), (px, depth)
m = ps.picture_motion(slow[:, None, :], cam, (960, 540), frames, fps, rate, t0=T0, shutter=0.5)
assert abs(m['travel'] - 2 * 0.2 / 5.0 * 50.0 / 36.0 * 960) < 1.0 and m['inframe'] == 1.0 and m['step_rms_fast'] > 1.0, m['travel']
s = ps.seen(m)
assert s['check']['verdict'] == 'can be resolved' and s['viewer']['verdict'] == 'not set' and s['viewer']['needs'], s
f0 = ps.picture_motion(fast[:, None, :], cam, (960, 540), frames, fps, rate, t0=T0, shutter=0.0)
f5 = ps.picture_motion(fast[:, None, :], cam, (960, 540), frames, fps, rate, t0=T0, shutter=0.5)
share = f5['step_rms_fast'] / f0['step_rms_fast']
assert abs(f0['step_rms_fast'] - f5['moment_rms_fast']) < 1e-9 and 0.6 < share < 0.85, share      # sinc(20 x 0.5 / 24) = 0.74
assert ps.seen(f5)['check']['verdict'] == 'below the limit of the reader' and ps.seen(dict(step_rms_fast=0.01))['check']['verdict'] == 'nothing to compare'
assert ps.seen(m, viewer=50.0)['viewer']['verdict'] == 'can be seen' and ps.seen(f5, viewer=50.0)['viewer']['verdict'] == 'below the limit given for a viewer'
tm = ps.track_motion(track_of(large, N))
assert len(tm) == 1 and abs(tm[0]['step_rms_fast'] - np.sqrt(((large - large.mean(axis=0)) ** 2).sum(axis=1).mean())) < 1e-6
print('before a frame exists: a slow move of %.0f px can be resolved; a 20 Hz tremble of %.3f px a step keeps %.2f of its size under an open shutter of a half: %s' % (
    m['travel'], f0['step_rms_fast'], share, ps.seen(f5)['check']['verdict']))
print('proof_evidence: ok')
