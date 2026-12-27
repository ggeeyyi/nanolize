# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""`reopen_report`: the record of what stays open upstream is made on the ledger AS ITS END LEFT IT
(lanework/reopen.py: Reopen.end, Reopen.counted, Reopen.upstream, Reopen.report; docs/REOPEN.md, Records).

The scene's end is taken as the scheduler takes it (sched.py), in process and with no session: the stage's `end`,
the ledger's end (checks/closure.py close_scene), the stage's `counted` with what that end returned. A second
start of the finished scene is the same three steps by a new object. The findings enter through the ledger's own
door (closure.add, closure.settle). What is held, each as docs/REOPEN.md says it:

1. a finding that is still open when the scene ends, with an upstream reach: the ledger's end leaves it with its
   reason, and the record's `reason` is that reason (the item's `why`, the one the ledger's end returns for
   it), in the item and in the entry `upstream` of film/delivery.json. A finding a writer left before keeps
   that writer's reason. A finding without an upstream reach gets no record
2. a finding the ledger's end CLOSED gets no record, is in no row of the entry and in no lack
3. a second start of the finished scene changes no item of the ledger and no byte of film/delivery.json
4. a scene with no ledger's end (no `closure`) whose ledger holds findings: they get their records all the
   same, the lack `upstream` names them (no ledger's end does), and a second start changes nothing
5. with the key absent nothing is recorded: no item changes, the delivery gets no entry and no lack
6. the stage's own sentence: a finding whose views a kept round found unchanged (`reopen.outcome` unchanged,
   `reopen.says`) and that was open until the ledger's end has that sentence for its reason, class `still`, at
   the first start and at a second; one a writer left before keeps that writer's reason though it carries the
   same mark; one that carries no sentence of the stage has the reason the ledger's end left it with
7. one odd item takes no record from the others: a finding whose `seats` is no list (a number, whole or not, a
   text, a table) gets its record as the others do, and counts in `cost.sessions` as one that lists no seats
   (two); one that lists three seats counts three
"""
import json
import sys
import tempfile
import types
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401  (the modules in the group folders of the install are found from here on)
import closure  # noqa: E402
import lib      # noqa: E402
import reopen   # noqa: E402

quiet = lambda *a, **k: None  # noqa: E731
rj = lambda p: json.loads(Path(p).read_text())  # noqa: E731
LEFT = 'the review asks for another motion of what the data moves: no later session may move it'
SEATS = [dict(seat='look_1', model='codex'), dict(seat='look_2', model='claude'), dict(seat='look_3', model='codex')]
CLOCKS = dict(judge_min=6, fix_min=10, lock_min=8, sim_min=12, sim_run_min=4)      # the clocks a scene's config carries (the estimate of a repair reads them)


def scene(name, cfg):
    """A run at its end: its folders and its config. S1 is the shot whose lock goes on; the findings are of S7,
    which this scene does not deliver, so the ledger's end asks no seat and leaves each with its reason."""
    run = Path(tempfile.mkdtemp(prefix='reopen_report_end-%s-' % name))
    for d in ('tasks', 'stage', 'film', 's'):
        (run / d).mkdir(parents=True)
    lib.write_json(run / 'config.json', dict(CLOCKS, **cfg))
    return run


def findings(run, seats=None):
    """Five findings: two open with an upstream reach (the data, the set), one a writer left before (the data), one
    with no reach, one open with a reach that the ledger's end will close. Returns their ids by those names."""
    add = lambda key, text, **more: closure.add(run, 'review', 'S7', key, text, level='report', version='S7a', **more)['id']  # noqa: E731
    ids = dict(data=add('motion1', 'the cloth passes through the rail', reach='data', reach_by='author', **({'seats': seats} if seats else {})),
               set=add('lamp', 'the lamp of the set hangs inside the wall', reach='set', reach_by='look'),
               before=add('motion2', 'the cup slides before it is touched', reach='data', reach_by='author'),
               plain=add('tint', 'the tint of the wall differs between two shots'),
               closes=add('motion3', 'the lid lifts a frame late', reach='data', reach_by='author'))
    closure.settle(run, ids['before'], 'left', 'sched', LEFT)
    return ids


