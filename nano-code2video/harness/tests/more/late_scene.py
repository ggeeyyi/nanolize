# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A whole stand-in scene (_scene.py) with `late_rounds`: what a round after the farm does with a finding of the
quality check that the one more render of stage 6b-qc could not take (the farm's pictures carry a film look).

The stand-ins are in _late_plug.py: the check of the farm's frames finds a flash at frame 6 of S2 that nothing plans;
the seat calls it a fault. Each scene below is the same scene with another answer of the farm's second pass and of
the check after it. This file reads only what a run leaves on disk.

  off        the key absent, and the key at 0: no stage 6c-late, no RUN/late, nothing in the delivery record or the
             log, the same tasks and stage records in both
  cured      another picture comes back and the same check no longer finds the flash: KEPT. The film is cut from the
             new frame, the earlier one is in late/r1/before with its manifest, the ledger says repaired. Stage
             6b-qc's line "left work undone: rendering again frames ..." no longer holds the frame the round made
             again and kept; the record of that stage stays as it was written
  same       the same picture comes back: PUT BACK, the check is not even asked; left as a fault of the scene
  still      another picture, the flash is still found: PUT BACK
  worse      another picture, the flash is gone, a pop that nothing plans is new on the frame: PUT BACK
  beside     another picture, the flash is gone, the check finds a pop that nothing plans on frame 7, the frame beside
             the one that was made again and itself not made again: PUT BACK (worse), and the stage record, the
             ledger and the delivery name the pop and where it lies
  other      the same with the pop in the other shot: PUT BACK (worse). No finding is passed over for its distance
  unread     the frame comes back as a file that is no picture: PUT BACK (unverified), the check is not asked
  written    a file is written over the frame after the round closed, once after a keep and once after a put back:
             the film is NOT cut, the scheduler stops and says which frame is not as the round left it
  badkey     late_rounds written as a word: the scheduler's start refuses the key, nothing is made
  lost       the check after the round ends without a report: PUT BACK (unverified)
  gone       the farm does not bring the frame back before the round's time ends: PUT BACK
  slow       the same with time left in the round (late_min 10) and late_render_min 0.4: the round stops waiting when
             that bound ends, not when the round's time ends: PUT BACK, said with the bound's name
  budget     the round does not fit the GPU hours it may use: NOT STARTED, the finding left with that reason
  base       no film look: stage 6b-qc renders the frame again itself and the same picture comes back; no late
             round is made for it
  picked     the flash is named from frame 6 to frame 12 and the farm rendered only frames 1, 6 and 12 of the shot:
             the round renders 2006 and 2012 again and no frame the farm never rendered; cured: KEPT
  lanes      the scene has a graphics lane on (`people`): NO round is made, the finding is left with that reason and
             the stage record and the delivery name the lane; the farm is not touched
  closure    `still` and `off` once more in a scene whose ledger closes (config closure): the finding that is left
             is counted ONCE in the scene's last line, by the closure's line, which carries the round's reason; the
             last line counts as many things as with the key absent
  no round   the scene whose ledger closes, with `late_frames` 0: the finding gets NO round. Its item in the ledger
             says what it says with the key absent (state, by, why, no more history) and carries the stage's word
             in a field of its own (`late`: state, reason); the closure's line is word for word the line with the
             key absent. The same field in the scenes `base` and `lanes`
  seats      what a seat of stage 6b-qc explained on copies of frames made before a round, after a KEEP. In the
             scene a seat read the step between frames 6 and 12 of S2 as planned, and that span holds frame 2006.
             cured: the check still lists the step, so the stage's own question is asked again of a new seat
             (qcj_l1_S2_step) on the frames as they stand, word for word the question of the first seat; it reads
             planned, the item is explained by the new seat and the first seat's word is in its history. The record
             names the first seat, the three frames it was shown (2001, 2012, 2012) and the finding. picked: the
             first seat was shown frame 2012 itself, which the round made again. seat_bound: the seats of the
             run are used up (qc_judge 3): nobody is asked, left with that cause. After every put back, and with
             the key absent: no new seat, the item as the first seat left it
  wrong      the picture that comes back is wrong AT the frame made again. The first check also finds a step at
             frame 6 of S2, the strongest of its kind, so the first seat was shown frame 2006 itself; the check
             after the round finds that step at the same frame with six times its measure and in another place.
             It was found before, so it is not new and the round is KEPT; the round's check row names it under
             `changed` with both records. Both steps of the first seat are asked again of a new seat, which is
             shown the new frame 2006. closed_cured (the ledger closes): the new seat reads planned; both are
             explained by it. seat_fault (the ledger closes): it reads a fault; the round stays KEPT, the flash
             is repaired, both steps are left by the new seat and each is counted once, by the closure's line.
             seat_silent: the new seat does not answer in its time: both left, "explained on the earlier
             picture", a line each. seat_gone: the check after the round no longer lists the step at 6: repaired
             by `late`, with the words that it was no target of the round; the step from 6 to 12 is asked again
  clean      the check after a KEPT round finds NOTHING AT ALL (an empty report: LATE_BARE keeps the other shot's two
             flashes out of every report, and the check after the round lists neither the flash nor the step). An
             empty report is an answer: what the same check finds on the frames as they stand is nothing. The step a
             seat of stage 6b-qc had explained is not found by it: repaired by `late` on that check, and no seat is
             asked. clean_ref: the same scene with the other shot's two flashes in every report: the same end.
             clean_fault: the scene of `clean` in which a seat that were asked again would read the step as a fault
             (LATE_SEAT=fault): the same end, because nobody is asked
  twin       the flash is found twice at the same frames and the round is put back: two findings are left, the
             second under the name the ledger gives it (..._2)
  two_same, two_changed   a second finding in the other shot takes the one round (late_rounds 1) and is cured; the
             flash of S2 gets none and is left (bounds). The check after the kept round finds the flash as it was
             (two_same: left, not verified, as ever), or with another measure in another place (two_changed: the
             round's check row names it under `changed` with both records; the finding stays left, and its row, its
             ledger item and its line in the delivery say that a kept round changed it). In both, the seat of stage
             6b-qc that was SHOWN the frame made again (1012) is named and its finding is asked again
  crop_again, crop_gone, crop_back, crop_absent   two findings from frame 6 to 12 of S2 that no seat was asked about
             (qc_judge 2) and that get no round (late_frames 1) stay open; the flash's round makes frame 2006 of
             their spans again. Kept: their rows say what the check after the round read; where it finds the finding
             again the picture of its place is cut again from the frames as they stand (the earlier file untouched,
             both named in the item's field `late.crop`, `pictures` names the new one); where it no longer lists it
             (crop_gone) no picture is offered and the field says so. The stage settles neither: the closure's END
             seat (triage_S2_end) is asked about both in every one of the four scenes, and by the closure's own
             record of its question it is sent the new picture where one was cut, no picture of the place where
             none is offered, and the earlier picture with the key absent and after a put back (crop_back: nothing
             is cut and nothing said). What became of an item is the closure's: with the new picture the item ends
             as it ends with the key absent, word for word; without a picture of the place it is left by the
             closure, in the closure's words (the stand-in seat gives no single answer for a finding whose first
             picture is the reel's: kit/fake.py reads the line "F1.jpg is frame 9 ..." as a second F1)
  said_ledger, said_ledger_absent   the round is put back and the closure's end seat DISMISSES one of the two findings
             that got no round (the stand-in seat reads "no fault" in its words): the stage's row of it in the
             delivery reads `said: ledger` with the ledger's state and who gave it, it gets no line of its own, and
             the closure's line and the last line count what they count with the key absent
  lanes_closed, lanes_closed_absent   the lane scene with a ledger that closes, with the key and without: no round,
             the item is the item without the key with the stage's word beside it, and the last line counts the same
In every scene that puts back, the farm holds the earlier files byte for byte (the manifest), and the new ones are
in late/r1/trial; the finding's own row says left, and not verified unless the check was read on the round's frames;
stage 6b-qc's line of work left undone reads as with the key absent.
A LIMIT OF THE STAND-IN: the reports of the check hold the other shot's two flashes in every scene but `clean` and
`clean_fault` (LATE_BARE: _late_plug.py), so only in those two does a check find nothing at all.

    python late_scene.py TREE        exit 0 = pass
"""
import hashlib
import json
import os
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
import deliver  # noqa: E402

root = Path(tempfile.mkdtemp(prefix='late_scene-'))
LOOK = dict(film_look='none', film_look_margin_gb=0)
CONFIG = dict(qc_act='act', qc_wait_min=2, qc_again_min=1, late_rounds=1, late_gpu_h=1, late_min=10, late_wait_min=1)
if c2vtree.has('take.py', tree):
    CONFIG['take_from'] = 12
ITEM, STEP, STEP6 = 'qc:S2:farm_flash_6-6', 'qc:S2:farm_step_6-12', 'qc:S2:farm_step_6-6'


def scene(tag, config, **more):
    r = root / tag
    env = dict(os.environ, CASE='healthy', PLUG=str(here / '_late_plug.py'), CONFIG=json.dumps(config))
    for k in ('KILL', 'QCACT_LATE', 'QCACT_HELD', 'SIZE', 'LATE_PLAY', 'LATE_KILL', 'LATE_SPAN', 'LATE_FIX', 'LATE_WRITE', 'LATE_STEP', 'LATE_SEAT', 'LATE_STEP6', 'LATE_TWIN', 'LATE_TWO', 'LATE_LONG',
              'LATE_BARE', 'LATE_BACK'):
        env.pop(k, None)
    env.update(more)
    p = subprocess.run([sys.executable, '-Bu', str(here / '_scene.py'), str(tree), str(r)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=800)
    return r, p.returncode, p.stdout


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def book(r):
    return {i['id']: i for i in (lib.read_json(r / 'findings.json') or {}).get('items') or []}


def count(r):
    """How many things the scene's last line counts (deliver.last: one for every sentence under `lacks`)."""
    return len(deliver.lines(r / 'film')[0])


def facts(r):
    stages = sorted(p.stem for p in (r / 'stage').glob('*.json'))
    tasks = sorted(p.stem for p in (r / 'tasks').glob('*.json'))
    return stages, tasks, lib.read_json(r / 'stage' / '6c-late.json'), lib.read_json(r / 'film' / 'delivery.json') or {}


PLAYS = dict(
    absent=({k: v for k, v in dict(CONFIG, **LOOK).items() if not k.startswith('late_')}, {}),
    zero=(dict(CONFIG, late_rounds=0, **LOOK), {}),
    cured=(dict(CONFIG, **LOOK), dict(LATE_PLAY='cured')),
    same=(dict(CONFIG, **LOOK), dict(LATE_PLAY='same')),
    still=(dict(CONFIG, **LOOK), dict(LATE_PLAY='still')),
    worse=(dict(CONFIG, **LOOK), dict(LATE_PLAY='worse')),
    lost=(dict(CONFIG, **LOOK), dict(LATE_PLAY='cured', QCACT_LATE='qc_late1')),
    gone=(dict(CONFIG, late_min=1.6, **LOOK), dict(LATE_PLAY='gone')),
    slow=(dict(CONFIG, late_render_min=0.4, **LOOK), dict(LATE_PLAY='gone')),
    budget=(dict(CONFIG, late_gpu_h=0.000001, **LOOK), dict(LATE_PLAY='cured')),
    base=(dict(CONFIG), dict(LATE_PLAY='cured')),
    picked=(dict(CONFIG, **LOOK), dict(LATE_PLAY='cured', LATE_SPAN='6-12')),
    beside=(dict(CONFIG, **LOOK), dict(LATE_PLAY='beside')),
    other=(dict(CONFIG, **LOOK), dict(LATE_PLAY='other')),
    unread=(dict(CONFIG, **LOOK), dict(LATE_PLAY='unread')),
    written_kept=(dict(CONFIG, **LOOK), dict(LATE_PLAY='cured', LATE_WRITE='1')),
    written_back=(dict(CONFIG, **LOOK), dict(LATE_PLAY='still', LATE_WRITE='1')),
    badkey=(dict(CONFIG, late_rounds='two', **LOOK), dict(LATE_PLAY='cured')),
    lanes=(dict(CONFIG, people=True, **LOOK), dict(LATE_PLAY='cured')),
    closed_absent=({k: v for k, v in dict(CONFIG, closure='report', **LOOK).items() if not k.startswith('late_')}, {}),
    closed_still=(dict(CONFIG, closure='report', **LOOK), dict(LATE_PLAY='still')),
    closed_none=(dict(CONFIG, closure='report', late_frames=0, **LOOK), {}),
    closed_cured=(dict(CONFIG, closure='report', **LOOK), dict(LATE_PLAY='cured', LATE_STEP6='wide')),
    seat_fault=(dict(CONFIG, closure='report', **LOOK), dict(LATE_PLAY='cured', LATE_STEP6='wide', LATE_SEAT='fault')),
    seat_silent=(dict(CONFIG, judge_min=1, **LOOK), dict(LATE_PLAY='cured', LATE_STEP6='wide', QCACT_HELD='qcj_l1_S2_step')),
    seat_bound=(dict(CONFIG, qc_judge=3, **LOOK), dict(LATE_PLAY='cured')),
    seat_gone=(dict(CONFIG, **LOOK), dict(LATE_PLAY='cured', LATE_STEP6='gone')),
    clean_ref=(dict(CONFIG, **LOOK), dict(LATE_PLAY='cured', LATE_STEP='gone')),
    clean=(dict(CONFIG, **LOOK), dict(LATE_PLAY='cured', LATE_STEP='gone', LATE_BARE='1')),
    clean_fault=(dict(CONFIG, **LOOK), dict(LATE_PLAY='cured', LATE_STEP='gone', LATE_BARE='1', LATE_SEAT='fault')),
    twin=(dict(CONFIG, **LOOK), dict(LATE_PLAY='still', LATE_TWIN='1')),
    two_same=(dict(CONFIG, **LOOK), dict(LATE_PLAY='cured', LATE_TWO='same')),
    two_changed=(dict(CONFIG, **LOOK), dict(LATE_PLAY='cured', LATE_TWO='wide')),
    lanes_closed=(dict(CONFIG, people=True, closure='report', **LOOK), dict(LATE_PLAY='cured')),
    lanes_closed_absent=({k: v for k, v in dict(CONFIG, people=True, closure='report', **LOOK).items() if not k.startswith('late_')}, {}),
    crop_again=(dict(CONFIG, qc_judge=2, late_frames=1, closure='report', **LOOK), dict(LATE_PLAY='cured', LATE_LONG='1')),
    crop_gone=(dict(CONFIG, qc_judge=2, late_frames=1, closure='report', **LOOK), dict(LATE_PLAY='cured', LATE_LONG='gone')),
    crop_back=(dict(CONFIG, qc_judge=2, late_frames=1, closure='report', **LOOK), dict(LATE_PLAY='still', LATE_LONG='1')),
    crop_absent=({k: v for k, v in dict(CONFIG, qc_judge=2, closure='report', **LOOK).items() if not k.startswith('late_')}, dict(LATE_LONG='1')),
    said_ledger=(dict(CONFIG, qc_judge=2, late_frames=1, closure='report', **LOOK), dict(LATE_PLAY='still', LATE_LONG='clear')),
    said_ledger_absent=({k: v for k, v in dict(CONFIG, qc_judge=2, closure='report', **LOOK).items() if not k.startswith('late_')}, dict(LATE_LONG='clear')))
STOPS = ('written_kept', 'written_back', 'badkey')               # scenes the scheduler must stop in: no film
with ThreadPoolExecutor(6) as pool:
    RES = dict(zip(PLAYS, pool.map(lambda kv: scene(kv[0], kv[1][0], **kv[1][1]), PLAYS.items())))
for tag, (r, rc, out) in RES.items():
    assert (rc == 0 and (r / 'stage' / '7-film.json').exists()) != (tag in STOPS), (tag, rc, out[-3000:])
    print('scene %s: %s' % (tag, json.dumps(lib.read_json(r / 'stage' / '6c-late.json'), sort_keys=True)[:1200]))

# ---------------------------------------------------------------- off
(r0, _, out0), (r1, _, out1) = RES['absent'], RES['zero']
for r, out in ((r0, out0), (r1, out1)):
    stages, tasks, rec, dl = facts(r)
    assert '6c-late' not in stages and rec is None and not (r / 'late').exists() and 'late' not in dl and not any(k.startswith('late') for k in dl.get('lacks') or {}), (stages, dl)
    assert 'late round' not in out and '6c-late' not in out and not any(t.startswith(('qc_late', 'qcj_l')) for t in tasks), 'no line and no task of the late round'
    assert (book(r)[STEP]['state'], book(r)[STEP]['by']) == ('explained', 'qcj_f_S2_step') and 'history' not in book(r)[STEP], book(r)[STEP]
assert 'late_rounds' not in lib.read_json(r0 / 'config.json') and lib.read_json(r1 / 'config.json')['late_rounds'] == 0
assert facts(r0)[:2] == facts(r1)[:2], 'the same stages and tasks with the key absent and at 0'
assert {p.name: sorted(lib.read_json(p)) for p in (r0 / 'stage').glob('*.json')} == {p.name: sorted(lib.read_json(p)) for p in (r1 / 'stage').glob('*.json')}
assert book(r0)[ITEM]['state'] == 'left' and 'no round of fixing follows the farm' in book(r0)[ITEM]['why'], book(r0)[ITEM]
q0 = lib.read_json(r0 / 'stage' / '6b-qc.json')
assert q0['again']['exchanged'] == [] and all('film_look' in str(x) for x in q0['left']), ('the one more render of 6b-qc is refused under a film look', q0.get('again'), q0['left'])
first = {n: sha(r0 / 'farm' / 'out' / n) for n in ('2006.png', '2006.json')}
print('off: no stage, no folder, no line; the finding is left: %s' % book(r0)[ITEM]['why'][:90])

# ---------------------------------------------------------------- cured: kept
r, _, out = RES['cured']
stages, tasks, rec, dl = facts(r)
q, film = lib.read_json(r / 'stage' / '6b-qc.json'), lib.read_json(r / 'stage' / '7-film.json')
assert q['_end'] <= rec['_start'] and rec['_end'] <= film['_start'], 'the round is made after the check is read and before the film is cut'
row, = rec['rounds']
assert (row['verdict'], row['class'], row['frames'], row['check'], row['state']) == ('kept', 'cured', [2006], 'qc_late1', 'closed'), row
assert rec['left'] == [] and rec['budget']['used']['rounds'] == 1 and row['files'] == 2 and row['bytes'] > 0, rec
man = lib.read_json(r / 'late' / 'r1' / 'manifest.json')
assert {x['name']: x['sha256'] for x in man['files']} == first and sorted(man['state']) == ['closed', 'look.json'], man
assert {n: sha(r / 'late' / 'r1' / 'before' / 'out' / n) for n in first} == first, 'the earlier frame is kept, byte for byte'
assert sha(r / 'farm' / 'out' / '2006.png') != first['2006.png'] and not (r / 'late' / 'r1' / 'trial').exists(), 'the farm holds the new frame'
seq = list((r / 'film' / 'seq').glob('*.png'))
assert not seq or any(os.path.realpath(p) == os.path.realpath(r / 'farm' / 'out' / '2006.png') for p in seq), 'the film is cut from the new frame'
assert (r / 'farm' / 'closed').read_text() == (r / 'late' / 'r1' / 'state' / 'closed').read_text(), 'the farm is closed as it was'
it = book(r)[ITEM]
assert it['state'] == 'repair' and it['by'] == 'late' and 'qc_late1' in it['why'], it
assert dl['late']['rounds'][0]['verdict'] == 'kept' and [k for k in dl['lacks'] if k.startswith('late:')] == ['late:read_earlier'], ('no finding is left; what the keep did not judge is said', dl)
note = lib.read_json(r / 'qc' / 'scene.json')
assert note['task'] == 'qc_late1' and note['late_rounds']['rounds'][0]['verdict'] == 'kept', note
moves = [json.loads(x) for x in (r / 'late' / 'r1' / 'moves.jsonl').read_text().splitlines()]
assert [(m['what'], m['name']) for m in moves] == [('aside', '2006.png'), ('aside', '2006.json')], moves
assert 'qc_late1' in tasks and lib.read_json(r / 'tasks' / 'qc_late1.json')['ngpu'] == 0
# what the keep's evidence does not hold is named in the three records: the tasks that read the earlier frame
early = row['read_earlier']
assert 'pilot_motion' in early and not any(t.startswith('qc_') for t in early), ('the measure of motion read the earlier frame; the check itself was made again', early)
assert all(any(str(x).split(':')[0].startswith(str(r / 'farm')) for x in lib.read_json(r / 'tasks' / (t + '.json')).get('ro') or []) for t in early), early
assert {k: rec['read_earlier'][k] for k in ('rounds', 'frames', 'tasks')} == dict(rounds=[1], frames=[2006], tasks=early), rec.get('read_earlier')
assert all(t in it['why'] for t in early) and 'not made again' in it['why'], it
assert dl['late']['read_earlier']['tasks'] == early and dl['lacks']['late:read_earlier']['class'] == 'unverified' and all(t in json.dumps(dl['lacks']['late:read_earlier']) for t in early), dl['lacks']
assert 'anywhere' in row['reason'], row['reason']
# work stage 6b-qc left undone ("rendering again frames [..]", refused under the film look) is no open work for the frame the round made again and kept
undone0 = [x for x in q0['left'] if late.again_frames(x)]
assert q['left'] == q0['left'] and undone0 and all(2006 in late.again_frames(x) for x in undone0), ('stage 6b-qc\'s record is as with the key absent', q['left'])
rest = sorted(set().union(*[set(late.again_frames(x)) for x in undone0]) - {2006})
assert [(x['frames'], x['rounds'], x['what']) for x in rec['answered']['rows']] == [([2006], [1], x['what']) for x in undone0], rec.get('answered')
assert dl['late']['answered'] == rec['answered']['rows'] and note['late_rounds']['answered'] == rec['answered']['rows'], dl['late']
said0, said = facts(r0)[3]['lacks']['qc'], dl['lacks'].get('qc')
assert '2006' in said0['what'], said0
if rest:
    assert said['what'] == 'the check of the frames left work undone: %s%s' % (late.AGAIN_LEFT, rest) and 'frames [2006] were made again by late round 1 and kept' in said['why'], said
else:
    assert said is None and note['act']['left'] == [], ('the line goes with its only row', said)
assert dl['late']['left'] == [] and count(r) == count(r0) - (0 if rest else 1) + 1, ('the last line: the work the round did is not counted, what it did not judge is', count(r), count(r0))
# the seat of stage 6b-qc that read the step from 6 to 12 as planned was handed copies made before the round, and that span holds the frame the round made again
seat, = rec['read_earlier']['seats']
assert (seat['seat'], seat['shown'], seat['saw']) == ('qcj_f_S2_step', [2001, 2012, 2012], []), ('the three frames the first seat was shown, by the rule the seat itself uses', seat)
x, = seat['findings']
assert (x['id'], x['frames'], x['found'], x['state'], x['by'], x['verdict'], x['asked']) == (STEP, [2006], True, 'explained', 'qcj_l1_S2_step', 'planned', 'qcj_l1_S2_step'), x
assert rec['read_earlier']['asked_again'] == dict(check='qc_late1', limits='the command of qc_scene', asked=1, planned=1, fault=0, cannot_tell=0, no_answer=0, not_asked=[]), rec['read_earlier']
assert dl['late']['read_earlier']['seats'] == rec['read_earlier']['seats'], 'the delivery names the seat too'
its = book(r)[STEP]
assert (its['state'], its['by']) == ('explained', 'qcj_l1_S2_step') and [(h['state'], h['by']) for h in its['history']] == [('explained', 'qcj_f_S2_step')], ('explained by the new seat; the first seat\'s word is kept', its)
assert (r / 's' / 'qcj_l1_S2_step' / 'PROMPT.md').read_text() == (r / 's' / 'qcj_f_S2_step' / 'PROMPT.md').read_text(), 'the stage\'s own question, word for word: no word of the earlier answer'
for label, k in zip(('BEFORE', 'AT', 'AFTER'), seat['shown']):
    old, new = r / 'qcact' / 'farm' / 'seat' / ('qcj_f_S2_step_%s.png' % label), r / 'late' / 'r1' / 'seat' / ('qcj_l1_S2_step_%s.png' % label)
    assert sha(old) == sha(r0 / 'qcact' / 'farm' / 'seat' / old.name), ('the first seat\'s copies stay as they were', label)
    assert sha(new) == sha(old), ('frames 2001 and 2012 were not made again: the new seat\'s copies are the same pictures', label)
assert sorted(t for t in tasks if t.startswith('qcj_')) == ['qcj_f_S1_flash', 'qcj_f_S2_flash', 'qcj_f_S2_step', 'qcj_l1_S2_step'], tasks
assert book(r)['qc:S1:farm_flash_12-12']['by'] == 'qcj_f_S1_flash' and 'history' not in book(r)['qc:S1:farm_flash_12-12'], 'a seat that rests on no frame made again is not asked again'
print('cured: kept; frame 2006 is the new picture, the earlier one is in late/r1/before (%d files, %d bytes); ledger: %s' % (row['files'], row['bytes'], it['state']))

# ---------------------------------------------------------------- put back, each for its reason
WHY = dict(same=('same picture', 'the same picture'), still=('still', 'still finds it'), worse=('worse', 'pop'), lost=('unverified', 'did not come'),
           gone=('bounds', 'had not come back'), slow=('bounds', 'had not come back'), beside=('worse', 'pop'), other=('worse', 'pop'),
           unread=('unverified', 'could not be compared'))
PLACE = dict(worse='on a frame that was made again', beside='beside one that was made again', other='in another shot')
for tag, (klass, word) in WHY.items():
    r, _, out = RES[tag]
    stages, tasks, rec, dl = facts(r)
    row, = rec['rounds']
    assert (row['verdict'], row['class'], row['state']) == ('put back', klass, 'closed') and word in row['reason'], (tag, row)
    man = lib.read_json(r / 'late' / 'r1' / 'manifest.json')
    assert late.differences(r / 'farm', man) == [] and {n: sha(r / 'farm' / 'out' / n) for n in first} == first, (tag, 'the farm holds the earlier frame byte for byte')
    assert not list((r / 'late' / 'r1' / 'before').rglob('*.png')), (tag, 'nothing is left set aside')
    left, = rec['left']
    assert left['id'] == ITEM and left['class'] == klass and word in left['why'], (tag, left)
    assert (tag in ('gone', 'slow')) != (r / 'late' / 'r1' / 'trial' / 'out' / '2006.png').exists(), (tag, 'the new frame is kept as evidence')
    assert ('qc_late1' in tasks) == (tag in ('still', 'worse', 'lost', 'beside', 'other')), (tag, 'the check is asked only of another picture')
    assert 'read_earlier' not in row and 'read_earlier' not in rec and 'late:read_earlier' not in dl['lacks'], (tag, 'only a keep says what it did not judge')
    assert (book(r)[STEP]['state'], book(r)[STEP]['by']) == ('explained', 'qcj_f_S2_step') and 'history' not in book(r)[STEP] and not any(t.startswith('qcj_l') for t in tasks) \
        and not (r / 'late' / 'r1' / 'seat').exists(), (tag, 'the frames are the earlier ones again: the first seat\'s explanation stands and nobody is asked', book(r)[STEP])
    if tag in PLACE:                                 # a new finding is said with its place, wherever it lies: stage record, ledger, delivery
        said = (row['reason'], left['why'], book(r)[ITEM]['why'], json.dumps(dl['lacks']['late:' + ITEM]))
        assert all(PLACE[tag] in x and 'pop' in x for x in said), (tag, said)
    it = book(r)[ITEM]
    assert it['state'] == 'left' and it['by'] == 'late' and word in it['why'], (tag, it)
    line = dl['lacks']['late:' + ITEM]
    assert line['class'] == klass and dl['late']['rounds'][0]['verdict'] == 'put back', (tag, dl)
    # the finding's own state, apart from what ended the round: left, and not verified unless the check was read on the round's frames
    judged = tag in ('still', 'worse', 'beside', 'other')
    assert (left['state'], left['judged'], line['state'], line['judged']) == ('left', judged, 'left', judged) and dl['late']['left'] == [dict(left, said='late:' + ITEM)], (tag, left, line)
    assert ('left, not verified' in left['finding']) != judged and left['finding'] in it['why'] and left['finding'] in line['why'] and ('is left, not verified' in line['what']) != judged, (tag, left)
    assert 'answered' not in rec and dl['lacks']['qc'] == facts(r0)[3]['lacks']['qc'], (tag, 'the frames that go out were not rendered again: stage 6b-qc\'s line stands as it was', dl['lacks']['qc'])
    assert count(r) == count(r0) + 1, (tag, 'the finding is counted once', count(r), count(r0))
    assert lib.read_json(r / 'qc' / 'scene.json')['task'] == 'qc_scene', (tag, 'the scene\'s note is of the check of the frames that are in the film')
    print('%s: put back (%s); the farm is byte for byte as before; left: %s' % (tag, klass, left['why'][:100]))

# ---------------------------------------------------------------- the wait for the frames has its own bound
js, jg = (lib.read_json(RES[t][0] / 'late' / 'r1' / 'round.json') for t in ('slow', 'gone'))
rec = lib.read_json(RES['slow'][0] / 'stage' / '6c-late.json')
assert js['render_until'] < js['deadline'] - 300 and rec['_end'] - rec['_start'] < 300, ('the round stopped waiting when late_render_min ended, with time of its own left', js, rec['_start'], rec['_end'])
assert jg['render_until'] == jg['deadline'], ('with less time left than late_render_min the round\'s own time is the bound', jg)
assert 'late_render_min' in rec['rounds'][0]['reason'] and 'late_render_min' in book(RES['slow'][0])[ITEM]['why'], 'the bound is named where the finding is left'
print('slow: the round waited %.0f s for the frame (late_render_min 0.4) of the %.0f s it had; put back, said with the bound' % (js['render_until'] - js['began'], js['deadline'] - js['began']))

# ---------------------------------------------------------------- the film is not cut from frames that are not what a round left
for tag, verdict in (('written_kept', 'kept'), ('written_back', 'put back')):
    r, rc, out = RES[tag]
    j = lib.read_json(r / 'late' / 'r1' / 'round.json')
    assert (j['state'], j['verdict']) == ('closed', verdict), (tag, j)
    assert rc != 0 and not (r / 'stage' / '7-film.json').exists(), (tag, rc, 'no film')
    assert 'the farm\'s frames are not as the round left them' in out and '2006.png' in out, (tag, out[-1500:])
    waits = lib.read_json(r / 'blocked.json') or {}
    assert any('redo.py' in w and '--from 6-farm' in w for w in waits.get('resume') or []), \
        (tag, 'the scene waits after the farm, and the ways on name the way back to the farm (stage 6c-late is one of the farm\'s stages)', waits)
    print('%s: the scene waits at stage %s; its ways on name redo.py --from 6-farm' % (tag, waits.get('stage')))
    print('%s: the round was %s, a file was written over frame 2006 after it closed: the scheduler stopped before the film' % (tag, verdict))
r, rc, out = RES['badkey']
assert rc != 0 and 'late_rounds must be' in out and not (r / 'late').exists() and not (r / 'stage' / '6-farm.json').exists(), (rc, out[-1500:])
print('badkey: the scheduler\'s start refused late_rounds "two"; nothing was made')

# ---------------------------------------------------------------- the budget, and what stage 6b-qc did itself
r, _, out = RES['budget']
stages, tasks, rec, dl = facts(r)
assert rec['rounds'] == [] and not (r / 'late').exists() and 'qc_late1' not in tasks, rec
left, = rec['left']
assert left['class'] == 'bounds' and 'late_gpu_h' in left['why'] and book(r)[ITEM]['state'] == 'left' and dl['lacks']['late:' + ITEM]['class'] == 'bounds', left
assert (left['state'], left['judged']) == ('left', False) and 'left, not verified' in book(r)[ITEM]['why'] and 'is left, not verified' in dl['lacks']['late:' + ITEM]['what'], left
assert {n: sha(r / 'farm' / 'out' / n) for n in first} == first
print('budget: no round;', left['why'])
r, _, out = RES['base']
stages, tasks, rec, dl = facts(r)
q = lib.read_json(r / 'stage' / '6b-qc.json')
assert q['again']['exchanged'] == [1012] and rec['rounds'] == [] and not (r / 'late').exists(), (q['again'], rec)
left, = rec['left']
assert left['id'] == ITEM and left['class'] == 'same picture' and 'stage 6b-qc rendered it again' in left['why'], left
it = book(r)[ITEM]                                   # no round: the ledger keeps what became of it, and the stage's word is beside it
assert it['by'] != 'late' and it['late'] == dict(state='left', reason='%s; the finding: %s' % (left['why'], left['finding'])) and 'ledger' not in rec, it
print('base: stage 6b-qc rendered 2006 again itself and the same picture came back; no late round;', left['why'][:80])

# ---------------------------------------------------------------- a finding that names frames the farm never rendered
r, _, out = RES['picked']
stages, tasks, rec, dl = facts(r)
row, = rec['rounds']
assert (row['verdict'], row['class'], row['frames'], row['state']) == ('kept', 'cured', [2006, 2012], 'closed'), row
assert sorted(p.name for p in (r / 'farm' / 'out').glob('2*.png')) == ['2001.png', '2006.png', '2012.png'], 'no frame is made that the farm\'s plan does not hold'
man = lib.read_json(r / 'late' / 'r1' / 'manifest.json')
assert sorted(x['name'] for x in man['files']) == ['2006.json', '2006.png', '2012.json', '2012.png'] and not any('error' in x for x in row['same'].values()), (man, row['same'])
assert all(sha(r / 'late' / 'r1' / 'before' / 'out' / x['name']) == x['sha256'] for x in man['files']), 'the earlier frames are kept, byte for byte'
it = book(r)['qc:S2:farm_flash_6-12']
assert it['state'] == 'repair' and it['by'] == 'late' and rec['left'] == [], (it, rec['left'])
seat, = rec['read_earlier']['seats']                 # here the first seat was SHOWN a frame the round made again (2012): asked again on the new picture
assert (seat['seat'], seat['shown'], seat['saw'], [(x['id'], x['frames'], x['by']) for x in seat['findings']]) == ('qcj_f_S2_step', [2001, 2012, 2012], [2012], [(STEP, [2006, 2012], 'qcj_l1_S2_step')]), seat
old, new = r / 'qcact' / 'farm' / 'seat' / 'qcj_f_S2_step_AT.png', r / 'late' / 'r1' / 'seat' / 'qcj_l1_S2_step_AT.png'
assert sha(old) == sha(r0 / 'qcact' / 'farm' / 'seat' / old.name) and sha(new) != sha(old), 'the new seat is shown the frame as it stands; the first seat\'s copy is kept as it was'
print('picked: the flash named from 6 to 12; the round rendered %s again and nothing between them; kept' % row['frames'])

# ---------------------------------------------------------------- a scene with a graphics lane: no round
r, _, out = RES['lanes']
stages, tasks, rec, dl = facts(r)
assert rec['rounds'] == [] and not (r / 'late').exists() and 'qc_late1' not in tasks and rec['lanes'] == ['people'] and dl['late']['lanes'] == ['people'], rec
left, = rec['left']
said = 'graphics lanes are on in this scene (people)'
assert left['id'] == ITEM and (left['class'], left['state'], left['judged']) == ('no reach', 'left', False) and said in left['why'], left
assert said in dl['lacks']['late:' + ITEM]['why'] and {n: sha(r / 'farm' / 'out' / n) for n in first} == first, ('said in the delivery; the farm is as it was', dl['lacks'])
it = book(r)[ITEM]
assert (it['state'], it['by'], it['why']) == tuple(book(r0)[ITEM][k] for k in ('state', 'by', 'why')) and said in it['late']['reason'] and it['late']['state'] == 'left', ('said in the ledger', it)
print('lanes: a graphics lane is on (people): no round; %s' % left['why'][:110])

# ---------------------------------------------------------------- a scene whose ledger closes: a finding that is left is counted once
(ra, _, outa), (rs, _, outs) = RES['closed_absent'], RES['closed_still']
dla, (stages, tasks, rec, dl) = facts(ra)[3], facts(rs)
row, = rec['rounds']
left, = rec['left']
assert (row['verdict'], row['class']) == ('put back', 'still') and left['id'] == ITEM, row
assert book(ra)[ITEM]['state'] == 'left' and 'closure' in dla['lacks'] and 'closure' in dl['lacks'], ('the closure\'s line counts what the ledger holds as left, with and without the key', sorted(dl['lacks']))
assert not any(k.startswith('late:') for k in dl['lacks']) and dl['late']['left'] == [dict(left, said='closure')], ('no second line for it', sorted(dl['lacks']))
it = book(rs)[ITEM]                                  # the ledger's item is what the closure's line is made of: it carries the round's reason and the finding's own state
assert it['state'] == 'left' and it['by'] == 'late' and 'late round 1' in it['why'] and left['finding'] in it['why'], it
n = lambda d: int(d['lacks']['closure']['what'].split()[0])
assert n(dl) == n(dla) and sorted(dl['lacks']) == sorted(dla['lacks']) and count(rs) == count(ra) > 0, ('the last line counts what it counts with the key absent', sorted(dl['lacks']), sorted(dla['lacks']))
print('closure: the finding the round left is in the ledger with the round\'s reason and is counted by the closure\'s line, and by no other; the last line counts %d things '
      'with the key and without' % count(rs))

# ---------------------------------------------------------------- a finding that got no round, in a scene whose ledger closes: what became of it stays, word for word
rn, _, outn = RES['closed_none']
stages, tasks, rec, dl = facts(rn)
left, = rec['left']
assert rec['rounds'] == [] and not (rn / 'late').exists() and (left['id'], left['class'], left['judged']) == (ITEM, 'no reach', False) and 'late_frames 0' in left['why'], rec
it, ita = book(rn)[ITEM], book(ra)[ITEM]
OWN = ('state', 'by', 'why', 'source', 'shot', 'frames', 'text', 'level', 'version')
assert {k: it.get(k) for k in OWN} == {k: ita.get(k) for k in OWN} and len(it.get('history') or []) == len(ita.get('history') or []), ('the item is the item with the key absent', it, ita)
assert it['late'] == dict(state='left', reason='%s; the finding: %s' % (left['why'], left['finding'])) and 'late' not in ita and 'ledger' not in rec, ('and the stage\'s word is beside it', it)
assert {k: dl['lacks']['closure'][k] for k in ('what', 'why')} == {k: dla['lacks']['closure'][k] for k in ('what', 'why')}, ('the closure\'s line is the line with the key absent, word for word', dl['lacks']['closure'])
assert sorted(dl['lacks']) == sorted(dla['lacks']) and dl['late']['left'] == [dict(left, said='closure')] and count(rn) == count(ra), ('counted once, by the closure\'s line', sorted(dl['lacks']))
print('no round: the ledger says of the finding what it says with the key absent (%s, by %s) and carries the stage\'s word in `late`: %s' % (it['state'], it['by'], it['late']['reason'][:90]))

# ---------------------------------------------------------------- what a seat of stage 6b-qc explained on the earlier picture, after a keep
n0 = lambda d: n(d) if 'closure' in d['lacks'] else 0       # noqa: E731
rcu = RES['cured'][0]
r, _, out = RES['seat_bound']                        # the run's seats are used up (qc_judge 3, all asked by stage 6b-qc): nobody is asked, and that is said
stages, tasks, rec, dl = facts(r)
row, = rec['rounds']
left, = rec['left']
assert (row['verdict'], row['class']) == ('kept', 'cured') and book(r)[ITEM]['state'] == 'repair', row
assert (left['id'], left['class'], left['state'], left['judged']) == (STEP, 'earlier picture', 'left', False) and left['why'].startswith(late.EARLIER + ': ') \
    and 'the bound qc_judge (3) was reached' in left['why'], left
x, = rec['read_earlier']['seats'][0]['findings']
assert (x['verdict'], x['not_asked'], x['state'], x['by']) == ('not asked', 'qc_judge', 'left', 'late') and not any(t.startswith('qcj_l') for t in tasks), (x, tasks)
its, line = book(r)[STEP], dl['lacks']['late:' + STEP]
assert (its['state'], its['by'], its['why']) == ('left', 'late', '%s; the finding: %s' % (left['why'], left['finding'])) and its['history'][0]['by'] == 'qcj_f_S2_step', its
assert line['class'] == 'earlier picture' and 'is left, not verified' in line['what'] and dl['late']['left'] == [dict(left, said='late:' + STEP)] and count(r) == count(rcu) + 1, line
print('seat_bound: kept; nobody is asked again (the seats of the run are used up): %s' % left['why'][:170])

# the picture that comes back is wrong at the frame made again: the step at frame 6, which the first seat was shown, is recorded six times as large and elsewhere
rc_, _, _ = RES['closed_cured']
stages, tasks, rec, dlc = facts(rc_)
row, = rec['rounds']
ch, = row['checks'][-1]['changed']
assert (row['verdict'], row['class'], row['checks'][-1]['new']) == ('kept', 'cured', []) and 'records differently' in row['reason'], ('found before: not new; kept', row)
assert (ch['kind'], ch['shot'], ch['frames'], ch['place']) == ('step', 'S2', [6, 6], 'on a frame that was made again') and [b['measure'] for b in ch['before']] == [dict(z=17.0)] \
    and ch['after'] == dict(measure=dict(z=90.0), where=[.6, .1, .9, .5]) and ch['before'][0]['where'] != ch['after']['where'], ('the check\'s row names the change with both records', ch)
assert dlc['late']['rounds'][0]['checks'][-1]['changed'] == [ch], 'and so does the delivery'
seat, = rec['read_earlier']['seats']
assert (seat['seat'], seat['shown'], seat['saw']) == ('qcj_f_S2_step', [2001, 2006, 2012], [2006]), ('the first seat was shown the frame the round made again', seat)
want6 = [dict(round=1, made_again=[2006], before=ch['before'], after=ch['after'], place=ch['place'])]
assert ch['ledger'] == STEP6 and [(x['id'], x['frames'], x['found'], x.get('changed'), x['state'], x['by']) for x in seat['findings']] == [
    (STEP, [2006], True, None, 'explained', 'qcj_l1_S2_step'), (STEP6, [2006], True, want6, 'explained', 'qcj_l1_S2_step')], ('the seat\'s row holds both records, the round and its frames', seat['findings'])
for i in (STEP, STEP6):
    its = book(rc_)[i]
    assert (its['state'], its['by']) == ('explained', 'qcj_l1_S2_step') and [(h['state'], h['by']) for h in its['history']] == [('explained', 'qcj_f_S2_step')], (i, its)
old, new = rc_ / 'qcact' / 'farm' / 'seat' / 'qcj_f_S2_step_AT.png', rc_ / 'late' / 'r1' / 'seat' / 'qcj_l1_S2_step_AT.png'
WIDE = 'the keeper stands in another place in this one frame'      # (what the stand-in check says of the step as it finds it after the round)
assert sha(new) != sha(old) and WIDE in (rc_ / 's' / 'qcj_l1_S2_step' / 'PROMPT.md').read_text() and WIDE not in (rc_ / 's' / 'qcj_f_S2_step' / 'PROMPT.md').read_text(), \
    'the new seat is shown the frame as it stands and the finding as the check records it now'
assert 'qcj_f_' not in (rc_ / 's' / 'qcj_l1_S2_step' / 'PROMPT.md').read_text() and book(rc_)[STEP6]['history'][0]['why'] not in (rc_ / 's' / 'qcj_l1_S2_step' / 'PROMPT.md').read_text(), \
    'the new seat is not told the earlier seat or its answer'
assert not any(k.startswith('late:qc') for k in dlc['lacks']), sorted(dlc['lacks'])
print('wrong, read as planned: kept; the step at 6 is named as changed (z %s -> %s); both steps of the first seat are explained by %s on the frames as they stand'
      % (ch['before'][0]['measure']['z'], ch['after']['measure']['z'], book(rc_)[STEP6]['by']))
r, _, out = RES['seat_fault']                        # the new seat reads a fault: the round stays kept, both steps are left by the new seat, each counted once
stages, tasks, rec, dl = facts(r)
row, = rec['rounds']
assert (row['verdict'], row['class']) == ('kept', 'cured') and book(r)[ITEM]['state'] == 'repair' and sha(r / 'farm' / 'out' / '2006.png') != first['2006.png'], ('kept stays kept', row)
assert [(x['id'], x['class'], x['state'], x['judged']) for x in rec['left']] == [(STEP, 'fault', 'left', True), (STEP6, 'fault', 'left', True)], rec['left']
for left in rec['left']:
    its = book(r)[left['id']]
    assert 'the light jumps' in left['why'] and 'The round is kept' in left['why'] and 'not its target' in left['why'], left
    assert (its['state'], its['by'], its['why']) == ('left', 'qcj_l1_S2_step', '%s; the finding: %s' % (left['why'], left['finding'])) and its['history'][0]['by'] == 'qcj_f_S2_step', its
assert 'closure' in dl['lacks'] and not any(k.startswith('late:qc') for k in dl['lacks']) and dl['late']['left'] == [dict(x, said='closure') for x in rec['left']], ('no second line for them', sorted(dl['lacks']))
assert 'changed' not in rec['left'][0] and rec['left'][1]['changed'] == want6 and 'does not record this finding as the check before it did' in rec['left'][1]['why'] \
    and 'does not record this finding' in book(r)[STEP6]['why'] and dl['late']['left'][1]['changed'] == want6, ('the record, the ledger and the delivery say that the kept round changed it', rec['left'][1])
assert n(dl) == n0(dlc) + 2 and count(r) == count(rc_) + (0 if 'closure' in dlc['lacks'] else 1), ('each counted once: by the closure\'s line', n(dl), n0(dlc), count(r), count(rc_))
print('wrong, read as a fault: kept; both steps are left by %s and counted once each by the closure\'s line (%d findings; %d when the new seat reads planned)' % (its['by'], n(dl), n0(dlc)))
r, _, out = RES['seat_silent']                       # the new seat does not answer within its time
stages, tasks, rec, dl = facts(r)
row, = rec['rounds']
assert (row['verdict'], row['class']) == ('kept', 'cured') and book(r)[ITEM]['state'] == 'repair' and 'qcj_l1_S2_step' in tasks, row
assert [(x['id'], x['class'], x['state'], x['judged']) for x in rec['left']] == [(STEP, 'earlier picture', 'left', False), (STEP6, 'earlier picture', 'left', False)], rec['left']
for left, x in zip(rec['left'], rec['read_earlier']['seats'][0]['findings']):
    its, line = book(r)[left['id']], dl['lacks']['late:' + left['id']]
    assert left['why'].startswith(late.EARLIER + ': ') and 'gave no answer within its time' in left['why'] and (x['verdict'], x['state'], x['by']) == ('no answer', 'left', 'late'), (left, x)
    assert (its['state'], its['by'], its['why']) == ('left', 'late', '%s; the finding: %s' % (left['why'], left['finding'])) and its['history'][0]['by'] == 'qcj_f_S2_step', its
    assert line['class'] == 'earlier picture' and 'is left, not verified' in line['what'] and ('changed by a kept late round' in line['what']) == (left['id'] == STEP6) == ('changed' in line), line
assert dl['late']['left'] == [dict(x, said='late:' + x['id']) for x in rec['left']], dl['late']['left']
print('wrong, no answer: kept; both steps are left: %s' % rec['left'][1]['why'][:170])
r, _, out = RES['seat_gone']                         # the check after the round no longer lists the step at frame 6; the step from 6 to 12 is still listed and is asked again
stages, tasks, rec, dl = facts(r)
x12, x6 = rec['read_earlier']['seats'][0]['findings']
its = book(r)[STEP6]
assert rec['left'] == [] and (x6['id'], x6['found'], x6['state'], x6['by'], x6['verdict']) == (STEP6, False, 'repair', 'late', 'gone'), (rec['left'], x6)
assert (its['state'], its['by']) == ('repair', 'late') and all(t in its['why'] for t in ('no longer finds it', 'qc_late1', 'the limits of qc_scene', 'NOT a finding the round was made for', 'qcj_f_S2_step')), its
assert its['version'] == book(r)[STEP]['version'] == its['history'][0].get('version', its['version']) and 'qcj_l1_S2_step' not in its['why'], ('the item names the check made again and the version it read; no seat was asked of it', its)
assert (x12['id'], x12['found'], x12['state'], x12['by']) == (STEP, True, 'explained', 'qcj_l1_S2_step') and book(r)[STEP]['by'] == 'qcj_l1_S2_step' and 'qcj_l1_S2_step' in tasks, x12
assert rec['rounds'][0]['checks'][-1]['changed'] == [] and not any(k.startswith('late:qc') for k in dl['lacks']), sorted(dl['lacks'])
print('wrong, no longer found: kept; %s by %s: %s' % (its['state'], its['by'], its['why'][:170]))

# ---------------------------------------------------------------- a kept round whose check finds nothing at all: an empty report is an answer
ends = {}
for tag, others in (('clean_ref', 2), ('clean', 0), ('clean_fault', 0)):
    r, _, out = RES[tag]
    stages, tasks, rec, dl = facts(r)
    row, = rec['rounds']
    after = lib.read_json(r / 'late' / 'r1' / 'round.json')['after']      # what the check after the round listed, as the round's journal holds it
    assert (row['verdict'], row['class'], row['frames']) == ('kept', 'cured', [2006]) and [f.get('shot') for f in after] == ['S1'] * others, \
        (tag, 'kept; the check after the round lists the other shot\'s two flashes, or nothing at all', row, after)
    assert sorted(t for t in tasks if t.startswith('qcj_')) == (['qcj_f_S1_flash'] if others else []) + ['qcj_f_S2_flash', 'qcj_f_S2_step'], \
        (tag, 'the step no longer listed is put to NO new seat: the check\'s empty answer is not the list of the check before the round', tasks)
    seat, = rec['read_earlier']['seats']
    x, = seat['findings']
    assert (seat['seat'], x['id'], x['found'], x['state'], x['by'], x['verdict']) == ('qcj_f_S2_step', STEP, False, 'repair', 'late', 'gone') and 'asked' not in x, (tag, x)
    its = book(r)[STEP]
    assert (its['state'], its['by']) == ('repair', 'late') and all(t in its['why'] for t in ('no longer finds it', 'qc_late1')) and its['history'][0]['by'] == 'qcj_f_S2_step' \
        and 'qcj_l' not in its['why'], (tag, 'repaired on the check made again, which does not list it; the first seat\'s word is in the history', its)
    assert rec['left'] == [] and book(r)[ITEM]['state'] == 'repair' and not (r / 'late' / 'r1' / 'seat').exists() and 'asked' not in rec['read_earlier']['asked_again'], \
        (tag, 'nothing is left and nobody was asked', rec['left'], rec['read_earlier']['asked_again'])
    ends[tag] = (row['verdict'], row['class'], {k: x[k] for k in ('found', 'state', 'by', 'verdict')}, its['state'], its['by'], book(r)[ITEM]['state'], book(r)[ITEM]['by'])
    print('%s: kept; the check after the round lists %d finding(s); the step the first seat had explained: %s by %s (%s), no seat asked' % (tag, len(after), its['state'], its['by'], x['verdict']))
assert ends['clean'] == ends['clean_ref'] == ends['clean_fault'], ('what the stage closes does not hang on whether another shot has a finding, nor on what a seat that is not asked would say', ends)

# ---------------------------------------------------------------- two findings of one kind at the same frames, both left
r, _, out = RES['twin']
stages, tasks, rec, dl = facts(r)
row, = rec['rounds']
assert (row['verdict'], row['class']) == ('put back', 'still') and len(row['findings']) == 2, row
assert [(x['id'], x['class'], x['judged']) for x in rec['left']] == [(ITEM, 'still', True), (ITEM + '_2', 'still', True)], ('two findings, two names: the second as the ledger names it', rec['left'])
assert all((book(r)[i]['state'], book(r)[i]['by']) == ('left', 'late') for i in (ITEM, ITEM + '_2')) and sorted(k for k in dl['lacks'] if k.startswith('late:qc')) == ['late:' + ITEM, 'late:' + ITEM + '_2'], sorted(dl['lacks'])
assert [x['said'] for x in dl['late']['left']] == ['late:' + ITEM, 'late:' + ITEM + '_2'], dl['late']['left']
print('twin: put back; two findings of one kind at the same frames are left under two names: %s' % [x['id'] for x in rec['left']])

# ---------------------------------------------------------------- a finding that is left and that a kept round changed
S1F = 'qc:S1:farm_flash_12-12'
for tag, wide in (('two_same', False), ('two_changed', True)):
    r, _, out = RES[tag]
    stages, tasks, rec, dl = facts(r)
    row, = rec['rounds']
    assert (row['verdict'], row['class'], row['frames']) == ('kept', 'cured', [1012]), row
    left, = rec['left']
    line, it, chk = dl['lacks']['late:' + ITEM], book(r)[ITEM], row['checks'][-1]
    assert (left['id'], left['class'], left['state']) == (ITEM, 'bounds', 'left') and 'late_rounds' in left['why'] and (it['state'], it['by'], line['class']) == ('left', 'late', 'bounds'), (left, it)
    if not wide:
        assert chk['changed'] == [] and 'changed' not in left and 'changed' not in line and left['judged'] is False and 'changed by' not in line['what'] and 'Changed by' not in it['why'], (tag, chk, left)
    else:
        c, = chk['changed']
        assert (c['ledger'], c['kind'], c['shot'], c['frames'], c['place'], c['verdict']) == (ITEM, 'flash', 'S2', [6, 6], 'in another shot', 'unexplained'), c
        assert c['before'][0]['measure']['z'] == 13 and c['after'] == dict(measure=dict(z=55.0), where=[.1, .6, .4, .9]) and chk['new'] == [] and 'records differently now' in row['reason'], (c, row['reason'])
        assert left['changed'] == [dict(round=1, made_again=[1012], before=c['before'], after=c['after'], place=c['place'])], ('both records, the round and the frames it made again', left)
        assert left['judged'] is True and left['finding'] == late.CHANGED and 'Changed by a kept round: late round 1, which was kept, made frames [1012] again' in left['why'], left
        assert 'is left, changed by a kept late round: ' in line['what'] and line['changed'] == left['changed'] and dl['late']['left'][0]['changed'] == left['changed'], ('the delivery says it', line)
        assert 'Changed by a kept round' in it['why'] and late.CHANGED in it['why'], ('and so does the ledger', it)
    seat, = rec['read_earlier']['seats']                 # the seat of S1's flashes was shown frame 1012 itself, the frame the round made again
    x, = seat['findings']
    assert (seat['seat'], seat['shown'], seat['saw']) == ('qcj_f_S1_flash', [1006, 1012, 1012], [1012]) and (x['id'], x['frames'], x['state'], x['by']) == (S1F, [1012], 'explained', 'qcj_l1_S1_flash'), seat
    assert (book(r)[S1F]['by'], book(r)[S1F]['history'][-1]['by']) == ('qcj_l1_S1_flash', 'qcj_f_S1_flash') and 'qcj_l1_S1_flash' in tasks, book(r)[S1F]
    assert sha(r / 'late' / 'r1' / 'seat' / 'qcj_l1_S1_flash_AT.png') == sha(r / 'farm' / 'out' / '1012.png') != sha(r / 'late' / 'r1' / 'before' / 'out' / '1012.png'), 'the new seat is shown the frame as it stands'
    print('%s: kept (the pop of S1); the flash of S2 is left (%s)%s; %s is asked again about what it was shown' % (tag, left['class'], ', changed by the kept round' if wide else '', x['by']))

# ---------------------------------------------------------------- a finding without a round whose picture was cut before a kept round made a frame of its span again
POP, END = 'qc:S2:farm_pop_6-12', 'triage_S2_end'


def sent(run):
    """What the closure's end seat of S2 was sent, by the closure's own record of its question (closure/end/S2.json):
    ({finding id: the files that are its own pictures there}, the moment the question was written)."""
    st = lib.read_json(run / 'closure' / 'end' / 'S2.json')
    own = lambda key, name: name.split('.')[0].rstrip('abcdefghijklmnopqrstuvwxyz') == key
    assert st['name'] == END and sorted(st['ids'].values()) == sorted((STEP, POP)), st
    return {i: [f for f, name in st['pictures'] if own(key, name)] for key, i in st['ids'].items()}, st['at']


cut = lambda files: [f for f in files if Path(f).parent.name == 'crops']     # (a seat also gets the shot's own pictures, and the reel's frame near the finding)
rn_ = RES['crop_absent'][0]
ia, (sa, _) = book(rn_), sent(rn_)
assert all(len(ia[i]['pictures']) == 1 and (ia[i]['state'], ia[i]['by']) == ('left', END) and 'late' not in ia[i] and cut(sa[i]) == ia[i]['pictures'] for i in (STEP, POP)), \
    ('with the key absent the closure\'s end seat is asked about both, with the picture stage 6b-qc cut', ia[STEP], ia[POP], sa)
for tag, found in (('crop_again', True), ('crop_gone', False)):
    r = RES[tag][0]
    stages, tasks, rec, dl = facts(r)
    row, = rec['rounds']
    began = lib.read_json(r / 'late' / 'r1' / 'round.json')['began']
    assert (row['verdict'], row['class'], row['frames']) == ('kept', 'cured', [2006]) and book(r)[ITEM]['state'] == 'repair', row
    step, pop = rec['left']
    assert [(x['id'], x['class'], x['state']) for x in rec['left']] == [(STEP, 'no reach', 'left'), (POP, 'no reach', 'left')] and all('late_frames 1' in x['why'] for x in rec['left']), rec['left']
    assert step['read'] == dict(round=1, frames=[2006], found=True) and pop['read'] == dict(round=1, frames=[2006], found=found), ('what the check after the round read of each', rec['left'])
    assert (step['judged'], step['finding']) == (True, late.READ[True] % (1, [2006])) and (pop['judged'], pop['finding']) == (found, late.READ[found] % (1, [2006])), rec['left']
    assert late.NOT_JUDGED not in json.dumps(rec['left']) + json.dumps(dl['late']), 'the sentence "not made again on other frames" is not said where a frame of the span was made again'
    calls = lib.read_json(r / 'warm' / 'late_crops.json') or []      # (the stand-ins write down what the stage handed the function that cuts the pictures again)
    assert [(c['left'], c['mine']) for c in calls] == [([STEP, POP], [ITEM])], \
        (tag, 'the stage hands the two findings it leaves and names the one it settles itself: the flash, which had the round', calls)
    s, asked = sent(r)
    assert asked > began, 'the closure\'s end seat is asked after the round'
    for i, x, there in ((STEP, step, True), (POP, pop, found)):
        it, crop = book(r)[i], book(r)[i]['late']['crop']
        assert it['state'] == 'left' and it['by'] in (END, 'closure') and it['at'] > asked, ('the closure settled it at the scene\'s end, by its seat or itself: the stage wrote the field and the pictures', it)
        if there:
            assert {k: it.get(k) for k in OWN} == {k: ia[i].get(k) for k in OWN}, ('what became of the item is the closure\'s, word for word as with the key absent', it, ia[i])
        assert it['late']['read'] == x['read'] and it['late']['reason'] == '%s; the finding: %s' % (x['why'], x['finding']) and x['crop'] == crop and crop['round'] == 1, it['late']
        old, = crop['earlier']
        assert Path(old).parent == r / 'qcact' / 'farm' / 'crops' and Path(old).stat().st_mtime < began, ('the earlier picture is where it was, as it was', old)
        if there:
            assert it['pictures'] == [crop['now']] and Path(crop['now']).parent == r / 'late' / 'r1' / 'crops' and Path(crop['now']).stat().st_mtime > began \
                and crop['offered'] == 'the picture cut after late round 1, from the frames as they stand', (i, it['pictures'], crop)
            assert cut(s[i]) == [crop['now']], ('the end seat was sent the picture made after the round, and not the earlier one', i, s[i])
        else:
            assert it['pictures'] == [] and crop['now'] is None and crop['offered'].startswith('none: a seat that is asked about this item is shown the pictures of the shot alone') \
                and 'no longer lists the finding' in crop['offered'] and not list((r / 'late' / 'r1' / 'crops').glob('Q008*')), (i, it['pictures'], crop)
            assert cut(s[i]) == [], ('the end seat was sent no picture of the place: what the field says it was shown is what it was shown', i, s[i])
    if found:                                        # the pop's picture is of frame 2006, which is another picture now; the step's is of frame 2012, which is the file it was
        assert sha(book(r)[POP]['pictures'][0]) != sha(book(r)[POP]['late']['crop']['earlier'][0]), 'the new picture shows the frame as it stands'
    assert [x['said'] for x in dl['late']['left']] == ['closure', 'closure'] and dl['late']['left'][1]['crop'] == pop['crop'] and not any(k.startswith('late:qc') for k in dl['lacks']), dl['late']['left']
    assert n(dl) == 2 and n(facts(rn_)[3]) == 3, ('the closure\'s line counts the two that are left; with the key absent the flash too', n(dl))
    print('%s: kept; the pop from 6 to 12 got no round: %s; picture offered: %s' % (tag, pop['finding'][:110], book(r)[POP]['late']['crop']['offered'][:60]))
r = RES['crop_back'][0]
stages, tasks, rec, dl = facts(r)
assert rec['rounds'][0]['verdict'] == 'put back' and [x['id'] for x in rec['left']] == [STEP, POP, ITEM] and not (r / 'late' / 'r1' / 'crops').exists(), rec['left']
assert not (r / 'warm' / 'late_crops.json').exists(), 'after a put back the function that cuts the pictures again is not called'
sb, _ = sent(r)
for x in rec['left'][:2]:
    it = book(r)[x['id']]
    assert it['by'] == END and cut(sb[x['id']]) == it['pictures'], ('the end seat was sent the picture of the frames that stand: the earlier ones', sb)
    assert 'read' not in x and 'crop' not in x and x['finding'] == late.NOT_JUDGED and x['judged'] is False, ('after a put back the frames are those stage 6b-qc read: the sentence is true', x)
    assert it['late'] == dict(state='left', reason='%s; the finding: %s' % (x['why'], x['finding'])) and len(it['pictures']) == 1 and Path(it['pictures'][0]).parent == r / 'qcact' / 'farm' / 'crops', it
print('crop_back: put back; nothing is cut and nothing is said of the pictures')

# ---------------------------------------------------------------- a finding this stage left that the closure's end dismisses: `said: ledger`, no line of its own
r, ra = RES['said_ledger'][0], RES['said_ledger_absent'][0]
stages, tasks, rec, dl = facts(r)
dla = facts(ra)[3]
assert rec['rounds'][0]['verdict'] == 'put back' and sorted(x['id'] for x in rec['left']) == sorted((STEP, POP, ITEM)) and all(x['state'] == 'left' for x in rec['left']), rec['left']
it, ita = book(r)[POP], book(ra)[POP]
assert (it['state'], it['by']) == (ita['state'], ita['by']) == ('dismissed', END) and it['why'] == ita['why'] and it['late']['state'] == 'left' and 'late' not in ita, \
    ('the closure\'s end seat dismissed it, with the key and without; the stage\'s word stays beside what became of it', it, ita)
rows = {x['id']: x for x in dl['late']['left']}
assert (rows[POP]['said'], rows[POP]['ledger'], rows[POP]['state']) == ('ledger', dict(state='dismissed', by=END), 'left') and all(rows[i]['said'] == 'closure' and 'ledger' not in rows[i] for i in (STEP, ITEM)), \
    ('`said` is true of the ledger: the one the closure\'s end settled otherwise is not said to be under the closure\'s line', dl['late']['left'])
assert not any(k.startswith('late:qc') for k in dl['lacks']) and sorted(dl['lacks']) == sorted(dla['lacks']) and n(dl) == n(dla) == 2 and count(r) == count(ra) > 0, \
    ('no line of its own: the closure\'s line and the last line count what they count with the key absent', sorted(dl['lacks']), sorted(dla['lacks']), n(dl), n(dla))
print('said_ledger: put back; the pop this stage left is dismissed by %s: said: ledger, no line of its own; the closure\'s line counts %d and the last line %d things, with the key and without'
      % (END, n(dl), count(r)))

# ---------------------------------------------------------------- the lane scene with a ledger that closes
(rl, _, outl), (rla, _, outla) = RES['lanes_closed'], RES['lanes_closed_absent']
dla, (stages, tasks, rec, dl) = facts(rla)[3], facts(rl)
left, = rec['left']
assert rec['rounds'] == [] and not (rl / 'late').exists() and 'qc_late1' not in tasks and rec['lanes'] == ['people'] and dl['late']['lanes'] == ['people'], rec
assert (left['id'], left['class'], left['state'], left['judged']) == (ITEM, 'no reach', 'left', False) and said in left['why'], left
it, ita = book(rl)[ITEM], book(rla)[ITEM]
assert {k: it.get(k) for k in OWN} == {k: ita.get(k) for k in OWN} and it['late'] == dict(state='left', reason='%s; the finding: %s' % (left['why'], left['finding'])) and 'late' not in ita, (it, ita)
assert sorted(dl['lacks']) == sorted(dla['lacks']) and 'closure' in dl['lacks'] and dl['late']['left'] == [dict(left, said='closure')] and count(rl) == count(rla) > 0, sorted(dl['lacks'])
assert {k: dl['lacks']['closure'][k] for k in ('what', 'why')} == {k: dla['lacks']['closure'][k] for k in ('what', 'why')} and {n: sha(rl / 'farm' / 'out' / n) for n in first} == first
print('lanes, with a ledger that closes: no round; the item is the item without the key with the stage\'s word beside it; the last line counts %d things with the key and without' % count(rl))
print('PASS')
