# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The connector switch: run key `no_connectors`, site key `models.no_connectors`; true is ON. With it on, a Claude
session of the run starts with ENABLE_CLAUDEAI_MCP_SERVERS=false in its environment (the sandbox hands it in), so
the claude.ai connectors of the account its login belongs to are not loaded. No model session is started here: every session is a stand-in.

1. The one function, siteconf.connectors(cfg, made, site=None) -> (on, why). Its order (the config names the key;
   else, for a run not made yet, the site's value; else a stamp of a new mode; else off), its three sentences, that
   it reads nothing and changes nothing it is given. In a made run only the JSON value false turns the switch off.
2. A run that is not made yet: the site reader (a site file without the key is read as before; a value that is not
   true or false is refused), siteconf.connectors_new(cfg), and pool/mkrun.py, which writes the site's value into
   a config that does not name the key and nothing else. Refusals, also in a config that is handed on.
3. A start (lib.init): the switch is decided once, from the config the check of the install has just read. A run
   whose switch nothing chose (no key, no stamp) says nothing, writes no connectors.json, looks for none, and no
   task of it has a field. Each new mode with the key absent: the line, RUN/connectors.json, the field
   `no_connectors` on every Claude task and on no other. The explicit key both ways. A config changed by hand. A
   restart. A film hands its state to its scenes, and a variant takes the state of its scene (its record says
   what its scene's says).
3a. A program that never starts through lib.init. The switch never opens config.json for a run without a stamp:
   with no config held it answers "off, nothing chose" and keeps nothing; it decides, the config first, at the
   first question after lib holds the config. The film driver's own call (drivers/film.py: lib.hand_stamp(run,
   cfg, CFG)) through the tree's film probe, which skips lib.init: the film's own config decides there and nothing
   is read. Each of the five programs that bind a run by hand, by its own binding lines, in a process of its own;
   which of them can come to the question at all; a made-up program that binds by hand and hands out a task.
4. The node: the node agent's own `launch` gives the task its environment (the task's command is a stand-in that
   prints it). The agent does not set the name itself: it sets the harness's own mark, C2V_NO_CONNECTORS, to the
   session home it hands box.sh, for a Claude task that carries the field and for no other, and takes a mark it
   inherited out. For every such task its real box command line, started with that mark, hands the name in.
5. The sandbox: node/box.sh and node/box2.sh with the site's stand-in bubblewrap. The name is handed in, as the
   fixed `false`, only when the mark names the session home the script was given (however it is spelled). A
   variable of the name in the caller's own environment is never read: with it set to anything, or with a mark
   that is not that home, the command line is the one of the script without the added line.
5a. Every caller of the sandbox: the node agent, the hold's probe (run for real with a made-up site), the proof
   run (a row by source). With the name or a mark in the environment of whoever started them the bubblewrap
   command line is the reference's. A caller this test does not know fails it. pool/precheck.py (`check` of a
   pool) is known where the tree has it: it gives box.sh a home nobody can name before the call and starts no
   session there (by source).
5b. The hold's probe follows the site in force: it sets the mark, to the home it hands box.sh, for a Claude
   request where the site names a new mode or names the key true, and nothing elsewhere. Through the real
   box.sh the name is then handed in; and against hold.py without the three lines every file call is the same.
6. Whole scenes of the tree's own scheduler with stand-in sessions (tests/more/_scene.py).
Each part has a plant: the thing it holds is taken out, and the row must see it."""
import os
import re
import sys
os.environ['PILOT_NODE_NAME'] = 'nodeA-101'
for k in ('PILOT_NO_HOST', 'PILOT_FARM_ONLY', 'PILOT_FAKE'):
    os.environ.pop(k, None)
NAME = 'ENABLE_CLAUDEAI_MCP_SERVERS'
MARK = 'C2V_NO_CONNECTORS'                            # the harness's own mark: box.sh hands NAME=false in only by it, and only when it names the session's home
os.environ[NAME] = 'true'                             # what whoever starts a node has in its own environment is not what a task gets
os.environ[MARK] = '1'                                # ... and not the mark either
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'tests' / 'core'))
from fixture import *
import c2vtree  # noqa: E402,F401
import ast
import base64
import builtins
import copy
import io
import time
import homes
import hold
import siteconf
import _site_made  # noqa: E402
from _port_pm1_facts import FACTS  # noqa: E402

py = sys.executable
more = tree / 'tests' / 'more'
root = root.resolve()
lib.pace = lambda *a, **kw: None
lib._beat = lambda: None                              # no heartbeat thread in a test
LOG = []
lib.log = lambda *a: LOG.append(' '.join(str(x) for x in a))
SL = lambda mode: dict(backend='slurm', models=mode)      # noqa: E731
LO = lambda mode: dict(backend='local', models=mode)      # noqa: E731
NEW_MODES = [LO('both'), LO('codex'), LO('claude'), SL('codex'), SL('claude')]
W_CFG = 'the config of the run says `no_connectors`: %s'
W_SITE = 'the site file says `models.no_connectors`: %s, and a run made here gets that in its config'
W_MADE = 'the run is made as backend "%s", models "%s" and no key names `no_connectors`: it is on by default in such a run'
by_stamp = lambda made: W_MADE % (made['backend'], made['models'])      # noqa: E731
FILE = siteconf.CONNECTORS
assert FILE == 'connectors.json'
assert siteconf.SWITCHES == ('models.no_connectors',), 'the site keys that are true or false and may be left out are not the one of the switch: %s' % (siteconf.SWITCHES,)

# part 6's four whole scenes are started here and read at the end
SCENES = [('w_both', dict(fable=True), None, False, None), ('w_local', dict(fable=True, backend='local'), LO('both'), True, by_stamp(LO('both'))),
          ('w_off', dict(fable=True, no_connectors=False, backend='local'), LO('both'), False, W_CFG % 'false'), ('w_true', dict(fable=True, no_connectors=True), None, True, W_CFG % 'true')]
procs = {}
for tag, cfg, stamp, on, why in SCENES:
    env = {k: v for k, v in os.environ.items() if k not in ('CASE', 'KILL', 'CONFIG', 'PLUG', 'SIZE', 'PORT_PM1_STAMP', NAME, MARK)}
    env['CONFIG'] = json.dumps(cfg)
    if stamp:
        env.update(PLUG=str(more / '_port_pm1_plug.py'), PORT_PM1_STAMP=json.dumps(stamp))
    (root / tag).mkdir()
    procs[tag] = subprocess.Popen([py, '-Bu', str(more / '_scene.py'), str(tree), str(root / tag / 'scene')], env=env, stdout=open(root / (tag + '.out'), 'w'), stderr=subprocess.STDOUT)

# part 3a's film probes are started here too. The tree's own probe of a film (tests/more/_editsafe_probe.py: film.main() with stand-in sessions and lib.init
# replaced by nothing) is run as it is; around it: the film's config gets what the row asks, every open of the film's config.json is counted, and the question of
# the switch is counted too. const: the question answered by a constant (a tree without the switch). old, noown: plants
FILM_PROBE = r"""
import json, os, runpy, sys
from pathlib import Path
tree, out, work, extra, mode = Path(sys.argv[1]), sys.argv[2], sys.argv[3], json.loads(sys.argv[4]), sys.argv[5].split('+')
more = tree / 'tests' / 'more'
probe = more / '_editsafe_probe.py'
os.makedirs(work)                                 # (the probe's stand-in for the fixture's folder is not needed here: the fixture is loaded before it)
sys.argv = [str(probe), str(tree), out + '.rec', work, 'film']
sys.path.insert(0, str(more))
sys.path.insert(0, str(tree / 'tests' / 'core'))
opens = []


def hook(event, args):
    if event == 'open' and args and isinstance(args[0], (str, bytes, os.PathLike)) and os.path.basename(os.fsdecode(args[0])) == 'config.json':
        opens.append(os.path.realpath(os.fsdecode(args[0])))


sys.addaudithook(hook)
import _film                                      # the fixture of the tree's film probe: a film run with two scenes
import lib
real_run, real_conn, real_hand = _film.film_run, lib.connectors, lib.hand_stamp
_film.film_run = lambda shots, cfg=None, **kw: real_run(shots, cfg=dict(cfg or {}, **extra), **kw)
asked, within = [], []


def conn(run_cfg=None):
    asked.append(isinstance(run_cfg, dict))
    n = len(opens)
    try:
        if 'const' in mode:
            return False, None
        if 'old' in mode and not isinstance(run_cfg, dict) and lib.C.RUN is not None and str(lib.C.RUN) not in lib._SWITCH:
            lib.cfg('no_connectors')              # (plant) the read the question made before
        return real_conn(run_cfg)
    finally:
        within.extend(opens[n:])                  # what was opened while the question was answered


lib.connectors = conn
if 'noown' in mode:                               # (plant) the film driver's line without the film's own config
    lib.hand_stamp = lambda scene_run, scene_cfg=None, own_cfg=None: real_hand(scene_run, scene_cfg)
runpy.run_path(str(probe), run_name='__main__')
rec = json.loads(Path(out + '.rec').read_text())
film = os.path.realpath(_film.run / 'config.json')
Path(out).write_text(json.dumps(dict(scenes=rec['scene configs'], rc=rec['rc'], opens=sum(x == film for x in opens), asked=asked, held=lib.C.CFG is not None,
                                     kept=[list(v) for v in lib._SWITCH.values()], within=sum(x == film for x in within))))
"""
(root / 'film_probe.py').write_text(FILM_PROBE)
FPROBES = [('fp_true', dict(no_connectors=True), 'real'), ('fp_none', {}, 'real'), ('fp_const', {}, 'const'), ('fp_noown', dict(no_connectors=True), 'noown'), ('fp_old', {}, 'noown+old')]
for tag, extra, mode in FPROBES:
    env = {k: v for k, v in os.environ.items() if k not in ('CASE', 'KILL', 'CONFIG', 'PLUG', 'SIZE', 'PORT_PM1_STAMP', NAME, MARK)}
    procs[tag] = subprocess.Popen([py, '-Bu', str(root / 'film_probe.py'), str(tree), str(root / (tag + '.json')), str(root / (tag + '_w')), json.dumps(extra), mode], env=env,
                                  stdout=open(root / (tag + '.out'), 'w'), stderr=subprocess.STDOUT)

# every call of this process that names a connectors.json, from here to the end (the rows of the default path read it)
SEEN, MINE = [], [0]


def _watch(mod, name):
    real = getattr(mod, name)

    def call(*a, **kw):
        for x in list(a) + list(kw.values()):
            if not MINE[0] and isinstance(x, (str, bytes, os.PathLike)) and os.path.basename(os.fsdecode(x)) == FILE:
                SEEN.append((name, os.fsdecode(x)))
        return real(*a, **kw)
    setattr(mod, name, call)


def exists(p):
    """This test's own look at a file: not one of the calls it counts."""
    MINE[0] += 1
    try:
        return os.path.lexists(p)
    finally:
        MINE[0] -= 1


for _n in ('stat', 'lstat', 'access', 'open', 'replace', 'rename', 'listdir'):
    _watch(os, _n)
_watch(builtins, 'open')
_watch(io, 'open')
# Every file this process opens from here on is written down (an audit hook: it sees an open however it is called, also one that goes past the names of os,
# builtins and io that the rows of this test replace); MINE: the test's own looks are not counted.
AUDIT = []


def _hook(event, args):
    if event == 'open' and not MINE[0] and args and isinstance(args[0], (str, bytes, os.PathLike)):
        AUDIT.append(os.fsdecode(args[0]))


sys.addaudithook(_hook)


def planted(fn, what, word):
    """A plant: fn() holds a row against a tree whose line was taken out, and must fail there (word: of that row's own sentence)."""
    try:
        fn()
    except AssertionError as exc:
        assert word in str(exc), 'the plant (%s) fails at another place: %s' % (what, str(exc)[:400])
        return 1
    raise AssertionError('the plant is not seen: %s' % what)


# ---------------------------------------------------------------- 1. the one function
C = siteconf.connectors


class NoRead:
    """While it is on, no file is opened and no folder is asked about."""
    NAMES = ('stat', 'lstat', 'access', 'open', 'listdir', 'scandir')

    def __enter__(self):
        self.real = [(os, n, getattr(os, n)) for n in self.NAMES] + [(builtins, 'open', builtins.open), (io, 'open', io.open)]
        self.at = len(AUDIT)

        def no(*a, **kw):
            raise AssertionError('siteconf.connectors read something: %r' % (a,))
        for mod, n, _ in self.real:
            setattr(mod, n, no)

    def __exit__(self, *exc):
        for mod, n, real in self.real:
            setattr(mod, n, real)
        assert AUDIT[self.at:] == [], 'siteconf.connectors opened %s' % AUDIT[self.at:]


TABLE = [(({}, {}), (False, None)), ((None, None), (False, None)), ((dict(frames=9, models='both'), {}), (False, None)),
         ((dict(no_connectors=None), {}), (False, None)), (({}, SL('both')), (False, None)),
         ((dict(no_connectors=True), {}), (True, W_CFG % 'true')), ((dict(no_connectors=False), {}), (False, W_CFG % 'false')),
         # a run that is not made yet: the site's value, under the config's
         (({}, {}, True), (True, W_SITE % 'true')), (({}, {}, False), (False, W_SITE % 'false')), (({}, LO('both'), False), (False, W_SITE % 'false')),
         ((dict(no_connectors=True), {}, False), (True, W_CFG % 'true')), ((dict(no_connectors=False), LO('claude'), True), (False, W_CFG % 'false')),
         ((dict(no_connectors=None), {}, True), (True, W_SITE % 'true'))]
for made in NEW_MODES:
    TABLE += [(({}, made), (True, by_stamp(made))), ((dict(no_connectors=None, frames=9), made), (True, by_stamp(made))),
              ((dict(no_connectors=False), made), (False, W_CFG % 'false')), ((dict(no_connectors=True), made), (True, W_CFG % 'true'))]
HAND = ('false', 'no', 'off', 0, 0.0, 1, 'true', [], {})        # a config changed by hand: none of these is the JSON value false
for v in HAND:
    for made in ({}, LO('both'), SL('claude')):
        TABLE.append(((dict(no_connectors=v), made), (True, W_CFG % json.dumps(v))))


def table_row(fn):
    with NoRead():
        for args, want in TABLE:
            before = copy.deepcopy(args)
            got = fn(*args)
            assert got == want and type(got[0]) is bool, 'siteconf.connectors%r answers %r, not %r' % (args, got, want)
            assert args == before, 'siteconf.connectors changed what it was given: %s' % (args,)


table_row(C)
SRC_SITE = (tree / 'siteconf.py').read_text()
NAMED = "    named = cfg.get('no_connectors') if isinstance(cfg, dict) else None\n"


def function_with(old, new):
    """(plant) siteconf.connectors with one line changed."""
    assert SRC_SITE.count(old) == 1, old
    ns = {'__file__': str(tree / 'siteconf.py'), '__name__': 'siteconf_planted'}
    exec(compile(SRC_SITE.replace(old, new), str(tree / 'siteconf.py'), 'exec'), ns)
    return ns['connectors']


fn_plants = planted(lambda: table_row(function_with('    if site is not None:\n', '    if False:\n')), 'the function without the site\'s value', 'siteconf.connectors({}, {}, True) answers (False, None)')
fn_plants += planted(lambda: table_row(function_with('        return named is not False, ', '        return bool(named), ')), 'a function that takes every false-like value as off',
                     "siteconf.connectors({'no_connectors': 0}, {}) answers (False, ")
fn_plants += planted(lambda: table_row(function_with('    if mode != (BACKENDS[0], MODES[0]):\n', '    if False:\n')), 'a function that does not look at the stamp',
                     "siteconf.connectors({}, {'backend': 'local', 'models': 'both'}) answers (False, None)")
fn_plants += planted(lambda: table_row(function_with(NAMED, "    __import__('_io').open(__file__, 'rb').close()\n" + NAMED)), 'a function that opens a file past the names of os, builtins and io',
                     'siteconf.connectors opened')
print('FUNCTION the table again, with every open of this process written down by an audit hook: siteconf.connectors opened no file. Plants seen at the table: %d (the function '
      'without the site\'s value; one that takes every false-like value as off; one that does not look at the stamp; one that opens a file past the names the row replaces)' % fn_plants)
print('FUNCTION siteconf.connectors(cfg, made, site=None): %d cases, nothing read, nothing changed. Off with no reason for a run that names nothing and has no stamp '
      '(or a stamp of slurm and both); on by the stamp in %d new modes; the key both ways in every mode; a site value under the config\'s; in a made run only '
      'the JSON false is off (%d hand-made values are on)' % (len(TABLE), len(NEW_MODES), len(HAND)))

# ---------------------------------------------------------------- 2. a run that is not made yet
SITES, PATHS, GROUP = {}, {}, {}


def site_file(tag, **change):
    """A made-up site file: backend, mode, and the switch (`switch` absent: the key is not named). A site with the backend `local` holds, of the group `local`,
    exactly what the tree under test asks of such a file, read from the tree's own table (siteconf.LOCAL: key -> (type, may be empty); LOCAL_NEEDED): a folder
    below the site's own for a string, [0] for a list (one card by its index: only its shape is looked at), 1 for a whole number. A tree whose backend `local`
    has no site key of its own gets no group: it refuses one. Should a tree ask for something this cannot give, the row that reads the file fails with the
    tree's own sentence (the same form as tests/more/port_pm1_witness.py)."""
    folder = root / ('site_' + tag)
    path, site = _site_made.write(folder, siteconf.KINDS)
    models = dict(site['models'])
    if 'mode' in change:
        models['mode'] = change['mode']
    if 'switch' in change:
        models['no_connectors'] = change['switch']
    site = dict(site, models=models)
    if 'backend' in change:
        site['backend'] = change['backend']
    group = {}
    if change.get('backend') == 'local':
        for key, (kind, empty) in sorted(siteconf.LOCAL.items()):
            if key in getattr(siteconf, 'LOCAL_NEEDED', ()) or not empty:
                name = key.split('.', 1)[1]
                assert kind in (str, list, int), 'the site key %s of the backend local has a type this test has no made-up value for: %s' % (key, kind)
                if kind is str:
                    (folder / ('made-' + name)).mkdir(exist_ok=True)
                group[name] = str(folder / ('made-' + name)) if kind is str else [0] if kind is list else 1
        if group:
            site['local'] = group
    path.write_text(json.dumps(site, indent=1))
    SITES[tag], PATHS[tag], GROUP[tag] = dict(os.environ, **{siteconf.ENV: str(path)}), path, sorted(group)
    return path


site_file('plain')
site_file('on', switch=True)
site_file('off', switch=False)
site_file('null', switch=None)
site_file('codex', mode='codex')
site_file('codex_off', mode='codex', switch=False)
site_file('claude', mode='claude')
site_file('claude_off', mode='claude', switch=False)
# The local sites are made on every tree, also on one whose backend `local` has site keys of its own. (Before, the rows of a local SITE were left out on such
# a tree: five of siteconf.connectors_new, the variant `vs_e`, three of the hold's decision. A row that is left out reads like one that passed.)
site_file('local', backend='local')
site_file('local_off', backend='local', switch=False)
ASK = ('import json, sys\nsys.path.insert(0, sys.argv[1])\nimport siteconf\nout = []\nfor c in json.loads(sys.argv[2]):\n    try:\n        out.append(siteconf.connectors_new(c))\n'
       '    except SystemExit as e:\n        out.append(["STOP", str(e)])\nprint(json.dumps(out))\n')
# The plants of the rows of siteconf.connectors_new: the tree's siteconf.py with one line changed, in the process that asks.
#   no_backend: stamp() takes the first backend where it takes the site's: the backend of the site does not reach the decision
#   no_site:    connectors_new() does not hand the one function what the site file names
ASK_PLANTS = dict(no_backend=('    made = (site().backend, models_mode(cfg))\n', '    made = (BACKENDS[0], models_mode(cfg))\n'),
                  no_site=(' + connectors(cfg, stamp(cfg), has)\n', ' + connectors(cfg, stamp(cfg))\n'))
ASK_PLANTED = ('import json, sys\nsys.path.insert(0, sys.argv[1])\nimport siteconf\nold, new = json.loads(sys.argv[3])\nsrc = open(siteconf.__file__).read()\n'
               'assert src.count(old) == 1, "siteconf.py has no line: " + old.strip()\nns = {"__file__": siteconf.__file__, "__name__": "siteconf_planted"}\n'
               'exec(compile(src.replace(old, new), siteconf.__file__, "exec"), ns)\nout = []\nfor c in json.loads(sys.argv[2]):\n    try:\n        out.append(ns["connectors_new"](c))\n'
               '    except SystemExit as e:\n        out.append(["STOP", str(e)])\nprint(json.dumps(out))\n')


def new(tag, *cfgs, plant=None):
    p = subprocess.run([py, '-c', ASK, str(tree), json.dumps(cfgs)] if plant is None else [py, '-c', ASK_PLANTED, str(tree), json.dumps(cfgs), json.dumps(ASK_PLANTS[plant])],
                       capture_output=True, text=True, env=SITES[tag])
    assert p.returncode == 0, p.stderr[-2000:]
    return [tuple(x) for x in json.loads(p.stdout)]


# the site reader: a file without the key is read as before
flat_plain, flat_on = siteconf.read(PATHS['plain']), siteconf.read(PATHS['on'])
assert 'models.no_connectors' not in flat_plain and flat_on['models.no_connectors'] is True and siteconf.read(PATHS['off'])['models.no_connectors'] is False
same = lambda flat, tag: json.dumps({k: v for k, v in flat.items() if k != 'models.no_connectors'}, sort_keys=True, default=str).replace('site_' + tag, 'site_plain')      # noqa: E731
assert same(flat_on, 'on') == same(flat_plain, 'plain'), 'the key changes another setting of the site'
flat_null = siteconf.read(PATHS['null'])              # null names nothing: the file is read as one without the key
assert 'models.no_connectors' not in flat_null and same(flat_null, 'null') == same(flat_plain, 'plain') and list(flat_null) == list(flat_plain)
src = (tree / 'siteconf.py').read_text()
lines = [ln for ln in src.splitlines(True) if 'switches' in ln]
assert len(lines) == 6, lines                         # the reader's added lines: taken out, null dropped, the loop (three lines), put back
ref = {'__file__': str(tree / 'siteconf.py'), '__name__': 'siteconf_before'}
before_src = src
for ln in lines:
    before_src = before_src.replace(ln, '')
exec(compile(before_src, str(tree / 'siteconf.py'), 'exec'), ref)
assert ref['read'](PATHS['plain']) == flat_plain and list(ref['read'](PATHS['plain'])) == list(flat_plain), 'a site file without the key is not read as the reader without the switch reads it'
try:                                                  # (to that reader the key is no site key at all)
    ref['read'](PATHS['on'])
    raise AssertionError('the reader without the added lines takes the key')
except SystemExit as exc:
    assert '`models.no_connectors` is no site key' in str(exc), str(exc)
sh = {t: subprocess.run([py, str(tree / 'siteconf.py'), 'sh'], capture_output=True, text=True, env=SITES[t]) for t in ('plain', 'on')}
names_of = lambda text: sorted(ln.split('=', 1)[0] for ln in text.splitlines())      # noqa: E731
assert sh['plain'].returncode == 0 and sh['on'].returncode == 0 and names_of(sh['plain'].stdout) == names_of(sh['on'].stdout) and 'onnector' not in sh['on'].stdout.lower(), \
    'the key gives the shell programs a name'
BAD_SITE = ('yes', 'true', 'false', 0, 1, [], {})
for i, v in enumerate(BAD_SITE):
    site_file('bad%d' % i, switch=v)
    got = new('bad%d' % i, {})
    assert got[0][0] == 'STOP' and '`models.no_connectors` must be true or false' in got[0][1] and repr(v) in got[0][1], (v, got)
print('SITE a site file without `models.no_connectors` is read as the reader without the switch reads it (%d keys, equal, in the same order); one with null for it is read '
      'the same; true and false are kept; the shell gets no name for it; %d values that are not true, false or null are refused in one sentence' % (len(flat_plain), len(BAD_SITE)))

# siteconf.connectors_new(cfg) -> (what mkrun.py writes, on, why)
T, F, N = dict(no_connectors=True), dict(no_connectors=False), dict(no_connectors=None)
NEW = [('plain', {}, (None, False, None)), ('null', {}, (None, False, None)), ('null', dict(models='codex'), (None, True, by_stamp(SL('codex')))), ('plain', N, (None, False, None)), ('plain', T, (None, True, W_CFG % 'true')), ('plain', F, (None, False, W_CFG % 'false')),
       ('plain', dict(models='codex'), (None, True, by_stamp(SL('codex')))), ('plain', dict(models='claude', no_connectors=False), (None, False, W_CFG % 'false')),
       ('on', {}, (True, True, W_SITE % 'true')), ('on', N, (True, True, W_SITE % 'true')), ('on', F, (None, False, W_CFG % 'false')), ('on', T, (None, True, W_CFG % 'true')),
       ('off', {}, (False, False, W_SITE % 'false')), ('off', T, (None, True, W_CFG % 'true')), ('off', dict(models='claude'), (False, False, W_SITE % 'false')),
       ('codex', {}, (None, True, by_stamp(SL('codex')))), ('codex', F, (None, False, W_CFG % 'false')), ('codex_off', {}, (False, False, W_SITE % 'false')),
       ('claude', {}, (None, True, by_stamp(SL('claude')))), ('local', {}, (None, True, by_stamp(LO('both')))), ('local', dict(models='codex'), (None, True, by_stamp(LO('codex')))),
       ('local', F, (None, False, W_CFG % 'false')), ('local_off', {}, (False, False, W_SITE % 'false')), ('local_off', T, (None, True, W_CFG % 'true'))]


def new_rows(tag, plant=None):
    """The rows of one site: what siteconf.connectors_new answers, in a process whose site file is the made-up one `tag`, for each config of NEW on that site."""
    rows = [(c, w) for t, c, w in NEW if t == tag]
    got = new(tag, *[c for c, _ in rows], plant=plant)
    for (c, w), g in zip(rows, got):
        assert g == w, ('site %s, config %s' % (tag, json.dumps(c)), g, w)
    return len(rows)


assert sum(new_rows(tag) for tag in sorted(set(t for t, _, _ in NEW))) == len(NEW) and [t for t, _, _ in NEW].count('local') == 3 and [t for t, _, _ in NEW].count('local_off') == 2
new_plants = planted(lambda: new_rows('local', 'no_backend'), 'a siteconf.py whose stamp() does not take the backend of the site, on the site local',
                     "'site local, config {}', (None, False, None)")
new_plants += planted(lambda: new_rows('local_off', 'no_site'), 'a siteconf.py whose connectors_new() does not hand on what the site names, on the site local_off',
                      "'site local_off, config {}', (False, True, ")
