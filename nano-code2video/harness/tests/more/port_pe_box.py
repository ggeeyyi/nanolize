# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""`tools/launch.sh POOL check` starts the sandbox the sessions of a pool will run in, with a REAL bubblewrap, and says
what that sandbox does (pool/precheck.py). tests/more/port_pe_check.py asks the same lines of a stand-in.

The bubblewrap. The first of these that can make a sandbox where this test runs: `tools.bwrap` of the site file
in force; the one inside the Codex package as the tree's own sandbox shows it (~/codex/codex-resources/bwrap:
tests/ck.sh runs a test inside that sandbox, which hides the first); `bwrap` of the PATH. Where none of them can
make a sandbox, this test ENDS WITH AN ERROR and the words NOT MADE: it is never counted as passed.

It is run in two ways, and a report of this test names both. In the loop of the tree's tests (tests/ck.sh) it
runs inside the sandbox of the tests and takes the bubblewrap inside the Codex package: a real one, started
inside another. Outside that sandbox, directly on a machine, the bubblewrap is the one the site file of that
machine names, which is the one its sessions get:

    C2V_SITE=SITE.json python3 -B tests/more/port_pe_box.py TREE      (in a job on a node; python3 3.8 or newer, git)

Everything else is a stand-in: a site file of made-up values (_site_made.py), programs named blender, ffmpeg,
codex and claude that say a version, an nvidia-smi and a benchmark answer for node/machine.py, logins that hold
no secret. The pools, their frozen installs, node/box.sh and node/machine.py are the tree's own. No session, no
Blender, no model.

Where the pools and the made-up home are. A real sandbox hides /tmp and /home whatever a site file says, and on
the backend `local` a tree may lay a new /dev over the machine's (the fence of the GPUs' device files), which
takes /dev/shm away as well. Whether `home` and `box.hide` of a site file hide shows only at a place that is
none of these, and a test can write to no such place: in the sandbox of the tests everything else is read-only.
So this test makes one. It starts itself once more inside ONE MORE sandbox of the same real bubblewrap (the
layer), which shows the whole machine as it is and, at a new name at the top of the file system (PLACE), one
folder of this test's temporary folder. The pools and the made-up home are folders below PLACE; every case below
runs inside the layer, so the sandbox a `check` starts there is one sandbox deeper than on a machine. Nothing of
this test is kept in /dev/shm. Where the layer cannot be started, or no real bubblewrap makes a sandbox inside
it, this test ENDS WITH AN ERROR and the words NOT MADE.

1. No choice in the site file: `check` does not start bubblewrap at all.
2. `models.mode: codex` on the cluster backend, no key of Claude Code in the site file: bubblewrap is started once
   and the line says that the sandbox of a session starts.
3. `models.mode: claude`, no key of the Codex CLI in the site file: bubblewrap is started once, and the line says
   what node/box.sh of the install says when this test starts it the same way: ok when that ends with 0, else
   NOT OK with bubblewrap's own last words and what to do. Which of the two it is, is a fact of node/box.sh and
   is printed.
4. A folder the sandbox must show is gone (`blender.dir`): NOT OK with bubblewrap's words, which name the folder.
5. `backend: local` with `models.mode: codex`: the one start of the sandbox answers every question of the check.
   The made-up home, which holds a file, is not visible inside; a pool that no folder of `box.hide` covers IS
   visible, and the check refuses that with what to do; with `box.hide` over it the pool is not visible and
   every line is ok.
6. `backend: local` in the other two modes. With both tools every line is ok and both CLIs answer from inside.
   With `models.mode: claude` and no key of the Codex CLI the check says what node/box.sh of the install does
   when this test starts it the same way, as in 3: every line ok and the Claude CLI answers from inside and
   nothing is asked of Codex, or one NOT OK with bubblewrap's words.
