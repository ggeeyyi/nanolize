# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The composition check's own lines of config `compose_save_no_device` (checks/compose.py). No session, no GPU.

1  The start refuses a value of the key that is not true or false, with the check on and with it off.
2  Without the key and with false a save task is handed out with the plain command; with true the command says once
   that the task renders nothing, and nothing else of the task differs.
3  With the key true, the note a save task left beside its file is said in the log once for each task.
4  Without the key and with false the note is not looked for, whatever lies in its place.
5  With the key true, what lies there and is no object is one line of the log for each task, and the check goes on.
6  A whole stand-in scene with a list in the place of every save task's note ends as the scene without one.
7  What a build left out is recorded whatever the key and the note are (config `checks_record`).

Every row is held again against the check with one line changed (a plant), and must fail there at its own sentence.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'tests/core'))
from fixture import *  # noqa: E402,F403

KEY = 'compose_save_no_device'
NOTE = 'save_note.json'
WORDS = KEY + ' must be true or false'
PLAIN = ('cd ~/work && OPENBLAS_NUM_THREADS=1 blender -b --factory-startup --disable-autoexec -t 8 --python-exit-code 1'
         ' -P out/build.py -P ~/kit/compose_scan.py -- --shot S1 --no-shot > out/build.log 2>&1')
WITH = PLAIN.replace(' blender -b ', ' C2V_NO_RENDER=1 blender -b ')
assert WITH != PLAIN and WITH.count('C2V_NO_RENDER') == 1
write(run / 'config.json', dict(compose=True, res=[256, 144], frames=9, fable=False, view_s=1))
s = module()
Scene = type(s.COMPOSE)
shots = [dict(id='S1', frames=9, size='wide', intent='sky', subject=[0, 0, 0])]
(s.SET / 'build.py').write_text('# a set of one file: the save command is made, never run\n')
SRC = (tree / 'checks/compose.py').read_text()
assert s.COMPOSE.on is True and KEY not in s.CFG and s.COMPOSE.cfg is s.CFG


def check(cls, **cfg):
    """A composition check of the class cls on this run, with these settings over the run's own."""
    return cls(dict(vars(s), CFG=dict(s.CFG, **cfg)))


def planted_class(*pairs):
    """(plant) The class of the check from checks/compose.py with the text of each pair changed."""
    src = SRC
    for old, new in pairs:
        if src.count(old) != 1:
            raise RuntimeError('checks/compose.py has this %d times, not once: %s' % (src.count(old), old))
        src = src.replace(old, new)
    ns = {'__file__': str(tree / 'checks/compose.py'), '__name__': 'compose_planted'}
    exec(compile(src, str(tree / 'checks/compose.py'), 'exec'), ns)
    return ns['Scene']


def planted(fn, what, word):
    """A plant: fn() holds a row against the check with a line changed, and must fail there (word: of that row's own sentence)."""
    try:
        fn()
    except AssertionError as exc:
        assert word in str(exc), 'the plant (%s) fails at another place: %s' % (what, str(exc)[:700])
        return 1
    raise AssertionError('the plant is not seen: %s' % what)


def start(c):
    """What the start of the check says: None when it goes on, else the words of its refusal."""
    try:
        c.startup()
    except ValueError as exc:
        return str(exc)
    return None


def handed(name):
    """A task as it was handed out, without what names the task itself and its clock."""
    t = lib.read_json(run / 'tasks' / (name + '.json'))
    return {k: v for k, v in t.items() if k not in ('name', 'dir', 'question', 'deadline', 'hard', 'born')}


def saved(c, tag, note=None, report=None):
    """A save task of the check c that has ended well, as a node leaves one (tests/core/fixture.py execute()), but
    without running its command. note: the text of out/save_note.json beside what it saved, or a function that lays
    something else at that place. report: what the build wrote of itself."""
    d = c.save(tag, shots)['S1']
    shutil.copytree(d / 'inputs', d / 'gen')
    (d / 'work').unlink()
    (d / 'work').symlink_to('gen')
    out = d / 'work/out'
    (out / 'scene_s1.blend').write_bytes(b'B' * 2000)
    (out / 'preview').mkdir(exist_ok=True)
    write(out / 'preview/build_report.json', report or dict(warnings={}, warning_count=0))
    if callable(note):
        note(out / NOTE)
    elif note is not None:
        (out / NOTE).write_text(note)
    record(d, 0)
    return d


