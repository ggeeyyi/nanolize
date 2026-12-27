# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The first question of the reopen stage makes TWO decisions, and each reads the votes (lanework/reopen.py:
first_number, further, seats_said, Reopen.sighting, Reopen.seen, Reopen.sentences).

  ORDER a round     any valid answer `still there` or `worse`, from any seat
  CLOSE without     every answer says `cured`, and the seats that say so are at least max(2, closure_drop): never
  a round           one seat. A finding with fewer seats is put to FURTHER seats up to that number (new sessions
                    under names of their own, the same pairs, the same question). A whole `cured` record of
                    fewer seats that the item carries is NOT ENOUGH and its names are NOT COUNTED: the stage asks
                    its own seats, the full number, and closes only on those; the record stays beside
                    (`seen.short`). A closing names either a record's seats, all of them, or the stage's own
                    sessions, never a mix. Fewer valid `cured` answers: nothing closed, left with the reason.
                    Every answer row says its model, and seats of ONE model are said as that

In process, without a scene (rows number, seats_further, words, record_short, record_votes): the number, the
further seats and their families, the words, and the reading of a record the item carries (a `cured` of fewer
seats is not enough: the stage's seats are to be asked, the record kept beside; a record that does not say cured
orders by its votes).
Whole scenes, side by side. The item is one another writer left with its reach, said of the elected version while
the fix goes on (the scenes `earlier` and `egone` of reopen_seen.py); it names no seats, so the stage asks ONE seat
of its own choosing (the seat of the review of the version it was said of, `ck_<version>`) and, since this commit,
a second. The stand-in scene has Codex judges only.
     second    one seat in the item: a SECOND is asked (added1, a new session, the same pictures and question);
               both say cured: no round, closed on TWO, with the one-model words; the delivery names the finding,
               how many seats of which model, the two versions, in an entry beside the lacks and in the scene's log
     two       the item names two seats of one family: nobody is added; closed, with the one-model words
     fam       the item names one seat of the family claude: the added seat is a Codex seat; closed on two seats
               of two families, and the words say which (never "one model")
     onestill  one seat says cured and the second still there: a round is ORDERED (and kept)
     mute      the second gives no valid answer: nothing closed, no round; LEFT with the count in the reason
     drop1     `closure_drop: 1`: a second seat is asked all the same, and one `cured` alone closes nothing: left
     drop1gone `closure_drop: 1`, both say cured: closed on two, and the delivery's sentence says that the stage
               is stricter there than the tree's closing
     three     `closure_drop: 3`: the stage asks up to three seats; closed on three
     blindsaw  one seat cannot tell and one sees it: a round is ORDERED (the worst answer of the two is
               "unverified" by the base's list: the ordering does not read that list)
   In process, by value on made configs (`one_tool`): a run made of ONE TOOL by the models mode (the config's own
   `models`: codex or claude) is read as one with `no_codex` is: every seat is a session of that tool, the words
   are "N seats of one model (<tool>)", the seats the stage adds are named for the tool; `models` absent, null or
   "both" changes no line; `models` is read before `no_codex`.
     threeblind  the item names THREE seats of its own, more than the number (2): nobody is added and none is
               left out; two say cured and the third cannot tell: NOTHING CLOSES (every answer must say cured,
               not only as many as the number), no round; left with the count in the reason
     oneworse  the first seat says WORSE and the second still there: the first answer is `worse` (the stage's
               record counts it as worse, not as still there), a round is ORDERED (and kept)
     vone      the item carries a whole `cured` record of ONE seat about the version that goes on: not enough,
               and not counted. The stage asks its own two seats, both say cured: closed on THOSE two; the
               record's name is in no closing, and the record is named beside (`seen.short`, `evidence.short`).
               The ledger's standard, where the tree has it, never reads this as no closing; the KIND it reads
               is printed as a fact and not held by this row (it is decided in that package's file: where it
               reads the record the item carries before the stage's closing, one_seat_check by the record's name)
     vonestill the same, and ONE of the stage's own seats says still there: nothing closes, a round is ORDERED,
               and the words say whose answer held it; the record's cured and the other seat's closed nothing
     lookmute  an OPEN item a LOOK raised with its reach (no label, no seats of its own): a second seat is asked;
               one cured alone closes nothing: left
     lookonestill  the same item, the first seat says cured and the second (as the stand-in session answers) still
               there: nothing closes, a round is ORDERED on the second seat's sighting (the erring first seat of
               the review's lq2_cured, as `onestill` is its fq1_wrong for an item with a reach)
"""
import json
import tempfile
import traceback
from pathlib import Path

from _revise import root, rj, tree
from _reopen import scenes, ended, journal, st, ledger, going, farm, round_tasks, untouched, last_line, credited, seated, standard, READ, task_records

import reopen

SEAT, LOOK = 'review:S1:sway', 'look:S1:drift'
OWN = 'the seat of the stage\'s choosing'             # for an item that names no seats: the seat of the review of the version it was said of (ck_<version>)
ONE_MODEL = '2 seats of one model (codex)'

# ---------------------------------------------------------------- 1. the scenes
base = root('reopen_first')
ON = dict(reopen_rounds=1)
OTHER, EARLY = 'nolabel seatlabel seatearlier', 'nolabel lookitem lookearlier'
CASES = dict(second=OTHER + ' seencured', two=OTHER + ' twoseats seencured', fam=OTHER + ' seatclaude seencured', onestill=OTHER + ' seencured seenone',
             mute=OTHER + ' seencured seenmute', blindsaw=OTHER + ' seenblind seenone', vone=OTHER + ' verifycured verifyone seencured',
             vonestill=OTHER + ' verifycured verifyone seencured seenone', lookmute=EARLY + ' seencured seenmute',
             lookonestill=EARLY + ' seencured seenone', threeblind=OTHER + ' threeseats seencured seenthirdblind', oneworse=OTHER + ' seenworse seenone')
JOBS = {n: (base / n, dict(config=ON, case=case)) for n, case in CASES.items()}
JOBS['drop1'] = (base / 'drop1', dict(config=dict(ON, closure_drop=1), case=OTHER + ' seencured seenmute'))
JOBS['drop1gone'] = (base / 'drop1gone', dict(config=dict(ON, closure_drop=1), case=OTHER + ' seencured'))
JOBS['three'] = (base / 'three', dict(config=dict(ON, closure_drop=3), case=OTHER + ' seencured'))
got = scenes(JOBS, width=8)

# ---------------------------------------------------------------- 2. in process: the number, the further seats, the words, a record
FAILED = []                                         # every row is read, in process and of the scenes, and what does not hold is said of all of them at once


def check(fn):
    try:
        fn()
    except Exception:
        FAILED.append((fn.__name__, traceback.format_exc()))
    return fn


one, cdx, cld = [dict(name='review', model='codex')], dict(fable=False), dict(fable=True)
nc = dict(no_codex=True, fable=True)                # a run that starts no Codex session: every seat is a Claude session, whatever it is called
said = reopen.seats_said


@check
def number():
    num = reopen.first_number
    assert [num(c) for c in ({}, dict(closure_drop=2), dict(closure_drop=1), dict(closure_drop=0), dict(closure_drop=None), dict(closure_drop=3), dict(closure_drop=5))] == [2, 2, 2, 2, 2, 3, 5], \
        'the first question takes max(2, closure_drop) seats: never one, whatever the key says'


@check
def seats_further():
    assert reopen.families(cdx) == ['codex'] and reopen.families(cld) == ['codex', 'claude'] and reopen.families({}) == ['codex']
    assert reopen.further(one, cdx) == one + [dict(name='added1', model='codex')], 'one seat in the item: a second is added'
    assert reopen.further(one, cld) == one + [dict(name='added1', model='claude')], 'a run with two families: the added seat is of the family the finding has no seat of'
    assert reopen.further([dict(name='review', model='claude')], cld) == [dict(name='review', model='claude'), dict(name='added1', model='codex')]
    both = [dict(name='ck_S1a', model='codex'), dict(name='ckf_S1a', model='claude')]
    assert reopen.further(both, cld) == both and reopen.further(both + one, cdx) == both + one, 'a finding with as many seats as the question takes gets none'
    assert reopen.further(one, dict(cld, closure_drop=3)) == one + [dict(name='added1', model='claude'), dict(name='added2', model='codex')], 'the key above 2: up to that number'
    assert reopen.further(one, dict(cdx, closure_drop=1)) == one + [dict(name='added1', model='codex')], 'the key at 1: a second seat all the same'
    assert reopen.further([], cdx) == [dict(name='added1', model='codex'), dict(name='added2', model='codex')]
    import inspect
    assert list(inspect.signature(reopen.further).parameters) == ['seats', 'cfg'], 'no answer of another record counts for a seat: the function takes none'
    twice = [dict(name='review', model='codex'), dict(name='review', model='codex')]      # one seat named twice is one session (owner_views.checks): it counts once
    assert reopen.further(twice, cdx) == twice + [dict(name='added1', model='codex')], 'a seat the item names twice was counted twice'
    assert reopen.families(nc) == ['claude'] and reopen.further(one, nc) == one + [dict(name='added1', model='claude')], 'a run without Codex has Claude judges only'


@check
def one_tool():
    # BY VALUE, on made configs (no run of this tree can carry `models`: the key is the models mode's, of a tree that has that mode)
    tool, both = getattr(reopen, 'one_tool', None), [dict(name='ck_S1a', model='codex'), dict(name='ckf_S1a', model='claude')]
    assert tool, 'the stage has no reading of the ONE TOOL of a run (reopen.one_tool): a run made of one tool by `models` is read as a run of both'
    # 1. `models` absent, null or "both": a run of both, and every line is what it is without the key
    assert tool({}) is None and tool(None) is None and tool(cdx) is None and tool(cld) is None and tool(nc) == 'claude', 'without `models` the tool of a run is what `no_codex` says, as before'
    for same in (dict(), dict(models=None), dict(models='both')):
        for base in ({}, cdx, cld, nc, dict(cld, closure_drop=3)):
            c = dict(base, **same)
            assert (tool(c), reopen.families(c), reopen.further(one, c), reopen.further([], c), said(both, c)) == \
                (tool(base), reopen.families(base), reopen.further(one, base), reopen.further([], base), said(both, base)), ('a run of both reads otherwise with `models` absent, null or "both"', c)
    assert said(both, cld) == said(both, dict(cld, models='both')) == '2 seats: 1 of claude, 1 of codex' and said(both, nc) == '2 seats of one model (claude)'
    # 2. `models` codex, `models` claude: ONE tool sits on every seat, whatever the seat is named and whatever `fable` says
    for name in ('codex', 'claude'):
        for more in ({}, dict(fable=True), dict(fable=False)):
            c = dict(more, models=name)
            assert tool(c) == name, ('a run made of one tool by `models` is not read as one', c, tool(c))
            assert [reopen.sits(m, c) for m in ('codex', 'claude', None)] == [name, name, None], ('a seat of a run of one tool is sat by another tool, or a row that names no model is given one', c)
            assert said(both, c) == '2 seats of one model (%s)' % name, ('two sessions of one tool on the two panel names are said as two models', c, said(both, c))
            assert said(both + one, c) == '3 seats of one model (%s)' % name and said([dict(session='a'), dict(model='claude')], c) == '2 seats: 1 of %s, 1 whose model the record does not name' % name, c
            # THE CHOICE: the seats the stage adds are named for the tool (one panel name), as many as fill the number up
            assert reopen.families(c) == [name], ('a run of one tool has one family in this stage: its tool', c, reopen.families(c))
            assert reopen.further(one, c) == one + [dict(name='added1', model=name)], ('one seat in the item: ONE seat is added, named for the tool', c, reopen.further(one, c))
            assert reopen.further([], c) == [dict(name='added1', model=name), dict(name='added2', model=name)], ('no seat in the item: TWO are added, both named for the tool', c)
            assert reopen.further(both, c) == both, ('two seats of its own (the two panel names): none is added, and they keep their names', c)
            assert reopen.further(both, dict(c, closure_drop=3)) == both + [dict(name='added1', model=name)] and \
                reopen.further(one, dict(c, closure_drop=3)) == one + [dict(name='added1', model=name), dict(name='added2', model=name)], ('with closure_drop 3: up to three, the added ones named for the tool', c)
    # 3. `models` beside `no_codex`: the mode the run was made in is read first; "both" leaves `no_codex` its word
    for c, name in ((dict(models='codex', no_codex=True), 'codex'), (dict(models='claude', no_codex=True), 'claude'), (dict(models='both', no_codex=True), 'claude'), (dict(models=None, no_codex=True), 'claude')):
        assert tool(c) == name and said(both, c) == '2 seats of one model (%s)' % name, ('`models` beside `no_codex`: the mode is read first, and "both" or null leaves `no_codex` its word', c, tool(c), said(both, c))
    # 4. a value that is no mode names no tool (the door of the models mode refuses such a config before a run is made)
    odd = [tool(dict(models=v)) for v in ('gpt', '', True, 1, ['codex'])] + [tool(dict(models='gpt', no_codex=True))]
    assert odd == [None] * 5 + ['claude'], ('a value of `models` that is no mode names a tool', odd)
    for text in (said(both, dict(models='codex')), said(both, dict(models='claude', fable=True))):
        assert 'agree' not in text and 'both' not in text and 'two models' not in text and 'models' not in text, ('seats of one model, said as if two models agreed', text)


@check
def words():
    assert said([dict(model='codex'), dict(model='codex')]) == ONE_MODEL and said([dict(model='claude')] * 3) == '3 seats of one model (claude)' and said([dict(model='codex')]) == '1 seat of one model (codex)'
    assert said([dict(model='claude'), dict(model='codex')]) == '2 seats: 1 of claude, 1 of codex' and said([dict(model='codex'), dict(model='claude'), dict(model='codex')]) == '3 seats: 1 of claude, 2 of codex'
    assert said([dict(session='a'), dict(session='b')]) == '2 seats whose model the record does not name' and said([dict(session='a'), dict(model='codex')]) == '2 seats: 1 of codex, 1 whose model the record does not name'
    # the words follow the kind of session that answers: in a run without Codex two seats called codex and claude are both Claude sessions
    assert said([dict(model='codex'), dict(model='claude')], nc) == '2 seats of one model (claude)' and said([dict(model='codex'), dict(model='claude')], cld) == '2 seats: 1 of claude, 1 of codex', \
        'two seats that are both Claude sessions were said as two models'
    for text in (said([dict(model='codex'), dict(model='codex')]), said([dict(session='a'), dict(session='b')]), said([dict(model='codex'), dict(model='claude')], nc)):
        assert 'agree' not in text and 'both' not in text and 'two models' not in text and 'models' not in text, ('seats of one model, said as if two models agreed', text)


LOCKS = {'S1a': dict(valid=True, name='S1a')}
stage = reopen.Reopen.__new__(reopen.Reopen)
stage.current, stage.ns, stage.cfg = {'S1': dict(name='S1fix')}, dict(locked=lambda name, sid: LOCKS[name]), {}
# CONSTRUCTED: the voters of the records below are judging seats of a run that ended (the two records a task leaves; no scheduler in this section):
# a record is read in place of the stage's question only where its votes name such seats (reopen_seats.py holds that rule)
stage.run = Path(tempfile.mkdtemp(prefix='reopen_first-in-'))
for voter in ('verify_1', 'verify_2', 'verify_3'):
    task_records(stage.run, voter, 'claude', 'q')
see = lambda cfg=None, **it: (setattr(stage, 'cfg', cfg or {}), stage.sighting(dict(dict(id='x', shot='S1', text='t', reopen_label=dict(order=True, verify='seats')), **it)))[1]
yes = lambda n: dict(name=n, outcome='cured', reason='r')
tell = lambda n, o: dict(name=n, outcome=o, reason='r')
rec = lambda votes, o='cured', **more: dict(verify=dict(version='S1fix', before='S1a', outcome=o, votes=votes, question='q', why='w', **more))


@check
def record_short():
    # a whole `cured` of ONE seat: not enough, and it closes nothing. The stage's seats are to be asked; the record is kept beside, counted in nothing
    s = see(version='S1a', **rec([yes('verify_1')]))
    assert s['how'] == 'ask' and 'outcome' not in s and 'by' not in s and 'counted' not in s, s
    assert 'short' in s, ('the record that was not counted is not kept beside for the reader (seen.short)', sorted(s))
    assert s['short'] == dict(record='verify', by=['verify_1'], votes=[dict(session='verify_1', answer='cured')], need=2, question='q'), s['short']
    s = see(version='S1a', **rec([yes('verify_1')], pin='file-of-S1fix'))
    assert s['how'] == 'ask' and s['short']['pin'] == 'file-of-S1fix', ('the record that stays beside keeps the file it names', s)
    s = see(**rec([yes('verify_1')]))               # ... and where nobody can be asked (no version to put beside it): not asked, not closed, and the reason says both
    assert (s['how'], s['ground'], s['seen']) == ('not asked', 'neither', False) and s['short']['by'] == ['verify_1'], s
    assert 'the answer cured of 1 seat whose model the record does not name' in s['why'] and 'only on 2 seats; no seat of the stage could be asked' in s['why'] and 'verify_1' in s['why'], s['why']
    s = see(version='S9z', **rec([yes('verify_1')]))    # ... or the lock of the version it was said of is not there
    assert (s['how'], s['ground']) == ('not asked', 'no lock') and 'no seat of the stage could be asked' in s['why'], s
    s = see(version='S1a', **rec([yes('verify_1'), yes('verify_2')]))      # two seats: the record closes, on its own seats, all of them
    assert (s['how'], s['outcome'], s['by'], s['seen']) == ('record', 'cured', ['verify_1', 'verify_2'], False) and 'short' not in s and s['saw'] == [] and s['cannot_tell'] == [], s
    s = see(dict(closure_drop=3), version='S1a', **rec([yes('verify_1'), yes('verify_2')]))      # ... and with the key at 3 two are not enough
    assert s['how'] == 'ask' and s['short']['by'] == ['verify_1', 'verify_2'] and s['short']['need'] == 3, s
    s = see(dict(closure_drop=1), version='S1a', **rec([yes('verify_1')]))      # the key at 1: one seat's cured closes nothing all the same
    assert s['how'] == 'ask' and s['short']['by'] == ['verify_1'] and s['short']['need'] == 2, ('with closure_drop 1 one seat\'s record closed the finding', s)


@check
def record_votes():
    # THE ORDERING READS THE VOTES: a record that does not say cured orders where one of its votes says the finding is there
    s = see(version='S1a', **rec([tell('verify_1', 'still there'), tell('verify_2', 'unverified')], 'unverified'))
    assert (s['how'], s['outcome'], s['seen'], s.get('record_outcome')) == ('record', 'still there', True, 'unverified') and s['saw'] == ['verify_1'] and s['cannot_tell'] == ['verify_2'], s
    assert 'the record itself says unverified' in s['why'], s['why']
    s = see(version='S1a', **rec([tell('verify_1', 'unverified'), tell('verify_2', 'worse'), tell('verify_3', 'still there')], 'unverified'))
    assert (s['outcome'], s['seen'], s['saw']) == ('worse', True, ['verify_2', 'verify_3']), ('the worst of the answers that say it is there', s)
    s = see(version='S1a', **rec([tell('verify_1', 'unverified'), tell('verify_2', 'cured')], 'unverified'))
    assert (s['how'], s['outcome'], s['seen']) == ('record', 'unverified', False) and 'record_outcome' not in s and s['saw'] == [] and s['cannot_tell'] == ['verify_1'], ('nobody saw it: not ordered', s)
    s = see(version='S1a', **rec([tell('verify_1', 'still there'), tell('verify_2', 'cured')], 'still there'))
    assert (s['outcome'], s['seen']) == ('still there', True) and 'record_outcome' not in s and s['saw'] == ['verify_1'], s


print('in process (%s): the first question takes max(2, closure_drop) seats; a finding with fewer gets further seats (added<k>), of the family it has fewest of; seats of one model are '
      'said as that; a whole cured record of fewer seats is not enough and not counted (the stage\'s seats are asked); a record that does not say cured orders by its votes'
      % ('all rows hold' if not FAILED else 'NOT: ' + ', '.join(n for n, _ in FAILED)), flush=True)

# ---------------------------------------------------------------- 3. the scenes, one by one
def read(n, fid=SEAT):
    run = base / n
    ended(run, *got[n])                             # (asked at each row: a scene that did not end fails its own rows, and the others are read)
    led, t = ledger(run), journal(run)
    it = led[fid]
    # (this question has NO control twin, whatever the seat's name: its schema, judge/owner_check_schema.json, has no answer "tie", and the
    # tree makes a twin only for a question that has one; common/lib.py _control. Held here: every task of the question is a seat)
    asked = sorted(x for x in t if x.startswith('reopenseen'))
    assert not [x for x in asked if not x[-1].isdigit()], (n, 'a task of the first question that is no seat', asked)
    return run, st(run, '5-reopen'), it, t, it['reopen_label']['seen'], asked


def elected(run, sid='S1'):
    return st(run, '4-shots')['shots'][sid]['winner']


def told(run):
    return rj(run / 'film/delivery.json') or {}


def log_of(run):
    return (run / 'sched.log').read_text(errors='replace')


def same_question(run, asked):
    """Every seat of one point was given the same question and the same pictures: the prompts are one text, and the
    files each session was handed are the same bytes under the same names."""
    texts = {(run / 's' / x / 'PROMPT.md').read_text() for x in asked}
    files = {json.dumps(rj(run / 's' / x / 'attachments.json'), sort_keys=True) for x in asked}
    assert len(texts) == 1 and len(files) == 1, ('the seats of one point were not asked the same question of the same pictures', asked)
    return texts.pop()


def closed(n, fid, names, seats, words, need=2, kinds=('closed_evidence',)):
    """Closed on the first question: no round, nothing of the lane; a note by the stage whose closing names exactly
    `names`, whose answer rows say cured each and name the seat and its model, and whose words say how many seats
    of which models. The ledger's standard, where the tree has it, reads it as closed on evidence (kinds; None:
    not held here, the row says what it holds instead and why). The delivery names it in the entry `reopen_first`,
    beside the lacks, and the scene's log says the same sentence."""
    run, re_, it, t, seen, asked = read(n, fid)
    on, of = going(run)['S1'], elected(run)
    untouched(run)
    assert re_['trials'] == [] and re_['ordered'] == [] and round_tasks(t) == [] and not (run / 'reopen/r1').exists() and farm(run) == going(run), (n, re_['trials'])
    assert re_['seen_cured'] == [fid] and re_['not_seen'] == {} and (it['state'], it['by'], it['after'], it['after_version']) == ('note', 'reopen', 'cured', on), (n, it['state'], it['by'])
    cl, ev = it['closing'], it['evidence']
    assert cl['by'] == names and len(set(names)) == len(names) >= need == seen['need'], (n, 'the closing does not name the seats that answered, at least %d' % need, cl['by'], seen.get('need'))
    assert cl['margin'] == {'asked': len(names), 'for': len(names), 'against': 0, 'flip': 1} and cl['answer'] == 'cured' and cl['asked_of']['version'] == on, (n, cl)
    assert [v['session'] for v in ev['votes']] == names and all(v['answer'] == 'cured' for v in ev['votes']) and ev['votes'] == seen['votes'], (n, ev['votes'])
    mine, seats = [v for v in ev['votes'] if v['session'].startswith('reopenseen')], [('ck_' + of if s == OWN else s, m) for s, m in seats]
    assert [(v['seat'], v['model']) for v in mine] == seats and [v['session'] for v in mine] == asked, (n, 'every answer row of a seat the stage asked says its seat and its model', mine)
    assert 'seats_said' in cl and 'seats_said' in ev and 'seats_said' in seen, (n, 'the closing of the first question does not say how many seats of which models (closing.seats_said)', sorted(cl), sorted(ev))
    assert seen['seats_said'] == cl['seats_said'] == ev['seats_said'] == words and it['why'].endswith('cured, by ' + words), (n, 'the closing does not say how many seats of which models', seen.get('seats_said'), it['why'])
    assert seated(run, fid) == names                # every name is a judging seat of the run that ended, none of them an author of anything
    if kinds:
        assert standard(run, fid, want=kinds) in (None,) + tuple(kinds)      # (two names or more: the ledger's standard, where the tree has it, reads the closing as evidence)
    # the delivery: an entry beside the lacks, one sentence, the same in the scene's log; no lack of its own, and the closed finding is in no lack
    rec = told(run)
    e = rec.get('reopen_first') or {}
    assert [r['id'] for r in e.get('items') or []] == [fid] and e.get('told_by') == 'reopen', (n, 'the delivery does not name the finding the first question closed', e)
    row = e['items'][0]
    assert {k: row[k] for k in ('shot', 'said_of', 'asked_of', 'seats', 'by', 'seats_said')} == dict(shot='S1', said_of=of, asked_of=on, seats=len(names), by=names, seats_said=words), (n, row)
    assert row['models'] == sorted({m for _, m in seats}) and row['record'] == ev['record'] and e['seats'] == need, (n, row, e.get('seats'))
    assert fid in e['what'] and 'said of %s, asked of %s: %s said cured' % (of, on, words) in e['what'] and 'only where at least %d seats all say cured' % need in e['what'], (n, e['what'])
    counted = [r for r in rec['lacks'].values() if isinstance(r, dict) and r.get('what')]      # (what the last line counts: filmwork/deliver.py lines)
    assert 'reopen_first' not in rec['lacks'] and fid not in json.dumps(rec['lacks']) and last_line(run)[0] == len(counted), (n, 'the entry is counted as a lack', rec['lacks'], last_line(run))
    lines = [x for x in log_of(run).splitlines() if e['what'] in x]
    assert len(lines) == 1 and '5-reopen' in lines[0], (n, 'the scene\'s log does not say the sentence at its end', e['what'])
    assert 'reopen_worse' not in rec and 'reopen_restated' not in rec, (n, sorted(rec))
    return run, it, seen, asked, e


