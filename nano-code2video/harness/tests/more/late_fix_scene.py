# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A whole stand-in scene (_scene.py) with `late_rounds` and `late_fix`: a finding of the farm's frames that one more
render cannot cure goes to the shot's author after the farm, and the author's version is kept only on evidence.

The stand-ins are in _late_plug.py. The check of the farm's frames finds a flash at frame 6 of S2 that nothing plans.
Under a film look, round 1 renders frame 2006 again and the same picture comes back (LATE_PLAY=same): the render is
not the cause. With `late_fix`, round 2 asks the author of S2 by the fix stage's own round (closure.Closure.again:
the session S2fix<n> on the delivered version, the lock, the rule checks, the blind vote), renders the whole shot
again from the version the vote took, and makes the same check again. LATE_FIX says what that gives.

  nofix      `late_fix` absent: round 1 only; no author session, no second round, the finding left as before
  fixed      another picture, the check no longer finds the flash: KEPT. farm/plan.json names the author's version,
             every frame of S2 is of its file, the earlier frames and the earlier plan are in late/r2 with the
             manifest, the film is cut from the new frames, the ledger says repaired
  claim      the author hands in the module it was handed: NOT MADE; nothing of the farm is touched
  refused    the round's vote takes the earlier version: NOT MADE; nothing of the farm is touched
  same       the version is taken and every frame is the same picture: PUT BACK
  still      another picture, the flash is still found: PUT BACK
  worse      the flash is gone and a pop that nothing plans is new: PUT BACK
  lost       the check after the round ends without a report: PUT BACK (unverified)
  direct     no film look: stage 6b-qc renders the frame again itself, the same picture comes back, and the first
             late round is the author's; cured: KEPT
  zero       `late_frames` 0 under a film look: stage 6b-qc wanted frame 2006 rendered again and rendered none (the
             look), and no late round may render a frame again, so nobody has rendered frame 2006 again when the
             stage decides. The flash is longer than a late round renders again (class
             `length`) and the first late round is the author's; cured: KEPT. The review the author gets says that
             no frame was rendered again and so nothing has shown where the cause is; it does not say, as the
             review of every other round does, that the cause is in the shot's own files
  zero_still the same, and the author's version leaves the flash: PUT BACK
  zero_shown `late_frames` 0 without a film look: stage 6b-qc rendered frame 2006 again itself and the same picture
             came back. The class and the stage's sentence are those of `zero`; the review says the cause is in
             the shot's own files, and names the render that rests on: beside the stage's sentence it says that
             stage 6b-qc rendered frame 6 again and that the same picture came back; cured: KEPT
  zero_lost  the same, and stage 6b-qc's render of frame 2006 came back as half a file (LATE_AGAIN=torn: no valid
             picture came back). A render WAS made: the review says so, does not say that no frame was rendered
             again, and says that nothing has shown where the cause is; cured: KEPT
  budget     `late_rounds` 1: round 1 uses it; the author is not asked, and the record says so
  finish     the scene has a look pass and S2 goes on with a finish of stage 5b-look: the author is not asked (a new
             version would need that finish made again), and the record says so
  clean_b    a KEPT round of kind (b) whose check finds NOTHING AT ALL (an empty report: LATE_BARE keeps the other
             shot's two flashes out of every report, and the check after the author's round lists neither the flash
             nor the step). An empty report is an answer: the step a seat of stage 6b-qc had explained is not found
             by the check of the frames as they stand: repaired by `late` on that check, and no seat is asked
  back       `late_frames` 1, `qc_judge` 2, the same bare reports, and a pop from frame 6 to 12 of S2 that is longer
             than a late round renders again. Round 1 (kind (a)) cures the flash and its check finds nothing at
             all: KEPT. Round 2 asks the author for the pop; the check of the author's frames lists the flash AGAIN
             (LATE_BACK). Against the check that verified round 1, which listed nothing, the flash is NEW: PUT
             BACK (worse). The farm holds what it held before round 2, the plan names the earlier version, the
             flash is repaired on round 1's frame and the pop is left
  back_ref   the same scene with the other shot's two flashes in every report: the same end. What a round is
             judged against does not hang on whether another shot has a finding
  clean_b_ref  the scene of `clean_b` with the other shot's two flashes in every report: the check after the author's
             round still lists those two and no longer the step. The same end: what follows a kept round of kind
             (b) is held against the check that verified it, not against the check before the round
Who is NOT asked, and what the record says of it:
  a_bounds   `late_gpu_h` so small that the budget refuses the round of kind (a): the author is not asked for a
             finding no render was tried on for want of budget; no round at all, and the reason is the budget's
  a_worse    round 1 (kind (a)) ends worse (the flash is gone and a pop is new): put back. The author is not asked
  a_lost     the check after round 1 ends without a report: put back, not verified. The author is not asked
  budget_still  `late_rounds` 1 and the check after round 1 still finds the flash: the author is not asked (the
             budget), and the left row says that the check WAS read on frames a round made (judged), which the
             budget's class alone would not say
  quiet      the scene of `fixed` without the motion pilot (`pilot_motion` off): no task but the check has read the
             farm's frames. After the keep the record still names the shot whose every frame was made again
             (`read_earlier.shots`), with no task to list
The scenes above have no look pass (`look_pass` false, the default of a real run; the fake scene has one otherwise).
A LIMIT OF THE STAND-IN: the reports of the check hold the other shot's two flashes in every scene but `clean_b` and
`back` (LATE_BARE), so only those two have a check that finds nothing at all; and the scene's end reads the shot
records with every other lane off (the closure, the intake, the composition and the reopen stage are off here): which
version the scene's end is HANDED is written down by the stand-in (RUN/warm/late_end.json) and held in every scene;
what a lane that is on then does with it is shown by no scene of this file.
After every put back the farm holds the earlier frames AND the earlier plan byte for byte, the shot goes on in the
earlier version, and the author's frames are in late/r<k>/trial.

