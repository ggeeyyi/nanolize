# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The admission of a lock, each rule held by the lock as it was admitted (inside) and by the same lock with one
fact changed (outside), with the outcome each must have.

A plain stand-in scene is made to its film by this tree's scheduler (_scene.py: no model, no Blender). The lock of
the first version of its first shot is one the scheduler admitted; here the scheduler is loaded on that run again
and asked the same question (sched.locked), and the rule that reads a lock's folder is asked directly on copies
(evidence.lock).

  1  evidence.lock: the build of base and shot is ok and is this shot's, the camera of the lock is the built one,
     the check has no error and no black picture, every technical verdict is there, and the list of failed rules
     is the rules that are not true. A rule that failed and is listed refuses nothing here: the vote hears of it.
  2  evidence.admit, through sched.locked: the task ended with rc 0, answered the question it was asked, and its
     proof files are the ones its end recorded
  3  sched.locked: the lock was built from the author's own modules"""
import contextlib
import sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'tests/core'))
from fixture import *

import evidence   # noqa: E402

scene = root / 'scene'
env = dict(os.environ, CASE='healthy')
for k in ('KILL', 'CONFIG', 'PLUG', 'SIZE', 'PLAY', 'DATA_CASE', 'SOUND_PLUG', 'PILOT_FAKE_SOUND', 'QCACT_LATE', 'QCACT_HELD', 'PROOF_DATA', 'PROOF_FIELD'):
    env.pop(k, None)
made = subprocess.run([sys.executable, '-Bu', str(tree / 'tests/more/_scene.py'), str(tree), str(scene)], env=env, stdout=subprocess.PIPE,
                      stderr=subprocess.STDOUT, text=True, timeout=600)
assert made.returncode == 0, made.stdout[-1500:]

s = module('sched', scene)
SID, NAME = 'S1', 'S1a'
MODULE = 'shot_%s.py' % SID.lower()
home = scene / 's' / ('lock_' + NAME)
out, done, task = home / 'work' / 'out', scene / 'q' / 'done' / ('lock_%s.json' % NAME), scene / 'tasks' / ('lock_%s.json' % NAME)
first = s.locked(NAME, SID)
assert first['valid'] is True and first['check']['shot'] == SID, first.get('why')
need = (out / MODULE).is_file()
assert need, 'the stand-in author wrote no module of its own for the shot'
frames = s.nframes(SID, NAME)

# ---------------------------------------------------------------- 1. what the lock's folder must say
REPORT, CHECK = 'preview/build_report.json', 'check/check.json'


def refusal(change=None):
    """evidence.lock on a copy of the admitted folder in which change(build report, check) was made: the sentence of
    the refusal, None when the lock stands."""
    copy = root / 'copy'
    if copy.exists():
        shutil.rmtree(copy)
    shutil.copytree(out, copy, symlinks=True)
    if change:
        rep, chk = lib.read_json(copy / REPORT), lib.read_json(copy / CHECK)
        change(rep, chk)
        write(copy / REPORT, rep)
        write(copy / CHECK, chk)
    try:
        evidence.lock(copy, SID, frames, s.RX, s.RY, need)
    except ValueError as exc:
        return str(exc)
    except (KeyError, TypeError) as exc:
        return 'no record: %r' % exc
    return None


chk0 = lib.read_json(out / CHECK)
assert refusal() is None and refusal(lambda rep, chk: None) is None, refusal()
assert chk0['rules_failed'] == [] and chk0['rules']['not_black'] is True and not chk0['errors'], 'the stand-in lock is not a clean one'
RULE = 'motion_ok'
assert chk0['rules'][RULE] is True


def fails(rule, listed=True, failed=True):
    def change(rep, chk):
        if failed:
            chk['rules'][rule] = False
        if listed:
            chk['rules_failed'] = sorted(set(chk['rules_failed']) | {rule})
    return change


