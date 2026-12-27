#!/usr/bin/env python3
# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Which result of a run was built from which, and what a change upstream makes stale (config `deps`, off by default).

    python3 common/deps.py RUN                          the results of a run and what each was built from
    python3 common/deps.py RUN --change data            what a change of the data would make stale, in the order to make
                                                        it again, what those results cost when they were made, and the
                                                        authors who must be asked again
    python3 common/deps.py RUN --change 'data#ch:arm'   the same for one part of a result (here one channel of the data;
                                                        'set#region_run.py': one module of the set)
    python3 common/deps.py RUN --film                   is anything in the film built on a version that was replaced?
                                                        (exit 1 when it is; exit 2 when nothing is, but an author who
                                                        saw the replaced version was kept without being asked again)
    python3 common/deps.py RUN --unknown                per result, the files it was given that nobody is known to have
                                                        made (each needs one call of assembled() where it is written)
    python3 common/deps.py RUN --json                   the same answers as one JSON object
    (--hash DIR: also read the bytes of what every task made, so that a file a task was given is traced to the task
    that made it; the digests are kept in DIR, never in the run. Reads gigabytes: on a compute node.)

A run makes results one from another: the data of a simulation, the plan, the set, the lock of a shot, what judges
said of its pictures, the frames, the sound that follows them, the proof, the masters. A result that is locked is
fixed for the rest of the run. When one is changed after all (a finding whose cure lies upstream), the question is
which results were built on it. The run answered that in a dozen separate places, each for one gate (docs/DEPS.md
has the list); none says what to make again. This module is the one record and the answers.

