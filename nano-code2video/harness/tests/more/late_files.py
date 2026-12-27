# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The parts of the late round (late.py) that need no scheduler: the manifest and the renames, the comparison of two
pictures, and the judgement of the check that was made again.

1. Files. A farm folder with the film look's three places (out, plain, exr): the manifest lists every file of the
   named frames with size and sha256; set aside moves exactly those; put back brings them home byte for byte and
   moves the round's files to trial/. Each is stopped in the middle (an exception at the N-th rename) and called
   again. A file that a late worker publishes under a name that was put back is seen by `differences`.
2. Pictures. `differ` gives the numbers of `against` of kit/qc/again.py (the function is taken from that file's
   source). Two encodings of one picture are the same picture; another picture is not.
3. The judgement. Cured only when no finding of the kind is left on the frames. A finding that no planned moment
   explains and that was not such a finding before counts as new WHEREVER it lies: on a frame that was made again,
   on the frame beside it, elsewhere in the shot, in another shot, with no frame named. One that was there before,
   unexplained, does not; one that a planned moment explained before and none explains now does.
4. The keys: what is refused, what is off.
5. The first check after a kept round. qcheck binds the first check of the farm's frames (qc_scene) to the receipts
   it read. After a round that was kept the farm holds other receipts; a scheduler that is started again must name
   the earlier ones (late.first_receipts), or the task's question has changed and the scene waits. A round that put
   back, an open round and no round leave the list as it is; a later check (another name) reads the frames as they stand.
6. The scheduler's side without a scheduler (late.Late over a made-up run folder and stand-in names): the gate
   before the film (an open round, a frame that is not what a round left after a put back and after a keep, the
   stage calling the gate); the budget before a round (count, minutes, GPU hours, a reader that has not ended);
   which findings get a round (too many frames, a delivered scene's frames, what stage 6b-qc already tried, a
   finding without frames); a start with an open round that cannot be finished; a put back that is not byte for
   byte; and the gates of the verification (a picture that cannot be read, the look's pass that did not finish, the
   farm's evidence that refuses, a new finding beside the frame, in another shot and without a frame; what a keep
   says it did not judge). The gate at a start of the scheduler with rounds of kind (b): a round that still waits
   for its author (no manifest) is passed over there and held before the film; a round of kind (a), a round of
   kind (b) past its author and one with a manifest are refused at a start as before the film.