def answer(c, d):
    """What the check answers for the save task d: the file it measures against, or the word of what stopped it."""
    try:
        return c.baseline(d, 'S1')
    except Exception as exc:                        # a plant may stop here: the row says so in its own sentence
        return 'STOPPED: %s: %s' % (type(exc).__name__, exc)


def said(*names):
    """The lines of the run's log about the save tasks `names`, in their order, without their clock."""
    text = (run / 'sched.log').read_text() if (run / 'sched.log').exists() else ''
    lines = [x.split('composition save ', 1)[1] for x in text.splitlines() if 'composition save ' in x]
    return [x for x in lines if x.split(' ', 1)[0] in names]


# ---------------------------------------------------------------- 1: the start
REFUSED = (None, 0, 1, 'true', 'false', 'yes', '', [], {}, 1.5)


def row_start(cls):
    for on in (True, False):
        for value in REFUSED:
            got = start(check(cls, compose=on, **{KEY: value}))
            assert got == WORDS, 'compose %r: the start takes %r for the key (it says %r)' % (on, value, got)
        for cfg in ({KEY: True}, {KEY: False}, {}):
            got = start(check(cls, compose=on, **cfg))
            assert got is None, 'compose %r: the start refuses the config %r (it says %r)' % (on, cfg, got)


TYPE = "type(self.cfg.get('compose_save_no_device', False)) is not bool"
RAISE = "            raise ValueError('compose_save_no_device must be true or false')\n"
row_start(Scene)
n1 = planted(lambda: row_start(planted_class(('        if ' + TYPE + ':\n' + RAISE, ''))), 'the start without the check of the key', 'compose True: the start takes None for the key')
n1 += planted(lambda: row_start(planted_class((TYPE, "self.cfg.get('compose_save_no_device', False) not in (True, False)"))), 'a start that takes 0 and 1',
              'compose True: the start takes 0 for the key')
n1 += planted(lambda: row_start(planted_class(('        if ' + TYPE, '        if self.on and ' + TYPE))), 'a start that checks the key only with the check on',
              'compose False: the start takes None for the key')
n1 += planted(lambda: row_start(planted_class((TYPE, "type(self.cfg.get('compose_save_no_device') or False) is not bool"))), 'a start that takes null for false',
              'compose True: the start takes None for the key')
n1 += planted(lambda: row_start(planted_class((RAISE, RAISE.replace('raise ValueError(', "self.ns['log'](")))), 'a start that writes the refusal into the log and goes on',
              'compose True: the start takes None for the key')
print('1 ok: the start refuses %d values that are not true or false (null among them), with the check on and with it off, and takes true, false and no key. Plants seen: %d'
      % (len(REFUSED), n1))


# ---------------------------------------------------------------- 2: the task that is handed out
def row_command(cls, tag):
    got = {}
    for name, cfg in (('plain', {}), ('false', {KEY: False}), ('true', {KEY: True})):
        d = check(cls, **cfg).save(tag + name, shots)['S1']
        assert d.name == 'compose_save_%s%s_S1' % (tag, name), d.name
        got[name] = handed(d.name)
    plain = got['plain']
    assert plain['cmd'] == PLAIN and plain['kind'] == 'cmd' and plain['ngpu'] == 0, 'without the key the save task is not the plain one: %s' % plain
    assert got['false'] == plain, 'the key false changes the save task: %s' % got['false']
    assert got['true'] == dict(plain, cmd=WITH), 'the key true: the save task is not the plain one with the one word more: %s' % got['true']
    assert check(cls, compose=False, **{KEY: True}).save(tag + 'never', shots) == {} and not (run / 'tasks' / ('compose_save_%snever_S1.json' % tag)).exists(), \
        'a check that is off hands out a save task'


CHOICE = "(SAVE if self.cfg.get('compose_save_no_device', False) else BLENDER)"
row_command(Scene, 'r2')
n2 = planted(lambda: row_command(planted_class((CHOICE, "(SAVE if 'compose_save_no_device' in self.cfg else BLENDER)")), 'p2a'), 'a command that says it whenever the key is named',
             'the key false changes the save task')
