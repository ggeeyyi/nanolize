# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The record of the notes that cannot be read (config `advice`; checks/advice.py, RUN/advice/log.json).

docs/INTAKE.md, section 5, and the row of the key in docs/CONFIG.md say: a `log.json` that is there and cannot be
read as the record of the notes is never written over. Whoever reads it first keeps it beside as
`log.json.unreadable-<n>`, under a number no kept file has, begins a new record that names it, and the scheduler
says so in one line; the end of the scene makes each kept file one item (`advice:-:record_<n>`, left, unexamined);
a note written after that takes the number after the highest in the folder. This test holds those sentences by
the hooks the scheduler calls (advice.Advice: task_kw where a session is handed out, tell where a statement
arrives, collect at the end of the scene), on folders made here: no scene, no session, no Blender.

1. The record as it is written: a session handed out, a note for it, the end of the scene. No kept file, no line
   about the record; the note nobody names is the item `advice:-:001_<source>` (the row beside which the others
   are read).
2. The kinds, each at each moment. Kinds: a file cut in half, a file of 0 bytes, bytes that are no text, a JSON list,
   `notes` that are a string, `sessions` that are a list. Moments: the next session is handed out; a statement
   arrives; the scene ends; a later start of the scene that had ended. Each row: the kept file holds the bytes that
   were found; the line is said once and names it; the new record is one and names it with the notes that lay in
   the folder; the file of the note is as it was; the end of the scene makes the one item, and a further end and a
   further start add no item of the record, no line and no kept file.
3. Twice: a record that is cut, kept, and cut again. Two kept files, the first as it was kept; the new record names
   both; two items.
4. The number of the next note: after a record that held note 001 could not be read, a new statement becomes
   note 002 and the file of 001 keeps its bytes.
5. The key absent (and `advice: false`): no hook reads or writes; a file that cannot be read stays as it is, nothing
   is kept beside, nothing is said.
6. A session that could not be written down: where the folder was put among what the session sees and only the
   writing of the record failed, the line says that the folder was shown and the session was not written down;
   "was not shown" is said only where the folder could not be given.

