# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""`python3 siteconf.py` (the verb `check`) refuses the site file of one local machine that does not name its GPUs.

docs/SITE.md: `local.gpus` is required with `backend: "local"`. node/machine.py (wanted()) refuses a file without it
when a run is made and when the machine is measured. The check of the file says it first, in the same sentence;
without that a person hears it from the first program that needs the GPUs.

1. A local site whose `local.gpus` is left out, null, an empty list or no list (0, "0", true, an object): the verb
   `check` ends with 1, prints nothing to stdout and ONE line to stderr that begins "c2v site settings:".
   Where the reader of the tree takes the file (it has no rule of its own for that value), the line is the check's:
   it names the file and holds the sentence that machine.wanted() gives for the same keys, letter for letter
   (node/machine.py is asked here, in this process), and only a file that leaves the key out is told
   "`local.gpus` is missing (the backend is `local`): " before it, the form the shared tests of the site read.
   Where the reader refuses the value itself (a tree that holds a rule of the reader for the group), the line is the
   reader's and names the key. A file that leaves the key out is refused on every tree.
2. A local site that names its GPUs as a list that is not empty is accepted with the line of an accepted file. That
   is all the check looks at: a list or a limit that node/machine.py refuses (a GPU named twice; 3, 5, 6, 7 or 9
   GPUs; an entry that is neither an index nor a UUID; more render workers than GPUs; a limit that is 0; a
   `local.frame_seconds` that is neither word) is TAKEN by `check` with the same line, and node/machine.py, asked
   here for the same keys, refuses each. The check has no rule of its own for the values of the group, and it does
   not hand them to node/machine.py (docs/SITE.md says which program refuses them, and when). The refusal is the
   verb `check`'s alone: `sh`, `digest` and `path` answer for the file without the key.
3. A site that is not local (no `backend`; `backend: "slurm"`): `check` says the one line of an accepted file, and
   neither node/machine.py nor c2vtree is loaded for it. An accepted local site loads neither as well.
4. A copy of siteconf.py laid ALONE in a folder (no c2vtree.py, no node/ beside it; tests lay such copies and start
   them with `sh` or import them). (a) `sh`, and the module imported and asked site() and made(), answer as the copy
   in the tree does, on a site that is not local, on a local site that names its GPUs and on a local site without
   `local.gpus`; no module of the tree is loaded. (b) `check`, `digest` and `path` answer as in the tree on a site
   that is not local and on a local site that names its GPUs. (c) `check` of a local site without `local.gpus` is
   refused by the copy laid alone too: it ends with 1, prints nothing to stdout and never says "ok". The refusal
   needs c2vtree.py and node/machine.py beside the file, so alone it is Python's own error, which names the module
   that is not there (docs/SITE.md says this limit); the one line is said from a tree.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
sys.path.insert(0, str(tree / 'tests' / 'more'))
import machine  # noqa: E402
import siteconf  # noqa: E402
import _site_made  # noqa: E402

tmp = Path(tempfile.mkdtemp(prefix='port_PR2_check-')).resolve()
good_path, good = _site_made.write(tmp / 'good', siteconf.KINDS)
MSG = 'c2v site settings:'
ENV = {k: v for k, v in os.environ.items() if k != siteconf.ENV}
LEFT_OUT = object()


def site_file(name, backend=None, gpus=LEFT_OUT, **more):
    """The made-up site file with this backend and this `local.gpus`. Every other key of the group that the tree
    requires (siteconf.LOCAL: may not be empty) gets a value of its type, so the file lacks nothing else. more: other
    keys of the group, as written (renders=2)."""
    site = json.loads(good_path.read_text())
    if backend is not None:
        site['backend'] = backend
    if backend == 'local':
        group = {}
        for key, (kind, empty) in siteconf.LOCAL.items():
            if key != 'local.gpus' and not empty:
                group[key.split('.', 1)[1]] = {str: str(tmp / 'made-local' / key.split('.', 1)[1]), int: 1, list: [0], dict: {}}.get(kind, '')
        if gpus is not LEFT_OUT:
            group['gpus'] = gpus
        group.update(more)
        site['local'] = group
    p = tmp / ('%s.json' % name)
    p.write_text(json.dumps(site, indent=1))
    return p


def verb(what, site, folder=tree):
    return subprocess.run([sys.executable, '-B', str(folder / 'siteconf.py'), what], capture_output=True, text=True,
                          env=dict(ENV, **{siteconf.ENV: str(site)}), cwd=str(tmp), timeout=120)


def reader_says(site):
    """(The flat keys the reader of this tree makes of the file, None), or (None, the line it refuses the file with)."""
    try:
        return siteconf.read(site), None
    except siteconf.SiteError as exc:
        return None, str(exc)