BAD = ('yes', 'true', 'false', 0, 1, [], {})
bad_cfgs = [dict(no_connectors=v) for v in BAD] + [dict(scene_cfg=dict(no_connectors='no')), dict(graphic_cfg=dict(no_connectors=1)),
                                                   dict(graphic_cfg=dict(scene_cfg=dict(no_connectors='off'))), dict(no_connectors=True, scene_cfg=dict(no_connectors=0))]
where = ['no_connectors'] * len(BAD) + ['scene_cfg.no_connectors', 'graphic_cfg.no_connectors', 'graphic_cfg.scene_cfg.no_connectors', 'scene_cfg.no_connectors']
for c, w, g in zip(bad_cfgs, where, new('plain', *bad_cfgs)):
    assert g[0] == 'STOP' and 'the config key `%s` must be true or false' % w in g[1], (c, g)
assert new('plain', dict(scene_cfg=dict(no_connectors=False), graphic_cfg=dict(scene_cfg=dict(no_connectors=None)))) == [(None, False, None)], 'a handed config may name true, false or null'
print('NEW siteconf.connectors_new(cfg) for a run made now: %d cases on %d site files (the config over the site, the site over the stamp); %d configs whose value is not '
      'true or false are refused, also inside scene_cfg and graphic_cfg. On the sites of the backend local (their file holds of the group `local`: %s): 3 cases on '
      'the site that names nothing, 2 on the one that names the key false; plants seen at these rows: %d (a stamp() that does not take the backend of the site; a '
      'connectors_new() that does not hand on what the site names)'
      % (len(NEW), len(set(t for t, _, _ in NEW)), len(bad_cfgs), ', '.join(GROUP['local']) or 'nothing, this tree asks nothing there', new_plants))

# pool/mkrun.py: written at the making, and nothing else
pool = root / 'pool'
pool.mkdir()
MK = [str(c2vtree.find('mkrun.py', tree)), str(pool)]
OPTS = ['--no-auth', '--hi', '2', '--med', '3', '--hold', '--config']
PLANT_MK = ('import sys\nsys.argv = sys.argv[1:]\nsrc = open(sys.argv[0]).read()\nold = "if switch is not None:"\nassert src.count(old) == 1\n'
            'exec(compile(src.replace(old, "if False:"), sys.argv[0], "exec"), {"__file__": sys.argv[0], "__name__": "__main__"})\n')


def mkrun(tag, name, cfg, plant=False):
    return subprocess.run([py] + (['-c', PLANT_MK] if plant else []) + MK + [name] + OPTS + [json.dumps(cfg)], capture_output=True, text=True, env=SITES[tag])


MADE = [('plain', {}, None), ('null', dict(frames=9), None), ('plain', dict(frames=9), None), ('plain', T, None), ('plain', dict(frames=9, no_connectors=False), None), ('plain', N, None),
        ('on', dict(frames=9), dict(frames=9, no_connectors=True)), ('on', {}, T), ('on', F, None), ('on', dict(no_connectors=None, frames=9), dict(no_connectors=True, frames=9)),
        ('off', {}, F), ('off', dict(frames=9, no_connectors=True), None), ('codex', dict(frames=9), dict(frames=9, models='codex')),
        ('codex_off', dict(frames=9), dict(frames=9, models='codex', no_connectors=False)), ('codex_off', dict(models='codex', no_connectors=True), None)]
for i, (tag, cfg, want) in enumerate(MADE):
    p = mkrun(tag, 'mk%d' % i, cfg)
    assert p.returncode == 0, (tag, cfg, p.stderr[-1500:])
    text = (pool / ('mk%d' % i) / 'config.json').read_text()
    if want is None:
        assert text == json.dumps(cfg, indent=1), 'site %s, config %s: the config is not byte for byte what was given: %s' % (tag, json.dumps(cfg), text)
    else:
        assert json.loads(text) == want and list(json.loads(text)) == list(want) and text == json.dumps(want, indent=1), (tag, cfg, text)
    assert not exists(pool / ('mk%d' % i) / FILE), 'mkrun.py writes no connectors.json: the start of the run does'
p = mkrun('on', 'mk_plant', dict(frames=9), plant=True)
assert p.returncode == 0 and json.loads((pool / 'mk_plant' / 'config.json').read_text()) == dict(frames=9), 'the plant (mkrun.py without its line) still writes the site\'s value'
for i, (c, w) in enumerate(zip(bad_cfgs, where)):
    p = mkrun('plain', 'mk_bad%d' % i, c)
    assert p.returncode != 0 and not (pool / ('mk_bad%d' % i)).exists() and 'the config key `%s` must be true or false' % w in p.stderr, (c, p.returncode, p.stderr[-600:])
print('MKRUN pool/mkrun.py: %d makings. With neither the config nor the site naming the key, and wherever the config names it, config.json is byte for byte what was '
      'given; the site\'s value is written into a config that does not name it (after the keys given, or where a null stood); the plant (the line out) writes nothing; '
      '%d configs with a value that is not true or false make no run' % (len(MADE), len(bad_cfgs)))

# ---------------------------------------------------------------- 3. a start
RUNS = {}


def mk(name, cfg, made=None):
    r = root / name
    if made and made['backend'] != 'slurm' and cfg.get('backend') is None:
        cfg = dict(cfg, backend=made['backend'])      # (a run of another backend than slurm names it in its config, as every door that makes one writes it: siteconf.backend_held)
    for d in ('q/done', 'q/run', 'q/todo', 's', 'hand', 'lease', 'tasks', 'stage', 'set', 'reports'):
        (r / d).mkdir(parents=True)
    write(r / 'config.json', cfg)
    if made:
        write(r / 'stamp.json', made)
        if made['backend'] == 'local':                # (a run of one local machine, built by hand: the facts of its machine lie in the run)
            write(r / 'machine.json', FACTS)
    for p in ('hi', 'med'):
        for i in range(6):
            homes.write_home(r / 'homes' / p / ('%03d' % i), b'{}', homes.TOML % ('stand-in-' + p, 'low'))
    pin(r)
    RUNS[name] = r
    return r


# Of the last start: [the opens of the run's config.json, the opens of any connectors.json, for each question to the one function how often the run's config.json
# had been opened by then]. A start opens its run's config.json once, by the check of the install, as before the key, and the switch is decided from that read.
# A run of ONE model tool says at the end of its start which config keys do not act in it (lib.say_mode); that is the first question to the config, and the
# first question reads the file into an object of lib's own (lib.cfg): such a start opens it twice, the second time after the decision.
AT_START = []
opens_of_start = lambda made: 1 if not made or made['models'] == 'both' else 2      # noqa: E731


def start(r):
    """A new process starts on the run, as a scheduler does: lib.init. Returns the lines it said about the switch."""
    lib.C.CFG = None
    for x in (lib.C.SUB, lib.C.SAME, lib.C.CTL):
        x.clear()
    siteconf._made.clear()
    lib._MADE.clear()
    lib._SWITCH.clear()
    del LOG[:]
    at, asked, real = len(AUDIT), [], siteconf.connectors

    def counted(*a, **kw):
        asked.append(sum(p == str(r / 'config.json') for p in AUDIT[at:]))
        return real(*a, **kw)
    siteconf.connectors = counted
    try:
        lib.init(r)
    finally:
        siteconf.connectors = real
    AT_START[:] = [[p for p in AUDIT[at:] if p == str(r / 'config.json')], [p for p in AUDIT[at:] if os.path.basename(p) == FILE], asked]
    return [ln for ln in LOG if 'onnector' in ln]


PRINT = 'echo "switch=[${%s-unset}] name=[${%s-unset}]"' % (MARK, NAME)


# The minutes of every task this test queues. A task waits in the queue no longer than its minutes and its grace, counted from the moment it was queued
# (lib.submit: `hard`), and the node's claim leaves a task whose time is over to the scheduler (node/agent.py, claim: "its time is over"). The rows of the node
# start these tasks long after they were queued, so their time has to outlast the test: tests/ckloop.sh ends a test after 15 minutes. With 2
# minutes a code task had 150 s, and on a loaded node the first one queued (d_plain) was left in the queue (a control of the independent review)
MIN = 60


def tasks(tag):
    """One session under each seat name and one code task, made as their callers make them: {name: its record}."""
    r, out = lib.C.RUN, {}
    for nm, model in ((tag + '_c', 'claude'), (tag + '_x', 'codex')):
        d = lib.new_session(nm, 'Say which switch you got.', 'probe ' + nm, pool=None if model == 'claude' else 'hi', warm=False)
        lib.submit(nm, d, kind=model, ngpu=0, minutes=MIN)
    lib.code_task(tag + '_k', [], PRINT, ngpu=0, minutes=MIN)
    for nm in (tag + '_c', tag + '_x', tag + '_k'):
        t = lib.read_json(r / 'tasks' / (nm + '.json'))
        queued = [lib.read_json(p) for p in (r / 'q' / 'todo').glob('?_%s.json' % nm)]
        assert len(queued) == 1 and queued[0].get('no_connectors') == t.get('no_connectors') and ('no_connectors' in queued[0]) == ('no_connectors' in t), nm
        assert lib.task_question(Path(t['dir']), t['kind'], t) == t['question'], 'the field is part of the question of %s' % nm
        out[nm] = t
    return out


def held(tag, cfg, made, on, why, kinds):
    """The row of one run: what it says at its start, its file, and which of its tasks carry the field."""
    r = mk(tag, cfg, made)
    said = start(r)
    assert lib.connectors() == (on, why), (tag, lib.connectors())
    assert AT_START[2] == [1], 'the start of %s asked the one function %d time(s), its config.json opened %s time(s) by then: the switch is decided once in a start, from the one read ' \
        'of the config that the check of the install made' % (tag, len(AT_START[2]), AT_START[2])
    assert len(AT_START[0]) == opens_of_start(made), 'the start of %s (stamp %s) opened its config.json %d times, not %d' % (tag, made, len(AT_START[0]), opens_of_start(made))
    if why is None:
        assert said == [] and not exists(r / FILE) and not [x for x in SEEN if x[1].startswith(str(r) + os.sep)], (tag, said, SEEN[-3:])
        assert AT_START[1] == [], 'the start of %s, a run whose switch nothing chose, opened a connectors.json: %s' % (tag, AT_START[1])
    else:
        assert said == ['the connector switch (`no_connectors`) is %s: %s' % ('on' if on else 'off', why)], (tag, said)
        assert (r / FILE).read_text() == json.dumps(dict(on=on, why=why), indent=1, ensure_ascii=False), (tag, (r / FILE).read_text())
        assert not [p.name for p in r.iterdir() if p.name.startswith('.' + FILE)], 'a part of the file is left'
    got = tasks(tag)
    assert [got[tag + s]['kind'] for s in ('_c', '_x', '_k')] == kinds, (tag, [t['kind'] for t in got.values()])
    for nm, t in got.items():
        want = on and t['kind'] == 'claude'
        assert ('no_connectors' in t) == want and t.get('no_connectors') == (True if want else None), \
            '%s (%s) of the run %s: `no_connectors` is %r' % (nm, t['kind'], tag, t.get('no_connectors', 'absent'))
    if why is None:
        assert not [x for x in SEEN if x[1].startswith(str(r) + os.sep)] and not exists(r / FILE), 'a run whose switch nothing chose looked for, or wrote, a connectors.json'
    return got


KINDS = dict(both=['claude', 'codex', 'cmd'], codex=['codex', 'codex', 'cmd'], claude=['claude', 'claude', 'cmd'])
mode_cfg = lambda made, **more: dict(dict(frames=9), **(dict(models=made['models']) if made['models'] != 'both' else {}), **more)      # noqa: E731
held('d_plain', dict(frames=9), None, False, None, KINDS['both'])
held('d_both', dict(frames=9, models='both'), None, False, None, KINDS['both'])
held('d_null', dict(frames=9, no_connectors=None), None, False, None, KINDS['both'])
for i, made in enumerate(NEW_MODES):
    held('n%d' % i, mode_cfg(made), made, True, by_stamp(made), KINDS[made['models']])
    held('f%d' % i, mode_cfg(made, no_connectors=False), made, False, W_CFG % 'false', KINDS[made['models']])
    held('t%d' % i, mode_cfg(made, no_connectors=True), made, True, W_CFG % 'true', KINDS[made['models']])
held('e_true', dict(frames=9, no_connectors=True), None, True, W_CFG % 'true', KINDS['both'])
held('e_false', dict(frames=9, no_connectors=False), None, False, W_CFG % 'false', KINDS['both'])
for i, v in enumerate(HAND[:5]):                      # a config changed by hand after the run was made (the pin is the changed config's)
    held('h%d' % i, dict(frames=9, no_connectors=v), LO('both') if i % 2 else None, True, W_CFG % json.dumps(v), KINDS['both'])
held('h_null', dict(frames=9, models='claude', no_connectors=None), SL('claude'), True, by_stamp(SL('claude')), KINDS['claude'])
print('START lib.init decides once. Nothing chose (no key or null, no stamp): nothing said, no connectors.json, no call that names one, no field on any task. '
      'Each of the %d new modes with the key absent: the line, RUN/connectors.json with the function\'s words, the field on every Claude task and on no Codex or '
      'code task (a run of Codex sessions has none to carry it). Explicit false in each: off and said, no field. Explicit true, with slurm and both too: on. '
      'A config changed by hand (%s): on; null: as not named' % (len(NEW_MODES), ', '.join(json.dumps(v) for v in HAND[:5])))

# decided at the start from the config in hand, and kept: no read for it, no site asked, the same answer for the life of the process
r = mk('kept', dict(frames=9), LO('both'))
real_site, real_read = siteconf.site, lib.read_json
opened = []
lib.read_json = lambda p, *a, **kw: (opened.append(str(p)), real_read(p, *a, **kw))[1]
siteconf.site = lambda *a, **kw: (_ for _ in ()).throw(AssertionError('a made run asked the site file about the switch'))
try:
    lib.C.CFG = None
    for x in (siteconf._made, lib._MADE, lib._SWITCH):
        x.clear()
    lib.C.RUN = r
    at = len(AUDIT)
    lib.release.verify(r)
    lib.start_mode()
    assert lib._SWITCH == {str(r): (True, by_stamp(LO('both')))} and lib.C.CFG is None, 'the start decided from a config of its own reading'
    assert not [p for p in opened if p.endswith('config.json')], 'the start read a config.json for the switch: %s' % opened
    assert [p for p in AUDIT[at:] if p.endswith('config.json')] == [str(r / 'config.json')], \
        'the check of the install and the deciding of the switch opened a config.json other than once, the check\'s own: %s' % [p for p in AUDIT[at:] if p.endswith('config.json')]
    write(r / 'config.json', dict(frames=9, no_connectors=False))      # the folder changes under a living process: its answer stands
    assert lib.connectors() == (True, by_stamp(LO('both')))
finally:
    siteconf.site, lib.read_json = real_site, real_read
write(r / 'config.json', dict(frames=9))

# a restart: the same decision leaves the file; another one replaces it whole
r = RUNS['n0']
st = os.stat(r / FILE)
again = start(r)
assert len(again) == 1 and (os.stat(r / FILE).st_ino, os.stat(r / FILE).st_mtime_ns) == (st.st_ino, st.st_mtime_ns), 'a restart that decides the same rewrote connectors.json'
write(r / 'config.json', dict(lib.read_json(r / 'config.json'), no_connectors=False))
(r / 'release.sha256').unlink()
pin(r)
assert start(r) == ['the connector switch (`no_connectors`) is off: ' + W_CFG % 'false'] and lib.read_json(r / FILE) == dict(on=False, why=W_CFG % 'false')
assert os.stat(r / FILE).st_ino != st.st_ino and not [p.name for p in r.iterdir() if p.name.startswith('.' + FILE)], 'the file was not replaced by a rename'
d = lib.new_session('late_c', 'Say which switch you got.', 'probe late', pool=None, warm=False)
lib.submit('late_c', d, kind='claude', ngpu=0, minutes=MIN)
kept_t, new_t = lib.read_json(r / 'tasks' / 'n0_c.json'), lib.read_json(r / 'tasks' / 'late_c.json')
assert kept_t.get('no_connectors') is True and 'no_connectors' not in new_t, 'a task handed out keeps what it had; a new one gets the new decision'
lib.submit('n0_c', Path(kept_t['dir']), kind='claude', ngpu=0, minutes=MIN)      # replay: the question is the one it was
assert lib.read_json(r / 'tasks' / 'n0_c.json') == kept_t

# the words everywhere are the function's: another function, other words in the line, the file and the answer
real_c = siteconf.connectors
siteconf.connectors = lambda cfg, made, site=None: (True, 'PLANT WORDS')
try:
    r = mk('words', dict(frames=9), None)
    assert start(r) == ['the connector switch (`no_connectors`) is on: PLANT WORDS'] and lib.read_json(r / FILE) == dict(on=True, why='PLANT WORDS') and lib.connectors() == (True, 'PLANT WORDS')
    assert tasks('words')['words_c'].get('no_connectors') is True
finally:
    siteconf.connectors = real_c
src_lib = (c2vtree.find('lib.py', tree)).read_text()
assert src_lib.count('siteconf.connectors(') == 1 and '    say_mode()' in src_lib and src_lib.index('    say_connectors()') > src_lib.index('    say_mode()  '), 'lib asks the one function once, and says it at the end of init'
# plants: the decision out of lib.submit (no task gets the field); the saying out of lib.init (no line, no file)
real_conn, real_say = lib.connectors, lib.say_connectors
lib.connectors = lambda *a, **kw: (False, None) if sys._getframe(1).f_code.co_name == 'submit' else real_conn(*a, **kw)
try:
    n_plants = planted(lambda: held('p_submit', dict(frames=9), LO('both'), True, by_stamp(LO('both')), KINDS['both']), 'lib.submit without the decision', '`no_connectors` is')
finally:
    lib.connectors = real_conn
lib.say_connectors = lambda: None
try:
    n_plants += planted(lambda: held('p_say', dict(frames=9), LO('both'), True, by_stamp(LO('both')), KINDS['both']), 'lib.init without say_connectors', "'p_say', []")
finally:
    lib.say_connectors = real_say
kept_at = n_plants
lib.connectors = lambda *a, **kw: (False, None) if sys._getframe(1).f_code.co_name == 'stamp_checks' else real_conn(*a, **kw)
try:                                                  # lib.init without its deciding line: a run without a stamp is taken as off; a run with a stamp decides late, by a read of its own
    n_plants += planted(lambda: held('p_init', dict(frames=9, no_connectors=True), None, True, W_CFG % 'true', KINDS['both']), 'the start without its deciding line, a run without a stamp', "'p_init', (False, None)")
    n_plants += planted(lambda: held('p_init_s', dict(frames=9), LO('both'), True, by_stamp(LO('both')), KINDS['both']), 'the start without its deciding line, a run with a stamp',
                        'the start of p_init_s asked the one function 1 time(s), its config.json opened [2] time(s) by then')
finally:
    lib.connectors = real_conn
real_verify = lib.release.verify


def forgets(run, *a, **kw):
    out = real_verify(run, *a, **kw)
    lib.release.READ[:] = None, None
    return out


lib.release.verify = forgets
try:
    n_plants += planted(lambda: held('p_read', dict(frames=9, no_connectors=True), None, True, W_CFG % 'true', KINDS['both']), 'a check of the install that does not keep the config it read',
                        'the start of p_read asked the one function 1 time(s), its config.json opened [2] time(s) by then')
finally:
    lib.release.verify = real_verify


def looks():
    try:
        __import__('_io').open(str(lib.C.RUN / FILE)).close()
    except OSError:
        pass
    return real_say()


lib.say_connectors = looks
try:
    n_plants += planted(lambda: held('p_look', dict(frames=9), None, False, None, KINDS['both']), 'a start that opens the connectors.json of a run whose switch nothing chose, past the names the test replaces',
                        'the start of p_look, a run whose switch nothing chose, opened a connectors.json')
finally:
    lib.say_connectors = real_say
print('COUNTED by the audit hook, in every start of the rows above: the run\'s config.json is opened once, by the check of the install (twice in a run of one model tool, whose start '
      'asks its config at its end), and the one function is asked once, when that file had been opened once; a run whose switch nothing chose opens no connectors.json. Plants seen at '
      'these rows: %d (the start without its deciding line, with and without a stamp; a check of the install that does not keep the config it read; a start that opens the file)' % (n_plants - kept_at))
print('KEPT the start decides from the config the check of the install has just read (no config.json read for it, no site file asked) and keeps the answer; a restart '
      'that decides the same leaves connectors.json (same inode and time), another decision replaces it by a rename; a task handed out keeps its field and its question. '
      'The line, the file and lib.connectors() carry the words of siteconf.connectors and no others (another function in its place: its words everywhere). Plants seen: %d' % n_plants)

# a film hands its state to each scene it makes (lib.hand_stamp, where it hands the stamp and the mode)
FILM = [('fd', dict(frames=9), None, None, None), ('fl', dict(frames=9), LO('both'), True, by_stamp(LO('both'))), ('fc', dict(frames=9, models='claude'), SL('claude'), True, by_stamp(SL('claude'))),
        ('ff', dict(frames=9, no_connectors=False), LO('both'), False, W_CFG % 'false'), ('ft', dict(frames=9, no_connectors=True), None, True, W_CFG % 'true')]
for tag, cfg, made, on, why in FILM:
    film = mk(tag, cfg, made)
    start(film)
    scene_cfg = dict(frames=9, scene='x')
    scene = root / (tag + '_scene')
    scene.mkdir()
    before = len(SEEN)
    lib.hand_stamp(scene, scene_cfg)
    want = dict(frames=9, scene='x', **({} if not made or made['models'] == 'both' else dict(models=made['models'])), **(dict(backend=made['backend']) if made and made['backend'] != 'slurm' else {}),
                **({} if why is None else dict(no_connectors=on)))      # (the witness of the backend: tests/more/port_pm1_witness.py)
    assert scene_cfg == want and list(scene_cfg) == list(want), (tag, scene_cfg, want)
    assert (scene / 'stamp.json').exists() == bool(made) and len(SEEN) == before, tag
    for sub in ('q/done', 'q/run', 'q/todo', 's', 'lease', 'tasks', 'stage'):
        (scene / sub).mkdir(parents=True)
    write(scene / 'config.json', scene_cfg)
    if made and made['backend'] == 'local':
        write(scene / 'machine.json', FACTS)
    pin(scene)
    said = start(scene)
    if why is None:
        assert said == [] and not exists(scene / FILE) and lib.connectors() == (False, None), tag
    else:                                             # the scene's own file: the film wrote the state into the scene's config, and the scene says so
        its = W_CFG % json.dumps(on)
        assert said == ['the connector switch (`no_connectors`) is %s: %s' % ('on' if on else 'off', its)] and lib.read_json(scene / FILE) == dict(on=on, why=its), (tag, said)
# a scene_cfg that names the OTHER value than its film's state: the film's state is written over it (one film, one state, as it hands `models`). Nothing is lost
# in silence: the film's start line says whose word its state is (its config, or its stamp), and the scene's start line says that its config names the value
OVER = [('ol', dict(frames=9), LO('both'), False, True, by_stamp(LO('both'))), ('oc', dict(frames=9, models='codex'), SL('codex'), False, True, by_stamp(SL('codex'))),
        ('of', dict(frames=9, no_connectors=False), LO('both'), True, False, W_CFG % 'false'), ('ot', dict(frames=9, no_connectors=True), None, False, True, W_CFG % 'true')]
for tag, cfg, made, theirs, on, why in OVER:
    film = mk(tag, cfg, made)
    assert start(film) == ['the connector switch (`no_connectors`) is %s: %s' % ('on' if on else 'off', why)], tag
    scene_cfg = dict(frames=9, scene='x', no_connectors=theirs)
    scene = root / (tag + '_scene')
    scene.mkdir()
    lib.hand_stamp(scene, scene_cfg)
    assert scene_cfg == dict(dict(frames=9, scene='x', no_connectors=on), **({} if not made or made['models'] == 'both' else dict(models=made['models'])),
                             **(dict(backend=made['backend']) if made and made['backend'] != 'slurm' else {})), (tag, scene_cfg)
    for sub in ('q/done', 'q/run', 'q/todo', 's', 'lease', 'tasks', 'stage'):
        (scene / sub).mkdir(parents=True)
    write(scene / 'config.json', scene_cfg)
    if made and made['backend'] == 'local':
        write(scene / 'machine.json', FACTS)
    pin(scene)
    its = W_CFG % json.dumps(on)
    assert start(scene) == ['the connector switch (`no_connectors`) is %s: %s' % ('on' if on else 'off', its)] and lib.read_json(scene / FILE) == dict(on=on, why=its), tag
# what the start decided stands when the film's driver hands its OWN config in (drivers/film.py: lib.hand_stamp(run, cfg, CFG)) and that config says the other than
# the start decided: the scene gets the start's state, lib.connectors() and connectors.json say what they said, the config handed in is not changed. A ROW BY
# BEHAVIOUR (a plant of the independent review, w5: lib.hand_stamp without the words `or str(C.RUN) in _SWITCH` was seen only by a row that reads the program's text)
import inspect  # noqa: E402
HAND_SRC, W5 = inspect.getsource(lib.hand_stamp), ' or str(C.RUN) in _SWITCH'
assert HAND_SRC.count(W5) == 1 and HAND_SRC.startswith('def hand_stamp(scene_run, scene_cfg=None, own_cfg=None):')


def hand_w5():
    """(plant) lib.hand_stamp with the words taken out, in lib's own namespace: a config handed in decides the switch anew."""
    ns = {}
    exec(compile(HAND_SRC.replace(W5, ''), str(c2vtree.find('lib.py', tree)), 'exec'), vars(lib), ns)
    return ns['hand_stamp']


STANDS = [('sf', dict(frames=9, no_connectors=False), LO('both'), dict(frames=9, no_connectors=True), False, W_CFG % 'false'),
          ('st', dict(frames=9, no_connectors=True), None, dict(frames=9, no_connectors=False), True, W_CFG % 'true'),
          ('sc', dict(frames=9, models='codex'), SL('codex'), dict(frames=9, models='codex', no_connectors=False), True, by_stamp(SL('codex'))),
          ('sn', dict(frames=9), None, dict(frames=9, no_connectors=True), False, None)]


def fact_of(r):
    """This test's own read of a run's connectors.json (None: there is none): not one of the calls it counts."""
    MINE[0] += 1
    try:
        return (r / FILE).read_bytes() if os.path.lexists(r / FILE) else None
    finally:
        MINE[0] -= 1