def start(run, between=None):
    """One start of the scheduler at the scene's end, in sched.py's order: the stage's end, the ledger's end (none
    in a scene without `closure`), the stage's count. between: what the ledger's end does in its first steps (a
    rule, a late answer) is done here by hand through the ledger's door. Returns (what that end returned, the
    entry the stage returned)."""
    cfg = rj(run / 'config.json')
    lib.C.RUN, lib.C.S, lib.C.Q = run, run / 's', run / 'q'
    stage = reopen.Reopen(dict(RUN=run, CFG=cfg, SET=run / 'set', SIM=types.SimpleNamespace(version=lambda: 1),
                               CLOSURE=types.SimpleNamespace(mode=lambda: closure.mode(cfg))), None)
    fx = dict(shots=dict(S1=dict(name='S1fix', dir=str(run / 's' / 'lock_S1fix' / 'work' / 'out'))))
    stage.end(fx)
    if between:
        between()
    closed = closure.close_scene(run, cfg, {}, ask=quiet, log=quiet) if closure.mode(cfg) != 'off' else None
    return closed, stage.counted(closed)


def state(run):
    """The ledger's items and the delivery record as they stand: what a second start must not change."""
    f = run / 'film' / 'delivery.json'
    return json.dumps(closure.load(run)['items'], sort_keys=True), f.read_bytes() if f.is_file() else None


def led(run):
    return {it['id']: it for it in closure.items(run)}


# ---------------------------------------------------------------- 1, 2. a scene with the ledger's end
run = scene('end', dict(closure='report', reopen_report=True))
ids = findings(run)
closed, entry = start(run, between=lambda: closure.settle(run, ids['closes'], 'dismissed', 'rule', 'no fault: the plan lets the lid lift there'))
its, told = led(run), rj(run / 'film' / 'delivery.json')
why = {x['id']: x['why'] for x in closed['left']}
for k in ('data', 'set'):
    it = its[ids[k]]
    assert (it['state'], it['by']) == ('left', 'closure') and it['why'] and why[it['id']] == it['why'], (k, 'the ledger\'s end left it with its reason', it)
    assert isinstance(it.get('upstream'), dict), (k, 'a finding that stays open with an upstream reach has no record', sorted(it))
    assert it['upstream']['reach'] == k and it['upstream']['reason'] == it['why'], \
        (k, 'the record\'s reason is not the reason the finding stays open with', it['upstream']['reason'], it['why'])
it = its[ids['before']]
assert (it['state'], it['by']) == ('left', 'sched') and it['upstream']['reach'] == 'data' and it['upstream']['reason'] == LEFT == it['why'], ('before', it)
assert 'upstream' not in its[ids['plain']] and its[ids['plain']]['state'] == 'left', ('a finding with no upstream reach got a record', its[ids['plain']])
print('1 ok: the two findings that were open at the scene\'s end carry the reason the ledger\'s end left them with (%r), in the record too; '
      'the one a writer left before keeps that writer\'s; the one without a reach has no record' % its[ids['data']]['why'], flush=True)

