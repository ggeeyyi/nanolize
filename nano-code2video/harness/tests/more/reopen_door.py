# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The door of a reopen round (lanework/reopen.py, Reopen.checkable and Reopen.door): an item goes into the order
of a round only where its cure can be checked on a trial version, before the keep. A round that is ordered for an
item nothing can check ends unverified and is not kept, and the cure of every other item of its order goes with it.

The case: a finding that the check of a PREVIEW raised on a shot (its frames are the preview's, outside the samples
of every view the lock holds), to which the label seat gave the reach data (the form of checks/closing.py: left by
`label`, `reach_by` "label seat, author named none"). The seats of a round are shown the same view of the lock
before and of the new lock; no pair of locks shows this finding. Whole scenes, side by side.

  nopair   that item beside a finding of the review that a round can check: the round is ordered for the review's
           finding alone, kept, and that finding is closed on the seats' answers; the other item is not ordered, no
           seat is asked about it, and it is left with the plain reason
  alone    that item alone: no round, no session, the data untouched; left with the reason
  pair     its twin, raised at frames the views of the lock hold: ordered, the seats are asked of the new lock,
           cured, kept, closed on their answers
  planted  a planted fault: the door lets everything in (Reopen.checkable answers yes). The round is ordered for
           both, the item cannot be checked, the round is not kept and the film keeps the fault the round would
           have cured: what `nopair` asserts must FAIL on this scene
"""
from _revise import root
from _reopen import ITEM, scenes, ended, journal, st, ledger, going, farm, round_tasks, close_tasks, credited, uncredited, untouched

base = root('reopen_door')
ON = dict(reopen_rounds=1)
FAR, NEAR = 'qc:S1:reel_flash_201-201', 'qc:S1:reel_flash_4-9'
WORDS = 'no check of it can be made on a trial version'
JOBS = dict(nopair=(base / 'nopair', dict(config=ON, case='farqc')), alone=(base / 'alone', dict(config=ON, case='nolabel farqc')),
            pair=(base / 'pair', dict(config=ON, case='farqc nearqc')), planted=(base / 'planted', dict(config=ON, case='farqc orderany')))
got = scenes(JOBS, width=4)
for n in JOBS:
    ended(base / n, *got[n])


def said(it):
    """What the round's door wrote of an item, wherever it stands now (a later check may have settled it again)."""
    return [x for x in list(it.get('history') or []) + [it] if x.get('by') == 'reopen' and x.get('state') == 'left' and WORDS in str(x.get('why'))]


def held(n):
    """What must hold of a scene with the item nothing can check beside one a round can check: [what does not]."""
    run = base / n
    re_, led, t = st(run, '5-reopen'), ledger(run), journal(run)
    far, it, bad = led[FAR], led[ITEM], []
    tr = re_['trials'][0] if re_['trials'] else {}
    if re_['ordered'] != [ITEM] or tr.get('order') != [ITEM]:
        bad.append('the round was ordered for %s' % (tr.get('order') or re_['ordered']))
    if re_['not_ordered'] != [FAR] or FAR not in (re_.get('no_check') or {}):
        bad.append('the record of the stage does not say that %s was not ordered, and why (%s, %s)' % (FAR, re_['not_ordered'], re_.get('no_check')))
    if tr.get('kept') is not True or re_['pending'] != [ITEM] or re_['cured'] != []:
        bad.append('the round was not kept: %s' % tr.get('why'))
    if farm(run) != {sid: v + 're1' for sid, v in going(run).items()}:
        bad.append('the film keeps the version before the round: %s' % farm(run))
    if not (it['state'] == 'repair' and it['by'] == 'reopen'):
        bad.append('%s was not closed on the round: %s by %s (%s)' % (ITEM, it['state'], it['by'], it.get('why')))
    if sorted(tr.get('checks') or {}) != [ITEM]:
        bad.append('a check was asked of %s' % sorted(tr.get('checks') or {}))
    if not said(far) or (far.get('reopen_label') or {}).get('order') is not False or not (far.get('reopen_label') or {}).get('no_check'):
        bad.append('%s does not say that no check of it can be made on a trial version: %s' % (FAR, [(x.get('state'), x.get('by'), x.get('why')) for x in far.get('history', []) + [far]]))
    if [x for x in far.get('history', []) + [far] if x.get('state') == 'repair' and x.get('by') == 'reopen' and 'round' in str(x.get('why')) and 'cured on' in str(x.get('why'))]:
        bad.append('%s was closed by the round' % FAR)
    return bad


