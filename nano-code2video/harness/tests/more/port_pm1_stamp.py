# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The stamp of a run (RUN/stamp.json: its backend and its models mode): written once, handed on, read once.

1. mkrun.py writes it when it makes the run, and none for slurm and both: a run made with no key has no stamp.json
   and the config it was given. A mode the tool does not know is refused before anything is made. The call of
   the preflight and its head are the lines they were (the mode reaches profiles.py another way, not by an argument).
   A run of Codex sessions only may make twice the homes that were asked for (homes.for_mode); any other run the
   number asked for, as before. A refused mkrun.py leaves nothing on the disk. Before the preflight mkrun.py tells
   profiles.py the mode of a run of one tool (profiles.models, where the tree has it); for a run of both tools
   it calls nothing and prints what it printed.
2. The start of a scheduler (lib.start_mode, the first thing lib.init does after the check of the install): the
   stamp is read once and kept. A config that names a mode its stamp does not have, a stamp.json that is not a
   stamp, and a film without a stamp one of whose scene runs has one, stop the run there with one line and write
   nothing (the checks are lib.stamp_checks; the scene scheduler ends on what they raise, and in a driver that
   has said lib.end_as_scene() start_mode itself ends the process: the line and 78). After the start nothing asks the file again: a stamp that appears, changes or goes changes no seat.
   That is the earlier keeper (in the lines this test prints: S0fix). Its successor holds a kept stamp to its file: a run that has a stamp then pays one
   os.stat for each question about the mode (none for lib.seat, which is bound), and a stamp that goes is seen: the
   seam is the tree's own again at the next question about the mode, never the keeper's answer and another one from
   the seam. This test asks the keeper of its tree which of the two it is (HOLDS) and holds each to its own rule;
   a run without a stamp is never asked again by either.
   The counts are held: at a start one look at the run's stamp.json and no reading of its config.json beyond
   the one the check of the install makes (lib.init: release.verify, then start_mode, which takes the config
   that check has just read; the first question to lib.cfg() reads the file, as before the modes; a start that
   is asked without that check before it reads the config lib.cfg() keeps, once); for a film without a stamp
   one look at each scene run's stamp.json; a second look at any of them fails this test.
   What the check keeps (pool/release.py: READ, two assignments, no call and no look at a file) is taken by the
   start only when it is the read of the same run folder, spelled as lib.C.RUN is: the read of another run, the
   folder as a string or spelled another way, an empty list, a list of one, no config: each time the start reads
   the run's own config.json, and a planted start that takes whatever is kept is told apart. The kept config is
   changed by nobody: not by the check after it kept it, not by the start, not by lib.cfg(), which reads an
   object of its own; nothing in the programs but lib.start_mode reads it.
   They are held at the file system: by the calls that reach it on a path named stamp.json (Looks; one look at
   a stamp that is not there is two such calls, p.exists() or p.is_symlink() in siteconf.made). The stamp of a
   run is kept in one place, siteconf.made, for the life of the process; lib and the supply keep none.
3. A film hands its stamp to a scene before it writes the scene's config, puts the mode into that config, and
   registers the scene after both (film.stage_scenes). A scene that lost its stamp in between does not start.
4. A variant, which is made without mkrun.py, takes the stamp of the run it is made from (variant.create).
5. A second version (second.py) is made in its parent's mode, and a stamp that is not the parent's ends it. The
   parent's stamp is looked at once, the new run's once. For a parent without a stamp, or with one that says
   `both`, the config of the new run is byte for byte what it was.
6. The supply (supply.Pool): a run with the stamp `claude` is a run without Codex sessions; the stamp of a run is
   read once for each run; a stamp.json that is not a stamp is said once, and that run is not served until it is.
   no_codex() lists the runs of the pool once, as it did, and a second look at the pool reaches no stamp.json.
7. siteconf.made needs no site file: a process with none in reach reads a run."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'tests' / 'core'))
from fixture import *
import c2vtree  # noqa: E402,F401
import ast
import builtins
import contextlib
import homes
import importlib.util
import inspect
import io
import re
import time as real_time
import profiles
import siteconf

lib.pace = lambda *a, **kw: None
LOG = []
lib.log = lambda *a: LOG.append(' '.join(str(x) for x in a))
py = sys.executable
SLURM = lambda mode: dict(backend='slurm', models=mode)
Mismatch = lib.release.Mismatch
on_disk = lambda run: siteconf._made_now(Path(run) / siteconf.MADE)      # what the file says now, past what siteconf.made keeps (this test's own look)
def forget():
    """A new process, as far as the stamps go: the keeper (siteconf.made) keeps nothing after this, and the seam has not started a run yet (lib._MADE)."""
    siteconf._made.clear()
    lib._MADE.clear()
probe = root / 'keeper_probe'                       # what the keeper of this tree does with a kept answer that names a mode, asked once: the earlier keeper answers from memory whatever
probe.mkdir()                                       # becomes of the file; its successor holds the answer to its file (one stat a question) and sees the file go
(probe / 'stamp.json').write_text(json.dumps(SLURM('claude')))
assert siteconf.made(probe) == SLURM('claude')
(probe / 'stamp.json').unlink()
HOLDS = siteconf.made(probe) == {}
forget()


class Looks:
    """While it is on, every call of this process that reaches the file system through one of the names below on a
    path whose last name is stamp.json is kept (as in tests/more/port_pm1_seam.py, which also counts the rest)."""
    OS = ('stat', 'lstat', 'listdir', 'scandir', 'mkdir', 'rename', 'replace', 'unlink', 'remove', 'rmdir', 'open', 'access', 'readlink', 'utime',
          'symlink', 'link', 'chmod', 'truncate')

    every = []                                      # all the calls of that kind in this test (see `hold` below)

    def __init__(self):
        self.stamps, self.holds, self.real = [], [], []

    def wrap(self, mod, name, key):
        real = getattr(mod, name)

        def call(*a, **kw):
            for x in list(a) + list(kw.values()):
                if isinstance(x, (str, bytes, os.PathLike)) and os.path.basename(os.fsdecode(x)) == 'stamp.json':
                    hold = sys._getframe(1).f_code.co_name == '_made_file'      # the keeper asks whether the file it read is still the one that stands there (siteconf, the successor of the earlier keeper)
                    (self.holds if hold else self.stamps).append((key, Path(os.fsdecode(x)).parent.name))
                    Looks.every += [key] if hold else []
            return real(*a, **kw)
        self.real.append((mod, name, real))
        setattr(mod, name, call)

    def __enter__(self):
        for name in self.OS:
            self.wrap(os, name, 'os.' + name)
        self.wrap(builtins, 'open', 'open')
        self.wrap(io, 'open', 'open')
        return self

    def __exit__(self, *exc):
        for mod, name, real in reversed(self.real):
            setattr(mod, name, real)
        del self.real[:]


(root / 'net').mkdir()
with Looks() as net:
    found = [(root / 'net' / 'stamp.json').exists(), (root / 'net' / 'stamp.json').is_symlink()]
MISSING = [k for k, _ in net.stamps]                # one look at a stamp that is not there (siteconf.made): two calls; which two is this Python's pathlib
assert found == [False, False] and len(MISSING) == 2 and set(MISSING) <= {'os.stat', 'os.lstat'}, net.stamps
write(root / 'net' / 'stamp.json', {})
with Looks() as net:
    found = [(root / 'net' / 'stamp.json').exists(), json.loads((root / 'net' / 'stamp.json').read_text()), os.path.exists(root / 'net' / 'stamp.json')]
THERE = [k for k, _ in net.stamps][:2]              # one look at a stamp that is there: it is found and opened
assert found == [True, {}, True] and [k for k, _ in net.stamps] == THERE + ['os.stat'] and THERE[1] == 'open', net.stamps


def refused(fn, exc, *words):
    try:
        fn()
    except exc as e:
        assert all(w in str(e) for w in words), (str(e), words)
        return str(e)
    raise AssertionError('not refused: %s' % (words,))


def ended(fn, *words):
    """fn() ends the process as lib.start_mode ends it in a driver that has said lib.end_as_scene(): one line on stderr and 78."""
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err):
            fn()
    except SystemExit as e:
        said = err.getvalue()
        assert e.code == 78 and said.endswith('\n') and said.count('\n') == 1 and all(w in said for w in words), (e.code, said, words)
        return said
    raise AssertionError('not ended: %s' % (words,))


# ---------------------------------------------------------------- 1. mkrun.py
pool = root / 'pool'
pool.mkdir()


def mkrun(name, cfg, *more):
    cmd = [py, str(c2vtree.find('mkrun.py', tree)), str(pool), name, '--no-auth', '--hi', '2', '--med', '3', '--config', json.dumps(cfg)]
    return subprocess.run(cmd + list(more), capture_output=True, text=True)


def stamp_of(cfg):
    """What this site makes of a config (the test site is slurm and both; a site of one tool refuses the other)."""
    try:
        return siteconf.stamp(cfg)
    except SystemExit:
        return None


for name, cfg in (('plain', {}), ('named_both', dict(models='both')), ('codex', dict(models='codex')), ('claude', dict(models='claude', frames=9))):
    want, p = stamp_of(cfg), mkrun(name, cfg)
    r = pool / name
    if want is None:
        assert p.returncode != 0 and not r.exists(), (name, p.stderr)
        continue
    assert p.returncode == 0, p.stderr
    assert (r / 'stamp.json').exists() == bool(want) and on_disk(r) == want, (name, want)
    assert (r / 'config.json').read_text() == json.dumps(cfg, indent=1), 'the config is what was given: the stamp is not in it'
    print('mkrun %-10s config %s -> %s' % (name, json.dumps(cfg), 'stamp.json %s' % json.dumps(want, sort_keys=True) if want else 'no stamp.json'))
if siteconf.site().backend == 'slurm' and siteconf.site().models_mode == 'both':
    assert 'stamp.json' not in os.listdir(pool / 'plain') and 'stamp.json' not in os.listdir(pool / 'named_both'), 'slurm and both: no file'
    assert json.loads((pool / 'codex' / 'stamp.json').read_text()) == SLURM('codex') and json.loads((pool / 'claude' / 'stamp.json').read_text()) == SLURM('claude')
# R1: a run of one tool names its mode in its config from every door that makes one. Here mkrun.py with the mode of the SITE alone (a made-up site file that has
# one tool): the config the person gave names no mode, and config.json gets the key after the keys that were given. A config that names the mode, and every run
# of both tools (no key; `models`: "both"; on a site of both and on a site that names both), is written byte for byte as it was given.
import _site_made  # noqa: E402
SITES = {}
for m in ('codex', 'claude', 'both'):
    path, site = _site_made.write(root / ('site_' + m), siteconf.KINDS)
    path.write_text(json.dumps(dict(site, models=dict(site['models'], mode=m)), indent=1))
    SITES[m] = dict(os.environ, **{siteconf.ENV: str(path)})
R1 = []
for site_mode, cfg, want in (('codex', dict(frames=9, fable=True), dict(frames=9, fable=True, models='codex')), ('claude', {}, dict(models='claude')),
                             ('codex', dict(models='codex', frames=9), None), ('claude', dict(frames=9, models='claude'), None),
                             ('both', dict(frames=9), None), ('both', dict(models='both'), None), ('both', {}, None),
                             ('both', dict(frames=9, models='codex'), None),
                             # `models`: null is a mode not named (the reader's rule, siteconf.models_mode): on a site of one tool the mode is written where the null stood
                             ('codex', dict(models=None, frames=9), dict(models='codex', frames=9)), ('claude', dict(frames=9, models=None), dict(frames=9, models='claude')),
                             ('both', dict(models=None, frames=9), None), ('both', dict(models=None), None)):
    name = 'r1_%d' % len(R1)
    q = subprocess.run([py, str(c2vtree.find('mkrun.py', tree)), str(pool), name, '--no-auth', '--hi', '2', '--med', '3', '--hold', '--config', json.dumps(cfg)],
                       capture_output=True, text=True, env=SITES[site_mode])
    assert q.returncode == 0, (name, q.stderr)
    text, r = (pool / name / 'config.json').read_text(), pool / name
    mode = site_mode if cfg.get('models') is None else cfg['models']
    assert on_disk(r) == ({} if mode == 'both' else SLURM(mode)), (name, on_disk(r))
    if want is None:
        assert text == json.dumps(cfg, indent=1), 'the config is written as it was given, byte for byte: %s %s' % (site_mode, cfg)
    else:
        assert text == json.dumps(want, indent=1) and list(json.loads(text)) == list(cfg) + ([] if 'models' in cfg else ['models']), \
            'the mode of the site goes into the config, after the keys given (or where a null stood): %s' % text
    R1.append((site_mode, cfg, 'byte for byte' if want is None else 'models added' if 'models' not in cfg else 'models written where null stood'))
    lib.C.RUN, lib.C.CFG = r, None                  # and each of them starts: config and stamp agree
    forget()
    lib.start_mode()
    assert lib.models_mode() == mode
print('R1 mkrun.py: %s' % '; '.join('site %s, config %s: %s' % (a, json.dumps(b), c) for a, b, c in R1))
src = c2vtree.find('mkrun.py', tree).read_text()
assert src.count("cfg = dict(cfg, models=made['models'])") == 1 and src.index("cfg = dict(cfg, models=made['models'])") > src.index('release.pin(run, cfg, o.script)') \
    and src.index("cfg = dict(cfg, models=made['models'])") < src.index("(run / 'config.json').write_text("), \
    'the mode goes into the config in one place: after every check of the person\'s config and after the pin, in the line before the config is written'