def left(n, fid, cls='unverified'):
    """Not closed and not ordered: no round, left by the stage with the reason, told by the ledger's end; the
    delivery has no entry of a first-question closing."""
    run, re_, it, t, seen, asked = read(n, fid)
    untouched(run)
    assert re_['trials'] == [] and re_['ordered'] == [] and round_tasks(t) == [] and farm(run) == going(run), (n, re_['trials'])
    assert re_['seen_cured'] == [] and sorted(re_['not_seen']) == [fid] and (it['state'], it['by']) == ('left', 'reopen') and 'closing' not in it and it.get('after') != 'cured', (n, it['state'], it['by'])
    assert it['open_reason']['class'] == cls and it['reopen_label']['order'] is False and seen['seen'] is False and seen['outcome'] == 'unverified', (n, it['open_reason'], seen)
    rec = told(run)
    assert 'reopen_first' not in rec and fid in json.dumps(rec['lacks']['closure']) and last_line(run)[0] >= 1, (n, 'left, and the delivery says it was closed or does not name it', sorted(rec))
    assert 'were closed on the first question' not in log_of(run), n
    standard(run, fid, never=('closed_evidence', 'one_seat_check', 'closed_rule'))
    return run, it, seen, asked


def ordered(n, fid, saw, blind):
    """A round is ordered on one seat's sighting, and kept: the finding waits and is closed by seats that are not the
    round's (reopen_credit.py holds that step)."""
    run, re_, it, t, seen, asked = read(n, fid)
    # (asserted before the round is read: a scene that ordered none fails here in words, not on an empty list)
    assert re_['trials'] and re_['ordered'] == [fid], (n, 'no round was ordered for it', re_['ordered'], re_['not_seen'], (it['state'], it['by']), seen.get('why'))
    tr = re_['trials'][0]
    assert tr['order'] == [fid] and tr['kept'] is True and re_['ordered'] == [fid] and re_['seen_cured'] == [] and re_['not_seen'] == {}, (n, 'no round was ordered for it', re_['ordered'], re_['not_seen'])
    assert seen['seen'] is True and seen['saw'] == saw and seen['cannot_tell'] == blind and it['reopen_label']['order'] is True, (n, 'who saw it and who could not tell', seen)
    lane = [x for x in t if x.startswith(('sim_re', 'simrun_re'))]
    assert lane and max(t[x]['born'] for x in asked) <= min(t[x]['born'] for x in lane), (n, 'the lane was started before the seats were asked')
    assert 'reopen_first' not in told(run), (n, 'ordered, and the delivery says the first question closed it')
    credited(run, fid)
    return run, re_, it, seen, asked


