# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A run whose stamp goes while its scheduler lives: nothing is written in another mode, a record written before
keeps its mark, and no record is half marked.

The rule this test follows. The keeper of the stamp (siteconf.made) tells what the file says now: "no stamp" once
the file is gone. The seat seam of lib holds what the process STARTED its run in: lib.models_mode() with no
argument answers that mode for as long as the process lives; where a session would start, the seam compares the
keeper's answer with it and refuses the session when they differ (no stamp, a file that is no stamp, another
mode), and the run waits until the stamp is back with the same mode. onemodel keeps nothing: for the run the
process works on it asks lib.models_mode() at every question (onemodel.mode, onemodel.stamp), so what a living
scheduler writes while its run waits is written in the mode it started in.

That property of the seam is another part's work. It is tested here first on the STAND-IN of the seam
(_port_pm2.seam with force: put in place also where the tree has a seam of its own), which has it. The same cases
are then run on the tree's OWN seam where the tree has one, and they must pass there too: a tree whose seam asks
the keeper at every question does not hold the started mode, its later records would lose their marks while its
sessions stay the one tool's, and this test fails on it. A tree without a seam of its own (this part alone) has
nothing to run them on, and the last line says so.

Cases, each a process of its own, bound by hand to a run as a scheduler is to its run:

    codex    a one-model run. The process asks first (the seam is bound), writes a stage record, the ledger, the
    claude   pilots' record and the delivery record: each says the one model. Then, for each of four events (the
             stamp is gone; it is a file that is no stamp; it names the other mode; it says both), first with the
             keeper not told and then told by a fresh read as a writer tells it:
               every function of onemodel that a row, a record or a sentence passes through (mode, stamp, tool,
               tools, looks, mark, stage, words, line), under the names the process has for its run, still says
               the mode it started in; stamp() names the mode and never another one;
               a stage record, the ledger, the pilots' record and the delivery record written NOW say the one
               model in every field, `judged_by` is the one of before, and the last lines say JUDGED BY ONE MODEL
               once: nothing is unmarked, nothing is in another mode;
               THE MOMENT ITSELF: a stage record whose function made rows and looks, then lost the stamp, then
               made more of them, carries the one mode in all its fields (the rows of before and after, the
               looks, the sentence, `judged_by`); so does a record that takes a receipt of itself after the
               stamp went, and the ledger whose lock was held while the stamp went.
             After each event the stamp is put back: the answers are the first ones. At the end the records
             written before the first event are byte for byte what they were, and the ledger that was first
             written before it still says the backend.
    both     a run of both models that has a stamp (local): the same events (gone, no stamp, each one-model
             mode). No row gets a `tool`, no record a `judged_by`, no sentence is reworded, in any of the same
             records and at the moment itself: a stamp that appears or changes makes no living run a one-model run.
             The config and the stamp of this local run are those of a run the tree's own pool/mkrun.py makes on
             a made-up site with the backend `local` (_port_pm2.local_fixture: the command's own files, taken
             into the run the fixture binds; no `backend` is written into a config by this test). Where the
             tree's mkrun.py writes no stamp (without that line of another part no command makes a local run),
             the stamp is laid by the test, and the last line says so. The stamps put in its place by the
             events are laid on purpose, as before: they are the fault this test is about.
    unstarted  a process that was bound to a run by hand and never started, in a tree with a seam, on a file that
             is no stamp: there is no mode it started in, and the first question of each kind ends it with the
             sentence of the start (`stamp mismatch for RUN: ...`) and its class (release.Mismatch: 78), not with
             an error that a `try` of an advisory step would pass over. An error is not kept: with the file mended
             the next question is answered.

No session, no Blender.   python3 port_pm2_wait.py TREE"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'core'))
import _port_pm2 as P  # noqa: E402

