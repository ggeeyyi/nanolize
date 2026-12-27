# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Shared by the tests port_pm2_*: the models mode of a run, the seat seam where a tree has none, a close look by
fakes, and one process per mode.

The models mode of a run is its stamp: RUN/stamp.json, written once when the run is made, read by siteconf.made.
A run without the file was made with both models. A run has one mode for its whole life, so each mode is tested
in a process of its own: a test starts itself once per case (each) and compares what the cases printed.

The seat seam is another part of the same work: lib.models_mode, lib.seat in a one-model run, lib.review_effort,
lib.sat_by. Where the tree under test does not have it yet, seam() puts a stand-in of the same names and the same
rules in its place and the test says so in its last line; where the tree has it, the tree's own is used.
The stand-in holds the property that is ruled for the seam: lib.models_mode() with no argument answers the mode the
process STARTED its run in, for as long as the process lives, whatever the keeper of the stamp says later (HELD).
No model session is started anywhere: the judges are functions of the test."""
import json
import os
import subprocess
import sys
from pathlib import Path

import _port_pm2_ref as R                            # the parts that also run under the reference tree

MODES = ('both', 'codex', 'claude')
MINE = ('tool', 'judged_by', 'one_model', 'panels')      # what a one-model run adds to its records; a run of both models has none of them
FIELDS = ['effort', 'effort_from', 'mode', 'model', 'note', 'seats', 'tool']        # the keys of `judged_by`
HEAD = 'To address in this fix (the judges of every family rejected the element):'             # the sentences of the reference, as they are on v0.1.0
REMARK = 'Remarks for whoever made the element (one family rejected it, or the same fault was named more than once):'
NAMES = dict(codex='Codex', claude='Claude')
head_one = lambda one: 'To address in this fix (the %s judges of both panels rejected the element):' % NAMES[one]       # the same lines in a one-model run
remark_one = lambda one: 'Remarks for whoever made the element (one panel of %s judges rejected it, or the same fault was named more than once):' % NAMES[one]
F, P, quiet, bind, lock = R.F, R.P, R.quiet, R.bind, R.lock


# The facts of a machine as the check of a pool would have measured them: the stand-in of the part that runs a scene on
# one machine (its record of facts, whole: one card that no node has, `factor` 1.0, so no clock changes).
# A local run keeps them as RUN/machine.json (pool/mkrun.py copies the pool's file into the run), and a tree that holds
# that part asks for them when a scheduler of a local run starts. Nothing in a tree without that part reads the file.
FACTS = {'all_gpus': 1, 'at': 1.0,
         'bench': {'at': 1.0, 'first_s': 5.0, 'high': 768, 'id': '4fb3ff8921e7', 'low': 128, 'per_sample_s': 0.02736, 'size': [1920, 1080]},
         'blender': '4.5.17 LTS', 'cpu_threads': 16, 'driver': '000.00', 'factor': 1.0, 'frame_seconds': 'stretched', 'gpu_cache': True,
         'gpus': [{'bench': {'at': 1.0, 'first_s': 5.0, 'per_sample_s': 0.02736}, 'index': 0, 'minor': 240, 'name': 'TEST CARD 24GB', 'total_mb': 24564, 'used_mb': 300, 'uuid': 'GPU-00000000-1111-2222-3333-000000000000'}],
         'host': 'testbox', 'limits': {'renders': 1, 'seats_per_gpu': 2, 'sessions': 4, 'source': {}}, 'memory': {'headroom_mb': 1024, 'process_mb': 5120},
         'ram_mb': 64000,
         'reference': {'bench': '4fb3ff8921e7', 'blender': '4.5.17 LTS', 'card': 'NVIDIA H100 80GB HBM3', 'driver': '535.216.03', 'measured': '2026-12-24: the median of 7 runs, each alone on one of two cards (0.02708 to 0.02743 s); with both cards of the node busy 0.02736 to 0.02791 s', 'per_sample_s': 0.02736, 'total_mb': 81559},
         'version': 1}
MACHINE = 'machine.json'


def stamp(run, models='both', backend='slurm'):
    """Make `run` a run of this mode, as mkrun.py does: RUN/stamp.json, and no file for slurm and both. A run of
    the backend `local` also gets the facts of its machine (RUN/machine.json, FACTS), as mkrun.py gives them.
    (No test of this part makes a LOCAL run here any more: a local stamp laid by hand beside a config the test
    wrote is a folder no command makes. local_run and local_fixture below make one by pool/mkrun.py. Nor does one
    make a run of ONE TOOL here that it then works on: bound() and site_fixture() below give such a run config and
    stamp of a run pool/mkrun.py makes on a site of that tool. What is still written here, or by a test itself:
    no stamp for a run of both, and a stamp CHANGED under a run on purpose, with the shapes that are no stamp.)"""
    import siteconf
    p = Path(run) / siteconf.MADE
    p.parent.mkdir(parents=True, exist_ok=True)
    if backend == 'local' and not (p.parent / MACHINE).exists():
        (p.parent / MACHINE).write_text(json.dumps(FACTS, sort_keys=True) + '\n')
    if (backend, models) == ('slurm', 'both'):
        if p.exists():
            p.unlink()
    else:
        p.write_text(json.dumps(dict(backend=backend, models=models), sort_keys=True))
    try:
        siteconf.made(run, fresh=True)              # as a writer does: the one keeper of the stamp reads the file again (a run never changes its stamp)
    except ValueError:
        pass                                        # (a test wrote what is no stamp: an error is not kept, the next question reads it)


# ---------------------------------------------------------------- a run made by the command that makes runs
SAID = 'siteconf.stamp('                            # in pool/mkrun.py: the command writes the stamp of the run it makes (a line of another part of this work)
ASK = ('import json, sys\nsys.path.insert(0, sys.argv[1])\nimport siteconf\n'       # what siteconf.stamp says for a config, in a process of its own (the site of that process)
       'print(json.dumps(siteconf.stamp(json.loads(sys.argv[2])), sort_keys=True))\n')


def local_site(folder):
    """A made-up site file whose backend is `local`, written as FOLDER/site.json: the made-up site of the tests
    (_site_made.py) with `"backend": "local"` and, of the group `local`, exactly what the tree under test asks of such
    a file. That is read from the tree's own table siteconf.LOCAL (key: type, may be empty): each key that must be
    there (LOCAL_NEEDED) or may not be empty gets a value of its type, a folder below FOLDER for a string, [0] for a
    list (a card by its index: only its shape is looked at), 1 for a whole number. A tree whose backend `local`
    has no key of its own gets no group: it refuses one. Should a tree ask for something this cannot give, the
    command that makes the run says so in its own sentence and the test that called fails with it. The path."""
    import _site_made
    import siteconf
    folder = Path(folder)
    path, site = _site_made.write(folder, siteconf.KINDS)
    site['backend'] = 'local'
    group = {}
    for key, (kind, empty) in sorted(getattr(siteconf, 'LOCAL', {}).items()):
        if key in getattr(siteconf, 'LOCAL_NEEDED', ()) or not empty:
            name = key.split('.', 1)[1]
            assert kind in (str, list, int), 'the site key %s of the backend local has a type this test has no made-up value for: %s' % (key, kind)
            if kind is str:
                (folder / ('made-' + name)).mkdir(exist_ok=True)
            group[name] = str(folder / ('made-' + name)) if kind is str else [0] if kind is list else 1
    if group:
        site['local'] = group
    path.write_text(json.dumps(site, indent=1))
    return path


def made_site(folder, backend='slurm', models='both'):
    """A made-up site file FOLDER/site.json for a site of this backend and this models mode. For slurm and both
    tools: the made-up site of the tests (_site_made.py) as it is, with neither key in it (the site of every run
    before the two choices). For the backend `local`: local_site. For a site of one tool: `models.mode` beside the
    two model names (the file of a site that has one tool: every run made there is a run of that tool). The path."""
    import _site_made
    import siteconf
    folder = Path(folder)
    path = local_site(folder) if backend == 'local' else _site_made.write(folder, siteconf.KINDS)[0]
    if models != 'both':
        site = json.loads(path.read_text())
        site['models'] = dict(site['models'], mode=models)
        path.write_text(json.dumps(site, indent=1))
    return path


def site_run(tree, folder, name, cfg, backend='slurm', models='both', measured=False, script=None):
    """A run made the way a run is made: by the tree's own pool/mkrun.py (--no-auth: no login, no session) in a
    process whose site file is a made-up one of this backend and this models mode (made_site). Site and pool lie
    below FOLDER, one pair for each kind of site (site_local and pool for local + both, as local_run always had
    them; site_BACKEND_MODELS and pool_BACKEND_MODELS else). Gives (the run folder, how its stamp came, what its
    config.json says beside what was given).
    A run of slurm and both tools gets no stamp from the command of any tree, and none is laid: the folder is as
    the command left it, whole (its config, its pin, its homes, its queue folders), and how is 'mkrun'. A run of
    another kind has a stamp:
      'mkrun'  the tree's mkrun.py writes the stamp of the run it makes (SAID). The folder is as that command left it,
               whole: its stamp, its config with whatever the command writes into it, its pin, its homes. Nothing is
               added and nothing is changed by hand, so the run is right in a tree where a start holds the config of
               a run against its stamp, whatever the command writes for that.
      'laid'   the tree's mkrun.py writes no stamp (a tree without that line: there NO command makes a local run or
               a run of one tool). The folder and its config are the command's; the stamp is laid here, and it is
               what the tree's own siteconf.stamp says for that config in a process of that site. The caller says so
               in its line.
    A command that says it writes the stamp and leaves none, a stamp that is not the one of that site and a config
    that lost a key it was given are errors here; so is a stamp in a run of slurm and both tools. The pool was not
    measured (no POOL/machine.json), which the command allows: the run then has no machine.json. measured: the pool
    was measured, POOL/machine.json holds the facts of its machine as the check of a pool would have written them
    (FACTS; nothing is measured in a test); a tree that holds the part of one local machine then gives a local run
    its RUN/machine.json itself (the command copies the pool's), any other tree gives none and reads none. Nothing
    asks the keeper of the stamp in this process (a test counts the first look), and no method of a Path touches
    the file. script: the scheduler program of the run where it is not sched.py (`--script film.py`: a film)."""
    import c2vtree
    import siteconf
    folder = Path(folder)
    kind = 'local' if (backend, models) == ('local', 'both') else '%s_%s' % (backend, models)
    where = 'a site with the backend local' if kind == 'local' else 'a site of %s and %s' % (backend, 'both tools' if models == 'both' else models)
    want = {} if (backend, models) == ('slurm', 'both') else dict(backend=backend, models=models)
    site = folder / ('site_' + kind) / 'site.json'
    if not os.path.exists(str(site)):
        made_site(site.parent, backend, models)
    pool = folder / ('pool' if kind == 'local' else 'pool_' + kind)
    os.makedirs(str(pool), exist_ok=True)
    if measured and not os.path.exists(os.path.join(str(pool), MACHINE)):
        with open(os.path.join(str(pool), MACHINE), 'w') as f:
            f.write(json.dumps(FACTS, indent=1, sort_keys=True) + '\n')
    env = {k: v for k, v in os.environ.items() if not k.startswith('PILOT_')}
    env.update({'PYTHONDONTWRITEBYTECODE': '1', siteconf.ENV: str(site)})
    program = c2vtree.find('mkrun.py', tree)
    p = subprocess.run([sys.executable, str(program), str(pool), name, '--no-auth', '--hi', '1', '--med', '1', '--config', json.dumps(cfg)]
                       + (['--script', script] if script else []), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env, timeout=300)
    run = pool / name
    file = os.path.join(str(run), siteconf.MADE)
    assert p.returncode == 0 and os.path.exists(os.path.join(str(run), 'sched.json')), \
        'pool/mkrun.py made no run %s on %s (rc %s):\n%s' % (name, where, p.returncode, p.stdout[-3000:])
    if not want:
        assert not os.path.lexists(file), 'pool/mkrun.py left a %s in a run made on %s:\n%s' % (siteconf.MADE, where, p.stdout[-3000:])
        how = 'mkrun'
    elif SAID in program.read_text():
        assert os.path.lexists(file), 'pool/mkrun.py of this tree writes the stamp of a run and left none in a run made on %s:\n%s' % (where, p.stdout[-3000:])
        how = 'mkrun'
    else:
        assert not os.path.lexists(file), 'pool/mkrun.py of this tree names no %s and left a %s' % (SAID, siteconf.MADE)
        q = subprocess.run([sys.executable, '-c', ASK, str(tree), json.dumps(cfg)], capture_output=True, text=True, env=env, timeout=120)
        assert q.returncode == 0, 'siteconf.stamp on %s: rc %s\n%s' % (where, q.returncode, q.stderr[-3000:])
        with open(file, 'w') as f:
            f.write(json.dumps(json.loads(q.stdout), sort_keys=True))
        how = 'laid'
    made = {}
    if want:
        with open(file) as f:
            made = json.load(f)
    with open(os.path.join(str(run), 'config.json')) as f:
        kept = json.load(f)
    assert made == want, 'the run %s made on %s has the stamp %s (%s)' % (name, where, made, how)
    assert all(k in kept and kept[k] == v for k, v in cfg.items()), 'config.json of the run %s does not hold what it was given: %s' % (name, kept)
    return run, how, {k: kept[k] for k in sorted(set(kept) - set(cfg))}


def local_run(tree, folder, name, cfg, measured=False):
    """A run of the backend `local` and both models, made the way such a run is made: site_run on a made-up site
    whose backend is `local` (local_site, FOLDER/site_local), in the pool FOLDER/pool. Gives what site_run gives:
    (the run folder, how its stamp came: 'mkrun' or 'laid', what its config.json says beside what was given)."""
    return site_run(tree, folder, name, cfg, 'local', 'both', measured)


TAKEN = ('config.json', 'stamp.json', MACHINE)      # what a run bound by hand takes from its twin (local_fixture)


TWINS = [0]                                         # the twins made in this process (each has a name of its own in its pool)


def site_fixture(tree, folder, run, backend='slurm', models='both', cfg=None, measured=False, script=None):
    """Make a run that a test has bound by hand (the run of tests/core/fixture.py, the run of a close look, a film of
    tests/more/_film.py, a copy of a delivered scene) a run of this backend and this models mode with what the
    command that makes runs gives such a run. A twin is made by site_run() on a made-up site of that kind with the
    config `cfg` (None: the config RUN/config.json holds now), and RUN gets the twin's config.json, its stamp.json
    and, where the command gave the twin one, its machine.json: the bytes of the twin's files, copied (TAKEN). No
    key is written by hand, so the config of RUN says of its backend and of its mode whatever the tree's own command
    writes for such a run, and a tree that holds config and stamp of a run against each other finds them as its
    command left them. Where the tree's mkrun.py writes the stamp of the run it makes, the stamp RUN gets is that
    command's and none is laid (site_run asserts that the command left it, and that it is the stamp of that site);
    where it writes none, the stamp of the twin was laid by site_run (how == 'laid'; the caller says so in its
    line). The folders of RUN, its pin and everything else the test's fixture made stay the fixture's: a run bound
    by hand is no run a command made, here as in every test of the reference. The keeper of the stamp is told, as
    a writer tells it, and a process bound to RUN reads its config again (lib.C.CFG). Gives (how, what the config
    says beside what was given), as site_run."""
    run = Path(run)
    if cfg is None:
        with open(os.path.join(str(run), 'config.json')) as f:
            cfg = json.load(f)
    TWINS[0] += 1
    twin, how, added = site_run(tree, folder, 'twin%d_%s' % (TWINS[0], run.name), cfg, backend, models, measured, script)
    taken(twin, run)
    return how, added


def taken(twin, run):
    """RUN gets what a run bound by hand takes from its twin (TAKEN): the bytes of the twin's config.json, of its
    stamp.json and, where the command gave the twin one, of its machine.json. The keeper of the stamp is told, as a
    writer tells it, and a process bound to RUN reads its config again (lib.C.CFG)."""
    import siteconf
    for name in TAKEN:
        src = os.path.join(str(twin), name)
        if os.path.lexists(src):
            with open(src, 'rb') as f:
                raw = f.read()
            with open(os.path.join(str(run), name), 'wb') as f:
                f.write(raw)
    siteconf.made(run, fresh=True)
    lib = sys.modules.get('lib')
    if lib is not None and getattr(lib.C, 'RUN', None) is not None and os.path.realpath(str(lib.C.RUN)) == os.path.realpath(str(run)):
        lib.C.CFG = None


def local_fixture(tree, folder, run, cfg=None):
    """site_fixture for the backend `local` and both models, in a measured pool (FOLDER/pool): what the three local
    runs of port_pm2_absent.py and port_pm2_wait.py take."""
    return site_fixture(tree, folder, run, 'local', 'both', cfg, measured=True)


def bound(tree, folder, run, models, script=None):
    """A run bound by hand, in the models mode `models` on slurm. `both`: stamp() (such a run has no stamp, and the
    command writes nothing into its config: the folder stays the fixture's, as in the reference). One tool:
    site_fixture on a made-up site of slurm whose `models.mode` is that tool. Gives [(how, added)] for one tool,
    [] for both: what how_said() and a test's line take."""
    if models == 'both':
        stamp(run, 'both')
        return []
    return [site_fixture(tree, folder, run, 'slurm', models, script=script)]


def how_said(hows, models='both'):
    """In words, for a test's line: how the runs of a test that are bound by hand came by config and stamp
    ([(how, added)], as site_run and site_fixture give them; all the same way). models: `both` for the local runs
    (the backend local), a tool for the runs of slurm and that tool, `one` for runs of slurm and one tool each."""
    assert hows and len({h for h, _ in hows}) == 1, hows
    site = ('with the backend local' if models == 'both' else 'of slurm whose models.mode is its tool' if models == 'one' else
            'of slurm whose models.mode is %s' % models)
    if hows[0][0] == 'mkrun':
        return ('config and stamp are those of a run the tree\'s own pool/mkrun.py made on a made-up site %s; beside what it was given '
                'that config says %s (a line of another part, not held here)' % (site, ' / '.join(sorted({json.dumps(m, sort_keys=True) if m else 'nothing' for _, m in hows}))))
    return ('the config is that of a run the tree\'s own pool/mkrun.py made on a made-up site %s; this tree\'s mkrun.py writes no stamp (that line '
            'is another part\'s, and without it no command makes %s), so the stamp was laid by the test, as siteconf.stamp says on that site'
            % (site, 'a local run' if models == 'both' else 'a run of one tool'))


def bound_said(mode, hows, models=None):
    """The line of a test's mode about the runs it binds by hand there (hows: what bound() gave for each), and what
    the test keeps of it in its OUT: (the line, [how, the number of runs]). models: the tool of those runs where
    the mode of the test is not its name."""
    if not hows:
        return ('%s: the runs this test binds by hand are runs of slurm and both tools: no stamp, and nothing of a command in their config' % mode), None
    return ('%s: of the %d run(s) this test binds by hand in this mode %s' % (mode, len(hows), how_said(hows, models or mode))), [hows[0][0], len(hows)]


def bound_all(got, modes=('codex', 'claude')):
    """For a test's last line: how the runs bound by hand in its one-tool modes came by config and stamp (got:
    {mode: its OUT}, whose `bound` is [how, n]). Every one-tool mode says it, and all the same way: `mkrun` where
    the tree's mkrun.py writes the stamp of a run (the stamp is that command's, none is laid), `laid` where it
    writes none."""
    hows = {tuple(got[m].get('bound') or ()) [:1] for m in modes}
    assert len(hows) == 1 and hows <= {('mkrun',), ('laid',)}, {m: got[m].get('bound') for m in modes}
    how = hows.pop()[0]
    return ('the %d run(s) bound by hand in the mode(s) %s took config and stamp from a run the tree\'s own pool/mkrun.py made on a made-up site of slurm and one tool: %s'
            % (sum(got[m]['bound'][1] for m in modes), ' and '.join(modes),
               'the stamp is that command\'s, none was laid (mkrun)' if how == 'mkrun' else
               'this tree\'s mkrun.py writes no stamp, so the stamp was laid by the test, as siteconf.stamp says on that site (laid)'))


LOOKS = []                                          # every call counted by counting(), in its order: (method, path, made inside another counted call)
DEPTH = [0]
NO_FILE = ['exists', 'is_symlink']                  # the listed look of the keeper at a run that has no stamp.json
READ = (['exists', 'read_text'], ['exists', 'open'])        # the listed look at a run that has one: it is there, and ONE read of it (by either method: the keeper's choice)


def counting():
    """Count, from now on, every call of the methods of a Path that ask the file system whether a file is there or
    what it holds, on a path whose last name is stamp.json (the methods siteconf.made looks with; the method of
    tests/more/port_s0_kept.py). looks() gives the calls since the last question. Whole processes are counted by
    strace in the job of a node; this counter sees one process, and sees it on every machine. Not counted: a bare
    os.stat of the file. A keeper that holds a kept stamp to its file that way (one stat a question, only for a
    run that has a stamp) is counted by its own test."""
    import siteconf
    if getattr(Path, '_port_pm2_counted', False):
        return
    Path._port_pm2_counted = True
    for name in ('exists', 'is_symlink', 'is_file', 'is_dir', 'stat', 'lstat', 'open', 'read_text', 'read_bytes'):
        def method(self, *a, _real=getattr(Path, name), _name=name, **k):
            mine = self.name == siteconf.MADE
            if mine:
                LOOKS.append((_name, str(self), DEPTH[0] > 0))
                DEPTH[0] += 1
            try:
                return _real(self, *a, **k)
            finally:
                if mine:
                    DEPTH[0] -= 1
        setattr(Path, name, method)


def looks(low=False):
    """The calls since the last question, by name: the calls a program made (NO_FILE for a run without the file, one
    of READ for a run with a stamp, [] where the kept answer was given). low: also the calls these methods make
    of each other (a Python's own `stat` inside `exists`, `open` inside `read_text`)."""
    got = [n for n, _, inner in LOOKS if low or not inner]
    del LOOKS[:]
    return got


ALL = []                                            # every call counted by every(), in its order: (what, the file it names)
EVENTS = ('open', 'os.', 'shutil.', 'glob.', 'pathlib.', 'subprocess.', 'tempfile.', 'fcntl.', 'mmap.')


def every():
    """Count, from now on, EVERY call this process makes to the file system, whichever file it names (counting()
    sees the calls on stamp.json only, at the level of a Path). Two nets:
      the functions of os that ask about a file and that Python reports to nobody: os.stat, os.lstat, os.access,
      os.readlink, os.getcwd, os.fstat, os.statvfs. A Path, os.path, shutil and glob ask through them (a
      Path.resolve or os.path.realpath is one os.lstat for each part of the name); os.stat with
      follow_symlinks=False is written down as lstat;
      Python's own audit events for the rest (sys.addaudithook): every open (open, io.open, os.open, a Path's),
      listdir, scandir, mkdir, remove, rename, chdir, utime, a child process (`open`, `os.*`, `shutil.*`,
      `glob.*`, `pathlib.*`, `subprocess.*`).
    calls() gives the calls since the last question. It sees one process, on every machine; whole processes are
    counted by strace in the job of a node. A test shows the counter the listed look before it trusts an empty
    list."""
    import os
    if getattr(os, '_port_pm2_every', False):
        return
    os._port_pm2_every = True

    def named(a):
        try:
            return os.fsdecode(a[0]) if a and not isinstance(a[0], int) else (a[0] if a else '')
        except TypeError:
            return repr(a[0])
    for name in ('stat', 'lstat', 'access', 'readlink', 'getcwd', 'fstat', 'statvfs'):
        def call(*a, _real=getattr(os, name), _name=name, **k):
            ALL.append(('lstat' if _name == 'stat' and k.get('follow_symlinks') is False else _name, named(a)))
            return _real(*a, **k)
        setattr(os, name, call)

    def hook(event, args):
        if event.startswith(EVENTS) and event not in ('os.putenv', 'os.unsetenv'):
            ALL.append((event, named(args)))
    sys.addaudithook(hook)


def calls():
    """Every call to the file system since the last question (every())."""
    got = list(ALL)
    del ALL[:]
    return got


HELD = [None, None]                                 # the stand-in of the seam: [the run it is bound for, the mode this process started that run in]


def seam(lib, force=False):
    """True when the tree has no seat seam and a stand-in was put in its place (see the top of this file). The tree's
    own seam is asked once here: a test binds its run by hand, and the seam is put in place for a run by its first
    question about the mode, as the start of a scheduler asks it.
    The stand-in is bound to a run the same way: by the first question about the mode of the run the process works
    on. From then on models_mode() with no argument answers that mode and asks the keeper nothing; another run
    (models_mode(run)) is the keeper's word at each question.
    force: put the stand-in in place although the tree has a seam of its own (port_pm2_wait.py tests what the marks
    of a waiting run say on a seam that holds the started mode, and says which seam that was)."""
    if hasattr(lib, 'models_mode') and not force:
        lib.models_mode()
        return False
    import siteconf
    was = getattr(lib, 'SEAT', {}).get('seat') or lib.seat      # (a tree with a seam of its own keeps the seat function it had before the modes under this name)
    HELD[:] = [None, None]

    def models_mode(run=None):
        if run is not None and run != lib.C.RUN:
            return siteconf.made(run).get('models', 'both')
        if lib.C.RUN is None:
            return 'both'
        if HELD[0] != str(lib.C.RUN):               # the first question about this run: what the process starts it in
            HELD[:] = [str(lib.C.RUN), siteconf.made(lib.C.RUN).get('models', 'both')]
        return HELD[1]

    def seat(model, author=False, film_cfg=None):
        mode = models_mode()
        if mode == 'codex':
            return 'codex'
        if mode == 'claude' and model != 'claude':
            return 'claude'
        return was(model, author, film_cfg)

    def review_effort(kind=None, run=None):
        mode = models_mode(run)
        kind = kind or (mode if mode != 'both' else None)
        if kind not in ('codex', 'claude'):
            raise ValueError('review_effort: say which tool')
        own = run is None or run == lib.C.RUN
        said = (lib.cfg('review_effort') if own else (lib.read_json(Path(run) / 'config.json') or {}).get('review_effort')) or None
        if kind == 'claude':
            return (said, 'review_effort') if said else (None, 'cli default')
        if mode != 'codex':
            return None, 'home'
        return (said, 'review_effort') if said else ('high', 'models: codex')

    def sat_by(row, model, author=False):
        if models_mode() != 'both':
            row['tool'] = seat(model, author=author)
        return row

    lib.models_mode, lib.seat, lib.review_effort, lib.sat_by = models_mode, seat, review_effort, sat_by
    return True


def found(obj, keys=MINE, at=''):
    """Where one of `keys` is a key inside obj (dicts and lists, to any depth): the paths."""
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in keys:
                out.append('%s/%s' % (at, k))
            out += found(v, keys, '%s/%s' % (at, k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            out += found(v, keys, '%s/%d' % (at, i))
    return out


def marked(by, one, seats=2):
    """A `judged_by` is whole and says the one model `one`."""
    assert isinstance(by, dict) and sorted(by) == FIELDS, by
    assert by['mode'] == by['tool'] == one and by['seats'] == ({'codex': one, 'claude': one} if seats == 2 else {'codex': one}), by
    note = by['note']
    assert 'no count here is agreement between models' in note and '23.6 %' in note and '2.6 %' in note and 'was not measured' in note, note
    assert ('much milder jury' in note and 'not a controlled comparison' in note) if one == 'codex' else 'reject far more' in note, note
    assert note.count('25 %') == note.count('not a controlled comparison'), 'the figure of another project stands without its warning'
    assert ('six like seats split by name' in note and 'was measured in no run' in note) == (seats == 2), note
    assert 'what a session ran at is in its own record' in note, note
    return by


def each(test, tree, cases, limit=800):
    """Start the test once per case. Each prints its lines and one line `OUT {json}`: {case: that json}."""
    out = {}
    for c in cases:
        p = subprocess.run([sys.executable, str(test), str(tree), c], capture_output=True, text=True, timeout=limit)
        lines = p.stdout.split('\n')
        mine = [x for x in lines if x.startswith('OUT ')]
        assert p.returncode == 0 and len(mine) == 1, 'the case %s failed (rc %s):\n%s\n%s' % (c, p.returncode, p.stdout[-3000:], p.stderr[-4000:])
        out[c] = json.loads(mine[0][4:])
        print('\n'.join('  [%s] %s' % (c, x) for x in lines if x and not x.startswith('OUT ')), flush=True)
    return out


# ---------------------------------------------------------------- a close look by fakes (the shape of plan_pilots.py)
def look(lib, tmp, name, verdicts, cfg=None, models='both', made=None):
    """One shot with one tagged element, judged by fakes, in a run of the mode `models` that this process is bound
    to (_port_pm2_ref.look, which also runs under the reference tree; here the run gets its stamp first). made:
    called with the run's folder before the look in place of stamp() (a local run: local_fixture)."""
    return R.look(lib, tmp, name, verdicts, cfg, made=made or (lambda r: stamp(r, models)))
