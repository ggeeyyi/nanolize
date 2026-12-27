# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The backend a run was made by has a witness outside its stamp: the config key `backend`.

The models mode of a run of one tool stands in its config beside the stamp, so a run whose stamp is gone is never
read as `both` (lib.stamp_checks). The backend had no such witness: a local run of both tools whose stamp was gone
started as a run of slurm and both, and a run of slurm into whose folder a local stamp was laid started as a local
run. Now every door that makes a run on another backend than slurm writes that backend into the run's config, and
a start holds the two against each other.

1. siteconf.backend_held(cfg, made), the one comparison: None, or the reason. It reads nothing and changes nothing.
2. The making: pool/mkrun.py writes `backend` into the config of a run it makes on a local site and nowhere else;
   the config of a run on slurm is byte for byte what was given. The key is a witness, not a choice: a config that
   names another backend than its site's makes no run (siteconf.stamp), also in scene_cfg and graphic_cfg.
   The local site is a made-up one in the form the tree under test asks for (its own table siteconf.LOCAL), on
   every tree, and the run is made by the tree's own command in a pool of that site: the run CARRIES the witness,
   by value. The command with `pass` in the place of its line is seen at that row, by the config it left.
3. The start (lib.stamp_checks, the lines after the mode's): the cases. Stamp gone; another backend; both changed
   (the mode's sentence, as before); a local stamp laid into a run of slurm. One sentence, StampMismatch, 78 in a
   driver that ends as a scene, nothing written. The runs of part 2 start as the command left them; the runs the
   command made without its line do not start.
4. The doors: a film writes it into each scene's config; a continued scene does not take it over. (A variant and
   a second version: tests/more/port_pm1_stamp.py.)
5. An older local run, with the pin of other program bytes, ends on "release mismatch" before the check is
   reached.
6. Plants.
No model session is started."""
import os
import sys
os.environ['PILOT_NODE_NAME'] = 'nodeA-101'
for k in ('PILOT_NO_HOST', 'PILOT_FARM_ONLY', 'PILOT_FAKE'):
    os.environ.pop(k, None)
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'tests' / 'core'))
from fixture import *
import c2vtree  # noqa: E402,F401
import builtins
import contextlib
import copy
import io
import siteconf
import _site_made  # noqa: E402
from _port_pm1_facts import FACTS  # noqa: E402

py = sys.executable
root = root.resolve()
lib.pace = lambda *a, **kw: None
lib._beat = lambda: None                              # no heartbeat thread in a test
LOG = []
lib.log = lambda *a: LOG.append(' '.join(str(x) for x in a))
SL = lambda mode: dict(backend='slurm', models=mode)      # noqa: E731
LO = lambda mode: dict(backend='local', models=mode)      # noqa: E731
Mismatch = lib.release.Mismatch
A = 'its config says `backend`: %s and %s; a run starts only with the stamp it was made with, by the backend its config names'
GONE = 'no stamp.json says so (the file is gone, or it says slurm and both)'
SAYS = 'its stamp says backend "%s"'
B = ('its stamp says backend "local" and its config names no `backend`; a local run is made with both, so this stamp was put there later, and a run starts only '
     'as it was made')


def planted(fn, what, word):
    """A plant: fn() holds a row against a tree whose line was taken out, and must fail there (word: of that row's own sentence)."""
    try:
        fn()
    except AssertionError as exc:
        assert word in str(exc), 'the plant (%s) fails at another place: %s' % (what, str(exc)[:400])
        return 1
    raise AssertionError('the plant is not seen: %s' % what)


# ---------------------------------------------------------------- 1. the one comparison
H = siteconf.backend_held


class NoRead:
    """While it is on, no file is opened and no folder is asked about."""
    NAMES = ('stat', 'lstat', 'access', 'open', 'listdir', 'scandir')

    def __enter__(self):
        self.real = [(os, n, getattr(os, n)) for n in self.NAMES] + [(builtins, 'open', builtins.open), (io, 'open', io.open)]

        def no(*a, **kw):
            raise AssertionError('siteconf.backend_held read something: %r' % (a,))
        for mod, n, _ in self.real:
            setattr(mod, n, no)

    def __exit__(self, *exc):
        for mod, n, real in self.real:
            setattr(mod, n, real)


AGREE = [({}, {}), (None, None), ({}, None), (dict(frames=9), {}), (dict(backend=None), {}), (dict(backend='slurm'), {}), (dict(frames=9, models='codex'), SL('codex')),
         (dict(backend='slurm', models='claude'), SL('claude')), (dict(backend='slurm'), SL('both'))] + [(dict(backend='local', frames=9), LO(m)) for m in siteconf.MODES]
TABLE = [(x, None) for x in AGREE]
TABLE += [((dict(backend='local'), {}), A % ('"local"', GONE)), ((dict(backend='local'), None), A % ('"local"', GONE)), ((dict(backend='local', models='claude'), SL('claude')), A % ('"local"', SAYS % 'slurm')),
          ((dict(backend='local'), SL('both')), A % ('"local"', SAYS % 'slurm')), ((dict(backend='slurm'), LO('both')), A % ('"slurm"', SAYS % 'local')),
          ((dict(backend='moon'), {}), A % ('"moon"', GONE)), ((dict(backend=5), LO('codex')), A % ('5', SAYS % 'local')), ((dict(backend=True), {}), A % ('true', GONE)),
          ((dict(backend=[]), {}), A % ('[]', GONE)), ((dict(backend=''), {}), A % ('""', GONE))]
TABLE += [(({}, LO(m)), B) for m in siteconf.MODES] + [((dict(backend=None, frames=9), LO('both')), B), ((None, LO('claude')), B), ((dict(models='codex'), LO('codex')), B)]
with NoRead():
    for args, want in TABLE:
        before = copy.deepcopy(args)
        got = H(*args)
        assert got == want, (args, got, want)
        assert args == before, 'siteconf.backend_held changed what it was given: %s' % (args,)
n_none = sum(1 for _, w in TABLE if w is None)
print('FUNCTION siteconf.backend_held(cfg, made): %d cases, nothing read, nothing changed. None in %d (a run of slurm whose config names no backend, or names slurm, '
      'or null; a local run whose config names local, in every mode). A config that names a backend its stamp does not have (the stamp gone, or another one; also a '
      'value that is no backend): %d reasons. A local stamp beside a config that names no backend: %d reasons'
      % (len(TABLE), n_none, sum(1 for _, w in TABLE if w and w.startswith('its config')), sum(1 for _, w in TABLE if w == B)))
src_lib = c2vtree.find('lib.py', tree).read_text()
assert src_lib.count('siteconf.backend_held(') == 1 and src_lib.count("raise StampMismatch('stamp mismatch for %s: %s' % (C.RUN, why))") == 2, \
    'lib asks the one comparison in one place (lib.stamp_held), for a start and for a program that binds a run by hand (tests/more/port_pm1_binders.py)'
after_2c = src_lib.index("'there later, and a run starts only as it was made' % mode)")
assert src_lib.index('    return siteconf.backend_held(run_cfg, made, bound)', after_2c) - after_2c < 90, 'the check of the backend stands right after the two statements of the mode (lib.stamp_held)'

# ---------------------------------------------------------------- 2. the making
SITES, PATHS, POOL, GROUP = {}, {}, {}, {}


def site_file(tag, **change):
    """A made-up site file with a backend and a mode, and a pool of its own for the runs made on it. A site with the backend `local` holds, of the group `local`,
    exactly what the tree under test asks of such a file, read from the tree's own table (siteconf.LOCAL: key -> (type, may be empty); LOCAL_NEEDED): a folder
    below the site's own for a string, [0] for a list (one card by its index: only its shape is looked at), 1 for a whole number. A tree whose backend `local`
    has no site key of its own gets no group: it refuses one. Should a tree ask for something this cannot give, its command that makes a run says so in its own
    sentence, and the row that called fails with it. The pool of a local site was measured: POOL/machine.json holds the facts of a machine as the check of a
    pool writes them (FACTS; a test measures nothing). A tree with the part of one local machine copies them into the run it makes; another tree reads no such
    file."""
    folder = root / ('site_' + tag)
    path, site = _site_made.write(folder, siteconf.KINDS)
    if 'mode' in change:
        site = dict(site, models=dict(site['models'], mode=change['mode']))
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
    SITES[tag], PATHS[tag], POOL[tag], GROUP[tag] = dict(os.environ, **{siteconf.ENV: str(path)}), path, root / ('pool_' + tag), sorted(group)
    POOL[tag].mkdir()
    if change.get('backend') == 'local':
        write(POOL[tag] / 'machine.json', FACTS)


site_file('plain')
site_file('codex', mode='codex')
# The local sites are made on every tree, also on one whose backend `local` has site keys of its own. (Until two plants of the independent review, `lk_nowitness` and `l_n6`, the rows of
# a local site were left out on such a tree, and nothing of this test saw what the command writes there.)
site_file('local', backend='local')
site_file('local_codex', backend='local', mode='codex')
MK = str(c2vtree.find('mkrun.py', tree))
OPTS = ['--no-auth', '--hi', '2', '--med', '3']
# The plant, in the form of the review's `lk_nowitness`: pool/mkrun.py with `pass` where it writes the witness into the config of a run of another backend than slurm
PLANT_MK = ('import sys\nsys.argv = sys.argv[1:]\nsrc = open(sys.argv[0]).read()\n'
            'old = "    cfg = dict(cfg, backend=made[\'backend\'])\\n"\nassert src.count(old) == 1, "pool/mkrun.py has no line that writes the witness"\n'
            'exec(compile(src.replace(old, "    pass\\n"), sys.argv[0], "exec"), {"__file__": sys.argv[0], "__name__": "__main__"})\n')


def mkrun(tag, name, cfg, plant=False):
    """The tree's own command that makes a run, in a process whose site file is the made-up one `tag`, in that site's pool (--no-auth: no login, no session). A
    run of a local site is made as an operator makes one: it is registered in POOL/runs.txt. The others are made held, as before."""
    hold = [] if tag.startswith('local') else ['--hold']
    return subprocess.run([py] + (['-c', PLANT_MK] if plant else []) + [MK, str(POOL[tag]), name] + OPTS + hold + ['--config', json.dumps(cfg)],
                          capture_output=True, text=True, env=SITES[tag])


def on_disk(run):
    p = Path(run) / 'stamp.json'
    return json.loads(p.read_text()) if p.exists() else None


# (site, the config given, the config written (None: byte for byte what was given), the stamp)
MADE = [('plain', {}, None, None), ('plain', dict(frames=9), None, None), ('plain', dict(frames=9, backend='slurm'), None, None), ('plain', dict(backend=None, frames=9), None, None),
        ('plain', dict(frames=9, models='codex'), None, SL('codex')), ('codex', dict(frames=9), dict(frames=9, models='codex'), SL('codex')),
        ('codex', dict(backend='slurm', frames=9), dict(backend='slurm', frames=9, models='codex'), SL('codex')),
        ('local', {}, dict(backend='local'), LO('both')), ('local', dict(frames=9), dict(frames=9, backend='local'), LO('both')),
        ('local', dict(backend=None, frames=9), dict(backend='local', frames=9), LO('both')), ('local', dict(frames=9, backend='local'), None, LO('both')),
        ('local', dict(frames=9, models='claude'), dict(frames=9, models='claude', backend='local'), LO('claude')),
        ('local_codex', dict(frames=9), dict(frames=9, models='codex', backend='local'), LO('codex'))]
LOCAL_RUNS, PLANT_RUNS = [], []                       # the runs the command made on the local sites, whole, as it left them: they are started in part 3


def making(i, tag, cfg, want, stamp, plant=False):
    """The row of one making: what the command leaves as stamp.json and config.json of the run it made, by value. A run of another backend than slurm CARRIES
    the witness: its config names the backend its stamp says."""
    name = ('pl%d' if plant else 'mk%d') % i
    p = mkrun(tag, name, cfg, plant)
    assert p.returncode == 0, (tag, cfg, p.stderr[-1500:])
    run = POOL[tag] / name
    text = (run / 'config.json').read_text()
    assert on_disk(run) == stamp, (tag, cfg, on_disk(run))
    if stamp and stamp['backend'] != siteconf.BACKENDS[0]:
        (PLANT_RUNS if plant else LOCAL_RUNS).append((tag, run, stamp))
        assert json.loads(text).get('backend') == stamp['backend'], \
            'a run that pool/mkrun.py made on the site `%s` does not carry the witness of its backend: its stamp.json says %s and its config.json holds %s (it was given %s)' \
            % (tag, json.dumps(stamp, sort_keys=True), json.dumps(json.loads(text)), json.dumps(cfg))
    if want is None:
        assert text == json.dumps(cfg, indent=1), 'site %s, config %s: the config is not byte for byte what was given: %s' % (tag, json.dumps(cfg), text)
    else:
        assert json.loads(text) == want and list(json.loads(text)) == list(want) and text == json.dumps(want, indent=1), (tag, cfg, text)
    assert H(json.loads(text), stamp or {}) is None, 'a run as mkrun.py makes it: its config and its stamp agree'


for i, row in enumerate(MADE):
    making(i, *row)
REFUSED = [('plain', dict(backend='local'), 'backend', '"local"', 'slurm'), ('plain', dict(frames=9, backend='moon'), 'backend', '"moon"', 'slurm'), ('plain', dict(backend=5), 'backend', '5', 'slurm'),
           ('plain', dict(backend=[]), 'backend', '[]', 'slurm'), ('plain', dict(backend=False), 'backend', 'false', 'slurm'),
           ('plain', dict(scene_cfg=dict(backend='local')), 'scene_cfg.backend', '"local"', 'slurm'),
           ('plain', dict(graphic_cfg=dict(scene_cfg=dict(backend='local'))), 'graphic_cfg.scene_cfg.backend', '"local"', 'slurm'),
           ('codex', dict(backend='local', models='codex'), 'backend', '"local"', 'slurm'),
           ('local', dict(backend='slurm'), 'backend', '"slurm"', 'local'), ('local', dict(frames=9, scene_cfg=dict(backend='slurm')), 'scene_cfg.backend', '"slurm"', 'local')]
for i, (tag, cfg, where, value, has) in enumerate(REFUSED):
    p = mkrun(tag, 'no%d' % i, cfg)
    sentence = 'the run asks for `%s`: %s and the site has `backend`: "%s" (%s): a run is made by the backend of its site' % (where, value, has, PATHS[tag])
    assert p.returncode != 0 and not (POOL[tag] / ('no%d' % i)).exists() and p.stderr.strip().endswith(sentence) and p.stderr.strip().count('\n') == 0, (tag, cfg, p.returncode, p.stderr[-700:])
ok = [('plain', dict(scene_cfg=dict(backend='slurm'), graphic_cfg=dict(backend=None))), ('local', dict(scene_cfg=dict(backend='local')))]
for i, (tag, cfg) in enumerate(ok):
    p = mkrun(tag, 'ok%d' % i, cfg)
    assert p.returncode == 0 and json.loads((POOL[tag] / ('ok%d' % i) / 'config.json').read_text()).get('scene_cfg') == cfg['scene_cfg'], (tag, cfg, p.stderr[-700:])
# the plant: the command without its line, on each making where the command itself must write the witness (a local site, a config that does not name it). It is
# seen at the row of the making, by the config the command left
n_plants = 0
ADDS = [(i, row) for i, row in enumerate(MADE) if row[3] and row[3]['backend'] != siteconf.BACKENDS[0] and row[2] is not None]
for i, row in ADDS:
    n_plants += planted(lambda: making(i, *row, plant=True), 'pool/mkrun.py with `pass` where it writes the witness: site %s, config %s' % (row[0], json.dumps(row[1])),
                        'does not carry the witness of its backend')
assert len(ADDS) == 5 and len(PLANT_RUNS) == 5 and len(LOCAL_RUNS) == 6, (len(ADDS), len(PLANT_RUNS), len(LOCAL_RUNS))
print('MKRUN pool/mkrun.py, %d makings on %d made-up sites, each site with a pool of its own. The sites with the backend local hold of the group `local` %s; their '
      'pools hold the facts of a machine. On slurm: config.json is byte for byte what was given (also with `backend`: "slurm" or null in it) or gets only the mode '
      'of a site of one tool; no `backend` is written. On a local site (%d makings, the command as an operator calls it): the run CARRIES the witness, `backend`: '
      '"local" is written after the keys given, or where a null stood; a config that names it already is left byte for byte. %d configs that name another backend '
      'than their site\'s (or a value that is no backend), also inside scene_cfg and graphic_cfg: one sentence, no run made. A handed config may name the site\'s own '
      'backend or null. The command with `pass` where it writes the witness: seen at the row of each of the %d makings where the command must add it, by the config it left'
      % (len(MADE), len(SITES), 'what this tree asks of such a file (%s)' % ', '.join(GROUP['local']) if GROUP['local'] else 'nothing: the backend `local` of this tree has no site key of its own',
         len(LOCAL_RUNS), len(REFUSED), len(ADDS)))


# ---------------------------------------------------------------- 3. the start
def mk(name, cfg, made=None, text=None):
    r = root / name
    for d in ('q/done', 'q/run', 'q/todo', 's', 'hand', 'lease', 'tasks', 'stage', 'set', 'reports'):
        (r / d).mkdir(parents=True)
    write(r / 'config.json', cfg)
    if made:
        write(r / 'stamp.json', made)
        if made['backend'] == 'local':                # (a run of one local machine, built by hand: the facts of its machine lie in the run)
            write(r / 'machine.json', FACTS)
    if text is not None:
        (r / 'stamp.json').write_text(text)
    pin(r)
    return r


def forget():
    lib.C.CFG = None
    for x in (lib.C.SUB, lib.C.SAME, lib.C.CTL):
        x.clear()
    siteconf._made.clear()
    lib._MADE.clear()
    if hasattr(lib, '_SWITCH'):
        lib._SWITCH.clear()
    del LOG[:]


def start(r):
    """A new process starts on the run, as a scheduler does (lib.init)."""
    forget()
    lib.init(r)


def files(r):
    return {str(p.relative_to(r)): (p.read_bytes() if p.is_file() and not p.is_symlink() else None) for p in sorted(r.rglob('*')) if 'lease' not in p.parts}


def refused(r, *sentences):
    """The row of a run that must not start: one line with the sentence, through lib.stamp_checks, through lib.init, and as exit code 78 in a driver that ends as a
    scene does; nothing in the run folder changes."""
    before = files(r)
    for how in ('checks', 'init', 'ends'):
        forget()
        lib.C.RUN, lib.C.S, lib.C.Q = r, r / 's', r / 'q'
        err = io.StringIO()
        try:
            if how == 'checks':
                lib.stamp_checks()
            elif how == 'init':
                lib.init(r)
            else:
                lib.ENDS[0] = True
                try:
                    with contextlib.redirect_stderr(err):
                        lib.init(r)
                finally:
                    lib.ENDS[0] = False
        except Mismatch as exc:
            said = str(exc)
            assert how != 'ends', 'a driver that ends as a scene raised'
        except SystemExit as exc:
            said = err.getvalue()
            assert how == 'ends' and exc.code == 78 and said.endswith('\n') and said.count('\n') == 1, (how, exc.code, said)
            said = said[:-1]
        else:
            raise AssertionError('not refused (%s): the run %s started' % (how, r.name))
        assert said in ['stamp mismatch for %s: %s' % (r, s) for s in sentences] or (len(sentences) == 1 and sentences[0].startswith('~') and sentences[0][1:] in said and 'backend' not in said), \
            'another sentence (%s): %s' % (how, said)
        assert files(r) == before, 'a run that does not start is written into (%s): %s' % (how, r.name)
    return said


GOES = [('g1', {}, None), ('g2', dict(frames=9, backend='slurm'), None), ('g3', dict(backend=None), None), ('g4', dict(models='codex'), SL('codex')),
        ('g5', dict(backend='slurm', models='claude'), SL('claude')), ('g6', dict(backend='local'), LO('both')), ('g7', dict(backend='local', models='codex'), LO('codex')),
        ('g8', dict(frames=9, models='claude', backend='local'), LO('claude'))]
asked, real_held = [], siteconf.backend_held
siteconf.backend_held = lambda cfg, made, *how: (asked.append((copy.deepcopy(cfg), copy.deepcopy(made))), real_held(cfg, made, *how))[1]      # (how: what lib.stamp_held hands on beside the two, for a program that binds by hand)
try:
    for name, cfg, made in GOES:
        r = mk(name, cfg, made)
        del asked[:]
        start(r)
        assert lib.own_stamp() == (made or {}) and lib.models_mode() == (made or {}).get('models', 'both') and asked == [(cfg, made or {})], (name, asked)
finally:
    siteconf.backend_held = real_held
CASES = [('c3', 'made local and both, the stamp gone', dict(backend='local'), None, None, A % ('"local"', GONE)),
         ('c3b', 'made local and both, a file that says slurm and both in its place (the keeper reads such a file as no stamp)', dict(backend='local'), None, json.dumps(SL('both')), A % ('"local"', GONE)),
         ('c4', 'made local and claude, the stamp now says slurm and claude', dict(backend='local', models='claude'), SL('claude'), None, A % ('"local"', SAYS % 'slurm')),
         ('c5a', 'made local and codex, the stamp gone (both changed)', dict(backend='local', models='codex'), None, None, '~`models`: "codex"'),
         ('c5b', 'made local and codex, the stamp now says slurm and claude (both changed)', dict(backend='local', models='codex'), SL('claude'), None, '~`models`: "codex"'),
         ('c5c', 'made local and codex, the stamp is no stamp', dict(backend='local', models='codex'), None, 'not json', '~stamp mismatch'),
         ('c6', 'made slurm and codex, a stamp of local and codex laid in', dict(models='codex'), LO('codex'), None, B),
         ('c7', 'made slurm and both, a stamp of local and both laid in', {}, LO('both'), None, B),
         ('c7b', 'the same with `backend`: null in the config', dict(frames=9, backend=None), LO('both'), None, B),
         ('c8', 'a config that names slurm beside a local stamp', dict(backend='slurm'), LO('both'), None, A % ('"slurm"', SAYS % 'local')),
         ('c8b', 'a config whose `backend` is no backend', dict(backend='moon'), None, None, A % ('"moon"', GONE))]
SAID = {}
for name, what, cfg, made, text, sentence in CASES:
    SAID[name] = refused(mk(name, cfg, made, text), sentence)
# put back: the run of case 3 with its stamp back starts; the run of case 7 with the stamp taken out again starts as the run of slurm it is
write(root / 'c3' / 'stamp.json', LO('both'))
start(root / 'c3')
assert lib.own_stamp() == LO('both')
(root / 'c7' / 'stamp.json').unlink()
start(root / 'c7')
assert lib.own_stamp() == {}
# the runs of part 2, whole, as the tree's own command left them on the local sites: each starts, with the stamp it was made with, in a process of its own whose
# site file is the one the run was made on (lib.init, as a scheduler does), and in this process as the rows above. The runs the command made without its line
# (the plant) do not start: the stamp says local and the config names no backend, sentence B, in a process of that site and by the three ways of this test, with
# nothing written into the run
STARTS_P = r"""
import json, sys
sys.path.insert(0, sys.argv[1])
import c2vtree
import lib
lib._beat = lambda: None                              # no heartbeat thread in a test
try:
    lib.init(sys.argv[2])
except lib.release.Mismatch as exc:
    print(json.dumps(dict(refused=str(exc))))
else:
    print(json.dumps(dict(stamp=lib.own_stamp(), mode=lib.models_mode())))
"""


def start_proc(tag, r):
    p = subprocess.run([py, '-B', '-c', STARTS_P, str(tree), str(r)], capture_output=True, text=True, env=SITES[tag])
    assert p.returncode == 0 and p.stdout.strip(), 'a process of the site `%s` that starts on the run %s: rc %s, %s' % (tag, r.name, p.returncode, p.stderr[-1500:])
    return json.loads(p.stdout.strip().split('\n')[-1])


for tag, r, stamp in LOCAL_RUNS:
    got = start_proc(tag, r)
    assert got == dict(stamp=stamp, mode=stamp['models']), 'the run %s that pool/mkrun.py made on the site `%s` does not start in a process of that site: %s' % (r.name, tag, got)
    start(r)
    assert lib.own_stamp() == stamp and lib.models_mode() == stamp['models'], 'the run %s that pool/mkrun.py made on a local site: %s' % (r.name, lib.own_stamp())
for tag, r, stamp in PLANT_RUNS:
    before = files(r)
    got = start_proc(tag, r)
    assert got == dict(refused='stamp mismatch for %s: %s' % (r, B)) and files(r) == before, \
        'the run %s that pool/mkrun.py made without the witness on the site `%s`, in a process of that site: %s' % (r.name, tag, got)
    refused(r, B)
src = c2vtree.find('sched.py', tree).read_text()
assert 'lib.init(RUN, TERM)\n    except lib.release.Mismatch as exc:' in src and 'return 78' in src, 'the scene scheduler says the line and ends with 78, as for another install'
print('START %d runs that go on (slurm with no key, with `backend`: "slurm", with null; slurm of one tool; local in the three modes with the key): the comparison is '
      'asked once a start, with the config and the stamp in hand. %d runs that do not start, each by lib.stamp_checks, by lib.init and as exit code 78 with one line '
      'in a driver that ends as a scene, with nothing written into the run: %s. With the stamp back the local run starts; with the laid-in stamp taken out the run '
      'of slurm starts. The %d runs that pool/mkrun.py made on the local sites (part 2) start as that command left them, in a process of its own with the site file '
      'the run was made on and in this process; the %d runs it made without its line do not start, both ways (sentence B), and nothing is written into them'
      % (len(GOES), len(CASES), '; '.join(what for _, what, _, _, _, _ in CASES), len(LOCAL_RUNS), len(PLANT_RUNS)))
print('SENTENCE A', SAID['c3'].replace(str(root), '@ROOT@'))
print('SENTENCE A', SAID['c4'].replace(str(root), '@ROOT@'))
print('SENTENCE B', SAID['c7'].replace(str(root), '@ROOT@'))

# ---------------------------------------------------------------- 4. the doors
FILM = [('fd', dict(frames=9), None), ('fc', dict(frames=9, models='claude'), SL('claude')), ('fl', dict(frames=9, backend='local'), LO('both')),
        ('fx', dict(frames=9, backend='local', models='codex'), LO('codex'))]
for tag, cfg, made in FILM:
    film = mk(tag, cfg, made)
    start(film)
    scene_cfg = dict(frames=9, scene='x')
    scene = root / (tag + '_scene')
    scene.mkdir()
    lib.hand_stamp(scene, scene_cfg)
    scene_cfg.pop('no_connectors', None)              # (the connector switch of the film: tests/more/port_pm1_connectors.py)
    want = dict(frames=9, scene='x', **({} if not made or made['models'] == 'both' else dict(models=made['models'])), **(dict(backend='local') if made and made['backend'] == 'local' else {}))
    assert scene_cfg == want and list(scene_cfg) == list(want), 'the config of a scene of the film %s: %s' % (tag, scene_cfg)
    for sub in ('q/done', 'q/run', 'q/todo', 's', 'lease', 'tasks', 'stage'):
        (scene / sub).mkdir(parents=True)
    write(scene / 'config.json', scene_cfg)
    if made and made['backend'] == 'local':
        write(scene / 'machine.json', FACTS)
    pin(scene)
    start(scene)
    assert lib.own_stamp() == (made or {}), tag
    if made and made['backend'] == 'local':           # the scene of a local film whose stamp is gone does not start as a run of slurm
        (scene / 'stamp.json').rename(scene / 'stamp.away')
        refused(scene, A % ('"local"', GONE) if made['models'] == 'both' else '~`models`: "%s"' % made['models'])
        (scene / 'stamp.away').rename(scene / 'stamp.json')
import adopt  # noqa: E402
for i, v in enumerate(('local', 'slurm', None)):
    old_scene = root / ('old%d' % i)
    old_scene.mkdir()
    write(old_scene / 'config.json', dict(frames=9, fps=24, backend=v))
    taken, dropped = adopt.config_for(old_scene)
    assert 'backend' not in taken and 'backend' in dropped and taken.get('frames') == 9, (taken, dropped)
assert 'backend' in adopt.CREW
src_v = c2vtree.find('variant.py', tree).read_text()
assert src_v.count("                if made['backend'] != siteconf.BACKENDS[0]:") == 1 and src_v.count("                    conf = dict(conf, backend=made['backend'])\n") == 1 \
    and src_v.index("conf = dict(conf, backend=made['backend'])") < src_v.index("write(tmp / 'config.json', conf)"), \
    'drivers/variant.py writes the witness beside the stamp, before it writes the variant\'s config'
print('DOORS a film writes `backend` into the config of each scene of a local film (after `models` where it writes that), and nothing for a film of slurm (with or '
      'without a stamp); the scene starts, and the scene of a local film whose stamp is gone does not start. A continued scene does not take `backend` over from '
      'the scene it continues (adopt.CREW): mkrun.py writes the new run\'s own. drivers/variant.py writes it beside the stamp (the run of it: port_pm1_stamp)')

# ---------------------------------------------------------------- 5. an older run
old = mk('older', dict(frames=9), LO('both'))         # a local run as a tree before this key made it: the stamp, no `backend` in its config
(old / 'release.sha256').write_text('0' * 64 + '\n')  # ... and the pin of other program bytes: this commit changes program bytes, so every older run has another pin
asked = []
siteconf.backend_held = lambda cfg, made, *how: (asked.append(1), real_held(cfg, made, *how))[1]
try:
    for ends in (False, True):
        forget()
        err = io.StringIO()
        lib.ENDS[0] = ends
        try:
            with contextlib.redirect_stderr(err):
                lib.init(old)
            raise AssertionError('an older run started')
        except Mismatch as exc:
            assert str(exc).startswith('release mismatch for %s: expected %s, got ' % (old, '0' * 64)) and 'stamp' not in str(exc), str(exc)
        finally:
            lib.ENDS[0] = False
        assert not asked and not lib._MADE and err.getvalue() == '', 'the older run reached the check of its stamp: %s %s' % (asked, err.getvalue())
finally:
    siteconf.backend_held = real_held
(old / 'release.sha256').unlink()
pin(old)                                              # the same folder with the pin of THIS tree (a fixture written by hand): it reaches the check and is refused there
refused(old, B)
print('OLDER a local run without the key in its config and with the pin of other program bytes (every run made before this key): lib.init ends on "release mismatch" '
      '(release.verify, the line before the start), the comparison is not asked and its stamp is not read. The same folder pinned by this tree is refused by the '
      'sentence B')

# ---------------------------------------------------------------- 6. plants
siteconf.backend_held = lambda cfg, made, *how: None        # the check out of the start
try:
    n_plants += planted(lambda: refused(mk('p3', dict(backend='local'), None), A % ('"local"', GONE)), 'the start without the comparison', 'not refused (checks)')
finally:
    siteconf.backend_held = real_held
siteconf.backend_held = lambda cfg, made, *how: real_held(cfg, made, *how) if isinstance(cfg, dict) and cfg.get('backend') is not None else None      # only the half A
try:
    n_plants += planted(lambda: refused(mk('p7', {}, LO('both')), B), 'a comparison without its second half', 'not refused (checks)')
    n_plants += planted(lambda: refused(PLANT_RUNS[0][1], B), 'a comparison without its second half, on a run that pool/mkrun.py made without the witness', 'not refused (checks)')
finally:
    siteconf.backend_held = real_held
siteconf.backend_held = lambda cfg, made, *how: real_held(cfg, made, *how) if isinstance(cfg, dict) and cfg.get('backend') is None else None          # only the half B
try:
    n_plants += planted(lambda: refused(mk('p4', dict(backend='local', models='claude'), SL('claude')), A % ('"local"', SAYS % 'slurm')), 'a comparison without its first half', 'not refused (checks)')
finally:
    siteconf.backend_held = real_held
real_hand = lib.hand_stamp


def film_row(tag):
    film = mk(tag, dict(frames=9, backend='local'), LO('both'))
    start(film)
    scene_cfg = dict(frames=9, scene='x')
    (root / (tag + '_scene')).mkdir()
    lib.hand_stamp(root / (tag + '_scene'), scene_cfg)
    assert scene_cfg.get('backend') == 'local', 'the config of a scene of a local film names no backend: %s' % scene_cfg


lib.hand_stamp = lambda run, cfg=None: (real_hand(run, cfg), cfg.pop('backend', None))[0]      # a film that does not write it
try:
    n_plants += planted(lambda: film_row('pf'), 'a film that does not write the witness', 'names no backend')
finally:
    lib.hand_stamp = real_hand
film_row('pf2')
print('PLANTS seen: %d (%sthe start without the comparison lets a local run whose stamp is gone start; a comparison without its second half lets a run of slurm start '
      'with a local stamp laid in, and the run the command made without the witness; one without its first half lets a local run start with a stamp of slurm; a film that does not write the key)'
      % (n_plants, 'pool/mkrun.py with `pass` where it writes the witness, on %d makings: each seen at the row of its making, and the run it left does not start; ' % len(ADDS)))
print('port_pm1_witness ok')
