# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A variant and the connector switch of its scene (config `no_connectors`; drivers/variant.py).

docs/CONFIG.md, the row of the key, and docs/ARCHITECTURE.md ("The connector switch") say of this version: where a
key or the stamp chose the switch of a scene, `drivers/variant.py` writes that state into the config of each of its
variants; a scene whose switch nothing chose gives its variants nothing. (In v0.1.1 a variant did not take the key
over: the test of this name there holds that sentence.) This test holds the sentence by a run.

Each row: a scene whose config is the row's starts (lib.init, as its scheduler starts it); a variant is made from it
(variant.create) and starts (lib.init, as variant.host starts it); in the run of the variant a Claude session and a
code task are handed out as their callers hand them out (lib.new_session with lib.submit; lib.code_task). A variant
of the tree hands out code tasks only; the Claude task is the row's own, so that the row shows what a session of
that run would be started with: the field `no_connectors` of a task is the one thing by which a node starts a Claude
session without the connectors.

Expected, from that sentence:
  - a scene whose config names the key (true; false), and a scene made on the backend `local` whose config does not
    name it (on by its stamp): the config.json of the variant holds `no_connectors` with the state of the scene
    (and the witnesses of a new mode); the start of the variant says that state in one line and writes it into
    connectors.json; a Claude task handed out in the run of the variant carries the field exactly when the state is
    on, a code task never;
  - a scene of `slurm` and both tools whose config does not name the key: the config.json of the variant holds its
    name and its scene and nothing else, its start says nothing of the switch, no connectors.json is in its
    folder, and no task handed out in its run carries the field.

The record of the scene itself is held beside it (the line of its start and its connectors.json), so that each row
shows the scene and its variant side by side.

Plant: drivers/variant.py without the line that asks for the state of the scene (the driver of v0.1.1 in this
respect). The rows of the scenes whose switch a key chose fail at the config of the variant.