def stands_row(tag, cfg, made, handed, on, why, hand=None):
    film = mk(tag, cfg, made)
    assert start(film) == ([] if why is None else ['the connector switch (`no_connectors`) is %s: %s' % ('on' if on else 'off', why)]), tag
    fact = fact_of(film)
    assert (fact is None) == (why is None), tag
    scene_cfg, own, scene = dict(frames=9, scene='x'), json.loads(json.dumps(handed)), root / (tag + '_scene')
    scene.mkdir()
    (hand or lib.hand_stamp)(scene, scene_cfg, own)
    want = dict(frames=9, scene='x', **({} if not made or made['models'] == 'both' else dict(models=made['models'])), **(dict(backend=made['backend']) if made and made['backend'] != 'slurm' else {}),
                **({} if why is None else dict(no_connectors=on)))      # (the witness of the backend: tests/more/port_pm1_witness.py)
    assert scene_cfg == want and lib.connectors() == (on, why), \
        'the film\'s own config handed in says the other than the start decided, and the start\'s decision does not stand (%s): the scene\'s config is %s, lib.connectors() says %s' \
        % (tag, scene_cfg, lib.connectors())
    assert own == handed and fact_of(film) == fact, 'the config handed in is changed, or connectors.json is not what the start wrote (%s)' % tag


n_stands = 0
for tag, cfg, made, handed, on, why in STANDS:
    stands_row(tag, cfg, made, handed, on, why)
    n_stands += planted(lambda: stands_row(tag + '_w5', cfg, made, handed, on, why, hand=hand_w5()), 'lib.hand_stamp without the words `or str(C.RUN) in _SWITCH` (%s)' % tag,
                        'the start\'s decision does not stand')
# the same in a process of its own (the independent review's W1): a process that starts through lib.init and then hands a scene its stamp with another config in hand.
# It says what lib._SWITCH holds and the bytes of connectors.json, before the hand and after, what the scene's config got, and what lib.connectors() answers
STANDS_P = r"""
import inspect, json, os, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import c2vtree
import lib
run, scene, own, plant = Path(sys.argv[2]), Path(sys.argv[3]), json.loads(sys.argv[4]), sys.argv[5]
lib._beat = lambda: None                              # no heartbeat thread in a test
said = []
lib.log = lambda *a: said.append(' '.join(str(x) for x in a))
hand, W5 = lib.hand_stamp, ' or str(C.RUN) in _SWITCH'
if plant == 'w5':                                     # (plant) lib.hand_stamp with the words taken out, in lib's own namespace
    src, ns = inspect.getsource(lib.hand_stamp), {}
    assert src.count(W5) == 1
    exec(compile(src.replace(W5, ''), 'lib.py', 'exec'), vars(lib), ns)
    hand = ns['hand_stamp']
else:
    assert plant == '', plant
lib.init(run)
state = lambda: dict(switch=[list(v) for v in lib._SWITCH.values()], runs=sorted(lib._SWITCH), fact=(run / 'connectors.json').read_text() if os.path.lexists(run / 'connectors.json') else None)
before, scene_cfg = state(), dict(frames=9, scene='x')
hand(scene, scene_cfg, own)
print(json.dumps(dict(before=before, after=state(), scene=scene_cfg, own=own, asks=list(lib.connectors()), said=[ln for ln in said if 'onnector' in ln])))
"""


def stands_proc(tag, cfg, made, handed, on, why, plant=''):
    film, scene = mk(tag, cfg, made), root / (tag + '_scene')
    scene.mkdir()
    p = subprocess.run([py, '-B', '-c', STANDS_P, str(tree), str(film), str(scene), json.dumps(handed), plant], capture_output=True, text=True)
    assert p.returncode == 0, (tag, p.stderr[-2000:])
    got = json.loads(p.stdout.splitlines()[-1])
    line = [] if why is None else ['the connector switch (`no_connectors`) is %s: %s' % ('on' if on else 'off', why)]
    assert got['said'] == line and got['before']['switch'] == [[on, why]] and got['before']['runs'] == [str(film)] and (got['before']['fact'] is None) == (why is None), \
        'the start of the process (%s): %s' % (tag, (got['said'], got['before']))
    want = dict(frames=9, scene='x', **({} if not made or made['models'] == 'both' else dict(models=made['models'])), **(dict(backend=made['backend']) if made and made['backend'] != 'slurm' else {}),
                **({} if why is None else dict(no_connectors=on)))      # (the witness of the backend: tests/more/port_pm1_witness.py)
    assert got['scene'] == want and got['after'] == got['before'] and got['asks'] == [on, why] and got['own'] == handed, \
        'a process that started through lib.init hands a scene its stamp with another config in hand, and what its start decided does not stand (%s): the scene\'s config is %s, ' \
        'lib._SWITCH holds %s after the hand and held %s before it, lib.connectors() says %s, connectors.json is %s the start wrote' \
        % (tag, got['scene'], got['after']['switch'], got['before']['switch'], got['asks'], 'what' if got['after']['fact'] == got['before']['fact'] else 'NOT what')


n_stands_p = 0
for tag, cfg, made, handed, on, why in STANDS:
    stands_proc(tag + '_p', cfg, made, handed, on, why)
    n_stands_p += planted(lambda: stands_proc(tag + '_pw5', cfg, made, handed, on, why, plant='w5'), 'a process of its own with lib.hand_stamp without the words `or str(C.RUN) in _SWITCH` (%s)' % tag,
                          'what its start decided does not stand')
film = mk('on', dict(frames=9), None)                 # a film whose switch nothing chose writes nothing: what a scene_cfg names stays the scene's own word
assert start(film) == []
for i, theirs in enumerate((True, False)):
    scene_cfg = dict(frames=9, scene='x', no_connectors=theirs)
    (root / ('on_scene%d' % i)).mkdir()
    lib.hand_stamp(root / ('on_scene%d' % i), scene_cfg)
    assert scene_cfg == dict(frames=9, scene='x', no_connectors=theirs), scene_cfg
# A film WITHOUT a stamp, started by lib.init, makes a scene: lib.hand_stamp opens nothing (the audit hook), names no connectors.json and makes nothing at the scene's place;
# also when it is handed no scene config at all, under a film whose key is a value written by hand, and under a film whose key is null. (A film WITH a stamp writes
# the scene's stamp.json there: the rows above, and the two at the end of this part.)
n_small = [0]


def hand_row(tag, scene_cfg, want):
    assert not exists(RUNS[tag] / 'stamp.json'), tag
    start(RUNS[tag])
    n_small[0] += 1
    scene = root / ('scene_of_%s_%d' % (tag, n_small[0]))
    got = None if scene_cfg is None else dict(scene_cfg)
    at, seen = len(AUDIT), len(SEEN)
    lib.hand_stamp(scene, got)
    assert got == want and (got is None or list(got) == list(want)), 'the film %s hands %r to a scene whose config was %r' % (tag, got, scene_cfg)
    assert AUDIT[at:] == [] and SEEN[seen:] == [] and not exists(scene), 'lib.hand_stamp of the film %s, which has no stamp, opened %s, named %s, or made the scene\'s folder' % (tag, AUDIT[at:], SEEN[seen:])
    return 1


SMALL = [('d_plain', None, None), ('e_true', None, None), ('d_null', {}, {}), ('d_null', dict(frames=9, no_connectors=True), dict(frames=9, no_connectors=True)),
         ('h0', dict(frames=9), dict(frames=9, no_connectors=True)), ('h0', None, None), ('e_true', dict(frames=9), dict(frames=9, no_connectors=True))]
assert sum(hand_row(*row) for row in SMALL) == len(SMALL) and lib.read_json(RUNS['h0'] / 'config.json')['no_connectors'] == HAND[0] and lib.read_json(RUNS['d_null'] / 'config.json')['no_connectors'] is None
real_hand = lib.hand_stamp
lib.connectors = lambda *a, **kw: (False, None) if sys._getframe(1).f_code.co_name == 'hand_stamp' else real_conn(*a, **kw)
try:
    small_plants = planted(lambda: hand_row('h0', dict(frames=9), dict(frames=9, no_connectors=True)), 'a film that does not hand its switch on (its key a value written by hand)', 'the film h0 hands')
    lib.connectors = lambda *a, **kw: (True, 'PLANT') if sys._getframe(1).f_code.co_name == 'hand_stamp' else real_conn(*a, **kw)
    small_plants += planted(lambda: hand_row('d_null', {}, {}), 'a film whose key is null hands a state on', 'the film d_null hands')
finally:
    lib.connectors = real_conn
lib.hand_stamp = lambda *a, **kw: (__import__('_io').open(os.devnull, 'rb').close(), real_hand(*a, **kw))[1]
try:
    small_plants += planted(lambda: hand_row('d_plain', None, None), 'a lib.hand_stamp that opens a file past the names the test replaces', 'lib.hand_stamp of the film d_plain, which has no stamp, opened')
finally:
    lib.hand_stamp = real_hand
for tag in ('fl', 'fc'):                              # a film WITH a stamp and no scene config in hand: the scene gets the film's stamp and nothing else, and nothing fails
    start(RUNS[tag])
    scene = root / (tag + '_scene_none')
    scene.mkdir()
    lib.hand_stamp(scene, None)
    assert sorted(p.name for p in scene.iterdir()) == ['stamp.json'] and lib.read_json(scene / 'stamp.json') == lib.read_json(RUNS[tag] / 'stamp.json'), \
        'the film %s, which has a stamp, handed no scene config: the scene\'s place holds %s' % (tag, sorted(p.name for p in scene.iterdir()))
n_plants += fn_plants + small_plants
assert start(film) == []                              # (the film of the rows above is this process's run again)
print('SMALL lib.hand_stamp under a film without a stamp, %d rows: no scene config in hand (a film whose switch nothing chose, one whose key says true, one whose key is a value written by '
      'hand): nothing is written and nothing fails; a film whose key is null writes nothing, also into a scene config that names the key from another hand; a film whose key is %s '
      'writes true. In each nothing is opened (audit hook), no connectors.json is named, nothing is made at the scene\'s place. A film with a stamp and no scene config in hand (2 '
      'rows) leaves the scene its stamp.json and nothing else. Plants seen: %d' % (len(SMALL), json.dumps(HAND[0]), small_plants))
# a continued scene does not take the switch of the run that made the old scene: the run that continues it decides its own
import adopt  # noqa: E402
for i, v in enumerate((True, False, None)):
    old_scene = root / ('old%d' % i)
    old_scene.mkdir()
    write(old_scene / 'config.json', dict(frames=9, fps=24, no_connectors=v))
    taken, dropped = adopt.config_for(old_scene)
    assert 'no_connectors' not in taken and 'no_connectors' in dropped and taken.get('frames') == 9, (taken, dropped)
write(old_scene / 'config.json', dict(frames=9, fps=24))
assert 'no_connectors' not in adopt.config_for(old_scene)[1], 'a scene without the key: nothing is said of it'
# The same by the COMMAND a person runs (drivers/adopt.py --config DELIVERED [JSON]: the config that is handed to mkrun.py), in a process of its own. The key of the
# run that made the scene is not taken over, whatever it says, and is named on stderr among what stayed behind; the new run's own JSON stands; and the run that
# continues the scene decides its own, as any run made now on the site it is made on
ADOPT_PY = str(c2vtree.find('adopt.py', tree))
PLANT_ADOPT = ('import sys\nsys.argv = sys.argv[1:]\nsrc = open(sys.argv[0]).read()\nold = "CREW += (\'no_connectors\',)"\nassert src.count(old) == 1\n'
               'exec(compile(src.replace(old, "pass"), sys.argv[0], "exec"), {"__file__": sys.argv[0], "__name__": "__main__"})\n')
BEHIND = 'not taken over from the delivered config: '
NOKEY = 'absent'


def continued(tag, old_cfg, own=None, plant=False):
    """What drivers/adopt.py prints for a run that continues a delivered scene whose config is old_cfg (own: the JSON of the new run, laid on top):
    (the config, the keys it names as not taken over)."""
    old = root / ('delivered_' + tag)
    old.mkdir()
    write(old / 'config.json', old_cfg)
    p = subprocess.run([py, '-B'] + (['-c', PLANT_ADOPT] if plant else []) + [ADOPT_PY, '--config', str(old)] + ([] if own is None else [json.dumps(own)]),
                       capture_output=True, text=True, env=SITES['plain'], timeout=120)
    assert p.returncode == 0, (tag, p.stderr[-1500:])
    behind = [ln[len(BEHIND):].split(', ') for ln in p.stderr.splitlines() if ln.startswith(BEHIND)]
    assert len(behind) <= 1, p.stderr[-600:]
    got = json.loads(p.stdout.strip().splitlines()[-1])
    assert got.get('adopt') == str(old.resolve()) and got.get('frames') == 9, 'the config of a run that continues the scene %s: %s' % (tag, got)
    return got, behind[0] if behind else []


# (the delivered scene's config; the new run's own JSON; `no_connectors` in the config of the run that continues it; whether the key is named as not taken over)
CONTINUED = [('c_true', dict(frames=9, no_connectors=True), None, NOKEY, True), ('c_false', dict(frames=9, no_connectors=False), None, NOKEY, True),
             ('c_null', dict(frames=9, no_connectors=None), None, NOKEY, True), ('c_none', dict(frames=9), None, NOKEY, False),
             ('c_own_t', dict(frames=9, no_connectors=False), T, True, True), ('c_own_f', dict(frames=9, no_connectors=True), F, False, True),
             ('c_own', dict(frames=9), T, True, False)]
# a run made now from such a config, on each site: (what mkrun.py writes, on, why). NOKEY: as a config that names nothing (the rows of NEW above: on a site of the
# backend local, and on a site of one model tool, such a run is on by its stamp)
ADOPT_SITES = ('plain', 'on', 'off', 'local', 'codex')
MADE_NOW = {NOKEY: dict(plain=(None, False, None), on=(True, True, W_SITE % 'true'), off=(False, False, W_SITE % 'false'), local=(None, True, by_stamp(LO('both'))),
                        codex=(None, True, by_stamp(SL('codex')))),
            True: dict.fromkeys(ADOPT_SITES, (None, True, W_CFG % 'true')), False: dict.fromkeys(ADOPT_SITES, (None, False, W_CFG % 'false'))}


def continued_row(tag, old_cfg, own, key, left, plant=False):
    """One delivered scene: what the run that continues it has under the key, what is named as left behind, and how a run made from that config is decided on each site."""
    got, behind = continued(tag, old_cfg, own, plant)
    has = got.get('no_connectors', NOKEY)
    assert has == key and type(has) is type(key), 'the run that continues the scene %s (its config: %s; the new run\'s own: %s) has `no_connectors` %r in its config, not %r' \
        % (tag, json.dumps(old_cfg), json.dumps(own), has, key)
    assert behind == (['no_connectors'] if left else []), 'the scene %s (its config: %s): named as not taken over: %s' % (tag, json.dumps(old_cfg), behind)
    assert sorted(MADE_NOW[key]) == sorted(ADOPT_SITES)
    for site, want in sorted(MADE_NOW[key].items()):
        made = new(site, got)
        assert made == [want], 'the run that continues the scene %s, made now on the site %s, is decided %s, not %s' % (tag, site, made, want)
    return 1


assert sum(continued_row(*row) for row in CONTINUED) == len(CONTINUED)
adopt_plants = planted(lambda: continued_row('p_adopt', dict(frames=9, no_connectors=True), None, NOKEY, True, plant=True),
                       'drivers/adopt.py without its line: the run that continues a scene takes the key of the run that made it over', 'has `no_connectors` True in its config')
n_plants += adopt_plants
print('ADOPT drivers/adopt.py --config, the command, %d delivered scenes: the key of the run that made the scene (true, false, null) is not in the config of the run that continues '
      'it and is named on stderr as not taken over; of a scene without the key nothing is said; the new run\'s own JSON stands. A run made now from that config on the sites %s '
      'is decided as any run made there (siteconf.connectors_new: off and unsaid on plain, the site\'s value on on and off, on by the stamp on local and codex). Plant seen: %d'
      % (len(CONTINUED), ', '.join(ADOPT_SITES), adopt_plants))
print('FILM a film whose switch a key or its stamp chose writes its state into the config of each scene it makes (on by the stamp, on or off by the key; with slurm '
      'and both too), and the scene says it at its own start and writes its own connectors.json; a film whose switch nothing chose writes nothing into the scene\'s '
      'config and looks for nothing. A scene_cfg that names the other value than its film\'s state (%d films: on by the stamp, on and off by the key) gets the '
      'film\'s state written over it: the film\'s start line says whose word that state is, and the scene\'s start line says that its config names it; under a film '
      'whose switch nothing chose, what a scene_cfg names stays. What the start decided stands, BY BEHAVIOUR: %d films started (off by the key on local and both; on '
      'by the key; on by the stamp of codex; nothing chose), then the film\'s own config handed in as its driver hands it (lib.hand_stamp(scene, scene_cfg, own_cfg)) '
      'saying the other: the scene gets the start\'s state, lib.connectors() and connectors.json say what they said, the config handed in is not changed. Plants '
      'seen at that row: %d (lib.hand_stamp without the words `or str(C.RUN) in _SWITCH`, in each of the %d: the config handed in decides anew). The same films, '
      'each in A PROCESS OF ITS OWN that starts through lib.init and then hands a scene its stamp with the other config in hand: lib._SWITCH holds the one run and '
      'the start\'s answer before the hand and the same after it, connectors.json has the bytes the start wrote (none where nothing chose), the scene\'s config has '
      'the start\'s state, lib.connectors() answers as the start did; plants seen there: %d (the same words taken out, in each). A continued scene '
      'does not take `no_connectors` over from the scene it continues (adopt.CREW)' % (len(OVER), len(STANDS), n_stands, len(STANDS), n_stands_p))

# a variant takes the state of its scene (drivers/variant.py, where it writes the scene's stamp for the variant). The independent review's finding X3: a variant took its
# scene's stamp and not its key, so the variant of a scene of a new mode whose config says `no_connectors`: false said "on" at its start and wrote connectors.json
# so, beside a scene whose record says off
import types  # noqa: E402
import variant as V  # noqa: E402
SRC_V = c2vtree.find('variant.py', tree).read_text()
V_ASK = '            on, why = siteconf.connectors(src_conf, made)'
V_SET = "                conf = dict(conf, no_connectors=on)\n            write(tmp / 'config.json', conf)"
assert SRC_V.count(V_ASK) == 1 and SRC_V.count(V_SET) == 1 and SRC_V.count('siteconf.connectors(') == 1 and SRC_V.count('connectors.json') <= 1, \
    'drivers/variant.py asks the one function once, with the config and the stamp of the scene it holds, before it writes the variant\'s config'
V.resolve = lambda run, name, ask: dict(shots=[])     # what a variant renders is not this test's matter
V_OLD = types.ModuleType('variant_without_the_line')  # (plant) drivers/variant.py with the line out: the tree of before, a variant that takes the stamp and not the state
V_OLD.__file__ = V.__file__
exec(compile(SRC_V.replace(V_ASK, '            on, why = False, None' + ' ' * 20 + '#'), V.__file__, 'exec'), V_OLD.__dict__)
V_OLD.resolve = V.resolve
VARIANTS = [('va', dict(frames=9, models='claude', no_connectors=False), SL('claude'), False, W_CFG % 'false'),      # X3's case: a new mode, and the key says off
            ('vb', dict(frames=9, models='codex'), SL('codex'), True, by_stamp(SL('codex'))), ('vc', dict(frames=9), LO('both'), True, by_stamp(LO('both'))),
            ('vd', dict(frames=9, no_connectors=False), LO('both'), False, W_CFG % 'false'), ('ve', dict(frames=9, no_connectors=True), None, True, W_CFG % 'true'),
            ('vf', dict(frames=9, no_connectors=False), None, False, W_CFG % 'false'), ('vg', dict(frames=9), None, False, None),
            ('vh', dict(frames=9, no_connectors=None), None, False, None)]


def variant_row(tag, cfg, made, on, why, mod=V):
    """A scene that has started, and a variant made from it (variant.create) that starts (lib.init, as host() starts it): the two records say the same."""
    scene = mk(tag, cfg, made)
    said_scene = start(scene)
    before = len(SEEN)
    v, plan, what = mod.create(scene, 'mesh', dict(beside=[], mode='view'))
    assert what == 'made' and len(SEEN) == before and not exists(v / FILE), 'making a variant names a connectors.json: %s' % tag
    conf = lib.read_json(v / 'config.json')
    if made and made['backend'] == 'local':
        write(v / 'machine.json', FACTS)
    said = start(v)
    state = 'on' if on else 'off'
    if why is None:
        assert said_scene == [] and not exists(scene / FILE), tag
        assert said == [] and not exists(v / FILE) and lib.connectors() == (False, None), 'the variant of a scene whose switch nothing chose says something of the switch (%s): %s' % (tag, said)
        assert (v / 'config.json').read_text() == json.dumps(dict(variant='mesh', src=str(scene)), indent=1), 'the config of a variant of a scene whose switch nothing chose is not what it was (%s)' % tag
        return
    its = W_CFG % json.dumps(on)
    assert said_scene == ['the connector switch (`no_connectors`) is %s: %s' % (state, why)] and lib.read_json(scene / FILE) == dict(on=on, why=why), (tag, said_scene)
    assert said == ['the connector switch (`no_connectors`) is %s: %s' % (state, its)] and exists(v / FILE) and lib.read_json(v / FILE) == dict(on=on, why=its), \
        'the record of a variant does not say what the record of its scene says (%s: the scene is %s): %s' % (tag, state, said)
    want = dict(dict(variant='mesh', src=str(scene)), **(dict(models=made['models']) if made and made['models'] != 'both' else {}),
                **(dict(backend=made['backend']) if made and made['backend'] != 'slurm' else {}), no_connectors=on)      # (the witness of the backend: tests/more/port_pm1_witness.py)
    assert conf == want and list(conf) == list(want), 'the config of the variant of the scene %s: %s' % (tag, conf)


for row in VARIANTS:
    variant_row(*row)
v_plants = planted(lambda: variant_row('pva', *VARIANTS[0][1:], mod=V_OLD), 'drivers/variant.py without the line, a scene of claude that says off', 'the scene is off): [\'the connector switch (`no_connectors`) is on: ')
v_plants += planted(lambda: variant_row('pve', *VARIANTS[4][1:], mod=V_OLD), 'drivers/variant.py without the line, a scene of slurm and both that says on', 'the scene is on): []')
variant_row('pvg', *VARIANTS[6][1:], mod=V_OLD)       # (and for a scene whose switch nothing chose the tree of before and this one are the same)
# "no file call more", by a count: variant.create on a default scene (slurm, both, no key), in a process of its own, with drivers/variant.py as it is and with
# its three added lines taken out (the text of the tree before them). Every call is recorded three ways: wrappers of the os calls, Python's own audit events
# (which see an open however it is made), and, where strace runs in this test's box, the kernel's file calls between two marks
VTRACE = r"""
import builtins, io, json, os, sys
sys.path.insert(0, sys.argv[1])
import c2vtree
scene, which = sys.argv[2], sys.argv[3]
path = str(c2vtree.find('variant.py'))
src = open(path).read()
LINES = [ln for ln in src.split('\n') if ln.startswith(('            on, why = siteconf.connectors(src_conf, made)', '            if why is not None:', '                conf = dict(conf, no_connectors=on)'))]
assert len(LINES) == 3 and src.count('\n'.join(LINES) + '\n') == 1, LINES
if which == 'before':                               # drivers/variant.py without the three added lines
    src = src.replace('\n'.join(LINES) + '\n', '')
elif which == 'reads':                              # (plant) a variant.py that reads the scene's config once more for the switch
    old = 'siteconf.connectors(src_conf, made)'
    assert src.count(old) == 1
    src = src.replace(old, "siteconf.connectors(read(Path(run) / 'config.json', {}) or {}, made)")
elif which == 'site':                               # (plant, PX2's v6) a variant.py that hands the one function the site's `models.no_connectors` for a made run
    old = 'siteconf.connectors(src_conf, made)'
    assert src.count(old) == 1
    src = src.replace(old, 'siteconf.connectors(src_conf, made, siteconf.site().no_connectors)')
elif which in ('writes', 'named'):                  # (plants) a variant.py that writes one file more; one that writes a file under another name
    old = "            write(tmp / 'sched.json', dict(script='variant.py'))\n"
    assert src.count(old) == 1
    src = src.replace(old, old + "            write(tmp / 'more.json', {})\n" if which == 'writes' else old.replace("'sched.json'", "'sched.json2'"))
ns = {'__file__': path, '__name__': 'variant_under_test'}
exec(compile(src, path, 'exec'), ns)
ns['resolve'] = lambda run, name, ask: dict(shots=[])
seen, events, on = [], [], [False]
def first(a):
    return os.fsdecode(a[0]) if a and isinstance(a[0], (str, bytes, os.PathLike)) else None
def watch(mod, name):
    real = getattr(mod, name)
    def call(*a, **kw):
        if on[0]:
            seen.append([name, first(a)])
        return real(*a, **kw)
    setattr(mod, name, call)
for n in ('stat', 'lstat', 'access', 'open', 'listdir', 'scandir', 'mkdir', 'rename', 'replace', 'unlink', 'chmod', 'readlink'):
    watch(os, n)
watch(builtins, 'open')
watch(io, 'open')
def hook(name, args):
    if on[0] and (name == 'open' or name.split('.')[0] in ('os', 'tempfile', 'shutil', 'pathlib', 'glob')):
        events.append([name, first(args)])
sys.addaudithook(hook)
def mark(word):                                     # a call the kernel sees and that names nothing of the run: the window of a trace
    try:
        os.lstat('/c2v-variant-' + word)
    except OSError:
        pass
mark('begin')
on[0] = True
v, plan, what = ns['create'](scene, 'mesh', dict(beside=[], mode='view'))
on[0] = False
mark('end')
print(json.dumps(dict(what=what, v=str(v), pid=os.getpid(), config=open(os.path.join(str(v), 'config.json')).read(), seen=seen, events=events)))
"""
import shutil  # noqa: E402
STRACE = shutil.which('strace')


