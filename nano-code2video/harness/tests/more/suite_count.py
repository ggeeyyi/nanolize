# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The documents say how many tests the suite has, and the number is the suite's own.

The suite is what tests/ckloop.sh runs when it is given no list: every tests/core/NN-*.py and every tests/more/*.py
whose name begins neither with `fixture` nor with `_`. Five places say that number for this version: README.md,
docs/QUICKSTART.md, docs/LIMITATIONS.md, the first entry of CHANGELOG.md and the release notes of the version that
VERSION names. This test counts the files, itself among them, and reads the five sentences.

1. the loop takes the suite by the two lines this test holds;
2. each of the five places says the number in its sentence, and it is the number of the files;
3. plants, on a copy that holds the documents and the names of the tests: a test more in either folder, a test
   fewer, and another number in any one of the five places are seen; a helper file more changes nothing.

What the same documents say of earlier versions (the 477 tests of v0.1.0 and their measured test time) is not read.
No session, no GPU.

    python suite_count.py TREE
"""
import re
import shutil
import sys
import tempfile
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
LOOP = ('for t in tree/tests/core/[0-9][0-9]-*.py tree/tests/more/*.py; do\n', '  case "$n" in fixture*|_*) continue;; esac\n')
PLACES = (('README.md', r'The full suite includes (\d+)\s+tests'),
          ('docs/QUICKSTART.md', r'the suite is (\d+)\s+tests'),
          ('docs/LIMITATIONS.md', r'the whole suite \((\d+)\s+tests'),
          ('CHANGELOG.md', r'The suite is (\d+)\s+tests'),
          ('docs/releases/v%s.md', r'the whole suite \((\d+)\s+tests'))
tmp = tempfile.TemporaryDirectory()


def suite(root):
    """The names the loop would run in the tree `root`, by the rule this test holds."""
    names = [p.stem for p in (root / 'tests/core').glob('[0-9][0-9]-*.py')] + [p.stem for p in (root / 'tests/more').glob('*.py')]
    return sorted(n for n in names if not n.startswith(('fixture', '_')))


def places(root):
    version = (root / 'VERSION').read_text().strip()
    return [(path % version if '%s' in path else path, rx) for path, rx in PLACES]


def check(root):
    """The number of tests of the tree `root`, after each of the five places was held to it."""
    n = len(suite(root))
    for path, rx in places(root):
        assert (root / path).is_file(), '%s is not there' % path
        got = re.findall(rx, (root / path).read_text())
        assert got, '%s does not say how many tests the suite has' % path
        assert int(got[0]) == n, '%s says %s tests; the suite has %d' % (path, got[0], n)
    return n


def copy(name):
    """A copy that holds the five documents, VERSION, and every file of the two folders of tests as an empty file."""
    root = Path(tmp.name) / name
    for d in ('tests/core', 'tests/more'):
        (root / d).mkdir(parents=True)
        for p in (tree / d).glob('*.py'):
            (root / d / p.name).write_text('')
    for path in ['VERSION'] + [p for p, _ in places(tree)]:
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(tree / path, root / path)
    return root


def planted(fn, what, word):
    """A plant: fn() holds the count against a changed copy, and must fail there (word: of the sentence it fails with)."""
    try:
        fn()
    except AssertionError as exc:
        assert word in str(exc), 'the plant (%s) fails at another place: %s' % (what, str(exc)[:400])
        return 1
    raise AssertionError('the plant is not seen: %s' % what)


# ---------------------------------------------------------------- 1. the rule is the loop's
loop = (tree / 'tests/ckloop.sh').read_text()
assert all(loop.count(x) == 1 for x in LOOP), 'tests/ckloop.sh does not take the suite by the two lines this test holds'
assert Path(__file__).stem in suite(tree), 'this test is not one of the suite'
print('1. tests/ckloop.sh takes the suite by the two lines this test holds')

# ---------------------------------------------------------------- 2. the five places
N = check(tree)
print('2. the suite has %d tests, and %s say so' % (N, ', '.join(p for p, _ in places(tree))))

# ---------------------------------------------------------------- 3. plants
assert check(copy('same')) == N
seen = 0


def more(folder, name):
    root = copy('more_%s_%s' % (folder.replace('/', '_'), name.replace('.', '_')))
    (root / folder / name).write_text('')
    return check(root)


def fewer():
    root = copy('fewer')
    (root / 'tests/more' / Path(__file__).name).unlink()
    return check(root)


def other_number(path, rx):
    root = copy('number_' + re.sub(r'\W', '_', path))
    text = (root / path).read_text()
    m = re.search(rx, text)
    (root / path).write_text(text[:m.start(1)] + str(N + 1) + text[m.end(1):])
    return check(root)


seen += planted(lambda: more('tests/more', 'zz_one_more.py'), 'a test more in tests/more', 'tests; the suite has %d' % (N + 1))
seen += planted(lambda: more('tests/core', '99-one-more.py'), 'a test more in tests/core', 'tests; the suite has %d' % (N + 1))
seen += planted(fewer, 'a test fewer', 'tests; the suite has %d' % (N - 1))
for path, rx in places(tree):
    seen += planted(lambda: other_number(path, rx), 'another number in ' + path, '%s says %d tests; the suite has %d' % (path, N + 1, N))
for folder, name in (('tests/more', '_helper_more.py'), ('tests/more', 'fixture_more.py'), ('tests/core', 'fixture_more.py'), ('tests/core', 'helper.py')):
    assert more(folder, name) == N, (folder, name)
print('3. plants seen: %d (a test more in either folder, a test fewer, another number in each of the five places); a helper file more changes nothing' % seen)
print('suite_count ok')