@check
def second():
    run, it, seen, asked, e = closed('second', SEAT, ['reopenseen0_1_0', 'reopenseen0_1_1'], [(OWN, 'codex'), ('added1', 'codex')], ONE_MODEL)
    assert 'seats' not in it and seen['added'] == ['added1'] and 'counted' not in seen, ('one seat in the item: a second is asked', seen)
    text = same_question(run, asked)
    assert reopen.FIRST.split('"%s"')[1].strip().split(' %s')[0] in text and it['text'] in text and seen['of'] in text and seen['on'] in text, text[-500:]
    t = journal(run)
    assert all(t[x]['kind'] != 'cmd' and t[x]['schema'] and t[x]['answer'] for x in asked) and len({t[x]['dir'] for x in asked}) == 2, 'each seat is a session of its own'
    assert 'stricter' not in e['what'] and e['closure_drop'] == 2, e['what']
    for words in (it['why'], e['what'], json.dumps(seen)):
        assert 'one model (codex)' in words and 'two models' not in words and 'both models' not in words and 'agree' not in words, ('seats of one model, said as if two models agreed', words)
    print('second     one seat in the item (%s): a second is asked (%s, seat %s), the same question and pictures; both say cured: no round, closed on two (%s); the delivery: %s'
          % (seen['votes'][0]['seat'], asked[1], seen['votes'][1]['seat'], seen['seats_said'], e['what'][:260]), flush=True)