def vtrace(tag, which, strace=None):
    """variant.create on a new default scene in a process of its own: (the variant's config, the wrapped calls, the audit events, the kernel's file calls or None)."""
    scene = mk(tag, dict(frames=9), None)
    env = {k: v for k, v in SITES['plain'].items() if k not in (NAME, MARK)}
    cmd, log = [py, '-B', '-c', VTRACE, str(tree), str(scene), which], root / (tag + '.strace')
    if strace:
        cmd = [strace, '-f', '-qq', '-s', '4096', '-e', 'trace=file,getdents64', '-o', str(log)] + cmd
    q = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if strace and (q.returncode != 0 or not log.exists()):
        return None                                   # strace does not run here (no ptrace in this box): the caller says so
    assert q.returncode == 0, (tag, which, q.stderr[-2000:])
    got = json.loads(q.stdout.splitlines()[-1])
    # what differs between two processes by its nature: the scene's own name, the name tempfile.mkdtemp chose, and the process number in the name of a file
    # that is written beside its place and renamed (common/fileio.py)
    norm = lambda x: re.sub(r'(?<![0-9])%d(?![0-9])' % got['pid'], '@PID@', re.sub(r'\.mesh-[A-Za-z0-9_]+', '.mesh-@', str(x).replace(str(scene), '@SCENE@')))      # noqa: E731
    assert got['what'] == 'made' and got['v'] == str(scene / 'variants' / 'mesh'), (tag, got['what'], got['v'])
    kernel = None
    if strace:
        lines = log.read_text(errors='replace').split('\n')
        at = [i for i, ln in enumerate(lines) if '/c2v-variant-begin' in ln or '/c2v-variant-end' in ln]
        assert len(at) == 2, 'the two marks of the trace: %s' % at
        kernel = []
        for ln in lines[at[0] + 1:at[1]]:
            m = re.match(r'(?:\d+\s+)?(\w+)\((.*)', ln)
            if m:                                     # (a line that is no call: a signal, the end of a process)
                named = re.search(r'"((?:[^"\\]|\\.)*)"', m.group(2))
                kernel.append((m.group(1), norm(named.group(1)) if named else None))
    return norm(got['config']), [(n, norm(x)) for n, x in got['seen']], [(n, norm(x)) for n, x in got['events']], kernel


def first_other(a, b):
    """Where two lists of calls part: the place, and the call of each there."""
    at = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return 'at %d: %s and %s' % (at, a[at] if at < len(a) else 'nothing', b[at] if at < len(b) else 'nothing')


def vtrace_row(which='mine', tag='vt'):
    mine, before = vtrace(tag + '_mine', which), vtrace(tag + '_before', 'before')
    assert before[0] == json.dumps(dict(variant='mesh', src='@SCENE@'), indent=1) and mine[0] == before[0], 'the config of a variant of a default scene is not what it was: %s' % mine[0]
    assert mine[1] == before[1] and mine[2] == before[2] and len(before[1]) >= 2 and len(before[2]) >= 8, \
        'drivers/variant.py makes a file call more, or another one, than without its three lines, on a default scene: %d and %d wrapped calls (%s), %d and %d audit events (%s)' \
        % (len(mine[1]), len(before[1]), first_other(mine[1], before[1]), len(mine[2]), len(before[2]), first_other(mine[2], before[2]))
    return len(before[1]), len(before[2])


n_wrapped, n_events = vtrace_row()
v_plants += planted(lambda: vtrace_row('reads', 'vtp'), 'a variant.py that reads the scene\'s config once more for the switch', 'makes a file call more')
# the row takes three things out of the names it compares (the scene's name, the name tempfile.mkdtemp chose, the process number in a temporary name) and
# nothing else: a call that is added and a name that really differs are seen
v_plants += planted(lambda: vtrace_row('writes', 'vtw'), 'a variant.py that writes one file more', 'more.json')
v_plants += planted(lambda: vtrace_row('named', 'vtn'), 'a variant.py that writes a file under another name', 'sched.json2')
kernel = [vtrace('vk_mine', 'mine', STRACE), vtrace('vk_before', 'before', STRACE)] if STRACE else [None, None]
if kernel[0] is not None and kernel[1] is not None:
    assert kernel[0][3] == kernel[1][3] and len(kernel[1][3]) >= 8, 'the kernel sees a file call more, or another one, of drivers/variant.py than without its three lines, on a default scene: %d and %d (%s)' \
        % (len(kernel[0][3]), len(kernel[1][3]), first_other(kernel[0][3], kernel[1][3]))
    k_reads, k_writes, k_named = vtrace('vk_reads', 'reads', STRACE), vtrace('vk_writes', 'writes', STRACE), vtrace('vk_named', 'named', STRACE)
    assert k_reads is not None and len(k_reads[3]) > len(kernel[1][3]), 'the plant (one read more) is not seen by the trace: %d and %d' % (len(k_reads[3]), len(kernel[1][3]))
    assert k_writes is not None and len(k_writes[3]) > len(kernel[1][3]) and any(x and 'more.json' in x for _, x in k_writes[3]), 'the plant (one write more) is not seen by the trace'
    assert k_named is not None and len(k_named[3]) == len(kernel[1][3]) and k_named[3] != kernel[1][3] and any(x and 'sched.json2' in x for _, x in k_named[3]), \
        'the plant (a write to another name) is not seen by the trace: %d and %d' % (len(k_named[3]), len(kernel[1][3]))
    v_plants += 3
    by_kernel = 'and by strace (file calls and getdents64 between two marks, -f): %d calls of the kernel, equal call for call and name for name; the plant there: %d calls' % (len(kernel[1][3]), len(k_reads[3]))
else:
    by_kernel = 'strace %s: NO count of the kernel\'s calls is made by this row here' % ('does not run in this test\'s box' if STRACE else 'is not in this test\'s box')
# A plant of the independent review, v6: a variant.py that hands the one function the SITE's `models.no_connectors` for a made run. No row above saw it by a run: their site
# names no key. So: a made scene whose config names no key (it was made while its site named none), and a variant made from it in a process of its own on a site
# whose file NAMES the key now. The variant takes the state of its scene and nothing of the site: a change of the site file does not reach a run that is made
# (tag, the scene's config, its stamp, the site in force when the variant is made, the scene's state: None where nothing chose it)
VSITES = [('vs_a', dict(frames=9), None, 'on', None), ('vs_b', dict(frames=9), None, 'off', None), ('vs_c', dict(frames=9, models='codex'), SL('codex'), 'codex_off', True),
          ('vs_d', dict(frames=9, models='claude'), SL('claude'), 'claude_off', True), ('vs_e', dict(frames=9), LO('both'), 'local_off', True)]      # (vs_e: on every tree)


def vsite_row(tag, cfg, made, site, on, which='mine'):
    says = json.loads(PATHS[site].read_text())['models']['no_connectors']
    assert isinstance(says, bool), 'the site %s names the key' % site
    scene = mk(tag, cfg, made)
    assert 'no_connectors' not in lib.read_json(scene / 'config.json') and siteconf.connectors(lib.read_json(scene / 'config.json'), made or {})[0] == bool(on), tag
    q = subprocess.run([py, '-B', '-c', VTRACE, str(tree), str(scene), which], capture_output=True, text=True, env={k: v for k, v in SITES[site].items() if k not in (NAME, MARK)})
    assert q.returncode == 0, (tag, which, q.stderr[-2000:])
    got = json.loads(q.stdout.splitlines()[-1])
    assert got['what'] == 'made' and got['v'] == str(scene / 'variants' / 'mesh'), (tag, got['what'], got['v'])
    want = dict(dict(variant='mesh', src=str(scene)), **(dict(models=made['models']) if made and made['models'] != 'both' else {}),
                **(dict(backend=made['backend']) if made and made['backend'] != 'slurm' else {}), **({} if on is None else dict(no_connectors=on)))
    assert got['config'] == json.dumps(want, indent=1), 'the variant of the scene %s, made on a site whose file says `models.no_connectors`: %s, does not take the state of its scene (%s): %s' \
        % (tag, json.dumps(says), 'nothing chose it' if on is None else 'on' if on else 'off', got['config'])
    return says


vs_said = [vsite_row(*row) for row in VSITES]
assert True in vs_said and False in vs_said and [on for _, _, _, _, on in VSITES].count(True) >= 2, 'the rows: a site that says true, one that says false, scenes on by their stamp'
assert [(t, s) for t, _, _, s, _ in VSITES if s.startswith('local')] == [('vs_e', 'local_off')], 'the row of a variant made on a local site'
vs_plants = 0
for (tag, cfg, made, site, on), says in zip(VSITES, vs_said):
    vs_plants += planted(lambda: vsite_row(tag + 'p', cfg, made, site, on, which='site'), 'a variant.py that hands the one function the site\'s value, %s on the site %s' % (tag, site),
                         'the variant of the scene %sp, made on a site whose file says `models.no_connectors`: %s, does not take the state of its scene' % (tag, json.dumps(says)))
assert vs_plants == len(VSITES) == 5, vs_plants
print('VARIANT a variant takes the state of its scene: drivers/variant.py asks the one function once, with the config and the stamp of the scene it holds, and names '
      'no connectors.json. %d scenes, each started, a variant made from it and started as its host starts. A scene of a new mode whose config says false (claude; '
      'local and both): the variant\'s config names false, its start says off and its connectors.json says off, as its scene\'s. On by the stamp (codex; local and '
      'both), on or off by the key with slurm and both: the same state in both records. A scene whose switch nothing chose (no key, or null): the variant\'s config '
      'is byte for byte what it was, nothing is said, nothing is written or looked for. No file call more: variant.create on a default scene in a process of its '
      'own, against variant.py without the three lines: equal call for call by %d wrapped os calls and %d audit events of Python, %s. Plants seen: %d (variant.py '
      'with the line out: the variant of a claude scene that says off says on, by its stamp; the variant of a scene of slurm and both that says on says nothing; a '
      'variant.py that reads the scene\'s config once more, one that writes one file more, one that writes a file under another name: each seen%s). The count '
      'takes out of the names it compares the scene\'s own name, the name tempfile.mkdtemp chose and the process number in a temporary name, and nothing else. '
      'ON A SITE THAT NAMES THE KEY, by a run: %d made scenes whose config names no key, a variant made from each in a process of its own on a site whose file says '
      '`models.no_connectors` (%s). A scene of slurm and both, with the site saying true and with the site saying false: the variant\'s config is byte for byte '
      'what it was. A scene on by its stamp (codex, claude%s) on a site that says false: the variant\'s config names true. The variant takes the state of its '
      'scene and nothing of the site. Plants seen there: %d (a variant.py that hands the one function the site\'s value: every one of these rows fails)'
      % (len(VARIANTS), n_wrapped, n_events, by_kernel, v_plants, ', by Python\'s count and by the kernel\'s' if kernel[0] is not None and kernel[1] is not None else '',
         len(VSITES), ', '.join('%s: %s' % (s, json.dumps(v)) for (_, _, _, s, _), v in zip(VSITES, vs_said)), '; local and both', vs_plants))

# ---------------------------------------------------------------- 3a. a program that never starts through init
SRC_LIB, SRC_FILM = c2vtree.find('lib.py', tree).read_text(), c2vtree.find('film.py', tree).read_text()
NO_READ = '            if C.CFG is None and not own_stamp():'
OWN_CFG = '    on, why = connectors() if own_cfg is None or str(C.RUN) in _SWITCH else connectors(own_cfg)'
FILM_LINE = '            lib.hand_stamp(run, cfg, CFG)'
assert SRC_LIB.count(NO_READ) == 1 and SRC_LIB.count(OWN_CFG) == 1, 'common/lib.py: the two lines of the switch for a program that never starts through init'
assert SRC_FILM.count(FILM_LINE) == 1 and SRC_FILM.count('lib.hand_stamp(') == 1, 'drivers/film.py hands its own config in where it makes a scene, at its one call'
PROGRAMS = sorted(q for q in tree.rglob('*.py') if '__pycache__' not in q.parts and q.relative_to(tree).parts[0] != 'tests')
assert len(PROGRAMS) > 150


def funcs(t):
    """Every function of a parsed program by its name, methods and inner functions too: {name: [nodes]}."""
    out = {}
    for n in ast.walk(t):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out.setdefault(n.name, []).append(n)
    return out


def names_in(node):
    """Every name a piece of a program speaks: bare names, and the last part of dotted ones."""
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)}


def come_to(text, goals):
    """The functions of a program from which one of `goals` is reached inside that program. A function that only names another counts as calling it, so this
    is the larger set. What it cannot see: a call into another module."""
    said = {name: set().union(*(names_in(f) for f in nodes)) for name, nodes in funcs(ast.parse(text)).items()}
    reach = set(goals)
    while True:
        new = {name for name, sd in said.items() if sd & reach} - reach
        if not new:
            return reach
        reach |= new


def reached_from(text, first):
    """The functions of a program that the names in `first` reach inside that program (counted the same way)."""
    fs = funcs(ast.parse(text))
    seen, todo = set(), set(first) & set(fs)
    while todo:
        name = todo.pop()
        seen.add(name)
        for f in fs[name]:
            todo |= (names_in(f) & set(fs)) - seen
    return seen


def owner(n):
    """The name of the function a node stands in (None at the level of the program)."""
    while getattr(n, 'parent', None) is not None:
        n = n.parent
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return n.name
    return None


def with_parents(text):
    t = ast.parse(text)
    for n in ast.walk(t):
        for c in ast.iter_child_nodes(n):
            c.parent = n
    return t


def ways(text, doors):
    """Where a program names a function of lib that leads to the switch's question: [(the function it stands in, 'lib.X')]."""
    return sorted({(owner(n), 'lib.' + n.attr) for n in ast.walk(with_parents(text))
                   if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == 'lib' and n.attr in doors}, key=str)


def binds(text):
    """The statements of a program that set the run of its process by hand (an attribute RUN is assigned): [(the function, whether the same statement gives lib
    the config of the run: an attribute CFG)]. (tests/more/port_pm1_bound.py holds the list of these places against every form of such a statement.)"""
    out = []
    for n in ast.walk(with_parents(text)):
        if isinstance(n, ast.Assign):
            stored = [x.attr for tg in n.targets for x in ast.walk(tg) if isinstance(x, ast.Attribute) and isinstance(x.ctx, ast.Store)]
            if 'RUN' in stored:
                out.append((owner(n), 'CFG' in stored))
    return out


# who can come to the question at all. DOORS: the functions of lib from which lib.connectors is reached
DOORS = come_to(SRC_LIB, {'connectors'})
assert {'submit', 'hand_stamp', 'judge', '_ask', 'code_task', 'research', 'init'} <= DOORS and not DOORS & {'new_session', 'own_stamp', 'cfg', 'ballot', 'question', 'log'}, sorted(DOORS)
assert "        if kind == 'claude' and connectors()[0]:" in SRC_LIB and SRC_LIB.count('connectors()') - SRC_LIB.count('def connectors()') >= 3
# the one program that names lib.hand_stamp is the film driver, and it starts through lib.init
handers = sorted(str(q.relative_to(tree)) for q in PROGRAMS if q.name != 'lib.py' and ('lib.hand_stamp', ) == tuple(sorted({w for _, w in ways(q.read_text(), {'hand_stamp'})})))
assert handers == ['drivers/film.py'] and ('main', 'lib.init') in ways(SRC_FILM, DOORS), handers
# the programs that bind a run by hand: the list is held here; a new one, or one that no longer gives lib the config, fails this row
HANDS = {'checks/pilots.py': [(None, False)], 'checks/realcheck.py': [('main', False)], 'common/lib.py': [('init', False)], 'drivers/proofrun.py': [('_collect_task', False)],
         'drivers/second.py': [('snapshot', True)], 'redo.py': [('check_election', True)]}
# drivers/proofrun.py on the JOINED tree (the tree that holds this part together with the phases of the proof). Three functions there name
# lib.code_task as the default of their `task`; on a tree with this part alone it is `begin` only. What each hands out is a code task. The switch's question does not
# arise for a code task, in any process: lib.code_task queues kind `cmd`, and lib.submit asks the switch for kind `claude` only (by a run: the row START above,
# where the code task of every mode is kind `cmd` and carries no field). So no way of the three needs the switch.
#   begin        the proof at the end of a scene (the reference's).
#   phase_begin  a phase of the proof before the end (config `proof_at`). Its callers are the scheduler's stages and phase_again, with
#                the scheduler's own code_task: a process that started through lib.init and holds the config.
#   again        a test of the proof made again on a trial version. Its caller is the lane code of the scheduler
#                (lanework/reopen.py, rechecks): the same process.
# And none of the three is reached from what the command that binds by hand runs (`--collect`: _collect_task, then late_items): the row below.
WAYS = {'checks/pilots.py': [('asker', 'lib.judge'), ('close_begin', 'lib.code_task'), ('motion_begin', 'lib.code_task')],
        'checks/realcheck.py': [('_command', 'lib.code_task'), ('_seat', 'lib.judge')],
        'drivers/proofrun.py': [('again', 'lib.code_task'), ('begin', 'lib.code_task'), ('phase_begin', 'lib.code_task')], 'drivers/second.py': [], 'redo.py': []}
hands = {str(q.relative_to(tree)): binds(q.read_text()) for q in PROGRAMS}
hands = {rel: b for rel, b in hands.items() if b}
NEW_HAND = ('a program sets the run of its process by hand, or one of the known ones changed. Say here whether it gives lib the config of the run in the same statement; '
            'if it does not, show that it hands out no Claude task before lib holds that config (the switch takes such a run of slurm and both as off until then)')
assert hands == HANDS, '%s: %s' % (NEW_HAND, {k: v for k, v in hands.items() if HANDS.get(k) != v})


def ways_row(change=None):
    """The row: where each program that binds by hand names a way to the switch's question (change: {a program: another text of it}, for a plant)."""
    got_ways = {rel: ways((change or {}).get(rel) or (tree / rel).read_text(), DOORS) for rel in HANDS if rel != 'common/lib.py'}
    assert got_ways == WAYS, 'where a program that binds by hand names a way to the switch\'s question: %s' % {k: v for k, v in got_ways.items() if WAYS.get(k) != v}


ways_row()
# the rule sees a seventh program, one that stops giving lib the config, and a new way in a known one
seventh = 'import lib\n\n\ndef late(run):\n    lib.C.RUN = run\n    lib.own_stamp()\n    return lib.submit("x", run, kind="claude")\n'
assert binds(seventh) == [('late', False)] and ways(seventh, DOORS) == [('late', 'lib.submit')]
redo_src = (tree / 'redo.py').read_text()
assert binds(redo_src.replace('lib.C.RUN, lib.C.CFG = run, scene.CFG', 'lib.C.RUN = run')) == [('check_election', False)] and 'lib.C.RUN, lib.C.CFG = run, scene.CFG' in redo_src
with_more = ways((tree / 'drivers/proofrun.py').read_text() + '\n\ndef more(run):\n    return lib.judge("x", "p", [], "s.json", model="claude")\n', DOORS)
assert sorted(set(with_more) - set(WAYS['drivers/proofrun.py'])) == [('more', 'lib.judge')] and len(with_more) == len(WAYS['drivers/proofrun.py']) + 1, with_more
# the row itself refuses a way that the table does not hold: a fourth function of drivers/proofrun.py that hands out a task of its own (a third way beside the
# two the join brought), a way through another door of lib, and a known way that is gone
w_plants = planted(lambda: ways_row({'drivers/proofrun.py': (tree / 'drivers/proofrun.py').read_text() + '\n\ndef phase_more(run, task=None):\n    return (task or lib.code_task)("x", [], "true")\n'}),
                   'a fourth function of drivers/proofrun.py that names lib.code_task', "('phase_more', 'lib.code_task')")
w_plants += planted(lambda: ways_row({'drivers/proofrun.py': (tree / 'drivers/proofrun.py').read_text() + '\n\ndef more(run):\n    return lib.judge("x", "p", [], "s.json", model="claude")\n'}),
                    'a function of drivers/proofrun.py that asks a judge', "('more', 'lib.judge')")
w_plants += planted(lambda: ways_row({'redo.py': (tree / 'redo.py').read_text() + '\n\ndef more(run):\n    return lib.submit("x", run, kind="claude")\n'}), 'redo.py handing out a Claude task', "('more', 'lib.submit')")
w_plants += planted(lambda: ways_row({'drivers/proofrun.py': (tree / 'drivers/proofrun.py').read_text().replace('(task or lib.code_task)', '(task or code_task)')}),
                    'drivers/proofrun.py with its known ways gone', "'drivers/proofrun.py': []")
assert w_plants == 4, w_plants
# drivers/proofrun.py: the command that binds (_collect_task) does not reach the one function that hands out a task
src_pr = (tree / 'drivers/proofrun.py').read_text()
HANDS_OUT = {f for f, _ in WAYS['drivers/proofrun.py']}      # begin, phase_begin, again
assert HANDS_OUT == {'begin', 'phase_begin', 'again'} and 'begin' not in reached_from(src_pr, {'_collect_task'}) and '_note' in reached_from(src_pr, {'_collect_task'})
# the command that binds by hand is `--collect`: the one branch of main that calls _collect_task. Every function of the program that this branch names is
# held here, and none of them reaches one of the three that hand out a task (nor phase_again, which hands on to phase_begin)
main_pr = funcs(ast.parse(src_pr))['main']
assert len(main_pr) == 1
collects = [n for n in ast.walk(main_pr[0]) if isinstance(n, ast.If) and ast.unparse(n.test) == 'o.collect']
assert len(collects) == 1 and not collects[0].orelse
COLLECT_RUNS = sorted(set().union(*(names_in(st) for st in collects[0].body)) & set(funcs(ast.parse(src_pr))))


def collect_row(text, runs):
    """The row: what the branch `--collect` of drivers/proofrun.py runs reaches no function that hands out a task."""
    reach = reached_from(text, set(runs))
    assert not reach & (HANDS_OUT | {'phase_again'}), 'drivers/proofrun.py: the command that binds by hand (--collect) reaches a function that hands out a task: %s' % sorted(reach & (HANDS_OUT | {'phase_again'}))
    return len(reach)


assert COLLECT_RUNS == ['_collect_task', 'late_items'], 'drivers/proofrun.py: what the branch --collect of main runs: %s' % COLLECT_RUNS
n_collect = collect_row(src_pr, COLLECT_RUNS)
LATE = "        return _items(run, 'late', dict(state=note.get('state'), error=note.get('error')), cfg, station)\n"      # (the last line of late_items)
assert src_pr.count(LATE) == 1, 'drivers/proofrun.py: the line of late_items that the plant changes stands %d times' % src_pr.count(LATE)
c_plants = planted(lambda: collect_row(src_pr.replace(LATE, '        again(run, cfg, None, None)\n' + LATE), COLLECT_RUNS), 'a late_items that makes a test again', "['again']")
c_plants += planted(lambda: collect_row(src_pr + '\n\ndef _late_phase(run):\n    return phase_begin(run, "farm", None, {})\n', COLLECT_RUNS + ['_late_phase']),
                    'a collect path that starts a phase', "['phase_begin']")
c_plants += planted(lambda: collect_row(src_pr.replace(LATE, '        phase_again(run, "farm", None, cfg)\n' + LATE), COLLECT_RUNS), 'a late_items that makes a phase again', "['phase_again', 'phase_begin']")
assert c_plants == 3, c_plants
print('JOIN drivers/proofrun.py on the joined tree: three functions name lib.code_task as the default of their `task` (begin, phase_begin, again). Each hands out a '
      'code task, kind `cmd`, and the switch is asked for kind `claude` only (the row START). The branch --collect of main, the command that binds by hand, runs '
      '%s; from there %d functions of the program are reached, none of the three and not phase_again. Plants seen: %d at the table (a fourth function that names '
      'lib.code_task, one that asks a judge, redo.py handing out a Claude task, the known ways gone), %d at the branch (late_items making a test again, a path that '
      'starts a phase, late_items making a phase again)' % (', '.join(COLLECT_RUNS), n_collect, w_plants, c_plants))
# checks/pilots.py: its command reaches the asker through close_step only, and hands it a function that asks nobody; the two that hand out a code task, and the
# one that asks with its own default, are not reached
src_pi = (tree / 'checks/pilots.py').read_text()
t_pi = with_parents(src_pi)
main_pi = [n for n in t_pi.body if isinstance(n, ast.If) and ast.unparse(n.test) == "__name__ == '__main__'"]
assert len(main_pi) == 1
reach_pi = reached_from(src_pi, names_in(main_pi[0]))
assert not reach_pi & {'motion_begin', 'close_begin', 'card_shadow'} and {'finish', 'close_step', 'asker'} <= reach_pi, sorted(reach_pi)
said_pi = {name: set().union(*(names_in(f) for f in nodes)) for name, nodes in funcs(t_pi).items()}
assert sorted(name for name in reach_pi if 'asker' in said_pi[name] and name != 'asker') == ['close_step']
ask_calls = [ast.unparse(n) for n in ast.walk(funcs(t_pi)['close_step'][0]) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'asker']
assert ask_calls == ['asker(ask)'], ask_calls
fin_calls = [n for n in ast.walk(main_pi[0]) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'finish']
assert len(fin_calls) == 1 and [(k.arg, ast.unparse(k.value)) for k in fin_calls[0].keywords] == [('ask', 'nobody')], 'checks/pilots.py: its command hands finish the function that asks nobody'
step_calls = [n for n in ast.walk(funcs(t_pi)['finish'][0]) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'close_step']
assert len(step_calls) == 1 and any(k.arg is None and ast.unparse(k.value) == 'kw' for k in step_calls[0].keywords), 'checks/pilots.py: finish hands its keywords on to close_step'
import pilots  # noqa: E402
nobody = lambda *a, **kw: None      # noqa: E731
assert pilots.asker(nobody) is nobody and pilots.asker().func is lib.judge, 'pilots.asker: the caller\'s function if there is one, else lib.judge'
# checks/realcheck.py: its command reaches both functions that hand out a task, and makes the check with COLLECT=True, under which neither hands anything out.
# By a run of the two functions, both ways
import realcheck  # noqa: E402
src_rc = (tree / 'checks/realcheck.py').read_text()
assert {'_seat', '_command'} <= reached_from(src_rc, {'main'})
made_rc = [n for n in ast.walk(funcs(ast.parse(src_rc))['main'][0]) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'Real']
assert len(made_rc) == 1 and [ast.unparse(k.value) for k in made_rc[0].args[0].keywords if k.arg == 'COLLECT'] == ['True'], 'checks/realcheck.py: main makes the check with COLLECT=True'
r = mk('rc_seat', dict(frames=9, no_connectors=True))
start(r)


class Asked(Exception):
    pass


def asks(name):
    def f(*a, **kw):
        raise Asked(name)
    return f


real_judge, real_code = lib.judge, lib.code_task
lib.judge, lib.code_task = asks('judge'), asks('code_task')
try:
    seat = dict(name='zr_corner_s', pictures=[], prompt='made up', schema='made_schema.json', model='claude')
    for collect in (True, False, True):
        real = realcheck.Real(dict(CFG={}, RUN=r, REF=r / 'ref', NOTES=r / 'notes', ROLES=tree / 'roles', log=lambda *a: None, **(dict(COLLECT=True) if collect else {})))
        for what, call in (('judge', lambda: real._seat(seat)), ('code_task', lambda: real._command('zr_corner_m', [], 'true', 1, None))):
            try:
                out = call()
                handed = None
            except Asked as exc:
                handed = str(exc)
            assert handed == (None if collect else what), 'checks/realcheck.py, COLLECT %s: %s' % (collect, 'a task is handed out' if handed else 'the row does not see a task handed out')
            assert not collect or out in (('unasked', None), None) or (what == 'code_task' and isinstance(out, dict)), (what, out)
