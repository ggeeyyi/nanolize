# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""What a run of both models does at the places that go by model family, as plain values: the print that the test
port_pm2_reference.py holds a tree to.

It uses nothing that the reference tree (v0.1.0) does not have, so the same file runs under the reference and
under a later tree. tests/data/port_pm2_reference.json is what it printed under v0.1.0, on a compute node, and
the job that tests a commit of this part prints it again under a fresh clone of v0.1.0 and compares the two
byte for byte: the expected values are the reference's own output, and no number in them was typed.

The places (the design's table of the places that go by family), each in four runs without a stamp: both
families; the older key `no_codex` (every seat a Claude session: ONE family, the reference's reading, which no
new mode may change); `fable`: false; and the two together:

    seat        lib.seat for the two seat names
    sat         pilots.families, pilots.sat
    outcome     pilots.outcome for every count of failing judges in the two groups of three
    looks       whole close looks by fakes: the seats asked, the rows of the judges, the record, the text for the fix
    closure     the rule before the fix, the review of the fix, the text of one more round, the ledger
    silent      sched.silent and the line of sched.tell_silent for seats that gave no answer, by pattern
    election    sched.elect with every seat answering, and with the seats named `claude` silent
    versions    versions.judges, and versions.ask: the seats asked, their rows, the controls
    photo       photofloor.calibrate: the groups asked, the seats; the record Floor.start keeps when it fails
    profiles    profiles.scene_off, checks_off, preflight, lines for a scene and for a revision with the gate

and three more, in the same four runs:

    rows        every row of a record that names the seat of a judge (`model`, `family`), as the program makes it:
                through the program's own function where that is cheap (a finding with its seats in the ledger,
                owner_review.findings and point), else the program's own statement that makes the row, run with
                sample values (statement()). The same for each of the two seat names
    calls       how many calls each place above makes to the file system below the test's folder, by kind (look,
                read, open, list, change), counted at the level the programs call it (Calls). Calls that name a
                stamp.json are not in the print: the reference never names that file. They are printed apart
                (a line LOOKS) for the test of a later tree. Three places are stages: `stage` (lib.stage with a
                plain function), and the two stages whose function takes a receipt of its record, each run as
                lib.stage runs it with the program's own lines at the receipt (the statement that takes it and
                what a later tree puts right before it): `cut` (3-cut, drivers/film.py) and `owner` (4-owner,
                checks/owner_stage.py). The place `owner` runs before those lines the program's own statement
                that reads the start of its stage (Owner.stage: lib.read_stamp of RUN/stage/.4-owner.start).
                Nothing else of the two stages' functions is run
    starts      the calls of those three places that name the file of a stage's start (RUN/stage/.NAME.start),
                by the name of the call; a rename or a replace is listed by its target too. lib.stage asks once
                whether the file is there and writes it (a temp file, then a replace onto it); the owner stage
                reads its own once. A later tree that read that file once more in a run of both models, at the
                cut or at the owner stage, would show a call more
    report      report.py of the tree, started as an operator starts it, on the run of the closure place (the
                pilots' record, the closed ledger with what was left) with a stage record, the launch's waiver
                and a delivery record added by the programs: its exit code, every line it printed, and
                report.json. The report of a run of both models with no stamp

A value that could differ from run to run (a time, the test's own folder) is taken out or named ROOT. A record
that is long is kept as its digest beside the facts that decide.

    python3 _port_pm2_ref.py TREE                  every case, one line `REF {json}`
    python3 _port_pm2_ref.py TREE CASE [SAID]      one case, one line `OUT {json}`. SAID (`both` or `none`): the maker
                                                   of the run says that mode first (profiles.models of a later
                                                   tree: said so, the print must be what it is when nothing is said)
    python3 _port_pm2_ref.py TREE configs FILE...  what the launch says for recorded configs (FILE: a run's
                                                   config.json; its sched.json beside it names the script), one
                                                   line per file; needs a site file in reach, and no sandbox

No session, no Blender."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

CASES = dict(both=dict(fable=True), no_codex=dict(fable=True, no_codex=True),
             one_group=dict(fable=False), no_codex_one_group=dict(fable=False, no_codex=True))
PLACES = ('seat', 'sat', 'outcome', 'looks', 'closure', 'silent', 'election', 'versions', 'photo', 'profiles')
MORE = ('rows', 'calls', 'report', 'starts')        # printed with them; they are not places that go by family
TIMES = ('at', '_start', '_end', 'closed', 'ended', 'time', 'asked_at', 'since', 'until', 'start', 'end')
F, P = ('fail', ['thumb', 'grip']), ('pass', [])
quiet = lambda *a, **kw: None


def plain(obj, names):
    """obj without its times and with the folders of this process named: what two runs of the same tree agree on."""
    if isinstance(obj, dict):
        return {str(k): plain(v, names) for k, v in obj.items() if k not in TIMES}
    if isinstance(obj, (list, tuple)):
        return [plain(v, names) for v in obj]
    if isinstance(obj, Path):
        obj = str(obj)
    if isinstance(obj, str):
        for path, name in names:
            obj = obj.replace(path, name)
    return obj


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()[:16]


def safe(fn):
    """What fn gives, or how it refuses: a refusal is a value of the print too."""
    try:
        return fn()
    except Exception as e:                          # noqa: BLE001  (whatever it is, both trees must refuse alike)
        return 'REFUSED %s: %s' % (type(e).__name__, str(e)[:1500])


def all_cases(test, tree, said=None, limit=800, looks=None):
    """Each case in a process of its own (a run has one config): {case: its print}. said: see the top. looks: a dict
    that gets {case: the calls that named a stamp.json} (they are not in the print)."""
    out = {}
    for c in CASES:
        p = subprocess.run([sys.executable, str(test), str(tree), c] + ([said] if said else []), capture_output=True, text=True, timeout=limit)
        mine = [x for x in p.stdout.split('\n') if x.startswith('OUT ')]
        assert p.returncode == 0 and len(mine) == 1, 'the case %s failed (rc %s):\n%s\n%s' % (c, p.returncode, p.stdout[-3000:], p.stderr[-4000:])
        out[c] = json.loads(mine[0][4:])
        if looks is not None:
            looks[c] = [json.loads(x[6:]) for x in p.stdout.split('\n') if x.startswith('LOOKS ')][0]
    return out


# ---------------------------------------------------------------- calls to the file system, counted
class Calls:
    """Counts the calls a place makes to the file system below one folder, by kind, at the level the programs call
    it: a method of a Path, a function of os, os.path or shutil, open. A call made inside a counted call is not
    counted, so the number does not depend on how a Python builds one call from another. `place` is set by the
    caller as it goes; `by` is {place: {kind: calls}}. A path whose last name is stamp.json is counted apart, in
    `stamps` ([call, folder]): the reference never names that file, and a later tree looks at it once per folder.
    A path whose last name is the file of a stage's start (`.NAME.start`) is counted in `by` as every other and
    also in `starts`: {that name: {the call's name: calls}}. A rename, a replace or a move names two files: `by`
    counts it once, by the first; `starts` lists it also when its TARGET is the file of a stage's start (a file
    written as a temp file and put in place is named by nothing else)."""
    PATH = dict(look='exists is_file is_dir is_symlink stat lstat samefile', read='read_text read_bytes', open='open', list='iterdir glob rglob',
                change='write_text write_bytes mkdir unlink rename replace touch rmdir symlink_to')
    OS = dict(look='stat lstat access readlink', open='open', list='listdir scandir walk', change='mkdir makedirs rename replace unlink remove rmdir utime symlink link')
    OSPATH = dict(look='exists lexists isfile isdir islink getsize getmtime')
    SHUTIL = dict(change='copyfile copy copy2 copytree rmtree move')

    def __init__(self, root):
        import builtins
        import io
        import os
        import shutil
        import threading
        self.roots = tuple(sorted({str(root), os.path.realpath(str(root))}))
        self.place, self.by, self.stamps, self.local = 'start', {}, [], threading.local()
        self.starts = {}
        for owner, table in ((Path, self.PATH), (os, self.OS), (os.path, self.OSPATH), (shutil, self.SHUTIL)):
            for kind, names in table.items():
                for name in names.split():
                    if hasattr(owner, name):
                        setattr(owner, name, self.wrap(getattr(owner, name), kind, name))
        builtins.open = io.open = self.wrap(builtins.open, 'open', 'open')

    def wrap(self, real, kind, name):
        import os

        def call(*a, **k):
            depth = getattr(self.local, 'depth', 0)
            if depth == 0 and a:
                try:
                    q = os.fspath(a[0])
                except TypeError:
                    q = None
                if isinstance(q, bytes):
                    q = q.decode(errors='replace')
                if isinstance(q, str):
                    q = q if q.startswith('/') else os.path.join(os.getcwd(), q)
                    if q.startswith(self.roots):
                        if q.rstrip('/').rsplit('/', 1)[-1] == 'stamp.json':
                            self.stamps.append([name, q.rstrip('/').rsplit('/', 1)[0]])
                        else:
                            row = self.by.setdefault(self.place, {})
                            row[kind] = row.get(kind, 0) + 1
                            last = q.rstrip('/').rsplit('/', 1)[-1]
                            if last.startswith('.') and last.endswith('.start'):
                                row = self.starts.setdefault(last, {})
                                row[name] = row.get(name, 0) + 1
            if depth == 0 and name in ('rename', 'replace', 'move') and (len(a) > 1 or k):
                self.target(a[1] if len(a) > 1 else k.get('dst', k.get('target')), name)
            self.local.depth = depth + 1
            try:
                return real(*a, **k)
            finally:
                self.local.depth = depth
        call.__name__ = getattr(real, '__name__', name)
        return call

    def target(self, arg, name):
        """The target of a rename, a replace or a move: listed in `starts` when it is the file of a stage's start."""
        import os
        try:
            q = os.fspath(arg)
        except TypeError:
            return
        if isinstance(q, bytes):
            q = q.decode(errors='replace')
        q = q if q.startswith('/') else os.path.join(os.getcwd(), q)
        last = q.rstrip('/').rsplit('/', 1)[-1]
        if q.startswith(self.roots) and last.startswith('.') and last.endswith('.start'):
            row = self.starts.setdefault(last, {})
            row[name] = row.get(name, 0) + 1


def statement(path, anchor, ns, before=False):
    """Run one statement of a program as the program has it, with the values of ns: the statement whose first line
    holds `anchor` (once in the file), with the statements right after it in its block that speak of `onemodel.`
    (the lines a later tree puts after the line that makes a row), and with before=True also those right before
    it. The function around the statement is not run: ns gives every name the statement reads. Returns ns."""
    import ast
    src = Path(path).read_text()
    lines = src.split('\n')
    hits = [i + 1 for i, x in enumerate(lines) if anchor in x]
    assert len(hits) == 1, '%s: %d lines hold %r' % (path, len(hits), anchor)
    text = lambda st: '\n'.join(lines[st.lineno - 1:st.end_lineno])
    for node in ast.walk(ast.parse(src)):
        for field in ('body', 'orelse', 'finalbody'):
            body = getattr(node, field, None)
            for i, st in enumerate(body if isinstance(body, list) else []):
                if isinstance(st, ast.stmt) and st.lineno == hits[0]:
                    lo = hi = i
                    while before and lo > 0 and 'onemodel.' in text(body[lo - 1]):
                        lo -= 1
                    while hi + 1 < len(body) and isinstance(body[hi + 1], ast.Expr) and 'onemodel.' in text(body[hi + 1]):
                        hi += 1
                    if 'onemodel' in sys.modules:
                        ns.setdefault('onemodel', sys.modules['onemodel'])
                    exec(compile(ast.Module(body=body[lo:hi + 1], type_ignores=[]), str(path), 'exec'), ns)
                    return ns
    raise AssertionError('%s: no statement starts at line %d' % (path, hits[0]))


def rows(fx, lib, names, extra, made=None):
    """Every row of a record that names the seat of a judge, as the programs of the tree make it, for each of the
    two seat names: {place: rows}. See the top (`rows`). made: called with the folder of the run the rows are made
    in, before any row (a test of a later tree writes the run's stamp there)."""
    import time
    import types
    import c2vtree
    import closure
    import owner_review
    tree, root = fx.tree, fx.root
    find = lambda name: c2vtree.find(name, tree)
    out = {}
    run = bind(lib, root / 'rows', dict(res=[256, 144], frames=9, view_s=1, **extra))
    if made:
        made(run)
    here = names + [(str(run), 'RUN')]
    seats = lambda m: [dict(name='ck_S1a', model=m)]
    # ---- through the programs' own functions
    out['closure.add'] = [safe(lambda: closure.add(run, 'election', 'S1', 'k_' + m, 'a finding of the seat', version='S1a', seats=seats(m)).get('seats')) for m in ('codex', 'claude')]
    ns = dict(RUN=run, QUESTIONS=['sharp'], preferred=lambda r, win: [dict(judge='pj_f2_0', view='f2', model='claude', answer=dict(reason='the other is sharper'))],
              view_file=lambda d, view, frames: Path(d) / 'check' / ('%s.png' % view))
    cand = dict(name='S1a', rules_failed=['the horizon is level'], checklist=dict(issues=[dict(issue='a seam', fix='weld it')], sharp='no'),
                checklist_claude=dict(photo_or_render='render', why='flat light'))
    lock = dict(name='S1a', frames=9, dir=str(root / 'rows_lock'))

    def found():
        got = []
        for key, text, fields in owner_review.findings(ns, dict(candidates=[cand]), lock):
            it = closure.add(run, 'election', 'S2', key, text, version=lock['name'], **fields)
            got.append([key, sorted(fields), it.get('seats')])
        return got
    out['owner_review.findings'] = safe(found)
    out['the ledger'] = safe(lambda: [[it['id'], it.get('seats')] for it in json.loads((run / 'findings.json').read_text())['items']])
    item = lambda m: dict(id='election:S1:k_' + m, shot='S1', text='a finding', source='election')
    out['owner_review.point'] = [safe(lambda: owner_review.point(run, item(m), 1, lock, {'BOX'}, ('ownerroute_S1', 'p', [], 'owner_schema.json', m), None)) for m in ('codex', 'claude')]
    # ---- the programs' own statements, with sample values
    folder = root / 'rows_sound'
    (folder / 'seats').mkdir(parents=True)
    import fileio

    def sound_file(m):
        g = statement(find('soundlane.py'), "if not (self.home() / 'seats' / (name + '.json')).exists():",
                      dict(self=types.SimpleNamespace(home=lambda: folder), name='snd_' + m, write=fileio.write_json_line, order=['a', 'b'], model=m,
                           pics=[(Path('a.png'), 'TAKE1.png')]), before=True)
        return json.loads((folder / 'seats' / (g['name'] + '.json')).read_text())
    places = (
        ('animatic.start readers', 'animatic.py', "state['readers'].append(dict(name=name, model=model))",
         lambda m: dict(state=dict(readers=[]), name='plan_read_%s_k' % m, model=m), lambda g: g['state']['readers'], False),
        ('owner_views votes', 'owner_views.py', "row['votes'].append(dict(seat=seat['name'], model=seat['model'], name=sent[witness]))",
         lambda m: dict(row=dict(votes=[]), seat=dict(name='ck_S1a', model=m), sent=dict(w='ownercheck1_1_0'), witness='w'), lambda g: g['row']['votes'], False),
        ('pilots card pairs', 'pilots.py', "d['card'][name or sid] = dict(shot=sid, text=text, notes=notes, status='asked',",
         lambda m: dict(d=dict(card={}), name=None, sid='S1', text='t', notes=[], out=[('card_S1_0_bind', 0, 0, 0, m, False, 'f2')], run=run), lambda g: g['d']['card']['S1']['pairs'], False),
        ('pilots close look judges', 'pilots.py', "e['judges'].append(dict(name=name, family=model))",
         lambda m: dict(e=dict(judges=[]), name='close_S1a_t0_%s0' % m, model=m, run=run), lambda g: g['e']['judges'], False),
        ('closure finish judges', 'closure.py', "e['judges'].append(dict(name=name, family=model, side=side))",
         lambda m: dict(e=dict(judges=[]), name='fin_S1a_t0_%s0' % m, model=m, side='after', run=run), lambda g: g['e']['judges'], False),
        ('owner_review.collect seats', 'owner_review.py', "it['seats'] = [dict(name=j['name'], model=j['family']) for j in e.get('judges', [])]",
         lambda m: dict(it={}, e=dict(judges=[dict(name='close_S1a_t0_%s0' % m, family=m)])), lambda g: g['it']['seats'], False),
        ('sched cameras reasons', 'sched.py', "res['shots'][sid] = dict(candidates=names, winner=win, standings=st,",
         lambda m: dict(res=dict(shots={}), sid='S1', names=['c1', 'c2'], win='c1', st={}, mine=dict(S1=[('cj_0', 0, 0, 0, m, False, 'c1', 'c2')]), got={}, spared={}),
         lambda g: g['res']['shots']['S1']['reasons'], False),
        ('sched lighting items', 'sched.py', "res['items'].append(dict(judge=nm, model=model, shot=sid, flip=flip, answer=ans))",
         lambda m: dict(res=dict(items=[]), nm='lj_0', model=m, sid='S1', flip=False, ans={}), lambda g: g['res']['items'], False),
        ('sched layers reasons', 'sched.py', "res[kind] = dict(candidates=names[1:], sessions=info, votes=table, winner=best,",
         lambda m: dict(res={}, kind='surface', names=['none', 'sf1'], info={}, table={}, best=None, mine=[('sj_0', 0, 0, 0, m, True, 'none', 'sf1')], got={}),
         lambda g: g['res']['surface']['reasons'], False),
        ('sched hero items', 'sched.py', "res['hero'].update(winner=win, outcome='vote',",
         lambda m: dict(res=dict(hero={}), win='a', vr=[1, 0, 0], vf=[1, 0, 0], items=[(dict(more_real='L'), False, m)], ca=[1], cb=[1]), lambda g: g['res']['hero']['items'], False),
        ('sched election rows', 'sched.py', "for nm, _, _, _, model, flip, key in mj:",
         lambda m: dict(mj=[('mj_0', 0, 0, 0, m, False, 'strip')], got={}, mv=[], rows=[dict(judge='pj_0', model=m, view='f2', kind='still', flip=True, a='S1a', b='S1b', answer={})],
                        a=dict(name='S1a'), b=dict(name='S1b')), lambda g: g['rows'], False),
        ('film cuts', 'film.py', "res['cuts'] = [dict(cut=x[5], before=x[6], after=x[7], model=x[4], answer=got.get(x[0])) for x in ask]",
         lambda m: dict(res={}, ask=[('cut_0', 0, 0, 0, m, 1, 'A', 'B')], got={}), lambda g: g['res']['cuts'], False),
        ('revfilm made-later rows', 'revfilm.py', "rows.append(dict(name=nm, kind=kind, clips=[trio[j]['clip'] for j in order], model=model, revised=truth))",
         lambda m: dict(rows=[], nm='ml_0', kind='k', trio=[dict(clip='c0')], order=[0], model=m, truth=0), lambda g: g['rows'], False),
        ('revfilm recut rows', 'revfilm.py', "rows.append(dict(name=nm, model=model, left=left))",
         lambda m: dict(rows=[], nm='rc_0', model=m, left='old'), lambda g: g['rows'], False),
        ('lanerun need row', 'lanerun.py', "new[sid] = dict(name=name, model=model, untold=items[:8], picture=str(pic))",
         lambda m: dict(new={}, sid='S1', name='need_S1', model=m, items=['a line of the plan'], pic=Path('F.png')), lambda g: g['new']['S1'], False),
        ('soundlane seats', 'soundlane.py', "seat = seats[name] = dict(order=order, model=model, state=None)",
         lambda m: dict(seats={}, name='snd_0', order=['a', 'b'], model=m), lambda g: g['seats']['snd_0'], False),
        ('frametiles tile', 'frametiles.py', "tile = dict(name=name, box=box, model=model)",
         lambda m: dict(name='tile_S1a_0', box=[0, 0, 8, 8], model=lib.seat(m)), lambda g: g['tile'], False),
        ('realcheck index batches', 'realcheck.py', "plan['batches'].append(dict(name='zr_ix_%02d' % (b // BATCH), model=fam[(b // BATCH) % len(fam)], schema='realindex_schema.json',",
         lambda m: dict(plan=dict(batches=[]), b=0, BATCH=8, fam=[m], index_text=lambda n: 'sort these', part=[dict(thumb='t.jpg', name='p.jpg')],
                        self=types.SimpleNamespace(root=Path('REAL'))), lambda g: g['plan']['batches'], False),
        ('realcheck sort', 'realcheck.py', "sort = dict(name='zr_%s_s' % plan['key'], model=fam[plan['seed'] % len(fam)], schema='realindex_schema.json',",
         lambda m: dict(plan=dict(key='k', seed=0), fam=[m], index_text=lambda n, v: 'sort these', pics=[], vocabulary=[]), lambda g: g['sort'], False),
        ('realcheck tasks', 'realcheck.py', "got = dict(groups=groups, tasks=tasks, drawn=time.time())",
         lambda m: dict(groups=[], time=time, tasks=[dict(name='zr_k_%s10' % k[0], kind=k, crop='c1', model=m, schema='lineup_schema.json', prompt='which?', pictures=[])
                                                      for k in ('lineup', 'tells', 'control')]), lambda g: g['got']['tasks'], True),
        ('hero items', 'hero.py', "res['items'].append(dict(judge=nm, model=model, flip=flip, info=info, answer=ans))",
         lambda m: dict(res=dict(items=[]), nm='ph_0', model=m, flip=False, info=['photo', 'x'], ans={}), lambda g: g['res']['items'], False),
        ('dnexp reasons', 'dnexp.py', "rec['reasons'] = [dict(picture=x[8], model=x[4], flip=x[5], answer=got.get(x[0])) for x in items]",
         lambda m: dict(rec={}, items=[('d_0', 0, 0, 0, m, False, 0, 0, 'p1')], got={}), lambda g: g['rec']['reasons'], False),
        ('compare items', 'compare.py', "items = [dict(judge=x[0], model=x[4], flip=x[5], info=list(x[6]), answer=got.get(x[0]) or {}) for x in ask]",
         lambda m: dict(ask=[('p_0', 0, 0, 0, m, False, ('photo', 'a'))], got={}), lambda g: g['items'], False),
        ('identical answer', 'lib.py', "C.SAME[name] = dict(same, model=model)",
         lambda m: dict(C=types.SimpleNamespace(SAME={}), name='pj_0', same=dict(identical=True, better='tie'), model=lib.seat(m)), lambda g: g['C'].SAME['pj_0'], False),
        ('controls.jsonl line', 'lib.py', "line = dict(control=k, seat=c['seat'], model=c['model'], shows=c['shows'], t=time.time(),",
         lambda m: dict(k='pj_0k', c=dict(seat='pj_0', model=lib.seat(m), shows='L.png'), time=time, a=None, seat=None), lambda g: {k: v for k, v in g['line'].items() if k != 't'}, False),
    )
    for name, prog, anchor, make, pick, before in places:
        out[name] = [safe(lambda: pick(statement(find(prog), anchor, make(m), before))) for m in ('codex', 'claude')]
    out['soundlane seat file'] = [safe(lambda: sound_file(m)) for m in ('codex', 'claude')]
    return plain(out, here)


def tail(path, anchor, ns):
    """The `return` of a program's function whose line holds `anchor` (once in the file), with the lines right
    before it that speak of `onemodel.` (what a later tree puts before the line that takes a receipt), as a
    function that reads its names from ns."""
    import textwrap
    lines = Path(path).read_text().split('\n')
    hits = [i for i, x in enumerate(lines) if anchor in x]
    assert len(hits) == 1, '%s: %d lines hold %r' % (path, len(hits), anchor)
    lo = hits[0]
    while 'onemodel.' in lines[lo - 1]:
        lo -= 1
    if 'onemodel' in sys.modules:
        ns.setdefault('onemodel', sys.modules['onemodel'])
    exec('def _tail():\n' + textwrap.indent(textwrap.dedent('\n'.join(lines[lo:hits[0] + 1])), '    '), ns)
    return ns['_tail']


# ---------------------------------------------------------------- a close look by fakes (the shape of plan_pilots.py)
def bind(lib, run, cfg=None):
    """This process works on `run` from here on (what a scheduler is for its run). cfg: written as its config."""
    run = Path(run)
    for d in ('q/done', 's', 'tasks', 'stage'):
        (run / d).mkdir(parents=True, exist_ok=True)
    if cfg is not None:
        lib.write_json(run / 'config.json', cfg)
    lib.C.RUN, lib.C.S, lib.C.Q, lib.C.CFG = run, run / 's', run / 'q', None
    return run


def lock(tmp, name):
    import draw
    out = Path(tmp) / 's' / ('lock_' + name) / 'work' / 'out'
    (out / 'check').mkdir(parents=True)
    cv = draw.Canvas(640, 360, (40, 40, 40))
    cv.rect(320, 180, 480, 270, (200, 150, 120))
    for f in (1, 24, 48):
        cv.save(str(out / 'check' / ('proof_f%03d.png' % f)))
    cv.save(str(out / 'check' / 'strip.png'))
    (out / 'check' / 'check.json').write_text(json.dumps(dict(visible=dict(by_package={}))))
    return out


def look(lib, tmp, name, verdicts, cfg=None, made=None):
    """One shot with one tagged element, judged by fakes, in a run of its own that this process is bound to.
    verdicts: {judge suffix (codex0 ... claude2): (accept, failed item ids)}. made: called with the run's folder
    before the look (a test of a later tree writes the run's stamp there). Returns (run, seats asked, the text
    for the fix, the pilots' record, the look's state, the lock folder)."""
    import pilots
    cfg = dict(dict(fable=True, pilot_probe=False, pilot_close_wait_min=0), **(cfg or {}))
    r, out = bind(lib, Path(tmp) / name, cfg), lock(tmp, name + '_S1')
    if made:
        made(r)
    seen = []
    one = dict(id='S1', frames=48, targets=[dict(box=[.5, .5, .75, .75], risk='hand', what='the left hand', says='a hand on the glass')])

    def answer(nm):
        v = verdicts.get(nm.rsplit('_', 1)[-1])
        ids = [i['id'] for i in pilots.cards()['hand']['items']]
        return v and dict(accept=v[0], reason='thumb joins through a slit' if v[0] == 'fail' else 'none',
                          checks=[dict(id=i, verdict='fail' if i in v[1] else 'pass', note='thumb: a slit' if i in v[1] else 'none') for i in ids])

    def no_sleep(s):
        raise AssertionError('waited')

    text = pilots.close_look(r, [(one, out)], [], cfg, task=lambda *a, **kw: None, log=quiet, sleep=no_sleep,
                             ask=lambda nm, prompt, pics, schema, minutes=6, model='codex': seen.append((nm, model)),
                             answer=answer, finished=lambda nm: True)
    state = json.loads(pilots.state_file(r, 'S1', name + '_S1').read_text())
    return r, seen, text.get('S1', ''), json.loads((r / 'pilots.json').read_text()), state, out


# ---------------------------------------------------------------- the print of one case
def case(name, said=None):
    from unittest.mock import patch
    import fixture as fx
    lib, root, run, tree = fx.lib, fx.root, fx.run, fx.tree
    sys.path.insert(0, str(tree / 'kit' / 'animatic'))
    import closure
    import photofloor
    import pilots
    import profiles
    import versions
    if said:                                        # (a later tree: the maker of a run says the mode of a run of both models, or none)
        profiles.models(dict(both='both', none=None)[said])
    extra = CASES[name]
    cfg = dict(res=[256, 144], frames=9, view_s=1, **extra)
    fx.write(run / 'config.json', cfg)
    lib.C.CFG = None
    names = [(str(root), 'ROOT'), (str(tree), 'TREE')]
    out = {}
    calls = Calls(root)                             # every call below this line is counted, by the place it is made at

    calls.place = 'sat'
    out['seat'] = [lib.seat('codex'), lib.seat('claude')]
    fams = pilots.families(cfg)
    out['sat'] = dict(families=fams, sat=pilots.sat(cfg))

    # ------------------------------------------------------------ pilots.outcome, every count
    calls.place = 'outcome'
    ids = [i['id'] for i in pilots.cards()['other']['items']]
    ans = lambda item=None: dict(accept='fail' if item else 'pass', reason='the thumb is fused with the clay' if item else 'none',
                                 checks=[dict(id=i, verdict='fail' if i == item else 'pass', note='the thumb' if i == item else 'none') for i in ids])
    e = dict(k='t0', kind='other', named='hand', what='the hands of the potter', source='tag',
             judges=[dict(name='c_%s%d' % (f, j), family=f) for f in fams for j in range(3)])
    counts = {}
    for same in (True, False):
        for nc in range(4):
            for nl in range(4 if len(fams) == 2 else 1):
                got, n = {}, 0
                for f, k in zip(fams, (nc, nl)):
                    for j in range(3):
                        got['c_%s%d' % (f, j)] = ans((ids[1] if same else ids[n]) if j < k else None)
                        n += j < k
                r = plain(pilots.outcome(e, got, fams, pilots.sat(cfg)), names)
                counts['%s %d %d' % ('same' if same else 'apart', nc, nl)] = dict(
                    level=r['level'], one_family=r.get('one_family'), keys=sorted(r), record=digest(r),
                    votes={f: [v['asked'], v['answered'], v['fail'], v['majority_fail'], sorted(v)] for f, v in r['votes'].items()})
    void = dict(accept='pass', reason='none', checks=[dict(id=i, verdict='cannot tell', note='too dark') for i in ids])
    r = plain(pilots.outcome(e, {j['name']: void for j in e['judges']}, fams, pilots.sat(cfg)), names)
    counts['nobody could tell'] = dict(level=r['level'], status=r['status'], keys=sorted(r), record=digest(r))
    out['outcome'] = counts

    # ------------------------------------------------------------ whole close looks by fakes, and what closure reads
    calls.place = 'looks'
    verdicts = dict(reject=dict(codex0=F, codex1=F, codex2=P, claude0=F, claude1=F, claude2=F),
                    onegroup=dict(codex0=P, codex1=P, codex2=P, claude0=F, claude1=F, claude2=P),
                    other=dict(codex0=F, codex1=F, codex2=F, claude0=P, claude1=P, claude2=P),
                    fine=dict(codex0=P, codex1=P, codex2=('fail', ['grip']), claude0=P, claude1=P, claude2=P))
    out['looks'], kept = {}, {}
    for key, v in verdicts.items():
        r, seen, text, d, state, lock_out = look(lib, root, key, v, extra)
        here = names + [(str(r), 'RUN')]
        rec = plain(d['close']['S1']['t0'], here)
        out['looks'][key] = dict(level=rec['level'], one_family=rec.get('one_family'), keys=sorted(rec), record=digest(rec), asked=[m for _, m in seen],
                                 judges=plain([j for el in state['elements'] for j in el['judges']], here), text=plain(text, here),
                                 must_address=plain(pilots.must_address(r, 'S1'), here), pilots=sorted(d), pilots_record=digest(plain(d, here)))
        kept[key] = (r, text, lock_out)
    calls.place = 'closure'
    r, text, lock_out = kept['reject']
    here = names + [(str(r), 'RUN')]
    lib.C.RUN, lib.C.S, lib.C.Q, lib.C.CFG = r, r / 's', r / 'q', None
    closure.follow(r, 'S1', 'reject_S1')
    closure.rules(r, 'S1', 'pre')
    items = [[it['id'], it['state'], it.get('by'), it.get('why'), it.get('level')] for it in closure.items(r, 'S1')]
    ccfg = dict(lib.read_json(r / 'config.json'), closure='act')
    with closure.ledger(r) as d:
        for x in d['items']:
            x['window'] = [1, 2]
    hook = closure.Closure(dict(CFG=ccfg, RUN=r, log=quiet))
    moved = safe(lambda: hook.look('S1', text, True))
    again = safe(lambda: hook.round_text('S1', dict(dir=str(lock_out), version='S1fix', fixed=True), 2))
    still = 'the judges of every family still reject it in the delivered version S1fix; one round'
    left = safe(lambda: [closure.settle(r, it[0], 'left', 'closure', still)['why'] for it in items[:1]])
    ended = closure._close(r, ccfg, lambda it: 'the scene ended')
    raw = json.loads((r / 'findings.json').read_text())
    out['closure'] = plain(dict(items=items, moved=moved, again=again, left=left, summary_kept=ended, ledger=sorted(raw), scene=sorted(raw.get('scene') or {}),
                                ledger_record=digest(plain(raw, here)), report=closure._report(r), lines=closure.report_lines(closure._report(r))), here)

    # ------------------------------------------------------------ a pooled contest, seats that gave no answer
    calls.place = 'election'
    bind(lib, run)
    s = fx.module()
    heard = []
    s.log = lambda *a: heard.append(' '.join(str(x) for x in a))
    views = [k for k, _ in s.VIEWS][:3]
    a, b = dict(name='S1a', check=dict(rules_failed=[])), dict(name='S1b', check=dict(rules_failed=[]))
    seats = lambda tag, keys: [('%s_%s_%d' % (tag, k, j), 'which?', [], 'pair_schema.json', m, j % 2 == 1, k)
                               for k in keys for j, m in enumerate(['codex', 'codex', 'claude'])]
    pj, mj = seats('pj', views), seats('mj', ['strip'])
    side = {False: 'R', True: 'L'}
    full = lambda x: dict(better_frame=side[x[5]], more_things=side[x[5]], finer_detail=side[x[5]], better=side[x[5]], reason='the seats have dust')
    patterns = dict(nobody_silent=lambda x: False, claude_silent=lambda x: x[4] == 'claude', codex_silent=lambda x: x[4] == 'codex',
                    one_view_silent=lambda x: x[6] == views[0], claude_of_one_view=lambda x: x[4] == 'claude' and x[6] == views[0],
                    all_silent=lambda x: True)
    out['silent'], out['election'] = {}, {}
    for key, gone in patterns.items():
        got = {x[0]: None if gone(x) else full(x) for x in pj + mj}
        q = s.silent(got, pj + mj)
        del heard[:]
        s.tell_silent('the election of shot S1', q)
        out['silent'][key] = dict(record=q, line=list(heard))
        if key in ('nobody_silent', 'claude_silent'):
            del heard[:]
            res = safe(lambda: s.elect([a, b], [(0, 1, pj, mj)], got))
            if isinstance(res, str):
                out['election'][key] = res
            else:
                win, rec, _ = res
                rec = plain(rec, names)
                out['election'][key] = dict(winner=win['name'], votes=rec.get('votes'), silent=rec.get('silent'), keys=sorted(rec), record=digest(rec),
                                            rows=sorted({json.dumps(sorted(x)) for x in rec['items']}), heard=list(heard))

    # ------------------------------------------------------------ independent versions
    calls.place = 'versions'
    asked = []
    ns = dict(jprompt=lambda nm, **kw: 'which version is the better one?', CFG=dict(judge_min=6, **extra))
    pkg = dict(strip=None, title='the door', target={}, shot='S1', frame=3)
    pa, pb = root / 'a.png', root / 'b.png'
    pa.write_bytes(b'a')
    pb.write_bytes(b'b')
    hj = []
    with patch.object(lib, '_ask', lambda nm, prompt, pictures, schema, minutes, model, **kw: asked.append((nm, model))), \
            patch.object(lib, '_same', lambda *a, **kw: False):
        v = versions.ask(ns, 'P', pkg, dict(a=dict(usable=True, boxes=[1]), b=dict(usable=True, boxes=[1])), {('P', 'a'): [pa], ('P', 'b'): [pb]}, hj)
    out['versions'] = plain(dict(judges=versions.judges(dict(cfg)), asked=asked, seats=[[x[0], x[4]] for x in hj], vote=v), names)

    # ------------------------------------------------------------ the photo controls
    calls.place = 'photo'
    pack, flora = tree / 'tests/data/real/pack/img', tree / 'kit/flora/thumbs'
    examples = [dict(file=str(pack / ('photo_%s.jpg' % n)), truth='photo', source='a photograph') for n in ('forest', 'park', 'forest_slope')]
    examples += [dict(file=str(flora / (n + '.jpg')), truth='render', source='a render') for n in ('oak', 'birch', 'spruce')]
    sheet = root / 'controls.json'
    sheet.write_text(json.dumps(examples))
    fault = dict(kind='structure', element='branch', where='left', evidence='a gap at the fork', outcome='a continuous join')
    yes, no = dict(impression='photo', why='overlapping leaves in shade', faults=[]), dict(impression='render', why='detached branch', faults=[fault])
    sat_on = []
    answer = lambda seats, again: {n: no if examples[int(p[0][0].stem[7:])]['truth'] == 'render' else yes for n, _, p, _, m in seats}
    pcfg = dict(res=[3840, 2160], judge_min=6, **extra)
    with patch.object(lib, 'judge', lambda nm, text, pictures, form, minutes, model, advisory: sat_on.append([nm, model])), patch.object(lib, 'judged', answer), \
            patch.object(lib, 'log', quiet):
        (root / 'floor').mkdir()
        c = safe(lambda: photofloor.calibrate(dict(pcfg, photo_floor=str(sheet)), root / 'floor'))
        fl = photofloor.Floor(root / 'pf', dict(pcfg, photo_floor=str(root / 'none.json')))
        fl.folder.mkdir(parents=True)
        failed = safe(lambda: (fl.start(), json.loads(fl.path.read_text()))[1])
    here = names + [(str(root / 'floor'), 'FLOOR')]
    out['photo'] = plain(dict(groups=sorted(c['families']) if isinstance(c, dict) else c, seats=sat_on, keys=sorted(c) if isinstance(c, dict) else None,
                              families={m: sorted(g) for m, g in c['families'].items()} if isinstance(c, dict) else None,
                              usable={m: g.get('usable') for m, g in c['families'].items()} if isinstance(c, dict) else None,
                              record=digest(plain(c, here)), failed=failed), here)

    # ------------------------------------------------------------ what the launch says
    calls.place = 'profiles'
    rev = dict(adopt=str(root), real_check='notes', closure='act', revise_close='gate')
    said = {}
    for key, base in (('scene', {}), ('revision with the gate', rev), ('revision, gate and no close look', dict(rev, pilot_close_wait_min=0))):
        full_cfg = dict(base, **extra)
        off = safe(lambda: profiles.scene_off(dict(full_cfg)))
        checks = safe(lambda: profiles.checks_off(dict(full_cfg), 'sched.py'))
        waived = dict(full_cfg, accept_off=sorted(checks)) if isinstance(checks, dict) else full_cfg
        record = safe(lambda: profiles.preflight(dict(waived), 'sched.py', 'base'))
        said[key] = dict(scene_off=off, checks_off=checks, base=safe(lambda: profiles.preflight(dict(full_cfg), 'sched.py', 'base')),
                         nothing_waived=safe(lambda: profiles.preflight(dict(full_cfg, accept_off=[]), 'sched.py', 'base')),
                         waived=record, lines=safe(lambda: profiles.lines(record)) if isinstance(record, dict) else None,
                         film=safe(lambda: profiles.checks_off(dict(extra, scene_cfg=dict(full_cfg)), 'film.py')))
    out['profiles'] = plain(said, names)

    # ------------------------------------------------------------ the rows that name a seat; a stage record; the calls of every place
    calls.place = 'rows'
    out['rows'] = rows(fx, lib, names, extra)
    calls.place = 'stage'
    with patch.object(lib, 'guard', quiet):         # (no pinned release and no lease in a test's folder: the stage itself is the program's)
        lib.stage('port_pm2_ref', lambda: dict(votes=dict(a=2, b=1)))
    # the two stages whose function takes a receipt of its record, as lib.stage runs them: the program's own lines at the receipt
    calls.place = 'after'                           # (the two programs are found and loaded outside the count)
    import c2vtree
    import owner_stage
    film_py, owner_py = c2vtree.find('film.py', tree), c2vtree.find('owner_stage.py', tree)

    def cut_fn():
        result = dict(parts=[dict(scene='lastA', frames=1)], files={}, request='r0')
        statement(film_py, "result['receipt'] = lib.fingerprint(result)", dict(result=result, lib=lib), before=True)
        return result
    owner_end = tail(owner_py, 'return dict(out, receipt=receipt(out))',
                     dict(out=dict(shots={}, trials=[], until=1.0, floor='major', rounds=1), receipt=owner_stage.receipt, STAGE=owner_stage.STAGE))

    def owner_fn():
        # the owner stage reads the start of its own stage (Owner.stage), in every run: the program's statement, then its lines at the receipt
        import types
        me = types.SimpleNamespace(path=lib.C.RUN / 'stage' / (owner_stage.STAGE + '.json'))
        read = statement(owner_py, "start = lib.read_stamp(self.path.with_name('.4-owner.start'))", dict(self=me, lib=lib))
        assert isinstance(read['start'], float), read['start']
        return owner_end()
    with patch.object(lib, 'guard', quiet):
        calls.place = 'cut'
        lib.stage('3-cut', cut_fn)
        calls.place = 'owner'
        lib.stage(owner_stage.STAGE, owner_fn)
    calls.place = 'after'
    out['calls'] = {k: dict(sorted(v.items())) for k, v in sorted(calls.by.items()) if k != 'after'}
    out['starts'] = {k: dict(sorted(v.items())) for k, v in sorted(calls.starts.items())}
    out['report'] = report(fx, lib, kept['reject'][0], names)      # (after the count: what is made here is no place of it; a look at a stamp.json would still be listed)
    LOOKS[:] = [[name, plain(folder, names)] for name, folder in calls.stamps]
    assert sorted(out) == sorted(PLACES + MORE), sorted(out)
    return out


def report(fx, lib, r, names):
    """report.py of the tree on the run r, a run of both models as the programs leave it: to what the closure place
    left there the programs add a stage record (its two times set, so that its minutes are the same in every
    print), the waiver of a launch and a delivery record with something the scene goes without. report.py is
    started in a process of its own, as an operator starts it. Returns its exit code, the lines it printed and
    report.json, times taken out and the folders named."""
    from unittest.mock import patch
    import deliver
    bind(lib, r)
    with patch.object(lib, 'guard', quiet), patch.object(lib, 'log', quiet):
        lib.stage('3-look', lambda: dict(votes=dict(a=2, b=1)))
    rec = lib.read_json(r / 'stage' / '3-look.json')
    lib.write_json(r / 'stage' / '3-look.json', dict(rec, _start=1000.0, _end=1060.0))
    lib.write_json(r / 'preflight.json', dict(profile='lean', accept_off=['revise_close'], off=dict(revise_close='the veto needs two judge families')))
    deliver.lack('missing', 'a subtitle', where=r / 'film')
    last = safe(lambda: deliver.last(0, quiet, where=r / 'film', what='film'))
    p = subprocess.run([sys.executable, str(fx.tree / 'report.py'), str(r)], capture_output=True, text=True, timeout=120, cwd=str(fx.root))
    try:
        record = json.loads((r / 'report.json').read_text())
    except (OSError, ValueError) as e:
        record = 'NO RECORD: %s' % e
    return plain(dict(last=last, rc=p.returncode, lines=p.stdout.split('\n'), failed=p.stderr.strip().split('\n')[-1:] if p.returncode else [], record=record),
                 names + [(str(r), 'RUN')])


LOOKS = []                                          # the calls of the last case() that named a stamp.json: [call, folder]


def configs(tree, files):
    """What the launch says for recorded configs: one line per file, the same under every tree that reads them alike."""
    sys.path.insert(0, str(tree))
    import c2vtree  # noqa: F401
    import profiles
    for f in files:
        f = Path(f)
        cfg = json.loads(f.read_text())
        try:
            script = json.loads((f.parent / 'sched.json').read_text()).get('script') or 'sched.py'
        except (OSError, ValueError):
            script = 'sched.py'
        off = safe(lambda: profiles.checks_off(json.loads(json.dumps(cfg)), script))
        base = safe(lambda: profiles.preflight(json.loads(json.dumps(cfg)), script, 'base'))
        record = dict(profile='base', accept_off=sorted(off), off=off) if isinstance(off, dict) else None
        waived = safe(lambda: profiles.preflight(dict(json.loads(json.dumps(cfg)), accept_off=sorted(off)), script, 'base')) if record else None
        print(json.dumps(dict(config='/'.join(f.parts[-3:]), script=script, fable=cfg.get('fable'), no_codex=cfg.get('no_codex'), checks_off=off,
                              base=base, waived=waived, lines=safe(lambda: profiles.lines(record)) if record else None), sort_keys=True))


if __name__ == '__main__':
    tree = Path(sys.argv[1]).resolve()
    if len(sys.argv) > 2 and sys.argv[2] == 'configs':
        configs(tree, sys.argv[3:])
    elif len(sys.argv) > 2:
        sys.path.insert(0, str(tree / 'tests' / 'core'))
        print('OUT ' + json.dumps(case(sys.argv[2], *sys.argv[3:4]), sort_keys=True))
        print('LOOKS ' + json.dumps(LOOKS))
    else:
        print('REF ' + json.dumps(all_cases(__file__, tree), sort_keys=True))
