# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The delivery says what STANDS: the stage's sentences are read once more after the ledger's end
(lanework/reopen.py: Reopen.end, Reopen.counted, Reopen.sentences; docs/REOPEN.md step 1, "What the stage did, and
what stands").

The stage says three things in a sentence each, in entries of the film's delivery record beside `lacks`
(`reopen_first`, `reopen_worse`, `reopen_restated`). It says them BEFORE the ledger's end (Reopen.end is called
before closure.Closure.end: it leaves notes and writes `upstream` for that end to count), and the ledger's end can
leave open an item they name: where the closing standard of the ledger's other package acts, a settlement it does
not read as a closing on evidence becomes `left` by `closure`. One delivery then said of one item both "closed on
the first question" and "the settlement is no closing on evidence", and a second start of the scene took the first
away. Now the sentences are read once more after the ledger's end (Reopen.counted), on the ledger alone.

1. In process, MADE UP (a ledger constructed here, no scheduler, no session; "the ledger's end" is a settlement
   written here in the form the standard writes it):
   same       nothing changes between the two readings (M = 0): the entry is byte for byte what ONE reading
              writes, the delivery file is not written again, the log holds the sentence once
   left       one of two findings the first question closed is left by another writer between the readings: the
              entry names the one that stands under `items` and the other by value under `not_followed`, the
              sentence says how many were closed, how many did not stay so and how many stand; the log says the
              first sentence where the stage spoke and the second after the ledger's end
   again      a further scheduler on that ledger (a scene started again after its end): the same entry, the
              delivery file not written again
   reported   the standard only reports (the item stays the stage's note and carries `no_closing`): it stands
              as closed, with `reported`, and the sentence says that the standard only reports
   note       `reopen_restated`: a note that the ledger's end left open is not told as "stays closed": after
              that end the entry is taken out, and the log says so
   later      a finding the first question closed that ANOTHER WRITER SETTLED since (the stage's note in its
              history; now dismissed by a rule with a closing of its own, a note by a rule with a closing of
              its own, explained with no closing of its own): the ledger does not count it as open, so it is
              NOT under `not_followed`, and it does not stand on the first question, so it is not among
              `items`: it is listed by value under `closed_since` (with the closing of that settlement, None
              where the item carries none: the stage's own closing is not taken for it), and the sentence
              says that it stands closed by a later settlement, not on that answer. With no item left that
              stands on the first question the sentence says so
   watched    a note the first question closed whose shot a round kept for ANOTHER finding locked again, and
              that was credited after that round (a note by reopen still, with `reopen` saying which round):
              `reopen_first` says "no round of the data was ordered for them" and does not name it; the note
              beside it that no round touched is named
   onetool    the delivery's entry in a run made of ONE TOOL by the models mode (the scheduler's config says
              `models`: codex or claude; MADE UP: no run of this tree can carry the key): a finding closed on two
              seats that carry the two panel names is listed with ONE model, the tool, and "2 seats of one model
              (<tool>)"; without the key, with null and with "both": the two panel names, as before; with
              `no_codex`: claude, as before
   record     the stage's own record (stage/5-reopen.json) is not written by any of it
   off        with the stage's key absent nothing is written

2. Scenes (stand-in sessions).
   In every tree:
     plain    the first question closes the scene's finding and nothing leaves it open: `reopen_first` with no
              `not_followed`; the sentence is in the scene's log once, and no line "after the ledger's end"
   Only in a tree with the ledger's other package (checks/closing.py); in a tree without it this file says that
   they were NOT RUN. An open item of a look (said of the elected version, the fix goes on), all keys of that
   package acting; the item states what was measured of the version that goes on (plug word lookmeasured), and
   that package's standard lets no seat's answer stand against the item's own measurement:
     follows  CONTROL, no measurement on the item: the first question closes it, the standard follows: as
              `plain`
     act      the first question closes it, the standard (act) leaves it: ONE delivery says ONE thing: the lack
              `closure` names it, `reopen_first` lists it under `not_followed` and no item stands; the stage's
              record still says that the stage saw it cured
     twice    `act`, started again after its end: the entries are those of the first start
     stopc    `act`, killed at the first call of Reopen.counted (the ledger's end made, the sentences not read
              again) and started again: the entries are those of `act`
     report   the standard only reports: the item stands as the stage's note, the entry says `reported` and the
              sentence that the standard only reports; no lack names it
     note     `reopen_restated`: a note of the shot a kept round locked again, seen cured on the version before
              the round, which the standard (act) leaves: no entry names it as "stays closed"
"""
import json
import signal
import sys
import tempfile
import traceback
import types
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from _revise import root, rj, tree
from _reopen import ITEM, scene, scenes, ended, journal, st, ledger, going, last_line

import c2vtree  # noqa: E402,F401
import closure  # noqa: E402
import lib      # noqa: E402
import reopen   # noqa: E402

try:
    import closing  # noqa: E402
except ImportError:
    closing = None
OTHER = closing is not None and hasattr(closing, 'enforce') and hasattr(closing, 'measured_there')      # the ledger's other package, with its standard

LOOK, PLAIN = 'look:S1:drift', 'critic:S1:tint'     # (_reopen_scene.py: lookitem; plainnote)
ENTRIES = ('reopen_first', 'reopen_worse', 'reopen_restated')
AFTER = 'after the ledger\'s end'
SAYS = 'finding(s) were closed on the first question of the reopen stage'

# ---------------------------------------------------------------- the scenes are started first
base = root('reopen_stands')
ON = dict(reopen_rounds=1)
EARLY = 'nolabel lookitem lookearlier seencured'
ALL = dict(ON, closure_verify='act', closure_standard='act', closure_label='act')
JOBS = dict(plain=(base / 'plain', dict(config=ON, case='seencured')))
if OTHER:
    JOBS.update(follows=(base / 'follows', dict(config=ALL, case=EARLY)), act=(base / 'act', dict(config=ALL, case=EARLY + ' lookmeasured')),
                report=(base / 'report', dict(config=dict(ALL, closure_standard='report'), case=EARLY + ' lookmeasured')),
                note=(base / 'note', dict(config=dict(ON, closure_standard='act'), case='plainnote notevoted')))


def entries(run):
    rec = rj(run / 'film/delivery.json') or {}
    return {k: rec[k] for k in ENTRIES if k in rec}


def two_starts(n, case, kill):
    """One scene of `act` in two starts: the first to its end, or (kill) to the plug's stop at Reopen.counted; then started again.
    (exit code and output of each start, the entries and the ledger after the first, the bytes of the stage's record after the first)."""
    run = base / n
    one = scene(run, ALL, case=case + (' stopcounted' if kill else ''))
    at = dict(entries=entries(run), ledger=ledger(run), stage=(run / 'stage/5-reopen.json').read_bytes() if (run / 'stage/5-reopen.json').is_file() else None,
              done=(run / 'closure/end/done.json').is_file(), flag=(run / 'reopen/stopcounted.flag').is_file())
    two = scene(run, ALL, case=case + (' stopcounted' if kill else ''))
    return one, two, at


with ThreadPoolExecutor(3) as pool:
    a = pool.submit(scenes, JOBS, 6)
    b, c = (pool.submit(two_starts, 'twice', EARLY + ' lookmeasured', False), pool.submit(two_starts, 'stopc', EARLY + ' lookmeasured', True)) if OTHER else (None, None)
    got = a.result()
    TWICE, STOPC = (b.result(), c.result()) if OTHER else (None, None)
print('%d scenes ended' % (len(JOBS) + (2 if OTHER else 0)), flush=True)

FAILED = []                                         # every row is read, in process and of the scenes, and what does not hold is said of all of them at once


def check(fn):
    try:
        fn()
    except Exception:
        FAILED.append((fn.__name__, traceback.format_exc()))
    return fn


# ---------------------------------------------------------------- 1. in process, MADE UP
run = Path(tempfile.mkdtemp(prefix='reopen_stands-'))
for d in ('tasks', 'stage', 'reopen'):
    (run / d).mkdir(parents=True)
CFG = dict(reopen_rounds=1, closure='report', data=True)
lib.write_json(run / 'config.json', CFG)
lib.write_json(run / 'stage' / '5-reopen.json', dict(seen_cured=['review:S1:a', 'review:S1:b'], first=dict(cured=2)))      # (MADE UP: what the stage said it did)
STAGE_BYTES = (run / 'stage' / '5-reopen.json').read_bytes()
lib.C.RUN, LINES = run, []
lib.log = lambda *a: LINES.append(' '.join(str(x) for x in a))      # (what the run says: the scene's log)
lock = lambda name: dict(name=name, dir=str(run / 's' / ('lock_' + name) / 'work' / 'out'))      # noqa: E731
FX = dict(shots=dict(S1=dict(version='S1fix', dir=lock('S1fix')['dir'])))
SEATS = ['reopenseen0_1_0', 'reopenseen0_1_1']
SAID = '2 seats of one model (codex)'
delivery = lambda: (run / 'film' / 'delivery.json')      # noqa: E731
scheduler = lambda cfg=CFG: reopen.Reopen(dict(RUN=run, CFG=cfg, SET=run / 'set'), types.SimpleNamespace(until=None, ask=lambda jobs: {}))      # noqa: E731


def closed_first(key):
    """MADE UP: a finding as the first question leaves it closed (Reopen.settle): the stage's note, with the closing, the evidence and the answer in its label."""
    it = closure.add(run, 'review', 'S1', key, 'the weight sways out of the light', version='S1a')
    votes = [dict(seat='ck_S1a', model='codex', session=n, answer='cured') for n in SEATS]
    closure.settle(run, it['id'], 'note', 'reopen', 'its question was asked of S1fix, the version that goes on, before a round of the data was ordered (it was said of S1a): cured, by ' + SAID,
                   reopen_label=dict(order=False, verdict='upheld', seen=dict(how='asked', outcome='cured', of='S1a', on='S1fix', by=SEATS, votes=votes)), after='cured', after_version='S1fix',
                   evidence=dict(record='reopen/input.json', lock='S1fix', said_of='S1a', votes=votes, seats_said=SAID),
                   closing=dict(question='q', seats_said=SAID, asked_of=dict(version='S1fix', proof='p'), by=SEATS, author=None, answer='cured', margin={'asked': 2, 'against': 0, 'flip': 1, 'for': 2}))
    return it['id']


def one_reading(ids):
    """The sentence of `reopen_first` as ONE reading writes it (the words of the tree before the second reading existed), for these findings."""
    return ('%d finding(s) were closed on the first question of the reopen stage, and no round of the data was ordered for them: %s. That question closes a finding only '
            'where at least 2 seats all say cured. This entry is no lack' % (len(ids), '; '.join('%s (said of S1a, asked of S1fix: %s said cured)' % (i, SAID) for i in ids)))


ROW = lambda i: dict(id=i, shot='S1', said_of='S1a', asked_of='S1fix', seats=2, by=SEATS, models=['codex'], seats_said=SAID, record='reopen/input.json')      # noqa: E731
NO = dict(question='q', asked_of=dict(version='S1fix'), by=SEATS, answer='cured', lacks=['the item itself states the finding as measured of that version'])      # (MADE UP: `no_closing`)
WHY = 'the settlement is no closing on evidence (closure_standard): cured on S1fix by %s; the item itself states the finding as measured of that version' % ', '.join(SEATS)
A, B = closed_first('a'), closed_first('b')
r = scheduler()


@check
def same():
    r.end(FX)
    e, first = rj(delivery())['reopen_first'], delivery().read_bytes()
    assert e == dict(told_by='reopen', items=[ROW(A), ROW(B)], seats=2, closure_drop=2, what=one_reading([A, B])), e
    assert [x for x in LINES if SAYS in x] == ['5-reopen ' + one_reading([A, B])] or [x.split(' ', 1)[1] for x in LINES if SAYS in x] == [one_reading([A, B])], LINES
    said = list(LINES)
    assert r.counted(None) is None and delivery().read_bytes() == first and LINES == said, ('nothing changed between the two readings, and the second wrote or said something', LINES[len(said):])
    print('same       MADE UP ledger, nothing changes between the two readings: the entry is what one reading writes (%d items, no `not_followed`), the delivery file is not '
          'written again, the sentence is in the log once' % len(e['items']), flush=True)


@check
def left():
    r.end(FX)
    said = len(LINES)
    # "the ledger's end", MADE UP: B is left by the ledger, in the form the standard of the other package writes it (state, by, why, open_reason, no_closing)
    closure.settle(run, B, 'left', 'closure', WHY, open_reason={'class': 'still', 'detail': WHY}, no_closing=NO)
    assert [(h['state'], h['by']) for h in ledger(run)[B]['history']][-1] == ('note', 'reopen'), 'the row did not make its case: the stage\'s note is not in the item\'s history'
    r.counted(dict(left=[dict(id=B, why=WHY)]))
    e = rj(delivery())['reopen_first']
    assert e['items'] == [ROW(A)], ('a finding that the ledger\'s end left open is told as closed on the first question', [x['id'] for x in e['items']])
    assert e.get('not_followed') == [dict(id=B, shot='S1', said_of='S1a', asked_of='S1fix', state='left', by='closure', reason='still', why=WHY, no_closing=NO)], \
        ('the finding that did not stay closed is not listed by value', e.get('not_followed'))
    want = ('2 finding(s) were closed on the first question of the reopen stage, and no round of the data was ordered for them. 1 of them did not stay closed on that answer and the '
            'ledger counts each as open: %s (now left by closure: still). 1 stands as closed: %s (said of S1a, asked of S1fix: %s said cured). That question closes a finding only '
            'where at least 2 seats all say cured. This entry is no lack' % (B, A, SAID))
    assert e['what'] == want, e['what']
    new = LINES[said:]
    assert len(new) == 1 and new[0].endswith(want) and AFTER + ':' in new[0], ('the log does not say once, after the ledger\'s end, what changed', new)
    globals()['LEFT'] = (e, delivery().read_bytes())
    print('left       MADE UP: one of two findings the first question closed is left by the ledger between the readings: `items` holds the one that stands, `not_followed` the '
          'other by value (state, by, reason, why, no_closing); the log says it once, after the ledger\'s end', flush=True)
    print('left says  %s' % e['what'], flush=True)


@check
def again():
    assert 'LEFT' in globals(), 'the row `left` did not hold, and this row reads what it left'
    e, raw = globals()['LEFT']
    r2, said = scheduler(), len(LINES)              # a further scheduler on that ledger: the scene started again after its end
    r2.end(FX)
    r2.counted(dict(left=[dict(id=B, why=WHY)]))
    assert rj(delivery())['reopen_first'] == e and delivery().read_bytes() == raw, ('a second start changed the entry, or wrote the delivery again', rj(delivery()).get('reopen_first'))
    new = [x for x in LINES[said:] if SAYS in x]
    assert len(new) == 1 and AFTER not in new[0] and new[0].endswith(e['what']), ('the second start does not say the sentence once', new)
    print('again      MADE UP: a further scheduler on that ledger reads the same entry from the ledger alone (the stage\'s note in the item\'s history): the delivery is not '
          'written again', flush=True)


@check
def reported():
    C = closed_first('c')
    r3 = scheduler()
    r3.end(FX)
    with closure.ledger(run) as d:                  # the standard only reports, MADE UP: the item stays the stage's note and carries what would not stand
        next(x for x in d['items'] if x['id'] == C).update(no_closing=NO, open_reason={'class': 'still', 'detail': WHY})
    said = len(LINES)
    r3.counted(None)
    e = rj(delivery())['reopen_first']
    assert [x['id'] for x in e['items']] == [A, C] and e['items'][1] == dict(ROW(C), reported=dict(reason='still', detail=WHY)) and 'reported' not in e['items'][0], e['items']
    assert [x['id'] for x in e.get('not_followed') or []] == [B], e.get('not_followed')
    assert 'The ledger\'s closing standard only reports in this run (`closure_standard`), and it would not let 1 of those that stand do so: %s (still); here they stand as closed. ' % C \
        in e['what'] and '2 stand as closed' in e['what'] and e['what'].startswith('3 finding(s)'), e['what']
    assert len(LINES[said:]) == 1 and AFTER + ':' in LINES[-1], LINES[said:]
    closure.settle(run, C, 'left', 'reopen', 'put aside for the next row')      # (out of the way of the rows below)
    print('reported   MADE UP: the standard only reports (the item is the stage\'s note still and carries `no_closing`): it is among `items` with `reported`, and the sentence '
          'says that it stands as closed here and that the standard only reports', flush=True)


@check
def note():
    # a note of a shot that a kept round locked again, closed by a rule on the version before the round, that nobody asked of the version that goes on
    it = closure.add(run, 'qc', 'S1', 'reel_flash_4-9', 'shot S1, frames 4 to 9: flash', version='lock_S1c')
    closure.settle(run, it['id'], 'note', 'rule', 'the check does not raise it on S1fix', after='unverified', after_version='S1fixre1', after_why='nothing asked it of S1fixre1',
                   closing=dict(question='q', asked_of=dict(version='S1fix'), by='rule:qc_reel', answer='cured'),
                   restated=dict(verified=False, version='S1fixre1', raised_on='lock_S1c', round=1))
    fx = dict(shots=dict(S1=dict(version='S1fixre1', dir=lock('S1fixre1')['dir'])))
    r4, said = scheduler(), len(LINES)
    r4.end(fx)
    e = rj(delivery()).get('reopen_restated') or {}
    assert [x['id'] for x in e.get('items') or []] == [it['id']] and 'stay closed by an answer about the version BEFORE the round' in e['what'], ('the row did not make its case', e)
    closure.settle(run, it['id'], 'left', 'closure', 'the settlement is no closing on evidence (closure_standard): nobody asked its question of the delivered version',
                   open_reason={'class': 'unverified', 'detail': 'nobody asked its question of the delivered version'})
    r4.counted(None)
    assert 'reopen_restated' not in rj(delivery()), ('a note that the ledger\'s end left open is told as "stays closed"', rj(delivery()).get('reopen_restated'))
    new = [x for x in LINES[said:] if 'reopen_restated' in x or 'stay closed by an answer' in x]
    assert len(new) == 2 and AFTER not in new[0] and AFTER + ' the entry `reopen_restated` of the delivery is taken out' in new[1], new
    print('note       MADE UP: a note that stays closed by a rule\'s answer about the version before the round is named before the ledger\'s end; left by the ledger, it is '
          'no note any more: after that end the entry is taken out, and the log says so', flush=True)


@check
def later():
    # MADE UP: three findings the first question closed, then settled by ANOTHER WRITER, in the forms a later writer leaves
    rule = dict(question='does the check raise it on the version that goes on?', asked_of=dict(version='S1fix'), by='rule:qc_reel', answer='cured', margin=None)
    D, E, F = closed_first('d'), closed_first('e'), closed_first('f')
    r5 = scheduler()
    r5.end(FX)
    e = rj(delivery())['reopen_first']
    assert [x['id'] for x in e['items']] == [A, D, E, F] and 'closed_since' not in e, ('the row did not make its case: before the later settlements the three stand on the first question', e)
    said = len(LINES)
    closure.settle(run, D, 'dismissed', 'rule', 'the check does not raise it on S1fix', closing=rule)      # a closing of its own, on a dismissal
    closure.settle(run, E, 'note', 'rule', 'the check does not raise it on S1fix', closing=rule)           # a closing of its own, on a note
    closure.settle(run, F, 'explained', 'plan', 'the plan accounts for it')                                # no closing of its own: the item still carries the stage's
    led = ledger(run)
    assert all(('note', 'reopen') in [(h['state'], h['by']) for h in led[i]['history']] for i in (D, E, F)) and led[F]['closing']['by'] == SEATS and led[D]['closing'] == rule, \
        'the row did not make its case: the stage\'s note is not in the history of each, or the closings on the items are not as made up'
    r5.counted(None)
    e = rj(delivery())['reopen_first']
    assert 'closed_since' in e, ('a finding that another writer settled since is not listed under `closed_since`', sorted(e), [x['id'] for x in e.get('not_followed') or []])
    assert not {D, E, F} & {x['id'] for x in e.get('not_followed') or []}, \
        ('a finding that stands closed by a later settlement is listed among those that did not stay closed (the ledger does not count it as open)', e.get('not_followed'))
    assert [x['id'] for x in e['items']] == [A], ('a finding that stands closed by a later settlement is said to stand on the first question', [x['id'] for x in e['items']])
    row = lambda i, state, by, why, closing: dict(id=i, shot='S1', said_of='S1a', asked_of='S1fix', state=state, by=by, why=why, closing=closing)      # noqa: E731
    assert e['closed_since'] == [row(D, 'dismissed', 'rule', 'the check does not raise it on S1fix', rule), row(E, 'note', 'rule', 'the check does not raise it on S1fix', rule),
                                 row(F, 'explained', 'plan', 'the plan accounts for it', None)], ('the findings settled since are not listed by value', e['closed_since'])
    want = ('3 of them stand closed by a later settlement, not on that answer: %s (now dismissed by rule; closing by rule:qc_reel: cured); %s (now note by rule; closing by '
            'rule:qc_reel: cured); %s (now explained by plan; the item carries no closing of that settlement). 1 stands as closed on that answer: %s (said of S1a, asked of S1fix: '
            '%s said cured). That question closes a finding only where at least 2 seats all say cured. This entry is no lack' % (D, E, F, A, SAID))
    n = len(e['items']) + len(e.get('not_followed') or []) + len(e['closed_since'])
    assert e['what'].startswith('%d finding(s) were closed on the first question of the reopen stage, and no round of the data was ordered for them. ' % n) and e['what'].endswith(want), e['what']
    assert ' and the ledger counts each as open: ' not in e['what'] or all(i not in e['what'].split(' and the ledger counts each as open: ')[1].split('. ')[0] for i in (D, E, F)), e['what']
    new = LINES[said:]
    assert len(new) == 1 and AFTER + ':' in new[0] and new[0].endswith(e['what']), ('the log does not say once, after the ledger\'s end, what changed', new)
    print('later      MADE UP: three findings the first question closed are settled by another writer since (dismissed by a rule with its closing, a note by a rule with its '
          'closing, explained with no closing of its own): none is under `not_followed`, none among `items`; `closed_since` lists them by value (closing: that settlement\'s, '
          'None for the third although the item still carries the stage\'s)', flush=True)
    print('later says %s' % e['what'], flush=True)
    closure.settle(run, A, 'dismissed', 'rule', 'the check does not raise it on S1fix', closing=rule)      # ... and the last one that stood on the first question
    r5.counted(None)
    e = rj(delivery())['reopen_first']
    assert e['items'] == [] and [x['id'] for x in e['closed_since']] == [A, D, E, F] and 'None stands as closed on that answer. ' in e['what'] and \
        '4 of them stand closed by a later settlement, not on that answer: ' in e['what'], ('with no item left that stands on the first question the entry does not say so', e['what'])
    print('later none %s' % e['what'], flush=True)


@check
def watched():
    # MADE UP: G as Reopen.credited leaves a WATCHED note (the first question closed it; a round kept for another finding locked its shot again; seats that are not the
    # round's saw it cured in the new lock: a note by reopen, the closing of those seats, `reopen` with the round); H as the first question leaves one no round touched
    G, H = closed_first('g'), closed_first('h')
    with closure.ledger(run) as d:
        next(x for x in d['items'] if x['id'] == G).update(
            reopen=dict(round=1, record='reopen/r1/round.json', decision='kept', outcome='cured', credit='seats', watch=True), after_version='S1fixre1',
            reopen_credit=dict(how='seats', outcome='cured', version='S1fixre1', by=['reopenclose1_1_0', 'reopenclose1_1_1'], round=1))
    it = ledger(run)[G]
    assert (it['state'], it['by']) == ('note', 'reopen') and it['reopen_label']['seen']['outcome'] == 'cured' and it['closing']['answer'] == 'cured' and it['reopen']['watch'] is True, \
        'the row did not make its case: a note by reopen that the first question closed, with a round\'s credit on it'
    r6 = scheduler()
    r6.end(FX)
    r6.counted(None)
    e = rj(delivery())['reopen_first']
    ids = [x['id'] for x in e['items']]
    assert H in ids, ('the row did not make its case: the note beside it, which no round touched, is not named as closed on the first question', ids)
    assert G not in ids, ('a watched note that was credited after a round is named as closed on the first question with no round ordered for it', ids)
    assert G not in json.dumps(e), ('the entry of the first question names a note that a round credited', e['what'])
    print('watched    MADE UP: a note the first question closed and a round for another finding credited afterwards (`reopen`: round 1, credit seats) is not named under '
          '`reopen_first`; the note beside it that no round touched is (%s)' % H, flush=True)


@check
def onetool():
    # MADE UP: a finding the first question closed on two seats that carry the two PANEL names (codex, claude); its closing says no words, so the reading says its own
    K = closed_first('k')
    votes = [dict(seat='ck_S1a', model='codex', session=SEATS[0], answer='cured'), dict(seat='ckf_S1a', model='claude', session=SEATS[1], answer='cured')]
    with closure.ledger(run) as d:
        x = next(x for x in d['items'] if x['id'] == K)
        x['evidence'] = dict(x['evidence'], votes=votes)
        x['closing'] = {k: v for k, v in x['closing'].items() if k != 'seats_said'}
    two = (['claude', 'codex'], '2 seats: 1 of claude, 1 of codex')
    got = []
    for cfg, (models, words) in ((dict(CFG, models='codex'), (['codex'], '2 seats of one model (codex)')), (dict(CFG, models='claude'), (['claude'], '2 seats of one model (claude)')),
                                 (CFG, two), (dict(CFG, models=None), two), (dict(CFG, models='both'), two), (dict(CFG, no_codex=True), (['claude'], '2 seats of one model (claude)')),
                                 (dict(CFG, models='codex', fable=True), (['codex'], '2 seats of one model (codex)'))):
        one = scheduler(cfg)
        one.end(FX)
        e = rj(delivery())['reopen_first']
        row = next((x for x in e['items'] if x['id'] == K), None)
        assert row, ('the row did not make its case: the finding is not named as closed on the first question', [x['id'] for x in e['items']])
        said = {k: v for k, v in cfg.items() if k in ('models', 'no_codex', 'fable')}
        assert row['models'] == models, ('the delivery\'s entry lists the models of the seats otherwise than the tool that sat', said, row['models'])
        assert row['seats_said'] == words and '%s (said of S1a, asked of S1fix: %s said cured)' % (K, words) in e['what'], ('the delivery\'s sentence says the seats otherwise than the tool that sat', said, row['seats_said'])
        got.append('%s: %s' % (said or 'no key', words))
    print('onetool    MADE UP: the delivery\'s entry for a finding closed on the two panel names, by the scheduler\'s config: %s' % '; '.join(got), flush=True)


@check
def record():
    assert (run / 'stage' / '5-reopen.json').read_bytes() == STAGE_BYTES, 'the stage\'s own record was written by the readings of the sentences'
    print('record     the stage\'s own record (stage/5-reopen.json) is the bytes it was: it says what the stage did, the delivery what stands', flush=True)


@check
def off():
    run2 = Path(tempfile.mkdtemp(prefix='reopen_stands-off-'))
    (run2 / 'stage').mkdir()
    lib.C.RUN = run2
    try:
        o = reopen.Reopen(dict(RUN=run2, CFG=dict(closure='report'), SET=run2 / 'set'), None)
        assert o.end(FX) is None and o.counted(None) is None and o.counted(dict(left=[])) is None and not (run2 / 'film').exists(), 'with the stage\'s key absent the scene\'s end wrote something'
    finally:
        lib.C.RUN = run
    print('off        with the stage\'s key absent neither reading writes a byte', flush=True)


# ---------------------------------------------------------------- 2. the scenes
def read(n, fid, end=True):
    run = base / n
    if end:
        ended(run, *got[n])                         # (asked at each row: a scene that did not end fails its own rows, and the others are read)
    return run, st(run, '5-reopen'), ledger(run)[fid], rj(run / 'film/delivery.json')


def said_in_log(run):
    """The lines of the scene's log that say the sentence of `reopen_first`: (those of the stage before the ledger's end, those after it)."""
    lines = [x for x in (run / 'sched.log').read_text(errors='replace').splitlines() if SAYS in x]
    return [x for x in lines if AFTER not in x], [x for x in lines if AFTER in x]


def stands(n, fid):
    """The first question closed the finding and nothing left it open: the entry and the log are what one reading writes."""
    run, re_, it, rec = read(n, fid)
    e = rec.get('reopen_first') or {}
    assert (it['state'], it['by'], it['after']) == ('note', 'reopen', 'cured') and re_['seen_cured'] == [fid] and 'no_closing' not in it, (n, 'the row did not make its case', it['state'], it['by'])
    assert [r['id'] for r in e.get('items') or []] == [fid] and 'not_followed' not in e and 'reported' not in e['items'][0] and e['what'].startswith('1 ' + SAYS + ', and no round of the data was ordered for them: '), e
    before, after = said_in_log(run)
    assert len(before) == 1 and before[0].endswith(e['what']) and after == [] and AFTER not in (run / 'sched.log').read_text(errors='replace'), \
        (n, 'the sentence is not in the log exactly once, or the second reading said something', before, after)
    assert fid not in json.dumps(rec['lacks']), (n, rec['lacks'])
    return run, it, e


@check
def plain():
    run, it, e = stands('plain', ITEM)
    print('plain      %s is closed on the first question and stays so: `reopen_first` names it (%s), no `not_followed`; the sentence is in the scene\'s log once and the second '
          'reading says nothing%s' % (ITEM, e['items'][0]['seats_said'], '' if OTHER else ' (a tree without the ledger\'s other package)'), flush=True)


def not_followed(n, start=None):
    """The first question closed LOOK and the ledger's end left it: what must hold of the scene's end. Returns (run, the item, the entry)."""
    run = base / n
    if start:
        ended(run, *start)
    else:
        ended(run, *got[n])
    re_, it, rec = st(run, '5-reopen'), ledger(run)[LOOK], rj(run / 'film/delivery.json')
    # the row's own case: the stage closed it on its two seats, and the ledger's standard left it at the scene's end
    assert re_['seen_cured'] == [LOOK] and re_['first']['cured'] == 1 and re_['trials'] == [], (n, 'the row did not make its case: the stage did not close it on the first question', re_['seen_cured'])
    assert (it['state'], it['by']) == ('left', 'closure') and it['why'].startswith('the settlement is no closing on evidence (closure_standard)') and ('note', 'reopen') in [
        (h.get('state'), h.get('by')) for h in it.get('history') or []], (n, 'the row did not make its case: the standard did not leave the stage\'s closing', it['state'], it['by'], it.get('why'))
    e = rec.get('reopen_first') or {}
    # ONE delivery says ONE thing of the item: it is open (the lack `closure`), and the entry of the first question lists it as not followed
    assert LOOK in json.dumps(rec['lacks'].get('closure') or {}) and last_line(run)[0] >= 1, (n, rec['lacks'])
    assert e and e['items'] == [], (n, 'the delivery says of one item that it stays open and that it was closed on the first question', [r['id'] for r in e.get('items') or []], sorted(rec))
    assert len(e.get('not_followed') or []) == 1, (n, 'the finding that did not stay closed is not listed by value', e.get('not_followed'))
    nf, = e['not_followed']
    assert (nf['id'], nf['shot'], nf['state'], nf['by'], nf['reason'], nf['why']) == (LOOK, 'S1', 'left', 'closure', it['open_reason']['class'], it['why']) and nf['asked_of'] == going(run)['S1'], nf
    assert (nf.get('no_closing') == it['no_closing']) if isinstance(it.get('no_closing'), dict) else 'no_closing' not in nf, (nf.get('no_closing'), it.get('no_closing'))
    assert e['what'].startswith('1 ' + SAYS + ', and no round of the data was ordered for them. 1 of them did not stay closed on that answer and the ledger counts each as open: '
                                '%s (now left by closure: %s). None stands as closed. ' % (LOOK, nf['reason'])), e['what']
    return run, it, e, re_


@check
def follows():
    if not OTHER:
        print('follows    NOT RUN in this tree: it has no closing standard (checks/closing.py)', flush=True)
        return
    run, it, e = stands('follows', LOOK)
    print('follows    CONTROL: %s, closed on the first question with all keys of the other package acting; the standard follows: the entry and the log are what one reading '
          'writes' % LOOK, flush=True)


@check
def act():
    if not OTHER:
        print('act        NOT RUN in this tree: it has no closing standard (checks/closing.py)', flush=True)
        return
    run, it, e, re_ = not_followed('act')
    before, after = said_in_log(run)
    assert len(before) == 1 and len(after) == 1 and after[0].endswith(e['what']) and '1 ' + SAYS + ', and no round of the data was ordered for them: ' in before[0], (before, after)
    print('act        the first question closes %s (two seats) and the standard, acting, leaves it (%s). ONE delivery says one thing: the lack `closure` names it and '
          '`reopen_first` lists it under `not_followed` (left by closure: %s; no_closing %s), no item stands; the stage\'s record says seen_cured %s (what the stage did); the '
          'log says the stage\'s sentence, then once "after the ledger\'s end"' % (LOOK, ' '.join(it['why'].split())[:160], e['not_followed'][0]['reason'],
                                                                                 'named' if 'no_closing' in e['not_followed'][0] else 'not on the item', re_['seen_cured']), flush=True)
    print('act says   %s' % e['what'], flush=True)
    lack = (rj(run / 'film/delivery.json')['lacks'].get('closure') or {})
    print('act counts the scene\'s last line counts %d; lacks.closure says: %s' % (last_line(run)[0], ' '.join(str(lack.get('why') if isinstance(lack, dict) else lack).split())[:700]), flush=True)


def starts_equal(n, play, kill):
    (rc1, out1), two, at = play
    run = base / n
    if kill:
        assert rc1 == -signal.SIGKILL and out1.count('KILL after the ledger\'s end') == 1 and at['flag'] and at['done'], (n, 'the stop was not after the ledger\'s end', rc1, at['flag'], at['done'], out1[-2000:])
        was = at['ledger'][LOOK]
        assert (was['state'], was['by']) == ('left', 'closure'), (n, 'the row did not make its case: at the stop the ledger\'s end had not left the item', was['state'], was['by'])
    else:
        ended(run, rc1, out1)
    run, it, e, re_ = not_followed(n, two)
    ref = entries(base / 'act')
    now = entries(run)
    strip = lambda d: json.loads(json.dumps(d).replace(str(run), '<RUN>').replace(str(base / 'act'), '<RUN>'))      # noqa: E731
    cut = lambda d: {k: {kk: vv for kk, vv in v.items()} for k, v in d.items()}      # noqa: E731
    assert sorted(now) == sorted(ref) == ['reopen_first'], (n, sorted(now), sorted(ref))
    for k in ('what', 'seats', 'closure_drop', 'told_by', 'items'):
        assert strip(now['reopen_first'][k]) == strip(ref['reopen_first'][k]), (n, k, 'the entry of two starts is not the entry of one', now['reopen_first'][k], ref['reopen_first'][k])
    assert [(r['id'], r['state'], r['by'], r['reason']) for r in now['reopen_first']['not_followed']] == [(r['id'], r['state'], r['by'], r['reason']) for r in ref['reopen_first']['not_followed']], n
    if not kill:
        assert cut(now) == cut(at['entries']), (n, 'the second start changed the entries of the first', now, at['entries'])
    assert (run / 'stage/5-reopen.json').read_bytes() == at['stage'], (n, 'the stage\'s record was written again')
    return run, at


@check
def twice():
    if not OTHER:
        print('twice      NOT RUN in this tree: it has no closing standard (checks/closing.py)', flush=True)
        return
    run, at = starts_equal('twice', TWICE, False)
    print('twice      the scene of `act`, started again after its end: the entries of the delivery are those of the first start and of `act` (before the second reading the '
          'first start said "closed" and the second took the entry out); the stage\'s record is the bytes it was', flush=True)


@check
def stopc():
    if not OTHER:
        print('stopc      NOT RUN in this tree: it has no closing standard (checks/closing.py)', flush=True)
        return
    run, at = starts_equal('stopc', STOPC, True)
    e0 = at['entries'].get('reopen_first') or {}
    print('stopc      killed at the first call of counted (the ledger\'s end made; the delivery then said: %d standing, %d not followed) and started again: the entries are '
          'those of `act`' % (len(e0.get('items') or []), len(e0.get('not_followed') or [])), flush=True)


@check
def report():
    if not OTHER:
        print('report     NOT RUN in this tree: it has no closing standard (checks/closing.py)', flush=True)
        return
    run, re_, it, rec = read('report', LOOK)
    assert (it['state'], it['by']) == ('note', 'reopen') and isinstance(it.get('no_closing'), dict) and isinstance(it.get('open_reason'), dict), \
        ('the row did not make its case: the standard, reporting, did not say on the item that it would not follow', it['state'], it['by'], sorted(it))
    e = rec.get('reopen_first') or {}
    assert len(e.get('items') or []) == 1, ('the finding does not stand in the entry', e)
    row, = e['items']
    assert row['id'] == LOOK and row.get('reported') == dict(reason=it['open_reason']['class'], detail=it['open_reason']['detail']) and 'not_followed' not in e, e
    assert 'They stand as closed: ' in e['what'] and 'only reports in this run (`closure_standard`), and it would not let 1 of those that stand do so: %s (%s); here they stand as closed' % (
        LOOK, row['reported']['reason']) in e['what'], e['what']
    assert LOOK not in json.dumps(rec['lacks']), ('the standard only reports, and the delivery names the finding as a lack', rec['lacks'])
    before, after = said_in_log(run)
    assert len(before) == 1 and len(after) == 1 and after[0].endswith(e['what']), (before, after)
    print('report     the standard only reports: %s stays the stage\'s note (no_closing on the item, reason %s). The delivery says that it stands as closed and that the standard '
          'only reports and would not let it stand (`reported`); no lack names it' % (LOOK, row['reported']['reason']), flush=True)


@check
def note_left():
    if not OTHER:
        print('note       NOT RUN in this tree: it has no closing standard (checks/closing.py)', flush=True)
        return
    run, re_, it, rec = read('note', PLAIN)
    new = (re_['shots'].get('S1') or {}).get('name')
    assert new and (re_['trials'] or [{}])[0].get('kept') is True and (it.get('restated') or {}).get('version') == new, ('the row did not make its case: no kept round locked the shot of the note again', new, it.get('restated'))
    assert (it['state'], it['by']) == ('left', 'closure'), ('the row did not make its case: the standard did not leave the note', it['state'], it['by'], ' '.join(str(it.get('why')).split())[:300])
    assert PLAIN not in json.dumps(rec.get('reopen_restated') or {}), ('a note that the ledger\'s end left open is told as "stays closed"', rec.get('reopen_restated'))
    assert PLAIN in json.dumps(rec['lacks'].get('closure') or {}), rec['lacks']
    log = (run / 'sched.log').read_text(errors='replace').splitlines()
    first = [x for x in log if 'stay closed by an answer about the version BEFORE the round' in x and PLAIN in x and AFTER not in x]
    back = [x for x in log if AFTER in x and 'reopen_restated' in x]
    assert len(first) == 1 and len(back) == 1, ('the log does not say the sentence of before the ledger\'s end and, after it, that it no longer holds', first, back)
    print('note       %s, a note seen cured on %s that a kept round locked again, is named as "stays closed" before the ledger\'s end; the standard, acting, leaves it: after '
          'that end no entry names it, the lack `closure` does, and the log says that the entry was taken back' % (PLAIN, going(run)['S1']), flush=True)


for name, text in FAILED:
    print('FAILED %s\n%s' % (name, text), flush=True)
assert not FAILED, [name for name, _ in FAILED]
print('reopen_stands ok')
