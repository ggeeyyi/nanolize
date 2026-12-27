# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Stand-ins for the intake tests in the fake scene (PLUG of _scene.py). Used by intake_scene.py only.

INTAKE_PLAY (environment, JSON) says what the stand-ins state; every key is optional:
  rules       {prefix of a version's name: [rules of the lock that fail there]}; the longest prefix that fits a
              version decides ({"S1": ["time_ok"], "S1fix": []}: every version of S1 fails the rule but its fix)
  unmeasured  {prefix: [rules the lock says it could not measure]}
  walk        {prefix: [{"frame": 4, "thing": "AA_thing_01", "what": "pop"}, ...]}: the places the lock's walk names
              (only where the lock is a long take's: INTAKE_LANE is then _take_plug.py and the config has take_from)
  before      [names of seats of the vote on a fix]: each answers that the version before the fix is better
  proof       {"data" | "lock" | "farm": {"picture": {shot: "ok" | "failed" | "bent" | "half"},
                                          "size": {shot: the step of the named part in pixels, or "none"},
                                          "program": "ok" | "failed", "other_frame": shot}}
              what the task of that phase of the proof reports (config proof_at). The report is written by
              kit/proofs.py report() from rows as the tests leave them, with the digests of the farm frames the
              list names; "other_frame": the digest of one frame of that shot is not the frame's
  again       {"at": the start of a task's name, "versions": {label: {what the task reports, as for one phase above;
              "no_program": true: that version has no program}}}: when the first task of that name has been carried
              out, the question of every item a phase of the proof raised with its reach is put, by proofrun.again,
              to one made-up trial version of the data per label (the chosen data with one file more, in
              RUN/trial/<label>/version); what was answered is RUN/again_probe.json
