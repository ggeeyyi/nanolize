#!/usr/bin/env python3
# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The proof run of a scene whose motion comes from data: everything that can be checked without a person, in one
CPU task, written to RUN/proof/.

    python3 drivers/proofrun.py RUN [--out DIR] [--shot S1 ...] [--no-program] [--no-picture] [--no-telemetry] [--burst N]
                        [--minutes M] [--no-box]
    python3 drivers/proofrun.py RUN --collect  copy the report of the task a scene started itself (config `proof`)
    tools/job.sh tools/proofrun_job.sh RUN [...]     the same as a job (do not run it on a login node)

RUN is a finished run (farm frames and a film) or a run whose shots are locked. What is made (kit/proofs.py `all`):
  PROOF.md, proof.json, proof/*.png   which bytes were read and whether they are the ones the run pinned; what the
                                      locks said about the data; the program run twice; the step rates and what
                                      the program declares about itself (PROOF in simulate.py); the ranges the
                                      contract states (`proof.ranges`); the picture of each shot against the data
  telemetry_<SHOT>/telemetry.mp4      the telemetry film of each shot, and beside.mp4: the run's film with the
  telemetry_<SHOT>/beside.mp4         panel under it and the film's sound (where the run has a film)
  track_<SHOT>.json, proof.log        where the data puts the regions of the frame; what the task printed
A shot without rendered frames that follow each other (a locked run) gets a burst of `--burst` frames rendered for
the picture check, small and on the CPU; --burst 0 leaves the picture check out there.

The program of a run was written by a session, so it runs in the sandbox every task runs in (box.sh): the run is
shown read-only. --no-box runs it as it is (tests; a machine without the sandbox).

Inside a scene the same task is an option, off by default (config `proof`): begin() hands it to the nodes when the
farm's frames are admitted, beside the film stage, because nodes take no task of a run that has ended; the task
does its work, waits for the film itself and then puts the telemetry beside it. Nothing waits for it and nothing
fails because of it: collect() copies the report to RUN/proof when the task has published it, and only then: an
answer of another attempt, to another contract or of other data is `invalid` and is set aside. Otherwise
RUN/proof/state.json says `late` (`proofrun.py RUN --collect` reads it later) or `not started` (the scene ended
with the task in the queue: the operator's command makes the report).

Config (the run's config.json):
    proof       false (default) or true. false: no task, no file, and this package's card in no prompt (the list of
                cards and `must_cards` alike), except in a scene led by data, where the card is listed; the optional
                field of the contract is kept as written. true: proof.md is listed where cards are listed, and a
                scene whose contract has the block `data` gets the task.
    proof_min   minutes the task may take in all (default 60); it waits for the film for at most half of them
    proof_picture  "" (default): the row "The picture against the data" as it is. "exposed": the same row made by
                kit/proofs.py picture_exposed() (docs/PROOF.md, "As exposed"): the picture is predicted from the
                data seen through the saved file's camera as the exposure averages it, a thing the contract names
                is read in a window that travels with it, every size comes with how far it is known, and a row
                that cannot tell says so with the reason. The camera's own row then says what the file does to
                the camera beside the data in one of three cases: a channel leads the camera and the file moves
                it otherwise (not as expected, with its size in the picture); no channel leads it, the file
                moves it and the contract holds it (no verdict, owed: the shot does not pass); the contract
                leaves it to its author (said, nothing held). It changes what the row holds a film to: off
                unless a run asks for it. With it the row is a guard: it fails a shot or leaves it without a
                verdict and never passes one (it reads how a thing moves, not where it is). The pass of a shot is
                the render channel's (proof_truth); a run with this key alone gets "no verdict" on every right
                shot the data leads, and the scene's last line says so (docs/PROOF.md, "A guard, not a judge").
                The tracker then follows every moment of every exposure and the reader is tried on made-up steps:
                about three times the time on short narrow shots, and 5 to 30 minutes more a shot on delivered
                films (4 to 12 times; docs/PROOF.md, "What it costs"). It has its own account of what the frames
                can show (made-up steps by kit/proofsee.py with its own reader), so proof_evidence is not asked
                of it again; proof_lens applies to it as well.
    proof_place  false (default) or true, read only with proof_picture "exposed": the place of a named thing in the
                saved file is held to the data's path as well, both exact: 0.02 px (root mean square) beside the
                path, a lag of half a frame and the bend of the path between frames apart, is "moved by something
                else" (docs/PROOF.md, "Where it is, in the file"). It is a verdict the row did not have: a file that
                puts a thing a fixed way beside its path fails where it read "cannot be told". false: no line of it
                runs and the row is as proof_picture alone makes it.
    proof_geometry  false (default) or true, read only with proof_picture "exposed": a thing is followed by its
                geometry as it is evaluated at every state (the middle and the reach of the box of its geometry, a
                point on the evaluated surface it was met on, every modifier as the render has it), on the file's
                side and on the data's side, where the data's side changes that geometry; a thing whose shape the
                data leads is then read as any thing the data moves (docs/PROOF.md, "By its geometry"). A thing
                whose geometry the data's side does not change reads as without the key. false: no line of it runs.
    proof_evidence  false (default) or true: before a region's verdict of "The picture against the data" is believed,
                kit/proofsee.py says whether the frames can show the region's thing; where they cannot the region reads
                "cannot be told from this picture" with what to ask for instead (never a pass). No limit changes.
    proof_lens  false (default) or true: in a shot whose camera has the bent lens of kit/camlike.py the boxes' rays go
                through that lens's own model and each region's path in the file is held against its path from the data
                (a region the file moves beside the data fails the shot); the picture stays "not checked" either way.
    proof_truth "" (default): the proof is the one it was. "report" or "judge": each led shot gets the row "The
                render against the data" from the record drivers/truthrun.py left in RUN/truth (passes of the
                saved shot file, made in a job with cards; docs/PROOF.md). "report": it says what the passes
                found and judges nothing. "judge": it has a verdict, a thing the contract names that the picture's
                row could not judge is settled by it when it is faithful in the render and shown there in the
                delivered pictures, and a shot without a record of the bytes this proof reads is owed a verdict.
Contract (optional field `proof`; kept only where it is written):
    {"ranges": [{"channel": "body", "index": 2, "of": "acceleration", "measure": "rms", "between": [1, 6], "unit": "m/s2"}],
     "telemetry": {"channels": ["body[2]", "speed"], "gauges": ["lever"], "events": ["contact"], "window": 8,
                   "title": "...", "place": "under"}}
More keys of the config, each off when absent (the scene is then what it was: one task, read once after the film stage):
    proof_at        a list of "data", "lock", "farm": the same tests earlier, each as a CPU task of its own that does
                    not wait for the film. "data": the tests of the data and its program when the data is chosen
                    (stage 2); "lock": the picture of each elected lock beside the fix stage (a burst, or the lock's
                    reel where it holds every frame); "farm": every test but the telemetry on the farm's frames,
                    read before the scene is delivered. What a phase finds enters the ledger of findings (source
                    `proof`) and the delivery record when it is read. A phase speaks of the frames it saw: only the
                    farm phase is carried over to the film, and only with carry()'s statement that the film's
                    frames are those frames.
    proof_wait_min  minutes the delivery waits for the farm phase after the film stage (default 0: it never waits; a
                    verdict that is not there is then said as "pending", which is not verified)
    proof_summary   "three": the summary of every report is verified / failed / not verified, and `ok` is true for
                    verified only (kit/proofs.py three_way). Without it `ok` means "no test failed", as before.
    proof_resolve   what a viewer resolves, from a model of viewing: {"at_lines": 540, "step_px": .., "travel_px": ..,
                    "rms_px": .., "from": "..."} (pixels at that many lines; each measure optional). No default and no
                    number of this package: without it the phases hold the size of each led motion only against the
                    floor of the picture comparison itself (kit/proofs.py sizes).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # the install root: c2vtree.py and the folders it answers for
import c2vtree  # noqa: E402,F401  (the modules in the group folders of the install are found from here on)
import runnames

HERE = Path(__file__).resolve().parent.parent
TASK = 'proof_scene'
PHASES = ('data', 'lock', 'farm')                    # config proof_at: when the same tests are made earlier
PHASE_TASK = dict(data='proof_data', lock='proof_lock', farm='proof_verdict')
AT = 'proof_at'                                      # RUN/proof_at/<phase>/: RUN/proof is set aside by begin() and stays the late report's
AGAIN = 'again'                                      # RUN/proof_at/again/<task>/: a test made again on a trial version (again()); no phase reads it
AGAIN_TASK = 'proof_again_'                          # ... by the task proof_again_<phase>_<a name of the trial's bytes>
CURED, STILL, UNTOLD = 'cured', 'still there', 'unverified'      # what again() answers: as expected / not as expected / could not be told
RULE = 'proof'                                       # the name of this rule: an item's `verify_by.rule`, and `rule` in what again() answers
# what a closing of a phase was asked of where that is no one version of a shot (_items(): asked_of())
LOCKS = 'What the lock said about the data'          # the one test of the kit that names no shot and reads more than the data: the lock record of every shot (kit/proofs.py _lock_result)
LOCKS_READ = 'check/check.json of the lock of each version'
PLANNED_READ = 'the scene file that holds the planned camera of the shot (the set as it was left when the data was chosen): it was read, and it is not pinned'
# the keys of a list (SPEC.json) that only name the bytes it reads; every other key is a limit of the rule (limits())
NAMES = ('run', 'contract', 'data', 'program', 'program_ref', 'reference', 'film', 'film_ready', 'film_wait_s', 'film_note', 'pinned', 'mounts',
         'trial', 'task', 'generation')
# ... and of a shot's row. Its `kind` is not one of them: it says which pictures of the shot were read (a burst, a reel, the farm's frames)
SHOT_NAMES = ('blend', 'check', 'pictures', 'farm_source', 'camera_of', 'note', 'film_start')
KEEP = ('PROOF.md', 'proof.json', 'done.json', 'proof.log')
PY = runnames.SANDBOX_PY
RANGE_KEYS = ('channel', 'index', 'of', 'measure', 'band', 'between', 'min', 'max', 'unit', 'what')
PANEL_KEYS = ('channels', 'gauges', 'events', 'window', 'title', 'place')


def on(cfg):
    return bool((cfg or {}).get('proof', False))


def phases(cfg):
    """The phases config `proof_at` asks for, in the order of the scene; () without the key or without `proof`."""
    v = (cfg or {}).get('proof_at')
    if not on(cfg) or not v:
        return ()
    v = [v] if isinstance(v, str) else list(v)
    return tuple(p for p in PHASES if p in v)


def three(cfg):
    return (cfg or {}).get('proof_summary') == 'three'


# The keys that are a switch or one of a few words, with the values docs/CONFIG.md gives each: (key, its values, the
# words of the refusal). master_frames is not a key of the proof; it is held here because the scheduler calls
# validate() at every start, before any stage, and the key acts in the scheduler's film stage alone. deps is no key
# of the proof either and is held here for a scene's start ALONE: the record itself reads the key by its truth
# (common/lib.py _deps()), and the film's own stages and the other drivers never come here.
TAKES = (('proof_picture', ('', 'exposed'), '"" or "exposed"'),
         ('proof_place', (True, False), 'true or false'),
         ('proof_geometry', (True, False), 'true or false'),
         ('proof_lens', (True, False), 'true or false'),
         ('proof_evidence', (True, False), 'true or false'),
         ('proof_truth', ('', 'report', 'judge'), '"", "report" or "judge"'),
         ('master_frames', (True, False), 'true or false'),
         ('deps', (True, False), 'true or false'))


def takes(cfg, key, values, words):
    """Refuse a value of `key` that is none of `values`, with one sentence that names the key, what it takes and what
    it got. A value is held by its type as well: 1 is not true and "false" is not false. An absent key is not a
    value, and JSON null is read as the key absent, as it always was: nothing is asked of either."""
    v = (cfg or {}).get(key)
    if v is not None and not any(type(v) is type(x) and v == x for x in values):
        raise ValueError('config: "%s" is %s; got %r' % (key, words, v))


def validate(cfg):
    """Check the operator's keys before work starts. An absent key keeps the scene as it was."""
    cfg = cfg or {}
    for key, values, words in TAKES:
        takes(cfg, key, values, words)
    v = cfg.get('proof_at')
    if v is not None and not (isinstance(v, (list, tuple)) and all(x in PHASES for x in v)) and v not in PHASES:
        raise ValueError('proof_at must be a list of %s' % ', '.join(PHASES))
    w = cfg.get('proof_wait_min')
    if w is not None and (type(w) not in (int, float) or not 0 <= w <= 600):
        raise ValueError('proof_wait_min must be minutes between 0 and 600')
    if cfg.get('proof_summary') not in (None, 'two', 'three'):
        raise ValueError('proof_summary must be two or three')
    r = cfg.get('proof_resolve')
    if r is not None and not (isinstance(r, dict) and all(k in ('at_lines', 'step_px', 'travel_px', 'rms_px', 'from') for k in r)
                              and all(type(r[k]) in (int, float) and r[k] > 0 for k in r if k != 'from')):
        raise ValueError('proof_resolve must be {"at_lines": n, "step_px": x, "travel_px": x, "rms_px": x, "from": "..."} with positive numbers')


from fileio import read_json_none as _read


def _write(path, obj):
    tmp = Path(str(path) + '.tmp%d' % os.getpid())
    tmp.write_text(json.dumps(obj, indent=1, sort_keys=True) + '\n')
    os.replace(tmp, path)


def _kit(cfg=None):
    return Path((cfg or {}).get('kit') or HERE / 'kit')


def _proofs(cfg=None):
    """kit/proofs.py as a module (numpy only at import): the one place that knows where a shot's files are."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('c2v_kit_proofs', _kit(cfg) / 'proofs.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- the two small hooks of the scheduler's texts
def card_on(name, cfg, led=False, kit=None):
    """Is this card of kit/cards listed to the sessions? Every card is, but proof.md: it is listed in a scene
    that asked for the proof (config `proof`) and in every scene whose motion comes from data (`led`: the data
    lane's own switch, which the scheduler passes), so that every other scene's prompts are what they were. A
    switch decides, not the contract: a prompt must read the same at the first start and at every later one. The
    same rule holds for the list of cards every session must read (config `must_cards`). `kit`: the kit of the run."""
    if name != 'proof.md' or on(cfg) or bool(led):
        return True
    stock = HERE / 'kit' / 'cards' / name                  # a kit of an experiment may hold a card of this name that is not this package's: it stays listed
    other = Path(kit) / 'cards' / name if kit else stock
    try:
        return other.is_file() and stock.is_file() and other.read_bytes() != stock.read_bytes()
    except OSError:
        return False


def contract(raw, con):
    """Keep the optional field `proof` of a contract a lead wrote in the contract the scheduler hands on, in one
    form: the ranges a scene states for its data, and what its telemetry panel shows. Returns con."""
    p = raw.get('proof') if isinstance(raw, dict) else None
    if not isinstance(p, dict):
        return con
    out = {}
    rows = [{k: r[k] for k in RANGE_KEYS if k in r} for r in p.get('ranges') or [] if isinstance(r, dict) and isinstance(r.get('channel'), str)]
    if rows:
        out['ranges'] = rows
    tel = p.get('telemetry')
    if isinstance(tel, dict):
        keep = {k: tel[k] for k in PANEL_KEYS if tel.get(k) not in (None, '', [])}
        for k in ('channels', 'gauges', 'events'):
            if k in keep:
                keep[k] = [str(x) for x in (keep[k] if isinstance(keep[k], list) else [keep[k]])]
        if keep:
            out['telemetry'] = keep
    if out:
        con['proof'] = out
    return con


# ---------------------------------------------------------------- what the task reads
def plan(run, cfg=None, only=None, parts=None, burst=48, wait_s=0, locate=None):
    """Find what a proof of this run reads. Returns (spec, mounts): the list kit/proofs.py `all` works from, with
    every path counted from the task's work folder, and the folders that are shown there read-only
    ([(folder, name in the work folder)]). parts: {"program": bool, "picture": bool, "telemetry": bool}.
    locate: who finds what belongs to a shot (kit/proofs.py locate; phase_plan gives another for a trial version)."""
    run = Path(run).resolve()
    proofs = _proofs(cfg)
    con_path = run / 'hand' / 'contracts.json'
    con = _read(con_path) or {}
    mounts, names = [], {}

    def see(folder, name):
        """The name a folder has in the work folder (the same folder is shown once)."""
        key = str(Path(folder).resolve())
        if key not in names:
            names[key] = name
            mounts.append((key, name))
        return names[key]

    def inside(path, folder, name):
        return '%s/%s' % (see(folder, name), os.path.relpath(str(path), str(folder)))
    spec = dict(run=run.name, contract='contracts.json', fps=float(con.get('fps') or 24), shots=[], burst=int(burst),
                **{k: bool(v) for k, v in (parts or {}).items()})
    how = str((cfg or {}).get('proof_picture', '') or '')
    if how:                                                # nothing is written where the key is not set: the list is the one it was
        spec['picture_by'] = how
    if (cfg or {}).get('proof_evidence', False):                  # off: the list is as it always was
        spec['evidence'] = True
    if (cfg or {}).get('proof_lens', False):
        spec['lens_rays'] = True
    if (cfg or {}).get('proof_place', False):                     # only "exposed" reads it; off: the list is as it was
        spec['place'] = True
    if (cfg or {}).get('proof_geometry', False):                  # only "exposed" reads it; off: the list is as it was
        spec['geometry'] = True
    truth = str((cfg or {}).get('proof_truth', '') or '')
    if truth:                                              # nothing is written where the key is not set: the list is the one it was
        spec['truth'] = dict(mode=truth, dir=see(run / 'truth', 'truth') if (run / 'truth').is_dir() else None)
    first = None
    marked = any(isinstance(s, dict) and s.get('data') for s in con.get('shots') or [])      # no mark anywhere: every shot is led
    for s in con.get('shots') or []:
        sid = str(s.get('id'))
        if only and sid.upper() not in [x.upper() for x in only]:
            continue
        try:
            loc = (locate or proofs.locate)(run, sid)
        except (ValueError, OSError) as e:
            spec['shots'].append(dict(id=sid, frames=int(s.get('frames') or 0), note=str(e)[:200]))
            continue
        row = dict(id=sid, frames=int(loc['frames'] or s.get('frames') or 0), frames_before=int(loc['frames_before']), film_start=int(loc['film_start']),
                   kind=loc['kind'], note=loc['note'], led=bool(s.get('data')) if marked else True)
        if loc['blend']:
            row['blend'] = inside(loc['blend'], Path(loc['blend']).parent, 'shot_' + sid)
        if loc['lock']:
            row['check'] = inside(Path(loc['lock']) / 'check' / 'check.json', loc['lock'], 'lock_' + sid)
        pics = loc['pictures']
        if pics and loc['kind'] == 'farm':
            row['farm_source'] = loc['farm_source']
            base = (int(Path(next(iter(pics.values()))).stem) // 1000) * 1000
            row['pictures'] = dict(pattern=see(run / 'farm' / 'out', 'frames') + '/%04d.png', offset=base, frames=sorted(pics))
        elif pics:
            row['pictures'] = {str(f): inside(p, Path(p).parents[1], 'pictures_' + sid) for f, p in sorted(pics.items())}
        if first is None and loc['data']:
            first = loc
        spec['shots'].append(row)
    if first:
        folder = Path(first['data']).parent
        spec['data'] = inside(first['data'], folder, 'data_from')
        if first['program']:
            spec['program'] = inside(first['program'], folder, 'data_from')
            import simlane
            pack = simlane.program_ref(run)
            if pack:
                spec['program_ref'] = see(pack, 'ref')
    spec['pinned'] = proofs.pinned(run)
    ref = Path(cfg['ref']) if (cfg or {}).get('ref') else run / 'ref'          # a reference pack with a measured film: its character goes beside the run's
    if (ref / 'clip' / 'measure').is_dir() and list((ref / 'clip' / 'measure').glob('shift_*.npy')):
        spec['reference'] = see(ref / 'clip' / 'measure', 'reference')
    film = next((p for p in (run / 'film' / 'film_1080.mp4', run / 'film' / 'film_4k.mp4') if p.is_file()), None)
    groups = (_read(run / 'farm' / 'plan.json') or {}).get('groups') or []
    if any(isinstance(g, dict) and g.get('pick') for g in groups):
        # a farm that rendered chosen frames only (config farm_frames): its film is those frames, not the shots frame by frame
        spec['film_note'] = 'the farm rendered chosen frames only, so the film is not the shots frame by frame: the telemetry is not put beside it'
    elif film is not None or wait_s:
        spec['film'] = see(run / 'film', 'film') + '/' + (film.name if film is not None else 'film_1080.mp4')
        if wait_s:                                         # the film is being made beside the task: its stage record says when it is whole
            spec.update(film_ready=see(run / 'stage', 'stage') + '/7-film.json', film_wait_s=int(wait_s))
    spec['mounts'] = [list(m) for m in mounts]             # kept with the list: a second start of the scene hands out the same task
    return spec, mounts


def command():
    return 'cd ~/work && mkdir -p out && %s ~/kit/proofs.py all SPEC.json out > out/proof.log 2>&1' % PY


def retire(out):
    """Take away what an earlier proof published in this folder: the names gather() copies and no other file. A
    run of fewer parts must not stand beside the films and plots of an older, wider one."""
    out = Path(out)
    for p in sorted(out.iterdir()) if out.is_dir() else []:
        if p.is_file() and (p.name in KEEP or p.name.startswith('track_')):
            p.unlink()
        elif p.is_dir() and not p.is_symlink() and (p.name == 'proof' or p.name.startswith('telemetry_')):
            for q in sorted(p.iterdir()):
                if q.is_file() and q.suffix in ('.png', '.mp4'):
                    q.unlink()
            try:
                p.rmdir()
            except OSError:
                pass


def gather(src, out):
    """Copy what a proof task left (its folder `out`) to the place an operator reads. Returns the report's summary
    (done.json), or None when the task has not finished."""
    src, out = Path(src), Path(out)
    done = _read(src / 'done.json')
    if not isinstance(done, dict):
        return None
    out.mkdir(parents=True, exist_ok=True)
    retire(out)
    for p in sorted(src.iterdir()):
        if p.is_file() and (p.name in KEEP or p.name.startswith('track_')):
            shutil.copyfile(p, out / p.name)
        elif p.is_dir() and (p.name == 'proof' or p.name.startswith('telemetry_')):
            (out / p.name).mkdir(exist_ok=True)
            for q in sorted(p.iterdir()):
                if q.is_file() and q.suffix in ('.png', '.mp4') and not q.name[:1].isdigit() or p.name == 'proof' and q.suffix == '.png':
                    shutil.copyfile(q, out / p.name / q.name)
    return done


# ---------------------------------------------------------------- inside a scene (config `proof`)
def begin(run, farm, contract, cfg, task=None, log=print):
    """When the farm's frames are admitted: hand out the one CPU task. Returns its name, or None when the proof is
    off, the scene has no data, or the task could not be handed out. Never waits."""
    try:
        if not on(cfg):
            return None
        import lib
        run = Path(run)
        con = _read(contract) or {}
        if not isinstance(con.get('data'), dict):
            log('proof run: the contract has no block `data`: nothing to prove, no task')
            return None
        minutes = float((cfg or {}).get('proof_min', 60))
        (run / 'film').mkdir(exist_ok=True)                # shown to the task before the film stage has made it
        old = _read(run / 'proof' / 'SPEC.json')
        if (run / 'tasks' / (TASK + '.json')).exists() and isinstance(old, dict) and old.get('mounts') is not None:
            spec, mounts = old, [tuple(m) for m in old['mounts']]       # the scene was started again: the same task, not a new list
        else:
            if (run / 'proof').is_dir():                   # a report of frames from before a redo: set aside, RUN/proof speaks of this film
                (run / 'proof').rename(run / time.strftime('proof-before-%m%d-%H%M%S'))
            (run / 'proof').mkdir(exist_ok=True)
            spec, mounts = plan(run, cfg, wait_s=int(minutes * 30))
            if three(cfg):
                spec['summary'] = 'three'
            _write(run / 'proof' / 'SPEC.json', spec)
        (task or lib.code_task)(TASK, [(run / 'proof' / 'SPEC.json', 'SPEC.json'), (Path(contract), 'contracts.json')], command(), ngpu=0,
                                minutes=minutes, ro=['%s:%s' % m for m in mounts], kit=_kit(cfg) if cfg.get('kit') else None)
        log('proof run: handed out (%d shot(s), %s)' % (len(spec['shots']), 'data found' if spec.get('data') else 'NO data folder found'))
        return TASK
    except Exception as e:
        log('proof run: not started:', repr(e)[:300])
        import deliver
        deliver.lack('proof', 'the proof that was asked for could not start', repr(e), where=Path(run) / 'film')
        return None


def collect(run, cfg, result=None, log=print, station=None):
    """Read the report when it is there (never waits). Returns what was noted (also in RUN/proof/state.json), or
    None when there is nothing to note (the proof is off or was never handed out). With config intake what the
    report says, or that it is not there, is an item of the ledger as well (station: where the scene is)."""
    import deliver
    try:
        if not on(cfg):
            return None
        import lib
        run = Path(run)
        if result is None and not (run / 'tasks' / (TASK + '.json')).exists():
            return None
        note = _note(run, Path(result), {}, log) if result is not None else _collect_task(run, log)
        late_items(run, cfg, note, station, log)
        return note
    except deliver.RecordError:
        raise
    except Exception as e:
        log('proof run: not read:', repr(e)[:300])
        deliver.lack('proof', 'the proof that was asked for could not be read', repr(e), where=Path(run) / 'film')
        return None


def _admitted(run, task, spec, pinned=None):
    """The published generation of a proof task, when it is the answer to the list that is in force, of the data
    that is still the chosen one: its folder. Raises (lib.QuestionChanged, ValueError, OSError, KeyError,
    TypeError) for an answer that is not. task: the task's name; spec: the list the scheduler wrote for it.
    pinned: the pin the list must name where it is not the chosen data's (a trial version: trial_pin())."""
    import evidence
    import lib
    d = run / 's' / task
    src = evidence.admit(d, lambda out: out)
    if src is None:
        raise ValueError('no admitted proof generation')
    seed = d / 'inputs/SPEC.json'
    key, _ = lib.question('', 'code', [(spec if spec.exists() else seed, 'SPEC.json'),
                                       (run / 'hand/contracts.json', 'contracts.json')])
    if key != (d / '.made').read_text():
        raise lib.QuestionChanged('session inputs changed: ' + task)
    if not (src / 'PROOF.md').is_file() or not (src / 'proof.json').is_file():
        raise ValueError('incomplete proof report')
    done, report = _read(src / 'done.json'), _read(src / 'proof.json')
    if not isinstance(done, dict) or not isinstance(report, dict) or any(
            k not in done or done[k] != report.get(k) for k in ('ok', 'tests', 'failed')):
        raise ValueError('proof report and completion summary disagree')
    planned = _read(seed) or {}
    if planned.get('data'):
        # The question names read-only mounts. Their contents may since have changed.
        proofs = _proofs(_read(run / 'config.json'))
        if (proofs.pinned(run) if pinned is None else pinned) != planned.get('pinned'):
            raise lib.QuestionChanged('the chosen data changed' if pinned is None else 'the data of the trial version changed')
        roots = {name: Path(path) for path, name in planned['mounts']}
        def source(key):
            if not planned.get(key):
                return None
            name, rel = planned[key].split('/', 1)
            return roots[name] / rel
        if proofs.bytes_used(source('data'), source('program'), tuple((planned.get('pinned') or {}).get('map') or ())) != done.get('bytes'):
            raise lib.QuestionChanged('the data or program changed since the proof ran')
    return src


def _collect_task(run, log=print):
    """Admit only the published generation, for the contract that is still in force."""
    import evidence
    import lib
    if getattr(lib.C, 'RUN', None) is None:                # the operator's command has no scheduler behind it: what the library
        lib.C.RUN, lib.C.T0 = Path(run), time.time()       # says of a refused answer goes to the run's own log, and is not an error
        lib.own_stamp()                             # the models mode of the run this process works on from here: its stamp, read once; the seam is bound by it (lib.bind)
        lib.stamp_bound()                           # a run that is bound by hand is held to its stamp as a start holds it (lib.stamp_held): a run whose stamp is another one or was laid in later goes no further here. No config is in hand here: a run WITHOUT a stamp is not looked at and no file is opened for it, so a run whose stamp is gone is not seen here (docs/ARCHITECTURE.md, limits of that check)
    d = run / 's' / TASK
    finished = _read(run / 'q/done' / (TASK + '.json'))
    if finished is None:
        queued = (run / 'q/todo' / ('c_' + TASK + '.json')).exists()
        state = 'not started' if queued and (run / 'stop.flag').exists() else 'late'
        note = dict(task=TASK, state=state, where=str(d / 'work/out'))
        if state == 'not started':                         # the scene ended with the task still in the queue: no worker will take it
            note['how'] = 'python3 drivers/proofrun.py %s    (the operator\'s command, on the finished run)' % run
    else:
        try:
            return _note(run, _admitted(run, TASK, run / 'proof/SPEC.json'), finished, log)
        except (lib.QuestionChanged, ValueError, OSError, KeyError, TypeError) as exc:
            note = dict(task=TASK, state='invalid', ok=False, error=repr(exc)[:300])
            if (run / 'proof/PROOF.md').exists():
                (run / 'proof').rename(run / ('proof-before-%d' % time.time_ns()))
    (run / 'proof').mkdir(exist_ok=True)
    _write(run / 'proof/state.json', note)
    import deliver
    deliver.lack('proof', 'the proof that was asked for is not there', note['state'], where=run / 'film')
    log('proof run:', note['state'], note.get('error', ''))
    return note


def late_items(run, cfg, note, station=None, log=print):
    """config intake: the late report is a party that states problems like every other: a test that failed, a test
    that could not be made, and a report that is not there when the scene looks are items of the ledger. Where
    the farm phase of proof_at gives the verdict before delivery, that phase has made them. Never raises."""
    try:
        import intake
        if not intake.on(cfg) or note is None or 'farm' in phases(cfg):
            return None
        if note.get('state') == 'done':
            s3 = summarise(cfg, _read(Path(run) / 'proof' / 'proof.json'))
            named = {x['test'] for x in s3['failed']}
            more = [dict(test=t, kind=None, why='not as expected') for t in note.get('failed') or [] if t not in named]
            return _items(run, 'late', dict(state='done', failed_why=s3['failed'] + more, not_verified=s3['not_verified'], motions=s3['motions'],
                                            verified_tests=s3['verified']), cfg, station)
        return _items(run, 'late', dict(state=note.get('state'), error=note.get('error')), cfg, station)
    except Exception as e:
        import lib
        if isinstance(e, lib.QuestionChanged):
            raise
        log('proof run: what the report says was not put into the ledger:', repr(e)[:300])
        return None


def said(done):
    """What the scene's last line says of a proof that was read: (the sentence, its reason), or (None, None) for a
    proof that came out as expected. A test that was owed a verdict and got none (`open`: too few frames in its
    time, no picture to compare) was not observed, and that is no test that passed: the proof is then not taken
    as given, and the line names the tests."""
    if done.get('state') == 'not verified':                # the summary in three states (config proof_summary): nothing failed, and not all was checked
        rows = done.get('not_verified') or []
        return ('the proof that was asked for could not verify %d of its %s tests' % (len(rows), done.get('tests')),
                '; '.join('%s: %s' % (x.get('test'), x.get('why')) for x in rows))
    if not done.get('ok'):
        return 'the proof that was asked for did not come out as expected', '; '.join(done.get('failed') or [])
    owed = done.get('open') or []
    if owed:
        return 'the proof that was asked for gave no verdict on %d of its %s tests' % (len(owed), done.get('tests')), '; '.join(str(x) for x in owed)
    return None, None


def _note(run, src, finished, log=print):
    done = gather(src, Path(run) / 'proof')
    note = dict(task=TASK, where=str(src))
    if done is not None:
        note.update(state='done', report=str(Path(run) / 'proof' / 'PROOF.md'), ok=done.get('ok'), tests=done.get('tests'), failed=done.get('failed'),
                    open=done.get('open') or [],
                    seconds=done.get('seconds'), bytes=done.get('bytes'))
        if done.get('state'):                              # the summary in three states, as the report wrote it
            note.update(summary=done['state'], not_verified=done.get('not_verified') or [], motions=done.get('motions') or [])
    elif finished is None:
        note.update(state='late')                          # still running (it waits for the film): `proofrun.py RUN --collect` reads it later
    else:
        note.update(state='no report', rc=(finished or {}).get('rc'))
    (Path(run) / 'proof').mkdir(exist_ok=True)
    _write(Path(run) / 'proof' / 'state.json', note)
    import deliver                                  # the scene's last line says a proof that is not there or did not come out as expected
    what, why = ('the proof that was asked for is not there', note['state']) if note['state'] != 'done' else said(dict(note, state=note.get('summary')))
    kept = _read(Path(run) / AT / 'verdict.json')          # config proof_at: the verdict that was read before the film was delivered
    if isinstance(kept, dict) and kept.get('state') in ('failed', 'not verified') and not what:
        # the late report reads "nothing against" in two states; what the verdict before delivery said of the film stands
        what, why = kept.get('what'), kept.get('why')
        more = {k: kept.get(k) for k in ('state', 'phase', 'tests', 'verified', 'failed', 'not_verified', 'motions', 'carried')}
        deliver.told('proof', what, why, where=Path(run) / 'film', **dict(more, report=note['state']))
    else:
        deliver.told('proof', what, why, where=Path(run) / 'film',
                     **({'state': note['summary'], 'motions': note.get('motions')} if note.get('summary') else {}))
    log('proof run:', note['state'], *((('%s tests, not as expected: %s; no verdict where one was due: %s' % (
        note.get('tests'), '; '.join(note.get('failed') or []) or 'none', '; '.join(note.get('open') or []) or 'none')),)
                                       if note['state'] == 'done' else ()))
    return note


# ---------------------------------------------------------------- the same tests earlier (config proof_at)
DATA_KINDS = ('bytes', 'data', 'program', 'protocol', 'ranges')      # tests that read the data and its program and nothing of a shot
RENDER_KINDS = ('truth',)                            # tests that read the render of a saved shot file: a failure is cured in the shot (or where the row says)
UPSTREAM = ('plan', 'data', 'set')                   # what an earlier stage locked: a cure there is not in the reach of a shot's session
ACCOUNTED = {'encode': 'the encoder moves no frame in time and nothing inside a frame',
             'scale': 'one factor for the whole frame, and the test measures motion relative to the frame',
             'fade': 'a fade dims the first and the last frames and moves nothing in them'}


def planned_scene(run, sid):
    """The saved file that holds the planned camera of a shot at the moment the data is chosen: the set as it was
    put together (the integration's file), else the chosen simulation's own. (file, the task that left it), or
    (None, None): the size of the motion in the planned picture can then not be told, and the phase says so."""
    import evidence
    run = Path(run)
    names = []
    rec = _read(run / 'stage' / '2-build.json') or {}
    if isinstance(rec.get('integ'), dict) and rec['integ'].get('name'):
        names.append(str(rec['integ']['name']))
    chosen = (_read(run / 'data' / 'choice.json') or {}).get('chosen')
    if chosen:
        names.append(str(chosen))
    for name in names:
        try:
            out = evidence.admit(run / 's' / name, lambda out: out)
        except Exception:
            out = None
        f = Path(out) / ('scene_%s.blend' % str(sid).lower()) if out else None
        if f is not None and f.is_file():
            return f, name
    return None, None


def trial_pin(version):
    """The pin of a version of the data that lies in a folder of its own (data/..., the program beside it), in the
    form kit/proofs.py pinned() gives the chosen one: {"map": {name: sha256}, "record": where it lies}."""
    import simlane
    return dict(map=simlane.pinmap(version), record=str(version))


def phase_plan(run, cfg, phase, trial=None):
    """The list of one phase: (spec, mounts), as plan() gives them.
    trial: {"version": folder, "locks": {shot: the out folder of a lock}, "pinned": trial_pin(version)}: the same
    list, of a version of the data that is not the chosen one and of the locks that were made from it (again()).
    The data and its program are read from that folder, the pin is that folder's, a shot the trial names is read
    from its trial lock, and every other shot from the lock the run has. The farm phase has no such list: a trial
    has no frames of the farm."""
    run = Path(run).resolve()
    proofs = _proofs(cfg)
    tv = Path(trial['version']).resolve() if trial else None
    tl = {str(k): Path(v).resolve() for k, v in ((trial or {}).get('locks') or {}).items()}
    con = _read(run / 'hand' / 'contracts.json') or {}
    if trial and phase == 'farm':
        raise ValueError('the farm phase reads the frames of the farm, and a trial version has none')

    def located(where, sid):
        """What belongs to a shot of a trial: its trial lock where it has one (the place the run's contract gives the
        shot in the scene's clock), else the lock the run has; the data and the program of the trial version."""
        loc = proofs.locate(tl[sid], sid) if sid in tl else proofs.locate(where, sid)
        if sid in tl:
            before = 0
            for x in con.get('shots') or []:
                if str(x.get('id')) == sid:
                    loc.update(frames=loc.get('frames') or int(x.get('frames') or 0), frames_before=before, contract=str(run / 'hand' / 'contracts.json'))
                    break
                before += int(x.get('frames') or 0)
        meta = _read(tv / 'data' / 'META.json') or {}
        prog = tv / os.path.basename(str(meta.get('program') or proofs.PROGRAM))
        loc.update(data=str(tv / 'data') if (tv / 'data' / 'channels.npz').is_file() else None, program=str(prog) if prog.is_file() else None)
        return loc
    if phase == 'farm':
        spec, mounts = plan(run, cfg, parts=dict(telemetry=False))
        spec['frame_digests'] = True                       # the report names the bytes of the frames it read: carry() holds the film against them
        for row in spec['shots']:
            row['camera_of'] = 'the camera of the version that went to the farm'
    elif phase == 'lock':
        spec, mounts = plan(run, cfg, parts=dict(program_tests=False, telemetry=False), burst=int((cfg or {}).get('proof_burst', 48)),
                            locate=located if trial else None)
        spec['frame_digests'] = True
        if spec.pop('truth', None) is not None:            # the render against the data (config proof_truth of another package): not at a lock.
            mounts[:] = [m for m in mounts if m[1] != 'truth']      # No step makes the passes of an elected lock, and that row cannot pass
            spec['mounts'] = [list(m) for m in mounts]     # without delivered pictures: here it would only owe a verdict. The farm phase has it.
        for row in spec['shots']:
            row['camera_of'] = 'the camera of the trial lock' if row['id'] in tl else 'the camera of the elected lock'
    else:
        folder = tv if trial else next((d for d in (run / 'set', run / 'hand') if (d / 'data' / 'channels.npz').is_file()), None)
        if folder is None or not (folder / 'data' / 'channels.npz').is_file():
            raise ValueError('no chosen data in %s' % run if not trial else 'no data in %s' % folder)
        meta = _read(folder / 'data' / 'META.json') or {}
        prog = folder / os.path.basename(str(meta.get('program') or proofs.PROGRAM))
        mounts = [(str(folder), 'data_from')]
        spec = dict(run=run.name, contract='contracts.json', fps=float(con.get('fps') or 24), shots=[], burst=0, picture=False, telemetry=False,
                    data='data_from/data')
        if prog.is_file():
            spec['program'] = 'data_from/' + prog.name
            import simlane
            pack = simlane.program_ref(run)
            if pack:
                mounts.append((str(Path(pack).resolve()), 'ref'))
                spec['program_ref'] = 'ref'
        spec['pinned'] = proofs.pinned(run)
        marked = any(isinstance(x, dict) and x.get('data') for x in con.get('shots') or [])
        before = 0
        for x in con.get('shots') or []:                   # the planned camera of each shot, where a saved file holds it by now
            sid = str(x.get('id'))
            held = tl[sid] / ('scene_%s.blend' % sid.lower()) if sid in tl else None
            scene, who = (held, None) if held is not None and held.is_file() else planned_scene(run, sid)
            row = dict(id=sid, frames=int(x.get('frames') or 0), frames_before=before, film_start=before, kind=None,
                       led=bool(x.get('data')) if marked else True,
                       note=None if scene else 'no saved file holds the planned camera of this shot when the data is chosen')
            if scene:
                mounts.append((str(scene.parent), 'planned_' + sid))
                row.update(blend='planned_%s/%s' % (sid, scene.name),
                           camera_of='the camera of the trial lock' if who is None else 'the planned camera (the set as %s left it)' % who)
            spec['shots'].append(row)
            before += int(x.get('frames') or 0)
        spec['lock_rows'] = False
        spec['mounts'] = [list(m) for m in mounts]
    if trial:                                              # the bytes this list speaks of: the trial's, by the pin of its own folder
        spec['pinned'] = trial.get('pinned') or trial_pin(tv)
        spec['trial'] = dict(version=str(tv), locks={k: str(v) for k, v in sorted(tl.items())})
    spec['phase'] = phase
    spec['sizes'] = True                                   # how large the led motion is in the picture of the camera this phase has
    if isinstance((cfg or {}).get('proof_resolve'), dict):
        spec['resolve'] = dict(cfg['proof_resolve'])
    if three(cfg):
        spec['summary'] = 'three'
    return spec, mounts


def phase_task(run, phase):
    """The name of the task that holds a phase now. The first has the phase's own name; a phase that was made again
    because what it read was replaced has `_r<n>` after it (RUN/proof_at/<phase>/SPEC.json `task`)."""
    spec = _read(Path(run) / AT / phase / 'SPEC.json')
    return str((spec or {}).get('task') or PHASE_TASK[phase]) if isinstance(spec, dict) else PHASE_TASK[phase]


def generation(run, phase):
    """1 for the first task of a phase, n for the n-th (phase_begin makes a phase again when what it read was replaced)."""
    spec = _read(Path(run) / AT / phase / 'SPEC.json')
    return int((spec or {}).get('generation') or 1) if isinstance(spec, dict) else 1


def label(phase, gen=1):
    """What the items of a phase carry after `@` in their key: the phase, and `.r<n>` for the n-th making of it."""
    return phase if int(gen or 1) <= 1 else '%s.r%d' % (phase, gen)


class NoDataPin(ValueError):
    """The chosen data of a run cannot be named by a pin (data_pin() says why): nothing was asked of data that a
    reader could hold, and a pin of nothing is no pin."""


def _pin_of(pinned):
    """The one expression of the digest of a pin: what data_pin() returns whole and data_tag() shortens."""
    import hashlib
    return hashlib.sha256(json.dumps(pinned, sort_keys=True, default=str).encode()).hexdigest()


def data_pin(run, cfg=None):
    """The chosen data of a run as its records pin it now: (the record under the run that names the choice, the
    SHA-256 of that pin, 64 hex). The one place that makes this digest: who writes a closing that was asked of
    the data (closing.asked_of.data, closing.asked_of.pin) and who reads one call this function, and neither makes
    a digest beside it. cfg: the config of the run; None: RUN/config.json is read, here and nowhere else. The pin
    is what the kit OF THE RUN says is pinned (kit/proofs.py pinned(), from the config's `kit` folder where the
    run sets one): a kit with another pinned() names another pin of the same records.
    NoDataPin where there is nothing to name: the kit of the run cannot be loaded, no record of the run names
    chosen data, or the record names no file of it (a choice that cannot be read pins nothing). Not held by the
    pin: that the files are still the bytes the map names (the proof's first test, "The bytes this proof read")."""
    run = Path(run)
    cfg = cfg if cfg is not None else (_read(run / 'config.json') or {})
    try:
        pinned = _proofs(cfg).pinned(run)
    except Exception as e:
        raise NoDataPin('the kit of the run could not be read for the pin of its data (%s)' % repr(e)[:200])
    if not isinstance(pinned, dict) or not pinned.get('record'):
        raise NoDataPin('no record of the run names chosen data (data/choice.json, stage/2-build.json, stage/1-solo.json)')
    if not isinstance(pinned.get('map'), dict) or not pinned['map']:
        raise NoDataPin('the record %s names the chosen data and pins no file of it' % pinned['record'])
    return str(pinned['record']), _pin_of(pinned)


def data_tag(run, cfg=None):
    """A short name of the chosen data as it is pinned now: another pin, another name. The proof's own count of
    what it has asked (`put_to`, `after_version`, `seen_again.version`): the first 12 hex of the digest data_pin()
    gives whole, also where data_pin() refuses (the name of nothing pinned is a name too: it is no pin)."""
    return 'data:' + _pin_of(_proofs(cfg).pinned(run))[:12]


def replaced(run, cfg, phase, spec):
    """What an early phase read that the scene does not stand on any more: the chosen data as it was pinned when
    the phase was planned is not the chosen data now (a later stage chose or wrote other data). {"what", "before",
    "now"}, or None while the phase speaks of what is chosen. The farm phase is planned when the frames it reads
    are admitted, after every stage that can change the data: it is not asked."""
    if phase not in ('data', 'lock') or not isinstance(spec, dict) or 'pinned' not in spec:
        return None
    now = _proofs(cfg).pinned(run)
    return None if now == spec.get('pinned') else dict(what='the chosen data', before=spec.get('pinned'), now=now)


def _set_aside(run, phase, folder, name, gone, station=None, log=print):
    """A phase whose list names data that is not the chosen data any more. Its folder is set aside with a record of
    what was replaced (REPLACED.json); every item it made, also one a rule of this package had cured on those
    bytes, stands as unverified with `replaced`: what was found on the bytes before says nothing of the bytes that
    took their place. Returns the name of the task that makes the phase again."""
    import closure
    import intake
    n = 2
    while (run / 'tasks' / ('%s_r%d.json' % (PHASE_TASK[phase], n))).exists():
        n += 1
    new, gen = '%s_r%d' % (PHASE_TASK[phase], n), generation(run, phase)
    aside = run / AT / ('%s-replaced-%d' % (phase, gen))
    while aside.exists():
        aside = aside.with_name(aside.name + 'x')
    folder.rename(aside)
    _write(aside / 'REPLACED.json', dict(phase=phase, generation=gen, task=name, again=new, what=gone['what'], before=gone.get('before'), now=gone.get('now'),
                                         station=station, at=time.time()))
    marked = 0
    for it in closure.items(run, source='proof') if (run / closure.LEDGER).is_file() else []:
        if it.get('phase') != phase or int(it.get('generation') or 1) != gen or it.get('replaced') or it.get('state') not in ('left', 'note'):
            continue                                       # (an item a lane closed, state repair, is that lane's: it is not marked; _items() says what the phase made again sees)
        intake.leave(run, it['id'], 'unverified', 'it was found on %s, and %s was replaced since: what was found there says nothing of what took its '
                     'place; the phase is made again (%s)' % (it.get('saw') or 'what the phase read', gone['what'], new),
                     replaced=dict(phase=phase, generation=gen, what=gone['what'], aside=aside.name, task=name, again=new, station=station),
                     needs=['the same test on what replaced it'])
        marked += 1
    log('proof at %s: %s was replaced since this phase was planned: its report is set aside (%s), %d of its findings are marked, the phase is made again as %s'
        % (phase, gone['what'], aside.name, marked, new))
    return new, gen + 1


def phase_begin(run, phase, contract, cfg, task=None, log=print, station=None):
    """Hand out the task of one phase, when config `proof_at` names it and the scene has data. Returns the task's
    name or None. Never waits and never raises: an early phase that cannot start is said in the log, and the late
    report is what it was. A phase that was handed out and whose data has been replaced since (replaced()) is made
    again under a new name; what the first making found is marked as about the bytes before (_set_aside)."""
    try:
        if phase not in phases(cfg):
            return None
        import lib
        run, name, gen = Path(run), phase_task(run, phase), None
        if not isinstance((_read(contract) or {}).get('data'), dict):
            return None
        folder = run / AT / phase
        old = _read(folder / 'SPEC.json')
        held = (run / 'tasks' / (name + '.json')).exists() and isinstance(old, dict) and old.get('mounts') is not None
        gone = replaced(run, cfg, phase, old) if held else None
        if held and gone is None:
            spec, mounts = old, [tuple(m) for m in old['mounts']]       # the scene was started again: the same task
        else:
            if gone is not None:                           # the data it read was replaced: the phase is made again, of the data that is chosen now
                name, gen = _set_aside(run, phase, folder, name, gone, station, log)
            elif folder.is_dir():                          # a report of this phase from before a redo: set aside, like RUN/proof in begin()
                folder.rename(run / AT / time.strftime(phase + '-before-%m%d-%H%M%S'))
                name = PHASE_TASK[phase]
                if phase == 'farm' and (run / AT / 'verdict.json').exists():       # the verdict it gave spoke of that film
                    (run / AT / 'verdict.json').rename(run / AT / time.strftime('verdict-before-%m%d-%H%M%S.json'))
            folder.mkdir(parents=True, exist_ok=True)
            spec, mounts = phase_plan(run, cfg, phase)
            if gen:
                spec.update(task=name, generation=gen)
            _write(folder / 'SPEC.json', spec)
        (task or lib.code_task)(name, [(folder / 'SPEC.json', 'SPEC.json'), (Path(contract), 'contracts.json')], command(), ngpu=0,
                                minutes=float((cfg or {}).get('proof_min', 60)), ro=['%s:%s' % tuple(m) for m in mounts],
                                kit=_kit(cfg) if (cfg or {}).get('kit') else None)
        log('proof at %s: handed out (%s)' % (phase, name))
        return name
    except Exception as e:
        log('proof at %s: not started:' % phase, repr(e)[:300])
        return None


def phase_again(run, phase, contract, cfg, task=None, log=print, station=None):
    """An early phase that was handed out, when the data it read has been replaced since (replaced(): a later stage
    chose or wrote other data): it is made again (phase_begin). Returns the new task's name; None when nothing was
    replaced or the phase was never handed out. Never raises."""
    try:
        if phase not in phases(cfg):
            return None
        spec = _read(Path(run) / AT / phase / 'SPEC.json')
        if not (Path(run) / 'tasks' / (phase_task(run, phase) + '.json')).exists() or replaced(run, cfg, phase, spec) is None:
            return None
    except Exception as e:
        log('proof at %s: not looked at again:' % phase, repr(e)[:300])
        return None
    return phase_begin(run, phase, contract, cfg, task=task, log=log, station=station)


def summarise(cfg, report):
    """The three states of a report, from its rows (kit/proofs.py three_way): what the ledger and the delivery are
    told, whatever `ok` means in the report itself."""
    return _proofs(cfg).three_way((report or {}).get('results') or [])


def _told(cfg, rep):
    """What a report says, in the fields a phase's note keeps and _items() and again_answer() read: its state of
    three, the tests that failed, those that could not be made, those that are as expected, the motions, and the
    sizes of the led motions in the picture."""
    s3 = summarise(cfg, rep)
    return dict(summary=s3['state'], verified=len(s3['verified']), failed_why=s3['failed'], not_verified=s3['not_verified'], motions=s3['motions'],
                verified_tests=s3['verified'],
                sizes=[dict(shot=r.get('shot'), camera=r.get('camera'), lines=r.get('lines'), error=r.get('unmeasured') or r.get('error'),
                            rows=[{k: x.get(k) for k in ('part', 'what', 'state', 'why', 'box_px', 'step_rms', 'step_max', 'travel', 'rms')}
                                  for x in r.get('rows') or []])
                       for r in (rep or {}).get('results') or [] if r.get('kind') == 'size'])


def phase_read(run, phase, cfg, wait_s=0, log=print, sleep=time.sleep):
    """The report of one phase, when its task has published it: copied to RUN/proof_at/<phase>/ and summed up in
    three states. Waits at most wait_s seconds for the task to end. Returns the note (RUN/proof_at/<phase>/state.json):
    state `done` (with `summary`), `pending` (not there yet), `invalid` (an answer to another list or of other data),
    `no report`; None when the phase was not asked for or never handed out. A note that is final is read once."""
    if phase not in phases(cfg):
        return None
    import lib
    run, name = Path(run), phase_task(run, phase)
    folder = run / AT / phase
    if not (run / 'tasks' / (name + '.json')).exists():
        return None
    old = _read(folder / 'state.json')
    if isinstance(old, dict) and old.get('state') in ('done', 'invalid', 'no report'):
        return old
    t0, limit = time.time(), time.time() + max(0.0, float(wait_s))
    while _read(run / 'q/done' / (name + '.json')) is None and time.time() < limit:
        sleep(2)
    finished = _read(run / 'q/done' / (name + '.json'))
    note = dict(task=name, phase=phase, generation=generation(run, phase))
    if finished is None:
        note.update(state='pending', waited_s=round(time.time() - t0, 1))
    else:
        try:
            src = _admitted(run, name, folder / 'SPEC.json')
            done = gather(src, folder)
            if done is None:
                note.update(state='no report', rc=finished.get('rc'))
            else:
                told = _told(cfg, _read(folder / 'proof.json') or {})
                note['sizes'] = told.pop('sizes')
                note.update(state='done', report=str(folder / 'PROOF.md'), ok=done.get('ok'), tests=done.get('tests'), failed=done.get('failed'),
                            open=done.get('open') or [], seconds=done.get('seconds'), bytes=done.get('bytes'), **told, ended=finished.get('end'))
        except (lib.QuestionChanged, ValueError, OSError, KeyError, TypeError) as exc:
            note.update(state='invalid', ok=False, error=repr(exc)[:300])
    folder.mkdir(parents=True, exist_ok=True)
    _write(folder / 'state.json', note)
    log('proof at %s:' % phase, note['state'], *((note.get('summary'), '%s tests, failed: %s; not verified: %s' % (
        note.get('tests'), '; '.join(x['test'] for x in note.get('failed_why') or []) or 'none',
        '; '.join(x['test'] for x in note.get('not_verified') or []) or 'none')) if note['state'] == 'done' else (note.get('error', ''),)))
    return note


def carry(run, cfg=None):
    """Is the film made of the frames the farm phase tested? A verdict speaks of the frames it saw. For every shot
    the report read from the farm: the bytes of each frame it read (the report's own digests) against the bytes
    of the picture the film stage put at that place of the film (RUN/film/seq, the encoder's input), and what the
    encoder was told to do with them. Carried: every frame read is the film's frame, in the film's order, the
    master holds as many pictures as the sequence, and each step between the sequence and the master is one this
    test accounts for (ACCOUNTED). Anything else is not carried, with the reason: the verdict then stays a verdict
    about the farm's frames, and the film is not verified by it. Returns {shot: {...}}; written to
    RUN/proof_at/farm/carry.json."""
    run = Path(run)
    proofs = _proofs(cfg)
    report = _read(run / AT / 'farm' / 'proof.json') or {}
    plan_ = _read(run / 'farm' / 'plan.json') or {}
    film = _read(run / 'stage' / '7-film.json') or {}
    cfg = cfg if cfg is not None else (_read(run / 'config.json') or {})
    masters = {n: r for n, r in (film.get('files') or {}).items() if isinstance(r, dict)}
    steps = [dict(name='encode', what='libx264, one picture of the sequence for one picture of the film')]
    if any(((r.get('check') or {}).get('size')) for r in masters.values()):
        steps.append(dict(name='scale', what='to %s' % '; '.join('%s %s' % (n, 'x'.join(str(v) for v in (r.get('check') or {}).get('size') or []))
                                                              for n, r in sorted(masters.items()))))
    if cfg.get('fades', True):
        steps.append(dict(name='fade', what='in over 0.4 s, out over 0.6 s'))
    for st in steps:
        st['accounted'] = st['name'] in ACCOUNTED
        st['why'] = ACCOUNTED.get(st['name'], 'this test does not account for it')
    out, start = {}, 0
    for g in plan_.get('groups') or []:
        sid, n = str(g.get('sid')), int(g.get('frames') or 0)
        r = next((x for x in report.get('results') or [] if x.get('kind') == 'picture' and str(x.get('shot')) == sid), None)
        pics = (r or {}).get('pictures') or {}
        dig = pics.get('digests') if isinstance(pics.get('digests'), dict) else None
        row = dict(result='frames:%s' % sid, tested=len(dig or {}), same=0, carried=False, steps=steps, film_start=start)
        if g.get('pick') or film.get('partial'):
            row['why'] = 'the farm rendered chosen frames only: no film was cut from this shot frame by frame'
        elif r is None or not dig or pics.get('kind') != 'farm':
            row['why'] = 'the farm phase read no farm frames of this shot (%s)' % (pics.get('kind') or 'it has no picture test of it')
        else:
            other = []
            for f, sha in sorted(dig.items(), key=lambda kv: int(kv[0])):
                link = run / 'film' / 'seq' / ('%06d.png' % (start + int(f)))
                try:
                    if proofs.digest(link) != sha:
                        other.append(int(f))
                except OSError:
                    other.append(int(f))
            row.update(same=len(dig) - len(other))
            bad = [n_ for n_, m in sorted(masters.items()) if m.get('rc') != 0 or (m.get('check') or {}).get('frames') != film.get('frames')]
            if other:
                row.update(other=other[:40], why='%d of the %d frames the test read are not the pictures at their places in the film (frames %s%s): '
                           'they were changed or exchanged after the test read them' % (len(other), len(dig), ', '.join(str(f) for f in other[:8]),
                                                                                         ', ...' if len(other) > 8 else ''))
            elif not masters or bad:
                row['why'] = 'no master holds every picture of the sequence (%s)' % (', '.join(bad) or 'no master was made')
            elif not all(st['accounted'] for st in steps):
                row['why'] = 'between the sequence and the master lies a step this test does not account for: %s' % ', '.join(
                    st['name'] for st in steps if not st['accounted'])
            else:
                row.update(carried=True, why='the %d frames the test read are the pictures at their places in the film, byte for byte; '
                           'between them and the master lie only: %s' % (len(dig), ', '.join(st['name'] for st in steps)))
        out[sid] = row
        start += n
    (run / AT / 'farm').mkdir(parents=True, exist_ok=True)
    _write(run / AT / 'farm' / 'carry.json', out)
    return out


def _n(v):
    return 'unknown' if v is None else '%.3g' % float(v)


def version_at(run, phase, sid):
    """The name of the version a phase speaks of: `planned` when the data is chosen, the elected lock, the version
    that went to the farm."""
    run = Path(run)
    if phase == 'data':
        return 'planned'
    if phase == 'farm':
        g = next((g for g in (_read(run / 'farm' / 'plan.json') or {}).get('groups') or [] if str(g.get('sid')) == str(sid)), None)
        if g and g.get('version'):
            return str(g['version'])
    for st in ('5b-look', '5-fix'):
        row = ((_read(run / 'stage' / (st + '.json')) or {}).get('shots') or {}).get(sid)
        if isinstance(row, dict) and row.get('version') and phase == 'farm':
            return str(row['version'])
    win = ((_read(run / 'stage' / '4-shots.json') or {}).get('shots') or {}).get(sid)
    return str(win['winner']) if isinstance(win, dict) and win.get('winner') else None


def _items(run, phase, note, cfg, station=None, carried=None):
    """What one phase's note states, as ledger items of source `proof` (checks/intake.put): a failed test, a test
    that could not be made (kind `not checked`: what, why, what evidence would settle it), a verdict that is not
    there (kind `pending`), and for the farm phase a verdict that is not carried over to the film. An early phase
    names the frames it saw in its words: its item is about those frames. A failed test of the data or its program
    names where its cure lies (`reach`: data, `reach_by`: proof) and how a cure is shown (`verify_by`: the same test
    made again); so does a failed test of a shot's render (`reach`: shot) and any row that names its reach itself. The question of an item of an earlier phase, or of this phase as it was made before the data was
    replaced, is put to this report: cured by the rule, still, or could not be told."""
    import closure
    import intake
    names, out = intake.names_of(run), []
    known = {x['id']: x for x in closure.load(run)['items']}
    seen = dict(data='the chosen data and its program', lock='the frames of the elected lock', farm='the frames of the farm',
                late='the frames of the farm')[phase]      # late: the report of the task that waits for the film (config proof alone)
    ev = ['proof/PROOF.md', 'proof/proof.json'] if phase == 'late' else ['%s/%s/PROOF.md' % (AT, phase), '%s/%s/proof.json' % (AT, phase)]
    report = ev[1]                                         # the report these items are stated from, by its path under the run: every item carries it from
    #                                                        its birth (`report`), and a verdict that came is asked of it (closing.asked_of.report): one string
    task = TASK if phase == 'late' else phase_task(run, phase)
    gen = generation(run, phase) if phase in PHASES else 1
    at = label(phase, gen)                                 # the n-th making of a phase (the data was replaced) states items of its own
    order = lambda p, g: (PHASES.index(p) if p in PHASES else len(PHASES), int(g or 1))
    here = order(phase, gen)

    def shot_of(test):
        tail = str(test).rpartition(': ')[2]
        return tail if ': ' in str(test) and ' ' not in tail else None

    def put(key, shot, text, kind, cls, words, **more):
        out.append(intake.put(run, 'proof', shot, '%s@%s' % (intake._key(key), at), text, kind=kind, question=str(key), evidence=ev, rank=0,
                              raised_by=[task], station=station, names=names, known=known, phase=phase, saw=seen, report=report,
                              generation=gen if gen > 1 else None, left=(cls, words), **more))

    def earlier(kinds, question=None):
        """The items an earlier phase made, or this phase before the data was replaced, of these kinds (and this question)."""
        return [x for x in sorted(known.values(), key=lambda x: x['id'])
                if x.get('source') == 'proof' and x.get('kind') in kinds and x.get('phase') in PHASES and x.get('state') in ('left', 'note')
                and order(x['phase'], x.get('generation')) < here and (question is None or x.get('question') == question)]
    kit = []                                               # the kit of the run, loaded once where a closing is asked of the locks

    def asked_of(shot, title, tag, also=None):
        """The one thing a closing of this phase was asked of, as intake.cure() takes it (version, or report, or
        data; never two). A shot's item after the data phase: the version of the shot this phase read (`tag`: the
        elected lock, the version that went to the farm; None where the shot has none, and the closing then names
        nothing). Everything else was asked of no version of a shot, and the item keeps the proof's short name of
        what was read as `after_version` (as `put_to` does):
        - the test LOCKS after the data phase read the lock record of every shot: the versions as a list, the saved
          file of each as its own lock states it (`blend_sha256` of check/check.json: the file the test READ, which
          is not the file that was rendered where a finish changed it), and their fingerprint as the pin. Where one
          version has no such record of its own lock, the list stands without files and without a pin;
        - every other item of no shot, and a shot's item at the data phase, read the chosen data: the record that
          names it and its pin (data_pin()), or, where the run pins nothing, the words of that refusal and no pin.
          also: a file that was read beside the data at the data phase and is pinned by nothing.
        Versions, files and the pin are read here, at the write, not from the list the report was planned with."""
        if shot and phase != 'data':
            return dict(version=tag)
        more = dict(version=None, after_version=tag)
        if not shot and title == LOCKS and phase != 'data':
            if not kit:
                kit.append(_proofs(cfg))
            names, pins = [], {}
            for s in (_read(Path(run) / 'hand' / 'contracts.json') or {}).get('shots') or []:
                v = version_at(run, 'farm' if phase == 'late' else phase, str(s.get('id')))
                if not v:
                    continue
                names.append(str(v))
                try:
                    lock = kit[0].locate(run, str(s.get('id'))).get('lock')
                except (ValueError, OSError):
                    lock = None
                h = (_read(Path(lock) / 'check' / 'check.json') or {}).get('blend_sha256') if lock and closure.tag_of(lock) == str(v) else None
                if isinstance(h, str) and h:
                    pins[str(v)] = h
            names = sorted(set(names))
            return dict(more, version=names, words=dict(read=LOCKS_READ), **({'pins': pins} if names and sorted(pins) == names else {}))
        try:
            record, pin = data_pin(run, cfg)
        except NoDataPin as e:
            return dict(more, words=dict(no_data=str(e), also_read=also))
        return dict(more, data=record, pin=pin, words=dict(also_read=also))
    if note is None:
        return out
    if note.get('state') != 'done':
        put('the verdict of the proof', None, 'The proof of %s gave no verdict that could be read: %s' % (seen, note.get('error') or note.get('state')),
            'pending', 'unverified', 'the verdict of the proof was not there when it was read (%s%s): the motion is not verified by it' % (
                note.get('state'), ', waited %s s' % note['waited_s'] if note.get('waited_s') is not None else ''))
        return out
    waited = known.get(closure.ident('proof', None, '%s@%s' % (intake._key('the verdict of the proof'), at)))
    motions = note.get('motions') or []
    for x in note.get('failed_why') or []:
        sid = shot_of(x['test'])
        # where a cure lies: what the row says of itself, else by what the test reads (the data and its program; the render of a shot file)
        reach = x.get('reach') or ('data' if x.get('kind') in DATA_KINDS else 'shot' if x.get('kind') in RENDER_KINDS else None)
        more = dict(reach=reach, reach_by='proof', verify_by=dict(rule='proof', phase=phase, test=x['test']),
                    **{k: x[k] for k in ('reach_why', 'beside') if x.get(k)}) if reach else {}      # (what the row itself says of where its cure lies)
        if reach in UPSTREAM:                              # a cure is a change of what an earlier stage locked
            put(x['test'], sid, '%s: not as expected on %s. %s' % (x['test'], seen, x['why']), 'test failed', 'upstream_not_offered',
                'the proof found it on %s; a cure needs %s, which an earlier stage locked, and no stage of this run was offered it%s'
                % (seen, dict(data='the data or its program', set='the set', plan='the plan')[reach], ' (%s)' % x['reach_why'] if x.get('reach_why') else ''),
                **more)
        else:
            put(x['test'], sid, '%s: not as expected on %s. %s' % (x['test'], seen, x['why']), 'test failed', 'bounds',
                'the proof found it on %s; no stage of this run acts on a verdict of the proof' % seen,
                motions=[m for m in motions if m['shot'] == sid] or None, **more)
    for x in note.get('not_verified') or []:
        sid = shot_of(x['test'])
        put(x['test'], sid, '%s: could not be checked on %s. %s' % (x['test'], seen, x['why']), 'not checked', 'unverified',
            '%s Needed: %s.' % (x['why'], x.get('needs')), needs=[x.get('needs')] if x.get('needs') else None,
            motions=[m for m in motions if m['shot'] == sid] or None)
    # the question of an earlier item, put to this report: the same test, made on what this phase read, says cured (a rule: the
    # test is as expected here), still, or could not be told. Asked once of each phase and version.
    failed = {x['test']: x for x in note.get('failed_why') or []}
    missing = {x['test']: x for x in note.get('not_verified') or []}
    passed = set(note.get('verified_tests') or [])
    for old in earlier(('test failed', 'not checked')):
        title = old.get('question')
        if title not in failed and title not in missing and title not in passed:
            continue                                       # this phase does not make that test
        tag = version_at(run, 'farm' if phase == 'late' else phase, old['shot']) if old.get('shot') else data_tag(run, cfg)
        if (old.get('put_to') or {}).get(at) == tag:
            continue
        asked = dict(old.get('put_to') or {}, **{at: tag})
        if title in failed:
            known[old['id']] = intake.leave(run, old['id'], 'still', 'the same test is not as expected on %s: %s' % (seen, failed[title]['why']),
                                            after='still', after_version=tag, put_to=asked)
        elif title in missing:
            known[old['id']] = intake.leave(run, old['id'], 'unverified', 'the same test was put to %s and could not be made there: %s'
                                            % (seen, missing[title]['why']), after='unverified', after_version=tag, put_to=asked)
        else:
            known[old['id']] = intake.cure(run, old, title, by='rule:the same test of the proof on %s' % seen, evidence=ev[1], put_to=asked, task=task,
                                           **asked_of(old.get('shot'), title, tag))
    # an earlier item that a lane closed (state repair: lanework/reopen.py kept a version on the answer of again() on its trial): it
    # keeps its state, whoever closed it answers for that. What the same test says in this report, of the version in use, is
    # written beside it (`seen_again`); where the test is not as expected here, this phase has raised its own row above, and the
    # closed item names that row.
    raised_here = {x.get('question'): x['id'] for x in out if x.get('kind') == 'test failed'}
    for old in sorted(known.values(), key=lambda x: x['id']):
        title = old.get('question')
        if not (old.get('source') == 'proof' and old.get('kind') in ('test failed', 'not checked') and old.get('phase') in PHASES
                and old.get('state') in ('repair', 'dismissed', 'explained') and order(old['phase'], old.get('generation')) < here
                and (title in failed or title in passed)):
            continue
        tag = version_at(run, 'farm' if phase == 'late' else phase, old['shot']) if old.get('shot') else data_tag(run, cfg)
        now = dict(phase=at, version=tag, answer='still' if title in failed else 'cured', evidence=ev[1],
                   **({'item': raised_here.get(title), 'why': failed[title]['why']} if title in failed else {}))
        if old.get('seen_again') != now:
            known[old['id']] = closure.settle(run, old['id'], old['state'], old.get('by'), old.get('why'), seen_again=now)
    # how large each led motion is in the picture of the camera this phase has: a motion too small to be compared or
    # to be seen goes to whoever can still change the framing, the lens or the amplitude, with the numbers
    can = dict(data=['shot', 'plan', 'data'], lock=['shot', 'data']).get(phase, [])
    who = dict(shot='the author of the shot (the lens and the framing inside the camera zone)', plan='the plan (the framing the contract gives the shot)',
               data='the simulation (the amplitude of the motion)')
    for srow in note.get('sizes') or []:
        sid, cam = srow.get('shot'), srow.get('camera') or 'the camera of this phase'
        tag = version_at(run, phase, sid)
        if srow.get('error'):
            put('the size of the led motion in the picture: %s' % sid, sid, 'The size of the led motion in the picture of shot %s could not be measured: %s'
                % (sid, srow['error']), 'not checked', 'unverified', 'no size could be measured through %s: %s' % (cam, srow['error']),
                needs=['a saved file of the shot with its camera at this point of the scene'], version=tag)
            continue
        for x in srow.get('rows') or []:
            key = 'size %s: %s' % (x['part'], sid)
            small, untold = x['state'] in ('too small', 'smaller than a region'), x['state'] == 'could not be told'
            nums = {k: x.get(k) for k in ('step_rms', 'step_max', 'travel', 'rms', 'box_px') if x.get(k) is not None}
            for old in earlier(('size',), key):            # the same question, put again to the camera of this phase
                if old.get('shot') != sid or (old.get('put_to') or {}).get(at) == tag:
                    continue                               # (asked once of each version: a second start of the scheduler reads the phases again)
                asked = dict(old.get('put_to') or {}, **{at: tag})
                if small:
                    known[old['id']] = intake.leave(run, old['id'], 'still', 'through %s the motion is still too small: %s' % (cam, x['why']),
                                                    after='still', after_version=tag, put_to=asked)
                elif not untold:
                    known[old['id']] = intake.cure(run, old, old.get('question'), by='rule:the size of the led motion in the picture', evidence=ev[1],
                                                   put_to=asked, task=task, **asked_of(sid, None, tag, also=PLANNED_READ))
            if small:
                put(key, sid, 'The data moves %s (%s) by %s px RMS about its mean, largest step %s px, travel %s px, in the picture through %s at %s lines: %s'
                    % (x['part'], x.get('what') or 'a part the contract names', _n(x.get('rms')), _n(x.get('step_max')), _n(x.get('travel')), cam,
                       srow.get('lines'), x['why']), 'size', 'bounds',
                    'the proof measured it on %s; no stage of this run acts on a verdict of the proof. Who could still change it when it was found: %s'
                    % (seen, '; '.join(who[c] for c in can) or 'nobody: the frames are rendered'),
                    reach=can[0] if can else None, addressed=can or None, numbers=nums, version=tag)
            elif untold:
                put(key, sid, 'The size of the motion the data gives %s in the picture through %s could not be told: %s' % (x['part'], cam, x['why']),
                    'not checked', 'unverified', x['why'], needs=['a file of the shot in which the named part is in the frame'], version=tag)
    for sid, row in sorted((carried or {}).items()):
        if not row.get('carried'):
            put('the film against the frames the proof tested: %s' % sid, sid,
                'The verdict of the proof about shot %s is a verdict about the frames of the farm, and is not carried over to the film: %s' % (sid, row.get('why')),
                'not checked', 'unverified', 'the film is not shown to be made of the tested frames: %s' % row.get('why'),
                needs=['the same test on the pictures of the delivered master'])
    # LAST, after every item of this report is written: the verdict that was not there has come. (Written first, a failure of a later
    # line of this function, which the callers say in the log and go on, would leave the item cured and no item of what the report found.)
    if waited is not None and waited.get('kind') == 'pending' and not waited.get('closing'):
        # what was asked is the report itself, no version, and no more than that it is there and was read (what it says of a shot's motion
        # is the items above): the closing names it as the item does (`report`) and the SHA-256 of its bytes as they are read here. A
        # report whose bytes cannot be read is not there: the item stays as it stands
        import hashlib
        try:
            seen_bytes = hashlib.sha256((Path(run) / report).read_bytes()).hexdigest()
        except OSError:
            seen_bytes = None
        if seen_bytes:
            intake.cure(run, waited, 'is the report of the proof there', None, 'rule:the report of the proof was read', ev[1], task=task, report=report, pin=seen_bytes)
    return out


def phase_note(run, phase, cfg, wait_s=0, station=None, log=print, sleep=time.sleep):
    """Read one phase and tell the ledger what it found (config proof_at). Never raises: a phase that cannot be
    read is said in the log. Returns the note or None."""
    try:
        note = phase_read(run, phase, cfg, wait_s=wait_s, log=log, sleep=sleep)
        if note is not None and note.get('state') != 'pending':
            _items(run, phase, note, cfg, station)
        return note
    except Exception as e:
        import lib
        if isinstance(e, lib.QuestionChanged):
            raise
        log('proof at %s: not read:' % phase, repr(e)[:300])
        return None


# ---------------------------------------------------------------- the same test, made again on a trial version
def again_answer(item, told, seen='the trial version'):
    """What a report says of the question of one item of the proof: (outcome, reason). told: the report as _told()
    sums it up. CURED: the test of the item's question is in this report and is as expected there. STILL: it is
    there and is not as expected. UNTOLD: it could not be told (the report has no such test, or the test gave no
    verdict). An item of kind `size` is asked of the size rows of its shot and part."""
    q = str((item.get('verify_by') or {}).get('test') or item.get('question') or '')
    if item.get('kind') == 'size':
        sid = item.get('shot')
        for srow in told.get('sizes') or []:
            if srow.get('shot') != sid:
                continue
            if srow.get('error'):
                return UNTOLD, 'no size could be measured on %s: %s' % (seen, srow['error'])
            for x in srow.get('rows') or []:
                if 'size %s: %s' % (x.get('part'), sid) != q:
                    continue
                if x.get('state') in ('too small', 'smaller than a region'):
                    return STILL, 'on %s the motion is still too small: %s' % (seen, x.get('why'))
                if x.get('state') == 'could not be told':
                    return UNTOLD, 'on %s the size could not be told: %s' % (seen, x.get('why'))
                return CURED, 'on %s the motion is large enough to be compared (%s)' % (seen, x.get('state'))
        return UNTOLD, 'the report of %s has no size of this part in this shot' % seen
    for x in told.get('failed_why') or []:
        if x.get('test') == q:
            return STILL, 'the same test is not as expected on %s: %s' % (seen, x.get('why'))
    for x in told.get('not_verified') or []:
        if x.get('test') == q:
            return UNTOLD, 'the same test could not be made on %s: %s' % (seen, x.get('why'))
    if q and q in (told.get('verified_tests') or []):
        return CURED, 'the same test is as expected on %s' % seen
    return UNTOLD, 'the list of this phase, made of %s, has no test "%s": nothing says whether it is cured' % (seen, q)


def limits(run, task, spec):
    """What a task of the proof was made with, in a form two makings are compared by `==`: every key of its list
    (SPEC.json, as read from the file) that does not only name the bytes read (NAMES; in a shot's row SHOT_NAMES),
    `contract`: the digest of contracts.json as the task was handed it (RUN/s/<task>/attachments.json), for the
    bounds a test of the data is held to are in the contract and not in the list, and `pin`: whether the list
    names a pin at all (without one the test of the data holds every file beside the channels against it, with one
    the files the pin names). A key that is not known here counts as a limit. None where the list or the task's
    record of its files is not there.
    Equal limits say: the same list and the same contract. They do NOT say the same program: no record of a task
    names the bytes of the kit that ran (the library records the kit folder by its path), and the numbers that set
    how a test is made are defaults inside the kit program, in no list. Nor WHICH files a pin names (they are in
    `pinned`, a name of bytes). The limits are compared whole: a row of another shot that changed reads unequal."""
    con = (_read(Path(run) / 's' / str(task) / 'attachments.json') or {}).get('contracts.json')
    if not isinstance(spec, dict) or not con:
        return None
    return dict({k: v for k, v in spec.items() if k not in NAMES}, contract=con, pin=bool(spec.get('pinned')),
                shots=[{k: v for k, v in s.items() if k not in SHOT_NAMES} for s in spec.get('shots') or [] if isinstance(s, dict)])


def raised_at(run, item, phase):
    """The list that raised an item of the proof: {"record": its folder, counted from RUN, as it is named when this
    is asked, "phase", "generation": which making of the phase it is, "list": the SHA-256 of its SPEC.json,
    "limits": limits() of it}, or None when it is not found. RUN/proof_at/<phase> while that making of the phase
    stands; a making that was set aside because its data was replaced (_set_aside) is
    RUN/proof_at/<phase>-replaced-<n>: the one of the generation the item carries. `record` is a NAME, and the
    making it names is set aside under another name when the phase is made once more: what is kept of a raising is
    followed to its folder by making()."""
    run = Path(run)
    for folder in [run / AT / phase] + sorted((run / AT).glob(phase + '-replaced-*')):
        spec = _read(folder / 'SPEC.json')
        if isinstance(spec, dict) and int(spec.get('generation') or 1) == int(item.get('generation') or 1):
            made = limits(run, spec.get('task') or PHASE_TASK[phase], spec)
            return dict(record=str(folder.relative_to(run)), phase=phase, generation=int(spec.get('generation') or 1), list=_list(folder),
                        limits=made) if made is not None else None
    return None


def _list(folder):
    import hashlib
    return hashlib.sha256((Path(folder) / 'SPEC.json').read_bytes()).hexdigest()


def making(run, raised):
    """Where the list a `raised` of again() names lies NOW, counted from RUN: the folder of its phase whose
    SPEC.json has the digest `list`, under whatever name it was set aside since (<phase>-replaced-<n> when the
    data was replaced, <phase>-before-<time> at a redo: the list itself is never written again). A `raised` without
    `list` is followed by its generation among the makings that stand or were replaced; that does not tell a making
    from the one of the same number before a redo, where the count begins again. None when no folder holds it."""
    run, phase = Path(run), str((raised or {}).get('phase') or '')
    for folder in ([run / AT / phase] + sorted((run / AT).glob(phase + '-*'))) if phase else []:
        spec = _read(folder / 'SPEC.json')
        if not isinstance(spec, dict):
            continue
        if raised.get('list'):
            found = _list(folder) == raised['list']
        else:
            found = '-before-' not in folder.name and int(spec.get('generation') or 1) == int(raised.get('generation') or 1)
        if found:
            return str(folder.relative_to(run))
    return None


def again(run, cfg, item, version, locks=None, task=None, wait=None, until=None, log=print):
    """The test that raised an item of the proof, made again on a trial version of the data, for a lane that may
    keep that version only where the cure is shown (lanework/reopen.py). It is the SAME list as the phase that
    raised the item (phase_plan: the same tests, the same limits, the same kit and configuration), read from the
    folders that are given:
      version   a folder laid out as the chosen data is (data/channels.npz, ..., the program beside data/)
      locks     {shot: the out folder of the lock that was made from it}; a shot that is not named keeps its lock
    One CPU task, proof_again_<phase>_<a name of the bytes>, waited for (until: epoch seconds, the latest moment;
    None: as long as the task may take). NOTHING OF THE RUN'S OWN PROOF IS CHANGED: not RUN/proof_at/<phase>/, not
    RUN/proof, not the ledger. The record is a folder of its own, RUN/proof_at/again/<task>/ (SPEC.json, PROOF.md,
    proof.json, answers.json: one answer per item asked), so the trial can be thrown away.
    Returns {"outcome", "reason", "by": [the task], "record": that folder (counted from RUN), "phase", "test",
    "newly_failed"}:
      cured         the item's test is in the new report and is as expected
      still there   it is there and is not as expected
      unverified    it could not be told: no report in time, a report that is not the answer to this list or of
                    other bytes, a list without that test, a test without a verdict, a phase that reads the frames
                    of the farm (a trial has none). Could not be told is never cured.
    The outcome speaks of the item's own test. newly_failed: [{test, why}], the OTHER tests of the same list that
    are not as expected on the trial version and were as expected on the version in use (the phase's own report):
    said in the reason too, and left to the caller, who decides what is kept.
    Where the test was made again and its report was admitted and read, and only there, the answer also says with
    what, for a caller that closes an item only on the same rule with the same limits: "rule" (RULE), "limits"
    (limits() of this task), "raised": {"record", "phase", "generation", "list", "limits"} (raised_at(): the list
    that raised the item; its folder is followed by making() after the phase was made once more) and
    "about": {"version", "locks"} (the folders it read, as given). Made again unchanged, limits == raised.limits.
    One of them that cannot be said is not there. They are not written to answers.json.
    Never raises. A second call with the same folders hands out the same task and reads the same report."""
    out = dict(outcome=UNTOLD, reason='', by=[], record=None, phase=None, test=None, newly_failed=[])
    try:
        import hashlib
        import lib
        run, version = Path(run).resolve(), Path(version).resolve()
        phase = str((item.get('verify_by') or {}).get('phase') or item.get('phase') or '')
        out.update(phase=phase, test=(item.get('verify_by') or {}).get('test') or item.get('question'))
        if item.get('source') != 'proof' or not out['test']:
            return dict(out, reason='not an item a test of the proof raised: no test of the proof shows its cure')
        if phase not in ('data', 'lock'):
            return dict(out, reason='the test was made on the frames of the farm (%s), and a trial version has none: it cannot be made again before the farm'
                                    % (phase or 'no phase is named'))
        pin = trial_pin(version)
        if not pin['map']:
            return dict(out, reason='%s holds no data' % version)
        locks = {str(k): str(Path(v).resolve()) for k, v in sorted((locks or {}).items())}
        tag = hashlib.sha256(json.dumps([phase, pin['map'], locks], sort_keys=True).encode()).hexdigest()[:10]
        name = AGAIN_TASK + '%s_%s' % (phase, tag)
        folder = run / AT / AGAIN / name
        out.update(by=[name], record=str(folder.relative_to(run)))      # (counted from the run folder, as the records of a run name their files)
        old = _read(folder / 'SPEC.json')
        if (run / 'tasks' / (name + '.json')).exists() and isinstance(old, dict) and old.get('mounts') is not None:
            spec, mounts = old, [tuple(m) for m in old['mounts']]       # asked again (another item, a second start): the same task
        else:
            spec, mounts = phase_plan(run, cfg, phase, trial=dict(version=version, locks=locks, pinned=pin))
            folder.mkdir(parents=True, exist_ok=True)
            _write(folder / 'SPEC.json', spec)
        contract = run / 'hand' / 'contracts.json'
        try:
            (task or lib.code_task)(name, [(folder / 'SPEC.json', 'SPEC.json'), (contract, 'contracts.json')], command(), ngpu=0,
                                    minutes=float((cfg or {}).get('proof_min', 60)), ro=['%s:%s' % tuple(m) for m in mounts],
                                    kit=_kit(cfg) if (cfg or {}).get('kit') else None, **({'submit_before': until} if until is not None else {}))
        except lib.StartBusy:
            return dict(out, reason='out of time: the test could not be started before the deadline')
        if until is None:
            (wait or lib.wait)([name])
        else:
            while _read(run / 'q/done' / (name + '.json')) is None and time.time() < float(until):
                time.sleep(2)
        finished = _read(run / 'q/done' / (name + '.json'))
        if finished is None:
            return dict(out, reason='the test (%s) had not ended%s: no report' % (name, ' by the deadline' if until is not None else ''))
        try:
            src = _admitted(run, name, folder / 'SPEC.json', pinned=trial_pin(version))
        except (lib.QuestionChanged, ValueError, OSError, KeyError, TypeError) as exc:
            return dict(out, reason='the test (%s) left no report that answers this list: %s' % (name, repr(exc)[:200]))
        if gather(src, folder) is None:
            return dict(out, reason='the test (%s) left no report (exit %s)' % (name, finished.get('rc')))
        told = _told(cfg, _read(folder / 'proof.json') or {})
        seen = 'the trial version (%s)' % ('its data and program' if phase == 'data' else 'the frames of its locks')
        outcome, reason = again_answer(item, told, seen)
        were_ok = set((_read(run / AT / phase / 'state.json') or {}).get('verified_tests') or [])
        newly = [dict(test=x['test'], why=x.get('why')) for x in told['failed_why'] if x.get('test') in were_ok and x.get('test') != out['test']]
        if newly:
            reason += '; on the trial version %d other test(s) of the same list are not as expected that were as expected on the version in use: %s' % (
                len(newly), '; '.join(x['test'] for x in newly)[:300])
        out.update(outcome=outcome, reason=reason, newly_failed=newly)
        answers = _read(folder / 'answers.json')
        answers = answers if isinstance(answers, dict) else {}
        answers[str(item.get('id'))] = dict(out, summary=told['summary'], version=str(version), locks=locks, pinned=pin, at=time.time())
        _write(folder / 'answers.json', answers)
        log('proof again (%s, %s): %s: %s' % (phase, name, outcome, reason[:200]))
        try:                                               # with what the rule was made this time and when it raised the item: each only where it can be said
            made, was = limits(run, name, _read(folder / 'SPEC.json')), raised_at(run, item, str(item.get('phase') or phase))
            out.update(rule=RULE, about=dict(version=str(version), locks=locks), **{k: v for k, v in (('limits', made), ('raised', was)) if v is not None})
        except Exception as e:
            log('proof again: with what it was made is not said:', repr(e)[:200])
        return out
    except Exception as e:
        log('proof again: not made:', repr(e)[:300])
        return dict(out, outcome=UNTOLD, reason='the test could not be made again: %s' % repr(e)[:300])


def verdict(run, cfg, station=None, log=print, sleep=time.sleep):
    """Before the scene is delivered (config proof_at with "farm"): the farm phase is read, waited for at most
    proof_wait_min minutes; what it found and what it could not check enter the ledger; carry() says whether the
    film is made of the frames it tested; and the delivery record gets the row `proof` in three states, with every
    motion the contract names: verified, failed, could not be told. A verdict that is not there is said as
    pending: not verified. The late report (collect) stays what it was; when it is read later it writes its own row.
    Where the farm phase reads verified and the late report is there, the row `proof` is taken out of the delivery
    record only if the late report ITSELF says nothing against the film (said()). Where it says failed, or a test
    without a verdict, the two readings of one proof disagree: the row stays the late report's, with its sentence,
    and says so (`disagree`: what each of the two says); proof_at/verdict.json then reads `disagree`, never
    `verified`; with config intake what the late report found is then an item of the ledger as well (elsewhere
    late_items() leaves that to the farm phase, which found nothing here). Returns the row, or None when the phase
    was not asked for."""
    import deliver
    try:
        if 'farm' not in phases(cfg):
            return None
        run = Path(run)
        for phase in phases(cfg):                          # an early phase that ended since its last reading
            if phase != 'farm':
                phase_note(run, phase, cfg, station=station, log=log, sleep=sleep)
        note = phase_read(run, 'farm', cfg, wait_s=60 * float((cfg or {}).get('proof_wait_min', 0)), log=log, sleep=sleep)
        if note is None:
            return None
        carried = carry(run, cfg) if note.get('state') == 'done' else {}
        _items(run, 'farm', note, cfg, station, carried)
        late_note = _read(run / 'proof' / 'state.json')
        late_note = late_note if isinstance(late_note, dict) else {}
        late, disagree = late_note.get('state'), None
        lost = sorted(sid for sid, row in carried.items() if not row.get('carried'))
        if note.get('state') != 'done':
            state, what, why = 'not verified', 'the verdict of the proof that was asked for was not there when the film was delivered', '%s%s' % (
                note.get('state'), ', waited %s s' % note['waited_s'] if note.get('waited_s') is not None else '')
        elif note['summary'] == 'failed':
            state, what, why = 'failed', 'the proof that was asked for did not come out as expected', '; '.join(x['test'] for x in note['failed_why'])
        elif note['summary'] == 'not verified':
            state, what = 'not verified', 'the proof that was asked for could not verify %d of its %s tests' % (len(note['not_verified']), note.get('tests'))
            why = '; '.join('%s: %s' % (x['test'], x['why']) for x in note['not_verified'])
        elif lost:
            state, what = 'not verified', 'the proof that was asked for holds for the frames of the farm, and the film is not shown to be made of them'
            why = '; '.join('%s: %s' % (sid, carried[sid].get('why')) for sid in lost)
        else:
            state = 'verified'
            what = None if late == 'done' else 'the report of the proof that was asked for is not there'
            why = None if late == 'done' else '%s; its verdict, read before the film was delivered: verified (%s tests, on the frames the film is made of)' % (
                late or 'late', note.get('tests'))
            # the late report is there: what it says against the film by its own reading (the sentence collect() wrote into the delivery
            # record) is not taken back by this phase. The two read one proof and differ: neither is taken for the other
            late_what, late_why = said(dict(late_note, state=late_note.get('summary'))) if late == 'done' else (None, None)
            if late_what:
                late_state = 'not verified' if late_note.get('summary') == 'not verified' or late_note.get('ok') else 'failed'
                disagree = dict(farm=dict(state='verified', tests=note.get('tests'), verified=note.get('verified')),
                                late=dict(state=late_state, tests=late_note.get('tests'), what=late_what, why=late_why))
                state, what, why = 'disagree', late_what, late_why
                # with `intake` the late report's own lack is in the ledger too: its failed tests and those it could not verify, each an item
                # `left`, as on the late report's own road (late_items(), which passes where `farm` is among the phases, because there the
                # farm phase states what it finds; here it found nothing). No test that passed there is handed on, so this call closes
                # nothing. Written BEFORE the record below says `disagree`: an error here ends in the lack "could not be read"
                import intake
                if intake.on(cfg):
                    s3 = summarise(cfg, _read(run / 'proof' / 'proof.json'))
                    _items(run, 'late', dict(state='done', not_verified=s3['not_verified'], motions=s3['motions'], failed_why=s3['failed'] + [
                        dict(test=t, kind=None, why='not as expected') for t in late_note.get('failed') or [] if t not in {x['test'] for x in s3['failed']}]),
                           cfg, station)
        motions = [dict(m, carried=bool((carried.get(m['shot']) or {}).get('carried'))) for m in note.get('motions') or []]
        row = dict(state=state, phase='farm', tests=note.get('tests'), verified=note.get('verified'),
                   failed=[x['test'] for x in note.get('failed_why') or []], not_verified=note.get('not_verified') or [], motions=motions,
                   carried={sid: dict(carried=r['carried'], why=r.get('why')) for sid, r in carried.items()}, report=late or 'late',
                   **({'disagree': disagree} if disagree else {}))
        _write(run / AT / 'verdict.json', dict(row, what=what, why=why, at=time.time()))
        if disagree:                                       # the row as the late report's own reading writes it (_note), and that the farm phase reads otherwise
            deliver.lack('proof', what, why, where=run / 'film', disagree=disagree,
                         **({'state': late_note['summary'], 'motions': late_note.get('motions')} if late_note.get('summary') else {}))
        elif what:
            deliver.lack('proof', what, why, where=run / 'film', **row)
        else:
            deliver.have('proof', where=run / 'film')
        log('proof verdict before delivery: %s%s' % (state, '; ' + why[:300] if why else ''))
        return dict(row, what=what, why=why)
    except deliver.RecordError:
        raise
    except Exception as e:
        import lib
        if isinstance(e, lib.QuestionChanged):
            raise
        log('proof verdict before delivery: not read:', repr(e)[:300])
        deliver.lack('proof', 'the verdict of the proof that was asked for could not be read', repr(e), where=Path(run) / 'film', state='not verified')
        return None


# ---------------------------------------------------------------- the operator's command
def stage_work(work, spec, mounts, contract, link=False):
    """The work folder of a proof task: the list, the contract, and with link=True the read-only folders as links
    (a run without the sandbox)."""
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    (work / 'out').mkdir(exist_ok=True)
    _write(work / 'SPEC.json', spec)
    if Path(contract).is_file():
        shutil.copyfile(contract, work / 'contracts.json')
    for folder, name in mounts if link else []:
        if not (work / name).exists():
            os.symlink(folder, work / name)


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(prog='proofrun.py', description='The proof run of a finished or locked run whose motion comes from data.')
    ap.add_argument('run')
    ap.add_argument('--out', help='where the report goes (default RUN/proof)')
    ap.add_argument('--shot', action='append', help='only this shot (may be given several times)')
    ap.add_argument('--no-program', action='store_true', help='leave out the runs and the tests of the program')
    ap.add_argument('--no-picture', action='store_true', help='leave out the picture against the data')
    ap.add_argument('--no-telemetry', action='store_true', help='leave out the telemetry film')
    ap.add_argument('--burst', type=int, default=48, help='frames rendered for the picture check of a shot without consecutive frames; 0: none')
    ap.add_argument('--minutes', type=float, default=60.0)
    ap.add_argument('--no-box', action='store_true', help='run outside the sandbox (tests; the program of the run is then trusted)')
    ap.add_argument('--collect', action='store_true', help='copy the report of the task the scene started itself')
    ap.add_argument('--other-release', action='store_true', help='prove the run with this install although it is not the release the run was made with; the report says so')
    o = ap.parse_args(argv)
    run = Path(o.run).resolve()
    if not (run / 'hand' / 'contracts.json').is_file():
        print('%s is not a run: it has no hand/contracts.json' % run)
        return 2
    other = None
    if (run / 'release.sha256').is_file():                 # a run is proven by the release it was made with, or the report says that it was not
        import release
        try:
            release.verify(run)
        except release.Mismatch as exc:
            if not o.other_release:
                print(exc)
                print('this install is not the release the run was made with: use that install, or say --other-release and the report will say so')
                return 2
            other = 'This proof was made by another release of the harness than the one the run was made with (%s).' % str(exc)[-160:]
    if o.collect:
        note = _collect_task(run)
        late_items(run, _read(run / 'config.json') or {}, note)       # config intake: what it says is in the ledger (left, when the scene has ended)
        return 0 if note['state'] == 'done' else 1
    try:                                                    # a run with one model tool (its stamp): the sandbox below shows that tool alone
        import siteconf
        tools = ['--tools=' + m for m in (siteconf.made(run).get('models'),) if m in siteconf.TOOLS]
    except (ValueError, OSError) as exc:
        print(exc)
        return 2
    out = Path(o.out).resolve() if o.out else run / 'proof'
    cfg = _read(run / 'config.json') or {}
    try:                                                    # a proof made by hand reads the run's config as it is now: a value a key of the proof does not take is said, and no list is made
        for key, values, words in TAKES:
            if key.startswith('proof_'):
                takes(cfg, key, values, words)
    except ValueError as exc:
        print(exc)
        return 2
    spec, mounts = plan(run, cfg, only=o.shot, parts=dict(program_tests=not o.no_program, picture=not o.no_picture, telemetry=not o.no_telemetry),
                        burst=o.burst)
    if three(cfg):
        spec['summary'] = 'three'
    if cfg.get('medium'):
        mounts.append((str(run / 'medium'), 'medium'))
    if other:
        spec['release_note'] = other
    if not spec.get('data'):
        print('proof run: no data folder was found in %s (no lock has out/data/channels.npz): the report will say so' % run)
    out.mkdir(parents=True, exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix='.proof-', dir=out))
    work = scratch / 'work'
    stage_work(work, spec, mounts, run / 'hand' / 'contracts.json', link=o.no_box)
    t0, rc = time.time(), None
    try:
        if o.no_box:
            with open(work / 'out' / 'proof.log', 'w') as lf:
                rc = subprocess.run([sys.executable, str(_kit(cfg) / 'proofs.py'), 'all', 'SPEC.json', 'out'], cwd=str(work), timeout=o.minutes * 60,
                                    stdout=lf, stderr=subprocess.STDOUT).returncode
        elif tools:                                         # a run with one model tool: the lines of the `else` below, and the tool as the
            for d in ('home', 'cache'):                     # first argument of the sandbox (tests/more/port_pm3_lines.py holds the two alike)
                (scratch / 'box' / d).mkdir(parents=True, exist_ok=True)
            env = dict(os.environ, BOX_RO=' '.join('%s:%s' % m for m in mounts), CUDA_VISIBLE_DEVICES='-1')
            if cfg.get('kit'):
                env['BOX_KIT'] = str(cfg['kit'])
            rc = subprocess.run([str(c2vtree.find('box.sh'))] + tools + [str(work), str(scratch / 'box' / 'home'), str(scratch / 'box' / 'cache'), 'bash', '-c', command()],
                                env=env, timeout=o.minutes * 60).returncode
        else:
            for d in ('home', 'cache'):
                (scratch / 'box' / d).mkdir(parents=True, exist_ok=True)
            env = dict(os.environ, BOX_RO=' '.join('%s:%s' % m for m in mounts), CUDA_VISIBLE_DEVICES='-1')
            if cfg.get('kit'):
                env['BOX_KIT'] = str(cfg['kit'])
            rc = subprocess.run([str(c2vtree.find('box.sh')), str(work), str(scratch / 'box' / 'home'), str(scratch / 'box' / 'cache'), 'bash', '-c', command()],
                                env=env, timeout=o.minutes * 60).returncode
    except subprocess.TimeoutExpired:
        rc = 'none: stopped after %g minutes' % o.minutes
    done = gather(work / 'out', out)
    if done is None:
        print('proof run: no report (exit %s); see %s' % (rc, work / 'out' / 'proof.log'))
        return 1
    shutil.rmtree(scratch, ignore_errors=True)
    _write(out / 'state.json', dict(task='operator', state='done', report=str(out / 'PROOF.md'), ok=done.get('ok'), tests=done.get('tests'),
                                    failed=done.get('failed'), open=done.get('open') or [], seconds=round(time.time() - t0, 1), bytes=done.get('bytes'),
                                    **({'summary': done['state'], 'not_verified': done.get('not_verified') or [], 'motions': done.get('motions') or []}
                                       if done.get('state') else {})))
    if out == run / 'proof' and on(cfg):
        import deliver
        deliver.told('proof', *said(done), where=run / 'film', **({'state': done['state'], 'motions': done.get('motions')} if done.get('state') else {}))
    print('proof run: %s tests, not as expected: %s; no verdict where one was due: %s; %s' % (
        done.get('tests'), '; '.join(done.get('failed') or []) or 'none', '; '.join(done.get('open') or []) or 'none', out / 'PROOF.md'))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
