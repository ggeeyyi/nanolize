# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The look at the motion before it is fixed (config `motion_look`), mode `report`: what it shows, what it writes
down, and that nothing of the lane changes. Stand-in sessions and seats; the simulation's programs, the scheduler's
runs of them and the views of the look are real (_look_plug.py).

1. The keys: a wrong value stops a scene at its start with a sentence; `act` beside `motion_review` and a scene of
   one session are refused; without the key nothing is asked for.
2. A scene without the key and the same scene with `report` at both stations, both up to the end of stage 2: the
   same plan in hand/, the same data chosen, the same text for every task that both have; the look adds only its
   own tasks (one view and one seat per led shot and station).
3. What the view shows of the stand-in weight: its size in the frame, its own travel, the frames in which nothing
   stirs, a number against the contract's `min_px`; the same numbers at both stations for what the plan fixes.
4. What is written down: the record of each station, the findings with who can cure them (`reach`), the question
   that says when they are gone, who raised them, where they were raised and what they rest on, as items of the
   ledger that are open; the note for the sessions.
5. Killed in the middle of the look and started again: no view and no seat is made a second time.
6. With `motion_review` the look is of the simulation the rank chose, after the rank; the rank's own record and its
   check at the install are as they were."""
import _look as L
from _look import rj

import motionlook  # noqa: E402

base = L.root('look_report')
print(base, flush=True)

# ---------------------------------------------------------------- 1. the keys
ok = dict(data=True, mode='team')
for cfg in (dict(ok), dict(ok, motion_look='off'), dict(ok, motion_look='report'), dict(ok, motion_look='act', motion_look_at=['plan', 'data'], motion_look_rounds=0),
            dict(ok, motion_look='report', motion_review=True), dict(mode='solo'), dict(motion_look='off', motion_look_rounds=2, motion_look_min=3.5),
            dict(ok, motion_look='report', reopen_rounds=1, closure_label='act', closure_verify='act', deps=True),      # report changes nothing of a lane: it goes with every key
            dict(ok, motion_look='act', reopen_rounds=0, closure_label='off', closure_verify='off', deps=False),         # act beside those keys at their off values
            dict(mode='team', reopen_rounds=1, closure_label='act', deps=True)):                                       # those keys without the look: nothing of this module's
    motionlook.validate(cfg)
for cfg, word in ((dict(ok, motion_look='yes'), 'off, report or act'), (dict(ok, motion_look='act', motion_look_at=['lock']), 'plan, data'),
                  (dict(ok, motion_look='act', motion_look_at=[]), 'plan, data'), (dict(ok, motion_look='act', motion_look_at=['data', 'data']), 'plan, data'),
                  (dict(ok, motion_look='act', motion_look_rounds=4), '0 to 3'), (dict(ok, motion_look='act', motion_look_rounds=True), '0 to 3'),
                  (dict(ok, motion_look='act', motion_look_min=0), 'minutes'), (dict(mode='team', motion_look='report'), '"data": true'),
                  (dict(ok, mode='solo', motion_look='report'), 'needs a team'), (dict(ok, motion_look='act', motion_review=True), 'motion_review'),
                  (dict(ok, motion_look='act', reopen_rounds=1), '"reopen_rounds" is refused'), (dict(ok, motion_look='act', closure_label='report'), '"closure_label" is refused'),
                  (dict(ok, motion_look='act', closure_verify='act'), '"closure_verify" is refused'), (dict(ok, motion_look='act', deps=True), '"deps" is refused'),
                  (dict(ok, motion_look='act', reopen_rounds=2, deps=True), '"reopen_rounds", "deps" is refused')):
    try:
        motionlook.validate(cfg)
    except ValueError as e:
        assert word in str(e), (cfg, str(e))
    else:
        raise AssertionError('accepted: %r' % (cfg,))
assert not motionlook.on({}) and not motionlook.on(dict(motion_look='off'), 'data') and motionlook.on(dict(motion_look='report'), 'data')
assert not motionlook.on(dict(motion_look='report'), 'plan') and motionlook.on(dict(motion_look='act', motion_look_at=['plan']), 'plan')
assert motionlook.rounds(dict(motion_look='report', motion_look_rounds=2)) == 0 and motionlook.rounds(dict(motion_look='act')) == 1
assert motionlook.suffix('sim_look2') == 'look2' and motionlook.suffix('sim_a') is None and motionlook.suffix('sim_lookx') is None
print('1 ok: the keys', flush=True)

# ---------------------------------------------------------------- 2. report changes nothing of the lane
plug = dict(target=400000, findings=dict(plan=[L.PLAN_FINDING], data=[L.DATA_FINDING, dict(problem='The frame is dark.', thing='frame', frames=[], owner='later',
                                                                                            ask='More light.', question='Is the frame brighter?')]))
off, on = base / 'off', base / 'on'
L.killed(off, dict(L.BASE, **L.TARGETS), plug, 'before_3-look')
config = dict(L.BASE, **L.TARGETS, motion_look='report', motion_look_at=['plan', 'data'])
L.killed(on, config, plug, 'mlook_plan_S2_codex')
first = L.tasks(on)
L.killed(on, config, plug, 'look_sim_a_S1')
L.killed(on, config, plug, 'before_3-look')
t0, t1 = L.tasks(off), L.tasks(on)
added = sorted(set(t1) - set(t0))
assert not set(t0) - set(t1) and added == sorted(['look_plan_S1', 'look_plan_S2', 'look_sim_a_S1', 'look_sim_a_S2', 'mlook_plan_S1_codex', 'mlook_plan_S2_codex',
                                                  'mlook_sim_a_S1_codex', 'mlook_sim_a_S2_codex']), (added, sorted(set(t0) - set(t1)))
assert all(L.mine(n) for n in added) and not any(L.mine(n) for n in t0)
x0, x1 = L.texts(off), L.texts(on)
assert all(x1[n] == x0[n] for n in x0), [n for n in x0 if x1[n] != x0[n]]
assert L.folder(off / 'hand') == L.folder(on / 'hand') and L.folder(off / 'data/chosen') == L.folder(on / 'data/chosen')
c0, c1 = rj(off / 'data/choice.json'), rj(on / 'data/choice.json')
assert c1['chosen'] == c0['chosen'] == 'sim_a' and c1['pin'] == c0['pin'] and 'look' not in c0
assert {k: v for k, v in c1.items() if k not in ('look', 'candidates')} == {k: v for k, v in c0.items() if k != 'candidates'}
assert [dict(r, seconds=0) for r in c1['candidates']] == [dict(r, seconds=0) for r in c0['candidates']]
assert c1['look']['mode'] == 'report' and c1['look']['looked_at'] == c1['look']['chosen'] == 'sim_a' and c1['look']['rounds'] == [] == c1['look']['kept']
assert rj(on / 'stage/1-lead.json')['session'] == 'lead' and 'motion_look' not in rj(on / 'stage/1-lead.json')['note']
print('2 ok: with report the plan, the data and every text are those of a scene without the key; added:', len(added), 'tasks', flush=True)

# ---------------------------------------------------------------- 5. (the restarts above) nothing was made twice
assert all(t1[n] == first[n] for n in first), [n for n in first if t1[n] != first[n]]
assert not list((on / 's').glob('*.old*'))
print('5 ok: killed twice inside the look, no view and no seat a second time', flush=True)

# ---------------------------------------------------------------- 3. what the view shows
for station, tag in (('plan', 'plan'), ('data', 'sim_a')):
    rec = L.record(on, station)
    assert rec['station'] == station and rec['mode'] == 'report' and sorted(rec['shots']) == ['S1', 'S2'] and rec['rounds'] == [], rec
    assert rec['at']['stage'] == ('1-lead' if station == 'plan' else '2-build'), rec['at']
    for sid in ('S1', 'S2'):
        s = rec['shots'][sid]
        k = rj(on / s['look'])
        assert s['view'] == 'look_%s_%s' % (tag, sid) and (on / s['strip']).is_file() and s['bursts'] and all((on / x).is_file() for x in s['bursts']), s
        assert k['shot'] == sid and k['frames'] == 12 and k['size'] == [128, 72] and k['pin'] == s['pin'] and k['sheets'], (k['shot'], k['size'])
        bob = next(t for t in k['things'] if t['name'] == 'RIG_bob')
        arm = next(t for t in k['things'] if t['name'] == 'RIG_arm')
        assert bob['kind'] == 'bound' and bob['found'] and bob['by'] == 'box' and bob['channel'] == 'bob' and bob['inside'] == 1.0, bob
        assert 12 < bob['whole']['width'] < 22 and 12 < bob['whole']['height'] < 22, bob['whole']       # a ball of 0.36 m, 4 m away, lens 52: about 17 px of 128
        assert bob['own']['travel'] > 8 and bob['own']['step_max'] > 1, bob['own']                       # it swings through a fifth of the frame in half a second
        assert arm['by'] == 'origin' and not arm['objects'], arm                                         # a rig with nothing on it: followed by its own place
        assert [u['channel'] for u in k['unbound']] == ['swing'], k['unbound']
        assert k['camera']['far']['travel'] < 0.01 and k['camera']['rides'] == [], k['camera']           # the camera stands
        assert k['moving']['things'] == 1 and 0.01 < k['moving']['share'] < 0.06, k['moving']
        assert k['quiet']['spans'] == [] and len(k['quiet']['stir']) == 11 and abs(max(k['quiet']['stir']) - bob['own']['step_max']) < 0.011, k['quiet']
        rows = [b for b in k['bursts']]
        assert rows and rows[0]['frames'][1] - rows[0]['frames'][0] in (7, 3) and all(0 <= b['cut'][0] < b['cut'][2] <= 128 for b in rows), rows
        tg = [t for t in k['things'] if t['kind'] == 'target']
        if sid == 'S1':                                                                                  # the contract names the weight: 400,000 px of a 3840 frame
            assert len(tg) == 1 and tg[0]['name'] == 'BASE_bob' and tg[0]['found'] and tg[0]['min_px'] == 400000, tg
            assert 150000 < tg[0]['whole']['box_uhd'] < 400000, tg[0]['whole']
            assert rows[0]['kind'] == 'target' and rows[0]['thing'] == 'BASE_bob', rows[0]
        else:
            assert not tg and rows[0]['thing'] == 'RIG_bob', (tg, rows[0])
plan, data = (rj(on / L.record(on, st)['shots']['S1']['look']) for st in ('plan', 'data'))
size = lambda k: next(t for t in k['things'] if t['name'] == 'RIG_bob')['whole']['width']
travel = lambda k: next(t for t in k['things'] if t['name'] == 'RIG_bob')['own']['travel']
assert abs(size(plan) - size(data)) < 1.0 and abs(travel(plan) - travel(data)) > 0.05, (size(plan), size(data), travel(plan), travel(data))
print('3 ok: the weight is %.1f px wide at both stations; its own travel is %.1f px in the plan\'s first data and %.1f px in the simulation'
      % (size(plan), travel(plan), travel(data)), flush=True)

# ---------------------------------------------------------------- 4. what is written down
rp, rd = L.record(on, 'plan'), L.record(on, 'data')
fp = {r['key']: r for r in rp['findings']}
fd = {r['key']: r for r in rd['findings']}
assert sorted(fp) == ['plan1'] and sorted(fd) == ['data1', 'data2'], (sorted(fp), sorted(fd))
r = fp['plan1']                                      # the program and the seat name the same thing and the same owner: one finding, raised by both
assert r['thing'] == 'BASE_bob' and r['reach'] == 'plan' and r['by'] == 'rule' and r['raised_by'] == ['rule', 'mlook_plan_S1_codex'], r
assert r['check'] == dict(field='box_uhd', least=400000) and '400000' in r['problem'] and r['also'][0]['problem'] == L.PLAN_FINDING['problem'], r
assert r['numbers']['width'] == next(t for t in plan['things'] if t['name'] == 'BASE_bob')['whole']['width'], r['numbers']
r = fd['data1']
assert r['thing'] == 'RIG_bob' and r['reach'] == 'data' and r['by'] == 'seat' and r['raised_by'] == ['mlook_sim_a_S1_codex'] and r['channel'] == 'bob', r
assert r['question'] == L.DATA_FINDING['question'] and r['ask'] == L.DATA_FINDING['ask'] and r['frames'] == [1, 12] and r['rank'] == 1, r
assert abs(r['numbers']['own_travel'] - travel(data)) < 1e-9, r['numbers']
assert fd['data2']['reach'] == 'shot' and fd['data2']['thing'] == '' and fd['data2']['numbers'] is None, fd['data2']
# the target is under its min_px in the simulation too: the program finds the plan's finding again and states it once
assert [x['key'] for x in rd['findings'] if x['by'] == 'rule'] == [] and rd['again'] == ['plan1'] and rp['again'] == [], (rd['again'], rp['again'])
it = L.items(on)
assert sorted(it) == ['look:S1:data1', 'look:S1:data2', 'look:S1:plan1'], sorted(it)
a = it['look:S1:data1']
assert a['state'] == 'open' and a['kind'] == 'motion' and a['reach'] == 'data' and a['reach_by'] == 'look' and a['found_by'] == 'seat' and a['asks'] == L.DATA_FINDING['ask'], a
# who gave the reach is the look, not an author: no label is checked for it; its cure is shown by the program's numbers made again
assert a['verify_by'] == dict(rule='look', station='data', shot='S1', program='kit/motionsee.py', thing='RIG_bob', frames=[1, 12],
                              fields=sorted(k for k, v in fd['data1']['numbers'].items() if v is not None)), a['verify_by']
assert 'own_travel' in a['verify_by']['fields'] and 'verify_by' in it['look:S1:data2'] and 'thing' not in it['look:S1:data2']['verify_by'], (a, it['look:S1:data2'])
assert a['question'] == L.DATA_FINDING['question'] and a['raised_by'] == ['mlook_sim_a_S1_codex'] and a['station'] == rd['at'] and a['thing'] == 'RIG_bob', a
assert a['evidence'][0] == 'motionlook/data/record.json' and all((on / e).is_file() for e in a['evidence']) and len(a['evidence']) == 3, a['evidence']
assert a['open_reason'] == {'class': 'upstream_not_offered', 'detail': 'named before the lock at station data; no order was given for it', 'needs': ['data:bob']}, a
b = it['look:S1:plan1']
assert b['state'] == 'open' and b['reach'] == 'plan' and b['reach_by'] == 'look' and b['found_by'] == 'rule' and b['station']['stage'] == '1-lead' and b['open_reason']['needs'] == ['plan'], b
assert b['verify_by']['rule'] == 'look' and b['verify_by']['check'] == dict(field='box_uhd', least=400000) and 'fields' not in b['verify_by'], b['verify_by']
# the program's answer on a version, from the look a view of that version left: a number the contract decides is answered,
# a seat's question is not (the numbers are given, the answer is not)
import copy                                                                    # noqa: E402
ans = motionlook.answer(b, plan)
assert ans['outcome'] == 'still there' and 'box_uhd of BASE_bob at least 400000 is not met' in ans['reason'] and ans['numbers']['width'], ans
big = copy.deepcopy(plan)
for t in big['things']:
    if t['name'] == 'BASE_bob':
        for part in ('in_window', 'whole'):
            if t.get(part):
                t[part]['box_uhd'] = 400000
assert motionlook.answer(b, big)['outcome'] == 'cured' and motionlook.answer(b, None)['outcome'] == 'unverified', motionlook.answer(b, big)
gone = copy.deepcopy(plan)
gone['things'] = [t for t in gone['things'] if t['name'] != 'BASE_bob']
assert motionlook.answer(b, gone)['outcome'] == 'unverified' and motionlook.answer(dict(b, verify_by=dict(rule='proof')), big)['outcome'] == 'unverified'
ans = motionlook.answer(a, data)
assert ans['outcome'] == 'unverified' and abs(ans['numbers']['own_travel'] - travel(data)) < 1e-9 and 'seat' in ans['reason'], ans
for station in ('plan', 'data'):
    text = (on / 'motionlook' / station / 'REPORT.md').read_text()
    assert text.startswith('# A look at the motion before it is fixed (station %s)' % station) and 'who can cure it' in text, text[:400]
assert L.DATA_FINDING['problem'] in (on / 'motionlook/data/REPORT.md').read_text() and 'the simulation' in (on / 'motionlook/data/REPORT.md').read_text()
prompt = (on / 's/mlook_sim_a_S1_codex/PROMPT.md').read_text()
assert 'RIG_bob' in prompt and 'the contract asks at least 400000' in prompt and 'about to be taken' in prompt and 'The bursts: S1_bursts1.png.' in prompt and 'Row A of the bursts (in S1_bursts1.png): ' in prompt, prompt[-3000:]
assert 'nothing is built on this plan yet' in (on / 's/mlook_plan_S1_codex/PROMPT.md').read_text()
print('4 ok: %d findings at plan, %d at data, on record and in the ledger with reach, question, who raised them and what they rest on'
      % (len(fp), len(fd)), flush=True)

# ---------------------------------------------------------------- 6. beside motion_review
both = base / 'both'
config = dict(L.BASE, motion_look='report', motion_review=True, time_preview_min=1, sim_cands=2)
L.killed(both, config, dict(findings=dict(data=[L.DATA_FINDING])), 'before_3-look')
c = rj(both / 'data/choice.json')
t = L.tasks(both)
assert c['review']['order'][0] == c['chosen'] == c['review']['chosen'] and c['look']['looked_at'] == c['look']['chosen'] == c['chosen'], (c['review'], c['look'])
assert 'rank_motion' in t and 'look_%s_S1' % c['chosen'] in t and t['look_%s_S1' % c['chosen']]['born'] >= t['rank_motion']['born'], sorted(t)
assert not any(n.startswith('look_') and c['chosen'] not in n for n in t), sorted(n for n in t if n.startswith('look_'))
assert L.record(both, 'data')['findings'][0]['raised_by'] == ['mlook_%s_S1_codex' % c['chosen']]
L.killed(both, config, dict(findings=dict(data=[L.DATA_FINDING])), 'before_4-shots')          # the install checks the rank's record: it still agrees
assert not (both / 'blocked.json').exists()
print('6 ok: beside motion_review the look is of the ranked simulation (%s); the rank\'s record still agrees at the install' % c['chosen'], flush=True)
print('look_report ok')
