# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The site file the guide tells a person to make is one this tree's own site reader takes (a join's own test).

The guide of the one-machine path (docs/PERSONAL.md) tells a person to make site.json from the template
site/site.local.example.json with ONE `sed` line that fills in the home folder, and then to run
`python3 siteconf.py`. The template and the guide are one part's files. The keys of the group `local` are known to
the site reader only with two other parts. No part holds both, so only a join can show that the two lines of the
guide work on the tree a person gets. The test of the documents does not show it: it reads the template and lets
every key that begins with `local.` pass without asking the reader.

1. The guide has exactly one line that begins with `sed` and names the template, in a block of commands, and the
   next line of that block is `python3 siteconf.py`. The `sed` line is run as the guide writes it, by bash, with
   a made-up home folder, in a scratch folder that holds a copy of site/ (so its `> site.json` writes nothing
   into the tree). What it writes is JSON, and no value of it still holds a placeholder.
2. `python3 siteconf.py` of this tree, with that file as the site file, ends 0, says `site file ...: ok` and
   says no `c2v site settings:` message.
3. So that rows 1 and 2 mean something: the template AS IT IS is refused with the one message, for its one
   placeholder, the key `home`, and for nothing else; and the filled file with ONE made-up key more, in the group
   `local` and at the top, is refused with the one message that names the key. A reader that let an unknown key
   pass would make row 2 empty.
4. Every file of site/ has its row here: the folder holds the two templates and nothing else (a new template gets
   its row in this test). The cluster's template site/site.example.json, as it is, is refused for its
   placeholders, as tests/more/site_missing.py holds it.
5. Two rows of the documents that only a hand keeps at a join. The row `models` of docs/CONFIG.md and the row
   `models.mode` of docs/SITE.md each end with the sentence of the one-model part on what is NOT MADE (where a
   person chooses the mode, the documents say what has not been made), and the row `models` holds the words of the
   seat seam on what `pool/mkrun.py` refuses as well. Two parts write into the same cell of the same line, so a
   merge meets a conflict there, and no part's test reads these rows: a merge that takes one side loses the
   other's words in silence. Each sentence stands once in its document, at the end of its cell, and the page it
   points to is there.