if len(sys.argv) < 3:
    tree = Path(sys.argv[1]).resolve()
    got = P.each(__file__, tree, P.MODES + ('unstarted',))
    assert all(got[c]['stood'] and got[c]['events'] == 4 for c in P.MODES) and got['unstarted']['ended'] == 9, got
    assert got['codex']['records'] == got['claude']['records'] > 0 and got['codex']['fields'] == got['claude']['fields'] > 0 and got['both']['fields'] == 0, got
    own, on = "the tree has no seat seam of its own: the same cases were run on no other seam", 'on the stand-in of the seat seam, which holds the started mode'
    if 'def models_mode' in (tree / 'common' / 'lib.py').read_text():
        held, why, theirs = [], '', {}
        for c in P.MODES:
            p = subprocess.run([sys.executable, __file__, str(tree), c, 'own'], capture_output=True, text=True, timeout=800)
            held.append(p.returncode == 0)
            if p.returncode and not why:
                tail = [x for x in (p.stderr or p.stdout).strip().split('\n') if x.strip()]
                why = '%s: %s' % (c, ' '.join(tail[-1].split())[:300] if tail else 'rc %s' % p.returncode)
            for x in p.stdout.split('\n'):
                if x.startswith('OUT '):
                    theirs[c] = json.loads(x[4:])
        assert all(held), ("the tree's own seat seam does NOT hold the mode a process started in (the same cases: %s): what a living run writes after its "
                           "stamp went would not say the mode it started in. First difference, %s"
                           % (', '.join('%s %s' % (c, 'passes' if h else 'fails') for c, h in zip(P.MODES, held)), why))
        assert all(not theirs[c]['stood'] and theirs[c]['events'] == 4 for c in P.MODES), theirs
        assert all(theirs[c][k] == got[c][k] for c in P.MODES for k in ('asked', 'records', 'fields')), (theirs, got)
        own = ("the tree's own seat seam HOLDS the mode a process started in: the same cases pass on it in all three modes (%d questions, %d records, "
               "%d fields in the mode codex, as on the stand-in)" % (theirs['codex']['asked'], theirs['codex']['records'], theirs['codex']['fields']))
        on = "on the stand-in of the seat seam and on the tree's own; both hold the started mode"
        print('  [own] ' + own, flush=True)
    print('port_pm2_wait ok (%s): in a run that started with one model and whose stamp '
          'then went, was no stamp, named the other mode or said both (the keeper told and not told), %d questions of onemodel and %d records '
          'written while it waited say the one model in every field (%d fields; none unmarked, none in another mode), a record whose writing began '
          'before the stamp went and ended after is whole in one mode (a stage record, a record with a receipt, the ledger under its lock), and the '
          'records written before are byte for byte what they were; a run that started with both gets no mark from a stamp that appears or changes; '
          'a process that never started ends at its first question on a file that is no stamp (%d kinds of question). %s. '
          'The run of the mode both is a local run: %s. Before its stamp is changed, %s'
          % (on, got['codex']['asked'], got['codex']['records'], got['codex']['fields'], got['unstarted']['ended'], own[0].upper() + own[1:], got['both']['local'],
             P.bound_all(got, ('codex', 'claude', 'unstarted'))))
    sys.exit(0)

MODE = sys.argv[2]
OWN = len(sys.argv) > 3 and sys.argv[3] == 'own'
from fixture import *  # noqa: E402,F401,F403
import closure  # noqa: E402
import deliver  # noqa: E402
import onemodel  # noqa: E402
import pilots  # noqa: E402
import siteconf  # noqa: E402

CFG = dict(res=[256, 144], frames=9, fable=True, view_s=1)
write(run / 'config.json', CFG)
lib.C.CFG = None
if MODE == 'unstarted':
    (run / siteconf.MADE).write_bytes(b'{"models": ')
    out = dict(stood=P.seam(lib, force=True), ended=0)
    sentence = 'stamp mismatch for %s: ' % run
    for ask in (onemodel.mode, onemodel.stamp, onemodel.mark, lambda: onemodel.mode(str(run)), lambda: onemodel.tools(dict(model='codex')),
                lambda: onemodel.words(P.HEAD), lambda: onemodel.tool('codex', run), lambda: onemodel.line(CFG, str(run)), lambda: onemodel.stage(dict(votes=1), 0.0)):
        try:
            ask()
        except SystemExit as exc:
            assert str(exc.code).startswith(sentence), exc.code
            assert isinstance(exc, lib.release.Mismatch), 'the first question ends the process as %s, not as release.Mismatch (78)' % type(exc).__name__
            out['ended'] += 1
        else:
            raise AssertionError('a file that is no stamp was read as a stamp by a process that never started')
    BOUND = P.bound(tree, root, run, 'codex')       # the file mended (config and stamp of a run pool/mkrun.py makes on a site of that tool): an error was not kept, and the process is bound now
    assert onemodel.mode() == 'codex' and onemodel.stamp() == dict(backend='slurm', models='codex') and onemodel.tool('claude') == dict(tool='codex')
    print('unstarted: %d kinds of question end the process with the sentence; the mended file is read' % out['ended'], flush=True)
    line, out['bound'] = P.bound_said(MODE, BOUND, 'codex')
    print(line, flush=True)
    print('OUT ' + json.dumps(out, sort_keys=True))
    sys.exit(0)
