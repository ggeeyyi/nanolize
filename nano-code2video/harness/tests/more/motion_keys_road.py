# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Two keys of the proof of motion on the road a scene takes them: `proof_evidence` and `master_frames`, both off by
default. The tests of the two packages call their functions themselves; here the key stands in a config and is
followed to what it is for.

    python motion_keys_road.py TREE        exit 0 = pass

A. Whole stand-in scenes (_scene.py: no model, no Blender, no GPU), led by data with `proof` (the scene of
   proof_data.py), once with the two keys and once without them: the scheduler's own lines.
   proof_evidence   docs/CONFIG.md: with the key the proof first asks whether the frames can show each region's
                    thing. The key in the scene's config reaches the list the task `proof_scene` is handed:
                    `evidence: true`, and nothing else of the list changes. Without the key the list has no such
                    entry.
   master_frames    docs/CONFIG.md and docs/PROOF.md ("From the tested frames to the film"): with the key the scene
                    holds its masters against the frames the film is declared to be when its film stage has
                    ended, and what was not shown is one sentence in film/delivery.json under `master frames`
                    (what was compared and what was not). The farm of the stand-in scene renders chosen frames
                    only, so no film is cut of them: the scheduler asks for the statement after the film stage,
                    it cannot be made, and the delivery says so under `master frames`, with the reason. (The
                    statement of a run that has a film, RUN/film/masterframes.json with a row `frames:<sid>` for
                    each shot, is held by tests/more/master_frames.py; were the stand-in scene to cut a film, it
                    is held here too.) Without the key: no file of it and no such sentence.