@check
def two():
    run, it, seen, asked, e = closed('two', SEAT, ['reopenseen0_1_0', 'reopenseen0_1_1'], [('review_a', 'codex'), ('review_b', 'codex')], ONE_MODEL)
    assert [x['name'] for x in it['seats']] == ['review_a', 'review_b'] and seen['added'] == [], ('two seats of its own: nobody is added', seen)
    same_question(run, asked)
    print('two        the item names two seats of one family: nobody is added; closed, and the closing says "%s"' % it['closing']['seats_said'], flush=True)


@check
def fam():
    words = '2 seats: 1 of claude, 1 of codex'
    run, it, seen, asked, e = closed('fam', SEAT, ['reopenseen0_1_0', 'reopenseen0_1_1'], [('review_c', 'claude'), ('added1', 'codex')], words)
    assert seen['added'] == ['added1'] and 'one model' not in it['why'] and 'one model' not in e['what'] and e['items'][0]['models'] == ['claude', 'codex'], (seen, e['what'])
    t = journal(run)
    assert [rj(run / 'q' / 'done' / (x + '.json'))['kind'] for x in asked] == ['claude', 'codex'], 'the seats were not started as the families their rows say'
    print('fam        the item names one seat of the family claude: the added seat is a Codex seat; closed on "%s"' % words, flush=True)


