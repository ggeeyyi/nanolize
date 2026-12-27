# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The small functions of intake, of the proof's three-state summary, of the sizes and of the statement that
carries a verdict over to the film: no scene, no Blender, no picture (checks/intake.py, kit/proofs.py three_way and
sizes, drivers/proofrun.py carry, _items and verdict).

    python intake_unit.py TREE        exit 0 = pass

1. three_way: what could not be checked is never `ok: true`. A lens that bends lines, a verdict that was owed, a
   test without a verdict and a named motion without evidence each make the summary "not verified", with a reason
   and the evidence that would settle it; a failed row makes it "failed"; report() without the key writes what it
   wrote, and with it `ok` is true for verified only.
2. sizes: a motion above the floor of the comparison, one under it, a part the data does not move, a part smaller
   than the tracker's smallest region, a part that is not in the file; a viewer's limit only where one is supplied.
3. intake.put: exactly one outcome; a reason of the closed list; nothing twice; the names two statements share.
   not_made: a check that was not made is one item with what, why and what is needed; the statements of one source
   that have its cause are counted on it and listed beside the ledger; the delivery's row counts and stays short.
4. the rows of each source from its own record (the election, the walk, the plan's readers, a close look's vote).
5. the proof's items: a failed test, a test that could not be made, a verdict that is not there, a motion too
   small; the next phase puts the size's question again (cured by rule, or still). A failed test of the data names
   where its cure lies and how a cure is shown. A later report of the same test answers an earlier item; a phase
   whose data was replaced is made again under a new task name and what it had found is marked. The end of the
   scene leaves a statement with what a look at the delivered version said of it.
   A trial for one item (again): cured only by a report that holds the test as expected; a task that left no
   report, one that could not be started in time and a failure of the trial itself are unverified. Where its
   report was read, and only there, the answer says with what the rule was made (rule, limits, raised, about):
   equal limits when it was made again unchanged, unequal with another limit of the list or another contract; a
   name of bytes is no limit, a key that is not known is one.
   One crossing of the composition is one item whatever version measured it; without the key one for each version.
   A verdict belongs to the file that was judged: the same version name with another file, or with no record of
   the file, is open again and asked, and the answer to a question put before that does not land
   (`crossing_answer_late`); several rows of one measurement show the largest and give all; a reading
   that cannot be recorded is said in the delivery; a rule is cured by rule only where the lock evaluated it.
   The changes the second verifier planted and no test saw, and where each is held now (the folder of the run
   or the words of the assertion): N4 a rule the lock did not evaluate called cured: `rule_named`. D3 the kind
   out of the fold's key: `crossing_kinds`. F5 no record of the file counts as the same file, F5b the hashes
   compared by their beginning: the six cases `crossing_file_N` and "nobody recorded". F7 the fix stage does
   not read again: the call of fixed() in 5d. F8 a revised finish under the name `finish`: `finish_S1fix`.
   M4 the row `closure` without `one`: `crossing_same_name`. M3 the row `intake`: it never held one (no
   finding of the composition is intake's own), the field is gone and that is asserted. T3 "left no report
   (exit 0)", T6 "could not be made again", T7 "could not be started before the deadline": never cured.
   The verifier's case P1 (a verdict carried to another file under the same name): `crossing_same_name`.
   5f. A question says which ASSEMBLY (the file's SHA-256) each finding was measured on when it was put, and the
   ledger compares it: the answer to a question about another assembly of the same name is put on record as an
   answer about that assembly (both hashes) and settles nothing of this one, also where the name agrees again
   (the second verifier's S1a, S1b: `assembly_late_*`, `assembly_decides`). An item of several rows gets the
   picture each row would get as an item of its own, the text says which is which, and a row the question holds
   no picture of is not closed by a "no fault" (S3: `rows_*`). An item judged on another assembly whose name
   was assembled again with the same measurement, and that nobody was asked about again, stands with a reason
   of its own, once, and the delivery counts it apart (`assembly_not_asked*`). J3: an `explained` item beside
   the measurement of another file is read as not judged (`placed_*`).
   5g. A question is also about one MEASUREMENT of that assembly: the same file measured again with another
   result takes no late answer to the question about what it said before; the answer is on record with what the
   question showed and what the item says, the item is one item and the delivery counts it once (the second
   verifier's S6a, S6b: `measured_again_*`); each of the five things a measurement says decides alone, also the
   text alone on the way of a real question (`measured_fields`, `measured_text_alone`); the same measurement asked
   twice lands; a question without the record is compared by the hash alone and says so. An item the question
   holds no picture of is not closed by a "no fault", an item of one row too (S11: `pictures_*`), and the
   delivery says such items in a line of their own. A picture is held by its BYTES: the very file under another
   finding's name is held and the closing says so, a file of the same name with other bytes (another lock's) is
   not; the three kinds are counted apart, and where nothing stands the delivery record is what it was
   (`kinds_*`). What the seat READS says the same: a finding whose picture the question holds (the same bytes,
   under another finding's name or its own) reads which picture that is; "could not be sent" stays exactly
   where the record calls a row unseen, for a finding that is not of the composition, and without the key
   (`kinds_bytes_*`, `kinds_two_rows`, `kinds_sent_first`, `kinds_own_*`, `kinds_changed`). The reason `another_assembly` holds each of its three
   conditions (the verifier's planted A2x, A5x, A9x; S8, S9, S10: `another_*`). The owner stage never takes an
   item of the composition, with the key and without (S7: `owner_list_*`).
6. carry: the film is made of the tested frames, or it is not and the reason is said.
7. verdict: the row of the delivery record in three states, with every named motion and whether it is carried."""
import hashlib
import json
import sys
import time
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree / 'tests' / 'core'))
from fixture import *      # noqa: E402,F401,F403  (root, run, lib, write)

import closure             # noqa: E402
import deliver             # noqa: E402
import intake              # noqa: E402
import proofrun            # noqa: E402

proofs = proofrun._proofs(None)

# ---------------------------------------------------------------- 1. the summary in three states
ROW = lambda what, ok, verdict='goes with the data': dict(what=what, ok=ok, verdict=verdict)
passed = dict(kind='bytes', title='The bytes this proof read', ok=True, says='all the pinned bytes')
pic_ok = dict(kind='picture', title='The picture against the data: S1', shot='S1', ok=True, frames=40, rows=[ROW('target A_one', True), ROW('grid a1', None, 'nothing to compare')])
pic_half = dict(kind='picture', title='The picture against the data: S1', shot='S1', ok=True, frames=40,
                rows=[ROW('target A_one', True), ROW('target A_two', None, 'follows in part'), ROW('grid a1', True)])
pic_bent = dict(kind='picture', title='The picture against the data: S1', shot='S1', ok=None, not_checked=True, frames=40, rows=[ROW('target A_one', None)],
                says='The picture part was NOT CHECKED')
pic_open = dict(kind='picture', title='The picture against the data: S1', shot='S1', ok=None, open=True, frames=40, rows=[ROW('target A_one', None, 'does not follow')],
                says='no verdict for the shot')
pic_bad = dict(kind='picture', title='The picture against the data: S1', shot='S1', ok=False, frames=40, rows=[ROW('target A_one', False, 'moved by something else')],
               says='1 are moved by something else')
not_led = dict(kind='picture', title='The picture against the data: S2', ok=None, says='The contract does not mark this shot as led by the data')
no_run = dict(kind='program', title='The program', ok=False, error='no program beside the data')
descr = dict(kind='character', title='The character of the motion', ok=None, says='a description')
novd = dict(kind='ranges', title='Stated ranges', ok=None, says='nothing was stated')

s = proofs.three_way([passed, pic_ok, descr, not_led])
assert s['state'] == 'verified' and s['ok'] is True and not s['failed'] and not s['not_verified'] and len(s['reports']) == 2, s
assert s['motions'] == [dict(shot='S1', motion='A_one', state='verified', why='goes with the data')], s['motions']
for rows, test, word in (([passed, pic_bent], 'S1', 'bends lines'), ([passed, pic_open], 'S1', 'owed'), ([passed, novd], 'Stated ranges', 'no verdict'),
                         ([passed, pic_half], 'S1', '1 of the 2 motions')):
    s = proofs.three_way(rows)
    assert s['state'] == 'not verified' and s['ok'] is None and not s['failed'], (rows[-1]['title'], s)
    assert len(s['not_verified']) == 1 and test in s['not_verified'][0]['test'] and word in s['not_verified'][0]['why'] and s['not_verified'][0]['needs'], s['not_verified']
assert [m['state'] for m in proofs.three_way([pic_bent])['motions']] == ['could not be told']
assert [m['state'] for m in proofs.three_way([pic_half])['motions']] == ['verified', 'could not be told']
s = proofs.three_way([passed, pic_bad, pic_bent, no_run])
assert s['state'] == 'failed' and s['ok'] is False and [x['test'] for x in s['failed']] == [pic_bad['title'], 'The program'] and len(s['not_verified']) == 1, s
assert 'did not run' in s['failed'][1]['why'] and s['motions'][0]['state'] == 'failed'
assert proofs.three_way([])['state'] == 'not verified' and proofs.three_way([descr])['ok'] is None, 'a report with no verdict at all is not verified'
# a row of a kind this package does not know says of itself where a cure lies, what it would need, or that it judges nothing
REN = 'The render against the data: S1'
s = proofs.three_way([passed, dict(kind='truth', title=REN, shot='S1', ok=False, says='the lid is 3 px off', reach='set', reach_why='keyed in set/region.py',
                                   beside=[dict(id='HOB_fuel', kind='Key', curves=73)]),
                      dict(kind='truth', title=REN.replace('S1', 'S2'), shot='S2', ok=None, open=True, says='no record of these bytes', needs='the passes of this shot file'),
                      dict(kind='truth', title=REN.replace('S1', 'S3'), shot='S3', ok=None, judges=False, says='what the passes found')])
assert s['state'] == 'failed' and s['failed'] == [dict(test=REN, kind='truth', why='the lid is 3 px off', reach='set', reach_why='keyed in set/region.py',
                                                       beside=[dict(id='HOB_fuel', kind='Key', curves=73)])], s['failed']
assert [(x['test'][-2:], x['needs']) for x in s['not_verified']] == [('S2', 'the passes of this shot file')] and s['reports'] == [REN.replace('S1', 'S3')], s

two = proofs.report(root / 'two', [dict(passed), dict(pic_bent)])
assert two['ok'] is True and 'state' not in two and 'state' not in json.loads((root / 'two' / 'proof.json').read_text()), 'without the key the summary is what it was'
assert 'Summary:' not in (root / 'two' / 'PROOF.md').read_text()
three = proofs.report(root / 'three', [dict(passed), dict(pic_bent)], three=True)
written = json.loads((root / 'three' / 'proof.json').read_text())
assert three['ok'] is None and three['state'] == 'not verified' and written['ok'] is None and written['state'] == 'not verified', three
assert written['motions'][0]['state'] == 'could not be told' and [r['ok'] for r in written['results']] == [True, None], 'the rows keep their verdicts'
md = (root / 'three' / 'PROOF.md').read_text()
assert '**Summary: NOT VERIFIED.**' in md and '| S1 | A_one | could not be told |' in md and 'not counted as passed' in md, md[:600]
assert proofs.report(root / 'v', [dict(passed), dict(pic_ok)], three=True)['ok'] is True
assert proofrun.said(dict(three, tests=2)) == ('the proof that was asked for could not verify 1 of its 2 tests',
                                              'The picture against the data: S1: not checked: the lens of this camera bends lines, and the regions are predicted through a plain lens')
assert proofrun.said(dict(ok=True, tests=2)) == (None, None) and proofrun.said(dict(ok=False, failed=['x'], tests=2))[0].endswith('did not come out as expected')
for bad in (dict(proof_at=['film']), dict(proof_at=3), dict(proof_wait_min=-1), dict(proof_wait_min='5'), dict(proof_summary='four'),
            dict(proof_resolve=dict(step_px=-1)), dict(proof_resolve=dict(steps=2)), dict(proof_resolve=[1])):
    try:
        proofrun.validate(bad)
        raise AssertionError('accepted: %r' % bad)
    except ValueError:
        pass
proofrun.validate(dict(proof_at=['farm', 'data'], proof_wait_min=2.5, proof_summary='three', proof_resolve=dict(at_lines=540, step_px=1.5, **{'from': 'a model'})))
assert proofrun.phases(dict(proof=True, proof_at=['farm', 'data'])) == ('data', 'farm') and proofrun.phases(dict(proof_at=['farm'])) == () and proofrun.phases({}) == ()
print('three states: what could not be checked is never ok; the rows keep their verdicts; without the key the report is what it was')

# ---------------------------------------------------------------- 2. the sizes
N = 40
path = lambda fn: [[float(v) for v in fn(i)] for i in range(N)]
track = dict(size=[960, 540], frames=list(range(1, N + 1)), lens='plain', regions=[
    dict(box=[0.1, 0.1, 0.4, 0.5], what='target BIG_arm', data=path(lambda i: (100 + 3 * (i % 5), 200 + i))),
    dict(box=[0.5, 0.5, 0.8, 0.9], what='target TINY_pin', data=path(lambda i: (300 + 0.001 * (i % 2), 300))),
    dict(box=[0.2, 0.2, 0.6, 0.6], what='target STILL_wall', data=path(lambda i: (500, 100))),
    dict(box=[0.30, 0.30, 0.36, 0.36], what='target DOT_ball', data=path(lambda i: (400 + 8 * i, 250 + 2 * (i % 3)))),
    dict(box=[0.0, 0.0, 0.25, 0.33], what='grid a1', data=path(lambda i: (10 + i, 10)))])
targets = [dict(part=p, what='the %s' % p) for p in ('BIG_arm', 'TINY_pin', 'STILL_wall', 'DOT_ball', 'GONE_thing')]
r = proofs.sizes(track, targets, shot='S1', camera='the planned camera', keep=False)
got = {x['part']: x['state'] for x in r['rows']}
assert got == dict(BIG_arm='can be compared', TINY_pin='too small', STILL_wall='not moved by the data', DOT_ball='smaller than a region', GONE_thing='could not be told'), got
assert r['ok'] is None and r['kind'] == 'size' and r['kind'] in proofs.REPORT_KINDS and [x['part'] for x in r['small']] == ['TINY_pin', 'DOT_ball', 'GONE_thing'], r['small']
big = next(x for x in r['rows'] if x['part'] == 'BIG_arm')
assert big['viewer'] is None and big['box_px'] == [288.0, 216.0] and abs(big['travel'] - 39.0) < 1e-9 and big['step_max'] > 12, big
assert r['floor'] == 0.02 and 'No limit of what a viewer resolves was supplied' in r['says'] and r['resolve'] is None, 'no number of its own'
lim = dict(at_lines=270, step_px=10, travel_px=30, **{'from': 'the model of viewing'})      # at 540 lines: 20 px a step, 60 px of travel
r2 = proofs.sizes(track, targets, resolve=lim, shot='S1', keep=False)
got2 = {x['part']: x['state'] for x in r2['rows']}
assert got2['BIG_arm'] == 'too small' and 'under what a viewer resolves' in r2['rows'][0]['why'] and 'the model of viewing' in r2['rows'][0]['why'], r2['rows'][0]
assert got2['DOT_ball'] == 'smaller than a region' and got2['TINY_pin'] == 'too small' and 'cannot be verified' in r2['rows'][1]['why'], got2
assert proofs.resolvable(dict(lines=540, step_max=25, travel=1, rms=1), lim)[0] is True and proofs.resolvable(dict(lines=540, step_max=1, travel=1, rms=1), None)[0] is None
assert proofs.three_way([passed, pic_ok, r])['state'] == 'verified', 'a statement of sizes owes no verdict'
# a saved file whose own frame has four times the pixels of the delivered frame: the same sizes, in the delivered frame's pixels
track4 = dict(track, size=[3840, 2160], regions=[dict(g, data=[[4 * v for v in q] for q in g['data']]) for g in track['regions']])
r4 = proofs.sizes(track4, targets, shot='S1', keep=False, frame=[960, 540])
same = lambda x, y: all(abs(x[k] - y[k]) < 1e-9 for k in ('step_rms', 'step_max', 'travel', 'rms')) and x['box_px'] == y['box_px'] and x['state'] == y['state']
assert all(same(x, y) for x, y in zip(r4['rows'], r['rows']) if 'travel' in x) and r4['lines'] == 540 and r4['scaled']['by'] == 0.25 and 'scaled' not in r, r4['scaled']
assert proofs.sizes(track4, targets, shot='S1', keep=False)['rows'][0]['travel'] == 4 * big['travel'], 'without the delivered frame the pixels are the file\'s'
print('sizes: compared, too small, not moved, smaller than a region, not in the file; a viewer\'s limit only where one is given')

# ---------------------------------------------------------------- 3. the one door
write(run / 'hand' / 'contracts.json', dict(shots=[dict(id='S1', frames=12, targets=[dict(part='LIFE_ballA'), dict(part='KEYS_beam'), dict(part='A_x')])],
                                           data=dict(channels=[dict(name='tripod'), dict(name='lid')])))
write(run / 'hand' / 'regions.json', [dict(id='LIFE'), dict(id='KEYS'), dict(id='run')])
names = intake.names_of(run)
assert names == dict(LIFE_ballA='LIFE_ballA', ballA='LIFE_ballA', KEYS_beam='KEYS_beam', beam='KEYS_beam', tripod='tripod', LIFE='LIFE', KEYS='KEYS'), names
assert intake.about('The beam and ballA are tiny; the tripod shakes. Life goes on, keys too.', names) == ['KEYS_beam', 'LIFE_ballA', 'tripod']
for kw in (dict(), dict(handed=dict(to='a'), left=('bounds', 'x')), dict(left=('whim', 'x'))):
    try:
        intake.put(run, 'election', 'S1', 'k', 'text', **kw)
        raise AssertionError('accepted: %r' % kw)
    except ValueError:
        pass
a = intake.put(run, 'election', 'S1', 'ck_0', 'the beam is too small to read', question='the beam', evidence=['reviews/S1.md'], rank=1, rank_of=3, raised_by=['ck_S1a'],
               version='S1a', station=dict(stage='5-fix', min=70.5), names=names, handed=dict(to='S1fix', **{'in': 'reviews/S1.md'}))
assert a['state'] == 'note' and a['handed']['to'] == 'S1fix' and a['about'] == ['KEYS_beam'] and a['rank'] == 1 and a['rank_of'] == 3 and a['intake'] is True, a
assert a['question'] == 'the beam' and a['evidence'] == ['reviews/S1.md'] and a['raised_by'] == ['ck_S1a'] and a['station']['stage'] == '5-fix', a
b = intake.put(run, 'walk', 'S1', 'beam_pop', 'the beam pops', version='S1a', names=names, left=('unexamined', 'no stage reads the walk'))
assert b['state'] == 'left' and b['open_reason'] == {'class': 'unexamined', 'detail': 'no stage reads the walk'} and b['by'] == 'intake', b
c = intake.put(run, 'judge', 'S1', 'j1', 'a judge rejected it', version='S1a',
               dismissed=dict(by='rule:the vote', why='1 of 6', closing=dict(question='q', asked_of=dict(version='S1a'), by='rule:the vote', answer='no fault',
                                                                            margin={'asked': 6, 'for': 5, 'against': 1, 'flip': 1})))
assert c['state'] == 'dismissed' and c['by'] == 'rule:the vote' and c['closing']['margin']['flip'] == 1, c
# a dismissal is signed by who took the finding for no fault. A name one of the tree's own programs signs its settlements with, or
# intake's, is refused before anything is written: no caller of this door is that program (a reader may take such a name as the
# program's own word). Alone, among others in a list, on a new item and on one the ledger already holds
held_before = json.dumps(closure.load(run)['items'], sort_keys=True)
for who in ('rule', 'qcact', 'qcsort', 'closure', 'lock', 'intake', ['close_S1a_1', 'closure'], ('intake', 'close_S1a_1')):
    for key in ('j0', 'j1'):
        try:
            intake.put(run, 'judge', 'S1', key, 'a judge rejected it', version='S1a',
                       dismissed=dict(by=who, why='1 of 6', closing=dict(question='q', asked_of=dict(version='S1a'), by=who, answer='no fault')))
            refused = None
        except ValueError as e:
            refused = str(e)
        assert refused and all(n in refused for n in ([who] if isinstance(who, str) else who) if n in ('rule', 'qcact', 'qcsort', 'closure', 'lock', 'intake')) \
            and 'close_S1a_1' not in refused, 'a dismissal under %r, a name a program of the tree signs with, was taken (%s): %r' % (who, key, refused)
assert json.dumps(closure.load(run)['items'], sort_keys=True) == held_before and closure.ident('judge', 'S1', 'j0') not in {x['id'] for x in closure.load(run)['items']}, \
    'a refused dismissal wrote into the ledger'
assert intake.SIGNERS == ('rule', 'qcact', 'qcsort', 'closure', 'lock') and intake.BY == 'intake', intake.SIGNERS
# The same names stand in another program. A tree that holds the closing standard (checks/closing.py) has a reader that takes five names for a
# program's own (closing.OWN_RULES), and the refusal above is of those names: two lists in two files, held equal here by value. The row is asked
# only in such a tree. In a tree without that file it asks nothing, says so, and counts as nothing
if (tree / 'checks' / 'closing.py').is_file():
    import closing
    assert tuple(intake.SIGNERS) == tuple(closing.OWN_RULES), \
        'the names put() refuses as who dismissed are not the names the reader takes for a program\'s own: intake.SIGNERS %r, closing.OWN_RULES %r' % (
            tuple(intake.SIGNERS), tuple(closing.OWN_RULES))
    print('the names put() refuses are the names the reader takes for a program\'s own: ASKED (checks/closing.py is in this tree), equal')
else:
    print('the names put() refuses against the names the reader takes for a program\'s own: NOT ASKED (no closing.py in this tree)')
signed = root / 'signed_by'                                # (a run of its own: the rows below count the items of the first)
signed.mkdir()
try:                                                       # a seat by its name, and a rule's words that begin like a program's name: taken
    seat = intake.put(signed, 'judge', 'S2', 'j0', 'a judge rejected it', version='S2a',
                      dismissed=dict(by=['close_S2a_1', 'rule:closure of the vote'], why='2 of 6', closing=dict(question='q', by=['close_S2a_1'], answer='no fault')))
except ValueError as e:
    seat = dict(refused=str(e))
assert seat.get('state') == 'dismissed' and seat['by'] == ['close_S2a_1', 'rule:closure of the vote'], \
    'a dismissal by a seat and by a rule under its own words was not taken: %r' % (seat,)
v = intake.put(run, 'judge', 'S1', 'j2', 'another judge rejected it', version='S1a',
               left=('bounds', 'the vote did not follow it', dict(rule='the vote', margin={'asked': 6, 'for': 5, 'against': 1, 'flip': 1})))
assert v['state'] == 'left' and v['open_reason'] == {'class': 'bounds', 'detail': 'the vote did not follow it', 'rule': 'the vote',
                                                     'margin': {'asked': 6, 'for': 5, 'against': 1, 'flip': 1}}, v
again = intake.put(run, 'election', 'S1', 'ck_0', 'other words', version='S1a', left=('bounds', 'x'))
assert again['state'] == 'note' and again['text'] == a['text'] and len(closure.load(run)['items']) == 4, 'the same statement on the same version is one record'
print('the door: one outcome each, a reason of the closed list, nothing twice; `about` holds the plan\'s own names')

# ---------------------------------------------------------------- 3b. a check that was not made, and what follows from it
r2 = run.parent / 'flood'
write(r2 / 'hand' / 'contracts.json', dict(shots=[dict(id='S1', frames=12)]))
try:
    intake.not_made(r2, 'measure', 'S1', 'the saved state before the pass', 'x', ['y'], because='whim')
    raise AssertionError('accepted a reason outside the list')
except ValueError:
    pass
nm = intake.not_made(r2, 'measure', 'S1', 'the saved state before the pass', 'its task ended with exit 1: no device of the kind the scene asks for on this node',
                     ['the task on a node with such a device', 'or a scene that does not ask for one'], task='save_before_S1', because='environment',
                     covers=['unit %d' % i for i in range(30)], evidence=['q/done/save_before_S1.json'], station=dict(stage='4-shots', min=85.5))
assert nm['id'] == 'measure:S1:not_made_the_saved_state_before_the_pass' and nm['kind'] == 'not checked' and nm['state'] == 'left', nm
assert nm['open_reason']['class'] == 'unverified' and nm['because'] == 'environment' and nm['cause'] == 'task:save_before_S1' and nm['count'] == 1, nm
assert nm['needs'] == ['the task on a node with such a device', 'or a scene that does not ask for one'] and 'Needed: the task on a node' in nm['why'], nm
assert len(nm['covers']) == 12 and nm['covers_count'] == 30 and nm['task'] == 'save_before_S1' and nm['raised_by'] == ['save_before_S1'], nm
t0 = time.time()
rows = [dict(shot='S%d' % (1 + i % 3), key='unobserved_%04d' % i, text='unit %d: the pass had no state before it to compare with' % i, evidence=['measure/pass2.json'])
        for i in range(2000)]
head = intake.symptoms(r2, nm, rows)                       # what follows from the missing check: counted on its item, listed beside the ledger
assert head['id'] == nm['id'] and head['count'] == 2001 and len(head['examples']) == 12 and head['shots'] == ['S1', 'S2', 'S3'], (head['count'], head['shots'])
assert head['state'] == 'left' and head['open_reason']['class'] == 'unverified' and len(head.get('history') or []) == len(nm.get('history') or []), head['state']
listed = [json.loads(x) for x in (r2 / head['symptoms']).read_text().splitlines()]
assert len(listed) == 2000 and listed[0]['id'] == 'measure:S1:unobserved_0000' and listed[-1]['evidence'] == ['measure/pass2.json'], len(listed)
assert intake.symptoms(r2, head, rows[:50])['count'] == 2001, 'a statement that is listed is not counted twice'
one = intake.put(r2, 'measure', 'S2', 'unobserved_late', 'one more unit without a state before it', cause='task:save_before_S1', left=('unverified', 'x'))
assert one['id'] == nm['id'] and one['count'] == 2002 and len(closure.load(r2)['items']) == 1, 'the same source about the same cause is one item'
other = intake.put(r2, 'review', 'S1', 'r1', 'the reviewer could not compare either', cause='task:save_before_S1', left=('unverified', 'x'))
assert other['id'] == 'review:S1:r1' and other['count'] == 1 and len(closure.load(r2)['items']) == 2, 'another source about the cause keeps its own item'
plain = intake.put(r2, 'rule', 'S1', 'lens_ok', 'The rule lens_ok does not hold', kind='rule', left=('still', 'the rule lens_ok still fails in version S1fix'))
g = intake.grouped(closure.items(r2, state='left'))
assert g['count'] == 3 and g['statements'] == 2004 and g['reasons'] == dict(still=1, unverified=2) and g['causes'] == {'task:save_before_S1': 2003}, g
assert len(g['why']) <= 900 and g['why'].startswith('3 stand: still 1, unverified 2. fails on what is delivered 1, a check not made 1, said earlier and not asked again 1. '
                                                   'Of one cause: task:save_before_S1 (2003 statements). rule:S1:lens_ok (still)'), g['why']
assert 'measure:S1:not_made_the_saved_state_before_the_pass (unverified, 2002 statements)' in g['why'], g['why']
assert g['ids'] == ['rule:S1:lens_ok', nm['id'], 'review:S1:r1'], g['ids']
assert g['tiers'] == {'fails on what is delivered': 1, 'a check not made': 1, 'said earlier and not asked again': 1}, g['tiers']
# the order of the row: what is about the delivered version first, whoever stated it; then a check that was not made; then what was said of an earlier
# version and never asked again. Forty of those do not push one finding of a check on the delivered version out of the row, and none is dropped.
early = [dict(id='election:S1:ck_%02d' % i, shot='S1', version='S1a', why='it was in the text S1fix was given; nobody put its question to the delivered version S1fix',
              intake=True, open_reason={'class': 'unverified'}) for i in range(40)]
found = dict(id='review:S1:motion1', shot='S1', version='S1a', why='the data is fixed since stage 2')       # a check's own finding that the ledger left: no class
vote = dict(id='fixvote:S1:fj_1', shot='S1', version='S1fix', intake=True, why='the fix was taken by 5 of 6 seats', open_reason={'class': 'bounds'})
missing = dict(id='measure:S2:not_made_x', shot='S2', kind='not checked', intake=True, why='its task ended with exit 1', open_reason={'class': 'unverified'})
failed = dict(id='proof:S1:picture@farm', shot='S1', source='proof', phase='farm', kind='test failed', intake=True, why='the proof found it on the frames of the farm',
              open_reason={'class': 'bounds'})
g = intake.grouped(early + [found, missing, vote, failed], final=dict(S1='S1fix', S2='S2a'))
assert g['ids'][:4] == [failed['id'], missing['id'], found['id'], vote['id']] and g['ids'][4:] == [x['id'] for x in early] and g['count'] == 44, g['ids'][:6]
assert g['why'].startswith('44 stand: bounds 2, other 1, unverified 41. fails on what is delivered 1, a check not made 1, on what is delivered 2, '
                           'said earlier and not asked again 40. proof:S1:picture@farm (bounds)'), g['why']
assert all(x['id'] in g['why'] for x in (found, vote, missing)) and len(g['why']) <= 900, g['why']
assert [intake.tier(x, dict(S1='S1fix')) for x in (failed, missing, found, vote, early[0])] == [0, 1, 2, 2, 3] and intake.tier(vote, dict(S1='S1b')) == 3, 'the order'
assert intake.tier(dict(id='x', shot=None, version=None, intake=True), dict(S1='S1fix')) == 3 and intake.tier(dict(kind='rule', intake=True, open_reason={'class': 'still'})) == 0
many = [dict(id='x:S1:%03d' % i, why='w' * 100, open_reason={'class': 'bounds'}) for i in range(300)]
g = intake.grouped(many)
assert len(g['why']) <= 900 and g['count'] == 300 and g['why'].endswith('more (findings.json)') and g['why'].startswith('300 stand: bounds 300. x:S1:000 (bounds)'), g['why'][-80:]
print('a check that was not made: one item with what, why and what is needed; %d statements of its cause are one item with a count (%.1f s), '
      'the delivery\'s row stays under 900 letters' % (one['count'], time.time() - t0))

# ---------------------------------------------------------------- 4. the sources' rows
cand = dict(name='S1a', rules_failed=['time_ok'], checklist=dict(structure_holds='no', intent_reads='yes', photo_or_render='render', why='flat',
                                                              issues=[dict(issue='the lid never lifts', fix='lift it'), dict(issue='too dark')]),
            checklist_claude=dict(issues=[dict(issue='the balls are tiny', outcome='larger balls')]))
rows = list(intake.election_rows(cand, ['structure_holds', 'intent_reads'], [dict(judge='hj_0_1', view='strip', answer=dict(reason='B reads better'))]))
keys = [(src, key, kind, rank, of) for src, key, kind, words, q, by, rank, of in rows]
assert keys == [('rule', 'time_ok', 'rule', 0, None), ('election', 'ck_0', 'problem', 1, 2), ('election', 'ck_1', 'problem', 2, 2),
                ('election', 'ck_structure_holds', 'problem', None, None), ('election', 'ck_render', 'problem', None, None),
                ('election', 'ckf_0', 'problem', 1, 1), ('election', 'hj_0_1', 'problem', None, None)], keys
assert 'Suggested change: lift it' in rows[1][3] and rows[1][5] == ['ck_S1a'] and rows[5][5] == ['ckf_S1a']
found = [dict(frame=f, thing='A_ball', what='pop') for f in (4, 5, 9)] + [dict(frame=7, thing='B_arm', what='freeze'), dict(thing='no frame')]
w = list(intake.walk_rows(found, more=11))
assert [(k, fr, n, th) for k, words, fr, n, th in w] == [('A_ball_pop', [4, 9], 3, ['A_ball']), ('B_arm_freeze', [7, 7], 1, ['B_arm'])] and '11 more places' in w[0][1], w
# the walk lists the objects whose names begin with a part of the contract: twenty objects of one part that pop at the same frames are one row
many = [dict(frame=f, thing='A_ball' + tail, what='pop') for f in (4, 5) for tail in [''] + [' rivet.%03d' % i for i in range(19)]] + found[3:]
w = list(intake.walk_rows(many, parts=['A_ball', 'A_ba', 'C_other']))
assert [(k, fr, n, len(th)) for k, words, fr, n, th in w] == [('A_ball_pop', [4, 5], 2, 20), ('B_arm_freeze', [7, 7], 1, 1)], [x[:1] + x[2:4] for x in w]
assert '2 place(s) where A_ball shows a pop (frames 4, 5): 20 objects of it (A_ball, A_ball rivet.000' in w[0][1], w[0][1]
look = dict(close={'t0': dict(level='none', status='examined', what='the handle', frame=6, picture='crop_c.png', items={'a': dict(fail=1)},
                              votes=dict(claude=dict(answered=3, fail=1, reasons=['it floats']), codex=dict(answered=3, fail=0))),
                   't1': dict(level='major', status='examined', what='raised', votes=dict(claude=dict(answered=3, fail=3)))})
d = list(intake.dissent_rows(look, 'S1a'))
assert len(d) == 1 and d[0][0] == 'S1a_t0_claude' and 'it floats' in d[0][1] and d[0][2]['margin'] == {'asked': 6, 'for': 5, 'against': 1, 'flip': 1}, d
(run / 'plan' / 'answers').mkdir(parents=True)
write(run / 'plan' / 'state.json', dict(readers=[dict(name='plan_read_x', model='claude')], stages={'2-build': dict(readings=0), '4-shots': dict(readings=1)}))
write(run / 'plan' / 'answers' / 'plan_read_x.json', dict(untold=[dict(shot='S1', kind='size', what='the balls are 20 px')],
                                                         causes=[dict(event='hit', shot='S1', cause='ball', clear='no'), dict(event='e', shot='S1', cause='c', clear='yes')],
                                                         changes=[dict(what='frame closer', why='the balls are tiny')]))
p = list(intake.plan_rows(run))
assert [(k, kind, rank, of) for k, kind, words, reader, rank, of in p] == [('claude_untold1', 'untold', 1, 1), ('claude_causes1', 'causes', 1, 1),
                                                                          ('claude_changes1', 'changes', 1, 1)], p
assert intake.plan_stages(run) == (['4-shots'], ['2-build'])
print('the sources: %d rows of an election, %d of a walk, 1 outvoted judge, %d of the plan\'s reader' % (len(rows), len(w), len(p)))

# ---------------------------------------------------------------- 5. what a phase of the proof states
cfg = dict(proof=True, proof_at=['data', 'lock', 'farm'])
size_row = lambda state, why='its steps vary by 0.001 px': dict(shot='S1', camera='the planned camera', lines=540, rows=[
    dict(part='LIFE_ballA', what='steel A', state=state, why=why, box_px=[57.6, 32.4], step_rms=0.4, step_max=1.1, travel=2.0, rms=0.7)])
note = dict(state='done', summary='failed', tests=5, failed_why=[dict(test='The program run twice, as the scene runs it', kind='program', why='different bytes')],
            not_verified=[dict(test='The picture against the data: S1', kind='picture', why='not checked: the lens of this camera bends lines', needs='a prediction through the lens')],
            motions=[dict(shot='S1', motion='LIFE_ballA', state='could not be told', why='the lens')], sizes=[size_row('smaller than a region')])
made = proofrun._items(run, 'data', note, cfg, station=dict(stage='3-look', min=38.0))
by_kind = {x['kind']: x for x in made}
assert sorted(by_kind) == ['not checked', 'size', 'test failed'], sorted(by_kind)
f, n, z = by_kind['test failed'], by_kind['not checked'], by_kind['size']
assert f['state'] == 'left' and f['open_reason']['class'] == 'upstream_not_offered' and f['reach'] == 'data' and f['shot'] is None and f['phase'] == 'data' and f['id'].endswith('@data'), f
# (a test of the data: its cure lies in what stage 2 locked, the proof says so itself, and a cure is shown by the same test made again)
assert f['reach_by'] == 'proof' and f['verify_by'] == dict(rule='proof', phase='data', test='The program run twice, as the scene runs it') and 'no stage of this run was offered it' in f['why'], f
assert n['state'] == 'left' and n['open_reason']['class'] == 'unverified' and n['needs'] == ['a prediction through the lens'] and n['shot'] == 'S1', n
assert n['motions'] == note['motions'] and 'the chosen data and its program' in n['text'], n
assert z['state'] == 'left' and z['addressed'] == ['shot', 'plan', 'data'] and z['reach'] == 'shot' and z['numbers']['rms'] == 0.7 and z['version'] == 'planned', z
assert z['about'] == ['LIFE_ballA'] and 'the author of the shot' in z['why'] and 'the simulation' in z['why'], z
assert len(proofrun._items(run, 'data', note, cfg)) == 3 and len(closure.items(run, source='proof')) == 3, 'read again: nothing twice'
pending = proofrun._items(run, 'farm', dict(state='pending', waited_s=0.0), cfg)
assert len(pending) == 1 and pending[0]['kind'] == 'pending' and pending[0]['open_reason']['class'] == 'unverified' and 'not there' in pending[0]['why'], pending
# the lock's camera still shows it too small: the item of the data phase says so; the farm's camera does not: cured by rule
write(run / 'stage' / '4-shots.json', dict(shots=dict(S1=dict(winner='S1a'))))
still = proofrun._items(run, 'lock', dict(state='done', summary='verified', sizes=[size_row('too small')]), cfg)
old = closure.items(run, source='proof')
first = next(x for x in old if x['id'] == z['id'])
assert first['state'] == 'left' and first['open_reason']['class'] == 'still' and first['after'] == 'still' and first['after_version'] == 'S1a', first
assert [x['addressed'] for x in still] == [['shot', 'data']] and still[0]['version'] == 'S1a'
write(run / 'farm' / 'plan.json', dict(groups=[dict(sid='S1', frames=12, version='S1fix')]))
# (the verdict that was pending above has come, and this run holds no report of the farm phase: the reading that would cure it raises nothing and
# cures nothing. Held HERE by assertions, at the first place a test reaches it: an error of that reading would otherwise end the test as an error
# of the test's own and no row would say what is wrong)
stood = next(x for x in closure.items(run, source='proof') if x['id'] == pending[0]['id'])
assert not (run / 'proof_at' / 'farm' / 'proof.json').exists() and (stood['kind'], stood['state']) == ('pending', 'left') and 'closing' not in stood, stood
try:
    proofrun._items(run, 'farm', dict(state='done', summary='verified', sizes=[size_row('can be compared', 'steps to compare')]), cfg)
except Exception as e:                                     # (an error of the reading, or the door's refusal of a report without its digest)
    raise AssertionError('a verdict that came whose report is not there: the reading that would cure it raised %r' % (e,))
gone = next(x for x in closure.items(run, source='proof') if x['id'] == pending[0]['id'])
assert gone == stood, 'a verdict that came whose report is not there is cured, or the item is not as it stood: %r' % (gone,)
for fid in (z['id'], still[0]['id']):
    it = next(x for x in closure.items(run, source='proof') if x['id'] == fid)
    assert it['state'] == 'note' and it['after'] == 'cured' and it['after_version'] == 'S1fix' and it['closing']['answer'] == 'cured', it
    assert 'rule' not in it['closing'], \
        'a closing by intake carries `closing.rule`: that is the name of the program that raised a finding, and intake does not write it: %r' % (it['closing'],)
    assert (it['closing']['by'], it['closing'].get('rule_words')) == ('rule:proof_verdict', 'the size of the led motion in the picture'), it['closing']      # who answered: the task of the farm phase
    assert it['closing']['asked_of']['version'] == 'S1fix' and it['closing']['evidence'] == 'proof_at/farm/proof.json'
print('the proof\'s items: failed, not checked (with what is needed), pending, a size with its addressees; the next camera cures it or it stands')

# ---------------------------------------------------------------- 5b. an earlier item is asked again; a phase is made again when its data was replaced
PROG, PIC = 'The program run twice, as the scene runs it', 'The picture against the data: S1'
ledger = lambda r: {x['id']: x for x in closure.items(r, source='proof')}
# a failed test of a shot's render (the farm phase lists that row): its cure lies in the shot, or where the row itself says, with its reason
rr = root / 'render'
(rr / 'hand').mkdir(parents=True)
write(rr / 'hand' / 'contracts.json', dict(shots=[dict(id='S1', frames=12), dict(id='S2', frames=12)], data=dict(channels=[])))
ren = proofrun._items(rr, 'farm', dict(state='done', summary='failed', failed_why=[
    dict(test=REN, kind='truth', why='the lid is 3 px off'),
    dict(test=REN.replace('S1', 'S2'), kind='truth', why='the hob is unbound', reach='set', reach_why='HOB_fuel is keyed in set/region.py',
         beside=[dict(id='HOB_fuel', kind='Key', curves=73)])]), cfg)
assert [(x['shot'], x['reach'], x['reach_by'], x['open_reason']['class'], x['verify_by']['test'][-2:]) for x in ren] == [
    ('S1', 'shot', 'proof', 'bounds', 'S1'), ('S2', 'set', 'proof', 'upstream_not_offered', 'S2')], ren
assert 'a cure needs the set, which an earlier stage locked' in ren[1]['why'] and '(HOB_fuel is keyed in set/region.py)' in ren[1]['why'], ren[1]
assert ren[1]['reach_why'] == 'HOB_fuel is keyed in set/region.py' and ren[1]['beside'] == [dict(id='HOB_fuel', kind='Key', curves=73)] and 'beside' not in ren[0], ren
# the farm's report makes both tests again: the program test is as expected there (cured, by the rule), the picture still cannot be checked
proofrun._items(run, 'farm', dict(state='done', summary='not verified', verified_tests=[PROG],
                                  not_verified=[dict(test=PIC, kind='picture', why='not checked: the lens', needs='a prediction through the lens')]), cfg)
now = ledger(run)
a, b = now[f['id']], now[n['id']]
assert a['state'] == 'note' and a['after'] == 'cured' and a['open_reason'] is None and (a['closing']['by'], a['closing'].get('rule_words')) == (
    'rule:proof_verdict', 'the same test of the proof on the frames of the farm'), a
# (this run pins no data: the closing of a test that names no shot was asked of no version, and it cannot name the data either. It says so in
# plain words and carries no pin. The item's `after_version` and `put_to` keep the proof's own short name, which is what they were: the first 12
# hex of the SHA-256 of "null")
NO_RECORD = 'no record of the run names chosen data (data/choice.json, stage/2-build.json, stage/1-solo.json)'
assert a['closing']['asked_of'] == dict(version=None, proof=None, no_data=NO_RECORD) and a['closing']['evidence'] == 'proof_at/farm/proof.json', a['closing']
assert a['after_version'] == 'data:' + hashlib.sha256(b'null').hexdigest()[:12] == 'data:74234e98afe7' and a['put_to'] == {'farm': 'data:74234e98afe7'}, a
assert b['state'] == 'left' and b['open_reason']['class'] == 'unverified' and b['after'] == 'unverified' and b['after_version'] == 'S1fix' and b['put_to'] == {'farm': 'S1fix'}, b
assert intake.tier(b) == 1 and intake.tier(dict(b, after='still', open_reason={'class': 'still'})) == 2, 'answered "still" by a later phase: no check that was not made any more'
assert 'could not be made there' in b['why'] and any(x['id'].endswith('@farm') and x['question'] == PIC for x in now.values()), b
count = len(now)
proofrun._items(run, 'farm', dict(state='done', summary='failed', failed_why=[dict(test=PROG, kind='program', why='other bytes')]), cfg)
assert ledger(run)[f['id']]['after'] == 'cured' and len(ledger(run)) == count + 1, 'asked once of a phase and a version; the farm states its own failure as its own item'

# a run whose data phase was handed out; then the chosen data is another: the phase is made again, what it had found is marked
r2 = root / 'again'
for d in ('tasks', 'hand/data', 'data', 'stage', 'q/done'):
    (r2 / d).mkdir(parents=True)
write(r2 / 'hand' / 'contracts.json', dict(fps=24, shots=[dict(id='S1', frames=12, data=True, targets=[dict(part='LIFE_ballA')])], data=dict(channels=[dict(name='lid')])))
(r2 / 'hand' / 'data' / 'channels.npz').write_bytes(b'one')
write(r2 / 'hand' / 'data' / 'META.json', {})
write(r2 / 'data' / 'choice.json', dict(chosen='sim_a', pin={'data/channels.npz': 'aaa'}))
handed, said = [], []


def hand_out(name, files, cmd, **kw):
    handed.append(name)
    write(r2 / 'tasks' / (name + '.json'), dict(name=name))


con = r2 / 'hand' / 'contracts.json'
assert proofrun.phase_begin(r2, 'data', con, cfg, task=hand_out, log=lambda *a: said.append(a)) == 'proof_data', said
assert proofrun.phase_begin(r2, 'data', con, cfg, task=hand_out, log=lambda *a: None) == 'proof_data' and proofrun.generation(r2, 'data') == 1, 'a second start: the same task'
assert proofrun.phase_again(r2, 'data', con, cfg, task=hand_out, log=lambda *a: None) is None and proofrun.phase_again(r2, 'lock', con, cfg, task=hand_out) is None
first = proofrun.data_tag(r2)
made = proofrun._items(r2, 'data', dict(state='done', summary='failed', failed_why=[dict(test=PROG, kind='program', why='different bytes')],
                                        sizes=[size_row('smaller than a region')]), cfg)
assert sorted(x['id'].rpartition('@')[2] for x in made) == ['data', 'data'] and all('generation' not in x for x in made), made
write(r2 / 'data' / 'choice.json', dict(chosen='sim_re1', pin={'data/channels.npz': 'bbb'}))
assert proofrun.replaced(r2, cfg, 'data', lib.read_json(r2 / 'proof_at' / 'data' / 'SPEC.json'))['what'] == 'the chosen data' and proofrun.data_tag(r2) != first
assert proofrun.phase_again(r2, 'data', con, cfg, task=hand_out, log=lambda *a: said.append(a), station=dict(stage='5-fix', min=90.0)) == 'proof_data_r2', said
assert handed == ['proof_data', 'proof_data', 'proof_data_r2'] and proofrun.phase_task(r2, 'data') == 'proof_data_r2' and proofrun.generation(r2, 'data') == 2
was = lib.read_json(r2 / 'proof_at' / 'data-replaced-1' / 'REPLACED.json')
assert was['task'] == 'proof_data' and was['again'] == 'proof_data_r2' and was['before']['map'] == {'data/channels.npz': 'aaa'} and was['now']['map'] == {'data/channels.npz': 'bbb'}, was
spec = lib.read_json(r2 / 'proof_at' / 'data' / 'SPEC.json')
assert spec['task'] == 'proof_data_r2' and spec['generation'] == 2 and spec['pinned']['map'] == {'data/channels.npz': 'bbb'}, spec
for x in ledger(r2).values():                              # what the first making found: about the bytes before, so not verified of the bytes now
    assert x['state'] == 'left' and x['open_reason']['class'] == 'unverified' and x['replaced']['again'] == 'proof_data_r2' and 'was replaced since' in x['why'], x
    assert x['needs'] == ['the same test on what replaced it'] and intake.tier(x, {'S1': 'S1fix'}) == 3, x
assert proofrun.phase_again(r2, 'data', con, cfg, task=hand_out, log=lambda *a: None) is None and handed[-1] == 'proof_data_r2', 'made again once'
# the second making: the program test is as expected on the new bytes (the old item is cured by the rule), the size is still too small (a new
# item of the second making; the old one says still)
again = proofrun._items(r2, 'data', dict(state='done', summary='verified', verified_tests=[PROG], sizes=[size_row('smaller than a region')]), cfg)
now = ledger(r2)
old_t = next(x for x in now.values() if x['kind'] == 'test failed')
old_z = next(x for x in now.values() if x['kind'] == 'size' and x['id'].endswith('@data'))
# (asked of the chosen data, no version: the record that names the choice and the digest of its pin, made again here from what this row wrote. The
# item's `after_version` and `put_to` keep the short name they had: `data:` and the first 12 hex of that digest)
PIN2 = hashlib.sha256(json.dumps(dict(map={'data/channels.npz': 'bbb'}, record='data/choice.json'), sort_keys=True).encode()).hexdigest()
assert old_t['state'] == 'note' and old_t['after'] == 'cured' and old_t['closing']['asked_of'] == dict(version=None, proof=None, pin=PIN2, data='data/choice.json'), old_t
assert old_t['after_version'] == 'data:' + PIN2[:12] == proofrun.data_tag(r2) and old_t['put_to'] == {'data.r2': 'data:' + PIN2[:12]}, old_t
assert (old_t['closing']['by'], old_t['closing'].get('rule_words')) == ('rule:proof_data_r2', 'the same test of the proof on the chosen data and its program'), \
    'the closing does not name the task that made the phase again, whose report was read: %r' % (old_t['closing'],)
assert old_z['state'] == 'left' and old_z['open_reason']['class'] == 'still' and old_z['put_to'] == {'data.r2': 'planned'}, old_z
assert [x['id'].rpartition('@')[2] for x in again] == ['data.r2'] and again[0]['generation'] == 2 and again[0]['kind'] == 'size' and len(now) == 3, again
assert len(proofrun._items(r2, 'data', dict(state='done', summary='verified', verified_tests=[PROG], sizes=[size_row('smaller than a region')]), cfg)) == 1
assert ledger(r2) == now, 'read again: nothing changes'
print('an earlier item is asked again by the same test of a later report (cured by the rule, still, could not be told); a phase whose data '
      'was replaced is made again as proof_data_r2 and its findings are marked')

# WHAT A CLOSING OF THE PROOF WAS ASKED OF. One thing, and `asked_of.pin` is the digest of that one: a version of a shot; a list of versions (the one
# test that reads the lock record of every shot); a report (the verdict that came, below); or the chosen data, by the record that names the choice
# and the digest of its pin, which ONE function makes for who writes and who reads (proofrun.data_pin). `asked_of.version` is never the proof's
# short name `data:<12 hex>` and never the word `planned`: those stay where the proof counts what it has asked (`after_version`, `put_to`).
pin_of = lambda pinned: hashlib.sha256(json.dumps(pinned, sort_keys=True).encode()).hexdigest()      # data_tag()'s expression as it was before data_pin() was there, written out here
dp = root / 'asked_of'
for d in ('tasks', 'hand/data', 'data', 'stage', 'q/done', 'farm'):
    (dp / d).mkdir(parents=True)
write(dp / 'hand' / 'contracts.json', dict(fps=24, shots=[dict(id='S1', frames=12, data=True, targets=[dict(part='LIFE_ballA')])], data=dict(channels=[dict(name='lid')])))
(dp / 'hand' / 'data' / 'channels.npz').write_bytes(b'one')
write(dp / 'hand' / 'data' / 'META.json', {})
dp_con, dp_pin = dp / 'hand' / 'contracts.json', lambda word: dict(map={'data/channels.npz': word, 'simulate.py': 'p' + word}, record='data/choice.json')
dp_task = lambda name, files, cmd, **kw: write(dp / 'tasks' / (name + '.json'), dict(name=name))
dp_item = lambda kind: next(x for x in ledger(dp).values() if x['kind'] == kind and x['id'].endswith('@data'))
write(dp / 'data' / 'choice.json', dict(chosen='sim_a', pin=dp_pin('aaa')['map']))
assert proofrun.phase_begin(dp, 'data', dp_con, cfg, task=dp_task, log=lambda *a: None) == 'proof_data'
proofrun._items(dp, 'data', dict(state='done', summary='failed', failed_why=[dict(test=PROG, kind='program', why='different bytes')],
                                 sizes=[size_row('smaller than a region')]), cfg)
write(dp / 'data' / 'choice.json', dict(chosen='sim_re1', pin=dp_pin('bbb')['map']))
assert proofrun.phase_again(dp, 'data', dp_con, cfg, task=dp_task, log=lambda *a: None) == 'proof_data_r2'
proofrun._items(dp, 'data', dict(state='done', summary='verified', verified_tests=[PROG], sizes=[size_row('large enough')]), cfg)
t, z = dp_item('test failed'), dp_item('size')
# (1) an item of no shot, cured by the same test: no version, the record, the pin made again here; the proof's short name where it was, by value
assert t['closing']['asked_of'] == dict(version=None, proof=None, pin=pin_of(dp_pin('bbb')), data='data/choice.json'), \
    'the closing of a test that names no shot does not name the chosen data by its record and its pin: %r' % (t['closing']['asked_of'],)
assert (t['after_version'], t['put_to']) == ('data:' + pin_of(dp_pin('bbb'))[:12], {'data.r2': 'data:' + pin_of(dp_pin('bbb'))[:12]}), \
    'the proof\'s own count of what it asked is not what it was: %r' % ((t['after_version'], t['put_to']),)
# (2) a shot's item at the data phase (the size, through the planned camera): the data form too, and the plain word that the scene file of the
# planned camera was read and is pinned by nothing. No second pin. The word `planned` stays in the proof's count
assert z['closing']['asked_of'] == dict(version=None, proof=None, pin=pin_of(dp_pin('bbb')), data='data/choice.json', also_read=proofrun.PLANNED_READ), \
    'the size closing of the data phase does not name the data and say what else was read: %r' % (z['closing']['asked_of'],)
assert (z['after_version'], z['put_to'], z['version']) == ('planned', {'data.r2': 'planned'}, 'planned') and 'not pinned' in proofrun.PLANNED_READ, z
# (3) one function for who writes and who reads. The writer has the scheduler's config (its defaults with RUN/config.json laid over them), a reader
# has only the run: data_pin() reads RUN/config.json itself where it is given none. The same pin, with `kit` absent ...
SCHED = dict(mode='team', proof=False, intake=False, data=False)      # (a stand-in for the scheduler's defaults, sched.py: `kit` is not among them)
write(dp / 'config.json', dict(proof=True, proof_at=['data', 'lock', 'farm'], intake=True))
assert proofrun.data_pin(dp, dict(SCHED, **lib.read_json(dp / 'config.json'))) == proofrun.data_pin(dp) == ('data/choice.json', pin_of(dp_pin('bbb'))), proofrun.data_pin(dp)
# ... and with `kit` set. MADE UP: the other kit is a stand-in written here, a pinned() that reads the same record another way (as the first form
# of the base's own pinned() did: the first map with a digest for data/channels.npz, also one level down, and only the values that are text)
(root / 'kit_other').mkdir()
(root / 'kit_other' / 'proofs.py').write_text('import json\nfrom pathlib import Path\n\n\ndef pinned(run):\n'
                                              '    rec = json.loads((Path(run) / "data" / "choice.json").read_text())\n'
                                              '    for v in [rec.get("pin")] + [x.get("pin") for x in (rec.get("versions") or {}).values() if isinstance(x, dict)]:\n'
                                              '        if isinstance(v, dict) and "data/channels.npz" in v:\n'
                                              '            return dict(map={k: x for k, x in v.items() if isinstance(x, str)}, record="data/choice.json")\n'
                                              '    return None\n')
write(dp / 'config.json', dict(proof=True, proof_at=['data', 'lock', 'farm'], intake=True, kit=str(root / 'kit_other')))
with_kit = dict(SCHED, **lib.read_json(dp / 'config.json'))
assert proofrun.data_pin(dp, with_kit) == proofrun.data_pin(dp) == ('data/choice.json', pin_of(dp_pin('bbb'))), 'a plain choice: both kits read the same pin'
write(dp / 'data' / 'choice.json', dict(chosen='sim_re1', pin=dict(dp_pin('bbb')['map'], **{'data/META.json': 1234})))      # a value that is no digest
assert proofrun.data_pin(dp, with_kit) == proofrun.data_pin(dp) == ('data/choice.json', pin_of(dp_pin('bbb'))), 'writer and reader differ on a run that sets `kit`'
assert proofrun.data_pin(dp, {})[1] == pin_of(dict(map=dict(dp_pin('bbb')['map'], **{'data/META.json': 1234}), record='data/choice.json')) != pin_of(dp_pin('bbb')), \
    'the tree\'s own kit and the kit of the run make the same pin of a record they read differently'
# (4) a pin of nothing is no pin: data_pin() refuses by name (NoDataPin), in three cases; data_tag() keeps in each the value it had before data_pin() was there
write(dp / 'data' / 'choice.json', dict(chosen='sim_re1', versions=dict(sim_re1=dict(pin=dp_pin('bbb')['map']))))      # the pin one level down
assert proofrun.data_pin(dp) == ('data/choice.json', pin_of(dp_pin('bbb'))), 'MADE UP: the other kit finds the map one level down'
refused = []
for words, c, wants in (('the tree\'s kit reads no map at the top of the record', {}, 'names the chosen data and pins no file of it'),
                        ('no kit at that place', dict(kit=str(root / 'no_such_kit')), 'the kit of the run could not be read')):
    try:
        refused.append((words, proofrun.data_pin(dp, c)))
    except Exception as e:
        assert isinstance(e, proofrun.NoDataPin) and wants in str(e), 'data_pin() refuses otherwise than by its own name (%s): %r' % (words, e)
assert not refused, 'data_pin() gave a pin of nothing: %r' % (refused,)
assert proofrun.data_tag(dp, {}) == 'data:' + pin_of(dict(map={}, record='data/choice.json'))[:12] == 'data:ebacbab5312f', proofrun.data_tag(dp, {})
try:
    proofrun.data_tag(dp, dict(kit=str(root / 'no_such_kit')))
    raise AssertionError('data_tag() names data where the kit of the run is not there; it raised before data_pin() was there')
except OSError:
    pass
(dp / 'data' / 'choice.json').write_text('{ not json')
try:
    raise AssertionError('data_pin() gave a pin of a choice that cannot be read: %r' % (proofrun.data_pin(dp, {}),))
except proofrun.NoDataPin as e:
    assert 'pins no file of it' in str(e), str(e)
assert proofrun.data_tag(dp, {}) == 'data:ebacbab5312f'
(dp / 'data' / 'choice.json').unlink()
try:
    raise AssertionError('data_pin() gave a pin where no record names chosen data: %r' % (proofrun.data_pin(dp, {}),))
except proofrun.NoDataPin as e:
    assert str(e) == NO_RECORD, str(e)
assert proofrun.data_tag(dp, {}) == 'data:' + hashlib.sha256(b'null').hexdigest()[:12] == 'data:74234e98afe7'
# (5) the data is replaced once more and the phase made again: the same test is put to the CURED note again, and here it fails. The note stands
# as still, and the proof's count names the third pin
write(dp / 'config.json', dict(proof=True, proof_at=['data', 'lock', 'farm'], intake=True))
write(dp / 'data' / 'choice.json', dict(chosen='sim_re2', pin=dp_pin('ccc')['map']))
assert proofrun.phase_again(dp, 'data', dp_con, cfg, task=dp_task, log=lambda *a: None) == 'proof_data_r3'
proofrun._items(dp, 'data', dict(state='done', summary='failed', failed_why=[dict(test=PROG, kind='program', why='other bytes again')], sizes=[]), cfg)
t = dp_item('test failed')
assert (t['state'], t['open_reason']['class'], t['after'], t['after_version']) == ('left', 'still', 'still', 'data:' + pin_of(dp_pin('ccc'))[:12]) \
    and t['put_to'] == {'data.r2': 'data:' + pin_of(dp_pin('bbb'))[:12], 'data.r3': 'data:' + pin_of(dp_pin('ccc'))[:12]}, \
    'a phase made again on replaced data did not put the same test to the note it had cured: %r' % (t,)
# (6) the farm phase asks both again. The test of no shot was asked of the data there too (the pin of the data as it is now). The size was asked of
# the version that went to the farm: a closing of that version is written over the one that named the data, with nothing of the data form left
write(dp / 'farm' / 'plan.json', dict(groups=[dict(sid='S1', version='S1fix', frames=12)]))
proofrun._items(dp, 'farm', dict(state='done', summary='verified', verified_tests=[PROG], sizes=[size_row('large enough')]), cfg)
t, z = dp_item('test failed'), dp_item('size')
assert t['closing']['asked_of'] == dict(version=None, proof=None, pin=pin_of(dp_pin('ccc')), data='data/choice.json') and t['put_to']['farm'] == 'data:' + pin_of(dp_pin('ccc'))[:12], t
assert z['closing']['asked_of'] == dict(version='S1fix', proof=None) and (z['after_version'], z['put_to']) == ('S1fix', {'data.r2': 'planned', 'farm': 'S1fix'}), \
    'the farm phase\'s repeat of the size did not write a closing of the version over the one of the data: %r' % (z['closing'],)
print('a closing of the proof names one thing: the chosen data by its record and the pin one function makes (never a pin of nothing), or a version; the proof\'s own short names stay in its count')

# The one test that names no shot and reads more than the data: "What the lock said about the data" reads the lock record of EVERY shot. After the
# data phase its closing is asked of the versions, as a list, with the saved file of each as that version's own lock states it (`blend_sha256` of
# check/check.json: the file the test READ) and their fingerprint as the pin. Where one version has no such record of its own lock (no check.json
# there; or the lock that was found is not that version's folder), the list stands without files and without a pin
assert proofrun._proofs(cfg)._lock_result([], lambda q: q)['title'] == proofrun.LOCKS, 'the kit names its test of the locks otherwise than the proof takes it'
for name, s2_lock, s2_check, whole in (('locks_whole', 'lock_S2a', True, True), ('locks_no_check', 'lock_S2a', False, False), ('locks_not_own', 'finish_S2', True, False)):
    lk = root / name
    for d in ('hand', 'farm', 's/lock_S1fix/work/out/check', 's/%s/work/out/check' % s2_lock):
        (lk / d).mkdir(parents=True)
    write(lk / 'hand' / 'contracts.json', dict(fps=24, shots=[dict(id='S1', frames=12, data=True), dict(id='S2', frames=12, data=True)], data=dict(channels=[dict(name='lid')])))
    write(lk / 'farm' / 'plan.json', dict(groups=[dict(sid='S1', version='S1fix', frames=12, blend=str(lk / 's/lock_S1fix/work/out/scene_s1.blend')),
                                                  dict(sid='S2', version='S2a', frames=12, blend=str(lk / 's' / s2_lock / 'work/out/scene_s2.blend'))]))
    write(lk / 's/lock_S1fix/work/out/check/check.json', dict(rules={}, blend_sha256='c1' * 32))
    if s2_check:
        write(lk / 's' / s2_lock / 'work/out/check/check.json', dict(rules={}, blend_sha256='c2' * 32))
    proofrun._items(lk, 'lock', dict(state='done', summary='failed', failed_why=[dict(test=proofrun.LOCKS, kind='lock', why='S2 pin (ANOTHER)')]), cfg)
    proofrun._items(lk, 'farm', dict(state='done', summary='verified', verified_tests=[proofrun.LOCKS]), cfg)
    it = next(x for x in ledger(lk).values() if x['id'].endswith('@lock'))
    files = {'S1fix': 'c1' * 32, 'S2a': 'c2' * 32}
    assert it['closing']['asked_of'] == dict(version=['S1fix', 'S2a'], proof=None, **(dict(pin=lib.fingerprint(files), pins=files) if whole else {}), read=proofrun.LOCKS_READ), \
        '%s: the closing of the test of the locks is not asked of the list of versions%s: %r' % (name, ' with the file of each' if whole else ', without files', it['closing']['asked_of'])
    assert it['after_version'] == 'data:74234e98afe7' == it['put_to']['farm'] and it['state'] == 'note', it
print('the test that reads the lock of every shot is asked of the versions as a list, each with the file its own lock states and their fingerprint; without files where one lock states none')

# A closing that names NONE of version, report, data. Two cases, each with its own plain word or none, and no third: a run that pins no data
# (`no_data`, above: NO_RECORD), and a shot's item after the data phase where the shot has no version when the test is made again. The door takes
# both: a refusal there would lose every other item of the phase. Such a closing names nothing a reader can hold.
# A shot that has no version at the FIRST asking of a phase is not asked at all (no name then and no name before: the item stands as it was) ...
nv = root / 'no_version'
for d in ('hand', 'farm'):
    (nv / d).mkdir(parents=True)
write(nv / 'hand' / 'contracts.json', dict(fps=24, shots=[dict(id='S1', frames=12, data=True)], data=dict(channels=[dict(name='lid')])))
proofrun._items(nv, 'lock', dict(state='done', summary='not verified', not_verified=[dict(test=PIC, kind='picture', why='too few frames', needs='a burst')]), cfg)
was = next(x for x in ledger(nv).values() if x['id'].endswith('@lock'))
assert proofrun._items(nv, 'farm', dict(state='done', summary='verified', verified_tests=[PIC]), cfg) == [] and ledger(nv) == {was['id']: was} and 'closing' not in was, \
    'a shot with no version at the first asking of a phase: something was written of it'
# ... MADE UP from here (the state is laid by hand: whether a flow of the tree gets there was not looked at): the farm named a version of the shot
# when the test was first asked there, and names none when the same phase is read again. The closing is written, it names nothing, and everything
# else the phase states is there after it
write(nv / 'farm' / 'plan.json', dict(groups=[dict(sid='S1', version='S1fix', frames=12)]))
proofrun._items(nv, 'farm', dict(state='done', summary='not verified', not_verified=[dict(test=PIC, kind='picture', why='too few frames', needs='a burst')]), cfg)
(nv / 'farm' / 'plan.json').unlink()
after = proofrun._items(nv, 'farm', dict(state='done', summary='failed', verified_tests=[PIC], failed_why=[dict(test=PROG, kind='program', why='different bytes')],
                                         not_verified=[dict(test='The camera against the data: S1', kind='camera', why='no camera', needs='a camera')]), cfg)
it = next(x for x in ledger(nv).values() if x['id'].endswith('@lock'))
assert it['state'] == 'note' and it['closing']['asked_of'] == dict(version=None, proof=None) and it['after_version'] is None and it['put_to'] == {'farm': None}, \
    'a shot with no version where it had one: the closing of its test is not written, or names something: %r' % (it,)
assert sorted(x['question'] for x in after) == sorted([PROG, 'The camera against the data: S1']) and len(ledger(nv)) == 4 \
    and all(x['state'] == 'left' for x in ledger(nv).values() if x['id'] != it['id']), 'the phase\'s other items are not all there: %r' % (after,)
# ... and the door refuses what would name TWO things, or one pin read two ways, before anything is written
closure.add(nv, 'close', 'S1', 'two', 'the strap hangs loose', version='S1a')
two, before = next(x for x in closure.items(nv) if x['id'] == 'close:S1:two'), (nv / closure.LEDGER).read_bytes()
for kw in (dict(version='S1fix', report='proof/proof.json'), dict(version='S1fix', data='data/choice.json'), dict(version=None, report='proof/proof.json', data='data/choice.json'),
           dict(version=['S1fix', 'S2a'], data='data/choice.json'), dict(version='S1fix', pins={'S1fix': 'c1' * 32}),
           dict(version=['S1fix', 'S2a'], pins={'S1fix': 'c1' * 32}), dict(version=['S1fix'], pins={'S1fix': 'c1' * 32}, pin='c1' * 32),
           dict(version=['S1fix'], pins={'S1fix': None}), dict(version='A', pins={'A': 'c1' * 32}), dict(version='S1fix', words=dict(file='c1' * 32)),
           dict(version=None, data='data/choice.json'), dict(version=None, report='proof/proof.json')):
    try:
        intake.cure(nv, two, 'does the strap hang loose', by='rule:a check made again', evidence='check.json', **kw)
        raise AssertionError('the door took a closing that is asked of two things, or whose pin can be read two ways or is not there: %r' % (kw,))
    except ValueError:
        pass
assert (nv / closure.LEDGER).read_bytes() == before, 'a refused closing wrote into the ledger'
print('a closing that names nothing is written in two cases, each said; one that would name two things, a pin of two readings, or a report or data without a pin is refused before anything is written')

# the same test, made again on a trial version of the data (proofrun.again, for a lane that keeps a version only where the cure is shown)
item = dict(id='proof:-:x@data', source='proof', kind='test failed', question=PROG, phase='data', state='left', verify_by=dict(rule='proof', phase='data', test=PROG))
told = lambda **kw: dict(dict(summary='x', failed_why=[], not_verified=[], verified_tests=[], sizes=[]), **kw)
ans = lambda it, t: proofrun.again_answer(it, t)[0]
assert ans(item, told(failed_why=[dict(test=PROG, why='other bytes')])) == 'still there' and ans(item, told(verified_tests=[PROG])) == 'cured'
assert ans(item, told(not_verified=[dict(test=PROG, why='no program')])) == 'unverified', 'a test without a verdict is never cured'
assert ans(item, told(verified_tests=[PIC])) == 'unverified' and 'has no test' in proofrun.again_answer(item, told())[1], 'a list without the test is never cured'
assert ans(dict(item, verify_by=None), told(verified_tests=[PROG])) == 'cured', 'an item without verify_by is asked by its question'
zitem = dict(id='proof:S1:z@data', source='proof', kind='size', question='size LIFE_ballA: S1', shot='S1', phase='data')
assert ans(zitem, told(sizes=[size_row('smaller than a region')])) == 'still there' and ans(zitem, told(sizes=[size_row('too small')])) == 'still there'
assert ans(zitem, told(sizes=[size_row('can be compared')])) == 'cured' and ans(zitem, told(sizes=[size_row('could not be told')])) == 'unverified'
assert ans(zitem, told(sizes=[dict(shot='S1', error='no camera')])) == 'unverified' and ans(zitem, told()) == 'unverified' and ans(dict(zitem, shot='S2'), told(sizes=[size_row('can be compared')])) == 'unverified'
# the list of a trial: the same phase's list, read from the trial's folders, pinned by the trial's own bytes
import simlane  # noqa: E402
trial = r2 / 'reopen' / 'r1' / 'version'
(trial / 'data').mkdir(parents=True)
(trial / 'data' / 'channels.npz').write_bytes(b'two')
write(trial / 'data' / 'META.json', {})
(trial / 'simulate.py').write_text('print(2)\n')
lockdir = r2 / 's' / 'lock_S1are1' / 'work' / 'out'
lockdir.mkdir(parents=True)
(lockdir / 'scene_s1.blend').write_bytes(b'blend')
tpin = proofrun.trial_pin(trial)
assert sorted(tpin['map']) == ['data/META.json', 'data/channels.npz', 'simulate.py'] and tpin['map'] == simlane.pinmap(trial) and tpin['record'] == str(trial.resolve()), tpin
own = (r2 / 'proof_at' / 'data' / 'SPEC.json').read_bytes()
spec, mounts = proofrun.phase_plan(r2, cfg, 'data', trial=dict(version=trial, locks={'S1': lockdir}))
assert mounts[0] == (str(trial.resolve()), 'data_from') and spec['data'] == 'data_from/data' and spec['program'] == 'data_from/simulate.py', (mounts, spec)
assert spec['pinned'] == tpin and spec['phase'] == 'data' and spec['sizes'] is True and spec['lock_rows'] is False and spec['trial']['locks'] == {'S1': str(lockdir.resolve())}, spec
assert spec['shots'][0]['blend'] == 'planned_S1/scene_s1.blend' and spec['shots'][0]['camera_of'] == 'the camera of the trial lock', spec['shots']
plain = proofrun.phase_plan(r2, cfg, 'data')[0]
assert 'trial' not in plain and plain['pinned']['map'] == {'data/channels.npz': 'bbb'} and plain['data'] == 'data_from/data', 'without a trial the list is the phase\'s own'
spec, mounts = proofrun.phase_plan(r2, cfg, 'lock', trial=dict(version=trial, locks={'S1': lockdir}))
assert spec['phase'] == 'lock' and spec['program_tests'] is False and spec['burst'] == 48 and spec['pinned'] == tpin and spec['data'] == 'data_from/data', spec
assert spec['shots'][0]['blend'] == 'shot_S1/scene_s1.blend' and spec['shots'][0]['camera_of'] == 'the camera of the trial lock' and spec['shots'][0]['frames'] == 12, spec['shots']
assert (str(lockdir.resolve()), 'shot_S1') in mounts and (str(trial.resolve()), 'data_from') in mounts, mounts
try:
    proofrun.phase_plan(r2, cfg, 'farm', trial=dict(version=trial, locks={}))
    raise AssertionError('a trial has no farm')
except ValueError:
    pass
# the row of a shot's render (config proof_truth of another package puts `truth` and its folder into plan()'s list): the farm phase
# keeps it, the lock phase takes it out of its list, with the folder
plain_plan = proofrun.plan


def with_truth(*a, **kw):
    spec, mounts = plain_plan(*a, **kw)
    mounts.append((str(r2 / 'truth'), 'truth'))
    spec.update(truth=dict(mode='judge', dir='truth'), mounts=[list(m) for m in mounts])
    return spec, mounts


proofrun.plan = with_truth
try:
    at_lock, m_lock = proofrun.phase_plan(r2, cfg, 'lock', trial=dict(version=trial, locks={'S1': lockdir}))
    at_farm, m_farm = proofrun.phase_plan(r2, cfg, 'farm')
finally:
    proofrun.plan = plain_plan
assert 'truth' not in at_lock and not [m for m in m_lock if m[1] == 'truth'] and not [m for m in at_lock['mounts'] if m[1] == 'truth'], (at_lock, m_lock)
assert at_farm['truth'] == dict(mode='judge', dir='truth') and [m for m in m_farm if m[1] == 'truth'], at_farm
assert proofrun.phase_plan(r2, cfg, 'lock', trial=dict(version=trial, locks={'S1': lockdir}))[0] == {k: v for k, v in spec.items()}, 'without that key the lock list is what it was'
# again(): one task per phase and trial, a record of its own, nothing of the run's proof or ledger touched; no report is never a cure
book = (r2 / 'findings.json').read_bytes()
held_item = next(x for x in ledger(r2).values() if x['kind'] == 'test failed')
asked = dict(held_item, state='left', verify_by=dict(rule='proof', phase='data', test=PROG))
waited = []
r = proofrun.again(r2, cfg, asked, trial, {'S1': lockdir}, task=hand_out, wait=waited.append, log=lambda *a: None)
name = handed[-1]
assert name.startswith('proof_again_data_') and waited == [[name]] and r['by'] == [name] and r['record'] == 'proof_at/again/' + name, r
assert r['outcome'] == 'unverified' and 'no report' in r['reason'] and r['phase'] == 'data' and r['test'] == PROG, 'a task that left no report: never cured (%s)' % r
kept = lib.read_json(r2 / 'proof_at' / 'again' / name / 'SPEC.json')
assert kept['trial']['version'] == str(trial.resolve()) and kept['pinned'] == tpin and kept['phase'] == 'data', kept
assert proofrun.again(r2, cfg, asked, trial, {'S1': lockdir}, task=hand_out, wait=waited.append, log=lambda *a: None)['by'] == [name] and handed[-1] == name, 'the same trial: the same task'
(trial / 'data' / 'channels.npz').write_bytes(b'three')
other = proofrun.again(r2, cfg, asked, trial, {'S1': lockdir}, task=hand_out, wait=waited.append, log=lambda *a: None)
assert other['by'] != [name] and other['by'][0].startswith('proof_again_data_'), 'other bytes: another task'
late = proofrun.again(r2, cfg, dict(asked, verify_by=dict(rule='proof', phase='farm', test=PROG)), trial, {}, task=hand_out, wait=waited.append)
assert late['outcome'] == 'unverified' and late['by'] == [] and 'a trial version has none' in late['reason'] and len(waited) == 3, late
assert proofrun.again(r2, cfg, dict(asked, source='election'), trial, {}, task=hand_out)['outcome'] == 'unverified'
assert proofrun.again(r2, cfg, asked, r2 / 'nowhere', {}, task=hand_out)['outcome'] == 'unverified' and len(waited) == 3, 'a folder without data: nothing is handed out'
assert proofrun.again(r2, cfg, asked, trial, {'S1': lockdir}, task=hand_out, until=0)['outcome'] == 'unverified', 'out of time: never cured'
# the task ended and what it left is no report of this list (nothing admitted, a report without its text or its table, a report that disagrees with its
# own summary, a file that is gone): unverified with the reader's own words, never cured, whatever the exit code says
write(r2 / 'q' / 'done' / (other['by'][0] + '.json'), dict(name=other['by'][0], rc=0))
ended = proofrun.again(r2, cfg, asked, trial, {'S1': lockdir}, task=hand_out, wait=waited.append, log=lambda *a: None)
assert ended['outcome'] == 'unverified' and ended['by'] == other['by'] and 'left no report that answers this list' in ended['reason'], ended
reader = proofrun._admitted
for refusal in (ValueError('incomplete proof report'), ValueError('no admitted proof generation'), ValueError('proof report and completion summary disagree'),
                OSError('the folder is gone'), KeyError('ok'), TypeError('no list')):
    def refused(*a, _e=refusal, **kw):
        raise _e
    proofrun._admitted = refused
    try:
        got = proofrun.again(r2, cfg, asked, trial, {'S1': lockdir}, task=hand_out, wait=waited.append, log=lambda *a: None)
    finally:
        proofrun._admitted = reader
    assert got['outcome'] == 'unverified' and 'left no report that answers this list: ' + repr(refusal)[:40] in got['reason'] and got['newly_failed'] == [], (refusal, got)
# the task ended, what it left was admitted, and nothing of it could be gathered as a report: unverified
gatherer = proofrun.gather
proofrun._admitted, proofrun.gather = (lambda *a, **kw: r2 / 'nowhere'), (lambda *a, **kw: None)
try:
    empty = proofrun.again(r2, cfg, asked, trial, {'S1': lockdir}, task=hand_out, wait=waited.append, log=lambda *a: None)
finally:
    proofrun._admitted, proofrun.gather = reader, gatherer
assert empty['outcome'] == 'unverified' and 'left no report (exit 0)' in empty['reason'] and empty['newly_failed'] == [], 'a task that ended and left no report: never cured (%s)' % empty


def no_room(*a, **kw):                                       # the stage's clock: no task is started after it
    raise lib.StartBusy('the stage has no time left')


busy = proofrun.again(r2, cfg, asked, trial, {'S1': lockdir}, task=no_room, wait=waited.append, until=time.time() + 60, log=lambda *a: None)
assert busy['outcome'] == 'unverified' and 'could not be started before the deadline' in busy['reason'] and busy['by'] == other['by'], 'out of time before the task started: never cured (%s)' % busy


def broken(*a, **kw):                                        # again() itself fails (a task that cannot be handed out): it never raises, and never cures
    raise RuntimeError('the queue is gone')


said_again = []
fell = proofrun.again(r2, cfg, asked, trial, {'S1': lockdir}, task=broken, wait=waited.append, log=lambda *a: said_again.append(a))
assert fell['outcome'] == 'unverified' and 'could not be made again' in fell['reason'] and 'the queue is gone' in fell['reason'] and said_again, 'again() failed: never cured (%s)' % fell
assert (r2 / 'findings.json').read_bytes() == book and (r2 / 'proof_at' / 'data' / 'SPEC.json').read_bytes() == own, 'the ledger and the phase\'s own files are what they were'
assert sorted(p.name for p in (r2 / 'proof_at').iterdir()) == ['again', 'data', 'data-replaced-1'], sorted(p.name for p in (r2 / 'proof_at').iterdir())
print('the same test made again on a trial version: the phase\'s list on the trial\'s folders and pin, one task per trial, a record of its own; '
      'cured only by a report that holds the test as expected; a missing or an incomplete report is unverified')

# with what the rule was made again (rule, limits, raised, about): there only where the test was made again and its report read; made again
# unchanged, limits == raised.limits; another limit of the list or another contract, and they differ; a name of bytes is no limit
FOUR = {'rule', 'limits', 'raised', 'about'}
for x in (r, other, late, ended, got, empty, busy, fell):
    assert not FOUR & set(x), 'no report was read, and the answer says with what the rule was made: %s' % sorted(FOUR & set(x))
import evidence  # noqa: E402


def handed_as_lib(name, files, cmd, **kw):                   # a task as lib makes it: beside the task, the digests of the files it was handed
    hand_out(name, files, cmd, **kw)
    write(r2 / 's' / name / 'attachments.json', lib.question('', 'code', files)[1])


def left(name, ok=True):                                     # ... and the report it left, as the tests leave their rows
    out = r2 / 's' / name / 'work' / 'out'
    out.mkdir(parents=True, exist_ok=True)
    rep = proofs.report(out, [dict(kind='program', title=PROG, ok=ok, says='a stand-in')], title='a stand-in')
    write(out / 'done.json', dict(rep, seconds=1.0))
    write(r2 / 'q' / 'done' / (name + '.json'), dict(name=name, rc=0))


def made_again(item, cfg_, trial_=None, ok=True, **kw):
    """again() with a task that leaves a report and a reader that admits it; a trial of other bytes is a task of its own."""
    (trial / 'data' / 'channels.npz').write_bytes(trial_ or b'three')
    seen = []

    def task(name, files, cmd, **more):
        handed_as_lib(name, files, cmd, **more)
        left(name, ok)
        seen.append(name)
    proofrun._admitted = lambda run_, name, spec_, pinned=None: r2 / 's' / name / 'work' / 'out'
    try:
        return proofrun.again(r2, cfg_, item, trial, {'S1': lockdir}, task=task, wait=waited.append, log=kw.get('log') or (lambda *a: None)), seen[-1]
    finally:
        proofrun._admitted = reader


asked1 = {k: v for k, v in asked.items() if k != 'generation'}       # the first making of the phase raised it (it is set aside as data-replaced-1)
assert int(asked.get('generation') or 1) == 1 and proofrun.generation(r2, 'data') == 2
first_spec, second_spec = r2 / 'proof_at' / 'data-replaced-1' / 'SPEC.json', r2 / 'proof_at' / 'data' / 'SPEC.json'
back, t = made_again(asked1, cfg)
assert back['outcome'] == 'cured' and back['rule'] == proofrun.RULE == asked['verify_by']['rule'] == 'proof', back
assert back['about'] == dict(version=str(trial.resolve()), locks={'S1': str(lockdir.resolve())}), back['about']
assert 'raised' not in back and back['limits']['contract'] == evidence.digest(con), 'the task that raised it has no record of its files: `raised` is not there (%s)' % back
for task_name, spec_file in (('proof_data', first_spec), ('proof_data_r2', second_spec)):
    write(r2 / 's' / task_name / 'attachments.json', lib.question('', 'code', [(spec_file, 'SPEC.json'), (con, 'contracts.json')])[1])
back, t = made_again(asked1, cfg)
lim = back['limits']
assert back['raised']['record'] == 'proof_at/data-replaced-1' and lim == back['raised']['limits'], 'made again unchanged: the same limits (%s)' % back
assert json.loads(json.dumps(lim)) == lim and not set(proofrun.NAMES) & (set(lim) - {'contract'}) and lim['contract'] == evidence.digest(con), lim
assert lim['shots'] == [dict(id='S1', frames=12, frames_before=0, kind=None, led=True)] and lim['phase'] == 'data' and lim['sizes'] is True and lim['fps'] == 24.0, lim
assert sorted(lim) == ['burst', 'contract', 'fps', 'lock_rows', 'phase', 'picture', 'pin', 'shots', 'sizes', 'telemetry'] and lim['pin'] is True, sorted(lim)
rec_a = lib.read_json(r2 / 'proof_at' / 'again' / t / 'answers.json')[str(asked['id'])]
assert not FOUR & set(rec_a) and rec_a['outcome'] == 'cured' and rec_a['version'] == str(trial.resolve()), 'answers.json is what it was: %s' % sorted(rec_a)
assert made_again(asked1, cfg)[0] == back, 'asked a second time: the same answer'
# an item of the second making: the list that raised it is the phase's own folder
ans2, _ = made_again(dict(asked, generation=2), cfg)
assert ans2['raised']['record'] == 'proof_at/data' and ans2['limits'] == ans2['raised']['limits'] == lim, ans2
assert 'raised' not in made_again(dict(asked, generation=3), cfg)[0], 'no making of that generation: no list that raised it'
# another limit of the list (the size test's floor): the limits differ, in that key; the outcome is the test's own and the caller decides
ans3, _ = made_again(asked1, dict(cfg, proof_resolve=dict(px=3.0)), b'four')
assert ans3['outcome'] == 'cured' and ans3['limits'] != ans3['raised']['limits'] and ans3['limits']['resolve'] == dict(px=3.0) and ans3['raised']['limits'] == lim, ans3
assert {k for k in set(ans3['limits']) | set(lim) if ans3['limits'].get(k) != lim.get(k)} == {'resolve'}, 'only that key differs'
# another contract (a bound of a channel changed between the raising and the trial): the limits differ, in the contract
contract_was = con.read_bytes()
write(con, dict(lib.read_json(con), data=dict(channels=[dict(name='lid', max=2.0)])))
try:
    ans4, _ = made_again(asked1, cfg, b'five')
finally:
    con.write_bytes(contract_was)
assert ans4['outcome'] == 'cured' and ans4['limits'] != ans4['raised']['limits'], 'another contract, and the limits are said to be the same'
assert {k for k in set(ans4['limits']) | set(lim) if ans4['limits'].get(k) != lim.get(k)} == {'contract'} and ans4['raised']['limits'] == lim, ans4
# the limits of the list that raised it are read with the record of files of ITS OWN task, not of the first task of the phase: the second making
# was handed another contract than the first, and an item of the second making says that one
second_record = r2 / 's' / 'proof_data_r2' / 'attachments.json'
record_was = second_record.read_bytes()
write(con, dict(lib.read_json(con), data=dict(channels=[dict(name='lid', max=3.0)])))
try:
    write(second_record, lib.question('', 'code', [(second_spec, 'SPEC.json'), (con, 'contracts.json')])[1])
    other_contract = evidence.digest(con)
finally:
    con.write_bytes(contract_was)
ans2c, _ = made_again(dict(asked, generation=2), cfg)
assert other_contract != lim['contract'] and ans2c['limits'] == lim and ans2c['raised']['limits'] == dict(lim, contract=other_contract), \
    'the second making is said with the contract the FIRST task was handed: %s' % (ans2c['raised'],)
assert made_again(asked1, cfg)[0]['raised']['limits'] == lim, 'the first making: with its own task\'s record'
second_record.write_bytes(record_was)
# the report summed up another way at the trial than when the item was raised (config proof_summary): the limits differ, in that key
ans7, _ = made_again(asked1, dict(cfg, proof_summary='three'), b'six')
assert ans7['raised']['limits'] == lim and {k for k in set(ans7['limits']) | set(lim) if ans7['limits'].get(k) != lim.get(k)} == {'summary'}, ans7
# a key this tree does not know counts as a limit; a name of bytes does not, in the list and in a shot's row
spec_now = lib.read_json(second_spec)
assert proofrun.limits(r2, 'proof_data_r2', dict(spec_now, floor=2)) == dict(lim, floor=2) and proofrun.limits(r2, 'proof_data_r2', spec_now) == lim
named = dict(spec_now, run='x', data='y', program='z', pinned=dict(map={}), mounts=[], trial=dict(version='v'), task='t', generation=7, film='f',
             shots=[dict(s, blend='b', camera_of='c', note='n', film_start=9, pictures={}) for s in spec_now['shots']])
assert proofrun.limits(r2, 'proof_data_r2', named) == lim, 'a name of bytes counts as a limit'
# what decides HOW MUCH is tested is a limit: which pictures of a shot were read (its row's `kind`: a reel against a burst), whether the list
# names a pin at all (without one every file beside the channels is held against the data, with one the files it names), and how the report sums
# up (config proof_summary). WHICH files a pin names is not compared: they are in `pinned`, a name of bytes
of_kind = lambda k: proofrun.limits(r2, 'proof_data_r2', dict(spec_now, shots=[dict(s, kind=k) for s in spec_now['shots']]))  # noqa: E731
assert of_kind(None) == lim and of_kind('reel') != of_kind('burst') and {k for k in lim if of_kind('reel')[k] != lim[k]} == {'shots'}, 'a reel against a burst reads equal'
no_pin = proofrun.limits(r2, 'proof_data_r2', {k: v for k, v in spec_now.items() if k != 'pinned'})
assert no_pin == dict(lim, pin=False) == proofrun.limits(r2, 'proof_data_r2', dict(spec_now, pinned=None)), 'a list without a pin reads as a list with one'
assert proofrun.limits(r2, 'proof_data_r2', dict(spec_now, pinned=dict(map={'data/other.npz': 'x'}, record='elsewhere'))) == lim, 'the files a pin names are names of bytes'
assert proofrun.limits(r2, 'proof_data_r2', dict(spec_now, summary='three')) == dict(lim, summary='three'), 'how the report sums up is a limit'
assert proofrun.limits(r2, 'proof_data_r2', dict(spec_now, shots=[dict(s, frames=13) for s in spec_now['shots']])) != lim, 'the frames of a shot are a limit'
assert proofrun.limits(r2, 'no_such_task', spec_now) is None and proofrun.limits(r2, 'proof_data_r2', None) is None
# what cannot be said is not there, and never changes the answer of the test
reading, said_made = proofrun.limits, []


def unreadable(*a, **kw):
    raise RuntimeError('the record is gone')


proofrun.limits = unreadable
try:
    ans5, _ = made_again(asked1, cfg, log=lambda *a: said_made.append(a))
finally:
    proofrun.limits = reading
assert ans5['outcome'] == 'cured' and not FOUR & set(ans5) and any('is not said' in str(a) for a in said_made), ans5
ans6, _ = made_again(asked1, cfg, ok=False)
assert ans6['outcome'] == 'still there' and ans6['limits'] == ans6['raised']['limits'] == lim, 'not as expected: the limits are said all the same (%s)' % ans6
(trial / 'data' / 'channels.npz').write_bytes(b'three')
print('with what the rule was made again: rule, limits, raised, about only where a report was read; unchanged, the limits are equal; '
      'another limit or another contract, and they differ; a name of bytes is no limit; answers.json is what it was')

# `raised.record` is a NAME, and the name moves when the phase is made once more: `raised` also says which making it is (phase, generation, the
# digest of its list), and making() follows it to the folder it lies in now
r_first, r_second = back['raised'], ans2['raised']
assert sorted(r_second) == ['generation', 'limits', 'list', 'phase', 'record'] and (r_first['phase'], r_first['generation']) == ('data', 1), (r_first, r_second)
assert (r_second['phase'], r_second['generation'], r_second['record']) == ('data', 2, 'proof_at/data'), r_second
assert r_first['list'] == evidence.digest(first_spec) != r_second['list'] == evidence.digest(second_spec), 'the digest of the list each was raised by'
assert proofrun.making(r2, r_first) == 'proof_at/data-replaced-1' and proofrun.making(r2, r_second) == 'proof_at/data'
write(r2 / 'data' / 'choice.json', dict(chosen='sim_re2', pin={'data/channels.npz': 'ccc'}))       # the chosen data is replaced once more
assert proofrun.phase_again(r2, 'data', con, cfg, task=hand_out, log=lambda *a: None) == 'proof_data_r3' and proofrun.generation(r2, 'data') == 3
third_spec = r2 / 'proof_at' / 'data' / 'SPEC.json'
assert lib.read_json(third_spec)['generation'] == 3 and evidence.digest(third_spec) != r_second['list'], 'the name the answer kept is the folder of the LATER making now'
assert proofrun.making(r2, r_second) == 'proof_at/data-replaced-2' != r_second['record'], 'the making that raised it is not followed after it was set aside'
assert proofrun.limits(r2, 'proof_data_r2', lib.read_json(r2 / proofrun.making(r2, r_second) / 'SPEC.json')) == r_second['limits'] == lim, 'not the list it was raised by'
assert proofrun.making(r2, r_first) == 'proof_at/data-replaced-1', 'the first making is where it was'
ans2b, _ = made_again(dict(asked, generation=2), cfg)        # asked after the renaming: the same making, under the name it has now
assert ans2b['raised'] == dict(r_second, record='proof_at/data-replaced-2'), ans2b['raised']
# without a digest (a record of before): by the generation, among the makings that stand or were replaced
assert proofrun.making(r2, dict(phase='data', generation=2)) == 'proof_at/data-replaced-2' and proofrun.making(r2, dict(phase='data', generation=3)) == 'proof_at/data'
assert proofrun.making(r2, dict(phase='data')) == proofrun.making(r2, dict(phase='data', generation=1)) == 'proof_at/data-replaced-1', 'no generation named: the first making'
assert proofrun.making(r2, dict(phase='data', generation=4)) is None and proofrun.making(r2, dict(generation=2)) is None and proofrun.making(r2, None) is None
assert proofrun.making(r2, dict(r_second, list='0' * 64)) is None, 'a digest no list has: nothing is found, the generation is not used in its place'
# a redo sets the folder aside as <phase>-before-<time> and the count begins again at 1: the digest still finds the list, the generation alone does
# not look there (it would name the making of the same number after the redo)
third = dict(phase='data', generation=3, list=evidence.digest(third_spec))
(r2 / 'proof_at' / 'data').rename(r2 / 'proof_at' / 'data-before-1225-093000')
assert proofrun.making(r2, third) == 'proof_at/data-before-1225-093000' and proofrun.making(r2, dict(phase='data', generation=3)) is None
assert proofrun.making(r2, r_second) == 'proof_at/data-replaced-2' and proofrun.making(r2, r_first) == 'proof_at/data-replaced-1'
(r2 / 'proof_at' / 'data-before-1225-093000').rename(r2 / 'proof_at' / 'data')
print('the raising is followed after a renaming: raised names the making (phase, generation, the digest of its list); making() finds its folder '
      'after one more making set it aside and after a redo; the generation alone does not look before a redo')

# the limits of a LOCK-phase list, compared. The run has a lock of its own for S1 (the fix stage names it) that left a burst of its frames; the
# lock phase raised an item; the test is made again on a trial version with a trial lock of the shot that left a burst too: the same limits,
# `frame_digests` and the row's `kind` among them. A trial lock that left a reel is not as much tested: the limits differ, in the shot's row
r6 = root / 'lock_again'
for d in ('tasks', 'hand/data', 'data', 'stage', 'q/done', 'reopen/r1/version/data'):
    (r6 / d).mkdir(parents=True)
con6, trial6 = r6 / 'hand' / 'contracts.json', r6 / 'reopen' / 'r1' / 'version'
write(con6, dict(fps=24, shots=[dict(id='S1', frames=12, data=True)], data=dict(channels=[dict(name='lid')])))
for folder, content in ((r6 / 'hand', b'one'), (trial6, b'two')):
    (folder / 'data' / 'channels.npz').write_bytes(content)
    write(folder / 'data' / 'META.json', {})
write(r6 / 'data' / 'choice.json', dict(chosen='sim_a', pin={'data/channels.npz': 'aaa'}))


def a_lock(name, burst=True):
    """The out folder of a lock of S1: its saved file, its check, and a burst of twelve frames or a reel of every frame."""
    out = r6 / 's' / name / 'work' / 'out'
    (out / 'check' / 'reel').mkdir(parents=True)
    (out / 'scene_s1.blend').write_bytes(b'blend of ' + name.encode())
    write(out / 'check' / 'check.json', {})
    for f in range(1, 13):
        (out / 'check' / ('burst_f%04d.png' % f if burst else 'reel/f%04d.jpg' % f)).write_bytes(b'frame %d' % f)
    if not burst:                                            # (a reel is read only where its record names the bytes of its frames)
        write(out / 'check' / 'reel.json', dict(frames=list(range(1, 13)), sha256={'reel/' + q.name: proofs.digest(q) for q in sorted((out / 'check' / 'reel').iterdir())}))
    return out


def hand6(name, files, cmd, **kw):                           # a task as lib makes it: beside the task, the digests of the files it was handed
    write(r6 / 'tasks' / (name + '.json'), dict(name=name))
    write(r6 / 's' / name / 'attachments.json', lib.question('', 'code', files)[1])


def lock_again(lock, ok=True):
    def task(name, files, cmd, **more):
        hand6(name, files, cmd, **more)
        out = r6 / 's' / name / 'work' / 'out'
        out.mkdir(parents=True, exist_ok=True)
        write(out / 'done.json', dict(proofs.report(out, [dict(kind='program', title=PIC, ok=ok, says='a stand-in')], title='a stand-in'), seconds=1.0))
        write(r6 / 'q' / 'done' / (name + '.json'), dict(name=name, rc=0))
    proofrun._admitted = lambda run_, name, spec_, pinned=None: r6 / 's' / name / 'work' / 'out'
    try:
        return proofrun.again(r6, cfg, lock_asked, trial6, {'S1': lock}, task=task, wait=lambda names: None, log=lambda *a: None)
    finally:
        proofrun._admitted = reader


own_lock = a_lock('lock_S1a')
write(r6 / 'stage' / '5-fix.json', dict(shots={'S1': dict(blend=str(own_lock / 'scene_s1.blend'), dir=str(own_lock))}))
assert proofrun.phase_begin(r6, 'lock', con6, cfg, task=hand6, log=lambda *a: None) == 'proof_lock'
raised6 = proofrun._items(r6, 'lock', dict(state='done', summary='failed', failed_why=[dict(test=PIC, kind='picture', why='the lid is elsewhere')]), cfg)
lock_asked = dict(raised6[0], state='left', verify_by=dict(rule='proof', phase='lock', test=PIC))
same6 = lock_again(a_lock('lock_S1are1'))
lim6 = same6['limits']
assert same6['outcome'] == 'cured' and same6['phase'] == 'lock' and same6['raised']['record'] == 'proof_at/lock' and same6['raised']['limits'] == lim6, same6
assert lim6['phase'] == 'lock' and lim6['frame_digests'] is True and lim6['burst'] == 48 and lim6['pin'] is True and lim6['contract'] == evidence.digest(con6), lim6
assert lim6['shots'] == [dict(id='S1', frames=12, frames_before=0, kind='burst', led=True)], lim6['shots']
reel6 = lock_again(a_lock('lock_S1are2', burst=False))
assert reel6['outcome'] == 'cured' and reel6['raised']['limits'] == lim6 and reel6['limits'] == dict(lim6, shots=[dict(lim6['shots'][0], kind='reel')]), \
    'a trial lock that left a reel, the run\'s a burst: the picture test read other frames, and the limits are said to be the same (%s)' % (reel6['limits'],)
spec6 = lib.read_json(r6 / 'proof_at' / 'lock' / 'SPEC.json')
assert proofrun.limits(r6, 'proof_lock', spec6) == lim6 and proofrun.limits(r6, 'proof_lock', {k: v for k, v in spec6.items() if k != 'frame_digests'}) \
    == {k: v for k, v in lim6.items() if k != 'frame_digests'}, 'whether the report names the bytes of the frames it read is a limit'
print('what equal limits mean: the same list and the same contract; a row\'s kind, the presence of a pin and how the report sums up are limits; '
      'the raising list is read with its own task\'s record; a lock-phase list made again reads equal on the same kind of pictures and unequal on another')

# an item a lane closed on a trial's answer (state repair) is that lane's: a phase made again does not mark it, and says beside it what
# the same test shows on the version in use; where the test fails there, the phase's own new row is named by the closed item
r4 = root / 'kept'
for d in ('tasks', 'hand/data', 'data', 'stage', 'q/done'):
    (r4 / d).mkdir(parents=True)
write(r4 / 'hand' / 'contracts.json', dict(fps=24, shots=[dict(id='S1', frames=12, data=True)], data=dict(channels=[dict(name='lid')])))
(r4 / 'hand' / 'data' / 'channels.npz').write_bytes(b'one')
write(r4 / 'hand' / 'data' / 'META.json', {})
write(r4 / 'data' / 'choice.json', dict(chosen='sim_a', pin={'data/channels.npz': 'aaa'}))
hand4 = lambda name, files, cmd, **kw: write(r4 / 'tasks' / (name + '.json'), dict(name=name))
con4 = r4 / 'hand' / 'contracts.json'
RNG = 'The data against the ranges the scene states'
assert proofrun.phase_begin(r4, 'data', con4, cfg, task=hand4, log=lambda *a: None) == 'proof_data'
two = proofrun._items(r4, 'data', dict(state='done', summary='failed', failed_why=[dict(test=PROG, kind='program', why='different bytes'),
                                                                                  dict(test=RNG, kind='ranges', why='the lid leaves its range')]), cfg)
closed = {x['question']: x['id'] for x in two}
for q in (PROG, RNG):                                      # the lane kept a version on the answer of again() and closed both (lanework/reopen.py settle)
    closure.settle(r4, closed[q], 'repair', 'reopen', 'the round r1 was kept: the same test is as expected on its trial version',
                   evidence=dict(by='reopen', check='proof_at/again/proof_again_data_0123456789', tasks=['proof_again_data_0123456789']))
write(r4 / 'data' / 'choice.json', dict(chosen='sim_re1', pin={'data/channels.npz': 'bbb'}))
assert proofrun.phase_again(r4, 'data', con4, cfg, task=hand4, log=lambda *a: None) == 'proof_data_r2'
for x in ledger(r4).values():
    assert x['state'] == 'repair' and x['by'] == 'reopen' and 'replaced' not in x and x['open_reason']['class'] == 'upstream_not_offered', x
tag4 = proofrun.data_tag(r4)
new4 = proofrun._items(r4, 'data', dict(state='done', summary='failed', verified_tests=[PROG], failed_why=[dict(test=RNG, kind='ranges', why='the lid still leaves its range')]), cfg)
L4 = ledger(r4)
held, broke = L4[closed[PROG]], L4[closed[RNG]]
assert held['state'] == 'repair' and held['by'] == 'reopen' and held['seen_again'] == dict(phase='data.r2', version=tag4, answer='cured', evidence='proof_at/data/proof.json'), held
assert [x['id'] for x in new4] == [closed[RNG].replace('@data', '@data.r2')] and new4[0]['state'] == 'left' and new4[0]['open_reason']['class'] == 'upstream_not_offered', new4
assert broke['state'] == 'repair' and broke['seen_again']['answer'] == 'still' and broke['seen_again']['item'] == new4[0]['id'] and broke['seen_again']['version'] == tag4, broke
assert 'still leaves its range' in broke['seen_again']['why'] and broke['evidence']['check'].startswith('proof_at/again/') and len(L4) == 3, broke
proofrun._items(r4, 'data', dict(state='done', summary='failed', verified_tests=[PROG], failed_why=[dict(test=RNG, kind='ranges', why='the lid still leaves its range')]), cfg)
assert ledger(r4) == L4, 'read again: nothing changes'
c4 = intake.cure(r4, new4[0], RNG, tag4, 'rule:a test', 'x.json', pin='ab' * 32)
assert c4['closing']['asked_of'] == dict(version=tag4, proof=None, pin='ab' * 32) and 'pin' not in intake.cure(r4, new4[0], RNG, tag4, 'rule:a test', 'x.json')['closing']['asked_of']
print('an item a lane closed on a trial\'s answer keeps its state when the phase is made again: beside it stands what the same test shows on the '
      'version in use, and a test that fails there is the new phase\'s own row, named by the closed item')

# what a look at the delivered version said of a statement that was handed on is what the end of the scene leaves it with
r3 = root / 'looked'
for d in ('hand', 'stage', 'reports', 'plan', 'film'):
    (r3 / d).mkdir(parents=True)
write(r3 / 'hand' / 'contracts.json', dict(shots=[dict(id='S1', frames=12)]))
write(r3 / 'config.json', dict(intake=True))
for key in ('k_still', 'k_worse', 'k_untold', 'k_other', 'k_none'):
    intake.put(r3, 'election', 'S1', key, 'The cup floats (%s)' % key, version='S1a', handed=dict(to='S1fix', **{'in': 'reviews/S1.md'}))
closure.settle(r3, 'election:S1:k_still', 'note', 'verify', 'x', after='still', after_version='S1fix', after_why='two of three seats still see it')
closure.settle(r3, 'election:S1:k_worse', 'note', 'verify', 'x', after='worse', after_version='S1fix')
closure.settle(r3, 'election:S1:k_untold', 'note', 'verify', 'x', after='unverified', after_version='S1fix', after_why='the frames do not show the cup')
closure.settle(r3, 'election:S1:k_other', 'note', 'verify', 'x', after='still', after_version='S1b')       # asked of a version that is not delivered
ns = dict(RUN=r3, CFG=dict(intake=True, closure='act'), log=lambda *a: None, NOW=dict(stage='7-film'), C=type('C', (), dict(T0=time.time()))())
end = intake.Intake(ns)
end._end(dict(shots=dict(S1=dict(version='S1fix'))))
got = {x['id'].rpartition(':')[2]: x for x in closure.items(r3, source='election')}
assert got['k_still']['open_reason']['class'] == 'still' and 'the answer is: still there: two of three seats still see it' in got['k_still']['why'], got['k_still']
assert got['k_worse']['open_reason']['class'] == 'worse' and got['k_untold']['open_reason']['class'] == 'unverified' and 'could not be told: the frames do not show the cup' in got['k_untold']['why']
assert all(got[k]['open_reason']['class'] == 'unverified' and 'nobody put its question to the delivered version S1fix' in got[k]['why'] for k in ('k_other', 'k_none')), got['k_other']
assert all(x['state'] == 'left' for x in got.values()) and [intake.tier(got[k], {'S1': 'S1fix'}) for k in ('k_still', 'k_worse', 'k_untold', 'k_none')] == [2, 2, 2, 3]
# a reason class of another part of the tree is counted and named in the row's sentence
odd = dict(got['k_none'], id='election:S1:k_odd', open_reason={'class': 'undelivered', 'detail': 'cured in S1b, which was not delivered'})
g = intake.grouped(list(got.values()) + [odd], final={'S1': 'S1fix'})
assert g['why'].startswith('6 stand: still 1, worse 1, undelivered 1, unverified 3.') and g['reasons']['undelivered'] == 1 and g['ids'][:3] == [
    'election:S1:k_still', 'election:S1:k_worse', 'election:S1:k_odd'], g
print('the end of the scene: a statement that a look at the delivered version answered stands with that answer (still, worse, could not be told)')

# ---------------------------------------------------------------- 5d. one crossing is one item, whatever version measured it
import compose_report      # noqa: E402

PAIR, OTHER = ['BB_thing_00', 'AA_thing_00'], ['CC_thing_00', 'AA_thing_00']


def crossed(depth, frames=(3, 9), pair=PAIR, kind='new_crossing', **more):
    """A finding as compose_report.combine makes it."""
    return dict(kind=kind, shot='S1', owner=pair[0][:2], owners=sorted({x[:2] for x in pair}), pair=list(pair), frames=list(frames), intervals=[list(frames)],
                worst_frame=frames[0], amount=depth, unit='mm', measurement=dict(pair=list(pair), depth_mm=depth, epsilon_mm=0.01, baseline_mm=0.0, before_mm=0.0, kind=kind),
                text='%s — depth %g mm at frame %d' % (' and '.join(pair), depth, frames[0]), **more)


gap = dict(owner='compose', shot='S1', kind='unobserved', text='The shard did not return a complete report.')
moved = lambda mm: dict(kind='moved', shot='S1', owner='BB', owners=['BB'], pair=['BB_thing_00'], relation='separate', frames=[1, 2], intervals=[[1, 2]], worst_frame=1,
                        amount=mm, unit='mm', measurement=dict(move_mm=mm), text='BB_thing_00 — The placement changed by up to %g mm in round2 outside move_by.' % mm)
measured = [('round2', [crossed(1.2)]), ('lock_S1a', [crossed(1.2)]), ('lock_S1b', [crossed(1.5, (4, 8)), crossed(0.4, pair=OTHER), gap]), ('lock_S1c', [crossed(1.2)])]
SHA = lambda name: hashlib.sha256(str(name).encode()).hexdigest()     # the file the composition check measured (compose.py hands publish() its SHA-256)
both = {}
for name, cfg in (('one', dict(intake=True)), ('each', dict())):
    r = both[name] = root / ('crossing_' + name)
    for d in ('compose/shots/lock_S1a', 'compose/shots/lock_S1c', 'reports'):
        (r / d).mkdir(parents=True)
    write(r / 'config.json', cfg)
    for tag in ('lock_S1a', 'lock_S1c'):
        write(r / 'compose/shots' / tag / 'S1.json', dict(build='build_x', members=[]))
    for tag, rows in measured:
        compose_report.publish(r, 'compose', tag, [dict(x) for x in rows], SHA(tag))
r4, r5 = both['one'], both['each']
# without the key: an item for each version, under the ids the tree has always given them, and nothing else on them
each = closure.items(r5)
assert sorted(x['id'] for x in each) == sorted('compose:S1:%s:%s:%s' % (tag, x['kind'], lib.fingerprint(x)[:16]) for tag, rows in measured for x in rows), [x['id'] for x in each]
assert len(each) == 6 and not any(intake.ONE in x or 'also' in x or intake.FILE in x or 'rows' in x for x in each) and all(x['state'] == 'open' for x in each)
assert [x['version'] for x in compose_report.current(r5, 'S1', 'S1a', closure.open_items(r5, 'S1'))] == ['lock_S1a']
same = closure.open_items(r5, 'S1')
assert all(a is b for a, b in zip(compose_report.current(r5, 'S1', 'S1c', same), [x for x in same if x['version'] == 'lock_S1c'])), 'the items themselves, as they were read'
# with it: the crossing of the two things is one item; what each version measured is on it, in the order of the measurements
fid = closure.ident('compose', 'S1', intake.crossing(crossed(9.9)))
ones = {x['id']: x for x in closure.items(r4)}
assert len(ones) == 3 and fid in ones and fid.count(':') == 3 and 'lock_' not in fid, sorted(ones)
it = ones[fid]
assert it['state'] == 'open' and it['version'] == 'lock_S1c' and it['amount'] == 1.2 and it['pair'] == PAIR and 'history' not in it, it
assert intake.versions_of(it) == ['round2', 'lock_S1a', 'lock_S1b', 'lock_S1c'] and it[intake.ONE]['lock_S1b']['amount'] == 1.5 and it[intake.ONE]['lock_S1b']['frames'] == [4, 8], it[intake.ONE]
assert it[intake.FILE] == SHA('lock_S1c') and {v: e[intake.FILE] for v, e in it[intake.ONE].items()} == {tag: SHA(tag) for tag, _ in measured}, 'the file of every measurement is on the item'
other = ones[closure.ident('compose', 'S1', intake.crossing(crossed(0.4, pair=OTHER)))]
assert other['version'] == 'lock_S1b' and intake.versions_of(other) == ['lock_S1b'] and 'nth' not in other, other
assert [x for x in ones if ':lock_S1b:unobserved:' in x] and intake.crossing(gap) is None, 'a gap in one version\'s measurement names no thing: it stays that version\'s'
assert intake.crossing(crossed(1, kind='clearance', relation='separate')) != intake.crossing(crossed(1, kind='clearance', relation='apart')) != intake.crossing(crossed(1))
# the kind is part of what a finding is: a crossing of two things and a pair of the same two that could not be observed are two items
assert intake.crossing(crossed(1)) != intake.crossing(crossed(1, kind='unobserved')) != intake.crossing(crossed(1, kind='deeper_crossing')) != intake.crossing(crossed(1))
rk = root / 'crossing_kinds'
(rk / 'compose/shots').mkdir(parents=True)
write(rk / 'config.json', dict(intake=True))
compose_report.publish(rk, 'compose', 'lock_S1a', [crossed(1.2), crossed(0.0, kind='unobserved')], SHA('k'))
assert sorted((x['kind'], x['pair']) for x in closure.items(rk)) == [('new_crossing', PAIR), ('unobserved', PAIR)], 'two kinds of finding about one pair are two items'
# the elected candidate is S1a, which was measured before the two that lost: the item is put on it, with what was measured there
got = compose_report.current(r4, 'S1', 'S1a', closure.open_items(r4, 'S1'))
assert [(x['id'], x['version'], x['amount'], x['frames']) for x in got] == [(fid, 'lock_S1a', 1.2, [3, 9])], got
it = closure.items(r4, source='compose')
it = next(x for x in it if x['id'] == fid)
assert it['version'] == 'lock_S1a' and it['state'] == 'open' and intake.versions_of(it) == ['round2', 'lock_S1a', 'lock_S1b', 'lock_S1c'] and 'nth' not in it, it
assert closure._settle(r4, fid, 'note', 'triage_S1', 'it goes to the author', dict(versions={fid: 'lock_S1a'}))['state'] == 'note', 'a verdict on the elected version is a verdict on this item'
# the stage starts again and reads the candidates again: nothing moves
before = json.dumps(closure.load(r4)['items'], sort_keys=True)
for tag, rows in measured[1:]:
    compose_report.publish(r4, 'compose', tag, [dict(x) for x in rows], SHA(tag))
assert json.dumps(closure.load(r4)['items'], sort_keys=True) == before, 'an earlier version read again moves nothing'
# the fix's version still has it. The item was settled (a note for the fix's author): it stays that note on the elected version, and the measurement
# is recorded on it; nothing is opened for a version that may not be chosen
compose_report.publish(r4, 'compose', 'lock_S1fix', [crossed(0.9, (5, 6))], SHA('lock_S1fix'))
it = next(x for x in closure.items(r4) if x['id'] == fid)
assert it['state'] == 'note' and it['version'] == 'lock_S1a' and it['amount'] == 1.2 and 'history' not in it and it[intake.ONE]['lock_S1fix']['amount'] == 0.9, it
assert intake.versions_of(it) == ['round2', 'lock_S1a', 'lock_S1b', 'lock_S1c', 'lock_S1fix'], intake.versions_of(it)
# the fix stage chooses the fix: found again on the version that goes on, open once more there, the note in its history; one writing for all of them
ns = dict(RUN=r4, CFG=dict(intake=True, closure='act'), log=lambda *a: None, NOW=dict(stage='5-fix'), C=type('C', (), dict(T0=time.time()))())
# (through fixed(), the scheduler's own call after the fix stage: the item is open before anything else of the scene happens)
assert intake.Intake(ns).fixed(dict(shots=dict(S1=dict(version='S1fix')))) is not None
it = next(x for x in closure.items(r4) if x['id'] == fid)
assert it['state'] == 'open' and it['version'] == 'lock_S1fix' and it['amount'] == 0.9 and [(h['state'], h['version']) for h in it['history']] == [('note', 'lock_S1a')], it
assert intake.Intake(ns)._go_on(dict(shots=dict(S1=dict(version='S1fix'))), False) == [], 'a second start moves nothing'
# the finish: nobody has settled it on the fix, so it goes on to the finish with the measurement
# two rows of this measurement are about the same part (moved now by 2 mm, and 3 mm carried from an earlier merge): one item, which shows the LARGER
# row whatever the order, says that it holds two, and whose text, which is what a seat reads, has both; the other row is kept whole
compose_report.publish(r4, 'compose', 'finish', [crossed(0.9, (5, 6)), moved(2.0), dict(moved(3.0), text='BB_thing_00 — carried from round2')], SHA('finish'))
it = next(x for x in closure.items(r4) if x['id'] == fid)
assert it['version'] == 'finish' and intake.versions_of(it) == ['round2', 'lock_S1a', 'lock_S1b', 'lock_S1c', 'lock_S1fix', 'finish'] and len(closure.items(r4)) == 4, it
m = next(x for x in closure.items(r4) if x.get('kind') == 'moved')
assert m['amount'] == 3.0 and m['rows'] == 2 and 'also' not in m and 'rows' not in it, m
assert [(a['amount'], a['text']) for a in m[intake.ONE]['finish']['also']] == [(2.0, 'finish (BB, moved) BB_thing_00 — The placement changed by up to 2 mm in round2 outside move_by.')], m
assert m['text'].startswith('finish (BB, moved) BB_thing_00 — carried from round2 [2 rows of this measurement are about the same things; the others: ') and 'up to 2 mm' in m['text'], m['text']
assert 'up to 2 mm' in closure.describe('F1', m, []) and 'carried from round2' in closure.describe('F1', m, []), 'every row is in what the seat is given'
for deep_first in (True, False):                           # a crossing of 0.2 mm in two frames and one of 40 mm in fifty: the item is the 40 mm one
    rr = root / ('crossing_rows_%d' % deep_first)
    (rr / 'compose/shots').mkdir(parents=True)
    write(rr / 'config.json', dict(intake=True))
    two = [crossed(40.0, (150, 200)), crossed(0.2, (3, 4))]
    compose_report.publish(rr, 'compose', 'lock_S1a', two if deep_first else two[::-1], SHA('rows'))
    got = closure.items(rr)
    assert len(got) == 1 and (got[0]['amount'], got[0]['frames'], got[0]['rows']) == (40.0, [150, 200], 2) and 'depth 0.2 mm' in got[0]['text'] and 'frames 3 to 4' in got[0]['text'], got
    assert [a['amount'] for a in got[0][intake.ONE]['lock_S1a']['also']] == [0.2], got[0][intake.ONE]
    g = intake.grouped([dict(got[0], state='left', why='it stands')], final={'S1': 'S1a'})
    assert '(1 of them hold 2 rows of one measurement: the largest is shown, the text has all)' in g['why'], g['why']
# what is delivered: the finish; then the lock the finish was refused on (measured earlier than the finish): the open item is put on it
write(r4 / 'compose/shots/delivery.json', dict(S1=dict(kit=['lock_S1fix'], compose=['finish'], session=[])))
assert [x['id'] for x in compose_report.delivered(r4, closure.open_items(r4, 'S1'))] == sorted([fid, m['id']])
assert intake.Intake(ns)._go_on(dict(shots=dict(S1=dict(version='S1fix', compose_finish='ab'))), True) == [], 'it is on the finish, which is delivered'
write(r4 / 'compose/shots/delivery.json', dict(S1=dict(kit=['lock_S1fix'], compose=['lock_S1fix'], session=[])))
got = compose_report.delivered(r4, closure.open_items(r4, 'S1'))
assert [(x['id'], x['version'], x['amount']) for x in got] == [(fid, 'lock_S1fix', 0.9)], got            # (the moved part was measured on the finish alone)
assert next(x for x in closure.items(r4) if x['id'] == fid)['version'] == 'lock_S1fix'
# an item that is not open is read for the delivered version and not written: the row of the delivery names it, its record stays
intake.leave(r4, fid, 'bounds', 'no session follows')
write(r4 / 'compose/shots/delivery.json', dict(S1=dict(kit=['lock_S1c'], compose=['lock_S1c'], session=[])))
before = json.dumps(closure.load(r4)['items'], sort_keys=True)
got = compose_report.delivered(r4, closure.items(r4, state='left'))
assert [(x['id'], x['version'], x['amount'], x['state']) for x in got] == [(fid, 'lock_S1c', 1.2, 'left')] and json.dumps(closure.load(r4)['items'], sort_keys=True) == before
write(r4 / 'compose/shots/delivery.json', dict(S1=dict(kit=['lock_S1x'], compose=['lock_S1x'], session=[])))
assert compose_report.delivered(r4, closure.items(r4, state='left')) == [], 'a version that did not measure it is not spoken of'
# the row of the delivery says both numbers: how many findings stand, and how many measurements they are
g = intake.grouped(closure.items(r4, state='left'), final={'S1': 'S1fix'})
assert g['count'] == 1 and g['one'] == dict(items=1, measurements=6) and '1 of them are findings of the composition, measured 6 times on the versions of their shots' in g['why'], g
assert intake.grouped([x for x in closure.items(r3, state='left')], final={'S1': 'S1fix'})['one'] is None, 'no such item: the row is what it was'
assert intake.Intake(ns).report()['one'] == dict(items=3, measurements=8), intake.Intake(ns).report().get('one')
assert not any(x.get('intake') for x in closure.items(r4, source='compose')), ('a finding of the composition is the composition\'s item and not one '
                                                                              'of intake\'s own: the delivery\'s row `intake` holds none and has no `one`')
# a seat dismissed it on the elected version; the fix's version has it again and is not chosen: the seat's verdict stands, whole, nothing is written when
# the scene ends and nobody is asked again (in three of three delivered scenes with such findings the delivered version was not the one measured last)
r6 = root / 'crossing_back'
(r6 / 'compose/shots').mkdir(parents=True)
write(r6 / 'config.json', dict(intake=True))
compose_report.publish(r6, 'compose', 'lock_S1a', [crossed(1.2), crossed(0.4, pair=OTHER)], 'aa' * 32)
said = dict(question='does a viewer see it', asked_of=dict(version='lock_S1a', proof='ab12'), by='triage_S1', answer='no fault', evidence=['closure/triage_S1.json'])
assert closure._settle(r6, fid, 'dismissed', 'triage_S1', 'a hair, far off screen', dict(versions={fid: 'lock_S1a'}), closing=said)['state'] == 'dismissed'
compose_report.publish(r6, 'compose', 'lock_S1fix', [crossed(1.2), crossed(0.5, pair=OTHER)], 'aa' * 32)
ns6 = dict(ns, RUN=r6)
before = json.dumps(closure.load(r6)['items'], sort_keys=True)
assert intake.Intake(ns6)._go_on(dict(shots=dict(S1=dict(version='S1a'))), False) == [closure.ident('compose', 'S1', intake.crossing(crossed(1, pair=OTHER)))], \
    'the one nobody had judged is put on the version that goes on'
it = next(x for x in closure.items(r6) if x['id'] == fid)
assert (it['state'], it['by'], it['why'], it['version'], it['amount'], it['closing']) == ('dismissed', 'triage_S1', 'a hair, far off screen', 'lock_S1a', 1.2, said), it
assert 'history' not in it and intake.versions_of(it) == ['lock_S1a', 'lock_S1fix'] and it[intake.ONE]['lock_S1fix']['amount'] == 1.2, it
write(r6 / 'compose/shots/delivery.json', dict(S1=dict(kit=['lock_S1a'], compose=['lock_S1a'], session=[])))
got = compose_report.delivered(r6, closure.open_items(r6, 'S1'))
assert [(x['pair'], x['version'], x['amount'], x['state']) for x in got] == [(OTHER, 'lock_S1a', 0.4, 'open')], 'the one nobody had judged goes to the seat; the dismissed one is not asked again'
# the other way: the fix is chosen and has both again. The file measured as the fix is the very file the seat judged (the same SHA-256 with the two
# measurements, on the item since each was made): the verdict stands and the measurement says so; nothing is asked again. The composition's own
# records of the two names are not what decides: they say another file here, and are not asked
for tag, sha in (('lock_S1a', 'ee' * 32), ('lock_S1fix', 'ff' * 32)):
    write(r6 / 'compose/shots' / tag / 'S1.json', dict(version=tag, shot='S1', sha256=sha))
fix6 = dict(shots=dict(S1=dict(version='S1fix')))
assert intake.Intake(ns6)._go_on(fix6, True) == [closure.ident('compose', 'S1', intake.crossing(crossed(1, pair=OTHER)))], 'the one nobody judged goes on to the fix; the judged one does not'
it = next(x for x in closure.items(r6) if x['id'] == fid)
assert (it['state'], it['version'], it['closing']) == ('dismissed', 'lock_S1a', said) and 'history' not in it, it
assert it[intake.ONE]['lock_S1fix']['same_as'] == 'lock_S1a' and it[intake.ONE]['lock_S1fix']['assembly'] == 'aa' * 32 and 'same_as' not in it, it[intake.ONE]['lock_S1fix']
before = json.dumps(closure.load(r6)['items'], sort_keys=True)
assert intake.Intake(ns6)._go_on(fix6, True) == [] and json.dumps(closure.load(r6)['items'], sort_keys=True) == before, 'a second start writes nothing'
# the readers: the verdict stands for the fix (the same file), so the fix is read with it
write(r6 / 'compose/shots/delivery.json', dict(S1=dict(kit=['lock_S1fix'], compose=['lock_S1fix'], session=[])))
got = [x for x in compose_report.delivered(r6, closure.items(r6)) if x['id'] == fid]
assert [(x['state'], x['version'], x['amount']) for x in got] == [('dismissed', 'lock_S1fix', 1.2)], got
# the fix is assembled again and is another file now: until go_on() is made a reader does not show the seat's "no fault" beside its measurement
compose_report.publish(r6, 'compose', 'lock_S1fix', [crossed(7.5), crossed(0.5, pair=OTHER)], 'bb' * 32)
it = next(x for x in closure.items(r6) if x['id'] == fid)
assert (it['state'], it['version'], it['amount']) == ('dismissed', 'lock_S1a', 1.2) and 'same_as' not in it[intake.ONE]['lock_S1fix'] and it[intake.ONE]['lock_S1fix'][intake.FILE] == 'bb' * 32, it
assert [(e[intake.FILE], e['amount']) for e in it[intake.ONE]['lock_S1fix']['earlier']] == [('aa' * 32, 1.2)], 'what the earlier file measured under the name is kept'
got = [x for x in compose_report.delivered(r6, closure.items(r6)) if x['id'] == fid]
assert [(x['state'], x['by'], x['why'], x['version'], x['amount'], x['judged_on']) for x in got] == [('open', None, None, 'lock_S1fix', 7.5, 'lock_S1a')], got
assert intake.pending(r6, {'S1': ['lock_S1fix']}) == [fid]
# go_on() cannot be recorded when the fix stage has chosen (the ledger cannot be written): not a line of the log alone. The record says which items
# were to be opened; the end of the scene makes the reading; had that failed too, the delivery says so in a sentence of its own, with the ids
adder, said_log = closure.add_many, []


def no_ledger(*a, **kw):
    raise OSError('the ledger cannot be written')


ns6f = dict(ns6, log=lambda *a: said_log.append(' '.join(str(x) for x in a)))
closure.add_many = no_ledger
try:
    intake.Intake(ns6f).fixed(fix6)
    held = lib.read_json(r6 / 'intake/go_on.json')
    assert sorted(held) == ['fix'] and held['fix']['items'] == [fid] and 'the ledger cannot be written' in held['fix']['error'] and any('NOT read again' in x for x in said_log), held
    assert next(x for x in closure.items(r6) if x['id'] == fid)['state'] == 'dismissed' and not (r6 / 'film/delivery.json').exists()
    intake.Intake(ns6f).end(fix6)                           # the end's reading fails the same way
    held = lib.read_json(r6 / 'intake/go_on.json')
    lack = deliver.read(r6 / 'film')['lacks']['found_again']
    assert sorted(held) == ['end', 'fix'] and lack['ids'] == [fid] and 'were not read again for what is delivered' in lack['what'] and '1 of them were judged on another file' in lack['what'], lack
    assert 'the ledger cannot be written' in lack['why'], lack
    writer = closure.write                                 # nor can the record of the failure be written: the sentence is made all the same
    deliver.have('found_again', r6 / 'film')
    (r6 / 'intake/go_on.json').unlink()
    closure.write = no_ledger
    try:
        intake.Intake(ns6f).end(fix6)
    finally:
        closure.write = writer
    assert deliver.read(r6 / 'film')['lacks']['found_again']['ids'] == [fid] and not (r6 / 'intake/go_on.json').exists()
    intake.Intake(ns6f).fixed(fix6)
    intake.Intake(ns6f).end(fix6)
finally:
    closure.add_many = adder
assert next(x for x in closure.items(r6) if x['id'] == fid)['state'] == 'dismissed'
intake.Intake(ns6f).end(fix6)                               # a later start: the reading is made, the sentence is taken back, the finding is open on the fix
assert 'found_again' not in deliver.read(r6 / 'film')['lacks'] and sorted(lib.read_json(r6 / 'intake/go_on.json')) == ['fix']
it = next(x for x in closure.items(r6) if x['id'] == fid)
assert (it['state'], it['version'], it['amount']) == ('open', 'lock_S1fix', 7.5) and [(h['state'], h['by'], h['version']) for h in it['history']] == [('dismissed', 'triage_S1', 'lock_S1a')], it
asked = compose_report.delivered(r6, closure.open_items(r6, 'S1'))
assert sorted((tuple(x['pair']), x['version'], x['amount']) for x in asked) == sorted([(tuple(PAIR), 'lock_S1fix', 7.5), (tuple(OTHER), 'lock_S1fix', 0.5)]), 'both are asked of the fix'
# the closing of a seat names the file it judged (`pin`): the same file under another version's name is answered by it; no record of a file: asked again
r7 = root / 'crossing_pin'
(r7 / 'compose/shots').mkdir(parents=True)
write(r7 / 'config.json', dict(intake=True))
ns7 = dict(ns, RUN=r7)
compose_report.publish(r7, 'compose', 'lock_S1a', [crossed(1.2), crossed(0.4, pair=OTHER)])
oid = closure.ident('compose', 'S1', intake.crossing(crossed(1, pair=OTHER)))
closure.settle(r7, fid, 'dismissed', 'triage_S1', 'a hair', closing=dict(said, asked_of=dict(version='lock_S1a', proof=None, pin='cc' * 32)))
closure.settle(r7, oid, 'explained', 'triage_S1', 'the plan says they touch')
closure.settle(r7, closure.add(r7, 'compose', 'S1', 'k', 'another finding', version='lock_S1a')['id'], 'note', 'triage_S1', 'to the author')
compose_report.publish(r7, 'compose', 'lock_S1fix', [crossed(1.2), crossed(0.4, pair=OTHER)], 'cc' * 32)
assert intake.Intake(ns7)._go_on(fix6, False) == [oid], 'the one judged on a file nobody recorded is asked again; the one whose closing names this file is answered'
got = {x['id']: x for x in closure.items(r7)}
assert got[fid]['state'] == 'dismissed' and got[fid][intake.ONE]['lock_S1fix']['same_as'] == 'lock_S1a' and got[oid]['state'] == 'open' and got[oid]['version'] == 'lock_S1fix', got
# no record of a file is never the same file, on either side, and a hash is compared in full
for name, then, now, pin, deep in (('no file is on record for the version that goes on', 'cc' * 32, None, None, 1.2),
                                   ('no file is on record for the version that was judged', None, 'cc' * 32, None, 1.2),
                                   ('the two files begin alike', 'cc' * 32, 'cc' * 4 + 'dd' * 28, None, 1.2),
                                   ('the pin of the closing begins like the file', None, 'cc' * 4 + 'dd' * 28, 'cc' * 32, 1.2),
                                   ('the closing names another file than the one measured as its version', 'cc' * 32, 'cc' * 32, 'dd' * 32, 1.2),
                                   ('the same file on record, and the measurement says more than the one that was judged', 'cc' * 32, 'cc' * 32, None, 40.0)):
    rp = root / ('crossing_file_%d' % len(list(root.glob('crossing_file_*'))))
    (rp / 'compose/shots').mkdir(parents=True)
    write(rp / 'config.json', dict(intake=True))
    compose_report.publish(rp, 'compose', 'lock_S1a', [crossed(1.2)], then)
    closure.settle(rp, fid, 'dismissed', 'triage_S1', 'a hair', **(dict(closing=dict(said, asked_of=dict(version='lock_S1a', proof=None, pin=pin))) if pin else {}))
    compose_report.publish(rp, 'compose', 'lock_S1fix', [crossed(deep)], now)
    for tag in ('lock_S1a', 'lock_S1fix'):                 # (the composition's records by name say one file for both: they are not what is asked)
        write(rp / 'compose/shots' / tag / 'S1.json', dict(version=tag, shot='S1', sha256='cc' * 32))
    assert intake.Intake(dict(ns, RUN=rp))._go_on(fix6, False) == [fid] and closure.items(rp)[0]['state'] == 'open', name
# a note is no verdict: handed to an author on the elected version, found again on the chosen fix, it is open there even where the file is the same
r8 = root / 'crossing_note'
(r8 / 'compose/shots').mkdir(parents=True)
write(r8 / 'config.json', dict(intake=True))
compose_report.publish(r8, 'compose', 'lock_S1a', [crossed(1.2)], 'dd' * 32)
closure.settle(r8, fid, 'note', 'triage_S1', 'it goes to the author')
compose_report.publish(r8, 'compose', 'lock_S1fix', [crossed(1.2)], 'dd' * 32)
assert intake.Intake(dict(ns, RUN=r8))._go_on(fix6, False) == [fid] and closure.items(r8)[0]['state'] == 'open' and closure.items(r8)[0]['version'] == 'lock_S1fix'
# what is delivered is the finish where its measurement was kept, and the finish of a revised film has the version in its name
compose_report.publish(r8, 'compose', 'finish_S1fix', [crossed(1.1)], 'd1' * 32)
closure.settle(r8, fid, 'dismissed', 'triage_S1_end', 'not seen')
compose_report.publish(r8, 'compose', 'lock_S1fix', [crossed(1.2)], 'd2' * 32)       # (the item stands on the finish; the lock is only recorded)
compose_report.publish(r8, 'compose', 'finish', [crossed(1.0)], 'd3' * 32)
i8 = intake.Intake(dict(ns, RUN=r8))
assert i8._tags(dict(shots=dict(S1=dict(version='S1fix', compose_finish='ab', revised=True), S2=dict(version='S2a', compose_finish='ab'), S3=dict(version='S3a'),
                                S4=dict(version='S4a', adopted=True, compose_finish='ab'))), True) == {'S1': ['finish_S1fix'], 'S2': ['finish'], 'S3': ['lock_S3a']}
assert i8._go_on(dict(shots=dict(S1=dict(version='S1fix', compose_finish='ab', revised=True))), True) == [], 'it stands on the revised finish, which is delivered'
assert i8._go_on(dict(shots=dict(S1=dict(version='S1fix', compose_finish='ab'))), True) == [fid] and closure.items(r8)[0]['version'] == 'finish', 'the finish of a film that was not revised'
assert i8._go_on(dict(shots=dict(S1=dict(version='S1fix', compose_finish='ab', revised=True))), True) == [fid] and closure.items(r8)[0]['version'] == 'finish_S1fix'

# ---------------------------------------------------------------- 5e. a verdict belongs to the file that was judged, not to the name of a version
# a seat dismissed a crossing of 0.2 mm in frames 3 to 4 on lock_S1a; lock_S1a is assembled again as another file and measures 40 mm in frames 3 to
# 200. Without the key that is a second item, open, and a seat is asked. With it: the one item, open again on lock_S1a with the 40 mm, the
# dismissal in its history, what the judged file measured kept; it is among what the seat of that version is asked, and the seat's answer lands
r9 = root / 'crossing_same_name'
for d in ('compose/shots/lock_S1a', 'compose/sets/look'):
    (r9 / d).mkdir(parents=True)
write(r9 / 'config.json', dict(intake=True))
write(r9 / 'compose/shots/lock_S1a/S1.json', dict(build='build_x', members=[]))
compose_report.publish(r9, 'compose', 'lock_S1a', [crossed(0.2, (3, 4))], 'a1' * 32)
assert closure._settle(r9, fid, 'dismissed', 'triage_S1', 'no fault', dict(versions={fid: 'lock_S1a'}))['state'] == 'dismissed'
judged = next(x for x in closure.items(r9) if x['id'] == fid)
assert judged[intake.FILE] == 'a1' * 32 and intake._judged(judged) == 'a1' * 32, 'the file that was judged is in the item\'s record when the verdict is written'
before = json.dumps(closure.load(r9)['items'], sort_keys=True)
compose_report.publish(r9, 'compose', 'lock_S1a', [crossed(0.2, (3, 4))], 'a1' * 32)          # a restart reads the same file again: nothing
assert json.dumps(closure.load(r9)['items'], sort_keys=True) == before, 'the same file read again: the verdict stands and nothing is written'
compose_report.publish(r9, 'compose', 'lock_S1a', [crossed(40.0, (3, 200))], 'a2' * 32)       # the name is assembled again: another file
it = next(x for x in closure.items(r9) if x['id'] == fid)
BESIDE = 'lock_S1a' + intake.OTHER_FILE                 # the item no longer stands on the name: what the name is now is another thing
assert (it['state'], it['by'], it['why'], it['version'], it['amount'], it['frames'], it[intake.FILE]) == ('open', None, None, BESIDE, 40.0, [3, 200], 'a2' * 32), it
assert [(h['state'], h['by'], h['why'], h['version']) for h in it['history']] == [('dismissed', 'triage_S1', 'no fault', 'lock_S1a')] and len(closure.items(r9)) == 1, it
assert [(e[intake.FILE], e['amount'], e['frames']) for e in it[intake.ONE]['lock_S1a']['earlier']] == [('a1' * 32, 0.2, [3, 4])] and intake.versions_of(it) == ['lock_S1a'], it[intake.ONE]
# the same file measured again says more than it did (the first measurement was incomplete): what was settled was settled on what it said then
rs = root / 'crossing_same_file'
(rs / 'compose/shots').mkdir(parents=True)
write(rs / 'config.json', dict(intake=True))
compose_report.publish(rs, 'compose', 'lock_S1a', [crossed(0.2, (3, 4))], 'a1' * 32)
closure.settle(rs, fid, 'dismissed', 'triage_S1', 'no fault')
compose_report.publish(rs, 'compose', 'lock_S1a', [crossed(40.0, (3, 200))], 'a1' * 32)
assert [(x['state'], x['amount'], x['version'], [h['state'] for h in x['history']]) for x in closure.items(rs)] == [('open', 40.0, BESIDE, ['dismissed'])], closure.items(rs)
# a question that was put BEFORE the name was assembled again is answered after it: the answer speaks of the file that was shown, and does not land
# (without the key the new measurement is another item, which that answer does not touch: the tree must not ask less with the key)
rw = root / 'crossing_answer_late'
(rw / 'compose/shots/lock_S1a').mkdir(parents=True)
write(rw / 'config.json', dict(intake=True))
write(rw / 'compose/shots/lock_S1a/S1.json', dict(build='build_x', members=[]))
compose_report.publish(rw, 'compose', 'lock_S1a', [crossed(0.2, (3, 4))], 'a1' * 32)
put = dict(versions={x['id']: x['version'] for x in compose_report.current(rw, 'S1', 'S1a', closure.open_items(rw, 'S1'))})      # as closure.triage_begin writes it
assert put == dict(versions={fid: 'lock_S1a'})
compose_report.publish(rw, 'compose', 'lock_S1a', [crossed(40.0, (3, 200))], 'a2' * 32)
assert closure._settle(rw, fid, 'dismissed', 'triage_S1', 'no fault', put) is None, 'the answer to a question about the file of before lands on what is measured now'
it = closure.items(rw)[0]
assert (it['state'], it['version'], it['amount'], it.get('history')) == ('open', BESIDE, 40.0, None), it
compose_report.publish(rw, 'compose', 'lock_S1a', [crossed(40.0, (3, 200))], 'a2' * 32)       # read again while it stands beside the name: it stays there
assert closure._settle(rw, fid, 'dismissed', 'triage_S1', 'no fault', put) is None and closure.items(rw)[0]['version'] == BESIDE
asked = compose_report.current(rw, 'S1', 'S1a', closure.open_items(rw, 'S1'))                # the next question for the name takes it, as measured now
assert [(x['id'], x['version'], x['amount'], x[intake.FILE]) for x in asked] == [(fid, 'lock_S1a', 40.0, 'a2' * 32)] and closure.items(rw)[0]['version'] == 'lock_S1a'
assert closure._settle(rw, fid, 'note', 'triage_S1_end', 'a viewer would see it', dict(versions={x['id']: x['version'] for x in asked}))['state'] == 'note'
# it had gone to an author as a note meanwhile, and the name is assembled again: the late answer does not land either
write(rw / 'compose/shots/lock_S1b/S1.json', dict(build='build_x', members=[]))
compose_report.publish(rw, 'compose', 'lock_S1b', [crossed(0.2, (3, 4), pair=OTHER)], 'c1' * 32)
fo = closure.ident('compose', 'S1', intake.crossing(crossed(1, pair=OTHER)))
put = dict(versions={fo: 'lock_S1b'})
closure.settle(rw, fo, 'note', 'sched', 'in the text of the fix author')
compose_report.publish(rw, 'compose', 'lock_S1b', [crossed(40.0, (3, 200), pair=OTHER)], 'c2' * 32)
assert closure._settle(rw, fo, 'dismissed', 'triage_S1', 'no fault', put) is None
it = next(x for x in closure.items(rw) if x['id'] == fo)
assert (it['state'], it['version'], it['amount'], [h['state'] for h in it['history']]) == ('open', 'lock_S1b' + intake.OTHER_FILE, 40.0, ['note']), it
# an item that is settled while it stands beside a name is, for every other rule, an item of that name: a version that is measured later and not
# chosen is only recorded on it, and when another version that measured it goes on, it is found again there and asked
closure.settle(rw, fo, 'note', 'sched', 'in the text of the fix author, as measured now')
compose_report.publish(rw, 'compose', 'lock_S1fix', [crossed(3.0, (3, 9), pair=OTHER)], 'c3' * 32)
it = next(x for x in closure.items(rw) if x['id'] == fo)
assert (it['state'], it['version'], it['amount']) == ('note', 'lock_S1b' + intake.OTHER_FILE, 40.0) and intake.versions_of(it) == ['lock_S1b', 'lock_S1fix'], it
assert intake.pending(rw, {'S1': ['lock_S1b']}) == [] and intake.go_on(rw, {'S1': ['lock_S1b']}) == [], 'the name it stands beside goes on: it stays what it is there'
assert intake.pending(rw, {'S1': ['lock_S1fix']}) == [fo] and intake.go_on(rw, {'S1': ['lock_S1fix']}) == [fo]
it = next(x for x in closure.items(rw) if x['id'] == fo)
assert (it['state'], it['version'], it['amount'], [h['state'] for h in it['history']]) == ('open', 'lock_S1fix', 3.0, ['note', 'note']), it
asked = compose_report.current(r9, 'S1', 'S1a', closure.open_items(r9, 'S1'))
assert [(x['id'], x['amount'], x['version']) for x in asked] == [(fid, 40.0, 'lock_S1a')], 'the seat of that version is asked about it, as for a finding nobody has seen'
assert closure._settle(r9, fid, 'note', 'triage_S1', 'a viewer would see a fault', dict(versions={fid: 'lock_S1a'}))['state'] == 'note'
# no record of a file is not the same file: a measurement without a hash under a name somebody settled opens the item again, whatever it measures;
# so does a hash after a measurement that had none
compose_report.publish(r9, 'compose', 'lock_S1a', [crossed(40.0, (3, 200))])
it = next(x for x in closure.items(r9) if x['id'] == fid)
assert it['state'] == 'open' and it[intake.FILE] is None and [h['state'] for h in it['history']] == ['dismissed', 'note'], it
closure.settle(r9, fid, 'dismissed', 'triage_S1', 'no fault again')
compose_report.publish(r9, 'compose', 'lock_S1a', [crossed(40.0, (3, 200))])                  # no hash then and none now: nothing says it is the same file
it = next(x for x in closure.items(r9) if x['id'] == fid)
assert it['state'] == 'open' and [h['state'] for h in it['history']] == ['dismissed', 'note', 'dismissed'], 'two measurements without a record of their file are not one file'
intake.leave(r9, fid, 'bounds', 'no session follows')
compose_report.publish(r9, 'compose', 'lock_S1a', [crossed(40.0, (3, 200))], 'a2' * 32)
it = next(x for x in closure.items(r9) if x['id'] == fid)
assert it['state'] == 'open' and [h['state'] for h in it['history']] == ['dismissed', 'note', 'dismissed', 'left'], 'whatever the settlement was (a note, left with a reason): another file is asked'
# a name of the set (the look of all shots) is measured again after an edit: the same rule
fl = closure.ident('compose', 'S1', intake.crossing(crossed(1, pair=OTHER)))
compose_report.publish(r9, 'compose', 'look', [crossed(0.3, pair=OTHER)], 'b1' * 32)
closure.settle(r9, fl, 'explained', 'reader', 'the plan says they touch')
compose_report.publish(r9, 'compose', 'look', [crossed(0.3, pair=OTHER)], 'b1' * 32)
assert next(x for x in closure.items(r9) if x['id'] == fl)['state'] == 'explained'
compose_report.publish(r9, 'compose', 'look', [crossed(6.0, pair=OTHER)], 'b2' * 32)
it = next(x for x in closure.items(r9) if x['id'] == fl)
assert (it['state'], it['version'], it['amount']) == ('open', 'look' + intake.OTHER_FILE, 6.0) and [(h['state'], h['by'], h['version']) for h in it['history']] == [('explained', 'reader', 'look')], it
assert intake.versions_of(it) == ['look'] and all(intake.OTHER_FILE not in v for x in closure.items(r9) for v in x[intake.ONE]), 'a measurement is under the name it was made under'
# the row `closure` of the delivery says both numbers
was_run = getattr(lib.C, 'RUN', None)
lib.C.RUN = r9
try:
    for x in closure.open_items(r9):
        intake.leave(r9, x['id'], 'bounds', 'no session follows')
    row = intake.Intake(dict(ns, RUN=r9)).told(dict(left=closure.items(r9, state='left')))
    assert row['one'] == dict(items=2, measurements=2) and deliver.read(r9 / 'film')['lacks']['closure']['one'] == dict(items=2, measurements=2), deliver.read(r9 / 'film')['lacks']
finally:
    lib.C.RUN = was_run
# a rule that was in a review is cured by rule only where the lock that goes on evaluated it and it holds there
r10 = root / 'rule_named'
lock10 = r10 / 's/lock_S1fix/work/out'
(lock10 / 'check').mkdir(parents=True)
write(r10 / 'config.json', dict(intake=True))
for name in ('time_ok', 'lens_ok', 'dof_ok'):
    intake.put(r10, 'rule', 'S1', name, 'The rule %s of the lock does not hold' % name, kind='rule', question=name, evidence=['check.json'], rank=0, version='S1a',
               handed=dict(to='S1fix', **{'in': 'reviews/S1.md'}))
write(lock10 / 'check/check.json', dict(rules=dict(time_ok=True, lens_ok=False), rules_failed=['lens_ok'], blend_sha256='c0' * 32))
intake.Intake(dict(ns, RUN=r10))._delivered(dict(shots=dict(S1=dict(version='S1fix', dir=str(lock10)))), 'the fix stage')
got = {x['question']: x for x in closure.items(r10, source='rule')}
assert got['time_ok'].get('after') == 'cured' and got['time_ok']['closing']['asked_of'] == dict(version='S1fix', proof='c0' * 32), got['time_ok']
assert got['dof_ok']['state'] == 'note' and got['dof_ok'].get('after') is None and 'closing' not in got['dof_ok'], 'a rule the lock did not evaluate is not cured by rule'
assert got['lens_ok']['state'] == 'left' and got['lens_ok']['open_reason']['class'] == 'still', got['lens_ok']
# who an item is by after a rule has cured it: intake's, as after leave(), whoever had settled it before; the rule that asked is named in its
# closing, and the settlement it had is the last entry of its history. (cure() kept the earlier `by`: an item that the stage of a round had
# left stood, after the rule's cure, as a note of that stage, and a reader that holds that stage's closings to the seats they name took the
# rule's name for a session's.) Five items of one run; the ledger is closed before the last, so that what arrives then is left by `closure`
r11 = root / 'cured_by'
lock11 = r11 / 's/lock_S1fix/work/out'
for d in (r11 / 'hand', r11 / 'stage', r11 / 'reports', lock11 / 'check'):
    d.mkdir(parents=True)
write(r11 / 'hand' / 'contracts.json', dict(fps=24, shots=[dict(id='S1', frames=12, data=True)], data=dict(channels=[dict(name='lid')])))
write(r11 / 'config.json', dict(intake=True))
cfg11, GONE11 = dict(proof=True, proof_at=['data', 'lock', 'farm']), 'the data was reopened and the earlier version kept (version 2, round 1 of 2)'
item11 = lambda fid: next(x for x in closure.items(r11) if x['id'] == fid)
last11 = lambda it: {k: it['history'][-1].get(k) for k in ('state', 'by', 'why')}
# (i) a statement that was handed to an author stays intake's note with what it carried; the rule is named in the closing, never as who settled it
note11 = intake.put(r11, 'election', 'S1', 'k_cured', 'The cup floats', version='S1a', handed=dict(to='S1fix', **{'in': 'reviews/S1.md'}))
it = intake.cure(r11, note11, 'does the cup float', 'S1fix', 'rule:a check made again', 'check.json')
assert (it['state'], it['by'], it['after'], it['closing']['by'], it['handed']) == ('note', 'intake', 'cured', 'rule:a check made again', note11['handed']) \
    and last11(it) == dict(state='note', by='intake', why=note11['why']), 'a handed note that a rule cured is not intake\'s note as it was: %r' % (it,)
# (a caller that names no task: the closing is the rule's word alone, field for field what it was before a task could be named)
assert it['closing'] == dict(question='does the cup float', asked_of=dict(version='S1fix', proof=None), by='rule:a check made again', author=None, answer='cured',
                             evidence='check.json') and list(it['closing']) == ['question', 'asked_of', 'by', 'author', 'answer', 'evidence'], it['closing']
# (ii) an item nobody had settled: intake's, and nothing goes to its history
closure.add(r11, 'rule', 'S1', 'lens_ok', 'The rule lens_ok of the lock does not hold', version='S1a', kind='rule', intake=True, question='lens_ok')
it = intake.cure(r11, item11('rule:S1:lens_ok'), 'lens_ok', 'S1fix', 'rule:lens_ok', 'check.json')
assert (it['state'], it['by'], it['after']) == ('note', 'intake', 'cured') and 'history' not in it, 'an item nobody had settled, cured by a rule, is not intake\'s: %r' % (it,)
# (iii) an item of the proof that the stage of a round left (lanework/reopen.py settles it so), and a later phase finds the same test as expected
one11 = proofrun._items(r11, 'data', dict(state='done', summary='failed', failed_why=[dict(test=PROG, kind='program', why='different bytes')]), cfg11)[0]
closure.settle(r11, one11['id'], 'left', 'reopen', GONE11, open_reason={'class': 'upstream_refused', 'detail': GONE11}, reopen=dict(round=1, decision='reverted'))
proofrun._items(r11, 'farm', dict(state='done', summary='verified', verified_tests=[PROG]), cfg11)
it = item11(one11['id'])
assert (it['state'], it['by'], it['after'], it['closing']['by'], it['closing'].get('rule_words')) == ('note', 'intake', 'cured', 'rule:proof_verdict', 'the same test of the proof on the frames of the farm') \
    and last11(it) == dict(state='left', by='reopen', why=GONE11) and it['reopen'] == dict(round=1, decision='reverted'), \
    'an item the stage of a round left, cured by a later phase of the proof, still reads as that stage\'s: %r' % (it,)
# (iv) a rule of the lock that the stage of a round left, and the lock that goes on evaluated it and it holds there; the words the item had stay
rule11 = intake.put(r11, 'rule', 'S1', 'time_ok', 'The rule time_ok of the lock does not hold', kind='rule', question='time_ok', evidence=['check.json'], rank=0, version='S1a',
                    handed=dict(to='S1fix', **{'in': 'reviews/S1.md'}))
closure.settle(r11, rule11['id'], 'left', 'reopen', GONE11, open_reason={'class': 'upstream_refused', 'detail': GONE11})
write(lock11 / 'check/check.json', dict(rules=dict(time_ok=True), rules_failed=[], blend_sha256='c0' * 32))
intake.Intake(dict(ns, RUN=r11))._delivered(dict(shots=dict(S1=dict(version='S1fix', dir=str(lock11)))), 'the fix stage')
it = it0 = item11(rule11['id'])
assert (it['state'], it['by'], it['after'], it['closing']['by'], it['closing'].get('rule_words')) == ('note', 'intake', 'cured', 'rule:lock_S1fix', 'time_ok') \
    and last11(it) == dict(state='left', by='reopen', why=GONE11), \
    'a rule the stage of a round left, cured on the lock that goes on, still reads as that stage\'s: %r' % (it,)
assert it['why'] == GONE11 and it['open_reason'] is None, 'the cure writes no words of its own: the item keeps the words it had, and its reason is gone: %r' % (it,)
# (v) the verdict of the proof was not there when the scene had ended (the ledger leaves what arrives then, by `closure`), and then it has come
closure._close(r11, dict(closure='act'), lambda it: 'no seat settled it before the scene ended')
wait11 = proofrun._items(r11, 'farm', dict(state='pending', waited_s=0.0), cfg11)[0]
assert (wait11['state'], wait11['by'], wait11['why']) == ('left', 'closure', closure.AFTER_END), wait11
(r11 / 'proof_at' / 'farm').mkdir(parents=True, exist_ok=True)
write(r11 / 'proof_at' / 'farm' / 'proof.json', dict(ok=True, tests=1, failed=0))      # the report, as the phase's reading leaves it in the run
proofrun._items(r11, 'farm', dict(state='done', summary='verified', verified_tests=[PROG]), cfg11)
it = item11(wait11['id'])
assert it.get('closing'), 'the verdict that has come, with its report there, is not cured: %r' % (it,)
assert (it['state'], it['by'], it['after'], it['closing']['by'], it['closing'].get('rule_words')) == ('note', 'intake', 'cured', 'rule:proof_verdict', 'the report of the proof was read') \
    and last11(it) == dict(state='left', by='closure', why=closure.AFTER_END), 'a verdict that came after the scene had ended still reads as the ledger\'s own word: %r' % (it,)
# ... and in the other states, and where another writer than those two had settled it. One door, one answer: the settlement that cure() writes is
# intake's, and the one the item had is the last entry of its history (the ledger's door keeps of it: state, by, why, version, at)
r12 = root / 'cured_whose'
for d in (r12 / 'hand', r12 / 'stage', r12 / 'reports'):
    d.mkdir(parents=True)
write(r12 / 'hand' / 'contracts.json', dict(fps=24, shots=[dict(id='S1', frames=12, data=True)], data=dict(channels=[dict(name='lid')])))
write(r12 / 'config.json', dict(intake=True))
item12 = lambda fid: next(x for x in closure.items(r12) if x['id'] == fid)
last12 = lambda it: {k: it['history'][-1].get(k) for k in ('state', 'by', 'why', 'version')}
whose12 = lambda it: (it['state'], it['by'], it.get('after'), (it.get('closing') or {}).get('answer'))
SEAT12, CANNOT12, FAULT12, ROUND12 = 'triage_S1', 'the triage seat could not tell from its pictures: the lid is behind the hand', 'a viewer would see a fault', \
    'the data was reopened and version 2 kept: the seats that look at it are still out'
COUNT12 = 'The samples of the data, counted twice'
made12 = {x['question']: x for x in proofrun._items(r12, 'data', dict(state='done', summary='failed', failed_why=[
    dict(test=PROG, kind='program', why='different bytes'), dict(test=COUNT12, kind='program', why='another count')]), cfg11)}
assert sorted(made12) == sorted([PROG, COUNT12]), made12
# (vi) left by a writer that is neither intake, the ledger nor the stage of a round: a seat (the triage seat leaves what it cannot tell under its own
# name) and a package. The proof puts its question to every earlier item that is left, whoever left it
closure.settle(r12, made12[PROG]['id'], 'left', SEAT12, CANNOT12)
# (vii) a note already, of another writer: the stage of a round writes notes under its own name, and so does a triage seat. The proof puts its
# question to an earlier item that is a note as to one that is left
closure.settle(r12, made12[COUNT12]['id'], 'note', 'reopen', ROUND12, reopen=dict(round=1, decision='kept'))
proofrun._items(r12, 'farm', dict(state='done', summary='verified', verified_tests=[PROG, COUNT12]), cfg11)
it = item12(made12[PROG]['id'])
assert whose12(it) == ('note', 'intake', 'cured', 'cured') and last12(it) == dict(state='left', by=SEAT12, why=CANNOT12, version=made12[PROG]['version']), \
    'an item a seat had left, cured by a later phase of the proof, still reads as that seat\'s: %r' % (it,)
closure.add(r12, 'qc', 'S1', 'flash_9', 'the lamp flashes at frame 9', version='S1a')
closure.settle(r12, 'qc:S1:flash_9', 'left', 'qcsort', 'no planned moment explains it')
it = intake.cure(r12, item12('qc:S1:flash_9'), 'does the lamp flash', 'S1fix', 'rule:a check made again', 'check.json')
assert whose12(it) == ('note', 'intake', 'cured', 'cured') and last12(it) == dict(state='left', by='qcsort', why='no planned moment explains it', version='S1a'), \
    'an item a package had left, cured by a rule, still reads as that package\'s: %r' % (it,)
it = item12(made12[COUNT12]['id'])
assert whose12(it) == ('note', 'intake', 'cured', 'cured') and last12(it) == dict(state='note', by='reopen', why=ROUND12, version=made12[COUNT12]['version']) \
    and it['reopen'] == dict(round=1, decision='kept'), 'a note of the stage of a round, cured by a later phase of the proof, still reads as that stage\'s note: %r' % (it,)
closure.add(r12, 'close', 'S1', 't0', 'the buckle is open', version='S1a')
closure.settle(r12, 'close:S1:t0', 'note', SEAT12, FAULT12, note='close the buckle before the lid moves')
it = intake.cure(r12, item12('close:S1:t0'), 'is the buckle closed', 'S1fix', 'rule:a check made again', 'check.json')
assert whose12(it) == ('note', 'intake', 'cured', 'cured') and last12(it) == dict(state='note', by=SEAT12, why=FAULT12, version='S1a') \
    and it['note'] == 'close the buckle before the lid moves', 'a note of a seat, cured by a rule, still reads as that seat\'s note: %r' % (it,)
# (viii) the door used on an item that somebody CLOSED: the settlement it writes is intake's there too, and the closer's is the last entry of the
# history. This row holds WHOSE the settlement is where the door is used, not WHEN it is to be used: that is its caller's to say (neither the
# proof nor the rules of a lock use it on a closed item: each keeps the item as it is and writes `seen_again` beside it, above and below)
for key, state, by, why, more in (
        ('t1', 'repair', 'reopen', 'the round kept version 2 and the same test is as expected on its trial', dict(reopen=dict(round=1, decision='kept'))),
        ('t2', 'dismissed', SEAT12, 'the buckle is closed at its moment', dict(closing=dict(question='is the buckle closed', by=[SEAT12], answer='no fault',
                                                                                    margin=dict(asked=1, against=0, flip=1, **{'for': 1})))),
        ('t3', 'explained', 'rule', 'the contract plans a lamp that fails at frame 40', {})):
    closure.add(r12, 'close', 'S1', key, 'the strap hangs loose', version='S1a')
    closure.settle(r12, 'close:S1:' + key, state, by, why, **more)
    it = intake.cure(r12, item12('close:S1:' + key), 'does the strap hang loose', 'S1fix', 'rule:a check made again', 'check.json')
    assert whose12(it) == ('note', 'intake', 'cured', 'cured') and last12(it) == dict(state=state, by=by, why=why, version='S1a'), \
        'an item that %s had settled as %s, where a rule cured it, still reads as its closer\'s: %r' % (by, state, it)
print('who a cured item is by: intake, whoever had settled it before and in whatever state; the rule that asked is in its closing, the settlement it had in its history')
# (viii-b) the fix stage's last word on the notes of a shot (closure.Closure.settle_fix, the closure acting). Where the delivered version is the one a
# note was raised on, the loop leaves the note by `closure`: it "reached the author and no fix was kept". A note that a rule cured waited for no
# fix: the loop passes it over (by `intake`, after `cured`) and nothing is written to it. The loop is as it was for every other note of the shot:
# intake's own note that nobody cured, a seat's note, and a seat's note that a later look found cured
r12b = root / 'cured_kept'
lock12b = r12b / 's/lock_S1a/work/out'                      # (the version S1a, elected and delivered: no fix was kept)
(lock12b / 'check').mkdir(parents=True)
KEPT12 = 'the note reached the author and no fix was kept (S1fix): the delivered version is the one it was raised on'
handed12 = dict(to='S1fix', **{'in': 'reviews/S1.md'})
cured12 = intake.cure(r12b, intake.put(r12b, 'election', 'S1', 'k_cured', 'The cup floats', version='S1a', handed=handed12), 'does the cup float', 'S1a',
                      'rule:time_ok', 's/lock_S1a/work/out/check/check.json', task='lock_S1a')
plain12 = intake.put(r12b, 'election', 'S1', 'k_plain', 'The lid is askew', version='S1a', handed=handed12)
for key12, more12 in (('t0', {}), ('t1', dict(after='cured', after_version='S1a'))):
    closure.add(r12b, 'close', 'S1', key12, 'the buckle is open', version='S1a')
    closure.settle(r12b, 'close:S1:' + key12, 'note', SEAT12, FAULT12, note='close the buckle before the lid moves', **more12)
closure.Closure(dict(RUN=r12b, CFG=dict(intake=True, closure='act'), log=lambda *a: None)).settle_fix(
    dict(shots=dict(S1=dict(dir=str(lock12b), version='S1a', fix='S1fix'))), dict(S1=dict(dir=str(lock12b))))
now12 = {x['id']: x for x in closure.items(r12b)}
assert now12[cured12['id']] == cured12, 'a note that a rule cured was left as a note that waited for a fix which was not kept: %r' % (
    {k: now12[cured12['id']].get(k) for k in ('state', 'by', 'why', 'after', 'closing', 'history')},)
for fid12, by12 in ((plain12['id'], 'intake'), ('close:S1:t0', SEAT12), ('close:S1:t1', SEAT12)):
    it = now12[fid12]
    assert (it['state'], it['by'], it['why']) == ('left', 'closure', KEPT12) and (it['history'][-1]['state'], it['history'][-1]['by']) == ('note', by12), \
        'a note of %s that no rule cured is not left by the fix stage\'s last word as it was before: %r' % (by12, it)
print('the fix stage\'s last word: a note that a rule cured is passed over; every other note of a shot that delivers the version it was raised on is left as before')
# (ix) the other answer of the same reading: a rule of the lock that somebody CLOSED, and the rule FAILS in another version, the one that goes on.
# It is told. The ledger's own door opens an item that is found again on another version (its settlement goes to the history; what belonged to
# the earlier version, the closer's closing with it, is off the item), and intake leaves it standing as `still`: it is one of the left items of
# intake that the delivery's sentence counts
lock12 = r12 / 's/lock_S1fix/work/out'
(lock12 / 'check').mkdir(parents=True)
CLOSED12 = (('strap_ok', 'repair', 'reopen', 'the round kept version 2 and the same test is as expected on its trial',
             dict(closing=dict(question='strap_ok', asked_of=dict(version='S1b'), by='rule:proof_lock', answer='cured', evidence='proof_at/again/1/answer.json'))),
            ('buckle_ok', 'dismissed', SEAT12, 'the buckle is closed at its moment',
             dict(closing=dict(question='buckle_ok', by=[SEAT12], answer='no fault', margin=dict(asked=1, against=0, flip=1, **{'for': 1})))),
            ('lamp_ok', 'explained', 'rule', 'the contract plans a lamp that fails at frame 40', {}))
for name, state, by, why, more in CLOSED12:
    intake.put(r12, 'rule', 'S1', name, 'The rule %s of the lock does not hold' % name, kind='rule', question=name, evidence=['check.json'], rank=0, version='S1a',
               handed=dict(to='S1fix', **{'in': 'reviews/S1.md'}))
    closure.settle(r12, 'rule:S1:' + name, state, by, why, **more)
write(lock12 / 'check/check.json', dict(rules={x[0]: False for x in CLOSED12}, rules_failed=[x[0] for x in CLOSED12], blend_sha256='c0' * 32))
intake.Intake(dict(ns, RUN=r12))._delivered(dict(shots=dict(S1=dict(version='S1fix', dir=str(lock12)))), 'the scene')
for name, state, by, why, more in CLOSED12:
    it = item12('rule:S1:' + name)
    assert (it['state'], it['by'], (it.get('open_reason') or {}).get('class'), it.get('after'), it.get('after_version'), it['version'], it.get('first_version')) == \
        ('left', 'intake', 'still', 'still', 'S1fix', 'S1fix', 'S1a') and last12(it) == dict(state=state, by=by, why=why, version='S1a'), \
        'a rule that %s had closed as %s fails in the version that goes on, and the item does not stand as still there: %r' % (by, state, it)
    assert 'closing' not in it and it.get('intake') is True and 'fails in version S1fix, the one that goes on' in it['why'], \
        'the closing that was given of the earlier version is still on the item, or the item is not among those the delivery counts: %r' % (it,)
told12 = intake.grouped([x for x in closure.items(r12, state='left') if x.get('intake')], final=dict(S1='S1fix'))
assert {'rule:S1:' + x[0] for x in CLOSED12} <= set(told12['ids']) and told12['reasons'].get('still') == len(CLOSED12) == told12['count'], \
    'the delivery\'s sentence does not count the closed rules that fail in the version that goes on: %r' % (told12,)
print('a rule that somebody closed and that fails in another version, the one that goes on, stands again: left as still, by intake, and counted in the delivery')
# a rule of the lock that somebody CLOSED (repair, dismissed, explained) is its closer's: the lock that goes on takes nothing from it. What the rule
# shows in the version that goes on is written beside the item (`seen_again`: the version, cured or still, the check that was read), where the
# lock evaluated the rule; whether the closing stands with that beside it is for whoever judges closings. Twelve items: each state, the rule
# holding or failing, the version that goes on (S1fix) being the item's own or another. Failing in another version is row (ix): it stands again
r13 = root / 'closed_rule'
lock13, CHECK13 = r13 / 's/lock_S1fix/work/out', 's/lock_S1fix/work/out/check/check.json'
(lock13 / 'check').mkdir(parents=True)
write(r13 / 'config.json', dict(intake=True))
item13 = lambda name: next(x for x in closure.items(r13) if x['id'] == 'rule:S1:' + name)
CASES13 = [(state, says, where) for state in ('repair', 'dismissed', 'explained') for says in ('cured', 'still') for where in ('own', 'other')]
name13 = lambda state, says, where: '%s_%s_%s' % (state, says, where)
for name, state, by, why, more in CLOSED12:
    for says in ('cured', 'still'):
        for where in ('own', 'other'):
            intake.put(r13, 'rule', 'S1', name13(state, says, where), 'The rule %s of the lock does not hold' % name13(state, says, where), kind='rule',
                       question=name13(state, says, where), evidence=['check.json'], rank=0, version='S1fix' if where == 'own' else 'S1a',
                       handed=dict(to='S1fix', **{'in': 'reviews/S1.md'}))
            closure.settle(r13, 'rule:S1:' + name13(state, says, where), state, by, why, **more)
intake.put(r13, 'rule', 'S1', 'unread', 'The rule unread of the lock does not hold', kind='rule', question='unread', evidence=['check.json'], rank=0, version='S1a',
           handed=dict(to='S1fix', **{'in': 'reviews/S1.md'}))
closure.settle(r13, 'rule:S1:unread', 'dismissed', SEAT12, 'the buckle is closed at its moment')
was13 = {x['question']: x for x in closure.items(r13, source='rule')}
write(lock13 / 'check/check.json', dict(rules={name13(*c): c[1] == 'cured' for c in CASES13}, rules_failed=[name13(*c) for c in CASES13 if c[1] == 'still'],
                                         blend_sha256='c0' * 32))
intake.Intake(dict(ns, RUN=r13))._delivered(dict(shots=dict(S1=dict(version='S1fix', dir=str(lock13)))), 'the fix stage')
rest13 = lambda it: json.dumps({k: v for k, v in it.items() if k not in ('seen_again', 'at', 'history')}, sort_keys=True)
past13 = lambda it: {k: it.get(k) for k in ('state', 'by', 'why', 'version', 'at')}
for state, says, where in CASES13:
    was, it = was13[name13(state, says, where)], item13(name13(state, says, where))
    if (says, where) == ('still', 'other'):                # found again on another version: the ledger's door opens it and it stands (row (ix)); nothing beside it
        assert (it['state'], it['by'], (it.get('open_reason') or {}).get('class'), it.get('after_version')) == ('left', 'intake', 'still', 'S1fix') \
            and 'seen_again' not in it and it['history'] == was['history'] + [past13(was)], \
            'a rule %s as %s that fails in another version, the one that goes on: %r' % (was['by'], state, it)
        continue
    assert rest13(it) == rest13(was), 'the lock that goes on (%s there, %s version) changed an item that %s had closed as %s: %r, it was %r' % (says, where, was['by'], state, it, was)
    assert it.get('seen_again') == dict(version='S1fix', answer=says, evidence=CHECK13), \
        'what the rule shows in the version that goes on (%s, %s version) is not beside the item %s had closed as %s: %r' % (says, where, was['by'], state, it.get('seen_again'))
    assert it['history'] == was['history'] + [past13(was)] and (it['state'], it['by'], it['why'], it.get('closing')) == (state, was['by'], was['why'], was.get('closing')), it
    assert it['at'] > was['at'], 'what the lock shows was written beside the item, and the item\'s `at` is not the time of that write (it was %r, it is %r)' % (was['at'], it['at'])
assert rest13(item13('unread')) == rest13(was13['unread']) and 'seen_again' not in item13('unread') and item13('unread')['at'] == was13['unread']['at'], \
    'a rule the lock that goes on did not evaluate has an answer beside it: %r' % (item13('unread'),)
# read again when the scene ends, the same check: the same answer is beside the item already, and nothing is written
now13 = {x['question']: x for x in closure.items(r13, source='rule')}
intake.Intake(dict(ns, RUN=r13))._delivered(dict(shots=dict(S1=dict(version='S1fix', dir=str(lock13)))), 'the scene')
for state, says, where in CASES13:
    if (says, where) != ('still', 'other'):
        assert item13(name13(state, says, where)) == now13[name13(state, says, where)], \
            'the same reading again wrote on the item %s had closed as %s (%s, %s version): %r' % (now13[name13(state, says, where)]['by'], state, says, where, item13(name13(state, says, where)))
# ... and another answer of a later reading replaces the one beside it: the rule that held in the fix stage's reading fails in the scene's
write(lock13 / 'check/check.json', dict(rules={name13('dismissed', 'cured', 'own'): False}, rules_failed=[name13('dismissed', 'cured', 'own')], blend_sha256='c0' * 32))
intake.Intake(dict(ns, RUN=r13))._delivered(dict(shots=dict(S1=dict(version='S1fix', dir=str(lock13)))), 'the scene')
it = item13(name13('dismissed', 'cured', 'own'))
assert it['seen_again'] == dict(version='S1fix', answer='still', evidence=CHECK13) and rest13(it) == rest13(was13[name13('dismissed', 'cured', 'own')]), it
print('a rule that somebody closed stays its closer\'s: what the lock that goes on shows of it, cured or still, is written beside it and nothing else is changed')
# A HOLD of the settlement, handed on. Where a tree has a closing standard that acts and the settlement at the end of the scene raises, the scheduler
# is handed, in place of a summary, {mode, held: {error, where, record}, left: EVERY finding of the ledger, tally}: each finding a row {id, shot,
# frames, text, by, state, why}, those that are left first (with their own reason), then the open ones, then those carried as settled. This tree
# has no program that makes one: the summary below is MADE BY HAND in that form (hold14), with the hold's own words. told() hands it on: the row
# `closure` says `held` as it came, and its count, ids, reasons, tiers and reason are of the same findings, all of them
r14 = root / 'held_row'
write(r14 / 'config.json', dict(intake=True))
SAID14 = 'the settlement at the end of the scene did not run'
HELD14 = dict(error="KeyError('by')", where='closing.py:2901 in classify', record=str(r14 / 'closure/end/held.json'))


def hold14(run, more=()):
    order = lambda x: (0 if x.get('state') == 'left' else 1 if x.get('state') == 'open' else 2, str(x.get('id')))      # noqa: E731
    rows = [dict(id=x['id'], shot=x.get('shot'), frames=x.get('frames'), text=x.get('text'), by=x.get('by'), state=x['state'],
                 why=x.get('why') if x['state'] == 'left' else SAID14 if x['state'] == 'open' else
                 '%s: it is carried as %s by %s, and the closing standard did not read it' % (SAID14, x['state'], x.get('by')))
            for x in sorted(closure.items(run) + list(more), key=order)]
    return dict(mode='act', held=dict(HELD14), left=rows, tally=None)


def line14(closed):                                        # the row `closure` as the scheduler's own line writes it before told(): the count, and each id with its reason
    left = (closed or {}).get('left') or []
    why = '; '.join('%s: %s' % (x.get('id'), x.get('why')) for x in left)
    return dict(what='%d findings of the checks stay open at the end of the scene' % len(left), **({'why': why[:900]} if why else {})) if left else None


def said14(run_, closed, **cfg):                           # the scheduler's two lines at the end of a scene, in its order: its own row `closure`, then told(). (what told() returned, the row after it)
    was = getattr(lib.C, 'RUN', None)
    lib.C.RUN = run_
    try:
        deliver.told('closure', closed and closed.get('left') and '%d findings of the checks stay open at the end of the scene' % len(closed['left']),
                     closed and '; '.join('%s: %s' % (x.get('id'), x.get('why')) for x in closed.get('left') or []))
        assert deliver.read(run_ / 'film')['lacks'].get('closure') == line14(closed), 'the scheduler\'s line, written out here, is not the row it writes'
        return intake.Intake(dict(ns, RUN=run_, **({'CFG': cfg} if cfg else {}))).told(closed), deliver.read(run_ / 'film')['lacks'].get('closure')
    finally:
        lib.C.RUN = was


closure.add(r14, 'qc', 'S1', 'flash_9', 'the lamp flashes at frame 9', version='S1a')                       # left: a check's finding, with the ledger's own reason
closure.settle(r14, 'qc:S1:flash_9', 'left', 'closure', 'no seat settled it before the scene ended')
intake.put(r14, 'review', 'S1', 'strap', 'The strap hangs loose', version='S1a', left=('still', 'it was stated on the delivered version'))      # left: a stated problem
closure.add(r14, 'close', 'S1', 't0', 'the buckle is open', version='S1a')                                 # open: a check's finding
closure.add(r14, 'rule', 'S1', 'time_ok', 'The rule time_ok of the lock does not hold', version='S1a', kind='rule', intake=True, question='time_ok')      # open: a rule
intake.put(r14, 'review', 'S1', 'lens', 'The lens breathes', version='S1a', handed=dict(to='S1fix', **{'in': 'reviews/S1.md'}))      # carried: a note
closure.add(r14, 'close', 'S1', 't1', 'the strap hangs loose', version='S1a')                              # carried: a seat's "no fault"
closure.settle(r14, 'close:S1:t1', 'dismissed', 'triage_S1', 'the strap is tight at its moment')
closure.add(r14, 'qc', 'S1', 'dark_3', 'frame 3 is dark', version='S1a')                                   # carried: a round's repair
closure.settle(r14, 'qc:S1:dark_3', 'repair', 'reopen', 'the round kept version 2')
assert sorted(x['state'] for x in closure.items(r14)) == ['dismissed', 'left', 'left', 'note', 'open', 'open', 'repair']
closed14 = hold14(r14)
LEFT14, OPEN14, KEPT14 = ['qc:S1:flash_9', 'review:S1:strap'], ['close:S1:t0', 'rule:S1:time_ok'], ['close:S1:t1', 'qc:S1:dark_3', 'review:S1:lens']
assert [x['id'] for x in closed14['left']] == LEFT14 + OPEN14 + KEPT14, 'the hold by hand, in the hold\'s order: %r' % ([x['id'] for x in closed14['left']],)
before14 = json.dumps(closure.load(r14), sort_keys=True)
# the key off: nothing is said and nothing is written, with a hold as without one: the row stays the scheduler's, as its line wrote it
assert said14(r14, closed14, closure='act') == (None, line14(closed14)) and 'held' not in line14(closed14) \
    and json.dumps(closure.load(r14), sort_keys=True) == before14, 'without the key a hold is not handed on by intake'
row14, told14 = said14(r14, closed14)
assert told14 != line14(closed14), 'under a hold told() left the row as the scheduler\'s line wrote it: each id with the hold\'s reason, no `held`, no ids, no reasons'
assert told14.get('held') == HELD14, 'the row of a hold that intake says again does not carry the hold: %r' % (told14.get('held'),)
assert told14.get('count') == 7 == len(closed14['left']) and told14['what'] == '7 findings of the checks stay open at the end of the scene: 3 of them are ' \
    'stated problems that intake took in', 'the count of a hold is every finding it handed on, and intake\'s own among them in every state: %r' % (told14,)
assert sorted(told14['ids']) == sorted(LEFT14 + OPEN14 + KEPT14) and 'ids_more' not in told14 and row14['count'] == 7, \
    'the ids of a hold are not the findings it handed on (the count says %d): %r' % (told14.get('count'), told14['ids'])
assert (sorted(told14['ids'][:2]), sorted(told14['ids'][2:4]), sorted(told14['ids'][4:])) == (LEFT14, OPEN14, KEPT14), \
    'what is left first, then what is open, then what is carried as settled: %r' % (told14['ids'],)
assert told14['reasons'] == dict(other=1, still=1, open=2, note=1, dismissed=1, repair=1) and sum(told14['reasons'].values()) == told14['count'], \
    'the reasons of a hold: a left finding under its own class, every other under the state the hold says it is carried in: %r' % (told14['reasons'],)
assert told14['tiers'] == {'on what is delivered': 2, 'open: the settlement did not run': 2, 'carried as settled: the settlement did not read it': 3} \
    and sum(told14['tiers'].values()) == told14['count'], 'the tiers of a hold: %r' % (told14['tiers'],)
assert told14['why'].startswith('7 stand: still 1, other 1, dismissed 1, note 1, open 2, repair 1. on what is delivered 2, open: the settlement did not run 2, '
                                'carried as settled: the settlement did not read it 3. ') and told14['why'] == row14['why'][:900], told14['why']
assert 'review:S1:strap (still): it was stated on the delivered version' in told14['why'] and 'qc:S1:flash_9 (other): no seat settled it before the scene ended' in told14['why'] \
    and 'close:S1:t0 (open): %s;' % SAID14 in told14['why'], 'a left finding is listed with its own reason, an open one with the hold\'s words: %r' % (told14['why'],)
assert told14.get('statements') == 7 and json.dumps(closure.load(r14), sort_keys=True) == before14, 'a hold handed on writes nothing into the ledger'
# no finding is left in the ledger (one open, one a seat took for no fault), and two rows of the hold name findings the ledger does not have: each
# is counted as the hold handed it. The reason does not read "0 stand"
r15 = root / 'held_none_left'
write(r15 / 'config.json', dict(intake=True))
closure.add(r15, 'close', 'S1', 't0', 'the buckle is open', version='S1a')
closure.add(r15, 'close', 'S1', 't1', 'the strap hangs loose', version='S1a')
closure.settle(r15, 'close:S1:t1', 'dismissed', 'triage_S1', 'the strap is tight at its moment')
GONE15 = [dict(id='qc:S9:lost', shot='S9', text='a finding the ledger does not have', by=None, state='open'),
          dict(id='qc:S9:lost_left', shot='S9', text='another one', by='closure', state='left', why='it stands')]
closed15 = hold14(r15, GONE15)
told15 = said14(r15, closed15)[1]
assert told15['count'] == 4 and told15['ids'] == ['qc:S9:lost_left', 'close:S1:t0', 'qc:S9:lost', 'close:S1:t1'] and told15['held'] == HELD14 \
    and told15['what'] == '4 findings of the checks stay open at the end of the scene', told15
assert told15['reasons'] == dict(other=1, open=2, dismissed=1) and told15['tiers'] == {
    'on what is delivered': 1, 'open: the settlement did not run': 2, 'carried as settled: the settlement did not read it': 1}, told15
assert told15['why'] == ('4 stand: other 1, dismissed 1, open 2. on what is delivered 1, open: the settlement did not run 2, carried as settled: the settlement did not '
                         'read it 1. qc:S9:lost_left (other): it stands; close:S1:t0 (open): %s; qc:S9:lost (open): %s; close:S1:t1 (dismissed): %s' % (
                             SAID14, SAID14, ('%s: it is carried as dismissed by triage_S1, and the closing standard did not read it' % SAID14)[:110])), told15['why']
only15 = hold14(r15)                                       # the ledger's two alone: none of them is left
told15 = said14(r15, only15)[1]
assert told15['count'] == 2 and told15['ids'] == ['close:S1:t0', 'close:S1:t1'] and told15['reasons'] == dict(open=1, dismissed=1) and '0 stand' not in told15['why'] \
    and told15['why'].startswith('2 stand: dismissed 1, open 1. open: the settlement did not run 1, carried as settled: the settlement did not read it 1. close:S1:t0 (open): '), told15
# more findings than a row lists ids of: the count is the ids and those that are not listed
many15 = hold14(r15, [dict(id='qc:S9:n%03d' % k, shot='S9', text='one of many', by=None, state='open') for k in range(intake.IDS + 3)])
told15 = said14(r15, many15)[1]
assert told15['count'] == intake.IDS + 5 == len(told15['ids']) + told15['ids_more'] == sum(told15['reasons'].values()) == sum(told15['tiers'].values()) \
    and told15['what'] == '%d findings of the checks stay open at the end of the scene' % (intake.IDS + 5), (told15['count'], len(told15['ids']), told15.get('ids_more'))
# the four forms in which a hold reaches told(), on one ledger of eight findings as a scene leaves them at its end: four left (one by the
# scheduler with its reason, three stated problems that intake left when nobody had asked them of what is delivered), one open, and three carried
# as settled (an owner's repair, a seat's "no fault", a note of intake that a rule of the lock cured). (a) the hold as it is handed on: every
# finding. (b) the same after the notice of the composition (config compose), which keeps of `left` the rows that are left items of the ledger:
# those four, and `held` still beside them. (c) the same scene with nothing left: one open, three carried. (d) that scene after the notice:
# `held`, and no row at all. In each, what told() writes agrees with itself: the number in the sentence, `count`, the ids, the reasons and the
# tiers are of the same findings, and the row says `held`. It is never a count of the hold beside the ids of the ledger's left items, and never
# a reason of no finding ("0 stand")
def scene17(name, with_left):
    r = root / name
    r.mkdir()
    write(r / 'config.json', dict(intake=True))
    closure.add(r, 'real', 'S1', 'floor', 'the floor is flat', version='S1fix')
    closure.settle(r, 'real:S1:floor', 'dismissed', 'triage_S1_end', 'as planned')
    closure.add(r, 'election', 'S1', 'lamp', 'the lamp floats above the table', frames=[80, 96], version='S1fix')
    closure.settle(r, 'election:S1:lamp', 'repair', 'owner', 'confirmed on S1fix')
    it = intake.put(r, 'rule', 'S1', 'time_ok', 'The rule time_ok of the lock does not hold', kind='rule', question='time_ok', evidence=['s/lock_S1a/work/out/check/check.json'],
                    rank=0, raised_by=['lock_S1a'], version='S1a', left=('bounds', 'the rule time_ok fails in version S1a, which the election chose: no author session follows it'))
    intake.cure(r, it, 'time_ok', 'S1fix', 'rule:time_ok', 's/lock_S1fix/work/out/check/check.json', proof='ab' * 32, author='S1fix', task='lock_S1fix')
    closure.add(r, 'review', 'S1', 'late', 'the cup leaves the table late')
    if with_left:
        closure.add(r, 'review', 'S1', 'lid', 'the lid drifts')
        closure.settle(r, 'review:S1:lid', 'left', 'sched', 'the data is fixed since stage 2')
        for key in ('cup_a', 'cup_b', 'cup_c'):
            intake.put(r, 'election', 'S1', key, 'The cup floats (%s)' % key, version='S1a', handed=dict(to='S1fix', **{'in': 'reviews/S1.md'}))
        closure.settle(r, 'election:S1:cup_a', 'note', 'verify', 'x', after='still', after_version='S1fix', after_why='two of three seats still see it')
    intake.Intake(dict(ns, RUN=r))._end(dict(shots=dict(S1=dict(version='S1fix'))))      # the end of the scene, before the settlement: intake leaves what nobody asked
    return r


r17, r18 = scene17('held_as_played', True), scene17('held_as_played_none_left', False)
LEFT17, REST17 = ['review:S1:lid', 'election:S1:cup_a', 'election:S1:cup_b', 'election:S1:cup_c'], ['review:S1:late', 'election:S1:lamp', 'real:S1:floor', 'rule:S1:time_ok']
assert sorted((x['id'], x['state']) for x in closure.items(r17)) == sorted([(i, 'left') for i in LEFT17] + list(zip(REST17, ('open', 'repair', 'dismissed', 'note')))) \
    and sorted((x['id'], x['state']) for x in closure.items(r18)) == sorted(zip(REST17, ('open', 'repair', 'dismissed', 'note')))
hold17, hold18 = hold14(r17), hold14(r18)
kept17 = dict(hold17, left=[x for x in hold17['left'] if x['state'] == 'left'])
agree17 = lambda t: (int(t['what'].split()[0]), t.get('count'), len(t.get('ids') or []), sum((t.get('reasons') or {}).values()), sum((t.get('tiers') or {}).values()),  # noqa: E731
                     t.get('statements'), int(t['why'].split()[0]))
ledgers17 = [json.dumps(closure.load(x), sort_keys=True) for x in (r17, r18)]
# (a) every finding of the hold
told17 = said14(r17, hold17)[1]
assert told17 != line14(hold17) and told17.get('held') == HELD14, 'a hold handed on with every finding: the row is not said again with `held`: %r' % (told17,)
assert agree17(told17) == (8,) * 7 and told17['ids'] == LEFT17 + REST17, 'a hold of 8 findings: the sentence, count, ids, reasons, tiers, statements, reason: %r' % (agree17(told17),)
assert told17['reasons'] == dict(other=1, still=1, unverified=2, open=1, repair=1, dismissed=1, note=1) and told17['tiers'] == {
    'on what is delivered': 2, 'said earlier and not asked again': 2, 'open: the settlement did not run': 1, 'carried as settled: the settlement did not read it': 3}, told17
assert told17['what'] == '8 findings of the checks stay open at the end of the scene: 4 of them are stated problems that intake took in', told17['what']
# (b) the four that the notice kept, with the hold beside them: the row is of those four and says so in every number. The four that were taken
# out before told() are in no field of this row (nothing of the summary names them any more); the hold's own record and sentence do
told17 = said14(r17, kept17)[1]
assert told17 != line14(kept17) and told17.get('held') == HELD14 and agree17(told17) == (4,) * 7 and told17['ids'] == LEFT17, \
    'a hold of which the notice kept 4: %r, %r' % (agree17(told17), told17)
assert told17['reasons'] == dict(other=1, still=1, unverified=2) and told17['what'].endswith(': 3 of them are stated problems that intake took in'), told17
# (c) nothing is left: one open, three carried as settled. The reason is of those four
told18 = said14(r18, hold18)[1]
assert told18 != line14(hold18) and told18.get('held') == HELD14 and agree17(told18) == (4,) * 7 and told18['ids'] == REST17, \
    'a hold with nothing left: %r, %r' % (agree17(told18), told18)
assert told18['reasons'] == dict(open=1, repair=1, dismissed=1, note=1) and '0 stand' not in told18['why'] and told18['why'].startswith(
    '4 stand: dismissed 1, note 1, open 1, repair 1. open: the settlement did not run 1, carried as settled: the settlement did not read it 3. '
    'review:S1:late (open): %s; election:S1:lamp (repair): ' % SAID14), told18['why']
# (d) nothing is left and the notice kept no row: the scheduler's line writes no row, and told() writes none (a row that counted no finding
# beside a hold of four would read as a pass). The hold is then said by its own sentence alone
assert said14(r18, dict(hold18, left=[])) == (None, None), 'a hold of which no row reached told(): %r' % (said14(r18, dict(hold18, left=[])),)
assert [json.dumps(closure.load(x), sort_keys=True) for x in (r17, r18)] == ledgers17, 'a hold handed on writes nothing into the ledger'
# a summary that carries no hold is said as it always was, key for key (the record is written with its keys in order, so equal keys and values
# are equal bytes): no `held`, no `count`. (An empty `held`, or None, is no hold; nor is the mode alone.)
ended14 = [x for x in closure.items(r14, state='left')]
g14 = intake.grouped(ended14)
for closed in (dict(left=ended14), dict(mode='act', left=ended14, tally=None), dict(left=ended14, held=None), dict(left=ended14, held={})):
    row, told14 = said14(r14, closed)
    assert told14 == dict(what='2 findings of the checks stay open at the end of the scene: 1 of them are stated problems that intake took in', statements=2,
                          reasons=dict(still=1, other=1), tiers={'on what is delivered': 2}, ids=['qc:S1:flash_9', 'review:S1:strap'], why=g14['why']) \
        and row['why'] == g14['why'], 'a summary without a hold (%r): %r' % (sorted(closed), told14)
assert g14['why'] == ('2 stand: still 1, other 1. qc:S1:flash_9 (other): no seat settled it before the scene ended; review:S1:strap (still): it was stated on the '
                      'delivered version'), g14['why']
# ... also where such a summary names a finding that the ledger does not carry as left (settled or opened since): the sentence counts what the
# summary names and the rest is of the ledger's left items, as it always was; only a hold is read row for row
row, told14 = said14(r14, dict(left=ended14 + [dict(id='close:S1:t0', state='open', why=SAID14)]))
assert told14 == dict(what='3 findings of the checks stay open at the end of the scene: 1 of them are stated problems that intake took in', statements=2,
                      reasons=dict(still=1, other=1), tiers={'on what is delivered': 2}, ids=['qc:S1:flash_9', 'review:S1:strap'], why=g14['why']), told14
print('a hold of the settlement is handed on: the row says it, and its count, ids, reasons and tiers are of every finding the hold named; no hold, the row as it was')
# who answers in a rule's closing: the task of this run whose report the rule read, after "rule:" (a name the run's records of its tasks can be
# asked about), and the rule's own words beside it (`rule_words`). The four places that cure name the task they read: the lock of the version (above:
# lock_S1fix), the phase of the proof (above: proof_verdict at the farm; proof_data_r2 where the data phase was made again; proof_scene for the
# late report). The whole closing of a lock's rule, field for field:
assert it0['closing'] == dict(question='time_ok', asked_of=dict(version='S1fix', proof='c0' * 32), by='rule:lock_S1fix', rule_words='time_ok', author='S1fix', answer='cured',
                              evidence='s/lock_S1fix/work/out/check/check.json'), it0['closing']
# a check that does not lie in the folder of the lock of that version in this run (a version this run did not lock): no task is named, the
# closing is the rule's word alone and names the file that was read
else11 = r11 / 'taken_over/S1keep/out'
(else11 / 'check').mkdir(parents=True)
write(else11 / 'check/check.json', dict(rules=dict(dof_ok=True), rules_failed=[], blend_sha256='d1' * 32))
far11 = intake.put(r11, 'rule', 'S1', 'dof_ok', 'The rule dof_ok of the lock does not hold', kind='rule', question='dof_ok', evidence=['check.json'], rank=0, version='S1a',
                   handed=dict(to='S1fix', **{'in': 'reviews/S1.md'}))
intake.Intake(dict(ns, RUN=r11))._delivered(dict(shots=dict(S1=dict(version='S1keep', dir=str(else11)))), 'the scene')
it = item11(far11['id'])
assert it['closing'] == dict(question='dof_ok', asked_of=dict(version='S1keep', proof='d1' * 32), by='rule:dof_ok', author='S1keep', answer='cured',
                             evidence='taken_over/S1keep/out/check/check.json'), 'a check outside the folder of the version\'s lock names a task: %r' % (it['closing'],)
# ... and a folder of that name outside the run's own `s` is no task's folder either
(r11 / 'x/lock_S1keep2/work/out/check').mkdir(parents=True)
write(r11 / 'x/lock_S1keep2/work/out/check/check.json', dict(rules=dict(dof_ok=True), rules_failed=[], blend_sha256='d2' * 32))
intake.Intake(dict(ns, RUN=r11))._delivered(dict(shots=dict(S1=dict(version='S1keep2', dir=str(r11 / 'x/lock_S1keep2/work/out')))), 'the scene')
it = item11(far11['id'])
assert (it['closing']['by'], it['closing']['asked_of']['version']) == ('rule:dof_ok', 'S1keep2') and not {'rule', 'rule_words'} & set(it['closing']), it['closing']
# the guard from its other sides. Three folders that are not the folder of the task lock_<version> of this run, and a check in each of them names
# no task: the folder of ANOTHER task of this run under `s`; the folder of another lock of this run (a continued scene locks what it delivers as
# lock_<shot>dl and hands that folder with the delivered version's name); and s/lock_<version>/ of ANOTHER RUN
for tag, folder in (('S1keep3', r11 / 's/finish_S1keep3/work/out'), ('S1keep4', r11 / 's/lock_S1dl/work/out'), ('S1keep5', root / 'cured_by_another_run/s/lock_S1keep5/work/out')):
    (folder / 'check').mkdir(parents=True)
    write(folder / 'check/check.json', dict(rules=dict(dof_ok=True), rules_failed=[], blend_sha256='d3' * 32))
    intake.Intake(dict(ns, RUN=r11))._delivered(dict(shots=dict(S1=dict(version=tag, dir=str(folder)))), 'the scene')
    it = item11(far11['id'])
    assert (it['closing']['by'], it['closing']['asked_of']['version']) == ('rule:dof_ok', tag) and not {'rule', 'rule_words'} & set(it['closing']), \
        'a check in %s names the task of the lock of %s, and that folder is not the task\'s in this run: %r' % (intake._rel(r11, folder), tag, it['closing'])
# a ledger that a tree before the name `rule_words` wrote (a run that goes on under this tree): its closings by intake keep the rule's words as
# `closing.rule`. On this branch alone (the tree this test runs on when it holds no checks/closing.py) no program reads that field under either
# name, so the old field passes nothing and fails nothing: the item is what it is without it. That is NOT so on a tree joined with the closing
# standard: its checks/closing.py reads `closing.rule` (rule_credit(), asked where a lane's closing is credited to a rule), and what an old field
# passes there is that tree's to show, not this row's. What this row holds on either tree: a reading of the version that the closing was asked of
# writes nothing, and the old field stays as it was written; a closing written from here on is written whole, so the old field does not live on
# beside the new one.
r16 = root / 'before_the_name'
r16.mkdir()
old16 = intake.put(r16, 'rule', 'S1', 'dof_ok', 'The rule dof_ok of the lock does not hold', kind='rule', question='dof_ok', evidence=['check.json'], rank=0, version='S1a',
                   handed=dict(to='S1fix', **{'in': 'reviews/S1.md'}))
item16 = lambda: next(x for x in closure.items(r16) if x['id'] == old16['id'])      # noqa: E731
for tag, sha in (('S1fix', 'e1' * 32), ('S1keep6', 'e2' * 32)):
    (r16 / 's' / ('lock_' + tag) / 'work/out/check').mkdir(parents=True)
    write(r16 / 's' / ('lock_' + tag) / 'work/out/check/check.json', dict(rules=dict(dof_ok=True), rules_failed=[], blend_sha256=sha))
end16 = lambda tag: intake.Intake(dict(ns, RUN=r16))._end(dict(shots=dict(S1=dict(version=tag, dir=str(r16 / 's' / ('lock_' + tag) / 'work/out')))))      # noqa: E731
end16('S1fix')
with closure.ledger(r16) as led16:                         # as the earlier tree wrote it
    c16 = next(x for x in led16['items'] if x['id'] == old16['id'])['closing']
    c16['rule'] = c16.pop('rule_words')
was16 = item16()
assert was16['closing'] == dict(question='dof_ok', asked_of=dict(version='S1fix', proof='e1' * 32), by='rule:lock_S1fix', rule='dof_ok', author='S1fix', answer='cured',
                                evidence='s/lock_S1fix/work/out/check/check.json'), was16['closing']
end16('S1fix')
assert item16() == was16, 'the end of the scene, read again of the version an earlier closing was asked of, wrote to the item: %r' % (item16(),)
end16('S1keep6')
assert item16()['closing'] == dict(question='dof_ok', asked_of=dict(version='S1keep6', proof='e2' * 32), by='rule:lock_S1keep6', rule_words='dof_ok', author='S1keep6',
                                   answer='cured', evidence='s/lock_S1keep6/work/out/check/check.json'), \
    'a closing written over one of an earlier tree keeps a field of it: %r' % (item16()['closing'],)
print('who answers in a rule\'s closing: the task whose report was read, after "rule:", with the rule\'s words beside it; a caller that names no task writes what it wrote before')
print('one crossing, one item: six measurements of the same two things are one item with every measurement on it; while nobody has judged it, it is on the '
      'version in play; once judged it keeps its verdict until the version that goes on has it again: then it is open there and asked again, unless the '
      'file measured is the very file that was judged; the delivery\'s row says the items and the measurements; without the key an item for each version')
print('a verdict belongs to the file: the same name with another file, or with no record of the file, is open again and asked; several rows of one '
      'measurement show the largest and give all; a reading that cannot be recorded is in the delivery; a rule is cured only where it was evaluated')

# ---------------------------------------------------------------- 5f. a question is about one assembly, and about the rows it holds a picture of
# (the second verifier's cases S1a, S1b and S3, made with the ledger's own functions for a question in the order closure.close_scene and
# closure.late call them)
NO = dict(items=[dict(id='F1', verdict='no fault', note='A hair, far off screen.')])
YES = dict(items=[dict(id='F1', verdict='fault', note='The two bodies pass through each other for most of the shot.')])
quiet = lambda *a, **k: None
A1, A2 = 'a1' * 32, 'a2' * 32
oid = closure.ident('compose', 'S1', intake.crossing(crossed(1, pair=OTHER)))
at_first = {k: getattr(lib.C, k, None) for k in ('RUN', 'S', 'Q')}


def made(name, key=True, reel=()):
    """A run with one lock of S1 that has a strip (and a reel of these frames), the composition's record of the lock and the delivery that names it."""
    r = root / name
    lock = r / 's/lock_S1a/work/out'
    (lock / 'check').mkdir(parents=True)
    (lock / 'check/strip.png').write_bytes(b'strip')
    if reel:
        (lock / 'check/reel').mkdir()
        write(lock / 'check/reel.json', dict(frames=list(reel)))
        for f in reel:
            (lock / 'check/reel' / ('f%04d.jpg' % f)).write_bytes(b'frame %d' % f)
    for d in ('compose/shots/lock_S1a', 'reports', 'tasks', 'q/done'):
        (r / d).mkdir(parents=True)
    cfg = dict(closure='act', fix_min=10, compose=True, closure_triage_min=8, **(dict(intake=True) if key else {}))
    write(r / 'config.json', cfg)
    write(r / 'compose/shots/lock_S1a/S1.json', dict(version='lock_S1a', shot='S1', build='build_x', members=[]))
    write(r / 'compose/shots/delivery.json', dict(S1=dict(kit=['build_x'], compose=['lock_S1a'], session=[])))
    lib.C.RUN, lib.C.S, lib.C.Q = r, r / 's', r / 'q'
    return r, lock, cfg


brief = lambda r: [(x['state'], x.get('by'), x['version'], x.get('amount'), x.get('frames'), [(h['state'], h['by']) for h in x.get('history') or []])
                   for x in sorted(closure.items(r), key=lambda x: (x.get('amount') or 0))]
# G1. The seat before the fix stage is asked about lock_S1a (0.2 mm, frames 3 to 4) and does not answer in its time. lock_S1a is assembled again as
# another file (40 mm, frames 3 to 200). The end of the scene composes its question for what is delivered, which reads the item on the name again.
# Then the first seat's "no fault" arrives: after the scene has ended (a), or when the end is started again while its seat is asked (b). The answer
# is about the assembly that seat was shown: it is put on record as that, and it settles nothing of the 40 mm; the end's seat settles it.
for case in ('a', 'b'):
    for key in (True, False):
        r, lock, cfg = made('assembly_late_%s_%s' % (case, 'key' if key else 'off'), key)
        seats = []
        ask = lambda n, *a, **kw: seats.append(n)
        compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4))], A1)
        st = closure.triage_begin(r, cfg, 'S1', 'pre', 'S1a', lock, ask=ask, log=quiet)
        assert st['stage'] == 'asked' and 'unseen' not in st and st.get('files') == ({fid: A1} if key else None), 'the question says which assembly it is about; without the key it says what it said'
        closure.triage_step(r, cfg, 'S1', 'pre', answer=lambda n: None, finished=lambda n: False, final=True, ask=ask, log=quiet)       # its time is up
        compose_report.publish(r, 'compose', 'lock_S1a', [crossed(40.0, (3, 200))], A2)
        closure.late_answers(r, cfg, answer=lambda n: None, log=quiet)
        st2 = closure.triage_begin(r, cfg, 'S1', 'end', 'S1a', lock, ask=ask, log=quiet)
        assert sorted(st2['versions'].values()) == ['lock_S1a'] and st2.get('files') == ({fid: A2} if key else None) and seats == ['triage_S1', 'triage_S1_end'], st2
        if case == 'a':                                    # the end's seat does not answer in time either, and the scene ends
            closure.triage_step(r, cfg, 'S1', 'end', answer=lambda n: None, finished=lambda n: False, final=True, ask=ask, log=quiet)
            closure._close(r, cfg, lambda it: 'no seat settled it before the scene ended')
        closure.late_answers(r, cfg, answer=lambda n: NO if n == 'triage_S1' else None, log=quiet)
        was = brief(r)
        if case == 'a':
            closure.late_answers(r, cfg, answer=lambda n: YES if n == 'triage_S1_end' else None, log=quiet)
        else:
            closure.triage_step(r, cfg, 'S1', 'end', answer=lambda n: YES if n == 'triage_S1_end' else None, finished=lambda n: True, ask=ask, log=quiet)
        got = brief(r)
        if not key:                                        # the reference: two items, the first seat's answer on the one it was asked about
            assert [x[:4] for x in got] == [('dismissed', 'triage_S1', 'lock_S1a', 0.2), ('left', 'triage_S1_end', 'lock_S1a', 40.0)], got
            continue
        assert [x[:5] for x in was] == [('left', 'closure', 'lock_S1a', 40.0, [3, 200]) if case == 'a' else ('open', None, 'lock_S1a', 40.0, [3, 200])], \
            'the first seat\'s late "no fault" does not land on the assembly it was never shown: %r' % (was,)
        assert [x[:5] for x in got] == [('left', 'triage_S1_end', 'lock_S1a', 40.0, [3, 200])] and not any(h[0] == 'dismissed' for h in got[0][5]), \
            'ONE item, and the seat that was shown this assembly settles it: %r' % (got,)
        it = closure.items(r)[0]
        assert it['note'] == YES['items'][0]['note'] and it[intake.FILE] == A2, it
        assert it[intake.ONE]['lock_S1a']['earlier'] == [dict(assembly=A1, text=it[intake.ONE]['lock_S1a']['earlier'][0]['text'], frames=[3, 4], amount=0.2, unit='mm',
                                                              measurement=it[intake.ONE]['lock_S1a']['earlier'][0]['measurement'],
                                                              said=[dict(state='dismissed', by='triage_S1', why='A hair, far off screen.', of='another assembly of this name',
                                                                         against=A2, assembly=A1)])], 'what the first seat said is on record as said of the assembly it was asked about: both hashes'
# the hash decides, not the name and not the mark beside it: every case on one item, asked through the ledger's door for an answer (closure._settle)
r, lock, cfg = made('assembly_decides')
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4))], A1)
ask1 = dict(versions={fid: 'lock_S1a'}, files={fid: A1})
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4))], A2)                # assembled again, and the measurement says the same
it = closure.items(r)[0]
assert (it['state'], it['version'], it[intake.FILE]) == ('open', 'lock_S1a' + intake.OTHER_FILE, A2), it
assert closure._settle(r, fid, 'dismissed', 'triage_S1', 'no fault', ask1) is None          # beside the name: refused, AND on record (before: refused by the name, no record)
heard = lambda: closure.items(r)[0][intake.ONE]['lock_S1a']['earlier'][0].get('said')
one_answer = [dict(state='dismissed', by='triage_S1', why='no fault', of='another assembly of this name', against=A2, assembly=A1)]
assert heard() == one_answer, heard()
compose_report.current(r, 'S1', 'S1a', closure.open_items(r, 'S1'))                          # a question for the name is composed: the item is on the NAME again
assert closure.items(r)[0]['version'] == 'lock_S1a' == ask1['versions'][fid], 'the name of the first question agrees again: only the hash tells the two assemblies apart'
assert closure._settle(r, fid, 'dismissed', 'triage_S1', 'no fault', ask1) is None and closure.items(r)[0]['state'] == 'open' and heard() == one_answer, 'said twice is on record once'
assert closure._settle(r, fid, 'left', 'closure', 'the triage seat triage_S1 did not answer within its time', ask1) is None and heard() == one_answer, 'a seat that gave no answer has said nothing'
assert closure._settle(r, fid, 'dismissed', 'triage_S1', 'no fault', dict(versions={fid: 'lock_S1a'}, files={fid: None})) is None, 'a question with no record of its assembly settles nothing'
assert closure._settle(r, fid, 'dismissed', 'triage_S1', 'no fault', dict(versions={fid: 'lock_S1a'}, files={fid: A2[:8]})) is None, 'a hash is compared in full'
assert closure._settle(r, fid, 'dismissed', 'triage_S1', 'no fault', dict(versions={fid: 'lock_S1b'}, files={fid: A2})) is None, 'the version asked about still has to be the item\'s'
assert closure.items(r)[0]['state'] == 'open' and 'history' not in closure.items(r)[0]
assert closure.items(r)[0]['said_of_another_assembly'] == [                                 # (answers about an assembly of which the item holds no entry: kept on the item)
    dict(state='dismissed', by='triage_S1', why='no fault', of='an assembly of this name of which the question kept no hash', against=A2, assembly=None),
    dict(state='dismissed', by='triage_S1', why='no fault', of='another assembly of this name', against=A2, assembly=A2[:8])], closure.items(r)[0]['said_of_another_assembly']
