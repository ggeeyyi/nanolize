# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The models mode of a run (`models`; RUN/stamp.json): one seam says which tool sits on a seat (lib.models_mode,
lib.seat, lib.new_session, lib.submit).

Every kind of session the tree starts is made here the way its callers make it, in a private run of each mode:
the authors of a scene (sched.session, sched.prod), the two versions of the hero package, judges of both seat
names with their control twins, an advisory seat, the critic, the four research parts with their second asks, the
sessions of a film (showrunner, editor, revision director, archive), the authors of the hero driver, the
director's question about a shot, a judge of the sound, a simulation author, and a code task. What is compared is
what a node gets: the task, the text, the files, the home and the command line.

1. No key and no stamp: byte for byte what the tree did before the modes. The digest of all of it over four
   configs (plain, `no_codex`, `authors`, judges that open their files) is the constant REFERENCE: it was printed
   by this same file on the tree before the modes (upstream main ea6433f3), where the file makes the sessions, prints the digest
   and checks nothing else. An explicit `both` (the config key; a stamp of another backend) changes nothing.
2. `claude`: the path of `no_codex`. The same sessions as `no_codex: true` gives, and besides them only what a
   run of one tool says: the sentence in the hero's text, `tool` on a row, one line in the log.
3. `codex`: every session is a Codex session, counted by role; every seat is there under its name. A session that
   was a Codex session before is the same session. A seat named `claude` takes a home (a writer one of the run's
   `pool`, a reviewer one of `med`), loses what only the Claude CLI takes (its task says what: `dropped`), and
   keeps the rest; one line is printed for each such session with what it got. The judges of both
   panels and the critic work at the effort of lib.review_effort(): their own home says it, and no other home,
   prepared or to come from the seed, has changed. The critic is told how it gets its pictures. A ballot counts
   when a Codex session answered it.
4. The pieces: seat(), review_effort() in the three modes, codex_options(), reader_text(), models_note(), sat_by(),
   the keys that have no session to act on (said once), a control twin that is not asked for want of a home
   (counted in a run of one tool, and not in a run of both), and no site file asked after the start.
5. What the default path costs. The scene of part 1 is made once more with every call that reaches the file system
   counted (Looks): the counts are the constant ACCESS, printed by this file on the tree before the modes, plus the
   one look at RUN/stamp.json at the start (one stat and one lstat, siteconf.made). lib.seat and lib.codex_off are,
   in a run of both tools, the function objects of the text the tree before the modes had (SOURCE): the seam is
   bound (lib.bind) only by a stamp that names a mode.
The stamp itself (who writes it, who hands it on, that it is read once) is tests/more/port_pm1_stamp.py."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'tests' / 'core'))
from fixture import *
import c2vtree  # noqa: E402,F401
import builtins
import hashlib
import inspect
import io
import re
import struct
import timeit
import zlib
import ask
import homes
import records
import siteconf

REFERENCE = '9c8d1329a62303cec497a39283826a32ac2ef30f42ce774016e489757392621d'      # the digest of part 1 on upstream main ea6433f3
SOURCE = dict(seat='130fa16f8c7c928f6887a54c38523a87ca37267b253542785a34b8256e803324',      # the text of lib.seat and lib.codex_off on v0.1.0 (block)
              codex_off='a8afd904a363fa65364a358a0178526a7738ef86bf562d95e2e5c54623e6fb25')
# the calls of part 5 on v0.1.0, as this file printed them there: outside the tree's own files by the name of the call ...
ACCESS = {'open': 1135, 'os.chmod': 82, 'os.listdir': 175, 'os.lstat': 12353, 'os.mkdir': 457, 'os.open': 106, 'os.readlink': 18, 'os.rename': 44,
          'os.replace': 131, 'os.scandir': 154, 'os.stat': 752, 'os.symlink': 32, 'os.utime': 8}
# ... and at the tree's own files: how often the scene checks the install, how many files only that check reads, and every other look
# (their number and digest; a name the check only passes is not counted, so a file that a runner puts into the folder changes nothing): the 21 are the opens and stats of the four judge schemas, kit/AGENTS.md, the three role files a session's text is
# made of, scenes/corner.md and sched.py
OWN = dict(times=65, checked=436, rest=21, digest='2fac61d051af725db1c748d268159616070bc38d8d782b17c90bc82d0aba11a9')
NEW = hasattr(lib, 'models_mode')       # the tree before the modes has no seam: there this file only prints the digest
ask.FF = ff
lib.pace = lambda *a, **kw: None
LOG = []
lib.log = lambda *a: LOG.append(' '.join(str(x) for x in a))
real_wait = lib.wait


def png(path, w, h, pixel):
    raw = b''.join(b'\x00' + bytes(c for x in range(w) for c in pixel(x, y)) for y in range(h))

    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
    path.write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))
    return path


def agent_head(pool):
    """The node agent's functions without its main loop (as tests/more/pool_no_codex.py loads it)."""
    old = sys.argv
    sys.argv = ['agent.py', str(pool), '10']
    ns = {'__file__': str(c2vtree.find('agent.py', tree)), '__name__': 'agent_head'}
    exec(compile((c2vtree.find('agent.py', tree)).read_text().split('signal.signal(signal.SIGTERM')[0], str(c2vtree.find('agent.py', tree)), 'exec'), ns)
    sys.argv = old
    return ns


A, B = png(root / 'A.png', 64, 64, lambda x, y: (x * 3, y * 3, 90)), png(root / 'B.png', 64, 64, lambda x, y: (y * 3, x * 3, 90))
pics = [(A, 'LEFT.png'), (B, 'RIGHT.png')]
cpics = [(A, 'frame.jpg'), (B, 'BOX_1.png'), (A, 'BOX_2.png')]
cnames = [n for _, n in cpics]
valid = dict(better='R', reason='The left frame is flatter.')
ag = agent_head(root)
HOMES = dict(hi=30, med=44)
EFFORT = dict(hi='ultra', med='medium')
toml = lambda pool: homes.TOML % ('stand-in-' + pool, EFFORT[pool])
sha = lambda data: hashlib.sha256(data if isinstance(data, bytes) else data.encode()).hexdigest()


class Looks:
    """While it is on, every call of this process that reaches the file system through one of the names below is
    counted by its name, and every such call on a path whose last name is stamp.json is kept (stamps). The names
    are the ones pathlib, os.path, shutil, json and open() go through; what Python does to import a module does
    not come this way, and is the same for both trees."""
    OS = ('stat', 'lstat', 'listdir', 'scandir', 'mkdir', 'rename', 'replace', 'unlink', 'remove', 'rmdir', 'open', 'access', 'readlink', 'utime',
          'symlink', 'link', 'chmod', 'truncate')

    def __init__(self):
        self.count, self.stamps, self.real, self.own = {}, [], [], {}

    def wrap(self, mod, name, key):
        real = getattr(mod, name)

        def call(*a, **kw):
            paths = [os.fsdecode(x) for x in list(a) + list(kw.values()) if isinstance(x, (str, bytes, os.PathLike))]
            if paths and paths[0].startswith(HERE):          # a file of the tree itself (its programs, roles, schemas): kept by its place in the tree
                self.own[key, paths[0][len(HERE):]] = self.own.get((key, paths[0][len(HERE):]), 0) + 1
            else:                                   # everything else: the run, the pool, the folders of the sessions
                self.count[key] = self.count.get(key, 0) + 1
            self.stamps += [(key, x) for x in paths if os.path.basename(x) == 'stamp.json']
            return real(*a, **kw)
        self.real.append((mod, name, real))
        setattr(mod, name, call)

    def __enter__(self):
        for name in self.OS:
            self.wrap(os, name, 'os.' + name)
        self.wrap(builtins, 'open', 'open')
        self.wrap(io, 'open', 'open')
        self.wrap(subprocess.Popen, '_execute_child', 'process')
        return self

    def __exit__(self, *exc):
        for mod, name, real in reversed(self.real):
            setattr(mod, name, real)
        del self.real[:]


HERE = str(tree) + os.sep


def seats_said(log, tool):
    """The seats a run of one tool said keep the other tool's name (lib.say_mode): KEY ("NAME"), sorted."""
    end = ' is sat by %s in this run (models mode %s)' % (tool, tool)
    return sorted(x[len('seat '):-len(end)] for x in log if x.startswith('seat ') and x.endswith(end))


def block(name):
    """The text of a function of common/lib.py, as the file has it (to the two empty lines after it)."""
    return re.search(r'^def %s\(.*?(?=\n\n\n)' % name, c2vtree.find('lib.py', tree).read_text(), re.S | re.M).group(0)


