# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A report is a reader and does not end; where it does not know the mode of its run it says so in one line and
claims nothing that depends on the mode.

report.py asks the stamp of its run (RUN/stamp.json, siteconf.made). The mode is NOT KNOWN to it in two cases
(onemodel.unread): the file is no stamp; or the stamp and the records of the run do not say the same (a record
the report reads anyway carries the `judged_by` of a one-model run, and the stamp names another mode or there is
none: the stamp went or was changed after the scheduler of the run started). The report then

    ends with 0 and prints everything it prints for the run;
    prints ONE line `MODE NOT KNOWN: ...`: why, and what the run's own records say about who judged;
    writes `judged_by`: {mode: "not known", why, recorded, note} at the top of report.json and nothing derived: no
    tool, no seats, no effort, no `controls_dropped`, no line `JUDGED BY ONE MODEL`;
    prints no sentence of the harness that speaks of model families: each of them (onemodel.WORDS) is put into
    words that claim neither two models nor one (onemodel.UNSAID). What the records of the run say in their own
    words (a one-model run names its model in them) is printed as the records say it, and the copies of the
    records inside report.json stay as the records are.

Cases, each a process of its own:

    both     a run of both models with a ledger (an item left because "the judges of every family still reject it
             ... (one family rejected it ...)": two kinds of sentence in ONE printed line) and a delivery record
             with the launch's waiver ("the veto needs two judge families"). Its report is made first WITHOUT a
             stamp: the sentences are printed, so the detector below is not blind. Then with each of 7 files that
             are no stamp: 0, the line once, report.json equal to the first apart from `judged_by`, and the
             printed lines equal to the first, line for line, with the sentences reworded and the one line added;
             no printed line matches the pattern of the scan (FAMILY). What "reworded" is comes from a table
             written out in this test (LITERAL: each sentence against its own expectation), never from the
             function under test.
             The question itself (onemodel.unread) is counted with EVERY call the process makes to the file
             system (_port_pm2.every): on a run nobody has asked about it makes the listed look at the stamp
             (stat and lstat of RUN/stamp.json) and no other call; asked again, and asked with records in memory
             that contradict the stamp, it makes none: the records it compares are the ones it is handed.
    codex    the same run made in a one-model mode: its records carry `judged_by` and name the model in their own
    claude   sentences. Its report with the stamp says JUDGED BY ONE MODEL once. With a file that is no stamp,
             with the stamp gone, with the stamp of the other mode and with a stamp that says both: 0, the line
             once, which says what the records say (the one model, its model, its effort), `recorded` is the
             records' `judged_by`, no line JUDGED BY ONE MODEL. With the stamp back the report is the first again.
    tree     the seven sentences are held by reading the tree (the condition of the filter): every string constant of
             every program of the tree (*.py outside tests/ and docs/, docstrings left out) that matches FAMILY is
             either a name (a key, a field: no blank in it), a sentence about a family of typefaces (FONT), a text
             of common/onemodel.py that only a run whose mode IS known can say (LIMIT, SPLIT, STRENGTH, the note of
             mark, the sentence of line), the table WORDS itself, a sentence that holds a phrase of WORDS and
             matches FAMILY no more once onemodel.unsaid has passed over it, or a sentence that says what a MODE
             is: it matches FAMILY only inside one of the two wordings "a run of both tools" and "a site with both
             tools" (OFMODE) and has no word of judging in it (CLAIM). No program of this branch has one. The
             seat seam's branch has three, found on a trial join: common/lib.py:519 (the error of
             review_effort that wants the kind of session named), common/needs.py:101 (what a session is given of
             a login file that also holds a stored API key) and common/needs.py:419 (where a session finds `rg`).
             Anything else fails here: an eighth
             sentence about model families that is added to a program must be added to WORDS and UNSAID. Each
             phrase of WORDS is found in a program, UNSAID has a sentence for each, and no sentence of UNSAID, of
             unread or of unread_line matches FAMILY.
             The filter itself (onemodel.unsaid, and onemodel.Unsaid around a stream) is held against LITERAL:
             UNSAID is that table sentence for sentence; each sentence alone and inside a line, every two kinds of
             sentence in one text in both orders (42), all seven in one text, one sentence twice, and a text of
             several lines written at once come out as written here.

