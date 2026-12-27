# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A stage record that carries a receipt of itself says who judged BEFORE the receipt is taken, and nothing is
added to it afterwards.

Two stage records of the tree hold a digest of themselves, taken inside the stage's function and checked by the
program after lib.stage has written the record:

    3-cut    of a film    drivers/film.py: `result['receipt'] = lib.fingerprint(result)` in checked_cut, and after
                          the stage `if cut.get('receipt') != lib.fingerprint(contents): raise RuntimeError('changed
                          cut record')` (contents: the record without receipt, _start, _end)
    4-owner  of a scene   checks/owner_stage.py: `return dict(out, receipt=receipt(out))`, and after the stage
                          `self.require(result and result.get('receipt') == receipt(result), 'changed owner record')`

lib.stage adds `judged_by` (and `controls_dropped`) to every stage record of a one-model run after the function
has returned. On a record with a receipt that is a change after the receipt: the program's own check then stops
the film at 3-cut and the scene at 4-owner. So the function that takes the receipt puts the two fields in on a
line before it (onemodel.stage), the receipt guards them, and lib.stage adds nothing to a record that has one.
A run of both models: onemodel.stage is {} at both places and the records are the reference's.

Cases, each a process of its own:

film-both, film-codex, film-claude
    a small film with an editor through film.main() (tests/more/_editsafe.py, stand-in sessions; the seat seam is
    the tree's own, else the stand-in of _port_pm2.py). A film of one tool has the config and the stamp of a run
    the tree's own pool/mkrun.py makes (--script film.py) with the film's config on a made-up site of slurm and
    that tool (_port_pm2.site_run; the case's line says whether that command wrote the stamp or the test laid
    it). The film ends with rc 0 and no reason; the cut's receipt
    is the digest of the stored record without receipt, _start, _end, as the film checks it; in a one-model film
    the cut's record and every other stage record of the film say `judged_by`, in a film of both none has a field
    of a one-model run. Then, in the same run, the lines of the two programs as the programs have them: the line
    that takes the receipt with the lines of onemodel right before it, run as the function of a stage through
    lib.stage, and the program's own check on the record as it was written (R.statement: the statement is taken
    from the program's file by its text, so a tree without the line before the receipt runs without it).
scene-codex, scene-claude
    a whole stand-in scene with the owner stage (tests/more/_scene.py, the scene of owner_alone.py: `owner_rounds`
    1) whose run has config and stamp of a one-model run before its scheduler starts (_port_pm2_plug.py: those of
    a run the tree's own pool/mkrun.py makes with the scene's config on a made-up site of that tool): the scene
    ends, the record of 4-owner says `judged_by` and its receipt holds, and so do the receipts of the elections
    that stage 4 took (sched.py: `r['receipt'] = lib.fingerprint(r)`, after every row of the election was marked).
    In a tree with the seat seam no task of the scene is a session of the other tool. In a tree without it the
    plug puts the stand-in of _port_pm2.py in its place, which seats what asks lib.seat and is not the seam: the
    scene of the mode codex ends with it, and the kinds of its tasks are not held.
    The scene of the mode claude is NOT MADE, in any tree, and the last line says so. The reason is the stand-in
    scene, not the mode: the ballot of a Claude judge counts only with the record that its pictures reached it
    (lib.ballot: ask.delivered, claude_saw), and the stand-in sessions of _scene.py leave no such record. In a
    stand-in scene of both models the Codex seats carry every vote; in the mode claude every judge is a Claude
    session, so the first vote that must have a ballot has none. What is held instead: the scene stops there
    (stage 3-look, `no valid ballot`, exit 2), before any record with a receipt, and not at a receipt.

No session of a model, no Blender.   python3 port_pm2_receipt.py TREE"""
import json
import os
import subprocess
import sys
import tempfile
import textwrap
import types
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'core'))
import _port_pm2 as P  # noqa: E402

CASES = ('film-both', 'film-codex', 'film-claude', 'scene-codex', 'scene-claude')
OUTSIDE = ('receipt', '_start', '_end')             # what the receipt of a stage record is not taken of
if len(sys.argv) < 3:
    got = P.each(__file__, Path(sys.argv[1]).resolve(), CASES)
    assert got['film-both']['stages'] == got['film-codex']['stages'] == got['film-claude']['stages'], got
    assert got['film-both']['marked'] == 0 and all(got['film-' + m]['marked'] == len(got['film-' + m]['stages']) for m in ('codex', 'claude')), got
    scene = lambda m: ('%s: NOT MADE (%s)' % (m, got['scene-' + m]['not_made']) if got['scene-' + m].get('not_made') else
                       '%s: ended, %d tasks, the owner record and %d elections hold their receipts' % (m, got['scene-' + m]['tasks'], got['scene-' + m]['elections']))
    print('port_pm2_receipt ok: a film of each mode gets past 3-cut (rc 0; stage records %s); the receipt of the cut and of the owner record is '
          'the digest of the stored record, with `judged_by` under it in a one-model run (%d and %d stage records of the films say it, 0 in the '
          'film of both); a whole one-model scene with the owner stage, %s; %s; the seat seam was %s; %s'
          % (', '.join(got['film-both']['stages']), got['film-codex']['marked'], got['film-claude']['marked'], scene('codex'), scene('claude'),
             'a stand-in of this test' if got['film-codex']['stood'] else "the tree's own", P.bound_all(got, CASES[1:])))
    sys.exit(0)

CASE = sys.argv[2]
KIND, MODE = CASE.split('-')
STAMP = dict(backend='slurm', models=MODE) if MODE != 'both' else {}
out = dict(case=CASE)


def held(rec, fingerprint):
    """The receipt of a stage record is the digest of the record without receipt, _start, _end (as its program checks it)."""
    return bool(rec.get('receipt')) and rec['receipt'] == fingerprint({k: v for k, v in rec.items() if k not in OUTSIDE})


def tail(path, anchor, ns):
    """The `return` of a program's function whose line holds `anchor` (once in the file), with the lines right
    before it that speak of onemodel, as a function that reads its names from ns."""
    lines = Path(path).read_text().split('\n')
    hits = [i for i, x in enumerate(lines) if anchor in x]
    assert len(hits) == 1, '%s: %d lines hold %r' % (path, len(hits), anchor)
    lo = hits[0]
    while 'onemodel.' in lines[lo - 1]:
        lo -= 1
    exec('def _tail():\n' + textwrap.indent(textwrap.dedent('\n'.join(lines[lo:hits[0] + 1])), '    '), ns)
    return ns['_tail']


# ================================================================ a film through film.main(), and the two programs' own lines
if KIND == 'film':
    from _editsafe import *  # noqa: E402,F401,F403
    import c2vtree  # noqa: E402
    import onemodel  # noqa: E402
    import owner_stage  # noqa: E402
    cfg = dict(editor=True, cut_judges=0, plan_review='off', edit_wait_min=0, fable=True)
    BOUND = []
    if MODE != 'both':                              # a film of one tool: its config and its stamp are those of a run the tree's own pool/mkrun.py
        whole = dict(dict(scene_runs=['A', 'B'], scene_max_min=1, fable=False), **cfg)      # makes (--script film.py) on a made-up site of slurm and that
        twin, how, added = P.site_run(tree, root, 'twin_film', whole, 'slurm', MODE, script='film.py')     # tool, with the config film_run writes for
        cfg.update(added)                           # these two scenes (held below). What the command wrote beside it is given to film_run, whose module
        BOUND.append((how, added))                  # reads the config when it is loaded; no key is written by this test
    f, show, sc = film_run([[48, 36], [36, 48]], cfg=cfg, handle=2)
    if MODE != 'both':
        assert lib.read_json(run / 'config.json') == json.loads((twin / 'config.json').read_text()), 'film_run wrote another config than the twin was made with'
        P.taken(twin, run)
    else:
        P.stamp(run, 'both')                        # (no file for a film of both)
    lib.C.CFG = None
    out['stood'] = P.seam(lib)
    assert onemodel.mode() == (MODE if MODE != 'both' else None)
    seen = []
    stand_in(f, [dict(clips=[part('A.S1', 1, 48), part('B.S1', 1, 36), part('A.S2', 1, 36), part('B.S2', 1, 48)], note='in the order of the film')], seen)
    rc = f.main()
    failed = (run / 'failed.flag').read_text()[-600:] if (run / 'failed.flag').exists() else None
    assert rc == 0 and reason() is None and failed is None, 'the film of mode %s did not get past its cut: rc %s, %s, %s' % (MODE, rc, reason(), failed)
    stages = {p.name[:-5]: lib.read_json(p) for p in sorted((run / 'stage').glob('*.json'))}
    stages = {n: r for n, r in stages.items() if '_start' in r}      # the records lib.stage wrote (1-show is laid there by the film's helper)
    cut = stages['3-cut']
    assert held(cut, lib.fingerprint) and cut.get('parts'), 'the cut record does not hold its receipt: %s' % sorted(cut)
    out['stages'] = sorted(stages)
    out['marked'] = sum(1 for r in stages.values() if 'judged_by' in r)
    for name, rec in stages.items():
        if MODE == 'both':
            assert not P.found(rec) and 'controls_dropped' not in rec, '%s of a film of both models has a field of a one-model run: %s' % (name, P.found(rec))
        else:
            P.marked(rec.get('judged_by'), MODE)
    assert '3-edit' in stages and len(stages) >= 2, sorted(stages)

    # ---- the programs' own lines: the receipt with what stands before it, through lib.stage, then the program's check
    film_py, owner_py = c2vtree.find('film.py', tree), c2vtree.find('owner_stage.py', tree)
    guard = patch.object(lib, 'guard', P.quiet)     # (the film has ended and given its run back: the stages below are this test's own)
    guard.start()

    def cut_fn():
        result = dict(parts=[dict(scene='lastA', frames=1)], files={}, request='r0')
        P.R.statement(film_py, "result['receipt'] = lib.fingerprint(result)", dict(result=result, lib=lib), before=True)
        return result
    lib.stage('port_pm2_cut', cut_fn)
    rec = lib.read_json(run / 'stage' / 'port_pm2_cut.json')
    ns = dict(cut=rec, lib=lib)
    P.R.statement(film_py, "contents = {k: v for k, v in cut.items()", ns)
    P.R.statement(film_py, "if cut.get('receipt') != lib.fingerprint(contents):", ns)      # raises RuntimeError('changed cut record') as the film does

    def require(ok, why):
        assert ok, why
    owner_fn = tail(owner_py, 'return dict(out, receipt=receipt(out))',
                    dict(out=dict(shots={}, trials=[], until=1.0, floor='major', rounds=1), receipt=owner_stage.receipt, onemodel=onemodel, STAGE=owner_stage.STAGE))
    lib.stage(owner_stage.STAGE, owner_fn)
    own = lib.read_json(run / 'stage' / (owner_stage.STAGE + '.json'))
    P.R.statement(owner_py, "'changed owner record'", dict(self=types.SimpleNamespace(require=require), result=own, receipt=owner_stage.receipt))
    for name, r in (('the cut', rec), ('the owner record', own)):
        assert held(r, lib.fingerprint), name
        if MODE == 'both':
            assert not P.found(r) and 'controls_dropped' not in r, (name, sorted(r))
        else:
            P.marked(r.get('judged_by'), MODE)
    # a record without a receipt gets the two fields from lib.stage, as before; one with a receipt gets nothing from it
    lib.stage('port_pm2_plain', lambda: dict(votes=dict(a=1)))
    plain = lib.read_json(run / 'stage' / 'port_pm2_plain.json')
    assert sorted(plain) == (['_end', '_start', 'votes'] if MODE == 'both' else ['_end', '_start', 'judged_by', 'votes']), sorted(plain)
    lib.stage('port_pm2_closed', lambda: dict(votes=dict(a=1), receipt='taken by the function'))
    assert sorted(lib.read_json(run / 'stage' / 'port_pm2_closed.json')) == ['_end', '_start', 'receipt', 'votes']
    guard.stop()
    print('%s: the film ended rc 0 past its cut; the cut and the owner record hold their receipts through lib.stage and the programs\' own checks; '
          '%d of %d stage records of the film say judged_by' % (CASE, out['marked'], len(stages)), flush=True)
    line, out['bound'] = P.bound_said(CASE, BOUND, MODE)
    print(line, flush=True)

# ================================================================ a whole one-model scene with the owner stage
else:
    tree = Path(sys.argv[1]).resolve()
    sys.path.insert(0, str(tree))
    import c2vtree  # noqa: E402,F401
    import fileio  # noqa: E402
    from _owner_compose import QUIET  # noqa: E402
    out['stood'] = 'def models_mode(' not in c2vtree.find('lib.py', tree).read_text()
    tmp = Path(tempfile.mkdtemp(prefix='port_pm2_receipt-'))
    run = tmp / 'scene'
    env = {k: v for k, v in os.environ.items() if k not in ('KILL', 'OWNER_COMPOSE', 'OWNER_PLAY')}
    env.update(CASE='healthy', CONFIG=json.dumps(dict(QUIET, owner_rounds=1, shot_cands=1, fable=True)), PLUG=str(HERE / '_port_pm2_plug.py'),
               PORT_PM2_MODE=MODE, PORT_PM2_PLUG=str(HERE / '_owner_compose_plug.py'))
    p = subprocess.run([sys.executable, '-Bu', str(HERE / '_scene.py'), str(tree), str(run)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, timeout=600)
    log = p.stdout + ((run / 'sched.log').read_text() if (run / 'sched.log').exists() else '')
    said = [x for x in p.stdout.split('\n') if x.startswith('PORT_PM2_BOUND ')]      # the plug: how the scene's run came by config and stamp before its scheduler started
    assert len(said) == 1, 'the plug did not bind the scene to a run of %s once:\n%s' % (MODE, p.stdout[-3000:])
    line, out['bound'] = P.bound_said(CASE, [tuple(json.loads(said[0].split(' ', 1)[1]))], MODE)
    print(line, flush=True)
    if MODE == 'claude':                            # see the top: not made, and said; what is held is where and why the stand-in scene stops
        assert p.returncode == 2 and 'no valid ballot' in log and 'WAITING at stage 3-look' in log, 'the stand-in scene of the mode claude did not stop at its first vote: rc %s\n%s' % (p.returncode, p.stdout[-3000:])
        assert 'changed owner record' not in log and 'changed cut record' not in log and not (run / 'stage' / '4-owner.json').exists()
        assert json.loads((run / 'stamp.json').read_text()) == STAMP
        out['not_made'] = ('the stand-in sessions of a scene leave no record that the pictures reached a Claude judge, so no ballot of a Claude seat counts '
                           'and the scene stops at its first vote, 3-look, with no valid ballot')
        print('%s: NOT MADE: %s' % (CASE, out['not_made']), flush=True)
        print('OUT ' + json.dumps(out))
        sys.exit(0)
    assert p.returncode == 0 and (run / 'stop.flag').exists(), 'the one-model scene with the owner stage did not end: rc %s\n%s' % (p.returncode, p.stdout[-3000:])
    assert 'changed owner record' not in log and 'changed election' not in log
    rj = lambda q: json.loads(q.read_text())
    assert rj(run / 'stamp.json') == STAMP
    own, shots = rj(run / 'stage' / '4-owner.json'), rj(run / 'stage' / '4-shots.json')
    assert held(own, fileio.fingerprint) and own['trials'], sorted(own)
    P.marked(own.get('judged_by'), MODE)
    P.marked(shots.get('judged_by'), MODE)
    rows = shots['shots']
    assert rows and all(r['receipt'] == fileio.fingerprint({k: v for k, v in r.items() if k != 'receipt'}) for r in rows.values()), sorted(rows)
    tasks = [rj(q) for q in sorted((run / 'tasks').glob('*.json'))]
    other = 'claude' if MODE == 'codex' else 'codex'
    kinds = sorted({str(t.get('kind')) for t in tasks})
    assert out['stood'] or other not in kinds, 'a scene stamped %s started a session of the other tool: %s' % (MODE, kinds)      # (the stand-in seam seats what asks lib.seat: the kinds are held where the tree has its own)
    stages = {q.name[:-5]: rj(q) for q in sorted((run / 'stage').glob('*.json'))}
    for name, rec in stages.items():
        P.marked(rec.get('judged_by'), MODE)
    out.update(tasks=len(tasks), elections=len(rows), stages=sorted(stages))
    print('%s: the scene with the owner stage ended (%d tasks, kinds %s); 4-owner says judged_by under its receipt; %d elections hold theirs; '
          '%d stage records say judged_by' % (CASE, len(tasks), ', '.join(kinds), len(rows), len(stages)), flush=True)

print('OUT ' + json.dumps(out))