if siteconf.site().backend == 'slurm' and siteconf.site().models_mode == 'both':
    asked_for = dict(hi=2, med=3)                   # (--hi 2 --med 3, in mkrun() above)
    for name in ('plain', 'named_both', 'claude'):
        assert {p: homes.spare(pool / name, p) for p in asked_for} == asked_for, 'the number asked for, as before: %s' % name
    assert {p: homes.spare(pool / 'codex', p) for p in asked_for} == dict(hi=4, med=6), 'a run of Codex sessions only: every seat takes a home'
assert (homes.for_mode(7), homes.for_mode(7, 'both'), homes.for_mode(7, 'claude'), homes.for_mode(7, 'codex'), homes.for_mode(0, 'codex')) == (7, 7, 7, 14, 0)
listing = lambda: sorted(str(x.relative_to(root)) for x in root.rglob('*'))
before = listing()
p = mkrun('junk', dict(models='gpt'))
assert p.returncode != 0 and '`models`' in p.stderr and not (pool / 'junk').exists(), (p.returncode, p.stderr)
assert listing() == before, 'a run that mkrun.py refuses leaves nothing on the disk: %s' % sorted(set(listing()) ^ set(before))
p = mkrun('checked', dict(models='codex'), '--check-config')
assert not (pool / 'checked').exists() and (p.returncode == 0) == (stamp_of(dict(models='codex')) is not None), p.stderr
assert listing() == before, 'a config that is only checked leaves nothing on the disk'

# a config that contradicts the models mode of its run is refused where the stamp is asked, before anything is made:
# one sentence that names the mode and the key, rc not 0, from mkrun.py and from --check-config alike (the sentences
# are needs.refusals). A key that is only without effect in the mode is allowed (the scheduler's log says it once:
# lib.say_mode, tests/more/port_pm1_seam.py), and so is a key that names a seat by its default.
REFUSED = ((dict(models='codex', no_codex=True), '"codex"', '`no_codex`'),
           (dict(models='codex', authors='claude'), '"codex"', '`authors`'),
           (dict(models='codex', review_effort='ultrathink'), '"codex"', '`review_effort`'),
           (dict(models='claude', no_codex=False), '"claude"', '`no_codex`'),
           (dict(models='codex', scene_cfg=dict(models='claude')), '"codex"', '`scene_cfg.models`'),
           (dict(models='claude', graphic_cfg=dict(models='codex')), '"claude"', '`graphic_cfg.models`'),
           (dict(models='codex', scene_cfg=dict(no_codex=True)), '"codex"', '`scene_cfg.no_codex`'),
           (dict(models='codex', graphic_cfg=dict(authors='claude')), '"codex"', '`graphic_cfg.authors`'),
           (dict(models='claude', scene_cfg=dict(no_codex=False)), '"claude"', '`scene_cfg.no_codex`'))
ALLOWED = (dict(models='codex', fable=False), dict(models='codex', claude_effort='high'), dict(models='codex', claude_topup=3),
           dict(models='codex', claude_cache_5m=False), dict(models='codex', judge_inline=False), dict(models='codex', judge_max_px=1024),
           dict(models='codex', hero_second='claude'), dict(models='codex', review_effort='xhigh'), dict(models='codex', no_codex=False),
           dict(models='codex', scene_cfg=dict(models='codex', frames=9)),
           dict(models='claude', hero_second='claude'), dict(models='claude', no_codex=True), dict(models='claude', authors='claude'),
           dict(models='claude', topup=2), dict(models='claude', pool='hi'), dict(models='claude', home_reserve=5), dict(models='claude', fable=False),
           dict(models='claude', review_effort='max'), dict(models='claude', graphic_cfg=dict(models='claude')))
if stamp_of(dict(models='codex')) is not None and stamp_of(dict(models='claude')) is not None:
    for i, (cfg, mode, key) in enumerate(REFUSED):
        for more in ((), ('--check-config',)):
            p = mkrun('refused_%d' % i, cfg, *more)
            assert p.returncode != 0 and p.stderr.startswith('invalid config: `models` is %s and %s is ' % (mode, key)) and p.stderr.strip().count('\n') == 0, \
                (cfg, more, p.returncode, p.stderr)
        print('mkrun refused  %s: %s' % (json.dumps(cfg), p.stderr.strip()[len('invalid config: '):][:110]))
    assert listing() == before, 'a config that contradicts its mode leaves nothing on the disk: %s' % sorted(set(listing()) ^ set(before))
    for cfg in ALLOWED:
        p = mkrun('allowed', cfg, '--check-config')
        assert p.returncode == 0, 'a key without effect in the mode, or one that says what the mode says, is allowed: %s: %s' % (cfg, p.stderr)
    assert listing() == before
    print('mkrun allowed  %d configs, among them: %s' % (len(ALLOWED), '; '.join(json.dumps(c) for c in ALLOWED[:7])))
# a run of both tools asks none of this: needs.py is not even loaded. It is loaded, and asked, for a run of one tool
# and for a run whose config hands a `models` on to other runs (scene_cfg, graphic_cfg, at any depth).
ASKED = ('import sys, runpy; sys.path.insert(0, sys.argv[1]); import c2vtree; sys.argv = sys.argv[2:]\n'
         'stand = "--stand-in" in sys.argv\n'
         'def spy():\n'
         '    import needs\n'
         '    real = needs.refusals\n'
         '    needs.refusals = lambda cfg, mode=None: print("ASKED", mode) or (["stand-in sentence for %s" % mode] if stand else real(cfg, mode))\n'
         'if "--spy" in sys.argv:\n'
         '    spy()\n'
         'sys.argv = [x for x in sys.argv if x not in ("--spy", "--stand-in")]\n'
         'try:\n'
         '    runpy.run_path(sys.argv[0], run_name="__main__")\n'
         'finally:\n'
         '    print("NEEDS", "needs" in sys.modules)\n')


def asked(name, cfg, *more):
    cmd = [py, '-c', ASKED, str(tree), str(c2vtree.find('mkrun.py', tree)), str(pool), name, '--no-auth', '--hi', '2', '--med', '3', '--config', json.dumps(cfg)]
    p = subprocess.run(cmd + list(more), capture_output=True, text=True)
    return p, [x for x in p.stdout.splitlines() if x.startswith(('ASKED', 'NEEDS'))]


if siteconf.site().backend == 'slurm' and siteconf.site().models_mode == 'both':
    for i, cfg in enumerate(({}, dict(frames=9), dict(models='both'), dict(scene_cfg=dict(frames=9)), dict(graphic_cfg=dict(scene_cfg=dict(frames=9))),
                             dict(models=None), dict(scene_cfg=dict(models=None, frames=9)), dict(graphic_cfg=dict(scene_cfg=dict(models=None))))):      # (null names no mode)
        p, lines = asked('unasked_%d' % i, cfg, '--check-config')
        assert p.returncode == 0 and lines == ['NEEDS False'], 'a run of both tools that hands no mode on: needs.py is not loaded: %s %s %s' % (cfg, lines, p.stderr)
        p, lines = asked('unasked_%d' % i, cfg, '--check-config', '--spy', '--stand-in')
        assert p.returncode == 0 and lines == ['NEEDS True'], 'needs.refusals is not asked, even where it is in reach and would refuse: %s %s' % (cfg, lines)
    for i, (cfg, mode) in enumerate(((dict(models='codex'), 'codex'), (dict(models='claude'), 'claude'), (dict(scene_cfg=dict(models='codex')), 'both'),
                                     (dict(graphic_cfg=dict(models='both')), 'both'), (dict(graphic_cfg=dict(scene_cfg=dict(models='claude'))), 'both'))):
        # the answer here is a stand-in for needs.refusals (it refuses whatever it is asked): the question is whether mkrun.py asks, with which mode, and stops on a sentence
        p, lines = asked('asked_%d' % i, cfg, '--spy', '--stand-in')
        assert p.returncode != 0 and lines == ['ASKED ' + mode, 'NEEDS True'] and p.stderr.strip() == 'invalid config: stand-in sentence for ' + mode, (cfg, lines, p.stderr)
        p, lines = asked('asked_%d' % i, cfg, '--check-config', '--spy')      # the same question with the tree's own needs.refusals
        assert lines[0] == 'ASKED ' + mode, (cfg, lines)
    # a run of both tools whose scenes or graphics are told another mode: one run, one mode. Refused at --check-config and at mkrun.py in one sentence
    # that names the key with its whole path, and nothing is made (needs.refusals of the part of the logins, asked with the mode `both`)
    for i, (cfg, key) in enumerate(((dict(scene_cfg=dict(models='codex')), 'scene_cfg.models'), (dict(models='both', scene_cfg=dict(models='codex')), 'scene_cfg.models'),
                                    (dict(models='both', graphic_cfg=dict(models='claude')), 'graphic_cfg.models'),
                                    (dict(graphic_cfg=dict(scene_cfg=dict(models='claude'))), 'graphic_cfg.scene_cfg.models'))):
        for more in (('--check-config',), ()):
            p, lines = asked('told_%d' % i, cfg, *more)
            assert p.returncode != 0 and p.stderr.startswith('invalid config: ') and p.stderr.strip().count('\n') == 0 and '`%s`' % key in p.stderr and 'leave' in p.stderr, \
                (cfg, more, p.returncode, p.stderr)
        print('mkrun refused  %s: %s' % (json.dumps(cfg), p.stderr.strip()[:150]))
    for i, cfg in enumerate((dict(graphic_cfg=dict(models='both')), dict(models='both', scene_cfg=dict(models='both', graphic_cfg=dict(models='both'))))):
        p, lines = asked('same_%d' % i, cfg, '--check-config')
        assert p.returncode == 0, 'a config handed on that names the mode of its run is that run\'s: %s %s' % (cfg, p.stderr)
    assert listing() == before, sorted(set(listing()) ^ set(before))

# the stamp is complete before the run can be seen anywhere: at the moment mkrun.py opens POOL/runs.txt to add the run,
# RUN/stamp.json is there whole (written under another name in the folder and renamed) and so is nothing half of it
SEEN = ('import builtins, json, os, runpy, sys; sys.path.insert(0, sys.argv[1]); import c2vtree; sys.argv = sys.argv[2:]\n'
        'real = builtins.open\n'
        'def spy(file, mode="r", *a, **kw):\n'
        '    if os.path.basename(os.fsdecode(file)) == "runs.txt" and "a" in mode:\n'
        '        run = os.path.join(sys.argv[1], sys.argv[2])\n'
        '        names = sorted(os.listdir(run))\n'
        '        stamp = json.loads(real(os.path.join(run, "stamp.json")).read()) if "stamp.json" in names else None\n'
        '        print("REGISTER", json.dumps(dict(stamp=stamp, half=[n for n in names if "stamp" in n and n != "stamp.json"], config="config.json" in names)))\n'
        '    return real(file, mode, *a, **kw)\n'
        'builtins.open = spy\n'
        'runpy.run_path(sys.argv[0], run_name="__main__")\n')
for name, cfg, more in (('seen_codex', dict(models='codex'), ()), ('seen_claude', dict(models='claude'), ()), ('seen_plain', {}, ()), ('seen_held', dict(models='codex'), ('--hold',))):
    want = stamp_of(cfg)
    if want is None:
        continue
    cmd = [py, '-c', SEEN, str(tree), str(c2vtree.find('mkrun.py', tree)), str(pool), name, '--no-auth', '--hi', '2', '--med', '3', '--config', json.dumps(cfg)]
    p = subprocess.run(cmd + list(more), capture_output=True, text=True)
    lines = [json.loads(x[len('REGISTER '):]) for x in p.stdout.splitlines() if x.startswith('REGISTER ')]
    assert p.returncode == 0 and on_disk(pool / name) == want, (name, p.stderr)
    registered = str(pool / name) in (pool / 'runs.txt').read_text().split('\n')
    assert registered == (not more) and lines == ([] if more else [dict(stamp=want or None, half=[], config=True)]), \
        'when the run is added to runs.txt its stamp.json is complete: %s %s' % (name, lines)
    assert not [n for n in os.listdir(pool / name) if 'stamp' in n and n != 'stamp.json'], 'nothing half is left'
src = c2vtree.find('mkrun.py', tree).read_text()
assert src.index('fileio.write_json_sorted(run / siteconf.MADE, made)') < src.index("(run / 'config.json').write_text(") < src.index("with open(pool / 'runs.txt', 'a') as f:")
import fileio  # noqa: E402
half = []
real_replace = Path.replace
Path.replace = lambda self, target: half.append((self.name, Path(target).name, json.loads(self.read_text()))) or real_replace(self, target)
try:
    fileio.write_json_sorted(root / 'net' / 'stamp.json', SLURM('codex'))
finally:
    Path.replace = real_replace
assert half == [('.stamp.json.tmp', 'stamp.json', SLURM('codex'))], 'the stamp is written under another name and renamed: never a half file: %s' % half

# before the preflight mkrun.py tells profiles.py the mode of a run of one tool, and nothing for a run of both
src = c2vtree.find('mkrun.py', tree).read_text()
assert src.count("    profiles.models(made['models'])\n") == 1 and src.count('profiles.models(') == 1
assert src.index('made = siteconf.stamp(cfg)') < src.index("profiles.models(made['models'])") < src.index('check = profiles.preflight(cfg, o.script, profile)')
TOLD = ('import sys, runpy; sys.path.insert(0, sys.argv[1]); import c2vtree, profiles; had = hasattr(profiles, "models"); '
        'profiles.models = lambda *a, **kw: print("TOLD", had, a, kw); sys.argv = sys.argv[2:]; runpy.run_path(sys.argv[0], run_name="__main__")')