assert closure._settle(r, fid, 'dismissed', 'triage_S1_end', 'no fault', dict(versions={fid: 'lock_S1a'}, files={fid: A2}))['state'] == 'dismissed', 'the seat that was asked about THIS assembly settles it'
assert closure._settle(r, 'compose:S1:none', 'dismissed', 'x', 'y', ask1) is None and closure.settle(r, fid, 'dismissed', 'triage_S1_end', 'no fault')['state'] == 'dismissed'

# G2. Three rows of one measurement about the same two things are one item. The seat is asked to judge three places: it gets the picture each row
# would get as an item of its own (without the key: three items with the reel's frames 4, 100 and 175), and the text says which picture is which row
ROWS = lambda: [crossed(0.2, (3, 4)), crossed(40.0, (150, 200)), crossed(5.0, (90, 110))]
for key in (True, False):
    r, lock, cfg = made('rows_shown_%s' % ('key' if key else 'off'), key, reel=(4, 100, 175))
    compose_report.publish(r, 'compose', 'lock_S1a', ROWS(), A1)
    todo = compose_report.current(r, 'S1', 'S1a', closure.open_items(r, 'S1'))
    pics, ids, text = closure.evidence_of(todo, lock)
    assert sorted(int(p.stem[1:]) for p, n in pics if p.parent.name == 'reel') == [4, 100, 175] and len(todo) == (1 if key else 3), (key, pics)
    assert all(w in text for w in ('depth 0.2 mm', 'depth 5 mm', 'depth 40 mm')), text
    if key:
        assert [n for p, n in pics] == ['SHOT.png', 'F1.jpg', 'F1a.jpg', 'F1b.jpg'] and [p.name for p, n in pics[1:]] == ['f0004.jpg', 'f0100.jpg', 'f0175.jpg'], pics
        assert ('[its pictures of the single rows, in this order: frame 4 of the shot for the row in frames 3 to 4; frame 100 of the shot for the row in frames 90 to 110; '
                'last, frame 175 of the shot for the row named first] (frames 150 to 200)\nF1b.jpg is frame 175 of the shot, small.') in text, text
        assert 'pictures' not in closure.items(r)[0] and '[its pictures' not in closure.items(r)[0]['text'], 'only the copy that goes to the seat is changed'
        st = closure.triage_begin(r, cfg, 'S1', 'pre', 'S1a', lock, ask=quiet, log=quiet)
        assert st['files'] == {fid: A1} and 'unseen' not in st and [n for p, n in st['pictures']] == ['SHOT.png', 'F1.jpg', 'F1a.jpg', 'F1b.jpg'], st
        assert closure.triage_step(r, cfg, 'S1', 'pre', answer=lambda n: NO, finished=lambda n: True, ask=quiet, log=quiet) and brief(r)[0][:2] == ('dismissed', 'triage_S1')