The record. One line per version of a result, appended to RUN/deps/log.jsonl, never rewritten:

    {"v": 1, "id": "lock:S1fix", "kind": "lock", "class": "derived", "is": "<sha256>",
     "from": [{"id": "data", "is": "<sha256>", "parts": ["ch:arm", "data/channels.npz"], "basis": "hash"}, ...],
     "by": "lock_S1fix", "stage": "5-fix", "at": 1700000000.0, "cost": {"minutes": 5.4, "gpu_min": 5.4, ...}}

    id      the slot of the result: KIND or KIND:NAME (`data`, `plan`, `set`, `task:S1fix`, `lock:S1fix`, `shot:S1`,
            `frames:S1`, `sound`, `proof`, `master:film_4k.mp4`, `file:<path>` for a file the scheduler put together).
            The last line of a slot is its current version; the earlier ones stay, so a version that was replaced
            can still be named
    is      the identity of this version: the SHA-256 of its file, or the fingerprint of the digests of its parts.
            Never a function of what it was made from
    parts   what it consists of, {name: sha256}, when a user of it may read a part only; `within` says which part
            lies inside which (a channel inside the file of all channels); `made` says which part came from what
            (a module of the set from its author), so that only that part is stale when its maker is
    from    what it was made from: the slot, the identity of the version that was read, the parts that were read
            (none: all of it) and how the link is known (`basis`: hash, record, path, name, time, said). A `time`
            link is only assumed from the order of events; the answers keep what rests on one apart
    class   derived (a program makes it again from its inputs), judgement (a seat must look again), authored (a model
            session wrote it with those inputs in view), chosen (a decision: an election, a stage's record)
    carried only on a version that was NOT made again after an input changed: who decided to keep it, why, and what
            checked it against the new input (carry()). The identity stays, `from` names the new versions

The answers, all pure functions of the records (they read nothing and write nothing):

    invalid(graph, changed)     the results that a change makes stale, in an order in which they can be made again.
                                A derived, judged or chosen result is stale when a part it read changed or a result
                                it was made from is stale; `sure` says whether recorded links alone lead to it (the
                                sure ones are the smallest set the record can name). An authored result was only
                                written with its inputs in view: it is listed apart (`in view`), to verify or to
                                write again, and what was made from it is stale only if it is written again
    film_stale(graph)           what the delivered film and the proof's verdict stand on, followed back: every link
                                must name the current version of what it read, or be carried by a recorded decision.
                                The rows say which result stands on which replaced version; one that is reached only
                                through an assumed link is listed (`assumed`) and does not fail. A result that the
                                current version of a slot was made from read an earlier version of that slot: that
                                is the succession of versions and no stale input, unless the film holds that result
                                in another way as well. ok(rows) is the verdict, proof_result() the same as one test
                                of a proof: "nothing stale in the film"
    price(graph, rows)          what those results cost when they were made: sessions, minutes, GPU, tokens
    looked_at(graph, id)        which versions, and which files of them, a judgement was shown

Reading a run for the answers: graph(run). to_verify(run, graph, rows) reads the folders of the authors in view and
says what a program can know about each (does its own program read the data?); data_parts(), changed() and
data_diff() compare two versions of the data; settle(run, roots, by) carries the authors a program can answer for
once what they feed was made again, and returns what is left to decide.

Where the records come from. derive(run) reads what a run keeps anyway (every task's attachments.json, the journal,
the data's pin, the folders hand/ and set/, the locks' checks, the farm's plan and receipts, the sound's frozen
inputs, the proof's state, the stage records) and makes the records from that: this is all a delivered run has, and
four links cannot be had this way (docs/DEPS.md). With config `deps` common/lib.py calls stage_end() when a stage
ends (the same reading while everything is fresh, plus the digests of what each task made; the lines are appended to
the log and stay as they were written) and sources() when a session folder is made (where each file was taken
from: a place in the run, or the install, whose files are no result of the run); assembled() is for whoever puts a
file together from others (a crop); refresh() and carry() are for what is
made or kept outside a stage (a reopened lock). graph(run) reads the log where there is one and derives the rest.

Standard library only (numpy, where it is installed, adds the digest of every channel of the data)."""
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

V = 1
LOG = 'deps/log.jsonl'
CLASSES = ('derived', 'judgement', 'authored', 'chosen')
ACTION = dict(derived='make again', judgement='look again', authored='write again', chosen='decide again')
IN_VIEW = 'verify, or write again'
USES = ('film', 'gate', 'film?', 'choice', 'shown')             # what a stale result is to the film (invalid(), material(), choices())
BASES = ('hash', 'record', 'path', 'name', 'time', 'said')      # how a link is known, the surest first
SMALL = 32 << 20                                                # a file a task made is read for its digest up to this size
DATA = ('data/channels.npz', 'data/events.jsonl', 'data/META.json', 'simulate.py')      # what every version of the data has (simlane.PINNED)
RULES = ('data_match_ok', 'data_noise_ok', 'data_sampling_ok')  # the rules of a lock that hold its file to the data (kit/channels.py, lock())
FOLDERS = (('plan', 'hand'), ('set', 'set'))                    # the folders of a run the scheduler puts together and gives to later
                                                                # tasks: (slot, folder). NAME_r<k> beside one is an earlier version of it


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def _read(path, default=None):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return default


# ---------------------------------------------------------------- the record
def edge(rid, ident, parts=None, basis='record'):
    """One input of a result: the slot, the identity of the version that was read, the parts that were read."""
    if basis not in BASES:
        raise ValueError('how a link is known is one of %s, not %r' % (', '.join(BASES), basis))
    e = {'id': str(rid), 'is': ident, 'basis': basis}
    if parts:
        e['parts'] = sorted(set(parts))
    return e


def record(rid, ident, frm=(), cls='derived', **more):
    """One version of one result, checked. `more`: parts, within, by, stage, at, cost, carried, mixed, kind."""
    if not isinstance(rid, str) or not re.fullmatch(r'[a-z][a-z0-9_]*(:[^\s#]+)?', rid):
        raise ValueError('the id of a result is KIND or KIND:NAME, without spaces and without #: %r' % (rid,))
    if cls not in CLASSES:
        raise ValueError('the class of a result is one of %s, not %r' % (', '.join(CLASSES), cls))
    if not isinstance(ident, str) or not ident:
        raise ValueError('a version of %s needs an identity' % rid)
    rec = {'v': V, 'id': rid, 'kind': more.pop('kind', None) or rid.split(':')[0], 'class': cls, 'is': ident, 'from': []}
    for e in frm:
        if not isinstance(e, dict) or not isinstance(e.get('id'), str) or e['id'] == rid:
            raise ValueError('%s: an input names another result by its id' % rid)
        rec['from'].append(dict(e))
    rec.update({k: v for k, v in more.items() if v is not None})
    return rec


class Graph:
    """The versions of every result, oldest first; the last one of a slot is its current version."""

    def __init__(self, records=()):
        self.versions = {}
        for r in records:
            self.add(r)

    def add(self, rec):
        rows = self.versions.setdefault(rec['id'], [])
        if not rows or rows[-1] != rec:
            rows.append(rec)
        return rec

    def ids(self):
        return list(self.versions)

    def current(self, rid):
        rows = self.versions.get(rid)
        return rows[-1] if rows else None

    def version(self, rid, ident):
        """The version of a slot with this identity (the latest of them), or None when the log never had it."""
        return next((r for r in reversed(self.versions.get(rid, ())) if r['is'] == ident), None)

    def records(self):
        return [r for rows in self.versions.values() for r in rows]


def parse(changed):
    """What changed, as {slot: None (all of it) or the set of its parts}. Given as 'data', 'data#ch:arm', a list of
    such, or already as that dictionary."""
    if isinstance(changed, dict):
        return {k: (None if v is None else set(v)) for k, v in changed.items()}
    out = {}
    for item in [changed] if isinstance(changed, str) else list(changed):
        rid, sep, part = str(item).partition('#')
        if not sep:
            out[rid] = None
        elif out.get(rid, ()) is not None:
            out.setdefault(rid, set()).add(part)
    return out


def _touched(e, parts, up):
    """Does a change of `parts` of the result `up` (None: all of it) reach the link `e`? Returns the parts of the
    link that it reaches (the link reads all of it: the changed parts), [] when none. A link that names parts inside
    a part (channels of the file of all channels) is reached through those only: another channel does not reach it."""
    mine = e.get('parts')
    if parts is None:
        return list(mine or ['']) if mine is None or mine else []
    if not mine:
        return sorted(parts)
    within = (up or {}).get('within') or {}
    fine = {within[p] for p in mine if p in within}             # a container of which the link names the parts it read
    changed = set(parts) | {p for p, c in within.items() if c in parts} | {within[p] for p in parts if p in within}
    return [p for p in mine if p not in fine and p in changed]


def _differs(e, used, cur):
    """Is the current version `cur` of a result another one, for this link, than the version `used` it read? With
    the parts of both known, only the parts the link read count."""
    if cur['is'] == e['is']:
        return False
    mine, a, b = e.get('parts'), (used or {}).get('parts'), cur.get('parts')
    if not mine or not isinstance(a, dict) or not isinstance(b, dict):
        return True
    within = cur.get('within') or {}
    fine = {within[p] for p in mine if p in within}
    return any(a.get(p) != b.get(p) for p in mine if p not in fine)


def order(g, ids):
    """The results `ids` in an order in which each comes after everything of the set it was made from; where the
    links leave a choice, the one that was made first comes first."""
    ids = set(ids)
    now = lambda e: e.get('is') in (None, 'unrecorded') or g.current(e['id'])['is'] == e['is']     # (a link to an earlier version of what
    need = {i: {e['id'] for e in g.current(i)['from'] if e['id'] in ids and e['id'] != i and now(e)} for i in ids}     # it then remade: no order)
    out = []
    while need:
        ready = sorted((i for i, n in need.items() if not n), key=lambda i: (g.current(i).get('at') or 0, i))
        if not ready:                                           # a ring in the records: said by the order that is left
            ready = sorted(need, key=lambda i: (g.current(i).get('at') or 0, i))[:1]
        for i in ready:
            out.append(i)
            del need[i]
        for n in need.values():
            n.difference_update(ready)
    return out


def invalid(g, changed, authors='view', roots=None):
    """The results a change makes stale, in the order to make them again: [dict(result, class, state, sure, because,
    via, basis, action, by, stage, rank)]. `changed`: see parse(). state `stale`: a derived, judged or chosen result
    that read a changed part or was made from a stale result. state `in view`: an authored result that was written
    with a changed part or a stale result in view; nothing follows from it unless authors='again' (then it is stale
    as well, and so is what was made from it). sure: the result is reached by links that are recorded (hash, record,
    path, name); False: only through a link assumed from the order of events (basis `time`), so it MAY be stale.
    The sure ones are the smallest set the records can name. The changed results themselves are not in the list.
    use: what the result is to the film (material()), which says what a rebuild must make again:
      film    the film is made of it, by programs alone (an author: its work is in the film: verify it)
      gate    it looked at or checked a piece of the film that is made again (a seat or a check of the elected lock,
              of the frames, a picture cut from them for a seat, another cut of the film): it is made, or looks, again
      film?   the film may be made of it: it is behind the film only by a link assumed from the order of events (a
              file nobody is known to have made); counted with the two above, and said
      choice  none of these, but a CHOICE made on pictures of the version that changes (choices()): a seat that chose
              among work of which some goes on (the election of the lighting that is in the film), and the pictures
              it chose on. No piece of the film and nothing a rebuild has to make again for the film to be made of
              current versions; but "only shown" would say too little of it: what was chosen IS in the film, and the
              choice was made looking at the earlier version. Counted apart; whether such a choice is made again is
              the owner's decision
      shown   none of these: a view a program made for a session, a version of a shot that was not elected and what
              judged it. It was only shown; it is made again only if the session it was shown to is asked again
      None    the record has no film and no elected shot to follow back: not said.
    roots: what the use is said against (material(): None = the film, without one the elected shots; before a
    change is kept: the shots that go on)."""
    change = parse(changed)
    reach = {k: (None if v is None else set(v)) for k, v in change.items()}     # slot -> the parts of it that changed or are stale (None: all)
    rows = {}

    def own(r, e, hit):
        """The parts of the result r that the input e makes stale: all of it, unless r says which part came from what
        (a file that was taken from another folder, the set's from the plan's: only the files of that name)."""
        made = r.get('made')
        if not isinstance(made, dict) or not isinstance(r.get('parts'), dict):
            return None
        mine = {p for p in r['parts'] if e['id'] in made.get(p, (e['id'],))}
        return mine & set(hit) if (g.current(e['id']) or {}).get('folder') and e.get('parts') else mine

    def now():
        return {i: (row['state'], len(row['via']), len(row['because']), None if reach.get(i, ()) is None else len(reach.get(i, ()))) for i, row in rows.items()}

    while True:
        before = now()
        for rid in g.ids():
            r = g.current(rid)
            if rid in change and change[rid] is None:
                continue
            for e in r['from']:
                up = e['id']
                if up == rid or up not in reach:
                    continue
                hit = _touched(e, reach[up], g.current(up))
                if not hit:
                    continue
                row = rows.setdefault(rid, dict(result=rid, state='in view', because=[], via=[], basis=[]))
                row['class'] = r['class']
                if up in change:
                    row['because'] = sorted(set(row['because']) | {'%s#%s' % (up, q) if q else up for q in _touched(e, change[up], g.current(up))})
                if up in rows:
                    row['via'] = sorted(set(row['via']) | {up})
                if e.get('basis') and e['basis'] not in row['basis']:
                    row['basis'].append(e['basis'])
                if r['class'] != 'authored' or authors == 'again':
                    row['state'] = 'stale'
                    mine = own(r, e, hit)
                    reach[rid] = None if mine is None or reach.get(rid, ()) is None else set(reach.get(rid, ())) | mine
        if now() == before:
            break
    stale = {i for i, row in rows.items() if row['state'] == 'stale'}
    sure = set()
    while True:
        more = {rid for rid in rows if rid not in sure for e in g.current(rid)['from'] if e.get('basis') != 'time' and e['id'] != rid and (
            (e['id'] in change and _touched(e, change[e['id']], g.current(e['id'])))
            or (e['id'] in sure and e['id'] in stale and _touched(e, reach[e['id']], g.current(e['id']))))}
        if not more:
            break
        sure |= more
    out, tiers = [], material(g, roots)
    film = {i for i, t in tiers.items() if t == 0}
    gates = set()
    past = {rid for rid in rows if any(e.get('basis') != 'time' and e.get('is') not in (None, 'unrecorded') and g.current(e['id'])
                                       and g.current(e['id'])['is'] != e['is'] and _differs(e, g.version(e['id'], e['is']), g.current(e['id']))
                                       for e in g.current(rid)['from'])}          # made from a version that was replaced before: history already
    while tiers:                                                # what looked at a stale piece of the film (not a folder every task is given:
        more = {rid for rid, row in rows.items() if rid not in film and rid not in gates and rid not in past and row['class'] != 'authored' and any(
            (e['id'] in film or e['id'] in gates) and e['id'] in rows and e['id'] != rid and not g.current(e['id']).get('folder')    # the lock of a version
            and (rid not in sure or (e.get('basis') != 'time' and e['id'] in sure)) for e in g.current(rid)['from'])}               # that was not elected was
        if not more:                                            # given the set too), and what was made for those
            break
        gates |= more
    picked = set()                                              # a choice among work that goes on, made on pictures the change makes stale
    for seat, c in (choices(g, roots).items() if tiers else ()):
        hit = [p for p in c['pictures'] if p in stale]
        if seat in stale and hit:
            picked.update([seat] + hit)
    for n, rid in enumerate(order(g, rows), 1):
        r, row = g.current(rid), rows[rid]
        row['sure'] = rid in sure
        row['use'] = (None if not tiers else 'film' if tiers.get(rid) == 0 else 'gate' if rid in gates else 'film?' if tiers.get(rid) == 2 else
                      'choice' if rid in picked else 'shown')
        if row['state'] == 'stale' and reach.get(rid) is not None and isinstance(r.get('parts'), dict):
            row['parts'] = sorted(reach[rid])                   # of a result that says which part came from what: the stale parts
        row['basis'] = sorted(row['basis'], key=BASES.index)
        row.update(action=ACTION[r['class']] if row['state'] == 'stale' else IN_VIEW, by=r.get('by'), stage=r.get('stage'), rank=n)
        out.append(row)
    return out


def material(g, roots=None):
    """What the film is made of: {result: 0, 1, 2 or 3} for everything behind the roots (None: the film, delivered();
    a run without one: the elected shots), by links to the current versions.
      0   by programs alone, link by recorded link: every step on the way is a result a program made from the one
          before (an author is reached when a program took its work: its work is in the film)
      1   only through what a session was given (recorded): what an author or a judge was shown is no piece of the film
      2   by programs alone, but through a link that is only assumed from the order of events (a file nobody is known
          to have made): it may be a piece of the film
      3   only through what a session is assumed to have been given
    A result reached in several ways has the lowest number. The record of a stage names every task the stage had:
    that is no way into the film and is not followed. {} when there is nothing to follow back."""
    roots = (delivered(g) or [i for i in g.ids() if g.current(i).get('kind') == 'shot']) if roots is None else list(roots)
    out, todo = {}, ([i for i in roots if g.current(i)], [], [], [])
    while any(todo):
        tier = next(n for n in range(4) if todo[n])
        rid = todo[tier].pop()
        if out.get(rid, 4) <= tier:
            continue
        out[rid] = tier
        rec = g.current(rid)
        view = tier in (1, 3) or rec['class'] in SESSIONS       # the inputs of this result are what a session was given
        for e in rec['from']:
            cur, guess = g.current(e['id']), e.get('basis') == 'time'
            if cur is None or e['id'] == rid or (guess and rec.get('kind') == 'stage') or (
                    e.get('is') not in (None, 'unrecorded') and cur['is'] != e['is'] and _differs(e, g.version(e['id'], e['is']), cur)):
                continue                                        # (a link to a replaced version: history, or what film_stale() names)
            nxt = (3 if guess or tier >= 2 else 1) if view else (2 if guess or tier == 2 else 0)
            if out.get(e['id'], 4) > nxt:
                todo[nxt].append(e['id'])
    return out


def delivered(g):
    """The results a run hands out: the masters, and the verdict of the proof about them (a proof that tested other
    frames than the film was cut from says nothing of the film). Without a master (no film yet) nothing."""
    masters = [i for i in g.ids() if g.current(i).get('kind') == 'master']
    return masters + [i for i in g.ids() if masters and g.current(i).get('kind') == 'proof']


def handed(g):
    """What the film check follows back at the end of a stage: what the run hands out (delivered()), and for a run
    that has frames from the farm but no master (the film stage has not run yet, or ended without one: a partial
    film, a scene whose master is cut elsewhere) those frames, so that such a scene still says what its frames
    stand on."""
    return delivered(g) or sorted(i for i in g.ids() if g.current(i).get('kind') == 'frames')


def _upstream(g, rec):
    """(slot, identity) of everything this version of a result was made from, link by recorded link (the links that
    are only assumed from the order of events are not followed)."""
    seen, todo = set(), [rec]
    while todo:
        r = todo.pop()
        for e in r['from']:
            if e.get('basis') == 'time' or (e['id'], e.get('is')) in seen:
                continue
            seen.add((e['id'], e.get('is')))
            v = g.version(e['id'], e.get('is'))
            if v is not None:
                todo.append(v)
    return seen


def _reach(g, roots, without):
    """The results the roots stand on, by recorded links to current versions, on a way that leads through none of
    the results `without` (their ids, a set)."""
    seen, todo = set(), [g.current(i) for i in roots if i not in without and g.current(i)]
    while todo:
        rec = todo.pop()
        if rec['id'] in seen:
            continue
        seen.add(rec['id'])
        for e in rec['from']:
            cur = g.current(e['id'])
            if (e['id'] in without or e['id'] in seen or e.get('basis') == 'time' or cur is None or e.get('is') in (None, 'unrecorded')
                    or _differs(e, g.version(e['id'], e['is']), cur)):
                continue
            todo.append(cur)
    return seen


def origins(g, roots=None):
    """The authors from whose work the work of an author that goes on DESCENDS: {result: the author that goes on}.
    The film is made of an author's work (material() 0); that author was given files of another author's work
    itself (a link from one authored result to another that the record is sure of, SURE: the module a fix author
    was asked to change, the candidate a fix was made from), that one of a third, and so on. Such an author's
    result is no piece of the film, but what it typed may still stand in the module that goes on. An author who is
    reached only through what a program made for a session (the picture of a lock that was not elected) is none:
    its work was only shown, and nothing that goes on is made of it or descends from it."""
    tiers = material(g, roots)
    out = {i: i for i, t in tiers.items() if t == 0 and g.current(i)['class'] == 'authored'}
    todo = list(out)
    while todo:
        rid = todo.pop()
        for e in g.current(rid)['from']:
            up = g.current(e['id'])
            if up is not None and up['class'] == 'authored' and e.get('basis') in SURE and e['id'] not in out:
                out[e['id']] = out[rid]
                todo.append(e['id'])
    return {i: top for i, top in out.items() if i != top}


def ways(g, roots=None):
    """THROUGH WHAT what goes on is made of each author's work: {author: [dict(kind, by, lock, shot)]}, one entry
    for every result a program made that took the author's files itself (recorded links to current versions, by
    programs alone, as material() 0; `assumed`: True where a link assumed from the order of events lies on the way):
      module   a lock took the file itself (`by` and `lock`: that lock; `shot`: the shot that elects it)
      set      the set took it (`by`: set; `lock`, `shot`: the lock that was given the set, and its shot)
      other    anything else (`by`: what took it: the plan, the data, a result a program made in between)
    An author whose only way is `module` wrote a shot's module and nothing else that lock took: a change that its
    work depends on is cured by writing that module again. With any other way (the set, a helper) the work is in
    what several results are made of. An author reached in several ways has them all (the same file in the set
    AND taken by a lock itself: both)."""
    roots = (delivered(g) or [i for i in g.ids() if g.current(i).get('kind') == 'shot']) if roots is None else list(roots)
    out, seen, todo = {}, set(), [(g.current(i), None, None, False) for i in roots if g.current(i)]
    while todo:
        rec, shot, lock, far = todo.pop()
        shot = rec['id'].split(':', 1)[-1] if rec.get('kind') == 'shot' else shot
        lock = rec['id'] if rec.get('kind') == 'lock' else lock
        if (rec['id'], shot, lock, far) in seen:
            continue
        seen.add((rec['id'], shot, lock, far))
        for e in rec['from']:
            cur, guess = g.current(e['id']), e.get('basis') == 'time'
            if cur is None or e['id'] == rec['id'] or (guess and rec.get('kind') == 'stage') or (
                    e.get('is') not in (None, 'unrecorded') and cur['is'] != e['is'] and _differs(e, g.version(e['id'], e['is']), cur)):
                continue
            if cur['class'] == 'authored':
                way = dict(kind='module' if rec.get('kind') == 'lock' else 'set' if rec['id'] == 'set' else 'other', by=rec['id'], lock=lock, shot=shot,
                           **({'assumed': True} if far or guess else {}))
                if way not in out.setdefault(e['id'], []):
                    out[e['id']].append(way)
            elif cur['class'] not in SESSIONS:
                todo.append((cur, shot, lock, far or guess))
    # (one way is said once: the entry that names the lock and the shot stands for the same way reached without them)
    said = lambda w, ws: any(v is not w and (v['kind'], v['by'], bool(v.get('assumed'))) == (w['kind'], w['by'], bool(w.get('assumed')))
                             and w['lock'] in (None, v['lock']) and w['shot'] in (None, v['shot']) and (w['lock'], w['shot']) != (v['lock'], v['shot']) for v in ws)
    return {a: sorted((x for x in w if not said(x, w)), key=lambda x: (x['kind'], x['by'], str(x['lock']), str(x['shot']))) for a, w in out.items()}


def choices(g, roots=None):
    """The CHOICES made on pictures: {seat: dict(pictures, about)} for every seat (a judgement) that is no piece of
    what goes on and was shown, by links the record is sure of, pictures a program made (derived results that are
    themselves no piece of the film) of which at least one was made from the work of an author that goes on, as it
    goes on (material() 0, the current version: the two previews of the lighting, one of them of the look the film
    is made of; a seat that only compared versions which were not elected has chosen nothing that goes on and is
    none). pictures: all the pictures of that kind the seat was shown (the choice was made among them); about: the
    authors that go on whose work they show. By the links of the record alone, whatever the tasks are called."""
    tiers, out = material(g, roots), {}
    for rid in g.ids():
        r = g.current(rid)
        if r['class'] != 'judgement' or tiers.get(rid) in (0, 2):
            continue
        pics, about = set(), set()
        for e in r['from']:
            p = g.version(e['id'], e.get('is')) if e.get('basis') in SURE else None
            if p is None or p['class'] != 'derived' or p.get('folder') or tiers.get(e['id']) in (0, 2):
                continue
            pics.add(e['id'])
            for x in p['from']:
                a = g.current(x['id'])
                if a is not None and a['class'] == 'authored' and tiers.get(x['id']) == 0 and x.get('basis') in SURE and x.get('is') == a['is']:
                    about.add(x['id'])
        if about:
            out[rid] = dict(pictures=sorted(pics), about=sorted(about))
    return out


def chosen_before(g, roots=None):
    """The choices (choices()) whose pictures were made from a version that has been replaced since:
    [dict(seat, about, pictures: [dict(result, on, built_from, current)])]. The film is not made of the pictures
    and no rebuild makes them again; what was chosen on them goes on. It is said beside the film check, with the
    count, as a class of its own: not stale, and more than "only shown"."""
    out = []
    for seat, c in sorted(choices(g, roots).items()):
        old = []
        for p in c['pictures']:
            rec = g.current(p)
            for e in rec['from']:
                cur = g.current(e['id'])
                if (e.get('basis') != 'time' and cur is not None and e.get('is') not in (None, 'unrecorded') and _differs(e, g.version(e['id'], e['is']), cur)
                        and not _succeeds(g, rec, e)):
                    old.append(dict(result=p, on=e['id'], built_from=e['is'], current=cur['is']))
        if old:
            out.append(dict(seat=seat, about=c['about'], pictures=old))
    return out


def _by_programs(g, v, who):
    """Was the version `v` of a result made from this version of the session's result `who` by programs alone: by
    recorded links that lead through what programs made and through no other session (what a session is given is
    its view, not the making of what it then wrote)?"""
    seen, todo = set(), [v]
    while todo:
        for x in todo.pop()['from']:
            if x.get('basis') == 'time':
                continue
            if x['id'] == who['id'] and x.get('is') in (None, 'unrecorded', who['is']):
                return True
            up = g.version(x['id'], x.get('is'))
            if up is None or up['class'] in SESSIONS or (x['id'], x.get('is')) in seen:
                continue
            seen.add((x['id'], x.get('is')))
            todo.append(up)
    return False


def _authors_of(g, v):
    """The versions of authors' work from which the version `v` of a result was made by programs alone (recorded
    links through what programs made, through no session): the authors a lock is made of."""
    out, seen, todo = [], set(), [v]
    while todo:
        for x in todo.pop()['from']:
            up = None if x.get('basis') == 'time' else g.version(x['id'], x.get('is'))
            if up is None or (x['id'], x.get('is')) in seen:
                continue
            seen.add((x['id'], x.get('is')))
            if up['class'] == 'authored':
                out.append(up)
            elif up['class'] not in SESSIONS:
                todo.append(up)
    return out


def _descends(g, x, who):
    """Does the work of the author `x` (a version of an authored result) DESCEND from this version of the work of
    `who`: was x given files of it itself (a link the record is sure of, SURE), or files of an author's work that
    descends from it (origins() the other way round)?"""
    seen, todo = set(), [x]
    while todo:
        for e in todo.pop()['from']:
            if e.get('basis') not in SURE:
                continue
            if e['id'] == who['id'] and e.get('is') in (None, 'unrecorded', who['is']):
                return True
            up = g.version(e['id'], e.get('is'))
            if up is not None and up['class'] == 'authored' and (e['id'], e.get('is')) not in seen:
                seen.add((e['id'], e.get('is')))
                todo.append(up)
    return False


def _wrote(g, who, e):
    """Is the session `who` the WRITER of a version that replaced the one the link `e` names: was a later version
    of what the link read made from this version of its work, by programs alone (_by_programs)? The session of a
    round that makes the new data is shown the files of the earlier version and the pictures made from it by
    design: they are what it worked from. Its work did not exist before the change: it is not "kept from before",
    nobody asks it again, and no statement of its own stands for it; it is what the checks of the new version
    verify (film_stale(): state `made`, with those checks by name). The answer is about THIS version of THIS
    result and the versions of this one slot: another result of the same session that was made before the change
    and goes on unchanged is asked about like any other, and so is every author whose work the writer was given
    or shown (it is no writer of the new version: a session lies between)."""
    after = False
    for v in g.versions.get(e['id'], ()):
        if after and v['is'] != e.get('is') and _by_programs(g, v, who):
            return True
        after = after or v['is'] == e.get('is')
    return False


def _makers(g, e):
    """The results from which the versions after the one the link `e` names were made (their ids)."""
    after, out = False, set()
    for v in g.versions.get(e['id'], ()):
        if after and v['is'] != e['is']:
            out.update(x['id'] for x in v['from'])
        after = after or v['is'] == e['is']
    return out


def _succeeds(g, rec, e, direct=None):
    """Is the link `e` of the result `rec` the succession of versions and no stale input? It is when a later version
    of what the link read was made by `rec` itself (a session that rewrote a file of the set had the set before it in
    view), or was made from `rec` further down (recorded links only) and the film has `rec` in it in no other way
    than through the making of that later version (direct(): is `rec` reached from the film on a way that leads
    neither through what the link read nor through a result a later version of it was made from? The pictures of
    the first set that the author of a region was shown are in the film only through that author, also when a lock
    holds the author's file itself; a lock whose picture the author of a new look was shown is in the film by its
    frames as well: it stands on the old look, and that is said)."""
    after, mine = False, (rec['id'], rec['is'])
    for v in g.versions.get(e['id'], ()):
        if after and v['is'] != e['is']:
            if any(x['id'] == rec['id'] for x in v['from']):
                return True
            if direct is not None and mine in _upstream(g, v) and not direct():
                return True
        after = after or v['is'] == e['is']
    return False


def _ended_on(g, rec, cur):
    """Did the stage whose record `cur` is end again ON what the stage of the record `rec` decided? The record of a
    stage names the stage before it (by the order of events), with the record that stage had then. When that stage
    ended again later, the link names a replaced record: either the stage was run again under this one, whose
    decision then rests on what is no longer so, or it ended again BECAUSE of this one (a round was kept after the
    film was cut, and the film was cut again from the shot the round decided). The record tells the second when a
    result of that stage, in its version in use, stands on this record of `rec` link by recorded link: then the
    earlier record is the order of events and no input that was replaced under `rec`."""
    mine = (rec['id'], rec['is'])
    return any(c.get('stage') == cur.get('stage') and c.get('kind') != 'stage' and mine in _upstream(g, c) for c in map(g.current, g.ids()))


STATES = ('superseded', 'mixed', 'unverified', 'assumed', 'replaced', 'shown', 'unrecorded', 'carried', 'made')
GROUNDS = ('statement', 'unverified')                           # on what a session's work is kept after what it was shown was replaced (carry())
SESSIONS = ('authored', 'judgement')                            # results a session made: what it was given is what it had in view
SURE = ('hash', 'record', 'path')                               # how a link is known when the record is sure that a session was given the file itself


def _decided(g, rec, slot):
    """Does a recorded decision (carry()) keep the work of `rec` for the version of `slot` that is in use now? The
    decision names the slot and the version it was made for; a version that came later is not covered by it."""
    c, cur = rec.get('carried') or {}, g.current(slot)
    if cur is None:
        return False
    return any(w.get('id') == slot and (w['now'] == cur['is'] if 'now' in w else any(e['id'] == slot and e.get('is') == cur['is'] for e in rec['from']))
               for w in c.get('was') or ())


def _has(g, rec, slot):
    """Was the session `rec` given the version of `slot` that is in use now itself (its files, a recorded link)?
    Then what else it was shown that was made from an earlier version (the module it was asked to write again, the
    picture with the finding) is what it worked ON with the version in use before it: history, like the set an
    author rewrote. An author asked again after a change is such a session. A link that a decision moved to the
    version in use (carry()) is no such link: that session never saw the version."""
    cur = g.current(slot)
    kept = {w.get('id') for w in (rec.get('carried') or {}).get('was') or ()}
    return cur is not None and slot not in kept and any(
        e['id'] == slot and e.get('basis') != 'time' and e.get('is') not in (None, 'unrecorded') and not _differs(e, g.version(slot, e['is']), cur) for e in rec['from'])


def _things(g):
    """WHAT WAS JUDGED AGAINST WHAT: (thing of each result, users). Two results a program made are candidates for the
    same thing when one seat was shown both by links the record is sure of (the candidates of one shot before the
    judges of that shot, the previews of two looks, a pass and the picture without it, the lock before a fix and
    after it), or when one is the same making as the other on another version of what it read (the lock a round
    made again), and so on from one to the next: thing = the sorted results so joined
    (a result that was only ever shown alone is a thing of its own). A folder every task is given (the plan, the
    set), the data, frames and masters are no candidates. users: {result: the results made from it by such links}."""
    cand = lambda i: (g.current(i) or {}).get('class') == 'derived' and not g.current(i).get('folder') and g.current(i).get('kind') in ('lock', 'task', 'file')
    top, users = {}, {}

    def find(x):
        while top.setdefault(x, x) != x:
            top[x] = top[top[x]]
            x = top[x]
        return x
    for i in g.ids():
        c = g.current(i)
        took = [e['id'] for e in c['from'] if e.get('basis') in SURE and e['id'] != i]
        for x in took:
            users.setdefault(x, []).append(i)
        if c['class'] == 'judgement' or (c.get('kind') == 'file' and cand(i)):      # (a sheet cut from two candidates joins them like the seat that sees it)
            both = [x for x in took if cand(x)] + ([i] if c['class'] != 'judgement' else [])
            for x in both:
                top[find(x)] = find(both[0])
    same = {}                                                   # the same making on another version of what it read: one thing (a lock and the one a round
    for i in g.ids():                                           # made again from the same work)
        if cand(i):
            links = {e['id']: e.get('is') for e in g.current(i)['from'] if e.get('basis') != 'time' and e['id'] != i}
            same.setdefault((g.current(i).get('kind'), frozenset(links)), []).append((i, links))
    for group in same.values():
        for i, a in group[1:]:
            if a and a != group[0][1]:
                top[find(i)] = find(group[0][0])
    sets = {}
    for x in list(top):
        sets.setdefault(find(x), []).append(x)
    return {x: sorted(m) for m in sets.values() for x in m}, users


def _thing_of(g, things, users, rid):
    """The thing the result `rid` is a candidate for: its own, or (an author, a result on the way to a candidate) the
    thing of what programs made from it, by links the record is sure of. None: the record cannot tell."""
    seen, todo = set(), [rid]
    while todo:
        x = todo.pop(0)
        if x in seen:
            continue
        seen.add(x)
        if x in things:
            return things[x]
        todo.extend(u for u in users.get(x, ()) if (g.current(u) or {}).get('class') == 'derived' and not g.current(u).get('folder'))
    return None


def _goes_on(g, thing, reached):
    """What the record names as going on for a thing (_things()): its members that what goes on is made of (reached:
    by programs alone, by recorded links); where none is, the members made (by links the record is sure of) from
    nothing but results that go on: such a member is the picture of what goes on, and what tells it from the others
    is named (the look's author behind the preview of the look that was chosen; the member itself where it has
    nothing the others lack: the picture without the pass). [] when the record names nothing that goes on for it."""
    out = {m for m in thing if m in reached}
    if out:
        return sorted(out)
    made = {m: {e['id'] for e in g.current(m)['from'] if e.get('basis') in SURE and e['id'] != m} for m in thing}
    for m in thing:
        if made[m] and made[m] <= reached:
            rest = made[m] - set.intersection(*(made[o] for o in thing if o != m)) if len(thing) > 1 else set()
            out |= rest or {m}
    return sorted(out)


def _successor(g, rec, slot, reached):
    """The result the record names in the place of `rec` after `slot` was replaced: the same making on the version of
    `slot` in use (the same kind of result, made from the same versions of everything else by recorded links), among
    what goes on (reached: by programs alone, by recorded links). None when there is none."""
    cur = g.current(slot)
    rest = lambda r: {(e['id'], e.get('is')) for e in r['from'] if e['id'] != slot and e.get('basis') != 'time'}
    mine = rest(rec)
    if cur is None or not any(e['id'] == slot and e.get('basis') != 'time' for e in rec['from']):
        return None
    for i in sorted(reached):
        y = g.current(i)
        if (y is not None and y['id'] != rec['id'] and y['class'] == rec['class'] and y.get('kind') == rec.get('kind') and rest(y) == mine
                and any(e['id'] == slot and e.get('is') == cur['is'] and e.get('basis') != 'time' for e in y['from'])):
            return i
    return None


def film_stale(g, roots=None):
    """What the film stands on, followed back link by link: [dict(result, on, state, built_from, current, path)]
    for every link that does not name the current version of what it read.
      superseded   the result was made from a version that has been replaced since, and was not made again
      mixed        the result holds pieces of more than one version of its input (frames of two locks)
      assumed      as superseded, but the result is reached from the film only through a link that is assumed from
                   the order of events (basis `time`). `assumed_by` says which kind: `stage` (the way leads through
                   the record of a stage, which names every task the stage had, also the ones a later version
                   replaced: a list, no making) or `maker` (no stage record on the way: a file nobody is known to
                   have made, so the film may be made of it). Listed, no failure, unless ok(rows, strict=True);
                   but with one of them the check does not say `holds` (verdict()). A result that is behind such
                   a file AND in a stage's list is `maker`: those ways are followed first, so a row of kind
                   `stage` is one that is reached through a stage's list and in no other way. Such a row stays
                   assumed, and counts, only where the record cannot tell what the result is a candidate for, or
                   names nothing that goes on for that thing (`stage`, `thing`: the row says which). The list
                   itself is no result that stands on its entries: where it names an earlier version of a task
                   that was made again under its name, the entry is followed to the version in use and is no
                   row (what looked at the earlier version is found by its own links). The record of a stage
                   that names an earlier record of the stage before it is a row (`ended_again`) unless that
                   stage ended again on what this one decided (_ended_on(): then that link too is the order of
                   stages, followed to the record that stage has now)
      replaced     as assumed by a stage's list, but the record names the result that took its place: the same
                   making on the version in use, among what goes on (`replaced_by`: the lock a round made again).
                   Listed, not counted
      shown        as assumed by a stage's list, but the record names what goes on FOR THE SAME THING (`thing`:
                   the results that were judged against each other, _things(); `goes_on`: the one of them that
                   goes on, or what tells it from the others): a candidate that was not elected, a pass that did
                   not win, a preview that was not chosen, and their authors. It was only shown. Listed, not counted
      unrecorded   the log has no version of what the link names: nothing can be said (listed, no failure)
      unverified   an author's work was kept after what the session was shown was replaced, and the author was not
                   asked again (carry(), ground `unverified`): what programs say of its programs is no evidence about
                   what the session took from what it saw. The film may be made; the row is a FINDING the delivery
                   must leave (findings()), and the film check does not hold on it (proof_result())
      carried      an author's work was kept on the author's own statement, asked again on the version in use
                   (ground `statement`: listed, no failure, and no verification either), or by a decision for a
                   version that has been replaced since (`lapsed`). A decision is tied to the result that checked
                   it, by that result's identity (`check`: result, is): when that result is made again, or is no
                   longer among what goes on, the decision is for something that is not in use: the row falls
                   back to unverified and says why (`check_lapsed`) until the check is asked again (settle())
      made         the session WROTE the version in use (_wrote(): the writer of a round's new data): what it was
                   shown of the earlier version is what it worked from. Listed, no failure, no finding, nobody to
                   ask: its work is not kept from before, it is what the checks of the version in use verify, and
                   the row names them (`checked_by`, `check`: the check records of the results a program made from
                   that version; `unchecked`: those whose record does not hold; none at all is said in `why`)
    ok(rows) says whether the film may be made and go out; findings(rows) what it must then say. A result is followed
    along the surest way first, so a result that is reached by a recorded link and by an assumed one counts as
    reached by the recorded one, where the two ask the same thing. What a session was sure to be shown asks about
    the session: it does not answer for a way to the film with no such session on it (below).

    THE ANSWER IS FOR THE ROOTS IT IS ASKED FOR. What goes on is what the roots reach by programs alone: asked for
    one shot of two, a candidate of the other shot has nothing that goes on in its place and is counted, and a
    decision checked by the other shot's lock has lapsed. A subset of the shots is answered more strictly, never
    less; whoever keeps a round asks for EVERY shot that goes on (or for the film: roots=None). verdict([]) is
    `holds`: only proof_result() says None when the record hands nothing out.

    The film is made of what programs made. What a session was GIVEN (an author, a judge: the lock a fix author
    worked from, the views of the set, a preview) is what it had in view, not a piece of the film: a result that is
    reached only through what a session was given, and stands on a replaced version, is not asked to be made again.
    The question it raises is about the session: was its work, written with that in view, held to the version in
    use? The row then names the session (result), what was replaced (on), and what it was shown (`shown`, with the
    way to the first of them in `through`): superseded until a decision for the version now in use is recorded for
    that session (carry(); its row then says who decided, on what ground, what a program checked and what it was
    shown). A session that was given the version in use itself is not named for what else it was shown (_has(): it
    wrote for the version in use; an author who is asked again after a change and writes its work again is one).
    A result the film stands on by programs alone is never excused this way, whoever else was shown it, and no
    decision keeps it: only what an author wrote can be kept (carry()). What a program made is made again; a judge
    looks again.

    AN ASSUMED WAY OUT OF A SESSION'S VIEW is read like a sure one. A session that was given a file nobody is known
    to have made is linked, by the order of events, to what had ended by then; what lies behind such a link is what
    the session MAY have been shown, and no piece of the film either. It is never read worse than the same link when
    the record is sure of it: where the session had the version in use before it (_has()), wrote it (_wrote()), or
    is kept for it by a recorded decision that has its row, there is no row for the result on that way (the
    session's row names it under `maybe`). Every OTHER assumed way to the result is asked for when all ways are
    known, wherever it joins the session's: behind a file a PROGRAM took, with no session between it and the film,
    or behind another session the sure rule would name, the result is counted (the film may be made of it); reached
    besides only through the list of a stage's tasks, it is judged by that list. Where the sure rule would name the
    session (it had no file of the version in use, did not write it, no decision keeps it), the result stays
    `assumed` and counts. This is for the ways through no stage's list; a result named in a stage's list is judged
    per thing as before, whoever saw the list.

    A SURE LINK COUNTS AT LEAST WHAT AN ASSUMED ONE COUNTS. That a session was SURE to be shown a result (its
    files, by their bytes) says what that session had in view. It says nothing of another way to the same result
    through no stage's list: behind a file a PROGRAM took, with no session between it and the film, or behind
    another session the sure rule would name, the result is counted as it is when the first session's link is only
    assumed, or when that session is not there at all. Only the way through the list of a stage's tasks stops at
    what a session was sure to be shown: the list says what the stage had; the sure link says what the result was
    for, and that is said of the session.

    WHAT STAYS, and how far it reaches. On a way through the list of a stage's tasks a sure record still answers
    less than an assumed one. With the session settled (it had the version in use, wrote it, or is kept) and SURE
    of a picture of the old lock, there is no row and the verdict is `holds` where (1) the list names the picture
    the session was shown; (2) the list names the old lock BEHIND that picture: everything behind what a session
    was sure to be shown is cut with it; (3) the list names neither, but a PROGRAM's task that took a file nobody
    is known to have made, which leads to the picture: the way stays a way through the list to its end (guess():
    `how` stays `stage`), so it stops at the picture too, although no session lies between that file and the
    film. That is the shape the rule above counts, one step further out, excused because the way to that program
    is a stage's list. With the session's link only assumed each of the three is counted (`stage`, verdict
    `holds?`), and so are (1) and (2) with no session at all. NOT excused: a result the list names that lies
    behind nothing the session was shown (a second lock on the old data): counted either way. What the film is
    made of by programs alone is never cut, and a session that is sure of the picture WITHOUT the version in use
    fails the check. So the difference can turn a `holds?` into a `holds`, never a `stale` or a `findings` into a
    pass.

    Only an author whose work GOES ON is named, asked or listed as kept: one the film is made of (a session reached
    by programs alone, which is also where the maker of a file a lock took is: its origin), or one from whose work
    such an author's work descends (origins()). A fix that was not kept, a candidate that was not elected: what
    they wrote is in nothing that goes on. A recorded decision about such an author (carry()) is history and no
    row; where the film is only ASSUMED to be made of the author's work the decision is listed as assumed.

    ONE QUESTION, ONE ANSWER. A decision keeps an author's work for the version it was made for and for no later
    one, whoever the author is. An origin has no row of its own until a decision about it is recorded (it is named
    in the row of the author that descends from it: `shown`); from then on the record names it by itself: carried
    or unverified while the decision is for the version in use, and `superseded` again when a later version of
    that input came (`kept_for`: the version the decision was made for; the row of the decision stays beside it
    as history, `lapsed`), as the author the film is made of is by its own link. Not where the author that
    descends from it was given the version in use or wrote it: what it had of the origin is then what it worked
    on."""
    rows, seen, late, far, views, kept, made, users, up, below, sure = [], set(), set(), {}, {}, {}, {}, {}, None, set(), set()
    held, doors, kids, region = [], [], {}, set()               # for what a settled session may have been shown: see the end of the walk
    roots = delivered(g) if roots is None else list(roots)
    todo = ([(0, g.current(i), [i], None, None) for i in roots if g.current(i)], [], [], [])  # by programs alone; through what a session was given; assumed:
                                                                # behind a file nobody is known to have made; through the list of a stage's tasks (last)
    def guess(how, rec, cur=None):                              # what the assumed way is: through the list of a stage's tasks (a stage record lies on it)
        return 'stage' if how == 'stage' or rec.get('kind') == 'stage' or (cur or {}).get('kind') == 'stage' else 'maker'     # or behind a maker nobody recorded

    def direct(rid, e):
        key = (e['id'], e.get('is'))
        if key not in far:
            far[key] = _reach(g, roots, {e['id']} | _makers(g, e))
        return rid in far[key]

    def step(tier, key, cur, path, view, listed):               # one link by the order of events that the walk follows: a door out of what the record
        to = (cur['id'], cur['is'], bool(cur.get('carried')))   # is sure of (with the session in whose view it lies), or a step on an assumed way
        if tier < 2:                                            # (listed: the record of a stage lies at one of its ends)
            doors.append((view, to, path, listed))
        else:
            kids.setdefault(key, []).append((to, cur['id'], listed))
    while any(todo):
        tier, rec, path, view, how = next(t for t in todo if t).pop()     # everything of a surer kind is done before the next kind
        key = (rec['id'], rec['is'], bool(rec.get('carried')))
        if key in seen or (key, view) in seen:
            continue                                            # (what one session was shown is followed again for another session
        seen.add((key, view) if tier == 1 else key)             #  that was shown it; what the film is made of is followed once)
        if tier == 1:
            late.add(key)
        elif tier == 2 and key in late and how == 'stage':      # the LIST of a stage's tasks stops at what a session was sure to be shown: the sure link
            continue                                            # says what the result was for, and that is said of the session. A way through NO stage's
        elif tier == 2:                                         # list goes on: who was shown the result says nothing of whether the film may be made of it
            region.add(key)                                     # (followed on an assumed way, once: by whichever such way reached it first)
        elif not tier:
            below.add((rec['id'], rec['is']))
        if rec.get('mixed'):
            rows.append(dict(result=rec['id'], on=None, state='mixed' if tier < 2 else 'assumed', said=rec['mixed'], path=path, **({'assumed_by': how} if tier == 2 else {})))
        if rec.get('carried') and rec['class'] == 'authored':
            c = rec['carried']
            was = [w for w in c.get('was') or [] if isinstance(w.get('id'), str) and not _wrote(g, rec, w)]     # (the writer of the version in use is not
            if tier == 1 and up is None:                                                                         #  kept from before, whatever a line says)
                up = origins(g, roots)
            if was and rec['id'] not in kept and (tier != 1 or rec['id'] in up):       # (shown to a session and no origin of its work: it does not go on)
                force = any(_decided(g, rec, w['id']) for w in was)     # (a decision for a version that was replaced since keeps nothing now)
                ground = c.get('ground') if c.get('ground') in GROUNDS else 'unverified'
                tie = c.get('check') if isinstance(c.get('check'), dict) else {}        # the result that checked the decision, as it was then
                now = g.current(tie['result']) if isinstance(tie.get('result'), str) else None
                gone = None if not force else (
                    'the decision names no result that checked it, with that result\'s identity (it was written before decisions were tied to what checked them, or past carry())' if not tie.get('result') or not tie.get('is') else
                    '%s, which checked the decision, is not in the record' % tie['result'] if now is None else
                    '%s, which checked the decision, was made again since: the decision is for the earlier one, and the check was not asked again on what is in '
                    'use' % tie['result'] if now['is'] != tie['is'] else None)
                state = 'carried' if not force or (ground == 'statement' and not gone) else 'unverified' if tier < 2 else 'assumed'
                kept[rec['id']] = dict(result=rec['id'], on=sorted({w['id'] for w in was}), state=state,
                                       by=c.get('by'), why=c.get('why'), checked_by=c.get('checked_by'), path=path, ground=ground,
                                       given=any(not w.get('shown') for w in was), **{k: c[k] for k in ('check', 'statement') if c.get(k)},
                                       **({} if force else {'lapsed': True}), **({'check_lapsed': gone} if gone else {}),
                                       **({'assumed_by': how} if state == 'assumed' else {}), **{'class': rec['class']})
                rows.append(kept[rec['id']])
                if tier < 2:
                    sure.add(rec['id'])
        elif rec.get('carried'):                                # a line that keeps what a program made, a judge said or a stage chose keeps
            for w in rec['carried'].get('was') or ():           # nothing (carry() writes none): the inputs it names count as they were
                now = g.current(w.get('id')) if isinstance(w.get('id'), str) else None
                if now is not None and w.get('is') != now['is'] and not w.get('shown'):
                    rows.append(dict(result=rec['id'], on=w['id'], state='superseded' if tier < 2 else 'assumed', built_from=w.get('is'), current=now['is'],
                                     path=path, basis='said', **({'assumed_by': how} if tier == 2 else {}), **{'class': rec['class']}))
        inner = view or (rec['id'] if rec['class'] in SESSIONS else None)       # whose view the inputs of this result are
        for e in rec['from']:
            if _succeeds(g, rec, e, lambda: direct(rec['id'], e)):
                continue
            cur, used = g.current(e['id']), g.version(e['id'], e['is'])
            firm = tier < 2 and e.get('basis') != 'time'
            if cur is None or e.get('is') in (None, 'unrecorded'):
                rows.append(dict(result=rec['id'], on=e['id'], state='unrecorded', built_from=e.get('is'), path=path))
                continue
            if _differs(e, used, cur):
                if e.get('basis') == 'time' and rec.get('kind') == 'stage' and (cur.get('kind') != 'stage' or _ended_on(g, rec, cur)):
                    step(tier, key, cur, path + [e['id']], inner, True)
                    todo[3].append((2, cur, path + [e['id']], inner, 'stage'))     # (a stage's record is a list, no making: a task that was made
                    continue                                    #  again under its name has one place in it, and so has the stage before when it
                                                                #  ended again on what this one decided: followed to the version in use; no row)
                if firm and view:                               # behind a session: its view, said of the session
                    who = g.current(view)
                    if _has(g, who, e['id']):                   # (it had the version in use before it: what it was shown is history)
                        continue
                    wrote = _wrote(g, who, e)                   # (it wrote the version that replaced this one: what it was shown is what it worked from)
                    row = made.get((view, e['id'])) if wrote else (kept.get(view) if _decided(g, who, e['id']) else None) or views.get((view, e['id']))
                    if row is None:                             # (a session with no file of the replaced version itself)
                        at = path.index(view)
                        row = dict(result=view, on=e['id'], state='made' if wrote else 'superseded', built_from=e['is'], current=cur['is'], path=path[:at + 1],
                                   basis=e.get('basis'), given=bool(wrote) and any(x['id'] == e['id'] and x.get('basis') != 'time' for x in who['from']),
                                   **{'class': who['class']})
                        (made if wrote else views)[(view, e['id'])] = row
                        rows.append(row)
                    if rec['id'] not in row.setdefault('shown', []):
                        row['shown'].append(rec['id'])
                    row.setdefault('through', path[path.index(view) + 1:])
                    c = rec.get('carried') if rec['id'] in kept and not wrote and (rec['id'], e['id']) not in views else None
                    for w in reversed((c or {}).get('was') or []):      # AN ORIGIN THAT A DECISION KEPT against this input, for a version of it that has
                        if w.get('id') == e['id'] and not _decided(g, rec, e['id']):     # been replaced since: one question, one answer. It has a row of its
                            views[(rec['id'], e['id'])] = dict(         # own again, like every author whose decision does not cover the version in use
                                result=rec['id'], on=e['id'], state='superseded', built_from=e['is'], current=cur['is'], path=path, basis=e.get('basis'),
                                given=True, kept_for=w.get('now', e['is']), **{'class': rec['class']})
                            rows.append(views[(rec['id'], e['id'])])
                            break
                else:
                    if view and not firm and guess(how, rec) == 'maker':     # behind a session on an ASSUMED way (through no stage's list): what the
                        held.append((rec, e, cur, view))        # session MAY have been shown. No worse than the same link when the record is sure of
                        continue                                # it (above): asked ONCE, when all ways are known (below), of every session on a way to it
                    row = dict(result=rec['id'], on=e['id'], state='superseded' if firm else 'assumed', built_from=e['is'], current=cur['is'],
                               path=path, basis=e.get('basis'), **({} if firm else {'assumed_by': guess(how, rec)}), **({'class': rec['class']}))
                    if firm and rec['class'] in SESSIONS:       # (what it was shown of the same replaced version is said in the same row)
                        views[(rec['id'], e['id'])] = row
                        row['given'] = True                     # (it was given the files of the replaced version themselves)
                    rows.append(row)
                continue                                        # the row says where the film leaves the current versions; what lies
            if firm and not tier and rec.get('check') and rec['id'] not in users.setdefault(e['id'], []):       # behind a replaced version is old by
                users[e['id']].append(rec['id'])                # (a checked result a program made from the version in use)       construction
            nxt = 2 if not firm else 1 if inner else 0
            kind = guess(how, rec, cur) if nxt == 2 else None
            if nxt == 2:
                step(tier, key, cur, path + [e['id']], inner, rec.get('kind') == 'stage' or cur.get('kind') == 'stage')
            todo[3 if kind == 'stage' else nxt].append((nxt, cur, path + [e['id']], inner, kind))
    # WHAT A SESSION MAY HAVE BEEN SHOWN (held): a result on a replaced version behind a session on an assumed way through no stage's list. The rule
    # of a sure link is asked here, once, for every session on a way to it. Every assumed way starts at a door (a link by the order of events out of
    # what is followed by sure links, with the session in whose view it lies) and goes on over the steps the walk above took once. A door is SHUT
    # for an input when its session had the version in use before it, wrote it, or is kept for it by a recorded decision that has its row: the way
    # through that session's view says nothing of the result. Every other door is open: one with no session before it (a file a program took), or
    # behind a session the sure rule would name (also the one through which the result was first reached). From the open doors the steps are
    # followed again: reached through no stage's list the result counts (`maker`: the film may be made of it); reached only through the list of a
    # stage's tasks it is judged by that list like any other; not reached, it is named in the session's row (`maybe`).
    for slot, was in sorted({(e['id'], e['is']) for _, e, _, _ in held}):
        e0 = next(e for _, e, _, _ in held if (e['id'], e['is']) == (slot, was))
        shut = {v: v is not None and (_has(g, g.current(v), slot) or _wrote(g, g.current(v), e0) or (v in kept and _decided(g, g.current(v), slot)))
                for v in {d[0] for d in doors}}
        best, walk = {}, [(k, p, 'stage' if listed else 'maker') for v, k, p, listed in doors if not shut[v]]
        while walk:
            k, p, kind = walk.pop()
            if best.get(k, ('',))[0] in ('maker', kind):        # (reached before, on a way through no stage's list or on one of this kind)
                continue
            best[k] = (kind, p)
            for k2, i2, listed in kids.get(k, ()) if k in region else ():
                walk.append((k2, p + [i2], 'stage' if kind == 'stage' or listed else 'maker'))
        for rec, e, cur, view in held:
            if (e['id'], e['is']) != (slot, was) or any(r['result'] == rec['id'] and r['on'] == slot and r['state'] in ('assumed', 'superseded') for r in rows):
                continue                                        # (said already: behind another session, or held twice)
            kind, p = best.get((rec['id'], rec['is'], bool(rec.get('carried'))), (None, None))
            if kind:
                rows.append(dict(result=rec['id'], on=slot, state='assumed', built_from=was, current=cur['is'], path=p, basis=e.get('basis'), assumed_by=kind,
                                 **{'class': rec['class']}))
                continue
            row = made.get((view, slot)) or kept.get(view)
            if row is not None and rec['id'] not in row.setdefault('maybe', []):
                row['maybe'].append(rec['id'])
    for row in kept.values():                                   # a decision holds while the result that checked it is the one that goes on
        tie = row.get('check') or {}                            # (an author the film is only ASSUMED to be made of: its own lock is no more known to go on than it is)
        if (row['result'] in sure and not row.get('lapsed') and not row.get('check_lapsed') and row['state'] in ('carried', 'unverified')
                and (tie.get('result'), tie.get('is')) not in below):
            row['check_lapsed'] = '%s, which checked the decision, is not among what goes on' % tie.get('result')
            row['state'] = 'unverified'
    listed = [r for r in rows if r['state'] == 'assumed' and r.get('assumed_by') == 'stage']
    if listed:                                                  # named only in the list of a stage's tasks: does a record tell what goes on in its place?
        things, took = _things(g)
        reached = {i for i, _ in below}                         # (what goes on is made of, by programs alone: not what a session was only given)
        for row in listed:
            rec = g.current(row['result'])
            row['stage'] = next((i for i in reversed(row['path'] + ([row['on']] if isinstance(row.get('on'), str) else []))
                                 if (g.current(i) or {}).get('kind') == 'stage'), None)
            if rec.get('kind') == 'stage' and isinstance(row.get('on'), str) and (g.current(row['on']) or {}).get('kind') == 'stage':
                row.update(stage=row['result'], ended_again=row['on'])     # the stage before it ended again, and not on what this one decided (_ended_on()):
                continue                                        # the record cannot tell whether this stage's decision still holds
            nxt = _successor(g, rec, row['on'], reached) if isinstance(row.get('on'), str) and rec['class'] == 'derived' else None
            if nxt:                                             # the same making on the version in use goes on: this one was replaced by it
                row.update(state='replaced', replaced_by=nxt, goes_on=[nxt])
                continue
            thing = _thing_of(g, things, took, row['result'])
            if thing is None:                                   # the record cannot tell what it is a candidate for
                continue
            row['thing'] = thing
            go = _goes_on(g, thing, reached)
            if go and row['result'] not in go:                  # the record names what goes on for the same thing: this one was only shown
                row.update(state='shown', goes_on=go)
            elif go:                                            # (the picture of what goes on, itself made from an earlier version: shown as well)
                row.update(state='shown', goes_on=sorted(e['id'] for e in rec['from'] if e.get('basis') in SURE and e['id'] in reached and e['id'] != row.get('on')) or go)
    for (_, slot), row in made.items():                         # the writer of the version in use: which checks of that version the record holds
        held, gaps = [], []
        for rid in users.get(slot, ()):
            chk, no = checked(g, rid, slot)
            (held if chk else gaps).append(chk or dict(result=rid, why=no))
        row.update(checked_by=[c['result'] for c in held], **({'check': held[0]} if held else {}), **({'unchecked': gaps} if gaps else {}))
        row['why'] = ('it made the version of %s that is in use: what it was shown of the earlier version (%s) is what it worked from, and its work did not exist '
                      'before. Nothing is kept from before and no statement stands for it: it is what the checks of the version in use verify: %s' % (
                          slot, _saw(row), '; '.join('%s (check record %s: %s held, %s; %d seat(s) have looked at it since)' % (
                              c['result'], c['record'], ', '.join(RULES), 'no rule failed' if not c['failed'] else 'failed there as before: ' + ', '.join(c['failed']),
                              len(c['seen_by'])) for c in held[:4]) or 'NONE IN THE RECORD: no result with a check record that holds was made from that version below '
                          'what goes on%s' % (' (%s)' % '; '.join(x['why'] for x in gaps[:3]) if gaps else '')))
    return sorted(rows, key=lambda r: (STATES.index(r['state']), len(r['path']), r['result'], str(r['on'])))


def ok(rows, strict=False):
    """May the film be made and go out? Not with a result on a replaced version or of mixed versions in it. This
    is not "nothing to say": an author kept unverified lets the film go out WITH a finding (findings()); whoever
    reports the answer of this function reports those with it. strict: the results that are only assumed to be in
    the film, and the authors kept unverified, count as failures as well."""
    return not any(r['state'] in ('superseded', 'mixed') or (strict and r['state'] in ('assumed', 'unverified')) for r in rows)


def findings(rows):
    """What a delivery must say beside the film when ok(rows) holds: one finding per author whose work was kept
    after what its session was shown was replaced, without the author being asked again. [dict(result, on, by,
    given, shown, check, says)]: given: the session had the files of the replaced version themselves; shown: the
    results made from that version that it was shown; check: what a program checked (never the values the session
    may have taken from what it saw); says: the finding in words."""
    out = []
    for r in rows:
        if r['state'] == 'unverified':
            out.append(dict(result=r['result'], on=r['on'], by=r.get('by'), given=bool(r.get('given')), shown=list(r.get('shown') or []), check=r.get('check'),
                            **{k: r[k] for k in ('check_lapsed', 'open') if r.get(k)},
                            says='%s was shown the version of %s that has been replaced (%s) and its work was kept without asking the author again: the film may '
                                 'hold values taken from that version; no check looks for them%s%s' % (
                                     r['result'], ', '.join(r['on']) if isinstance(r['on'], list) else r['on'], _saw(r),
                                     '. The decision to keep it does not stand as it was written%s: %s' % (
                                         ' (on the author\'s statement)' if r.get('ground') == 'statement' else '', r['check_lapsed']) if r.get('check_lapsed') else '',
                                     '. Asked again on what is in use, the check does not hold: %s' % r['open'] if r.get('open') else '')))
    return out


def assumed(rows):
    """What the film check CANNOT TELL: the results on a replaced version that are reached from the film only
    through a link assumed from the order of events, dict(n, stage, maker) by the kind of the first such link on
    the way (film_stale(): `assumed_by`): `stage`: named in the list of a stage's tasks, which names every task
    the stage had, also what a later version replaced (by material() no way into the film); `maker`: behind a file
    nobody is known to have made (the film may be made of it). A result reached both ways is counted under maker."""
    kinds = {'stage': set(), 'maker': set()}
    for r in rows:
        if r['state'] == 'assumed':
            kinds['stage' if r.get('assumed_by') == 'stage' else 'maker'].add(r['result'])
    return dict(n=len(kinds['stage'] | kinds['maker']), stage=sorted(kinds['stage'] - kinds['maker']), maker=sorted(kinds['maker']))


def _order(rows):
    """{the record of a stage: the stage before it} for the rows of film_stale() that say: this stage decided on an
    earlier record of the stage before it, which ended again since and not on what this one decided (`ended_again`)."""
    return {r['result']: r['ended_again'] for r in rows if r['state'] == 'assumed' and r.get('ended_again')}


def settled(rows):
    """What a stage's list names beside what goes on, and the record tells of: dict(replaced: {result: the result
    that took its place}, shown: {result: what goes on for the same thing}). Listed, not counted (film_stale())."""
    return dict(replaced={r['result']: r.get('replaced_by') for r in rows if r['state'] == 'replaced'},
                shown={r['result']: list(r.get('goes_on') or []) for r in rows if r['state'] == 'shown'})


VERDICTS = ('stale', 'findings', 'holds?', 'holds')             # the film check in one word (verdict()); only the last is a pass
PASSES = ('holds?', 'holds')                                    # no failure and no finding: the film goes out on either


def verdict(rows):
    """The film check in one word (VERDICTS): `stale` (a result on a replaced version or of mixed versions is in
    the film: it may not go out), `findings` (nothing stale is in it, but an author was kept without being asked
    again: it goes out with those findings, never as ok), `holds?` (neither, but the record cannot tell of
    everything: results on a replaced version are reached only through an assumed link, assumed(); what cannot be
    told is no pass and no failure: the film goes out, and the count is said, verdict_says()), `holds` (said only
    when nothing is reached that way)."""
    return 'stale' if not ok(rows) else 'findings' if findings(rows) else 'holds?' if assumed(rows)['n'] else 'holds'


def verdict_says(rows):
    """The verdict in words, with the count of what the record cannot tell whatever the word is."""
    far, word, again = assumed(rows), verdict(rows), _order(rows)
    open_ = sorted({'%s: %s' % (r.get('stage') or 'a stage', ' | '.join(r['thing'][:4]) + (' ...' if len(r['thing']) > 4 else '') if r.get('thing') else
                                 '%s, a judgement on an earlier version of %s' % (r['result'], r['on']) if r.get('class') == 'judgement' else
                                 '%s, of which the record does not tell what it is a candidate for' % r['result'])
                    for r in rows if r['state'] == 'assumed' and r.get('assumed_by') == 'stage' and r['result'] in far['stage'] and r['result'] not in again})
    tail = ('; %d result(s) on a replaced version are reached only through an assumed link (%s)' % (far['n'], ' and '.join(
        (['%d named in the list of a stage\'s tasks, for which the record names nothing that goes on (%s)' % (
            len(set(far['stage']) - set(again)), '; '.join(open_[:4]))] if set(far['stage']) - set(again) else []) +
        (['%d record(s) of a stage decided on an earlier record of the stage before, which ended again since, and nothing it made then stands on that decision (%s)' % (
            len(again), '; '.join('%s on %s' % kv for kv in sorted(again.items())[:4]))] if again else []) +
        (['%d behind a file nobody is known to have made: the film may be made of %s' % (len(far['maker']), 'it' if len(far['maker']) == 1 else 'them')]
         if far['maker'] else []))) if far['n'] else '')
    return {'stale': 'DOES NOT HOLD', 'findings': 'NOT VERIFIED (%d finding(s))' % len(findings(rows)), 'holds?': 'holds for what the record tells',
            'holds': 'holds'}[word] + tail


def to_ask(g, roots=None, change=None, descent=False):
    """The authors to ask again about a change of an upstream result: only those whose work GOES ON with `roots`
    (None: the film; before the farm: the shots that go on, as they stand after the round that is being decided).
    An author whose work does not go on (a fix that was not kept, a candidate that was not elected and from which
    nothing that goes on descends) is never named, and so is no reason against a change.

    After the change (change=None: the record has the new version): every author below `roots` whose session was
    given a version that has been replaced, or was shown a result made from it, and for whom no statement is
    recorded for the version in use: [dict(result, on, was, now, given, shown, state, use, path)]. was/now: the
    version it saw and the one in use; given: it had the files themselves; shown: the results of the earlier
    version it was shown; state: `superseded` (nothing decided yet) or `unverified` (kept without being asked: a
    statement can still replace that); use: `film` (the rows are about sessions the film is made of; an author from
    whose work such a session's work descends is in its `shown` and answered for by it, see below). The writer of
    the version in use is not among them (film_stale(): `made`). The author is told what changed (data_diff()) and
    either writes its work again (a new session that is given the version in use: its work then goes the usual
    way, and this function no longer names the earlier one once nothing that goes on is made from it) or says
    that nothing in its work depends on the change: that statement is recorded with settle(statements=...) or
    carry(statement=...).
    descent=True: ALSO the origins (origins()) of every author that has a row of its own here or is kept, each as a
    row (use `origin`, origin_of: the author whose work descends from it; state `superseded`: nothing is recorded
    about it; `unverified`: it was kept without an answer) as long as no statement of the origin itself is
    recorded for the version in use. By this the record names an origin that was asked and gave no answer also
    after the author that descends from it has answered; the default leaves them out (the origin is then named
    only in that author's `shown`). An origin is kept like any author, through carry(): an answer as a statement,
    no answer as `unverified`, which is then a finding of the film check with the origin by name (findings()).
    An origin that a decision kept for a version replaced since has a row of its own in film_stale() (`kept_for`)
    and is named here like any kept author, with or without descent (use `origin`), once.

    Before the change (change: what is about to change, see parse(); the record has no later version yet): the
    same question put to the change, [dict(result, on, was, now=None, given, shown, state='in view', use)] for the
    authors invalid() is sure of, with
      use   film     the film is made of its work (by programs alone; the maker of a file is its origin)
            gate     it checked a piece of the film (no authored result is one in the record as it is: the checks
                     of a run are seats and programs of the install)
            film?    the film may be made of it (reached only by a link assumed from the order of events)
            origin   the work of an author the film is made of descends from its work (origins(); `origin_of`
                     names that author): it may be asked about the module as it goes on
    An author with use `shown` (invalid()) is not in the list. Nor is one the changed result itself is made of (the
    change replaces that work). A row with use film or film? also says THROUGH WHAT the film is made of the work
    (`ways`, see ways(): module, set, other, each with the lock and the shot): what an answer "it depends" costs
    follows from that (a shot's module is written again in the round; work in the set needs a round of the set). Raises ValueError when the record knows nothing of `roots`: no list is an answer
    then."""
    if change is not None:
        new, up, out, how = parse(change), origins(g, roots), [], ways(g, roots)
        if not material(g, roots):
            raise ValueError('the record knows no result of %s: nobody can be named' % (', '.join(roots) if roots else 'a film or an elected shot'))
        replaced = {i for slot in new for i, t in material(g, [slot]).items() if t == 0}
        for r in invalid(g, new, roots=roots):
            use = r['use'] if r['use'] in ('film', 'gate', 'film?') else 'origin' if r['result'] in up else None
            if r['state'] != 'in view' or r['class'] != 'authored' or not r['sure'] or not use or r['result'] in replaced:
                continue
            for slot in sorted({b.partition('#')[0] for b in r['because']}) or sorted(new):
                out.append(dict(result=r['result'], on=slot, was=(g.current(slot) or {}).get('is'), now=None, given=any(b.partition('#')[0] == slot for b in r['because']),
                                shown=list(r['via']), state='in view', use=use, **({'origin_of': up[r['result']]} if use == 'origin' else {}),
                                **({'ways': how.get(r['result'], [])} if use in ('film', 'film?') else {})))
        return out
    out, rows, up, how = [], film_stale(g, roots), None, None
    for r in rows:
        if r.get('class') == 'authored' and r['state'] in ('superseded', 'unverified') and r.get('basis') != 'said':
            c = (g.current(r['result']) or {}).get('carried') or {}
            was = r.get('built_from') or next((w.get('is') for w in reversed(c.get('was') or []) if w.get('id') in (r['on'] if isinstance(r['on'], list) else [r['on']])), None)
            up, how = origins(g, roots) if up is None else up, ways(g, roots) if how is None else how
            for slot in (r['on'] if isinstance(r['on'], list) else [r['on']]):
                out.append(dict(result=r['result'], on=slot, was=was, now=(g.current(slot) or {}).get('is'), given=bool(r.get('given')), shown=list(r.get('shown') or []),
                                state=r['state'], path=r['path'],
                                **(dict(use='origin', origin_of=up[r['result']]) if r['result'] in up else dict(use='film', ways=how.get(r['result'], [])))))
    if descent:
        up, named = origins(g, roots) if up is None else up, {(a['result'], a['on']) for a in out}
        for r in rows:                                          # an author that goes on and saw the replaced version: what it descends from
            if r.get('class') != 'authored' or r['state'] not in ('superseded', 'unverified', 'carried') or r.get('lapsed') or r.get('basis') == 'said':
                continue
            for o in r.get('shown') or ():
                rec = g.current(o)
                for slot in (r['on'] if isinstance(r['on'], list) else [r['on']]):
                    if o not in up or (o, slot) in named or not isinstance(slot, str) or g.current(slot) is None:
                        continue
                    e = next((e for e in rec['from'] if e['id'] == slot and e.get('basis') != 'time'), None)
                    named.add((o, slot))
                    out.append(dict(result=o, on=slot, was=(e or {}).get('is'), now=g.current(slot)['is'], given=e is not None, shown=[], state='superseded', use='origin',
                                    origin_of=up[o], path=r['path'] + [o]))
    return out


def _saw(r):
    """What a session's row says it was shown of the replaced version, in words."""
    return ' and '.join((['its files'] if r.get('given') else []) + ([', '.join((r.get('shown') or [])[:6])] if r.get('shown') else [])) or 'by the record of the decision'


def proof_result(g, roots=None):
    """film_stale() as one test of a proof (the shape of kit/proofs.py: kind, title, rows, ok, says, table). roots:
    what is followed back (default: what the run hands out, delivered(); handed() for a run without a master).
    ok: True only with the verdict `holds`; False with `stale` and `findings`; None when there is nothing to follow
    back, and with `holds?`: what the record cannot tell is no pass and no failure (verdict()). Beside the rows:
    verdict, verdict_says (the word with the count of what cannot be told), assumed (assumed()), settled (settled():
    what a stage's list names and the record tells of: replaced, shown), choices (the
    choices made on pictures of a version replaced since, chosen_before(): n, seats, pictures, on)."""
    roots = delivered(g) if roots is None else list(roots)
    rows = film_stale(g, roots)
    bad = [r for r in rows if r['state'] in ('superseded', 'mixed')]
    far, picks = assumed(rows), chosen_before(g, roots) if roots else []
    pics = sorted({x['result'] for c in picks for x in c['pictures']})
    shown = [dict(result=r['result'], state=r['state'], on=', '.join(r['on']) if isinstance(r['on'], list) else (r['on'] or ''),
                  built_from=(r.get('built_from') or '')[:16], current=(r.get('current') or '')[:16], path=' <- '.join(r['path']),
                  shown=', '.join(r.get('shown') or [])) for r in rows]
    loose = findings(rows)
    word = None if not roots else verdict(rows)
    res = dict(kind='stale', title='Nothing stale in the film', rows=shown, ok=None if word in (None, 'holds?') else word == 'holds', findings=loose,
               verdict=word, verdict_says=None if not roots else verdict_says(rows), roots=roots, assumed=far, settled=settled(rows),
               choices=dict(n=len(picks) + len(pics), seats=[c['seat'] for c in picks], pictures=pics, on=sorted({x['on'] for c in picks for x in c['pictures']}),
                            about=sorted({a for c in picks for a in c['about']})),
               table=dict(cols=[('result', 'result'), ('state', 'state'), ('on', 'stands on'), ('built_from', 'the version it read'),
                                ('current', 'the current version'), ('path', 'from the film'), ('shown', 'what the session was shown of it')], rows=shown))
    if not roots:
        res['says'] = 'The run has no master yet: there is no film to follow back.'
    else:
        kept = [r for r in rows if r['state'] == 'carried' and not r.get('lapsed')]
        wrote = [r for r in rows if r['state'] == 'made']
        dark = [r for r in rows if r['state'] == 'unrecorded']
        res['says'] = (('The film (%s) was' if any(g.current(i) and g.current(i).get('kind') == 'master' for i in roots) else
                        'The run has no master; the frames (%s) were') % ', '.join(roots) + ' followed back through %d results. ' % len(_behind(g, roots)) + (
            'Every one of them was made from the current version of what it read.' if not bad else
            'NOT all were made from the current version of what they read: ' + '; '.join(
                '%s %s' % (r['result'], 'holds pieces of several versions' if r['state'] == 'mixed' else _stands(r)) for r in bad[:8])
            + ('; and %d more' % (len(bad) - 8) if len(bad) > 8 else '') + '.')
            + (' NOT VERIFIED: %d author(s) were shown a version that has been replaced and were kept without being asked again; their work may hold '
               'values taken from it, and no check looks for them (a finding each): %s.' % (
                   len(loose), ', '.join('%s (%s; shown %s)' % (r['result'], r.get('by'), _saw(r)) for r in rows if r['state'] == 'unverified')) if loose else '')
            + (' %d author(s) were asked again on the version in use and kept on their own statement, which is no verification: %s.' % (
                len(kept), ', '.join('%s (%s, on the statement of %s%s)' % (r['result'], r.get('by'), (r.get('statement') or {}).get('by'),
                                                                            ('; it was shown ' + ', '.join(r['shown'][:4])) if r.get('shown') else '')
                                     for r in kept[:8])) if kept else '')
            + (' %d session(s) made a version in use themselves: what they were shown of the earlier one is what they worked from; their work is not kept from '
               'before, it is what the checks of that version verify: %s.' % (len(wrote), ', '.join('%s (%s: %s)' % (
                   r['result'], r['on'], 'checked by ' + ', '.join(r['checked_by'][:4]) if r.get('checked_by') else 'NO check of a result made from it is in the record')
                   for r in wrote[:8])) if wrote else '')
            + (' NOT TOLD BY THE RECORD: %d result(s) on a replaced version are reached only through a link assumed from the order of events (%s). '
               'Listed; no failure is made of it, and the check is not said to hold on it.' % (far['n'], '; '.join(
                   (['%d named in the list of a stage\'s tasks (it names every task the stage had), for which the record names nothing that goes on: %s' % (
                       len(set(far['stage']) - set(_order(rows))), ', '.join(sorted(set(far['stage']) - set(_order(rows)))[:6]))]
                    if set(far['stage']) - set(_order(rows)) else []) +
                   (['%d record(s) of a stage decided on an earlier record of the stage before, which ended again since, and nothing it made then stands on that '
                     'decision: %s' % (len(_order(rows)), ', '.join('%s on %s' % kv for kv in sorted(_order(rows).items())[:6]))] if _order(rows) else []) +
                   (['%d behind a file nobody is known to have made, so the film may be made of %s: %s' % (
                       len(far['maker']), 'it' if len(far['maker']) == 1 else 'them', ', '.join(far['maker'][:6]))] if far['maker'] else []))) if far['n'] else '')
            + (' %d result(s) on a replaced version are named only in the list of a stage\'s tasks and the record tells what goes on in their place: %s. '
               'Listed, not counted.' % (len(res['settled']['replaced']) + len(res['settled']['shown']), '; '.join(
                   (['%d replaced by the same making on the version in use (%s)' % (len(res['settled']['replaced']), ', '.join(
                       '%s by %s' % kv for kv in sorted(res['settled']['replaced'].items())[:6]))] if res['settled']['replaced'] else []) +
                   (['%d only shown: not elected, not chosen (%s)' % (len(res['settled']['shown']), ', '.join(sorted(res['settled']['shown'])[:8]))]
                    if res['settled']['shown'] else []))) if res['settled']['replaced'] or res['settled']['shown'] else '')
            + (' A CHOICE MADE ON PICTURES OF AN EARLIER VERSION: %d result(s): %d seat(s) (%s) chose among work that goes on (%s) looking at %d picture(s) (%s) '
               'made from a version of %s that was replaced since. The film is not made of the pictures and nothing here is stale; what was chosen on them '
               'goes on. Whether such a choice is made again is the owner\'s decision.' % (
                   res['choices']['n'], len(picks), ', '.join(res['choices']['seats'][:6]), ', '.join(res['choices']['about'][:6]), len(pics), ', '.join(pics[:6]),
                   ', '.join(res['choices']['on'])) if picks else '')
            + (' For %d link(s) the record has no version of the input: nothing is said of them.' % len(dark) if dark else ''))
    return res


def _stands(r):
    """One failing row of film_stale() as words."""
    if r.get('kept_for'):                                       # (an origin whose own decision is for a version replaced since)
        return 'was kept by a recorded decision for a version of %s that has been replaced since (%s): nothing is recorded for the version in use' % (
            r['on'], str(r['kept_for'])[:16])
    if r.get('shown') and r.get('class') in SESSIONS:
        return 'was made with a replaced version of %s in view (it was shown %s, made from that version) and no decision keeps it for the version in use' % (
            r['on'], ', '.join(r['shown'][:4]))
    return 'stands on a replaced version of %s' % r['on']


def _behind(g, roots):
    seen, todo = set(), list(roots)
    while todo:
        i = todo.pop()
        if i in seen or not g.current(i):
            continue
        seen.add(i)
        todo.extend(e['id'] for e in g.current(i)['from'])
    return seen


# ---------------------------------------------------------------- what the stale results cost
def price(g, rows):
    """What the results of `rows` (of invalid()) cost when they were made: results, author sessions, judge seats,
    program tasks, minutes of all tasks, GPU minutes held by tasks, frames and their GPU hours, tokens. Under `stale`
    the ones that are surely stale, under `assumed` the ones that may be (sure: False), under `in_view` the authors
    who surely had the change in view,
    under `all` the sum; chain_minutes*: the longest chain of tasks (the wall time of making them again in the same
    order with nothing waiting) for the sure ones, with the assumed ones, with the authors. `use`: the same three
    counts for each use of invalid() (film, gate, film?, choice, shown): `shown` is the part of each count that a
    rebuild does not have to make again; `choice` is apart from both (a choice made on pictures of the version
    that changes: no piece of the film, and whether it is made again is the owner's decision);
    chain_minutes_must: the longest chain of the sure ones without those two; chain_minutes_choice: with the
    choices made again as well."""
    def empty():
        return dict(results=0, author_sessions=0, judge_seats=0, program_tasks=0, task_minutes=0.0, gpu_task_min=0.0, frames=0,
                    frame_gpu_h=0.0, tokens_in=0, tokens_cached=0, tokens_out=0)
    tot = {'stale': empty(), 'assumed': empty(), 'in view': empty()}
    uses = {u: {'stale': empty(), 'assumed': empty(), 'in view': empty()} for u in USES}
    for row in rows:
        key = row['state'] if row.get('sure', True) else 'assumed'
        r = g.current(row['result'])
        c = r.get('cost') or {}
        for t in [tot[key]] + ([uses[row['use']][key]] if row.get('use') in uses else []):
            t['results'] += 1
            if c.get('session'):
                t['author_sessions' if r['class'] == 'authored' else 'judge_seats' if r['class'] == 'judgement' else 'program_tasks'] += 1
            elif c.get('task'):
                t['program_tasks'] += 1
            t['task_minutes'] += c.get('minutes') or 0
            t['gpu_task_min'] += c.get('gpu_min') or 0
            t['frames'] += c.get('frames') or 0
            t['frame_gpu_h'] += c.get('frame_gpu_h') or 0
            for k in ('tokens_in', 'tokens_cached', 'tokens_out'):
                t[k] += c.get(k) or 0
    both = empty()
    for k in both:
        both[k] = sum(t[k] for t in tot.values())
    for t in list(tot.values()) + [x for u in uses.values() for x in u.values()] + [both]:
        for k in ('task_minutes', 'gpu_task_min', 'frame_gpu_h'):
            t[k] = round(t[k], 2)
    every = {row['result'] for row in rows}
    stale = {row['result'] for row in rows if row['state'] == 'stale'}
    firm = {row['result'] for row in rows if row['state'] == 'stale' and row.get('sure', True)}
    every = stale | {row['result'] for row in rows if row.get('sure', True)}
    longest = lambda ids: round(max(_chain(g, ids).values() or [0]), 1)
    must = {row['result'] for row in rows if row['state'] == 'stale' and row.get('sure', True) and row.get('use') not in ('shown', 'choice')}
    pick = {row['result'] for row in rows if row['state'] == 'stale' and row.get('sure', True) and row.get('use') == 'choice'}
    return dict(stale=tot['stale'], assumed=tot['assumed'], in_view=tot['in view'], all=both, chain_minutes=longest(every),
                chain_minutes_stale=longest(stale), chain_minutes_sure=longest(firm), chain_minutes_must=longest(must), chain_minutes_choice=longest(must | pick),
                use={u: dict(stale=x['stale'], assumed=x['assumed'], in_view=x['in view']) for u, x in uses.items()})


def _chain(g, ids):
    chain = {}
    for rid in order(g, ids):
        r = g.current(rid)
        chain[rid] = ((r.get('cost') or {}).get('minutes') or 0) + max([chain.get(e['id'], 0) for e in r['from'] if e['id'] in ids] or [0])
    return chain


# ---------------------------------------------------------------- reading a run: the records it keeps anyway
def _stages(run):
    """[(name, start, end or None)] of the stages of a run, by their start."""
    rows = []
    for p in (Path(run) / 'stage').glob('.*.start'):
        name = p.name[1:-len('.start')]
        start = _read(p)
        end = (_read(Path(run) / 'stage' / (name + '.json'), {}) or {}).get('_end')
        if isinstance(start, (int, float)):
            rows.append((name, float(start), float(end) if isinstance(end, (int, float)) else None))
    return sorted(rows, key=lambda r: r[1])


def _stage_of(stages, t):
    name = None
    for n, start, _ in stages:
        if t is not None and t >= start:
            name = n
    return name


def _tokens(done):
    r, u = done.get('requests'), done.get('usage')
    if isinstance(r, dict):
        return dict(tokens_in=int(r.get('input') or 0), tokens_cached=int(r.get('cached') or 0), tokens_out=int(r.get('output') or 0))
    if isinstance(u, dict):
        cached = int(u.get('cache_read_input_tokens') or 0)
        return dict(tokens_in=int(u.get('input_tokens') or 0) + int(u.get('cache_creation_input_tokens') or 0) + cached, tokens_cached=cached,
                    tokens_out=int(u.get('output_tokens') or 0))
    return {}


def _cost(done, journal):
    if not isinstance(done.get('start'), (int, float)) or not isinstance(done.get('end'), (int, float)):
        return {}
    minutes = (done['end'] - done['start']) / 60
    kind = done.get('kind') or journal.get('kind')
    c = dict(minutes=round(minutes, 2), gpu_min=round(minutes * len(done.get('gpus') or []), 2), task=True)
    if kind != 'cmd':
        c.update(session=kind, **_tokens(done))
    return c


def _channels(folder):
    """{'ch:NAME': sha256} of every channel of FOLDER/channels.npz, or {} (no numpy, no file, not that format)."""
    try:
        import numpy as np
        with np.load(str(Path(folder) / 'channels.npz'), allow_pickle=False) as z:
            return {'ch:' + k: hashlib.sha256(str(z[k].dtype).encode() + str(z[k].shape).encode() + z[k].tobytes()).hexdigest() for k in z.files}
    except Exception:
        return {}


def _data_records(run, tasks, stages):
    """The versions of the data a run names: the lead's first one (`data:first`) and the chosen one (`data`)."""
    run, out = Path(run), []
    runner = lambda name: next((n for n in ('simrun_' + name[4:], 'simrun_' + name[-1:]) if name.startswith('sim_') and n in tasks),
                               'simrun_' + name[-1:])           # the task that ran the program a session wrote (sim_a: simrun_a; sim_re1: simrun_re1)
    lead = _read(run / 'stage' / '1-lead.json', {}) or _read(run / 'stage' / '1-solo.json', {}) or {}
    first = ((lead.get('note') or {}).get('data') or {}).get('pin')
    if isinstance(first, dict) and first:
        who = lead.get('session') or 'lead'
        out.append(record('data:first', fingerprint(first), [edge(tasks[who]['id'], tasks[who]['is'])] if who in tasks else [], 'authored',
                          parts=first, by=who, stage='1-lead', at=tasks[who]['end'] if who in tasks else lead.get('_end'), kind='data'))
    choice = _read(run / 'data' / 'choice.json', {}) or {}
    pin = choice.get('pin')
    if isinstance(pin, dict) and pin:
        chosen = str(choice.get('chosen'))
        made = {'provisional': 'simrun_lead', 'solo': 'simrun_solo'}.get(chosen, runner(chosen))
        frm = [edge(tasks[n]['id'], tasks[n]['is']) for n in (made, chosen) if n in tasks]
        at = max([tasks[n]['end'] or 0 for n in (made, chosen) if n in tasks] or [0]) or next((r[2] for r in stages if r[0] in ('2-build', '1-solo') and r[2]), None)
        parts, within = dict(pin), {}
        for k, v in _channels(run / 'data' / 'chosen' / 'data').items():
            parts[k], within[k] = v, 'data/channels.npz'
        hist = choice.get('history') if isinstance(choice.get('history'), list) else []
        for h in hist:                                          # the versions a reopened lock replaced (never removed from choice.json)
            if isinstance(h, dict) and isinstance(h.get('pin'), dict):
                out.append(record('data', fingerprint(h['pin']), [], 'chosen', parts=h['pin'], by='data/choice.json', stage='2-build'))
        out.append(record('data', fingerprint(pin), frm, 'chosen', parts=parts, within=within or None, by='data/choice.json',
                          stage=next((r[0] for r in stages if r[0] in ('2-build', '1-solo')), None), at=at))
        for ch in [choice] + [h for h in hist if isinstance(h, dict)]:      # (an earlier choice is kept whole, with its candidates)
            for c in ch.get('candidates') or []:                # the data of a candidate that was not chosen: a result of its
                cp, name = (c or {}).get('pin'), str((c or {}).get('name'))    # own, never a version of the data of the run
                if (isinstance(cp, dict) and cp and name != str(ch.get('chosen')) and any(cp.get(k) != (ch.get('pin') or {}).get(k) for k in cp)
                        and not any(r['id'] == 'data:' + name for r in out)):
                    who = [n for n in (runner(name), name) if n in tasks]
                    out.append(record('data:' + name, fingerprint(cp), [edge(tasks[n]['id'], tasks[n]['is']) for n in who], 'derived', parts=cp,
                                      by=who[0] if who else 'data/choice.json', stage='2-build', kind='data',
                                      at=max([tasks[n]['end'] or 0 for n in who] or [0]) or None))
    return out


def _folder_records(run):
    """The versions of the folders of FOLDERS: the files of each with their digests (the data's own files left out:
    they are the data's), the earlier ones a run kept (set_r1) first. What each was made from is filled in by derive()."""
    run, out = Path(run), []
    for rid, name in FOLDERS:
        last = None
        for folder in sorted(run.glob(name + '_r[0-9]*')) + [run / name]:
            parts, times = {}, {}
            for root, dirs, files in os.walk(folder):
                dirs[:] = sorted(d for d in dirs if d != '__pycache__')
                for f in sorted(files):
                    q = Path(root) / f
                    rel = str(q.relative_to(folder))
                    if not _seen_pin({rel: 1}) and not q.is_symlink():
                        try:
                            parts[rel], times[rel] = sha(q), q.stat().st_mtime
                        except OSError:
                            pass
            if parts and parts != last:
                out.append(record(rid, fingerprint(parts), [], 'derived', parts=parts, times=times, by=folder.name + '/', folder=name,
                                  at=max(times.values())))
                last = parts
    return out


def _slot(run, rel, tasks=None, depth=0):
    """The result a file of the run belongs to, by its place: (slot id, the part of it) or (None, None). rel: the
    path below the run. A file in the inputs of a task is followed to where that task got it (sources.json)."""
    if not rel or str(rel).startswith(('install:', '/')):
        return None, None
    bits = Path(rel).parts
    if bits[0] == 's' and len(bits) > 3:
        name, sub = bits[1], '/'.join(bits[3:])
        if bits[2] == 'inputs':                                 # what that task was itself given: one step further back
            src = (tasks[name]['src'] if tasks and name in tasks else _read(Path(run) / 's' / name / 'sources.json', {}) or {}).get(sub)
            return _slot(run, src, tasks, depth + 1) if src and depth < 8 else (None, None)
        lock = name.startswith('lock_') and (tasks is None or (name in tasks and tasks[name].get('id', '').startswith('lock:')))
        return ('lock:' + name[5:] if lock else 'task:' + name), sub
    if bits[0] == 'farm' and len(bits) > 2 and bits[1] == 'out' and bits[2][:4].isdigit():
        groups = (_read(Path(run) / 'farm' / 'plan.json', {}) or {}).get('groups') or []
        gi = int(bits[2][:4]) // 1000 - 1
        return ('frames:%s' % groups[gi].get('sid'), bits[2]) if 0 <= gi < len(groups) else (None, None)
    if bits[0] == 'film' and len(bits) == 2:
        return 'master:' + bits[1], None
    if bits[0] == 'data' and len(bits) > 1:
        return 'data', None
    for rid, folder in FOLDERS:
        if bits[0] == folder and len(bits) > 1:
            return rid, '/'.join(bits[1:])
    return ('file:' + rel if re.fullmatch(r'[^\s#]+', rel) else None), None


def _which(named, seen, born=None):
    """The version of the data whose files `seen` are ({name in a pin: sha256}): (its record, the names that are
    its). A version that did not exist yet when the reader was born is not it (the run of the program that was
    chosen was given bytes that became the data later). (None, names) for a whole version the record does not know;
    (None, []) when the files are no version at all."""
    best = None
    late = lambda v: born is not None and (born or 0) < (v.get('at') or 0) - 1
    for rid in [i for i in named.ids() if named.current(i).get('kind') == 'data']:
        for v in named.versions[rid]:
            if late(v):
                continue
            same = [k for k, d in seen.items() if (v.get('parts') or {}).get(k) == d]
            if same and all(k in same for k in seen if k in (v.get('parts') or {})) and (best is None or len(same) >= len(best[1])):
                best = (v, same)
    if best:
        return best
    if whole(seen) and not any(late(v) for v in named.versions.get('data', ())):
        return None, sorted(seen)
    return None, []


def whole(pin):
    """Does a map of digests have the four files every version of the data has?"""
    return all(k in pin for k in DATA)


def _seen_pin(att):
    """The files of a data version among what a task was given, by the names a pin has: {'data/NAME' or program: sha}."""
    out = {}
    for rel, digest in att.items():
        m = re.search(r'(?:^|/)(data/[^/]+)$', rel)
        if m:
            out[m.group(1)] = digest
        elif rel.rsplit('/', 1)[-1] == 'simulate.py':
            out['simulate.py'] = digest
    return out


def _read_tasks(run):
    """{task name: what the run keeps of it}: the journal, the record of its end, what it was given, its role."""
    run, out = Path(run), {}
    for p in sorted((run / 'tasks').glob('*.json')):
        name = p.stem
        journal, done = _read(p, {}) or {}, _read(run / 'q' / 'done' / (name + '.json'), {}) or {}
        d = run / 's' / name
        try:
            role = (d / 'inputs' / 'ROLE').read_text().strip()
        except OSError:
            role = ''
        gen = done.get('generation')
        good = done.get('rc') == 0 and not done.get('lost') and not done.get('is_error') and bool(gen)
        out[name] = dict(name=name, journal=journal, done=done, att=_read(d / 'attachments.json', {}) or {}, role=role, good=good,
                         out=d / gen / 'out' if good else None, born=journal.get('born'), end=done.get('end'),
                         src=_read(d / 'sources.json', {}) or {}, has_src=(d / 'sources.json').is_file())
    return out


def manifest(out, cache=None):
    """{path below OUT: sha256} of the files a task made, up to SMALL bytes each (a larger one, a saved scene, is
    named by the record of the task that made it). `cache`: a file to keep the answer in (never inside a run that
    is only read)."""
    if cache is not None and Path(cache).is_file():
        return _read(cache, {}) or {}
    got = {}
    for root, dirs, files in os.walk(out):
        dirs[:] = sorted(d for d in dirs if d != '__pycache__')
        for f in sorted(files):
            p = Path(root) / f
            try:
                if not p.is_symlink() and p.stat().st_size <= SMALL:
                    got[str(p.relative_to(out))] = sha(p)
            except OSError:
                pass
    if cache is not None:
        Path(cache).parent.mkdir(parents=True, exist_ok=True)
        Path(cache).write_text(json.dumps(got))
    return got


def derive(run, outs=None, known=None):
    """The records of a run, from the files it keeps anyway. outs: {task: {path: sha256}} of what tasks made, where
    somebody read it (manifest(); the log has it for the tasks of a run made with `deps`): then a file a task was
    given is traced to the task that made it. known: a Graph of the versions already recorded (the versions of the
    data a task may have been given). Reads only."""
    run = Path(run)
    outs, stages, tasks = outs or {}, _stages(run), _read_tasks(run)
    recs = []
    for t in tasks.values():                                    # the slot and the identity of every task that ended well
        chk = _read(t['out'] / 'check' / 'check.json', {}) if t['good'] else {}
        t['check'] = chk if isinstance(chk, dict) else {}
        lock = t['name'].startswith('lock_') and isinstance(t['check'].get('blend_sha256'), str)
        t['id'] = 'lock:' + t['name'][5:] if lock else 'task:' + t['name']
        t['is'] = t['check']['blend_sha256'] if lock else fingerprint([t['done'].get('question') or t['journal'].get('question'), t['done'].get('generation')])
        t['class'] = 'derived' if t['role'] == 'code' else 'judgement' if t['role'] in ('judge', 'critic') else 'authored'
        t['stage'] = _stage_of(stages, t['born'])
    good = {n: t for n, t in tasks.items() if t['good']}
    data, folders = _data_records(run, good, stages), _folder_records(run)
    named = Graph(list(known.records()) if known is not None else [])
    for r in data + folders:
        named.add(r)
    by_hash = {}                                                # sha256 -> [(end, task name, path)] of what tasks made
    for n, files in outs.items():
        if n in good:
            for rel, digest in files.items():
                by_hash.setdefault(digest, []).append((good[n]['end'] or 0, n, rel))
    locks = {t['id'][5:]: t for t in good.values() if t['id'].startswith('lock:')}
    by_id = {t['id']: t for t in good.values()}

    def came(mt, when, cut=False):
        """Can this task be what something of the time `when` was made from? It had ended by then (a second of grace
        for two clocks) and it was born before: a task born later is not, however short it was. cut: `when` is the
        time of a file on a file system that keeps whole seconds. Such a time is the second the file was written IN
        (the fraction is cut away, never added; redo.py's later() reads it the same way), so a task born within that
        second is not ruled out by the clock; who asks with `cut` says where an answer rests on that."""
        born = mt['born'] or 0
        return (mt['end'] or 0) <= when + 1 and (born < when or (cut and born < when + 1))

    def origin(digest, by, but=None, cut=False):
        """(end, task, path) of the task these bytes come from. By the bytes first: the tasks that have exactly these
        bytes in what they made and were not given them themselves (a task that passes a file on is not where the
        file comes from). The clock then only rules out and orders: of those that had ended by the time `by` and were
        born before it, the last. Where the clock leaves none and `by` is the time of a file that the file system
        cut to the whole second (cut), the last of those born within that second: the bytes say who made the file,
        the clock cannot put the two in order, and the answer says so with a fourth value, 'second'. None when
        nobody in the run made these bytes by then (every task that has them was given them, or came later)."""
        made = [x for x in by_hash.get(digest, ()) if x[1] != but and digest not in good[x[1]]['att'].values()]
        sure = [x for x in made if came(good[x[1]], by or 0)]
        if sure:
            return max(sure)
        near = [x for x in made if cut and came(good[x[1]], by or 0, True)]
        return max(near) + ('second',) if near else None

    def outside(t, rel):
        """Was this file taken from outside the run (the install: its pin answers for it)? Known where the folder says
        where its files were taken from (sources.json, config deps)."""
        src = t['src'].get(rel) if t['has_src'] else ''
        return t['has_src'] and (src is None or str(src).startswith('install:'))
    shots = {s.get('id') for s in (_read(run / 'hand' / 'contracts.json', {}) or {}).get('shots') or [] if isinstance(s, dict)}
    first = {}                                                  # sha256 -> (born, name) of the first task that was given these bytes
    for n, t in good.items():
        for digest in t['att'].values():
            if digest not in first or (t['born'] or 0, n) < first[digest]:
                first[digest] = (t['born'] or 0, n)
    prev = {}
    for i, (name, _, _) in enumerate(stages):
        prev[name] = next((n for n, _, e in reversed(stages[:i]) if e), None)
    stage_is = {name: sha(run / 'stage' / (name + '.json')) for name, _, end in stages if end}

    for n, t in sorted(good.items(), key=lambda kv: (kv[1]['born'] or 0, kv[0])):
        frm, left = {}, dict(t['att'])

        saw = {}

        def link(rid, ident, basis, part=None, gave=None, frm=frm, saw=saw):
            e = frm.setdefault(rid, edge(rid, ident, None, basis))
            if BASES.index(basis) < BASES.index(e['basis']):
                e['basis'] = basis
            if part:
                e['parts'] = sorted(set(e.get('parts', [])) | {part})
            if gave:                                            # the file it was given, with its digest: what a seat looked at
                saw.setdefault(rid, {})[gave] = t['att'].get(gave)

        seen = _seen_pin(t['att'])                              # 1. a version of the data among what it was given
        v, same = _which(named, seen, t['born'])
        if v:
            for k in same:
                link(v['id'], v['is'], 'hash', k, next((rel for rel in left if _seen_pin({rel: 1}).get(k)), None))
            for k in (t['check'].get('data') or {}).get('channels') or {}:      # a lock says which channels it holds its file to
                if 'ch:' + k in (v.get('parts') or {}):
                    link(v['id'], v['is'], 'hash', 'ch:' + k)
        elif same:                                              # a whole version the run names nowhere (replaced since, and no log)
            for k in same:
                link('data', fingerprint(seen), 'hash', k)
        if same:
            for rel in [rel for rel in left if _seen_pin({rel: 1})]:
                left.pop(rel)
        for rel in [rel for rel in left if outside(t, rel)]:   # (a file of the install: no result of the run)
            left.pop(rel)
        hits, place = [], {}                                    # 1b. files of a folder the scheduler holds (the plan, the set)
        for rel in left:                                        # where the folder says from where: that place's file and no other
            pl = _slot(run, t['src'].get(rel), tasks) if t['src'].get(rel) else (None, None)       # (a file the scheduler copied
            place[rel] = pl if pl[0] and not pl[0].startswith('file:') else None                    # somewhere first: by its bytes)
        for rid in [i for i in named.ids() if named.current(i).get('folder')]:
            best = None
            for v in named.versions[rid]:
                same = {rel: part for rel, digest in left.items() for part, d in (v.get('parts') or {}).items()
                        if d == digest and (place[rel] == (rid, part) if place[rel] else rel == part or rel.endswith('/' + part))
                        and ((v.get('times') or {}).get(part) or 0) <= (t['born'] or 0) + 1}    # a file written later was not what it was given
                if same and (best is None or len(same) >= len(best[1])):
                    best = (v, same)
            if best:
                hits.append(best)
        for v, same in sorted(hits, key=lambda h: -len(h[1])):  # a file that lies in two of them counts for the one it was given more of
            for rel, part in same.items():
                if rel in left:
                    link(v['id'], v['is'], 'hash', part, rel)
                    left.pop(rel)
        for rel, digest in list(left.items()):                  # 2. a file another task made, by its bytes
            rid, part = _slot(run, t['src'].get(rel), tasks)    # (the place it was taken from: sources.json, config deps)
            made = origin(digest, t['born'], n)
            took = by_id.get(rid) if rid != t['id'] else None  # the task whose folder it was taken from, where that one made these bytes
            if took and digest not in took['att'].values():
                own = outs.get(took['name']) or {}
                path = next((k for k in ((part or '')[4:], part) if k and own.get(k) == digest), None) or next((k for k, x in own.items() if x == digest), None)
                made = (0, took['name'], path) if path else made
            if made:
                end, m, path = made
                link(good[m]['id'], good[m]['is'], 'hash', path, rel)
                left.pop(rel)
                continue
            if rid and rid.startswith('file:'):                 # a file the scheduler put together (assembled()): by its bytes
                if named.version(rid, digest):
                    link(rid, digest, 'hash', None, rel)
                    left.pop(rel)
            elif rid and rid != t['id'] and (not rid.startswith(('task:', 'lock:')) or rid in by_id):
                link(rid, by_id[rid]['is'] if rid in by_id else None, 'path', part, rel)
                left.pop(rel)
        ro = t['journal'].get('ro') or []
        for spec in ro if isinstance(ro, list) else []:         # 3. a folder of the run it read in place
            src = str(spec).rpartition(':')[0] or str(spec)
            try:
                rel = Path(src).resolve().relative_to(run.resolve()).parts
            except (ValueError, OSError):
                continue
            if rel[:1] == ('s',) and len(rel) > 1 and rel[1] in good and rel[1] != n:
                link(good[rel[1]]['id'], good[rel[1]]['is'], 'path')
            elif rel[:1] == ('farm',):
                for g in (_read(run / 'farm' / 'plan.json', {}) or {}).get('groups') or []:
                    link('frames:%s' % g.get('sid'), None, 'path')
            elif rel[:1] == ('film',):
                for f in ((_read(run / 'stage' / '7-film.json', {}) or {}).get('files') or {}):
                    link('master:' + f, None, 'path')
            elif rel[:1] == ('data',) and named.current('data'):
                link('data', named.current('data')['is'], 'path')
        if left:
            tokens = set(n.split('_'))                          # 4. what the name says it is about: another task (lock_S1a: the
            for m, mt in good.items():                          #    author S1a; ck_S1a: the lock of S1a), or the locks of a shot
                about = m in tokens or (mt['id'].startswith('lock:') and (mt['id'][5:] in tokens or any(
                    s and s in tokens and mt['id'][5:].startswith(s) for s in shots)))
                if about and m != n and came(mt, t['born'] or 0):
                    link(mt['id'], mt['is'], 'name')
            # 5. files nobody is known to have made: the scheduler made them from what had ended by then. The same bytes
            #    may have been given to an earlier task: then they existed when that one was made, and stand on nothing later.
            b0 = max(first.get(digest, (t['born'] or 0, n)) for digest in left.values())
            st = good[b0[1]]['stage'] if b0[1] in good else t['stage']
            if prev.get(st):
                link('stage:' + prev[st], stage_is[prev[st]], 'time')
            for m, mt in good.items():
                if m != n and mt['stage'] == st and came(mt, b0[0]):
                    link(mt['id'], mt['is'], 'time')
        t['unknown'] = len(left)
        more = {}
        if left:                                                # the files nobody is known to have made, and where each was taken from
            more['dark'] = ['%s <- %s' % (rel, t['src'][rel]) if t['src'].get(rel) else rel for rel in sorted(left)]
        if n in outs:
            more['outs'] = outs[n]
        if saw and t['class'] == 'judgement':
            more['saw'] = saw
        if t['id'].startswith('lock:'):
            more['check'] = _check_of(run, t, named)
        recs.append(record(t['id'], t['is'], frm.values(), t['class'], by=n, stage=t['stage'], at=t['end'], cost=_cost(t['done'], t['journal']),
                           unknown=len(left) or None, **more))

    for name, start, end in stages:                             # what a stage decided: from its tasks and the stage before
        if end:
            frm = [edge(t['id'], t['is'], None, 'time') for t in good.values() if t['stage'] == name]
            if prev.get(name):
                frm.append(edge('stage:' + prev[name], stage_is[prev[name]], None, 'time'))
            recs.append(record('stage:' + name, stage_is[name], frm, 'chosen', by='stage/%s.json' % name, stage=name, at=end))
    for r in folders:                                           # who made each file of a folder: by its bytes, else by the order of events
        frm, made, unknown, second = {}, {}, [], []
        for part, digest in r['parts'].items():
            when = (r.get('times') or {}).get(part) or r.get('at') or 0
            cut = bool(when) and when == int(when)              # the file system keeps whole seconds: the file was written within this one
            hit = origin(digest, when, cut=cut)
            if hit:
                end, m, path = hit[:3]
                e = frm.setdefault(good[m]['id'], edge(good[m]['id'], good[m]['is'], None, 'hash'))
                e['basis'], e['parts'] = 'hash', sorted(set(e.get('parts', [])) | {path})
                made[part] = [good[m]['id']]
                if hit[3:]:                                     # by the bytes alone: its maker was born within the second of the file's time
                    second.append(part)
                continue
            put = named.version('file:%s/%s' % (r['folder'], part), digest)        # the scheduler said what it made the file from (assembled())
            if put is None:                                     # ... or it is the file of a folder that was laid before (the set starts as the plan)
                before = [i for i, _ in FOLDERS][:[i for i, _ in FOLDERS].index(r['id'])]
                put = next((v for i in before for v in reversed(named.versions.get(i, ()))
                            if (v.get('parts') or {}).get(part) == digest and ((v.get('times') or {}).get(part) or 0) <= when + 1), None)
            if put is not None:
                e = frm.setdefault(put['id'], edge(put['id'], put['is'], None, 'hash'))
                if put.get('folder'):
                    e['parts'] = sorted(set(e.get('parts', [])) | {part})
                made[part] = [put['id']]
                continue
            unknown.append(part)
            st = _stage_of(stages, when)
            ids = {'stage:' + prev[st]: stage_is[prev[st]]} if prev.get(st) else {}
            ids.update({mt['id']: mt['is'] for mt in good.values() if mt['stage'] == st and came(mt, when, cut)})
            for i, ident in ids.items():
                frm.setdefault(i, edge(i, ident, None, 'time'))
            made[part] = sorted(ids)
        r['from'], r['made'], r['stage'] = list(frm.values()), made, _stage_of(stages, r.get('at'))
        if unknown:                                             # the files of the folder nobody is known to have made
            r['unknown'], r['dark'] = len(unknown), sorted(unknown)
        if second:                                              # ... and the ones whose maker the bytes name and the clock could not order
            r['same_second'] = sorted(second)
    recs += data + folders
    recs += _named(run, good, locks, stages, named)
    g = Graph()
    for r in sorted(recs, key=lambda r: (r.get('at') or 0, r['id'])):
        g.add(r)
    for r in g.records():                                       # a link by a path names the version that is there now
        for e in r['from']:
            if e.get('is') is None:
                cur = g.current(e['id'])
                e['is'] = cur['is'] if cur else 'unrecorded'
    return g


def _check_of(run, t, named):
    """What the check record of a lock says (out/check/check.json, written by the program that saved the file; the
    scheduler accepts a lock of a data-led scene on exactly this, simlane.eligible): where it lies, the version of
    the data it held the file to (`held`: [slot, identity], by the pin the record names; None: no version the run
    knows), the rules that held and the ones that failed."""
    chk = t['check']
    d = chk.get('data') if isinstance(chk.get('data'), dict) else {}
    v = _which(named, d['pin'])[0] if isinstance(d.get('pin'), dict) and d['pin'] else None
    rules = chk.get('rules') if isinstance(chk.get('rules'), dict) else {}
    failed = {str(k) for k in chk.get('rules_failed') or ()} if isinstance(chk.get('rules_failed'), list) else set()
    try:
        rel = str((t['out'] / 'check' / 'check.json').relative_to(run))
    except ValueError:
        rel = None
    return dict(record=rel, held=[v['id'], v['is']] if v else None, rules=sorted(k for k, x in rules.items() if x is True),
                failed=sorted(failed | {k for k, x in rules.items() if x is not True}))


def _named(run, tasks, locks, stages, named):
    """The results that are no task: the elected version of each shot, the frames, the sound, the proof, the masters,
    other views of the film."""
    run, recs = Path(run), []
    by_blend = {t['is']: t for t in locks.values()}
    final, final_stage, shots, elected = {}, None, {}, {}
    for name, _, end in reversed(stages):                       # the last stage before the farm whose record names a version per shot
        rec = _read(run / 'stage' / (name + '.json'), {}) or {} if end and name[:1] < '6' else {}
        for got in (rec.get('final'), rec.get('shots')):        # (`final`: the versions that go on after a lock was reopened)
            got = got['shots'] if isinstance(got, dict) and isinstance(got.get('shots'), dict) else got
            if isinstance(got, dict) and any(isinstance(f, dict) and f.get('version') in locks for f in got.values()):
                final, final_stage, shots = rec, name, got
                break
        if final_stage:
            break
    for sid, f in shots.items() if isinstance(shots, dict) else ():
        v = f.get('version') if isinstance(f, dict) else None
        if v in locks:
            elected[sid] = (v, fingerprint([v, locks[v]['is'], f.get('election'), f.get('fix_proof')]))
            recs.append(record('shot:' + sid, elected[sid][1],
                               [edge(locks[v]['id'], locks[v]['is'], None, 'record'), edge('stage:' + final_stage, sha(run / 'stage' / (final_stage + '.json')), None, 'record')],
                               'chosen', by='stage/%s.json' % final_stage, stage=final_stage, at=final.get('_end')))
    plan = _read(run / 'farm' / 'plan.json', {}) or {}
    farm = _read(run / 'stage' / '6-farm.json', {}) or {}
    cost = {}
    for p in (run / 'farm' / 'records').glob('*.jsonl') if (run / 'farm' / 'records').is_dir() else ():
        try:
            lines = p.read_text().splitlines()
        except OSError:
            continue
        for line in lines:
            try:
                x = json.loads(line)
            except ValueError:
                continue
            if x.get('published') and not x.get('handle'):
                c = cost.setdefault(x.get('shot'), [0, 0.0])
                c[0] += 1
                c[1] += float(x.get('total_s') or x.get('render_s') or 0)
    frames = {}
    for gi, g in enumerate(plan.get('groups') or []):
        sid, want = g.get('sid'), g.get('sha256', g.get('blend_sha256'))
        rows, other = [], set()
        for f in g.get('pick') or range(1, int(g.get('frames') or 0) + 1):
            rec = _read(run / 'farm' / 'out' / ('%04d.json' % (1000 * (gi + 1) + f)))
            if isinstance(rec, dict):
                rows.append([1000 * (gi + 1) + f, rec.get('sha256')])
                if rec.get('blend_sha256') != want and not rec.get('adopted_from'):
                    other.add(str(rec.get('blend_sha256'))[:16])
        lock = by_blend.get(want)
        m = re.search(r'/s/([^/]+)/', str(g.get('blend')))
        if lock is not None:
            frm = [edge(lock['id'], want, None, 'record')]
        elif m and m.group(1) in tasks and tasks[m.group(1)]['id'].startswith('lock:'):     # the plan names another file than this lock saved
            frm = [edge(tasks[m.group(1)]['id'], want or 'unrecorded', None, 'record')]
        elif m and m.group(1) in tasks:                         # a finish of a lock: the task that saved the file, by its place
            frm = [edge(tasks[m.group(1)]['id'], tasks[m.group(1)]['is'], None, 'path')]
        else:
            frm = [edge('lock:' + str(g.get('version')), want or 'unrecorded', None, 'record')]
        if sid in elected and elected[sid][0] == g.get('version'):      # the election that sent this version to the farm
            frm.append(edge('shot:' + sid, elected[sid][1], None, 'record'))
        n, secs = cost.get(sid, [0, 0.0])
        rec = record('frames:%s' % sid, fingerprint(rows), frm, 'derived', by='farm', stage='6-farm',
                     at=farm.get('_end') or plan.get('created'), cost=dict(frames=n or len(rows), frame_gpu_h=round(secs / 3600, 4), minutes=round((farm.get('wall_min') or 0), 2)),
                     mixed='frames of %d other file(s) than the plan\'s: %s' % (len(other), ', '.join(sorted(other))) if other else None)
        frames[sid] = rec
        recs.append(rec)
    film = _read(run / 'stage' / '7-film.json', {}) or {}
    snd = None
    follow = film.get('sound_follow') if isinstance(film.get('sound_follow'), dict) else None
    inputs = _read(run / 'soundlane' / 'in' / 'inputs.json')
    if isinstance(inputs, dict) and follow and follow.get('state') == 'published':
        frm = {}
        v, same = _which(named, _seen_pin(inputs))
        if same:                                                # the version of the data its frozen inputs are, whichever is current now
            frm['data'] = edge(v['id'] if v else 'data', v['is'] if v else fingerprint(_seen_pin(inputs)), same, 'hash')
        for s in (_read(run / 'soundlane' / 'in' / 'picture.json', {}) or {}).get('shots') or []:
            if s.get('version') in locks:
                frm[locks[s['version']]['id']] = edge(locks[s['version']]['id'], locks[s['version']]['is'], None, 'record')
        take = follow.get('take') or {}
        for name in (take.get('session'), 'sndgen_%s%s' % (take.get('cand'), take.get('n')), 'sndchk_%s%s' % (take.get('cand'), take.get('n'))):
            if name in tasks:
                frm[tasks[name]['id']] = edge(tasks[name]['id'], tasks[name]['is'], None, 'record')
        snd = record('sound', fingerprint(follow.get('files') or {}), frm.values(), 'derived', by='soundlane', stage='7-film', at=follow.get('decided'),
                     parts={'inputs.json': follow.get('inputs')} if follow.get('inputs') else None)
        recs.append(snd)
    for name, f in (film.get('files') or {}).items():
        digest = (film.get('follow_outputs') or {}).get(name)
        if not digest:                                          # the identity of a master is its file, never what it was made from
            try:
                digest = sha(run / 'film' / name)
            except OSError:
                digest = fingerprint([name, film.get('_end')])
        frm = [edge(r['id'], r['is'], None, 'record') for r in frames.values()] + ([edge('sound', snd['is'], None, 'record')] if snd else [])
        recs.append(record('master:' + name, digest, frm, 'derived', by='7-film', stage='7-film',
                           at=film.get('_end'), cost=dict(minutes=round(float((f or {}).get('seconds') or 0) / 60, 2))))
    state, spec = _read(run / 'proof' / 'state.json'), _read(run / 'proof' / 'SPEC.json', {}) or {}
    if isinstance(state, dict) and state.get('state') == 'done':
        frm = {}
        read = state.get('bytes') or {}
        v, same = _which(named, read)
        if same:                                                # the version of the data whose bytes it read
            frm['data'] = edge(v['id'] if v else 'data', v['is'] if v else fingerprint(read), same, 'hash')
        for s in spec.get('shots') or []:
            for key in ('blend', 'check'):
                m = re.search(r'(?:^|/)s/(lock_[^/]+)/', str((s or {}).get(key) or ''))
                if m and m.group(1)[5:] in locks:
                    frm[locks[m.group(1)[5:]]['id']] = edge(locks[m.group(1)[5:]]['id'], locks[m.group(1)[5:]]['is'], None, 'path')
            if (s or {}).get('id') in frames:
                frm[frames[s['id']]['id']] = edge(frames[s['id']]['id'], frames[s['id']]['is'], None, 'path')
        m = Path(str(spec.get('film') or '')).name
        master = next((r for r in recs if r['id'] == 'master:' + m), None)
        if master:
            frm[master['id']] = edge(master['id'], master['is'], None, 'path')
        if 'proof_scene' in tasks:
            frm[tasks['proof_scene']['id']] = edge(tasks['proof_scene']['id'], tasks['proof_scene']['is'], None, 'record')
        recs.append(record('proof', fingerprint([read, state.get('ok'), state.get('tests'), state.get('failed')]), frm.values(), 'derived',
                           by=str(state.get('task')), stage='7-film', at=tasks['proof_scene']['end'] if 'proof_scene' in tasks else None,
                           cost=dict(minutes=round(float(state.get('seconds') or 0) / 60, 2)) if 'proof_scene' not in tasks else None))
    for d in sorted((run / 'variants').glob('*/variant.json')) if (run / 'variants').is_dir() else ():
        var = _read(d, {}) or {}
        frm, gpu_h = {}, float(((var.get('farm') or {}).get('gpu_hours')) or 0)
        for s in var.get('shots') or []:
            lock = by_blend.get(((s or {}).get('source') or {}).get('sha256'))
            if lock:
                frm[lock['id']] = edge(lock['id'], lock['is'], None, 'record')
        cur = named.current('data')
        if cur and frm:
            frm['data'] = edge('data', cur['is'], None, 'record')
        mins = sum((float(x['end']) - float(x['start'])) / 60 for x in (_read(p, {}) or {} for p in (d.parent / 'q' / 'done').glob('*.json'))
                   if isinstance(x.get('start'), (int, float)) and isinstance(x.get('end'), (int, float)))
        recs.append(record('variant:' + d.parent.name, fingerprint([var.get('made'), var.get('shots')]), frm.values(), 'derived', by='variants/' + d.parent.name,
                           at=var.get('written') if isinstance(var.get('written'), (int, float)) else None,
                           cost=dict(frames=int((var.get('farm') or {}).get('frames') or 0), frame_gpu_h=round(gpu_h, 4), minutes=round(mins, 2), task=True)))
    return recs


# ---------------------------------------------------------------- the log of a run (config `deps`)
def on(cfg):
    return bool((cfg or {}).get('deps'))


def load(run):
    """The lines of RUN/deps/log.jsonl as a Graph (empty without the file). A line that cannot be read is left out."""
    g = Graph()
    try:
        lines = (Path(run) / LOG).read_text().splitlines()
    except OSError:
        return g
    for line in lines:
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if isinstance(rec, dict) and isinstance(rec.get('id'), str) and isinstance(rec.get('from'), list) and rec.get('class') in CLASSES:
            for e in rec['from']:                               # a link written without a version names the one that was
                if e.get('is') is None:                         # current when the line was written: the last one above it
                    cur = g.current(e['id'])
                    e['is'] = cur['is'] if cur else 'unrecorded'
            g.add(rec)
    return g


def note(run, rec):
    """Append one version of a result to the log of a run (a line, written whole). The caller made it with record()."""
    rec = record(rec['id'], rec['is'], rec.get('from', ()), rec.get('class', 'derived'), **{k: v for k, v in rec.items() if k not in ('v', 'id', 'is', 'from', 'class')})
    p = Path(run) / LOG
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, 'a') as f:
        f.write(json.dumps(rec, sort_keys=True) + '\n')
    return rec


def kept_check(g, rid, slot, checked_by=()):
    """THE ONE CHECK every decision to keep an author's work passes, on either ground and whoever asks (carry(),
    settle(), a gate): is there a result that a program made from this version of the work `rid` (recorded links,
    through no other session) whose own check record holds for the version of `slot` that is in use (checked():
    the record names that version, the rules that hold the file to it held, no rule failed that held for the same
    making on the earlier version)? (the check, with `is`: the identity of the result that was checked, None) or
    (None, the reason in words). checked_by: the results the caller means (a lock by its id or by its task's name);
    where it names results of the record only those count, else the record looks for itself, the result made
    last first (the gate names the lock that goes on: a decision checked by a result that does not go on does not
    stand, film_stale()). A statement of the author never outweighs a rule that failed: no ground is recorded
    without this check.
    For an ORIGIN (an author from whose work the work of an author that goes on descends, origins(): the candidate
    a fix was made from) no program made anything from its own work on the version in use; what stands for it is
    the result a program made from the work that descends from it (`through`: that author). The check is the
    same one, on the same result."""
    cur = g.current(rid)
    if cur is None or g.current(slot) is None:
        return None, 'the record has no %s' % (rid if cur is None else slot)
    named = [c if g.current(c) or not c.startswith('lock_') else 'lock:' + c[5:] for c in map(str, checked_by or ())]
    failed = other = None                                       # (the reason given is that of the result made last that was made from this work)
    for c in [c for c in named if g.current(c)] or sorted((i for i in g.ids() if g.current(i).get('check')), key=lambda i: -(g.current(i).get('at') or 0)):
        rec = g.current(c)
        via = None if rec['class'] != 'derived' or _by_programs(g, rec, cur) else next((a['id'] for a in _authors_of(g, rec) if _descends(g, a, cur)), None)
        if rec['class'] != 'derived' or not (via or _by_programs(g, rec, cur)):
            other = other or '%s was not made by a program from the work of %s, nor from work that descends from it' % (c, rid)
            continue
        chk, no = checked(g, c, slot)
        if chk:
            return dict(chk, **{'is': rec['is']}, **({'through': via} if via else {})), None
        failed = failed or no
    return None, failed or other or 'no result with a check record was made from the work of %s on the version of %s in use' % (rid, slot)


def carry(run, rid, by, why, checked_by=(), g=None, cfg=None, about=None, shown=(), ground=None, statement=None):
    """Keep a result as it is although what it was made from has changed: a decision, with a name behind it. The new
    line has the identity of the old one, names the current version of the inputs the decision is about, and says
    under `carried` who decided, why, what checked the result against the new input, and (`was`) each input with the
    version the result was made from and the version the decision was made for (`now`: a version that comes later
    is not covered, the result is then stale again). Without this line film_stale() counts the result as stale.
    about: the inputs the decision is about (their ids; None: every input that has a later version the result did not
    itself make: a session that rewrote a file of the set is not 'kept' against the set it rewrote). shown: rows of
    film_stale() about this result as a session (what it was shown that stands on a replaced version): the decision
    covers them as well, also for a session that was given no file of the replaced version itself.
    ground: on what the work is kept (GROUNDS):
      statement    the author was asked again on the version in use and said that nothing in its work depends on
                   what changed. statement=dict(by: the session that answered, says: its words, record: where the
                   answer lies in the run) is required. It is the author's statement, no verification; the film
                   check lists the row as carried
      unverified   (the default) the author was not asked: the film check lists the row as unverified, a finding
                   the delivery must leave (findings())
    THIS IS THE ONE DOOR, and it has one check for both grounds (kept_check()): for every input the decision keeps
    the work against, a result a program made from this work on the version in use must hold its own check record
    for that version. Where it does not (a rule failed that held before, the record names another version, no such
    result), NOTHING is written and None is returned: the result goes on failing the film check, and
    kept_check() says why. A statement never outweighs a rule that failed. The line names the result that checked
    it and that result's identity (`check`: result, is, record, rules ...): when that result is made again the
    decision is for something that is no longer in use (film_stale(): `check_lapsed`), and this call, made again,
    asks the check again on what is in use and writes the line anew, or writes nothing.
    A decision of ground `unverified` for the version in use can be replaced by a statement later (a new line); a
    statement is not taken back by a later call without one.
    Only what an AUTHOR wrote can be kept: for a result a program made (it is made again), a judgement (the seat
    looks again) or a choice (it is decided again) nothing is written and None is returned; the result goes on
    failing the film check. And only against what the author did not write itself: for the session that WROTE the
    version in use (_wrote()) nothing is kept about that input, whatever `about` and `shown` name: its work is not
    from before the change.
    Returns the line, or None when nothing was written (nothing to decide, or the check does not hold)."""
    if cfg is not None and not on(cfg):                         # (a run that keeps no record: nothing is written)
        return None
    g = g or graph(run)
    cur = g.current(rid)
    if cur is None:
        raise ValueError('no result %s in the record of %s' % (rid, run))
    if not str(by).strip() or not str(why).strip():
        raise ValueError('a result is carried by somebody, for a reason')
    if cur['class'] != 'authored':
        return None
    ground = ground or ('statement' if statement else 'unverified')
    if ground not in GROUNDS:
        raise ValueError('a result is kept on one of %s, not on %r' % (', '.join(GROUNDS), ground))
    if ground == 'statement' and not (isinstance(statement, dict) and str(statement.get('by') or '').strip() and str(statement.get('says') or '').strip()):
        raise ValueError('a statement names who made it and what was said (statement=dict(by, says, record))')
    before = cur.get('carried') or {}
    was, frm, new = list(before.get('was') or []), [], 0
    for e in cur['from']:
        now = g.current(e['id'])
        if now is not None and now['is'] != e['is'] and not _wrote(g, cur, e) and (e['id'] in about if about is not None else not _succeeds(g, cur, e)):
            was.append({'id': e['id'], 'is': e['is'], 'now': now['is']})
            e, new = dict(e, **{'is': now['is']}), new + 1
        frm.append(e)
    for r in shown:
        now = g.current(r.get('on')) if isinstance(r.get('on'), str) else None
        if (r.get('result') == rid and now is not None and r.get('state') != 'made' and not _wrote(g, cur, {'id': r['on'], 'is': r.get('built_from')})
                and not any(w.get('id') == r['on'] and w.get('now') == now['is'] for w in was)):
            was.append({'id': r['on'], 'is': r.get('built_from'), 'now': now['is'], 'shown': list(r.get('shown') or [])})
            new += 1
    live = sorted({w['id'] for w in was if isinstance(w.get('id'), str) and (g.current(w['id']) or {}).get('is') == w.get('now')})    # what the decision is about, as in use
    if not live:
        return None
    if not new and before.get('ground') == 'statement' and ground != 'statement':       # (the statement that is recorded for these versions stays)
        ground, statement = 'statement', before.get('statement')
    ties = []
    for slot in live:                                           # the one check, for either ground, on what is in use now
        chk, no = kept_check(g, rid, slot, checked_by)
        if no:
            return None
        ties.append(chk)
    old = before.get('check') if isinstance(before.get('check'), dict) else {}
    late = ground == 'statement' and before.get('ground') != 'statement'        # (the author's answer came after the decision for the version in use)
    again = (old.get('result'), old.get('is')) != (ties[0]['result'], ties[0]['is'])     # (what checked the decision was made again, and holds again)
    if not new and not late and not again:
        return None
    return note(run, dict(cur, **{'from': frm}, carried=dict(by=str(by), why=str(why), checked_by=sorted({t['result'] for t in ties}), was=was, at=time.time(), ground=ground,
                                                             check=ties[0], **({'statement': dict(statement)} if ground == 'statement' else {}))))


def assembled(run, path, frm, cfg=None, by='scheduler'):
    """For whoever puts a file of the run together from other files of the run (a crop cut from a lock's picture, a
    sheet of frames, a review text made of the seats' answers): one line that says which, with the digests of both.
    A task that is then given the file is linked to what the file was made from (a judgement to the exact picture
    of the exact version it judged). path: inside the run, also a file of the plan or the set (hand/, set/: that
    file of the folder is then known to be made from these). frm: the files it was made from; one that lies outside
    the run (the install) is no result of the run and adds no link, nor does one that is not there: with none
    inside, the file is recorded as made from nothing of the run. A file that is written in several steps (a note
    that gets a paragraph per pass that won) is said after each step with EVERYTHING it holds by then: the line of
    the last step is the one that matches its bytes. cfg: the run's config (nothing is written unless it has
    `deps`); None: always. Never raises."""
    if cfg is not None and not on(cfg):
        return None
    try:
        root = Path(run).resolve()
        rel = str(Path(path).resolve().relative_to(root))
        edges = {}
        for src in frm:
            q = Path(src).resolve()
            if root not in q.parents or not q.is_file():        # a file of the install, or of no run: no result of this run; a file that is
                continue                                        # not there (a session that left no notes) adds no link and stops nothing
            rid, part = _slot(root, str(q.relative_to(root)))
            if not rid:
                continue
            ident = None
            if rid.startswith(('task:', 'lock:')):
                name = ('lock_' if rid.startswith('lock:') else '') + rid.split(':', 1)[1]
                done = _read(root / 'q' / 'done' / (name + '.json'), {}) or {}
                chk = _read(q.parents[len(Path(part).parts) - 1] / 'out' / 'check' / 'check.json', {}) if part and rid.startswith('lock:') else {}
                ident = (chk or {}).get('blend_sha256') if rid.startswith('lock:') else None
                ident = ident or fingerprint([done.get('question') or (_read(root / 'tasks' / (name + '.json'), {}) or {}).get('question'), done.get('generation')])
            e = edges.setdefault(rid, edge(rid, ident, None, 'record'))
            if part:
                e['parts'] = sorted(set(e.get('parts', [])) | {part})
                e.setdefault('sha256', {})[part] = sha(q)
        return note(root, record('file:' + rel, sha(root / rel), edges.values(), 'derived', by=by, at=time.time()))
    except Exception:                                           # noqa: BLE001 (a record never stops the work it records)
        return None


def looked_at(g, rid):
    """What a judgement (or any result) was shown, as far as the record knows it for sure: [dict(result, version,
    basis, files {name it was given under: sha256}, parts)], the files the scheduler put together followed to what
    they were made from. For a closing record: which seat looked at which version, at which pictures."""
    out, todo, seen = [], [(g.current(rid), None)], set()
    while todo:
        rec, through = todo.pop()
        if rec is None or (rec['id'], rec['is']) in seen:
            continue
        seen.add((rec['id'], rec['is']))
        for e in rec['from']:
            if e.get('basis') == 'time':
                continue
            if e['id'].startswith('file:'):
                todo.append((g.version(e['id'], e['is']), e['id']))
                continue
            out.append(dict(result=e['id'], version=e.get('is'), basis=e.get('basis'), parts=e.get('parts') or [], through=through,
                            files=(rec.get('saw') or {}).get(e['id']) or e.get('sha256') or {}))
    return sorted(out, key=lambda r: (r['result'], str(r['through'])))


def data_parts(folder):
    """A version of the data as it lies in a folder (FOLDER/data/* and FOLDER/simulate.py, the files of a pin):
    ({part: sha256}, {channel part: the file it lies in}). The channels only where numpy is installed."""
    folder, parts, within = Path(folder), {}, {}
    for q in sorted((folder / 'data').rglob('*')) if (folder / 'data').is_dir() else ():
        if q.is_file() and '__pycache__' not in q.parts:
            parts['data/' + str(q.relative_to(folder / 'data'))] = sha(q)
    if (folder / 'simulate.py').is_file():
        parts['simulate.py'] = sha(folder / 'simulate.py')
    for k, v in _channels(folder / 'data').items():
        parts[k], within[k] = v, 'data/channels.npz'
    return parts, within


def changed(before, after):
    """The parts of a result that differ between two versions of it ({part: sha256} each), for invalid():
    invalid(g, {'data': changed(g.current('data')['parts'], data_parts(trial)[0])})."""
    return sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))