GONE = ('import sys, runpy; sys.path.insert(0, sys.argv[1]); import c2vtree, profiles; vars(profiles).pop("models", None); '
        'sys.argv = sys.argv[2:]; runpy.run_path(sys.argv[0], run_name="__main__")')


def told(code, name, cfg):
    cmd = [py, '-c', code, str(tree), str(c2vtree.find('mkrun.py', tree)), str(pool), name, '--no-auth', '--hi', '2', '--med', '3', '--config', json.dumps(cfg)]
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p, [x for x in p.stdout.splitlines() if x.startswith('TOLD')]


HAS = hasattr(profiles, 'models')                   # (this tree alone has no such function; a tree with the rules of a one-tool run has it)
plain = mkrun('told_plain', {})
for name, cfg in (('t_plain', {}), ('t_both', dict(models='both')), ('t_codex', dict(models='codex')), ('t_claude', dict(models='claude'))):
    want = stamp_of(cfg)
    if want is None:
        continue
    p, lines = told(TOLD, name, cfg)
    assert p.returncode == 0, p.stderr
    mode = want.get('models', 'both')
    assert lines == ([] if mode == 'both' else ["TOLD %s ('%s',) {}" % (HAS, mode)]), (name, lines)
    g, none = told(GONE, name + '_gone', cfg)
    assert g.returncode == 0 and not none, 'a tree without profiles.models: nothing is called, the run is made: %s' % g.stderr
    if mode == 'both' and not cfg:
        assert (p.stdout.replace(name, 'N'), p.stderr) == (plain.stdout.replace('told_plain', 'N'), plain.stderr) == (g.stdout.replace(name + '_gone', 'N'), g.stderr), \
            'a run of both tools: mkrun.py prints what it prints with no such function in reach'
    print('mkrun %-10s profiles.models: %s' % (name, lines[0] if lines else 'not called'))
assert list(inspect.signature(profiles.preflight).parameters) == ['cfg', 'script', 'name']
assert '\n    check = profiles.preflight(cfg, o.script, profile)\n' in c2vtree.find('mkrun.py', tree).read_text()


# ---------------------------------------------------------------- 2. the start of a scheduler
def bound(name, cfg, made=None, text=None):
    """A run folder, and this process bound to it as a scheduler is before its start."""
    r = root / name
    r.mkdir()
    write(r / 'config.json', cfg)
    if made is not None:
        write(r / 'stamp.json', made)
    if text is not None:
        (r / 'stamp.json').write_text(text)
    pin(r)
    lib.C.RUN, lib.C.S, lib.C.Q = r, r / 's', r / 'q'
    lib.C.CFG = None
    forget()
    return r


for name, cfg, made, mode in (('s1', {}, None, 'both'), ('s2', dict(models='both'), None, 'both'), ('s3', dict(models='codex'), SLURM('codex'), 'codex'),
                              ('s4', dict(models='codex', frames=9, backend='local'), dict(backend='local', models='codex'), 'codex'), ('s5', dict(models='claude', backend='local'), dict(backend='local', models='claude'), 'claude'),
                              ('s6', dict(backend='local'), dict(backend='local', models='both'), 'both')):      # (a local run names its backend in its config: the witness, siteconf.backend_held)
    r = bound(name, cfg, made)
    lib.start_mode()
    assert lib.models_mode() == mode and lib.own_stamp() == on_disk(r), name
for name, cfg, made, text, words in (('n1', dict(models='codex'), None, None, ('`models`: "codex"', 'no stamp.json')),
                                     ('n2', dict(models='codex'), SLURM('claude'), None, ('`models`: "codex"', 'its stamp says "claude"')),
                                     ('n3', dict(models='both'), SLURM('codex'), None, ('`models`: "both"', 'its stamp says "codex"')),
                                     ('n4', {}, None, 'not json', ('stamp mismatch',)),
                                     ('n5', {}, None, '{"models": "codex"}', ('stamp mismatch', 'not the stamp of a run')),
                                     ('n6', dict(models='codex'), None, '[]', ('stamp mismatch',)),
                                     # the other half (a ruled change of this test's expectation: these two started in the mode of the stamp before): a stamp of one
                                     # tool beside a config that names no mode. No door makes such a run, so the stamp was laid there later
                                     ('n7', {}, SLURM('codex'), None, ('its stamp says "codex"', 'its config names no `models`', 'this stamp was put there later')),
                                     ('n8', dict(frames=9), dict(backend='local', models='claude'), None, ('its stamp says "claude"', 'its config names no `models`'))):
    r = bound(name, cfg, made, text)
    before = sorted(os.listdir(r))
    said = refused(lib.stamp_checks, Mismatch, str(r), *words)
    assert '\n' not in said, 'one line'
    forget()
    refused(lambda: lib.init(r), Mismatch, 'stamp mismatch')
    forget()
    lib.ENDS[0] = True                              # in a driver that has said lib.end_as_scene() (drivers/film.py) the start ends the process: that line on stderr and 78
    try:
        ended(lambda: lib.init(r), 'stamp mismatch', str(r))
    finally:
        lib.ENDS[0] = False
    assert sorted(os.listdir(r)) == before, 'a run that does not start is not written into: %s' % name
src = c2vtree.find('sched.py', tree).read_text()
assert 'lib.init(RUN, TERM)\n    except lib.release.Mismatch as exc:' in src and 'return 78' in src, 'the scene scheduler says the line and ends with 78, as for another install'

# a film without a stamp: none of its scene runs has one (seen once, at the film's start)
for name in ('sa', 'sb'):
    (root / name).mkdir()
r = bound('film0', dict(scene_runs=['sa', 'sb']))
lib.start_mode()
write(root / 'sb' / 'stamp.json', SLURM('codex'))
forget()
assert '\n' not in refused(lib.stamp_checks, Mismatch, str(r), 'scene run sb', '"models": "codex"', 'no stamp')
r = bound('film1', dict(scene_runs=['sa', 'sb'], models='claude'), SLURM('claude'))
lib.start_mode()                                    # a film with a stamp hands its own to each scene: what a held scene has does not count
(root / 'sb' / 'stamp.json').write_text('{}')
r = bound('film2', dict(scene_runs=['sa', 'sb']))
refused(lib.stamp_checks, Mismatch, 'stamp mismatch')
(root / 'sb' / 'stamp.json').unlink()

# read once: what a start reads, each file once, and after the start nothing, whatever becomes of the files
real_read, conf_reads = lib.read_json, []


def counting_read(p, *a, **kw):
    if Path(p).name == 'config.json':
        conf_reads.append(Path(p).parent.name)
    return real_read(p, *a, **kw)