6. The second line of the join's seam commit, a document sentence that only the WHOLE can say. docs/SITE.md has a
   paragraph on what `python3 siteconf.py` says of the group `local` (one part's), and it says who judges the
   VALUES of that group: node/machine.py, when a run is made (`pool/mkrun.py`) and when the machine is measured. On a
   tree that also has the check of the pool (another part's: pool/precheck.py, `tools/launch.sh POOL check`), that
   check judges them too, and a person meets it first. Neither part's tree can say so; the join adds ONE
   SENTENCE of its own, once, DIRECTLY BEHIND that part's sentence, which stays whole to its full stop (the
   paragraph goes on after it with that part's words). The sentence names ONE EDGE: where the GPU compute cache
   cannot be made the check does not measure the machine; the row holds that by reading pool/precheck.py (the one
   call of machine.refresh stands under the `else` of that `if`). A SECOND HUNK of the seam says the same edge in
   the paragraph under "One local machine" ("The check of the pool and the start of the local worker measure, where
   the GPU compute cache below `blender.gpu_cache` is there or can be made"); the row holds its place, and by
   reading pool/local.py that the job of the worker makes that folder before it starts the measuring and is
   refused where it cannot. The row holds PLACE and PROGRAM TEXT only; the
   witness of behaviour is tests/more/port_pe_check.py, part 3. On a tree without the paragraph or without the
   check the row prints "6 NOT MADE". The two are not one moment: the machine is measured at
   every start of the worker as well (pool/local.py) as by the check, and the row holds that by reading who calls
   `machine.refresh`. A tree without the paragraph, or without the check of the pool, has nothing to hold: the row
   says so and asks nothing.
7. The edge of row 6 BY BEHAVIOUR, in the one case no other test has: the GPU compute cache has no place AND the
   site file names a value of the group `local` that `python3 siteconf.py` takes and node/machine.py refuses
   (`local.gpus` with three cards). The lines of the check about the machine (pool/precheck.py, this_machine:
   what `tools/launch.sh POOL check` prints of a local machine) are asked in a process of its own, on a made-up
   site of one local machine, with a file where the folder of the cache should be: they say that the cache is
   not there and cannot be made, then "machine: not measured", and NOTHING of that value; the machine is not
   measured (machine.refresh is not called). The control in the same process: node/machine.py, asked, refuses
   that value. What is replaced in that process and so NOT shown here: the two later parts of this_machine (the
   start of the sandbox; the lines against the recorded run), and the measuring itself, which must not be
   reached. The whole command with the cache impossible, and with a value that is refused, each alone:
   tests/more/port_pe_check.py, part 3.
8. NOT MADE HERE, said in the row's own line: the same edge for the JOB OF THE LOCAL WORKER (pool/local.py: a job
   that cannot make the folder is refused and starts no measuring) by behaviour. It takes a real job of the
   backend `local` (a copy of the install with a stand-in for the measuring, the lock of the local tests):
   the fixture of tests/more/port_PR1_fill.py, which this test does not copy. Row 6 holds the order of the two
   calls and the refusing handler by reading. The row belongs to tests/more/port_PR1_fill.py: it stays
   `8 NOT MADE` in this test and never becomes `8 ok`. Where the tree's own tests/more/port_PR1_fill.py holds
   that test's row for that job (its part 5f), the line names it, as A READING of that file: nothing of it is run here.
   Where the file does not hold it, the sentence stays as it was.
   The same reading decides the last words of row 6 (a finding of the independent review): "no test of this tree makes the folder
   impossible for the job of the worker (NOT SHOWN by behaviour)" is printed only where the tree's own
   tests/more/port_PR1_fill.py does not hold part 5f; where it does, row 6 names that part, as a reading.

Rows 6 and 7 each run, whatever the other does: a row that fails says so in one line with its place in this file
(`6 FAILS at :N: ...`), and the test fails at its end and names the rows. So a change of the tree is shown by each
of the two that sees it, and the reading (row 6) is never counted for the behaviour (row 7).

Nothing is started but `sed`, the site reader, and for row 7 one Python process that loads pool/precheck.py. No
site file of a real site is read: each process gets a made-up file by name. No login is read; the template
names one by its path and the reader does not open it."""
import contextlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
import siteconf  # noqa: E402

MSG = 'c2v site settings:'
TEMPLATE = 'site/site.local.example.json'
tmp = Path(tempfile.mkdtemp(prefix='port_pa_sitefile-'))
person = tmp / 'home' / 'person'                    # the made-up home folder of a person
person.mkdir(parents=True)
ENV = {k: v for k, v in os.environ.items() if k != siteconf.ENV}
ENV['HOME'] = str(person)
conf = [sys.executable, str(tree / 'siteconf.py')]


def reader(site):
    return subprocess.run(conf, capture_output=True, text=True, env=dict(ENV, **{siteconf.ENV: str(site)}), cwd=str(tmp), timeout=120)


def refused(p, what, *words):
    said = [l for l in p.stderr.split('\n') if l.startswith(MSG)]
    assert p.returncode != 0, '%s: the site reader ended with 0; it said: %s' % (what, (p.stdout + p.stderr)[-400:])
    assert len(said) == 1 and 'Traceback' not in p.stderr, '%s: not the one message that begins "%s": %s' % (what, MSG, p.stderr[-600:])
    for w in words:
        assert w in said[0], '%s: the message does not say %r: %s' % (what, w, said[0][:800])
    return said[0]


FAILED = []


@contextlib.contextmanager
def one_row(number):
    """Rows 6 and 7: a row that fails is said in one line with its place in this file, and the row after it still runs
    (so a change of the tree is shown by every one of the two that sees it: the reading, row 6, and the behaviour,
    row 7, apart). The test fails at its end and names the rows. Rows 1 to 5 stop the test where they fail, as before."""
    try:
        yield
    except AssertionError as exc:
        mine = [str(f.lineno) for f in traceback.extract_tb(exc.__traceback__) if os.path.abspath(f.filename) == os.path.abspath(__file__)]
        FAILED.append(number)
        print('%s FAILS at :%s: %s' % (number, ' in :'.join(reversed(mine)), ' '.join(str(exc).split())[:4000]), flush=True)


# ---------------------------------------------------------------- 1. the guide's line, run as it is written
guide = (tree / 'docs' / 'PERSONAL.md').read_text()
blocks = [b.strip('\n').split('\n') for b in re.findall(r'(?ms)^```bash\n(.*?)^```', guide)]
found = [(b, i) for b in blocks for i, l in enumerate(b) if l.startswith('sed ') and TEMPLATE in l]
assert len(found) == 1, 'docs/PERSONAL.md must have exactly one `sed` line that names %s in a block of commands; found %d' % (TEMPLATE, len(found))
block, at = found[0]
line = block[at]
assert line.rstrip().endswith('> site.json'), 'the `sed` line of the guide writes site.json: %s' % line
assert at + 1 < len(block) and block[at + 1].split('#')[0].strip() == 'python3 siteconf.py', \
    'the line after the `sed` line of the guide is `python3 siteconf.py`: %s' % block[at + 1:at + 2]
work = tmp / 'work'
shutil.copytree(tree / 'site', work / 'site')
p = subprocess.run(['bash', '-c', line], capture_output=True, text=True, env=ENV, cwd=str(work), timeout=120)
assert p.returncode == 0 and not p.stderr, 'the `sed` line of the guide failed (rc %d): %s' % (p.returncode, p.stderr[-400:])
made = work / 'site.json'
assert made.is_file(), 'the `sed` line of the guide wrote no site.json'
try:
    filled = json.loads(made.read_text())
except ValueError as exc:
    raise AssertionError('what the `sed` line of the guide writes is not JSON: %s' % exc)
assert filled.get('home') == str(person), 'the `sed` line puts the home folder into `home`: %r' % (filled.get('home'),)


def values(v):
    if isinstance(v, dict):
        return [x for k, w in v.items() if k != '_doc' for x in values(w)]
    return [x for w in v for x in values(w)] if isinstance(v, list) else [v]


left = [v for v in values(filled) if isinstance(v, str) and '<' in v and '>' in v]
assert not left, 'after the `sed` line of the guide a value still holds a placeholder: %s' % left
print('1 ok: the guide has one `sed` line for %s, followed by `python3 siteconf.py`; run as written it makes a site file with no placeholder left' % TEMPLATE)

# ---------------------------------------------------------------- 2. the tree's own reader takes it
p = reader(made)
assert p.returncode == 0, ('`python3 siteconf.py` of this tree refuses the site file the guide makes from %s (rc %d): %s'
                           % (TEMPLATE, p.returncode, (p.stderr or p.stdout)[-900:]))
first = p.stdout.split('\n')[0]
assert first.startswith('site file ') and ': ok' in first and made.name in first and MSG not in p.stderr and 'Traceback' not in p.stderr, \
    '`python3 siteconf.py` ended 0 without its line `site file ...: ok`: %s' % (p.stdout + p.stderr)[-600:]
print('2 ok: `python3 siteconf.py` of this tree takes the site file the guide makes: %s' % first.replace(str(made), 'SITE'))

# ---------------------------------------------------------------- 3. the reader does refuse, so row 2 says something
said = refused(reader(tree / TEMPLATE), 'the template %s as it is' % TEMPLATE, '`home`', 'placeholder')
others = sorted(set(re.findall(r'`([a-z_.]+)`', said.split(' cannot be used: ')[-1].split('. docs/SITE.md')[0])) - {'home'})
assert not others, 'the template as it is is refused for more than its one placeholder: %s' % said[:800]
for name, change in (('local', lambda s: s['local'].update(planted_by_this_test=1)), ('top', lambda s: s.update(planted_by_this_test='x'))):
    more = json.loads(made.read_text())
    change(more)
    q = tmp / ('more-%s.json' % name)
    q.write_text(json.dumps(more))
    refused(reader(q), 'the filled file with one made-up key more (%s)' % name, 'planted_by_this_test')
print('3 ok: the template as it is is refused for `home` alone; one made-up key more, in `local` or at the top, is refused by name')

# ---------------------------------------------------------------- 4. every file of site/ has its row
names = sorted(x.name for x in (tree / 'site').iterdir())
assert names == ['site.example.json', 'site.local.example.json'], \
    'site/ holds %s: a new template gets its row in this test (filled as its guide says, through the site reader)' % names
refused(reader(tree / 'site' / 'site.example.json'), 'the template site/site.example.json as it is', 'placeholder')
print('4 ok: site/ holds the two templates and nothing else; the cluster\'s template as it is is refused for its placeholders')

# ---------------------------------------------------------------- 5. two rows that only a hand keeps at a join
NOT_MADE = ('NOT MADE: a whole scene in the mode `claude` has not been made with stand-in sessions (it stops at its first vote), '
            'and no one-model scene with real sessions')
ROWS = (('docs/CONFIG.md', '| `models` |', '. What a one-model run counts, records and says, and its limit: [ONEMODEL.md](ONEMODEL.md). ' + NOT_MADE,
         ('`pool/mkrun.py` (also with `--check-config`) refuses',)),
        ('docs/SITE.md', '| `models.mode` |', '. What a run of one tool counts, records and says, and its limit: [ONEMODEL.md](ONEMODEL.md). ' + NOT_MADE, ()))
assert (tree / 'docs' / 'ONEMODEL.md').is_file(), 'docs/ONEMODEL.md, the page the two rows point to, is not there'
for rel, start, sentence, also in ROWS:
    text = (tree / rel).read_text()
    rows = [l for l in text.split('\n') if l.startswith(start)]
    assert len(rows) == 1, '%s has %d rows that begin with %s' % (rel, len(rows), start)
    row = rows[0]
    assert text.count(sentence) == 1 and row.count(sentence) == 1, \
        ('%s, the row %s: the sentence of the one-model part on what is NOT MADE stands %d time(s) in the document and %d time(s) in the row; '
         'it stands once, in that row (a merge that takes one side of the conflict in this line loses it)' % (rel, start, text.count(sentence), row.count(sentence)))
    assert row.count(sentence + ' | ') == 1, '%s, the row %s: the sentence on what is NOT MADE ends its cell: %s' % (rel, start, row[-400:])
    for words in also:
        assert row.count(words) == 1 and row.index(words) < row.index(sentence), \
            '%s, the row %s: the words of the other part (%r) stand once in the row, before the sentence on what is NOT MADE' % (rel, start, words)
print('5 ok: the rows `models` (docs/CONFIG.md) and `models.mode` (docs/SITE.md) each end with the sentence on what is NOT MADE, once; '
      'the row `models` keeps the words on what pool/mkrun.py refuses before it')

# ---------------------------------------------------------------- part 5f of tests/more/port_PR1_fill.py, by reading (for the last words of rows 6 and 8)
FILL = tree / 'tests' / 'more' / 'port_PR1_fill.py'                # that test: read, never run by this one
fill_lines = FILL.read_text().split('\n') if FILL.is_file() else []
SAID_5F = "'the order of a job whose cache folder cannot be made (%s) was not refused with the reason'"
head_5f = [n for n, line in enumerate(fill_lines, 1) if line.startswith('# -') and ' 5f. ' in line]
said_5f = [n for n, line in enumerate(fill_lines, 1) if SAID_5F in line]
HAS_5F = len(head_5f) == 1 and len(said_5f) == 1 and head_5f[0] < said_5f[0]
# The last words of row 6 (a finding of the independent review): "no test of this tree makes the folder impossible ..." is said only where
# that is so. Where the tree's own tests/more/port_PR1_fill.py holds part 5f, the row names that part, as a reading.
LAST6 = ('no test of this tree makes the folder impossible for the job of the worker (NOT SHOWN by behaviour)' if not HAS_5F else
         'that a job of the worker which cannot make the folder is refused is not this test\'s row but PR1\'s: part 5f of the tree\'s own '
         'tests/more/port_PR1_fill.py (A READING of that file, nothing of it run here: the part begins at :%d, the words of its assertion stand at :%d)'
         % (head_5f[0], said_5f[0]))

# ---------------------------------------------------------------- 6. the seam's second line: words only the whole can say
HEAD6 = '**What `python3 siteconf.py` says of the group `local`.**'
MADE6 = ('A file with such a value is taken by `python3 siteconf.py`; `node/machine.py` refuses it when a run is made (`pool/mkrun.py`) and when the '
         'machine is measured.')
WORDS6 = ('The check of the pool (`tools/launch.sh POOL check`, `pool/precheck.py`) measures the machine and says the sentence of `node/machine.py` with '
          'what to do; where the GPU compute cache below `blender.gpu_cache` is not there and cannot be made, it says that instead, does not measure the '
          'machine and says nothing of such a value.')
with one_row('6'):
    site_md = (tree / 'docs' / 'SITE.md').read_text()
    if HEAD6 not in site_md or not (tree / 'pool' / 'precheck.py').is_file():
        print('6 NOT MADE: %s' % ('docs/SITE.md has no paragraph on what `python3 siteconf.py` says of the group `local`' if HEAD6 not in site_md
                                            else 'the tree has no check of the pool (pool/precheck.py)'))
    else:
        assert site_md.count(HEAD6) == 1, 'docs/SITE.md holds the paragraph on what `python3 siteconf.py` says of the group `local` %d times' % site_md.count(HEAD6)
        para = ' '.join(site_md[site_md.index(HEAD6):].split('\n\n', 1)[0].split())
        whole = ' '.join(site_md.split())
        assert para.count(MADE6) == 1, ('docs/SITE.md, that paragraph, holds the sentence on who judges the values when a run is made, whole and once (%r): %d '
                                        'times. If the part that owns the paragraph changed its words, the seam\'s sentence and this row are read again'
                                        % (MADE6, para.count(MADE6)))
        assert (tree / 'tools' / 'launch.sh').is_file(), 'tools/launch.sh, which the sentence names, is not there'
        assert whole.count(WORDS6) == 1 and para.count(MADE6 + ' ' + WORDS6) == 1, \
            ('docs/SITE.md, the paragraph on what `python3 siteconf.py` says of the group `local`: this tree has the check of the pool, so one sentence on that '
             'check stands, once, directly behind the sentence "... and when the machine is measured." The sentence %r stands %d time(s) in the document and '
             '%d time(s) in its place. It is the second line of the join\'s seam commit: no part\'s own tree can say it'
             % (WORDS6, whole.count(WORDS6), para.count(MADE6 + ' ' + WORDS6)))
        import ast
        measures = set()
        for q in sorted(tree.rglob('*.py')):
            rel = q.relative_to(tree)
            if rel.parts[0] in ('tests', 'docs', '.git') or '__pycache__' in rel.parts or q.is_symlink():
                continue
            text6 = q.read_text(errors='replace')
            if 'refresh' in text6 and any(isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute) and x.func.attr == 'refresh'
                                          and isinstance(x.func.value, ast.Name) and x.func.value.id == 'machine' for x in ast.walk(ast.parse(text6))):
                measures.add(str(rel))
        assert measures == {'pool/local.py', 'pool/precheck.py'}, \
            ('the two sentences say two things, "when the machine is measured" and "the check of the pool measures the machine": they are two moments while '
             'the worker\'s start (pool/local.py) measures the machine as well as the check (pool/precheck.py). The programs that call machine.refresh are now '
             '%s: read the sentences again (if the check alone measures, the second repeats the first)' % sorted(measures))
        # the edge the sentence names, held by reading: in this_machine() of pool/precheck.py the one call of machine.refresh stands under the `else`
        # of the `if bad:` that follows `warm, bad = cache_place(site)`, and that `if` says "machine: not measured"
        check6 = ast.parse((tree / 'pool' / 'precheck.py').read_text())
        funcs6 = [x for x in ast.walk(check6) if isinstance(x, ast.FunctionDef) and x.name == 'this_machine']
        assert len(funcs6) == 1, 'pool/precheck.py has %d functions this_machine: the sentence\'s words on the GPU compute cache are read again' % len(funcs6)

        def refreshes(nodes):
            return [x.lineno for n in nodes for x in ast.walk(n) if isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute) and x.func.attr == 'refresh'
                    and isinstance(x.func.value, ast.Name) and x.func.value.id == 'machine']

        places = [x for x in funcs6[0].body if isinstance(x, ast.Assign) and isinstance(x.value, ast.Call) and isinstance(x.value.func, ast.Name)
                  and x.value.func.id == 'cache_place' and isinstance(x.targets[0], ast.Tuple) and [e.id for e in x.targets[0].elts if isinstance(e, ast.Name)][-1:] == ['bad']]
        ifs = [x for x in funcs6[0].body if isinstance(x, ast.If) and isinstance(x.test, ast.Name) and x.test.id == 'bad']
        assert len(places) == 1 and len(ifs) == 1 and ifs[0].lineno > places[0].lineno, \
            ('pool/precheck.py, this_machine(): `warm, bad = cache_place(site)` (%d) and one `if bad:` after it (%d) are not there as the sentence knows them: '
             'its words on the GPU compute cache are read again' % (len(places), len(ifs)))
        said6 = [x.value for n in ifs[0].body for x in ast.walk(n) if isinstance(x, ast.Constant) and isinstance(x.value, str)]
        assert any(x.startswith('machine: not measured') for x in said6) and refreshes(ifs[0].body) == [] and len(refreshes(ifs[0].orelse)) == 1 \
            and refreshes([check6]) == refreshes(ifs[0].orelse), \
            ('pool/precheck.py, this_machine(): where the GPU compute cache cannot be made (`if bad:`, line %d) the check says "machine: not measured" and does '
             'not call machine.refresh, and its one call of machine.refresh stands under that `else`. Now: the words %s; machine.refresh under the `if` at lines '
             '%s, under the `else` at %s, in the file at %s. The sentence says "where the GPU compute cache ... cannot be made, it ... does not measure the '
             'machine": read it again' % (ifs[0].lineno, [x[:40] for x in said6], refreshes(ifs[0].body), refreshes(ifs[0].orelse), refreshes([check6])))
        # the second hunk of the seam in docs/SITE.md: the same edge in the paragraph under "One local machine", and the program text of the worker's start
        HEAD6B = 'With `backend: "local"` the workers of a pool run on this machine.'
        OLD6B = 'The check of the pool and the start of the local worker measure; a run keeps a copy (`RUN/machine.json`) and goes by it.'
        NEW6B = ('The check of the pool and the start of the local worker measure, where the GPU compute cache below `blender.gpu_cache` is there or can be made; '
                 'a run keeps a copy (`RUN/machine.json`) and goes by it.')
        assert site_md.count(HEAD6B) == 1, 'docs/SITE.md holds the paragraph of "One local machine" %d times: the seam\'s second hunk is read again' % site_md.count(HEAD6B)
        para_b = ' '.join(site_md[site_md.index(HEAD6B):].split('\n\n', 1)[0].split())
        assert whole.count(NEW6B) == 1 and para_b.count(NEW6B) == 1 and OLD6B not in whole, \
            ('docs/SITE.md, the paragraph under "One local machine": the sentence on who measures says where they measure, once (%r): it stands %d time(s) in '
             'the document and %d time(s) in its paragraph, and the sentence without those words stands %d time(s). It is the second hunk of the join\'s seam '
             'commit in docs/SITE.md' % (NEW6B, whole.count(NEW6B), para_b.count(NEW6B), whole.count(OLD6B)))
        local6 = ast.parse((tree / 'pool' / 'local.py').read_text())
        sups = [x for x in ast.walk(local6) if isinstance(x, ast.FunctionDef) and x.name == '_supervise']
        assert len(sups) == 1, 'pool/local.py has %d functions _supervise: the words on the start of the local worker are read again' % len(sups)

        def named(nodes, name):
            return [x.lineno for n in nodes for x in ast.walk(n) if isinstance(x, ast.Call) and isinstance(x.func, ast.Name) and x.func.id == name]

        tries = sorted((x for x in ast.walk(sups[0]) if isinstance(x, ast.Try) and named(x.body, '_fill_start')), key=lambda x: x.end_lineno - x.lineno)
        assert tries, 'pool/local.py, _supervise(): no `try` holds the call of _fill_start (the measuring before the worker starts): the words are read again'
        made6, fill6 = named(tries[0].body, '_mkdir'), named(tries[0].body, '_fill_start')
        refuse6 = [h.lineno for h in tries[0].handlers if isinstance(h.type, ast.Name) and h.type.id == 'Exception'
                   and any(isinstance(s, ast.Return) and isinstance(s.value, ast.Call) and isinstance(s.value.func, ast.Name) and s.value.func.id == 'refuse' for s in h.body)]
        assert len(made6) == 1 and len(fill6) == 1 and made6[0] < fill6[0] and refuse6 and named([local6], '_fill_start') == fill6, \
            ('pool/local.py, _supervise(): the job of the worker makes the folder of the GPU compute cache (one call of _mkdir) BEFORE it starts the measuring '
             '(the one call of _fill_start), in one `try` whose `except Exception` refuses the job. Now: _mkdir at lines %s, _fill_start at %s (in the file at '
             '%s), the refusing handler at %s. The paragraph says the start of the local worker measures "where the GPU compute cache ... is there or can be '
             'made": read it again' % (made6, fill6, named([local6], '_fill_start'), refuse6))
        print('6 ok: docs/SITE.md says, in one sentence that stands once and directly behind "... and when the machine is measured.", that the check of the '
              'pool (`tools/launch.sh POOL check`, pool/precheck.py) measures the machine and says the sentence of node/machine.py with what to do, and '
              'what it does where the GPU compute cache cannot be made; the machine is measured by %s; in pool/precheck.py the one call of machine.refresh '
              'stands under the `else` of the `if bad:` of the cache (line %d). The paragraph under "One local machine" says the same edge of both '
              '("... measure, where the GPU compute cache below `blender.gpu_cache` is there or can be made"), once; in pool/local.py the job of the worker '
              'makes that folder (line %d) before it starts the measuring (line %d), and a job that cannot is refused (line %d). HELD HERE BY READING ONLY: '
              'the place of the two sentences, who calls machine.refresh, where the check leaves the measuring out, the order in the worker\'s job. That the '
              'check SAYS the sentence of node/machine.py with what to do (one value: '
              '`local.gpus` [1] on a machine that shows the GPU 0) and what it says where the cache has no place ("no place for the GPU cache") is witnessed '
              'by behaviour in tests/more/port_pe_check.py, part 3, not here; %s'
              % (' and '.join(sorted(measures)), ifs[0].lineno, made6[0], fill6[0], refuse6[0], LAST6))

# ---------------------------------------------------------------- 7. the edge by behaviour: no place for the cache AND a value node/machine.py refuses
ASK7 = r'''
import json
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import c2vtree  # noqa: F401
import siteconf
import machine
import precheck
site = siteconf.site()
out = dict(backend=site.backend, gpus=site.flat.get('local.gpus'), asked=[], lines=[],
           lacks=['pool/precheck.py: ' + n for n in ('this_machine', 'cache_place', 'inside', 'against') if not hasattr(precheck, n)]
           + ['node/machine.py: ' + n for n in ('wanted', 'refresh', 'MachineError') if not hasattr(machine, n)])
if out['lacks']:
    print('ROW7 ' + json.dumps(out))
    sys.exit(0)
try:
    machine.wanted(site.flat)
    out['refuses'] = None
except machine.MachineError as exc:
    out['refuses'] = str(exc)


class Measured(Exception):
    """machine.refresh was called: the asking ends here (nothing is measured by this test)."""


def refresh(*a, **k):
    out['asked'].append('machine.refresh')
    raise Measured()


machine.refresh = refresh
precheck.inside = lambda *a, **k: iter([('LATER', 'inside')])
precheck.against = lambda *a, **k: iter([('LATER', 'against')])
try:
    for x in precheck.this_machine(site, Path(sys.argv[2]), Path(sys.argv[3]), None):
        out['lines'].append(list(x))
except Measured:
    out['asked'].append('(the asking ended there)')
print('ROW7 ' + json.dumps(out))
'''
with one_row('7'):
    got7 = None
    if not (tree / 'pool' / 'precheck.py').is_file() or 'local.gpus' not in getattr(siteconf, 'LOCAL', {}):
        print('7 NOT MADE: %s' % ('the tree has no check of the pool (pool/precheck.py)' if not (tree / 'pool' / 'precheck.py').is_file()
                                  else 'the site reader of this tree knows no key `local.gpus`'))
    else:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import _site_made  # noqa: E402
        made7 = tmp / 'site7'
        _, site7 = _site_made.write(made7, siteconf.KINDS)
        site7['backend'] = 'local'
        site7['local'] = dict(gpus=[0, 1, 2])           # three cards: a list the reader takes; node/machine.py takes 1, 2, 4 or 8
        for key, (kind, empty) in sorted(siteconf.LOCAL.items()):
            name = key.split('.', 1)[1]
            if name not in site7['local'] and (key in getattr(siteconf, 'LOCAL_NEEDED', ()) or not empty):
                assert kind in (str, int), 'the site key %s of the backend local has a type this row has no made-up value for: %s' % (key, kind)
                site7['local'][name] = str(made7 / ('made-' + name)) if kind is str else 1
        good7, edge7 = made7 / 'site-good.json', made7 / 'site-edge.json'
        good7.write_text(json.dumps(site7, indent=1))
        p = reader(good7)
        assert p.returncode == 0 and MSG not in p.stderr, \
            'row 7 needs a value of the group `local` that `python3 siteconf.py` takes (`local.gpus` with three cards): the reader said: %s' % (p.stdout + p.stderr)[-600:]
        (made7 / 'a-file').write_text('a file where a folder should be\n')
        site7['blender']['gpu_cache'] = str(made7 / 'a-file' / 'cache')
        edge7.write_text(json.dumps(site7, indent=1))
        (tmp / 'pool7').mkdir()
        p = subprocess.run([sys.executable, '-B', '-c', ASK7, str(tree), str(tmp / 'pool7'), str(tree)], capture_output=True, text=True,
                           env=dict(ENV, **{siteconf.ENV: str(edge7)}), cwd=str(tmp), timeout=300)
        got7 = [x[5:] for x in p.stdout.split('\n') if x.startswith('ROW7 ')]
        assert p.returncode == 0 and len(got7) == 1, 'row 7: the process that asks pool/precheck.py did not answer (rc %s): %s' % (p.returncode, (p.stdout + p.stderr)[-3000:])
        got7 = json.loads(got7[0])
        if got7['lacks']:
            print('7 NOT MADE: the check of this tree has not the parts this row asks: %s' % ', '.join(got7['lacks']))
            got7 = None
    if got7:
        assert got7['backend'] == 'local' and got7['gpus'] == [0, 1, 2] and got7['refuses'] and '`local.gpus`' in got7['refuses'], \
            'row 7, the control: on that site node/machine.py, asked, refuses the value of `local.gpus`: %s' % got7
        said7 = [x for x in got7['lines'] if x[0] != 'LATER']
        cache7, note7 = [x for x in said7 if x[1].startswith('GPU compute cache: ')], [x for x in said7 if x[1].startswith('machine: not measured')]
        assert len(cache7) == 1 and cache7[0][0] == 'NOT OK' and 'is not there and cannot be made' in cache7[0][1] and len(note7) == 1 and note7[0][0] == 'note' \
            and said7.index(note7[0]) == said7.index(cache7[0]) + 1, \
            'row 7: where the GPU compute cache has no place the check says so in one NOT OK line and then "machine: not measured": %s' % said7
        judged7 = [x for x in said7 if 'local.gpus' in x[1] or x[1].startswith('machine: ') and x not in note7]
        assert not judged7 and got7['asked'] == [] and len(said7) <= 4 and [x[1] for x in got7['lines'] if x[0] == 'LATER'] == ['inside', 'against'], \
            ('row 7: where the GPU compute cache has no place the check does not measure the machine and says nothing of a value of the group `local` that '
             'node/machine.py refuses. It said of the machine: %s; it asked: %s; all its lines: %s' % (judged7, got7['asked'], got7['lines']))
        print('7 ok: by behaviour, on a made-up site of one local machine whose GPU compute cache has no place AND whose `local.gpus` names three cards (the '
              'reader takes the file; node/machine.py, asked, refuses it: "%s"): the lines of the check about the machine say "%s ..." and "machine: not '
              'measured", and nothing of that value; machine.refresh is not called. Asked of pool/precheck.py this_machine in a process of its own, its two '
              'later parts (the sandbox, the recorded run) replaced: the whole command with each of the two alone is tests/more/port_pe_check.py, part 3'
              % (got7['refuses'][:90], cache7[0][1][:60]))

ROW8 = ('8 NOT MADE: the job of the local worker with a folder of the GPU compute cache that cannot be made (refused, no measuring started) is shown by '
        'behaviour by no row of this test: it takes a real job of the backend `local`, the fixture of tests/more/port_PR1_fill.py; row 6 holds the order of '
        'the two calls and the refusing handler by reading only')
if HAS_5F:
    ROW8 += ('. A READING of the tree\'s own tests/more/port_PR1_fill.py, nothing of it run here: that file holds PR1\'s row for this job, its part 5f '
             '(it begins at :%d; the words of its assertion, that such an order is refused with the reason, stand at :%d)' % (head_5f[0], said_5f[0]))
print(ROW8)
shutil.rmtree(tmp, ignore_errors=True)
if FAILED:
    sys.exit('port_pa_sitefile FAILS: row%s %s' % ('s' if len(FAILED) > 1 else '', ', '.join(FAILED)))
print('port_pa_sitefile ok: the two lines of the guide (the `sed` line, then `python3 siteconf.py`) work on this tree, and the two rows keep both parts\' words')
