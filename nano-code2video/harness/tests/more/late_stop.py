# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The late round (late.py) stopped at each of its steps and started again, in a whole stand-in scene (_scene.py with
the stand-ins of _late_plug.py). After the second start every scene must be exactly one of two things, never a mix:

  KEPT       the farm holds the frame the round verified, the earlier one is in late/r1/before as the manifest
             lists it, and the stage's record is the one of the scene that was never stopped
  PUT BACK   the farm holds the earlier files byte for byte (the manifest), the new ones are in late/r1/trial, and
             the stage's record is the one of the scene that was never stopped

Stops (the scheduler is killed, SIGKILL):
  a round that will be kept:      after the manifest is on the disk and before the first rename; between the two
                                  renames that set the frame aside; after the farm was opened again and its chunk
                                  rendered; while the check of the new frames is out; after the decision to keep;
                                  after the keep, before the stage's record
  a round that will be put back:  while the check is out; after the decision; between the renames that bring the
                                  earlier frame back
No task is handed out twice: the journal of every stopped scene has the tasks of the scene that was never stopped.

The key taken away. Two scenes are stopped in a round (the frame set aside; the check of the new frames out) and
started again with every `late_*` key taken out of the config: the scheduler stops, names the open round and its
frames, cuts no film and fails on no missing file. Started once more with the keys, each ends as the scene that was
never stopped.