@check
def onestill():
    run, re_, it, seen, asked = ordered('onestill', SEAT, ['reopenseen0_1_1'], [])
    assert asked == ['reopenseen0_1_0', 'reopenseen0_1_1'] and [v['answer'] for v in seen['votes']] == ['cured', 'still there'] and seen['outcome'] == 'still there', seen
    assert re_['first']['items'][SEAT]['outcome'] == 'still there' and re_['first']['still_there'] == 1 and re_['first']['cured'] == 0, re_['first']
    print('onestill   one seat says cured and the second still there: a round is ordered (%s saw it), kept; nothing was closed on the one cured' % ' '.join(seen['saw']), flush=True)


@check
def mute():
    run, it, seen, asked = left('mute', SEAT)
    assert asked == ['reopenseen0_1_0', 'reopenseen0_1_1'] and [v['answer'] for v in seen['votes']] == ['cured', None] and seen['cannot_tell'] == ['reopenseen0_1_1'] and seen['saw'] == [], seen
    assert '1 of the 2 answers say cured (reopenseen0_1_0)' in it['why'] and 'they are at least 2' in it['why'] and 'no valid answer from reopenseen0_1_1' in it['why'], it['why']
    print('mute       the second seat gives no valid answer: nothing closed, no round; left: %s' % ' '.join(it['why'].split())[-260:], flush=True)