def accepted(p, site, what):
    line = 'site file %s: ok (%d keys, %d kinds of node, digest %s)\n' % (site, len(siteconf.KEYS), len(siteconf.KINDS),
                                                                         hashlib.sha256(site.read_bytes()).hexdigest()[:12])
    assert p.returncode == 0 and p.stdout == line and not p.stderr, '%s: `check` did not say the one line of an accepted file: rc %d, %s' \
        % (what, p.returncode, (p.stdout + p.stderr)[-700:])


def sentence(flat):
    """What node/machine.py says of these keys: the text of its refusal, without the name of the module."""
    try:
        machine.wanted(flat)
    except machine.MachineError as exc:
        return str(exc).split('c2v machine: ', 1)[-1]
    raise AssertionError('node/machine.py takes `local.gpus` = %r' % (flat.get('local.gpus'),))


# ---------------------------------------------------------------- 1. a local site that does not name its GPUs
own = reader = 0
for name, value in (('left out', LEFT_OUT), ('null', None), ('an empty list', []), ('0', 0), ('"0"', '0'), ('true', True), ('an object', {'0': 0})):
    site = site_file('bad-%d' % (own + reader), 'local', value)
    p = verb('check', site)
    said = [ln for ln in p.stderr.split('\n') if ln.startswith(MSG)]
    assert p.returncode == 1 and not p.stdout, '`local.gpus` %s: `check` ended with %d and printed %r; it said: %s' \
        % (name, p.returncode, p.stdout[:200], p.stderr[-600:])
    assert len(said) == 1 and 'Traceback' not in p.stderr and p.stderr.count('\n') == 1, \
        '`local.gpus` %s: not the one line that begins "%s": %s' % (name, MSG, p.stderr[-700:])
    try:
        flat, theirs = siteconf.read(site), None
    except siteconf.SiteError as exc:
        theirs = str(exc)
    if theirs is None:                              # the reader takes the file: the refusal is the check's own
        want = sentence(flat)
        assert '`local.gpus`' in want and '(found %r)' % (flat.get('local.gpus'),) in want, want
        lead = '`local.gpus` is missing (the backend is `local`): ' if value is LEFT_OUT else ''
        assert said[0].startswith('%s %s cannot be used: %s%s. ' % (MSG, site, lead, want)), \
            '`local.gpus` %s: the check does not say the sentence of node/machine.py (%r) in its place: %s' % (name, lead + want, said[0][:700])
        assert ('`local.gpus` is missing' in said[0]) == (value is LEFT_OUT), \
            '`local.gpus` %s: "is missing" is said of a key that is left out, and of no other: %s' % (name, said[0][:400])
        assert 'docs/SITE.md' in said[0] and str(tree / 'site' / 'site.example.json') in said[0], said[0][-300:]
        own += 1
    else:                                           # the reader has a rule of its own for this value: its line, and it names the key
        assert value is not LEFT_OUT or '`local.gpus` is missing' in theirs, 'a reader that refuses the key left out says "is missing": %s' % theirs[:400]
        assert said[0] == theirs and '`local.gpus`' in theirs, '`local.gpus` %s: %s' % (name, said[0][:600])
        reader += 1
print('1 ok: a local site whose `local.gpus` is left out, null, empty or no list is refused by `check` with one line '
      '(%d by the check in the sentence of node/machine.py, %d by the reader of this tree)' % (own, reader), flush=True)

# ---------------------------------------------------------------- 2. a local site that names its GPUs; the other verbs
for i, value in enumerate(([0], [0, 1], ['GPU-made-up-0000'], [3, 'GPU-made-up-0001'])):
    site = site_file('good-%d' % i, 'local', value)
    assert machine.wanted(siteconf.read(site))['gpus'] == value
    accepted(verb('check', site), site, 'a local site with `local.gpus` = %r' % (value,))
# What node/machine.py refuses and `check` takes. (name, `local.gpus`, other keys of the group, words of node/machine.py's refusal)
JUDGED = [('a GPU named twice', [0, 0], {}, '`local.gpus` names a GPU twice: [0, 0]'),
          ('a GPU named twice, by its UUID', ['GPU-made-up-0000', 'GPU-made-up-0000'], {}, '`local.gpus` names a GPU twice: ')]
