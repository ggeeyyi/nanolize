# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The rules by which the loop review -> fix -> look again decides, each held by a case just inside the rule and a
case just outside it, with the outcome each must have. Judges, seats and authors are stand-ins (their answers are
made up here); the rules are the tree's own functions. No scheduler runs and no picture is rendered.

  1  the level of a close look (pilots.outcome): a family rejects by a majority of its judges, every family makes
     `address`, one family or the same card item named twice makes `advise`
  2  "worse than before" of an element in two looks (closure.regression): `drop` judges fewer pass AND `drop` more
     reject; an element that covers no pixel any more
  3  what the look at the version that goes on says of the ledger (closure.follow): an open item is taken back only
     by an answer; beside a settled item stands still / cured / unverified, and nothing settled is opened again
  4  the end of the fix stage (Closure.settle_fix): what every family still rejects in the delivered version stands
  5  the count of a look at a finish (closure.finish_count): the default of `closure_drop`
  6  the vote on a fix (sched.fix_verdict) and its refusal by rule (sched.fix_refusal, `fix_keep`)
  7  the density gate of an election (sched.decide, `gate`) and the round-2 guard (sched.seen_less, `r2_keep`)
  8  the owner round (owner_views.checks): the worst answer of the seats is the outcome of a point"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'tests/core'))
from fixture import *

import closure       # noqa: E402
import owner_views   # noqa: E402
import pilots        # noqa: E402

FAMS = ['codex', 'claude']
KIND = 'other'                                  # the general card: an element of no particular kind
ITEMS = [i['id'] for i in pilots.cards()[KIND]['items']]
assert len(ITEMS) >= 2, 'the general card has too few items for this test'
SILENT, NO_ITEM = 'no answer', ''


def element(k, judges=3, frame=10, sides=('finish',)):
    return dict(k=k, kind=KIND, named=KIND, what='element ' + k, source='tag', frame=frame,
                judges=[dict(name='%s_%s_%s%d' % (side, k, f, i), family=f, side=side) for side in sides for f in FAMS for i in range(judges)])


def answer(fail=None):
    """One judge's answer by the card: every item passes; or the judge rejects, naming the item `fail` (NO_ITEM: none)."""
    checks = [dict(id=i, verdict='fail' if i == fail else 'pass', note='it is wrong' if i == fail else 'as it should be') for i in ITEMS]
    return dict(checks=checks, accept='pass' if fail is None else 'fail', reason='looks right' if fail is None else 'it is wrong')


def answers(e, said, side='finish'):
    """{seat: answer} of one side of an element. said: {family: what its judges say, one after the other}: an item of
    the card or NO_ITEM (the judge rejects), SILENT (no answer); the judges it does not list pass the element."""
    got = {}
    for f in FAMS:
        names = [j['name'] for j in e['judges'] if j['family'] == f and j.get('side', 'finish') == side]
        for i, name in enumerate(names):
            what = (list(said.get(f) or []) + [None] * len(names))[i]
            if what != SILENT:
                got[name] = answer(what)
    return got


def look(said, judges=3, frame=10, k='e'):
    e = element(k, judges, frame)
    return pilots.outcome(e, answers(e, said), FAMS)


# ---------------------------------------------------------------- 1. the level of a close look
r = look(dict(codex=[NO_ITEM, NO_ITEM], claude=[NO_ITEM, NO_ITEM]))
assert r['level'] == 'address' and all(v['majority_fail'] for v in r['votes'].values()), 'two of three judges of every family reject: to address'
r = look(dict(codex=[NO_ITEM, NO_ITEM], claude=[NO_ITEM]))
assert r['level'] == 'advise' and [f for f in FAMS if r['votes'][f]['majority_fail']] == ['codex'], 'one family rejects by a majority: a remark'
assert look(dict(codex=[NO_ITEM], claude=[NO_ITEM]))['level'] == 'none', 'one of three in each family is no majority'
assert look(dict(codex=[NO_ITEM], claude=[NO_ITEM]), judges=2)['level'] == 'none', 'half of a family is no majority'
assert look(dict(codex=[NO_ITEM, SILENT], claude=[NO_ITEM, SILENT]), judges=2)['level'] == 'address', 'of the judges that answered, every one rejects'
r = look(dict(codex=[ITEMS[0]], claude=[ITEMS[0]]))
assert r['level'] == 'advise' and len(r['findings']) == 1 and r['findings'][0].startswith(ITEMS[0] + ' (2 of 6 judges)'), 'the same item with two judges: a remark'
r = look(dict(codex=[ITEMS[0]], claude=[ITEMS[1]]))
assert r['level'] == 'none' and r['findings'] == [], 'two judges, two different items, no majority: nothing is handed on'
assert look(dict(codex=[ITEMS[0]]))['level'] == 'none', 'one judge names an item once'
r = look(dict(codex=[SILENT] * 3, claude=[SILENT] * 3))
assert r['level'] == 'none' and r['status'] == 'not examined', 'nobody answered: not examined, never passed'