@check
def drop1():
    run, it, seen, asked = left('drop1', SEAT)
    assert rj(run / 'config.json')['closure_drop'] == 1 and seen['need'] == 2 and seen['added'] == ['added1'], ('with closure_drop 1 no second seat was asked', seen)
    assert asked == ['reopenseen0_1_0', 'reopenseen0_1_1'] and [v['answer'] for v in seen['votes']] == ['cured', None], ('one seat in the item, a second asked', seen['votes'])
    assert '1 of the 2 answers say cured (reopenseen0_1_0)' in it['why'], it['why']
    print('drop1      closure_drop 1: a second seat is asked all the same (%s), and one cured alone closes nothing: left' % asked[1], flush=True)


@check
def drop1gone():
    run, it, seen, asked, e = closed('drop1gone', SEAT, ['reopenseen0_1_0', 'reopenseen0_1_1'], [(OWN, 'codex'), ('added1', 'codex')], ONE_MODEL)
    assert rj(run / 'config.json')['closure_drop'] == 1 and e['closure_drop'] == 1 and e['seats'] == 2, e
    assert 'never fewer than two: stricter than the tree\'s closing in this run, whose `closure_drop` is 1' in e['what'], ('the sentence does not say that the stage is stricter here', e['what'])
    print('drop1gone  closure_drop 1, both say cured: closed on two; the delivery says: %s' % e['what'][-190:], flush=True)


