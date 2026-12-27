# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The standards of the data lane around the version of the data a scene chose (lanework/simlane.py), each held by a
case just inside the rule and a case just outside it, with the outcome each must have. The files are made up here
(a version of the data is its bytes: the rules read digests, never the numbers), the lane is the tree's own.

  1  admission of a simulation's program (Sim.verdict): its own check says ok, its files are the ones the check
     names, it is not the lead's provisional version, run again it gives the bytes that were handed in, and what
     the lead fixed for the whole scene is unchanged
  2  the record of the choice (Sim.pin): RUN/data/choice.json agrees with the record of the stage that chose, names
     a whole version, and the clock and the bindings of the contract are the ones it was chosen for
  3  a stage starts only when hand/ and set/ hold the chosen version (Sim.hold)
  4  a lock is a candidate only when its data rules hold, it was built from the chosen version and from the same
     data contract (Sim.eligible)
  5  the farm's gate (Sim.gate): the set, every lock, every lock's own check and every finish hold the chosen version
  6  a scene without the key is left alone; the key taken away after the choice stops the scene"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'tests/core'))
from fixture import *

import simlane   # noqa: E402


class Refused(RuntimeError):
    pass


class Admitted:
    """Stand-in of evidence.admit: a task ended well when its folder has work/out (tests/core/01-evidence.py has the rule)."""
    @staticmethod
    def admit(d, inspect):
        return inspect(d / 'work' / 'out') if (d / 'work' / 'out').is_dir() else None


CON = dict(fps=24, data=dict(channels=['ch_one']), shots=[dict(id='S1', frames=48, handle=0, data=['ch_one']), dict(id='S2', frames=24, handle=0)])
LONGER = dict(CON, shots=[dict(CON['shots'][0], frames=49), CON['shots'][1]])                 # another clock: another data contract
FRAMED = dict(CON, shots=[dict(CON['shots'][0], camera='CAM_other', size='close'), CON['shots'][1]])   # what a camera election may change
LEAD = {'aa_fixed.npz': 'what the lead fixed', 'aa_fixed.about.json': json.dumps(dict(fixed=True, file='aa_fixed.npz')),
        'aa_free.npz': 'what a simulation may replace', 'aa_free.about.json': json.dumps(dict(fixed=False, file='aa_free.npz'))}


def version(folder, mark='first', extra=None):
    """The files of one version of the data in a folder (its data/ and the program). `mark` makes their bytes."""
    d = Path(folder) / 'data'
    d.mkdir(parents=True, exist_ok=True)
    (d / 'channels.npz').write_bytes(b'the channels of the version ' + mark.encode())
    (d / 'events.jsonl').write_text('{"version": "%s"}\n' % mark)
    (d / 'META.json').write_text(json.dumps(dict(fps=24, version=mark)))
    (Path(folder) / simlane.PROGRAM).write_text('# the program of the version %s\n' % mark)
    for name, text in (extra or {}).items():
        (d / name).write_text(text)
    return simlane.pinmap(folder)


def scene(name, cfg=None, extra=None):
    """A run after its data was chosen: hand/, set/, the kept copy and the lead's first version hold one version."""
    r = root / name
    hand, set_ = r / 'hand', r / 'set'
    for d in (hand, set_, r / 'data' / 'chosen', r / 'data' / 'seed'):
        pin = version(d, extra=extra)
    for d in (hand, set_):
        write(d / 'contracts.json', CON)
    (r / 'stage').mkdir()
    choice = dict(chosen='sim_a', pin=pin, motion=simlane.motion(CON))
    write(r / 'data' / 'choice.json', choice)
    write(r / 'stage' / '2-build.json', dict(data=choice))
    return r, simlane.Sim(dict(CFG=dict(data=True) if cfg is None else cfg, RUN=r, HAND=hand, SET=set_, Refused=Refused, evidence=Admitted)), pin


def refused(f, *a):
    try:
        f(*a)
    except Refused as e:
        return str(e)
    return None


def changed(path, f, *a):
    """What f() says while one more byte stands in a file; the file is put back."""
    keep = path.read_bytes()
    path.write_bytes(keep + b'!')
    try:
        return refused(f, *a)
    finally:
        path.write_bytes(keep)