it = its[ids['closes']]
assert it['state'] == 'dismissed' and 'upstream' not in it, ('a finding the ledger\'s end closed carries a record of a refusal', it)
rows = {r['id']: r for r in entry['items']}
assert told['upstream'] == entry and entry['told_by'] == 'reopen' and sorted(rows) == sorted(ids[k] for k in ('data', 'set', 'before')), sorted(rows)
assert all(rows[i]['reason'] == its[i]['upstream']['reason'] and rows[i]['reach'] == its[i]['upstream']['reach'] for i in rows), rows
assert entry['what'].startswith('3 finding(s)'), entry['what']
named = sorted(i for i in rows if i in why)
assert sorted(entry['counted']['closure']) == named == sorted(rows) and entry['counted']['upstream'] == [], entry['counted']
assert 'upstream' not in told['lacks'] and ids['closes'] not in json.dumps(told), ('the closed finding, or a lack of its own, is in the delivery', told['lacks'])
print('2 ok: the finding the ledger\'s end closed has no record and is in no row; the entry beside `lacks` holds the three records, each counted by '
      'the ledger\'s lack, and there is no lack `upstream`', flush=True)

# ---------------------------------------------------------------- 3. the finished scene, started again
was = state(run)
closed2, entry2 = start(run)
assert state(run)[0] == was[0], 'a second start of the finished scene changed an item of the ledger'
assert state(run)[1] == was[1] and entry2 == entry, 'a second start of the finished scene changed film/delivery.json'
print('3 ok: a second start changes no item of the ledger and no byte of film/delivery.json', flush=True)

# ---------------------------------------------------------------- 4. a scene with no ledger's end
run = scene('noend', dict(reopen_report=True))
ids = findings(run)
closed, entry = start(run)
its, told = led(run), rj(run / 'film' / 'delivery.json')
mine = sorted(ids[k] for k in ('data', 'set', 'before', 'closes'))      # nothing closes `closes` here: it stays open, with its reach
assert closed is None and all(isinstance(its[i].get('upstream'), dict) for i in mine) and 'upstream' not in its[ids['plain']], {i: sorted(its[i]) for i in its}
assert its[ids['before']]['upstream']['reason'] == LEFT and [its[ids[k]]['state'] for k in ('data', 'set', 'closes')] == ['open'] * 3
assert told['upstream'] == entry and sorted(r['id'] for r in entry['items']) == mine, sorted(r['id'] for r in entry['items'])
assert entry['counted']['closure'] == [] and sorted(entry['counted']['upstream']) == mine, entry['counted']
assert sorted(told['lacks']['upstream']['ids']) == mine and told['lacks']['upstream']['what'].startswith('4 finding(s)'), told['lacks']
was = state(run)
start(run)
assert state(run) == was, 'a second start of a scene with no ledger\'s end changed the ledger or the delivery'
print('4 ok: with no ledger\'s end the four findings get their records, the lack `upstream` names them, and a second start changes nothing', flush=True)

# ---------------------------------------------------------------- 5. the key absent
run = scene('absent', dict(closure='report'))
ids = findings(run)
closed, entry = start(run)
its = led(run)
assert entry is None and not [i for i in its if 'upstream' in its[i]], 'without the key an item got a record'
f = run / 'film' / 'delivery.json'
assert not f.is_file() or ('upstream' not in rj(f) and 'upstream' not in rj(f).get('lacks', {})), 'without the key the delivery says something of it'
assert sorted(x['id'] for x in closed['left']) == sorted(ids[k] for k in ('data', 'set', 'before', 'plain', 'closes'))
print('5 ok: with the key absent no item gets a record and the delivery gets neither the entry nor the lack', flush=True)

# ---------------------------------------------------------------- 6. the stage's own sentence
SAYS = ('round 1 was kept for another finding; every picture of the views of this one is the same bytes in S7are1 as in S7a: '
        'the round did not change what it shows')
MARK = dict(round=1, record='reopen/r1/round.json', decision='kept', outcome='unchanged', credit='none', says=SAYS)
run = scene('same', dict(closure='report', reopen_report=True))
ids = findings(run)
with closure.ledger(run) as d:                     # what a kept round leaves beside a finding whose views it found unchanged (docs/REOPEN.md: `reopen`, `says`)
    for it in d['items']:
        if it['id'] in (ids['data'], ids['before']):
            it['reopen'] = dict(MARK)