n2 += planted(lambda: row_command(planted_class((CHOICE, "(SAVE if self.cfg.get('compose_save_no_device') is not None else BLENDER)")), 'p2b'), 'a command that says it for every value but null',
              'the key false changes the save task')
n2 += planted(lambda: row_command(planted_class((CHOICE, "(SAVE if self.cfg.get('compose_save_no_device', True) else BLENDER)")), 'p2c'), 'a command that says it without the key',
              'without the key the save task is not the plain one')
n2 += planted(lambda: row_command(planted_class((CHOICE, '(BLENDER)')), 'p2d'), 'a command that never says it', 'the key true: the save task is not the plain one with the one word more')
print('2 ok: no key and false hand out the same task with the plain command; true hands it out with ` C2V_NO_RENDER=1` once before the program and nothing else changed; '
      'a check that is off saves nothing. Plants seen: %d' % n2)


# ---------------------------------------------------------------- 3: the note is said once for each save task
def row_said(cls, tag):
    c = check(cls, **{KEY: True})
    a, b, n = saved(c, tag + 'a', '{"said": "words of the first note"}'), saved(c, tag + 'b', '{"said": "words of the second note"}'), saved(c, tag + 'n')
    for d in (a, n, a, b, a, b, n):
        got = answer(c, d)
        assert got == d / 'work/out/scene_s1.blend', 'the check does not take the save task %s: %s' % (d.name, got)
    lines = said(a.name, b.name, n.name)
    assert lines == [a.name + ' words of the first note', b.name + ' words of the second note'], \
        'the key true, two tasks with a note and one without, each asked two or three times: the log says %s' % lines


row_said(Scene, 'r3')
n3 = planted(lambda: row_said(planted_class(("self.ns['log']('composition save', ", "(lambda *a: None)('composition save', ")), 'p3a'), 'a check that never says the note',
             'each asked two or three times: the log says []')
n3 += planted(lambda: row_said(planted_class(('            self.noted.add(d.name)\n', '            pass\n')), 'p3b'), 'a check that says the note at every question',
              "the log says ['compose_save_p3ba_S1 words of the first note', 'compose_save_p3ba_S1 words of the first note', ")
n3 += planted(lambda: row_said(planted_class(('d.name not in self.noted', 'not self.noted')), 'p3c'), 'a check that says the note of the first task only',
              "the log says ['compose_save_p3ca_S1 words of the first note']")
print('3 ok: with the key true each note is said once, in the order the check met the tasks, however often it is asked; a save without a note says nothing. Plants seen: %d' % n3)

# ---------------------------------------------------------------- 4: without the key the note is not looked for
NOT_OBJECT = 'the note out/save_note.json is not a JSON object and is not used'
LOOKS, WATCH = [], [False]                          # what this process did to a path named save_note.json while a row watched


def _hook(event, args):
    """An audit hook: it sees every open(), however it is called."""
    if WATCH[0] and event == 'open' and args and isinstance(args[0], (str, bytes, os.PathLike)) and os.path.basename(os.fsdecode(args[0])) == NOTE:
        LOOKS.append('open')


def _watch(name):
    real = getattr(os, name)

    def call(*a, **kw):
        if WATCH[0] and a and isinstance(a[0], (str, bytes, os.PathLike)) and os.path.basename(os.fsdecode(a[0])) == NOTE:
            LOOKS.append(name)
        return real(*a, **kw)
    setattr(os, name, call)


sys.addaudithook(_hook)
for _n in ('stat', 'lstat', 'access', 'readlink', 'listdir', 'scandir'):
    _watch(_n)


def asked(c, d, times):
    """The check's answers for the save task d, asked `times` times, and what it did to the place of the note meanwhile."""
    del LOOKS[:]
    WATCH[0] = True
    try:
        got = [answer(c, d) for _ in range(times)]
    finally:
        WATCH[0] = False
    return got, list(LOOKS)


def folder(p):
    p.mkdir()
    (p / 'inside.json').write_text('{"said": "words inside a folder"}')


def locked(p):
    p.write_text('{no JSON, and no right to read it')
    p.chmod(0)


SHAPES = (('an object', '{"said": "words of a note nobody asked for"}'), ('a list', '["no CUDA device found"]'), ('a text', '"no CUDA device found"'), ('a number', '7'),
          ('true', 'true'), ('null', 'null'), ('an empty object', '{}'), ('no JSON', '{no JSON'), ('a folder', folder), ('a file that cannot be read', locked), ('nothing', None))


