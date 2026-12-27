# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Every limit of the check "the picture against the data" and of "the camera against the data", held from both sides
by what the check SAYS: for each limit one made-up sample just inside it and one just outside, and the verdict each
gets today. A limit that is moved either way turns one of the two verdicts, and this test fails; so does a change of
the arithmetic that takes a sample to its verdict. Nothing here reads a number of the kit: the samples state their own
numbers, and the arithmetic that makes them is this file's own (ref, ref_lag, ref_fast).

    python proof_limits.py TREE        exit 0 = pass        (numpy; no Blender, no GPU; about a minute)

What a sample is. The pictures are a texture moved by whole pixels from frame to frame, so the motion the picture
shows is known exactly; what the data says and what the saved file says (the track kit/prooftrack.py would write) is
made up beside it, as close to a limit as the sample's name says. The camera's samples are tracks alone: that
comparison reads no picture. Nothing here is about any film or any kind of thing.

How fine. A limit moved by less than the gap between its two samples is not seen. The samples stand 0.005 either
side of the limits on correlation, agreement and size (0.9, 0.8, 0.5; 0.9 to 1.1) and of the tenth a file may add;
0.01 of a frame either side of the half frame; 0.0002 px either side of the two floors of 0.02 px; 0.001 either side
of the 0.02 by which another time must correlate better; 0.0005 either side of the camera's share of 0.02; a
twentieth either side of the camera's two floors; one either side of every count (pairs, steps, lags, regions).
One question of the check cannot be held, because it changes no verdict: "goes with the data" asks for the size
again, after "at another size" has taken every region with that size (an agreement is never above its correlation).
Where the check looks (the regions of the frame, the points in them) is held by proof_regions.py.