def data_diff(before, after):
    """What moved between two versions of the data (folders as for data_parts), in numbers a program can hold a
    kept result to: per channel whether it changed, the largest difference, and its extent (least and greatest
    value of every column) before and after; the events that came, went or moved. None without numpy."""
    try:
        import numpy as np
    except Exception:
        return None
    out = dict(channels={}, events=dict(before=0, after=0, came=[], went=[], moved_s=0.0))
    try:
        a, b = np.load(str(Path(before) / 'data' / 'channels.npz'), allow_pickle=False), np.load(str(Path(after) / 'data' / 'channels.npz'), allow_pickle=False)
    except Exception:
        return None
    with a, b:
        for k in sorted(set(a.files) | set(b.files)):
            if k not in a.files or k not in b.files:
                out['channels'][k] = dict(changed=True, only='after' if k in b.files else 'before')
                continue
            x, y = np.asarray(a[k], dtype=float), np.asarray(b[k], dtype=float)
            ext = lambda v: [np.min(v.reshape(len(v), -1), axis=0).tolist(), np.max(v.reshape(len(v), -1), axis=0).tolist()] if v.ndim and len(v) else [[float(v)], [float(v)]] if not v.ndim else [[], []]
            row = dict(changed=x.shape != y.shape or not np.array_equal(x, y), shape=[list(x.shape), list(y.shape)], extent_before=ext(x), extent_after=ext(y))
            row['largest'] = float(np.max(np.abs(x - y))) if x.shape == y.shape and x.size else None
            row['extent_moved'] = float(max([abs(p - q) for u, v in zip(row['extent_before'], row['extent_after']) for p, q in zip(u, v)] or [0.0])) \
                if len(row['extent_before'][0]) == len(row['extent_after'][0]) else None
            out['channels'][k] = row

    def events(folder):
        rows = []
        try:
            for line in (Path(folder) / 'data' / 'events.jsonl').read_text().splitlines():
                if line.strip():
                    rows.append(json.loads(line))
        except (OSError, ValueError):
            pass
        return rows
    ea, eb = events(before), events(after)
    out['events'].update(before=len(ea), after=len(eb))
    kinds = lambda rows: {k: [float(r.get('t') or 0) for r in rows if r.get('kind') == k] for k in {r.get('kind') for r in rows}}
    ka, kb = kinds(ea), kinds(eb)
    for k in sorted(set(ka) | set(kb), key=str):
        ta, tb = ka.get(k, []), kb.get(k, [])
        if len(tb) > len(ta):
            out['events']['came'].append([k, len(tb) - len(ta)])
        if len(ta) > len(tb):
            out['events']['went'].append([k, len(ta) - len(tb)])
        out['events']['moved_s'] = max([out['events']['moved_s']] + [abs(p - q) for p, q in zip(ta, tb)])
    return out