JUDGED += [('%d GPUs' % n, list(range(n)), {}, 'must list 1, 2, 4 or 8 GPUs of this machine') for n in (3, 5, 6, 7, 9)]
JUDGED += [('an entry that is no index and no UUID', ['0'], {}, "(found the entry '0')"),
           ('an entry below 0', [-1], {}, '(found the entry -1)'),
           ('an entry that is `true`', [0, True], {}, '(found the entry True)'),
           ('more render workers than GPUs', [0], dict(renders=2), '`local.renders` is 2 and `local.gpus` names 1'),
           ('more render workers than GPUs, of two', [0, 1], dict(renders=3), '`local.renders` is 3 and `local.gpus` names 2'),
           ('a limit that is 0', [0], dict(sessions=0), '`local.sessions` must be a whole number above 0 (found 0)'),
           ('a `local.frame_seconds` that is neither word', [0], dict(frame_seconds='fast'), "`local.frame_seconds` must be one of")]
taken = by_reader = 0
for name, value, more, words in JUDGED:
    site = site_file('judged-%d' % (taken + by_reader), 'local', value, **more)
    p = verb('check', site)
    flat, theirs = reader_says(site)
    if theirs is None:                              # the reader takes the file: so does the check, and node/machine.py refuses it
        assert words in sentence(flat), '%s: node/machine.py refuses it in other words than %r: %s' % (name, words, sentence(flat))
        accepted(p, site, 'a local site with %s (`local.gpus` = %r%s), which node/machine.py refuses: the values of the group are not '
                          'the check\'s to judge' % (name, value, ''.join(', `local.%s` = %r' % kv for kv in more.items())))
        taken += 1
    else:                                           # the reader has a rule of its own for this value: its line, as for every verb
        assert p.returncode == 1 and not p.stdout and p.stderr == theirs + '\n', '%s: %s' % (name, (p.stdout + p.stderr)[-600:])
        by_reader += 1
bare = site_file('bare', 'local')
assert verb('check', bare).returncode == 1
for what in ('sh', 'digest', 'path'):
    p = verb(what, bare)
    assert p.returncode == 0 and p.stdout.strip() and not p.stderr, \
        'the verb `%s` of a local site without `local.gpus`: the refusal is the verb `check`\'s alone: rc %d, %s' % (what, p.returncode, p.stderr[-500:])
assert verb('path', bare).stdout.strip() == str(bare) and verb('digest', bare).stdout.strip() == hashlib.sha256(bare.read_bytes()).hexdigest()
print('2 ok: a local site that names its GPUs is accepted, also with a list or a limit that node/machine.py refuses (%d taken by `check`, '
      '%d refused by the reader of this tree); `sh`, `digest` and `path` do not ask' % (taken, by_reader), flush=True)

# ---------------------------------------------------------------- 3. a site that is not local; what is loaded
PROBE = ('import runpy, sys; sys.path.insert(0, sys.argv[1]); sys.argv = [sys.argv[1] + "/siteconf.py", "check"]; '
         'runpy.run_path(sys.argv[0], run_name="__main__"); print("LOADED %s." % " ".join(m for m in ("c2vtree", "machine") if m in sys.modules))')
for what, site in (('a site without `backend`', good_path), ('a site with `backend: "slurm"`', site_file('slurm', 'slurm')),
                   ('a local site that names its GPUs', site_file('local', 'local', [0]))):
    accepted(verb('check', site), site, what)
    p = subprocess.run([sys.executable, '-B', '-c', PROBE, str(tree)], capture_output=True, text=True, env=dict(ENV, **{siteconf.ENV: str(site)}),
                       cwd=str(tmp), timeout=120)
    assert p.returncode == 0 and not p.stderr, '%s: %s' % (what, (p.stdout + p.stderr)[-600:])
    assert p.stdout.splitlines()[-1] == 'LOADED .', '%s: `check` loaded a module of the tree: %s' % (what, p.stdout.splitlines()[-1])
p = subprocess.run([sys.executable, '-B', '-c', PROBE.replace('runpy.run_path(sys.argv[0], run_name="__main__")',
                                                               'exec("try:\\n runpy.run_path(sys.argv[0], run_name=\\"__main__\\")\\nexcept SystemExit: pass")'),
                    str(tree)], capture_output=True, text=True, env=dict(ENV, **{siteconf.ENV: str(bare)}), cwd=str(tmp), timeout=120)
assert p.returncode == 0 and p.stdout.splitlines()[-1] in ('LOADED c2vtree machine.', 'LOADED .'), (p.stdout + p.stderr)[-600:]
print('3 ok: on a site that is not local `check` says what it said and loads no module of the tree; an accepted local site loads none either '
      '(the refused one: %s)' % (p.stdout.splitlines()[-1][7:-1] or 'none, the reader refused it'), flush=True)