7. What the records say. A finding that is left has a state of its own beside the cause of its round: left, and
   not verified unless the same check was read on frames a round made. Work stage 6b-qc left undone ("rendering
   again frames ...") is no open work for frames a round made again and kept, and stays as written after a put
   back. The delivery counts a left finding once: by the closure's line where the ledger closed and holds it, by a
   line of its own where not. What this file reads of stage 6b-qc's record is held to the text of qcact.py.
8. The seats of stage 6b-qc after a keep. Which three frames a seat was shown is asked of qcact.py's own two
   functions (a step 6 to 12 of a farm that rendered frames 1, 6 and 12: 2001, 2012, 2012), and seat() asks the
   same two. A seat is named when it was shown a frame that was made again, and a finding it explained when its
   span holds one: either alone is enough. Nothing after a put back. Each such finding, on the frames as they
   stand: not found any more (repair by `late` only when the check ran with the stage's own command; the reason
   says it was no target and which seat had explained it), found again and read as planned by the new seat
   (explained by it, the earlier settlement in the history), read as a fault (left by the new seat, counted
   once), no answer, cannot tell and nobody asked for each of three causes (left, "explained on the earlier
   picture", the cause named). The new seat gets the check's findings as they are and the stage's own bounds.
   With `closure_standard` the stage hands qcact.seat() `standard` as stage 6b-qc does: of two findings of one shot
   and kind the new seat is shown one, the other says so, and the item built for it carries `proxy` (what the
   ledger holds of that word is printed: the quality check's own writer hands it on or not).

    python late_files.py TREE        exit 0 = pass
"""
import ast
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
import late  # noqa: E402
import qcact  # noqa: E402

root = Path(tempfile.mkdtemp(prefix='late_files-'))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def tree_of(d):
    return {str(p.relative_to(d)): sha(p) for p in sorted(Path(d).rglob('*')) if p.is_file() and p.name != 'moves.jsonl'}


# ---------------------------------------------------------------- 1. files
def farm_at(name):
    farm = root / name / 'farm'
    for part, ext in late.PARTS:
        (farm / part).mkdir(parents=True, exist_ok=True)
        for fid in (1001, 1002, 1003):
            (farm / part / ('%04d%s' % (fid, ext))).write_bytes(('%s %d earlier' % (part + ext, fid)).encode() * 50)
    (farm / 'closed').write_text('1700000000.5')
    (farm / 'look.json').write_text(json.dumps(dict(state='applied', look_id='L1', frames=3)))
    return farm, root / name / 'late' / 'r1'


farm, folder = farm_at('a')
start = tree_of(farm)
man = late.manifest(farm, [1002, 1003])
assert len(man['files']) == 10 and man['frames'] == [1002, 1003] and sorted(man['state']) == ['closed', 'look.json'] and man['bytes'] == sum(
    (farm / r['part'] / r['name']).stat().st_size for r in man['files']), man
late.write_manifest(farm, folder, man)
assert json.loads((folder / 'manifest.json').read_text()) == man and (folder / 'state' / 'closed').read_text() == '1700000000.5'
assert tree_of(farm) == start, 'the manifest moves nothing'

_rename, calls = os.rename, [0]


def failing(n):
    def rename(a, b):
        calls[0] += 1
        if calls[0] == n:
            raise KeyboardInterrupt('stopped at rename %d' % n)
        return _rename(a, b)
    return rename


calls[0], os.rename = 0, failing(4)
try:
    late.set_aside(farm, folder, man)
    raise AssertionError('not stopped')
except KeyboardInterrupt:
    pass
os.rename = _rename
assert len(tree_of(folder / 'before')) == 3 and len(tree_of(farm)) == len(start) - 3, 'three files were set aside when it stopped'
late.set_aside(farm, folder, man)
late.set_aside(farm, folder, man)                        # a third time moves nothing
aside = tree_of(folder / 'before')
assert len(aside) == 10 and all(start['%s' % k] == v for k, v in aside.items()) and late.differences(folder / 'before', man, state=()) == []
assert sorted(tree_of(farm)) == sorted(k for k in start if '1001' in k or k in ('closed', 'look.json')), 'only the named frames left the farm'
moves = [json.loads(x) for x in (folder / 'moves.jsonl').read_text().splitlines()]
assert len(moves) == 11 and all(m['what'] == 'aside' for m in moves), 'every rename is in the journal before it is made (the stopped one twice)'

# the round's own files come, the look's record changes, the farm is open
for part, ext in late.PARTS:
    for fid in (1002, 1003):
        (farm / part / ('%04d%s' % (fid, ext))).write_bytes(b'new ' + str(fid).encode())
(farm / 'look.json').write_text(json.dumps(dict(state='applied', look_id='L1', frames=5, later=dict(x=1))))
(farm / 'closed').unlink()
assert late.differences(farm, man), 'the farm is not as before while the round is on'
assert late.differences(farm, man, state=(), skip={1002, 1003}) == [], 'frames that a later round took are that round\'s to answer for'
assert late.differences(farm, man, state=(), skip={1002}), 'and only those'
calls[0], os.rename = 0, failing(6)
try:
    late.put_back(farm, folder, man)
    raise AssertionError('not stopped')
except KeyboardInterrupt:
    pass
os.rename = _rename
assert late.differences(farm, man), 'half put back is not put back'
late.put_back(farm, folder, man)
late.put_back(farm, folder, man)                         # again: nothing moves
assert late.differences(farm, man) == [] and tree_of(farm) == start, 'the farm is byte for byte as before the round'
assert not tree_of(folder / 'before') and len(tree_of(folder / 'trial')) == 10 and all(v == sha(folder / 'trial' / k) for k, v in tree_of(folder / 'trial').items())
assert (folder / 'trial' / 'out' / '1002.png').read_bytes() == b'new 1002'

# a file the earlier frame did not have (no EXR before the round) leaves with the trial; a late publish is seen
farm, folder = farm_at('b')
(farm / 'exr' / '1002.exr').unlink()
start = tree_of(farm)
man = late.manifest(farm, [1002])
late.write_manifest(farm, folder, man)
late.set_aside(farm, folder, man)
for part, ext in late.PARTS:
    (farm / part / ('1002' + ext)).write_bytes(b'new')
late.put_back(farm, folder, man)
assert late.differences(farm, man) == [] and tree_of(farm) == start and (folder / 'trial' / 'exr' / '1002.exr').read_bytes() == b'new'
(farm / 'out' / '1002.png').write_bytes(b'a worker published late')
(farm / 'exr' / '1002.exr').write_bytes(b'and its EXR')
bad = late.differences(farm, man)
assert bad == ['out/1002.png is another file', 'exr/1002.exr was not there before the round'], bad
late.put_back(farm, folder, man)                         # again: a file that was not there leaves; one that was overwritten cannot come back, and is said
assert late.differences(farm, man) == bad[:1] and (folder / 'trial' / 'exr' / '1002.exr.2').read_bytes() == b'and its EXR'
print('files: manifest, set aside and put back are exact and can be stopped at any rename; a late publish is seen')

# ---------------------------------------------------------------- 2. pictures
src = (tree / 'kit' / 'qc' / 'again.py').read_text()
fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == 'against')
space = dict(np=np, pixels=lambda x: x)
exec(compile(ast.Module(body=[fn], type_ignores=[]), 'again.py', 'exec'), space)
rng = np.random.default_rng(7)
for shape in ((72, 128, 3), (540, 960, 3), (37, 53, 3)):
    a = rng.random(shape, dtype=np.float32)
    b = a.copy()
    b[5:9, 7:30] += .01
    for x, y in ((a, a), (a, b), (a, rng.random(shape, dtype=np.float32))):
        assert late.differ(x, y) == space['against'](x, y), (shape, late.differ(x, y), space['against'](x, y))
assert late.differ(a, a[:-1]) is None
ff = Path.home() / 'bin' / 'ffmpeg'
if ff.is_file():
    def png(name, look='', level=6):
        p = root / name
        subprocess.run([str(ff), '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc=s=128x72' + look, '-frames:v', '1', '-compression_level', str(level), str(p)], check=True)
        return p, dict(sha256=sha(p), size=[128, 72])
    (p1, r1), (p2, r2), (p3, r3) = png('one.png'), png('two.png', level=1), png('three.png', ',hue=h=90')
    assert late.compare(p1, p1, r1, r1, ff) == dict(same=True, against=None, sha256=r1['sha256'])
    c = late.compare(p2, p1, r2, r1, ff)
    assert (r1['sha256'] != r2['sha256']) == (c['against'] is not None) and c['same'] is True and (c['against'] is None or c['against']['equal'] is True), c
    c = late.compare(p3, p1, r3, r1, ff)
    assert c['same'] is False and c['against']['tile'] > qcact.SAME_TILE, c
    assert late.compare(root / 'none.png', p1, dict(sha256='x', size=[128, 72]), r1, ff)['same'] is False, 'a picture that cannot be read is not the same'
    print('pictures: differ is the measure of kit/qc/again.py; one picture in two encodings is the same, another is not')
else:
    print('pictures: differ is the measure of kit/qc/again.py (no ffmpeg at %s: the decoder was not tried)' % ff)


# ---------------------------------------------------------------- 3. the judgement
def f(i, kind, a, b, verdict='unexplained', shot='S2', base=2000):
    return dict(id='Q%03d' % i, kind=kind, shot=shot, farm=[base + a, base + b], shot_frames=[a, b], verdict=verdict)


before = [f(1, 'flash', 6, 6), f(2, 'step', 6, 12), f(3, 'flash', 3, 3, 'explained')]
target = [before[0]]
assert late.judge(before, [f(1, 'step', 6, 12), f(2, 'flash', 3, 3, 'explained')], target) == dict(cured=True, still=[], new=[], changed=[])
assert late.judge(before, before, target)['still'] == ['Q001']
assert late.judge(before, [f(1, 'flash', 6, 6, 'explained')], target)['cured'] is False, 'a finding of the kind on the frame is the finding, whatever a rule says of it'
assert late.judge(before, [f(1, 'flash', 5, 7)], target)['cured'] is False
res = late.judge(before, [f(1, 'pop', 6, 6), f(2, 'step', 6, 12)], target)
assert res['cured'] and [x['kind'] for x in res['new']] == ['pop'], res
plan3 = dict(groups=[dict(sid='S1', frames=12, pick=[1, 6, 12]), dict(sid='S2', frames=12, pick=[1, 6, 12]), dict(sid='S3', frames=3, pick=None)])
whole = dict(groups=[dict(sid='S1', frames=12), dict(sid='S2', frames=12)])
for new, where, picked in ((f(1, 'pop', 6, 6), 'on a frame that was made again', None), (f(1, 'pop', 7, 7), 'beside one that was made again', None),
                           (f(1, 'pop', 5, 5), 'beside one that was made again', None), (f(1, 'pop', 9, 9), 'on another frame of the same shot', 'on another frame of the same shot'),
                           (f(1, 'pop', 12, 12), 'on another frame of the same shot', 'beside one that was made again'),
                           (f(1, 'pop', 9, 9, shot='S1', base=1000), 'in another shot', None), (f(1, 'step', 5, 6), 'on a frame that was made again', None),
                           (dict(id='Q009', kind='level', shot='S2', verdict='unexplained'), 'no frame of the farm named', None)):
    got = late.judge(before, [new, f(2, 'step', 6, 12)], target)
    assert got['cured'] and got['new'] == [new], ('a finding that is new counts wherever it lies', new, got)
    assert where in late.place(new, [2006], late.plan_frames(whole)) and (picked or where) in late.place(new, [2006], late.plan_frames(plan3)), (new, where)
assert 'beside' in late.place(f(1, 'pop', 1, 1), [1012], late.plan_frames(whole)), 'the frame after a cut is shown beside the last frame of the shot before it'
assert late.judge(before, [f(1, 'pop', 6, 6, 'explained')], target)['new'] == [], 'a planned moment explains it'
assert late.judge(before, [f(2, 'step', 6, 12)], target)['new'] == [], 'what was there before, unexplained, is not new'
assert [x['id'] for x in late.judge(before, [f(3, 'flash', 3, 3)], target)['new']] == ['Q003'], 'what a planned moment explained before and none explains now is new'
assert late.judge(before, [f(2, 'step', 7, 12)], target)['new'], 'the same kind on other frames than before is new (the safe side)'
assert late.judge(before, [f(1, 'flash', 6, 6, shot='S1', base=1000)], target)['cured'] is True
assert late.judge(before, [f(1, 'flash', 6, 6, shot='S1', base=1000)], target)['new'], 'and it is new there'
assert [[t['id'] for t in g] for g in late.groups_of([f(1, 'flash', 6, 6), f(2, 'pop', 6, 7), f(3, 'flash', 9, 9), f(4, 'flash', 6, 6, shot='S1', base=1000)])] == [
    ['Q004'], ['Q001', 'Q002'], ['Q003']]
assert late.ledger_id(before[0]) == 'qc:S2:farm_flash_6-6' == qcact.item('qc', before[0], 'address', 'left', 'x', 'y', 'v', 'farm_')['id']
assert late.ledger_id(dict(id='Q009', kind='level', shot='S2')) == 'qc:S2:farm_level_Q009', 'a finding without frames has the name the base gives it'
assert late.plan_frames(plan3) == {1001, 1006, 1012, 2001, 2006, 2012, 3001, 3002, 3003}
assert late.round_frames([f(1, 'flash', 6, 12)], plan3) == [2006, 2012], 'a round renders again only frames the farm rendered'
assert late.round_frames([f(1, 'flash', 6, 6), f(2, 'pop', 5, 7)], plan3) == [2006] and late.round_frames([f(1, 'flash', 7, 11)], plan3) == []
assert late.round_frames([f(1, 'flash', 1, 3, shot='S3', base=3000)], plan3) == [3001, 3002, 3003]
# "found before" does not hide a change: the same kind, shot and frames with another record of the check (measure, place in the picture) is named, with both
m3 = lambda x, z, where=(.25, .25, .5, .75), **more: dict(x, measure=dict(z=z), where=list(where), **more)      # noqa: E731
b3 = [m3(f(1, 'flash', 6, 6), 13.0), m3(f(2, 'step', 6, 6), 15.0), m3(f(3, 'step', 6, 12), 14.0), m3(f(4, 'flash', 3, 3, 'explained'), 9.0)]
same3 = [m3(f(7, 'step', 6, 6), 15.0), m3(f(8, 'step', 6, 12), 14.0), m3(f(9, 'flash', 3, 3, 'explained'), 9.0)]
assert late.judge(b3, same3, [b3[0]]) == dict(cured=True, still=[], new=[], changed=[]), 'the same record under another number of the list is the same finding'
wide3 = m3(f(7, 'step', 6, 6), 90.0, (.6, .1, .9, .5))
got = late.judge(b3, [wide3] + same3[1:], [b3[0]])
assert got['cured'] and got['new'] == [] and got['changed'] == [(wide3, [dict(measure=dict(z=15.0), where=[.25, .25, .5, .75])])], ('six times the measure at the same frames: not new, and named', got)
assert [x[0]['id'] for x in late.judge(b3, [m3(f(7, 'step', 6, 6), 15.0, (.6, .1, .9, .5))] + same3[1:], [b3[0]])['changed']] == ['Q007'], 'another place in the picture alone is a change'
assert [x[0]['id'] for x in late.judge(b3, same3[:2] + [m3(f(9, 'flash', 3, 3, 'explained'), 9.5)], [b3[0]])['changed']] == ['Q009'], 'also of a finding a planned moment explains'
assert late.judge(b3, [m3(f(7, 'step', 6, 6), 15.000001)] + same3[1:], [b3[0]])['changed'], 'nothing is rounded: equal or not'
twin3 = b3 + [m3(f(5, 'step', 6, 6), 22.0)]              # two of one kind at the same frames: each is the same finding when one of the two records is its own
assert late.judge(twin3, [m3(f(7, 'step', 6, 6), 22.0), m3(f(8, 'step', 6, 6), 15.0)] + same3[1:], [b3[0]])['changed'] == []
assert [len(x[1]) for x in late.judge(twin3, [m3(f(7, 'step', 6, 6), 23.0)] + same3[1:], [b3[0]])['changed']] == [2]
assert [x[0]['id'] for x in late.judge(b3, [m3(f(1, 'flash', 6, 6), 40.0)] + same3, [b3[0]])['changed']] == ['Q001'], 'a target that is still there, measured otherwise'
assert late.judge(before, [f(2, 'step', 6, 12)], target)['changed'] == [] and late.judge(before, [m3(f(2, 'step', 6, 12), 14.0)], target)['changed'], 'a record where there was none is another record'
print('judgement: cured, still there and worse are told apart by the same check\'s findings; a new finding counts wherever it lies; a finding that was found before and is '
      'recorded otherwise now is named with both records; a round holds the plan\'s frames only')

# ---------------------------------------------------------------- 4. the keys
assert not late.on({}) and not late.on(dict(late_rounds=0)) and not late.on(dict(late_rounds=None)) and late.on(dict(late_rounds=2))
assert late.settings(dict(late_rounds=1)) == dict(rounds=1, minutes=30.0, gpu_h=None, frames=8, wait=1200.0, fix=False, render=600.0)
assert late.settings(dict(late_rounds=1, late_fix=True))['fix'] is True
late.validate({})
late.validate(dict(late_rounds=1, late_min=2.5, late_gpu_h=0, late_frames=4, late_wait_min=0, late_render_min=0.5))
for bad in (dict(late_rounds=-1), dict(late_rounds=1.5), dict(late_rounds=True), dict(late_rounds='1'), dict(late_min=float('inf')), dict(late_frames=2.5),
            dict(late_gpu_h=-0.1), dict(late_wait_min=float('nan'))):
    try:
        late.validate(bad)
        raise AssertionError('accepted %r' % bad)
    except ValueError:
        pass
print('keys: off without the key and at 0; a value that is no number of 0 or more is refused')

# ---------------------------------------------------------------- 5. the first check after a kept round
import qcheck  # noqa: E402

run = root / 'run5'
farm5 = run / 'farm'
(farm5 / 'out').mkdir(parents=True)
(farm5 / 'plan.json').write_text(json.dumps(dict(groups=[dict(sid='S1', frames=2), dict(sid='S2', frames=2)])))
for fid in (1001, 1002, 2001, 2002):
    (farm5 / 'out' / ('%04d.json' % fid)).write_text(json.dumps(dict(frame=fid, shot='S', sha256='first-%d' % fid)))
first = json.loads(qcheck._frame_manifest(farm5, qcheck.TASK).read_text())
assert late.first_receipts(run) == {} and [x[1] for x in first] == ['first-1001', 'first-1002', 'first-2001', 'first-2002'], first


def a_round(k, fid, state, verdict, new):
    folder = run / 'late' / ('r%d' % k)
    (folder / 'before' / 'out').mkdir(parents=True)
    os.rename(farm5 / 'out' / ('%04d.json' % fid), folder / 'before' / 'out' / ('%04d.json' % fid))
    (farm5 / 'out' / ('%04d.json' % fid)).write_text(json.dumps(dict(frame=fid, shot='S', sha256=new)))
    (folder / 'round.json').write_text(json.dumps(dict(k=k, frames=[fid], state=state, verdict=verdict)))


a_round(1, 2001, 'closed', late.KEPT, 'second-2001')
assert sorted(late.first_receipts(run)) == ['2001.json']
assert json.loads(qcheck._frame_manifest(farm5, qcheck.TASK).read_text()) == first, 'the first check is still bound to the frames it read'
assert [x[1] for x in json.loads(qcheck._frame_manifest(farm5, 'qc_late1').read_text())][2] == 'second-2001', 'a later check reads the frames as they stand'
assert json.loads(qcheck._frame_manifest(farm5, 'qc_scene2').read_text()) == first, 'the second look of stage 6b-qc was made before the rounds: bound as the first'
a_round(2, 2001, 'closed', late.KEPT, 'third-2001')              # the same frame once more: the first check read the first one
a_round(3, 1002, 'verifying', None, 'trial-1002')                # an open round names nothing (Late.recover ends it before anybody asks)
assert json.loads(qcheck._frame_manifest(farm5, qcheck.TASK).read_text())[2] == ['2001.json', 'first-2001']
assert json.loads(qcheck._frame_manifest(farm5, qcheck.TASK).read_text())[1] == ['1002.json', 'trial-1002'] and sorted(late.first_receipts(run)) == ['2001.json']
assert late.first_plan(run) is None, 'no round changed the plan'
for k, verdict in ((4, late.BACK), (5, late.KEPT), (6, late.KEPT)):          # rounds that asked an author: the plan before the first that was kept
    (run / 'late' / ('r%d' % k) / 'state').mkdir(parents=True)
    (run / 'late' / ('r%d' % k) / 'state' / 'plan.json').write_text(json.dumps(dict(groups=[], was=k)))
    (run / 'late' / ('r%d' % k) / 'round.json').write_text(json.dumps(dict(k=k, kind='b', frames=[], state='closed', verdict=verdict)))
assert late.first_plan(run) == run / 'late' / 'r5' / 'state' / 'plan.json'
print('first check: bound to the receipts it read, also after one and two kept rounds of a frame, and to the plan it read')

# ---------------------------------------------------------------- 6. one round over the frames of two shots and the plan
# The file side of a round that an upstream change would need (every shot that stands on the changed thing is rendered
# again and all of them are kept or put back together). No such round is ordered by late.py yet: this part shows
# only that the transaction holds for frames of more than one shot with farm/plan.json in the manifest.
farm6, folder6 = root / 'c' / 'farm', root / 'c' / 'late' / 'r1'
two = [1001, 1002, 2001, 2002]
for part, ext in late.PARTS:
    (farm6 / part).mkdir(parents=True, exist_ok=True)
    for fid in two + [3001]:
        (farm6 / part / ('%04d%s' % (fid, ext))).write_bytes(('%s %d earlier' % (part + ext, fid)).encode() * 50)
(farm6 / 'closed').write_text('1700000000.5')
plan6 = dict(groups=[dict(sid='S%d' % i, version='S%da' % i, frames=2 if i < 3 else 1, sha256='old%d' % i) for i in (1, 2, 3)])
(farm6 / 'plan.json').write_text(json.dumps(plan6))
start6 = tree_of(farm6)
man6 = late.manifest(farm6, two, state=late.STATE_B)
assert len(man6['files']) == 20 and 'plan.json' in man6['state'] and 'closed' in man6['state'], man6['state']
late.write_manifest(farm6, folder6, man6)
late.set_aside(farm6, folder6, man6)
new6 = dict(groups=[dict(g, version=g['version'][:2] + 'fixre1', sha256='new') if g['sid'] != 'S3' else g for g in plan6['groups']])
late._publish(farm6 / 'plan.json', new6)                 # the plan names the new version of both shots; S3 is not touched
(farm6 / 'closed').unlink()
for part, ext in late.PARTS:
    for fid in two:
        (farm6 / part / ('%04d%s' % (fid, ext))).write_bytes(b'new ' + str(fid).encode())
assert len(late.differences(farm6, man6)) == 22, 'twenty files, the plan and the closed farm differ while the round is on'
for stop in range(1, 41):                                # a stop at any rename of the put back, then once more from the start
    calls[0], os.rename = 0, failing(stop)
    try:
        late.put_back(farm6, folder6, man6)
        os.rename = _rename
        break
    except KeyboardInterrupt:
        os.rename = _rename
        assert late.differences(farm6, man6), 'half put back is not put back'
        if stop % 7 == 0:
            late.put_back(farm6, folder6, man6)
            break
late.put_back(farm6, folder6, man6)
assert late.differences(farm6, man6) == [] and tree_of(farm6) == start6, 'both shots, the plan and the closed farm are byte for byte as before; the third shot was never touched'
assert json.loads((farm6 / 'plan.json').read_text()) == plan6 and len(tree_of(folder6 / 'trial')) == 20
print('two shots: one manifest over the frames of two shots and the plan; stopped in the put back and started again: byte for byte as before')


# ---------------------------------------------------------------- 7. the scheduler's side without a scheduler
class Stop(Exception):
    """What the scheduler's Refused is here: the scene stops."""


class Check:
    """The quality check's side of a round (QCACT): the report of the check after the round, already sorted."""

    def __init__(self, after):
        self.after = after

    def report(self, name, st, tmp, plan, second=False):
        return self.after

    def sort(self, found, moments, margin):
        pass


class Lanes:
    """The graphics lanes' side: which lanes are on."""

    def __init__(self, *lanes):
        self.on = lambda lane=None: lane in lanes if lane else bool(lanes)


def late_at(name, cfg=None, **more):
    run = root / name
    for d in ('farm/out', 'farm/todo', 'farm/done', 'farm/claimed', 'farm/workers', 'tasks', 'stage', 'hand'):
        (run / d).mkdir(parents=True, exist_ok=True)
    for n in ('2006.png', '2006.json'):
        (run / 'farm' / 'out' / n).write_text(json.dumps(dict(frame=2006, sha256='earlier', size=[128, 72], look_id='L1', name=n)))
    (run / 'farm' / 'closed').write_text('1700000000.5')
    ns = dict(RUN=run, FARM=run / 'farm', HAND=run / 'hand', CFG=dict(late_rounds=1) if cfg is None else cfg, RX=128, RY=72, Refused=Stop, log=lambda *a: None,
              farm_evidence=lambda groups: None, stage=lambda name, fn: fn(), code_task=None, wait=None, QCACT=Check([]), LANES=Lanes())
    ns.update(more)
    return late.Late(ns), run


def stops(fn, word, kind=Stop):
    try:
        fn()
    except kind as e:
        assert word in str(e), (word, str(e))
        return str(e)
    raise AssertionError('not stopped: %s' % word)


def journal(run, **j):
    (run / 'late' / 'r1').mkdir(parents=True, exist_ok=True)
    (run / 'late' / 'r1' / 'round.json').write_text(json.dumps(dict(dict(k=1, kind='a', frames=[2006], findings=['Q001']), **j)))


# the gate before the film
L, run = late_at('gate')
farm6, folder6 = run / 'farm', run / 'late' / 'r1'
late.Late(dict(L.ns, CFG={})).guard()
late.Late(dict(L.ns, CFG={})).recover()                  # no round and no key: nothing, and no folder is made
L.guard()                                                # no round: nothing to hold
assert not (run / 'late').exists()
journal(run, state='rendering')
stops(L.guard, 'is open')
stops(lambda: L.after_farm({}, None) if L.ns.update(stage=lambda name, fn: dict(rounds=[])) is None else None, 'is open')    # the stage itself calls the gate
late.Late(dict(L.ns, CFG={})).guard()                    # without the key the gate is not there
man6 = late.manifest(farm6, [2006])
late.write_manifest(farm6, folder6, man6)
journal(run, state='closed', verdict=late.BACK)
L.guard()                                                # put back, and the farm is as the manifest says
L.recover()                                              # a start of the scheduler asks the same and has nothing to say
(farm6 / 'out' / '2006.png').write_text('a worker published late')
stops(L.guard, 'not as the round left them')
said = stops(L.recover, 'not as the round left them')    # a start after it: refused by the round's name, before any other check reads the farm
assert said.startswith('late round 1: ') and 'out/2006.png' in said, said
late.Late(dict(L.ns, CFG={})).guard()                    # (without the key the start refuses on other grounds: the run holds a round)
(farm6 / 'out' / '2006.png').write_text('the picture the round verified')
journal(run, state='closed', verdict=late.KEPT, kept=[dict(part='out', name='2006.png', sha256=sha(farm6 / 'out' / '2006.png'))])
L.guard()                                                # kept, and the farm holds what the round verified
L.recover()
(farm6 / 'out' / '2006.png').write_text('written over after the keep')
stops(L.guard, 'not the file the round verified')
assert stops(L.recover, 'not the file the round verified').startswith('late round 1: ')
(farm6 / 'out' / '2006.png').unlink()
stops(L.guard, 'not the file the round verified')
stops(L.recover, 'not the file the round verified')
assert 'self.guard(start=True)' in Path(late.__file__).read_text().split('    def recover(self, fx=None):')[1].split('\n    def ')[0], 'the start ends with the gate\'s own comparison: the rule is written once'
print('gate: the film is not cut while a round is open, after a put back whose frame changed, after a keep whose frame changed or is gone; a start of the scheduler '
      'refuses the same, by the round\'s name')

# the gate at a start of the scheduler, with rounds of kind (b): a round that still waits for its author (planned, authored, or decided as not made;
# no manifest: no frame of the farm has moved) is the stage's to go on with, and the start passes over it. Nothing else is passed over: not a round of
# kind (a) in any state, not a round of kind (b) past its author or with a manifest on the disk; and before the film no open round is.
L, run = late_at('gate_start')
farm6, folder6 = run / 'farm', run / 'late' / 'r1'
(run / 'stage' / '6b-qc.json').write_text(json.dumps(dict(state='done')))
(run / 'hand' / 'contracts.json').write_text(json.dumps(dict(shots=[dict(id='S1'), dict(id='S2')])))
EARLY = ('planned', 'authored', 'decided')
for state in EARLY:
    journal(run, kind='b', shot='S2', frames=[2001, 2006, 2012], state=state)
    assert late.early_b(folder6, json.loads((folder6 / 'round.json').read_text())), state
    L.guard(start=True)                                  # passed over at a start ...
    L.recover()                                          # ... and the start itself goes through: the stage goes on with the round
    stops(L.guard, 'is open')                            # before the film it is an open round like every other
    stops(lambda: L.after_farm({}, None) if L.ns.update(stage=lambda name, fn: dict(rounds=[])) is None else None, 'is open')
    journal(run, state=state)                            # a round of kind (a) in the same state: never passed over
    assert not late.early_b(folder6, json.loads((folder6 / 'round.json').read_text())), state
    assert 'late round 1 is open (%s)' % state in stops(lambda: L.guard(start=True), 'is open')
    journal(run, kind='c', shot='S2', state=state)       # ... nor any other kind than (b)
    stops(lambda: L.guard(start=True), 'is open')
for state in ('set aside', 'rendering', 'verifying'):    # a round of kind (b) past its author: frames of the farm are on trial
    journal(run, kind='b', shot='S2', frames=[2001, 2006, 2012], state=state)
    stops(lambda: L.guard(start=True), 'is open')
    stops(L.guard, 'is open')
late.write_manifest(farm6, folder6, late.manifest(farm6, [2006]))
for state in EARLY:                                      # ... and one with a manifest on the disk, whatever its journal says (a stop between the manifest and the first rename)
    journal(run, kind='b', shot='S2', frames=[2001, 2006, 2012], state=state)
    assert not late.early_b(folder6, json.loads((folder6 / 'round.json').read_text())), state
    stops(lambda: L.guard(start=True), 'is open')
    stops(L.guard, 'is open')
src6b = Path(late.__file__).read_text()
assert src6b.count('early_b(folder, j)') == 4 and 'if start and early_b(folder, j):' in src6b.split('    def guard(self, start=False):')[1].split('\n    def ')[0] \
    and 'self.guard()\n' in src6b.split('    def after_farm(self, farm, read, fx=None):')[1].split('\n    def ')[0], \
    'one rule says which round waits for its author (the start that leaves it to the stage, and the gate that passes over it there); the gate before the film is called without it'
print('gate at a start: a round of kind (b) that waits for its author (no manifest) is passed over at a start and held before the film; a round of kind (a), '
      'a round of kind (b) past its author and one with a manifest are refused at a start as before the film')

# the budget before a round
L, run = late_at('budget')
plan6 = dict(groups=[dict(sid='S1', frames=12, expect_s=60), dict(sid='S2', frames=12, expect_s=60)])
st6, zero, group = late.settings(dict(late_rounds=1, late_min=30)), dict(rounds=0, min=0.0, gpu_h=0.0), [f(1, 'flash', 6, 6)]
assert L._fits(group, plan6, {}, st6, zero, 1.0, []) is None
for used, hours, waited, word in ((zero, 1.0, ['pilot_motion'], 'late_wait_min'), (dict(zero, rounds=1), 1.0, [], 'late_rounds'), (dict(zero, min=28.5), 1.0, [], 'late_min'),
                                  (zero, 0.01, [], 'late_gpu_h'), (dict(zero, gpu_h=0.99), 1.0, [], 'late_gpu_h')):
    assert word in (L._fits(group, plan6, {}, st6, used, hours, waited) or ''), (word, L._fits(group, plan6, {}, st6, used, hours, waited))
(run / 'farm' / 'out' / '2006.png').unlink()
assert 'no picture' in L._fits(group, plan6, {}, st6, zero, 1.0, [])
print('budget: a round is not started past late_rounds, late_min or late_gpu_h, under a reader of the frames, or without an earlier picture')

# which findings get a round
L, run = late_at('targets')
found = [f(1, 'flash', 6, 6), f(2, 'pop', 1, 12), f(3, 'flash', 6, 6, shot='S3', base=3000), f(4, 'step', 9, 9), f(5, 'flash', 3, 3),
         dict(id='Q006', kind='level', shot='S2', verdict='unexplained'), f(7, 'flash', 8, 8, 'explained'), f(8, 'flash', 2, 2)]
# what stage 6b-qc's one more render did is read from the fields of its record (again.frames[].state, again.exchanged), not from the words it gives a finding
qc6 = dict(unexplained=[dict(id='Q001', again='rendered again: the same picture came back, so the fault is in the scene'), dict(id='Q002'), dict(id='Q003'), dict(id='Q004'),
                        dict(id='Q005'), dict(id='Q006'), dict(id='Q007')],
           again=dict(asked=[2003, 2006, 2009], exchanged=[2009], frames=[dict(frame=2003, state=late.SAME_STATE), dict(frame=2009, state='exchanged'),
                                                                        dict(frame=2006, state='no valid picture came back')]))
# ... by ONE function, which _targets and not_tried both call (again6): (the frames that came back the same picture, the frames exchanged for another picture).
# What stage 6b-qc only wanted (`asked`) is no render, and a render that gave no valid picture has shown nothing
asked6 = dict(asked=[1012, 2006], frames=[], exchanged=[], state='left')       # stage 6b-qc's record in a scene with a film look: it wanted two frames and rendered none
CASES6 = ((asked6, None, 'asked alone: not rendered again'),
          (dict(asked6, state='done', frames=[dict(frame=2006, state='exchanged')], exchanged=[2006]), 'still', 'exchanged: rendered again'),
          (dict(asked6, state='done', frames=[dict(frame=2006, state=late.SAME_STATE)]), 'same picture', 'the same picture came back: rendered again'),
          (dict(asked6, state='done', frames=[dict(frame=2006, state='no valid picture came back')]), None, 'no valid picture came back: not rendered again'),
          (dict(asked=[2006]), None, 'asked alone'), (dict(exchanged=[2006]), 'still', 'exchanged'),
          (dict(asked6, state='taken back', frames=[dict(frame=2006, state='exchanged')]), None, 'an exchange that was taken back: the frame is the earlier one'))
for rec6a, came6, what6 in CASES6:
    assert late.again6(dict(again=rec6a)) == ({2006} if came6 == 'same picture' else set(), {2006} if came6 == 'still' else set()), (what6, rec6a, late.again6(dict(again=rec6a)))
assert late.again6(qc6) == ({2003}, {2009}) and late.again6(None) == late.again6({}) == late.again6(dict(again='x')) == (set(), set()), 'the record of the rows below; no record: nothing came back'
rec6, groups6 = dict(left=[]), [dict(sid='S1', frames=12), dict(sid='S2', frames=12), dict(sid='S3', frames=12, adopted=True)]
got, held6 = L._targets(found, qc6, dict(groups=groups6), late.settings(dict(late_rounds=1)), rec6)
left6 = {late.ledger_id(t): (klass, why) for t, klass, why in held6.values()}
rows6 = [late.left_row(t, klass, why, None) for t, klass, why in held6.values()]     # (as the stage writes a finding no round was made for)
assert all((x['state'], x['judged']) == ('left', False) and 'not verified' in x['finding'] for x in rows6), ('a finding without a round is left and not verified', rows6)
assert [t['id'] for t in got] == ['Q001'] and sorted(left6) == ['qc:S2:farm_flash_3-3', 'qc:S2:farm_level_Q006', 'qc:S2:farm_pop_1-12', 'qc:S2:farm_step_9-9', 'qc:S3:farm_flash_6-6'], (got, left6)
assert [late.ledger_id(t) for t, _, _ in held6.values()] == ['qc:S2:farm_pop_1-12', 'qc:S3:farm_flash_6-6', 'qc:S2:farm_step_9-9', 'qc:S2:farm_flash_3-3', 'qc:S2:farm_level_Q006'], 'in the check\'s order'
for i, klass, word in (('qc:S2:farm_pop_1-12', 'no reach', 'late_frames'), ('qc:S3:farm_flash_6-6', 'no reach', 'delivered scene'), ('qc:S2:farm_step_9-9', 'no reach', 'one more render does not cure it'),
                       ('qc:S2:farm_flash_3-3', 'same picture', 'the fault is in the scene'), ('qc:S2:farm_level_Q006', 'no reach', 'names no frames')):
    assert left6[i][0] == klass and word in left6[i][1], (i, left6[i])
# with `late_fix` a fault of that length and one a render of stage 6b-qc did not cure have classes of their own: the shot's author can be asked for them.
# The same findings, the same reasons, the same order; without the key the classes are those above
gotb, heldb = L._targets(found, qc6, dict(groups=groups6), late.settings(dict(late_rounds=1, late_fix=True)), dict(left=[]))
leftb = {late.ledger_id(t): (klass, why) for t, klass, why in heldb.values()}
assert [t['id'] for t in gotb] == ['Q001'] and list(heldb) == list(held6) and {i: w for i, (_, w) in leftb.items()} == {i: w for i, (_, w) in left6.items()}, (gotb, leftb)
assert {i: k for i, (k, _) in leftb.items()} == dict({i: k for i, (k, _) in left6.items()}, **{'qc:S2:farm_pop_1-12': 'length', 'qc:S2:farm_step_9-9': 'still'}), leftb
assert [k for k, _ in leftb.values() if k in late.FIXABLE] == ['length', 'still', 'same picture'] and [k for k, _ in left6.values() if k in late.FIXABLE] == ['same picture'], (leftb, left6)
assert all((x['state'], x['judged']) == ('left', False) and 'not verified' in x['finding'] for x in [late.left_row(t, klass, why, None) for t, klass, why in heldb.values()]), heldb
rec6 = dict(left=[])
got, held6 = L._targets(found, dict(qc6, again=None), dict(groups=groups6), late.settings(dict(late_rounds=1)), rec6)
assert got and len(held6) == 3, 'no one more render in the record: nothing of it is read'
assert 'lanes' not in rec6, 'no lane on: nothing of lanes in the record'
for fix6 in (False, True):                               # late_frames 0: no round for one frame either, and the sentence does not call one frame "a fault of that length"
    got0, held0 = L._targets([found[0]], dict(qc6, again=None), dict(groups=groups6), late.settings(dict(late_rounds=1, late_frames=0, **(dict(late_fix=True) if fix6 else {}))), dict(left=[]))
    (t0, klass0, why0), = held0.values()
    assert got0 == [] and 'it names 1 frame, more than a late round renders again (late_frames 0)' in why0 and 'single frames' not in why0, (fix6, held0)
    assert klass0 == ('length' if fix6 else 'no reach') and (klass0 in late.FIXABLE) is fix6, \
        ('one frame that no round may render again: with `late_fix` it is longer than a late round renders again and the shot\'s author can be asked; without the key, no reach', fix6, klass0)
# ... and of such a finding nothing has shown where the cause is: one frame, held back by late_frames 0 alone, of which no picture came back from stage 6b-qc's
# one more render either. The review of the author's round must not say of it that the cause is in the shot's own files (not_tried; the scene `zero` of
# late_fix_scene.py reads the review). What stage 6b-qc only WANTED to render again (`asked`) is no render: with a film look it renders none (qcact.py, again())
drawn6, none6 = late.plan_frames(dict(groups=groups6)), dict(qc6, again=None)
assert late.not_tried(found[0], 'length', drawn6, none6) and late.not_tried(found[0], 'length', drawn6, {}) and not late.not_tried(found[0], 'no reach', drawn6, none6) \
    and not late.not_tried(found[0], 'same picture', drawn6, none6), 'one frame nobody rendered again, with the class late_frames 0 gives it'
for rec6a, came6, what6 in CASES6:
    assert late.not_tried(found[0], 'length', drawn6, dict(again=rec6a)) is (came6 is None), ('nothing has shown where the cause is unless a picture of the frame came back from a render', what6, rec6a)
    one6, held1 = L._targets([found[0]], dict(qc6, again=rec6a), dict(groups=groups6), late.settings(dict(late_rounds=1, late_frames=1, late_fix=True)), dict(left=[]))
    assert ([t['id'] for t in one6], [k for _, k, _ in held1.values()]) == ((['Q001'], []) if came6 is None else ([], [came6])), \
        ('the same reading as _targets: where a late round may render one frame, it renders exactly the frame not_tried calls not rendered again', what6, one6, held1)
assert late.not_tried(found[0], 'length', drawn6, dict(again=dict(asked=[2003], exchanged=[2009]))), 'another frame rendered again says nothing of this one'
assert not late.not_tried(found[1], 'length', drawn6, none6) and late.not_tried(dict(found[1], farm=[2006, 2007]), 'length', {2001, 2006, 2012}, none6), \
    'more than one frame the farm rendered is a fault of that length; a span that holds one frame the farm rendered is one frame'
# ... and what the review of the author's round says of that one frame, by ONE function the stage calls for the review's two texts (review_words, with seen6 for
# what stage 6b-qc's own render of the frame gave). A conclusion names what it rests on: "the cause is in the shot's own files" is said of one frame only with
# the render that came back named beside the stage's reason; "no frame was rendered again" only where stage 6b-qc made no render of the frame; and of a render
# that gave no picture the check could read the review says that a render was made. The records of the last two kinds are CONSTRUCTED here: no valid picture
# came back (which the scene `zero_lost` of late_fix_scene.py MAKES by the programs) and an exchange that was taken back (which no scene makes)
ZERO6, flash6 = 'it names 1 frame, more than a late round renders again (late_frames 0)', 'the flash at frame 6'
WORDS6 = {'same picture': late.SAME_STATE, 'still': 'another picture came back and the check still finds it'}
for rec6a, came6, what6 in CASES6:
    q6a, row6 = dict(qc6, again=rec6a), [x for x in rec6a.get('frames') or [] if x.get('frame') == 2006]
    held0 = {'Q001': (found[0], 'length', ZERO6)}
    seen0, blind0 = late.seen6(held0, drawn6, q6a), {i for i, (t, k, _) in held0.items() if late.not_tried(t, k, drawn6, q6a)}
    tried0, where0 = late.review_words([(found[0], ZERO6)], blind0, seen0)
    if came6 is not None:                                # a picture came back: the conclusion, and the render it rests on beside the reason
        assert seen0 == {'Q001': (6, (True, WORDS6[came6]))}, ('what stage 6b-qc\'s render of the frame gave, and the frame by its number in its shot', what6, seen0)
        assert (tried0, where0) == ('%s; stage 6b-qc rendered frame 6 again: %s' % (ZERO6, WORDS6[came6]), late.CAUSE_SHOWN), ('the conclusion names the render it rests on', what6, tried0, where0)
    elif not row6:                                       # no render was made: the review says so and names none
        assert seen0 == {} and (tried0, where0) == (ZERO6, late.CAUSE_NOT_SHOWN), ('no render of the frame was made', what6, seen0, tried0, where0)
    else:                                                # a render was made and gave no picture the check could read
        if row6[0]['state'] == 'exchanged':
            assert seen0 == {'Q001': (6, (False, 'another picture came back and was not put in place'))}, ('an exchange that was taken back (CONSTRUCTED record)', what6, seen0)
        else:
            assert seen0 == {'Q001': (6, (False, 'no valid picture came back'))}, ('a render that gave no valid picture (CONSTRUCTED record)', what6, seen0)
        assert tried0 == '%s; stage 6b-qc rendered frame 6 again: %s' % (ZERO6, seen0['Q001'][1][1]), ('the review says what the render gave', what6, tried0)
        assert where0 == late.CAUSE_LOST % flash6 + '.' and where0.endswith(', so nothing has shown where the cause is.') and 'o frame was rendered again' not in tried0 + where0 \
            and late.CAUSE_SHOWN not in where0, ('a render was made (CONSTRUCTED record): the review does not say that none was, and does not say where the cause is', what6, where0)
    assert (late.CAUSE_SHOWN in where0) <= ('stage 6b-qc rendered frame 6 again: ' in tried0) and ('o frame was rendered again' in where0) <= (not row6 and came6 is None), \
        ('"the cause is in the shot\'s own files" never stands without the render it rests on, and "no frame was rendered again" never where one was', what6, tried0, where0)
assert late.render6(None, 2006) is late.render6({}, 2006) is late.render6(dict(again='x'), 2006) is late.render6(qc6, 2012) is None and late.render6(qc6, 2003) == (True, late.SAME_STATE) \
    and late.render6(qc6, 2009)[0] is True and late.render6(qc6, 2006) == (False, 'no valid picture came back'), 'no record, no row of the frame: no render; the record of the rows above'
assert late.seen6({'Q001': (found[0], 'same picture', 'x'), 'Q002': (found[1], 'length', 'x')}, drawn6, qc6) == {} \
    and late.seen6({'Q005': (found[4], 'length', ZERO6)}, drawn6, qc6) == {'Q005': (3, (True, late.SAME_STATE))}, 'only the one frame no late round may render again; the frame is the shot\'s number'
# ... with other findings of the shot in one review each conclusion has its own ground, and without such a frame the words are those of every review
LONG6, flash3 = 'it names 12 frames, more than a late round renders again (late_frames 0): a fault of that length is not one of single frames', dict(found[4])
mix6 = dict(again=dict(frames=[dict(frame=2006, state='no valid picture came back')]))        # (CONSTRUCTED)
heldm = {'Q002': (found[1], 'length', LONG6), 'Q005': (flash3, 'length', ZERO6), 'Q001': (found[0], 'length', ZERO6)}
seenm, blindm = late.seen6(heldm, drawn6, mix6), {i for i, (t, k, _) in heldm.items() if late.not_tried(t, k, drawn6, mix6)}
rowsm = [(t, why) for t, _, why in heldm.values()]
assert seenm == {'Q001': (6, (False, 'no valid picture came back'))} and blindm == {'Q001', 'Q005'}, (seenm, blindm)
assert late.review_words(rowsm, blindm, seenm) == (' '.join(sorted({LONG6, ZERO6, late.TRIED6 % (ZERO6, 6, 'no valid picture came back')})),
                                                   '%s; %s; %s.' % (late.CAUSE_LOST % flash6, late.CAUSE_NONE % 'the flash at frame 3', late.CAUSE_REST)), late.review_words(rowsm, blindm, seenm)
assert late.review_words(rowsm[:1] + rowsm[2:], {'Q001'}, seenm)[1] == '%s; %s.' % (late.CAUSE_LOST % flash6, late.CAUSE_REST) \
    and late.review_words(rowsm[1:], blindm, seenm)[1] == '%s; %s.' % (late.CAUSE_LOST % flash6, late.CAUSE_NONE % 'the flash at frame 3'), 'a render that gave nothing, beside a longer fault or beside a frame nobody rendered'
some6 = late.review_words(rowsm[:2], {'Q005'}, {})
assert some6 == (' '.join(sorted({LONG6, ZERO6})), late.CAUSE_SOME % 'the flash at frame 3') and some6[1] == 'F%s; %s.' % ((late.CAUSE_NONE % 'the flash at frame 3')[1:], late.CAUSE_REST), \
    ('without a render of stage 6b-qc the words are those of every review, and the new sentences say the same in the same words', some6)
assert late.review_words(rowsm[:1]) == late.review_words(rowsm[:1], (), {}) == (LONG6, late.CAUSE_SHOWN) and late.review_words(rowsm[1:2], {'Q005'}) == (ZERO6, late.CAUSE_NOT_SHOWN), 'as before'
assert 'it names 12 frames, more than a late round renders again (late_frames 8): a fault of that length is not one of single frames' == left6['qc:S2:farm_pop_1-12'][1], left6
for lanes6 in (('design',), ('people',), ('archive', 'people'), ('design', 'archive', 'people')):
    rec6 = dict(left=[])
    got, held6 = late.Late(dict(L.ns, LANES=Lanes(*lanes6)))._targets(found, qc6, dict(groups=groups6), late.settings(dict(late_rounds=1, late_fix=True)), rec6)
    assert got == [], ('graphics lanes: no round', lanes6)
    said = 'graphics lanes are on in this scene (%s)' % ', '.join(lanes6)
    assert len(held6) == 6 and all(said in why and klass == 'no reach' and klass not in late.FIXABLE for t, klass, why in held6.values()
                                   if late.ledger_id(t) != 'qc:S2:farm_level_Q006'), held6
    assert rec6['lanes'] == list(lanes6), ('the stage record names the lanes', rec6.get('lanes'))
assert set(late.LANE_NAMES) == set(__import__('lanes').state({})), 'the lanes this file asks for are the lanes the tree has'
print('targets: no round for more frames than late_frames, for a delivered scene\'s frames, for what stage 6b-qc already rendered again (by its record\'s fields), '
      'for a finding without frames, in a scene with graphics lanes')

# a start with an open round that cannot be finished; a put back that is not byte for byte
L, run = late_at('start')
L.recover()                                              # no round: nothing
journal(run, state='rendering')
said = stops(L.recover, 'cannot be finished')            # (no record of stage 6b-qc: nothing says what the round was made for)
assert 'late round 1 (rendering) is open' in said, said
# the key taken out of a run that holds a round: the start refuses and names the round, open or closed; the gate itself stays behind the key
for cfg in ({}, dict(late_rounds=0), dict(late_min=5)):
    said = stops(late.Late(dict(L.ns, CFG=cfg)).recover, '`late_rounds` is not set')
    assert 'late round 1 (rendering) is open' in said and '[2006]' in said and str(run / 'late' / 'r1') in said and 'Put the key back' in said, said
journal(run, state='closed', verdict=late.BACK)
L.recover()                                              # every round closed: nothing to finish
said = stops(late.Late(dict(L.ns, CFG={})).recover, '`late_rounds` is not set')
assert 'holds late round 1 (put back)' in said and 'Put the key back' in said, said
# what the start says is held of the open round is true of it: a round of kind (b) that still waits for its author has moved no frame of the farm, and
# the start says so; of every other open round (kind (a); kind (b) past its author; kind (b) with a manifest on the disk) it says the frames are on trial
Lb, runb = late_at('start_waiting')
for kind6, state6, with_man, moved in (('b', 'planned', False, False), ('b', 'authored', False, False), ('b', 'decided', False, False), ('b', 'rendering', False, True),
                                   ('b', 'set aside', False, True), ('a', 'planned', False, True), ('b', 'planned', True, True)):
    journal(runb, kind=kind6, shot='S2', frames=[2001, 2006, 2012], state=state6)
    if with_man:
        late.write_manifest(runb / 'farm', runb / 'late' / 'r1', late.manifest(runb / 'farm', [2006]))
    said = stops(late.Late(dict(Lb.ns, CFG={})).recover, '`late_rounds` is not set')
    assert 'late round 1 (%s) is open' % state6 in said and 'Put the key back' in said, said
    assert ('frames [2001, 2006, 2012] of the farm are on trial' in said) is moved and ('the author of shot S2 was asked and no frame of the farm has moved' in said) is not moved, \
        ('the start says what is held of the open round, and it is true of the round', kind6, state6, with_man, said)
L, run = late_at('back')
farm6, folder6 = run / 'farm', run / 'late' / 'r1'
man6 = late.manifest(farm6, [2006])
late.write_manifest(farm6, folder6, man6)
late.set_aside(farm6, folder6, man6)
(farm6 / 'out' / '2006.png').write_text('the round\'s picture')
(folder6 / 'before' / 'out' / '2006.png').write_text('the earlier picture, damaged while it was set aside')
stops(lambda: L._round(1, folder6, dict(k=1, frames=[2006], findings=[], state='decided', verdict=late.BACK, reason='x', began=time.time()), [], plan6, None, None),
      'NOT back as they were', RuntimeError)
print('start and put back: an open round that cannot be finished stops the start and is named; so does a run that holds a round and has lost the key; '
      'a put back that is not byte for byte stops the scene')


# the gates of the verification
def verify(name, after=(), same=False, evidence=None, look=None):
    """One round in state `verifying` on a made-up farm: frame 2006 was set aside and has come back."""
    L, run = late_at(name, QCACT=Check(list(after)), **({'farm_evidence': evidence} if evidence else {}))
    farm, folder = run / 'farm', run / 'late' / 'r1'
    man = late.manifest(farm, [2006])
    late.write_manifest(farm, folder, man)
    late.set_aside(farm, folder, man)
    (farm / 'out' / '2006.png').write_text('this is no picture')
    (farm / 'out' / '2006.json').write_text(json.dumps(dict(frame=2006, sha256='again', size=[128, 72], look_id='L1')))
    if look:
        (farm / 'look.json').write_text(json.dumps(dict(state='applied', look_id=look)))
    j = dict(k=1, kind='a', frames=[2006], rendered=[2006], targets=[before[0]], check='qc_late1', deadline=time.time() + 60, readers=['pilot_motion'])
    keep = late.compare, late.lookfarm
    if same is not None:                                 # the two pictures as the tree's rule would tell them (None: the real comparison, of a file that is no picture)
        late.compare = lambda *a: dict(same=same, against=None if same else dict(tile=9.0), sha256='again')

    class Look:
        recover_swap = staticmethod(lambda farm: dict(state='applied'))
        more = staticmethod(lambda *a, **kw: None)
    late.lookfarm = Look
    try:
        return L._verify(1, folder, j, man, before, whole, None, dict(wait=0, margin=0))
    finally:
        late.compare, late.lookfarm = keep


got = verify('v_kept')
assert (got['verdict'], got['class'], got['read_earlier']) == (late.KEPT, 'cured', ['pilot_motion']) and 'anywhere' in got['reason'], got
assert got['checks'][-1]['changed'] == [] and 'records differently' not in got['reason'], got['checks']
got = verify('v_changed', after=[m3(f(2, 'step', 6, 12), 90.0, (.6, .1, .9, .5))])       # found before at these frames, and recorded otherwise by the check after the round
row6, = got['checks'][-1]['changed']
assert got['verdict'] == late.KEPT and got['checks'][-1]['new'] == [] and '1 finding(s) it found before it records differently now' in got['reason'], got
assert row6 == dict(id='Q002', ledger='qc:S2:farm_step_6-12', kind='step', shot='S2', frames=[6, 12], verdict='unexplained', before=[dict(measure=None, where=None)],
                    after=dict(measure=dict(z=90.0), where=[.6, .1, .9, .5]), place='on a frame that was made again'), ('the round\'s check row names it, with both records and where it lies', row6)
got = verify('v_same', same=True)
assert (got['verdict'], got['class']) == (late.BACK, 'same picture'), got
got = verify('v_unread', same=None)
assert (got['verdict'], got['class']) == (late.BACK, 'unverified') and 'could not be compared' in got['reason'] and got['same']['2006'].get('error'), got


def refuse(groups):
    raise ValueError('frame 2006: the receipt names another scene file')


got = verify('v_alien', evidence=refuse)
assert (got['verdict'], got['class']) == (late.BACK, 'unverified') and 'refused the new ones' in got['reason'] and 'another scene file' in got['reason'], got
got = verify('v_look', look='L2')
assert (got['verdict'], got['class']) == (late.BACK, 'unverified') and 'the look\'s pass did not finish' in got['reason'], got
assert verify('v_looked', look='L1')['verdict'] == late.KEPT
got = verify('v_still', after=[before[0]])
assert (got['verdict'], got['class']) == (late.BACK, 'still'), got
for name, new, where in (('v_on', f(1, 'pop', 6, 6), 'on a frame that was made again'), ('v_beside', f(1, 'pop', 7, 7), 'beside one that was made again'),
                         ('v_far', f(1, 'pop', 12, 12), 'on another frame of the same shot'), ('v_other', f(1, 'pop', 9, 9, shot='S1', base=1000), 'in another shot'),
                         ('v_noframe', dict(id='Q009', kind='level', shot='S2', verdict='unexplained'), 'no frame of the farm named')):
    got = verify(name, after=[new, f(2, 'step', 6, 12)])
    assert (got['verdict'], got['class']) == (late.BACK, 'worse') and where in got['reason'] and str(new['kind']) in got['reason'] and 'read_earlier' not in got, (name, got)
    assert got['checks'][-1]['result'] == 'worse' and len(got['checks'][-1]['new']) == 1, got['checks']
got = verify('v_two', after=[f(1, 'pop', 7, 7), f(4, 'pop', 9, 9, shot='S1', base=1000), f(2, 'step', 6, 12)])
assert got['verdict'] == late.BACK and '(2)' in got['reason'] and 'beside' in got['reason'] and 'in another shot' in got['reason'], ('every new finding is named', got['reason'])
print('verification: kept only when the check finds nothing new anywhere; a keep names what read the earlier frames; a picture that cannot be read, a look\'s pass '
      'that is short and evidence that refuses are put back as unverified')

# ---------------------------------------------------------------- 8. what the records say
import deliver  # noqa: E402

# the finding's own state, beside the cause of its round
for klass, judged, word in (('bounds', False, 'not verified'), ('unverified', False, 'not verified'), ('same picture', False, 'not verified'), ('no reach', False, 'not verified'),
                            ('still', True, 'found it again'), ('worse', True, 'were put back')):
    row = late.left_row(before[0], klass, 'why')
    assert (row['id'], row['class'], row['state'], row['judged']) == ('qc:S2:farm_flash_6-6', klass, 'left', judged) and word in row['finding'] and row['finding'].startswith('left'), row
    assert judged or 'verified' in row['finding'] and 'cured' not in row['finding'], row
got = L._verify(1, None, dict(frames=[2006], rendered=[]), None, None, None, None, None)        # the frame never came back
assert (got['verdict'], got['class']) == (late.BACK, 'bounds') and 'had not come back' in got['reason'], got
assert late.left_row(before[0], got['class'], got['reason'])['judged'] is False, 'the round ended by its bound; the finding is left and not verified, never judged'
# a cause of the name `still` that comes without a round (stage 6b-qc's own render), and a round of kind (b) that was not made after a round of kind (a) had read the check
row = late.left_row(before[0], 'still', 'stage 6b-qc rendered it again, another picture came back and the check still finds it', None)
assert (row['class'], row['judged']) == ('still', False) and 'not verified' in row['finding'], row
row = late.left_row(before[0], 'not made', 'late round 2: the author was asked and the version was not taken', 'still')
assert (row['class'], row['judged']) == ('not made', True) and 'found it again' in row['finding'], row

# work stage 6b-qc left undone, after the rounds
src6 = Path(qcact.__file__).read_text()
assert "dict(what='%s%%s' %% frames, why=why)" % late.AGAIN_LEFT in src6, 'the sentence of qcact.py that late.again_frames reads'
assert "row.update(state='%s'," % late.SAME_STATE in src6 and "info['exchanged'] = sorted(" in src6, 'the fields of qcact.py that late.Late._targets reads'
look6 = dict(what=late.AGAIN_LEFT + '%s' % [1006, 2006], why='the farm\'s pictures carry the film look')
other6 = dict(what='the second look at the farm\'s frames', why='it could not be handed out')
assert late.again_frames(look6) == [1006, 2006] and late.again_frames(other6) is None
for bad in ('rendering again frames', late.AGAIN_LEFT + '[]', late.AGAIN_LEFT + '[1006, "x"]', late.AGAIN_LEFT + '1006', late.AGAIN_LEFT + '[1006] and more', None):
    assert late.again_frames(dict(what=bad)) is None, bad
held6 = late.plan_frames(whole)
assert late.undone([look6, other6], {}, held6) == ([look6, other6], []), 'no kept round (none, or put back): the rows stay as stage 6b-qc wrote them'
stay, answered = late.undone([look6, other6], {2006: 1, 1006: 2}, held6)
assert stay == [other6] and answered == [dict(what=look6['what'], why=look6['why'], frames=[1006, 2006], rounds=[1, 2],
                                              said='frames [1006, 2006] were made again by late round 1, 2 and kept')], (stay, answered)
stay, answered = late.undone([look6, other6], {2006: 1}, held6)
assert stay[1] == other6 and stay[0]['what'] == late.AGAIN_LEFT + '[1006]' and look6['why'] in stay[0]['why'] and 'frames [2006] were made again by late round 1 and kept' in stay[0]['why'], stay
assert answered[0]['frames'] == [2006] and late.again_frames(stay[0]) == [1006], answered
span6 = dict(what=late.AGAIN_LEFT + '%s' % list(range(2006, 2013)), why='w')
assert late.undone([span6], {2006: 1, 2012: 1}, late.plan_frames(plan3))[0] == [], 'frames the farm never rendered are no work a round left'
assert late.undone([span6], {2006: 1}, late.plan_frames(plan3))[0][0]['what'] == late.AGAIN_LEFT + '[2012]'


# the delivery counts a left finding once
def told(name, closed, book):
    L, run = late_at(name)
    rows = [late.left_row(f(1, 'flash', 6, 6), 'bounds', 'late round 1: frames [2006] had not come back'), late.left_row(f(2, 'pop', 9, 9), 'no reach', 'no round'),
            late.left_row(f(3, 'step', 3, 3), 'still', 'late round 2: still')]
    (run / 'stage' / '6c-late.json').write_text(json.dumps(dict(rounds=[], budget={}, left=rows)))
    (run / 'findings.json').write_text(json.dumps(dict(version=1, items=[dict(id=i, state='left') for i in book])))
    where = run / 'film'
    deliver.told('closure', closed and '%d findings of the checks stay open at the end of the scene' % len(closed['left']), 'x', where)
    L.told(closed)
    L.told(closed)                                       # said again: the same
    late.Late(dict(L.ns, CFG={})).told(closed)           # without the key: nothing
    return deliver.read(where), deliver.lines(where)[0]


ids6 = ['qc:S2:farm_flash_6-6', 'qc:S2:farm_pop_9-9', 'qc:S2:farm_step_3-3']
dl, lines = told('told_none', None, ids6)                # no ledger that closes: one line a finding
assert sorted(dl['lacks']) == ['late:' + i for i in ids6] and len(lines) == 3, dl['lacks']
row = dl['lacks']['late:' + ids6[0]]
assert (row['class'], row['state'], row['judged']) == ('bounds', 'left', False) and 'is left, not verified' in row['what'] and 'left, not verified' in row['why'], row
assert dl['lacks']['late:' + ids6[2]]['judged'] is True and 'not verified' not in dl['lacks']['late:' + ids6[2]]['what'], dl['lacks']
assert [x['said'] for x in dl['late']['left']] == ['late:' + i for i in ids6]
dl, lines = told('told_closed', dict(left=[dict(id=i) for i in ids6]), ids6)          # the ledger closed and holds all three: its line counts them, and nothing else does
assert sorted(dl['lacks']) == ['closure'] and len(lines) == 1 and [x['said'] for x in dl['late']['left']] == ['closure'] * 3, dl['lacks']
assert [(x['id'], x['class'], x['state'], x['judged']) for x in dl['late']['left']] == [(ids6[0], 'bounds', 'left', False), (ids6[1], 'no reach', 'left', False), (ids6[2], 'still', 'left', True)]
dl, lines = told('told_part', dict(left=[dict(id=ids6[0])]), ids6[:1])               # a finding the ledger did not take is not lost: it keeps its own line
assert sorted(dl['lacks']) == ['closure', 'late:' + ids6[1], 'late:' + ids6[2]] and len(lines) == 3, dl['lacks']
L, run = late_at('told_shots')                           # kept rounds of both kinds: the frames of kind (a) by number, the shot of kind (b) by name
(run / 'stage' / '6c-late.json').write_text(json.dumps(dict(rounds=[], budget={}, left=[], read_earlier=dict(rounds=[1, 2], frames=[2006], shots=['S1'], tasks=['pilot_motion']))))
L.told(None)
row = deliver.read(run / 'film')['lacks']['late:read_earlier']
assert 'frames [2006] and every frame of S1' in row['what'] and 'pilot_motion' in row['what'] and row['class'] == 'unverified', row
L, run = late_at('told_turn')                            # a line of an earlier start goes when the ledger's line carries the finding now
(run / 'stage' / '6c-late.json').write_text(json.dumps(dict(rounds=[], budget={}, left=[late.left_row(f(1, 'flash', 6, 6), 'bounds', 'w')])))
L.told(None)
assert sorted(deliver.read(run / 'film')['lacks']) == ['late:' + ids6[0]]
(run / 'findings.json').write_text(json.dumps(dict(version=1, items=[dict(id=ids6[0], state='left')])))
deliver.told('closure', '1 findings of the checks stay open at the end of the scene', 'x', run / 'film')      # (the scheduler writes the closure's line before it calls told)
L.told(dict(left=[dict(id=ids6[0])]))
assert sorted(deliver.read(run / 'film')['lacks']) == ['closure'], 'counted once: by the closure\'s line'


# "said by the closure" is what the closure's line counted: a finding the ledger holds in another state when the scene ends has no line of its own either
L, run = late_at('told_other')
(run / 'stage' / '6c-late.json').write_text(json.dumps(dict(rounds=[], budget={}, left=[late.left_row(f(1, 'flash', 6, 6), 'no reach', 'no round'), late.left_row(f(2, 'pop', 9, 9), 'no reach', 'no round'),
                                                                                    late.left_row(f(3, 'step', 3, 3), 'no reach', 'no round')])))
(run / 'findings.json').write_text(json.dumps(dict(version=1, items=[dict(id=ids6[0], state='dismissed', by='triage_S2_end'), dict(id=ids6[1], state='left', by='closure')])))
deliver.told('closure', '1 findings of the checks stay open at the end of the scene', 'x', run / 'film')
ends6 = dict(left=[dict(id=ids6[1])])                    # what the closure's end returned: the items it holds as left
late.Late(dict(L.ns, CFG={})).told(ends6)
absent6 = deliver.lines(run / 'film')[0]                 # the scene's lines with the key absent
L.told(ends6)
dl = deliver.read(run / 'film')
assert [(x['id'], x['said'], x.get('ledger')) for x in dl['late']['left']] == [(ids6[0], 'ledger', dict(state='dismissed', by='triage_S2_end')), (ids6[1], 'closure', None),
                                                                              (ids6[2], 'late:' + ids6[2], None)], dl['late']['left']
assert sorted(dl['lacks']) == ['closure', 'late:' + ids6[2]], ('the ledger\'s owner settled the first: it is not counted as left, as without the key; the third the ledger never took', dl['lacks'])
(run / 'findings.json').write_text(json.dumps(dict(version=1, items=[dict(id=ids6[0], state='dismissed', by='triage_S2_end'), dict(id=ids6[1], state='left', by='closure'),
                                                                     dict(id=ids6[2], state='explained', by='rule')])))
L.told(ends6)
assert deliver.lines(run / 'film')[0] == absent6 and len(absent6) == 1, ('the count with the key is the count without it for a finding the stage did nothing for', deliver.lines(run / 'film')[0])
for state6 in ('left', 'open'):                          # `said` is true of the ledger: an item it holds as left or open that the closure's line did not count is said here
    (run / 'findings.json').write_text(json.dumps(dict(version=1, items=[dict(id=ids6[0], state=state6, by='x'), dict(id=ids6[1], state='left', by='closure')])))
    L.told(ends6)
    dl = deliver.read(run / 'film')
    assert [x['said'] for x in dl['late']['left']] == ['late:' + ids6[0], 'closure', 'late:' + ids6[2]] and sorted(dl['lacks']) == ['closure', 'late:' + ids6[0], 'late:' + ids6[2]], (state6, dl['lacks'])
deliver.told('closure', where=run / 'film')              # ... and of the delivery: without the closure's line nothing is "said by the closure"
L.told(ends6)
dl = deliver.read(run / 'film')
assert [x['said'] for x in dl['late']['left']] == ['late:' + i for i in ids6] and sorted(dl['lacks']) == ['late:' + i for i in ids6], dl['lacks']

# a finding the stage leaves that a kept round changed: left, with both records, the round and its frames; the delivery says so
rec6 = [dict(measure=dict(z=12.0), where=[.1, .1, .2, .2])], dict(measure=dict(z=40.0), where=[.1, .1, .2, .2])
rounds6 = [dict(k=1, verdict=late.KEPT, frames=[2006], checks=[dict(name='the farm\'s evidence', result='ok'), dict(name='qc_late1', result='cured', changed=[
               dict(id='Q002', ledger=ids6[1] + '_2', before=rec6[0], after=rec6[1], place='on another frame of the same shot')])]),
           dict(k=2, verdict=late.BACK, frames=[1006], checks=[dict(name='qc_late2', result='worse', changed=[dict(id='Q001', ledger=ids6[0], before=rec6[0], after=rec6[1], place='in another shot')])])]
chg6 = late.changes(rounds6)
assert chg6 == {ids6[1] + '_2': [dict(round=1, made_again=[2006], before=rec6[0], after=rec6[1], place='on another frame of the same shot')]}, ('a round that was put back changed nothing the film shows', chg6)
assert late.numbered(['a', 'b', 'a', 'a']) == ['a', 'b', 'a_2', 'a_3'] and late.changes([]) == {} and late.changes(None) == {}
rows6 = late.changed_left([late.left_row(f(1, 'flash', 6, 6), 'still', 'w1'), late.left_row(f(2, 'pop', 9, 9), 'no reach', 'w2'), late.left_row(f(5, 'pop', 9, 9), 'no reach', 'w3')], chg6)
assert all('changed' not in x for x in rows6[:2]) and (rows6[0]['why'], rows6[1]['why'], rows6[1]['judged']) == ('w1', 'w2', False), ('the other of two findings at the same frames is another finding', rows6[:2])
x = rows6[2]
assert (x['id'], x['class'], x['state'], x['judged'], x['finding'], x['changed']) == (ids6[1], 'no reach', 'left', True, late.CHANGED, chg6[ids6[1] + '_2']), x
assert x['why'].startswith('w3. Changed by a kept round: late round 1, which was kept, made frames [2006] again') and '"z": 12.0' in x['why'] and '"z": 40.0' in x['why'], x['why']
x, = late.changed_left([late.left_row(f(2, 'pop', 9, 9), 'still', 'w')], {ids6[1]: chg6[ids6[1] + '_2']})
assert x['finding'] == late.FINDING['still'] and x['judged'] is True and 'Changed by a kept round' in x['why'] and x['changed'], ('a row its own round judged keeps that sentence', x)
L, run = late_at('told_changed')
(run / 'stage' / '6c-late.json').write_text(json.dumps(dict(rounds=[], budget={}, left=[x, late.left_row(f(1, 'flash', 6, 6), 'bounds', 'w')])))
L.told(None)
dl = deliver.read(run / 'film')
row = dl['lacks']['late:' + ids6[1]]
assert 'is left, changed by a kept late round: ' in row['what'] and row['changed'] == x['changed'] and 'Changed by a kept round' in row['why'] and dl['late']['left'][0]['changed'] == x['changed'], row
assert 'changed' not in dl['lacks']['late:' + ids6[0]] and 'changed by' not in dl['lacks']['late:' + ids6[0]]['what'], dl['lacks']

# the ledger: a finding that got no round keeps what became of it, and carries this stage's word beside it
import closure  # noqa: E402

L, run = late_at('book')
t_round, t_open, t_seat, t_gone = f(1, 'flash', 6, 6), f(2, 'pop', 9, 9), f(3, 'step', 3, 3), f(4, 'flash', 2, 2)
i_round, i_open, i_seat, i_gone = (late.ledger_id(t) for t in (t_round, t_open, t_seat, t_gone))
seat6 = 'the seat reads it as a fault (a step in the light); no round of fixing follows the farm in a scene: the cut\'s repair order can carry it'
assert qcact.ledger(run, [qcact.item('qc', t_round, 'address', 'open', 'qcsort', 'no planned moment explains it', 'S2v1', 'farm_'),
                          qcact.item('qc', t_open, 'address', 'open', 'qcsort', 'no planned moment explains it', 'S2v1', 'farm_'),
                          qcact.item('qc', t_seat, 'address', 'left', 'judge1', seat6, 'S2v1', 'farm_')]) == []
plan7, own7 = dict(groups=[dict(sid='S1', frames=12), dict(sid='S2', frames=12, version='S2v1')]), ('state', 'by', 'why', 'history', 'version', 'text', 'frames', 'level', 'fact')


def book(run):
    return {x['id']: x for x in closure.items(run)}


def pass7(targets, done, rows):
    rec = dict(left=rows)
    L._ledger(targets, done, rec, plan7)
    return rec, book(run)


was = book(run)
rows7 = [late.left_row(t_open, 'no reach', 'it names 12 frames, more than a late round renders again'), late.left_row(t_seat, 'same picture', 'stage 6b-qc rendered it again'),
         late.left_row(t_gone, 'no reach', 'no round'), late.left_row(t_round, 'still', 'late round 1: another picture came back and the same check still finds it')]
back7 = {'Q001': dict(k=1, verdict=late.BACK, **{'class': 'still'})}
rec7, now = pass7([t_round], back7, list(rows7))
for i, row in ((i_open, rows7[0]), (i_seat, rows7[1])):
    assert {k: now[i].get(k) for k in own7} == {k: was[i].get(k) for k in own7}, ('what became of a finding without a round is as the ledger had it', now[i], was[i])
    assert now[i]['late'] == dict(state='left', reason='%s; the finding: %s' % (row['why'], late.NOT_JUDGED)), ('and the stage\'s word is beside it', now[i])
assert (now[i_open]['state'], now[i_open]['by'], now[i_open]['why']) == ('open', None, None) and (now[i_seat]['state'], now[i_seat]['by'], now[i_seat]['why']) == ('left', 'judge1', seat6)
assert (now[i_round]['state'], now[i_round]['by']) == ('left', 'late') and now[i_round]['why'].startswith('late round 1: ') and 'late' not in now[i_round], now[i_round]
assert i_gone not in now and len(now) == 3 and len(rec7['ledger']) == 1 and i_gone in rec7['ledger'][0] and 'not in the ledger' in rec7['ledger'][0], ('no item is made for it', rec7.get('ledger'))
rec7, again7 = pass7([t_round], back7, list(rows7[:2]) + [rows7[3]])
assert again7 == now and 'ledger' not in rec7, 'the same pass again (a restart of the stage) writes nothing'
ends7 = 'no seat settled it before the scene ended'
closure._close(run, {}, lambda it: ends7)                 # the scene's end: what is open stands, with the closure's own reason
end7 = book(run)
assert (end7[i_open]['state'], end7[i_open]['by'], end7[i_open]['why']) == ('left', 'closure', ends7), ('the closure\'s own reason, word for word', end7[i_open])
assert end7[i_open]['late'] == now[i_open]['late'] and end7[i_seat] == now[i_seat] and 'history' not in end7[i_open], end7[i_open]
rec7, turn7 = pass7([t_round, t_open], dict(back7, Q002=dict(k=2, verdict=late.KEPT, reason='another picture came back')), [rows7[1], rows7[3]])
assert (turn7[i_open]['state'], turn7[i_open]['by'], turn7[i_open]['late']) == ('repair', 'late', None), ('a finding that had a round since does not carry the word of the pass before', turn7[i_open])
assert turn7[i_seat] == now[i_seat]
# rounds of both kinds: a finding whose render round was put back and whose author round was kept is repaired by the later round; one whose author round was
# put back too is left by the stage with that round's reason; one that got no round of either kind is not settled here and carries the stage's word
L, run = late_at('book_fixed')
assert qcact.ledger(run, [qcact.item('qc', t, 'address', 'open', 'qcsort', 'no planned moment explains it', 'S2v1', 'farm_') for t in (t_round, t_open)]
                    + [qcact.item('qc', t_seat, 'address', 'left', 'judge1', seat6, 'S2v1', 'farm_')]) == []
rowsb = [late.left_row(t_open, 'still', 'late round 3: the author\'s version came back as another picture and the same check still finds it'),
         late.left_row(t_seat, 'same picture', 'stage 6b-qc rendered it again; the shot\'s author was not asked: no round is left')]
recb, wasb = dict(left=list(rowsb)), book(run)
fixedb = {'Q001': dict(k=2, kind='b', verdict=late.KEPT, reason='the author\'s version came back as another picture and the check no longer finds it'),
          'Q002': dict(k=3, kind='b', verdict=late.BACK, **{'class': 'still'})}
L._ledger([t_round, t_open], {'Q001': dict(k=1, verdict=late.BACK, **{'class': 'same picture'}), 'Q002': dict(k=1, verdict=late.BACK, **{'class': 'same picture'})}, recb, plan7, None, fixedb)
nowb = book(run)
assert (nowb[i_round]['state'], nowb[i_round]['by']) == ('repair', 'late') and nowb[i_round]['why'].startswith('late round 2: the author\'s version'), ('the later round says what became of it', nowb[i_round])
assert (nowb[i_open]['state'], nowb[i_open]['by'], nowb[i_open]['why']) == ('left', 'late', '%s; the finding: %s' % (rowsb[0]['why'], rowsb[0]['finding'])) and 'late' not in nowb[i_open], nowb[i_open]
assert {k: nowb[i_seat].get(k) for k in own7} == {k: wasb[i_seat].get(k) for k in own7} and nowb[i_seat]['late'] == dict(state='left', reason='%s; the finding: %s' % (rowsb[1]['why'], rowsb[1]['finding'])), \
    ('a finding that got no round of either kind is as the ledger had it, with the stage\'s word beside it', nowb[i_seat])
assert 'ledger' not in recb, recb
L._ledger([t_round, t_open], {}, dict(left=[rowsb[1]]), plan7, None, {'Q001': fixedb['Q001'], 'Q002': dict(k=3, kind='b', verdict=late.KEPT, reason='the author\'s version: cured')})
assert (book(run)[i_open]['state'], book(run)[i_open]['by']) == ('repair', 'late') and book(run)[i_open]['why'].startswith('late round 3: '), ('a round of kind (b) alone (stage 6b-qc had rendered it again)', book(run)[i_open])
L, run = late_at('book_changed')                        # a left finding that a kept round changed: the item says so, with both records; two findings at the same frames are two
t_two = f(5, 'flash', 6, 6)
assert qcact.ledger(run, [qcact.item('qc', t, 'address', 'open', 'qcsort', 'no planned moment explains it', 'S2v1', 'farm_') for t in (t_round, t_two, t_open)]) == []
ch7 = [dict(round=2, made_again=[1006], before=rec6[0], after=rec6[1], place='in another shot')]
rows = late.changed_left([late.left_row(t_open, 'no reach', 'no round'), late.left_row(t_round, 'still', 'late round 1: still'), late.left_row(t_two, 'still', 'late round 1: still')],
                         {i_open: ch7, i_round + '_2': ch7})
rec7 = dict(left=rows)
L._ledger([t_round, t_two], {'Q001': dict(k=1, verdict=late.BACK), 'Q005': dict(k=1, verdict=late.BACK)}, rec7, plan7)
now = book(run)
assert (now[i_open]['state'], now[i_open]['by']) == ('open', None) and now[i_open]['late'] == dict(state='left', reason='%s; the finding: %s' % (rows[0]['why'], late.CHANGED), changed=ch7), now[i_open]
assert 'Changed by a kept round' in now[i_open]['late']['reason'] and 'ledger' not in rec7, rec7
assert (now[i_round]['state'], now[i_round]['by'], now[i_round + '_2']['state']) == ('left', 'late', 'left') and 'Changed by a kept round' not in now[i_round]['why'] \
    and 'Changed by a kept round: late round 2' in now[i_round + '_2']['why'], ('each of the two carries its own reason', now[i_round]['why'], now[i_round + '_2']['why'])
# a finding that got no round, in a film where a kept round made again a frame of its span: the row says what the check after the round read, and
# the picture of its place that a seat of the closure would be shown is cut again from the frames as they stand, or not offered
long9, far9, twin9 = f(2, 'pop', 6, 12), f(4, 'flash', 3, 3), f(5, 'pop', 6, 12)
i_long, i_far = late.ledger_id(long9), late.ledger_id(far9)
first9 = late.named([long9, far9, twin9])
rows9 = lambda: [late.left_row(long9, 'no reach', 'w'), late.left_row(far9, 'no reach', 'w'), late.left_row(twin9, 'no reach', 'w')]      # noqa: E731
got9 = late.reread(rows9(), first9, late.named([long9]), {2006: 1, 2012: 2, 1001: 3})
assert got9[0]['read'] == dict(round=2, frames=[2006, 2012], found=True) and (got9[0]['judged'], got9[0]['finding']) == (True, late.READ[True] % (2, [2006, 2012])), got9[0]
assert 'read' not in got9[1] and got9[1]['finding'] == late.NOT_JUDGED, ('no frame of its span was made again: the sentence is true there, and stays', got9[1])
assert got9[2]['read'] == dict(round=2, frames=[2006, 2012], found=False) and (got9[2]['judged'], got9[2]['finding']) == (False, late.READ[False] % (2, [2006, 2012])) \
    and 'not verified' in got9[2]['finding'] and 'closes nothing but' in got9[2]['finding'], ('the second of two at the same frames is no longer listed: left, not verified, and closed by nobody here', got9[2])
assert late.reread(rows9(), first9, late.named([long9]), {}) == rows9(), 'after a put back the frames are those stage 6b-qc read: nothing is said'
x, = late.reread([late.left_row(long9, 'still', 'w')], first9, {}, {2006: 1})
assert x['finding'] == late.FINDING['still'] and x['judged'] is True and x['read'] == dict(round=1, frames=[2006], found=False), ('a row its own round judged keeps its sentence', x)
x, = late.reread(late.changed_left([late.left_row(long9, 'no reach', 'w')], {i_long: ch7}), first9, late.named([long9]), {2006: 1})
assert x['finding'] == late.CHANGED and x['read']['found'] is True, x
assert late.reread([late.left_row(long9, 'no reach', 'w')], {i_long: dict(long9, farm=None)}, {}, {2006: 1})[0]['finding'] == late.NOT_JUDGED, 'a finding that names no frame of the farm'
assert 'qcact.crops([f], folder, lib.FF' in Path(late.__file__).read_text(), 'the picture is cut by the quality check\'s own function'


def crops9(name, now, cut=True, state='open', made=None, targets=(), pair=None):
    L, run = late_at(name)
    old, (one, two) = {}, pair or (long9, far9)
    for t in (one, two):
        old[t['id']] = run / 'qcact' / 'farm' / 'crops' / ('f%s.jpg' % t['id'])
        old[t['id']].parent.mkdir(parents=True, exist_ok=True)
        old[t['id']].write_text('the earlier picture of %s' % t['id'])
    assert qcact.ledger(run, [qcact.item('qc', one, 'address', state, 'judge1' if state != 'open' else 'qcsort', 'w', 'S2v1', 'farm_', picture=old[one['id']]),
                              qcact.item('qc', two, 'address', 'open', 'qcsort', 'w', 'S2v1', 'farm_', picture=old[two['id']])]) == []
    calls, real = [], qcact.crops

    def crops(found, folder, ff, tag='', rec=None, log=None, budget=None):
        calls.append((json.loads(json.dumps(found)), str(folder)))
        if not cut:
            rec['crops'] = dict(why='1 could not be cut')
            return {}
        for x in found:
            (Path(folder) / (x['id'] + '.jpg')).write_text('the picture of %s as the frames stand' % x['id'])
        return {x['id']: str(Path(folder) / (x['id'] + '.jpg')) for x in found}

    qcact.crops = crops
    try:
        recs = []
        for _ in range(2):                               # the stage, and the stage once more (a restart)
            rows = late.reread([late.left_row(one, 'no reach', 'w'), late.left_row(two, 'no reach', 'w')], late.named([one, two]), now, {2006: 1} if made is None else made)
            L._crops(rows, now, {late.ledger_id(t) for t in targets})
            recs.append(dict(left=rows))
            L._ledger(list(targets), {}, recs[-1], plan7)
    finally:
        qcact.crops = real
    assert json.dumps(recs[0], sort_keys=True) == json.dumps(recs[1], sort_keys=True) and len(calls) <= (2 if pair else 1), ('the same pass again says the same and cuts nothing again', calls)
    assert all(p.read_text().startswith('the earlier picture') for p in old.values()), 'the earlier pictures are not written over'
    return run, recs[0], calls, book(run), {k: str(v) for k, v in old.items()}


run, rec9, calls, now, old9 = crops9('crop_again', late.named([long9, far9]))
new9 = str(run / 'late' / 'r1' / 'crops' / 'Q002.jpg')
assert calls == [([long9], str(run / 'late' / 'r1' / 'crops'))] and (now[i_long]['state'], now[i_long]['by'], now[i_long]['pictures']) == ('open', None, [new9]), (calls, now[i_long])
assert now[i_long]['late'] == dict(state='left', reason='w; the finding: %s' % (late.READ[True] % (1, [2006])), read=dict(round=1, frames=[2006], found=True),
                                   crop=dict(round=1, earlier=[old9['Q002']], now=new9, offered='the picture cut after late round 1, from the frames as they stand')), now[i_long]['late']
assert now[i_far]['pictures'] == [old9['Q004']] and now[i_far]['late'] == dict(state='left', reason='w; the finding: %s' % late.NOT_JUDGED) and rec9['left'][0]['crop'] == now[i_long]['late']['crop'], \
    ('a finding whose span holds no frame made again keeps its picture and its sentence', now[i_far])
closure._close(run, {}, lambda it: ends7)                 # the scene's end settles it, in its own words; the stage's word and the picture it names stay
end9 = book(run)[i_long]
assert (end9['state'], end9['by'], end9['why'], end9['pictures'], end9['late']) == ('left', 'closure', ends7, [new9], now[i_long]['late']), end9
run, rec9, calls, now, old9 = crops9('crop_gone', late.named([far9]))
crop9 = now[i_long]['late']['crop']
assert calls == [] and (now[i_long]['state'], now[i_long]['pictures']) == ('open', []) and (crop9['round'], crop9['earlier'], crop9['now']) == (1, [old9['Q002']], None), now[i_long]
assert crop9['offered'].startswith('none: a seat that is asked about this item is shown the pictures of the shot alone') and '[2006]' in crop9['offered'] and 'no longer lists the finding' in crop9['offered'], crop9
assert now[i_long]['late']['read'] == dict(round=1, frames=[2006], found=False) and 'not verified' in now[i_long]['late']['reason'] and not (run / 'late').exists(), now[i_long]['late']
run, rec9, calls, now, old9 = crops9('crop_fail', late.named([long9, far9]), cut=False)
crop9 = now[i_long]['late']['crop']
assert len(calls) == 1 and now[i_long]['pictures'] == [] and crop9['now'] is None and crop9['why'] == '1 could not be cut' and crop9['offered'].startswith('none: ') \
    and 'no longer lists' not in crop9['offered'], ('a picture that cannot be cut again: the earlier one is not offered in its place', crop9)
run, rec9, calls, now, old9 = crops9('crop_settled', late.named([long9, far9]), state='left')
assert calls == [] and now[i_long]['pictures'] == [old9['Q002']] and (now[i_long]['state'], now[i_long]['by']) == ('left', 'judge1') and 'crop' not in now[i_long]['late'] \
    and now[i_long]['late']['read'] == dict(round=1, frames=[2006], found=True), ('an item a seat settled is asked of nobody again: its picture stays; what the check read is said', now[i_long])
run, rec9, calls, now, old9 = crops9('crop_back', late.named([long9, far9]), made={})
assert calls == [] and now[i_long]['pictures'] == [old9['Q002']] and now[i_long]['late'] == dict(state='left', reason='w; the finding: %s' % late.NOT_JUDGED) and not (run / 'late').exists(), \
    ('after a put back nothing is cut and nothing is said', now[i_long])
run, rec9, calls, now, old9 = crops9('crop_target', late.named([long9, far9]), targets=[long9])      # a finding that was refused a round by the budget: the stage settles it itself
assert calls == [] and 'crop' not in rec9['left'][0] and rec9['left'][0]['read'] == dict(round=1, frames=[2006], found=True) and not (run / 'late').exists(), rec9['left'][0]
assert (now[i_long]['state'], now[i_long]['by'], now[i_long]['pictures']) == ('left', 'late', [old9['Q002']]) and 'late' not in now[i_long] and late.READ[True] % (1, [2006]) in now[i_long]['why'], \
    ('a finding the stage settles itself is asked of nobody: no picture is cut for it, its row says nothing of one, and its reason says what the check read', now[i_long])
assert "self._crops(rec['left'], named(before), {ledger_id(t) for t in own})" in Path(late.__file__).read_text().split('    def _stage(self, farm, read, fx=None):')[1].split('\n    def ')[0], \
    'the stage names the findings it settles itself to the function that cuts the pictures'

# Two findings of one kind at the same frames, both left without a round after a keep (the ledger names the second <id>_2: qcact.ledger): each item gets ITS
# OWN word of the stage and its own picture (remark). Were both words written under the first id, the second item would go on offering a seat the picture
# that was cut before the frame was made again
i_twin = i_long + '_2'
run, rec9, calls, now, old9 = crops9('crop_twin', late.named([long9, twin9]), pair=(long9, twin9))
new9, new9b = (str(run / 'late' / 'r1' / 'crops' / ('%s.jpg' % q)) for q in ('Q002', 'Q005'))
assert sorted(now) == [i_long, i_twin] and [[t['id'] for t in c[0]] for c in calls] == [['Q002'], ['Q005']], ('two items, and one picture cut again for each', sorted(now), calls)
for i9, q9, n9 in ((i_long, 'Q002', new9), (i_twin, 'Q005', new9b)):
    assert (now[i9]['state'], now[i9]['by'], now[i9]['pictures']) == ('open', None, [n9]), ('each of the two items offers the picture cut again of its own finding', i9, now[i9])
    assert now[i9]['late'] == dict(state='left', reason='w; the finding: %s' % (late.READ[True] % (1, [2006])), read=dict(round=1, frames=[2006], found=True),
                                   crop=dict(round=1, earlier=[old9[q9]], now=n9, offered='the picture cut after late round 1, from the frames as they stand')), (i9, now[i9]['late'])
assert [x['crop']['now'] for x in rec9['left']] == [new9, new9b] and [x['id'] for x in rec9['left']] == [i_long, i_long], ('the stage record: two rows of one plain id, each with its own picture', rec9['left'])
run, rec9, calls, now, old9 = crops9('crop_twin_gone', late.named([long9]), pair=(long9, twin9))      # ... and the check after the round lists one of the two only
new9 = str(run / 'late' / 'r1' / 'crops' / 'Q002.jpg')
crop9 = now[i_twin]['late']['crop']
assert [[t['id'] for t in c[0]] for c in calls] == [['Q002']] and now[i_long]['pictures'] == [new9] and now[i_long]['late']['read'] == dict(round=1, frames=[2006], found=True) \
    and now[i_long]['late']['crop']['now'] == new9, ('the first is found again: its picture is cut again', calls, now[i_long])
assert (now[i_twin]['state'], now[i_twin]['pictures']) == ('open', []) and now[i_twin]['late']['read'] == dict(round=1, frames=[2006], found=False) and 'not verified' in now[i_twin]['late']['reason'] \
    and (crop9['round'], crop9['earlier'], crop9['now']) == (1, [old9['Q005']], None) and 'no longer lists the finding' in crop9['offered'], \
    ('the second is no longer listed: its own item says so and offers no picture; the earlier one is not offered in its place', now[i_twin])

L, run = late_at('book_bad')                             # a ledger that cannot be read is left as it is, and the record says what was not written
(run / 'findings.json').write_text('{"version": 1, "items": [{"id": "x"}]}')
bad7 = (run / 'findings.json').read_text()
assert late.remark(run, [], lambda *a: None) == [] and 'not written' in late.remark(run, [rows7[0]], lambda *a: None)[0] and (run / 'findings.json').read_text() == bad7
print('records: a left finding is left and not verified unless the same check was read on a round\'s frames; work stage 6b-qc left undone is no open work for frames '
      'a round made again and kept; the delivery counts a left finding once, and "said by the closure" is what its line counted; a finding without a round keeps what '
      'the ledger says became of it and carries the stage\'s word in a field of its own; a left finding that a kept round changed says so, with both records; one whose span holds a frame a kept round made again says what the check after the round read, '
      'and its picture is cut again from the frames as they stand or not offered')

# ---------------------------------------------------------------- 8. the seats of stage 6b-qc after a keep
import qcsort  # noqa: E402

pics8 = root / 'pics8'
pics8.mkdir()
for n in (1001, 1006, 1012, 2001, 2006, 2012):               # the farm rendered frames 1, 6 and 12 of each shot
    (pics8 / ('%04d.png' % n)).write_text('p')


def g(i, kind, a, b, z, shot='S2', base=2000, verdict='unexplained'):
    return dict(f(i, kind, a, b, verdict, shot, base), measure=dict(z=z), why='the picture leaves its course here', **{'class': 'content'},
                pics=dict(dir=str(pics8), fmt='%04d.png', a=base + a, b=base + b, lo=base + 1, hi=base + 12))


step8, flash8, s1a, s1b = g(4, 'step', 6, 12, 14), g(3, 'flash', 6, 6, 13), g(2, 'flash', 12, 12, 20, 'S1', 1000), g(1, 'flash', 6, 6, 5, 'S1', 1000)
assert [k for _, k in qcact.seat_frames(step8)] == [2001, 2012, 2012], 'a step from 6 to 12: the frame before it, the frame after the change, and no later picture than 12'
assert qcact.seat_frames(flash8) == [('BEFORE', 2001), ('AT', 2006), ('AFTER', 2012)] and [k for _, k in qcact.seat_frames(s1a)] == [1006, 1012, 1012]
assert qcact.seat_top([s1b, s1a]) is s1a and qcact.seat_top([dict(s1b, measure=dict(z=20)), s1a])['shot_frames'] == [6, 6], 'the strongest, the first of equals'
assert src6.count('_beside(p, a, -1)') == 1 and 'f = seat_top(fs)' in src6 and 'want = seat_frames(f)' in src6, 'seat() asks the same two functions: the rule is written once'
assert "seat(found, contract.get('shots') or [], moments, st, rec, 'f', " in src6 and "name = 'qcj_%s_%s_%s' % (tag, " in src6 and (late.SEAT, late.SEAT_AGAIN) == ('qcj_f_', 'qcj_l'), \
    'the names of the seats of stage 6b-qc, as late.py reads them'
assert late.made_again([dict(k=1, verdict=late.BACK, frames=[2006]), dict(k=2, verdict=late.KEPT, frames=[2012, 2006]), dict(k=3, verdict=late.BACK, frames=[1001])]) == {2012: 2, 2006: 2}
first8 = [s1b, s1a, flash8, step8, g(5, 'flash', 3, 3, 9, verdict='explained')]
i_s1b, i_s1a, i_flash, i_step = (late.ledger_id(x) for x in (s1b, s1a, flash8, step8))


def ex(by, **more):
    return dict(state='explained', by=by, why='the plan names it', **more)


held8 = {i_s1b: ex('qcj_f_S1_flash'), i_s1a: ex('qcj_f_S1_flash'), i_step: ex('qcj_f_S2_step'), i_flash: dict(state='left', by='qcj_f_S2_flash', why='a fault')}
assert late.seats_earlier(first8, held8, {2006: 1}) == [dict(seat='qcj_f_S2_step', shown=[2001, 2012, 2012], saw=[], findings=[dict(id=i_step, frames=[2006])])], \
    'the span holds a frame made again and the copies do not: named by its span'
assert late.seats_earlier(first8, held8, {2001: 1}) == [dict(seat='qcj_f_S2_step', shown=[2001, 2012, 2012], saw=[2001], findings=[dict(id=i_step, frames=[])])], \
    'the copies hold a frame made again and the span does not: named by its copies'
assert late.seats_earlier(first8, held8, {2012: 2}) == [dict(seat='qcj_f_S2_step', shown=[2001, 2012, 2012], saw=[2012], findings=[dict(id=i_step, frames=[2012])])]
assert late.seats_earlier(first8, held8, {1012: 1}) == [dict(seat='qcj_f_S1_flash', shown=[1006, 1012, 1012], saw=[1012], findings=[dict(id=i_s1b, frames=[]), dict(id=i_s1a, frames=[1012])])], \
    'a seat answers for every finding of its shot and kind: all of them rest on what it was shown'
assert [x['seat'] for x in late.seats_earlier(first8, held8, {1012: 1, 2006: 1})] == ['qcj_f_S1_flash', 'qcj_f_S2_step']
assert late.seats_earlier(first8, held8, {}) == [] and late.seats_earlier(first8, held8, late.made_again([dict(k=1, verdict=late.BACK, frames=[2006])])) == [], 'nothing after a put back'
assert late.seats_earlier(first8, held8, {1001: 1}) == [] and late.seats_earlier(first8, {}, {2006: 1}) == [], 'no seat was shown it, no span holds it; no item says explained'
for now8, there in ((dict(state='left', by='late', why='w', history=[ex('qcj_f_S2_step')]), True), (ex('qcj_l1_S2_step', history=[ex('qcj_f_S2_step')]), True),
                    (dict(state='repair', by='late', why='w', history=[ex('qcj_f_S2_step'), ex('qcj_l1_S2_step')]), True),
                    (dict(state='dismissed', by='triage_S2_end', why='w', history=[ex('qcj_f_S2_step')]), False), (ex('rule'), False), (dict(state='left', by='qcj_f_S2_step', why='a fault'), False),
                    (dict(state='repair', by='late', why='w', history=[dict(state='left', by='qcj_f_S2_step', why='a fault')]), False)):
    assert bool(late.seats_earlier(first8, dict(held8, **{i_step: now8}), {2006: 1})) is there, ('a second pass of the stage finds its own word on the item, and only its own', now8)
ch8 = [dict(round=1, made_again=[2006], before=[dict(measure=dict(z=20), where=None)], after=dict(measure=dict(z=60), where=None), place='in another shot')]
got8 = late.seats_earlier(first8, held8, {2006: 1}, None, {i_s1a: ch8, i_flash: ch8})
assert got8 == [dict(seat='qcj_f_S1_flash', shown=[1006, 1012, 1012], saw=[], findings=[dict(id=i_s1a, frames=[], changed=ch8)]),
                dict(seat='qcj_f_S2_step', shown=[2001, 2012, 2012], saw=[], findings=[dict(id=i_step, frames=[2006])])], \
    ('a finding a seat explained and a kept round changed is named whatever its frames; the seat\'s other findings and what no seat explained are not', got8)
assert late.seats_earlier(first8, held8, {}, None, {i_s1a: ch8}) == got8[:1] and not late.on_earlier(got8[0], got8[0]['findings'][0]) and late.on_earlier(got8[1], got8[1]['findings'][0])
said8 = late.seat_basis(got8[0], got8[0]['findings'][0])
assert said8.startswith('seat qcj_f_S1_flash of stage 6b-qc had explained it as the check recorded it then (late round 1, which was kept, made frames [2006] again') \
    and '"z": 20' in said8 and '"z": 60' in said8 and 'earlier picture' not in said8, ('its pictures are still the film\'s: the words do not say otherwise', said8)
w = late.seat_word(got8[0], got8[0]['findings'][0], dict(s1a, seat=dict(name='qcj_l1_S1_flash', verdict='no answer', reason='')), None, 1, 'qc_late1', 'qc_scene', True)
assert (w['state'], w['by'], w['class'], w['verdict']) == ('left', 'late', 'earlier record', 'no answer') and w['why'].startswith(late.EARLIER_RECORD + ': ') and '"z": 60' in w['why'], w
assert late.left_row(s1a, 'earlier record', 'w')['finding'] == late.NOT_READ['earlier record'] == late.NOT_READ['earlier picture']
s8 = root / 's8'
(s8 / 'qcj_f_S1_flash').mkdir(parents=True)
(s8 / 'qcj_f_S1_flash' / 'PROMPT.md').write_text('FINDING: %s\n' % qcsort.sentence(s1b))      # the ledger does not hold the seat's every finding: the question names the one it was shown
got8 = late.seats_earlier(first8, held8, {1001: 1}, s8)
assert got8 == [dict(seat='qcj_f_S1_flash', shown=[1001, 1006, 1012], saw=[1001], findings=[dict(id=i_s1b, frames=[]), dict(id=i_s1a, frames=[])])], got8
(s8 / 'qcj_f_S1_flash' / 'PROMPT.md').write_text('FINDING: another one\n')
got8 = late.seats_earlier(first8, held8, {2006: 1}, s8)
assert got8[0]['seat'] == 'qcj_f_S1_flash' and got8[0]['shown'] is None and len(got8[0]['findings']) == 2 and 'cannot be read' in late.seat_basis(got8[0], got8[0]['findings'][0]), \
    ('what the seat was shown cannot be read: its findings are named, never passed over', got8)

# what becomes of one such finding
seat8, x8 = dict(seat='qcj_f_S2_step', shown=[2001, 2012, 2012], saw=[]), dict(id=i_step, frames=[2006])
word8 = lambda now, ruled=None, same=True: late.seat_word(seat8, x8, now, ruled, 1, 'qc_late1', 'qc_scene', same)      # noqa: E731
w = word8(None)
assert (w['state'], w['by']) == ('repair', 'late') and 'class' not in w and all(t in w['why'] for t in (
    'no longer finds it', 'qc_late1', 'the command and so the limits of qc_scene', 'NOT a finding the round was made for', 'qcj_f_S2_step', 'earlier picture', '[2006]')), w
w = word8(None, same=False)
assert (w['state'], w['by'], w['class']) == ('left', 'late', 'earlier picture') and w['why'].startswith(late.EARLIER) and 'did not run with the command' in w['why'], w
w = word8(None, dict(rule='event', event=dict(what='the keeper steps back', frame=6)))
assert (w['state'], w['by']) == ('explained', 'late') and 'its rule "event" explains it' in w['why'] and 'the keeper steps back' in w['why'] and 'NOT a finding' in w['why'], w
w = word8(dict(step8, seat=dict(name='qcj_l1_S2_step', verdict='planned', reason='the keeper steps back')))
assert w == dict(state='explained', by='qcj_l1_S2_step', verdict='planned', why='the keeper steps back'), ('as the stage takes it: the seat\'s reason, nothing added', w)
w = word8(dict(step8, seat=dict(name='qcj_l1_S2_step', verdict='fault', reason='the light jumps')))
assert (w['state'], w['by'], w['class']) == ('left', 'qcj_l1_S2_step', 'fault') and all(t in w['why'] for t in ('reads it as a fault (the light jumps)', 'The round is kept', 'not its target', 'qcj_f_S2_step')), w
for said8, verdict, word in ((dict(name='qcj_l1_S2_step', verdict='cannot tell', reason='too dark'), 'cannot tell', 'could not tell (too dark)'),
                             (dict(name='qcj_l1_S2_step', verdict='no answer', reason=''), 'no answer', 'gave no answer within its time'),
                             (dict(verdict='not asked', reason='the bound qc_judge (3) was reached'), 'not asked', 'the bound qc_judge (3) was reached'),
                             (dict(verdict='not asked', reason='no seat is asked (qc_judge 0)'), 'not asked', 'no seat is asked (qc_judge 0)'),
                             (dict(verdict='not asked', reason="NoHome('2 prepared homes left in pool med, kept for the seats that count: qcj_l1_S2_step is not asked')"), 'not asked', 'NoHome('),
                             (dict(verdict='not asked', reason="OSError('no picture of frame 2012')"), 'not asked', 'no picture of frame 2012'), (None, 'not asked', 'does not list it as a finding a seat is asked about')):
    w = word8(dict(step8, **({'seat': said8} if said8 else {})))
    assert (w['state'], w['by'], w['class'], w['verdict']) == ('left', 'late', 'earlier picture', verdict) and w['why'].startswith(late.EARLIER + ': ') and word in w['why'], (said8, w)
    assert w.get('not_asked') == (None if verdict != 'not asked' else 'qc_judge' if 'qc_judge' in word else 'no home' if 'NoHome' in word else 'no picture' if 'no picture' in word else 'other'), w
row = late.left_row(step8, 'fault', 'w')
assert row['judged'] is True and 'reads it as a fault' in row['finding'], row
row = late.left_row(step8, 'earlier picture', 'w')
assert row['judged'] is False and row['finding'] == late.NOT_READ['earlier picture'] and 'not verified' in row['finding'] and 'no seat has read it' in row['finding'], row


# the stage's side: the new seat is asked by qcact.seat() itself (here a stand-in in its place that answers as it does), and the ledger says what became of each
def seats8(name, after, said=None, cmd='the command', rounds=None, more=None):
    L, run = late_at(name, cfg=dict(late_rounds=1, judge_min=6))
    (run / 'hand' / 'contracts.json').write_text(json.dumps(dict(shots=[dict(id='S1'), dict(id='S2', intent='the keeper steps back')])))
    for task, c in dict(dict(qc_scene='the command', qc_late1=cmd), **(more or {})).items():      # (more: the commands of the checks of later rounds)
        (run / 'tasks' / (task + '.json')).write_text(json.dumps(dict(cmd=c)))
    assert qcact.ledger(run, [qcact.item('qc', s1a, 'report', 'explained', 'qcj_f_S1_flash', 'a match flares', 'farm', 'farm_'),
                              qcact.item('qc', flash8, 'address', 'left', 'qcj_f_S2_flash', seat6, 'S2v1', 'farm_'),
                              qcact.item('qc', step8, 'report', 'explained', 'qcj_f_S2_step', 'the plan names it', 'S2v1', 'farm_')]) == []
    calls, real = [], qcact.seat

    def seat(found, shots, moments, st, rec, tag, folder, log=print):
        calls.append(dict(found=json.loads(json.dumps(found)), shots=shots, moments=moments, st=st, tag=tag, folder=str(folder)))
        rec['judge'] = dict(asked=1 if (said or {}).get('name') else 0)
        for x in found:
            x['seat'] = dict(said)
            if said.get('verdict') == 'planned':
                x.update(verdict='explained', rule='seat', event=dict(what=said['reason'], source='seat'))

    qcact.seat = seat
    try:
        rounds = [dict(k=1, verdict=late.KEPT, frames=[2006], check='qc_late1')] if rounds is None else rounds
        was, rec, mom = json.dumps(after, sort_keys=True), dict(left=[], rounds=rounds), {'S2': [dict(frame=2, last=2, what='the shutter bangs')]}
        seats = L._seats(first8, after, rounds, dict(report_task=None), plan7, mom, dict(judge=6, margin=2, wait=0))
        L._ledger([], {}, rec, plan7, seats)
        L._said(rec, seats)
        again = L._seats(first8, after, rounds, dict(report_task=None), plan7, mom, dict(judge=6, margin=2, wait=0))      # the stage once more (a restart)
        rec2 = dict(left=[], rounds=rounds)
        L._ledger([], {}, rec2, plan7, again)
        L._said(rec2, again)
    finally:
        qcact.seat = real
    assert json.dumps(after, sort_keys=True) == was, 'the round\'s record of the check is not written into'
    assert json.dumps(rec2, sort_keys=True) == json.dumps(rec, sort_keys=True), ('the same pass again says the same', rec, rec2)
    return L, run, rec, calls, book(run)


L, run, rec8, calls, now = seats8('seat_planned', [flash8, step8], dict(name='qcj_l1_S2_step', verdict='planned', reason='the keeper steps back'))
assert (now[i_step]['state'], now[i_step]['by'], now[i_step]['why']) == ('explained', 'qcj_l1_S2_step', 'the keeper steps back'), now[i_step]
assert [(h['state'], h['by'], h['why']) for h in now[i_step]['history']] == [('explained', 'qcj_f_S2_step', 'the plan names it')], ('the earlier seat\'s word stays, in the history; one entry after two passes', now[i_step])
assert (now[i_s1a]['by'], now[i_flash]['by']) == ('qcj_f_S1_flash', 'qcj_f_S2_flash') and 'history' not in now[i_s1a] and 'history' not in now[i_flash], 'what rests on no frame made again is not touched'
assert rec8['left'] == [] and 'ledger' not in rec8, rec8
early8 = rec8['read_earlier']
assert (early8['rounds'], early8['frames'], early8['tasks']) == ([1], [2006], []) and early8['asked_again'] == dict(check='qc_late1', limits='the command of qc_scene', asked=1), early8
assert [(x['seat'], x['shown'], x['saw']) for x in early8['seats']] == [('qcj_f_S2_step', [2001, 2012, 2012], [])], early8
assert early8['seats'][0]['findings'] == [dict(id=i_step, frames=[2006], found=True, state='explained', by='qcj_l1_S2_step', verdict='planned', why='the keeper steps back', asked='qcj_l1_S2_step')]
c8 = calls[0]
assert len(calls) == 2 and c8['found'] == [step8], ('the new seat gets the finding as the check after the round lists it: no word of the earlier answer', c8['found'])
assert (c8['tag'], c8['folder'], c8['st']['judge'], c8['st']['judge_min']) == ('l1', str(run / 'late' / 'r1' / 'seat'), 6, 6) and c8['shots'][1]['intent'] == 'the keeper steps back' and 'S2' in c8['moments'], c8

L, run, rec8, calls, now = seats8('seat_fault', [flash8, step8], dict(name='qcj_l1_S2_step', verdict='fault', reason='the light jumps'))
assert (now[i_step]['state'], now[i_step]['by']) == ('left', 'qcj_l1_S2_step') and 'The round is kept' in now[i_step]['why'] and len(now[i_step]['history']) == 1, now[i_step]
left8, = rec8['left']
assert (left8['id'], left8['class'], left8['state'], left8['judged']) == (i_step, 'fault', 'left', True) and now[i_step]['why'] == '%s; the finding: %s' % (left8['why'], left8['finding']), rec8['left']
(run / 'stage' / '6c-late.json').write_text(json.dumps(dict(rounds=rec8['rounds'], budget={}, left=rec8['left'], read_earlier=rec8['read_earlier'])))
deliver.told('closure', '1 findings of the checks stay open at the end of the scene', 'x', run / 'film')
L.told(dict(left=[dict(id=i_step)]))
dl = deliver.read(run / 'film')
assert sorted(dl['lacks']) == ['closure'] and [x['said'] for x in dl['late']['left']] == ['closure'] and dl['late']['read_earlier']['seats'][0]['seat'] == 'qcj_f_S2_step', \
    ('counted once, by the closure\'s line, and the delivery names the seat', dl['lacks'])
(run / 'findings.json').unlink()
L.told(None)
dl = deliver.read(run / 'film')
assert 'late:' + i_step in dl['lacks'] and dl['lacks']['late:' + i_step]['judged'] is True and 'not verified' not in dl['lacks']['late:' + i_step]['what'], dl['lacks']

for tag8, said8, verdict, which in (('seat_silent', dict(name='qcj_l1_S2_step', verdict='no answer', reason=''), 'no answer', None),
                                    ('seat_cannot', dict(name='qcj_l1_S2_step', verdict='cannot tell', reason='too dark'), 'cannot tell', None),
                                    ('seat_bound', dict(verdict='not asked', reason='the bound qc_judge (3) was reached'), 'not asked', 'qc_judge'),
                                    ('seat_home', dict(verdict='not asked', reason="NoHome('2 prepared homes left in pool med')"), 'not asked', 'no home'),
                                    ('seat_nopic', dict(verdict='not asked', reason="OSError('no picture of frame 2012')"), 'not asked', 'no picture')):
    L, run, rec8, calls, now = seats8(tag8, [flash8, step8], said8)
    assert (now[i_step]['state'], now[i_step]['by']) == ('left', 'late') and now[i_step]['why'].startswith(late.EARLIER) and now[i_step]['history'][0]['by'] == 'qcj_f_S2_step', (tag8, now[i_step])
    assert [(x['id'], x['class'], x['judged']) for x in rec8['left']] == [(i_step, 'earlier picture', False)], (tag8, rec8['left'])
    x = rec8['read_earlier']['seats'][0]['findings'][0]
    assert (x['state'], x['by'], x['verdict'], x.get('not_asked'), x['found']) == ('left', 'late', verdict, which, True), (tag8, x)

# a finding a seat had explained that a kept round changed, on frames that were not made again: asked again like the others; the record holds both records
wide8 = dict(s1a, measure=dict(z=60), where=[.6, .1, .9, .5])
rounds8 = [dict(k=1, verdict=late.KEPT, frames=[2006], check='qc_late1', checks=[dict(name='qc_late1', result='cured', changed=[
    dict(id='Q002', ledger=i_s1a, before=[late.record(s1a)], after=late.record(wide8), place='in another shot')])])]
want8 = [dict(round=1, made_again=[2006], before=[late.record(s1a)], after=late.record(wide8), place='in another shot')]
for tag8, said8, state, by, klass in (('changed_planned', dict(name='qcj_l1_S1_flash', verdict='planned', reason='a match flares'), 'explained', 'qcj_l1_S1_flash', None),
                                      ('changed_fault', dict(name='qcj_l1_S1_flash', verdict='fault', reason='the light jumps'), 'left', 'qcj_l1_S1_flash', 'fault'),
                                      ('changed_silent', dict(name='qcj_l1_S1_flash', verdict='no answer', reason=''), 'left', 'late', 'earlier record')):
    L, run, rec8, calls, now = seats8(tag8, [flash8, step8, wide8], said8, rounds=rounds8)
    assert sorted(x['id'] for x in calls[0]['found']) == ['Q002', 'Q004'] and (now[i_s1a]['state'], now[i_s1a]['by'], now[i_s1a]['history'][0]['by']) == (state, by, 'qcj_f_S1_flash'), (tag8, now[i_s1a])
    x, = [x for s in rec8['read_earlier']['seats'] if s['seat'] == 'qcj_f_S1_flash' for x in s['findings']]
    assert (x['id'], x['frames'], x['changed'], x['state'], x['by']) == (i_s1a, [], want8, state, by), (tag8, x)
    mine = [x for x in rec8['left'] if x['id'] == i_s1a]
    assert [(x['class'], x['changed']) for x in mine] == ([(klass, want8)] if klass else []), (tag8, rec8['left'])
    assert klass is None or ('as the check recorded it then' in now[i_s1a]['why'] and '"z": 60' in now[i_s1a]['why'] and 'earlier picture' not in now[i_s1a]['why']), (tag8, now[i_s1a]['why'])
    assert klass != 'fault' or 'The round is kept' in now[i_s1a]['why'], now[i_s1a]['why']
assert now[i_s1a]['why'].startswith(late.EARLIER_RECORD + ': '), now[i_s1a]['why']

L, run, rec8, calls, now = seats8('seat_gone', [flash8])                                  # the check after the round no longer finds the step
assert calls == [] and (now[i_step]['state'], now[i_step]['by']) == ('repair', 'late') and 'NOT a finding the round was made for' in now[i_step]['why'], ('nobody is asked about what is not found', now[i_step])
assert rec8['left'] == [] and rec8['read_earlier']['seats'][0]['findings'][0]['found'] is False and rec8['read_earlier']['asked_again']['limits'] == 'the command of qc_scene'
L, run, rec8, calls, now = seats8('seat_limits', [flash8], cmd='the command --set flash_z=9.0')          # ... by a check with other limits than the stage's: no repair
assert calls == [] and (now[i_step]['state'], now[i_step]['by']) == ('left', 'late') and now[i_step]['why'].startswith(late.EARLIER) and 'did not run with the command' in now[i_step]['why'], now[i_step]
assert [(x['id'], x['class'], x['judged']) for x in rec8['left']] == [(i_step, 'earlier picture', False)] and rec8['read_earlier']['asked_again']['limits'] == 'not the command of qc_scene', rec8
L, run, rec8, calls, now = seats8('seat_back', [flash8, step8], dict(name='qcj_l1_S2_step', verdict='fault', reason='x'), rounds=[dict(k=1, verdict=late.BACK, frames=[2006], check='qc_late1')])
assert calls == [] and rec8 == dict(left=[], rounds=rec8['rounds']) and (now[i_step]['state'], now[i_step]['by'], now[i_step]['why']) == ('explained', 'qcj_f_S2_step', 'the plan names it') \
    and 'history' not in now[i_step] and not (run / 'late').exists(), ('after a put back nobody is asked and nothing is said or written', rec8, now[i_step])
# Two kept rounds: the frames as they stand are those after the LAST one, and the findings handed in are its check's. So the seats are asked for that
# round: the new seat's tag and folder, the check the record names, the words of a finding that is no longer found, and the command that is held against
# stage 6b-qc's are round 2's, not round 1's
two8 = [dict(k=1, verdict=late.KEPT, frames=[2006], check='qc_late1'), dict(k=2, verdict=late.KEPT, frames=[2012], check='qc_late2')]
L, run, rec8, calls, now = seats8('seat_last', [flash8, step8], dict(name='qcj_l2_S2_step', verdict='planned', reason='the keeper steps back'), rounds=two8, more=dict(qc_late2='the command'))
assert len(calls) == 2 and (calls[0]['tag'], calls[0]['folder']) == ('l2', str(run / 'late' / 'r2' / 'seat')) and not (run / 'late' / 'r1').exists(), \
    ('the seat is asked for the last kept round: its name says round 2 and its pictures are copied under that round', [(c['tag'], c['folder']) for c in calls])
assert rec8['read_earlier']['asked_again'] == dict(check='qc_late2', limits='the command of qc_scene', asked=1) and (now[i_step]['state'], now[i_step]['by']) == ('explained', 'qcj_l2_S2_step') \
    and [x['seat'] for x in rec8['read_earlier']['seats']] == ['qcj_f_S2_step'], ('the record names the check of the last kept round', rec8['read_earlier'])
L, run, rec8, calls, now = seats8('seat_last_gone', [flash8], rounds=two8, more=dict(qc_late2='the command'))
assert calls == [] and (now[i_step]['state'], now[i_step]['by']) == ('repair', 'late') and 'after late round 2 (qc_late2, with the command and so the limits of qc_scene) no longer finds it' in now[i_step]['why'] \
    and 'qc_late1' not in now[i_step]['why'] and rec8['read_earlier']['asked_again'] == dict(check='qc_late2', limits='the command of qc_scene'), ('what no longer finds it is the check after round 2', now[i_step])
L, run, rec8, calls, now = seats8('seat_last_limits', [flash8], rounds=two8, more=dict(qc_late2='the command --set flash_z=9.0'))      # round 1's check ran with the stage's command, round 2's did not
assert calls == [] and (now[i_step]['state'], now[i_step]['by']) == ('left', 'late') and 'The check after late round 2 (qc_late2) no longer finds it, but it did not run with the command' in now[i_step]['why'] \
    and [(x['id'], x['class'], x['judged']) for x in rec8['left']] == [(i_step, 'earlier picture', False)] \
    and rec8['read_earlier']['asked_again'] == dict(check='qc_late2', limits='not the command of qc_scene'), ('the limits that count are those of the last kept round\'s check: no repair', now[i_step], rec8)
print('seats: after a keep each seat of stage 6b-qc that was shown a frame made again, and each finding it explained on one or that a kept round changed, is named; the '
      'finding is read on the frames as they stand (repair, explained by a new seat, left by it, or left as explained on the earlier picture with the cause); nothing after a put back')

# the closing standard (config closure_standard): the stage hands qcact.seat() `standard` as stage 6b-qc hands it. Here qcact.seat() ITSELF runs (only the
# session and the picture cutter are stand-ins) over two findings of one shot and kind that the first seat had explained: the new seat is shown the stronger
# one, the other says so (`shown`, `of`), and the item that is built for it carries `proxy`: the finding the answer was given about, in the words of the
# seat's question. The item of the finding the seat WAS shown carries the field too, with null (qcact.item(): "it was shown this one, whatever an earlier
# pass said"); the field is absent only where the standard is off. What the ledger then holds of that word is PRINTED, not asserted: qcact.ledger() is
# the quality check's own writer (not this stage's to change). The stage itself reads the field nowhere.
import lib  # noqa: E402


def standard8(name, standard):
    L, run = late_at(name, cfg=dict(late_rounds=1, judge_min=6, **({} if standard is None else dict(closure_standard=standard))))
    (run / 'hand' / 'contracts.json').write_text(json.dumps(dict(shots=[dict(id='S1', intent='a match flares twice'), dict(id='S2')])))
    for task in ('qc_scene', 'qc_late1'):
        (run / 'tasks' / (task + '.json')).write_text(json.dumps(dict(cmd='the command')))
    assert qcact.ledger(run, [qcact.item('qc', t, 'report', 'explained', 'qcj_f_S1_flash', 'a match flares', 'farm', 'farm_') for t in (s1b, s1a)]) == []
    asked, real = [], (lib.judge, lib.ballot, qcact.wait_done, qcact.picture)
    lib.judge = lambda name, prompt, pics, schema, **kw: asked.append((name, prompt, [str(p) for p, _ in pics])) or name
    lib.ballot = lambda name, prompt, pics, schema, model: dict(verdict='planned', reason='a match flares')
    qcact.wait_done = lambda name, until=None: dict(name=name)
    qcact.picture = lambda ff, src, dst, *a, **kw: Path(dst).write_text('a copy of %s' % Path(src).name) > 0
    try:
        rounds = [dict(k=1, verdict=late.KEPT, frames=[1012], check='qc_late1')]
        seats = L._seats(first8, [s1b, s1a, flash8, step8], rounds, dict(report_task=None), plan7, {}, dict(judge=6, margin=2, wait=0))
        rec = dict(left=[], rounds=rounds)
        L._ledger([], {}, rec, plan7, seats)
    finally:
        lib.judge, lib.ballot, qcact.wait_done, qcact.picture = real
    assert [a[0] for a in asked] == ['qcj_l1_S1_flash'] and [Path(p).name for p in asked[0][2]] == ['qcj_l1_S1_flash_%s.png' % x for x in ('BEFORE', 'AT', 'AFTER')] \
        and 'frame 12' in asked[0][1] and '6' in asked[0][1].split('other frames of the shot: ')[1][:8], ('one seat, shown the stronger of the two; the other is named to it by its frame', asked)
    assert rec['left'] == [] and 'ledger' not in rec, rec
    return {x['id']: x for x in seats['items']}, book(run)


for std8 in ('report', 'act'):
    items8, now = standard8('standard_' + std8, std8)
    assert items8[i_s1b].get('proxy') == qcsort.sentence(s1a) and 'shot S1, frame 12: flash' in items8[i_s1b]['proxy'], \
        ('the finding the seat was not shown says whose picture the answer was given on: the finding the seat was shown, in the words of its question',
         std8, items8[i_s1b].get('proxy'), qcsort.sentence(s1a))
    assert 'proxy' in items8[i_s1a] and items8[i_s1a]['proxy'] is None, \
        ('the finding the seat was shown says so: the field is there and names nobody (null)', std8, 'proxy' in items8[i_s1a], items8[i_s1a].get('proxy'))
    assert all((now[i]['state'], now[i]['by'], now[i]['why']) == ('explained', 'qcj_l1_S1_flash', 'a match flares') for i in (i_s1b, i_s1a)), now
    print('standard %s: the item built for %s carries proxy = %r; in the ledger the item holds proxy = %r (by %s), and %s holds proxy = %r'
          % (std8, i_s1b, items8[i_s1b]['proxy'][:60], now[i_s1b].get('proxy'), now[i_s1b]['by'], i_s1a, now[i_s1a].get('proxy')))
for std8 in (None, 'off'):
    items8, now = standard8('standard_%s' % std8, std8)
    assert not any('proxy' in x for x in items8.values()) and not any('proxy' in x for x in now.values()), ('without the standard no finding says it was not shown', std8, items8)
    assert all((now[i]['state'], now[i]['by']) == ('explained', 'qcj_l1_S1_flash') for i in (i_s1b, i_s1a)), now
print('standard: with closure_standard on, the seat asked again after a keep is asked as the standard has it (qcact.seat() marks the finding it was not shown; '
      'the item built for it carries proxy, by value; the item of the finding it was shown carries proxy = None); without it nothing is marked')
# ---------------------------------------------------------------- 10. kind (b): who is asked, within what bounds, under what name, on which frames
# The lines of kind (b) that no row held (a condition of the independent review). Each function is called as the stage calls it.
import ahead  # noqa: E402
import qcsort  # noqa: E402


class Switch:
    """A lane of the scheduler that is on or off (REVISE: a scene that continues a delivered one)."""

    def __init__(self, on=False):
        self.on = lambda: on


for bad10 in ('yes', 'true', 1, 0, [], 1.0):
    try:
        late.validate(dict(late_rounds=1, late_fix=bad10))
        raise AssertionError('accepted late_fix %r' % (bad10,))
    except ValueError as e:
        assert 'late_fix must be true or false' in str(e), e
for fine10 in (dict(late_fix=True), dict(late_fix=False), dict(late_fix=None), {}):
    late.validate(dict(late_rounds=1, **fine10))
assert [late.settings(dict(late_rounds=1, **x))['fix'] for x in (dict(late_fix=True), dict(late_fix=False), {})] == [True, False, False]
print('key late_fix: true or false; every other value is refused at the start')

# who is asked, and within what bounds (_fits_b). Shot S2 has 12 frames of 60 s: 0.2 GPU hours; the author 5, the lock 4, the vote 3 minutes, the frames 12
# on one worker, and one more: 25 minutes
CFGB = dict(late_rounds=2, late_fix=True, fix_min=5, lock_min=4, judge_min=3)
planb = dict(groups=[dict(sid='S1', frames=12, expect_s=60), dict(sid='S2', frames=12, expect_s=60)])
fxb = dict(shots=dict(S1=dict(version='S1fix'), S2=dict(version='S2fix')))
rowsb = [(f(1, 'flash', 6, 6), 'late round 1: the same picture came back')]
zero10 = dict(rounds=0, min=0.0, gpu_h=0.0)
st_of = lambda minutes: late.settings(dict(CFGB, late_min=minutes))


def fits_b(cfg=CFGB, st=None, used=zero10, hours=1.0, waited=(), fx=fxb, plan=planb, revise=False):
    L, _ = late_at('fits_b', cfg=cfg, REVISE=Switch(revise))
    return L._fits_b('S2', rowsb, plan, {}, st or st_of(30), used, hours, list(waited), fx)


def no(got, klass, *words):
    return got is not None and got[0] == klass and all(w in got[1] for w in words)


assert fits_b() is None, fits_b()
assert no(fits_b(waited=['pilot_motion']), 'bounds', 'late_wait_min', 'pilot_motion', 'not exchanged under a reader'), fits_b(waited=['pilot_motion'])
assert no(fits_b(used=dict(zero10, rounds=2)), 'bounds', 'late_rounds 2'), fits_b(used=dict(zero10, rounds=2))
for name10, got10 in (('solo mode', fits_b(cfg=dict(CFGB, mode='solo'))), ('a scene that continues a delivered one', fits_b(revise=True)),
                      ('a shot without a version', fits_b(fx=dict(shots=dict(S2=dict())))), ('a shot without a record', fits_b(fx=dict(shots={}))),
                      ('an adopted shot', fits_b(plan=dict(groups=[planb['groups'][0], dict(planb['groups'][1], adopted=True)])))):
    assert no(got10, 'no reach', 'no fix stage whose author could be asked'), (name10, got10)
assert no(fits_b(fx=dict(shots=dict(S2=dict(version='S2fix', look='L2')))), 'no reach', 'finish of stage 5b-look (L2)')
assert no(fits_b(fx=dict(shots=dict(S2=dict(version='S2fix', reopen=dict(round=1))))), 'no reach', 'locked again on reopened data')
assert fits_b(hours=0.2) is None and no(fits_b(hours=0.19), 'bounds', 'late_gpu_h', 'for the 12 frames of the shot') \
    and no(fits_b(used=dict(zero10, gpu_h=0.81)), 'bounds', 'late_gpu_h'), ('the GPU hours of the whole shot are held against late_gpu_h', fits_b(hours=0.19))
assert fits_b(st=st_of(25)) is None and no(fits_b(st=st_of(24.9)), 'bounds', 'late_min', 'the author, the lock, the vote') \
    and no(fits_b(used=dict(zero10, min=5.1)), 'bounds', 'late_min'), ('the minutes of the round are held against late_min', fits_b(st=st_of(24.9)))
bare10 = {k: v for k, v in CFGB.items() if not k.endswith('_min')}
assert no(fits_b(st=st_of(20)), 'bounds', 'late_min', 'about 25.0 minutes') and fits_b(cfg=bare10, st=st_of(20)) is None, \
    ('the minutes count the author, the lock and the vote beside the frames (13 minutes): 25 do not fit into 20, the frames alone would', fits_b(st=st_of(20)))
L, run10 = late_at('fits_b', cfg=CFGB, REVISE=Switch())
(run10 / 'farm' / 'closed').unlink()
assert no(L._fits_b('S2', rowsb, planb, {}, st_of(30), zero10, 1.0, [], fxb), 'no reach', 'the farm is not closed')
print('kind (b), who is asked: nobody under a reader of the frames, past late_rounds, in solo mode, in a continued scene, for a shot without a version, an adopted shot, '
      'a shot with a finish of stage 5b-look or one locked again on reopened data, past late_gpu_h (the whole shot) or late_min (the author, the lock, the vote, the frames)')

# under what name, with what review, and who had read the frames (_plan_b)
L, run10 = late_at('plan_b', cfg=CFGB, REVISE=Switch())
two10 = rowsb + [(f(8, 'pop', 6, 12), 'it names 7 frames, more than a late round renders again (late_frames 1)')]
for name10, ro10 in (('pilot_motion', [str(run10 / 'farm' / 'out') + ':frames']), ('qc_scene', [str(run10 / 'farm' / 'out') + ':frames']),
                     ('qc_late1', [str(run10 / 'farm' / 'out') + ':frames']), ('S1fix', [str(run10 / 'set') + ':set']), ('views_S2', [])):
    (run10 / 'tasks' / (name10 + '.json')).write_text(json.dumps(dict(ro=ro10)))
j10 = L._plan_b(2, 'S2', two10, planb, st_of(30), zero10, fxb)
assert (j10['kind'], j10['state'], j10['shot'], j10['frames'], j10['base'], j10['check']) == ('b', 'planned', 'S2', list(range(2001, 2013)), 'S2fix', 'qc_late2'), j10
assert (j10['author'], j10['round']) == ('S2fix3', 3), ('one above every round the fix stage could have had (closure_rounds, 1 when it is not set: rounds 1 and 2)', j10['author'])
assert j10['findings'] == ['Q001', 'Q008'] and j10['ledger'] == [late.ledger_id(t) for t, _ in two10] and j10['row_before'] == fxb['shots']['S2'] and j10['group_before'] == planb['groups'][1], j10
assert all('- %s\n' % qcsort.sentence(t) in j10['review'] and why in j10['review'] for t, why in two10) and '(round 3)' in j10['review'], ('the review names every finding the check found, and what was tried', j10['review'])
assert j10['readers'] == ['pilot_motion'], ('the tasks that were handed the farm\'s frames to read are listed when the round is planned; the check itself and its rounds are not', j10['readers'])
assert json.loads((run10 / 'late' / 'r2' / 'round.json').read_text()) == j10
L4 = late.Late(dict(L.ns, CFG=dict(CFGB, closure_rounds=4)))
assert L4._plan_b(3, 'S2', two10, planb, st_of(30), zero10, fxb)['author'] == 'S2fix6', 'closure_rounds 4: the fix stage could have had rounds 1 to 5'
assert L._plan_b(4, 'S2', two10, planb, st_of(30), zero10, dict(shots=dict(S2=dict(version='S2fix5', fix_round=5))))['author'] == 'S2fix6', 'the shot\'s record says its fix round was 5'
(run10 / 'closure' / 'S2').mkdir(parents=True)
(run10 / 'closure' / 'S2' / 'round7.json').write_text('{}')
assert L._plan_b(5, 'S2', two10, planb, st_of(30), zero10, fxb)['author'] == 'S2fix8', 'the closure holds a round 7 of the shot'
for name10 in ('S2fix9', 'S2fix', 'S1fix12', 'lock_S2fix11'):
    (run10 / 's' / name10).mkdir(parents=True)
j10 = L._plan_b(6, 'S2', two10, planb, st_of(30), zero10, fxb)
assert j10['author'] == 'S2fix10' and not (run10 / 's' / j10['author']).exists(), ('a session S2fix9 exists: the author\'s session has a number no session of the shot has', j10['author'])
print('kind (b), the round as planned: the author\'s session has a number above every round the fix stage had or could have had (closure_rounds, the shot\'s record, the '
      'closure\'s rounds, the sessions that exist); the review names every finding; the tasks that read the farm\'s frames are listed')

# on which frames (_trial_b): the version the vote took must have the frames the farm rendered
L, run10 = late_at('trial_b', cfg=CFGB, REVISE=Switch(), take=None, picks=None, farm_inputs=lambda shots, view: {})
(run10 / 'hand' / 'contracts.json').write_text(json.dumps(dict(shots=[dict(id='S1'), dict(id='S2')])))
(run10 / 'late' / 'r2').mkdir(parents=True)
gb10 = dict(sid='S2', frames=12, length=12, pick=[1, 6, 12], version='S2fix')
jb10 = dict(k=2, kind='b', state='authored', shot='S2', frames=[2006], row_after=dict(version='S2fix3'), group_before=gb10)
real10 = ahead.groups_for
try:
    for other10 in (dict(frames=11), dict(length=11), dict(pick=[1, 6]), dict(pick=None), dict(sid='S3')):
        ahead.groups_for = lambda ns, shots, view, hashes, g=dict(gb10, version='S2fix3', **other10): [dict(sid='S1'), g]
        said10 = stops(lambda: L._trial_b(2, run10 / 'late' / 'r2', dict(jb10), planb, fxb), 'has other frames than the farm rendered', kind=RuntimeError)
        assert said10.startswith('late round 2: the new version of S2 ') and not (run10 / 'late' / 'r2' / 'round.json').exists() and not (run10 / 'late' / 'r2' / 'manifest.json').exists() \
            and (run10 / 'farm' / 'out' / '2006.png').is_file(), (other10, 'refused before anything is written or moved', said10)
    ahead.groups_for = lambda ns, shots, view, hashes: [dict(sid='S1'), dict(gb10, version='S2fix3', sha256='another file')]
    try:                                             # the same frames in another version: taken (what follows sets the frames aside; this made-up farm need not carry it through)
        L._trial_b(2, run10 / 'late' / 'r2', dict(jb10), planb, fxb)
    except Exception as e:
        assert 'other frames' not in str(e), e
    assert json.loads((run10 / 'late' / 'r2' / 'round.json').read_text())['group'] == dict(gb10, version='S2fix3', sha256='another file')
finally:
    ahead.groups_for = real10
print('kind (b), the frames: a version with other frames than the farm rendered (their number, the length, the picked frames, the shot) is refused before anything moves')

# the gate, with a closed round of kind (b): the farm's plan names the version the last round of the shot left
L, run10 = late_at('gate_b', cfg=CFGB, REVISE=Switch())
farm10, folder10 = run10 / 'farm', run10 / 'late' / 'r1'
old10, new10 = dict(sid='S2', frames=12, version='S2fix'), dict(sid='S2', frames=12, version='S2fix3')
names10 = lambda g: (farm10 / 'plan.json').write_text(json.dumps(dict(groups=[dict(sid='S1', frames=12, version='S1fix'), g])))
late.write_manifest(farm10, folder10, late.manifest(farm10, [2006]))
kept10 = [dict(part='out', name='2006.png', sha256=sha(farm10 / 'out' / '2006.png'))]
for verdict10, left10, other10 in ((late.KEPT, new10, old10), (late.BACK, old10, new10)):
    journal(run10, kind='b', shot='S2', state='closed', verdict=verdict10, kept=kept10, group=new10, group_before=old10)
    names10(left10)
    L.guard()
    L.recover()
    names10(other10)
    for fn10 in (L.guard, L.recover):
        said10 = stops(fn10, 'farm/plan.json does not name version %s for shot S2, which the round left' % left10['version'])
        assert said10.startswith('late round 1: '), said10
    (farm10 / 'plan.json').unlink()
    stops(L.guard, 'does not name version %s' % left10['version'])
print('gate, kind (b): after a keep the farm\'s plan must name the author\'s version, after a put back the earlier one; another version or no plan stops the scene before the film, by the round\'s name')
print('PASS')