if MODE == 'both':                                    # (a run of both gets a stamp too, so that there is a file to go: a LOCAL run, with the config and
    LOCAL = P.local_fixture(tree, root, run)          # the stamp of a run the tree's own pool/mkrun.py makes on a local site with this config)
    lib.C.CFG = None
    assert all(lib.read_json(run / 'config.json')[k] == v for k, v in CFG.items())
BOUND = [] if MODE == 'both' else P.bound(tree, root, run, MODE)                # (one tool: config and stamp of a run pool/mkrun.py makes on a site of that tool, P.site_fixture; both: no stamp)
out = dict(stood=P.seam(lib, force=not OWN), asked=0, records=0, fields=0)
if MODE == 'both':
    out['local'] = P.how_said([LOCAL])
assert out['stood'] != OWN
s = module()                                          # the scheduler of this run: it owns the run, as lib.stage asks
one = MODE if MODE != 'both' else None
STAMP = (run / siteconf.MADE).read_bytes()
FILE = run / siteconf.MADE
SEATS = lambda: [dict(model='codex'), dict(model='claude')]
where, last = run / 'film', []


def modes(obj):
    """Every value in obj that says a mode: each `tool`, each `one_model`, and mode, tool and seats of a `judged_by`."""
    got = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ('tool', 'one_model'):
                got.append(v)
            elif k == 'judged_by' and isinstance(v, dict):
                got += [v.get('mode'), v.get('tool')] + list((v.get('seats') or {}).values())
            else:
                got += modes(v)
    elif isinstance(obj, list):
        for v in obj:
            got += modes(v)
    return got


def whole(name, rec, n):
    """A record of this run says the mode the process started in, in all its fields (n of them: `tool` of each row
    and vote, `one_model` of each look, and mode, tool and both seats of `judged_by`); none in a run of both."""
    got = modes(rec)
    if one:
        assert got and set(got) == {one} and len(got) == n, '%s: %d field(s) say %s, wanted %d that say %s' % (name, len(got), sorted(set(map(str, got))), n, one)
        assert rec.get('judged_by') == by, '%s: `judged_by` is not the one of before the stamp went: %s' % (name, rec.get('judged_by'))
    else:
        assert not got and not P.found(rec), '%s of a run that started with both models carries a mark: %s' % (name, P.found(rec))
    out['records'] += 1
    out['fields'] += len(got)


def says(tag):
    """Every function of onemodel that a row, a record or a sentence passes through, asked about the run this
    process works on under each name it has for it: all say the mode the process started in."""
    for name in (None, run, str(run)):
        got = [onemodel.mode(name), onemodel.stamp(name).get('models', 'both') if one else None, onemodel.tool('codex', name).get('tool'),
               onemodel.tool('claude', name).get('tool')]
        assert (onemodel.stamp(name).get('models', 'both') == MODE) and set(onemodel.stamp(name)) <= {'backend', 'models'}, (tag, onemodel.stamp(name))
        got += [r.get('tool') for r in onemodel.tools(SEATS(), run=name)] + [onemodel.tools(dict(family='claude'), 'family', name).get('tool')]
        look = onemodel.looks(dict(t0=dict(votes=dict(codex=dict(fail=1), claude=dict(fail=2)))), name)['t0']
        got += [look.get('one_model'), look['votes']['codex'].get('tool'), look['votes']['claude'].get('tool')]
        for m in (onemodel.mark(CFG, name), onemodel.stage(dict(votes=1), 0.0, run=name)):
            assert (m.get('judged_by') == by) if one else m == {}, (tag, name, m)
            got += modes(m) if one else [None]
        assert onemodel.stage(dict(votes=1, receipt='x'), 0.0, run=name) == {}
        assert set(got) == {one}, 'in the state "%s" a question about %r said %s; the process started in %s' % (tag, name, sorted(set(map(str, got))), MODE)
        assert onemodel.words(P.HEAD, name) == (P.head_one(one) if one else P.HEAD) and onemodel.words(P.REMARK, name) == (P.remark_one(one) if one else P.REMARK), tag
        assert onemodel.line(CFG, name) == line, (tag, onemodel.line(CFG, name)[:120])
        out['asked'] += 15