# ---------------------------------------------------------------- 4. a copy of siteconf.py laid alone
alone = tmp / 'alone'
alone.mkdir()
shutil.copy(tree / 'siteconf.py', alone / 'siteconf.py')
assert sorted(x.name for x in alone.iterdir()) == ['siteconf.py']
ENV = {k: v for k, v in ENV.items() if k != 'PYTHONPATH'}       # nothing beside the copy, and no other place to find the tree's modules
stamped, plain = tmp / 'run-stamped', tmp / 'run-plain'
stamped.mkdir(), plain.mkdir()
(stamped / siteconf.MADE).write_text(json.dumps(dict(backend='local', models='codex')))
ASK = ('import json, sys; sys.path.insert(0, sys.argv[1]); import siteconf; s = siteconf.site(); print(siteconf.__file__); '
       'print(json.dumps([str(s.path), s.digest, s.backend, s.models_mode, s.flat, s.shell(), siteconf.made(sys.argv[2]), siteconf.made(sys.argv[3])], '
       'sort_keys=True)); print("LOADED %s." % " ".join(m for m in ("c2vtree", "machine") if m in sys.modules))')


def asked(folder, site):
    """The module in this folder, imported and asked site() and made(): (its file, what it answered, what it loaded)."""
    p = subprocess.run([sys.executable, '-B', '-c', ASK, str(folder), str(stamped), str(plain)], capture_output=True, text=True,
                       env=dict(ENV, **{siteconf.ENV: str(site)}), cwd=str(tmp), timeout=120)
    assert p.returncode == 0 and not p.stderr and len(p.stdout.splitlines()) == 3, \
        'siteconf.py in %s, imported and asked site() and made(): rc %d, %s' % (folder, p.returncode, (p.stdout + p.stderr)[-700:])
    return p.stdout.splitlines()


SITES = (('a site without `backend`', good_path), ('a site with `backend: "slurm"`', tmp / 'slurm.json'),
         ('a local site that names its GPUs', tmp / 'local.json'), ('a local site without `local.gpus`', bare))
for what, site in SITES:                            # (a) `sh` and the import
    t, a = verb('sh', site), verb('sh', site, alone)
    assert t.returncode == 0 and t.stdout.startswith('SITE_FILE=') and not t.stderr, '%s: `sh` in the tree: %s' % (what, (t.stdout + t.stderr)[-600:])
    assert (a.returncode, a.stdout, a.stderr) == (0, t.stdout, ''), \
        '%s: `sh` of a copy of siteconf.py laid alone does not answer as the copy in the tree: rc %d, %s' % (what, a.returncode, (a.stdout + a.stderr)[-700:])
    t, a = asked(tree, site), asked(alone, site)
    assert (t[0], a[0]) == (str(tree / 'siteconf.py'), str(alone / 'siteconf.py')), (t[0], a[0])
    assert json.loads(t[1])[6:] == [dict(backend='local', models='codex'), {}] and t[2] == 'LOADED .', '%s: %s' % (what, t[1:])
    assert a[1:] == t[1:], '%s: a copy of siteconf.py laid alone, imported, does not answer site() and made() as the copy in the tree: %s' % (what, a[1:])
for what, site in SITES[:3]:                        # (b) the other verbs, where nothing is refused
    for v in ('check', 'digest', 'path'):
        t, a = verb(v, site), verb(v, site, alone)
        assert t.returncode == 0 and t.stdout and not t.stderr, '%s: `%s` in the tree: %s' % (what, v, (t.stdout + t.stderr)[-600:])
        assert (a.returncode, a.stdout, a.stderr) == (0, t.stdout, ''), \
            '%s: `%s` of a copy of siteconf.py laid alone does not answer as the copy in the tree: rc %d, %s' % (what, v, a.returncode, (a.stdout + a.stderr)[-700:])
    accepted(verb('check', site, alone), site, what + ', the copy laid alone')
p = verb('check', bare, alone)                      # (c) the refusal
flat, theirs = reader_says(bare)
assert p.returncode == 1 and p.stdout == '' and 'ok (' not in p.stderr, \
    'a local site without `local.gpus` is not refused by `check` of a copy of siteconf.py laid alone: rc %d, %s' % (p.returncode, (p.stdout + p.stderr)[-700:])
if theirs is None:                                  # the refusal is the check's own: it asks for the tree's modules, which are not there
    last = p.stderr.rstrip('\n').split('\n')[-1]
    assert last == "ModuleNotFoundError: No module named 'c2vtree'", \
        'the copy laid alone refuses, but its error does not name the module that is not there: %s' % p.stderr[-700:]
    how = 'Python\'s own error, which names the module `c2vtree`'
else:                                               # the reader refuses the file: its one line, alone as in the tree
    assert p.stderr == theirs + '\n', p.stderr[-700:]
    how = 'the reader\'s line'
print('4 ok: a copy of siteconf.py laid alone answers `sh`, an import with site() and made(), `check`, `digest` and `path` as the copy in the tree, '
      'and loads no module of the tree; `check` of a local site without `local.gpus` is refused alone too (%s)' % how, flush=True)