finally:
    lib.judge, lib.code_task = real_judge, real_code

# each of the five, by its own binding lines, in a process of its own; and a made-up program that binds by hand and gives lib no config
CORNER = r"""
import json, os, runpy, sys, time, types
from pathlib import Path
tree, place, mode, run = Path(sys.argv[1]), sys.argv[2], sys.argv[3].split('+'), Path(sys.argv[4])
more = sys.argv[5:]
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
import lib
lib.pace = lambda *a, **kw: None
CONFIG = os.path.realpath(run / 'config.json')
opens, made, asked, seen = [], [], [], dict(place=place)


def hook(event, args):
    if event == 'open' and args and isinstance(args[0], (str, bytes, os.PathLike)) and os.path.realpath(os.fsdecode(args[0])) == CONFIG:
        opens.append(1)


sys.addaudithook(hook)
real_conn, real_own = lib.connectors, lib.own_stamp


def conn(run_cfg=None):
    asked.append(1)
    if 'const' in mode:                           # the question answered by a constant: what a tree without the switch does there
        return False, None
    if 'old' in mode and not isinstance(run_cfg, dict) and lib.C.RUN is not None and str(lib.C.RUN) not in lib._SWITCH:
        lib.cfg('no_connectors')                  # (plant) the read the question made before
    return real_conn(run_cfg)


lib.connectors = conn
kept = lambda: [list(v) for v in lib._SWITCH.values()]


def ask():
    held, n = lib.C.CFG is not None, len(opens)
    answer = list(lib.connectors())
    return dict(held=held, answer=answer, opens=len(opens) - n, kept=kept(), holds=lib.C.CFG is not None)


def done():
    seen.update(made=made, asked=len(asked), kept_end=kept(), holds_end=lib.C.CFG is not None, bound=str(lib.C.RUN))
    print('CORNER ' + json.dumps(seen, sort_keys=True), flush=True)
    os._exit(0)


def told():                                       # stands where lib.own_stamp is until the place's own line calls it: the first moment after the binding
    lib.own_stamp = real_own
    real_own()
    seen['first'] = ask()
    seen['again'] = ask()
    lib.cfg('frames')                             # the program's lib reads the config, for a reason of the program's own
    seen['read'] = ask()
    done()


def handed(name, d, kind='codex', **kw):          # stands where lib.submit is: every task this process would hand out
    made.append([name, kind])
    return dict(name=name, kind=kind)


if place == 'hand':                               # a made-up program that binds a run by hand and gives lib no config
    lib.C.RUN, lib.C.S, lib.C.Q, lib.C.T0 = run, run / 's', run / 'q', time.time()
    lib.own_stamp()
    n = len(opens)
    if more[0] == 'scene':                        # what the film driver does where it makes a scene: with its own config in hand, or (noown) with none
        scene_cfg = json.loads(more[3])
        if 'noown' in mode:
            lib.hand_stamp(Path(more[1]), scene_cfg)
        else:
            lib.hand_stamp(Path(more[1]), scene_cfg, json.loads(more[2]))
        seen.update(scene_cfg=scene_cfg, keys=list(scene_cfg))
    else:                                         # a Claude task of ten minutes. bare: no agents file, no schema; session: with the kit's agents file; judge: it answers by a schema
        d = lib.new_session('corner_c', 'Say which switch you got.', 'probe corner', pool=None, warm=False, agents=more[0] == 'session')
        if more[0] == 'judge':
            (d / 'work' / 'schema.json').write_text('{}')
        t = lib.submit('corner_c', d, kind='claude', ngpu=0, minutes=10, **(dict(schema='schema.json') if more[0] == 'judge' else {}))
        seen.update(field=t.get('no_connectors', 'absent'), kind=t['kind'])
    seen.update(call_opens=len(opens) - n)
    done()
if 'line' in mode:
    lib.own_stamp = told
else:
    lib.submit = handed
end = 'returned'
try:
    if place in ('pilots', 'realcheck'):          # python3 checks/pilots.py RUN ; python3 checks/realcheck.py RUN
        sys.argv = [place + '.py', str(run)]
        runpy.run_path(str(c2vtree.find(place + '.py', tree)), run_name='__main__')
    elif place == 'proofrun':                     # python3 drivers/proofrun.py RUN --collect
        import proofrun
        proofrun._collect_task(run)
    elif place == 'redo':                         # python3 redo.py RUN --from 5-fix --by NAME
        sys.argv = ['redo.py', str(run), '--from', '5-fix', '--by', 'the editor']
        import redo
        redo.check_election(run, 'the editor', dict(shots={}))
    elif place == 'second':                       # python3 drivers/second.py RUN ... : the copy mkrun.py made, and the config of the scene it is copied from
        import second
        scene = types.SimpleNamespace(RUN=Path(more[0]), CFG=dict(dict(research=False, data=False), **json.loads(more[1])))
        second.snapshot(scene, run, run.parent / (run.name + '_dest'), 'Aa', 'the editor')
except SystemExit as exc:
    end = 'exit %s' % (exc.code,)
seen['end'] = end
done()
"""
(root / 'corner.py').write_text(CORNER)
HB = dict(res=[256, 144], frames=9, view_s=1)


def hb(name, more=None, made=None, bare=False):
    """A run folder as a program that binds by hand finds it (the form of tests/more/port_pm1_bound.py): its config, its stamp if it has one, its pin. No
    scheduler has started it. bare: only what mkrun.py leaves for a copy."""
    cfg = dict(HB, **(more or {}))
    if made is not None and made['models'] != 'both':
        cfg['models'] = made['models']
    r = root / name
    for d in ('q/done', 'q/run', 'q/todo', 's', 'lease', 'tasks', 'stage', 'reports') + (() if bare else ('hand', 'set')):
        (r / d).mkdir(parents=True)
    write(r / 'config.json', cfg)
    if made is not None:
        write(r / 'stamp.json', made)
    write(r / 'sched.json', dict(script='sched.py'))
    lib.release.pin(r, lib.read_json(r / 'config.json'), 'sched.py')
    return r


def at(place, mode, r, *more):
    got = subprocess.run([py, '-B', str(root / 'corner.py'), str(tree), place, mode, str(r)] + [x if isinstance(x, str) else json.dumps(x) if isinstance(x, dict) else str(x) for x in more],
                         capture_output=True, text=True, timeout=300, env={k: v for k, v in os.environ.items() if k not in (NAME, MARK)})
    lines = [x for x in got.stdout.split('\n') if x.startswith('CORNER ')]
    assert got.returncode == 0 and len(lines) == 1, (place, mode, r.name, got.returncode, got.stdout[-1500:], got.stderr[-3000:])
    return json.loads(lines[0][len('CORNER '):])


c_parent = hb('c_parent')
for n in ('1-lead', '2-build', '3-look', '4-shots', '5-fix'):
    write(c_parent / 'stage' / (n + '.json'), {})
ON_KEY, ON_STAMP = [True, W_CFG % 'true'], [True, by_stamp(SL('claude'))]
FIX = [('n', None, None, [False, None]), ('t', dict(no_connectors=True), None, ON_KEY), ('s', None, SL('claude'), ON_STAMP)]      # names nothing; names true; a stamp of a new mode
KEEP, GIVE_NONE = ('redo', 'second'), ('pilots', 'realcheck', 'proofrun')
jobs = {}
for place in KEEP + GIVE_NONE:
    for tag, more_cfg, made, answer in FIX:
        r = hb('c_%s_%s' % (place, tag), more_cfg, made, bare=place == 'second')
        jobs[place, tag] = (place, 'line', r) + ((c_parent, more_cfg or {}) if place == 'second' else ())
r = hb('c_second_x', dict(no_connectors=True), None, bare=True)      # the copy's own config names the key, the config of the scene it is copied from does not
jobs['second', 'x'] = ('second', 'line', r, c_parent, {})
for place in GIVE_NONE:                               # the whole command, to its end, on a run of slurm and both whose config says true
    jobs[place, 'end'] = (place, 'end', hb('c_%s_end' % place, dict(no_connectors=True)))
SCENE_CFG = dict(frames=9, scene='x')
for tag, mode, own, scene_cfg, more_cfg, made in (
        ('film_n', 'real', HB, SCENE_CFG, None, None), ('film_n_const', 'const', HB, SCENE_CFG, None, None), ('film_t', 'real', dict(HB, no_connectors=True), SCENE_CFG, dict(no_connectors=True), None),
        ('film_f', 'real', dict(HB, no_connectors=False), dict(SCENE_CFG, no_connectors=True), dict(no_connectors=False), None), ('film_keeps', 'real', HB, dict(SCENE_CFG, no_connectors=True), None, None),
        ('film_s', 'real', dict(HB, models='claude'), SCENE_CFG, None, SL('claude')),
        ('none_n', 'noown', HB, SCENE_CFG, None, None), ('none_n_const', 'noown+const', HB, SCENE_CFG, None, None), ('none_t', 'noown', HB, SCENE_CFG, dict(no_connectors=True), None),
        ('none_n_old', 'noown+old', HB, SCENE_CFG, None, None)):
    r = hb('c_' + tag, more_cfg, made)
    (root / ('c_%s_scene' % tag)).mkdir()
    jobs['hand', tag] = ('hand', mode, r, 'scene', root / ('c_%s_scene' % tag), own, scene_cfg)
for what in ('bare', 'session', 'judge'):
    for tag, mode, more_cfg in (('n', 'real', None), ('n_const', 'const', None), ('t', 'real', dict(no_connectors=True))):
        jobs['hand', '%s_%s' % (what, tag)] = ('hand', mode, hb('c_%s_%s' % (what, tag), more_cfg), what)
import concurrent.futures  # noqa: E402
with concurrent.futures.ThreadPoolExecutor(6) as pool_:
    GOT = dict(zip(jobs, pool_.map(lambda j: at(*j), list(jobs.values()))))
OFF_NOTHING = dict(held=False, answer=[False, None], opens=0, kept=[], holds=False)
for place in KEEP + GIVE_NONE:
    for tag, more_cfg, made, answer in FIX:
        g = GOT[place, tag]
        say = 'a process that makes %s its run at %s' % (jobs[place, tag][2].name, place)
        assert g['bound'] == str(jobs[place, tag][2]) and g['made'] == [], (say, g)
        decided = dict(held=True, answer=answer, opens=0, kept=[answer], holds=True)
        if place in KEEP:                             # the config is given to lib in the binding statement: decided right at the first question, nothing opened
            assert g['first'] == g['again'] == g['read'] == decided, '%s gives lib the config where it binds, and the switch is decided by it: %s' % (say, g)
        elif made:                                    # a run with a stamp of a new mode: the config is read through lib.cfg(), once
            assert g['first'] == dict(decided, held=False, opens=1) and g['again'] == g['read'] == decided, '%s (a stamp, no config held): one read, then kept: %s' % (say, g)
        else:                                         # a run without a stamp, no config held: off, nothing kept, nothing opened; decided once lib holds the config
            assert g['first'] == g['again'] == OFF_NOTHING, '%s (no stamp, no config held): the switch opened the config, or kept an answer: %s' % (say, g)
            assert g['read'] == decided, '%s: once lib holds the config the switch is decided by it: %s' % (say, g)
g = GOT['second', 'x']
assert g['first'] == dict(held=True, answer=[False, None], opens=0, kept=[[False, None]], holds=True), 'drivers/second.py decides by the config it gives lib, the one of the scene it copies from: %s' % g
for place in GIVE_NONE:
    g = GOT[place, 'end']
    assert g['end'] in ('returned', 'exit 0') and g['made'] == [] and g['asked'] == 0 and g['kept_end'] == [], 'the command of %s, to its end: it hands out a task, or asks the switch: %s' % (place, g)


def film_call(tag, cfg_out, kept_end, opens=0):
    g = GOT['hand', tag]
    assert g['scene_cfg'] == cfg_out and g['keys'] == list(cfg_out), 'the scene\'s config after the call (%s): %s' % (tag, g['scene_cfg'])
    assert g['call_opens'] == opens and g['kept_end'] == kept_end and g['holds_end'] is False, 'the call (%s): opens of the film\'s config.json %d, kept %s' % (tag, g['call_opens'], g['kept_end'])


film_call('film_n', SCENE_CFG, [[False, None]])
film_call('film_n_const', SCENE_CFG, [])
film_call('film_t', dict(SCENE_CFG, no_connectors=True), [ON_KEY])
film_call('film_f', dict(SCENE_CFG, no_connectors=False), [[False, W_CFG % 'false']])      # the scene's config named the other value: the film's word stands
film_call('film_keeps', dict(SCENE_CFG, no_connectors=True), [[False, None]])               # the scene's config names the key, the film names nothing: it stays, and it did not decide
film_call('film_s', dict(SCENE_CFG, models='claude', no_connectors=True), [ON_STAMP])
film_call('none_n', SCENE_CFG, [])                    # a caller that hands in no config of its own and holds none: off, nothing kept, nothing opened
film_call('none_n_const', SCENE_CFG, [])
film_call('none_t', SCENE_CFG, [])                    # ... the corner: the config says true, and the caller gave lib nothing to see it by
n_plants += planted(lambda: film_call('none_n_old', SCENE_CFG, []), 'the read the question made before', 'opens of the film\'s config.json 1')
n_plants += planted(lambda: film_call('none_t', dict(SCENE_CFG, no_connectors=True), [ON_KEY]), 'the film driver\'s line without its own config', 'the scene\'s config after the call')
for what in ('bare', 'session', 'judge'):
    n, c, t = (GOT['hand', '%s_%s' % (what, tag)] for tag in ('n', 'n_const', 't'))
    assert n['kind'] == c['kind'] == t['kind'] == 'claude' and n['field'] == c['field'] == 'absent' and n['call_opens'] == c['call_opens'], \
        'a made-up program that binds by hand hands out a Claude task (%s) on a run of slurm and both that names nothing: opens of config.json %d, with the question answered ' \
        'by a constant %d' % (what, n['call_opens'], c['call_opens'])
    if what == 'bare':                                # no agents file, no schema, ten minutes: lib has no reason of its own to read the config. The corner, shown
        assert n['holds_end'] is False and n['kept_end'] == [] and t['field'] == 'absent' and t['kept_end'] == [] and t['holds_end'] is False, (what, n, t)
    else:                                             # lib reads the config for a reason of its own before it asks the switch: lib.new_session for the agents file
        #                                               (simlane.agents asks `data`), lib.submit for a task that answers by a schema (`review_effort`)
        assert n['holds_end'] is True and n['kept_end'] == [[False, None]] and t['field'] is True and t['kept_end'] == [ON_KEY], (what, n, t)
# the film driver's own call, through the tree's film probe (film.main() with lib.init replaced by nothing)
FP = {}
for tag, extra, mode in FPROBES:
    rc = procs[tag].wait(timeout=600)
    assert rc == 0 and (root / (tag + '.json')).is_file(), 'the film probe %s: exit %s\n%s' % (tag, rc, (root / (tag + '.out')).read_text(errors='replace')[-3000:])
    FP[tag] = json.loads((root / (tag + '.json')).read_text())
    assert sorted(FP[tag]['scenes']) == ['A', 'B'] and FP[tag]['rc'] == FP['fp_true']['rc'], (tag, FP[tag]['rc'])


def film_row(tag, key, opens, kept):
    g = FP[tag]
    assert [c.get('no_connectors', 'absent') for c in g['scenes'].values()] == [key, key], 'the film probe %s: the scenes\' configs say `no_connectors`: %s' % (tag, [c.get('no_connectors', 'absent') for c in g['scenes'].values()])
    assert g['within'] == 0, 'the film probe %s: the question of the switch itself opened the film\'s config.json: %d times' % (tag, g['within'])
    assert g['opens'] == opens and g['kept'] == kept and g['held'] is False, 'the film probe %s: opens of the film\'s config.json %d (with the question answered by a constant %d), kept %s' % (tag, g['opens'], opens, g['kept'])


N_OPENS = FP['fp_const']['opens']
assert N_OPENS >= 1 and FP['fp_const']['asked'] and FP['fp_true']['asked'][0] is True, 'the probe comes to the film driver\'s call, with the film\'s own config in hand: %s' % FP['fp_true']['asked']
film_row('fp_const', 'absent', N_OPENS, [])
film_row('fp_none', 'absent', N_OPENS, [[False, None]])
film_row('fp_true', True, N_OPENS, [ON_KEY])
n_plants += planted(lambda: film_row('fp_noown', True, N_OPENS, [ON_KEY]), 'the film driver\'s line without its own config, at the real call', 'the scenes\' configs say')
# the plant `old`: the read the question made before. THE JOIN: until here its word was the count, one open more than N_OPENS. That holds on a tree with this part
# alone, where nothing else in the film's process takes the config lib holds. On the joined tree it does not: lib.stage asks lib._deps_cfg at every stage (the
# dependency record), which takes the config lib holds and, where lib holds none, reads the file itself without keeping it. The plant makes lib hold
# the config from the first scene on, so the stages after it read nothing (measured once: 19 opens in each row above, 19 + 1 - 3 = 17 with the plant).
# The rows above are not touched by that: no question opens the file, and the count is the count with the question answered by a constant. So the
# row now says what the plant is, on every tree: the question itself opens the film's config.json (once), lib holds the config from there, and the answer is
# kept. The count of all opens of the plant is printed, and it is not the count of the rows above.
P_OLD = FP['fp_old']
n_plants += planted(lambda: film_row('fp_old', 'absent', N_OPENS, []), 'the read the question made before, at the real call', 'the question of the switch itself opened the film\'s config.json: 1 times')
assert P_OLD['within'] == 1 and P_OLD['held'] is True and P_OLD['kept'] == [[False, None]] and P_OLD['opens'] != N_OPENS, 'the plant `old` at the real call: %s' % {k: P_OLD[k] for k in ('within', 'held', 'kept', 'opens')}
print('CORNER a program that never starts through lib.init. The film driver\'s own call (drivers/film.py: lib.hand_stamp(run, cfg, CFG)) through the tree\'s film probe, '
      'which skips lib.init: a film of slurm and both whose config says true: both scenes\' configs get `no_connectors`: true; one that names nothing: no key; %d opens '
      'of the film\'s config.json in each, the count with the question answered by a constant; plants seen: 2 (the line without the film\'s own config; the read the '
      'question made before: the question itself opens the file once, %d opens in all). The same call in a made-up program: the film\'s word stands over a scene config that names the other value, a scene config '
      'that names the key under a film that names nothing stays and does not decide, a caller that hands in no config and holds none gets "off, nothing chose", '
      'nothing kept, nothing opened (also where the config says true: the corner). The %d programs that set the run of their process by hand are held by name '
      '(a seventh, or one that stops giving lib the config, fails here). redo.py and drivers/second.py give lib the config in the binding statement: decided right '
      'at the first question, 0 opens (second.py: by the config of the scene it copies from, also where the copy\'s own names the key). checks/pilots.py, '
      'checks/realcheck.py, drivers/proofrun.py give none: at the binding line a run without a stamp is off, nothing kept, 0 opens, asked twice; decided by the config '
      'once lib holds it; a run with a stamp of a new mode: one read through lib.cfg(), then kept. Their commands run to the end on a run whose config says true: no '
      'task handed out, the switch not asked. By source: the ways to the question each of them names (%s), none reached from the command that binds, but '
      'checks/pilots.py\'s asker (handed a function that asks nobody) and checks/realcheck.py\'s two (off under COLLECT=True, by a run of both, both ways). A made-up '
      'program that binds by hand and hands out a Claude task on a run nobody started: a session without the agents file and without a schema: no field, nothing '
      'kept, the opens of config.json equal with the question answered by a constant (the corner where the config says true); a session with the agents file '
      '(lib.new_session reads the config for it) and a task with a schema (lib.submit reads it first): the task carries the field where the config says true'
      % (N_OPENS, P_OLD['opens'], len(HANDS), '; '.join('%s: %s' % (rel, ', '.join('%s in %s' % (w, f) for f, w in v) or 'none') for rel, v in sorted(WAYS.items()))))

# ---------------------------------------------------------------- 4. the node
AGENT = c2vtree.find('agent.py', tree)
POP = "    env.pop('%s', None)" % MARK
SET = "        env['%s'] = str(d / 'home')" % MARK
src_ag = AGENT.read_text()
code_of = lambda text: '\n'.join(ln.split('#')[0].rstrip() for ln in text.splitlines())      # noqa: E731
assert src_ag.count(POP) == 1 and src_ag.count(SET) == 1 and src_ag.count(MARK) == 2 and src_ag.index(POP) < src_ag.index(SET), 'the node agent names the mark twice: taken out, then set'
assert code_of(src_ag[src_ag.index(POP):src_ag.index(SET) + len(SET)]) == POP + "\n    if task['kind'] == 'claude' and task.get('no_connectors'):\n" + SET, \
    'the node reads nothing for it, only the task\'s own field'
assert NAME not in code_of(src_ag), 'the node agent does not touch the name itself: it goes to box.sh as it came, as before the switch, and box.sh drops it'
assert src_ag.count("    box = [str(c2vtree.find('box.sh')), str(work), str(d / 'home'), str(d / 'cache')]\n") == 1, 'the home the agent hands box.sh is spelled as the agent spells the mark'
# node/box.sh finds the asset library from its own place (`${BOX_ASSETS:-$HERE/../../assets}`), and a copy of the script stands at another place than the tree. So
# every call of the sandbox made here names BOX_ASSETS, the same on both sides of a comparison, and the comparisons are made in two forms: a library that is there
# (a folder with a file), and none (a place where no folder is). A library also stands beside the copies of the script (root/assets), so that no row can pass by
# where an install stands
LIB_AS, NO_AS = root / 'made_assets', root / 'no_assets'
LIB_AS.mkdir()
(LIB_AS / 'made.txt').write_text('a made-up asset library\n')
(root / 'assets').mkdir()
(root / 'assets' / 'beside.txt').write_text('beside the copies of the script: never shown, BOX_ASSETS is named\n')
FORMS = [('an asset library', LIB_AS), ('no asset library', NO_AS)]
ASSETS = [LIB_AS]
box_env_of = lambda site, **more: dict({k: v for k, v in SITES[site].items() if k not in (NAME, MARK)},      # noqa: E731
                                       PATH='%s:%s' % (root / ('site_' + site) / 'bin', os.environ.get('PATH', '/usr/bin:/bin')), BOX_ASSETS=str(ASSETS[0]), **more)
box_env = lambda **more: box_env_of('plain', **more)      # noqa: E731
HANDED = ['--setenv', NAME, 'false']


def agent_head(edit=None):
    """The node agent's functions without its main loop; edit: a change of its text (a plant)."""
    text = src_ag if edit is None else edit(src_ag)
    old = sys.argv
    sys.argv = ['agent.py', str(root), '10']
    ns = {'__file__': str(AGENT), '__name__': 'agent_head'}
    exec(compile(text.split('signal.signal(signal.SIGTERM')[0], str(AGENT), 'exec'), ns)
    sys.argv = old
    ns['T_END'], ns['GPUS'] = time.time() + 7200, []
    ns['FAKE'] = '1'                                  # stand-in sessions: the node makes no copy of a login
    ns['REAL_COMMAND'] = ns['command']
    ns['command'] = lambda task, d, work: (['bash', '-c', PRINT], 'cmd')      # the command without the sandbox around it: it prints the mark and the name it was started with
    return ns


RAW = agent_head()
RAW['FAKE'] = ''


def launched(r, ag):
    """Everything queued in the run r, started by the node's own launch: {task: the line it printed}. What this rests on: the node's claim is asked ONCE and
    takes every queued task whose time is not over (the other reasons it has to leave a task do not arise here: no hold on this pool, one Claude task a run, no
    GPU asked, stand-in sessions). Then the end of each process it started is waited for (a shell that prints one line), and nothing else. A task that is left
    in the queue is named with the node's reason."""
    (root / 'runs.txt').write_text(str(r) + '\n')
    hold._cache.clear()
    looked = time.time()
    ag['claim']()
    out = {}
    for rec in list(ag['running'].values()):
        nm = rec['task']['name']
        rc = rec['proc'].wait(timeout=110)
        for f in rec['fh']:
            f.close()
        text = (Path(rec['task']['dir']) / 'log' / 'out.txt').read_text()
        assert rc == 0 and 'switch=[' in text, (nm, rc, text[-600:])
        out[nm] = [ln for ln in text.splitlines() if ln.startswith('switch=[')][-1]
    ag['running'].clear()
    left, why = sorted(os.listdir(r / 'q' / 'todo')), []
    for fn in left:                                   # the node's rule for a task whose time is over (agent.claim), asked of what is left
        rec = lib.read_json(r / 'q' / 'todo' / fn) or {}
        if rec.get('hard') and rec['hard'] <= looked and not rec.get('restamp'):
            why.append('%s: its time was over %.0f s before the node looked (queued %.0f s before, with %s minutes and %s s of grace); the node leaves such a task to the scheduler'
                       % (fn, looked - rec['hard'], looked - rec.get('born', looked), rec.get('minutes'), rec.get('grace')))
        else:
            why.append('%s: its time was not over (%.0f s left)' % (fn, rec.get('hard', looked) - looked))
    assert not left, 'the node did not start %s of %s. %s' % (left, r.name, '; '.join(why))
    return out


def boxed(t, mark):
    """The bubblewrap command line of a Claude task's own box call (the agent's command(): box.sh, its work folder, its home, its cache), started with the mark
    `mark` in the environment: through the real box.sh and the site's stand-in bubblewrap, which prints its arguments."""
    d = Path(t['dir'])
    box = [str(c) for c in RAW['REAL_COMMAND'](t, d, d / 'work')[0]][:4]
    assert box[0].endswith('/node/box.sh') and box[1:] == [str(d / 'work'), str(d / 'home'), str(d / 'cache')], box
    p = subprocess.run(['bash'] + box + ['made-command', 'made-argument'], capture_output=True, text=True, env=box_env(**({} if mark is None else {MARK: mark})), cwd=str(root))
    assert p.returncode == 0, (t['name'], p.stderr[-1500:])
    return p.stdout.rstrip('\n').split('\n')


def node_row(r, ag=None, spelled=True):
    """The tasks of the run r as the node starts them. A task has the mark exactly when its record is a Claude task with the field, and then the mark is the home
    the agent hands box.sh; every other task has none, although the agent itself has one. The name the agent was started with is left as it came. And for every
    Claude task with the field: its real box command line, started with the mark the agent gave it, hands the name in as `false`."""
    got = launched(r, ag or agent_head())
    assert got, r.name
    for nm, line in got.items():
        t = lib.read_json(r / 'tasks' / (nm + '.json'))
        on = t['kind'] == 'claude' and bool(t.get('no_connectors'))
        want = 'switch=[%s] name=[true]' % (str(Path(t['dir']) / 'home') if on else 'unset')
        assert line == want or (on and not spelled and line.startswith('switch=[/')), 'the task %s (%s, field %r) of the run %s got %s' % (nm, t['kind'], t.get('no_connectors', 'absent'), r.name, line)
        if on:
            mark = line[len('switch=['):line.index('] name=[')]
            args, plain = boxed(t, mark), boxed(t, None)
            assert args == plain[:-2] + HANDED + plain[-2:] and NAME not in plain, 'the box of the task %s, started with the mark the agent gave it, does not hand the name in: %s' % (nm, args[-6:])
    return got