READS = (r'channels\.load\(', r'\b(np|numpy)\.load\(', r'channels\.npz', r'events\.jsonl', r'META\.json', r'\.events\(',
         r'channels\.(bake|bake_pose|readback|at|resample)\(', r'^\s*(import|from)\s+simulate\b')      # a program reads the data itself


def reads(text):
    """The lines of a program that read the data themselves (kit/channels.py: load, bake ...; the files by name; the
    simulation as a module), [(line number, the line)]. A module without one meets the data only through what the
    contract binds (build.py): made again on new data, it follows the new data."""
    return [(i, line.strip()[:160]) for i, line in enumerate(text.splitlines(), 1)
            if not line.lstrip().startswith('#') and any(re.search(pat, line) for pat in READS)]


def to_verify(run, g, rows):
    """The authors of `rows` (of invalid()) who had the change in view, each with what a program can say about
    whether its work must be written again: [dict(result, by, stage, sure, minutes, wrote, reads, feeds, how, given,
    shown, ask)].
      wrote   the programs it left that it was not given (by their bytes)
      reads   the lines of those that read the data themselves: [file, line number, line]
      feeds   the results made from its work that the change makes stale (they are made again in any case; with `?`
              where the link is only assumed from the order of events)
      how     `by program`: it wrote programs and none reads the data itself: make what it feeds again on the new
              version; the rules of those results decide, no session.  `compare`: its programs read the data
              themselves (sizes, places or moments taken from it): hold the lines to data_diff() (did the channels,
              extents, events it reads move?), a session only where they did.  `by eye`: it left no program (a plan,
              a text): the events and values its text names are compared (data_diff), else a seat looks.
      given   the parts of what changed that the session was given itself (the row's `because`)
      shown   the stale results it was shown or worked from (the row's `via`)
      ask     True for every author the record is sure of: `how` is what programs can say of its PROGRAMS, none of
              it is evidence about what the session took from what it saw. Before its work is kept on the new
              version the author is asked again (told what changed: data_diff()); it writes again, or its
              statement is the record (carry(ground='statement')); an author who cannot be asked is kept
              unverified, with a finding (settle()).
    Reads the run (the authors' folders); writes nothing."""
    run, out = Path(run), []
    stale = {r['result'] for r in rows if r['state'] == 'stale'}
    for row in rows:
        if row['state'] != 'in view':
            continue
        rec = g.current(row['result'])
        name = rec.get('by') or ''
        done = _read(run / 'q' / 'done' / (name + '.json'), {}) or {}
        folder = run / 's' / name / str(done.get('generation') or 'work') / 'out'
        given = set((_read(run / 's' / name / 'attachments.json', {}) or {}).values())
        wrote, hits = [], []
        for q in sorted(folder.rglob('*.py')) if folder.is_dir() else ():
            try:
                if '__pycache__' in q.parts or sha(q) in given:
                    continue
                rel = str(q.relative_to(folder))
                wrote.append(rel)
                hits += [[rel, n, line] for n, line in reads(q.read_text(errors='replace'))]
            except OSError:
                continue
        feeds = sorted(i for i in stale if any(e['id'] == row['result'] and e.get('basis') != 'time' for e in g.current(i)['from'])) or \
            sorted(i + '?' for i in stale if any(e['id'] == row['result'] for e in g.current(i)['from']) and not i.startswith('stage:'))
        out.append(dict(result=row['result'], by=name, stage=rec.get('stage'), sure=row.get('sure', True), minutes=(rec.get('cost') or {}).get('minutes'),
                        wrote=wrote, reads=hits, feeds=feeds, how='by eye' if not wrote else 'compare' if hits else 'by program',
                        given=list(row.get('because') or []), shown=list(row.get('via') or []), ask=bool(row.get('sure', True))))
    return out


