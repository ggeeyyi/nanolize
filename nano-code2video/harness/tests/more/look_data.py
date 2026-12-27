# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The look at the motion before it is fixed (config `motion_look`), mode `act` at station `data`: a finding that only
the simulation can cure, named before the data is fixed, becomes an order to one more simulation session; its
revision replaces the candidate only through the lane's own admission and the ledger's closing standard. Stand-in
sessions and seats; the programs, the scheduler's runs of them and the views are real (_look_plug.py).

1. Cured: the seat names a small swing; the revision lets the weight go from further out; the scheduler runs it twice
   (the lane's admission); the look is made again with the same rows; two seats that did not make the change say
   cured and the weight's numbers changed. The revision is the data of the scene: every session, lock and finish
   after stage 2 is given it, the locks say they were built from it, the film is delivered, and nothing was
   reopened. The ledger's item is closed on evidence, with the question, the seats, the author and the margin.
   Killed three times inside the round and started again: no session, run, view or seat a second time.
2. Not kept, the candidate stays as it was, and the item stays open with its reason:
   same      the revision hands in the program it was given (the bytes of before)            -> unverified
   clock     the revision does not pass the scheduler's two runs                              -> unverified
   none      the revision hands in no program                                                 -> unverified
   arm       the seats say cured, and the numbers of the thing are those of before            -> unverified
   one       one of the two seats cannot tell                                                 -> unverified
   silent    one of the two seats does not answer                                             -> unverified
   still     a seat says still there                                                          -> still
   worse     a seat says worse                                                                -> worse
   rest      every order cured, and something else of the motion is worse                     -> worse
   other     every order cured, and a seat finds the other shot the data leads worse          -> worse
3. A finding that the simulation cannot cure (the plan's, the set's, the shot author's) is no order: no session.
4. `motion_look_rounds: 0` orders nothing.
5. The revision moves every shot the data leads: each of them is put to two seats, with an order or without. No
   verdict is never a pass: a shot of which a seat leaves no answer or cannot tell (both seats silent; both cannot
   tell; one says no and one cannot tell; the shot with the order, cured, and one cannot tell of the rest) is
   viewed, not judged: an open item of the ledger (changed by the look's revision, not judged at the look); the
   revision is kept, and nothing says of that shot that nothing got worse.
6. Two rounds, both kept: an answer belongs to the version it was asked of. The cure of round 1 was asked of
   sim_look1; sim_look2 goes on; the item of round 1 stands open and says so, with no cure and no fact line.
7. A failure inside the look after a kept round: what stood before the look is what goes on (the first candidate,
   the candidates and the runs as they were), the ledger holds no cure and no fact line, every item of the look is
   open and says that the look ended without a verdict, and so does the record."""
import _look as L
from _look import rj

base = L.root('look_data')
print(base, flush=True)
plug = dict(findings=dict(data=[L.DATA_FINDING]), triage='no fault')
V = ['mlookv1_data_S1_codex1', 'mlookv1_data_S1_codex2']
V2 = ['mlookv1_data_S2_codex1', 'mlookv1_data_S2_codex2']         # the other shot the same data leads: no order, the same two seats

# ---------------------------------------------------------------- 1. cured before the data is fixed
run = base / 'cured'
L.killed(run, L.ON, plug, 'sim_look1')
assert not (run / 'data/choice.json').exists()
first = L.tasks(run)
L.killed(run, L.ON, plug, 'simrun_look1')
L.killed(run, L.ON, plug, V[0])
first.update({n: t for n, t in L.tasks(run).items() if n not in first})
L.killed(run, L.ON, plug, 'before_3-look')
t = L.tasks(run)
assert all(t[n] == first[n] for n in first) and not list((run / 's').glob('*.old*')), [n for n in first if t[n] != first[n]]
assert sorted(n for n in t if L.mine(n)) == sorted(['look_sim_a_S1', 'look_sim_a_S2', 'mlook_sim_a_S1_codex', 'mlook_sim_a_S2_codex', 'sim_look1', 'simrun_look1',
                                                    'look_sim_look1_S1', 'look_sim_look1_S2'] + V + V2), sorted(n for n in t if L.mine(n))
c = rj(run / 'data/choice.json')
rows = {r['name']: r for r in c['candidates']}
assert c['chosen'] == 'sim_look1' and sorted(rows) == ['sim_a', 'sim_look1'] and rows['sim_look1']['revision_of'] == 'sim_a' and rows['sim_look1']['ok'], c
assert L.made(c['pin']) == rows['sim_look1']['pin'] != rows['sim_a']['pin'] and c['pin']['simulate.py'] == L.sha(run / 's/simrun_look1/work/out/simulate.py'), c['pin']
assert c == rj(run / 'stage/2-build.json')['data']
assert 'A0 = 0.8' in (run / 'data/chosen/simulate.py').read_text() and L.sha(run / 'data/chosen/simulate.py') == c['pin']['simulate.py'] == L.sha(run / 'hand/simulate.py')
k = c['look']
assert k['mode'] == 'act' and k['looked_at'] == 'sim_a' and k['chosen'] == 'sim_look1' and k['findings'] == ['data1'] and k['kept'] == [1], k
rnd = k['rounds'][0]
assert rnd['kept'] and rnd['orders'] == ['data1'] and rnd['session'] == 'sim_look1' and rnd['simrun'] == 'simrun_look1' and rnd['admission'] == dict(ok=True, why=None), rnd
assert rnd['outcomes']['data1']['outcome'] == 'cured' and rnd['outcomes']['data1']['margin'] == {'asked': 2, 'for': 2, 'against': 0, 'flip': 1} and rnd['rest'] == [], rnd
assert rnd['else'] == dict(said_of=['S1', 'S2'], not_judged=[], same_pictures=[]), rnd['else']       # both shots changed; both were put to seats and answered
p2 = (run / 's' / V2[0] / 'PROMPT.md').read_text()
assert 'None was stated for this shot' in p2 and not __import__('re').search(r'^V\d+  ', p2, __import__('re').M) and '`rest`' in p2, p2[-2500:]
assert sorted(p.name for p in (run / 's' / V2[0] / 'work').glob('*.png')) == ['AFTER_bursts1.png', 'AFTER_strip.png', 'BEFORE_bursts1.png', 'BEFORE_strip.png']
# the revision session got the program that was about to be taken, the orders and what the look saw; its text is the simulation's role and the look's
given = L.folder(run / 's/sim_look1/inputs/out')
assert given['simulate.py'] == rows['sim_a']['pin']['simulate.py'] and {'ORDERS.md', 'look/S1_strip.png', 'look/S1_bursts1.png', 'look/S1_look.json'} <= set(given), sorted(given)
orders = (run / 's/sim_look1/inputs/out/ORDERS.md').read_text()
assert L.SMALL in orders and L.DATA_FINDING['ask'] in orders and L.DATA_FINDING['question'] in orders and 'own_travel' in orders, orders
text = (run / 's/sim_look1/PROMPT.md').read_text()
assert 'ORDERS.md' in text and 'ORDERS_DONE.md' in text and text.count('ORDERS_DONE.md') >= 1 and '@' not in text.split('ORDERS.md')[0][-200:], text[-2500:]
# the second look shows the rows of the first: the same things, frames and places
k0, k1 = rj(run / 's/look_sim_a_S1/work/out/check/look.json'), rj(run / 's/look_sim_look1_S1/work/out/check/look.json')
same = lambda b: (b['row'], b['thing'], b['frames'], b['cut'])
assert [same(b) for b in k1['bursts']] == [same(b) for b in k0['bursts']] and k1['pin'] == rows['sim_look1']['pin'] and k0['pin'] == rows['sim_a']['pin']
travel = lambda k: next(x for x in k['things'] if x['name'] == 'RIG_bob')['own']['travel']
assert travel(k1) > 1.3 * travel(k0), (travel(k0), travel(k1))
vp = (run / 's' / V[0] / 'PROMPT.md').read_text()
assert L.DATA_FINDING['question'] in vp and 'numbers before' in vp and 'numbers after' in vp and 'did not change' not in vp.split('The problems:')[1], vp[-2500:]
assert sorted(p.name for p in (run / 's' / V[0] / 'work').glob('*.png')) == ['AFTER_bursts1.png', 'AFTER_strip.png', 'BEFORE_bursts1.png', 'BEFORE_strip.png']
# the record and the ledger: closed on evidence, by two seats that are not the author
rec = L.record(run, 'data')
f = rec['findings'][0]
assert rec['chosen'] == 'sim_look1' and f['cured'] and f['open_reason']['class'] == 'unverified' and f['round']['outcome'] == 'cured' and not f['unchanged'], f
cl = f['cure']
assert cl['question'] == L.DATA_FINDING['question'] and cl['answer'] == 'cured' and cl['by'] == V and cl['author'] == 'sim_look1', cl
assert cl['asked_of'] == dict(version='sim_look1', proof='s/look_sim_look1_S1/work/out/check/look.json', frames=[1, 12]) and cl['margin']['flip'] == 1, cl
it = L.items(run)['look:S1:data1']
# a cure on the blockout closes nothing: the item is open, with the record of the cure and the numbers of before and after, until a locked shot is looked at
assert it['state'] == 'open' and it['by'] is None and 'after' not in it and 'closing' not in it and it['cure'] == cl and it['handed'] == 'sim_look1', it
assert it['open_reason'] == dict({'class': 'unverified'}, needs=[], detail=f['open_reason']['detail']) and '2 of 2 seats' in it['open_reason']['detail'], it['open_reason']
assert 'own_travel' in it['fact'] and 'sim_look1' in it['fact'] and 'before {' in it['fact'] and 'after {' in it['fact'], it['fact']
assert it['reach'] == 'data' and it['history'] == [] if 'history' in it else True
print('1a ok: the revision is admitted, looked at again, found cured by two seats and taken; the item stays open for the locked shot; killed three times, nothing twice', flush=True)

L.ended(run, L.ON, plug)
t = L.tasks(run)
pin = c['pin']
got = L.given(run)
before = {n for n in got if t[n]['born'] <= t['simrun_look1']['born']}
late = sorted(set(got) - before - {n for n in got if L.mine(n)})
assert late and all(got[n] == pin for n in late), {n: got[n] == pin for n in late}
assert any(n.startswith('lock_') for n in late) and any(n.startswith('S1') for n in late), late
for n in t:
    if n.startswith('lock_'):
        assert rj(run / 's' / n / 'work/out/check/check.json')['data']['pin'] == pin, n
assert rj(run / 'data/choice.json') == c and (run / 'stage/7-film.json').exists()
assert not any(n.startswith(('sim_re', 'simrun_re', 'relock')) for n in t) and 'reopen' not in rj(run / 'stage/2-build.json')
# the ledger's own triage seat was asked the finding on the locked shot, with the numbers, and its answer settles it
end = L.items(run)['look:S1:data1']
assert end['state'] == 'dismissed' and end['by'] == 'triage_S1' and end['cure'] == cl and end['reach'] == 'data', end
asked = (run / 's/triage_S1/PROMPT.md').read_text()
assert L.SMALL in asked and 'Before this shot was built the motion was revised for this (sim_look1)' in asked and 'own_travel' in asked, asked[-3000:]
d = rj(run / 'delivery.json') if (run / 'delivery.json').exists() else {}
print('1b ok: every task after the round was given the revision (%d of them), the locks were built from it, the film is delivered, the item is closed by the look at the locked shot'
      % len(late), flush=True)

# ---------------------------------------------------------------- 2. not kept
CASES = dict(
    same=(dict(sim='same'), 'unverified', 'the bytes of the version before'),
    clock=(dict(sim='clock'), 'unverified', 'did not pass the scheduler\'s runs'),
    none=(dict(sim='none'), 'unverified', 'no out/simulate.py that compiles'),
    arm=(dict(sim='arm'), 'unverified', 'no order was found cured'),
    one=(dict(verdict=dict(data=dict(seats={V[1]: dict(outcomes='cannot tell')}))), 'unverified', 'no order was found cured'),
    silent=(dict(verdict=dict(data=dict(seats={V[1]: dict(silent=True)}))), 'unverified', 'no order was found cured'),
    still=(dict(verdict=dict(data=dict(seats={V[1]: dict(outcomes='still there')}))), 'still', 'no order was found cured'),
    worse=(dict(verdict=dict(data=dict(seats={V[0]: dict(outcomes='worse')}))), 'worse', 'worse after the revision: data1'),
    rest=(dict(verdict=dict(data=dict(seats={V[1]: dict(rest='yes')}))), 'worse', 'something else of the motion'),
    other=(dict(verdict=dict(data=dict(seats={V2[1]: dict(rest='yes')}))), 'worse', 'something else of the motion (%s' % V2[1]))
ref = None
for name, (more, cls, why) in CASES.items():
    run = base / name
    L.killed(run, L.ON, dict(plug, **more), 'before_3-look')
    c = rj(run / 'data/choice.json')
    rows = {r['name']: r for r in c['candidates']}
    assert c['chosen'] == 'sim_a' and sorted(rows) == ['sim_a'] and L.made(c['pin']) == rows['sim_a']['pin'], (name, c['chosen'], sorted(rows))
    ref = ref or L.made(c['pin'])
    assert L.made(c['pin']) == ref and 'A0 = 0.8' not in (run / 'data/chosen/simulate.py').read_text(), name
    k = c['look']
    rnd = k['rounds'][0]
    assert k['chosen'] == 'sim_a' and k['kept'] == [] and not rnd['kept'] and why in rnd['why'], (name, rnd)
    f = L.record(run, 'data')['findings'][0]
    assert not f.get('cured') and 'cure' not in f and f['open_reason']['class'] == cls and f['open_reason']['needs'] == ['data:bob'] and 'round 1' in f['open_reason']['detail'], (name, f)
    it = L.items(run)['look:S1:data1']
    assert it['state'] == 'open' and it['open_reason'] == f['open_reason'] and it['handed'] == 'sim_look1' and 'cure' not in it and 'fact' not in it and 'after' not in it, (name, it)
    t = L.tasks(run)
    assert ('simrun_look1' in t) == (name != 'none') and (V[0] in t) == (name in ('arm', 'one', 'silent', 'still', 'worse', 'rest', 'other')), (name, sorted(n for n in t if L.mine(n)))
    assert L.record(run, 'data').get('not_judged') is None and not [i for i in L.items(run) if 'changed' in i], name      # a revision that is not kept changed nothing that goes on
    if name == 'arm':
        assert f['unchanged'] is True and f['round']['outcome'] == 'unverified' and 'did not change' in f['round']['why'], f
        assert rnd['outcomes']['data1']['margin'] == {'asked': 2, 'for': 2, 'against': 0, 'flip': 2} or rnd['outcomes']['data1']['margin']['for'] == 2, rnd
        assert 'its motion did not change' in (run / 's' / V[0] / 'PROMPT.md').read_text()
    if name in ('one', 'silent'):
        assert rnd['outcomes']['data1']['margin'] == {'asked': 2, 'for': 1, 'against': 0, 'flip': 1}, rnd
    if name == 'silent':                                # the seat left no answer: it was asked, and it is counted as asked
        assert not (run / 's' / V[1] / 'work/answer.json').exists() and (run / 's' / V[0] / 'work/answer.json').exists(), name
        assert rnd['outcomes']['data1']['outcome'] == 'unverified' and rnd['else'] == dict(said_of=['S2'], not_judged=['S1'], same_pictures=[]), rnd
    if name == 'other':                                 # the order is cured by both seats; the other shot is worse: the whole revision is lost
        assert rnd['outcomes']['data1']['outcome'] == 'cured' and rnd['outcomes']['data1']['margin']['for'] == 2 and len(rnd['rest']) == 1, rnd
    if name == 'clock':
        assert rnd['admission']['ok'] is False and rnd['admission']['why'], rnd
    print('2 ok: %-5s -> the candidate stays, the item is open: %s (%s)' % (name, cls, rnd['why'][:90]), flush=True)

# ---------------------------------------------------------------- 3. what the simulation cannot cure is no order
run = base / 'others'
others = [dict(L.PLAN_FINDING, thing='RIG_bob'), dict(problem='The weight is too small for its string.', thing='RIG_bob', frames=[1, 12], owner='set', ask='A weight of 0.25 m.',
                                                      question='Is the weight larger?'),
          dict(problem='The frame is dark.', thing='frame', frames=[], owner='later', ask='More light.', question='Is the frame brighter?')]
L.killed(run, L.ON, dict(findings=dict(data=others)), 'before_3-look')
c = rj(run / 'data/choice.json')
assert c['chosen'] == 'sim_a' and c['look']['rounds'] == [] and c['look']['findings'] == ['data1', 'data2', 'data3'], c['look']
assert not any(n.startswith(('sim_look', 'mlookv')) for n in L.tasks(run))
assert [it['reach'] for _, it in sorted(L.items(run).items())] == ['plan', 'set', 'shot'] and all(it['state'] == 'open' for it in L.items(run).values())
assert all(it['open_reason']['class'] == 'upstream_not_offered' for it in L.items(run).values())
print('3 ok: findings of the plan, the set and the shot are on record with their owners; no session was ordered', flush=True)

# ---------------------------------------------------------------- 4. no rounds
run = base / 'norounds'
L.killed(run, dict(L.ON, motion_look_rounds=0), plug, 'before_3-look')
c = rj(run / 'data/choice.json')
assert c['chosen'] == 'sim_a' and c['look']['rounds'] == [] and not any(n.startswith('sim_look') for n in L.tasks(run))
print('4 ok: motion_look_rounds 0 orders nothing', flush=True)

# ---------------------------------------------------------------- 5. a changed shot that was not judged
# No verdict is never a pass: a seat that leaves no answer and a seat that cannot tell say nothing of the shot.
UNJUDGED = dict(silent=({V2[0]: dict(silent=True), V2[1]: dict(silent=True)}, 'S2'),                  # both seats of the shot without an order leave no answer
                cannot=({V2[0]: dict(rest='cannot tell'), V2[1]: dict(rest='cannot tell')}, 'S2'),     # both cannot tell
                one=({V2[1]: dict(rest='cannot tell')}, 'S2'),                                         # one says no, the other cannot tell
                order=({V[1]: dict(rest='cannot tell')}, 'S1'))                                        # the shot WITH the order: cured by both, one cannot tell of the rest
for name, (seats, sid) in UNJUDGED.items():
    run = base / ('unjudged_' + name)
    out = L.killed(run, L.ON, dict(plug, verdict=dict(data=dict(seats=seats))), 'before_3-look')
    c = rj(run / 'data/choice.json')
    rnd = c['look']['rounds'][0]
    other = 'S1' if sid == 'S2' else 'S2'
    assert c['chosen'] == 'sim_look1' and rnd['kept'] and rnd['else'] == dict(said_of=[other], not_judged=[sid], same_pictures=[]), (name, c['chosen'], rnd)
    assert rnd['outcomes']['data1']['outcome'] == 'cured' and rnd['outcomes']['data1']['margin']['for'] == 2 and rnd['rest'] == [], (name, rnd)
    rec = L.record(run, 'data')
    key = 'look:%s:data_changed1' % sid
    assert rec['not_judged'] == [dict(shot=sid, key='data_changed1', round=1, version='sim_look1', id=key)], (name, rec.get('not_judged'))
    it = L.items(run)
    assert sorted(it) == sorted(['look:S1:data1', key]), (name, sorted(it))
    x = it[key]
    assert x['state'] == 'open' and x['kind'] == 'motion' and x['reach'] == 'data' and x['reach_by'] == 'look' and x['handed'] == 'sim_look1' and 'cure' not in x, (name, x)
    assert x['open_reason'] == dict({'class': 'unverified'}, needs=[], detail="changed by the look's revision, not judged at the look (round 1, version sim_look1)"), (name, x['open_reason'])
    assert 'sim_look1' in x['text'] and 'not judged' in x['text'] and x['question'] and x['verify_by']['shot'] == sid, (name, x)
    said = [ln for ln in out.splitlines() if 'motion look: round 1 kept' in ln]
    assert len(said) == 1 and 'whether something else got worse was answered for %s;' % other in said[0] and 'viewed, not judged: %s' % sid in said[0], (name, said)
    assert it['look:S1:data1']['cure']['asked_of']['version'] == 'sim_look1' and 'S2' not in it['look:S1:data1']['fact'], (name, it['look:S1:data1'])
    answers = {n: rj(run / 's' / n / 'work/answer.json').get('rest') if (run / 's' / n / 'work/answer.json').exists() else None for n in V + V2}
    assert all(answers[n] == (None if w.get('silent') else w['rest']) for n, w in seats.items()) and all(answers[n] == 'no' for n in answers if n not in seats), (name, answers)
    print('5 ok: %-6s -> the shot %s is viewed, not judged: an open item of the ledger; the revision is kept; nothing says of it that nothing got worse (the seats: %s)'
          % (name, sid, ', '.join('%s %s' % (n.split('_', 2)[2], answers[n] or 'no answer') for n in sorted(answers))), flush=True)

# ---------------------------------------------------------------- 6. two rounds: a cure is of the version it was asked of
second = dict(problem='The swing stops too early.', thing='frame', frames=[], owner='data', ask='Let it swing on to the last frame.',
              question='Does the weight still swing in the last frames?')
two = dict(findings=dict(data=[L.DATA_FINDING, second]), verdict=dict(data=dict(outcomes=['cured', 'still there'])), triage='no fault')
run = base / 'two'
L.killed(run, dict(L.ON, motion_look_rounds=2), two, 'before_3-look')
c = rj(run / 'data/choice.json')
assert c['chosen'] == 'sim_look2' and c['look']['kept'] == [1, 2] and [r['name'] for r in c['candidates']] == ['sim_a', 'sim_look1', 'sim_look2'], c['look']
rec = L.record(run, 'data')
f1, f2 = rec['findings']
assert rec['chosen'] == 'sim_look2' and not f1['cured'] and 'cure' not in f1 and f1['cure_not_carried']['asked_of']['version'] == 'sim_look1', f1
assert f2['cured'] and f2['cure']['asked_of']['version'] == 'sim_look2', f2
it = L.items(run)
a, b = it['look:S1:data1'], it['look:S1:data2']
assert a['state'] == 'open' and 'cure' not in a and 'fact' not in a and a['handed'] == 'sim_look1' and a['open_reason']['class'] == 'unverified', a
assert a['open_reason']['detail'] == 'round 1: 2 of 2 seats found it cured on the revision sim_look1; sim_look2 goes on, and this question was not asked of it', a['open_reason']
assert b['state'] == 'open' and b['cure']['asked_of']['version'] == 'sim_look2' == b['handed'] and '(sim_look2)' in b['fact'] and 'sim_look1' not in b['fact'], b
print('6 ok: the cure of round 1 was asked of sim_look1; sim_look2 goes on: that item stands open and says so; the cure of round 2 names sim_look2', flush=True)

# ---------------------------------------------------------------- 7. a failure inside the look after a kept round
for name, fail in (('material', dict(station='data', round=2)), ('ends', dict(station='data'))):
    run = base / ('fail_' + name)
    out = L.killed(run, dict(L.ON, motion_look_rounds=2), dict(two, fail=dict(fail, **{'in': name})), 'before_3-look')
    assert 'motion look at station data left out' in out and 'planted by the test' in out, out[-3000:]
    c = rj(run / 'data/choice.json')
    assert c['chosen'] == 'sim_a' and [r['name'] for r in c['candidates']] == ['sim_a'] and L.made(c['pin']) == ref, (name, c['chosen'], [r['name'] for r in c['candidates']])
    assert 'A0 = 0.8' not in (run / 'data/chosen/simulate.py').read_text() and L.sha(run / 'data/chosen/simulate.py') == c['pin']['simulate.py'], name
    assert c['look']['ended'] == 'without a verdict' and c['look']['chosen'] == 'sim_a' and 'planted by the test' in c['look']['why'], c['look']
    rec = L.record(run, 'data')
    assert rec['ended'] == 'without a verdict' and rec['chosen'] == 'sim_a' and 'planted by the test' in rec['failure'], rec
    assert rec['rounds'] and not any(r['kept'] for r in rec['rounds']) and rec['rounds'][0]['voided'] is True and rec.get('not_judged') is None, rec['rounds']
    it = L.items(run)
    assert sorted(it) == ['look:S1:data1', 'look:S1:data2'], sorted(it)
    for fid, x in it.items():
        f = next(f for f in rec['findings'] if f['id'] == fid)
        assert x['state'] == 'open' and 'cure' not in x and 'fact' not in x and 'cure' not in f and not f.get('cured'), (name, x)
        assert x['open_reason'] == f['open_reason'] and x['open_reason']['class'] == 'unverified', (name, x['open_reason'])
        assert 'the look ended without a verdict' in x['open_reason']['detail'] and 'sim_a is in use, as before the look' in x['open_reason']['detail'], x['open_reason']
    print('7 ok: %-8s fails inside the look after a kept round -> sim_a is the data, the ledger has no cure and no fact line, every item says how the look ended' % name, flush=True)
print('look_data ok')