7. The shell of the caller holds BOX_RO, BOX_KIT and BOX_PROOF, each naming something that is not there, and
   C2V_ASSETS_ALLOWED: the real sandbox of the check starts as before and every line is the same. (node/box.sh
   reads these names; the start of a session gives it none of the caller's: pool/precheck.py.) With BOX_ASSETS,
   which a session has from the shell that started `supply`, the real sandbox starts, the line about the
   library names that folder and says where its name came from, and every other line is the same.
8. A library that would show a session what the sandbox hides. node/box.sh shows whatever folder BOX_ASSETS names:
   a sandbox started with the made-up home, the folder above the home and the pools, the pool, or the root of
   the machine as its library lists the home's file, the home and the pools, the pool's files, the machine's
   top level at ~/assets (this test starts each and looks). The check says NOT OK for each, in one line that
   names the folder with every link followed and what it is or holds, and does not say that the home and the
   pool cannot be seen: a note says why. A link to the home is followed. A relative name is NOT OK ("give an
   absolute path"). A folder inside the home is ok: the line says that a session can read that folder and
   nothing above it, and a sandbox started with it lists that folder's one file.
9. A pool whose site file names its login through a link to a folder, where the file is a link into another
   folder, and which hides a second folder (`box.hide`): a sandbox started with the folder of the name, the
   folder the real file lies in, the hidden folder or the one above it as its library lists the login's name,
   the hidden file, the hidden folder at ~/assets, and the check says NOT OK for each; a library inside the
   hidden folder is ok and a sandbox lists only its file. (The login is this test's own stand-in.)
10. A pool whose site file names a hidden folder through a relative link above it (PLACE/kept-by-link/inner, where
   kept-by-link is a link to kept-real beside it). Over this name the real bubblewrap starts, and a sandbox
   lists nothing in the folder by either name. A sandbox started with the folder by its real path, by the site
   file's name, or with the folder above it as its library lists the hidden file or the folder at ~/assets, and
   the check says NOT OK for each; a library inside the hidden folder is ok. (Over an ABSOLUTE link in such a
   name the real bubblewrap of this round started no sandbox at all, as an independent review of this part measured, and
   the check says NOT OK for a sandbox that does not start: this test has no case for it.)
So the real bubblewrap is started for each models mode on each backend that starts it: codex (2, 5), claude (3, 6),
both (6; on the cluster backend a pool of both tools chose nothing and starts none: 1).

The key `local.gpus`: as in tests/more/port_pe_check.py, the one line that tells the site reader of the key is put
into the copy under test where the tree does not have it yet, and the last line says so. Only in a tree without
pool/local.py: a tree that has the backend of one machine and lacks the key fails, with the name of the key."""
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
tmp = tempfile.TemporaryDirectory()
root = Path(tmp.name).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
sys.path.insert(0, str(tree / 'tests' / 'more'))
import machine  # noqa: E402
import precheck  # noqa: E402
import siteconf  # noqa: E402
import _site_made  # noqa: E402


PLACE, INSIDE = '/port-pe-box', 'PORT_PE_BOX_INSIDE'             # the place of this test's own, and how its second start is told (the top says why)
layer_began = os.environ.pop(INSIDE, None)
if layer_began:
    Path(layer_began).write_text('')                             # inside the layer: its first act is to say so to the one that started it


# ---------------------------------------------------------------- a real bubblewrap
def boxes(prog):
    """Whether this program makes a sandbox of the kind node/box.sh asks for, here."""
    try:
        return subprocess.run([prog, '--ro-bind', '/', '/', '--dev-bind', '/dev', '/dev', '--proc', '/proc', '--tmpfs', '/tmp', '--tmpfs', '/home',
                               '--unshare-pid', '--unshare-ipc', '--die-with-parent', 'true'], capture_output=True, timeout=120).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


found = []
try:
    found.append(('`tools.bwrap` of the site file in force', siteconf.site().bwrap))
except SystemExit:
    pass                                                         # no site file here: the other two places are asked
found.append(('the bubblewrap inside the Codex package, as the tree\'s own sandbox shows it', os.path.expanduser('~/codex/codex-resources/bwrap')))
found.append(('`bwrap` of the PATH', shutil.which('bwrap') or ''))
real = [(what, prog) for what, prog in found if prog and os.path.isfile(prog) and boxes(prog)]
if not real:
    sys.exit('port_pe_box NOT MADE: no bubblewrap that can make a sandbox here (asked: %s). This test needs a real one; run it where '
             'there is one: `python3 tests/more/port_pe_box.py TREE` in a job on a node' % '; '.join(what for what, prog in found))
WHICH, REAL = real[0]

# ---------------------------------------------------------------- a place of this test's own (the top says why)
if not layer_began:
    # The layer: the top of the file system as it is, entry by entry (a folder with all that is mounted below it, a
    # link as a link), and the folder `world` of this test's temporary folder as PLACE. A folder this user cannot
    # enter and a plain file at the top are left out: nothing here needs them. The test then runs inside it.
    assert not os.path.lexists(PLACE), 'this machine has %s already: the test would lay its own folder over it' % PLACE
    world = root / 'world'
    world.mkdir()
    layer = [REAL]
    for name in sorted(os.listdir('/')):
        p = '/' + name
        if os.path.islink(p):
            layer += ['--symlink', os.readlink(p), p]
        elif os.path.isdir(p) and os.access(p, os.R_OK | os.X_OK):
            layer += ['--dev-bind', p, p]
    layer += ['--bind', str(world), PLACE, '--die-with-parent', sys.executable, '-B', os.path.abspath(__file__), str(tree)]
    sys.stdout.flush()
    rc = subprocess.run(layer, env=dict(os.environ, **{INSIDE: str(root / 'began')})).returncode
    began = (root / 'began').exists()
    tmp.cleanup()
    if not began:
        sys.exit('port_pe_box NOT MADE: the sandbox this test runs in could not be started (rc %s; %s; its words are above). '
                 'This test needs it for a place that no sandbox hides by itself: see its top' % (rc, WHICH))
    sys.exit(rc)
place = Path(PLACE)                                              # not below /tmp, /home or /dev: see the top
assert place.is_dir() and os.path.realpath(PLACE) == PLACE and not os.listdir(PLACE), 'the place of this test is not as the layer made it'

for d in ('bin', 'tmp', 'facts'):
    (root / d).mkdir()
facts = root / 'facts'
(root / 'bin' / 'python3').write_text('#!/bin/sh\nexec %s "$@"\n' % sys.executable)
(root / 'bin' / 'python3').chmod(0o755)
env = {k: v for k, v in os.environ.items() if not k.startswith(('PILOT_', 'SUPPLY_', 'BOX_'))}
env.update(PATH='%s:%s' % (root / 'bin', env.get('PATH', '/usr/bin:/bin')), SUPPLY_DRY='1', PYTHONDONTWRITEBYTECODE='1',
           GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_SYSTEM='/dev/null', TMPDIR=str(root / 'tmp'))
env.pop('CUDA_VISIBLE_DEVICES', None)
env.pop(siteconf.ENV, None)                                      # every pool below reads the site file of its own install


def run(*cmd, ok=True, more=None, cwd=None):
    p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, env=dict(env, **(more or {})), timeout=600, cwd=cwd)
    assert ok is None or (p.returncode == 0) == ok, '%s\nrc %s\n%s\n%s' % (' '.join(map(str, cmd)), p.returncode, p.stdout[-4000:], p.stderr[-3000:])
    return p


def script(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    path.chmod(0o755)


def started():
    """How often bubblewrap was started since this was last asked."""
    f = facts / 'started'
    n = len(f.read_text().splitlines()) if f.exists() else 0
    f.write_text('')
    return n


try:
    # ------------------------------------------------------------ the stand-in machine around the real bubblewrap
    site_dir = root / 'site'
    _, base = _site_made.write(site_dir, siteconf.KINDS)
    base['home'] = str(place / 'home')                             # the person's home: not below /home, so the box must hide it itself
    (place / 'home').mkdir()
    (place / 'home' / 'a-file-of-the-person').write_text('x\n')
    script(site_dir / 'made-tools' / 'bwrap', '#!/bin/sh\necho bwrap >> %s/started\nexec %s "$@"\n' % (facts, REAL))
    UUID = 'GPU-0a1b2c3d-0000-4000-8000-000000000000'
    script(root / 'bin' / 'nvidia-smi', '#!/bin/sh\necho "0, %s, NVIDIA H100 80GB HBM3, 81559, 4, 535.216.03"\n' % UUID)
    bench = dict(per_sample_s=machine.REFERENCE['per_sample_s'], fixed_s=0.4, first_s=305.0, rounds=[[3.9, 21.4]], devices=['NVIDIA H100 80GB HBM3'],
                 blender='4.5.3 LTS', took_s=82.0, at=round(time.time(), 1))
    (facts / 'bench').write_text(json.dumps(bench))
    # Inside a real sandbox nothing of /tmp is there: what these programs say is in them. The benchmark of
    # node/machine.py is started outside the sandbox and is answered from a file.
    script(site_dir / 'made-blender' / 'blender', """#!/bin/sh
case "$*" in
  *--python-expr*)
    out=$(printf '%s\\n' "$*" | sed -n "s/.*machine\\.in_blender('\\([^']*\\)').*/\\1/p")
    [ -z "${{CUDA_CACHE_PATH:-}}" ] || echo kernel > "$CUDA_CACHE_PATH/kernel"
    cat {0}/bench > "$out";;
  --version) echo 'Blender 4.5.3 LTS';;
  *) echo 'C2V cuda NVIDIA H100 80GB HBM3';;