assert os.environ[NAME] == 'true' and os.environ[MARK] == '1'
count = dict(on=0, off=0)
NODE = ['d_plain', 'd_both', 'e_true', 'e_false', 'h0', 'h_null'] + ['%s%d' % (c, i) for c in 'nft' for i in range(len(NEW_MODES))]
for tag in NODE:
    for line in node_row(RUNS[tag]).values():
        count['off' if line.startswith('switch=[unset]') else 'on'] += 1
d_plain = {nm: lib.read_json(RUNS['d_plain'] / 'tasks' / (nm + '.json')) for nm in ('d_plain_c', 'd_plain_x', 'd_plain_k')}
assert not [t for t in d_plain.values() if 'no_connectors' in t]
# a run that is reached through a link in a parent folder: the chain holds whichever way its folders are spelled
(root / 'real_runs').mkdir()
(root / 'lnk').symlink_to('real_runs')
r = mk('lnk/n_link', mode_cfg(LO('both')), LO('both'))
start(r)
tasks('n_link')
got = node_row(r)
LINKED = 'lnk' in Path(lib.read_json(r / 'tasks' / 'n_link_c.json')['dir']).parts
assert got['n_link_c'].startswith('switch=[/') and got['n_link_x'].startswith('switch=[unset]'), got
# the command line of a Claude session and its home are the ones of a task without the field: only the environment differs
t = lib.read_json(RUNS['n0'] / 'tasks' / 'n0_c.json')
assert t['kind'] == 'claude' and t.get('no_connectors') is True
line = [[str(c) for c in RAW['REAL_COMMAND'](x, Path(t['dir']), Path(t['dir']) / 'work')[0]] for x in (t, {k: v for k, v in t.items() if k != 'no_connectors'})]
assert line[0] == line[1] and 'claude' in line[0] and not [c for c in line[0] if NAME in c or MARK in c or 'onnector' in c], line[0]
homes_of = [sorted(os.listdir(Path(lib.read_json(RUNS[tag] / 'tasks' / (tag + '_c.json'))['dir']) / 'home')) for tag in ('n0', 'd_plain')]
assert homes_of[0] == homes_of[1], 'the home of a Claude session of a run whose switch is on holds other files: %s' % homes_of
# a Codex task and a code task whose record carries the field (no door writes such a record): the node sets nothing for them
r = RUNS['n0']
start(r)
for nm, model in (('forged_x', 'codex'), ('forged_c', 'claude')):
    d = lib.new_session(nm, 'Say which switch you got.', 'probe ' + nm, pool=None if model == 'claude' else 'hi', warm=False)
    lib.submit(nm, d, kind=model, ngpu=0, minutes=MIN)
lib.code_task('forged_k', [], PRINT, ngpu=0, minutes=MIN)
for nm in ('forged_x', 'forged_k', 'forged_c'):
    for q in [r / 'tasks' / (nm + '.json')] + list((r / 'q' / 'todo').glob('?_%s.json' % nm)):
        write(q, dict(lib.read_json(q), no_connectors=True))
got = node_row(r)
assert got['forged_x'] == got['forged_k'] == 'switch=[unset] name=[true]' and got['forged_c'].startswith('switch=[/'), got
# plants: the node without the line that takes the inherited mark out; without the line that sets it; and one that writes another string than the home it hands over
no_pop = agent_head(lambda s: s.replace(POP, '    pass' + ' ' * 40 + '#'))
no_set = agent_head(lambda s: s.replace(SET, '        pass' + ' ' * 40 + '#'))
other = agent_head(lambda s: s.replace(SET, "        env['%s'] = str(d / 'work')" % MARK + ' ' * 10 + '#'))
for tag, ag, what in (('p_pop', no_pop, 'the inherited mark reaches a task'), ('p_set', no_set, 'a Claude task with the field gets nothing'),
                      ('p_other', other, 'the agent writes another string into the mark than the home it hands box.sh')):
    r = mk(tag, dict(frames=9), None if tag == 'p_pop' else LO('both'))
    start(r)
    tasks(tag)
    n_plants += planted(lambda: node_row(r, ag), what, 'got switch=[')
def any_task(s):
    """(plant) the node agent's text with the line that asks the task's own kind and field replaced: every task gets the mark."""
    old = "    if task['kind'] == 'claude' and task.get('no_connectors'):"
    assert s.count(old) == 1, 'node/agent.py asks the kind and the field of the task in one line'
    return s.replace(old, "    if task.get('no_connectors') or True:")


r = mk('p_any', dict(frames=9), LO('both'))
start(r)
tasks('p_any')
node_any = planted(lambda: node_row(r, agent_head(any_task)), 'a node agent that sets the mark for every task', 'of the run p_any got switch=[/')
n_plants += node_any
print('NODE one plant more, seen: %d (a node agent that sets the mark for every task: a Codex task or a code task of a run whose switch is on gets a mark)' % node_any)
r = mk('p_other2', dict(frames=9), LO('both'))        # the last plant again, held by the run through the box alone (the comparison of the two strings left out)
start(r)
tasks('p_other2')
n_plants += planted(lambda: node_row(r, other, spelled=False), 'an agent that writes another string than the home: the run through the real box', 'does not hand the name in')
# what launched() rests on, shown: a task whose time is over when the node looks is left in the queue by the node's claim, and the row says that. (The time
# of a task counts from the moment it was queued; here the record in the queue is given a time that is just over, as after its minutes and its grace)
r = mk('p_over', dict(frames=9), None)
start(r)
tasks('p_over')
q_over = list((r / 'q' / 'todo').glob('?_p_over_k.json'))
assert len(q_over) == 1 and lib.read_json(q_over[0])['hard'] - time.time() > 15 * 60, 'a task of this test outlasts the test: %s' % (lib.read_json(q_over[0])['hard'] - time.time())
write(q_over[0], dict(lib.read_json(q_over[0]), hard=time.time() - 1, deadline=time.time() - 31))
n_over = planted(lambda: node_row(r), 'a task whose time is over when the node looks', '%s: its time was over' % q_over[0].name)
assert sorted(os.listdir(r / 'q' / 'todo')) == [q_over[0].name], 'the node took the two sessions of that run and left the one task whose time was over'
# the same plant held by the run through the box alone: a mark that names the task's work folder, not its home, hands nothing in
t = lib.read_json(RUNS['n0'] / 'tasks' / 'n0_c.json')
assert boxed(t, str(Path(t['dir']) / 'work')) == boxed(t, None) and boxed(t, str(Path(t['dir']) / 'home')) != boxed(t, None), 'a mark that is not the home of the session'
print('NODE the node agent\'s own launch, %d runs, %d tasks, the agent itself started with %s=true and %s=1. %d Claude tasks that carry the field: the mark is the '
      'session home the agent hands box.sh, spelled as it hands it, and for each of them the task\'s real box command line, started with that mark, hands in '
      '%s=false through the real box.sh (the site\'s stand-in bubblewrap). %d others (Claude tasks of a run whose switch is off, every Codex task, every code task): '
      'no mark, although the agent has one. The name the agent was started with is not touched by it (box.sh drops it). A Codex or code task whose record was '
      'given the field by hand gets nothing. A run reached through a link in a parent folder (%s): the same. The node reads no config, stamp or site key for it. '
      'Plants seen: 4 (the line that takes the inherited mark out; the line that sets it; an agent that writes another string than the home it hands over, seen by '
      'the comparison of the two strings and, with that left out, by the run through the real box). The '
      'command line of a Claude task with the field (%d words) and the files of its home are those of one without it. WHAT THE ROW WAITS ON: the node\'s claim is '
      'asked once and takes every queued task whose time is not over; then the end of each process it started is waited for, and nothing else. A task\'s time '
      'counts from the moment it was queued, so the tasks of this test are queued with %d minutes, which the test cannot outlast (tests/ckloop.sh ends it first). A task '
      'that is left is named with the node\'s reason. Plant seen: %d (a task whose time is over when the node looks: the node takes the two sessions of its run, '
      'leaves that task in the queue, and the row says its time was over)'
      % (len(NODE), count['on'] + count['off'], NAME, MARK, count['on'], NAME, count['off'], 'its folders are spelled through the link' if LINKED else 'lib spells its folders resolved', len(line[0]),
         MIN, n_over))

# ---------------------------------------------------------------- 5. the sandbox
LINE = '[ -z "${%s:-}" ] || [ "$(readlink -f -- "$%s" 2>/dev/null || true)" != "$CH" ] || args+=(--setenv %s false)' % (MARK, MARK, NAME)
OLD_LINE = '[ -z "${%s:-}" ] || args+=(--setenv %s "$%s")' % (NAME, NAME, NAME)      # (plant) the line this one replaces: it read the caller's own variable
PLAIN_LINE = '[ -z "${%s:-}" ] || args+=(--setenv %s false)' % (MARK, NAME)          # (plant) a mark that names no session


def box_copy(w, name, text, tag):
    """node/NAME with another text, in a copy of the tree made of links (the script finds the install beside its folder)."""
    ref = w / tag
    (ref / 'node').mkdir(parents=True)
    for q in tree.iterdir():
        if q.name != 'node':
            (ref / q.name).symlink_to(q)
    for q in (tree / 'node').iterdir():
        if q.name != Path(name).name:
            (ref / 'node' / q.name).symlink_to(q)
    (ref / name).write_text(text)
    os.chmod(ref / name, 0o755)
    return ref / name


def argv_of(script, w, home, env, more=('made-command', 'made-argument'), work=None):
    """The command line the script gives bubblewrap (the site's stand-in prints it), one argument an entry; the paths of a copy of the tree are said as the tree's."""
    p = subprocess.run(['bash', str(script), str(work or w / 'work'), str(home), str(w / 'cache')] + list(more), capture_output=True, text=True, env=env, cwd=str(w))
    assert p.returncode == 0, (str(script), p.stderr[-1500:])
    out = p.stdout
    for tag in ('ref', 'old', 'plain'):
        out = out.replace(str(w / tag), str(tree))
    return out.rstrip('\n').split('\n')


OFF = [('nothing set', {}), ('the name true', {NAME: 'true'}), ('the name false', {NAME: 'false'}), ('the name rubbish', {NAME: 'x y;z'}), ('the name empty', {NAME: ''}),
       ('the mark 1', {MARK: '1'}), ('the mark true', {MARK: 'true'}), ('the mark false', {MARK: 'false'}), ('the mark rubbish', {MARK: 'x y;z'}), ('the mark empty', {MARK: ''}),
       ('the mark -n', {MARK: '-n'}), ('the mark another folder', {MARK: '@W@/other'}), ('the mark the work folder', {MARK: '@W@/work'}),
       ('the mark a folder that is not there', {MARK: '/nowhere/made/home'}), ('the mark 1 and the name false', {MARK: '1', NAME: 'false'})]
ON = [('as the home is given', '@W@/home', 'home'), ('with a slash at its end', '@W@/home/', 'home'), ('through a link in a parent folder, the home given resolved', '@W@/via/home', 'home'),
      ('resolved, the home given through the link', '@W@/home', 'via/home'), ('relative to the folder the script is started in', 'home', 'home'),
      ('relative, with dots and the link', './other/../via/home/', 'via/home'), ('as given, the name true beside it', '@W@/home', 'home'),
      ('as given, the name rubbish beside it', '@W@/home', 'home')]


def box_row(name, script, w, base, what, env, home='home', on=False):
    """One call of the script: its bubblewrap command line is the reference's, or (on) the reference's with the one `--setenv NAME false` before the command."""
    env = {k: v.replace('@W@', str(w)) for k, v in env.items()}
    got = argv_of(script, w, w / home, box_env(**env))
    want = base[:-2] + HANDED + base[-2:] if on else base
    assert got == want, '%s, %s: the command line is not the reference\'s%s: %s' % (name, what, ' with the name handed in as false' if on else '', [x for x in got if x not in base][:6])


n_box, n_args, box_at = 0, {}, n_plants
for form, (said, assets), name in [(k, f, nm) for k, f in enumerate(FORMS) for nm in ('node/box.sh', 'node/box2.sh')]:
    ASSETS[0] = assets
    text = (tree / name).read_text()
    full = [ln for ln in text.split('\n') if LINE in ln]
    assert len(full) == 1 and text.count(NAME) == 2 and NAME not in code_of(text.replace(LINE, '')) and ('$' + NAME) not in text and ('{' + NAME) not in text and ('!' + NAME) not in text, \
        '%s names the variable in one added line and never reads it' % name
    assert text.count(MARK) == 2, '%s names the mark in that line only' % name
    loop = [ln for ln in text.splitlines() if ln.startswith('for v in ') and ln.rstrip().endswith('; do')]
    assert len(loop) == 1 and NAME not in loop[0] and MARK not in loop[0], 'the list of %s is the one it was' % name
    w = root / ('box%d-' % form + name.replace('/', '-'))
    for d in ('work', 'home', 'cache', 'other'):
        (w / d).mkdir(parents=True)
    (w / 'via').symlink_to(w)                          # w/via/home is the home through a link in a parent folder
    before = box_copy(w, name, '\n'.join(ln for ln in text.split('\n') if LINE not in ln), 'ref')      # the script without the added line: the one of before the switch
    base = argv_of(before, w, w / 'home', box_env())
    assert NAME not in base and MARK not in base and base[-2:] == ['made-command', 'made-argument'], base[-4:]
    assert str(root / 'assets') not in base and (str(LIB_AS) in base) == (assets == LIB_AS and name == 'node/box.sh'), '%s, %s: which library the sandbox shows' % (name, said)
    n_args[name, form] = len(base)
    for what, env in OFF:
        box_row(name, tree / name, w, base, what, env)
        box_row(name + ' without the line', before, w, base, what, env)
        n_box += 1
    for what, mark, home in ON:
        env = dict({MARK: mark}, **({NAME: 'true'} if 'name true' in what else {NAME: 'x y;z'} if 'name rubbish' in what else {}))
        box_row(name, tree / name, w, base, 'the mark ' + what, env, home=home, on=True)
        box_row(name + ' without the line', before, w, base, 'the mark ' + what, env, home=home)
        n_box += 1
    old = box_copy(w, name, text.replace(full[0], OLD_LINE), 'old')
    plain = box_copy(w, name, text.replace(full[0], PLAIN_LINE), 'plain')
    n_plants += planted(lambda: box_row(name, old, w, base, 'the name true', {NAME: 'true'}), 'the line that read the caller\'s own variable', 'the name true: the command line is not the reference\'s')
    n_plants += planted(lambda: box_row(name, plain, w, base, 'the mark 1', {MARK: '1'}), 'a mark that names no session', 'the mark 1: the command line is not the reference\'s')
    n_plants += planted(lambda: box_row(name, before, w, base, 'the mark as given', {MARK: '@W@/home'}, on=True), 'the script without the line', 'with the name handed in as false')
assert n_box == 4 * (len(OFF) + len(ON)) and n_plants - box_at == 12, 'the rows of the sandbox did not all run: %d of %d rows, %d of 12 plants' % (n_box, 4 * (len(OFF) + len(ON)), n_plants - box_at)
assert n_args['node/box.sh', 0] == n_args['node/box.sh', 1] + 3 and n_args['node/box2.sh', 0] == n_args['node/box2.sh', 1], 'the two forms: node/box.sh shows a library that is there with three arguments: %s' % n_args
BESIDE = (tree / '..' / '..' / 'assets').is_dir()
print('BOX node/box.sh and node/box2.sh, the site\'s stand-in bubblewrap, in two forms (BOX_ASSETS names a library that is there: %d and %d arguments; it names a place '
      'without one: %d and %d), the same BOX_ASSETS on both sides of every comparison; a library also stands beside the copies of the script, and %s beside this tree. '
      % (n_args['node/box.sh', 0], n_args['node/box2.sh', 0], n_args['node/box.sh', 1], n_args['node/box2.sh', 1], 'one stands' if BESIDE else 'none stands')
      + 'In each form %d calls each against the script without the added line (the script of before the switch): '
      'with %s in the caller\'s environment (true, false, rubbish, empty), or the mark set to something that is not the session home the script was given (1, true, '
      'false, rubbish, empty, -n, another folder, the work folder, a folder that is not there), the command line is the reference\'s, argument for '
      'argument. With the mark naming that home, however it is spelled (%s): one `--setenv %s false` more, before the command, also when the caller\'s own %s says '
      'true or rubbish. The script never reads %s. Plants seen: 3 each, in each form (the line that read the caller\'s variable; a mark that names no session; the line out)'
      % (len(OFF) + len(ON), NAME, '; '.join(w for w, _, _ in ON[:6]), NAME, NAME, NAME))

# ---------------------------------------------------------------- 5a. every caller of the sandbox
SCRIPTS = r'\bbox2?\.sh\b'


def names_box(rel, text):
    """The sandbox scripts a program names: in a string of a Python program (a docstring is none), in a line of a shell program outside a comment."""
    if rel.endswith('.py'):
        parsed = ast.parse(text)
        doc = {id(x.value) for x in ast.walk(parsed) if isinstance(x, ast.Expr) and isinstance(x.value, ast.Constant)}
        return sorted({m for x in ast.walk(parsed) if isinstance(x, ast.Constant) and isinstance(x.value, str) and id(x) not in doc for m in re.findall(SCRIPTS, x.value)})
    return sorted({m for ln in text.splitlines() for m in re.findall(SCRIPTS, ln.split('#')[0])})


KNOWN = {'node/agent.py': ['box.sh'], 'node/hold.py': ['box.sh'], 'drivers/proofrun.py': ['box.sh']}
# A caller that is known where the tree has it. pool/precheck.py is the program of `check` of a pool: a tree with this part alone has no such file, a tree joined with
# that part has. It starts box.sh once and is no session's start; what this row holds of it is fresh_home() below
WHERE = {'pool/precheck.py': ['box.sh']}
PROGS = {}                                            # the text of every program of the tree that could name the sandbox
for q in sorted(tree.rglob('*')):
    rel = q.relative_to(tree)
    if not q.is_file() or q.is_symlink() or rel.parts[0] in ('tests', 'docs', '.git') or '__pycache__' in rel.parts or str(rel) in ('node/box.sh', 'node/box2.sh') or q.suffix not in ('.py', '.sh'):
        continue
    text = q.read_text(errors='replace')
    if 'box' in text or str(rel) in WHERE:
        PROGS[str(rel)] = text


def callers(progs):
    """The row: the programs that name the sandbox. One this row does not know fails it, and so does one it knows that no longer names it."""
    found = {rel: names for rel, names in ((rel, names_box(rel, text)) for rel, text in sorted(progs.items())) if names}
    want = dict(KNOWN, **{rel: names for rel, names in WHERE.items() if rel in progs})
    assert found == want, 'a program this row does not know names the sandbox (or one it knows no longer does): give it a row here: %s' \
        % {k: found.get(k) for k in sorted(set(found) | set(want)) if found.get(k) != want.get(k)}
    return found


def fresh_home(rel, progs):
    """What this row holds of a caller that is no session's start (pool/precheck.py). It sets no mark and takes none out, so a mark of the shell that started
    it reaches box.sh as it is, and box.sh acts on a mark only when it names the session home it was given. So two things matter, and both are held by source.
    The home this caller gives box.sh is one nobody can name before the call: a folder inside one that tempfile.mkdtemp makes at that moment. And nothing that
    starts in that sandbox is a session: every call of the function writes its command out, and it is `true`, or `sh FILE` with FILE written by the same call.
    Returns (the function, the commands of its calls)."""
    parsed = ast.parse(progs[rel])
    doc = {id(x.value) for x in ast.walk(parsed) if isinstance(x, ast.Expr) and isinstance(x.value, ast.Constant)}
    strings = [x.value for x in ast.walk(parsed) if isinstance(x, ast.Constant) and isinstance(x.value, str) and id(x) not in doc]
    words = strings + [x.id for x in ast.walk(parsed) if isinstance(x, ast.Name)] + [x.attr for x in ast.walk(parsed) if isinstance(x, ast.Attribute)] \
        + [x.arg for x in ast.walk(parsed) if isinstance(x, (ast.keyword, ast.arg)) and x.arg]      # every string and every name of the program, comments and docstrings apart
    assert not [x for x in words if MARK in x or NAME in x], '%s names the mark or the name of the switch: it is a writer of the mark now, give it a row of its own' % rel
    script = lambda y: isinstance(y, ast.Constant) and isinstance(y.value, str) and y.value.split('/')[-1] in ('box.sh', 'box2.sh')      # noqa: E731
    lines = [x for x in ast.walk(parsed) if isinstance(x, ast.List) and any(script(y) for e in x.elts[:2] for y in ast.walk(e))]
    assert len([y for y in ast.walk(parsed) if script(y)]) == 1 and len(lines) == 1 and len(lines[0].elts) == 5, \
        '%s starts the sandbox in another way than by one command line [bash, box.sh, work, home, cache]: this row cannot see the home it gives' % rel
    inside = [f for f in ast.walk(parsed) if isinstance(f, ast.FunctionDef) and any(x is lines[0] for x in ast.walk(f))]
    assert inside, '%s starts the sandbox outside a function' % rel
    fn = max(inside, key=lambda f: f.lineno)
    folders = lines[0].elts[2:]
    assert all(isinstance(e, ast.BinOp) and isinstance(e.op, ast.Div) and isinstance(e.left, ast.Name) and isinstance(e.right, ast.Constant) for e in folders) \
        and [e.right.value for e in folders] == ['work', 'home', 'cache'] and len({e.left.id for e in folders}) == 1, \
        'the folders %s gives the sandbox are not D / work, D / home, D / cache of one folder D' % rel
    base = folders[0].left.id
    stores = [x for x in ast.walk(fn) if isinstance(x, ast.Name) and x.id == base and isinstance(x.ctx, ast.Store)]
    made = [x for x in ast.walk(fn) if isinstance(x, ast.Assign) and len(x.targets) == 1 and isinstance(x.targets[0], ast.Name) and x.targets[0].id == base
            and any(isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute) and c.func.attr == 'mkdtemp' and isinstance(c.func.value, ast.Name)
                    and c.func.value.id == 'tempfile' for c in ast.walk(x.value))]
    params = [x.arg for x in ast.walk(fn) if isinstance(x, ast.arg)]
    outer = [x for x in ast.walk(fn) if isinstance(x, (ast.Global, ast.Nonlocal)) and base in x.names]
    assert len(stores) == 1 and len(made) == 1 and base not in params and not outer, \
        'the home %s gives the sandbox is not inside a folder that tempfile.mkdtemp makes at that moment: somebody can name it before the call (%s in %s)' % (rel, base, fn.name)
    assert 'cmd' in [a.arg for a in fn.args.args], 'this row reads the command of %s from its parameter `cmd`' % fn.name
    at = [a.arg for a in fn.args.args].index('cmd')
    cmds = []
    for other, text in sorted(progs.items()):
        if not other.endswith('.py') or fn.name not in text:
            continue
        for c in ast.walk(ast.parse(text)):
            if not (isinstance(c, ast.Call) and ((isinstance(c.func, ast.Name) and c.func.id == fn.name) or (isinstance(c.func, ast.Attribute) and c.func.attr == fn.name))):
                continue
            cmd = c.args[at] if len(c.args) > at else next((k.value for k in c.keywords if k.arg == 'cmd'), None)
            assert isinstance(cmd, ast.List) and cmd.elts and all(isinstance(e, ast.Constant) and isinstance(e.value, str) for e in cmd.elts), \
                'a call of %s (%s:%d) does not write its command out: this row cannot say that no session starts there' % (fn.name, other, c.lineno)
            words = [e.value for e in cmd.elts]
            given = [t.elts[0].value for k in c.keywords if k.arg == 'files' and isinstance(k.value, (ast.Tuple, ast.List)) for t in k.value.elts
                     if isinstance(t, (ast.Tuple, ast.List)) and t.elts and isinstance(t.elts[0], ast.Constant)]
            assert words == ['true'] or (len(words) == 2 and words[0] == 'sh' and words[1] in given), \
                'a call of %s (%s:%d) starts %s in the sandbox: neither `true` nor a script the call itself writes. Give it a row here' % (fn.name, other, c.lineno, words)
            cmds.append(words)
    assert cmds, 'nobody calls %s of %s' % (fn.name, rel)
    return fn.name, cmds


CALLERS = callers(PROGS)
# a made-up caller that is what pool/precheck.py is in what matters here: the rule is held on every tree, also on one without that program
SHAPE = """
import os
import tempfile
from pathlib import Path


def boxed(pool, inst, cmd, files=()):
    d = Path(tempfile.mkdtemp(prefix='check-', dir=str(pool)))
    for name in ('work', 'home', 'cache'):
        (d / name).mkdir()
    for name, text in files:
        (d / 'work' / name).write_text(text)
    return _run(['bash', Path(inst) / 'node' / 'box.sh', d / 'work', d / 'home', d / 'cache'] + list(cmd), env=dict(os.environ))


def starts(pool, inst):
    return boxed(pool, inst, ['true'])


def asks(pool, inst):
    return boxed(pool, inst, ['sh', 'probe.sh'], files=(('probe.py', 'x'), ('probe.sh', 'y')))
"""
assert fresh_home('pool/shape.py', {'pool/shape.py': SHAPE}) == ('boxed', [['true'], ['sh', 'probe.sh']])
SHAPES = [('a home with a fixed name', "d = Path(tempfile.mkdtemp(prefix='check-', dir=str(pool)))", "d = Path(pool) / 'check'", 'somebody can name it before the call'),
          ('a home the caller of the function names', 'def boxed(pool, inst, cmd, files=()):\n    d = Path(tempfile.mkdtemp(prefix=\'check-\', dir=str(pool)))', 'def boxed(pool, inst, cmd, files=(), d=None):',
           'somebody can name it before the call'),
          ('a second folder bound over the made one', "    for name in ('work', 'home', 'cache'):", "    d = Path(os.environ.get('CHECK_DIR') or d)\n    for name in ('work', 'home', 'cache'):", 'somebody can name it before the call'),
          ('the home beside the made folder', "d / 'home', d / 'cache']", "Path(pool) / 'home', d / 'cache']", 'are not D / work, D / home, D / cache'),
          ('a caller that sets the mark', 'env=dict(os.environ))', "env=dict(os.environ, %s=str(d / 'home')))" % MARK, 'it is a writer of the mark now'),
          ('a caller that sets the name', 'env=dict(os.environ))', "env=dict(os.environ, %s='true'))" % NAME, 'it is a writer of the mark now'),
          ('a call that starts a model tool', "['true']", "['claude', '-p', 'hello']", "starts ['claude', '-p', 'hello'] in the sandbox"),
          ('a call whose command is not written out', "['true']", 'cmd_of(pool)', 'does not write its command out'),
          ('a script the call does not write', "['sh', 'probe.sh'], files=(('probe.py', 'x'), ('probe.sh', 'y'))", "['sh', 'probe.sh']", "starts ['sh', 'probe.sh'] in the sandbox"),
          ('a second start of the sandbox', 'def starts(pool, inst):', "def twice(inst, w, h, c):\n    return _run(['bash', Path(inst) / 'node' / 'box.sh', w, h, c, 'true'])\n\n\ndef starts(pool, inst):",
           'starts the sandbox in another way')]