lib.read_json = counting_read
PLAIN = [(k, 'plain') for k in (THERE if (pool / 'plain' / 'stamp.json').exists() else MISSING)]       # one look at the run pool/plain of part 1
net = Looks()
net.__enter__()
try:
    r = bound('once', dict(frames=9))
    del conf_reads[:], net.stamps[:]
    lib.start_mode()
    assert conf_reads == ['once'], 'a start reads the config once: %s' % conf_reads
    assert net.stamps == [(k, 'once') for k in MISSING], 'the one look of a run without a stamp, at the file system: %s' % net.stamps
    del net.stamps[:]
    write(r / 'stamp.json', SLURM('codex'))         # a stamp that appears while the run works
    del net.stamps[:]                               # (what this test did itself)
    scene = root / 'sa'
    cfg = dict(frames=9)
    lib.hand_stamp(scene, cfg)
    assert (lib.models_mode(), lib.seat('claude'), lib.seat('codex', author=True), lib.codex_off(), lib.claude_off(), lib.models_note('HERO.md')) == \
        ('both', 'claude', 'codex', False, False, '')
    assert lib.sat_by(dict(model='claude'), 'claude') == dict(model='claude') and lib.review_effort('claude') == (None, 'cli default') and lib.reader_text('x', []) == 'x'
    assert net.stamps == [], 'a film of both tools hands nothing and looks at nothing: %s' % net.stamps
    assert cfg == dict(frames=9) and not (scene / 'stamp.json').exists(), 'a film of both tools hands nothing'
    del net.stamps[:]                               # (this test's own look, the line above)
    assert lib.cfg('frames') == 9 and lib.cfg('no_codex', False) is False and lib.cfg('review_effort') is None
    for i in range(300):                            # the questions a scheduler asks all the time
        lib.seat('codex'), lib.seat('claude', author=True), lib.codex_off(), lib.claude_off(), lib.models_mode(), lib.own_stamp(), lib.sat_by({}, 'codex')
    lib.start_mode()
    assert conf_reads == ['once'], 'the default path reads no config after the start: %s' % conf_reads
    assert net.stamps == [], 'after the start nothing reaches a stamp.json, whatever is asked and how often: %s' % net.stamps
    assert lib.models_mode(r) == 'both' and lib.models_mode(pool / 'plain') == lib.models_mode(pool / 'plain') == siteconf.stamp({}).get('models', 'both')
    assert net.stamps == PLAIN, 'another run is looked at when it is asked, once: %s' % net.stamps
    r = bound('once3', dict(frames=9, models='both'))
    lib.release.verify(r)                           # as lib.init does it: the check of the install, then the start
    del conf_reads[:], net.stamps[:]
    lib.start_mode()
    assert conf_reads == [] and lib.C.CFG is None, 'a start after the check of the install reads no config.json: it takes the one that check has just read: %s' % conf_reads
    assert net.stamps == [(k, 'once3') for k in MISSING], net.stamps
    assert lib.cfg('frames') == 9 and conf_reads == ['once3'], 'the first question reads the config, as it did before the modes: %s' % conf_reads
    write(r / 'config.json', dict(frames=9, models='codex'))      # the config the check has read is the one that counts: a start holds what the install was checked with
    forget()
    lib.start_mode()
    lib.release.READ[:] = None, None                # no check of the install before it: the start takes the config lib.cfg() keeps
    lib.C.CFG = None
    refused(lib.start_mode, Mismatch, '`models`: "codex"', 'no stamp.json')
    src = c2vtree.find('release.py', tree).read_text()
    assert src.count('READ[:] = run, cfg') == 1 and "            cfg = json.loads((run / 'config.json').read_text())\n            READ[:] = run, cfg\n" in src, \
        'the check of the install hands on the config it read by itself, and no other'
    # what is added to pool/release.py is two assignments and nothing else: no call, no process, no look at a file. The list and the one line that fills it are
    # the only places of that file that name READ, and in the programs of the tree nothing but lib.start_mode reads it
    code = [x.split('#')[0] for x in src.split('\n')]
    assert [x.rstrip() for x in code if re.search(r'\bREAD\b', x)] == ['READ = [None, None]', '            READ[:] = run, cfg'], [x for x in code if 'READ' in x]
    users = {str(q.relative_to(tree)): n for q in tree.rglob('*.py') if '__pycache__' not in q.parts and q.relative_to(tree).parts[0] != 'tests'
             for text in [q.read_text()] if 'READ' in text and q.name != 'release.py'
             for n in [sum((isinstance(x, ast.Attribute) and x.attr == 'READ' and getattr(x.value, 'attr', getattr(x.value, 'id', None)) == 'release')
                           or (isinstance(x, ast.ImportFrom) and x.module == 'release' and any(a.name in ('READ', '*') for a in x.names)) for x in ast.walk(ast.parse(text)))] if n}
    assert users == {'common/lib.py': 1} and inspect.getsource(lib.start_mode).count('release.READ') == 1, 'one reader of what the check keeps: %s' % users
    # whose config: the start takes what the check kept only when it is the read of THIS run folder, spelled as C.RUN is spelled (two paths compared as paths: no file
    # is looked at). In every other case it reads the run's own config through lib.cfg(), as it did before the check handed anything on
    plain = bound('once4_plain', dict(frames=9))                # another run, of both tools, whose config names no mode: it would start
    r = bound('once4', dict(frames=9, models='codex'))          # this run has no stamp and its config names a mode: it must not start
    for kept, why in (([plain, dict(frames=9)], 'what the check read of another run'), ([str(r), dict(frames=9)], 'the folder as a string'),
                      ([r.parent / 'x' / '..' / r.name, dict(frames=9)], 'the folder spelled another way'), ([], 'an empty list'), ([r], 'a list of one'),
                      ([None, None], 'no check of the install before this start'), ([r, None], 'no config kept'), ([r, [9]], 'a config that is no object')):
        lib.release.READ[:] = kept
        lib.C.CFG = None
        forget()
        del conf_reads[:]
        refused(lib.start_mode, Mismatch, str(r), '`models`: "codex"', 'no stamp.json')
        assert conf_reads == ['once4'], '%s is not the read of this run: the start reads the run\'s own config.json, once: %s' % (why, conf_reads)
    lib.release.READ[:] = r, dict(frames=9)                     # the read of this run is taken, and no config.json is read
    lib.C.CFG = None
    forget()
    del conf_reads[:]
    lib.start_mode()
    assert conf_reads == [] and lib.C.CFG is None, conf_reads
    # a planted fault: a start that took whatever read is kept would start this run on the config of the other one; the cases above tell the two apart
    lib.release.READ[:] = plain, dict(frames=9)
    forget()
    planted, scope = inspect.getsource(lib.start_mode).replace(' and read[0] == C.RUN', ''), {}
    assert inspect.getsource(lib.start_mode).count(' and read[0] == C.RUN') == 1, 'the start asks whose read it is, in one place'
    exec(planted, vars(lib), scope)
    scope['start_mode']()
    refused(lib.start_mode, Mismatch, str(r), '`models`: "codex"', 'no stamp.json')
    # no shared change: what the check keeps is the object it read, as it read it. The check does not change it after it has kept it, the start only reads it
    # (a scene, a film without a stamp and its scenes, a film with a stamp and the names of its scenes), and lib.cfg() reads an object of its own at its first question
    for name, conf, made in (('keep1', dict(frames=9, scene_cfg=dict(frames=3), graphic_cfg=dict(frames=2)), None),
                             ('keep2', dict(frames=8, scene_runs=['sa', 'sb'], film_text='A lamp on a desk.'), None),
                             ('keep3', dict(frames=7, models='codex', scene_runs=['keep3_a', 'keep3_b'], film_text='A lamp on a desk.'), SLURM('codex'))):
        r = bound(name, conf, made)
        lib.release.verify(r)
        kept, text = lib.release.READ[1], (r / 'config.json').read_text()
        was = json.dumps(kept, sort_keys=True)
        assert lib.release.READ[0] is r and kept == conf and was == json.dumps(json.loads(text), sort_keys=True), 'the check keeps what it read of the run: %s' % lib.release.READ
        del conf_reads[:]
        lib.start_mode()
        assert conf_reads == [] and lib.C.CFG is None, 'the start reads no config.json and leaves lib.cfg() its own first read: %s' % conf_reads
        assert lib.cfg('frames') == conf['frames'] and conf_reads == [name] and lib.C.CFG is not kept and lib.C.CFG == kept, conf_reads
        lib.C.CFG['frames'] = 0                                 # what lib keeps is another object: a change of it does not reach what the check read
        assert lib.release.READ[1] is kept and json.dumps(kept, sort_keys=True) == was and (r / 'config.json').read_text() == text, 'the config the check read was changed: %s' % kept
    body = inspect.getsource(lib.start_mode) + inspect.getsource(lib.stamp_checks) + inspect.getsource(lib.stamp_held)      # (stamp_held: the comparison stamp_checks asks)
    assert not re.search(r'\b(?:run_cfg|read)\s*\[[^\]]*\]\s*(?:[-+*/|&]?=)(?!=)|\b(?:run_cfg|read)\.(?!get\()\w+\(|\bdel\s+(?:run_cfg|read)\b', body.replace('release.READ', '')), \
        'lib.start_mode, lib.stamp_checks and lib.stamp_held only read the config they are handed (get and [] for reading): no item is set, nothing else is called on it'
    r = bound('film3', dict(scene_runs=['sa', 'sb']))
    del conf_reads[:], net.stamps[:]
    lib.start_mode()
    lib.start_mode()
    assert conf_reads == ['film3'], conf_reads
    assert net.stamps == [(k, name) for name in ('film3', 'sa', 'sb') for k in MISSING], 'a film without a stamp looks at its own and at each scene run once: %s' % net.stamps
    del net.stamps[:]
    r = bound('film4', dict(scene_runs=['sa', 'sb'], models='codex'), SLURM('codex'))
    del conf_reads[:], net.stamps[:]
    lib.start_mode()
    assert conf_reads == ['film4'], conf_reads
    assert net.stamps == [(k, 'film4') for k in THERE], 'a film with a stamp looks at its own only, once: it is found and opened: %s' % net.stamps
    # A run that was started with a stamp and whose stamp then goes, breaks or says something else. The keeper tells what the
    # folder says. The seam holds the stamp this process STARTED the run with: every question about the mode is answered from it for the life of the process and
    # asks nobody, and the keeper's answer is held against it only where something of the run would start (lib.still_made: lib.new_session, lib.submit,
    # lib.hand_stamp), where a difference is a refusal with one sentence. The whole stamp is compared, its backend and its mode: this is the one place that judges
    # a changed stamp. Never the keeper's new answer in a living process, and never a session under the old one either.
    real_made, asked = siteconf.made, []
    LOCAL = lambda mode: dict(backend='local', models=mode)      # noqa: E731

    def keeper(run, fresh=False):
        """The keeper of this tree, with its questions counted. The earlier keeper answers from memory, so what the folder says now cannot arrive through it: for that tree the
        answer of a keeper that tells the truth is planted here once the file was changed (what the file says now, or its error)."""
        asked.append(Path(run).name)
        return on_disk(run) if TRUTH[0] else real_made(run, fresh)

    def started(name, change, *words, counts=True, made=None):
        """One run, started with the stamp `made` (slurm and codex when not given); then `change` is done to its stamp.json. Returns the sentence of the refusal.
        counts: also hold how often the keeper is asked (the plant below is shown once by its questions and once by the mode alone)."""
        made = made or SLURM('codex')
        mode = made['models']
        r = bound(name, dict(dict(models=mode) if mode != 'both' else dict(frames=9), **(dict(backend=made['backend']) if made['backend'] != 'slurm' else {})), made)      # (a local run names its backend in its config, as every door that makes one writes it)
        TRUTH[0] = False
        lib.start_mode()
        del net.stamps[:], net.holds[:], asked[:]
        seam = lambda: (lib.models_mode(), lib.claude_off(), lib.codex_off(), lib.seat('claude'), lib.seat('claude', author=True), lib.seat is lib.ONE['seat'],      # noqa: E731
                        lib.own_stamp(), lib.started_stamp(), lib.sat_by(dict(model='claude'), 'claude'), lib.BOUND)
        want = dict(codex=('codex', True, False, 'codex', 'codex', True, made, made, dict(model='claude', tool='codex'), [str(r), 'codex']),
                    both=('both', False, False, 'claude', 'claude', False, made, made, dict(model='claude'), [str(r), 'both']))[mode]
        for i in range(40):
            assert seam() == want, seam()
        assert not counts or (asked == [] and net.stamps == [] and net.holds == []), 'after the start a question about the mode asks nobody and reaches no file: %s %s %s' % (asked, net.stamps, net.holds)
        lib.still_made()                                # where something would start: one question to the keeper; the folder says what it said
        assert not counts or (asked == [name] and net.stamps == [] and net.holds == ([('os.stat', name)] if HOLDS else [])), (asked, net.stamps, net.holds)
        change(r)
        TRUTH[0] = not HOLDS
        del asked[:], net.stamps[:], net.holds[:]
        for i in range(40):
            assert seam() == want, 'the stamp this process started the run with is its stamp for life, whatever the folder says now: %s' % (seam(),)
        assert not counts or (asked == [] and net.stamps == [] and net.holds == []), 'and no question about the mode asks the keeper or reaches the file: %s %s %s' % (asked, net.stamps, net.holds)
        before = sorted(str(q.relative_to(r)) for q in r.rglob('*'))
        said = []
        for i in range(3):                              # every time something would start, not once
            try:
                lib.still_made()
            except lib.StampChanged as exc:
                said.append(str(exc))
                assert exc.only and exc.resume == ['put %s back as the run was made: %s; then python3 %s %s --resume'
                                                   % (r / 'stamp.json', json.dumps(made, sort_keys=True), c2vtree.find('gate.py', tree), r)], exc.resume
            else:
                raise AssertionError('%s: the folder no longer holds the stamp the run was started with and something of the run may start' % name)
        assert not isinstance(lib.StampChanged('x'), Exception) and not issubclass(lib.StampChanged, (SystemExit, lib.NoHome, Mismatch)), \
            'a refusal that the handlers of an advisory step catch would be a seat left out while the run goes on'
        head = 'stamp changed for %s: this process started the run as backend "%s", models "%s" and %s now says ' % (r, made['backend'], mode, r / 'stamp.json')
        assert all('\n' not in x and x.startswith(head) and x.endswith('; nothing of the run is started until the file says the same again') for x in said) \
            and all(w in said[0] for w in words), (said, words)
        assert seam() == want and sorted(str(q.relative_to(r)) for q in r.rglob('*')) == before, 'a refusal changes no seat and writes nothing into the run'
        assert not counts or len(asked) == 3, 'one question to the keeper each time something would start: %s' % asked
        return said[0]

    TRUTH = [False]
    siteconf.made = keeper
    try:
        gone = started('once2', lambda r: (r / 'stamp.json').unlink(), 'now says nothing: the file is gone;')
        started('once2b', lambda r: (r / 'stamp.json').write_text('broken'), 'now says what is no stamp (', 'is not the stamp of a run')
        started('once2c', lambda r: (r / 'stamp.json').write_text('{"models": "codex"}'), 'now says what is no stamp (', 'is not the stamp of a run')
        started('once2d', lambda r: write(r / 'stamp.json', SLURM('claude')), 'now says backend "slurm", models "claude";')
        started('once2e', lambda r: write(r / 'stamp.json', LOCAL('both')), 'now says backend "local", models "both";')
        # the whole stamp is compared: a stamp that keeps the mode and names another backend is a difference, in both directions
        started('once2f', lambda r: write(r / 'stamp.json', LOCAL('codex')), 'now says backend "local", models "codex";')
        started('once2j', lambda r: write(r / 'stamp.json', SLURM('codex')), 'as backend "local", models "codex"', 'now says backend "slurm", models "codex";', made=LOCAL('codex'))
        # a run of the other backend in the mode both has a stamp too: its mode is `both` before and after, and the stamp that goes is seen all the same
        gone_local = started('once2i', lambda r: (r / 'stamp.json').unlink(), 'as backend "local", models "both"', 'now says nothing: the file is gone;', made=LOCAL('both'))
        started('once2k', lambda r: write(r / 'stamp.json', SLURM('both')), 'now says backend "slurm", models "both";', made=LOCAL('both'))      # (a file that says what no file says)
        started('once2l', lambda r: write(r / 'stamp.json', LOCAL('codex')), 'now says backend "local", models "codex";', made=LOCAL('both'))
        # a process that started a run without a stamp asks nothing where something would start, whatever appears in its folder (the default path)
        for name, late in (('once2g', SLURM('codex')), ('once2h', LOCAL('both'))):
            r = bound(name, dict(frames=9), None)
            TRUTH[0] = False
            lib.start_mode()
            write(r / 'stamp.json', late)
            TRUTH[0] = not HOLDS
            del asked[:], net.stamps[:], net.holds[:]
            for i in range(40):
                lib.still_made()
            assert asked == [] and lib.models_mode() == 'both' and lib.seat is lib.SEAT['seat'] and lib.started_stamp() == {}, (name, asked)
            assert [x for x in net.stamps if x[0] != 'open'] == [] and net.holds == [], 'no look at a file where a session of a run without a stamp would start: %s %s' % (net.stamps, net.holds)
            TRUTH[0] = False                        # a new process sees the stamp that appeared: one that names one tool beside a config that names no mode starts nothing
            forget()
            if late['models'] != 'both':
                LATE = refused(lib.start_mode, Mismatch, str(r), 'its stamp says "%s"' % late['models'], 'its config names no `models`')
            else:                                   # ... and one that names another backend beside a config that names none starts nothing either (the witness of the backend: siteconf.backend_held)
                refused(lib.start_mode, Mismatch, str(r), 'its stamp says backend "local"', 'its config names no `backend`', 'this stamp was put there later')
        lib.C.RUN = None                                # no run bound: nothing started, nothing held
        assert lib.started_stamp() is None and lib.own_stamp() == {}
        lib.C.RUN = root / 'once2g'
        forget()
        assert lib.started_stamp() is None, 'a process that has not asked for the stamp of its run yet holds none'
        # the other backend: the config holds a witness of the backend (`backend`, written by every door that makes such a run), so a new process does not start a
        # local run of both whose stamp is gone as a run without a stamp
        r = root / 'once2i'
        lib.C.RUN, lib.C.CFG, TRUTH[0] = r, None, False
        forget()
        refused(lib.start_mode, Mismatch, str(r), '`backend`: "local"', 'no stamp.json says so', 'the file is gone', 'a run starts only with the stamp it was made with')
        write(r / 'stamp.json', LOCAL('both'))        # with the stamp back it starts as the local run it is
        forget()
        lib.start_mode()
        assert lib.started_stamp() == LOCAL('both') and lib.models_mode() == 'both'
        lib.still_made()
        # a new process (the scheduler that a node starts again) reads the folder: with the stamp back it starts in the mode; without it the start refuses, because
        # the config of a run of one tool names its mode (pool/mkrun.py, lib.hand_stamp, lib.like_parent)
        r = root / 'once2'
        lib.C.RUN, lib.C.CFG, TRUTH[0] = r, None, False
        forget()
        refused(lib.start_mode, Mismatch, str(r), '`models`: "codex"', 'no stamp.json', 'the stamp is gone', 'a run starts only with the stamp it was made with')
        write(r / 'stamp.json', SLURM('codex'))
        forget()
        lib.start_mode()
        lib.still_made()
        assert lib.models_mode() == 'codex'
        # the plant: a seam that takes the keeper's new answer (an own_stamp that asks the keeper each time, as before that rule) is seen by the cases above
        real_own, scope = lib.own_stamp, {}
        exec('def own_stamp():\n    if C.RUN is None:\n        return {}\n    made = dict(siteconf.made(C.RUN))\n    _MADE.clear()\n    _MADE[str(C.RUN)] = made\n'
             '    if BOUND[0] != str(C.RUN) or BOUND[1] != made.get("models"):\n        bind(made)\n    return made\n', vars(lib), scope)
        lib.own_stamp = scope['own_stamp']
        try:
            for name, counts, word in (('once2p', True, 'asks nobody'), ('once2q', False, 'its stamp for life')):
                try:
                    started(name, lambda r: (r / 'stamp.json').unlink(), 'is gone', counts=counts)
                except AssertionError as exc:
                    assert word in str(exc), 'the plant is seen, but not where it was expected (%s): %s' % (word, exc)
                    print('PLANT a seam that takes the keeper\'s new answer is seen (%s): %s' % ('by its questions' if counts else 'by the mode alone', ' '.join(str(exc).split())[:150]))
                else:
                    raise AssertionError('a seam that takes the keeper\'s new answer passes the cases of a stamp that goes')
        finally:
            lib.own_stamp = real_own
    finally:
        siteconf.made = real_made
        TRUTH[0] = False
    print('STARTED a run started with a stamp whose stamp goes, breaks, names another mode or another backend (12 cases; slurm and codex, local and codex, local and both): '
          'the seam answers what the process started with for its life and asks nobody; where something would start, one question to the keeper and the refusal: %s' % gone)
    print('STARTED the same for a run of the backend local in the mode both: %s' % gone_local)
    print('STARTED a new process does not start a local run of both whose stamp is gone as a run without a stamp: its config names the backend (the witness), and '
          'the start refuses in one sentence; with the stamp back it starts. A local stamp laid into a run of slurm and both is refused by a new process as well')
    print('OTHER HALF a stamp of one tool that appears in a living run of both is not seen by that process; the process that starts next refuses it: %s' % LATE)
