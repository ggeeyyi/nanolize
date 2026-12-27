# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A record is read in place of the stage's own question only where it names JUDGING SEATS OF THE RUN that were
started and ended (lanework/reopen.py: seats_lack, record_lack; docs/REOPEN.md steps 1, 9, 10).

The stage of a reopen round reads the answer an item carries (`verify`: version, outcome, votes) in place of
asking its own seats at two places, the first question (Reopen.sighting) and the credit after a kept round
(Reopen.credit), and at a third it reads such a record as "who saw a note cured" (cure_on_record, at the scene's
end). Who a vote's name stands for is read from the run's own records, never from the shape of the name:
RUN/tasks/<name>.json is a record of that name; it is a session that judges (a session's `kind`, never "cmd";
`schema` and `answer`; in no `sessions` map of a stage record); RUN/q/done/<name>.json says it ended (`rc` the
number 0, not lost, no error, the task's own `question`). A record that names nobody of the run, WHATEVER IT
SAYS, is no answer: it closes nothing, orders nothing and leaves nothing unasked; the stage asks its own seats,
the full number, and keeps the record beside for the reader (`unseated`), named in no closing.

1. In process, on records CONSTRUCTED here (no scheduler: _reopen.task_records writes the two records a task
   that ended leaves, in the forms of lib.submit and of the node's publish): every criterion, one row each; the
   order in which two lacks are said; the reading of a record (record_lack); the reading of one item at the
   first question (sighting) and of who saw a note cured (cure_on_record).
   WHERE THE TREE HAS THE LEDGER'S OTHER PACKAGE (checks/closing.py), the same rows are put to its
   named_tasks(seats=True), whose criteria these are field for field: both say "a seat" or "no seat" of every row,
   and name the same lack. In a tree without that file the section says that it did NOT run.

2. Scenes (stand-in sessions; plug words of _reopen_scene.py: who a `verify` record names, voters()):
   The first question, an item that was said of another version than the one that goes on:
     vcured      CONTROL: the record says cured, by two seats of the run: closed on that record, nobody asked
     gcured      the record says cured under two names NOBODY STARTED: no answer. The stage asks its own two
                 seats, who say cured: closed on those two; the record beside (`seen.unseated`), in no closing
     gcuredstill the same record, and the stage's seats SEE the finding: a round is ordered and kept; the
                 record closed nothing
     gstill      the record says still there under two names nobody started: it orders NO ROUND. The stage's
                 seats are asked and say cured: two answers under one version name close nothing; left (still)
     gblind      the record says unverified under such names: it leaves nothing unasked; the stage's seats
                 are asked and say cured: closed on them
     ghalf       one voter is a seat of the run, the other name is nobody's: no answer; asked, closed on the
                 stage's own two
     gtasks      the names are tasks of the run that are no judging seats (the program's task that made the
                 elected lock; the session that made the elected version): no answer
     gfailed     both voters were started as judges and the session of the second FAILED (exit code 1): its end
                 is no end with an answer; no answer
   The credit after a kept round (a stand-in for the other package's checks on the new lock, hook...):
     hcured      the item carries `cured` about the NEW lock under two names nobody started: no credit on it.
                 The stage asks its own outside seats, who say cured: credited on those (`reopen.credit: seats`);
                 the record beside (`reopen_credit.unseated`), in no closing
     hstill      ... `still there` under such names: the stage asks its own outside seats, who say cured: two
                 answers under one version name; left (still), the round stays kept
   Who saw a note cured (the scene's end; a note of the shot a kept round locked again):
     nvoted      CONTROL: the note carries `cured` about the version before the round by two seats of the run:
                 it keeps its state, and the delivery names it with both versions (`reopen_restated`)
     nghost      ... under two names nobody started: nobody saw it cured. It is left by the stage (unverified)
                 like every note nobody asked, and the delivery names it as a lack

NOT held by the rule, and by no row here (named limits): that the task's question was the finding's, and that the
answer in the session's folder is the answer the vote states.
"""
import json
import tempfile
import traceback
from pathlib import Path

from _revise import root, rj, tree
from _reopen import ITEM, CLOSINGS, scenes, ended, journal, st, ledger, going, farm, round_tasks, untouched, last_line, credited, uncredited, close_tasks, standard, seated, task_records

import reopen

SEAT, PLAIN = 'review:S1:sway', 'critic:S1:tint'    # (_reopen_scene.py: seatlabel; plainnote)

# ---------------------------------------------------------------- the scenes are started first
base = root('reopen_seats')
ON = dict(reopen_rounds=1)
OTHER = 'nolabel seatlabel seatearlier'
CASES = dict(vcured=OTHER + ' verifycured', gcured=OTHER + ' verifycured recordghost seencured', gcuredstill=OTHER + ' verifycured recordghost',
             gstill=OTHER + ' verifystill recordghost seencured', gblind=OTHER + ' verifyblind recordghost seencured',
             ghalf=OTHER + ' verifycured recordhalf seencured', gtasks=OTHER + ' verifycured recordtasks seencured', gfailed=OTHER + ' verifycured recordfailed seencured',
             hcured='hookcured recordghost', hstill='hookstill recordghost', nvoted='plainnote notevoted', nghost='plainnote notevoted recordghost')
JOBS = {n: (base / n, dict(config=ON, case=case)) for n, case in CASES.items()}
got = scenes(JOBS, width=8)
print('%d scenes ended' % len(JOBS), flush=True)

FAILED = []                                         # every row is read, in process and of the scenes, and what does not hold is said of all of them at once


def check(fn):
    try:
        fn()
    except Exception:
        FAILED.append((fn.__name__, traceback.format_exc()))
    return fn


# ---------------------------------------------------------------- 1. in process: the criteria, one row each
tmp = Path(tempfile.mkdtemp(prefix='reopen_seats-in-'))
A, B, Q = 'seat_a', 'seat_b', 'Is this still to be seen?'
task, end = lambda run, n: run / 'tasks' / (n + '.json'), lambda run, n: run / 'q' / 'done' / (n + '.json')


def made(tag, *names):
    """CONSTRUCTED: a run folder with the two records that a judging seat which ended leaves, for each of `names`."""
    run = tmp / tag
    for d in ('tasks', 'q/done', 'stage'):
        (run / d).mkdir(parents=True, exist_ok=True)
    for n in names:
        task_records(run, n, 'claude', Q)
    return run


def change(path, drop=(), **kv):
    d = rj(path)
    d.update(kv)
    for k in drop:
        d.pop(k, None)
    path.write_text(json.dumps(d, indent=1))


ROWS = []                                           # (the row, its run, the names, the words of the lack that both readings must say or None: every name is a seat, the names it must name)


def row(tag, want, names=(A, B), edit=None, seats=(A, B), who=(B,)):
    run = made(tag.replace(' ', '_'), *seats)
    if edit:
        edit(run)
    ROWS.append((tag, run, list(names), want, list(who) if want else []))


def named(tag, lack, names, who):
    """The lack names the names that are no seats, and none of the others."""
    assert all(n in lack for n in who) and not [n for n in names if n not in who and n in lack], (tag, 'the lack does not name exactly the names that are no seats', who, lack)


row('two seats of the run', None)
row('one seat of the run', None, names=(A,))
row('no task of one name', 'the run has no task of that name', names=(A, 'ghost_1'), who=('ghost_1',))
row('no task of either name', 'the run has no task of those names', names=('ghost_0', 'ghost_1'), who=('ghost_0', 'ghost_1'))
row('a path for a name', 'the run has no task of that name', names=('../tasks/' + A,), who=('../tasks/' + A,))
row('a record under another name', 'the run has no task of that name', edit=lambda r: change(task(r, B), name='seat_c'))
row('a run with no task record', 'the run has no task record at all (`tasks/`)', seats=(), who=(A, B))
row('a program\'s task', 'a program\'s task', edit=lambda r: change(task(r, B), kind='cmd'))
row('no kind on record', 'no kind of session is on record', edit=lambda r: change(task(r, B), drop=['kind']))
row('an empty kind', 'no kind of session is on record', edit=lambda r: change(task(r, B), kind=''))
row('no schema', 'a session with no form to answer by (no `schema`)', edit=lambda r: change(task(r, B), drop=['schema']))
row('no answer file', 'a session with no form to answer by (no `answer`)', edit=lambda r: change(task(r, B), drop=['answer']))
row('neither schema nor answer', 'a session with no form to answer by (no `schema`, no `answer`)', edit=lambda r: change(task(r, B), drop=['schema', 'answer']))
row('a session that made a version', 'a session that made a version (stage/5-fix.json, `sessions`)',
    edit=lambda r: (r / 'stage' / '5-fix.json').write_text(json.dumps(dict(sessions={B: dict(version='S1fix')}))))
row('no end record', '(`q/done/`: no record)', edit=lambda r: end(r, B).unlink())
row('a lost task', '(`q/done/`: lost)', edit=lambda r: change(end(r, B), lost=True, rc=-9))
row('an end with an error', '(`q/done/`: an error)', edit=lambda r: change(end(r, B), is_error=True))
row('exit code 1', '(`q/done/`: rc 1)', edit=lambda r: change(end(r, B), rc=1))
row('exit code "0", a text', '(`q/done/`: rc "0")', edit=lambda r: change(end(r, B), rc='0'))
row('exit code true', '(`q/done/`: rc true)', edit=lambda r: change(end(r, B), rc=True))
row('no exit code', '(`q/done/`: rc null)', edit=lambda r: change(end(r, B), drop=['rc']))
row('the end of another question', '(`q/done/`: the end of another question than the task\'s)', edit=lambda r: change(end(r, B), question='another question'))
# the order in which two lacks are said: a name without a task before a task that is no seat, and that before a seat that never ended
row('no task, beside a program\'s task', 'the run has no task of that name', names=(B, 'ghost_1'), edit=lambda r: change(task(r, B), kind='cmd'), who=('ghost_1',))
row('a program\'s task, beside a seat that never ended', 'a program\'s task', edit=lambda r: (change(task(r, B), kind='cmd'), end(r, A).unlink()))


@check
def criteria():
    for tag, run, names, want, who in ROWS:
        lack = reopen.seats_lack(run, names)
        assert (lack is None) == (want is None) and (want is None or want in lack), (tag, 'the stage reads it as %s' % (lack or 'seats of the run'), want)
        if want:
            named(tag, lack, names, who)
    assert reopen.seats_lack(ROWS[0][1], []) == 'no seat is named' == reopen.seats_lack(ROWS[0][1], [None, '']), 'nobody was read as "every one of them is a seat"'
    assert reopen.seats_lack(tmp / 'no_such_run', [A]).startswith('the run has no task record at all'), 'a folder that is no run'
    assert reopen.stage_sessions(ROWS[0][1]) == {} and reopen.stage_sessions(made('a_session_that_made_a_version')) == {B: 'stage/5-fix.json'}
    print('criteria   %d rows on constructed records: %d read as seats of the run, %d as no seat (no task of the name; a program\'s task; no kind; no schema, no answer; a session that '
          'made a version; no end record, lost, an error, an exit code that is not the number 0, the end of another question); nobody is no seat'
          % (len(ROWS), sum(1 for r in ROWS if r[3] is None), sum(1 for r in ROWS if r[3])), flush=True)


def other_package():
    """The module of the ledger's other package with the standard for the seats of a closing, or None in a tree without it."""
    try:
        import closing
    except ImportError:
        return None
    return closing if hasattr(closing, 'named_tasks') else None


@check
def alike():
    """The row that holds the two alike: where the tree has the ledger's other package, its standard says of every
    row what the stage says, and names the same lack."""
    closing = other_package()
    if closing is None:
        print('alike      NOT RUN in this tree: it has no checks/closing.py with named_tasks (the standard of the ledger\'s other package). The row that holds the stage\'s '
              'criteria and that standard\'s alike is the join\'s', flush=True)
        return
    for tag, run, names, want, who in ROWS:
        mine, theirs = reopen.seats_lack(run, names), closing.named_tasks(run, names, seats=True)
        assert (mine is None) == (theirs is None), (tag, 'THE TWO DIFFER: the stage says %s, the standard says %s' % (mine or 'seats of the run', theirs or 'seats of the run'))
        assert want is None or (want in mine and want in theirs), (tag, 'the two name another lack', mine, theirs)
        if want:
            named(tag, theirs, names, who)
    assert reopen.stage_sessions(made('a_session_that_made_a_version')) == closing.stage_sessions(made('a_session_that_made_a_version')), 'the sessions that made a version are read differently'
    # (the one difference, by intent: no name at all. The standard has nothing to hold then; the stage never reads nobody as a seat. record_lack never asks it)
    assert closing.named_tasks(ROWS[0][1], [], seats=True) is None and reopen.seats_lack(ROWS[0][1], []) is not None
    print('alike      the stage\'s seats_lack and the standard\'s named_tasks(seats=True) of this tree say the same of all %d rows, with the same lack named (the one difference, by '
          'intent: no name at all is nothing to hold for the standard and no seat for the stage)' % len(ROWS), flush=True)


yes = lambda n, o='cured': dict(name=n, outcome=o, reason='r')
rec = lambda votes, o='cured', **more: dict(version='S1fix', before='S1a', outcome=o, votes=votes, question='q', why='w', **more)
G = ['ghost_S1fix_0', 'ghost_S1fix_1']


@check
def records():
    run = made('record', A, B)
    lack = lambda votes, o='cured': reopen.record_lack(run, rec(votes, o))
    assert lack([yes(A), yes(B)]) is None and lack([yes(A, 'still there'), yes(B, 'unverified')], 'still there') is None, 'a record of two seats of the run, one vote each'
    for votes in ([], None):
        assert lack(votes, 'unverified') == 'it names no seat that answered (no vote on record)', (votes, lack(votes, 'unverified'))
    assert lack([yes(A), dict(outcome='cured')]) == 'its votes are not one for each seat (seat_a, a vote with no name): one seat is one answer', lack([yes(A), dict(outcome='cured')])
    assert lack([yes(A), yes(A)]) == 'its votes are not one for each seat (seat_a, seat_a): one seat is one answer', lack([yes(A), yes(A)])
    assert lack([yes(A), yes(G[1])]) == reopen.seats_lack(run, [A, G[1]]) == 'the run has no task of that name (ghost_S1fix_1)', ('one seat and one name of nobody', lack([yes(A), yes(G[1])]))
    assert lack([yes(G[0]), yes(G[1])]) == 'the run has no task of those names (ghost_S1fix_0, ghost_S1fix_1)', ('two names of nobody', lack([yes(G[0]), yes(G[1])]))
    print('records    a record names the seats that answered: at least one vote, a name for each, none twice, and every name a judging seat of the run that ended', flush=True)


LOCKS = {'S1a': dict(valid=True, name='S1a')}
stage = reopen.Reopen.__new__(reopen.Reopen)
stage.current, stage.ns, stage.cfg, stage.run = {'S1': dict(name='S1fix')}, dict(locked=lambda name, sid: LOCKS[name]), {}, made('sighting', A, B)
see = lambda **it: stage.sighting(dict(dict(id='x', shot='S1', text='t', reopen_label=dict(order=True, verify='seats')), **it))
NONE = 'the run has no task of those names (ghost_S1fix_0, ghost_S1fix_1)'


@check
def first_question():
    for o in ('cured', 'still there', 'worse', 'unverified'):
        s = see(version='S1a', verify=rec([yes(A, o), yes(B, o)], o))      # CONTROL: two seats of the run: the record is read, whatever it says
        assert (s['how'], s['outcome'], s['by']) == ('record', o, [A, B]) and 'unseated' not in s, (o, 'a record of two seats of the run was not read', s)
        s = see(version='S1a', verify=rec([yes(G[0], o), yes(G[1], o)], o))      # the same record under two names nobody started: no answer; the seats are to be asked
        assert s['how'] == 'ask' and s['lock'] is LOCKS['S1a'] and not [k for k in ('outcome', 'by', 'votes', 'record', 'seen', 'saw') if k in s], \
            (o, 'a record that names nobody of the run was read as an answer', s)
        assert s['unseated'] == dict(record='verify', outcome=o, by=G, votes=[dict(session=g, answer=o) for g in G], why=NONE, question='q'), (o, s.get('unseated'))
        s = see(version='S1a', verify=rec([yes(G[0], o), yes(G[1], o)], o, pin='file-of-S1fix'))
        assert s['how'] == 'ask' and s['unseated']['pin'] == 'file-of-S1fix', ('the record that stays beside keeps the file it names', s)
        s = see(verify=rec([yes(G[0], o), yes(G[1], o)], o))      # ... and where nobody can be asked (no version to put beside it): not asked, not closed, not ordered; the reason says both
        assert (s['how'], s['ground'], s['seen']) == ('not asked', 'neither', False) and s['unseated']['by'] == G and 'outcome' not in s, (o, s)
        assert 'it carries the answer %s about S1fix under the names ghost_S1fix_0, ghost_S1fix_1, and %s: that is no answer of a seat of this run; no seat of the stage could be asked: ' % (o, NONE) in s['why'], s['why']
        s = see(version='S9z', verify=rec([yes(G[0], o), yes(G[1], o)], o))      # ... or the lock of the version it was said of is not there
        assert (s['how'], s['ground'], s['seen']) == ('not asked', 'no lock', False) and 'that is no answer of a seat of this run' in s['why'], (o, s)
    for o in ('still there', 'worse', 'unverified'):  # a record that does not say cured: a vote without a name, one name twice, no vote at all: it names no seats, and is no answer
        for votes, why in (([dict(outcome=o)], 'its votes are not one for each seat (a vote with no name): one seat is one answer'),
                           ([yes(A, o), dict(outcome=o)], 'its votes are not one for each seat (seat_a, a vote with no name): one seat is one answer'),
                           ([yes(A, o), yes(A, o)], 'its votes are not one for each seat (seat_a, seat_a): one seat is one answer'),
                           ([], 'it names no seat that answered (no vote on record)')):
            s = see(version='S1a', verify=rec(votes, o))
            assert s['how'] == 'ask' and 'outcome' not in s and s['unseated']['why'] == why and s['unseated']['outcome'] == o, (o, votes, s)
    # (a `cured` that is not whole was no answer before, and stays so: asked, with nothing beside; reopen_seen.py holds those rows)
    s = see(version='S1a', verify=rec([yes(A), dict(outcome='cured')]))
    assert s['how'] == 'ask' and 'unseated' not in s and 'short' not in s, s
    # one seat of the run and one name that is nobody's; a seat that is no judge; a seat that never ended: each is no answer, and the lack says which name
    for edit, names, why in ((None, [A, G[1]], 'the run has no task of that name (ghost_S1fix_1)'),
                             (lambda r: change(task(r, B), kind='cmd'), [A, B], 'the run\'s records say of seat_b: a program\'s task: a seat is a session that judges by a form and made no version'),
                             (lambda r: end(r, B).unlink(), [A, B], 'the run has no record that seat_b ended with an answer (`q/done/`: no record): a seat that never ended answered nothing')):
        stage.run = made('sighting_%d' % len(list(tmp.iterdir())), A, B)
        if edit:
            edit(stage.run)
        for o in ('cured', 'still there'):
            s = see(version='S1a', verify=rec([yes(n, o) for n in names], o))
            assert s['how'] == 'ask' and s['unseated']['why'] == why and s['unseated']['by'] == names, (o, names, s)
    # a whole cured record of FEWER seats of the run than the number is `short`, as before; of nobody of the run it is `unseated`, never both
    stage.run = made('sighting_short', A)
    s = see(version='S1a', verify=rec([yes(A)]))
    assert s['how'] == 'ask' and 'short' in s and s['short']['by'] == [A] and 'unseated' not in s, s
    s = see(version='S1a', verify=rec([yes(G[0])]))
    assert s['how'] == 'ask' and s['unseated']['by'] == [G[0]] and 'short' not in s, s
    print('first question (in process): a record of seats of the run is read as before; one that names nobody of the run, whatever it says, is no answer: the seats are to be asked '
          '(`unseated` beside), and where nobody can be asked the reason says both', flush=True)


@check
def note_cure():
    run = made('note', A, B)
    seats, ghosts = dict(verify=rec([yes(A), yes(B)])), dict(verify=rec([yes(G[0]), yes(G[1])]))
    CURE = dict(record='verify', kind='seats', version='S1fix', on=['S1fix'])
    assert reopen.cure_on_record(seats, run=run) == dict(CURE, by=[A, B]) == reopen.cure_on_record(seats), 'a note that seats of the run saw cured'
    assert reopen.cure_on_record(ghosts, run=run) is None and reopen.cure_on_record(ghosts, 'S1fix', run) is None, 'an answer `cured` of nobody of the run was read as who saw the note cured'
    assert reopen.cure_on_record(ghosts) == dict(CURE, by=G), 'without a run nothing is held of the names (the stage always gives its run: late, sentences)'
    for votes in ([yes(A), yes(G[1])], [yes(A), dict(outcome='cured')], [yes(A), yes(A)], []):
        assert reopen.cure_on_record(dict(verify=rec(votes)), run=run) is None, votes
    # a `closing` on a note is read as it is, with a run too (what another package's closing is worth is that package's standard to say); where the item
    # carries both and the answer names nobody, the closing is what it carries
    RULE = dict(question='q', asked_of=dict(version='S1a'), by='rule:qc_reel', answer='cured')
    both = dict(ghosts, closing=RULE)
    assert reopen.cure_on_record(both, 'S1fix', run)['record'] == 'closing' and reopen.cure_on_record(both, 'S1fix')['record'] == 'verify' \
        and reopen.cure_on_record(dict(seats, closing=RULE), 'S1fix', run)['record'] == 'verify', 'which of two records is read'
    print('note cure  who saw a note cured: the answer `cured` of seats of the run; one that names nobody of the run is nobody\'s; a closing is read as it is', flush=True)


# ---------------------------------------------------------------- 2. the scenes, one by one
def read(n, fid=SEAT):
    run = base / n
    ended(run, *got[n])                             # (asked at each row: a scene that did not end fails its own rows, and the others are read)
    led, t = ledger(run), journal(run)
    it = led[fid]
    return run, st(run, '5-reopen'), it, t, (it.get('reopen_label') or {}).get('seen') or {}, sorted(x for x in t if x.startswith('reopenseen'))


def elected(run, sid='S1'):
    return st(run, '4-shots')['shots'][sid]['winner']


def told(run):
    return rj(run / 'film/delivery.json') or {}


def nobody(run, names):
    """The names a record states are names of nobody: no task of the run, no session folder."""
    t = journal(run)
    assert names and not [n for n in names if n in t or (run / 's' / n).exists() or (run / 'q' / 'done' / (n + '.json')).exists()], ('the scene started somebody under these names', names)


def no_round(n, run, re_, t):
    untouched(run)
    assert re_['trials'] == [] and re_['ordered'] == [] and round_tasks(t) == [] and not (run / 'reopen/r1').exists() and farm(run) == going(run), (
        n, 'a round was ordered, or a session of a round was started', re_['ordered'], round_tasks(t))


OWN = ['reopenseen0_1_0', 'reopenseen0_1_1']        # the seats of the first question about the one item (the item's own seat and one more)


def closed_on_own(n, outcome, names, why):
    """The record the item carries names NOBODY WHO IS A SEAT (`names`, for the reason `why`), and says `outcome`:
    the stage asked its own two seats, who say cured, and closed the finding on THOSE two. No round. The record is
    beside (`seen.unseated`) and in no closing, no evidence and no entry of the delivery."""
    run, re_, it, t, seen, asked = read(n)
    on, of, v = going(run)['S1'], elected(run), it['verify']
    assert (v['version'], v['outcome'], [x['name'] for x in v['votes']]) == (on, outcome, names), (n, 'the scene did not plant the record this row is about', v)
    # THE RECORD ANSWERED NOTHING, read first: the stage's own seats were asked, and the item says so
    assert asked == OWN and seen.get('how') == 'asked', (n, 'the record was read in place of the stage\'s question: nobody was asked', asked, seen.get('how'), seen.get('by'),
                                                         (it['state'], it['by']), ' '.join(str(it.get('why')).split())[:300])
    no_round(n, run, re_, t)
    assert (it['state'], it['by'], it['after'], it['after_version']) == ('note', 'reopen', 'cured', on) and re_['seen_cured'] == [SEAT] and re_['not_seen'] == {}, (n, it['state'], it['by'], it['why'])
    cl, ev = it['closing'], it['evidence']
    assert cl['by'] == OWN == seen['by'] == [x['session'] for x in ev['votes']] and all(x['answer'] == 'cured' for x in ev['votes']) and ev['record'] == 'reopen/input.json', (n, cl['by'], ev)
    assert cl['margin'] == {'asked': 2, 'for': 2, 'against': 0, 'flip': 1} and cl['asked_of']['version'] == on and seen['need'] == 2 and seen['added'] == ['added1'], (n, cl, seen)
    assert seated(run, SEAT) == OWN                 # every name of the closing is a judging seat of the run that ended
    # the record stays beside, for the reader, with its outcome, its names and which of them is no seat; and it is named in NO closing
    assert seen['unseated'] == dict(record='verify', outcome=outcome, by=names, votes=[dict(session=x, answer=outcome) for x in names], why=why, question=v['question']), (n, seen.get('unseated'))
    assert 'short' not in seen and 'beside' not in seen and 'unseated' not in ev and not set(names) & set(cl['by']) and not [x for x in ev['votes'] if x['session'] in names], \
        (n, 'a name of the record is counted in the closing', cl, ev)
    assert not [x for x in names if x not in t and (x in json.dumps(cl) or x in json.dumps(ev))], (n, 'a name of nobody is in the closing or its evidence', cl, ev)
    assert re_['first']['items'][SEAT] == dict(of=of, on=on, how='asked', outcome='cured', ground=None) and re_['first']['asked'] == 1 and re_['first']['read'] == 0, (n, re_['first'])
    rec = told(run)
    e = rec.get('reopen_first') or {}
    assert [r['id'] for r in e.get('items') or []] == [SEAT] and e['items'][0]['by'] == OWN and e['items'][0]['record'] == 'reopen/input.json', (n, 'the delivery does not say on whom it was closed', e)
    assert SEAT not in json.dumps(rec['lacks']) and not [x for x in names if x not in t and x in json.dumps(rec)], (n, 'a name of nobody is in the delivery record', rec.get('reopen_first'))
    # the ledger's standard, where the tree has it: its kind is a FACT of that tree, printed and not held by this row (the item carries the record and the closing)
    kind = standard(run, SEAT)
    return run, it, seen, 'the ledger\'s standard (a fact of this tree, not held by this row): %s' % ('not in this tree' if kind is None else kind)


@check
def vcured():
    run, re_, it, t, seen, asked = read('vcured')
    names = ['verify_S1_%s_%d' % (going(run)['S1'], k) for k in (1, 2)]
    no_round('vcured', run, re_, t)
    assert asked == [] and (seen['how'], seen['outcome'], seen['by']) == ('record', 'cured', names) and 'unseated' not in seen, ('a record of two seats of the run was not read', asked, seen)
    assert (it['state'], it['by']) == ('note', 'reopen') and it['closing']['by'] == names == seated(run, SEAT) and it['evidence']['record'] == 'verify', (it['state'], it.get('closing'))
    assert reopen.record_lack(run, it['verify']) is None, 'the voters of the control are no seats of the run'
    print('vcured     CONTROL: the record says cured by two seats of the run (%s): read, nobody asked, closed on that record' % ' '.join(names), flush=True)


@check
def gcured():
    run = base / 'gcured'
    ghosts = ['ghost_%s_%d' % (going(run)['S1'], k) for k in (0, 1)]
    run, it, seen, said = closed_on_own('gcured', 'cured', ghosts, 'the run has no task of those names (%s)' % ', '.join(ghosts))
    nobody(run, ghosts)
    print('gcured     the record says cured under two names nobody started (%s): no answer. The stage asks its own two seats (%s): cured; closed on those two, the record beside '
          '(unseated: %s), in no closing; %s' % (' '.join(ghosts), ' '.join(OWN), seen['unseated']['why'], said), flush=True)


@check
def gcuredstill():
    run, re_, it, t, seen, asked = read('gcuredstill')
    ghosts = ['ghost_%s_%d' % (going(run)['S1'], k) for k in (0, 1)]
    nobody(run, ghosts)
    assert [x['name'] for x in it['verify']['votes']] == ghosts and it['verify']['outcome'] == 'cured' and it['verify']['version'] == going(run)['S1'], it['verify']
    # (asserted before the round is read: a stage that closed the finding on the record fails here in words)
    assert asked == OWN and re_['trials'] and re_['ordered'] == [SEAT], ('the record of nobody closed the finding, or no round was ordered for a finding the stage\'s seats see', asked,
                                                                         re_['ordered'], re_.get('seen_cured'), (it['state'], it['by']), ' '.join(str(it.get('why')).split())[:300])
    assert re_['trials'][0]['kept'] is True and re_['seen_cured'] == [] and (seen['how'], seen['outcome'], seen['seen'], seen['saw']) == ('asked', 'still there', True, OWN), (re_['trials'][0].get('why'), seen)
    assert seen['unseated']['by'] == ghosts and seen['unseated']['outcome'] == 'cured' and 'reopen_first' not in told(run), seen.get('unseated')
    assert not [h for h in it['history'] if h.get('state') == 'note' and h.get('by') == 'reopen'], 'the record closed the finding before the round'
    credited(run, SEAT)                             # (the record is about the lock before the round: the stage asks its outside seats of the new one)
    print('gcuredstill the same record, and the stage\'s own seats see the finding (%s): a round is ordered and kept; the record closed nothing' % ' '.join(seen['saw']), flush=True)


@check
def gstill():
    run, re_, it, t, seen, asked = read('gstill')
    on = going(run)['S1']
    ghosts = ['ghost_%s_%d' % (on, k) for k in (0, 1)]
    nobody(run, ghosts)
    assert [x['name'] for x in it['verify']['votes']] == ghosts and it['verify']['outcome'] == 'still there' and it['verify']['version'] == on, it['verify']
    # NO ROUND BY IT, read first
    assert re_['trials'] == [] and re_['ordered'] == [] and round_tasks(t) == [], ('a record that names nobody of the run ordered a round', re_['ordered'], round_tasks(t), seen.get('how'))
    no_round('gstill', run, re_, t)
    assert asked == OWN and (seen['how'], seen['outcome'], seen['by'], seen['seen']) == ('asked', 'cured', OWN, False) and seen['unseated']['by'] == ghosts, (asked, seen)
    # the stage's seats say cured, and the item carries `still there` under that version name: two answers, nothing closed (errs to open)
    assert seen['beside'] == dict(record='verify', version=on, outcome='still there', says=['still there'], votes=[dict(session=g, answer='still there') for g in ghosts],
                                  why='the record of verify under this version name says still there, and of its own votes: still there'), seen.get('beside')
    assert (it['state'], it['by'], it['open_reason']['class']) == ('left', 'reopen', 'still') and 'closing' not in it and 'evidence' not in it and it.get('after') != 'cured', (it['state'], it['by'], it.get('open_reason'))
    assert 'the seats\' answer stands beside it and closes nothing' in it['why'] and all(x in it['why'] for x in OWN) and sorted(re_['not_seen']) == [SEAT] and re_['seen_cured'] == [], it['why']
    assert SEAT in json.dumps(told(run)['lacks']['closure']) and 'reopen_first' not in told(run) and last_line(run)[0] >= 1, sorted(told(run))
    standard(run, SEAT, never=CLOSINGS)
    print('gstill     the record says still there under two names nobody started: it orders no round. The stage\'s seats are asked (%s): cured; two answers under one version '
          'name close nothing: left (still): %s' % (' '.join(OWN), ' '.join(it['why'].split())[:300]), flush=True)


@check
def gblind():
    run = base / 'gblind'
    ghosts = ['ghost_%s_%d' % (going(run)['S1'], k) for k in (0, 1)]
    run, it, seen, said = closed_on_own('gblind', 'unverified', ghosts, 'the run has no task of those names (%s)' % ', '.join(ghosts))
    nobody(run, ghosts)
    print('gblind     the record says unverified under two names nobody started: it leaves nothing unasked. The stage asks its own two seats: cured; closed on those two; %s' % said, flush=True)


@check
def ghalf():
    run = base / 'ghalf'
    on = going(run)['S1']
    names = ['verify_S1_%s_1' % on, 'ghost_%s_1' % on]
    run, it, seen, said = closed_on_own('ghalf', 'cured', names, 'the run has no task of that name (%s)' % names[1])
    nobody(run, names[1:])
    assert reopen.seats_lack(run, names[:1]) is None, 'the first voter of this scene is no seat of the run'
    print('ghalf      one voter is a seat of the run (%s), the other name is nobody\'s (%s): no answer, and the seat\'s name is counted in nothing; the stage asks its own two: closed '
          'on those; %s' % (names[0], names[1], said), flush=True)


@check
def gtasks():
    run = base / 'gtasks'
    names, t = ['lock_' + elected(run), elected(run)], journal(run)
    prog, author = t.get(names[0]) or {}, t.get(names[1]) or {}
    form = ', '.join('no `%s`' % k for k in ('schema', 'answer') if not author.get(k))
    assert prog.get('kind') == 'cmd' and author.get('kind') not in (None, '', 'cmd') and form and all((rj(run / 'q' / 'done' / (x + '.json')) or {}).get('rc') == 0 for x in names), \
        ('the names of this scene are not a program\'s task and an author\'s session, both ended', {x: ((t.get(x) or {}).get('kind'), (t.get(x) or {}).get('schema')) for x in names})
    why = ('the run\'s records say of %s, %s: a program\'s task, a session with no form to answer by (%s): a seat is a session that judges by a form and made no version'
           % (names[0], names[1], form))
    run, it, seen, said = closed_on_own('gtasks', 'cured', names, why)
    print('gtasks     the names are tasks of the run that ended and judged nothing (%s, a program\'s task; %s, the session that made the version): no answer; the stage asks its own '
          'two: closed on those; %s' % (names[0], names[1], said), flush=True)


@check
def gfailed():
    run = base / 'gfailed'
    names, t = ['verify_S1_%s_%d' % (going(run)['S1'], k) for k in (1, 2)], journal(run)
    done = rj(run / 'q' / 'done' / (names[1] + '.json')) or {}
    assert all((t.get(x) or {}).get('kind') not in (None, '', 'cmd') and t[x].get('schema') and t[x].get('answer') for x in names) and done.get('rc') == 1 and not done.get('lost') \
        and reopen.seats_lack(run, names[:1]) is None, ('the voters of this scene are not two judges of whom the second failed', done)
    why = 'the run has no record that %s ended with an answer (`q/done/`: rc 1): a seat that never ended answered nothing' % names[1]
    run, it, seen, said = closed_on_own('gfailed', 'cured', names, why)
    print('gfailed    both voters were started as judges; the session of %s failed (rc 1): no answer; the stage asks its own two: closed on those; %s' % (names[1], said), flush=True)


def kept(n):
    """The round of a scene is kept whatever becomes of its finding afterwards: version 2 of the data is in use, the new locks go to the farm."""
    run = base / n
    ended(run, *got[n])
    re_, led, t, go = st(run, '5-reopen'), ledger(run), journal(run), going(run)
    assert [x['kept'] for x in re_['trials']] == [True] and farm(run) == {sid: v + 're1' for sid, v in go.items()}, (n, [x.get('why') for x in re_['trials']])
    assert rj(run / 'data/choice.json')['version'] == 2 and re_['data']['version'] == 2, (n, re_['data'])
    return run, re_, led, t


@check
def hcured():
    run, re_, led, t = kept('hcured')
    new = re_['shots']['S1']['name']
    ghosts, v = ['ghost_%s_%d' % (new, k) for k in (0, 1)], led[ITEM]['verify']
    nobody(run, ghosts)
    assert (v['version'], v['outcome'], [x['name'] for x in v['votes']]) == (new, 'cured', ghosts) and v['pin'] == rj(run / 's' / ('lock_' + new) / 'work/out/check/check.json')['blend_sha256'], v
    # NO CREDIT ON IT, read first: the stage asked its own outside seats
    c0 = led[ITEM].get('reopen_credit') or {}
    assert close_tasks(t) and c0.get('how') == 'seats' and not set(c0.get('by') or ()) & set(ghosts), ('the cure was credited on a record that names nobody of the run', close_tasks(t), c0.get('how'), c0.get('by'))
    it = credited(run, ITEM)                        # (credit `seats`: closing.by the stage's own outside sessions, each a judging seat of the run that ended)
    c = it['reopen_credit']
    assert c['unseated'] == dict(record='verify', outcome='cured', by=ghosts, votes=[dict(session=g, answer='cured') for g in ghosts], question=v['question'], pin=v['pin'],
                                 why='the run has no task of those names (%s)' % ', '.join(ghosts)), c.get('unseated')
    assert 'short' not in c and 'beside' not in c and not [g for g in ghosts if g in json.dumps(it['closing']) or g in json.dumps(it['evidence']) or g in json.dumps(told(run))], \
        ('a name of nobody is in the closing, its evidence or the delivery', it['closing'], it['evidence'])
    assert rj(run / 'reopen/restated.json')['result']['checks'] == 'checks_of'
    print('hcured     after the kept round %s carries "cured" about %s under two names nobody started: no credit on it. The stage asks its own outside seats (%s): cured; '
          'credited on those (credit seats), the record beside (reopen_credit.unseated), in no closing' % (ITEM, new, ' '.join(it['closing']['by'])), flush=True)


@check
def hstill():
    run, re_, led, t = kept('hstill')
    new = re_['shots']['S1']['name']
    ghosts, v = ['ghost_%s_%d' % (new, k) for k in (0, 1)], led[ITEM]['verify']
    nobody(run, ghosts)
    assert (v['version'], v['outcome'], [x['name'] for x in v['votes']]) == (new, 'still there', ghosts), v
    assert close_tasks(t) and (led[ITEM].get('reopen_credit') or {}).get('how') == 'seats', ('the record of nobody was read in place of the stage\'s outside seats', close_tasks(t), led[ITEM].get('reopen_credit'))
    it = uncredited(run, ITEM, 'cured', 'still')    # (the outside seats answer cured, and the item carries `still there` under the new lock's name: two answers, left)
    c = it['reopen_credit']
    assert c['by'] == close_tasks(t) and all(x['answer'] == 'cured' for x in c['seats']) and c['unseated']['by'] == ghosts and c['unseated']['outcome'] == 'still there', c
    assert c['beside'] == dict(record='verify', version=new, outcome='still there', says=['still there'], votes=[dict(session=g, answer='still there') for g in ghosts], pin=v['pin'],
                               why='the record of verify under this version name says still there, and of its own votes: still there'), c.get('beside')
    assert 'the seats\' answer stands beside it and closes nothing' in it['why'] and it['after'] == 'still' and not [h for h in it['history'] if h.get('by') == 'reopen' and h.get('state') in ('note', 'repair')], it['why']
    print('hstill     ... "still there" about %s under two names nobody started: the stage asks its own outside seats (%s): cured; two answers under one version name: left '
          '(still), the round stays kept' % (new, ' '.join(c['by'])), flush=True)


@check
def nvoted():
    run, re_, led, t = kept('nvoted')
    new, fix, it, rec = re_['shots']['S1']['name'], going(run)['S1'], led[PLAIN], told(run)
    names = ['verify_S1_%s_%d' % (fix, k) for k in (1, 2)]
    assert [x['name'] for x in it['verify']['votes']] == names and (it['verify']['version'], it['verify']['outcome']) == (fix, 'cured') and reopen.record_lack(run, it['verify']) is None, it['verify']
    # it keeps its state: seats of the run saw it cured on the version before the round
    assert it['by'] != 'reopen' and not [h for h in it.get('history') or [] if h.get('by') == 'reopen'] and it['restated']['version'] == new and it['restated']['verified'] is False, \
        ('the stage moved a note that seats of the run saw cured', it['state'], it['by'], ' '.join(str(it.get('why')).split())[:300])
    if other_package() is None:                     # (no other package acts on the ledger in this tree: the note is as its writer left it)
        assert (it['state'], it['by']) == ('note', 'verify') and 'was' not in it and 'open_reason' not in it, (it['state'], it['by'])
    e = rec.get('reopen_restated') or {}
    assert [x['id'] for x in e.get('items') or []] == [PLAIN] and e['told_by'] == 'reopen', ('the delivery does not name the note with both versions', e)
    row = e['items'][0]
    assert row['cure'] == dict(record='verify', kind='seats', version=fix, on=[fix], by=names) and (row['seen_on'], row['version'], row['by']) == (fix, new, 'verify'), row
    assert 'the cure was seen on %s by %s; nobody asked it of %s, the version that goes on' % (fix, ', '.join(names), new) in e['what'], e['what']
    assert PLAIN not in json.dumps(rec['lacks']), 'a note that keeps its state is told as a lack'
    credited(run, ITEM)
    print('nvoted     CONTROL: %s, a note that two seats of the run (%s) saw cured on %s, is not moved by the stage after the kept round (%s by %s at the scene\'s end); the '
          'delivery names it with both versions (reopen_restated)' % (PLAIN, ' '.join(names), fix, it['state'], it['by']), flush=True)


@check
def nghost():
    run, re_, led, t = kept('nghost')
    new, fix, it, rec = re_['shots']['S1']['name'], going(run)['S1'], led[PLAIN], told(run)
    ghosts = ['ghost_%s_%d' % (fix, k) for k in (0, 1)]
    nobody(run, ghosts)
    assert [x['name'] for x in it['verify']['votes']] == ghosts and (it['verify']['version'], it['verify']['outcome']) == (fix, 'cured'), it['verify']
    # NOBODY SAW IT CURED: it is left by the stage at the scene's end like every note nobody asked, and the delivery names it as a lack
    assert (it['state'], it['by']) == ('left', 'reopen'), ('a note whose answer `cured` names nobody of the run kept its state: nothing tells it', it['state'], it['by'], ' '.join(str(it.get('why')).split())[:300])
    assert it['open_reason'] == {'class': 'unverified', 'detail': it['why'], 'needs': []} and 'Nothing has asked it of %s since' % new in it['why'], it['open_reason']
    assert (it['was']['state'], it['was']['by']) == ('note', 'verify') and it['restated']['verified'] is False and (it['after'], it['after_version']) == ('unverified', new), (it.get('was'), it['restated'])
    assert 'closing' not in it and 'reopen' not in it and it['verify']['outcome'] == 'cured', 'the stage closed it, or wrote over the record'
    assert PLAIN in json.dumps(rec['lacks'].get('closure') or {}) and 'reopen_restated' not in rec and last_line(run)[0] >= 1, ('the delivery does not name it as a lack', sorted(rec['lacks']), rec.get('reopen_restated'))
    standard(run, PLAIN, never=CLOSINGS)
    credited(run, ITEM)
    print('nghost     %s, a note whose answer "cured" about %s names two sessions nobody started: nobody saw it cured. Left by reopen at the scene\'s end (unverified), what it was '
          'under `was`; the delivery names it as a lack, the last line counts %d' % (PLAIN, fix, last_line(run)[0]), flush=True)


for name, text in FAILED:
    print('FAILED %s\n%s' % (name, text), flush=True)
assert not FAILED, [name for name, _ in FAILED]
print('reopen_seats ok')