def _twins(g, rec, slot):
    """The results with a check record that are the same making as `rec` on another version of `slot`: made from the
    same versions of everything else (the lock of the same module and set on the earlier data)."""
    rest = lambda r: {(e['id'], e.get('is')) for e in r['from'] if e['id'] != slot and e.get('basis') != 'time'}
    mine = rest(rec)
    return [v for i in g.ids() for v in g.versions[i] if v is not rec and v.get('check') and (v['id'], v['is']) != (rec['id'], rec['is'])
            and rest(v) == mine and any(e['id'] == slot for e in v['from'])]


def checked(g, rid, slot):
    """Was the result `rid` (a lock) checked against the version of `slot` (the data) that is in use, and by which
    check? (dict(result, record, version, rules, seen_by), None) when its check record names that version, its
    rules that hold the file to the data (RULES) held, and no rule failed that held for the same making on the
    earlier version (_twins(); without one: no rule failed at all). Else (None, the reason in words). seen_by: the
    seats that were given something of this version of the result since (recorded links), [] when none has looked."""
    rec, cur = g.current(rid), g.current(slot)
    chk = (rec or {}).get('check')
    if not chk or cur is None:
        return None, '%s has no check record' % rid
    if not chk.get('held') or chk['held'][1] != cur['is']:
        return None, 'the check record of %s names %s' % (rid, 'another version of %s than the one in use' % slot if chk.get('held') else 'no version of %s' % slot)
    miss = [k for k in RULES if k not in (chk.get('rules') or ())]
    if miss:
        return None, 'the check record of %s does not say that %s held on the version in use' % (rid, ', '.join(miss))
    before = _twins(g, rec, slot)
    new = sorted(set(chk.get('failed') or ()) - {k for v in before for k in v['check'].get('failed') or ()}) if before else sorted(chk.get('failed') or ())
    if new:
        return None, '%s failed %s on the version in use%s' % (rid, ', '.join(new), ' (%s held for %s on the earlier version)' % (
            'it' if len(new) == 1 else 'they', ', '.join(sorted({v['id'] for v in before}))) if before else '')
    seats = sorted(i for i in g.ids() if g.current(i)['class'] == 'judgement' and any(
        e['id'] == rid and e.get('is') == rec['is'] and e.get('basis') != 'time' for e in g.current(i)['from']))
    return dict(result=rid, record=chk.get('record'), version=cur['is'], rules=list(chk.get('rules') or ()), failed=list(chk.get('failed') or ()), seen_by=seats), None