The limit of the scan, which a reader of its result must know. It finds LITERALS of the programs: a sentence that
a program builds from pieces at run time, a sentence in other words than FAMILY lists ("agree" is not in it: the
tree uses that word for many other things), a text that is no Python (a role text, a kit's README, a schema) and
what a judge or an author wrote are not found, and neither are the words of records that an earlier tree wrote.
A sentence passes as one about a mode by its words alone: exactly the two wordings of OFMODE, no other word of
FAMILY, no word of CLAIM (judge, vote, ballot, agree, reject, veto, verdict, panel). "judged by both tools", "the
judges of both tools" and a sentence with one of the two wordings AND a word of judging fail. A claim about who
judged that is made beside one of the two wordings in words CLAIM does not list would pass.
And the filter passes over what is PRINTED (each text written to the report's standard output, whole): a phrase
that a program printed in two pieces would pass.

The start of a scheduler is not a reader: it refuses a file that is no stamp in one line with 78
(tests/more/port_pm2_start.py). Where another part of the tree adds its own word about a stamp it cannot read to
the report (a field `stamp_error`, lines of its own), the comparison line for line leaves those lines to that
part's test and holds only that none of them matches FAMILY; the last line says how many they were.

No session, no Blender.   python3 port_pm2_report.py TREE"""
import ast
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'core'))
import _port_pm2 as P  # noqa: E402

FAMILY = re.compile(r'famil|both models|cross-model|two models|between models|either model|each model|other model|all models|every model|'
                    r'both tools|two tools|either tool|codex and claude|claude and codex', re.I)
FONT = ('"font" must name a family of', 'a family of `~/assets/fonts/`')      # a family of typefaces
OFMODE = re.compile(r'\ba (?:run of|site with) both tools\b')      # the two wordings that say what the mode `both` is: a kind of run, a kind of site
CLAIM = re.compile(r'judg|\bvot(?:e|es|ed|ing)\b|ballot|agree|reject|veto|verdict|panel', re.I)      # a word of judging: with one, a sentence is no sentence about a mode
KNOWN = ('LIMIT', 'SPLIT', 'STRENGTH', 'mark', 'line')      # of common/onemodel.py: the constants and functions that speak for a run whose mode is known
SHAPES = (b'{', b'[]', b'', json.dumps(dict(backend='local')).encode(), json.dumps(dict(backend='local', models='codex', more=1)).encode(),
          json.dumps(dict(backend='local', models='gpt')).encode(), json.dumps(dict(backend='cloud', models='both')).encode())
KEYS = ['mode', 'note', 'recorded', 'why']
MINE = 'MODE NOT KNOWN: '
ONE = 'JUDGED BY ONE MODEL'
# What a report that does not know the mode of its run says in place of each sentence about model families: written out
# HERE, pair by pair, and not taken from the function under test. A filter that put one sentence in the place of another, or
# that reworded only the first kind of sentence it met in a text, agrees with itself; it does not agree with this table.
LITERAL = (
    ('by judges of both model families', 'by judges of both seat groups (mode not known)'),
    ('the judges of every family', 'the judges of every seat group (mode not known)'),
    ('one family rejected it', 'one seat group rejected it (mode not known)'),
    ('no family passed the controls', 'no seat group passed the controls (mode not known)'),
    ('no family with answers in both orders', 'no seat group with answers in both orders (mode not known)'),
    ('a majority of one family rejects it', 'a majority of one seat group rejects it (mode not known)'),
    ('the veto needs two judge families', 'the veto needs two seat groups of judges (mode not known)'),
)


def literal(text):
    """`text` as a report that does not know the mode must print it, by the table of this test."""
    for old, new in LITERAL:
        text = text.replace(old, new)
    return text


def filtered(onemodel):
    """The filter (onemodel.unsaid, and onemodel.Unsaid around a stream) against the table of this test: each sentence
    alone and inside a line; every two kinds of sentence in ONE text, in both orders; all seven in one text; one
    sentence twice; a text of several lines written at once. Returns how many texts were held."""
    import io
    assert [old for old, _ in onemodel.WORDS] == [old for old, _ in LITERAL], 'the sentences about model families are not the seven this test has written out'
    texts = []
    for old, new in LITERAL:
        texts += [(old, new), ('S1b: %s in the delivered version; no round was left' % old, 'S1b: %s in the delivered version; no round was left' % new),
                  ('%s, and again: %s.' % (old, old), '%s, and again: %s.' % (new, new))]
    for i, (a, x) in enumerate(LITERAL):
        for j, (b, y) in enumerate(LITERAL):
            if i != j:
                texts.append(('%s; %s.' % (a, b), '%s; %s.' % (x, y)))
    texts.append((' / '.join(old for old, _ in LITERAL), ' / '.join(new for _, new in LITERAL)))
    texts.append(('\n'.join('line %d: %s' % (i, old) for i, (old, _) in enumerate(LITERAL)) + '\n', '\n'.join('line %d: %s' % (i, new) for i, (_, new) in enumerate(LITERAL)) + '\n'))
    for text, want in texts:
        assert not FAMILY.search(want) and want == literal(text), (text, want)
        got = onemodel.unsaid(text)
        assert got == want, 'the filter of a report that does not know the mode gives\n  %r\nfor\n  %r\nand not\n  %r' % (got, text, want)
        buf = io.StringIO()
        onemodel.Unsaid(buf).write(text)
        assert buf.getvalue() == want, 'written through onemodel.Unsaid:\n  %r\nfor\n  %r\nand not\n  %r' % (buf.getvalue(), text, want)
    for text in ('', 'a finding of a judge: the left hand joins through a slit', 'two seat groups', 'JUDGED BY ONE MODEL: codex'):
        assert onemodel.unsaid(text) == text == literal(text)
    return len(texts)


# ---------------------------------------------------------------- the tree is read for the sentences
def literals(path):
    """(line, text, where) of every string constant of a program that is no docstring. where: the name of the
    function or of the module-level assignment it stands in ('' elsewhere)."""
    t = ast.parse(path.read_text())
    docs, where = set(), {}
    for node in ast.walk(t):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)) and node.body and isinstance(node.body[0], ast.Expr) \
                and isinstance(node.body[0].value, ast.Constant) and isinstance(node.body[0].value.value, str):
            docs.add(id(node.body[0].value))
    for top in t.body:
        name = top.name if isinstance(top, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)) else \
            top.targets[0].id if isinstance(top, ast.Assign) and isinstance(top.targets[0], ast.Name) else ''
        for node in ast.walk(top):
            where[id(node)] = name
    return [(n.lineno, n.value, where.get(id(n), '')) for n in ast.walk(t) if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs]


def kind(rel, text, where, onemodel):
    """What a literal that matches FAMILY is (see the top): name, font, known, table, said:<i>, mode, or '' for a
    sentence about model families that the filter does not know."""
    olds = [old for old, _ in onemodel.WORDS]
    if re.fullmatch(r'[A-Za-z0-9_]+', text):
        return 'name'
    if rel == 'common/onemodel.py':
        return 'table' if text in olds and where == 'WORDS' else 'known' if where in KNOWN else ''
    if any(f in text for f in FONT):
        return 'font'
    held = [i for i, old in enumerate(olds) if old in text]
    if held and not FAMILY.search(onemodel.unsaid(text)):
        return 'said:%d' % held[0]
    return 'mode' if OFMODE.search(text) and not FAMILY.search(OFMODE.sub(' ', text)) and not CLAIM.search(text) else ''


def scan(tree):
    sys.path.insert(0, str(tree))
    import c2vtree  # noqa: F401
    import onemodel
    assert len(onemodel.UNSAID) == len(onemodel.WORDS) == 7 and not any(FAMILY.search(x) for x in onemodel.UNSAID), onemodel.UNSAID
    assert all('(mode not known)' in x for x in onemodel.UNSAID), onemodel.UNSAID
    assert tuple(onemodel.UNSAID) == tuple(new for _, new in LITERAL), 'UNSAID is not, sentence for sentence, what this test has written out: %s' % (onemodel.UNSAID,)
    for old, _ in onemodel.WORDS:
        assert FAMILY.search(old), 'the scan would not find the sentence %r of WORDS' % old
    assert kind('checks/x.py', 'both model families agree on the element', '', onemodel) == '', 'the scan knows a sentence nobody listed'
    assert kind('common/onemodel.py', 'whether both models judged', 'unread_line', onemodel) == '', 'a text of the unknown mode may speak of both models'
    for said in ('review_effort: a run of both tools has two kinds of session that review: say which (codex or claude)',
                 'the one of a site with both tools is a file of the Codex package, which a Claude session is not shown'):
        assert kind('common/x.py', said, '', onemodel) == 'mode', 'the scan does not know %r as a sentence about a mode' % said
    for said in ('the element was judged by both tools', 'the judges of both tools', 'seen by both tools',      # no wording of a mode
                 'a run of both tools was judged by each of them', 'in a run of both tools every seat agreed',      # the wording AND a claim about judging
                 'a site with both tools: the veto holds', 'the panel of a run of both tools', 'a run of both tools voted twice',
                 'in a run of both tools the judges of both tools reject it', 'a run of both tools: by judges of both model families',
                 'a site with both tools and two models that say the same',      # the wording AND another word of the pattern
                 'runs with both tools', 'a pool of both tools', 'a run of two tools'):      # another wording
        assert kind('checks/x.py', said, '', onemodel) == '', 'the scan passes %r as a sentence about a mode' % said
    files = sorted(p for p in tree.rglob('*.py') if p.relative_to(tree).parts[0] not in ('tests', 'docs') and '__pycache__' not in p.parts
                   and not any(x.startswith('.') for x in p.relative_to(tree).parts))
    assert len(files) > 100, 'the programs of the tree were not found: %d files' % len(files)
    kinds, bad = {}, []
    for p in files:
        rel = str(p.relative_to(tree))
        if not FAMILY.search(p.read_text()):
            continue
        for line, text, where in literals(p):
            if FAMILY.search(text):
                k = kind(rel, text, where, onemodel)
                kinds.setdefault(k, []).append('%s:%d' % (rel, line))
                if not k:
                    bad.append('%s:%d: %r' % (rel, line, text[:200]))
    assert not bad, ('%d sentence(s) of the programs speak of model families and are not in onemodel.WORDS (a report that does not know the mode '
                     'of its run would print them as they are): add each to WORDS and UNSAID\n  %s' % (len(bad), '\n  '.join(bad)))
    for i, (old, _) in enumerate(onemodel.WORDS):
        assert kinds.get('said:%d' % i), 'no program says the sentence %r of WORDS any more: the table holds a sentence the tree has not' % old
    assert len(kinds.get('table', [])) == len(onemodel.WORDS), kinds.get('table')
    return dict(files=len(files), found=sum(len(v) for v in kinds.values()), said=sum(len(v) for k, v in kinds.items() if k.startswith('said')),
                texts=filtered(onemodel), **{k: len(kinds.get(k, [])) for k in ('name', 'font', 'known', 'table', 'mode')})


if len(sys.argv) < 3:
    tree = Path(sys.argv[1]).resolve()
    got = P.each(__file__, tree, ('both', 'codex', 'claude'))
    seen = scan(tree)
    print('  [tree] %d programs read; %d literals match the pattern: %d sentences that hold a phrase of WORDS, the table itself (%d), %d names, '
          '%d about a family of typefaces, %d texts of onemodel for a run whose mode is known, %d that only name the mode of a run or a site ("a run of '
          'both tools")' % (seen['files'], seen['found'], seen['said'], seen['table'], seen['name'], seen['font'], seen['known'], seen['mode']), flush=True)
    assert got['both']['shapes'] == len(SHAPES) and got['codex']['events'] == got['claude']['events'] == 4 and got['both']['calls'] == [2, 0], got
    assert got['both']['reworded'] >= 2 and got['codex']['kept'] == got['claude']['kept'] == 2, got
    others = sum(got[c]['others'] for c in got)
    print('port_pm2_report ok: report.py goes on and ends with 0 on %d files that are no stamp in a run of both and, in the modes codex and claude, '
          'on %d stamps that are not what the records of the run say (a file that is no stamp, the stamp gone, the other mode, both); it prints ONE '
          'line MODE NOT KNOWN and writes `mode`: '
          '"not known" with what the records say and nothing derived; %d sentence(s) of a run of both that speak of model families are printed in '
          'words that claim neither two models nor one, and a one-model sentence of a record is printed as the record says it; with the stamp back '
          'the report is what it was; the question makes 2 calls to the file system on a run nobody asked about (the look at the stamp) and none '
          'after, also with a record in memory that contradicts the stamp. What the filter says is held against %d texts written out in this test (each '
          'sentence, every two kinds in one text, all seven, one twice, several lines at once), and %d line(s) of the report hold two kinds of sentence. '
          'The filter is held by a scan of %d programs: %d literals speak of families, each a name, a typeface, a text '
          'of a known mode, the table, a sentence that only names the mode of a run or a site (%d), or a sentence the filter rewords (%d). Limit: '
          'literals of *.py only, printed whole. Lines of other parts '
          'of the tree about a stamp they cannot read: %d (left to their tests; none matches the pattern). Before its stamp is changed, %s'
          % (len(SHAPES), got['codex']['events'], got['both']['reworded'], seen['texts'], got['both']['two'], seen['files'], seen['found'], seen['mode'], seen['said'], others,
             P.bound_all(got)))
    sys.exit(0)

MODE = sys.argv[2]
from fixture import *  # noqa: E402,F401,F403
import closure  # noqa: E402
import deliver  # noqa: E402
import onemodel  # noqa: E402
import siteconf  # noqa: E402

CFG = dict(res=[256, 144], frames=9, fable=True, view_s=1)
write(run / 'config.json', CFG)
lib.C.CFG = None
BOUND = P.bound(tree, root, run, MODE)                # (one tool: config and stamp of a run pool/mkrun.py makes on a site of that tool, P.site_fixture; both: no stamp)
out = dict(stood=P.seam(lib), others=0)
s = module()                                          # the scheduler of this run: it owns the run, as lib.stage asks
one = MODE if MODE != 'both' else None
STAMP = (run / siteconf.MADE).read_bytes() if one else None
quiet = lambda *a, **k: None

# the records of the run, made by the programs: a stage record the report reads, a ledger with an item that is left, a delivery record with the launch's waiver
lib.stage('3-look', lambda: dict(votes=dict(a=2, b=1)))
it = closure.add(run, 'pilot', 'S1', 'hand', 'the left hand: the thumb joins through a slit', version='S1a')
closure.settle(run, it['id'], 'left', 'closure', 'the judges of every family still reject it in the delivered version S1b (one family rejected it in S1a); no round was left')      # (two kinds of sentence in ONE line of the report)
write(run / 'preflight.json', dict(profile='lean', accept_off=['revise_close'], off=dict(revise_close=onemodel.words('the veto needs two judge families'))))
deliver.lack('missing', 'a subtitle', where=run / 'film')
assert deliver.last(0, quiet, where=run / 'film', what='film') == 0
by = P.marked(lib.read_json(run / 'stage' / '3-look.json')['judged_by'], one) if one else None
assert one or not P.found(lib.read_json(run / 'stage' / '3-look.json')) and not P.found(lib.read_json(run / 'film' / 'delivery.json'))
env = dict(os.environ, C2V_SITE=str(root / 'no' / 'site.json'))


def report():
    """report.py on the run as it is now: (its printed lines, report.json). It never ends otherwise than with 0."""
    p = subprocess.run([sys.executable, str(tree / 'report.py'), str(run)], capture_output=True, text=True, timeout=120, env=env, cwd=str(root))
    assert p.returncode == 0 and 'c2v site settings' not in p.stderr and 'Traceback' not in p.stderr, 'report.py ended with %s, or asked for a site file:\n%s\n%s' % (
        p.returncode, p.stdout[-800:], p.stderr[-1500:])
    return p.stdout.split('\n'), json.loads((run / 'report.json').read_text())


def unknown(lines, rep, recorded):
    """The report says once that it does not know the mode, records it, and derives nothing: the one line."""
    mine = [x for x in lines if x.startswith(MINE)]
    assert len(mine) == 1, 'the report does not say once that the mode is not known:\n' + '\n'.join(lines[:12])
    got = rep['judged_by']
    assert sorted(got) == KEYS and got['mode'] == onemodel.NOT_KNOWN == 'not known' and got['recorded'] == recorded, got
    assert not FAMILY.search(got['note']) and not FAMILY.search(got['why']) and ' '.join(got['why'].split()) in mine[0], got
    assert 'controls_dropped' not in rep and 'tool' not in rep and not any(ONE in x or 'CONTROLS' in x for x in lines), [x[:80] for x in lines[:12]]
    assert 'goes on and says nothing that depends on the mode' in mine[0] and 'whether one tool or two judged this run is not said here' in mine[0], mine[0]
    hits = [x for x in lines if FAMILY.search(x)]
    assert not hits, 'a report that does not know the mode of its run printed a sentence about model families:\n  %s' % '\n  '.join(hits)
    return mine[0]


def others(want, lines, rep):
    """The printed lines are `want` and the one line; where another part of the tree says its own word about the
    stamp (`stamp_error`, `models` or `backend` at the top of report.json), its lines are left to its test: counted,
    and none speaks of families."""
    rest = [x for x in lines if not x.startswith(MINE)]
    if not {'stamp_error', 'models', 'backend'} & (set(rep) | set(first)):
        assert rest == want, 'the report on an unknown mode does not print what it prints otherwise:\n%s' % '\n'.join(
            '  - %s\n  + %s' % (a[:160], b[:160]) for a, b in zip(want, rest) if a != b)
        return 0
    extra = [x for x in rest if x not in want] + [x for x in want if x not in rest]
    assert not any(FAMILY.search(x) for x in extra), extra
    return len(extra)


first_lines, first = report()
if not one:
    # ============================================================ a run of both models: files that are no stamp
    said = [x for x in first_lines if any(old in x for old, _ in onemodel.WORDS)]
    assert len(said) >= 2 and any(onemodel.WORDS[1][0] in x for x in said) and any(onemodel.WORDS[6][0] in x for x in said), first_lines
    assert all(FAMILY.search(x) for x in said) and 'judged_by' not in first and not any(x.startswith(MINE) for x in first_lines)
    assert any(sum(old in x for old, _ in LITERAL) >= 2 for x in said), 'no line of the report holds two kinds of sentence about model families: %s' % said
    want = [literal(x) for x in first_lines]        # (by the table of this test, not by the function under test)
    assert sum(a != b for a, b in zip(want, first_lines)) == len(said) and not any(FAMILY.search(x) for x in want), want
    assert any('the judges of every seat group (mode not known) still reject it in the delivered version S1b (one seat group rejected it (mode not known) in S1a)' in x
               for x in want), want
    for raw in SHAPES:
        (run / siteconf.MADE).write_bytes(raw)
        lines, rep = report()
        line = unknown(lines, rep, None)
        assert 'none says who judged' in line and siteconf.MADE in line, line
        assert {k: v for k, v in rep.items() if k not in ('judged_by', 'stamp_error')} == first, 'report.json differs in more than `judged_by`'
        out['others'] += others(want, lines, rep)
        after = lines.index(line) - [i for i, x in enumerate(lines) if 'two seat groups of judges (mode not known)' in x][-1]
        assert after == 1 or (after > 1 and 'stamp_error' in rep), 'the line does not stand after what the delivery record says, before the numbers'
    (run / siteconf.MADE).unlink()
    lines, rep = report()
    assert (lines, rep) == (first_lines, first), 'the report of the run of both is not what it was once the file is gone'
    # the question itself: every call to the file system it makes
    recs = [lib.read_json(run / 'stage' / '3-look.json'), deliver.read(run / 'film'), None, {}, [1], 'x']
    marked = recs + [dict(judged_by=dict(mode='codex', model='m', effort='high'))]
    fresh = root / 'nobody_asked'
    fresh.mkdir()
    P.every()
    P.calls()
    assert onemodel.unread(fresh, recs) == {}
    look = P.calls()
    assert look == [('stat', str(fresh / siteconf.MADE)), ('lstat', str(fresh / siteconf.MADE))], 'onemodel.unread made other calls to the file system than the look at the stamp: %s' % look
    assert onemodel.unread(fresh, recs) == {} and onemodel.unread(fresh) == {}
    lost = onemodel.unread(fresh, marked)
    later = P.calls()
    assert later == [], 'onemodel.unread asked the file system for the records it compares: %s' % later
    assert lost['judged_by']['mode'] == 'not known' and lost['judged_by']['recorded'] == marked[-1]['judged_by'] and 'names no one-model mode' in lost['judged_by']['why'], lost
    out.update(shapes=len(SHAPES), reworded=len(said), calls=[len(look), len(later)], two=sum(sum(old in x for old, _ in LITERAL) >= 2 for x in said))
    print('both: %d files that are no stamp: 0, the line once, %d sentence(s) about model families reworded, report.json equal apart from `judged_by`'
          % (len(SHAPES), len(said)), flush=True)
else:
    # ============================================================ a one-model run: the records say who judged
    NAME = P.NAMES[one]
    told = [x for x in first_lines if x.startswith(ONE)]
    assert len(told) == 1 and first['judged_by'] == by and not any(x.startswith(MINE) for x in first_lines), first_lines[:8]
    kept = [x for x in first_lines if 'the %s judges of both panels still reject it' % NAME in x or 'the veto needs two panels of judges' in x]
    assert len(kept) == 2, 'the records of the one-model run do not name the model in their sentences: %s' % first_lines
    other = [m for m in onemodel.TOOLS if m != one][0]
    effort = by['effort'] or by['effort_from']
    events = (('a file that is no stamp', b'{"models": ', siteconf.MADE),
              ('the stamp gone', None, 'names no one-model mode'),
              ('the stamp of the other mode', json.dumps(dict(backend='slurm', models=other), sort_keys=True).encode(), 'says the models mode "%s"' % other),
              ('a stamp that says both', json.dumps(dict(backend='local', models='both'), sort_keys=True).encode(), 'names no one-model mode'))
    want = [x for x in first_lines if not x.startswith(ONE)]
    for what, raw, word in events:
        if raw is None:
            (run / siteconf.MADE).unlink()
        else:
            (run / siteconf.MADE).write_bytes(raw)
        lines, rep = report()
        line = unknown(lines, rep, by)
        assert word in line and 'their `judged_by` says one model, %s (model %s; review effort %s)' % (NAME, by['model'] or 'not recorded', effort) in line, (what, line)
        assert what == events[0][0] or 'a record of the run says it was judged by one model, "%s"' % one in line, (what, line)
        assert all(x in lines for x in kept), 'a sentence of a record of the run is not printed as the record says it (%s)' % what
        assert {k: v for k, v in rep.items() if k not in ('judged_by', 'stamp_error', 'backend', 'models')} == \
            {k: v for k, v in first.items() if k not in ('judged_by', 'backend', 'models')}, 'report.json differs in more than `judged_by` (%s)' % what
        assert rep['look']['judged_by'] == by and rep['delivery']['judged_by'] == by, 'a copy of a record in report.json is not as the record is'
        out['others'] += others(want, lines, rep)
    (run / siteconf.MADE).write_bytes(STAMP)
    lines, rep = report()
    assert (lines, rep) == (first_lines, first), 'the report is not what it was once the stamp is back'
    out.update(events=len(events), kept=len(kept))
    print('%s: %d stamps that are not what the records say (%s): 0, the line once with what the records say, no line JUDGED BY ONE MODEL; the '
          'records\' own sentences are printed as they are; the stamp back: the first report again' % (one, len(events), ', '.join(e[0] for e in events)), flush=True)
line, out['bound'] = P.bound_said(MODE, BOUND)      # how the runs bound by hand in this mode came by config and stamp, said in a line
print(line, flush=True)
print('OUT ' + json.dumps(out, sort_keys=True))