def fresh(name, cfg, made=None, seed=False, count=None):
    """A new run folder for this process to work on: its config, its stamp if it has one, and homes of both pools
    with the two files a real home has (prepared ones, or a seed that makes them when they are taken). count: how
    many homes of each pool (HOMES)."""
    count = count or HOMES
    r = root / name
    for d in ('q/done', 'q/run', 'q/todo', 's', 'hand', 'lease', 'tasks', 'stage', 'set', 'reports'):
        (r / d).mkdir(parents=True)
    if made is not None and made.get('models') in ('codex', 'claude') and cfg.get('models') is None:
        cfg = dict(cfg, models=made['models'])      # a run of one tool names its mode in its config, as every door that makes one writes it (pool/mkrun.py)
    if made is not None and made.get('backend', 'slurm') != 'slurm' and cfg.get('backend') is None:
        cfg = dict(cfg, backend=made['backend'])    # and a run of another backend than slurm names that backend there too (the witness: siteconf.backend_held)
    write(r / 'config.json', cfg)
    if made is not None:
        write(r / 'stamp.json', made)
        if made.get('backend') == 'local':          # a run of one local machine, built by hand: the facts of its machine lie in the run
            from _port_pm1_facts import FACTS       # (tests/more/_port_pm1_facts.py; a tree without the part that measures a machine reads nothing of it)
            write(r / 'machine.json', FACTS)
    if seed:
        homes.seed(r, b'{}', {p: toml(p) for p in count}, dict(count))
    else:
        for p, n in count.items():
            for i in range(n):
                homes.write_home(r / 'homes' / p / ('%03d' % i), b'{}', toml(p))
    pin(r)
    lib.C.RUN, lib.C.S, lib.C.Q = r, r / 's', r / 'q'
    lib.C.CFG = None
    for x in (lib.C.SUB, lib.C.SAME, lib.C.CTL):
        x.clear()
    getattr(siteconf, '_made', {}).clear()          # (each run of this file is a new folder; the stamp of a run is read once, and kept by siteconf.made)
    getattr(lib, '_MADE', {}).clear()               # (and the seam has not started a run yet: a new process)
    del LOG[:]
    if NEW:
        lib.start_mode()                            # as the start of a scheduler (lib.init): the stamp is read, once, and the seam is bound by it,
        lib.say_mode()                              # and a run of one tool says once what its config leaves without effect
    return r


def make(r):
    """Every kind of session, made as its caller makes it. Returns the scene driver and what research() returned."""
    s = module('sched', r)
    cfg = s.CFG
    write(s.HAND / 'contracts.json', dict(shots=[dict(id='A', size='wide', frames=73, intent='busy platform')], fps=24))
    # the authors of a scene (sched.py: session, prod); the third gets no extra pass of its own (soundlane.py)
    for nm, model, kw in (('w_codex', 'codex', {}), ('w_claude', 'claude', {}), ('w_plain', 'claude', dict(plain=True))):
        d = s.session(nm, 'Build the lamp.', 'shot A ' + nm, model=model, warm=False)
        s.prod(nm, d, 5, model=model, **kw)
    # the two versions of the hero package (sched.py, stage_shots)
    text = s.role('HERO.md', ID='BOX', SID='A', CAND='@CAND@', MIDF=37, DURATION=s.duration(73), RES='%d x %d' % (s.RX, s.RY), CROP='%d x %d' % ((min(960, s.RX, s.RY),) * 2))
    for tag, model in (('a', 'codex'), ('b', cfg['hero_second'] if (cfg['fable'] or cfg['hero_second'] == 'codex') else 'codex')):
        nm = 'r2_box_' + tag
        d = s.session(nm, text.replace('@CAND@', tag), 'round2 BOX ' + tag, model=model)
        s.prod(nm, d, cfg['r2_min'], model=model, ro=['%s:out/notes' % s.NOTES])
    # judges of both seat names (each with its control twin: `control_share` is 1 here), and an advisory seat
    for model in ('codex', 'claude'):
        lib.judge('j_' + model, 'Which is the better frame?', pics, 'better_schema.json', model=model)
    lib.judge('adv', 'Which is the better frame?', pics, 'better_schema.json', model='claude', advisory=True)
    # the critic (sched.py, stage_shots)
    text = s.fill(s.variants((s.ROLES / 'CRITIC.md').read_text()), SID='A', SIZE='wide', INTENT='busy platform',
                  PACKAGES='- BOX: the box; 12.0 % of the frame; crops: BOX_1.png, BOX_2.png', SCENE_LINE=s.SCENE_LINE, FRAME=s.frame_text(73, 'f2'),
                  RES='%d x %d' % (s.RX, s.RY), DURATION=s.duration(73), CROP='%d x %d' % ((min(960, s.RX, s.RY),) * 2))
    if NEW:
        text = lib.reader_text(text, cnames)
    d = s.new_session('crit_A', text, 'critic', files=cpics + [(s.JUDGE / 'critic_schema.json', 'schema.json')], pool=None, warm=False, agents=False)
    s.submit('crit_A', d, kind='claude', ngpu=0, minutes=cfg['critic_min'], grace=30, schema='schema.json', answer='answer.json', tools='Read')
    # research: four parts; none leaves a file here, so each is asked once more "of the other kind" (lib.research)
    lib.wait = lambda names, **kw: {n: dict(rc=1) for n in names}
    try:
        got = lib.research('A brass lamp on a desk at night.', r / 'refpack', 10, fable=cfg['fable'], pool=cfg['pool'], kit=s.KITX)
    finally:
        lib.wait = real_wait
    # the sessions of a film (film.py: stage_show, stage_edit; revfilm.py: Revision.show; lanerun.py: film_start)
    for nm, role, model, how, kw in (('show', 'showrunner', 'codex', {}, dict(minutes=15)),
                                     ('show_c', 'showrunner', 'claude', {}, dict(minutes=15, nolimit=True, topup=2)),
                                     ('edit', 'editor', 'claude', dict(warm=False), dict(ngpu=0, minutes=14)),
                                     ('edit_x', 'editor', 'codex', dict(warm=False), dict(ngpu=0, minutes=14, nolimit=True, topup=1)),
                                     ('revise', 'revision director', 'claude', dict(warm=False), dict(ngpu=0, minutes=20)),
                                     ('archive', 'archive', 'claude', dict(warm=False), dict(ngpu=0, minutes=12, web=True, topup=1)),
                                     ('archive_x', 'archive', 'codex', dict(warm=False), dict(ngpu=0, minutes=12, web=True, topup=1))):
        d = lib.new_session(nm, 'The work of the %s.' % role, role, pool=None if model == 'claude' else 'hi', **how)
        lib.submit(nm, d, kind=model, **kw)
    # the authors of the hero driver (hero.py, stage_build)
    for nm, model in (('hero_x', 'codex'), ('hero_c', 'claude')):
        d = lib.new_session(nm, 'Build the one object.', 'hero ' + nm, pool=None if model == 'claude' else 'hi', kit=s.KITX)
        kw = dict(kit=str(s.KITX))
        if model == 'claude' and cfg.get('claude_effort'):
            kw['effort'] = cfg['claude_effort']
        if model == 'claude' and cfg.get('claude_topup'):
            kw['topup'] = int(cfg['claude_topup'])
        lib.submit(nm, d, kind='claude' if model == 'claude' else 'codex', minutes=30, **kw)
    # the director's question about a shot (lanerun.py, Lanes._ask), a judge of the sound (soundlane.py, Sound.panel), a simulation author (simlane.py, Sim.start)
    second = 'claude' if cfg.get('fable') else 'codex'
    lib.judge('need_A', 'What does this shot leave untold?', [(A, 'FRAME.png')], 'infoneed_schema.json', minutes=cfg['judge_min'], model=second)
    lib.judge('sndj1_1', 'Which take fits the picture?', [(A, 'TAKE1.png'), (B, 'TAKE2.png'), (A, 'TAKE3.png')], 'soundj_schema.json',
              minutes=float(cfg.get('judge_min', 6)), model=second, advisory=True)
    d = s.session('simb', 'Write the simulation.', 'sim b', model=second)
    s.prod('simb', d, cfg['sim_min'], model=second)
    # a code task
    s.code_task('build_A', [], 'true', ngpu=0, minutes=2)
    return s, got


def clean(x, r):
    """Without what differs from one test run to the next: the folders."""
    if isinstance(x, str):
        for a, b in ((str(r), '@RUN@'), (str(root), '@ROOT@'), (str(tree), '@TREE@'), (ag['B'], '@B@')):
            x = x.replace(a, b)
        return x
    if isinstance(x, dict):
        return {k: clean(v, r) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v, r) for v in x]
    return x