Plant: the record read as before this test (what cannot be read is taken for an empty record). Every row of part 2
fails at "is not kept beside".
Second plant: one answer for both failures of part 6. The row fails at "says the folder was not shown".
"""
import json
import sys
import time
import types
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree / 'tests' / 'core'))
from fixture import *      # noqa: E402,F401,F403  (root, lib, write)

import advice              # noqa: E402
import c2vtree             # noqa: E402
import closure             # noqa: E402

NOTE = '001_plan_review.md'
ABOUT = 'could not be read'


def scene(name, cfg=None, mod=advice):
    """A run folder with what the hooks and the ledger read, and the hooks with the names the scheduler gives them."""
    r = root / name
    for d in ('q/done', 's'):
        (r / d).mkdir(parents=True, exist_ok=True)
    cfg = dict(advice=True) if cfg is None else cfg
    write(r / 'config.json', cfg)
    said = []
    ns = dict(C=types.SimpleNamespace(T0=time.time()), CFG=cfg, NOW=dict(stage='3-sim'), RUN=str(r),
              log=lambda *a: said.append(' '.join(str(x) for x in a)))
    return r, mod.Advice(ns), said


def begun(name, mod=advice):
    """A scene at work: w01 was handed out and one statement arrived for it."""
    r, A, said = scene(name, mod=mod)
    kw = A.task_kw({}, 'w01')
    assert kw['ro'] == ['%s:advice' % (r / 'advice' / 'pub')], kw
    e = A.tell('plan_review', '3-sim_1', 'The plan review', 'One reading came late.')
    assert e and e['file'] == NOTE and e['running'] == ['w01'] and (r / 'advice' / 'pub' / NOTE).is_file(), e
    return r, A, said


def ended(r, name):
    write(r / 'q' / 'done' / (name + '.json'), dict(name=name, rc=0))


def items(r):
    return {x['id']: x for x in closure.items(r, source='advice')} if (r / closure.LEDGER).is_file() else {}


def kept(r):
    return sorted(p.name for p in (r / 'advice').glob('log.json.*'))


KINDS = dict(cut=lambda b: b[:len(b) // 2], empty=lambda b: b'', binary=lambda b: b'\xff\xfe\x00' + b[:40], list=lambda b: b'[1, 2]\n',
             notes=lambda b: json.dumps(dict(json.loads(b), notes='x')).encode(), sessions=lambda b: json.dumps(dict(json.loads(b), sessions=[])).encode())


def damage(r, kind):
    p = r / 'advice' / 'log.json'
    bad = KINDS[kind](p.read_bytes())
    p.write_bytes(bad)
    return bad


def held(r, said, bad, tag, n=1, notes=(NOTE,)):
    """What the documents say of a record that could not be read, after the moment that met it."""
    name = 'log.json.unreadable-%d' % n
    assert name in kept(r), 'a record of the notes that cannot be read is not kept beside (%s; beside the record: %s)' % (tag, kept(r))
    assert (r / 'advice' / name).read_bytes() == bad, 'the kept file does not hold the bytes that were found (%s)' % tag
    lines = [x for x in said if ABOUT in x and name in x]
    assert len(lines) == 1 and lines[0].startswith('advice: '), 'the scheduler does not say once that the record was kept (%s; %s)' % (tag, said)
    d = json.loads((r / 'advice' / 'log.json').read_text())
    u = [x for x in d.get('unreadable') or [] if x.get('kept') == name]
    assert isinstance(d.get('notes'), list) and isinstance(d.get('sessions'), dict) and len(u) == 1, 'the new record does not name the kept file (%s; %s)' % (tag, d)
    assert u[0]['notes'] == list(notes) and u[0]['why'], 'the new record does not say why, or which notes lay in the folder (%s; %s)' % (tag, u)
    return d


def item(r, tag, n=1, notes=(NOTE,)):
    it = items(r).get('advice:-:record_%d' % n)
    assert it, 'the end of the scene makes no item of the record that could not be read (%s; %s)' % (tag, sorted(items(r)))
    assert it['state'] == 'left' and it['open_reason']['class'] == 'unexamined' and it['kind'] == 'advice' and it['by'] == 'intake', (tag, it)
    assert it['evidence'] == ['advice/log.json.unreadable-%d' % n] + ['advice/pub/' + f for f in notes], (tag, it['evidence'])
    return it


# ---------------------------------------------------------------- 1. the record as it is written
r, A, said = begun('plain')
ended(r, 'w01')
d = A.collect()
assert kept(r) == [] and not [x for x in said if ABOUT in x] and 'unreadable' not in d, (kept(r), said)
assert d['notes'][0]['acks']['w01']['read'] is False and sorted(items(r)) == ['advice:-:001_plan_review'], (d, sorted(items(r)))
r0, A0, said0 = scene('none')
assert A0.collect() == dict(notes=[], sessions={}) and kept(r0) == [] and not said0 and not items(r0), 'a scene without a note'
print('1. the record as it is written: no kept file, no line; the note nobody names is the one item', flush=True)


# ---------------------------------------------------------------- 2. the kinds, each at each moment
def row(kind, moment, mod=advice):
    tag = '%s, %s' % (kind, moment)
    r, A, said = begun('k_%s_%s%s' % (kind, moment, '' if mod is advice else '_p'), mod=mod)
    body = (r / 'advice' / 'pub' / NOTE).read_bytes()
    if moment == 'start':                                  # the scene had ended before the file was touched
        ended(r, 'w01')
        assert A.collect() and sorted(items(r)) == ['advice:-:001_plan_review'], tag
    bad, late = damage(r, kind), set()
    if moment == 'session':
        assert A.task_kw({}, 'w02')['ro'], tag
    elif moment == 'note':
        e = A.tell('proof_data', 'data', 'The proof on the data', 'One test failed.', later=True)
        assert e and e['running'] == [], (tag, e, said)
        late = {'advice:-:%03d_proof_data' % e['n']}       # a note for later sessions: it reaches the session of the further start below, as every such note
    elif moment == 'start':
        r, A, more = scene(r.name, mod=mod)                # the scheduler starts again: its hooks are new, the folder is the run's
        said = more
        assert A.task_kw({}, 'w01')['ro'], tag
    elif moment == 'end':
        ended(r, 'w01')
        assert A.collect() is not None, 'the end of the scene did not read the record (%s; %s)' % (tag, said)
    d = held(r, said, bad, tag)
    assert (r / 'advice' / 'pub' / NOTE).read_bytes() == body, 'the file of the note changed (%s)' % tag
    ended(r, 'w01')
    assert A.collect() is not None, (tag, said)
    it = item(r, tag)
    assert NOTE in it['open_reason']['detail'], (tag, it)
    before = (sorted(items(r)), kept(r), len([x for x in said if ABOUT in x]))
    assert A.collect() is not None, tag
    assert (sorted(items(r)), kept(r), len([x for x in said if ABOUT in x])) == before, 'a further end adds an item, a line or a kept file (%s)' % tag
    r2, A2, said2 = scene(r.name, mod=mod)
    A2.task_kw({}, 'w01')
    assert A2.collect() is not None and not [x for x in said2 if ABOUT in x], (tag, said2)
    assert (sorted(set(items(r)) - late), kept(r), len([x for x in said if ABOUT in x])) == before, 'a further start adds an item, a line or a kept file (%s)' % tag
    assert not [x for x in said + said2 if 'was not' in x], (tag, said, said2)
    return before[0]


MOMENTS = ('session', 'note', 'end', 'start')
for kind in KINDS:
    for moment in MOMENTS:
        ids = row(kind, moment)
        assert 'advice:-:record_1' in ids, (kind, moment, ids)
print('2. %d kinds at %d moments: the file is kept as it was found, one line, the new record names it, one item' % (len(KINDS), len(MOMENTS)), flush=True)

# ---------------------------------------------------------------- 3. twice
r, A, said = begun('twice')
first = damage(r, 'cut')
A.task_kw({}, 'w02')
held(r, said, first, 'twice, the first')
second = damage(r, 'cut')
assert second != first
A.task_kw({}, 'w03')
d = held(r, said, second, 'twice, the second', n=2)
assert (r / 'advice' / 'log.json.unreadable-1').read_bytes() == first, 'the first kept file was replaced'
assert [u['kept'] for u in d['unreadable']] == ['log.json.unreadable-1', 'log.json.unreadable-2'] and d['unreadable'][0]['notes'] is None, d['unreadable']
for n in ('w01', 'w02', 'w03'):
    ended(r, n)
assert A.collect() is not None
item(r, 'twice, the second', n=2)
item(r, 'twice, the first', n=1, notes=())
assert kept(r) == ['log.json.unreadable-1', 'log.json.unreadable-2'], kept(r)
print('3. cut twice: two kept files, the first as it was kept, two items', flush=True)

# ---------------------------------------------------------------- 4. the number of the next note
r, A, said = begun('number')
body = (r / 'advice' / 'pub' / NOTE).read_bytes()
bad = damage(r, 'empty')
A.task_kw({}, 'w02')
held(r, said, bad, 'number')
e = A.tell('plan_review', '3-sim_2', 'The plan review', 'A second reading came late.')
assert e and e['n'] == 2 and e['file'] == '002_plan_review.md' and e['running'] == ['w02'], 'the note after a record that could not be read has not the next number: %s' % (e,)
assert (r / 'advice' / 'pub' / NOTE).read_bytes() == body and sorted(p.name for p in (r / 'advice' / 'pub').iterdir()) == [NOTE, '002_plan_review.md']
e = A.tell('proof_data', 'data', 'The proof on the data', 'One test failed.', later=True)
assert e['n'] == 3 and e['file'] == '003_proof_data.md', e
for n in ('w01', 'w02'):
    ended(r, n)
assert A.collect() is not None and sorted(items(r)) == ['advice:-:002_plan_review', 'advice:-:003_proof_data', 'advice:-:record_1'], sorted(items(r))
print('4. the next note takes the number after the highest in the folder: no file of a note is replaced', flush=True)

# ---------------------------------------------------------------- 5. the key absent
for cfg in ({}, dict(advice=False)):
    r, A, said = scene('off_%d' % len(cfg), cfg=cfg)
    (r / 'advice').mkdir()
    (r / 'advice' / 'log.json').write_bytes(b'{"notes": [')
    assert A.task_kw(dict(x=1), 'w01') == dict(x=1) and A.tell('s', 'k', 't', 'x', later=True) is None and A.collect() is None and A.card() == ''
    A.tick()
    assert (r / 'advice' / 'log.json').read_bytes() == b'{"notes": [' and sorted(p.name for p in (r / 'advice').iterdir()) == ['log.json'] and not said, (cfg, said)
    assert not (r / closure.LEDGER).exists(), cfg
print('5. the key absent or false: no hook reads the file, nothing is kept, nothing is said', flush=True)

# ---------------------------------------------------------------- 6. a session that could not be written down
SHOWN = 'the folder of notes was shown to'
NOT_SHOWN = 'the folder of notes was not shown to'


def unwritten(mod, tag):
    r, A, said = begun('w_' + tag, mod=mod)
    real = mod._write

    def fails(path, obj):
        raise OSError(28, 'No space left on device')
    mod._write = fails
    try:
        kw = A.task_kw(dict(ro=['/x:y']), 'w02')
    finally:
        mod._write = real
    assert kw['ro'] == ['/x:y', '%s:advice' % (r / 'advice' / 'pub')], kw
    assert not [x for x in said if NOT_SHOWN in x], 'the line says the folder was not shown to a session that sees it (%s)' % said
    assert len([x for x in said if SHOWN in x and 'w02' in x and 'not written down' in x and 'No space left' in x]) == 1, said
    assert 'w02' not in json.loads((r / 'advice' / 'log.json').read_text())['sessions']
    r, A, said = scene('n_' + tag, mod=mod)
    (r / 'advice').mkdir()
    (r / 'advice' / 'pub').write_text('a file where the folder should be')
    kw = A.task_kw(dict(ro=['/x:y']), 'w01')
    assert kw == dict(ro=['/x:y']) and len([x for x in said if NOT_SHOWN in x and 'w01' in x]) == 1 and not [x for x in said if SHOWN in x], (kw, said)


unwritten(advice, 'tree')
print('6. only the writing of the record failed: the line says the folder was shown; "not shown" only where it could not be given', flush=True)


# ---------------------------------------------------------------- the plants (after the rows: a row of the tree fails at its own sentence first)
def other(old, new):
    """The module of the tree with one place changed."""
    text = c2vtree.find('advice.py', tree).read_text()
    assert text.count(old) == 1, 'the plant does not find its place in checks/advice.py: %r' % old[:60]
    mod = types.ModuleType('advice_planted')
    exec(compile(text.replace(old, new), 'advice_planted.py', 'exec'), mod.__dict__)
    return mod


def planted(fn, word):
    try:
        fn()
    except AssertionError as e:
        assert word in str(e), 'the plant is seen, but not at its sentence: %s' % e
        return True
    return False


P1 = other("    if why is None:\n        return d\n", "    if why is None:\n        return d\n    return dict(notes=[], sessions={})\n")
seen = [(k, m) for k in KINDS for m in MOMENTS if planted(lambda: row(k, m, mod=P1), 'is not kept beside')]
assert len(seen) == len(KINDS) * len(MOMENTS), 'the plant (what cannot be read is taken for an empty record) is not seen in every row: %s' % seen
print('plant: what cannot be read taken for an empty record: seen in %d of %d rows' % (len(seen), len(KINDS) * len(MOMENTS)), flush=True)
P2 = other("            self.log('the folder of notes was shown to', name, 'and the session was not written down as one a note can reach:', repr(e)[:200])\n",
           "            self.log('the folder of notes was not shown to', name, repr(e)[:200])\n")
assert planted(lambda: unwritten(P2, 'plant'), 'says the folder was not shown'), 'the plant (one answer for both failures) is not seen'
print('plant: one answer for both failures of part 6: seen', flush=True)
print('PASS')