finally:
    net.__exit__()
    lib.read_json = real_read

# The refusal is raised in the thread that would start something. Raised off the main thread it would end that thread and not the run, so: no thread of a
# scheduler's or a film's process makes a session, queues a task or hands a stamp. The places of those programs (sched.py, drivers/, lanework/, filmwork/, checks/,
# common/ and the programs of the root) that start a thread or a pool are the ones below, and what each runs reaches none of the three doors: lib's own beat
# (lib.guard alone), two pools that make evidence pictures (evidence.derive: ffmpeg), one that copies delivered frames, and the bill's pool of processes.
STARTS = re.compile(r'\bThread\(|ThreadPoolExecutor\(|ProcessPoolExecutor\(|multiprocessing|\bos\.fork\(|\bTimer\(')
HERE = ('drivers', 'lanework', 'filmwork', 'checks', 'common')
threads = {}
for q in sorted(tree.rglob('*.py')):
    rel = q.relative_to(tree)
    if '__pycache__' in rel.parts or not (len(rel.parts) == 1 or rel.parts[0] in HERE):
        continue
    lines = [x.strip() for x in q.read_text().split('\n') if STARTS.search(x.split('#')[0])]
    if lines:
        threads[str(rel)] = lines
assert threads == {'common/lib.py': ['threading.Thread(target=_beat, daemon=True).start()'], 'drivers/film.py': ['with ThreadPoolExecutor(6) as ex:'],
                   'filmwork/revfilm.py': ['with ThreadPoolExecutor(max(1, int(copies))) as ex:', 'with ThreadPoolExecutor(6) as ex:'],
                   'usage.py': ['from multiprocessing import Pool']}, 'a new thread or pool in a scheduler\'s process: say what it runs, and that it starts nothing of the run: %s' % threads
DOORS = re.compile(r'\b(?:new_session|hand_stamp|submit|judge|_ask|still_made)\(')
beat = inspect.getsource(lib._beat)
assert not DOORS.search(beat) and 'guard()' in beat, 'lib\'s beat checks the install and the lease, and starts nothing'
src = c2vtree.find('film.py', tree).read_text()
assert src.count('ThreadPoolExecutor(6) as ex:\n        bad = sum(1 for r in ex.map(lambda job: evidence.derive(*job), jobs) if not r)\n') == 1
src = c2vtree.find('revfilm.py', tree).read_text()
assert src.count("ThreadPoolExecutor(6) as ex:\n            bad = sum(1 for r in ex.map(lambda job: f['evidence'].derive(*job), jobs) if not r)\n") == 1
assert src.count('ThreadPoolExecutor(max(1, int(copies))) as ex:\n        got = list(ex.map(one, jobs))\n') == 1
one = src[src.index('    def one(job):'):src.index('    with ThreadPoolExecutor(max(1, int(copies))) as ex:')]
assert not DOORS.search(one), 'the pool that copies delivered frames starts nothing of the run'
assert not DOORS.search(inspect.getsource(sys.modules['evidence'].derive if 'evidence' in sys.modules else __import__('evidence').derive)), 'evidence.derive runs one command and starts nothing of the run'
print('THREADS the threads and pools of a scheduler\'s or a film\'s process: %s; none of them reaches lib.new_session, lib.submit or lib.hand_stamp' %
      '; '.join('%s (%d)' % (k, len(v)) for k, v in sorted(threads.items())))

# A process that was refused ENDS. Its keeper may keep "no stamp" for good (a kept "no stamp" is not asked again), so a process that lived on would go on
# refusing after the file was put back: the sentence of the refusal and its way on (put the file back, then --resume: a new process) are true because no refused
# process lives on. The refusal is no Exception; the programs of a scheduler's process hold the five handlers of the table below that could take it, and each
# ends the process or hands it on: sched.py and drivers/film.py stop and wait (lib.stamp_wait: gate.py, exit code 2), the other three raise it again. No
# `finally` of these programs leaves by return, break or continue (which would drop it). Every other program ends on it with the sentence and exit code 1.
# A row of the table is a claim: this handler cannot keep the refusal. Each row carries its kind (`waits` or `raises`) and the handler's OWN CODE as ast reads
# it (held): its type, its name and the statements of its body. A statement put before a `raise` (an exit, a return, a call) fails at that row. The kind is read
# from the same statements (kind_of) and must be the one the row says, and the counts of the last line come from the rows. The table is fixed: it does not ask
# the tree what to expect. drivers/truthrun.py (the truth run) is one of the tree's programs; on a tree without it this test fails and says so.
# A handler whose type cannot be read (no plain name, no attribute, no tuple of those) fails with a sentence of its own, unless its whole body is one bare
# `raise` AND its type calls nothing (quiet): the type of a clause is code that runs when what was raised reaches the clause. The try of a handler of the
# table, and of a handler whose type cannot be read, has no `finally` that ends the process or raises (one that returns, breaks or continues fails for every
# try of these programs). And the names these readings lean on mean what they say: no program here binds BaseException, Exception, SystemExit,
# KeyboardInterrupt, GeneratorExit or isinstance to something else (binds), and none gives BaseException or the class of the refusal another name the simple
# way (renames). The reason of each row, in words:
#   common/lib.py         raises: stage() writes the record of the stage that stopped and raises again
#   drivers/film.py       waits:  main hands the refusal to lib.stamp_wait (the film stops and waits; the process ends with exit code 2) and returns that
#   drivers/truthrun.py   raises: _module(); the handler stands around ONE call, the load of one program of the kit (spec.loader.exec_module); it takes the
#                         half-loaded module's name out of sys.modules (a dict.pop with a default: it raises nothing and returns to the handler) and ends
#                         with a bare `raise`: what was raised goes on to the caller, the refusal included. The try has no `finally` and no `else` (the
#                         whole try is held once more below)
#   lanework/lookfarm.py  raises: the look after the farm; its FIRST statement raises again whatever is no Exception and no SystemExit (the refusal is
#                         neither). The row holds the handler up to that statement: what stands after it never sees the refusal (it is the look's own
#                         handling of an Exception)
#   sched.py              waits:  main, as the film: lib.stamp_wait, exit code 2


def bare_raise(x):
    """A `raise` with nothing after it: what was taken goes on as it is."""
    return isinstance(x, ast.Raise) and x.exc is None and x.cause is None


def type_names(t):
    """The names the type of a handler says, or None where it cannot be read: it is no plain name, no attribute (a dotted name) and no tuple of those."""
    dotted = lambda x: isinstance(x, ast.Name) or (isinstance(x, ast.Attribute) and dotted(x.value))      # noqa: E731
    parts = t.elts if isinstance(t, ast.Tuple) else [t]
    return [x.id if isinstance(x, ast.Name) else x.attr for x in parts] if all(dotted(x) for x in parts) else None


def quiet(t):
    """The type of a handler calls nothing: it is a name, with attributes and subscripts of a constant after it, or a tuple of those. No call, no lambda, no
    comprehension, no operator, no conditional, no starred, no walrus. A constant stands only as what a subscript asks for: a constant as the type itself makes
    Python raise TypeError in place of what reached the clause."""
    if isinstance(t, ast.Tuple):
        return all(quiet(x) for x in t.elts)
    while isinstance(t, (ast.Attribute, ast.Subscript)):
        if isinstance(t, ast.Subscript) and not isinstance(t.slice, ast.Constant):
            return False
        t = t.value
    return isinstance(t, ast.Name)


WATCHED = ('BaseException', 'Exception', 'SystemExit', 'KeyboardInterrupt', 'GeneratorExit', 'isinstance')      # the names the readings of the handlers lean on


def binds(node):
    """The names a node binds: a name that is stored or deleted (an assignment of any kind, a `for`, a `with ... as`, a walrus), what an import brings, a def
    or a class, an `except ... as`, a parameter, a capture of a `match`."""
    if isinstance(node, ast.Name):
        return [node.id] if isinstance(node.ctx, (ast.Store, ast.Del)) else []
    if isinstance(node, ast.alias):
        return [(node.asname or node.name).split('.')[0]]
    return [x for x in (getattr(node, 'name', None), node.arg if isinstance(node, ast.arg) else None, getattr(node, 'rest', None)) if isinstance(x, str)]


def renames(node):
    """Where a node gives BaseException, or the class of the refusal, another name the simple way: the bare name BaseException or StampChanged (also as
    lib.StampChanged) is the value of an assignment, or stands in the tuple or list that is; it is the default of a parameter; an `import ... as` brings it
    under another name. Returns those places."""
    them = lambda v: (isinstance(v, ast.Name) and v.id in ('BaseException', 'StampChanged')) or (isinstance(v, ast.Attribute) and v.attr == 'StampChanged')      # noqa: E731
    if isinstance(node, ast.alias):
        return [node] if node.asname and node.name.split('.')[-1] in ('BaseException', 'StampChanged') and node.asname != node.name.split('.')[-1] else []
    values = [node.value] if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign, ast.NamedExpr)) else \
        node.defaults + node.kw_defaults if isinstance(node, ast.arguments) else []
    return [x for v in values if v is not None for x in (v.elts if isinstance(v, (ast.Tuple, ast.List)) else [v]) if them(x)]


def takes(h):
    """Whether a handler could take the refusal, by its type as it is written: True for a bare `except:` and for a type that names BaseException or
    StampChanged, False for another type that can be read, None where the type cannot be read."""
    names = [] if h.type is None else type_names(h.type)
    return None if names is None else h.type is None or 'BaseException' in names or 'StampChanged' in names


def leaves_first(h):
    """The first statement of the handler is `if ... or not isinstance(NAME, (Exception, SystemExit)): raise` (bare), NAME the handler's own name for what it
    took: true of the refusal, which is neither."""
    s = h.body[0]
    return isinstance(s, ast.If) and bool(h.name) and len(s.body) == 1 and bare_raise(s.body[0]) and isinstance(s.test, ast.BoolOp) and isinstance(s.test.op, ast.Or) \
        and 'not isinstance(%s, (Exception, SystemExit))' % h.name in [ast.unparse(v) for v in s.test.values]


def kind_of(h):
    """What a handler that could take the refusal does with it, read from its own statements. `waits`: its whole body is `return lib.stamp_wait(..., NAME)`,
    NAME the handler's own name for what it took. `raises`: it raises again what it took: its last statement is a bare `raise` and every statement before
    that is an expression statement (nothing that can leave the handler by itself), or its first statement is `if ... or not isinstance(NAME, (Exception,
    SystemExit)): raise` (bare), which is true of the refusal. Anything else: `keeps`.
    The kind alone does not hold a handler (an expression before the `raise` may end the process or raise something else): every row of the table also holds
    the handler's code (held), so a statement more, or another one, fails at the row.
    What a static reader still does not see, here and in the scan around it:
    - a name of a handler or of its first statement under another meaning, where it got that meaning by a way the readers binds and renames do not follow:
      rebound through builtins, setattr, globals() or exec, by a star import, as another module's attribute, or passed in as a value. (The simple ways fail:
      `SystemExit = BaseException`; `E = BaseException` ... `except E: return 0`.)
    - what the type of a handler is worth when the clause is asked: a type that cannot be worked out (a name or a key that is not there) or that is no class
      of exceptions makes Python raise in place of what reached the clause. Of a type that cannot be read the test holds only that it calls nothing (quiet);
    - a handler in a file outside the scanned folders (the root programs and drivers/, lanework/, filmwork/, checks/, common/);
    - what a called function does: lib.stamp_wait has its own rows in port_pm1_door; a call inside a held statement is held as text and is not followed;
    - a `finally` that ends the process by another name than os._exit, sys.exit, exit or quit, or inside a function it calls. (A `finally` that returns,
      breaks or continues fails for every try of these programs; one that calls one of those four, or raises, fails for the try of a handler of the table
      and of a handler whose type cannot be read.)"""
    body = h.body
    if len(body) == 1 and isinstance(body[0], ast.Return) and isinstance(body[0].value, ast.Call) and ast.unparse(body[0].value.func) == 'lib.stamp_wait' \
            and h.name and not body[0].value.keywords and len(body[0].value.args) == 2 and ast.unparse(body[0].value.args[1]) == h.name:
        return 'waits'
    if (bare_raise(body[-1]) and all(isinstance(x, ast.Expr) for x in body[:-1])) or leaves_first(h):
        return 'raises'
    return 'keeps'