B. A made-up locked run (tests/more/_proof_scene.py, Blender on the CPU): `proof_evidence: true` in the run's
   config.json, and then
   the list     drivers/proofrun.py plan(), which makes the list for the scene's task and for the operator's command
                alike, says `evidence: true` and nothing else of the list changes;
   the tracker  (the operator's command, one shot, a burst) was asked for what it sees: the track of the shot has
                `see` for every region (how much of the region's points is behind something, how far their steps
                lie apart) and the shutter;
   the row      "The picture against the data" was made with the evidence: it says so, names the things the contract
                names, and every one of its rows carries what the frames could show.
   Without the key: none of the three, and the row as it always was.
Nothing here is about any film."""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'tests' / 'core'))
from fixture import *      # noqa: E402,F401,F403  (a private run: lib.C.RUN, run, write, root, tree, ff)
import c2vtree  # noqa: E402,F401

sys.path.insert(0, str(tree / 'kit'))
sys.path.insert(0, str(tree / 'tests' / 'more'))
import _proof_scene as ps  # noqa: E402
import proofrun            # noqa: E402
import proofs              # noqa: E402

here = Path(__file__).resolve().parent
py = sys.executable


def rj(p):
    return json.loads(Path(p).read_text()) if Path(p).is_file() else None


# ---------------------------------------------------------------- A. the scheduler's own lines, in whole stand-in scenes
def scene(name, **config):
    """One whole stand-in scene led by data with a proof (the stand-ins of the data lane, and for the proof's task the
    stand-in report of the proof package)."""
    r = root / 'scenes' / name
    env = dict(os.environ, CASE='healthy', PLUG=str(here / '_proof_plug.py'), PROOF_LANE=str(here / '_data_scene.py'),
               CONFIG=json.dumps(dict(data=True, proof=True, proof_min=4, **config)), DATA_CASE='')
    env.pop('KILL', None)
    p = subprocess.run([py, '-Bu', str(here / '_scene.py'), str(tree), str(r)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=800)
    film = r / 'film'
    got = dict(run=r, tasks=sorted(q.stem for q in (r / 'tasks').glob('*.json')), stages=sorted(q.stem for q in (r / 'stage').glob('*.json')),
               spec=rj(r / 's' / 'proof_scene' / 'inputs' / 'SPEC.json') or rj(r / 'proof' / 'SPEC.json'),
               left=sorted(q.name for q in film.glob('masterframes*')) if film.is_dir() else [],
               lacks=(rj(film / 'delivery.json') or {}).get('lacks') or {})
    print('  %s: rc %s, %d tasks, stages to %s; the list of the proof says evidence: %r; of master frames in film/: %s; the delivery lacks: %s' % (
        name, p.returncode, len(got['tasks']), got['stages'][-1] if got['stages'] else None, (got['spec'] or {}).get('evidence'), got['left'], sorted(got['lacks'])), flush=True)
    print('    film/: %s' % sorted(q.name for q in film.iterdir())[:20] if film.is_dir() else '    no film folder', flush=True)
    for line in p.stdout.splitlines():
        if 'advisory step' in line or 'master frames' in line or 'masterframes' in line:
            print('    ' + line[:400], flush=True)
    assert p.returncode == 0 and (r / 'stop.flag').exists() and not (r / 'failed.flag').exists() and not (r / 'blocked.json').exists(), p.stdout[-4000:]
    assert '7-film' in got['stages'] and 'proof_scene' in got['tasks'] and got['spec'], (got['stages'], [n for n in got['tasks'] if 'proof' in n], got['spec'] is None)
    return got


t0 = time.time()
print('A. two stand-in scenes led by data with a proof:', flush=True)
off = scene('off')
on = scene('on', proof_evidence=True, master_frames=True)
assert 'evidence' not in off['spec'], ('the key is absent and the list of the proof names the evidence', off['spec'].get('evidence'))
assert on['spec'].get('evidence') is True, ('`proof_evidence: true` in the scene\'s config did not reach the list the proof\'s task is handed', sorted(on['spec']))
assert set(on['spec']) - {'evidence'} == set(off['spec']), ('the key changed more of the list than its own entry', sorted(set(on['spec']) ^ set(off['spec'])))
assert off['left'] == [] and 'master frames' not in off['lacks'], ('the key is absent and something of master frames was left', off['left'], sorted(off['lacks']))
said, told = on['run'] / 'film' / 'masterframes.json', on['lacks'].get('master frames')
if said.is_file():                                         # a scene that cut a film of its frames: the statement, and the record it is held against
    rec = rj(said)
    rows = [r.get('result') for r in rec.get('carry') or []]
    assert rec.get('says') and rows == ['frames:%s' % s['id'] for s in on['spec']['shots']], ('the statement lacks its sentence or its row per shot', rows, str(rec.get('says'))[:200])
    assert 'masterframes_pictures.json' in on['left'], ('with `master_frames` the scene left no record of the listed pictures before the proof\'s hand-out', on['left'])
    print('   master_frames: after the film stage the statement, with a row for each of %d shots (ok: %r)' % (len(rows), rec.get('ok')), flush=True)
else:                                                      # the stand-in scene: chosen frames only, no film is cut of them
    assert isinstance(told, dict) and told.get('what') and told.get('why'), (
        'the film stage has ended with `master_frames` on, and the scene left neither the statement for its masters (film/masterframes.json) nor a sentence '
        'under `master frames` in film/delivery.json', on['left'], sorted(on['lacks']))
    print('   master_frames: after the film stage the delivery says under `master frames`: %s (%s)' % (told['what'], told['why'][:120]), flush=True)
print('A: the scheduler carries both keys (%.0f s)' % (time.time() - t0), flush=True)

# ---------------------------------------------------------------- B. from the config to the row, on a made-up locked run
t0 = time.time()
exe = proofs.find_blender()
assert exe, 'no blender on this node'
made = ps.finished_run(exe, py, run, ff)
con, locks, groups = made['contract'], made['locks'], made['groups']
run2 = root / 'run2'                                       # locked, not rendered: the picture check renders its own burst of frames
for d in ('hand', 'set', 'stage'):
    (run2 / d).mkdir(parents=True)
shutil.copytree(run / 'set' / 'data', run2 / 'set' / 'data')
shutil.copyfile(run / 'set' / 'simulate.py', run2 / 'set' / 'simulate.py')
write(run2 / 'hand' / 'contracts.json', con)
write(run2 / 'stage' / '5-fix.json', dict(shots={sid: dict(version=g['version'], blend=g['blend'], dir=str(locks[sid])) for sid, g in zip(('S1', 'S2'), groups)}))
print('B. the made-up run in %.0f s' % (time.time() - t0), flush=True)


def keyed(name, **cfg):
    """The operator's command on the locked run with these keys in its config.json: (the track of S2, the picture's row)."""
    write(run2 / 'config.json', dict(mode='team', **cfg))
    out = root / name
    p = subprocess.run([py, str(c2vtree.find('proofrun.py', tree)), str(run2), '--shot', 'S2', '--no-program', '--no-telemetry', '--burst', '24', '--no-box',
                        '--minutes', '12', '--out', str(out)], capture_output=True, text=True, timeout=800)
    assert p.returncode == 0 and (out / 'proof.json').is_file() and (out / 'track_S2.json').is_file(), (p.stdout + p.stderr)[-2500:]
    row = next(r for r in rj(out / 'proof.json')['results'] if r['kind'] == 'picture')
    track = rj(out / 'track_S2.json')
    print('  %s: the track has `see` in %d of %d regions, the shutter: %r; the row: ok %r, evidence %r, named %r, %d rows, %d of them with what the frames show' % (
        name, sum('see' in r for r in track['regions']), len(track['regions']), track.get('shutter', 'not there'), row.get('ok'), row.get('evidence'),
        row.get('named'), len(row.get('rows') or []), sum('evidence' in r for r in row.get('rows') or [])), flush=True)
    return track, row


# the list: what plan() makes of the run's config, as the scene's task and the operator's command both are handed it
plain, _ = proofrun.plan(run2, dict(mode='team'), only=['S2'], burst=24)
asked, _ = proofrun.plan(run2, dict(mode='team', proof_evidence=True), only=['S2'], burst=24)
print('  the list: without the key evidence is %r, with it %r' % (plain.get('evidence', 'not there'), asked.get('evidence', 'not there')), flush=True)
assert 'evidence' not in plain, ('the key is absent and the list names the evidence', plain.get('evidence'))
assert asked.get('evidence') is True, ('`proof_evidence: true` in the run\'s config did not reach the list of the proof', asked.get('evidence', 'not there'))
assert {k: v for k, v in asked.items() if k != 'evidence'} == plain, sorted(k for k in set(asked) | set(plain) if asked.get(k) != plain.get(k))
# the tracker and the row: the operator's command, which reads the same config
t_plain, r_plain = keyed('plain')
t_asked, r_asked = keyed('asked', proof_evidence=True)
write(run2 / 'config.json', dict(mode='team'))
assert r_plain['rows'] and r_asked['rows'] and len(r_plain['rows']) == len(r_asked['rows']), (r_plain.get('says'), r_asked.get('says'))
# without the key: nothing of it in the track or the row
assert not any('see' in r for r in t_plain['regions']) and 'shutter' not in t_plain, 'the key is absent and the track says what the tracker sees'
assert 'evidence' not in r_plain and 'named' not in r_plain and not any('evidence' in r for r in r_plain['rows']), sorted(r_plain)
# with the key: the tracker was asked, the row was made with the evidence
frames = len(t_asked['frames'])
assert frames and 'shutter' in t_asked and all(isinstance((r.get('see') or {}).get('hid'), list) and len(r['see']['hid']) == frames
                                                and isinstance(r['see'].get('spread'), list) for r in t_asked['regions']), (
    'with the key the tracker was not asked for what it sees of each region', sorted(t_asked['regions'][0]))
assert r_asked.get('evidence') is True and isinstance(r_asked.get('named'), dict) and all(isinstance(r.get('evidence'), dict) for r in r_asked['rows']), (
    'with the key the row "The picture against the data" was not made with the evidence', r_asked.get('evidence'), sorted(r_asked['rows'][0]))
assert r_plain['ok'] is True and r_asked['ok'] is not False, ('a right film', r_plain.get('says'), r_asked.get('says'))
print('B: `proof_evidence` reaches the list, the tracker and the row (%.0f s)' % (time.time() - t0), flush=True)
print('motion_keys_road: ok')