def row_unread(cls, tag):
    for state, cfg in (('no key', {}), ('the key false', {KEY: False})):
        c, tasks = check(cls, **cfg), []
        for i, (what, note) in enumerate(SHAPES):
            d = saved(c, '%s%s%d' % (tag, 'f' if cfg else 'k', i), note)
            tasks.append(d.name)
            got, looks = asked(c, d, 2)
            assert got == [d / 'work/out/scene_s1.blend'] * 2, '%s, %s in the place of the note: the check answers %s' % (state, what, got[0])
            assert looks == [], '%s, %s in the place of the note: the check looks for it (%s)' % (state, what, ', '.join(looks))
        assert said(*tasks) == [], '%s: the log says %s' % (state, said(*tasks))


GATE = "self.cfg.get('compose_save_no_device', False) and (out / 'save_note.json').exists()"
row_unread(Scene, 'r4')
n4 = planted(lambda: row_unread(planted_class((GATE, "(out / 'save_note.json').exists()")), 'p4a'), 'a check that reads the note without the key',
             'no key, an object in the place of the note: the check looks for it')
n4 += planted(lambda: row_unread(planted_class((GATE, GATE.replace('False', 'True'))), 'p4b'), 'a check whose key is on when it is not named',
              'no key, an object in the place of the note: the check looks for it')
n4 += planted(lambda: row_unread(planted_class((GATE, GATE.replace("self.cfg.get('compose_save_no_device', False)", "'compose_save_no_device' in self.cfg"))), 'p4c'),
              'a check that reads the note whenever the key is named', 'the key false, an object in the place of the note: the check looks for it')
n4 += planted(lambda: row_unread(planted_class((GATE, GATE.replace("self.cfg.get('compose_save_no_device', False)", 'self.on'))), 'p4d'),
              'a check that reads the note whenever the composition check is on', 'no key, an object in the place of the note: the check looks for it')
print('4 ok: without the key and with false the check does not stat or open the place of the note (%s): no line, and the save is taken. Plants seen: %d'
      % (', '.join(x for x, _ in SHAPES), n4))

# ---------------------------------------------------------------- 5: with the key true, what is no object is one line
MORE = (('an object without `said`', '{"device": []}'), ('an object whose `said` is a list', '{"said": ["a", 1]}'), ('an empty list', '[]'), ('zero', '0'),
        ('an empty text', '""'), ('false', 'false'))
SAYS = {'an object': 'words of a note nobody asked for', 'an empty object': None, 'nothing': None, 'an object without `said`': 'None',
        'an object whose `said` is a list': "['a', 1]"}                 # every other shape: NOT_OBJECT


def row_no_object(cls, tag):
    c = check(cls, **{KEY: True})
    for i, (what, note) in enumerate(SHAPES + MORE):
        d = saved(c, '%s%d' % (tag, i), note)
        got, looks = asked(c, d, 3)
        assert got == [d / 'work/out/scene_s1.blend'] * 3, 'the key true, %s in the place of the note: the check answers %s' % (what, got[0])
        words = SAYS.get(what, NOT_OBJECT)
        assert said(d.name) == ([d.name + ' ' + words] if words else []), 'the key true, %s in the place of the note, asked three times: the log says of it %s' % (what, said(d.name))
        if what == 'an object':
            assert 'open' in looks, 'the key true: this test does not see the check open the note (%s)' % looks


SAY = "note.get('said') if isinstance(note, dict) else 'the note out/save_note.json is not a JSON object and is not used'"
IF = 'if note != {} and d.name not in self.noted:'
REPORT = "        rep = lib.read_json(out / 'preview/build_report.json') or {}\n        report.publish(self.run, 'kit', d.name, report.warnings(rep, sid))\n"
row_no_object(Scene, 'r5')
n5 = planted(lambda: row_no_object(planted_class((SAY, "note.get('said')")), 'p5a'), 'a check that takes every note for an object',
             'the key true, a list in the place of the note: the check answers STOPPED: AttributeError')
n5 += planted(lambda: row_no_object(planted_class((SAY, SAY.replace("'the note out/save_note.json is not a JSON object and is not used'", '[][0]'))), 'p5b'),
              'a check that stops with another error', 'the key true, a list in the place of the note: the check answers STOPPED: IndexError')