def settle(run, roots, by, cfg=None, read=None, statements=None):
    """After a change of the data was kept and what it made stale was made again: record the decision about each
    author who wrote with the earlier version in view (the rows of film_stale() that name a session: it was given
    the files of that version, or shown a result made from it). roots: the results that go on (the elected shots,
    before the farm; None: the film).

    What a program can know is about PROGRAMS: that none of the author's programs reads the data itself
    (to_verify(): `by program`), and that the result a program made from its work on the version in use (the new
    lock) was checked against that version (checked(): its check record names the version, the rules that hold the
    file to the data held, no rule failed that held on the earlier version). It is no evidence about the SESSION: a
    number the author read off what it was shown and typed in is in no line that reads the data, and the lock made
    again holds its rules with it. So:
      - an author for whom `statements` has an answer (statements: {result: dict(by, says, record)}: the author
        was asked again on the version in use, told what changed, and said that nothing in its work depends on
        it) is kept on that statement (ground `statement`), if the lock made again from its work was checked as
        above. The statement is the record; nothing here calls it a verification;
      - an author who was not asked (no home, a refusal) is kept as what it is: ground `unverified`, if none of
        its programs reads the data and the lock was checked. The film may be made; the row is a finding
        (findings()) and the film check does not hold on it;
      - every other result on a replaced version is left for whoever decides, each row with the reason (`open`):
        an author whose programs read the data themselves and who was not asked, an author whose work failed a
        rule on the new version (a statement does not outweigh a failed rule), a judge (never carried: it looks
        again), a result nobody made again.
    Every line is written by carry(), the one door, which asks the one check (kept_check()) on what is in use at
    that moment. An author who was asked and wrote its work again has a new version made on the version in use:
    no row, nothing to decide. A decision of ground `unverified` that is already recorded is replaced when a
    statement comes, and a decision whose checking result was made again since (`check_lapsed`) is written anew,
    but only when the check, asked again on what is in use now, holds: where it does not, nothing is written, the
    row stays unverified and says why (`open`), also when the author's statement is at hand.
    Returns dict(carried=[the lines written], left=[the rows of film_stale() that still fail], listed=[the rows that
    do not fail], findings=[what the delivery must leave: findings()]). Writes with config deps only; without it
    everything is left. read: how the record is read (graph: the log and the run as it is; load: the log alone)."""
    carried, why, statements = [], {}, dict(statements or {})

    def near(g, r, slot):
        """The results a program made from the author's work on the version in use, on the way from what goes on to
        the author (the nearest first): what can have checked that work."""
        cur = g.current(slot)
        return [i for i in reversed(r['path'][:-1]) if g.current(i)['class'] == 'derived' and not g.current(i).get('folder') and any(
            e['id'] == slot and e.get('basis') != 'time' and e.get('is') == cur['is'] for e in g.current(i)['from'])]
    while True:
        g = (read or graph)(run)
        rows = film_stale(g, roots)
        new = None
        for r in rows:
            st = statements.get(r['result'])
            slots = [x for x in (r['on'] if isinstance(r.get('on'), list) else [r.get('on')]) if isinstance(x, str)]
            if r['state'] == 'unverified' and (st or r.get('check_lapsed')) and (r['result'], None) not in why:
                # the author's answer came after the decision, or what checked the decision was made again: the check is asked again on what is in use
                no = next((n for n in (kept_check(g, r['result'], x, near(g, r, x))[1] for x in slots) if n), None)
                if not no:
                    new = carry(run, r['result'], by, ('kept on the author\'s statement, which is no verification: %s said: %s. Before that: %s' % (
                        st.get('by'), st.get('says'), r.get('why'))) if st else str(r.get('why') or 'kept WITHOUT asking the author again'),
                        checked_by=[c for x in slots for c in near(g, r, x)], g=g, cfg=cfg, about=[], ground='statement' if st else None, statement=st)
                    if new:
                        break
                why[(r['result'], None)] = no or 'nothing was written'
                continue
            cur = g.current(r['on']) if isinstance(r.get('on'), str) else None
            if r['state'] != 'superseded' or r.get('class') != 'authored' or not cur or cur.get('kind') != 'data':
                continue
            made = near(g, r, r['on'])
            v = to_verify(run, g, [dict(result=r['result'], state='in view')])[0]
            chk, no = kept_check(g, r['result'], r['on'], made) if made else (None, 'no result that a program made from its work stands on the version in use')
            if not no and not st and v['how'] != 'by program':
                no = ('its own programs read the data (%s) and the author was not asked again: hold those lines to what changed, or ask' % ', '.join(
                    sorted({'%s:%d' % (f, n) for f, n, _ in v['reads']})[:4]) if v['reads'] else 'it left no program and the author was not asked again')
            why[(r['result'], r['on'])] = no
            if not no:
                facts = '%s%s was made from its work on the version in use, and its check record (%s) names that version with %s held%s; %s' % (
                    'none of its programs reads the data itself; ' if v['how'] == 'by program' else 'its own programs read the data (%s); ' % ', '.join(
                        sorted({'%s:%d' % (f, n) for f, n, _ in v['reads']})[:4]) if v['reads'] else '',
                    chk['result'], chk['record'], ', '.join(RULES), ' and no rule failed' if not chk['failed'] else
                    ' and no rule failed that held on the earlier version (%s failed there too)' % ', '.join(chk['failed']),
                    'seats that have looked at it since: %s' % ', '.join(chk['seen_by'][:8]) if chk['seen_by'] else 'no seat has looked at it yet')
                text = ('kept on the author\'s statement, which is no verification: %s said: %s. What programs say: %s' % (st.get('by'), st.get('says'), facts) if st else
                        'kept WITHOUT asking the author again: the session was shown the earlier version of %s (%s) and its work may hold values taken from it, '
                        'which no check looks for. What programs say: %s' % (r['on'], _saw(r), facts))
                new = carry(run, r['result'], by, text, checked_by=made, g=g, cfg=cfg, about=[r['on']], shown=[r] if r.get('shown') else (),
                            ground='statement' if st else 'unverified', statement=st)
                if new:
                    break
                why[(r['result'], r['on'])] = 'the decision could not be written'
        if not new:
            for r in rows:
                no = why.get((r['result'], r['on'])) if r['state'] == 'superseded' and isinstance(r.get('on'), str) else why.get((r['result'], None)) if r['state'] == 'unverified' else None
                if no:
                    r['open'] = no
            return dict(carried=carried, left=[r for r in rows if r['state'] in ('superseded', 'mixed')],
                        listed=[r for r in rows if r['state'] not in ('superseded', 'mixed')], findings=findings(rows))
        carried.append(new)