def dump(r, got):
    """What the run handed out, as a node gets it. Left out: the folders' own names and the moments of the clock
    (dir, deadline, hard, born), and `question`, the fingerprint of what is all listed here."""
    out = {}
    for name in sorted(lib.C.SUB):
        t = lib.read_json(r / 'tasks' / (name + '.json'))
        assert t == lib.C.SUB[name], name
        d = r / 's' / name
        cmd, wiring = ag['command'](t, d, d / 'work')
        cmd = [str(c) for c in cmd]
        if t['kind'] == 'claude' and cmd[cmd.index('--model') + 1] == ag['SITE'].claude_model:
            cmd[cmd.index('--model') + 1] = '@CLAUDE_MODEL@'
        home = sorted(os.listdir(d / 'home'))
        out[name] = dict(task={k: v for k, v in t.items() if k not in ('dir', 'deadline', 'hard', 'born', 'question')},
                         queued=sorted(p.name for p in (r / 'q' / 'todo').glob('?_%s.json' % name)),
                         text=(d / 'PROMPT.md').read_text(), role=(d / 'inputs' / 'ROLE').read_text(), attached=lib.read_json(d / 'attachments.json'),
                         files={str(p.relative_to(d / 'inputs')): sha(p.read_bytes()) for p in sorted((d / 'inputs').rglob('*')) if p.is_file()},
                         home=home, settings=(d / 'home' / 'config.toml').read_text() if 'config.toml' in home else None, cmd=cmd, wiring=wiring)
    ev = records.film_of(r) / 'events.jsonl'
    events = [json.loads(x) for x in ev.read_text().splitlines()] if ev.exists() else []
    return clean(dict(sessions=out, research=got, log=list(LOG), left={p: homes.left(r, p) for p in HOMES},
                      out=[[e.get('task'), e.get('kind'), e.get('ngpu'), e.get('minutes')] for e in events if e.get('ev') == 'out'],
                      seats={'%s %s' % (m, a): lib.seat(m, author=a) for m in ('codex', 'claude') for a in (False, True)},
                      codex_off=lib.codex_off(), models_cfg=lib.models_cfg(dict(lib.C.CFG or {}))), r)


def gen(name, cfg, made=None, seed=False, count=None):
    r = fresh(name, cfg, made, seed, count)
    s, got = make(r)
    return r, s, dump(r, got)


def digest(d):
    return sha(json.dumps(d, sort_keys=True))


def where(a, b, at='', out=None):
    """Where two dumps differ, for the message of a check that failed: the first places, each with both values."""
    out = [] if out is None else out
    if len(out) >= 6:
        return out
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str):
            if k not in a or k not in b:
                out.append('%s/%s: only in the %s' % (at, k, 'first' if k in a else 'second'))
            else:
                where(a[k], b[k], '%s/%s' % (at, k), out)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            where(x, y, '%s[%d]' % (at, i), out)
    elif a != b:
        if isinstance(a, str) and isinstance(b, str):
            i = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
            a, b = a[max(0, i - 60):i + 120], b[max(0, i - 60):i + 120]
        out.append('%s: %r != %r' % (at, a, b))
    return out[:6]


BASE = dict(res=[256, 144], frames=9, view_s=1, control_share=1)
CONFIGS = dict(plain=dict(BASE),
               nocodex=dict(BASE, no_codex=True, claude_effort='xhigh', review_effort='high'),
               authors=dict(BASE, authors='claude', review_effort='high', claude_topup=3, topup=1, hero_second='codex'),
               readers=dict(BASE, judge_inline=False, fable=False, topup=2))

# ---------------------------------------------------------------- 1. no key, no stamp: as before the modes
ref = {}
for name, cfg in CONFIGS.items():
    r, s, ref[name] = gen(name, cfg)
    assert not (r / 'stamp.json').exists()
    for n, e in sorted(ref[name]['sessions'].items()):
        print('SESSION %-8s %-12s %-6s %s' % (name, n, e['task']['kind'], digest(e)[:16]))
    print('REST    %-8s %s' % (name, digest({k: v for k, v in ref[name].items() if k != 'sessions'})[:16]))
total = digest(ref)
print('DIGEST', total)
kinds = lambda d: sorted({e['task']['kind'] for e in d['sessions'].values()})
assert kinds(ref['plain']) == ['claude', 'cmd', 'codex'] and kinds(ref['nocodex']) == ['claude', 'cmd'], 'the configs of part 1 are what they are meant to be'
assert len(ref['plain']['sessions']) == 32, sorted(ref['plain']['sessions'])

# ---------------------------------------------------------------- 5. what the default path costs (on both trees)
# the net sees the ways a program looks at a file: each of these is one call on a path named stamp.json
(root / 'net').mkdir()
q = root / 'net' / 'stamp.json'
with Looks() as net:
    found = [q.exists(), q.is_symlink()]            # how siteconf.made looks for a stamp that is not there
MISSING = [k for k, _ in net.stamps]                # (two calls; which two is this Python's pathlib)
assert found == [False, False] and len(MISSING) == 2 and set(MISSING) <= {'os.stat', 'os.lstat'}, net.stamps
with Looks() as net:
    found = [os.path.exists(q), os.path.isfile(str(q))]
    q.write_text('{}')
    found += [q.read_text(), json.load(open(q)), q.is_file(), sorted(os.listdir(q.parent)), [x.name for x in os.scandir(q.parent)]]
    os.replace(q, q.with_name('stamp.json'))
    subprocess.run(['true'])
assert found == [False, False, '{}', {}, True, ['stamp.json'], ['stamp.json']]
assert [k for k, _ in net.stamps] == ['os.stat', 'os.stat', 'open', 'open', 'open', 'os.stat', 'os.replace', 'os.replace'], net.stamps
assert net.count.get('os.listdir') == 1 and net.count.get('os.scandir') == 1 and net.count.get('process') == 1, net.count
assert os.stat is not None and not net.real and 'call' not in (os.stat.__name__, open.__name__), 'the net is taken away again'
with Looks() as seen:
    r = fresh('counted', CONFIGS['plain'])
    s, got = make(r)
calls = dict(seen.count)
# the tree's own files. The scene checks the install again and again (release.py goes through the whole tree and reads
# every program file). A program file that is read that often with one stat and one open each time, and in no other
# way, is left out by its name; so is a name the check only passes on its way (a folder it lists, a file it looks
# at and does not read: looked at each time, never opened). So a tree with one program file, one document or one
# folder more counts the same. What is left is every other look at a file of the tree: the files a scheduler opens
# for its own work, and any name that is looked at more often than the check does.
times = seen.own.get(('open', 'common/lib.py'))
ways = {}
for (key, rel), n in seen.own.items():
    ways.setdefault(rel, {})[key] = n
checked = sorted(rel for rel, w in ways.items() if w == {'os.stat': times, 'open': times})
passed = sorted(rel for rel, w in ways.items() if set(w) <= {'os.stat', 'os.lstat', 'os.listdir'} and all(n % times == 0 for n in w.values()))
rest = sorted('%s %s %d' % (key, rel, n) for (key, rel), n in seen.own.items() if rel not in checked and rel not in passed)
print('ACCESSTREE the install is checked %s times; %d files of the tree are read for that and for nothing else, %d more names are only passed by it; every other look at a file of '
      'the tree: %d, digest %s' % (times, len(checked), len(passed), len(rest), sha(json.dumps(rest))))
assert (times, len(rest), sha(json.dumps(rest))) == (OWN['times'], OWN['rest'], OWN['digest']), \
    'a file of the tree is looked at otherwise than on the tree before the modes: %s' % json.dumps(rest)
assert len(checked) >= OWN['checked'], len(checked)     # the number of names it only passes is the runner's: a file put beside the tree's own (the site file, a site's private list) is one of them
print('ACCESSTREE %d program files more than the tree before the modes; each is read by the check of the install and by nothing else' % (len(checked) - OWN['checked']))
counted = dump(r, got)
assert counted == ref['plain'], 'the count changes no session: %s' % where(counted, ref['plain'])
looks = [(k, clean(x, r)) for k, x in seen.stamps]
print('ACCESS outside the tree', json.dumps(calls, sort_keys=True), '; at a stamp.json:', looks)
src = {n: sha(block(n)) for n in SOURCE}
assert src == SOURCE, 'common/lib.py: the text of seat() and of codex_off() is not the one of the tree before the modes: %s' % src
assert inspect.getsource(lib.seat).strip() == block('seat').strip() and inspect.getsource(lib.codex_off).strip() == block('codex_off').strip(), \
    'in a run of both tools lib.seat and lib.codex_off are the functions of that text'
each = min(timeit.repeat(lambda: lib.seat('codex'), number=200000, repeat=5)) / 200000 * 1e6
print('SEAT lib.seat in a run of both tools: %.3f us a call (the best of 5 x 200,000 calls, with the call of the lambda around it)' % each)
if not NEW:
    assert not looks and calls == ACCESS, (looks, calls)
    print('the tree before the modes: the digest and the counts above are the reference; nothing else is checked here')
    print('PASS')
    sys.exit(0)
STAMP_LOOK = [(k, '@RUN@/stamp.json') for k in MISSING]       # siteconf.made on a run without the file: p.exists() or p.is_symlink()
assert looks == STAMP_LOOK, 'a run of both tools looks at its stamp.json once, at the start, and no other stamp.json: %s' % looks
assert lib.seat is lib.SEAT['seat'] and lib.codex_off is lib.SEAT['codex_off'], 'a run of both tools: the seam is not bound'

SLURM = lambda mode: dict(backend='slurm', models=mode)


