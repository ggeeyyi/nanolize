# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The look at the motion before it is fixed (config `motion_look`), mode `act` at station `plan`: what only the plan
can cure (a size in the frame, a framing), named on the lead's blockout before anything is built on it, becomes an
order to one more session of the lead; its revision replaces the plan only through the same hand-over check and
previs, a second look, and the ledger's closing standard. Stand-in sessions and seats; the programs and the views
are real (_look_plug.py).

1. Cured: the contract names the weight as a target of 400,000 px of a 3840 frame; the program measures less on the
   blockout and states it without a seat; the lead's revision uses a longer lens; the program's number now meets the
   contract and two seats that did not make the change say cured. The revision is the plan of the scene: hand/ holds
   it, the stage record names its session, every session after it is given it. At station `data` the program finds
   the target large enough: nothing is stated there.
2. Not kept, and hand/ is the first plan again, byte for byte:
   same      the seats say cured, and the program's number still does not meet the contract   -> still
   shots     the revision changes the length of a shot the data leads                         -> unverified
   unled     the revision takes a shot out of the shots the data leads                        -> unverified
   broken    the revision does not pass the hand-over                                         -> unverified
   worse     a seat says worse                                                                -> worse
   other     the order is cured, and a seat finds the other shot the data leads worse         -> worse
   fail      something inside the look fails after the revision was handed over               -> unverified
   late      the round is KEPT (two seats say cured), then the last step of the look fails    -> unverified
   The scene goes on with the first plan; at station `data` the program finds the same thing again and states it
   once: it is the item of station `plan`, not a second one.
   After a failure inside the look the record says that the look ended without a verdict and the item says so;
   the simulation is given the first plan and the stage record names the first lead. After a failure that
   follows a kept round the note of the stage is the first plan's again (no `motion_look` in it), the round is
   voided, and the ledger has no cure and no fact line.
3. A finding of the data named at station `plan` is no order to the lead (the simulation is still to come): it is
   on record and no session is ordered.
