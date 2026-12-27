# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Are the delivered pictures of a shot the render of its locked file at their own frames (filmwork/pictureorigin.py;
config `picture_origin`, off by default)? The rows of this file are on a run made here of bytes: no picture is
decoded and nothing is rendered. What kit/qc/again.py measures of two pictures is given to the reader as that program
writes it, in its receipts, and the rule that reads them is the base's own (checks/qcact.py same_picture(),
SAME_TILE): the numbers of the rows are taken from that module. The rows with real renders are a job's
(the delivered pictures of a right and of a late film rendered again on another card).

LEVEL "render" IS NOT OFFERED AT THIS HEAD (the module's head text says why). Sections 3b and 8 are the rows of
that: as every program of the tree calls the module, level "render" renders nothing, hands out no task and its row
has no verdict; a state that lies in a file of the run is not taken; a wrong value of the key is said in the
delivery. Sections 4 to 7 call plan(again=True), which no program of the tree does (row in 3b): they are the rows
of the lines that are NOT offered, kept so that those lines do not rot until the repeat by the time column is in.
They say nothing about a run of this head, and one of them states what a verifier found wrong (a row with a frame
that is not held says passed: section 4, the run "changed").

    python picture_origin.py TREE        exit 0 = pass      (standard library; no Blender, no ffmpeg)
"""
import ast
import copy
import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401  (the modules in the group folders of the install are found from here on)
import pictureorigin as po  # noqa: E402
import qcact  # noqa: E402

top = Path(tempfile.mkdtemp(prefix='picture_origin-'))
SIZE = [64, 36]
sha = lambda b: hashlib.sha256(b).hexdigest()       # noqa: E731
quiet = lambda *a: None                              # noqa: E731


def files(d):
    return sorted(str(p.relative_to(d)) for p in Path(d).rglob('*') if p.is_file())


def make(name, shots=(('S1', 6), ('S2', 4)), cfg=None):
    """A run as a farm leaves it: the plan, a file a shot, a picture with its receipt for every frame, the worker's
    journal (2 s a frame for the first shot, 4 s for the second), the contract's size."""
    run = top / name
    for sub in ('hand', 'farm/out', 'farm/records', 'film'):
        (run / sub).mkdir(parents=True)
    groups, lines = [], []
    for gi, (sid, n) in enumerate(shots):
        blend = run / 'hand' / ('scene_%s.blend' % sid.lower())
        blend.write_bytes(b'the locked file of ' + sid.encode())
        g = dict(sid=sid, blend=str(blend), sha256=sha(blend.read_bytes()), frames=n)
        groups.append(g)
        for f in range(1, n + 1):
            fid = (gi + 1) * 1000 + f
            pic = b'the farm\'s picture %d' % fid
            (run / 'farm' / 'out' / ('%04d.png' % fid)).write_bytes(pic)
            rec = dict(frame=fid, shot=sid, f=f, render_s=2.0 * (gi + 1), mean=0.3, std=0.1, size=SIZE, sha256=sha(pic), blend_sha256=g['sha256'], begin=0.0)
            (run / 'farm' / 'out' / ('%04d.json' % fid)).write_text(json.dumps(rec))
            lines.append(dict(rec, published=True, publish_at=1.0, wid='w1'))
    lines.append(dict(frame=1001, shot='S1', f=1, published=False, wid='w2'))       # a copy of a slow chunk that came second: not a publication
    (run / 'farm' / 'records' / 'w1.jsonl').write_text(''.join(json.dumps(x) + '\n' for x in lines))
    (run / 'farm' / 'plan.json').write_text(json.dumps(dict(groups=groups)))
    (run / 'hand' / 'contracts.json').write_text(json.dumps(dict(resolution=SIZE, shots=[dict(id=s, frames=n) for s, n in shots])))
    (run / 'config.json').write_text(json.dumps(cfg or {}))
    return run


def again(made, name, tiles=None, drop=(), change=None):
    """What kit/qc/again.py leaves for a spec: a picture and a receipt in its form for every frame. tiles {picture
    id: `against`} (else a floor as two cards give it: 0.066 codes in the worst block, no pixel over 1 code)."""
    d = top / name
    d.mkdir()
    for g in made['spec']['groups']:
        for f in g['frames']:
            fid = (g['index'] + 1) * 1000 + f
            if fid in drop:
                continue
            pic = b'rendered again %d' % fid
            rec = dict(frame=fid, shot=g['sid'], f=f, render_s=3.0, mean=0.3, std=0.1, size=made['size'], begin=0.0, sha256=sha(pic), blend_sha256=g['sha256'], qc_again=True,
                       against=(tiles or {}).get(fid, dict(equal=False, mean=0.011, max=1.0, tile=0.066)))
            if change and fid in change:
                pic = change[fid](rec) or pic
            (d / ('%04d.png' % fid)).write_bytes(pic)
            (d / ('%04d.json' % fid)).write_text(json.dumps(rec))
    return d


def row(made, shot):
    return next(r for r in made['shots'] if r['shot'] == shot)


def rendered(name, tiles=None, drop=(), change=None, frames=None, cfg=None, before=None, **kw):
    """A run, its plan at level render for frames 2, 3, 4 of S1, the frames that came back, the rows. By plan(again=True):
    the lines that are NOT offered at this head (no program of the tree calls them)."""
    run = make(name, cfg=cfg, **kw)
    if before:
        before(run)
    made = po.plan(run, None, 'render', frames=frames or {'S1': [2, 3, 4]}, again=True)
    d = again(made, name + '.again', tiles, drop, change) if made['spec'] else None
    return run, po.read(run, made, d, None if d else 'nothing was planned')


def hands_again(call):
    """Does a call of plan() hand `again`: a sixth argument by position (or a starred one that could carry it), the
    keyword, or a ** that could carry it."""
    return len(call.args) > 5 or any(isinstance(x, ast.Starred) for x in call.args) or any(k.arg in ('again', None) for k in call.keywords)


def plan_calls(t, others=(), module=False):
    """The calls of pictureorigin's plan() in the parsed program t, BY THE MODULE THE PROGRAM ITSELF NAMES: (taken,
    left); taken [(line, the call)], left [(line, the call, whose plan() it is)]. others: the modules of the tree that
    define a plan() of their own at their top level (never pictureorigin). module: t is pictureorigin.py itself.
    - `B.plan(...)` is taken, whatever B is, with two exceptions. B is a name that an import of this program binds to
      one of `others` (`import reel`, `import reel as B`, `from kit import reel`): that call names the other module's
      own function. B is `self` in a class that defines a method plan() ITSELF: that call is the class's own method.
      So pictureorigin.plan(...), the module under another name (`import pictureorigin as B`, `B = pictureorigin`), a
      longer way (x.pictureorigin.plan), self.plan() of a class that does not define it, and a B of which the program
      does not say whose it is, are all taken.
    - `N(...)` is taken where N is pictureorigin's function: brought in by `from pictureorigin import plan`, also
      under another name (`... import plan as N`), or bound to it by an assignment (`N = pictureorigin.plan`, `N =
      B.plan` with B the module, `N = plan`); in pictureorigin.py its own plan(). A bare plan() that the program binds
      by none of these is taken too, with one exception: the program defines plan at its top level, or brings it in
      from one of `others` (`from reel import plan`).
    Until this form the row took every call of ANYTHING named plan with more than five arguments, whatever its module
    (so a class's own method of six arguments in another package failed it), and no call under another name. What it
    cannot see: getattr(pictureorigin, 'plan'), the function handed on as an argument or kept in a table, a name bound
    in another module."""
    po_, other, mine, own = set(), set(), {'plan'} if module else set(), set()
    for n in ast.walk(t):
        if isinstance(n, ast.Import):
            for a in n.names:
                last, name = a.name.split('.')[-1], a.asname or a.name.split('.')[0]
                if last == 'pictureorigin' and (a.asname or a.name == 'pictureorigin'):
                    po_.add(name)
                elif (last if a.asname else a.name) in others:
                    other.add(name)
        elif isinstance(n, ast.ImportFrom):
            src = (n.module or '').split('.')[-1]
            for a in n.names:
                name = a.asname or a.name
                if a.name == 'pictureorigin':
                    po_.add(name)
                elif a.name == 'plan' and src == 'pictureorigin':
                    mine.add(name)
                elif a.name in others:
                    other.add(name)
                elif a.name == 'plan' and src in others and name == 'plan':
                    own.add(name)
    if not module and any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.name == 'plan' for n in t.body):
        own.add('plan')
    grew = True
    while grew:                                               # a name an assignment binds to the module, or to its function
        grew = False
        for n in ast.walk(t):
            if not isinstance(n, ast.Assign):
                continue
            v = n.value
            is_module = (isinstance(v, ast.Name) and v.id in po_) or (isinstance(v, ast.Attribute) and v.attr == 'pictureorigin')
            is_plan = (isinstance(v, ast.Name) and v.id in mine) or (isinstance(v, ast.Attribute) and v.attr == 'plan' and (
                (isinstance(v.value, ast.Name) and v.value.id in po_) or (isinstance(v.value, ast.Attribute) and v.value.attr == 'pictureorigin')))
            for target in n.targets:
                if isinstance(target, ast.Name) and ((is_module and target.id not in po_) or (is_plan and target.id not in mine)):
                    (po_ if is_module else mine).add(target.id)
                    grew = True
    taken, left, todo = [], [], [(t, None)]
    while todo:                                               # every call, with the class it stands in (for `self`)
        n, cls = todo.pop()
        todo += [(c, c if isinstance(c, ast.ClassDef) else cls) for c in ast.iter_child_nodes(n)]
        f = n.func if isinstance(n, ast.Call) else None
        if isinstance(f, ast.Attribute) and f.attr == 'plan':
            b = f.value
            if isinstance(b, ast.Name) and b.id in other - po_:
                left.append((n.lineno, n, 'the plan() of the module this program brings in as `%s`' % b.id))
            elif isinstance(b, ast.Name) and b.id == 'self' and cls is not None and any(
                    isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) and m.name == 'plan' for m in cls.body):
                left.append((n.lineno, n, 'the method plan() that the class %s defines itself' % cls.name))
            else:
                taken.append((n.lineno, n))
        elif isinstance(f, ast.Name) and (f.id in mine or f.id == 'plan'):
            if f.id in mine or 'plan' not in own:
                taken.append((n.lineno, n))
            else:
                left.append((n.lineno, n, 'the plan() this program defines at its top level, or brings in from a module that defines its own'))
    return sorted(taken, key=lambda x: x[0]), sorted(left, key=lambda x: x[0])


