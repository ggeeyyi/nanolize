# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The late round that asks the shot's author (late.py, config late_fix) stopped at each of its steps and started
again, in a whole stand-in scene (_scene.py with the stand-ins of _late_plug.py; no film look, so that stage 6b-qc
renders the frame again itself, gets the same picture, and the first late round is the author's).

After the second start every scene must be exactly one of two things, never a mix:

  KEPT       farm/plan.json names the author's version, the farm holds the frames the round verified, the earlier
             frames and the earlier plan are in late/r1 as the manifest lists them, and the stage's record is the
             one of the scene that was never stopped
  PUT BACK   the farm holds the earlier frames and the earlier plan byte for byte (the manifest), the author's frames
             are in late/r1/trial, and the stage's record is the one of the scene that was never stopped

Stops (the scheduler is killed, SIGKILL):
  a round that will be kept:      after the author's session ended; after the lock of its version; after the vote
                                  took the version (journal "authored"); after the manifest is on the disk and before
                                  the first rename; between the renames that set the frames aside; after the farm was
                                  opened again with the new plan; while the check of the new frames is out; after the
                                  decision to keep; after the keep, before the stage's record; after the stage has
                                  written all it writes but its record (the seat asked again after the keep, the
                                  ledger): the stage runs a second time on a scene that holds all its first pass left
  a round that will be put back:  while the check is out; after the decision; between the renames that bring the
                                  earlier frames back
  a finding gets ONE round of kind (b) (b_once): `late_rounds` 2, the author's round is put back, and the scheduler
                                  is stopped after the stage has written all it writes but its record. Started
                                  again, the stage runs a second time with a round left in its budget: the finding
                                  had its author round, and no second one is planned for it (the record, the tasks
                                  and the files are those of the scene that was never stopped)
No task is handed out twice: the journal of every stopped scene has the tasks of the scene that was never stopped.
A stop while the round still waits for its author (the first three) leaves an open round that has moved no frame of
the farm: the start of the scheduler passes over it (late.py: guard(start=True)), the stage goes on with it, and the
author's session is asked under the name the round's journal fixed (the same tasks, none twice).
A scene that is started again after a kept round passes the scheduler's own gates on the way to the film: the plan
is checked against the shot's records (check_plan), and the first check of the frames is not asked a second time.
A LIMIT OF THE STAND-IN: the reports of the check hold the other shot's two flashes in every scene of this file
(_late_plug.py), so no check here finds nothing at all; late_stop.py (`t_clean`) and late_fix_scene.py (`clean_b`,
`back`) have the scenes with an empty report.

    python late_fix_stop.py TREE        exit 0 = pass
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
here = Path(__file__).resolve().parent
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
import lib  # noqa: E402
import late  # noqa: E402

root = Path(tempfile.mkdtemp(prefix='late_fix_stop-'))
CONFIG = dict(look_pass=False, qc_act='act', qc_wait_min=2, qc_again_min=1, late_rounds=1, late_fix=True, late_gpu_h=1, late_min=90, late_wait_min=1)
if c2vtree.has('take.py', tree):
    CONFIG['take_from'] = 12
FRAMES = [2001, 2006, 2012]
NAMES = sorted('%04d.%s' % (f, x) for f in FRAMES for x in ('png', 'json'))


def scene(tag, **more):
    r = root / tag
    env = dict(os.environ, CASE='healthy', PLUG=str(here / '_late_plug.py'), CONFIG=json.dumps(CONFIG))
    for k in ('KILL', 'QCACT_LATE', 'QCACT_HELD', 'SIZE', 'LATE_PLAY', 'LATE_KILL', 'LATE_SPAN', 'LATE_FIX', 'LATE_BARE', 'LATE_BACK'):
        env.pop(k, None)
    env.update(more)
    p = subprocess.run([sys.executable, '-Bu', str(here / '_scene.py'), str(tree), str(r)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=1200)
    return r, p.returncode, p.stdout


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def clean(obj, r):
    """A record without what differs from run to run: times, attempt names, and the folder of the run."""
    if isinstance(obj, dict):
        return {k: clean(v, r) for k, v in obj.items() if k not in ('_start', '_end', 'minutes', 'min', 'seconds', 'waited_s', 'at', 'began', 'deadline', 'made', 'manifest_sha256')}
    if isinstance(obj, list):
        return [clean(v, r) for v in obj]
    if isinstance(obj, float) and obj > 1e9:
        return 'a time'
    return re.sub(r'attempt-[A-Za-z0-9_]{8}', 'attempt-X', obj.replace(str(r), 'RUN')) if isinstance(obj, str) else obj


def version(r):
    return [g for g in lib.read_json(r / 'farm' / 'plan.json')['groups'] if g['sid'] == 'S2'][0]['version']


def state(r):
    """What a scene left: the stage's record, the journal's tasks, the files of the shot's frames in the farm, set aside and on trial, and the version the plan names."""
    files = {str(p.relative_to(r)): sha(p) for d in ('farm/out', 'late/r1/before', 'late/r1/trial') for p in sorted((r / d).rglob('2*.*')) if p.is_file()}
    return clean(lib.read_json(r / 'stage' / '6c-late.json'), r), sorted(p.stem for p in (r / 'tasks').glob('*.json')), files, version(r)


def stopped(args):
    tag, play, kill = args
    first = scene(tag, LATE_FIX=play, **kill)
    early = (first[0] / 'stage' / '6c-late.json').exists()      # read before the scene is started again: the stop came before the stage ended
    return first, scene(tag, LATE_FIX=play), early


TWO = json.dumps(dict(CONFIG, late_rounds=2))        # room for one more round: what keeps a finding from a second round of kind (b) is then the rule, not the budget
REFS = dict(cured=dict(LATE_FIX='cured'), still=dict(LATE_FIX='still'), still2=dict(LATE_FIX='still', CONFIG=TWO))
KEY = dict(b_once='still2')                          # the scene a stopped scene is held against, where it is not the one of its play
with ThreadPoolExecutor(3) as pool:
    ref = dict(zip(REFS, pool.map(lambda kv: scene('ref_' + kv[0], **kv[1]), REFS.items())))
want = {}
for play, (r, rc, out) in ref.items():
    assert rc == 0 and (r / 'stage' / '7-film.json').exists(), (play, rc, out[-4000:])
    want[play] = state(r)
    row, = lib.read_json(r / 'stage' / '6c-late.json')['rounds']
    assert (row['kind'], row['verdict']) == ('b', 'kept' if play == 'cured' else 'put back'), row
AUTHOR, BASE = row['author'], row['base']
assert want['cured'][3] == AUTHOR and want['still'][3] == BASE == want['still2'][3], (want['cured'][3], want['still'][3], AUTHOR, BASE)
assert want['still2'][0]['budget']['rounds'] == 2 and len(want['still2'][0]['rounds']) == 1, ('late_rounds 2, never stopped: the finding gets one round of kind (b) and the second round of the budget stays unused', want['still2'][0])
print('never stopped: cured -> kept, the plan names %s; still -> put back, the plan names %s' % (AUTHOR, BASE))

STOPS = [('k_author', 'cured', dict(KILL=AUTHOR)), ('k_lock', 'cured', dict(KILL='lock_' + AUTHOR)), ('k_authored', 'cured', dict(LATE_KILL='state:authored')),
         ('k_manifest', 'cured', dict(LATE_KILL='manifest')), ('k_aside', 'cured', dict(LATE_KILL='aside:3')), ('k_render', 'cured', dict(LATE_KILL='state:rendering')),
         ('k_check', 'cured', dict(KILL='qc_late1')), ('k_decided', 'cured', dict(LATE_KILL='state:decided:kept')), ('k_closed', 'cured', dict(LATE_KILL='state:closed')),
         ('k_written', 'cured', dict(LATE_KILL='written')),
         ('b_check', 'still', dict(KILL='qc_late1')), ('b_decided', 'still', dict(LATE_KILL='state:decided:put back')), ('b_back', 'still', dict(LATE_KILL='back:3')),
         ('b_once', 'still', dict(LATE_KILL='written', CONFIG=TWO))]
with ThreadPoolExecutor(6) as pool:
    runs = dict(zip([s[0] for s in STOPS], pool.map(stopped, STOPS)))


def judge(tag, play):
    (r, rc1, out1), (_, rc2, out2), early = runs[tag]
    assert rc1 == -9 and 'KILL' in out1 and not early, (tag, rc1, early, out1[-2500:])
    assert rc2 == 0 and (r / 'stage' / '7-film.json').exists(), (tag, rc2, out2[-4000:])
    got, key = state(r), KEY.get(tag, play)
    assert got[0] == want[key][0], (tag, 'the record of the stage is the one of the scene that was never stopped', got[0], want[key][0])
    assert got[1] == want[key][1], (tag, 'the same tasks, none twice', sorted(set(got[1]) ^ set(want[key][1])))
    assert sorted(got[2]) == sorted(want[key][2]), (tag, 'the same files in the farm, set aside and on trial', sorted(got[2]), sorted(want[key][2]))
    assert got[3] == want[key][3], (tag, 'the plan names the version', got[3], want[key][3])
    man = lib.read_json(r / 'late' / 'r1' / 'manifest.json')
    if play == 'cured':
        assert late.differences(r / 'late' / 'r1' / 'before', man, state=()) == [], (tag, 'the earlier frames are set aside as the manifest lists them')
        assert sha(r / 'late' / 'r1' / 'state' / 'plan.json') == man['state']['plan.json']['sha256'], (tag, 'the earlier plan is kept')
        assert all(sha(r / 'farm' / 'out' / n) == sha(ref['cured'][0] / 'farm' / 'out' / n) for n in NAMES if n.endswith('.png')), (tag, 'the farm holds the frames the round verified')
    else:
        assert late.differences(r / 'farm', man) == [], (tag, 'the farm holds the earlier frames and the earlier plan byte for byte', late.differences(r / 'farm', man))
        assert all(sha(r / 'late' / 'r1' / 'trial' / 'out' / n) == sha(ref[key][0] / 'late' / 'r1' / 'trial' / 'out' / n) for n in NAMES if n.endswith('.png')), tag
        assert sorted(p.name for p in (r / 'late').glob('r*')) == ['r1'], (tag, 'one round, also where the budget had room for another', sorted(p.name for p in (r / 'late').glob('r*')))
    line = [x for x in out1.splitlines() if x.startswith('KILL')][-1]
    print('%s: stopped (%s), started again: %s, as the scene that was never stopped' % (tag, line, 'kept' if play == 'cured' else 'put back, byte for byte'))


failed = []
for tag, play, kill in STOPS:                # every stop is judged, so that one failure does not hide the others
    try:
        judge(tag, play)
    except AssertionError as e:
        failed.append(tag)
        print('FAILED %s: %s' % (tag, str(e)[:3000]))
assert not failed, failed
print('PASS')