# a row the question holds no picture of is not closed by a "no fault": the item stands and names the rows. (i) the reel's file of a row is gone
r, lock, cfg = made('rows_file_gone', reel=(4, 100, 175))
compose_report.publish(r, 'compose', 'lock_S1a', ROWS(), A1)
(lock / 'check/reel/f0100.jpg').unlink()
st = closure.triage_begin(r, cfg, 'S1', 'pre', 'S1a', lock, ask=quiet, log=quiet)
assert st['unseen'] == {fid: [[90, 110]]} and [Path(p).name for p, n in st['pictures']] == ['strip.png', 'f0004.jpg', 'f0175.jpg'], st
assert closure.triage_step(r, cfg, 'S1', 'pre', answer=lambda n: NO, finished=lambda n: True, ask=quiet, log=quiet)
it = closure.items(r)[0]
assert (it['state'], it['by'], it['open_reason']['class'], it['rows_unseen']) == ('left', 'triage_S1', 'unexamined', [[90, 110]]), it
assert it['why'] == ('triage_S1 took it for no fault (A hair, far off screen.), and its question held no picture of 1 of the 3 rows of this measurement (frames 90 to 110): '
                     'those rows are not judged by that answer') and it['open_reason']['detail'] == it['why'], it['why']
# (ii) what the seat calls a fault, or cannot tell, is what it is with every row shown: only a "no fault" is held back
for answer, state in (('fault', 'note'), ('cannot tell', 'left')):
    r, lock, cfg = made('rows_file_gone_' + answer.split()[0], reel=(4, 100, 175))
    compose_report.publish(r, 'compose', 'lock_S1a', ROWS(), A1)
    (lock / 'check/reel/f0100.jpg').unlink()
    closure.triage_begin(r, cfg, 'S1', 'pre', 'S1a', lock, ask=quiet, log=quiet)
    closure.triage_step(r, cfg, 'S1', 'pre', answer=lambda n: dict(items=[dict(id='F1', verdict=answer, note='What the seat wrote.')]), finished=lambda n: True, ask=quiet, log=quiet)
    it = closure.items(r)[0]
    assert it['state'] == state and it['by'] == 'triage_S1' and 'rows_unseen' not in it and 'open_reason' not in it, it