4. Kept, and the other shot the plan's revision changed was not judged (its two seats cannot tell whether
   something of it got worse): the revision is the plan, and that shot is an open item of the ledger."""
import _look as L
from _look import rj

base = L.root('look_plan')
print(base, flush=True)
config = dict(L.BASE, **L.TARGETS, motion_look='act', motion_look_at=['plan', 'data'])
plug = dict(target=400000, findings=dict(plan=[L.PLAN_FINDING]))
V = ['mlookv1_plan_S1_codex1', 'mlookv1_plan_S1_codex2']
V2 = ['mlookv1_plan_S2_codex1', 'mlookv1_plan_S2_codex2']         # the other shot the plan's revision changes: no order, the same two seats
uhd = lambda p: next(t for t in rj(p)['things'] if t['name'] == 'BASE_bob')['whole']['box_uhd']

# ---------------------------------------------------------------- 1. cured before anything is built on the plan
run = base / 'cured'
L.killed(run, config, plug, 'lead_look1')
first = L.tasks(run)
assert 'sim_a' not in first and not (run / 'stage/1-lead.json').exists()
L.killed(run, config, plug, 'look_lead_look1_S2')
first.update({n: t for n, t in L.tasks(run).items() if n not in first})
L.killed(run, config, plug, 'before_3-look')
t = L.tasks(run)
assert all(t[n] == first[n] for n in first) and not list((run / 's').glob('*.old*')), [n for n in first if t[n] != first[n]]
assert sorted(n for n in t if L.mine(n)) == sorted(['look_plan_S1', 'look_plan_S2', 'mlook_plan_S1_codex', 'mlook_plan_S2_codex', 'lead_look1', 'previs_lead_look1',
                                                    'look_lead_look1_S1', 'look_lead_look1_S2', 'look_sim_a_S1', 'look_sim_a_S2', 'mlook_sim_a_S1_codex',
                                                    'mlook_sim_a_S2_codex'] + V + V2), sorted(n for n in t if L.mine(n))
st = rj(run / 'stage/1-lead.json')
assert st['session'] == 'lead_look1' and st['note']['motion_look'] == dict(revision_of='lead', round=1) and st['lead'] == rj(run / 'q/done/lead_look1.json'), st
assert 'lens = 90' in (run / 'hand/base.py').read_text() and 'lens = 52' in (run / 's/lead/work/out/base.py').read_text()
before, after = uhd(run / 's/look_plan_S1/work/out/check/look.json'), uhd(run / 's/look_lead_look1_S1/work/out/check/look.json')
assert before < 400000 <= after and 2.5 < after / before < 3.5, (before, after)
rec = L.record(run, 'plan')
f = rec['findings'][0]
assert rec['chosen'] == 'lead_look1' and len(rec['findings']) == 1 and f['by'] == 'rule' and f['raised_by'] == ['rule', 'mlook_plan_S1_codex'], f
assert f['cured'] and f['round']['outcome'] == 'cured' and f['cure']['by'] == V and f['cure']['author'] == 'lead_look1' and not f['unchanged'], f
assert f['cure']['asked_of']['proof'] == 's/look_lead_look1_S1/work/out/check/look.json' and f['cure']['question'].startswith('Does BASE_bob cover at least 400000'), f
rnd = rec['rounds'][0]
assert rnd['kept'] and rnd['orders'] == ['plan1'] and rnd['session'] == 'lead_look1' and rnd['outcomes']['plan1']['margin']['for'] == 2, rnd
assert rnd['else'] == dict(said_of=['S1', 'S2'], not_judged=[], same_pictures=[]), rnd['else']       # the longer lens is in every shot: both were put to seats
it = L.items(run)
assert sorted(it) == ['look:S1:plan1'] and it['look:S1:plan1']['state'] == 'open' and it['look:S1:plan1']['open_reason']['class'] == 'unverified', it
assert it['look:S1:plan1']['cure'] == f['cure'] and it['look:S1:plan1']['handed'] == 'lead_look1' and 'lead_look1' in it['look:S1:plan1']['fact'] and 'width' in it['look:S1:plan1']['fact']
given = L.folder(run / 's/lead_look1/inputs/out')
assert {'ORDERS.md', 'look/S1_strip.png', 'look/S1_look.json', 'base.py', 'contracts.json', 'simulate.py'} <= set(given), sorted(given)
assert given['base.py'] == L.sha(run / 's/lead/work/out/base.py') and '400000' in (run / 's/lead_look1/inputs/out/ORDERS.md').read_text()
text = (run / 's/lead_look1/PROMPT.md').read_text()
assert 'ORDERS.md' in text and 'ORDERS_DONE.md' in text, text[-2500:]
hand = L.folder(run / 'hand')
for n in ('sim_a', 'previs_lead_look1', 'look_sim_a_S1'):
    assert L.sha(run / 's' / n / 'inputs/out/base.py') == hand['base.py'], n
assert all(L.sha(run / 's' / n / 'inputs/out/base.py') == hand['base.py'] for n in t
           if t[n]['born'] > t['look_lead_look1_S2']['born'] and (run / 's' / n / 'inputs/out/base.py').exists())
data = L.record(run, 'data')
assert data['findings'] == [] and data['again'] == [] and uhd(run / 's/look_sim_a_S1/work/out/check/look.json') >= 400000, data['findings']
assert rj(run / 'data/choice.json')['look']['findings'] == []
print('1 ok: the target covers %d px of a 3840 frame in the first plan and %d in the revision; the revision is the plan of the scene' % (before, after), flush=True)

# ---------------------------------------------------------------- 2. not kept: hand/ is the first plan again
CASES = dict(same=(dict(plan='same'), 'still', 'no order was found cured'),
             shots=(dict(plan='shots'), 'unverified', ''),
             unled=(dict(plan='unled'), 'unverified', ''),
             broken=(dict(plan='broken'), 'unverified', ''),
             worse=(dict(verdict=dict(plan=dict(seats={V[1]: dict(outcomes='worse')}))), 'worse', 'worse after the revision: plan1'),
             other=(dict(verdict=dict(plan=dict(seats={V2[0]: dict(rest='yes')}))), 'worse', 'something else of the motion (%s' % V2[0]),
             fail=(dict(fail={'in': 'check', 'station': 'plan'}), 'unverified', 'the look ended without a verdict'),
             late=(dict(fail={'in': 'ends', 'station': 'plan'}), 'unverified', 'the look ended without a verdict'))
SEEN = {}
for name, (more, cls, why) in CASES.items():
    run = base / name
    L.killed(run, config, dict(plug, **more), 'before_1-lead')         # stage 1 has done its work; its file is not yet written
    kept, hand = L.folder(run / 'motionlook/plan/r1/hand_before'), L.folder(run / 'hand')
    assert hand == kept, (name, sorted(n for n in set(hand) | set(kept) if hand.get(n) != kept.get(n)))
    assert kept['base.py'] == L.sha(run / 's/lead/work/out/base.py') and 'lens = 52' in (run / 'hand/base.py').read_text(), name
    assert rj(run / 'hand/contracts.json')['shots'][0]['frames'] == 12
    L.killed(run, config, dict(plug, **more), 'before_3-look')       # stage 2 puts the chosen data into hand/; the plan in it is the first plan
    st = rj(run / 'stage/1-lead.json')
    assert st['session'] == 'lead' and 'motion_look' not in st['note'] and st['lead'] == rj(run / 'q/done/lead.json'), (name, st['session'], st['note'])
    hand = L.folder(run / 'hand')
    assert all(hand[n] == kept[n] for n in kept if n != 'simulate.py' and not n.startswith('data/')), name
    rec = L.record(run, 'plan')
    rnd, f = rec['rounds'][0], rec['findings'][0]
    SEEN[name] = rnd.get('why')
    if name == 'fail':                                  # the look ended without a verdict: no round has a verdict, the record and the item say how it ended
        assert rec['ended'] == 'without a verdict' and 'planted by the test' in rec['failure'] and 'outcomes' not in rnd and not rnd['kept'], rec
        assert rnd['why'] == f['open_reason']['detail'] and 'lead is in use, as before the look' in rnd['why'] and 'cure' not in f, f['open_reason']
    assert rec['chosen'] == 'lead' and not rnd['kept'] and why in rnd['why'] and not f.get('cured'), (name, rnd)
    assert f['open_reason']['class'] == cls and f['open_reason']['needs'] == ['plan'], (name, f['open_reason'])
    assert rec.get('not_judged') is None, name
    it = L.items(run)
    assert sorted(it) == ['look:S1:plan1'] and it['look:S1:plan1']['state'] == 'open' and it['look:S1:plan1']['open_reason'] == f['open_reason'], (name, it)
    t = L.tasks(run)
    for n in ('sim_a', 'look_sim_a_S1'):
        assert L.sha(run / 's' / n / 'inputs/out/base.py') == kept['base.py'], (name, n)
    print('   %-6s the round says: %s' % (name, SEEN[name]), flush=True)
    assert (V[0] in t) == (name in ('same', 'worse', 'other', 'late')) and ('previs_lead_look1' in t) == (name in ('same', 'worse', 'other', 'fail', 'late', 'unled')), (name, sorted(n for n in t if L.mine(n)))
    if name == 'late':                                  # round 1 was kept (both seats: cured) when the look failed: nothing of the revision is left
        assert rec['ended'] == 'without a verdict' and 'planted by the test' in rec['failure'] and 'in ends' in rec['failure'], rec
        assert rnd['voided'] is True and rnd['outcomes']['plan1']['outcome'] == 'cured' and rnd['outcomes']['plan1']['margin']['for'] == 2, rnd
        assert rnd['why'].startswith('cured: plan1; the look ended without a verdict') and 'lead is in use, as before the look' in rnd['why'], rnd['why']
        assert 'cure' not in f and f['round']['kept'] is False and 'cure' not in it['look:S1:plan1'] and 'fact' not in it['look:S1:plan1'], (f, it)
        assert 'lens = 90' in (run / 's/lead_look1/work/out/base.py').read_text() and 'lens = 52' in (run / 'hand/base.py').read_text()
    if name == 'other':
        assert rnd['outcomes']['plan1']['outcome'] == 'cured' and rnd['outcomes']['plan1']['margin']['for'] == 2 and len(rnd['rest']) == 1, rnd
    if name == 'unled':                                 # it passed the hand-over and the previs; the look itself refuses it
        assert rnd['why'] == 'the revision changed which shots the data leads or their lengths' and 'look_lead_look1_S1' not in t, rnd
    if name == 'same':
        assert f['round']['outcome'] == 'still there' and 'does not meet what the contract asks' in f['round']['why'] and f['unchanged'] is True, f['round']
        assert rnd['outcomes']['plan1']['margin']['for'] == 2, rnd
    data = L.record(run, 'data')
    assert data['findings'] == [] and data['again'] == ['plan1'], (name, data['findings'], data['again'])
    assert rj(run / 'data/choice.json')['chosen'] == 'sim_a'
    print('2 ok: %-6s -> hand/ is the first plan byte for byte, the item is open: %s (%s)' % (name, cls, rnd['why'][:100]), flush=True)

# ---------------------------------------------------------------- 3. a finding of the data at station plan is no order to the lead
run = base / 'early'
L.killed(run, config, dict(findings=dict(plan=[L.DATA_FINDING])), 'before_1-lead')
rec = L.record(run, 'plan')
assert rec['rounds'] == [] and rec['findings'][0]['reach'] == 'data' and rec['chosen'] == 'lead' and not any(n.startswith('lead_look') for n in L.tasks(run))
assert L.items(run)['look:S1:plan1']['state'] == 'open' and L.items(run)['look:S1:plan1']['open_reason']['needs'] == ['data:bob']
print('3 ok: a finding of the data named on the plan is on record for the simulation; the lead is not asked', flush=True)

# ---------------------------------------------------------------- 4. kept; the other changed shot was viewed, not judged
run = base / 'unjudged'
out = L.killed(run, config, dict(plug, verdict=dict(plan=dict(seats={V2[0]: dict(rest='cannot tell'), V2[1]: dict(rest='cannot tell')}))), 'before_1-lead')
rec = L.record(run, 'plan')
rnd = rec['rounds'][0]
assert rec['chosen'] == 'lead_look1' and rnd['kept'] and rnd['else'] == dict(said_of=['S1'], not_judged=['S2'], same_pictures=[]) and rnd['rest'] == [], rnd
assert rec['not_judged'] == [dict(shot='S2', key='plan_changed1', round=1, version='lead_look1', id='look:S2:plan_changed1')], rec.get('not_judged')
assert 'lens = 90' in (run / 'hand/base.py').read_text()
it = L.items(run)
assert sorted(it) == ['look:S1:plan1', 'look:S2:plan_changed1'], sorted(it)
x = it['look:S2:plan_changed1']
assert x['state'] == 'open' and x['reach'] == 'plan' and x['reach_by'] == 'look' and x['handed'] == 'lead_look1' and 'cure' not in x, x
assert x['open_reason'] == dict({'class': 'unverified'}, needs=[], detail="changed by the look's revision, not judged at the look (round 1, version lead_look1)"), x['open_reason']
said = [ln for ln in out.splitlines() if "motion look: the plan's revision 1 is kept" in ln]
assert len(said) == 1 and 'whether something else got worse was answered for S1;' in said[0] and 'viewed, not judged: S2' in said[0], said
print('4 ok: the plan\'s revision is kept; the shot whose seats could not tell is viewed, not judged: an open item of the ledger', flush=True)
print('look_plan ok')
