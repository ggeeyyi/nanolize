# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Every limit of the tests of a simulation program (kit/proofs.py: step rates, ring-down, sweep, step response, cause
and effect, "the same data twice"), held from both sides by what the test SAYS: for each limit one made-up program
just inside it and one just outside, and the verdict each gets today. A limit that is moved either way turns one of
the two verdicts, and this test fails. Nothing here reads a number of the kit: each sample states its own numbers,
and the test first shows that the sample stands where it says (the measured share, spread or fit is asserted beside
the verdict), so a sample that drifts away from its limit fails here too and is not mistaken for a pass.

    python proof_program_limits.py TREE        exit 0 = pass        (numpy; no Blender, no GPU, no ffmpeg; a few seconds)

The limits, and how far a sample stands from each:
  step rates           within 2 % (rms) of the range                      "converges"          1.95 % | 2.05 %
                       how much the channel moves agrees within 10 %      "statistics only"    9.5 %  | 10.5 %, both ways
                       nine tenths of the difference in 1 moment of 500   "differs at moments" one moment either side
  ring-down            one mode explains 98 % of the signal               "one mode"           98.06 % | 97.98 %
                       the decrement changes by a quarter between swings  "one mode"           24.5 %  | 26.2 %
  sweep                half of the motion is at the driven frequency      "answers"            50.5 %  | 49.5 %
  cause and effect     a channel at rest moves under 1 % of its range     "at rest"            0.95 %  | 1.05 %
  step response        "stays within 2 %": the time it reports            a ripple of 1.9 % | 2.1 % that ends late
  the program twice    two runs of the program write the same bytes       a program that reads the clock
The step rates and cause and effect are held a second time through check_program, the one way a proof run calls them:
a proof run passes no limit of its own, so these defaults are the limits of every proof.

The programs are made up for the limit they stand at (a sine with an offset that goes with the step, a swing whose
pitch creeps, an output with a hum the input does not make). Nothing here is about any film or any kind of thing.

This file pins today's standard and changes nothing. A change of kit/proofs.py that moves one of these verdicts has to
say so, limit by limit: the test that fails names the limit.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

tree = Path(sys.argv.pop(1)).resolve()
sys.path[:0] = [str(tree), str(tree / 'kit')]
import c2vtree  # noqa: E402,F401
import channels  # noqa: E402
import proofs as p  # noqa: E402

TAU = 2 * np.pi
RATES = (240, 480, 960)


def moments(rate, seconds):
    return np.arange(int(round(seconds * rate))) / rate


# ---------------------------------------------------------------- the made-up programs (whole runs: rate, seconds, changes)
def lifted(rate=480.0, seconds=10.0, lift=0.0):
    """A slow sine of range 2 that stands higher by lift / rate: against the run at 960 the run at 480 is off by
    lift / 960 everywhere and the run at 240 by three times that, as the error of an integration shrinks."""
    return dict(y=np.sin(TAU * 0.2 * moments(rate, seconds)) + lift / rate)


def parted(rate=480.0, seconds=10.0, size=1.0):
    """A sine that begins elsewhere at every step rate (the curves part) and, below 900 steps a second, swings `size`
    times as far: how much the channel moves differs by |size - 1|."""
    return dict(y=(size if rate < 900 else 1.0) * np.sin(TAU * 1.0 * moments(rate, seconds) + 960.0 / rate))


def ticked(rate=480.0, seconds=10.0, ticks=0):
    """A very slow sine; below 900 steps a second `ticks` single moments, evenly spread, stand off by a half (a switch
    that falls a step later, `ticks` times)."""
    t = moments(rate, seconds)
    y = np.sin(TAU * 0.05 * t)
    if rate < 900 and ticks:
        y[np.round(np.linspace(2.0, seconds - 2.0, int(ticks)) * rate).astype(int)] += 0.5
    return dict(y=y)


def hummed(rate=480.0, seconds=10.0, push=None, hum=0.0):
    """The output is the input, and on it a hum at 7 Hz that the input does not make."""
    t = moments(rate, seconds)
    u = np.array([push(x) for x in t]) if callable(push) else np.zeros(len(t))
    return dict(y=u + hum * np.sin(TAU * 7.0 * t))


def stepped(rate=480.0, seconds=10.0, push=1.0, hum=0.0):
    """The push lifts the output by 1 at half time; a hum at 3 Hz stays whatever the push does."""
    t = moments(rate, seconds)
    return dict(y=(0.0 if push is None else float(push)) * (t >= seconds / 2) + hum * np.sin(TAU * 3.0 * t))