This file pins today's standard and changes nothing. A change of the check that moves one of these verdicts has to
say so, limit by limit: the test that fails names the limit.
"""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

tree = Path(sys.argv.pop(1)).resolve()
sys.path[:0] = [str(tree), str(tree / 'kit')]
import c2vtree  # noqa: E402,F401
import proofs as p  # noqa: E402
import telemetry as tm  # noqa: E402

H, W, N = 96, 128, 49                                      # the pictures: 49 frames, 48 steps
GOES, SIZE, TIME, ELSE = 'goes with the data', "the data's motion at another size", "the data's motion at another time", 'moved by something else'
PART, NOT, NOTHING, FREE = 'follows in part', 'does not follow', 'nothing to compare', 'moved, and not by the data'


# ---------------------------------------------------------------- this file's own arithmetic
def centred(x):
    x = np.asarray(x, np.float64)
    return x - x.mean(axis=0)


def ref(m, d, lag=0):
    """Two series of steps (n, 2), the picture's and a predicted one, at a whole lag (positive: the picture comes
    later): their correlation, their agreement 2 a.b / (a.a + b.b) and the picture's size against the prediction
    (least squares), each axis less its mean, both axes together."""
    n = len(m)
    a, b = (m[lag:], d[:n - lag]) if lag >= 0 else (m[:n + lag], d[-lag:])
    a, b = centred(a).ravel(), centred(b).ravel()
    ab, aa, bb = float(a @ b), float(a @ a), float(b @ b)
    return dict(corr=ab / np.sqrt(aa * bb) if aa * bb > 0 else 0.0, agreement=2 * ab / (aa + bb) if aa + bb > 0 else 0.0, size=ab / bb if bb > 0 else None)


def ref_lag(m, d, most=3):
    """Where the correlation is highest among the whole lags, the place between them by a parabola through its
    neighbours, the correlation there and at lag 0."""
    cs = {k: ref(m, d, k)['corr'] for k in range(-most, most + 1)}
    best = max(cs, key=lambda k: (cs[k], -abs(k)))
    fine = float(best)
    if best - 1 in cs and best + 1 in cs:
        den = cs[best - 1] - 2 * cs[best] + cs[best + 1]
        fine = best + (0.5 * (cs[best - 1] - cs[best + 1]) / den if den < 0 else 0.0)
    return dict(lag=fine, best=best, corr_at_lag=cs[best], corr=cs[0])


def ref_fast(steps, window):
    """What of a series of steps is faster than a move: each step less what the `window` steps around it give for
    it, by their median or by a parabola through them, whichever comes nearer (docs of kit/proofs.py camera_alone)."""
    x = np.asarray(steps, np.float64).reshape(len(steps), -1)
    out, h = np.zeros_like(x), window // 2
    for i in range(len(x)):
        lo, hi = max(0, i - h), min(len(x), i + h + 1)
        seg = x[lo:hi]
        a = x[i] - np.median(seg, axis=0)
        b = x[i] - np.polynomial.polynomial.polyfit(np.arange(lo, hi) - i, seg, 2)[0]
        out[i] = a if (a ** 2).sum() <= (b ** 2).sum() else b
    return out


def rms2(x):
    x = np.asarray(x, np.float64).reshape(len(x), -1)
    return float(np.sqrt((x ** 2).sum(axis=1).mean()))


def beside(m, rng, lags=range(-3, 4)):
    """Steps that have nothing of m in them: at right angles to m at every whole lag of `lags` (so that adding them
    to a prediction moves no correlation's top), each axis's mean zero, as large as m (both less their means)."""
    m0, n = centred(m), len(m)
    cols = [np.c_[np.ones(n), np.zeros(n)].ravel(), np.c_[np.zeros(n), np.ones(n)].ravel()]
    for k in lags:                                         # the picture at step i + k against the prediction at step i
        v = np.zeros((n, 2))
        if k >= 0:
            v[:n - k] = centred(m[k:])
        else:
            v[-k:] = centred(m[:n + k])
        cols.append(v.ravel())
    B = np.stack(cols, axis=1)
    e = rng.normal(size=2 * n)
    e = e - B @ np.linalg.lstsq(B, e, rcond=None)[0]
    return (e * np.linalg.norm(m0) / np.linalg.norm(e)).reshape(n, 2)


def made(m, corr, size, rng):
    """A prediction against which the picture's steps m have exactly this correlation and this size at lag 0."""
    s, rho = corr ** 2 / size, corr * np.sqrt(1 - corr ** 2) / size
    return s * centred(m) + rho * beside(m, rng) + np.array([0.3, -0.2])


def path(steps, start=(40.0, 30.0)):
    """The places on the screen, frame by frame, of a point that makes these steps."""
    return np.vstack([np.zeros((1, 2)), np.cumsum(np.asarray(steps, np.float64), axis=0)]) + np.asarray(start)


def of_agreement(a):
    """The size at which a prediction that is the picture's own motion, larger, agrees with it by `a`."""
    return (1 - np.sqrt(1 - a * a)) / a


class Limits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name)
        rng = np.random.default_rng(20261224)
        cls.texture = rng.integers(0, 256, (H, W), dtype=np.uint8)
        # a walk: whole steps of up to three pixels each way, one more than the pictures show (for a prediction that is ahead)
        cls.walk_more = np.c_[rng.integers(-3, 4, N + 4), rng.integers(-2, 3, N + 4)].astype(np.float64)
        cls.walk = cls.walk_more[:N - 1]
        t = np.arange(N + 4, dtype=np.float64)
        cls.sway_at = staticmethod(lambda t: np.c_[9.0 * np.sin(2 * np.pi * t / 6.4), 5.0 * np.sin(2 * np.pi * t / 6.4 + 1.1)])       # a quick sway
        cls.slow_at = staticmethod(lambda t: np.c_[40.0 * np.sin(2 * np.pi * t / 31.0), 22.0 * np.sin(2 * np.pi * t / 31.0 + 0.9)])   # a slow one
        cls.sets = {}
        for name, places in (('walk', path(cls.walk, (0, 0))), ('sway', np.rint(cls.sway_at(t[:N]))), ('slow', np.rint(cls.slow_at(t[:N]))),
                             ('still', np.zeros((N, 2)))):
            pics = {}
            for f, (x, y) in enumerate(places.astype(int), 1):
                pics[f] = cls.root / ('%s_%04d.png' % (name, f))
                tm.write_png(pics[f], np.roll(cls.texture, (y, x), axis=(0, 1)))
            cls.sets[name] = (pics, np.diff(places, axis=0))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def rows(self, name, regions, frames=None):
        """The check's result for one set of pictures and made-up regions: (data steps, file steps or None = the data's)."""
        pics, _ = self.sets[name]
        use = {f: pics[f] for f in (frames or pics)}
        regs = []
        for data, file in regions:
            d = data if isinstance(data, list) else path(data).tolist()
            f = d if file is None else file if isinstance(file, list) else path(file).tolist()
            regs.append(dict(box=[0, 0, 1, 1], data=d, file=f))
        return p.picture(use, dict(frames=sorted(pics), size=[W, H], regions=regs), jobs=1, keep=False)

    def verdicts(self, name, regions):
        return [r['verdict'] for r in self.rows(name, regions)['rows']]

    # ------------------------------------------------------------ the instrument reads these pictures exactly
    def test_00_whole_pixel_moves_are_read_exactly(self):
        _, m = self.sets['walk']
        moves, size = p.measure([self.sets['walk'][0][f] for f in range(1, N + 1)], [[0, 0, 1, 1]], jobs=1)
        self.assertEqual(tuple(size), (W, H))
        self.assertLess(np.abs(moves[:, 0, :2] - m).max(), 0.002, 'a texture moved by whole pixels is read to 0.002 px')
        self.assertGreater(moves[:, 0, 2].min(), 0.99, 'the same picture, moved: alike after the move')
        still, _ = p.measure([self.sets['still'][0][f] for f in range(1, 12)], [[0, 0, 1, 1]], jobs=1)
        self.assertLess(float(np.abs(still[:, 0, :2]).max()), 1e-9, 'pictures that do not move: no move')

    # ------------------------------------------------------------ the size
    def test_size_band(self):
        m, rng = self.walk, np.random.default_rng(1)
        got = self.verdicts('walk', [(made(m, 1.0, g, rng), None) for g in (0.895, 0.905, 1.095, 1.105)])
        self.assertEqual(got, [SIZE, GOES, GOES, SIZE], 'the picture at 0.895, 0.905, 1.095, 1.105 times the data\'s size')

    def test_same_motion_at_another_size(self):
        # the size is held against a region only where the motion is the same: a correlation of 0.9
        m, rng = self.walk, np.random.default_rng(2)
        lo, hi = made(m, 0.895, 0.8, rng), made(m, 0.905, 0.8, rng)
        self.assertAlmostEqual(ref(m, hi)['corr'], 0.905, places=6)
        self.assertAlmostEqual(ref(m, hi)['size'], 0.8, places=6)
        self.assertEqual(self.verdicts('walk', [(lo, None), (hi, None)]), [PART, SIZE])

    def test_goes_with_the_data(self):
        # at the data's size: an agreement of 0.9
        m, rng = self.walk, np.random.default_rng(3)
        corr = lambda a: np.sqrt(a / (2 - a))              # the correlation that gives this agreement at size 1
        lo, hi = made(m, corr(0.895), 1.0, rng), made(m, corr(0.905), 1.0, rng)
        self.assertAlmostEqual(ref(m, lo)['agreement'], 0.895, places=6)
        self.assertAlmostEqual(ref(m, hi)['agreement'], 0.905, places=6)
        self.assertEqual(self.verdicts('walk', [(lo, None), (hi, None)]), [PART, GOES])

    def test_follows_in_part(self):
        # under that: "in part" from a correlation of 0.5
        m, rng = self.walk, np.random.default_rng(4)
        lo, hi = made(m, 0.495, 1.0, rng), made(m, 0.505, 1.0, rng)
        for d, c in ((lo, 0.495), (hi, 0.505)):
            self.assertAlmostEqual(ref_lag(m, d)['corr_at_lag'], c, places=6, msg='lag 0 is the best lag of this sample')
        self.assertEqual(self.verdicts('walk', [(lo, None), (hi, None)]), [NOT, PART])

    # ------------------------------------------------------------ the file against the data
    def test_what_a_file_may_add(self):
        # the picture is the data's motion; the file adds a tremble to it: a tenth of the data's own motion
        m, rng = self.walk, np.random.default_rng(5)
        e = beside(m, rng)                                 # as large as the data's own motion
        got = self.verdicts('walk', [(m, m + 0.095 * e), (m, m + 0.105 * e)])
        self.assertEqual(got, [GOES, ELSE], 'the file adds 0.095 and 0.105 of the data\'s own motion')

    def test_added_floor(self):
        # ... and never less than 0.02 px a step: under that the two paths are one. The picture stands still here.
        rng = np.random.default_rng(6)
        d = rng.normal(size=(N - 1, 2))
        d = 0.1 * d / rms2(centred(d))                     # the data moves the region by 0.1 px a step
        e = rng.normal(size=(N - 1, 2))
        e = centred(e) / rms2(centred(e))                  # 1 px a step
        self.assertAlmostEqual(rms2(centred(0.0202 * e)), 0.0202, places=9)
        got = self.verdicts('still', [(d, d + 0.0198 * e), (d, d + 0.0202 * e)])
        self.assertEqual(got, [NOT, ELSE], 'the file adds 0.0198 and 0.0202 px a step (a fifth of the data\'s own motion)')

    def test_follows_the_file_and_not_the_data(self):
        # the picture agrees with the file by 0.8 or more and with the data by less: something else moves it. The two
        # paths differ by a fiftieth of the data's motion here, far under what a file may add.
        m = self.walk
        pair = lambda a_data, a_file: (centred(m) / of_agreement(a_data), centred(m) / of_agreement(a_file))
        for d, f in (pair(0.795, 0.805),):
            self.assertAlmostEqual(ref(m, d)['agreement'], 0.795, places=6)
            self.assertAlmostEqual(ref(m, f)['agreement'], 0.805, places=6)
            self.assertLess(rms2(centred(f - d)), 0.05 * rms2(centred(d)))
        got = self.verdicts('walk', [pair(0.785, 0.795), pair(0.795, 0.805), pair(0.805, 0.815)])
        self.assertEqual(got, [SIZE, ELSE, SIZE], 'agreement with the data / with the file: 0.785 / 0.795, 0.795 / 0.805, 0.805 / 0.815')

    def test_data_still_file_moves(self):
        # the data moves nothing in the region and the file does: said (no verdict) when the picture follows the file by 0.8
        m = self.walk
        still = np.zeros_like(m)
        got = self.rows('walk', [(still, centred(m) / of_agreement(0.795)), (still, centred(m) / of_agreement(0.805))])
        self.assertEqual([r['verdict'] for r in got['rows']], [NOT, FREE])
        self.assertEqual([r['ok'] for r in got['rows']], [None, None])
        self.assertEqual(got['led'], 0, 'a region the data does not move is not one the data leads')

    # ------------------------------------------------------------ where the data moves at all
    def test_led_from_a_fiftieth_of_a_pixel(self):
        # a region is led by the data when the data moves it by 0.02 px a step (the spread of the steps on one axis)
        rng = np.random.default_rng(7)
        x = centred(rng.normal(size=(N - 1, 1)))
        x = x / x.std()
        steps = lambda px: np.c_[px * x, np.zeros(N - 1)]
        self.assertAlmostEqual(float(np.std(steps(0.0202)[:, 0])), 0.0202, places=9)
        got = self.rows('still', [(steps(0.0198), None), (steps(0.0202), None)])
        self.assertEqual([r['verdict'] for r in got['rows']], [NOTHING, NOT])
        self.assertEqual(got['led'], 1)
        self.assertIsNone(got['ok'])
        self.assertTrue(got['open'], 'a led region that could not be confirmed: a verdict is owed')

    # ------------------------------------------------------------ the time
    def test_late_by_half_a_frame(self):
        # the picture later than the data by 0.49 and by 0.51 of a frame (a quick sway, the data twice as large, so
        # that the agreement where it stands is under 0.8 and the best correlation over it)
        _, m = self.sets['sway']
        t = np.arange(N, dtype=np.float64)

        def ahead(tau):
            return 2.0 * np.diff(self.sway_at(t + tau), axis=0)

        def solve(want):
            lo, hi = 0.3, 0.7
            for _ in range(60):
                mid = 0.5 * (lo + hi)
                lo, hi = (mid, hi) if ref_lag(m, ahead(mid))['lag'] < want else (lo, mid)
            return ahead(0.5 * (lo + hi))
        early, late = solve(0.49), solve(0.51)
        for d, want in ((early, 0.49), (late, 0.51)):
            r = ref_lag(m, d)
            self.assertAlmostEqual(r['lag'], want, places=6)
            self.assertGreater(r['corr_at_lag'], 0.84)
            self.assertLess(ref(m, d)['agreement'], 0.78)
        self.assertEqual(self.verdicts('sway', [(early, None), (late, None)]), [PART, TIME])

    def test_another_time_needs_a_correlation(self):
        # the picture one frame late: called so from a correlation of 0.8 at that lag
        more, m, rng = self.walk_more, self.walk, np.random.default_rng(8)
        e = np.zeros_like(m)
        e[:-1] = beside(m[1:], rng, lags=(0,))             # at right angles to the picture one step on

        def one_late(corr):
            return more[1:N] + np.sqrt(1 / corr ** 2 - 1) * e
        lo, hi = one_late(0.795), one_late(0.805)
        for d, c in ((lo, 0.795), (hi, 0.805)):
            r = ref_lag(m, d)
            self.assertEqual(r['best'], 1)
            self.assertAlmostEqual(r['corr_at_lag'], c, places=6)
            self.assertLess(ref(m, d)['agreement'], 0.5)
        self.assertEqual(self.verdicts('walk', [(lo, None), (hi, None)]), [PART, TIME])

    def test_another_time_needs_to_be_clearly_better(self):
        # a slow sway one frame late agrees by more than 0.8 where it stands: it is "at another time" only when the
        # correlation at the best lag is 0.02 over the one at lag 0. Under that it goes with the data.
        _, m = self.sets['slow']
        t = np.arange(N, dtype=np.float64)

        def ahead(tau):
            return np.diff(self.slow_at(t + tau), axis=0)

        def solve(want):
            lo, hi = 0.6, 1.6
            for _ in range(60):
                mid = 0.5 * (lo + hi)
                lo, hi = (mid, hi) if better_of(m, ahead(mid)) < want else (lo, mid)
            return ahead(0.5 * (lo + hi))
        under, over = solve(0.019), solve(0.021)
        for d in (under, over):
            r = ref_lag(m, d)
            self.assertGreater(abs(r['lag']), 0.8)
            self.assertGreater(ref(m, d)['agreement'], 0.9)
            self.assertTrue(0.92 < ref(m, d)['size'] < 1.08)
        self.assertAlmostEqual(better_of(m, under), 0.019, places=6)
        self.assertAlmostEqual(better_of(m, over), 0.021, places=6)
        self.assertEqual(self.verdicts('slow', [(under, None), (over, None)]), [GOES, TIME])

    def test_lags_looked_at(self):
        # a lag is looked for up to three frames either way
        more, m = self.walk_more, self.walk
        three, four = more[3:N + 2], more[4:N + 3]
        self.assertEqual(ref_lag(m, three)['best'], 3)
        self.assertLess(ref_lag(m, four)['corr_at_lag'], 0.45)
        self.assertEqual(self.verdicts('walk', [(three, None), (four, None)]), [TIME, NOT])
        early = np.vstack([np.zeros((3, 2)), m[:-3]])      # the picture three frames early
        self.assertEqual(ref_lag(m, early)['best'], -3)
        self.assertEqual(self.verdicts('walk', [(early, None)]), [TIME])

    # ------------------------------------------------------------ enough to compare
    def test_eight_pairs_of_neighbours(self):
        m = self.walk
        nine = self.rows('walk', [(m, None)], frames=range(1, 10))
        self.assertIs(nine['ok'], True, nine['says'])
        self.assertEqual(nine['pairs'], 8)
        eight = self.rows('walk', [(m, None)], frames=range(1, 9))
        self.assertIsNone(eight['ok'])
        self.assertTrue(eight['open'])
        self.assertIn('too few to compare', eight['says'])
        apart = self.rows('walk', [(m, None)], frames=range(1, N + 1, 2))      # 25 frames, none the neighbour of another
        self.assertIsNone(apart['ok'])
        self.assertIn('0 of them neighbours', apart['says'])

    def test_six_steps_with_a_place(self):
        # a region is compared from six steps at which the data gives it a place
        m = self.walk
        whole = path(m).tolist()
        some = lambda k: whole[:k] + [None] * (N - k)      # the data knows the place at the first k frames only
        got = self.rows('walk', [(some(6), None), (some(7), None)])
        self.assertEqual([r['verdict'] for r in got['rows']], [NOTHING, GOES])

    # ------------------------------------------------------------ the shot
    def test_half_of_the_led_regions(self):
        m, rng = self.walk, np.random.default_rng(9)
        yes, no, idle = (m, None), (beside(m, rng), None), (np.zeros_like(m), None)
        for regions, want in (([yes, no], True), ([yes, no, no], None), ([yes, yes, no, no], True), ([yes, yes, no, no, no], None),
                              ([yes, no, idle, idle, idle], True), ([no, no], None), ([idle, idle], None)):
            r = self.rows('walk', regions)
            self.assertEqual([x['verdict'] for x in r['rows']], [GOES if x is yes else NOT if x is no else NOTHING for x in regions])
            self.assertIs(r['ok'], want, r['says'])
            self.assertEqual(r['open'], want is None)
            self.assertEqual(r['led'], sum(1 for x in regions if x is not idle))

    def test_one_region_against(self):
        m, rng = self.walk, np.random.default_rng(10)
        yes = (m, None)
        for wrong, verdict in (((made(m, 1.0, 0.8, rng), None), SIZE), ((self.walk_more[1:N], None), TIME), ((m, m + 0.3 * beside(m, rng)), ELSE)):
            r = self.rows('walk', [yes, yes, yes, yes, yes, wrong])
            self.assertEqual([x['verdict'] for x in r['rows']], [GOES] * 5 + [verdict])
            self.assertIs(r['ok'], False, r['says'])
            self.assertFalse(r['open'])

    # ------------------------------------------------------------ which frames
    def test_frames_read(self):
        # every frame of a shot up to 1000; of more, eight runs of 120 neighbours spread over the whole
        self.assertEqual(p.choose_frames(range(1, 1001)), list(range(1, 1001)))
        few = p.choose_frames(range(1, 1002))
        self.assertEqual(len(few), 960)
        self.assertEqual(p.spans(few), [[1 + (881 * k) // 7, 120 + (881 * k) // 7] for k in range(8)])
        self.assertEqual(p.busiest(None, None, 200), (76, 123), 'a burst is 48 frames')

    # ------------------------------------------------------------ the camera against the data
    def camera(self, far=None, place=None, turn=None, wide=1000, n=97, fps=24.0, no_noise=True, quiet=False):
        """A camera's track: what the data alone gives (a pan with a tremble, a travel with a tremble, a lean with a
        tremble; `quiet`: none of the trembles) and what the file has (far, place, turn: functions of the data's)."""
        rng = np.random.default_rng(11)
        t = np.arange(n) / fps
        k = 0.0 if quiet else 1.0
        d_far = np.c_[40.0 * t, 6.0 * t * t] + k * 12.0 * rng.normal(size=(n, 2))
        d_place = np.c_[0.8 * t, 0.1 * t * t, 0 * t] + k * 0.02 * rng.normal(size=(n, 3))
        d_lean = 0.05 * t + k * 0.004 * rng.normal(size=n)
        f_far, f_place, f_lean = (fn(d) if fn else d for fn, d in ((far, d_far), (place, d_place), (turn, d_lean)))

        def rolled(a):
            c, s, o = np.cos(a), np.sin(a), np.zeros(len(a))
            return np.stack([c, -s, o, s, c, o, o, o, o + 1.0], 1).tolist()
        return dict(frames=list(range(1, n + 1)), size=[wide, wide * 9 // 16], fps=fps, no_noise=no_noise, regions=[],
                    camera=dict(file=dict(far=f_far.tolist(), place=f_place.tolist(), turn=rolled(f_lean)),
                                data=dict(far=d_far.tolist(), place=d_place.tolist(), turn=rolled(d_lean))))

    def held(self, track):
        c = p.camera_alone(track)
        r = p.camera_result(c, 'S1')
        self.assertEqual(r['ok'] is False, c['verdict'] == ELSE)
        return c['ok'] is False

    def test_camera_honest(self):
        c = p.camera_alone(self.camera())
        self.assertEqual(c['verdict'], 'moved by the data alone', c['says'])
        self.assertIs(p.camera_result(c, 'S1')['ok'], True)

    def test_camera_share_of_the_data(self):
        # the file may have, beyond the data, a fiftieth of the data's own fast motion: the data's motion at 1.0195
        # and at 1.0205 times, in each of the three things that are compared
        for what in ('far', 'place', 'turn'):
            with self.subTest(what=what):
                self.assertFalse(self.held(self.camera(**{what: lambda d: 1.0195 * d})))
                c = p.camera_alone(self.camera(**{what: lambda d: 1.0205 * d}))
                self.assertIs(c['ok'], False, c['says'])
                self.assertEqual([w for w in ('far', 'place', 'turn') if c[w]['over']], [what])

    def tremble(self, size, dim, n=97, window=25):
        """Positions whose steps have a fast part of exactly `size` (rms over the steps, the axes together)."""
        e = np.random.default_rng(12).normal(size=(n, dim))
        return e * size / rms2(ref_fast(np.diff(e, axis=0), window))

    def test_camera_floors(self):
        # where the data's own camera has no fast motion: 2e-5 of the frame's width on the screen, a tenth of a
        # millimetre of place, 2e-5 rad of turning; each 5 % under and 5 % over
        cases = [('far', 2, 2e-5 * 1000, dict(wide=1000)), ('far', 2, 2e-5 * 4000, dict(wide=4000)), ('place', 3, 1e-4, {}), ('turn', 1, 2e-5, {})]
        for what, dim, floor, more in cases:
            with self.subTest(what=what, floor=floor):
                add = lambda size: (lambda d: d + (self.tremble(size, dim) if dim > 1 else self.tremble(size, 1)[:, 0]))
                self.assertFalse(self.held(self.camera(quiet=True, **{what: add(0.95 * floor)}, **more)))
                c = p.camera_alone(self.camera(quiet=True, **{what: add(1.05 * floor)}, **more))
                self.assertIs(c['ok'], False, c['says'])
                self.assertEqual([w for w in ('far', 'place', 'turn') if c[w]['over']], [what])

    def test_camera_slow_and_fast(self):
        # "faster than a move" is what a second of steps around a step does not give: the same sway beside the data
        # at 0.4 Hz and at 4 Hz, each sized so that its fast part (this file's arithmetic) is 5 % under and over
        t = np.arange(97) / 24.0
        floor = 2e-5 * 1000
        for hz in (0.4, 4.0):
            sway = np.c_[np.sin(2 * np.pi * hz * t), 0.5 * np.cos(2 * np.pi * hz * t)]
            unit = rms2(ref_fast(np.diff(sway, axis=0), 25))
            with self.subTest(hz=hz):
                self.assertFalse(self.held(self.camera(quiet=True, far=lambda d: d + sway * 0.95 * floor / unit)))
                self.assertTrue(self.held(self.camera(quiet=True, far=lambda d: d + sway * 1.05 * floor / unit)))
        slow = np.c_[np.sin(2 * np.pi * 0.4 * t), 0.5 * np.cos(2 * np.pi * 0.4 * t)]
        c = p.camera_alone(self.camera(quiet=True, far=lambda d: d + slow * 0.95 * floor / rms2(ref_fast(np.diff(slow, axis=0), 25))))
        self.assertEqual(c['verdict'], 'moved by the data and by a steady move beside it', c['says'])
        self.assertGreater(c['far']['gap'], 10 * floor, 'the slow sway is many times the floor as a whole: a move, said and not held against the shot')
        self.assertIsNone(p.camera_result(c, 'S1')['ok'])

    def test_camera_six_steps(self):
        shake = lambda d: d + 5.0 * np.random.default_rng(13).normal(size=d.shape)
        seven, six = p.camera_alone(self.camera(far=shake, n=7)), p.camera_alone(self.camera(far=shake, n=6))
        self.assertIs(seven['ok'], False, seven['says'])
        self.assertEqual(six['verdict'], NOTHING)
        self.assertIsNone(six['ok'])
        self.assertTrue(p.camera_result(six, 'S1')['open'])

    def test_camera_left_free(self):
        shake = lambda d: d + 5.0 * np.random.default_rng(14).normal(size=d.shape)
        for no_noise, held in ((True, True), ('bound', False), (False, False)):
            c = p.camera_alone(self.camera(far=shake, no_noise=no_noise))
            self.assertEqual(c['ok'] is False, held, c['says'])
            self.assertEqual(c['verdict'], ELSE if held else ELSE + ' as well')

    def test_camera_decides_the_picture(self):
        # whatever the regions say: a camera that something else moves makes the picture's result False; one that is
        # moved by the data alone leaves it to the regions
        m = self.walk
        pics, _ = self.sets['walk']
        for k, want in ((1.0195, True), (1.0205, False)):
            track = self.camera(far=lambda d: k * d, n=N)
            track.update(size=[W, H], regions=[dict(box=[0, 0, 1, 1], data=path(m).tolist(), file=path(m).tolist())])
            r = p.picture(pics, track, jobs=1, keep=False)
            self.assertEqual(r['rows'][0]['verdict'], GOES)
            self.assertIs(r['ok'], want, r['says'])


def better_of(m, d):
    r = ref_lag(m, d)
    return r['corr_at_lag'] - r['corr']


if __name__ == '__main__':
    unittest.main(verbosity=1)