def switched(d):
    """The dump of a run of a new mode without the one field its connector switch adds. Such a run has the switch on
    (siteconf.connectors; tests/more/port_pm1_connectors.py holds it): each of its Claude tasks carries
    `no_connectors`: true, and no other task does. That is held here, so what is left can be held against a run of
    slurm and both. On a tree without the switch the dump is given as it is."""
    if not hasattr(siteconf, 'connectors'):
        return d
    out = dict(d, sessions={n: dict(e, task=dict(e['task'])) for n, e in d['sessions'].items()})
    for n, e in out['sessions'].items():
        has = e['task'].pop('no_connectors', None)
        assert has == (True if e['task']['kind'] == 'claude' else None), 'the task %s (%s) of a run of a new mode has `no_connectors`: %r' % (n, e['task']['kind'], has)
    return out


r, s, d = gen('plain_key', dict(CONFIGS['plain'], models='both'))
assert d == ref['plain'] and not (r / 'stamp.json').exists(), 'an explicit `both` in the config is the key left out: %s' % where(d, ref['plain'])
r, s, d = gen('plain_local', CONFIGS['plain'], made=dict(backend='local', models='both'))
if c2vtree.has('machine.py', tree):
    # A tree that holds the part of the local backend. That part makes the kit's text true of the machine of a local run (node/machine.py told(): AGENTS.md
    # and its copy CLAUDE.md in a session's folder). These two files are not left out: each is, byte for byte, what machine.told() makes of the same file of
    # the same session of the run on slurm, with the facts of this run. Every task, text, role, command, home and every other file is the one of that run.
    import machine  # noqa: E402
    KIT_TEXT = ('AGENTS.md', 'CLAUDE.md')
    REAL_TOLD, FACTS_OF = machine.told, machine.read(r)
    rest = lambda x: dict(x, sessions={n: dict(v, files={k: (h if k not in KIT_TEXT else 'the kit\'s text') for k, h in v['files'].items()}) for n, v in x['sessions'].items()})      # noqa: E731

    def kit_text(run, snap):
        """The sessions of a local run whose kit text is not what machine.told() makes of the slurm run's: [session/file]. And how many were held."""
        wrong, held = [], 0
        for n, v in sorted(snap['sessions'].items()):
            for k in KIT_TEXT:
                if k in v['files']:
                    mine, base = (run / 's' / n / 'inputs' / k).read_text(), (root / 'plain' / 's' / n / 'inputs' / k).read_text()
                    held += 1
                    if mine != REAL_TOLD(base, FACTS_OF) or sha(mine.encode()) != v['files'][k]:
                        wrong.append('%s/%s' % (n, k))
        return wrong, held

    wrong, held = kit_text(r, d)
    told = sorted({k for n, v in d['sessions'].items() for k, h in v['files'].items() if ref['plain']['sessions'].get(n, {}).get('files', {}).get(k) != h})
    assert rest(switched(d)) == rest(ref['plain']) and set(told) <= set(KIT_TEXT), \
        'the stamp of another backend with `both` changes a session in more than the kit\'s text about the machine: %s' % where(rest(switched(d)), rest(ref['plain']))
    assert not wrong and held >= 2 and told, 'the kit\'s text of a local run is not what machine.told() makes of the text of a run on slurm: %s (%d held, differing: %s)' % (wrong, held, told)
    # the plant: a local run that changes one other byte of what a session is told (one letter outside the two places machine.told() sets) is seen
    OUTSIDE = []

    def planted(text, facts):
        out = REAL_TOLD(text, facts)
        OUTSIDE.append(len(os.path.commonprefix([text, out])))      # what stands before the first place machine.told() sets is the kit's own text: the first letter is outside
        return ('X' if out[0] != 'X' else 'Y') + out[1:]

    machine.told = planted
    try:
        r2, s2, d2 = gen('plain_local_plant', CONFIGS['plain'], made=dict(backend='local', models='both'))
    finally:
        machine.told = REAL_TOLD
    wrong2, held2 = kit_text(r2, d2)
    assert OUTSIDE and min(OUTSIDE) >= 1, 'the plant changed a letter inside the first place machine.told() sets'
    assert rest(switched(d2)) == rest(ref['plain']) and held2 == held and len(wrong2) == held, 'a local run that changes one byte more of the kit\'s text is not seen: %s of %d' % (wrong2, held2)
    print('LOCAL a run of the backend local in the mode both, on a tree with the part of that backend: the sessions differ from a run on slurm in %s only, and '
          'each of these %d files is byte for byte what machine.told() makes of the slurm run\'s file; one byte changed outside its two places is seen (plant, %d of %d)'
          % (told, held, len(wrong2), held2))
else:
    assert switched(d) == ref['plain'], 'the stamp of another backend with `both` changes no session: %s' % where(switched(d), ref['plain'])
    print('LOCAL a run of the backend local in the mode both: every session is the one of a run on slurm, but for the field of the connector switch on each Claude task (this tree has no part of that backend)')
assert lib.models_mode() == 'both' and not lib.claude_off() and not lib.codex_off() and lib.models_note('HERO.md') == ''
row = dict(model='claude')
assert lib.sat_by(row, 'claude') is row and row == dict(model='claude'), 'a run of both tools: a row is left as it is'
for kind, want in (('claude', (None, 'cli default')), ('codex', (None, 'home'))):
    assert lib.review_effort(kind) == want, (kind, lib.review_effort(kind))
try:
    lib.review_effort()
    raise AssertionError('a run of both tools has two kinds of session that review: the caller must say which')
except ValueError:
    pass

# the seam is bound by the stamp of the run that starts, and taken away by the next run of both tools
for i, (made, own) in enumerate(((None, (True, True)), (SLURM('codex'), (False, True)), (dict(backend='local', models='both'), (True, True)),
                                 (SLURM('claude'), (True, False)), (dict(backend='local', models='codex'), (False, True)), (None, (True, True)))):
    r = fresh('bound_%d' % i, dict(BASE), made=made)
    assert (lib.seat is lib.SEAT['seat'], lib.codex_off is lib.SEAT['codex_off']) == own, (made, lib.seat, lib.codex_off)
    mode = (made or {}).get('models', 'both')
    assert [lib.seat('codex'), lib.seat('claude'), lib.seat('codex', author=True), lib.codex_off(), lib.codex_off({})] == \
        dict(both=['codex', 'claude', 'codex', False, False], codex=['codex'] * 3 + [False, False], claude=['claude'] * 3 + [True, True])[mode], mode
# a program that is bound to a run by hand and never starts (a test, a reader): the first question about the mode reads the stamp and binds
r = fresh('bound_x', dict(BASE), made=SLURM('codex'))
siteconf._made.clear()
lib._MADE.clear()
lib.bind({})
assert lib.seat is lib.SEAT['seat'] and lib.models_mode() == 'codex' and lib.seat is not lib.SEAT['seat'] and lib.seat('claude') == 'codex'
r = fresh('bound_y', dict(BASE))
assert lib.seat is lib.SEAT['seat'] and lib.seat('claude') == 'claude'
# a name bound for a run of one tool never answers for another run: it sees that the process works on another run now
# (bound by hand, no question about the mode in between) and binds for that one before it answers
rc, rb, rl = fresh('two_codex', dict(BASE), made=SLURM('codex')), root / 'two_both', root / 'two_claude'
for x, made in ((rb, None), (rl, SLURM('claude'))):
    x.mkdir()
    write(x / 'config.json', dict(BASE))
    if made:
        write(x / 'stamp.json', made)
codex_seat, claude_off_fn = lib.seat, None
assert codex_seat is lib.ONE['seat'] and codex_seat('claude') == 'codex'
lib.C.RUN, lib.C.CFG = rb, None                     # by hand, as redo.py and four other programs bind a run
assert codex_seat('claude') == 'claude' and lib.seat is lib.SEAT['seat'] and lib.codex_off is lib.SEAT['codex_off'], 'the name kept from the Codex run answers for the run of both, and the seam is the tree\'s own again'
lib.C.RUN, lib.C.CFG = rc, None
assert lib.models_mode() == 'codex' and lib.seat is lib.ONE['seat']
lib.C.RUN, lib.C.CFG = rl, None
assert lib.seat('codex') == 'claude' and lib.seat is lib.SEAT['seat'] and lib.codex_off is lib.ONE['codex_off'], 'from a Codex run to a Claude run'
claude_off_fn = lib.codex_off
lib.C.RUN, lib.C.CFG = rb, None
assert claude_off_fn() is False and lib.codex_off is lib.SEAT['codex_off'] and lib.seat('codex') == 'codex', 'from a Claude run to a run of both'
lib.C.RUN, lib.C.CFG = rc, None
lib.own_stamp()
lib.C.RUN = None                                    # a program bound to no run
assert codex_seat('claude') == 'claude' and lib.seat is lib.SEAT['seat'] and lib.models_mode() == 'both'
# another run that is asked about (a film about its scene, a reader) binds nothing
r = fresh('two_asker', dict(BASE))
assert lib.models_mode(rc) == 'codex' and lib.claude_off(rc) and lib.review_effort(run=rc) == ('high', 'models: codex') and lib.run_stamp(rl) == SLURM('claude')
assert lib.seat is lib.SEAT['seat'] and lib.codex_off is lib.SEAT['codex_off'] and lib.models_mode() == 'both' and lib.BOUND == [str(r), None]
# a test of the tree that stands in for lib.seat in a run of both keeps its stand-in: nothing is assigned there
stand = lambda model, author=False, film_cfg=None: 'stand-in'      # noqa: E731
lib.seat = stand
try:
    r = fresh('two_stand', dict(BASE))
    assert lib.models_mode() == 'both' and lib.seat is stand and lib.seat('codex') == 'stand-in'