def lagged(rate=480.0, seconds=10.0, push=None, ripple=0.0):
    """The output follows the input with a lag of a tenth of a second; for three seconds after a change of the input
    it stands off by `ripple` times that change."""
    t = moments(rate, seconds)
    u = np.array([push(x) for x in t]) if callable(push) else np.zeros(len(t))
    y, k = np.zeros(len(t)), 1 - np.exp(-1 / (0.1 * rate))
    for i in range(1, len(t)):
        y[i] = y[i - 1] + (u[i - 1] - y[i - 1]) * k
    late = int(round(3.0 * rate))
    return dict(y=y + ripple * (u - np.concatenate([np.full(late, u[0]), u[:-late]])))


def swing(seconds=6.0, rate=480.0, creep=0.0, lean=0.0):
    """A decaying swing (2 Hz, damping ratio 0.05) whose pitch creeps up (`creep`, rad/s^2: one mode explains less of
    it) or that leans to one side as far as it swings (`lean`: every other swing is larger)."""
    t = moments(rate, seconds)
    return np.exp(-0.05 * TAU * 2.0 * t) * (np.cos(TAU * 2.0 * t + 0.5 * creep * t * t) + lean)


def row(res, channel='y'):
    return [r for r in res['rows'] if r['channel'] == channel][0]


FILE = '''"""A made-up program for the limits of the step rates and of cause and effect, as a proof run reads it."""
import numpy as np

RATE = 480.0
PROOF = dict(seconds=10.0, rates=(240, 480, 960), cause=[dict(change=dict(push=None), rest=['hum'], what='the push taken away')])


def run(rate=RATE, seconds=10.0, push=1.0, lift=LIFT, hum=HUM):
    t = np.arange(int(round(seconds * rate))) / rate
    return dict(y=np.sin(2 * np.pi * 0.2 * t) + lift / rate,
                hum=(0.0 if push is None else float(push)) * (t >= seconds / 2) + hum * np.sin(2 * np.pi * 3.0 * t))
'''

TWICE = '''import math, os
HERE = os.path.dirname(os.path.abspath(__file__))
import channels
class S: a, w = 0.6, 0.0
def step(s, dt, t):
    s.w += (-49.0 * math.sin(s.a) - 0.3 * s.w) * dt
    s.a += s.w * dt
def record(s, t):
    return dict(angle=s.a, bob=(math.sin(s.a), 0.0, 2 - math.cos(s.a), 0.0, -s.a, 0.0))
P = channels.plan(HERE)
ch = channels.run(step, S(), P['rate'], P['seconds'], record, t0=P['t0'])
EXTRA
channels.save(os.path.join(HERE, 'data'), P['rate'], ch, [], dict(program='simulate.py', seed=1), fps=P['fps'], frames=P['frames'], t0=P['t0'])
'''