INTAKE_LANE   another package's PLUG file, carried out first (the data lane's scene, the proof's own stand-in)
"""
import json
import os
import runpy
from pathlib import Path

import lib
import proofrun

PLAY = json.loads(os.environ.get('INTAKE_PLAY') or '{}')
_lane = runpy.run_path(os.environ['INTAKE_LANE']) if os.environ.get('INTAKE_LANE') else {}
PART = 'AA_thing_01'


def _for(table, version):
    """The entry of the longest prefix that fits the version, or None."""
    keys = [k for k in (table or {}) if version.startswith(k)]
    return table[max(keys, key=len)] if keys else None


def _report(w, spec):
    """What a phase's task leaves: PROOF.md, proof.json, done.json and proof.log, from rows as the tests leave them.
    The list of a trial version (proofrun.again) is answered as INTAKE_PLAY "again" says of that version."""
    trial = spec.get('trial')
    play = (((PLAY.get('again') or {}).get('versions') or {}).get(Path(trial['version']).parent.name) if trial
            else (PLAY.get('proof') or {}).get(spec.get('phase'))) or {}
    proofs = proofrun._proofs(None)
    out = w / 'out'
    roots = {n: q for q, n in spec.get('mounts') or []}
    src = lambda key: os.path.join(roots[spec[key].split('/', 1)[0]], spec[key].split('/', 1)[1]) if spec.get(key) else None
    used = proofs.bytes_used(src('data'), src('program'), tuple((spec.get('pinned') or {}).get('map') or ())) if spec.get('data') else {}
    rows = [dict(kind='bytes', title='The bytes this proof read', ok=True, says='a stand-in: every pinned file')]
    if spec.get('program_tests', True) and spec.get('program'):
        bad = play.get('program') == 'failed'
        rows.append(dict(kind='program', title='The program run twice, as the scene runs it', ok=not bad,
                         says='a stand-in: the two runs wrote %s' % ('DIFFERENT bytes' if bad else 'the same bytes')))
    for s in spec.get('shots') or []:
        sid = s['id']
        step = (play.get('size') or {}).get(sid)
        if spec.get('sizes') and step == 'none':
            rows.append(dict(kind='size', title='The size of the led motion in the picture: %s' % sid, ok=None, shot=sid, camera=s.get('camera_of'), rows=[],
                             small=[], unmeasured='no saved file of this shot with a camera', says='The sizes could not be measured.'))
        elif spec.get('sizes') and step is not None:
            track = dict(size=[960, 540], frames=list(range(1, 13)), lens='plain',
                         regions=[dict(box=[.2, .2, .6, .6], what='target ' + PART, data=[[400 + float(step) * (i % 2), 300 + 0.5 * float(step) * (i % 3)] for i in range(12)])])
            rows.append(proofs.sizes(track, [dict(part=PART, what='a cube of the left pile')], resolve=spec.get('resolve'), shot=sid, camera=s.get('camera_of'),
                                     keep=False))
        how = (play.get('picture') or {}).get(sid)
        if spec.get('picture', True) and how and s.get('led') is not False:
            pics, p = {}, s.get('pictures') or {}
            if 'pattern' in p:
                folder, rel = p['pattern'].split('/', 1)
                pics = {str(f): proofs.digest(os.path.join(roots[folder], rel % (p['offset'] + f))) for f in p['frames']}
                if play.get('other_frame') == sid:
                    pics[sorted(pics, key=int)[1]] = '0' * 64
            region = lambda what, ok, verdict: dict(region=1, what=what, ok=ok, verdict=verdict)
            row = dict(kind='picture', title='The picture against the data: %s' % sid, shot=sid, frames=len(pics) or 12,
                       pictures=dict(kind=s.get('kind') or 'a burst rendered for this check', digests=pics))
            if how == 'ok':
                row.update(ok=True, rows=[region('target ' + PART, True, 'goes with the data')], says='a stand-in: 1 region goes with the data')
            elif how == 'half':
                row.update(ok=True, rows=[region('target ' + PART, True, 'goes with the data'), region('target BB_thing_02', None, 'follows in part')],
                           says='a stand-in: 1 of 2 regions goes with the data')
            elif how == 'bent':
                row.update(ok=None, not_checked=True, rows=[region('target ' + PART, None, 'goes with the data')], says='The picture part was NOT CHECKED: a stand-in')
            else:
                row.update(ok=False, rows=[region('target ' + PART, False, 'moved by something else')], says='a stand-in: 1 region is moved by something else')
            rows.append(row)
    rep = proofs.report(out, rows, title='Proof of %s (a stand-in, phase %s)' % (spec.get('run'), spec.get('phase')), three=spec.get('summary') == 'three')
    (out / 'proof.log').write_text('proof: a stand-in\n')
    (out / 'done.json').write_text(json.dumps(dict(rep, seconds=1.0, run=spec.get('run'), shots=[s['id'] for s in spec.get('shots') or []], bytes=used)))


_probed = []


def _probe():
    """INTAKE_PLAY "again": every item a phase of the proof raised with its reach, put again to made-up trial versions."""
    import closure
    import shutil
    import simlane
    run = Path(lib.C.RUN)
    cfg = lib.read_json(run / 'config.json') or {}
    items = [x for x in closure.items(run, source='proof')
             if x.get('state') == 'left' and (x.get('open_reason') or {}).get('class') == 'upstream_not_offered' and x.get('reach_by') == 'proof'
             ] if (run / closure.LEDGER).is_file() else []
    if not items:
        return False                                # no phase has been read yet: the next task of that name asks
    _probed.append(True)
    src = next(d for d in (run / 'set', run / 'hand') if (d / 'data' / 'channels.npz').is_file())
    files = lambda: {str(q.relative_to(run)): q.read_bytes() for d in ('proof_at/data', 'proof') for q in sorted((run / d).rglob('*')) if q.is_file()}
    before = ((run / closure.LEDGER).read_bytes(), files())
    out = dict(items=[x['id'] for x in items], asked={x['id']: x for x in items}, answers={}, twice={})
    for label, play in sorted(((PLAY.get('again') or {}).get('versions') or {}).items()):
        version = run / 'trial' / label / 'version'
        (version / 'data').mkdir(parents=True)
        for n in simlane.names(src / 'data'):
            shutil.copyfile(src / 'data' / n, version / 'data' / n)
        (version / 'data' / simlane.NOTES).write_text('a trial version of the test: %s\n' % label)
        if not play.get('no_program') and (src / simlane.PROGRAM).is_file():
            shutil.copyfile(src / simlane.PROGRAM, version / simlane.PROGRAM)
        out['answers'][label] = {x['id']: proofrun.again(run, cfg, x, version, {}) for x in items}
        out['twice'][label] = {x['id']: proofrun.again(run, cfg, x, version, {}) for x in items}
    out['same'] = before == ((run / closure.LEDGER).read_bytes(), files())
    (run / 'again_probe.json').write_text(json.dumps(out))
    return True


def task_done(name, t, w, role):
    rc = None
    if 'task_done' in _lane:
        rc = _lane['task_done'](name, t, w, role)
    out = w / 'out'
    if name.startswith('lock_') and (out / 'check' / 'check.json').is_file():
        version = name[5:]
        chk = json.loads((out / 'check' / 'check.json').read_text())
        failed = _for(PLAY.get('rules'), version)
        if failed is not None:
            for r in failed:
                chk['rules'][r] = False
            chk['rules_failed'] = sorted(k for k, v in chk['rules'].items() if v is not True)
        if _for(PLAY.get('unmeasured'), version):
            chk['unmeasured'] = _for(PLAY['unmeasured'], version)
        if _for(PLAY.get('walk'), version) and isinstance(chk.get('take'), dict):      # a long take (INTAKE_LANE _take_plug.py): its walk came to its end
            n = int(chk['take'].get('frames') or 0)
            chk['take']['walk'] = dict(frames=n, of=n, seconds=1.0, things=[PART], found=_for(PLAY['walk'], version), more=0)
        (out / 'check' / 'check.json').write_text(json.dumps(chk))
    if name in (PLAY.get('before') or []):
        a = lib.read_json(w / 'answer.json')
        if isinstance(a, dict) and a.get('better') in ('L', 'R'):
            a.update(better='R' if a['better'] == 'L' else 'L', reason='the version before reads more clearly (a stand-in seat the vote does not follow)')
            (w / 'answer.json').write_text(json.dumps(a))
    if name in proofrun.PHASE_TASK.values() or name.startswith(proofrun.AGAIN_TASK):
        _report(w, json.loads((w / 'SPEC.json').read_text()))
    elif PLAY.get('again') and not _probed and name.startswith(PLAY['again']['at']) and not (Path(lib.C.RUN) / 'again_probe.json').exists():
        _probe()
    return rc