N = [0]


def written(tag):
    """The records a scheduler writes, written NOW: each is whole in the mode the process started in."""
    N[0] += 1
    n = N[0]
    lib.stage('w%d' % n, lambda: dict(votes=dict(a=2, b=1), rows=onemodel.tools(SEATS())))
    whole('a stage record (%s)' % tag, lib.read_json(run / 'stage' / ('w%d.json' % n)), 6)
    closure.add(run, 'qc', 'S1', 'k%d' % n, 'the lamp flickers', frames=[40, 52], version='S1a', seats=SEATS())
    ledger = lib.read_json(run / 'findings.json')
    whole('the ledger (%s)' % tag, ledger, 4 + 2 * len(ledger['items']))
    assert (ledger.get('backend'), ledger.get('models')) == (BACKEND, MODE), 'the ledger says another stamp than the run started with (%s): %s' % (
        tag, (ledger.get('backend'), ledger.get('models')))
    pilots.save(run, pilots.load(run))
    whole('pilots.json (%s)' % tag, lib.read_json(run / 'pilots.json'), 4)
    del last[:]
    assert deliver.last(0, lambda *a: last.append(' '.join(map(str, a))), where=where, what='film') == 0
    rec = deliver.read(where)
    whole('film/delivery.json (%s)' % tag, rec, 4)
    assert rec.get('models', 'both') == MODE and [x for x in last if x.startswith('JUDGED BY ONE MODEL')] == ([line] if one else []), (tag, last)


def moment(tag, event):
    """A record whose writing STARTED before the stamp went and ended after: one mode in all its fields."""
    N[0] += 1
    n = N[0]

    def fn():
        rows = onemodel.tools(SEATS())                                   # made before the stamp goes
        look = onemodel.looks(dict(t0=dict(votes=dict(codex=dict(fail=1), claude=dict(fail=0)))))
        text = [onemodel.words(P.HEAD)]
        event()                                                          # the stamp goes while the record is being made
        return dict(votes=dict(a=1), before=rows, after=onemodel.tools(SEATS()), text=text + [onemodel.words(P.HEAD)],
                    looks=dict(look, **onemodel.looks(dict(t1=dict(votes=dict(codex=dict(fail=0), claude=dict(fail=3)))))))
    lib.stage('m%d' % n, fn)
    rec = lib.read_json(run / 'stage' / ('m%d.json' % n))
    whole('a stage record whose function lost the stamp half way (%s)' % tag, rec, 14)
    assert rec['text'] == [P.head_one(one) if one else P.HEAD] * 2 and all(r.get('tool') == one for r in rec['before'] + rec['after']), rec
    FILE.write_bytes(STAMP), tell()

    def sealed():                                   # a record that takes a receipt of itself, as the cut of a film does: who judged goes in before the receipt
        res = dict(votes=dict(a=1), rows=onemodel.tools(SEATS()))
        event()
        res.update(onemodel.stage(res, name='r%d' % n))
        res['receipt'] = hashlib.sha256(json.dumps(res, sort_keys=True).encode()).hexdigest()
        return res
    lib.stage('r%d' % n, sealed)
    rec = lib.read_json(run / 'stage' / ('r%d.json' % n))
    whole('a record with a receipt, taken after the stamp went (%s)' % tag, rec, 6)
    body = {k: v for k, v in rec.items() if k not in ('receipt', '_start', '_end')}
    assert rec['receipt'] == hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest(), 'something was put into the record after its receipt (%s)' % tag
    FILE.write_bytes(STAMP), tell()
    with closure.ledger(run) as d:                  # the ledger under its lock while the stamp goes
        d['seen'] = d.get('seen', 0) + 1
        event()
    ledger = lib.read_json(run / 'findings.json')
    whole('the ledger whose lock was held while the stamp went (%s)' % tag, ledger, 4 + 2 * len(ledger['items']))
    assert (ledger.get('backend'), ledger.get('models')) == (BACKEND, MODE), (tag, ledger.get('backend'), ledger.get('models'))