@check
def three():
    run, it, seen, asked, e = closed('three', SEAT, ['reopenseen0_1_0', 'reopenseen0_1_1', 'reopenseen0_1_2'], [(OWN, 'codex'), ('added1', 'codex'), ('added2', 'codex')],
                                     '3 seats of one model (codex)', need=3)
    assert seen['added'] == ['added1', 'added2'] and 'at least 3 seats' in e['what'] and 'stricter' not in e['what'], (seen, e['what'])
    same_question(run, asked)
    print('three      closure_drop 3: the stage asks up to three seats (%s); closed on three' % ' '.join(asked), flush=True)


@check
def blindsaw():
    run, re_, it, seen, asked = ordered('blindsaw', SEAT, ['reopenseen0_1_1'], ['reopenseen0_1_0'])
    assert [v['answer'] for v in seen['votes']] == ['unverified', 'still there'] and seen['outcome'] == 'still there', seen
    assert 'reopenseen0_1_1 saw it there' in seen['why'] and 'reopenseen0_1_0 could not tell' in seen['why'], seen['why']
    assert re_['first']['still_there'] == 1 and re_['first']['cannot_tell'] == 0, ('the record of the stage counts it as not seen', re_['first'])
    print('blindsaw   one seat cannot tell and one sees it: a round is ordered (%s), kept' % seen['why'][-110:], flush=True)


@check
def threeblind():
    run, it, seen, asked = left('threeblind', SEAT)
    # the row's own case: three seats of the item's own, the number is two, two say cured and one cannot tell
    assert [x['name'] for x in it['seats']] == ['review_a', 'review_b', 'review_d'] and seen['need'] == 2 and seen['added'] == [], ('the row did not make its case: three seats of its own', it.get('seats'), seen)
    assert asked == ['reopenseen0_1_0', 'reopenseen0_1_1', 'reopenseen0_1_2'] and [v['seat'] for v in seen['votes']] == ['review_a', 'review_b', 'review_d'], \
        ('a finding with more seats of its own than the number is put to all of them', asked, seen['votes'])
    assert [v['answer'] for v in seen['votes']] == ['cured', 'cured', 'unverified'] and seen['saw'] == [] and seen['cannot_tell'] == ['reopenseen0_1_2'], \
        ('the row did not make its case: two cured and the third cannot tell', seen['votes'])
    assert '2 of the 3 answers say cured (reopenseen0_1_0, reopenseen0_1_1)' in it['why'] and 'they are at least 2' in it['why'], it['why']
    assert not [h for h in it['history'] if h.get('by') == 'reopen' and h.get('state') == 'note'], 'two cured of three closed the finding on the way'
    print('threeblind the item names three seats of its own (the number is 2): all three are asked, nobody is added; two say cured and %s cannot tell: nothing closed, no round; '
          'left: %s' % (' '.join(seen['cannot_tell']), ' '.join(it['why'].split())[-230:]), flush=True)


@check
def oneworse():
    run, re_, it, seen, asked = ordered('oneworse', SEAT, ['reopenseen0_1_0', 'reopenseen0_1_1'], [])
    assert asked == ['reopenseen0_1_0', 'reopenseen0_1_1'] and [v['answer'] for v in seen['votes']] == ['worse', 'still there'], ('the row did not make its case: one seat says worse', seen['votes'])
    assert seen['outcome'] == 'worse', ('a seat says worse, and the first answer is not `worse`', seen['outcome'])
    assert re_['first']['items'][SEAT]['outcome'] == 'worse' and (re_['first']['worse'], re_['first']['still_there'], re_['first']['cured']) == (1, 0, 0), \
        ('the record of the stage does not count it as worse', re_['first'])
    assert ': worse (' in seen['why'] and 'reopenseen0_1_0, reopenseen0_1_1 saw it there' in seen['why'], seen['why']
    print('oneworse   the first seat says worse and the second still there: the first answer is worse (first.worse %d, first.still_there %d); a round is ordered (%s), kept'
          % (re_['first']['worse'], re_['first']['still_there'], seen['why'][-120:]), flush=True)


RECORD = ['verify_S1_S1fix_1']                        # the one seat of the record the item carries (plug words verifycured verifyone)


