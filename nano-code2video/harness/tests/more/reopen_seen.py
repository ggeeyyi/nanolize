# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A round of the data is ordered only for a finding SEEN IN THE VERSION THAT GOES ON (lanework/reopen.py,
Reopen.sighting and Reopen.seen).

A round changes locked data. The stage holds every item it would order against the version of its shot that goes
on: by `reach_of` where the item has it, else by its `version`. An item said of another version is first asked of
the version that goes on: the seats that raised it see the view of the version it was said of beside the same view
of the version that goes on (tasks reopenseen0_<point>_<seat>). Only "still there" (or "worse") orders a round.
The question takes at least two seats (reopen.first_number): every item of the stand-in scene has one seat, so a
second is asked in every scene below (seat `added1`, task reopenseen0_<point>_1), and a closing on the first
question names two. The rows of that rule, of the votes and of the delivery's sentence are tests/more/reopen_first.py.

In process, without a scene: every branch of the stage's reading of one item (sighting), the counts of the
stage's record (firsts), that an item's `verify` is read by its `outcome` and its `version` alone, and the class
of the reason of a round that is not kept for a finding that is back.
Whole scenes, side by side (what `main`, `earlier`, `look` and `vother` assert is read first, all at once: a tree
whose stage asks no first question fails there, and the message names every scene). `main`, `earlier` and `look`
are the three ways in which an item enters the order (Reopen.collect): the label of a fix author, an item another
writer left with its reach, an open item a check raised with its reach (the probe scenes `kept`, `ro_seat` and
`ro_look` of the independent review are these three entries).
A round that is kept closes nothing on its own seats' answer: wherever a scene below says "kept", the finding
waits (`pending`) and is closed on the answer of seats that are not the round's (_reopen.credited; the rows of
that step are tests/more/reopen_credit.py).
   The item of the stage's main path, the problem a fix author left to the data (sched.motion_noted records it
   of the ELECTED version, when the fix session hands in):
     main      the fix is kept, another version goes on: asked first, still there, ordered, the round kept
     gone      the same, and the seats find it cured in the version that goes on: no round, no session of the
               lane, the data untouched; the item is closed on that answer
     blind     the same, and the seats cannot tell: no round; left, the reason in stage record, ledger, delivery
     noclock   the same, and the stage's clock ends before a seat answers: no round; left, and the reason says
               that the clock ended. The seat is HELD BACK BY CONSTRUCTION (plug word seenlate: the stand-in of
               the first seat sleeps where it is started until the clock is over; `reopen_min` 1.5, so that the
               seat is started inside the clock), and the row reads its own case first: the first seat was
               started inside the clock and ended after it, the second was never started. (At first the
               scene set a clock of 0.6 s and counted on no seat answering inside it: on one node in nine the
               stand-in did.)
     lateround T22: as `notkept` below, and the first seat of the item of S1 is held back until the clock of the
               stage is over (seenlate, `reopen_min` 1.5): the item of S2 is ordered, and its round BEGINS AFTER
               THE CLOCK: no session of the lane, and NOTHING IS PREPARED for one (no orders written, no folder
               laid for the session); the round is not kept (out of time), both items are left (bounds)
     notkept   two shots; the fix of S2 is NOT kept, so the elected version of S2 goes on: its item is ordered as
               it stands and nobody is asked about it (the control), while the item of S1 is asked first
   An item another writer left with its reach (the form of an item the label seat of checks/closing.py leaves;
   where the reach is said of another version than the one that goes on, or of none, the stand-in item is
   another writer's, `reach_by` OTHER: that module takes such a reach of its own seat off the item itself):
     earlier   said of the elected version (`version`, `reach_of`) while the fix goes on: asked first, ordered
     egone     the same, the seats find it cured: no round, closed on that answer
     eblind    the same, the seats cannot tell: no round; left with the reason
     bare      it names no version at all: nobody can be asked; not ordered, left with the reason
     now       said of the version that goes on (`reach_of`): ordered as it stands, nobody asked (the control)
     labelfirst  as `earlier`, and the item says that the LABEL SEAT gave the reach. In a tree whose label check
               takes a reach said of another version off the item (checks/closing.py _reach_stale, with
               closure_label "act"), that rule comes first: the item is left by label without a reach, this
               stage asks nobody and orders no round, and the item stays open. With the label key alone that
               is the whole of it (the arrangement the stage's log line names: reopen.ALONE); with
               closure_verify too the seats of that key ask of the version that goes on (reopen_order.py).
               In a tree without that rule the stage asks first, as of any writer's item
   An OPEN item a check raised with its reach (a look at the motion; it enters the order without a label):
     look      the look was made at the elected version while the fix goes on: asked first, still there, ordered
     lookgone  the same, the seats find it cured: no round, closed on that answer
     lookblind the same, the seats cannot tell: no round; left with the reason
   An item that carries the answer of seats who were shown a version (the field `verify`):
     vstill, vworse   about the version that goes on, still there / worse: ordered, nothing more asked
     vcured    about the version that goes on, cured: no round, closed on that record
     vblind    about the version that goes on, unverified: not ordered and NOT asked again; left with
               "unverified on <version>" and the record's own reason
     vother    about ANOTHER version: no answer; asked first as `earlier`
     vpin      about the version that goes on BY NAME, still there, and of another saved file than the lock's own
               check states (`pin`): no answer about what goes on, the seats are asked; they answer cured. Two
               answers under one version name close nothing: no round, the item is left (class still) with both
               named. vpinplant: the same with the stage not looking for the other answer (a planted fault):
               the seats' cured closes the item, and what `vpin` asserts must FAIL on it
   A finding the seats did not find in the version that goes on, in a scene in which another finding orders a round
   (the new lock of its shot is another picture: the same seats are asked again, tasks reopenwatch<round>_*):
     half      two shots; the seats find the item of S1 cured in the version that goes on and the item of S2 still
               there: ONE round, for the item of S2 alone. It locks both shots again, the seats of the item of S1
               see it cured in the new lock too, the round is kept; both wait for seats that are not the
               round's; the item of S1 is closed on the new lock as a note, and not as cured by the round
     back      the same, and those seats find it back in the new lock: the round is not kept, the data untouched;
               the item of S2 is left with that reason, the item of S1 stays closed on the version that goes on
     backblind the same, and they cannot tell: the round is not kept
   An item a rule raised on a version of a shot that does not go on:
     rule      not ordered, nobody asked (the program that makes the rule again answers for a trial version of
               the data, not for the version in use); left with the reason
   planted, plantedmain
             a planted fault: the stage takes every item as said of the version that goes on (the order of a
             stage without the first question). What `earlier` and `main` assert must FAIL on these scenes
"""
import json
import tempfile
import traceback
from pathlib import Path

from _revise import root, rj, tree
from _reopen import ITEM, scenes, ended, journal, st, ledger, going, farm, round_tasks, untouched, last_line, credited, close_tasks, seated, task_records

import reopen

SEAT, RULE, TWO, LOOK = 'review:S1:sway', 'proof:S1:energy_s1@lock', 'review:S2:motion1', 'look:S1:drift'
LABEL_SEAT, OTHER_BY = 'label seat, author named none', 'another check, author named none'      # `reach_by` of the stand-in items (_reopen_scene.py said_by)
EARLY = 'nolabel lookitem lookearlier'
SENTENCE = 'Is the finding still there in the trial view?'

# ---------------------------------------------------------------- 1. the scenes
base = root('reopen_seen')
ON = dict(reopen_rounds=1)
OTHER = 'nolabel seatlabel seatearlier'
CASES = dict(main='', gone='seencured', blind='seenblind', notkept='both fixlost', earlier=OTHER, egone=OTHER + ' seencured', bare='nolabel seatlabel seatbare',
             now='nolabel seatlabel', vstill=OTHER + ' verifystill', vworse=OTHER + ' verifyworse', vcured=OTHER + ' verifycured', vblind=OTHER + ' verifyblind',
             vother=OTHER + ' verifyother', rule='nolabel proofshot again', planted=OTHER + ' seenany', plantedmain='seenany',
             vpin=OTHER + ' verifystill verifypin seencured', vpinplant=OTHER + ' verifystill verifypin seencured plantbeside',
             eblind=OTHER + ' seenblind', look=EARLY, lookgone=EARLY + ' seencured', lookblind=EARLY + ' seenblind',
             half='both seencured firstonly', back='both seencured firstonly watchback', backblind='both seencured firstonly watchblind',
             labelfirst=OTHER + ' seatreal')
JOBS = {n: (base / n, dict(config=ON, case=case)) for n, case in CASES.items()}
JOBS['noclock'] = (base / 'noclock', dict(config=dict(ON, reopen_min=1.5), case='seenlate'))
JOBS['lateround'] = (base / 'lateround', dict(config=dict(ON, reopen_min=1.5), case='both fixlost seenlate'))
got = scenes(JOBS, width=8)
for n in ('main', 'earlier', 'look', 'vother'):
    ended(base / n, *got[n])


def read(n):
    run = base / n
    return run, st(run, '5-reopen'), ledger(run), journal(run)


def first(t):
    """The tasks of the first question."""
    return sorted(x for x in t if x.startswith('reopenseen'))


def watched(t):
    """The tasks of the seats that are asked again of a new lock."""
    return sorted(x for x in t if x.startswith('reopenwatch'))


def elected(run, sid='S1'):
    return st(run, '4-shots')['shots'][sid]['winner']


def counts(re_, **want):
    """The counts of the stage's record, every one: those named, and 0 for the rest."""
    f = re_['first']
    flat = dict({k: v for k, v in f.items() if k not in ('items', 'not_asked')}, **f['not_asked'])
    assert flat == dict(dict.fromkeys(flat, 0), **want), (flat, want)
    return f


def held(n, fid):
    """What must hold of a scene whose item was said of another version than the one that goes on, and was found
    still there when asked: [what does not]."""
    run, re_, led, t = read(n)
    it, bad, asked = led[fid], [], first(t)
    lab = it.get('reopen_label') or {}
    seen, tr = lab.get('seen') or {}, re_['trials'][0] if re_['trials'] else {}
    on, of = going(run)['S1'], elected(run)
    if not asked:
        bad.append('nobody was asked whether the finding is in %s, the version that goes on' % on)
    if (re_.get('first') or {}).get('items', {}).get(fid) != dict(of=of, on=on, how='asked', outcome='still there', ground=None):
        bad.append('the record of the stage does not say that %s was asked first, of which version, and the answer: %s' % (fid, (re_.get('first') or {}).get('items')))
    if (seen.get('of'), seen.get('on'), seen.get('how'), seen.get('outcome')) != (of, on, 'asked', 'still there') or seen.get('by') != asked:
        bad.append('the item does not carry the answer with the version it was asked of: %s' % seen)
    lane = [x for x in t if x.startswith(('sim_re', 'simrun_re'))]
    if lane and asked and not max(t[x]['born'] for x in asked) <= min(t[x]['born'] for x in lane):
        bad.append('the lane was started before the seats were asked')
    if tr.get('order') != [fid] or tr.get('kept') is not True or re_.get('pending') != [fid] or re_.get('cured') != []:
        bad.append('the round for it was not ordered and kept: %s' % (tr.get('why') or re_.get('ordered')))
    if not (it['state'] == 'repair' and it['by'] == 'reopen'):
        bad.append('%s is %s by %s' % (fid, it['state'], it['by']))
    return bad


def texts(run, t):
    """The tasks whose prompt carries the sentence of the first question."""
    return sorted(x for x in t if (run / 's' / x / 'PROMPT.md').is_file() and SENTENCE in (run / 's' / x / 'PROMPT.md').read_text(errors='replace'))


# what a tree without the first question does with both kinds of item, said first (and all at once)
unasked = {n: held(n, fid) for n, fid in (('main', ITEM), ('earlier', SEAT), ('look', LOOK), ('vother', SEAT))}
assert not any(unasked.values()), unasked
for n in JOBS:
    ended(base / n, *got[n])

assert reopen.FIRST.endswith(SENTENCE) and SENTENCE in (tree / 'kit' / 'fake.py').read_text(), 'the stand-in session answers the first question by its last sentence'
assert not [p for d in ('judge', 'roles') for p in (tree / d).rglob('*') if p.is_file() and SENTENCE in p.read_text(errors='replace')], 'the sentence is in a prompt of the tree'

# ---------------------------------------------------------------- 2. the reading of one item, in process
LOCKS = {'S1a': dict(valid=True, name='S1a'), 'S1b': dict(valid=False, name='S1b')}


def lock(name, sid):
    if name not in LOCKS:
        raise KeyError(name)
    return LOCKS[name]


stage = reopen.Reopen.__new__(reopen.Reopen)
stage.current, stage.ns, stage.cfg = {'S1': dict(name='S1fix')}, dict(locked=lock), {}
# CONSTRUCTED: the voters of the records below, verify_1 and verify_2, are judging seats of a run that ended (the two records a task leaves, no
# scheduler in this section): a record is read in place of the stage's question only where its votes name such seats (reopen_seats.py holds that rule)
stage.run = Path(tempfile.mkdtemp(prefix='reopen_seen-in-'))
for name in ('verify_1', 'verify_2'):
    task_records(stage.run, name, 'claude', 'q')
SEATS, CHECK = dict(order=True, verify='seats'), dict(order=True, verify='check')
see = lambda label=SEATS, **it: stage.sighting(dict(dict(id='x', shot='S1', text='t'), reopen_label=label, **it))
# (a record of two seats: the first question closes on no fewer; a record of one seat is reopen_first.py's)
vote = lambda v, o: dict(verify=dict(version=v, before='S1a', outcome=o, votes=[dict(name='verify_1', outcome=o, reason='r'), dict(name='verify_2', outcome=o, reason='r')], question='q', why='w'))
BOTH = lambda o: [dict(session='verify_1', answer=o), dict(session='verify_2', answer=o)]
s = see(version='S1fix')
assert (s['how'], s['seen'], s['on'], s['of']) == ('said of it', True, 'S1fix', 'S1fix'), s
s = see(version='S1a', reach_of='S1fix')
assert (s['how'], s['seen'], s['of']) == ('said of it', True, 'S1fix'), ('reach_of is read before version', s)
s = see(version='S1fix', reach_of='S1a')
assert s['how'] == 'ask' and s['of'] == 'S1a' and s['lock'] is LOCKS['S1a'], ('reach_of is read before version', s)
s = see(version='S1a')
assert s['how'] == 'ask' and s['on'] == 'S1fix' and 'seen' not in s, s
s = see()
assert (s['how'], s['ground'], s['seen']) == ('not asked', 'neither', False), s
for name in ('S1b', 'S9z'):                         # a lock that is not valid; a name that is no version of the shot
    s = see(version=name)
    assert (s['how'], s['ground'], s['seen']) == ('not asked', 'no lock', False) and name in s['why'], s
for out, seen in (('still there', True), ('worse', True), ('cured', False), ('unverified', False)):
    s = see(version='S1a', **vote('S1fix', out))
    assert (s['how'], s['outcome'], s['seen'], s['by'], s['reason']) == ('record', out, seen, ['verify_1', 'verify_2'], 'w'), s
    assert s['votes'] == BOTH(out), ('the votes of the record, restated as answer rows', s['votes'])
    assert s['saw'] == (['verify_1', 'verify_2'] if seen else []) and s['cannot_tell'] == (['verify_1', 'verify_2'] if out == 'unverified' else []) and 'record_outcome' not in s, s
for it in (vote('S1a', 'still there'), vote('S1b', 'cured'), dict(verify=dict(version='S1fix', outcome='asked')), dict(verify=dict(version='S1fix')), dict(verify='still there')):
    s = see(version='S1a', **it)                    # an answer about another version, a record without an answer in the agreed words: no answer
    assert s['how'] == 'ask', (it, s)
s = see(**vote('S1fix', 'still there'))
assert (s['how'], s['seen']) == ('record', True), ('an item that names no version and carries an answer about the version that goes on', s)
# a `cured` closes the item: it is read only where every vote has a name of its own. One that names nobody, or one name twice, is no answer (the seats are asked)
unnamed = lambda votes, o='cured': dict(verify=dict(version='S1fix', before='S1a', outcome=o, votes=votes, question='q', why='w'))
for votes in ([], None, [dict(outcome='cured')], [dict(name='verify_1'), dict(outcome='cured')], [dict(name='verify_1'), dict(name='verify_1')]):
    s = see(version='S1a', **unnamed(votes))
    assert s['how'] == 'ask' and 'outcome' not in s and 'by' not in s, ('a cure that does not name each of its seats was read as an answer', votes, s)
    s = see(**unnamed(votes))                       # ... and with no version to put beside it nobody can be asked: not ordered, not closed
    assert (s['how'], s['ground'], s['seen']) == ('not asked', 'neither', False), (votes, s)
# ... and every vote says cured itself: the answer rows of the closing are the record's votes restated, and they must say what the record says
yes = lambda n: dict(name=n, outcome='cured', reason='r')
for votes in ([dict(name='verify_1'), dict(name='verify_2')], [yes('verify_1'), dict(name='verify_2', outcome='still there')], [yes('verify_1'), dict(name='verify_2', outcome=None)]):
    s = see(version='S1a', **unnamed(votes))
    assert s['how'] == 'ask' and 'outcome' not in s and 'votes' not in s, ('a cure whose own votes do not all say cured was read as an answer', votes, s)
s = see(version='S1a', **unnamed([yes('verify_1'), yes('verify_2')]))
assert (s['how'], s['outcome'], s['by']) == ('record', 'cured', ['verify_1', 'verify_2']), s
assert s['votes'] == [dict(session='verify_1', answer='cured'), dict(session='verify_2', answer='cured')] and reopen.vote_rows(unnamed([yes('verify_1'), yes('verify_2')])['verify'])[2] is True, s['votes']
# any other outcome closes nothing, and is read as it stands where its votes name seats of the run (above: vote). One whose vote carries NO NAME names
# no seat: it is no answer, the seats are asked, and the record stays beside. (Until the rule on a record's seats this row held the opposite: such a
# record was read as it stood, `by` empty. That reading is what the rule takes away: reopen_seats.py)
for o in ('still there', 'worse', 'unverified'):
    s = see(version='S1a', **unnamed([dict(outcome=o)], o))
    assert s['how'] == 'ask' and 'outcome' not in s and 'by' not in s, ('a record whose one vote names nobody was read as an answer', o, s)
    assert s['unseated'] == dict(record='verify', outcome=o, by=[], votes=[dict(session=None, answer=o)], question='q',
                                 why='its votes are not one for each seat (a vote with no name): one seat is one answer'), s['unseated']
# a record that names the file its seats were asked of (`pin`) is an answer only where the lock's own check states that file: one about another
# saved file of that name is none, whatever it says, and the seats are asked (as the credit step reads such a record)
stage.current = {'S1': dict(name='S1fix', check=dict(blend_sha256='file-of-S1fix'))}
filed = lambda pin, o: dict(verify=dict(vote('S1fix', o)['verify'], pin=pin))
for o in ('cured', 'still there', 'worse', 'unverified'):
    s = see(version='S1a', **filed('file-of-S1fix', o))
    assert (s['how'], s['outcome'], s['pin']) == ('record', o, 'file-of-S1fix'), s
    s = see(version='S1a', **filed('file-of-another-S1fix', o))
    assert s['how'] == 'ask' and 'outcome' not in s and 'pin' not in s and 'by' not in s, ('an answer about another saved file of that name was read as an answer about what goes on', o, s)
    s = see(**filed('file-of-another-S1fix', o))    # ... and with no version to put beside it nobody can be asked: not ordered, not closed
    assert (s['how'], s['ground'], s['seen']) == ('not asked', 'neither', False), (o, s)
s = see(version='S1a', **vote('S1fix', 'cured'))    # a record that names no file is read as it stands
assert (s['how'], s['outcome']) == ('record', 'cured') and 'pin' not in s, s
stage.current = {'S1': dict(name='S1fix')}          # a lock whose own check states no file: nothing to hold the record against, it is read as it stands (and its closing names the record's file)
s = see(version='S1a', **filed('file-of-another-S1fix', 'cured'))
assert (s['how'], s['pin']) == ('record', 'file-of-another-S1fix'), s
# ... and where the seats are asked in spite of a record under that version name, what that record says stands BESIDE their answer (beside): an
# outcome, or one vote, that says the finding is there. Seats that answer cured then close nothing (seen, credit; the scene vpin)
stage.current = {'S1': dict(name='S1fix', check=dict(blend_sha256='file-of-S1fix'))}
for o in ('still there', 'worse'):
    it = filed('file-of-another-S1fix', o)
    assert see(version='S1a', **it)['how'] == 'ask', o
    assert reopen.beside(it, 'S1fix', 'file-of-S1fix') == dict(record='verify', version='S1fix', outcome=o, says=[o], votes=BOTH(o), pin='file-of-another-S1fix',
                                                               why='the record of verify under this version name is about another file'), reopen.beside(it, 'S1fix', 'file-of-S1fix')
    assert reopen.beside(it, 'S1a', 'file-of-S1fix') is None and reopen.beside(dict(verify=o), 'S1fix') is None and reopen.beside({}, 'S1fix') is None, 'an answer under another version name stands beside nothing'
for o in ('cured', 'unverified'):                   # (a record that does not say the finding is there holds nothing back)
    assert reopen.beside(filed('file-of-another-S1fix', o), 'S1fix', 'file-of-S1fix') is None, o
it = unnamed([yes('verify_1'), dict(name='verify_2', outcome='worse')])      # a `cured` whose own votes do not all say so: the seats are asked, and the vote stands beside them
two = reopen.beside(it, 'S1fix', 'file-of-S1fix')
assert see(version='S1a', **it)['how'] == 'ask' and two['says'] == ['worse'] and two['outcome'] == 'cured' and 'pin' not in two, two
assert two['why'] == 'the record of verify under this version name says cured, and of its own votes: worse' and two['votes'] == [dict(session='verify_1', answer='cured'), dict(session='verify_2', answer='worse')], two
assert reopen.beside(unnamed([dict(outcome='cured')]), 'S1fix') is None and reopen.beside(unnamed([yes('verify_1'), yes('verify_2')]), 'S1fix') is None, 'a record whose votes all say cured'
stage.current = {'S1': dict(name='S1fix')}
s = see(CHECK, shot=None)
assert (s['how'], s['seen'], s['on']) == ('no shot', True, None), s
s = see(CHECK, verify_by=dict(rule='proof', phase='data', test='energy: S1'))
assert (s['how'], s['seen']) == ('the data', True), s
s = see(CHECK, phase='data', verify_by=dict(rule='proof'))
assert (s['how'], s['seen']) == ('the data', True), s
for it in (dict(version='S1a', verify_by=dict(rule='proof', phase='data')), dict(verify_by=dict(rule='proof', phase='lock')), dict(version='S1a', **vote('S1fix', 'still there'))):
    s = see(CHECK, **it)                            # a rule made on another version, or on frames of a version it does not name: the seats' record does not answer for a rule
    assert (s['how'], s['ground'], s['seen']) == ('not asked', 'rule', False), (it, s)
s = see(CHECK, version='S1fix', verify_by=dict(rule='proof', phase='lock'))
assert (s['how'], s['seen']) == ('said of it', True), s
rows = [dict(id='a', reopen_label=dict(order=True, seen=dict(how='asked', outcome='still there', of='S1a', on='S1fix'))),
        dict(id='b', reopen_label=dict(order=False, seen=dict(how='asked', outcome='cured', of='S1a', on='S1fix'))),
        dict(id='c', reopen_label=dict(order=False, seen=dict(how='asked', outcome='unverified', of='S1a', on='S1fix'))),
        dict(id='d', reopen_label=dict(order=True, seen=dict(how='record', outcome='worse', of='S1a', on='S1fix'))),
        dict(id='e', reopen_label=dict(order=False, seen=dict(how='not asked', ground='neither', of=None, on='S1fix'))),
        dict(id='f', reopen_label=dict(order=False, seen=dict(how='not asked', ground='no lock', of='S1b', on='S1fix'))),
        dict(id='g', reopen_label=dict(order=False, seen=dict(how='not asked', ground='rule', of='S1a', on='S1fix'))),
        dict(id='h', reopen_label=dict(order=True, seen=dict(how='said of it', of='S1fix', on='S1fix'))),
        dict(id='i', reopen_label=dict(order=False, verdict='refused')),
        dict(id='j', reopen_label=dict(order=True, seen=dict(how='same bytes', seen=True, of='S1a', on='S1fix', sighting=dict(version='S1a', field='version', by=['ck_S1a'], source='review'))))]
f = reopen.firsts(rows)
assert {k: v for k, v in f.items() if k != 'items'} == dict(first=8, asked=3, read=1, same_bytes=1, still_there=1, worse=1, cured=1, cannot_tell=1,
                                                             not_asked=dict(no_lock=1, neither=1, rule=1)), f
assert sorted(f['items']) == list('abcdefgj') and f['items']['a'] == dict(of='S1a', on='S1fix', how='asked', outcome='still there', ground=None), f['items']
assert f['items']['j'] == dict(of='S1a', on='S1fix', how='same bytes', outcome=None, ground=None, sighting=dict(version='S1a', field='version', by=['ck_S1a'], source='review')), f['items']['j']
assert f['first'] == f['asked'] + f['read'] + f['same_bytes'] + sum(f['not_asked'].values()) and f['asked'] + f['read'] == f['still_there'] + f['worse'] + f['cured'] + f['cannot_tell']
# who saw a finding in the version it was said of (the ground of an order on the same bytes): the seat of the label's check or who gave
# the reach (`reach_of`), else the item's own seats, the seats of its review whose tasks are there, or its source (`version`)
stage.run, p = Path('/nowhere'), dict(seats=[dict(name='ck_S1a', model='codex')])
for it, want in ((dict(reach_of='S1a', reach_by='label seat', reopen_label=dict(SEATS, seat='label_S1a_0')), dict(field='reach_of', by=['label_S1a_0'])),
                 (dict(reach_of='S1a', reach_by='look', reopen_label=SEATS), dict(field='reach_of', by=['look'])),
                 (dict(version='S1a', seats=[dict(name='review_a', model='codex')], reopen_label=SEATS), dict(field='version', by=['review_a'])),
                 (dict(version='S1a', reopen_label=SEATS), dict(field='version', by=['review']))):
    g = stage.sighted(dict(it, id='x', source='review'), p, 'S1a')
    assert g == dict(want, version='S1a', source='review'), (it, g)
cured = dict(checks={'a': dict(outcome='cured')}, why='x')
assert reopen.reason(dict(cured, back={'b': 'still there'})) == reopen.reason(dict(cured, back={'b': 'unverified', 'c': 'worse'})) == 'worse', 'a finding that is back in the new lock'
assert reopen.reason(dict(cured, back={'b': 'unverified'})) == 'unverified' and SENTENCE not in reopen.BACK, 'a finding the seats could not tell of the new lock'
# the same bytes in every picture of an item's views: checked, and unchanged; never "could not be checked" (owner_views.checks marks it)
same = dict(outcome='unverified', reason='identical views give no evidence of a cure', votes=[], same=True)
assert reopen.outcome_of(same) == 'unchanged' and reopen.outcome_of(dict(outcome='unverified', votes=[])) == 'unverified' and reopen.outcome_of(dict(outcome='cured')) == 'cured'
assert reopen.reason(dict(checks={'a': same}, why='x')) == 'still', 'a round that changed nothing its findings show: they are still there'
assert reopen.reason(dict(checks={'a': same, 'b': dict(outcome='worse')}, why='x')) == 'worse' and reopen.reason(dict(checks={'a': same, 'b': dict(outcome='unverified')}, why='x')) == 'unverified'
# a rule's `cured` (Reopen.ruled): credited only where the program says the rule, its task, what it read, and the limits on both sides,
# WRITTEN. Two limits that say nothing (None, {}) are not "the same limits"; and what is credited never carries a limit that says nothing
assert [reopen.written(x) for x in (None, {}, [], '', (), dict(tolerance=0.02), 0, [1])] == [False] * 5 + [True] * 3
assert reopen.rule_of(dict(source='proof')) == 'proof' and reopen.rule_of(dict(source='proof', verify_by={})) is None and reopen.rule_of(dict(source='proof', verify_by='x')) is None \
    and reopen.rule_of(dict(verify_by=dict(rule='seat'))) is None and reopen.rule_of(dict(source='qc', verify_by=dict(rule='qc'))) == 'qc', 'the two forms of a rule-raised finding'
ITEM_R = dict(id='proof:S1:energy@lock', shot='S1', source='proof', verify_by=dict(rule='proof', phase='lock'))
AFTER = dict(S1=dict(name='S1fixre1', dir='/run/s/lock_S1fixre1/work/out', check=dict(blend_sha256='file-of-S1fixre1')))
LIM = dict(test='energy', tolerance=0.02)
FULL = dict(outcome='cured', rule='proof', by=['proof_again_1'], limits=dict(LIM), raised=dict(record='proof_at/data/proof.json', limits=dict(LIM), generation=2),
            about=dict(version='/run/reopen/r1/version', locks=dict(S1='/run/s/lock_S1fixre1/work/out')))
ok, said = reopen.Reopen.ruled(None, ITEM_R, FULL, '/run/reopen/r1/version', AFTER)
assert ok is True and said == dict(rule='proof', limits=LIM, raised=dict(record='proof_at/data/proof.json', limits=LIM, generation=2),
                                   about=dict(version='S1fixre1', pin='file-of-S1fixre1', pins=dict(S1fixre1='file-of-S1fixre1'), read=FULL['about'])), said
whole_raised = dict(FULL['raised'], phase='data', list='0f' * 32)      # everything the program says of the record that raised it is kept (the folder's name can change)
ok, said = reopen.Reopen.ruled(None, ITEM_R, dict(FULL, raised=whole_raised), '/run/reopen/r1/version', AFTER)
assert ok is True and said['raised'] == whole_raised, said['raised']
for change, words in ((dict(limits=None, raised=dict(FULL['raised'], limits=None)), 'does not name the limits'), (dict(limits={}, raised=dict(FULL['raised'], limits={})), 'does not name the limits'),
                      (dict(limits=dict(LIM), raised=dict(record='proof_at/data/proof.json')), 'raised with: not named'), (dict(by=[]), 'names no task of the program'),
                      (dict(limits=dict(LIM, tolerance=0.5)), 'the limits differ'), (dict(rule='other'), 'the rule made again is'),
                      (dict(about=dict(version='/run/data/chosen', locks=dict(S1='/run/s/lock_S1fix/work/out'))), 'not of S1fixre1, the trial version')):
    ok, said = reopen.Reopen.ruled(None, ITEM_R, dict(FULL, **change), '/run/reopen/r1/version', AFTER)
    assert ok is False and words in said, (change, said)
ok, said = reopen.Reopen.ruled(None, ITEM_R, {k: v for k, v in FULL.items() if k != 'limits'}, '/run/reopen/r1/version', AFTER)
assert ok is False and 'made again with: not named' in said, said
ok, said = reopen.Reopen.ruled(None, dict(ITEM_R, verify_by=dict(rule='seat')), FULL, '/run/reopen/r1/version', AFTER)
assert ok is False and 'no rule raised this finding' in said, said
ok, said = reopen.Reopen.ruled(None, ITEM_R, FULL, '/run/reopen/r1/version', dict(S1=dict(AFTER['S1'], check={})))
assert ok is False and 'states no saved file' in said, said
print('the reading of one item: said of the version that goes on, a recorded answer by its outcome and version, asked, not asked; the counts of the record; '
      'a rule\'s cured is credited only with its task, what it read and limits that are written on both sides', flush=True)


# ---------------------------------------------------------------- 3. the scenes, one by one
FAILED = []                                         # every scene is read, and what does not hold is said of all of them at once


def check(fn):
    try:
        fn()
    except Exception:
        FAILED.append((fn.__name__, traceback.format_exc()))
    return fn


# ---- the main path
@check
def main():
    run, re_, led, t = read('main')
    it, asked = led[ITEM], first(t)
    seen, on, of = it['reopen_label']['seen'], going(run)['S1'], elected(run)
    assert on == 'S1fix' != of and it['version'] == of and 'reach_of' not in it and it['reach_by'] == 'author', (on, of, it.get('reach_of'))
    assert texts(run, t) == asked and all(x.startswith('reopenseen0_1_') for x in asked), ('the sentence the stand-in answers by is in the first question alone', texts(run, t), asked)
    text = (run / 's' / asked[0] / 'PROMPT.md').read_text()
    assert of in text and on in text and it['text'] in text, text[-600:]
    assert [v['session'] for v in seen['votes']] == asked and all(v['answer'] == 'still there' for v in seen['votes']) and seen['frames'] and seen['view'], seen
    own = [v['seat'] for v in re_['trials'][0]['checks'][ITEM]['votes']]
    assert [v['seat'] for v in seen['votes']] == own + seen['added'] and len(own) == 1 and seen['added'] == ['added1'] and seen['need'] == 2, \
        ('the seats of the first question are the seats of the finding and, since they are fewer than two, one more', own, seen.get('added'))
    assert seen['saw'] == asked and seen['cannot_tell'] == [] and all(v['model'] for v in seen['votes']), seen
    counts(re_, first=1, asked=1, still_there=1)
    assert re_['trials'][0]['seen'] == {ITEM: dict(of=of, on=on, how='asked', outcome='still there')}, ('the record of the round names the version that was asked', re_['trials'][0].get('seen'))
    assert re_['not_seen'] == {} and re_['seen_cured'] == [] and re_['not_ordered'] == [] and farm(run) == {sid: v + 're1' for sid, v in going(run).items()}, re_['not_seen']
    assert not [x for x in it.get('history', []) if x.get('state') == 'left'] and ITEM not in json.dumps((rj(run / 'film/delivery.json') or {}).get('lacks', {})), 'ordered, cured, never left'
    assert credited(run, ITEM)['reopen_credit']['shown']['original'] == of, 'the seats that are not the round\'s are shown the version the finding was found in'
    print('main       %s was recorded of %s and %s goes on: %d seat(s) asked first (%s), still there; ordered, the round kept; closed on %s by seats that are not the round\'s (%s)'
          % (ITEM, of, on, len(asked), ' '.join(asked), it['closing']['asked_of']['version'], ' '.join(it['closing']['by'])), flush=True)


def closed(n, fid, record):
    """A finding that is not in the version that goes on any more: no round, nothing of the lane; closed on that answer."""
    run, re_, led, t = read(n)
    it, on = led[fid], going(run)['S1']
    untouched(run)
    assert re_['trials'] == [] and re_['ordered'] == [] and re_['shots'] == {} and round_tasks(t) == [] and not (run / 'reopen/r1').exists() and farm(run) == going(run), re_['trials']
    assert re_['items'] == re_['not_ordered'] == re_['seen_cured'] == [fid] and re_['not_seen'] == {} and re_['cured'] == [], re_
    assert (it['state'], it['by'], it['after'], it['after_version']) == ('note', 'reopen', 'cured', on) and it.get('open_reason') is None and on in it['why'], it
    seen, cl = it['reopen_label']['seen'], it['closing']
    assert seen['outcome'] == 'cured' and seen['on'] == on and seen['of'] == elected(run) and it['reopen_label']['order'] is False, seen
    assert cl['asked_of']['version'] == on and cl['answer'] == 'cured' and cl['by'] == seen['by'] and cl['by'] and it['evidence']['record'] == record, (cl, it['evidence'])
    assert 'seats_said' in cl and 'seats_said' in it['evidence'], ('the closing of the first question does not say how many seats of which models (closing.seats_said)', sorted(cl))
    assert len(cl['by']) >= 2 and cl['seats_said'] == it['evidence']['seats_said'] and it['why'].endswith('cured, by ' + cl['seats_said']), ('a closing on the first question names two seats or more, and says of which models', cl)
    # the answer rows: one for each name of the closing, each saying cured (the seats this stage asked; or the votes of the item's `verify`, restated)
    rows = it['evidence']['votes']
    assert [v['session'] for v in rows] == cl['by'] and len(set(cl['by'])) == len(cl['by']) and all(v['answer'] == 'cured' for v in rows), (cl['by'], rows)
    if record == 'verify':
        assert rows == [dict(session=str(v['name']), answer=v['outcome']) for v in it['verify']['votes']], (rows, it['verify']['votes'])
    assert cl['margin'] == {'asked': len(cl['by']), 'for': len(cl['by']), 'against': 0, 'flip': 1}, cl['margin']
    assert seated(run, fid) == cl['by']            # ... and every name is a judging seat of the run that ended (the stage's own, or the voters of the record)
    assert it['was']['reach'] == 'data' and fid not in json.dumps((rj(run / 'film/delivery.json') or {}).get('lacks', {})), it['was']
    return run, re_, it, t


@check
def gone():
    run, re_, it, t = closed('gone', ITEM, 'reopen/input.json')
    assert it['closing']['by'] == first(t) and it['was']['state'] == 'open' and it['was']['reach_by'] == 'author', (it['closing'], it['was'])
    seen = it['reopen_label']['seen']
    assert len(first(t)) == 2 and seen['added'] == ['added1'] and [v['seat'] for v in seen['votes']][1] == 'added1' and it['closing'].get('seats_said') == '2 seats of one model (codex)', seen
    counts(re_, first=1, asked=1, cured=1)
    print('gone       the seats find it cured in %s: no round, no session of the lane, the data untouched; %s is closed on their answer (%s)'
          % (it['after_version'], ITEM, ' '.join(it['closing']['by'])), flush=True)


def left(n, fid, ground=None, cls='unverified'):
    """A finding nobody saw in the version that goes on: no round; left, and the reason stands in the stage's
    record, in the ledger and in the film's delivery record."""
    run, re_, led, t = read(n)
    it = led[fid]
    untouched(run)
    assert re_['trials'] == [] and re_['ordered'] == [] and round_tasks(t) == [] and not (run / 'reopen/r1').exists() and farm(run) == going(run), (
        n, 'a round was ordered, or a session of a round was started, for a finding the row says nobody saw in the version that goes on', re_['ordered'], round_tasks(t))
    assert re_['items'] == re_['not_ordered'] == [fid] and re_['seen_cured'] == [] and sorted(re_['not_seen']) == [fid], re_
    why, lab = re_['not_seen'][fid], it['reopen_label']
    assert (it['state'], it['by']) == ('left', 'reopen') and 'only for a finding seen in the version that goes on' in it['why'] and why in it['why'], it['why']
    assert it['open_reason']['class'] == cls and it['open_reason']['detail'] == it['why'] and it['open_reason']['needs'] == [], it['open_reason']
    assert lab['order'] is False and lab['not_seen'] == why and lab['seen']['seen'] is False and lab['seen'].get('ground') == ground, lab
    told = rj(run / 'film/delivery.json')['lacks']['closure']
    assert fid in json.dumps(told) and why[:120] in json.dumps(told) and last_line(run)[0] >= 1, (told, last_line(run))
    return run, re_, it, t


@check
def blind():
    run, re_, it, t = left('blind', ITEM)
    seen = it['reopen_label']['seen']
    assert seen['how'] == 'asked' and seen['outcome'] == 'unverified' and seen['by'] == first(t) and first(t), seen
    assert re_['not_seen'][ITEM].startswith('unverified on %s: ' % going(run)['S1']) and seen['reason'] in re_['not_seen'][ITEM], re_['not_seen']
    counts(re_, first=1, asked=1, cannot_tell=1)
    print('blind      the seats cannot tell: no round; %s is left by the stage: %s' % (ITEM, ' '.join(it['why'].split())[:230]), flush=True)


@check
def noclock():
    run = base / 'noclock'
    # The scene's own case, read before anything the stage says of it: the first seat WAS started inside the stage's clock and ended after it
    # (the stand-in held it back: seenlate), and the second seat was never started (checks/owner_stage.py ask: no seat is started after the
    # clock). A scene that did not make this case fails HERE, whatever the stage then wrote
    t0, until = journal(run), st(run, '5-reopen')['until']
    born, end = (t0.get('reopenseen0_1_0') or {}).get('born'), (rj(run / 'q' / 'done' / 'reopenseen0_1_0.json') or {}).get('end')
    assert first(t0) == ['reopenseen0_1_0'] and born and end and born < until < end, (
        'the scene did not make its case: a first seat started inside the clock of the stage that ends after it, and no second seat', first(t0), born, until, end)
    run, re_, it, t = left('noclock', ITEM, cls='bounds')
    seen = it['reopen_label']['seen']
    assert seen['how'] == 'asked' and seen['outcome'] == 'unverified' and seen['clock'] is True and 'the clock of the reopen stage ended before a seat answered' in it['why'], seen
    # (both seats are named, each with no answer: `by` says to whom the question was addressed)
    assert seen['by'] == ['reopenseen0_1_0', 'reopenseen0_1_1'] and [v['session'] for v in seen['votes']] == seen['by'] and all(v['answer'] is None for v in seen['votes']), seen
    counts(re_, first=1, asked=1, cannot_tell=1)
    print('noclock    the clock of the stage ends before a seat answers: no round; %s is left: %s' % (ITEM, ' '.join(it['why'].split())[:230]), flush=True)


@check
def lateround():
    run, re_, led, t = read('lateround')
    # The scene's own case first: the item of S2 was ordered as it stands, and the clock of the stage was over when its round was to begin
    # (the first seat of the item of S1 was started inside the clock and ended after it: the stand-in held it back)
    born, end = (t.get('reopenseen0_1_0') or {}).get('born'), (rj(run / 'q' / 'done' / 'reopenseen0_1_0.json') or {}).get('end')
    assert born and end and born < re_['until'] < end and re_['ordered'] == [TWO] and len(re_['trials']) == 1, (
        'the scene did not make its case: one item ordered, and the clock of the stage over before its round began', born, re_['until'], end, re_['ordered'], len(re_['trials']))
    tr = re_['trials'][0]
    assert tr['order'] == [TWO] and tr['kept'] is False and tr['why'] == 'out of time' and round_tasks(t) == [], (tr['why'], round_tasks(t))
    # T22: after the clock nothing of a round is prepared. With the line out the library's own deadline still starts no session
    # (common/lib.py submit: StartBusy), but only after the orders were written and the session's folder was laid
    assert not (run / 'reopen' / 'r1' / 'ORDERS.md').exists() and not (run / 's' / 'sim_re1').exists(), (
        'T22: the clock of the stage was over, and a session of the lane was prepared all the same (orders written, a folder laid)',
        sorted(p.name for p in (run / 'reopen' / 'r1').iterdir()), (run / 's' / 'sim_re1').exists())
    two, it = led[TWO], led[ITEM]
    assert (two['state'], two['by'], two['open_reason']['class']) == ('left', 'reopen', 'bounds') and 'out of time' in two['why'], (two['state'], two['open_reason'], two['why'])
    assert (it['state'], it['by'], it['open_reason']['class']) == ('left', 'reopen', 'bounds') and it['reopen_label']['seen']['clock'] is True, (it['state'], it['open_reason'])
    untouched(run)
    assert farm(run) == going(run) and last_line(run)[0] >= 1, (farm(run), last_line(run))
    print('lateround  T22: the clock of the stage is over before the round for %s begins: no session, no orders written, no folder laid; not kept (%s); both items left (bounds)'
          % (TWO, tr['why']), flush=True)


@check
def notkept():
    run, re_, led, t = read('notkept')
    two = TWO
    go, tr = going(run), re_['trials'][0]
    assert go['S2'] == elected(run, 'S2') and go['S1'] == 'S1fix' and led[two]['version'] == go['S2'], (go, led[two]['version'])
    assert sorted(re_['ordered']) == sorted(tr['order']) == sorted([ITEM, two]) and tr['kept'] is True and re_['pending'] == sorted([ITEM, two]) and re_['cured'] == [], (re_['ordered'], tr['why'])
    for fid in (ITEM, two):
        credited(run, fid)
    s2 = led[two]['reopen_label']['seen']
    assert (s2['how'], s2['seen'], s2['on'], s2['of']) == ('said of it', True, go['S2'], go['S2']) and 'votes' not in s2, s2
    asked = first(t)
    assert asked and asked == led[ITEM]['reopen_label']['seen']['by'] and all(go['S2'] not in (run / 's' / x / 'PROMPT.md').read_text() for x in asked), asked
    counts(re_, first=1, asked=1, still_there=1)
    assert tr['seen'][two] == dict(of=go['S2'], on=go['S2'], how='said of it', outcome=None) and tr['seen'][ITEM]['how'] == 'asked', tr['seen']
    assert sorted(re_['first']['items']) == [ITEM], re_['first']['items']
    print('notkept    the fix of S2 is not kept, %s goes on and %s was recorded of it: ordered as it stands, nobody asked; %s (of %s, %s goes on) is asked first; '
          'one round for both, kept' % (go['S2'], two, ITEM, elected(run), go['S1']), flush=True)


# ---- an item of another writer
@check
def earlier():
    run, re_, led, t = read('earlier')
    it = led[SEAT]
    assert it['version'] == it['reach_of'] == elected(run) != going(run)['S1'] and it['reach_by'] == OTHER_BY, (it['version'], it['reach_of'], it['reach_by'])
    assert any(x.get('by') == 'label' and x.get('state') == 'left' for x in it['history']), 'what was said of the earlier version is kept in its history'
    counts(re_, first=1, asked=1, still_there=1)
    assert credited(run, SEAT)['reopen_credit']['shown']['original'] == it['reach_of'], 'the seats that are not the round\'s are shown the version the reach was said of'
    print('earlier    %s, left by another writer (%s) with a reach said of %s while %s goes on: %d seat(s) asked first, still there; ordered, kept, closed by seats that are not '
          'the round\'s' % (SEAT, it['reach_by'], it['reach_of'], going(run)['S1'], len(first(t))), flush=True)


@check
def labelfirst():
    run, re_, led, t = read('labelfirst')
    it, on, of = led[SEAT], going(run)['S1'], elected(run)
    try:
        import closing
        rule = hasattr(closing, '_reach_stale')
    except ImportError:
        rule = False
    if not rule:                                    # no label check that takes such a reach off: this stage asks first, as of any writer's item
        assert held('labelfirst', SEAT) == [] and it['reach_by'] == LABEL_SEAT, (held('labelfirst', SEAT), it.get('reach_by'))
        print('labelfirst the label seat\'s own item, said of %s while %s goes on, in a tree whose label check leaves that reach on the item: asked first by this stage, '
              'still there; ordered, kept' % (of, on), flush=True)
        return
    untouched(run)
    assert on != of and first(t) == [] and watched(t) == [] and round_tasks(t) == [] and re_['trials'] == [] and re_['ordered'] == [] and farm(run) == going(run), \
        ('the label check\'s rule did not come first: this stage asked or ordered', first(t), re_['ordered'])
    assert SEAT not in (re_.get('items') or []) and not re_.get('pending') and not re_.get('cured') and not (run / 'reopen/r1').exists(), (re_.get('items'), re_.get('pending'))
    assert (it['state'], it['by']) == ('left', 'label') and it.get('reach') is None and it.get('needs') == [] and it['reach_of'] == on and it['reach_by'] == LABEL_SEAT, \
        (it['state'], it['by'], it.get('reach'), it.get('needs'), it.get('reach_of'))
    assert it['open_reason']['class'] == 'unverified' and of in it['why'] and on in it['why'] and 'nobody has said what a cure of it needs there' in it['why'], it['why']
    assert 'closing' not in it and 'reopen' not in it, ('this stage settled an item it was not given', sorted(it))
    said = reopen.ALONE % (reopen.LABEL_KEY, reopen.VERIFY_KEY)
    assert said in (run / 'sched.log').read_text(errors='replace'), 'the log does not say that the label key alone leaves such a finding without a round'
    print('labelfirst the label seat\'s own item, said of %s while %s goes on: the label check takes that reach off first (left by label, class unverified, no reach); this stage '
          'asks nobody and orders no round; the item stays open. That is the arrangement of the label key alone, and the log says it (%s ...)' % (of, on, said[:70]), flush=True)


@check
def egone():
    run, re_, it, t = closed('egone', SEAT, 'reopen/input.json')
    assert it['closing']['by'] == first(t) and len(first(t)) == 2 and it['was']['state'] == 'left' and it['was']['by'] == 'label' and it['was']['reach_of'] == elected(run), it['was']
    counts(re_, first=1, asked=1, cured=1)
    print('egone      the same, cured in %s: no round; closed on the seats\' answer, and it says what was left before (%s by %s)' % (it['after_version'], it['was']['state'], it['was']['by']),
          flush=True)


@check
def eblind():
    run, re_, it, t = left('eblind', SEAT)
    seen = it['reopen_label']['seen']
    assert seen['how'] == 'asked' and seen['outcome'] == 'unverified' and seen['by'] == first(t) and first(t) and seen['of'] == elected(run), seen
    assert [x for x in it['history'] if x.get('by') == 'label' and x.get('state') == 'left'], 'what was said of the earlier version is kept in its history'
    counts(re_, first=1, asked=1, cannot_tell=1)
    print('eblind     the same, the seats cannot tell: no round; left: %s' % ' '.join(it['why'].split())[:230], flush=True)


# ---- an open item a check raised with its reach
@check
def look():
    run, re_, led, t = read('look')
    it = led[LOOK]
    assert it['version'] == elected(run) != going(run)['S1'] and it['reach_by'] == 'look' and 'reach_of' not in it and re_['standin_labels'] == [], (it['version'], it['reach_by'])
    assert re_['trials'][0]['seen'] == {LOOK: dict(of=elected(run), on=going(run)['S1'], how='asked', outcome='still there')}, re_['trials'][0].get('seen')
    counts(re_, first=1, asked=1, still_there=1)
    credited(run, LOOK)
    print('look       %s, an open item of a look at %s while %s goes on: %d seat(s) asked first, still there; ordered, kept, closed by seats that are not the round\'s' % (LOOK, it['version'], going(run)['S1'], len(first(t))),
          flush=True)


@check
def lookgone():
    run, re_, it, t = closed('lookgone', LOOK, 'reopen/input.json')
    assert it['closing']['by'] == first(t) and len(first(t)) == 2 and it['was']['state'] == 'open' and it['was']['reach_by'] == 'look', (it['closing'], it['was'])
    assert 'seats' not in it and it['reopen_label']['seen']['added'] == ['added1'], 'an item a look raised names no seats of its own: the stage asks one of its choosing and a second'
    counts(re_, first=1, asked=1, cured=1)
    print('lookgone   the same, cured in %s: no round; closed on the seats\' answer (%s)' % (it['after_version'], ' '.join(it['closing']['by'])), flush=True)


@check
def lookblind():
    run, re_, it, t = left('lookblind', LOOK)
    seen = it['reopen_label']['seen']
    assert seen['how'] == 'asked' and seen['outcome'] == 'unverified' and seen['by'] == first(t) and first(t), seen
    counts(re_, first=1, asked=1, cannot_tell=1)
    print('lookblind  the same, the seats cannot tell: no round; left: %s' % ' '.join(it['why'].split())[:230], flush=True)


@check
def bare():
    run, re_, it, t = left('bare', SEAT, 'neither')
    assert 'version' not in {k for k, v in it.items() if v is not None} and 'reach_of' not in it and first(t) == [], (it.get('version'), first(t))
    assert 'does not say which version' in it['why'] and it['reopen_label']['seen']['how'] == 'not asked', it['why']
    counts(re_, first=1, neither=1)
    print('bare       an item that names no version: nobody can be asked, no round; left: %s' % ' '.join(it['why'].split())[:230], flush=True)


@check
def now():
    run, re_, led, t = read('now')
    it, tr = led[SEAT], re_['trials'][0]
    seen = it['reopen_label']['seen']
    assert it['reach_of'] == going(run)['S1'] != it['version'] and (seen['how'], seen['seen']) == ('said of it', True) and first(t) == [], (it['reach_of'], seen, first(t))
    assert re_['ordered'] == re_['pending'] == [SEAT] and re_['cured'] == [] and tr['kept'] is True and it['state'] == 'repair' and it['by'] == 'reopen', (re_['ordered'], tr['why'])
    credited(run, SEAT)
    counts(re_)
    print('now        the control: a reach said of %s, the version that goes on: ordered as it stands, nobody asked first, the round kept, cured' % it['reach_of'], flush=True)


# ---- an item that carries the seats' answer about a version
@check
def vstill_vworse():
    for n, out in (('vstill', 'still there'), ('vworse', 'worse')):
        run, re_, led, t = read(n)
        it, tr = led[SEAT], re_['trials'][0]
        seen = it['reopen_label']['seen']
        assert it['verify']['version'] == going(run)['S1'] and it['verify']['outcome'] == out and first(t) == [], (it['verify'], first(t))
        assert (seen['how'], seen['outcome'], seen['seen'], seen['record']) == ('record', out, True, 'verify') and seen['by'] == [v['name'] for v in it['verify']['votes']], seen
        assert re_['ordered'] == re_['pending'] == [SEAT] and re_['cured'] == [] and tr['kept'] is True and it['state'] == 'repair', (re_['ordered'], tr['why'])
        credited(run, SEAT)                         # (the answer it carries is about the lock before the round: no answer about the new one, the stage asks)
        counts(re_, first=1, read=1, **{out.replace(' ', '_'): 1})
        print('%-10s it carries the answer "%s" of seats who were shown %s: ordered, nothing more asked, the round kept' % (n, out, going(run)['S1']), flush=True)


@check
def vcured():
    run, re_, it, t = closed('vcured', SEAT, 'verify')
    assert first(t) == [] and it['closing']['by'] == [v['name'] for v in it['verify']['votes']] and it['reopen_label']['seen']['how'] == 'record', (first(t), it['closing'])
    counts(re_, first=1, read=1, cured=1)
    print('vcured     it carries the answer "cured" about %s: no round, nobody asked again; closed on that record' % it['after_version'], flush=True)


@check
def vblind():
    run, re_, it, t = left('vblind', SEAT)
    seen = it['reopen_label']['seen']
    assert first(t) == [] and (seen['how'], seen['outcome']) == ('record', 'unverified'), (first(t), seen)
    assert re_['not_seen'][SEAT] == 'unverified on %s: %s' % (going(run)['S1'], it['verify']['why']), re_['not_seen']
    counts(re_, first=1, read=1, cannot_tell=1)
    print('vblind     it carries "unverified" about %s: not ordered and not asked again; left: %s' % (going(run)['S1'], ' '.join(it['why'].split())[:230]), flush=True)


@check
def vother():
    run, re_, led, t = read('vother')
    it = led[SEAT]
    assert it['verify']['version'] == elected(run) != going(run)['S1'] and it['verify']['outcome'] == 'still there' and it['reopen_label']['seen']['how'] == 'asked', it['verify']
    counts(re_, first=1, asked=1, still_there=1)
    print('vother     an answer about %s is no answer about %s: %d seat(s) asked first, still there; ordered, kept' % (it['verify']['version'], going(run)['S1'], len(first(t))),
          flush=True)


def two_answers(n):
    """An item that carries `still there` under the name of the version that goes on, about another saved file than
    the lock of that name holds, and whose seats, asked of that version, answer cured: nothing closes it and no
    round is ordered; it is left, class still, with both answers named."""
    run, re_, it, t = left(n, SEAT, cls='still')
    seen, on = it['reopen_label']['seen'], going(run)['S1']
    two, file = seen['beside'], rj(run / 's' / ('lock_' + on) / 'work/out/check/check.json')['blend_sha256']
    assert it['verify']['version'] == on and it['verify']['outcome'] == 'still there' and it['verify']['pin'] != file, ('the record is under the name of the version that goes on, about another file', it['verify'])
    assert first(t) and (seen['how'], seen['outcome'], seen['by'], seen['pin']) == ('asked', 'cured', first(t), file) and all(v['answer'] == 'cured' for v in seen['votes']), (first(t), seen)
    assert two == dict(record='verify', version=on, outcome='still there', says=['still there'], votes=[dict(session=v['name'], answer='still there') for v in it['verify']['votes']],
                       pin=it['verify']['pin'], why='the record of verify under this version name is about another file'), two
    assert 'closing' not in it and 'evidence' not in it and it.get('after') != 'cured' and not [h for h in it['history'] if h.get('by') == 'reopen' and h.get('state') in ('note', 'repair')], \
        ('two answers under one version name, and the item was closed', it['state'], it.get('closing'))
    assert 'is about another file' in it['why'] and 'the seats\' answer stands beside it and closes nothing' in it['why'] and all(x in it['why'] for x in first(t)), it['why']
    counts(re_, first=1, asked=1, cured=1)
    assert re_['first']['items'][SEAT] == dict(of=elected(run), on=on, how='asked', outcome='cured', ground=None, beside=['still there']), re_['first']['items']
    return run, it, t


@check
def vpin():
    run, it, t = two_answers('vpin')
    print('vpin       it carries "still there" under the name %s about another saved file; the seats asked of %s answer cured (%s): two answers under one version name; '
          'no round, nothing closed; left (still): %s' % (going(run)['S1'], going(run)['S1'], ' '.join(first(t)), ' '.join(it['why'].split())[:330]), flush=True)


@check
def vpinplant():
    try:
        two_answers('vpinplant')
    except AssertionError as e:
        lost = ' '.join(str(e).split())[:200]
    else:
        raise AssertionError('a stage that does not look for the other answer was not seen: what vpin asserts holds on it')
    run, re_, led, t = read('vpinplant')
    it = led[SEAT]
    was = [it] + [h for h in it['history'] if h.get('by') == 'reopen']
    assert first(t) and any(h.get('state') == 'note' and h.get('by') == 'reopen' for h in was) and it['verify']['outcome'] == 'still there' and it['verify']['version'] == going(run)['S1'], \
        ('the plant did not close it', it['state'], it.get('by'))
    assert re_['seen_cured'] == [SEAT] and re_['not_seen'] == {} and 'beside' not in re_['first']['items'][SEAT], (re_['seen_cured'], re_['not_seen'])
    print('vpinplant  with the stage not looking for the other answer, the seats\' cured closes %s (a note by reopen) while it carries "still there" under that version name: '
          'what vpin asserts fails on it (%s)' % (SEAT, lost), flush=True)


# ---- a finding the seats did not find in the version that goes on, and a round that another finding ordered
@check
def half():
    run, re_, led, t = read('half')
    it, two, tr, go = led[ITEM], led[TWO], re_['trials'][0], going(run)
    new, asked, again = re_['shots']['S1']['name'], first(t), watched(t)
    assert len(re_['trials']) == 1 and tr['order'] == [TWO] and tr['kept'] is True and re_['ordered'] == [TWO] and re_['pending'] == sorted([ITEM, TWO]) and re_['cured'] == [], (tr['order'], tr['why'])
    assert re_['seen_cured'] == re_['not_ordered'] == [ITEM] and re_['not_seen'] == {}, (re_['seen_cured'], re_['not_seen'])
    counts(re_, first=2, asked=2, cured=1, still_there=1)
    assert new == go['S1'] + 're1' and farm(run) == {sid: v + 're1' for sid, v in go.items()}, (new, farm(run))
    w = tr['watch'][ITEM]
    assert again and all(x.startswith('reopenwatch1_1_') for x in again) and [v['name'] for v in w['votes']] == again and w['outcome'] == 'cured' and sorted(tr['watch']) == [ITEM], (again, tr['watch'])
    assert [v['seat'] for v in w['votes']] == [v['seat'] for v in it['reopen_label']['seen']['votes']], 'the seats of the first question are the seats asked again'
    text = (run / 's' / again[0] / 'PROMPT.md').read_text()
    assert SENTENCE not in text and it['text'] in text and elected(run) in text and new in text and texts(run, t) == asked, text[-700:]
    assert max(t[x]['born'] for x in t if x.startswith('reopencheck')) <= min(t[x]['born'] for x in again), 'the seats of the order are asked before the seats of a finding that was not there'
    # the seats asked again are the round's own: their answer keeps the round and closes nothing. The finding waits, and is a note again
    # on the answer of seats that are not the round's about the new lock
    assert credited(run, ITEM, watch=True) == it and credited(run, TWO) == two, 'read twice, two items'
    assert (it['state'], it['by'], it['after'], it['after_version']) == ('note', 'reopen', 'cured', new) and not {'restated', 'reopen_checks', 'reopen_watch'} & set(it), it
    cl, ev, cure = it['closing'], it['evidence'], it['round_cure']
    assert cure['by'] == again and cure['evidence']['before'] == elected(run) and cl['by'] == [x for x in close_tasks(t) if x in cl['by']] and not set(cl['by']) & set(again), (cure, cl)
    assert it['reopen'] == dict(round=1, record='reopen/r1/round.json', decision='kept', outcome='cured', credit='seats', watch=True) and new in it['why'], it['reopen']
    assert (ev['round']['record'], ev['lock'], ev['replaced'], ev['first']['lock'], ev['first']['record']) == ('reopen/r1/round.json', new, go['S1'], go['S1'], 'reopen/input.json'), ev
    assert it['was']['state'] == 'open' and 'kept for another finding' in it['why'], (it['was'], it['why'])
    assert tr['checked']['items'][ITEM] == dict(shot='S1', outcome='cured', by=again, watch=True) and sorted(tr['checked']['items']) == sorted([ITEM, TWO]), tr['checked']['items']
    lacks = json.dumps((rj(run / 'film/delivery.json') or {}).get('lacks', {}))
    assert (two['state'], two['by']) == ('repair', 'reopen') and ITEM not in lacks and TWO not in lacks, (two['state'], lacks[:300])
    print('half       the seats find %s cured in %s and %s still there in %s: ONE round, for %s alone; it locks both shots again, and the seats of %s are asked again of %s '
          '(%s): cured; the round is kept, both wait; %s is a note on %s by seats that are not the round\'s (%s) and is not written as cured by the round'
          % (ITEM, go['S1'], TWO, go['S2'], TWO, ITEM, new, ' '.join(again), ITEM, new, ' '.join(cl['by'])), flush=True)


def unkept(n, outcome, cls):
    """The round that another finding ordered is not kept: the seats of a finding that was not in the version that
    goes on do not see it cured in the new lock."""
    run, re_, led, t = read(n)
    it, two, tr, go = led[ITEM], led[TWO], re_['trials'][0], going(run)
    untouched(run)
    assert len(re_['trials']) == 1 and tr['order'] == [TWO] and tr['kept'] is False and tr['back'] == {ITEM: outcome} and tr['checks'][TWO]['outcome'] == 'cured', (tr['why'], tr.get('back'))
    assert re_['cured'] == [] and re_['shots'] == {} and farm(run) == go and watched(t) and tr['watch'][ITEM]['outcome'] == outcome, (re_['shots'], farm(run))
    assert 'did not find in the version that goes on' in tr['why'] and ITEM in tr['why'] and 'checked' not in tr, tr['why']
    assert (two['state'], two['by']) == ('left', 'reopen') and two['open_reason']['class'] == cls and tr['why'] in two['why'] and two['reopen']['decision'] == 'reverted', two
    assert (it['state'], it['by'], it['after'], it['after_version']) == ('note', 'reopen', 'cured', go['S1']) and not {'reopen', 'round_cure', 'reopen_credit'} & set(it), it
    assert re_['pending'] == [] and close_tasks(t) == [], (re_['pending'], close_tasks(t))
    assert it['closing']['asked_of']['version'] == go['S1'] and it['closing']['by'] == [x for x in first(t) if x.startswith('reopenseen0_1_')], it['closing']
    told = rj(run / 'film/delivery.json')['lacks']['closure']
    assert TWO in json.dumps(told) and last_line(run)[0] >= 1, (told, last_line(run))
    return run, tr, two


@check
def back():
    run, tr, two = unkept('back', 'still there', 'worse')
    print('back       the seats find %s back in the new lock: the round is not kept, the data untouched; %s is left: %s' % (ITEM, TWO, ' '.join(two['why'].split())[:260]), flush=True)


@check
def backblind():
    run, tr, two = unkept('backblind', 'unverified', 'unverified')
    print('backblind  the seats cannot tell whether %s is cured in the new lock: the round is not kept; %s is left (%s)' % (ITEM, TWO, two['open_reason']['class']), flush=True)


# ---- an item a rule raised on another version of the shot
@check
def rule():
    run, re_, it, t = left('rule', RULE, 'rule')
    assert first(t) == [] and it['version'] == elected(run) and it['reopen_label']['verify'] == 'check' and 'not for the version in use' in it['why'], (first(t), it['why'])
    assert [x for x in it['history'] if x.get('by') == 'proofrun' and x.get('state') == 'left'], 'what the check wrote is kept in its history'
    counts(re_, first=1, rule=1)
    print('rule       a rule raised it on %s and %s goes on: no round, nobody asked; left: %s' % (it['version'], going(run)['S1'], ' '.join(it['why'].split())[:230]), flush=True)


# ---- the plant
@check
def planted():
    lost = held('planted', SEAT)
    run, re_, led, t = read('planted')
    tr, = re_['trials']
    assert first(t) == [] and tr['order'] == [SEAT] and tr['kept'] is True and led[SEAT]['reach_of'] == elected(run) != going(run)['S1'], (first(t), tr['order'])
    assert lost and any('nobody was asked' in x for x in lost) and any('asked first' in x for x in lost), lost
    print('planted    with the stage taking every item as said of the version that goes on, a round is ordered and kept for a finding said of %s and nobody is asked of %s: '
          '%d of the assertions of earlier fail on it (%s)' % (elected(run), going(run)['S1'], len(lost), '; '.join(lost)[:300]), flush=True)


@check
def plantedmain():
    lost = held('plantedmain', ITEM)
    run, re_, led, t = read('plantedmain')
    tr, = re_['trials']
    assert first(t) == [] and tr['order'] == [ITEM] and tr['kept'] is True and led[ITEM]['version'] == elected(run) != going(run)['S1'], (first(t), tr['order'])
    assert lost and any('nobody was asked' in x for x in lost) and any('asked first' in x for x in lost), lost
    print('plantedmain the same on the main path: a round is ordered and kept for %s, recorded of %s, and nobody is asked of %s: %d of the assertions of main fail on it'
          % (ITEM, elected(run), going(run)['S1'], len(lost)), flush=True)


for n, text in FAILED:
    print('FAILED %s\n%s' % (n, text), flush=True)
assert not FAILED, 'what does not hold: %s' % ', '.join(n for n, _ in FAILED)
print('reopen_seen ok')