assert refusal(fails(RULE)) is None, 'a rule that failed and is listed is the vote\'s to weigh: the lock stands'
assert refusal(fails(RULE, listed=False)) == 'rule list mismatch', 'a rule that failed and is not listed'
assert refusal(fails(RULE, failed=False)) == 'rule list mismatch', 'a rule that is listed and did not fail'
assert refusal(fails('not_black')) == 'check failed', 'a black picture is no lock, listed or not'
assert refusal(lambda rep, chk: chk.update(errors=['the render of the proofs failed'])) == 'check failed'
assert refusal(lambda rep, chk: chk.update(rules_failed=None)) == 'check failed'
assert refusal(lambda rep, chk: chk['rules'].update({RULE: None})) == 'missing technical verdict'
assert refusal(lambda rep, chk: chk['rules'].pop(RULE)).startswith('no record'), 'a verdict the check does not have'
assert refusal(lambda rep, chk: rep['base'].update(ok=False)) == 'shot setup'
assert refusal(lambda rep, chk: rep['shots'][0].update(ok=False)) == 'shot setup'
assert refusal(lambda rep, chk: rep['shots'][0].update(ok='yes')) == 'shot setup'
assert refusal(lambda rep, chk: chk.update(shot='S9')) == 'shot setup', 'the check of another shot'
assert refusal(lambda rep, chk: rep['shot'].update(ok=False)) == 'shot module missing or failed'
assert refusal(lambda rep, chk: chk['as_delivered'].update(camera='CAM_elsewhere')) == 'wrong lock camera'
assert refusal(lambda rep, chk: rep['shot'].update(camera='CAM_elsewhere')) == 'wrong lock camera'

# ---------------------------------------------------------------- 2. what the task's record must say


@contextlib.contextmanager
def standing(*changes):
    """While inside: each (file, function of its bytes) is applied; afterwards every file is as it was."""
    keep = [(p, p.read_bytes()) for p, _ in changes]
    try:
        for p, f in changes:
            p.write_bytes(f(p.read_bytes()))
        yield
    finally:
        for p, b in keep:
            p.write_bytes(b)


def record(**kw):
    return lambda b: json.dumps(dict(json.loads(b), **kw)).encode()


def valid(*changes):
    with standing(*changes):
        return s.locked(NAME, SID)['valid']


rec = json.loads(done.read_text())
proofs = lambda: lib.release.digest(lib.release.proof_items(out).items())
right = proofs()
assert rec['rc'] == 0 and rec.get('proof_files', right) == right
assert valid() is True and valid((done, record(proof_files=right))) is True
for kw in (dict(rc=1), dict(rc=-9), dict(rc='0'), dict(rc=None), dict(rc=False), dict(is_error=True), dict(lost=True), dict(name='lock_other')):
    assert valid((done, record(**kw))) is False, kw
assert valid((done, record(question=rec['question'][::-1]))) is False, 'the record of another question'
assert valid((task, record(question=rec['question'][::-1]))) is False, 'the task was given another question since'
assert valid((done, record(proof_files=right[::-1]))) is False, 'the proof files are not the recorded ones'
more = lambda b: json.dumps(dict(json.loads(b), written_later='after the task ended')).encode()
assert valid((done, record(proof_files=right)), (out / REPORT, more)) is False, 'a proof file changed after the task ended'
assert valid((done, record(proof_files=right)), (out / CHECK, more)) is False

# ---------------------------------------------------------------- 3. the modules of the lock are the author's
other = lambda b: b + b'\n# not what the author delivered\n'
with standing((out / MODULE, other)):
    assert s.locked(NAME, SID)['valid'] is False
    with standing((done, record(proof_files=proofs()))):          # a lock task that built from other modules, its own record in order
        assert s.locked(NAME, SID)['valid'] is False, 'the lock was not built from the author\'s modules'
with standing((scene / 's' / NAME / 'work' / 'out' / MODULE, other)):
    assert s.locked(NAME, SID)['valid'] is False, 'the author changed the module after the lock was built'
again = s.locked(NAME, SID)
assert again['valid'] is True and again['proof'] == first['proof'] and again['check'] == first['check'], 'everything was put back'
print('PASS')
