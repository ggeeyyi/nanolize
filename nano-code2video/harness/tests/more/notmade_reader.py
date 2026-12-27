# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A record that a check was not made, taken back, before the reader of its closing (checks/closing.py, config
`closure_standard`). The reader asks two things of such a closing. WHAT was looked at (closing.carried_on): a cure
that was seen on something the delivered version was built from counts only when the closing names that thing by its
hash, `asked_of.pin`, and the records of the delivered version name the same hash. And, where the reader has that
question (closing.rule_task with `by`), WHO looked: on a note that none of the scheduler's own rules settled, the
name after "rule:" is a program's task of the run that ended with a report.

This test needs that reader. On a tree without it, it says "not run: no reader in this tree" and ends with an exit
code that is no pass: nothing about the reader is shown there.

One stand-in scene with `checks_record` and `closure_standard: "act"` in which both saves of S1 end with rc 1 (as in
notmade_scene.py) and every comparison of S2 is made. Then, on the records that this scene wrote:

1  the scene's own records (S1): open with a reason of the standard's list; no seat was asked about them, nor about
   any item "unobserved".
2  take-backs.
   b  ON THE OPERATOR'S ROAD, by a run of its own with two real starts (_notmade.hand_road: the first start loses
      the two saves of S1 and is killed inside stage 2, an operator's hand moves the two failed tasks aside, the
      second start measures the integration of S1 and the scheduler itself takes the record back; this test calls
      nothing of notmade there): the closing names the first shard of that measurement, a task the second start
      handed out and ended, and the hash that the records of the delivered version of S1 name as what it was built
      from: carried, a closing by a rule, and the standard that acted at the end of that run left the note a note.
      A lock's take-back on that road is NOT MADE (it needs a loss and a hand inside the fix stage).
   The other rows are of versions of S2 in the first scene, and their losses are MADE UP by the test (no start of a
   scene makes a lost check again: notmade_scene.py, case G). Their subject is what the reader does with the form of
   the closing; the records, the hashes, the chain and every task they name are the scene's own, and the test seats
   no task. Each of their lines says MADE UP.
   a  by a check of ANOTHER version (the record of the integration, with the look's record and the look's hash,
      which the delivered version was built from too): notmade.made() takes nothing back, the record is as it
      was, and the standard still calls it open.
   g  of the SAME version, with the hash that the records of the delivered version name as what it was built
      from, and the first shard of its measurement: carried (closing.carried_on says so and names the tie), a
      closing by a rule.
   c  of the lock of the delivered version itself: a closing by a rule.
   d  of the same version with another hash (the set was assembled again since): not followed.
   e  of a version that the delivered one was not built from (the lock of the candidate that lost): not followed.
   f  of a version the delivered one was built from, with the right hash, by a caller that names NO task (the
      closing is the rule's word alone, "rule:notmade"): the tie holds, and a reader that asks who looked does not
      follow it. The record arrived after the scene's end; the note is signed by notmade, whoever had left the
      item, so the reader does ask.
3  the scene's own record of S1's integration, which was never measured: it has no file and no shard to name, so a
   take-back of it (MADE UP: nothing measured it) carries no pin and no task and is not followed."""
import inspect
import json
import sys

from _revise import tree, rj

if not (tree / 'checks' / 'closing.py').is_file():
    sys.exit('not run: no reader in this tree (checks/closing.py is not there). This is no pass.')
import c2vtree  # noqa: E402,F401
import closing  # noqa: E402
import notmade  # noqa: E402

if not callable(getattr(closing, 'carried_on', None)):
    sys.exit('not run: no reader in this tree (checks/closing.py has no carried_on). This is no pass.')
from _notmade import record, stands, built_from, taken_back, lost, where, lacks, first_shard, rule_words, behind, hand_road  # noqa: E402

ASKS = callable(getattr(closing, 'rule_task', None)) and 'by' in inspect.signature(closing.rule_task).parameters      # the reader asks who looked


def worth(run, fid):
    return next(r for r in closing.classify(run) if r['id'] == fid)


def item(run, fid):
    return next(x for x in rj(run / 'findings.json')['items'] if x['id'] == fid)


# ---------------------------------------------------------------- 1: the scene's own records stand before the standard
run, items, mine, seats, n, of = stands('standard', dict(closure_standard='act'))
kinds = {r['id']: r['kind'] for r in closing.classify(run)}
assert all(closing.not_made(x) and kinds[x['id']] == 'open_reason' for x in mine.values()), [(k, kinds[k]) for k in mine]
assert n == 0, 'with closure_standard "act" a seat was asked about %d of the %d items "unobserved"' % (n, of)
now = closing.delivered(run)['S2']
_, chain = built_from(run, 'S2', now)
assert list(chain)[-1] == 'integration' and all(chain[k] and chain[k] == record(run, k, 'S2')['sha256'] for k in chain), (now, chain)
print('The scene\'s own records are open with a reason of the standard\'s list; no seat was asked about them (%d items "unobserved" beside '
      'them). S2 goes on as %s: lock_%s <- %s.' % (of, now, now, ' <- '.join(chain)))

# ---------------------------------------------------------------- 2a: a check of another version takes nothing back
made_up = lost(run, 'integration', 'S2')
fid = made_up['id']
was, before = item(run, fid), worth(run, fid)
assert was['state'] == 'left' and was['version'] == 'integration' and closing.not_made(was) and before['kind'] not in closing.CLOSED, (was, before)
other = notmade.made(run, 'compose', 'S2', 'composition of integration', 'look', [where('look', 'S2')], pin=record(run, 'look', 'S2')['sha256'],
                     task=first_shard(run, 'look', 'S2'))
assert other is None and item(run, fid) == was, (other, item(run, fid))
assert worth(run, fid) == before, (worth(run, fid), before)                                  # the reader reads what it read before: no closing
print('MADE UP (the loss, left by %s): a check of another version (the look, with its own record, hash and shard) does not take the record of the '
      'integration back: it stands as it was.' % was['by'])

# ---------------------------------------------------------------- 2g: of the same version, with the hash the delivered version was built from
back, rel = taken_back(run, 'integration', 'S2', lose=False)
c = back['closing']
names = behind(run, c)
assert back['id'] == fid and back['state'] == 'note' and c['asked_of'] == dict(version='integration', proof=None, pin=chain['integration']), back
assert c['by'] == 'rule:' + names[0] and rule_words(c) == 'notmade' and back['by'] in ('notmade', 'intake'), back
holds, tie = closing.carried_on(run, 'S2', 'integration', now, c['asked_of'])
assert holds is True and tie == dict(version=now, of='integration', pin=chain['integration'], record=rel), (holds, tie)
w = worth(run, fid)
assert w['kind'] == 'closed_rule' and w['record']['closing']['by'] == 'rule:' + names[0] and w['record']['closing']['evidence'] == [rel], w
assert w['record'].get('built_from', tie) == tie, w
print('MADE UP (the loss): the same version, with the hash that the records of %s name as its integration and the task %s of the scene: carried, '
      'a closing by a rule (%s).' % (now, names[0], tie['pin'][:12]))

# ---------------------------------------------------------------- 2c: the lock of the delivered version itself
back, rel = taken_back(run, 'lock_' + now, 'S2')
names = behind(run, back['closing'])
assert back['closing']['by'] == 'rule:' + names[0] and closing.carried_on(run, 'S2', 'lock_' + now, now, back['closing']['asked_of']) == (True, None), back
assert worth(run, back['id'])['kind'] == 'closed_rule', worth(run, back['id'])
lock_task = names[0]

# ---------------------------------------------------------------- 2d: the same version, another hash
twin, _ = taken_back(run, 'look', 'S2', pin='0' * 64)
behind(run, twin['closing'])
holds, why = closing.carried_on(run, 'S2', 'look', now, twin['closing']['asked_of'])
assert twin['closing']['asked_of']['pin'] == '0' * 64 != chain['look'] and holds is False and 'made again since' in why, (twin, holds, why)
assert worth(run, twin['id'])['kind'] == 'note_not_followed', worth(run, twin['id'])

# ---------------------------------------------------------------- 2e: a version that the delivered one was not built from
others = sorted(p.parent.name for p in (run / 'compose/shots').glob('lock_S2*/S2.json') if p.parent.name not in chain and p.parent.name != 'lock_' + now)
assert others and record(run, others[0], 'S2').get('sha256'), (others, sorted(chain))
side, _ = taken_back(run, others[0], 'S2')
behind(run, side['closing'])
holds, why = closing.carried_on(run, 'S2', others[0], now, side['closing']['asked_of'])
assert side['closing']['asked_of']['pin'] == record(run, others[0], 'S2')['sha256'] and holds is False, (side, holds, why)
assert worth(run, side['id'])['kind'] == 'note_not_followed', worth(run, side['id'])
print('MADE UP (the losses; every task named is the scene\'s own): the lock of %s itself, by its shard %s: a closing by a rule. Another hash under '
      'the same name (the look): not followed. A version that %s was not built from (%s): not followed.' % (now, lock_task, now, others[0]))

# ---------------------------------------------------------------- 2f: the right version and hash, and no task named
mid = next((k for k in chain if k not in ('integration', 'look') and not k.startswith('lock_')), None)
assert mid and record(run, mid, 'S2')['sha256'] == chain[mid], (mid, chain)
made_up = lost(run, mid, 'S2')
noted, rel = taken_back(run, mid, 'S2', lose=False, task=None)
c = noted['closing']
holds, tie = closing.carried_on(run, 'S2', mid, now, c['asked_of'])
w = worth(run, noted['id'])
print('2f, as it is read: %s' % json.dumps(dict(left_by=made_up['by'], by=noted['by'], closing=c, carried=[holds, tie], kind=w['kind'],
                                                reason=(w.get('record') or {}).get('open_reason')), sort_keys=True))
assert c['by'] == 'rule:notmade' and 'rule_words' not in c and 'rule' not in c and c['asked_of']['pin'] == chain[mid] and holds is True, (c, holds, tie)
assert noted['by'] in ('notmade', 'intake') and (noted['by'] != 'notmade' or noted['left_by'] == made_up['by']), (noted, made_up)
if ASKS:
    assert w['kind'] == 'note_not_followed' and 'rule:notmade' in w['record']['open_reason']['detail'], w
    print('MADE UP (the loss, left by %s): a take-back of %s with the right hash that names no task ("rule:notmade"), on a note signed by %s: the tie '
          'holds and the reader does not follow it: %s' % (made_up['by'], mid, noted['by'], w['record']['open_reason']['detail'][:300]))
else:
    print('MADE UP (the loss, left by %s): a take-back of %s with the right hash that names no task ("rule:notmade"): the tie holds. NOT MADE: what a '
          'reader that asks who looked makes of it (the reader of this tree does not ask: closing.rule_task has no `by`); it reads %s.'
          % (made_up['by'], mid, w['kind']))

# ---------------------------------------------------------------- 3: the scene's own record of an assembly that was never measured
assert 'sha256' not in record(run, 'integration', 'S1') and first_shard(run, 'integration', 'S1') is None
lone, _ = taken_back(run, 'integration', 'S1', lose=False)
assert lone['id'] == 'compose:S1:not_made_composition_of_integration' and 'pin' not in lone['closing']['asked_of'] and lone['closing']['by'] == 'rule:notmade', lone
w = worth(run, lone['id'])
assert w['kind'] == 'note_not_followed', w
print('MADE UP (the take-back: nothing measured it): the integration of S1 was never measured: a take-back of its record has no file and no shard '
      'to name, carries no pin and no task, and is not followed: %s' % w['record']['open_reason']['detail'][:300])

# ---------------------------------------------------------------- 2b: on the operator's road, by a run of its own (played last: two more starts)
run2, first2, after2, calls2 = hand_road('hand', dict(closure_standard='act'))
c2, integ2, rel2 = after2.get('closing') or {}, record(run2, 'integration', 'S1'), where('integration', 'S1')
now2 = closing.delivered(run2)['S1']
_, chain2 = built_from(run2, 'S1', now2)
w2 = worth(run2, after2['id'])
print('2b, as the run left it: %s' % json.dumps(dict(state=after2['state'], by=after2.get('by'), left_by=after2.get('left_by'), was_by=first2.get('by'), closing=c2,
                                                    goes_on=now2, chain=chain2, kind=w2['kind'], reason=(w2.get('record') or {}).get('open_reason'),
                                                    delivery_says=(lacks(run2).get('checks') or {}).get('what'),
                                                    took=[x for x in calls2 if x['took']]), sort_keys=True))
names2 = behind(run2, c2)
assert after2['state'] == 'note' and after2['after'] == 'cured' and after2['by'] in ('notmade', 'intake') and first2['by'] in ('notmade', 'intake'), after2
assert c2['by'] == 'rule:' + names2[0] and names2[0].startswith('compose_integration_S1_') and rule_words(c2) == 'notmade' and c2['evidence'] == [rel2], c2
assert chain2.get('integration') == integ2['sha256'] and c2['asked_of'] == dict(version='integration', proof=None, pin=integ2['sha256']), (chain2, c2)
holds, tie2 = closing.carried_on(run2, 'S1', 'integration', now2, c2['asked_of'])
assert holds is True and tie2 == dict(version=now2, of='integration', pin=chain2['integration'], record=rel2), (holds, tie2)
assert w2['kind'] == 'closed_rule' and w2['record']['closing']['by'] == c2['by'] and w2['record'].get('built_from', tie2) == tie2, w2
took = [x for x in calls2 if x['took']]
assert len(took) == 1 and took[0]['task'] == names2[0] and took[0]['on_disk'][0]['there'] and took[0]['on_disk'][0]['sha256'] == integ2['sha256'], took
assert 'checks' not in lacks(run2), lacks(run2)       # the standard acted at the end of that run and the note stood: no check is said to be missing
print('ON THE OPERATOR\'S ROAD (two real starts; between them the two failed saves of S1 moved aside by hand, which no program of the tree does): the '
      'scheduler took the record of S1\'s integration back itself; the closing names %s, a task the second start handed out and ended, and the hash '
      '%s that the records of %s (lock_%s <- %s) name as its integration: carried, a closing by a rule; the standard that acted at the end of that '
      'run left the note a note (by %s).' % (names2[0], tie2['pin'][:12], now2, now2, ' <- '.join(chain2), after2['by']))
print('NOT MADE on the operator\'s road: a lock\'s take-back (it needs a loss and a hand inside the fix stage, which this test does not play); '
      'row 2c is of a MADE UP loss.')
print('notmade_reader ok')