PARSED = {}                                                   # {(a program's name below the tree, its text): the parsed program}
SAID = {}                                                     # {(the same, the modules with a plan() of their own): what plan_calls() said of it}


def plan_asks(texts):
    """The rule over the programs of a tree ({a program's name below the tree: its text}; the tests are not among
    them): (hands, left, others, taken). hands: the calls of pictureorigin's plan() that hand `again`,
    ['PROGRAM:LINE', ...]. left: every call of another plan() that was left out, [('PROGRAM:LINE', the call's text,
    whose plan() it is, would it hand a sixth argument or `again`)]. others: the modules that define a plan() of
    their own. taken: {program: [line, ...]} of every call taken as pictureorigin's."""
    parsed = {}
    for rel, text in texts.items():
        if 'plan' in text:                                    # (a program without the word names no plan(), under any name the rule can see)
            if (rel, text) not in PARSED:
                PARSED[(rel, text)] = ast.parse(text)
            parsed[rel] = PARSED[(rel, text)]
    by_name = {}
    for rel, t in parsed.items():
        by_name.setdefault(Path(rel).stem, []).append(any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.name == 'plan' for n in t.body))
    others = sorted(name for name, has in by_name.items() if all(has) and name != 'pictureorigin')
    hands, left, taken = [], [], {}
    for rel in sorted(parsed):
        key = (rel, texts[rel], tuple(others))                # (a program as it is is asked once; one with planted lines is another text)
        if key not in SAID:
            SAID[key] = plan_calls(parsed[rel], others, Path(rel).name == 'pictureorigin.py')
        got, out = SAID[key]
        if got:
            taken[rel] = [line for line, _ in got]
        hands += ['%s:%d' % (rel, line) for line, call in got if hands_again(call)]
        left += [('%s:%d' % (rel, line), ast.unparse(call), whose, hands_again(call)) for line, call, whose in out]
    return hands, left, others, taken