# ---------------------------------------------------------------- 2. worse than before
six, five, four, three = (look(dict(codex=[NO_ITEM] * a, claude=[NO_ITEM] * b)) for a, b in ((0, 0), (1, 0), (1, 1), (2, 1)))
assert [closure.seats(x) for x in (six, five, four, three)] == [(6, 0), (5, 1), (4, 2), (3, 3)]
assert closure.regression(six, five) is None, 'one judge fewer is chance, with the default of two'
w = closure.regression(six, four)
assert w and w.endswith('passes 4 of 6 judges, before it passed 6 of 6'), w
assert closure.regression(six, four, 2) == w and closure.regression(five, three) and closure.regression(five, four) is None
assert closure.regression(six, five, 1) and closure.regression(six, six, 1) is None, 'drop 1: fewer than before, to the letter'
assert closure.regression(six, four, 3) is None and closure.regression(six, three, 3), 'drop 3: three fewer and three more'
assert closure.regression(six, five, 0) and closure.regression(six, six, 0) is None, 'a drop below one counts as one'
assert closure.regression(four, six) is None and closure.regression(four, four) is None, 'better, or the same, is not worse'
quiet = look(dict(codex=[SILENT], claude=[SILENT]))
assert closure.seats(quiet) == (4, 0) and closure.regression(six, quiet) is None, 'a judge who did not answer makes nothing worse'
nobody = look(dict(codex=[SILENT] * 3, claude=[SILENT] * 3))
assert closure.regression(six, nobody) is None and closure.regression(nobody, three) is None, 'a look nobody answered proves nothing'
gone = dict(nobody, error='the element covers no pixel of the proof frames in its window')
assert closure.regression(six, gone) == 'element e is no longer in the frames it was looked at in'
assert closure.regression(nobody, gone) is None, 'it was not looked at before'
assert closure.regression(six, dict(nobody, error='the frame could not be cut')) is None, 'another failure of the look is not a loss'

# ---------------------------------------------------------------- 3. the look at the version that goes on, in the ledger
WINDOW = [1, 48]
SETTLED = dict(t0='every family rejects it', t1='one family rejects it', t2='every judge passes it', t3='nobody answered',
               t4='seen outside the frames of the plan', t5='the look has no record of it')
OPEN = dict(u0='every judge passes it', u1='nobody answered', u2='every family rejects it', u3='one family rejects it')
SAID = {'every family rejects it': dict(codex=[NO_ITEM, NO_ITEM], claude=[NO_ITEM, NO_ITEM]), 'one family rejects it': dict(codex=[NO_ITEM, NO_ITEM]),
        'every judge passes it': {}, 'nobody answered': dict(codex=[SILENT] * 3, claude=[SILENT] * 3), 'seen outside the frames of the plan': {}}


def ledger_scene(name, fix='S1fix'):
    """A run whose first version S1a left items in the ledger (settled as notes to the author: t*, still open: u*),
    and the look at the version `fix`, which says of each what its key names."""
    r = root / name
    r.mkdir()
    for k in list(SETTLED) + list(OPEN):
        closure.add(r, 'close', 'S1', k, 'element %s: not accepted' % k, level='address', frames=WINDOW, version='S1a')
        if k in SETTLED:
            closure.settle(r, 'close:S1:' + k, 'note', 'triage_S1', 'for the author of the fix')
    recs = {k: look(SAID[what], frame=90 if 'outside' in what else 10, k=k) for k, what in {**SETTLED, **OPEN}.items() if what in SAID}
    write(r / 'pilots.json', dict(looks={fix: dict(close=recs, targets={})}))
    state = pilots.state_file(r, 'S1', fix)
    state.parent.mkdir(parents=True)
    write(state, dict(elements=[dict(k=k, frames=WINDOW) for k in list(SETTLED) + list(OPEN)], targets=[]))
    return r


