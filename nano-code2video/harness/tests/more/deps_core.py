# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The dependency record (common/deps.py): the pure answers, and a stand-in run in which an upstream result changes.

A small run is made of stand-in results (no session, no Blender): the data with two files and two channels, a set
of two modules by two authors, two shots each with an author, a lock, a seat, an election and frames, the sound,
the master and the proof. Every derived result is a digest of exactly the parts it reads, so the same run can be
made from nothing with other data, and that second run is the truth the answers are held to:

  - invalid() names exactly the results whose bytes differ in the run made from nothing (not one more, not one
    less), for a change of all the data, of one channel, of one file, and of a module of the set;
  - making again what it names, in its order, gives the run made from nothing, and writes no line for anything else;
  - film_stale() holds on the first run, fails after the change until everything named is made again and every
    author who had the change in view is written again or carried by a recorded decision, and finds a result that
    was deliberately left as it was (frames, the sound, the proof, one frame of another lock).
"""
import hashlib
import json
import sys
import tempfile
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
import deps  # noqa: E402

bad = []


def ck(name, cond, note=''):
    print('%-104s %s %s' % (name, 'ok' if cond else 'FAIL', '' if cond else str(note)[:1200]), flush=True)
    if not cond:
        bad.append(name)


def _raises(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


def h(*a):
    return hashlib.sha256(json.dumps(a, sort_keys=True).encode()).hexdigest()


LCHK = lambda d: dict(record='s/lock/out/check/check.json', held=['data', d], rules=list(deps.RULES), failed=[])     # a lock's check record that held on this data


# ---------------------------------------------------------------- the stand-in run
# name: (class, [(input, the parts of it that are read, or None for all of it)]). A part `ch:` lies within the file `a`.
RECIPE = {
    'task:w1': ('authored', [('data', ['b'])]),                 # a set author who had one file of the data in view
    'task:w2': ('authored', []),                                # a set author who never saw the data
    'set': ('derived', [('task:w1', None), ('task:w2', None)]),     # parts p1 (of w1) and p2 (of w2)
    'task:sA': ('authored', [('data', ['a']), ('set', ['p1'])]),
    'task:sB': ('authored', [('data', ['a']), ('set', ['p2'])]),
    'lock:A': ('derived', [('data', ['ch:x']), ('set', ['p1']), ('task:sA', None)]),
    'lock:B': ('derived', [('data', ['ch:y']), ('set', ['p2']), ('task:sB', None)]),
    'task:jA': ('judgement', [('lock:A', None)]),
    'task:jB': ('judgement', [('lock:B', None)]),
    'shot:A': ('chosen', [('lock:A', None), ('task:jA', None)]),
    'shot:B': ('chosen', [('lock:B', None), ('task:jB', None)]),
    'frames:A': ('derived', [('lock:A', None), ('shot:A', None)]),
    'frames:B': ('derived', [('lock:B', None), ('shot:B', None)]),
    'sound': ('derived', [('data', ['b']), ('lock:A', None), ('lock:B', None)]),
    'master:film.mp4': ('derived', [('frames:A', None), ('frames:B', None), ('sound', None)]),
    'proof': ('derived', [('data', ['a']), ('frames:A', None), ('frames:B', None), ('master:film.mp4', None)]),
}
ORDER = list(RECIPE)
WITHIN = {'ch:x': 'a', 'ch:y': 'a'}


def data_record(x, y, b):
    parts = {'ch:x': h('x', x), 'ch:y': h('y', y), 'b': h('b', b)}
    parts['a'] = h('a', parts['ch:x'], parts['ch:y'])
    return deps.record('data', deps.fingerprint(parts), [], 'chosen', parts=parts, within=WITHIN, at=1.0)


def read_of(world, name):
    """The digests of exactly what `name` reads in this world."""
    return [[up, [world[up]['parts'][p] for p in parts] if parts else world[up]['is']] for up, parts in RECIPE[name][1]]


def make(world, name, authors=None):
    """The version of `name` in the world {slot: record}: its bytes are a digest of exactly what it reads. An author's
    work is what the author wrote (authors[name]); it does not follow from its inputs."""
    cls, ins = RECIPE[name]
    read = read_of(world, name)
    frm = [deps.edge(up, world[up]['is'], parts, 'hash') for up, parts in ins]
    more = {}
    if name == 'set':
        more = dict(parts={'p1': h('p1', world['task:w1']['is']), 'p2': h('p2', world['task:w2']['is'])},
                    made={'p1': ['task:w1'], 'p2': ['task:w2']})
        ident = deps.fingerprint(more['parts'])
    elif cls == 'authored':
        ident = h(name, (authors or {}).get(name, 'first draft'))
    else:
        ident = h(name, read)
    if name.startswith('lock:'):                                # the program that saves a lock holds it to the data and leaves a check record
        more = dict(more, check=LCHK(world['data']['is']))
    return deps.record(name, ident, frm, cls, at=2.0 + ORDER.index(name), cost=dict(minutes=1.0 + ORDER.index(name), task=True), **more)


def recheck(run, world):
    """The check of every lock that was not made again is asked again on the data in use (its bytes are the same:
    it reads no part that changed): a new line of the same identity whose check record names that data."""
    for name in ORDER:
        if name.startswith('lock:') and world[name]['check']['held'][1] != world['data']['is']:
            world[name] = deps.note(run, dict(world[name], check=LCHK(world['data']['is'])))


def scratch(data, authors=None):
    """A run made from nothing on this data: {slot: record}."""
    world = {'data': data}
    for name in ORDER:
        world[name] = make(world, name, authors)
    return world


def differ(a, b):
    return {k for k in a if k != 'data' and a[k]['is'] != b[k]['is']}


def log_of(world, folder):
    for name in ['data'] + ORDER:
        deps.note(folder, world[name])
    return deps.load(folder)


tmp = tempfile.TemporaryDirectory()
root = Path(tmp.name)
D0 = data_record(1, 1, 1)
W0 = scratch(D0)

# ---------------------------------------------------------------- 1. the stale set is exactly what differs in a run made from nothing
CASES = [('all of the data', 'data', data_record(2, 2, 2)),
         ('one channel (ch:y)', 'data#ch:y', data_record(1, 2, 1)),
         ('the other channel (ch:x)', ['data#ch:x'], data_record(2, 1, 1)),
         ('one file of the data (b)', {'data': {'b'}}, data_record(1, 1, 2))]
for title, change, D1 in CASES:
    run = root / ('case%d' % len(list(root.iterdir())))
    g = log_of(W0, run)
    ck('%s: the first run holds (nothing stale in its film)' % title, deps.ok(deps.film_stale(g)) and not deps.film_stale(g), deps.film_stale(g))
    rows = deps.invalid(g, change)
    stale = {r['result'] for r in rows if r['state'] == 'stale'}
    view = {r['result'] for r in rows if r['state'] == 'in view'}
    truth = differ(W0, scratch(D1))                             # the authors are not written again: their work stays
    ck('%s: invalid() names exactly the results that differ in a run made from nothing (%d)' % (title, len(truth)), stale == truth,
       dict(more=sorted(stale - truth), less=sorted(truth - stale)))
    ck('%s: every one of them is sure (every link of this record is by hash)' % title, all(r['sure'] for r in rows))
    W1 = scratch(D1)
    seen_view = {n for n in ORDER if RECIPE[n][0] == 'authored' and read_of(W0, n) != read_of(W1, n)}      # what it read is not what is there now
    ck('%s: the authors who had the change in view are listed apart, and only they (%s)' % (title, ', '.join(sorted(view)) or 'none'), view == seen_view,
       dict(view=sorted(view), want=sorted(seen_view)))
    pos = {r['result']: r['rank'] for r in rows}
    ck('%s: the order puts every result after what it was made from' % title,
       all(pos[e['id']] < pos[r] for r in pos for e in g.current(r)['from'] if e['id'] in pos), pos)

    # ---- 2. the change happens; making again exactly the named results gives the run made from nothing
    deps.note(run, D1)
    g = deps.load(run)
    rows_f = deps.film_stale(g)
    ck('%s: after the change the film check fails (%d rows) as long as nothing was made again' % (title, len(rows_f)),
       bool(truth) == (not deps.ok(rows_f)), rows_f[:3])
    lines = len((run / deps.LOG).read_text().splitlines())
    world = dict(W0, data=D1)
    for r in rows:
        if r['state'] == 'stale':
            world[r['result']] = deps.note(run, make(world, r['result']))
    W1 = scratch(D1)
    ck('%s: making again what was named, in its order, gives the run made from nothing' % title,
       all(world[k]['is'] == W1[k]['is'] for k in world), sorted(k for k in world if world[k]['is'] != W1[k]['is']))
    ck('%s: the log got one line for each of them and none for anything else' % title,
       len((run / deps.LOG).read_text().splitlines()) == lines + len(stale))
    g = deps.load(run)
    rows_f = deps.film_stale(g)
    left = {r['result'] for r in rows_f if r['state'] == 'superseded'}
    ck('%s: now only the authors in view stand on the old version, and the film check says so (%s)' % (title, ', '.join(sorted(left)) or 'none'),
       left == {v for v in view if v in deps._behind(g, deps.delivered(g))} and deps.ok(rows_f) == (not left), rows_f[:4])
    can = {v: deps.kept_check(g, v, 'data') for v in sorted(view)}     # ONE DOOR, ONE CHECK: a lock that was not made again has no check on the data in use
    n_was = len((run / deps.LOG).read_text().splitlines())
    shut = [v for v in sorted(view) if can[v][0] is None]
    tried = [deps.carry(run, v, by='round 1', why='kept', checked_by=['lock'], **kw) for v in shut
             for kw in ({}, dict(statement=dict(by='the author', says='nothing in my work depends on what changed')))]
    ck('%s: an author for whom no lock made from its work was checked on the data in use is NOT kept, on neither ground: carry() writes nothing, kept_check() says '
       'why (%s)' % (title, ', '.join(shut) or 'none here: every lock was made again'),
       tried == [None] * (2 * len(shut)) and len((run / deps.LOG).read_text().splitlines()) == n_was
       and all('names another version' in can[v][1] for v in shut) and all(can[v][0]['is'] and can[v][0]['version'] == D1['is'] for v in view if v not in shut), can)
    recheck(run, world)                                         # ... until the check is asked again on what is in use
    for v in sorted(view):
        line = deps.carry(run, v, by='round 1', why='its lock was made again on the new data and its rules held', checked_by=['lock'])
        ck('%s: %s is kept by a recorded decision (same identity, the new version named, the old one kept) that says on what ground: nobody asked the author' % (title, v),
           line is not None and line['is'] == W0[v]['is'] and line['carried']['was'] and line['carried']['by'] == 'round 1' and line['carried']['ground'] == 'unverified')
    g = deps.load(run)
    rows_f = deps.film_stale(g)
    below = {v for v in view if v in deps._behind(g, deps.delivered(g))}
    ck('%s: kept without asking: nothing is left to make again, and every kept author is a finding; the film check does not hold on that (%d)' % (title, len(below)),
       deps.ok(rows_f) and {r['result'] for r in rows_f if r['state'] == 'unverified'} == below and {f['result'] for f in deps.findings(rows_f)} == below
       and not [r for r in rows_f if r['state'] != 'unverified'] and deps.proof_result(g)['ok'] is (not below) and deps.ok(rows_f, strict=True) is (not below)
       and deps.verdict(rows_f) == ('findings' if below else 'holds'), rows_f[:4])
    for v in sorted(view):
        deps.carry(run, v, by='round 1', why='asked again', checked_by=['lock'], statement=dict(by=v.split(':')[1] + '_ask1', says='nothing in my work depends on what changed'))
    g = deps.load(run)
    rows_f = deps.film_stale(g)
    ck('%s: with every author asked again and kept on its statement the film check holds, and lists who was kept and on whose word (%d)' % (
        title, len([r for r in rows_f if r['state'] == 'carried'])),
       deps.ok(rows_f) and {r['result'] for r in rows_f if r['state'] == 'carried'} == below and not [r for r in rows_f if r['state'] != 'carried']
       and all(r['ground'] == 'statement' and r['statement']['by'].endswith('_ask1') for r in rows_f) and not deps.findings(rows_f)
       and deps.proof_result(g)['ok'] is True and (not below or 'no verification' in deps.proof_result(g)['says']), rows_f[:4])


# ---------------------------------------------------------------- 3. a result that is deliberately left as it was is found
D1 = data_record(2, 2, 2)
rows0 = deps.invalid(deps.Graph(W0.values()), 'data')
for keep, where in (('frames:B', 'frames:B'), ('sound', 'sound'), ('proof', 'proof'), ('lock:A', 'lock:A'), ('task:jB', None)):
    run = root / ('left_' + keep.replace(':', '_'))
    log_of(W0, run)
    deps.note(run, D1)
    world = dict(W0, data=D1)
    for r in rows0:
        if r['state'] == 'stale' and r['result'] != keep:
            world[r['result']] = deps.note(run, make(world, r['result']))
    for v in [r['result'] for r in rows0 if r['state'] == 'in view']:
        deps.carry(run, v, by='round 1', why='asked again', checked_by=['lock'], statement=dict(by='the author', says='nothing depends on what changed'))
    g = deps.load(run)
    rows_f = deps.film_stale(g)
    found = {r['result'] for r in rows_f if r['state'] == 'superseded'}
    if where:
        own = {'task:sA'} if keep == 'lock:A' else set()         # (the lock was not made again: nothing checked its author's work on the data in use,
        ck('left as it was: %s is found by the film check (and nothing that was made again)' % keep,                       # so the author cannot be kept either)
           not deps.ok(rows_f) and where in found and own <= found and found <= {keep} | own | {r for r in world if any(e['id'] == keep for e in world[r]['from'])},
           sorted(found))
    else:
        ck('left as it was: a seat that looked at the old lock fails the film through the election that counted it', not deps.ok(rows_f) and 'task:jB' in found, rows_f[:4])
ck('carry() refuses a missing name or reason, and returns nothing for a result whose inputs did not change',
   _raises(lambda: deps.carry(root / 'left_sound', 'lock:A', by='', why='y')) and _raises(lambda: deps.carry(root / 'left_sound', 'no:such', by='a', why='b'))
   and deps.carry(root / 'left_sound', 'task:w2', by='a', why='b') is None)

# frames of two versions of a lock in one result
run = root / 'mixed'
log_of(W0, run)
deps.note(run, dict(W0['frames:A'], mixed='frames of 1 other file(s) than the plan\'s: abc'))
rows_f = deps.film_stale(deps.load(run))
ck('frames of more than one version of a lock in the film: mixed, and the film check fails', not deps.ok(rows_f) and [r['state'] for r in rows_f] == ['mixed'], rows_f)

# ---------------------------------------------------------------- 4. authors written again; the parts of a folder
g = deps.Graph(W0.values())
rows = deps.invalid(g, {'data': {'b'}}, authors='again')
stale = {r['result'] for r in rows if r['state'] == 'stale'}
truth = differ(W0, scratch(data_record(1, 1, 2), authors={'task:w1': 'second draft', 'task:sA': 'second draft'}))
ck('authors written again: the set is stale in the part its author made, and only the shot that reads that part follows (%d results)' % len(truth),
   stale == truth and next(r for r in rows if r['result'] == 'set')['parts'] == ['p1'], dict(more=sorted(stale - truth), less=sorted(truth - stale)))
rows = deps.invalid(g, 'set#p2')
stale = {r['result'] for r in rows if r['state'] == 'stale'}
ck('a module of the set changes: the lock that was given it, what follows from that lock, and nothing of the other shot',
   stale == differ(W0, scratch(D0, authors={'task:w2': 'second draft'})) - {'set', 'task:w2'} and {r['result'] for r in rows if r['state'] == 'in view'} == {'task:sB'}, sorted(stale))
p = deps.price(g, deps.invalid(g, 'data'))
ck('price(): the stale results and the authors in view are counted apart, with the longest chain of each',
   p['stale']['results'] == len(differ(W0, scratch(data_record(2, 2, 2)))) and p['in_view']['results'] == 3 and p['in_view']['task_minutes'] == sum(1.0 + ORDER.index(n) for n in ('task:w1', 'task:sA', 'task:sB'))
   and 0 < p['chain_minutes_sure'] <= p['chain_minutes'], p)

# ---------------------------------------------------------------- 5. links that are only assumed; succession; what is not recorded
recs = [deps.record('data', 'd1', [], 'chosen'), deps.record('data', 'd2', [], 'chosen'),
        deps.record('lock:old', 'l1', [deps.edge('data', 'd1', None, 'hash')], 'derived', at=1),
        deps.record('lock:new', 'l2', [deps.edge('data', 'd2', None, 'hash')], 'derived', at=2),
        deps.record('stage:5', 's5', [deps.edge('lock:old', 'l1', None, 'time'), deps.edge('lock:new', 'l2', None, 'time')], 'chosen', at=3),
        deps.record('frames:S1', 'f', [deps.edge('lock:new', 'l2', None, 'record'), deps.edge('stage:5', 's5', None, 'time')], 'derived', at=4),
        deps.record('master:film.mp4', 'm', [deps.edge('frames:S1', 'f', None, 'record'), deps.edge('gone', 'x', None, 'record')], 'derived', at=5)]
g = deps.Graph(recs)
STRAY = deps.record('task:stray', 'st', [deps.edge('data', 'd1', None, 'hash')], 'derived', at=1.5)       # made on the earlier data, shown to no seat, like nothing else
recs_assumed = recs[:4] + [STRAY, dict(recs[4], **{'from': recs[4]['from'] + [deps.edge('task:stray', 'st', None, 'time')]})] + recs[5:]
rows_r = deps.film_stale(g)
ck('NAMED ONLY IN THE LIST OF A STAGE\'S TASKS, and the record names what took its place: the lock of the earlier data, with the same making on the data in use '
   'among what goes on, is listed as `replaced` with `replaced_by`; it is not counted, the verdict is `holds`, also read strictly',
   deps.ok(rows_r) and [(r['result'], r['state'], r.get('replaced_by'), r.get('stage')) for r in rows_r] == [('lock:old', 'replaced', 'lock:new', 'stage:5'), ('master:film.mp4', 'unrecorded', None, None)]
   and deps.ok(rows_r, strict=True) and deps.verdict(rows_r) == 'holds' and deps.assumed(rows_r) == dict(n=0, stage=[], maker=[])
   and deps.settled(rows_r) == dict(replaced={'lock:old': 'lock:new'}, shown={}) and deps.proof_result(g)['ok'] is True
   and '1 replaced by the same making on the version in use (lock:old by lock:new)' in deps.proof_result(g)['says'], rows_r)
g = deps.Graph(recs_assumed)
rows_f = deps.film_stale(g)
ck('an old result that the film reaches only through a link assumed from the order of events, of which no record tells what it is a candidate for, is listed '
   '(assumed), and does not fail the film',
   deps.ok(rows_f) and [(r['result'], r['state']) for r in rows_f] == [('task:stray', 'assumed'), ('lock:old', 'replaced'), ('master:film.mp4', 'unrecorded')]
   and not deps.ok(rows_f, strict=True), rows_f)
res = deps.proof_result(g)
ck('proof_result(): the test of a proof, with its sentence and its rows; no master: no verdict',
   res['kind'] == 'stale' and 'assumed from the order of events' in res['says'] and len(res['table']['rows']) == 3
   and deps.proof_result(deps.Graph(recs[:4]))['ok'] is None and deps.proof_result(deps.Graph(recs[:4]))['verdict'] is None, res['says'])
ck('WHAT CANNOT BE TOLD IS NO PASS (and no failure): with a result on a replaced version reached only through an assumed link the verdict is `holds?`, never '
   '`holds`; the proof\'s test is neither ok nor failed (None); the count is in the result by kind (here: named in the list of a stage\'s tasks) and in the words '
   'of the verdict; ok(rows) still lets the film go out',
   res['verdict'] == 'holds?' and res['ok'] is None and res['assumed'] == dict(n=1, stage=['task:stray'], maker=[]) and deps.ok(rows_f)
   and res['verdict_says'] == ('holds for what the record tells; 1 result(s) on a replaced version are reached only through an assumed link (1 named in the list of a '
                               'stage\'s tasks, for which the record names nothing that goes on (stage:5: task:stray, of which the record does not tell what it is a '
                               'candidate for))')
   and 'NOT TOLD BY THE RECORD: 1 result(s)' in res['says'] and deps.verdict(rows_f) in deps.VERDICTS and deps.PASSES == ('holds?', 'holds'), res)
HID = [recs[0], recs[1], recs[2], recs[3], deps.record('file:hand/x.blend', 'hx', [deps.edge('lock:old', 'l1', None, 'time')], 'derived', at=3),     # a file nobody is
       deps.record('frames:S1', 'f', [deps.edge('lock:new', 'l2', None, 'record'), deps.edge('file:hand/x.blend', 'hx', None, 'record')], 'derived', at=4),     # known to
       deps.record('master:film.mp4', 'm', [deps.edge('frames:S1', 'f', None, 'record')], 'derived', at=5)]                                                  # have made
res_h = deps.proof_result(deps.Graph(HID))
ck('... behind a file nobody is known to have made the film MAY be made of it: counted as that kind (maker), and the verdict is `holds?` all the same',
   res_h['verdict'] == 'holds?' and res_h['assumed'] == dict(n=1, stage=[], maker=['lock:old']) and 'the film may be made of it' in res_h['verdict_says']
   and [r.get('assumed_by') for r in deps.film_stale(deps.Graph(HID))] == ['maker'] and [r.get('assumed_by') for r in rows_f if r['state'] == 'assumed'] == ['stage'], res_h)
BOTH = HID[:5] + [recs[4], dict(HID[5], **{'from': HID[5]['from'] + [deps.edge('stage:5', 's5', None, 'time')]}), HID[6]]
ck('... a result that is in the list of a stage AND behind a file nobody is known to have made is counted as `maker` (those ways are followed first: a row of '
   'kind `stage` is reached through a stage\'s list and in no other way), although the same making on the data in use goes on: the film may be made of it',
   [(r['result'], r['state'], r.get('assumed_by')) for r in deps.film_stale(deps.Graph(BOTH))] == [('lock:old', 'assumed', 'maker')]
   and deps.assumed(deps.film_stale(deps.Graph(BOTH))) == dict(n=1, stage=[], maker=['lock:old'])
   and [(r['result'], r['state']) for r in deps.film_stale(deps.Graph(BOTH[:4] + BOTH[5:6] + [dict(recs[5]), HID[6]]))] == [('lock:old', 'replaced')],
   deps.film_stale(deps.Graph(BOTH)))
TA = [deps.record('task:S%s' % n, 'a' + n, [], 'authored', at=1) for n in ('1a', '1b', '2a', '2b')]            # two shots in one stage, two candidates each
TL = [deps.record('lock:S%s' % n, 'k' + n, [deps.edge('data', 'd1', None, 'hash'), deps.edge('task:S%s' % n, 'a' + n, None, 'hash')], 'derived', at=2) for n in ('1a', '1b', '2a', '2b')]
TJ = [deps.record('task:pj_S%s' % n, 'j' + n, [deps.edge('lock:S%sa' % n, 'k%sa' % n, None, 'hash'), deps.edge('lock:S%sb' % n, 'k%sb' % n, None, 'hash')], 'judgement', at=2.5)
      for n in ('1', '2')]                                      # (the judges of a shot see the candidates of that shot)
TST = deps.record('stage:4-shots', 't4', [deps.edge(r['id'], r['is'], None, 'time') for r in TA + TL + TJ], 'chosen', at=3)
TRE = deps.record('lock:S1are1', 'k1r', [deps.edge('data', 'd2', None, 'hash'), deps.edge('task:S1a', 'a1a', None, 'hash')], 'derived', at=6)       # the round made S1a's lock again
TSH = deps.record('shot:S1', 'h1', [deps.edge('lock:S1are1', 'k1r', None, 'record'), deps.edge('stage:4-shots', 't4', None, 'record')], 'chosen', at=7)   # S1's election is recorded
TWO = deps.Graph(recs[:2] + TA + TL + TJ + [TST, TRE, TSH])
rows_t = deps.film_stale(TWO, roots=['shot:S1'])
ck('PER THING, NOT PER STAGE: one stage with two shots. The record names what goes on for shot S1 (its election names the lock made again from S1a\'s work): the '
   'lock of the earlier data is `replaced` by it, the candidate that was not elected and its author are `shown`, each row with the thing (the results judged '
   'against each other) and what goes on for it. For shot S2 no election is recorded: its candidates stay `assumed` and count; S1\'s record does not settle them',
   {r['result']: (r['state'], r.get('goes_on')) for r in rows_t} == {
       'lock:S1a': ('replaced', ['lock:S1are1']), 'lock:S1b': ('shown', ['lock:S1are1']), 'lock:S2a': ('assumed', None), 'lock:S2b': ('assumed', None)}
   and next(r for r in rows_t if r['result'] == 'lock:S1b')['thing'] == ['lock:S1a', 'lock:S1are1', 'lock:S1b']
   and next(r for r in rows_t if r['result'] == 'lock:S2a')['thing'] == ['lock:S2a', 'lock:S2b']
   and deps.assumed(rows_t) == dict(n=2, stage=['lock:S2a', 'lock:S2b'], maker=[]) and deps.verdict(rows_t) == 'holds?'
   and deps.settled(rows_t) == dict(replaced={'lock:S1a': 'lock:S1are1'}, shown={'lock:S1b': ['lock:S1are1']})
   and deps.verdict_says(rows_t) == ('holds for what the record tells; 2 result(s) on a replaced version are reached only through an assumed link (2 named in the list '
                                     'of a stage\'s tasks, for which the record names nothing that goes on (stage:4-shots: lock:S2a | lock:S2b))'), rows_t)
TS2 = deps.record('shot:S2', 'h2', [deps.edge('lock:S2b', 'k2b', None, 'record'), deps.edge('stage:4-shots', 't4', None, 'record')], 'chosen', at=7)
rows_t2 = deps.film_stale(deps.Graph(TWO.records() + [TS2]), roots=['shot:S1', 'shot:S2'])
ck('... with the second election recorded too (S2b goes on, on the earlier data: that is stale and said), the candidate S2a that was not elected is `shown`, and '
   'nothing is left that the record cannot tell',
   {r['result']: r['state'] for r in rows_t2} == {'lock:S1a': 'replaced', 'lock:S1b': 'shown', 'lock:S2a': 'shown', 'lock:S2b': 'superseded'}
   and deps.assumed(rows_t2)['n'] == 0 and deps.verdict(rows_t2) == 'stale', rows_t2)
PASSES_ = [deps.record('set', 'se', [], 'derived', at=1, folder=True), deps.record('task:mo1', 'mo', [], 'authored', at=1),
           deps.record('task:ly_none', 'ln', [deps.edge('data', 'd1', None, 'hash'), deps.edge('set', 'se', None, 'hash')], 'derived', at=2),
           deps.record('task:ly_mo1', 'lm', [deps.edge('data', 'd1', None, 'hash'), deps.edge('set', 'se', None, 'hash'), deps.edge('task:mo1', 'mo', None, 'hash')], 'derived', at=2),
           deps.record('task:mv', 'mv', [deps.edge('task:ly_none', 'ln', None, 'hash'), deps.edge('task:ly_mo1', 'lm', None, 'hash')], 'judgement', at=2.5),
           deps.record('stage:4-shots', 'q4', [deps.edge(i, v, None, 'time') for i, v in (('task:mo1', 'mo'), ('task:ly_none', 'ln'), ('task:ly_mo1', 'lm'), ('task:mv', 'mv'))], 'chosen', at=3),
           deps.record('lock:S1', 'lk', [deps.edge('data', 'd2', None, 'hash'), deps.edge('set', 'se', None, 'hash')], 'derived', at=6),
           deps.record('shot:S1', 'hq', [deps.edge('lock:S1', 'lk', None, 'record'), deps.edge('stage:4-shots', 'q4', None, 'record')], 'chosen', at=7)]
rows_q = deps.film_stale(deps.Graph(recs[:2] + PASSES_), roots=['shot:S1'])
ck('... a pass that did not win: the picture without the pass was made from nothing but what goes on (the set, the data), so the record names what goes on for that '
   'thing; the pass and its picture are `shown`, and so is the picture without it (made on the earlier data, a view for the seats). With the set out of the film '
   'the record names nothing that goes on for the thing: both stay `assumed`',
   {r['result']: (r['state'], r.get('goes_on')) for r in rows_q} == {'task:ly_mo1': ('shown', ['task:ly_none']), 'task:ly_none': ('shown', ['set'])}
   and deps.verdict(rows_q) == 'holds'
   and {r['result']: r['state'] for r in deps.film_stale(deps.Graph(recs[:2] + PASSES_[:6] + [dict(PASSES_[6], **{'from': PASSES_[6]['from'][:1]}), PASSES_[7]]), roots=['shot:S1'])}
   == {'task:ly_mo1': 'assumed', 'task:ly_none': 'assumed'}, rows_q)
ORD = [deps.record('stage:4-shots', 'o4', [deps.edge('lock:old', 'l1', None, 'time'), deps.edge('lock:new', 'l2', None, 'time')], 'chosen', at=2.5, stage='4-shots'),
       deps.record('stage:7-film', 'o7', [deps.edge('stage:4-shots', 'o4', None, 'time')], 'chosen', at=3, stage='7-film'),               # the film stage ended once,
       deps.record('stage:5-reopen', 'o5', [deps.edge('lock:new', 'l2', None, 'time'), deps.edge('stage:7-film', 'o7', None, 'time')], 'chosen', at=4, stage='5-reopen'),
       deps.record('shot:S1', 'os', [deps.edge('lock:new', 'l2', None, 'record'), deps.edge('stage:5-reopen', 'o5', None, 'record')], 'chosen', at=4, stage='5-reopen'),
       deps.record('frames:S1', 'of', [deps.edge('shot:S1', 'os', None, 'record')], 'derived', at=5, stage='6-farm'),               # a round was kept after it,
       deps.record('master:film.mp4', 'om', [deps.edge('frames:S1', 'of', None, 'record')], 'derived', at=6, stage='7-film'),       # and the film was cut again
       deps.record('stage:7-film', 'o7b', [deps.edge('stage:4-shots', 'o4', None, 'time')], 'chosen', at=6, stage='7-film')]        # from the shot the round decided
rows_o = deps.film_stale(deps.Graph(recs[:4] + ORD))
UNDER = recs[:4] + ORD[:5] + [dict(ORD[5], stage=None), ORD[6]]         # the same, but nothing the film stage made since stands on what the round decided
rows_u = deps.film_stale(deps.Graph(UNDER))
ck('THE ORDER OF STAGES IS NO MAKING: the record of a stage names the stage before it with the record that stage had then. A round kept after the film was cut '
   'names the film stage\'s earlier record; the film stage ended again ON what the round decided (its master stands on the round\'s record, link by recorded '
   'link), so the link is the order of events: no row, and the lists are followed on from the record the film stage has now (the lock of the earlier data, named '
   'in the list of the shots\' stage, is found there and is `replaced`). Where nothing that stage made since stands on this one\'s decision, the record cannot '
   'tell whether the decision still holds: the row stays `assumed`, counts toward `holds?`, and the words name both stages',
   [(r['result'], r['state'], r.get('replaced_by')) for r in rows_o] == [('lock:old', 'replaced', 'lock:new')] and deps.verdict(rows_o) == 'holds'
   and next(r for r in rows_o if r['result'] == 'lock:old')['path'] == ['master:film.mp4', 'frames:S1', 'shot:S1', 'stage:5-reopen', 'stage:7-film', 'stage:4-shots', 'lock:old']
   and [(r['result'], r['on'], r['state'], r.get('assumed_by'), r.get('ended_again'), r.get('stage')) for r in rows_u]
   == [('stage:5-reopen', 'stage:7-film', 'assumed', 'stage', 'stage:7-film', 'stage:5-reopen')]
   and deps.assumed(rows_u) == dict(n=1, stage=['stage:5-reopen'], maker=[]) and deps.verdict(rows_u) == 'holds?'
   and deps.verdict_says(rows_u) == ('holds for what the record tells; 1 result(s) on a replaced version are reached only through an assumed link (1 record(s) of a '
                                     'stage decided on an earlier record of the stage before, which ended again since, and nothing it made then stands on that decision '
                                     '(stage:5-reopen on stage:7-film))')
   and '1 record(s) of a stage decided on an earlier record of the stage before' in deps.proof_result(deps.Graph(UNDER))['says'], [rows_o, rows_u])
AGAIN = [deps.record('lock:new', 'l3', [deps.edge('data', 'd2', None, 'hash')], 'derived', at=5),            # the lock made again under its own name after the
         deps.record('task:pj', 'pj', [deps.edge('lock:new', 'l2', None, 'hash')], 'judgement', at=2.2),         # stage ended; a judge had looked at the earlier one
         deps.record('stage:5', 's5b', [deps.edge('lock:new', 'l2', None, 'time'), deps.edge('task:pj', 'pj', None, 'time')], 'chosen', at=3),
         deps.record('shot:S1', 'sh', [deps.edge('lock:new', 'l3', None, 'record'), deps.edge('stage:5', 's5b', None, 'record')], 'chosen', at=6)]
rows_a = deps.film_stale(deps.Graph(recs[:2] + [recs[3]] + AGAIN), roots=['shot:S1'])
ck('A LIST, NO MAKING: the record of a stage names each task with the version it had when the stage ended. A task that was made again under its name has one place '
   'in the list: the entry is followed to the version in use and is no row of its own (the stage does not stand on its tasks). What looked at the earlier '
   'version is found by its own link and carries the question: the judge that saw the earlier lock stays `assumed`, counted, and the words name the stage',
   [(r['result'], r['on'], r['state'], r.get('assumed_by'), r.get('stage')) for r in rows_a] == [('task:pj', 'lock:new', 'assumed', 'stage', 'stage:5')]
   and deps.verdict(rows_a) == 'holds?' and deps.assumed(rows_a) == dict(n=1, stage=['task:pj'], maker=[])
   and deps.verdict_says(rows_a).endswith('(1 named in the list of a stage\'s tasks, for which the record names nothing that goes on (stage:5: task:pj, a judgement on an '
                                          'earlier version of lock:new))')
   and deps.verdict(deps.film_stale(deps.Graph(recs[:2] + [recs[3]] + [AGAIN[0], dict(AGAIN[2], **{'from': AGAIN[2]['from'][:1]}), AGAIN[3]]), roots=['shot:S1'])) == 'holds', rows_a)
NOTE = [deps.record('task:win', 'w1', [deps.edge('data', 'd1', None, 'hash')], 'authored', at=1, stage='4-shots'),         # the author of a pass that won,
        deps.record('task:cand', 'c1', [deps.edge('data', 'd1', None, 'hash')], 'authored', at=1, stage='4-shots'),        # a candidate that was not elected,
        deps.record('lock:cand', 'lc', [deps.edge('data', 'd1', None, 'hash'), deps.edge('task:cand', 'c1', None, 'hash')], 'derived', at=2, stage='4-shots'),
        deps.record('set', 'se1', [deps.edge('task:win', 'w1', ['out/pass.py'], 'hash'), deps.edge('task:cand', 'c1', None, 'time'), deps.edge('lock:cand', 'lc', None, 'time')],
                    'derived', at=3, folder=True, parts={'pass.py': 'p', 'NOTE.md': 'n'}, made={'pass.py': ['task:win'], 'NOTE.md': ['lock:cand', 'task:cand']},
                    unknown=1, dark=['NOTE.md']),                                                                   # and a note in the set nobody is known to have made
        deps.record('lock:S1', 'ls', [deps.edge('data', 'd1', None, 'hash'), deps.edge('set', 'se1', None, 'hash')], 'derived', at=4, stage='4-shots'),
        deps.record('shot:S1', 'ss', [deps.edge('lock:S1', 'ls', None, 'record')], 'chosen', at=5)]
SAID = [deps.record('file:set/NOTE.md', 'n', [deps.edge('task:win', 'w1', ['out/NOTES.md'], 'record')], 'derived', at=2.5, by='scheduler'),      # ... the writer says from what
        deps.record('set', 'se1', [deps.edge('task:win', 'w1', ['out/pass.py'], 'hash'), deps.edge('file:set/NOTE.md', 'n', None, 'hash')], 'derived', at=3, folder=True,
                    parts={'pass.py': 'p', 'NOTE.md': 'n'}, made={'pass.py': ['task:win'], 'NOTE.md': ['file:set/NOTE.md']})]
use_of = lambda recs_: {r['result']: r['use'] for r in deps.invalid(deps.Graph(recs_), 'data', roots=['shot:S1']) if r['class'] == 'authored'}
asked = lambda recs_: sorted((r['result'], r['use']) for r in deps.to_ask(deps.Graph(recs_), ['shot:S1'], change='data'))
ck('A FILE NOBODY IS KNOWN TO HAVE MADE, in the set the shot is made of: every task of that stage that ended before it may have made it, so the film MAY be made of '
   'the work of a candidate that was not elected: its author has use `film?` and is asked about a change (that is the one rule by which an author that goes on in '
   'no film is asked). Once whoever wrote the file says from what (assembled(): one line), the record tells: the candidate is `shown` and is not asked',
   use_of(recs[:1] + NOTE) == {'task:win': 'film', 'task:cand': 'film?'} and asked(recs[:1] + NOTE) == [('task:cand', 'film?'), ('task:win', 'film')]
   and use_of(recs[:1] + NOTE[:3] + SAID + NOTE[4:]) == {'task:win': 'film', 'task:cand': 'shown'} and asked(recs[:1] + NOTE[:3] + SAID + NOTE[4:]) == [('task:win', 'film')],
   [use_of(recs[:1] + NOTE), asked(recs[:1] + NOTE), use_of(recs[:1] + NOTE[:3] + SAID + NOTE[4:]), asked(recs[:1] + NOTE[:3] + SAID + NOTE[4:])])
ck('... and with nothing reached that way the verdict is `holds`, the test ok, the count 0',
   deps.proof_result(deps.Graph(HID[:4] + [deps.record('frames:S1', 'f', [deps.edge('lock:new', 'l2', None, 'record')], 'derived', at=4), HID[6]]))['verdict'] == 'holds'
   and deps.proof_result(deps.Graph(HID[:4] + [deps.record('frames:S1', 'f', [deps.edge('lock:new', 'l2', None, 'record')], 'derived', at=4), HID[6]]))['ok'] is True
   and deps.assumed([]) == dict(n=0, stage=[], maker=[]))
g = deps.Graph(recs)
rows = deps.invalid(g, 'data')
ck('invalid(): a result reached only through an assumed link is not sure, the others are',
   {r['result']: r['sure'] for r in rows} == {'lock:old': True, 'lock:new': True, 'frames:S1': True, 'master:film.mp4': True, 'stage:5': False}, {r['result']: r['sure'] for r in rows})
recs = [deps.record('set', 'v1', [], 'derived', parts={'m': '1'}),
        deps.record('task:w', 'w', [deps.edge('set', 'v1', ['m'], 'hash')], 'authored'),
        deps.record('set', 'v2', [deps.edge('task:w', 'w', None, 'hash')], 'derived', parts={'m': '2'}),
        deps.record('master:film.mp4', 'm', [deps.edge('set', 'v2', None, 'hash')], 'derived')]
ck('a session that rewrote a module had the module before it in view: the succession of versions, not a stale input', not deps.film_stale(deps.Graph(recs)))
far = [deps.record('set', 'v1', [], 'derived', parts={'m': '1'}),
       deps.record('task:w', 'w', [deps.edge('set', 'v1', ['m'], 'hash')], 'authored', at=1),
       deps.record('task:join', 'j', [deps.edge('task:w', 'w', None, 'hash')], 'authored', at=2),        # rewrote what w had written
       deps.record('set', 'v2', [deps.edge('task:join', 'j', None, 'hash')], 'derived', parts={'m': '2'}, at=3),
       deps.record('lock:S', 'l', [deps.edge('set', 'v2', None, 'hash')], 'derived', at=4),
       deps.record('master:film.mp4', 'm', [deps.edge('lock:S', 'l', None, 'record')], 'derived', at=5)]
ck('... and so had a session further back, from whose work the current version was made: nothing is stale', not deps.film_stale(deps.Graph(far)), deps.film_stale(deps.Graph(far)))
also = far[:4] + [deps.record('lock:S', 'l', [deps.edge('set', 'v2', None, 'hash'), deps.edge('task:w', 'w', None, 'hash')], 'derived', at=4), far[5]]
rows_s = deps.film_stale(deps.Graph(also))
ck('... unless the film holds that session\'s work in another way as well (a lock that was given it directly): then it stands on the old version',
   not deps.ok(rows_s) and [(r['result'], r['on'], r['state']) for r in rows_s] == [('task:w', 'set', 'superseded')], rows_s)
look = [deps.record('set', 'v1', [], 'derived', parts={'look.py': '1'}),
        deps.record('lock:S', 'l', [deps.edge('set', 'v1', ['look.py'], 'hash')], 'derived', at=1),
        deps.record('task:look2', 'k', [deps.edge('lock:S', 'l', None, 'hash')], 'authored', at=2),     # was shown the lock's picture
        deps.record('set', 'v2', [deps.edge('task:look2', 'k', None, 'hash')], 'derived', parts={'look.py': '2'}, at=3),
        deps.record('lock:T', 't', [deps.edge('set', 'v2', ['look.py'], 'hash')], 'derived', at=4),
        deps.record('master:film.mp4', 'm', [deps.edge('lock:S', 'l', None, 'record'), deps.edge('lock:T', 't', None, 'record')], 'derived', at=5)]
rows_s = deps.film_stale(deps.Graph(look))
ck('a lock whose picture the author of a new look was shown is in the film itself: it stands on the old look, and the film check says so',
   not deps.ok(rows_s) and [(r['result'], r['on'], r['state']) for r in rows_s] == [('lock:S', 'set', 'superseded')], rows_s)
seen = [deps.record('set', 'v1', [], 'derived', parts={'m': '1', 'n': '1'}),
        deps.record('task:views', 'p', [deps.edge('set', 'v1', ['m', 'n'], 'hash')], 'derived', at=1),  # pictures of the first set
        deps.record('task:r2', 'r', [deps.edge('set', 'v1', ['m'], 'hash'), deps.edge('task:views', 'p', None, 'hash')], 'authored', at=2),
        deps.record('set', 'v2', [deps.edge('task:r2', 'r', None, 'hash')], 'derived', parts={'m': '2', 'n': '1'}, at=3),
        deps.record('lock:S', 'l', [deps.edge('set', 'v2', ['n'], 'hash'), deps.edge('task:r2', 'r', None, 'hash')], 'derived', at=4),   # its copy of m is traced to the task that wrote it
        deps.record('master:film.mp4', 'm', [deps.edge('lock:S', 'l', None, 'record')], 'derived', at=5)]
rows_s = deps.film_stale(deps.Graph(seen))
ck('PIN (two delivered runs read with digests): what the author of the current version was shown stays history when a lock holds that author\'s file itself',
   rows_s == [], rows_s)
mid = [deps.record('set', 'v1', [], 'derived', parts={'m': '1', 'n': '1'}),
       deps.record('task:r2', 'r', [deps.edge('set', 'v1', ['m'], 'hash')], 'authored', at=1),          # wrote m again: a state of the set that no folder keeps
       deps.record('lock:first', 'a', [deps.edge('set', 'v1', ['n'], 'hash'), deps.edge('task:r2', 'r', None, 'hash')], 'derived', at=2),
       deps.record('task:owner', 'o', [deps.edge('task:r2', 'r', None, 'hash'), deps.edge('lock:first', 'a', None, 'hash')], 'authored', at=3),
       deps.record('set', 'v3', [deps.edge('task:owner', 'o', None, 'hash')], 'derived', parts={'m': '3', 'n': '1'}, at=4),
       deps.record('lock:last', 'b', [deps.edge('set', 'v3', ['n'], 'hash'), deps.edge('task:owner', 'o', None, 'hash')], 'derived', at=5),
       deps.record('master:film.mp4', 'm', [deps.edge('lock:last', 'b', None, 'record')], 'derived', at=6)]
rows_s = deps.film_stale(deps.Graph(mid))
ck('PIN: a later round wrote the module once more, with the earlier round\'s module and the earlier lock\'s picture in view: nothing is stale',
   rows_s == [], rows_s)
both = mid[:-1] + [deps.record('master:film.mp4', 'm', [deps.edge('lock:first', 'a', None, 'record'), deps.edge('lock:last', 'b', None, 'record')], 'derived', at=6)]
rows_s = deps.film_stale(deps.Graph(both))
ck('... but a film cut from the earlier lock as well holds two versions of that module, and the check says so',
   not deps.ok(rows_s) and [(r['result'], r['on'], r['state']) for r in rows_s] == [('task:r2', 'set', 'superseded')], rows_s)
# what a session was given is what it had in view, not a piece of the film (the scenes of the loop bench in which a round is kept)
RULES = dict.fromkeys(deps.RULES + ('must_see_ok', 'subject_in_frame_ok'), True)
CHK = lambda held, **fail: dict(record='s/lock/out/check/check.json', held=['data', held], rules=sorted(k for k in RULES if k not in fail), failed=sorted(fail))
lock = lambda rid, ident, data, at, check, *more: deps.record(rid, ident, [deps.edge('data', data, None, 'hash'), deps.edge('task:fix', 'fx', None, 'hash')] + list(more),
                                                           'derived', at=at, check=check)
TIE = lambda rid='lock:new', ident='ln', d='d2': dict(result=rid, record='s/lock/out/check/check.json', version=d, rules=list(deps.RULES), failed=[], seen_by=[],
                                                      **{'is': ident})     # what a decision names as the result that checked it (carry())
D = [deps.record('data', 'd1', [], 'chosen'), deps.record('data', 'd2', [], 'chosen', at=5)]
OLD = deps.record('lock:old', 'lo', [deps.edge('data', 'd1', None, 'hash')], 'derived', at=1)             # the lock the fix author worked from
FIX = deps.record('task:fix', 'fx', [deps.edge('data', 'd1', None, 'hash'), deps.edge('lock:old', 'lo', None, 'hash')], 'authored', at=2)
NEW = deps.record('lock:new', 'ln', [deps.edge('data', 'd2', None, 'hash'), deps.edge('task:fix', 'fx', None, 'hash')], 'derived', at=6, check=CHK('d2'))
SHOT = deps.record('shot:S1', 's2', [deps.edge('lock:new', 'ln', None, 'record')], 'chosen', at=7)
state = lambda recs, roots=('shot:S1',): [(r['result'], r['on'], r['state'], r.get('shown')) for r in deps.film_stale(deps.Graph(recs), roots=list(roots))]
ck('a lock made on the old data that the fix author was SHOWN is not asked to be made again: the row names the author, the data and what it was shown',
   state(D + [OLD, FIX, NEW, SHOT]) == [('task:fix', 'data', 'superseded', ['lock:old'])], state(D + [OLD, FIX, NEW, SHOT]))
SAID = dict(by='fix_ask1', says='nothing in my module depends on what changed', record='s/fix_ask1/work/out/answer.json')
kept = dict(FIX, **{'from': [deps.edge('data', 'd2', None, 'hash'), FIX['from'][1]]}, carried=dict(by='round 1', why='held', checked_by=['lock:new'], ground='statement',
                                                                                              statement=SAID, was=[{'id': 'data', 'is': 'd1', 'now': 'd2'}], check=TIE()))
ck('... and once the author is kept by a recorded decision for the version in use, the film holds and the row of the decision says what it was shown',
   state(D + [OLD, FIX, NEW, SHOT, kept]) == [('task:fix', ['data'], 'carried', ['lock:old'])] and deps.ok(deps.film_stale(deps.Graph(D + [OLD, FIX, NEW, SHOT, kept]), roots=['shot:S1'])),
   state(D + [OLD, FIX, NEW, SHOT, kept]))
third = [deps.record('data', 'd3', [], 'chosen', at=8), deps.record('lock:new', 'ln3', [deps.edge('data', 'd3', None, 'hash'), deps.edge('task:fix', 'fx', None, 'hash')], 'derived', at=9, check=CHK('d3')),
         deps.record('shot:S1', 's3', [deps.edge('lock:new', 'ln3', None, 'record')], 'chosen', at=10)]
ck('... the decision is for that version: after the data changes once more the author is asked again',
   state(D + [OLD, FIX, NEW, SHOT, kept] + third) == [('task:fix', 'data', 'superseded', ['lock:old']), ('task:fix', ['data'], 'carried', None)],
   state(D + [OLD, FIX, NEW, SHOT, kept] + third))
LOOK = deps.record('task:look', 'lk', [deps.edge('lock:old', 'lo', None, 'hash')], 'authored', at=2)         # was given the lock's picture, no file of the data
NEW2 = deps.record('lock:new', 'ln', [deps.edge('data', 'd2', None, 'hash'), deps.edge('task:look', 'lk', None, 'hash')], 'derived', at=6, check=CHK('d2'))
ck('an author who was given no file of the data but a picture made on the old data is named in the same way',
   state(D + [OLD, LOOK, NEW2, SHOT]) == [('task:look', 'data', 'superseded', ['lock:old'])], state(D + [OLD, LOOK, NEW2, SHOT]))
seen2 = dict(LOOK, carried=dict(by='round 1', why='held', checked_by=['lock:new'], ground='statement', statement=SAID, check=TIE(),
                                was=[{'id': 'data', 'is': 'd1', 'now': 'd2', 'shown': ['lock:old']}]))
ck('... and kept by a decision that names what it was shown and the version it was made for; a decision for another version does not count',
   state(D + [OLD, LOOK, NEW2, SHOT, seen2]) == [('task:look', ['data'], 'carried', ['lock:old'])]
   and state(D + [OLD, LOOK, NEW2, SHOT, dict(seen2, carried=dict(seen2['carried'], was=[{'id': 'data', 'is': 'd0', 'now': 'd1'}]))])[0][:3] == ('task:look', 'data', 'superseded'),
   state(D + [OLD, LOOK, NEW2, SHOT, seen2]))
# AN ASSUMED WAY OUT OF A SESSION'S VIEW. A session is given a text nobody is known to have made: the record links it, by the order of events, to what had
# ended by then (here: a program's picture of the lock on the old data). What lies behind such a link is what the session MAY have been shown: it is read
# by the rule of a sure link, and never worse. (Found on the loop bench: four scenes in which nothing upstream changed got the lack `stale_assumed`.)
PROBE = deps.record('task:probe', 'pb', [deps.edge('lock:old', 'lo', None, 'hash')], 'derived', at=1.5)
HAS = lambda basis: deps.record('task:fix', 'fx', [deps.edge('data', 'd2', None, 'hash'), deps.edge('task:probe', 'pb', None, basis)], 'authored', at=5.5)
HASNOT = lambda basis: deps.record('task:fix', 'fx', [deps.edge('task:probe', 'pb', None, basis)], 'authored', at=5.5)
film = lambda recs: deps.film_stale(deps.Graph(recs), roots=['shot:S1'])
told = lambda recs: (deps.verdict(film(recs)), deps.assumed(film(recs)))
ck('the session HAD the version in use before it (its files, a sure link): what else it may have been shown is history, as when the record is sure it was '
   'shown it: no row either way, and the film check holds',
   state(D + [OLD, PROBE, HAS('hash'), NEW, SHOT]) == [] and state(D + [OLD, PROBE, HAS('time'), NEW, SHOT]) == []
   and told(D + [OLD, PROBE, HAS('time'), NEW, SHOT]) == ('holds', dict(n=0, stage=[], maker=[])), state(D + [OLD, PROBE, HAS('time'), NEW, SHOT]))
ck('... THE OTHER SIDE: a session that was given no file of the version in use, did not write it and is kept by no decision. Sure of the link, the check FAILS '
   'and names the session; with the link only assumed the result STAYS COUNTED (`maker`: the film may be made of it) and the verdict is `holds?`',
   state(D + [OLD, PROBE, HASNOT('hash'), NEW, SHOT]) == [('task:fix', 'data', 'superseded', ['lock:old'])]
   and [(r['result'], r['on'], r['state'], r.get('assumed_by')) for r in film(D + [OLD, PROBE, HASNOT('time'), NEW, SHOT])] == [('lock:old', 'data', 'assumed', 'maker')]
   and told(D + [OLD, PROBE, HASNOT('time'), NEW, SHOT]) == ('holds?', dict(n=1, stage=[], maker=['lock:old']))
   and 'the film may be made of it' in deps.verdict_says(film(D + [OLD, PROBE, HASNOT('time'), NEW, SHOT])), film(D + [OLD, PROBE, HASNOT('time'), NEW, SHOT]))
XF = deps.record('file:hand/x.blend', 'hx', [deps.edge('lock:old', 'lo', None, 'time')], 'derived', at=3)     # a file nobody is known to have made, which the lock itself took
XE = deps.edge('file:hand/x.blend', 'hx', None, 'hash')
for label, lock_x in (('the session\'s way is followed first', dict(NEW, **{'from': [XE] + NEW['from']})), ('the program\'s way is followed first', dict(NEW, **{'from': NEW['from'] + [XE]}))):
    rows_x = film(D + [OLD, PROBE, HAS('time'), XF, lock_x, SHOT])
    ck('... THE OTHER SIDE: the same result is ALSO behind a file a PROGRAM took (no session between it and the film): the film may be made of it, it is counted '
       'and said, whatever the session had before it (%s)' % label,
       [(r['result'], r['on'], r['state'], r.get('assumed_by')) for r in rows_x] == [('lock:old', 'data', 'assumed', 'maker')] and deps.verdict(rows_x) == 'holds?'
       and deps.assumed(rows_x) == dict(n=1, stage=[], maker=['lock:old']) and 'the film may be made of it' in deps.verdict_says(rows_x)
       and rows_x[0]['path'] == ['shot:S1', 'lock:new', 'file:hand/x.blend', 'lock:old'], rows_x)
YF = deps.record('file:hand/y.blend', 'hy', [deps.edge('task:probe', 'pb', None, 'time')], 'derived', at=3)    # ... which leads to the result over the SAME step
YE = deps.edge('file:hand/y.blend', 'hy', None, 'hash')                                                        # the session's way takes (the picture)
for label, lock_y in (('the session\'s way is followed first', dict(NEW, **{'from': [YE] + NEW['from']})), ('the program\'s way is followed first', dict(NEW, **{'from': NEW['from'] + [YE]}))):
    rows_y = film(D + [OLD, PROBE, HAS('time'), YF, lock_y, SHOT])
    ck('... and where the program\'s way JOINS the session\'s before the result (both lead over the same picture): counted all the same, with the way that '
       'makes it count (%s)' % label,
       [(r['result'], r['on'], r['state'], r.get('assumed_by')) for r in rows_y] == [('lock:old', 'data', 'assumed', 'maker')] and deps.verdict(rows_y) == 'holds?'
       and rows_y[0]['path'] == ['shot:S1', 'lock:new', 'file:hand/y.blend', 'task:probe', 'lock:old'], rows_y)
SEES = deps.record('task:other', 'ot', [deps.edge('task:probe', 'pb', None, 'time')], 'authored', at=5.6)      # a second session, with no file of the version in use
for label, lock_2 in (('the settled session first', [deps.edge('task:other', 'ot', None, 'hash')] + NEW['from']), ('the other session first', NEW['from'] + [deps.edge('task:other', 'ot', None, 'hash')])):
    rows_2 = film(D + [OLD, PROBE, HAS('time'), SEES, dict(NEW, **{'from': lock_2}), SHOT])
    ck('... TWO SESSIONS may have been shown the result, one that had the version in use and one the sure rule would name: counted, whichever way is '
       'followed first (%s)' % label,
       [(r['result'], r['on'], r['state'], r.get('assumed_by')) for r in rows_2] == [('lock:old', 'data', 'assumed', 'maker')] and deps.verdict(rows_2) == 'holds?', rows_2)
# A SURE LINK COUNTS AT LEAST WHAT AN ASSUMED ONE COUNTS (the review's cases V5 and V5b). The walk stopped every assumed way at what a session was SURE
# to be shown, so one record said `holds` with the session's link to the picture by its bytes, and `holds?` with that link by the order of events, or with
# no session at all. What a session was sure to be shown is said of the session; it does not answer whether the film may be made of the result.
counted = lambda rows: [(r['result'], r['on'], r['state'], r.get('assumed_by')) for r in rows] == [('lock:old', 'data', 'assumed', 'maker')] and deps.verdict(rows) == 'holds?'
for name, far_f, far_e, way in (('the picture the session was shown', YF, YE, ['shot:S1', 'lock:new', 'file:hand/y.blend', 'task:probe', 'lock:old']),
                                ('the old lock itself', XF, XE, ['shot:S1', 'lock:new', 'file:hand/x.blend', 'lock:old'])):
    for label, links in (('the session\'s way is followed first', [far_e] + NEW['from']), ('the program\'s way is followed first', NEW['from'] + [far_e])):
        recs_s = D + [OLD, PROBE, HAS('hash'), far_f, dict(NEW, **{'from': links}), SHOT]
        rows_s, proof_s = film(recs_s), deps.proof_result(deps.Graph(recs_s), ['shot:S1'])
        ck('A SURE LINK COUNTS AT LEAST WHAT AN ASSUMED ONE COUNTS: the session is SURE to have been shown the picture (its bytes) and had the version in use; '
           'the old lock is ALSO behind a file a PROGRAM took, linked by the order of events to %s: counted (`maker`), `holds?`, the proof neither ok nor not, '
           'exactly as with the session\'s link only assumed and as with no session at all (%s)' % (name, label),
           counted(rows_s) and rows_s[0]['path'] == way and proof_s['ok'] is None and proof_s['assumed'] == dict(n=1, stage=[], maker=['lock:old'])
           and counted(film(D + [OLD, PROBE, HAS('time'), far_f, dict(NEW, **{'from': links}), SHOT]))
           and counted(film(D + [OLD, PROBE, far_f, dict(NEW, **{'from': [NEW['from'][0], far_e]}), SHOT])), rows_s)
QUIET = deps.record('task:other', 'ot', [deps.edge('data', 'd2', None, 'hash'), deps.edge('task:probe', 'pb', None, 'time')], 'authored', at=5.6)      # ... one that had it
for label, lock_2 in (('the session that is sure first', [deps.edge('task:other', 'ot', None, 'hash')] + NEW['from']), ('the other session first', NEW['from'] + [deps.edge('task:other', 'ot', None, 'hash')])):
    rows_n, rows_q = film(D + [OLD, PROBE, HAS('hash'), SEES, dict(NEW, **{'from': lock_2}), SHOT]), film(D + [OLD, PROBE, HAS('hash'), QUIET, dict(NEW, **{'from': lock_2}), SHOT])
    ck('... and behind ANOTHER SESSION that may have been shown it, by the order of events: one the sure rule would name: counted, whatever the first session '
       'is sure of; one that had the version in use before it: no row, and the film check holds (%s)' % label,
       counted(rows_n) and rows_q == [] and deps.verdict(rows_q) == 'holds', [rows_n, rows_q])
ST5N = deps.record('stage:5', 's5', [deps.edge('lock:old', 'lo', None, 'time')], 'chosen', at=5.4)           # the list of a stage names the old lock, and the record names
SHOT5N = deps.record('shot:S1', 's2', [deps.edge('lock:new', 'ln', None, 'record'), deps.edge('stage:5', 's5', None, 'time')], 'chosen', at=7)     # nothing in its place
rows_ls, rows_lt = film(D + [OLD, PROBE, HAS('hash'), ST5N, NEW, SHOT5N]), film(D + [OLD, PROBE, HAS('time'), ST5N, NEW, SHOT5N])
ck('... ONLY THE LIST OF A STAGE\'S TASKS stops at what a session was sure to be shown: the sure link says what the result was for (shown to a session that had '
   'the version in use: history), the list adds no row and the check holds; with the session\'s link only assumed the list is all the record has for it, and '
   'it cannot tell: counted, kind `stage`',
   rows_ls == [] and deps.verdict(rows_ls) == 'holds' and [(r['result'], r['on'], r['state'], r.get('assumed_by')) for r in rows_lt] == [('lock:old', 'data', 'assumed', 'stage')]
   and deps.verdict(rows_lt) == 'holds?' and deps.assumed(rows_lt) == dict(n=1, stage=['lock:old'], maker=[]), [rows_ls, rows_lt])
STL = lambda *ids: deps.record('stage:5', 's5', [deps.edge(i, v, None, 'time') for i, v in ids], 'chosen', at=5.4)      # the list of a stage that names ...
OLDB = deps.record('lock:oldb', 'lb', [deps.edge('data', 'd1', None, 'hash')], 'derived', at=1.1)            # ... a second lock on the old data that no picture shows
TOOL = deps.record('task:tool', 'tl', [YE], 'derived', at=3.5)                                               # ... a program's task that took a file nobody made
stays = lambda basis, listed, more=(): film(D + [OLD, PROBE] + list(more) + [HAS(basis), STL(*listed), NEW, SHOT5N])
by_list = lambda rows, who='lock:old': [(r['result'], r['on'], r['state'], r.get('assumed_by')) for r in rows] == [(who, 'data', 'assumed', 'stage')] and deps.verdict(rows) == 'holds?'
ck('... WHAT STAYS, AND HOW FAR IT REACHES (the verifier\'s cases; the old lock behind the picture is the check before this one): no row and `holds` with the '
   'session SURE of the picture, counted `stage` and `holds?` with its link only assumed, where the list names the PICTURE itself, and where it names a '
   'PROGRAM\'s task that took a file nobody is known to have made which leads to the picture (the old lock is not in the list at all: a way that enters a '
   'list stays a way through the list). NOT excused: a second lock on the old data that lies behind nothing the session was shown: counted either way',
   stays('hash', [('task:probe', 'pb')]) == [] and by_list(stays('time', [('task:probe', 'pb')]))
   and stays('hash', [('task:tool', 'tl')], [YF, TOOL]) == [] and by_list(stays('time', [('task:tool', 'tl')], [YF, TOOL]))
   and by_list(stays('hash', [('lock:oldb', 'lb')], [OLDB]), 'lock:oldb') and by_list(stays('time', [('lock:oldb', 'lb')], [OLDB]), 'lock:oldb'),
   [stays(b, l, m) for b in ('hash', 'time') for l, m in (([('task:probe', 'pb')], ()), ([('task:tool', 'tl')], [YF, TOOL]), ([('lock:oldb', 'lb')], [OLDB]))])
MID = deps.record('lock:mid', 'lm', [deps.edge('data', 'd1', None, 'hash')], 'derived', at=1.2)            # a lock on the old data the writer was given (sure)
SIM = deps.record('task:sim', 'sm', [deps.edge('data', 'd1', None, 'hash'), deps.edge('lock:mid', 'lm', None, 'hash'), deps.edge('task:probe', 'pb', None, 'time')], 'authored', at=4)
ASK = deps.record('task:ask', 'ak', [deps.edge('data', 'd2', None, 'hash'), deps.edge('lock:mid', 'lm', None, 'hash')], 'authored', at=5.5)     # asked again on the new data
WROTE = [D[0], deps.record('data', 'd2', [deps.edge('task:sim', 'sm', None, 'hash')], 'chosen', at=5), OLD, MID, PROBE, SIM, ASK,
         deps.record('lock:new', 'ln', [deps.edge('data', 'd2', None, 'hash'), deps.edge('task:ask', 'ak', None, 'hash')], 'derived', at=6, check=CHK('d2')), SHOT]
rows_w = film(WROTE)
ck('the session WROTE the version in use (the writer of a round\'s new data): what it was shown of the earlier version is what it worked from. The row `made` '
   'names what the record is sure it was shown (`shown`) and, apart, what it may have been shown by the order of events (`maybe`); nothing is counted',
   [(r['result'], r['on'], r['state'], r.get('shown'), r.get('maybe')) for r in rows_w] == [('task:sim', 'data', 'made', ['lock:mid'], ['lock:old'])]
   and deps.verdict(rows_w) == 'holds' and deps.assumed(rows_w) == dict(n=0, stage=[], maker=[]), rows_w)
OTHER = deps.record('lock:other', 'lx', [deps.edge('data', 'd1', None, 'hash')], 'derived', at=1.1)
kept_t = dict(kept, **{'from': kept['from'] + [deps.edge('lock:other', 'lx', None, 'time')]})
rows_k = film(D + [OLD, OTHER, FIX, NEW, SHOT, kept_t])
rows_k3 = film(D + [OLD, OTHER, FIX, NEW, SHOT, kept_t] + third)
ck('the session is KEPT by a recorded decision for the version in use: what it may have been shown is named in the row of the decision (`maybe`) and not '
   'counted; when the data changes once more the decision is for a version that is replaced, the sure rule names the session again, and the result counts',
   [(r['result'], r['on'], r['state'], r.get('shown'), r.get('maybe')) for r in rows_k] == [('task:fix', ['data'], 'carried', ['lock:old'], ['lock:other'])]
   and deps.verdict(rows_k) == 'holds' and deps.assumed(rows_k3) == dict(n=1, stage=[], maker=['lock:other'])
   and ('task:fix', 'data', 'superseded') in [(r['result'], r['on'], r['state']) for r in rows_k3], [rows_k, rows_k3])
ZF = deps.record('file:hand/z.txt', 'hz', [deps.edge('lock:old', 'lo', None, 'time')], 'derived', at=3)       # a text nobody is known to have made ...
FIXN = deps.record('task:fix', 'fx', [deps.edge('data', 'd2', None, 'hash')], 'authored', at=5.5)
SEAT = lambda **more: deps.record('task:seat', 'st', [deps.edge('lock:new', 'ln', None, 'hash'), deps.edge('file:hand/z.txt', 'hz', None, 'hash')], 'judgement', at=6.5, **more)
SHOTJ = deps.record('shot:S1', 's2', [deps.edge('lock:new', 'ln', None, 'record'), deps.edge('task:seat', 'st', None, 'record')], 'chosen', at=7)     # ... given to the seat
LINE = dict(by='round 1', why='the seat looked at the new lock', checked_by=['lock:new'], was=[{'id': 'data', 'is': 'd1', 'now': 'd2', 'shown': ['lock:old']}])   # that elected
recs_j = D + [OLD, FIXN, NEW, ZF, SEAT(carried=LINE), SHOTJ]
rows_j, rows_j0, proof_j = film(recs_j), film(D + [OLD, FIXN, NEW, ZF, SEAT(), SHOTJ]), deps.proof_result(deps.Graph(recs_j), ['shot:S1'])
ck('A DECISION SHUTS A DOOR ONLY WHERE IT HAS ITS ROW (MV2\'s planted SH6): a line that names a decision for the version in use on what a JUDGE said keeps '
   'nothing (carry() writes none, and the film check has no row of a decision for it), so it does not settle what the seat MAY have been shown either: the '
   'result behind the text the seat was given stays counted (`maker`), `holds?`, the proof neither ok nor not, row for row as without the line. (An '
   'author\'s decision has its row and names the result there: the check before this one)',
   deps._decided(deps.Graph(recs_j), SEAT(carried=LINE), 'data') and counted(rows_j) and rows_j == rows_j0 and rows_j[0]['path'] == ['shot:S1', 'task:seat', 'file:hand/z.txt', 'lock:old']
   and proof_j['ok'] is None and proof_j['assumed'] == dict(n=1, stage=[], maker=['lock:old']), [rows_j, rows_j0])
RE = deps.record('lock:re', 'lr', [deps.edge('data', 'd2', None, 'hash')], 'derived', at=5.2)                # the same making as lock:old on the data in use
ST5 = deps.record('stage:5', 's5', [deps.edge('lock:old', 'lo', None, 'time'), deps.edge('lock:re', 'lr', None, 'time')], 'chosen', at=5.4)
SHOT5 = deps.record('shot:S1', 's2', [deps.edge('lock:new', 'ln', None, 'record'), deps.edge('lock:re', 'lr', None, 'record'), deps.edge('stage:5', 's5', None, 'time')], 'chosen', at=7)
rows_l = film(D + [OLD, PROBE, HAS('time'), RE, ST5, NEW, SHOT5])
ck('... a result the session\'s view says nothing of is still followed on its other ways: named in the list of a stage\'s tasks it is judged by that list '
   '(here: `replaced` by the same making on the data in use), as if the way through the session were not there',
   [(r['result'], r['state'], r.get('replaced_by')) for r in rows_l] == [('lock:old', 'replaced', 'lock:re')] and deps.verdict(rows_l) == 'holds'
   and deps.settled(rows_l) == dict(replaced={'lock:old': 'lock:re'}, shown={}), rows_l)
FIXL = deps.record('task:fix', 'fx', [deps.edge('data', 'd2', None, 'hash'), deps.edge('stage:5', 's5', None, 'time')], 'authored', at=5.5)     # a settled session linked, by the
rows_v = film(D + [OLD, ST5N, FIXL, NEW, SHOT])                  # order of events, to the record of a stage that is reached in NO other way (the shot does not name it)
rows_vr = film(D + [OLD, RE, ST5, FIXL, NEW, deps.record('shot:S1', 's2', [deps.edge('lock:new', 'ln', None, 'record'), deps.edge('lock:re', 'lr', None, 'record')], 'chosen', at=7)])
ck('THIS IS FOR THE WAYS THROUGH NO STAGE\'S LIST: the list of a stage\'s tasks that is reached ONLY through the view of a settled session, by the order of '
   'events, is still a list, and what it names is judged per thing whoever saw the list: counted (kind `stage`) where the record names nothing that goes on '
   'in its place, `replaced` where it names the same making on the version in use. It is not held back as "what the session may have been shown"',
   [(r['result'], r['on'], r['state'], r.get('assumed_by')) for r in rows_v] == [('lock:old', 'data', 'assumed', 'stage')] and deps.verdict(rows_v) == 'holds?'
   and deps.assumed(rows_v) == dict(n=1, stage=['lock:old'], maker=[])
   and [(r['result'], r['state'], r.get('replaced_by')) for r in rows_vr] == [('lock:old', 'replaced', 'lock:re')] and deps.verdict(rows_vr) == 'holds', [rows_v, rows_vr])
BAKE = deps.record('task:bake', 'bk', [deps.edge('data', 'd1', None, 'hash')], 'derived', at=1)             # a program's result the new lock is made from
NEW3 = deps.record('lock:new', 'ln', [deps.edge('data', 'd2', None, 'hash'), deps.edge('task:fix', 'fx', None, 'hash'), deps.edge('task:bake', 'bk', None, 'hash')], 'derived', at=6, check=CHK('d2'))
FIX3 = dict(kept, **{'from': kept['from'] + [deps.edge('task:bake', 'bk', None, 'hash')]})
ck('what the film is made of by programs alone is never excused by a session that was also shown it: it fails as before',
   ('task:bake', 'data', 'superseded', None) in state(D + [OLD, BAKE, FIX, NEW3, SHOT, FIX3]) and not deps.ok(deps.film_stale(deps.Graph(D + [OLD, BAKE, FIX, NEW3, SHOT, FIX3]), roots=['shot:S1'])),
   state(D + [OLD, BAKE, FIX, NEW3, SHOT, FIX3]))
TWO = deps.record('task:two', 'tw', [deps.edge('lock:old', 'lo', None, 'hash')], 'authored', at=3)          # a second session that was shown the same lock
NEW4 = deps.record('lock:new', 'ln', [deps.edge('data', 'd2', None, 'hash'), deps.edge('task:fix', 'fx', None, 'hash'), deps.edge('task:two', 'tw', None, 'hash')], 'derived', at=6, check=CHK('d2'))
ck('two sessions that were shown the same thing are each asked: the decision about one does not answer for the other',
   sorted(state(D + [OLD, FIX, TWO, NEW4, SHOT, kept]), key=str) == sorted([('task:fix', ['data'], 'carried', ['lock:old']), ('task:two', 'data', 'superseded', ['lock:old'])], key=str),
   state(D + [OLD, FIX, TWO, NEW4, SHOT, kept]))
JUDGE = deps.record('task:seat', 'st', [deps.edge('lock:old', 'lo', None, 'hash')], 'judgement', at=3)        # a verdict the choice names by record
SHOT5 = deps.record('shot:S1', 's2', [deps.edge('lock:new', 'ln', None, 'record'), deps.edge('task:seat', 'st', None, 'record')], 'chosen', at=7)
ck('a judge whose verdict the film stands on by record and who looked at a result on the old data is named too (nobody decides that by program)',
   state(D + [OLD, FIX, NEW, JUDGE, SHOT5, kept]) == [('task:seat', 'data', 'superseded', ['lock:old']), ('task:fix', ['data'], 'carried', ['lock:old'])],
   state(D + [OLD, FIX, NEW, JUDGE, SHOT5, kept]))
with tempfile.TemporaryDirectory() as d:                        # carry(): which inputs a decision is about
    recs = [deps.record('data', 'd1', [], 'chosen'), deps.record('set', 'v1', [], 'derived', parts={'m': '1'}),
            deps.record('task:w', 'w', [deps.edge('data', 'd1', None, 'hash'), deps.edge('set', 'v1', ['m'], 'hash')], 'authored', at=1),
            deps.record('set', 'v2', [deps.edge('task:w', 'w', None, 'hash')], 'derived', parts={'m': '2'}, at=2), deps.record('data', 'd2', [], 'chosen', at=3),
            deps.record('lock:S', 'l', [deps.edge('data', 'd2', None, 'hash'), deps.edge('set', 'v2', None, 'hash')], 'derived', at=4, check=CHK('d2')),
            deps.record('shot:S1', 's', [deps.edge('lock:S', 'l', None, 'record')], 'chosen', at=5)]
    for r in recs:
        deps.note(d, r)
    line = deps.carry(d, 'task:w', by='round 1', why='held', checked_by=['lock:S'], g=deps.load(d), statement=SAID)
    ck('carry(): the decision is about the data that changed; the set this session itself rewrote stays the version it read (history, not a kept input)',
       [(w['id'], w['is'], w['now']) for w in line['carried']['was']] == [('data', 'd1', 'd2')] and {e['id']: e['is'] for e in line['from']} == {'data': 'd2', 'set': 'v1'}
       and deps.film_stale(deps.load(d), roots=['shot:S1'])[0]['state'] == 'carried' and deps.ok(deps.film_stale(deps.load(d), roots=['shot:S1']))
       and deps.carry(d, 'task:w', by='round 1', why='again', g=deps.load(d), statement=SAID) is None, line)
    rows_c = deps.film_stale(deps.Graph(D + [OLD, LOOK, NEW2, SHOT]), roots=['shot:S1'])
    for r in D + [OLD, LOOK, NEW2, SHOT]:
        deps.note(d + '/b', r)
    line = deps.carry(d + '/b', 'task:look', by='round 1', why='held', checked_by=['lock:new'], g=deps.load(d + '/b'), about=['data'], shown=rows_c)
    ck('carry(): a session that was only shown something of the replaced version is kept by a line of its own, which says what it was shown and that nobody asked',
       line is not None and line['carried']['was'] == [{'id': 'data', 'is': 'd1', 'now': 'd2', 'shown': ['lock:old']}] and line['from'] == LOOK['from']
       and line['carried']['ground'] == 'unverified' and deps.ok(deps.film_stale(deps.load(d + '/b'), roots=['shot:S1']))
       and [(f['result'], f['given'], f['shown']) for f in deps.findings(deps.film_stale(deps.load(d + '/b'), roots=['shot:S1']))] == [('task:look', False, ['lock:old'])], line)
# a session that was shown the data stands on it by what it was shown: what programs say of its programs is no evidence about the session
old_line = dict(FIX, **{'from': [deps.edge('data', 'd2', None, 'hash'), FIX['from'][1]]}, carried=dict(by='round 1', why='none of its programs reads the data itself',
                                                                                                  checked_by=['lock:new'], was=[{'id': 'data', 'is': 'd1', 'now': 'd2'}]))
rows_u = deps.film_stale(deps.Graph(D + [OLD, FIX, NEW, SHOT, old_line]), roots=['shot:S1'])
ck('a decision that keeps an author without a statement of the author (a line as the module wrote it before this rule, or ground unverified) is listed as '
   'what it is: unverified. The film may be made (ok), the strict form refuses, and the verdict is `findings`, never `holds`',
   [(r['result'], r['state'], r['ground'], r['given'], r.get('shown')) for r in rows_u] == [('task:fix', 'unverified', 'unverified', True, ['lock:old'])]
   and deps.ok(rows_u) and not deps.ok(rows_u, strict=True) and deps.verdict(rows_u) == 'findings'
   and rows_u == deps.film_stale(deps.Graph(D + [OLD, FIX, NEW, SHOT, dict(old_line, carried=dict(old_line['carried'], ground='unverified'))]), roots=['shot:S1']), rows_u)
fnd = deps.findings(rows_u)
ck('findings(): one finding for that author, which names it, what was replaced, who decided, that the session had the files themselves, what else it was shown, '
   'and says in words that the film may hold values taken from the replaced version and that no check looks for them',
   len(fnd) == 1 and (fnd[0]['result'], fnd[0]['on'], fnd[0]['by'], fnd[0]['given'], fnd[0]['shown']) == ('task:fix', ['data'], 'round 1', True, ['lock:old'])
   and 'without asking the author again' in fnd[0]['says'] and 'no check looks for them' in fnd[0]['says'], fnd)
FILM_U = deps.record('master:film.mp4', 'mm', [deps.edge('shot:S1', 's2', None, 'record')], 'derived', at=8)
res_u = deps.proof_result(deps.Graph(D + [OLD, FIX, NEW, SHOT, old_line, FILM_U]))
ck('proof_result(): a film with an author kept unverified is not ok on that ground: ok False, verdict `findings`, the finding in the result, and the sentence '
   'says NOT VERIFIED and names the author; the same film with the author kept on its statement is ok and the sentence says that a statement is no verification',
   res_u['ok'] is False and res_u['verdict'] == 'findings' and [x['result'] for x in res_u['findings']] == ['task:fix'] and 'NOT VERIFIED' in res_u['says']
   and 'task:fix' in res_u['says'] and deps.proof_result(deps.Graph(D + [OLD, FIX, NEW, SHOT, kept, FILM_U]))['ok'] is True
   and deps.proof_result(deps.Graph(D + [OLD, FIX, NEW, SHOT, kept, FILM_U]))['verdict'] == 'holds'
   and 'which is no verification' in deps.proof_result(deps.Graph(D + [OLD, FIX, NEW, SHOT, kept, FILM_U]))['says'], res_u['says'])
FR_N = deps.record('frames:S1', 'fn', [deps.edge('shot:S1', 's2', None, 'record')], 'derived', at=7.5)      # the farm rendered; no master was made
gn = deps.Graph(D + [OLD, FIX, NEW, SHOT, old_line, FR_N])
ck('a run that has frames from the farm and no master (a partial film, a master cut elsewhere) is followed back from its frames at the end of a stage: '
   'handed() names them and the check on them gives the same NOT VERIFIED, in a sentence that says there is no master; with a master the master is followed back',
   deps.delivered(gn) == [] and deps.handed(gn) == ['frames:S1'] and deps.proof_result(gn)['ok'] is None
   and deps.proof_result(gn, deps.handed(gn))['verdict'] == 'findings' and deps.proof_result(gn, deps.handed(gn))['ok'] is False
   and 'The run has no master; the frames (frames:S1)' in deps.proof_result(gn, deps.handed(gn))['says']
   and deps.handed(deps.Graph(D + [OLD, FIX, NEW, SHOT, old_line, FR_N, FILM_U])) == ['master:film.mp4'] and deps.handed(deps.Graph(D + [OLD, FIX, NEW, SHOT])) == [],
   deps.proof_result(gn, deps.handed(gn))['says'])
with tempfile.TemporaryDirectory() as d:
    for r in D + [OLD, FIX, NEW, SHOT, FR_N]:
        deps.note(d, r)
    deps.carry(d, 'task:fix', by='round 1', why='not asked', checked_by=['lock:new'], g=deps.load(d), about=['data'])
    told = []
    none = deps.stage_end(d, '7-film', {}, told.append)
    quiet = none is None and not told and not (Path(d) / 'film').exists()
    deps.stage_end(d, '7-film', dict(deps=True), told.append)
    lack = json.loads((Path(d) / 'film' / 'delivery.json').read_text())['lacks']
    ck('stage_end() on such a run, with a gate that asked for no verdict: the delivery record of the scene gets the sentence that the author was kept without '
       'being asked (key `stale`, the author by name), RUN/deps/film.json has verdict `findings`, the log says NOT VERIFIED; with the key off nothing is written',
       quiet and 'NOT VERIFIED' in lack['stale']['what'] and 'task:fix' in lack['stale']['what'] and 'no master' in lack['stale']['why']
       and json.loads((Path(d) / 'deps' / 'film.json').read_text())['verdict'] == 'findings' and any('NOT VERIFIED (1 finding(s))' in x for x in told), [lack, told])
    deps.carry(d, 'task:fix', by='round 1', why='asked', checked_by=['lock:new'], g=deps.load(d), about=['data'], statement=SAID)
    deps.stage_end(d, '7-film', dict(deps=True), told.append)
    ck('... and once the author has answered, the next stage end takes the sentence back',
       'stale' not in json.loads((Path(d) / 'film' / 'delivery.json').read_text())['lacks'] and 'NOTHING STALE IN THE FILM (at the end of stage 7-film): holds. ' in told[-1], told[-1:])
rows_k = deps.film_stale(deps.Graph(D + [OLD, FIX, NEW, SHOT, kept]), roots=['shot:S1'])
ck('a decision on the author\'s statement is listed as carried, with who said it, what was said and where the answer lies; no finding',
   [(r['state'], r['ground'], r['statement']) for r in rows_k] == [('carried', 'statement', SAID)] and not deps.findings(rows_k) and deps.verdict(rows_k) == 'holds', rows_k)
ASK = deps.record('task:fix_ask1', 'fa', [deps.edge('data', 'd2', None, 'hash'), deps.edge('task:fix', 'fx', None, 'hash'), deps.edge('lock:old', 'lo', None, 'hash')],
                  'authored', at=5)                         # asked again: given the data in use, its own module and the picture it had worked from
NEWA = deps.record('lock:new', 'la', [deps.edge('data', 'd2', None, 'hash'), deps.edge('task:fix_ask1', 'fa', None, 'hash')], 'derived', at=6, check=CHK('d2'))
SHOTA = deps.record('shot:S1', 'sa', [deps.edge('lock:new', 'la', None, 'record')], 'chosen', at=7)
ck('the author who is asked again and writes its work again: the new session was given the version in use itself, so the module and the picture of the earlier '
   'version that it was shown are what it worked on, not what its work stands on: nothing is stale, nothing to decide, no finding',
   deps.film_stale(deps.Graph(D + [OLD, FIX, ASK, NEWA, SHOTA]), roots=['shot:S1']) == [] and deps.to_ask(deps.Graph(D + [OLD, FIX, ASK, NEWA, SHOTA]), roots=['shot:S1']) == [],
   deps.film_stale(deps.Graph(D + [OLD, FIX, ASK, NEWA, SHOTA]), roots=['shot:S1']))
LATE = deps.record('task:late', 'lt', [deps.edge('data', 'd2', None, 'hash'), deps.edge('lock:old', 'lo', None, 'hash')], 'authored', at=5)     # no author asked again:
NEWL = deps.record('lock:new', 'll', [deps.edge('data', 'd2', None, 'hash'), deps.edge('task:late', 'lt', None, 'hash')], 'derived', at=6)       # any later session
SHOTL = deps.record('shot:S1', 'sl', [deps.edge('lock:new', 'll', None, 'record')], 'chosen', at=7)
FILML = deps.record('master:film.mp4', 'ml', [deps.edge('shot:S1', 'sl', None, 'record')], 'derived', at=8)
late = deps.Graph(D + [OLD, LATE, NEWL, SHOTL, FILML])
ck('LIMIT, NOT COVERED (stated in docs/DEPS.md, on the owner\'s list): a session that was given the data in use and, beside it, a picture made from the EARLIER '
   'data is NOT named, although it may have copied a number off that picture. film_stale() has no row for it, to_ask() does not ask it, findings() is empty '
   'and the verdict is `holds`: the record does not see this case, and this test pins that it does not, so that nobody reads it as covered',
   deps.film_stale(late) == [] and deps.to_ask(late) == [] and deps.findings(deps.film_stale(late)) == [] and deps.verdict(deps.film_stale(late)) == 'holds'
   and deps.proof_result(late)['ok'] is True
   and any(e['id'] == 'data' and e['is'] == 'd1' for e in late.current('lock:old')['from']) and any(e['id'] == 'lock:old' for e in late.current('task:late')['from']),
   deps.film_stale(late))
ck('... the same session WITHOUT the files of the data in use is named (what it was shown is then all it had of the data)',
   [(r['result'], r['on'], r['state'], r.get('shown')) for r in deps.film_stale(deps.Graph(D + [OLD, dict(LATE, **{'from': [LATE['from'][1]]}), NEWL, SHOTL, FILML]))]
   == [('task:late', 'data', 'superseded', ['lock:old'])])
ck('PIN OF THE LIMIT (L2): only a RECORDED link to the version in use makes what else the session was shown history. A link to the data in use that is merely '
   'assumed from the order of events (basis `time`) does not: the session is named as if it had none',
   [(r['result'], r['on'], r['state'], r.get('shown')) for r in deps.film_stale(deps.Graph(D + [OLD, dict(LATE, **{'from': [deps.edge('data', 'd2', None, 'time'), LATE['from'][1]]}),
                                                                                                   NEWL, SHOTL, FILML]))] == [('task:late', 'data', 'superseded', ['lock:old'])]
   and not deps._has(deps.Graph(D + [OLD, dict(LATE, **{'from': [deps.edge('data', 'd2', None, 'time'), LATE['from'][1]]}), NEWL, SHOTL, FILML]),
                     dict(LATE, **{'from': [deps.edge('data', 'd2', None, 'time'), LATE['from'][1]]}), 'data') and deps._has(late, LATE, 'data'))
ck('... but only for the version it was given: after the data changes once more that session is asked like any other (it had the files of a replaced version)',
   [(a['result'], a['on'], a['was'], a['now'], a['given']) for a in deps.to_ask(deps.Graph(D + [OLD, FIX, ASK, NEWA, SHOTA] + [
       deps.record('data', 'd3', [], 'chosen', at=8), deps.record('lock:new', 'la3', [deps.edge('data', 'd3', None, 'hash'), deps.edge('task:fix_ask1', 'fa', None, 'hash')],
                                                                 'derived', at=9),
       deps.record('shot:S1', 'sa3', [deps.edge('lock:new', 'la3', None, 'record')], 'chosen', at=10)]), roots=['shot:S1'])] == [('task:fix_ask1', 'data', 'd2', 'd3', True)])
ck('... and a session whose link to the data was only moved to the version in use by a decision never saw that version: what it was shown stays said of it',
   not deps._has(deps.Graph(D + [OLD, FIX, NEW, SHOT, kept]), kept, 'data') and deps._has(deps.Graph(D + [OLD, FIX, ASK, NEWA, SHOTA]), ASK, 'data')
   and not deps._has(deps.Graph(D + [OLD, FIX, NEW, SHOT]), FIX, 'data'))
ck('to_ask(): before a change is kept, the authors to ask again: the session, what was replaced, the version it saw and the one in use, whether it had the files '
   'themselves, what else it was shown; an author kept unverified can still be asked, one kept on its statement is not asked again',
   deps.to_ask(deps.Graph(D + [OLD, FIX, NEW, SHOT]), roots=['shot:S1']) == [dict(result='task:fix', on='data', was='d1', now='d2', given=True, shown=['lock:old'],
                                                                                 state='superseded', use='film', path=['shot:S1', 'lock:new', 'task:fix'],
                                                                                 ways=[dict(kind='module', by='lock:new', lock='lock:new', shot='S1')])]
   and [(a['result'], a['was'], a['now'], a['state']) for a in deps.to_ask(deps.Graph(D + [OLD, FIX, NEW, SHOT, old_line]), roots=['shot:S1'])] == [
       ('task:fix', 'd1', 'd2', 'unverified')]
   and deps.to_ask(deps.Graph(D + [OLD, FIX, NEW, SHOT, kept]), roots=['shot:S1']) == []
   and [(a['result'], a['given'], a['shown']) for a in deps.to_ask(deps.Graph(D + [OLD, LOOK, NEW2, SHOT]), roots=['shot:S1'])] == [('task:look', False, ['lock:old'])],
   deps.to_ask(deps.Graph(D + [OLD, FIX, NEW, SHOT]), roots=['shot:S1']))
with tempfile.TemporaryDirectory() as d:
    for r in D + [OLD, FIX, NEW, SHOT]:
        deps.note(d, r)
    n0 = len((Path(d) / deps.LOG).read_text().splitlines())
    shown_now = lambda: deps.film_stale(deps.load(d), roots=['shot:S1'])
    refused = [_raises(lambda: deps.carry(d, 'task:fix', by='r', why='w', g=deps.load(d), ground='verified')),
           _raises(lambda: deps.carry(d, 'task:fix', by='r', why='w', g=deps.load(d), ground='statement')),
           _raises(lambda: deps.carry(d, 'task:fix', by='r', why='w', g=deps.load(d), statement=dict(by='fix_ask1'))),
           _raises(lambda: deps.carry(d, 'task:fix', by='r', why='w', g=deps.load(d), statement=dict(says='nothing depends')))]
    ck('carry() knows two grounds and no third (nothing can be recorded as verified); a statement names who made it and what was said; a refused call writes nothing',
       all(refused) and len((Path(d) / deps.LOG).read_text().splitlines()) == n0 and deps.GROUNDS == ('statement', 'unverified'), refused)
    first_line = deps.carry(d, 'task:fix', by='round 1', why='not asked: no home', checked_by=['lock:new'], g=deps.load(d), about=['data'], shown=shown_now())
    same = deps.carry(d, 'task:fix', by='round 1', why='not asked: no home', checked_by=['lock:new'], g=deps.load(d), about=['data'], shown=shown_now())
    mid_v = deps.verdict(shown_now())
    up = deps.carry(d, 'task:fix', by='round 1', why='the author answered', checked_by=['lock:new'], g=deps.load(d), about=['data'], shown=shown_now(), statement=SAID)
    down = deps.carry(d, 'task:fix', by='round 1', why='not asked', checked_by=['lock:new'], g=deps.load(d), about=['data'], shown=shown_now())
    ck('carry(): kept without asking is ground `unverified` (the default: nothing is called checked that was not); the same decision again writes nothing; when '
       'the author\'s answer comes later the decision for the same version is replaced by the statement; a statement is not taken back by a later call without one',
       first_line['carried']['ground'] == 'unverified' and 'statement' not in first_line['carried'] and same is None and mid_v == 'findings'
       and up is not None and up['carried']['ground'] == 'statement' and up['carried']['statement'] == SAID and up['carried']['was'] == first_line['carried']['was']
       and down is None and deps.verdict(shown_now()) == 'holds' and len((Path(d) / deps.LOG).read_text().splitlines()) == n0 + 2, [first_line, up, down])
# the four questions about what a decision may keep (each with its answer as a check)
first = lock('lock:fix', 'lf', 'd1', 3, CHK('d1'))                                                          # the lock of the fix author's module on the earlier data
said = lambda new: deps.checked(deps.Graph(D + [OLD, FIX, first, new, SHOT]), 'lock:new', 'data')
got, no = said(lock('lock:new', 'ln', 'd2', 6, CHK('d2')))
ck('(1) checked(): the lock made again from the author\'s work is a check of that work against the data in use when its record names that version and the '
   'three rules that hold the file to the data held; the answer names the record, the rules and that no seat has looked yet',
   no is None and got['result'] == 'lock:new' and got['record'].endswith('check.json') and got['version'] == 'd2' and set(deps.RULES) <= set(got['rules'])
   and got['seen_by'] == [], [got, no])
ck('(1) ... a number of the earlier data written into what the data drives: the lock made again fails data_match_ok, it is no check, and the reason says so',
   said(lock('lock:new', 'ln', 'd2', 6, CHK('d2', data_match_ok=1)))[0] is None and 'data_match_ok' in said(lock('lock:new', 'ln', 'd2', 6, CHK('d2', data_match_ok=1)))[1],
   said(lock('lock:new', 'ln', 'd2', 6, CHK('d2', data_match_ok=1))))
got, no = said(lock('lock:new', 'ln', 'd2', 6, CHK('d2', must_see_ok=1)))
ck('(1) ... a number read off the earlier lock and written into the camera, so that a rule of the picture that held on the earlier data fails on the new: no check, '
   'and the reason names the rule and the lock on which it held', got is None and 'must_see_ok' in no and 'lock:fix' in no, [got, no])
got, no = deps.checked(deps.Graph(D + [OLD, FIX, lock('lock:fix', 'lf', 'd1', 3, CHK('d1', must_see_ok=1)), lock('lock:new', 'ln', 'd2', 6, CHK('d2', must_see_ok=1)), SHOT]),
                       'lock:new', 'data')
ck('(1) ... a rule that had failed on the earlier data as well is no news of the change (the round did not break it): the check stands and names it as failed',
   no is None and got['failed'] == ['must_see_ok'], [got, no])
ck('(1) ... without a lock of the same making on the earlier data to compare with, any failed rule is no check',
   deps.checked(deps.Graph(D + [OLD, FIX, lock('lock:new', 'ln', 'd2', 6, CHK('d2', must_see_ok=1)), SHOT]), 'lock:new', 'data')[0] is None)
ck('(1) ... a lock that was given the new data but whose check record names the earlier version, or none, or says nothing of the three rules, is no check',
   said(lock('lock:new', 'ln', 'd2', 6, CHK('d1')))[0] is None and said(lock('lock:new', 'ln', 'd2', 6, dict(CHK('d2'), held=None)))[0] is None
   and said(lock('lock:new', 'ln', 'd2', 6, dict(CHK('d2'), rules=['must_see_ok'])))[0] is None
   and said(deps.record('lock:new', 'ln', NEW['from'], 'derived', at=6))[0] is None,
   [said(lock('lock:new', 'ln', 'd2', 6, CHK('d1')))[1], said(lock('lock:new', 'ln', 'd2', 6, dict(CHK('d2'), held=None)))[1]])
SEAT = deps.record('task:seat2', 's2', [deps.edge('lock:new', 'ln', None, 'hash')], 'judgement', at=7)       # was given a picture of the lock made again
ck('(1) ... what the rules of a lock do not measure is seen by a seat or not at all: the answer names the seats that were given this version of the lock',
   deps.checked(deps.Graph(D + [OLD, FIX, first, lock('lock:new', 'ln', 'd2', 6, CHK('d2')), SHOT, SEAT]), 'lock:new', 'data')[0]['seen_by'] == ['task:seat2']
   and deps.checked(deps.Graph(D + [OLD, FIX, first, lock('lock:new', 'ln', 'd2', 6, CHK('d2')), SHOT, dict(SEAT, **{'from': [deps.edge('lock:new', 'other', None, 'hash')]})]),
                    'lock:new', 'data')[0]['seen_by'] == [])
with tempfile.TemporaryDirectory() as d:
    def laid(name, recs):
        for r in recs:
            deps.note(Path(d) / name, r)
        return Path(d) / name
    lines = lambda run: len((run / deps.LOG).read_text().splitlines())
    stale = lambda run, roots=('shot:S1',): sorted((r['result'], r['on']) for r in deps.film_stale(deps.load(run), roots=list(roots)) if r['state'] == 'superseded')
    # (2) one decision per session and per version
    run = laid('two', D + [OLD, FIX, first, lock('lock:new', 'ln', 'd2', 6, CHK('d2')), SHOT])
    one = deps.carry(run, 'task:fix', by='round 1', why='held', checked_by=['lock:new'], g=deps.load(run), about=['data'],
                     shown=deps.film_stale(deps.load(run), roots=['shot:S1']), statement=SAID)
    held = not stale(run) and deps.verdict(deps.film_stale(deps.load(run), roots=['shot:S1'])) == 'holds'
    for r in third:
        deps.note(run, r)
    asked = stale(run)
    lapsed = [(r['state'], r.get('lapsed')) for r in deps.film_stale(deps.load(run), roots=['shot:S1']) if r['result'] == 'task:fix' and isinstance(r['on'], list)]
    again = [(a['result'], a['on'], a['now'], a['state']) for a in deps.to_ask(deps.load(run), roots=['shot:S1'])]
    two = deps.carry(run, 'task:fix', by='round 2', why='held again', checked_by=['lock:new'], g=deps.load(run), about=['data'],
                     shown=deps.film_stale(deps.load(run), roots=['shot:S1']))
    ck('(2) one decision per session and per version: the decision of round 1 names the version it was made for; a third version of the data asks the author '
       'again (the statement it made for the second version answers for nothing now: its row says lapsed); the decision of round 2 names the new version and '
       'keeps the history of the first, and since nobody asked the author this time it is a finding',
       held and one['carried']['was'][0]['now'] == 'd2' and asked == [('task:fix', 'data')] and lapsed == [('carried', True)]
       and again == [('task:fix', 'data', 'd3', 'superseded')] and not stale(run)
       and [(w['is'], w['now']) for w in two['carried']['was'] if w['id'] == 'data'] == [('d1', 'd2'), ('d2', 'd3')] and two['carried']['ground'] == 'unverified'
       and 'statement' not in two['carried'] and deps.verdict(deps.film_stale(deps.load(run), roots=['shot:S1'])) == 'findings', [one, asked, lapsed, again, two])
    # ONE DOOR, ONE CHECK (the review's cases B, C1, C2): no ground is written past the check of the lock made again on the data in use
    run = laid('B', D + [OLD, FIX, first, lock('lock:new', 'ln', 'd2', 6, CHK('d2', data_match_ok=1)), SHOT])
    n0 = lines(run)
    got_b = [deps.carry(run, 'task:fix', by='round 1', why='the author says so', checked_by=['lock:new'], g=deps.load(run), about=['data'],
                        shown=deps.film_stale(deps.load(run), roots=['shot:S1']), **kw) for kw in (dict(statement=SAID), dict(ground='statement', statement=SAID), {}, dict(ground='unverified'))]
    ck('B: the lock made again FAILS data_match_ok on the data in use: carry() writes nothing, with the author\'s statement or without (a statement never outweighs a '
       'rule that failed); the author goes on failing the film check, and kept_check() names the rule',
       got_b == [None] * 4 and lines(run) == n0 and stale(run) == [('task:fix', 'data')]
       and 'data_match_ok' in deps.kept_check(deps.load(run), 'task:fix', 'data', ['lock:new'])[1]
       and 'data_match_ok' in deps.kept_check(deps.load(run), 'task:fix', 'data')[1] and deps.kept_check(deps.load(run), 'task:fix', 'data', ['lock:new'])[0] is None, got_b)
    ck('... the door takes the name of the lock\'s task as well as the id of the result, looks for itself when it is handed no result of the record, and never takes '
       'a result that was not made from the author\'s work by a program',
       all(deps.kept_check(deps.load(laid('B2', D + [OLD, FIX, first, NEW, SHOT])), 'task:fix', 'data', by)[0]['result'] == 'lock:new' for by in (['lock:new'], ['lock_new'], ['the rules'], ()))
       and deps.kept_check(deps.load(run.parent / 'B2'), 'task:fix', 'data', ['lock:old'])[0] is None
       and 'was not made by a program from the work of task:fix' in deps.kept_check(deps.load(run.parent / 'B2'), 'task:fix', 'data', ['lock:old'])[1]
       and deps.kept_check(deps.load(run.parent / 'B2'), 'task:fix', 'data')[0]['is'] == 'ln')
    run = laid('C', D + [OLD, FIX, first, NEW, SHOT])
    c0 = deps.carry(run, 'task:fix', by='round 1', why='not asked', checked_by=['lock:new'], g=deps.load(run), about=['data'], shown=deps.film_stale(deps.load(run), roots=['shot:S1']))
    tied = (c0['carried']['check']['result'], c0['carried']['check']['is'], c0['carried']['ground'])
    deps.note(run, lock('lock:new', 'ln9', 'd2', 8, CHK('d2', data_match_ok=1)))      # the lock is made again from the same work on the same data, and fails
    deps.note(run, deps.record('shot:S1', 's9', [deps.edge('lock:new', 'ln9', None, 'record')], 'chosen', at=9))
    rows_c1 = deps.film_stale(deps.load(run), roots=['shot:S1'])
    lapse = [(r['result'], r['state'], r.get('check_lapsed')) for r in rows_c1]
    n1 = lines(run)
    res_c1 = deps.settle(run, ['shot:S1'], by='round 1', cfg=dict(deps=True), read=deps.load, statements={'task:fix': SAID})
    rows_after = deps.film_stale(deps.load(run), roots=['shot:S1'])
    ck('C1: an author kept unverified while the lock held; the lock is made again and fails the rule. The decision is tied to the lock that checked it, by its '
       'identity: it does not outlive that lock (the row says so and stays a finding), and settle() with the author\'s statement does NOT raise it to a statement: '
       'the check is asked again on what is in use, fails, nothing is written, the row says why',
       tied == ('lock:new', 'ln', 'unverified') and lapse[0][:2] == ('task:fix', 'unverified') and 'was made again since' in lapse[0][2]
       and res_c1['carried'] == [] and lines(run) == n1 and [(r['state'], 'data_match_ok' in (r.get('open') or '')) for r in res_c1['listed'] if r['result'] == 'task:fix'] == [('unverified', True)]
       and deps.verdict(rows_after) == 'findings' and [f['result'] for f in res_c1['findings']] == ['task:fix'] and 'does not stand as it was written' in res_c1['findings'][0]['says']
       and 'data_match_ok' in res_c1['findings'][0]['says'] and [a['result'] for a in deps.to_ask(deps.load(run), roots=['shot:S1'])] == ['task:fix'], [lapse, res_c1])
    c2 = deps.carry(run, 'task:fix', by='round 1', why='the author answered', checked_by=['lock:new'], g=deps.load(run), about=['data'], statement=SAID)
    ck('C2: the same through carry(): nothing is written, the film check stays `findings`',
       c2 is None and lines(run) == n1 and deps.verdict(deps.film_stale(deps.load(run), roots=['shot:S1'])) == 'findings')
    deps.note(run, lock('lock:new', 'ln10', 'd2', 10, CHK('d2')))                     # made once more, and holds
    deps.note(run, deps.record('shot:S1', 's10', [deps.edge('lock:new', 'ln10', None, 'record')], 'chosen', at=11))
    still = [(r['state'], bool(r.get('check_lapsed'))) for r in deps.film_stale(deps.load(run), roots=['shot:S1'])]
    c3 = deps.carry(run, 'task:fix', by='round 1', why='not asked', checked_by=['lock:new'], g=deps.load(run), about=[])
    mid_c = [(r['state'], bool(r.get('check_lapsed')), r['check']['is']) for r in deps.film_stale(deps.load(run), roots=['shot:S1'])]
    res_c3 = deps.settle(run, ['shot:S1'], by='round 1', cfg=dict(deps=True), read=deps.load, statements={'task:fix': SAID})
    ck('... when the lock made once more HOLDS, the decision is still the earlier lock\'s until the check is asked again: carry() then writes it anew, tied to the '
       'lock in use (unverified, no lapse), and only now the author\'s statement raises it: the film check holds',
       still == [('unverified', True)] and c3 is not None and c3['carried']['check']['is'] == 'ln10' and c3['carried']['ground'] == 'unverified'
       and mid_c == [('unverified', False, 'ln10')] and [(c['id'], c['carried']['ground'], c['carried']['check']['is']) for c in res_c3['carried']] == [('task:fix', 'statement', 'ln10')]
       and deps.verdict(deps.film_stale(deps.load(run), roots=['shot:S1'])) == 'holds', [still, c3, mid_c, res_c3['carried']])
    run = laid('C4', D + [OLD, FIX, first, NEW, SHOT])
    deps.carry(run, 'task:fix', by='round 1', why='asked', checked_by=['lock:new'], g=deps.load(run), about=['data'], statement=SAID)
    deps.note(run, lock('lock:other', 'lz', 'd2', 8, CHK('d2')))                      # another lock of the same work is elected: the one that checked the decision
    deps.note(run, deps.record('shot:S1', 's8', [deps.edge('lock:other', 'lz', None, 'record')], 'chosen', at=9))      # is no longer among what goes on
    rows_c4 = deps.film_stale(deps.load(run), roots=['shot:S1'])
    ck('... a decision whose checking result is no longer among what goes on (another lock of the same work was elected) does not stand either, also one on a '
       'statement: unverified, a finding, with the reason; asked again on the lock that goes on it stands',
       [(r['state'], r['ground'], 'is not among what goes on' in (r.get('check_lapsed') or '')) for r in rows_c4] == [('unverified', 'statement', True)]
       and deps.verdict(rows_c4) == 'findings' and 'on the author\'s statement' in deps.findings(rows_c4)[0]['says']
       and deps.carry(run, 'task:fix', by='round 1', why='asked', g=deps.load(run), about=[], statement=SAID)['carried']['check']['result'] == 'lock:other'
       and deps.verdict(deps.film_stale(deps.load(run), roots=['shot:S1'])) == 'holds', rows_c4)
    ck('... and a line written past the door (a decision that names no result that checked it) keeps nothing as a statement: unverified, said',
       [(r['state'], 'names no result that checked it' in (r.get('check_lapsed') or '')) for r in deps.film_stale(deps.Graph(D + [OLD, FIX, NEW, SHOT, dict(
           kept, carried={k: v for k, v in kept['carried'].items() if k != 'check'})]), roots=['shot:S1'])] == [('unverified', True)])
    # (3) a stale lock the film stands on by programs alone
    FRAMES = deps.record('frames:S1', 'fr', [deps.edge('lock:old', 'lo', None, 'record')], 'derived', at=7)      # the farm rendered the lock on the earlier data
    FILM = deps.record('master:film.mp4', 'mm', [deps.edge('frames:S1', 'fr', None, 'record')], 'derived', at=8)
    run = laid('three', D + [OLD, FIX, first, lock('lock:new', 'ln', 'd2', 6, CHK('d2')), SHOT, FRAMES, FILM])
    n0, before = lines(run), stale(run, ['master:film.mp4'])
    res = deps.settle(run, ['master:film.mp4'], by='round 1', cfg=dict(deps=True), read=deps.load)
    none = deps.carry(run, 'lock:old', by='round 1', why='it was only a little stale', checked_by=['nobody'], g=deps.load(run))
    untouched = lines(run) == n0
    deps.note(run, dict(OLD, **{'from': [deps.edge('data', 'd2', None, 'hash')]}, carried=dict(by='x', why='y', checked_by=[], was=[{'id': 'data', 'is': 'd1', 'now': 'd2'}])))
    ck('(3) a lock on the earlier data left in the film (the frames were rendered from it) is never excused: the film check names it, settle() leaves it, carry() '
       'writes nothing for a result a program made, and a line written past carry() that claims to keep it keeps nothing',
       before == [('lock:old', 'data')] and [r['result'] for r in res['left']] == ['lock:old'] and not res['carried'] and none is None and untouched
       and stale(run, ['master:film.mp4']) == [('lock:old', 'data')] and not deps.ok(deps.film_stale(deps.load(run))), [before, res, stale(run, ['master:film.mp4'])])
    # (4) a judge the film stands on by a recorded link
    run = laid('four', D + [OLD, FIX, first, lock('lock:new', 'ln', 'd2', 6, CHK('d2')), JUDGE, SHOT5])
    n0 = lines(run)
    res = deps.settle(run, ['shot:S1'], by='round 1', cfg=dict(deps=True), read=deps.load)
    none = deps.carry(run, 'task:seat', by='round 1', why='its verdict would be the same', checked_by=['lock:new'], g=deps.load(run), about=['data'],
                      shown=deps.film_stale(deps.load(run), roots=['shot:S1']))
    named = stale(run)
    deps.note(run, deps.record('task:seat', 'st2', [deps.edge('lock:new', 'ln', None, 'hash')], 'judgement', at=9))          # the seat looks at the lock made again
    deps.note(run, deps.record('shot:S1', 's6', [deps.edge('lock:new', 'ln', None, 'record'), deps.edge('task:seat', 'st2', None, 'record')], 'chosen', at=10))
    ck('(4) a judge whose verdict the choice names by record and who looked at the lock on the earlier data is named and never carried: settle() leaves it, carry() '
       'writes nothing for a judgement; it stops failing when the seat has looked at the lock that was made again',
       ('task:seat', 'data') in named and 'task:seat' in [r['result'] for r in res['left']] and 'task:seat' not in [c['id'] for c in res['carried']]
       and none is None and ('task:seat', 'data') not in stale(run), [named, res['left'], stale(run)])

# who goes on: the writer of the version in use is not kept from before; a fix that was not kept is not asked; the origin of what goes on is
WR = deps.record('task:wr', 'wr', [deps.edge('data', 'd1', None, 'hash'), deps.edge('lock:old', 'lo', None, 'hash'), deps.edge('task:fix', 'fx', None, 'hash'),
                                   deps.edge('task:look', 'lk', None, 'hash')], 'authored', at=4)       # the session of the round that makes the new data: given the
D2W = deps.record('data', 'd2', [deps.edge('task:wr', 'wr', None, 'hash')], 'chosen', at=5)     # files of the earlier version, shown the lock with the finding and
MORE = [deps.edge('task:look', 'lk', None, 'hash')]                                                # the modules of the two authors whose work goes on
NEWW = lock('lock:new', 'ln', 'd2', 6, CHK('d2'), *MORE)        # the lock made again on the new data from the two earlier authors' modules, with its check record
gw = deps.Graph([D[0], OLD, FIX, LOOK, WR, D2W, NEWW, SHOT])
rows_w = deps.film_stale(gw, roots=['shot:S1'])
made_w = [r for r in rows_w if r['state'] == 'made']
pin_w = lambda g: (lambda names: {'task:fix', 'task:look'} <= names and 'task:wr' not in names)({a['result'] for a in deps.to_ask(g, roots=['shot:S1'])})
ck('THE ROUND\'S OWN WRITER: the session that made the version in use, shown the files and a lock of the earlier version by design, is not in to_ask(); the '
   'authors from before the round whose modules go on (one given the data itself, one only the picture of that lock; the writer was shown the work of both) are',
   pin_w(gw) and [(a['result'], a['on'], a['was'], a['now'], a['given'], a['shown']) for a in deps.to_ask(gw, roots=['shot:S1'])]
   == [('task:fix', 'data', 'd1', 'd2', True, ['lock:old']), ('task:look', 'data', 'd1', 'd2', False, ['lock:old'])], deps.to_ask(gw, roots=['shot:S1']))
ck('... the record says of the writer: made the version in use; not carried, not kept on a statement, no finding; with the check of the version in use by name '
   '(the lock a program made from that version, its check record, the rules that held)',
   [(r['result'], r['on'], r['state'], r['given'], r['shown']) for r in made_w] == [('task:wr', 'data', 'made', True, ['lock:old'])]
   and made_w[0]['checked_by'] == ['lock:new'] and made_w[0]['check']['record'].endswith('check.json') and made_w[0]['check']['version'] == 'd2'
   and 'ground' not in made_w[0] and 'statement' not in made_w[0] and 'not kept from before' not in made_w[0]['why'] and 'Nothing is kept from before' in made_w[0]['why']
   and not [f for f in deps.findings(rows_w) if f['result'] == 'task:wr'] and deps.verdict([r for r in rows_w if r['result'] == 'task:wr']) == 'holds', made_w)
gw_none = deps.Graph([D[0], OLD, FIX, LOOK, WR, D2W, dict(NEWW, check=None), SHOT])       # the same, and the lock made again has no check record
ck('... where the record holds no check of a result made from the writer\'s version, the row says exactly that (it claims no check that is not there)',
   [(r['checked_by'], 'check' in r, 'NONE IN THE RECORD' in r['why']) for r in deps.film_stale(gw_none, roots=['shot:S1']) if r['state'] == 'made'] == [([], False, True)]
   and [(r['checked_by'], r['unchecked'][0]['result'], 'data_match_ok' in r['unchecked'][0]['why']) for r in deps.film_stale(
       deps.Graph([D[0], OLD, FIX, LOOK, WR, D2W, lock('lock:new', 'ln', 'd2', 6, CHK('d2', data_match_ok=1), *MORE), SHOT]), roots=['shot:S1']) if r['state'] == 'made']
   == [([], 'lock:new', True)])
res_w = deps.proof_result(deps.Graph(gw.records() + [deps.record('master:film.mp4', 'mw', [deps.edge('shot:S1', 's2', None, 'record')], 'derived', at=8)]))
ck('... the film check names the writer in its sentence as what it is, and its verdict comes from the others alone (here the earlier author, still to be asked)',
   'made a version in use themselves' in res_w['says'] and 'task:wr (data: checked by lock:new)' in res_w['says'] and res_w['verdict'] == 'stale'
   and [r['result'] for r in res_w['rows'] if r['state'] == 'superseded'] == ['task:fix', 'task:look'], res_w['says'])
keep_wrote, keep_by = deps._wrote, deps._by_programs
try:                                                            # the exclusion planted too wide, two ways: the pin above must fail on each
    deps._wrote = lambda g, who, e: True                        # (every session that was shown the earlier version counts as its writer)
    wide_all = pin_w(gw)
    deps._wrote = keep_wrote
    deps._by_programs = lambda g, v, who: (who['id'], who['is']) in deps._upstream(g, v)      # (made from its work through what ANOTHER session was given)
    wide_far = pin_w(gw)
finally:
    deps._wrote, deps._by_programs = keep_wrote, keep_by
ck('... PLANTED TOO WIDE: with the exclusion widened to every session, or to every author whose work the writer was given (a session in between), an earlier '
   'author drops out of to_ask() and the same pin fails; as the module is, it holds', wide_all is False and wide_far is False and pin_w(gw), [wide_all, wide_far])
CAND = deps.record('data:try1', 'c2', [deps.edge('task:wr', 'wr', None, 'hash')], 'derived', at=4.5)        # the writer's version as a candidate a program took
gw_c = deps.Graph([D[0], OLD, FIX, LOOK, WR, CAND, deps.record('data', 'd2', [deps.edge('data:try1', 'c2', None, 'record')], 'chosen', at=5), NEWW, SHOT])
ck('... the writer is the writer also when a program stands between its work and the version in use (a candidate that was chosen)',
   pin_w(gw_c) and [r['state'] for r in deps.film_stale(gw_c, roots=['shot:S1']) if r['result'] == 'task:wr'] == ['made'], deps.film_stale(gw_c, roots=['shot:S1']))
WR0 = deps.record('task:wr', 'w0', [deps.edge('data', 'd0', None, 'hash'), deps.edge('lock:older', 'l0', None, 'hash')], 'authored', at=0.5)     # the same session, before:
D0 = [deps.record('data', 'd0', [], 'chosen', at=0), deps.record('lock:older', 'l0', [deps.edge('data', 'd0', None, 'hash')], 'derived', at=0.2)]   # a result that goes on
EARLY = deps.record('lock:new', 'ln', NEWW['from'] + [deps.edge('task:wr', 'w0', None, 'hash')], 'derived', at=6, check=NEWW['check'])
D1W = deps.record('data', 'd1', [], 'chosen', at=1)
rows_e = deps.film_stale(deps.Graph(D0 + [WR0, D1W, OLD, FIX, LOOK, WR, D2W, EARLY, SHOT]), roots=['shot:S1'])
ck('... THE EDGE: a session of the round that also has a result from BEFORE the round which goes on unchanged (the same task, an earlier version of its work, '
   'taken by the lock as it was) is not excused for that one: the earlier result is on a replaced version of its own slot and fails the film until it is settled',
   [(r['result'], r['on'], r['state']) for r in rows_e if r['on'] == 'task:wr'] == [('lock:new', 'task:wr', 'superseded')] and not deps.ok(rows_e), rows_e)
OTHER = deps.record('task:notes', 'nt', [deps.edge('data', 'd1', None, 'hash')], 'authored', at=2)          # the writer's session under another task, before the round
gw_o = deps.Graph([D[0], OLD, FIX, LOOK, OTHER, WR, D2W, deps.record('lock:new', 'ln', NEWW['from'] + [deps.edge('task:notes', 'nt', None, 'hash')], 'derived', at=6,
                                                               check=NEWW['check']), SHOT])
ck('... and an earlier result of its own under another task, written with the earlier version in view and going on unchanged, is asked about like any other',
   sorted(a['result'] for a in deps.to_ask(gw_o, roots=['shot:S1'])) == ['task:fix', 'task:look', 'task:notes'], deps.to_ask(gw_o, roots=['shot:S1']))
with tempfile.TemporaryDirectory() as d:
    for r in gw.records():
        deps.note(d, r)
    line_w = deps.carry(d, 'task:wr', by='round 1', why='kept', checked_by=['lock:new'], g=deps.load(d), about=['data'], shown=deps.film_stale(deps.load(d), roots=['shot:S1']))
    old_w = dict(WR, carried=dict(by='round 1', why='kept WITHOUT asking', checked_by=['lock:new'], ground='unverified', was=[{'id': 'data', 'is': 'd1', 'now': 'd2', 'shown': ['lock:old']}]))
    rows_o = deps.film_stale(deps.Graph(gw.records() + [old_w]), roots=['shot:S1'])
    ck('... carry() writes no decision for the writer about the version it wrote, whatever it is handed; and a line an earlier module wrote for it (kept '
       'unverified) is read as what it is: made, no finding, not to ask',
       line_w is None and len((Path(d) / deps.LOG).read_text().splitlines()) == len(gw.records())
       and [(r['result'], r['state']) for r in rows_o if r['result'] == 'task:wr'] == [('task:wr', 'made')] and not [f for f in deps.findings(rows_o) if f['result'] == 'task:wr']
       and 'task:wr' not in {a['result'] for a in deps.to_ask(deps.Graph(gw.records() + [old_w]), roots=['shot:S1'])}, [line_w, rows_o])
# a fix that was not kept: its author's work does not go on (the shape of the bench scene .fixclaim), and the twin in which it is the origin of what goes on
CA = deps.record('task:S1c', 'sc', [deps.edge('data', 'd1', None, 'hash')], 'authored', at=1)                   # the elected candidate's author
LC = deps.record('lock:S1c', 'lc', [deps.edge('data', 'd1', None, 'hash'), deps.edge('task:S1c', 'sc', None, 'hash')], 'derived', at=2)
FA = deps.record('task:S1fix', 'sf', [deps.edge('data', 'd1', None, 'hash'), deps.edge('task:S1c', 'sc', None, 'hash'), deps.edge('lock:S1c', 'lc', None, 'hash')],
                 'authored', at=3)                          # the fix author: given the data, the candidate's module and its lock
LF = deps.record('lock:S1fix', 'lx', [deps.edge('data', 'd1', None, 'hash'), deps.edge('task:S1fix', 'sf', None, 'hash')], 'derived', at=4)
JF = deps.record('task:look', 'jl', [deps.edge('lock:S1fix', 'lx', None, 'hash'), deps.edge('lock:S1c', 'lc', None, 'hash')], 'judgement', at=4.5)   # the look that did not keep the fix
STG = deps.record('stage:5-fix', 'g5', [deps.edge(r['id'], r['is'], None, 'time') for r in (FA, LF, JF)], 'chosen', at=4.6)
SC = deps.record('shot:S1', 'h1', [deps.edge('lock:S1c', 'lc', None, 'record'), deps.edge('stage:5-fix', 'g5', None, 'record')], 'chosen', at=4.7)     # S1c goes on
before = deps.Graph([D[0], CA, LC, FA, LF, JF, STG, SC])
ask_b = deps.to_ask(before, roots=['shot:S1'], change='data')
ck('NOT KEPT, NOT ASKED (before the round, the question put to the change): with the candidate S1c going on, the author of the fix that was not kept is not named; '
   'the candidate\'s author is, as one the film is made of; the record had the fix author as in view of the data, use `shown`',
   [(a['result'], a['on'], a['use'], a['given'], a['state'], a['now']) for a in ask_b] == [('task:S1c', 'data', 'film', True, 'in view', None)]
   and {r['result']: (r['state'], r['use']) for r in deps.invalid(before, 'data', roots=['shot:S1']) if r['result'] in ('task:S1fix', 'task:S1c')}
   == {'task:S1fix': ('in view', 'shown'), 'task:S1c': ('in view', 'film')}, ask_b)
WRF = deps.record('task:wr', 'wr', [deps.edge('data', 'd1', None, 'hash'), deps.edge('lock:S1fix', 'lx', None, 'hash'), deps.edge('lock:S1c', 'lc', None, 'hash')], 'authored', at=5)
ROUND = [WRF, D2W, lock('lock:S1cre1', 'lr', 'd2', 6, CHK('d2'))]
ROUND[2] = dict(ROUND[2], **{'from': [deps.edge('data', 'd2', None, 'hash'), deps.edge('task:S1c', 'sc', None, 'hash')]})
after = deps.Graph(before.records() + ROUND + [deps.record('shot:S1', 'h2', [deps.edge('lock:S1cre1', 'lr', None, 'record'), deps.edge('stage:5-fix', 'g5', None, 'record')], 'chosen', at=7)])
rows_a = deps.film_stale(after, roots=['shot:S1'])
ck('... after the round is kept the same: the fix that was not kept is not asked, is no finding and fails nothing; the writer of the round, who was shown its '
   'lock, is not asked either; the candidate\'s author is',
   [a['result'] for a in deps.to_ask(after, roots=['shot:S1'])] == ['task:S1c'] and not [r for r in rows_a if r['result'] in ('task:S1fix', 'lock:S1fix', 'task:wr')]
   and not deps.findings(rows_a), rows_a)
kept_f = dict(FA, **{'from': [deps.edge('data', 'd2', None, 'hash')] + FA['from'][1:]}, carried=dict(by='round 1', why='its programs ran again', checked_by=['lock:S1cre1'],
                                                                                                  ground='unverified', was=[{'id': 'data', 'is': 'd1', 'now': 'd2'}],
                                                                                                  check=TIE('lock:S1cre1', 'lr')))
rows_kf = deps.film_stale(deps.Graph(after.records() + [kept_f]), roots=['shot:S1'])
said_c = dict(CA, **{'from': [deps.edge('data', 'd2', None, 'hash')]}, carried=dict(by='round 1', why='asked', checked_by=['lock:S1cre1'], ground='statement', statement=SAID,
                                                                                    was=[{'id': 'data', 'is': 'd1', 'now': 'd2'}], check=TIE('lock:S1cre1', 'lr')))
WRC = dict(WRF, **{'from': [WRF['from'][0], WRF['from'][2]]})                                    # (a writer that was shown the candidate's lock alone)
rows_ks = deps.film_stale(deps.Graph([r for r in after.records() if r['id'] != 'task:wr'] + [WRC, kept_f]), roots=['shot:S1'])
ck('... NEVER A REASON AGAINST THE ROUND: a decision somebody recorded about the fix that was not kept (kept unverified) is no finding of the film: with the '
   'candidate\'s author asked and answered the verdict is `holds`. Shown to the round\'s writer, the decision is no row; reached only through the record of its '
   'stage (an assumed link) it is listed as only shown (the record names the lock that goes on for the same shot), never as a finding',
   deps.verdict(deps.film_stale(deps.Graph(after.records() + [kept_f, said_c]), roots=['shot:S1'])) == 'holds'
   and not [r for r in rows_kf if r['result'] == 'task:S1fix'] and not deps.findings(rows_kf)
   and [(r['result'], r['state'], r.get('goes_on')) for r in rows_ks if r['result'] == 'task:S1fix'] == [('task:S1fix', 'shown', ['lock:S1cre1'])] and not deps.findings(rows_ks)
   and 'task:S1fix' not in {a['result'] for a in deps.to_ask(deps.Graph([r for r in after.records() if r['id'] != 'task:wr'] + [WRC, kept_f]), roots=['shot:S1'])}, [rows_kf, rows_ks])
SH_J = deps.record('shot:S1', 'h3', [deps.edge('lock:S1cre1', 'lr', None, 'record'), deps.edge('task:look2', 'j2', None, 'record')], 'chosen', at=7)
LOOK2 = deps.record('task:look2', 'j2', [deps.edge('lock:S1cre1', 'lr', None, 'hash'), deps.edge('task:S1fix', 'sf', None, 'hash')], 'judgement', at=6.5)
rows_j = deps.film_stale(deps.Graph(before.records() + ROUND + [kept_f, LOOK2, SH_J]), roots=['shot:S1'])
ck('... also when a seat the film stands on was SHOWN the module of the fix that was not kept: the recorded decision about that author is no row at all (it was '
   'only shown, nothing that goes on descends from it)', not [r for r in rows_j if r['result'] == 'task:S1fix'] and not deps.findings(rows_j), rows_j)
F2 = deps.record('task:S1fix2', 's2f', [deps.edge('data', 'd1', None, 'hash'), deps.edge('task:S1fix', 'sf', None, 'hash'), deps.edge('lock:S1fix', 'lx', None, 'hash')],
                 'authored', at=4.2)                        # the twin: a second fix, made from the module of the first, which is the one that goes on
L2 = deps.record('lock:S1fix2', 'l2', [deps.edge('data', 'd1', None, 'hash'), deps.edge('task:S1fix2', 's2f', None, 'hash')], 'derived', at=4.4)
S2 = deps.record('shot:S1', 'h4', [deps.edge('lock:S1fix2', 'l2', None, 'record')], 'chosen', at=4.7)
twin = deps.Graph([D[0], CA, LC, FA, LF, JF, F2, L2, S2])
ask_t = {a['result']: (a['use'], a.get('origin_of')) for a in deps.to_ask(twin, roots=['shot:S1'], change='data')}
ck('THE TWIN, ASKED: where the fix that was not kept is the ORIGIN of what goes on (the fix that goes on was given its module), it is named: use `origin`, with '
   'the author whose work descends from it; and so is the candidate\'s author behind it; origins() says the same',
   ask_t == {'task:S1fix2': ('film', None), 'task:S1fix': ('origin', 'task:S1fix2'), 'task:S1c': ('origin', 'task:S1fix2')}
   and deps.origins(twin, ['shot:S1']) == {'task:S1fix': 'task:S1fix2', 'task:S1c': 'task:S1fix2'} and deps.origins(before, ['shot:S1']) == {}, ask_t)
L2B = dict(L2, **{'from': L2['from'] + [deps.edge('task:S1fix', 'sf', None, 'hash')]})             # ... or the lock that goes on took a file the first fix MADE (maker = origin)
ck('... and where the lock that goes on took a file of that fix itself (the maker of a file is its origin), the film is made of its work: use `film`',
   {a['result']: a['use'] for a in deps.to_ask(deps.Graph([D[0], CA, LC, FA, LF, JF, F2, L2B, S2]), roots=['shot:S1'], change='data')}
   == {'task:S1fix2': 'film', 'task:S1fix': 'film', 'task:S1c': 'origin'})
T_ROUND = [WRF, D2W, dict(L2, **{'id': 'lock:S1fix2re1', 'is': 'l2r', 'from': [deps.edge('data', 'd2', None, 'hash'), L2['from'][1]], 'at': 6}),
           deps.record('shot:S1', 'h5', [deps.edge('lock:S1fix2re1', 'l2r', None, 'record')], 'chosen', at=7)]
ask_ta = deps.to_ask(deps.Graph(twin.records() + T_ROUND), roots=['shot:S1'])
ask_tb = deps.to_ask(deps.Graph(twin.records() + T_ROUND[:2] + [dict(T_ROUND[2], **{'from': T_ROUND[2]['from'] + [deps.edge('task:S1fix', 'sf', None, 'hash')]}), T_ROUND[3]]),
                     roots=['shot:S1'])
ck('... after the round: the session that goes on is asked and its row names the fix it descends from among what it was shown (the origin is answered for through '
   'the module as it goes on); the origin whose own file the lock took is asked by name',
   [a['result'] for a in ask_ta] == ['task:S1fix2'] and {'task:S1fix', 'lock:S1fix'} <= set(ask_ta[0]['shown'])
   and sorted(a['result'] for a in ask_tb) == ['task:S1fix', 'task:S1fix2'], [ask_ta, ask_tb])
PA = deps.record('task:S1a', 'pa', [deps.edge('data', 'd1', None, 'hash')], 'authored', at=1)                  # two candidates of one shot, judged by one seat
PB = deps.record('task:S1b', 'pb', [deps.edge('data', 'd1', None, 'hash')], 'authored', at=1)
PLA = deps.record('lock:S1a', 'qa', [deps.edge('data', 'd1', None, 'hash'), deps.edge('task:S1a', 'pa', None, 'hash')], 'derived', at=2)
PLB = deps.record('lock:S1b', 'qb', [deps.edge('data', 'd1', None, 'hash'), deps.edge('task:S1b', 'pb', None, 'hash')], 'derived', at=2)
SEAT = deps.record('task:elect', 'el', [deps.edge('lock:S1a', 'qa', None, 'hash'), deps.edge('lock:S1b', 'qb', None, 'hash')], 'judgement', at=2.5)
PF = deps.record('task:S1fix', 'pf', [deps.edge('data', 'd1', None, 'hash'), deps.edge('task:S1a', 'pa', None, 'hash'), deps.edge('lock:S1a', 'qa', None, 'hash')],
                 'authored', at=3)                          # the fix was made from the module of S1a; S1b was not elected and nothing was built on it
PLF = deps.record('lock:S1fix', 'qf', [deps.edge('data', 'd1', None, 'hash'), deps.edge('task:S1fix', 'pf', None, 'hash')], 'derived', at=4)
PST = deps.record('stage:4-shots', 'p4', [deps.edge(r['id'], r['is'], None, 'time') for r in (PA, PB, PLA, PLB, SEAT)], 'chosen', at=2.6)
PSH = deps.record('shot:S1', 'ps', [deps.edge('lock:S1fix', 'qf', None, 'record'), deps.edge('task:elect', 'el', None, 'record'), deps.edge('stage:4-shots', 'p4', None, 'record')],
                  'chosen', at=4.5)
pair = deps.Graph([D[0], PA, PB, PLA, PLB, SEAT, PST, PF, PLF, PSH])
ask_p = {a['result']: (a['use'], a.get('origin_of')) for a in deps.to_ask(pair, roots=['shot:S1'], change='data')}
use_p = {r['result']: r['use'] for r in deps.invalid(pair, 'data', roots=['shot:S1']) if r['class'] == 'authored'}
ck('TWO CANDIDATES OF ONE SEAT, one built on and one not elected: the candidate the fix was made from stays in to_ask() as an origin (use `origin`, origin_of the '
   'fix that goes on); the candidate that was not elected, of which no film is made, which checked nothing and from which nothing descends, is left out. The '
   'field that tells them apart: `use` of the row (and origins()); invalid() has both as `shown`, origins() names the first alone',
   ask_p == {'task:S1fix': ('film', None), 'task:S1a': ('origin', 'task:S1fix')} and 'task:S1b' not in ask_p
   and use_p == {'task:S1fix': 'film', 'task:S1a': 'shown', 'task:S1b': 'shown'} and deps.origins(pair, ['shot:S1']) == {'task:S1a': 'task:S1fix'}, [ask_p, use_p])
P_ELECTED = deps.Graph([D[0], PA, PB, PLA, PLB, SEAT, PST, dict(PSH, **{'from': [deps.edge('lock:S1a', 'qa', None, 'record')] + PSH['from'][1:]})])
ck('... the same two with the first ELECTED and no fix: it is asked as one the film is made of; the other is left out as before',
   {a['result']: a['use'] for a in deps.to_ask(P_ELECTED, roots=['shot:S1'], change='data')} == {'task:S1a': 'film'})
P_ROUND = [deps.record('task:wr', 'wr', [deps.edge('data', 'd1', None, 'hash'), deps.edge('lock:S1fix', 'qf', None, 'hash')], 'authored', at=5), D2W,
           dict(PLF, **{'id': 'lock:S1fixre1', 'is': 'qr', 'from': [deps.edge('data', 'd2', None, 'hash'), PLF['from'][1]], 'at': 6}),
           deps.record('shot:S1', 'pr', [deps.edge('lock:S1fixre1', 'qr', None, 'record'), deps.edge('stage:4-shots', 'p4', None, 'record')], 'chosen', at=7)]
ask_pr = deps.to_ask(deps.Graph(pair.records() + P_ROUND), roots=['shot:S1'])
ck('... after the round is kept: the fix that goes on is asked, with the candidate it was built on among what it was shown; the candidate that was not elected '
   'is named nowhere (no row to ask, none that fails, no finding)',
   [a['result'] for a in ask_pr] == ['task:S1fix'] and 'task:S1a' in ask_pr[0]['shown']
   and not [r for r in deps.film_stale(deps.Graph(pair.records() + P_ROUND), roots=['shot:S1']) if 'S1b' in r['result'] and r['state'] != 'assumed']
   and not [r for r in deps.film_stale(deps.Graph(pair.records() + P_ROUND), roots=['shot:S1']) if 'S1b' in ' '.join(r.get('shown') or [])], ask_pr)
with tempfile.TemporaryDirectory() as d:                        # AN ORIGIN THAT DOES NOT ANSWER: the candidate the fix was made from, asked in the round
    P_AFTER = pair.records() + [P_ROUND[0], D2W, dict(P_ROUND[2], check=CHK('d2')), P_ROUND[3]]
    for r in P_AFTER:
        deps.note(d, r)
    G, rows_p = (lambda: deps.load(d)), (lambda: deps.film_stale(deps.load(d), roots=['shot:S1']))
    q0 = [(a['result'], a['use'], a.get('origin_of'), a['state']) for a in deps.to_ask(G(), roots=['shot:S1'], descent=True)]
    deps.carry(d, 'task:S1fix', by='reopen/r1', why='asked', checked_by=['lock:S1fixre1'], g=G(), about=['data'], shown=rows_p(), statement=SAID)
    q1, q1d = deps.to_ask(G(), roots=['shot:S1']), [(a['result'], a['use'], a.get('origin_of'), a['state'], a['given']) for a in deps.to_ask(G(), roots=['shot:S1'], descent=True)]
    v1, f1 = deps.verdict(rows_p()), deps.findings(rows_p())
    ck('THE ORIGIN IS NAMED BY THE RECORD: with descent=True to_ask() lists the candidate the fix was made from as a row of its own (use `origin`, origin_of the fix) '
       'beside the fix; after the fix author has answered, the default list is empty and the origin is STILL named: it has not answered. Until somebody records '
       'that, the film check has no row for it (said: the origin is then outside the verdict)',
       q0 == [('task:S1fix', 'film', None, 'superseded'), ('task:S1a', 'origin', 'task:S1fix', 'superseded')] and q1 == []
       and q1d == [('task:S1a', 'origin', 'task:S1fix', 'superseded', True)] and v1 == 'holds?' and f1 == []
       and not [r for r in rows_p() if r['result'] == 'task:S1a'], [q0, q1, q1d, v1])
    n_p = len((Path(d) / deps.LOG).read_text().splitlines())
    c_o = deps.carry(d, 'task:S1a', by='reopen/r1', why='asked again in the round: no answer', checked_by=['lock:S1fixre1'], g=G(), about=['data'])
    f2 = deps.findings(rows_p())
    ck('... ASKED, NO ANSWER: the gate records it through the one door (ground unverified). The check is the same one, on the lock a program made from the work that '
       'DESCENDS from the origin (through: the fix). From then on the record itself names the origin: a row `unverified`, a finding with its name, verdict '
       '`findings`, and to_ask(descent=True) has it as kept without an answer',
       c_o is not None and c_o['carried']['ground'] == 'unverified' and c_o['carried']['check']['result'] == 'lock:S1fixre1' and c_o['carried']['check']['through'] == 'task:S1fix'
       and c_o['carried']['check']['is'] == 'qr' and [(r['result'], r['state']) for r in rows_p() if r['result'] == 'task:S1a'] == [('task:S1a', 'unverified')]
       and [x['result'] for x in f2] == ['task:S1a'] and deps.verdict(rows_p()) == 'findings'
       and [(a['result'], a['use'], a['origin_of'], a['state']) for a in deps.to_ask(G(), roots=['shot:S1'], descent=True)] == [('task:S1a', 'origin', 'task:S1fix', 'unverified')]
       and [(a['result'], a['use']) for a in deps.to_ask(G(), roots=['shot:S1'])] == [('task:S1a', 'origin')], [c_o, f2])
    none_b = [deps.carry(d, 'task:S1b', by='reopen/r1', why='asked: no answer', g=G(), about=['data'], **kw) for kw in ({}, dict(checked_by=['lock:S1fixre1']), dict(statement=SAID))]
    ck('... the candidate that was not elected is no origin: nothing a program made descends from its work, so no decision about it can be written and it is in no list',
       none_b == [None] * 3 and 'task:S1b' not in {a['result'] for a in deps.to_ask(G(), roots=['shot:S1'], descent=True)}
       and 'nor from work that descends from it' in deps.kept_check(G(), 'task:S1b', 'data', ['lock:S1fixre1'])[1], none_b)
    c_a = deps.carry(d, 'task:S1a', by='reopen/r1', why='the origin answered', checked_by=['lock:S1fixre1'], g=G(), about=[], statement=SAID)
    ck('... and when the origin answers after all, its statement replaces that: listed as carried, no finding, nobody left to ask',
       c_a is not None and c_a['carried']['ground'] == 'statement' and deps.findings(rows_p()) == [] and deps.verdict(rows_p()) == 'holds?'
       and deps.to_ask(G(), roots=['shot:S1'], descent=True) == [] and len((Path(d) / deps.LOG).read_text().splitlines()) == n_p + 2, c_a)
    for r in pair.records() + [P_ROUND[0], D2W, dict(P_ROUND[2], check=CHK('d2', data_match_ok=1)), P_ROUND[3]]:
        deps.note(d + '/x', r)
    ck('... the door is the same for an origin: where the lock made again failed the rule, nothing is written for it either, with a statement or without',
       [deps.carry(d + '/x', 'task:S1a', by='r', why='w', checked_by=['lock:S1fixre1'], g=deps.load(d + '/x'), about=['data'], **kw) for kw in ({}, dict(statement=SAID))] == [None, None])
    # A THIRD VERSION of the data after both were kept on their statements for the second (the bench scene review.upstream.real.one+data.third): a
    # line for the data with another identity, nothing made from it yet. One question, one answer: a statement for the second version keeps nothing
    # for the third, for the author the film is made of AND for the origin, which has a row of its own since a decision about it is in the record.
    kept2 = sorted({r['result'] for r in rows_p() if r['state'] == 'carried'})
    deps.note(d, dict({k: v for k, v in G().current('data').items() if k != 'carried'}, **{'is': 'd3', 'from': [], 'by': 'bench', 'at': 9}))
    r3, r3_log = rows_p(), G().records()
    own3 = [(r['result'], r['on'], r['state'], r.get('kept_for'), r.get('lapsed')) for r in r3 if r['result'] == 'task:S1a']
    again3 = {r['result'] for r in r3 if r['state'] == 'superseded'}
    ask3 = [(a['result'], a['use'], a.get('origin_of'), a['state'], a['was'], a['now']) for a in deps.to_ask(G(), roots=['shot:S1'])]
    askd3 = sorted(a['result'] for a in deps.to_ask(G(), roots=['shot:S1'], descent=True))
    res3 = deps.settle(d, ['shot:S1'], 'bench', {'deps': True}, deps.load)
    ck('A THIRD VERSION OF THE DATA after the author and the ORIGIN were kept on their statements for the second: the origin has a row of its own again '
       '(superseded, `kept_for` the version its decision was made for) beside the row of its lapsed decision, as the author the film is made of has; '
       'no kept author is missing from the rows superseded; to_ask() names both without descent, the origin once; nothing can be decided anew before '
       'a program made something from the third version, and the film may not go on',
       kept2 == ['task:S1a', 'task:S1fix'] and sorted(own3, key=str) == sorted([('task:S1a', ['data'], 'carried', None, True), ('task:S1a', 'data', 'superseded', 'd2', None)], key=str)
       and [k for k in kept2 if k not in again3] == [] and again3 == {'lock:S1fixre1', 'task:S1fix', 'task:S1a'}
       and sorted(ask3) == [('task:S1a', 'origin', 'task:S1fix', 'superseded', 'd2', 'd3'), ('task:S1fix', 'film', None, 'superseded', 'd2', 'd3')]
       and askd3 == ['task:S1a', 'task:S1fix'] and res3['carried'] == [] and not deps.ok(rows_p()) and deps.verdict(rows_p()) == 'stale'
       and 'kept by a recorded decision for a version of data that has been replaced since' in deps.proof_result(G(), ['shot:S1'])['says'], [kept2, own3, again3, ask3, askd3])
    # ... the round for the third version: the lock is made again on it. The author the film is made of answers; the origin is not asked
    for r in (dict(P_ROUND[2], **{'id': 'lock:S1fixre2', 'is': 'qr2', 'from': [deps.edge('data', 'd3', None, 'hash'), PLF['from'][1]], 'at': 10, 'check': CHK('d3')}),
              deps.record('shot:S1', 'pr2', [deps.edge('lock:S1fixre2', 'qr2', None, 'record'), deps.edge('stage:4-shots', 'p4', None, 'record')], 'chosen', at=11)):
        deps.note(d, r)
    res4 = deps.settle(d, ['shot:S1'], 'reopen/r2', {'deps': True}, deps.load, statements={'task:S1fix': SAID})
    st4 = sorted((r['result'], r['state'], r.get('ground'), bool(r.get('lapsed'))) for r in rows_p() if r['result'] in ('task:S1a', 'task:S1fix'))
    ck('... after the round for the third version, in which the author answered and NOTHING IS RECORDED ABOUT THE ORIGIN: the author is kept on its statement '
       'for the third; the origin is not (its row stays superseded and says why nothing was decided), the film may not go on, and it is the one left to ask: '
       'its statement for the second version stands for nothing and the record does not read as "kept"',
       [c['id'] for c in res4['carried']] == ['task:S1fix']
       and st4 == [('task:S1a', 'carried', 'statement', True), ('task:S1a', 'superseded', None, False), ('task:S1fix', 'carried', 'statement', False)]
       and [(r['result'], r['on'], bool(r.get('open'))) for r in res4['left']] == [('task:S1a', 'data', True)] and deps.verdict(rows_p()) == 'stale'
       and [(a['result'], a['use'], a['state']) for a in deps.to_ask(G(), roots=['shot:S1'], descent=True)] == [('task:S1a', 'origin', 'superseded')], [res4['carried'], st4, res4['left']])
    c4 = deps.carry(d, 'task:S1a', by='reopen/r2', why='asked again in the round for the third version: no answer', checked_by=['lock:S1fixre2'], g=G(), about=['data'])
    ck('... ASKED AGAIN, NO ANSWER: through the one door as before (unverified, checked through the work that descends from it, on the lock made from the third '
       'version): a finding with its name, verdict `findings`',
       c4 is not None and c4['carried']['ground'] == 'unverified' and c4['carried']['check']['result'] == 'lock:S1fixre2' and c4['carried']['was'][-1] == {'id': 'data', 'is': 'd2', 'now': 'd3'}
       and [f['result'] for f in deps.findings(rows_p())] == ['task:S1a'] and deps.verdict(rows_p()) == 'findings'
       and [(a['result'], a['state']) for a in deps.to_ask(G(), roots=['shot:S1'], descent=True)] == [('task:S1a', 'unverified')], c4)
    c5 = deps.carry(d, 'task:S1a', by='reopen/r2', why='the origin answered for the third version', checked_by=['lock:S1fixre2'], g=G(), about=[], statement=SAID)
    ck('... and its answer for the third version, when it comes, is a statement for the third: carried, nobody left to ask, no finding',
       c5 is not None and c5['carried']['ground'] == 'statement' and deps.findings(rows_p()) == [] and deps.to_ask(G(), roots=['shot:S1'], descent=True) == []
       and sorted((r['result'], r['state'], bool(r.get('lapsed'))) for r in rows_p() if r['result'] in ('task:S1a', 'task:S1fix'))
       == [('task:S1a', 'carried', False), ('task:S1fix', 'carried', False)], c5)
    # THE OTHER SIDE: the row is for an origin whose descendant was NOT given the version in use. Where the author that descends from it was asked again and
    # wrote its work again with the third version before it, what it was given of the origin is what it worked ON: history, nobody to ask
    recs3 = [r for r in r3_log if not (r['id'] == 'task:S1fix' and r.get('carried'))]
    FIX3 = dict(PF, **{'is': 'pf3', 'from': [deps.edge('data', 'd3', None, 'hash')] + PF['from'][1:], 'at': 9.5})
    L3 = dict(PLF, **{'id': 'lock:S1fixre2', 'is': 'qr3', 'from': [deps.edge('data', 'd3', None, 'hash'), deps.edge('task:S1fix', 'pf3', None, 'hash')], 'at': 10, 'check': CHK('d3')})
    S3 = deps.record('shot:S1', 'pr3', [deps.edge('lock:S1fixre2', 'qr3', None, 'record'), deps.edge('stage:4-shots', 'p4', None, 'record')], 'chosen', at=11)
    wrote3 = deps.Graph(recs3 + [FIX3, L3, S3])
    rows_w = deps.film_stale(wrote3, roots=['shot:S1'])
    ck('... THE OTHER SIDE: where the author that descends from the origin was asked again and WROTE ITS WORK AGAIN with the third version before it, the origin '
       'has no row but that of its lapsed decision (history): nothing superseded, nobody to ask, the film may go on',
       [(r['result'], r['state'], bool(r.get('lapsed'))) for r in rows_w if r['result'] in ('task:S1a', 'task:S1fix')] == [('task:S1a', 'carried', True)]
       and deps.ok(rows_w) and not [r for r in rows_w if r['state'] == 'superseded'] and deps.to_ask(wrote3, roots=['shot:S1'], descent=True) == [],
       [(r['result'], r['on'], r['state']) for r in rows_w])
# through what the film is made of an author's work: a shot's module, the set, or both
WA = deps.record('task:A', 'wa', [deps.edge('data', 'd1', None, 'hash')], 'authored', at=1)                    # wrote the module of the shot
WR_ = deps.record('task:R', 'wr_', [deps.edge('data', 'd1', None, 'hash')], 'authored', at=1)                  # wrote a region of the set
WB = deps.record('task:B', 'wb', [deps.edge('data', 'd1', None, 'hash')], 'authored', at=1)                    # a file in the set that the lock ALSO took itself
WP = deps.record('task:P', 'wp', [], 'authored', at=0.5)                                                       # the plan's author, who never saw the data
WPL = deps.record('plan', 'pl', [deps.edge('task:P', 'wp', None, 'hash')], 'derived', at=0.6)
WSET = deps.record('set', 'ws', [deps.edge('task:R', 'wr_', None, 'hash'), deps.edge('task:B', 'wb', None, 'hash'), deps.edge('plan', 'pl', None, 'hash')], 'derived', at=2)
WL = deps.record('lock:S1x', 'wl', [deps.edge('data', 'd1', None, 'hash'), deps.edge('set', 'ws', None, 'hash'), deps.edge('task:A', 'wa', None, 'hash'),
                                    deps.edge('task:B', 'wb', None, 'hash')], 'derived', at=3)
WS = deps.record('shot:S1', 'wsh', [deps.edge('lock:S1x', 'wl', None, 'record')], 'chosen', at=4)
wg = deps.Graph([D[0], WA, WR_, WB, WP, WPL, WSET, WL, WS])
MOD, SETW = dict(kind='module', by='lock:S1x', lock='lock:S1x', shot='S1'), dict(kind='set', by='set', lock='lock:S1x', shot='S1')
ask_w = {a['result']: a['ways'] for a in deps.to_ask(wg, roots=['shot:S1'], change='data')}
ck('THROUGH WHAT the film is made of an author\'s work is on the row (`ways`): the author of the shot\'s module has one way, `module` (the lock and its shot: written '
   'again in the round); the author of a region has `set`; an author whose file lies in the set AND was taken by the lock itself has both; the plan\'s author, '
   'who is not asked about the data, has `other` by the plan in ways()',
   ask_w == {'task:A': [MOD], 'task:R': [SETW], 'task:B': [MOD, SETW]}
   and deps.ways(wg, ['shot:S1']) == {'task:A': [MOD], 'task:R': [SETW], 'task:B': [MOD, SETW], 'task:P': [dict(kind='other', by='plan', lock='lock:S1x', shot='S1')]}
   and all(w['kind'] == 'module' for w in ask_w['task:A']) and not all(w['kind'] == 'module' for w in ask_w['task:B']), ask_w)
W_ROUND = [deps.record('data', 'd2', [], 'chosen', at=5), dict(WL, **{'id': 'lock:S1xre1', 'is': 'wl2', 'from': [deps.edge('data', 'd2', None, 'hash')] + WL['from'][1:], 'at': 6}),
           deps.record('shot:S1', 'wsh2', [deps.edge('lock:S1xre1', 'wl2', None, 'record')], 'chosen', at=7)]
ck('... after the round the rows of the authors still to ask say the same, by the lock that goes on then; a way that is only assumed from the order of events says so',
   {a['result']: [(w['kind'], w['lock']) for w in a['ways']] for a in deps.to_ask(deps.Graph(wg.records() + W_ROUND), roots=['shot:S1'])}
   == {'task:A': [('module', 'lock:S1xre1')], 'task:R': [('set', 'lock:S1xre1')], 'task:B': [('module', 'lock:S1xre1'), ('set', 'lock:S1xre1')]}
   and deps.ways(deps.Graph([D[0], WA, dict(WL, **{'from': [WL['from'][0], deps.edge('task:A', 'wa', None, 'time')]}), WS]), ['shot:S1'])
   == {'task:A': [dict(MOD, assumed=True)]} and deps.ways(deps.Graph([D[0], WA])) == {})
# a choice made on pictures of the earlier version: a class of its own, apart from what is stale and from what was only shown
CL1 = deps.record('task:L1', 'a1', [], 'authored', at=1)        # two looks, each by an author
CL2 = deps.record('task:L2', 'a2', [], 'authored', at=1)
PV1 = deps.record('task:pv1', 'v1', [deps.edge('data', 'd1', None, 'hash'), deps.edge('task:L1', 'a1', None, 'hash')], 'derived', at=2, cost=dict(task=True, minutes=2))
PV2 = deps.record('task:pv2', 'v2', [deps.edge('data', 'd1', None, 'hash'), deps.edge('task:L2', 'a2', None, 'hash')], 'derived', at=2, cost=dict(task=True, minutes=2))
LJ = deps.record('task:lj', 'j1', [deps.edge('task:pv1', 'v1', None, 'hash'), deps.edge('task:pv2', 'v2', None, 'hash')], 'judgement', at=3, cost=dict(session=True, minutes=3))
CSET = deps.record('set', 'cs', [deps.edge('task:L2', 'a2', None, 'hash')], 'derived', at=4)                    # the second look was elected: it is in the set
CX = deps.record('task:X', 'ax', [], 'authored', at=4)                                                         # a candidate of the shot that was not elected
LX = deps.record('lock:X', 'kx', [deps.edge('data', 'd1', None, 'hash'), deps.edge('set', 'cs', None, 'hash'), deps.edge('task:X', 'ax', None, 'hash')], 'derived', at=5)
FJ = deps.record('task:fj', 'j2', [deps.edge('lock:X', 'kx', None, 'hash')], 'judgement', at=6, cost=dict(session=True, minutes=5))       # a seat that looked at it alone
CS = deps.record('lock:S', 'ks', [deps.edge('data', 'd1', None, 'hash'), deps.edge('set', 'cs', None, 'hash')], 'derived', at=5, check=CHK('d1'))
CSH = deps.record('shot:S1', 'c1', [deps.edge('lock:S', 'ks', None, 'record')], 'chosen', at=7)
CM = deps.record('master:film.mp4', 'cm', [deps.edge('shot:S1', 'c1', None, 'record')], 'derived', at=8)
cg = deps.Graph([D[0], CL1, CL2, PV1, PV2, LJ, CSET, CX, LX, FJ, CS, CSH, CM])
use_c = {r['result']: r['use'] for r in deps.invalid(cg, 'data')}
pr_c = deps.price(cg, deps.invalid(cg, 'data'))
ck('A CHOICE MADE ON PICTURES OF WHAT CHANGES is a class of its own: the seat that elected the look the film is made of, and the two previews it chose on, are '
   '`choice`: not `shown` (what was chosen is in the film) and not what a rebuild must make again. A candidate that was not elected and the seat that looked at '
   'it alone stay `shown`; the lock stays `film`. By the links of the record, whatever the tasks are called',
   use_c == {'task:pv1': 'choice', 'task:pv2': 'choice', 'task:lj': 'choice', 'lock:X': 'shown', 'task:fj': 'shown', 'lock:S': 'film', 'shot:S1': 'film', 'master:film.mp4': 'film'}
   and deps.choices(cg) == {'task:lj': dict(pictures=['task:pv1', 'task:pv2'], about=['task:L2'])} and deps.USES == ('film', 'gate', 'film?', 'choice', 'shown'), use_c)
ck('... price(): the three classes are counted apart (must be made again: film and gate; a choice; only shown), and the longest chain is given without and with '
   'the choices',
   (pr_c['use']['film']['stale']['results'], pr_c['use']['choice']['stale']['results'], pr_c['use']['shown']['stale']['results']) == (3, 3, 2)
   and pr_c['use']['choice']['stale']['judge_seats'] == 1 and pr_c['use']['choice']['stale']['task_minutes'] == 7.0
   and pr_c['chain_minutes_choice'] >= pr_c['chain_minutes_must'] and pr_c['stale']['results'] == 8, pr_c['use'])
ck('... a seat that compared only versions which were not elected has chosen nothing that goes on: no choice; nor is one whose picture is itself a piece of the film '
   '(that seat is a gate)', deps.choices(deps.Graph([D[0], CL1, CL2, PV1, PV2, CSET, CX, LX, FJ, CS, CSH, CM,
                                                    deps.record('task:lj', 'j1', [deps.edge('task:pv1', 'v1', None, 'hash')], 'judgement', at=3)])) == {}
   and deps.choices(deps.Graph([D[0], CL1, CL2, CSET, CS, CSH, CM, deps.record('task:gj', 'j3', [deps.edge('lock:S', 'ks', None, 'hash')], 'judgement', at=6)])) == {})
C_NEW = [deps.record('data', 'd2', [], 'chosen', at=9), deps.record('lock:S', 'ks2', [deps.edge('data', 'd2', None, 'hash'), deps.edge('set', 'cs', None, 'hash')], 'derived', at=10,
                                                                    check=CHK('d2')),
         deps.record('shot:S1', 'c2', [deps.edge('lock:S', 'ks2', None, 'record')], 'chosen', at=11), deps.record('master:film.mp4', 'cm2', [deps.edge('shot:S1', 'c2', None, 'record')], 'derived', at=12)]
res_c = deps.proof_result(deps.Graph(cg.records() + C_NEW))
ck('... after the change is made and the film is made again: nothing is stale and the check holds, and the result NAMES the choice made on pictures of the earlier '
   'data, with its count (the seat and the two previews), what was chosen among and what was replaced; it is not a finding and not a failure',
   res_c['verdict'] == 'holds' and res_c['ok'] is True and res_c['choices'] == dict(n=3, seats=['task:lj'], pictures=['task:pv1', 'task:pv2'], on=['data'], about=['task:L2'])
   and 'A CHOICE MADE ON PICTURES OF AN EARLIER VERSION: 3 result(s)' in res_c['says'] and 'the owner\'s decision' in res_c['says'] and res_c['findings'] == []
   and [c['seat'] for c in deps.chosen_before(cg)] == [], res_c['says'])
with tempfile.TemporaryDirectory() as d:                        # what the delivery carries of it, and of what the record cannot tell
    import deliver  # noqa: E402,F811
    dl = lambda sub: json.loads((Path(d) / sub / 'film' / 'delivery.json').read_text())
    for r in cg.records() + C_NEW:
        deps.note(d + '/choice', r)
    deps.stage_end(d + '/choice', '7-film', dict(deps=True))
    for r in recs_assumed:
        deps.note(d + '/stage', r)
    deps.stage_end(d + '/stage', '7-film', dict(deps=True))
    for r in HID:
        deps.note(d + '/maker', r)
    deps.stage_end(d + '/maker', '7-film', dict(deps=True))
    ck('THE DELIVERY CARRIES IT: the entry `stale` beside the lacks has the verdict and (1) the choice made on pictures of the earlier data with its count, no lack; '
       '(2) the count of results reached only through an assumed link, by kind, verdict `holds?`: through the list of a stage\'s tasks no lack; (3) behind a file '
       'nobody is known to have made the film may be made of it: that is ALSO a sentence of the delivery (lack `stale_assumed`, in the last line). No failure in any',
       dl('choice')['stale']['verdict'] == 'holds' and dl('choice')['stale']['choices']['n'] == 3 and dl('choice')['lacks'] == {} and 'a choice made on pictures' in dl('choice')['stale']['what']
       and dl('stage')['stale']['verdict'] == 'holds?' and dl('stage')['stale']['assumed'] == dict(n=1, stage=['task:stray'], maker=[]) and dl('stage')['lacks'] == {}
       and dl('stage')['stale']['says'].startswith('holds for what the record tells; 1 result(s)')
       and dl('maker')['stale']['assumed'] == dict(n=1, stage=[], maker=['lock:old']) and list(dl('maker')['lacks']) == ['stale_assumed']
       and 'may be in the film' in dl('maker')['lacks']['stale_assumed']['what'] and dl('maker')['lacks']['stale_assumed']['results'] == ['lock:old']
       and len(deliver.lines(Path(d) / 'maker' / 'film')[0]) == 1 and deliver.lines(Path(d) / 'stage' / 'film')[0] == []
       and json.loads((Path(d) / 'stage' / 'deps' / 'film.json').read_text())['verdict'] == 'holds?', [dl('choice'), dl('stage'), dl('maker')])
    # the film check that was not made is said; and it is made when a change is kept, not only at a stage end
    run = Path(d) / 'unmade'
    for r in [D[0], OLD, deps.record('frames:S1', 'fr', [deps.edge('lock:old', 'lo', None, 'record')], 'derived', at=7),
              deps.record('master:film.mp4', 'mm', [deps.edge('frames:S1', 'fr', None, 'record')], 'derived', at=8)]:
        deps.note(run, r)
    said_u, whole = [], deps.refresh
    deps.refresh = lambda *a, **k: (_ for _ in ()).throw(OSError('the log cannot be written'))
    try:
        got_u = deps.stage_end(run, '7-film', dict(deps=True), said_u.append)
        off_u = deps.stage_end(run, '7-film', {}, said_u.append)
    finally:
        deps.refresh = whole
    lack_u = json.loads((run / 'film' / 'delivery.json').read_text())['lacks']
    deps.stage_end(run, '7-film', dict(deps=True), said_u.append)
    ck('THE CHECK THAT WAS NOT MADE IS SAID: when the record fails at the end of a stage the delivery gets a sentence of its own ("the check of what the film is made '
       'of was not made: <why>", key `stale_unmade`, in the last line), the log says the same, the stage goes on; the next stage end that succeeds takes it back. '
       'Without the key nothing is called and nothing written',
       got_u is None and off_u is None and lack_u['stale_unmade']['what'].startswith('the check of what the film is made of was not made: the results of the run were not recorded '
                                                                                   'at the end of stage 7-film: OSError(')
       and 'the log cannot be written' in lack_u['stale_unmade']['what'] and [('WAS NOT MADE' in x) for x in said_u] == [True, False, False]
       and 'stale_unmade' not in json.loads((run / 'film' / 'delivery.json').read_text())['lacks']
       and json.loads((run / 'deps' / 'film.json').read_text())['verdict'] == 'holds', [got_u, lack_u, said_u])
    t_film = json.loads((run / 'deps' / 'film.json').read_text())['at']
    deps.note(run, D[1])                                        # the data is replaced and the change is kept; no stage ends after it
    none_k = deps.after_change(run, 'round 1 of the data was kept', {}, said_u.append)
    old_k = json.loads((run / 'deps' / 'film.json').read_text())
    new_k = deps.after_change(run, 'round 1 of the data was kept', dict(deps=True), said_u.append)
    now_k = json.loads((run / 'deps' / 'film.json').read_text())
    ck('THE RECORD IS MADE WHEN A CHANGE IS KEPT (after_change(), for the gate of a round): without it the last film check is older than the change and still says '
       'holds; with it the check is made again at that moment: verdict `stale`, the delivery has the sentence, film.json says after what; without the key nothing',
       none_k is None and old_k['verdict'] == 'holds' and old_k['at'] == t_film and new_k is not None and now_k['verdict'] == 'stale' and now_k['at'] > t_film
       and now_k['after'] == 'after round 1 of the data was kept' and now_k['stage'] is None
       and 'made from a version that was replaced' in json.loads((run / 'film' / 'delivery.json').read_text())['lacks']['stale']['what']
       and any('(after round 1 of the data was kept): DOES NOT HOLD' in x for x in said_u), [old_k, now_k, said_u[-1:]])
ck('to_ask(change=...): no list is an answer when the record knows nothing of what goes on (it raises, it does not return nobody)',
   _raises(lambda: deps.to_ask(before, roots=['shot:S9'], change='data')) and _raises(lambda: deps.to_ask(deps.Graph([D[0], CA]), change='data')))
with tempfile.TemporaryDirectory() as d:                        # the delivery: who says the carried finding, the gate of the round or the record
    for r in D + [OLD, FIX, NEW, SHOT, FR_N]:
        deps.note(d, r)
    deps.carry(d, 'task:fix', by='round 1', why='not asked', checked_by=['lock:new'], g=deps.load(d), about=['data'])
    R_ = Path(d)
    (R_ / 'reopen').mkdir()
    (R_ / 'data').mkdir()
    (R_ / 'data' / 'choice.json').write_text(json.dumps(dict(version=2)))
    told, dl = [], lambda: json.loads((R_ / 'film' / 'delivery.json').read_text())
    sys.path.insert(0, str(tree / 'filmwork'))
    import deliver  # noqa: E402
    last = lambda: deliver.lines(R_ / 'film')[0]
    gate = lambda **k: (R_ / 'reopen' / 'gate.json').write_text(json.dumps(dict(dict(checked=True, ok=True, version=2), **k)))
    gate()                                                      # a gate that keeps the round and asks nobody: its record has no verdict
    deps.stage_end(d, '7-film', dict(deps=True), told.append)
    half = 'NOT VERIFIED' in dl()['lacks']['stale']['what'] and 'stale' not in dl() and len(last()) == 1 and 'task:fix' in last()[0]
    gate(verdict='findings', listed=[dict(result='task:fix', state='unverified', left='reopen:S1:carried_fix')], left=['reopen:S1:carried_fix'])
    deps.stage_end(d, '7-film', dict(deps=True), told.append)
    once = dl()
    ck('SAID ONCE: no gate asked (no gate record, or one without a verdict): the film check\'s sentence is the delivery\'s lack `stale` and stands in the last line. A '
       'gate asked and left the ledger finding for the same author: `stale` is an entry of delivery.json beside the lacks, told_by gate, with the author and the '
       'ledger item; no lack, nothing in the last line',
       half and 'stale' not in once['lacks'] and last() == [] and once['stale']['told_by'] == 'gate' and once['stale']['authors'] == ['task:fix']
       and once['stale']['ledger'] == ['reopen:S1:carried_fix'] and once['stale']['of'] == {'task:fix': 'reopen:S1:carried_fix'}
       and once['stale']['verdict'] == 'findings' and once['stale']['version'] == 2
       and json.loads((R_ / 'deps' / 'film.json').read_text())['verdict'] == 'findings', [half, once, last()])
    n_at = once['at']
    deps.stage_end(d, '7-film', dict(deps=True), told.append)
    ck('... the next stage end with nothing changed does not write the record again', dl()['at'] == n_at)
    gate(verdict='findings', listed=[dict(result='task:other', state='unverified', left='reopen:-:carried_other')], left=['reopen:-:carried_other'])
    deps.stage_end(d, '7-film', dict(deps=True), told.append)
    diff = dl()
    ck('... DIFFERENT AUTHORS: the gate asked, and its finding is for another author than the film check names: the difference is the lack `stale`, both ways by '
       'name (who only the film check names, whom only the gate left a finding for, with its ledger item), in the last line; the entry beside the lacks names no '
       'author as told by the gate',
       diff['stale']['authors'] == [] and 'do not name the same authors' in diff['lacks']['stale']['what'] and diff['lacks']['stale']['only_film_check'] == ['task:fix']
       and diff['lacks']['stale']['only_gate'] == ['task:other'] and diff['lacks']['stale']['ledger'] == ['reopen:-:carried_other']
       and 'task:fix' in last()[0] and 'reopen:-:carried_other' in last()[0], [diff, last()])
    gate(verdict='findings', listed=[dict(result='task:fix', state='unverified', left='reopen:S1:carried_fix'), dict(result='task:other', state='unverified', left='reopen:-:carried_other')])
    deps.stage_end(d, '7-film', dict(deps=True), told.append)
    part = dl()
    ck('... one author named by both and one by the gate alone: the first is told by the gate, the second is the difference, said',
       part['stale']['authors'] == ['task:fix'] and part['lacks']['stale']['only_gate'] == ['task:other'] and 'only_film_check' not in part['lacks']['stale'], part)
    more = ['reopen:S%d:asked_no_answer_%d' % (k, k) for k in range(1, 8)]
    gate(verdict='findings', listed=[dict(result='task:fix', state='unverified', left='reopen:S1:carried_fix')], left=['reopen:S1:carried_fix'] + more)
    deps.stage_end(d, '7-film', dict(deps=True), told.append)
    ck('... COMPLETE: the entry holds EVERY ledger item the gate left (eight here, seven of them tied to no row of the record), whole and uncut; no lack, the '
       'last line is empty', dl()['stale']['ledger'] == sorted(['reopen:S1:carried_fix'] + more) and all(i in json.dumps(dl()['stale']) for i in more)
       and dl()['stale']['authors'] == ['task:fix'] and 'stale' not in dl()['lacks'] and last() == [], dl())
    gate(verdict='holds', listed=[])
    deps.stage_end(d, '7-film', dict(deps=True), told.append)
    ck('... a gate that asked and left no finding, and the film check finds an author kept unverified: said by the record (a lack, in the last line)',
       'stale' not in dl() and dl()['lacks']['stale']['only_film_check'] == ['task:fix'] and len(last()) == 1, dl())
    gate(verdict='findings', version=1, listed=[dict(result='task:fix', state='unverified', left='reopen:S1:carried_fix')])
    deps.stage_end(d, '7-film', dict(deps=True), told.append)
    ck('... a gate record for ANOTHER version of the data than the one in use is no gate that asked: the film check speaks for itself',
       'stale' not in dl() and 'NOT VERIFIED' in dl()['lacks']['stale']['what'] and 'only_film_check' not in dl()['lacks']['stale'], dl())
    gate(verdict='findings', listed=[dict(result='task:fix', state='unverified', left='reopen:S1:carried_fix')])
    deps.carry(d, 'task:fix', by='round 1', why='asked', checked_by=['lock:new'], g=deps.load(d), about=['data'], statement=SAID)
    deps.stage_end(d, '7-film', dict(deps=True), told.append)
    ck('... the author answers later and the film check holds while the gate\'s finding still stands in the ledger: that difference is said too',
       dl()['stale']['authors'] == [] and dl()['lacks']['stale']['only_gate'] == ['task:fix'] and 'NOTHING STALE IN THE FILM (at the end of stage 7-film): holds. ' in told[-1], dl())
    gate(verdict='holds', listed=[])
    deps.stage_end(d, '7-film', dict(deps=True), told.append)
    ck('... and with both holding nothing is left in the delivery record', 'stale' not in dl() and 'stale' not in dl()['lacks'] and last() == [], dl())
    for r in (deps.record('data', 'd3', [], 'chosen', at=20),):
        deps.note(d, r)
    (R_ / 'data' / 'choice.json').write_text(json.dumps(dict(version=3)))
    gate(verdict='holds', version=3, listed=[])
    deps.stage_end(d, '7-film', dict(deps=True), told.append)
    ck('... a result on a replaced version in the film is the delivery\'s lack whatever a gate said: it always speaks',
       'stale' not in dl() and 'made from a version that was replaced and not made again' in dl()['lacks']['stale']['what'] and len(last()) == 1, dl())
# what a stale result is to the film: made of it, a gate on it, or only shown
VIEWS = deps.record('task:views', 'vw', [deps.edge('data', 'd1', None, 'hash')], 'derived', at=1)              # a program's pictures for the first author
AUTH = deps.record('task:a', 'au', [deps.edge('data', 'd1', None, 'hash'), deps.edge('task:views', 'vw', None, 'hash')], 'authored', at=1)
OLD2 = deps.record('lock:old', 'lo', [deps.edge('data', 'd1', None, 'hash'), deps.edge('task:a', 'au', None, 'hash')], 'derived', at=1)
J_OLD = deps.record('task:j_old', 'jo', [deps.edge('lock:old', 'lo', None, 'hash')], 'judgement', at=2, cost=dict(session=True, minutes=4))
FIX2 = deps.record('task:fix', 'fx', [deps.edge('data', 'd1', None, 'hash'), deps.edge('lock:old', 'lo', None, 'hash'), deps.edge('task:j_old', 'jo', None, 'hash')], 'authored', at=3)
SETF = deps.record('set', 'sv', [deps.edge('task:made', 'md', None, 'time')], 'derived', at=3, parts={'m': '1'}, folder='set')     # a file nobody is known to have made
MADE = deps.record('task:made', 'md', [deps.edge('data', 'd1', None, 'hash')], 'derived', at=2)
FIN = deps.record('lock:fin', 'lf', [deps.edge('data', 'd1', None, 'hash'), deps.edge('task:fix', 'fx', None, 'hash'), deps.edge('set', 'sv', None, 'hash')], 'derived', at=4,
                  cost=dict(task=True, minutes=3))
CROP = deps.record('file:closure/crop.png', 'cr', [deps.edge('lock:fin', 'lf', None, 'record')], 'derived', at=5)
J_NEW = deps.record('task:j_new', 'jn', [deps.edge('file:closure/crop.png', 'cr', None, 'hash')], 'judgement', at=5, cost=dict(session=True, minutes=5))
FR = deps.record('frames:S1', 'fr', [deps.edge('lock:fin', 'lf', None, 'record')], 'derived', at=6, cost=dict(frames=10, frame_gpu_h=2.0))
MA = deps.record('master:film.mp4', 'mm', [deps.edge('frames:S1', 'fr', None, 'record')], 'derived', at=7)
ST = deps.record('stage:4-shots', 'sg', [deps.edge(r['id'], r['is'], None, 'time') for r in (VIEWS, AUTH, OLD2, J_OLD, FIX2, FIN)], 'chosen', at=5)
SH = deps.record('shot:S1', 'sh', [deps.edge('lock:fin', 'lf', None, 'record'), deps.edge('stage:4-shots', 'sg', None, 'record')], 'chosen', at=5)
FRS = dict(FR, **{'from': FR['from'] + [deps.edge('shot:S1', 'sh', None, 'record')]})
gu = deps.Graph([deps.record('data', 'd1', [], 'chosen'), VIEWS, AUTH, OLD2, J_OLD, FIX2, MADE, SETF, FIN, CROP, J_NEW, ST, SH, FRS, MA])
use = {r['result']: (r['state'], r['use']) for r in deps.invalid(gu, 'data')}
ck('invalid() says what each stale result is to the film: the film is made of the final lock, its frames and the master (and of the fix author\'s work); the seat '
   'that looked at the final lock and the crop cut for it are gates; the first lock, its author, the pictures that author was shown and the seat that judged it '
   'were only shown; what may have made a file of the set nobody is known to have made is said as that; the record of the stage the choice names is the '
   'film\'s, the tasks it lists are not in the film for being listed',
   use == {'lock:fin': ('stale', 'film'), 'frames:S1': ('stale', 'film'), 'master:film.mp4': ('stale', 'film'), 'task:fix': ('in view', 'film'), 'shot:S1': ('stale', 'film'),
           'file:closure/crop.png': ('stale', 'gate'), 'task:j_new': ('stale', 'gate'), 'lock:old': ('stale', 'shown'), 'task:a': ('in view', 'shown'),
           'task:views': ('stale', 'shown'), 'task:j_old': ('stale', 'shown'), 'task:made': ('stale', 'film?'), 'set': ('stale', 'film'),
           'stage:4-shots': ('stale', 'film')}, use)
pu = deps.price(gu, deps.invalid(gu, 'data'))
ck('price(): the same counts apart for each use; what was only shown is the part a rebuild does not make again',
   pu['stale']['judge_seats'] == 2 and pu['use']['gate']['stale']['judge_seats'] == 1 and pu['use']['shown']['stale']['judge_seats'] == 1
   and pu['use']['film']['stale']['frames'] == 10 and pu['use']['shown']['stale']['frames'] == 0 and pu['use']['film']['in_view']['results'] == 1
   and pu['use']['shown']['in_view']['results'] == 1 and pu['use']['film?']['stale']['results'] == 1
   and sum(pu['use'][u]['stale']['results'] for u in deps.USES) == pu['stale']['results'], pu['use'])
REDO = [deps.record('data', 'd2', [], 'chosen', at=8), dict(FIN, **{'id': 'lock:finre1', 'is': 'lf2', 'from': [deps.edge('data', 'd2', None, 'hash')] + FIN['from'][1:], 'at': 9}),
        dict(FRS, **{'is': 'fr2', 'from': [deps.edge('lock:finre1', 'lf2', None, 'record')], 'at': 10}), dict(MA, **{'is': 'mm2', 'from': [deps.edge('frames:S1', 'fr2', None, 'record')], 'at': 11})]
g2 = deps.Graph(gu.records() + REDO)
ck('... after a round that was kept, the lock that was replaced (made from the same author\'s work on the earlier data) is history: a further change makes it no gate',
   {r['result']: r['use'] for r in deps.invalid(g2, 'data') if r['result'] in ('lock:fin', 'lock:finre1')} == {'lock:fin': 'shown', 'lock:finre1': 'film'},
   {r['result']: r['use'] for r in deps.invalid(g2, 'data')})
ck('... a record with no film and no elected shot says nothing of the use', {r['use'] for r in deps.invalid(deps.Graph([deps.record('data', 'd1', [], 'chosen'), VIEWS, AUTH]), 'data')} == {None})
ring = deps.Graph(far)
ck('order(): a link to an earlier version of what the result then remade is no order (w before the set it rewrote, the set before its lock)',
   deps.order(ring, ['set', 'task:w', 'task:join', 'lock:S']) == ['task:w', 'task:join', 'set', 'lock:S'], deps.order(ring, ['set', 'task:w', 'task:join', 'lock:S']))
ck('parse(): a slot, a part of a slot, several, a dictionary',
   deps.parse('data') == {'data': None} and deps.parse(['data#a', 'data#b', 'set']) == {'data': {'a', 'b'}, 'set': None} and deps.parse({'data': ['a']}) == {'data': {'a'}})
ck('record(): an id without a kind, a class nobody knows, a link to itself are refused',
   all(_raises(f) for f in (lambda: deps.record('No Good', 'x'), lambda: deps.record('data', 'x', cls='magic'), lambda: deps.record('data', '', []),
                            lambda: deps.record('data', 'x', [deps.edge('data', 'y')]), lambda: deps.edge('data', 'x', None, 'rumour'))))
txt = 'import channels\nD = channels.load(folder)\n# channels.load(x)\nr = 0.5\nfrom simulate import R\nopen("data/events.jsonl")\n'
ck('reads(): the lines of a program that read the data themselves', [n for n, _ in deps.reads(txt)] == [2, 5, 6] and not deps.reads('import bpy\nr = 0.5\n'))
ck('changed(): the parts that differ between two versions', deps.changed({'a': '1', 'b': '2', 'c': '3'}, {'a': '1', 'b': '9', 'd': '4'}) == ['b', 'c', 'd'])

print(('FAILED (%d): %s' % (len(bad), '; '.join(bad))) if bad else
      'deps_core: the stale set of a change equals what differs in a run made from nothing, making it again gives that run, and a left-over is found')
sys.exit(1 if bad else 0)
