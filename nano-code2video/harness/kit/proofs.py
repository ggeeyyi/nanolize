#!/usr/bin/env python3
# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Evidence for motion that comes from data: tests of the program that made the data, and the picture checked
against the data.

A film that says "everything moves because of a simulation" is asked three things:
  1. Is the program a simulation, or a filter over noise?   ringdown, sweep, step_response, converge, cause, repeat,
                                                            no_hidden_noise, ranges
  2. Does the picture move as the data says?                picture (the command `frames`)
  3. Can a viewer see it?                                   the telemetry film, kit/telemetry.py

    import sys; sys.path.insert(0, "/home/c2v/kit"); import proofs
    proofs.converge(make, rates=(240, 480, 960), seconds=8)        # each routine returns its table and keeps it
    proofs.cause(make, dict(push=None), dict(at=1.0, moves=['x'], still=['lamp']))
    proofs.report('out')                                           # out/PROOF.md, out/proof.json, out/proof/*.png

    python3 proofs.py run   out/simulate.py [--out out] [--data out/data]  everything the program declares (PROOF), and the report
    python3 proofs.py noise out/simulate.py                                where the program draws random numbers
    python3 proofs.py frames RUN_OR_FOLDER --shot S1 [--channel cam] [--box x0,y0,x1,y1 ...] [--out DIR] [--burst N]
    python3 proofs.py all   SPEC.json OUT                                  the proof run of a scene (proofrun.py writes SPEC.json)

The routines know nothing of the subject. They see a program through one small protocol (card proof.md):

    def make(rate=480.0, **changes):        in the program (out/simulate.py): one fresh simulation
        return state, step, read            step(state, dt, t) advances it; read(state) -> {channel: number or tuple}

`changes` are the things a test may alter, by the names the program gives them: a number replaces a parameter
(mass=2.0), None takes a thing away (bump=None), a function of the time in seconds replaces an input
(push=lambda t: ...). A program that does not step in Python may give `run(rate=480.0, seconds=10.0, **changes)
-> {channel: values}` instead. Either is turned into the same thing by runner(); every routine below takes the
function, the module, or the path of the program.

Needs numpy and the standard library. Pictures are read with ffmpeg, and the place the data predicts for a point
of the picture comes from Blender (kit/prooftrack.py); neither is needed by the tests of a program.

Seconds are the scene's clock wherever a shot is meant: second 0 is the start of frame 1 of the first shot, and
frame f of a shot with N frames of earlier shots before it is the moment (N + f - 1) / fps. A test of the program
alone counts from the start of its own run.
"""
import ast
import hashlib
import inspect
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import telemetry  # noqa: E402  (the drawing, the PNG files and the reader of the data folder)

load = telemetry.load
num = telemetry.num
RESULTS = []                                               # what the routines of this process found, in order: report() writes them
SAME, GAIN, LATE, ADDED = 0.9, (0.9, 1.1), 0.5, 0.1       # the same motion (correlation); the sizes and the lag (frames) that still count as the data's; what a file may add, as a share
FOLLOWS, PARTLY = 0.8, 0.5                                 # a correlation from which a picture "follows" the data, and "in part"
CAM_SHARE, CAM_FLOOR, CAM_PLACE = 0.02, 2e-5, 1e-4         # what may be left of the camera's fast motion: of the data's own; of the frame's width; in m
PROGRAM = 'simulate.py'                                    # the program's name where META.json does not give it
PINNED = ('data/channels.npz', 'data/events.jsonl', 'data/META.json')      # what a scene pins beside the program itself
MEANING = ('A difference that shrinks as the step rate goes up is the error of the integration: the program '
           'integrates something, and the finest run says how far the working rate is from it. A difference that '
           'does not shrink means the result hangs on the step itself (numbers drawn once per step, events that '
           'snap to steps, an integration at the edge of stability): the data is then one of many answers.')


def _keep(res, keep):
    if keep:
        RESULTS.append(res)
    return res


def reset():
    del RESULTS[:]


# ---------------------------------------------------------------- a program, as the routines see it
class Run(dict):
    """The channels of one run, {name: values (N,) or (N, k)}, with .rate, .n, .t and .events."""

    def __init__(self, channels, rate, events=()):
        super().__init__({k: np.asarray(v, np.float64) for k, v in channels.items()})
        self.rate = float(rate)
        self.events = list(events)

    @property
    def n(self):
        return max([len(v) for v in self.values()] or [0])

    @property
    def t(self):
        return np.arange(self.n) / self.rate


_LOADED = []


def load_program(path):
    """The program at a path as a module (its folder is put on the module path: it may import its neighbours)."""
    import importlib.util
    path = os.path.abspath(str(path))
    if os.path.dirname(path) not in sys.path:
        sys.path.insert(0, os.path.dirname(path))
    spec = importlib.util.spec_from_file_location('c2v_program_%d' % len(_LOADED), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    _LOADED.append(mod)
    return mod


def runner(program, seconds=None):
    """What every routine here calls: go(rate=None, seconds=None, **changes) -> Run; without a rate it runs at
    go.rate, the rate the program itself works at (its RATE, else the default of its own `rate`; 480 where it
    names none). program: the function `make`
    (it returns state, step, read), a whole-run function (any function that has a parameter `seconds`), a module
    that has `run` or `make`, or the path of such a program. seconds: how long a run is when the caller does not
    say (else the module's PROOF["seconds"], its SECONDS, or 10)."""
    if getattr(program, '_c2v_runner', False):
        if seconds is None:
            return program
        fn, whole, default, clock = program._fn, program._whole, float(seconds), program.rate
    else:
        mod = load_program(program) if isinstance(program, (str, Path)) else program
        default = None
        if not callable(mod):
            # A program may import channels.run for its own loop.
            fn = getattr(mod, 'make', None) or getattr(mod, 'run', None)
            if fn is None:
                raise ValueError('the program has neither make(rate=..., **changes) nor run(rate=..., seconds=..., **changes)')
            declared = getattr(mod, 'PROOF', None)
            default = (declared.get('seconds') if isinstance(declared, dict) else None) or getattr(mod, 'SECONDS', None)
        else:
            fn = mod
        params = inspect.signature(fn).parameters
        whole = 'seconds' in params
        clock = getattr(mod, 'RATE', None)                 # the program's own clock: a test that names no rate runs at it
        if clock is None and 'rate' in params and params['rate'].default is not inspect.Parameter.empty:
            clock = params['rate'].default
        try:
            clock = float(clock)
        except (TypeError, ValueError, OverflowError):
            clock = None
        if clock is None or not np.isfinite(clock) or clock <= 0:
            clock = 480.0
        default = float(seconds if seconds is not None else default or 10.0)

    def go(rate=None, seconds=None, **changes):
        rate = go.rate if rate is None else rate
        secs = default if seconds is None else float(seconds)
        if whole:
            got = fn(rate=rate, seconds=secs, **changes)
            got, ev = (got[0], got[1]) if isinstance(got, tuple) else (got, ())
            return Run(got, rate, ev)
        state, step, read = fn(rate=rate, **changes)
        try:                                               # the data card's record(state, t), also where its t has a default, or a read(state)
            inspect.signature(read).bind(state, 0.0)
            timed = True
        except (TypeError, ValueError):
            timed = False
        dt, rows = 1.0 / rate, []
        for i in range(int(round(secs * rate))):           # row i is the state at the moment i / rate, before its step
            # it may return the same dictionary every time, and arrays of the state that the step changes in place: a copy of every value
            rows.append({k: np.array(v, dtype=np.float64) for k, v in (read(state, i * dt) if timed else read(state)).items()})
            new = step(state, dt, i * dt)
            if new is not None:                            # as kit/channels.py run has it: a step may return the new state
                state = new
        return Run({k: np.array([r[k] for r in rows], np.float64) for k in (rows[0] if rows else {})}, rate)
    go._c2v_runner, go._fn, go._whole, go.seconds, go.rate = True, fn, whole, default, float(clock)
    return go


_SPEC = re.compile(r'\s*([^\[\]]+?)\s*(?:\[(\d+)\])?\s*')


def _col(run, spec):
    """One curve of a run: 'x', or 'body[2]' for the third column of a channel of several (without a choice: the first)."""
    m = _SPEC.fullmatch(str(spec))
    if not m or m[1] not in run:
        raise KeyError('no channel %r (there are: %s)' % (spec, ', '.join(sorted(run))))
    a = np.asarray(run[m[1]], np.float64)
    if a.ndim == 1:
        return m[1], a
    k = int(m[2] or 0)
    return '%s[%d]' % (m[1], k), a[:, k]


def _cols(run, spec=None):
    """Every curve of a run, or of one channel of it: [(label, values)]."""
    out = []
    for name in ([spec] if spec else list(run)):
        m = _SPEC.fullmatch(str(name))
        if not m or m[1] not in run:
            raise KeyError('no channel %r (there are: %s)' % (name, ', '.join(sorted(run))))
        a = np.asarray(run[m[1]], np.float64)
        if a.ndim == 1:
            out.append((m[1], a))
        elif m[2] is not None:
            out.append(('%s[%s]' % (m[1], m[2]), a[:, int(m[2])]))
        else:
            out += [('%s[%d]' % (m[1], k), a[:, k]) for k in range(a.shape[1])]
    return out


def _thin(x, y, most=1500):
    """A curve for a plot: no more points than a plot can show."""
    k = max(1, len(y) // most)
    return np.asarray(x)[::k], np.asarray(y)[::k]


def _within(v, pair):
    return v is not None and pair is not None and pair[0] <= v <= pair[1]


# ---------------------------------------------------------------- signals
def _extremes(y, dt):
    """The turning points of a curve: [(seconds, value)], each placed between samples by a parabola."""
    s = np.sign(np.diff(y))
    i = np.where(s != 0, np.arange(len(s)), 0)
    np.maximum.accumulate(i, out=i)
    s = s[i]                                               # a flat stretch counts with the slope before it
    out = []
    for k in np.where(s[:-1] * s[1:] < 0)[0] + 1:
        p, q, r = y[k - 1], y[k], y[k + 1]
        den = p - 2 * q + r
        o = 0.0 if den == 0 else 0.5 * (p - r) / den
        out.append(((k + o) * dt, q - 0.25 * (p - r) * o))
    return out


def ringdown(x, rate, start=None, name=None, expect=None, keep=True):
    """Frequency and damping ratio of a decaying oscillation: x after the kick, `rate` samples a second
    (start: seconds to leave out at the beginning).

    Two readings that do not share their method: a fit (each sample from the two before it, an eighth of a period
    apart: the two roots of that rule are the decay and the frequency of one mode, exactly, whatever the phase and
    the rest level), and the logarithmic decrement (the ratio of each swing to the next, and the time between
    them). Returned: hz (the frequency the system would have without damping), hz_damped, zeta (the damping
    ratio), decay (1/s), r2 (the share of the signal the one mode explains), decrement {hz, zeta, swings, spread}.

    On a signal that is not one mode (two resonances, a spring that stiffens, noise) the fit still returns the
    strongest pair of roots, but it leaves a part unexplained and the decrement changes from swing to swing:
    `one_mode` is then False and `says` gives both numbers. A signal that creeps back without a swing has
    `oscillates` False and a zeta of 1 or more. expect: {"hz": (lo, hi), "zeta": (lo, hi)} sets `ok`.

    The fit is exact on what a program computes. It is not a tool for measured signals: with noise of 1 % of the
    first swing added, it read the damping ratio 7 to 10 % too high (0.0538 for 0.05) and called the signal
    "not one mode"."""
    x = np.asarray(x, np.float64).ravel()
    if start:
        x = x[int(round(start * rate)):]
    n, dt = len(x), 1.0 / rate
    res = dict(kind='ringdown', name=name or 'signal', title='Ring-down of %s' % (name or 'the signal'), samples=n, rate=float(rate),
               oscillates=False, one_mode=False, hz=None, zeta=None, expect=expect)
    if n < 16 or float(np.ptp(x)) == 0.0:
        res.update(ok=False, says='Nothing swings in this signal: it is %s.' % ('too short' if n < 16 else 'constant'))
        return _keep(res, keep)
    y = x - float(x[-max(1, n // 20):].mean())             # about the level it ends at
    spec = np.abs(np.fft.rfft(y * np.hanning(2 * n)[n:]))  # a window that falls from 1 to 0: a ring-down is loudest where it begins
    period = n / float(int(np.argmax(spec[1:])) + 1)       # samples of the strongest swing
    alive = int(np.where(np.abs(y) >= np.abs(y).max() / np.e)[0][-1]) + 1      # samples until it has fallen to 1/e for good
    # the step of the fit: an eighth of a swing, and no longer than a quarter of the time the signal lives (a heavily
    # damped swing, or a creep without one, is over before a step that long has passed twice)
    m = int(max(1, min(round(period / 8.0), round(alive / 4.0), (n - 4) // 3)))
    A = np.stack([x[m:n - m], x[:n - 2 * m], np.ones(n - 2 * m)], axis=1)
    a1, a2, _ = np.linalg.lstsq(A, x[2 * m:], rcond=None)[0]
    t = np.arange(n) * dt
    disc = a1 * a1 + 4 * a2
    if disc < 0:                                           # two roots r * exp(+-i * theta): a swing
        r = np.sqrt(-a2)
        sigma, wd = -np.log(r) / (m * dt), np.arccos(np.clip(a1 / (2 * r), -1, 1)) / (m * dt)
        wn = float(np.hypot(sigma, wd))
        e = np.exp(np.clip(-sigma * t, -700, 700))
        B = np.stack([e * np.cos(wd * t), e * np.sin(wd * t), np.ones(n)], axis=1)
        res.update(oscillates=True, hz=wn / (2 * np.pi), hz_damped=float(wd / (2 * np.pi)), zeta=float(sigma / wn), decay=float(sigma))
    else:
        z = np.array([(a1 + np.sqrt(disc)) / 2, (a1 - np.sqrt(disc)) / 2])
        if np.any(z <= 0):
            res.update(ok=False, says='No decaying swing was found in this signal (the fit has a root that is not a decay).')
            return _keep(res, keep)
        s1, s2 = -np.log(z) / (m * dt)
        B = np.stack([np.exp(np.clip(-s1 * t, -700, 700)), np.exp(np.clip(-s2 * t, -700, 700)), np.ones(n)], axis=1)
        if s1 > 0 and s2 > 0:
            wn = float(np.sqrt(s1 * s2))
            res.update(hz=wn / (2 * np.pi), hz_damped=0.0, zeta=float((s1 + s2) / (2 * wn)), decay=float(min(s1, s2)))
    coef = np.linalg.lstsq(B, x, rcond=None)[0]
    fit, rest = B @ coef, float(coef[2])
    ss = float(((x - rest) ** 2).sum())
    res['r2'] = float(1 - ((x - fit) ** 2).sum() / ss) if ss > 0 else 0.0
    res['rest'] = rest
    # the decrement: turning points that alternate, down to a fiftieth of the first
    turns = []
    for tt, v in _extremes(x - rest, dt):
        if turns and v * turns[-1][1] >= 0:
            continue
        if turns and abs(v) < 0.02 * abs(turns[0][1]):
            break
        turns.append((tt, v))
    dec = dict(swings=len(turns), hz=None, zeta=None, spread=None)
    if len(turns) >= 2:
        d = np.log(np.abs([v for _, v in turns[:-1]]) / np.abs([v for _, v in turns[1:]]))
        delta, half = float(np.median(d)), float(np.median(np.diff([tt for tt, _ in turns])))
        zl = delta / np.sqrt(np.pi ** 2 + delta ** 2)
        dec.update(zeta=float(zl), hz=float(0.5 / half / np.sqrt(max(1 - zl * zl, 1e-12))),
                   spread=float(np.std(d) / abs(np.mean(d))) if len(d) >= 3 and np.mean(d) != 0 else None)
    res['decrement'] = dec
    z = res['zeta']
    agree = dec['zeta'] is None or z is None or abs(dec['zeta'] - z) <= max(0.3 * abs(z), 0.01)
    res['one_mode'] = bool(res['oscillates'] and res['r2'] >= 0.98 and (dec['spread'] is None or dec['spread'] <= 0.25) and agree)
    if res['oscillates'] and res['one_mode']:
        res['says'] = ('One decaying oscillation: %s Hz, damping ratio %s by the fit (it explains %.1f %% of the signal); %s Hz and %s by the '
                       'decrement over %d swings.' % (num(res['hz']), num(z), 100 * res['r2'], num(dec['hz']), num(dec['zeta']), dec['swings']))
    elif res['oscillates']:
        res['says'] = ('Not one decaying oscillation: the strongest mode is %s Hz with damping ratio %s, but it leaves %.1f %% of the signal '
                       'unexplained, and the decrement gives %s Hz and %s%s. The numbers describe the strongest mode at best.'
                       % (num(res['hz']), num(z), 100 * (1 - res['r2']), num(dec['hz']), num(dec['zeta']),
                          '' if dec['spread'] is None else ', changing by %.0f %% from swing to swing' % (100 * dec['spread'])))
    elif z is not None:
        res['says'] = 'The signal returns to rest without a swing: damping ratio %s (1 or more is no oscillation), slowest decay %s per second.' % (num(z), num(res['decay']))
    else:
        res['says'] = 'The signal does not decay: it is not a ring-down.'
    res['ok'] = bool(res['one_mode'])
    if expect:
        res['ok'] = bool(res['oscillates'] and all(_within(res.get(k), expect[k]) for k in ('hz', 'zeta') if expect.get(k)))
        if res['ok'] and not res['one_mode']:              # met by numbers the sentence itself calls unreliable: for a reader, not a verdict
            res['ok'] = None
        res['says'] += ' Expected: %s.' % ', '.join('%s between %s and %s' % (k, num(expect[k][0]), num(expect[k][1])) for k in ('hz', 'zeta') if expect.get(k))
    if res['oscillates'] and sigma <= 0:
        res.update(ok=False, says='The oscillation does not decay (damping ratio %s).' % num(z))
    tx, ty = _thin(t, x)
    res['_plots'] = [('ringdown', 'plot', dict(series=[dict(x=tx, y=ty, name=res['name']), dict(x=tx, y=_thin(t, fit)[1], name='one mode')],
                                               title=res['title'], xlabel='seconds'))]
    return _keep(res, keep)


def spectrum(x, rate, seconds=None):
    """Welch's power spectrum with numpy alone: (frequencies in Hz, power per Hz). Windows of `seconds` (default an
    eighth of the signal, 256 samples at least) that overlap by half, each with its mean taken out and a Hann
    window over it. The density times the spacing of the frequencies, summed, is the variance of the signal."""
    x = np.asarray(x, np.float64).ravel()
    n = len(x)
    L = min(n, int(round(seconds * rate)) if seconds else max(256, n // 8))
    if L < 4:
        raise ValueError('a signal of %d samples has no spectrum' % n)
    w = np.hanning(L)
    acc, k = 0.0, 0
    for i in range(0, n - L + 1, max(1, L // 2)):
        s = x[i:i + L]
        acc, k = acc + np.abs(np.fft.rfft((s - s.mean()) * w)) ** 2, k + 1
    p = acc / (k * rate * (w ** 2).sum())
    p[1:(-1 if L % 2 == 0 else None)] *= 2                 # one side carries the power of both
    return np.fft.rfftfreq(L, 1.0 / rate), p


def bands(x, rate, edges):
    """How the variance of a signal is shared between frequency bands. edges: [(lo, hi), ...] in Hz. Returns
    [{"lo", "hi", "rms", "share"}, ...]: the root mean square of the part of the signal in the band, and its share
    of the whole variance."""
    x = np.asarray(x, np.float64).ravel()
    n = len(x)
    X = np.abs(np.fft.rfft(x - x.mean())) ** 2 / (n * n)
    X[1:(-1 if n % 2 == 0 else None)] *= 2
    f = np.fft.rfftfreq(n, 1.0 / rate)
    total = float(X.sum())
    out = []
    for lo, hi in edges:
        p = float(X[(f >= lo) & (f < hi)].sum())
        out.append(dict(lo=float(lo), hi=float(hi), rms=float(np.sqrt(p)), share=p / total if total > 0 else 0.0))
    return out


# ---------------------------------------------------------------- tests that drive the program
def _peaks(f, g, prominence=1.25):
    """The resonances in a gain curve: places higher than both neighbours and at least `prominence` times the
    higher of the two valleys beside them. Each is placed between the measured frequencies by a parabola."""
    out = []
    for i in range(1, len(g) - 1):
        if not (g[i] > g[i - 1] and g[i] >= g[i + 1]):
            continue
        left = right = g[i]
        for j in range(i - 1, -1, -1):
            if g[j] > g[i]:
                break
            left = min(left, g[j])
        for j in range(i + 1, len(g)):
            if g[j] > g[i]:
                break
            right = min(right, g[j])
        if g[i] < prominence * max(left, right):
            continue
        lf, lg = np.log(f[i - 1:i + 2]), np.log(np.maximum(g[i - 1:i + 2], 1e-300))
        c = np.polyfit(lf, lg, 2)
        top = -c[1] / (2 * c[0]) if c[0] < 0 else lf[1]
        top = min(max(top, lf[0]), lf[2])
        peak = dict(hz=float(np.exp(top)), gain=float(np.exp(np.polyval(c, top))))
        half, cross = peak['gain'] / np.sqrt(2), []
        for step in (-1, 1):                               # the width at 0.707 of the height gives the damping of a lone resonance
            j = i
            while 0 <= j + step < len(g) and g[j + step] >= half:
                j += step
            k = j + step
            if 0 <= k < len(g) and g[k] < half <= g[j]:
                u = (np.log(half) - np.log(g[k])) / (np.log(g[j]) - np.log(g[k]))
                cross.append(float(np.exp(np.log(f[k]) + u * (np.log(f[j]) - np.log(f[k])))))
        if len(cross) == 2:
            peak['zeta_by_width'] = abs(cross[1] - cross[0]) / (2 * peak['hz'])
        out.append(peak)
    return out


def sweep(program, f0, f1, input=None, output=None, amp=1.0, offset=0.0, n=24, refine=6, rate=None, cycles=10, settle=None, changes=None,
          name=None, expect=None, keep=True):
    """The gain of the channel `output` for the input `input`, against frequency: at each of n frequencies from f0
    to f1 Hz (evenly spaced in the logarithm, then `refine` more around each peak) the program runs with the
    input offset + amp * sin(2 pi f t); after `settle` seconds (default 3, or ten periods if that is longer; give
    five decay times of the least damped mode) a sine of that frequency is fitted to the output over `cycles`
    periods. Per frequency: gain (output amplitude / amp), phase in degrees, and `follows`, the share of the
    output's motion that is at the driven frequency (near 1 for a linear system; low when the output does
    something else than answer the input). `peaks`: the resonances, each with hz, gain and, where both flanks
    were measured, the damping ratio its width gives. expect: {"peaks": n} or {"hz": [(lo, hi), ...]} sets `ok`."""
    go = runner(program)
    rate = go.rate if rate is None else rate               # the program's own rate where none is named
    label = [str(output)]

    def one(f):
        hold = float(settle) if settle is not None else max(3.0, 10.0 / f)
        ncyc = max(int(cycles), int(np.ceil(f)))           # a second of measuring at least
        w = 2 * np.pi * f
        r = go(rate=rate, seconds=hold + ncyc / f, **dict(changes or {}, **{input: (lambda t, w=w: offset + amp * np.sin(w * t))}))
        label[0], y = _col(r, output)
        i0 = int(round(hold * rate))
        y = y[i0:i0 + int(round(ncyc / f * rate))]
        t = (i0 + np.arange(len(y))) / rate
        B = np.stack([np.sin(w * t), np.cos(w * t), np.ones(len(y))], axis=1)
        a, b, c = np.linalg.lstsq(B, y, rcond=None)[0]
        var = float(((y - y.mean()) ** 2).mean())
        left = float(((y - B @ np.array([a, b, c])) ** 2).mean())
        return dict(hz=float(f), gain=float(np.hypot(a, b) / amp), phase=float(np.degrees(np.arctan2(b, a))),
                    follows=float(max(0.0, 1 - left / var)) if var > 0 else 0.0)
    rows = [one(f) for f in np.geomspace(f0, f1, int(n))]
    for _ in range(1 if refine else 0):
        f, g = np.array([r['hz'] for r in rows]), np.array([r['gain'] for r in rows])
        more = []
        for p in _peaks(f, g):
            i = int(np.argmin(np.abs(f - p['hz'])))
            more += list(np.geomspace(f[max(i - 1, 0)], f[min(i + 1, len(f) - 1)], int(refine) + 2)[1:-1])
        rows = sorted(rows + [one(x) for x in more if np.min(np.abs(f - x)) > 1e-9 * x], key=lambda r: r['hz'])
    f, g = np.array([r['hz'] for r in rows]), np.array([r['gain'] for r in rows])
    peaks = _peaks(f, g)
    follows = float(np.median([r['follows'] for r in rows]))
    res = dict(kind='sweep', name=name or '%s to %s' % (input, label[0]), title='Sweep: %s driven, %s read' % (input, label[0]), input=input,
               output=label[0], amp=amp, rate=float(rate), rows=rows, peaks=peaks, follows=follows, expect=expect,
               table=dict(cols=[('hz', 'Hz'), ('gain', 'gain'), ('phase', 'phase, degrees'), ('follows', 'share at the driven frequency')], rows=rows))
    if follows < 0.5:
        res['says'] = ('%s does not answer %s: over the sweep a median of %.0f %% of its motion is at the driven frequency. What moves it is '
                       'something else than this input.' % (label[0], input, 100 * follows))
    else:
        res['says'] = '%s answers %s (a median of %.0f %% of its motion is at the driven frequency). ' % (label[0], input, 100 * follows) + (
            'Resonances: %s.' % '; '.join('%s Hz, gain %s%s' % (num(p['hz'], 3), num(p['gain'], 3), ', damping ratio about %s by its width'
                                                                % num(p['zeta_by_width'], 2) if p.get('zeta_by_width') else '') for p in peaks)
            if peaks else 'No resonance between %s and %s Hz: the gain has no peak.' % (num(f0), num(f1)))
    res['ok'] = bool(follows >= 0.5)
    if expect:
        if expect.get('peaks') is not None:
            res['ok'] = res['ok'] and len(peaks) == int(expect['peaks'])
        if expect.get('hz'):
            res['ok'] = res['ok'] and len(peaks) == len(expect['hz']) and all(_within(p['hz'], e) for p, e in zip(peaks, expect['hz']))
        res['says'] += ' Expected: %s.' % ', '.join((['%d peaks' % expect['peaks']] if expect.get('peaks') is not None else [])
                                                    + ['a peak between %s and %s Hz' % (num(a), num(b)) for a, b in expect.get('hz') or []])
    res['_plots'] = [('sweep', 'plot', dict(series=[dict(x=f, y=g, name='gain'), dict(x=f, y=g, dots=True)], title=res['title'], xlabel='Hz',
                                            ylabel='output / input', logx=True, logy=True, vlines=[(p['hz'], num(p['hz'], 3) + ' Hz') for p in peaks]))]
    return _keep(res, keep)


def step_response(program, input=None, output=None, step=1.0, at=1.0, base=0.0, seconds=None, rate=None, changes=None, name=None, keep=True):
    """What the channel `output` does when the input `input` jumps from base to base + step at the moment `at`. The
    program runs twice, with and without the jump, and the answer is the difference of the two runs, so that
    whatever else moves the output is left out. Returned: delay (seconds from the jump to the first difference;
    `before` is True when the output differs before the jump, which no cause explains), gain (the change that
    stays, per unit of step), rise (seconds from 10 to 90 % of it), overshoot (share), settle (seconds until it
    stays within 2 %), and where it swings the ring-down of the answer (`hz`, `zeta`)."""
    go = runner(program, seconds)
    rate = go.rate if rate is None else rate
    a = go(rate=rate, **dict(changes or {}, **{input: (lambda t: base)}))
    b = go(rate=rate, **dict(changes or {}, **{input: (lambda t: base + (step if t >= at - 1e-9 else 0.0))}))
    label, ya = _col(a, output)
    y = _col(b, output)[1] - ya
    t = np.arange(len(y)) / rate
    i0 = int(round(at * rate))
    scale = max(float(np.ptp(ya)), float(np.max(np.abs(y))), 1e-300)
    moved = np.where(np.abs(y) > 1e-9 * scale)[0]
    res = dict(kind='step', name=name or '%s to %s' % (input, label), title='Step: %s jumps by %s at %s s, %s read' % (input, num(step), num(at), label),
               input=input, output=label, step=step, at=at, rate=float(rate), before=bool(len(moved) and moved[0] / rate < at - 1e-9),
               delay=float(moved[0] / rate - at) if len(moved) else None)
    tail = y[i0:]
    if not len(moved) or len(tail) < 16:
        res.update(ok=False, says='%s does not answer a jump of %s: the two runs are the same.' % (label, input))
        return _keep(res, keep)
    final = float(tail[-max(1, len(tail) // 10):].mean())
    peak = float(tail[int(np.argmax(np.abs(tail)))])
    res.update(final=final, gain=final / step, peak=peak)
    if abs(final) > 1e-9 * scale:
        u = tail / final
        up = [np.where(u >= q)[0] for q in (0.1, 0.9)]
        res['rise'] = float((up[1][0] - up[0][0]) / rate) if len(up[0]) and len(up[1]) else None
        res['overshoot'] = float(max(0.0, u.max() - 1.0))
        out = np.where(np.abs(u - 1) > 0.02)[0]
        res['settle'] = float((out[-1] + 1) / rate) if len(out) else 0.0
    rd = ringdown(tail, rate, keep=False)
    if rd.get('oscillates') and rd.get('one_mode'):
        res.update(hz=rd['hz'], zeta=rd['zeta'])
    res['ok'] = not res['before']
    res['says'] = ('%s answers %.3g s after the jump%s: it changes by %s per unit of step%s%s.' % (
        label, res['delay'], ' (and differs before it, which the jump cannot explain)' if res['before'] else '', num(res['gain']),
        ', rises in %s s, overshoots by %.0f %% and stays within 2 %% after %s s' % (num(res.get('rise')), 100 * res.get('overshoot', 0), num(res.get('settle')))
        if res.get('rise') is not None else '', '; it swings at %s Hz with damping ratio %s' % (num(res['hz']), num(res['zeta'])) if res.get('hz') else ''))
    tx, ty = _thin(t, y)
    res['_plots'] = [('step', 'plot', dict(series=[dict(x=tx, y=ty, name=label)], title=res['title'], xlabel='seconds', vlines=[(at, 'jump')],
                                           hlines=[(final, 'stays')]))]
    return _keep(res, keep)


def _comparable(a, b):
    """Require like channels over the same interval, allowing rounding onto different step grids."""
    if not a or set(a) != set(b):
        raise ValueError('empty or different channel sets: %s and %s' % (sorted(a), sorted(b)))
    # One step of the coarser run may lie between the two ends: a program that records round(seconds * rate) + 1
    # rows, as kit/channels.py run does, ends a step of each rate after `seconds`.
    if (a.rate == b.rate and a.n != b.n) or abs(a.n / a.rate - b.n / b.rate) > 1.0 / min(a.rate, b.rate) + 1e-9:
        raise ValueError('the runs cover different lengths: %g s and %g s' % (a.n / a.rate, b.n / b.rate))
    for name in a:
        if a[name].shape[1:] != b[name].shape[1:]:
            raise ValueError('different components of %s' % name)
    for r in (a, b):
        n = r.n
        for name, v in r.items():
            if not v.size or v.ndim not in (1, 2) or len(v) != n or not np.isfinite(v).all():
                raise ValueError('invalid values or length for %s at %g steps per second' % (name, r.rate))


FAST_TOL = 0.05                                            # a difference between step rates that does not shrink may be this share of the channel's own fast part
AT_MOMENTS = 0.002                                         # ... or sit at single moments: fewer than one moment in 500 hold nine tenths of it


def _fast_part(y, rate):
    """What of a curve is faster than about a second: the curve less its mean over the second around each moment
    (the moments that have a whole second around them; a curve shorter than two seconds: less its mean)."""
    y = np.asarray(y, np.float64)
    w = int(round(rate)) | 1
    if len(y) < 2 * w:
        return y - y.mean() if len(y) else y
    c = np.concatenate([[0.0], np.cumsum(y)])
    return y[w // 2:len(y) - w // 2] - (c[w:] - c[:-w]) / w


def _moments(d):
    """The share of a curve's moments that hold nine tenths of its square sum: next to nothing for what happens at
    single moments (a switch that falls a step later), about 0.4 for a draw at every step."""
    e = np.sort(np.asarray(d, np.float64) ** 2)[::-1]
    tot = float(e.sum())
    if not len(e) or tot <= 0:
        return 0.0
    return float(int(np.searchsorted(np.cumsum(e), 0.9 * tot)) + 1) / len(e)


def converge(program, rates=None, seconds=None, rate=None, tol=0.02, stat_tol=0.1, changes=None, keep=True):
    """The same run at several step rates. Every curve of every rate is compared with the run at the finest rate, at
    its own moments: the largest and the root-mean-square difference in the channel's own unit, and the largest
    as a share of the channel's range. `rate` is the rate the scene works at (default: the middle one). Verdict
    per curve, for that rate:
      converges            the difference is within `tol` (2 %, root mean square) of its range of the finest run,
                           and its fast part (what is faster than about a second) either shrinks as the rate goes
                           up, as the error of an integration does (to a half or less from 240 to 480 against
                           960), or is under FAST_TOL (5 %) of the channel's
                           own fast part. Something drawn anew at every step and added to a channel does
                           neither, however large the channel's range is
      converging           outside the 2 % but within a quarter of the range, and the difference shrinks as the
                           rate goes up: the working rate is coarse for this channel (a report, not held against
                           the program: forces and accelerations of an honest program read so)
      differs at moments   nine tenths of the fast difference sit in fewer than one moment in 500 (AT_MOMENTS):
                           a switch or a contact that falls a step earlier or later reads so (a report)
      statistics only      the curves part (a system that amplifies small differences: contacts, tumbling), but
                           how much the channel moves agrees within `stat_tol` (10 %)
      depends on the step  none of these
      same at every rate   no difference at all: the step is not in it (an input, a constant)"""
    go = runner(program, seconds)
    if rates is None:                                 # half, once and twice the rate the scene works at (the program's own where none is named)
        rates = (0.5 * float(rate or go.rate), float(rate or go.rate), 2.0 * float(rate or go.rate))
    rs = sorted({float(r) for r in rates})
    if len(rs) < 2:
        raise ValueError('convergence needs two step rates at least')
    fine = rs[-1]
    work = float(rate) if rate else rs[:-1][len(rs[:-1]) // 2] if len(rs) > 2 else rs[0]
    if work not in rs[:-1]:
        raise ValueError('the working rate %g is not one of the rates below the finest' % work)
    coarse = [r for r in rs if r < work]
    # The error of an integration goes with the step: from the coarser rate to the working one its difference from the
    # finest run falls to `first` (a third for 240, 480, 960) or lower. Numbers drawn at every step leave it as it
    # is; drawn numbers that go through the dynamics leave about three quarters. Half as much again is the limit.
    lim = min(0.9, 1.5 * (1 / work - 1 / fine) / (1 / coarse[-1] - 1 / fine)) if coarse else None
    runs = {r: go(rate=r, **(changes or {})) for r in rs}
    for r in rs[:-1]:
        _comparable(runs[fine], runs[r])
    rows = []
    for label, f in _cols(runs[fine]):
        span, sd = float(np.ptp(f)), float(np.std(f))
        row = dict(channel=label, range=span, by_rate={})
        for r in rs[:-1]:
            c = _col(runs[r], label)[1]
            k = min(len(c), int((len(f) - 1) * r / fine) + 1)
            d = c[:k] - telemetry.sample(f, np.arange(k) * (fine / r))
            big = float(np.max(np.abs(d))) if k else 0.0
            rms = float(np.sqrt((d ** 2).mean())) if k else 0.0
            quick = _fast_part(d, r)
            row['by_rate']['%g' % r] = dict(max=big, rms=rms, rms_fast=float(np.sqrt((quick ** 2).mean())) if k else 0.0, moments=_moments(quick),
                                            rms_share=rms / span if span > 0 else (0.0 if rms == 0 else float('inf')),
                                            share=big / span if span > 0 else (0.0 if big == 0 else float('inf')),
                                            spread=abs(float(np.std(c[:k])) / sd - 1) if sd > 0 else 0.0)
        w = row['by_rate']['%g' % work]
        c = row['by_rate']['%g' % coarse[-1]] if coarse else None
        own = float(np.sqrt((_fast_part(f, fine) ** 2).mean())) if len(f) else 0.0       # the channel's own fast part
        small = w['rms_fast'] <= max(FAST_TOL * own, 1e-9 * max(span, float(np.max(np.abs(f))) if len(f) else 0.0, 1e-300))      # the second: roundoff
        fast_ok = small or bool(c and w['rms_fast'] <= lim * c['rms_fast'])        # an integration's error shrinks; a draw at every step does not
        row.update(max=w['max'], rms=w['rms'], rms_share=w['rms_share'], share=w['share'], fast=own, rms_fast=w['rms_fast'], moments=w['moments'],
                   verdict='same at every rate' if all(v['max'] == 0 for v in row['by_rate'].values()) else 'converges' if w['rms_share'] <= tol and fast_ok
                   else 'converging' if fast_ok and c and w['rms'] <= lim * c['rms'] and w['rms_share'] <= 0.25
                   else 'differs at moments' if w['moments'] <= AT_MOMENTS and w['rms_share'] <= 0.25
                   else 'statistics only' if w['spread'] <= stat_tol else 'depends on the step')
        for r in rs[:-1]:
            row['share_%g' % r] = row['by_rate']['%g' % r]['share']
        rows.append(row)
    good = [r for r in rows if r['verdict'] in ('converges', 'same at every rate')]
    still = [r for r in rows if r['verdict'] == 'converging']
    once = [r for r in rows if r['verdict'] == 'differs at moments']
    bad = [r for r in rows if r not in good and r not in still and r not in once]
    res = dict(kind='converge', name='step rate', title='Step rate: %s against %g steps a second' % (', '.join('%g' % r for r in rs[:-1]), fine),
               rates=rs, rate=work, fine=fine, tol=tol, shrink=lim, rows=rows, ok=False if bad else True if not still and not once else None,
               table=dict(cols=[('channel', 'channel'), ('range', 'range')] + [('share_%g' % r, 'largest difference at %g, share of range' % r) for r in rs[:-1]]
                          + [('max', 'largest at %g, in its unit' % work), ('rms', 'rms at %g' % work), ('rms_share', 'rms share of range'),
                              ('fast', 'the channel\'s fast part, rms'), ('rms_fast', 'fast part of the difference, rms'), ('verdict', 'verdict')], rows=rows))
    res['says'] = ('Run at %g steps a second, %d of %d curves are within %g %% (rms) of their range of the run at %g, with a fast part that shrinks '
                   'with the step or is small against the channel\'s own%s%s. %s' % (
        work, len(good), len(rows), 100 * tol, fine,
        '' if not still else '; %d more are still converging at this rate (the difference shrinks as the rate goes up; a report): %s' % (
            len(still), ', '.join('%s (%.1f %% rms)' % (r['channel'], 100 * r['rms_share']) for r in still[:6]) + (' ...' if len(still) > 6 else ''))
        + ('' if not once else '; %d differ at single moments only (a switch or a contact that falls a step earlier or later reads so; a report): %s' % (
            len(once), ', '.join(r['channel'] for r in once[:6]) + (' ...' if len(once) > 6 else ''))),
        '' if not bad else '; NOT: ' + ', '.join('%s (%s: %s rms, of it %s faster than a second where the channel\'s own fast part is %s)' % (
            r['channel'], r['verdict'], num(r['rms']), num(r['rms_fast']), num(r['fast'])) for r in bad[:8])
        + (' and %d more' % (len(bad) - 8) if len(bad) > 8 else ''), MEANING))
    top = sorted(rows, key=lambda r: -r['share'] if np.isfinite(r['share']) else -1e9)[:12]
    res['_plots'] = [('converge', 'bars', dict(labels=[r['channel'] for r in top], title='Largest difference from the run at %g steps a second' % fine,
                                               groups={'%g' % r: [min(x['share_%g' % r], 9.99) for x in top] for r in rs[:-1]},
                                               unit='share of the range', limit=(tol, 'tolerance')))]
    return _keep(res, keep)


def cause(program, change, expect=None, rate=None, seconds=None, base=None, tol=1e-9, rest_share=0.01, name=None, keep=True):
    """Run twice, the second time with one thing changed (`change`: {"bump": None}, {"mass": 2.0}, {"push": 0.0}),
    and say where and when the channels differ. `base`: changes both runs get.
    expect: {"at": the moment of the change in seconds (from when it can matter),
             "within": seconds after `at` by which a channel under `moves` must have answered (a system with a
                       known delay states it; without it any later answer counts, and its delay is in the table),
             "moves": channels that must differ from then on,
             "still": channels that must not differ at all,
             "rest":  channels that must stand still in the changed run (for a run with every input held)}
    Per channel: the first moment of difference, the largest difference and its share of the channel's range, and
    a verdict. A difference before `at` is an effect before its cause, whatever the channel. A channel under
    `moves` that does not differ is not moved by the thing; a channel under `rest` that still moves has no cause
    among the inputs. Channels the expectation does not name are listed without a verdict."""
    go = runner(program, seconds)
    rate = go.rate if rate is None else rate
    expect = dict(expect or {})
    a = go(rate=rate, **dict(base or {}))
    b = go(rate=rate, **dict(base or {}, **change))
    _comparable(a, b)
    at, within = expect.get('at'), expect.get('within')
    want = {}
    for key in ('moves', 'still', 'rest'):
        for ch in expect.get(key) or []:
            want[str(ch)] = key
    rows = []
    for spec in list(a) + [k for k in want if k not in a]:
        try:
            pa, pb = _cols(a, spec), _cols(b, spec)
        except KeyError:
            rows.append(dict(channel=spec, expected=want.get(spec, ''), verdict='no such channel', ok=False))
            continue
        first, big, share, when, still = None, 0.0, 0.0, None, True
        for (_, ya), (_, yb) in zip(pa, pb):
            k = min(len(ya), len(yb))
            d = np.abs(yb[:k] - ya[:k])
            span = float(np.ptp(ya))
            hit = np.where(d > tol * max(span, 1e-300))[0]
            if len(hit):
                first = hit[0] / rate if first is None else min(first, hit[0] / rate)
                if d.max() / max(span, 1e-300) >= share:
                    big, share, when = float(d.max()), float(d.max() / max(span, 1e-300)), float(np.argmax(d) / rate)
            if float(np.ptp(yb)) > rest_share * span:
                still = False
        exp = want.get(spec, '')
        early = first is not None and at is not None and first < at - 1e-9
        if early and exp != 'still':
            verdict, ok = 'differs before the change, at %s s' % num(first), False
        elif exp == 'moves' and first is not None and at is not None and within is not None and first > at + float(within) + 1e-9:
            verdict, ok = 'answers only at %s s, later than the %s s stated' % (num(first), num(within)), False
        elif exp == 'moves':
            verdict, ok = ('follows the change', True) if first is not None else ('does not answer the change', False)
        elif exp == 'still':
            verdict, ok = ('unchanged, as stated', True) if first is None else ('differs, though it should not care', False)
        elif exp == 'rest':
            verdict, ok = ('at rest', True) if still else ('moves although the stated cause is gone', False)     # something else moves it: a controller in the loop counts
        else:
            verdict, ok = ('differs' if first is not None else 'unchanged'), None
        rows.append(dict(channel=spec, first=first, delay=None if first is None or at is None else first - at, max=big, share=share, at_max=when,
                         expected=exp, verdict=verdict, ok=ok))
    what = name or ', '.join('%s %s' % (k, 'taken away' if v is None else 'a function of time' if callable(v) else 'set to %s' % (v,)) for k, v in change.items())
    named = [r for r in rows if r['ok'] is not None]
    bad = [r for r in rows if r['ok'] is False]
    res = dict(kind='cause', name=what, title='Cause and effect: %s' % what, change={k: (None if v is None else 'function' if callable(v) else v)
                                                                                 for k, v in change.items()},
               at=at, rate=float(rate), rows=rows, ok=not bad,
               table=dict(cols=[('channel', 'channel'), ('first', 'first difference, s'), ('delay', 'after the change, s'), ('max', 'largest difference'), ('share', 'share of its range'),
                                ('at_max', 'at, s'), ('expected', 'expected'), ('verdict', 'verdict')], rows=rows))
    res['says'] = ('With %s%s: %d of %d channels differ%s. %s' % (
        what, '' if at is None else ' (from %s s on)' % num(at), sum(1 for r in rows if r.get('first') is not None), len(rows),
        '' if not named else '; of the %d the expectation names, %d are as expected' % (len(named), len(named) - len(bad)),
        'Against the expectation: ' + '; '.join('%s %s' % (r['channel'], r['verdict']) for r in bad[:8]) + '.' if bad else
        'A difference should begin at the change and not before it, in the channels the thing can reach and in no other.'))
    pick = [r for r in rows if r.get('first') is not None and r['expected'] != 'still'] or [r for r in rows if r.get('first') is not None]
    if pick:
        best = max(pick, key=lambda r: r['share'])
        ya, yb = max(zip(_cols(a, best['channel']), _cols(b, best['channel'])), key=lambda p: float(np.max(np.abs(p[1][1][:len(p[0][1])] - p[0][1][:len(p[1][1])]))))
        res['_plots'] = [('cause', 'plot', dict(series=[dict(x=_thin(a.t, ya[1])[0], y=_thin(a.t, ya[1])[1], name=ya[0] + ', as it is'),
                                                        dict(x=_thin(b.t, yb[1])[0], y=_thin(b.t, yb[1])[1], name='with the change')],
                                                title=res['title'][:70], xlabel='seconds', vlines=[(at, 'change')] if at is not None else []))]
    return _keep(res, keep)


def repeat(program, rate=None, seconds=None, changes=None, keep=True):
    """Run the program twice with nothing changed. The two runs of a deterministic program are the same numbers; a
    difference is motion without a cause, and it means that something in the program is drawn anew at every run."""
    go = runner(program, seconds)
    rate = go.rate if rate is None else rate
    a, b = go(rate=rate, **(changes or {})), go(rate=rate, **(changes or {}))
    try:
        _comparable(a, b)
    except ValueError as exc:
        return _keep(dict(kind='repeat', name='two runs', title='The same run twice', rate=float(rate),
                          rows=[], ok=False, says=str(exc)), keep)
    rows = []
    for label, ya in _cols(a):
        yb = _col(b, label)[1]
        k = min(len(ya), len(yb))
        d = float(np.max(np.abs(ya[:k] - yb[:k]))) if k else 0.0
        rows.append(dict(channel=label, max=d, share=d / max(float(np.ptp(ya)), 1e-300), same=bool(d == 0 and len(ya) == len(yb))))
    bad = [r for r in rows if not r['same']]
    res = dict(kind='repeat', name='two runs', title='The same run twice', rate=float(rate), rows=rows, ok=not bad and bool(rows),
               table=dict(cols=[('channel', 'channel'), ('max', 'largest difference'), ('share', 'share of its range'), ('same', 'the same')], rows=rows))
    res['says'] = ('Two runs give the same numbers in all %d curves.' % len(rows) if not bad else
                   'Two runs with nothing changed differ in %d of %d curves (%s): motion without a cause. Something in the program is drawn anew at '
                   'every run (see the list of random sources).' % (len(bad), len(rows), ', '.join('%s by %.1f %% of its range' % (r['channel'], 100 * r['share'])
                                                                                                 for r in bad[:6])))
    return _keep(res, keep)


# ---------------------------------------------------------------- reading the program
_GENERATORS = ('default_rng', 'RandomState', 'Random', 'SystemRandom', 'Generator', 'seed', 'PCG64', 'MT19937', 'SeedSequence', 'Philox', 'SFC64')
_NOISY = re.compile(r'(noise|perlin|simplex|fbm|turbul|jitter|tremble|wobble|shake)', re.I)
_CLOCKS = ('time.time', 'time.time_ns', 'time.perf_counter', 'time.monotonic', 'datetime.now', 'datetime.datetime.now', 'datetime.utcnow',
           'datetime.datetime.utcnow', 'os.getpid', 'os.urandom', 'os.getrandom')
_MUTATORS = ('append', 'extend', 'insert', 'update', 'add', 'setdefault', 'put', 'fill')


def no_hidden_noise(program_text, channels=None, name=None, keep=True):
    """Where a program draws random numbers or calls a noise function, each with its line: calls of `random` and
    `numpy.random` (and of generators made from them, with the seed each was given), functions whose name says
    noise, readings of the clock or of the process number (a seed that changes), the salted `hash`. Then, by
    following plain assignments in the file, which names the drawn numbers reach (`feeds`) and which named
    entries of dictionaries (`entries`: where a program builds its channels, the channel names are among them);
    channels: names to look for among those (`reaches`).

    A report, not a verdict. Noise that shapes an input of the dynamics (a rough ground, gusts) is honest when
    the outputs follow from it through the steps: cause() and sweep() show that. Noise added to a channel after
    the dynamics is not a simulation. The following of names is coarse (by name, the whole file, no order): it
    lists too much rather than too little, and it does not see through a call into another file."""
    res = dict(kind='noise', name=name or 'program', title='Random sources in the program', sources=[], feeds=[], entries=[], reaches=[], ok=None)
    try:
        tree = ast.parse(program_text)
    except SyntaxError as e:
        res.update(error='the program does not parse: %s' % e, says='The program could not be read: %s.' % e)
        return _keep(res, keep)
    lines = program_text.split('\n')
    alias = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for n in node.names:
                alias[n.asname or n.name.split('.')[0]] = n.name if n.asname else n.name.split('.')[0]
        elif isinstance(node, ast.ImportFrom) and node.module:
            for n in node.names:
                alias[n.asname or n.name] = node.module + '.' + n.name

    def dotted(node):
        if isinstance(node, ast.Name):
            return alias.get(node.id, node.id)
        if isinstance(node, ast.Call):
            # np.random.default_rng(seed).normal(...)
            d = dotted(node.func)
            if d and d.startswith(('numpy.random.', 'random.')) and d.split('.')[-1] in _GENERATORS:
                return d + '()'
        if isinstance(node, ast.Attribute):
            base = dotted(node.value)
            return base + '.' + node.attr if base else None
        return None

    def target_names(node):
        if isinstance(node, ast.Name):
            return [node.id]
        if isinstance(node, (ast.Tuple, ast.List)):
            return [x for e in node.elts for x in target_names(e)]
        if isinstance(node, ast.Starred):
            return target_names(node.value)
        if isinstance(node, ast.Attribute):
            return [d for d in (dotted(node),) if d] + target_names(node.value)
        if isinstance(node, ast.Subscript):
            return target_names(node.value)
        return []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(node.value, (ast.Name, ast.Attribute)):
            d = dotted(node.value)
            if d and d.startswith(('numpy.random.', 'random.', 'secrets.', 'uuid.')):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        alias[target.id] = d
    gens = set()
    for node in ast.walk(tree):                            # generators kept under a name: rng = np.random.default_rng(7)
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
            d = dotted(node.value.func) or ''
            if d.split('.')[-1] in _GENERATORS and ('random' in d.split('.')[:-1] or d.startswith('random.')) and d.split('.')[-1] != 'seed':
                gens.update(x for t in node.targets for x in target_names(t))
    source_calls = {}

    def classify(call):
        d = dotted(call.func)
        if not d:
            return None
        parts = d.split('.')
        if d.startswith(('numpy.random.', 'random.', 'secrets.', 'uuid.')) or '.random.' in d:
            if parts[-1] in _GENERATORS:
                arg = call.args[0] if call.args else next((k.value for k in call.keywords if k.arg in ('seed', 'x', 'a')), None)
                seed = ('no seed: another sequence at every run' if arg is None else 'the fixed seed %r' % (arg.value,)
                        if isinstance(arg, ast.Constant) and arg.value is not None else 'no seed: another sequence at every run'
                        if isinstance(arg, ast.Constant) else 'a seed computed from `%s`' % ast.unparse(arg))
                return 'generator', seed
            return 'draw', None
        if any(d.startswith(g + '.') for g in gens):
            return 'draw', None
        if d in _CLOCKS:
            return 'clock', None
        if d == 'hash':
            return 'salted hash', None
        if _NOISY.search(parts[-1]):
            return 'noise function', None
        return None
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            got = classify(node)
            if got:
                source_calls[id(node)] = got
                res['sources'].append(dict(line=node.lineno, kind=got[0], call=dotted(node.func), seed=got[1],
                                           text=lines[node.lineno - 1].strip()[:160] if 0 < node.lineno <= len(lines) else ''))
    res['sources'].sort(key=lambda s: s['line'])

    def uses(node):
        """(names an expression reads, whether it holds a draw itself)."""
        names, drawn = set(), False
        for n in ast.walk(node):
            if isinstance(n, ast.Name):
                names.add(n.id)
            elif isinstance(n, ast.Attribute):
                d = dotted(n)
                if d:
                    names.add(d)
            if isinstance(n, ast.Call) and source_calls.get(id(n), ('',))[0] in ('draw', 'noise function', 'clock', 'salted hash'):
                drawn = True
        return names, drawn
    flows = []                                             # (names written, names read, a draw inside)
    funcs = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            flows.append(([x for t in node.targets for x in target_names(t)],) + uses(node.value))
        elif isinstance(node, (ast.AugAssign, ast.AnnAssign)) and node.value is not None:
            flows.append((target_names(node.target),) + uses(node.value))
        elif isinstance(node, (ast.For, ast.comprehension)):
            flows.append((target_names(node.target),) + uses(node.iter))
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in _MUTATORS:
            got = [uses(a) for a in list(node.args) + [k.value for k in node.keywords]]
            flows.append((target_names(node.func.value), set().union(*[g[0] for g in got]) if got else set(), any(g[1] for g in got)))
        elif isinstance(node, (ast.FunctionDef, ast.Lambda)):
            rets = [n.value for n in ast.walk(node) if isinstance(n, ast.Return) and n.value is not None] if isinstance(node, ast.FunctionDef) else [node.body]
            got = [uses(r) for r in rets]
            if isinstance(node, ast.FunctionDef):
                funcs[node.name] = (set().union(*[g[0] for g in got]) if got else set(), any(g[1] for g in got))
    for fname, (names, drawn) in funcs.items():
        flows.append(([fname], names, drawn))
    fed = set()
    for _ in range(60):
        size = len(fed)
        for written, read, drawn in flows:
            if drawn or read & fed:
                fed.update(written)
        if len(fed) == size:
            break
    res['feeds'] = sorted(fed - gens)
    entries = {}
    for node in ast.walk(tree):
        pairs = []
        if isinstance(node, ast.Dict):
            pairs = [(k.value, v) for k, v in zip(node.keys, node.values) if isinstance(k, ast.Constant) and isinstance(k.value, str)]
        elif isinstance(node, ast.Call) and dotted(node.func) == 'dict':
            pairs = [(k.arg, k.value) for k in node.keywords if k.arg]
        elif isinstance(node, ast.Assign) and any(isinstance(t, ast.Subscript) and isinstance(t.slice, ast.Constant) and isinstance(t.slice.value, str)
                                                  for t in node.targets):
            pairs = [(t.slice.value, node.value) for t in node.targets if isinstance(t, ast.Subscript) and isinstance(t.slice, ast.Constant)
                     and isinstance(t.slice.value, str)]
        for key, value in pairs:
            names, drawn = uses(value)
            if drawn or names & fed:
                entries.setdefault(key, getattr(value, 'lineno', node.lineno))
    res['entries'] = [dict(name=k, line=v) for k, v in sorted(entries.items(), key=lambda kv: kv[1])]
    res['reaches'] = sorted(c for c in (channels or []) if c in entries or re.sub(r'^c_', '', c) in entries or 'c_' + c in entries)
    res['table'] = dict(cols=[('line', 'line'), ('kind', 'kind'), ('call', 'call'), ('seed', 'seed'), ('text', 'the line')], rows=res['sources'])
    mods = sorted({a.name.split('.')[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} |
                  {n.module.split('.')[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module})
    res['imports'] = mods
    limit = ('This is a reading of the text of one file (%d lines)%s: it knows a source by the name it is called by. A generator reached '
             'another way, a hash of the step number or a table of drawn numbers does not show here; whether a channel carries something '
             'that is not the dynamics is for the tests of cause and effect (the same run with one cause taken away changes nothing before '
             'it, and what follows it dies away) and of the step rates.' % (
                 len(lines), '; it imports %s, which were not read' % ', '.join(mods) if mods else ''))
    if not res['sources']:
        res['says'] = 'In the text of this file no call was found that is named like a random draw, a noise function or a clock. ' + limit
    else:
        kinds = {}
        for s in res['sources']:
            kinds[s['kind']] = kinds.get(s['kind'], 0) + 1
        unseeded = [s for s in res['sources'] if s['seed'] and s['seed'].startswith('no seed')]
        res['says'] = ('%d places in the text of the program are named like a source of chance (%s; lines %s)%s. Every name downstream of them by '
                       'the assignments of the file (more than what they shape) includes these named entries: %s%s. Noise that shapes an input of '
                       'the dynamics is honest when the outputs follow from it through the steps (the cause test and the sweep show that); noise '
                       'added to a channel after the dynamics is not a simulation. Read the lines. ' % (
                           len(res['sources']), ', '.join('%d %s' % (v, k) for k, v in sorted(kinds.items())),
                           ', '.join(str(s['line']) for s in res['sources'][:12]) + (' ...' if len(res['sources']) > 12 else ''),
                           '; %d generator(s) without a fixed seed' % len(unseeded) if unseeded else '',
                           ', '.join('%s (line %d)' % (e['name'], e['line']) for e in res['entries'][:16]) or 'none that this reading can follow',
                           '' if not channels else '; of the channels of the data: %s' % (', '.join(res['reaches']) or 'none by name')))
        res['says'] += limit
    return _keep(res, keep)


# ---------------------------------------------------------------- the data against stated ranges
_MEASURES = {'rms': lambda v: float(np.sqrt((v ** 2).mean())), 'spread': lambda v: float(np.std(v)), 'absmax': lambda v: float(np.max(np.abs(v))),
             'max': lambda v: float(np.max(v)), 'min': lambda v: float(np.min(v)), 'mean': lambda v: float(np.mean(v)),
             'range': lambda v: float(np.ptp(v)), 'p95': lambda v: float(np.percentile(np.abs(v), 95)), 'p99': lambda v: float(np.percentile(np.abs(v), 99))}
_ORDER = {'value': 0, 'speed': 1, 'rate': 1, 'd1': 1, 'acceleration': 2, 'd2': 2}


def ranges(D, table, name=None, keep=True):
    """Channels against the sanity ranges a scene states, with the measured value beside each. D: the data (a
    folder, or anything with .rate and D[name]: a Run, the object channels.load gives). table: rows like
      {"channel": "body", "index": 2, "of": "acceleration", "measure": "rms", "between": [1, 6], "unit": "m/s2",
       "what": "vertical acceleration of the body"}
    index: a column of a channel of several, or a list of columns whose length is taken (a speed from three
    components). of: `value` (default), `speed` (the first rate of change per second) or `acceleration` (the
    second). measure: rms (default), spread (about the mean), absmax, max, min, mean, range, p95, p99. band:
    [lo, hi] in Hz measures the rms of that part only. between: [lowest, highest], either may be null."""
    D = load(D) if isinstance(D, (str, Path)) else D
    rate = float(D.rate)
    rows = []
    for spec in table or []:
        row = dict(channel=str(spec.get('channel')), index=spec.get('index'), of=spec.get('of') or 'value', measure=spec.get('measure') or 'rms',
                   band=spec.get('band'), unit=spec.get('unit') or '', what=spec.get('what') or '', value=None, ok=False)
        lo, hi = (list(spec.get('between') or [spec.get('min'), spec.get('max')]) + [None, None])[:2]
        row.update(lowest=lo, highest=hi)
        try:
            a = np.asarray(D[row['channel']], np.float64)
            idx = row['index']
            if a.ndim > 1:
                a = a[:, list(idx)] if isinstance(idx, (list, tuple)) else a[:, int(idx or 0)]
            for _ in range(_ORDER[row['of']]):
                a = np.gradient(a, axis=0) * rate
            if a.ndim > 1:
                a = np.linalg.norm(a, axis=1)
            if row['band']:
                v = bands(a, rate, [tuple(row['band'])])[0]['rms']
            else:
                v = _MEASURES[row['measure']](a)
            row.update(value=v, ok=bool((lo is None or v >= lo) and (hi is None or v <= hi)))
            row['verdict'] = 'inside' if row['ok'] else 'below' if lo is not None and v < lo else 'above'
        except (KeyError, IndexError, TypeError, ValueError) as e:
            row['verdict'] = 'not measured: %s' % repr(e)[:120]
        row['stated'] = '%s to %s' % ('-' if lo is None else num(lo), '-' if hi is None else num(hi))
        row['measured'] = '%s%s of the %s' % (row['measure'] if not row['band'] else 'rms from %s to %s Hz' % tuple(num(x) for x in row['band']),
                                             '', row['of'])
        rows.append(row)
    bad = [r for r in rows if not r['ok']]
    res = dict(kind='ranges', name=name or 'stated ranges', title='The data against the %s' % (name or 'ranges the scene states'), rows=rows, ok=not bad,
               table=dict(cols=[('channel', 'channel'), ('index', 'column'), ('measured', 'what is measured'), ('value', 'value'), ('unit', 'unit'),
                                ('stated', 'stated'), ('verdict', 'verdict'), ('what', 'what it is')], rows=rows))
    res['says'] = ('%d of %d stated ranges hold.' % (len(rows) - len(bad), len(rows)) if rows else 'The scene states no range.') + (
        ' Outside: ' + '; '.join('%s %s is %s %s (stated %s)' % (r['channel'], r['measured'], num(r['value']), r['unit'], r['stated']) for r in bad[:8]) + '.'
        if bad else '')
    return _keep(res, keep)


# ---------------------------------------------------------------- the picture against the data
def shift(a, b, refine=2):
    """How far the content of a picture moved from a to b, by phase correlation: (dx, dy, peak) in pixels, x to the
    right and y down, and how alike the two are once the move is taken out (their correlation, pixel by pixel:
    near 1: the same picture moved; near 0: they are not). a, b: grey pictures of one size. The place between
    pixels comes from a parabola through the peak of the phase correlation; then b is moved back by what was
    found and what is left is measured again, `refine` times, which removes the error of the parabola. Moves up
    to half the picture are found."""
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    h, w = a.shape
    win = np.outer(np.hanning(h), np.hanning(w))
    aw = (a - a.mean()) * win
    A = np.fft.rfft2(aw)
    b = b - b.mean()

    def est(bb):
        x = np.fft.rfft2(bb * win) * np.conj(A)
        c = np.fft.irfft2(x / np.maximum(np.abs(x), 1e-12), s=(h, w))
        iy, ix = np.unravel_index(int(np.argmax(c)), c.shape)

        def sub(v, i, n):
            p, q, s = v[(i - 1) % n], v[i], v[(i + 1) % n]
            d = p - 2 * q + s
            return 0.0 if abs(d) < 1e-12 else 0.5 * (p - s) / d
        dy, dx = iy + sub(c[:, ix], iy, h), ix + sub(c[iy, :], ix, w)
        return (dx - w if dx > w / 2 else dx), (dy - h if dy > h / 2 else dy), float(c[iy, ix])
    F = np.fft.rfft2(b)
    ky, kx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None, :]
    back = lambda: np.fft.irfft2(F * np.exp(2j * np.pi * (kx * dx + ky * dy)), s=(h, w))      # b moved back (what leaves at one edge comes in at the other, where the window is dark)
    dx, dy, _ = est(b)
    for _ in range(int(refine or 0)):
        ex, ey, _ = est(back())
        dx, dy = dx + ex, dy + ey
    bw = back() * win
    den = float(np.sqrt((aw * aw).sum() * (bw * bw).sum()))
    return float(dx), float(dy), (float((aw * bw).sum() / den) if den > 0 else 0.0)


def read_gray(path, width=960, ffmpeg=None):
    """A picture file as grey floats 0..1, reduced to `width` across when it is wider. With ffmpeg: anything it
    reads. Without: the PNG files telemetry.read_png() reads, at their own size."""
    ff = telemetry.find_ffmpeg(ffmpeg)
    if ff:
        p = subprocess.run([ff, '-nostdin', '-v', 'error', '-threads', '1', '-i', str(path), '-vf', "scale='min(%d,iw)':-2:flags=area" % int(width),
                            '-frames:v', '1', '-pix_fmt', 'gray', '-f', 'image2pipe', '-c:v', 'pgm', '-'], capture_output=True, timeout=180)
        m = re.match(rb'P5\s+(\d+)\s+(\d+)\s+(\d+)\s', p.stdout)
        if p.returncode or not m:
            raise ValueError('cannot read %s: %s' % (os.path.basename(str(path)), p.stderr.decode('utf-8', 'replace')[-160:]))
        w, h = int(m[1]), int(m[2])
        return np.frombuffer(p.stdout, np.uint8, w * h, m.end()).reshape(h, w).astype(np.float32) / 255.0
    a = telemetry.read_png(path).astype(np.float32) / 255.0
    return a[:, :, 0] if a.shape[2] < 3 else a[:, :, :3] @ np.array([.2126, .7152, .0722], np.float32)


def _box_px(box, w, h):
    x0, y0, x1, y1 = [float(v) for v in box]
    x0, x1 = sorted((int(round(x0 * w)), int(round(x1 * w))))
    y0, y1 = sorted((int(round(y0 * h)), int(round(y1 * h))))
    x0, y0 = max(0, min(x0, w - 16)), max(0, min(y0, h - 16))
    return x0, y0, max(x0 + 16, min(x1, w)), max(y0 + 16, min(y1, h))


_MEASURE = {}


def _measure_part(part):
    files, boxes, width, ff = _MEASURE['files'], _MEASURE['boxes'], _MEASURE['width'], _MEASURE['ff']
    lo, hi = part
    out, prev = [], None
    for i in range(lo, hi + 1):
        cur = read_gray(files[i], width, ff)
        if prev is not None:
            row = []
            for box in boxes:
                x0, y0, x1, y1 = _box_px(box, cur.shape[1], cur.shape[0])
                row.append(shift(prev[y0:y1, x0:x1], cur[y0:y1, x0:x1]) if prev.shape == cur.shape else (np.nan, np.nan, 0.0))
            out.append(row)
        prev = cur
    return lo, out, (prev.shape[1], prev.shape[0])


def measure(files, boxes, width=960, jobs=None, ffmpeg=None):
    """How each region moves from each picture to the next. files: the pictures in order; boxes: [x0, y0, x1, y1]
    in shares of the frame from the top left. Returns (moves (pictures - 1, regions, 3): dx, dy, peak in pixels of
    the pictures as read; their size)."""
    n = len(files)
    _MEASURE.update(files=list(files), boxes=list(boxes), width=width, ff=telemetry.find_ffmpeg(ffmpeg))
    jobs = max(1, min(int(jobs or len(os.sched_getaffinity(0)) or 1), max(1, (n - 1) // 4)))
    cuts = np.linspace(0, n - 1, jobs + 1).astype(int)
    parts = [(int(a), int(b)) for a, b in zip(cuts[:-1], cuts[1:]) if b > a]
    if len(parts) > 1:
        import multiprocessing
        with multiprocessing.get_context('fork').Pool(len(parts)) as pool:
            got = pool.map(_measure_part, parts)
    else:
        got = [_measure_part(p) for p in parts]
    out = np.full((max(n - 1, 0), len(boxes), 3), np.nan)
    size = None
    for lo, rows, size in got:
        if rows:
            out[lo:lo + len(rows)] = np.array(rows, np.float64).reshape(len(rows), len(boxes), 3)
    return out, size


def _corr(a, b):
    a, b = a - a.mean(), b - b.mean()
    den = float(np.sqrt((a * a).sum() * (b * b).sum()))
    return float((a * b).sum() / den) if den > 0 else 0.0


def compare(measured, predicted, max_lag=3, floor=0.02):
    """Two series of moves, (n, 2) each: dx, dy from one picture to the next, as measured in the picture and as
    predicted. A row with a missing number is left out. Returns:
      corr      the correlation at lag 0 over both axes (the mean taken out of each), when either predicted axis
                moves above `floor` px: a motion across the predicted one counts against it
      agreement the same without leave for another size, 2 a.b / (a.a + b.b): 1 only for the same motion, of the
                same size, at the same time
      gain      measured / predicted by least squares at lag 0 (1: the same size of motion)
      left      rms of measured - predicted at lag 0, px a step (both axes together, nothing scaled)
      lag       the lag, in steps, at which the correlation is highest (positive: the picture comes later), with
                `lag_fine` between steps and `corr_at_lag`
      scale     measured / predicted by least squares at that lag (1: the same size of motion)
      rms_measured, rms_predicted, rms_left (what of the measured motion the scaled prediction does not explain)
    A prediction that does not move gives corr None: there is nothing to compare."""
    m, p = np.asarray(measured, np.float64).reshape(-1, 2), np.asarray(predicted, np.float64).reshape(-1, 2)
    n = min(len(m), len(p))
    m, p = m[:n], p[:n]

    def at(lag):
        a, b = (m[lag:], p[:n - lag]) if lag >= 0 else (m[:n + lag], p[-lag:])
        ok = np.isfinite(a).all(axis=1) & np.isfinite(b).all(axis=1)
        return a[ok], b[ok]
    a, b = at(0)
    res = dict(n=int(len(a)), corr=None, agreement=None, gain=None, left=None, lag=0, lag_fine=0.0, corr_at_lag=None, scale=None,
               rms_measured=float(np.sqrt((a ** 2).mean())) if len(a) else None, rms_predicted=float(np.sqrt((b ** 2).mean())) if len(b) else None,
               rms_left=None, axes={})
    if len(a) < 6:
        return res
    use = [k for k in (0, 1) if np.std(b[:, k]) >= floor]
    for k, ax in enumerate('xy'):
        res['axes'][ax] = dict(corr=_corr(a[:, k], b[:, k]) if k in use else None, rms_measured=float(np.std(a[:, k])), rms_predicted=float(np.std(b[:, k])))
    if not use:
        return res

    def joined(lag):
        a, b = at(lag)
        if len(a) < 6:
            return None, None
        # Motion on a predicted still axis is evidence too.
        return (a - a.mean(axis=0)).ravel(), (b - b.mean(axis=0)).ravel()
    ma, pb = joined(0)
    res['agreement'] = float(2 * (ma * pb).sum() / ((ma * ma).sum() + (pb * pb).sum()))
    res['gain'] = float((ma * pb).sum() / (pb * pb).sum()) if (pb * pb).sum() > 0 else None
    res['left'] = float(np.sqrt(((ma - pb) ** 2).reshape(-1, 2).sum(axis=1).mean()))
    cs = {}
    for lag in range(-int(max_lag), int(max_lag) + 1):
        ja, jb = joined(lag)
        if ja is not None:
            cs[lag] = _corr(ja, jb)
    best = max(cs, key=lambda k: (cs[k], -abs(k)))
    fine = float(best)
    if best - 1 in cs and best + 1 in cs:
        den = cs[best - 1] - 2 * cs[best] + cs[best + 1]
        fine = best + (0.5 * (cs[best - 1] - cs[best + 1]) / den if den < 0 else 0.0)
    ja, jb = joined(best)
    scale = float((ja * jb).sum() / (jb * jb).sum()) if (jb * jb).sum() > 0 else None
    res.update(corr=cs.get(0), lag=int(best), lag_fine=float(fine), corr_at_lag=cs[best], scale=scale,
               rms_left=float(np.sqrt(((ja - (scale or 0.0) * jb) ** 2).mean())))
    return res


def size_band(measured, predicted):
    """The standard error of compare()'s `gain`: the least squares of the measured moves on the predicted ones at lag
    0 (both axes together, the mean taken out of each), from what the fit leaves. None where compare() has no gain."""
    m, p = np.asarray(measured, np.float64).reshape(-1, 2), np.asarray(predicted, np.float64).reshape(-1, 2)
    n = min(len(m), len(p))
    ok = np.isfinite(m[:n]).all(axis=1) & np.isfinite(p[:n]).all(axis=1)
    if ok.sum() < 6:
        return None
    a, b = m[:n][ok], p[:n][ok]
    ma, pb = (a - a.mean(axis=0)).ravel(), (b - b.mean(axis=0)).ravel()
    den = float((pb * pb).sum())
    if den <= 0:
        return None
    left = ma - (ma * pb).sum() / den * pb
    return float(np.sqrt((left * left).sum() / max(1, len(ma) - 3) / den))


def added(measured, data, file, floor=0.02):
    """What the file's path adds to the data's from frame to frame, and how much of that the picture shows. All three
    are series of moves, (n, 2). None where the two paths are one (they differ by less than `floor` px rms) or too
    little is known. Else rms (of file - data, px a step, both axes together, the mean taken out), data (the same
    of the data's own moves), shown (the share of the addition that is in the picture: least squares of picture -
    data on file - data; 1 = all of it) and corr (of those two)."""
    m, d, f = (np.asarray(x, np.float64).reshape(-1, 2) for x in (measured, data, file))
    n = min(len(m), len(d), len(f))
    ok = np.isfinite(m[:n]).all(axis=1) & np.isfinite(d[:n]).all(axis=1) & np.isfinite(f[:n]).all(axis=1)
    if ok.sum() < 6:
        return None
    m, d, f = m[:n][ok], d[:n][ok], f[:n][ok]
    e, r, d = f - d, m - d, d - d.mean(axis=0)
    e, r = e - e.mean(axis=0), r - r.mean(axis=0)
    rms = float(np.sqrt((e ** 2).sum(axis=1).mean()))
    if rms < floor:
        return None
    return dict(rms=rms, data=float(np.sqrt((d ** 2).sum(axis=1).mean())), shown=float((r * e).sum() / (e * e).sum()), corr=_corr(r.ravel(), e.ravel()))


def spans(frames):
    """Frame numbers as the stretches they form: [[first, last], ...]."""
    out = []
    for f in sorted(int(x) for x in frames):
        if out and f == out[-1][1] + 1:
            out[-1][1] = f
        else:
            out.append([f, f])
    return out


def _fast(steps, window=25):
    """What of a series of steps is faster than a move: each step less what the `window` steps around it give for
    it, by their median (a move that starts or stops at once leaves nothing) or by a parabola through them (a move
    that speeds up or slows down leaves nothing), whichever comes nearer. A tremble stays nearly whole; with a
    window of one second, what is slower than about half a hertz counts as a move."""
    x = np.asarray(steps, np.float64)
    out, h, n = np.full(x.shape, np.nan), window // 2, len(x)
    for i in range(n):
        lo, hi = max(0, i - h), min(n, i + h + 1)
        seg = x[lo:hi]
        ok = np.isfinite(seg).all(axis=1)
        if ok.sum() < 5 or not np.isfinite(x[i]).all():
            continue
        a = x[i] - np.median(seg[ok], axis=0)
        b = x[i] - np.linalg.lstsq(np.vander((np.arange(lo, hi)[ok] - i).astype(np.float64), 3), seg[ok], rcond=None)[0][-1]
        out[i] = a if (a ** 2).sum() <= (b ** 2).sum() else b
    return out


def _rms2(x):
    x = np.asarray(x, np.float64)
    x = x[np.isfinite(x).all(axis=1)]
    return float(np.sqrt((x ** 2).sum(axis=1).mean())) if len(x) else None


def camera_alone(track):
    """Is the camera of the saved file moved by the data alone? kit/prooftrack.py follows 25 points that stand still
    far away, the camera's place and, where the track has it, how the camera is turned (`turn`: a roll about the
    line of sight leaves the middle of the far points where it is), twice: as the file has them and as the bound
    channels alone give them. Their
    steps from frame to frame are compared, without any picture: what the file has beyond the data (`left`, the
    fast part of the difference: a steady move beside the data is not counted) against what the data gives itself.
    More than CAM_SHARE of the data's own fast motion (and more than CAM_FLOOR of the frame's width, or CAM_PLACE
    metres, or CAM_FLOOR radians of turning): something that is not a bound channel turns or carries the camera. That is against a contract whose
    data block says no_noise true (the default); with "bound" or false it is said and not held against the shot.
    None where the track has no camera part."""
    cam = track.get('camera')
    if not isinstance(cam, dict):
        return None
    wide = float(track['size'][0])
    window = 2 * int(round(float(track.get('fps') or 24.0) / 2)) + 1          # about one second of steps
    apart = np.diff(np.asarray(track['frames'], np.float64)) != 1      # blocks of frames of a long shot: no step across a gap

    def steps(key, what, dim):
        a = np.array([[np.nan] * dim if q is None else q for q in cam[key][what]], np.float64).reshape(-1, dim)
        if what == 'turn':                                 # the turn from one frame to the next, as its rotation less the one that turns nothing:
            r = a.reshape(-1, 3, 3)                        # the length of these nine numbers is 2 sin(angle / 2), the angle in radians where it is small
            d = ((r[:-1].transpose(0, 2, 1) @ r[1:] - np.eye(3)) / np.sqrt(2.0)).reshape(-1, 9)
        else:
            d = a[1:] - a[:-1]
        d[apart[:len(d)]] = np.nan
        return d
    out = dict(n=0, ok=None, no_noise=track.get('no_noise', True))
    worst = 0.0
    measures = [('far', 2, CAM_FLOOR * wide, 'px'), ('place', 3, CAM_PLACE, 'm')]
    if all(isinstance(cam.get(key), dict) and cam[key].get('turn') for key in ('file', 'data')):      # a track made before the tracker wrote it has none
        measures.append(('turn', 9, CAM_FLOOR, 'rad'))
    for what, dim, floor, unit in measures:
        f, d = steps('file', what, dim), steps('data', what, dim)
        n = int((np.isfinite(f).all(axis=1) & np.isfinite(d).all(axis=1)).sum())
        gap = f - d
        row = dict(unit=unit, n=n, file=_rms2(f), data=_rms2(d), gap=_rms2(gap), left=_rms2(_fast(gap, window)), data_fast=_rms2(_fast(d, window)))
        row['may'] = max(floor, CAM_SHARE * (row['data_fast'] or 0.0))
        row['over'] = bool(n >= 6 and row['left'] is not None and row['left'] > row['may'])
        if n >= 6 and row['left'] is not None:
            worst = max(worst, row['left'] / row['may'])
        out[what] = row
        out['n'] = max(out['n'], n)
    over = [w for w, _, _, _ in measures if out[w]['over']]
    out['times'] = worst
    if out['n'] < 6:
        out.update(verdict='nothing to compare', says='The camera by itself: too few frames have a place from the data to compare.')
        return out
    f, pl = out['far'], out['place']
    numbers = ('between frames the file turns it by %s px and the data alone by %s px; of the difference %s px is faster than a move (%s px may be). '
               'Its place: %s m a frame in the file, %s m from the data alone, %s m of the difference is fast (%s m may be)' % (
                   num(f['file'], 3), num(f['data'], 3), num(f['left'], 3), num(f['may'], 3), num(pl['file'], 3), num(pl['data'], 3), num(pl['left'], 3), num(pl['may'], 3)))
    if 'turn' in out:
        tn = out['turn']
        numbers += ('. Its turn, a roll about the line of sight included: %s rad a frame in the file, %s rad from the data alone, %s rad of the '
                    'difference is fast (%s rad may be)' % (num(tn['file'], 3), num(tn['data'], 3), num(tn['left'], 3), num(tn['may'], 3)))
    steady = [w for w, _, _, _ in measures if out[w]['n'] >= 6 and (out[w]['gap'] or 0.0) > out[w]['may']]
    if not over and steady:                                # no tremble, but not the data alone either: said, for a reader
        out.update(verdict='moved by the data and by a steady move beside it',
                   says='The camera by itself: nothing faster than a move is added to the data, but the file moves it steadily beside the '
                        'data (a pan or a travel that no channel gives; the whole difference is %s px and %s m a frame): %s.' % (
                            num(f['gap'], 3), num(pl['gap'], 3), numbers))
    elif not over:
        out.update(verdict='moved by the data alone', says='The camera by itself is moved by the data alone: %s.' % numbers)
    elif out['no_noise'] is True:
        out.update(ok=False, verdict='moved by something else',
                   says='THE CAMERA IS MOVED BY SOMETHING THAT IS NOT THE DATA (%.1f times what may be): %s. A bound channel does not do this: '
                        'a key, a constraint or a parent of the camera does.' % (worst, numbers))
    else:
        out.update(verdict='moved by something else as well',
                   says='The camera is moved by something beside the data as well, which this contract allows (no_noise: %s): %s.' % (
                       json.dumps(out['no_noise']), numbers))
    return out


def camera_result(cam, shot=None):
    """The camera of a shot by itself as a result of its own: the saved file against the data alone, exact, with no
    picture and no lens in it. As expected: moved by the data alone. Not as expected: something else turns or
    carries it where the contract says no_noise. A report: the contract leaves the camera free, or the file moves
    it steadily beside the data (no tremble, but not the data alone). No verdict where too few frames have a
    place from the data."""
    names = dict(far='points far away on the screen, px a frame', place='the camera\'s place, m a frame',
                 turn='the camera\'s turn with its roll, rad a frame')
    rows = [dict(what=names[w], **{k: cam[w].get(k) for k in ('n', 'file', 'data', 'gap', 'left', 'may')}) for w in names if isinstance(cam.get(w), dict)]
    ok = True if cam.get('verdict') == 'moved by the data alone' else cam.get('ok')
    return dict(kind='camera', title='The camera against the data%s' % (': ' + str(shot) if shot else ''), shot=shot, ok=ok, verdict=cam.get('verdict'),
                open=cam.get('verdict') == 'nothing to compare' or bool(cam.get('owes')), times=cam.get('times'), says=cam.get('says'), rows=rows,
                table=dict(cols=[('what', 'what'), ('n', 'steps'), ('file', 'in the file'), ('data', 'from the data alone'), ('gap', 'difference'),
                                 ('left', 'of it faster than a move'), ('may', 'may be')], rows=rows))


def picture(pictures, track, width=960, jobs=None, ffmpeg=None, max_lag=3, name=None, keep=True, by=None, evidence=False, place=False):
    """Does the picture move as the data says? pictures: {frame number: file}, rendered frames of the shot that
    follow each other (the farm's frames, or a burst; a reel of every 24th frame shows nothing of a movement that
    turns several times a second, so frames that are not neighbours are not compared at all); track: what
    kit/prooftrack.py wrote for the same shot: for each region of
    the frame the path on the screen that the data predicts (`data`: only the bound channels move, everything
    else is held) and the path the saved file gives (`file`: everything in it moves).

    In each region the move of the picture from frame to frame is measured (shift) and compared with both paths
    (compare), on both axes, at the frames' own moments and at the data's own size. Verdict per region, the first
    that applies:
      nothing to compare        neither path moves here by 0.02 px a frame
      moved, and not by the data  (below)
      moved by something else   the file's path is not the data's here (they differ by ADDED, a tenth, of the
                                data's own motion or more), or the picture agrees with the file and not with the
                                data: the file moves this region with something that is not a bound channel (a
                                tremble on top of the data shows this way, however small against it; so does
                                anything a session animated by hand)
      the data's motion at another time   the picture agrees with the data once it is moved by LATE (half a frame)
                                or more, and clearly better than where it is: the picture is early or late
      the data's motion at another size   the same motion (correlation of SAME, 0.9, or more) but not of the
                                data's size: outside GAIN (0.9 to 1.1 times)
      goes with the data        agreement at lag 0 of SAME (0.9) or more, at the data's size. No more is said: a
                                picture shows that two motions are alike, not that nothing was added
      follows in part           less than that, and a correlation of PARTLY (0.5) or more once the best lag and
                                size are allowed: not confirmed (a motion that neither path gives, of about half
                                the data's own or more, ends here or below)
      moved, and not by the data  the data moves nothing in this region and the file does (a camera or a thing
                                that no channel leads): a report, since the data claims nothing here
      does not follow           it follows neither: the region changes in a way a shift does not describe (things
                                cross it, it turns, it blurs), or the measurement failed; no evidence either way
    The shot: not as expected when a region is; as expected when at least half of the regions that the data moves
    follow it; else no verdict (too little of what the data moves could be confirmed), and the result carries
    `open`: a verdict was due and could not be given, which the report says as loudly as a failure.

    The camera is compared by itself as well, without the picture (camera_alone: the file against the data alone,
    exact): a camera that something else turns or carries makes the whole result False, whatever the regions say.
    Where the track says the lens bends lines (`lens: bent`) the regions are not judged (`not_checked`): they
    were predicted through a plain lens, and the camera's comparison stands alone. A track whose rays went through
    the lens's own model (`lens_rays`, kit/prooftrack.py --lens-rays) is not judged by its picture either: through
    a bent lens no region passes and none fails by its size or its moment, and the shot stays `not_checked`. What
    such a track adds is no verdict of the picture: a region whose path in the file is not its path from the data
    (the first half of "moved by something else": the file adds ADDED of the data's own motion or more) fails, and
    with it the shot. Two limits: the two paths are compared only over the pairs of frames in which the picture
    gave a measurement, six of them at least (added()); and a region fails only where the data moves it in the
    picture (above the floor of compare()): a thing that the data holds still and the file moves is not failed by
    it. Both paths go through the same rays, so a file that is the data's cannot fail by it.

    evidence=True (off by default): before a region's verdict is believed, kit/proofsee.py says whether these
    frames can show the region's thing at all; pairs that cannot are left out, and a region without the evidence
    reads "cannot be told from this picture" (ok None) with the reasons and what to ask for instead. No limit
    of this function changes; with evidence off nothing here is different.

    by='exposed' with a track made for it (`prooftrack.py --exposed`): picture_exposed() below, which see (it has
    its own account of what the frames can show, and `evidence` is not asked of it again). place=True (off by
    default; only with by='exposed'): there the place of a named thing in the file is held to the data's path as
    well (picture_exposed(on_path=True)); without it nothing here is different."""
    if by == 'exposed' and track.get('by') == 'exposed':
        return picture_exposed(pictures, track, width=width, jobs=jobs, ffmpeg=ffmpeg, max_lag=max_lag, name=name, keep=keep, on_path=bool(place))
    frames = [int(f) for f in track['frames']]
    pic = {int(k): v for k, v in pictures.items()}
    have = [f for f in frames if f in pic]
    res = dict(kind='picture', name=name or track.get('shot') or 'shot', title='The picture against the data%s' % (': ' + str(track['shot']) if track.get('shot') else ''),
               shot=track.get('shot'), channels=track.get('channels'), frames=len(have), rows=[], ok=None)
    pairs = [i for i in range(len(have) - 1) if have[i + 1] - have[i] == 1]
    step = 1
    cam = camera_alone(track)                              # the camera by itself, the file against the data alone: exact, no picture in it
    if cam:
        res['camera'] = cam
    bent = track.get('lens') == 'bent'                     # the lens bends lines: the picture judges nothing
    rays = bent and bool(track.get('lens_rays'))           # the regions' rays went through the lens's own model: the paths can be compared
    if len(pairs) < 8:
        res.update(ok=False if cam and cam['ok'] is False else None, open=not (cam and cam['ok'] is False), says=(('' if not cam else cam['says'] + ' ') +
                                 '%d rendered frames of the %d the prediction covers were found, %d of them neighbours: too few to compare. '
                                  'Motion is measured between frames that follow each other; frames further apart (a sampled reel) are not used.'
                                  % (len(have), len(frames), len(pairs))))
        return _keep(res, keep)
    moves, size = measure([pic[f] for f in have], [r['box'] for r in track['regions']], width, jobs, ffmpeg)
    k = size[0] / float(track['size'][0])                  # the pictures as read are smaller than the frame the paths are counted in
    where = {f: i for i, f in enumerate(frames)}
    slots = have[pairs[-1]] - have[pairs[0]] + 1           # a pair's place on an even grid of frames: a gap in the frames stays a gap
    res.update(step=step, pairs=len(pairs), size=list(size))
    ev, slot_of = None, [have[i] - have[pairs[0]] for i in pairs]
    if evidence:
        import proofsee

        def steps_of(ri):
            path, out = track['regions'][ri]['data'], np.full((len(pairs), 2), np.nan)
            for j, i in enumerate(pairs):
                p0, p1 = path[where[have[i]]], path[where[have[i + 1]]]
                if p0 is not None and p1 is not None:
                    out[j] = (np.array(p1, np.float64) - np.array(p0, np.float64)) * k
            return out
        ev = proofsee.Evidence([pic[f] for f in have], pairs, [(where[have[i]], where[have[i + 1]]) for i in pairs], track, moves, steps_of,
                               sys.modules[__name__], width, ffmpeg)
    for ri, reg in enumerate(track['regions']):
        meas = np.full((slots, 2), np.nan)
        pred = {key: np.full((slots, 2), np.nan) for key in ('data', 'file')}
        for i in pairs:
            s = have[i] - have[pairs[0]]
            meas[s] = moves[i, ri, :2]
            for key in pred:
                p0, p1 = reg[key][where[have[i]]], reg[key][where[have[i + 1]]]
                if p0 is not None and p1 is not None:
                    pred[key][s] = (np.array(p1, np.float64) - np.array(p0, np.float64)) * k
        full = meas
        add = added(full, pred['data'], pred['file'])
        # what the file's path adds to the data's is no reading of what the picture shows, and it is not known without one either:
        # added() compares the two paths over the pairs in which the picture gave a measurement (six at least), and the rule below
        # fails a region only where the data moves it. With the evidence asked for it is judged first, on every such pair, as it
        # is without the key. A region the rule fails keeps that verdict whatever the picture can show of it
        exact = bool(add and add['rms'] >= ADDED * add['data'])
        if ev is not None and not (exact and compare(full, pred['data'], max_lag).get('agreement') is not None):
            meas = ev.mask(ri, meas, slot_of)              # the pairs in which the picture cannot show this region's thing say nothing
        cd, cf = compare(meas, pred['data'], max_lag), compare(meas, pred['file'], max_lag)
        peak = float(np.nanmedian(moves[pairs, ri, 2])) if pairs else 0.0
        a, af, gain, late = cd.get('agreement'), cf.get('agreement'), cd.get('gain'), cd.get('lag_fine') or 0.0
        if a is None and af is None:
            verdict, ok = 'nothing to compare', None
        elif a is None:                                    # the data moves nothing here: a camera or a thing it does not lead; said, not held against the film
            verdict, ok = ('moved, and not by the data', None) if af >= FOLLOWS else ('does not follow', None)
        elif (add and add['rms'] >= ADDED * add['data']) or (af is not None and af >= FOLLOWS > a):
            verdict, ok = 'moved by something else', False
        elif cd['corr_at_lag'] >= FOLLOWS and abs(late) >= LATE and (a < FOLLOWS or cd['corr_at_lag'] - cd['corr'] >= 0.02):
            verdict, ok = "the data's motion at another time", False
        elif cd['corr'] >= SAME and not GAIN[0] <= gain <= GAIN[1]:
            verdict, ok = "the data's motion at another size", False
        elif a >= SAME and GAIN[0] <= gain <= GAIN[1]:
            verdict, ok = 'goes with the data', True
        elif cd['corr_at_lag'] >= PARTLY:
            verdict, ok = 'follows in part', None
        else:
            verdict, ok = 'does not follow', None
        more = {}
        if ev is not None:
            if a is None and compare(full, pred['data'], max_lag).get('agreement') is not None:      # the data moves it, and too few pairs can show it
                verdict, ok = 'does not follow', None
            verdict, ok, more = ev.gate(ri, verdict, ok, cd, exact and verdict == 'moved by something else', slot_of, max_lag,
                                        band=size_band(meas, pred['data']), sized=verdict == "the data's motion at another size")
        if rays and not (exact and ok is False and verdict == 'moved by something else'):
            ok = None                                      # through a bent lens only the file's path against the data's is a verdict: what the picture shows judges nothing
        things = reg.get('things') or {}
        res['rows'].append(dict(region=ri + 1, box=[round(float(v), 3) for v in reg['box']], what=reg.get('what') or '',
                                things=', '.join(sorted(things, key=lambda k: -things[k]))[:60],
                                peak=peak, corr=cd.get('corr'), agreement=a, gain=gain, corr_at_lag=cd.get('corr_at_lag'),
                                lag=cd.get('lag_fine'), lag_frames=None if cd.get('lag_fine') is None else cd['lag_fine'] * step,
                                scale=cd.get('scale'), corr_file=cf.get('corr'), agreement_file=af, added=add and add['rms'], shown=add and add['shown'],
                                rms_measured=cd.get('rms_measured'), rms_predicted=cd.get('rms_predicted'),
                                rms_left=cd.get('left'), verdict=verdict, ok=ok, _meas=meas, _pred=pred['data'], **more))
    rows = res['rows']
    led = [r for r in rows if r['agreement'] is not None]  # the regions in which the data moves the picture
    yes, other = [r for r in rows if r['ok']], [r for r in rows if r['ok'] is False]
    part = [r for r in rows if r['verdict'] == 'follows in part']
    free = [r for r in rows if r['verdict'] == 'moved, and not by the data']
    res['ok'] = False if other else True if yes and 2 * len(yes) >= len(led) else None
    res['led'] = len(led)
    if ev is not None:
        # with the evidence asked for a shot passes only on the things its contract names: every named thing the data moves has a
        # row that passed (with its band inside the limits, proofsee.gate). A region that is no named thing never earns a pass,
        # and where a named thing cannot be told the shot has no verdict. A row that fails still fails the shot, named or not.
        things = sorted({r['what'] for r in rows if str(r['what']).startswith('target') and r.get('led')})
        passed = sorted({r['what'] for r in rows if str(r['what']).startswith('target') and r['ok'] is True})
        res['named'] = dict(things=things, passed=passed, owed=[t for t in things if t not in passed])
        res['ok'] = False if other else True if things and not res['named']['owed'] else None
    if rays:                                               # nothing of the picture earns a pass or a failure; a region the paths fail (other) fails the shot
        res.update(ok=False if other else None, not_checked=True)
    elif bent:                                             # the regions were predicted through a plain lens: where they are and how large their motion is are not right
        for r in rows:
            r['ok'] = None
        res.update(ok=None, not_checked=True)
    if cam and cam['ok'] is False:                         # whatever the regions say: something that is not the data moves the camera
        res['ok'] = False
    res['open'] = res['ok'] is None and not bent           # a led shot is owed a verdict on its picture, and none could be given
    res['table'] = dict(cols=[('region', 'region'), ('what', 'region of'), ('things', 'what is there'), ('agreement', 'agreement with the data'),
                              ('corr', 'correlation'), ('gain', 'size (1 = the data\'s)'), ('lag_frames', 'lag, frames'),
                              ('added', 'the file adds, px a step'), ('shown', 'of it in the picture'), ('agreement_file', 'agreement with the file'),
                              ('rms_measured', 'measured, px a step'), ('rms_predicted', 'predicted'), ('rms_left', 'left over'), ('peak', 'alike after the move'),
                              ('verdict', 'verdict')] + ([('why', 'why it cannot be told'), ('ask', 'what would show it')] if ev is not None else []), rows=rows)
    wrong = {}
    for r in other:
        wrong.setdefault(r['verdict'], []).append(r)
    told = lambda v, rs: ('%d are moved by something else (the file adds %s px a step to the data\'s %s)' % (
        len(rs), num(max((r['added'] or 0) for r in rs), 3), num(max((r['rms_predicted'] or 0) for r in rs), 3)) if v == 'moved by something else' else
        '%d show the data\'s motion at another time (%s frames)' % (len(rs), '; '.join(num(r['lag_frames'], 2) for r in rs[:4])) if v.endswith('time') else
        '%d show the data\'s motion at another size (%s times)' % (len(rs), '; '.join(num(r['gain'], 3) for r in rs[:4])))
    rest = len(rows) - len(yes) - len(other) - len(part) - len(free)
    res['says'] = ('%d pairs of neighbouring frames, %d regions, the data moves the picture in %d of them: %d go with the data%s%s%s%s%s.%s A region that '
                   'follows the file and not the data is moved by something the channels do not give.' % (
                       len(pairs), len(rows), len(led), len(yes),
                       ' (agreement %s, lag %s frames, size %s)' % ('; '.join(num(r['agreement'], 3) for r in yes[:4]), '; '.join(num(r['lag_frames'], 2) for r in yes[:4]),
                                                                  '; '.join(num(r['gain'], 3) for r in yes[:4])) if yes else '',
                       ', %d follow it in part (best correlation %s)' % (len(part), '; '.join(num(r['corr_at_lag'], 2) for r in part[:4])) if part else '',
                       ''.join(', ' + told(v, rs) for v, rs in wrong.items()),
                       ', %d move as the file says where the data moves nothing (a camera or a thing that no channel leads)' % len(free) if free else '',
                       ', %d give no evidence either way' % rest if rest else '',
                       '' if res['ok'] is not None or not led or ev is not None else ' Fewer than half of the regions the data moves could be confirmed: no verdict for the shot.'))
    res['says'] += (' "Goes with the data" is all a picture can say: alike in time and size to within what the measurement holds; that nothing was '
                    'added is said by the camera compared by itself and by the file\'s paths, not by the picture.')
    if ev is not None:
        res['evidence'] = True
        cannot = [r for r in rows if r['verdict'] == proofsee.CANNOT]
        if cannot:
            keys = sorted({key for r in cannot for key in r.get('why_keys') or []})
            res['says'] += (' %d of the regions CANNOT BE TOLD from this picture (%s); that is not a pass: the evidence asked for in the table would tell.'
                            % (len(cannot), '; '.join(proofsee.WHY[key] for key in keys)))
        nm = res['named']
        if res['ok'] is None and not bent:
            res['says'] += (' No verdict for the shot: it passes only when every thing the contract names that the data moves has a row that passed, and %s. '
                            'Regions that are no named thing do not earn it.' % (
                                'the contract names no thing that the data moves in this picture' if not nm['things'] else
                                '%d of %d have none (%s)' % (len(nm['owed']), len(nm['things']), ', '.join(t.split(' ', 1)[-1] for t in nm['owed'][:6]))))
        elif res['ok']:
            res['says'] += ' Every thing the contract names that the data moves has a row that passed (%s).' % ', '.join(t.split(' ', 1)[-1] for t in nm['passed'][:6])
    if rays:
        res['says'] = ('The picture part was NOT CHECKED: the lens of this camera bends lines, and through a bent lens no region passes and none fails by '
                       'its size or its moment (the table is for a reader). The rays of the regions went through the lens\'s own model, so each region\'s '
                       'path in the file was held against its path from the data, over the pairs of frames in which the picture gave a measurement (six at least) '
                       'and only where the data moves the region (a thing the data holds still and the file moves is not failed): %s. '
                       'The camera compared by itself stands alone.' % (
                           '%d of the %d regions the data moves are MOVED BY SOMETHING ELSE (the file adds %s px a step to the data\'s %s)' % (
                               len(other), len(led), num(max((r['added'] or 0) for r in other), 3), num(max((r['rms_predicted'] or 0) for r in other), 3))
                           if other else 'in none of the %d regions the data moves does the file add a tenth of the data\'s own motion' % len(led)))
    elif bent:
        res['says'] = ('The picture part was NOT CHECKED: the lens of this camera bends lines and the regions are predicted through a plain lens, so where a '
                       'region is and how large its motion is are not right (the table is for a reader). The camera compared by itself stands alone.')
    if cam:
        res['says'] = cam['says'] + ' ' + res['says']
    res['_plots'] = []
    for r in (yes[:2] + other[:2]) or rows[:2]:                # the axis along which more happens
        moves_ = [max(float(np.nanstd(r['_pred'][:, ax])) if np.isfinite(r['_pred'][:, ax]).any() else 0.0,
                      float(np.nanstd(r['_meas'][:, ax])) if np.isfinite(r['_meas'][:, ax]).any() else 0.0) for ax in (0, 1)]
        ax = int(np.argmax(moves_))
        if moves_[ax] >= 0.02:
            lab = ('across', 'down')[ax]
            res['_plots'].append(('picture_r%d_%s' % (r['region'], lab), 'plot', dict(
                series=[dict(y=r['_pred'][:, ax], name='the data predicts'), dict(y=r['_meas'][:, ax], name='the picture')],
                title='Region %d, %s: %s' % (r['region'], lab, r['verdict']), xlabel='pairs of frames', ylabel='pixels a step')))
    return _keep(res, keep)


# ---------------------------------------------------------------- the picture against the data, as exposed
# What follows is the row "The picture against the data" as SPEC.json's "picture_by": "exposed" asks for it
# (config key proof_picture; off unless asked). It differs from picture() above in what it predicts, where it
# looks, what it claims to resolve and in what it says when it cannot tell (docs/PROOF.md, "As exposed"). No limit
# of picture() is changed: SAME, GAIN, LATE, ADDED, FOLLOWS, PARTLY and the floor of 0.02 px are used as they are.
# Numbers of its own are few, and each is pinned by tests/more/proof_picture_exposed.py: _SOFT, STANDS, _EV_AROUND, three
# standard errors for every band (_band), and the rests a lag may leave (_lag). The others are the row's own:
TELLS = 0.5 * (GAIN[1] - GAIN[0])       # a size is told when it is known to this much either way: half the width of GAIN
ALIKE = PARTLY             # two windows show the same picture at least in part: their correlation, pixel by pixel, at least PARTLY
HELD = FOLLOWS             # a thing is followed: FOLLOWS of the pairs in which it is seen are read, and of its path lies in stretches read without a gap
_SOFT = 1.5                # px: how soft the reader makes a picture before it reads it (shift2), and a thing's outline with it (_outline)
FITS = 2.0 * _SOFT         # px: what is left between two windows of a thing is a measurement up to this (without a search the reader reaches as far as it is soft, either way)
STANDS = 4.0               # a thing is seen passing a place: what differs there in one picture is this many times what differs in most


def shift2(a, b, weights=None, find=True, rounds=12, sigma=_SOFT, tol=1e-3):
    """How far the content of a picture moved from a to b: (dx, dy, alike). Unlike shift(): the phase correlation
    is repeated until it stands (two rounds leave an eighth of a small move unread), and the answer is then taken
    by least squares on the gradients of both pictures after a blur of `sigma` px, with a gain and an offset of
    brightness and with weights that leave out what does not move with the rest (Tukey's, on the residual). That
    weights the picture's content; a phase correlation gives every spatial frequency one vote, and a faint pattern
    that stands still on the screen (the noise of a renderer with a fixed seed) pulls it to zero. weights: where to
    look (default: the window shift() uses); find=False: start from no move (a window that already travels with
    what it holds). alike: the correlation of the two blurred pictures under the weights once the move is taken out."""
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    h, w = a.shape
    win = np.outer(np.hanning(h), np.hanning(w)) if weights is None else np.asarray(weights, np.float64)
    sw = float(win.sum())
    if not sw > 0:
        return 0.0, 0.0, 0.0
    a0, b0 = a - float((a * win).sum()) / sw, b - float((b * win).sum()) / sw
    F = np.fft.rfft2(b0)
    ky, kx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None, :]
    back = lambda dx, dy, T=1.0: np.fft.irfft2(F * np.exp(2j * np.pi * (kx * dx + ky * dy)) * T, s=(h, w))
    dx = dy = 0.0
    if find:
        A = np.fft.rfft2(a0 * win)

        def est(bb):
            x = np.fft.rfft2(bb * win) * np.conj(A)
            c = np.fft.irfft2(x / np.maximum(np.abs(x), 1e-12), s=(h, w))
            iy, ix = np.unravel_index(int(np.argmax(c)), c.shape)

            def sub(v, i, n):
                p, q, s = v[(i - 1) % n], v[i], v[(i + 1) % n]
                d = p - 2 * q + s
                return 0.0 if abs(d) < 1e-12 else 0.5 * (p - s) / d
            ey, ex = iy + sub(c[:, ix], iy, h), ix + sub(c[iy, :], ix, w)
            return (ex - w if ex > w / 2 else ex), (ey - h if ey > h / 2 else ey)
        dx, dy = est(b0)
        for _ in range(int(rounds)):
            ex, ey = est(back(dx, dy))
            dx, dy = dx + ex, dy + ey
            if abs(ex) < tol and abs(ey) < tol:
                break
    G = np.exp(-2 * (np.pi * sigma) ** 2 * (kx * kx + ky * ky))
    a_s = np.fft.irfft2(np.fft.rfft2(a0) * G, s=(h, w))
    rho = np.ones((h, w))
    inside = win > 0.05 * float(win.max())
    for it in range(8):
        b_s = back(dx, dy, G)
        m = 0.5 * (a_s + b_s)
        gy, gx = np.gradient(m)
        r = b_s - a_s
        X = np.stack([-gx.ravel(), -gy.ravel(), np.ones(h * w), m.ravel()], axis=1)
        XtW = X.T * (win * rho).ravel()
        try:
            p = np.linalg.solve(XtW @ X, XtW @ r.ravel())
        except np.linalg.LinAlgError:
            break
        if not np.isfinite(p).all():
            break
        far = float(np.hypot(p[0], p[1]))
        if far > 1.5:                                  # the gradients hold for about the blur's width: go there in steps
            p[:2] *= 1.5 / far
        dx, dy = dx + p[0], dy + p[1]
        res = (r.ravel() - X @ p).reshape(h, w)
        g2 = gx * gx + gy * gy
        info = inside & (g2 >= np.percentile(g2[inside], 75)) if inside.any() else inside
        s = 1.4826 * float(np.median(np.abs(res[info] - np.median(res[info])))) if info.any() else 0.0
        if s > 0:
            u = res / (4.685 * s)
            rho = np.where(np.abs(u) < 1, (1 - u * u) ** 2, 0.0)
        if it >= 2 and far <= 1.5 and abs(p[0]) < tol and abs(p[1]) < tol:
            break
    b_s = back(dx, dy, G)
    ma, mb = float((a_s * win).sum()) / sw, float((b_s * win).sum()) / sw
    den = float(np.sqrt((win * (a_s - ma) ** 2).sum() * (win * (b_s - mb) ** 2).sum()))
    return float(dx), float(dy), (float((win * (a_s - ma) * (b_s - mb)).sum() / den) if den > 0 else 0.0)


def _cut(pic, cx, cy, half):
    """The square of 2 * half + 1 px around a place of a picture (the edge repeated beyond the frame), or None where
    the place is outside it; and the pixel it is centred on."""
    h, w = pic.shape
    x, y = int(round(cx)), int(round(cy))
    if not (0 <= x < w and 0 <= y < h):
        return None, x, y
    if x - half < 0 or y - half < 0 or x + half + 1 > w or y + half + 1 > h:
        return np.pad(pic, half, mode='edge')[y:y + 2 * half + 1, x:x + 2 * half + 1], x, y
    return pic[y - half:y + half + 1, x - half:x + half + 1], x, y


def _outline(bits, side, rad, half):
    """A thing's outline (kit/prooftrack.py shape_of: side x side rays over the square of half side `rad` px around
    its middle; 1 where a ray meets the thing first, 2 where it meets something that stands before it) as two sets
    of weights over a window of 2 * half + 1 px: 1 on the thing and for about 2 px around
    it; and 1 along its edge only (the thing against what is behind it: what moves there is the thing's outline,
    whatever its surface mirrors or however it rolls). (None, None) where no ray met it."""
    if not bits or not rad > 0:
        return None, None
    at = np.floor(((np.arange(-half, half + 1) / float(rad)) + 1.0) / 2.0 * side).astype(int)
    ok = (at >= 0) & (at < side)

    def laid(mark):
        grid = np.array([c == mark for c in bits], np.float64).reshape(side, side)
        m = np.zeros((2 * half + 1, 2 * half + 1))
        m[np.ix_(ok, ok)] = grid[np.ix_(at[ok], at[ok])]
        return m
    m, before = laid('1'), laid('2')
    if not m.any():
        return None, None

    def soft(m, sig):
        n = int(np.ceil(3 * sig))
        k = np.exp(-0.5 * (np.arange(-n, n + 1) / sig) ** 2)
        k /= k.sum()
        x = np.apply_along_axis(lambda v: np.convolve(v, k, mode='same'), 0, m)
        return np.apply_along_axis(lambda v: np.convolve(v, k, mode='same'), 1, x)
    wide = max(_SOFT, rad / float(side))               # as wide as the rays are apart, and no finer than the reader is soft
    e = soft(m, wide)
    # what stands before the thing (the rays that met something nearer) is not the thing, nor is the line between the
    # two: it stands when the thing moves, and a reader that sees it reads the thing's step too small
    clear = 1.0 - np.clip(3.0 * soft(before, wide), 0.0, 1.0) if before.any() else 1.0
    return np.clip(3.0 * soft(m, _SOFT), 0.0, 1.0) * clear, np.clip(4.0 * e * (1.0 - e), 0.0, 1.0) * clear


_EV = {}
_EV_WIDE = 22              # numbers a pair of pictures gives for one region
_EV_AROUND = 3             # pictures before and after one in which a thing is looked for at the place the data gives it


def _ev_pair(prev, cur, j, near):
    """One pair of pictures (j, j + 1 of the list), every region. A region that stands in the frame: dx, dy, alike of
    the whole box and dx, dy of its four quarters. A thing in a window that travels with the file's place of it:
    its step as the picture has it (the step of the window and what is left inside it) from all of it (0, 1; nan
    where more than FITS is left or the two windows are not alike) and from its edge alone (3, 4), alike (2), when
    the thing passes the place the data gives it for picture j, in frames after j (5: from the pictures `near`,
    {index: picture}, around j, at that one place: the middle of what differs there from the place's own median;
    nan where nothing stands out), how far it stands out (6: the most over the median of the differences),
    whether the pair could be used at all (8), and in every second pair what the reader adds for a made-up step
    painted on the second window (kit/proofsee.py moved(); a step of TELLS of the window's own, what a size wrong
    by that much would leave): the answer's square (7), its product with the step (9), the step's square (10) as
    all of it reads it, and the same three as its edge alone reads it (11, 12, 13); and its step from each quarter
    of its edge by itself (14 .. 21: left above, right above, left below, right below of its middle), as a region
    that stands is read in its four quarters: what moves otherwise at one place of the outline (something that is
    fixed to the thing, or passes it) shows as quarters that read apart."""
    regs = _EV['regs']
    k = cur.shape[1] / float(_EV['wide'])
    row = []
    for reg in regs:
        v = np.full(_EV_WIDE, np.nan)
        if reg.get('win') is None:
            x0, y0, x1, y1 = _box_px(reg['box'], cur.shape[1], cur.shape[0])
            v[:3] = shift2(prev[y0:y1, x0:x1], cur[y0:y1, x0:x1])
            xm, ym = (x0 + x1) // 2, (y0 + y1) // 2
            if xm - x0 >= 48 and ym - y0 >= 48:
                for q, (u0, v0, u1, v1) in enumerate(((x0, y0, xm, ym), (xm, y0, x1, ym), (x0, ym, xm, y1), (xm, ym, x1, y1))):
                    v[3 + 2 * q:5 + 2 * q] = shift2(prev[v0:v1, u0:u1], cur[v0:v1, u0:u1])[:2]
            row.append(v)
            continue
        win, half = reg['win'], reg['half']
        at = lambda n: win[n] if 0 <= n < len(win) and reg['use'][n] else None
        w0, w1 = at(j), at(j + 1)
        mask, edge = _outline(reg['shape'][j], reg['side'], w0[2] * k, half) if w0 else (None, None)
        v[8] = 0.0
        if w0 and mask is not None:
            if w1:
                A, ax, ay = _cut(prev, w0[0] * k, w0[1] * k, half)
                B, bx, by = _cut(cur, w1[0] * k, w1[1] * k, half)
                if A is not None and B is not None:
                    v[8] = 1.0
                    made = d = None
                    if j % 2 == 0:                     # a made-up step for the reader: what a size wrong by TELLS would leave in this window
                        import proofsee
                        far = float(np.clip(TELLS * np.hypot(bx - ax, by - ay), 0.05, 0.5 * FITS))
                        ang = np.random.default_rng(1000 * len(row) + j).uniform(0, 2 * np.pi)
                        d = np.array([far * np.cos(ang), far * np.sin(ang)])
                        made = proofsee.moved(B, d[0], d[1], pad=min(16, min(B.shape) - 1))
                    for weights, c0, c7, c9, c10 in ((mask, 0, 7, 9, 10), (edge, 3, 11, 12, 13)):      # all of it; its edge alone
                        ex, ey, al = shift2(A, B, weights=weights, find=False)
                        if c0 == 0:
                            v[2] = al
                        if np.hypot(ex, ey) <= FITS and al >= ALIKE:
                            v[c0:c0 + 2] = bx - ax + ex, by - ay + ey
                            if made is not None:       # the same reading on the made-up step: its square, its product with the step, the step's square
                                mx, my, _al = shift2(A, made, weights=weights, find=False)
                                got = np.array([mx - ex, my - ey])
                                v[c7], v[c9], v[c10] = float(got @ got), float(got @ d), float(d @ d)
                    h = edge.shape[0] // 2
                    for q, (ys, xs) in enumerate(((slice(0, h + 1), slice(0, h + 1)), (slice(0, h + 1), slice(h, None)),
                                                  (slice(h, None), slice(0, h + 1)), (slice(h, None), slice(h, None)))):
                        part = np.zeros_like(edge)
                        part[ys, xs] = edge[ys, xs]
                        if part.sum() > 0:
                            ex, ey, al = shift2(A, B, weights=part, find=False)
                            if np.hypot(ex, ey) <= FITS and al >= ALIKE:
                                v[14 + 2 * q:16 + 2 * q] = bx - ax + ex, by - ay + ey
            # when does the thing pass this place: what differs here, picture by picture, from what the place mostly shows
            ns = [n for n in range(j - _EV_AROUND, j + _EV_AROUND + 1) if n in near]
            if all(n in ns for n in (j - 2, j - 1, j, j + 1, j + 2)):
                cuts = [_cut(near[n], w0[0] * k, w0[1] * k, half)[0] for n in ns]
                if all(c is not None for c in cuts):
                    stack = np.array(cuts)
                    d = ((stack - np.median(stack, axis=0)) ** 2 * mask).sum(axis=(1, 2))
                    rest = float(np.median(d))
                    d0 = d - d.min()
                    if d0.sum() > 0 and rest > 0:
                        v[5] = float((d0 * (np.array(ns) - j)).sum() / d0.sum())
                        v[6] = float(d.max() / rest)
        row.append(v)
    return row


def _ev_part(part):
    """Pairs lo .. hi - 1 of the pictures (_ev_pair), read once, with the few pictures around each kept at hand."""
    files, width, ff = _EV['files'], _EV['width'], _EV['ff']
    lo, hi = part
    first, last = max(0, lo - _EV_AROUND), min(len(files) - 1, hi + _EV_AROUND)
    near, out, shape = {}, [], None
    things = any(reg.get('win') is not None for reg in _EV['regs'])

    def pair(j):
        if near[j].shape == near[j + 1].shape:
            out.append(_ev_pair(near[j], near[j + 1], j, near if things else {}))
        else:
            out.append([np.full(_EV_WIDE, np.nan) for _ in _EV['regs']])
        for n in [n for n in near if n < j + 1 - _EV_AROUND]:
            del near[n]
    done = lo
    for t in range(first, last + 1):
        near[t] = read_gray(files[t], width, ff).astype(np.float64)
        shape = near[t].shape
        while done < hi and done + min(_EV_AROUND, last - done) <= t:
            pair(done)
            done += 1
    return lo, out, (shape[1], shape[0])


def measure_exposed(files, regs, wide, width=960, jobs=None, ffmpeg=None):
    """measure() for picture_exposed(): (pairs, regions, _EV_WIDE) and the size of the pictures as read. regs: for a
    region that stands, {box}; for a thing, {win: [cx, cy, r] or None for every picture, shape, side, use, half}.
    wide: the width of the frame the windows are counted in."""
    n = len(files)
    _EV.update(files=list(files), regs=list(regs), width=width, ff=telemetry.find_ffmpeg(ffmpeg), wide=wide)
    jobs = max(1, min(int(jobs or len(os.sched_getaffinity(0)) or 1), max(1, (n - 1) // 4)))
    cuts = np.linspace(0, n - 1, jobs + 1).astype(int)
    parts = [(int(a), int(b)) for a, b in zip(cuts[:-1], cuts[1:]) if b > a]
    if len(parts) > 1:
        import multiprocessing
        with multiprocessing.get_context('fork').Pool(len(parts)) as pool:
            got = pool.map(_ev_part, parts)
    else:
        got = [_ev_part(p) for p in parts]
    out = np.full((max(n - 1, 0), len(regs), _EV_WIDE), np.nan)
    size = None
    for lo, rows, size in got:
        if rows:
            out[lo:lo + len(rows)] = np.array(rows, np.float64).reshape(len(rows), len(regs), _EV_WIDE)
    return out, size


def _made_part(ri):
    """kit/proofsee.py resolve() for one region that stands, with shift2() as the reader, on the pairs kept for it:
    made-up steps of the sizes proofsee tries and of the region's own predicted size, painted on its own frames."""
    import proofsee
    S = _EV['made']
    own = S['own'][ri]
    pairs = [(a, b, m[ri]) for a, b, m in S['pairs'] if np.isfinite(m[ri]).all()]
    if len(pairs) < 3:
        return ri, None
    box = _box_px(S['regs'][ri]['box'], pairs[0][0].shape[1], pairs[0][0].shape[0])
    sizes = sorted(set(proofsee.SIZES) | {float(own)})
    return ri, proofsee.resolve(pairs, box, lambda a, b: shift2(a, b), GAIN, SAME, sizes=sizes, seed=ri)


def made_up(files, regs, moves, pairs, own, width=960, jobs=None, ffmpeg=None):
    """What the reader returns for made-up steps on the frames themselves, for every region that stands and that
    the data moves: {region: {sizes: [{size, gain, agreement, noise, ok}], limit}} (kit/proofsee.py resolve(), on
    proofsee.TRIALS pairs spread over the shot; own: {region: its predicted step, px rms}). The frames' bit depth,
    softness and noise, the box's content and size are all in it. A size is believed only where a made-up step of
    the region's own size, and of every larger size tried, comes back inside GAIN with an agreement of SAME."""
    import proofsee
    if not own or not pairs:
        return {}
    ff = telemetry.find_ffmpeg(ffmpeg)
    pick = sorted({pairs[int(i)] for i in np.linspace(0, len(pairs) - 1, min(len(pairs), proofsee.TRIALS))})
    kept = []
    for i in pick:
        a, b = read_gray(files[i], width, ff).astype(np.float64), read_gray(files[i + 1], width, ff).astype(np.float64)
        if a.shape == b.shape:
            kept.append((a, b, moves[i, :, :2]))
    _EV['made'] = dict(regs=list(regs), pairs=kept, own=dict(own))
    todo = sorted(own)
    jobs = max(1, min(int(jobs or len(os.sched_getaffinity(0)) or 1), len(todo)))
    if jobs > 1:
        import multiprocessing
        with multiprocessing.get_context('fork').Pool(jobs) as pool:
            got = pool.map(_made_part, todo)
    else:
        got = [_made_part(ri) for ri in todo]
    _EV.pop('made', None)
    return {ri: g for ri, g in got if g}


def _size(measured, predicted, blocks=20):
    """The size of a measured series against a predicted one (least squares at lag 0, both axes, the mean taken out
    of each) and its standard error by leaving out one stretch of the steps at a time: (size, error), or (None,
    None) with fewer than 12 steps or a prediction that stands."""
    m, p = np.asarray(measured, np.float64).reshape(-1, 2), np.asarray(predicted, np.float64).reshape(-1, 2)
    n = min(len(m), len(p))
    ok = np.isfinite(m[:n]).all(axis=1) & np.isfinite(p[:n]).all(axis=1)
    m, p = m[:n][ok], p[:n][ok]
    n = len(m)
    if n < 12:
        return None, None

    def g(keep):
        a, b = m[keep] - m[keep].mean(axis=0), p[keep] - p[keep].mean(axis=0)
        d = float((b * b).sum())
        return float((a * b).sum() / d) if d > 0 else np.nan
    full = g(np.ones(n, bool))
    if not np.isfinite(full):
        return None, None
    nb = max(4, min(int(blocks), n // 6))
    cuts = np.linspace(0, n, nb + 1).astype(int)
    gs = []
    for lo, hi in zip(cuts[:-1], cuts[1:]):
        keep = np.ones(n, bool)
        keep[lo:hi] = False
        gs.append(g(keep))
    gs = np.array(gs)
    gs = gs[np.isfinite(gs)]
    if len(gs) < 3:
        return full, None
    return full, float(np.sqrt((len(gs) - 1) / float(len(gs)) * ((gs - gs.mean()) ** 2).sum()))


_T3 = ((2, 19.2), (3, 9.22), (4, 6.62), (5, 5.51), (6, 4.90), (7, 4.53), (8, 4.28), (9, 4.09), (10, 3.96), (15, 3.59), (20, 3.42), (30, 3.27), (1000, 3.0))


def _band(values):
    """How far the mean of a few readings made by leaving out one stretch at a time is known: their jackknife error
    times what three standard errors are for so few of them (Student's t at the same odds)."""
    v = np.asarray(values, np.float64)
    v = v[np.isfinite(v)]
    if len(v) < 3:
        return None
    se = float(np.sqrt((len(v) - 1) / float(len(v)) * ((v - v.mean()) ** 2).sum()))
    return se * float(np.interp(len(v) - 1, [d for d, _ in _T3], [t for _, t in _T3]))


def _lag(measured, predicted, max_lag=3, blocks=10):
    """How late the measured steps come against the predicted ones, in frames, and how far that is known: (lag, band,
    correlation of the fit), or (None, None, None) where it cannot be read. For every whole number of frames L up to
    max_lag either way the rest between the frames is read from how the predicted steps themselves change from
    frame to frame: measured(t) = g predicted(t - L - d), about g (predicted(t - L) - d predicted'(t - L)), least
    squares on both axes, the mean taken out of each; d is then set right for how fast the predicted steps change
    (for steps that swing w radians a frame the fit gives tan(w d) / sin(w): exact for one swing, and nothing where
    they change slowly). No whole frames is the answer wherever it agrees with itself (a size above nothing, a rest
    within a frame and a half: as far as the predicted steps' own change reaches). A whole number of frames is
    believed only where it agrees with itself (a rest of at most three quarters of a frame) AND leaves less than no
    lag does by more than leaving out one stretch of the steps at a time changes: a motion that repeats shows the
    same steps a whole turn later, and that is not late; nor is a number that a few noisy steps happen to fit. Of
    those that stand the one that leaves the least is taken. The band: the same with one stretch left out at a
    time (_band). Steps that do not change tell no lag: the band is then wide."""
    m, p = np.asarray(measured, np.float64).reshape(-1, 2), np.asarray(predicted, np.float64).reshape(-1, 2)
    n = min(len(m), len(p))
    m, p = m[:n], p[:n]
    cand = {}
    for L in range(-int(max_lag), int(max_lag) + 1):
        q = np.full_like(p, np.nan)
        if L >= 0:
            q[L:] = p[:n - L]
        else:
            q[:n + L] = p[-L:]
        d = np.full_like(q, np.nan)
        d[1:-1] = 0.5 * (q[2:] - q[:-2])
        ok = np.isfinite(m).all(axis=1) & np.isfinite(q).all(axis=1) & np.isfinite(d).all(axis=1)
        if ok.sum() >= 12:
            cand[L] = (ok, q, d)

    def fit(L, drop=None):
        ok, q, d = cand[L]
        keep = ok if drop is None else ok & ~drop
        if keep.sum() < 8:
            return None
        a, b, c = m[keep] - m[keep].mean(axis=0), q[keep] - q[keep].mean(axis=0), d[keep] - d[keep].mean(axis=0)
        bb, cc = float((b * b).sum()), float((c * c).sum())
        if not (bb > 0 and cc > 0):
            return None
        A = np.stack([b.ravel(), -c.ravel()], axis=1)
        sol = np.linalg.lstsq(A, a.ravel(), rcond=None)[0]
        left = a.ravel() - A @ sol
        tau = np.nan
        if sol[0] > 1e-9:                                  # a size under nothing is not a lag
            tau = sol[1] / sol[0]
            w = float(np.arcsin(min(1.0, np.sqrt(cc / bb))))
            if w > 1e-6:
                tau = float(np.arctan(tau * np.sin(w)) / w)
        return tau, float((left * left).mean()), _corr(a.ravel(), A @ sol)
    if 0 not in cand:
        return None, None, None
    whole = {L: fit(L) for L in cand}
    # no whole frames: the rest may reach as far as the predicted steps' own change does (a frame and a half); a
    # whole number of frames: a rest of at most three quarters of a frame
    agree = [L for L, f in whole.items() if f is not None and np.isfinite(f[0]) and abs(f[0]) <= (1.5 if L == 0 else 0.75)]
    if not agree:
        return None, None, None
    idx = np.flatnonzero(cand[0][0])
    nb = max(4, min(int(blocks), len(idx) // 3))
    cuts = np.linspace(0, len(idx), nb + 1).astype(int)
    less = {L: [] for L in set(agree) | {0}}
    for lo, hi in zip(cuts[:-1], cuts[1:]):
        drop = np.zeros(n, bool)
        drop[idx[lo:hi]] = True
        for L in less:
            less[L].append(fit(L, drop))

    def beats(L):                                          # does L leave less than no lag does, beyond what leaving out one stretch changes?
        if whole[0] is None or any(f is None for f in less[0]):
            return True
        if any(f is None for f in less[L]):
            return False
        more = _band([g[1] - f[1] for f, g in zip(less[L], less[0])])
        return more is not None and whole[0][1] - whole[L][1] > more
    good = [L for L in agree if L == 0 or beats(L)]
    if not good:
        return None, None, None
    L = min(good, key=lambda x: (whole[x][1], abs(x)))
    taus = [np.nan if f is None else f[0] for f in less[L]]
    band = _band(taus) if np.isfinite(taus).all() else None
    if band is None:
        return None, None, None
    return float(L + whole[L][0]), float(band), whole[L][2]


def _place(measured, predicted, least=8, size_band=None, shown=None, travel_of=None):
    """Whether a thing leaves the path the data gives it: what the measured steps add to the predicted ones, summed
    from frame to frame over each stretch that is read without a gap (`least` pairs or more): how far the thing has
    moved off since the stretch began, root mean square over the stretch; how far that is known; and the limit,
    ADDED of how far the data's own place lies from its mean over the shot. How far it is known, three standard
    errors of it, from the scatter of the single steps' differences: what of them goes with the predicted steps
    or with their change is taken out first (that is another size or another time, each with a reading and a band
    of its own, and it does not scatter); of the rest v is the mean square about the mean and w the same with how
    each goes with the next (v + 2 c, not under nothing): a picture read a little off is in two steps with
    opposite signs and does not add up (that leaves v), what does not undo itself adds up like a walk (w times
    half the stretch's length). And what the reader may miss of every step alike (size_band, the band of the size
    without the steps' own scatter, times how far the thing has moved in the picture since the stretch began:
    `shown`, the steps the picture is predicted to show of it, the camera's own move with them; else the
    predicted steps: a reading that takes every step a little too small leaves the path without the thing doing
    so). travel_of: the steps whose summed path the limit is a share of where they are not the predicted ones (the
    thing's own steps, the camera held still: _own_earned). Returns {drift, band,
    limit, covered, out, inside} for the stretch that is furthest out, or None. An offset that is there from the
    first frame on, and a jump while the thing is not read, are not seen by this."""
    m, p = np.asarray(measured, np.float64).reshape(-1, 2), np.asarray(predicted, np.float64).reshape(-1, 2)
    okp = np.isfinite(p).all(axis=1)
    r = m - p
    ok = np.isfinite(r).all(axis=1)
    if okp.sum() < least or ok.sum() < least:
        return None
    sh = p if shown is None else np.asarray(shown, np.float64).reshape(-1, 2)
    tr = p if travel_of is None else np.asarray(travel_of, np.float64).reshape(-1, 2)
    okt = np.isfinite(tr).all(axis=1)
    if okt.sum() < least:
        return None
    path = np.cumsum(np.where(okt[:, None], tr, 0.0), axis=0)[okt]
    limit = ADDED * float(np.sqrt(((path - path.mean(axis=0)) ** 2).sum(axis=1).mean()))
    e = r - r[ok].mean(axis=0)
    pm = p - p[okp].mean(axis=0)
    ch = np.full_like(p, np.nan)
    ch[1:-1] = 0.5 * (p[2:] - p[:-2])
    both = ok & np.isfinite(ch).all(axis=1)
    if both.sum() >= least + 2:
        A = np.stack([pm[both].ravel(), ch[both].ravel()], axis=1)
        if np.linalg.matrix_rank(A) == 2:
            co = np.linalg.lstsq(A, e[both].ravel(), rcond=None)[0]
            e = e - co[0] * pm - co[1] * np.where(np.isfinite(ch), ch, 0.0)
    v = float((e[ok] ** 2).sum(axis=1).mean())
    nxt = ok[:-1] & ok[1:]
    w = max(0.0, v + 2.0 * float((e[:-1][nxt] * e[1:][nxt]).sum(axis=1).mean())) if nxt.sum() >= least else v
    runs, i, n = [], 0, len(r)
    while i < n:
        j = i
        while j < n and ok[j]:
            j += 1
        if j - i >= least:
            D, P = np.cumsum(r[i:j], axis=0), np.cumsum(np.nan_to_num(sh[i:j]), axis=0)
            travel = float(np.sqrt((P ** 2).sum(axis=1).mean()))
            runs.append((float(np.sqrt((D ** 2).sum(axis=1).mean())), float(np.sqrt(9.0 * (v + w * (j - i) / 2.0) + ((size_band or 0.0) * travel) ** 2)), j - i))
        i = max(j, i + 1)
    if not runs:
        return None
    worst = max(runs, key=lambda x: x[0] - x[1])
    return dict(drift=worst[0], band=worst[1], limit=limit, covered=int(sum(x[2] for x in runs)),
                out=bool(any(d - b > limit for d, b, _ in runs)), inside=bool(all(d + b < limit for d, b, _ in runs)))


def _steps_px(path, have, pairs, where, k, slots):
    out = np.full((slots, 2), np.nan)
    for i in pairs:
        p0, p1 = path[where[have[i]]], path[where[have[i + 1]]]
        if p0 is not None and p1 is not None:
            out[have[i] - have[pairs[0]]] = (np.array(p1[:2], np.float64) - np.array(p0[:2], np.float64)) * k
    return out


def _lens_alone(track):
    """Does the file have the camera's lens otherwise than the data alone? The track of `prooftrack.py --exposed`
    has how wide the camera sees (`view`: the width of its frame as a share of how far away) and its lens in the
    camera's own numbers (`optics`: mm, the shift across and up, the width without perspective), frame by frame,
    as the file has them and as the bound channels alone give them. Both sides are exact; no picture is read. The
    size of the difference is how far it alone moves a corner of the picture, px (a lens moves what is seen the
    more the farther it lies from the middle; a shift moves all of it alike). Said where that is the row's own
    floor (0.02 px) or more. None where the two are the same, or not known. Whether it is a deviation is the
    camera's row's to say (_camera_ruled): the regions are held to the data as seen through the camera of the file."""
    cam = track.get('camera') or {}
    f, d = (cam.get('file') or {}).get('view'), (cam.get('data') or {}).get('view')
    fo, do = (cam.get('file') or {}).get('optics') or [], (cam.get('data') or {}).get('optics') or []
    n = min(len(f or []), len(d or []))
    use = [i for i in range(n) if f[i] is not None and d[i] is not None and f[i] > 0 and d[i] > 0]
    if len(use) < 2:
        return None
    F, D = np.array([f[i] for i in use], np.float64), np.array([d[i] for i in use], np.float64)
    rx, ry = float(track['size'][0]), float(track['size'][1])
    px = np.abs(D / F - 1.0) * 0.5 * float(np.hypot(rx, ry))
    mm, typ = None, track.get('camera_type')
    if all(i < len(fo) and i < len(do) and fo[i] is not None and do[i] is not None for i in use):
        OF, OD = np.array([fo[i] for i in use], np.float64), np.array([do[i] for i in use], np.float64)
        px = px + np.hypot(OF[:, 1] - OD[:, 1], OF[:, 2] - OD[:, 2]) * max(rx, ry)
        if typ == 'PERSP':
            mm = dict(file=[float(OF[:, 0].min()), float(OF[:, 0].max())], data=[float(OD[:, 0].min()), float(OD[:, 0].max())])
    corner = float(px.max())
    if corner < 0.02:
        return None
    deg = lambda v: float(2.0 * np.degrees(np.arctan(0.5 * v)))
    out = dict(file=[deg(F.min()), deg(F.max())], data=[deg(D.min()), deg(D.max())], corner=corner, frames=int((px >= 0.02).sum()), of=len(use))
    led = (track.get('camera_led') or {}).get('lens') or []
    def one(r, unit):
        same = abs(r[1] - r[0]) < 1e-9 * max(1.0, abs(r[1]))
        return '%s%s' % (num(r[0], 5), unit) if same else '%s to %s%s' % (num(r[0], 5), num(r[1], 5), unit)
    if mm:
        out['mm'] = mm
        has, gives = one(mm['file'], ' mm'), one(mm['data'], ' mm')
    else:
        has, gives = one(out['file'], ' degrees wide'), one(out['data'], ' degrees wide')
    # (the data's side is what the tracker finds with the bound channels set and every action off: where something else writes the lens then,
    # a driver, that is its number and not the channel's; so the words name the data alone, and the channel as what leads the lens)
    out['says'] = (('the file has the lens at %s where the data alone has it at %s (channel %s leads the lens)' % (has, gives, ', '.join(led[:3]))) if led else
                   ('the file changes the lens beside the data (%s; the data alone holds %s): no channel gives it' % (has, gives))) + (
                       ', and by it alone a corner of the picture moves up to %s px (%d of %d frames over 0.02 px)' % (num(corner, 3), out['frames'], out['of']))
    return out


def _camera_px(track):
    """How far the file's camera puts what the regions show from where the data's camera puts it, px: the most over
    the regions and frames (the data's things through the camera of the file, `data_cam`, against the same through
    the camera as the data alone has it, `data`). Exact; None where the track has not both. This is the size in the
    picture of whatever the file does to the camera beside the data: a turn, a travel and a lens alike."""
    w, h = float(track['size'][0]), float(track['size'][1])
    worst = None
    for reg in track.get('regions') or []:
        a, b = reg.get('data_cam'), reg.get('data')
        for p, q in zip(a or [], b or []):
            if p is None or q is None:
                continue
            inside = lambda v: 0.0 <= v[0] <= w and 0.0 <= v[1] <= h
            if not (inside(p) or inside(q)) or max(abs(p[0]), abs(p[1]), abs(q[0]), abs(q[1])) > 10.0 * max(w, h):
                continue                                   # neither camera has it in the picture: not the picture's
            e = float(np.hypot(p[0] - q[0], p[1] - q[1]))
            worst = e if worst is None else max(worst, e)
    return worst


def _camera_ruled(track, cam):
    """The camera's own row as `picture_by: exposed` words it: the findings of camera_alone() (the steps of the
    file's camera against the data's), the camera's place, its turn and its lens frame by frame (file against data
    alone; exact on both sides, no picture is read), and three cases told apart by the contract and the track,
    never by the scene:

      a channel leads the camera (one on it or on what carries it, one on its lens, or the contract says it rides
      the data; `camera_led`, `camera_rides`):
          the file has it where the data alone has it      moved by the data alone: as expected (as before)
          the file moves it otherwise, or besides          `deviates`: NOT AS EXPECTED, with its size in the picture
      no channel leads it and the file moves it:
          the contract leaves the camera to its author     `the author's`: said, nothing held, no verdict owed
            (data.no_noise "bound" or false)
          the contract does not (true, the default)        `moved beside the data`: said with what moves it (the
                                                           datablocks and their curves) and its size in the
                                                           picture; NO VERDICT, owed (`owes`): the shot cannot pass
    A contract that leaves the camera to its author makes the deviation of a led camera `the author's` too. What
    camera_alone() fails (something faster than a move that is not the data, under no_noise true) stays failed in
    every case, and its floors (CAM_PLACE m, CAM_FLOOR rad and of the frame's width) are the floors here; the
    lens has the row's own (0.02 px at a corner). The regions are held to the data as seen through the camera of
    the file in every case: what the camera does is said here, once, and nowhere else."""
    if not cam or cam.get('verdict') == 'nothing to compare':
        return cam
    tc = track.get('camera') or {}
    led = track.get('camera_led')
    rides = list(track.get('camera_rides') or [])
    if isinstance(led, dict):
        by = (['channel %s' % n for n in led.get('place') or []] + ['channel %s on its lens' % n for n in led.get('lens') or []] + rides)
    else:                                                  # a track made before the tracker wrote it: the data alone moves the camera (beyond the floors), or it rides
        wide = float(track['size'][0])
        floors = dict(far=CAM_FLOOR * wide, place=CAM_PLACE, turn=CAM_FLOOR)
        moves = any(isinstance(cam.get(w), dict) and (cam[w].get('data') or 0.0) > floors[w] for w in floors)
        by = rides + (['the data alone moves it'] if moves else [])
    wide = float(track['size'][0])
    what, n = [], 0
    steps = [w for w in ('far', 'place', 'turn') if isinstance(cam.get(w), dict) and cam[w].get('n', 0) >= 6 and (
        cam[w].get('over') or (cam[w].get('gap') or 0.0) > (cam[w].get('may') or 0.0))]
    f, d = (tc.get('file') or {}), (tc.get('data') or {})
    pf, pd = f.get('place') or [], d.get('place') or []
    both = [(a, b) for a, b in zip(pf, pd) if a is not None and b is not None]
    off = float(np.max(np.linalg.norm(np.array([a for a, _ in both], np.float64) - np.array([b for _, b in both], np.float64), axis=1))) if both else 0.0
    if off > CAM_PLACE:
        what.append('the file has the camera up to %s m from where the data alone has it' % num(off, 3))
    tf, td = f.get('turn') or [], d.get('turn') or []
    both = [(a, b) for a, b in zip(tf, td) if a is not None and b is not None]
    ang = 0.0
    if both:
        A, B = np.array([a for a, _ in both], np.float64).reshape(-1, 3, 3), np.array([b for _, b in both], np.float64).reshape(-1, 3, 3)
        ang = float(np.max(np.linalg.norm((A.transpose(0, 2, 1) @ B - np.eye(3)).reshape(-1, 9), axis=1) / np.sqrt(2.0)))      # 2 sin(angle / 2), as camera_alone() has it
    if ang > CAM_FLOOR:
        what.append('the file has it turned up to %s degrees from how the data alone has it' % num(float(np.degrees(ang)), 3))
    if steps and not (off > CAM_PLACE or ang > CAM_FLOOR):
        what.append('between frames the file moves it otherwise than the data alone does (%s)' % ', '.join(
            dict(far='what is far away, in the picture', place='its place', turn='its turn')[w] for w in steps))
    lens = _lens_alone(track)
    if lens:
        what.append(lens['says'])
    out = dict(cam, led=bool(by), led_by=by[:6])
    if lens:
        out['lens'] = {k_: v_ for k_, v_ in lens.items() if k_ != 'says'}
    if not what:
        return out
    px = _camera_px(track)
    px = max([v for v in (px, lens and lens['corner']) if v is not None] or [0.0]) or None
    beside = [b for b in track.get('camera_beside') or [] if isinstance(b, dict)]
    moved = '; '.join('%s %s: %s' % (b.get('kind'), b.get('id'), ', '.join(b.get('paths') or []) or '%s curves' % b.get('curves')) for b in beside[:4])
    size = ('By it alone what the picture shows lies up to %s px from where the data alone puts it. ' % num(px, 3)) if px else ''
    facts = '%s. %s%s' % ('; '.join(what), size, ('What moves it in the file and is in no channel: %s. ' % moved) if moved else '')
    out.update(px=px, beside=beside[:8], finds=what)
    author = cam.get('no_noise', True) is not True
    allowed = 'data.no_noise is %s' % json.dumps(cam.get('no_noise', True))
    held = 'The regions are held to the data as seen through the camera of the file.'
    if cam.get('ok') is False and not author:              # what camera_alone() fails stays failed, with its own words first
        out.update(says='%s Also: %s%s' % (cam['says'], facts, held))
    elif author:
        out.update(ok=None, verdict='the author\'s',
                   says='The camera is its author\'s: the contract leaves it to its author (%s), so what the file does to it beside the data is said and not '
                        'held against the shot: %s%s %s' % (allowed, facts, held, cam['says']))
    elif by:
        out.update(ok=False, verdict='deviates',
                   says='THE CAMERA DEVIATES FROM THE DATA THAT LEADS IT (%s): %s%s The contract holds the camera to the data (%s): NOT AS EXPECTED. %s' % (
                       '; '.join(by[:3]), facts, held, allowed, cam['says']))
    else:
        out.update(ok=None, verdict='moved beside the data', owes=True,
                   needs='the contract\'s word on the camera: a channel that leads it, or `data.no_noise` "bound" or false (the camera is then its author\'s)',
                   says='THE CAMERA IS MOVED BESIDE THE DATA: no channel leads it and the file moves it: %sThe contract does not leave the camera to its author (%s; '
                        '"bound" or false would), so the shot has NO VERDICT by it: a shot whose picture moves with such a camera is not passed. %s %s' % (
                            facts, allowed, held, cam['says']))
    return out


def _in_picture(d, size, reach=None):
    """Frame by frame: does the file or the data put this in the picture (its place: the middle of a thing, the mean
    of a region's points; reach: how far a thing reaches from its middle, px, frame by frame)? What neither puts in
    the picture is not the picture's to be held against the data."""
    w, h = float(size[0]), float(size[1])
    paths = [d.get(key) for key in ('file', 'data_cam', 'data') if d.get(key)]
    out = []
    for i in range(max([len(p) for p in paths] or [0])):
        r = float(reach[i]) if reach is not None and i < len(reach) and reach[i] is not None else 0.0
        out.append(any(p[i] is not None and -r <= p[i][0] <= w + r and -r <= p[i][1] <= h + r for p in paths if i < len(p)))
    return out


def _off_path(F, D, frames=None):
    """How far the file's places lie from the data's PATH, frame by frame (px; nan where it is not known). The
    path is known at whole frames; a file may be late or early by LATE of a frame and be right, so each place is
    held to the piece of the path that far to either side of its own frame (straight pieces between the frames),
    and what the path may bend between two frames is not held against it (an eighth of the largest change of its
    step about that frame: how far a path of that bend leaves the straight piece). A frame without the frame
    before it and the frame after it (`frames`: the frame of each entry; one after the other where not given)
    has no piece and is not known."""
    F, D = np.asarray(F, np.float64).reshape(-1, 2), np.asarray(D, np.float64).reshape(-1, 2)
    n = min(len(F), len(D))
    at = np.arange(n) if frames is None else np.asarray(list(frames)[:n], np.float64)
    n = min(n, len(at))
    out, bend = np.full(len(F), np.nan), np.full(n, np.nan)
    if n < 3:
        return out
    row = (at[1:-1] - at[:-2] == 1) & (at[2:] - at[1:-1] == 1)        # the frame before and the frame after are there
    bend[1:-1] = np.where(row, np.sqrt(((D[2:n] - 2.0 * D[1:n - 1] + D[:n - 2]) ** 2).sum(axis=1)) / 8.0, np.nan)
    for i in range(1, n - 1):
        if not (np.isfinite(F[i]).all() and np.isfinite(bend[i])):
            continue
        near = np.inf
        for j in (i - 1, i + 1):
            d = (D[j] - D[i]) * LATE                       # the piece of the path up to LATE of a frame that way
            t = 0.0 if not d.any() else min(1.0, max(0.0, float(((F[i] - D[i]) * d).sum() / (d * d).sum())))
            near = min(near, float(np.sqrt(((F[i] - D[i] - t * d) ** 2).sum())))
        out[i] = max(0.0, near - float(np.nanmax(bend[max(1, i - 1):i + 2])))
    return out


def _exact(file_steps, data_steps, file_place=None, data_place=None, k=1.0, max_lag=3, per=None, first=0, path=None, found=None):
    """The saved file against the data, through the same camera: both are known exactly, no picture is read. What
    the file does to a thing otherwise than the data, held to the row's own limits: its steps at another time
    (LATE, by _lag()), at another size (GAIN, by _size(), where the steps are the same motion: SAME), or its place
    off the data's by ADDED of how far the data moves it about its mean place (and by the floor of 0.02 px). Steps
    the data does not have are held to ADDED of the data's steps by the caller, as the row has always done. A file
    that is late in a part of the shot only is on time over the whole of it: so, where the whole shot says nothing,
    every stretch of `per` steps (about a second) is asked the same, one after the other a step on
    (both sides are exact: there is no noise that many trials could mistake for a lag); `first`: the frame of the
    first step, for the words. `path` (not given: nothing of this; given for the middle of a thing the contract
    names where the run asks for it, as the frame of each place): where the place is inside ADDED of the data's
    travel it is held to the data's PATH as well, from the floor alone: a thing that stands beside its path moves
    as the data says and is not where the data says (_off_path(): a lag inside LATE and the bend of the path
    between frames apart); `found` then gets what was measured (px, frames, most), said or not. Returns what it
    found, in words: [] where the file does what the data does."""
    out = []
    f, c = np.asarray(file_steps, np.float64).reshape(-1, 2), np.asarray(data_steps, np.float64).reshape(-1, 2)
    n = min(len(f), len(c))
    f, c = f[:n], c[:n]
    ok = np.isfinite(f).all(axis=1) & np.isfinite(c).all(axis=1)
    if ok.sum() >= 12 and (np.std(c[ok], axis=0) >= 0.02).any():
        lag, band, corr = _lag(f, c, max_lag)
        if lag is not None and corr >= FOLLOWS and abs(lag) - band > LATE:
            out.append('the file moves it %s frames %s than the data does' % (num(abs(lag), 2), 'later' if lag > 0 else 'earlier'))
        elif per and n >= 2 * per and not np.allclose(f[ok], c[ok], rtol=0.0, atol=1e-6):
            worst = None
            for lo in range(0, n - per + 1):
                if ok[lo:lo + per].sum() >= 12 and (np.std(c[lo:lo + per][ok[lo:lo + per]], axis=0) >= 0.02).any():
                    got = _lag(f[lo:lo + per], c[lo:lo + per], max_lag, blocks=8)
                    if got[0] is not None and got[2] >= FOLLOWS and abs(got[0]) - got[1] > LATE and (worst is None or abs(got[0]) - got[1] > abs(worst[0]) - worst[1]):
                        worst = got + (lo,)
            if worst:
                out.append('the file moves it %s frames %s than the data does in frames %d to %d' % (
                    num(abs(worst[0]), 2), 'later' if worst[0] > 0 else 'earlier', first + worst[3], first + worst[3] + per))
        g, se = _size(f, c)
        if g is not None and se is not None and _corr((f[ok] - f[ok].mean(axis=0)).ravel(), (c[ok] - c[ok].mean(axis=0)).ravel()) >= SAME and (
                g + 3.0 * se < GAIN[0] or g - 3.0 * se > GAIN[1]):
            out.append('the file moves it %s times as far as the data does' % num(g, 3))
    if file_place and data_place:
        both = [(x, y) for x, y in zip(file_place, data_place) if x is not None and y is not None]
        if len(both) >= 6:
            F, D = np.array([x[:2] for x, _ in both], np.float64) * k, np.array([y[:2] for _, y in both], np.float64) * k
            off = float(np.sqrt(((F - D) ** 2).sum(axis=1).mean()))
            ext = float(np.sqrt(((D - D.mean(axis=0)) ** 2).sum(axis=1).mean()))
            if off >= 0.02 and off >= ADDED * ext:
                out.append('the file puts it %s px (root mean square) from where the data puts it; the data moves it %s px about its mean place' % (
                    num(off, 3), num(ext, 3)))
            elif path is not None:                         # frame by frame as the track has them: a frame is held to its neighbours' piece of the path
                nan = [np.nan, np.nan]
                aside = _off_path(np.array([nan if x is None else x[:2] for x, _ in zip(file_place, data_place)], np.float64).reshape(-1, 2) * k,
                                  np.array([nan if y is None else y[:2] for _, y in zip(file_place, data_place)], np.float64).reshape(-1, 2) * k, path)
                known = np.isfinite(aside)
                if known.sum() >= 6:
                    beside = float(np.sqrt((aside[known] ** 2).mean()))
                    if found is not None:
                        found.update(px=beside, frames=int(known.sum()), most=float(aside[known].max()))
                    if beside >= 0.02:
                        out.append('the file puts it %s px (root mean square over %d frames; %s px at the most) beside the path the data gives it, a lag '
                                   'of %s frames and the bend of the path between frames apart' % (
                                       num(beside, 3), int(known.sum()), num(float(aside[known].max()), 3), num(LATE, 2)))
    return out


def _own_px(still, have, pairs, where, k, slots):
    """The steps of a track's `still_cam` laid as _steps_px() lays a path's: entry f of `still_cam` is the step from the
    frame before to frame f with the camera held still (the thing of the frame before seen through the camera of
    frame f)."""
    out = np.full((slots, 2), np.nan)
    for i in pairs:
        j = where[have[i + 1]]
        p = still[j] if j < len(still) else None
        if p is not None:
            out[have[i] - have[pairs[0]]] = np.array(p[:2], np.float64) * k
    return out


def _exact_own(file_steps, data_steps, file_place=None, data_place=None, data_still=None, k=1.0, max_lag=3, per=None, first=0):
    """_exact() with the camera held still for every step: a thing's OWN motion in the file against its own motion
    in the data, both through the same camera and both exact (no picture is read). Where a camera travels, what it
    adds to every step is the same in the file and in the data and may be many times the thing's own step: held to
    the steps in the picture, a thing whose own channel comes a frame late lies inside every limit, as a share of
    the camera's travel. Here the limits are shares of the thing's own motion: its own steps at another time
    (LATE) or at another size (GAIN, where they are the same motion: SAME), steps the data does not have (ADDED of
    the data's own steps), and its place off the data's by ADDED of how far the data moves it by its own steps
    about its mean place (the sum of them; the gap itself is the one _exact() reads, through one camera). Every
    limit and the floor of 0.02 px are the row's own; only the camera's part leaves what they are a share of.
    Where the data does not change the thing's own steps (under the floor) no share of them is a limit: nothing is
    said of the steps, and the row cannot pass on them (picture_exposed). Returns (what it found, in words; does
    the data change the thing's own steps: True, False, or None where too few steps are known)."""
    out = []
    f, c = np.asarray(file_steps, np.float64).reshape(-1, 2), np.asarray(data_steps, np.float64).reshape(-1, 2)
    n = min(len(f), len(c))
    f, c = f[:n], c[:n]
    ok = np.isfinite(f).all(axis=1) & np.isfinite(c).all(axis=1)
    moves = None if ok.sum() < 6 else bool((np.std(c[ok], axis=0) >= 0.02).any())
    if moves:
        out += _exact(f, c, None, None, k, max_lag, per, first)
        e = f[ok] - c[ok]
        added = float(np.sqrt(((e - e.mean(axis=0)) ** 2).sum(axis=1).mean()))
        its = float(np.sqrt(((c[ok] - c[ok].mean(axis=0)) ** 2).sum(axis=1).mean()))
        if added >= 0.02 and added >= ADDED * its:
            out.append('the file adds %s px a step to it; the data changes its own step by %s px' % (num(added, 3), num(its, 3)))
    if file_place and data_place and data_still:
        idx = [i for i, (x, y) in enumerate(zip(file_place, data_place)) if x is not None and y is not None]
        if len(idx) >= 6:
            lo, hi = idx[0], idx[-1]
            steps = data_still[lo + 1:hi + 1]
            if len(steps) == hi - lo and all(p is not None for p in steps):      # its own path from the first of these frames on, without a gap
                path = np.concatenate([np.zeros((1, 2)), np.cumsum(np.array([p[:2] for p in steps], np.float64).reshape(-1, 2) * k, axis=0)])
                P = path[[i - lo for i in idx]]
                ext = float(np.sqrt(((P - P.mean(axis=0)) ** 2).sum(axis=1).mean()))
                F, D = np.array([file_place[i][:2] for i in idx], np.float64) * k, np.array([data_place[i][:2] for i in idx], np.float64) * k
                off = float(np.sqrt(((F - D) ** 2).sum(axis=1).mean()))
                if ext >= 0.02 and off >= 0.02 and off >= ADDED * ext:      # a thing the data does not move by itself has no share to be held to
                    out.append('the file puts it %s px (root mean square) from where the data puts it; the data moves it %s px about its mean place by its own steps' % (
                        num(off, 3), num(ext, 3)))
    return out, moves


def _own_earned(measured, predicted, own, shown=None, alike_all=0.0, place=True, max_lag=3):
    """Is a pass earned on the thing's own motion? The readings that passed (the lag, the size, the place) are
    shares of the steps in the picture, and under a camera that travels those are mostly the camera's: pictures
    in which the thing's own steps come a frame late read on time. So the same three are taken with the camera's
    part taken out of both sides: the camera's part is the predicted step less the data's own step (`own`: the
    track's `still_cam`, through the data's camera; exact), the picture's own step is the measured step less the
    same. Its lag (_lag) must lie inside LATE with its band; its size (_size) inside GAIN with its band: three
    standard errors of it and what the reader may miss of every step alike (`alike_all`), which is a share of
    the step in the picture and so that many times more of the own step (the predicted steps' change over the
    own steps' change); and (place: of a thing in its window) how far it leaves its path, with the band it has
    (_place: the same two numbers as before), inside ADDED of how far the data moves it by its OWN steps about
    its mean place. This only ever takes a pass away: what is not inside is "cannot be told", never a failure.
    Returns None where the camera's part is under the floor (0.02 px: the readings are then the ones that
    passed); else (earned, the readings, what is not inside in words)."""
    m, p, o = (np.asarray(v, np.float64).reshape(-1, 2) for v in (measured, predicted, own))
    part = p - o
    fin = np.isfinite(part).all(axis=1)
    if fin.sum() < 6 or float(np.sqrt((part[fin] ** 2).sum(axis=1).mean())) < 0.02:
        return None
    mo = m - part
    lag, band, _ = _lag(mo, o, max_lag)
    size, se = _size(mo, o)
    changes = lambda v: float(np.sqrt(((v[fin] - v[fin].mean(axis=0)) ** 2).sum(axis=1).mean()))
    more = changes(p) / changes(o) if changes(o) > 0 else np.inf
    known = None if size is None or se is None or not np.isfinite(more) else float(np.hypot(3.0 * se, float(alike_all) * more))
    at = _place(m, p, size_band=alike_all, shown=shown, travel_of=o) if place else None
    words = []
    if lag is None or not abs(lag) + band < LATE:
        words.append('when its own steps come is not read' if lag is None else 'its own steps come %s frames late, known to +-%s (the limit is %s)' % (
            num(lag, 2), num(band, 2), num(LATE, 2)))
    if known is None or not (GAIN[0] < size - known and size + known < GAIN[1]):
        words.append('the size of its own steps is not read' if known is None else 'the size of its own steps reads %s, known to +-%s (%s to %s is asked)' % (
            num(size, 3), num(known, 2), num(GAIN[0], 2), num(GAIN[1], 2)))
    if place and not (at is not None and at['inside']):
        words.append('whether it keeps to its own path is not read' if at is None else 'it is %s px off its path, known to +-%s, and the limit is %s px (ADDED of how far '
                     'the data moves it by its own steps)' % (num(at['drift'], 3), num(at['band'], 3), num(at['limit'], 3)))
    return not words, dict(late=lag, late_known=band, size=size, size_known=known, place=at, camera_part=float(np.sqrt((part[fin] ** 2).sum(axis=1).mean()))), words


def _jumps(rows, first=0, reach=8):
    """Frames missing from the pictures, or shown again: a jump in time, which no lag over a stretch tells where the
    motion is even (the steps before and after are the same steps). What it leaves is in one step: between two
    pictures the picture goes on to where the data has it some frames later (frames are missing), or it stands
    although the data moves it (a frame is shown again; so for each pair of a run of them), and the steps beside
    it do not give it back. (The row says what it sees and not more: a window that travels with a thing and shows
    what stands behind it, because the thing is not where the data has it, stands in the same way.) For every region the data moves, pair by pair: the measured step (both axes, px; the
    picture's own, `_read`) against the data's path through the camera of the file from this frame on (`_full`:
    all that is predicted of the picture), at the size the region reads just before (the median of the eight
    pairs before it that are no such step themselves; it must lie inside GAIN: a region that does not read the
    data's motion there tells no time). How far a step is known: three times its scatter from one pair to the
    next, per axis (the median distance from the median of the differences of neighbours, as a standard
    deviation: what lasts, a size or a lag, is not in it). A pair counts
      as frames missing   where the measured step ends ON the data's path further on (as far as `reach` frames
                          and as long as the path does not turn; no farther from it than the scatter allows)
                          and that place, less what the scatter allows along the path, is more than LATE frames
                          beyond the step the data gives;
      as a frame again    where the measured step is nothing (inside the scatter) and the data's step, less what
                          the scatter allows, is more than LATE of itself.
    Pairs that follow each other with one sign are one jump. It stands where neither the pair before it nor the
    pair after it takes it back (a picture read a little off is in two steps with opposite signs: their sum is
    the data's). A film's time is every region's: the jump is said where two regions or more that do not show
    the same part of the picture say it of the same frames with the same sign, and they are more than half of
    those that could tell it there (whose scatter there is under the jump less LATE). Returns them in the order
    of their frames: [{first, last, of, apart, rows: [(row, (lo, hi, frames, band))]}]; `first`: the frame of
    the first step."""
    def series(r):
        # the picture itself against all that is predicted of it (the data through the camera of the file): a picture that stands is one
        # whose own step is nothing, whatever the camera adds to the data's (`_meas`, the picture less the camera's own move, is not that)
        m = r['_read'] if r.get('_read') is not None else r.get('_meas')
        p = r['_full'] if r.get('_full') is not None else r.get('_pred')
        if not r.get('led') or r.get('veiled') or m is None or p is None:
            return None
        m, p = np.asarray(m, np.float64).reshape(-1, 2), np.asarray(p, np.float64).reshape(-1, 2)
        n = min(len(m), len(p))
        m, p = m[:n], p[:n]
        sp = np.hypot(p[:, 0], p[:, 1])
        with np.errstate(invalid='ignore'):
            ok = np.isfinite(m).all(axis=1) & np.isfinite(p).all(axis=1) & (sp >= 0.02)
        both = ok[1:] & ok[:-1]
        if ok.sum() < 12 or both.sum() < 8:
            return None
        ratio = np.full(n, np.nan)
        ratio[ok] = (m[ok] * p[ok]).sum(axis=1) / sp[ok] ** 2
        g = float(np.median(ratio[ok]))                    # the size most pairs read (a few steps that jump do not move it)
        if not g > 0:
            return None
        e = m - g * p
        de = (e[1:] - e[:-1])[both]
        sd = 1.4826 * float(np.median(np.abs(de - np.median(de, axis=0)))) / np.sqrt(2.0)
        if not sd > 0:
            return None
        far = 3.0 * sd * np.sqrt(2.0)                      # how far a step of two axes may lie from where it is predicted
        odd = np.zeros(n, bool)
        odd[ok] = np.hypot(e[ok, 0], e[ok, 1]) > far
        return dict(m=m, p=p, sp=sp, ok=ok, sd=sd, far=far, n=n, g=g, odd=odd, ratio=ratio)

    def size_at(s, t):                                     # the size the region reads just before pair t (after it, where too little lies before)
        near = [j for j in range(t - 1, -1, -1) if s['ok'][j] and not s['odd'][j]][:8]
        if len(near) < 4:
            near += [j for j in range(t + 1, s['n']) if s['ok'][j] and not s['odd'][j]][:8 - len(near)]
        return float(np.median(s['ratio'][near])) if len(near) >= 4 else None

    def further(s, t, g):                                  # where the measured step first meets the data's path from frame t on: (frames beyond the step, band) or None
        at = g * s['p'][t]
        for j in range(1, int(reach) + 1):
            if t + j >= s['n'] or not np.isfinite(s['p'][t + j]).all():
                break
            seg = g * s['p'][t + j]
            long = float(np.hypot(seg[0], seg[1]))
            if not float((seg * s['p'][t]).sum()) > 0:
                break                                      # the data's path turns: "further on" ends there (a path that comes back passes every place twice)
            w = min(1.0, max(0.0, float(((s['m'][t] - at) * seg).sum()) / long ** 2))
            if float(np.hypot(*(s['m'][t] - at - w * seg))) <= s['far']:
                return (j - 1) + w, s['far'] / long
            at = at + seg
        return None

    def separate(a, b):                                    # do two rows show other parts of the picture?
        if not a or not b:
            return True
        return a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1]
    found, has = [], {}
    for r in rows:
        s = series(r)
        if s is None:
            continue
        has[id(r)] = s
        ok, n, m, p = s['ok'], s['n'], s['m'], s['p']
        k, kb = np.full(n, np.nan), np.full(n, np.nan)
        for t in np.flatnonzero(s['odd']):
            g = size_at(s, t)
            if g is None or not GAIN[0] <= g <= GAIN[1]:
                continue
            if np.hypot(m[t, 0], m[t, 1]) <= s['far']:      # the picture stands
                if g * s['sp'][t] - s['far'] > LATE * g * s['sp'][t]:
                    k[t], kb[t] = -1.0, s['far'] / (g * s['sp'][t])
            else:
                on = further(s, t, g)
                if on is not None and on[0] - on[1] > LATE:
                    k[t], kb[t] = on
        t = 0
        while t < n:
            if not np.isfinite(k[t]):
                t += 1
                continue
            hi = t
            while hi + 1 < n and np.isfinite(k[hi + 1]) and np.sign(k[hi + 1]) == np.sign(k[t]):
                hi += 1
            lo = t
            t = hi + 1
            g = size_at(s, lo)
            back = False                                   # does the pair before or the pair after take it back?
            for j in (lo - 1, hi + 1):
                if 0 <= j < n and ok[j]:
                    idx = list(range(lo, hi + 1)) + [j]
                    back = back or float(np.hypot(*(m[idx].sum(axis=0) - g * p[idx].sum(axis=0)))) <= s['far'] * np.sqrt(len(idx))
            if not back:
                found.append(dict(row=r, lo=lo, hi=hi, frames=float(k[lo:hi + 1].sum()), band=float(np.sqrt((kb[lo:hi + 1] ** 2).sum()))))
    out, used = [], set()
    for i in sorted(range(len(found)), key=lambda i: found[i]['lo']):
        f = found[i]
        if i in used:
            continue
        same = [j for j, h in enumerate(found) if j not in used and h['lo'] <= f['hi'] and h['hi'] >= f['lo'] and np.sign(h['frames']) == np.sign(f['frames'])]
        used.update(same)
        lo, hi = min(found[j]['lo'] for j in same), max(found[j]['hi'] for j in same)
        size = float(np.median([abs(found[j]['frames']) for j in same]))
        apart = []                                         # of those that say it: the ones that show other parts of the picture, the best known first
        for j in sorted(same, key=lambda j: found[j]['band']):
            if all(separate(found[j]['row'].get('box'), found[q]['row'].get('box')) for q in apart):
                apart.append(j)
        could = len(apart)                                 # ... and the others that could tell a jump of this size at these frames
        seen = [found[j]['row'].get('box') for j in apart]
        for r in rows:
            s = has.get(id(r))
            if s is None or any(found[j]['row'] is r for j in same) or not all(separate(r.get('box'), b) for b in seen):
                continue
            at = [t for t in range(max(0, lo), min(s['n'], hi + 1)) if s['ok'][t]]
            if at and s['far'] / (s['g'] * float(np.mean(s['sp'][at]))) < size - LATE:
                could += 1
                seen.append(r.get('box'))
        if len(apart) >= 2 and 2 * len(apart) > could:
            out.append(dict(first=first + lo, last=first + hi + 1, of=could, apart=len(apart),
                            rows=[(found[j]['row'], (found[j]['lo'], found[j]['hi'], float(found[j]['frames']), found[j]['band'])) for j in same]))
    return out


def picture_exposed(pictures, track, width=960, jobs=None, ffmpeg=None, max_lag=3, name=None, keep=True, on_path=False):
    """picture() for a track made with `prooftrack.py --exposed`. Four things are otherwise:

      what is predicted   the data's things seen through the camera of the saved file, as the exposure averages
                          them (`data_cam`). A camera move that no channel gives is in the prediction; whether it
                          may be there is the camera's own row (camera_alone) and nowhere else. What the file adds
                          to the THINGS is `file` less this, held to ADDED as before.
      where it looks      a thing the contract names is read in a window that travels with it and has its outline
                          (rays meet only what the picture shows); the other regions stand as before.
      what it resolves    each size comes with how far it is known (its standard error from the steps themselves;
                          for a region how unlike its four quarters read and how unlike its points are predicted to
                          move; for a thing how unlike its edge alone reads), and with the smallest motion whose
                          size the region could tell to TELLS. And no size is believed, right or wrong, unless
                          the reader returns made-up steps of that size painted on the region's own frames
                          (made_up(), kit/proofsee.py resolve() and moved()) inside GAIN with an agreement of SAME.
      three answers       "goes with the data" only when the lag (_lag(), and for a fast thing the moment it
                          passes its places), the size and (of a thing) the place (_place()) each lie inside their
                          limit together with their band; a reading beyond its limit together with its band is the
                          failure it names (another time, another size, another place, moved by something else);
                          anything else cannot be told, with the reading, its band and the limit as the reason.
      a guard             the row fails a shot and says what it read; it passes no thing the contract names and
                          no shot. Its readings are steps: how a thing moves from one frame to the next along the
                          path the data gives it. Where the thing is (a thing that stands a fixed way off its
                          place has the same steps), which body is on that path, and which part of its motion
                          comes when are not read by it. So a named thing whose readings all lie inside their
                          limits reads "cannot be told: goes with the data's path" (`follows_path`,
                          `reads_inside`) and is owed its places in the render itself (`needs`): the pass of a
                          thing is the render channel's ("proof_truth").
      the instrument      follows what the data says the thing does: a thing that travels is read in a window that
                          travels with it (its step is the window's and what is left inside it, up to FITS px and
                          only where the two windows are ALIKE; HELD of the pairs in which it is seen must be read
                          so); a thing the data turns or reshapes where it stands is read in the box that stands,
                          held to the paths of the points on its surface.
      a shape the data    a thing is followed by the placement of its objects. A named thing whose objects the
      leads               data's side has standing while the data leads what changes its SHAPE (the track's
                          `shaped_by`: a channel, or a driver from a led value, on its shape keys, its geometry or
                          a number of a modifier; a modifier that reads another object the data moves) is not
                          followed by this row, and that is not "the data does not move it": it reads "cannot be
                          told" with what leads its shape by name (`shape_led`), is owed its places in the render
                          itself (`needs`) and counts among the things the contract names and the data moves.
                          Nothing is measured (whether the shape moves in this shot is not known); it is never
                          a pass and never a failure. Withheld on such a thing (`withheld`): the three failures a
                          right film of it gets here under a camera that travels, its picture beside its object's
                          path ("another place"), its steps against its object's ("another size") and its steps a
                          frame after its object's ("another time"); the row then has no verdict and names each
                          with what it read. "Moved by something else" and a jump the regions say together stand.
      its own motion      where the track has every step with the camera held still (`still_cam`): the file's own
                          steps are held to the data's own steps (_exact_own(): LATE, GAIN and ADDED as shares of
                          the thing's own motion, not of the steps in the picture); the readings of a named thing
                          must hold for its own motion too, the camera's part taken out of both sides
                          (_own_earned(): this never makes a failure); and of a named thing the data does not move
                          by itself, one beside which the data moves other things (`others`: which body is shown
                          is not read), or one the data moves through more than one owner of channels, one upon
                          the other (`moved_by`: which of them is late is not read), the row says so by name and
                          asks for that (`needs`).
      where it is         only with on_path=True (off by default; config `proof_place`): the file's place of a
                          named thing is held to the data's PATH, frame by frame, both exact (_exact(path=),
                          _off_path()): 0.02 px (root mean square) beside the path, a lag inside LATE and the
                          bend of the path between frames apart, is "moved by something else". The row then
                          has `beside_path` (what was measured, px), `beside_path_most` and
                          `beside_path_frames` (None where nothing was), and the result `on_path`. This is
                          a verdict the row did not have: a file that puts a thing a fixed way beside its path
                          fails where it read "cannot be told". Without it no line of this runs.
    The shot: not as expected when any region is, or the camera; else no verdict, and `owed` lists the things the
    contract names and the data moves, each with what it is owed. Never as expected: this row is a guard (above),
    and a region that is not named can fail a shot and never passes one."""
    frames = [int(f) for f in track['frames']]
    pic = {int(k): v for k, v in pictures.items()}
    have = [f for f in frames if f in pic]
    res = dict(kind='picture', name=name or track.get('shot') or 'shot', title='The picture against the data%s' % (': ' + str(track['shot']) if track.get('shot') else ''),
               shot=track.get('shot'), channels=track.get('channels'), frames=len(have), rows=[], ok=None, by='exposed')
    if on_path:                                            # said only where it is asked for: without it the result is as it was, key for key
        res['on_path'] = True
    pairs = [i for i in range(len(have) - 1) if have[i + 1] - have[i] == 1]
    cam = _camera_ruled(track, camera_alone(track))        # the camera's own row: what leads it, what the file does to it beside that, and which of three cases it is
    if cam:
        res['camera'] = cam
    bent = track.get('lens') == 'bent' and not track.get('lens_rays')
    if len(pairs) < 8:
        res.update(ok=False if cam and cam['ok'] is False else None, open=not (cam and cam['ok'] is False), says=(('' if not cam else cam['says'] + ' ') +
                                 '%d rendered frames of the %d the prediction covers were found, %d of them neighbours: too few to compare. '
                                  'Motion is measured between frames that follow each other; frames further apart (a sampled reel) are not used.'
                                  % (len(have), len(frames), len(pairs))))
        return _keep(res, keep)
    where = {f: i for i, f in enumerate(frames)}
    wide = float(track['size'][0])
    regs, src = [], []                                     # how each region is read, and the paths it is held to
    kk = min(1.0, float(width) / wide)
    for reg in track['regions']:
        src.append(reg)
        if reg.get('travels') and (reg.get('window') or {}).get('file'):
            # the instrument follows what the data says the thing does. It travels: a window that travels with it.
            # It turns or changes shape where it stands (its middle rests, its surface moves): the box that stands,
            # held to the paths of the points on its surface, as the row has always read such a thing.
            mid = np.array([[np.nan, np.nan] if c is None else c for c in reg['data']], np.float64) * kk
            st = np.diff(mid, axis=0)
            st = st[np.isfinite(st).all(axis=1)]
            rests = len(st) >= 6 and not (np.std(st, axis=0) >= 0.02).any()
            if rests and reg.get('surface') and (reg.get('inner') or 0.0) * kk >= 0.02:
                src[-1] = dict(reg['surface'], box=reg['box'], what=reg.get('what'), things=reg.get('things'), stands=True,
                               others=reg.get('others'), others_n=reg.get('others_n'), moved_by=reg.get('moved_by'), moved_by_n=reg.get('moved_by_n'),
                               moved_parts=reg.get('moved_parts'), moved_parts_n=reg.get('moved_parts_n'),
                               middle=dict(file=reg.get('file'), data=reg.get('data'), data_cam=reg.get('data_cam'), still_cam=reg.get('still_cam')))
                regs.append(dict(box=reg['box']))
                continue
            win = [reg['window']['file'][where[f]] for f in have]
            seen = [reg['seen'][where[f]] for f in have]
            best = max([s for s in seen if s is not None] or [0.0])
            use = [bool(w is not None and s is not None and best > 0 and s >= PARTLY * best) for w, s in zip(win, seen)]      # seen at least in part
            rmax = max([w[2] for w in win if w is not None] or [0.0])
            regs.append(dict(win=win, use=use, shape=[reg['shape'][where[f]] for f in have], side=int(reg.get('shape_side') or 13),
                             half=int(np.ceil(1.3 * rmax * width / wide)) + 8))
        else:
            regs.append(dict(box=reg['box']))
    moves, size = measure_exposed([pic[f] for f in have], regs, wide, width, jobs, ffmpeg)
    k = size[0] / wide
    slots = have[pairs[-1]] - have[pairs[0]] + 1
    res.update(step=1, pairs=len(pairs), size=list(size))
    exposure = track.get('exposure') or {}
    rolls = exposure.get('rolling') not in (None, 'NONE')
    own = {}                                               # the regions that stand and that the data moves: their predicted step, px rms
    ground = []                                            # what the file gives the regions that stand, px a step: the picture around a thing
    for ri, reg in enumerate(src):
        if regs[ri].get('win') is None and reg.get('file'):
            ground.append(np.sqrt((_steps_px(reg['file'], have, pairs, where, k, slots) ** 2).sum(axis=1)))
        if regs[ri].get('win') is None and (reg.get('data_cam') or reg.get('data')):
            pp = _steps_px(reg.get('data_cam') or reg['data'], have, pairs, where, k, slots)
            pp = pp[np.isfinite(pp).all(axis=1)]
            if len(pp) >= 6 and (np.std(pp, axis=0) >= 0.02).any():
                own[ri] = float(np.sqrt(((pp - pp.mean(axis=0)) ** 2).sum(axis=1).mean()))
    tried = made_up([pic[f] for f in have], regs, moves, pairs, own, width, jobs, ffmpeg)
    with np.errstate(all='ignore'):
        ground = np.nan_to_num(np.nanmedian(np.array(ground), axis=0), nan=np.inf) if ground else np.full(slots, np.inf)
    per = max(12, int(round(float(track.get('fps') or 24.0))))        # a stretch: about a second of steps
    for ri, reg in enumerate(src):
        travels = regs[ri].get('win') is not None
        got = np.full((slots, moves.shape[2]), np.nan)
        for i in pairs:
            got[have[i] - have[pairs[0]]] = moves[i, ri]
        meas = got[:, :2]
        st = lambda d, key: _steps_px(d[key], have, pairs, where, k, slots) if d.get(key) else None
        p0, pf, pc = st(reg, 'data'), st(reg, 'file'), st(reg, 'data_cam')
        if pc is None:
            pc = p0
        by_camera = pc - p0                                # what the camera's own move adds to the data's here
        inner = reg.get('inner') if travels else None
        # the saved file against the data through the same camera, wherever the track has both paths: no picture is read
        both = [('the middle of the thing' if travels else 'the points on the thing' if reg.get('stands') else 'the points of this region', reg, pf, pc)]
        # the data's own steps, the camera held still, through the data's camera (the track's `still_cam`), where the track has them
        own0 = lambda d: _own_px(d['still_cam']['data'], have, pairs, where, k, slots) if isinstance(d.get('still_cam'), dict) and d['still_cam'].get('data') else None
        o0, o0_surface = own0(reg), None
        if reg.get('middle'):
            mm = reg['middle']
            both.append(('the middle of the thing', mm, st(mm, 'file'), st(mm, 'data_cam' if mm.get('data_cam') else 'data')))
        paired = 'all of it, against its middle' if travels else 'the box, against its points'
        read = meas                                        # what of the picture is held to the prediction
        mine = meas - by_camera                            # the picture less the camera's own move: to be held to the data alone
        sp = reg.get('spread')
        way, nosize = None, ''
        if travels:
            # A thing is held to the data in two ways, and each carries what the data's own geometry says it cannot
            # know. All of it against the points on its surface: they lie where the picture shows it (nearer than
            # its middle), but they are one step only where they move alike (`spread`) and together (`scatter`: a
            # ball that rolls turns them away). Its edge alone against its middle: the outline goes with the thing
            # however its surface turns, but it may lie nearer or farther than the middle (`depth`), and it is a
            # reading of its own only where all of it reads the same. The way that is known better is used.
            def trial(c7, c9, c10):                        # the made-up steps as one reading returned them: (size, agreement)
                if got.shape[1] <= c10:
                    return None
                tr = got[np.isfinite(got[:, c10])]
                if len(tr) < 6 or not tr[:, c10].sum() > 0:
                    return None
                return float(tr[:, c9].sum() / tr[:, c10].sum()), float(2 * tr[:, c9].sum() / (tr[:, c7].sum() + tr[:, c10].sum()))
            sf = reg.get('surface') or {}
            ways, why_not = [], []
            if sf.get('data') and sf.get('file'):
                s0, sfl = st(sf, 'data'), st(sf, 'file')
                scm = st(sf, 'data_cam') if sf.get('data_cam') else s0
                both.append(('the points on its surface', sf, sfl, scm))
                o0_surface = own0(sf)
                mS = meas - (scm - s0)
                gS, seS = _size(mS, s0)
                if gS is not None and seS is not None and sf.get('spread') and sf.get('scatter') is not None:
                    ways.append(dict(paired='all of it, against the points on its surface', read=meas, mine=mS, p0=s0, pf=sfl, pc=scm, g=gS, trial=trial(7, 9, 10),
                                     band={'the steps themselves': 3.0 * seS,
                                           'its points are predicted to move unlike each other': 0.5 * (float(sf['spread'][1]) - float(sf['spread'][0])),
                                           'its points are predicted to go their own ways': float(sf['scatter'])}))
                else:
                    why_not.append('all of it could not be held to the points on its surface (too few steps read, or the points do not move)')
            else:
                why_not.append('the rays to it do not all meet it (something stands before it): it has no surface of its own to be held to')
            edge_mid = got[:, 3:5] - by_camera
            gM, seM = _size(edge_mid, p0)
            dp = reg.get('depth')
            wr = [w[2] for w in regs[ri]['win'] if w is not None]
            cell = 2.0 * float(np.median(wr)) * k / float(regs[ri]['side']) if wr else 0.0
            quarters = []                                  # its edge quarter by quarter, as a region that stands is read in its four quarters
            if got.shape[1] >= 22:
                for q in range(4):
                    gq, sq = _size(got[:, 14 + 2 * q:16 + 2 * q] - by_camera, p0)
                    if gq is not None and sq is not None:
                        quarters.append((gq, sq))
            if cell < _SOFT:
                why_not.append('its outline is finer than the reader is soft (a ray every %s px, the reader %s px): its edge is no reading of its own' % (num(cell, 2), num(_SOFT, 2)))
            elif gM is None or seM is None or not dp:
                why_not.append('its edge alone could not be held to its middle (too few steps read%s)' % ('' if dp else ', or how deep it reaches is not known'))
            elif len(quarters) < 3:
                why_not.append('its edge could be read in %d of its four quarters only: whether something else moves at its outline is not known' % len(quarters))
            else:
                ways.append(dict(paired='its edge, against its middle', read=got[:, 3:5], mine=edge_mid, p0=p0, pf=pf, pc=pc, g=gM, trial=trial(11, 12, 13),
                                 band={'the steps themselves': 3.0 * seM,
                                       'the quarters of its edge read apart': float(np.sqrt(max(0.0, np.var([g for g, _ in quarters], ddof=1) - np.mean([s * s for _, s in quarters])))),
                                       'its outline lies nearer or farther than its middle': max(abs(float(dp[0]) - 1.0), abs(float(dp[1]) - 1.0))}))
            for w in ways:
                if w['trial'] is not None:                 # what the reader misses of a made-up step it may miss of the film's
                    w['band']['what the reader misses of a made-up step'] = abs(w['trial'][0] - 1.0)
                w['known'] = float(np.sqrt(sum(v * v for v in w['band'].values())))
            if len(ways) == 2:                             # two readings of one thing: what they are apart beyond their bands is in neither
                gap = abs(ways[0]['g'] - ways[1]['g']) - ways[0]['known'] - ways[1]['known']
                if gap > 0:
                    for w in ways:
                        w['band']['its two readings apart beyond their bands'] = gap
                        w['known'] = float(np.hypot(w['known'], gap))
            if ways:
                way = min(ways, key=lambda w: w['known'])
                paired, read, mine, p0, pf, pc = way['paired'], way['read'], way['mine'], way['p0'], way['pf'], way['pc']
                by_camera = pc - p0
                if way['paired'] == 'all of it, against the points on its surface':        # held to the points on its surface: their own steps
                    o0 = o0_surface
            else:
                nosize = '; '.join(why_not)
        moved = []                                         # what the file does to this otherwise than the data, in words
        beside = {}                                        # with on_path: how far the file puts a named thing beside the data's path (px, frames, most)
        own_moves = own_step = None                        # does the data change this row's own steps (the camera held still), and by how much, px
        reach = [None if w_ is None else w_[2] for w_ in reg['window']['file']] if travels else None
        for bi_, (what_, d_, f_, c_) in enumerate(both):
            if f_ is not None and c_ is not None:
                inp = _in_picture(d_, track['size'], reach)        # only where the file or the data has it in the picture
                at = np.zeros(slots, bool)
                for i in pairs:
                    at[have[i] - have[pairs[0]]] = inp[where[have[i]]] or inp[where[have[i + 1]]]
                there = lambda path: [q if on else None for q, on in zip(path, inp)] if path else path
                said = _exact(np.where(at[:, None], f_, np.nan), np.where(at[:, None], c_, np.nan), there(d_.get('file')),
                              there(d_.get('data_cam') or d_.get('data')), k, max_lag, per, have[pairs[0]],
                              path=frames if on_path and what_ == 'the middle of the thing' and str(reg.get('what') or '').startswith('target') else None,
                              found=beside)
                moved += ['%s: %s' % (what_, r_) for r_ in said]
                # the same with the camera held still for every step (the track's `still_cam`): the thing's own motion, the limits as shares of it
                sc_ = d_.get('still_cam') if isinstance(d_.get('still_cam'), dict) else {}
                if sc_.get('file') and (sc_.get('data_cam') or sc_.get('data')):
                    ds_ = sc_.get('data_cam') or sc_['data']
                    co_ = np.where(at[:, None], _own_px(ds_, have, pairs, where, k, slots), np.nan)
                    said_own, moves_ = _exact_own(np.where(at[:, None], _own_px(sc_['file'], have, pairs, where, k, slots), np.nan), co_,
                                                  there(d_.get('file')), there(d_.get('data_cam') or d_.get('data')), ds_, k, max_lag, per, have[pairs[0]])
                    moved += ['%s, the camera held still: %s' % (what_, r_) for r_ in said_own if r_ not in said]
                    if bi_ == 0:
                        own_moves = moves_
                        fin_ = co_[np.isfinite(co_).all(axis=1)]
                        own_step = float(np.sqrt(((fin_ - fin_.mean(axis=0)) ** 2).sum(axis=1).mean())) if len(fin_) >= 6 else None
        cd, cf = compare(mine, p0, max_lag), compare(read, pf, max_lag)
        e = pf - pc                                        # what the file adds to the things themselves
        ok3 = np.isfinite(e).all(axis=1) & np.isfinite(p0).all(axis=1)
        add = None
        if ok3.sum() >= 6:
            e0, d0 = e[ok3] - e[ok3].mean(axis=0), p0[ok3] - p0[ok3].mean(axis=0)
            rms = float(np.sqrt((e0 ** 2).sum(axis=1).mean()))
            if rms >= 0.02:
                add = dict(rms=rms, data=float(np.sqrt((d0 ** 2).sum(axis=1).mean())))
        cft = compare(mine, p0 + e, max_lag) if add else cd        # the picture against the file's things
        a, af, aft, gain = cd.get('agreement'), cf.get('agreement'), cft.get('agreement'), cd.get('gain')
        size_, se = _size(mine, p0)
        band = {}                                          # what the band of the size is made of, each part by its name
        apart, unlike = None, 0.5 * (float(sp[1]) - float(sp[0])) if sp and not travels else 0.0
        if way:
            band = dict(way['band'])
            apart, unlike = band.get('the quarters of its edge read apart'), band.get('its points are predicted to move unlike each other', 0.0)
        elif not travels:
            if se is not None:
                band['the steps themselves'] = 3.0 * se
            quarters = []
            for q in range(4):
                gq, sq = _size(got[:, 3 + 2 * q:5 + 2 * q] - by_camera, p0)
                if gq is not None and sq is not None:
                    quarters.append((gq, sq))
            apart = float(np.sqrt(max(0.0, np.var([g for g, _ in quarters], ddof=1) - np.mean([s * s for _, s in quarters])))) if len(quarters) >= 3 else 0.0
            if apart:
                band['its four quarters read apart'] = apart
            if unlike:
                band['its points are predicted to move unlike each other'] = unlike
        seen0 = p0[np.isfinite(p0).all(axis=1)]             # led by what the data predicts here, whether or not the picture could be read
        led = bool(len(seen0) >= 6 and (np.std(seen0, axis=0) >= 0.02).any()) or bool(travels and inner is not None and inner * k >= 0.02)
        alike = float(np.nanmedian(got[:, 2])) if np.isfinite(got[:, 2]).any() else 0.0
        why, votes = '', None
        made = made_a = limit = shown_ok = None             # is the reader shown to return a made-up step of this size on these frames?
        if travels:                                        # a thing in its own window: how much of it could be read, and when it passes its places
            rad = np.array([np.nan if w is None else w[2] for w in regs[ri]['win']], np.float64) * k
            rr = np.full(slots, np.nan)
            for i in pairs:
                rr[have[i] - have[pairs[0]]] = rad[i]
            far = np.sqrt((pc ** 2).sum(axis=1))
            around = np.array([ground[max(0, s - _EV_AROUND):s + _EV_AROUND].sum() for s in range(slots)])
            tells = np.isfinite(got[:, 5]) & np.isfinite(far) & (far >= np.maximum(2.0, rr))       # it leaves its own place within two frames
            tells &= around < np.where(np.isfinite(rr), rr, 0.0)       # and the picture around it stands meanwhile: else the place has no picture of its own
            stands = tells & (got[:, 6] >= STANDS)
            votes = dict(used=int((got[:, 8] == 1.0).sum()), measured=int(np.isfinite(read).all(axis=1).sum()), places=int(tells.sum()), seen=int(stands.sum()),
                         when=float(np.median(got[stands, 5])) if stands.sum() >= 8 else None,
                         when_band=3.0 * 1.2533 * float(np.std(got[stands, 5], ddof=1)) / float(np.sqrt(stands.sum())) if stands.sum() >= 8 else None)
            if way and way['trial'] is not None:            # the made-up steps as the reading in use returned them
                made, made_a = way['trial']
                shown_ok = bool(made_a >= SAME and GAIN[0] <= made <= GAIN[1])
        elif ri in tried:                                  # made-up steps of its own size, and of the sizes proofsee tries, on its own frames
            limit = tried[ri]['limit']
            at = [r for r in tried[ri]['sizes'] if abs(r['size'] - own[ri]) < 1e-9]
            if at:
                made, made_a = at[0]['gain'], at[0]['agreement']
                shown_ok = bool(at[0]['ok'] and limit is not None and limit <= own[ri])
                band['what the reader misses of a made-up step'] = abs(made - 1.0)      # ... it may miss of the film's
        known = (way['known'] if way else None) if travels else float(np.sqrt(sum(v * v for v in band.values()))) if se is not None else None
        # ---- the three readings, each with how far it is known. A pass is earned: the lag, the size and (of a thing)
        # the place each lie inside their limit with their band; a reading beyond its limit with its band is the
        # failure it names; anything else cannot be told. The same reading, with its band, decides either way.
        told = shown_ok is True and gain is not None and known is not None and not (not travels and unlike > TELLS)
        size_out = told and cd['corr'] is not None and cd['corr'] >= SAME and (gain + known < GAIN[0] or gain - known > GAIN[1])
        size_in = told and GAIN[0] < gain - known and gain + known < GAIN[1]
        followed = not travels or (votes['used'] >= 8 and votes['measured'] >= HELD * votes['used'])
        lags = []                                          # (frames late, band, correlation there, of what) from the steps: the whole shot, then second by second
        # (a region whose points are predicted to move unlike each other has no one motion: the one shift the reader returns is a mean of them
        # whose share of the predicted step changes as what is in the box changes, and within a second of steps that change evenly that
        # reads as a lag: such a region is asked for the whole shot only)
        if led and a is not None and followed:
            got_l = _lag(mine, p0, max_lag)
            if got_l[0] is not None:
                lags.append(got_l + ('the whole shot',))
            fin = np.flatnonzero(np.isfinite(mine).all(axis=1) & np.isfinite(p0).all(axis=1))
            if len(fin) >= 2 * per and (travels or unlike <= TELLS):       # every step read lies in one stretch of about a second
                cuts = np.linspace(0, len(fin), len(fin) // per + 1).astype(int)
                for lo_, hi_ in zip(cuts[:-1], cuts[1:]):
                    lo, hi = int(fin[lo_]), int(fin[hi_ - 1]) + 1
                    got_l = _lag(mine[lo:hi], p0[lo:hi], max_lag, blocks=8)
                    if got_l[0] is not None:
                        lags.append(got_l + ('frames %d to %d' % (have[pairs[0]] + lo, have[pairs[0]] + hi),))
        whole = lags[0] if lags and lags[0][3] == 'the whole shot' else None
        beyond = [x for x in lags if abs(x[0]) - x[1] > LATE and x[2] >= FOLLOWS]
        s_in = whole is not None and abs(whole[0]) + whole[1] < LATE                  # the whole shot (a stretch can only say it is beyond: see `beyond`)
        arrive = (votes['when'], votes['when_band']) if travels and votes['when'] is not None else None
        a_out = arrive is not None and abs(arrive[0]) - arrive[1] > LATE
        a_in = arrive is not None and abs(arrive[0]) + arrive[1] < LATE
        time_out = (bool(beyond) and not a_in) or (a_out and not s_in)
        time_in = (s_in or a_in) and not beyond and not a_out
        # what the reader may miss of every step alike: the band of the size without what the steps' own scatter gives (that is in _place() itself)
        alike_all = float(np.sqrt(sum(v * v for n_, v in band.items() if n_ != 'the steps themselves')))
        # the place is read where the steps are read: an agreement of SAME with the data's (a steady drift leaves that as it is)
        place = _place(mine, p0, size_band=alike_all, shown=pc) if travels and led and a is not None and a >= SAME and told and followed else None
        told_lag = '%s frames, known to +-%s' % (num(whole[0], 2), num(whole[1], 2)) if whole else 'not read'
        told_size = 'the size reads %s, known to +-%s (%s)' % (num(gain, 3), '?' if known is None else num(known, 2),
                                                             '; '.join('%s +-%s' % (n_, num(v_, 2)) for n_, v_ in sorted(band.items(), key=lambda x: -x[1])[:3]))
        told_place = lambda: 'it leaves the path the data gives it: %s px (root mean square over a stretch read without a gap), known to +-%s; the limit is %s px (ADDED of how ' \
                             'far the data moves it about its mean place)' % (num(place['drift'], 3), num(place['band'], 3), num(place['limit'], 3))
        if rolls and led:
            verdict, ok, why = 'cannot be told', None, 'the shutter of this file rolls (%s): each line is exposed at another moment, which the prediction does not follow' % exposure.get('rolling')
        elif not led and af is None:
            verdict, ok = 'nothing to compare', None
        elif not led:
            verdict, ok = ('moved, and not by the data', None) if af >= FOLLOWS else ('does not follow', None)
        elif (add and add['rms'] >= ADDED * add['data']) or (add and aft is not None and a is not None and aft >= FOLLOWS > a) or moved:
            verdict, ok, why = 'moved by something else', False, '; '.join(moved)
        elif travels and votes['used'] < 8:
            verdict, ok, why = 'cannot be told', None, 'the thing is seen in %d pairs of frames only' % votes['used']
        elif time_out:
            verdict, ok = "the data's motion at another time", False
            why = '; '.join(['its steps come %s frames late, known to +-%s (%s)' % (num(x[0], 2), num(x[1], 2), x[3]) for x in beyond[:2]] + (
                ['it passes the places the data gives it %s frames %s, known to +-%s (seen passing %d of %d places)' % (
                    num(abs(arrive[0]), 2), 'late' if arrive[0] > 0 else 'early', num(arrive[1], 2), votes['seen'], votes['places'])] if a_out else []))
        elif not followed:
            verdict, ok, why = 'cannot be told', None, 'the window that travels with the data shows the same picture from one frame to the next in only %d of the ' \
                                                      '%d pairs in which the thing should be seen: it is not followed there (hidden by what the rays do not meet, too ' \
                                                      'faint, or not where the data puts it)' % (votes['measured'], votes['used'])
        elif a is None:
            verdict, ok, why = 'cannot be told', None, 'too few steps could be measured (%s)' % cd.get('n')
        elif beyond or a_out:                              # one reading of the time beyond its limit, and the other inside
            verdict, ok = 'cannot be told', None
            why = 'two readings of the time disagree: its steps %s; the places it passes %s frames late, known to +-%s' % (
                '; '.join('%s frames late +-%s (%s)' % (num(x[0], 2), num(x[1], 2), x[3]) for x in (beyond or lags)[:2]) or 'not read',
                '-' if arrive is None else num(arrive[0], 2), '-' if arrive is None else num(arrive[1], 2))
        elif size_out:
            verdict, ok, why = "the data's motion at another size", False, told_size
        elif place is not None and place['out']:
            verdict, ok, why = "the data's motion at another place", False, told_place()
        elif a >= SAME and size_in and time_in and (not travels or (place is not None and place['inside'] and place['covered'] >= HELD * votes['used'])):
            verdict, ok = 'goes with the data', True
            why = 'on time: %s' % ('it passes the places the data gives it %s frames late, known to +-%s (%d places)' % (
                num(arrive[0], 2), num(arrive[1], 2), votes['seen']) if a_in and not s_in else 'its steps come ' + told_lag)
        elif not travels and unlike > TELLS:
            verdict, ok, why = 'cannot be told', None, 'the points of this region are predicted to move unlike each other (%s to %s of its path: things that turn, or ' \
                                                      'move against each other): there is no one motion to hold the picture to' % (num(sp[0], 2), num(sp[1], 2))
        elif travels and way is None:
            verdict, ok, why = 'cannot be told', None, 'its size is not read: ' + nosize
        elif shown_ok is not True:                         # no size, right or wrong, where the reader is not shown to read one
            verdict, ok = 'cannot be told', None
            why = 'the reader could not be tried on made-up steps here (too few pairs it reads)' if made is None else (
                'a made-up step of %s painted on these frames is read at %s of its size (agreement %s)%s: the reader is not shown to tell a size here' % (
                    'what a size wrong by %s would leave in the window' % num(TELLS, 2) if travels else 'this size (%s px)' % num(own[ri], 3),
                    num(made, 3), num(made_a, 3),
                    '' if travels else '; it reads rightly from %s px a step' % num(limit, 2) if limit is not None else '; no size tried is read rightly'))
        elif cd['corr'] is not None and cd['corr'] >= SAME and not size_in:
            verdict, ok, why = 'cannot be told', None, '%s: that lies neither inside %s to %s nor outside it together with its band' % (told_size, num(GAIN[0], 2), num(GAIN[1], 2))
        elif a >= SAME and not time_in:
            verdict, ok, why = 'cannot be told', None, 'whether it is on time is not told: its steps come %s%s (the limit is %s)%s' % (
                told_lag, ''.join('; %s frames +-%s (%s)' % (num(x[0], 2), num(x[1], 2), x[3]) for x in lags[1:] if abs(x[0]) + x[1] >= LATE)[:160], num(LATE, 2),
                '' if not travels else '; the places it passes: %s' % ('none where the picture around it stands' if arrive is None else
                                                                     '%s frames late, known to +-%s' % (num(arrive[0], 2), num(arrive[1], 2))))
        elif a >= SAME:
            verdict, ok, why = 'cannot be told', None, 'whether it keeps to the data\'s path is not told: %s' % (
                'no stretch of %d pairs is read without a gap' % 8 if place is None else
                'it is %s px off over a stretch, known only to +-%s, and the limit is %s px; %d of %d pairs lie in stretches read without a gap' % (
                    num(place['drift'], 3), num(place['band'], 3), num(place['limit'], 3), place['covered'], votes['used']))
        elif cd['corr_at_lag'] >= PARTLY:
            verdict, ok, why = 'cannot be told', None, 'follows in part: correlation %s at the best lag and size, under SAME' % num(cd['corr_at_lag'], 2)
        else:
            verdict, ok, why = 'cannot be told', None, 'does not follow: the region changes in a way a shift does not describe, or the motion is under what the picture shows ' \
                                                      '(measured %s px a step against %s predicted)' % (num(cd.get('rms_measured'), 3), num(cd.get('rms_predicted'), 3))
        things = reg.get('things') or {}
        # a named thing that is read in the box that stands, and none of whose rays meet it (the track's `own`): what the
        # box shows is something else. That can fail the shot as any region can; it is never the thing going with the data
        not_it = bool(str(reg.get('what') or '').startswith('target') and not travels and reg.get('own') is False)
        if not_it and ok is not False:
            verdict, ok = 'cannot be told', None
            why = 'the rays to the thing the contract names do not meet it: what this box shows is %s, and that is not the thing%s' % (
                ', '.join(sorted(things, key=lambda n_: -things[n_])[:4]) or 'nothing that is followed', '' if not why else ' (of what it shows: %s)' % why[:200])
        elif not_it:
            why = 'the rays to the thing the contract names do not meet it; of what this box shows instead: %s' % why
        led = led or not_it                                # whether the data moves a thing that is not seen is not known: it is owed a verdict as one that is moved
        # a region is not predicted from what the picture may not show: where fewer than PARTLY of the points it is predicted from lie on a
        # surface that shows itself for sure (the others on one whose material mixes in a see-through shader: the picture may show what is
        # behind it, and the file does not say how much), the picture is not held to this prediction, right or wrong. What the file does
        # against the data (exact, no picture) stands.
        su = reg.get('sure') if isinstance(reg.get('sure'), dict) else None
        veiled = bool(su and su.get('points') and float(su.get('sure') or 0) < PARTLY * float(su['points']))
        if veiled and led and verdict != 'moved by something else':
            verdict, ok = 'cannot be told', None
            why = 'only %d of the %d points this row is predicted from (%s of the region) lie on a surface that shows itself for sure; the others lie on %s, ' \
                  'whose material may show what is behind it (it mixes in a see-through shader, and the file does not say how much of the picture is the ' \
                  'surface): a region is not predicted from what may fill so little of it%s' % (
                      int(su.get('sure') or 0), int(su['points']), num(float(su.get('sure') or 0) / float(su['points']), 2),
                      ', '.join((su.get('veiled') or [])[:3]) or 'such a surface', '' if not why else ' (read against it: %s)' % why[:160])
        # What a named thing's readings inside their limits do not show, so that this row passes no named thing: they
        # show that the picture goes along the path the data gives the thing, through the camera of the file, step
        # by step. First what holds of every thing: the steps do not say WHERE it is (a thing that stands a fixed way
        # off its place in every frame has the same steps), and which body and which part of its motion they are is
        # read only as far as the five cases below go; the pass of a thing is owed to its places in the render itself.
        # Then five cases the row can name, each with what it is owed instead. Where the data does not change the thing's own
        # steps (the camera held still: `still_cam`), what goes along that path is the camera's travel, and no limit
        # is a share of nothing: the thing itself is not told. Where a camera's travel is part of its steps, the
        # readings must hold for the thing's own motion too, the camera's part taken out of both sides. And where the
        # data moves other things in the shot as well, another of them on this path would read the same: which body
        # is shown is not read by this row. And a fourth: where the data moves the thing through more than one owner
        # of channels, one upon the other (itself and what carries it, or two things that carry it: the track's
        # `moved_by`), "the camera held still" leaves the carrier's motion in the thing's own steps, and a part that
        # comes late under a carrier that is on time is inside every limit as a share of the two together: which of
        # them is late is not read. And a fifth: one owner may hold two parts of the motion and more (two channels on
        # one object, a channel and a driver from a led value: the track's `moved_parts`), and a small part that comes
        # late beside a large one that is on time is inside every limit in the same way: which part is late is not
        # read. Each way the row says what it read and gives no verdict of the thing; a failure
        # stands as it is, and none of this makes one.
        own_still = own_untold = which = carried = parted = follows_path = reads_inside = False
        own_read = None
        if str(reg.get('what') or '').startswith('target') and ok is True:
            n_others = int(reg.get('others_n') or 0)
            earned = _own_earned(mine, p0, o0, pc, alike_all, travels, max_lag) if o0 is not None and own_moves else None
            if earned is not None:
                own_read = earned[1]
            if own_moves is False:
                own_still = follows_path = True
                verdict, ok = 'cannot be told', None
                why = 'the data does not move it by itself here: with the camera held still its steps change by less than 0.02 px, and what moves it in the ' \
                      'picture is the camera\'s travel. The picture goes with that (%s); of the thing\'s own motion it says nothing' % why[:160]
            elif earned is not None and not earned[0]:
                # A pass is earned on the thing's own motion as well: the readings that passed are shares of the steps in the picture,
                # the camera's travel included (_own_earned). This takes a pass away and never makes a failure.
                own_untold = follows_path = True
                verdict, ok = 'cannot be told', None
                why = 'goes with the data in the picture, the camera\'s travel included (%s); with the camera\'s part (%s px a step) taken out of both, ' \
                      'its own motion is not told: %s' % (why[:120], num(own_read['camera_part'], 3), '; '.join(earned[2]))
            elif n_others >= 1:
                which = follows_path = True
                verdict, ok = 'cannot be told', None
                why = 'goes with the data\'s path; which body is not read: the data moves %d other thing%s in this shot (%s), and another of them on this ' \
                      'path would read the same (%s)' % (n_others, '' if n_others == 1 else 's', ', '.join(str(n_) for n_ in (reg.get('others') or [])[:4]), why[:160])
            elif int(reg.get('moved_by_n') or 0) >= 2:
                carried = follows_path = True
                verdict, ok = 'cannot be told', None
                why = 'goes with the data\'s path; which of the things that move it is late is not read: the data moves it by %s (%s)' % (
                    ' upon '.join(str(n_) for n_ in (reg.get('moved_by') or [])[:4]), why[:160])
            elif int(reg.get('moved_parts_n') or 0) >= 2:
                parted = follows_path = True
                verdict, ok = 'cannot be told', None
                why = 'goes with the data\'s path; which part of its motion is late is not read: the data moves it through %d parts (%s), and a small ' \
                      'part that comes late beside a large one that is on time is inside every limit (%s)' % (
                          int(reg['moved_parts_n']), '; '.join(str(n_) for n_ in (reg.get('moved_parts') or [])[:4]), why[:160])
            else:                                          # every reading inside its limit with its band, one body, one owner, one part: the most this row says
                reads_inside = follows_path = True
                verdict, ok = 'cannot be told', None
                why = 'goes with the data\'s path, step by step (%s); where the thing is, which body it is and which part of its motion comes when ' \
                      'are not read by this row: it passes no thing by itself' % why[:160]
        # A case of another kind: a named thing whose objects the data does not move by themselves (the data's side has them
        # standing: the row is not `led`, with nothing to compare or only the file moving it; or what moves it in the picture
        # is the camera's travel alone, `own_moves` False), while the data leads what changes its SHAPE (the track's
        # `shaped_by`). The tracker follows a thing by the placement of its objects alone, so the data's side stands
        # whatever its mesh does, and "the data moves no thing the contract names" or "the data does not move it by itself"
        # would be said of a thing the data does move. The row says what leads the shape, by name, and that it does not
        # follow it (`shape_led`); the thing is owed. Nothing is measured: whether the shape moves in this shot is not
        # known (a led value that does not change here still reads so: the strict side). This takes no verdict away and
        # makes none: it speaks only where the row has none (`ok` None), and a failure of such a row stands as it was.
        n_shapes = int(reg.get('shaped_by_n') or 0) if str(reg.get('what') or '').startswith('target') else 0
        geo = track['regions'][ri].get('geometry') if isinstance(track['regions'][ri].get('geometry'), dict) else None      # `proof_geometry`: what the track followed by its geometry
        if geo and reg.get('stands'):                      # (read from its surface's entry: what leads its shape is on the track's own row)
            reg = dict(reg, shaped_by=track['regions'][ri].get('shaped_by'), shaped_by_n=track['regions'][ri].get('shaped_by_n'))
            n_shapes = int(reg.get('shaped_by_n') or 0)
        shape_led, object_reads = bool(n_shapes >= 1 and (not led or own_moves is False)), None
        # Withheld: the three failures this row gives a RIGHT film of such a thing. Under a camera that travels its window
        # goes along the path of the thing's OBJECT and its steps are held to the object's steps, while the picture shows
        # its mesh where the data's shape puts it. So "the data's motion at another place", "at another size" and "at
        # another time" are said of a thing that is where the data has it (made films: 13.9 px, known to +-9.29, against
        # a limit of 4 px; a size of 1.19, known to +-0.058; where the data's shape gives the camera's last step back the
        # mesh is seen where its object was a frame earlier: 1 frame late, known to +-0.021, over the whole shot). Where
        # these are the row's only failures (the row is led, its object does not move by itself, and the chain above
        # came past "moved by something else"; after the time the chain has no failure but the size and the place), the
        # thing reads the telling with no verdict, each withheld comparison after it by name with what it read, and is
        # owed its places in the render itself. Never a pass. "Moved by something else" on such a row stands (exact, by
        # the object's placement), a jump that the regions say together stands (_jumps(), below: frames missing from
        # the pictures or shown again), a failure of what a box shows whose rays do not meet the thing stands (`not_it`:
        # that is not the thing's shape), and so do these three on a thing whose shape the data does not lead.
        withheld = []
        if shape_led and not not_it and ok is False and verdict in ("the data's motion at another time", "the data's motion at another size",
                                                                    "the data's motion at another place") \
                and not (geo and geo.get('follows')):      # (`proof_geometry`: a thing followed by its geometry is held to its own shape, and its failure stands)
            withheld = ([("the data's motion at another time", why)] if verdict.endswith('time') else []) + (
                [("the data's motion at another size", told_size)] if size_out else []) + (
                [("the data's motion at another place", told_place())] if place is not None and place['out'] else [])
        if shape_led and (ok is None or withheld):
            object_reads = verdict
            of_object = '' if verdict == 'nothing to compare' else '; of its object this row reads: %s%s' % (verdict, ': %s' % why[:160] if why else '')
            if withheld:
                of_object = '; of its object this row reads: %s (withheld, not a failure: the picture shows its shape, and the path and the steps it is ' \
                            'held to here are its object\'s)' % '; '.join('%s: %s' % kw for kw in withheld)
            verdict, ok = 'cannot be told', None
            why = 'the data leads %d thing%s that change%s its shape (%s) and does not move where its object is; this proof follows a thing by ' \
                  'the placement of its object alone, so how the data moves this thing is not read here (whether its shape moves in this ' \
                  'shot is not measured)%s' % (n_shapes, '' if n_shapes == 1 else 's', 's' if n_shapes == 1 else '',
                                               '; '.join(str(n_) for n_ in (reg.get('shaped_by') or [])[:4]), of_object)
            if geo:                                        # `proof_geometry` was asked: what it followed of the thing, added to the words above
                sh_ = geo.get('shape') or {}
                why += '; by its geometry as evaluated at every state ("proof_geometry") %s' % (
                    'it is followed (the data\'s side moves a corner of its box %s px in its own axes), and what this row holds of it (its middle; '
                    'the points on its surface where its middle stands) does not move by the data%s: what its shape does about its middle is '
                    'not read' % (num(sh_.get('data'), 3), '' if not led else ' with the camera held still') if geo.get('follows') else
                    'it is not followed either: %s' % (
                        'the file alone changes the shape of %s (%s px in its own axes, where the data\'s side moves it by less than %s px), which is not '
                        'the data\'s' % (', '.join(str(n_) for n_ in geo['beside'][:3]), num(geo.get('beside_px'), 3), num(geo.get('moves'), 2)) if geo.get('beside') else
                        'the surface of %s is not the same surface at every state' % ', '.join(str(n_) for n_ in geo['lost'][:3]) if geo.get('lost') else
                        'the data\'s side moves no corner of its box in its own axes in this shot (%s px; the file\'s side %s px; from %s px on it is '
                        'followed)' % (num(sh_.get('data'), 3), num(sh_.get('file'), 3), num(geo.get('moves'), 2))))
        needs = None                                       # what would settle a named thing this row cannot tell, for whoever has another instrument
        if str(reg.get('what') or '').startswith('target') and ok is None and (led or shape_led):
            needs = (None if shape_led else 'a box of its own in which the rays meet it' if not_it else None if rolls else      # (its shape: the render's places alone)
                     'what the picture shows where the thing is, surface by surface' if veiled else
                     'which body the picture shows on this path, body by body' if which else
                     'its place against its carrier\'s, body by body' if carried else
                     'a shot in which the data moves the thing by itself' if own_still else None if reads_inside or parted else
                     'more of its own motion in the picture (farther by itself, or under a camera that travels less)' if own_untold else
                     'a view in which it is in the picture and not hidden, and in which its pattern does not turn under it faster than the reader '
                     'follows (%s px a frame)' % num(FITS, 2) if travels and not followed else
                     'its parts named one by one (a target for each)' if not travels and unlike > TELLS else
                     'more of its motion in the picture (more frames in which it moves, or a larger picture of it)')
            needs = (needs + ', or ' if needs else '') + 'its places in the render itself, from render passes (the render against the data, "proof_truth")'
        resolves = None if not (known and cd.get('rms_predicted')) else float(cd['rms_predicted'] * np.sqrt(2.0) * known / TELLS)
        res['rows'].append(dict(region=ri + 1, box=[round(float(v), 3) for v in reg['box']], what=reg.get('what') or '', travels=travels,
                                things=', '.join(sorted(things, key=lambda k: -things[k]))[:60], led=led,
                                peak=alike, corr=cd.get('corr'), agreement=a, gain=gain, known=known, se=se, apart=apart, unlike=unlike, resolves=resolves,
                                made=made, made_agreement=made_a, limit=limit, instrument='a window that travels with it' if travels else 'the box that stands',
                                paired=paired, band=dict(band), exact=list(moved), depth=reg.get('depth') if travels else None, not_it=not_it, needs=needs,
                                sure=su, veiled=veiled, own_moves=own_moves, own_step=own_step, others=reg.get('others'), others_n=reg.get('others_n'),
                                follows_path=follows_path, reads_inside=reads_inside, which_body=which, moved_by=reg.get('moved_by'),
                                moved_by_n=reg.get('moved_by_n'), which_late=carried,
                                moved_parts=reg.get('moved_parts'), moved_parts_n=reg.get('moved_parts_n'), which_part=parted,
                                shaped_by=reg.get('shaped_by'), shaped_by_n=reg.get('shaped_by_n'), shape_led=shape_led, object_reads=object_reads,
                                withheld=[k_ for k_, _ in withheld],
                                own_read=own_read,
                                late=None if whole is None else whole[0], late_known=None if whole is None else whole[1],
                                late_by_stretch=[[round(float(x[0]), 3), round(float(x[1]), 3), x[3]] for x in lags[1:]],
                                arrives=None if arrive is None else [arrive[0], arrive[1]], place=place,
                                corr_at_lag=cd.get('corr_at_lag'), lag=cd.get('lag_fine'), lag_frames=cd.get('lag_fine'),
                                scale=cd.get('scale'), corr_file=cf.get('corr'), agreement_file=af, added=add and add['rms'],
                                camera_adds=_rms2(by_camera - np.nanmean(by_camera, axis=0)) if np.isfinite(by_camera).any() else None,
                                rms_measured=cd.get('rms_measured'), rms_predicted=cd.get('rms_predicted'), rms_left=cd.get('left'), votes=votes,
                                verdict=verdict, ok=ok, why=why, _meas=mine, _pred=p0, _read=read, _full=pc))
        if on_path:                                        # plain numbers: px (root mean square), the most in one frame, the frames it is known in
            res['rows'][-1].update(beside_path=beside.get('px'), beside_path_most=beside.get('most'), beside_path_frames=beside.get('frames'))
        if geo:                                            # said only where it was asked for: without it the row is as it was, key for key
            res['rows'][-1].update(geometry=geo, by_geometry=bool(geo.get('follows')), geometry_px=(geo.get('shape') or {}).get('data'))
    rows = res['rows']
    for hit in _jumps(rows, have[pairs[0]]):               # frames missing from the pictures, or shown twice: said by the regions together
        for r, (lo, hi, frames_, band_) in hit['rows']:
            if r['ok'] is False:
                continue
            at = [have[pairs[0]] + lo, have[pairs[0]] + hi + 1]
            r.update(ok=False, verdict="the data's motion at another time", jump=dict(frames=at, by=frames_, known=band_, regions=hit['apart'], of=hit['of']),
                     why=('between frames %d and %d what this region shows %s, known to +-%s frames, and the steps beside it do not give that back: from there on '
                          'the picture is that much %s the data. %d of the %d regions that show other parts of the picture and could tell it say the same of the '
                          'same frames%s' % (
                              at[0], at[1], 'goes on to where the data has it %s frames later (as it does where frames are missing from the pictures)' % num(frames_, 3)
                              if frames_ > 0 else 'stands although the data moves it (in %d pair%s of frames; as it does where a frame is shown again, or where a thing is '
                              'not where the data has it)' % (int(round(-frames_)), '' if int(round(-frames_)) == 1 else 's'), num(band_, 2),
                              'ahead of' if frames_ > 0 else 'behind', hit['apart'], hit['of'], '' if not r.get('why') else '; before that: %s' % str(r['why'])[:160])))
    led = [r for r in rows if r['led']]
    shaped = [r for r in rows if r.get('shape_led')]       # named, their shape led by the data and their object not moved by it: not followed here
    shaped_only = [r for r in shaped if not r['led']]      # (of them, those the data's side has standing in the picture too)
    yes, other = [r for r in rows if r['ok']], [r for r in rows if r['ok'] is False]
    untold = [r for r in led + shaped_only if r['ok'] is None]
    free = [r for r in rows if (r.get('object_reads') or r['verdict']) == 'moved, and not by the data']
    # what the contract names and the data moves: each is owed a verdict (a named thing that the rays do not meet counts as moved: `not_it`;
    # one whose shape the data leads is moved by the data, although its object stands: `shape_led`)
    named = [r for r in led if r['what'].startswith('target')] + shaped_only
    owed = [r for r in named if r['ok'] is None]
    # The shot. This row is a guard: a region or the camera can fail the shot; nothing here passes it. Every thing the
    # contract names and the data moves is owed (`owed`: no named row has a pass to give), and so is the shot.
    res['ok'] = False if other else None
    # what the contract names, the data moves and this row could not tell: for whoever has another instrument (render passes)
    res['owed'] = [dict(region=r['region'], what=r['what'], box=r['box'], things=r['things'], instrument=r['instrument'], why=r['why'], needs=r['needs'],
                        follows_path=bool(r.get('follows_path')), reads_inside=bool(r.get('reads_inside')),
                        **(dict(shape_led=True, shaped_by=r.get('shaped_by')) if r.get('shape_led') else {})) for r in owed]
    res.update(led=len(led), told=len(yes) + len(other), untold=len(untold))
    if shaped:                                             # said only where there is such a thing: without one the result is as it was, key for key
        res['shape_led'] = len(shaped)
    withheld = [r for r in shaped if r.get('withheld') and r['ok'] is None]      # of them, those of which a failure by their object's path, steps or time is withheld
    if withheld:
        res['withheld'] = len(withheld)
    if bent:
        for r in rows:
            r['ok'] = None
        res.update(ok=None, not_checked=True)
    if cam and cam['ok'] is False:
        res['ok'] = False
    elif cam and cam.get('owes'):                          # a camera the file moves beside the data, which the contract does not leave to its author: no pass
        if res['ok'] is True:
            res['ok'] = None
        res['owed'] = res['owed'] + [dict(region=None, what='camera', box=None, things='', instrument='the file against the data alone', why=cam['says'][:400], needs=cam.get('needs'))]
    res['open'] = res['ok'] is None and not bent
    res['table'] = dict(cols=[('region', 'region'), ('what', 'region of'), ('things', 'what is there'), ('agreement', 'agreement with the data'),
                              ('corr', 'correlation'), ('gain', 'size (1 = the data\'s)'), ('known', 'size known to +-'), ('late', 'frames late'), ('late_known', 'known to +-'),
                              ('instrument', 'read in'), ('paired', 'what is read, against what'),
                              ('added', 'the file adds to the things, px a step'), ('camera_adds', 'the camera\'s own move adds'),
                              ('rms_measured', 'measured, px a step'), ('rms_predicted', 'predicted'), ('resolves', 'could tell a size from, px a step'),
                              ('made', 'a made-up step of this size is read at'), ('limit', 'the reader reads made-up steps rightly from, px'),
                              ('peak', 'alike after the move'), ('verdict', 'verdict'), ('why', 'why')], rows=rows)
    wrong = {}
    for r in other:
        wrong.setdefault(r['verdict'], []).append(r)
    told = lambda v, rs: ('%d are moved by something else (the file adds %s px a step to the data\'s %s)' % (
        len(rs), num(max((r['added'] or 0) for r in rs), 3), num(max((r['rms_predicted'] or 0) for r in rs), 3)) if v == 'moved by something else' else
        '%d show the data\'s motion at another time' % len(rs) if v.endswith('time') else
        '%d leave the data\'s path' % len(rs) if v.endswith('place') else
        '%d show the data\'s motion at another size (%s times, known to +-%s)' % (len(rs), '; '.join(num(r['gain'], 3) for r in rs[:4]),
                                                                              '; '.join(num(r['known'], 2) for r in rs[:4])))
    res['says'] = ('As exposed. %d pairs of neighbouring frames, %d regions, the data moves the picture in %d of them%s: %d go with the data%s%s, in %d it cannot be '
                   'told%s%s.%s' % (
                       len(pairs), len(rows), len(led),
                       '' if not shaped else ' by where things are, and leads the shape of %d thing%s the contract names whose object%s it does not move by '
                       'itself (%s; this proof follows a thing by the placement of its object alone, so what the data does to %s is not read%s)' % (
                           len(shaped), '' if len(shaped) == 1 else 's', '' if len(shaped) == 1 else 's', ', '.join(r['what'] for r in shaped[:6]),
                           'it' if len(shaped) == 1 else 'them',
                           '' if not withheld else '; what this row holds to the object of %d of them is withheld, not failed: %s' % (
                               len(withheld), ', '.join('%s, %s' % (r['what'], ' and '.join(k_[len("the data's motion at "):] for k_ in r['withheld']))
                                                        for r in withheld[:6]))), len(yes),
                       ' (size %s, known to +-%s)' % ('; '.join(num(r['gain'], 3) for r in yes[:4]), '; '.join(num(r['known'], 2) for r in yes[:4])) if yes else '',
                       ''.join(', ' + told(v, rs) for v, rs in wrong.items()), len(untold),
                       ' (%s)' % '; '.join('%s: %s' % (r['what'], r['why'][:140]) for r in (owed + [r for r in untold if r not in owed])[:3]) if untold else '',
                       ', %d move as the file says where the data moves nothing (a camera or a thing that no channel leads)' % len(free) if free else '',
                       '' if res['ok'] is not None or not (led or shaped) else
                       (' NO VERDICT: %d of the %d things the contract names and the data moves have none (%s)%s.' % (
                           len(owed), len(named), ', '.join(r['what'] for r in owed[:6]),
                           '' if not any(r.get('reads_inside') for r in owed) else
                           '; %d of them go with the data\'s path in every reading of this row, which is a guard and passes no thing by itself: their pass is '
                           'owed to their places in the render itself ("proof_truth")' % sum(bool(r.get('reads_inside')) for r in owed)) if owed else
                        ' NO VERDICT: the camera is moved beside the data and the contract does not leave it to its author (the camera\'s own row); '
                        'the things the contract names are told as the table has them.' if named else
                        ' NO VERDICT: the data moves no thing the contract names in this shot: a region that is not named can fail a shot and never passes one.')))
    res['says'] += (' The picture is predicted from the data seen through the camera of the saved file, as the exposure averages it (%s); whether the camera '
                    'may move as it does is said by the camera\'s own row.' % (
                        'shutter %s, %d moments' % (num(exposure.get('shutter'), 3), len(exposure.get('offsets') or [0])) if exposure.get('on') else 'no motion blur'))
    if bent:
        res['says'] = ('The picture part was NOT CHECKED: the lens of this camera bends lines and the regions are predicted through a plain lens, so where a '
                       'region is and how large its motion is are not right (the table is for a reader). The camera compared by itself stands alone.')
    if cam:
        res['says'] = cam['says'] + ' ' + res['says']
    res['_plots'] = []
    for r in (yes[:2] + other[:2]) or rows[:2]:
        moves_ = [max(float(np.nanstd(r['_pred'][:, ax])) if np.isfinite(r['_pred'][:, ax]).any() else 0.0,
                      float(np.nanstd(r['_meas'][:, ax])) if np.isfinite(r['_meas'][:, ax]).any() else 0.0) for ax in (0, 1)]
        ax = int(np.argmax(moves_))
        if moves_[ax] >= 0.02:
            lab = ('across', 'down')[ax]
            res['_plots'].append(('picture_r%d_%s' % (r['region'], lab), 'plot', dict(
                series=[dict(y=r['_pred'][:, ax], name='the data predicts'), dict(y=r['_meas'][:, ax], name='the picture')],
                title='Region %d, %s: %s' % (r['region'], lab, r['verdict']), xlabel='pairs of frames', ylabel='pixels a step')))
    return _keep(res, keep)


# ---------------------------------------------------------------- the character of the picture's motion
# Once a second: what is faster is the fast part of a motion (a tremble), the rest the slow part (a move). It is the
# split this package uses everywhere (the camera by itself, the step rates); no film gave it, and a caller may give another.
CUTOFF = 1.0


def octaves(cutoff, fps):
    """The bands of the table where the caller gives none: octaves from the cut-off up to half the pictures a
    second, the fastest swing a row of pictures can show (1-2, 2-4, 4-8 and above 8 at 24 or 30 pictures). They
    are taken from no film; a film that wants others states them (bands=[(lo, hi), ..., (lo, None)])."""
    out, lo = [], float(cutoff)
    while 2 * lo < float(fps) / 2.0:
        out.append((lo, 2 * lo))
        lo *= 2
    return tuple(out + [(lo, None)])


def _slow_fast(p, fps, cutoff):
    """One coordinate of a track as (slow, fast): the fitted line is taken out, then a plain transform without
    padding or window; what lies under `cutoff` a second is the slow part, the rest the fast part."""
    n = len(p)
    x = np.arange(n, dtype=np.float64)
    y = p - np.polyval(np.polyfit(x, p, 1), x)
    F = np.fft.rfft(y)
    F[np.fft.rfftfreq(n, 1.0 / fps) >= cutoff] = 0
    slow = np.fft.irfft(F, n)
    return slow, y - slow


def _kurtosis(v):
    m = v - v.mean()
    s2 = float((m ** 2).mean())
    return float((m ** 4).mean() / s2 ** 2) if s2 > 0 else None


def _autocorr(v, lag):
    """The likeness of a curve to itself `lag` frames later (-1..1); a lag between two frames by a straight line."""
    v = v - v.mean()
    d = float((v * v).sum())
    if d <= 0 or lag + 1 >= len(v):
        return None
    r = lambda k: float((v[:len(v) - k] * v[k:]).sum() / d)
    k = int(np.floor(lag))
    return r(k) * (1 - (lag - k)) + r(k + 1) * (lag - k)


def _axis(p, fps, cutoff, bands):
    """What one coordinate of a track (pixels, one value a frame) does: a dictionary of plain numbers. A coordinate
    that does not move at all has sizes of nothing and no shares, likeness or kurtosis."""
    if float(np.ptp(p)) < 1e-9:
        return dict(fast_rms=0.0, fast_p99=0.0, fast_max=0.0, share=[None] * len(bands), strongest_hz=None, autocorr_0p1=None, autocorr_0p2=None,
                    kurtosis=None, slow_rms=0.0, slow_range=0.0, range=0.0, step_rms=0.0, step_max=0.0)
    slow, fast = _slow_fast(p, fps, cutoff)
    steps = np.diff(p)
    P = np.abs(np.fft.rfft(fast * np.hanning(len(fast)))) ** 2
    f = np.fft.rfftfreq(len(fast), 1.0 / fps)
    total = float(P[f >= cutoff].sum())
    share = [float(P[(f >= lo) & ((f < hi) if hi else True)].sum() / total) if total > 0 else None for lo, hi in bands]
    top = float(f[int(np.argmax(np.where(f >= cutoff, P, 0)))]) if total > 0 else None
    return dict(fast_rms=float(np.sqrt((fast ** 2).mean())), fast_p99=float(np.percentile(np.abs(fast), 99)), fast_max=float(np.abs(fast).max()),
                share=share, strongest_hz=top, autocorr_0p1=_autocorr(fast, 0.1 * fps), autocorr_0p2=_autocorr(fast, 0.2 * fps),
                kurtosis=_kurtosis(fast), slow_rms=float(np.sqrt((slow ** 2).mean())), slow_range=float(slow.max() - slow.min()),
                range=float((slow + fast).max() - (slow + fast).min()), step_rms=float(np.sqrt((steps ** 2).mean())), step_max=float(np.abs(steps).max()))


def band_names(bands):
    return ['%s to %s' % (num(lo), num(hi)) if hi else 'above %s' % num(lo) for lo, hi in bands]


def resample_track(track, fps, to_fps):
    """The same track at another number of pictures a second: a film at 24 is compared with one at 30 after both
    are brought to one rate, before any difference is taken. The places between two frames are those of the
    smoothest curve through all of them (its transform, read at the new moments), not a straight line from frame
    to frame: a straight line takes several per cent off a swing of a few times a second."""
    track = np.asarray(track, np.float64)
    n = len(track)
    m = int(np.floor((n - 1) * float(to_fps) / float(fps) + 1e-9)) + 1
    pos = np.arange(m) * float(fps) / float(to_fps)        # the new moments, counted in old frames
    ramp = lambda x: track[0] + np.outer(x / (n - 1.0), track[-1] - track[0])      # taken out first, so that the ends meet
    F = np.fft.rfft(track - ramp(np.arange(n, dtype=np.float64)), axis=0) / n
    k = np.arange(len(F))
    w = np.full(len(F), 2.0)
    w[0] = 1.0
    if n % 2 == 0:
        w[-1] = 1.0
    out = np.empty((m, track.shape[1]))
    for a in range(0, m, 512):                             # in parts: a long take would make a large table
        E = np.exp(2j * np.pi * np.outer(pos[a:a + 512], k) / n) * w
        out[a:a + 512] = (E @ F).real
    return out + ramp(pos)


def character(track, fps, cutoff=CUTOFF, height=None, name=None, steps=False, bands=None, keep=True):
    """How a point of the picture moves, as a viewer's eye judges it. track: (N, 2) places of the point in pixels,
    one row a frame, across (to the right) and down; steps=True: (N, 2) steps from one frame to the next instead.
    The track may be predicted (camera_track: from the data through the camera, before anything is rendered) or
    measured on frames (the tracker here). height: the lines of the picture, to give sizes as shares of it too.

    The table, across and up-down: the swing faster than `cutoff` a second as RMS, 99th percentile and largest;
    the share of its power in bands (`bands`: [(lo, hi), ..., (lo, None)] a second; default: octaves from the
    cut-off up to half the pictures a second); its strongest frequency; its likeness to itself after 0.1 and 0.2 s (a
    swing that rings shows a negative value after half its period and a positive one after a whole); kurtosis
    (3 for an even tremble, more where single hits stand out); the range of the slow part and of all of it;
    the step from frame to frame; and the swing, the lowest band and the kurtosis for each half of the take
    (one event can make a figure of the whole). Beside the table: the line the motion lies along, how far the
    two coordinates go together, the largest single step and when.

    A description, not a verdict: `ok` is None and nothing in the proof passes or fails on it. Under two periods
    of the cut-off (2 s) nothing is said."""
    p = np.asarray(track, np.float64)
    if p.ndim != 2 or p.shape[1] != 2:
        raise ValueError('a track is (N, 2): across and down, one row a frame; got %s' % (p.shape,))
    if steps:
        p = np.vstack([np.zeros((1, 2)), np.cumsum(p, axis=0)])
    fps = float(fps)
    bands = tuple((float(lo), None if hi is None else float(hi)) for lo, hi in bands) if bands else octaves(cutoff, fps)
    res = dict(kind='character', name=name or 'a point', title='The character of the motion in the picture: %s' % (name or 'a point'), ok=None,
               fps=fps, frames=len(p), seconds=len(p) / fps, cutoff=float(cutoff), height=height, bands=band_names(bands), rows=[])
    if len(p) < 2 * fps / cutoff + 2 or not np.isfinite(p).all():
        res['says'] = ('Nothing is said: the track has %d frames%s; a swing slower than %s a second cannot be told from a faster one in less than %.1f s.'
                       % (len(p), '' if np.isfinite(p).all() else ' and gaps', num(cutoff), 2 / cutoff))
        return _keep(res, keep)
    ax = [_axis(p[:, i], fps, cutoff, bands) for i in (0, 1)]
    st = np.diff(p, axis=0)
    fast = np.stack([_slow_fast(p[:, i], fps, cutoff)[1] for i in (0, 1)], axis=1)
    cov = np.cov(fast.T)
    w, v = np.linalg.eigh(cov)
    main = v[:, int(np.argmax(w))]
    off = round(float(np.degrees(np.arctan2(abs(main[0]), abs(main[1])))), 6)     # 0: straight up and down; 90: straight across
    cs = float(np.corrcoef(st[:, 0], st[:, 1])[0, 1]) if st[:, 0].std() > 0 and st[:, 1].std() > 0 else None
    big = int(np.argmax(np.hypot(st[:, 0], st[:, 1])))
    half = len(p) // 2
    halves = [[_axis(q[:, i], fps, cutoff, bands) for i in (0, 1)] for q in (p[:half], p[half:])] if half >= 2 * fps / cutoff + 2 else None
    res.update(across=ax[0], updown=ax[1], direction_deg=off, corr_steps=cs, one_line=float(w.max() / w.sum()) if w.sum() > 0 else None,
               slant=None if cs is None or abs(cs) < 0.2 else ('up goes with right' if cs < 0 else 'up goes with left'),
               largest_step=dict(px=float(np.hypot(*st[big])), at_s=(big + 1) / fps, across=float(st[big, 0]), down=float(st[big, 1])),
               halves=None if halves is None else [dict(across=h[0], updown=h[1]) for h in halves])

    def row(what, key, unit='px', pick=None, of=ax):
        get = pick or (lambda a: a[key])
        res['rows'].append(dict(measure=what, across=get(of[0]), updown=get(of[1]), unit=unit))
    row('swing faster than %s a second, RMS' % num(cutoff), 'fast_rms')
    row('swing, 99th percentile', 'fast_p99')
    row('swing, largest', 'fast_max')
    if height:
        row('swing, RMS, share of the picture height', None, '%', lambda a: 100.0 * a['fast_rms'] / float(height))
    for i, b in enumerate(res['bands']):
        row('share of the swing\'s power, %s a second' % b, None, '%', lambda a, i=i: None if a['share'][i] is None else 100.0 * a['share'][i])
    row('strongest frequency', 'strongest_hz', 'a second')
    row('likeness to itself after 0.1 s', 'autocorr_0p1', '')
    row('likeness to itself after 0.2 s', 'autocorr_0p2', '')
    row('kurtosis of the swing', 'kurtosis', '')
    row('slow part, range', 'slow_range')
    row('all of it, range', 'range')
    row('step between two frames, RMS', 'step_rms')
    row('step between two frames, largest', 'step_max')
    for k, h in enumerate(halves or []):
        which = ('first', 'second')[k]
        row('%s half: swing, RMS' % which, 'fast_rms', of=h)
        row('%s half: share of power, %s a second' % (which, res['bands'][0]), None, '%', lambda a: None if a['share'][0] is None else 100.0 * a['share'][0], of=h)
        row('%s half: kurtosis' % which, 'kurtosis', '', of=h)
    res['table'] = dict(cols=[('measure', 'measure'), ('across', 'across'), ('updown', 'up-down'), ('unit', 'unit')], rows=res['rows'])
    lead = 1 if ax[1]['fast_rms'] >= ax[0]['fast_rms'] else 0                    # the coordinate in which more happens speaks in the sentence
    way, a = ('across', 'up-down')[lead], ax[lead]
    most = int(np.argmax([s or 0 for s in a['share']]))
    res['says'] = ('%d frames at %s a second (%.1f s). Faster than %s a second the point swings %s px RMS up-down and %s across%s; most of the %s '
                   'power (%.0f %%) lies at %s a second. Its line lies %.0f degrees off the vertical%s, and %.0f %% of the swing is along it. After 0.1 s the '
                   '%s swing is like itself by %s, after 0.2 s by %s; kurtosis %s. The slow part stays within %s px up-down and %s across. Largest '
                   'step between two frames: %s px at %.2f s. This describes a motion; the proof does not judge by it.' % (
                       len(p), num(fps), len(p) / fps, num(cutoff), num(ax[1]['fast_rms'], 3), num(ax[0]['fast_rms'], 3),
                       ' (%.2f %% and %.2f %% of the picture height)' % (100 * ax[1]['fast_rms'] / height, 100 * ax[0]['fast_rms'] / height) if height else '',
                       way, 100 * (a['share'][most] or 0), res['bands'][most], off, ' (%s)' % res['slant'] if res['slant'] else '',
                       100 * (res['one_line'] or 0), way, num(a['autocorr_0p1'], 2), num(a['autocorr_0p2'], 2), num(a['kurtosis'], 3),
                       num(ax[1]['slow_range'], 3), num(ax[0]['slow_range'], 3), num(res['largest_step']['px'], 3), res['largest_step']['at_s']))
    t = np.arange(len(p)) / fps
    res['_plots'] = [('character_%s' % re.sub(r'[^A-Za-z0-9]+', '_', res['name'])[:24], 'plot', dict(
        series=[dict(x=t, y=fast[:, 1], name='up-down (down is positive)'), dict(x=t, y=fast[:, 0], name='across')],
        title='The swing faster than %s a second: %s' % (num(cutoff), res['name']), xlabel='seconds', ylabel='pixels'))]
    return _keep(res, keep)


def _apart(a, b, kind):
    """Plain words on two numbers of one measure. kind: size (a ratio counts), share (points count), plain (the difference)."""
    if a is None or b is None:
        return 'one of the two has no value'
    if kind == 'size':
        if max(abs(a), abs(b)) < 1e-9:
            return 'both nothing'
        if abs(b) < 1e-9:
            return 'only the first has any'
        if abs(a) < 1e-9:
            return 'only the second has any'
        r = a / b
        return 'about the same' if 0.85 <= r <= 1.18 else 'the first is %s times the second' % num(r, 2)
    d = a - b
    if kind == 'share':
        return 'about the same' if abs(d) < 5 else 'the first has %s points %s' % (num(abs(d), 2), 'more' if d > 0 else 'fewer')
    return 'about the same' if abs(d) < 0.15 * max(1.0, abs(b)) else 'the first is %s by %s' % ('higher' if d > 0 else 'lower', num(abs(d), 2))


def compare_character(a, b, names=None, keep=True):
    """Two characters beside each other (the results of character()), with plain words on what differs. Sizes
    are compared as shares of the picture height where both give one (two films need not have the same number of
    lines), else in pixels. Never a pass or a fail: the other film is another film, on another day."""
    na, nb = names or (a.get('name') or 'the first', b.get('name') or 'the second')
    res = dict(kind='compare_character', name='%s / %s' % (na, nb), title='The motion in the picture: %s beside %s' % (na, nb), ok=None, rows=[],
               first=na, second=nb)
    if not a.get('rows') or not b.get('rows'):
        res['says'] = 'Nothing to set beside each other: %s.' % (a.get('says') if not a.get('rows') else b.get('says'))
        return _keep(res, keep)
    rel = bool(a.get('height') and b.get('height'))
    ka, kb = (100.0 / a['height'], 100.0 / b['height']) if rel else (1.0, 1.0)
    unit = '% of the height' if rel else 'px'
    notes = []

    def row(what, va, vb, kind, u):
        res['rows'].append(dict(measure=what, a=va, b=vb, unit=u, words=_apart(va, vb, kind)))
        return res['rows'][-1]
    same_rate = abs(a['fps'] - b['fps']) < 1e-6
    for axis, lab in (('updown', 'up-down'), ('across', 'across')):
        x, y = a[axis], b[axis]
        row('swing %s, RMS' % lab, x['fast_rms'] * ka, y['fast_rms'] * kb, 'size', unit)
        row('swing %s, 99th percentile' % lab, x['fast_p99'] * ka, y['fast_p99'] * kb, 'size', unit)
        for i, band in enumerate(a['bands']):
            if i < len(b['bands']) and band == b['bands'][i]:
                row('power %s, %s a second' % (lab, band), None if x['share'][i] is None else 100 * x['share'][i],
                    None if y['share'][i] is None else 100 * y['share'][i], 'share', '%')
        row('likeness to itself after 0.1 s, %s' % lab, x['autocorr_0p1'], y['autocorr_0p1'], 'plain', '')
        row('likeness to itself after 0.2 s, %s' % lab, x['autocorr_0p2'], y['autocorr_0p2'], 'plain', '')
        row('kurtosis, %s' % lab, x['kurtosis'], y['kurtosis'], 'plain', '')
        row('slow part %s, range' % lab, x['slow_range'] * ka, y['slow_range'] * kb, 'size', unit)
        if same_rate:
            row('largest step between two frames, %s' % lab, x['step_max'] * ka, y['step_max'] * kb, 'size', unit)
    row('line of the motion, degrees off the vertical', a['direction_deg'], b['direction_deg'], 'plain', 'degrees')
    row('across and up-down steps going together', a['corr_steps'], b['corr_steps'], 'plain', '')
    if not same_rate:
        notes.append('The two were sampled at %s and %s pictures a second: steps between frames are left out, and the bands above %s a second exist in one '
                     'only. Bring both to one rate first (resample_track, or sample the data at the other rate).' % (
                         num(a['fps']), num(b['fps']), num(min(a['fps'], b['fps']) / 2)))
    if abs(a['seconds'] - b['seconds']) > 0.25 * max(a['seconds'], b['seconds']):
        notes.append('One lasts %.1f s, the other %.1f s: ranges, the largest step and the kurtosis grow with the length, since one or two events make them.'
                     % (a['seconds'], b['seconds']))
    both = [r for r in res['rows'] if r['a'] is not None and r['b'] is not None]      # a measure one of the two lacks is neither the same nor different
    if len(both) < len(res['rows']):
        notes.append('%d more measures have no value in one of the two and are not counted.' % (len(res['rows']) - len(both)))
    differ = [r for r in both if r['words'] not in ('about the same', 'both nothing')]
    res['table'] = dict(cols=[('measure', 'measure'), ('a', na), ('b', nb), ('unit', 'unit'), ('words', 'in words')], rows=res['rows'])
    res['says'] = ('%s beside %s, %d measures: %d about the same, %d differ%s. %sTwo films differ; this says where, not which is right.' % (
        na, nb, len(both), len(both) - len(differ), len(differ),
        ' (%s)' % '; '.join('%s: %s' % (r['measure'], r['words']) for r in differ[:6]) if differ else '', ' '.join(notes) + ' ' if notes else ''))
    return _keep(res, keep)


def _rotations(pose):
    """The turn of every pose as a matrix (N, 3, 3). A pose is a place and XYZ Euler angles in radians as Blender
    has them (N, 6), or a place and a quaternion w x y z (N, 7)."""
    p = np.asarray(pose, np.float64)
    if p.shape[1] >= 7:
        q = p[:, 3:7] / np.linalg.norm(p[:, 3:7], axis=1)[:, None]
        w, x, y, z = q.T
        rows = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    else:
        ca, sa, cb, sb, cc, sc = np.cos(p[:, 3]), np.sin(p[:, 3]), np.cos(p[:, 4]), np.sin(p[:, 4]), np.cos(p[:, 5]), np.sin(p[:, 5])
        rows = [[cb * cc, sa * sb * cc - ca * sc, ca * sb * cc + sa * sc],
                [cb * sc, sa * sb * sc + ca * cc, ca * sb * sc - sa * cc],
                [-sb, sa * cb, ca * cb]]
    return np.stack([np.stack(r, axis=-1) for r in rows], axis=-2)


def camera_track(D, camera, fov, points=None, size=(1920, 1080), fps=24.0, frames=None, frames_before=0, seconds=None, rate=None, carrier=None,
                 rest='mean'):
    """Where points land in the picture of a camera whose pose is a channel of the data, with numpy alone: before
    anything is built or rendered. Returns {"fps", "size", "t", "points": [{"name", "track" (N, 2) pixels across
    and down, "at"}]}.

    camera: a pose channel (place, then XYZ Euler angles or a quaternion), the pose of a camera as Blender has
    one: it looks along its own -Z, +Y is up in the picture. fov: degrees the picture covers across.
    carrier: a pose channel of the thing the points are fixed to (a cabin, a deck, a table); then the camera's
    motion against that thing is what shows. Without it the points are fixed to the world.
    points: each (x, y, depth): the pixel where the point is seen when the camera is at rest and how far along
    the view it lies in metres ("far", or None: so far that only the camera's turning moves it); or
    ("at", X, Y, Z): the point's own coordinates in the carrier (or the world). Default: the middle, far.
    rest: `mean` (the middle pose of the window) or `first`.
    The window: frames=(a, b) of a shot with `frames_before` frames before it, or seconds=(a, b) of the scene's
    clock, or all the data; sampled `rate` times a second (default: fps), at instants, not over an open shutter."""
    D = load(D) if isinstance(D, (str, Path)) else D
    fps = float(fps)
    rate = float(rate or fps)
    if frames:
        a, b = float(telemetry.moment(frames[0], fps, frames_before)), float(telemetry.moment(frames[1], fps, frames_before))
    else:
        a, b = seconds or (float(D.t0), float(D.end))
    t = a + np.arange(int(np.floor((b - a) * rate + 1e-9)) + 1) / rate
    cam = np.asarray(D.at(camera, t), np.float64)
    if cam.ndim != 2 or cam.shape[1] < 6:
        raise ValueError('%s is not a pose channel (a place and three angles, or a place and a quaternion): its shape is %s' % (camera, cam.shape))
    R, T = _rotations(cam), cam[:, :3]
    if carrier:
        host = np.asarray(D.at(carrier, t), np.float64)
        Rc = _rotations(host)
        R, T = np.einsum('nji,njk->nik', Rc, R), np.einsum('nji,nj->ni', Rc, T - host[:, :3])
    if rest == 'first':
        R0, T0 = R[0], T[0]
    else:
        u, _, vt = np.linalg.svd(R.mean(axis=0))
        R0, T0 = u @ np.diag([1, 1, np.linalg.det(u @ vt)]) @ vt, T.mean(axis=0)
    W, H = float(size[0]), float(size[1])
    f = (W / 2.0) / np.tan(np.radians(float(fov)) / 2.0)
    out = dict(fps=rate, size=[int(W), int(H)], t=t, focal_px=float(f), points=[])
    for k, pt in enumerate(points or [(W / 2.0, H / 2.0, None)]):
        if isinstance(pt, dict):
            name, pt = pt.get('name'), pt.get('at') and ('at',) + tuple(pt['at']) or (pt['x'], pt['y'], pt.get('depth'))
        else:
            name = None
        if pt[0] == 'at':
            P, far = np.array(pt[1:4], np.float64), False
            name = name or 'the point at %s' % ', '.join(num(v) for v in P)
        else:
            x, y, d = float(pt[0]), float(pt[1]), pt[2]
            far = d is None or (isinstance(d, str) and d.strip().lower() in ('far', 'inf')) or (not isinstance(d, str) and not np.isfinite(float(d)))
            ray = np.array([(x - W / 2.0) / f, -(y - H / 2.0) / f, -1.0])
            P = R0 @ ray if far else R0 @ (ray * float(d)) + T0
            name = name or 'the point seen at %s, %s, %s' % (num(x), num(y), 'far' if far else '%s m' % num(float(d)))
        q = np.einsum('nji,nj->ni', R, (P[None, :] if far else P[None, :] - T))             # the point in the camera's own frame at every instant
        with np.errstate(divide='ignore', invalid='ignore'):
            px = np.stack([W / 2.0 + f * q[:, 0] / -q[:, 2], H / 2.0 - f * q[:, 1] / -q[:, 2]], axis=1)
        px[q[:, 2] >= 0] = np.nan                                                          # behind the camera
        out['points'].append(dict(name=name, track=px, far=bool(far)))
    return out


def reference_tracks(where, say=None):
    """The measured film of a reference pack, as tracks: [{"name", "track", "fps", "height", "file"}]. The pack
    keeps, under clip/measure/, one array shift_<region>.npy per tracked region: (N, 2) steps across and up-down
    from each frame to the next, in the tracker's own sign: place(frame i) - place(frame i + 1), down counted
    positive; and a file measure.json beside them that states `fps` and `height` of that film. Without that
    statement nothing is read (no rate is assumed for footage) and `say` is told.
    They are summed here into places across and down. `where`: the pack, its clip folder, the measure folder,
    or a run (its ref/)."""
    where = Path(where)
    for d in (where, where / 'measure', where / 'clip' / 'measure', where / 'ref' / 'clip' / 'measure'):
        files = sorted(d.glob('shift_*.npy')) if d.is_dir() else []
        if files:
            said = _json(d / 'measure.json') or {}
            if not said.get('fps') or not said.get('height'):
                if say:
                    say('the measured film in %s is not set beside: measure.json there does not state fps and height' % d)
                return []
            out = []
            for p in files:
                s = np.load(p, allow_pickle=False)
                if s.ndim == 2 and s.shape[1] == 2 and len(s) > 8:
                    out.append(dict(name=p.stem[6:].replace('_', ' '), file=str(p), fps=float(said['fps']),
                                    height=int(said['height']), track=np.vstack([np.zeros((1, 2)), -np.cumsum(s.astype(np.float64), axis=0)])))
            return out
    return []


def longest_run(steps):
    """The longest stretch of a list of steps without a gap: (first index, the steps of it)."""
    ok = np.isfinite(np.asarray(steps, np.float64)).all(axis=1)
    best, start = (0, 0), None
    for i, v in enumerate(list(ok) + [False]):
        if v and start is None:
            start = i
        elif not v and start is not None:
            if i - start > best[1] - best[0]:
                best = (start, i)
            start = None
    return best[0], np.asarray(steps, np.float64)[best[0]:best[1]]


def picture_character(res, fps, shot=None, reference=None, cutoff=CUTOFF, bands=None, keep=True):
    """The character of a shot's motion from its picture check (picture / frames_check): for the region that
    follows the data best, the track the data predicts and the track measured on the frames, each described and
    the two set beside each other; and, where a measured reference film is given (reference_tracks), the measured
    track beside each of its regions at the reference's rate. Returns the list of results."""
    rows = [r for r in res.get('rows') or [] if r.get('corr') is not None and r.get('_meas') is not None]
    if not rows:
        return []
    r = max(rows, key=lambda r: r['corr'])
    i0, meas = longest_run(np.where(np.isfinite(r['_pred']), r['_meas'], np.nan))
    pred = np.asarray(r['_pred'], np.float64)[i0:i0 + len(meas)]
    height = (res.get('size') or [None, None])[1]
    rate = float(fps) / float(res.get('step') or 1)
    label = '%sregion %s (%s)' % ('%s, ' % shot if shot else '', r['region'], r.get('what') or 'grid')
    out = [character(pred, rate, cutoff=cutoff, bands=bands, height=height, name='%s, as the data predicts' % label, steps=True, keep=keep),
           character(meas, rate, cutoff=cutoff, bands=bands, height=height, name='%s, measured on the frames' % label, steps=True, keep=keep)]
    out.append(compare_character(out[0], out[1], names=('the data predicts', 'measured'), keep=keep))
    track = np.vstack([np.zeros((1, 2)), np.cumsum(meas, axis=0)])
    for ref in reference or []:
        mine = character(resample_track(track, rate, ref['fps']), ref['fps'], cutoff=cutoff, bands=bands, height=height,
                         name='%s, measured, at %s a second' % (label, num(ref['fps'])), keep=False)
        theirs = character(ref['track'], ref['fps'], cutoff=cutoff, bands=bands, height=ref['height'], name='the reference film, %s' % ref['name'], keep=keep)
        out += [theirs, compare_character(mine, theirs, names=('this shot', 'the reference film, %s' % ref['name']), keep=keep)]
    return out


def character_of_data(data, camera, fov, points=None, carrier=None, size=(1920, 1080), fps=24.0, frames=None, frames_before=0, seconds=None, rate=None,
                      reference=None, cutoff=CUTOFF, bands=None, keep=True):
    """The character of what a camera channel does to the picture, from the data alone (camera_track, then
    character for every point); with a reference (a pack or its measure folder) each point is also set beside
    the reference's regions, sampled at the reference's rate. Returns the list of results."""
    refs = reference_tracks(reference, say=lambda line: print(line, file=sys.stderr)) if reference else []
    out = []
    tr = camera_track(data, camera, fov, points, size=size, fps=fps, frames=frames, frames_before=frames_before, seconds=seconds, rate=rate, carrier=carrier)
    for p in tr['points']:
        out.append(character(p['track'], tr['fps'], cutoff=cutoff, bands=bands, height=size[1], name=p['name'], keep=keep))
    for ref in refs:
        theirs = character(ref['track'], ref['fps'], cutoff=cutoff, bands=bands, height=ref['height'], name='the reference film, %s' % ref['name'], keep=keep)
        out.append(theirs)
        at = camera_track(data, camera, fov, points, size=size, fps=fps, frames=frames, frames_before=frames_before, seconds=seconds, rate=ref['fps'],
                          carrier=carrier)
        for p in at['points']:
            mine = character(p['track'], ref['fps'], cutoff=cutoff, bands=bands, height=size[1], name=p['name'], keep=False)
            out.append(compare_character(mine, theirs, names=(p['name'], theirs['name']), keep=keep))
    return out


def digest(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def bytes_used(data, program=None, names=()):
    """The SHA-256 of the files a proof reads, by the names a scene pins them under: data/channels.npz,
    data/events.jsonl, data/META.json and the program; and of every other file the pin names (`names`: what
    another package keeps beside the data travels under the same pin), counted from the folder above the data."""
    out = {}
    for name in PINNED:
        p = Path(data) / name.split('/', 1)[1] if data else None
        if p and p.is_file():
            out[name] = digest(p)
    if program and Path(program).is_file():
        out[Path(program).name] = digest(program)
    for name in names or ():
        p = Path(data).parent / str(name) if data else None
        if p and name not in out and '..' not in Path(str(name)).parts and not os.path.isabs(str(name)) and p.is_file():
            out[str(name)] = digest(p)
    return out


def pinned(run):
    """Only the chosen version counts. A broken choice cannot fall back to another candidate."""
    for rel in ('data/choice.json', 'stage/2-build.json', 'stage/1-solo.json'):
        path = Path(run) / rel
        if not path.is_file():
            continue
        record = _json(path)
        if rel != 'data/choice.json':
            record = record.get('data') if isinstance(record, dict) else None
            if record is None:
                continue
        pin = record.get('pin') if isinstance(record, dict) else None
        return dict(map=pin if isinstance(pin, dict) else {}, record=rel)
    return None


def locate(where, shot=None):
    """What belongs to one shot, found in a run folder or in the folder of a locked version: {"shot", "blend",
    "lock" (the folder the version was locked in), "contract", "data", "program", "pictures": {frame: file},
    "kind", "film", "film_start", "frames", "frames_before", "fps", "note"}.

    Pictures are frames that follow each other, or none: a run with a farm gives the farm's frames of the shot
    (kind `farm`); else a burst a lock left (check/burst_fNNN.png: `burst`); else a reel that holds every frame
    (`reel`). A reel of every Nth frame is not used, and `note` says so. The program's name is the one META.json
    gives. frames_before: the frames of the shots before this one in the contract (the scene's clock runs through
    them); film_start: the picture of the run's film at which the shot begins. What is not there is None."""
    where = Path(where)
    out = dict(shot=shot, blend=None, lock=None, contract=None, data=None, program=None, pictures={}, kind=None, film=None, film_start=0,
               frames=None, frames_before=0, fps=24.0, note=None)
    plan = _json(where / 'farm' / 'plan.json')
    folder = None
    if isinstance(plan, dict) and plan.get('groups'):
        gi = next((i for i, g in enumerate(plan['groups']) if shot is None or str(g.get('sid')).upper() == str(shot).upper()), None)
        if gi is None:
            raise ValueError('the farm plan of %s has no shot %s' % (where, shot))
        g = plan['groups'][gi]
        if not g.get('blend'):
            raise ValueError('no saved file in the farm plan for shot %s' % g['sid'])
        folder = Path(g['blend']).parent
        out['farm_source'] = dict(offset=(gi + 1) * 1000, blend_sha256=g.get('sha256', g.get('blend_sha256')),
                                  frames=g.get('pick') or list(range(1, int(g['frames']) + 1)))
        out.update(shot=g['sid'], blend=g['blend'], frames=int(g.get('length') or g['frames']), contract=str(where / 'hand' / 'contracts.json'),
                   film_start=sum(int(x['frames']) for x in plan['groups'][:gi]))
        for f in (g.get('pick') or range(1, int(g['frames']) + 1)):
            p = where / 'farm' / 'out' / ('%04d.png' % ((gi + 1) * 1000 + f))
            if p.is_file():
                out['pictures'][int(f)] = str(p)
        out['kind'] = 'farm' if out['pictures'] else None
        film = [p for p in (where / 'film' / 'film_1080.mp4', where / 'film' / 'film_4k.mp4') if p.is_file()]
        out['film'] = str(film[0]) if film and not any(x.get('pick') for x in plan['groups']) else None
        lockdir = where / 's' / ('lock_%s' % g.get('version')) / 'work' / 'out'
    else:
        lockdir = None
        # a run that is locked and not rendered: the versions that would go to the farm (5-reopen: a stage only a run with
        # config reopen_rounds has; its `final` holds the fix stage's rows with the shots a kept round locked again)
        for st in ('5b-look', '5-reopen', '5-fix', '5-revise', '1-solo'):
            rec = _json(where / 'stage' / (st + '.json')) or {}
            shots = (rec.get('final') or {}).get('shots') if st == '1-solo' else rec.get('final') if st == '5-reopen' else rec.get('shots')
            if isinstance(shots, dict) and shots:
                sid = next((k for k in shots if shot is None or k.upper() == str(shot).upper()), None)
                if sid and isinstance(shots[sid], dict) and shots[sid].get('blend'):
                    folder = Path(shots[sid]['blend']).parent
                    out.update(shot=sid, blend=shots[sid]['blend'], contract=str(where / 'hand' / 'contracts.json'))
                    lockdir = Path(shots[sid].get('dir') or folder)
                    break
        if folder is None:
            # Before the fix stage, the elected lock is in the separate locked table.
            rec = _json(where / 'stage/4-shots.json') or {}
            for sid, election in (rec.get('shots') or {}).items():
                if shot is not None and sid.upper() != str(shot).upper():
                    continue
                entry = rec.get('locked', {}).get(sid, {}).get(election.get('winner')) or {}
                if entry.get('valid') and entry.get('blend'):
                    folder = Path(entry['blend']).parent
                    out.update(shot=sid, blend=entry['blend'], contract=str(where / 'hand/contracts.json'))
                    lockdir = Path(entry.get('dir') or folder)
                    break
        if folder is None:                                 # the folder of a locked version itself: its out folder, its work folder or the session folder
            folder = next((d for d in (where, where / 'out', where / 'work' / 'out') if list(d.glob('scene_*.blend'))), None)
            if folder is None:
                raise ValueError('%s is neither a run with a farm plan or locked shots nor the folder of a locked version' % where)
            blends = sorted(folder.glob('scene_%s.blend' % (str(shot).lower() if shot else '*')))
            if not blends:
                raise ValueError('no scene_%s.blend in %s' % (str(shot).lower() if shot else '*', folder))
            out.update(shot=shot or blends[0].stem[6:].upper(), blend=str(blends[0]), contract=str(folder / 'contracts.json'))
            lockdir = folder
    places = [Path(d) for d in dict.fromkeys(str(d) for d in (lockdir, folder) if d)]
    out['lock'] = next((str(d) for d in places if (d / 'check' / 'check.json').is_file()), None)
    if not out['pictures']:
        for d in places:
            if d.resolve() != folder.resolve():
                out['note'] = 'the lock pictures precede the selected finish, so they cannot verify this file'
                continue
            got = {int(m[1]): str(p) for p in sorted((d / 'check').glob('burst_f*.png')) for m in [re.search(r'burst_f(\d+)\.png$', p.name)] if m}
            if len(got) >= 9:
                out.update(pictures=got, kind='burst')
                break
            reel = _json(d / 'check' / 'reel.json')
            if isinstance(reel, dict) and reel.get('frames'):
                if int(reel.get('every') or 1) > 1:
                    out['note'] = ('the lock has a reel of every %dth frame: it is not used, a movement between its frames cannot be measured on it'
                                   % int(reel['every']))
                    continue
                listed = {int(f): str(d / 'check' / 'reel' / ('f%04d.jpg' % int(f))) for f in reel['frames']}
                said = reel.get('sha256') if isinstance(reel.get('sha256'), dict) else None
                if not said:                               # a reel names the bytes of its files (reel.json "sha256"): one that does not is not evidence
                    out['note'] = 'the lock\'s reel.json names no SHA-256 of its frames: the reel is not read'
                    continue
                got = {f: p for f, p in listed.items() if os.path.isfile(p) and said.get('reel/' + os.path.basename(p)) == digest(p)}
                if len(got) < len(listed):                 # a frame that is missing or is not those bytes is not read, and that is said
                    out['note'] = ('%d of the %d frames the reel lists are missing or are not the bytes its reel.json names: they are left out'
                                   % (len(listed) - len(got), len(listed)))
                if got:
                    out.update(pictures=got, kind='reel')
                    break
    # the data: a run keeps the version it chose in set/ (and hands the same out in hand/); a lock folder has its own copy
    own = [where / 'set', where / 'hand'] if (where / 'hand' / 'contracts.json').is_file() else []
    for d in own + places + [where / 'set' / 'out']:
        if (Path(d) / 'data' / 'channels.npz').is_file():
            out['data'] = str(Path(d) / 'data')
            meta = _json(Path(d) / 'data' / 'META.json') or {}
            prog = Path(d) / os.path.basename(str(meta.get('program') or PROGRAM))
            out['program'] = str(prog) if prog.is_file() else None
            break
    if out['contract'] and not Path(out['contract']).is_file():
        out['contract'] = str(folder / 'contracts.json') if (folder / 'contracts.json').is_file() else None
    con = (_json(out['contract']) or {}) if out['contract'] else {}
    out['fps'] = float(con.get('fps') or 24)
    before = 0
    for s in con.get('shots') or []:
        if str(s.get('id')).upper() == str(out['shot']).upper():
            out['frames'] = out['frames'] or int(s['frames'])
            out['frames_before'] = before
            break
        before += int(s.get('frames') or 0)
    return out


def find_blender(given=None):
    import shutil
    for p in (given, shutil.which('blender'), os.path.expanduser('~/blender/blender')):
        if p and os.path.isfile(p):
            return p
    return None


def predict(blend, data, contract, shot, out, frames=None, boxes=None, channels=None, blender=None, seconds=900, log=print, frames_before=None,
            burst=None, lens_rays=False, see=False, exposed=False, geometry=False):
    """Run kit/prooftrack.py on a saved shot: where the data puts the regions of the frame on the screen. Returns
    the track it wrote (also in the file `out`). burst: {"dir", "frames": (first, last), "width", "samples",
    "seconds"} has it render those frames too, small and on the CPU (the track then has `burst`). exposed: the
    track picture_exposed() reads (every moment of every exposure is followed: it is given three times the time).
    geometry (read only with exposed; config `proof_geometry`): that track follows a thing by its geometry as it is
    evaluated at every state where the data's side changes it (prooftrack.py --geometry)."""
    if exposed:
        seconds = 3 * int(seconds)
    exe = find_blender(blender)
    if not exe:
        raise RuntimeError('no blender to read the saved shot with')
    cmd = [exe, '-b', '--disable-autoexec', str(blend), '-t', str(len(os.sched_getaffinity(0)) or 1), '--python-exit-code', '1',
           '-P', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'prooftrack.py'),
           '--', '--data', str(data), '--contract', str(contract), '--shot', str(shot), '--out', str(out), '--seconds', str(int(seconds))]
    if frames:
        cmd += ['--frames', ','.join(str(int(f)) for f in frames)]
    if frames_before is not None:
        cmd += ['--frames-before', str(int(frames_before))]
    if boxes:
        cmd += ['--boxes', json.dumps(boxes)]
    if channels:
        cmd += ['--channels', ','.join(channels)]
    if exposed:
        cmd += ['--exposed']
    if exposed and geometry:
        cmd += ['--geometry']
    if lens_rays:                                          # the rays of the boxes go through the bent lens of the camera's kit, not through a straight frame
        cmd += ['--lens-rays']
    if see:                                                # what kit/proofsee.py asks of the track: hidden points, how alike the points move
        cmd += ['--see']
    more = 0
    if burst:
        more = int(burst.get('seconds', 600))
        cmd += ['--burst', str(burst['dir']), '--burst-frames', '%d:%d' % tuple(burst['frames']), '--burst-width', str(int(burst.get('width', 640))),
                '--burst-samples', str(int(burst.get('samples', 16))), '--burst-seconds', str(more)]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=2 * seconds + 2 * more + 600)
    if p.returncode or not os.path.isfile(str(out)):
        raise RuntimeError('prooftrack failed (exit %s): %s' % (p.returncode, (p.stdout + p.stderr)[-600:]))
    for line in p.stdout.split('\n'):
        if line.startswith('PROOFTRACK'):
            log(line)
    return json.loads(Path(out).read_text())


def choose_frames(have, most=1000, block=120):
    """Which frames of a shot the picture check reads: all of them up to `most` (a shot has at most 999, so by
    default every frame is read: a disturbance between sampled blocks would go unseen); of a longer list, blocks
    of `block` frames in a row, spread over its whole length (the check compares each frame with the next), and
    the result says that it was sampled."""
    have = sorted(int(f) for f in have)
    if len(have) <= most:
        return have
    n = max(1, most // block)
    starts = np.linspace(0, len(have) - block, n).astype(int)
    return sorted({have[i] for s in starts for i in range(s, s + block)})


def busiest(D, names, frames, frames_before=0, fps=24.0, count=48):
    """The `count` frames in a row of a shot in which the named channels move most: (first, last). Each channel's
    step from frame to frame counts as a share of what it spans over the shot, so that no unit outweighs another.
    Where the data says nothing (no such channels, a shot it does not cover) the middle of the shot."""
    frames, count = int(frames), int(max(2, min(count, frames)))
    mid = (max(1, (1 + frames) // 2 - count // 2), max(1, (1 + frames) // 2 - count // 2) + count - 1)
    t = telemetry.moment(np.arange(1, frames + 1), fps, frames_before)
    if not names or not telemetry.holds(D, t):
        return mid
    act = np.zeros(frames - 1)
    for name in names:
        if name in D:
            v = np.asarray(D.at(name, t), np.float64).reshape(frames, -1)
            span = np.ptp(v, axis=0)
            act += (np.abs(np.diff(v, axis=0)) / np.where(span > 0, span, np.inf)).sum(axis=1)
    if not act.any():
        return mid
    sums = np.convolve(act, np.ones(count - 1), mode='valid')
    a = int(np.argmax(sums)) + 1
    return a, a + count - 1


def _check_farm(source, shot, blend, pictures, use, size):
    """Recheck the selected frames against the planned file and their farm receipts in the reader."""
    if not source or not source.get('blend_sha256') or digest(blend) != source['blend_sha256']:
        raise ValueError('missing or changed farm blend digest for %s' % shot)
    if set(pictures) != set(source['frames']):
        raise ValueError('incomplete farm frames for %s' % shot)
    for f in use:
        path = Path(pictures[f])
        rec = _json(path.with_suffix('.json')) or {}
        if (not isinstance(rec, dict) or rec.get('shot') != shot or rec.get('f') != f
                or rec.get('frame') != source['offset'] + f or rec.get('blend_sha256') != source['blend_sha256']
                or (size and rec.get('size') != size) or path.is_symlink() or digest(path) != rec.get('sha256')):
            raise ValueError('invalid farm receipt for %s frame %d' % (shot, f))


def frames_check(where, shot=None, out=None, channels=None, boxes=None, width=960, jobs=None, blender=None, ffmpeg=None, most=1000, log=print, keep=True,
                 burst=48, burst_width=640, burst_samples=16, burst_seconds=600, evidence=False, lens_rays=False, by=None, place=False):
    """The picture of one shot against its data, from a run folder or the folder of a locked version (locate).
    Where the shot has no rendered frames that follow each other, `burst` frames of it are rendered here (small,
    few samples, on the CPU: kit/prooftrack.py), where the bound channels move most; burst=0: never."""
    loc = locate(where, shot)
    for k in ('blend', 'data', 'contract'):
        if not loc[k]:
            raise ValueError('%s: no %s for shot %s' % (where, {'blend': 'saved shot file', 'data': 'data folder', 'contract': 'contract'}[k], loc['shot']))
    out = Path(out or 'proof_frames_%s' % loc['shot'])
    out.mkdir(parents=True, exist_ok=True)
    pics, kind, ask = dict(loc['pictures']), loc['kind'], None
    if not pics and burst and loc['frames']:
        con = _json(loc['contract']) or {}
        names = channels or [c.get('name') for c in (con.get('data') or {}).get('channels') or [] if isinstance(c, dict) and c.get('kind') != 'free']
        a, b = busiest(load(loc['data']), names, loc['frames'], loc['frames_before'], loc['fps'], burst)
        ask = dict(dir=str(out / 'burst'), frames=(a, b), width=burst_width, samples=burst_samples, seconds=burst_seconds)
        use = list(range(a, b + 1))
    elif not pics:
        raise ValueError('%s: no rendered frames of shot %s that follow each other%s' % (where, loc['shot'], '; ' + loc['note'] if loc['note'] else ''))
    else:
        use = choose_frames(pics, most)
    track = predict(loc['blend'], loc['data'], loc['contract'], loc['shot'], out / 'track.json', frames=use, boxes=boxes, channels=channels,
                    blender=blender, log=log, frames_before=loc['frames_before'], burst=ask, lens_rays=lens_rays, see=evidence,
                    exposed=by == 'exposed')
    if ask:
        made = track.get('burst') or {}
        pics = {int(f): os.path.join(made.get('dir') or ask['dir'], '%04d.png' % int(f)) for f in made.get('frames') or []}
        kind = 'burst rendered for this check: %s, %s samples' % ('x'.join(str(v) for v in made.get('size') or []), made.get('samples'))
    if kind == 'farm':
        _check_farm(loc.get('farm_source'), loc['shot'], loc['blend'], pics, use, (_json(loc['contract']) or {}).get('resolution'))
    res = picture(pics, track, width=width, jobs=jobs, ffmpeg=ffmpeg, keep=keep, evidence=evidence, by=by, place=place)
    res['pictures'] = dict(kind=kind, frames=len(use), of=len(pics), spans=spans(use), shot_frames=loc['frames'], note=loc['note'],
                           error=(track.get('burst') or {}).get('error'))
    res['track'] = dict(notes=track.get('notes'), channels=track.get('channels'), file=str(out / 'track.json'), frames_before=track.get('frames_before'),
                        exposure_middle=track.get('exposure_middle'))
    _picture_words(res)
    return res


def _followed(track, use):
    """The frames of `use` that the tracker really followed: it stops when its clock runs out (the track then ends
    early), and a frame the data does not cover has no place from the data. A track that names no frames, or has
    no camera part, is taken at its word."""
    if not isinstance(track.get('frames'), list):
        return list(use)
    place = ((track.get('camera') or {}).get('data') or {}).get('place') if isinstance(track.get('camera'), dict) else None
    got = {int(f) for i, f in enumerate(track['frames']) if not isinstance(place, list) or (i < len(place) and place[i] is not None)}
    return [f for f in use if int(f) in got]


def _picture_words(res):
    """Say in the result's sentence which pictures were read and what the prediction left out."""
    pc, tr = res.get('pictures') or {}, res.get('track') or {}
    ch = tr.get('channels') or {}
    total = max(int(pc.get('shot_frames') or 0), int(pc.get('of') or 0), int(pc.get('frames') or 0))
    where = ', '.join('%d to %d' % (a, b) if b > a else '%d' % a for a, b in (pc.get('spans') or [])[:12])
    whole = bool(pc.get('frames')) and pc.get('frames') >= total
    res['coverage'] = dict(frames=pc.get('frames'), of=total, spans=pc.get('spans'), whole=whole)
    count = ('all %d frames of the shot' % total if whole else
             '%s of the shot\'s %d frames (%s): SAMPLED, nothing is said of the other frames' % (pc.get('frames'), total, where or 'none'))
    res['says'] = ('Pictures: %s; %s. Channels set from the data: %s%s. ' % (
        pc.get('kind') or 'none', count, ', '.join(ch.get('applied') or []) or 'none',
        '; held: ' + ', '.join(ch['held']) if ch.get('held') else '') + (res.get('says') or '')
        + ''.join(' Note: %s.' % n for n in (tr.get('notes') or [])[:4]) + (' Note: %s.' % pc['note'] if pc.get('note') else '')
        + (' The burst failed: %s.' % pc['error'] if pc.get('error') else ''))


# ---------------------------------------------------------------- the report
def _json(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None


def _plain(v):
    """A result as JSON can hold it: no arrays, no functions, nothing whose name begins with an underscore."""
    if isinstance(v, dict):
        return {str(k): _plain(x) for k, x in v.items() if not str(k).startswith('_')}
    if isinstance(v, (list, tuple)):
        return [_plain(x) for x in v]
    if isinstance(v, np.ndarray):
        return _plain(v.tolist())
    if isinstance(v, (np.floating, float)):
        return float(v) if np.isfinite(v) else None
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.bool_,)):
        return bool(v)
    if callable(v):
        return 'function'
    return v


def _cell(v):
    if v is None:
        return ''
    if isinstance(v, bool):
        return 'yes' if v else 'no'
    if isinstance(v, (float, np.floating)):
        return num(v)
    if isinstance(v, (list, tuple)):
        return ' '.join(_cell(x) for x in v)
    return str(v).replace('|', '/').replace('\n', ' ')


def _short(text, most=400):
    """A sentence or two for the table at the top of the report: the text up to its last whole sentence within `most` letters."""
    if len(text) <= most:
        return text
    cut = text[:most]
    end = max(cut.rfind('. '), cut.rfind(': '))
    return cut[:end + 1] if end > most // 3 else cut.rstrip() + ' ...'


def table_md(cols, rows, most=60):
    lines = ['| ' + ' | '.join(h for _, h in cols) + ' |', '|' + '---|' * len(cols)]
    for r in rows[:most]:
        lines.append('| ' + ' | '.join(_cell(r.get(k)) for k, _ in cols) + ' |')
    if len(rows) > most:
        lines.append('\n(%d more rows in proof.json)' % (len(rows) - most))
    return '\n'.join(lines)


REPORT_KINDS = ('noise', 'character', 'compare_character', 'telemetry', 'size')      # descriptions for a reader: they owe no verdict


def resolvable(row, resolve):
    """Can a viewer tell this motion in the picture? resolve: the limit a model of viewing gives, in pixels at a
    stated number of lines: {"at_lines": 540, "step_px": .., "travel_px": .., "rms_px": .., "from": "where the
    numbers come from"}; each measure is optional, and this package states no such number of its own. A motion is
    under the limit when every measure the limit names is under it (a slow move with small steps is seen by its
    travel, a tremble without travel by its steps). Returns (True, False or None, the numbers in words); None
    where no limit was supplied: nothing is then said about a viewer."""
    keys = (('largest step', 'step_max', 'step_px'), ('travel', 'travel', 'travel_px'), ('rms about its mean', 'rms', 'rms_px'))
    if not isinstance(resolve, dict) or not any(resolve.get(k) is not None for _, _, k in keys):
        return None, 'no limit of what a viewer resolves was supplied'
    f = float(row['lines']) / float(resolve.get('at_lines') or row['lines'])
    pairs = [(name, row[key], float(resolve[lim]) * f) for name, key, lim in keys if resolve.get(lim) is not None]
    words = '; '.join('%s %s px against %s' % (n, num(v, 3), num(lim, 3)) for n, v, lim in pairs)
    return any(v >= lim for _, v, lim in pairs), words + (' (%s)' % resolve['from'] if resolve.get('from') else '')


def sizes(track, targets=None, resolve=None, width=960, shot=None, camera=None, keep=True, frame=None):
    """How large is the motion the data gives each thing the contract names, in the picture of this camera?
    track: what kit/prooftrack.py wrote for a saved file of the shot (the path `data` of each region: only the
    bound channels move); targets: the shot's targets in the contract; camera: whose camera this is, in words
    (the planned camera of the set, the camera of a locked version). No picture is read.

    Per named part, in pixels of the frame as it is delivered (frame: [width, height] of the contract; a saved
    file whose own frame has more or fewer pixels is scaled to it by the widths, and `scaled` says by how much;
    without `frame` the pixels are the file's): the step from frame to frame (RMS and largest), the travel (the
    range of its place, the larger axis) and the RMS of its place about its mean; the box the part fills at the
    middle frame. Each is held against two limits, neither of which this routine sets:
      the comparison's own floor   compare() takes a region as moved by the data only where the predicted steps
                                   vary by its `floor` in pixels on one axis, at the size the pictures are read
                                   (`width`). Under it "The picture against the data" has nothing to compare: the
                                   motion cannot be verified in this framing.
      a viewer's limit             resolvable(), from `resolve`; without it nothing is said about a viewer.
    A part of the contract that has no region here (no thing of that name in the file, or none of it seen at the
    middle frame) is named as such. A description with a list (`small`): `ok` is None, nothing passes or fails."""
    W0, H0 = (float(v) for v in track['size'])
    to = float(frame[0]) / W0 if frame and frame[0] else 1.0      # the file's pixels -> the pixels of the delivered frame
    W, H = W0 * to, H0 * to
    k = min(1.0, float(width) / W)
    floor = inspect.signature(compare).parameters['floor'].default
    try:                                                   # the tracker's own number, read where it is written: this routine sets none
        least = float(re.search(r'^SMALL = ([0-9.]+)', (Path(__file__).resolve().parent / 'prooftrack.py').read_text(), re.M)[1])
    except (OSError, TypeError, ValueError):
        least = None
    frames = [int(f) for f in track.get('frames') or []]
    res = dict(kind='size', title='The size of the led motion in the picture%s' % (': %s' % shot if shot else ''), ok=None, shot=shot, camera=camera,
               lines=int(H), read_width=int(round(W * k)), floor=floor, resolve=resolve if isinstance(resolve, dict) else None, frames=len(frames),
               lens=track.get('lens'), rows=[], small=[])
    if abs(to - 1.0) > 1e-9:
        res['scaled'] = dict(by=round(to, 6), file=[int(W0), int(H0)], frame=[int(round(W)), int(round(H))])
        if frame and len(frame) > 1 and frame[1] and abs(H0 * to - float(frame[1])) > 1.0:
            res['scaled']['note'] = 'the frame of the file has another shape than the delivered frame (%s x %s): scaled by the widths' % (frame[0], frame[1])
    seen = {}
    for reg in track.get('regions') or []:
        what = str(reg.get('what') or '')
        if what.startswith('target ') and what[7:].strip() != 'box':
            seen[what[7:].strip()] = reg
    wanted = [str(t['part']) for t in targets or [] if isinstance(t, dict) and t.get('part')] or sorted(seen)
    said = {str(t.get('part')): t.get('what') for t in targets or [] if isinstance(t, dict)}
    for part in dict.fromkeys(wanted):
        reg = seen.get(part)
        row = dict(part=part, what=said.get(part), lines=int(H))
        p = np.array([[np.nan, np.nan] if q is None else q for q in (reg or {}).get('data') or []], np.float64).reshape(-1, 2) * to
        ok = np.isfinite(p).all(axis=1) if len(p) else np.zeros(0, bool)
        near = np.array([frames[i + 1] - frames[i] == 1 and ok[i] and ok[i + 1] for i in range(min(len(frames), len(p)) - 1)], bool)
        if reg is None:
            row.update(state='could not be told', why='no thing whose name starts with %s is in this file, or none of it is in the frame at the middle frame' % part)
        elif ok.sum() < 3 or near.sum() < 2:
            row.update(state='could not be told', why='the data gives this part a place in %d of the %d frames followed: too few' % (int(ok.sum()), len(p)))
        else:
            st = np.diff(p, axis=0)[:len(near)][near]
            q = p[ok]
            box = reg['box']
            row.update(box_px=[round((box[2] - box[0]) * W, 1), round((box[3] - box[1]) * H, 1)], frames=int(ok.sum()),
                       step_rms=float(np.sqrt((st ** 2).sum(axis=1).mean())), step_max=float(np.hypot(st[:, 0], st[:, 1]).max()),
                       step_spread=float(max(np.std(st[:, 0]), np.std(st[:, 1]))),
                       travel=float(max(np.ptp(q[:, 0]), np.ptp(q[:, 1]))), rms=float(max(np.std(q[:, 0]), np.std(q[:, 1]))))
            row['compared'] = bool(row['step_spread'] * k >= floor)
            row['viewer'], row['viewer_says'] = resolvable(row, resolve)
            # the tracker's own smallest region (kit/prooftrack.py SMALL): a part that fills less had its region widened to it
            row['widened'] = bool(least and min((box[2] - box[0]), (box[3] - box[1])) <= least + 2e-4)
            if row['travel'] <= 1e-6 and row['step_max'] <= 1e-6:      # nothing at all, to the last digit: a thing to be seen, not a led motion
                row.update(state='not moved by the data', why='no bound channel moves this part in the picture')
            elif not row['compared']:
                row.update(state='too small', why='its steps vary by %s px at the %d px the pictures are read at, under the %s px below which the '
                           'comparison with the picture takes a region as not moved: this motion cannot be verified in this framing' % (
                               num(row['step_spread'] * k, 3), int(round(W * k)), num(floor, 3)))
            elif row['viewer'] is False:
                row.update(state='too small', why='under what a viewer resolves: %s' % row['viewer_says'])
            elif row['widened']:
                row.update(state='smaller than a region', why='the part fills less than the smallest region the comparison with the picture measures '
                           '(%s px of the %d px frame on a side): its region was widened, and what is measured there is mostly not this part' % (
                               num(least * min(W, H), 3), int(min(W, H))))
            else:
                row.update(state='can be told' if row['viewer'] else 'can be compared',
                           why=row['viewer_says'] if row['viewer'] else 'the comparison with the picture has steps to compare; %s' % row['viewer_says'])
        res['rows'].append(row)
        if row['state'] not in ('can be told', 'can be compared', 'not moved by the data'):
            res['small'].append(dict(part=part, state=row['state'], why=row['why'], what=row.get('what'),
                                     **{key: row.get(key) for key in ('step_rms', 'step_max', 'travel', 'rms', 'box_px')}))
    res['table'] = dict(cols=[('part', 'part'), ('box_px', 'box, px'), ('step_rms', 'step, RMS px'), ('step_max', 'largest step'), ('travel', 'travel, px'),
                              ('rms', 'RMS about its mean'), ('state', 'in this framing'), ('why', 'why')], rows=res['rows'])
    told = [r for r in res['rows'] if r['state'] in ('can be told', 'can be compared')]
    count = lambda state: sum(1 for r in res['rows'] if r['state'] == state)
    res['says'] = ('Through %s, at %d lines: of the %d parts the contract names, the data moves %d by an amount the comparison with the picture can '
                   'take up%s; %d move too little in this framing%s; %d fill less than the smallest region the comparison measures%s; %d are not moved by '
                   'the data; %d could not be told%s. %s This states sizes; the proof does not pass or fail by it.' % (
                       camera or 'the camera of this file', int(H), len(res['rows']), len(told),
                       '' if not told else ' (largest step %s px)' % '; '.join('%s %s' % (r['part'], num(r['step_max'], 3)) for r in told[:4]),
                       count('too small'),
                       ''.join(' (%s: RMS %s px about its mean, largest step %s px)' % (r['part'], num(r['rms'], 3), num(r['step_max'], 3))
                               for r in res['rows'] if r['state'] == 'too small')[:300],
                       count('smaller than a region'), ''.join(' (%s)' % r['part'] for r in res['rows'] if r['state'] == 'smaller than a region')[:200],
                       count('not moved by the data'), count('could not be told'),
                       ''.join(' (%s)' % r['part'] for r in res['rows'] if r['state'] == 'could not be told')[:200],
                       'No limit of what a viewer resolves was supplied: only the comparison\'s own floor is applied.' if not res['resolve'] else
                       'A viewer\'s limit was supplied%s.' % (' (%s)' % resolve['from'] if resolve.get('from') else '')))
    if track.get('lens') == 'bent':
        res['says'] += ' The lens of this camera bends lines and the places are predicted through a plain lens: the sizes are those of a plain lens.'
    return _keep(res, keep)


def motions_of(r):
    """What one picture result says of each motion the contract names in its shot (the regions of its targets):
    [{"shot", "motion", "state", "why"}], state: verified (the region goes with the data), failed (it is moved
    otherwise), could not be told (no evidence either way, or the lens bends lines). A result that could measure
    no region says so of the shot's motion as a whole. Nothing for a result that is not a picture test, or for a
    shot the contract does not mark as led by the data."""
    if r.get('kind') != 'picture':
        return []
    shot = r.get('shot') or str(r.get('title') or '').rpartition(': ')[2] or None
    if 'frames' not in r and r.get('ok') is None and not r.get('error'):
        return []                                          # the shot is not led by the data: nothing is owed
    bent = bool(r.get('not_checked'))
    out = []
    for x in r.get('rows') or []:
        what = str(x.get('what') or '')
        if not what.startswith('target '):
            continue
        if bent:
            state, why = 'could not be told', 'the lens of this camera bends lines and the region was predicted through a plain lens'
        elif x.get('ok') is True:
            state, why = 'verified', str(x.get('verdict'))
        elif x.get('ok') is False:
            state, why = 'failed', str(x.get('verdict'))
        else:
            state, why = 'could not be told', '%s: no evidence either way' % x.get('verdict')
        out.append(dict(shot=shot, motion=what[7:].strip(), state=state, why=why))
    if not out:
        state = 'verified' if r.get('ok') is True else 'failed' if r.get('ok') is False else 'could not be told'
        out.append(dict(shot=shot, motion='(the motion of the shot: the contract names no target that has a region)', state=state,
                        why=_short(str(r.get('error') or r.get('says') or ''), 240)))
    return out


def three_way(results):
    """The summary of a proof in three states, where report() has two: verified (every test that owes a verdict
    gave "as expected", and every motion the contract names was seen to go with the data), failed (a test is not
    as expected or did not run), not verified (nothing failed, and something could not be checked: a test that
    owed a verdict and gave none, a picture that was not checked, a named motion of which the picture gives no
    evidence). `ok` is True for verified only: what could not be checked is never reported as passed.
    Returns {"state", "ok", "verified": [titles], "failed": [{"test", "kind", "why"}], "not_verified": [{"test",
    "kind", "why", "needs"}], "reports": [titles], "motions": [...]}. needs: the evidence that would settle it.
    results: the list of a report (proof.json "results" will do: it works on what is written there).
    A row may say more of itself, whatever its kind: `reach` (where a cure of its failure lies: "data", "set",
    "plan", "shot"; with it `reach_why` and `beside`, what says so) goes with the failed entry; `needs` (what would let it give its verdict) replaces the general
    words; `judges: false` (the row describes and judges nothing) makes it a report for a reader."""
    verified, failed, missing, reports, motions = [], [], [], [], []
    for r in results:
        title, kind = r.get('title') or r.get('kind'), r.get('kind')
        ms = motions_of(r)
        motions += ms
        if r.get('ok') is False:
            failed.append(dict(test=title, kind=kind, why=('did not run: %s' % _short(str(r['error']), 240)) if r.get('error') else
                               _short(str(r.get('says') or ''), 240), **({'reach': str(r['reach'])} if r.get('reach') else {}),
                               **{k: r[k] for k in ('reach_why', 'beside') if r.get('reach') and r.get(k)}))
        elif r.get('ok') is True:
            lost = [m for m in ms if m['state'] != 'verified']
            if lost:
                missing.append(dict(test=title, kind=kind, why='%d of the %d motions the contract names could not be told from the picture: %s' % (
                    len(lost), len(ms), '; '.join('%s (%s)' % (m['motion'], m['why']) for m in lost)[:500]),
                    needs='a measurement that follows each named thing through the frame'))
            else:
                verified.append(title)
        elif kind in REPORT_KINDS or r.get('judges') is False or (kind == 'picture' and not ms):
            reports.append(title)
        elif r.get('not_checked'):
            missing.append(dict(test=title, kind=kind, why='not checked: the lens of this camera bends lines, and the regions are predicted through a plain lens',
                                needs='a prediction of the regions through the lens of this camera, or frames of the shot through a plain lens'))
        elif r.get('open'):
            missing.append(dict(test=title, kind=kind, why='a verdict was owed and could not be given: %s' % _short(str(r.get('says') or ''), 240),
                                needs=str(r.get('needs') or 'frames that follow each other in which enough of what the data moves can be confirmed')))
        else:
            missing.append(dict(test=title, kind=kind, why='the test gave no verdict: %s' % _short(str(r.get('says') or ''), 240),
                                needs=str(r.get('needs') or 'an expectation this test can hold its result against')))
    state = 'failed' if failed else 'not verified' if missing or not verified else 'verified'
    return dict(state=state, ok=True if state == 'verified' else False if state == 'failed' else None, verified=verified, failed=failed,
                not_verified=missing, reports=reports, motions=motions)


def summary_md(s):
    """The three-way summary as the head of PROOF.md."""
    md = ['**Summary: %s.** %d test(s) verified, %d failed, %d not verified, %d report(s) for a reader. What could not be checked is not '
          'counted as passed.' % (s['state'].upper(), len(s['verified']), len(s['failed']), len(s['not_verified']), len(s['reports'])), '']
    for head, rows in (('Failed', s['failed']), ('Not verified', s['not_verified'])):
        if rows:
            md += ['%s:' % head, ''] + ['- %s: %s%s' % (_cell(x['test']), _cell(x['why']), ' Needed: %s.' % x['needs'] if x.get('needs') else '')
                                        for x in rows] + ['']
    if s['motions']:
        md += ['The picture of each motion the contract names:', '', '| shot | motion | picture | why |', '|---|---|---|---|']
        md += ['| %s | %s | %s | %s |' % (_cell(m['shot']), _cell(m['motion']), m['state'], _cell(m['why'])) for m in s['motions']] + ['']
    return md


def report(folder, results=None, title=None, intro=None, three=False):
    """Write the findings: FOLDER/PROOF.md (one section per test: what it says in a sentence, its table, its plot),
    FOLDER/proof.json (every table, as numbers) and FOLDER/proof/*.png. results: what to write (default: all that
    the routines of this process have found so far). Returns {"ok", "tests", "failed", "files"}; ok is None when
    no test gave a verdict."""
    results = list(RESULTS if results is None else results)
    folder = Path(folder)
    (folder / 'proof').mkdir(parents=True, exist_ok=True)
    verdict = lambda r: ('as expected' if r.get('ok') is True else 'did not run' if r.get('error') and r.get('ok') is False else
                         'not as expected' if r.get('ok') is False else 'NO VERDICT' if r.get('open') else 'not checked' if r.get('not_checked') else 'a report')
    md = ['# %s' % (title or 'Proof: the motion and its data'), '']
    if intro:
        md += [intro, '']
    md += ['| test | result | what it says |', '|---|---|---|']
    for r in results:
        md.append('| %s | %s | %s |' % (_cell(r.get('title') or r.get('kind')), verdict(r), _short(_cell(r.get('error') or r.get('says') or ''))))
    files = []
    for i, r in enumerate(results, 1):
        md += ['', '## %d. %s' % (i, r.get('title') or r.get('kind')), '', str(r.get('error') and 'This test did not run: %s' % r['error'] or r.get('says') or ''), '']
        for name, kind, kw in r.get('_plots') or []:
            try:
                img = telemetry.plot(**kw) if kind == 'plot' else telemetry.bars(**kw)
                fn = '%02d_%s.png' % (i, re.sub(r'[^A-Za-z0-9_]+', '_', name))
                telemetry.write_png(str(folder / 'proof' / fn), img)
                files.append('proof/' + fn)
                r.setdefault('plots', []).append('proof/' + fn)
                md += ['![%s](proof/%s)' % (name, fn), '']
            except Exception as e:                         # a plot that cannot be drawn does not take the table with it
                md += ['(the plot %s could not be drawn: %s)' % (name, repr(e)[:200]), '']
        t = r.get('table')
        if t and t.get('rows'):
            md += [table_md(t['cols'], t['rows']), '']
        for k in ('film', 'beside'):
            if r.get(k):
                md += ['`%s`' % r[k], '']
    failed = [r.get('title') or r.get('kind') for r in results if r.get('ok') is False]
    not_run = [r.get('title') or r.get('kind') for r in results if r.get('ok') is False and r.get('error')]      # counted among the failed: missing evidence is not a clean report
    judged = [r for r in results if r.get('ok') is not None]
    owed = [r.get('title') or r.get('kind') for r in results if r.get('ok') is None and r.get('open')]       # a verdict was due and could not be given
    out = dict(title=title or 'Proof', created=time.time(), ok=None if not judged else not failed, tests=len(results), failed=failed, not_run=not_run,
               open=owed,
               results=[_plain({k: v for k, v in r.items() if k != 'table'}) for r in results])
    more = {}
    if three:                                              # the list asks for the summary in three states (SPEC "summary": "three")
        s3 = three_way(out['results'])
        more = dict(state=s3['state'], verified=s3['verified'], failed_why=s3['failed'], not_verified=s3['not_verified'], reports=s3['reports'],
                    motions=s3['motions'])
        out.update(ok=s3['ok'], **more)
        md[2:2] = summary_md(s3)
    (folder / 'PROOF.md').write_text('\n'.join(md) + '\n')
    tmp = folder / ('proof.json.tmp%d' % os.getpid())
    tmp.write_text(json.dumps(out, indent=1) + '\n')
    os.replace(tmp, folder / 'proof.json')
    return dict(ok=out['ok'], tests=len(results), failed=failed, not_run=not_run, open=owed, files=['PROOF.md', 'proof.json'] + files, **more)


# ---------------------------------------------------------------- a program checks itself
def check_program(program, out=None, data=None, seconds=None, rates=None, rate=None, log=print, keep=True):
    """Everything that can be said of a program without a person: its random sources, two runs, the step rates, and
    what the program itself declares in a dictionary PROOF (all of it optional):

        PROOF = dict(seconds=8.0, rates=(240, 480, 960),
                     ringdown=[dict(change=dict(push=0.0, x0=0.05), channel='x', expect=dict(hz=(1.9, 2.1), zeta=(0.04, 0.06)))],
                     sweep=[dict(input='push', output='x', f0=0.5, f1=8.0, amp=1.0, expect=dict(peaks=1))],
                     step=[dict(input='push', output='x', step=1.0, at=1.0)],
                     cause=[dict(change=dict(bump=None), at=2.0, moves=['x'], still=['lamp'])],
                     ranges=[dict(channel='x', measure='absmax', between=(0, 0.3), unit='m')])

    program: the path of the program. With `out` the report is written there (PROOF.md, proof.json, proof/). data: the
    data folder the ranges are measured on (default: a fresh run at the working rate). Returns the results."""
    found = []

    def run(fn, *a, **kw):
        try:
            found.append(fn(*a, keep=False, **kw))
        except Exception as e:                             # one test that breaks does not take the others with it
            found.append(dict(kind=getattr(fn, '__name__', 'test'), title='%s %s' % (getattr(fn, '__name__', 'test'), kw.get('name') or ''),
                              ok=False, error=repr(e)[:400]))
        log('proof: %-9s %s' % (found[-1].get('kind'), (found[-1].get('error') or found[-1].get('says') or '')[:200]))
    path = Path(program)
    text = path.read_text()
    names = None
    if data and (Path(data) / 'channels.npz').is_file():
        saved = load(data)
        names = saved.names
        if rate is None:                                   # the clock the saved data was made at is the one to test
            rate = saved.rate
    run(no_hidden_noise, text, channels=names)
    try:
        mod = load_program(path)
        go = runner(mod, seconds)
    except Exception as e:
        found.append(dict(kind='protocol', title='The program as the tests see it', ok=False,
                          error='the program cannot be driven: %s. It needs make(rate=..., **changes) -> (state, step, read), see the card proof.md' % repr(e)[:300]))
        log('proof: protocol', found[-1]['error'])
        mod, go = None, None
    decl = getattr(mod, 'PROOF', None) if mod else None
    decl = decl if isinstance(decl, dict) else {}
    if go:
        work = float(rate or go.rate)
        rs = tuple(rates or decl.get('rates') or (work / 2, work, work * 2))
        run(repeat, go, rate=work)
        # Always compare the clock the scene used. converge diagnoses a missing finer reference.
        if work not in [float(r) for r in rs]:
            rs += (work,)
        run(converge, go, rates=rs, rate=work)
        for d in decl.get('ringdown') or []:
            try:
                r = go(rate=work, seconds=d.get('seconds'), **(d.get('change') or {}))
                label, y = _col(r, d['channel'])
                found.append(ringdown(y, work, start=d.get('start'), name=label, expect=d.get('expect'), keep=False))
            except Exception as e:
                found.append(dict(kind='ringdown', title='Ring-down of %s' % d.get('channel'), ok=False, error=repr(e)[:400]))
            log('proof: ringdown  %s' % (found[-1].get('error') or found[-1].get('says') or '')[:200])
        for d in decl.get('sweep') or []:
            run(sweep, go, d['f0'], d['f1'], **{k: v for k, v in d.items() if k not in ('f0', 'f1')}, rate=work)
        for d in decl.get('step') or []:
            run(step_response, go, **d, rate=work)
        for d in decl.get('cause') or []:
            run(cause, go, d.get('change') or {}, {k: d[k] for k in ('at', 'moves', 'still', 'rest') if k in d}, rate=work, base=d.get('base'),
                seconds=d.get('seconds'), name=d.get('what'))
        if decl.get('ranges'):
            try:
                D = load(data) if names is not None else None
                if D is None:
                    D = go(rate=work)
                found.append(ranges(D, decl['ranges'], name='ranges the program states', keep=False))
            except Exception as e:
                found.append(dict(kind='ranges', title='The data against the ranges the program states', ok=False, error=repr(e)[:400]))
            log('proof: ranges    %s' % (found[-1].get('error') or found[-1].get('says') or '')[:200])
    if keep:
        RESULTS.extend(found)
    if out:
        report(out, found, title='Proof of %s' % path.name,
               intro='What `%s` is, measured by `kit/proofs.py` on the program itself. A test "as expected" met what the program or the scene stated; '
                     '"a report" has no stated expectation and is for a reader.' % path.name)
    return found


# ---------------------------------------------------------------- the proof run of a scene
def _beside(folder):
    """The SHA-256 of what a program keeps in its data folder beside the three files every version has (a table, a
    ground, the file of another package), by name: the files that make a version as the kit names them
    (kit/channels.py names(): a file of another name is not carried and not compared), every file where the kit
    has no such list. NOTES.md is not the program's: the data lane puts it there after its runs."""
    mod = telemetry.reader()
    if mod is not None and hasattr(mod, 'names'):
        found = list(mod.names(folder))
    else:
        found = sorted(q.name for q in Path(folder).iterdir() if q.is_file())
    return {n: digest(Path(folder) / n) for n in found if 'data/' + n not in PINNED and n != 'NOTES.md' and (Path(folder) / n).is_file()}


def _same_data(a, b, pinned=None):
    """Two data folders: are they the same numbers, and are the other files a program keeps beside them the same
    bytes? pinned: the names a run pins (data/NAME, ...) where b is the data of a film: a file that only b has and
    that the pin does not name is not of the version (a shot's build left it there) and is not held against it.
    Returns (same, [(channel, largest difference)])."""
    A, B = load(a), load(b)
    rows = []
    for key in ('rate', 't0'):
        d = abs(getattr(A, key) - getattr(B, key))
        rows.append(dict(channel='(%s)' % key, max=d, same=d == 0))
    for name in sorted(set(A.names) | set(B.names)):
        if name not in A or name not in B or A[name].shape != B[name].shape:
            rows.append(dict(channel=name, max=None, same=False))
        else:
            d = float(np.max(np.abs(A[name] - B[name]))) if A[name].size else 0.0
            rows.append(dict(channel=name, max=d, same=d == 0))
    ev = [json.dumps(e, sort_keys=True) for e in A.events()] == [json.dumps(e, sort_keys=True) for e in B.events()]
    rows.append(dict(channel='(events)', max=None, same=ev))
    left, right = _beside(a), _beside(b)
    for name in sorted(set(left) | set(right)):
        if name in left or pinned is None or 'data/' + name in pinned:
            rows.append(dict(channel=name, max=None, same=left.get(name) == right.get(name)))
    return all(r['same'] for r in rows), rows


def _program_folder(folder, work, contract=None):
    """A copy of the folder a program lies in, without its data, as work/out: the program, its neighbours of any kind
    (a table of any suffix, a module in a sub-folder) and the scene's contract. Scene files and pictures are no
    input of a simulation and stay where they are."""
    import shutil
    out = Path(work) / 'out'
    out.mkdir(parents=True, exist_ok=True)
    skip = ('.blend', '.blend1', '.exr', '.png', '.jpg', '.jpeg', '.mp4', '.mov', '.wav')
    for q in sorted(Path(folder).iterdir()):
        if q.name in ('data', '__pycache__') or q.name.startswith('.') or q.suffix.lower() in skip:
            continue
        if q.is_file() and q.stat().st_size < 64e6:
            shutil.copyfile(q, out / q.name)
        elif q.is_dir() and any(q.glob('*.py')) and sum(f.stat().st_size for f in q.rglob('*') if f.is_file()) < 64e6:
            shutil.copytree(q, out / q.name, ignore=shutil.ignore_patterns('__pycache__'), dirs_exist_ok=True)      # a module in a sub-folder
    if contract and os.path.isfile(str(contract)) and not (out / 'contracts.json').exists():
        shutil.copyfile(str(contract), out / 'contracts.json')       # a program may plan its run from the contract beside it
    return out


def lane_run(folder, scratch, name=PROGRAM, timeout=900, contract=None):
    """The data lane's own run of a program, where the kit has it (kit/channels.py run_program: twice, each time from
    the folder above out/, the kit on the path, one thread; the two results must be the same bytes and fit the
    contract beside the program), in a copy under `scratch`. Returns (the lane's record, the data folder, what it
    said), or None where the kit has no such function."""
    mod = telemetry.reader()
    fn = getattr(mod, 'run_program', None) if mod is not None else None
    if fn is None:
        return None
    out = _program_folder(folder, scratch, contract)
    said = []
    rec = fn(str(out / name), int(timeout), lambda *a: said.append(' '.join(str(x) for x in a)))
    return rec, out / 'data', said


def run_program(folder, scratch, name=PROGRAM, timeout=900, contract=None):
    """Run the program the way a scene does (`python3 out/simulate.py` from the folder above out/, with its
    neighbours and the scene's contract beside it, the kit on the path, one thread) in a copy under `scratch`,
    and return the data folder it wrote. (Where the kit has the data lane, lane_run is used first: its own function.)"""
    work = Path(scratch)
    _program_folder(folder, work, contract)
    kit = os.path.dirname(os.path.abspath(__file__))
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
    env['PYTHONPATH'] = kit + (os.pathsep + env['PYTHONPATH'] if env.get('PYTHONPATH') else '')
    p = subprocess.run([sys.executable, 'out/' + name], cwd=str(work), capture_output=True, text=True, timeout=timeout, env=env)
    if p.returncode or not (work / 'out' / 'data' / 'channels.npz').is_file():
        raise RuntimeError('`python3 out/%s` gave no data (exit %s): %s' % (name, p.returncode, (p.stdout + p.stderr)[-400:]))
    return work / 'out' / 'data'


def _bytes_result(used, pin, meta):
    """Which bytes a proof read, against what the run pinned and against what META.json says of its own files."""
    want = (pin or {}).get('map') or {}
    said = (meta or {}).get('sha256') or {}
    rows = []
    expected = set(PINNED) | {PROGRAM}
    for name in sorted(set(used) | set(want) | expected):
        got, pinned_ = used.get(name), want.get(name)
        rows.append(dict(file=name, sha256=got, pinned=pinned_, short=(got or '')[:16] or 'missing',
                         state='not pinned' if pinned_ is None else 'missing' if got is None else 'the pinned bytes' if got == pinned_ else 'NOT the pinned bytes',
                         meta=None if name.split('/')[-1] not in said else said[name.split('/')[-1]] == got))
    bad = [r for r in rows if r['state'] != 'the pinned bytes']      # also a file of the four that the pin does not name: a pin of a part proves nothing
    stale = [r['file'] for r in rows if r['meta'] is False]
    res = dict(kind='bytes', title='The bytes this proof read', rows=rows, pinned=pin is not None and expected <= set(want), record=(pin or {}).get('record'),
               ok=None if pin is None else not (bad or stale),
               table=dict(cols=[('file', 'file'), ('short', 'SHA-256 (first 16 of 64)'), ('state', 'against the run\'s pinned map'),
                                ('meta', 'as META.json says')], rows=rows))
    res['says'] = ('This proof read %d file(s); their SHA-256 are in proof.json. ' % len(used) + (
        'The run pins no data (no chosen map in the run\'s records): there is nothing to hold these bytes against.' if pin is None else
        'The run pins its data in %s: %s.' % (res['record'], 'all %d files are the pinned bytes' % len(rows) if not bad else
                                              'NOT what was read: ' + ', '.join('%s (%s)' % (r['file'], r['state']) for r in bad)
                                              + '. Everything below speaks of the bytes that were read, not of the pinned ones'))
        + (' META.json does not describe the file(s) beside it: %s.' % ', '.join(stale) if stale else ''))
    return res


def _lock_result(shots, at, pin=None):
    """What each shot's lock said about its data: the three rules a data-led shot adds to check/check.json, each of
    which must be the literal true for every led shot, and the lock's own pin (`data.pin` of check.json), which
    must be the run's where the run pins its data: a lock made of another version of the data says nothing here."""
    keys = ('data_match_ok', 'data_noise_ok', 'data_sampling_ok')
    want = (pin or {}).get('map') or None
    rows = []
    for s in shots:
        chk = _json(at(s.get('check'))) if s.get('check') else None
        rep = chk.get('report', chk) if isinstance(chk, dict) else {}
        rules = rep.get('rules') if isinstance(rep.get('rules'), dict) else rep
        own = (rep.get('data') or {}).get('pin') if isinstance(rep, dict) and isinstance(rep.get('data'), dict) else None
        rows.append(dict(shot=s['id'], **{k: (rules.get(k) if isinstance(rules, dict) else None) for k in keys},
                         # (as the data lane admits a lock, simlane.within: every file the run pins, with its bytes; a file more that
                         # a shot's own build left in its folder is not of the version and not held against it)
                         pin=None if not want else 'none' if not isinstance(own, dict) else 'the run\'s' if all(own.get(k) == v for k, v in want.items()) else 'ANOTHER',
                         found='yes' if isinstance(chk, dict) else 'no check.json'))
    led = [r for s, r in zip(shots, rows) if s.get('led') is not False]
    missing = ['%s %s' % (r['shot'], k) for r in led for k in keys if r[k] is not True]
    missing += ['%s pin (%s)' % (r['shot'], r['pin']) for r in led if r['pin'] in ('none', 'ANOTHER')]
    seen = [r[k] for r in led for k in keys if r[k] is not None]
    res = dict(kind='lock', title='What the lock said about the data', rows=rows, ok=None if not led else not missing,
               table=dict(cols=[('shot', 'shot'), ('data_match_ok', 'the file reproduces the data'), ('data_noise_ok', 'no noise on what is bound'),
                                ('data_sampling_ok', 'sampled finely enough for the shutter'), ('pin', 'the lock\'s pin'), ('found', 'check.json')], rows=rows))
    res['says'] = ('No shot of this run is led by data.' if not led else
                   'The locks of %d led shot(s) carry %d of %d data rule results%s: %s.' % (
                       len(led), len(seen), 3 * len(led), ', and each lock\'s pin is held against the run\'s' if want else '',
                       'all hold' if not missing else 'failed or missing: ' + ', '.join(missing)))
    return res



def _pictures_of(s, at):
    """The rendered frames a shot of the list names: {frame: file}. Either a plain map, or {"pattern": "frames/%04d.png",
    "offset": 1000, "frames": [1, 2, ...]} (the file of frame f is pattern % (offset + f))."""
    pc = s.get('pictures') or {}
    if 'pattern' in pc:
        got = {int(f): at(pc['pattern'] % (int(pc.get('offset', 0)) + int(f))) for f in pc.get('frames') or []}
    else:
        got = {int(k): at(v) for k, v in pc.items()}
    return {f: p for f, p in got.items() if p and os.path.isfile(p)}


def all_of(spec_path, out, log=print):
    """The proof run of a scene, from the list proofrun.py wrote (SPEC.json; paths in it count from its folder):
    which bytes were read and whether they are the ones the run pinned, what the locks said about the data, the
    program twice (the same data, and the data the film was made from), the step rates and what the program
    declares, the ranges the contract states, the picture of each shot against the data, the telemetry film of
    each shot, alone and beside the scene's film. Each part that cannot run says why and the others go on.
    Writes OUT/PROOF.md, proof.json, proof/*.png, telemetry_<shot>/telemetry.mp4 and beside.mp4. Returns 0."""
    import shutil
    spec_path = Path(spec_path).resolve()
    base, out = spec_path.parent, Path(out)
    out.mkdir(parents=True, exist_ok=True)
    spec = json.loads(spec_path.read_text())
    at = lambda p: None if not p else str(p if os.path.isabs(str(p)) else base / p)
    found, t0 = [], time.time()

    def part(kind, title, fn):
        try:
            r = fn()
        except Exception as e:
            import traceback
            traceback.print_exc()
            r = dict(kind=kind, title=title, ok=False, error=repr(e)[:500])
        for x in (r if isinstance(r, list) else [r]):
            found.append(x)
            log('proof: %-9s %s' % (x.get('kind'), (x.get('error') or x.get('says') or '')[:240]))
    contract = _json(at(spec.get('contract'))) or {}
    data, prog = at(spec.get('data')), at(spec.get('program'))
    shots = spec.get('shots') or []
    fps = float(spec.get('fps', 24))
    try:
        refs = reference_tracks(at(spec['reference']), say=lambda line: log('proof: ' + line)) if spec.get('reference') else []
    except (OSError, ValueError):
        refs = []
    have = bool(data and os.path.isfile(os.path.join(data, 'channels.npz')))
    # before anything is read: which bytes these are
    named = tuple((spec.get('pinned') or {}).get('map') or ())
    part('bytes', 'The bytes this proof read', lambda: _bytes_result(bytes_used(data, prog, named) if have else {}, spec.get('pinned'),
                                                                       _json(os.path.join(data, 'META.json')) if have else None))
    try:
        D = load(data) if have else None
    except Exception as exc:
        D = None
        found.append(dict(kind='data', title='The data of the scene', ok=False, error=repr(exc)[:500]))
    if not have:
        found.append(dict(kind='data', title='The data of the scene', ok=False, error='no data folder was found for this run'))
    if shots and spec.get('lock_rows', True):              # (a list made before any shot is locked has no lock to read)
        part('lock', 'What the lock said about the data', lambda: _lock_result(shots, at, spec.get('pinned')))
    scratch = out / 'runs'
    if prog and os.path.isfile(prog) and spec.get('program_tests', True):
        name = os.path.basename(prog)

        def twice():
            folder, limit, con = os.path.dirname(prog), spec.get('program_s', 900), at(spec.get('contract'))
            if spec.get('program_ref'):                    # the read-only pack the scene's run of the program had beside out/, as ref/:
                for letter in ('a', 'b'):                  # both runs here get the same one, where the program is run from
                    (scratch / letter).mkdir(parents=True, exist_ok=True)
                    ref = scratch / letter / 'ref'
                    if ref.is_symlink():
                        ref.unlink()
                    if not ref.exists():
                        ref.symlink_to(at(spec['program_ref']), target_is_directory=True)
            cols = [('channel', 'channel'), ('max', 'largest difference'), ('same', 'the same')]
            try:
                lane, plain = lane_run(folder, scratch / 'a', name, limit, contract=con), ''
            except Exception as e:                         # a folder the lane's function cannot take (no lane made it): said, and run the plain way
                lane, plain = None, 'The data lane\'s function could not take this program (%s). ' % repr(e)[:200]
            if lane is not None:                           # the data lane's own function: the scene's way, not a second way of this package
                rec, a, said = lane
                if len(rec.get('seconds') or []) < 2 or rec.get('deterministic') is None:
                    raise RuntimeError('the data lane\'s run of the program (kit/channels.py run_program) did not finish two runs: %s'
                                       % '; '.join(rec.get('problems') or said)[-400:])
                same = exact = bool(rec['deterministic'])
                more = [q for q in rec.get('problems') or [] if 'different bytes' not in q]
                rows = [dict(channel='(every file of the data folder, by its SHA-256)', max=None, same=same)]
                res = [dict(kind='program', title='The program run twice, as the scene runs it', ok=same, rows=rows, same_bytes=exact,
                            how='kit/channels.py run_program', lane=dict(ok=rec.get('ok'), problems=rec.get('problems'), seconds=rec.get('seconds')),
                            table=dict(cols=cols, rows=rows),
                            says='`out/%s` was run as the data lane runs it (kit/channels.py run_program: twice, each time from the folder above '
                                 'out/, the kit on the path, one thread, %s s for a run): the two runs wrote %s.%s' % (
                                     name, limit, 'the same bytes' if same else 'DIFFERENT bytes',
                                     ' The lane\'s own check of what was written adds: %s.' % '; '.join(more)[:400] if more else ''))]
                if not (a / 'channels.npz').is_file():     # the lane's function takes away a result it does not accept: one plain run for the comparison below
                    a = run_program(folder, scratch / 'b', name, limit, contract=con)
            else:
                a = run_program(folder, scratch / 'a', name, limit, contract=con)
                b = run_program(folder, scratch / 'b', name, limit, contract=con)
                same, rows = _same_data(a, b)
                exact = bytes_used(a) == bytes_used(b)
                res = [dict(kind='program', title='The program run twice, as the scene runs it', ok=same, rows=rows, same_bytes=exact,
                            how='python3 out/' + name, table=dict(cols=cols, rows=rows),
                            says=plain + '`python3 out/%s`, run twice, wrote %s.' % (name, ('the same data both times' + (', byte for byte' if exact else
                                                                             ' (the same numbers; the files differ in their bytes)')) if same else
                                                                             'different data: %s' % ', '.join(r['channel'] for r in rows if not r['same'])[:200]))]
            if D is not None:
                same, rows = _same_data(a, data, named if spec.get('pinned') else None)      # with every file the program keeps beside its channels
                exact = bytes_used(a) == bytes_used(data)
                prov = bool(D.meta.get('provisional'))
                res.append(dict(kind='program', title='The data the film was made from against the program', ok=None if prov else same, rows=rows,
                                same_bytes=exact, table=dict(cols=cols, rows=rows),
                                says=(('The data of the film is what the program gives' + (', byte for byte.' if exact else
                                       ' (the same numbers; the files differ in their bytes).')) if same else
                                      'The data of the film is not what the program gives now: %s.' % ', '.join(r['channel'] for r in rows if not r['same'])[:200])
                                + (' The data of the film is marked provisional: it is a first plain version, not the program\'s.' if prov else '')))
            return res
        part('program', 'The program run twice', twice)
        part('protocol', 'The tests of the program', lambda: check_program(
            scratch / 'a' / 'out' / name if (scratch / 'a' / 'out' / name).is_file() else prog, data=data if D is not None else None,
            seconds=spec.get('seconds'), rates=spec.get('rates'), rate=D.rate if D is not None else None, log=lambda *a: None, keep=False))
    elif spec.get('program_tests', True):
        found.append(dict(kind='program', title='The program', ok=False, error='the run has no program beside its data: only the data itself is checked'))
    table = (contract.get('proof') or {}).get('ranges') if isinstance(contract.get('proof'), dict) else None
    if D is not None and table:
        part('ranges', 'Stated ranges', lambda: ranges(D, table, name='ranges the contract states', keep=False))
    bound = [c.get('name') for c in (contract.get('data') or {}).get('channels') or [] if isinstance(c, dict) and c.get('kind') != 'free']
    for s in shots if spec.get('sizes') else []:           # config proof_at: how large the led motion is in the picture of this camera
        if s.get('led') is False:
            continue

        def size_(s=s):
            title = 'The size of the led motion in the picture: %s' % s['id']
            try:                                           # a description: a size that cannot be measured is said, and is no failed test
                if D is None or not s.get('blend'):
                    raise RuntimeError('no saved file of this shot with a camera%s' % ('; ' + s['note'] if s.get('note') else ''))
                track = predict(at(s['blend']), data, at(spec['contract']), s['id'], out / ('sized_%s.json' % s['id']), blender=spec.get('blender'),
                                seconds=int(spec.get('track_s', 900)), log=log, frames_before=s.get('frames_before', 0))
            except Exception as e:
                return dict(kind='size', title=title, ok=None, shot=s['id'], camera=s.get('camera_of'), rows=[], small=[], unmeasured=repr(e)[:400],
                            says='The sizes could not be measured through %s: %s' % (s.get('camera_of') or 'the camera of this file', repr(e)[:300]))
            con = next((x for x in contract.get('shots') or [] if isinstance(x, dict) and str(x.get('id')) == str(s['id'])), {})
            return sizes(track, con.get('targets'), resolve=spec.get('resolve'), width=int(spec.get('width', 960)), shot=s['id'],
                         camera=s.get('camera_of'), keep=False, frame=contract.get('resolution'))
        part('size', 'The size of the led motion in the picture: %s' % s['id'], size_)
    for s in shots if spec.get('picture', True) else []:
        sid, pics = s['id'], _pictures_of(s, at)
        if s.get('led') is False:                          # the contract marks the shots the data leads, and this is not one
            found.append(dict(kind='picture', title='The picture against the data: %s' % sid, ok=None,
                              says='The contract does not mark this shot as led by the data: its picture is not held against it.'))
            continue
        pairs = sum(1 for f in pics if f + 1 in pics)
        ask = None
        if pairs < 8 and int(spec.get('burst', 0)) > 0 and s.get('blend') and D is not None:
            a, b = busiest(D, bound, s['frames'], s.get('frames_before', 0), fps, int(spec['burst']))
            ask = dict(dir=str(out / ('burst_%s' % sid)), frames=(a, b), width=int(spec.get('burst_width', 640)), samples=int(spec.get('burst_samples', 16)),
                       seconds=int(spec.get('burst_s', 600)))
        if D is not None and s.get('blend') and (pairs >= 8 or ask):
            def pict(s=s, sid=sid, pics=pics, ask=ask):
                use = list(range(ask['frames'][0], ask['frames'][1] + 1)) if ask else choose_frames(pics, int(spec.get('most_frames', 1000)), int(spec.get('block', 120)))
                track = predict(at(s['blend']), data, at(spec['contract']), sid, out / ('track_%s.json' % sid), frames=use, blender=spec.get('blender'),
                                seconds=int(spec.get('track_s', 900)), log=log, frames_before=s.get('frames_before', 0), burst=ask,
                                lens_rays=bool(spec.get('lens_rays')), see=bool(spec.get('evidence')),
                                exposed=spec.get('picture_by') == 'exposed', **(dict(geometry=True) if spec.get('geometry') else {}))
                kind = s.get('kind')
                if ask:
                    made = track.get('burst') or {}
                    pics = {int(f): os.path.join(made.get('dir') or ask['dir'], '%04d.png' % int(f)) for f in made.get('frames') or []}
                    kind = 'a burst rendered for this check: %s, %s samples' % ('x'.join(str(v) for v in made.get('size') or []), made.get('samples'))
                if kind == 'farm':
                    _check_farm(s.get('farm_source'), sid, at(s['blend']), pics, use, contract.get('resolution'))
                r = picture(pics, track, width=int(spec.get('width', 960)), jobs=spec.get('jobs'), ffmpeg=spec.get('ffmpeg'), keep=False,
                            evidence=bool(spec.get('evidence')), by=spec.get('picture_by'), place=bool(spec.get('place')))
                seen = _followed(track, use)               # not the frames that were asked for: the ones the tracker got to before its clock ran out
                r['pictures'] = dict(kind=kind, frames=len(seen), asked=len(use), of=len(pics), spans=spans(seen), shot_frames=s.get('frames'), note=s.get('note'),
                                     error=(track.get('burst') or {}).get('error'))
                r['track'] = dict(notes=track.get('notes'), channels=track.get('channels'), file='track_%s.json' % sid,
                                  frames_before=track.get('frames_before'), exposure_middle=track.get('exposure_middle'))
                _picture_words(r)
                if spec.get('frame_digests'):              # which bytes were looked at: a later reader can say whether the film is made of them
                    r['pictures']['digests'] = {str(f): digest(pics[f]) for f in seen if f in pics and os.path.isfile(pics[f])}
                if ask and not spec.get('keep_burst'):
                    shutil.rmtree(ask['dir'], ignore_errors=True)
                return r
            part('picture', 'The picture against the data: %s' % sid, pict)
            if found and found[-1].get('kind') == 'picture' and isinstance(found[-1].get('camera'), dict):
                found.insert(len(found) - 1, camera_result(found[-1]['camera'], sid))      # a row of its own: it needs no picture and no lens
            if found and found[-1].get('kind') == 'picture' and found[-1].get('rows') and not found[-1].get('not_checked') and spec.get('character', True):
                # how the picture moves, as a description: what the data predicts, what the frames show, and a reference film beside it
                part('character', 'The character of the motion in the picture: %s' % sid,
                     lambda r=found[-1], sid=sid: picture_character(r, fps, shot=sid, reference=refs, keep=False))
        elif D is not None:
            found.append(dict(kind='picture', title='The picture against the data: %s' % sid, ok=False,
                              error='no %s for this shot%s' % ('saved shot file' if not s.get('blend') else 'rendered frames that follow each other',
                                                               '; ' + s['note'] if s.get('note') else '')))
        if spec.get('truth') and D is not None and s.get('blend'):
            # config proof_truth: what the render passes of this shot say (drivers/truthrun.py left the record), a row of its own,
            # and what it settles in the picture's row above (kit/truth.py compose()). Without the key nothing of this is read.
            def passes(s=s, sid=sid, pics=pics):
                import truth
                tr = truth.read(at(spec['truth'].get('dir')), sid, at(s['blend']), data, judge=spec['truth'].get('mode') == 'judge',
                                pictures=pics if s.get('kind') == 'farm' else None)
                pic = next((x for x in reversed(found) if x.get('kind') == 'picture' and str(x.get('title') or '').rsplit(': ', 1)[-1].upper() == str(sid).upper()), None)
                if pic is not None and not pic.get('error'):
                    truth.compose(pic, tr)
                truth.camera_once(next((x for x in reversed(found) if x.get('kind') == 'camera' and str(x.get('shot') or '').upper() == str(sid).upper()), None), tr)
                return tr
            part('truth', 'The render against the data: %s' % sid, passes)
    film_file = at(spec.get('film'))
    if D is not None and shots and spec.get('telemetry', True):
        ready = at(spec.get('film_ready'))
        limit = time.time() + float(spec.get('film_wait_s', 0))
        while film_file and ready and not os.path.exists(ready) and time.time() < limit:      # the scene's film is being made beside this task
            time.sleep(5)
        usable = bool(film_file and os.path.isfile(film_file) and (not ready or os.path.exists(ready)))
        for s in [s for s in shots if s.get('led') is not False]:
            def tele(s=s):
                r = telemetry.film(D, (1, int(s['frames'])), out / ('telemetry_%s' % s['id']), contract=at(spec.get('contract')), fps=fps,
                                   beside=film_file if usable else None, film_start=int(s.get('film_start', 0)), jobs=spec.get('jobs'),
                                   ffmpeg=spec.get('ffmpeg'), log=log, frames_before=int(s.get('frames_before', 0)))
                for f in (out / ('telemetry_%s' % s['id'])).glob('[0-9]*.png'):      # the pictures are in the film; a thousand of them are not kept twice
                    f.unlink()
                return dict(kind='telemetry', title='The telemetry film: %s' % s['id'], ok=None if not r.get('error') else False, error=r.get('error'),
                            film=os.path.relpath(r['file'], out) if r.get('file') else None, beside=os.path.relpath(r['beside'], out) if r.get('beside') else None,
                            rows=r.get('rows'), left_out=r.get('left_out'), frames=r.get('frames'), seconds=r.get('seconds'), covered=r.get('covered'),
                            says='%d frames (%.3f s to %.3f s of the scene), the channels %s%s%s%s.' % (
                                r['frames'][1] - r['frames'][0] + 1, r['seconds_of'][0], r['seconds_of'][1], ', '.join(r.get('rows') or []),
                                '; beside the film in beside.mp4' if r.get('beside') else
                                '; the scene\'s film was not there to put it beside' if film_file and not usable else
                                '; ' + str(spec['film_note']) if spec.get('film_note') else '',
                                '; left out for want of room: %s' % ', '.join(r['left_out']) if r.get('left_out') else '',
                                '' if r.get('covered') else '; the data does not cover the whole shot (it holds %.3f s to %.3f s)' % tuple(r['data_covers'])))
            part('telemetry', 'The telemetry film: %s' % s['id'], tele)
    shutil.rmtree(scratch, ignore_errors=True)
    left = [words for key, words in (('program_tests', 'the runs and the tests of the program'), ('picture', 'the picture against the data'),
                                     ('telemetry', 'the telemetry film')) if spec.get(key) is False]
    rep = report(out, found, title='Proof of %s' % (spec.get('run') or 'the scene'),
                 intro='Made by `kit/proofs.py all` for the run `%s`: what could be checked without a person. "as expected" means a stated expectation was '
                       'met; "not as expected" that it was not; "did not run" that the evidence is missing (it counts against the run like a failed '
                       'expectation); "NO VERDICT" that a check which owes a verdict could not give one (the picture of a shot the data moves, with too '
                       'little confirmed): what it was to show is then NOT shown; "not checked" that the lens of the shot bends lines, so that its picture '
                       'part says nothing and the row of the camera stands alone; "a report" is for a reader to judge.%s%s' % (
                           spec.get('run') or '', ' Left out on request: %s.' % '; '.join(left) if left else '',
                           ' ' + str(spec['release_note']) if spec.get('release_note') else ''),
                 three=spec.get('summary') == 'three')
    done = dict(rep, seconds=round(time.time() - t0, 1), run=spec.get('run'), shots=[s['id'] for s in shots],
                bytes=bytes_used(data, prog, named) if have else {})
    (out / 'done.json').write_text(json.dumps(done, indent=1) + '\n')
    log('proof: %d tests, %s%s; %.0f s' % (rep['tests'], 'nothing against' if not rep['failed'] else 'not as expected: ' + '; '.join(rep['failed']),
                                         '; NO VERDICT: ' + '; '.join(rep['open']) if rep.get('open') else '', done['seconds']))
    if rep.get('state'):
        log('proof: summary %s; not verified: %s' % (rep['state'], '; '.join(x['test'] for x in rep['not_verified']) or 'none'))
    return 0


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(prog='proofs.py', description='Tests of a simulation program and of the picture against its data.')
    sub = ap.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('run', help='everything a program declares, and the report')
    a.add_argument('program')
    a.add_argument('--out')
    a.add_argument('--data')
    a.add_argument('--seconds', type=float)
    a = sub.add_parser('noise', help='where a program draws random numbers')
    a.add_argument('program')
    a = sub.add_parser('frames', help='the picture of a shot against its data')
    a.add_argument('where')
    a.add_argument('--shot')
    a.add_argument('--channel', action='append')
    a.add_argument('--box', action='append', help='x0,y0,x1,y1 in shares of the frame from the top left; may be given several times')
    a.add_argument('--out')
    a.add_argument('--width', type=int, default=960)
    a.add_argument('--jobs', type=int)
    a.add_argument('--blender')
    a.add_argument('--ffmpeg')
    a.add_argument('--burst', type=int, default=48, help='frames to render where the shot has no rendered frames that follow each other; 0: never')
    a.add_argument('--by', choices=['exposed'], help='exposed: the picture as the camera exposes it, things in windows that travel, three answers (off unless asked)')
    a.add_argument('--place', action='store_true', help='with --by exposed: the place of a named thing in the file is held to the path the data gives it (off unless asked)')
    a = sub.add_parser('character', help='how a camera channel of the data moves the picture, before anything is rendered')
    a.add_argument('data', help='the data folder (out/data)')
    a.add_argument('--camera', required=True, help='the pose channel of the camera')
    a.add_argument('--fov', type=float, required=True, help='degrees the picture covers across')
    a.add_argument('--points', nargs='*', default=[], help='x,y,depth: the pixel where a point is seen at rest and its metres along the view (or far); '
                                                          'at:X,Y,Z: its own coordinates')
    a.add_argument('--carrier', help='the pose channel of the thing the points are fixed to (default: the world)')
    a.add_argument('--size', default='1920x1080')
    a.add_argument('--fps', type=float, default=24.0)
    a.add_argument('--frames', help='A:B, frames of a shot')
    a.add_argument('--frames-before', type=int, default=0)
    a.add_argument('--seconds', help='A:B, seconds of the scene (default: all the data)')
    a.add_argument('--rate', type=float, help='pictures a second to sample at (default: --fps)')
    a.add_argument('--reference', help='a reference pack, or its folder of measures, to set beside')
    a.add_argument('--cutoff', type=float, default=CUTOFF, help='times a second: what is faster is the fast part of the motion (default 1)')
    a.add_argument('--bands', help='lo:hi,lo:hi,...,lo: the bands of the fast part, a second (default: octaves from the cut-off up to half the pictures a second)')
    a.add_argument('--out', help='a folder for PROOF.md, proof.json and the plots')
    a = sub.add_parser('all', help='the proof run of a scene')
    a.add_argument('spec')
    a.add_argument('out')
    o = ap.parse_args(argv)
    if o.cmd == 'run':
        out = o.out or os.path.dirname(os.path.abspath(o.program))
        found = check_program(o.program, out, data=o.data, seconds=o.seconds)
        bad = [r for r in found if r.get('ok') is False]
        print('proof: %d tests, %d not as expected; %s' % (len(found), len(bad), os.path.join(out, 'PROOF.md')))
        return 1 if bad else 0
    if o.cmd == 'noise':
        r = no_hidden_noise(Path(o.program).read_text())
        for s in r['sources']:
            print('%5d  %-14s %-28s %s' % (s['line'], s['kind'], s['call'], s['seed'] or ''))
        print(r['says'])
        return 0
    if o.cmd == 'frames':
        chans = [c for v in o.channel or [] for c in v.split(',') if c]
        boxes = [[float(x) for x in b.split(',')] for b in o.box or []]
        r = frames_check(o.where, o.shot, out=o.out, channels=chans or None, boxes=boxes or None, width=o.width, jobs=o.jobs, blender=o.blender, ffmpeg=o.ffmpeg,
                         burst=o.burst, by=o.by, place=o.place)
        out = Path(o.out or 'proof_frames_%s' % r.get('shot'))
        report(out, [r], title='The picture of %s against its data' % r.get('shot'))
        print(table_md(r['table']['cols'], r['rows']) if r.get('rows') else '')
        print(r['says'])
        return 0
    if o.cmd == 'character':
        pts = []
        for p in o.points:
            v = p.split(':', 1)[1].split(',') if p.startswith('at:') else p.split(',')
            pts.append(('at',) + tuple(float(x) for x in v[:3]) if p.startswith('at:') else
                       (float(v[0]), float(v[1]), None if len(v) < 3 or v[2].strip().lower() in ('far', 'inf', '') else float(v[2])))
        pair = lambda s: tuple(float(x) for x in s.split(':')) if s else None
        found = character_of_data(o.data, o.camera, o.fov, pts or None, carrier=o.carrier, size=tuple(int(x) for x in o.size.lower().split('x')), fps=o.fps,
                                  frames=pair(o.frames), frames_before=o.frames_before, seconds=pair(o.seconds), rate=o.rate, reference=o.reference,
                                  cutoff=o.cutoff, bands=[tuple(float(x) if x.strip() else None for x in (b.split(':') + [''])[:2])
                                                          for b in o.bands.split(',')] if o.bands else None, keep=False)
        for r in found:
            print('## %s\n\n%s\n' % (r['title'], r['says']))
            if r.get('rows'):
                print(table_md(r['table']['cols'], r['rows']) + '\n')
        if o.out:
            report(o.out, found, title='The character of the motion in the picture', intro='A description of a motion: the proof does not judge by it.')
        return 0
    return all_of(o.spec, o.out)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