# (iii) the question's limit of pictures: fourteen rows, twelve pictures; the two rows without one are named (the row shown first is one of them)
many = [10 * n for n in range(1, 15)]
r, lock, cfg = made('rows_limit', reel=many)
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(40.0 if f == 70 else 0.2, (f, f)) for f in many], A1)
st = closure.triage_begin(r, cfg, 'S1', 'pre', 'S1a', lock, ask=quiet, log=quiet)
assert len(st['pictures']) == 1 + closure.MAX_PICTURES and st['unseen'] == {fid: [[70, 70], [140, 140]]}, (st['pictures'], st.get('unseen'))
closure.triage_step(r, cfg, 'S1', 'pre', answer=lambda n: NO, finished=lambda n: True, ask=quiet, log=quiet)
it = closure.items(r)[0]
assert it['state'] == 'left' and 'no picture of 2 of the 14 rows of this measurement (frame 70, frame 140)' in it['why'], it['why']
# (iv) a lock that kept no reel (a short take): the pictures of the shot are its strip and its middle frame for every finding, with the key and
# without, and a row is shown as an item of its own would be: nothing is unseen, and the answer settles the item. A closing of that kind says so
# in words on the item, so that a reader can count such closings apart; an item of one row says nothing (it is what the reference does)
SAYS = 'closed on the strip and the middle frame; the lock kept no reel; no row had a picture of its own'
for answer, state in (('no fault', 'dismissed'), ('fault', 'note'), ('cannot tell', 'left')):
    r, lock, cfg = made('rows_no_reel_' + answer.split()[0])
    (lock / 'check/mid_small.jpg').write_bytes(b'mid')
    compose_report.publish(r, 'compose', 'lock_S1a', ROWS() + [crossed(0.4, (3, 4), pair=OTHER)], A1)
    st = closure.triage_begin(r, cfg, 'S1', 'pre', 'S1a', lock, ask=quiet, log=quiet)
    assert 'unseen' not in st and st['no_reel'] == {fid: 'the strip and the middle frame'} and [n for p, n in st['pictures']] == ['SHOT.png', 'MID.jpg'] and '[its pictures' not in st['prompt'], st
    closure.triage_step(r, cfg, 'S1', 'pre', answer=lambda n: dict(items=[dict(id=k, verdict=answer, note='What the seat wrote.') for k in st['ids']]), finished=lambda n: True, ask=quiet, log=quiet)
    got = {x['id']: x for x in closure.items(r)}
    assert [got[x]['state'] for x in (fid, oid)] == [state, state] and got[fid].get('closed_on') == (SAYS if state == 'dismissed' else None) and 'closed_on' not in got[oid], got