other = version(root / 'elsewhere', 'second')
assert simlane.whole(other) and set(other) == set(simlane.PINNED)

# ---------------------------------------------------------------- 1. admission of a simulation's program
r, sim, pin = scene('admit', extra=LEAD)


def simrun(name, mark='first', extra=LEAD, **check):
    d = r / 's' / name
    p = version(d / 'work' / 'out', mark, extra)
    (d / 'work' / 'out' / 'check').mkdir()
    write(d / 'work' / 'out' / 'check' / 'data_check.json', dict(dict(ok=True, pin=p, seconds=2.0), **check))
    return d, p


d, p = simrun('simrun_a', 'second')
assert sim.verdict(d, p) == dict(ok=True, why=None, pin=p, seconds=2.0), 'another motion, the lead\'s fixed file kept: admitted'
v = sim.verdict(r / 's' / 'simrun_absent', p)
assert v['ok'] is False and v['why'].startswith('the run of the program by the scheduler did not end well')
d, p = simrun('simrun_b', 'second', ok=False, problems=['a channel is not finite'])
assert sim.verdict(d, p)['why'] == 'the program is not usable: a channel is not finite'
d, p = simrun('simrun_c', 'second', ok=None)
assert sim.verdict(d, p)['ok'] is False, 'a check that does not say ok is no ok'
d, p = simrun('simrun_d', 'second', pin=dict(other))
assert sim.verdict(d, p)['why'] == 'the files of the run are not the ones its check names'
d, p = simrun('simrun_e', 'second', provisional=True)
v = sim.verdict(d, p)
assert v['ok'] is False and v['why'].startswith('its data still says provisional') and sim.verdict(d, p, True)['ok'] is True
d, p = simrun('simrun_f', 'second')
v = sim.verdict(d, dict(p, **{'data/channels.npz': pin['data/channels.npz']}))
assert v['ok'] is False and v['why'] == 'run again, the program does not give the bytes that were handed in (data/channels.npz)', v
v = sim.verdict(d, dict(p, **{'data/aa_more.npz': '0' * 64}))
assert v['ok'] is False and v['why'].endswith('(data/aa_more.npz)'), 'a file that was handed in and the run does not give'
d, p = simrun('simrun_g', 'second', dict(LEAD, **{'aa_free.npz': 'replaced by the simulation'}))
assert sim.verdict(d, p)['ok'] is True, 'a file the lead did not fix may change'
d, p = simrun('simrun_h', 'second', dict(LEAD, **{'aa_fixed.npz': 'changed by the simulation'}))
v = sim.verdict(d, p)
assert v['ok'] is False and v['why'] == 'it changed data/aa_fixed.npz, which the lead fixed for the whole scene (its about says "fixed": true)', v
assert sim.verdict(d, p, True)['ok'] is True, 'the lead\'s own version is not held to itself'
d, p = simrun('simrun_i', 'second', {k: v for k, v in LEAD.items() if 'fixed' not in k})
assert sim.verdict(d, p)['ok'] is False, 'what the lead fixed is gone'

# ---------------------------------------------------------------- 2. the record of the choice
r, sim, pin = scene('record')
choice = lib.read_json(r / 'data' / 'choice.json')
both = lambda c: [write(p, x) for p, x in ((r / 'data' / 'choice.json', c), (r / 'stage' / '2-build.json', dict(data=c)))]
assert sim.pin() == pin
write(r / 'data' / 'choice.json', dict(choice, pin=dict(pin, **{'data/channels.npz': other['data/channels.npz']})))
assert refused(sim.pin) == 'the record of the data that was chosen changed (RUN/data/choice.json against stage/2-build.json)'
write(r / 'data' / 'choice.json', dict(choice, motion=simlane.motion(LONGER)))
assert refused(sim.pin) == 'the record of the data that was chosen changed (RUN/data/choice.json against stage/2-build.json)'
both(dict(choice, pin={k: v for k, v in pin.items() if k != 'data/META.json'}))
assert refused(sim.pin) == 'this scene is led by data but no version of the data was chosen (RUN/data/choice.json)'
both(choice)
assert sim.pin() == pin
write(r / 'hand' / 'contracts.json', FRAMED)
assert sim.pin() == pin, 'the camera and the size of a shot are not the data contract'
write(r / 'hand' / 'contracts.json', LONGER)
assert refused(sim.pin) == 'the data contract changed in hand/contracts.json'