After a KEEP every frame of the shot is of the author's version. The seat of stage 6b-qc that read the step between
frames 6 and 12 of S2 as planned was shown frames 1 and 12 of the earlier version: by the rule of every kept round
(late.py: _seats) the step, which the check after the round finds again, is asked again of one new seat on the frames
as they stand (qcj_l<k>_S2_step). After a put back and after a round that was not made nobody is asked. Each scene
prints how many seats of the quality check it used (qcj_f_*: stage 6b-qc; qcj_l*: asked again after a keep).
What the stage settles in the ledger: the flash, which had a round in every scene. The step is the ledger's as its
seats left it. After a keep the stage names the flash, and nothing else, to the function that cuts the pictures again
(the stand-ins write the call down: RUN/warm/late_crops.json); in `direct` and `zero` the flash had only the author's
round, so it is the stage's own by that round alone.

    python late_fix_scene.py TREE        exit 0 = pass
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
import evidence  # noqa: E402
import late  # noqa: E402

root = Path(tempfile.mkdtemp(prefix='late_fix_scene-'))
LOOK = dict(film_look='none', film_look_margin_gb=0)
CONFIG = dict(look_pass=False, qc_act='act', qc_wait_min=2, qc_again_min=1, late_rounds=2, late_fix=True, late_gpu_h=1, late_min=90, late_wait_min=1)
if c2vtree.has('take.py', tree):
    CONFIG['take_from'] = 12
ITEM, STEP = 'qc:S2:farm_flash_6-6', 'qc:S2:farm_step_6-12'
FRAMES = [2001, 2006, 2012]
NAMES = sorted('%04d.%s' % (f, x) for f in FRAMES for x in ('png', 'json'))