def _news(had, rec, current):
    """Does the log lack this version of a result? It does when it has no version of that identity, or when this is
    the current version of the run and the log's last line of the slot is another (the run went back to an earlier
    one). A version the log has stays as it was written: its line says what the result was made from WHEN it was
    made, and reading the run again later must not replace that by what is there now (a master whose frames were
    exchanged after the cut must go on naming the frames it was cut from)."""
    old = had.version(rec['id'], rec['is'])
    if old is None:
        return True
    if old.get('carried'):
        return False
    return bool(current) and had.current(rec['id'])['is'] != rec['is']


def refresh(run, stage=None, hashed=True, log=None):
    """Read the run again and append what is new to its log: a result the log does not have, or has in another
    version. With `hashed` the files of every task that is new to the log are read for their digests (once: the log
    keeps them). Called when a stage ends (stage_end) and after anything that makes results outside a stage."""
    run, began = Path(run), time.time()
    had = load(run)
    outs = {r['by']: r['outs'] for r in had.records() if isinstance(r.get('outs'), dict) and r.get('by')}
    if hashed:
        for n, t in _read_tasks(run).items():
            if t['good'] and n not in outs:
                outs[n] = manifest(t['out'])
    now = derive(run, outs, known=had)
    new = []
    for rid in now.ids():
        for rec in now.versions[rid]:
            if stage and not rec.get('stage'):
                rec = dict(rec, stage=stage)
            if _news(had, rec, rec is now.current(rid)):
                new.append(note(run, rec))
                had.add(rec)
    if log:                                                     # (with the seconds it took: what the record costs is in every run's log)
        log('deps: %d result(s) recorded%s in %.1f s' % (len(new), ' at the end of ' + stage if stage else '', time.time() - began))
    return new