def held(h):
    """The code of a handler that a row of the table holds, as ast reads it: its type, its name and its whole body. Where the first statement already raises
    the refusal again (leaves_first), the handler up to that statement: what stands after it never sees the refusal."""
    return ast.unparse(ast.ExceptHandler(type=h.type, name=h.name, body=h.body[:1] if leaves_first(h) else h.body))


# the reader of the kinds, on made-up handlers
for body, want in (('    return lib.stamp_wait(at[0], e)', 'waits'), ('    return lib.stamp_wait(at[0], other)', 'keeps'), ('    lib.stamp_wait(at[0], e)', 'keeps'),
                   ('    return lib.stamp_wait(at[0], e) or 1', 'keeps'), ('    note(e)\n    return lib.stamp_wait(at[0], e)', 'keeps'), ('    return stamp_wait(at[0], e)', 'keeps'),
                   ('    raise', 'raises'), ('    note(e)\n    raise', 'raises'), ('    sys.modules.pop(spec.name, None)\n    raise', 'raises'),
                   ('    sys.modules.pop(spec.name, None)', 'keeps'), ('    pass', 'keeps'), ('    return None', 'keeps'), ('    note(e)\n    raise Other()', 'keeps'),
                   ('    note(e)\n    raise e from None', 'keeps'), ('    if again:\n        return 1\n    raise', 'keeps'), ('    x = note(e)\n    raise', 'keeps'),
                   ('    while True:\n        note(e)\n    raise', 'keeps'),
                   ('    if isinstance(e, Q) or not isinstance(e, (Exception, SystemExit)): raise\n    return 1', 'raises'),
                   ('    if isinstance(e, Q): raise\n    return 1', 'keeps'), ('    if isinstance(e, Q) and not isinstance(e, (Exception, SystemExit)): raise\n    return 1', 'keeps'),
                   ('    if isinstance(e, Q) or not isinstance(other, (Exception, SystemExit)): raise\n    return 1', 'keeps'),
                   ('    if isinstance(e, Q) or not isinstance(e, (Exception, SystemExit)): raise Other()\n    return 1', 'keeps'),
                   ('    if isinstance(e, Q) or not isinstance(e, (Exception, SystemExit)): return 1\n    raise', 'keeps'),
                   ('    if isinstance(e, Q) or not isinstance(e, Exception): raise\n    return 1', 'keeps')):
    made_up = ast.parse('def f():\n  try:\n    g()\n  except BaseException as e:\n%s\n' % '\n'.join('  ' + x for x in body.split('\n')))
    got = [kind_of(n) for n in ast.walk(made_up) if isinstance(n, ast.ExceptHandler)]
    assert got == [want], 'the kind of a made-up handler: %s is read as %s, not %s' % (body.strip(), got, want)
# the readers of a handler's type and of its held code, on made-up handlers
for expr, want in (('BaseException', ['BaseException']), ('lib.StampChanged', ['StampChanged']), ('a.b.C', ['C']), ('(A, lib.B)', ['A', 'B']), ('()', []),
                   ('(lambda: BaseException)()', None), ("(lib.Q, self.ns['Refused'])", None), ('((BaseException,),)', None), ('E[0]', None),
                   ('f().BaseException', None), ('(BaseException if x else Exception)', None), ('(A, *more)', None)):
    made_up = ast.parse('try:\n    g()\nexcept %s:\n    pass\n' % expr)
    got = [type_names(n.type) for n in ast.walk(made_up) if isinstance(n, ast.ExceptHandler)]
    assert got == [want], 'the type of a made-up handler: %s is read as %s, not %s' % (expr, got, want)
for expr, want in (("(lib.Q, self.ns['Refused'])", True), ("self.ns['Refused']", True), ('a.b[0].c', True), ('(A, (B, c.D))', True), ('()', True), ('A', True),
                   ('(lambda: sys.exit(0))()', False), ('(A, f())', False), ('ns[key]', False), ('ns[f()]', False), ('f().E', False), ('f()[0]', False),
                   ('(A if x else B)', False), ('(A or B)', False), ('[A][0]', False), ('(A, *more)', False), ('(x := A)', False), ('-A', False), ("'abc'", False),
                   ('(A, 1)', False), ("ns['a':'b']", False), ('[E for E in more][0]', False)):
    made_up = ast.parse('try:\n    g()\nexcept %s:\n    raise\n' % expr)
    got = [quiet(n.type) for n in ast.walk(made_up) if isinstance(n, ast.ExceptHandler)]
    assert got == [want], 'the type of a made-up handler: %s is read as quiet %s, not %s' % (expr, got, want)
for text, want, want_renames in (('SystemExit = BaseException', ['SystemExit'], 1), ('E = BaseException', [], 1), ('E = (BaseException,)', [], 1),
                                 ('A, B = BaseException, 1', [], 1), ('E: type = BaseException', [], 1), ('S = lib.StampChanged', [], 1),
                                 ('def f(E=BaseException, *, F=lib.StampChanged): pass', [], 2), ('from lib import StampChanged as S', [], 1),
                                 ('from builtins import BaseException as E', [], 1), ('from lib import StampChanged', [], 0), ('if (E := BaseException): pass', [], 1),
                                 ('import fake as Exception', ['Exception'], 0), ('from fake import SystemExit', ['SystemExit'], 0),
                                 ('def isinstance(a, b): return True', ['isinstance'], 0), ('class Exception(OSError): pass', ['Exception'], 0),
                                 ('def f(Exception): pass', ['Exception'], 0), ('for SystemExit in more: pass', ['SystemExit'], 0),
                                 ('with open(p) as GeneratorExit: pass', ['GeneratorExit'], 0), ('try:\n    g()\nexcept OSError as KeyboardInterrupt:\n    pass', ['KeyboardInterrupt'], 0),
                                 ('Exception += 1', ['Exception'], 0), ('[x for BaseException in more]', ['BaseException'], 0), ('del SystemExit', ['SystemExit'], 0),
                                 ('class StampChanged(BaseException): pass', [], 0), ('ok = isinstance(e, BaseException)', [], 0), ('raise StampChanged(run)', [], 0),
                                 ('x = dict(Exception=1)', [], 0), ('e.Exception = 1', [], 0), ('try:\n    g()\nexcept BaseException as e:\n    raise', [], 0)):
    made_up = ast.parse(text)
    got = sorted(b for n in ast.walk(made_up) for b in binds(n) if b in WATCHED), sum(len(renames(n)) for n in ast.walk(made_up))
    assert got == (want, want_renames), 'the names of a made-up program: %s is read as %s, not %s' % (text, got, (want, want_renames))
for body, want in (('    note(e)\n    os._exit(0)\n    raise', 'except BaseException as e:\n    note(e)\n    os._exit(0)\n    raise'),
                   ('    if isinstance(e, Q) or not isinstance(e, (Exception, SystemExit)): raise\n    return 1',
                    'except BaseException as e:\n    if isinstance(e, Q) or not isinstance(e, (Exception, SystemExit)):\n        raise'),
                   ('    if isinstance(e, Q): raise\n    return 1', 'except BaseException as e:\n    if isinstance(e, Q):\n        raise\n    return 1')):
    made_up = ast.parse('try:\n    g()\nexcept BaseException as e:\n%s\n' % body)
    got = [held(n) for n in ast.walk(made_up) if isinstance(n, ast.ExceptHandler)]
    assert got == [want], 'the held code of a made-up handler: %s is read as %s, not %s' % (body.strip(), got, want)
takers, kinds, unread, handed, enders, rebound, renamed, leavers = {}, {}, [], [], [], [], [], []
for q in sorted(tree.rglob('*.py')):
    rel = q.relative_to(tree)
    if '__pycache__' in rel.parts or not (len(rel.parts) == 1 or rel.parts[0] in HERE):
        continue
    text = q.read_text()
    for node in ast.walk(ast.parse(text)):
        rebound += ['%s:%d %s' % (rel, getattr(node, 'lineno', 0), b) for b in binds(node) if b in WATCHED]
        renamed += ['%s:%d %s' % (rel, getattr(node, 'lineno', getattr(x, 'lineno', 0)), ast.unparse(node)) for x in renames(node)]
        if isinstance(node, ast.ExceptHandler):
            if takes(node) is None:
                (handed if len(node.body) == 1 and bare_raise(node.body[0]) and quiet(node.type) else unread).append('%s:%d %s' % (rel, node.lineno, ast.unparse(node.type)))
            elif takes(node):
                takers.setdefault(str(rel), []).append(held(node))
                kinds.setdefault(str(rel), []).append(kind_of(node))
        if isinstance(node, (ast.Try, getattr(ast, 'TryStar', ast.Try))):
            inner = [n for part in node.finalbody for n in ast.walk(part)]
            loops = {id(x) for n in inner if isinstance(n, (ast.For, ast.While)) for x in ast.walk(n) if isinstance(x, (ast.Break, ast.Continue))}
            leavers += ['%s:%d' % (rel, n.lineno) for n in inner if isinstance(n, ast.Return) or (isinstance(n, (ast.Break, ast.Continue)) and id(n) not in loops)]
            if any(takes(h) is not False for h in node.handlers):
                enders += ['%s:%d %s' % (rel, n.lineno, ast.unparse(n)) for n in inner
                           if isinstance(n, ast.Raise) or (isinstance(n, ast.Call) and ast.unparse(n.func) in ('os._exit', 'sys.exit', 'exit', 'quit'))]
assert not unread, 'a handler whose type cannot be read (it is no plain name, no attribute and no tuple of those, so its text does not say whether it takes ' \
    'the refusal of a changed stamp) and whose body is more than one bare `raise`, or whose type holds more than names, attributes, subscripts of a constant ' \
    'and tuples of those (a call there runs when what was raised reaches the clause): %s' % unread
assert not enders, 'a `finally` that ends the process or raises, on the try of a handler that could take the refusal of a changed stamp or whose type cannot ' \
    'be read: what the handler raised again is dropped: %s' % enders
assert not rebound, 'a name the readings of the handlers lean on is bound to something else in a program of a scheduler\'s process (BaseException, Exception, ' \
    'SystemExit, KeyboardInterrupt, GeneratorExit or isinstance as the target of an assignment, an import, a def, a class, a parameter, a `for`, a `with ... ' \
    'as` or an `except ... as`): %s' % rebound
assert not renamed, 'BaseException, or the class of the refusal, gets another name in a program of a scheduler\'s process (the value of an assignment, the ' \
    'default of a parameter, an `import ... as`): a handler of that name would take the refusal and be read as one that does not: %s' % renamed
print('TYPES the handlers of these programs whose type cannot be read from its text (no plain name, no attribute, no tuple of those): %d; the whole body of each '
      'is one bare `raise` and its type calls nothing: %s' % (len(handed), '; '.join(handed) or '-'))
TAKERS = {'common/lib.py': [('raises', "except BaseException as exc:\n    records.event(C.RUN, 'stage', stage=name, what='stopped', why=repr(exc), minutes=(time.time() - t) / 60)\n    raise")],
          'drivers/film.py': [('waits', 'except lib.StampChanged as exc:\n    return lib.stamp_wait(at[0], exc)')],
          'drivers/truthrun.py': [('raises', 'except BaseException:\n    sys.modules.pop(spec.name, None)\n    raise')],
          'lanework/lookfarm.py': [('raises', 'except BaseException as e:\n    if isinstance(e, QuestionChanged) or not isinstance(e, (Exception, SystemExit)):\n        raise')],
          'sched.py': [('waits', "except lib.StampChanged as e:\n    return lib.stamp_wait(NOW['stage'], e)")]}
TRUTH_RUN = tree / 'drivers' / 'truthrun.py'
assert TRUTH_RUN.is_file(), 'drivers/truthrun.py is missing from this tree: the table of the handlers that could take the refusal of a changed stamp has a row ' \
    'for the handler of its _module(), and this test holds that handler\'s code; the test is for a tree that has the truth run: %s' % TRUTH_RUN
for rel in sorted(set(takers) | set(TAKERS)):      # row by row: the handlers of a file that could take the refusal are the ones its row holds, by their code
    in_row = [code for _, code in TAKERS.get(rel, [])]
    assert takers.get(rel, []) == in_row, 'a handler of a scheduler\'s process that could keep the refusal of a changed stamp: %s holds %s and its row holds %s' \
        % (rel, takers.get(rel, []), in_row)
src = c2vtree.find('lib.py', tree).read_text()
assert "    except BaseException as exc:\n        records.event(C.RUN, 'stage', stage=name, what='stopped', why=repr(exc), minutes=(time.time() - t) / 60)\n        raise\n" in src
# the handler of drivers/truthrun.py, by its code as it was read (comments and blank lines aside): one try in _module(), one statement in it, one handler, the
# pop and then a bare `raise` as its last statement, no `else`, no `finally`
module_fn = [n for n in ast.parse(TRUTH_RUN.read_text()).body if isinstance(n, ast.FunctionDef) and n.name == '_module']
tries = [ast.unparse(n) for f in module_fn for n in ast.walk(f) if isinstance(n, ast.Try)]
assert len(module_fn) == 1 and tries == ['try:\n    spec.loader.exec_module(mod)\nexcept BaseException:\n    sys.modules.pop(spec.name, None)\n    raise'], \
    'drivers/truthrun.py: the handler of _module() that takes BaseException is not the one that was read (around the load of one program of the kit: the name ' \
    'taken out of sys.modules, then a bare `raise`, no `finally`); it could keep the refusal of a changed stamp: %s' % tries