for what, old_text, new_text, word in SHAPES:
    assert SHAPE.count(old_text) == 1, what
    planted(lambda: fresh_home('pool/shape.py', {'pool/shape.py': SHAPE.replace(old_text, new_text)}), 'the made-up caller with ' + what, word)
FRESH = {rel: fresh_home(rel, PROGS) for rel in WHERE if rel in PROGS}      # the tree's own, where it has it
# a NEW caller that this row does not know still fails it, on every tree: a made-up program that names the script, added to what the tree has
for rel, text in (('pool/newcheck.py', "import subprocess\n\n\ndef go(w, h, c):\n    return subprocess.run(['bash', 'node/box.sh', w, h, c, 'true'])\n"), ('tools/newstart.sh', 'bash "$HERE/../node/box2.sh" "$@"\n')):
    planted(lambda: callers(dict(PROGS, **{rel: text})), 'a new program that names the sandbox (%s)' % rel, "give it a row here: {'%s': ['%s']}" % (rel, 'box.sh' if rel.endswith('.py') else 'box2.sh'))
for rel in KNOWN:                                     # ... and one of the three it knows that no longer names it
    planted(lambda: callers({k: v for k, v in PROGS.items() if k != rel}), '%s no longer names the sandbox' % rel, "give it a row here: {'%s': None}" % rel)
assert callers(dict(PROGS, **{'pool/precheck.py': SHAPE})) == dict(KNOWN, **WHERE), 'a tree that has pool/precheck.py: it is known there'
if 'pool/precheck.py' not in PROGS:                   # (a tree without it: nothing is asked of a file that is not there)
    assert CALLERS == KNOWN and not FRESH
# the hold's probe on a tree that has the part for a site of one model tool (`models.mode` codex or claude). That part is told by node/hold.py's own text: one
# `return` of probe() gives an answer that begins with `not asked`, for the probe of the tool such a site has no sessions of. Its words are read from the tree
# and are not said again here. A tree without that statement has no such part: every probe is asked there, and the rows are the ones of before.
HOLD_SRC = c2vtree.find('hold.py', tree).read_text()


def not_asked_of(text):
    """The words with which this text of node/hold.py leaves a probe unasked on a site of one model tool (a format of the kind and the site's one tool), or
    None for a text without that part."""
    fn = [n for n in ast.parse(text).body if isinstance(n, ast.FunctionDef) and n.name == 'probe']
    assert len(fn) == 1, 'node/hold.py has one function probe'
    got = [n.value for n in ast.walk(fn[0]) if isinstance(n, ast.Return) and isinstance(n.value, ast.BinOp) and isinstance(n.value.op, ast.Mod)
           and isinstance(n.value.left, ast.Constant) and str(n.value.left.value).startswith('not asked')]
    assert len(got) <= 1, 'node/hold.py: probe() leaves a probe unasked in %d places; this row knows one' % len(got)
    if not got:
        return None
    assert ast.unparse(got[0].right) == '(kind, one[0])' and got[0].left.value.count('%s') == 2, 'node/hold.py: the answer `not asked` is made of other things than the kind and the ' \
        'site\'s one tool: %s' % ast.unparse(got[0])
    return got[0].left.value


NOT_ASKED = not_asked_of(HOLD_SRC)
JOIN = NOT_ASKED is not None                          # this tree has the part for a site of one model tool
ONE = dict(codex='codex', codex_off='codex', claude='claude', claude_off='claude')      # the made-up sites of one model tool, and the tool each has
OTHER = dict(codex='claude', claude='codex')
assert not_asked_of("def probe(pool, kind):\n    return 'ok'\n") is None      # (the reader itself, on two made-up texts)
assert not_asked_of("def probe(pool, kind):\n    one = ('codex',)\n    if kind not in one:\n        return 'not asked: no %s here (%s)' % (kind, one[0])\n    return 'ok'\n") == 'not asked: no %s here (%s)'
NOW = time.time()


def jwt(claims, mark):
    """A made-up token of the shape header.claims.signature; `mark` is its signature."""
    b = lambda o: base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip('=')      # noqa: E731
    return '%s.%s.%s' % (b(dict(alg='none')), b(claims), mark)


def made_logins(tag):
    """The made-up logins of the made-up site `tag`, below this test's root. A tree without the part for a site of one model tool: the one file a Codex probe
    copies, as before. A tree with it: its probe first asks whether the machine has the login of a subscription (the site's login file is read), so both files
    have the shape that part's own tests use (tests/more/port_pm3_needs.py, jwt, codex_login and claude_login; the same shapes inline in port_pm3_lines.py):
    made-up words and an access token with an end."""
    b = root / ('site_' + tag) / 'made-logins'
    if not JOIN:
        (b / 'codex' / 'auth.json').write_text(json.dumps(dict(tokens=dict(refresh_token='made-up'))))
        return
    (b / 'codex' / 'auth.json').write_text(json.dumps(dict(OPENAI_API_KEY=None, last_refresh='2026-01-01T00:00:00Z', tokens=dict(
        id_token=jwt(dict(sub='made-up-subject'), 'MADE-UP-ID'), access_token=jwt(dict(exp=NOW + 24 * 3600), 'MADE-UP-ACCESS'), refresh_token='MADE-UP-REFRESH', account_id='made-account-id'))))
    (b / 'claude' / '.credentials.json').write_text(json.dumps(dict(claudeAiOauth=dict(
        accessToken='MADE-UP-CLAUDE-ACCESS', refreshToken='MADE-UP-CLAUDE-REFRESH', expiresAt=(NOW + 300 * 60) * 1000, scopes=['made:scope'], subscriptionType='made-max'))))


# the hold's probe: the real probe, in a process of its own, on a made-up site whose bubblewrap is the stand-in. Only the copy of the login (mkchome.py) is replaced:
# no login is copied and no model tool runs; the request goes through timeout and the real box.sh, and what bubblewrap was given lies in the probe's own log.
# (A tree with the part for a site of one model tool: there the probe names the one tool to box.sh before the folders, and it looks at the copy it was given
# before the request; where mkchome.py is called with --tokens-only, the stand-in leaves a made-up copy in the probe's home.)
PROBE = r"""
import json, os, subprocess, sys
sys.path.insert(0, sys.argv[1])
import c2vtree
pool, kind, script, plant = sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5]
path = str(c2vtree.find('hold.py'))
src = open(path).read()
SET = "                env['C2V_NO_CONNECTORS'] = str(d / 'home')"
IF = "            if kind == 'claude' and siteconf.connectors({}, siteconf.stamp(), SITE.no_connectors)[0]:"
GATE = "    if one and kind not in one:"
assert src.count(SET) == 1 and src.count(IF) == 1
if plant == 'no_set':                                # (plant) the probe never sets the mark
    src = src.replace(SET, '                pass' + ' ' * 30 + '#')
elif plant == 'other':                               # (plant) the probe writes another string than the home it hands box.sh
    src = src.replace(SET, "                env['C2V_NO_CONNECTORS'] = str(d / 'work')" + ' ' * 6 + '#')
elif plant == 'always':                              # (plant) the probe sets the mark for every Claude probe, whatever the site says
    src = src.replace(IF, "            if kind == 'claude':")
elif plant == 'any':                                 # (plant) the probe sets the mark for a probe of any kind
    src = src.replace(IF, "            if True:")
elif plant == 'asked':                               # (plant, a tree with the part for a site of one model tool) the probe of the other tool is asked all the same
    assert src.count(GATE) == 1
    src = src.replace(GATE, "    if False:")
else:
    assert plant == '', plant
hold = {'__file__': path, '__name__': 'hold_under_test'}
exec(compile(src, path, 'exec'), hold)
real = subprocess.run
calls, named = [], []
def run(cmd, **kw):
    cmd = [str(c) for c in cmd]
    at = [i for i, c in enumerate(cmd) if c.endswith('mkchome.py')]
    if at:                                           # the copy of a login: not made by mkchome.py
        calls.append('mkchome')
        if '--tokens-only' in cmd:                   # (a probe that looks at its copy: a made-up one stands in)
            with open(os.path.join(cmd[at[0] + 1], '.credentials.json'), 'w') as f:
                json.dump(dict(claudeAiOauth=dict(accessToken='MADE-UP-CLAUDE-ACCESS', refreshToken='')), f)
        return subprocess.CompletedProcess(cmd, 0, '', '')
    t = 1 if cmd[5].startswith('--tools=') else 0    # (the one tool, named before the folders)
    assert cmd[:4] == ['timeout', '-k', '10', '240'] and cmd[4].endswith('/node/box.sh') and cmd[5:5 + t] == ['--tools=' + kind][:t] and cmd[8 + t] == kind, cmd[:11]
    calls.append('box')
    named.append(t)                                  # whether this request names the one tool to box.sh
    if script:
        cmd[4] = script
    return real(cmd, **kw)
subprocess.run = run
try:
    res = hold['probe'](pool, kind)
except Exception as exc:                             # a probe that dies has answered too, and the row that asked judges the answer. (On a site of one model tool a probe
    res = 'DIED %s: %s' % (type(exc).__name__, exc)  # that goes on past the gate may die at the login of the tool the site does not name: that is "asked all the same")
logs = [os.path.join(d, 'events.jsonl') for d, _, names in os.walk(os.path.join(pool, 'holds')) if 'events.jsonl' in names]
assert len(logs) == (1 if 'box' in calls else 0), (logs, calls)
print(json.dumps(dict(res=res, calls=calls, named=named, argv=open(logs[0]).read().rstrip('\n').split('\n') if logs else None,
                      err=open(logs[0].replace('events.jsonl', 'stderr.txt')).read() if logs else '')))
"""
N_CALLS = [0]
TOOL_NAMED = set()                                    # on the sites of one model tool: whether the probe's request named the tool to box.sh (1) or not (0), as the tree's part does it


def probe_argv(kind, env, script=None, ref=None, site='plain', plant='', asked=True):
    """What bubblewrap was given by the hold's probe of the kind `kind` on the made-up site `site`, started with `env` more in its environment. asked=False (a
    tree with the part for a site of one model tool, a probe of the tool the site has no sessions of): the probe's answer is the tree's own `not asked`, word
    for word, it started nothing (no copy of a login, no sandbox) and made nothing in the pool; None is returned."""
    N_CALLS[0] += 1
    pp = root / ('probe%d' % N_CALLS[0])
    pp.mkdir()
    made_logins(site)                                 # (made-up files below this test's root)
    p = subprocess.run([py, '-c', PROBE, str(tree), str(pp), kind, str(script or ''), plant], capture_output=True, text=True, env=box_env_of(site, **env))
    assert p.returncode == 0, (kind, site, env, p.stderr[-2000:])
    got = json.loads(p.stdout.splitlines()[-1])
    if not asked:
        left = sorted(str(q.relative_to(pp)) for q in pp.rglob('*'))
        assert got['res'] == NOT_ASKED % (kind, ONE[site]) and got['calls'] == [] and left == [], 'the hold\'s probe of %s on the site %s (%s in the environment of whoever started it): ' \
            'it is not exactly the tree\'s `not asked` with nothing started and nothing made in the pool: the answer is %r, it started %s, the pool holds %s' \
            % (kind, site, sorted(env) or 'nothing', str(got['res'])[:120], got['calls'], left[:6])
        return None
    assert got['calls'] == (['mkchome', 'box'] if kind == 'claude' else ['box']) and str(got['res']).startswith('unclear: rc 0'), \
        'the hold\'s probe of %s on the site %s did not make its one request through the sandbox: the answer is %r, it started %s: %s' % (kind, site, str(got['res'])[:300], got['calls'], got['err'][-300:])
    if site in ONE and not plant:
        TOOL_NAMED.update(got['named'])
    out = '\n'.join(got['argv']).replace(str(pp), '@POOL@')
    if ref is not None:
        out = out.replace(str(ref), str(tree))
    return re.sub(r'probe-%s-\d+' % kind, 'probe-K-T', out).split('\n')


STATES = [('the name true', {NAME: 'true'}), ('the name false', {NAME: 'false'}), ('the name rubbish', {NAME: 'x y;z'}), ('the mark 1', {MARK: '1'}), ('the mark true', {MARK: 'true'}),
          ('the mark rubbish', {MARK: 'x y;z'}), ('the name false and the mark 1', {NAME: 'false', MARK: '1'})]
w = root / 'box0-node-box.sh'
REF, OLD = w / 'ref' / 'node' / 'box.sh', w / 'old' / 'node' / 'box.sh'
n_probe, PBASE = 0, {}


def probe_row(kind, what, env, script=None, ref=None):
    got = probe_argv(kind, env, script=script, ref=ref)
    assert got == PBASE[kind], 'the hold\'s probe of %s, %s in the environment of whoever started it: the bubblewrap command line is not the reference\'s: %s' % (kind, what, [x for x in got if x not in PBASE[kind]][:6])


p_args = {}
for form, (said, assets) in enumerate(FORMS):
    ASSETS[0] = assets
    for kind in ('claude', 'codex'):
        PBASE[kind] = probe_argv(kind, {}, script=REF, ref=w / 'ref')
        assert kind in PBASE[kind] and NAME not in PBASE[kind] and len(PBASE[kind]) > 40, PBASE[kind][-6:]
        assert str(root / 'assets') not in PBASE[kind] and (str(LIB_AS) in PBASE[kind]) == (assets == LIB_AS), 'the hold\'s probe, %s: which library its sandbox shows' % said
        p_args[kind, form] = len(PBASE[kind])
        probe_row(kind, 'nothing', {})
        for what, env in STATES:
            probe_row(kind, what, env)
            probe_row(kind, what + ', the script without the line', env, script=REF, ref=w / 'ref')
            n_probe += 1
    n_plants += planted(lambda: probe_row('claude', 'the name true', {NAME: 'true'}, script=OLD, ref=w / 'old'), 'the probe through the line that read the caller\'s own variable', 'is not the reference\'s')
assert p_args['claude', 0] == p_args['claude', 1] + 3, p_args
# the proof run's sandbox: its boxed path is run by no test of the tree (they say --no-box) and needs a whole proof. A ROW BY SOURCE. Every place where
# drivers/proofrun.py starts the sandbox is found (ast) and each is held whole, none is counted: the statement that starts it is one of the forms this row
# knows, word for word, and the two statements right before it in its own block make its environment, word for word (the caller's environment, BOX_RO, no
# card; BOX_KIT where the config names a kit). The forms: the reference's, once, on every tree; and on a tree with the part for a run of one model tool that
# part's (the same call with `tools` after the script), once, with `tools` made by that part's one statement. The program names neither the name nor the mark.
# Then every form the tree has is called here as its statement calls it
import ast  # noqa: E402
P_ENV = "env = dict(os.environ, BOX_RO=' '.join('%s:%s' % m for m in mounts), CUDA_VISIBLE_DEVICES='-1')"
P_KIT = "if cfg.get('kit'):\n    env['BOX_KIT'] = str(cfg['kit'])"
P_REST = "str(work), str(scratch / 'box' / 'home'), str(scratch / 'box' / 'cache'), 'bash', '-c', command()], env=env, timeout=o.minutes * 60).returncode"
P_FORMS = {'ref': "rc = subprocess.run([str(c2vtree.find('box.sh')), " + P_REST, 'one': "rc = subprocess.run([str(c2vtree.find('box.sh'))] + tools + [" + P_REST}
P_TOOLS = "tools = ['--tools=' + m for m in (siteconf.made(run).get('models'),) if m in siteconf.TOOLS]"
P_SAID = {'ref': 'the reference\'s call', 'one': 'the call for a run of one model tool (`tools` after the script)'}
as_ast = lambda text: ast.unparse(ast.parse(text))      # noqa: E731


def proof_calls(text):
    """The places where this text of drivers/proofrun.py starts the sandbox, in the order of the file: ['ref'], or ['one', 'ref'] for a text with the part for a
    run of one model tool. Any other text fails here, and the sentence names the place."""
    top = ast.parse(text)
    blocks = [b for node in ast.walk(top) for f in ('body', 'orelse', 'finalbody') for b in [getattr(node, f, None)] if isinstance(b, list)]
    found = []
    for block in blocks:
        for i, st in enumerate(block):
            if hasattr(st, 'body') or "find('box.sh')" not in ast.unparse(st):      # (a statement that holds statements: those are met in their own block)
                continue
            src = ast.unparse(st)
            form = [n for n, known in P_FORMS.items() if src == as_ast(known)]
            assert len(form) == 1, 'drivers/proofrun.py line %d starts the sandbox in a way this row does not know: %s' % (st.lineno, src[:300])
            assert i >= 2 and ast.unparse(block[i - 2]) == as_ast(P_ENV) and ast.unparse(block[i - 1]) == as_ast(P_KIT), \
                'drivers/proofrun.py line %d (%s): the environment of that call is not made by the two statements this row knows, right before it' % (st.lineno, P_SAID[form[0]])
            found.append((st.lineno, form[0]))
    names = [n for _, n in sorted(found)]
    consts = sum(1 for n in ast.walk(top) if isinstance(n, ast.Constant) and n.value in ('box.sh', 'box2.sh'))
    assert consts == len(names), 'drivers/proofrun.py names the sandbox in %d places and starts it by a statement of its own in %d' % (consts, len(names))
    assert names in (['ref'], ['one', 'ref']), 'drivers/proofrun.py starts the sandbox in another set of places than this row knows (the reference\'s call once; before it, on a tree ' \
        'with the part for a run of one model tool, that part\'s call once): %s' % names
    made = [ast.unparse(st) for block in blocks for st in block if isinstance(st, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'tools' for t in st.targets)]
    assert made == ([as_ast(P_TOOLS)] if 'one' in names else []), 'drivers/proofrun.py: the statement that makes `tools` is not the one this row knows, once, where the call with `tools` is: %s' % made
    assert NAME not in text and MARK not in text, 'drivers/proofrun.py names the name or the mark'
    return names


src_p = c2vtree.find('proofrun.py', tree).read_text()
P_HAS = proof_calls(src_p)
# a text with the part for a run of one model tool: the tree's own where it has the part; else made here from the tree's text, with that part's lines
P_ELSE, P_OUT = "        else:\n            for d in ('home', 'cache'):\n", "    out = Path(o.out).resolve() if o.out else run / 'proof'\n"
P_ENV_LINE = "            env = dict(os.environ, BOX_RO=' '.join('%s:%s' % m for m in mounts), CUDA_VISIBLE_DEVICES='-1')\n"
P_KIT_LINE = "                env['BOX_KIT'] = str(cfg['kit'])\n"
P_END = "'bash', '-c', command()],\n                                env=env, timeout=o.minutes * 60).returncode\n"
P_BODY = ("            for d in ('home', 'cache'):\n                (scratch / 'box' / d).mkdir(parents=True, exist_ok=True)\n" + P_ENV_LINE + "            if cfg.get('kit'):\n" + P_KIT_LINE
          + "            rc = subprocess.run([str(c2vtree.find('box.sh')), str(work), str(scratch / 'box' / 'home'), str(scratch / 'box' / 'cache'), " + P_END)      # the reference's branch, after its `else:`
P_BODY_ONE = P_BODY.replace("find('box.sh')), str(work)", "find('box.sh'))] + tools + [str(work)")
assert src_p.count(P_ELSE) == 1 and src_p.count(P_OUT) == 1 and src_p.count('        else:\n' + P_BODY) == 1 and P_BODY_ONE != P_BODY, 'drivers/proofrun.py: the reference\'s branch that starts the sandbox, as this row writes it'
if P_HAS == ['one', 'ref']:
    P_JOINED = src_p
else:
    P_JOINED = src_p.replace(P_OUT, '    ' + P_TOOLS + '\n' + P_OUT).replace(P_ELSE, '        elif tools:\n' + P_BODY_ONE + P_ELSE)
assert proof_calls(P_JOINED) == ['one', 'ref'], 'a text with the part for a run of one model tool is known to this row'
P_MARKED = P_ENV_LINE.replace("CUDA_VISIBLE_DEVICES='-1')", "CUDA_VISIBLE_DEVICES='-1', X_MADE_UP='1')")
first = lambda text, old, new: text.replace(old, new, 1)                                      # noqa: E731
last = lambda text, old, new: new.join(text.rsplit(old, 1))                                   # noqa: E731
third = lambda text: text.replace(P_ELSE, '        elif o.shot:\n' + P_BODY + P_ELSE)          # noqa: E731
only_one = re.sub(r'\n        elif tools:[^\n]*\n', '\n        else:\n', P_JOINED, count=1).replace('        else:\n' + P_BODY, '')
P_PLANTS = [('a third place that starts the sandbox, a copy of the reference\'s branch', third(src_p), 'another set of places'),
            ('the same in a text with the part for one tool', third(P_JOINED), 'another set of places'),
            ('the reference\'s branch makes its environment otherwise', last(src_p, P_ENV_LINE, P_MARKED), 'the reference\'s call): the environment of that call'),
            ('the branch for one tool makes its environment otherwise, the reference\'s as it was', first(P_JOINED, P_ENV_LINE, P_MARKED), 'after the script)): the environment of that call'),
            ('a statement between the environment and the call', last(src_p, P_KIT_LINE, P_KIT_LINE + "            env['X_MADE_UP'] = '1'\n"), 'the environment of that call'),
            ('the reference\'s call with another word in it', last(src_p, P_END, P_END.replace("'-c'", "'-lc'")), 'in a way this row does not know'),
            ('a text whose `tools` is made from the caller\'s environment', P_JOINED.replace(P_TOOLS, "tools = ['--tools=' + os.environ.get('X_MADE_UP', 'both')]"), 'the statement that makes `tools`'),
            ('the reference\'s branch gone, only the one for one tool left', only_one, 'another set of places')]
for what, text, word in P_PLANTS:
    assert text not in (src_p, P_JOINED), what
    ast.parse(text)
    n_plants += planted(lambda: proof_calls(text), 'drivers/proofrun.py, ' + what, word)
scratch = root / 'proof_scratch'
for d in ('work', 'box/home', 'box/cache', 'mount'):
    (scratch / d).mkdir(parents=True)
P_ARGS = {'ref': [()], 'one': [('--tools=codex',), ('--tools=claude',)]}      # what `tools` can be where the call with it is made: the statement above gives one of the two


def proof_argv(env, script, tools=()):
    env = dict(box_env(**env), BOX_RO='%s:%s' % (scratch / 'mount', 'ro'), CUDA_VISIBLE_DEVICES='-1')
    p = subprocess.run([str(script)] + list(tools) + [str(scratch / 'work'), str(scratch / 'box' / 'home'), str(scratch / 'box' / 'cache'), 'bash', '-c', 'made-command'], capture_output=True, text=True, env=env)
    assert p.returncode == 0, p.stderr[-1500:]
    return p.stdout.replace(str(w / 'ref'), str(tree)).replace(str(w / 'old'), str(tree)).rstrip('\n').split('\n')


def proof_row(what, env, script, tools=()):
    got = proof_argv(env, script, tools)
    assert got == base, 'the proof run\'s call of the sandbox%s, %s in the environment: the bubblewrap command line is not the reference\'s: %s' \
        % (' with %s' % ' '.join(tools) if tools else '', what, [x for x in got if x not in base][:6])


n_proof = 0
for form, (said, assets) in enumerate(FORMS):
    ASSETS[0] = assets
    for tools in [t for name in P_HAS for t in P_ARGS[name]]:
        base = proof_argv({}, REF, tools)
        assert base[-3:] == ['bash', '-c', 'made-command'] and NAME not in base and 'CUDA_VISIBLE_DEVICES' in base
        assert str(root / 'assets') not in base and (str(LIB_AS) in base) == (assets == LIB_AS), 'the proof run, %s: which library its sandbox shows' % said
        proof_row('nothing', {}, c2vtree.find('box.sh', tree), tools)
        for what, env in STATES:
            proof_row(what, env, c2vtree.find('box.sh', tree), tools)
            n_proof += 1
        n_plants += planted(lambda: proof_row('the name true', {NAME: 'true'}, OLD, tools), 'the proof run through the line that read the caller\'s own variable', 'is not the reference\'s')
ASSETS[0] = LIB_AS
print('CALLERS the programs that name box.sh or box2.sh outside a comment or docstring: %s; box2.sh has no caller; a program this row does not know fails it, and '
      'so does one it knows that no longer names the script (plants seen: 2 made-up new callers, a Python and a shell program, added to what the tree has; each of '
      'the three known ones left out). pool/precheck.py (`check` of a pool) is known where the tree has it; %s. What is held of such a caller, by source: one '
      'command line [bash, box.sh, D/work, D/home, D/cache] with D bound once, from tempfile.mkdtemp, and no argument of the function (a home nobody can name '
      'before the call); the program names neither the mark nor the name; every call of the function writes its command out, and it is `true` or `sh FILE` with '
      'FILE written by the same call (no session starts there). The rule is held on a made-up caller of that shape on every tree: %d plants of it seen. The hold\'s '
      'probe (node/hold.py), run for real on a made-up site with only the copy of the login replaced, a Claude and a Codex probe, %d cases in the two forms of the '
      'asset library, the same BOX_ASSETS on both sides (%s in the environment of '
      'whoever started it): the command line bubblewrap gets (%d arguments for a Claude probe with a library, %d without) is the one through box.sh without the '
      'added line, argument for '
      'argument. Plants seen: 1 in each form (the probe through the line that read the caller\'s own variable). The proof run (drivers/proofrun.py): A ROW BY SOURCE. '
      'Every place where it starts the sandbox is found and held whole, none is counted: its statement is one of the forms this row knows, word for word, and the '
      'two statements right before it in its block make its environment, word for word; the program names neither the name nor the mark. This tree has: %s. A '
      'text with the part for a run of one model tool (the same call with `tools` after the script, once, before the reference\'s; `tools` made by that part\'s one '
      'statement) is known: %s. Plants by source seen: %d (%s). Each form the tree has is called here as its statement calls it%s, %d cases in the two forms of '
      'the asset library: equal to the script without the added line, argument for argument; one plant for each (through the line that read the caller\'s own '
      'variable). The boxed path of the proof run is not run by this or any test of the tree'
      % (', '.join(sorted(CALLERS)), '; '.join('this tree has it: its function %s starts the sandbox, called with %s' % (f, ' and '.join(' '.join(c) for c in cmds)) for f, cmds in FRESH.values())
         or 'this tree has none, and nothing is asked of a file that is not there', len(SHAPES), n_probe, '; '.join(wh for wh, _ in STATES), p_args['claude', 0], p_args['claude', 1], '; '.join(P_SAID[n] for n in P_HAS),
         'the tree\'s own text' if P_HAS == ['one', 'ref'] else 'a text made here from the tree\'s with that part\'s lines', len(P_PLANTS), '; '.join(wh for wh, _, _ in P_PLANTS),
         ' (with --tools=codex and with --tools=claude where `tools` is in the call)' if 'one' in P_HAS else '', n_proof))