finally:
    lib.seat = lib.SEAT['seat']
# a run without a stamp is a run of both whatever the site names: the site is not asked
r = fresh('site_codex', dict(BASE))
names3 = ('site', 'models_mode', 'stamp')
kept3 = {n: getattr(siteconf, n) for n in names3}


def asked_site(*a, **kw):
    raise AssertionError('the site was asked for the mode of a run that has no stamp')


for n in names3:
    setattr(siteconf, n, asked_site)
try:
    siteconf._made.clear()
    lib._MADE.clear()
    lib.bind(SLURM('codex'))                        # (as if the site had named the mode codex for this process)
    lib.start_mode()
    assert lib.models_mode() == 'both' and lib.seat is lib.SEAT['seat'] and lib.codex_off is lib.SEAT['codex_off'] and lib.seat('claude') == 'claude'
finally:
    for n in names3:
        setattr(siteconf, n, kept3[n])
del codex_seat, claude_off_fn, stand

# ---------------------------------------------------------------- 2. `claude`: the path of `no_codex`
NOTE = lib.ONE_MODEL['HERO.md']


def without_marks(d):
    """A dump of a run of one tool without what such a run says besides its sessions: the sentence in the hero's
    text, `tool` on a row (and in the line of the log that prints the rows), the lines of the log about the mode."""
    def walk(x):
        if isinstance(x, str):
            return re.sub(r", 'tool': '(codex|claude)'", '', x.replace(NOTE, ''))
        if isinstance(x, dict):
            return {k: walk(v) for k, v in x.items() if k != 'tool'}
        if isinstance(x, list):
            return [walk(v) for v in x if not (isinstance(v, str) and '(models mode' in v)]
        return x
    return walk(d)


for name, cfg, same_as in (('claude_stamp', CONFIGS['plain'], dict(CONFIGS['plain'], no_codex=True)), ('claude_twice', CONFIGS['nocodex'], None)):
    r, s, d = gen(name, cfg, made=SLURM('claude'))
    assert lib.models_mode() == 'claude' and lib.codex_off() and not lib.claude_off() and lib.seat('codex') == 'claude'
    want = ref['nocodex'] if same_as is None else gen(name + '_key', same_as)[2]
    assert kinds(d) == ['claude', 'cmd'], kinds(d)
    assert without_marks(switched(d)) == want, 'the mode `claude` is `no_codex` and nothing else (but the field of the connector switch): %s: %s' % (name, where(without_marks(switched(d)), want))
    assert d != want and d['sessions']['r2_box_b']['text'].count(NOTE.strip()) == 1 and d['sessions']['w_claude']['text'] == want['sessions']['w_claude']['text']
    assert all(row['tool'] == 'claude' and row['model'] in ('codex', 'claude') for row in d['research'].values()), d['research']
    assert sum('both asks are claude sessions (models mode claude)' in x for x in d['log']) == 4, d['log']
    assert seats_said(d['log'], 'claude') == ['archive_model ("codex")', 'gfx_model ("codex")', 'revise_model ("codex")', 'show_model ("codex")'], d['log']
    homes_said = [x for x in d['log'] if 'no prepared home of this run is taken' in x]
    assert len(homes_said) == 1 and '--hi, --med, --ult, --effort, --med-effort and --model is not used (models mode claude)' in homes_said[0], homes_said
r = fresh('claude_codex_keys', dict(BASE, topup=2, pool='hi', home_reserve=5, fable=False), made=SLURM('claude'))
assert [x for x in LOG if x.endswith('and these config keys are not used: topup, pool, home_reserve (models mode claude)')], LOG
assert seats_said(LOG, 'claude') == ['archive_model ("codex")', 'closure_seat ("codex")', 'editor_model ("codex")', 'gfx_model ("codex")', 'hero_second ("codex")',
                                     'plan_readers ("codex")', 'revise_model ("codex")', 'show_model ("codex")'], LOG      # (`fable` off: every seat has the name `codex`)
r = fresh('claude_effort', dict(BASE, review_effort='max'), made=SLURM('claude'))
assert lib.review_effort() == lib.review_effort('claude') == ('max', 'review_effort')
r = fresh('claude_default', dict(BASE), made=SLURM('claude'))
assert lib.review_effort() == (None, 'cli default') and lib.sat_by(dict(model='codex'), 'codex') == dict(model='codex', tool='claude')

# ---------------------------------------------------------------- 3. `codex`: every seat is kept and sat by a Codex session
REVIEW = ('judge', 'critic')
WRITERS_OF_CLAUDE = ('w_claude', 'w_plain', 'r2_box_b', 'ref_cinema', 'ref_meaning', 'ref2_facts', 'ref2_look', 'show_c', 'edit', 'revise', 'archive', 'hero_c', 'simb')
REVIEWERS_OF_CLAUDE = ('j_claude', 'j_claudek', 'adv', 'crit_A', 'need_A', 'sndj1_1')