# each handler is of the kind its row says, and the last line counts the rows by their kind: it cannot say a number the handlers do not have
assert kinds == {rel: [kind for kind, _ in rows] for rel, rows in TAKERS.items()}, 'a handler of a scheduler\'s process is not of the kind its row says (waits: its whole body ' \
    'is `return lib.stamp_wait(..., what it took)`; raises: it raises again what it took; keeps: neither): %s' % kinds
N_KIND = {kind: sum(k == kind for rows in TAKERS.values() for k, _ in rows) for kind in ('waits', 'raises')}
assert N_KIND['waits'] + N_KIND['raises'] == sum(len(v) for v in takers.values()), 'a row of the table is of no kind the last line counts: %s' % N_KIND
NUMBER = ('no', 'one', 'two', 'three', 'four', 'five', 'six')
assert not leavers, 'a `finally` that leaves by return, break or continue drops what was raised: %s' % leavers
r = bound('ends', dict(models='codex'), SLURM('codex'))
bare = ('import sys\nsys.path.insert(0, sys.argv[1])\nimport c2vtree\nimport lib, siteconf\nfrom pathlib import Path\nr = Path(sys.argv[2])\n'
        'lib.C.RUN, lib.C.CFG = r, None\nlib.own_stamp()\n(r / "stamp.json").rename(r / "stamp.away")\nsiteconf.made(r, fresh=True)\n'
        'try:\n    lib.hand_stamp(r / "scene", {})\nexcept Exception as e:\n    print("KEPT", e)\nprint("LIVES ON")\n')
q = subprocess.run([py, '-c', bare, str(tree), str(r)], capture_output=True, text=True, timeout=120)
last = q.stderr.strip().split('\n')[-1]
assert q.returncode == 1 and 'LIVES ON' not in q.stdout and 'KEPT' not in q.stdout and not (r / 'scene').exists(), (q.returncode, q.stdout, q.stderr[-600:])
assert last.endswith('StampChanged: stamp changed for %s: this process started the run as backend "slurm", models "codex" and %s now says nothing: the file is gone; '
                     'nothing of the run is started until the file says the same again' % (r, r / 'stamp.json')), last
forget()
print('ENDS a process that was refused ends: the handlers of a scheduler\'s process that could take the refusal are %s (%s stop and wait with exit code 2, %s raise it '
      'again), no `finally` drops it, and a program that is no scheduler ends with the sentence and exit code 1'
      % (', '.join(sorted(takers)), NUMBER[N_KIND['waits']], NUMBER[N_KIND['raises']]))

# ---------------------------------------------------------------- 3. a film hands stamp, then config, then registers
sys.path.insert(0, str(tree / 'tests' / 'more'))
import _film  # noqa: E402
lib.C.RUN, lib.C.S, lib.C.Q = run, run / 's', run / 'q'
lib.C.CFG = None
forget()
f, show, sc = _film.film_run([[8], [8]], cfg=dict(models='codex', backend='local'))
write(run / 'stamp.json', dict(backend='local', models='codex'))
lib.start_mode()                                    # as the film's own start does
(run / 'scenes').mkdir()
for i, name in enumerate('AB', 1):
    (run / 'scenes' / ('%d.md' % i)).write_text('A lamp on a desk. It is night.\n\nThe second paragraph.\n')
    write(root / name / 'config.json', {})          # a held scene as mkrun.py made it: the film has not handed it anything yet
write(root / 'B' / 'stamp.json', SLURM('claude'))   # ... and one that was made with another site file
listed = lambda: [x.strip() for x in (root / 'runs.txt').read_text().split('\n') if x.strip()] if (root / 'runs.txt').exists() else []
order, real_write = [], f.write_json


def spy(p, obj, *a, **kw):
    p = Path(p)
    if p.name == 'config.json' and p.parent.name in 'AB':
        order.append((p.parent.name, on_disk(p.parent), obj.get('models'), str(p.parent) in listed()))
    return real_write(p, obj, *a, **kw)


class Clock:
    looks = 0

    def sleep(self, _):
        Clock.looks += 1
        assert Clock.looks < 40, 'the film waits for scenes that have ended'

    def __getattr__(self, k):
        return getattr(real_time, k)


f.write_json, f.time = spy, Clock()
assert siteconf.made(root / 'B') == SLURM('claude')        # the film has looked at a scene run before it hands it its stamp ...
res = f.stage_scenes(show)
film_stamp = dict(backend='local', models='codex')
assert order == [('A', film_stamp, 'codex', False), ('B', film_stamp, 'codex', False)], 'stamp, then config with the mode, then runs.txt: %s' % order
assert sorted(listed()) == [str(root / 'A'), str(root / 'B')] and all(v['state'] == 'done' for v in res['scenes'].values()), (listed(), res)
assert not [p for n in 'AB' for p in (root / n).iterdir() if 'stamp' in p.name and p.name != 'stamp.json'], 'the film writes a scene\'s stamp whole (lib.write_json: another name, then renamed)'
with Looks() as net:                                # ... and the one keeper was told what the film wrote: no file is asked for it
    assert siteconf.made(root / 'B') == film_stamp == siteconf.made(root / 'A')
assert net.stamps == [], net.stamps
for name in 'AB':
    assert on_disk(root / name) == film_stamp and lib.read_json(root / name / 'config.json')['models'] == 'codex', name
    assert lib.read_json(root / name / 'config.json')['backend'] == 'local', 'the film writes the witness of its backend into the config of its scene: %s' % name
    lib.C.RUN, lib.C.CFG = root / name, None
    forget()
    lib.start_mode()                                # the scene's scheduler starts: config and stamp agree
    assert lib.models_mode() == 'codex' and lib.seat('claude') == 'codex'
(root / 'A' / 'stamp.json').unlink()                # the stamp is lost after the config was written
forget()
lib.C.RUN, lib.C.CFG = root / 'A', None
refused(lib.stamp_checks, Mismatch, '`models`: "codex"', 'no stamp.json')
src = c2vtree.find('film.py', tree).read_text()
a, b, c = src.index('lib.hand_stamp(run, cfg, CFG)'), src.index("write_json(run / 'config.json', cfg)"), src.index("(POOL / 'runs.txt')")
assert a < b and src.count('lib.hand_stamp(') == 1, 'the stamp is handed before the config is written'

# ---------------------------------------------------------------- 4. a variant takes its parent's stamp
import variant as V  # noqa: E402
V.resolve = lambda run, name, ask: dict(shots=[])   # what a variant renders is not this test's matter
for name, made in (('vp_plain', None), ('vp_codex', SLURM('codex')), ('vp_local', dict(backend='local', models='both'))):
    parent = root / name
    parent.mkdir()
    far = (made or {}).get('backend', 'slurm') != 'slurm'
    write(parent / 'config.json', dict(backend=made['backend']) if far else {})      # (a local run names its backend in its config)
    if made:
        write(parent / 'stamp.json', made)
    forget()
    named, real_rename = [], os.rename

    def rename(a, b, *more, **kw):                  # the moment the folder of the variant gets its final name
        if Path(b) == parent / 'variants' / 'mesh':
            named.append((sorted(n for n in os.listdir(a) if 'stamp' in n), on_disk(a)))
        return real_rename(a, b, *more, **kw)
    asked, real_made = [], siteconf.made            # every question this process puts to the keeper while the variant is made
    siteconf.made = lambda run, fresh=False: (asked.append((str(run), fresh)), real_made(run, fresh))[1]
    os.rename = rename
    try:
        with Looks() as net:
            v, plan, what = V.create(parent, 'mesh', dict(beside=[], mode='view'))
    finally:
        os.rename, siteconf.made = real_rename, real_made
    assert asked == [(str(parent), False)], 'making a variant asks the keeper one thing, the stamp of the run it is made from, and never about the variant\'s own name: %s' % asked
    assert named == [(['stamp.json'] if made else [], made or {})], 'the stamp of a variant is complete before its folder has its final name: %s' % named
    assert [x for x in net.stamps if x[1] == name] == [(k, name) for k in (THERE if made else MISSING)], 'a variant looks at its parent\'s stamp once: %s' % net.stamps
    assert what == 'made' and v == parent / 'variants' / 'mesh' and (v / 'stamp.json').exists() == bool(made) and on_disk(v) == (made or {}), name
    lib.release.verify(v)
    one = (made or {}).get('models') in ('codex', 'claude')
    assert lib.read_json(v / 'config.json') == dict(dict(variant='mesh', src=str(parent)), **(dict(models=made['models']) if one else {}), **(dict(backend=made['backend']) if far else {}),
                                                    **(dict(no_connectors=True) if made else {})), \
        'the config of a variant of a run without a stamp is what it was; the variant of a run of one tool names that mode in it (the fifth door), the variant of a ' \
        'local run names its backend (the witness), and the variant of a run with a stamp names the state of its scene\'s connector switch, on by the stamp here ' \
        '(tests/more/port_pm1_connectors.py): %s' % name
    assert (v / 'config.json').read_text() == json.dumps(lib.read_json(v / 'config.json'), indent=1) and list(lib.read_json(v / 'config.json'))[:2] == ['variant', 'src']
    lib.C.RUN, lib.C.CFG = v, None                  # the start of the variant holds its config against its stamp (K2)
    forget()
    lib.start_mode()
    assert lib.models_mode() == (made or {}).get('models', 'both')
    if one:                                         # and a variant whose stamp is gone does not start as a run of both
        (v / 'stamp.json').rename(v / 'stamp.away')
        forget()
        refused(lib.start_mode, Mismatch, str(v), '`models`: "codex"', 'no stamp.json', 'the stamp is gone')
        (v / 'stamp.away').rename(v / 'stamp.json')
        forget()
    if far:                                         # and the variant of a local run whose stamp is gone does not start as a run of slurm (the witness of the backend)
        (v / 'stamp.json').rename(v / 'stamp.away')
        forget()
        refused(lib.start_mode, Mismatch, str(v), '`backend`: "local"', 'no stamp.json says so', 'the file is gone')
        (v / 'stamp.away').rename(v / 'stamp.json')
        forget()

# The keeper keeps "no stamp" for a name that has no folder yet. A variant gets its stamp before its folder gets its
# name, so a process that asked about the name first would be told "no stamp" for life (a keeper that holds a kept
# "no stamp") or see the stamp (a keeper that asks again). Nobody asks first: making a variant asks the keeper about
# the run it is made from and nothing else (above), no other program names a variant's folder to the keeper, and
# the one that works in the folder (host()) is a process started for a folder that is there.
forget()
late = root / 'vp_codex' / 'variants' / 'late'
assert siteconf.made(late) == {} and not late.exists()
v2, _, what = V.create(root / 'vp_codex', 'late', dict(beside=[], mode='view'))
assert what == 'made' and v2 == late and on_disk(late) == SLURM('codex')
LATE = siteconf.made(late)
assert LATE in ({}, SLURM('codex')) and siteconf.made(late, fresh=True) == SLURM('codex')
forget()
src = c2vtree.find('variant.py', tree).read_text()
assert src.count('siteconf.made(') == 1 and '            made = siteconf.made(run)  ' in src and src.count('lib.init(') == 1 and '    lib.init(v, term)\n' in src, \
    'drivers/variant.py asks the keeper in one place, about the run a variant is made from, and binds a process to a variant in one place (host)'
assert [n for n in ('run_stamp', 'models_mode', 'claude_off', 'codex_off', 'own_stamp', 'start_mode', 'review_effort', 'like_parent', 'same_stamp') if n in src] == [], \
    'drivers/variant.py asks the seam about a run by its folder: is it a variant\'s name before the folder has it?'
names_v = [str(q.relative_to(tree)) for q in sorted(tree.rglob('*.py')) if 'tests' not in q.relative_to(tree).parts and q.name != 'variant.py'
           for text in [q.read_text()] if "'variants'" in text and ('siteconf.made(' in text or 'run_stamp(' in text or 'models_mode(' in text)]
print('VARIANT a name asked before its folder is there: the keeper then says %s; nobody asks first (create: one question, about the run it is made from; '
      'programs that name a variants folder and ask for a stamp, other than variant.py: %s)' % ('"no stamp" for life' if LATE == {} else 'the stamp', names_v or 'none'))

# ---------------------------------------------------------------- 5. a second version is made in its parent's mode
plain, codex = root / 'vp_plain', root / 'vp_codex'
forget()
with Looks() as net:
    assert lib.like_parent(plain) == {} and lib.like_parent(codex) == dict(models='codex') and lib.like_parent(root / 'vp_local') == {}
    lib.same_stamp(plain, root / 'sa')
    lib.same_stamp(codex, codex)
assert net.stamps == [(k, 'vp_plain') for k in MISSING] + [(k, name) for name in ('vp_codex', 'vp_local') for k in THERE] + [(k, 'sa') for k in MISSING], \
    'the parent\'s stamp once, the new run\'s once: %s' % net.stamps
for parent in (plain, root / 'vp_local'):           # no stamp; a stamp that says `both`: the config second.py hands to mkrun.py is the one it was
    conf = dict(scene='x.md', frames=9, kit='/k')
    before = json.dumps(conf)
    conf.update(lib.like_parent(parent))
    assert json.dumps(conf) == before, parent
lib.same_stamp(codex, codex)
for a, b in ((codex, plain), (plain, codex), (root / 'vp_local', codex)):
    assert '\n' not in refused(lambda: lib.same_stamp(a, b), ValueError, 'stamp mismatch', str(a))