# ---------------------------------------------------------------- 5b. the hold's probe follows the site
# node/hold.py probe(): one request of a pool to an account, through box.sh; no task of a run, so no field of a task reaches it. It follows the site in force.
src_hold = c2vtree.find('hold.py', tree).read_text()
H_POP = "            env.pop('%s', None)" % MARK
H_IF = "            if kind == 'claude' and siteconf.connectors({}, siteconf.stamp(), SITE.no_connectors)[0]:"
H_SET = "                env['%s'] = str(d / 'home')" % MARK
assert src_hold.count(H_POP) == 1 and src_hold.count(H_IF) == 1 and src_hold.count(H_SET) == 1 and src_hold.count(MARK) == 2 and NAME not in code_of(src_hold), 'node/hold.py: the three lines'
assert code_of(src_hold[src_hold.index(H_POP):src_hold.index(H_SET) + len(H_SET)]) == '\n'.join((H_POP, H_IF, H_SET)), 'the three lines stand together'
assert "        box = [str(c2vtree.find('box.sh')), str(d / 'work'), str(d / 'home'), str(d / 'cache')]" in src_hold, 'the home the probe hands box.sh is the string it writes into the mark'
# (a) through the real box.sh and the site's stand-in bubblewrap: the name is handed in exactly where the site decides so, whatever whoever started the probe has
CMD = 11                                              # the words of a Claude probe's own command (claude -p ... --tools Read)
BY_SITE = [('plain', False), ('on', True), ('off', False), ('codex', True), ('codex_off', False)]
INHERITED = {NAME: 'true', MARK: '1'}
STARTED = (('nothing', {}), ('the name true and the mark 1', INHERITED))
# A tree with the part for a site of one model tool (JOIN, told above by hold.py's own text). On such a site the probe of the tool it has no sessions of is not
# asked: the tree's own answer, word for word, nothing started and nothing made in the pool. The probe of the tool it has runs, and the mark it hands box.sh
# follows the site's switch there as on every site: so the sites of Claude sessions only are rows here too (one that names nothing: on; one that names the key
# false: off), with made-up logins of the shape that part's own tests use. A tree without that part: every probe is asked, the rows are the ones of before.
if JOIN:
    BY_SITE += [('claude', True), ('claude_off', False)]
n_one = dict(unasked=0, claude=0, codex=0)
for site, on in BY_SITE:
    tool = ONE.get(site) if JOIN else None            # the one tool this site has sessions of (None: both, or a tree where every probe is asked)
    if tool:
        for what, env in STARTED:
            probe_argv(OTHER[tool], env, site=site, asked=False)
            n_one['unasked'] += 1
    if tool != 'codex':
        ref_c = probe_argv('claude', {}, script=REF, ref=w / 'ref', site=site)
        assert ref_c[-CMD] == 'claude' and NAME not in ref_c, ref_c[-CMD - 2:]
        want = ref_c[:-CMD] + HANDED + ref_c[-CMD:] if on else ref_c
        for what, env in STARTED:
            got = probe_argv('claude', env, site=site)
            assert got == want, 'the hold\'s Claude probe on the site %s, %s in the environment of whoever started it: the bubblewrap command line is not the reference\'s%s: %s' \
                % (site, what, ' with the name handed in as false' if on else '', [x for x in got if x not in ref_c][:6])
            n_one['claude'] += 1 if tool else 0
    if tool != 'claude' and (on or tool):             # a Codex probe never gets it
        assert probe_argv('codex', INHERITED, site=site) == probe_argv('codex', {}, script=REF, ref=w / 'ref', site=site), 'the hold\'s Codex probe on the site %s' % site
        n_one['codex'] += 1 if tool else 0
assert n_one == (dict(unasked=8, claude=4, codex=2) if JOIN else dict(unasked=0, claude=0, codex=0)), n_one


def probe_box(site, plant, on=True):
    ref_c = probe_argv('claude', {}, script=REF, ref=w / 'ref', site=site)
    got = probe_argv('claude', {}, site=site, plant=plant)
    assert got == (ref_c[:-CMD] + HANDED + ref_c[-CMD:] if on else ref_c), 'the hold\'s Claude probe on the site %s (%s): %s' \
        % (site, plant or 'as it is', 'the name is not handed in as false' if on else 'the site decides off, and the command line is not the reference\'s')


probe_box('on', '')
n_plants += planted(lambda: probe_box('on', 'no_set'), 'the probe without the line that sets the mark, through the real box', 'the name is not handed in')
n_plants += planted(lambda: probe_box('on', 'other'), 'a probe that writes another string than the home it hands box.sh, through the real box', 'the name is not handed in')
probe_box('off', '', on=False)
probe_box('plain', '', on=False)
probe_more = planted(lambda: probe_box('off', 'always', on=False), 'a probe that sets the mark for every Claude probe, on a site that names the key false, through the real box', 'the hold\'s Claude probe on the site off (always): the site decides off')
probe_more += planted(lambda: probe_box('plain', 'always', on=False), 'the same, on a site that names nothing', 'the hold\'s Claude probe on the site plain (always): the site decides off')


def probe_codex(site, plant):
    assert probe_argv('codex', {}, site=site, plant=plant) == probe_argv('codex', {}, script=REF, ref=w / 'ref', site=site), \
        'the hold\'s Codex probe on the site %s (%s): its bubblewrap command line is not the reference\'s' % (site, plant or 'as it is')


probe_codex('on', '')
probe_more += planted(lambda: probe_codex('on', 'any'), 'a probe that sets the mark for a probe of any kind, through the real box', 'the hold\'s Codex probe on the site on (any)')
n_plants += probe_more
print('PROBE three plants more, through the real box, seen: %d (a probe that sets the mark for every Claude probe, on the site that names the key false and on the site that names '
      'nothing; a probe that sets the mark for a probe of any kind, by the Codex probe on the site that names the key true)' % probe_more)
n_join = 0
if JOIN:                                              # the plants on the sites of one model tool
    probe_box('claude', '')
    probe_box('claude_off', '', on=False)
    n_join += planted(lambda: probe_box('claude', 'no_set'), 'a site of Claude sessions only: the probe without the line that sets the mark, through the real box', 'the name is not handed in')
    n_join += planted(lambda: probe_box('claude', 'other'), 'a site of Claude sessions only: a probe that writes another string than the home it hands box.sh', 'the name is not handed in')
    n_join += planted(lambda: probe_box('claude_off', 'always', on=False), 'a site of Claude sessions only that names the key false: a probe that sets the mark for every Claude probe', 'the site decides off')
    n_join += planted(lambda: probe_argv('claude', {}, site='codex', asked=False, plant='asked'), 'a site of Codex sessions only: a probe of Claude that is asked all the same', 'it is not exactly the tree\'s `not asked`')
    n_join += planted(lambda: probe_argv('codex', {}, site='claude', asked=False, plant='asked'), 'a site of Claude sessions only: a probe of Codex that is asked all the same', 'it is not exactly the tree\'s `not asked`')
# (b) the decision on every site, and every file call of the probe against hold.py without the three lines. Here subprocess.run is replaced inside the probe's
# process, so neither mkchome.py nor the sandbox is started: what is held is the environment the probe hands on, its command line, and its file calls
TRACE = r"""
import builtins, io, json, os, subprocess, sys
sys.path.insert(0, sys.argv[1])
import c2vtree
NAME, MARK = 'ENABLE_CLAUDEAI_MCP_SERVERS', 'C2V_NO_CONNECTORS'
pool, kind, which = sys.argv[2], sys.argv[3], sys.argv[4]
path = str(c2vtree.find('hold.py'))
src = open(path).read()
LINES = [ln for ln in src.split('\n') if MARK in ln or 'siteconf.connectors(' in ln]
assert len(LINES) == 3 and src.count('\n'.join(LINES) + '\n') == 1, LINES
if which == 'before':                               # hold.py without the three added lines
    src = src.replace('\n'.join(LINES) + '\n', '')
elif which == 'no_pop':                             # (plant) the inherited mark is not taken out
    src = src.replace(LINES[0] + '\n', '')
elif which == 'no_set':                             # (plant) the mark is never set
    src = src.replace(LINES[1] + '\n' + LINES[2] + '\n', '')
ns = {'__file__': path, '__name__': 'hold_under_test'}
exec(compile(src, path, 'exec'), ns)
calls, seen, mine = [], [], open
def fake(cmd, **kw):
    env = kw.get('env')
    calls.append(dict(cmd=[str(c) for c in cmd], mark=None if env is None else env.get(MARK, 'ABSENT'), name=None if env is None else env.get(NAME, 'ABSENT'),
                      others=None if env is None else sorted(k for k in env if k not in (NAME, MARK))))
    at = [i for i, c in enumerate(calls[-1]['cmd']) if c.endswith('mkchome.py')]
    if at and '--tokens-only' in calls[-1]['cmd']:  # (a probe that looks at the copy it was given: a made-up one stands in for mkchome.py's; not one of the probe's calls)
        with mine(os.path.join(calls[-1]['cmd'][at[0] + 1], '.credentials.json'), 'w') as f:
            json.dump(dict(claudeAiOauth=dict(accessToken='MADE-UP-CLAUDE-ACCESS', refreshToken='')), f)
    out = kw.get('stdout')
    if hasattr(out, 'write'):                       # the stand-in of the session: the one line a request that went well ends with
        out.write('{"type":"result","is_error":false}\n')
        out.flush()
    return subprocess.CompletedProcess(cmd, 0, '', '')
subprocess.run = fake
def watch(mod, name):
    real = getattr(mod, name)
    def call(*a, **kw):
        seen.append([name, os.fsdecode(a[0]) if a and isinstance(a[0], (str, bytes, os.PathLike)) else None])
        return real(*a, **kw)
    setattr(mod, name, call)
for n in ('stat', 'lstat', 'access', 'open', 'listdir', 'scandir', 'mkdir', 'rename', 'replace', 'unlink'):
    watch(os, n)
watch(builtins, 'open')
watch(io, 'open')
res = ns['probe'](pool, kind)
print(json.dumps(dict(res=res, calls=calls, seen=seen)))
"""
N_TRACES = [0]


def trace(tag, kind, which='mine', inherited=None, asked=True):
    """The hold's probe of the kind `kind` on the made-up site `tag`, with hold.py as it is (`mine`) or with lines taken out; inherited: what the process that
    starts it has under the name and the mark (default: the name true, the mark 1). Returns what the request got: the mark ('HOME': the very home the probe
    hands box.sh; 'ABSENT'; else the value), the name, its command line, the other names of its environment, and every file call of the probe. asked=False
    (a tree with the part for a site of one model tool, a probe of the tool the site has no sessions of): the answer is the tree's own `not asked`, word for
    word, with no call of a program, no file call and nothing made in the pool; None is returned."""
    N_TRACES[0] += 1
    pp = root / ('trace%d_%s_%s_%s' % (N_TRACES[0], tag, kind, which))
    pp.mkdir()
    made_logins(tag)                                  # (made-up files below this test's root)
    env = dict({k: v for k, v in SITES[tag].items() if k not in (NAME, MARK)}, **(INHERITED if inherited is None else inherited))
    q = subprocess.run([py, '-c', TRACE, str(tree), str(pp), kind, which], capture_output=True, text=True, env=env)
    assert q.returncode == 0, (tag, kind, which, q.stderr[-2000:])
    got = json.loads(q.stdout.splitlines()[-1])
    if not asked:
        left = sorted(str(x.relative_to(pp)) for x in pp.rglob('*'))
        assert got['res'] == NOT_ASKED % (kind, ONE[tag]) and got['calls'] == [] and got['seen'] == [] and left == [], 'the hold\'s probe of %s on the site %s (%s): it is not ' \
            'exactly the tree\'s `not asked` with no call of a program, no file call and nothing made in the pool: the answer is %r, %d calls of a program, file calls %s, the pool ' \
            'holds %s' % (kind, tag, which, got['res'][:120], len(got['calls']), got['seen'][:4], left[:6])
        return None
    assert got['res'] == 'ok' and len(got['calls']) == (2 if kind == 'claude' else 1), (tag, kind, got['res'], len(got['calls']))
    req = got['calls'][-1]
    t = 1 if req['cmd'][5].startswith('--tools=') else 0      # (a tree with that part, a site of one model tool: the tool is named to box.sh before the folders)
    assert req['cmd'][:4] == ['timeout', '-k', '10', '240'] and req['cmd'][4].endswith('/node/box.sh') and req['cmd'][5:5 + t] == ['--tools=' + kind][:t] and req['cmd'][8 + t] == kind \
        and req['cmd'][6 + t].endswith('/home'), req['cmd'][:11]
    norm = lambda x: re.sub(r'probe-%s-\d+' % kind, 'probe-K-T', str(x).replace(str(pp), '@POOL@'))      # noqa: E731
    return 'HOME' if req['mark'] == req['cmd'][6 + t] else req['mark'], req['name'], [norm(c) for c in req['cmd']], req['others'], [(n, norm(a)) for n, a in got['seen']]


TRACES = [('plain', 'claude', 'ABSENT'), ('plain', 'codex', 'ABSENT'), ('null', 'claude', 'ABSENT'), ('on', 'claude', 'HOME'), ('on', 'codex', 'ABSENT'), ('off', 'claude', 'ABSENT'),
          ('codex', 'claude', 'HOME'), ('codex', 'codex', 'ABSENT'), ('codex_off', 'claude', 'ABSENT'), ('claude', 'claude', 'HOME'), ('local', 'claude', 'HOME'), ('local', 'codex', 'ABSENT'),
          ('local_off', 'claude', 'ABSENT'), ('claude_off', 'claude', 'ABSENT')]
LOCAL_TRACES = [x for x in TRACES if x[0].startswith('local')]      # the cases on a site of the backend local: on every tree
assert LOCAL_TRACES == [('local', 'claude', 'HOME'), ('local', 'codex', 'ABSENT'), ('local_off', 'claude', 'ABSENT')], LOCAL_TRACES
if JOIN:                                              # a tree with the part for a site of one model tool: every pair of such a site and a kind is a case
    TRACES += [('codex_off', 'codex', 'ABSENT'), ('claude', 'codex', 'ABSENT'), ('claude_off', 'codex', 'ABSENT')]


def decision(tag, kind, want, which='mine'):
    """The row of one case where the probe is asked: the mark the probe hands on (hold.py as it is, or `which`: a plant), and against hold.py without the three
    lines the name, the command line, the rest of the environment and every file call. Returns the number of the probe's file calls."""
    mine, before = trace(tag, kind, which=which), trace(tag, kind, which='before')
    assert mine[0] == want, 'the probe of %s on the site %s: the mark is %s' % (kind, tag, mine[0])
    assert mine[1] == before[1] == 'true', 'the probe does not touch the name itself: it goes to box.sh as it came, and box.sh never reads it (%s, %s)' % (tag, kind)
    assert mine[2] == before[2] and mine[3] == before[3], 'the probe\'s command line or the rest of its environment is not the one of hold.py without the lines (%s, %s)' % (tag, kind)
    assert mine[4] == before[4] and len(mine[4]) >= 8, 'the probe makes a file call more, or another one, than hold.py without the lines (%s, %s): %d and %d' % (tag, kind, len(mine[4]), len(before[4]))
    assert before[0] == '1', 'hold.py without the lines hands on the mark it inherited'
    return len(mine[4])


n_calls, n_unasked, n_local = {}, 0, 0
for tag, kind, want in TRACES:
    if JOIN and ONE.get(tag, kind) != kind:           # ... and the probe of the tool the site has no sessions of is not asked, with the three lines and without
        for which in ('mine', 'before'):
            trace(tag, kind, which=which, asked=False)
        n_unasked += 1
        continue
    n = decision(tag, kind, want)
    n_local += 1 if tag.startswith('local') else 0
    if tag == 'plain':
        n_calls[kind] = n
assert n_unasked == (4 if JOIN else 0), n_unasked
assert n_local == len(LOCAL_TRACES) == 3, 'the three cases on a site of the backend local are asked on every tree: %d' % n_local
# plants at the rows of the local sites, each at the row's own first assertion
local_plants = planted(lambda: decision('local', 'claude', 'HOME', 'no_set'), 'the probe without the lines that set the mark, on the site local', 'the probe of claude on the site local: the mark is ABSENT')
local_plants += planted(lambda: decision('local', 'codex', 'ABSENT', 'no_pop'), 'the probe without the line that takes the inherited mark out, a Codex probe on the site local',
                        'the probe of codex on the site local: the mark is 1')
local_plants += planted(lambda: decision('local_off', 'claude', 'ABSENT', 'no_pop'), 'the probe without the line that takes the inherited mark out, on the site local_off',
                        'the probe of claude on the site local_off: the mark is 1')
assert local_plants == 3, local_plants
for tag, kind in (('plain', 'claude'), ('plain', 'codex'), ('on', 'claude')):      # whoever starts it has nothing under the two names: the site decides the same
    assert trace(tag, kind, inherited={})[0] == ('HOME' if (tag, kind) == ('on', 'claude') else 'ABSENT'), (tag, kind)
assert trace('plain', 'claude', inherited={})[1:] == trace('plain', 'claude', which='before', inherited={})[1:], 'the reference\'s path of the probe'


def trace_holds(tag, kind, want, which):
    got = trace(tag, kind, which=which)[0]
    assert got == want, 'the probe of %s on the site %s (%s): the mark is %s' % (kind, tag, which, got)


trace_holds('plain', 'claude', 'ABSENT', 'mine')
trace_holds('on', 'claude', 'HOME', 'mine')
n_plants += planted(lambda: trace_holds('plain', 'claude', 'ABSENT', 'no_pop'), 'the probe without the line that takes the inherited mark out', 'the mark is 1')
n_plants += planted(lambda: trace_holds('on', 'claude', 'HOME', 'no_set'), 'the probe without the lines that set the mark', 'the mark is ABSENT')
n_plants += planted(lambda: trace_holds('on', 'claude', 'HOME', 'before'), 'the probe without the three lines, on a site that names the key true', 'the mark is 1')
if JOIN:                                              # the same on the sites of one model tool, where the probe of that tool runs
    trace_holds('claude', 'claude', 'HOME', 'mine')
    trace_holds('claude_off', 'claude', 'ABSENT', 'mine')
    trace_holds('codex', 'codex', 'ABSENT', 'mine')
    n_join += planted(lambda: trace_holds('claude', 'claude', 'HOME', 'no_set'), 'a site of Claude sessions only: the probe without the lines that set the mark', 'the mark is ABSENT')
    n_join += planted(lambda: trace_holds('claude_off', 'claude', 'ABSENT', 'no_pop'), 'a site of Claude sessions only that names the key false: the probe without the line that takes the inherited mark out', 'the mark is 1')
    n_join += planted(lambda: trace_holds('codex', 'codex', 'ABSENT', 'no_pop'), 'a site of Codex sessions only: the probe without the line that takes the inherited mark out', 'the mark is 1')
    assert n_join == 8, n_join
ASKED = [(t, k) for t, k, _ in TRACES if not JOIN or ONE.get(t, k) == k]      # the cases of the decision where the probe is asked (all, on a tree without that part)
print('PROBE the hold\'s probe (node/hold.py), a request of the pool and no task. Through the real box.sh and the site\'s stand-in bubblewrap on %d made-up sites: a '
      'Claude probe\'s command line is the reference\'s with one `--setenv %s false` before its command where the site names `models.no_connectors` true or a mode '
      'of one tool, and the reference\'s, argument for argument, where the site is slurm and both and names nothing or names the key false; the same with the name '
      'true and the mark 1 in the environment of whoever started it; a Codex probe never gets it. Plants seen through the box: 2 (the line that sets the mark out; '
      'a probe that writes another string than the home it hands box.sh). The decision on %d cases, %d made-up sites: the mark is the very home the probe hands '
      'box.sh, or absent; an inherited mark is taken out; the name is not touched. Against hold.py without the three added lines: the command line and the rest of '
      'the environment are equal, and so is every file call of the probe (%d for a Claude probe, %d for a Codex probe on the site that names nothing: stat, lstat, '
      'access, open, listdir, scandir, mkdir, rename, replace, unlink): the decision reads nothing, on every site. Plants seen there: 3. On the sites of the '
      'backend local (on every tree): %d cases of these (a Claude probe on the site that names nothing: the home; a Codex probe there and a Claude probe on the '
      'site that names the key false: absent); plants seen at these rows: %d (the lines that set the mark out; the inherited mark not taken out, twice)'
      % (sum(1 for s, _ in BY_SITE if not JOIN or ONE.get(s) != 'codex'), NAME, len(ASKED), len(set(t for t, _ in ASKED)), n_calls['claude'], n_calls['codex'], n_local, local_plants))
print('PROBE on a site of one model tool: ' + (
    'NOT ON THIS TREE. node/hold.py has no statement that leaves a probe unasked, so every probe is asked on every site and the rows above are all there is'
    if not JOIN else
    'THIS TREE HAS THE PART (told by node/hold.py\'s own text: one `return` of probe() whose answer begins with `not asked`; its words are read from the tree). '
    'On the 4 made-up sites of one tool (Codex only, Claude only; each naming nothing and naming the key false), with made-up logins of the shape that part\'s own '
    'tests use. The probe of the tool the site has no sessions of: exactly the tree\'s answer, nothing started (no copy of a login, no sandbox) and nothing made '
    'in the pool, %d cases through the real probe with nothing and with the name true and the mark 1 in the environment of whoever started it, and %d cases with '
    'and without the three lines where no file call is made either. The probe of the tool the site has: a Claude probe\'s command line is the reference\'s with one '
    '`--setenv %s false` before its command on the site of Claude sessions only, and the reference\'s, argument for argument, on the one that names the key false '
    '(%d cases through the real box.sh, %s); a Codex probe on a site of Codex sessions only never gets it (%d '
    'sites); the decision, the command line, the environment and every file call against hold.py without the three lines on each of these pairs. Plants seen at '
    'these rows: %d (through the box: the line that sets the mark out; another string than the home; the mark set for every Claude probe on the site that names '
    'the key false; a probe of Claude asked all the same on a site of Codex sessions only, and one of Codex on a site of Claude sessions only. By the decision: '
    'the lines that set the mark out; the inherited mark not taken out, on a site of Claude sessions only that names the key false and on one of Codex sessions '
    'only)' % (n_one['unasked'], 2 * n_unasked, NAME, n_one['claude'], 'which is given `--tools=KIND` before the folders there' if TOOL_NAMED == {1} else
               'which is NOT given the tool there: the part this tree has does not name it to the script' if TOOL_NAMED == {0} else 'which is given the tool in some requests only: %s' % sorted(TOOL_NAMED),
               n_one['codex'], n_join)))

# ---------------------------------------------------------------- 6. whole scenes
whole = {}
for tag, cfg, stamp, on, why in SCENES:
    rc = procs[tag].wait(timeout=800)
    r, out = root / tag / 'scene', (root / (tag + '.out')).read_text(errors='replace')
    res = [json.loads(x[len('RESULT '):]) for x in out.splitlines() if x.startswith('RESULT ')]
    assert rc == 0 and res and res[-1]['rc'] == 0 and '7-film' in res[-1]['stages'], 'the scene %s did not end: rc %s\n%s' % (tag, rc, out[-3000:])
    ts = {f.stem: json.loads(f.read_text()) for f in sorted((r / 'tasks').glob('*.json'))}
    claude = [n for n, t in ts.items() if t['kind'] == 'claude']
    with_field = sorted(n for n, t in ts.items() if 'no_connectors' in t)
    log_text = (r / 'sched.log').read_text()
    said = [ln for ln in log_text.splitlines() if 'the connector switch' in ln]
    files = sorted(str(p.relative_to(r)) for p in r.rglob(FILE))
    assert claude and len(ts) > 200, (tag, len(ts))
    if why is None:                                   # the run of before the switch: nothing of it anywhere in the folder
        named = sorted(str(p.relative_to(r)) for p in r.rglob('*.json') if 'homes' not in p.parts and p.stat().st_size < 30_000_000 and 'no_connectors' in p.read_text(errors='replace'))
        assert not with_field and not said and not files and not named and 'onnector' not in out and 'onnector' not in log_text, (tag, with_field[:5], said, files, named[:5])
    else:
        assert files == [FILE] and lib.read_json(r / FILE) == dict(on=on, why=why), (tag, files, lib.read_json(r / FILE))
        assert len(said) == 1 and said[0].endswith('the connector switch (`no_connectors`) is %s: %s' % ('on' if on else 'off', why)), (tag, said)
        assert with_field == (sorted(claude) if on else []) and all(ts[n]['no_connectors'] is True for n in with_field), (tag, len(with_field), len(claude))
    whole[tag] = (len(ts), len(claude), len(with_field))
assert whole['w_both'][:2] == whole['w_local'][:2] == whole['w_off'][:2] == whole['w_true'][:2], whole
print('SCENE four whole scenes of the scheduler with stand-in sessions (%d tasks each, %d of them Claude tasks). Slurm and both, nothing named: no connectors.json '
      'anywhere in the run, no line, no .json of the run names the key. Local and both: connectors.json, one line, the field on all %d Claude tasks and on no other. '
      'Local and both with the key false: said off, no field. Slurm and both with the key true: on, the field on all %d Claude tasks'
      % (whole['w_both'][0], whole['w_both'][1], whole['w_local'][2], whole['w_true'][2]))
default_seen = [x for x in SEEN if any(x[1].startswith(str(root / t) + os.sep) for t in ('d_plain', 'd_both', 'd_null', 'fd', 'fd_scene', 'sn', 'sn_scene', 'p_pop', 'pool'))]
assert not default_seen, 'a run whose switch nothing chose named a connectors.json: %s' % default_seen[:4]
print('DEFAULT in this whole test no call (stat, lstat, access, open, rename, replace, listdir) named a connectors.json of a run whose switch nothing chose (%d such '
      'calls for the other runs)' % len(SEEN))
print('port_pm1_connectors ok')