def codex_run(name, cfg, seed, effort, effort_from, both):
    """A run of Codex sessions only, held against the run of both tools with the same config (both)."""
    r, s, d = gen(name, cfg, made=SLURM('codex'), seed=seed)
    was = both['sessions']
    now = d['sessions']
    assert lib.models_mode() == 'codex' and lib.claude_off() and not lib.codex_off()
    assert set(now) == set(was), 'every seat is there under its name: %s' % sorted(set(now) ^ set(was))
    assert kinds(d) == ['cmd', 'codex'], kinds(d)
    by_role = {}
    for n, e in now.items():
        word = e['role'].split()[0]
        by_role.setdefault(word, []).append(e['task']['kind'])
    print('MODE codex %-10s %d sessions by role: %s' % (name, len(now), ', '.join('%s %d %s' % (k, len(v), '+'.join(sorted(set(v)))) for k, v in sorted(by_role.items()))))
    assert all(set(v) == ({'cmd'} if k == 'code' else {'codex'}) for k, v in by_role.items()), by_role
    assert d['out'] and all(kind == now[task]['task']['kind'] for task, kind, _, _ in d['out']), 'the event of each task says the tool that runs it'
    assert d['seats'] == {'codex False': 'codex', 'codex True': 'codex', 'claude False': 'codex', 'claude True': 'codex'} and d['models_cfg'] == {}
    assert lib.review_effort() == lib.review_effort('codex') == (effort, effort_from), lib.review_effort()
    high = clean(toml('med').replace('"medium"', '"%s"' % effort), r)       # (as the dump is: without the folders' own names)
    writer = clean(toml(cfg.get('pool', 'hi')), r)
    assert high != clean(toml('med'), r) and high.count(effort) == 1
    for n, e in now.items():
        t, old = e['task'], was[n]
        assert not [k for k in lib.CLAUDE_ONLY + ('cache_5m',) if k in t], (n, t)
        assert e['cmd'][:4] == old['cmd'][:4] and (t['kind'] == 'cmd' or e['cmd'][4] == 'codex'), (n, e['cmd'][:6])
        review = e['role'].strip() in REVIEW
        if t['kind'] == 'cmd':
            assert e == old, n
            continue
        assert e['home'] == ['auth.json', 'config.toml'] and e['settings'] == (high if review else writer), (n, e['settings'])
        if old['task']['kind'] == 'codex':          # it was a Codex session before: it is the same session, but for the effort of a judge and the hero's text
            want = dict(old, settings=high) if review else old
            if n.startswith('r2_box_'):
                assert e['text'].count(NOTE.strip()) == 1 and e['text'].replace(NOTE, '') == old['text'], n
                want = dict(want, text=e['text'])
            assert e == want, 'a Codex session of a run of both tools is the same session in a run of Codex alone: %s: %s' % (n, where(e, want))
        else:
            assert n in WRITERS_OF_CLAUDE + REVIEWERS_OF_CLAUDE and review == (n in REVIEWERS_OF_CLAUDE), n
            kept = {k: v for k, v in old['task'].items() if k not in lib.CLAUDE_ONLY + ('cache_5m', 'kind', 'topup', 'images')}
            assert {k: v for k, v in t.items() if k not in ('kind', 'topup', 'images', 'dropped')} == kept, (n, t, old['task'])
            assert e['files'] == old['files'] and e['attached'] == old['attached'] and e['queued'] == old['queued'] and e['role'] == old['role'], n
            # what the session got, in one line; and what its caller asked for and it did not get is in its task
            asked = {'crit_A': dict(tools='Read'), 'hero_c': dict(effort=cfg['claude_effort']) if cfg.get('claude_effort') else None}.get(n)
            assert t.get('dropped') == asked, (n, t)
            print('GOT %-10s %-11s %-18s home %s at %s; pictures %s; schema %s; web %s; extra passes %s; dropped %s; was: %s' % (
                name, n, e['role'].strip(), e['settings'].split('"')[1].replace('stand-in-', ''), e['settings'].split('"')[3], t.get('images'), t.get('schema'),
                t.get('web'), t.get('topup'), t.get('dropped'), {k: old['task'][k] for k in ('kind',) + lib.CLAUDE_ONLY + ('topup',) if k in old['task']}))
    # the writers: a home of the run's pool, no effort of their own, the extra passes of a Codex author
    for n in ('w_claude', 'r2_box_b', 'simb'):
        assert now[n]['task'].get('topup') == (int(cfg['topup']) if cfg.get('topup') else None), (n, now[n]['task'])
    assert 'topup' not in now['w_plain']['task'] and now['show_c']['task']['topup'] == 2 and now['hero_c']['task'].get('topup') == cfg.get('claude_topup')
    assert now['w_claude']['text'] == was['w_claude']['text'] and now['edit']['text'] == was['edit']['text']
    for n in ('ref_cinema', 'ref_meaning', 'ref2_facts', 'ref2_look', 'archive'):
        assert now[n]['task']['web'] is True and now[n]['cmd'][4:6] == ['codex', '--search'], (n, now[n]['cmd'])
    assert all(row['tool'] == 'codex' for row in d['research'].values()) and [d['research'][k]['model'] for k in ('facts', 'look', 'cinema', 'meaning')] == ['claude', 'claude', 'codex', 'codex']
    assert sum('both asks are codex sessions (models mode codex)' in x for x in d['log']) == 4, d['log']
    # the reviewers: both panels are picture questions of pool med, with the pictures attached and the answer in the form of the schema
    for n in ('j_codex', 'j_claude', 'j_codexk', 'j_claudek', 'adv'):
        e = now[n]
        assert e['text'] == 'Which is the better frame?' and e['task']['images'] == e['task']['images'][:2] and len(e['task']['images']) == 2, (n, e['task'])
        assert e['task']['schema'] == 'schema.json' and e['task']['answer'] == 'answer.json' and e['task']['ngpu'] == 0, e['task']
        assert e['cmd'][4:] == ['codex', 'exec', '--dangerously-bypass-approvals-and-sandbox', '--skip-git-repo-check', '-C', '@B@/work', '--json',
                                '-i', '@B@/work/' + e['task']['images'][0], '-i', '@B@/work/' + e['task']['images'][1],
                                '--output-schema', '@B@/work/schema.json', '-o', '@B@/work/answer.json', '-'], (n, e['cmd'])
    alike = json.loads(json.dumps(now['j_codex']).replace('j_codex', 'j_claude'))
    assert now['j_claude'] == alike, 'the two panels are asked alike, but for the name of the seat: %s' % where(now['j_claude'], alike)
    for n, pictures, schema in (('need_A', ['FRAME.png'], 'infoneed_schema.json'), ('sndj1_1', ['TAKE1.png', 'TAKE2.png', 'TAKE3.png'], 'soundj_schema.json')):
        e = now[n]
        assert e['task']['images'] == pictures and e['files']['schema.json'] == sha((tree / 'judge' / schema).read_bytes()) and e['settings'] == high, (n, e['task'])
        assert e['cmd'][11:] == [x for p in pictures for x in ('-i', '@B@/work/' + p)] + ['--output-schema', '@B@/work/schema.json', '-o', '@B@/work/answer.json', '-'], e['cmd']
    e = now['crit_A']
    assert lib.READ_LINE in was['crit_A']['text'] and lib.READ_LINE not in e['text'] and 'Read tool' not in e['text']
    assert e['text'] == was['crit_A']['text'].replace(lib.READ_LINE, lib.SENT_LINE % 'frame.jpg, BOX_1.png, BOX_2.png'), 'the critic text differs by its one sentence about the tool'
    assert e['task']['images'] == cnames and was['crit_A']['task']['tools'] == 'Read' and 'images' not in was['crit_A']['task']
    assert e['cmd'][11:] == ['-i', '@B@/work/frame.jpg', '-i', '@B@/work/BOX_1.png', '-i', '@B@/work/BOX_2.png', '--output-schema', '@B@/work/schema.json',
                             '-o', '@B@/work/answer.json', '-'], e['cmd']
    # no other home has changed: the prepared ones that are left, and what the seed gives the homes to come
    took = dict(hi=sum(1 for e in now.values() if e['task']['kind'] == 'codex' and e['role'].strip() not in REVIEW),
                med=sum(1 for e in now.values() if e['role'].strip() in REVIEW))
    assert d['left'] == {p: HOMES[p] - took[p] for p in HOMES} and took == dict(hi=23, med=8), (d['left'], took)
    if seed:
        assert all(homes.seed_settings(r, p) == toml(p) for p in HOMES) and homes.seed_login(r) == b'{}', 'the seed is what mkrun.py made'
        assert not homes.waiting(r, 'med') and not homes.waiting(r, 'hi')
    else:
        for p in HOMES:
            rest = sorted((r / 'homes' / p).iterdir())
            assert len(rest) == d['left'][p] and all((h / 'config.toml').read_text() == toml(p) and (h / 'auth.json').read_bytes() == b'{}' for h in rest), p
    return r, s, d


r, s, dx = codex_run('codex_plain', CONFIGS['plain'], False, 'high', 'models: codex', ref['plain'])
assert not [x for x in dx['log'] if 'no Claude session is started' in x], 'no key of the Claude sessions is set: nothing is said'
# the seats that keep the name `claude` by their default are said once, each with the tool that sits
assert seats_said(dx['log'], 'codex') == ['closure_seat ("claude")', 'editor_model ("claude")', 'hero_second ("claude")', 'plan_readers ("claude")'], dx['log']
assert len([x for x in dx['log'] if x.startswith('seat ')]) == 4, dx['log']
assert not [x for x in ref['plain']['log'] if x.startswith('seat ') or 'models mode' in x], 'a run of both tools says none of it'
# nothing holds one of the four functions of the seam but the module itself and its two tables: no caller took one
# before the seam was bound (a default argument, a table, a partial, a name set at import, a module's own copy)
import gc
import types


def holders(fn):
    out = []
    for x in gc.get_referrers(fn):
        if x is vars(lib) or x is lib.SEAT or x is lib.ONE or isinstance(x, types.FrameType) or x is HELD or x is globals():
            continue
        out.append('%s %s' % (type(x).__name__, (x.get('__name__') or sorted(x)[:4]) if isinstance(x, dict) else repr(x)[:80]))
    return out


HELD = [lib.SEAT['seat'], lib.SEAT['codex_off'], lib.ONE['seat'], lib.ONE['codex_off']]
assert lib.seat is lib.ONE['seat'] and lib.codex_off is lib.SEAT['codex_off'], 'this process works on a run of Codex sessions only, with every module of a scene loaded'
for fn in HELD:
    assert holders(fn) == [], 'something keeps %s besides lib: %s' % (fn.__name__, holders(fn))
table = dict(first=lib.seat)                        # (the check sees a table that holds one: this is what it is for)
assert holders(lib.ONE['seat']) == ["dict ['first']"], holders(lib.ONE['seat'])
del table

# a ballot counts when the tool of the run answered it, in a seat of either name
lib.cfg('control_share')
lib.C.CFG['control_share'] = 0


def deliver(name, kind):
    d = r / 's' / name
    shutil.copytree(d / 'inputs', d / 'gen')
    (d / 'work').unlink()
    (d / 'work').symlink_to('gen')
    write(d / 'work/answer.json', valid)
    write(r / 'q/done' / (name + '.json'), dict(name=name, rc=0, kind=kind, question=lib.C.SUB[name]['question'], generation='gen'))


def seat(name, model, answered):
    q = (name, 'Which?', pics, 'better_schema.json', model)
    lib.judge(*q[:4], model=model)
    seen = []

    def wait(names):
        for n in names:
            deliver(n, answered[len(seen)])
            seen.append(n)
    lib.wait = wait
    try:
        return lib.judged([q])[name], seen
    finally:
        lib.wait = real_wait


assert seat('b1', 'claude', ['codex']) == (valid, ['b1']), 'the ballot of the Codex session that sat in a seat named claude counts'
assert seat('b2', 'codex', ['codex']) == (valid, ['b2'])
assert seat('b3', 'claude', ['claude', 'codex']) == (valid, ['b3', 'b3r']), 'a ballot that a Claude session answered is not the one that was asked: the seat is asked again'
assert (r / 's' / 'b3r' / 'home' / 'config.toml').read_text().count('"high"') == 1, 'the seat that is asked again reviews at the same effort'

# a session made once is returned as it is: its home is not written again
before = (r / 's' / 'j_claude' / 'home' / 'config.toml').stat().st_mtime_ns
lib.judge('j_claude', 'Which is the better frame?', pics, 'better_schema.json', model='claude')
assert (r / 's' / 'j_claude' / 'home' / 'config.toml').stat().st_mtime_ns == before

