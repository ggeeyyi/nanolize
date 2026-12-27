# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""One intake rule for the ledger of findings (config `intake`, off by default).

Every party of a scene that states a problem writes it somewhere: a reviewer in a checklist, the lock in its rules
and in its walk through the frames, a judge in the reason of a vote, the reader of the plan in a reading, the proof
in a row of its report. Without this module such a statement becomes an item of RUN/findings.json only when a later
party repeats it (the fix author's `DATA FIXED` line) or with `owner_rounds`; otherwise it is in a file nobody reads
again. With `intake: true` each of them gets exactly one of two outcomes, and never silence:

  an item        source, shot, text, and what makes it usable later:
                   question    what was asked (the checklist question, the rule's name, the element, the test's
                               title): the same question can be put to a later version
                   evidence    the records that state it, as paths inside the run
                   rank,       the source's own order (1 = its first, of `rank_of`); 0: a rule or a test, which
                   rank_of     has no order
                   raised_by   the sessions or tasks that said it
                   station     the stage and the minute of the scene at which it entered
                   about       names of the plan (a target's part, a channel, a package) its words use: two items
                               of two sources about one thing are seen together (RUN/reports/intake.json)
                   kind        problem | rule | not checked | test failed | size | pending | advice
                   cause       (where the source knows it) a short name of the suspected common cause: the task
                               that failed, the check that was not made. Statements of one source with one cause are
                               ONE item with their number (`count`), the first twelve as `examples`, and all of
                               them in a list beside the ledger (`symptoms`); items of several sources with one
                               cause are shown together (RUN/reports/intake.json `causes`)
                 and its state says what was done with it, never more:
                   note   it was in the text an author session was given (`handed`: which session, which file)
                   left   it stands. `open_reason` says why in one class of the closed list of checks/closing
                          (bounds, unverified, unexamined, still, ...) and in words. An item that entered and was
                          not acted on is left; an item that was handed on and that nobody verified on the delivered
                          version is left as unverified when the scene ends. Neither is ever counted as closed.
  dismissed      only with who dismissed it and on what evidence (`closing`: the question, the version it was asked
                 of, who answered, the margin of the answer). put() takes it; no source of this module uses it: a
                 judge whom the rule of a vote did not follow is an item that stands (`left`, class bounds), with
                 the rule and the margin of the vote (how many were asked, for, against, and how many more would
                 have turned it). Intake closes nothing but by a rule that is read again.

A finding of the composition check that names its things is one item whatever version of the shot measured it
(one(), placed(), go_on()): what each version measured is on the item; a verdict stays with the version it was
given on, and the item is open once more when the version that goes on has the finding again. A question about
such items says which assembly (the file's SHA-256) each was measured on, and an answer about another assembly of
the same name settles nothing and is kept as an answer about that assembly (asked(), answered(), which
closure.triage_begin and closure._settle call); an item of several rows gets a picture for each row (shown()).

A check that was asked for and was not made (its task failed, an input was not there, the machine lacked what it
needs) is such a statement too: not_made() makes the one item `not checked` of it, with what was not checked, why,
and what would be needed. It is never a pass and never silence, and what follows from it is counted on it.

Intake opens no work by itself: nothing here starts a session, asks a seat or changes what a stage hands to an
author. What is acted on stays with the bounds that exist (the review's ranked list, closure_sessions,
closure_rounds, qc_again, a reopen round); what is recorded is everything. Rules of the lock are followed on the
version that is delivered without a judge: true there, with the check's file as evidence, or still failing.

Everything goes through closure.add and closure.settle. With the key off only what another module calls here writes.
"""
import hashlib
import json
import re
import time
from pathlib import Path

import closure

BY = 'intake'
SIGNERS = ('rule', 'qcact', 'qcsort', 'closure', 'lock')  # the names the tree's own programs sign a settlement with in the ledger (`by`): a reader may
#                                                          take a settlement under one of them as that program's own word. No caller of put() is one of
#                                                          them, and this module (BY) dismisses nothing: put() refuses a dismissal under any of the six
CLASSES = ('bounds', 'upstream_not_offered', 'upstream_refused', 'unverified', 'worse', 'unexamined', 'still')
BECAUSE = ('environment', 'input', 'time', 'program')     # why a check was not made: the machine lacked something, a file it reads was not
#                                                          there, it ran into its limit, its own program failed
MOST = 12                                                  # statements of one cause that the item itself shows; all are in its list
IDS = 400                                                  # ids of standing items that a row of the delivery record lists
PLAN_KINDS = (('untold', 'What a viewer could not tell from the plan'), ('causes', 'Who or what causes what, and is it clear to a viewer'),
              ('unprepared', 'What arrives unprepared'), ('unpaid', 'What is set up and never paid off'),
              ('static', 'What stands still too long'), ('changes', 'The changes the reader would make first'))


def on(cfg):
    return (cfg or {}).get('intake') is True


def validate(cfg):
    if 'intake' in (cfg or {}) and type(cfg['intake']) is not bool:
        raise ValueError('intake must be true or false')


def _read(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None


def _rel(run, path):
    try:
        return str(Path(path).resolve().relative_to(Path(run).resolve()))
    except (ValueError, OSError):
        return str(path)


def _key(text):
    return re.sub(r'[^A-Za-z0-9_.-]+', '_', str(text)).strip('_')[:60] or 'x'


# ---------------------------------------------------------------- the names of the plan a statement uses
def names_of(run):
    """The names two statements can share: the parts the contract's targets name, the channels of the data, the
    packages of the set. {the word as a statement would write it: the name as the plan writes it}. A part is also
    known by what follows its package (LIFE_ballA: ballA). Names under four letters are left out: they are words."""
    run = Path(run)
    con, out = _read(run / 'hand' / 'contracts.json') or {}, {}

    def take(name, stem=True):
        name = str(name or '').strip()
        if len(name) >= 4:
            out.setdefault(name, name)
        tail = name.split('_', 1)[1] if stem and '_' in name else ''
        if len(tail) >= 4:
            out.setdefault(tail, name)
    for s in con.get('shots') or []:
        for t in (s.get('targets') or []) if isinstance(s, dict) else []:
            if isinstance(t, dict):
                take(t.get('part'))
    for c in ((con.get('data') or {}).get('channels') or []) if isinstance(con.get('data'), dict) else []:
        if isinstance(c, dict):
            take(c.get('name'), stem=False)
    for r in _read(run / 'hand' / 'regions.json') or []:
        if isinstance(r, dict) and str(r.get('id') or '').isupper():
            take(r.get('id'), stem=False)
    return out


def about(text, names):
    """The plan's names that a statement writes, as whole words in the plan's own spelling; sorted, at most eight.
    A mechanical reading: it proposes which statements may speak of one thing, and decides nothing."""
    words = set(re.findall(r'[A-Za-z][A-Za-z0-9_.]*', str(text)))
    return sorted({names[w] for w in words if w in names})[:8]


# ---------------------------------------------------------------- the one door
def put(run, source, shot, key, text, kind='problem', question=None, evidence=(), rank=None, rank_of=None, raised_by=(), version=None, frames=None,
        station=None, handed=None, left=None, dismissed=None, names=None, known=None, **more):
    """One stated problem becomes one record. Returns the item.

    handed: {'to': session, 'in': file}: it was in the text an author got: the item is a note.
    left: (class, words) or (class, words, {more of the reason}): nobody acts on it in this run: the item stands,
    with the reason (`open_reason`: class, detail, and what else is given: the margin of a vote, what is needed).
    dismissed: {'by': who, 'why': words, 'closing': {...}}: who took it for no fault, and on what evidence. No
    source of this module dismisses: a statement that a rule did not follow stands, with the rule and its margin.
    `who` is a seat by its name, or a rule by its words after "rule:"; several are a list. It is never a name one
    of the tree's own programs signs with (SIGNERS) and never this module's (BY): such a dismissal is refused
    (ValueError) before anything is written, whoever calls.
    Exactly one of the three. An item of this id that the ledger holds for this version already is left as it is:
    its life goes on where it is (a second start of a stage states nothing twice). known: {id: item}, the ledger as
    the caller read it for several calls."""
    if sum(1 for x in (handed, left, dismissed) if x) != 1:
        raise ValueError('a stated problem is handed on, left with a reason, or dismissed by somebody: exactly one')
    if left and left[0] not in CLASSES:
        raise ValueError('no such reason class: %r' % (left[0],))
    if dismissed:
        who = dismissed.get('by')
        own = sorted({str(x) for x in (who if isinstance(who, (list, tuple, set)) else [who])} & set(SIGNERS + (BY,)))
        if own:
            raise ValueError('a dismissal is signed by who took it for no fault (a seat, or a rule by its words after "rule:"): %s is a name a program '
                             'of the tree signs its own settlements with, and no caller of this door is that program' % ', '.join(own))
    fid = closure.ident(source, shot, key)
    if known is None:
        known = {x['id']: x for x in closure.load(run)['items']}
    old = known.get(fid)
    if old is not None and (version is None or old.get('version') == version):
        return old
    cause = more.get('cause')
    head = next((x for x in known.values() if cause and x.get('cause') == cause and x.get('source') == source and x['id'] != fid), None)
    if head is not None and old is None:                   # the same source about the same cause: counted on the item that names it
        return symptoms(run, head, [dict(shot=shot, key=key, text=text, evidence=[str(e) for e in evidence], version=version)], known=known)
    if cause:
        more['count'] = 1
    fields = dict(kind=kind, intake=True)
    for k, v in (('question', question), ('evidence', [str(e) for e in evidence] or None), ('rank', rank), ('rank_of', rank_of),
                 ('raised_by', [str(x) for x in raised_by] or None), ('station', station),
                 ('about', about(text, names) if names else None)):
        if v is not None:
            fields[k] = v
    fields.update({k: v for k, v in more.items() if v is not None})
    it = closure.add(run, source, shot, key, ' '.join(str(text).split())[:600], level='report', frames=frames, version=version, **fields)
    if it['state'] != 'open':                              # the scene has ended: the ledger left it at once, and says so
        return it
    if dismissed:
        it = closure.settle(run, fid, 'dismissed', dismissed['by'], dismissed['why'], closing=dismissed.get('closing'))
    elif handed:
        it = closure.settle(run, fid, 'note', BY, 'it was in the text %s was given (%s)' % (handed.get('to'), handed.get('in')), handed=handed)
    else:
        it = closure.settle(run, fid, 'left', BY, left[1], open_reason=dict(left[2] if len(left) > 2 else {}, **{'class': left[0], 'detail': left[1]}))
    known[fid] = it
    return it


def _list(run, head):
    import hashlib
    return Path(run) / 'intake' / ('%s-%s.jsonl' % (_key(head['id'])[:40], hashlib.sha1(head['id'].encode()).hexdigest()[:10]))


def symptoms(run, head, rows, known=None):
    """Statements that have the cause of an item the ledger holds (`head`): each is written to the item's list
    beside the ledger (RUN/intake/<item>.jsonl: its shot, its words, its evidence) and counted on the item; none
    becomes an item of its own. rows: [{'shot', 'key', 'text', 'evidence', 'version'}]. A statement that is in the
    list already is not counted twice. One write of the ledger for all rows. Returns the item."""
    path = _list(run, head)
    seen, first = set(), []
    try:
        for line in path.read_text().splitlines():
            r = json.loads(line)
            seen.add(r['id'])
            if len(first) < MOST:
                first.append(r)
    except (OSError, ValueError, KeyError):
        pass
    new = []
    for r in rows:
        rid = closure.ident(head['source'], r.get('shot'), r['key'])
        if rid not in seen and rid != head['id']:
            seen.add(rid)
            new.append(dict(id=rid, shot=r.get('shot'), text=' '.join(str(r.get('text')).split())[:600], evidence=list(r.get('evidence') or []),
                            version=r.get('version'), at=round(time.time(), 1)))
    if new:
        path.parent.mkdir(exist_ok=True)
        with open(path, 'a') as f:
            f.write(''.join(json.dumps(r) + '\n' for r in new))
    first = (first + new)[:MOST]
    shots = sorted({str(x) for x in [head.get('shot')] + list(head.get('shots') or []) + [r['shot'] for r in new] if x is not None})
    key = head['id'].split(':', 2)[2]
    if head.get('place') is not None:
        key = key.rsplit('@', 1)[0]
    it = closure.add(run, head['source'], head.get('shot'), key, head.get('text'), level=head.get('level', 'report'), frames=head.get('frames'),
                     version=head.get('version'), place=head.get('place'), count=1 + len(seen), shots=shots[:40] or None,
                     examples=[dict(id=r['id'], text=r['text'][:200], evidence=r['evidence'][:2]) for r in first], symptoms=_rel(run, path))
    if known is not None:
        known[it['id']] = it
    return it


def not_made(run, source, shot, check, why, needs, task=None, because=None, cause=None, covers=(), evidence=(), version=None, station=None,
             known=None, names=None, **more):
    """A check that was asked for was not made. One item of kind `not checked`: what was not checked (`question`:
    the check's name; `covers`: what it would have looked at, the first twelve and their number), why (`because`:
    one of BECAUSE, and the words), and what would be needed to make it (`needs`: [words]). It stands as
    unverified: a check that could not be made never counts as passed. task: the task that failed, when one did.
    cause: the name under which what follows from the missing check is counted on this item (put(..., cause=...)
    of the same source); by default the task, else the check. Returns the item."""
    if because is not None and because not in BECAUSE:
        raise ValueError('no such reason for a check that was not made: %r (one of %s)' % (because, ', '.join(BECAUSE)))
    needs = [str(n) for n in ([needs] if isinstance(needs, str) else needs or [])]
    covers = [str(c) for c in covers or []]
    cause = cause or ('task:%s' % task if task else 'check:%s:%s' % (source, _key(check)))
    return put(run, source, shot, 'not_made_' + _key(check), 'The check "%s" was not made: %s' % (check, why), kind='not checked', question=str(check),
               evidence=evidence, rank=0, raised_by=[task] if task else (), version=version, station=station, known=known, names=names,
               left=('unverified', '%s Needed: %s.' % (str(why).rstrip('.') + '.', '; '.join(needs) or 'not said')), needs=needs or None, task=task,
               because=because, cause=cause, covers=covers[:MOST] or None, covers_count=len(covers) or None, **more)


ORDER = ('still', 'worse', 'undelivered', 'upstream_refused', 'upstream_not_offered', 'bounds', 'other', 'unexamined', 'unverified')
THERE = ('still', 'worse', 'undelivered', 'upstream_refused', 'upstream_not_offered')     # reasons that speak of what is delivered
# (`undelivered` is a class of the closing standard, where a tree has it: a cure that was seen in a version that was not delivered)
MEASURED = ('test failed', 'rule')                         # kinds whose statement is a measurement, not a seat's words
TIERS = ('fails on what is delivered', 'a check not made', 'on what is delivered', 'said earlier and not asked again',
         'open: the settlement did not run', 'carried as settled: the settlement did not read it')      # (the last two: of a hold alone, of_hold())
HOLD = 'hold_state'                                        # on an entry of of_hold() that is not `left`: the state the hold says it is carried in


def tier(x, final=None):
    """Where an item that stands is shown in a row of the delivery record. 0: a rule or a test that fails on what
    is delivered (the rule read again in the delivered lock, the proof on the farm's frames). 1: a check that was
    not made. 2: the rest of what is about the delivered version: a finding of a check that the ledger's own
    process left open (what the row has always shown), and a statement made on the version of its shot that is
    delivered or put to it again. 3: a statement on an earlier version, or on the plan, that nobody asked again.
    final: {shot: the delivered version}. An order of display: every item is counted and listed, none is dropped.
    4, 5: of a hold alone (of_hold()): a finding that is open, and one that is carried as settled; no tier above is
    said of them, because nothing read them at this end."""
    if x.get(HOLD):
        return 4 if x[HOLD] == 'open' else 5
    cls = (x.get('open_reason') or {}).get('class')
    tag = (final or {}).get(x.get('shot')) if x.get('shot') is not None else None
    there = (cls in THERE or not x.get('intake')
             or (x.get('source') == 'proof' and x.get('phase') in ('farm', 'late')) or (tag is not None and tag in (x.get('version'), x.get('after_version'))))
    said_again = x.get('source') == 'proof' and x.get('after') == 'still' and bool(x.get('put_to'))
    # (an earlier phase's item that a later phase's same test answered "still": that phase states the failure as an item of
    # its own, on the frames it read, and that one is shown first; this one is shown with the rest about what is delivered)
    if there and x.get('kind') in MEASURED and not said_again:
        return 0
    if x.get('kind') == 'not checked' and not said_again:
        return 1
    return 2 if there else 3


def grouped(items, room=880, final=None, shown=None):
    """The items that stand, for one row of the delivery record, in the room its reason has: first how many stand
    under which reason, how many in each tier() and how many statements are counted on the items of one cause;
    then the items themselves in the order of tier(), inside a tier the findings of the checks before the
    statements intake took in, then by reason (those that still fail first), each with its reason while there is
    room; then how many more there are. Returns {'why', 'count', 'statements', 'reasons': {class: n}, 'tiers':
    {words: n}, 'causes': {cause: statements}, 'ids': the ids of the items in that order (the first IDS of them),
    'ids_more', 'one': {'items', 'measurements'} or None: how many of them are findings of the composition that
    stand for every measurement of their finding (one()), and how many measurements those are; the sentence says
    both numbers, 'unseen': {'items', 'no_picture'} or None: how many of them a seat took for no fault in a question
    that held no picture of some of their rows (answered(): `rows_unseen`), and how many of those had no picture of
    their own at all; the sentence says them in a line of its own, beginning "unexamined:"}. shown: pictures() of
    the run's ledger; where it counts closings, the sentence says the two kinds of closing before that line, each
    with its number."""
    cls = lambda x: (x.get('open_reason') or {}).get('class') or 'other'
    rank = lambda x: (tier(x, final), 1 if x.get('intake') else 0, ORDER.index(cls(x)) if cls(x) in ORDER else len(ORDER),
                      x.get('rank') if isinstance(x.get('rank'), int) else 99, x['id'])
    items = sorted(items, key=rank)
    reasons, causes, tiers = {}, {}, {}
    for x in items:
        reasons[cls(x)] = reasons.get(cls(x), 0) + 1
        tiers[TIERS[tier(x, final)]] = tiers.get(TIERS[tier(x, final)], 0) + 1
        if x.get('cause'):
            causes[x['cause']] = causes.get(x['cause'], 0) + int(x.get('count') or 1)
    head = '%d stand: %s' % (len(items), ', '.join('%s %d' % (c, reasons[c]) for c in ORDER + tuple(sorted(set(reasons) - set(ORDER))) if c in reasons))
    if len(tiers) > 1:
        head += '. %s' % ', '.join('%s %d' % (t, tiers[t]) for t in TIERS if t in tiers)
    many = sorted(((n, c) for c, n in causes.items() if n > 1), reverse=True)
    if many:
        head += '. Of one cause: %s' % ', '.join('%s (%d statements)' % (c, n) for n, c in many[:4])
    ones = [x for x in items if x.get(ONE)]
    if ones:                                               # an item of the composition stands for every measurement of its finding: both numbers are said
        head += '. %d of them are findings of the composition, measured %d times on the versions of their shots' % (len(ones), sum(len(x[ONE]) for x in ones))
        many = [x for x in ones if int(x.get('rows') or 1) > 1]
        if many:                                           # (a measurement states one row for each kind and pair; where it stated more, the item shows the largest)
            head += ' (%d of them hold %d rows of one measurement: the largest is shown, the text has all)' % (len(many), sum(int(x['rows']) for x in many))
    if reasons.get(ANOTHER):                               # judged, on another assembly of the name: not findings nobody dismissed
        head += ('. %d of them (%s) are no findings that nobody dismissed: a seat judged each (no fault, or the plan accounts for it) on another assembly of '
                 'its name, the name was assembled again with the same measurement, and the assembly that is there now was put to no seat' % (reasons[ANOTHER], ANOTHER))
    if shown and (shown.get('own') or shown.get('other_name')):      # (pictures(): of the whole ledger, the closed ones too; said beside the unexamined, never added)
        head += ('. Of the findings of the composition a seat closed: with a picture of their own in the question %d; on a picture the question held under '
                 "another finding's name %d" % (shown.get('own') or 0, shown.get('other_name') or 0))
    unseen = [x for x in items if x.get(UNSEEN) and cls(x) == 'unexamined']
    if unseen:                                             # in a seat's question, and no picture of them in it: said apart from what a seat looked at and left
        whole = [x for x in unseen if len(x[UNSEEN]) >= int(x.get('rows') or 1)]
        head += '. unexamined: ' + ' and '.join(w for w in (
            '%d items were in a question without a picture of their own' % len(whole) if whole else '',
            '%d items hold rows (%d) their question had no picture of' % (len(unseen) - len(whole), sum(len(x[UNSEEN]) for x in unseen if x not in whole))
            if len(unseen) > len(whole) else '') if w) + ' (a "no fault" of that seat is no answer about them, and nobody else was asked)'
    parts, used, said = [], len(head) + 60, 0
    for x in items:
        words = '%s (%s%s): %s' % (x['id'], cls(x), ', %d statements' % x['count'] if int(x.get('count') or 1) > 1 else '', str(x.get('why'))[:110])
        if used + len(words) + 2 > room:
            break
        parts.append(words)
        used += len(words) + 2
        said += 1
    rest = len(items) - said
    why = head + '. ' + '; '.join(parts) + ('; and %d more (findings.json)' % rest if rest else '')
    return dict(why=why, count=len(items), statements=sum(int(x.get('count') or 1) for x in items), reasons=reasons, tiers=tiers, causes=causes,
                ids=[x['id'] for x in items[:IDS]], ids_more=max(0, len(items) - IDS) or None,
                one=dict(items=len(ones), measurements=sum(len(x[ONE]) for x in ones)) if ones else None,
                unseen=dict(items=len(unseen), no_picture=len(whole)) if unseen else None)


def of_hold(run, rows):
    """The findings that a hold of the settlement handed on (where a tree has one: the settlement at the end of the
    scene did not run, and the summary names EVERY finding of the ledger, each a row {id, shot, frames, text, by,
    state, why}), as grouped() reads them, one entry for each row and none dropped. A row that is `left`: the item
    as the ledger has it, as in every other row of the delivery. A row that is open or carried as settled: the
    ledger's item with the hold's words about it (`why`), its state as its reason class, and the mark HOLD, by
    which tier() shows it after everything that is left. A row whose item the ledger does not have is counted as
    the hold handed it."""
    has = {x['id']: x for x in closure.load(run)['items']}
    return [has.get(r['id'], r) if r.get('state') == 'left' else
            {**has.get(r['id'], {}), **r, HOLD: str(r.get('state')), 'open_reason': {'class': str(r.get('state'))}} for r in rows]


def leave(run, fid, cls, words, **more):
    """An item of intake stands: with one class of the closed list and the words."""
    return closure.settle(run, fid, 'left', BY, words, open_reason={'class': cls, 'detail': words}, **more)


ASKED_WORDS = ('read', 'also_read', 'no_data')            # the plain words a closing may say of what was asked (closing.asked_of): never a name, never a digest


def cure(run, it, question, version, by, evidence, proof=None, author=None, pin=None, task=None, report=None, data=None, pins=None, words=None,
         after_version=None, **more):
    """The question of an item was put to a later version by a rule (a check that is made again, never a session's
    word), and it holds there: the item is a note that was cured, with the closing record that says who asked what
    of which version. proof: the SHA-256 of the saved file that was asked; pin: the SHA-256 of what was measured
    where that is not a saved file of a version (an assembly of several), kept as closing.asked_of.pin.
    report: where what was asked is no version at all but a report of this run (the verdict of the proof that was
    not there, and has come): the path of that report under the run, kept as closing.asked_of.report. `version` is
    then None (asked_of.version names a version of a shot, never a path) and `pin` the SHA-256 of the report's bytes
    as they were at the reading that cures.
    data: where what was asked is the chosen data of the run: the record under the run that names the choice, kept
    as closing.asked_of.data. `version` is then None and `pin` the digest of that pin, as the one place that makes
    it gives both (drivers/proofrun.py data_pin()).
    A closing is asked of ONE thing: `version` (a version of a shot; or a list of them, for what was asked of the
    locks of several shots), `report` or `data`, and `pin` is the digest of that one. Two of the three given is
    refused (ValueError) before anything is written, and so is a report or the data without its `pin`. None of the
    three is taken: such a closing names nothing a reader can hold, and is its caller's to explain in `words`.
    pins: with a list of versions, {version: the SHA-256 of its saved file, as a record of the run states it},
    each version once, kept as closing.asked_of.pins; closing.asked_of.pin is then the fingerprint of that map
    (lib.fingerprint), made here and nowhere else: a caller gives `pins` or `pin`, never both.
    words: what the closing says in plain words of what was asked, kept in closing.asked_of under these keys only
    (ASKED_WORDS): `read` (what was read of each version of a list), `also_read` (a file that was read beside what
    is named, and is not pinned), `no_data` (why the chosen data could not be named).
    after_version: what the item's `after_version` says where that is not `version`: the short name under which
    the caller keeps count of what it has asked (the proof's `data:<12 hex>` and `planned`).
    The item is intake's from here (`by`), as after leave(), whoever had settled it before: the rule that asked is
    named in the closing, and the settlement the item had is kept in its `history` by the ledger's door.
    task: the name of the task of this run whose report the rule read (the lock of a version, a phase of the
    proof). Given, the closing names that task after "rule:" (closing.by: a name the run's own records can be asked
    about, tasks/ and q/done/) and keeps the rule's own words in closing.rule_words. Not given, the closing is the
    rule's word alone: closing.by is what the caller passed, and there is no closing.rule_words.
    No closing of intake has a field `rule`: where a tree has that field it is the name of the program that raised
    a finding, written by the stage of a round that closes one, and a reader holds it against that name."""
    named = [k for k, v in (('version', version), ('report', report), ('data', data)) if v is not None]
    if len(named) > 1:
        raise ValueError('a closing is asked of one thing (a version of a shot or a list of them, a report of this run, or the chosen data), and its '
                         'pin is the digest of that one: %s are given' % ' and '.join(named))
    if named in (['report'], ['data']) and not (isinstance(pin, str) and pin):
        raise ValueError('a closing that is asked of %s names the digest of it (`pin`): none is given' % ('a report' if report is not None else 'the chosen data'))
    if pins is not None:
        if pin is not None or not isinstance(version, (list, tuple)) or sorted(str(k) for k in pins) != sorted(str(v) for v in version) \
                or not all(isinstance(h, str) and h for h in pins.values()):
            raise ValueError('`pins` names the saved file of each version of a list, each once, and the closing\'s pin is their fingerprint, made here: '
                             'no `pin` beside it, and no version without its file')
        import lib
        pins, pin = {str(k): h for k, h in pins.items()}, lib.fingerprint({str(k): h for k, h in pins.items()})
    if set(words or {}) - set(ASKED_WORDS):
        raise ValueError('a closing says in plain words only %s of what was asked: %s' % (', '.join(ASKED_WORDS), ', '.join(sorted(set(words) - set(ASKED_WORDS)))))
    who = dict(by=by) if not task else dict(by='rule:%s' % task, rule_words=str(by)[len('rule:'):] if str(by).startswith('rule:') else str(by))
    return closure.settle(run, it['id'], 'note', BY, it.get('why'), after='cured', after_version=version if after_version is None else after_version,
                          after_why=None,
                          open_reason=None,                # it does not stand any more: the reason it stood for is in its history
                          closing=dict(question=question, asked_of=dict(version=version, proof=proof, **({'pin': pin} if pin is not None else {}),
                                                                        **({'report': report} if report is not None else {}),
                                                                        **({'data': data} if data is not None else {}),
                                                                        **({'pins': pins} if pins is not None else {}),
                                                                        **{k: str(v) for k, v in (words or {}).items() if v is not None}),
                                       **who, author=author, answer='cured', evidence=evidence), **more)


# ---------------------------------------------------------------- one crossing, one item
ONE = 'measured_on'                                        # on an item of the source compose: {version: what was measured there}


def crossing(row):
    """The key of a composition finding that names its things (two parts that cross, come too near or lose contact,
    one part that was moved): its kind, the things as the measurement names them and the declared relation. No
    version is in it. None for a finding that names no thing (a gap in the measurement of one version): its key
    stays the version's."""
    pair = row.get('pair')
    if not pair or not row.get('kind'):
        return None
    return '%s:%s' % (_key(row['kind']), hashlib.sha256(json.dumps([[str(x) for x in pair], row.get('relation')]).encode()).hexdigest()[:16])


FILE = 'assembly'                                          # in such an entry, and on the item for the version it stands on: the SHA-256 of the file measured
OTHER_FILE = ' (another file)'                             # one(): the name of a version that is not what was measured under it before (another file, or the same file that says something else now)
SAID = 'said'                                              # answered(): in an `earlier` entry, what seats said of that assembly after the name was assembled again
ANOTHER = 'another_assembly'                               # the reason class of an item a seat judged on another assembly of its name and nobody was asked about again
UNSEEN = 'rows_unseen'                                     # answered(): on an item a seat took for no fault in a question that held no picture of these rows of it
OWN_PICTURE = 'closed on a picture of its own in the question (%s)'          # answered(): `closed_on`, where every row had one
OTHER_NAME = ("closed on a picture of its frames that the question held under another finding's name (%s; the same file, by its bytes); "
              'none was sent as its own')                 # answered(): `closed_on`, where the picture of some row was in the question only in that way
NO_REEL = 'closed on %s; the lock kept no reel; no row had a picture of its own'      # answered(): `closed_on`, on an item of several rows a seat closed in such a lock
SAYS = ('text', 'frames', 'amount', 'unit', 'rows')        # what a measurement says of a finding: a question keeps it for each finding (asked()), and an answer lands only where the item still says it (answered())
HASH_ALONE = 'the hash of the file alone: the question kept no record of what its measurement said'      # answered(): `compared_by`, on an item such a question's answer landed on
MEASURED_AGAIN = 'another measurement of this file'        # answered(): `of`, in the record of an answer to a question about what the same file said before it was measured again


def _facts(entry):
    return {k: v for k, v in entry.items() if k not in closure.OWN and k not in ('also', 'nth', 'same_as', 'earlier', FILE)}


def _assembly(run, tag, sid):
    """The SHA-256 of the file the composition check measured as this version of the shot, from the record
    compose.py keeps of each measurement (its path()); None where there is no such record or no file was measured.
    The record is written after the measurement's findings are published and is replaced when the name is measured
    again: no decision is taken on it (same_file()). It is what a caller without a hash of its own can show."""
    area = 'sets' if tag in ('integration', 'look', 'cams') else 'shots'
    return (_read(Path(run) / 'compose' / area / str(tag) / ('%s.json' % sid)) or {}).get('sha256')


def versions_of(it):
    """The versions that measured an item of one(), in the order of the measurements."""
    seen = it.get(ONE) or {}
    return sorted(seen, key=lambda v: (seen[v].get('nth') or 0, v))


def _size(row):
    """How large a row of a measurement is beside another row of the same kind about the same things: the amount it
    states, then the number of frames it covers."""
    try:
        amount = abs(float(row.get('amount')))
    except (TypeError, ValueError):
        amount = -1.0
    frames = 0
    for iv in row.get('intervals') or ([row['frames']] if row.get('frames') else []):
        try:
            frames += int(iv[-1]) - int(iv[0]) + 1
        except (TypeError, ValueError, IndexError):
            pass
    return amount, frames


def _together(group):
    """Several rows of ONE measurement that are of one kind and about the same things (a measurement states one row
    for each kind and pair today; a placement measured now and carried from an earlier merge are two). The item
    shows the largest of them (_size), says how many rows there are (`rows`), and its text, which is what a seat
    reads, carries every row with its frames; the others are kept whole beside it (`also`). A fold never shows the
    smaller fault for the larger."""
    if len(group) == 1:
        return dict(group[0])
    first = max(range(len(group)), key=lambda i: (_size(group[i]), -i))
    rest = [r for i, r in enumerate(group) if i != first]
    said = '; '.join('%s%s' % (r.get('text'), ' (%s)' % closure.span(r['frames']) if r.get('frames') else '') for r in rest)
    return dict(group[first], rows=len(group), also=[{k: r[k] for k in ('text', 'frames', 'intervals', 'amount', 'unit', 'measurement') if r.get(k) is not None} for r in rest],
                text='%s [%d rows of this measurement are about the same things; the others: %s]' % (group[first].get('text'), len(group), said))


def _plain(entry):
    return {k: v for k, v in (entry or {}).items() if k not in ('nth', 'same_as', 'earlier')}


def one(run, rows, measured=None):
    """The findings of one composition measurement (compose_report.publish), before they enter the ledger. Without
    the key they are returned as they came: one item for each version a finding was measured on. With it the same
    finding (crossing()) of the same shot is ONE item whatever version measured it: its id carries no version, and
    what each version measured is kept on it (`measured_on`: {version: the finding as measured there, `nth`: the
    place of that version in the order of the measurements, `assembly`: the SHA-256 of the file that was measured,
    which is `measured`, given by the measurement itself).

    Which version the item speaks of: while nobody has settled it, the one that measured it last (the ledger's own
    rule: the same id on another version is the finding found again). Once somebody has settled it (a note for an
    author, a seat's verdict), it stays on the version that was judged, with that verdict, and a later measurement
    of ANOTHER version is only recorded on it: a version that is measured and then not chosen takes no verdict
    away. When the version that goes on has it again, go_on() opens it once more on that version. A version that is
    read again after the item has gone on moves nothing.

    A settlement belongs to the FILE that was measured when it was given: the item carries that file's hash from
    the measurement on (`assembly`, on the item and in the entry of its version), so it is in the item's record
    when the verdict is written and is never read later from a record by name. When the version the item stands
    on is measured again and the file is another one, or no record says it is the same (no hash then, or none
    now), the name stands for another thing, and the item no longer stands on the name: it is open beside it
    (version `<name> (another file)`, OTHER_FILE) with what was measured now, what was settled is in its history,
    and what the earlier file measured is kept in the entry (`earlier`). So a verdict that was given is not carried
    to the new file, and the answer to a question that was put before this measurement does not land on it either:
    a question says which assembly each of its findings was measured on (asked()), and the ledger compares that
    hash before the version's name (closure._settle, answered()); the name alone would agree again as soon as the
    next question for the name has taken the item as measured now (placed()), as a finding nobody has seen. So it is when the same file is
    measured again and the measurement says something else (a measurement that was incomplete the first time):
    what was settled, and what was asked, was what the measurement said then. The same file read again with the
    same result changes nothing, also for an item that stands beside the name.

    Several rows of one measurement with one key are one item that shows the largest (_together())."""
    rows = list(rows)
    if not rows or not on(_read(Path(run) / 'config.json') or {}):
        return rows
    known = {x['id']: x for x in closure.load(run)['items']}
    groups = {}
    for r in rows:
        key = crossing(r) if r.get('version') is not None and r.get('shot') is not None else None
        if key is not None:
            groups.setdefault(closure.ident(r['source'], r['shot'], key), []).append({k: v for k, v in r.items() if k not in ('source', 'shot', 'key', 'version')})
    out, done = [], set()
    for r in rows:
        key = crossing(r) if r.get('version') is not None and r.get('shot') is not None else None
        if key is None:
            out.append(r)
            continue
        fid = closure.ident(r['source'], r['shot'], key)
        if fid in done:                                    # a later row of this measurement about the same thing: it is in the item's text and `also`
            continue
        done.add(fid)
        v, head = r['version'], dict(source=r['source'], shot=r['shot'], key=key)
        old = known.get(fid) or {}
        seen = dict(old.get(ONE) or {})
        was = seen.get(v) or {}
        entry = dict(_together(groups[fid]), nth=was.get('nth') or len(seen) + 1)
        if measured is not None:
            entry[FILE] = str(measured)
        # the very file that was measured under this name before, and it says the same: read again
        same = bool(entry.get(FILE)) and was.get(FILE) == entry[FILE] and _plain(was) == _plain(entry)
        if same and was.get('same_as'):
            entry['same_as'] = was['same_as']
        if was and _plain(was) != _plain(entry):           # the name was measured before and says something else now: what it said is kept
            entry['earlier'] = list(was.get('earlier') or []) + [{k: was[k] for k in (FILE, 'text', 'frames', 'amount', 'unit', 'measurement', 'rows') if was.get(k) is not None}]
        elif was.get('earlier'):
            entry['earlier'] = was['earlier']
        settled = bool(old) and old.get('state') != 'open'
        name, stands = old.get('version'), _stands(old)    # where the item is, and the name it stands on or beside
        on_other = stands in seen and stands != v
        seen[v] = entry
        if on_other and (settled or bool(was)):            # it was settled where it is, or this is an earlier version read again: only recorded
            if was == entry:
                continue
            at = seen[stands]
            out.append(dict(_facts(at), version=name, **head, **{ONE: seen, FILE: at.get(FILE)}))
            continue
        row, aside = dict(_facts(entry), version=v, **head, **{ONE: seen, FILE: entry.get(FILE)}), str(v) + OTHER_FILE
        if old and stands == v and not same:
            # The item stands on this name, and what is measured under the name now is another thing (another file, or nothing says it is the
            # same one, or the same file says something else). The ledger gives a verdict to the version that was asked about and opens an
            # item again when it is found on another version (closure._settle, closure.add), and this IS another version under an old name:
            # the item is told so. It is open beside the name, what was settled is in its history, and the answer to a question that was put
            # before this measurement does not land on it. The next question for the name takes it, with what is measured now (placed()).
            if settled and name == aside:                  # settled while it stood beside the name: the ledger must see another version
                out.append(row)
            out.append(dict(row, version=aside))
            continue
        out.append(dict(row, version=aside) if name == aside else row)      # the same thing read again: it stays where it is
    return out


def _stands(it):
    """The version name an item of one() stands on, or beside (`<name> (another file)`): the key of its measurement."""
    name = (it or {}).get('version')
    return name[:-len(OTHER_FILE)] if isinstance(name, str) and name.endswith(OTHER_FILE) else name


def _judged(it):
    """The file a settlement of this item was given on: the `pin` of the closing where the seat's own record names
    one, else the file that was measured as the version the item stands on (written with that measurement, before
    the verdict, and never replaced under it: one()). None: no record says which file it was."""
    pin = ((it.get('closing') or {}).get('asked_of') or {}).get('pin')
    return pin if pin is not None else ((it.get(ONE) or {}).get(_stands(it)) or {}).get(FILE)


def _extent(entry):
    return [(entry or {}).get(k) for k in ('amount', 'unit', 'frames', 'intervals', 'rows')]


def same_file(it, v):
    """Was version v measured on the very file the item's verdict was given on, with the same result? Only where
    both hashes are on the item and are equal in full, and the measurement of v states the finding as large and in
    the same frames as the measurement of the judged version did. No record of either file is not the same file."""
    seen = it.get(ONE) or {}
    judged, new = _judged(it), (seen.get(v) or {}).get(FILE)
    return bool(judged) and bool(new) and str(judged) == str(new) and _extent(seen.get(_stands(it))) == _extent(seen.get(v))


def placed(run, it, versions):
    """An item of one() that nobody has settled speaks of the version that measured it last; the candidates of a
    shot are measured one after the other, so that may be one that lost. Where the ledger is read for the versions
    in play (the elected candidate, what is delivered) and one of them measured the finding too, the item is put on
    that version with what was measured there: an open item in the ledger itself (a seat's verdict on the pictures
    of that version is then a verdict on this item), any other only as it is read. Nothing is lost by it: every
    measurement stays in `measured_on`.

    An item a seat took for no fault (dismissed, explained) is never read as that verdict beside the measurement of
    another file: where the version in play was not measured on the file that was judged (same_file()), it is read
    as what it is there, a finding nobody has judged (state open, `judged_on`: the version of the verdict). The
    ledger itself is brought to that state by go_on(); this is what a reader sees when go_on() was not made."""
    seen = it.get(ONE) or {}
    v = next((v for v in versions if v in seen), None)
    if v is None or it.get('version') in versions:
        return it
    facts = dict(_facts(seen[v]), **{FILE: seen[v].get(FILE)})
    if it.get('state') == 'open' and it.get('shot') is not None:
        try:
            source, _, key = it['id'].split(':', 2)
            return closure.add(run, source, it['shot'], key, version=v, **dict(facts, **{ONE: seen}))
        except Exception:                                  # a ledger that cannot be written: the item is read for the version, as below
            pass
    if it.get('state') in ('dismissed', 'explained') and not same_file(it, v):
        return dict(it, version=v, state='open', by=None, why=None, judged_on=it.get('version'), **facts)
    return dict(it, version=v, **facts)


def _to_go_on(items, tags):
    """(item, the version that goes on, does the verdict stand for it) for every item of one() that stands on another
    version of its shot than those that go on (tags), and that one of them measured too."""
    for it in items:
        seen, mine = it.get(ONE) or {}, tags.get(it.get('shot')) or ()
        v = next((v for v in mine if v in seen), None)
        if v is None or _stands(it) in mine or it.get('shot') is None or _stands(it) not in seen:
            continue
        yield it, v, it.get('state') in ('dismissed', 'explained') and same_file(it, v)


def pending(run, tags):
    """The ids go_on() would open again, read and not written: what the delivery names when go_on() could not be made."""
    return [it['id'] for it, v, stands in _to_go_on(closure.load(run)['items'], tags) if not stands]


def go_on(run, tags):
    """The versions that go on are known (tags: {shot: [the names the composition check measured them under]}): an
    item of one() that stands on another version of its shot, and that one of these versions measured too, is found
    again on the version that goes on: it is open once more there, with what was measured there, and what had been
    settled before is in its history (the ledger's own rule, for every such item in one writing). A verdict given
    on another version is history and no answer for this one: the item is asked again. One exception, by content:
    a seat judged it (dismissed, explained) and the file measured as the version that goes on is the very file that
    was judged (same_file(): the hash the item carries from the measurement the verdict was given on, or the `pin`
    of the closing, equal in full to the hash of the measurement of the version that goes on, and the finding as
    large and in the same frames there; a file of which no hash is on the item is not the same file): the verdict
    stands, and the measurement says of which version it is the same file (`same_as`). An item that the version that goes on did not measure stays where it is, in the state
    it has. Returns the ids opened again."""
    rows, opened = [], []
    for it, v, stands in _to_go_on(closure.load(run)['items'], tags):
        seen = it[ONE]
        source, _, key = it['id'].split(':', 2)
        if stands:
            if seen[v].get('same_as') != _stands(it):
                seen = dict(seen, **{v: dict(seen[v], same_as=_stands(it))})
                at = seen[_stands(it)]
                rows.append(dict(_facts(at), source=source, shot=it['shot'], key=key, version=it['version'], **{ONE: seen, FILE: at.get(FILE)}))
            continue
        rows.append(dict(_facts(seen[v]), source=source, shot=it['shot'], key=key, version=v, **{ONE: seen, FILE: seen[v].get(FILE)}))
        opened.append(it['id'])
    closure.add_many(run, rows)
    return opened


# ---------------------------------------------------------------- a question about these items, and its answer (closure.triage_begin, closure._settle)
def _rows(it):
    """The rows an item of one() holds on the version it is read for: the one it shows, and the others of the same
    measurement, which are kept in that version's entry (_together(): `also`)."""
    entry = (it.get(ONE) or {}).get(_stands(it)) or {}
    return [it] + [r for r in entry.get('also') or [] if isinstance(r, dict)]


def shown(todo, lock_out):
    """closure.evidence_of, before the pictures of a question are chosen: an item that holds several rows of one
    measurement gets, for every row, the picture that row would get as an item of its own (the frame of the lock's
    reel nearest to the row's frames, closure.reel_picture), and its text says which picture is of which row. Without
    this the seat is asked to judge every row and is shown the place of one. Only the copy that goes to the seat is
    changed, never the ledger."""
    out = []
    for it in todo:
        more, said = [], []
        if len(_rows(it)) > 1 and lock_out is not None:
            main = closure.reel_picture(lock_out, it.get('frames'))
            have = {str(main[0])} if main else set()
            for r in _rows(it)[1:]:
                near = closure.reel_picture(lock_out, r.get('frames'))
                if near and str(near[0]) not in have:
                    have.add(str(near[0]))
                    more.append(str(near[0]))
                    said.append('frame %d of the shot for the row in %s' % (near[1], closure.span(r['frames'])))
            if more and main:
                said.append('last, frame %d of the shot for the row named first' % main[1])
        out.append(dict(it, pictures=[p for p in it.get('pictures') or [] if isinstance(p, str)] + more,
                        text='%s [its pictures of the single rows, in this order: %s]' % (it.get('text'), '; '.join(said))) if more else it)
    return out


def _reel(lock_out):
    """The frames of the reel a lock kept of its shot (a long take); [] where it kept none."""
    return [f for f in (_read(Path(lock_out) / 'check' / 'reel.json') or {}).get('frames') or [] if type(f) is int] if lock_out is not None else []


def _digest(path, known):
    """The SHA-256 of a picture's bytes, read once for a question (known: {path: digest}); None where it cannot be read."""
    path = str(path)
    if path not in known:
        try:
            known[path] = hashlib.sha256(Path(path).read_bytes()).hexdigest()
        except OSError:
            known[path] = None
    return known[path]


HELD_AS = "\nA picture of this finding's frames is in this question as %s."      # held_as(): in the finding's text, in place of "could not be sent"
_seen = {}                                                 # held_as(): {(path, size, time of the last change): SHA-256}, so that a question reads each picture once


def _bytes(path):
    """The SHA-256 of a file's bytes, read again only when the file changed; None where it cannot be read."""
    try:
        st = Path(path).stat()
        key = (str(path), st.st_size, st.st_mtime_ns)
        if key not in _seen:
            if len(_seen) > 4096:
                _seen.clear()
            _seen[key] = hashlib.sha256(Path(path).read_bytes()).hexdigest()
        return _seen[key]
    except OSError:
        return None


def held_as(files, pics, own, lost):
    """closure.evidence_of, for a finding of one() of which `lost` pictures were not sent with the question (its
    limit of pictures was reached): which of them the question HOLDS all the same, as a picture with the same bytes
    (the SHA-256 of both files; never a name or a place): the picture of another finding or, where two frames are
    one picture, one of its own. files: the finding's pictures; pics: [(file, name)] the question holds so far; own:
    the names of this finding's own among them. Returns (the sentence that names those pictures for the finding's
    text, '' where there is none; how many of its pictures the question does not hold at all: for those the
    reference's sentence stays). It names what asked() records: a row that reads "could not be sent" is a row the
    question's record calls unseen."""
    sent = [str(p) for p, name in pics if name in own]
    held = [(_bytes(p), name) for p, name in pics]
    names = []
    for p in files:
        if str(Path(p)) in sent:                           # (this one was sent as the finding's own)
            sent.remove(str(Path(p)))
            continue
        d = _bytes(p)
        same = [n for h, n in held if d is not None and h == d]
        if same and lost > 0:
            lost -= 1
            name = next((n for n in same if n in own), same[0])
            if name not in names:
                names.append(name)
    return (HELD_AS % ', '.join(names) if names else ''), lost


def asked(todo, pics=(), lock_out=None):
    """What a question records about its findings beside their version names, when it is put (pics: the pictures it
    holds, as closure.evidence_of chose and named them for the findings in this order):
      files   {id: the SHA-256 of the file each item of one() is measured on now}: the ASSEMBLY the seat is asked
              about. A name can be assembled again while the question is unanswered; the name is then the same and the
              file is not (two assemblies of the same inputs never have the same bytes).
      measured {id: what the measurement says of the finding as the question shows it (SAYS: its text, frames,
              amount, unit and number of rows)}: the same file can be measured again while the question is unanswered
              and say something else (one()); the hash is then the same and the finding is not.
    and, for an item of one() where the lock kept a reel, how the question stands to the picture of each of its rows
    (the reel's frame nearest to the row's frames, the picture the row would get as an item of its own). A picture
    is HELD by the question when a file with the same BYTES is among its pictures (the SHA-256 of both files, read
    here; never the name or the place of a file: a file of the same name with other bytes is not held, the same
    bytes under another name are):
      unseen  {id: [the frames of every row whose picture the question does not hold]}: the limit of pictures was
              reached (the rows of another item can take all of them) or the reel's file is gone. Nobody saw
              those rows; an item of ONE row is in it when the question holds no picture of it at all.
      other_name {id: [the names of the pictures]}: every row's picture is held, and that of some row only as the
              picture of ANOTHER finding (the limit was reached, and another finding of the same frames had got the
              very file): the seat held the picture, under a name that is not this finding's.
      own     {id: [the names of its pictures]}: every row's picture is held under the finding's own name.
    Where the lock kept no reel (a short take) the pictures of the shot are its strip and its middle frame for every
    finding, a row of several as an item of its own, with the key and without: nothing is unseen there, and
      no_reel {id: the pictures of the shot the question holds, in words} says of each item of several rows that
              it is judged that way, so that its closing says so (answered())."""
    files, said, unseen, lent, mine, whole, known, held = {}, {}, {}, {}, {}, {}, {}, {}
    for p, name in pics or ():
        held.setdefault(_digest(p, known), []).append(str(name))
    held.pop(None, None)                                   # (a picture that cannot be read holds nothing)
    place = [str(name) for _, name in pics or ()].index    # (the names of an item's pictures are said in the order the question holds them)
    shot = ' and '.join(w for w, n in (('the strip', 'SHOT.png'), ('the middle frame', 'MID.jpg')) if n in [name for _, name in pics or ()])
    reel = _reel(lock_out)
    for n, it in enumerate(todo, 1):
        if not it.get(ONE):
            continue
        files[it['id']] = it.get(FILE)
        said[it['id']] = {k: it.get(k) for k in SAYS}
        if reel:                                           # (an item of one row too: where another item's rows took every picture, nobody saw it)
            its = re.compile(r'F%d[a-z]?\.' % n)           # its own pictures, as closure.evidence_of names them: F<n>.jpg, F<n>a.jpg, ...
            miss, other, own = [], [], []
            for r in _rows(it):
                if not r.get('frames'):
                    continue
                near = closure.reel_picture(lock_out, r['frames'])
                names = held.get(_digest(near[0], known)) if near else None
                if not names:
                    miss.append(r['frames'])
                    continue
                as_own = [x for x in names if its.match(x)]
                (own if as_own else other).append((as_own or names)[0])
            if miss:
                unseen[it['id']] = miss
            elif other:
                lent[it['id']] = sorted(set(other), key=place)
            elif own:
                mine[it['id']] = sorted(set(own), key=place)
        elif shot and len(_rows(it)) > 1:
            whole[it['id']] = shot
    return dict(files=files, measured=said, **{k: v for k, v in (('unseen', unseen), ('other_name', lent), ('own', mine), ('no_reel', whole)) if v})


def _same(a, b):
    """Do two records of what a measurement said say the same? As Python compares them, or as both read once they
    are written the way the ledger writes them (JSON): a tuple and a list of the same things are the same
    statement, and so is a number that is no number on both sides (NaN is not equal to itself). What cannot be
    written that way is not the same."""
    if a == b:
        return True
    try:
        return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    except (TypeError, ValueError):
        return False


def answered(it, fid, question, new):
    """closure._settle, inside the ledger's lock: the answer `new` (state, by, why and what goes with them) to a
    question that says which assembly each of its findings was measured on when it was put (asked()).

    False: the answer is about ANOTHER ASSEMBLY of the name than the one the item is measured on now (the name was
    assembled again since the question was put), or no record says which assembly was asked about. The seat was
    shown pictures of that assembly: its answer is kept as an answer about it (`said`, with both hashes, in the
    entry of that assembly under measured_on.<name>.earlier; on the item, `said_of_another_assembly`, where there is
    no such entry) and it settles nothing of this one. What is known is only that the file is another one, not that
    the scene differs: the record says so (`of`: "another assembly of this name"; where the question kept no hash,
    that it kept none). A seat that gave no answer has said nothing.

    False as well: the file is the one that was asked about, and the item does not say any more what the question
    showed (`measured`: the same file was measured again and its measurement says something else: another depth,
    other frames, other rows). The seat judged what it was shown, and that is not this finding as it stands. Its
    answer is kept in the same way, as said of `another measurement of this file`, with what the question showed
    (`asked`) and what the item says now (`now`), and it settles nothing. A question that kept no record of what
    its measurement said (one put by a tree before this record) is compared by the hash alone, and the item an
    answer of a seat lands on says so (`compared_by`: HASH_ALONE).

    True: the answer lands. Two things are said first. Where the question held no picture of some rows of the item,
    or of an item of one row no picture of its own (`unseen`: the lock kept a reel, and the question's pictures were
    used up or the file is gone), a seat's "no fault" closes nothing: the seat was not shown what it would be
    closing. The item is left by that seat as unexamined and says which rows no picture showed (`rows_unseen`); the
    delivery's row counts such items in a line of their own (grouped()). Where the lock kept no reel (`no_reel`)
    there is no picture of a single row at all: the rows of an item of several were judged as the reference judges
    every finding of such a lock, on the pictures of the whole shot, and a closing says so in words (`closed_on`:
    NO_REEL), so that a reader can count the closings of that kind apart. A closing in a lock WITH a reel says
    which pictures the question held of the item: its own (`own`; OWN_PICTURE), or the very file under another
    finding's name (`other_name`; OTHER_NAME: the seat held the picture, and the finding's text names it,
    held_as()). pictures() counts the kinds."""
    files = question.get('files') or {}
    if fid in files:
        was, now = files[fid], it.get(FILE)
        showed, says = (question.get('measured') or {}).get(fid), {k: it.get(k) for k in SAYS}
        again = bool(was) and now == was and isinstance(showed, dict) and not _same(showed, says)      # the very file, and it says something else now
        if not was or now != was or again:
            if new.get('by') != 'closure':
                said = dict({k: new[k] for k in ('state', 'by', 'why', 'note') if new.get(k) is not None},
                            of='another assembly of this name' if was else 'an assembly of this name of which the question kept no hash', against=now, **{FILE: was})
                if again:
                    said.update(of=MEASURED_AGAIN, asked=showed, now=says)
                entry = (it.get(ONE) or {}).get(_stands(it)) or {}
                home = next((e for e in entry.get('earlier') or [] if was and e.get(FILE) == was
                             and (not again or all(e.get(k) == showed.get(k) for k in SAYS))), None)
                kept = home.setdefault(SAID, []) if home is not None else it.setdefault('said_of_another_assembly', [])
                if said not in kept:
                    kept.append(said)
            return False
        if not isinstance(showed, dict) and new.get('by') != 'closure':
            new['compared_by'] = HASH_ALONE                # (a question put before the record `measured` existed)
    rows = (question.get('unseen') or {}).get(fid)
    if rows and new.get('state') == 'dismissed':
        where = ', '.join(closure.span(f) if f else 'no frames named' for f in rows)
        words = ('%s took it for no fault (%s), and its question held %s' % (new.get('by'), ' '.join(str(new.get('why') or '').split())[:200], (
            'no picture of %d of the %d rows of this measurement (%s): those rows are not judged by that answer' % (len(rows), len(_rows(it)), where)
            if len(_rows(it)) > 1 else 'no picture of its own of this finding (%s): it is not judged by that answer' % where)))
        new.update(state='left', why=words, open_reason={'class': 'unexamined', 'detail': words}, **{UNSEEN: rows})
    whole = (question.get('no_reel') or {}).get(fid)
    if whole and new.get('state') in ('dismissed', 'explained'):
        new['closed_on'] = NO_REEL % whole
    lent, mine = (question.get('other_name') or {}).get(fid), (question.get('own') or {}).get(fid)
    if (lent or mine) and new.get('state') in ('dismissed', 'explained'):
        new['closed_on'] = OTHER_NAME % ', '.join(lent) if lent else OWN_PICTURE % ', '.join(mine)
    return True


def pictures(items):
    """How the findings of the composition that a seat's question took stand to the pictures of that question, in
    three numbers that are never added together: {'own': closed (no fault, or the plan accounts for it) with a
    picture of their own, 'other_name': closed on a picture the question held under another finding's name,
    'unexamined': left, because the question held no picture of them (or of some of their rows)}."""
    out = dict(own=0, other_name=0, unexamined=0)
    for x in items:
        if not x.get(ONE):
            continue
        on = str(x.get('closed_on') or '')
        if x.get('state') in ('dismissed', 'explained') and on.startswith(OWN_PICTURE.partition('%s')[0]):
            out['own'] += 1
        elif x.get('state') in ('dismissed', 'explained') and on.startswith(OTHER_NAME.partition('%s')[0]):
            out['other_name'] += 1
        elif x.get('state') == 'left' and x.get(UNSEEN) and (x.get('open_reason') or {}).get('class') == 'unexamined':
            out['unexamined'] += 1
    return out


# ---------------------------------------------------------------- the sources, each from its own record
def plan_rows(run):
    """What the readers of the plan said that a film should change: [(key, kind, words, reader, rank, of)]."""
    plan = Path(run) / 'plan'
    state = _read(plan / 'state.json') or {}
    for r in state.get('readers') or []:
        a = _read(plan / 'answers' / (str(r.get('name')) + '.json'))
        if not isinstance(a, dict):
            continue
        for kind, _ in PLAN_KINDS:
            rows = [x for x in (a.get(kind) or []) if isinstance(x, dict)]
            if kind == 'causes':
                rows = [x for x in rows if str(x.get('clear', '')).strip().lower() not in ('yes', 'true', 'clear')]
            for i, x in enumerate(rows, 1):
                words = {'untold': lambda: '%s (%s): %s' % (x.get('shot'), x.get('kind'), x.get('what')),
                         'causes': lambda: '%s (%s): %s. Clear to a viewer: %s' % (x.get('event'), x.get('shot'), x.get('cause'), x.get('clear')),
                         'unprepared': lambda: '%s: %s' % (x.get('shot'), x.get('what')),
                         'unpaid': lambda: '%s: %s' % (x.get('shot'), x.get('what')),
                         'static': lambda: '%s: %s' % (x.get('shots'), x.get('why')),
                         'changes': lambda: '%s (%s)' % (x.get('what'), x.get('why'))}[kind]()
                yield '%s_%s%d' % (r.get('model'), kind, i), kind, words, r.get('name'), i, len(rows)


def plan_stages(run):
    """(the stages whose sessions were handed a reading, the stages that began before one was in), from the review's
    own record of which version each stage got."""
    stages = (_read(Path(run) / 'plan' / 'state.json') or {}).get('stages') or {}
    got = sorted(s for s, d in stages.items() if isinstance(d, dict) and d.get('readings'))
    return got, sorted(s for s, d in stages.items() if isinstance(d, dict) and not d.get('readings'))


def election_rows(c, questions, preferred):
    """What the review of an elected version states, as the review's text has it: failed rules, each checklist's
    listed problems in its order, its questions answered no, its call of the middle frame, and the judges who
    preferred the other version. [(source, key, kind, words, question, raised_by, rank, of)]."""
    win = c['name']
    for name in c.get('rules_failed') or []:
        yield 'rule', _key(name), 'rule', 'The rule %s of the lock does not hold' % name, str(name), ['lock_' + win], 0, None
    for field, prefix in (('checklist', 'ck_'), ('checklist_claude', 'ckf_')):
        a = c.get(field) if isinstance(c.get(field), dict) else {}
        issues = [x for x in (a.get('issues') if isinstance(a.get('issues'), list) else []) if isinstance(x, dict)]
        for i, x in enumerate(issues):
            more = x.get('fix') or x.get('outcome')
            yield ('election', prefix + str(i), 'problem', '%s%s' % (x.get('issue', ''), ' Suggested change: %s' % more if more else ''),
                   str(x.get('issue', ''))[:300], [prefix + win], i + 1, len(issues))
        for q in questions:
            if a.get(q) == 'no':
                yield ('election', prefix + q, 'problem', 'The reviewer answered no to %s%s' % (q, '. In the reviewer\'s words: %s' % a['why'] if a.get('why') else ''),
                       q, [prefix + win], None, None)
        if a.get('photo_or_render') == 'render':
            yield ('election', prefix + 'render', 'problem', 'The reviewer called the middle frame a render. %s' % (a.get('why') or ''),
                   'photo_or_render', [prefix + win], None, None)
    for it in preferred:
        ans = it.get('answer') or {}
        yield ('election', _key(it.get('judge')), 'problem', 'A judge preferred the other version (%s): %s' % (it.get('view'), ans.get('reason')),
               'which version is better', [it.get('judge')], None, None)


def parts_of(run, sid):
    """The parts the contract's targets name in one shot: the names the lock's walk chose its objects by."""
    con = _read(Path(run) / 'hand' / 'contracts.json') or {}
    return sorted({str(t['part']) for s in con.get('shots') or [] if isinstance(s, dict) and str(s.get('id')) == str(sid)
                   for t in s.get('targets') or [] if isinstance(t, dict) and t.get('part')})


def walk_rows(found, more=0, parts=()):
    """The places the lock's walk through every frame names (kit/reel.odd_steps), one row per part and kind of
    place. The walk lists the objects whose names begin with a part the contract names (kit/reel.walk): the objects
    of one part that pop at one frame are one place of that part, not one each. An object of no part is a row of
    its own. [(key, words, [first frame, last frame], places, the objects)], the row with the most places first."""
    groups = {}
    for r in found or []:
        if isinstance(r, dict) and r.get('frame') is not None:
            thing = str(r.get('thing'))
            part = max((str(p) for p in parts if thing.upper().startswith(str(p).upper())), key=len, default=thing)
            g = groups.setdefault((part, str(r.get('what'))), (set(), set()))
            g[0].add(int(r['frame']))
            g[1].add(thing)
    for (part, what), (frames, things) in sorted(groups.items(), key=lambda kv: (-len(kv[1][0]), -len(kv[1][1]), kv[0])):
        fr, th = sorted(frames), sorted(things)
        yield ('%s_%s' % (_key(part), _key(what)),
               'The walk of the lock through every frame names %d place(s) where %s shows a %s (frames %s%s)%s%s' % (
                   len(fr), part, what, ', '.join(str(f) for f in fr[:8]), ', ...' if len(fr) > 8 else '',
                   ': %d objects of it (%s%s)' % (len(th), ', '.join(th[:4]), ', ...' if len(th) > 4 else '') if th != [part] else '',
                   '; the walk kept %d more places of the shot that it did not list' % more if more else ''),
               [min(fr), max(fr)], len(fr), th)


def dissent_rows(look, tag):
    """The judges of a close look whom the rule of the vote did not follow: an element nobody raised (level none)
    that one or more judges rejected. [(key, words, closing)] per element and family."""
    for k, r in sorted((look.get('close') or {}).items()):
        votes = r.get('votes') or {}
        if r.get('level') != 'none' or r.get('status') != 'examined':
            continue
        answered, fails = sum(v.get('answered', 0) for v in votes.values()), sum(v.get('fail', 0) for v in votes.values())
        if not fails:
            continue
        most = max([i.get('fail', 0) for i in (r.get('items') or {}).values()] or [0])
        need = [v.get('answered', 0) // 2 + 1 - v.get('fail', 0) for v in votes.values() if v.get('answered')]
        flip = max(1, min(need + [2 - most]))
        for fam, v in sorted(votes.items()):
            if not v.get('fail'):
                continue
            yield ('%s_%s_%s' % (_key(tag), _key(k), _key(fam)),
                   '%s: %d of %d judges of %s rejected it: %s' % (r.get('what'), v['fail'], v.get('answered', 0), fam,
                                                                 ' / '.join(v.get('reasons') or []) or 'no reason written'),
                   dict(question=str(r.get('what')), asked_of=dict(version=tag, frames=[r['frame'], r['frame']] if r.get('frame') else None,
                                                                    picture=r.get('picture')),
                        by='rule:the vote of the close look', author=None, answer='no fault',
                        margin={'asked': answered, 'for': answered - fails, 'against': fails, 'flip': flip}))


# ---------------------------------------------------------------- the scheduler's hooks
class Intake:
    """The hooks of sched.py. ns: the scheduler's own names. With `intake` off every method returns at once and
    writes nothing; no method raises (a statement that cannot be recorded is logged, and the scene goes on)."""

    def __init__(self, ns):
        self.ns = ns
        self._names = None
        self._final = None                                 # {shot: the delivered version}, from the end of the scene

    @property
    def cfg(self):
        return self.ns['CFG']

    @property
    def run(self):
        return Path(self.ns['RUN'])

    def on(self):
        return on(self.cfg)

    def log(self, *a):
        self.ns['log']('intake:', *a)

    def station(self):
        try:
            return dict(stage=self.ns['NOW'].get('stage'), min=round((time.time() - self.ns['C'].T0) / 60, 1))
        except Exception:
            return None

    def names(self):
        if self._names is None:
            self._names = names_of(self.run)
        return self._names

    def known(self):
        return {x['id']: x for x in closure.load(self.run)['items']}

    def safe(self, what, fn, *a, **kw):
        if not self.on():
            return None
        try:
            return fn(*a, **kw)
        except Exception as e:
            import lib
            if isinstance(e, lib.QuestionChanged):
                raise
            self.log(what, 'not recorded:', repr(e)[:300])
            return None

    def owned(self):
        """With owner_rounds the owner's review has made the items of the election and of the set critic."""
        import owner
        return bool(self.cfg.get('owner_rounds')) and owner.on(self.cfg)

    # ------------------------------------------------------------ the plan's readers
    def plan(self):
        return self.safe('the readings of the plan', self._plan)

    def _plan(self):
        run, known, n = self.run, self.known(), 0
        got, missed = plan_stages(run)
        heads = dict(PLAN_KINDS)
        for key, kind, words, reader, rank, of in plan_rows(run):
            if got:
                how = dict(handed=dict(to='the sessions of stage(s) %s' % ', '.join(got), **{'in': 'PLANREVIEW.md'}))
            else:
                how = dict(left=('unexamined', 'the reading came after every stage that hands the plan review to its sessions had begun'))
            put(run, 'plan', None, key, words, kind='advice', question=heads[kind], evidence=['plan/answers/%s.json' % reader], rank=rank, rank_of=of,
                raised_by=[reader], station=self.station(), names=self.names(), known=known,
                not_handed=missed or None, **how)
            n += 1
        return n

    # ------------------------------------------------------------ the review of an elected version
    def review(self, sid, r, lock, session):
        """The review of shot `sid` is written. r: its election record; lock: the elected lock (name, dir);
        session: the fix session that is given the review, or None when the shot gets no author."""
        return self.safe('the review of %s' % sid, self._review, sid, r, lock, session)

    def _review(self, sid, r, lock, session):
        run, known, ns = self.run, self.known(), self.ns
        win = r['winner']
        c = next(x for x in r['candidates'] if x['name'] == win)
        st, n = self.station(), 0
        how = (dict(handed=dict(to=session, **{'in': 'reviews/%s.md' % sid})) if session else
               dict(left=('bounds', 'the shot got no fix session (fix_min %s): no author was given the review' % self.cfg.get('fix_min'))))
        check = _rel(run, Path(lock['dir']) / 'check' / 'check.json')
        if not self.owned():
            for source, key, kind, words, q, by, rank, of in election_rows(c, ns['QUESTIONS'], list(ns['preferred'](r, win))):
                put(run, source, sid, key, words, kind=kind, question=q, evidence=[check] if source == 'rule' else ['stage/4-shots.json', 'reviews/%s.md' % sid],
                    rank=rank, rank_of=of, raised_by=by, version=win, station=st, names=self.names(), known=known, **how)
                n += 1
            n += self._critic(sid, known, st)
        n += self._lock(sid, win, lock['dir'], known, st, when='elected')
        n += self._looks(sid, win, known, st)
        return n

    def _critic(self, sid, known, st):
        """The first critic of the set: its problems went into the notes of the packages before round two."""
        import lib
        notes = (lib.answer('crit_' + sid) or {}).get('notes') or []
        n = 0
        for i, row in enumerate(notes if isinstance(notes, list) else []):
            if not isinstance(row, dict) or not isinstance(row.get('problems'), list):
                continue
            pid = str(row.get('package', '')).upper()
            for j, problem in enumerate(row['problems']):
                put(self.run, 'critic', sid, '%d_%d' % (i, j), '%s: %s' % (pid, problem), question='What is wrong with package %s on the first set' % pid,
                    evidence=['notes/%s.md' % pid], rank=j + 1, rank_of=len(row['problems']), raised_by=['crit_' + sid], version='round1', station=st,
                    names=self.names(), known=known, handed=dict(to='the authors of round two of package %s' % pid, **{'in': 'notes/%s.md' % pid}))
                n += 1
        return n

    def _lock(self, sid, tag, lock_out, known, st, when):
        """What a lock says by itself and no stage reads: the places of its walk, and the rules it could not measure."""
        run = self.run
        chk = _read(Path(lock_out) / 'check' / 'check.json') or {}
        check, n = _rel(run, Path(lock_out) / 'check' / 'check.json'), 0
        w = (chk.get('take') or {}).get('walk') if isinstance(chk.get('take'), dict) else None
        rows = list(walk_rows((w or {}).get('found'), int((w or {}).get('more') or 0), parts_of(run, sid)))
        for i, (key, words, frames, count, things) in enumerate(rows, 1):
            put(run, 'walk', sid, key, words, question='Does the thing pop or freeze at these frames', evidence=[check], rank=i, rank_of=len(rows),
                raised_by=['lock_' + tag], version=tag, frames=frames, station=st, names=self.names(), known=known, places=count,
                objects=len(things), examples=things[:MOST],
                left=('unexamined', 'no stage of this configuration reads the walk of the lock: nobody looked at these frames'))
            n += 1
        for name in chk.get('unmeasured') or []:
            put(run, 'rule', sid, _key(name), 'The rule %s of the lock was not measured in version %s' % (name, tag), kind='not checked',
                question=str(name), evidence=[check], rank=0, raised_by=['lock_' + tag], version=tag, station=st, known=known,
                left=('unverified', 'the lock of %s did not measure the rule %s: it says nothing of it' % (tag, name)))
            n += 1
        return n

    def _looks(self, sid, tag, known, st):
        """The judges of the close look at one version whom the vote did not follow: their statement stands."""
        import pilots
        look = (pilots.load(self.run).get('looks') or {}).get(tag) or {}
        n = 0
        for key, words, closing in dissent_rows(look, tag):
            m = closing['margin']
            put(self.run, 'judge', sid, key, words, question=closing['question'], evidence=['pilots.json'], version=tag, station=st, names=self.names(),
                known=known, frames=closing['asked_of'].get('frames'),
                left=('bounds', 'the vote of the close look raises an element when a majority of one family rejects it, or two judges fail the '
                      'same item of its card: %d of %d judges rejected this one (%d more would raise it); nobody acted on it'
                      % (m['against'], m['asked'], m['flip']), dict(rule='the vote of the close look', margin=m, asked_of=closing['asked_of'])))
            n += 1
        return n

    # ------------------------------------------------------------ the vote on a fix
    def fix_vote(self, sid, seats, got, taken, tag):
        """The seats of the vote on a fix that was taken, and that found the version before it better: what they
        saw stands, with the margin of the vote."""
        return self.safe('the vote on the fix of %s' % sid, self._fix_vote, sid, seats, got, taken, tag)

    def _fix_vote(self, sid, seats, got, taken, tag):
        if not taken:
            return 0
        votes = self.ns['votes_for']
        side = lambda x: votes([((got.get(x[0]) or {}).get('better'), x[5])]) if isinstance(got.get(x[0]), dict) and not got[x[0]].get('identical') else None
        cast = [(x, side(x)) for x in seats]
        cast = [(x, v) for x, v in cast if v is not None and sum(v)]
        before, after = [x for x, v in cast if v[0]], [x for x, v in cast if v[1]]
        known, st, n = self.known(), self.station(), 0
        for x in before:
            reason = (got.get(x[0]) or {}).get('reason')
            if not reason:
                continue
            flip = (len(after) - len(before)) // 2 + 1
            put(self.run, 'fixvote', sid, _key(x[0]), 'A judge of the fix found the version before it better: %s' % reason,
                question='Which frame is better, before or after the fix', evidence=['stage/5-fix.json'], raised_by=[x[0]], version=tag, station=st,
                names=self.names(), known=known,
                left=('bounds', 'the fix was taken by %d of %d seats that chose: %d more for the version before would have kept that one; '
                      'nobody acted on what this seat saw' % (len(after), len(before) + len(after), flip),
                      dict(rule='the vote on the fix', asked_of=dict(version=tag),
                           margin={'asked': len(before) + len(after), 'for': len(after), 'against': len(before), 'flip': flip})))
            n += 1
        return n

    # ------------------------------------------------------------ the versions that go to the farm
    def fixed(self, res):
        """The fix stage has chosen every version (res: its record). The rules of each chosen lock are read again,
        what its own lock states is taken in, and the judges of its look whom the vote did not follow."""
        self._found_again('fix', res, False)
        return self.safe('the versions that go to the farm', self._delivered, res, 'the fix stage')

    def _found_again(self, when, res, film):
        """go_on() for the versions that go on (when: 'fix', the fix stage has chosen; 'end', what is delivered). When
        it cannot be made or written, that is not a line of the log alone: RUN/intake/go_on.json keeps it (when, the
        error, the items that were to be opened again where they can still be read), and the delivery says it in a
        sentence of its own (_not_asked()). Until it is made, a reader shows such an item as not judged (placed())."""
        if not self.on():
            return None
        import lib
        moved, failed = None, None
        try:
            moved = self._go_on(res, film)
        except Exception as e:
            if isinstance(e, lib.QuestionChanged):
                raise
            failed = dict(error=repr(e)[:300], at=time.time())
            self.log('the composition findings of %s were NOT read again:' % ('what is delivered' if film else 'the versions the fix stage chose'), failed['error'])
            try:
                failed['items'] = pending(self.run, self._tags(res, film))
            except Exception as e2:
                failed['unread'] = repr(e2)[:200]
        self._failed = dict(getattr(self, '_failed', None) or {})
        if failed:
            self._failed[when] = failed
        else:
            self._failed.pop(when, None)
        try:
            f = self.run / 'intake' / 'go_on.json'
            rec = _read(f) if f.is_file() else {}
            rec = rec if isinstance(rec, dict) else {}
            if failed or when in rec:
                rec = {k: v for k, v in rec.items() if k != when}
                if failed:
                    rec[when] = failed
                f.parent.mkdir(parents=True, exist_ok=True)
                closure.write(f, rec)
        except Exception as e:
            self.log('intake/go_on.json not written:', repr(e)[:200])
        return moved

    def _not_asked(self):
        """The delivery's own sentence when the composition findings of what is delivered could not be read again
        (go_on() at the end of the scene failed): a verdict in the ledger may then stand beside the measurement of a
        file no seat was asked about. Taken back when the end's reading was made. A reading that failed when the fix
        stage chose and was made at the end leaves no sentence: the end's reading opens everything the delivered
        version has again, before the seat of the end is asked."""
        import deliver
        try:
            rec = _read(self.run / 'intake' / 'go_on.json') if (self.run / 'intake' / 'go_on.json').is_file() else {}
        except Exception:
            rec = {}
        failed = dict(rec if isinstance(rec, dict) else {}, **(getattr(self, '_failed', None) or {})).get('end')
        if not failed:
            return deliver.told('found_again', where=self.run / 'film')
        ids = failed.get('items')
        what = ('the findings of the composition were not read again for what is delivered: %s'
                % ('the ledger could not be read for them' if ids is None else
                   '%d of them were judged on another file than the delivered one, and no seat was asked about the delivered one' % len(ids) if ids else
                   'none of them was found to stand on another file, but the reading was not completed'))
        return deliver.told('found_again', what, 'the reading failed: %s. Until it is made the verdict in the ledger speaks of the file that was judged, not of '
                            'what is delivered' % failed.get('error'), where=self.run / 'film', ids=(ids or [])[:IDS] or None,
                            ids_more=max(0, len(ids or []) - IDS) or None)

    def _tags(self, res, film):
        """{shot: [the names the composition check measured the version that goes on under]}. film: what is delivered
        (the finish where its measurement was kept, as compose.py's delivery says it); else the lock the fix stage
        chose."""
        tags = {}
        for sid, f in sorted(((res or {}).get('shots') or {}).items()):
            if not isinstance(f, dict) or not f.get('version') or f.get('adopted'):
                continue
            tags[sid] = ['lock_' + f['version']]
            if film and f.get('compose_finish'):
                tags[sid] = ['finish_' + f['version'] if f.get('revised') else 'finish']
        return tags

    def _go_on(self, res, film):
        """One writing for all shots: the findings of the composition that the chosen version has again (go_on())."""
        tags = self._tags(res, film)
        moved = go_on(self.run, tags) if tags else []
        if moved:
            self.log('%d findings of the composition are found again on %s: open once more' % (len(moved), 'what is delivered' if film else 'the version the fix stage chose'))
        return moved

    def _delivered(self, res, when):
        run, known, st, n = self.run, self.known(), self.station(), 0
        for sid, f in sorted((res.get('shots') or {}).items()):
            if not isinstance(f, dict) or not f.get('dir') or not f.get('version'):
                continue
            tag = f['version']
            chk = _read(Path(f['dir']) / 'check' / 'check.json') or {}
            check = _rel(run, Path(f['dir']) / 'check' / 'check.json')
            failed = [str(k) for k in chk.get('rules_failed') or []]
            for it in [x for x in known.values() if x.get('source') == 'rule' and x.get('shot') == sid and x.get('kind') == 'rule']:
                name = it.get('question')
                if it.get('state') in ('repair', 'dismissed', 'explained'):
                    # somebody closed it: the item is its closer's (state, writer, words, closing), as an item of the proof that a lane closed
                    # is the lane's (drivers/proofrun.py). What the rule shows in the version that goes on is written beside it, cured or
                    # still (`seen_again`), where the lock evaluated the rule: whether the closing stands with that beside it is for whoever
                    # judges closings, not for intake. (Failing in ANOTHER version than the item's: found again there, the ledger's door
                    # opens the item below and it stands as still; nothing is written beside an item that is opened in the same reading.)
                    still = name in failed
                    if (still or name in (chk.get('rules') or {})) and not (still and it.get('version') != tag):
                        now = dict(version=tag, answer='still' if still else 'cured', evidence=check)
                        # (the same answer again at a later reading: the ledger's door writes nothing where nothing differs)
                        known[it['id']] = closure.settle(run, it['id'], it['state'], it.get('by'), it.get('why'), seen_again=now)
                        n += 1
                    continue
                if name in failed or it.get('version') == tag or name not in (chk.get('rules') or {}):
                    continue
                if (it.get('closing') or {}).get('asked_of', {}).get('version') == tag:
                    continue
                # the task whose report is read: the lock of this version, where the file read lies in that task's folder of this run
                # (a version this run did not lock, as one taken over from another scene: no task is named, the closing is the rule's word alone)
                known[it['id']] = cure(run, it, name, tag, 'rule:' + str(name), check, proof=chk.get('blend_sha256'),
                                       author=tag if tag != it.get('version') else None,
                                       task='lock_' + tag if Path(check).parts[:2] == ('s', 'lock_' + tag) else None)
                n += 1
            for name in failed:
                fid = closure.ident('rule', sid, _key(name))
                old = known.get(fid)
                if old is not None and old.get('version') != tag:
                    words = ('the rule %s still fails in version %s, the one that goes on; it failed in %s and was in the review %s was given'
                             % (name, tag, old.get('version'), (old.get('handed') or {}).get('to')))
                    closure.add(run, 'rule', sid, _key(name), 'The rule %s of the lock does not hold' % name, level='report', version=tag, kind='rule',
                                intake=True, question=name, evidence=[check], rank=0, raised_by=['lock_' + tag], station=st, first_version=old.get('version'))
                    known[fid] = leave(run, fid, 'still', words, after='still', after_version=tag)
                elif old is None:
                    known[fid] = put(run, 'rule', sid, _key(name), 'The rule %s of the lock does not hold' % name, kind='rule', question=name, evidence=[check],
                                     rank=0, raised_by=['lock_' + tag], version=tag, station=st, known=known,
                                     left=('bounds', 'the rule %s fails in version %s, which %s chose: no author session follows it' % (name, tag, when)))
                elif old['state'] == 'note' and when != 'the fix stage':
                    known[fid] = leave(run, fid, 'still', 'the rule %s fails in version %s, the one that is delivered: the review that named it changed nothing of it'
                                       % (name, tag), after='still', after_version=tag)
                n += 1
            n += self._lock(sid, tag, f['dir'], known, st, when)
            n += self._looks(sid, tag, known, st)
        return n

    # ------------------------------------------------------------ the end of the scene
    def end(self, fx):
        """Before the ledger is closed: what came since is taken in, and what intake handed to an author and nobody
        verified on the delivered version stands as unverified. Then RUN/reports/intake.json: how many statements each
        source made, what became of them, and which of them speak of the same thing."""
        self._found_again('end', fx, True)
        self.safe('the delivery\'s sentence about findings that were not read again', self._not_asked)
        return self.safe('the end of the scene', self._end, fx)

    def _end(self, fx):
        run = self.run
        self._plan()
        self._delivered(fx or {}, 'the scene')
        final = self._final = {sid: f.get('version') for sid, f in ((fx or {}).get('shots') or {}).items() if isinstance(f, dict)}
        for it in closure.items(run, state='note'):
            if not it.get('intake') or it.get('closing') or it.get('after') == 'cured':
                continue
            tag, to = final.get(it.get('shot')), (it.get('handed') or {}).get('to')
            asked = it.get('after') if tag is not None and it.get('after_version') == tag else None      # its question was put to the delivered version
            said = ' '.join(str(it.get('after_why') or '').split())[:300]
            if asked in ('still', 'worse'):                # (by a look or a seat of another part of the tree: the answer is on the item)
                leave(run, it['id'], asked, 'its question was put to the delivered version %s and the answer is: %s%s (it was in the text %s was given)'
                      % (tag, 'still there' if asked == 'still' else 'worse', ': ' + said if said else '', to))
            elif asked == 'unverified':
                leave(run, it['id'], 'unverified', 'its question was put to the delivered version %s and could not be told%s (it was in the text %s was given)'
                      % (tag, ': ' + said if said else '', to))
            elif it.get('shot') is not None and tag is not None and tag == it.get('version'):
                leave(run, it['id'], 'still', 'it was in the text %s was given, and the delivered version %s is the one it was stated on' % (to, tag))
            else:
                leave(run, it['id'], 'unverified', 'it was in the text %s was given; nobody put its question to the delivered version%s'
                      % (to, ' %s' % tag if tag else ''))
        if closure.mode(self.cfg) == 'off':                # no closure ends this scene: the film's own record says what stands
            import deliver
            left = sorted((x for x in closure.items(run, state='left') if x.get('intake')), key=lambda x: x['id'])
            g = grouped(left, final=final) if left else {}
            deliver.told('intake', left and '%d stated problems stay open at the end of the scene' % len(left), g.get('why'), where=run / 'film',
                         **{k: g[k] for k in ('count', 'statements', 'reasons', 'tiers', 'causes', 'ids', 'ids_more') if g.get(k)})      # (no finding of the composition is among them: they are not intake's)
        return self.report()

    def row(self, closed):
        """With a closure that ends the scene: the reason and the numbers of the delivery's row `closure`, with the
        items of one cause as one entry and the reasons counted (grouped()). None with the key off: the row is then
        what it was. Where the summary carries `held` (a hold of the settlement, where a tree has one), what is
        grouped is every finding the hold handed on (of_hold()), so that the count, the ids, the reasons and the tiers
        are of the same findings."""
        if not self.on() or not closed or not closed.get('left'):
            return None
        ids = {x.get('id') for x in closed['left']}

        def made():
            kinds = pictures(closure.load(self.run)['items'])
            row = grouped(of_hold(self.run, closed['left']) if closed.get('held') else [x for x in closure.items(self.run, state='left') if x['id'] in ids],
                          final=self._final, shown=kinds)
            return dict(row, pictures=kinds) if any(kinds.values()) else row
        return self.safe('the last line of the delivery', made)

    def told(self, closed):
        """With a closure that ends the scene and this key: the delivery's row `closure` is said again with the
        reasons counted, the items of one cause as one entry and every item's id (row()). Off: nothing. A summary
        that carries `held` is handed on with it: the row says `held` as it came and `count`, the number of
        findings the hold handed on, which is the number in the sentence, of the ids and of the reasons and tiers."""
        if self.on() and closed:
            self.safe('the findings that were judged on another assembly of their name', self._other_assembly)
        row = self.row(closed)
        if row:
            import deliver                                 # (a record that cannot be written stops the scene here as it does one line above)
            mine = len([x for x in closure.items(self.run) if x.get('intake') and x['id'] in set(row['ids'])])      # (without a hold the ids are of left items alone)
            deliver.told('closure', '%d findings of the checks stay open at the end of the scene%s' % (
                len(closed['left']), ': %d of them are stated problems that intake took in' % mine if mine and not row.get('ids_more') else ''), row['why'],
                         held=closed.get('held') or None, count=row['count'] if closed.get('held') else None,
                         **{k: row[k] for k in ('statements', 'reasons', 'tiers', 'causes', 'ids', 'ids_more', 'one', 'unseen', 'pictures') if row.get(k)})
        return row

    def _other_assembly(self):
        """After the scene's last sweep: an item of one() that a seat took for no fault (dismissed, explained), whose
        name was then assembled again with the SAME measurement of it, and that no question took afterwards, was left
        by the sweep as if nobody had ever looked ("no seat settled it"). It is no finding that nobody dismissed. It
        stands with a reason of its own (class `another_assembly`): who judged it on which assembly (hash), which
        assembly is there now (hash), and that this one was put to no seat. Only that the file is another one is
        known, and the words say no more. It is one item and is counted once; the delivery's row counts the class
        apart (grouped()). Where an assembly of the name measured the finding otherwise than the one that is there
        now, the sweep's reason stands: that is a finding nobody judged. Returns the ids."""
        out = []
        for it in closure.items(self.run, state='left'):
            name = _stands(it)
            if not it.get(ONE) or it.get('by') != 'closure' or name == it.get('version'):
                continue
            last = (it.get('history') or [{}])[-1]
            if last.get('state') not in ('dismissed', 'explained') or last.get('version') != name:
                continue
            entry = it[ONE].get(name) or {}
            before = [e for e in entry.get('earlier') or [] if isinstance(e, dict)]
            if not before or any(e.get(k) != entry.get(k) for e in before for k in ('text', 'frames', 'amount', 'unit', 'rows')):
                continue
            short = lambda h: str(h)[:12] if h else 'no hash on record'  # noqa: E731
            then = [e.get(FILE) for e in before]
            words = ('%s by %s on another assembly of the name %s (%s; the assembly that is there now: %s), with the same measurement; the name was assembled again '
                     'and this assembly was put to no seat. Only the file is known to be another one'
                     % ('taken for no fault' if last['state'] == 'dismissed' else 'explained', last.get('by'), name,
                        short(then[0]) if len(then) == 1 else 'one of %d earlier assemblies, the last %s' % (len(then), short(then[-1])), short(it.get(FILE))))
            leave(self.run, it['id'], ANOTHER, words, judged=dict(state=last['state'], by=last.get('by'), why=last.get('why'), of='another assembly of this name',
                                                                  against=it.get(FILE), **{FILE: then[0] if len(then) == 1 else then}))
            out.append(it['id'])
        if out:
            self.log('%d findings of the composition were judged on another assembly of their name and not asked again: they stand with that reason' % len(out))
        return out

    def report(self):
        run = self.run
        items = [x for x in closure.load(run)['items']]
        mine = [x for x in items if x.get('intake')]
        by = {}
        for x in mine:
            row = by.setdefault(x.get('source'), dict(items=0))
            row['items'] += 1
            row[x['state']] = row.get(x['state'], 0) + 1
        groups = {}
        for x in items:
            for name in x.get('about') or []:
                groups.setdefault(name, []).append(x)
        together = [dict(about=name, sources=sorted({str(x.get('source')) for x in rows}), items=sorted(x['id'] for x in rows))
                    for name, rows in sorted(groups.items()) if len({x.get('source') for x in rows}) >= 2]
        cgroups = {}
        for x in items:
            if x.get('cause'):
                cgroups.setdefault(x['cause'], []).append(x)
        causes = [dict(cause=c, sources=sorted({str(x.get('source')) for x in rows}), items=sorted(x['id'] for x in rows),
                       statements=sum(int(x.get('count') or 1) for x in rows)) for c, rows in sorted(cgroups.items())]
        out = dict(at=time.time(), items=len(mine), statements=sum(int(x.get('count') or 1) for x in mine), by_source=by, together=together, causes=causes,
                   reasons={c: sum(1 for x in mine if (x.get('open_reason') or {}).get('class') == c)
                            for c in CLASSES + tuple(sorted({(x.get('open_reason') or {}).get('class') for x in mine} - set(CLASSES) - {None}))})
        ones = [x for x in items if x.get(ONE)]
        if ones:                                           # findings of the composition that are one item on every version that measured them
            out['one'] = dict(items=len(ones), measurements=sum(len(x[ONE]) for x in ones))
            if any(pictures(ones).values()):               # ... and how those a seat's question took stand to its pictures (three numbers, never a sum)
                out['pictures'] = pictures(ones)
        (run / 'reports').mkdir(exist_ok=True)
        closure.write(run / 'reports' / 'intake.json', out)
        self.log('%d statements recorded (%s); %d names are spoken of by two or more sources' % (
            len(mine), ', '.join('%s %d' % (k, v['items']) for k, v in sorted(by.items(), key=lambda kv: str(kv[0]))), len(together)))
        return out
