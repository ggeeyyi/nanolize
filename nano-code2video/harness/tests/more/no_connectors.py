# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The connector switch: run key `no_connectors`, site key `models.no_connectors`; true is ON, and a run that
names neither is the run of before the key. With it on, a Claude session of the run starts with
ENABLE_CLAUDEAI_MCP_SERVERS=false in its environment (the sandbox hands it in), so the claude.ai connectors of the
account its login belongs to are not loaded. No model session is started here: every session is a stand-in.

1. The one function, siteconf.connectors(cfg, made, site=None) -> (on, why). Its order (the config names the key;
   else, for a run not made yet, the site's value; else off), its two sentences, that it reads nothing and changes
   nothing it is given, and that `made` is not looked at. In a made run only the JSON value false turns it off.
2. A run that is not made yet: the site reader (a site file without the key is read as before; a value that is not
   true or false is refused), siteconf.connectors_new(cfg), and pool/mkrun.py, which writes the site's value into
   a config that does not name the key and nothing else. Refusals, also in a config that is handed on.
3. A start (lib.init): the switch is decided once, from the config the check of the install has just read. A run
   whose switch nothing chose says nothing, writes no connectors.json, looks for none, and no task of it has a
   field. The key true: the line, RUN/connectors.json, the field `no_connectors` on the Claude task and on no
   other. The key false: said, no field. A config changed by hand. A restart. A film hands its state to its scenes
   (lib.hand_stamp, and the place of the film driver's call by source). A run that continues a delivered scene
   (drivers/adopt.py --config) does not take the key of the run that made the scene over: it decides its own.
4. The node: the node agent's own `launch` gives the task its environment (the task's command is a stand-in that
   prints it). The agent does not set the name itself: it sets the harness's own mark, C2V_NO_CONNECTORS, to the
   session home it hands box.sh, for a Claude task that carries the field and for no other, and takes a mark it
   inherited out. For every such task its real box command line, started with that mark, hands the name in.
5. The sandbox: node/box.sh and node/box2.sh with the site's stand-in bubblewrap. The name is handed in, as the
   fixed `false`, only when the mark names the session home the script was given (however it is spelled). A
   variable of the name in the caller's own environment is never read: with it set to anything, or with a mark
   that is not that home, the command line is the one of the script without the added line.
6. The hold's probe (node/hold.py), a Claude request of the pool that belongs to no run, run for real with a
   made-up site: it sets the mark where the site names the key true and nowhere else; a Codex probe never.
Each part has a plant: the thing it holds is taken out, and the row must see it."""
import os
import sys
NAME = 'ENABLE_CLAUDEAI_MCP_SERVERS'
MARK = 'C2V_NO_CONNECTORS'                            # the harness's own mark: box.sh hands NAME=false in only by it, and only when it names the session's home
os.environ['PILOT_NODE_NAME'] = 'nodeA-101'
for k in ('PILOT_NO_HOST', 'PILOT_FARM_ONLY', 'PILOT_FAKE'):
    os.environ.pop(k, None)
os.environ[NAME] = 'true'                             # what whoever starts a node has in its own environment is not what a task gets
os.environ[MARK] = '1'                                # ... and not the mark either
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'tests' / 'core'))
from fixture import *
import c2vtree  # noqa: E402,F401
import builtins
import copy
import io
import re
import time
import homes
import hold
import siteconf
import _site_made  # noqa: E402

py = sys.executable
root = root.resolve()
lib.pace = lambda *a, **kw: None
lib._beat = lambda: None                              # no heartbeat thread in a test
LOG = []
lib.log = lambda *a: LOG.append(' '.join(str(x) for x in a))
W_CFG = 'the config of the run says `no_connectors`: %s'
W_SITE = 'the site file says `models.no_connectors`: %s, and a run made here gets that in its config'
FILE = 'connectors.json'
assert siteconf.CONNECTORS == FILE and siteconf.SWITCHES == ('models.no_connectors',)
T, F, N = dict(no_connectors=True), dict(no_connectors=False), dict(no_connectors=None)
n_plants = 0

# Every file this process opens is written down (an audit hook: it sees open() however it is called); MINE: the test's own looks are not counted.
OPENS, MINE = [], [0]


def _hook(event, args):
    if event == 'open' and not MINE[0] and args and isinstance(args[0], (str, bytes, os.PathLike)):
        OPENS.append(os.fsdecode(args[0]))


sys.addaudithook(_hook)
SEEN = []                                             # calls of os that name a connectors.json


def _watch(mod, name):
    real = getattr(mod, name)

    def call(*a, **kw):
        for x in list(a) + list(kw.values()):
            if not MINE[0] and isinstance(x, (str, bytes, os.PathLike)) and os.path.basename(os.fsdecode(x)) == FILE:
                SEEN.append((name, os.fsdecode(x)))
        return real(*a, **kw)
    setattr(mod, name, call)


for _n in ('stat', 'lstat', 'access', 'open', 'replace', 'rename', 'listdir'):
    _watch(os, _n)
_watch(builtins, 'open')
_watch(io, 'open')


def exists(p):
    """This test's own look at a file: not one of the calls it counts."""
    MINE[0] += 1
    try:
        return os.path.lexists(p)
    finally:
        MINE[0] -= 1


def named(r):
    """What this process did to a connectors.json of the run r: the calls of os that name one, and the opens."""
    return [x for x in SEEN if x[1].startswith(str(r) + os.sep)] + [p for p in OPENS if os.path.basename(p) == FILE and p.startswith(str(r) + os.sep)]


def planted(fn, what, word):
    """A plant: fn() holds a row against a tree whose line was taken out, and must fail there (word: of that row's own sentence)."""
    try:
        fn()
    except AssertionError as exc:
        assert word in str(exc), 'the plant (%s) fails at another place: %s' % (what, str(exc)[:400])
        return 1
    raise AssertionError('the plant is not seen: %s' % what)


code_of = lambda text: '\n'.join(ln.split('#')[0].rstrip() for ln in text.splitlines())      # noqa: E731

# ---------------------------------------------------------------- 1. the one function


class NoRead:
    """While it is on, no file is opened and no folder is asked about."""
    NAMES = ('stat', 'lstat', 'access', 'open', 'listdir', 'scandir')

    def __enter__(self):
        self.real = [(os, n, getattr(os, n)) for n in self.NAMES] + [(builtins, 'open', builtins.open), (io, 'open', io.open)]
        self.at = len(OPENS)

        def no(*a, **kw):
            raise AssertionError('siteconf.connectors read something: %r' % (a,))
        for mod, n, _ in self.real:
            setattr(mod, n, no)

    def __exit__(self, *exc):
        for mod, n, real in self.real:
            setattr(mod, n, real)
        assert OPENS[self.at:] == [], 'siteconf.connectors opened %s' % OPENS[self.at:]


# (cfg, the site's value or nothing) -> the answer. `made`, the second argument, is not looked at: every row is asked with each of STAMPS.
STAMPS = (None, {}, dict(backend='slurm', models='both'), dict(backend='local', models='both'), dict(backend='slurm', models='codex'), dict(backend='local', models='claude'), 'x')
TABLE = [(({},), (False, None)), ((None,), (False, None)), ((dict(frames=9),), (False, None)), ((N,), (False, None)),
         ((T,), (True, W_CFG % 'true')), ((F,), (False, W_CFG % 'false')),
         # a run that is not made yet: the site's value, under the config's
         (({}, True), (True, W_SITE % 'true')), (({}, False), (False, W_SITE % 'false')), ((None, True), (True, W_SITE % 'true')),
         ((T, False), (True, W_CFG % 'true')), ((F, True), (False, W_CFG % 'false')), ((N, True), (True, W_SITE % 'true')), ((N, False), (False, W_SITE % 'false'))]
HAND = ('false', 'no', 'off', 0, 0.0, 1, 'true', [], {})        # a config changed by hand: none of these is the JSON value false
TABLE += [((dict(no_connectors=v),), (True, W_CFG % json.dumps(v))) for v in HAND]


def table_row(fn):
    with NoRead():
        for args, want in TABLE:
            for made in STAMPS:
                call = (args[0], made) + args[1:]
                before = copy.deepcopy(call)
                got = fn(*call)
                assert got == want and type(got[0]) is bool, 'siteconf.connectors%r answers %r, not %r' % (call, got, want)
                assert call == before, 'siteconf.connectors changed what it was given: %s' % (call,)


table_row(siteconf.connectors)
src_site = (tree / 'siteconf.py').read_text()


def function_with(old, new):
    """(plant) siteconf.connectors with one line changed."""
    assert src_site.count(old) == 1, old
    ns = {'__file__': str(tree / 'siteconf.py'), '__name__': 'siteconf_planted'}
    exec(compile(src_site.replace(old, new), str(tree / 'siteconf.py'), 'exec'), ns)
    return ns['connectors']


n_plants += planted(lambda: table_row(function_with('    if site is not None:\n', '    if False:\n')), 'the function without the site\'s value', "siteconf.connectors({}, None, True) answers (False, None)")
n_plants += planted(lambda: table_row(function_with('        return named is not False, ', '        return bool(named), ')), 'a function that takes every false-like value as off', 'siteconf.connectors({\'no_connectors\': 0}, None) answers (False, ')
n_plants += planted(lambda: table_row(function_with('    return False, None\n\n\ndef connectors_new', '    return bool(made), None\n\n\ndef connectors_new')), 'a function that looks at `made`',
                    "siteconf.connectors({}, {'backend': 'slurm', 'models': 'both'}) answers (True, None)")
print('FUNCTION siteconf.connectors(cfg, made, site=None): %d cases, each with %d values of `made` (not looked at: the answers are the same), nothing read, nothing changed. Off with no '
      'reason for a run that names nothing; the key both ways; a site value under the config\'s; in a made run only the JSON false is off (%d hand-made values are on). Plants seen: %d'
      % (len(TABLE), len(STAMPS), len(HAND), n_plants))

# ---------------------------------------------------------------- 2. a run that is not made yet
SITES, PATHS = {}, {}


def site_file(tag, **change):
    """A made-up site file (tests/more/_site_made.py); `switch` absent: the key is not named."""
    folder = root / ('site_' + tag)
    path, site = _site_made.write(folder, siteconf.KINDS)
    if 'switch' in change:
        site = dict(site, models=dict(site['models'], no_connectors=change['switch']))
    path.write_text(json.dumps(site, indent=1))
    (folder / 'made-logins' / 'codex' / 'auth.json').write_text(json.dumps(dict(tokens=dict(refresh_token='made-up'))))      # (a made-up file: what a Codex probe copies)
    SITES[tag], PATHS[tag] = dict(os.environ, **{siteconf.ENV: str(path)}), path
    return path


site_file('plain')
site_file('on', switch=True)
site_file('off', switch=False)
site_file('null', switch=None)
ASK = ('import json, sys\nsys.path.insert(0, sys.argv[1])\nimport siteconf\nout = []\nfor c in json.loads(sys.argv[2]):\n    try:\n        out.append(siteconf.connectors_new(c))\n'
       '    except SystemExit as e:\n        out.append(["STOP", str(e)])\nprint(json.dumps(out))\n')
ASK_PLANTED = ('import json, sys\nsys.path.insert(0, sys.argv[1])\nimport siteconf\nold, new = json.loads(sys.argv[3])\nsrc = open(siteconf.__file__).read()\nassert src.count(old) == 1\n'
               'exec(compile(src.replace(old, new), siteconf.__file__, "exec"), siteconf.__dict__)\nout = []\nfor c in json.loads(sys.argv[2]):\n    try:\n'
               '        out.append(siteconf.connectors_new(c))\n    except SystemExit as e:\n        out.append(["STOP", str(e)])\nprint(json.dumps(out))\n')
NO_SITE = ('    has = site().no_connectors\n', '    has = None\n')      # (plant) connectors_new() that does not hand on what the site names


def new(tag, *cfgs, plant=None):
    p = subprocess.run([py, '-c', ASK, str(tree), json.dumps(cfgs)] if plant is None else [py, '-c', ASK_PLANTED, str(tree), json.dumps(cfgs), json.dumps(plant)],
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
lines = [ln for ln in src_site.splitlines(True) if 'switches' in ln]
assert len(lines) == 6, lines                         # the reader's added lines: taken out, null dropped, the loop (three lines), put back
ref = {'__file__': str(tree / 'siteconf.py'), '__name__': 'siteconf_before'}
before_src = src_site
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

# siteconf.connectors_new(cfg): (what mkrun.py writes, on, why)
NEW = [('plain', {}, (None, False, None)), ('plain', N, (None, False, None)), ('plain', T, (None, True, W_CFG % 'true')), ('plain', F, (None, False, W_CFG % 'false')),
       ('null', {}, (None, False, None)), ('null', T, (None, True, W_CFG % 'true')),
       ('on', {}, (True, True, W_SITE % 'true')), ('on', N, (True, True, W_SITE % 'true')), ('on', F, (None, False, W_CFG % 'false')), ('on', T, (None, True, W_CFG % 'true')),
       ('off', {}, (False, False, W_SITE % 'false')), ('off', dict(frames=9), (False, False, W_SITE % 'false')), ('off', T, (None, True, W_CFG % 'true'))]


def new_rows(tag, plant=None):
    """The rows of one site: what siteconf.connectors_new answers, in a process whose site file is the made-up one `tag`, for each config of NEW on that site."""
    rows = [(c, w) for t, c, w in NEW if t == tag]
    got = new(tag, *[c for c, _ in rows], plant=plant)
    for (c, w), g in zip(rows, got):
        assert g == w, ('site %s, config %s' % (tag, json.dumps(c)), g, w)
    return len(rows)


assert sum(new_rows(tag) for tag in ('plain', 'null', 'on', 'off')) == len(NEW)
new_plants = planted(lambda: new_rows('off', NO_SITE), 'a siteconf.py whose connectors_new() does not hand on what the site names, on the site off', "'site off, config {}', (None, False, None)")
new_plants += planted(lambda: new_rows('on', NO_SITE), 'the same, on the site on', "'site on, config {}', (None, False, None)")
BAD = ('yes', 'true', 'false', 0, 1, [], {})
bad_cfgs = [dict(no_connectors=v) for v in BAD] + [dict(scene_cfg=dict(no_connectors='no')), dict(graphic_cfg=dict(no_connectors=1)),
                                                   dict(graphic_cfg=dict(scene_cfg=dict(no_connectors='off'))), dict(no_connectors=True, scene_cfg=dict(no_connectors=0))]
where = ['no_connectors'] * len(BAD) + ['scene_cfg.no_connectors', 'graphic_cfg.no_connectors', 'graphic_cfg.scene_cfg.no_connectors', 'scene_cfg.no_connectors']
for c, w, g in zip(bad_cfgs, where, new('plain', *bad_cfgs)):
    assert g[0] == 'STOP' and 'the config key `%s` must be true or false' % w in g[1], (c, g)
assert new('plain', dict(scene_cfg=dict(no_connectors=False), graphic_cfg=dict(scene_cfg=dict(no_connectors=None)))) == [(None, False, None)], 'a handed config may name true, false or null'
print('NEW siteconf.connectors_new(cfg) for a run made now: %d cases on 4 site files (the config over the site; nothing named: nothing written, off, no reason); %d configs whose value '
      'is not true or false, at any depth, are refused in one sentence that names the key. Plants seen: %d' % (len(NEW), len(bad_cfgs), new_plants))
n_plants += new_plants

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
        ('off', {}, F), ('off', dict(frames=9, no_connectors=True), None)]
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


def mk(name, cfg):
    r = root / name
    for d in ('q/done', 'q/run', 'q/todo', 's', 'hand', 'lease', 'tasks', 'stage', 'set', 'reports'):
        (r / d).mkdir(parents=True)
    write(r / 'config.json', cfg)
    for p in ('hi', 'med'):
        for i in range(6):
            homes.write_home(r / 'homes' / p / ('%03d' % i), b'{}', homes.TOML % ('stand-in-' + p, 'low'))
    pin(r)
    RUNS[name] = r
    return r


START = []                                            # of the last start: [the opens of the run's config.json, the opens of any connectors.json]


def start(r):
    """A new process starts on the run, as a scheduler does: lib.init. Returns the lines it said about the switch."""
    lib.C.CFG = None
    for x in (lib.C.SUB, lib.C.SAME, lib.C.CTL):
        x.clear()
    lib._SWITCH.clear()
    del LOG[:]
    at = len(OPENS)
    lib.init(r)
    START[:] = [[p for p in OPENS[at:] if p == str(r / 'config.json')], [p for p in OPENS[at:] if os.path.basename(p) == FILE]]
    return [ln for ln in LOG if 'onnector' in ln]


PRINT = 'echo "switch=[${%s-unset}] name=[${%s-unset}]"' % (MARK, NAME)
MIN = 60                                              # the minutes of every task queued here: the node starts them long after they were queued, and leaves a task whose time is over
KINDS = ['claude', 'codex', 'cmd']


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


def held(tag, cfg, on, why):
    """The row of one run: what it says at its start, its file, and which of its tasks carry the field."""
    r = mk(tag, cfg)
    said = start(r)
    assert lib.connectors() == (on, why), (tag, lib.connectors())
    assert len(START[0]) == 1, 'the start of %s opened its config.json %d times: once, by the check of the install, is the start of before the key' % (tag, len(START[0]))
    if why is None:
        assert said == [] and not exists(r / FILE) and not named(r) and START[1] == [], (tag, said, named(r)[-3:])
    else:
        assert said == ['the connector switch (`no_connectors`) is %s: %s' % ('on' if on else 'off', why)], (tag, said)
        assert (r / FILE).read_text() == json.dumps(dict(on=on, why=why), indent=1, ensure_ascii=False), (tag, (r / FILE).read_text())
        assert not [p.name for p in r.iterdir() if p.name.startswith('.' + FILE)], 'a part of the file is left'
    got = tasks(tag)
    assert [got[tag + s]['kind'] for s in ('_c', '_x', '_k')] == KINDS, (tag, [t['kind'] for t in got.values()])
    for nm, t in got.items():
        want = on and t['kind'] == 'claude'
        assert ('no_connectors' in t) == want and t.get('no_connectors') == (True if want else None), \
            '%s (%s) of the run %s: `no_connectors` is %r' % (nm, t['kind'], tag, t.get('no_connectors', 'absent'))
    if why is None:
        assert not named(r) and not exists(r / FILE), 'a run whose switch nothing chose looked for, or wrote, a connectors.json'
    return got


held('d_plain', dict(frames=9), False, None)
held('d_null', dict(frames=9, no_connectors=None), False, None)
held('e_true', dict(frames=9, no_connectors=True), True, W_CFG % 'true')
held('e_false', dict(frames=9, no_connectors=False), False, W_CFG % 'false')
for i, v in enumerate(HAND[:5]):                      # a config changed by hand after the run was made (the pin is the changed config's)
    held('h%d' % i, dict(frames=9, no_connectors=v), True, W_CFG % json.dumps(v))
print('START lib.init decides once, and opens the run\'s config.json once (the check of the install), as before the key. Nothing chose (no key, or null): nothing said, no '
      'connectors.json, no call that names one, no field on any task. The key true: the line, RUN/connectors.json with the function\'s words, the field on the Claude task and on '
      'no Codex or code task. The key false: off and said, no field. A config changed by hand (%s): on' % ', '.join(json.dumps(v) for v in HAND[:5]))

# decided at the start from the config in hand, and kept: no read for it, no site asked, the same answer for the life of the process
r = mk('kept', dict(frames=9, no_connectors=True))
real_site, real_read = siteconf.site, lib.read_json
opened = []
lib.read_json = lambda p, *a, **kw: (opened.append(str(p)), real_read(p, *a, **kw))[1]
siteconf.site = lambda *a, **kw: (_ for _ in ()).throw(AssertionError('a made run asked the site file about the switch'))
try:
    lib.C.CFG = None
    lib._SWITCH.clear()
    lib.C.RUN = r
    at = len(OPENS)
    lib.release.verify(r)
    lib.connectors(lib.release.READ[1] if lib.release.READ[0] == r else None)      # (as lib.init does it)
    assert lib._SWITCH == {str(r): (True, W_CFG % 'true')} and lib.C.CFG is None, 'the start decided from a config of its own reading'
    assert not [p for p in opened if p.endswith('config.json')] and [p for p in OPENS[at:] if p.endswith('config.json')] == [str(r / 'config.json')], \
        'the start read a config.json for the switch: %s' % opened
    write(r / 'config.json', dict(frames=9, no_connectors=False))      # the folder changes under a living process: its answer stands
    assert lib.connectors() == (True, W_CFG % 'true')
finally:
    siteconf.site, lib.read_json = real_site, real_read
write(r / 'config.json', dict(frames=9, no_connectors=True))
src_lib = c2vtree.find('lib.py', tree).read_text()
INIT = '    release.verify(C.RUN)\n    connectors(release.READ[1] if release.READ[0] == C.RUN else None)\n'
assert code_of(src_lib).count(INIT) == 1 and code_of(src_lib).index(INIT) > code_of(src_lib).index('def init(run, term=None):'), 'lib.init decides right after the check of the install, from what it read'
assert src_lib.count('siteconf.connectors(') == 1 and src_lib.index('    say_connectors()') > src_lib.index("    log('scheduler %s, term %d"), 'lib asks the one function once, and says it at the end of init'

# a restart: the same decision leaves the file; another one replaces it whole
r = RUNS['e_true']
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
kept_t, new_t = lib.read_json(r / 'tasks' / 'e_true_c.json'), lib.read_json(r / 'tasks' / 'late_c.json')
assert kept_t.get('no_connectors') is True and 'no_connectors' not in new_t, 'a task handed out keeps what it had; a new one gets the new decision'
lib.submit('e_true_c', Path(kept_t['dir']), kind='claude', ngpu=0, minutes=MIN)      # replay: the question is the one it was
assert lib.read_json(r / 'tasks' / 'e_true_c.json') == kept_t
write(r / 'config.json', dict(lib.read_json(r / 'config.json'), no_connectors=True))      # (and back, for the rows of the node below: its Claude task carries the field)
(r / 'release.sha256').unlink()
pin(r)
assert start(r) == ['the connector switch (`no_connectors`) is on: ' + W_CFG % 'true']

# the words everywhere are the function's: another function, other words in the line, the file and the answer
real_c = siteconf.connectors
siteconf.connectors = lambda cfg, made, site=None: (True, 'PLANT WORDS')
try:
    r = mk('words', dict(frames=9))
    assert start(r) == ['the connector switch (`no_connectors`) is on: PLANT WORDS'] and lib.read_json(r / FILE) == dict(on=True, why='PLANT WORDS') and lib.connectors() == (True, 'PLANT WORDS')
    assert tasks('words')['words_c'].get('no_connectors') is True
finally:
    siteconf.connectors = real_c
# plants: the decision out of lib.submit (no task gets the field); the saying out of lib.init (no line, no file); the deciding line out of lib.init; a check of the install that does not keep what it read
real_conn, real_say, real_verify = lib.connectors, lib.say_connectors, lib.release.verify
caller = lambda: sys._getframe(2).f_code.co_name      # noqa: E731
lib.connectors = lambda *a, **kw: (False, None) if caller() == 'submit' else real_conn(*a, **kw)
try:
    kept_plants = planted(lambda: held('p_submit', dict(frames=9, no_connectors=True), True, W_CFG % 'true'), 'lib.submit without the decision', '`no_connectors` is')
finally:
    lib.connectors = real_conn
lib.say_connectors = lambda: None
try:
    kept_plants += planted(lambda: held('p_say', dict(frames=9, no_connectors=True), True, W_CFG % 'true'), 'lib.init without say_connectors', "'p_say', []")
finally:
    lib.say_connectors = real_say
lib.connectors = lambda *a, **kw: (False, None) if caller() == 'init' else real_conn(*a, **kw)
try:
    kept_plants += planted(lambda: held('p_init', dict(frames=9, no_connectors=True), True, W_CFG % 'true'), 'lib.init without its deciding line', "'p_init', (False, None)")
finally:
    lib.connectors = real_conn


def forgets(run, *a, **kw):
    out = real_verify(run, *a, **kw)
    lib.release.READ[:] = None, None
    return out


lib.release.verify = forgets
try:
    kept_plants += planted(lambda: held('p_read', dict(frames=9, no_connectors=True), True, W_CFG % 'true'), 'a check of the install that does not keep the config it read', "'p_read', (False, None)")
finally:
    lib.release.verify = real_verify
print('KEPT the start decides from the config the check of the install has just read (no config.json read for it, no site file asked) and keeps the answer; a restart '
      'that decides the same leaves connectors.json (same inode and time), another decision replaces it by a rename; a task handed out keeps its field and its question. '
      'The line, the file and lib.connectors() carry the words of siteconf.connectors and no others (another function in its place: its words everywhere). Plants seen: %d' % kept_plants)
n_plants += kept_plants

# a film hands its state to its scenes (lib.hand_stamp, called by drivers/film.py where it writes a scene's config)
src_film = c2vtree.find('film.py', tree).read_text()
PLACE = "            lib.release.verify(run, cfg)\n            lib.hand_stamp(run, cfg, CFG)\n            write_json(run / 'config.json', cfg)\n"
assert src_film.count('hand_stamp') == 1 and code_of(src_film).count(PLACE) == 1, 'drivers/film.py hands the switch on once, right before it writes the config of a scene it makes'


def hand_row(tag, scene_cfg, want, own=None, by_init=True):
    """The film `tag` (a run of this test) makes a scene: what lib.hand_stamp leaves in the config it is given. Nothing is opened, and nothing is made at the scene's place."""
    r = RUNS[tag]
    if by_init:
        start(r)
    else:                                             # a driver that binds its run by hand: lib holds no config and has decided nothing
        lib.C.RUN, lib.C.CFG = r, None
        lib._SWITCH.clear()
    scene = root / ('scene_of_' + tag)
    got = None if scene_cfg is None else dict(scene_cfg)
    at, seen = len(OPENS), len(SEEN)
    lib.hand_stamp(scene, got, own)
    assert got == want and (got is None or list(got) == list(want)), 'the film %s (%s) hands %r to a scene whose config was %r' % (tag, 'started by lib.init' if by_init else 'bound by hand, its own config %r' % (own,), got, scene_cfg)
    assert OPENS[at:] == [] and SEEN[seen:] == [] and not exists(scene), 'lib.hand_stamp opened %s' % OPENS[at:]


FILMS = [('d_plain', {}, {}), ('d_plain', dict(frames=9, no_connectors=True), dict(frames=9, no_connectors=True)), ('d_null', {}, {}), ('d_plain', None, None),
         ('e_true', {}, T), ('e_true', dict(frames=9), dict(frames=9, no_connectors=True)), ('e_true', dict(no_connectors=False, frames=9), dict(no_connectors=True, frames=9)), ('e_true', None, None),
         ('e_false', {}, F), ('e_false', dict(no_connectors=True), F), ('h0', dict(frames=9), dict(frames=9, no_connectors=True))]
for tag, scene_cfg, want in FILMS:
    hand_row(tag, scene_cfg, want)
BY_HAND = [('d_plain', {}, {}, None), ('d_plain', {}, {}, dict(frames=9)), ('d_plain', {}, T, dict(frames=9, no_connectors=True)), ('d_plain', dict(frames=9), dict(frames=9, no_connectors=False), F)]
for tag, scene_cfg, want, own in BY_HAND:
    hand_row(tag, scene_cfg, want, own=own, by_init=False)
lib.connectors = lambda *a, **kw: (False, None) if caller() == 'hand_stamp' else real_conn(*a, **kw)
try:
    film_plants = planted(lambda: hand_row('e_true', {}, T), 'a film that does not hand its switch on', 'the film e_true (started by lib.init) hands {}')
finally:
    lib.connectors = real_conn
print('FILM lib.hand_stamp(scene_run, scene_cfg, own_cfg): %d rows of a film started by lib.init (a film whose switch nothing chose writes nothing, also into a scene config '
      'that names the key from another hand; a film whose key says true or false writes that state, over what stood there) and %d of a driver that binds its run by hand (decided '
      'from the film\'s own config, where it is given). Nothing is opened. drivers/film.py calls it once, between the check of the scene and the writing of its config (by source; '
      'no film is run here). Plant seen: %d' % (len(FILMS), len(BY_HAND), film_plants))
n_plants += film_plants

# a run that continues a delivered scene (drivers/adopt.py --config DELIVERED [JSON]: the config a person hands mkrun.py). The key of the run that made the
# scene is not taken over, whatever it says, and is named among what stayed behind; the run that continues the scene decides its own, as any run made now
ADOPT_PY = str(c2vtree.find('adopt.py', tree))
PLANT_ADOPT = ('import sys\nsys.argv = sys.argv[1:]\nsrc = open(sys.argv[0]).read()\nold = "CREW += (\'no_connectors\',)"\nassert src.count(old) == 1\n'
               'exec(compile(src.replace(old, "pass"), sys.argv[0], "exec"), {"__file__": sys.argv[0], "__name__": "__main__"})\n')
BEHIND = 'not taken over from the delivered config: '
ABSENT = 'absent'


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
CONTINUED = [('c_true', dict(frames=9, no_connectors=True), None, ABSENT, True), ('c_false', dict(frames=9, no_connectors=False), None, ABSENT, True),
             ('c_null', dict(frames=9, no_connectors=None), None, ABSENT, True), ('c_none', dict(frames=9), None, ABSENT, False),
             ('c_own_t', dict(frames=9, no_connectors=False), T, True, True), ('c_own_f', dict(frames=9, no_connectors=True), F, False, True),
             ('c_own', dict(frames=9), T, True, False)]
# a run made now from such a config, on each site: (what mkrun.py writes, on, why). ABSENT: as a config that names nothing (the rows of NEW above)
MADE_NOW = {ABSENT: dict(plain=(None, False, None), on=(True, True, W_SITE % 'true'), off=(False, False, W_SITE % 'false')),
            True: dict.fromkeys(('plain', 'on', 'off'), (None, True, W_CFG % 'true')), False: dict.fromkeys(('plain', 'on', 'off'), (None, False, W_CFG % 'false'))}


def continued_row(tag, old_cfg, own, key, left, plant=False):
    """One delivered scene: what the run that continues it has under the key, what is named as left behind, and how a run made from that config is decided on each site."""
    got, behind = continued(tag, old_cfg, own, plant)
    has = got.get('no_connectors', ABSENT)
    assert has == key and type(has) is type(key), 'the run that continues the scene %s (its config: %s; the new run\'s own: %s) has `no_connectors` %r in its config, not %r' \
        % (tag, json.dumps(old_cfg), json.dumps(own), has, key)
    assert behind == (['no_connectors'] if left else []), 'the scene %s (its config: %s): named as not taken over: %s' % (tag, json.dumps(old_cfg), behind)
    for site, want in sorted(MADE_NOW[key].items()):
        made = new(site, got)
        assert made == [want], 'the run that continues the scene %s, made now on the site %s, is decided %s, not %s' % (tag, site, made, want)
    return 1


assert sum(continued_row(*row) for row in CONTINUED) == len(CONTINUED)
adopt_plants = planted(lambda: continued_row('p_adopt', dict(frames=9, no_connectors=True), None, ABSENT, True, plant=True),
                       'drivers/adopt.py without its line: the run that continues a scene takes the key of the run that made it over', 'has `no_connectors` True in its config')
print('ADOPT drivers/adopt.py --config, %d delivered scenes: the key of the run that made the scene (true, false, null) is not in the config of the run that continues it '
      'and is named as not taken over; of a scene without the key nothing is said; the new run\'s own JSON stands. A run made now from that config on the sites plain, on '
      'and off is decided as any run made there (siteconf.connectors_new). Plant seen: %d' % (len(CONTINUED), adopt_plants))
n_plants += adopt_plants

# ---------------------------------------------------------------- 4. the node
AGENT = c2vtree.find('agent.py', tree)
POP = "    env.pop('%s', None)" % MARK
SET = "        env['%s'] = str(d / 'home')" % MARK
src_ag = AGENT.read_text()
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
    """Everything queued in the run r, started by the node's own launch: {task: the line it printed}. The node's claim is asked ONCE and takes every queued task
    whose time is not over. Then the end of each process it started is waited for (a shell that prints one line), and nothing else."""
    (root / 'runs.txt').write_text(str(r) + '\n')
    hold._cache.clear()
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
    left = sorted(os.listdir(r / 'q' / 'todo'))
    assert not left, 'the node did not start %s of %s' % (left, r.name)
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


def node_row(r, ag=None):
    """The tasks of the run r as the node starts them. A task has the mark exactly when its record is a Claude task with the field, and then the mark is the home
    the agent hands box.sh; every other task has none, although the agent itself has one. The name the agent was started with is left as it came. And for every
    Claude task with the field: its real box command line, started with the mark the agent gave it, hands the name in as `false`."""
    got = launched(r, ag or agent_head())
    assert got, r.name
    for nm, line in got.items():
        t = lib.read_json(r / 'tasks' / (nm + '.json'))
        on = t['kind'] == 'claude' and bool(t.get('no_connectors'))
        want = 'switch=[%s] name=[true]' % (str(Path(t['dir']) / 'home') if on else 'unset')
        assert line == want, 'the task %s (%s, field %r) of the run %s got %s' % (nm, t['kind'], t.get('no_connectors', 'absent'), r.name, line)
        if on:
            mark = line[len('switch=['):line.index('] name=[')]
            args, plain = boxed(t, mark), boxed(t, None)
            assert args == plain[:-2] + HANDED + plain[-2:] and NAME not in plain, 'the box of the task %s, started with the mark the agent gave it, does not hand the name in: %s' % (nm, args[-6:])
    return got


assert os.environ[NAME] == 'true' and os.environ[MARK] == '1'
count = dict(on=0, off=0)
NODE = ['d_plain', 'd_null', 'e_true', 'e_false', 'h0', 'h3']
for tag in NODE:
    for line in node_row(RUNS[tag]).values():
        count['off' if line.startswith('switch=[unset]') else 'on'] += 1
assert count == dict(on=3, off=16), count             # e_true, h0, h3: their Claude task; e_true also holds the Claude task queued after its restart as off (late_c)
d_plain = {nm: lib.read_json(RUNS['d_plain'] / 'tasks' / (nm + '.json')) for nm in ('d_plain_c', 'd_plain_x', 'd_plain_k')}
assert not [t for t in d_plain.values() if 'no_connectors' in t]


def node_plant(tag, edit):
    held(tag, dict(frames=9, no_connectors=True), True, W_CFG % 'true')
    node_row(RUNS[tag], agent_head(edit))


node_plants = planted(lambda: node_plant('p_set', lambda s: s.replace(SET, '        pass')), 'the node agent without the line that sets the mark', 'of the run p_set got switch=[unset]')
node_plants += planted(lambda: node_plant('p_pop', lambda s: s.replace(POP, '    pass')), 'the node agent without the line that takes an inherited mark out', 'of the run p_pop got switch=[1]')
node_plants += planted(lambda: node_plant('p_any', lambda s: s.replace("    if task['kind'] == 'claude' and task.get('no_connectors'):", "    if task.get('no_connectors') or True:")),
                       'a node agent that sets the mark for every task', 'of the run p_any got switch=[/')
print('NODE the node agent\'s own launch, %d runs, the agent itself started with %s=true and %s=1. %d Claude tasks that carry the field: the mark is the session home the agent '
      'hands box.sh, and their real box command line, started with that mark, hands `%s false` in. %d other tasks (Claude without the field, Codex, code): no mark, and the name '
      'is left as it came. Plants seen: %d' % (len(NODE), NAME, MARK, count['on'], NAME, count['off'], node_plants))
n_plants += node_plants

# ---------------------------------------------------------------- 5. the sandbox
LINE = '[ -z "${%s:-}" ] || [ "$(readlink -f -- "$%s" 2>/dev/null || true)" != "$CH" ] || args+=(--setenv %s false)' % (MARK, MARK, NAME)
OLD_LINE = '[ -z "${%s:-}" ] || args+=(--setenv %s "$%s")' % (NAME, NAME, NAME)      # (plant) a line that reads the caller's own variable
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


n_box, n_args, box_plants = 0, {}, 0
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
    box_plants += planted(lambda: box_row(name, old, w, base, 'the name true', {NAME: 'true'}), 'a line that reads the caller\'s own variable', 'the name true: the command line is not the reference\'s')
    box_plants += planted(lambda: box_row(name, plain, w, base, 'the mark 1', {MARK: '1'}), 'a mark that names no session', 'the mark 1: the command line is not the reference\'s')
    box_plants += planted(lambda: box_row(name, before, w, base, 'the mark as given', {MARK: '@W@/home'}, on=True), 'the script without the line', 'with the name handed in as false')
assert n_args['node/box.sh', 0] == n_args['node/box.sh', 1] + 3 and n_args['node/box2.sh', 0] == n_args['node/box2.sh', 1], 'the two forms: node/box.sh shows a library that is there with three arguments: %s' % n_args
print('BOX node/box.sh and node/box2.sh, the site\'s stand-in bubblewrap, in two forms (BOX_ASSETS names a library that is there: %d and %d arguments; it names a place '
      'without one: %d and %d), the same BOX_ASSETS on both sides of every comparison. '
      % (n_args['node/box.sh', 0], n_args['node/box2.sh', 0], n_args['node/box.sh', 1], n_args['node/box2.sh', 1])
      + 'In each form %d calls each against the script without the added line (the script of before the switch): with %s in the caller\'s environment (true, false, rubbish, '
      'empty), or the mark set to something that is not the session home the script was given (1, true, false, rubbish, empty, -n, another folder, the work folder, a folder '
      'that is not there), the command line is the reference\'s, argument for argument. With the mark naming that home, however it is spelled (%d spellings): one `--setenv %s '
      'false` more, before the command, also when the caller\'s own %s says true or rubbish. Plants seen: %d (in each form and script: a line that reads the caller\'s variable; '
      'a mark that names no session; the line out)' % (len(OFF) + len(ON), NAME, len(ON), NAME, NAME, box_plants))
assert n_box == 4 * (len(OFF) + len(ON)) and box_plants == 12
n_plants += box_plants
ASSETS[0] = LIB_AS

# ---------------------------------------------------------------- 6. the hold's probe
src_hold = c2vtree.find('hold.py', tree).read_text()
H_POP = "            env.pop('%s', None)" % MARK
H_IF = "            if kind == 'claude' and siteconf.connectors({}, None, SITE.no_connectors)[0]:"
H_SET = "                env['%s'] = str(d / 'home')" % MARK
assert src_hold.count(H_POP) == 1 and src_hold.count(H_IF) == 1 and src_hold.count(H_SET) == 1 and src_hold.count(MARK) == 2 and NAME not in code_of(src_hold), 'node/hold.py: the three lines'
assert code_of(src_hold[src_hold.index(H_POP):src_hold.index(H_SET) + len(H_SET)]) == '\n'.join((H_POP, H_IF, H_SET)), 'the three lines stand together'
assert "        box = [str(c2vtree.find('box.sh')), str(d / 'work'), str(d / 'home'), str(d / 'cache')]" in src_hold, 'the home the probe hands box.sh is the string it writes into the mark'
PROBE = r"""
import json, os, subprocess, sys
sys.path.insert(0, sys.argv[1])
import c2vtree
pool, kind, plant = sys.argv[2], sys.argv[3], sys.argv[4]
path = str(c2vtree.find('hold.py'))
src = open(path).read()
POP = "            env.pop('C2V_NO_CONNECTORS', None)"
SET = "                env['C2V_NO_CONNECTORS'] = str(d / 'home')"
IF = "            if kind == 'claude' and siteconf.connectors({}, None, SITE.no_connectors)[0]:"
assert src.count(SET) == 1 and src.count(IF) == 1 and src.count(POP) == 1
if plant == 'no_set':                                # (plant) the probe never sets the mark
    src = src.replace(SET, '                pass')
elif plant == 'other':                               # (plant) the probe writes another string than the home it hands box.sh
    src = src.replace(SET, "                env['C2V_NO_CONNECTORS'] = str(d / 'work')")
elif plant == 'always':                              # (plant) the probe sets the mark for every Claude probe, whatever the site says
    src = src.replace(IF, "            if kind == 'claude':")
elif plant == 'any':                                 # (plant) the probe sets the mark for a probe of any kind
    src = src.replace(IF, "            if True:")
elif plant == 'no_pop':                              # (plant) the probe leaves a mark it inherited
    src = src.replace(POP, '            pass')
else:
    assert plant == '', plant
hold = {'__file__': path, '__name__': 'hold_under_test'}
exec(compile(src, path, 'exec'), hold)
real = subprocess.run
calls, marks = [], []
def run(cmd, **kw):
    cmd = [str(c) for c in cmd]
    at = [i for i, c in enumerate(cmd) if c.endswith('mkchome.py')]
    if at:                                           # the copy of a login: not made by mkchome.py
        calls.append('mkchome')
        return subprocess.CompletedProcess(cmd, 0, '', '')
    assert cmd[:4] == ['timeout', '-k', '10', '240'] and cmd[4].endswith('/node/box.sh') and cmd[8] == kind, cmd[:11]
    calls.append('box')
    marks.append([(kw.get('env') or {}).get('C2V_NO_CONNECTORS'), cmd[6]])      # the mark the probe hands on, and the home it hands box.sh
    return real(cmd, **kw)
subprocess.run = run
try:
    res = hold['probe'](pool, kind)
except Exception as exc:                             # a probe that dies has answered too, and the row that asked judges the answer
    res = 'DIED %s: %s' % (type(exc).__name__, exc)
logs = [os.path.join(d, 'events.jsonl') for d, _, names in os.walk(os.path.join(pool, 'holds')) if 'events.jsonl' in names]
assert len(logs) == (1 if 'box' in calls else 0), (logs, calls)
print(json.dumps(dict(res=res, calls=calls, marks=marks, argv=open(logs[0]).read().rstrip('\n').split('\n') if logs else None,
                      err=open(logs[0].replace('events.jsonl', 'stderr.txt')).read() if logs else '')))
"""
N_CALLS = [0]


def probe_argv(kind, env, site='plain', plant=''):
    """What bubblewrap was given by the hold's probe of the kind `kind` on the made-up site `site`, started with `env` more in its environment, and whether the mark
    the probe handed on was the home it handed box.sh (None: no mark)."""
    N_CALLS[0] += 1
    pp = root / ('probe%d' % N_CALLS[0])
    pp.mkdir()
    p = subprocess.run([py, '-c', PROBE, str(tree), str(pp), kind, plant], capture_output=True, text=True, env=box_env_of(site, **env))
    assert p.returncode == 0, (kind, site, env, p.stderr[-2000:])
    got = json.loads(p.stdout.splitlines()[-1])
    assert got['calls'] == (['mkchome', 'box'] if kind == 'claude' else ['box']) and str(got['res']).startswith('unclear: rc 0'), \
        'the hold\'s probe of %s on the site %s did not make its one request through the sandbox: the answer is %r, it started %s: %s' % (kind, site, str(got['res'])[:300], got['calls'], got['err'][-300:])
    out = '\n'.join(got['argv']).replace(str(pp), '@POOL@').replace(str(root / ('site_' + site)), '@SITE@')
    mark, home = got['marks'][0]
    return re.sub(r'probe-%s-\d+' % kind, 'probe-K-T', out).split('\n'), (None if mark is None else mark == home)


CMD = 11                                              # the words of a Claude probe's own command (claude -p ... --tools Read)
INHERITED = {NAME: 'true', MARK: '1'}
STARTED = (('nothing', {}), ('the name true and the mark 1', INHERITED))
REF_C, _ = probe_argv('claude', {}, site='plain')
REF_X, _ = probe_argv('codex', {}, site='plain')
assert REF_C[-CMD] == 'claude' and NAME not in REF_C and NAME not in REF_X and MARK not in REF_C + REF_X, REF_C[-CMD - 2:]
BY_SITE = [('plain', False), ('null', False), ('on', True), ('off', False)]


def probe_row(site, on, what, env, plant=''):
    got, mark = probe_argv('claude', env, site=site, plant=plant)
    assert got == (REF_C[:-CMD] + HANDED + REF_C[-CMD:] if on else REF_C) and mark == (True if on else None), \
        'the hold\'s Claude probe on the site %s, %s in the environment of whoever started it (%s): %s' \
        % (site, what, plant or 'as it is', 'the name is not handed in as false' if on else 'the site names no true, and the command line is not the reference\'s: %s, mark %r' % ([x for x in got if x not in REF_C][:6], mark))
    got, mark = probe_argv('codex', env, site=site, plant=plant)
    assert got == REF_X and mark is None, 'the hold\'s Codex probe on the site %s, %s in the environment of whoever started it (%s): it is not the reference\'s: %s, mark %r' \
        % (site, what, plant or 'as it is', [x for x in got if x not in REF_X][:6], mark)


for site, on in BY_SITE:
    for what, env in STARTED:
        probe_row(site, on, what, env)
probe_plants = planted(lambda: probe_row('on', True, 'nothing', {}, 'no_set'), 'the probe without the line that sets the mark', 'the name is not handed in')
probe_plants += planted(lambda: probe_row('on', True, 'nothing', {}, 'other'), 'a probe that writes another string than the home it hands box.sh', 'the name is not handed in')
probe_plants += planted(lambda: probe_row('off', False, 'nothing', {}, 'always'), 'a probe that sets the mark for every Claude probe, on a site that names the key false', 'the site names no true')
probe_plants += planted(lambda: probe_row('plain', False, 'nothing', {}, 'always'), 'the same, on a site that names nothing', 'the site names no true')
probe_plants += planted(lambda: probe_row('on', True, 'nothing', {}, 'any'), 'a probe that sets the mark for a probe of any kind', 'the hold\'s Codex probe on the site on')
probe_plants += planted(lambda: probe_row('plain', False, 'the mark 1', {MARK: '1'}, 'no_pop'), 'a probe that leaves a mark it inherited', 'mark False')
print('PROBE the hold\'s probe (node/hold.py), a request of the pool and no task, through the real box.sh and the site\'s stand-in bubblewrap on %d made-up sites, each started '
      'with nothing and with %s=true and %s=1 in its environment: the Claude probe hands `%s false` in where the site names the key true (the mark it hands on is the home it '
      'hands box.sh) and its command line is the reference\'s on a site that names nothing, null or false; the Codex probe is the reference\'s everywhere. Plants seen: %d'
      % (len(BY_SITE), NAME, MARK, NAME, probe_plants))
n_plants += probe_plants
print('PASS the connector switch: off unless the config or the site file names it; %d plants seen' % n_plants)
