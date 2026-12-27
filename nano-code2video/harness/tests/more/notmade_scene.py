# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A check that was lost for a reason of the machine, on a whole stand-in scene with `compose` and `closure`.

The play is the scene that showed it (two tasks that save the assembled set of S1 for the composition check end
with rc 1: the scene's own code asked for a device that a task without a GPU does not have), with made-up things.

B  without `checks_record` (the default): as it was. The log has two lines "rejecting evidence ... task exit", the
   comparisons of the integration and of the set are recorded as items of kind `unobserved` without a cause, the one
   that says "Incomplete earlier comparisons" is put to the triage seat among the findings of the pictures, and the
   delivery record says nothing of a check that was not made.
A  `checks_record: true` (and `compose_save_no_device: true`, which here only changes the command line: the stand-in
   task fails all the same, as a save does for any other reason of the machine): each comparison that was not made
   is an item of kind "not checked" that stands from its first moment, with the task, how it ended, what it said
   last and what would be needed; no triage seat is asked about it; the delivery record and the scene's last line
   name it. S2, whose saves ended well, has none.
C  the same with `closure: "act"` (what a seat takes for a fault goes to the shot's fix session): the records stand
   as in A, no seat is asked, and no author is handed one as a note.
F  a candidate's lock task ends with rc 1 (one of the checks that are told through the same record with one line
   at the place that reads the task): an item of scope "candidate", which stands; the film is made of the other
   candidate, and the delivery record counts the item apart from the checks of the film.
G  a REAL second start. The first start is killed just before the record of stage 2 is written, after the two
   saves ended with rc 1 and the record that the comparison was not made was written. The second start, on a
   machine that would no longer fail them, makes stage 2 again: the two tasks are not handed out again (a task
   that has a record in q/done never is, lib.submit), the comparison is again not made, and the record stands,
   once. So a check that was lost to a failed or lost task is never "made after all" in the same run, and
   nothing may take its record back.
H  what a take-back carries (notmade.made, which compose.state() calls when a version is measured in full and a
   record of it still stands): the name of the version, the check's own record, `asked_of.pin`, the sha256 of the
   file that was measured, as that record states it, and after "rule:" the task whose report the record was made
   of (the first shard of the measurement; the record lists every shard with the sha256 of its report). The loss
   is MADE UP here, of a version the scene did measure (the integration of S2, whose saves ended well); the
   record, the hash and the task are the scene's own. G says why the scene itself cannot play one. The
   pin is the hash that the records of the version of S2 that goes on name as what it was built from (the chain
   `previous` + `before_sha256` of the composition records).
J  a shard of the comparison itself does not return (the task that measures the integration of S2 ends with rc
   1, after the saves ended well): the version's record names the frames that were not measured and the task, and
   one item stands for it.
D  where the tree has the ledger's intake (`intake: true`): the records stand as in A, as the intake's items. This
   case only runs on a tree that has checks/intake.py; elsewhere a line says that it was not run.
K  the one road on which a record IS taken back, with two real starts and nothing made up but AN OPERATOR'S HAND
   between them, which no program of the tree has: the first start loses the two saves of S1 and is killed inside
   stage 2; the journal, the end record and the folder of the two failed tasks are moved aside (as redo.py moves
   the tasks of a stage it makes again); the second start hands them out anew, measures the integration of S1, and
   compose.state() takes the record back by itself. The closing names the first shard of that measurement, a
   program's task that the second start handed out and ended; the record it names as evidence was on disk, whole,
   when the closing was written, and lists every shard with the sha256 of its report; the note is signed by this
   module (or by the ledger's intake where the tree has it); nothing stands at the end and the delivery record
   has no row of it. A lock's take-back on this road is NOT MADE (it needs a loss and a hand inside the fix stage).

What the reader of a closing makes of a take-back (checks/closing.py, config `closure_standard`) is not here: it is
tests/more/notmade_reader.py, which is no pass on a tree without that reader."""
import json

from _revise import tree, rj

from _notmade import BASE, FAIL, root, start, scene, lacks, record, stands, built_from, taken_back, where, first_shard, rule_words, behind, hand_road
from _notmade import lost as loss      # (case F has a name `lost` of its own)

# ---------------------------------------------------------------- B: as it was
run, items, asked, log = scene('off', BASE, FAIL)
for t in FAIL['fail']:
    assert 'rejecting evidence %s task exit' % t in log, log[-3000:]
    assert rj(run / 'q/done' / (t + '.json'))['rc'] == 1 and 'C2V_NO_RENDER' not in rj(run / 'tasks' / (t + '.json'))['cmd']
assert not any(x.get('kind') == 'not checked' for x in items.values()) and 'NOT MADE' not in log
integ, look = record(run, 'integration'), record(run, 'look')
assert not integ['complete'] and not integ['shards'] and 'not_made' not in integ and look.get('no_baseline') and 'not_made' not in look, (integ, look)
unobserved = [x for x in items.values() if x['source'] == 'compose' and x['shot'] == 'S1' and x.get('kind') == 'unobserved']
assert unobserved and not any('compose_save' in x['text'] or 'CUDA' in x['text'] for x in unobserved), unobserved      # none names the cause
carried = [x for x in unobserved if 'Incomplete earlier comparisons: integration, look' in x['text']]
assert carried and any(x['id'] in asked for x in carried), (carried, asked)                # a judge of pictures is asked whether it is a fault
said = lacks(run)
assert 'checks' not in said and not any('not made' in str(v) for v in said.values()), said
before = dict(items=len(items), asked=len(asked), carried=len(carried))
print('Without checks_record: two saves of S1 end with rc 1, %d items say "unobserved" and none says why, the triage seat is asked about %d '
      'of them, and the delivery record says nothing of a check that was not made.' % (len(unobserved), sum(x['id'] in asked for x in unobserved)))

# ---------------------------------------------------------------- A: the record
run, items, asked, log = scene('on', dict(BASE, checks_record=True, compose_save_no_device=True), FAIL)
for t in FAIL['fail']:
    assert 'rejecting evidence %s task exit' % t in log and ' C2V_NO_RENDER=1 blender -b ' in rj(run / 'tasks' / (t + '.json'))['cmd']
assert all('C2V_NO_RENDER' not in rj(p)['cmd'] for p in (run / 'tasks').glob('*.json') if not p.name.startswith('compose_save_') and 'cmd' in rj(p))
made = {k: x for k, x in items.items() if x.get('kind') == 'not checked'}
head = made['compose:S1:not_made_composition_of_integration']
assert set(x['shot'] for x in made.values()) == {'S1'} and all(x['source'] == 'compose' for x in made.values()), made      # S2 lost nothing
assert head['state'] == 'left' and head['by'] in ('notmade', 'intake') and head['open_reason']['class'] == 'unverified' and 'history' not in head, head
assert head['task'] == 'compose_save_integration_S1' and head['cause'] == 'task:compose_save_integration_S1' and head['version'] == 'integration', head
for word in ('compose_save_integration_S1', 'compose_save_builders_S1', 'exit 1', 'RuntimeError: no CUDA device found', 'the saved assembly of the set before it'):
    assert word in head['why'], (word, head['why'])
assert head['because'] == 'program' and 'q/done/compose_save_integration_S1.json' in head['evidence'] and any(e.endswith('out/build.log') for e in head['evidence']), head
assert head['needs'] == ['the task compose_save_integration_S1 to end well'] and head['question'] == 'composition of integration', head
# the comparison of the set with the integration that was never measured: an item of its own, or (an install with the
# ledger's intake) counted on the item of the same cause
other = made.get('compose:S1:not_made_composition_of_look')
if other is None:
    assert int(head.get('count') or 1) == 2 and len(made) == 1, made
else:
    assert other['state'] == 'left' and other['task'] == 'compose_save_integration_S1' and other['because'] == 'input' and len(made) == 2, made
    assert 'no saved assembly of integration to compare with' in other['why'] and 'exit 1' in other['why'], other
integ, look = record(run, 'integration'), record(run, 'look')
assert [r['task'] for r in integ['not_made']] == ['compose_save_integration_S1', 'compose_save_builders_S1'] and len(look['not_made']) == 1, (integ, look)
assert not any(k in asked for k in made), (made, asked)                                   # no seat was asked about a check that was not made
assert all(x.get('by') in ('notmade', 'intake') for x in made.values())                    # and none settled one
assert log.count('NOT MADE:') == 2 and 'composition integration S1 NOT MADE: the measurement of version integration: the task compose_save_integration_S1' in log, log[-3000:]
row = lacks(run)['checks']
assert row['what'] == '2 checks that the scene was asked to make were not made' and row['ids'][0] == head['id'], row
assert 'composition of integration (S1)' in row['why'] and 'no CUDA device found' in row['why'], row
last = [l for l in log.splitlines() if 'THIS SCENE LACKS' in l]
assert last and '2 checks that the scene was asked to make were not made' in last[-1], log[-2000:]
# everything else of the scene is as in B: the same findings of the checks, the same records of the versions
rest = sorted(k for k in items if k not in made)
assert len(rest) == before['items'], (len(rest), before)
for tag in ('integration', 'look', 'round2'):
    a, b = record(run, tag), record(root / 'off', tag)
    for k in ('complete', 'fatal', 'missed', 'coverage', 'findings', 'warnings'):
        assert a.get(k) == b.get(k), (tag, k, a.get(k), b.get(k))
print('With checks_record: %d item(s) of kind "not checked" stand with the task, its end and its last words; no seat was asked about them; '
      'the delivery record and the last line of the scene name them; every other finding is as without the key.' % len(made))


run, items, mine, seats, n, of = stands('act', dict(closure='act'))
print('closure "act": the %d record(s) stand; the seats %s were asked about other findings (%d of the %d items "unobserved" among them) and '
      'about none of the records; no note of them went to an author.' % (len(mine), ', '.join(seats) or '(none)', n, of))
# ---------------------------------------------------------------- F: another check through the same record
locks = sorted(p.stem for p in (root / 'off' / 'tasks').glob('lock_S2?.json'))
assert len(locks) >= 2, sorted(p.stem for p in (root / 'off' / 'tasks').glob('lock_*.json'))
lost = locks[-1]
run, items, asked, log = scene('cand', dict(BASE, checks_record=True, min_shot_authors=1), dict(fail=[lost]))     # one author's version is enough to go on
mine = [x for x in items.values() if x.get('kind') == 'not checked']
assert len(mine) == 1, mine
it = mine[0]
assert it['source'] == 'lock' and it['shot'] == 'S2' and it['task'] == lost and it['version'] == lost[5:] and it.get('scope') == 'candidate', it
assert it['state'] == 'left' and it['open_reason']['class'] == 'unverified' and 'exit 1' in it['why'] and it['id'] not in asked, it
row = lacks(run)['checks']
assert row['what'] == '1 check of candidates and versions that are not in the film was not made' and row.get('others') == 1 and not row.get('ids'), row
print('A candidate\'s lock task (%s) ends with rc 1: one item of scope "candidate" stands (%s); the delivery record counts it apart: "%s".'
      % (lost, it['id'], row['what']))

# ---------------------------------------------------------------- G: a real second start does not make the lost check again
run = root / 'again'
on = dict(BASE, checks_record=True)
p = start(run, on, FAIL, kill='before_2-build')
assert p.returncode != 0 and not (run / 'stop.flag').exists() and not (run / 'stage/2-build.json').exists(), (p.returncode, p.stdout[-3000:])
fid = 'compose:S1:not_made_composition_of_integration'
first = next(x for x in rj(run / 'findings.json')['items'] if x['id'] == fid)
ended = {t: (run / 'q/done' / (t + '.json')).read_bytes() for t in FAIL['fail']}
assert first['state'] == 'left' and all(rj(run / 'q/done' / (t + '.json'))['rc'] == 1 for t in FAIL['fail']), first
p = start(run, on, {})                                 # the same run again; nothing would fail a save now
assert p.returncode == 0 and (run / 'stop.flag').exists() and not (run / 'failed.flag').exists(), (p.returncode, p.stdout[-5000:])
assert all((run / 'q/done' / (t + '.json')).read_bytes() == ended[t] for t in FAIL['fail'])       # neither task was handed out again
items = [x for x in rj(run / 'findings.json')['items'] if x['id'] == fid]
assert len(items) == 1 and items[0]['state'] == 'left' and items[0]['open_reason']['class'] == 'unverified' and 'closing' not in items[0], items
integ = record(run, 'integration')
assert 'sha256' not in integ and [r['task'] for r in integ['not_made']] == ['compose_save_integration_S1', 'compose_save_builders_S1'], integ
assert 'were not made' in lacks(run)['checks']['what'] and fid in lacks(run)['checks']['ids'], lacks(run)
assert 'was made after all' not in (run / 'sched.log').read_text()
print('A real second start (the first one killed before the record of stage 2): the two failed saves are not handed out again, the '
      'comparison is again not made, the record stands once and nothing takes it back.')

# ---------------------------------------------------------------- H: what a take-back carries
run = root / 'on'
now, chain = built_from(run, 'S2')                    # S2: both saves ended well, every comparison was made
assert list(chain)[-1] == 'integration' and all(chain[k] and chain[k] == record(run, k, 'S2')['sha256'] for k in chain), (now, chain)
made_up = loss(run, 'integration', 'S2')              # MADE UP, after the scene's end: this ledger, which the scene's own last step closed, leaves what arrives
# ... at once, by `closure`; where this module writes the item, state() settles it under its own name, as unverified, and the ledger's word is its history
assert made_up['state'] == 'left' and made_up['kind'] == 'not checked', made_up
if not (tree / 'checks' / 'intake.py').is_file():
    assert made_up['by'] == 'notmade' and made_up['open_reason']['class'] == 'unverified' and 'Needed: ' in made_up['why'], made_up
    assert [h['by'] for h in made_up['history']] == ['closure'] and 'after the scene had ended' in made_up['history'][0]['why'], made_up
back, rel = taken_back(run, 'integration', 'S2', lose=False)
c = back['closing']
names = behind(run, c)                                # the record it names lists every shard with its report's hash, and the named task is one of them
assert back['state'] == 'note' and back['after'] == 'cured' and c['answer'] == 'cured' and c['question'] == 'composition of integration', back
assert c['by'] == 'rule:' + names[0] and names[0] == first_shard(run, 'integration', 'S2') and rule_words(c) == 'notmade', (c, names)
assert c['asked_of'] == dict(version='integration', proof=None, pin=chain['integration']) and c['evidence'] == [rel] and 'pin' not in back, back
assert back['by'] in ('notmade', 'intake') and (back['by'] != 'notmade' or (back['left_by'] == made_up['by'] and 'rule_words' in c)), (back, made_up)
print('MADE UP (the loss; the record, the hash and the task are the scene\'s own): a take-back carries the name of the version, the record of the '
      'check, as asked_of.pin the sha256 of the file that was measured (for the integration of S2 the one that the records of %s, lock_%s <- %s, '
      'say it was built from), and after "rule:" the task %s, the first of the %d shard(s) that the record lists with the sha256 of its report; '
      'the note is signed by %s (the item, which arrived after the scene\'s end, stood by %s).' % (now, now, ' <- '.join(chain), names[0], len(names), back['by'], made_up['by']))

# ---------------------------------------------------------------- J: a shard of the comparison itself does not return
shard = 'compose_integration_S2_1'
assert (root / 'on' / 'tasks' / (shard + '.json')).is_file(), sorted(p.stem for p in (root / 'on' / 'tasks').glob('compose_integration_*.json'))
run, items, asked, log = scene('shard', dict(BASE, checks_record=True), dict(fail={shard: 'Traceback (most recent call last):\nMemoryError: the scan ran out of memory\n'}))
mine = [x for x in items.values() if x.get('kind') == 'not checked']
assert len(mine) == 1, mine
it = mine[0]
assert it['id'] == 'compose:S2:not_made_composition_of_integration' and it['state'] == 'left' and it['open_reason']['class'] == 'unverified', it
assert it['task'] == shard and it['because'] == 'program' and it['version'] == 'integration' and it['id'] not in asked, it
for word in ('the measurement of frames 1-12 of version integration', shard, 'exit 1', 'MemoryError: the scan ran out of memory'):
    assert word in it['why'], (word, it['why'])
integ = record(run, 'integration', 'S2')
assert [r['observed'] for r in integ['shards']] == [False] and [r['task'] for r in integ['not_made']] == [shard] and integ['not_made'][0]['covers'] == [shard], integ
assert not integ['complete'] and integ['sha256'], integ                                    # the set was saved; what was not made is its measurement
assert rj(run / 'q/done' / (shard + '.json'))['rc'] == 1 and log.count('NOT MADE:') == 1, log[-3000:]
assert 'checks' in lacks(run) and 'not made' in lacks(run)['checks']['what'], lacks(run)
print('A shard of the comparison (%s) ends with rc 1: the record of the version names the frames 1-12 and the task, one item stands (%s), '
      'and the delivery record says: "%s".' % (shard, it['id'], lacks(run)['checks']['what']))

# ---------------------------------------------------------------- K: the one road on which a record is taken back (an operator's hand, two real starts)
def road(name, config):
    run, first, after, calls = hand_road(name, config)
    integ, c = record(run, 'integration'), after.get('closing') or {}
    took = [x for x in calls if x['took']]
    print('K %s, as the run left it: %s' % (name, json.dumps(dict(state=after['state'], by=after.get('by'), left_by=after.get('left_by'), was_by=first.get('by'),
                                                                 closing=c, shards=integ.get('shards'), took=took), sort_keys=True)))
    assert after['state'] == 'note' and after['after'] == 'cured' and after['history'][-1]['state'] == 'left' and after['history'][-1]['by'] == first['by'], after
    names = behind(run, c)                            # every shard is in the record with its report's hash; the named task is one of them, a program's task that ended
    assert c['by'] == 'rule:' + names[0] and names[0].startswith('compose_integration_S1_') and rule_words(c) == 'notmade', (c, names)
    assert c['question'] == 'composition of integration' and c['answer'] == 'cured' and c['evidence'] == [where('integration', 'S1')], c
    assert integ['sha256'] and not integ.get('not_made') and c['asked_of'] == dict(version='integration', proof=None, pin=integ['sha256']), (c, integ)
    assert after['by'] in ('notmade', 'intake') and (after['by'] != 'notmade' or (after['left_by'] == first['by'] and 'rule_words' in c)), after
    # the two saves were handed out anew by the second start and ended well; what the first start left of them lies where the hand put it
    for t in FAIL['fail']:
        assert rj(run / 'q/done' / (t + '.json'))['rc'] == 0 and rj(run / 'by-hand/q/done' / (t + '.json'))['rc'] == 1, t
    # the scheduler took it back itself, once, and the record it named lay on disk, whole, when the closing was written
    assert len(took) == 1 and took[0]['shot'] == 'S1' and took[0]['version'] == 'integration' and took[0]['task'] == names[0], took
    assert took[0]['evidence'] == c['evidence'] and took[0]['pin'] == integ['sha256'], took
    disk = took[0]['on_disk']
    assert len(disk) == 1 and disk[0]['there'] and disk[0]['sha256'] == integ['sha256'] and disk[0]['not_made'] == 0, disk
    assert [x[0] for x in disk[0]['shards']] == names and all(x[1] and x[2] for x in disk[0]['shards']), disk
    assert (run / 'sched.log').read_text().count('was made after all') == 1, (run / 'sched.log').read_text()[-3000:]
    assert not [x['id'] for x in rj(run / 'findings.json')['items'] if x.get('kind') == 'not checked' and x['state'] == 'left']
    assert 'checks' not in lacks(run), lacks(run)
    return after, names


after, names = road('hand', {})
print('ON THE OPERATOR\'S ROAD (two real starts; between them the two failed saves moved aside by hand, which no program of the tree does): the second '
      'start measured the integration of S1 and took the record back itself; the closing names %s (kind cmd, ended rc 0), one of the %d shard(s) '
      'the record lists with the sha256 of its report; the record was on disk when the closing was written; the note is by %s; nothing stands and '
      'the delivery record has no row of it.' % (names[0], len(names), after['by']))
print('NOT MADE on this road: the take-back of a lock\'s composition (it needs a loss and a hand inside the fix stage, which this test does not play).')

if (tree / 'checks' / 'intake.py').is_file():
    after, names = road('hand_intake', dict(intake=True))
    assert after['by'] == 'intake', after
    print('the same road with the ledger\'s intake (intake: true): the closing is the intake\'s cure(), handed the task %s; the note is by intake.' % names[0])
    run, items, mine, seats, n, of = stands('intake', dict(intake=True))
    assert all(x.get('intake') and x['by'] == 'intake' for x in mine.values()), mine
    print('with the ledger\'s intake (intake: true): the record is the intake\'s item (count %s), it stands, no seat was asked about it.'
          % '+'.join(str(x.get('count') or 1) for x in mine.values()))
else:
    print('this tree has no checks/intake.py: the case with `intake` is not run')
print('notmade_scene ok')