r, lock, cfg = made('rows_no_reel_strip')                  # (a lock that has the strip alone: the words name what the question held)
compose_report.publish(r, 'compose', 'lock_S1a', ROWS(), A1)
closure.triage_begin(r, cfg, 'S1', 'pre', 'S1a', lock, ask=quiet, log=quiet)
closure.triage_step(r, cfg, 'S1', 'pre', answer=lambda n: NO, finished=lambda n: True, ask=quiet, log=quiet)
assert closure.items(r)[0]['closed_on'] == 'closed on the strip; the lock kept no reel; no row had a picture of its own' and brief(r)[0][:2] == ('dismissed', 'triage_S1')

# Judged on another assembly, and no question follows. Two crossings are taken for no fault by a seat; the name is assembled again; one measures
# the same there, the other more; the scene ends and nobody is asked. Both are left by the last sweep. The first is no finding that nobody
# dismissed: it stands with a reason of its own that says who judged which assembly and which one is there now, it is one item, and the delivery
# counts it apart. The second is a finding nobody judged: the sweep's reason stands.
r, lock, cfg = made('assembly_not_asked')
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4)), crossed(0.4, (3, 4), pair=OTHER)], A1)
closure.triage_begin(r, cfg, 'S1', 'pre', 'S1a', lock, ask=quiet, log=quiet)
closure.triage_step(r, cfg, 'S1', 'pre', answer=lambda n: dict(items=[dict(id=k, verdict='no fault', note='Not seen.') for k in ('F1', 'F2')]), finished=lambda n: True, ask=quiet, log=quiet)
assert sorted(x['state'] for x in closure.items(r)) == ['dismissed', 'dismissed']
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4)), crossed(40.0, (3, 200), pair=OTHER)], A2)
closed = closure._close(r, cfg, lambda it: 'no seat settled it before the scene ended')
assert sorted((x['state'], x['by'], x['version']) for x in closure.items(r)) == [('left', 'closure', 'lock_S1a' + intake.OTHER_FILE)] * 2
i9 = intake.Intake(dict(ns, RUN=r, CFG=cfg))
row = i9.told(closed)
got = {x['id']: x for x in closure.items(r)}
same, more = got[fid], got[oid]
assert (same['state'], same['by'], same['open_reason']['class'], same['version']) == ('left', 'intake', intake.ANOTHER, 'lock_S1a' + intake.OTHER_FILE), same
assert same['why'] == ('taken for no fault by triage_S1 on another assembly of the name lock_S1a (a1a1a1a1a1a1; the assembly that is there now: a2a2a2a2a2a2), with the same '
                       'measurement; the name was assembled again and this assembly was put to no seat. Only the file is known to be another one'), same['why']
