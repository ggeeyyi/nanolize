# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""stamp() and made() for every pair of the two choices of a site: the backend (`slurm`, `local`) and the models
mode (`both`, `codex`, `claude`). Among them `local` and `codex`: the machine of one person with one tool.

Every site file here is made up, in a fresh folder. No login is read and nothing is started but python3.

1. A site file for each of the six pairs, accepted by this tree. A local site may need keys of its own (the group
   `local`). The test adds the keys the tree's own message calls missing, each with a value of the type that
   siteconf.LOCAL gives it, and nothing else; a tree that still refuses the file fails this test with its message.
   `siteconf.py sh` says the pair in SITE_BACKEND and SITE_MODELS (both lines, or none for `slurm` and `both`).
2. The stamp of a pool, stamp(): {} for `slurm` and `both` and for no other pair; else exactly two fields, the
   backend of the site and the mode of the site.
3. The stamp of a run, stamp(cfg): the backend of the site and the mode of the run, which is the `models` of its
   config where it has one. On a site with `both` a run may name each mode; on a site with one tool it may name
   that tool and is refused for the others. {} for `slurm` and `both` and for no other pair: on a local site a
   run of `both` has a stamp, and on a cluster a run of one tool has one.
4. Round trip. Every stamp of 2 and 3, written as a run's stamp.json, is read by made() as what was written, in
   one process without any site file; the pair with the empty stamp writes no file and made() says {}."""
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
sys.path.insert(0, str(tree / 'tests' / 'more'))
import siteconf  # noqa: E402
import _site_made  # noqa: E402

tmp = Path(tempfile.mkdtemp(prefix='port_s0_pairs-')).resolve()
good_path, good = _site_made.write(tmp / 'good', siteconf.KINDS)
MSG = 'c2v site settings:'
ENV = {k: v for k, v in os.environ.items() if k != siteconf.ENV}
BACKENDS, MODES = siteconf.BACKENDS, siteconf.MODES
assert BACKENDS == ('slurm', 'local') and MODES == ('both', 'codex', 'claude'), 'this test is written for these two backends and three modes'


def run(cmd, site, cwd=None):
    env = dict(ENV)
    if site is not None:
        env[siteconf.ENV] = str(site)
    return subprocess.run([str(c) for c in cmd], capture_output=True, text=True, env=env, cwd=str(cwd or tmp), timeout=120)


def said(p):
    return [ln for ln in p.stderr.split('\n') if ln.startswith(MSG)]


def want(backend, mode):
    """The stamp of this pair."""
    return {} if (backend, mode) == (BACKENDS[0], MODES[0]) else dict(backend=backend, models=mode)


# ---------------------------------------------------------------- 1. a site file for each pair
def site_file(backend, mode):
    site = json.loads(good_path.read_text())
    if backend != BACKENDS[0]:
        site['backend'] = backend
    if mode != MODES[0]:
        site['models']['mode'] = mode
    p = tmp / ('site-%s-%s.json' % (backend, mode))
    added = []
    for _ in range(8):
        p.write_text(json.dumps(site, indent=1))
        check = run([sys.executable, '-B', tree / 'siteconf.py', 'check'], p)
        if check.returncode == 0:
            return p, added
        missing = re.findall(r'`(local\.[A-Za-z0-9_]+)` is missing', '\n'.join(said(check)))
        missing = [k for k in missing if k in siteconf.LOCAL and k not in added]
        if backend != 'local' or not missing:
            break
        for key in missing:                         # what the tree itself asks for, by the type it gives the key
            kind = siteconf.LOCAL[key][0]
            value = {str: str(tmp / 'made-local' / key.split('.', 1)[1]), int: 1, list: ['0'], dict: {}}[kind]
            if kind is str:
                Path(value).mkdir(parents=True, exist_ok=True)
            site.setdefault('local', {})[key.split('.', 1)[1]] = value
            added.append(key)
    raise AssertionError('no site file for `%s` and `%s` that this tree accepts (keys added: %s); `check` says: %s'
                         % (backend, mode, ', '.join(added) or 'none', (check.stdout + check.stderr)[-900:]))


ASK = ('import json, sys; sys.path.insert(0, sys.argv[1]); import siteconf; s = siteconf.site(); cfg = json.loads(sys.argv[2]); '
       'print(json.dumps(dict(backend=s.backend, mode=s.models_mode, run=siteconf.models_mode(cfg), stamp=siteconf.stamp(cfg), pool=siteconf.stamp())))')


def ask(site, cfg):
    """What the site and a run with this config answer, in a process of its own (a refusal ends the process)."""
    return run([sys.executable, '-B', '-c', ASK, tree, json.dumps(cfg)], site)


sites, stamps, added = {}, [], set()
for backend in BACKENDS:
    for mode in MODES:
        sites[backend, mode], more = site_file(backend, mode)
        added.update(more)
        p = run([sys.executable, '-B', tree / 'siteconf.py', 'sh'], sites[backend, mode])
        assert p.returncode == 0 and not p.stderr, '%s and %s, sh: %s' % (backend, mode, (p.stdout + p.stderr)[-600:])
        lines = dict(ln.split('=', 1) for ln in p.stdout.splitlines())
        got = tuple((shlex.split(lines[n]) or [''])[0] if n in lines else None for n in ('SITE_BACKEND', 'SITE_MODELS'))
        assert got == ((backend, mode) if want(backend, mode) else (None, None)), \
            'a site of `%s` and `%s`: `sh` says SITE_BACKEND and SITE_MODELS as %r' % (backend, mode, got)
print('1 ok: a site file for each of the %d pairs is accepted, and `sh` says the pair (keys of the group `local` this tree asked for: %s)'
      % (len(sites), ', '.join(sorted(added)) or 'none'))

# ---------------------------------------------------------------- 2. the stamp of a pool; 3. the stamp of a run
runs = refusals = 0
for (backend, has), site in sites.items():
    for cfg in (None, {}, dict(frames=24)):         # a run that names no mode has the mode of its site
        p = ask(site, cfg)
        assert p.returncode == 0 and not p.stderr, 'a site of `%s` and `%s`, asked with %r: %s' % (backend, has, cfg, (p.stdout + p.stderr)[-600:])
        got = json.loads(p.stdout)
        assert (got['backend'], got['mode'], got['run']) == (backend, has, has), got
        assert got['pool'] == want(backend, has), \
            'the stamp of a pool on a site of `%s` and `%s` is %r, not %r' % (backend, has, got['pool'], want(backend, has))
        assert got['stamp'] == want(backend, has), \
            'the stamp of a run without `models` on a site of `%s` and `%s` is %r, not %r' % (backend, has, got['stamp'], want(backend, has))
        runs += 1
    for named in MODES:
        p = ask(site, dict(models=named))
        if has != MODES[0] and named != has:        # a run cannot use a tool its site does not have
            line = said(p)
            assert p.returncode != 0 and len(line) == 1 and 'Traceback' not in p.stderr and 'a run cannot use a tool its site does not have' in line[0], \
                'a site of `%s` and `%s`, a run that names `%s`: not refused with the one message: %s' % (backend, has, named, (p.stdout + p.stderr)[-600:])
            refusals += 1
            continue
        assert p.returncode == 0 and not p.stderr, 'a site of `%s` and `%s`, a run that names `%s`: %s' % (backend, has, named, (p.stdout + p.stderr)[-600:])
        got = json.loads(p.stdout)
        assert got['run'] == named and got['stamp'] == want(backend, named), \
            'the stamp of a run that names `%s` on a site of `%s` and `%s` is %r, not %r' % (named, backend, has, got['stamp'], want(backend, named))
        assert got['pool'] == want(backend, has), 'the stamp of the pool is the site\'s, whatever a run names: %r' % (got['pool'],)
        stamps.append(got['stamp'])
        runs += 1
    stamps.append(want(backend, has))
assert sum(1 for b in BACKENDS for m in MODES if not want(b, m)) == 1
print('2 ok: the stamp of a pool is {} for `slurm` and `both` alone; for the five other pairs it is the backend and the mode of the site')
print('3 ok: the stamp of a run has the backend of its site and the mode of the run, on every site (%d runs asked, %d refused for a tool the site lacks)'
      % (runs, refusals))

# ---------------------------------------------------------------- 4. round trip
alone = tmp / 'alone'
alone.mkdir()
shutil.copy(tree / 'siteconf.py', alone / 'siteconf.py')
folders = []
for i, stamp in enumerate(stamps):
    d = tmp / 'runs' / ('run%02d' % i)
    d.mkdir(parents=True)
    if stamp:                                       # the empty stamp writes no file
        (d / siteconf.MADE).write_text(json.dumps(stamp, indent=1, sort_keys=True))
    folders.append(str(d))
assert {(s.get('backend'), s.get('models')) for s in stamps} == {(None, None)} | {(b, m) for b in BACKENDS for m in MODES if want(b, m)}
BACK = ('import json, sys; sys.path.insert(0, sys.argv[1]); import siteconf; '
        'print(json.dumps([siteconf.made(d) for d in sys.argv[2:]] + [siteconf.made(d) for d in sys.argv[2:]])); assert len(siteconf._site) == 0')
p = run([sys.executable, '-B', '-c', BACK, alone] + folders, None, cwd=alone)
assert p.returncode == 0 and not p.stderr, 'made() of the stamps of all pairs, no site file anywhere: %s' % (p.stdout + p.stderr)[-600:]
got = json.loads(p.stdout)
assert got == stamps + stamps, 'made() does not read back what stamp() said: %r' % ([(s, g) for s, g in zip(stamps + stamps, got) if s != g][:4],)
print('4 ok: every stamp, written as a run\'s stamp.json, is read by made() as it was written (%d runs, all six pairs), with no site file' % len(stamps))
shutil.rmtree(tmp, ignore_errors=True)