closed, entry = start(run)
its, rows = led(run), {r['id']: r for r in entry['items']}
it = its[ids['data']]                              # it was open until the ledger's end
assert it['state'] == 'left' and it['why'] and it['why'] != SAYS, it
assert it['upstream']['reason'] == SAYS == rows[it['id']]['reason'], \
    ('the reason of a finding a kept round found unchanged is not the round\'s sentence', it['upstream']['reason'], it['why'])
assert it['upstream']['class'] == 'still' == rows[it['id']]['class'] and it['upstream']['tried'] == MARK, it['upstream']
it = its[ids['before']]                            # a writer left it before the ledger's end
assert (it['state'], it['by']) == ('left', 'sched') and it['upstream']['reason'] == LEFT == rows[it['id']]['reason'], ('before', it['upstream']['reason'])
it = its[ids['set']]                               # no sentence of the stage
assert it['upstream']['reason'] == it['why'] == rows[it['id']]['reason'], ('set', it['upstream']['reason'], it['why'])
was = state(run)
closed2, entry2 = start(run)
assert state(run) == was and entry2 == entry, ('a second start changed the records', [(r['id'], r['reason']) for r in entry2['items']])
print('6 ok: the finding a kept round found unchanged, open until the ledger\'s end, has the round\'s sentence for its reason (class still) at both '
      'starts; the one a writer left before keeps that writer\'s; the one without a sentence of the stage has the ledger\'s', flush=True)

# ---------------------------------------------------------------- 7. an item whose `seats` is no list
def odd(name, seats, **more):
    """The scene of part 1 with four more findings of the data, whose `seats` is what `more` says (absent: they list
    none). Returns (the ids of all that stay open upstream, the items, the delivery's entry)."""
    run = scene(name, dict(closure='report', reopen_report=True))
    ids = findings(run, seats=seats)
    for key, kw in ((k, more.get(k)) for k in ('number', 'half', 'text', 'table')):
        ids[key] = closure.add(run, 'look', 'S7', 'odd_' + key, 'the rope swings through the mast', level='report', version='S7a', reach='data', reach_by='look',
                               **({'seats': kw} if kw is not None else {}))['id']
    try:
        closed, entry = start(run)
    except Exception as e:
        raise AssertionError('%s: a finding whose `seats` is no list took the record from every finding of the scene: %r' % (name, e))
    return sorted(ids[k] for k in ids if k != 'plain'), led(run), entry


mine, its, entry = odd('odd', SEATS, number=3, half=2.5, text='the seats of the look', table=dict(look_1='codex', look_2='claude', look_3='codex'))
assert entry and sorted(r['id'] for r in entry['items']) == mine and all(isinstance(its[i].get('upstream'), dict) for i in mine), \
    ('a finding lost its record beside an odd one', {i: 'upstream' in its[i] for i in mine})
cost = {i: its[i]['upstream']['cost'] for i in mine if its[i]['upstream']['reach'] == 'data'}
assert len(cost) == 7 and len({json.dumps(c, sort_keys=True) for c in cost.values()}) == 1, 'the estimate is one for the scene'
_, twin, _ = odd('twin', SEATS)                    # the same scene, and the four findings list no seats at all
_, none, _ = odd('none', None)                     # and the first finding lists none either
sessions = [next(x[i]['upstream']['cost']['sessions'] for i in mine if x[i]['upstream']['reach'] == 'data') for x in (its, twin, none)]
assert sessions[0] == sessions[1], ('a `seats` that is no list is not counted as no seats listed', sessions)
assert sessions[1] - sessions[2] == len(SEATS) - 2, ('a finding that lists three seats does not count three', sessions)
print('7 ok: a finding whose `seats` is a number (3, 2.5), a text or a table gets its record, the others keep theirs, and it counts as one that lists no seats '
      '(sessions %d; %d where the first finding lists none)' % (sessions[0], sessions[2]), flush=True)