assert same['judged'] == dict(state='dismissed', by='triage_S1', why='Not seen.', of='another assembly of this name', against=A2, assembly=A1), same['judged']
assert [(h['state'], h['by'], h['version']) for h in same['history']] == [('dismissed', 'triage_S1', 'lock_S1a'), ('left', 'closure', 'lock_S1a' + intake.OTHER_FILE)]
assert (more['state'], more['by'], more['why'], more.get('open_reason')) == ('left', 'closure', 'no seat settled it before the scene ended', None), more
assert row['count'] == 2 and row['reasons'] == {intake.ANOTHER: 1, 'other': 1} and row['one'] == dict(items=2, measurements=2), row
assert ('1 of them (another_assembly) are no findings that nobody dismissed: a seat judged each (no fault, or the plan accounts for it) on another assembly of its name, '
        'the name was assembled again with the same measurement, and the assembly that is there now was put to no seat') in row['why'], row['why']
told9 = deliver.read(r / 'film')['lacks']['closure']
assert told9['reasons'] == {intake.ANOTHER: 1, 'other': 1} and told9['why'] == row['why'] and told9['what'].startswith('2 findings of the checks stay open'), told9
before = json.dumps(closure.load(r)['items'], sort_keys=True)
assert i9.told(closed)['why'] == row['why'] and json.dumps(closure.load(r)['items'], sort_keys=True) == before, 'the end made again: counted once, nothing written twice'
# the name was assembled twice since the verdict and one of those assemblies measured it otherwise: nobody judged that, and the sweep's reason stands
r, lock, cfg = made('assembly_not_asked_twice')
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4))], A1)
closure.settle(r, fid, 'dismissed', 'triage_S1', 'Not seen.')
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4)), crossed(0.4, (3, 4), pair=OTHER)], A1)      # (the second one: nobody ever judged it)
for depth, sha in ((40.0, A2), (0.2, 'a3' * 32), (0.2, 'a4' * 32)):
    compose_report.publish(r, 'compose', 'lock_S1a', [crossed(depth, (3, 4)), crossed(0.4, (3, 4), pair=OTHER)], sha)
assert [(e['assembly'][:2], e['amount']) for e in closure.items(r)[0][intake.ONE]['lock_S1a']['earlier']] == [('a1', 0.2), ('a2', 40.0), ('a3', 0.2)]
closed = closure._close(r, cfg, lambda it: 'no seat settled it before the scene ended')
assert intake.Intake(dict(ns, RUN=r, CFG=cfg))._other_assembly() == [] and [(x['by'], x['why']) for x in closure.items(r)] == [('closure', 'no seat settled it before the scene ended')] * 2
# the end's seat WAS asked about the assembly that is there now and did not answer in its time: that is the reason that stands (the item is on the
# name, it was put to a seat), and the seat's late answer still settles it
r, lock, cfg = made('assembly_asked_no_answer')
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4))], A1)
closure.settle(r, fid, 'dismissed', 'triage_S1', 'Not seen.')
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4))], A2)
closure.triage_begin(r, cfg, 'S1', 'end', 'S1a', lock, ask=quiet, log=quiet)
closure.triage_step(r, cfg, 'S1', 'end', answer=lambda n: None, finished=lambda n: False, final=True, ask=quiet, log=quiet)
closed = closure._close(r, cfg, lambda it: 'no seat settled it before the scene ended')
row = intake.Intake(dict(ns, RUN=r, CFG=cfg)).told(closed)
it = closure.items(r)[0]
assert (it['state'], it['by'], it['version'], it['why']) == ('left', 'closure', 'lock_S1a', 'the triage seat triage_S1_end did not answer within its time (closure_triage_min)'), it
assert row['reasons'] == {'other': 1} and intake.ANOTHER not in row['why'], row
closure.late_answers(r, cfg, answer=lambda n: NO if n == 'triage_S1_end' else None, log=quiet)
assert brief(r) == [('dismissed', 'triage_S1_end', 'lock_S1a', 0.2, [3, 4], [('dismissed', 'triage_S1'), ('left', 'closure')])], brief(r)
# without the key the end says what it said: no reading, no reason of this class
r, lock, cfg = made('assembly_not_asked_off', False)
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4))], A1)
closure.settle(r, closure.items(r)[0]['id'], 'dismissed', 'triage_S1', 'Not seen.')
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4))], A2)
before = json.dumps(closure.load(r), sort_keys=True)
assert intake.Intake(dict(ns, RUN=r, CFG=cfg)).told(dict(left=[])) is None and json.dumps(closure.load(r), sort_keys=True) == before and len(closure.items(r)) == 1
assert closure.items(r)[0]['state'] == 'dismissed', 'the reference: the same measurement under the same name is the same item, and it stays dismissed'

# G3. What a reader sees of an item a seat took for no fault OR a reader explained by the plan, where go_on() was not made and the version in play
# was measured on another file: a finding nobody has judged there (placed()). On the very file that was judged the verdict is read as it is.
for sha, judged in (('dd' * 32, False), ('cc' * 32, True)):
    r = root / ('placed_%s' % ('same_file' if judged else 'other_file'))
    for tag in ('lock_S1a', 'lock_S1fix'):
        (r / 'compose/shots' / tag).mkdir(parents=True)
        write(r / 'compose/shots' / tag / 'S1.json', dict(build='build_x', members=[]))
    write(r / 'config.json', dict(intake=True))
    compose_report.publish(r, 'compose', 'lock_S1a', [crossed(1.2), crossed(0.4, pair=OTHER)], 'cc' * 32)
    closure.settle(r, fid, 'dismissed', 'triage_S1', 'a hair')
    closure.settle(r, oid, 'explained', 'reader', 'the plan says they touch')
    compose_report.publish(r, 'compose', 'lock_S1fix', [crossed(1.2), crossed(0.4, pair=OTHER)], sha)
    for x, state, by in ((fid, 'dismissed', 'triage_S1'), (oid, 'explained', 'reader')):
        it = next(i for i in closure.items(r) if i['id'] == x)
        assert (it['state'], it['version']) == (state, 'lock_S1a'), it
        read = intake.placed(r, it, ['lock_S1fix'])
        assert (read['state'], read['by'], read['why'], read['version'], read.get('judged_on'), read[intake.FILE]) == (
            (state, by, it['why'], 'lock_S1fix', None, sha) if judged else ('open', None, None, 'lock_S1fix', 'lock_S1a', sha)), (state, read)
    seen = compose_report.current(r, 'S1', 'S1fix', closure.items(r, 'S1'))
    assert sorted((x['id'], x['state'], x['version']) for x in seen) == sorted((x, s if judged else 'open', 'lock_S1fix') for x, s in ((fid, 'dismissed'), (oid, 'explained'))), seen
    assert sorted(x['state'] for x in closure.items(r)) == ['dismissed', 'explained'], 'a reading: the ledger is not written'

# ---------------------------------------------------------------- 5g. a question is about one measurement of one assembly; a finding no picture showed
# (the second verifier's cases S6a, S6b, S7 to S11, made with the ledger's own functions for a question)
# G4. The SAME file is measured again while a question about it is unanswered, and the measurement says something else (0.2 mm in frames 3 to 4
# became 40 mm in frames 3 to 200). The hash of the first question and of the end's question is the same. The first seat's "no fault" is an answer
# about what it was shown: it does not land on the 40 mm; it is on record as said of another measurement of this file, with what the question showed
# and what the item says now; the item is ONE item and the delivery counts it once; the end's seat settles it.
says = lambda it: {k: it.get(k) for k in intake.SAYS}
# NO NEW QUESTION LACKS THE RECORD. Every question the rows below put (the tree's own triage_begin, also where the scene's end calls it) says, with
# the key, for each finding it names an assembly of, what the measurement said of it (the five things), in the state it returns and in the file
# it wrote; without the key it says neither. A question that was there before the call is not a new one and is not looked at.
put_question, put = closure.triage_begin, dict(key=0, off=0)


def put_and_checked(run_, cfg_, sid, phase, *a, **kw):
    f = closure.state_file(run_, sid, phase)
    new_one = not f.exists()
    st = put_question(run_, cfg_, sid, phase, *a, **kw)
    for q in (st, lib.read_json(f)) if new_one and st.get('ids') else ():
        if cfg_.get('intake') is True:
            assert set(q['measured']) == set(q['files']) and all(isinstance(v, dict) and set(v) == set(intake.SAYS) for v in q['measured'].values()), \
                'a question put with the key holds no record of what a measurement said: %s' % (q,)
        else:
            assert 'measured' not in q and 'files' not in q, q
    put['key' if cfg_.get('intake') is True else 'off'] += 1 if new_one and st.get('ids') else 0
    return st


closure.triage_begin = put_and_checked
for case in ('a', 'b'):
    for key in (True, False):
        r, lock, cfg = made('measured_again_%s_%s' % (case, 'key' if key else 'off'), key)
        seats = []
        ask = lambda n, *a, **kw: seats.append(n)
        compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4))], A1)
        shown1 = says(closure.items(r)[0])
        st = closure.triage_begin(r, cfg, 'S1', 'pre', 'S1a', lock, ask=ask, log=quiet)
        assert st.get('measured') == ({fid: shown1} if key else None) and (shown1['frames'], shown1['amount'], shown1['unit'], shown1['rows']) == ([3, 4], 0.2, 'mm', None), st
        closure.triage_step(r, cfg, 'S1', 'pre', answer=lambda n: None, finished=lambda n: False, final=True, ask=ask, log=quiet)       # its time is up
        compose_report.publish(r, 'compose', 'lock_S1a', [crossed(40.0, (3, 200))], A1)             # the SAME file, measured again: it says something else
        closure.late_answers(r, cfg, answer=lambda n: None, log=quiet)
        st2 = closure.triage_begin(r, cfg, 'S1', 'end', 'S1a', lock, ask=ask, log=quiet)
        assert st2.get('files') == ({fid: A1} if key else None) and seats == ['triage_S1', 'triage_S1_end'], 'the end\'s question says the same hash: %r' % (st2,)
        closed = None
        if case == 'a':                                    # the end's seat does not answer in time either, and the scene ends
            closure.triage_step(r, cfg, 'S1', 'end', answer=lambda n: None, finished=lambda n: False, final=True, ask=ask, log=quiet)
            closed = closure._close(r, cfg, lambda it: 'no seat settled it before the scene ended')
        closure.late_answers(r, cfg, answer=lambda n: NO if n == 'triage_S1' else None, log=quiet)
        was = brief(r)
        if key and case == 'a':                            # the delivery's count after the refusal: the item is there once, not twice and not dropped
            row = intake.Intake(dict(ns, RUN=r, CFG=cfg)).told(closed)
            assert row['count'] == 1 and row['ids'] == [fid] and row['one'] == dict(items=1, measurements=1) and len(closure.items(r)) == 1, row
            assert deliver.read(r / 'film')['lacks']['closure']['what'].startswith('1 findings of the checks stay open'), deliver.read(r / 'film')['lacks']['closure']
        if case == 'a':
            closure.late_answers(r, cfg, answer=lambda n: YES if n == 'triage_S1_end' else None, log=quiet)
        else:
            closure.triage_step(r, cfg, 'S1', 'end', answer=lambda n: YES if n == 'triage_S1_end' else None, finished=lambda n: True, ask=ask, log=quiet)
        got = brief(r)
        if not key:                                        # the reference: two items, the first seat's answer on the one it was asked about
            assert [x[:4] for x in got] == [('dismissed', 'triage_S1', 'lock_S1a', 0.2), ('left', 'triage_S1_end', 'lock_S1a', 40.0)], got
            continue
        assert [x[:5] for x in was] == [('left', 'closure', 'lock_S1a', 40.0, [3, 200]) if case == 'a' else ('open', None, 'lock_S1a', 40.0, [3, 200])], \
            'the first seat\'s late "no fault" does not land on a measurement it was never shown: %r' % (was,)
        assert [x[:5] for x in got] == [('left', 'triage_S1_end', 'lock_S1a', 40.0, [3, 200])] and not any(h[0] == 'dismissed' for h in got[0][5]), \
            'ONE item, and the seat that was shown this measurement settles it: %r' % (got,)
        it = closure.items(r)[0]
        heard = it[intake.ONE]['lock_S1a']['earlier'][0]['said']
        assert it['note'] == YES['items'][0]['note'] and it[intake.FILE] == A1 and 'said_of_another_assembly' not in it, it
        assert heard == [dict(state='dismissed', by='triage_S1', why='A hair, far off screen.', of='another measurement of this file', against=A1, assembly=A1,
                              asked=shown1, now=says(it))] and says(it) != shown1 and (heard[0]['now']['frames'], heard[0]['now']['amount']) == ([3, 200], 40.0), \
            'what the first seat said is on record as said of the measurement it was shown: both sets of what the measurement says (%r)' % (heard,)
        row = intake.Intake(dict(ns, RUN=r, CFG=cfg)).row(closed) if case == 'a' else None
        assert case == 'b' or (row['count'] == 1 and row['ids'] == [fid]), 'after the end seat\'s answer the item is still counted once: %r' % (row,)
# the SAME measurement still takes its answer as it did: (a) the file is measured again while the question is unanswered and says the same;
# (b) the seat's time is up, the file is measured again and says the same, the scene ends, and the seat answers late
r, lock, cfg = made('measured_same_again')
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4))], A1)
st = closure.triage_begin(r, cfg, 'S1', 'pre', 'S1a', lock, ask=quiet, log=quiet)
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4))], A1)
assert closure.triage_step(r, cfg, 'S1', 'pre', answer=lambda n: NO, finished=lambda n: True, ask=quiet, log=quiet) and brief(r) == [('dismissed', 'triage_S1', 'lock_S1a', 0.2, [3, 4], [])], brief(r)
r, lock, cfg = made('measured_same_late')
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4))], A1)
closure.triage_begin(r, cfg, 'S1', 'pre', 'S1a', lock, ask=quiet, log=quiet)
closure.triage_step(r, cfg, 'S1', 'pre', answer=lambda n: None, finished=lambda n: False, final=True, ask=quiet, log=quiet)
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4))], A1)
assert closure.triage_begin(r, cfg, 'S1', 'end', 'S1a', lock, ask=quiet, log=quiet)['ids'] == {}, 'nothing is open: the end asks nobody about it'
closure._close(r, cfg, lambda it: 'no seat settled it before the scene ended')
closure.late_answers(r, cfg, answer=lambda n: NO if n == 'triage_S1' else None, log=quiet)
assert brief(r) == [('dismissed', 'triage_S1', 'lock_S1a', 0.2, [3, 4], [('left', 'closure')])] and 'said' not in json.dumps(closure.items(r)[0][intake.ONE]), brief(r)
# each of the five things a measurement says decides alone, at the ledger's door; a question that kept no record of them (one put before this
# record existed) is compared by the hash alone, and the item says that it was
r, lock, cfg = made('measured_fields')
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4))], A1)
shown = says(closure.items(r)[0])
door = lambda m: closure._settle(r, fid, 'dismissed', 'triage_S1', 'no fault', dict(versions={fid: 'lock_S1a'}, files={fid: A1}, **({'measured': {fid: m}} if m is not None else {})))
refused = []
for k, other in (('text', 'another text'), ('frames', [3, 5]), ('amount', 0.3), ('unit', 'cm'), ('rows', 2)):
    assert door(dict(shown, **{k: other})) is None and closure.items(r)[0]['state'] == 'open', 'a question that showed another %s landed' % k
    refused.append(dict(state='dismissed', by='triage_S1', why='no fault', of=intake.MEASURED_AGAIN, against=A1, assembly=A1, asked=dict(shown, **{k: other}), now=shown))
assert closure.items(r)[0]['said_of_another_assembly'] == refused, 'each refusal is on record, once (no entry of an earlier measurement: on the item)'
assert door(dict(shown, text='another text')) is None and closure.items(r)[0]['said_of_another_assembly'] == refused, 'said twice is on record once'
assert closure._settle(r, fid, 'dismissed', 'triage_S1', 'no fault', dict(versions={fid: 'lock_S1a'}, files={fid: A2}, measured={fid: shown})) is None \
    and closure.items(r)[0]['said_of_another_assembly'][-1] == dict(state='dismissed', by='triage_S1', why='no fault', of='another assembly of this name', against=A1, assembly=A2), \
    'another file is said as another file, whatever its measurement says'
landed = door(shown)
assert landed['state'] == 'dismissed' and 'compared_by' not in landed, 'the question that showed what the item says lands'
r, lock, cfg = made('measured_text_alone')                # ... and on the way of a real question: only the words of the measurement change
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4))], A1)
shown = says(closure.items(r)[0])
closure.triage_begin(r, cfg, 'S1', 'pre', 'S1a', lock, ask=quiet, log=quiet)
closure.triage_step(r, cfg, 'S1', 'pre', answer=lambda n: None, finished=lambda n: False, final=True, ask=quiet, log=quiet)
compose_report.publish(r, 'compose', 'lock_S1a', [dict(crossed(0.2, (3, 4)), text=crossed(0.2, (3, 4))['text'] + ', through the lid')], A1)
closure.late_answers(r, cfg, answer=lambda n: NO if n == 'triage_S1' else None, log=quiet)
it = closure.items(r)[0]
heard = it[intake.ONE]['lock_S1a']['earlier'][0]['said']
assert (it['state'], it['by']) == ('open', None) and [x['of'] for x in heard] == [intake.MEASURED_AGAIN] and heard[0]['asked'] == shown, (brief(r), heard)
assert {k for k in intake.SAYS if heard[0]['asked'][k] != heard[0]['now'][k]} == {'text'}, 'only the text differs, and that is enough: %r' % (heard,)
r, lock, cfg = made('measured_thrice')                    # the same file measured three times; the question was about what the second said
for depth, frames in ((0.2, (3, 4)), (5.0, (3, 50))):
    compose_report.publish(r, 'compose', 'lock_S1a', [crossed(depth, frames)], A1)