The stage run twice. Eight scenes of other shapes are stopped when the stage has written all it writes but its own
record (the round closed, the seat asked again, the picture cut, the ledger written) and started again: the stage
runs a second time, on a scene that holds everything its first pass left.
  t_seat     a keep; a finding a seat of stage 6b-qc had explained is recorded otherwise since and is asked again
             of a new seat, which reads it as planned (the scene's ledger closes)
  t_fault    the same, and the new seat reads a fault: the finding is left by that seat
  t_gone     a keep; the check after the round no longer lists what the seat had explained: `repair` by `late`
  t_changed  a keep of another finding's round; the finding that got none (bounds) is left, changed by the round
  t_clean    a keep whose check finds NOTHING AT ALL (an empty report, LATE_BARE); what the seat had explained is
             `repair` by `late` and nobody is asked. On the second pass the round is a closed round of an earlier
             start: its empty answer is still what the check finds on the frames as they stand, and nobody is asked
  t_crop     a keep; two open findings without a round whose spans hold the frame made again: their pictures are
             cut again
  t_nocrop   the same, and the check no longer lists one of the two: no picture of it is offered
  t_back     the same scene with a put back: nothing cut, nothing said
Each ends as the same scene never stopped: the stage's record row for row, the ledger's items with their histories,
the delivery's part of the stage and its lines, the tasks, and what the closure's seats at the scene's end were
sent. No picture is cut a second time, and no seat is asked a second time: the seat asked again has one attempt,
and what it was handed (the inputs of its session) are the first pass's files. The copies the stage keeps of them
under late/r1/seat are made again by qcact.seat() at every pass, as stage 6b-qc's are, byte for byte the same.
  t_other    t_seat, and on the second pass one of those copies comes out with other bytes (a plant): the scheduler
             stops on the changed question of a seat that was asked already (lib.QuestionChanged), with no record
             of the stage and no film; the first answer is not taken for another picture
A LIMIT OF THE STAND-IN: the reports of the check hold the other shot's two flashes in every scene but `t_clean`
(LATE_BARE: _late_plug.py), so only there does a check find nothing at all.

    python late_stop.py TREE        exit 0 = pass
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

root = Path(tempfile.mkdtemp(prefix='late_stop-'))
CONFIG = dict(qc_act='act', qc_wait_min=2, qc_again_min=1, late_rounds=1, late_gpu_h=1, late_min=10, late_wait_min=1, film_look='none', film_look_margin_gb=0)
if c2vtree.has('take.py', tree):
    CONFIG['take_from'] = 12


def scene(tag, *flags, **more):
    r = root / tag
    env = dict(os.environ, CASE='healthy', PLUG=str(here / '_late_plug.py'), CONFIG=json.dumps(CONFIG))
    for k in ('KILL', 'QCACT_LATE', 'QCACT_HELD', 'SIZE', 'LATE_PLAY', 'LATE_KILL', 'LATE_SPAN', 'LATE_FIX', 'LATE_WRITE', 'LATE_STEP', 'LATE_SEAT', 'LATE_STEP6', 'LATE_TWIN', 'LATE_TWO', 'LATE_LONG', 'LATE_COPY',
              'LATE_BARE', 'LATE_BACK'):
        env.pop(k, None)
    env.update(more)
    p = subprocess.run([sys.executable, '-Bu', str(here / '_scene.py'), str(tree), str(r), *flags], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=800)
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


def state(r):
    """What a scene left: the stage's record, the journal's tasks, and the frame's files in the farm, set aside and on trial."""
    files = {str(p.relative_to(r)): sha(p) for d in ('farm/out', 'late/r1/before', 'late/r1/trial') for p in sorted((r / d).rglob('2006.*')) if p.is_file()}
    return clean(lib.read_json(r / 'stage' / '6c-late.json'), r), sorted(p.stem for p in (r / 'tasks').glob('*.json')), files


def stopped(args):
    tag, play, kill = args
    first = scene(tag, LATE_PLAY=play, **kill)
    early = (first[0] / 'stage' / '6c-late.json').exists()      # read before the scene is started again: the stop came before the stage ended
    return first, scene(tag, LATE_PLAY=play), early


def lost_key(args):
    """Stopped in a round, started again without the keys, then with them."""
    tag, play, kill = args
    first = scene(tag, LATE_PLAY=play, **kill)
    r = first[0]
    j, cfg = lib.read_json(r / 'late' / 'r1' / 'round.json'), lib.read_json(r / 'config.json')
    (r / 'config.json').write_text(json.dumps({k: v for k, v in cfg.items() if not k.startswith('late_')}))        # (a run that is started again keeps the config it has)
    second = scene(tag, LATE_PLAY=play)
    seen = dict(state=j['state'], film=(r / 'stage' / '7-film.json').exists(), stage=(r / 'stage' / '6c-late.json').exists(), journal=lib.read_json(r / 'late' / 'r1' / 'round.json'),
                key=any(k.startswith('late_') for k in lib.read_json(r / 'config.json')), had=sorted(k for k in cfg if k.startswith('late_')))
    seen['waits'] = (r / 'blocked.json').exists()
    (r / 'config.json').write_text(json.dumps(cfg))
    return first, second, scene(tag, '--resume', LATE_PLAY=play), seen       # (the scene waits at its refusal: the operator puts the key back and says go on)


def whole(r):
    """All that the stage writes or causes, as a scene left it: its record, the ledger, the delivery's part of it and the delivery's lines, the tasks, the files of
    the seats asked again and of the pictures cut again, and what the closure's seats at the scene's end were sent."""
    dl = lib.read_json(r / 'film' / 'delivery.json') or {}
    files = {str(p.relative_to(r)): sha(p) for d in ('late/r1/seat', 'late/r1/crops') for p in sorted((r / d).rglob('*')) if p.is_file()}
    ends = {p.stem: clean({k: v for k, v in lib.read_json(p).items() if k in ('ids', 'pictures', 'verdicts')}, r) for p in sorted((r / 'closure' / 'end').glob('*.json'))}
    return dict(stage=clean(lib.read_json(r / 'stage' / '6c-late.json'), r), book=clean(lib.read_json(r / 'findings.json'), r), late=clean(dl.get('late'), r), lacks=clean(dl.get('lacks'), r),
                tasks=sorted(p.stem for p in (r / 'tasks').glob('*.json')), files=files, ends=ends, attempts={p.name: len(list(p.glob('attempt-*'))) for p in sorted((r / 's').glob('qcj_l*'))})


def differs(a, b, at=''):
    """Where two records differ first, in words (None: they are equal). a: of the scene run twice; b: of the scene never stopped."""
    if type(a) is not type(b):
        return '%s: %r | %r' % (at, a, b)
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                return '%s.%s: only in the scene %s: %r' % (at, k, 'run twice' if k in a else 'never stopped', a.get(k, b.get(k)))
            d = differs(a[k], b[k], '%s.%s' % (at, k))
            if d:
                return d
        return None
    if isinstance(a, list) and len(a) == len(b):
        return next((d for d in (differs(x, y, '%s[%d]' % (at, i)) for i, (x, y) in enumerate(zip(a, b))) if d), None)
    return None if a == b else '%s: %r | %r' % (at, a, b)


def made(r):
    """What must be the first pass's own after a second: the pictures cut again, and of each seat asked again what it was handed (the inputs of its session), its
    task's record and the file of its answer; each with its bytes and the time it was written."""
    ps = sorted((r / 'late' / 'r1' / 'crops').rglob('*')) + sorted((r / 's').glob('qcj_l*/inputs/*.png')) + sorted((r / 'tasks').glob('qcj_l*.json')) + sorted((r / 'q' / 'done').glob('qcj_l*.json'))
    return {str(p.relative_to(r)): [sha(p), p.stat().st_mtime_ns] for p in ps if p.is_file()}


def copies(r):
    return {p.name: sha(p) for p in sorted((r / 'late' / 'r1' / 'seat').glob('*.png'))}


def other(args):
    """Stopped after the stage's last write, and started again while one picture made for the seat asked again comes out as another picture (LATE_COPY)."""
    tag, config, play = args
    more = dict(play, CONFIG=json.dumps(dict(CONFIG, **config)))
    first = scene(tag, LATE_KILL='written', **more)
    seen = dict(book=lib.read_json(first[0] / 'findings.json'), files=made(first[0]), copies=copies(first[0]))
    return first, scene(tag, LATE_COPY='other', **more), seen


def twice(args):
    """The same scene never stopped, and stopped after the stage's last write and started again."""
    tag, config, play = args
    more = dict(play, CONFIG=json.dumps(dict(CONFIG, **config)))
    ref, first = scene(tag + '_ref', **more), scene(tag, LATE_KILL='written', **more)
    early = (first[0] / 'stage' / '6c-late.json').exists()
    seen = dict(book=lib.read_json(first[0] / 'findings.json'), files=made(first[0]))       # read before the scene is started again
    return ref, first, scene(tag, **more), early, seen


CROPS = dict(qc_judge=2, late_frames=1, closure='report')
TWICE = [('t_seat', dict(closure='report'), dict(LATE_PLAY='cured', LATE_STEP6='wide')), ('t_fault', dict(closure='report'), dict(LATE_PLAY='cured', LATE_STEP6='wide', LATE_SEAT='fault')),
         ('t_gone', {}, dict(LATE_PLAY='cured', LATE_STEP6='gone')), ('t_changed', {}, dict(LATE_PLAY='cured', LATE_TWO='wide')),
         ('t_clean', {}, dict(LATE_PLAY='cured', LATE_STEP='gone', LATE_BARE='1')),
         ('t_crop', CROPS, dict(LATE_PLAY='cured', LATE_LONG='1')), ('t_nocrop', CROPS, dict(LATE_PLAY='cured', LATE_LONG='gone')), ('t_back', CROPS, dict(LATE_PLAY='still', LATE_LONG='1'))]
NOKEY = [('n_aside', 'cured', dict(LATE_KILL='state:set aside')), ('n_check', 'still', dict(KILL='qc_late1'))]
STOPS = [('k_manifest', 'cured', dict(LATE_KILL='manifest')), ('k_aside', 'cured', dict(LATE_KILL='aside:2')), ('k_render', 'cured', dict(LATE_KILL='state:rendering')),
         ('k_check', 'cured', dict(KILL='qc_late1')), ('k_decided', 'cured', dict(LATE_KILL='state:decided:kept')), ('k_closed', 'cured', dict(LATE_KILL='state:closed')),
         ('b_check', 'still', dict(KILL='qc_late1')), ('b_decided', 'still', dict(LATE_KILL='state:decided:put back')), ('b_back', 'still', dict(LATE_KILL='back:2'))]
with ThreadPoolExecutor(6) as pool:
    ref = dict(zip(('cured', 'still'), pool.map(lambda play: scene('ref_' + play, LATE_PLAY=play), ('cured', 'still'))))
    lost = pool.map(lost_key, NOKEY)
    both = pool.map(twice, TWICE)
    plant = pool.submit(other, ('t_other', dict(closure='report'), dict(LATE_PLAY='cured', LATE_STEP6='wide')))
    runs = dict(zip([s[0] for s in STOPS], pool.map(stopped, STOPS)))
    both = dict(zip([s[0] for s in TWICE], both))
    lost = dict(zip([s[0] for s in NOKEY], lost))
want = {}
for play, (r, rc, out) in ref.items():
    assert rc == 0 and (r / 'stage' / '7-film.json').exists(), (play, rc, out[-3000:])
    want[play] = state(r)
    row, = lib.read_json(r / 'stage' / '6c-late.json')['rounds']
    assert row['verdict'] == ('kept' if play == 'cured' else 'put back'), row
def strip(p):
    return {k: v for k, v in lib.read_json(p).items() if k != 'at'}


def judge(tag, play):
    (r, rc1, out1), (_, rc2, out2), early = runs[tag]
    assert rc1 == -9 and 'KILL' in out1 and not early, (tag, rc1, early, out1[-2500:])
    assert rc2 == 0 and (r / 'stage' / '7-film.json').exists(), (tag, rc2, out2[-3000:])
    got = state(r)
    assert got[0] == want[play][0], (tag, 'the record of the stage is the one of the scene that was never stopped', got[0], want[play][0])
    assert got[1] == want[play][1], (tag, 'the same tasks, none twice', sorted(set(got[1]) ^ set(want[play][1])))
    assert sorted(got[2]) == sorted(want[play][2]), (tag, 'the same files in the farm, set aside and on trial', sorted(got[2]), sorted(want[play][2]))
    man = lib.read_json(r / 'late' / 'r1' / 'manifest.json')
    if play == 'cured':
        assert late.differences(r / 'late' / 'r1' / 'before', man, state=()) == [], (tag, 'the earlier frame is set aside as the manifest lists it')
        assert sha(r / 'farm' / 'out' / '2006.png') == sha(ref['cured'][0] / 'farm' / 'out' / '2006.png'), (tag, 'the farm holds the frame the round verified')
    else:
        # The frames and the closed farm are compared byte for byte. The look's record farm/look.json is compared without its time: the look's path of the
        # fake scene has no EXR to grade and writes that record again, with a new time, at every start of the scheduler (with or without a late round).
        assert late.differences(r / 'farm', man, state=('closed',)) == [], (tag, 'the farm holds the earlier files byte for byte', late.differences(r / 'farm', man))
        assert strip(r / 'farm' / 'look.json') == strip(r / 'late' / 'r1' / 'state' / 'look.json'), (tag, 'the look\'s record says what it said before the round')
        assert sha(r / 'late' / 'r1' / 'trial' / 'out' / '2006.png') == sha(ref['still'][0] / 'late' / 'r1' / 'trial' / 'out' / '2006.png'), tag
    line = [x for x in out1.splitlines() if x.startswith('KILL')][-1]
    print('%s: stopped (%s), started again: %s, as the scene that was never stopped' % (tag, line, 'kept' if play == 'cured' else 'put back, byte for byte'))


failed = []
for tag, play, kill in STOPS:                # every stop is judged, so that one failure does not hide the others
    try:
        judge(tag, play)
    except AssertionError as e:
        failed.append(tag)
        print('FAILED %s: %s' % (tag, str(e)[:3000]))
for tag, play, kill in NOKEY:
    try:
        (r, rc1, out1), (_, rc2, out2), (_, rc3, out3), seen = lost[tag]
        assert rc1 == -9 and 'KILL' in out1 and seen['state'] != 'closed' and 'late_rounds' in seen['had'], (tag, rc1, seen['state'], out1[-2500:])
        assert rc2 == 2 and seen['waits'] and not seen['film'] and not seen['stage'] and not seen['key'], (tag, rc2, seen, 'without the key: the scene waits; no film, no record of the stage')
        want_line = 'late round 1 (%s) is open and `late_rounds` is not set' % seen['state']
        assert want_line in out2 and '[2006]' in out2 and 'Put the key back' in out2, (tag, 'the open round is named', out2[-2500:])
        assert 'WAITING at stage' in out2 and 'FileNotFoundError' not in out2 and 'FAILED:' not in out2, (tag, 'a refusal, not a failure', out2[-2500:])
        assert seen['journal']['state'] == seen['state'], (tag, 'nothing of the round was touched without the key', seen['journal']['state'])
        assert rc3 == 0 and (r / 'stage' / '7-film.json').exists() and state(r) == want[play], (tag, rc3, 'with the key back: as the scene that was never stopped', out3[-2500:])
        print('%s: stopped in a round (%s), started without the late_* keys: stopped by name (rc %d), no film; with the keys back: %s' % (
            tag, seen['state'], rc2, 'kept' if play == 'cured' else 'put back, byte for byte'))
    except AssertionError as e:
        failed.append(tag)
        print('FAILED %s: %s' % (tag, str(e)[:3000]))
HOLDS = dict(t_seat=(1, 0), t_fault=(1, 0), t_gone=(1, 0), t_changed=(1, 0), t_clean=(0, 0), t_crop=(0, 2), t_nocrop=(0, 1), t_back=(0, 0))     # (seats asked again, pictures cut again) in each scene
for tag, config, play in TWICE:
    try:
        (ref, rc0, out0), (r, rc1, out1), (_, rc2, out2), early, seen = both[tag]
        assert rc0 == 0 and (ref / 'stage' / '7-film.json').exists(), (tag, rc0, out0[-3000:])
        assert rc1 == -9 and 'KILL after the stage wrote all but its record' in out1 and not early, (tag, rc1, early, out1[-2500:])
        words = [i['id'] for i in seen['book']['items'] if i.get('late') or any(str(h.get('by')) == 'late' or str(h.get('by')).startswith('qcj_l') for h in [i] + (i.get('history') or []))]
        assert words, (tag, 'the stop came after the first pass had written: its word is in the ledger', seen['book'])
        assert rc2 == 0 and (r / 'stage' / '7-film.json').exists(), (tag, rc2, out2[-3000:])
        got, want2 = whole(r), whole(ref)
        for k in want2:
            assert got[k] == want2[k], (tag, 'the stage run twice: %s is as in the scene that was never stopped' % k, differs(got[k], want2[k], k))
        assert made(r) == seen['files'], (tag, 'no picture is cut a second time and nothing is handed to a seat a second time: the files are the first pass\'s', made(r), seen['files'])
        assert all(n == 1 for n in got['attempts'].values()), (tag, 'a seat asked again has one attempt: its session is not started a second time', got['attempts'])
        cut = [f for f in got['files'] if '/crops/' in f]
        assert (len(got['attempts']), len(cut)) == HOLDS[tag] and len([f for f in seen['files'] if '/crops/' not in f]) == 5 * HOLDS[tag][0], \
            (tag, 'the scene holds what it is here for: seats asked again (three pictures handed, a task record and an answer each) and pictures cut again', got['attempts'], cut, sorted(seen['files']))
        rows = got['stage']['left']
        print('%s: stopped (KILL after the stage wrote all but its record; %d item(s) carried its word), the stage run a second time: round %s, %d row(s) left, %d item(s), %d seat(s) asked again (one attempt each), %d picture(s) '
              'cut again (none a second time), as the scene that was never stopped' % (tag, len(words), [x.get('verdict') for x in got['stage']['rounds']], len(rows), len(got['book']['items']), len(got['attempts']), len(cut)))
    except AssertionError as e:
        failed.append(tag)
        print('FAILED %s: %s' % (tag, str(e)[:3000]))
try:                                         # the plant: what the seat would be handed on the second pass has other bytes
    (r, rc1, out1), (_, rc2, out2), seen = plant.result()
    assert rc1 == -9 and 'KILL after the stage wrote all but its record' in out1 and len(seen['copies']) == 3, ('t_other', rc1, seen['copies'], out1[-2500:])
    now = copies(r)
    assert sorted(n for n in now if now[n] != seen['copies'].get(n)) == ['qcj_l1_S2_step_AT.png'] and sorted(now) == sorted(seen['copies']), ('t_other', 'the plant: one copy of the second pass has other bytes', now, seen['copies'])
    assert rc2 not in (0, -9) and 'QuestionChanged' in out2, ('t_other', 'the scheduler stops on the changed question of a seat that was asked already', rc2, out2[-2500:])
    assert not (r / 'stage' / '6c-late.json').exists() and not (r / 'stage' / '7-film.json').exists(), ('t_other', 'no record of the stage and no film')
    assert lib.read_json(r / 'findings.json') == seen['book'] and made(r) == seen['files'] and len(list((r / 's' / 'qcj_l1_S2_step').glob('attempt-*'))) == 1, \
        ('t_other', 'nobody answered for the other picture: the ledger, and the seat\'s inputs, record and answer are the first pass\'s, and the seat has one attempt')
    line = [x for x in out2.splitlines() if 'QuestionChanged' in x][-1]
    print('t_other: stopped after the stage wrote all but its record; on the second pass one picture for the seat asked again has other bytes: the scene stops (rc %d, %s), no film, '
          'the first answer is not taken for it' % (rc2, line.strip()[:160]))
except AssertionError as e:
    failed.append('t_other')
    print('FAILED t_other: %s' % str(e)[:3000])
assert not failed, failed
print('PASS')
