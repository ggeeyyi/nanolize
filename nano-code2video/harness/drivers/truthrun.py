#!/usr/bin/env python3
# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The render against the data: where the things of a run's shots are in the render itself, against where the data
puts them, and whether the delivered pictures are pictures of that render (docs/PROOF.md, "The render against the
data"). An optional step beside the proof run, for a node with cards.

    python3 drivers/truthrun.py RUN [--out DIR] [--shot S1 ...] [--gpus N] [--frames A:B] [--phases geo,sharp,solo,ref]
                        [--samples 32] [--ref 16] [--teeth 16] [--most 0] [--jobs N] [--keep] [--reuse] [--minutes M]
    tools/job.sh -p GPU_PARTITION --gres=gpu:8 tools/truthrun_job.sh RUN [...]     the same as a job (it needs cards)
    python3 drivers/truthrun.py --blend FILE --data DIR --contract FILE --length N --out DIR [--shot S1]
                        [--pictures 'DIR/%04d.png' [--offset K]]      one shot that is in no run (a bench, a trial):
                                                                      DIR/<SHOT>/truth.json, as above

RUN is a finished run (farm frames) or a run whose shots are locked. The run is only read. For every shot the
contract marks as led by the data (every shot when it marks none), kit/truthpass.py makes cheap passes of exactly
the scene state the farm rendered (the saved shot file the farm's plan names, by its SHA-256, opened as the farm's
worker opens it) and of the same file with the data alone, one Blender per card, the frames split among them; then
kit/truth.py reads them (numpy, no tracker, no lens model). What is left, in RUN/truth/<SHOT>/ (or --out):

  truth.json     the record the proof reads (kit/truth.py record()): a row per thing the contract names, per other
                 body the data moves and for a led camera: faithful to N px over M frames / deviates by N px / too
                 occluded to tell, and what the delivered pictures show of it (its place, the size and the moment
                 of its motion, each with its band); the self-test; the SHA-256 of the shot file and of the data;
                 of the delivered pictures one digest for the shot and one a frame (`pictures_sha256`,
                 `pictures_each`); and, where the record asks a row from outside for pictures that do not tell,
                 which frames those are (`binding.frames`)
  TRUTH.md       the same for a reader, with every number
  verdict.json, pictures.npz, passes.log     every number behind it; what the passes printed
What is read there, when another program left it (this driver makes none):
  binding.json   a row from outside that binds the delivered pictures to the render of this file at their own frames
                 (bound(); docs/PROOF.md, "A picture that does not tell"). Without it a shot whose pictures do not
                 tell where along its path a thing is has no verdict.
The passes themselves (a few hundred MB a shot) are in <SHOT>/passes/ while it runs and are taken away at the
end; --keep leaves them. Five files a shot stay.

Nothing here changes a frame, a film or a verdict of the run: the delivered frames are read, never written, and
the proof takes the record up only when the run's config asks for it:

Config (the run's config.json), read by drivers/proofrun.py:
    proof_truth  "" (default): the proof is the one it was; RUN/truth is not looked at.
                 "report": each led shot gets a row "The render against the data" that says what the passes found
                 and judges nothing, and the picture's row gets a column with it.
                 "judge": that row has a verdict (as expected only when earned: every thing read is faithful, no
                 named thing the data moves is left untold, the whole shot was read, the self-test showed its
                 teeth), a thing the contract names that the picture's row could not judge is settled by it when
                 it is faithful in the render AND shown there in the delivered pictures (kit/truth.py compose()),
                 and a shot whose passes are missing or of other bytes is owed a verdict.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # the install root: c2vtree.py and the folders it answers for
import c2vtree  # noqa: E402,F401  (the modules in the group folders of the install are found from here on)
import siteconf
from fileio import read_json_none as _read

HERE = Path(__file__).resolve().parent.parent
PHASES = 'geo,sharp,solo,ref'                              # the passes the verdict reads; `exposed` and `box` add tables for a reader and cost about as much again
KEEP = ('truth.json', 'TRUTH.md', 'verdict.json', 'pictures.npz', 'passes.log')


def mode(cfg):
    """What the run's config asks of this step: '' (nothing), 'report' or 'judge'."""
    return str((cfg or {}).get('proof_truth', '') or '')


def _kit(cfg=None):
    return Path((cfg or {}).get('kit') or HERE / 'kit')


def _module(name, cfg=None):
    """A program of the kit as a module (numpy only at import): ONE object for one file, however often it is asked
    for. The processes that read the pictures are handed its functions by the module's name; a second load under
    that name leaves the functions of the first nobody's, and the reading then stops before its first picture."""
    import importlib.util
    path = _kit(cfg) / (name + '.py')
    mod = sys.modules.get('c2v_kit_' + name)
    if mod is not None and os.path.realpath(getattr(mod, '__file__', None) or '') == os.path.realpath(path):
        return mod
    spec = importlib.util.spec_from_file_location('c2v_kit_' + name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod                           # by its name: the processes that read the pictures are handed its functions
    try:
        spec.loader.exec_module(mod)
    except BaseException:
        sys.modules.pop(spec.name, None)                   # a load that did not finish is not kept as the module
        raise
    return mod


def cards(n=None):
    """The cards of this node, as the names CUDA_VISIBLE_DEVICES takes: the ones the job was given, else the ones
    nvidia-smi lists. n: at most so many."""
    v = os.environ.get('CUDA_VISIBLE_DEVICES')
    if v and v.strip() != '-1':
        ids = [x.strip() for x in v.split(',') if x.strip()]
    else:
        try:
            r = subprocess.run(['nvidia-smi', '--query-gpu=index', '--format=csv,noheader'], capture_output=True, text=True, timeout=60)
            ids = [x.strip() for x in r.stdout.split() if x.strip().isdigit()] if r.returncode == 0 else []
        except (OSError, subprocess.TimeoutExpired):
            ids = []
    return ids[:n] if n else ids


def chunks(a, b, n):
    """The frames a..b in n runs that follow each other (fewer when there are fewer frames)."""
    n = max(1, min(int(n), b - a + 1))
    cuts = [a + round(i * (b - a + 1) / n) for i in range(n + 1)]
    return [(cuts[i], cuts[i + 1] - 1) for i in range(n) if cuts[i + 1] - 1 >= cuts[i]]


def passes(run, loc, work, ids, kit, blender, phases=PHASES, samples=32, ref=16, teeth=16, frames=None, threads=None, seconds=None, log=print, beyond=None, tell=None):
    """kit/truthpass.py over one shot, one Blender per card. loc: what kit/proofs.py locate() gave for the shot.
    Writes WORK/chunk_*.npz, fields_*.npz and the logs. Returns (how many chunks, how many failed, seconds).
    threads: of each Blender; the tree's own count where none is named (kit/truth.py PASS_THREADS), never the job's or the
    machine's: which of two writers of one value a load plays goes with it. The passes keep the count they were made with,
    and the record gives no verdict on passes made with another."""
    if threads is None:
        threads = _module('truth', dict(kit=str(kit))).PASS_THREADS
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    n = int(loc['frames'])
    a, b = frames or (1, n)
    parts = chunks(a, b, len(ids))
    sha = (loc.get('farm_source') or {}).get('blend_sha256')
    procs, t0 = [], time.time()
    for card, (lo, hi) in zip(ids, parts):
        tag = '%04d_%04d' % (lo, hi)
        cmd = [str(blender), '-b', '--factory-startup', '-t', str(threads), '-P', str(Path(kit) / 'truthpass.py'), '--',
               '--blend', str(loc['blend']), '--kit', str(kit), '--data', str(Path(loc['data'])), '--contract', str(loc['contract']), '--shot', str(loc['shot']),
               '--frames', '%d:%d' % (lo, hi), '--frames-before', str(int(loc.get('frames_before') or 0)), '--mid', str(list(range(1, n + 1))[n // 2]),
               '--out', str(work / ('chunk_%s.npz' % tag)), '--fields', str(work / ('fields_%s.npz' % tag)), '--state', 'film,data',
               '--samples', str(int(samples)), '--phases', phases]
        if sha:
            cmd += ['--sha256', sha]                       # the bytes the farm rendered, or the pass refuses the file
        if int(ref) > 0:
            cmd += ['--ref', str(int(ref))]
            if run and (Path(run) / 'medium').is_dir():
                cmd += ['--medium', str(Path(run) / 'medium')]
        if int(teeth) > 0:
            cmd += ['--teeth', str(max(1, int(teeth) // len(parts)))]
        if beyond is not None:                             # the lag the proof allows: the data's path that far about each frame, and a self-test read later than that
            cmd += ['--lag', str(float(beyond))]
        if tell is not None:                               # how far the plain picture of the state late must move a thing to tell its place along its path
            cmd += ['--tell-px', str(float(tell))]
        lf = open(work / ('pass_%s.log' % tag), 'w')
        procs.append((tag, subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT, env=dict(os.environ, CUDA_VISIBLE_DEVICES=str(card))), lf))
    bad = 0
    for tag, p, lf in procs:
        try:
            rc = p.wait(timeout=None if seconds is None else max(1.0, t0 + seconds - time.time()))
        except subprocess.TimeoutExpired:
            p.kill()
            rc = 'none: stopped at the limit'
        lf.close()
        log('truth run: %s frames %s: exit %s' % (loc['shot'], tag.replace('_', ' to '), rc))
        bad += rc != 0
    return len(procs), bad, time.time() - t0


def reach(run, rec):
    """Where the cure of a failed row lies, as far as the run's own files say. A row of a thing that is not where
    the data puts it carries what the file moves it by beside the contract (`beside`: datablocks with curves that
    no bound channel owns). Where the set's own programs (RUN/set/*.py) name such a datablock, the set made that
    motion: the row's `reach` becomes "set" (with `reach_why`), and the record's when every failed row is the
    set's. Otherwise "shot" stays: the shot's file is where the thing is bound. Nothing is read but text."""
    texts = []
    for p in sorted((Path(run) / 'set').glob('*.py'))[:400] if run else []:
        try:
            texts.append((p.name, p.read_text(errors='replace')))
        except OSError:
            pass
    failed = [r for r in rec.get('rows') or [] if r.get('led') and r.get('ok') is False]
    for r in failed:
        ids = [str(b.get('id')) for b in r.get('beside') or [] if b.get('id')]
        hit = sorted({'%s in set/%s' % (i, name) for i in ids for name, text in texts if "'%s'" % i in text or '"%s"' % i in text})
        if hit:
            r.update(reach='set', reach_why='the set\'s own program names what moves it beside the contract: ' + ', '.join(hit[:4]))
    if failed and all(r.get('reach') == 'set' for r in failed) and rec.get('reach') != 'file':      # (a file that is not determined is the file's, whatever else failed)
        rec['reach'] = 'set'
    return rec


def bound(dest, file_sha, pictures_sha):
    """The row from outside that binds the delivered pictures of a shot to the render of THIS file at their own
    frames: DEST/binding.json, left by whoever makes that witness (the same frames rendered again from the locked
    file and held against the delivered ones; this driver makes none, and the row of the file against the data is
    never it). Its form:
        {"what": what the witness is, "ok": true (passed) | false (failed) | null (no verdict),
         "frames": [the frames it holds], "why": its words,
         "file_sha256": the shot file it read, "pictures_sha256": the delivered pictures it read (kit/truth.py
         digest(), digest_pictures())}
    Returns None where there is no such file; else the row as kit/truth.py record() takes it. A row that cannot be
    read, that does not say what it is or which frames it holds, or that was made of another shot file or of other
    delivered pictures than this shot's is present and has no verdict: never a pass by it."""
    p = Path(dest) / 'binding.json'
    if not p.is_file():
        return None
    row = _read(p)
    none = lambda why: dict(what=str(row.get('what') or 'binding.json') if isinstance(row, dict) else 'binding.json', ok=None, frames=[], why=why)
    if not isinstance(row, dict) or not row.get('what'):
        return none('the row cannot be read, or does not say what it is')
    if not file_sha or not pictures_sha or row.get('file_sha256') != file_sha or row.get('pictures_sha256') != pictures_sha:
        return none('the row was made of another shot file or of other delivered pictures than this shot\'s')
    frames = row.get('frames')
    if not isinstance(frames, list) or not all(isinstance(f, int) and not isinstance(f, bool) for f in frames):
        return none('the row does not say which frames it holds')
    return dict(what=str(row['what']), ok=row['ok'] if isinstance(row.get('ok'), bool) else None, frames=frames, why=str(row.get('why') or '')[:300])


def frame_digests(truth, pictures):
    """One read of the delivered pictures {frame: file}: {frame: the SHA-256 of its file} (kit/truth.py digest();
    None for a file that cannot be read), or None where there are none."""
    return {int(f): truth.digest(pictures[f]) for f in sorted(pictures)} if pictures else None


def shot_digest(each):
    """The shot's one digest made of the frames' own (frame_digests()), by the recipe of kit/truth.py
    digest_pictures(): one line "frame:SHA-256" a frame, ascending. The same number as that function gives for the
    same files, without a second read of them. None where there are none."""
    if not each:
        return None
    h = hashlib.sha256()
    for f in sorted(each, key=int):                        # by the frame's number, also where the frames are a record's (text) keys
        h.update(('%d:%s\n' % (int(f), each[f])).encode())
    return h.hexdigest()


def asking(rows):
    """The rows of a record that ask a row from outside: a thing the contract names that is faithful in the render
    and whose only lack is pictures that do not tell where along its path it is. The record says how many pictures
    that is and not which rows, so its rule is said again here: the three lines below are those of kit/truth.py
    record() (:2595 named, :2600 unshown, :2611 only; the whole rule is :2595-2612) and are kept as those are
    (tests/more/proof_truth.py holds the two together, on the lines and on every cell of the trial)."""
    named = [r for r in rows if not r.get('allowed') and (r.get('owes') or (r['led'] and (r['what'].startswith('target') or r['what'] == 'camera')))]
    unshown = [r for r in named if r['ok'] is True and r['shown_ok'] is not True]      # faithful in the render, and the delivered pictures do not say so of it
    only = [r for r in unshown if (r.get('shown_tell') or {}).get('only')]
    return only


def asked(rec, res):
    """The frames whose delivered picture the record asks a row from outside for, from the reading's own rows (the
    frames in which a picture does not tell, of the rows asking()); held to the record's own count
    (`binding.pictures`, kit/truth.py record() :2612, :2718). Returns (frames, None), (None, None) where nothing
    asks, and (None, why) where this reading and the record disagree: then no list is given, and it is said."""
    bind, only = rec.get('binding'), asking(rec.get('rows') or [])
    b_rows = {r['body']: r for r in (res.get('link_b') or {}).get('bodies') or []}
    untold = sorted({int(f) for r in only for f in ((b_rows.get(r['body']) or {}).get('tell') or {}).get('frames') or []})
    if not bind and not only:
        return None, None
    if not bind or not only or bind.get('pictures') != len(untold):
        return None, ('the frames are not listed: by the rows of this reading %d picture(s) of %d row(s) do not tell and ask for the row from outside, '
                      'the record counts %s' % (len(untold), len(only), bind.get('pictures') if bind else 'none that asks'))
    return untold, None


def shot(run, sid, out, ids, cfg=None, o=None, log=print, loc=None):
    """The passes and the record of one shot. Returns the record (kit/truth.py record(), with what it was made of).
    loc: where the shot's files are, when it is in no run (the form of kit/proofs.py locate())."""
    truth = _module('truth', cfg)
    loc = loc or _module('proofs', cfg).locate(run, sid)
    title = 'The render against the data: %s' % sid
    none = lambda why: dict(kind='truth', title=title, shot=sid, ok=None, open=True, judges=True, rows=[], says=why)
    if not loc.get('blend') or not loc.get('data'):
        return none('No saved shot file or no data folder was found for this shot%s.' % ('; ' + loc['note'] if loc.get('note') else ''))
    dest = Path(out) / str(sid)
    work = dest / 'passes'
    if o.reuse and list(work.glob('chunk_*.npz')):         # the passes an earlier call left with --keep: read again, not made again
        made, bad, secs = len(list(work.glob('chunk_*.npz'))), 0, 0.0
    else:
        if work.exists():
            shutil.rmtree(work)
        dest.mkdir(parents=True, exist_ok=True)
        frames = tuple(int(x) for x in o.frames.split(':')) if o.frames else None
        blender = Path(siteconf.site().blender) / 'blender'
        made, bad, secs = passes(run, loc, work, ids, _kit(cfg), blender, phases=o.phases, samples=o.samples, ref=o.ref, teeth=o.teeth, beyond=truth.LATE, tell=truth.B_TOL, frames=frames,
                                 seconds=o.minutes * 60 if o.minutes else None, log=log)
    with open(dest / 'passes.log', 'w') as fp:             # one file: what every Blender printed about the passes
        for p in sorted(work.glob('pass_*.log')):
            fp.write('==== %s\n' % p.name)
            fp.writelines(line for line in p.read_text(errors='replace').splitlines(True) if 'TRUTHPASS' in line or 'Error' in line or 'Traceback' in line)
    if bad:
        return none('%d of the %d runs of the passes did not finish (RUN/truth/%s/passes.log): no record.' % (bad, made, sid))
    pics = loc['pictures'] if loc.get('kind') == 'farm' else None      # the delivered frames; a burst or a reel of a lock is not what was delivered
    G = truth.load(work)
    res = truth.run(work, pics, siteconf.site().ffmpeg, truth.TOL, '%s %s' % (Path(run).name if run else 'a shot', sid), dest, G=G, jobs=o.jobs, most=o.most)
    each = frame_digests(truth, pics)                      # ONE read of the delivered files, after the reading: the shot's digest and the frames' own are of the same bytes
    file_sha, pictures_sha = truth.digest(loc['blend']), shot_digest(each)
    rec = reach(run, truth.record(res, G['meta'], sid, judge=True, shot_frames=int(loc['frames']), binding=bound(dest, file_sha, pictures_sha)))
    if rec.get('binding'):                                 # which frames the record asks the row from outside for (it counts them: `pictures`)
        frames, why = asked(rec, res)
        rec['binding'] = dict(rec['binding'], frames=frames, **(dict(frames_why=why) if why else {}))
    elif asked(rec, res)[1]:                               # the record asks for nothing and the rows of this reading do: said, never silent
        rec['binding_why'] = asked(rec, res)[1]
    rec.update(file_sha256=file_sha, data_sha256=truth.digest(Path(loc['data']) / 'channels.npz'), made=time.time(),
               pictures_sha256=pictures_sha, pictures_frames=sorted(pics) if pics else None,
               pictures_each={str(f): each[f] for f in sorted(each)} if each else None,
               passes=dict(phases=o.phases, samples=o.samples, ref=o.ref, teeth=o.teeth, cards=len(ids), runs=made, seconds=round(secs, 1),
                           card_seconds=round(float(res.get('seconds') or 0.0), 1), pictures=None if pics is None else len(pics)))
    tmp = dest / ('truth.json.tmp%d' % os.getpid())
    tmp.write_text(json.dumps({k: v for k, v in rec.items() if k != 'table'}, indent=1) + '\n')
    os.replace(tmp, dest / 'truth.json')
    if not o.keep:
        shutil.rmtree(work, ignore_errors=True)
    return rec


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(prog='truthrun.py', description='The render against the data: the passes of a run\'s led shots and their record for the proof.')
    ap.add_argument('run', nargs='?')
    ap.add_argument('--blend', help='one shot that is in no run: its saved file (with --data, --contract, --length, --out)')
    ap.add_argument('--data', help='its data folder')
    ap.add_argument('--contract', help='its contract')
    ap.add_argument('--length', type=int, help='its frames')
    ap.add_argument('--pictures', help='its delivered pictures: a pattern with %%d for the number')
    ap.add_argument('--offset', type=int, default=0, help='picture number = frame + offset')
    ap.add_argument('--out', help='where the records go (default RUN/truth)')
    ap.add_argument('--shot', action='append', help='only this shot (may be given several times)')
    ap.add_argument('--gpus', type=int, help='cards used at most (default: all the job has)')
    ap.add_argument('--frames', help='A:B, only these frames (a trial: a record of part of a shot gives no pass)')
    ap.add_argument('--phases', default=PHASES, help='the passes of the file\'s state (default %s; also: exposed, box)' % PHASES)
    ap.add_argument('--samples', type=int, default=32, help='samples of the coverage pass')
    ap.add_argument('--ref', type=int, default=16, help='samples of the plain picture the delivered frames are held against (0: they are not)')
    ap.add_argument('--teeth', type=int, default=16, help='frames of the self-test (0: none, and then no pass)')
    ap.add_argument('--most', type=int, default=0, help='delivered pictures read at most, evenly spread (default 0: every one)')
    ap.add_argument('--jobs', type=int, default=max(1, (os.cpu_count() or 2) // 2), help='processes that read the delivered pictures')
    ap.add_argument('--minutes', type=float, default=0.0, help='the passes of a shot are stopped after so many minutes (default: no limit)')
    ap.add_argument('--keep', action='store_true', help='leave the passes themselves (RUN/truth/SHOT/passes)')
    ap.add_argument('--reuse', action='store_true', help='read the passes an earlier call left with --keep instead of making them')
    o = ap.parse_args(argv)
    ids = cards(o.gpus)
    if not ids:
        print('truth run: this node has no card (nvidia-smi lists none): the passes are renders. Use tools/truthrun_job.sh with --gres=gpu:N.')
        return 2
    if o.blend:                                            # one shot that is in no run
        if not (o.data and o.contract and o.length and o.out):
            print('truth run: --blend needs --data, --contract, --length and --out')
            return 2
        sid = (o.shot or ['S1'])[0]
        pics = {f: o.pictures % (f + o.offset) for f in range(1, o.length + 1) if os.path.isfile(o.pictures % (f + o.offset))} if o.pictures else {}
        loc = dict(shot=sid, blend=str(Path(o.blend).resolve()), data=str(Path(o.data).resolve()), contract=str(Path(o.contract).resolve()), frames=o.length,
                   frames_before=0, pictures=pics, kind='farm' if pics else None, note=None)
        rec = shot(None, sid, Path(o.out).resolve(), ids, {}, o, loc=loc)
        print('truth run: %s: %s. %s' % (sid, {True: 'as expected', False: 'not as expected', None: 'no verdict'}[rec.get('ok')], (rec.get('says') or '')[:1200]))
        return 0 if rec.get('rows') else 1
    if not o.run:
        ap.error('RUN, or --blend with --data, --contract, --length and --out')
    run = Path(o.run).resolve()
    con = _read(run / 'hand' / 'contracts.json')
    if not isinstance(con, dict):
        print('%s is not a run: it has no hand/contracts.json' % run)
        return 2
    cfg = _read(run / 'config.json') or {}
    out = Path(o.out).resolve() if o.out else run / 'truth'
    out.mkdir(parents=True, exist_ok=True)
    marked = any(isinstance(s, dict) and s.get('data') for s in con.get('shots') or [])      # no mark anywhere: every shot is led
    t0, worst = time.time(), 0
    for s in con.get('shots') or []:
        sid = str(s.get('id'))
        if o.shot and sid.upper() not in [x.upper() for x in o.shot]:
            continue
        if marked and not s.get('data'):
            print('truth run: %s is not marked as led by the data: no passes' % sid)
            continue
        try:
            rec = shot(run, sid, out, ids, cfg, o)
        except Exception as e:                             # one shot that cannot be read does not take the others with it
            import traceback
            traceback.print_exc()
            rec = dict(kind='truth', title='The render against the data: %s' % sid, shot=sid, ok=False, error=repr(e)[:500], rows=[])
        word = 'did not run' if rec.get('error') else {True: 'as expected', False: 'not as expected', None: 'no verdict'}[rec.get('ok')]
        print('truth run: %s: %s. %s' % (sid, word, (rec.get('error') or rec.get('says') or '')[:1200]))
        worst = max(worst, 1 if rec.get('error') or not rec.get('rows') else 0)
    print('truth run: %s, %d card(s), %.0f s; the records are in %s (config proof_truth is %r: %s)' % (
        run.name, len(ids), time.time() - t0, out, mode(cfg),
        'the proof does not read them' if not mode(cfg) else 'the next proof run reads them'))
    return worst


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
