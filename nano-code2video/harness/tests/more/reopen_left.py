# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A reopen round that is not kept changes nothing, and its finding stays open with the reason (config
`reopen_rounds`, lanework/reopen.py; the stand-ins of _reopen_scene.py). Whole scenes, side by side.

Not kept, one round each:
  still       the seats still see the fault                     the trial version, its locks and the answers stay as evidence
  worse       a seat sees it worse
  unverified  a seat cannot tell
  clock       the program handed in gives other bytes each run  the lane's own admission refuses it: no lock is made
  same        the session hands in the version in use           no version, no lock
  rule        the new locks fail a rule that held before        the gate of every fix refuses them: no seat is asked
  actworse    closure "act": the judges of the close look reject an element on the new lock: not kept though
              the seats saw the finding cured; the look at the lock before is the shot's again
Kept, with closure "act": the other item of the shot (the element the look had rejected on the version before) is
put to the new lock: closed on the look that accepts it there (actcured), or left saying that the look still
raises it there (act). The round itself closes nothing.
In each: the choice, data/chosen, hand/ and set/ are the bytes stage 2 chose, no version was put aside, the fix
stage's locks go to the farm, the item is `left` by `reopen` with the round's reason and its class, and the film's
delivery record names it.
Bounded rounds: with two rounds a fault the seats of round 1 still see is tried again and cured in round 2 (the
record of both rounds is on the item); a fault that is still there after two rounds is left with "round 2 of 2".
Nothing to do: a scene whose fix sessions left nothing to the data runs the stage without a session.
`reopen_report` (its own key): a finding that stays open with an upstream reach gets the record of the refusal
(reach, reason, what a change would make stale, the estimated cost, what a repair needs) on its item and in
film/delivery.json; with `reopen_rounds` 0 as well, where today's sentence is kept and the record is added.
The record stands in the entry `upstream` BESIDE `lacks`: a finding the ledger's end names is counted there, and
the scene's last line counts it ONCE, with the key as without it. Held on four pairs of scenes, each with the
key and without: no round (report, plain); a round that is not kept (tried, still); a kept round whose finding
the seats outside the round still see (wavedreport, waved); a kept round that leaves a finding for an author who
gave no answer (nonereport, noneplain)."""
import json

from _revise import root, rj
from _reopen import ITEM, scene, scenes, ended, journal, st, ledger, going, farm, round_tasks, untouched, credited, uncredited, last_line, carried_places, close_tasks

import c2vtree  # noqa: E402,F401
import simlane  # noqa: E402

base = root('reopen_left')
restated = lambda run: ((rj(run / 'reopen/restated.json') or {}).get('result') or {}).get('items', [])      # (written after the stage's record: Reopen.again)
TODAY = 'the data is fixed since stage 2'            # sched.MOTION_LEFT
ONE, TWO = dict(reopen_rounds=1), dict(reopen_rounds=2)
JOBS = dict(
    still=dict(config=ONE, case='still'), worse=dict(config=ONE, case='worse'), unverified=dict(config=ONE, case='unverified'),
    clock=dict(config=ONE, case='clock'), same=dict(config=ONE, case='same'), rule=dict(config=ONE, case='rule'),
    second=dict(config=TWO, case='still1'), twice=dict(config=TWO, case='still'), nothing=dict(config=ONE, case='nolabel'),
    report=dict(config=dict(reopen_report=True)), tried=dict(config=dict(ONE, reopen_report=True), case='still'), plain=dict(config={}),
    waved=dict(config=ONE, case='closestill'), wavedreport=dict(config=dict(ONE, reopen_report=True), case='closestill'),
    noneplain=dict(config=ONE, case='asknone'), nonereport=dict(config=dict(ONE, reopen_report=True), case='asknone'))
# closure "act" (the key of the real runs). The lead of the stand-in scene names one element of S1 (t0) that its
# judges reject in every version unless PLAY says otherwise: {version: {element: [rejecting judges of each family]}}.
#   act       rejected before and after the round: nothing came out worse, the round is kept, and the item of the
#             look says for the new lock that the look still raises it
#   actcured  rejected in every version before, accepted on the new lock. That look was made inside the round and its
#             judges are the round's own: the item waits, and is closed on the answer of seats that are not the round's
#   actwaved  the same, and those seats still see it: the round's own look closed nothing, the item is left
#   actworse  accepted in the fix version, rejected on the new lock: the round is not kept
ACT = dict(ONE, closure='act', fable=True, checks_for='all', election_short=False, inject=['tagged'])
LOOK = 'close:S1:t0'
play = lambda **versions: dict(PLAY=json.dumps(dict(close={v: dict(t0=n) for v, n in versions.items()})))
JOBS.update(act=dict(config=ACT), actcured=dict(config=ACT, more=play(S1fix2re1=[0, 0])), actworse=dict(config=ACT, more=play(S1fix=[0, 0], S1fixre1=[3, 3])),
            actwaved=dict(config=ACT, case='closestill', more=play(S1fix2re1=[0, 0])))
got = scenes({n: (base / n, kw) for n, kw in JOBS.items()}, width=7)
for n in JOBS:
    ended(base / n, *got[n])
print('%d scenes ended' % len(JOBS), flush=True)

WHY = dict(still=('still', 'still there'), worse=('worse', 'worsened or could not be checked'), unverified=('unverified', 'worsened or could not be checked'),
           clock=('upstream_refused', 'the changed simulation was not admitted'), same=('upstream_refused', 'changed nothing in the data'),
           rule=('upstream_refused', 'newly failed rules'))
for n, (cls, words) in WHY.items():
    run = base / n
    t, re_, went = journal(run), st(run, '5-reopen'), going(run)
    pin = untouched(run)
    tr, = re_['trials']
    assert tr['kept'] is False and words in tr['why'] and re_['shots'] == {} and re_['cured'] == [] and re_['data'] == dict(version=1, pin=pin), (n, tr['why'], re_['shots'])
    assert re_['final'] == st(run, '5-fix')['shots'] and farm(run) == went, (n, farm(run), went)
    assert not [g for g in rj(run / 'farm/plan.json')['groups'] if 're1' in g['blend']], n
    mine = round_tasks(t)
    locks, seats = [x for x in mine if x.startswith('lock_')], [x for x in mine if x.startswith('reopencheck')]
    if n in ('still', 'worse', 'unverified'):      # the whole trial was made, and stays
        assert sorted(locks) == sorted('lock_%sre1' % v for v in went.values()) and seats and simlane.pinmap(run / 'reopen/r1/version') == tr['to']['pin'] != pin, (n, mine)
        assert tr['checks'][ITEM]['outcome'] == {'still': 'still there'}.get(n, n), tr['checks']
        assert all(simlane.pinmap(run / 's' / x / 'inputs/out') == tr['to']['pin'] for x in locks)
    elif n == 'rule':
        assert locks and not seats and 'camera_ok' in tr['why'] and tr['checks'] == {}, (n, mine, tr['why'])
    else:
        assert not locks and not seats and 'sim_re1' in mine and 'to' not in tr, (n, mine)
        assert (n == 'clock') == ('simrun_re1' in mine and tr['admission']['ok'] is False) or n == 'same', (n, tr.get('admission'))
    late = [d.name for d in sorted((run / 's').iterdir()) if (d / 'inputs/out/data/channels.npz').exists() and t[d.name]['born'] >= re_['_end']]
    assert all(simlane.pinmap(run / 's' / x / 'inputs/out') == pin for x in late), (n, late, 'a task after the round was given another version')
    lk = sorted(x for x in t if x.startswith('lk_'))
    assert lk and not [x for x in lk if 're1/' in ' '.join(t[x]['ro'])], (n, 'a finish was made from a lock of the round that was not kept')
    it = ledger(run)[ITEM]
    assert it['state'] == 'left' and it['by'] == 'reopen' and words in it['why'] and 'the earlier version kept (version 1, round 1 of 1)' in it['why'], (n, it['why'])
    assert it['open_reason']['class'] == cls and it['open_reason']['needs'] == ['data'] and it['reach'] == 'data', (n, it['open_reason'])
    assert it['reopen'] == dict(round=1, record='reopen/r1/round.json', decision='reverted', outcome=tr['checks'][ITEM]['outcome'] if tr['checks'] else 'unverified'), it['reopen']
    assert 'evidence' not in it and 'closing' not in it and 'upstream' not in it, sorted(it)
    said = json.dumps(rj(run / 'film/delivery.json'))
    assert ITEM in said, (n, 'the film\'s delivery record does not name the finding that stays open')
    print('%-10s not kept (%s); nothing changed; left with class %s: %s' % (n, ' '.join(mine), cls, it['why'][:150]), flush=True)

# ---------------------------------------------------------------- bounded rounds
run = base / 'second'
t, re_, went = journal(run), st(run, '5-reopen'), going(run)
a, b = re_['trials']
assert a['kept'] is False and 'still there' in a['why'] and b['kept'] is True and b['round'] == 2 and b['writer'] == 'sim_re2', (a['why'], b['why'])
assert b['from']['version'] == 1 and rj(run / 'data/choice.json')['version'] == 2 and rj(run / 'data/choice.json')['chosen'] == 'sim_re2'
assert farm(run) == {sid: v + 're2' for sid, v in went.items()} and sorted(p.name for p in (run / 'data/versions').iterdir()) == ['v1']
# (a round that was not kept replaced nothing and says so by having no list; the kept one names what it replaced: the first locks)
assert 'relocked' not in a and b['relocked'] == [dict(shot=sid, replaced='lock:' + v, by='lock:%sre2' % v) for sid, v in sorted(went.items())], (a.get('relocked'), b['relocked'])
it = ledger(run)[ITEM]
it = credited(run, ITEM)                            # (closed on the answer of seats that are not round 2's, asked of the lock round 2 made)
assert it['state'] == 'repair' and it['evidence']['round']['record'] == 'reopen/r2/round.json' and it['evidence']['lock'] == went['S1'] + 're2', it['evidence']
assert all(x.startswith('reopenclose2_') for x in it['closing']['by']) and re_['pending'] == [ITEM], it['closing']['by']
assert [(c['round'], c['outcome'], c['kept']) for c in it['reopen_checks']] == [(1, 'still there', False), (2, 'cured', True)], it['reopen_checks']
orders = (run / 'reopen/r2/ORDERS.md').read_text()
assert 'Round 1, still there.' in orders and 'still there' not in (run / 'reopen/r1/ORDERS.md').read_text(), orders
assert 'lock_%sre1' % went['S1'] in t and 'lock_%sre2' % went['S1'] in t, 'the locks of the round that was not kept stay'
print('second     round 1 not kept (still there), round 2 kept: version 2 in use, %s repaired on the evidence of round 2; the session of round 2 was told what round 1 gave' % ITEM, flush=True)

run = base / 'twice'
re_ = st(run, '5-reopen')
untouched(run)
assert [x['kept'] for x in re_['trials']] == [False, False] and farm(run) == going(run)
it = ledger(run)[ITEM]
assert it['state'] == 'left' and 'round 2 of 2' in it['why'] and it['open_reason']['class'] == 'still' and len(it['reopen_checks']) == 2, it
print('twice      two rounds, none kept: left with %r' % it['why'][:120], flush=True)

run = base / 'nothing'
re_ = st(run, '5-reopen')
untouched(run)
assert re_['trials'] == [] and re_['items'] == [] and re_['shots'] == {} and round_tasks(journal(run)) == [] and ITEM not in ledger(run)
print('nothing    no finding was left to the data: the stage ran without a session', flush=True)

# ---------------------------------------------------------------- closure "act": the close look of the new lock
run = base / 'act'
t, re_, went = journal(run), st(run, '5-reopen'), going(run)
tr, = re_['trials']
assert went['S1'] == 'S1fix2', (went, 'the element the judges reject sends S1 through a second round of fixing')
looked = sorted(sid for sid, v in went.items() if [n for n in t if n.startswith('close_%sre1_' % v)])
assert tr['kept'] is True and 'worse' not in tr and 'S1' in looked and farm(run) == {sid: v + 're1' for sid, v in went.items()}, (tr['why'], looked, farm(run))
assert all(rj(run / 'pilots' / sid / 'chosen.json')['tag'] == went[sid] + 're1' for sid in looked), 'the look at the new lock is the shot\'s'
assert all(rj(run / 'closure' / sid / ('second_%sre1.json' % went[sid]))['before'] == went[sid] for sid in looked)
assert ledger(run)[ITEM]['state'] == 'repair' and not [i for i in ledger(run).values() if i['state'] == 'open']
it = ledger(run)[LOOK]                              # the other item of the shot: put to the new lock, not closed by the round
assert LOOK in restated(run) and it['state'] == 'left' and it['by'] == 'reopen' and 'still raises it on S1fix2re1' in it['why'], it
assert it['restated']['version'] == 'S1fix2re1' and it['restated']['verified'] is True and it['open_reason']['class'] == 'still' and 'closing' not in it, it
assert [h for h in it['history'] if 'S1fix2' in str(h.get('why')) and h.get('by') == 'closure'], 'what the item said of the version before is kept in its history'
print('act        closure "act": the close look was made on %s beside the lock before, nothing came out worse, the round is kept; %s says the look still raises it on the new lock'
      % ([went[s] + 're1' for s in looked], LOOK), flush=True)

run = base / 'actcured'
t, re_, went = journal(run), st(run, '5-reopen'), going(run)
tr, = re_['trials']
assert tr['kept'] is True and went['S1'] == 'S1fix2' and farm(run)['S1'] == 'S1fix2re1', (tr['why'], went)
it = ledger(run)[LOOK]
judges = sorted(n for n in t if n.startswith('close_S1fix2re1_t0_'))
cure, cl, c = it['round_cure'], it.get('closing') or {}, it['reopen_credit']
print('actcured  ', json.dumps({k: it.get(k) for k in ('state', 'by', 'why', 'reopen', 'reopen_credit')}, default=str)[:1500], flush=True)
# the round's own look: its judges, the version, and no margin (a margin counts seats; the look's passes stay under the evidence). It closed nothing: the item waited (credit pending) ...
assert LOOK in restated(run) and it['restated']['verified'] is True and LOOK not in re_['pending'], (it.get('restated'), re_['pending'])
assert cure['asked_of']['version'] == 'S1fix2re1' and cure['asked_of']['proof'] == re_['shots']['S1']['proof'] and cure['by'] == judges and judges, cure
assert cure['answer'] == 'cured' and 'margin' in cure and cure['margin'] is None and 'passes' in cure['evidence'] and cure['evidence']['votes'] == judges, cure
assert cure['evidence']['look'] == 'closure/S1/second_S1fix2re1.json' and cure['evidence']['replaced'] == 'S1fix2' and cure['evidence']['data_version'] == 2, cure['evidence']
assert [h for h in it['history'] if h.get('state') == 'left' and h.get('by') == 'closure' and 'S1fix2' in str(h.get('why'))], it['history']
assert [h for h in it['history'] if h.get('state') == 'open' and h.get('by') == 'reopen' and 'the look of the round itself does not raise this on S1fix2re1' in str(h.get('why'))], it['history']
# ... and is closed on the answer of seats that are not the round's, asked of the version it was found in beside the new lock
assert (it['state'], it['by'], it['reopen']) == ('repair', 'reopen', dict(round=1, record='reopen/r1/round.json', decision='kept', outcome='cured', credit='seats', look=True)), it
assert cl['by'] and set(cl['by']) <= set(close_tasks(t)) and not set(cl['by']) & set(judges) and cl['asked_of']['version'] == 'S1fix2re1' and cl['answer'] == 'cured', (cl, close_tasks(t))
assert [v['session'] for v in it['evidence']['votes']] == cl['by'] and it['evidence']['round']['votes'] == judges and it['evidence']['look'] == cure['evidence']['look'], it['evidence']
# (the original view is the version the look found it in, whose lock is there to be shown; the question does not say that a cure was tried)
assert c['shown'] == dict(original=it['version'], trial='S1fix2re1') and it['version'] not in ('S1fix2', 'S1fix2re1') and c['how'] == 'seats' and c['question_says_a_cure_was_tried'] is False, (c['shown'], it['version'])
assert 'the look that raised it does not raise it' in it['why'] and cl['asked_of']['pin'] == rj(run / 's/lock_S1fix2re1/work/out/check/check.json')['blend_sha256'], (it['why'], cl['asked_of'])
assert restated(run) and rj(run / 'reopen/restated.json')['result']['credit'][LOOK] == c, 'the record of the step holds the answer'
assert LOOK not in json.dumps(rj(run / 'film/delivery.json')), 'an item that was closed on the new lock is named among what the film lacks'
print('actcured   closure "act": %s, left on S1fix2, is accepted by its %d judges on S1fix2re1; that look is the round\'s own and closes nothing: it waits, and is closed on %s'
      % (LOOK, len(judges), ' '.join(cl['by'])), flush=True)

run = base / 'actwaved'
t, re_, went = journal(run), st(run, '5-reopen'), going(run)
tr, = re_['trials']
it = ledger(run)[LOOK]
judges = sorted(n for n in t if n.startswith('close_S1fix2re1_t0_'))
assert tr['kept'] is True and farm(run)['S1'] == 'S1fix2re1' and it['round_cure']['by'] == judges and judges and it['round_cure']['answer'] == 'cured', (tr['why'], it.get('round_cure'))
assert (it['state'], it['by'], it['reopen']['credit'], it['open_reason']['class']) == ('left', 'reopen', 'none', 'still') and 'closing' not in it, (it['state'], it['by'], it['reopen'], it.get('open_reason'))
assert 'the look of the round itself did not raise this on S1fix2re1' in it['why'] and 'answered of S1fix2re1: still there' in it['why'] and 'the cure is not credited' in it['why'], it['why']
assert it['reopen_credit']['by'] and set(it['reopen_credit']['by']) <= set(close_tasks(t)) and LOOK in json.dumps(rj(run / 'film/delivery.json')['lacks']), it['reopen_credit']
uncredited(run, ITEM, 'still there', 'still')
print('actwaved   the same, and the seats that are not the round\'s still see %s on S1fix2re1: the look of the round closed nothing; left: %s' % (LOOK, ' '.join(it['why'].split())[:200]), flush=True)

run = base / 'actworse'
untouched(run)
t, re_, went = journal(run), st(run, '5-reopen'), going(run)
tr, = re_['trials']
assert went['S1'] == 'S1fix', (went, 'the fix version was accepted by the look')
assert tr['kept'] is False and 'the close look at the new lock' in tr['why'] and 'S1' in tr['worse'] and re_['shots'] == {} and farm(run) == went, (tr['why'], tr.get('worse'))
assert tr['checks'][ITEM]['outcome'] == 'cured', 'the seats saw the finding cured: the close look alone turned the round down'
looked = sorted(sid for sid, v in went.items() if [n for n in t if n.startswith('close_%sre1_' % v)])
assert all(rj(run / 'pilots' / s / 'chosen.json')['tag'] == went[s] for s in looked), 'the look at the lock before is the shot\'s again, for every shot of the round'
it = ledger(run)[ITEM]
assert it['state'] == 'left' and it['by'] == 'reopen' and 'the close look at the new lock' in it['why'] and it['open_reason']['class'] == 'worse', it
assert restated(run) == [] and not [i for i in ledger(run).values() if i.get('version', '').endswith('re1') and i['state'] in ('open', 'note', 'repair')], \
    'the ledger still speaks of a lock that was not kept'
print('actworse   closure "act": the judges reject t0 of S1 on the new lock: the round is not kept though the seats saw the finding cured: %s' % it['why'][:160], flush=True)

# ---------------------------------------------------------------- reopen_report: what stays open says what it would need
run = base / 'report'
untouched(run)
assert not (run / 'reopen').exists() and not (run / 'stage/5-reopen.json').exists() and round_tasks(journal(run)) == []
it = ledger(run)[ITEM]
assert it['state'] == 'left' and it['by'] == 'sched' and it['why'].startswith(TODAY) and it['reach'] == 'data' and it['reach_by'] == 'author', it
up = it['upstream']
assert up['reach'] == 'data' and up['class'] == 'upstream_not_offered' and up['reason'] == it['why'] and 'reopen_rounds' in up['needs'] and 'tried' not in up, up
assert up['stale']['locks_that_go_on'] == sorted('lock_' + v for v in going(run).values()) and up['stale']['locks'] >= 2 and up['stale']['frames'] is True, up['stale']
assert up['stale']['film'] is True and up['cost']['minutes'] > 0 and set(up['cost']['parts']) == {'session', 'program_run', 'locks', 'seats', 'authors_asked'} and up['cost']['sessions'] >= 2, up['cost']


def once(n, ref, fid=ITEM):
    """With `reopen_report` a finding that stays open upstream is one fact: its record stands in the entry
    `upstream` beside `lacks`, the ledger's lack names it, no lack `upstream` repeats it, and the scene's last
    line counts what the same scene counts without the key (`ref`). Returns the entry."""
    told, plain = rj(base / n / 'film/delivery.json'), rj(base / ref / 'film/delivery.json')
    entry = told['upstream']
    assert 'upstream' not in told['lacks'] and sorted(told['lacks']) == sorted(plain['lacks']) and 'upstream' not in plain, (n, sorted(told['lacks']), sorted(plain['lacks']))
    assert fid in json.dumps(told['lacks']['closure']) and [x['id'] for x in entry['items']] == entry['counted']['closure'] and entry['counted']['upstream'] == [], (n, entry['counted'])
    assert fid in entry['counted']['closure'] and entry['told_by'] == 'reopen' and '%d finding(s) need a change of a locked upstream result' % len(entry['items']) in entry['what'], (n, entry)
    a, b = last_line(base / n), last_line(base / ref)
    assert a[0] == b[0] >= 1 and a[0] == len(told['lacks']), (n, 'the last line counts %d thing(s) with reopen_report and %d without it' % (a[0], b[0]), a[1][-600:])
    return entry


entry = once('report', 'plain')
assert entry['items'] == [dict(id=ITEM, shot='S1', text=it['text'], **up)], entry
print('report     reopen_rounds 0: the sentence of today (%r) and the record: stale %s, cost %s; the last line counts %d thing(s), as without the key'
      % (it['why'][:60], up['stale'], up['cost'], last_line(run)[0]), flush=True)

run = base / 'tried'
untouched(run)
it = ledger(run)[ITEM]
up = it['upstream']
assert it['state'] == 'left' and it['by'] == 'reopen' and up['class'] == 'still' and up['tried'] == it['reopen'] and up['reason'] == it['why'], up
assert once('tried', 'still')['items'][0]['tried']['decision'] == 'reverted'
for n in ('still', 'second', 'nothing', 'plain', 'waved', 'noneplain'):
    told = rj(base / n / 'film/delivery.json') or {}                # (a scene that lacks nothing writes no such file)
    assert 'upstream' not in told.get('lacks', {}) and 'upstream' not in told, (n, 'the record of the refusal appears without its key')
print('tried      a round was tried and not kept: the record says which round and what it gave; the last line counts %d thing(s), as without the key' % last_line(run)[0], flush=True)

# a kept round, and the seats that are not the round's still see the finding: left by the stage, and counted once with the key too
for n in ('waved', 'wavedreport'):
    it = uncredited(base / n, ITEM, 'still there', 'still')
    assert farm(base / n) == {sid: v + 're1' for sid, v in going(base / n).items()}, (n, 'the round was kept: the new locks go on')
row, = once('wavedreport', 'waved')['items']
assert row['tried']['decision'] == 'kept' and row['tried']['credit'] == 'none' and row['class'] == 'still' and row['reach'] == 'data', row
print('waved      a kept round whose finding the seats outside the round still see: left by the stage (%s); with reopen_report its record is in `upstream` and the '
      'last line counts %d thing(s), as without the key' % (it['open_reason']['class'], last_line(base / 'wavedreport')[0]), flush=True)

# a kept round that leaves a finding for an author who gave no answer (no reach of its own: it is no row of `upstream`), with the key and without
for n in ('noneplain', 'nonereport'):
    said, lack, every = carried_places(base / n)
    assert every and credited(base / n, ITEM), n
a, b = last_line(base / 'nonereport'), last_line(base / 'noneplain')
told = rj(base / 'nonereport' / 'film/delivery.json')
assert a[0] == b[0] >= 1 and 'upstream' not in told and 'upstream' not in told['lacks'] and sorted(told['lacks']) == sorted(rj(base / 'noneplain' / 'film/delivery.json')['lacks']), (a, b)
print('none       a kept round leaves %d finding(s) for authors who gave no answer: named once beside `lacks`, counted by the ledger\'s lack; the last line counts %d '
      'thing(s) with reopen_report and without' % (len(every), a[0]), flush=True)
print('reopen_left ok')