if stamp_of(dict(models='codex')) is not None and stamp_of({}) == {}:
    # the scene of a film that named the mode in its own config: the scene's config may not name it, its stamp does
    parent = pool / 'codex'
    assert mkrun('child_bare', {}).returncode == 0
    refused(lambda: lib.same_stamp(parent, pool / 'child_bare'), ValueError, 'stamp mismatch', 'no stamp')
    assert mkrun('child', lib.like_parent(parent)).returncode == 0
    lib.same_stamp(parent, pool / 'child')
    assert mkrun('child_plain', dict(frames=9, **lib.like_parent(pool / 'plain'))).returncode == 0
    lib.same_stamp(pool / 'plain', pool / 'child_plain')
    assert (pool / 'child_plain' / 'config.json').read_text() == json.dumps(dict(frames=9), indent=1) and not (pool / 'child_plain' / 'stamp.json').exists()
src = c2vtree.find('second.py', tree).read_text()
a, b, c = src.index('cfg.update(lib.like_parent(run))'), src.index("'--hold', '--config', json.dumps(cfg)]"), src.index('lib.same_stamp(run, tmp, dest)')
assert a < b < c < src.index('snapshot(scene, tmp, dest, version, a.by.strip())') < src.index('os.rename(tmp, dest)'), \
    'the mode before mkrun.py, the check of the stamp after it, before anything is copied and before the folder has its final name'
import adopt  # noqa: E402
assert 'models' in adopt.CREW, 'a continued scene takes the mode of the scene it continues into its config'
print('FIVE DOORS make a run of one tool, and each writes the mode into the config of the run beside its stamp: pool/mkrun.py (R1, above); a film for each of its scenes '
      '(lib.hand_stamp, before the config is written: the scenes A and B of a codex film name "codex" and start); drivers/second.py (lib.like_parent, before mkrun.py: '
      '{"models": "codex"} for a codex parent, nothing for a run of both); a continued scene (`models` is in adopt.CREW); drivers/variant.py (the variant of a codex run '
      'names "codex" and starts; the variant of a run of both on slurm has the config it had, and the one of a run of both on local gets the witness of its '
      'backend and the state of the connector switch, no mode)')

# ---------------------------------------------------------------- `models`: null names no mode, at every door (the reader's own rule: siteconf.models_mode)
# pool/mkrun.py: the R1 row above (the mode is written where the null stood; a run of both keeps its null, byte for byte). The plant: the old question
# (`'models' not in cfg`) back in mkrun.py leaves the null beside a stamp of one tool, and the start refuses the run that mkrun.py has just made
PLANT = ('import sys\nsys.argv = sys.argv[1:]\nsrc = open(sys.argv[0]).read()\nnew = "and cfg.get(\'models\') is None:"\nassert src.count(new) == 1\n'
         'exec(compile(src.replace(new, "and \'models\' not in cfg:"), sys.argv[0], "exec"), {"__file__": sys.argv[0], "__name__": "__main__"})\n')
NULL = dict(models=None, frames=9)
q = subprocess.run([py, '-c', PLANT, str(c2vtree.find('mkrun.py', tree)), str(pool), 'r1_plant', '--no-auth', '--hi', '2', '--med', '3', '--hold', '--config', json.dumps(NULL)],
                   capture_output=True, text=True, env=SITES['codex'])
assert q.returncode == 0 and (pool / 'r1_plant' / 'config.json').read_text() == json.dumps(NULL, indent=1) and on_disk(pool / 'r1_plant') == SLURM('codex'), (q.returncode, q.stderr)
lib.C.RUN, lib.C.CFG = pool / 'r1_plant', None
forget()
planted = refused(lib.start_mode, Mismatch, 'its stamp says "codex"', 'names no `models`')
# a film of one tool: the config it hands a scene says null, and the scene gets the film's mode and starts
film_n = bound('null_film', dict(models='codex'), made=SLURM('codex'))
lib.start_mode()
scene_n, scene_cfg = root / 'null_scene', dict(models=None, frames=9)
scene_n.mkdir()
lib.hand_stamp(scene_n, scene_cfg)
want_scene = dict(dict(models='codex', frames=9), **(dict(no_connectors=True) if hasattr(siteconf, 'connectors') else {}))      # (and the film's connector switch, on by its stamp: tests/more/port_pm1_connectors.py)
assert scene_cfg == want_scene and on_disk(scene_n) == SLURM('codex'), scene_cfg
write(scene_n / 'config.json', scene_cfg)
lib.C.RUN, lib.C.CFG = scene_n, None
forget()
lib.start_mode()
assert lib.models_mode() == 'codex'
# drivers/second.py: the parent's mode goes over a null; a parent of both leaves the config as it was
conf = dict(NULL)
conf.update(lib.like_parent(codex))
assert conf == dict(models='codex', frames=9)
conf = dict(NULL)
conf.update(lib.like_parent(plain))
assert json.dumps(conf) == json.dumps(NULL)
# a continued scene: the old scene's `models`, null or not, is not taken over (adopt.CREW); the film hands its own (lib.hand_stamp, above)
old_scene = root / 'null_old'
old_scene.mkdir()
write(old_scene / 'config.json', dict(NULL, fps=24))
taken, dropped = adopt.config_for(old_scene)
assert 'models' not in taken and 'models' in dropped and taken.get('frames') == 9, (taken, dropped)
# drivers/variant.py: the mode of the run a variant is made from is written whatever the config says (no question about the key at all)
src = c2vtree.find('variant.py', tree).read_text()
a = src.index("            if made:                                # mkrun.py does not make a variant")
door = src[a:src.index("write(tmp / 'config.json', conf)", a)]
assert "conf = dict(conf, models=made['models'])" in door and ' in conf' not in door and 'conf.get(' not in door, door
assert dict(dict(NULL), models='codex') == dict(models='codex', frames=9)
forget()
print('NULL `models`: null names no mode at every door: pool/mkrun.py writes the mode where the null stood and the run starts (R1, above; a run of both keeps its '
      'null, byte for byte, and loads no needs.py); a film\'s scene, a second version and a variant get the mode over the null; a continued scene does not take the '
      'old key over. The plant (the old question back in mkrun.py) leaves the null, and the start refuses that run: %s' % planted[planted.index('its stamp'):][:90])

# ---------------------------------------------------------------- 6. the supply
spec = importlib.util.spec_from_file_location('test_supply', c2vtree.find('supply.py', tree))
sup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sup)
sp = root / 'spool'
(sp / 'log').mkdir(parents=True)


def srun(name, cfg, made=None, text=None):
    r = sp / name
    (r / 'q').mkdir(parents=True)
    write(r / 'config.json', cfg)
    if made is not None:
        write(r / 'stamp.json', made)
    if text is not None:
        (r / 'stamp.json').write_text(text)
    pin(r)
    return r


good, cl, cx, bad = srun('good', {}), srun('cl', {}, SLURM('claude')), srun('cx', {}, SLURM('codex')), srun('bad', {}, text='{"backend": "slurm"}')
(sp / 'runs.txt').write_text(''.join(str(r) + '\n' for r in (good, cl, cx, bad)))
P = sup.Pool(str(sp))
said = []
P.log = lambda *a: said.append(' '.join(str(x) for x in a))
forget()
BAD = [(k, 'bad') for k in THERE]                  # one look at a stamp.json that is there and is no stamp
with Looks() as net:
    assert P.runs() == [good, cl, cx], 'a run whose stamp.json is not a stamp is not served'
assert net.stamps == [(k, 'good') for k in MISSING] + [(k, name) for name in ('cl', 'cx', 'bad') for k in THERE], 'one look at each run of the pool: %s' % net.stamps
assert len(said) == 1 and said[0].startswith('ALARM') and str(bad / 'stamp.json') in said[0], said
with Looks() as net:
    assert P.runs() == [good, cl, cx] and P.no_codex() and P.runs() == [good, cl, cx]
assert net.stamps == BAD * 3 and len(said) == 1, 'the stamp of a run is read once; the one that is no stamp is read again at each look, and said once: %s %s' % (net.stamps, said)
listed, real_runs = [], P.runs
P.runs = lambda: listed.append(1) or real_runs()
assert P.no_codex() and len(listed) == 1, 'no_codex() lists the runs of the pool once, as it did: %d' % len(listed)
P.runs = real_runs
(sp / 'runs.txt').write_text(''.join(str(r) + '\n' for r in (good, cx, bad)))
assert not P.no_codex(), 'a run of Codex sessions only is no run without Codex sessions'
write(bad / 'stamp.json', SLURM('claude'))      # the file is a stamp now
assert P.runs() == [good, cx, bad] and P.no_codex() and len(said) == 1
with Looks() as net:
    assert P.runs() == [good, cx, bad] and P.no_codex() and P.runs() == [good, cx, bad]
    (sp / 'runs.txt').write_text(''.join(str(r) + '\n' for r in (good, cx)))
    assert P.runs() == [good, cx] and not P.no_codex(), 'a run that is no longer listed counts no longer'
assert net.stamps == [], 'a look at the pool reaches no stamp.json a second time: %s' % net.stamps

# what one Pool.no_codex() costs, on three runs of both tools: one listing of the pool, one check of the install for each
# run, the files those open, and one line in the log for a run of another install: as the tree before the modes, whose
# no_codex() is written out here (plain) and measured beside the tree's own
qp = root / 'qpool'
(qp / 'log').mkdir(parents=True)
three = []
for name in ('r1', 'r2', 'r3'):
    (qp / name / 'q').mkdir(parents=True)
    write(qp / name / 'config.json', {})
    pin(qp / name)
    three.append(qp / name)
(qp / 'runs.txt').write_text(''.join(str(r) + '\n' for r in three))
Q = sup.Pool(str(qp))
qsaid = []
Q.log = lambda *a: qsaid.append(' '.join(str(x) for x in a))
count = dict(listed=0, verify=0, opens=0, on=False)
real_listed, real_verify = sup.idle.listed, sup.release.verify


def listed_once(*a, **kw):
    count['listed'] += 1
    return real_listed(*a, **kw)


def verify_once(*a, **kw):
    count['verify'] += 1
    return real_verify(*a, **kw)


def opened(event, args):
    if count['on'] and event == 'open':
        count['opens'] += 1


def plain():
    """Pool.no_codex() as the tree before the modes has it, with the stamps taken out of Pool.runs() (every run: {})."""
    kept = Q.stamp
    Q.stamp = lambda run: {}
    try:
        cfgs = [sup.rj(run / 'config.json', {}) or {} for run in Q.runs()]
        return any(c.get('no_codex') or c.get('authors') == 'claude' for c in cfgs)
    finally:
        Q.stamp = kept


def measure(fn):
    count.update(listed=0, verify=0, opens=0)
    del qsaid[:]
    count['on'] = True
    try:
        v = fn()
    finally:
        count['on'] = False
    return v, count['listed'], count['verify'], count['opens'], [x.split(' ')[0] for x in qsaid]


sup.idle.listed, sup.release.verify = listed_once, verify_once
sys.addaudithook(opened)
try:
    forget()
    with Looks() as net:
        first = measure(Q.no_codex)
    assert net.stamps == [(k, r.name) for r in three for k in MISSING], 'the first look of a process at the pool: one look at each run\'s stamp.json: %s' % net.stamps
    with Looks() as net:
        second, ref2 = measure(Q.no_codex), measure(plain)
        assert first == second == ref2 and first[:3] == (False, 1, 3) and first[4] == [], (first, second, ref2)
        (three[1] / 'release.sha256').write_text('0' * 64 + '\n')      # one of the three is pinned to another install
        third, ref3 = measure(Q.no_codex), measure(plain)
        assert third == ref3 and third[:3] == (False, 1, 3) and third[4] == ['ALARM'], (third, ref3)
    assert net.stamps == [], net.stamps
    print('SUPPLY one Pool.no_codex() on three runs: the pool listed %d time, %d checks of the install, %d files opened, %d line in the log; with one run of '
          'another install: %d, %d, %d, %d (ALARM); the same numbers as the no_codex() of the tree before the modes on this tree' %
          (first[1], first[2], first[3], len(first[4]), third[1], third[2], third[3], len(third[4])))
finally:
    sup.idle.listed, sup.release.verify = real_listed, real_verify
src = c2vtree.find('supply.py', tree).read_text()
assert src.count('self.runs()') == 1, 'supply.py asks its own list of runs in one place, the line of no_codex() that was there'
src = c2vtree.find('lib.py', tree).read_text()
assert '    release.verify(C.RUN)\n    start_mode()' in src, 'the start of a scheduler reads the stamp right after the check of the install'

# ---------------------------------------------------------------- 7. no site file in reach
code = 'import sys, json; sys.path.insert(0, sys.argv[1]); import c2vtree, siteconf; print(json.dumps([siteconf.made(p) for p in sys.argv[2:]]))'
p = subprocess.run([py, '-c', code, str(tree), str(root / 'vp_plain'), str(root / 'vp_codex')], env=dict(os.environ, C2V_SITE=str(root / 'no-site.json')),
                   capture_output=True, text=True)
assert p.returncode == 0 and json.loads(p.stdout) == [{}, SLURM('codex')], (p.stdout, p.stderr)
assert set(Looks.every) <= {'os.stat'} and bool(Looks.every) == HOLDS, 'what a keeper adds to the calls counted above is one os.stat of a stamp it has read, and S0fix adds none: %s' % Looks.every
print('KEEPER the keeper of this tree %s' % ('holds a kept stamp to its file (the successor of S0fix): %d times in this test it asked by one os.stat whether the file it had read still '
                                             'stands; every other count is the one of S0fix' % len(Looks.every) if HOLDS else 'answers from memory (S0fix): after its one look no call names a stamp.json'))
print('PASS')
