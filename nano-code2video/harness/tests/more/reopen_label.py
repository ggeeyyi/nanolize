# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The label of a fix author ("this needs the data") is checked before a round is ordered (lanework/reopen.py,
labels() and label()). The check itself is another module (checks/closing.py, label_check). This test must hold in
a tree with that module and in a tree without it, so the stand-ins of the scene (_reopen_scene.py, environment
LABEL) put one function in its place, in the scheduler's own process: it answers in the form the module gives
(needs: the ids of what must change, reach: their kinds). Whole scenes, side by side.

  refused     a cure is in the reach of the shot: no round is ordered, nothing of the data is touched; the item
              goes back to the shot level, open, with the reason (it is not settled by the round)
  unchecked   the check ran and no seat answered: no round on an unverified label; the item says so
  two         upheld, and the cure needs the data and the set together: no round changes two lanes in this
              version; the item is left with both levels and the names
  plan        upheld, and the cure needs a value of the plan: that level is not reopened; left with the level
  upheld      upheld for the data alone: the round is ordered, and the record no longer says "stand-in"
The record of the round's decision is the item's `reopen_label`; the item's `label` is the other module's own.
A scene on the unchanged tree (reopen_scene.py) covers the case without any check: ordered, and marked.

An item a check raised with its reach (no author's label: `left`, reason class upstream_not_offered, `reach_by` the
check, `verify_by` the rule that shows its cure; here one without a shot, a test of the data itself):
  raised      the tree can make the check again on a trial version: the round is ordered for it without a label
              check and without a stand-in, the check is given the trial version and every new lock, it answers
              cured and says what it made again (the rule, its limits on both sides, what it read); the round is
              kept and the item is closed on the rule made again (`reopen.credit: rule`): no seat is asked, and
              the film's delivery record says so beside what the film lacks
  raisedstill the check answers "still there": the round is not kept, the item is left with that
  raisednew   the check shows the item's own test cured and another test of its list newly failed on the trial
              version: worse than the lock before; the round is not kept and the record names the test
  raisedno    the tree cannot make the check on a trial version (the program is hidden, as in a tree without
              it): no round, no session; the item says why and keeps what the check wrote into its reason
  raisedblind the program is there and cannot tell (its task leaves no report that answers its list; in a tree
              with drivers/proofrun.py `again` it is that program itself, whose task finds no report in this
              scene): unverified is never a pass: the round is not kept, the earlier version stays, the reason is
              in the round's record and in the item
A finding a look raised with its reach (open, `reach_by` not the author, no rule that shows its cure):
  looked      ordered without a label check and without a stand-in; the seats are asked of the new lock, as for a
              finding of a review; cured, kept; closed on the answer of seats that are not the round's