compose_report.current(r, 'S1', 'S1a', closure.open_items(r, 'S1'))                          # a question for the name: the item is on the name, as measured the second time
second = says(closure.items(r)[0])
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(40.0, (3, 200))], A1)
compose_report.current(r, 'S1', 'S1a', closure.open_items(r, 'S1'))
assert door(second) is None and second['amount'] == 5.0 and closure.items(r)[0]['amount'] == 40.0
kept = closure.items(r)[0][intake.ONE]['lock_S1a']['earlier']
assert [(e['amount'], [x['of'] for x in e.get('said') or []]) for e in kept] == [(0.2, []), (5.0, [intake.MEASURED_AGAIN])] and 'said_of_another_assembly' not in closure.items(r)[0], kept
r, lock, cfg = made('measured_no_record')
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4))], A1)
timed_out = closure._settle(r, fid, 'left', 'closure', 'the triage seat triage_S1 did not answer within its time', dict(versions={fid: 'lock_S1a'}, files={fid: A1}))
assert timed_out['state'] == 'left' and 'compared_by' not in timed_out, 'a seat that gave no answer compared nothing'
landed = door(None)
assert landed['state'] == 'dismissed' and landed['compared_by'] == 'the hash of the file alone: the question kept no record of what its measurement said', landed
# what a measurement said is compared as a STATEMENT, not as Python objects: a tuple where the record has a list, 1 where it has 1.0 and a number
# that is no number on both sides (after the ledger's own way of writing, JSON) are the same statement and the answer lands; another amount,
# other frames or another text are another statement and it does not
r, lock, cfg = made('measured_forms')
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(1.0, (3, 4))], A1)
item = closure.items(r)[0]
loop = []
loop.append(loop)
for name, other, lands in (('as it is', {}, True), ('a tuple for a list', dict(frames=tuple(item['frames'])), True), ('1 for 1.0', dict(amount=1), True),
                           ('another amount', dict(amount=1.5), False), ('other frames', dict(frames=[3, 5]), False), ('another text', dict(text='x'), False),
                           # both forms at once are NOT read as the same statement: the answer is refused. The strict side, kept as it is on purpose: it
                           # cannot come from the ledger's own writing (JSON makes every tuple a list and keeps 1 and 1.0 apart)
                           ('a tuple for a list and 1 for 1.0 at once', dict(frames=tuple(item['frames']), amount=1), False),
                           # what cannot be written the ledger's way is not the same statement: refused (not reached from files, which hold only
                           # what JSON holds)
                           ('what JSON cannot write (a set)', dict(amount={1.0}), False), ('what JSON cannot write (it holds itself)', dict(frames=loop), False)):
    answer_ = dict(state='dismissed', by='triage_S1', why='What the seat wrote.')
    assert item['amount'] == 1.0 and type(item['frames']) is list and intake.answered(json.loads(json.dumps(item)), fid, dict(files={fid: A1}, measured={fid: dict(says(item), **other)}),
                                                                                    answer_) is lands, 'what the measurement said, %s: %s' % (name, 'refused' if lands else 'landed')
not_a_number = json.loads(json.dumps(dict(item, amount=float('nan'))))
assert not_a_number['amount'] != not_a_number['amount'] and intake.answered(json.loads(json.dumps(not_a_number)), fid, dict(files={fid: A1}, measured={fid: says(not_a_number)}),
                                                                            dict(state='dismissed', by='triage_S1', why='w')) is True, 'no number on both sides is read as two statements'
# the state of a question that is never written and read back (no seat is asked: no minutes): compared as it is in memory, and the items are left
# with the reason, each on the measurement the question holds
r, lock, cfg = made('measured_no_seat')
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4)), crossed(3.0, (20, 30), pair=['CC_thing_00', 'AA_thing_00'])], A1)
st = closure.triage_begin(r, dict(cfg, closure_triage_min=0), 'S1', 'pre', 'S1a', lock, ask=quiet, log=quiet)
assert st['stage'] == 'done' and len(st['measured']) == 2 and [(x['state'], x['by'], x['why']) for x in closure.items(r)] == [('left', 'closure', 'closure_triage_min is 0: no triage seat was asked')] * 2, closure.items(r)

# G5. An item that the rows of another item crowd out of the question's pictures was not seen by the seat: a "no fault" does not close it. An item of
# thirteen rows and an item of one row of another pair, in a lock with a reel; the question holds twelve pictures of single findings. With the
# key, in both orders of the two items; without it the reference (fourteen findings, twelve pictures, every "no fault" lands).
many = [10 * n for n in range(1, 14)]
pairs = [[a + '_thing_00', 'AA_thing_00'] for a in ('CC', 'DD', 'EE', 'FF', 'GG', 'HH')]
of = lambda pr: closure.ident('compose', 'S1', intake.crossing(crossed(1, pair=pr)))
after, before = next(pr for pr in pairs if of(pr) > fid), next(pr for pr in pairs if of(pr) < fid)
for name, pr, key in (('crowded', after, True), ('first', before, True), ('crowded_off', after, False)):
    r, lock, cfg = made('pictures_' + name, key, reel=many + [200])
    compose_report.publish(r, 'compose', 'lock_S1a', [crossed(40.0 if f == 70 else 0.2, (f, f)) for f in many] + [crossed(3.0, (200, 200), pair=pr)], A1)
    st = closure.triage_begin(r, cfg, 'S1', 'pre', 'S1a', lock, ask=quiet, log=quiet)
    own = [Path(p).name for p, n in st['pictures'] if Path(p).parent.name == 'reel']
    closure.triage_step(r, cfg, 'S1', 'pre', answer=lambda n: dict(items=[dict(id=k, verdict='no fault', note='Not seen.') for k in st['ids']]), finished=lambda n: True,
                        ask=quiet, log=quiet)
    got = {x['id']: x for x in closure.items(r)}
    if not key:
        assert len(st['ids']) == 14 and len(own) == closure.MAX_PICTURES and 'unseen' not in st and sorted({x['state'] for x in got.values()}) == ['dismissed'], (st['ids'], own)
        continue
    big, small = got[fid], got[of(pr)]
    assert len(st['ids']) == 2 and len(own) == closure.MAX_PICTURES and big['state'] == 'left' and big['open_reason']['class'] == 'unexamined', (st['ids'], own, big)
    if name == 'crowded':                                  # the thirteen rows take all twelve pictures: the other item has none, and is not closed
        assert 'f0200.jpg' not in own and st['unseen'] == {fid: [[70, 70]], of(pr): [[200, 200]]}, (own, st['unseen'])
        assert (small['state'], small['by'], small['open_reason']['class'], small['rows_unseen']) == ('left', 'triage_S1', 'unexamined', [[200, 200]]), small
        assert small['why'] == ('triage_S1 took it for no fault (Not seen.), and its question held no picture of its own of this finding (frame 200): it is not judged by '
                                'that answer') and small['open_reason']['detail'] == small['why'], small['why']
    else:                                                  # the item of one row comes first and has its picture: its "no fault" lands as it did
        assert 'f0200.jpg' in own and st['unseen'] == {fid: [[70, 70], [130, 130]]} and (small['state'], small['by']) == ('dismissed', 'triage_S1') and 'rows_unseen' not in small, (own, st['unseen'], small)
    # what a person reads in the delivery's count: the items no picture showed are a line of their own, beside the reasons
    row = intake.Intake(dict(ns, RUN=r, CFG=cfg)).told(closure._close(r, cfg, lambda it: 'no seat settled it before the scene ended'))
    line = row['why'].partition('. unexamined: ')[2].partition(' (a "no fault"')[0]
    told_as = deliver.read(r / 'film')['lacks']['closure']
    if name == 'crowded':
        assert row['count'] == 2 and row['reasons'] == dict(unexamined=2) and row['unseen'] == told_as['unseen'] == dict(items=2, no_picture=1), row
        assert line == '1 items were in a question without a picture of their own and 1 items hold rows (1) their question had no picture of', row['why']
    else:
        assert row['count'] == 1 and row['unseen'] == told_as['unseen'] == dict(items=1, no_picture=0) and line == '1 items hold rows (2) their question had no picture of', row
    assert told_as['what'].startswith('%d findings of the checks stay open' % row['count']) and '. unexamined: ' + line in told_as['why'], told_as
# only a "no fault" is held back: what the seat calls a fault or cannot tell is what it is with a picture
for answer, state in (('fault', 'note'), ('cannot tell', 'left')):
    r, lock, cfg = made('pictures_crowded_' + answer.split()[0], reel=many + [200])
    compose_report.publish(r, 'compose', 'lock_S1a', [crossed(40.0 if f == 70 else 0.2, (f, f)) for f in many] + [crossed(3.0, (200, 200), pair=after)], A1)
    st = closure.triage_begin(r, cfg, 'S1', 'pre', 'S1a', lock, ask=quiet, log=quiet)
    closure.triage_step(r, cfg, 'S1', 'pre', answer=lambda n: dict(items=[dict(id=k, verdict=answer, note='What the seat wrote.') for k in st['ids']]), finished=lambda n: True, ask=quiet, log=quiet)
    small = next(x for x in closure.items(r) if x['id'] == of(after))
    assert small['state'] == state and small['by'] == 'triage_S1' and 'rows_unseen' not in small and 'open_reason' not in small, small
    if state == 'left':                                    # what a seat looked at and left is not in that line; nor is an item nobody read for another reason
        row = intake.Intake(dict(ns, RUN=r, CFG=cfg)).told(closure._close(r, cfg, lambda it: 'no seat settled it before the scene ended'))
        assert row['count'] == 2 and row.get('unseen') is None and 'unexamined' not in row['why'] and 'unseen' not in deliver.read(r / 'film')['lacks']['closure'], row
        walk = dict(id='walk:S1:beam_pop', state='left', why='no stage reads the walk', intake=True, open_reason={'class': 'unexamined'})
        both = intake.grouped(closure.items(r, state='left') + [walk])
        assert both['reasons'] == dict(other=2, unexamined=1) and both['unseen'] is None and '. unexamined: ' not in both['why'], both
        stale = dict(id='compose:S1:x', state='left', why='the bound of the stage', rows_unseen=[[1, 2]], open_reason={'class': 'bounds'})
        assert intake.grouped([stale])['unseen'] is None, 'an item that stands for another reason now is said in the line of the items no picture showed'
# a lock that kept no reel: an item of one row has no picture of its own with the key or without, and is judged on the strip as the reference judges it
r, lock, cfg = made('pictures_no_reel')
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4)), crossed(3.0, (200, 200), pair=after)], A1)
st = closure.triage_begin(r, cfg, 'S1', 'pre', 'S1a', lock, ask=quiet, log=quiet)
closure.triage_step(r, cfg, 'S1', 'pre', answer=lambda n: dict(items=[dict(id=k, verdict='no fault', note='Not seen.') for k in st['ids']]), finished=lambda n: True, ask=quiet, log=quiet)
assert 'unseen' not in st and 'no_reel' not in st and sorted(x['state'] for x in closure.items(r)) == ['dismissed', 'dismissed'], st

# The three kinds, told by the BYTES of the pictures and counted apart. An item of twelve rows takes the twelve pictures: every row has one of its
# own. An item of one row of another pair in frame 30 comes after the limit: the picture of its frames is in the question as a picture of the first
# item (the very file), so the seat held it, under another finding's name; its closing says so. An item of one row in frame 200 has no picture in
# the question at all: unexamined. Without the key: fourteen findings, twelve pictures, every "no fault" lands and nothing is said.
twelve = [10 * n for n in range(1, 13)]
later = [pr for pr in pairs if of(pr) > fid]
assert len(later) >= 2, later
b_id, c_id = of(later[0]), of(later[1])
no_fault = lambda st: (lambda n: dict(items=[dict(id=k, verdict='no fault', note='Not seen.') for k in st['ids']]))  # noqa: E731
UNSENT, IN_IT = 'picture(s) of this finding could not be sent with this question', "A picture of this finding's frames is in this question as"
OWN, LENT = 'closed on a picture of its own in the question (%s)', ("closed on a picture of its frames that the question held under another finding's name "
                                                                    '(%s; the same file, by its bytes); none was sent as its own')
for key in (True, False):
    r, lock, cfg = made('kinds_bytes_' + ('key' if key else 'off'), key, reel=twelve + [200])
    compose_report.publish(r, 'compose', 'lock_S1a', [crossed(40.0 if f == 70 else 0.2, (f, f)) for f in twelve]
                           + [crossed(3.0, (30, 30), pair=later[0]), crossed(2.0, (200, 200), pair=later[1])], A1)
    st = closure.triage_begin(r, cfg, 'S1', 'pre', 'S1a', lock, ask=quiet, log=quiet)
    closure.triage_step(r, cfg, 'S1', 'pre', answer=no_fault(st), finished=lambda n: True, ask=quiet, log=quiet)
    got = {x['id']: x for x in closure.items(r)}
    if not key:
        assert len(got) == 14 and not {'own', 'other_name', 'unseen'} & set(st) and all(x['state'] == 'dismissed' and 'closed_on' not in x for x in got.values()), st
        assert intake.pictures(got.values()) == dict(own=0, other_name=0, unexamined=0)
        assert st['prompt'].count(UNSENT) == 2 and IN_IT not in st['prompt'], 'without the key the text is the reference\'s: two findings beyond the limit, each told the same'
        continue
    names = [n for p, n in st['pictures'] if Path(p).parent.name == 'reel']
    as30 = next(n for p, n in st['pictures'] if Path(p).name == 'f0030.jpg')
    # what the seat reads: the finding whose picture the question holds as another finding's is told WHICH picture that is, not that it could not
    # be sent; the finding the question holds no picture of is told what the reference tells it
    block = {k: next(b for b in st['prompt'].split('\n\n') if b.startswith(k + '. ') or b.startswith(k + ' (')) for k in st['ids']}
    k_b, k_c = next(k for k, v in st['ids'].items() if v == b_id), next(k for k, v in st['ids'].items() if v == c_id)
    assert block[k_b].endswith("\nA picture of this finding's frames is in this question as %s." % as30) and UNSENT not in block[k_b], block[k_b]
    assert block[k_c].endswith('\n1 ' + UNSENT + ' (a question carries at most 12 pictures of single findings). If the pictures you have do not show it, answer "cannot tell".') \
        and IN_IT not in block[k_c], block[k_c]
    assert st['prompt'].count(IN_IT) == 1 and st['prompt'].count(UNSENT) == 1, 'one sentence for each of the two, and none for the item that has its pictures'
    assert len(names) == closure.MAX_PICTURES and st['own'] == {fid: names} and st['other_name'] == {b_id: [as30]} and st['unseen'] == {c_id: [[200, 200]]}, st
    assert (got[fid]['state'], got[fid]['closed_on']) == ('dismissed', OWN % ', '.join(names)), got[fid]
    assert (got[b_id]['state'], got[b_id]['by'], got[b_id]['closed_on']) == ('dismissed', 'triage_S1', LENT % as30) and as30.startswith('F1'), got[b_id]
    assert (got[c_id]['state'], got[c_id]['open_reason']['class'], got[c_id].get('closed_on')) == ('left', 'unexamined', None), got[c_id]
    assert intake.pictures(got.values()) == dict(own=1, other_name=1, unexamined=1), 'each kind is counted, apart'
    assert intake.pictures([{k: v for k, v in got[fid].items() if k != intake.ONE}]) == dict(own=0, other_name=0, unexamined=0), 'only findings of the composition are counted'
    row = intake.Intake(dict(ns, RUN=r, CFG=cfg)).told(closure._close(r, cfg, lambda it: 'no seat settled it before the scene ended'))
    told_as = deliver.read(r / 'film')['lacks']['closure']
    assert row['count'] == 1 and row['pictures'] == told_as['pictures'] == dict(own=1, other_name=1, unexamined=1) and row['unseen'] == dict(items=1, no_picture=1), row
    for why in (row['why'], told_as['why']):
        assert ("Of the findings of the composition a seat closed: with a picture of their own in the question 1; on a picture the question held under another "
                "finding's name 1. unexamined: 1 items were in a question without a picture of their own") in why, why
    assert intake.Intake(dict(ns, RUN=r, CFG=cfg)).report()['pictures'] == dict(own=1, other_name=1, unexamined=1)
    closure.settle(r, fid, 'repair', 'lane', 'a lane took it')          # what was closed and is something else now is no closing any more: the count goes by the state
    assert closure.items(r)[0]['closed_on'] == OWN % ', '.join(names) and intake.pictures(closure.items(r)) == dict(own=0, other_name=1, unexamined=1)
for answer in ('fault', 'cannot tell'):                    # only a closing says on what it was closed
    r, lock, cfg = made('kinds_bytes_' + answer.split()[0], reel=twelve + [200])
    compose_report.publish(r, 'compose', 'lock_S1a', [crossed(40.0 if f == 70 else 0.2, (f, f)) for f in twelve]
                           + [crossed(3.0, (30, 30), pair=later[0]), crossed(2.0, (200, 200), pair=later[1])], A1)
    st = closure.triage_begin(r, cfg, 'S1', 'pre', 'S1a', lock, ask=quiet, log=quiet)
    closure.triage_step(r, cfg, 'S1', 'pre', answer=lambda n: dict(items=[dict(id=k, verdict=answer, note='What the seat wrote.') for k in st['ids']]), finished=lambda n: True, ask=quiet, log=quiet)
    assert sorted(st['own']) == [fid] and not any('closed_on' in x for x in closure.items(r)) and intake.pictures(closure.items(r)) == dict(own=0, other_name=0, unexamined=0), closure.items(r)
# nothing stands at the end: the delivery record holds losses, and a closing on a picture held under another finding's name is no loss. The record is
# byte for byte what it was without the three kinds; the numbers are in reports/intake.json and on the items
r, lock, cfg = made('kinds_clean', reel=twelve)
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(40.0 if f == 70 else 0.2, (f, f)) for f in twelve] + [crossed(3.0, (30, 30), pair=later[0])], A1)
st = closure.triage_begin(r, cfg, 'S1', 'pre', 'S1a', lock, ask=quiet, log=quiet)
closure.triage_step(r, cfg, 'S1', 'pre', answer=no_fault(st), finished=lambda n: True, ask=quiet, log=quiet)
deliver.lack('sound', 'The film has no sound.', where=r / 'film')        # a loss of another kind, so that the record is there
record, before = r / 'film' / 'delivery.json', (r / 'film' / 'delivery.json').read_bytes()
closed = closure._close(r, cfg, lambda it: 'no seat settled it before the scene ended')
assert sorted(x['state'] for x in closure.items(r)) == ['dismissed', 'dismissed'] and intake.Intake(dict(ns, RUN=r, CFG=cfg)).told(closed) is None
kept = intake.Intake(dict(ns, RUN=r, CFG=cfg)).report()
assert record.read_bytes() == before and sorted(json.loads(before)['lacks']) == ['sound'], 'the delivery record changed where nothing stands'
assert kept['pictures'] == json.loads((r / 'reports' / 'intake.json').read_text())['pictures'] == dict(own=1, other_name=1, unexamined=0), kept
assert sorted(x['closed_on'].partition(' (')[0] for x in closure.items(r)) == [
    "closed on a picture of its frames that the question held under another finding's name", 'closed on a picture of its own in the question'], closure.items(r)
# held is told by the bytes, never by a file's name or place. Another finding of the question has a picture of its own, and the item of twelve
# rows has none in frame 30 (eleven rows: twelve pictures in all). (i) that picture is f0030.jpg of ANOTHER lock, with other bytes: the same
# name, and the item in frame 30 is not held: unexamined. (ii) it lies elsewhere under another name and has the bytes of this lock's f0030.jpg:
# held, under that finding's name
for name, where, same in (('other_lock', 's/lock_S1b/work/out/check/reel/f0030.jpg', False), ('same_bytes', 'notes/x.jpg', True)):
    r, lock, cfg = made('kinds_' + name, reel=twelve + [200])
    (r / where).parent.mkdir(parents=True)
    (r / where).write_bytes((lock / 'check/reel/f0030.jpg').read_bytes() if same else b'frame 30 of another lock')
    closure.add(r, 'advice', 'S1', 'k1', 'A note that brings a picture.', pictures=[str(r / where)])
    compose_report.publish(r, 'compose', 'lock_S1a', [crossed(40.0 if f == 70 else 0.2, (f, f)) for f in twelve if f != 30]
                           + [crossed(3.0, (30, 30), pair=later[0]), crossed(2.0, (200, 200), pair=later[1])], A1)
    st = closure.triage_begin(r, cfg, 'S1', 'pre', 'S1a', lock, ask=quiet, log=quiet)
    assert [(Path(p).name, n) for p, n in st['pictures']][1] == (Path(where).name, 'F1.jpg') and 'f0030.jpg' not in [Path(p).name for p, n in st['pictures'][2:]], st['pictures']
    closure.triage_step(r, cfg, 'S1', 'pre', answer=no_fault(st), finished=lambda n: True, ask=quiet, log=quiet)
    it = next(x for x in closure.items(r) if x['id'] == b_id)
    assert (st['prompt'].count(IN_IT + ' F1.jpg.'), st['prompt'].count(UNSENT)) == ((1, 1) if same else (0, 2)), 'the seat is told by the bytes as well: %r' % (name,)
    if same:
        assert st['other_name'] == {b_id: ['F1.jpg']} and st['unseen'] == {c_id: [[200, 200]]} and (it['state'], it['closed_on']) == ('dismissed', LENT % 'F1.jpg'), (st, it)
    else:
        assert 'other_name' not in st and st['unseen'] == {b_id: [[30, 30]], c_id: [[200, 200]]} and (it['state'], it['open_reason']['class']) == ('left', 'unexamined'), \
            'a file of the same name with other bytes (a picture of another lock) counts as the picture of this finding: %r' % (st, )
    assert intake.pictures(closure.items(r)) == dict(own=1, other_name=1 if same else 0, unexamined=1 if same else 2)

# an item of two rows after the limit: the picture of one row is held as another finding's and is named; the other row's is not in the question, and
# the reference's sentence says so, for ONE picture. A finding that is no finding of the composition keeps the reference's sentence whatever the
# question holds (nothing is recorded of its pictures)
r, lock, cfg = made('kinds_two_rows', reel=twelve + [200])
(r / 'notes').mkdir()
(r / 'notes/x.jpg').write_bytes((lock / 'check/reel/f0040.jpg').read_bytes())
closure.add(r, 'zz_note', 'S1', 'k1', 'A note that brings a picture.', pictures=[str(r / 'notes/x.jpg')])
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(40.0 if f == 70 else 0.2, (f, f)) for f in twelve]
                       + [crossed(3.0, (30, 30), pair=later[0]), crossed(2.0, (200, 200), pair=later[0])], A1)
st = closure.triage_begin(r, cfg, 'S1', 'pre', 'S1a', lock, ask=quiet, log=quiet)
block = {k: next(b for b in st['prompt'].split('\n\n') if b.startswith(k + '. ') or b.startswith(k + ' (')) for k in st['ids']}
as30 = next(n for p, n in st['pictures'] if Path(p).name == 'f0030.jpg')
assert list(st['ids'].values())[1:] == [b_id, 'zz_note:S1:k1'] and st['unseen'] == {b_id: [[200, 200]]} and 'other_name' not in st, st
assert block['F2'].endswith("\nA picture of this finding's frames is in this question as %s.\n1 %s (a question carries at most 12 pictures of single findings). If the pictures "
                            'you have do not show it, answer "cannot tell".' % (as30, UNSENT)), block['F2']
assert block['F3'].endswith('\n1 ' + UNSENT + ' (a question carries at most 12 pictures of single findings). If the pictures you have do not show it, answer "cannot tell".') \
    and IN_IT not in block['F3'], 'a finding that is not of the composition is told that a picture it does not have is in the question: %r' % (block['F3'],)

# The text and the record say the same of every row: a finding of the composition reads "could not be sent" exactly where the question's record
# calls a row of it unseen. An item of two rows takes the twelfth picture for one row and has none left for the other.
eleven = twelve[:11]
LAST = '\n1 ' + UNSENT + ' (a question carries at most 12 pictures of single findings). If the pictures you have do not show it, answer "cannot tell".'
blocks = lambda st: {k: next(b for b in st['prompt'].split('\n\n') if b.startswith(k + '. ') or b.startswith(k + ' (')) for k in st['ids']}  # noqa: E731
for name, frames, same in (('sent_first', (30, 200), None),       # the picture that WAS sent is also a picture of the first item; the other is nowhere
                           ('own_bytes', (200, 210), 200),        # the picture that was not sent has the bytes of the one that was (two frames, one picture)
                           ('own_both', (30, 210), 30),           # ... and the first item has a picture of those bytes too: its own is the one named
                           ('own_other', (200, 210), None)):      # the same two frames with other bytes: that picture is not in the question
    r, lock, cfg = made('kinds_' + name, reel=eleven + [200, 210])
    if same:
        (lock / 'check/reel/f0210.jpg').write_bytes((lock / 'check/reel' / ('f%04d.jpg' % same)).read_bytes())
    compose_report.publish(r, 'compose', 'lock_S1a', [crossed(40.0 if f == 70 else 0.2, (f, f)) for f in eleven]
                           + [crossed(2.0, (frames[0], frames[0]), pair=later[0]), crossed(3.0, (frames[1], frames[1]), pair=later[0])], A1)
    st = closure.triage_begin(r, cfg, 'S1', 'pre', 'S1a', lock, ask=quiet, log=quiet)
    block, mine = blocks(st), [(Path(p).name, n) for p, n in st['pictures'] if n.startswith('F2')]
    assert list(st['ids'].values()) == [fid, b_id] and len(st['pictures']) == 1 + closure.MAX_PICTURES and len(mine) == 1, st['pictures']
    for k, i in st['ids'].items():
        assert (UNSENT in block[k]) == (i in st.get('unseen', {})), 'the text and the record differ on %s: %r, %r' % (k, block[k], st.get('unseen'))
    if name == 'sent_first':
        assert mine == [('f0030.jpg', 'F2.jpg')] and st['unseen'] == {b_id: [[200, 200]]}, (mine, st)
        assert block['F2'].endswith(LAST) and IN_IT not in st['prompt'], \
            'the picture that was sent is taken for the one that was not (it is a picture of the first item too): %r' % (block['F2'],)
    elif same:
        assert mine == [('f%04d.jpg' % same, 'F2.jpg')] and 'unseen' not in st and st['own'] == {fid: [n for p, n in st['pictures'][1:12]], b_id: ['F2.jpg']}, (mine, st)
        assert block['F2'].endswith('\n' + IN_IT + ' F2.jpg.') and UNSENT not in st['prompt'], \
            'the same bytes are in the question under its own name, and the finding reads that the picture could not be sent: %r' % (block['F2'],)
    else:
        assert mine == [('f0200.jpg', 'F2.jpg')] and st['unseen'] == {b_id: [[210, 210]]} and block['F2'].endswith(LAST) and IN_IT not in st['prompt'], (mine, st, block['F2'])
# a picture is read again when its file changed: what was held a moment ago is not held when the bytes are others
r, lock, cfg = made('kinds_changed')
one, two = r / 'one.jpg', r / 'two.jpg'
one.write_bytes(b'a picture')
two.write_bytes(b'a picture')
assert intake.held_as([str(two)], [(one, 'F1.jpg')], [], 1) == ('\n' + IN_IT + ' F1.jpg.', 0)
one.write_bytes(b'a picture made again, of other bytes')
assert intake.held_as([str(two)], [(one, 'F1.jpg')], [], 1) == ('', 1), 'a file that changed is taken for the file it was'
assert intake.held_as([str(r / 'gone.jpg')], [(one, 'F1.jpg'), (r / 'gone.jpg', 'F2.jpg')], [], 1) == ('', 1), 'a file that cannot be read is held by nothing'
# The record of a question (asked()) at its edges, each on one item of one row in a lock with a reel.
r, lock, cfg = made('kinds_edges', reel=(4,))
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4))], A1)
item, f4 = closure.items(r)[0], lock / 'check/reel/f0004.jpg'
closing = lambda: dict(state='dismissed', by='triage_S1', why='Not seen.')  # noqa: E731
# (i) a picture that cannot be read holds nothing and is held by nothing: two files that cannot be read are not "the same bytes". The reel's frame
# is gone between closure.reel_picture's look and the read (the stand-in for that moment: a reel_picture that names a file that is not there),
# and the question holds, under the finding's own name, a picture that cannot be read either: the row is unseen, not held
there = closure.reel_picture
closure.reel_picture = lambda lock_out, frames: (r / 'gone_since.jpg', 4)
try:
    got = intake.asked([item], [(r / 'gone.jpg', 'F1.jpg')], lock)
finally:
    closure.reel_picture = there
assert got.get('unseen') == {fid: [[3, 4]]} and 'own' not in got and 'other_name' not in got, 'two pictures that cannot be read count as the same bytes: %r' % (got,)
# (ii) a finding's own pictures are the names closure.evidence_of gives finding n: F<n>.jpg, F<n>a.jpg, ... The FIRST finding does not take the
# picture of the tenth, eleventh or twelfth for its own: the question held the file under another finding's name, and the closing says so
for as_name, kind in (('F1.jpg', 'own'), ('F1a.jpg', 'own'), ('F10.jpg', 'other_name'), ('F11.jpg', 'other_name'), ('F12a.jpg', 'other_name')):
    got, closed = intake.asked([item], [(f4, as_name)], lock), closing()
    assert {k: got.get(k) for k in ('own', 'other_name', 'unseen')} == dict(dict(own=None, other_name=None, unseen=None), **{kind: {fid: [as_name]}}), \
        'the first finding and a picture named %s: %r' % (as_name, got)
    assert intake.answered(json.loads(json.dumps(item)), fid, got, closed) is True and closed['closed_on'] == (OWN if kind == 'own' else LENT) % as_name, closed
# (iii) an item the plan accounts for says on what picture it was closed, as a "no fault" does, and pictures() counts it. No program of the tree
# hands answered() an "explained" today (a seat's verdict is no fault, fault or cannot tell): the door says it for whoever does
for kind, record, words in (('own', dict(own={fid: ['F1.jpg']}), OWN % 'F1.jpg'), ('other_name', dict(other_name={fid: ['F3.jpg']}), LENT % 'F3.jpg')):
    explained = dict(state='explained', by='reader', why='the plan says they touch')
    assert intake.answered(json.loads(json.dumps(item)), fid, dict(files={fid: A1}, measured={fid: says(item)}, **record), explained) is True
    assert explained.get('closed_on') == words, 'an item the plan accounts for does not say on which picture it was closed (%s): %r' % (kind, explained)
    assert intake.pictures([dict(item, **explained)]) == dict(dict(own=0, other_name=0, unexamined=0), **{kind: 1}), 'pictures() does not count it: %s' % kind
# (iv) a row that names no frames has no place in the reel: asked() passes over it (there is no picture of it to hold or to miss). An item whose
# only row names none is in none of the three records, and a "no fault" closes it and names no picture: it is judged on the pictures of the
# shot, as the reference judges it. Kept as it is: counted unseen it could never be closed, since no picture of it can be made
bare, closed = dict(json.loads(json.dumps(item)), frames=None), closing()
got = intake.asked([bare], [(f4, 'F1.jpg')], lock)
assert sorted(got) == ['files', 'measured'] and intake.answered(bare, fid, got, closed) is True and closed == closing(), (got, closed)

# G6. The reason `another_assembly` is for an item a seat judged on this name, that the last sweep left, whose every earlier assembly said what the
# assembly that is there now says in all five things. Each row below is one of those conditions alone.
ROWS3 = lambda mid: [crossed(0.2, (3, 4)), crossed(40.0, (150, 200)), crossed(mid, (90, 110))]
SWEEP = 'no seat settled it before the scene ended'
for name, first, then, how, counted in (
        ('row_changed', ROWS3(5.0), ROWS3(39.0), ('dismissed', 'triage_S1', 'Not seen.'), False),      # a row the item does not show says something else; the largest is the same
        ('rows_same', ROWS3(5.0), ROWS3(5.0), ('dismissed', 'triage_S1', 'Not seen.'), True),
        ('other_frames', [crossed(0.2, (3, 4))], [crossed(0.2, (150, 200))], ('dismissed', 'triage_S1', 'Not seen.'), False),      # the same depth in other frames
        ('longer', [crossed(0.2, (3, 4))], [crossed(0.2, (3, 90))], ('dismissed', 'triage_S1', 'Not seen.'), False),      # ... from the same frame on, for longer: the same words
        ('explained', [crossed(0.2, (3, 4))], [crossed(0.2, (3, 4))], ('explained', 'reader', 'the plan says they touch'), True)):
    r, lock, cfg = made('another_' + name, reel=(4, 100, 175))
    compose_report.publish(r, 'compose', 'lock_S1a', first, A1)
    closure.settle(r, fid, *how)
    compose_report.publish(r, 'compose', 'lock_S1a', then, A2)
    closure._close(r, cfg, lambda it: SWEEP)
    ids = intake.Intake(dict(ns, RUN=r, CFG=cfg))._other_assembly()
    it = closure.items(r)[0]
    if counted:
        assert ids == [fid] and (it['state'], it['by'], it['open_reason']['class']) == ('left', 'intake', intake.ANOTHER), (name, it)
        assert it['why'].startswith('%s by %s on another assembly of the name lock_S1a (a1a1a1a1a1a1; the assembly that is there now: a2a2a2a2a2a2), with the same measurement'
                                    % ('taken for no fault' if how[0] == 'dismissed' else 'explained', how[1])) and it['judged']['state'] == how[0], it['why']
    else:
        assert ids == [] and (it['state'], it['by'], it['why'], it.get('open_reason'), it.get('judged')) == ('left', 'closure', SWEEP, None, None), \
            '%s: the assembly that is there now says something else than the one that was judged, and it is counted as judged: %r' % (name, it)
# the verdict was given on ANOTHER version of the shot (lock_S1b, another file); the version that goes on has the finding too and is open there;
# its name is assembled again and nobody is asked. Nobody judged an assembly of THIS name: the sweep's reason stands
r, lock, cfg = made('another_version_judged')
(r / 'compose/shots/lock_S1b').mkdir(parents=True)
write(r / 'compose/shots/lock_S1b/S1.json', dict(version='lock_S1b', shot='S1', build='build_x', members=[]))
compose_report.publish(r, 'compose', 'lock_S1b', [crossed(0.2, (3, 4))], 'b1' * 32)
closure.settle(r, fid, 'dismissed', 'triage_S1', 'Not seen.')
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4))], A1)
assert intake.go_on(r, {'S1': ['lock_S1a']}) == [fid] and brief(r)[0][:3] == ('open', None, 'lock_S1a')
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4))], A2)
closure._close(r, cfg, lambda it: SWEEP)
it = closure.items(r)[0]
assert [(h['state'], h['version']) for h in it['history']] == [('dismissed', 'lock_S1b')] and it['version'] == BESIDE and it[intake.ONE]['lock_S1a']['earlier'][0]['assembly'] == A1, it
assert intake.Intake(dict(ns, RUN=r, CFG=cfg))._other_assembly() == [] and (closure.items(r)[0]['by'], closure.items(r)[0]['why']) == ('closure', SWEEP), closure.items(r)[0]
# an item that a seat or a reader left while it stood beside the name is that seat's: the sweep did not leave it, and its reason stands
r, lock, cfg = made('another_left_by_a_seat')
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4))], A1)
closure.settle(r, fid, 'dismissed', 'triage_S1', 'Not seen.')
compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4))], A2)
closure.settle(r, fid, 'left', 'triage_S1_end', 'the triage seat could not tell from its pictures: too dark')
closure._close(r, cfg, lambda it: SWEEP)
it = closure.items(r)[0]
assert intake.Intake(dict(ns, RUN=r, CFG=cfg))._other_assembly() == [] and (it['state'], it['by'], it['version'], it['why']) == (
    'left', 'triage_S1_end', BESIDE, 'the triage seat could not tell from its pictures: too dark') and closure.items(r)[0] == it, it

# G7. The owner stage's question says the version it read and no assembly (checks/owner_stage.py: dict(versions={id: version})), so at the ledger's
# door only the name is compared there. What keeps an owner's verdict from an item of the composition is the list the owner stage takes
# (owner_review.collect): an open item whose version is the lock's plain name, or none. An item of the composition carries the name the composition
# measured it under (lock_<name>, a finish, a set), on the name or beside it: it is never taken, with the key and without.
import owner_review        # noqa: E402
from types import SimpleNamespace      # noqa: E402
for key, again in ((True, False), (True, True), (False, False)):
    r, lock, cfg = made('owner_list_%s%s' % ('key' if key else 'off', '_beside' if again else ''), key)
    compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4)), crossed(3.0, (200, 200), pair=after)], A1)
    if again:                                              # the name is assembled again: both stand beside it (one was judged before, one was open)
        closure.settle(r, of(after), 'dismissed', 'triage_S1', 'Not seen.')
        compose_report.publish(r, 'compose', 'lock_S1a', [crossed(0.2, (3, 4)), crossed(3.0, (200, 200), pair=after)], A2)
    mine = closure.open_items(r, 'S1')
    assert len(mine) == 2 and all(x['source'] == 'compose' for x in mine) and sorted({intake._stands(x) for x in mine}) == ['lock_S1a'], mine
    assert sorted(x['version'] for x in mine) == [BESIDE if again else 'lock_S1a'] * 2, mine
    seen_by = owner_review.collect(dict(RUN=r, REAL=SimpleNamespace(elected=lambda sh: None), QUESTIONS=[], preferred=lambda row, win: [], view_file=None),
                                   dict(shots=dict(S1=dict(candidates=[dict(name='S1a', rules_failed=['the lid stands open'])]))),
                                   dict(S1=dict(name='S1a', dir=str(lock), frames=12)), [])
    assert [(x['source'], x['version'], x['text']) for x in seen_by] == [('election', 'S1a', 'Failed rule the lid stands open')], \
        'the owner stage takes an item of the composition: its question says no assembly, and at the door the name alone would be compared: %r' % (seen_by,)
    assert sorted(x['id'] for x in closure.open_items(r, 'S1') if x['source'] == 'compose') == sorted(x['id'] for x in mine), 'they stay open for the seat that is asked about their assembly'
for k, v in at_first.items():
    setattr(lib.C, k, v)
print('a question is about one assembly: an answer to a question about another assembly of the same name is on record as that and settles nothing; '
      'every row of an item gets the picture an item of its own would get, and a row without one is not closed by a "no fault"; judged on another '
      'assembly and not asked again is a reason of its own, counted once and apart; an explained item is not read as judged beside another file')
closure.triage_begin = put_question
assert put['key'] >= 24 and put['off'] >= 6, 'the rows of this section put fewer questions than they did: %s' % (put,)
print('a question is about one measurement: the same file measured again with another result takes no answer to the question about what it said before, '
      'and the answer is on record; the same measurement asked twice lands; an item no picture showed is not closed by a "no fault"; a finding reads '
      'which picture of the question is of its frames, by the bytes; the reason '
      'another_assembly holds each of its conditions; the owner stage never takes an item of the composition')