n5 += planted(lambda: row_no_object(planted_class((IF, 'if isinstance(note, dict) and note and d.name not in self.noted:')), 'p5c'), 'a check that passes over what is no object without a line',
              'the key true, a list in the place of the note, asked three times: the log says of it []')
n5 += planted(lambda: row_no_object(planted_class((REPORT, '        if not isinstance(note, dict):\n            return None\n' + REPORT)), 'p5d'),
              'a check that does not take the save when its note is no object', 'the key true, a list in the place of the note: the check answers None')
n5 += planted(lambda: row_no_object(planted_class(('            self.noted.add(d.name)\n', '            pass\n')), 'p5e'), 'a check that says its line at every question',
              'the key true, an object in the place of the note, asked three times: the log says of it [')
n5 += planted(lambda: row_no_object(planted_class(('d.name not in self.noted', 'not self.noted')), 'p5f'), 'a check that says one line in a run and not one for each task',
              'the key true, a list in the place of the note, asked three times: the log says of it []')
n5 += planted(lambda: row_no_object(planted_class((IF, 'if not isinstance(note, dict) and d.name not in self.noted:')), 'p5g'), 'a check that no longer says the note of the kit',
              'the key true, an object in the place of the note, asked three times: the log says of it []')
print('5 ok: with the key true an object is said as it was (its `said`; an empty object says nothing); a list, a text, a number, true, false, null, no JSON, a folder and a file '
      'that cannot be read are one line each ("%s"), once for a task; the save is taken every time. Plants seen: %d' % (NOT_OBJECT, n5))

# ---------------------------------------------------------------- 6: whole stand-in scenes
here = tree / 'tests/more'
BASE = dict(compose=True, plan_review='off', pilots='off', farm_frames=None, dp=1, shot_cands=2, surface=0, motion=0)
LIST = '["a list where a note would be"]'