@check
def vone():
    names = ['reopenseen0_1_0', 'reopenseen0_1_1']
    # THE RECORD'S NAMES ARE NOT COUNTED, read first: the closing names the stage's own sessions, the full number, and no seat of the record
    # (a closing that names a record's seat beside the stage's is a mix, and the answer rows of one are not the other's)
    run, re_, it, t, seen, asked = read('vone')
    assert it['verify']['outcome'] == 'cured' and it['verify']['version'] == seen['on'] and [v['name'] for v in it['verify']['votes']] == RECORD, it['verify']
    assert it['state'] == 'note' and not set(it['closing']['by']) & set(RECORD) and not [v for v in it['evidence']['votes'] if v['session'] in RECORD] and \
        not set(seen['by']) & set(RECORD), ('the names of a record of fewer seats were counted in the closing', it['closing']['by'], it['evidence']['votes'])
    # (the ledger's standard, where the tree has it: held below, and there it is said what this row holds of it and what it does not)
    run, it, seen, asked, e = closed('vone', SEAT, names, [(OWN, 'codex'), ('added1', 'codex')], ONE_MODEL, kinds=None)
    assert 'short' in seen and 'short' in it['evidence'], ('the record that was not counted is not kept in the label and in the evidence of the closing (seen.short, evidence.short)',
                                                           sorted(seen), sorted(it['evidence']))
    short = seen['short']
    assert (short['record'], short['by'], short['votes'], short['need']) == ('verify', RECORD, [dict(session=RECORD[0], answer='cured')], 2) and it['evidence']['short'] == short, \
        ('the record is not named beside the closing', seen.get('short'))
    assert seen['how'] == 'asked' and seen['added'] == ['added1'] and it['evidence']['record'] == 'reopen/input.json' and 'counted' not in seen and 'counted' not in it['evidence'], seen
    # THE LEDGER'S STANDARD, where the tree has it. Held here: it is NEVER "no closing" (note_not_followed: so it reads a closing that mixes the record's
    # names with others; checks/closing.py, restates). NOT held here, and printed as a fact: the KIND. That is decided in the standard's own file, and its
    # row belongs there: where its branch for an item whose `verify` says cured is tried before the branch for a closing this stage wrote, it reads the
    # record of one seat (one_seat_check, by the record's name: less than what was asked), and where the stage's closing is read first, the two answers
    # of the stage's seats (closed_evidence)
    kind = standard(run, SEAT, never=('note_not_followed',))
    by = None if kind is None else (READ[str(run)][SEAT]['record'].get('closing') or {}).get('by')
    print('vone       a whole cured record of ONE seat (%s): not enough, not counted; the stage asks its own two seats (%s), both say cured: closed on those two (%s), the record '
          'named beside; the ledger\'s standard (a fact of this tree, not held by this row): %s' % (
              RECORD[0], ' '.join(asked), it['closing']['seats_said'], 'not in this tree' if kind is None else '%s, on %s' % (kind, ' '.join(by or ['no name']))), flush=True)


@check
def vonestill():
    run, re_, it, seen, asked = ordered('vonestill', SEAT, ['reopenseen0_1_1'], [])
    assert 'short' in seen and seen['short']['by'] == RECORD and [(v['session'], v['answer']) for v in seen['votes']] == [('reopenseen0_1_0', 'cured'), ('reopenseen0_1_1', 'still there')], seen
    # the words say whose answer held it: the seat of the stage that saw it, by name
    assert seen['outcome'] == 'still there' and 'reopenseen0_1_1 saw it there' in seen['why'] and RECORD[0] not in seen['saw'], seen['why']
    assert not [h for h in it['history'] if h.get('state') == 'note' and h.get('by') == 'reopen'] and 'reopen_first' not in told(run), 'the record and one cured closed the finding before the round'
    print('vonestill  the same, and one of the stage\'s own seats says still there (%s): nothing closes, a round is ordered; neither the record\'s cured nor the other seat\'s closed it'
          % seen['saw'][0], flush=True)


@check
def lookmute():
    run, it, seen, asked = left('lookmute', LOOK)
    assert it['source'] == 'look' and it['reach_by'] == 'look' and 'seats' not in it and it['was']['state'] == 'open' if 'was' in it else it['source'] == 'look', it
    assert asked == ['reopenseen0_1_0', 'reopenseen0_1_1'] and seen['added'] == ['added1'] and [v['answer'] for v in seen['votes']] == ['cured', None], ('an item a look raised: a second seat is asked', seen)
    assert '1 of the 2 answers say cured (reopenseen0_1_0)' in it['why'], it['why']
    print('lookmute   an open item a look raised with its reach (no seats of its own): a second seat is asked (%s, seat %s); one cured alone closes nothing: left'
          % (asked[1], seen['votes'][1]['seat']), flush=True)


@check
def lookonestill():
    run, re_, it, seen, asked = ordered('lookonestill', LOOK, ['reopenseen0_1_1'], [])
    assert it['source'] == 'look' and 'seats' not in it and asked == ['reopenseen0_1_0', 'reopenseen0_1_1'] and seen['added'] == ['added1'], ('an item a look raised: a second seat is asked', seen)
    assert [v['answer'] for v in seen['votes']] == ['cured', 'still there'] and seen['outcome'] == 'still there' and re_['first']['cured'] == 0 and re_['seen_cured'] == [], seen
    assert not [h for h in it['history'] if h.get('by') == 'reopen' and h.get('state') == 'note'], 'the one cured closed the look\'s item on the way'
    print('lookonestill  an open item a look raised: the first seat says cured, the second still there: nothing closed on the one cured, a round is ordered (%s saw it), kept'
          % ' '.join(seen['saw']), flush=True)


for name, text in FAILED:
    print('FAILED %s\n%s' % (name, text), flush=True)
assert not FAILED, [name for name, _ in FAILED]
print('reopen_first ok')