esac
""".format(facts))
    script(site_dir / 'made-blender' / siteconf.BLENDER_PY, '#!/bin/sh\necho 1.26.4\n')
    script(site_dir / 'made-tools' / 'ffmpeg', '#!/bin/sh\necho "ffmpeg version 7.0.2-static Copyright (c) 2000-2024 the FFmpeg developers"\n')
    script(site_dir / 'made-codex' / 'bin' / 'codex', '#!/bin/sh\necho "codex-cli 0.77.0"\n')
    script(site_dir / 'made-tools' / 'claude', '#!/bin/sh\necho "2.1.0 (Claude Code)"\n')
    far = int(time.time()) + 30 * 86400                          # logins that hold no secret: every token is the word stand-in
    mid = base64.urlsafe_b64encode(json.dumps(dict(exp=far, stand_in=True)).encode()).decode().rstrip('=')
    codex_login = json.dumps(dict(stand_in=True, tokens=dict(id_token='stand-in', access_token='stand-in.%s.stand-in' % mid, refresh_token='stand-in-r')))
    (site_dir / 'made-logins' / 'codex' / 'auth.json').write_text(codex_login)
    (site_dir / 'made-logins' / 'claude' / '.credentials.json').write_text(json.dumps(dict(stand_in=True, claudeAiOauth=dict(
        accessToken='stand-in-a', refreshToken='stand-in-r', expiresAt=far * 1000))))

    # ------------------------------------------------------------ the install, and one pool for each site file
    src = root / 'c2v' / 'exp' / 'inst'
    shutil.copytree(tree, src, ignore=shutil.ignore_patterns('tests', '__pycache__', '.git', 'site.json', 'forbidden_patterns.txt'))
    (root / 'c2v' / 'assets').mkdir()
    for name in ('tools/launch.sh', 'node/box.sh', 'node/head.sh', 'pool/mkrun.py', 'pool/supply.py', 'kit/timeleft'):
        os.chmod(src / name, 0o755)
    KNOWS = 'local.gpus' in siteconf.LOCAL
    if not KNOWS:                                                # see the top
        # Only a tree without the backend of one machine: there the branch that adds the key cannot be in it. A tree that
        # has the backend and lacks the key is a fault of that tree, and this test must not cover it.
        assert not (tree / 'pool' / 'local.py').exists(), ('this tree has the backend of one machine (pool/local.py), and its site reader does not '
                                                          'know the key `local.gpus`, which node/machine.py demands: the key is missing in siteconf.LOCAL')
        reader = (src / 'siteconf.py').read_text()
        assert reader.count('\nLOCAL = {}\n') == 1
        (src / 'siteconf.py').write_text(reader.replace('\nLOCAL = {}\n', "\nLOCAL = {}\nLOCAL['local.gpus'] = (list, False)\n"))
    LOCAL = {'backend': 'local', 'local.gpus': [0]}
    if 'local.state' in siteconf.LOCAL:
        LOCAL['local.state'] = str(root / 'c2v' / 'state')
    run('git', 'init', '-q', src)
    for a in (('add', '-A'), ('commit', '-q', '-m', 'the install')):
        run('git', '-C', src, '-c', 'user.name=test', '-c', 'user.email=test@example.invalid', '-c', 'core.fileMode=true', *a)
    launch = src / 'tools' / 'launch.sh'

    def pool_of(name, choice, where=None):
        """A pool (below `where`, or below the folder of the install's pools) whose site file is the made-up one plus
        `choice`; a site of one tool leaves the keys of the other tool out. (pool, its install)"""
        content = json.loads(json.dumps(base))
        for key, value in choice.items():
            group, _, k = key.partition('.')
            if k:
                content.setdefault(group, {})[k] = value
            else:
                content[group] = value
        for key in siteconf.unused_keys(content['models'].get('mode')):
            group, _, k = key.partition('.')
            del content[group][k]
        f = site_dir / (name + '.json')
        f.write_text(json.dumps(content, indent=1))
        pool = (where or root / 'c2v' / 'exp' / 'runs') / name
        pool.parent.mkdir(parents=True, exist_ok=True)
        run(launch, pool, 'init', more={siteconf.ENV: str(f)})
        return pool, (pool / 'install').resolve()

    def check(pool, ok=None):
        p = run(launch, pool, 'check', ok=ok)
        assert 'Traceback' not in p.stdout + p.stderr, p.stdout + p.stderr
        assert not list((pool / 'log').glob('check-*')) if (pool / 'log').exists() else True, 'the folder of the start is still in the pool'
        return p

    def one(p, first):
        got = [x for x in p.stdout.splitlines() if x.startswith(first)]
        assert len(got) == 1, 'wanted one line that begins %r, got %d\n%s' % (first, len(got), p.stdout)
        return got[0]

    def direct(inst):
        """node/box.sh of an install, started as the check starts it: with `true`, an empty home and no login.
        (whether it ended with 0, the last line it said)"""
        d = Path(tempfile.mkdtemp(dir=str(root / 'tmp')))
        for name in ('work', 'home', 'cache'):
            (d / name).mkdir()
        q = run('bash', inst / 'node' / 'box.sh', d / 'work', d / 'home', d / 'cache', 'true', ok=None)
        return q.returncode == 0, ([x.strip() for x in (q.stderr or q.stdout).splitlines() if x.strip()] or ['it said nothing'])[-1]

    bwrap = site_dir / 'made-tools' / 'bwrap'
    START = 'the sandbox of a session starts on this machine (node/box.sh of the install, bubblewrap %s, models %s); the nodes start the same one'
    NOSTART = 'NOT OK the sandbox of a session does not start (node/box.sh of the install, bubblewrap %s, models %s): %s. What to do: '

    # ------------------------------------------------------------ 1. no choice
    pool, inst = pool_of('plain', {})
    assert direct(inst)[0], 'the sandbox of the made-up site starts with this bubblewrap: the cases below are about the check'
    started()
    p = check(pool, ok=True)
    assert started() == 0 and 'sandbox of a session' not in p.stdout, 'a pool without a choice: no start, no line\n' + p.stdout
    assert not (pool / 'log').exists() or not list((pool / 'log').iterdir()), 'the check of a pool without a choice writes nothing into it'
    print('1 ok: with no choice in the site file `check` does not start bubblewrap')

    # ------------------------------------------------------------ 2. Codex only, on the cluster backend
    pool, inst = pool_of('codexonly', {'models.mode': 'codex'})
    assert 'claude' not in json.loads((inst / 'site.json').read_text())['tools'], 'the site file of this pool has no key of Claude Code'
    started()
    p = check(pool, ok=True)
    assert started() == 1 and one(p, 'ok     ' + START % (bwrap, 'codex')), p.stdout
    print('2 ok: a Codex-only site on the cluster backend: one start of the real sandbox, and it starts')

    # ------------------------------------------------------------ 4. a folder the sandbox must show is gone
    os.rename(site_dir / 'made-blender', site_dir / 'blender.aside')
    p = check(pool, ok=False)
    bad = one(p, 'NOT OK the sandbox of a session does not start')
    assert str(site_dir / 'made-blender') in bad.split('What to do: ')[0] and 'bwrap' in bad.split('What to do: ')[0], 'bubblewrap\'s own words name the folder\n' + bad
    assert 'every folder and program the site file names' in bad and started() == 1
    os.rename(site_dir / 'blender.aside', site_dir / 'made-blender')
    print('4 ok: a folder the sandbox must show is gone: NOT OK with the words of bubblewrap (%s)' % bad.split('): ', 1)[1].split('. What to do: ')[0])

    # ------------------------------------------------------------ 3. Claude only, on the cluster backend
    pool, inst = pool_of('claudeonly', {'models.mode': 'claude'})
    assert 'codex_package' not in json.loads((inst / 'site.json').read_text())['tools'], 'the site file of this pool has no key of the Codex CLI'
    box_ok, words = direct(inst)
    started()
    p = check(pool, ok=box_ok)
    assert started() == 1
    if box_ok:
        assert one(p, 'ok     ' + START % (bwrap, 'claude')), p.stdout
    else:
        bad = one(p, NOSTART % (bwrap, 'claude', words[:240]))
        assert 'user namespaces' in bad and 'Codex' not in bad and len([x for x in p.stdout.splitlines() if x.startswith('NOT OK')]) == 1, p.stdout
    print('3 ok: a Claude-only site on the cluster backend: one start of the real sandbox; %s'
          % ('it starts' if box_ok else 'node/box.sh of this tree does NOT start for it (%s) and the check says so with NOT OK' % words))

    # ------------------------------------------------------------ 5. one machine: what the real sandbox hides
    pool, inst = pool_of('open', dict(LOCAL, **{'models.mode': 'codex'}), where=place / 'runs')
    started()
    p = check(pool, ok=False)                                    # no folder of `box.hide` covers the pool, and it is not below /home or /tmp
    assert started() == 1, 'the one start of the sandbox answers every question'
    bad = [x for x in p.stdout.splitlines() if x.startswith('NOT OK')]
    assert len(bad) == 1 and bad[0].startswith('NOT OK the pool %s can be seen from inside the sandbox' % pool) and 'box.hide' in bad[0], p.stdout
    assert one(p, 'ok     the sandbox starts (bubblewrap %s)' % bwrap)
    assert one(p, 'ok     inside the sandbox /home holds only the session\'s own home and your home %s is not visible' % (place / 'home')), \
        'the box hides the folder `home` of the site file, which holds a file and is not below /home\n' + p.stdout
    pool, inst = pool_of('hidden', dict(LOCAL, **{'models.mode': 'codex', 'box.hide': [str(place / 'runs')]}), where=place / 'runs')
    started()
    p = check(pool, ok=True)
    assert started() == 1 and not [x for x in p.stdout.splitlines() if x.startswith('NOT OK')], p.stdout
    for first in ('ok     the sandbox starts (bubblewrap %s)' % bwrap, 'ok     inside the sandbox /home holds only the session\'s own home',
                  'ok     the pool cannot be seen from inside the sandbox', 'ok     Blender 4.5.3 LTS at %s' % (site_dir / 'made-blender'),
                  "ok     Blender's own Python (%s) has numpy 1.26.4" % siteconf.BLENDER_PY, 'ok     Cycles finds 1 CUDA device: NVIDIA H100 80GB HBM3',
                  'ok     ffmpeg version 7.0.2-static', 'ok     the codex CLI runs inside the sandbox: codex-cli 0.77.0',
                  'ok     machine: GPU 0: NVIDIA H100 80GB HBM3'):
        one(p, first)
    assert (pool / machine.FILE).is_file()
    print('5 ok: one machine: the real sandbox hides the home of the site file, shows a pool that `box.hide` does not cover (refused), and '
          'hides it with `box.hide`; Blender, ffmpeg and the CLI answer from inside')

    # ------------------------------------------------------------ 6. one machine, the other two models modes
    hide = {'box.hide': [str(place / 'runs')]}
    pool, inst = pool_of('hidden-both', dict(LOCAL, **hide), where=place / 'runs')
    started()
    p = check(pool, ok=True)
    assert started() == 1 and not [x for x in p.stdout.splitlines() if x.startswith('NOT OK')], p.stdout
    for first in ('ok     the sandbox starts (bubblewrap %s)' % bwrap, 'ok     the pool cannot be seen from inside the sandbox',
                  'ok     the codex CLI runs inside the sandbox: codex-cli 0.77.0', 'ok     the claude CLI runs inside the sandbox: 2.1.0 (Claude Code)'):
        one(p, first)
    pool, inst = pool_of('hidden-claude', dict(LOCAL, **dict(hide, **{'models.mode': 'claude'})), where=place / 'runs')
    assert 'codex_package' not in json.loads((inst / 'site.json').read_text())['tools'], 'the site file of this pool has no key of the Codex CLI'
    box_ok, words = direct(inst)
    started()
    p = check(pool, ok=box_ok)
    assert started() == 1
    bad = [x for x in p.stdout.splitlines() if x.startswith('NOT OK')]
    if box_ok:
        assert not bad and 'the codex CLI' not in p.stdout, p.stdout
        for first in ('ok     the sandbox starts (bubblewrap %s)' % bwrap, 'ok     the pool cannot be seen from inside the sandbox',
                      'ok     the claude CLI runs inside the sandbox: 2.1.0 (Claude Code)'):
            one(p, first)
    else:
        assert len(bad) == 1 and bad[0].startswith('NOT OK the sandbox does not start (bubblewrap %s, node/box.sh): %s. What to do: ' % (bwrap, words[:240])) \
            and 'Blender, ffmpeg and the CLI were not looked at' in bad[0] and 'the claude CLI' not in p.stdout, p.stdout
    print('6 ok: one machine in the other two modes: with both tools every line is ok and both CLIs answer from inside; with Claude Code alone %s'
          % ('the sandbox starts and the Claude CLI answers from inside' if box_ok else
             'node/box.sh of this tree does NOT start (%s) and the check says so with NOT OK' % words))

    # ------------------------------------------------------------ 7. what the caller's shell holds under the names node/box.sh reads
    steady = lambda text: re.sub(r'\d+(\.\d+)?', 'N', text)
    pool, inst = pool_of('hidden-env', dict(LOCAL, **dict(hide, **{'models.mode': 'codex'})), where=place / 'runs')
    check(pool, ok=True)                                         # the first check of a pool measures the machine; the next ones keep that
    said = steady(check(pool, ok=True).stdout)
    lies = {'BOX_RO': '%s:x' % (place / 'not-there'), 'BOX_KIT': str(place / 'not-there-kit'), 'BOX_PROOF': str(place / 'not-there-proof'), 'C2V_ASSETS_ALLOWED': '1'}
    assert sorted(lies) == sorted(precheck.BOX_NAMES) and precheck.BOX_KEPT == 'BOX_ASSETS'
    for name, lie in list(lies.items()) + [(None, None)]:
        started()
        p = run(launch, pool, 'check', more=lies if name is None else {name: lie})
        assert started() == 1 and steady(p.stdout) == said, 'with %s in the caller\'s shell the check starts another sandbox, or says other lines\n%s' % (name or 'all four', p.stdout)
        assert not list((pool / 'log').glob('check-*')), 'the folder of the start is still in the pool'
    other = place / 'another-library'                              # the one name a session has from the shell that started `supply`
    other.mkdir()
    (other / 'a-file').write_text('x')
    about = lambda q: [x for x in q.stdout.splitlines() if 'library of external material' in x]
    rest = lambda q: steady('\n'.join(x for x in q.stdout.splitlines() if 'library of external material' not in x))
    hands = 'a session gets the value of the shell that starts `supply`'
    usual = check(pool, ok=True)
    assert len(about(usual)) == 1 and about(usual)[0].endswith(', the folder beside the install (this shell has no BOX_ASSETS; %s)' % hands), about(usual)
    started()
    p = run(launch, pool, 'check', more={'BOX_ASSETS': str(other)})
    assert started() == 1 and about(p) == ['ok     library of external material as the sandbox will see it: %s, from BOX_ASSETS of this shell; %s' % (other, hands)], p.stdout
    assert rest(p) == rest(usual), 'BOX_ASSETS changes the line about the library and no other\n%s' % p.stdout
    print('7 ok: with BOX_RO, BOX_KIT, BOX_PROOF or C2V_ASSETS_ALLOWED set to a lie in the caller\'s shell, each alone and all at once, the real sandbox of the '
          'check starts and every line is the same; with BOX_ASSETS the real sandbox starts, the line about the library names that folder and says it is '
          'BOX_ASSETS of this shell, and every other line is the same')

    # ------------------------------------------------------------ 8. a library that would show a session what the sandbox hides
    def listed(value):
        """What a sandbox of this install lists at ~/assets when it is started, as a session's is, with BOX_ASSETS=value."""
        d = Path(tempfile.mkdtemp(dir=str(root / 'tmp')))
        for name in ('work', 'home', 'cache'):
            (d / name).mkdir()
        return run('bash', inst / 'node' / 'box.sh', d / 'work', d / 'home', d / 'cache', 'ls', '-A', siteconf.HOME + '/assets', more={'BOX_ASSETS': str(value)}).stdout.split()

    home_dir, login_dir = place / 'home', site_dir / 'made-logins' / 'codex'
    SAFE = ("ok     inside the sandbox /home holds only the session's own home and your home %s is not visible" % home_dir,
            'ok     the pool cannot be seen from inside the sandbox (a session reaches only its own folder of it)')
    UNSAID = 'note   that your home %s and the pool cannot be seen from inside the sandbox is not said here: ' % home_dir
    plain = lambda q: steady('\n'.join(x for x in q.stdout.splitlines() if 'library of external material' not in x and x not in SAFE and not x.startswith(UNSAID)))
    assert [x for x in usual.stdout.splitlines() if x in SAFE] == list(SAFE) and UNSAID not in usual.stdout, usual.stdout
    LOGIN = 'the folder of the Codex CLI login (`logins.codex` of site.json)'
    SHUT = 'a hidden folder (`box.hide` of site.json)'
    EVERY = ': every session could read it as ~/assets, and the sandbox is there to hide it. What to do: '
    TODO = 'name a folder that holds the material and nothing else (it may lie inside your home), or unset BOX_ASSETS to use the folder beside the install; ' + hands
    link = place / 'link-to-home'
    link.symlink_to(home_dir)
    bared = ((home_dir, home_dir, 'is your home', 'a-file-of-the-person'),       # (BOX_ASSETS, with every link followed, what it is or holds, a name a sandbox lists there)
             (place, place, 'holds your home %s and holds the pool %s and holds %s %s' % (home_dir, pool, SHUT, place / 'runs'), 'home'),
             (pool, pool, 'is the pool', 'install.json'),
             ('/', '/', 'holds your home %s and holds %s %s and holds the pool %s and holds %s %s' % (home_dir, LOGIN, login_dir, pool, SHUT, place / 'runs'), 'etc'),
             (link, home_dir, 'is your home', 'a-file-of-the-person'))
    for value, folder, what, name in bared:
        assert name in listed(value), 'a sandbox started with BOX_ASSETS=%s does not list %s at ~/assets: %s' % (value, name, listed(value))
        started()
        p = run(launch, pool, 'check', ok=False, more={'BOX_ASSETS': str(value)})
        assert started() == 1 and not list((pool / 'log').glob('check-*')), 'the real sandbox of the check starts once, and its folder is removed'
        bad = [x for x in p.stdout.splitlines() if x.startswith('NOT OK')]
        assert bad == ['NOT OK library of external material as the sandbox will see it: %s, from BOX_ASSETS of this shell, %s%s%s' % (folder, what, EVERY, TODO)], \
            'BOX_ASSETS=%s\n%s' % (value, p.stdout)
        assert not [x for x in p.stdout.splitlines() if x in SAFE] and 'is not visible' not in p.stdout and 'cannot be seen from inside the sandbox (' not in p.stdout, \
            'with a library that shows the home or the pool the check still says that they cannot be seen (BOX_ASSETS=%s)\n%s' % (value, p.stdout)
        assert [x for x in p.stdout.splitlines() if x.startswith(UNSAID)] == [
            UNSAID + 'with %s as its library a session could read as ~/assets what the sandbox hides (the line about the library above)' % folder], p.stdout
        assert plain(p) == plain(usual), 'BOX_ASSETS=%s changes another line\n%s' % (value, p.stdout)
    link.unlink()
    p = run(launch, pool, 'check', ok=False, more={'BOX_ASSETS': 'another-library'}, cwd=str(place))
    assert [x for x in p.stdout.splitlines() if x.startswith('NOT OK')] == [
        'NOT OK library of external material as the sandbox will see it: BOX_ASSETS of this shell is the relative path another-library: this check reads it as %s, a session '
        'reads it from the folder of its worker. What to do: give an absolute path, or unset BOX_ASSETS to use the folder beside the install; %s' % (other, hands)], p.stdout
    assert not [x for x in p.stdout.splitlines() if x in SAFE] and len([x for x in p.stdout.splitlines() if x.startswith(UNSAID) and 'is a relative path' in x]) == 1 \
        and plain(p) == plain(usual), p.stdout
    mine = home_dir / 'library-of-mine'
    mine.mkdir()
    (mine / 'a-file').write_text('x')
    assert listed(mine) == ['a-file'], 'a sandbox started with a folder inside the home as its library lists that folder: %s' % listed(mine)
    started()
    p = run(launch, pool, 'check', more={'BOX_ASSETS': str(mine)})
    assert started() == 1 and about(p) == ['ok     library of external material as the sandbox will see it: %s, from BOX_ASSETS of this shell; %s; it lies inside your home: a session '
                                           'can read that folder and nothing above it' % (mine, hands)], p.stdout
    assert [x for x in p.stdout.splitlines() if x in SAFE] == list(SAFE) and not [x for x in p.stdout.splitlines() if x.startswith(UNSAID)] and rest(p) == rest(usual), p.stdout
    shutil.rmtree(str(mine))
    print('8 ok: a real sandbox started with the home, the folder above the home and the pools, the pool, / or a link to the home as its library lists them at '
          '~/assets; the check says NOT OK for each with the folder and what it is or holds, and does not say that the home and the pool cannot be seen; a '
          'relative name is NOT OK; a folder inside the home is ok and said as that, and a sandbox started with it lists that folder only')

    # ------------------------------------------------------------ 9. a login behind links, and a second hidden folder
    vault, held, by_link, shut = place / 'vault', place / 'login-held', place / 'login-by-link', place / 'keep' / 'shut'
    for d in (vault, held, shut / 'inner-lib'):
        d.mkdir(parents=True)
    (vault / 'auth.json').write_text(codex_login)                # this test's own stand-in, as above
    (held / 'auth.json').symlink_to(vault / 'auth.json')
    by_link.symlink_to(held)
    for f in (shut / 'a-hidden-file', shut / 'inner-lib' / 'a-file'):
        f.write_text('x')
    pool, inst = pool_of('hidden-link', dict(LOCAL, **{'models.mode': 'codex', 'box.hide': [str(place / 'runs'), str(shut)],
                                                       'logins.codex': str(by_link / 'auth.json')}), where=place / 'runs')
    check(pool, ok=True)
    usual = check(pool, ok=True)
    assert [x for x in usual.stdout.splitlines() if x in SAFE] == list(SAFE) and 'stand-in' not in usual.stdout, usual.stdout
    LINKED = 'the folder the Codex CLI login is a link into (`logins.codex` of site.json)'
    for value, folder, what, name in ((held, held, 'is ' + LOGIN, 'auth.json'), (by_link, held, 'is ' + LOGIN, 'auth.json'), (vault, vault, 'is ' + LINKED, 'auth.json'),
                                      (shut, shut, 'is ' + SHUT, 'a-hidden-file'), (shut.parent, shut.parent, 'holds %s %s' % (SHUT, shut), 'shut')):
        assert name in listed(value), 'a sandbox started with BOX_ASSETS=%s does not list %s at ~/assets: %s' % (value, name, listed(value))
        started()
        p = run(launch, pool, 'check', ok=False, more={'BOX_ASSETS': str(value)})
        assert started() == 1 and not list((pool / 'log').glob('check-*'))
        assert [x for x in p.stdout.splitlines() if x.startswith('NOT OK')] == [
            'NOT OK library of external material as the sandbox will see it: %s, from BOX_ASSETS of this shell, %s%s%s' % (folder, what, EVERY, TODO)], \
            'BOX_ASSETS=%s\n%s' % (value, p.stdout)
        assert not [x for x in p.stdout.splitlines() if x in SAFE] and len([x for x in p.stdout.splitlines() if x.startswith(UNSAID)]) == 1 and plain(p) == plain(usual), p.stdout
    assert listed(shut / 'inner-lib') == ['a-file']
    started()
    p = run(launch, pool, 'check', more={'BOX_ASSETS': str(shut / 'inner-lib')})
    assert started() == 1 and about(p) == ['ok     library of external material as the sandbox will see it: %s, from BOX_ASSETS of this shell; %s' % (shut / 'inner-lib', hands)], p.stdout
    assert [x for x in p.stdout.splitlines() if x in SAFE] == list(SAFE) and rest(p) == rest(usual), p.stdout
    print('9 ok: a login named through a link whose file is a link into another folder, and a second folder of `box.hide`: a real sandbox started with the folder '
          'of the name, the link to it, the folder the real file lies in, the hidden folder or the one above it lists them at ~/assets, and the check says NOT OK '
          'for each; a library inside the hidden folder is ok and a sandbox lists only its file')

    # ------------------------------------------------------------ 10. a hidden folder that the site file names through a relative link above it
    def looked(folder):
        """What a sandbox of this install lists in `folder` when it is started as a session's is."""
        d = Path(tempfile.mkdtemp(dir=str(root / 'tmp')))
        for name in ('work', 'home', 'cache'):
            (d / name).mkdir()
        return run('bash', inst / 'node' / 'box.sh', d / 'work', d / 'home', d / 'cache', 'ls', '-A', folder).stdout.split()

    kept_real, kept_by_link = place / 'kept-real', place / 'kept-by-link'
    (kept_real / 'inner' / 'inner-lib').mkdir(parents=True)
    for f in (kept_real / 'inner' / 'a-hidden-file', kept_real / 'inner' / 'inner-lib' / 'a-file'):
        f.write_text('x')
    kept_by_link.symlink_to(kept_real.name)                        # a relative link, beside the folder it leads to
    pool, inst = pool_of('hidden-by-link', dict(LOCAL, **{'models.mode': 'codex', 'box.hide': [str(place / 'runs'), str(kept_by_link / 'inner')]}), where=place / 'runs')
    assert os.readlink(kept_by_link) == kept_real.name and json.loads((inst / 'site.json').read_text())['box']['hide'] == [str(place / 'runs'), str(kept_by_link / 'inner')]
    check(pool, ok=True)
    started()
    usual = check(pool, ok=True)                                   # over this name the real bubblewrap starts
    assert started() == 1 and [x for x in usual.stdout.splitlines() if x in SAFE] == list(SAFE) and 'NOT OK' not in usual.stdout and UNSAID not in usual.stdout, usual.stdout
    assert looked(kept_real / 'inner') == [] and looked(kept_by_link / 'inner') == [] and looked(kept_real) == ['inner'], \
        'a sandbox of this pool shows nothing in the hidden folder, by its real path and by the name of the site file: %s, %s, %s' % (
            looked(kept_real / 'inner'), looked(kept_by_link / 'inner'), looked(kept_real))
    for value, folder, what, name in ((kept_real / 'inner', kept_real / 'inner', 'is ' + SHUT, 'a-hidden-file'),
                                      (kept_by_link / 'inner', kept_real / 'inner', 'is ' + SHUT, 'a-hidden-file'),
                                      (kept_real, kept_real, 'holds %s %s' % (SHUT, kept_real / 'inner'), 'inner'),
                                      (kept_by_link, kept_real, 'holds %s %s' % (SHUT, kept_real / 'inner'), 'inner')):
        assert name in listed(value), 'a sandbox started with BOX_ASSETS=%s does not list %s at ~/assets: %s' % (value, name, listed(value))
        started()
        p = run(launch, pool, 'check', ok=False, more={'BOX_ASSETS': str(value)})
        assert started() == 1 and not list((pool / 'log').glob('check-*'))
        assert [x for x in p.stdout.splitlines() if x.startswith('NOT OK')] == [
            'NOT OK library of external material as the sandbox will see it: %s, from BOX_ASSETS of this shell, %s%s%s' % (folder, what, EVERY, TODO)], \
            'box.hide names the folder through a relative link, BOX_ASSETS=%s\n%s' % (value, p.stdout)
        assert not [x for x in p.stdout.splitlines() if x in SAFE] and len([x for x in p.stdout.splitlines() if x.startswith(UNSAID)]) == 1 and plain(p) == plain(usual), p.stdout
    assert listed(kept_real / 'inner' / 'inner-lib') == ['a-file']
    started()
    p = run(launch, pool, 'check', more={'BOX_ASSETS': str(kept_real / 'inner' / 'inner-lib')})
    assert started() == 1 and about(p) == ['ok     library of external material as the sandbox will see it: %s, from BOX_ASSETS of this shell; %s'
                                           % (kept_real / 'inner' / 'inner-lib', hands)], p.stdout
    assert [x for x in p.stdout.splitlines() if x in SAFE] == list(SAFE) and rest(p) == rest(usual), p.stdout
    print('10 ok: a folder of `box.hide` that the site file names through a relative link above it: the real sandbox of the check starts, every line is '
          'ok, and a sandbox lists nothing in that folder by either name; started with the folder (by its real path or by the name of the site file) or '
          'the one above it as its library, a sandbox lists the hidden file or the folder at ~/assets, and the check says NOT OK for each; a library '
          'inside the hidden folder is ok and a sandbox lists only its file')
    print('port_pe_box ok: the bubblewrap was %s%s' % (WHICH, '' if KNOWS else '; the site reader of this tree has no key `local.gpus`: the one line that adds it '
                                                                            'was put into the copy under test'))
finally:
    shutil.rmtree(str(place), ignore_errors=True)
