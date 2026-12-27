# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The order of the two steps after a kept reopen round, in a tree that has both: the checks of the ledger's other
package (checks/closing.py with the form of a round's item, `round_item`; checks/closure.py `Closure.checks_of`)
and this stage's credit (lanework/reopen.py: again -> checks_of, restate, credit). With REAL tasks: config
`closure_verify: "act"`, and the seats of that key are sessions of the scene (tasks verify_<version>_<seat>; the
stand-in sessions answer as the plug word `verifyseats` says: still there of the fix version, cured of the lock the
round made again).

The round is ordered for the problem the fix session left to the data and kept on its own seats' answer; the
finding waits. The other package then asks ITS seats about the new lock and writes `verify` on the item, and
nothing else; this stage credits the cure on that record alone: `reopen.credit: verify`, `closing.by` exactly the
names of those seats, the pin of that record, no seat of its own (no task reopenclose*), and the ledger's standard
reads the item as closed on evidence (_reopen.credited, standard).
  whole     no stop. The order as it is: when the other package's checks are called, the stage's record is on
            disk and names the round's locks (plug word sawmark), and the finding waits; after that step its
            answer about the round's lock is on the item
  before    the scheduler is killed between the stage's record and the step after it, at the first call of
            Reopen.again (plug word stopagain), and started again: at the stop the record of the stage was
            written, nothing of the step was made and no seat of the other package was asked of the new lock;
            after the start the other package writes `verify` and the credit follows, once: the same closing,
            and the item went through the same states as in the scene without a stop
  between   the scheduler is killed after the other package's step and the restating, at the first call of the
            credit step (plug word stopcredit), and started again: `verify` was on the item at the stop, the
            finding still waited; after the start the credit is the same, and no seat is asked twice
  inside    it is killed right after the first verify seat of the new lock is published (inside the other
            package's step) and started again: the same
An OPEN item a LOOK raised with its reach (no label, no seats of its own), said of the elected version while the
fix goes on, with ALL THREE keys of the other package acting (`closure_standard`, `closure_label`,
`closure_verify`: "act"):
  lookfirst the seats of the first question find it cured in the version that goes on: the stage asks TWO (the
            one of its choosing and a second), both say cured: no round; a note by the stage on two names, which
            the ledger's standard reads as closed on evidence (never as a one-seat check); the delivery names
            it in the entry `reopen_first`, and it is in no lack
  lookround they find it still there: a round is ordered and kept on its own seats' answer; the finding waits.
            WHO ASKS THE OUTSIDE SEATS: with `closure_verify` acting, the other package (its seats
            verify_<new lock>_<seat>, asked of every finding that waits after a kept round); this stage asks
            none of its own (no task reopenclose*) and credits the cure on that record (`reopen.credit:
            verify`). With the plug word `verifyseats` those seats say cured of the new lock: closed on their
            names. (Seats that cannot tell leave it: reopen_credit.py `vblind`.)
A NOTE of the shot that nobody of this stage asks again (the check of a preview raised it, the triage seat sent it
to the fix author; plug words qcnote notecured), `closure_verify: "act"`:
  qcasked   the seats of closure_verify saw it cured on the fix version, before the round. The round is kept for
            the other finding. THE SEATS ARE ASKED OF THE NEW LOCK about the note (the other package's step after
            the round): the item carries their answer about the lock that goes on, this stage does not restate
            it, does not leave it at the scene's end and names it in no entry of the delivery (`reopen_restated`
            is for a note whose cure was seen on the version before the round and that nobody asked again:
            reopen_restate.py holds that sentence, reopen_credit.py `qcnote` the note nobody asked at all)
In a tree without that package the scenes are not run."""
import json
import signal
import sys
from concurrent.futures import ThreadPoolExecutor

from _revise import root, rj
from _reopen import ITEM, scene, ended, journal, st, ledger, going, farm, credited, close_tasks, standard, last_line, untouched, round_tasks

import c2vtree  # noqa: E402,F401
import closure  # noqa: E402
try:
    import closing  # noqa: E402
except ImportError:
    closing = None

if closing is None or not hasattr(closing, 'round_item') or not hasattr(closure.Closure, 'checks_of'):
    print('this tree has no checks of the ledger\'s other package on an item of a kept round (checks/closing.py round_item, Closure.checks_of): the scenes were not run')
    print('reopen_order ok')
    sys.exit(0)

base = root('reopen_order')
ON = dict(reopen_rounds=1, closure_verify='act')
SEATS = 'verifyseats'


def held(n, before=None):
    """What must hold of a scene at its end. before: (the ledger, the tasks) at a stop. Returns (the item, the verify seats of the new lock)."""
    run = base / n
    re_, t = st(run, '5-reopen'), journal(run)
    tr, = re_['trials']
    new = re_['shots']['S1']['name']
    assert tr['kept'] is True and re_['pending'] == [ITEM] and re_['cured'] == [] and farm(run)['S1'] == new == going(run)['S1'] + 're1', (n, tr['why'], re_['pending'], farm(run))
    seats = sorted(x for x in t if x.startswith('verify_%s_' % new))
    assert seats and not close_tasks(t), (n, 'no seat of closure_verify was asked of the new lock, or the stage asked seats of its own', seats, close_tasks(t))
    it = credited(run, ITEM, how='verify')            # (closing.by exactly the names of `verify.votes`, its pin, the standard's kind)
    assert sorted(it['closing']['by']) == seats and all(t[x].get('kind') != 'cmd' for x in seats), (n, 'the closing does not name the tasks that were asked', it['closing']['by'], seats)
    assert max(t[x]['born'] for x in it['round_cure']['by']) <= min(t[x]['born'] for x in seats), (n, 'a seat of the other package was asked before the round\'s own seats')
    assert not set(it['round_cure']['by']) & set(seats) and it['verify']['version'] == new and it['verify']['outcome'] == 'cured', (n, it['verify'])
    res = rj(run / 'reopen/restated.json')['result']
    assert res['checks'] == 'checks_of' and res['credit'][ITEM]['how'] == 'verify' and res['credit'][ITEM]['by'] == it['closing']['by'], (n, res)
    if before:
        led, was = before
        assert (led[ITEM]['state'], led[ITEM]['by'], led[ITEM]['reopen']['credit']) == ('open', 'reopen', 'pending') and 'closing' not in led[ITEM], (n, 'at the stop the finding did not wait', led[ITEM])
        again = {x: t[x]['born'] for x in was if x.startswith('verify_')}
        assert again == {x: b for x, b in was.items() if x.startswith('verify_')}, (n, 'a seat that was asked before the stop was asked again', again, was)
    return it, seats


def stopped(n, case, kill=None):
    """One scene that is killed (by the plug word, or right after the task `kill` is published) and started again: (the ledger, the tasks) at the stop."""
    run = base / n
    rc, out = scene(run, ON, kill=kill, case=case)
    assert rc == -signal.SIGKILL and 'KILL' in out and out.count('KILL before') <= 1, (n, rc, out[-3000:])
    assert not (run / 'reopen/restated.json').exists() and (run / 'stage/5-reopen.json').exists(), (n, 'the stop was not inside the step after the stage')
    at = ledger(run), {x: v['born'] for x, v in journal(run).items()}
    ended(run, *scene(run, ON, case=case))
    return at


with ThreadPoolExecutor(3) as pool:
    a, b, c = (pool.submit(scene, base / 'whole', ON, None, SEATS + ' sawmark'), pool.submit(stopped, 'between', SEATS + ' stopcredit'),
               pool.submit(stopped, 'before', SEATS + ' stopagain'))
    ended(base / 'whole', *a.result())
    between, before = b.result(), c.result()
it, seats = held('whole')
saw, made = rj(base / 'whole' / 'reopen/hook_saw.json'), {sid: row['name'] for sid, row in st(base / 'whole', '5-reopen')['shots'].items()}
assert saw['stage'] == dict(written=True, final=made) and made['S1'] == it['verify']['version'], ('the checks were called before the stage\'s record named the round\'s locks', saw['stage'], made)
assert saw['items'][ITEM]['reopen']['credit'] == 'pending' and (saw['items'][ITEM]['state'], saw['items'][ITEM]['by']) == ('open', 'reopen'), saw['items'][ITEM]
print('whole      the round is kept on its own seats (%s); the other package asks %s of %s and writes `verify`; the stage credits the cure on that record '
      '(credit verify, closing.by exactly those names, pin %s)' % (' '.join(it['round_cure']['by']), ' '.join(seats), it['verify']['version'], str(it['closing']['asked_of'].get('pin'))[:12]), flush=True)

new = it['verify']['version']
states = lambda x: [(h.get('state'), h.get('by')) for h in x.get('history') or []] + [(x['state'], x['by'])]      # noqa: E731
led, was = before
assert not [x for x in was if x.startswith(('verify_%s_' % new, 'reopenclose'))] and (led[ITEM].get('verify') or {}).get('version') != new, \
    ('at the stop before the step after the stage a seat had been asked of the new lock', sorted(was)[-6:], led[ITEM].get('verify'))
assert st(base / 'before', '5-reopen')['pending'] == [ITEM] and (base / 'before' / 'reopen/stopagain.flag').is_file(), 'the stop was not between the stage\'s record and the step'
it0, seats0 = held('before', before)
assert seats0 == seats and it0['closing']['by'] == it['closing']['by'] and it0['reopen_credit']['how'] == 'verify', (seats0, it0['closing'])
assert states(it0) == states(it), ('the item did not go through the same states as in the scene without a stop: the credit was not made once', states(it0), states(it))
print('before     killed at the first call of the step after the stage: the stage\'s record was written (the finding waits), no seat asked of %s; started again: the other '
      'package writes `verify`, the credit follows once (the same closing, the same states of the item: %s)' % (new, ' > '.join('%s by %s' % x for x in states(it0)[-3:])), flush=True)

led, was = between
assert (led[ITEM].get('verify') or {}).get('version') == new and led[ITEM]['verify']['outcome'] == 'cured' and sorted(x for x in was if x.startswith('verify_%s_' % new)) == seats, \
    ('at the stop before the credit step the other package had not written its answer', led[ITEM].get('verify'))
it2, _ = held('between', between)
assert it2['closing']['by'] == it['closing']['by'] and it2['reopen_credit']['how'] == 'verify', it2['reopen_credit']
print('between    killed at the first call of the credit step: `verify` of %s was on the item and the finding waited; started again: credited on that record, no seat asked twice'
      % new, flush=True)

inside = stopped('inside', SEATS, kill=seats[0])
led, was = inside
assert seats[0] in was and (led[ITEM].get('verify') or {}).get('version') != new, ('the stop was not inside the other package\'s step', sorted(was)[-6:], led[ITEM].get('verify'))
it3, _ = held('inside', inside)
assert it3['closing']['by'] == it['closing']['by'], it3['closing']
print('inside     killed right after %s was published, before the other package wrote its answer; started again: its step ends, then the credit, the same; no seat asked twice'
      % seats[0], flush=True)

# ---------------------------------------------------------------- an item a look raised, all three keys of the other package acting
LOOK, EARLY = 'look:S1:drift', 'nolabel lookitem lookearlier'
ALL = dict(ON, closure_standard='act', closure_label='act')
with ThreadPoolExecutor(3) as pool:
    a, b = pool.submit(scene, base / 'lookfirst', ALL, None, EARLY + ' seencured'), pool.submit(scene, base / 'lookround', ALL, None, EARLY + ' ' + SEATS)
    c = pool.submit(scene, base / 'qcasked', ON, None, SEATS + ' qcnote notecured')
    ended(base / 'lookfirst', *a.result())
    ended(base / 'lookround', *b.result())
    ended(base / 'qcasked', *c.result())
for n in ('lookfirst', 'lookround'):
    cfg = rj(base / n / 'config.json')
    assert [cfg.get(k) for k in ('closure_standard', 'closure_label', 'closure_verify', 'reopen_rounds')] == ['act', 'act', 'act', 1], (n, cfg)

run = base / 'lookfirst'
re_, t, it = st(run, '5-reopen'), journal(run), ledger(run)[LOOK]
asked = sorted(x for x in t if x.startswith('reopenseen'))
untouched(run)
assert it['source'] == 'look' and it['reach_by'] == 'look' and 'seats' not in it, ('the item of this row is one a look raised, with no seats of its own', it.get('reach_by'), it.get('seats'))
assert re_['trials'] == [] and round_tasks(t) == [] and re_['seen_cured'] == [LOOK] and (it['state'], it['by'], it['after']) == ('note', 'reopen', 'cured'), (re_['trials'], it['state'], it['by'])
cl, seen = it['closing'], it['reopen_label']['seen']
assert asked == ['reopenseen0_1_0', 'reopenseen0_1_1'] == cl['by'] and seen['added'] == ['added1'] and cl['margin']['asked'] == 2 == cl['margin']['for'], \
    ('one seat in the item: a second is asked, and the closing names both', asked, cl)
kind = standard(run, LOOK, want=('closed_evidence',))
assert kind == 'closed_evidence', ('the ledger\'s standard does not read a first-question closing on two seats as closed on evidence', kind)
rec = rj(run / 'film/delivery.json')
e = rec.get('reopen_first') or {}
assert [r['id'] for r in e.get('items') or []] == [LOOK] and e['items'][0]['by'] == asked and cl['seats_said'] in e['what'], ('the delivery does not name the finding the first question closed', sorted(rec), e)
counted = [r for r in rec['lacks'].values() if isinstance(r, dict) and r.get('what')]
assert LOOK not in json.dumps(rec['lacks']) and last_line(run)[0] == len(counted), ('closed, and the film lacks it', rec['lacks'], last_line(run))
print('lookfirst  %s, an open item of a look, all three keys acting: %s asked of %s, both cured: no round; a note by the stage on two names (%s); the standard reads it as %s; '
      'the delivery names it (reopen_first), no lack' % (LOOK, ' '.join(asked), seen['on'], cl['seats_said'], kind), flush=True)

run = base / 'lookround'
re_, t = st(run, '5-reopen'), journal(run)
tr, = re_['trials']
new = re_['shots']['S1']['name']
assert tr['kept'] is True and tr['order'] == [LOOK] and re_['pending'] == [LOOK] and re_['cured'] == [] and farm(run)['S1'] == new, (tr['why'], re_['pending'], farm(run))
seats2 = sorted(x for x in t if x.startswith('verify_%s_' % new))
assert seats2 and not close_tasks(t), ('with closure_verify acting the outside seats are the other package\'s: none of them was asked of the new lock, or the stage asked its own', seats2, close_tasks(t))
it = credited(run, LOOK, how='verify')               # (closing.by exactly the names of `verify.votes`, its pin; the standard reads it as closed on evidence)
assert sorted(it['closing']['by']) == seats2 and len(seats2) >= 2 and not set(it['round_cure']['by']) & set(seats2), (it['closing']['by'], seats2)
assert max(t[x]['born'] for x in it['round_cure']['by']) <= min(t[x]['born'] for x in seats2), 'a seat of the other package was asked before the round\'s own seats'
assert LOOK not in json.dumps(rj(run / 'film/delivery.json')['lacks']) and 'reopen_first' not in rj(run / 'film/delivery.json'), 'credited, and the film lacks it'
print('lookround  %s, still there in %s: a round, kept on its own seats (%s); with closure_verify acting the other package asks %s of %s and this stage none of its own; '
      'credited on that record (credit verify, %d names)' % (LOOK, going(run)['S1'], ' '.join(it['round_cure']['by']), ' '.join(seats2), new, len(seats2)), flush=True)

# ---------------------------------------------------------------- a note of the shot, closure_verify acting: the seats are asked of the new lock
QCNOTE = 'qc:S1:reel_judder_4-9'                  # (_reopen_scene.py: qcnote)
run = base / 'qcasked'
item, seats3 = held('qcasked')                    # (the round's own finding: kept, the other package's seats asked of the new lock, credited on their record)
re_, t, it = st(run, '5-reopen'), journal(run), ledger(run)[QCNOTE]
new, fix = re_['shots']['S1']['name'], going(run)['S1']
first, again = closing.verify_result(run, 'S1', fix).get(QCNOTE) or {}, closing.verify_result(run, 'S1', new).get(QCNOTE) or {}
assert first.get('outcome') == 'cured' and [v['name'] for v in first['votes']] and all(v['name'].startswith('verify_%s_' % fix) for v in first['votes']), \
    ('the row is about a note whose cure the seats saw on the version BEFORE the round', fix, first)
# THE SEATS ARE ASKED OF THE NEW LOCK about it: their record of that version names tasks of that version, and the item carries that answer
asked3 = [v['name'] for v in again.get('votes') or []]
assert again.get('outcome') == 'cured' and asked3 and set(asked3) <= set(seats3) and all(x in t and t[x].get('kind') != 'cmd' for x in asked3), \
    ('with closure_verify acting the seats were not asked of %s, the lock that goes on, about the note' % new, again, seats3)
v = it.get('verify') or {}
assert v.get('version') == new and v.get('outcome') == 'cured' and (it.get('after'), it.get('after_version')) == ('cured', new), ('the item does not carry their answer about the new lock', v, it.get('after_version'))
# ... so the item is theirs: this stage did not restate it, did not leave it at the scene's end, and names it in no entry
assert it['by'] != 'reopen' and it['state'] != 'left' and 'restated' not in it and 'was' not in it and 'reopen' not in it, ('this stage wrote over an item the seats took at the new lock', it['state'], it['by'], sorted(it))
rec = rj(run / 'film/delivery.json')
entry = rec.get('reopen_restated') or {}
assert QCNOTE not in json.dumps(entry) and not entry, ('the entry names a note the seats WERE asked of the version that goes on about', entry)
assert QCNOTE not in json.dumps(rec['lacks']), ('seen cured on the lock that goes on, and the film lacks it', rec['lacks'])
print('qcasked    %s, a note by qcsort that the seats of closure_verify saw cured on %s: a round is kept for %s; the seats are asked of %s about the note too (%s): cured; the item is '
      '%s by %s with their answer about %s, this stage restated nothing of it, and the delivery has no entry reopen_restated' % (
          QCNOTE, fix, ITEM, new, ' '.join(asked3), it['state'], it['by'], new), flush=True)
print('reopen_order ok')