# the same with the keys of the Claude sessions set, an effort named, judges that would open their files, homes from the seed
KEYS = dict(BASE, review_effort='xhigh', claude_effort='max', claude_topup=3, topup=1, judge_inline=False, judge_max_px=1280)
r, s, dy = codex_run('codex_keys', KEYS, True, 'xhigh', 'review_effort', gen('both_keys', KEYS, seed=True)[2])
said = [x for x in dy['log'] if 'no Claude session is started' in x]
assert len(said) == 1 and said[0].endswith('these config keys are not used: claude_effort, claude_topup, judge_inline, judge_max_px'), dy['log']
assert dy['sessions']['j_claude']['text'] == 'Which is the better frame?' and 'tools' not in dy['sessions']['j_claude']['task'], 'no judge is told of a Read tool'

# ---------------------------------------------------------------- 4. the pieces
# an effort is used as it is written: no word is changed into another
for word in ('low', 'medium', 'high', 'xhigh', 'max', 'ultra'):
    r = fresh('effort_' + word, dict(BASE, review_effort=word), made=SLURM('codex'))
    assert lib.review_effort() == (word, 'review_effort')
    d = lib.judge('j', 'Which?', pics, 'better_schema.json', model='claude')
    assert (d / 'home' / 'config.toml').read_text() == toml('med').replace('"medium"', '"%s"' % word), word
    assert 'effort' not in lib.C.SUB['j'], 'the effort of a Codex session is its home\'s, not an option of its task'
    other = fresh('asked_' + word, dict(BASE), made=SLURM('claude'))
    assert lib.review_effort(run=r) == (word, 'review_effort') and lib.review_effort('codex', run=r) == (word, 'review_effort'), 'another run is asked by its folder'
    assert lib.models_mode(r) == 'codex' and lib.claude_off(r) and lib.models_mode() == 'claude'

# review_home: a home without the file is left alone; a home made another way gets the line first
r = fresh('homes', dict(BASE), made=SLURM('codex'))
h = root / 'h1'
h.mkdir()
lib.review_home(h)
assert not os.listdir(h)
(h / 'config.toml').write_text('model = "m"\n\n[projects."/x"]\ntrust_level = "trusted"\n')
lib.review_home(h)
assert (h / 'config.toml').read_text() == 'model_reasoning_effort = "high"\nmodel = "m"\n\n[projects."/x"]\ntrust_level = "trusted"\n'
lib.review_home(h)
assert (h / 'config.toml').read_text().count('model_reasoning_effort') == 1

# codex_options: what only the Claude CLI takes is left out; a reader of its folder gets its pictures attached, in order
d = lib.new_session('opt', 'Look.', 'critic', files=cpics + [(tree / 'judge' / 'critic_schema.json', 'schema.json')], pool=None, warm=False, agents=False)
assert lib.codex_options(d, dict(tools='Read', schema='schema.json', answer='answer.json', effort='max', model='m', max_px=1280, web=True)) == \
    dict(schema='schema.json', answer='answer.json', web=True, images=cnames, dropped=dict(tools='Read', effort='max', model='m', max_px=1280))
assert lib.codex_options(d, dict(tools='', images=['BOX_1.png'], max_px=1280)) == dict(images=['BOX_1.png'], dropped=dict(tools='', max_px=1280)), 'pictures that were named stay as named'
assert lib.codex_options(d, dict(tools='Glob,Grep', topup=1)) == dict(topup=1, dropped=dict(tools='Glob,Grep')) and lib.codex_options(d, dict(ro=['/x:ref'])) == dict(ro=['/x:ref'])
d = lib.new_session('opt2', 'Read the plan.', 'reader', files=[(tree / 'judge' / 'critic_schema.json', 'schema.json')], pool=None, warm=False, agents=False)
assert lib.codex_options(d, dict(tools='Read', schema='schema.json')) == dict(schema='schema.json', dropped=dict(tools='Read')), 'no picture in the folder: nothing is attached'
lib.submit('opt2', d, kind='claude', ngpu=0, minutes=5, schema='schema.json', answer='answer.json', tools='Read', effort='low')
t = lib.read_json(r / 'tasks' / 'opt2.json')
assert t['kind'] == 'codex' and t['dropped'] == dict(tools='Read', effort='low') and 'tools' not in t and 'effort' not in t, t
assert lib.submit('opt2', d, kind='claude', ngpu=0, minutes=5, schema='schema.json', answer='answer.json', tools='Read', effort='low') == t, 'asked again (a scheduler that starts again): the same task'

# a control twin that is not asked because the homes of pool med that are left are kept for the seats that count
# (`home_reserve`). The rule goes by the tool that sits, not by the name of the seat: in a run of Codex sessions
# only the twins of both panels take such a home, so both are held to the reserve; in a run of both tools the twin
# of a seat named `claude` takes none and is asked. Each twin that is not asked is handed to onemodel.dropped
# (the record of a run of one tool; it writes nothing in a run of both), and so is one whose session cannot be made.
WHY = 'no prepared home was left for it'
real_dropped, real_ask, said = lib.onemodel.dropped, lib._ask, []
lib.onemodel.dropped = lambda name, why: said.append((name, why))
try:
    for name, made, twins, lost in (('twins_codex', SLURM('codex'), ['t0k'], ['t1', 't2', 't3']), ('twins_both', None, ['t0k', 't1k', 't3k'], ['t2'])):
        r = fresh(name, dict(BASE), made=made, count=dict(hi=2, med=lib.HOME_RESERVE + 2))
        del said[:]
        for i, model in enumerate(('codex', 'claude', 'codex', 'claude')):
            lib.judge('t%d' % i, 'Which?', pics, 'better_schema.json', model=model)
        print('TWINS %-11s seats t0 codex, t1 claude, t2 codex, t3 claude; homes of pool med: %d, reserve %d; twins asked: %s; not asked: %s' % (
            name, lib.HOME_RESERVE + 2, lib.HOME_RESERVE, sorted(lib.C.CTL), [n for n, _ in said]))
        assert sorted(lib.C.CTL) == twins and said == [(n, WHY) for n in lost], (name, sorted(lib.C.CTL), said)
        assert sorted(n for n in lib.C.SUB if not n.endswith('k')) == ['t0', 't1', 't2', 't3'], 'every seat that counts is asked'
        assert {lib.C.SUB[n]['kind'] for n in lib.C.SUB} == ({'codex'} if made else {'codex', 'claude'})
    r = fresh('twins_fail', dict(BASE), made=SLURM('codex'))
    del said[:]

    def no_home(name, *a, **kw):
        if name.endswith('k'):
            raise lib.NoHome('none for ' + name)
        return real_ask(name, *a, **kw)
    lib._ask = no_home
    lib.judge('t9', 'Which?', pics, 'better_schema.json', model='claude')
    assert said == [('t9', "NoHome('none for t9k')")] and 't9' in lib.C.SUB and not lib.C.CTL, said
finally:
    lib.onemodel.dropped, lib._ask = real_dropped, real_ask

# the homes of a run of Codex sessions only. mkrun.py lets each pool of such a run make homes.for_mode(N, 'codex'),
# twice the N asked for: the seats named `claude` take homes too. With mkrun.py's own default numbers for the
# mode, this file's scene (every kind of session, every pair seat with a control twin) asks every control: nothing
# is handed to onemodel.dropped, no seat is refused a home.
text = c2vtree.find('mkrun.py', tree).read_text()
assert "a.add_argument('--hi', type=int, default=80); a.add_argument('--med', type=int, default=400)" in text
assert "want = {name: (homes.for_mode(n, 'codex'), effort) for name, (n, effort) in want.items()}" in text
DEFAULT = {p: homes.for_mode(n, 'codex') for p, n in dict(hi=80, med=400).items()}
took_both = {p: HOMES[p] - ref['plain']['left'][p] for p in HOMES}
took_codex = {p: HOMES[p] - dx['left'][p] for p in HOMES}
real_dropped, said = lib.onemodel.dropped, []
lib.onemodel.dropped = lambda name, why: said.append((name, why))
try:
    r, s, d = gen('size_codex', CONFIGS['plain'], made=SLURM('codex'), seed=True, count=DEFAULT)
finally:
    lib.onemodel.dropped = real_dropped
print('HOMES this scene takes hi %(hi)d, med %(med)d in a run of both tools' % took_both, 'and hi %(hi)d, med %(med)d in a run of Codex sessions only;' % took_codex,
      'mkrun.py default for that mode: hi %(hi)d, med %(med)d;' % DEFAULT, 'controls not asked: %s' % (said or 'none'))
assert DEFAULT == dict(hi=160, med=800) and not said, said
assert set(d['sessions']) == set(dx['sessions']) and {'j_codexk', 'j_claudek'} <= set(d['sessions']) and kinds(d) == ['cmd', 'codex']
assert d['left'] == {p: DEFAULT[p] - took_codex[p] for p in HOMES} and min(d['left'].values()) >= lib.HOME_RESERVE, d['left']
r = fresh('homes2', dict(BASE), made=SLURM('codex'))