A finding the verify seats found still there, whose author named no reach, put to the label seat (the row of
checks/closing.py: left by `label`, `reach_by` "label seat, author named none", `needs`, no `verify_by`):
  seated      reach data: ordered like any finding with a reach that is not the author's word; the seats are asked
              of the new lock; cured, kept; closed on the answer of seats that are not the round's; what the label
              seat wrote stays in its history
  seatedtwo   reach data and set (a list): no round changes two lanes together; the item is not taken into the
              order and stays as the label seat left it"""
import hashlib
import json

from _revise import root, rj
from _reopen import ITEM, scenes, ended, journal, st, ledger, going, farm, round_tasks, close_tasks, credited, uncredited, untouched, standard

base = root('reopen_label')
ON = dict(reopen_rounds=1)
SAY = dict(refused=dict(verdict='refused', cure='a lamp of the shot', why='the weight is dark, not still: a lamp of the shot cures it'),
           unchecked=dict(verdict='unchecked', why='no seat answered within its minutes'),
           two=dict(verdict='upheld', needs=['data#ch:bob', 'set:BB'], reach=['data', 'set'], why='the weight is too small to read: its size is in the set and in the data'),
           plan=dict(verdict='upheld', needs=['plan#lens_mm'], reach='plan', why='the weight is too small in the frame: a longer lens than the plan allows'),
           upheld=dict(verdict='upheld', needs=['data#ch:bob'], reach='data', why='only another swing of the weight cures it'))
RAISED = 'proof:-:energy@data'
LOOKED = 'look:S1:drift'
SEAT = 'review:S1:sway'
CHECKS = dict(raised='nolabel proofitem again', raisedskip='nolabel proofitem again plantskipS2', raisedstill='nolabel proofitem again againstill', raisednew='nolabel proofitem again againnew',
              raisedno='nolabel proofitem noagain', raisedblind='nolabel proofitem againblind', looked='nolabel lookitem', seated='nolabel seatlabel', seatedtwo='nolabel seatlabel seattwo')
JOBS = {n: (base / n, dict(config=ON, more=dict(LABEL=json.dumps(say)))) for n, say in SAY.items()}
JOBS.update({n: (base / n, dict(config=ON, case=case)) for n, case in CHECKS.items()})
got = scenes(JOBS, width=13)
for n in JOBS:
    ended(base / n, *got[n])

for n in ('refused', 'unchecked', 'two', 'plan'):
    run = base / n
    untouched(run)
    re_, it = st(run, '5-reopen'), ledger(run)[ITEM]
    assert re_['trials'] == [] and re_['shots'] == {} and re_['items'] == [ITEM] and re_['standin_labels'] == [] and round_tasks(journal(run)) == [], (n, re_)
    assert farm(run) == going(run) and not (run / 'reopen/r1').exists(), n
    assert it['reopen_label']['verdict'] == SAY[n]['verdict'] and it['reopen_label']['order'] is False and it['reopen_label']['standin'] is False and it['reopen_label']['why'] == SAY[n]['why'], it['reopen_label']
    past = [x for x in it.get('history', [])] + [it]
    assert not [x for x in past if x.get('by') == 'reopen' and x.get('state') == 'repair'], n
    if n == 'refused':
        assert re_['returned'] == [ITEM] and re_['not_ordered'] == [] and it['reach'] == 'shot' and it['reach_by'] == 'label check', (re_, it)
        assert it['open_reason']['class'] == 'unexamined' and SAY[n]['why'] in it['open_reason']['detail'], it['open_reason']
        assert it['by'] != 'reopen' and 'data is fixed' not in str(it['why']), ('a refused label must not end as "left by the round" or "the data is fixed"', it['state'], it['by'], it['why'])
    elif n == 'unchecked':
        assert re_['returned'] == [] and re_['not_ordered'] == [ITEM] and it['reach'] == 'data' and it['open_reason']['class'] == 'unverified', (re_, it)
        assert 'unverified label' in it['open_reason']['detail'] and it['by'] != 'reopen', it
    elif n == 'two':
        assert re_['not_ordered'] == [ITEM] and it['state'] == 'left' and it['by'] == 'reopen' and 'the data and the set (data#ch:bob, set:BB)' in it['why'], it
        assert 'two lanes' in it['why'] and it['reopen_label']['levels'] == ['data', 'set'] and it['reach'] == 'data' \
            and it['open_reason'] == {'class': 'upstream_not_offered', 'detail': it['why'], 'needs': ['data#ch:bob', 'set:BB']}, it
    else:
        assert re_['not_ordered'] == [ITEM] and it['state'] == 'left' and it['by'] == 'reopen' and 'its cure needs the plan (plan#lens_mm)' in it['why'], it
        assert 'not reopened in a run' in it['why'] and it['reopen_label']['levels'] == ['plan'] and it['reach'] == 'plan' and it['open_reason']['needs'] == ['plan#lens_mm'], it
    assert 'label' not in it or 'order' not in it['label'], 'the round wrote its decision into the other module\'s field'
    print('%-10s no round; the item: %s by %s, reach %s, %s' % (n, it['state'], it['by'], it['reach'], json.dumps(it['open_reason'])[:200]), flush=True)

run = base / 'upheld'
re_, it = st(run, '5-reopen'), ledger(run)[ITEM]
assert re_['pending'] == [ITEM] and re_['standin_labels'] == [] and it['state'] == 'repair' and it['reopen_label']['verdict'] == 'upheld' and it['reopen_label']['needs'] == ['data#ch:bob'], (re_, it)
credited(run, ITEM)
assert it['reopen_label']['standin'] is False and it['reopen_label']['order'] is True and farm(run) == {sid: v + 're1' for sid, v in going(run).items()}
print('upheld     the round was ordered on a checked label and kept; nothing in the record says stand-in', flush=True)

# ---------------------------------------------------------------- an item a check raised with its reach
run = base / 'raised'
re_, it, t = st(run, '5-reopen'), ledger(run)[RAISED], journal(run)
tr, = re_['trials']
assert re_['items'] == re_['ordered'] == re_['cured'] == [RAISED] and re_['pending'] == [] and re_['standin_labels'] == [] and tr['kept'] and sorted(re_['shots']) == sorted(going(run)), re_
new = {v + 're1': rj(run / 's' / ('lock_%sre1' % v) / 'work/out/check/check.json')['blend_sha256'] for v in going(run).values()}      # the saved file of each new lock
c = tr['checks'][RAISED]
assert {k: c[k] for k in ('outcome', 'reason', 'votes', 'by', 'record')} == dict(outcome='cured', reason='the test "energy", made again on the trial version', votes=[],
                                                                                 by=['proof_data_trial1'], record='reopen/r1/proof_energy.json'), c
assert c['rule'] == 'proof' and c['limits'] == c['raised']['limits'] == dict(test='energy', tolerance=0.02, frames=[4, 9]) and c['raised']['record'] == 'proof_at/data/proof.json', c
assert c['about']['pins'] == new and c['about']['version'] == sorted(new) and len(new) == 2 and 'own' not in c and 'refused' not in c, c['about']
assert not [x for x in round_tasks(t) if x.startswith('reopencheck')], 'a picture seat was asked about a finding that a test shows'
lab = it['reopen_label']
assert lab['verdict'] == 'unlabelled' and lab['standin'] is False and lab['order'] is True and lab['raised_by'] == 'proof' and lab['verify_by']['test'] == 'energy', lab
assert it['state'] == 'repair' and it['by'] == 'reopen' and 'cured on' in it['why'] and it['closing']['by'] == ['proof_data_trial1'] and it['closing']['answer'] == 'cured', it
assert it['closing']['asked_of']['version'] == sorted(v + 're1' for v in going(run).values()) and it['evidence']['data_version'] == 2, it['closing']
# a finding of the data itself: the closing names EVERY lock the round made (the list is complete), each with its file, and the fingerprint of that map by its recipe
of = it['closing']['asked_of']
assert of['version'] == sorted(of['pins']) == sorted(row['name'] for row in tr['locks'].values()) and of['pins'] == new and len(tr['locks']) == len(going(run)), (of, sorted(tr['locks']))
assert of['pin'] == hashlib.sha256(json.dumps(of['pins'], sort_keys=True, separators=(',', ':')).encode('utf-8')).hexdigest(), of
# closed on the rule that raised it, made again: the closing says which rule, with which limits on both sides, of which file; no seat, and nothing waited
cl = it['closing']
assert it['reopen']['credit'] == 'rule' and not close_tasks(t) and 'No seat was asked' in it['why'], (it['reopen'], close_tasks(t))
assert 'margin' in cl and cl['margin'] is None and it['round_cure']['margin'] is None, ('a rule\'s report carries no margin: no seat was asked', cl)
# ... and the round's own answer is beside it, as on every item of a kept round: here the program's report, by its task (`round_cure.by`)
assert it['round_cure']['by'] == c['by'] == cl['by'] and it['round_cure']['answer'] == 'cured' and it['round_cure']['asked_of']['version'] == cl['asked_of']['version'] \
    and it['round_cure']['evidence']['record'] == 'reopen/r1/round.json' and 'limits' not in it['round_cure'], it['round_cure']
standard(run, RAISED, want=('closed_rule',))     # (where the tree has the ledger's standard for a round's item: it reads this as closed on the rule)
assert cl['rule'] == 'proof' == it['verify_by']['rule'] and cl['limits'] == cl['raised']['limits'] == c['limits'] and cl['raised']['record'] == c['raised']['record'] and cl['question'], cl
assert cl['asked_of']['pin'] == c['about']['pin'] and cl['asked_of']['pins'] == new and it['evidence']['record'] == 'reopen/r1/round.json' and it['evidence']['report'] == c['record'], (cl, it['evidence'])
told = rj(run / 'film/delivery.json')
assert told['reopen_rule']['items'] == [dict(id=RAISED, shot=None, rule='proof', by=['proof_data_trial1'], version=cl['asked_of']['version'], record='reopen/r1/round.json',
                                             report=c['record'])] and 'no seat was asked' in told['reopen_rule']['what'] and 'the program\'s own report with the same list and contract' in told['reopen_rule']['what'], told.get('reopen_rule')
assert RAISED not in json.dumps(told['lacks']) and 'reopen_rule' not in told['lacks'], 'a finding closed on its rule is named among what the film lacks'
assert 'the data itself: every shot' in (run / 'reopen/r1/ORDERS.md').read_text() and farm(run) == {sid: v + 're1' for sid, v in going(run).items()}
print('raised     ordered without a label check, the check made again on the trial version and the new locks: cured, kept; closed on the rule made again (%s, limits %s on '
      'both sides, of %s), and the delivery record says so beside what the film lacks' % (cl['rule'], json.dumps(cl['limits']), cl['asked_of']['version']), flush=True)

# THE FACT the credit of a finding of the data itself rests on: in a kept round of the data EVERY lock in use is made again (each lock is
# given the whole data), so the locks the report read are every lock in use and the list of the closing names every version that goes on
before, after = going(run), farm(run)
assert sorted(tr['locks']) == sorted(before) == sorted(after) and len(before) == 2, ('a kept round of the data did not make every lock in use again', sorted(tr['locks']), before)
assert {sid: row['replaces'] for sid, row in tr['locks'].items()} == before and {sid: row['name'] for sid, row in tr['locks'].items()} == after, (tr['locks'], before, after)
assert of['version'] == sorted(after.values()) and sorted(c['about']['read']['locks']) == sorted(after), ('the list of the closing is not every version that goes on', of['version'], after)
print('raised     the fact: the kept round made every lock in use again (%s -> %s), and the list of the closing is every version that goes on'
      % (' '.join(sorted(before.values())), ' '.join(of['version'])), flush=True)

# ... and the plant of that fact (a CONSTRUCTED state: the selection reads, for S2, the set in use, so the lock of S2 goes on as it is). The report
# read the one new lock; the finding is of the data itself, and the lock of S2 is not in the report: no credit, the round is not kept, in the
# words of the ledger's standard. The day a lane of the tree gives a shot part of the data, the row `the fact` above fails and says so
run = base / 'raisedskip'
untouched(run)
re_, it, t = st(run, '5-reopen'), ledger(run)[RAISED], journal(run)
tr, = re_['trials']
c, stood = tr['checks'][RAISED], going(run)['S2']
WORDS = '%s goes on too, and the report is not about it' % stood
assert sorted(tr['locks']) == ['S1'] and tr['kept'] is False and re_['shots'] == {} and re_['cured'] == [] and farm(run) == going(run), (sorted(tr['locks']), tr['why'])
assert (c['outcome'], c['own']) == ('unverified', 'cured') and c['refused'] == 'of %sre1: %s' % (going(run)['S1'], WORDS) and 'rule' not in c and 'about' not in c, c
assert (it['state'], it['by'], it['open_reason']['class'], it['reopen']['decision']) == ('left', 'reopen', 'unverified', 'reverted') and WORDS in it['why'] and 'closing' not in it, it
assert rj(run / 'data/choice.json').get('version', 1) == 1 and not [x for x in round_tasks(t) if x.startswith(('reopencheck', 'reopenclose'))], 'the data changed, or a seat was asked'
standard(run, RAISED, never=('closed_rule', 'closed_evidence', 'one_seat_check'))      # (the ledger's standard, where the tree has it: no closing either)
print('raisedskip the plant: the round made the lock of S1 again and %s went on as it was; the program says cured of the one new lock: no credit ("%s"), the round is '
      'not kept, the item is left unverified' % (stood, c['refused']), flush=True)

run = base / 'raisedstill'
untouched(run)
re_, it = st(run, '5-reopen'), ledger(run)[RAISED]
tr, = re_['trials']
assert tr['kept'] is False and 'still there' in tr['why'] and re_['shots'] == {} and re_['cured'] == [] and farm(run) == going(run), re_
assert it['state'] == 'left' and it['by'] == 'reopen' and it['open_reason']['class'] == 'still' and it['reopen']['decision'] == 'reverted', it
# the program's TASK ended well (rc 0: it ran) and its report says the item's own test is still there: the stage goes by what the
# report says of that test, never by the end of the task. No closing, no credit
by, = tr['checks'][RAISED]['by']
END = json.loads((run / 'q' / 'done' / (by + '.json')).read_text())
assert END['rc'] == 0 and not END.get('lost') and tr['checks'][RAISED]['outcome'] == 'still there' and 'closing' not in it and it['reopen'].get('credit') != 'rule', (END, tr['checks'][RAISED], it)
print('raisedstill the check still fails on the trial version, in a report whose task (%s) ended with rc 0: the round is not kept, the item is left with that, '
      'no closing' % by, flush=True)

run = base / 'raisednew'
untouched(run)
re_, it = st(run, '5-reopen'), ledger(run)[RAISED]
tr, = re_['trials']
c = tr['checks'][RAISED]
assert tr['kept'] is False and c['outcome'] == 'worse' and c['own'] == 'cured' and c['newly_failed'] == ['program'] and 'program' in tr['why'], (tr['why'], c)
assert re_['shots'] == {} and re_['cured'] == [] and farm(run) == going(run) and it['state'] == 'left' and it['open_reason']['class'] == 'worse', (re_, it)
print('raisednew  the item\'s own test is cured on the trial version and another test of the same check newly fails: worse, not kept (%s)' % c['newly_failed'], flush=True)

run = base / 'raisedno'
untouched(run)
re_, it = st(run, '5-reopen'), ledger(run)[RAISED]
assert re_['trials'] == [] and re_['items'] == re_['not_ordered'] == [RAISED] and re_['ordered'] == [] and re_['standin_labels'] == [] and round_tasks(journal(run)) == [], re_
assert it['state'] == 'left' and it['by'] == 'reopen' and 'kept unverified: no round is ordered for it' in it['why'] and 'proof data energy' in it['why'], it['why']
assert it['open_reason']['class'] == 'upstream_not_offered' and it['open_reason']['rule'] == 'proof' and it['reopen_label']['order'] is False, it
assert it['history'][-1]['by'] == 'proofrun', 'what the check said of it is kept in its history'
print('raisedno   no program makes the check on a trial version: no round and no session; the item says so and keeps the check\'s reason', flush=True)

run = base / 'raisedblind'
untouched(run)
re_, it, t = st(run, '5-reopen'), ledger(run)[RAISED], journal(run)
tr, = re_['trials']
c = tr['checks'][RAISED]
assert re_['ordered'] == [RAISED] and tr['kept'] is False and c['outcome'] == 'unverified' and c['reason'] and 'could not be checked' in tr['why'] and c['reason'] in tr['why'], (tr['why'], c)
assert sorted(tr['locks']) == sorted(going(run)) and [x for x in round_tasks(t) if x.startswith('lock_')], 'the trial locks were not made before the check was asked'
assert re_['shots'] == {} and re_['cured'] == [] and farm(run) == going(run), re_
assert it['state'] == 'left' and it['by'] == 'reopen' and it['open_reason']['class'] == 'unverified' and it['reopen']['decision'] == 'reverted' and c['reason'] in it['why'], it
print('raisedblind the check made again could not tell (%s): unverified is no pass: the round is not kept, the earlier version stays' % c['reason'][:120], flush=True)

run = base / 'looked'
re_, it, t = st(run, '5-reopen'), ledger(run)[LOOKED], journal(run)
tr, = re_['trials']
seats = [x for x in round_tasks(t) if x.startswith('reopencheck')]
assert re_['items'] == re_['ordered'] == re_['pending'] == [LOOKED] and re_['cured'] == [] and re_['standin_labels'] == [] and tr['kept'] and seats, (re_, seats)
lab = it['reopen_label']
assert lab['verdict'] == 'unlabelled' and lab['verify'] == 'seats' and lab['standin'] is False and lab['order'] is True and lab['raised_by'] == 'look', lab
it = credited(run, LOOKED)
assert it['state'] == 'repair' and it['by'] == 'reopen' and sorted(it['round_cure']['by']) == sorted(seats) and it['closing']['asked_of']['version'] == going(run)['S1'] + 're1', it
assert 'label' not in it, 'a label was written for a finding no author labelled'
print('looked     a finding of a look with its reach: ordered on the field reach_by, %d seat(s) asked of the new lock, cured, kept; closed on the answer of seats that are not '
      'the round\'s (%s)' % (len(seats), ' '.join(it['closing']['by'])), flush=True)

run = base / 'seated'
re_, it, t = st(run, '5-reopen'), ledger(run)[SEAT], journal(run)
tr, = re_['trials']
seats = [x for x in round_tasks(t) if x.startswith('reopencheck')]
assert re_['items'] == re_['ordered'] == re_['pending'] == [SEAT] and re_['cured'] == [] and re_['standin_labels'] == [] and tr['kept'] and seats, (re_, seats)
lab = it['reopen_label']
assert lab['verdict'] == 'unlabelled' and lab['verify'] == 'seats' and lab['order'] is True and lab['raised_by'] == 'label seat, author named none' and lab['needs'] == ['data#ch:bob'], lab
it = credited(run, SEAT)
assert it['state'] == 'repair' and it['by'] == 'reopen' and sorted(it['round_cure']['by']) == sorted(seats) and it['closing']['asked_of']['version'] == going(run)['S1'] + 're1', it
assert [x for x in it['history'] if x.get('by') == 'label' and x.get('state') == 'left'], 'what the label seat said of it is kept in its history'
print('seated     a finding the label seat left with reach data: ordered, %d seat(s) asked of the new lock, cured, kept; closed on the answer of seats that are not the '
      'round\'s (%s)' % (len(seats), ' '.join(it['closing']['by'])), flush=True)

run = base / 'seatedtwo'
untouched(run)
re_, it = st(run, '5-reopen'), ledger(run)[SEAT]
assert re_['trials'] == [] and re_['items'] == [] and round_tasks(journal(run)) == [] and farm(run) == going(run), re_
assert it['state'] == 'left' and it['by'] == 'label' and it['reach'] == ['data', 'set'] and it['open_reason']['class'] == 'upstream_not_offered' and 'reopen_label' not in it, it
print('seatedtwo  the label seat named the data and the set: no round is ordered, the item stays as the seat left it', flush=True)
print('reopen_label ok')