def scene(tag, config, **more):
    r = root / tag
    env = dict(os.environ, CASE='healthy', PLUG=str(here / '_late_plug.py'), CONFIG=json.dumps(config))
    for k in ('KILL', 'QCACT_LATE', 'QCACT_HELD', 'SIZE', 'LATE_PLAY', 'LATE_KILL', 'LATE_SPAN', 'LATE_FIX', 'LATE_AGAIN', 'LATE_STEP', 'LATE_LONG', 'LATE_BARE', 'LATE_BACK'):
        env.pop(k, None)
    env.update(more)
    p = subprocess.run([sys.executable, '-Bu', str(here / '_scene.py'), str(tree), str(r)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=1200)
    return r, p.returncode, p.stdout


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def book(r):
    return {i['id']: i for i in (lib.read_json(r / 'findings.json') or {}).get('items') or []}


def facts(r):
    tasks = sorted(p.stem for p in (r / 'tasks').glob('*.json'))
    return tasks, lib.read_json(r / 'stage' / '6c-late.json'), lib.read_json(r / 'film' / 'delivery.json') or {}


def seats(tasks):
    """The seats of the quality check a scene used: those of stage 6b-qc, and those asked again after a keep."""
    return [t for t in tasks if t.startswith('qcj_f_')], [t for t in tasks if t.startswith('qcj_l')]


def group(plan, sid='S2'):
    return [g for g in plan['groups'] if g['sid'] == sid][0]


def farm_files(r):
    return {n: sha(r / 'farm' / 'out' / n) for n in NAMES}


PLAYS = dict(
    nofix=({k: v for k, v in dict(CONFIG, **LOOK).items() if k != 'late_fix'}, dict(LATE_PLAY='same')),
    fixed=(dict(CONFIG, **LOOK), dict(LATE_PLAY='same', LATE_FIX='cured')),
    claim=(dict(CONFIG, **LOOK), dict(LATE_PLAY='same', LATE_FIX='claim')),
    refused=(dict(CONFIG, **LOOK), dict(LATE_PLAY='same', LATE_FIX='refused')),
    same=(dict(CONFIG, **LOOK), dict(LATE_PLAY='same', LATE_FIX='same')),
    still=(dict(CONFIG, **LOOK), dict(LATE_PLAY='same', LATE_FIX='still')),
    worse=(dict(CONFIG, **LOOK), dict(LATE_PLAY='same', LATE_FIX='worse')),
    lost=(dict(CONFIG, **LOOK), dict(LATE_PLAY='same', LATE_FIX='cured', QCACT_LATE='qc_late2')),
    direct=(dict(CONFIG, late_rounds=1), dict(LATE_FIX='cured')),
    zero=(dict(CONFIG, late_frames=0, **LOOK), dict(LATE_FIX='cured')),
    zero_still=(dict(CONFIG, late_frames=0, **LOOK), dict(LATE_FIX='still')),
    zero_shown=(dict(CONFIG, late_rounds=1, late_frames=0), dict(LATE_FIX='cured')),
    zero_lost=(dict(CONFIG, late_rounds=1, late_frames=0), dict(LATE_FIX='cured', LATE_AGAIN='torn')),
    budget=(dict(CONFIG, late_rounds=1, **LOOK), dict(LATE_PLAY='same', LATE_FIX='cured')),
    finish=({k: v for k, v in dict(CONFIG, **LOOK).items() if k != 'look_pass'}, dict(LATE_PLAY='same', LATE_FIX='cured')))
# ... and the scenes in which the check after a KEPT round finds nothing at all (LATE_BARE), each with what it is held against; their rows are at the end
BACK = dict(qc_judge=2, late_frames=1)
CLEAN = dict(
    clean_b=(dict(CONFIG, **LOOK), dict(LATE_PLAY='same', LATE_FIX='cured', LATE_STEP='gone', LATE_BARE='1')),
    back_ref=(dict(CONFIG, **BACK, **LOOK), dict(LATE_PLAY='cured', LATE_FIX='cured', LATE_STEP='gone', LATE_LONG='gone', LATE_BACK='1')),
    back=(dict(CONFIG, **BACK, **LOOK), dict(LATE_PLAY='cured', LATE_FIX='cured', LATE_STEP='gone', LATE_LONG='gone', LATE_BACK='1', LATE_BARE='1')))
# ... and the scenes of who is not asked and of what the record says (rows at the end)
WHO = dict(
    clean_b_ref=(dict(CONFIG, **LOOK), dict(LATE_PLAY='same', LATE_FIX='cured', LATE_STEP='gone')),
    a_bounds=(dict(CONFIG, late_gpu_h=0.000001, **LOOK), dict(LATE_PLAY='cured', LATE_FIX='cured')),
    a_worse=(dict(CONFIG, **LOOK), dict(LATE_PLAY='worse', LATE_FIX='cured')),
    a_lost=(dict(CONFIG, **LOOK), dict(LATE_PLAY='cured', LATE_FIX='cured', QCACT_LATE='qc_late1')),
    budget_still=(dict(CONFIG, late_rounds=1, **LOOK), dict(LATE_PLAY='still', LATE_FIX='cured')),
    quiet=(dict(CONFIG, pilot_motion='off', **LOOK), dict(LATE_PLAY='same', LATE_FIX='cured')))
EVERY = list(PLAYS.items()) + list(CLEAN.items()) + list(WHO.items())
with ThreadPoolExecutor(6) as pool:
    RES = dict(zip([k for k, _ in EVERY], pool.map(lambda kv: scene(kv[0], kv[1][0], **kv[1][1]), EVERY)))
for tag, (r, rc, out) in RES.items():
    assert rc == 0 and (r / 'stage' / '7-film.json').exists(), (tag, rc, out[-4000:])
    rec = lib.read_json(r / 'stage' / '6c-late.json') or {}
    print('scene %s: rounds %s; left %s' % (tag, [(x.get('kind'), x.get('verdict'), x.get('class'), str(x.get('reason'))[:140]) for x in rec.get('rounds') or []],
                                           [(x.get('class'), str(x.get('why'))[-200:]) for x in rec.get('left') or []]))
    asked_b = [x for x in rec.get('rounds') or [] if x.get('kind') == 'b']
    kept_b = [x for x in asked_b if x.get('verdict') == 'kept']
    end6 = (lib.read_json(r / 'warm' / 'late_end.json') or {}).get('S2')
    if asked_b:                                      # the version that goes on to the scene's end: the author's after a keep, the earlier one after a put back or a round that was not made
        assert end6 == (kept_b[-1]['author'] if kept_b else asked_b[-1]['base']) == group(lib.read_json(r / 'farm' / 'plan.json'))['version'], \
            (tag, 'the scene\'s end is handed the version the last round of the shot left, which the farm\'s plan names', end6, [(x['verdict'], x['author'], x['base']) for x in asked_b])
    print('scene %s: the scene\'s end is handed version %s of S2' % (tag, end6))
    if tag in CLEAN or tag == 'clean_b_ref':         # (there the check after the kept round no longer lists the step: nobody is asked again; rows at the end)
        continue
    first6, again6 = seats(facts(r)[0])
    kept6 = [x['k'] for x in rec.get('rounds') or [] if x.get('verdict') == 'kept']
    assert again6 == (['qcj_l%d_S2_step' % kept6[-1]] if kept6 else []) and ('seats' in (rec.get('read_earlier') or {})) == bool(kept6), \
        (tag, 'one seat is asked again after a keep (the step of S2), none after a put back or a round that was not made', again6, rec.get('read_earlier'))
    calls6 = lib.read_json(r / 'warm' / 'late_crops.json') or []
    assert [c['mine'] for c in calls6] == ([[ITEM]] if kept6 else []), \
        (tag, 'after a keep the stage names the finding it settles itself (the flash, which had a round) to the function that cuts the pictures again; without a keep it is not called', calls6)
    its6 = book(r).get(STEP) or {}
    assert (its6.get('state'), its6.get('by')) == ('explained', again6[0] if again6 else 'qcj_f_S2_step') and ('history' in its6) == bool(kept6) and 'late' not in its6, (tag, 'the step is the ledger\'s as its seats left it', its6)
    print('scene %s: seats of the quality check: %d of stage 6b-qc %s, %d asked again after a keep %s; the step: %s by %s'
          % (tag, len(first6), first6, len(again6), again6, its6.get('state'), its6.get('by')))

# ---------------------------------------------------------------- without late_fix: as kind (a) alone
r, _, out = RES['nofix']
tasks, rec, dl = facts(r)
row, = rec['rounds']
assert rec['mode'] == 'a' and (row['kind'], row['verdict'], row['class']) == ('a', 'put back', 'same picture'), rec
assert not any(t.startswith(('S2fix', 'lock_S2fix')) and t not in ('S2fix', 'lock_S2fix') for t in tasks), 'no author is asked without the key'
first = farm_files(r)
plan0 = lib.read_json(r / 'farm' / 'plan.json')
BASE = group(plan0)['version']
print('nofix: one round, put back (same picture); no author session; the shot goes on in', BASE)

# ---------------------------------------------------------------- fixed: kept
r, _, out = RES['fixed']
tasks, rec, dl = facts(r)
r1, r2 = rec['rounds']
assert rec['mode'] == 'ab' and (r1['kind'], r1['verdict'], r1['class']) == ('a', 'put back', 'same picture'), r1
assert (r2['kind'], r2['verdict'], r2['class'], r2['shot'], r2['frames'], r2['check'], r2['state']) == ('b', 'kept', 'cured', 'S2', FRAMES, 'qc_late2', 'closed'), r2
assert r2['base'] == BASE and r2['author'].startswith('S2fix') and r2['author'] != BASE and r2['author'] in tasks and 'lock_' + r2['author'] in tasks, (r2, BASE)
plan = lib.read_json(r / 'farm' / 'plan.json')
g = group(plan)
before = lib.read_json(r / 'late' / 'r2' / 'state' / 'plan.json')
assert g['version'] == r2['author'] and g['sha256'] == evidence.digest(Path(g['blend'])) and group(plan, 'S1') == group(before, 'S1'), (g, group(before))
assert [g.get(x) for x in ('frames', 'length', 'pick')] == [group(before).get(x) for x in ('frames', 'length', 'pick')], 'the same frames of the shot'
man = lib.read_json(r / 'late' / 'r2' / 'manifest.json')
assert sorted(x['name'] for x in man['files']) == NAMES and sorted(man['state']) == ['closed', 'look.json', 'plan.json'], man
assert {x['name']: sha(r / 'late' / 'r2' / 'before' / 'out' / x['name']) for x in man['files']} == {x['name']: x['sha256'] for x in man['files']} == first, 'the earlier frames are kept'
assert group(before)['version'] == BASE and sha(r / 'late' / 'r2' / 'state' / 'plan.json') == man['state']['plan.json']['sha256'], 'the earlier plan is kept'
now = farm_files(r)
assert all(now[n] != first[n] for n in NAMES) and not (r / 'late' / 'r2' / 'trial').exists(), 'the farm holds the author\'s frames'
assert all(lib.read_json(r / 'farm' / 'out' / ('%04d.json' % f))['blend_sha256'] == g['sha256'] for f in FRAMES), 'every frame of the shot is of the new file'
assert late.first_plan(r) == r / 'late' / 'r2' / 'state' / 'plan.json'
it = book(r)[ITEM]
assert it['state'] == 'repair' and it['by'] == 'late' and 'qc_late2' in it['why'] and rec['left'] == [], (it, rec['left'])
assert [x['verdict'] for x in dl['late']['rounds']] == ['put back', 'kept'] and not any(k.startswith('late:qc') for k in dl['lacks']), dl
early = rec.get('read_earlier') or {}
assert early.get('shots') == ['S2'] and not any(t.startswith('qc_') for t in early['tasks']), early
assert (not early['tasks']) == ('late:read_earlier' not in dl['lacks']), ('a check that read the earlier version and was not made again is named at delivery', early, sorted(dl['lacks']))
note = lib.read_json(r / 'qc' / 'scene.json')
assert note['task'] == 'qc_late2', note
# the seat of stage 6b-qc that explained the step was shown frames of the earlier version: the step is asked again of a new seat, on the author's frames
seat, = early['seats']
x, = seat['findings']
assert (seat['seat'], seat['shown'], seat['saw']) == ('qcj_f_S2_step', [2001, 2012, 2012], [2001, 2012]), ('two of the three frames the first seat was shown were made again', seat)
assert (x['id'], x['frames'], x['found'], x['state'], x['by'], x['verdict'], x['asked']) == (STEP, [2006, 2012], True, 'explained', 'qcj_l2_S2_step', 'planned', 'qcj_l2_S2_step'), x
its = book(r)[STEP]
assert (its['state'], its['by']) == ('explained', 'qcj_l2_S2_step') and [(h['state'], h['by']) for h in its['history']] == [('explained', 'qcj_f_S2_step')], ('the earlier seat\'s word is in the history', its)
assert seats(tasks)[1] == ['qcj_l2_S2_step'] and 'qcj_f_S2_step' in seats(tasks)[0] and early['asked_again']['asked'] == 1 and early['asked_again']['check'] == 'qc_late2', (seats(tasks), early['asked_again'])
old, new = r / 'qcact' / 'farm' / 'seat' / 'qcj_f_S2_step_AFTER.png', r / 'late' / 'r2' / 'seat' / 'qcj_l2_S2_step_AFTER.png'
assert sha(new) != sha(old) and 'qcj_f_' not in (r / 's' / 'qcj_l2_S2_step' / 'PROMPT.md').read_text() and its['history'][0]['why'] not in (r / 's' / 'qcj_l2_S2_step' / 'PROMPT.md').read_text(), \
    'the new seat is shown the author\'s frames and is not told the earlier seat or its answer'
print('fixed: the step is asked again of %s after the keep (%s had read it as planned on frames %s of the earlier version): %s; the question is the first seat\'s word for word: %s'
      % (x['asked'], seat['seat'], seat['saw'], x['state'], (r / 's' / 'qcj_l2_S2_step' / 'PROMPT.md').read_text() == (r / 's' / 'qcj_f_S2_step' / 'PROMPT.md').read_text()))
seq = list((r / 'film' / 'seq').glob('*.png'))
assert not seq or any(os.path.realpath(p) == os.path.realpath(r / 'farm' / 'out' / '2006.png') for p in seq), 'the film is cut from the new frames'
print('fixed: checks that read the earlier frames and were not made again: %s' % (early['tasks'] or 'none'))
print('fixed: round 2 asked %s on %s, the vote took it, %d frames rendered again, %s clean: kept; plan names %s; earlier frames and plan in late/r2 (%d files, %d bytes)'
      % (r2['author'], r2['base'], len(r2['frames']), r2['check'], g['version'], r2['files'], r2['bytes']))

# ---------------------------------------------------------------- not made: the farm is never touched
for tag, word in (('claim', 'no change delivered'), ('refused', 'kept the earlier')):
    r, _, out = RES[tag]
    tasks, rec, dl = facts(r)
    r1, r2 = rec['rounds']
    assert (r2['kind'], r2['verdict'], r2['class'], r2['state']) == ('b', 'not made', 'no fix', 'closed'), (tag, r2)
    assert not (r / 'late' / 'r2' / 'manifest.json').exists() and not (r / 'late' / 'r2' / 'before').exists() and 'qc_late2' not in tasks, (tag, 'nothing was set aside')
    assert farm_files(r) == first and group(lib.read_json(r / 'farm' / 'plan.json'))['version'] == BASE, (tag, 'frames and plan are the earlier ones')
    left, = rec['left']
    assert left['id'] == ITEM and left['class'] == 'no fix', (tag, left)
    assert book(r)[ITEM]['state'] == 'left' and dl['lacks']['late:' + ITEM]['class'] == 'no fix', (tag, book(r)[ITEM])
    print('%s: not made; the farm was not touched; left: %s' % (tag, left['why'][:160]))
    if word not in left['why']:
        print('  (wording: %r is not in the reason)' % word)

# ---------------------------------------------------------------- put back, each for its reason
WHY = dict(same=('same picture', 'the same picture'), still=('still', 'still finds it'), worse=('worse', 'pop'), lost=('unverified', 'did not come'))
for tag, (klass, word) in WHY.items():
    r, _, out = RES[tag]
    tasks, rec, dl = facts(r)
    r1, r2 = rec['rounds']
    assert (r2['kind'], r2['verdict'], r2['class'], r2['state']) == ('b', 'put back', klass, 'closed') and word in r2['reason'], (tag, r2)
    man = lib.read_json(r / 'late' / 'r2' / 'manifest.json')
    assert late.differences(r / 'farm', man) == [] and farm_files(r) == first, (tag, 'the farm holds the earlier frames and the earlier plan byte for byte')
    assert group(lib.read_json(r / 'farm' / 'plan.json'))['version'] == BASE and sha(r / 'farm' / 'plan.json') == man['state']['plan.json']['sha256'], tag
    assert not list((r / 'late' / 'r2' / 'before').rglob('*.png')), (tag, 'nothing is left set aside')
    assert sorted(p.name for p in (r / 'late' / 'r2' / 'trial' / 'out').glob('*.png')) == ['2001.png', '2006.png', '2012.png'], (tag, 'the author\'s frames are kept as evidence')
    assert ('qc_late2' in tasks) == (tag != 'same'), (tag, 'the check is asked only of another picture')
    left, = rec['left']
    assert left['id'] == ITEM and left['class'] == klass and word in left['why'], (tag, left)
    it = book(r)[ITEM]
    assert it['state'] == 'left' and it['by'] == 'late', (tag, it)
    assert dl['lacks']['late:' + ITEM]['class'] == klass and [x['verdict'] for x in dl['late']['rounds']] == ['put back', 'put back'], (tag, dl)
    assert lib.read_json(r / 'qc' / 'scene.json')['task'] == 'qc_scene', (tag, 'the scene\'s note is of the check of the frames that are in the film')
    print('%s: put back (%s); frames and plan byte for byte as before; left: %s' % (tag, klass, left['why'][:120]))

# ---------------------------------------------------------------- without a film look, and the budget
r, _, out = RES['direct']
tasks, rec, dl = facts(r)
row, = rec['rounds']
q = lib.read_json(r / 'stage' / '6b-qc.json')
assert q['again']['exchanged'] == [1012], q['again']
assert (row['kind'], row['verdict'], row['class'], row['frames'], row['check']) == ('b', 'kept', 'cured', FRAMES, 'qc_late1'), row
assert group(lib.read_json(r / 'farm' / 'plan.json'))['version'] == row['author'] and book(r)[ITEM]['state'] == 'repair', row
print('direct: stage 6b-qc got the same picture; the first late round asked %s; kept' % row['author'])

# ---------------------------------------------------------------- late_frames 0: one frame nobody rendered again goes to the author, and the review says so
ZERO = 'it names 1 frame, more than a late round renders again (late_frames 0)'
for tag, kept in (('zero', True), ('zero_still', False)):
    r, _, out = RES[tag]
    tasks, rec, dl = facts(r)
    row, = rec['rounds']                             # no round of kind (a) is made: the first late round is the author's
    j = lib.read_json(r / 'late' / 'r1' / 'round.json')
    q6 = lib.read_json(r / 'stage' / '6b-qc.json')         # stage 6b-qc WANTED frame 2006 rendered again and rendered none (the film look); no late round may (late_frames 0)
    again = q6.get('again') if isinstance(q6.get('again'), dict) else {}
    assert rec['budget']['frames'] == 0 and 2006 in again['asked'] and again['frames'] == [] and again['exchanged'] == [] and late.again6(q6) == (set(), set()) \
        and any(2006 in (late.again_frames(x) or []) for x in q6.get('left') or []), (tag, 'nobody rendered frame 2006 again before the round', again, q6.get('left'))
    assert (row['kind'], row['verdict'], row['class'], row['frames'], row['check'], row['base'], row['state']) == \
        ('b', 'kept' if kept else 'put back', 'cured' if kept else 'still', FRAMES, 'qc_late1', BASE, 'closed'), (tag, row)
    assert row['author'] in tasks and 'lock_' + row['author'] in tasks and 'qc_late1' in tasks, (tag, 'the author was asked, the shot rendered whole and the same check made again', tasks)
    review = (r / 'reviews' / ('S2.r%d.md' % j['round'])).read_text()
    assert review == j['review'] and 'What was tried without you: %s\n' % ZERO in review and 'a fault of that length' not in review, (tag, 'the author is told the stage\'s sentence for one frame', review)
    assert late.CAUSE_NOT_SHOWN in review and late.CAUSE_SHOWN not in review, (tag, 'no frame was rendered again: the review says so, and does not say where the cause is', review)
    plan = lib.read_json(r / 'farm' / 'plan.json')
    it = book(r)[ITEM]
    if kept:
        assert group(plan)['version'] == row['author'] and (it['state'], it['by']) == ('repair', 'late') and rec['left'] == [] and not any(k.startswith('late:qc') for k in dl['lacks']), (tag, it, rec['left'])
        seat, = rec['read_earlier']['seats']
        x, = seat['findings']
        assert (seat['seat'], x['id'], x['found'], x['asked'], x['state'], x['by']) == ('qcj_f_S2_step', STEP, True, 'qcj_l1_S2_step', 'explained', 'qcj_l1_S2_step'), (tag, 'after the keep the step is asked again', seat)
    else:
        man = lib.read_json(r / 'late' / 'r1' / 'manifest.json')
        assert late.differences(r / 'farm', man) == [] and group(plan)['version'] == BASE and sha(r / 'farm' / 'plan.json') == man['state']['plan.json']['sha256'], \
            (tag, 'the farm holds the earlier frames and the earlier plan byte for byte')
        left, = rec['left']
        assert (left['id'], left['class']) == (ITEM, 'still') and (it['state'], it['by']) == ('left', 'late') and dl['lacks']['late:' + ITEM]['class'] == 'still', (tag, left, it)
    print('%s: late_frames 0, stage 6b-qc wanted frame 2006 rendered again and rendered none (%s); the first late round asked %s; %s (%s); the review: %s'
          % (tag, again['state'], row['author'], row['verdict'], row['class'], late.CAUSE_NOT_SHOWN))
# ... the same corner where stage 6b-qc's own render of the frame did come back (no film look; the same picture): the class and the stage's sentence are the
# corner's (late_frames 0 comes first), and the review says the cause is in the shot's own files. That conclusion rests on stage 6b-qc's render: the review
# names it, and what came back, beside the stage's sentence
SHOWN6 = late.TRIED6 % (ZERO, 6, late.SAME_STATE)
r, _, out = RES['zero_shown']
tasks, rec, dl = facts(r)
row, = rec['rounds']
j = lib.read_json(r / 'late' / 'r1' / 'round.json')
q6 = lib.read_json(r / 'stage' / '6b-qc.json')
assert rec['budget']['frames'] == 0 and 2006 in q6['again']['asked'] and 2006 in late.again6(q6)[0], ('zero_shown', 'stage 6b-qc rendered frame 2006 again and the same picture came back', q6['again'])
assert (row['kind'], row['verdict'], row['class'], row['frames'], row['check']) == ('b', 'kept', 'cured', FRAMES, 'qc_late1') and book(r)[ITEM]['state'] == 'repair', ('zero_shown', row)
review = (r / 'reviews' / ('S2.r%d.md' % j['round'])).read_text()
assert review == j['review'] and late.CAUSE_SHOWN in review and late.CAUSE_NOT_SHOWN not in review, ('zero_shown', 'a picture of the frame came back from a render: the review says where the cause is', review)
assert SHOWN6 == ZERO + '; stage 6b-qc rendered frame 6 again: the same picture came back' and 'What was tried without you: %s\n\n%s ' % (SHOWN6, late.CAUSE_SHOWN) in review, \
    ('zero_shown', 'the conclusion names what it rests on: stage 6b-qc\'s own render of the frame and that the same picture came back, beside late_frames 0', review)
print('zero_shown: late_frames 0, stage 6b-qc had rendered frame 2006 again (the same picture); the first late round asked %s; %s (%s); the review: %s | %s' % (row['author'], row['verdict'], row['class'], SHOWN6, late.CAUSE_SHOWN))
# ... and where stage 6b-qc's own render of the frame gave NO VALID picture (the scene is MADE by the programs: the stand-in render hands back half a file, and
# stage 6b-qc's own code reads it and writes the record): a render was made, so the review does not say that no frame was rendered again; it says what the
# render gave, and that nothing has shown where the cause is
LOST6 = late.TRIED6 % (ZERO, 6, 'no valid picture came back')
r, _, out = RES['zero_lost']
tasks, rec, dl = facts(r)
row, = rec['rounds']
j = lib.read_json(r / 'late' / 'r1' / 'round.json')
q6 = lib.read_json(r / 'stage' / '6b-qc.json')
row6, = [x for x in q6['again']['frames'] if x['frame'] == 2006]
assert rec['budget']['frames'] == 0 and row6['state'] == 'no valid picture came back' and [x['state'] for x in q6['again']['frames'] if x['frame'] == 1012] == ['exchanged'] \
    and q6['again']['exchanged'] == [1012] and late.again6(q6) == (set(), {1012}) \
    and late.render6(q6, 2006) == (False, 'no valid picture came back'), ('zero_lost', 'stage 6b-qc rendered frame 2006 again and no valid picture came back', q6['again'])
assert sha(r / 'late' / 'r1' / 'before' / 'out' / '2006.png') == first['2006.png'] and not (r / 'farm' / 'qc-before' / '2006.png').exists() and (r / 'farm' / 'qc-before' / '1012.png').exists(), \
    ('zero_lost', 'stage 6b-qc left the farm\'s frame 2006 where it was (it exchanged frame 1012 only): what the round set aside is the first render')
assert (row['kind'], row['verdict'], row['class'], row['frames'], row['check']) == ('b', 'kept', 'cured', FRAMES, 'qc_late1') and book(r)[ITEM]['state'] == 'repair', ('zero_lost', row)
review = (r / 'reviews' / ('S2.r%d.md' % j['round'])).read_text()
lost6 = late.CAUSE_LOST % 'the flash at frame 6' + '.'
assert review == j['review'] and 'What was tried without you: %s\n\n%s ' % (LOST6, lost6) in review, ('zero_lost', 'the review says that a render was made and what it gave', review)
assert late.CAUSE_SHOWN not in review and late.CAUSE_NOT_SHOWN not in review and 'o frame was rendered again' not in review and 'so nothing has shown where the cause is' in lost6, \
    ('zero_lost', 'a render was made: the review does not say that none was, and it does not say where the cause is', review)
print('zero_lost: late_frames 0, stage 6b-qc had rendered frame 2006 again (%s); the first late round asked %s; %s (%s); the review: %s | %s' % (row6['state'], row['author'], row['verdict'], row['class'], LOST6, lost6))
# ... and where a render was tried (a late round's, or stage 6b-qc's own), the review is the one it always was, and in every scene the conclusion "the cause is
# in the shot's own files" stands directly behind the render it rests on: named in "What was tried without you"
RESTS = dict(fixed='late round 1: ', direct='stage 6b-qc rendered it again and the same picture came back', zero_shown='stage 6b-qc rendered frame 6 again: the same picture came back')
for tag, k in (('fixed', 2), ('direct', 1), ('zero_shown', 1)):
    j = lib.read_json(RES[tag][0] / 'late' / ('r%d' % k) / 'round.json')
    review = (RES[tag][0] / 'reviews' / ('S2.r%d.md' % j['round'])).read_text()
    assert review == j['review'] and late.CAUSE_SHOWN in review and late.CAUSE_NOT_SHOWN not in review and 'rendered again before this round' not in review, (tag, 'a render was tried and did not cure it', review)
    tried = review.split('What was tried without you: ')[1].split('\n\n' + late.CAUSE_SHOWN)[0]
    assert '\n' not in tried and RESTS[tag] in tried, (tag, 'the render the conclusion rests on is named', tried)
for tag in RES:                                      # in every scene of this file: no review says where the cause is without a render named before it
    for p in sorted((RES[tag][0] / 'reviews').glob('S2.r*.md')):
        text = p.read_text()
        if 'What was tried without you: ' in text and late.CAUSE_SHOWN in text:
            tried = text.split('What was tried without you: ')[1].split('\n\n')[0]
            if tag in ('back', 'back_ref'):          # a fault over more frames than a late round renders again: the conclusion rests on that length, and the review names it (no render was made for it)
                assert 'a fault of that length is not one of single frames' in tried, (tag, p.name, 'the conclusion stands without what it rests on', tried)
                continue
            assert 'rendered it again' in tried or 'rendered frame 6 again: ' in tried or 'late round 1: ' in tried, (tag, p.name, 'the conclusion stands without the render it rests on', tried)
print('the review of an author round: "%s" where a picture came back from a render (fixed, direct, zero_shown), with that render named; "%s" where no render was made (zero, zero_still); '
      'where a render was made and gave no picture (zero_lost): %s' % (late.CAUSE_SHOWN, late.CAUSE_NOT_SHOWN, lost6))
r, _, out = RES['budget']
tasks, rec, dl = facts(r)
row, = rec['rounds']
left, = rec['left']
assert row['kind'] == 'a' and left['class'] == 'bounds' and 'the shot\'s author was not asked' in left['why'] and 'late_rounds' in left['why'], left
assert farm_files(r) == first and group(lib.read_json(r / 'farm' / 'plan.json'))['version'] == BASE
print('budget: the author was not asked;', left['why'][:200])
r, _, out = RES['finish']
tasks, rec, dl = facts(r)
row, = rec['rounds']
left, = rec['left']
assert row['kind'] == 'a' and left['class'] == 'no reach' and 'finish of stage 5b-look' in left['why'], left
assert not any(t.startswith('S2fix') and t != 'S2fix' for t in tasks), 'no author session'
print('finish: the author was not asked;', left['why'][-160:])

# ---------------------------------------------------------------- a kept round whose check finds nothing at all: an empty report is an answer
POP = 'qc:S2:farm_pop_6-12'
ends = {}
for tag, others in (('back_ref', 2), ('back', 0)):   # what a later round is judged against: the check that verified the last kept round, also when it listed nothing
    r, _, out = RES[tag]
    tasks, rec, dl = facts(r)
    r1, r2 = rec['rounds']
    j1, j2 = (lib.read_json(r / 'late' / ('r%d' % k) / 'round.json') for k in (1, 2))
    assert (r1['kind'], r1['verdict'], r1['class'], r1['frames'], r1['check']) == ('a', 'kept', 'cured', [2006], 'qc_late1') and [f.get('shot') for f in j1['after']] == ['S1'] * others, \
        (tag, 'round 1 cures the flash; its check lists the other shot\'s two flashes, or nothing at all', r1, j1['after'])
    assert (r2['kind'], r2['shot'], r2['frames'], r2['check']) == ('b', 'S2', FRAMES, 'qc_late2') and POP in j2['ledger'] and ITEM not in j2['ledger'], (tag, 'round 2 asks the author for the pop', r2, j2['ledger'])
    new = r2['checks'][-1]['new']
    assert (r2['verdict'], r2['class']) == ('put back', 'worse') and len(new) == 1 and 'flash' in new[0] and 'flash' in r2['reason'], \
        (tag, 'the check of the author\'s frames lists the flash again: new against the check that verified round 1, which did not list it; put back', r2)
    man = lib.read_json(r / 'late' / 'r2' / 'manifest.json')
    plan = lib.read_json(r / 'farm' / 'plan.json')
    assert late.differences(r / 'farm', man) == [] and group(plan)['version'] == r2['base'] != r2['author'] and sha(r / 'farm' / 'plan.json') == man['state']['plan.json']['sha256'], \
        (tag, 'the farm holds what it held before round 2, frame for frame, and the plan names the earlier version', late.differences(r / 'farm', man), group(plan)['version'])
    assert sha(r / 'farm' / 'out' / '2006.png') != first['2006.png'] and sha(r / 'late' / 'r1' / 'before' / 'out' / '2006.png') == first['2006.png'], (tag, 'frame 2006 is the one round 1 made and verified')
    it, pop = book(r)[ITEM], book(r)[POP]
    assert (it['state'], it['by']) == ('repair', 'late') and 'qc_late1' in it['why'] and (pop['state'], pop['by']) == ('left', 'late'), (tag, 'the flash is repaired on round 1\'s check; the pop is left', it, pop)
    assert [(x['id'], x['class']) for x in rec['left'] if x['id'] == POP] == [(POP, 'worse')] and [x['verdict'] for x in dl['late']['rounds']] == ['kept', 'put back'], (tag, rec['left'])
    assert lib.read_json(r / 'qc' / 'scene.json')['task'] == 'qc_late1', (tag, 'the scene\'s note is of the check of the frames that are in the film: round 1\'s')
    if tag == 'back':                                # (only there a seat of stage 6b-qc had the step: with the other shot's flashes in the reports the two seats have other findings)
        seat, = rec['read_earlier']['seats']
        x, = seat['findings']
        step = book(r)[STEP]
        assert (seat['seat'], x['id'], x['found'], x['state'], x['by'], x['verdict']) == ('qcj_f_S2_step', STEP, False, 'repair', 'late', 'gone') and 'asked' not in x \
            and (step['state'], step['by']) == ('repair', 'late') and 'qc_late1' in step['why'] and seats(tasks)[1] == [] and 'shots' not in rec['read_earlier'], \
            (tag, 'the step the seat had explained is not listed by the check that verified round 1 (an empty list): repaired on that check, nobody asked; round 2 was put back and changes nothing of it', x, step)
    ends[tag] = [(x['kind'], x['verdict'], x['class']) for x in rec['rounds']] + [(it['state'], it['by']), (pop['state'], pop['by']), group(plan)['version']]
    print('%s: round 1 kept (its check lists %d finding(s)); round 2 asked %s for the pop and its check lists the flash again: %s (%s); plan names %s; flash %s by %s; pop %s'
          % (tag, len(j1['after']), r2['author'], r2['verdict'], r2['class'], group(plan)['version'], it['state'], it['by'], pop['state']))
assert ends['back'] == ends['back_ref'], ('what a round is judged against does not hang on whether another shot has a finding', ends)
r, _, out = RES['clean_b']                           # ... and what the seats of stage 6b-qc explained, after a kept round of kind (b) whose check lists nothing
tasks, rec, dl = facts(r)
r1, r2 = rec['rounds']
j2 = lib.read_json(r / 'late' / 'r2' / 'round.json')
assert (r1['kind'], r1['verdict'], r1['class']) == ('a', 'put back', 'same picture') and (r2['kind'], r2['verdict'], r2['class'], r2['frames'], r2['check']) == ('b', 'kept', 'cured', FRAMES, 'qc_late2') \
    and j2['after'] == [], ('clean_b', 'the author\'s round is kept and its check lists nothing at all', r2, j2['after'])
seat, = rec['read_earlier']['seats']
x, = seat['findings']
assert (seat['seat'], x['id'], x['found'], x['state'], x['by'], x['verdict']) == ('qcj_f_S2_step', STEP, False, 'repair', 'late', 'gone') and 'asked' not in x, ('clean_b', x)
its = book(r)[STEP]
assert (its['state'], its['by']) == ('repair', 'late') and all(t in its['why'] for t in ('no longer finds it', 'qc_late2')) and its['history'][0]['by'] == 'qcj_f_S2_step' and 'qcj_l' not in its['why'], \
    ('clean_b', 'repaired on the check made again, which does not list it; the first seat\'s word is in the history', its)
assert seats(tasks) == (['qcj_f_S2_flash', 'qcj_f_S2_step'], []) and not (r / 'late' / 'r2' / 'seat').exists() and 'asked' not in rec['read_earlier']['asked_again'], \
    ('clean_b', 'the step the check no longer lists is put to NO new seat: the check\'s empty answer is not the list of the check before the round', seats(tasks))
assert rec['left'] == [] and book(r)[ITEM]['state'] == 'repair' and group(lib.read_json(r / 'farm' / 'plan.json'))['version'] == r2['author'], ('clean_b', rec['left'])
print('clean_b: round 2 (the author\'s) kept; its check lists %d finding(s); the step the first seat had explained: %s by %s (%s), no seat asked' % (len(j2['after']), its['state'], its['by'], x['verdict']))
r, _, out = RES['clean_b_ref']                       # ... the same with the other shot's two flashes in the reports: the check that verified the round lists those two, and not the step
tasks, rec, dl = facts(r)
r1, r2 = rec['rounds']
j2 = lib.read_json(r / 'late' / 'r2' / 'round.json')
assert (r1['kind'], r1['verdict'], r1['class']) == ('a', 'put back', 'same picture') and (r2['kind'], r2['verdict'], r2['class'], r2['frames'], r2['check']) == ('b', 'kept', 'cured', FRAMES, 'qc_late2') \
    and [f.get('shot') for f in j2['after']] == ['S1', 'S1'], ('clean_b_ref', 'the author\'s round is kept and its check lists the other shot\'s two flashes and nothing of S2', r2, j2['after'])
seat, = [x for x in rec['read_earlier']['seats'] if x['seat'] == 'qcj_f_S2_step']
x, = seat['findings']
assert (x['id'], x['found'], x['state'], x['by'], x['verdict']) == (STEP, False, 'repair', 'late', 'gone') and 'asked' not in x, ('clean_b_ref', x)
its = book(r)[STEP]
assert (its['state'], its['by']) == ('repair', 'late') and all(t in its['why'] for t in ('no longer finds it', 'qc_late2')) and its['history'][0]['by'] == 'qcj_f_S2_step' and 'qcj_l' not in its['why'], \
    ('clean_b_ref', 'repaired on the check that verified the author\'s round, which does not list it', its)
assert seats(tasks)[1] == [] and not (r / 'late' / 'r2' / 'seat').exists() and 'asked' not in rec['read_earlier']['asked_again'], \
    ('clean_b_ref', 'what follows a kept round of kind (b) is held against the check that verified it: the step it no longer lists is put to no new seat', seats(tasks))
assert rec['left'] == [] and book(r)[ITEM]['state'] == 'repair' and group(lib.read_json(r / 'farm' / 'plan.json'))['version'] == r2['author'], ('clean_b_ref', rec['left'])
print('clean_b_ref: round 2 (the author\'s) kept; its check lists %d finding(s) of %s; the step: %s by %s (%s), no seat asked' % (len(j2['after']), sorted({f.get('shot') for f in j2['after']}), its['state'], its['by'], x['verdict']))

# ---------------------------------------------------------------- who is NOT asked: the budget of kind (a), a round of kind (a) that ended worse or not verified
NOBODY = dict(a_bounds=([], 'bounds', 'late_gpu_h'), a_worse=([('a', 'put back', 'worse')], 'worse', 'pop'), a_lost=([('a', 'put back', 'unverified')], 'unverified', ''))
for tag, (rounds, klass, word) in NOBODY.items():
    r, _, out = RES[tag]
    tasks, rec, dl = facts(r)
    assert rec['mode'] == 'ab' and [(x['kind'], x['verdict'], x['class']) for x in rec['rounds']] == rounds, (tag, 'no round of kind (b)', rec['rounds'])
    assert not any(t.startswith(('S2fix', 'lock_S2fix')) and t not in ('S2fix', 'lock_S2fix') for t in tasks) and not list((r / 'reviews').glob('S2.r*.md')), (tag, 'no author session and no review', tasks)
    left, = [x for x in rec['left'] if x['id'] == ITEM]
    assert left['class'] == klass and word in left['why'] and 'author' not in left['why'], (tag, 'the finding is left for that reason, and the reason does not speak of the author: nobody was to be asked', left)
    assert farm_files(r) == first and group(lib.read_json(r / 'farm' / 'plan.json'))['version'] == BASE and book(r)[ITEM]['state'] == 'left' and dl['lacks']['late:' + ITEM]['class'] == klass, (tag, book(r)[ITEM])
    print('%s: the author was not asked (%s); rounds %s; left: %s' % (tag, klass, rounds, left['why'][:160]))

# ---------------------------------------------------------------- a left row says whether the check was read on frames a round made
r, _, out = RES['budget_still']
tasks, rec, dl = facts(r)
row, = rec['rounds']
left, = rec['left']
assert (row['kind'], row['verdict'], row['class']) == ('a', 'put back', 'still') and left['class'] == 'bounds' and 'the shot\'s author was not asked' in left['why'] and 'late_rounds' in left['why'], (row, left)
assert left['judged'] is True and left['finding'] == late.FINDING['still'], \
    ('budget_still', 'the cause is the budget; the check WAS read on the frames round 1 made and found the flash again: the row says so', left)
old, = lib.read_json(RES['budget'][0] / 'stage' / '6c-late.json')['left']
assert old['class'] == 'bounds' and old['judged'] is False and old['finding'] == late.NOT_JUDGED, ('budget', 'the same picture came back: the check was read on no other frames, and the row says not verified', old)
print('budget_still: left for the budget, and judged (%s); budget: left for the budget, not verified' % left['finding'][:80])

# ---------------------------------------------------------------- a kept round of kind (b) with no task that had read the frames: the shot is still named
r, _, out = RES['quiet']
tasks, rec, dl = facts(r)
r1, r2 = rec['rounds']
early = rec.get('read_earlier') or {}
assert 'pilot_motion' not in tasks and (r2['kind'], r2['verdict'], r2['class']) == ('b', 'kept', 'cured') and not r2.get('read_earlier'), ('quiet', 'kept, and no task but the check had read the farm\'s frames', r2)
assert (early.get('rounds'), early.get('frames'), early.get('tasks'), early.get('shots')) == ([2], [], [], ['S2']) and 'late:read_earlier' not in dl['lacks'], \
    ('quiet', 'the record says which shot was made again whole, also when no task is left to name', early)
print('quiet: round 2 kept with no reader of the earlier frames: the record names rounds %s, shots %s, tasks %s' % (early['rounds'], early['shots'], early['tasks']))
print('PASS')