by_key = lambda r: {x['id'].split(':')[2]: x for x in closure.items(r, 'S1')}
led = ledger_scene('follow')
closure.follow(led, 'S1', 'S1fix')
got = by_key(led)
assert all(got[k]['state'] == 'note' and got[k]['version'] == 'S1a' for k in SETTLED), 'nothing that was settled is opened again, or closed'
assert [got[k].get('after') for k in SETTLED] == ['still', 'still', 'cured', 'unverified', 'unverified', 'unverified'], [got[k].get('after') for k in SETTLED]
assert [got[k].get('after_level') for k in SETTLED] == ['address', 'advise', None, None, None, None]
assert all(got[k]['after_version'] == 'S1fix' for k in SETTLED) and got['t0']['after_passes'] == [2, 4] and got['t2']['after_passes'] == [6, 0]
assert 'outside the frames 1 to 48' in got['t4']['after_why'] and 'nobody answered' in got['t3']['after_why'] and 'no look at it' in got['t5']['after_why']
assert got['u0']['state'] == 'dismissed' and got['u0']['by'] == 'rule' and 'S1fix' in got['u0']['why'], 'the judges answered and do not raise it: taken back'
assert got['u1']['state'] == 'open' and got['u1']['version'] == 'S1a', 'no answer takes nothing back'
assert got['u2']['state'] == 'open' and got['u2']['version'] == 'S1fix' and got['u2']['level'] == 'address', 'raised again: open, on the new version'
assert got['u3']['state'] == 'open' and got['u3']['version'] == 'S1fix' and got['u3']['level'] == 'report'
closure.follow(led, 'S1', 'S1fix')
again = by_key(led)
assert all(again[k] == got[k] for k in list(SETTLED) + ['u1', 'u2', 'u3']) and again['u0']['state'] == 'dismissed', 'the same call again changes none of them'

# ---------------------------------------------------------------- 4. the end of the fix stage
said = []
lock_out = lambda r, tag: str(r / 's' / ('lock_' + tag) / 'work' / 'out')
hook = lambda r: closure.Closure(dict(CFG=dict(closure='act'), RUN=r, log=lambda *a: said.append(a)))
hook(led).settle_fix(dict(shots=dict(S1=dict(dir=lock_out(led, 'S1fix'), fix='accepted'))), dict(S1=dict(dir=lock_out(led, 'S1a'))))
got = by_key(led)
for k in ('t0', 'u2'):
    assert got[k]['state'] == 'left' and got[k]['by'] == 'closure' and 'every family still reject it in the delivered version S1fix' in got[k]['why'], got[k]
assert [got[k]['state'] for k in ('t1', 't2', 't3', 't4', 't5')] == ['note'] * 5, 'one family, a cure and a look that proves nothing settle nothing here'
assert [got[k]['state'] for k in ('u0', 'u1', 'u3')] == ['dismissed', 'open', 'open']
kept = ledger_scene('kept', fix='S1a')        # no fix was kept: the delivered version is the one the notes were raised on
closure.follow(kept, 'S1', 'S1a')
hook(kept).settle_fix(dict(shots=dict(S1=dict(dir=lock_out(kept, 'S1a'), fix='not better: kept the version before the fix'))),
                      dict(S1=dict(dir=lock_out(kept, 'S1a'))))
got = by_key(kept)
assert all(got[k]['state'] == 'left' and 'no fix was kept (not better: kept the version before the fix)' in got[k]['why'] for k in SETTLED), got['t2']
assert all('after' not in got[k] for k in SETTLED), 'no second look: nothing says cured'

# ---------------------------------------------------------------- 5. the count of a look at a finish
stand_in = {}
pilots.checked_ballot = lambda run_, name, prompt, pictures, schema, model: stand_in.get(name)     # the seats of this look are stand-ins