# ---------------------------------------------------------------- 6. is the film made of the tested frames?
film = run / 'film' / 'seq'
film.mkdir(parents=True)
(run / 'farm' / 'out').mkdir(parents=True, exist_ok=True)
digests = {}
for sid, base, start in (('S1', 1000, 0), ('S2', 2000, 12)):
    for fr in range(1, 13):
        png = run / 'farm' / 'out' / ('%04d.png' % (base + fr))
        png.write_bytes(b'PNG %s %d' % (sid.encode(), fr))
        (film / ('%06d.png' % (start + fr))).symlink_to(png)
        digests.setdefault(sid, {})[str(fr)] = hashlib.sha256(png.read_bytes()).hexdigest()
write(run / 'farm' / 'plan.json', dict(groups=[dict(sid='S1', frames=12, version='S1fix'), dict(sid='S2', frames=12, version='S2a')]))
at = run / 'proof_at' / 'farm'
at.mkdir(parents=True)
picture = lambda sid, kind='farm': dict(kind='picture', shot=sid, title='The picture against the data: %s' % sid, ok=True, frames=12,
                                        rows=[ROW('target LIFE_ballA', True)], pictures=dict(kind=kind, digests=digests[sid]))
write(at / 'proof.json', dict(results=[picture('S1'), picture('S2')]))
master = lambda frames=24: dict(rc=0, check=dict(frames=frames, size=[128, 72]))
write(run / 'stage' / '7-film.json', dict(frames=24, files={'film_1080.mp4': master()}))
c = proofrun.carry(run, dict(fades=False))
assert all(c[sid]['carried'] and c[sid]['same'] == 12 and c[sid]['result'] == 'frames:' + sid for sid in ('S1', 'S2')) and c['S2']['film_start'] == 12, c
assert [st['name'] for st in c['S1']['steps']] == ['encode', 'scale'] and 'byte for byte' in c['S1']['why']
assert json.loads((at / 'carry.json').read_text()) == json.loads(json.dumps(c))
c = proofrun.carry(run, dict(fades=True))
assert c['S1']['carried'] and [st['name'] for st in c['S1']['steps']] == ['encode', 'scale', 'fade'] and all(st['accounted'] for st in c['S1']['steps'])
(film / '000015.png').unlink()                             # a frame of S2 exchanged after the test read it
(film / '000015.png').write_bytes(b'another picture')
c = proofrun.carry(run, dict(fades=False))
assert c['S1']['carried'] and not c['S2']['carried'] and c['S2']['other'] == [3] and 'changed or exchanged' in c['S2']['why'], c['S2']
write(run / 'stage' / '7-film.json', dict(frames=24, files={'film_1080.mp4': master(23)}))
assert 'no master holds every picture' in proofrun.carry(run, dict(fades=False))['S1']['why']
write(run / 'stage' / '7-film.json', dict(frames=24, files={'film_1080.mp4': master()}))
write(at / 'proof.json', dict(results=[picture('S1', 'a burst rendered for this check'), picture('S2')]))
assert 'read no farm frames' in proofrun.carry(run, dict(fades=False))['S1']['why']
write(run / 'farm' / 'plan.json', dict(groups=[dict(sid='S1', frames=12, pick=[1, 6, 12]), dict(sid='S2', frames=12)]))
assert 'chosen frames only' in proofrun.carry(run, dict(fades=False))['S1']['why']
print('carry: the tested frames are the film\'s, byte for byte, or the verdict stays with the farm\'s frames and says why')

# ---------------------------------------------------------------- 7. the verdict before the scene is delivered
def verdict(tag, note, fix=None):
    """A run folder with a farm phase that was read (its note), and what verdict() makes of it."""
    r = root / tag
    for d in ('tasks', 'film/seq', 'farm/out', 'stage', 'proof_at/farm', 'hand', 'q/done'):
        (r / d).mkdir(parents=True)
    write(r / 'hand' / 'contracts.json', dict(shots=[dict(id='S1', frames=12, targets=[dict(part='LIFE_ballA')])], data=dict(channels=[])))
    write(r / 'tasks' / 'proof_verdict.json', dict(name='proof_verdict'))
    dg = {}
    for fr in range(1, 13):
        png = r / 'farm' / 'out' / ('%04d.png' % (1000 + fr))
        png.write_bytes(b'F%d' % fr)
        (r / 'film' / 'seq' / ('%06d.png' % fr)).symlink_to(png)
        dg[str(fr)] = hashlib.sha256(png.read_bytes()).hexdigest()
    write(r / 'farm' / 'plan.json', dict(groups=[dict(sid='S1', frames=12, version='S1fix')]))
    write(r / 'stage' / '7-film.json', dict(frames=12, files={'film_1080.mp4': dict(rc=0, check=dict(frames=12, size=[128, 72]))}))
    write(r / 'proof_at' / 'farm' / 'proof.json', dict(results=[dict(kind='picture', shot='S1', pictures=dict(kind='farm', digests=dg))]))
    if note is not None:
        write(r / 'proof_at' / 'farm' / 'state.json', note)
    if fix:
        fix(r)
    lib.C.RUN = r
    row = proofrun.verdict(r, dict(proof=True, proof_at=['farm'], fades=False), station=dict(stage='7-film', min=100.0), log=lambda *a: None, sleep=lambda s: None)
    return r, row, (lib.read_json(r / 'film' / 'delivery.json') or {}).get('lacks', {}).get('proof'), closure.items(r, source='proof')


MOT = [dict(shot='S1', motion='LIFE_ballA', state='verified', why='goes with the data')]
done = lambda summary, **kw: dict(dict(task='proof_verdict', phase='farm', state='done', summary=summary, tests=6, verified=6, failed_why=[], not_verified=[], motions=MOT), **kw)
r, row, lack, items = verdict('v_ok', done('verified'))
assert row['state'] == 'verified' and row['motions'] == [dict(MOT[0], carried=True)] and row['carried']['S1']['carried'] is True and not items, row
assert lack and lack['what'] == 'the report of the proof that was asked for is not there' and 'verified (6 tests, on the frames the film is made of)' in lack['why'], lack
assert lib.read_json(r / 'proof_at' / 'verdict.json')['state'] == 'verified'

r, row, lack, items = verdict('v_failed', done('failed', verified=5, failed_why=[dict(test='The picture against the data: S1', kind='picture', why='moved by something else')],
                                               motions=[dict(MOT[0], state='failed', why='moved by something else')]))
assert row['state'] == 'failed' and lack['state'] == 'failed' and lack['failed'] == ['The picture against the data: S1'] and lack['motions'][0]['state'] == 'failed', lack
assert lack['what'] == 'the proof that was asked for did not come out as expected' and len(items) == 1 and items[0]['kind'] == 'test failed' and items[0]['shot'] == 'S1', items
assert items[0]['state'] == 'left' and items[0]['station'] == dict(stage='7-film', min=100.0) and items[0]['evidence'] == ['proof_at/farm/PROOF.md', 'proof_at/farm/proof.json']

r, row, lack, items = verdict('v_bent', done('not verified', verified=5, motions=[dict(MOT[0], state='could not be told', why='the lens')],
                                             not_verified=[dict(test='The picture against the data: S1', kind='picture', why='not checked: the lens bends lines', needs='a prediction through the lens')]))
assert row['state'] == 'not verified' and lack['what'] == 'the proof that was asked for could not verify 1 of its 6 tests' and 'the lens bends lines' in lack['why'], lack
assert lack['motions'][0]['state'] == 'could not be told' and items[0]['kind'] == 'not checked' and items[0]['needs'] == ['a prediction through the lens'], items


def exchanged(r):
    (r / 'film' / 'seq' / '000004.png').unlink()
    (r / 'film' / 'seq' / '000004.png').write_bytes(b'graded')


r, row, lack, items = verdict('v_moved', done('verified'), fix=exchanged)
assert row['state'] == 'not verified' and row['motions'][0]['state'] == 'verified' and row['motions'][0]['carried'] is False, row
assert 'the film is not shown to be made of them' in lack['what'] and 'changed or exchanged' in lack['why'] and lack['carried']['S1']['carried'] is False, lack
assert len(items) == 1 and items[0]['kind'] == 'not checked' and items[0]['needs'] == ['the same test on the pictures of the delivered master'], items

r, row, lack, items = verdict('v_pending', None)
assert row['state'] == 'not verified' and 'was not there when the film was delivered' in lack['what'] and lack['why'].startswith('pending') and items[0]['kind'] == 'pending', (row, lack)
# a later reading of the late report (two states: "nothing against") does not take a failed verdict away
r, row, lack, items = verdict('v_keep', done('not verified', verified=5, not_verified=[dict(test='T', kind='picture', why='w', needs='n')]))
late = root / 'late_out'
late.mkdir()
write(late / 'done.json', dict(ok=True, tests=6, failed=[], open=[], seconds=1.0, bytes={}))
proofrun._note(r, late, {}, log=lambda *a: None)
kept = lib.read_json(r / 'film' / 'delivery.json')['lacks']['proof']
assert kept['state'] == 'not verified' and kept['what'] == lack['what'] and kept['report'] == 'done', kept
assert proofrun.verdict(r, dict(proof=True), log=lambda *a: None) is None and proofrun.verdict(r, {}, log=lambda *a: None) is None, 'without the key: nothing'

# THE LATE REPORT'S OWN LACK IS NOT TAKEN BACK. On every start the scheduler reads the late report (collect: _note) and then the farm phase
# (verdict). The two read one proof and can differ (a telemetry film that could not be made, a tracker out of its clock in one of the two). Where
# the farm phase reads verified and the late report, which is there, ITSELF says that a test failed or was owed a verdict and got none, the
# delivery's row `proof` stays the late report's, sentence for sentence, and says that the two disagree, with what each says; the record of the
# verdict before delivery reads `disagree`, never `verified`. (Until this was written verdict() took the row out wherever the late report was
# `done`, whatever it said: a lack taken back.) Where the late report says nothing against, the row goes as before.
VCFG, OPEN = dict(proof=True, proof_at=['farm'], fades=False), 'The picture against the data: S1'
lack_of = lambda r_: (lib.read_json(r_ / 'film' / 'delivery.json') or {}).get('lacks', {}).get('proof')      # noqa: E731
again_v = lambda r_: proofrun.verdict(r_, VCFG, station=dict(stage='7-film', min=100.0), log=lambda *a: None, sleep=lambda s: None)      # noqa: E731
seen_late = {}


def late_says(r_, tag, results=None, **over):
    """The late report as collect() reads it (_note): what it notes, and the delivery's row `proof` after that reading.
    results: the rows of its proof.json, where the row needs them."""
    out = root / ('late_says_' + tag)
    out.mkdir()
    if results is not None:
        write(out / 'proof.json', dict(results=results))
    write(out / 'done.json', dict(dict(ok=True, tests=7, failed=[], open=[], seconds=1.0, bytes={}), **over))
    seen_late[tag] = proofrun._note(r_, out, {}, log=lambda *a: None), lack_of(r_)
    return seen_late[tag]


between = lambda late_state, what, why: dict(farm=dict(state='verified', tests=6, verified=6), late=dict(state=late_state, tests=7, what=what, why=why))      # noqa: E731
# (a) the two agree: the late report is there and says nothing against. The row goes, the verdict reads verified. As before
r, row, lack, items = verdict('v_agree', done('verified'), fix=lambda r_: late_says(r_, 'agree'))
kept = lib.read_json(r / 'proof_at' / 'verdict.json')
assert seen_late['agree'][1] is None and lack is None and (row['state'], row['what'], row['report']) == ('verified', None, 'done') and 'disagree' not in row, (row, lack)
assert (kept['state'], kept['what'], kept['report']) == ('verified', None, 'done') and 'disagree' not in kept and not items, kept
# (b) the late report was owed a verdict on one of its 7 tests and got none (ok true, open): after collect() the delivery says so; after
# verdict() it still says so, in the same words
SAID_OPEN = dict(what='the proof that was asked for gave no verdict on 1 of its 7 tests', why=OPEN)
r, row, lack, items = verdict('v_late_open', done('verified'), fix=lambda r_: late_says(r_, 'open', open=[OPEN]))
kept = lib.read_json(r / 'proof_at' / 'verdict.json')
assert seen_late['open'][1] == SAID_OPEN, 'collect() did not write the late report\'s sentence: %r' % (seen_late['open'][1],)
assert lack == dict(SAID_OPEN, disagree=between('not verified', **SAID_OPEN)), \
    'the farm phase read verified and the late report\'s own lack (a test without a verdict) did not stay in the delivery as it was: %r' % (lack,)
assert (kept['state'], kept['what'], kept['why'], kept['report']) == ('disagree', SAID_OPEN['what'], OPEN, 'done') and kept.get('disagree') == lack['disagree'] \
    and (kept['tests'], kept['verified'], kept['failed'], kept['not_verified']) == (6, 6, [], []) and row['state'] == 'disagree' and row.get('disagree') == kept.get('disagree'), \
    'the record of the verdict before delivery does not say that the two readings disagree, with both: %r' % (kept,)
assert lib.read_json(r / 'proof' / 'state.json')['open'] == [OPEN] and not items, 'the late report\'s own record moved, or the farm phase stated an item'
# (c) the late report FAILED (ok false, one test not as expected): "did not come out as expected" stays too
SAID_FAILED = dict(what='the proof that was asked for did not come out as expected', why=OPEN)
r, row, lack, items = verdict('v_late_failed', done('verified'), fix=lambda r_: late_says(r_, 'failed', ok=False, failed=[OPEN]))
kept = lib.read_json(r / 'proof_at' / 'verdict.json')
assert seen_late['failed'][1] == SAID_FAILED and lack == dict(SAID_FAILED, disagree=between('failed', **SAID_FAILED)), \
    'the farm phase read verified and the late report\'s own lack (a test that failed) did not stay in the delivery as it was: %r' % (lack,)
assert (kept['state'], kept['what'], kept['why']) == ('disagree', SAID_FAILED['what'], OPEN) and kept.get('disagree') == lack['disagree'] and row['state'] == 'disagree' and not items, (kept, items)
# (d) a late report in three states (proof_summary: three) that could not verify one test: the row keeps the late report's state and motions
LATE_MOT = [dict(shot='S1', motion='LIFE_ballA', state='could not be told', why='the lens')]
SAID_NOT = dict(what='the proof that was asked for could not verify 1 of its 7 tests', why='%s: the lens bends lines' % OPEN, state='not verified', motions=LATE_MOT)
r, row, lack, items = verdict('v_late_three', done('verified'), fix=lambda r_: late_says(
    r_, 'three', state='not verified', not_verified=[dict(test=OPEN, why='the lens bends lines')], motions=LATE_MOT))
assert seen_late['three'][1] == SAID_NOT and lack == dict(SAID_NOT, disagree=between('not verified', SAID_NOT['what'], SAID_NOT['why'])), lack
assert lib.read_json(r / 'proof_at' / 'verdict.json')['state'] == 'disagree' and row['motions'] == [dict(MOT[0], carried=True)], 'the farm phase\'s own motions are not in its record'
# (e) the other order: the verdict is read while the late report is not there; then the late report comes with a lack of its own; then the
# scheduler's two readings again, twice. The lack is said after each of them
r, row, lack, items = verdict('v_late_after', done('verified'))
assert row['state'] == 'verified' and lack['what'] == 'the report of the proof that was asked for is not there', lack
assert late_says(r, 'after', open=[OPEN])[1] == SAID_OPEN, 'a late report that comes after a verified verdict does not write its own lack: %r' % (seen_late['after'][1],)
for n in (1, 2):
    row = again_v(r)
    assert row['state'] == 'disagree' and lack_of(r) == dict(SAID_OPEN, disagree=between('not verified', **SAID_OPEN)), (n, lack_of(r))
    assert late_says(r, 'after_again%d' % n, open=[OPEN])[1] == SAID_OPEN, 'the late report read again does not write its own row: %r' % (seen_late['after_again%d' % n][1],)
# (f) the late report is made again and says nothing against: its own reading takes the row out (a record that reads `disagree` keeps no
# sentence of its own: the farm phase had nothing against the film), and the verdict reads verified
assert again_v(r)['state'] == 'disagree' and late_says(r, 'after_clean')[1] is None, 'a late report that says nothing against left a row: %r' % (seen_late['after_clean'][1],)
row = again_v(r)
kept = lib.read_json(r / 'proof_at' / 'verdict.json')
assert (row['state'], row['what'], kept['state']) == ('verified', None, 'verified') and lack_of(r) is None and 'disagree' not in kept and 'disagree' not in row, (row, kept)
# WITH CONFIG INTAKE the late report's own lack is an item of the ledger on that road too. Elsewhere the late report states its items where no
# farm phase is asked for (late_items(), which passes where `farm` is among the phases: there the farm phase states what it finds). Where the
# two disagree the farm phase found nothing, and without this the delivery would say the lack and the ledger's count would not.
again_i = lambda r_: proofrun.verdict(r_, dict(VCFG, intake=True), station=dict(stage='7-film', min=100.0), log=lambda *a: None, sleep=lambda s: None)      # noqa: E731
seen_i = lambda r_: [(x['kind'], x['state'], x['by'], x['question'], x['open_reason']['class'], x['phase'], x['report'], x.get('closing'))      # noqa: E731
                     for x in closure.items(r_, source='proof') if x['id'].endswith('@late')]
ledger_of = lambda r_: (r_ / closure.LEDGER).read_bytes() if (r_ / closure.LEDGER).exists() else None      # noqa: E731
# (g) the test without a verdict. Without intake: no item (the first reading, by the helper). With it: ONE item of the late report, `left`,
# unverified, never closed; a second reading writes nothing; the ledger's count and the delivery's line at the end of the scene both show it.
# An earlier item whose test PASSES in the late report is not asked by this call: nothing is closed on this road
r, row, lack, items = verdict('v_late_open_i', done('verified'), fix=lambda r_: late_says(r_, 'open_i', results=[passed, pic_open], open=[OPEN]))
assert row['state'] == 'disagree' and not items and ledger_of(r) is None, 'without intake the disagreeing road wrote into the ledger: %r' % (items,)
early = intake.put(r, 'proof', None, 'the_bytes@lock', 'The bytes this proof read: not as expected on the frames of the elected lock', kind='test failed',
                   question=passed['title'], phase='lock', left=('bounds', 'the proof found it on the frames of the elected lock'))
row = again_i(r)
assert row['state'] == 'disagree' and seen_i(r) == [('not checked', 'left', 'intake', OPEN, 'unverified', 'late', 'proof/proof.json', None)], \
    'the two disagree and the late report\'s test without a verdict is no item of the ledger, or not as the late report states its items: %r' % (seen_i(r),)
assert next(x for x in closure.items(r) if x['id'] == early['id']) == early, 'an earlier item was asked by the tests that passed in the late report: %r' % (early['id'],)
was = ledger_of(r)
assert again_i(r)['state'] == 'disagree' and ledger_of(r) == was, 'a second reading of the same two reports wrote into the ledger'
late_id = next(x['id'] for x in closure.items(r, source='proof') if x['id'].endswith('@late'))
row_g, told_g = said14(r, closure._close(r, dict(intake=True, closure='act'), lambda it: 'no seat settled it before the scene ended'), intake=True, closure='act')
assert sorted(x['id'] for x in closure.items(r, state='left')) == sorted([early['id'], late_id]) and row_g['count'] == 2 and sorted(row_g['ids']) == sorted([early['id'], late_id]) \
    and row_g['reasons'] == dict(bounds=1, unverified=1) and late_id in row_g['why'] and told_g['why'] == row_g['why'], \
    'the ledger\'s count or the delivery\'s line at the end does not show the late report\'s lack: %r' % (row_g,)
assert lack_of(r)['what'] == SAID_OPEN['what'], 'the delivery\'s row `proof` no longer says the late report\'s lack'
# (h) the test that failed, with intake: one item, `test failed`, left
r, row, lack, items = verdict('v_late_failed_i', done('verified'), fix=lambda r_: late_says(r_, 'failed_i', results=[passed, pic_bad], ok=False, failed=[OPEN]))
assert not items and again_i(r)['state'] == 'disagree' and seen_i(r) == [('test failed', 'left', 'intake', OPEN, 'bounds', 'late', 'proof/proof.json', None)], seen_i(r)
# a failed test that the late report's note names and its rows do not (no proof.json beside it): an item all the same, in the note's words
r, row, lack, items = verdict('v_late_failed_named', done('verified'), fix=lambda r_: late_says(r_, 'failed_named', ok=False, failed=[OPEN]))
assert not items and again_i(r)['state'] == 'disagree' and seen_i(r) == [('test failed', 'left', 'intake', OPEN, 'bounds', 'late', 'proof/proof.json', None)], seen_i(r)
# an error while the late report's items are written (its rows are no list): the reading ends on its own error road. The delivery says a lack
# ("could not be read", not verified), and the record of the verdict is not written: it does not say `disagree`, it is what the earlier start left
r, row, lack, items = verdict('v_late_broken', done('verified'))
was = (r / 'proof_at' / 'verdict.json').read_bytes()
assert late_says(r, 'broken', results=7, open=[OPEN])[1] == SAID_OPEN and again_i(r) is None and (r / 'proof_at' / 'verdict.json').read_bytes() == was, \
    'an error in the late report\'s items, and the record of the verdict was written'
assert (lack_of(r)['what'], lack_of(r)['state']) == ('the verdict of the proof that was asked for could not be read', 'not verified'), lack_of(r)
# (i) the two agree, with intake: no item more or less than without this (none)
r, row, lack, items = verdict('v_agree_i', done('verified'), fix=lambda r_: late_says(r_, 'agree_i', results=[passed, pic_ok]))
assert again_i(r)['state'] == 'verified' and ledger_of(r) is None and lack_of(r) is None, 'the two agree, and the reading with intake wrote into the ledger or the delivery'
# (j) without `farm` among the phases the verdict before delivery is not asked for: nothing is read and nothing written, with intake or without
r, row, lack, items = verdict('v_no_farm', done('verified'), fix=lambda r_: late_says(r_, 'no_farm', results=[passed, pic_open], open=[OPEN]))
was = ledger_of(r), lack_of(r), (r / 'proof_at' / 'verdict.json').read_bytes()
for cfg_j in (dict(proof=True, intake=True, proof_at=['data', 'lock']), dict(proof=True, intake=True), dict(intake=True, proof_at=['farm'])):
    assert proofrun.verdict(r, cfg_j, log=lambda *a: None) is None and (ledger_of(r), lack_of(r), (r / 'proof_at' / 'verdict.json').read_bytes()) == was, cfg_j
print('the verdict before delivery takes the late report\'s row out only where the late report itself says nothing against; where the two disagree the row '
      'stays the late report\'s and the record says disagree, with both')

# the late report alone (config proof without proof_at), with intake: what it says is in the ledger too
r = root / 'late_only'
(r / 'proof').mkdir(parents=True)
write(r / 'proof' / 'proof.json', dict(results=[dict(passed), dict(pic_bad), dict(novd)]))
got = proofrun.late_items(r, dict(proof=True, intake=True), dict(state='late'), dict(stage='7-film', min=99.0))
assert len(got) == 1 and got[0]['kind'] == 'pending' and got[0]['id'].endswith('@late') and got[0]['state'] == 'left' and got[0]['evidence'] == ['proof/PROOF.md', 'proof/proof.json'], got
got = proofrun.late_items(r, dict(proof=True, intake=True), dict(state='done', failed=[pic_bad['title'], 'A test the report only names']))
kinds = sorted((x['kind'], str(x['shot'])) for x in got)
assert kinds == [('not checked', 'None'), ('test failed', 'None'), ('test failed', 'S1')], kinds
assert {x.get('report') for x in closure.items(r, source='proof')} == {'proof/proof.json'}, 'every item of the proof carries the report it is stated from'
waited = next(x for x in closure.items(r, source='proof') if x['kind'] == 'pending')
assert waited['state'] == 'note' and waited['after'] == 'cured' and (waited['closing']['by'], waited['closing'].get('rule_words')) == ('rule:proof_scene', 'the report of the proof was read'), waited
assert proofrun.late_items(r, dict(proof=True), dict(state='late')) is None and proofrun.late_items(r, dict(proof=True, intake=True, proof_at=['farm']), dict(state='late')) is None
assert len(closure.items(r, source='proof')) == 4, 'without intake, or where the farm phase gives the verdict, the late report adds nothing'
print('the verdict before delivery: verified only when carried; failed, not verified and pending are in the ledger and in delivery.json')
# The verdict that was not there and has come is a closing asked of NO version: what was asked is the report itself. The closing names it in a
# field of its own, `asked_of.report` (the report's path under the run), with `asked_of.pin`, the SHA-256 of its bytes at the reading that
# cured; `asked_of.version` stays empty (that field names a version of a shot, never a path). So a reader can hold the closing against the
# report the run has at its end. Every item of the proof carries that same path from its birth (`report`: the report it is stated from), so
# that a reader holds the closing against the item and needs no name of its own for the place. What is written, in five cases; what a reader
# makes of it is not held here.
r19 = root / 'report_asked'
(r19 / 'proof_at' / 'farm').mkdir(parents=True)
cfg19 = dict(proof=True, proof_at=['data', 'farm'])
sha19 = lambda run_, rel: hashlib.sha256((run_ / rel).read_bytes()).hexdigest()      # noqa: E731
item19 = lambda run_, fid: next(x for x in closure.items(run_) if x['id'] == fid)      # noqa: E731
done19 = dict(state='done', summary='verified')
# (1) the report cannot be read (its file is not there): nothing is cured, the item stands as it stood
wait19 = proofrun._items(r19, 'farm', dict(state='pending', waited_s=0.0), cfg19)[0]
stood19 = item19(r19, wait19['id'])
assert stood19.get('report') == 'proof_at/farm/proof.json', 'an item of the proof does not carry, from its birth, the report it is stated from: %r' % (stood19,)
proofrun._items(r19, 'farm', done19, cfg19)
assert item19(r19, wait19['id']) == stood19 and stood19['state'] == 'left' and 'closing' not in stood19, \
    'a verdict whose report cannot be read is cured: %r' % (item19(r19, wait19['id']),)
# (2) the report is there: the whole closing, field for field. The report is longer than one block of the digest (64 bytes), and its pin is the
# SHA-256 of the WHOLE file and of no part of it counted from its first byte (while every report of these rows was shorter than 64 bytes, a pin
# taken of the first 64 bytes passed each of them)
write(r19 / 'proof_at' / 'farm' / 'proof.json', dict(ok=True, tests=1, failed=0, results=[dict(title='The program run twice, as the scene runs it', ok=True,
                                                                                         detail='the two runs of the program wrote the same bytes')]))
bytes19 = (r19 / 'proof_at' / 'farm' / 'proof.json').read_bytes()
proofrun._items(r19, 'farm', done19, cfg19)
came19 = item19(r19, wait19['id'])
assert len(bytes19) > 2 * 64 and came19.get('closing') and came19['closing']['asked_of'].get('pin') == hashlib.sha256(bytes19).hexdigest() \
    and not [n for n in range(len(bytes19)) if hashlib.sha256(bytes19[:n]).hexdigest() == came19['closing']['asked_of']['pin']], \
    'the pin of the report that was read is not the digest of the whole file (%d bytes): %r' % (len(bytes19), came19.get('closing'))
assert came19['closing'] == dict(question='is the report of the proof there', by='rule:proof_verdict', rule_words='the report of the proof was read', author=None,
                                 asked_of=dict(version=None, proof=None, report='proof_at/farm/proof.json', pin=sha19(r19, 'proof_at/farm/proof.json')),
                                 answer='cured', evidence='proof_at/farm/proof.json'), came19['closing']
assert came19['closing']['asked_of']['report'] == came19['report'] == stood19['report'], 'the closing names another report than the item carries'
# (3) the report is written again after it was read: the closing is of the bytes that were read and is not written again, so its pin is not
# the digest of the file that lies there now
write(r19 / 'proof_at' / 'farm' / 'proof.json', dict(ok=False, tests=1, failed=1))
proofrun._items(r19, 'farm', done19, cfg19)
assert item19(r19, wait19['id']) == came19 and came19['closing']['asked_of']['pin'] != sha19(r19, 'proof_at/farm/proof.json'), \
    'a report written again after it was read: the closing follows the new bytes: %r' % (item19(r19, wait19['id'])['closing'],)
# (4) a phase made again because the data it read was replaced: the folder of the first making is set aside, its items stand as unverified
# (`replaced`), and another report comes to the same path. What is left of the first making's closing names that path with the digest of the
# report that was set aside; the second making has an item of its own, cured by its own task of its own report
(r19 / 'proof_at' / 'data').mkdir()
write(r19 / 'proof_at' / 'data' / 'proof.json', dict(making=1))
data19 = proofrun._items(r19, 'data', dict(state='pending', waited_s=0.0), cfg19)[0]
proofrun._items(r19, 'data', done19, cfg19)
one19 = item19(r19, data19['id'])['closing']
assert (one19['by'], one19['asked_of']) == ('rule:proof_data', dict(version=None, proof=None, report='proof_at/data/proof.json', pin=sha19(r19, 'proof_at/data/proof.json'))), one19
again19 = proofrun._set_aside(r19, 'data', r19 / 'proof_at' / 'data', 'proof_data', dict(what='the chosen data', before='a', now='b'), log=lambda *a: None)
assert again19 == ('proof_data_r2', 2) and not (r19 / 'proof_at' / 'data').exists(), again19
(r19 / 'proof_at' / 'data').mkdir()
write(r19 / 'proof_at' / 'data' / 'SPEC.json', dict(task='proof_data_r2', generation=2))
write(r19 / 'proof_at' / 'data' / 'proof.json', dict(making=2))
data19b = proofrun._items(r19, 'data', dict(state='pending', waited_s=0.0), cfg19)[0]
proofrun._items(r19, 'data', done19, cfg19)
first19, second19 = item19(r19, data19['id']), item19(r19, data19b['id'])
assert first19['report'] == second19['report'] == 'proof_at/data/proof.json', 'the item of a second making carries the path of the phase\'s report, as the first did'
assert data19b['id'] != data19['id'] and (first19['state'], first19['open_reason']['class'], first19['replaced']['aside']) == ('left', 'unverified', 'data-replaced-1'), first19
assert first19['closing']['asked_of'] == one19['asked_of'] and one19['asked_of']['pin'] == sha19(r19, 'proof_at/data-replaced-1/proof.json') != sha19(r19, 'proof_at/data/proof.json'), \
    'the closing of a making that was set aside names the report the phase holds now: %r' % (first19['closing'],)
assert (second19['closing']['by'], second19['closing']['asked_of']) == ('rule:proof_data_r2', dict(version=None, proof=None, report='proof_at/data/proof.json',
                                                                                              pin=sha19(r19, 'proof_at/data/proof.json'))), second19['closing']
# (5) the late report, set aside at a redo (RUN/proof is moved away, and the report of the next film comes to the same path): the closing
# stays the one of the report that was read. It is not written again when the next report is read, so after a redo its path names a file
# that is not there, or another file than its pin says
r20 = root / 'report_asked_late'
(r20 / 'proof').mkdir(parents=True)
write(r20 / 'proof' / 'proof.json', dict(results=[]))
late19 = proofrun.late_items(r20, dict(proof=True, intake=True), dict(state='late'))[0]
proofrun.late_items(r20, dict(proof=True, intake=True), dict(state='done', failed=[]))
was19 = item19(r20, late19['id'])
assert was19['report'] == 'proof/proof.json' == was19['closing']['asked_of']['report'], was19
assert (was19['closing']['by'], was19['closing']['asked_of']) == ('rule:proof_scene', dict(version=None, proof=None, report='proof/proof.json', pin=sha19(r20, 'proof/proof.json'))), was19
(r20 / 'proof').rename(r20 / 'proof-before-a-redo')
assert not (r20 / was19['closing']['asked_of']['report']).exists() and was19['closing']['asked_of']['pin'] == sha19(r20, 'proof-before-a-redo/proof.json')
(r20 / 'proof').mkdir()
write(r20 / 'proof' / 'proof.json', dict(results=[], film=2))
proofrun.late_items(r20, dict(proof=True, intake=True), dict(state='late'))
proofrun.late_items(r20, dict(proof=True, intake=True), dict(state='done', failed=[]))
assert item19(r20, late19['id']) == was19 and was19['closing']['asked_of']['pin'] != sha19(r20, 'proof/proof.json'), \
    'after a redo the closing of the late report is written again: %r' % (item19(r20, late19['id'])['closing'],)
# The cure of the verdict that came is written LAST, after every item of the report it came with. A reading of the report that fails after its
# first rows (here a row of a failed test that names no test) ends with an error, which the callers of _items() say in the log and go on: the
# item of the verdict that was not there must then still stand as it stood, beside the items that were written before the failure. (Written
# first, it read cured, and the ledger held no item of what the report found after the failure.) A report that reads well: its items, then the
# cure, whose question says what was asked: is the REPORT there (not what it says of a shot's motion: that is the items).
r22 = root / 'cure_last'
(r22 / 'proof_at' / 'farm').mkdir(parents=True)
cfg22 = dict(proof=True, proof_at=['data', 'farm'])
wait22 = proofrun._items(r22, 'farm', dict(state='pending', waited_s=0.0), cfg22)[0]
write(r22 / 'proof_at' / 'farm' / 'proof.json', dict(ok=False, tests=2, failed=1))
FAIL22 = dict(test='The picture against the data: S1', kind='picture', why='moved by something else')
try:
    proofrun._items(r22, 'farm', dict(state='done', summary='failed', failed_why=[FAIL22, dict(kind='picture', why='a row that names no test')]), cfg22)
except KeyError:
    pass
else:
    raise AssertionError('a row of a failed test that names no test was taken: this row shows nothing')
stood22 = item19(r22, wait22['id'])
assert stood22 == wait22 and stood22['state'] == 'left' and 'closing' not in stood22, \
    'the reading of the report failed after its first row, and the verdict that was not there reads cured: %r' % (stood22,)
assert [(x['kind'], x['state'], x['question']) for x in closure.items(r22, source='proof') if x['id'] != wait22['id']] == [('test failed', 'left', FAIL22['test'])], \
    'the item of the test that failed, read before the failure, is not in the ledger: %r' % (closure.items(r22, source='proof'),)
proofrun._items(r22, 'farm', dict(state='done', summary='failed', failed_why=[FAIL22]), cfg22)
came22 = item19(r22, wait22['id'])
assert (came22['state'], came22['after'], came22['closing']['question'], came22['closing'].get('rule_words')) == (
    'note', 'cured', 'is the report of the proof there', 'the report of the proof was read') and len(closure.items(r22, source='proof')) == 2, came22
print('the verdict that came is asked of the report: its path under the run and the digest of the bytes that were read; no version')
# `closing.rule` is not intake's field. Where a tree has it, it is the NAME OF THE PROGRAM that raised a finding, written by the stage of a round
# that closes one, and a reader holds it against that name; a rule's own words under that name would be read as a program that nobody ran. What the
# rule that answered is called in its own words is `closing.rule_words`. So a closing by intake carries NO `closing.rule`: not one of the closings
# that the rows above wrote, in any ledger of this test, with a task named or without, by any of the four places that cure (a rule of the lock; the
# report of the proof that was read; the same test of the proof; the size of the led motion).
cured_by_intake = [(f.parent.name, x['id'], x['closing']) for f in sorted(root.rglob(closure.LEDGER)) for x in json.loads(f.read_text())['items']
                   if x.get('by') == intake.BY and x.get('after') == 'cured' and isinstance(x.get('closing'), dict)]
assert not [c for c in cured_by_intake if 'rule' in c[2]], \
    'a closing by intake carries `closing.rule`, the name of the program that raised a finding: intake does not write it: %r' % ([c for c in cured_by_intake if 'rule' in c[2]][:3],)
words_seen = {str(c[2].get('rule_words')).partition(' on ')[0] for c in cured_by_intake if c[2].get('rule_words')}
assert words_seen >= {'time_ok', 'the report of the proof was read', 'the same test of the proof', 'the size of the led motion in the picture'}, \
    'the row above has not seen a closing of each of the four places that cure: %r' % (sorted(words_seen),)
assert all(str(c[2]['by']).startswith('rule:') and str(c[2]['by'])[5:] != c[2]['rule_words'] for c in cured_by_intake if c[2].get('rule_words')), \
    'where a closing keeps the rule\'s words, `by` names the task and not those words'
print('a closing by intake carries no `closing.rule` (%d closings in %d ledgers): the rule\'s own words are `closing.rule_words`'
      % (len(cured_by_intake), len({c[0] for c in cured_by_intake})))
# What every one of those closings was asked of: at most ONE of version, report, data, and `pin` is the digest of that one. A report and the data
# have their pin; a list of versions has `pins` (each version once) and their fingerprint, or neither; `pins` stands nowhere else. A closing that
# names none of the three is one of the two named cases and no other: the run pins no data (`no_data`), or the shot had no version (MADE UP, above)
def asked_wrong(folder, a):
    named = [k for k in ('version', 'report', 'data') if a.get(k) is not None]
    hexes = lambda v: isinstance(v, str) and len(v) == 64 and not set(v) - set('0123456789abcdef')
    if len(named) > 1:
        return 'it names %s' % ' and '.join(named)
    if set(a) - {'version', 'proof', 'pin', 'report', 'data', 'pins'} - set(intake.ASKED_WORDS):
        return 'a word of its own: %s' % sorted(set(a) - {'version', 'proof', 'pin', 'report', 'data', 'pins'} - set(intake.ASKED_WORDS))
    if named in (['report'], ['data']) and not hexes(a.get('pin')):
        return 'a %s without the digest of it' % named[0]
    if isinstance(a.get('version'), list) and (('pins' in a) != ('pin' in a) or ('pins' in a and (
            sorted(a['pins']) != a['version'] or a['pin'] != lib.fingerprint(a['pins'])))):
        return 'a list of versions whose files and pin do not belong together'
    if 'pins' in a and not isinstance(a.get('version'), list):
        return '`pins` beside what is no list of versions'
    if not named and not (a.get('no_data') and 'pin' not in a) and not (folder == 'no_version' and set(a) == {'version', 'proof'}):
        return 'it names nothing and is none of the two named cases'
    return None
wrong = [(c[0], c[1], asked_wrong(c[0], c[2]['asked_of'])) for c in cured_by_intake if asked_wrong(c[0], c[2]['asked_of'])]
assert not wrong, 'a closing by intake is not asked of one thing: %r' % (wrong[:4],)
forms = {('list' if isinstance(c[2]['asked_of'].get('version'), list) else 'version' if c[2]['asked_of'].get('version') is not None else
          'report' if c[2]['asked_of'].get('report') else 'data' if c[2]['asked_of'].get('data') else 'no data' if c[2]['asked_of'].get('no_data') else 'nothing')
         for c in cured_by_intake}
assert forms == {'list', 'version', 'report', 'data', 'no data', 'nothing'}, 'the row above has not seen a closing of each form: %r' % (sorted(forms),)
print('every closing by intake is asked of one thing (a version, a list of versions, a report, the data), or says that the run pins no data, or names nothing')
print('PASS')