assert held('nopair') == [], held('nopair')
run = base / 'nopair'
re_, led, t = st(run, '5-reopen'), ledger(run), journal(run)
far, tr = led[FAR], re_['trials'][0]
lab = far['reopen_label']
assert lab['verdict'] == 'unlabelled' and lab['verify'] == 'seats' and lab['standin'] is False and lab['raised_by'] == 'label seat, author named none', lab
assert 'holds no view of this finding' in lab['no_check'] and re_['no_check'] == {FAR: lab['no_check']} and sorted(re_['items']) == sorted([FAR, ITEM]), (lab, re_['items'])
door = said(far)[0]
assert lab['no_check'] in door['why'] and any(x.get('by') == 'label' and x.get('state') == 'left' for x in far['history']), 'what the label seat said of it is kept in its history'
seats = [x for x in round_tasks(t) if x.startswith('reopencheck')]
assert seats and len(seats) == len(tr['checks'][ITEM]['votes']), (seats, tr['checks'])
# after the kept round the item is put to the version that goes on like every other item the round did not close
assert (far.get('restated') or {}).get('version') == going(run)['S1'] + 're1' and far['state'] in ('left', 'repair'), (far['state'], far.get('restated'))
if far['state'] == 'left':                          # (closed only by the check of the farm's frames at the scene's end, where this scene has one)
    assert far['open_reason']['class'] in ('upstream_not_offered', 'unverified', 'still'), far['open_reason']
print('nopair     %s is not ordered (%s); the round is ordered for %s alone, %d seat(s) asked, cured, kept; at the scene\'s end the item is %s by %s: %s'
      % (FAR, lab['no_check'][:200], ITEM, len(seats), far['state'], far['by'], ' '.join(str(far.get('why')).split())[:260]), flush=True)

run = base / 'alone'
untouched(run)
re_, far = st(run, '5-reopen'), ledger(run)[FAR]
assert re_['trials'] == [] and re_['items'] == re_['not_ordered'] == [FAR] and re_['ordered'] == [] and round_tasks(journal(run)) == [] and farm(run) == going(run), re_
assert not (run / 'reopen/r1').exists() and far['state'] == 'left' and far['by'] == 'reopen' and WORDS in far['why'], far
assert far['open_reason']['class'] == 'upstream_not_offered' and far['open_reason']['needs'] == ['data#ch:bob'] and WORDS in far['open_reason']['detail'], far['open_reason']
assert far['reopen_label']['order'] is False and far['reopen_label']['no_check'] and 'restated' not in far, far['reopen_label']
print('alone      the item nothing can check, alone: no round, no session, the data untouched; left by the round\'s door: %s' % far['why'][:200], flush=True)

run = base / 'pair'
re_, led, t = st(run, '5-reopen'), ledger(run), journal(run)
near, tr = led[NEAR], re_['trials'][0]
seats = [x for x in round_tasks(t) if x.startswith('reopencheck')]
assert FAR not in led and sorted(re_['ordered']) == sorted([NEAR, ITEM]) and re_['not_ordered'] == [] and re_['no_check'] == {} and tr['kept'] is True, (re_['ordered'], tr['why'])
assert sorted(tr['checks']) == sorted([NEAR, ITEM]) and all(c['outcome'] == 'cured' and c['votes'] for c in tr['checks'].values()), tr['checks']
near = credited(run, NEAR)                          # (closed on the answer of seats that are not the round's; the round's own answer beside it)
assert near['state'] == 'repair' and near['by'] == 'reopen' and set(near['round_cure']['by']) <= set(seats) and near['closing']['asked_of']['version'] == going(run)['S1'] + 're1', near
assert 'no_check' not in near['reopen_label'] and farm(run) == {sid: v + 're1' for sid, v in going(run).items()}, near['reopen_label']
print('pair       its twin at frames the lock\'s views hold: ordered, %d seat(s) asked of the new lock, cured, kept; closed on the answer of %d seat(s) that are not the round\'s'
      % (len(seats), len(near['closing']['by'])), flush=True)

lost = held('planted')
run = base / 'planted'
re_, led = st(run, '5-reopen'), ledger(run)
tr, = re_['trials']
assert lost and any('was not kept' in x for x in lost) and any('the round was ordered for' in x for x in lost), lost
assert sorted(tr['order']) == sorted([FAR, ITEM]) and tr['kept'] is False and tr['checks'][FAR]['outcome'] == 'unverified' and farm(run) == going(run), (tr['order'], tr['why'])
assert led[ITEM]['state'] == 'left' and led[ITEM]['open_reason']['class'] == 'unverified', led[ITEM]
print('planted    with the door planted open the round takes both, cannot check %s (%s), is not kept, and %s stays open although the seats saw it cured: '
      '%d of the assertions of nopair fail on it (%s)' % (FAR, tr['checks'][FAR]['reason'], ITEM, len(lost), '; '.join(lost)[:400]), flush=True)
print('reopen_door ok')