try:
    SAME = qcact.SAME_TILE
    late = dict(equal=False, mean=0.21, max=36.0, tile=3.19)       # a picture 0.1125 of a frame late, as a card measured it (the smallest of twelve)

    # 0. the check value of the row's form, before any row is written: two pictures, frame 1 the one byte a, frame 2 the one byte b
    (top / 'a').write_bytes(b'a')
    (top / 'b').write_bytes(b'b')
    assert po.digest(top / 'a') == 'ca978112ca1bbdcafac231b39a23dc4da786eff8147c4e72b9807785afee48bb'
    assert po.digest_pictures({1: str(top / 'a'), 2: str(top / 'b')}) == '528fa36215683ea36af8cf578ba5c6212c6481aaca4c2cf2f458b12655905050', 'the digest over the pictures is not the form\'s'
    assert po.digest_pictures({2: str(top / 'b'), 1: str(top / 'a')}) == po.digest_pictures({1: str(top / 'a'), 2: str(top / 'b')})
    print('the check value of the form: 528fa362... made here', flush=True)

    # 1. the key absent, false or "off": nothing runs, no byte; a value that is no level is an error and not a level
    run = make('off')
    was = files(run)
    calls = []
    for cfg in ({}, dict(picture_origin=False), dict(picture_origin='off'), dict(picture_origin=None)):
        assert po.level(cfg) is None
        assert po.begin(run, run / 'farm', cfg, task=lambda *a, **k: calls.append(a), log=quiet) is None
        assert po.collect(run, run / 'farm', cfg, came=lambda: calls.append('came'), log=quiet) is None
    assert files(run) == was and not calls, ('with the key off something ran or was written', calls, sorted(set(files(run)) - set(was)))
    for v in ('Render', True, 'all', 1):
        try:
            po.level(dict(picture_origin=v))
        except ValueError:
            continue
        raise AssertionError('%r was taken for a level' % (v,))
    assert po.level(dict(picture_origin='records')) == 'records' and po.level(dict(picture_origin='render')) == 'render'
    print('key off: nothing runs, no file (%d files as before)' % len(was), flush=True)

    # 2. level records on a right run: agreeing records are no witness; a frame that was not handed is not claimed
    run = make('records')
    made = po.read(run, po.plan(run, dict(picture_origin_frames={'S1': [2, 3, 4]}), 'records'), None, 'level records')
    a, b = row(made, 'S1'), row(made, 'S2')
    assert (a['state'], a['ok'], a['frames'], a['handed'], a['read']) == ('absent', None, [], [2, 3, 4], [2, 3, 4]) and 'not a witness' in a['why'], a
    assert (b['state'], b['ok'], b['frames'], b['handed']) == ('absent', None, [], []) and 'no frame was handed' in b['why'], b
    assert files(run) == files(make('records.twin')), 'reading wrote into the run'
    print('records, a right run: %s' % a['why'], flush=True)

    # 3. level records: a record that names another file or another frame fails the row, with the frame named
    def edit(run, fid, **kw):
        p = run / 'farm' / 'out' / ('%04d.json' % fid)
        p.write_text(json.dumps(dict(json.loads(p.read_text()), **kw)))

    def other_journal(run):
        p = run / 'farm' / 'records' / 'w1.jsonl'
        p.write_text(p.read_text().replace(sha(b'the farm\'s picture 1003'), sha(b'another')))

    def other_place(run):
        p = run / 'farm' / 'records' / 'w1.jsonl'
        rows_ = [json.loads(x) for x in p.read_text().splitlines()]
        for x in rows_:
            if x['frame'] == 1003 and x.get('published'):
                x['f'] = 9
        p.write_text(''.join(json.dumps(x) + '\n' for x in rows_))

    wrong = [('the receipt names another frame', lambda r: edit(r, 1003, f=4), 'names frame 4'),
             ('the receipt names another shot', lambda r: edit(r, 1003, shot='S2'), "of shot 'S2'"),
             ('the receipt names another picture number (its shot and its frame are right)', lambda r: edit(r, 1003, frame=1004), '(picture 1004)'),
             ('the receipt names another file', lambda r: edit(r, 1003, blend_sha256=sha(b'x')), 'another file than the farm plan'),
             ('the picture is not the receipt\'s', lambda r: (r / 'farm' / 'out' / '1003.png').write_bytes(b'another picture'), 'not the file its receipt names'),
             ('the receipt names another size', lambda r: edit(r, 1003, size=[32, 18]), 'names the size'),
             ('the journal names another picture', other_journal, 'no worker of the farm published'),
             ('the journal names another frame for it', other_place, 'journal names another file or frame'),
             ('the picture is a link', lambda r: ((r / 'farm' / 'out' / '1003.png').unlink(), os.symlink(r / 'farm' / 'out' / '1002.png', r / 'farm' / 'out' / '1003.png')), 'is a link')]
    for k, (name, do, word) in enumerate(wrong):
        for lv in po.LEVELS:
            run = make('wrong%d.%s' % (k, lv))
            do(run)
            made = po.plan(run, None, lv, frames={'S1': [2, 3, 4]})
            assert made['spec'] is None, (name, lv, 'a shot whose records fail was planned for a render')
            a = row(po.read(run, made, None, 'nothing was planned'), 'S1')
            assert (a['state'], a['ok'], a.get('failed')) == ('failed', False, [3]) and word in a['why'] and 3 in a['frames'], (name, lv, a)
    # ... of the farm's journal only a line that says `published` counts (make() lays one unpublished copy of picture 1001 in every run)
    def unpublished(run, **kw):                             # one more line of another worker, NOT published, for the delivered picture of frame 3
        p = run / 'farm' / 'records' / 'w1.jsonl'
        mine_ = next(json.loads(x) for x in p.read_text().splitlines() if json.loads(x).get('frame') == 1003 and json.loads(x).get('published'))
        (run / 'farm' / 'records' / 'w2.jsonl').write_text(json.dumps(dict(mine_, published=False, wid='w2', sha256=sha(b'the farm\'s picture 1003'), **kw)) + '\n')
    for lv in po.LEVELS:
        run = make('unpublished.right.' + lv)               # a right run; an unpublished copy names another frame for the delivered picture: it does not count
        unpublished(run, f=9)
        a = row(po.read(run, po.plan(run, None, lv, frames={'S1': [2, 3, 4]}), None, ''), 'S1')
        assert (a['state'], a['ok'], a['read']) == ('absent', None, [2, 3, 4]), ('an unpublished line of the journal failed a right run', lv, a)
        run = make('unpublished.only.' + lv)                # the published line names another picture; only an unpublished copy names the delivered one: nobody published it
        other_journal(run)
        unpublished(run)
        a = row(po.read(run, po.plan(run, None, lv, frames={'S1': [2, 3, 4]}), None, ''), 'S1')
        assert (a['state'], a['ok'], a.get('failed')) == ('failed', False, [3]) and 'no worker of the farm published' in a['why'], (
            'a delivered picture that only an unpublished line of the journal names is taken as published', lv, a)
    print('records: only a published line of the journal counts (an unpublished copy that names another frame fails nothing; a picture that only an unpublished line names: %s)' % a['why'], flush=True)
    run = make('wrongfile')
    (run / 'hand' / 'scene_s1.blend').write_bytes(b'another file')
    a = row(po.read(run, po.plan(run, None, 'records', frames={'S1': [2, 3, 4]}), None, ''), 'S1')
    assert (a['state'], a['ok']) == ('failed', False) and 'is not the file the farm plan names' in a['why'], a
    run = make('nothanded')                                 # the same wrong receipt at a frame that was NOT handed: the row does not claim it and does not see it
    edit(run, 1006, f=4)
    a = row(po.read(run, po.plan(run, None, 'records', frames={'S1': [2, 3, 4]}), None, ''), 'S1')
    assert (a['state'], a['ok'], a['frames']) == ('absent', None, []) and 6 not in a['read'], a
    print('records: %d kinds of record that name another file or frame fail the row at the frame named; a frame not handed is not read' % (len(wrong) + 1), flush=True)

    # 3b. level render AS EVERY PROGRAM OF THE TREE CALLS IT: not offered. Nothing is planned to be rendered, the row has no verdict and says so
    import inspect
    import re
    import subprocess
    assert inspect.signature(po.plan).parameters['again'].default is False, 'plan() takes frames to render again by default'
    assert list(inspect.signature(po.plan).parameters).index('again') == 5, 'the place of `again` among plan()\'s arguments moved: hands_again() counts a sixth argument by position'
    # every call of pictureorigin's plan() in the tree's programs (the tests apart), by the syntax tree and by the module the program names
    # (plan_calls): none hands `again`. A call of another module's plan(), or of a class's own method, is left out and printed
    texts_ = {f_.relative_to(tree).as_posix(): f_.read_text(errors='replace') for f_ in sorted(tree.rglob('*.py')) if 'tests' not in f_.relative_to(tree).parts}
    calls_, left_, others_, taken_ = plan_asks(texts_)
    read_ = len(taken_)
    assert not calls_ and read_ >= 1, ('a program of the tree calls plan() with `again`', calls_, read_)
    mod_ = ast.parse((tree / 'filmwork' / 'pictureorigin.py').read_text())
    own_ = [n_.lineno for n_ in ast.walk(mod_) if isinstance(n_, ast.Call) and getattr(n_.func, 'id', None) == 'plan']
    assert len(own_) == 3, ('the module does not call plan() at its three places (begin, collect, the command line)', own_)
    assert taken_.get('filmwork/pictureorigin.py') == sorted(own_), ('the rule does not take the module\'s own three calls of plan()', taken_.get('filmwork/pictureorigin.py'), own_)
    print('render, who calls plan(): %d programs of the tree name a plan(), %d of them call one the rule takes as pictureorigin\'s (%d calls), none hands `again`; the modules '
          'with a plan() of their own: %s; left out as another plan(): %d calls (%s); of them with a sixth argument or `again`: %s' % (
              sum('plan' in x_ for x_ in texts_.values()), read_, sum(len(v_) for v_ in taken_.values()), ' '.join(others_), len(left_),
              ' '.join(x_[0] for x_ in left_), json.dumps([list(x_[:3]) for x_ in left_ if x_[3]])), flush=True)
    # ... the rule on PLANTED calls (the text of a program with lines added, read by the same rule; no file of the tree is written): a call of
    # pictureorigin's plan() that hands `again` is SEEN whatever name the program reaches it by; a call of another plan() with six arguments is LEFT OUT
    owner_ = next(x_ for x_ in sorted(texts_) if Path(x_).stem in others_)                       # a program that defines a plan() of its own
    fn_ = '\n\n\ndef planted_(run, cfg, *a_, **kw_):\n'
    seen_ = (
        ('by its module\'s name, `again` by position', 'sched.py', fn_ + '    return pictureorigin.plan(run, cfg, None, None, None, True)\n'),
        ('the function under another name (from pictureorigin import plan as), `again` by position', 'report.py',
         fn_ + '    from pictureorigin import plan as p_\n    return p_(run, cfg, None, None, None, True)\n'),
        ('a name bound to the function (p = pictureorigin.plan), `again` by position', 'sched.py', fn_ + '    p_ = pictureorigin.plan\n    return p_(run, cfg, None, None, None, True)\n'),
        ('the module under another name (import pictureorigin as), `again` by keyword', 'report.py', fn_ + '    import pictureorigin as m_\n    return m_.plan(run, again=True)\n'),
        ('a name bound to the module, then one to its function', 'report.py',
         fn_ + '    import pictureorigin\n    m_ = pictureorigin\n    p_ = m_.plan\n    q_ = p_\n    return q_(run, cfg, None, None, None, True)\n'),
        ('a starred argument that could carry the sixth', 'sched.py', fn_ + '    return pictureorigin.plan(*a_)\n'),
        ('a ** that could carry `again`', 'sched.py', fn_ + '    return pictureorigin.plan(run, **kw_)\n'),
        ('in a program that has a plan() of its own, pictureorigin\'s by its module\'s name', owner_,
         fn_ + '    import pictureorigin\n    return pictureorigin.plan(run, cfg, None, None, None, True)\n'),
        ('a bare plan() in a program that binds the name nowhere', 'report.py', fn_ + '    return plan(run, cfg, None, None, None, True)\n'),
        ('self.plan() in a class that does not define plan() itself', 'sched.py', '\n\n\nclass Planted_:\n    def go(self):\n        return self.plan(1, 2, 3, 4, 5, 6)\n'),
        ('something.plan() of which the program does not say whose it is', 'sched.py', fn_ + '    return a_[0].plan(1, 2, 3, 4, 5, 6)\n'),
    )
    out_ = (
        ('self.plan() of six arguments in a class that defines plan() itself', 'sched.py', 'the class Planted_ defines itself',
         '\n\n\nclass Planted_:\n    def plan(self, a, b, c, d, e, f):\n        return f\n\n    def go(self):\n        return self.plan(1, 2, 3, 4, 5, 6)\n'),
        ('six arguments to the plan() of a module that defines its own, by the name the program brings it in under', 'report.py', 'brings in as `o_`',
         fn_ + '    import %s as o_\n    return o_.plan(1, 2, 3, 4, 5, 6)\n' % others_[0]),
        ('six arguments to a bare plan() in a program that defines plan() at its top level', owner_, 'defines at its top level', fn_ + '    return plan(1, 2, 3, 4, 5, 6)\n'),
    )
    assert 'plan' not in texts_['report.py'] and 'import pictureorigin\n' in texts_['sched.py'] and others_, 'the programs the planted calls stand in are not as the rows take them'
    for name, prog_, add_ in seen_:
        got_ = plan_asks(dict(texts_, **{prog_: texts_[prog_] + add_}))
        want_ = '%s:%d' % (prog_, (texts_[prog_] + add_).count('\n'))
        assert got_[0] == [want_] and got_[1] == left_, ('a planted call of pictureorigin\'s plan() with `again` is not seen', name, got_[0], [x_ for x_ in got_[1] if x_ not in left_])
    for name, prog_, whose_, add_ in out_:
        got_ = plan_asks(dict(texts_, **{prog_: texts_[prog_] + add_}))
        more_ = [x_ for x_ in got_[1] if x_ not in left_]
        assert got_[0] == [] and len(more_) == 1 and more_[0][0] == '%s:%d' % (prog_, (texts_[prog_] + add_).count('\n')) and whose_ in more_[0][2] and more_[0][3] is True, (
            'a planted call of another plan() is not left out', name, got_[0], more_)
    print('  the rule on planted calls: %d calls of pictureorigin\'s plan() with `again` seen (by the module\'s name, under another name, by a bound name, by * and **), '
          '%d calls of another plan() with six arguments left out (a class\'s own method, another module\'s function, the program\'s own)' % (len(seen_), len(out_)), flush=True)
    run = make('notoffered')
    made = po.plan(run, None, 'render', frames={'S1': [2, 3, 4]})
    a = row(made, 'S1')
    assert made['spec'] is None and 'take' not in a and a['cost']['frames'] == 0 and a['read'] == [2, 3, 4], ('level render planned a frame to be rendered again', made['spec'], a)
    a, b = row(po.read(run, made, None, 'nothing was planned'), 'S1'), row(made, 'S2')
    assert (a['state'], a['ok'], a['frames'], a['handed']) == ('absent', None, [], [2, 3, 4]) and a['why'] == 'the records of 3 frames name this file and these frames; ' + po.NOT_OFFERED, a
    assert (b['state'], b['ok'], b['frames']) == ('absent', None, []) and 'no frame was handed' in b['why'], b
    assert 'not offered' in po.NOT_OFFERED and 'time column' in po.NOT_OFFERED and len(a['why']) <= 300, 'the sentence does not say that the level is not offered until the repeat by the time column is in, or a row would cut it'
    assert files(run) == files(make('notoffered.twin')), 'reading wrote into the run'
    print('render, as the tree calls it: %s' % a['why'], flush=True)
    # ... a state that lies in a plan is not taken: "passed" is said by read() of a row it judged itself, and of no other
    for name, kw in (('as the tree calls it', {}), ('with the lines that are not offered', dict(again=True))):
        run = make('byhand.' + name.replace(' ', '_'))
        made = po.plan(run, None, 'render', frames={'S1': [2, 3, 4]}, **kw)
        d = again(made, 'byhand.%s.again' % name.replace(' ', '_')) if made['spec'] else None        # with the lines that are not offered: three right frames lie there
        row(made, 'S1').update(state='passed', frames=[2, 3, 4], why='laid by hand')
        a = row(po.read(run, made, d, None if d else 'nothing was planned'), 'S1')
        assert (a['state'], a['ok'], a['frames']) == ('absent', None, []) and 'a state that lies in a plan is not taken' in a['why'], ('a row laid by hand with state "passed" was taken', name, a)
    print('a row that comes to read() with state "passed": %s' % a['why'], flush=True)
    # ... the command line: no plan is read from a file; --spec and --again end the program
    run = make('cli')
    cmd_ = [sys.executable, '-B', str(tree / 'filmwork' / 'pictureorigin.py'), str(run), '--level', 'render', '--frames', 'S1:2-4']
    r_ = subprocess.run(cmd_, capture_output=True, text=True)
    doc_ = json.loads(r_.stdout) if r_.returncode == 0 else None
    assert doc_ and doc_['level'] == 'render' and [(x['shot'], x['state'], x['ok'], x['frames']) for x in doc_['shots']] == [('S1', 'absent', None, []), ('S2', 'absent', None, [])] and (
        po.NOT_OFFERED in doc_['shots'][0]['why']), (r_.returncode, r_.stdout[-600:], r_.stderr[-600:])
    full_ = po.plan(run, None, 'render', frames={'S1': [2, 3, 4]}, again=True)
    row(full_, 'S1').update(state='passed', frames=[2, 3, 4], why='laid by hand')
    (top / 'cli.spec.json').write_text(json.dumps(dict(full_['spec'], plan=full_), default=str))            # the file the command line of the pushed head read its rows from
    for more_ in (['--spec', str(top / 'cli.spec.json')], ['--spec', str(top / 'cli.spec.json'), '--again', str(top / 'cli.again')], ['--again', str(top / 'cli.again')]):
        r_ = subprocess.run(cmd_ + more_ + ['--out', str(top / 'cli.out')], capture_output=True, text=True)
        assert r_.returncode == 2 and 'are not read' in r_.stderr and 'not offered' in r_.stderr and not (top / 'cli.out').exists(), (more_, r_.returncode, r_.stdout[-300:], r_.stderr[-300:])
    assert files(run) == files(make('cli.twin')), 'the command line wrote into the run'
    print('the command line at level render: both rows no verdict, exit 0; --spec and --again are not read (the program ends with %d)' % r_.returncode, flush=True)

    # 4. THE LINES THAT ARE NOT OFFERED (plan(again=True), to the end of section 7). Level render: the frames that came back, read by the base's rule
    run, made = rendered('right')
    a, b = row(made, 'S1'), row(made, 'S2')
    assert made['spec']['groups'] == [dict(index=0, sid='S1', blend=str(run / 'hand' / 'scene_s1.blend'), sha256=sha(b'the locked file of S1'), frames=[2, 3, 4])], made['spec']
    assert a['cost'] == dict(frames=3, farm_s_a_frame=2.0, card_s=6.0, spent_s=9.0), a['cost']
    assert (a['state'], a['ok'], a['frames'], a['not_held']) == ('passed', True, [2, 3, 4], []) and '3 of 3 frames handed' in a['why'] and '0.066' in a['why'], a
    assert (b['state'], b['ok'], b['frames']) == ('absent', None, []), b
    print('render, a right film: %s' % a['why'], flush=True)
    run, made = rendered('late', tiles={1003: late})
    a = row(made, 'S1')
    assert (a['state'], a['ok'], a['frames'], a.get('failed')) == ('failed', False, [2, 3, 4], [3]) and 'another picture came back at 1 of 3' in a['why'] and '3.19' in a['why'], a
    print('render, one late picture: %s' % a['why'], flush=True)
    for name, ag, state in (('at the bound', dict(equal=False, mean=0.1, max=40.0, tile=SAME), 'passed'),
                            ('over the bound', dict(equal=False, mean=0.1, max=40.0, tile=round(SAME + 0.01, 4)), 'failed'),
                            ('a pixel by the whole range', dict(equal=False, mean=0.01, max=255.0, tile=0.1), 'failed'),
                            ('equal', dict(equal=True, mean=0.0, max=0.0, tile=0.0), 'passed'),
                            ('equal said of a block over the bound', dict(equal=True, mean=0.0, max=0.0, tile=5.0), 'passed')):
        run, made = rendered('rule.' + name.replace(' ', '_'), tiles={1003: ag})
        a = row(made, 'S1')
        assert a['state'] == state and a['ok'] is (state == 'passed') and qcact.same_picture(dict(against=ag), {}) is (state == 'passed'), (name, a)
    # a frame that did not come back, or came back as something that is not the task's own picture of it, is not held
    def as_other_file(rec):
        rec['blend_sha256'] = sha(b'x')

    def as_no_task(rec):
        rec.pop('qc_again')

    def as_other_size(rec):
        rec['size'] = [32, 18]

    def as_other_picture(rec):
        return b'not the receipt\'s picture'

    def as_not_compared(rec):
        rec['against'] = None

    def as_other_frame(rec):
        rec['f'] = 9

    for name, kw in (('did not come back', dict(drop=(1004,))), ('of another file', dict(change={1004: as_other_file})), ('not the task\'s', dict(change={1004: as_no_task})),
                     ('of another size', dict(change={1004: as_other_size})), ('not its receipt\'s', dict(change={1004: as_other_picture})),
                     ('not compared', dict(change={1004: as_not_compared})), ('of another frame', dict(change={1004: as_other_frame}))):
        run, made = rendered('short.' + name.replace(' ', '_').replace('\'', ''), **kw)
        a = row(made, 'S1')
        assert (a['state'], a['ok'], a['frames']) == ('passed', True, [2, 3]) and [f for f, _ in a['not_held']] == [4] and '1 of the frames handed are not held' in a['why'], (name, a)
        run, made = rendered('shortlate.' + name.replace(' ', '_').replace('\'', ''), tiles={1004: late}, **kw)      # ... and its late picture is not a failure it can name
        assert row(made, 'S1')['state'] == 'passed' and row(made, 'S1')['frames'] == [2, 3], (name, row(made, 'S1'))
    run = make('changed')
    made = po.plan(run, None, 'render', frames={'S1': [2, 3, 4]}, again=True)
    d = again(made, 'changed.again')
    (run / 'farm' / 'out' / '1003.png').write_bytes(b'exchanged after the plan')        # with its receipt, as an exchange does it
    edit(run, 1003, sha256=sha(b'exchanged after the plan'))
    a = row(po.read(run, made, d, None), 'S1')
    assert (a['state'], a['frames']) == ('passed', [2, 4]) and a['not_held'] == [[3, 'the delivered picture changed while its frame was rendered again']], a
    run, made = rendered('none', drop=(1002, 1003, 1004))
    a = row(made, 'S1')
    assert (a['state'], a['ok'], a['frames']) == ('absent', None, []) and 'no card rendered the frames' in a['why'], a
    run = make('nocard')
    a = row(po.read(run, po.plan(run, None, 'render', frames={'S1': [2, 3, 4]}, again=True), None, 'the render had not come back 20 min after it was handed out'), 'S1')
    assert (a['state'], a['ok'], a['frames']) == ('absent', None, []) and 'no card rendered the frames: the render had not come back' in a['why'], a
    print('render: the bound is the quality check\'s (%s codes; a pixel by the whole range); what did not come back as the task\'s own picture is not held; no card: absent' % SAME, flush=True)

    # 5. every reason for which a shot is absent: never a pass, also where every frame would come back the same
    def look(state):
        return lambda r: (r / 'farm' / 'look.json').write_text(json.dumps(dict(state=state, look_id='x')))

    def plan_with(**kw):
        def do(r):
            p = json.loads((r / 'farm' / 'plan.json').read_text())
            p['groups'][0].update(kw)
            (r / 'farm' / 'plan.json').write_text(json.dumps(p))
        return do

    reasons = [('look applied', dict(before=look('applied')), 'carry the film look', ('S1', 'S2')),
               ('a look record that does not say applied', dict(before=look('failed')), 'does not say the look was applied', ('S1', 'S2')),
               ('film_look set', dict(cfg=dict(film_look='film')), 'does not say the look was applied', ('S1', 'S2')),
               ('the lane kept the shot', dict(before=lambda r: ((r / 'lanes').mkdir(), (r / 'lanes' / 'kept.json').write_text(json.dumps({'S1': dict(dir=str(r / 'lanes' / 'p'))})))),
                'the lane\'s print', ('S1',)),
               ('a continued scene', dict(before=plan_with(adopted=dict(frames_sha256='x'))), 'a continued scene', ('S1',)),
               ('chosen frames only', dict(before=plan_with(pick=[2, 3, 4])), 'chosen frames only', ('S1',)),
               ('no receipt', dict(before=lambda r: (r / 'farm' / 'out' / '1003.json').unlink()), 'no receipt: frame 3 has no receipt', ('S1',)),
               ('no picture', dict(before=lambda r: (r / 'farm' / 'out' / '1003.png').unlink()), 'no receipt: frame 3 has no delivered picture', ('S1',)),
               ('no file', dict(before=lambda r: (r / 'hand' / 'scene_s1.blend').unlink()), 'the shot\'s file is not there', ('S1',)),
               ('no digest in the plan', dict(before=plan_with(sha256=None)), 'names no file and digest', ('S1',)),
               ('no size', dict(before=lambda r: (r / 'hand' / 'contracts.json').write_text('{}')), 'names no size', ('S1', 'S2')),
               ('the bound reached', dict(cfg=dict(picture_origin_most=2)), 'the bound picture_origin_most (2 frames of a scene) was reached: 3 frames of this shot were handed, 2 were left', ('S1',))]
    try:
        import lanes
        if lanes.state(dict(design='onpicture'))['design'] != 'off':
            reasons.append(('graphics lanes on', dict(cfg=dict(design='onpicture')), 'graphics lanes are on', ('S1', 'S2')))
    except Exception:
        print('NOT MADE: the row "graphics lanes on" (the lanes module does not read a config here)', flush=True)
    for name, kw, word, who in reasons:
        run, made = rendered('absent.' + name.replace(' ', '_'), frames={'S1': [2, 3, 4], 'S2': [1, 2]}, **kw)
        for sid in who:
            r_ = row(made, sid)
            assert (r_['state'], r_['ok'], r_['frames']) == ('absent', None, []) and word in r_['why'], (name, sid, r_)
        for r_ in made['shots']:
            assert r_['shot'] in who or r_['state'] == 'passed', (name, 'a shot the reason is not about', r_)
    run, made = rendered('bound.whole', frames={'S1': [2, 3, 4], 'S2': [1, 2]}, cfg=dict(picture_origin_most=4))     # whole shots, in the plan's order, while they fit
    assert row(made, 'S1')['state'] == 'passed' and row(made, 'S2')['state'] == 'absent' and '2 frames of this shot were handed, 1 were left' in row(made, 'S2')['why'], made['shots']
    run, made = rendered('bound.default', frames={'S1': [1, 2, 3, 4, 5, 6], 'S2': [1, 2, 3, 4]})
    assert made['most'] == po.MOST == 48 and [r['state'] for r in made['shots']] == ['passed', 'passed'], made
    print('absent: %d reasons, each no verdict and never a pass; the bound takes whole shots in the plan\'s order' % len(reasons), flush=True)

    # 6. which frames are handed: the truth row's verdict (only the things whose only lack is pictures that do not tell), the config, the command line
    run = make('handed')
    (run / 'truth' / 'S1').mkdir(parents=True)
    doc = dict(link_b=dict(bodies=[dict(tell=dict(only=True, frames=[1, 2])), dict(tell=dict(only=False, frames=[5])), dict(tell=dict(only=True, frames=[2, 3, 99, True, '4'])),
                                   dict(tell=None), dict()]))
    (run / 'truth' / 'S1' / 'verdict.json').write_text(json.dumps(doc))
    fs, by = po.handed(run, 'S1', 6)
    assert fs == [1, 2, 3] and by == ['the truth row (verdict.json)', 'not frames of the shot and not taken: 99'], (fs, by)
    doc['link_b']['bodies'] = {'a': doc['link_b']['bodies'][0], 'b': doc['link_b']['bodies'][1]}
    (top / 'elsewhere' / 'S1').mkdir(parents=True)
    (top / 'elsewhere' / 'S1' / 'verdict.json').write_text(json.dumps(doc))
    assert po.handed(run, 'S1', 6, truth=top / 'elsewhere')[0] == [1, 2]
    fs, by = po.handed(run, 'S1', 6, dict(picture_origin_frames={'S1': [6], 'S2': [1]}), None, {'S1': [4]})
    assert fs == [1, 2, 3, 4, 6] and by[:3] == ['the truth row (verdict.json)', 'config picture_origin_frames', 'the command line'], (fs, by)
    assert po.handed(run, 'S2', 4) == ([], []) and po.handed(run, 'S2', 4, dict(picture_origin_frames='all')) == ([], []), 'frames were handed that nobody named'
    assert po._frames_arg(['S1:28-30,35', 'S2:1']) == {'S1': [28, 29, 30, 35], 'S2': [1]}
    print('handed: the union of the truth row\'s frames that do not tell, the config\'s and the command line\'s; never every frame by itself', flush=True)

    # 7. the row as a file, in the form an outside reader takes
    run, made = rendered('row', tiles={1003: late}, frames={'S1': [2, 3, 4], 'S2': [1, 2]})
    out = [Path(p) for p in po.bindings(made, top / 'rows')]
    assert [str(p.relative_to(top / 'rows')) for p in out] == ['S1/binding.json', 'S2/binding.json'], out
    r1, r2 = (json.loads(p.read_text()) for p in out)
    for r_, sid, n, gi in ((r1, 'S1', 6, 0), (r2, 'S2', 4, 1)):
        h = hashlib.sha256()
        for f in range(1, n + 1):
            h.update(('%d:%s\n' % (f, sha(b'the farm\'s picture %d' % ((gi + 1) * 1000 + f)))).encode())
        assert r_['file_sha256'] == sha(b'the locked file of ' + sid.encode()) and r_['pictures_sha256'] == h.hexdigest(), (sid, 'the digests are not the shot\'s file and ALL its delivered pictures')
        assert isinstance(r_['what'], str) and r_['what'].startswith('picture_origin: ') and str(SAME) in r_['what'] and isinstance(r_['why'], str) and 0 < len(r_['why']) <= 300, r_
        assert all(type(f) is int and 1 <= f <= n for f in r_['frames']), (sid, 'the frames are not the shot\'s own numbers', r_['frames'])
    assert (r1['ok'], r1['frames'], r1['state']) == (False, [2, 3, 4], 'failed') and (r2['ok'], r2['frames'], r2['state']) == (True, [1, 2], 'passed'), (r1, r2)
    run, made = rendered('row.look', before=look('applied'))
    r1 = json.loads(Path(po.bindings(made, top / 'rows.look')[0]).read_text())
    assert r1['ok'] is None and r1['frames'] == [] and 'film look' in r1['why'] and len(r1['file_sha256']) == 64 and len(r1['pictures_sha256']) == 64, r1
    run = make('row.records')
    made = po.read(run, po.plan(run, None, 'records', frames={'S1': [2, 3, 4]}), None, '')
    r1 = json.loads(Path(po.bindings(made, top / 'rows.records')[0]).read_text())
    assert r1['ok'] is None and r1['frames'] == [] and r1['what'].startswith('picture_origin (records)'), r1
    print('the row: what, ok, frames (the shot\'s own numbers), why, the file\'s digest and one digest over all delivered pictures; a film look: ok null', flush=True)

    # 8. inside a scene, as the scheduler calls the module. Level "render" is NOT OFFERED: no task, no spec, the rows without a verdict, the delivery's line
    import deliver
    run = make('scene', cfg=dict(picture_origin='render', picture_origin_frames={'S1': [2, 3, 4]}))
    cfg = json.loads((run / 'config.json').read_text())
    tasks, came_ = [], []
    assert po.begin(run, run / 'farm', cfg, task=lambda *a, **k: tasks.append((a, k)), log=quiet) is None and not tasks, ('level render handed a task out', tasks)
    assert not (run / 'pictureorigin' / 'again_spec.json').exists() and json.loads((run / 'pictureorigin' / 'plan.json').read_text())['spec'] is None, 'level render left a spec for a card'
    got = po.collect(run, run / 'farm', cfg, came=lambda: came_.append(1) or (top / 'nowhere', None), log=quiet)
    r1, r2 = (json.loads((run / 'truth' / s / 'binding.json').read_text()) for s in ('S1', 'S2'))
    assert not came_, 'collect() waited for a task that nobody handed out'
    assert (r1['ok'], r1['frames'], r1['state'], r1['level'], r1['handed']) == (None, [], 'absent', 'render', [2, 3, 4]) and r1['why'] == 'the records of 3 frames name this file and these frames; ' + po.NOT_OFFERED, r1
    for w_ in (r1['what'], r2['what'], json.loads((run / 'film' / 'pictureorigin.json').read_text())['what']):      # the row says what was DONE at this level: the records read, nothing rendered
        assert w_ == po.what('render') and w_.startswith('picture_origin (render, not offered at this head): ') and 'no frame was rendered again' in w_ and (
            'kit/qc/again.py' not in w_ and 'held against' not in w_ and 'as at level "records"' in w_), ('the row says of level render what was not done', w_)
    assert po.what('render', True).startswith('picture_origin: frames rendered again') and po.what('records') == po.what('records', True) and 'records' in po.what('records')
    assert (r2['ok'], r2['frames'], r2['state']) == (None, [], 'absent') and 'no frame was handed' in r2['why'], r2
    rec = json.loads((run / 'film' / 'pictureorigin.json').read_text())
    assert [s['state'] for s in rec['shots']] == ['absent', 'absent'] and rec['level'] == 'render' and got['says'] == rec['says'], rec
    line = deliver.read(run / 'film')['lacks'].get('picture origin')
    assert line and line['what'] == 'the delivered pictures of S1 were not held against a render of their file' and po.NOT_OFFERED in line['why'], (
        'a shot that was handed frames and has no verdict has no line in the delivery, or another', line)
    print('in a scene, level render: no task, no spec; the row has no verdict; the delivery says: %s (%s)' % (line['what'], line['why'][:150]), flush=True)
    print('in a scene, level render: the row says what was done: %s' % r1['what'], flush=True)
    # ... the level below is as it was: a record that names another frame fails the row, also where the key says "render"
    run = make('scene.record', cfg=dict(picture_origin='render', picture_origin_frames={'S1': [2, 3, 4]}))
    cfg = json.loads((run / 'config.json').read_text())
    edit(run, 1003, f=9)
    assert po.begin(run, run / 'farm', cfg, task=lambda *a, **k: tasks.append('a task'), log=quiet) is None and not tasks
    got = po.collect(run, run / 'farm', cfg, log=quiet)
    r1 = json.loads((run / 'truth' / 'S1' / 'binding.json').read_text())
    assert (r1['ok'], r1['state'], got['shots'][0]['failed']) == (False, 'failed', [3]) and 'the delivered pictures of S1 are not the render of their file at the frames named' == (
        (deliver.read(run / 'film')['lacks'].get('picture origin') or {}).get('what')), ('a failed shot has no line in the delivery, or another', r1, got['shots'][0])
    said_ = str((deliver.read(run / 'film')['lacks'].get('picture origin') or {}).get('why') or '')                # the failed shot's own sentence, in the record and in the delivery
    assert got['says'] == said_ and said_.startswith('shot S1: the delivered pictures are NOT shown to be the render of its file: ') and 'names frame 9' in said_ and (
        got['says'] == json.loads((run / 'film' / 'pictureorigin.json').read_text())['says']), ('a failed shot has no sentence of its own for the delivery', got['says'], said_)
    assert r1['what'] == po.what('render') and 'no frame was rendered again' in r1['what'], r1
    run = make('scene.records', cfg=dict(picture_origin='records', picture_origin_frames={'S1': [2, 3, 4]}))
    cfg = json.loads((run / 'config.json').read_text())
    assert po.begin(run, run / 'farm', cfg, task=lambda *a, **k: tasks.append('a task at level records'), log=quiet) is None and not tasks
    got = po.collect(run, run / 'farm', cfg, came=lambda: came_.append(1) or (top / 'nowhere', None), log=quiet)
    assert got['shots'][0]['state'] == 'absent' and got['level'] == 'records' and json.loads((run / 'truth' / 'S1' / 'binding.json').read_text())['ok'] is None and not came_, got
    assert 'not a witness' in got['shots'][0]['why'] and 'not offered' not in got['shots'][0]['why'], got['shots'][0]
    print('in a scene: a record that names another frame fails the row at level render too, and the delivery carries its sentence (%s); level records as it was' % said_[:110], flush=True)
    # ... a state that lies in RUN/pictureorigin/plan.json is not taken: the row of S1 laid by hand; then a whole plan with a spec, the task's journal and three right frames
    for name, lv_ in (('the row', 'render'), ('a whole plan', 'render'), ('the row at level records', 'records')):
        run = make('scene.byhand.' + name.replace(' ', '_'), cfg=dict(picture_origin=lv_, picture_origin_frames={'S1': [2, 3, 4]}))
        cfg = json.loads((run / 'config.json').read_text())
        assert po.begin(run, run / 'farm', cfg, task=lambda *a, **k: tasks.append('a task'), log=quiet) is None and not tasks
        doc = json.loads((run / 'pictureorigin' / 'plan.json').read_text())
        d = None
        if name == 'a whole plan':
            doc = po.plan(run, None, 'render', again=True)
            d = again(doc, 'scene.byhand.again')
            (run / 'tasks').mkdir()
            (run / 'tasks' / (po.TASK + '.json')).write_text(json.dumps(dict(born=0.0)))
        doc['shots'][0].update(state='passed', frames=[2, 3, 4], why='laid by hand')
        (run / 'pictureorigin' / 'plan.json').write_text(json.dumps(doc, default=str))
        got = po.collect(run, run / 'farm', cfg, came=lambda: came_.append(1) or (d, None), log=quiet)
        r1 = json.loads((run / 'truth' / 'S1' / 'binding.json').read_text())
        assert (r1['ok'], r1['state'], r1['frames']) == (None, 'absent', []) and 'laid by hand' not in json.dumps([r1, got], default=str) and not came_, (
            'a state laid by hand in RUN/pictureorigin/plan.json was taken', name, r1)
        assert (po.NOT_OFFERED if lv_ == 'render' else 'not a witness') in r1['why'] and 'picture origin' in deliver.read(run / 'film')['lacks'], (name, r1)
        if name == 'a whole plan':
            assert po.begin(run, run / 'farm', cfg, task=lambda *a, **k: tasks.append('a task'), log=quiet) is None and not tasks, 'a plan with a spec and a journal that lie in the run were taken for a hand-out'
    print('in a scene: a row laid by hand in RUN/pictureorigin/plan.json with state "passed" (alone, at both levels; in a whole plan with a spec, a journal and right frames) is not taken: ok None', flush=True)
    # ... a value of the key that is none of its words: both calls raise as before, and the delivery says it
    run = make('scene.value', cfg=dict(picture_origin='rendr', picture_origin_frames={'S1': [2, 3, 4]}))
    cfg = json.loads((run / 'config.json').read_text())
    for fn in (po.begin, po.collect):
        try:
            fn(run, run / 'farm', cfg, log=quiet)
        except ValueError:
            continue
        raise AssertionError('%s took the value "rendr" for a level' % fn.__name__)
    line = deliver.read(run / 'film')['lacks'].get('picture origin')
    assert line and "'rendr'" in line['why'] and '"records" or "render"' in line['why'] and not (run / 'truth').exists(), ('a wrong value of the key is said nowhere in the run', line)
    print('in a scene: a value that is none of the key\'s words: the delivery says: %s (%s)' % (line['what'], line['why']), flush=True)
    sched = (tree / 'sched.py').read_text()
    i, j = sched.index('proofrun.begin(RUN, FARM'), sched.index('proofrun.collect(RUN, CFG')
    a_, b_ = sched.index('aside(pictureorigin.begin, RUN, FARM, CFG, task=code_task, log=log)'), sched.index('aside(pictureorigin.collect, RUN, FARM, CFG, log=log)')
    assert i < a_ < sched.index("stage('7-film'", i) < j < b_ and 'import pictureorigin' in sched, 'the scheduler does not hand out after the proof\'s hand-out and collect after the film'
    print('the scheduler hands out after the proof\'s hand-out and collects after the film', flush=True)
    print('PASS', flush=True)
finally:
    shutil.rmtree(top, ignore_errors=True)