def stage_end(run, name, cfg, log=None):
    """For lib.stage(): the results of the stage that has just ended go into the log, and the film check is made on
    what the run hands out then (_made()). A record never stops the work it records: whatever goes wrong here is
    said in the log of the scheduler AND in the delivery, and the scene goes on."""
    if not on(cfg):
        return None
    return _made(run, name, 'at the end of stage %s' % name, log)


def after_change(run, what, cfg, log=None):
    """For whoever KEEPS a change of an upstream result after the last stage end that will come (the gate of a round
    that reopened the data: at the moment the round is kept; a tool that exchanges a result of a finished run): the
    record is made again and the film check with it, exactly as at a stage end, so that the last record of the film
    check (RUN/deps/film.json, the delivery's sentences) is never older than the last change. what: the change in
    words (it is named in the log and in film.json: `after`). Returns the lines written, None without the key or
    when the record failed (then the delivery says that the check was not made)."""
    if not on(cfg):
        return None
    return _made(run, None, 'after %s' % (str(what).strip() or 'a change'), log)


UNMADE = 'stale_unmade'                                         # the delivery's key for "the film check was not made"
ASSUMED = 'stale_assumed'                                       # ... and for "the film may be made of a result on a replaced version"


def _made(run, stage, when, log):
    """The body of stage_end() and after_change(): the record (refresh()), the film check on what the run hands out
    (RUN/deps/film.json) and its sentences in the delivery (_tell()). When any of it fails, the delivery says so in
    a sentence of its own (the lack UNMADE: "the check of what the film is made of was not made: <why>"): a film
    never goes out on a check that did not happen without that being said. The sentence is taken back by the next
    call that succeeds (the record is made from the whole run each time: what one call missed the next one has)."""
    new = why = None
    try:
        new = refresh(run, stage=stage, log=log)
        g = load(run)
        if handed(g):                                           # there is a film, or frames for one: is anything in it made from a replaced version?
            res = proof_result(g, handed(g))
            (Path(run) / 'deps' / 'film.json').write_text(json.dumps(dict(res, stage=stage, after=None if stage else when, at=time.time()), indent=1, sort_keys=True))
            if log:
                log('deps: NOTHING STALE IN THE FILM (%s): %s. %s' % (when, res['verdict_says'], res['says']))
            try:
                _tell(run, res)
            except Exception as e:                              # noqa: BLE001 (the results are recorded; only the delivery's sentence is missing)
                why = 'it was made %s (%s) but the delivery record was NOT told of it: %r' % (when, res['verdict_says'], e)
    except Exception as e:                                      # noqa: BLE001 (see above)
        new, why = None, 'the results of the run were not recorded %s: %r' % (when, e)
    try:
        import deliver
        if why:
            deliver.lack(UNMADE, 'the check of what the film is made of was not made: ' + why,
                         'nothing stale in the film is neither said nor denied for this run: the dependency record failed. See sched.log.', where=Path(run) / 'film')
        else:
            deliver.have(UNMADE, where=Path(run) / 'film')
    except Exception as e:                                      # noqa: BLE001 (the delivery record itself cannot be written: the log is all that is left)
        why = '%s; and the delivery could not be told that: %r' % (why or 'the delivery record could not be read', e)
    if why and log:
        log('deps: THE CHECK OF WHAT THE FILM IS MADE OF WAS NOT MADE: %s' % why)
    return new


def _gate(run):
    """The record of a gate that ASKED, for the version of the data in use: RUN/reopen/gate.json (lanework/reopen.py
    writes it before the farm of a scene whose data was reopened) when the dependency record was checked there, the
    record has a verdict of it (VERDICTS) and names the version of the data that is in use
    (RUN/data/choice.json). (the record, None), else (None, why it is none). A gate that wrote no verdict (an
    earlier one, which keeps a round and asks nobody) is none: by its own record, not by a config key."""
    rec = _read(Path(run) / 'reopen' / 'gate.json')
    if not isinstance(rec, dict):
        return None, 'no gate of a round has a record in this run'
    if not rec.get('checked') or rec.get('verdict') not in VERDICTS:
        return None, 'the record of the gate (reopen/gate.json) has no verdict of the dependency record'
    now = (_read(Path(run) / 'data' / 'choice.json', {}) or {}).get('version')
    if now is None or rec.get('version') != now:
        return None, 'the record of the gate (reopen/gate.json) is for version %s of the data; version %s is in use' % (rec.get('version'), now)
    return rec, None


def _tell(run, res):
    """The delivery is told by the record itself, whoever else reads the answer or does not (RUN/film/delivery.json,
    the door of filmwork/deliver.py). What is said, and where, follows from who else has said it:
      - a result on a replaced version is in the film (verdict `stale`): the sentence is the delivery's lack `stale`
        and stands in the scene's last line, always;
      - an author was kept without being asked again (verdict `findings`) and NO gate asked (_gate(): the run has
        no gate record with a verdict for the version in use): the same, lack `stale`. This is what makes a tree
        whose gate does not read the verdict safe by itself;
      - a gate asked and left a finding in the ledger for the same author (its record: the row of the author in
        `listed` names the ledger item, `left`): the ledger's finding is the one of record. The film check's answer
        is then the entry `stale` of delivery.json BESIDE `lacks` (told_by `gate`; `authors`: those both name, `of`:
        the ledger item of each; `ledger`: EVERY item the gate left, also one it tied to no row of the record):
        no lack of its own, not counted in the last line, so the matter is said once;
      - a gate asked and the two do not name the same authors: the difference is the lack `stale` (who is named by
        the film check alone, who by the gate alone). That is a fault of how the parts were put together and is
        never swallowed; what both name stays told by the gate.
    What the record CANNOT TELL and what is a class of its own is carried by the delivery as well, and no failure is
    made of either:
      - results on a replaced version reached only through an assumed link (res['assumed']): the entry `stale`
        beside `lacks` has the verdict (`holds?` when nothing else is the matter) and the count with the names
        (`assumed`: n, stage, maker). Where the film MAY be made of one (kind `maker`) the delivery says it in its
        last line too (the lack ASSUMED); the list of a stage's tasks (kind `stage`) is no way into the film and
        stays in the entry;
      - choices made on pictures of a version replaced since (res['choices']): in the entry `stale`, with the
        count, the seats, the pictures and what was replaced. No lack: nothing is missing from the film; whether
        such a choice is made again is the owner's decision.
    A film on which the check holds, with no finding of a gate left over and nothing of the above, has neither
    entry nor lack (what an earlier stage end wrote is taken back)."""
    import deliver
    where, what, more, note = Path(run) / 'film', None, {}, None
    far, picks = res.get('assumed') or dict(n=0, stage=[], maker=[]), res.get('choices') or dict(n=0)
    if res['verdict'] == 'stale':
        bad = [r for r in res['rows'] if r['state'] in ('superseded', 'mixed')]
        what = 'the film holds %d result(s) made from a version that was replaced and not made again (%s)' % (
            len(bad), ', '.join(sorted({r['result'] for r in bad})[:6]))
    else:
        gate, _ = _gate(run)
        mine = sorted({f['result'] for f in res['findings']})
        if gate is None:
            what = mine and 'nothing stale in the film is NOT VERIFIED: %d author(s) who saw a version that was replaced were kept without being asked again (%s)' % (
                len(mine), ', '.join(mine[:6]))
        else:
            ids = {r['result']: r['left'] for r in gate.get('listed') or [] if isinstance(r, dict) and isinstance(r.get('result'), str) and r.get('left')}
            both, alone, theirs = sorted(set(mine) & set(ids)), sorted(set(mine) - set(ids)), sorted(set(ids) - set(mine))
            every = sorted({i for i in gate.get('left') or [] if isinstance(i, str)} | set(ids.values()))       # every ledger item the gate left, complete
            if every:
                note = dict(verdict=res['verdict'], told_by='gate', gate='reopen/gate.json', version=gate.get('version'), authors=both, ledger=every,
                            of={a: ids[a] for a in both}, what='the gate of the round left %d finding(s) in the ledger (%s): those are the findings of record, and '
                            'this entry is no lack of its own. The film check names %d author(s) who saw a version that was replaced and were kept without being '
                            'asked again%s' % (len(every), ', '.join(every), len(mine), ': ' + ', '.join(mine) if mine else ''), why=res['says'])
            if alone or theirs:
                what = 'the film check and the gate of the round do not name the same authors kept without being asked again: ' + '; '.join(
                    ([('the film check alone names %s (no finding of the gate stands for %s in the ledger)' % (', '.join(alone[:6]), 'it' if len(alone) == 1 else 'them'))]
                     if alone else []) +
                    ([('the gate alone left a finding for %s (%s), whom the film check does not find kept unverified' % (
                        ', '.join(theirs[:6]), ', '.join(ids[a] for a in theirs[:6])))] if theirs else []))
                more = dict(only_film_check=alone or None, only_gate=theirs or None, ledger=[ids[a] for a in theirs] or None, gate='reopen/gate.json')
    deliver.told('stale', what or None, res['says'] if what else None, where=where, **more)
    deliver.told(ASSUMED, 'nothing stale in the film holds only for what the record tells: %d result(s) made from a version that was replaced may be in the film, '
                 'behind a file nobody is known to have made (%s)' % (len(far['maker']), ', '.join(far['maker'][:6])) if far['maker'] else None,
                 res['says'] if far['maker'] else None, where=where, results=far['maker'] or None)
    if far['n'] or picks['n']:                                  # what the record cannot tell, and the class of its own: in the entry, with the counts
        note = dict(note or dict(verdict=res['verdict']), says=res.get('verdict_says'),
                    **({'assumed': far} if far['n'] else {}), **({'choices': picks} if picks['n'] else {}))
        note.setdefault('what', ' '.join(
            (['%d result(s) on a replaced version are reached only through an assumed link (%d in the list of a stage\'s tasks, %d behind a file nobody is known to '
              'have made): the record cannot tell whether the film is made of them.' % (far['n'], len(far['stage']), len(far['maker']))] if far['n'] else []) +
            (['%d result(s) are a choice made on pictures of an earlier version of %s (%d seat(s), %d picture(s)): not stale, and more than only shown; whether it is '
              'made again is the owner\'s decision.' % (picks['n'], ', '.join(picks['on']), len(picks['seats']), len(picks['pictures']))] if picks['n'] else [])))
    have = (where / 'delivery.json').is_file()
    r = deliver.read(where) if have else {}
    if r.get('stale') != note and (have or note):
        if note is None:
            del r['stale']
        else:
            r = dict(deliver.read(where), stale=note)
        deliver._save(r, where)                                 # (the record's own writer: the door has no call for an entry that is no lack)


def sources(d, files, run, cfg, install=None):
    """For lib.new_session(): where each file a session is given was taken from (S/NAME/sources.json: {path in the
    work folder: path in the run}; a file of the install `install` as 'install:PATH', any other file by its whole
    path). attachments.json keeps the digests; the place is what says who made a file that the scheduler copied or
    cut (a crop of a lock's picture), and that a file of the install is no result of the run."""
    if not on(cfg):
        return
    try:
        got, root, home = {}, Path(run).resolve(), Path(install).resolve() if install else None
        for src, rel in files:
            src = Path(src)
            for q in ([src] if not src.is_dir() else sorted(x for x in src.rglob('*') if x.is_file())):
                name, q = (str(Path(rel) / q.relative_to(src)) if q != src else str(rel)), q.resolve()
                if root in q.parents:
                    got[name] = str(q.relative_to(root))
                elif home is not None and home in q.parents:
                    got[name] = 'install:' + str(q.relative_to(home))
                else:
                    got[name] = str(q)
        (Path(d) / 'sources.json').write_text(json.dumps(got, sort_keys=True))
    except Exception:                                           # noqa: BLE001 (a record never stops the work it records)
        pass


def graph(run, hash_dir=None):
    """The record of a run: its log where it has one (the current versions are read again from the run, so a result
    made since the last line is not missed), else what derive() finds. hash_dir: read what every task made for its
    digests and keep them there (a delivered run that is only read)."""
    run = Path(run)
    had = load(run)
    outs = {r['by']: r['outs'] for r in had.records() if isinstance(r.get('outs'), dict) and r.get('by')}
    if hash_dir is not None:
        for n, t in _read_tasks(run).items():
            if t['good'] and n not in outs:
                outs[n] = manifest(t['out'], Path(hash_dir) / (n + '.json'))
    now = derive(run, outs, known=had)
    g = Graph(had.records())
    for rid in now.ids():
        for rec in now.versions[rid]:
            if _news(g, rec, rec is now.current(rid)):
                g.add(rec)
    return g


# ---------------------------------------------------------------- the reader
def _fmt_price(p):
    return ('%d results: %d author sessions, %d judge seats, %d program tasks; %.1f task minutes, %.1f GPU minutes held by tasks, '
            '%d frames (%.2f GPU h); tokens in %.1f M (cached %.1f M), out %.2f M' % (
                p['results'], p['author_sessions'], p['judge_seats'], p['program_tasks'], p['task_minutes'], p['gpu_task_min'], p['frames'],
                p['frame_gpu_h'], p['tokens_in'] / 1e6, p['tokens_cached'] / 1e6, p['tokens_out'] / 1e6))


def report(run, change=None, film=False, hash_dir=None, authors='view'):
    """Everything the reader prints, as one dictionary."""
    g = graph(run, hash_dir)
    out = dict(run=str(run), logged=(Path(run) / LOG).is_file(), results=len(g.ids()),
               links=sum(len(g.current(i)['from']) for i in g.ids()),
               basis={b: sum(1 for i in g.ids() for e in g.current(i)['from'] if e.get('basis') == b) for b in BASES},
               unknown_inputs=sum(g.current(i).get('unknown') or 0 for i in g.ids()),
               dark={i: g.current(i)['dark'] for i in g.ids() if g.current(i).get('dark')},
               same_second={i: g.current(i)['same_second'] for i in g.ids() if g.current(i).get('same_second')})
    out['graph'] = [dict(result=i, **{'class': g.current(i)['class']}, stage=g.current(i).get('stage'),
                         frm=['%s%s (%s)' % (e['id'], '#' + ','.join(e['parts']) if e.get('parts') and len(e['parts']) <= 3 else
                                             '#%d parts' % len(e['parts']) if e.get('parts') else '', e.get('basis')) for e in g.current(i)['from']])
                    for i in sorted(g.ids(), key=lambda i: (g.current(i).get('at') or 0, i))]
    out['whole'] = price(g, [dict(result=i, state='stale') for i in g.ids()])['stale']       # everything the run made, for comparison
    if change:
        rows = invalid(g, change, authors)
        makers = [dict(result=e['id'], state='stale') for c in parse(change) if g.current(c) for e in g.current(c)['from'] if g.current(e['id'])]
        out['change'] = dict(changed=sorted(parse(change)), rows=rows, price=price(g, rows), makers=price(g, makers)['stale'],
                             verify=to_verify(run, g, rows))
    if film:
        rows = film_stale(g)
        res = proof_result(g)
        out['film'] = dict(ok=res['ok'], verdict=res['verdict'], verdict_says=res['verdict_says'], findings=findings(rows), rows=rows, says=res['says'],
                           assumed=res['assumed'], settled=res['settled'], choices=res['choices'])
    return out


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0], allow_abbrev=False)
    ap.add_argument('run', type=Path)
    ap.add_argument('--change', action='append', help='a result that changes: ID or ID#PART (may be given more than once)')
    ap.add_argument('--authors', choices=('view', 'again'), default='view', help='again: count every author who had the change in view as writing again')
    ap.add_argument('--film', action='store_true', help='is anything in the film built on a replaced version?')
    ap.add_argument('--hash', type=Path, metavar='DIR', help='read what every task made; keep the digests in DIR')
    ap.add_argument('--unknown', action='store_true', help='list, per result, the files nobody is known to have made')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--quiet', action='store_true', help='do not print the graph')
    a = ap.parse_args(argv)
    if not (a.run / 'tasks').is_dir():
        ap.error('%s is not a run folder' % a.run)
    rep = report(a.run.resolve(), a.change, a.film, a.hash, a.authors)
    code = 0 if not a.film else {'stale': 1, 'findings': 2}.get(rep['film']['verdict'], 0)              # the same answer in every form of the output
    #                                                             (1: something stale is in the film; 2: nothing is, but an author was kept unverified)
    if a.json:
        print(json.dumps(rep, indent=1, sort_keys=True))
        return code
    print('%s: %d results, %d links (known by %s); %d given files of no known origin; %s' % (
        Path(rep['run']).name, rep['results'], rep['links'], ', '.join('%s %d' % (b, n) for b, n in rep['basis'].items() if n),
        rep['unknown_inputs'], 'from the run\'s log' if rep['logged'] else 'derived from the run\'s other records (no log)'))
    if not a.quiet:
        for r in rep['graph']:
            print('  %-34s %-9s %-8s <- %s' % (r['result'], r['class'], r['stage'] or '-', '; '.join(r['frm']) or '(nothing recorded)'))
    if a.unknown:
        print('\nfiles nobody is known to have made (what was made from them is only assumed from the order of events):')
        for rid, names in sorted(rep['dark'].items()):
            print('  %-34s %s' % (rid, '; '.join(names)))
        if rep['same_second']:
            print('\nfiles whose maker the bytes name and the clock could not order (the file system keeps whole seconds and the maker '
                  'was born within the second of the file\'s time):')
            for rid, names in sorted(rep['same_second'].items()):
                print('  %-34s %s' % (rid, '; '.join(names)))
    if a.change:
        c = rep['change']
        print('\na change of %s:' % ', '.join(c['changed']))
        for r in c['rows']:
            print('  %3d  %-34s %-9s %-8s %-5s %-22s %s' % (r['rank'], r['result'], r['class'], r['state'] + ('' if r['sure'] else '?'), r.get('use') or '-', r['action'],
                                                             ', '.join(r['because'][:3] + ['via ' + v for v in r['via'][:3]]) + ' [%s]' % ','.join(r['basis'])))
        p = c['price']
        print('\n  stale (must be made, looked at or decided again):\n    ' + _fmt_price(p['stale']))
        print('  stale? (may be stale: reached only through a link assumed from the order of events):\n    ' + _fmt_price(p['assumed']))
        print('  in view (authors who wrote with it in view: verify, or write again):\n    ' + _fmt_price(p['in_view']))
        print('  the longest chain of tasks: %.1f min for the stale ones, %.1f min with the assumed ones, %.1f min with the authors' % (
            p['chain_minutes_sure'], p['chain_minutes_stale'], p['chain_minutes']))
        if any(r.get('use') for r in c['rows']):
            print('  what the stale ones are to the film (film: it is made of them; gate: they looked at or checked that; film?: only an assumed link says so;\n'
                  '  choice: a choice among work that goes on, made on pictures of what changes, and those pictures: no piece of the film, the owner decides;\n'
                  '  shown: they were only shown to a session or belong to a version that is not in the film, and are not made again unless that session is asked again):')
            for u in USES:
                print('    %-6s %s' % (u, _fmt_price(p['use'][u]['stale'])))
            print('    authors in view: %s; the longest chain without the choices and the ones that were only shown: %.1f min, with the choices: %.1f min' % (
                ', '.join('%s %d' % (u, p['use'][u]['in_view']['results']) for u in USES), p['chain_minutes_must'], p['chain_minutes_choice']))
        print('  what made the changed result itself (to be made again first):\n    ' + _fmt_price(c['makers']))
        if c['verify']:
            print('  the authors, to be asked again after the change (what a program can say of their PROGRAMS: by program: none reads the\n'
                  '  data, the rules of what it feeds decide; compare: its programs read the data themselves; by eye: it left no program;\n'
                  '  none of that is evidence about what the session took from what it saw):')
            for v in c['verify']:
                print('    %-22s %-10s %5.1f min  wrote %d program(s), %d line(s) read the data%s; feeds %s' % (
                    v['result'] + ('' if v['sure'] else '?'), v['how'], v['minutes'] or 0, len(v['wrote']), len(v['reads']),
                    ' (%s)' % ', '.join(sorted({'%s:%d' % (f, n) for f, n, _ in v['reads']})[:4]) if v['reads'] else '', ', '.join(v['feeds'][:4]) or '-'))
        print('  the whole run, for comparison:\n    ' + _fmt_price(rep['whole']))
    if a.film:
        f = rep['film']
        print('\nnothing stale in the film: %s' % ('no film' if f['verdict'] is None else f['verdict_says']))
        print('  ' + f['says'])
        for r in f['rows']:
            print('  %-11s %-28s on %-24s %s%s' % (r['state'], r['result'], ', '.join(r['on']) if isinstance(r['on'], list) else r['on'], ' <- '.join(r['path']),
                                                  ('   (shown: %s)' % ', '.join(r['shown'])) if r.get('shown') else ''))
    return code


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # the install root: c2vtree.py and the folders it answers for
    import c2vtree  # noqa: E402,F401  (the reader itself needs no other module of the tree; the stage-end hook does, in the scheduler)
    sys.exit(main(sys.argv[1:]))