def whole(name, config, src=tree, note=LIST):
    """A whole stand-in scene on the tree src. note: what every save task of the check leaves as out/save_note.json
    (_compose_save_plug.py), None: nothing (_compose_plug.py). Returns the lines the log has about a save, the stages
    the scene left, and which of its composition records are complete."""
    out = root / name
    env = dict(os.environ, CASE='healthy', CONFIG=json.dumps(config), PLUG=str(here / ('_compose_plug.py' if note is None else '_compose_save_plug.py')), SAVE_NOTE=note or '')
    env.pop('KILL', None)
    p = subprocess.run([sys.executable, '-Bu', str(here / '_scene.py'), str(src), str(out)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=420)
    assert p.returncode == 0 and (out / 'stop.flag').exists() and not (out / 'failed.flag').exists(), 'the scene %s does not end well: exit %s\n%s' % (name, p.returncode, p.stdout[-5000:])
    notes = sorted((out / 's').glob('compose_save_*/work/out/' + NOTE))
    assert len(notes) == (0 if note is None else 4) and all(x.read_text() == note for x in notes), 'the scene %s: %d save tasks have something in the place of the note' % (name, len(notes))
    lines = sorted(x.split('composition save ', 1)[1] for x in (out / 'sched.log').read_text().splitlines() if 'composition save ' in x)
    records = sorted((out / 'compose').rglob('S[12].json'))
    return lines, sorted(x.name for x in (out / 'stage').glob('*.json')), [(str(x.relative_to(out / 'compose')), lib.read_json(x).get('complete')) for x in records]


def planted_tree(name, *pairs):
    """(plant) A copy of the tree whose checks/compose.py has the text of each pair changed: the files of the root
    and the folders of the programs are copied (a program puts the root of its own true place first on the search
    path, so a linked folder would bring the tree's check back), every other folder is a link."""
    planted_class(*pairs)
    p = root / name
    p.mkdir(parents=True)
    for x in sorted(tree.iterdir()):
        if x.name in c2vtree.GROUPS:
            shutil.copytree(x, p / x.name, ignore=shutil.ignore_patterns('__pycache__'))
        elif x.is_file():
            shutil.copyfile(x, p / x.name)
        elif x.name != '.git':
            (p / x.name).symlink_to(x)
    text = SRC
    for old, new in pairs:
        text = text.replace(old, new)
    (p / 'checks/compose.py').write_text(text)
    return p


def row_scene(src, tag, clean=None):
    clean = clean or whole(tag + 'clean', BASE, src, None)
    assert clean[0] == [] and '1-lead.json' in clean[1] and len(clean[2]) > 1, 'the scene without a note: %s' % (clean,)
    plain = whole(tag + 'plain', BASE, src)
    assert plain == clean, 'a list in the place of the notes, no key: the scene differs from the one without a note: %s, %s' % (plain, clean)
    true = whole(tag + 'true', dict(BASE, **{KEY: True}), src)
    assert true[0] == ['compose_save_builders_S1 ' + NOT_OBJECT, 'compose_save_builders_S2 ' + NOT_OBJECT], 'a list in the place of the notes, the key true: the log says %s' % true[0]
    assert true[1:] == clean[1:], 'a list in the place of the notes, the key true: other stages or records than without a note: %s, %s' % (true[1:], clean[1:])
    return clean


CLEAN = row_scene(tree, 'r6')
n6 = planted(lambda: row_scene(planted_tree('p6a', (GATE, "(out / 'save_note.json').exists()"), (SAY, "note.get('said')")), 'p6a', CLEAN),
             'a tree whose check reads the note without the key and takes it for an object', 'the scene p6aplain does not end well')
n6 += planted(lambda: row_scene(planted_tree('p6b', (IF, 'if isinstance(note, dict) and note and d.name not in self.noted:')), 'p6b', CLEAN),
              'a tree whose check passes over what is no object without a line', 'a list in the place of the notes, the key true: the log says []')
print('6 ok: a whole stand-in scene with a list in the place of the note of each of its four save tasks: without the key it ends as the scene without a note (no line, the same '
      '%d stages, the same %d composition records); with the key true one line for each of the two saves the check reads, and the same stages and records. Plants seen: %d'
      % (len(CLEAN[1]), len(CLEAN[2]), n6))

# ---------------------------------------------------------------- 7: what a build left out is recorded as before
LEFT = dict(warnings={}, warning_count=0, packages=[dict(id='AA', error='Traceback (most recent call last):\nRuntimeError: no CUDA device found\n')])
WANT = [dict(layer='package AA', error='RuntimeError: no CUDA device found')]


def row_left_out(cls, tag):
    for i, cfg in enumerate(({}, {KEY: False}, {KEY: True})):
        c = check(cls, checks_record=True, **cfg)
        for j, (what, note) in enumerate((('nothing', None), ('an object', '{"said": "words of a note"}'), ('a list', '["no CUDA device found"]'), ('no JSON', '{no JSON'))):
            d = saved(c, '%s%d%d' % (tag, i, j), note, LEFT)
            got = answer(c, d)
            assert got == d / 'work/out/scene_s1.blend' and c.short.get(d.name) == WANT, \
                '`checks_record` true, %s, %s in the place of the note: the check answers %s and records as left out: %s' % (cfg or 'no key', what, got, c.short.get(d.name))
    c = check(cls, **{KEY: True})
    d = saved(c, tag + 'off', '["no CUDA device found"]', LEFT)
    assert answer(c, d) == d / 'work/out/scene_s1.blend' and c.short.get(d.name) == [], 'without `checks_record` the check records as left out: %s' % c.short.get(d.name)


SHORT = '        self.short[d.name] = self.dropped(rep, d.name)\n'
row_left_out(Scene, 'r7')
n7 = planted(lambda: row_left_out(planted_class((SHORT, "        if self.cfg.get('compose_save_no_device', False):\n    " + SHORT)), 'p7a'), 'a check that records what a build left out only with the key',
             '`checks_record` true, no key, nothing in the place of the note')
n7 += planted(lambda: row_left_out(planted_class((SHORT, '        if isinstance(note, dict):\n    ' + SHORT)), 'p7b'), 'a check that records what a build left out only beside a note that is an object',
              "`checks_record` true, {'compose_save_no_device': True}, a list in the place of the note")
print('7 ok: with `checks_record` true the package a build left out is recorded for the save, without the key, with false and with true, beside no note, an object, a list and '
      'no JSON; without `checks_record` nothing is recorded. Plants seen: %d' % n7)
print('compose_save_switch ok')