class Limits(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    # ------------------------------------------------------------ step rates
    def test_converges_within_two_percent_of_the_range(self):
        for share, verdict, ok in ((0.0195, 'converges', True), (0.0205, 'converging', None)):
            res = p.converge(lifted, rates=RATES, rate=480, changes=dict(lift=share * 2 * 960), keep=False)
            r = row(res)
            self.assertAlmostEqual(r['rms_share'], share, delta=0.0002, msg='the sample stands where it says')
            self.assertLess(r['rms_fast'], 1e-12, 'the difference has no fast part: only its size decides')
            self.assertEqual((r['verdict'], res['ok']), (verdict, ok), '%.2f %% of the range: %s' % (100 * share, res['says']))

    def test_statistics_only_within_ten_percent(self):
        for size, verdict in ((1.095, 'statistics only'), (1.105, 'depends on the step'), (0.905, 'statistics only'), (0.895, 'depends on the step')):
            res = p.converge(parted, rates=RATES, rate=480, changes=dict(size=size), keep=False)
            r = row(res)
            self.assertAlmostEqual(r['by_rate']['480']['spread'], abs(size - 1), delta=0.0005, msg='the sample stands where it says')
            self.assertGreater(r['rms_share'], 0.25, 'the curves part: neither "converges", "converging" nor "differs at moments"')
            self.assertEqual((r['verdict'], res['ok']), (verdict, False), 'moves %.3f times as far: %s' % (size, res['says']))

    def test_differs_at_moments_one_in_five_hundred(self):
        seen = {}
        for ticks in range(16, 25):
            res = p.converge(ticked, rates=RATES, rate=480, seconds=20.0, changes=dict(ticks=ticks), keep=False)
            r = row(res)
            self.assertLess(r['rms_share'], 0.02, 'small against the range: only where the difference sits decides')
            self.assertGreater(r['rms_fast'], 100 * 0.05 * r['fast'], 'not small against the channel\'s own fast part')
            seen[ticks] = (r['moments'], r['verdict'], res['ok'])
        inside = [k for k, v in seen.items() if v[0] <= 1 / 500.0]
        outside = [k for k, v in seen.items() if v[0] > 1 / 500.0]
        self.assertTrue(inside and outside and max(inside) + 1 == min(outside), seen)
        self.assertGreater(seen[max(inside)][0], 0.0019, 'the last sample inside stands at the limit: %r' % (seen,))
        self.assertLess(seen[min(outside)][0], 0.0021, 'the first sample outside stands at the limit: %r' % (seen,))
        for k in inside:
            self.assertEqual(seen[k][1:], ('differs at moments', None), '%d moments: %r' % (k, seen[k]))
        for k in outside:
            self.assertEqual(seen[k][1:], ('statistics only', False), '%d moments: %r' % (k, seen[k]))

    # ------------------------------------------------------------ ring-down
    def test_one_mode_explains_98_percent(self):
        for creep, one in ((0.205, True), (0.21, False)):
            rd = p.ringdown(swing(creep=creep), 480.0, keep=False)
            self.assertTrue(rd['oscillates'] and rd['decrement']['spread'] < 0.2 and abs(rd['decrement']['zeta'] - rd['zeta']) < 0.1 * rd['zeta'],
                            'nothing but the fit decides: %r' % (rd['decrement'],))
            self.assertAlmostEqual(rd['r2'], 0.9806 if one else 0.9798, delta=0.0003, msg='the sample stands where it says')
            self.assertEqual((rd['one_mode'], rd['ok']), (one, one), rd['says'])
            self.assertIn('One decaying oscillation' if one else 'Not one decaying oscillation', rd['says'])

    def test_decrement_changes_by_a_quarter(self):
        for lean, spread, one in ((0.0058, 0.245, True), (0.0062, 0.262, False)):
            rd = p.ringdown(swing(lean=lean), 480.0, keep=False)
            self.assertTrue(rd['oscillates'] and rd['r2'] > 0.9999 and abs(rd['decrement']['zeta'] - rd['zeta']) < 0.1 * rd['zeta'],
                            'nothing but the spread of the decrement decides: %r' % (rd,))
            self.assertAlmostEqual(rd['decrement']['spread'], spread, delta=0.002, msg='the sample stands where it says')
            self.assertEqual((rd['one_mode'], rd['ok']), (one, one), rd['says'])

    # ------------------------------------------------------------ sweep
    def test_sweep_half_of_the_motion_follows(self):
        for power, ok in ((0.98, True), (1.02, False)):        # the hum's power against that of the answer: follows = 1 / (1 + power)
            res = p.sweep(hummed, 1.0, 2.0, input='push', output='y', n=2, refine=0, rate=480, changes=dict(hum=float(np.sqrt(power))), keep=False)
            self.assertEqual([round(r['hz'], 6) for r in res['rows']], [1.0, 2.0])
            for r in res['rows']:
                self.assertAlmostEqual(r['follows'], 1 / (1 + power), delta=1e-6, msg='the sample stands where it says')
                self.assertAlmostEqual(r['gain'], 1.0, delta=1e-6)
            self.assertIs(res['ok'], ok, res['says'])
            self.assertEqual('does not answer' in res['says'], not ok, res['says'])

    # ------------------------------------------------------------ cause and effect
    def test_at_rest_under_one_percent_of_the_range(self):
        for share, verdict, ok in ((0.0095, 'at rest', True), (0.0105, 'moves although the stated cause is gone', False)):
            hum = share / (2 * (1 - share))                 # the range with the push is 1 + 2 hum, without it 2 hum
            go = p.runner(stepped)
            a, b = go(hum=hum), go(hum=hum, push=None)
            self.assertAlmostEqual(float(np.ptp(b['y']) / np.ptp(a['y'])), share, delta=1e-5, msg='the sample stands where it says')
            res = p.cause(stepped, dict(push=None), dict(rest=['y']), base=dict(hum=hum), keep=False)
            self.assertEqual((row(res)['verdict'], res['ok']), (verdict, ok), '%.2f %% of the range: %s' % (100 * share, res['says']))

    # ------------------------------------------------------------ step response
    def test_settle_is_the_time_within_two_percent(self):
        for ripple, lo, hi in ((0.019, 0.30, 0.35), (0.021, 2.99, 3.01)):
            res = p.step_response(lagged, input='push', output='y', step=1.0, at=1.0, seconds=9.0, rate=480, changes=dict(ripple=ripple), keep=False)
            self.assertTrue(res['ok'] and abs(res['gain'] - 1) < 1e-6, res)
            self.assertTrue(lo < res['settle'] < hi, 'a ripple of %.1f %% until 3 s after the jump: settle %r' % (100 * ripple, res['settle']))
        res = p.step_response(lagged, input='push', output='y', step=1.0, at=1.0, seconds=9.0, rate=480, keep=False)
        self.assertAlmostEqual(res['settle'], 0.1 * np.log(50), delta=2.5 / 480, msg='a lag of 0.1 s is within 2 % after 0.1 ln 50 s')

    # ------------------------------------------------------------ the limits as a proof run applies them
    def test_a_proof_run_passes_no_limit_of_its_own(self):
        want = {'inside': ('converges', 'at rest', True), 'outside': ('converging', 'moves although the stated cause is gone', False)}
        for name, (lift, share) in (('inside', (0.0195, 0.0095)), ('outside', (0.0205, 0.0105))):
            d = self.root / name
            d.mkdir()
            (d / 'simulate.py').write_text(FILE.replace('LIFT', repr(lift * 2 * 960)).replace('HUM', repr(share / (2 * (1 - share)))))
            found = p.check_program(d / 'simulate.py', log=lambda *a: None, keep=False)
            by = {r['kind']: r for r in found}
            self.assertEqual(sorted(by), ['cause', 'converge', 'noise', 'repeat'], [(r['kind'], r.get('error')) for r in found])
            self.assertEqual((row(by['converge'])['verdict'], row(by['cause'], 'hum')['verdict'], by['cause']['ok']), want[name],
                             (by['converge']['says'], by['cause']['says']))
            self.assertAlmostEqual(row(by['converge'])['rms_share'], lift, delta=0.0002)

    # ------------------------------------------------------------ the program twice
    def test_two_runs_that_write_different_bytes(self):
        clock = 'import time; ch["angle"][5] += time.time() % 1000.0 * 1e-6'
        for name, extra, same in (('steady', '', True), ('clock', clock, False)):
            out = self.root / name / 'out'
            out.mkdir(parents=True)
            (out / 'contracts.json').write_text(json.dumps(dict(fps=24, shots=[dict(id='S1', frames=24)], data=dict(
                rate=480, channels=[dict(name='bob', kind='pose', to='RIG_bob'), dict(name='angle', kind='free')]))))
            (out / 'simulate.py').write_text(TWICE.replace('EXTRA', ''))
            made = channels.run_program(str(out / 'simulate.py'), say=lambda *a: None)       # the data of the film: of the steady program
            self.assertTrue(made['ok'] and made['deterministic'], made)
            (out / 'simulate.py').write_text(TWICE.replace('EXTRA', extra))
            spec = self.root / name / 'SPEC.json'
            spec.write_text(json.dumps(dict(contract='out/contracts.json', program='out/simulate.py', data='out/data', picture=False)))
            p.all_of(spec, self.root / name / 'proof', log=lambda *a: None)
            results = json.loads((self.root / name / 'proof' / 'proof.json').read_text())['results']
            twice = [r for r in results if r.get('kind') == 'program' and 'twice' in r.get('title', '')]
            self.assertEqual(len(twice), 1, [(r.get('kind'), r.get('title'), r.get('error')) for r in results])
            r = twice[0]
            self.assertEqual(r.get('how'), 'kit/channels.py run_program', 'the data lane\'s own function ran it: %r' % (r,))
            self.assertEqual((r['ok'], r['same_bytes'], r['rows'][0]['same']), (same, same, same), r['says'])
            self.assertIn('the same bytes' if same else 'DIFFERENT bytes', r['says'])
            done = json.loads((self.root / name / 'proof' / 'done.json').read_text())
            self.assertEqual(r['title'] in done['failed'], not same, done)


if __name__ == '__main__':
    unittest.main(verbosity=2)
