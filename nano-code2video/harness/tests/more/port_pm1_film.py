# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The editor's seat of a film (`editor_model`) in each models mode: the key is honoured in all three.

A film with an editor runs through film.main() with stand-in sessions (tests/more/_editsafe.py), once for each
case, each in a process of its own: the three modes, the key left out (its default, `claude`), `claude`, `codex`,
and `fable` off. In every mode the seat has the name the key gives it, as the film's own line reads it
(drivers/film.py: the key with `fable`, else `codex`): the session is asked for under that name (the kind handed
to submit, a home asked for or not), and the row of the record carries it as `model`. What the mode adds: in a
run of one tool the row says which tool sat (`tool`), and the scheduler's log says once that the seat keeps the
other tool's name (lib.say_mode); in a run of both tools neither is there. lib.seat_name reads the key as the
film does. (That a session asked for under either name is a session of the run's tool is
tests/more/port_pm1_seam.py: the sessions `edit` and `edit_x`.)"""
import json
import subprocess
import sys

if len(sys.argv) > 2:                               # one case, in a process of its own (a film module is bound to one run)
    mode, key, fable = sys.argv[2], sys.argv[3], sys.argv[4] == 'fable'
    from _editsafe import *                         # noqa: F401,F403
    cfg = dict(editor=True, cut_judges=0, plan_review='off', edit_wait_min=0, fable=fable)
    if key != 'default':
        cfg['editor_model'] = key
    if mode != 'both':
        cfg['models'] = mode
    f, show, sc = film_run([[48, 36], [36, 48]], cfg=cfg, handle=2)
    if mode != 'both':
        write(run / 'stamp.json', dict(backend='slurm', models=mode))
    said = []
    lib.log = lambda *a: said.append(' '.join(str(x) for x in a))
    lib.C.CFG = None
    lib.start_mode()                                # the start of the film's scheduler (the stand-ins below take lib.init away)
    lib.say_mode()
    seen, made, subs = [], [], []
    stand_in(f, [dict(clips=[part('A.S1', 1, 48), part('B.S1', 1, 36), part('A.S2', 1, 36), part('B.S2', 1, 48)], note='in the order of the film')], seen)
    session = f.new_session
    f.new_session = lambda name, text, role, files=(), **kw: made.append((name, role, kw.get('pool', 'hi'))) or session(name, text, role, files=files, **kw)
    f.submit = lambda name, d, kind='codex', **kw: subs.append((name, kind))
    rc = f.main()
    ed = lib.read_json(run / 'stage/3-edit.json')
    print('CASE ' + json.dumps(dict(rc=rc, why=reason(), tries=ed['tries'], made=[m for m in made if m[1] == 'editor'], subs=[s for s in subs if s[0].startswith('edit')],
                                    seat=lib.seat_name('editor_model'), said=[x for x in said if x.startswith('seat editor_model')], mode=lib.models_mode())))
    sys.exit(0)

tree = sys.argv[1]
CASES = [(mode, key, fable) for mode in ('both', 'codex', 'claude') for key, fable in (('default', 'fable'), ('claude', 'fable'), ('codex', 'fable'), ('claude', 'plain'))]
procs = [subprocess.Popen([sys.executable, '-B', __file__, tree, mode, key, fable], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for mode, key, fable in CASES]
for (mode, key, fable), p in zip(CASES, procs):
    out, err = p.communicate(timeout=600)
    lines = [x for x in out.split('\n') if x.startswith('CASE ')]
    assert p.returncode == 0 and len(lines) == 1, (mode, key, fable, p.returncode, out[-1500:], err[-3000:])
    got = json.loads(lines[0][len('CASE '):])
    name = (key if key != 'default' else 'claude') if fable == 'fable' else 'codex'      # the seat, as drivers/film.py reads the key
    row = dict(name='edit', model=name, rc=0, valid=True, notes=[])
    if mode != 'both':
        row['tool'] = mode
    want = dict(rc=0, why=None, tries=[row], made=[['edit', 'editor', None if name == 'claude' else 'hi']], subs=[['edit', name]], seat=name, mode=mode,
                said=[] if mode in ('both', name) else ['seat editor_model ("%s") is sat by %s in this run (models mode %s)' % (name, mode, mode)])
    assert got == want, 'the editor of a film, mode %s, editor_model %s, %s: %s' % (mode, key, fable, {k: (got.get(k), want[k]) for k in want if got.get(k) != want[k]})
    print('FILM %-6s editor_model %-7s %-5s -> seat "%s"%s' % (mode, key, fable, name, '' if mode == 'both' else ', tool %s%s' % (mode, ', said once' if want['said'] else '')))
print('PASS')