def finish(rejecting, cfg):
    """Six judges saw the file as it was and pass it; six saw the finish and `rejecting` of them reject it."""
    e = dict(element('f', sides=('finish', 'asis')), picture=str(root / 'finish.png'), control=str(root / 'asis.png'))
    stand_in.clear()
    stand_in.update(answers(e, {}, 'asis'))
    stand_in.update(answers(e, dict(codex=[NO_ITEM] * (rejecting - rejecting // 2), claude=[NO_ITEM] * (rejecting // 2))))
    after, control, worse, waiting = closure.finish_count(root, dict(cfg, fable=True), dict(elements=[e]))
    assert closure.seats(control['f']) == (6, 0) and closure.seats(after['f']) == (6 - rejecting, rejecting) and waiting == 0
    return worse


assert finish(1, {}) == [] and finish(0, {}) == [], 'one judge fewer than in the file as it was: chance'
assert finish(2, {}) == ['element f passes 4 of 6 judges, before it passed 6 of 6'], 'two fewer and two more: the finish made it worse'
assert finish(1, dict(closure_drop=1)) and finish(2, dict(closure_drop=3)) == [] and finish(3, dict(closure_drop=3)), 'the key moves the rule'

# ---------------------------------------------------------------- 6. the vote on a fix, and its refusal by rule
s = module()
seat = lambda x, flip=False: (dict(better=x, reason='r'), flip)                  # 'R': the fix, when the seat was not flipped
ok, words, v = s.fix_verdict([seat('R'), seat('R'), seat('L')])
assert ok is True and words == 'accepted' and list(v) == [1, 2, 0]
ok, words, v = s.fix_verdict([seat('R'), seat('L')])
assert ok is False and words == 'not better: kept the version before the fix' and list(v) == [1, 1, 0], 'a tie keeps the version before the fix'
assert s.fix_verdict([seat('R'), seat('L'), seat('tie')])[0] is False and s.fix_verdict([seat('R'), seat('tie'), seat('tie')])[0] is True
assert s.fix_verdict([seat('L'), seat('L'), seat('R')])[0] is False
assert s.fix_verdict([seat('L', True), seat('L', True), seat('R', True)])[:2] == (True, 'accepted'), 'a flipped seat names the fix on the left'
assert s.fix_verdict([(None, False), (None, False)])[:2] == (False, 'no valid ballots: kept original')
same = (dict(better='tie', reason='the same picture', identical=True), False)
assert s.fix_verdict([same, same])[:2] == (False, 'the same pictures as before the fix: kept the version before the fix')

RULES = ('rule_one', 'rule_two')


def lock(failed=(), pieces=10, see=None, errors=()):
    return dict(check=dict(rules_failed=sorted(failed), rules={k: k not in failed for k in RULES}, must_see=dict(see or {}), errors=list(errors),
                           visible=dict(pieces_ge_64px=pieces)))


assert s.fix_refusal(lock(), lock()) is None
assert s.fix_refusal(lock(['rule_one']), lock(['rule_one'])) is None, 'a rule that failed before the fix is not new'
assert s.fix_refusal(lock(), lock(['rule_one'])) == "newly failed rules ['rule_one']"
assert s.fix_refusal(lock(['rule_one']), lock(['rule_one', 'rule_two'])) == "newly failed rules ['rule_two']"
assert s.fix_refusal(lock(['rule_one']), lock(['rule_two'])) == "newly failed rules ['rule_two']", 'curing one rule does not pay for another'
assert s.fix_refusal(lock(see=dict(P=.5)), lock(see=dict(P=.001))) is None
assert s.fix_refusal(lock(see=dict(P=.5)), lock(see=dict(P=.0009))) == "newly failed rules ['must_see:P']"
assert s.fix_refusal(lock(see=dict(P=.5)), lock()) == "newly failed rules ['must_see:P']", 'what the check no longer measures counts as failed'
assert s.fix_refusal(lock(), lock(errors=['render: no frame'])) == "newly failed rules ['check:render']"
less = lock()
del less['check']['rules']['rule_two']
assert s.fix_refusal(lock(), less) == "newly failed rules ['rule_two']"
assert s.fix_refusal(lock(pieces=10), lock(pieces=9)) is None and s.fix_refusal(lock(pieces=100), lock(pieces=90)) is None
assert s.fix_refusal(lock(pieces=10), lock(pieces=8)) == 'fewer things in the frame (8 visible pieces, before 10)'
assert s.fix_refusal(lock(pieces=100), lock(pieces=89)) == 'fewer things in the frame (89 visible pieces, before 100)'
assert s.fix_refusal(lock(pieces=0), lock(pieces=0)) is None and s.fix_refusal(lock(pieces=10), lock(pieces=12)) is None

# ---------------------------------------------------------------- 7. the density gate, the round-2 guard
first, second = dict(check=dict(rules_failed=[])), dict(check=dict(rules_failed=[]))


def election(dense, seats=20):
    """Every seat finds the first version the better frame; `dense` of them find more things and finer detail in the second."""
    its = [(dict(better_frame='L', more_things='R' if i < dense else 'L', finer_detail='R' if i < dense else 'L', reason='r'), False, 'f%d' % i, 'frame')
           for i in range(seats)]
    win, why, _ = s.decide(first, second, its, [('tie', False)])
    return 'second' if win is second else 'first', why


assert election(14) == ('second', 'density gate: more things and finer detail'), 'seven tenths on both questions: density decides against the frame'
assert election(13) == ('first', 'better frame (whole frames)'), 'below the gate the better frame decides'
assert election(7, 10) == ('second', 'density gate: more things and finer detail') and election(6, 10) == ('first', 'better frame (whole frames)')
assert election(4, 4)[0] == 'second' and election(3, 3) == ('first', 'better frame (whole frames)'), 'fewer than four votes open no gate'

views = lambda pieces, share: dict(S1=dict(packages=dict(PKG=dict(pieces_ge_64px=pieces, pixel_share=share))))
assert s.seen_less(views(10, .5), views(8, .4), 'PKG')[0] is False, 'eight tenths of both witnesses: kept'
refuse, ev = s.seen_less(views(10, .5), views(7, .39), 'PKG')
assert refuse is True and ev['fell'] == ['pieces', 'share'], ev
assert s.seen_less(views(10, .5), views(7, .4), 'PKG') == (False, dict(ev, share=.4, fell=['pieces'])), 'one witness alone refuses nothing'
assert s.seen_less(views(10, .5), views(8, .39), 'PKG')[0] is False and s.seen_less(views(100, .5), views(79, .39), 'PKG')[0] is True

# ---------------------------------------------------------------- 8. the owner round: the worst answer is the outcome
owner_views._pair = lambda folder, place, before_, after_: [(root / 'original.png', 'ORIGINAL.png'), (root / 'trial.png', 'TRIAL.png')]   # not the subject here


def owner_round(points):
    """points: what each seat of each point answers (None: no valid answer). Returns the outcome of each point."""
    todo = [dict(id='p%d' % n, shot='S1', n=n, place=dict(shot='S1', frames=[n + 1]), question='Is point %d cured?' % n,
                 seats=[dict(name='seat%d' % i, model=FAMS[i % 2]) for i in range(len(said_))]) for n, said_ in enumerate(points)]

    def ask(jobs):
        out = {}
        for name, prompt, pics, schema, model in jobs:
            n, i = (int(x) for x in name.split('_')[1:])
            if points[n][i] is not None:
                out[name] = dict(outcome=points[n][i], reason='the seat says: ' + points[n][i], render='yes')
        return out
    res = owner_views.checks(root / 'owner', 1, todo, dict(S1='before'), dict(S1='after'), lambda name, **kw: '%s %s' % (name, sorted(kw.items())), ask)
    return [res['p%d' % n]['outcome'] for n in range(len(points))]


assert owner_round([['cured', 'cured'], ['cured', 'still there'], ['cured', None], ['still there', 'worse'], ['cured', 'unverified'], ['cured'], []]) == [
    'cured', 'still there', 'unverified', 'worse', 'unverified', 'cured', 'unverified'], 'every seat must see the cure'
assert owner_round([['still there', 'cured'], ['worse', 'cured'], [None, None]]) == ['still there', 'worse', 'unverified'], 'whichever seat says it'
print('PASS')
