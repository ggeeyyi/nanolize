# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Stand-ins for the look at the motion before it is fixed (config `motion_look`; PLUG of _scene.py). Used by
look_report.py, look_data.py and look_plan.py. On top of _data_scene.py: the programs of the simulation and the scheduler's runs of them are real.

  lead, lead_look<k>  the weight is the subject of every shot: the camera stands still in front of it (as in
                      _time_scene.py). With `target` the contract names the weight as a target that must cover so
                      many pixels. A revision of the plan (lead_look<k>) is what `plan` says:
                        longer   the same plan with a longer lens: the weight is larger in the frame
                        same     the same plan, byte for byte
                        shots    another length of a shot (a revision the look must refuse)
                        unled    the second shot is no longer led by the data (a revision the look must refuse)
                        broken   a base.py that does not compile
                      With `events` the plan places an event at each of these frames of every shot.
  look_*, draft_*     the view of the look (and the draft of the rank, config motion_review) is made for real: the task's own command line, with the tree's kit, the
                      node's Blender and the CPU in the place of the GPU
  mlook_*             a seat of the look names what `findings` says for its station and shot ({station: [finding,
                      ...]}, each with `shot`, S1 where it says none; a station that is not named: nothing to change)
                      With `quiet` ({station: [seat name, ...]}) a seat that is named fails and leaves no answer, the
                      second time it is asked (<name>r) as the first
  mlookv*             a seat that looks at a revision answers what `verdict` says for its station: {station:
                      {"outcomes": [word per order, or one word for all], "rest": no|yes|cannot tell, "seats": {seat
                      name: the same two keys, for this seat alone, or "silent": true: this seat fails and leaves no
                      answer}}}; a station that is not named: cured, nothing else
  fail                a failure planted inside the look: {"in": a method of motionlook.Look (check, material, ends),
                      "station": plan|data, "round": from this round on (where the method is given a round)}
  sim_look<k>         the revision of the simulation is what `sim` says:
                        larger   the weight is let go from further out (a real change of the thing the order names)
                        same     the program it was given, unchanged
                        arm      only the other channel changes: the weight moves as before
                        clock    a program that depends on the clock (the scheduler's two runs differ)
                        none     no program
  triage_*            the ledger's own triage seat of a locked shot (closure.py) answers `triage` for every finding it
                      is asked about (no fault | fault | cannot tell) where the test says so; else as kit/fake.py does
LOOK_PLUG (environment): these settings as JSON."""
import json
import os
import re
import shlex
import shutil
import subprocess
from pathlib import Path

import _data_scene as data
import lib

SET = json.loads(os.environ.get('LOOK_PLUG') or '{}')
if SET.get('fail'):                                       # the look's own method raises: what is handed on after a failure inside it
    import motionlook
    FAIL = SET['fail']
    _real = getattr(motionlook.Look, FAIL['in'])

    def _planted(self, *a, **kw):
        k = a[0] if a and type(a[0]) is int else None
        if self.station == FAIL.get('station', self.station) and (FAIL.get('round') is None or (k or 0) >= FAIL['round']):
            raise RuntimeError('planted by the test: a failure inside the look, in %s' % FAIL['in'])
        return _real(self, *a, **kw)
    setattr(motionlook.Look, FAIL['in'], _planted)
CAMERA = """    sc.camera = bpy.data.objects["CAM_" + sid]
    sc.camera.animation_data_clear()
    sc.camera.location = (0, -4, 2.45)
    sc.camera.data.lens = %d
    sc.camera.rotation_euler = (math.pi / 2, 0, 0)
    m = bpy.data.materials["BASE_bob"].node_tree.nodes["Principled BSDF"]
    m.inputs["Emission Color"].default_value = (1, .28, .03, 1)
    m.inputs["Emission Strength"].default_value = 1.5"""


def real(task, w, log):
    """A code task's own command line, with the test runner's CPU adapter in the place of the GPU inside the pool."""
    init = "import sys; sys.path.insert(0, %r); import cuda_setup" % str(Path.home() / 'work/harness/kit')
    cmd = task['cmd'].replace('cd ~/work && ', '').replace('~/kit/', str(data.TREE / 'kit') + '/')
    cmd = cmd.replace('~/blender/', str(Path.home() / 'blender') + '/')
    cmd = cmd.replace('-t 8', '-t 2 --python-expr ' + shlex.quote(init))
    p = subprocess.run(['bash', '-c', cmd], cwd=w, timeout=300)
    if p.returncode:                                     # what the command wrote, for the test's own log
        print('FAILED', task['name'], 'rc', p.returncode, '\n' + (w / 'out' / log).read_text()[-4000:], flush=True)
    assert p.returncode == 0, 'the command of %s failed (its log is printed above)' % task['name']


def frame(out, lens):
    """The lead's base.py with the camera of every shot still, in front of the weight, with this lens."""
    base = out / 'base.py'
    text = base.read_text().replace('radius=0.12', 'radius=0.18')
    base.write_text(text.replace('    sc.camera = bpy.data.objects["CAM_" + sid]', CAMERA % lens))


def answer(w, obj):
    lib.write_json(w / 'answer.json', obj)


def task_done(name, task, w, role):
    out = w / 'out'
    if role[0] == 'lead':                                # before _data_scene runs the plan's first program
        how = SET.get('plan', 'longer') if name.startswith('lead_look') else None
        if how == 'same':                                # the plan it was given, byte for byte: every file it wrote is the one it got
            for p in sorted(out.rglob('*')):
                src = w.parent / 'inputs/out' / p.relative_to(out)
                if p.is_file() and src.is_file():
                    shutil.copyfile(src, p)
        else:
            frame(out, 90 if how == 'longer' else 52)
            c = data.read(out / 'contracts.json')
            if SET.get('target'):
                c['shots'][0]['targets'] = [dict(part='BASE_bob', mode='small', min_px=int(SET['target']), what='the weight')]
            for s in c['shots'] if SET.get('events') else []:
                s['events'] = [dict(frame=int(f), what='the weight as it is at frame %d' % f) for f in SET['events']]
            if how == 'shots':
                c['shots'][0]['frames'] = 10
            if how == 'unled':
                c['shots'][0]['data'], c['shots'][1]['data'] = True, False
            data.write(out / 'contracts.json', c)
            if how == 'broken':
                (out / 'base.py').write_text('this is not python (')
    if not (name.startswith('lead_look') and SET.get('plan') == 'same'):
        data.task_done(name, task, w, role)
    if name.startswith('sim_look'):
        how = SET.get('sim', 'larger')
        prog = out / 'simulate.py'
        if how == 'same':
            shutil.copyfile(w.parent / 'inputs/out/simulate.py', prog)
        elif how == 'none':
            prog.unlink()
        else:
            shutil.copyfile(w.parent / 'inputs/out/simulate.py', prog)        # the program that was about to be taken, with one change
            if how == 'larger':
                data.faulty(prog, 'A0 = 0.8\n')
            elif how == 'arm':
                prog.write_text(prog.read_text().replace('arm=s.a, swing=s.a)', 'arm=1.5 * s.a, swing=s.a)'))
            elif how == 'clock':
                data.faulty(prog, data.CLOCK)
        if how != 'none':
            data.program(w)
    elif name.startswith('look_'):
        real(task, w, 'look.log')
    elif name.startswith('draft_'):                       # config motion_review: the drafts of the rank, as _time_scene.py makes them
        real(task, w, 'draft.log')
    elif name.startswith('mlook_'):
        station = 'plan' if name.split('_')[1] == 'plan' else 'data'
        if name.removesuffix('r') in ((SET.get('quiet') or {}).get(station) or []):       # a seat of the first look that does not answer (asked once more as <name>r: the same seat)
            (w / 'answer.json').unlink(missing_ok=True)
            return 1
        a = lib.read_json(w / 'answer.json') or {}
        sid = name.split('_')[-2]                          # a finding is named by the seat of its shot (`shot`, S1 where it says none)
        a.update({k: 'yes' for k in ('subject_found_at_once', 'framing_balanced', 'something_moves', 'motion_reads', 'events_show', 'camera_serves')},
                 findings=[{k: v for k, v in f.items() if k != 'shot'} for f in (SET.get('findings') or {}).get(station) or [] if f.get('shot', 'S1') == sid])
        if a['findings']:
            a['motion_reads'] = 'no'
        answer(w, a)
    elif name.startswith('mlookv'):
        station = name.split('_')[1]
        v = dict((SET.get('verdict') or {}).get(station) or {})
        v.update((v.pop('seats', None) or {}).get(name.removesuffix('r')) or {})      # a seat that failed is asked once more (<name>r): the same seat
        if v.get('silent'):                               # a seat that does not answer
            (w / 'answer.json').unlink(missing_ok=True)
            return 1
        n = len(set(re.findall(r'^V(\d+)  ', (w.parent / 'PROMPT.md').read_text(), re.M)))
        words = v.get('outcomes', 'cured')
        words = [words] * n if isinstance(words, str) else list(words)
        answer(w, dict(items=[dict(id='V%d' % (i + 1), outcome=words[i], reason='stand-in: %s' % words[i]) for i in range(n)],
                       rest=v.get('rest', 'no'), rest_reason='stand-in'))
    elif name.startswith('triage_') and SET.get('triage'):
        a = lib.read_json(w / 'answer.json') or {}
        for x in a.get('items') or []:
            x.update(verdict=SET['triage'], note='stand-in: %s on the locked shot' % SET['triage'])
        answer(w, a)