# reader_text: only the one sentence, only in the mode `codex`; a text without it is refused there
text = 'All files are here. %s\n\n- `frame.jpg`' % lib.READ_LINE
assert lib.reader_text(text, ['a.png', 'b.png']) == 'All files are here. They are attached to this message as well, in this order: a.png, b.png. Look at every one of them before you answer.\n\n- `frame.jpg`'
for bad in ('No sentence about a tool.', text + ' ' + lib.READ_LINE):
    try:
        lib.reader_text(bad, ['a.png'])
        raise AssertionError('a text this function does not know is refused')
    except ValueError:
        pass
assert (tree / 'roles' / 'CRITIC.md').read_text().count(lib.READ_LINE) == 1, 'roles/CRITIC.md has the sentence once'
src = c2vtree.find('sched.py', tree).read_text()
assert src.count("lib.reader_text(text, [n for _, n in pics])") == 1 and src.index('lib.reader_text(') < src.index("new_session('crit_'"), 'the scene driver makes the critic text through it'
assert src.count('t += lib.models_note(name)') == 1

# models_note, sat_by
assert lib.models_note('HERO.md') == NOTE and lib.models_note('R2.md') == '' and 'different model' in (tree / 'roles' / 'HERO.md').read_text()
assert lib.sat_by(dict(model='claude'), 'claude', author=True) == dict(model='claude', tool='codex') and lib.sat_by(dict(model='codex'), 'codex') == dict(model='codex', tool='codex')

# nothing here asks the site after the start: the mode is the run's own
names = ('site', 'models_mode', 'stamp')
kept = {n: getattr(siteconf, n) for n in names}


def no_site(*a, **kw):
    raise AssertionError('the site file was asked after the start')


for n in names:
    setattr(siteconf, n, no_site)
try:
    assert lib.models_mode() == 'codex' and lib.claude_off() and not lib.codex_off() and lib.seat('claude', author=True) == 'codex'
    assert lib.review_effort() == ('high', 'models: codex') and lib.models_note('HERO.md') and lib.sat_by({}, 'claude') == dict(tool='codex')
    d = lib.judge('late', 'Which?', pics, 'better_schema.json', model='claude')
    assert lib.C.SUB['late']['kind'] == 'codex'
    d = lib.new_session('late_w', 'Build.', 'shot A', pool=None, warm=False)
    lib.submit('late_w', d, kind='claude', minutes=5, effort='max')
    assert lib.C.SUB['late_w']['kind'] == 'codex' and 'effort' not in lib.C.SUB['late_w']
finally:
    for n in names:
        setattr(siteconf, n, kept[n])

# A stamp that goes while the run works. The seam holds the stamp this process started the run with; where something of the
# run would start (lib.new_session, lib.submit, lib.hand_stamp) the keeper is asked, and when the folder no longer holds that stamp nothing is made: no session
# folder, no home taken, no task, no stamp handed on. Nothing is half-made at the refusal. The refusal is not an Exception, so no handler of an advisory step
# keeps it. The whole stamp is held: a run of one tool, and a run of the other backend in the mode both, whose mode is `both` before and after.
for run_name, made in (('gone', SLURM('codex')), ('gone_local', dict(backend='local', models='both'))):
    mode = made['models']
    r = fresh(run_name, dict(BASE), made=made)
    d0 = lib.new_session('g_made', 'Build.', 'shot A', pool=None, warm=False)         # made before the stamp goes, not queued yet
    d1 = lib.new_session('g_run', 'Build.', 'shot A', pool=None, warm=False)
    lib.submit('g_run', d1, kind='claude', minutes=5)
    sat = 'codex' if mode == 'codex' else 'claude'
    assert lib.read_json(r / 'tasks' / 'g_run.json')['kind'] == sat and lib.models_mode() == mode and lib.started_stamp() == made
    seats = lambda: (lib.models_mode(), lib.claude_off(), lib.codex_off(), lib.seat('claude'), lib.seat is lib.ONE['seat'], lib.started_stamp())      # noqa: E731
    seats_before = seats()
    (r / 'stamp.json').unlink()
    siteconf.made(r, fresh=True)                    # (the keeper is told to look, as a keeper that holds its answer to the file sees it by itself)
    tree_of = lambda: sorted((str(q.relative_to(r)), q.stat().st_size if q.is_file() else -1) for q in r.rglob('*'))      # noqa: E731
    before, left, n_log = tree_of(), {p: homes.left(r, p) for p in HOMES}, len(LOG)
    kinds = sorted(lib.read_json(q).get('kind') for q in (r / 'tasks').iterdir())
    scene = root / (run_name + '_scene')
    scene.mkdir()
    handed = dict(frames=9)
    DOORS = (('lib.new_session (a session that writes)', lambda: lib.new_session('g_new', 'Build.', 'shot A', pool=None, warm=False)),
             ('lib.new_session (a home of pool hi)', lambda: lib.new_session('g_hi', 'Build.', 'shot A', pool='hi', warm=False)),
             ('lib.new_session (a code task)', lambda: lib.new_session('g_code', 'Render.', 'code', pool=None, warm=False)),
             ('lib.submit (a session made before)', lambda: lib.submit('g_made', d0, kind='claude', minutes=5)),
             ('lib.submit (a task queued before, asked again)', lambda: lib.submit('g_run', d1, kind='claude', minutes=5)),
             ('lib.judge', lambda: lib.judge('g_j', 'Which?', pics, 'better_schema.json', model='claude')),
             ('lib.judge, advisory', lambda: lib.judge('g_a', 'Which?', pics, 'better_schema.json', model='claude', advisory=True)),
             ('lib.hand_stamp', lambda: lib.hand_stamp(scene, handed)))
    head = 'stamp changed for %s: this process started the run as backend "%s", models "%s" and %s now says nothing: the file is gone; ' % (r, made['backend'], mode, r / 'stamp.json')
    for what, door in DOORS:
        try:
            door()
        except lib.StampChanged as exc:
            assert str(exc) == head + 'nothing of the run is started until the file says the same again', str(exc)
        else:
            raise AssertionError('%s: something of the run was started after its stamp had gone' % what)
        assert tree_of() == before and {p: homes.left(r, p) for p in HOMES} == left, '%s: the refusal left something half-made: %s' % (
            what, sorted(set(tree_of()) ^ set(before))[:8])
        assert sorted(os.listdir(scene)) == [] and handed == dict(frames=9), '%s: a stamp or a mode was handed on' % what
        assert seats() == seats_before, 'what the process started with stays: %s' % (seats(),)
    assert sorted(lib.read_json(q).get('kind') for q in (r / 'tasks').iterdir()) == kinds == [sat], 'no task after the stamp went, and none of another tool: %s' % kinds
    assert len(LOG) == n_log, 'a refusal at a door logs nothing by itself: the handler of main() says it once (lib.stamp_wait): %s' % LOG[n_log:]
    write(r / 'stamp.json', made)                   # the stamp is back as it was
    try:                                            # the process that was refused, had it lived on: its keeper decides (a kept "no stamp" is not asked again)
        lib.still_made()
        lived = 'would go on'
    except lib.StampChanged:
        lived = 'would still be refused (its keeper keeps "no stamp")'
    print('DOORS a run started as %s, %s whose stamp has gone: %d doors refuse (%s); at each no session folder, no home taken, no task, no stamp handed on, '
          'and the seats stay as the process started. With the stamp back, a process that had lived on %s: every refused process ends '
          '(tests/more/port_pm1_stamp.py, ENDS), and the new process that starts goes on' % (made['backend'], mode, len(DOORS), '; '.join(w for w, _ in DOORS), lived))
    siteconf._made.clear()                          # a new process (the scheduler a node starts again): it goes on
    lib._MADE.clear()
    lib.start_mode()
    lib.still_made()
    lib.submit('g_made', d0, kind='claude', minutes=5)
    assert lib.read_json(r / 'tasks' / 'g_made.json')['kind'] == sat

# the supply of a pool, the preflight of a film and the crew of a continued scene know the key
import importlib.util
import adopt
import profiles
assert 'models' in adopt.CREW and adopt.CREW[:2] == ('no_codex', 'authors')
seen = {}
real_off = profiles.scene_off
profiles.scene_off = lambda built, research=None: seen.update(built=dict(built)) or real_off(built, research)
try:
    for film, want in ((dict(models='codex'), 'codex'), (dict(models='claude'), 'claude'), (dict(models='both'), None), ({}, None)):
        profiles.checks_off(dict(scene_runs=['A'], **film), 'film.py')
        assert seen['built'].get('models') == want, (film, seen)
finally:
    profiles.scene_off = real_off

assert REFERENCE == total, 'with no key and no stamp the sessions are not those of the tree before the modes: %s' % total
assert calls == dict(ACCESS, **{k: ACCESS.get(k, 0) + MISSING.count(k) for k in set(MISSING)}), \
    'the default path reaches the file system as the tree before the modes did, and once more for its stamp: %s' % calls
print('PASS')