# ---------------------------------------------------------------- 3. a stage starts only on the chosen version
r, sim, pin = scene('hold')
assert refused(sim.hold, '4-shots') is None
(r / 'set' / 'data' / 'unlisted.txt').write_text('no file of the data')
assert refused(sim.hold, '4-shots') is None, 'a file the data does not list is not looked at'
SAYS = ('the data of this scene changed after it was chosen (%s/data or %s/simulate.py, found at %s); the chosen version is kept in '
        'RUN/data/chosen, with its digests in RUN/data/choice.json')
for place in ('hand', 'set'):
    for name in ('data/channels.npz', 'data/events.jsonl', 'data/META.json', simlane.PROGRAM):
        assert changed(r / place / name, sim.hold, '5-fix') == SAYS % (place, place, '5-fix'), (place, name)
    assert refused(sim.hold, '5-fix') is None
    (r / place / 'data' / 'NOTES.md').write_text('a file more that belongs to a version')
    assert refused(sim.hold, '5b-look') == SAYS % (place, place, '5b-look')
    (r / place / 'data' / 'NOTES.md').unlink()
    keep = (r / place / 'data' / 'events.jsonl').read_bytes()
    (r / place / 'data' / 'events.jsonl').unlink()
    assert refused(sim.hold, '6-farm') == SAYS % (place, place, '6-farm'), 'a file less'
    (r / place / 'data' / 'events.jsonl').write_bytes(keep)
    assert refused(sim.hold, '6-farm') is None
write(r / 'set' / 'contracts.json', FRAMED)
assert refused(sim.hold, '4-shots') is None
write(r / 'set' / 'contracts.json', LONGER)
assert refused(sim.hold, '4-shots') == 'the data contract changed in ' + str(r / 'set')

# ---------------------------------------------------------------- 4. which lock is a candidate
r, sim, pin = scene('lock')


def lock(tag, mark='first', con=CON, extra=None):
    out = r / 's' / ('lock_' + tag) / 'work' / 'out'
    p = version(out, mark, extra)
    write(out / 'contracts.json', con)
    return out, p


def candidate(out, chk, valid=True):
    e = dict(valid=valid, name=out.parents[1].name, dir=out)
    sim.eligible(e, chk)
    return e['valid'], e.get('why')


held = lambda p, **rules: dict(rules=dict({k: True for k in simlane.RULES}, **rules), data=dict(pin=p))
assert len(simlane.RULES) == 3
out, p = lock('S1a')
assert p == pin and candidate(out, held(p)) == (True, None)
for k in simlane.RULES:
    for value in (False, None, 'yes'):
        ok, why = candidate(out, held(p, **{k: value}))
        assert ok is False and why.startswith('data rules failed'), (k, value, why)
    assert candidate(out, dict(held(p), rules={x: True for x in simlane.RULES if x != k}))[0] is False, 'a rule the check does not have'
assert candidate(out, dict(rules={k: True for k in simlane.RULES})) == (False, 'the lock did not hold the file to the data')
ANOTHER = (False, 'the lock was built from another version of the data than the chosen one')
out2, p2 = lock('S1b', 'second')
assert candidate(out2, held(p2)) == ANOTHER, 'a lock on a version that was not chosen'
assert candidate(out2, held(p)) == ANOTHER, 'the files of the lock are not the ones its check names'
assert candidate(out, held(p2)) == ANOTHER, 'the check held it to another version'
out3, p3 = lock('S1c', extra={'aa_more.npz': 'a file more in the folder'})
assert candidate(out3, held(p3)) == (True, None), 'a file more in a folder is not carried and not protected'
assert candidate(out3, held(p)) == ANOTHER, 'but the check names what the folder holds'
assert candidate(lock('S1d', con=FRAMED)[0], held(p)) == (True, None)
assert candidate(lock('S1e', con=LONGER)[0], held(p)) == (False, 'the lock was built from a different data contract')
assert candidate(out2, held(p2), valid=False) == (False, None), 'a lock that is no candidate already keeps its own reason'