def tell():
    """As a writer of a stamp tells the keeper: a fresh read (an error is not kept: the next question reads again)."""
    try:
        siteconf.made(run, fresh=True)
    except ValueError:
        pass


def keeper():
    try:
        return siteconf.made(run).get('models', 'both')
    except ValueError:
        return 'no stamp at all'


# ---------------------------------------------------------------- before: the process asks first, and writes its records
BACKEND = json.loads(STAMP)['backend']
by = P.marked(onemodel.mark(CFG)['judged_by'], one) if one else None
line = onemodel.line(CFG)
assert bool(line) == bool(one) and onemodel.stamp() == json.loads(STAMP)
deliver.lack('missing', 'a subtitle', where=where)
says('before')
written('before')
BEFORE = {p: p.read_bytes() for p in (run / 'stage' / 'w1.json', run / 'pilots.json')}

# ---------------------------------------------------------------- the stamp goes, is no stamp, names another mode
other = [m for m in onemodel.TOOLS if m != one]
EVENTS = [('the stamp is gone', None), ('a file that is no stamp', b'{"models": ')] + \
    [('a stamp of the mode %s' % m, json.dumps(dict(backend='slurm', models=m), sort_keys=True).encode()) for m in other] + \
    ([('a stamp that says both', json.dumps(dict(backend='local', models='both'), sort_keys=True).encode())] if one else [])
assert len(EVENTS) == 4


def put(raw):
    if raw is None:
        if FILE.exists():
            FILE.unlink()
    else:
        FILE.write_bytes(raw)


for what, raw in EVENTS:
    for told in (False, True):
        tag = '%s, the keeper %s' % (what, 'told' if told else 'not told')
        put(raw)
        if told:
            tell()                                  # (a run of both whose stamp is gone is a run of both to the keeper as well: the one event that changes no mode)
            assert keeper() != MODE or (not one and raw is None), 'the keeper still says %s after %s: the case shows nothing' % (MODE, tag)
        says(tag)
        written(tag)
        FILE.write_bytes(STAMP)                     # the stamp is back with the same mode: the run goes on, and says what it said
        tell()
        assert onemodel.stamp() == json.loads(STAMP) and keeper() == MODE, (tag, onemodel.stamp())
        says('the stamp back after ' + tag)
    moment(what, lambda: (put(raw), tell()))
    FILE.write_bytes(STAMP)
    tell()
    print('%s: %s: every question and every record written while the run waited says %s; the record written across the moment is whole'
          % (MODE, what, 'the one model' if one else 'nothing of a one-model run'), flush=True)

# ---------------------------------------------------------------- the scene ends while the stamp is gone; what was written before is what it was
put(None)
tell()
summary = closure._close(run, CFG, lambda it: 'the scene ended')
assert (summary.get('judged_by') == by) if one else 'judged_by' not in summary, summary.get('judged_by')
assert (lib.read_json(run / 'findings.json')['scene'].get('judged_by') == by) if one else not P.found(lib.read_json(run / 'findings.json'))
out['records'] += 1
for p, was in BEFORE.items():
    assert p.read_bytes() == was, 'a record written before the stamp went was changed: %s' % p.name
out['events'] = len(EVENTS)
if MODE != 'both':                                    # (the run of the mode both is the local run above, said there)
    line, out['bound'] = P.bound_said(MODE, BOUND)
    print(line, flush=True)
print('OUT ' + json.dumps(out, sort_keys=True))
