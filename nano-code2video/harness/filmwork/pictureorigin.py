#!/usr/bin/env python3
# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Are the delivered pictures of a shot what the renderer makes of the shot's locked file at their own frames?

    python3 filmwork/pictureorigin.py RUN --level records [--frames S1:28-30 ...] [--truth DIR] [--out OUT]
    python3 filmwork/pictureorigin.py RUN --level render  [--frames S1:28-30 ...] [--truth DIR] [--out OUT]

Config `picture_origin` (absent: off, nothing runs and no byte is written): "records" or "render".

LEVEL "render" IS NOT OFFERED AT THIS HEAD. It reads the records as level "records" does, renders NOTHING again,
hands out no task, and its row has no verdict (ok null) with the sentence NOT_OFFERED. Why: a frame that the
render's time limit ended comes back at another sample count each time, and the rule below then reads a RIGHT film
false (found by a verifier's runs: the same file on the same card, two of five readings true); the level is
offered again when such a frame is told by the time column of the worker's log and rendered again with the limit
off. The lines of the repeat stay in this file (plan(again=True), read(), kit/qc/again.py) and no program of the
tree calls them: begin(), collect() and the command line call plan() without `again`. The text below describes the
level as it is built, for the reader of those lines.

A state that lies in a file is not taken. collect() reads the rows from the run's own records when it is called and
does not read RUN/pictureorigin/plan.json back (begin() still writes it, as the record of what was read then): a
row laid there by hand with state "passed" was taken as it lay. read() says "passed" only of a row it judged
itself from frames that came back; a row that comes to it with that state has no verdict.

A value of the key that is none of its words: begin() and collect() raise as before (the scheduler goes on), and
collect() first writes the delivery's line for it, so that a reader of the run finds it said.

The row's `what` says what was done (what()): at level "render" as this head offers it, that the records were read
as at level "records" and no frame was rendered again; the sentence of the repeat only where a plan has a spec.

What it is for. The film is the listed pictures (filmwork/masterframes.py); each listed picture is the file its
receipt names; the proof says that the file's state is the data's. Nothing says that the PICTURE is the render of that
file at that frame: a picture rendered at another time of the shot, with a receipt that names the right frame,
passes all three where the picture does not tell where along its path a thing is. This is the link between them:
film <- list <- receipt <- [the render of the locked file at frame N] <- file <- data.

What it does. For the frames it is HANDED (never every frame by itself: see handed()) it reads, per shot,
  records  the receipt beside each delivered picture, the farm worker's journal (farm/records/*.jsonl), the plan and
           the shot's file as it lies: a record that names another file or another frame FAILS the row. Records
           that agree are not a witness of the render: at this level the row can only fail or be absent.
  render   the same, and then the frames rendered again from the plan's file by the base's own program for that
           (kit/qc/again.py: the farm worker's lines; one card task), each held against the delivered picture by
           the base's own rule for "the same picture" (checks/qcact.py same_picture(), SAME_TILE). No number of this
           module is in the comparison.
and says one of three states for a shot, naming the frames it holds:
  passed   every frame it holds came back as the delivered picture within the base's bound
  failed   a frame came back as another picture, or a record names another file or frame
  absent   with the reason: the key is off (nothing is written at all), no frame was handed, a frame has no receipt,
           the delivered pictures carry the film look, graphics lanes, a continued scene, the bound of frames
           reached, no card rendered the frames. Absent is never a pass.
A frame that was not handed is not claimed, and a frame that did not come back is not held.

The row. One file a shot, RUN/truth/<SHOT>/binding.json (with --out OUT: OUT/<SHOT>/binding.json), in the form a
reader of an outside row takes: {"what", "ok" (true passed, false failed, null no verdict), "frames" (the shot's own
frame numbers this row HOLDS), "why", "file_sha256" (the shot's file), "pictures_sha256" (one digest over ALL
delivered pictures of the shot, digest_pictures())}. "Delivered" is RUN/farm/out. With `film_look` that is the look
pass's picture, which no render of the file gives: the row is then written with ok null and never true (the repeat
against farm/plain with the pass held separately is not built).

The cost is said per shot before anything is rendered: a frame costs what the farm paid for it (the mean of the
shot's published frames in the farm's journal). `picture_origin_most` bounds the frames of one scene (default 48);
shots are taken whole, in the plan's order, while they fit.

What a passed row does NOT say: that the file is right (the proof's), that another renderer or another card gives
the same picture, or anything of a frame it does not name. What it can never catch: what the same file renders the
same way again.
"""
import hashlib
import json
import os
import sys
import time
from pathlib import Path

KEY, LEVELS, TASK = 'picture_origin', ('records', 'render'), 'picture_origin'
MOST, MINUTES = 48, 20       # frames of one scene rendered again at most; minutes the card task may take (as qc_again_min)
NOT_OFFERED = ('level "render" is not offered at this head: no frame was rendered again and nothing is said of the pictures '
               '(offered again when the repeat by the time column of the worker\'s log is in)')      # with a row's first clause under 300 characters: a row keeps it whole


def _json(p):
    try:
        return json.loads(Path(p).read_text())
    except (OSError, ValueError):
        return None


def _write(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name('.' + p.name + '.%d' % os.getpid())
    tmp.write_text(json.dumps(obj, indent=1) + '\n')
    os.replace(tmp, p)


def digest(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def digest_pictures(pictures):
    """One SHA-256 over ALL delivered pictures of a shot, {frame: file}: the frames ascending, of each the line
    "<frame>:<SHA-256 of the file>\\n". (Two pictures, frame 1 the one byte `a`, frame 2 the one byte `b`:
    528fa36215683ea36af8cf578ba5c6212c6481aaca4c2cf2f458b12655905050.)"""
    h = hashlib.sha256()
    for f in sorted(pictures):
        h.update(('%d:%s\n' % (f, digest(pictures[f]))).encode())
    return h.hexdigest()


def level(cfg):
    """None (off: the key is absent, false or "off"), "records" or "render". Anything else is an error, not a level."""
    v = (cfg or {}).get('picture_origin', False)
    if v in (None, False, '', 'off'):
        return None
    if v not in LEVELS:
        raise ValueError('config %s is %r: it is "records" or "render" (absent: off)' % (KEY, v))
    return v


def what(lv, rendered=False):
    """What the witness is, in words, for the row: what was DONE. rendered: frames were handed to be rendered again
    (the plan has a spec: never as a program of the tree calls plan(), where level "render" is not offered). The
    bound is read from the base's file."""
    if lv != 'render':
        return ('picture_origin (records): the receipts, the farm\'s journal, the plan and the shot\'s file read for the frames handed; '
                'no frame was rendered again')
    if not rendered:
        return ('picture_origin (render, not offered at this head): the receipts, the farm\'s journal, the plan and the shot\'s file read for the '
                'frames handed, as at level "records"; no frame was rendered again')
    import qcact
    return ('picture_origin: frames rendered again from the locked file by the farm worker\'s lines (kit/qc/again.py), held against the delivered ones by '
            'the quality check\'s rule for the same picture (no block differs by more than %s codes on average, no pixel by the whole range)' % qcact.SAME_TILE)


def shots(run):
    """The shots of the farm's plan, in its order: [{index, shot, blend, sha256, frames, adopted, pick, pictures}];
    pictures {frame: file} are the delivered pictures of the shot that are there (RUN/farm/out, as kit/proofs.py
    locate() names them: the shot's own frame numbers)."""
    run = Path(run)
    out = []
    for gi, g in enumerate((_json(run / 'farm' / 'plan.json') or {}).get('groups') or []):
        n = int(g.get('frames') or 0)
        pics = {}
        for f in (g.get('pick') or range(1, n + 1)):
            p = run / 'farm' / 'out' / ('%04d.png' % ((gi + 1) * 1000 + int(f)))
            if p.is_file():
                pics[int(f)] = str(p)
        out.append(dict(index=gi, shot=str(g.get('sid')), blend=g.get('blend'), sha256=g.get('sha256', g.get('blend_sha256')), frames=n,
                        adopted=g.get('adopted'), pick=g.get('pick'), pictures=pics))
    return out


def handed(run, shot, n, cfg=None, truth=None, frames=None):
    """The frames of one shot this row is handed, (sorted list, [where each list came from]): never every frame by
    itself. Three places, taken together:
      the truth row's verdict   <truth>/<SHOT>/verdict.json (truth: RUN/truth), `link_b.bodies[k].tell.frames` of every
                                row with `tell.only` true: the pictures that do not tell where along its path a thing is
      config                    `picture_origin_frames`: {"S1": [28, 29, 30]}
      frames                    the same form, from the command line
    A number that is not a frame of the shot (1..n) is not taken and is named in the second value."""
    got, by = set(), []
    doc = _json(Path(truth or Path(run) / 'truth') / shot / 'verdict.json')
    bodies = ((doc or {}).get('link_b') or {}).get('bodies') if isinstance(doc, dict) else None
    for b in (bodies.values() if isinstance(bodies, dict) else bodies or []):
        tell = b.get('tell') if isinstance(b, dict) else None
        if isinstance(tell, dict) and tell.get('only') is True and isinstance(tell.get('frames'), list):
            got |= {f for f in tell['frames'] if type(f) is int}
            if 'the truth row (verdict.json)' not in by:
                by.append('the truth row (verdict.json)')
    for name, src in (('config picture_origin_frames', (cfg or {}).get('picture_origin_frames')), ('the command line', frames)):
        mine = (src or {}).get(shot) if isinstance(src, dict) else None
        if isinstance(mine, list) and mine:
            got |= {f for f in mine if type(f) is int}
            by.append(name)
    off = sorted(f for f in got if not 1 <= f <= n)
    if off:
        by.append('not frames of the shot and not taken: %s' % ', '.join(map(str, off)))
    return sorted(f for f in got if 1 <= f <= n), by


def journal(run):
    """The farm workers' own lines of the frames they published: {picture id: [line, ...]} (farm/records/*.jsonl);
    None where the run has no journal."""
    d = Path(run) / 'farm' / 'records'
    if not d.is_dir():
        return None
    out = {}
    for p in sorted(d.glob('*.jsonl')):
        try:
            lines = p.read_text().splitlines()
        except OSError:
            continue
        for line in lines:
            try:
                x = json.loads(line)
            except ValueError:
                continue
            if isinstance(x, dict) and x.get('published') and not x.get('handle') and type(x.get('frame')) is int:
                out.setdefault(x['frame'], []).append(x)
    return out


def paid(lines, s):
    """What the farm paid for a frame of this shot, seconds of a card: the mean of its published frames; None unknown."""
    v = [float(x['render_s']) for k, xs in (lines or {}).items() if s['index'] == k // 1000 - 1 for x in xs if isinstance(x.get('render_s'), (int, float))]
    return round(sum(v) / len(v), 2) if v else None


def _spans(fs):
    out, fs = [], sorted(fs)
    for f in fs:
        if out and f == out[-1][1] + 1:
            out[-1][1] = f
        else:
            out.append([f, f])
    return ', '.join('%d' % a if a == b else '%d to %d' % (a, b) for a, b in out)


def absent_for(run, s, cfg, look=None, kept=None):
    """Why this shot's delivered pictures cannot be held by a render of its file at all (a sentence), or None."""
    if s.get('pick'):
        return 'the farm rendered chosen frames only (farm_frames)'
    if s.get('adopted') is not None:
        return 'a continued scene: no worker of this run rendered these pictures (they were adopted from a delivered scene)'
    if isinstance(look, dict) and look.get('state') == 'applied':
        return ('the delivered pictures carry the film look (farm/look.json: applied): no render of the file gives them, and the repeat against '
                'farm/plain with the pass held separately is not built')
    if look or (cfg or {}).get('film_look'):
        return ('film_look is set or a look record is there, and farm/look.json does not say the look was applied (state %r): pictures that may '
                'carry the look are not held' % ((look or {}).get('state') if isinstance(look, dict) else None))
    try:
        import lanes
        if lanes.state(cfg or {})['design'] != 'off':
            return 'graphics lanes are on (config design): a shot\'s picture in the film may be the lane\'s print, which no render of the file gives'
    except (ImportError, ValueError, KeyError, TypeError):
        pass
    e = kept.get(s['shot']) if isinstance(kept, dict) else None
    if isinstance(e, dict) and e.get('dir'):
        return 'the graphics lane kept this shot (lanes/kept.json): its picture in the film is the lane\'s print, which no render of the file gives'
    if not s.get('sha256') or not s.get('blend'):
        return 'the farm plan names no file and digest for this shot'
    if not os.path.isfile(str(s['blend'])):
        return 'the shot\'s file is not there (%s)' % s['blend']
    return None


def records(run, s, frames, lines, size=None):
    """The records of the frames handed, read: (failures [[frame, sentence]], lacks [[frame, sentence]], delivered
    {frame: SHA-256 of the delivered picture as it lies}). A failure is a record that names another file or another
    frame, or a picture that is not the file its receipt names; a lack is a picture or receipt that is not there."""
    bad, lack, have = [], [], {}
    try:
        if digest(s['blend']) != s['sha256']:
            bad.append([None, 'the shot\'s file as it lies is not the file the farm plan names (its digest differs)'])
    except OSError as e:
        lack.append([None, 'the shot\'s file cannot be read: %r' % e])
    for f in frames:
        fid = (s['index'] + 1) * 1000 + f
        p = s['pictures'].get(f)
        rec = _json(Path(p).with_suffix('.json')) if p else None
        if not p or not isinstance(rec, dict) or not rec.get('sha256'):
            lack.append([f, 'frame %d has no %s' % (f, 'delivered picture' if not p else 'receipt')])
            continue
        have[f] = digest(p)
        if os.path.islink(p):
            bad.append([f, 'the delivered picture of frame %d is a link' % f])
        elif (rec.get('frame'), str(rec.get('shot')), rec.get('f')) != (fid, s['shot'], f):
            bad.append([f, 'the receipt of picture %04d names frame %r of shot %r (picture %r), not frame %d of %s' % (fid, rec.get('f'), rec.get('shot'), rec.get('frame'), f, s['shot'])])
        elif rec.get('blend_sha256') != s['sha256']:
            bad.append([f, 'the receipt of frame %d names another file than the farm plan' % f])
        elif have[f] != rec['sha256']:
            bad.append([f, 'the delivered picture of frame %d is not the file its receipt names' % f])
        elif size and rec.get('size') != list(size):
            bad.append([f, 'the receipt of frame %d names the size %r, the scene\'s is %r' % (f, rec.get('size'), list(size))])
        elif lines is not None and not rec.get('qc_again'):
            mine = [x for x in lines.get(fid, []) if x.get('sha256') == rec['sha256']]
            if lines.get(fid) and not mine:
                bad.append([f, 'no worker of the farm published the delivered picture of frame %d (its journal names another)' % f])
            elif any((str(x.get('shot')), x.get('f'), x.get('blend_sha256')) != (s['shot'], f, s['sha256']) for x in mine):
                bad.append([f, 'the farm\'s journal names another file or frame for the delivered picture of frame %d' % f])
    return bad, lack, have


def plan(run, cfg=None, lv=None, truth=None, frames=None, again=False):
    """again: False as every program of the tree calls it: at level "render" NO frame is taken to be rendered again;
    a shot whose records agree is absent with NOT_OFFERED, and `spec` is None. True (the tests of the lines that are
    not offered, nobody else): the level as it is built, below.

    What would be read and rendered, nothing made: {level, size, most, shots: [...], spec}. A shot's row has `state`
    "absent" with `why` already where it cannot be held or was handed nothing, "failed" where its records fail, and
    else `take`: the frames to render again (level render) with `cost`. spec: what kit/qc/again.py takes (the files by
    their own paths; a scheduler names them as its task sees them), None where nothing is to be rendered; it also
    carries `delivered`, the digest of each delivered picture the frames will be held against."""
    run, cfg = Path(run), dict(_json(Path(run) / 'config.json') or {}, **(cfg or {}))
    lv = lv or level(cfg)
    size = (_json(run / 'hand' / 'contracts.json') or {}).get('resolution') or cfg.get('res')
    look, kept, lines = _json(run / 'farm' / 'look.json'), _json(run / 'lanes' / 'kept.json'), journal(run)
    try:
        most = max(0, int(cfg.get('picture_origin_most', MOST)))
    except (TypeError, ValueError):
        most = MOST
    out = dict(level=lv, size=size, most=most, shots=[], spec=None)
    spec, left = dict(size=size, frames=str(run / 'farm' / 'out'), groups=[], delivered={}), most
    for s in shots(run):
        fs, by = handed(run, s['shot'], s['frames'], cfg, truth, frames)
        row = dict(shot=s['shot'], index=s['index'], handed=fs, by=by, frames=[], state=None, why=None, file=s.get('blend'), pictures=s['pictures'],
                   cost=dict(frames=0, farm_s_a_frame=paid(lines, s), card_s=0.0))
        out['shots'].append(row)
        why = absent_for(run, s, cfg, look, kept)
        if why is None and not fs:
            why = 'no frame was handed: no truth row asks for one (truth/%s/verdict.json) and none is named (picture_origin_frames)' % s['shot']
        if why is None and not size:
            why = 'the scene names no size for its frames (hand/contracts.json "resolution")'
        if why:
            row.update(state='absent', why=why)
            continue
        bad, lack, have = records(run, s, fs, lines, size)
        row['read'] = sorted(have)
        if bad:
            row.update(state='failed', frames=sorted(have), why='; '.join(t for _, t in bad[:4]) + ('; and %d more' % (len(bad) - 4) if len(bad) > 4 else ''),
                       failed=sorted({f for f, _ in bad if f is not None}))
            continue
        if lack:
            row.update(state='absent', why='no receipt: ' + '; '.join(t for _, t in lack[:4]) + ('; and %d more' % (len(lack) - 4) if len(lack) > 4 else ''))
            continue
        if lv != 'render':
            row.update(state='absent', why='the records of %d frames name this file and these frames; at level "records" no frame is rendered again, and records '
                                           'that agree are not a witness of the render' % len(fs))
            continue
        if not again:                                   # level "render", not offered: the records were read as above, nothing is rendered again
            row.update(state='absent', why='the records of %d frames name this file and these frames; %s' % (len(fs), NOT_OFFERED))
            continue
        if len(fs) > left:
            row.update(state='absent', why='the bound picture_origin_most (%d frames of a scene) was reached: %d frames of this shot were handed, %d were left' % (most, len(fs), left))
            continue
        left -= len(fs)
        row['take'] = fs
        row['cost'].update(frames=len(fs), card_s=round(len(fs) * (row['cost']['farm_s_a_frame'] or 0.0), 1))
        spec['groups'].append(dict(index=s['index'], sid=s['shot'], blend=str(s['blend']), sha256=s['sha256'], frames=fs))
        spec['delivered'].update({str((s['index'] + 1) * 1000 + f): have[f] for f in fs})
    if spec['groups']:
        out['spec'] = spec
    return out


def read(run, made, again=None, lost=None):
    """The rows: plan() and what kit/qc/again.py left in the folder `again` (None: nothing came back; `lost` says
    why). Changes and returns `made`: every shot gets `state` passed / failed / absent, `ok` (true / false / null),
    `frames` (the frames the row holds) and `why`. A frame that came back is held when its receipt is the task's own
    for that frame and file, its picture is the receipt's, and the delivered picture is still the one the frame was
    held against; it is the same picture by checks/qcact.py same_picture(). "passed" is said HERE and nowhere else:
    a row that comes in with that state (a plan read from a file, a row laid by hand) was not judged and has no
    verdict."""
    run = Path(run)
    spec = made.get('spec') or {}
    size = made.get('size')
    for row in made['shots']:
        if row.get('state') == 'passed':
            row.update(state='absent', frames=[], why='the row said "passed" before any frame of it was held here: a state that lies in a plan is not taken')
    for row in made['shots']:
        if row.get('state') is None:
            if again is None:
                row.update(state='absent', why='no card rendered the frames: %s' % (lost or 'the task did not come back'))
                continue
            import qcact
            g = next(x for x in spec['groups'] if x['sid'] == row['shot'])
            same, other, gone, worst = [], [], [], None
            for f in row['take']:
                fid = (row['index'] + 1) * 1000 + f
                new, pic = _json(Path(again) / ('%04d.json' % fid)), Path(again) / ('%04d.png' % fid)
                old = _json(Path(row['pictures'][f]).with_suffix('.json')) or {}
                ok = (isinstance(new, dict) and (new.get('frame'), str(new.get('shot')), new.get('f')) == (fid, row['shot'], f) and new.get('blend_sha256') == g['sha256']
                      and new.get('qc_again') is True and new.get('size') == list(size) and pic.is_file() and not pic.is_symlink() and new.get('sha256') == digest(pic))
                if not ok:
                    gone.append([f, 'no valid picture came back'])
                elif not os.path.isfile(row['pictures'][f]) or digest(row['pictures'][f]) != spec['delivered'].get(str(fid)) or old.get('sha256') != spec['delivered'].get(str(fid)):
                    gone.append([f, 'the delivered picture changed while its frame was rendered again'])
                elif not isinstance(new.get('against'), dict) and new.get('sha256') != old.get('sha256'):
                    gone.append([f, 'the frame that came back was not compared with the delivered picture'])
                else:
                    ag = new.get('against') or dict(equal=True, tile=0.0, max=0.0)
                    (same if qcact.same_picture(new, old) else other).append(f)
                    row.setdefault('rows', []).append(dict(f=f, same=f in same, equal=ag.get('equal'), tile=ag.get('tile'), max=ag.get('max'), mean=ag.get('mean'),
                                                           render_s=new.get('render_s')))
                    if worst is None or float(ag.get('tile') or 0) > worst[0]:
                        worst = (float(ag.get('tile') or 0), float(ag.get('max') or 0), f)
            row['cost']['spent_s'] = round(sum(float(x.get('render_s') or 0) for x in row.get('rows', [])), 1)
            row['not_held'] = gone
            lacks = '; %d of the frames handed are not held (%s: %s)' % (len(gone), _spans(f for f, _ in gone), gone[0][1]) if gone else ''
            if other:
                bad = max((x for x in row['rows'] if not x['same']), key=lambda x: float(x.get('tile') or 0))
                row.update(state='failed', frames=sorted(same + other), failed=sorted(other),
                           why='another picture came back at %d of %d frames rendered again (%s%s): the worst block of frame %d differs by %s codes, its worst pixel by %s%s' % (
                               len(other), len(same) + len(other), 'frame ' if len(other) == 1 else 'frames ', _spans(other), bad['f'], bad.get('tile'), bad.get('max'), lacks))
            elif same:
                row.update(state='passed', frames=sorted(same),
                           why='%d of %d frames handed were rendered again and are the delivered pictures: the worst block differs by %s codes (frame %d), no pixel by more than %s%s' % (
                               len(same), len(row['take']), worst[0], worst[2], max(float(x.get('max') or 0) for x in row['rows']), lacks))
            else:
                row.update(state='absent', why='no card rendered the frames: none of %d came back as a valid picture (%s)' % (len(row['take']), gone[0][1] if gone else lost))
    for row in made['shots']:
        row['ok'] = True if row['state'] == 'passed' else False if row['state'] == 'failed' else None
    return made


def bindings(made, dest):
    """The rows as files, one a shot: DEST/<SHOT>/binding.json. Returns the files written. The two digests are taken of
    the shot's file and of ALL its delivered pictures as they lie when the row is written; where one cannot be taken
    the key is null (a reader holds such a row for no verdict)."""
    out = []
    for row in made['shots']:
        try:
            fsha = digest(row['file']) if row.get('file') and os.path.isfile(str(row['file'])) else None
            psha = digest_pictures(row['pictures']) if row.get('pictures') else None
        except OSError:
            fsha = psha = None
        doc = dict(what=what(made['level'], bool(made.get('spec'))), ok=row['ok'], frames=[int(f) for f in row['frames']] if row['ok'] is not None else [], why=str(row.get('why') or '')[:300],
                   file_sha256=fsha, pictures_sha256=psha, state=row['state'], handed=row['handed'], level=made['level'])
        p = Path(dest) / row['shot'] / 'binding.json'
        _write(p, doc)
        out.append(str(p))
    return out


def says(made):
    """One sentence a shot that is not passed, for the delivery; '' where every shot that was handed frames passed."""
    out = []
    for row in made['shots']:
        if row['state'] == 'failed':
            out.append('shot %s: the delivered pictures are NOT shown to be the render of its file: %s' % (row['shot'], row['why']))
        elif row['state'] == 'absent' and row['handed']:
            out.append('shot %s: its delivered pictures were not held against a render of its file (%s)' % (row['shot'], row['why']))
    return ' '.join(out)


def _record(run, made, where):
    rec = dict(run=str(run), at=time.time(), level=made['level'], what=what(made['level'], bool(made.get('spec'))), most=made['most'], size=made['size'], says=says(made),
               shots=[{k: v for k, v in row.items() if k not in ('pictures', 'take')} for row in made['shots']])
    _write(where, rec)
    return rec


# ---------------------------------------------------------------- inside a scene (config `picture_origin`)
def _out(run):
    """Whether the task was handed out: its journal (common/lib.py submit writes it once, at the hand-out; a redo from
    the farm or before moves it away with the farm it spoke of)."""
    return (Path(run) / 'tasks' / (TASK + '.json')).exists()


def begin(run, farm, cfg, task=None, log=print):
    """When the pictures are final (after the look pass, the quality check's exchange and the proof's hand-out):
    writes what was read then to RUN/pictureorigin/plan.json (a record; collect() does not read it back) and
    returns None: NO task is handed out at this head, at either level (NOT_OFFERED; the lines below `return None`
    are the hand-out of the level as it is built and are not reached)."""
    lv = level(cfg)
    if lv is None:
        return None
    import lib
    run = Path(run)
    made = plan(run, cfg, lv)                           # without `again`: level "render" takes no frame (NOT_OFFERED), so `spec` is None at both levels
    _write(run / 'pictureorigin' / 'plan.json', made)
    if not made['spec']:
        return None                                     # ALWAYS at this head; a plan with a spec that lies in the run (laid by hand, or left by another head) is not read
    spec, mounts = dict(made['spec'], frames='frames', groups=[]), []
    for g in made['spec']['groups']:
        spec['groups'].append(dict(g, blend='blend_%d/%s' % (g['index'], Path(g['blend']).name)))
        mounts.append('%s:blend_%d' % (Path(g['blend']).parent, g['index']))
    _write(run / 'pictureorigin' / 'again_spec.json', spec)
    cmd = ('cd ~/work && mkdir -p out && blender -b --factory-startup -t 12 --python-exit-code 1 -P ~/kit/qc/again.py -- spec.json out/frames '
           '> out/again.log 2>&1')
    minutes = float(cfg.get('picture_origin_min', MINUTES))
    (task or lib.code_task)(TASK, [(run / 'pictureorigin' / 'again_spec.json', 'spec.json')], cmd, ngpu=1, minutes=minutes,
                            ro=mounts + ['%s:frames' % (Path(farm) / 'out')])
    n = sum(len(g['frames']) for g in spec['groups'])
    log('picture origin: %d frames of %d shot(s) handed out to be rendered again (about %.0f s of a card at the farm\'s price)' % (
        n, len(spec['groups']), sum(r['cost']['card_s'] for r in made['shots'])))
    return TASK


def _came(run, cfg):
    """The folder of the frames the task left, as the scheduler admits a task's output; (None, why) when it did not
    come back within its minutes (plus 90 s) from its birth. As checks/qcact.py waits for its own render."""
    if not _out(run):
        return None, 'no card rendered the frames: the task was not handed out'
    import lib
    import qcact
    import qcheck
    minutes = float(cfg.get('picture_origin_min', MINUTES))
    done = qcact.wait_done(TASK, qcact.born(run, TASK) + 60 * minutes + 90)
    if done is None:
        return None, 'the render had not come back %d min after it was handed out (picture_origin_min)' % minutes
    src = qcheck.admitted(lib.C.S / TASK, lambda out: out / 'frames')
    if src is None or not Path(src).is_dir():
        return None, 'the task ended with %s and left no frames%s' % (done.get('rc'), ' (no node ran it in time)' if done.get('lost') else '')
    return src, None


def collect(run, farm, cfg, came=None, log=print):
    """After the film: the rows (RUN/truth/<SHOT>/binding.json), the record (RUN/film/pictureorigin.json) and one
    sentence in the delivery where a shot that was handed frames is not passed. came: for a test, a function that
    returns (folder, why) in the place of the scheduler's wait; NOT CALLED at this head (nothing was handed out).
    The rows are read from the run's own records HERE: RUN/pictureorigin/plan.json is not read back (a file in the
    run's folder that any step can write; a row laid there by hand with state "passed" was taken as it lay)."""
    try:
        lv = level(cfg)
    except ValueError as e:                             # a value that is none of the key's words: said where a reader of the run looks, then raised as before
        import deliver
        deliver.lack('picture origin', 'the delivered pictures were not held against a render of their files', str(e)[:600], where=Path(run) / 'film')
        raise
    if lv is None:
        return None
    import deliver
    run = Path(run)
    try:
        made = plan(run, cfg, lv)                       # without `again`: no row is left to be judged from frames, `spec` is None
        read(run, made, None, 'no task was handed out for them')
        bindings(made, run / 'truth')
        rec = _record(run, made, run / 'film' / 'pictureorigin.json')
    except Exception as e:
        deliver.lack('picture origin', 'the delivered pictures were not held against a render of their files', repr(e)[:600], where=run / 'film')
        raise
    failed, left = [r['shot'] for r in rec['shots'] if r['state'] == 'failed'], [r['shot'] for r in rec['shots'] if r['state'] == 'absent' and r['handed']]
    line = '; '.join(t for t in ('the delivered pictures of %s are not the render of their file at the frames named' % ', '.join(failed) if failed else '',
                                 'the delivered pictures of %s were not held against a render of their file' % ', '.join(left) if left else '') if t)
    deliver.told('picture origin', line or None, rec['says'] or None, where=run / 'film')
    log('picture origin: %s' % '; '.join('%s %s (%d frames)' % (r['shot'], r['state'], len(r['frames'])) for r in rec['shots']))
    return rec


def _frames_arg(items):
    """--frames S1:28-30,35 S2:1 -> {"S1": [28, 29, 30, 35], "S2": [1]}"""
    out = {}
    for it in items or []:
        sid, _, tail = it.partition(':')
        for part in tail.split(','):
            a, _, b = part.partition('-')
            out.setdefault(sid, []).extend(range(int(a), int(b or a) + 1))
    return out


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # the install root: c2vtree.py and the folders it answers for
    import c2vtree  # noqa: E402,F401
    import argparse
    ap = argparse.ArgumentParser(description='Are the delivered pictures of a shot the render of its locked file at their own frames? Nothing is written into the run.')
    ap.add_argument('run', help='a scene\'s run')
    ap.add_argument('--level', choices=LEVELS, help='"records" or "render" (default: the run\'s config picture_origin)')
    ap.add_argument('--frames', nargs='*', help='frames handed, a shot each: S1:28-30,35')
    ap.add_argument('--truth', help='the folder of the truth rows (<DIR>/<SHOT>/verdict.json; default RUN/truth)')
    ap.add_argument('--spec', help='NOT READ at this head (level "render" is not offered): giving it ends the program')
    ap.add_argument('--again', help='NOT READ at this head (level "render" is not offered): giving it ends the program')
    ap.add_argument('--out', help='write OUT/<SHOT>/binding.json and OUT/pictureorigin.json')
    a = ap.parse_args()
    cfg = _json(Path(a.run) / 'config.json') or {}
    lv = a.level or level(cfg)
    if lv is None:
        sys.exit('config %s is off in this run and no --level was given: nothing was done' % KEY)
    if a.spec or a.again:
        ap.error('--spec and --again are not read: %s' % NOT_OFFERED)        # ends with 2: not the 1 of a failed row
    made = plan(a.run, cfg, lv, a.truth, _frames_arg(a.frames))      # without `again`: nothing is planned to be rendered, no plan is read from a file
    read(a.run, made, None, 'nothing was rendered again')
    if a.out:
        bindings(made, a.out)
        rec = _record(a.run, made, Path(a.out) / 'pictureorigin.json')
    else:
        rec = dict(level=lv, says=says(made), shots=[{k: v for k, v in row.items() if k not in ('pictures', 'take')} for row in made['shots']])
    print(json.dumps(rec, indent=1))
    sys.exit(1 if any(r['state'] == 'failed' for r in made['shots']) else 0)