# ---------------------------------------------------------------- 5. the farm's gate
r, sim, pin = scene('farm')
SHOTS = [dict(id='S1'), dict(id='S2')]


def locked(tag, mark='first', con=CON, check=None, finish=None):
    """The record of a shot that goes to the farm: its lock, the lock's own check, and a finish where `finish` is
    what the finish's report says it was held to."""
    out = r / 's' / ('lock_' + tag) / 'work' / 'out'
    p = version(out, mark)
    write(out / 'contracts.json', con)
    (out / 'check').mkdir(exist_ok=True)
    write(out / 'check' / 'check.json', dict(data=dict(pin=p if check is None else check)))
    f = dict(dir=str(out))
    if finish is not None:
        write(out / 'look.blend.json', finish)
        f.update(look='look_a', blend=str(out / 'look.blend'))
    return f


gate = lambda **fx: refused(sim.gate, SHOTS, dict(shots=fx))
assert gate(S1=locked('S1a'), S2=locked('S2a')) is None and gate(S1=locked('S1a')) is None and gate() is None
ANOTHER = 'shot %s was locked with another version of the data than the chosen one, or its data changed since'
assert gate(S1=locked('S1a'), S2=locked('S2b', 'second')) == ANOTHER % 'S2'
assert gate(S1=locked('S1c', check=other), S2=locked('S2a')) == ANOTHER % 'S1', 'the lock\'s check held it to another version'
assert gate(S1=locked('S1d', check={})) == ANOTHER % 'S1', 'the lock\'s check does not say what it was held to'
assert changed(r / 's' / 'lock_S1a' / 'work' / 'out' / 'data' / 'channels.npz', sim.gate, SHOTS, dict(shots=dict(S1=locked('S1a')))) == ANOTHER % 'S1'
assert gate(S1=locked('S1e', con=FRAMED)) is None
assert gate(S1=locked('S1f', con=LONGER)) == 'shot S1 was locked with a different data contract'
assert gate(S1=locked('S1g', finish=dict(data=dict(pin=pin)))) is None
NOT_HELD = 'the finish of shot S1 was not held to the chosen data'
assert gate(S1=locked('S1h', finish=dict(data=dict(pin=other)))) == NOT_HELD
assert gate(S1=locked('S1i', finish=dict(ok=True))) == NOT_HELD, 'a finish that says nothing of the data'
assert gate(S1=locked('S1j', finish=dict(data=dict(pin={k: v for k, v in pin.items() if k != simlane.PROGRAM})))) == NOT_HELD
fx = dict(shots=dict(S1=locked('S1a'), S2=locked('S2a')))
for name in ('data/channels.npz', 'data/events.jsonl', 'data/META.json', simlane.PROGRAM):
    assert changed(r / 'set' / name, sim.gate, SHOTS, fx) == ('the data of this scene changed after it was chosen (set/data or set/simulate.py); the chosen '
                                                             'version is kept in RUN/data/chosen, with its digests in RUN/data/choice.json'), name
    assert changed(r / 'hand' / name, sim.gate, SHOTS, fx) == SAYS % ('hand', 'hand', '6-farm'), name
assert refused(sim.gate, SHOTS, fx) is None

# ---------------------------------------------------------------- 6. without the key
bare = root / 'bare'
(bare / 'hand').mkdir(parents=True)
write(bare / 'hand' / 'contracts.json', dict(fps=24, shots=CON['shots']))
plain = simlane.Sim(dict(CFG={}, RUN=bare, HAND=bare / 'hand', SET=bare / 'set', Refused=Refused, evidence=Admitted))
entry = dict(valid=True, name='lock_S1a', dir=bare)
assert plain.hold('4-shots') is None and plain.gate(SHOTS, dict(shots={})) is None and plain.eligible(entry, {}) is None and entry['valid'] is True
r, sim, pin = scene('taken', cfg={})
for call in (lambda: sim.hold('4-shots'), lambda: sim.gate(SHOTS, dict(shots={})), lambda: sim.eligible(dict(valid=True, name='x', dir=r), {})):
    try:
        call()
        raise SystemExit('the key was taken away after the data was chosen and a stage went on')
    except lib.QuestionChanged as e:
        assert str(e) == 'data was switched off after hand-over'
print('PASS')