Stand-ins only: homes that hold `{}` in the place of a login, no session is started, no node, no render
(variant.resolve answers an empty plan: what a variant renders is not this test's matter).
"""
import json
import os
import sys
import types
os.environ['PILOT_NODE_NAME'] = 'nodeA-101'
for k in ('PILOT_NO_HOST', 'PILOT_FARM_ONLY', 'PILOT_FAKE'):
    os.environ.pop(k, None)
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'tests' / 'core'))
from fixture import *  # noqa: E402,F401,F403
import c2vtree  # noqa: E402
import homes  # noqa: E402
import siteconf  # noqa: E402
import variant as V  # noqa: E402

root = root.resolve()
lib.pace = lambda *a, **kw: None
lib._beat = lambda: None                              # no heartbeat thread in a test
LOG = []
lib.log = lambda *a: LOG.append(' '.join(str(x) for x in a))
V.resolve = lambda run, name, ask: dict(shots=[])     # what a variant renders is not this test's matter
FILE = 'connectors.json'
SAYS = 'the connector switch (`no_connectors`) is %s: %s'
W_CFG = 'the config of the run says `no_connectors`: %s'
SRC_V = c2vtree.find('variant.py', tree).read_text()


def mk(name, cfg, made=None):
    """A scene folder made by hand, as the tests of the switch make one; made: the stamp of a run of a new mode."""
    r = root / name
    for d in ('q/done', 'q/run', 'q/todo', 's', 'hand', 'lease', 'tasks', 'stage', 'set', 'reports'):
        (r / d).mkdir(parents=True)
    write(r / 'config.json', cfg)
    if made:
        write(r / 'stamp.json', made)
        write(r / 'machine.json', FACTS)
    for p in ('hi', 'med'):
        for i in range(6):
            homes.write_home(r / 'homes' / p / ('%03d' % i), b'{}', homes.TOML % ('stand-in-' + p, 'low'))
    pin(r)
    return r


def start(r):
    """A new process starts on the run, as a scheduler does: lib.init. Returns the lines it said about the switch."""
    lib.C.CFG = None
    for x in (lib.C.SUB, lib.C.SAME, lib.C.CTL):
        x.clear()
    for holder in (getattr(siteconf, '_made', None), getattr(lib, '_MADE', None), getattr(lib, '_SWITCH', None)):
        if holder is not None:
            holder.clear()
    del LOG[:]
    lib.init(r)
    return [ln for ln in LOG if 'onnector' in ln]


def handed(tag):
    """In the run that has just started: one Claude session and one code task. {name: the record of the task}."""
    r, out = lib.C.RUN, {}
    d = lib.new_session(tag + '_c', 'Say which switch you got.', 'probe ' + tag, pool=None, warm=False)
    lib.submit(tag + '_c', d, kind='claude', ngpu=0, minutes=60)
    lib.code_task(tag + '_k', [], 'true', ngpu=0, minutes=60)
    for nm in (tag + '_c', tag + '_k'):
        t = lib.read_json(r / 'tasks' / (nm + '.json'))
        queued = [lib.read_json(p) for p in (r / 'q' / 'todo').glob('?_%s.json' % nm)]
        assert len(queued) == 1 and ('no_connectors' in queued[0]) == ('no_connectors' in t), 'the task %s is not queued as it is recorded' % nm
        out[nm] = t
    assert [t['kind'] for t in out.values()] == ['claude', 'cmd'], [t['kind'] for t in out.values()]
    return out


def planted(fn, what, word):
    """A plant: fn() holds a row against a driver with one line changed, and must fail there (word: of that row's own sentence)."""
    try:
        fn()
    except AssertionError as exc:
        assert word in str(exc), 'the plant (%s) fails at another place: %s' % (what, str(exc)[:400])
        return 1
    raise AssertionError('the plant is not seen: %s' % what)


def other(text):
    """drivers/variant.py with one line changed, as a module of its own (the plant's driver)."""
    mod = types.ModuleType('variant_planted')
    mod.__file__ = V.__file__
    exec(compile(text, V.__file__, 'exec'), mod.__dict__)
    mod.resolve = V.resolve
    return mod


def row(tag, cfg, made=None, mod=V):
    scene = mk(tag, cfg, made)
    said_scene = start(scene)
    on, why = lib.connectors()                        # the state of the scene, by the tree's one function
    if why is None:
        assert said_scene == [] and not (scene / FILE).exists(), 'a scene whose switch nothing chose says something of it (%s): %s' % (tag, said_scene)
    else:
        assert said_scene == [SAYS % ('on' if on else 'off', why)] and lib.read_json(scene / FILE) == dict(on=on, why=why), (tag, said_scene)
    v, plan, what = mod.create(scene, 'mesh', dict(beside=[], mode='view'))
    assert what == 'made' and not (v / FILE).exists(), 'making a variant writes a connectors.json (%s)' % tag
    text = (v / 'config.json').read_text()
    if made and made.get('backend') == 'local':
        write(v / 'machine.json', FACTS)
    said = start(v)
    got = handed(tag)
    expect(tag, scene, made, on, why, text, said, v, got)
    return on, why


sys.path.insert(0, str(tree / 'tests' / 'more'))
from _port_pm1_facts import FACTS  # noqa: E402       # the tree's own stand-in facts of a local machine


def expect(tag, scene, made, on, why, text, said, v, got):
    """The sentence of this version: a variant gets the state of its scene where a key or the stamp chose it; nothing where nothing chose."""
    plain = dict(variant='mesh', src=str(scene))
    if why is None:
        assert text == json.dumps(plain, indent=1), 'the config of a variant holds more than its name and its scene (%s; its scene: %s): %s' % (tag, why, text)
        assert said == [] and not (v / FILE).exists() and lib.connectors() == (False, None), \
            'a variant of a scene whose switch nothing chose says something of the connector switch (%s): %s' % (tag, said)
    else:
        its = W_CFG % json.dumps(on)
        want = dict(plain, **(dict(models=made['models']) if made and made['models'] != 'both' else {}),
                    **(dict(backend=made['backend']) if made and made['backend'] != 'slurm' else {}), no_connectors=on)
        assert json.loads(text) == want, 'the config of a variant does not hold the state of its scene (%s; its scene: %s): %s' % (tag, why, text)
        assert said == [SAYS % ('on' if on else 'off', its)] and lib.read_json(v / FILE) == dict(on=on, why=its) and lib.connectors() == (on, its), \
            'the record of a variant does not say what the record of its scene says (%s; its scene: %s): %s' % (tag, why, said)
    for nm, t in got.items():
        carries = bool(why is not None and on and t['kind'] == 'claude')
        assert ('no_connectors' in t) == carries and t.get('no_connectors') == (True if carries else None), \
            'the task %s (%s) handed out in the run of a variant: `no_connectors` is %r (%s; its scene: %s)' % (nm, t['kind'], t.get('no_connectors', 'absent'), tag, why)


LOCAL = dict(backend='local', models='both')
ROWS = [('t', dict(frames=9, no_connectors=True), None, (True, W_CFG % 'true')), ('f', dict(frames=9, no_connectors=False), None, (False, W_CFG % 'false')),
        ('n', dict(frames=9), None, (False, None)),
        ('l', dict(frames=9, backend='local'), LOCAL, (True, 'the run is made as backend "local", models "both" and no key names `no_connectors`: it is on by default in such a run'))]
for tag, cfg, made, scene_is in ROWS:
    assert row(tag, cfg, made) == scene_is, 'the scene of the row %s is not what the row is about' % tag
V_ASK = '            on, why = siteconf.connectors(src_conf, made)'
assert SRC_V.count(V_ASK) == 1, 'drivers/variant.py of this version asks the one function once for the state of the scene (the plant is laid there)'
V_ASKS_NOT = other(SRC_V.replace(V_ASK, '            on, why = False, None' + ' ' * 20 + '#'))      # (plant) the key is not taken over
plants = planted(lambda: row('pt', ROWS[0][1], mod=V_ASKS_NOT), 'drivers/variant.py does not ask for the state of its scene, a scene that says true',
                 'the config of a variant does not hold the state of its scene (pt;')
plants += planted(lambda: row('pf', ROWS[1][1], mod=V_ASKS_NOT), 'drivers/variant.py does not ask for the state of its scene, a scene that says false',
                  'the config of a variant does not hold the state of its scene (pf;')
row('pn', ROWS[2][1], mod=V_ASKS_NOT)                 # (for a scene whose switch nothing chose the plant and the tree are the same)
print('connectors_variant ok: %d rows (the scene names the key true, false, not at all; a scene of the backend local that does not name it): where a key or the '
      'stamp chose the switch of the scene, the config of the variant holds that state, its start says it and writes connectors.json, and a Claude task handed '
      'out in its run carries the field exactly when it is on; where nothing chose, the variant holds, says and writes nothing; %d plants seen (a driver that '
      'does not ask)' % (len(ROWS), plants))
