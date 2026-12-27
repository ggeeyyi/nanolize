#!/usr/bin/env python3
# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""masterframes.py: is a master the pictures it was meant to be made of?

A check of a scene reads the farm's pictures; the film is encoded from them afterwards. master.check() counts the
pictures of the file, reads its tags and its size and decodes it; nothing says that picture k of the file IS the
picture the cut names for that place. This module says it, mechanically, for one master and one list of pictures:

    scene_list(run)       the list a scene's own film is made of: every frame of every group of
                          farm/plan.json, in the plan's order (sched.stage_film)
    against_contract(run) that plan held against the scene's contract (hand/contracts.json: the shots, and of each
                          the frames 1 to its length): a plan that is not the contract's makes a film that is not
                          the declared frames, whatever its masters hold
    film_list(film, pool) the list a film of several scenes is declared to be: film/edl.json (drivers/film.make_cut)
    tested(run)           the pictures the proof of a scene read (proof/SPEC.json), by the name each has inside the
                          run (farm/out/NNNN.png): a run that was moved or copied reads as in its place
    against_proof(run, rows) that list held against the proof's: a picture the proof read that the list does not have
                          is counted and named, and the statement is False (the film lacks a frame that was tested)
    compare(...)          the statement for one master: see below
    faults(...)           the same statement on masters made wrong on purpose: does it find each fault?
    scene(run, ...)       compare() for every master of a scene's film; `python3 filmwork/masterframes.py RUN`
    cut(film, pool, ...)  the same for a film of several scenes; `python3 filmwork/masterframes.py --film FILM POOL`
    carry(record)         what the record says per shot, for whoever carries a verdict about the farm's frames to
                          the film: one row per shot, named `frames:<sid>` as the dependency records name it
    record_pictures(run, cfg)  config `master_frames`: the digest of every listed picture as it stands when the
                          stage first reaches the proof's hand-out, written once (RUN/film/masterframes_pictures.json)
    held_pictures(run, rows)   the listed pictures as they lie now against that record
    after_film(run, cfg)  config `master_frames` (off by default): the scene's statement after its film stage, in
                          RUN/film/masterframes.json, and a sentence in the delivery when a master is not its frames,
                          was not shown to be them, or when the list is not the contract's or lacks a tested frame

The statement is about the PICTURES of a master. Its sound is not held by it (compare() calls master.check without
the sound), and every sentence of it says so (SOUND_NOT_HELD; the delivery's line: PICTURES_ONLY). What holds the
sound of a delivered master is the film stage's own check, once, right after the encode (sched.stage_film,
drivers/film.make_cut, drivers/variant: master.check with sound=True; filmwork/deliver.py master() where
`master_peak` encodes the sound again): a sound stream is there, it has 2,000 sample pairs for every picture, and it
is not silent when its source was not. That is its length and its presence, not its content, and nothing reads the
sound of a master again after its stage.

The statement has two halves that are kept apart.

1. Identity: which picture is each picture of the master?
   exact     the declared pictures are encoded once more with the stage's own master.encode (the same ffmpeg, the
             same filter, the same crf, and the number of threads the master's encoder wrote into the file: its
             packets depend on that number) and the packets of the two picture streams are compared
             (masterpeak.picture_hash). Equal packets: the master is that encode of those pictures, with no
             tolerance. Where they differ the encode is made a second time (`repeats`): an encoder that does not
             give the same packets twice cannot be asked "to the bit".
   times     every picture of the master at k / 24 s, none missing, none twice.
   mapping   by content: every decoded picture against every declared picture after the declared steps without
             the codec (scale, colour, fade: the encoder's input), small (about 240 px wide): `is` is the nearest
             one. A picture that is nearest to another declared picture than its own is `other`, unless the two
             declared pictures differ by less than the master differs from the nearer of them (`alike`: a still;
             the same picture at this encode, which of the two it is cannot be told and does not show). The
             pictures are compared as they are and by their shape (brightness and contrast taken off), so that a
             picture inside a fade is known by its content. Where the fresh encode of the declared pictures
             shows the same other picture at a place, that is the encode's doing (`encode`), not the cut's.
   versions  other versions of the same frames that are still on disk (the farm's pictures before a look, a first
             render): each is encoded as the declared list is, and the master's pictures are held against the two
             encodes, like against like (what an encode does to every picture, its loss and the brightness it adds
             where a picture moves, is in both). A picture that is nearer to the other version's encode is
             `version`, where the two encodes lie further apart than the master lies from the nearer. Elsewhere
             which of the two it is does not show (a picture a fade has taken to black; a difference of single
             pixels that the encode smooths away, against a master from another encoder): `cannot_tell` counts them.
             The count of `version` is of ENCODED pictures: an encode carries a changed picture into the pictures
             around it, so more pictures of a master lie nearer to the other version's encode than files differ
             between the two lists. `versions_differ` holds that second number, and the sentence gives both.
   level     how far the decoded picture is from the encoder's input (rms of 8-bit luma, and of the chroma), beside
             the same number of the fresh encode: a picture of another version, or one that was moved, lies further
             from the declared one than the encode's own loss.
   px        where the decoded picture lies against the declared one, whole and in tiles (a least-squares reading
             of the shift, with its own standard error from the content and the difference that is left; only
             readings that could show a shift of the floor's size are counted: a picture a fade has emptied is not).
             A picture that lies elsewhere than the fresh encode's and further off than the fresh encode lies from
             any is a finding only when the fresh encode was made with the number of threads the stream names
             (like against like); otherwise it is said with its numbers and the reason (no tag of the threads that
             can be read; another number) and no verdict is made of it: the master is then not shown, never passed.
             The price: a master with no readable tag of its threads whose pictures are moved, with their number
             and order right, is not shown and not failed.
   Only equal packets show that a master IS the declared pictures. A master whose packets are not those of the
   fresh encode is NOT shown to be them: `ok` is then None unless a difference is found. What is compared of such
   a master is the number of its pictures, their times, which declared picture each one is nearest to (none
   missing, twice, at another place), where each one lies, and the versions that are on disk. Whether each picture
   is the declared one itself is not compared: a picture changed by less than it differs from its neighbours (a
   patch in it, another brightness, a version that is not on disk) is nearest to its own place. `level.ratio`
   says how far the master lies from the declared pictures against the fresh encode (1: the same), `level.ratio_at`
   at which picture it is largest; `level.part_ratio` is the same in parts of a picture (PARTS, 4 rows of 8: a patch
   in one picture shows there and hardly in the whole), with its picture and part in `level.part_ratio_at`.
   Numbers, and no verdict is made of them. The sentence (`says`) says this and no more.
   quality   the quality the stream's own tag names (x264 writes `crf=` into its first picture) against the declared
             one, as numbers: where the tag is there and names another, the master was not encoded as declared and
             the statement is False with both numbers (a master at a lower quality must not pass in silence);
             where the stream carries no tag that can be read, nothing is known of it and the sentence says so.
             The tag is read, not measured.
   presentation  equal packets say what the file HOLDS. What a player SHOWS of it the file also tells beside the
             packets: an edit list, a matrix in the track header, a cropping or stereo box, a second picture
             track. A master is True only where its presentation is the plain one (the decoded pictures in order,
             whole, once), and that is read two ways beside equal packets, each like against like with the fresh
             encode, which the stage's own command makes plain:
             `shown`  the file decoded as ffmpeg's defaults read it (its edit list, its matrix and its cropping
                      applied) gives the pictures the encode gives so: number, times, size, pixels. Otherwise
                      the master is False, with both numbers and sizes.
             `index`  the file's own index (read here from its bytes, whether or not ffmpeg applies it) says of
                      the picture track what the encode's says: the movie header's rate and matrix, the track
                      header (enabled, in the movie, matrix, width, height), the edit list, the sample entry and
                      every box in it; and it holds no box and no track that the encode's does not hold (the
                      tables that say where the packets lie aside: the packets hold those). A display matrix, a
                      cropping, stereo, spherical or mastering-display box, a second picture track, a track of
                      text, a box of a kind nobody knows: each is such a difference, by its name in the file.
                      The sample entries are read WHOLE: the entry that is held against the encode's is the one
                      the track's chunks use (the table `stsc` names it), and a track with another number of
                      entries than the encode's, or whose chunks use another entry or more than one, is such a
                      difference too, an entry that no chunk uses included (a player reports what it says).
                      And the lengths the headers state (movie, track and media header) are held against what
                      the samples hold (the sum of `stts`): a header that says less than the samples by more
                      than its rounding, or states no length, is such a difference, where the encode's own
                      header does not. The rounding is one tick of the file's movie scale and one of its media
                      scale, and never more than HALF A PICTURE (LENGTH_PART) at the rate the stage's own
                      encoder is told (master.FPS, which master.encode() hands it as `-framerate`): the second
                      bound is read from no file, so a file that states a coarse scale (one tick a second)
                      buys no second of rounding by it, and no header that states one picture less than the
                      samples hold, or less than that, is passed whatever scale the file states. The
                      same bound holds the seconds of the edit list. The picture track's own two headers (track
                      and media) are held the other way too: one that says MORE than the samples is such a
                      difference. The movie header is held only where it says less: a movie is lawfully longer
                      than its pictures where its sound is. The movie's time scale itself is held by nothing
                      (a right file of another muxer states another). The price of the bound: a right film
                      whose file states a movie scale coarser than half a picture, and whose length is no
                      whole number of its ticks, reads no verdict and never True: its headers and its edit
                      round by more than the bound, whichever way they round.
                      The fixed part of the sample entry is held field by field, and the sentence names the field
                      that differs: a master encoded by another build of the encoder (its entry names another
                      encoder and nothing else of the file differs) is not shown, and is said so by that name.
             Told otherwise and not seen in the decode: the master is not shown (None) and the sentence names
             what the file tells. These readings take a True away and never give one. The size of the first
             picture as ffmpeg's defaults read it is given to master.check as the stage gives it (the contract's
             resolution; `list.sizes`): another size is a finding.
             What they do not see: the text of the movie's metadata (`udta`), the file's brands (`ftyp`); of the
             track header its layer, alternate group and volume; the media header's language, the handler's
             name, the graphics mode of `vmhd`, the data reference (`dref`): each of these boxes is held by its
             presence alone; a second track of sound (the sound is not held at all, SOUND_NOT_HELD); anything a
             particular player does of its own; and what a player makes of what the stage's own encode tells
             it too (its edit list of the whole length, its colour box).

2. Fidelity: what the declared steps themselves cost. The encode is lossy; `px` and `level` of a master that IS
   the declared encode are the loss of that encode, in the units a check of motion works in. No verdict is made of
   them here: whoever carries a verdict about the farm's pictures to the film reads them (kit/proofsee.FLOOR is
   the size under which the proof's check compares nothing).

3. A film that holds prints of the graphics lane (config `design`). For a shot whose graphic was kept the film
   stage takes the lane's PRINT of each frame in the place of the farm's picture (sched.stage_film; in a film of
   several scenes drivers/film.clips_of), and RUN/lanes/kept.json is the index the lane publishes of those shots
   and their folders. prints() reads that index and makes the same exchange in the list, so a master is held
   against the pictures its stage was given, to the bit, and a wrong master is found as in every film (the farm's
   own pictures of such a shot are one more version on disk: "without the graphics"). The statement of a film
   that holds a print is never True: that a print is the tested picture with its graphic on it and nothing else
   is verified by the lane when it prints, and is not measured here. It is None; the sentence names the shots,
   the frames, and what was held of the prints: each is the file its receipt names, and the receipt names the
   farm's picture as it lies now (the one the proof read) as its plate. A print that is not there, has no
   receipt, or whose receipt names another plate: None "NOT SHOWN", and no master is read (the sentence counts
   every such print; the record lists the first 200, `prints_unheld_n` is the number). A shot the index
   names whose pictures in the stage's own links (film/seq) are all the farm's (the lane failed and the scene
   went on without it) holds no print: its list is the farm's, and the record says so (`prints_not_taken`; the
   sentence says "the film holds them without the graphics" only where every master read was shown to be that
   list: the links say what the stage was given, not what the film holds).
   Where the lane's print of such a picture lies there with its receipt, the receipt names the picture the lane
   printed on: a farm picture that is not that plate is not held (None, `prints_not_taken_other`), by its digest.
   A run read WITHOUT the stage's links (no film/seq; `list.no_links`): a shot the index names is listed as the
   lane's prints, as the index says, and nothing tells whether the stage was given them. A master that is not
   that list is then held against the farm's own pictures of the same frames too (the prints as one more
   version on disk): where that finds no difference the master has no verdict (None, its `no_links` holds both
   readings), never True; a master that is neither list stays False. One wrong film reads None by this where it
   read False before (the lane was fine, the stage was given the prints, the master is without the graphics and
   film/seq is gone: on disk the right film of a failed lane).

4. The pictures as they stood at the hand-out. A proof is handed the NAMES of the farm's pictures and reads them
   when its task runs; its list and its record hold no digest of a picture. So that "the pictures the proof was
   handed" is more than a name, record_pictures() writes the digest of every listed picture once, when the stage
   first reaches the line before the proof's hand-out (sched.py; behind `master_frames` alone, with or without a
   proof), into RUN/film/masterframes_pictures.json, and a scene's statement holds each listed picture as it lies
   against that record (held_pictures): equal is held, whatever the files' times say; not equal is False with
   the frames named (and what farm/look.json says of an order after the record: the look applied, or taken off);
   a run with a proof and no record is None, "nothing recorded what was handed". The files' times decide
   nothing (`changed` in the record is the count of files newer than the proof's list, a fact and no ground).
   What the record says is the pictures as they stood when the stage first reached that line, and no more: what
   was exchanged before it is held only where the check that judged the pictures records what it read (the proof,
   stage 6b-qc: not built), and a picture exchanged after the hand-out and put back before the film is not seen.
   The record itself is held against nothing: it is read as it lies. A hand that exchanges pictures and WRITES
   THE RECORD AGAIN with their digests reads True; so does, in a run WITHOUT a proof, a hand that exchanges
   pictures and TAKES THE RECORD AWAY before a restart (the restart makes a record of the pictures as they lie;
   with a proof none is made and the statement is None). By the rule of node/box.sh (the file system shown
   read-only, a task writes its own work folder) no session and no code task can write the file: these are
   hands outside the run. The True therefore says what it rests on: the picture "the run's record names
   (film/masterframes_pictures.json, as it lies)", a record that is "itself held against nothing".

numpy only; decoding and encoding by the ffmpeg the harness names. That tool is tried once before a film is read
(_tool): where it is not there or does not start the film is NOT READ and has no verdict (None, the tool's path in
the sentence and in the record's `tool`); a film the tool ran on and could not read is False. The command ends
with 0 where the statement is True and with 1 otherwise (False and None alike). Run it in a job: it decodes every
picture of the master and encodes the film once more. Nothing is written into a run unless `out` names a file."""
import filecmp
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

FPS = 24
FLOOR = 0.02                             # px: under it the proof's check compares nothing (kit/proofs.compare, kit/proofsee.FLOOR)
SAME = 0.9                               # the agreement the proof asks of a picture that follows its data (kit/proofs.SAME)
NEED = float(np.sqrt(SAME / (2.0 * (1.0 - SAME))))      # a reading must be this many of its standard errors to count (kit/proofsee.need)
READ = 960                               # px: the width a check of motion reads pictures at (kit/prooftrack): shifts are read there, in its px
SMALL = 240                              # px: the width at which pictures are compared with every other picture
SPAN = 72                                # pictures of the list the self-test makes its wrong films of
TILES = 8                                # tiles across a picture for the shift in parts of it
NEAR = 1                                 # declared pictures before and after its own that a picture is laid between
PARTS = (4, 8)                           # rows and columns of the parts a picture's level is also read in (reported; no verdict is made of it)
LENGTH_PART = 0.5                        # of one picture at the rate the stage's encoder is told (master.FPS): the most a header's length or an edit's seconds may be off by rounding, whatever scale the file states
PART_FLOOR = 0.05                        # 8-bit levels: a part the fresh encode keeps closer than this says nothing by a ratio (a fade's black)
CRF = {'film_4k.mp4': 16, 'film_1080.mp4': 20, 'film_1080_no_music.mp4': 20}      # as sched.stage_film and film.make_cut encode them
WIDE = {'film_4k.mp4': None, 'film_1080.mp4': 1920, 'film_1080_no_music.mp4': 1920}
PROOF_TASK = 'proof_scene'               # the proof's task (drivers/proofrun.py TASK): its journal RUN/tasks/proof_scene.json is the hand-out
HANDED = 'masterframes_pictures.json'    # RUN/film/: the digest of every listed picture as it stood when the stage first reached the hand-out
# what the statement does not hold, said in its sentence and in the delivery's line
PICTURES_ONLY = ' (the pictures of the masters; their sound is not held by this statement)'
SOUND_NOT_HELD = ('the sound of a master is not held by this statement (the stage that encodes a master reads its sound back once, master.check: a sound '
                  'stream is there, 2,000 sample pairs for every picture, not silent when its source was not: its length and its presence, not its content; '
                  'nothing reads it again after that)')


def _ff(ff=None):
    if ff:
        return str(ff)
    import lib
    return lib.FF


def _tool(ff):
    """None where the tool a film is read with is there and starts (a file that can be run, whose `-version` starts
    and ends with 0); else the sentence that names it. compare() asks this once, before it reads a film: a film that
    was not read gets no verdict, never the False of a file the tool ran on and could not read."""
    at = shutil.which(str(ff))
    if not at:
        return 'the tool a film is read with (%s) is not there, or is no file that can be run' % ff
    try:
        rc = subprocess.run([at, '-version'], stdin=subprocess.DEVNULL, capture_output=True, timeout=120).returncode
    except (OSError, subprocess.SubprocessError) as e:
        return 'the tool a film is read with (%s) does not start (%s)' % (ff, type(e).__name__)
    return None if rc == 0 else 'the tool a film is read with (%s) does not start (`-version` ends with %d)' % (ff, rc)


def _json(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None


def _same_file(a, b):
    """Are two files the same file, or the same bytes? (False where one cannot be read.)"""
    try:
        return os.path.realpath(str(a)) == os.path.realpath(str(b)) or filecmp.cmp(str(a), str(b), shallow=False)
    except OSError:
        return False


def digest(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


# ---------------------------------------------------------------- the declared lists
def scene_list(run):
    """[{shot, f, id, path}] in film order for a scene's own film: what sched.stage_film links into film/seq, read
    from farm/plan.json and not from the links. Graphics printed on a shot (lanes) take the place of its frames
    there; this list names the farm's pictures, and prints() then puts the lane's prints in their place as the
    stage does."""
    run = Path(run)
    plan = _json(run / 'farm' / 'plan.json') or {}
    rows = []
    for gi, g in enumerate(plan.get('groups') or []):
        if g.get('pick'):
            raise ValueError('the farm rendered chosen frames only (farm_frames): no film is cut of them')
        for f in range(1, int(g['frames']) + 1):
            fid = (gi + 1) * 1000 + f
            rows.append(dict(shot=g['sid'], f=f, id=fid, path=str(run / 'farm' / 'out' / ('%04d.png' % fid))))
    if not rows:
        raise ValueError('%s has no farm plan with frames' % run)
    return rows


def _within(run, d):
    """A folder that a file of the run names by an absolute path, as the folder of that name INSIDE the run as it
    lies now (a run that was moved or copied names its old place): d itself where it lies under the run, else the
    longest tail of d that is a folder of the run; None where there is none."""
    run, d = os.path.abspath(str(run)), os.path.abspath(str(d))
    if d.startswith(run + os.sep):
        return d
    parts = Path(d).parts
    for i in range(1, len(parts)):
        tail = os.path.join(run, *parts[i:])
        if os.path.isdir(tail):
            return tail
    return None


def _targets(seq):
    """Where each of the film stage's links points (a file that is no link: itself), as linked() reads them."""
    out = []
    for p in seq:
        p = os.path.abspath(str(p))
        out.append(os.path.normpath(os.path.join(os.path.dirname(p), os.readlink(p))) if os.path.islink(p) else p)
    return out


def prints(run, rows, links=None, sid=None):
    """The pictures of the graphics lane that the film stage took in the place of the farm's. With config `design`
    ("onpicture", "full") a shot whose graphic won its blind comparison goes into the film as the lane's PRINT of
    its frames: sched.stage_film links <dir>/NNNN.png in the place of farm/out/NNNN.png for every frame of a shot
    that the lane kept, and RUN/lanes/kept.json is the index the lane publishes of exactly those shots and folders
    for the film (lanework/lanerun.py: publish_kept() beside kept(), which gives the stage the same folders; a
    film of several scenes reads the same index, clip()). This reads that index and changes `rows` (the rows of
    this run in a list) the same way: a row of such a shot gets the print as its `path`, keeps the farm's picture
    as `plate`, and carries what the print's own receipt says of it (`print`). sid: the shot a row is of, in this
    run (a film's rows name clips). links: where the stage's own links point, one for each row (_targets), or
    None where there are none to ask: a shot the index names ALL of whose links point at the farm's own pictures
    was not exchanged by the stage (an error of the lane is never the scene's: the scene goes on with the farm's
    pictures), and is not exchanged here.
    Returns (shots, unheld, not_taken):
      shots      {shot: dict(dir, frames, printed)}: the shots whose pictures in the film are prints, the folder
                 the index names, how many frames, and on how many of them the receipt says a graphic lies
      unheld     [[shot, frame, why]] of the frames whose print cannot be held as the lane's print of the farm's
                 picture: the print or its receipt is not there (or not in the run), the receipt names another
                 plate than the farm's picture as it lies now (the picture the proof read), or it says that
                 nothing was printed on the frame and names another picture than its plate
      not_taken  the shots the index names whose pictures the stage's links show to be the farm's own. A row of
                 such a shot whose print lies there with a receipt that names another plate than the farm's
                 picture as it lies now gets `plate_other` (the reason): the picture is not the one the lane
                 printed on, and the statement gives no verdict (the record's `prints_not_taken_other`).
    What is held of a print is what its receipt says of it, and that the file is the receipt's (receipts()). Where
    and how much a print changed its picture is NOT measured here: the lane verifies that once, when it prints."""
    run = Path(run)
    kept = _json(run / 'lanes' / 'kept.json')
    sid = sid or (lambda r: r['shot'])
    shots, unheld, not_taken = {}, [], []
    if not isinstance(kept, dict):
        return shots, unheld, not_taken
    by = {}
    for k, r in enumerate(rows):
        e = kept.get(sid(r))
        if isinstance(e, dict) and e.get('dir'):
            by.setdefault(r['shot'], []).append(k)
    for shot, ks in by.items():
        e = kept[sid(rows[ks[0]])]
        d = _within(run, e['dir'])
        if links is not None and all(links[k].endswith(os.sep + inside(run, rows[k]['path'])) for k in ks):
            not_taken.append(shot)
            # the film holds the farm's own pictures of this shot. Where the lane's print of one lies there with its receipt, the receipt
            # names the picture the lane printed on (`plate_sha256`): a farm picture that is not that plate is another picture than the
            # lane was shown, and is not held (None; by its digest, no clock is asked). Where the lane left no print or no receipt there
            # is nothing to hold the picture against, and the shot stands on the farm's receipts like a shot without a lane
            for k in ks if d else ():
                r = rows[k]
                p = Path(d) / Path(r['path']).name
                rec = _json(p.with_suffix('.json'))
                if p.is_file() and isinstance(rec, dict) and rec.get('plate_sha256') and (not os.path.isfile(r['path']) or rec['plate_sha256'] != digest(r['path'])):
                    r['plate_other'] = 'the receipt of the lane\'s print of it names another plate than the farm\'s picture'
            continue
        g = shots[shot] = dict(dir=str(e['dir']), frames=len(ks), printed=0)
        for k in ks:
            r = rows[k]
            r['plate'] = r['path']
            r['path'] = str(Path(d if d else str(e['dir'])) / Path(r['plate']).name)
            p = Path(r['path'])
            rec = _json(p.with_suffix('.json'))
            why = ('the folder of its print is not in the run' if d is None else
                   'its print is not there' if not p.is_file() or p.is_symlink() else
                   'its print has no receipt' if not isinstance(rec, dict) or not rec.get('sha256') or not rec.get('plate_sha256') else
                   'the receipt of its print names another plate than the farm\'s picture' if not os.path.isfile(r['plate']) or rec['plate_sha256'] != digest(r['plate']) else
                   'the receipt of its print says that nothing was printed on it and names another picture than its plate'
                   if rec.get('printed') is False and rec['sha256'] != rec['plate_sha256'] else None)
            if why:
                r['unheld'] = why
                unheld.append([shot, r['f'], why])
            else:
                r['print'] = dict(printed=rec.get('printed'), plate_sha256=rec['plate_sha256'])
                g['printed'] += rec.get('printed') is not False
    return shots, unheld, not_taken


def contract(run):
    """The shots the scene's contract names (RUN/hand/contracts.json, what the farm is planned from): [(id, frames)]
    in the contract's order. None where the run has no contract that names shots and their frames."""
    doc = _json(Path(run) / 'hand' / 'contracts.json')
    try:
        shots = [(str(s['id']), int(s['frames'])) for s in (doc or {}).get('shots') or []]
    except (AttributeError, KeyError, TypeError, ValueError):
        return None
    return shots or None


def against_contract(run):
    """The farm plan held against the scene's contract: the same shots in the same order, and of every shot the
    frames 1 to the number the contract gives it. scene_list() names the plan's pictures, so a plan that is short of
    the contract (or has more, or other shots) makes a film that is the plan's pictures to the bit and is not the
    declared film. Returns (shots, differs): shots as contract() gives them (None: nothing to hold the plan
    against), differs [(shot id, or None for the order, the difference as a sentence that names its place)]."""
    want = contract(run)
    if want is None:
        return None, []
    try:
        have = [(str(g['sid']), int(g['frames'])) for g in (_json(Path(run) / 'farm' / 'plan.json') or {}).get('groups') or []]
    except (AttributeError, KeyError, TypeError, ValueError):
        have = []
    out = []
    w, h = dict(want), dict(have)
    for name, lst in (('contract', want), ('farm plan', have)):
        for sid in sorted({a for a, _ in lst if [x for x, _ in lst].count(a) > 1}):
            out.append((sid, 'shot %s is named more than once in the %s' % (sid, name)))
    for sid, n in want:
        if sid not in h:
            out.append((sid, 'shot %s of the contract (frames 1 to %d) is not in the farm plan' % (sid, n)))
        elif h[sid] != n:
            a, b = min(h[sid], n) + 1, max(h[sid], n)
            out.append((sid, 'shot %s: the farm plan has its frames 1 to %d, the contract names 1 to %d (%s %s)' % (
                sid, h[sid], n, 'frame %d' % a if a == b else 'frames %d to %d' % (a, b), 'of the contract is not in the film' if h[sid] < n and a == b else
                'of the contract are not in the film' if h[sid] < n else 'is in the film and not in the contract' if a == b else 'are in the film and not in the contract')))
    for sid, n in have:
        if sid not in w:
            out.append((sid, 'shot %s of the farm plan (frames 1 to %d) is not in the contract' % (sid, n)))
    both = [a for a, _ in have if a in w], [a for a, _ in want if a in h]
    if both[0] != both[1] and len(set(both[0])) == len(both[0]) and len(set(both[1])) == len(both[1]):
        out.append((None, 'the farm plan has the shots in the order %s, the contract in the order %s' % (', '.join(both[0]), ', '.join(both[1]))))
    return want, out


def on_record(run):
    """A scene's own statement as its run holds it (RUN/film/masterframes.json, which after_film writes with the key
    on): dict(record, ok, what). It is read here and not made again; a run without one has record False and ok None."""
    doc = _json(Path(run) / 'film' / 'masterframes.json')
    if not isinstance(doc, dict) or 'ok' not in doc or doc['ok'] not in (True, False, None):
        return dict(record=False, ok=None, what='no statement on record')
    return dict(record=True, ok=doc['ok'], what=None if doc['ok'] is True else str(doc.get('what') or doc.get('says') or '')[:240])


def film_list(film, pool):
    """The same for a film of several scenes, from film/edl.json: [{clip, from, to, scene}] in film order; frame f of
    a clip is picture (place of its shot in the scene's farm plan) * 1000 + f of the scene's farm/out, the extra
    frames of a shot (f under 1 or over its length) included."""
    film, pool = Path(film), Path(pool)
    cut = _json(film / 'edl.json') or {}
    rows, bases = [], {}
    for p in cut.get('clips') or []:
        run, sid = pool / str(p['scene']), str(p['clip']).split('.', 1)[-1]
        if run not in bases:
            bases[run] = {g['sid']: (gi + 1) * 1000 for gi, g in enumerate((_json(run / 'farm' / 'plan.json') or {}).get('groups') or [])}
        if sid not in bases[run]:
            raise ValueError('the cut names %s, which the farm plan of %s does not have' % (p['clip'], run))
        for f in range(int(p['from']), int(p['to']) + 1):
            fid = bases[run][sid] + f
            rows.append(dict(shot=str(p['clip']), f=f, id=fid, path=str(run / 'farm' / 'out' / ('%04d.png' % fid))))
    if not rows or len(rows) != int(cut.get('frames') or 0):
        raise ValueError('%s names %s frames and lists %d' % (film / 'edl.json', cut.get('frames'), len(rows)))
    return rows


FARM_MOUNT = 'frames'                                          # the name drivers/proofrun.py plan() gives a run's farm/out in the proof's list


def inside(run, path):
    """The name a file has INSIDE a run: its path counted from the run's folder as it is written (no link is
    followed), 'farm/out/1001.png'. The film's list, the proof's list and the film stage's links are held against
    each other by these names and not by the place the run lies in: a run that was moved, copied, adopted or read
    from an archive holds the same pictures under the same names. A path that does not lie under the run has no
    name in it and keeps its real path."""
    path, run = os.path.abspath(str(path)), os.path.abspath(str(run))
    return os.path.relpath(path, run) if path.startswith(run + os.sep) else os.path.realpath(path)


def tested(run):
    """The pictures the proof of a scene read, by the name each has inside the run: {'farm/out/1001.png': (shot, f)};
    {} for a run without a proof. The proof's list (proof/SPEC.json) names a shot's farm pictures as a pattern under
    a mount, and that mount is the run's own farm/out as the run lay when the proof was handed out
    (drivers/proofrun.py plan(): it is named FARM_MOUNT there, and a shot's pictures are a pattern for the farm's
    frames only). The list holds that place as an absolute path; it is NOT held here: in a run that was moved or
    copied it names another folder, or none, and every picture the proof read would be called missing. A pattern
    under another mount (no list this tree writes has one) is not a picture of the farm and keeps its real path."""
    run = Path(run)
    spec = _json(run / 'proof' / 'SPEC.json') or {}
    mounts = {str(name): str(host) for host, name in (m for m in spec.get('mounts') or [] if isinstance(m, list) and len(m) == 2)}
    out = {}
    for s in spec.get('shots') or []:
        pic = s.get('pictures') or {}
        if not pic.get('pattern'):
            continue
        head, _, tail = str(pic['pattern']).partition('/')
        host = mounts.get(head)
        farm = head == FARM_MOUNT or (host is not None and Path(host).parts[-2:] == ('farm', 'out'))
        for f in pic.get('frames') or []:
            name = tail % (int(pic.get('offset') or 0) + int(f))
            out[os.path.join('farm', 'out', name) if farm else inside(run, os.path.join(host or str(run / head), name))] = (s.get('id'), int(f))
    return out


def proof_place(run):
    """The folder the proof's list names for the farm's pictures, where it is not this run's farm/out as it lies now
    (the run was moved or copied after its proof, or is read through another path); None otherwise. Said in the
    record, never judged: the pictures are held by their names inside the run (tested())."""
    run = Path(run)
    for m in (_json(run / 'proof' / 'SPEC.json') or {}).get('mounts') or []:
        if isinstance(m, list) and len(m) == 2 and str(m[1]) == FARM_MOUNT:
            return None if os.path.realpath(str(m[0])) == os.path.realpath(str(run / 'farm' / 'out')) else str(m[0])
    return None


def linked(root, seq, rows):
    """Are the pictures the film stage gave the encoder (the links of film/seq, in their order) the declared list?
    A link is read by where it points, and that place by its name: the link of picture k must point at a file whose
    path ends with the name row k has inside `root` (the run; the pool for a film of several scenes), and all links
    must point into one and the same folder. That folder is this run, or the folder the run lay in when the stage
    made them: a run that was moved or copied keeps links to its old place, whether that place still holds the
    pictures or not. Returns (True, False, or None where there are no links; that folder where it is not `root`)."""
    if not seq:
        return None, None
    if len(seq) != len(rows):
        return False, None
    root, froms = os.path.abspath(str(root)), set()
    for p, r in zip(seq, rows):
        name = os.sep + inside(root, r['path'])
        p = os.path.abspath(str(p))
        to = os.path.normpath(os.path.join(os.path.dirname(p), os.readlink(p))) if os.path.islink(p) else p
        if not to.endswith(name):
            return False, None
        froms.add(to[:-len(name)])
    if len(froms) != 1:
        return False, None
    frm = froms.pop()
    return True, None if os.path.realpath(frm) == os.path.realpath(root) else frm


def _frames(fs):
    """Frame numbers in words: 'frame 7', 'frames 3 to 5', 'frames 3 to 5, 9'."""
    fs, runs_ = sorted(set(int(f) for f in fs)), []
    for f in fs:
        if runs_ and runs_[-1][1] == f - 1:
            runs_[-1][1] = f
        else:
            runs_.append([f, f])
    return ('frame ' if len(fs) == 1 else 'frames ') + ', '.join(str(a) if a == b else '%d to %d' % (a, b) for a, b in runs_)


def against_proof(run, rows, read_by=None):
    """The declared list held against the proof's list (RUN/proof/SPEC.json, tested()): every picture of the farm
    that the proof read must be in the list. A film can be its list's pictures to the bit and lack a frame that was
    tested (a plan one frame short of what the proof was given). Returns (n, at, differs): how many pictures the
    proof read that the list does not have, [[shot, frame], ...] of them, and per shot (shot id, the sentence that
    names the frames). (0, [], []) for a run without a proof: there is then nothing to hold the list against."""
    read_by = tested(run) if read_by is None else read_by
    listed = {inside(run, r.get('plate') or r['path']) for r in rows}      # a print stands for the picture it was printed on (prints())
    at = sorted([str(sid), int(f)] for p, (sid, f) in read_by.items() if p not in listed)
    differs = []
    for sid in sorted({a for a, _ in at}):
        fs = [f for a, f in at if a == sid]
        differs.append((sid, 'shot %s: the proof read %s, which the film\'s list does not have' % (sid, _frames(fs))))
    return len(at), at, differs


def receipts(rows):
    """What the farm's own receipts say of the listed pictures, and whether the files are still those: adds `sha256`
    (of the file now) and `receipt` (what its receipt names, None without one) to every row; returns the identity of
    the whole list (SHA-256 over the pictures' SHA-256 in film order) and how many files are not as their receipt."""
    h, off = hashlib.sha256(), 0
    for r in rows:
        r['sha256'] = digest(r['path']) if not r.get('plate') or os.path.isfile(r['path']) else None      # (a print that is not there: prints() names it, and no master is read)
        r['receipt'] = (_json(Path(r['path']).with_suffix('.json')) or {}).get('sha256')
        off += not r.get('unheld') and r['receipt'] not in (None, r['sha256'])
        h.update(str(r['sha256']).encode())
        if r.get('plate'):                                       # a print: the farm's picture under it, for the shot's own identity (shots_of)
            r['plate_now'] = digest(r['plate']) if os.path.isfile(r['plate']) else None
    return h.hexdigest(), off


def shots_of(rows, read_by=None, since=None, run=None):
    """The listed pictures per shot, in film order: [{result 'frames:<sid>', shot, is, frames, first, last, tested,
    as_receipts, changed}]. `is` is the identity the dependency records give a shot's frames (the SHA-256 of
    [[picture id, sha256], ...] as compact JSON), here of the files as they are now: equal to the record's where the
    files are as their receipts and the list holds the shot's own frames only. tested: how many the proof named
    (read_by: tested(run), by the pictures' names inside `run`).
    changed: how many files are newer than `since` (the time the proof was handed out), so not surely what it read.
    rows must have been through receipts()."""
    out, at = [], {}
    for k, r in enumerate(rows, 1):
        sid = str(r['shot'])
        if sid not in at:
            at[sid] = dict(result='frames:' + sid.split('.', 1)[-1], shot=sid, frames=0, first=k, last=k, tested=0, as_receipts=True, changed=0, _ids=[])
            out.append(at[sid])
        g = at[sid]
        g['frames'] += 1
        g['last'] = k
        farm = r.get('plate') or r['path']                       # the farm's picture of this place: the row's own, or the one a print was printed on
        g['_ids'].append([r['id'], r['plate_now'] if r.get('plate') else r['sha256']])      # `is` stays the identity of the FARM's frames
        g['tested'] += bool(read_by) and inside(run, farm) in read_by
        g['as_receipts'] = g['as_receipts'] and (bool(r.get('unheld')) or r.get('receipt') == r['sha256'])      # (a print that is not held: said by prints(), not here)
        g['changed'] += since is not None and os.path.isfile(farm) and os.path.getmtime(farm) > since
        if r.get('plate'):
            g['prints'] = g.get('prints', 0) + 1
    for g in out:
        g['is'] = hashlib.sha256(json.dumps(g.pop('_ids'), sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        g['tested'], g['changed'] = int(g['tested']), int(g['changed'])
    return out


# ---------------------------------------------------------------- the pictures as they stood at the hand-out
def handed_out(run):
    """Was the proof's list of this run handed out? The condition under which drivers/proofrun.py begin() keeps a
    list when a scene is started again: the task's journal is there and the list names its mounts."""
    run = Path(run)
    old = _json(run / 'proof' / 'SPEC.json')
    return (run / 'tasks' / (PROOF_TASK + '.json')).exists() and isinstance(old, dict) and old.get('mounts') is not None


def _names(rows):
    """The identity of a list of pictures by their NAMES alone, in film order (not by what the files hold)."""
    return hashlib.sha256(json.dumps([str(n) for n in rows], separators=(',', ':')).encode()).hexdigest()


def record_pictures(run, cfg, log=print):
    """config `master_frames` (off by default: nothing is read and nothing is written without it). The digest of
    every picture of the scene's list as it lies in farm/out when the stage FIRST reaches the line before the
    proof's hand-out (sched.py, directly before proofrun.begin; whether the run has a proof or not), written to
    RUN/film/masterframes_pictures.json: {at, frames, list, pictures: {'farm/out/1001.png': sha256}}; `list` is
    the identity of the names in film order, never taken for the pictures'. The record is the stage's word about
    what was handed, not the proof's about what it read.
    It is written ONCE. Where it is there (the scene was started again) it is read and nothing is written. Where
    it is not there and the proof's list was already handed out (handed_out), or the film stage has ended, none
    is made: nothing recorded what was handed, a record made now would be of another moment, and the statement of
    such a run gives no verdict. A redo that takes the film away takes the record with it (it lies in RUN/film),
    and the next pass writes a new one.
    Returns the record (the one found or the one written), None where there is none."""
    if not on(cfg):
        return None
    run = Path(run)
    at = run / 'film' / HANDED
    if at.exists():
        old = _json(at)
        log('master frames: the record of the pictures as they stood at the hand-out is there (%s): kept as it is' % at)
        return old if isinstance(old, dict) else None
    if handed_out(run) or (run / 'stage' / '7-film.json').exists():
        log('master frames: no record of the pictures as they stood at the hand-out, and %s: none is made now' % (
            'the proof\'s list was handed out before' if handed_out(run) else 'the film stage has ended'))
        return None
    rows = scene_list(run)
    names = [inside(run, r['path']) for r in rows]
    rec = dict(at=time.time(), frames=len(rows), list=_names(names), pictures={n: digest(r['path']) for n, r in zip(names, rows)})
    at.parent.mkdir(exist_ok=True)
    tmp = at.with_name(at.name + '.part')
    tmp.write_text(json.dumps(rec, indent=1) + '\n')
    os.replace(tmp, at)
    log('master frames: the pictures as they stand before the hand-out are on record (%d, %s)' % (len(rows), at))
    return rec


def _when(t):
    return time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(float(t)))


def held_pictures(run, rows):
    """The listed pictures as they lie now, held against the record of them (record_pictures). The farm's picture
    of a place is the row's own, or the one a print was printed on (`plate`); rows must have been through
    receipts(). Each picture is held by its digest: the files' times are not asked. Returns
      record        is there a record that can be read
      at, frames    of the record
      same          how many listed pictures are the recorded ones
      differ        [[shot, f], ...] of those that are not (the first 200; differ_n: how many)
      not_recorded  [[shot, f], ...] of listed pictures the record does not name (the first 200; not_recorded_n)
      look          what farm/look.json says of an order that changed farm/out after the record was written (the
                    look applied, by hand or by a later start; the farm's own pictures put back), None where it
                    has no such word; `look_kind` ('applied', 'applied by hand', 'taken off') and `look_at`, its time."""
    run = Path(run)
    rec = _json(run / 'film' / HANDED)
    pics = rec.get('pictures') if isinstance(rec, dict) else None
    try:
        at = float(rec.get('at'))
    except (AttributeError, TypeError, ValueError):
        at = None
    if not isinstance(pics, dict) or at is None:
        return dict(record=False)
    same, differ, missing = 0, [], []
    for r in rows:
        farm = r.get('plate') or r['path']
        was, now = pics.get(inside(run, farm)), r.get('plate_now') if r.get('plate') else r.get('sha256')
        if was is None:
            missing.append([str(r['shot']), int(r['f'])])
        elif was != now:
            differ.append([str(r['shot']), int(r['f'])])
        else:
            same += 1
    look, word, kind, look_at = _json(run / 'farm' / 'look.json') or {}, None, None, None
    try:
        if look.get('state') == 'restored' and float(look.get('restored_at') or 0) > at:
            look_at, kind = float(look['restored_at']), 'taken off'
            word = 'farm/look.json says the look was taken off and the farm\'s own pictures were put back (restore, %s of them) at %s, after the record' % (
                look.get('restored'), _when(look_at))
        elif look.get('state') == 'applied' and float(look.get('at') or 0) > at:
            look_at, kind = float(look['at']), 'applied by hand' if look.get('task') == 'by hand' else 'applied'
            word = 'farm/look.json says the look was %s at %s, after the record' % (kind, _when(look_at))
    except (AttributeError, TypeError, ValueError):
        word, kind, look_at = None, None, None
    return dict(record=True, at=at, frames=rec.get('frames'), same=same, differ=differ[:200], differ_n=len(differ), not_recorded=missing[:200],
                not_recorded_n=len(missing), look=word, look_kind=kind, look_at=look_at)


def _by_shots(at):
    """[[shot, f], ...] in words, shot by shot: 'shot S1 frames 3 to 5; shot S2 frame 2'."""
    shots = []
    for sid, _ in at:
        if sid not in shots:
            shots.append(sid)
    return '; '.join('shot %s %s' % (sid, _frames([f for a, f in at if a == sid])) for sid in shots)


def _as_handed(lst):
    """What the record of the pictures as they stood at the hand-out (lst['handed'], held_pictures) makes of a
    scene's statement: (why, unsure, word, short).
      why     the reason for False: listed pictures that are not the recorded ones, with the frames, what
              farm/look.json says of an order after the record, and, where the run has a proof, when its list was
              handed out against that order (by the list's own time, named as that); '' where there is none
      unsure  the reason for no verdict: a run with a proof and no record ("nothing recorded what was handed"),
              or a record that does not name every listed picture; '' where there is none
      word    what a statement that holds says of the record ('' where the run has neither a proof nor a record): that
              each listed picture is the one the record names, as the record lies, and that the record is not held
      short   the delivery's line for why or unsure.
    This is the ONE place where the record decides anything. A second source of digests (what the proof itself
    read; not built) gets its own entry in rec['list'] and its own function of this shape, and _statement joins
    the reasons of each (its `sources`): what this one decides does not change by it."""
    hd = lst.get('handed') or {}
    proof = bool(lst.get('proof'))
    line = 'the proof\'s hand-out' if proof else 'the line where a proof is handed out (this run has none)'
    if not hd.get('record'):
        if not proof:
            return '', '', '', ''
        return '', ('nothing recorded what was handed: the run has no record of its pictures as they stood at the proof\'s hand-out (film/%s; a run made '
                    'before that record was kept, or the key set after the hand-out): the listed pictures are the files as they lie now, each as its '
                    'receipt, and whether they are the pictures the proof was handed is NOT SHOWN' % HANDED), '', (
                    'nothing recorded which pictures the proof was handed: whether the film is of those pictures was not shown')
    if hd.get('differ_n'):
        n, cut = hd['differ_n'], hd['differ_n'] > len(hd['differ'])
        why = '%d of the %d listed pictures %s not the %s recorded when the stage first reached %s (film/%s, %s): %s%s' % (
            n, lst.get('frames'), 'is' if n == 1 else 'are', 'picture' if n == 1 else 'pictures', line, HANDED, _when(hd['at']), _by_shots(hd['differ']),
            ' (the first %d named)' % len(hd['differ']) if cut else '')
        if hd.get('look'):
            why += '; ' + hd['look']
            if proof and lst.get('proof_at') is not None:
                why += ('; the proof\'s list (proof/SPEC.json) carries the time %s, %s that order: %s' % (
                    _when(lst['proof_at']), 'before' if lst['proof_at'] < hd['look_at'] else 'after',
                    'the proof was handed the pictures as recorded, and the film is of the pictures as that order left them (the order\'s doing, not a '
                    'fault of the film\'s encode)' if lst['proof_at'] < hd['look_at'] else 'which pictures the proof was handed is not recorded'))
        return why, '', '', 'pictures of the list are not those recorded at %s' % ('the proof\'s hand-out' if proof else 'the line before the film') + (
            ' (the look was %s after it)' % hd.get('look_kind') if hd.get('look') else '')
    if hd.get('not_recorded_n'):
        return '', ('the record of the pictures as they stood at %s (film/%s) does not name %d of the %d listed pictures (%s): it is not the '
                    'record of this list, and whether the listed pictures are those that stood there is NOT SHOWN' % (
                        line, HANDED, hd['not_recorded_n'], lst.get('frames'), _by_shots(hd['not_recorded']))), '', (
                    'the record of the pictures before the film is not of this list: whether the film is of the pictures that stood there was not shown')
    # what a True rests on is the record AS IT LIES (the file is held against nothing: a record written again, or made anew after it was
    # taken away in a run without a proof, is read like the first one), so the word names the record and says so
    return '', '', ('every listed picture is the picture the run\'s record names (film/%s, as it lies; %d, each by its digest): the record is the stage\'s '
                    'word of the pictures as they stood before %s, and it is itself held against nothing' % (HANDED, hd.get('same') or 0, line)), ''


# ---------------------------------------------------------------- pictures in and out of ffmpeg
def _stream(cmd, w, h):
    """The frames a command writes as raw yuv420p: (Y, U and V together) as uint8 arrays, one after the other."""
    n = w * h
    with tempfile.TemporaryFile() as err:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=err, bufsize=1 << 22)
        whole = False
        try:
            while True:
                buf = p.stdout.read(n * 3 // 2)
                if len(buf) < n * 3 // 2:
                    whole = True
                    break
                a = np.frombuffer(buf, np.uint8)
                yield a[:n].reshape(h, w), a[n:]
        finally:
            if not whole:                                        # the reader stopped before the end: so does the writer
                p.kill()
            p.stdout.close()
            rc = p.wait()
            if whole and rc:
                err.seek(0)
                raise RuntimeError('ffmpeg ended with %s: %s' % (rc, err.read()[-300:].decode(errors='replace')))


def decoded(ff, path, w, h):
    """The pictures of a file as it holds them (none made twice, none left out to keep a rate)."""
    return _stream([_ff(ff), '-nostdin', '-v', 'error', '-i', str(path), '-map', '0:v:0', '-fps_mode', 'passthrough',
                    '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-'], w, h)


def meant(ff, pattern, w, h, fade=None, width=None):
    """The pictures the encoder was given: the numbered files through master.picture_filter, without the codec."""
    import master
    return _stream([_ff(ff), '-nostdin', '-v', 'error', '-framerate', str(FPS), '-i', str(pattern), '-vf', master.picture_filter(fade, width),
                    '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-'], w, h)


def times(ff, path):
    """When the pictures of a file play: (seconds of every picture in the order they are shown, problems)."""
    p = subprocess.run([_ff(ff), '-nostdin', '-v', 'error', '-i', str(path), '-map', '0:v:0', '-c', 'copy', '-f', 'framecrc', '-'],
                       capture_output=True, text=True, timeout=1800)
    num = den = None
    pts = []
    for line in p.stdout.splitlines():
        if line.startswith('#tb'):
            num, den = (int(x) for x in line.split(':')[1].strip().split('/'))
        elif line and not line.startswith('#'):
            pts.append(int(line.split(',')[2]))
    if p.returncode or not pts or not den:
        return [], ['the picture stream could not be read: ' + p.stderr[-200:].strip()]
    pts.sort()
    bad = []
    twice = sum(1 for a, b in zip(pts, pts[1:]) if a == b)
    if twice:
        bad.append('%d pictures share their time with another' % twice)
    off = [k for k, t in enumerate(pts) if t * num * FPS != k * den]
    if off:
        bad.append('%d pictures are not at k / %d s (the first: picture %d at %.5f s)' % (len(off), FPS, off[0] + 1, pts[off[0]] * num / den))
    return [t * num / den for t in pts], bad


def _links(rows, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for i, r in enumerate(rows, 1):
        os.symlink(os.path.realpath(r['path'] if isinstance(r, dict) else r), folder / ('%06d.png' % i))
    return folder / '%06d.png'


def shown(ff, path):
    """The pictures of a file as ffmpeg's defaults give them (as a player that honours the file gives them): its
    edit list, its display matrix and its cropping applied, every picture decoded. Returns dict(sha256, pictures,
    size): the SHA-256 over the rows of `-f framehash` (each picture's time, its size and the hash of its pixels,
    under the stream's dimensions, time base and sample aspect), how many pictures, [w, h]. Two files with the same
    packets that are shown alike have the same value: the decoder is the same and gives the same pixels. sha256
    None where the file could not be decoded."""
    try:
        p = subprocess.run([_ff(ff), '-nostdin', '-v', 'error', '-i', str(path), '-map', '0:v:0', '-fps_mode', 'passthrough', '-f', 'framehash', '-hash', 'sha256', '-'],
                           capture_output=True, text=True, timeout=3600)
    except (OSError, subprocess.SubprocessError):
        return dict(sha256=None, pictures=0, size=None)
    lines = [x for x in p.stdout.splitlines() if x.strip()]
    rows = [x for x in lines if not x.startswith('#')]
    m = re.search(r'^#dimensions \d+: (\d+)x(\d+)', p.stdout, re.M)
    size = [int(m.group(1)), int(m.group(2))] if m else None
    if p.returncode or not rows:
        return dict(sha256=None, pictures=len(rows), size=size)
    head = [x for x in lines if x.startswith(('#tb ', '#sar ', '#dimensions '))]
    return dict(sha256=hashlib.sha256('\n'.join(head + rows).encode()).hexdigest(), pictures=len(rows), size=size)


HOLDERS = ('moov', 'trak', 'edts', 'mdia', 'minf', 'dinf', 'stbl')      # boxes of a file's index that hold boxes
PACKETS = ('stts', 'ctts', 'stss', 'stsc', 'stsz', 'stz2', 'stco', 'co64', 'sdtp', 'sbgp', 'sgpd', 'btrt')      # where the packets lie, how large, how fast: the packets hold that
PADDING = ('free', 'skip', 'wide')


def _kind(b):
    """The four letters of a box's kind, as text that can be printed."""
    return re.sub(r'[^!-~]', '?', b.decode('latin-1'))


def _boxes(b, a, end):
    """(kind, start of its content, its end) of every box between a and end of the bytes b of an ISO media file."""
    while a + 8 <= end:
        size, kind = struct.unpack('>I4s', b[a:a + 8])
        head = 8
        if size == 1:
            size, head = struct.unpack('>Q', b[a + 8:a + 16])[0], 16
        elif size == 0:
            size = end - a
        if size < head or a + size > end:
            raise ValueError('a box of %d bytes at %d' % (size, a))
        yield _kind(kind), a + head, a + size
        a += size


def _matrix(b):
    """The nine numbers of a header's matrix (a b u / c d v / x y w), as numbers: 1 0 0 / 0 1 0 / 0 0 1 changes nothing."""
    v = struct.unpack('>9i', b)
    return [round(x / (1073741824.0 if i % 3 == 2 else 65536.0), 6) for i, x in enumerate(v)]


def _ticks(b):
    """A length as a header states it, in its own ticks; None where the header says that it is not known (all ones)."""
    v = int.from_bytes(b, 'big')
    return None if v == (1 << 8 * len(b)) - 1 else v


# the fields of the fixed part of a picture's sample entry, with the words the sentence has for each
ENTRY_FIELDS = (('size', 'its size'), ('resolution', 'its resolution'), ('depth', 'its depth'), ('encoder', 'the encoder\'s name'), ('frames', 'its pictures a sample'),
                ('data_reference', 'its data reference'), ('other', 'its bytes that name nothing'))


def _fields(b):
    """The fixed part of a picture's sample entry (78 bytes), field by field: the size, the resolution, the depth, the
    name its encoder wrote of itself (another build of the encoder writes another), how many pictures a sample holds,
    the data reference, and the bytes that name nothing (with what stands behind the name), as hex."""
    if len(b) < 78:
        return None
    n = min(b[42], 31)
    num = lambda x: int.from_bytes(x, 'big')
    return dict(size=[num(b[24:26]), num(b[26:28])], resolution=[num(b[28:32]) / 65536.0, num(b[32:36]) / 65536.0], depth=num(b[74:76]),
                encoder=re.sub(r'[^ -~]', '?', b[43:43 + n].decode('latin-1')), frames=num(b[40:42]), data_reference=num(b[6:8]),
                other=(b[0:6] + b[8:24] + b[36:40] + b[76:78]).hex() + '|' + b[43 + n:74].rstrip(b'\x00').hex())


def _track(b, a, end, path, out):
    """The boxes of a picture track between a and end, into out (index())."""
    for kind, c, e in _boxes(b, a, end):
        here = path + kind
        out['boxes'].append(here)
        if kind in HOLDERS:
            _track(b, c, e, here + '/', out)
        elif kind == 'tkhd':
            o = c + (36 if b[c] == 1 else 24)
            flags = int.from_bytes(b[c + 1:c + 4], 'big')
            out['track'] = dict(enabled=bool(flags & 1), in_movie=bool(flags & 2), matrix=_matrix(b[o + 16:o + 52]),
                                width=struct.unpack('>I', b[o + 52:o + 56])[0] / 65536.0, height=struct.unpack('>I', b[o + 56:o + 60])[0] / 65536.0)
            out['_ticks']['track'] = _ticks(b[o - 8:o] if b[c] == 1 else b[o - 4:o])
        elif kind == 'mdhd':
            o = c + (20 if b[c] == 1 else 12)                    # the media's own time scale, then its length
            out['_ticks'].update(scale=struct.unpack('>I', b[o:o + 4])[0], media=_ticks(b[o + 4:o + 12] if b[c] == 1 else b[o + 4:o + 8]))
        elif kind == 'stts':
            n = struct.unpack('>I', b[c + 4:c + 8])[0]
            if c + 8 + n * 8 > e:
                raise ValueError('a time table of %d entries in %d bytes' % (n, e - c))
            out['_ticks']['samples'] = sum(a_ * d_ for a_, d_ in (struct.unpack('>II', b[c + 8 + i * 8:c + 16 + i * 8]) for i in range(n)))
        elif kind == 'stsc':
            n = struct.unpack('>I', b[c + 4:c + 8])[0]
            if c + 8 + n * 12 > e:
                raise ValueError('a chunk table of %d entries in %d bytes' % (n, e - c))
            out['entry_used'] = sorted({struct.unpack('>I', b[c + 16 + i * 12:c + 20 + i * 12])[0] for i in range(n)})
        elif kind == 'elst':
            n = struct.unpack('>I', b[c + 4:c + 8])[0]
            step, form = (20, '>Qqhh') if b[c] == 1 else (12, '>Iihh')
            if c + 8 + n * step > e:
                raise ValueError('an edit list of %d entries in %d bytes' % (n, e - c))
            out['edits'] = [list(struct.unpack(form, b[c + 8 + i * step:c + 8 + (i + 1) * step])) for i in range(n)]
        elif kind == 'stsd':
            out['_entries'] = []
            for k2, c2, e2 in _boxes(b, c + 8, e):               # EVERY sample entry: 78 bytes of a picture's entry, then boxes
                inner = [(k3, hashlib.sha256(b[c3:e3]).hexdigest()[:16]) for k3, c3, e3 in _boxes(b, c2 + 78, e2)]
                out['_entries'].append((dict(kind=k2, fixed=b[c2:c2 + 78].hex(), fields=_fields(b[c2:c2 + 78]), boxes=[[k3, d] for k3, d in inner if k3 not in PACKETS]),
                                        ['%s/%s/%s' % (here, k2, k3) for k3, _ in inner]))
            out['entries'] = dict(said=struct.unpack('>I', b[c + 4:c + 8])[0], found=len(out['_entries']),
                                  holds=['%s [%s]' % (x['kind'], ', '.join(k3 for k3, _ in x['boxes'])) for x, _ in out['_entries']])


def index(path):
    """What the index of a file (ISO base media: mp4) says of presenting its first picture track, read from the
    file's own bytes whether or not a reader applies it. None where the file has no such index that can be read,
    else dict:
      top       the kinds of box the file is made of (padding aside)
      movie     the kinds of box in the movie beside its tracks; time scale, rate and matrix of the movie header
      tracks    the kind of every track in order (`vide` a picture track, `soun` a sound)
      track     the first picture track's header: enabled, in the movie, matrix, width, height
      edits     its edit list: [[duration in the movie's time scale, media time, rate, rate's fraction], ...] (None: none)
      entry     its sample entry: kind, the fixed part (whole as hex, and field by field: _fields()) and each box in it,
                by digest
                (the bit rate's box aside). The entry the track's chunks USE (the one `stsc` names in every row);
                the first where they name none, more than one, or one that is not there
      entries   how many sample entries the track says it has (`said`) and holds (`found`), and what each holds
      entry_used  the entries the chunks name, in order ([1] in a plain file; None: no chunk table)
      lengths   seconds: what the movie, track and media header state as the length (None: not stated) and what
                the samples hold (`samples`: the sum of the time table `stts`, None without one); `tick`: one
                tick of the movie's scale and one of the media's, the file's own rounding (tells() never
                takes more of it than LENGTH_PART of one picture at the rate the stage's encoder is told);
                `scales`: the ticks a second each header's length is counted in (the movie's for the movie
                and the track header, the media's for the media header), for the sentence
      boxes     every box of the track by its path, the boxes of that sample entry among them."""
    try:
        with open(path, 'rb') as fh:
            size, at, top, moov = os.fstat(fh.fileno()).st_size, 0, [], None
            while at + 8 <= size:
                fh.seek(at)
                n, kind = struct.unpack('>I4s', fh.read(8))
                head = 8
                if n == 1:
                    n, head = struct.unpack('>Q', fh.read(8))[0], 16
                elif n == 0:
                    n = size - at
                if n < head or at + n > size:
                    return None
                top.append(_kind(kind))
                if kind == b'moov' and moov is None:
                    moov = fh.read(n - head)
                at += n
        if moov is None or at != size:
            return None
        out = dict(top=sorted(k for k in top if k not in PADDING), movie=dict(boxes=[], scale=None, rate=None, matrix=None), tracks=[], track=None, edits=None, entry=None,
                   entries=None, entry_used=None, lengths=None, boxes=[], _ticks={}, _entries=[])
        traks = []
        for kind, c, e in _boxes(moov, 0, len(moov)):
            if kind == 'trak':
                kinds = [moov[c3 + 8:c3 + 12].decode('latin-1') for k2, c2, e2 in _boxes(moov, c, e) if k2 == 'mdia' for k3, c3, e3 in _boxes(moov, c2, e2) if k3 == 'hdlr']
                out['tracks'].append(kinds[0] if kinds else '?')
                traks.append((c, e))
                continue
            out['movie']['boxes'].append(kind)
            if kind == 'mvhd':
                o = c + (32 if moov[c] == 1 else 20)
                out['movie'].update(scale=struct.unpack('>I', moov[o - 8:o - 4] if moov[c] != 1 else moov[o - 12:o - 8])[0],
                                    rate=struct.unpack('>i', moov[o:o + 4])[0] / 65536.0, matrix=_matrix(moov[o + 16:o + 52]))
                out['_ticks']['movie'] = _ticks(moov[o - 8:o] if moov[c] == 1 else moov[o - 4:o])
        if 'vide' not in out['tracks']:
            return None
        _track(moov, *traks[out['tracks'].index('vide')], '', out)
        every, used, t = out.pop('_entries'), out['entry_used'], out.pop('_ticks')
        if every:                                                # the entry that is read: the one the chunks use
            out['entry'], paths = every[used[0] - 1 if used and len(used) == 1 and 1 <= used[0] <= len(every) else 0]
            out['boxes'] += paths
        ms, ts = float(out['movie']['scale'] or 0), float(t.get('scale') or 0)
        sec = lambda v, scale: None if v is None or not scale else v / scale
        out['lengths'] = dict(movie=sec(t.get('movie'), ms), track=sec(t.get('track'), ms), media=sec(t.get('media'), ts), samples=sec(t.get('samples'), ts),
                              tick=(1 / ms if ms else 0.0) + (1 / ts if ts else 0.0), scales=dict(movie=int(ms), track=int(ms), media=int(ts)))
        return out
    except (OSError, ValueError, struct.error, IndexError):
        return None


def _more(a, b):
    """The members of a that b does not have (as often as a has them more)."""
    b, out = list(b), []
    for x in a:
        if x in b:
            b.remove(x)
        else:
            out.append(x)
    return out


def tells(mine, plain):
    """What the index of a master (index()) says of presenting its pictures that the index of the stage's own encode
    of the same pictures does not: a list of sentences, [] where it says nothing else."""
    out = []

    def mat(m):
        return ' / '.join(' '.join('%g' % v for v in m[i:i + 3]) for i in (0, 3, 6))
    more = _more(mine['top'], plain['top'])
    if more:
        out.append('boxes in the file beside the film that the encode does not write: ' + ', '.join(more))
    more = _more(mine['movie']['boxes'], plain['movie']['boxes'])
    if more:
        out.append('boxes in the movie that the encode does not write: ' + ', '.join(more))
    if mine['tracks'].count('vide') != plain['tracks'].count('vide'):
        out.append('%d picture tracks' % mine['tracks'].count('vide'))
    more = sorted(set(k for k in mine['tracks'] if k not in ('vide', 'soun') and k not in plain['tracks']))
    if more:
        out.append('a track that is neither picture nor sound: ' + ', '.join(more))
    a, b = mine['movie'], plain['movie']
    if (a['rate'], a['matrix']) != (b['rate'], b['matrix']):
        out.append('the movie header: rate %g, matrix %s (the encode\'s: rate %g, matrix %s)' % (a['rate'] or 0, mat(a['matrix'] or [0] * 9), b['rate'] or 0, mat(b['matrix'] or [0] * 9)))
    a, b = mine['track'] or {}, plain['track'] or {}
    if a.get('matrix') != b.get('matrix'):
        out.append('the track header\'s matrix: %s (the encode\'s: %s)' % (mat(a.get('matrix') or [0] * 9), mat(b.get('matrix') or [0] * 9)))
    if (a.get('width'), a.get('height')) != (b.get('width'), b.get('height')):
        out.append('the track header\'s size: %g x %g (the encode\'s: %g x %g)' % (a.get('width') or 0, a.get('height') or 0, b.get('width') or 0, b.get('height') or 0))
    if (a.get('enabled'), a.get('in_movie')) != (b.get('enabled'), b.get('in_movie')):
        out.append('the track header: enabled %s, in the movie %s (the encode\'s: %s, %s)' % (a.get('enabled'), a.get('in_movie'), b.get('enabled'), b.get('in_movie')))
    ta, tb = float(mine['movie']['scale'] or 1), float(plain['movie']['scale'] or 1)
    # the most a rounding may be, whatever scale a file states: a part of ONE picture at the rate the stage's own encoder is TOLD (master.FPS,
    # which master.encode() hands to it as `-framerate`). Read from no file: a file that states one tick a second buys no second by it
    import master
    most = LENGTH_PART / float(master.FPS)

    def cuts(e, t):
        return 'none' if e is None else ', '.join('%.3f s from %d%s' % (x[0] / t, x[1], '' if (x[2], x[3]) == (1, 0) else ' at rate %g' % (x[2] + x[3] / 65536.0)) for x in e) or 'empty'
    # a duration is in the movie's own time scale, which the muxer takes from the tracks it has (with a sound, the sound's rate): the same
    # edit is the same seconds, to a tick of the coarser scale
    if (mine['edits'] is None) != (plain['edits'] is None) or (mine['edits'] is not None and (len(mine['edits']) != len(plain['edits']) or any(
            x[1:] != y[1:] or abs(x[0] / ta - y[0] / tb) > min(max(1 / ta, 1 / tb), most) for x, y in zip(mine['edits'], plain['edits'])))):
        out.append('the edit list: %s (the encode\'s: %s)' % (cuts(mine['edits'], ta), cuts(plain['edits'], tb)))
    a, b = mine.get('entries') or {}, plain.get('entries') or {}
    if (a.get('said'), a.get('found')) != (b.get('said'), b.get('found')):
        out.append('%s in the picture track (the encode\'s: %s): %s' % (
            '%s sample entries' % a.get('found') if a.get('said') == a.get('found') else 'a count of %s sample entries and %s of them' % (a.get('said'), a.get('found')),
            b.get('found'), '; '.join(a.get('holds') or []) or 'none'))
    if mine.get('entry_used') != plain.get('entry_used'):
        words = lambda u: 'none (the track has no chunk table)' if u is None else 'none' if not u else ', '.join(str(k) for k in u)
        out.append('the chunks of the picture track use sample entry %s (the encode\'s: %s)' % (words(mine.get('entry_used')), words(plain.get('entry_used'))))
    a, b = mine.get('lengths') or {}, plain.get('lengths') or {}

    def room(l):                                                 # the file's own rounding, and never more than the part of a picture
        return min(l.get('tick', 0.0), most)

    def short(l, h):                                             # the header says less than the samples hold, by more than its rounding
        return l.get(h) is not None and l.get('samples') is not None and l[h] < l['samples'] - room(l) - 1e-9

    def long(l, h):                                              # ... or more: the picture track's own headers (a movie is lawfully longer than its pictures where its sound is)
        return h != 'movie' and l.get(h) is not None and l.get('samples') is not None and l[h] > l['samples'] + room(l) + 1e-9

    def by(l, h):                                                # the difference in the header's OWN ticks, with its scale: two lengths that print alike tell a reader nothing
        scale = (l.get('scales') or {}).get(h)
        if not scale:
            return ''
        d = (l[h] - l['samples']) * scale
        return ' (%s of %s ticks a second %s)' % (format(abs(d), ',.12g'), format(scale, ',d'), 'short' if d < 0 else 'more')
    for h in ('movie', 'track', 'media'):
        if (short(a, h) and not short(b, h)) or (long(a, h) and not long(b, h)):
            out.append('the %s header says a length of %.3f s, the samples of the picture track hold %.3f s%s' % (h, a[h], a['samples'], by(a, h)))
        elif a and a.get(h) is None and b.get(h) is not None:
            out.append('the %s header states no length (the encode\'s: %.3f s)' % (h, b[h]))
    a, b = mine['entry'] or {}, plain['entry'] or {}
    if (a.get('kind'), a.get('fixed')) != (b.get('kind'), b.get('fixed')):
        fa, fb = a.get('fields') or {}, b.get('fields') or {}     # field by field: the sentence names what differs and nothing that is equal
        show = dict(size=lambda v: '%s x %s' % tuple(v), resolution=lambda v: '%g x %g' % tuple(v), encoder=lambda v: '"%s"' % v)
        said = ['its kind'] if a.get('kind') != b.get('kind') else []
        for k, word in ENTRY_FIELDS:
            if fa.get(k) != fb.get(k):
                said.append('%s %s (the encode\'s: %s)' % (word, *('none' if f.get(k) is None else show.get(k, str)(f[k]) for f in (fa, fb))))
        out.append('the sample entry %s is not the encode\'s %s: %s' % (a.get('kind'), b.get('kind'), '; '.join(said) or 'its fixed part'))
    theirs = dict((k, d) for k, d in b.get('boxes') or [])
    for k, d in a.get('boxes') or []:
        if k in theirs and theirs[k] != d:
            out.append('the box `%s` of the sample entry is not the encode\'s' % k)
    more = _more([x for x in mine['boxes'] if x.rsplit('/', 1)[-1] not in PACKETS], plain['boxes'])
    if more:
        out.append('boxes in the picture track that the encode does not write: ' + ', '.join(more))
    return out


def presentation(ff, path, base):
    """Is the presentation of the file the plain one? Read beside equal packets, like against like with fresh() `base`
    (the stage's own encode of the declared pictures). Returns dict(shown, encode, same, index, more, problem):
    `same` whether the file decoded as ffmpeg's defaults read it is that encode decoded so (None: the encode is not
    at hand, or does not decode); `more` what the file's index tells of showing its pictures that the encode's does not
    (tells(), or that it could not be read); `problem` the sentence where the decode is not the encode's."""
    if 'shown' not in base:                                      # the encode decoded so, once for every file held against it
        base['shown'] = shown(ff, base['file']) if base.get('file') and Path(base['file']).is_file() else None
    plain, mine = base['shown'], shown(ff, path)
    idx, theirs = index(path), base.get('index')
    more = ['its index could not be read'] if idx is None else ['the index of the encode it was held against could not be read'] if theirs is None else tells(idx, theirs)
    same = None if plain is None or plain['sha256'] is None else bool(mine['sha256'] and mine['sha256'] == plain['sha256'])
    problem = None
    if mine['sha256'] is None:
        problem = 'the file could not be decoded as ffmpeg\'s defaults read it'
    elif same is None:
        more.append('the encode it was held against could not be decoded beside it')
    elif not same:
        what = ['%s pictures of %s' % (v['pictures'], ' x '.join(str(x) for x in v['size'] or ['?'])) for v in (mine, plain)]
        problem = ('as ffmpeg\'s defaults show the file it is not the declared film: %s, where the stage\'s own encode of the declared pictures gives %s%s%s'
                   % (what[0], what[1], '' if what[0] != what[1] else ' (other pixels or other times)', '; the file tells: ' + '; '.join(more[:4]) if more else ''))
    return dict(shown=mine, encode=plain, same=same, index=idx, more=more, problem=problem)


def encoder(path):
    """What the picture's encoder wrote of itself into a file (x264 does, in its first picture): dict(text, threads,
    crf), or {} where it wrote nothing."""
    with open(path, 'rb') as f:
        m = re.search(rb'x264 - core[ -~]*', f.read(32 << 20))
    if not m:
        return {}
    text = m.group(0).decode()
    opt = dict(x.split('=', 1) for x in text.partition('options: ')[2].split(' ') if '=' in x)
    out = dict(text=text[:1200])
    for key, kind in (('threads', int), ('crf', float)):
        try:
            out[key] = kind(opt[key])
        except (KeyError, ValueError):                           # no such word in the tag, or not a number: the tag does not say
            pass
    return out


def encode(ff, pattern, dest, frames, crf, fade=None, width=None, threads=None):
    """The stage's own encode of the pictures, without a sound. threads: the number of threads a master's encoder
    names for itself (encoder()); None: the number this machine gives it."""
    import master
    return master.encode(_ff(ff), pattern, None, dest, frames, crf, fade=fade, width=width, threads=threads)


# ---------------------------------------------------------------- reading two pictures against each other
def _soft(a):
    """A little softened (1 4 6 4 1 each way), so that a shift of a pixel is still read by the gradients."""
    a = np.pad(a, 2, mode='edge')
    a = (a[:, :-4] + 4 * a[:, 1:-3] + 6 * a[:, 2:-2] + 4 * a[:, 3:-1] + a[:, 4:]) / 16.0
    return (a[:-4] + 4 * a[1:-3] + 6 * a[2:-2] + 4 * a[3:-1] + a[4:]) / 16.0


def small(y, s):
    h, w = y.shape[0] // s * s, y.shape[1] // s * s
    return y[:h, :w].reshape(h // s, s, w // s, s).mean((1, 3), dtype=np.float32)


def shifts(m, r, tiles=TILES):
    """Where picture m lies against picture r (both float, softened): the least-squares shift of the whole and of
    each tile, (dx, dy) in px, right and down positive, with the standard error of each reading from the difference
    the shift leaves and the gradients of the content. Returns dict(whole=(dx, dy, sx, sy), tiles=array (rows, cols,
    4)); a tile without content has inf errors."""
    mean = (m + r) / 2.0
    gx = (mean[1:-1, 2:] - mean[1:-1, :-2]) / 2.0
    gy = (mean[2:, 1:-1] - mean[:-2, 1:-1]) / 2.0
    dt = (m - r)[1:-1, 1:-1]
    side = max(16, gx.shape[1] // tiles)
    rows, cols = gx.shape[0] // side, gx.shape[1] // side

    def sums(a):
        return a[:rows * side, :cols * side].reshape(rows, side, cols, side).sum((1, 3), dtype=np.float64)
    xx, xy, yy, xt, yt, tt = sums(gx * gx), sums(gx * gy), sums(gy * gy), sums(gx * dt), sums(gy * dt), sums(dt * dt)

    def solve(xx, xy, yy, xt, yt, tt, n):
        det = xx * yy - xy * xy
        with np.errstate(divide='ignore', invalid='ignore'):
            dx, dy = -(yy * xt - xy * yt) / det, -(xx * yt - xy * xt) / det         # m(x) = r(x - d): m - r = -grad . d
            left = np.maximum(tt + dx * xt + dy * yt, 0.0) / np.maximum(n - 2, 1)   # the variance the shift leaves
            sx, sy = np.sqrt(left * yy / det), np.sqrt(left * xx / det)
        flat = ~(det > 1e-9 * np.maximum(xx * yy, 1e-30)) | ~np.isfinite(dx) | ~np.isfinite(dy)
        return np.where(flat, 0.0, dx), np.where(flat, 0.0, dy), np.where(flat, np.inf, sx), np.where(flat, np.inf, sy)
    t = np.stack(solve(xx, xy, yy, xt, yt, tt, side * side), -1)
    w = solve(*(np.array(v.sum()) for v in (xx, xy, yy, xt, yt, tt)), rows * cols * side * side)
    return dict(whole=tuple(float(v) for v in w), tiles=t)


def place(m, r, tiles=TILES):
    """shifts() with one more look where the first reading is half a pixel or more: r is moved by whole pixels
    first, so that a picture that lies a pixel off is read as a pixel off."""
    got = shifts(m, r, tiles)
    kx, ky = int(round(got['whole'][0])), int(round(got['whole'][1]))
    if (kx or ky) and max(abs(kx), abs(ky)) <= 8:
        again = shifts(m[8:-8, 8:-8], np.roll(r, (ky, kx), (0, 1))[8:-8, 8:-8], tiles)
        again['whole'] = (again['whole'][0] + kx, again['whole'][1] + ky) + again['whole'][2:]
        again['tiles'][..., 0] += kx
        again['tiles'][..., 1] += ky
        return again
    return got


def _rms(a):
    return float(np.sqrt(np.mean(np.square(a, dtype=np.float64))))


def parts(d):
    """The rms of a difference of two pictures in PARTS (rows, columns) parts of it."""
    ty, tx = PARTS
    hh, ww = d.shape[0] // ty, d.shape[1] // tx
    return np.sqrt(np.square(d[:hh * ty, :ww * tx], dtype=np.float64).reshape(ty, hh, tx, ww).mean((1, 3)))


def quality(enc, crf):
    """The quality a stream's own tag names (encoder(): `crf`) against the declared one, as numbers ("20" is 20.0):
    'same', 'differs', or 'absent' where the stream carries no tag that can be read as a number. The tag is read,
    not measured."""
    try:
        tag = float((enc or {}).get('crf'))
    except (TypeError, ValueError):
        return 'absent'
    if not np.isfinite(tag):
        return 'absent'
    return 'same' if tag == float(crf) else 'differs'


def read(ff, path, pattern, w, h, fade=None, width=None, near=NEAR, tiles=TILES, light=False):
    """One pass over a file and over the pictures it is meant to be: per picture of the file its distance in level
    from the declared picture at its place (at full size), and, at the width a check of motion reads pictures at
    (READ, or the file's own when it is narrower): its shift whole and in tiles, its distance from the declared
    pictures before and after its place and where it lies between them; and both sequences small, for the
    comparison of every picture with every other. light: the levels only. Returns dict(rows, small_file,
    small_meant, px_at)."""
    q = max(1, w // READ)
    s = max(1, (w // q) // SMALL)
    gen_m, gen_r = decoded(ff, path, w, h), meant(ff, pattern, w, h, fade, width)
    refs, rows, sm, sr = {}, [], [], []            # refs: the declared pictures still needed, by place
    more = [True]

    def pull():
        got = next(gen_r, None) if more[0] else None
        if got is None:
            more[0] = False
            return
        y = got[0].astype(np.float32)
        rq = small(y, q) if q > 1 else y
        refs[len(sr)] = (y, got[1].astype(np.float32), rq, None if light else _soft(rq))
        sr.append(small(rq, s))
    for k, (y, c) in enumerate(gen_m):
        while more[0] and len(sr) <= k + near:
            pull()
        for j in [j for j in refs if j < k - near]:
            del refs[j]
        m = y.astype(np.float32)
        mq = small(m, q) if q > 1 else m
        sm.append(small(mq, s))
        row = dict(k=k + 1)
        if k in refs:
            r, rc, rq, rs = refs[k]
            d = m - r
            row.update(level=_rms(d), chroma=_rms(c.astype(np.float32) - rc), content=float(rq.std()), _parts=parts(d))
            if not light:
                got = place(_soft(mq), rs, tiles)
                t = got['tiles']
                err = np.hypot(t[..., 2], t[..., 3])
                can = np.isfinite(err) & (NEED * err <= FLOOR)       # the tiles whose content can show a shift of the floor's size
                size = np.hypot(t[..., 0], t[..., 1])
                row.update(px=[round(v, 5) for v in got['whole'][:2]], px_err=[round(v, 5) for v in got['whole'][2:]], tiles=int(can.size),
                           tiles_told=int(can.sum()), tile_px=float(size[can].max()) if can.any() else None,
                           tile_px_median=float(np.median(size[can])) if can.any() else None,
                           tiles_moved=int((can & (size > FLOOR) & (size > NEED * err)).sum()))
                for d in range(-near, near + 1):
                    if d and k + d in refs:
                        step = refs[k + d][2] - rq
                        row['d%+d' % d] = _rms(mq - refs[k + d][2])      # how far the picture is from the declared one d places on
                        row['apart%+d' % d] = _rms(step)                 # how far the two declared pictures are apart
                        ss = float(np.sum(np.square(step, dtype=np.float64)))
                        row['toward%+d' % d] = float(np.sum((mq - rq) * step, dtype=np.float64) / ss) if ss > 0 else None     # 0: its own, 1: the other
        rows.append(row)
    while more[0]:
        pull()
    return dict(rows=rows, small_file=np.stack(sm) if sm else np.zeros((0, 1, 1), np.float32),
                small_meant=np.stack(sr) if sr else np.zeros((0, 1, 1), np.float32), px_at=w // q)


def between(ff, path, a, b, w, h):
    """Per picture of a file: how far it lies from the same picture of two other files, and those from each other (the
    rms of the luma): [(to a, to b, a to b)]."""
    out = []
    for (m, _), (x, _), (y, _) in zip(decoded(ff, path, w, h), decoded(ff, a, w, h), decoded(ff, b, w, h)):
        m, x, y = m.astype(np.float32), x.astype(np.float32), y.astype(np.float32)
        out.append((_rms(m - x), _rms(m - y), _rms(x - y)))
    return out


def apart(ff, a, b, w, h, fade=None, width=None):
    """How far two lists of pictures are from each other after the declared steps: the rms of the luma per place."""
    return [_rms(x[0].astype(np.float32) - y[0].astype(np.float32)) for x, y in zip(meant(ff, a, w, h, fade, width), meant(ff, b, w, h, fade, width))]


def nearest(a, b, shape=False):
    """For every small picture of a the nearest of b: (index, rms distance to it, rms distance to each of b).
    shape: of the pictures without their brightness and contrast (mean taken off, scaled to one), which is what a
    fade leaves of a picture; a picture without any contrast is at 0 from another such and at 1 from the rest."""
    A, B = a.reshape(len(a), -1).astype(np.float64), b.reshape(len(b), -1).astype(np.float64)
    if shape:
        def unit(X):
            X = X - X.mean(1, keepdims=True)
            n = np.sqrt((X * X).sum(1, keepdims=True))
            return np.where(n > 1e-3 * np.sqrt(X.shape[1]), X / np.maximum(n, 1e-30), 0.0)
        A, B = unit(A), unit(B)
        return (lambda d: (d.argmin(1), d.min(1), d))(np.sqrt(np.maximum((A * A).sum(1)[:, None] + (B * B).sum(1)[None, :] - 2.0 * A @ B.T, 0.0)))
    d2 = (A * A).sum(1)[:, None] + (B * B).sum(1)[None, :] - 2.0 * A @ B.T
    d = np.sqrt(np.maximum(d2, 0.0) / A.shape[1])
    return d.argmin(1), d.min(1), d


def judge(per, sm, sr):
    """Which declared picture is each picture of a file? Into the rows: `is` (the nearest declared picture, from 1),
    `small` (how far it is), `own` (how far the declared picture at its own place is) and `verdict`: `same`; `other`
    (another declared picture is nearer, as the pictures are or by their shape, and the two declared pictures lie
    further apart than this picture lies from the nearer); `alike` (another is nearer but the two are one picture
    at this encode); `more` (a picture after the list's end)."""
    if not len(sm) or not len(sr):
        return per
    idx, dist, d = nearest(sm, sr)
    _, _, dd = nearest(sr, sr)                                   # how far the declared pictures are from each other
    idn, distn, _ = nearest(sm, sr, shape=True)
    _, _, ddn = nearest(sr, sr, shape=True)
    for k, row in enumerate(per):
        row['is'] = int(idx[k]) + 1
        row['small'] = float(dist[k])
        row['own'] = float(d[k, k]) if k < d.shape[1] else None
        if row['own'] is None:
            row['verdict'] = 'more'
            continue
        raw = 'same' if idx[k] == k else 'alike' if dd[k, idx[k]] <= dist[k] else 'other'
        shp = 'same' if idn[k] == k else 'alike' if ddn[k, idn[k]] <= distn[k] else 'other'
        if shp == 'other':                                       # the content of another place, whatever a fade made of its brightness
            row['verdict'], row['is'] = 'other', int(idn[k]) + 1
        elif raw == 'other':                                     # the same shape as its own place, the levels of another
            row['verdict'], row['by'] = 'other', 'level'
        elif raw == shp == 'same':
            row['verdict'] = 'same'
        else:
            row['verdict'], row['alike'] = 'alike', float(dd[k, idx[k]])
    return per


def runs(off):
    """[(first place, last place, offset)] of a list of offsets (None: no declared picture is near), from 1."""
    out = []
    for k, o in enumerate(off, 1):
        if out and out[-1][2] == o:
            out[-1][1] = k
        else:
            out.append([k, k, o])
    return [tuple(r) for r in out]


# ---------------------------------------------------------------- the statement
def fresh(ff, pattern, n, w, h, crf, fade=None, width=None, work=None, threads=None, log=None):
    """The stage's own encode of the declared pictures, made here with the number of threads a master names (None:
    this machine's own), and read like a master. Returns dict(threads, rc, seconds, picture_sha256, file, rows)."""
    import masterpeak
    Path(work).mkdir(parents=True, exist_ok=True)
    dest = Path(work) / 'fresh.mp4'
    rec = encode(ff, pattern, dest, n, crf, fade, width, threads)
    out = dict(threads=threads, rc=rec['rc'], seconds=rec['seconds'], file=str(dest), rows=None)
    if rec['rc'] == 0:
        out['picture_sha256'] = masterpeak.picture_hash(dest, ff)[0]
        out['index'] = index(dest)                               # what this encode's index says of showing its pictures: the plain presentation (presentation())
        got = read(ff, dest, pattern, w, h, fade, width, near=0)
        out['rows'] = judge(got['rows'], got['small_file'], got['small_meant'])
    else:
        out['error'] = rec.get('error')
    if log:
        log('master frames: the declared pictures encoded again with %s threads in %s s' % (threads or 'its own number of', rec['seconds']))
    return out


def compare(ff, path, rows, crf, fade=None, width=None, work=None, others=None, keep_rows=True, base=None, log=None, size=None):
    """Is the file at `path` the pictures of `rows` (a declared list, in film order) through the declared steps?
    crf, fade, width: as the stage encoded it. others: {name: list of pictures in film order} of other versions of
    the same frames that are on disk (the farm's pictures before a look, a first render): each picture of the
    master must be nearer to the declared one than to these. base: fresh() of the same list and steps, when the
    caller has it. size: [w, h] the master is declared to have, given to master.check as the stage gives it (None:
    not held). Returns the record (see the module's text). The tool is tried once before the film is read (_tool):
    where it is not there or does not start the record is ok None with `not_read` (the sentence, the tool's path
    in it and in `tool`) and nothing of the film is read; a film the tool ran on and could not read stays False."""
    import master
    import masterpeak
    ff, path, t0 = _ff(ff), Path(path), time.time()
    stop = _tool(ff)
    if stop:                                                     # the film was not read: no verdict of it (and no folder is made, nothing is encoded)
        return dict(master=path.name, frames=None, declared=len(rows), size=None, declared_size=list(size) if size else None, crf=crf, fade=fade, width=width,
                    problems=[], found=[], tool=str(ff), not_read=stop, ok=None, says='%s was NOT READ: %s; no verdict is made of it' % (path.name, stop))
    own = work is None
    work = Path(tempfile.mkdtemp(prefix='masterframes-')) if own else Path(work)
    work.mkdir(parents=True, exist_ok=True)
    try:
        n = len(rows)
        chk = master.check(ff, path, n, sound=False, decode=False, colour=False, size=size)      # the size as the stage's own call gives it (sched.stage_film)
        out = dict(master=path.name, frames=chk.get('frames'), declared=n, size=chk.get('size'), declared_size=list(size) if size else None, crf=crf, fade=fade, width=width, problems=[])
        if not chk.get('size') or not chk.get('frames'):
            out['problems'].append('the file cannot be read as a film')
            out.update(ok=False, found=out['problems'], says='%s cannot be read as a film' % path.name)
            return out
        w, h = chk['size']
        if any(t.startswith('size ') for t in chk.get('problems') or []):      # the stage's own check refuses the size its first picture is read at
            out['problems'].append('its first picture is %d x %d as ffmpeg\'s defaults read it, the declared size is %d x %d' % (w, h, size[0], size[1]))
        if n != chk['frames']:
            out['problems'].append('%d pictures, the declared list has %d' % (chk['frames'], n))
        secs, bad = times(ff, path)
        out['times'] = dict(ok=not bad, problems=bad, last_s=secs[-1] if secs else None)
        out['problems'] += bad
        pattern = _links(rows, work / 'declared')
        # 1. to the bit: the stage's own encode of the declared pictures with the master's own number of threads
        out['picture_sha256'], out['packets'] = masterpeak.picture_hash(path, ff)
        out['encoder'] = enc = {k: v for k, v in encoder(path).items() if k != 'text'}
        notes = []
        out['quality'] = dict(state=quality(enc, crf), tag=enc.get('crf'), declared=float(crf))
        if out['quality']['state'] == 'differs':                 # not encoded as declared: found, whatever the pictures are
            out['problems'].append('the stream\'s own tag names crf %g, the stage encodes this master at crf %g (the tag is read, not measured)' % (enc['crf'], float(crf)))
        elif out['quality']['state'] == 'absent':
            notes.append('the stream carries no tag of its encoder\'s quality that can be read, so whether it was encoded at the declared crf %g is not known '
                         '(the tag is read, not measured)' % float(crf))
        made = base is None
        if made:
            base = fresh(ff, pattern, n, w, h, crf, fade, width, work, enc.get('threads'), log)
        elif base.get('threads') and enc.get('threads') and int(base['threads']) != int(enc['threads']):
            # a caller's encode with another number of threads than the master names: its packets say nothing of this master
            notes.append('the encode it was held against was made with %d threads, the master names %d: other packets follow from that alone'
                         % (base['threads'], enc['threads']))
        if notes:
            out['notes'] = notes
        out['exact'] = (base.get('picture_sha256') == out['picture_sha256']) if base['rc'] == 0 else None
        if out['exact']:                                         # the packets are the declared ones: is the presentation the plain one?
            out['presentation'] = presentation(ff, path, base)
            if out['presentation']['problem']:
                out['problems'].append(out['presentation']['problem'])
        elif out['exact'] is False:                              # other packets: not shown whatever its index says; what the index tells a player is said all the same
            idx = index(path)
            told = None if idx is None or base.get('index') is None else tells(idx, base['index'])
            if told is None or told:
                out['told'] = told
                out['notes'] = list(out.get('notes') or []) + [
                    'what the file tells a player beside its packets could not be read' if told is None else
                    'beside its packets the file tells a player what the stage\'s own encode does not (%s)' % '; '.join(told[:4])]
        out['encode'] = {k: base.get(k) for k in ('threads', 'rc', 'seconds', 'picture_sha256', 'error') if base.get(k) is not None}
        if made and out['exact'] is False:                       # does this encoder give the same packets twice? Else "to the bit" cannot be asked of it
            again = encode(ff, pattern, work / 'fresh_again.mp4', n, crf, fade, width, enc.get('threads'))
            out['encode']['repeats'] = again['rc'] == 0 and masterpeak.picture_hash(work / 'fresh_again.mp4', ff)[0] == base['picture_sha256']
        # 2. by content
        got = read(ff, path, pattern, w, h, fade, width)
        if log:
            log('master frames: %s read against the declared pictures (%.0f s so far)' % (path.name, time.time() - t0))
        per, sm, sr = got['rows'], got['small_file'], got['small_meant']
        out['px_at'] = got['px_at']
        judge(per, sm, sr)
        for name, pics in (others or {}).items():                # other versions of the same frames
            if len(pics) != n or chk['frames'] != n or base['rc'] or not Path(base.get('file') or '').is_file():
                continue
            tag = name.replace(' ', '_')
            # in how many places the other version's FILE is not the declared one (said beside the count of encoded pictures that lie nearer to it)
            out.setdefault('versions_differ', {})[name] = sum(1 for r, x in zip(rows, pics) if not _same_file(r['path'] if isinstance(r, dict) else r, x))
            dest = work / ('other_%s.mp4' % tag)                 # the other version through the same encode as the declared list's
            if encode(ff, _links(pics, work / ('other_' + tag)), dest, n, crf, fade, width, base.get('threads'))['rc']:
                continue
            # (`far`, and not `own`: that name is the flag above that says the work folder is this call's, read in `finally`. A loop that took the
            # name left the folder of a master that is the declared pictures to the bit in the temp folder, with its two encodes of the film)
            for row, (far, oth, gap) in zip(per, between(ff, path, base['file'], dest, w, h)):
                row.setdefault('versions', {})[name] = oth
                row.setdefault('version_own', {})[name] = far
                row.setdefault('version_apart', {})[name] = gap
                # which of the two it is can be asked where their encodes lie further apart than the master lies from the nearer (two
                # versions of a picture that a fade has taken to black are one picture; so are two that differ by what an encode drops)
                row.setdefault('version_told', {})[name] = bool(gap > min(far, oth))
                if gap > min(far, oth) and oth < far:
                    row['verdict'], row['version'] = 'version', name
        for row, o in zip(per, base.get('rows') or []):          # the same reading of the fresh encode: the encode's own loss
            if 'level' in o and 'level' in row:
                row['fresh_level'], row['fresh_px'], row['fresh_px_err'], row['fresh_tile_px'] = o['level'], o.get('px'), o.get('px_err'), o.get('tile_px')
                a, b = row.get('_parts'), o.get('_parts')
                if a is not None and b is not None and (b > PART_FLOOR).any():      # the same in parts of the picture: the largest ratio and where
                    q = np.where(b > PART_FLOOR, a / np.maximum(b, 1e-9), -np.inf)
                    i = int(q.argmax())
                    row['part_ratio'], row['part_at'] = float(q.flat[i]), [i // PARTS[1], i % PARTS[1]]
            if row.get('verdict') == 'other' and o.get('verdict') == 'other' and o.get('is') == row.get('is'):
                row['verdict'] = 'encode'                        # the fresh encode of the declared pictures shows the same other picture here: the encode's doing
        for row in per:
            row.pop('_parts', None)
        out.update(summary(per, n))
        out['ok'] = verdict(out)
        out['says'] = says(out)
        if keep_rows:
            out['rows'] = per
        out['seconds'] = round(time.time() - t0, 1)
        return out
    finally:
        if own:
            shutil.rmtree(work, ignore_errors=True)


def summary(per, n):
    """What the per-picture rows add up to."""
    def col(key, rows=per):
        return np.array([r[key] for r in rows if r.get(key) is not None], np.float64)

    def spread(v):
        return dict(median=float(np.median(v)), p95=float(np.percentile(v, 95)), max=float(v.max())) if len(v) else None
    off = [(r['is'] - r['k']) if r.get('verdict') in ('other', 'encode') else (0 if r.get('verdict') in ('same', 'alike') else None) for r in per]
    def can(r, key):                                             # a reading that could show a shift of the floor's size (a picture a fade has emptied cannot)
        return r.get(key) is not None and NEED * float(np.hypot(*r[key])) <= FLOOR
    for r in per:
        if r.get('px'):
            r['px_told'] = can(r, 'px_err')
    px = np.array([np.hypot(*r['px']) for r in per if r.get('px_told')], np.float64)
    fpx = np.array([np.hypot(*r['fresh_px']) for r in per if r.get('fresh_px') and can(r, 'fresh_px_err')], np.float64)
    two = [r for r in per if r.get('px_told') and r.get('fresh_px') and can(r, 'fresh_px_err')]
    apx = np.array([np.hypot(r['px'][0] - r['fresh_px'][0], r['px'][1] - r['fresh_px'][1]) for r in two], np.float64)
    # where a picture lies: the fresh encode moves pictures too (most where a fade leaves little contrast of a moving picture), and
    # another faithful encode moves them otherwise. A picture is beyond that where it lies elsewhere than the fresh encode's (by
    # more than the floor) AND further from the declared picture than the fresh encode lies from any picture of this film
    most = float(fpx.max()) if len(fpx) else None
    beyond = []
    for r, d in zip(two, apx):
        r['px_beyond'] = bool(d > FLOOR and np.hypot(*r['px']) > most + FLOOR)
        if r['px_beyond']:
            beyond.append(float(np.hypot(*r['px'])))
    offset = [float(np.median([r['px'][i] - r['fresh_px'][i] for r in two])) for i in (0, 1)] if two else None     # the film as a whole against the fresh encode
    both = [r for r in per if r.get('fresh_level') and r.get('level') is not None]
    ratio = np.array([r['level'] / r['fresh_level'] for r in both], np.float64)
    inpart = [r for r in per if r.get('part_ratio') is not None]
    top = max(inpart, key=lambda r: r['part_ratio']) if inpart else None
    counts = {}
    for r in per:
        counts[r.get('verdict', 'unread')] = counts.get(r.get('verdict', 'unread'), 0) + 1
    version_of = {}                                              # the pictures that lie nearer to another version's encode, by that version's name
    for r in per:
        if r.get('verdict') == 'version':
            version_of[r.get('version')] = version_of.get(r.get('version'), 0) + 1
    blank = [r['k'] for r in per if r.get('content') is not None and r.get('level') is not None and r['content'] <= r['level']]
    vers = {}                                                    # per other version: how far it is from the declared one, and where the two cannot be told apart here
    for name in sorted({n for r in per for n in (r.get('version_apart') or {})}):
        vers[name] = dict(apart=spread(np.array([r['version_apart'][name] for r in per if name in (r.get('version_apart') or {})], np.float64)),
                          cannot_tell=sum(1 for r in per if not (r.get('version_told') or {}).get(name, True)))
    return dict(mapping=dict(counts=counts, version_of=version_of, runs=[r for r in runs(off) if r[2] != 0][:40], blank=blank[:40], versions=vers,
                             toward=spread(np.abs(np.concatenate([col('toward-1'), col('toward+1')])) if per else np.zeros(0))),
                level=dict(master=spread(col('level')), fresh=spread(col('fresh_level')), ratio=spread(ratio),
                           ratio_at=int(both[int(ratio.argmax())]['k']) if len(ratio) else None, chroma=spread(col('chroma')),
                           part_ratio=spread(col('part_ratio')), part_ratio_at=[int(top['k'])] + list(top['part_at']) if top else None, parts=list(PARTS)),
                px=dict(told=int(len(px)), whole=spread(px), fresh=spread(fpx), against_fresh=spread(apx), offset=offset,
                        beyond=dict(pictures=len(beyond), max=max(beyond) if beyond else None, fresh_max=most),
                        tile=spread(col('tile_px')), tile_median=spread(col('tile_px_median')),
                        fresh_tile=spread(col('fresh_tile_px')), tiles_moved=int(col('tiles_moved').sum()) if per else 0,
                        tiles_told=int(col('tiles_told').sum()) if per else 0, tiles=int(col('tiles').sum()) if per else 0))


def verdict(out):
    """True: the master is the declared pictures through the declared steps, to the bit (its packets are those of a
    fresh encode), at the declared times. False: a difference is found (a picture missing, twice, at another place
    or time, of another version that is on disk, or lying where the encode's own loss cannot have put it; or the
    stream's own tag names another quality than the declared one: quality()). None: the
    packets are not those of this install's encode and none of those comparisons finds a difference. The master is
    then NOT shown to be the declared pictures: number, times, order and place are right, and whether each picture
    is the declared one itself was not compared (a patch in a picture, another brightness, a version that is not
    on disk: each is nearest to its own place and lies where it should). says() must say no more than that."""
    out['found'] = found = list(out.get('problems') or [])
    if out.get('exact'):                                         # the stage's own encode of the declared pictures: what its pictures look like is that encode's doing
        # ... and True only of a file whose presentation was read and is the plain one (presentation()): a problem beside equal packets
        # (a count, a time, the size, another decode) fails; a file that tells a player more than the encode does is not shown
        p = out.get('presentation')
        return False if found else True if p is not None and not p.get('more') else None
    c = out['mapping']['counts']
    wrong = {k: v for k, v in c.items() if k not in ('same', 'alike', 'encode', 'version')}
    if wrong:
        found.append('pictures that are not the declared ones: ' + ', '.join('%d %s' % (v, k) for k, v in sorted(wrong.items())))
    # a picture nearer to another version's encode: the count is of ENCODED pictures (an encode carries a changed picture into the pictures
    # around it), so it is said as that, beside the number of files in which the two lists differ; it is not "that many pictures are not the declared ones"
    for name, k in sorted((out['mapping'].get('version_of') or {}).items(), key=lambda x: str(x[0])):
        d = (out.get('versions_differ') or {}).get(name)
        found.append('%d of its %s pictures lie nearer to the encode of another version of the frames that is on disk (%s) than to the encode of the declared ones%s' % (
            k, out.get('frames'), name, '' if d is None else '; that version differs from the declared list in %d of %s pictures (the first number counts encoded pictures, '
            'and an encode carries a changed picture into the pictures around it; the second counts the files that differ)' % (d, out.get('declared'))))
    px = out['px']
    b = px.get('beyond') or {}
    if b.get('pictures'):
        text = ('%d pictures lie up to %.3f px from the declared ones, elsewhere than a fresh encode of them and further than it lies from any (%.3f px; at a width of %d px)'
                % (b['pictures'], b['max'], b['fresh_max'], out.get('px_at') or 0))
        # where a picture lies is held against where the fresh encode leaves it, and that is like against like only when the fresh encode
        # was made with the number of threads this stream names: with another number x264 leaves a picture of little contrast (a fade)
        # elsewhere, by more than the floor. Then the number is said and no verdict is made of it
        named, made = (out.get('encoder') or {}).get('threads'), (out.get('encode') or {}).get('threads')
        if named is not None and named == made:
            found.append(text)
        else:                                                    # never a pass: the master stays not shown, and the sentence says why this could not be compared
            px['beyond_not_judged'] = True
            with_ = '%d threads' % made if made is not None else 'this machine\'s own number of threads'
            out['notes'] = list(out.get('notes') or []) + [text + ': no verdict is made of it, it could not be compared like against like: ' + (
                'the stream carries no tag of its encoder\'s threads that can be read, and the fresh encode was made with %s' % with_ if named is None else
                'the fresh encode was made with %s and this stream names %d' % (with_, named))]
    if px.get('offset') and float(np.hypot(*px['offset'])) > FLOOR:
        px['offset_found'] = True
        found.append('the film as a whole lies %.3f px from where a fresh encode of the declared pictures lies (at a width of %d px)'
                     % (float(np.hypot(*px['offset'])), out.get('px_at') or 0))
    return False if found else None


def says(out):
    """The sentence of one master: what was compared and what was found, and no more. Only equal packets show that
    a master IS the declared pictures; without them its pictures' number, times, order and place were compared and
    the content of each picture was not, and the sentence says so."""
    c = out['mapping']['counts']
    near = c.get('same', 0) + c.get('alike', 0) + c.get('encode', 0)
    if out.get('exact'):
        head = '%s: its packets are those of a fresh encode of the %s declared pictures' % (out['master'], out.get('declared'))
        if out['ok'] is None:                                    # equal packets in a file that tells a player more than the stage's own encode does, or whose telling could not be read
            p = out.get('presentation')
            if p is None:
                return head + '; NOT SHOWN to be the declared film as a player shows it: how the file presents its pictures was not read'
            more = p.get('more') or []
            told = [m for m in more if 'could not be' not in m]
            why = (['beside its packets the file tells a player what the stage\'s own encode does not (%s)' % '; '.join(told[:4])] if told else []) + [m for m in more if m not in told]
            return head + '; NOT SHOWN to be the declared film as a player shows it: %s; %s' % ('; '.join(why), (
                'decoded as ffmpeg\'s defaults read it its pictures are the encode\'s, and what a player makes of what it is told was not compared' if p.get('same') is True else
                'what a player shows of it was not compared'))
        return head + (': the pictures of the master are these pictures through the declared steps, to the bit (its sound is not held by this statement)'
                       if out['ok'] else '; NOT the declared film: ' + '; '.join(out['found'][:4]))
    if out['ok'] is None:
        r = (out['level'].get('ratio') or {})
        pr, at = (out['level'].get('part_ratio') or {}), out['level'].get('part_ratio_at')
        twice = out.get('encode', {}).get('repeats')
        a = (out['px'].get('against_fresh') or {})
        vers = out['mapping'].get('versions') or {}
        dark = sum(int(v.get('cannot_tell') or 0) for v in vers.values())
        return ('%s: NOT SHOWN to be the declared pictures: its packets are not those of this install\'s encode of them%s%s. Compared, and right: the number of '
                'pictures, their times, the declared picture each one is nearest to (%s of %s the one of its own place), where each one lies (up to %.3f px from the '
                'fresh encode\'s)%s. NOT compared: whether each picture is the declared one itself (a picture '
                'changed by less than it differs from its neighbours is nearest to its own place). Measured, and no verdict made of it: the master lies %.3f times as '
                'far from the declared pictures as a fresh encode does at the median, %.3f at most (picture %s)%s'
                % (out['master'], ' (which does not give the same packets twice)' if twice is False else '', ''.join('; ' + n for n in out.get('notes') or []),
                   near, out.get('frames'), a.get('max', float('nan')),
                   '; the versions on disk (%s): no picture is nearer to one of them%s' % (', '.join(sorted(vers)), ', %d could not show it' % dark if dark else '') if vers else '',
                   r.get('median', float('nan')), r.get('max', float('nan')), out['level'].get('ratio_at'),
                   ', in one of %d parts of a picture %.3f at most (picture %d)' % (PARTS[0] * PARTS[1], pr['max'], at[0]) if pr and at else ''))
    return ('%s: %s of %s pictures are nearest to the declared picture of their own place%s; NOT the declared film: %s'
            % (out['master'], near, out.get('frames'), ' and no nearer to another version on disk' if out['mapping'].get('version_of') else '', '; '.join(out['found'][:4])))


# ---------------------------------------------------------------- masters made wrong on purpose
def _shifted(ff, src, dst, px=1):
    """The picture of a file moved `px` pixels to the right (its left edge repeated), as a file of the same kind."""
    p = subprocess.run([_ff(ff), '-y', '-nostdin', '-v', 'error', '-i', str(src), '-vf', 'crop=iw-%d:ih:0:0,pad=iw+%d:ih:%d:0' % (px, px, px),
                        '-frames:v', '1', str(dst)], capture_output=True, text=True, timeout=120)
    if p.returncode:
        raise RuntimeError('a shifted picture could not be made: ' + p.stderr[-200:])
    return str(dst)


def fault_lists(rows, ff=None, work=None, others=None):
    """The declared list made wrong in the ways a cut can go wrong: {name: (list of pictures, what is wrong)}."""
    n = len(rows)
    paths = [r['path'] for r in rows]
    a, b = n // 3, 2 * n // 3
    out = dict(
        right=(paths, 'nothing'),
        dropped=(paths[:a] + paths[a + 1:], 'picture %d is missing' % (a + 1)),
        repeated=(paths[:a + 1] + paths[a:], 'picture %d plays twice' % (a + 1)),
        slip=(paths[1:] + paths[-1:], 'every picture plays one place early'),
        retime=([paths[min(n - 1, int(k * 0.9))] for k in range(n)], 'the film plays at 0.9 of its speed (every tenth picture twice)'),
        order=(paths[:a] + paths[a + 1:a + 2] + paths[a:a + 1] + paths[a + 2:], 'pictures %d and %d have changed places' % (a + 1, a + 2)))
    if work is not None:
        folder = Path(work) / 'moved'
        folder.mkdir(parents=True, exist_ok=True)
        moved = [_shifted(ff, p, folder / ('%06d.png' % k)) if a <= k < b else p for k, p in enumerate(paths)]
        out['shift'] = (moved, 'pictures %d to %d lie one pixel to the right' % (a + 1, b))
    for name, pics in (others or {}).items():
        out['version ' + name] = (paths[:a] + list(pics[a:b]) + paths[b:], 'pictures %d to %d are of the version "%s"' % (a + 1, b, name))
    return out


def faults(ff, rows, crf, fade=None, width=None, others=None, work=None, span=SPAN, log=None, threads=None):
    """compare() on masters that are encoded from wrong lists, with the stage's own encode: what does the statement
    say of each? Only the first `span` pictures of the list are used (None: all). threads: the number every encode
    here is made with (a master's own, encoder(); None: this machine's own number, which is another one on a node
    with another count of CPUs, and what an encoder keeps of a small difference follows it). Returns {name:
    {wrong, ok, says, ...}}; the statement is worth something where `right` passes and every other one fails."""
    import master
    ff = _ff(ff)
    own = work is None
    work = Path(tempfile.mkdtemp(prefix='masterfaults-')) if own else Path(work)
    rows = rows[:span] if span else rows
    others = {k: v[:len(rows)] for k, v in (others or {}).items()}
    try:
        out, base = {}, None
        for name, (pics, wrong) in fault_lists(rows, ff, work, others).items():
            tag = name.replace(' ', '_')
            dest = work / ('fault_%s.mp4' % tag)
            rec = encode(ff, _links(pics, work / ('in_' + tag)), dest, len(pics), crf, fade, width, threads)
            if rec['rc']:
                out[name] = dict(wrong=wrong, error=rec.get('error'))
                continue
            if base is None:                                     # the fresh encode of the right list, once for all of them
                w, h = master.check(ff, dest, len(pics), sound=False, decode=False, colour=False)['size']
                base = fresh(ff, _links(rows, work / 'right'), len(rows), w, h, crf, fade, width, work, threads)
            got = compare(ff, dest, rows, crf, fade, width, work=work / ('cmp_' + tag), keep_rows=False, base=base,
                          others=others if name == 'right' or name.startswith('version') else None)
            out[name] = dict(wrong=wrong, ok=got['ok'], exact=got.get('exact'), says=got['says'], found=got.get('found'),
                             counts=got['mapping']['counts'], runs=got['mapping']['runs'][:6], level=got['level'], px=got['px'], times=got.get('times'))
            if log:
                log('master frames, a film made wrong (%s): %s' % (wrong, 'FOUND' if got['ok'] is False else 'passes' if got['ok'] else 'not told'))
        return out
    finally:
        if own:
            shutil.rmtree(work, ignore_errors=True)


# ---------------------------------------------------------------- a scene's own film
def versions(run, rows):
    """Other versions of the listed frames that the run still holds: the farm's own pictures before a look
    (farm/plain), the first renders of frames the quality check exchanged (farm/qc-before, the others as listed)."""
    run, out = Path(run), {}
    for name, folder in (('plain', 'plain'), ('first render', 'qc-before')):
        pics = [str(run / 'farm' / folder / Path(r['path']).name) for r in rows]
        have = [os.path.isfile(p) for p in pics]
        if all(have) or (name == 'first render' and any(have)):
            out[name] = [p if ok else r['path'] for p, ok, r in zip(pics, have, rows)]
    return out


def _by_shot(per, shots):
    """What a master's rows say per shot: {shot: {pictures, same, level, px, tile_px, against_fresh, beyond}} (the
    largest of each; against_fresh: how far a picture lies from where the fresh encode of the declared one lies;
    beyond: how many pictures lie where the encode's own loss cannot have put them)."""
    out = {}
    for g in shots:
        part = [r for r in per if g['first'] <= r['k'] <= g['last']]
        def top(key, fn=lambda v: v, of=None):
            v = [fn(r[key]) for r in (part if of is None else of) if r.get(key) is not None]
            return round(float(max(v)), 5) if v else None
        seen = [r for r in part if r.get('px_told')]
        both = [dict(d=float(np.hypot(r['px'][0] - r['fresh_px'][0], r['px'][1] - r['fresh_px'][1])))
                for r in seen if r.get('fresh_px') and NEED * float(np.hypot(*r['fresh_px_err'])) <= FLOOR]
        out[g['shot']] = dict(pictures=len(part), same=sum(1 for r in part if r.get('verdict') in ('same', 'alike', 'encode')), level=top('level'),
                              px=top('px', lambda v: float(np.hypot(*v)), seen), tile_px=top('tile_px'), against_fresh=top('d', of=both),
                              beyond=sum(1 for r in part if r.get('px_beyond')))
    return out


def _statement(rec, folder, rows, names, fade, ff, oth, selftest, span, log, keep_rows=True):
    """compare() for the named masters of a folder, into rec['masters']; rec['ok'] and rec['says'] from all of them."""
    lst = rec['list']
    for name in names:
        if name not in CRF or not (Path(folder) / name).is_file():
            continue
        got = compare(ff, Path(folder) / name, rows, CRF[name], fade, WIDE[name], others=oth, log=log, size=(lst.get('sizes') or {}).get(name))
        if got['ok'] is False and lst.get('no_links') and lst.get('prints'):
            # no links of the film stage (no film/seq) and an index that names a shot: the list was made with the lane's prints as the index
            # says, and nothing tells whether the stage was given them (it takes the farm's own pictures where the lane failed). The master is
            # held against the farm's own pictures of the same frames too, the prints as one more version on disk: where that finds no
            # difference there is no verdict (never True); a master that is neither list stays False
            farm = [dict(r, path=r['plate']) if r.get('plate') else r for r in rows]
            more = {k: v for k, v in (oth or {}).items() if k != 'without the graphics'}
            more['with the graphics'] = [r['path'] for r in rows]
            other = compare(ff, Path(folder) / name, farm, CRF[name], fade, WIDE[name], others=more, log=log, size=(lst.get('sizes') or {}).get(name), keep_rows=False)
            if other['ok'] is not False:
                got['no_links'] = dict(against_prints=got['says'], against_farm=other['says'], farm_ok=other['ok'], farm_exact=other.get('exact'))
                got['ok'] = None
                got['says'] = ('%s: NOT SHOWN: the run has no links of the film stage (film/seq), and nothing else tells whether the stage was given the graphics '
                               'lane\'s prints or the farm\'s own pictures. Held against the farm\'s own pictures: %s. Held against the list with the lane\'s prints it '
                               'is not that list (%s)' % (name, 'its packets are those of a fresh encode of them, to the bit' if other.get('exact') and other['ok'] else
                                                         'no difference was found, and it was not shown to be them (%s)' % other['says'],
                                                         '; '.join((got.get('found') or [])[:2])))
        got['sha256'] = digest(Path(folder) / name)
        got['by_shot'] = _by_shot(got.get('rows') or [], lst['shots'])
        if selftest and not got.get('not_read'):
            got['faults'] = faults(ff, rows, CRF[name], fade, WIDE[name], others=oth, span=span, log=log, threads=(got.get('encoder') or {}).get('threads'))
        if not keep_rows:
            got.pop('rows', None)
        rec['masters'][name] = got
        log('master frames: ' + got['says'])
    oks = [m['ok'] for m in rec['masters'].values()]
    why = []
    if lst.get('contract_differs'):
        why.append('the film is not the frames the contract names: ' + '; '.join(lst['contract_differs'][:6]))
    if lst.get('tested_not_listed'):
        why.append('the film lacks %d picture%s that the proof read: %s' % (lst['tested_not_listed'], '' if lst['tested_not_listed'] == 1 else 's',
                                                                         '; '.join((lst.get('proof_differs') or [])[:6])))
    if lst.get('not_as_receipt'):
        why.append('%d pictures of the list are not the files their receipts name' % lst['not_as_receipt'])
    if lst.get('seq_is_list') is False and not lst.get('prints_unheld'):      # (a print that cannot be held: the list is not known, NOT SHOWN below)
        why.append('the pictures the film stage gave the encoder (film/seq) are not the declared list')
    # the pictures as they lie against what recorded them: one entry for each source of digests (today the record at the hand-out alone; a second one,
    # what the proof itself read, is joined HERE with its own function, and what the first decides does not change by it)
    sources = [_as_handed(lst)] if lst.get('kind') == 'scene' else []
    why += [w for w, _, _, _ in sources if w]
    why += [m['says'] for m in rec['masters'].values() if m['ok'] is False]
    not_shown = [u for _, u, _, _ in sources if u]                # no verdict by a source: nothing recorded what was handed
    if lst.get('prints_not_taken_other_n'):                      # a shot the stage took the farm's pictures of, and a picture that is not the one the lane printed on
        not_shown.append('%d of the farm\'s pictures the film holds %s not the picture the graphics lane printed on (%s: the receipt of the lane\'s print names another '
                         'plate): which of the two was tested is NOT SHOWN' % (lst['prints_not_taken_other_n'], 'is' if lst['prints_not_taken_other_n'] == 1 else 'are',
                                                                                _by_shots([o[:2] for o in lst.get('prints_not_taken_other') or []])))
    alone = lst.get('kind') == 'scene' and not lst.get('contract')           # a scene's plan with no contract to hold it against
    bad = [m for m in rec['masters'].values() if m['ok'] is False]
    quality_only = bool(bad) and len(why) == len(bad) and all((m.get('quality') or {}).get('state') == 'differs' and len(m.get('found') or []) == 1 for m in bad)
    unsure = [m for m in rec['masters'].values() if m['ok'] is None]
    unread = [m for m in unsure if m.get('not_read')]             # the tool was not there or did not start: the film was not read
    no_links = [m for m in unsure if m.get('no_links')]           # no film/seq, an index that names a shot, a master that is not the list with the prints
    told_only = bool(unsure) and all(m.get('exact') for m in unsure)       # every master that was not shown has the declared packets and tells a player more than the encode does
    prt, unheld = lst.get('prints') or {}, lst.get('prints_unheld') or []
    unheld_n = int(lst.get('prints_unheld_n', len(unheld)))       # all of them: the record's list holds the first 200
    # ... and never True of a film that holds prints: that a print is the tested picture with its graphic on it and nothing else is not measured here
    rec['ok'] = False if why else (None if (None in oks or not oks or alone or prt or not_shown) else True)
    # what the list itself was held against, in words: a scene's farm plan against its contract, a film's list is its cut
    scenes = lst.get('scenes') or {}                              # a film: each scene's OWN statement, read from its run and named beside the film's
    false = sorted(n for n, v in scenes.items() if v['ok'] is False)
    held = ('the list is the cut\'s (edl.json): this is about the cut, and the cut was not held against the scenes\' contracts or against what their proofs read. Each scene\'s own statement: %s' % (
                '; '.join('%s %s%s' % (n, v['ok'], ' (%s)' % v['what'] if v.get('what') else '') for n, v in sorted(scenes.items())) or 'none on record')
            if lst.get('kind') == 'film' else
            'the list is the farm plan\'s, and the plan was NOT held against the contract (hand/contracts.json names no shots): this is about the plan alone'
            if alone else 'the farm plan holds the contract\'s %d shot%s, %d frames' % (lst['contract']['shots'], '' if lst['contract']['shots'] == 1 else 's', lst['contract']['frames']))
    if lst.get('kind') == 'scene':                               # ... and against what the proof read
        held += (', and the list has every picture the proof read (%d)%s' % (
                     lst.get('tested', 0), ', %d of them as the lane\'s prints of them' % sum(min(g['tested'], g.get('prints', 0)) for g in lst['shots']) if prt else '')
                 if lst.get('proof') and not lst.get('tested_not_listed') else
                 '' if lst.get('proof') else '; the run has no proof\'s list to hold the film\'s against')
    # the lane's index names a shot and the stage linked the farm's own pictures of it: said in the sentence whatever the statement's word, and in the delivery's line
    # (what the film holds is said only where every master that was read was shown to be that list: the links alone say what the stage was given)
    not_taken = ('the graphics lane\'s index names %s as kept, and the stage\'s own links are the farm\'s pictures of it%s' % (
        ', '.join(sorted(lst['prints_not_taken'])), ': the film holds them without the graphics' if oks and all(o is True for o in oks) else
        ' (the links\' word: no master was shown to be that list, and what the film holds of it is not said here)')) if lst.get('prints_not_taken') else ''
    held += '; ' + not_taken if not_taken else ''
    held += ''.join('; ' + t for t in not_shown)                 # ... and where a source of digests gives no verdict, why
    a_film = lst.get('kind') == 'film'
    stage, under = 'cut' if a_film else 'film stage', 'tested' if lst.get('proof') else 'farm\'s'      # a print is a print OF the farm's picture: the one the proof read, where the run has a proof
    lane = ('for %s%s %s the %s took the graphics lane\'s printed pictures in the place of the farm\'s (lanes/kept.json)' % (
        'clip' if a_film else 'shot', '' if len(prt) == 1 else 's', ', '.join(sorted(prt)), stage)) if prt else ''
    rec['says'] = '; '.join(why + ([not_taken] if not_taken else [])) if why else ('%s, and %d of them cannot be held as the lane\'s prints of the %s pictures (%s); this statement holds a master against the farm\'s '
                                             'pictures and against prints whose receipts name them: NOT SHOWN; no master was read' % (
                                                 lane, unheld_n, under, '; '.join('%s f%s: %s' % tuple(u) for u in unheld[:3]) + (
                                                     '; the record lists the first %d of them' % len(unheld) if unheld_n > len(unheld) else '')) if unheld else
                                             'no master was read' if not oks else
                                             '; '.join(m['says'] for m in rec['masters'].values() if m['ok'] is None) if None in oks else
                                             'the pictures of every master (%s) are the pictures the %s was given, through the declared steps, to the bit; %s: these are the '
                                             'lane\'s prints of the %s pictures (%d frames, a graphic on %d of them; each print is the file its receipt names, and the receipt '
                                             'names the %s picture as its plate). Where a print changed its picture was not compared: the film is NOT SHOWN to be the %s' % (
                                                 ', '.join(rec['masters']), stage, lane, under, sum(g['frames'] for g in prt.values()), sum(g['printed'] for g in prt.values()), under,
                                                 'cut\'s farm pictures' if a_film else 'frames the proof read' if lst.get('proof') else 'farm\'s frames') if prt else
                                             'the pictures of every master (%s) are the %s pictures through the declared steps, to the bit' % (
                                                 ', '.join(rec['masters']), 'farm plan\'s' if alone else 'cut\'s' if lst.get('kind') == 'film' else 'declared')) + '; ' + held
    rec['says'] += '; ' + SOUND_NOT_HELD                         # what the statement does not hold, in its sentence whatever it found
    # ... and LAST what the record of the pictures at the hand-out confirms, in a sentence that is not False: a word that is no reason. The delivery's
    # line keeps the first 900 characters of a sentence (deliver.lack); with this word before the sound's sentence that line lost the end of the
    # sound's sentence where it had held it whole (tests/more/master_frames_told.py, the row "in the delivery")
    rec['says'] += '' if why else ''.join('; ' + w for _, _, w, _ in sources if w)
    rec['sound'] = 'not held'
    # the short form for the delivery: no more than was compared
    rec['what'] = (('the statement of scene %s is False' % ', '.join(false) if false else None) if rec['ok'] else
                   ('the film is not the frames the contract names' if lst.get('contract_differs') else
                    'the film lacks frames the proof read' if lst.get('tested_not_listed') else
                    next((t for w, _, _, t in sources if w), None) or
                    ('a master was not encoded at the declared quality' if quality_only else
                     'the pictures the film stage gave the encoder (film/seq) are not the declared list' if lst.get('seq_is_list') is False and not unheld and not bad else
                     'a master is not the frames the film is declared to be'))
                   if rec['ok'] is False else
                   'a print of the graphics lane cannot be held as the print of the %s picture: no master was read' % under if unheld else
                   'no master was read' if not oks else
                   'a master was not read: %s' % unread[0]['not_read'] if unread else
                   'the run has no links of the film stage (film/seq): nothing tells whether the stage was given the graphics lane\'s prints or the farm\'s own pictures, and '
                   'a master was not found to differ from the farm\'s own' if no_links else
                   'a master holds the declared pictures and its file tells a player more than the stage\'s own encode does: what a player shows of it was not compared'
                   if told_only else
                   'the masters were not shown to be the frames the film is declared to be: the number, times, order and place of their pictures were compared, '
                   'the content of each picture was not' if None in oks else
                   'the film holds the graphics lane\'s prints of the %s pictures: the masters are the pictures the %s was given, to the bit; where a print '
                   'changed its picture was not compared' % (under, stage) if prt else
                   next((t for _, u, _, t in sources if u), None) or
                   ('a picture of the farm that the film holds is not the one the graphics lane printed on: which of the two was tested was not shown'
                    if lst.get('prints_not_taken_other_n') else
                    'the masters are the farm plan\'s pictures to the bit, and the plan was not held against the contract'))
    if not_taken:                                                # a True that this rule keeps is a True with a line in the delivery (the record's `prints_not_taken`)
        rec['what'] = (rec['what'] + '; ' if rec['what'] else '') + not_taken + ' (prints_not_taken)'
    return rec


def _sizes(res):
    """{master: [w, h]} the masters of a film of this resolution are declared to have, as the stages give the size to
    master.check (the 4K master the resolution itself, the others 1920 wide with an even height: ffmpeg's scale=W:-2,
    common/evidence.thumbnail); {} where the resolution is not two whole numbers."""
    if not (isinstance(res, (list, tuple)) and len(res) == 2 and all(type(v) is int and v > 0 for v in res)):
        return {}
    w, h = res
    return {name: [w, h] if wide is None else [wide, 2 * ((wide * h + w) // (2 * w))] for name, wide in WIDE.items()}


def scene(run, ff=None, masters=None, selftest=False, span=SPAN, out=None, log=print, keep_rows=True):
    """The statement for every master of a scene's own film (RUN/film/film_*.mp4). Returns the record; `out` names a
    file it is also written to. The fades are those the stage's config asks for (`fades`, default on). The list is
    the farm plan's (scene_list), and the plan is held against the contract (against_contract): where the two
    differ the statement is False and names the place; a run without a contract is never True (the statement is
    then about the plan alone, and says so). The list is also held against the proof's list (against_proof): a
    picture the proof read that the list does not have is counted (`tested_not_listed`), named, and the statement
    is False. Each listed picture as it lies is held against the record of the pictures at the hand-out
    (held_pictures; the record's `list.handed`): a picture that is not the recorded one makes the statement False
    with its frame named, and a run with a proof and no record is never True."""
    import master
    run = Path(run)
    cfg = _json(run / 'config.json') or {}
    rows = scene_list(run)
    seq = sorted((run / 'film' / 'seq').glob('*.png'))
    # the lane's prints in the place of the farm's pictures, as the film stage took them (its index, and its own links where it left them)
    printed, unheld, not_taken = prints(run, rows, _targets(seq) if len(seq) == len(rows) else None)
    ident, off = receipts(rows)
    handed = held_pictures(run, rows)                            # the farm's pictures as they lie against the record of them at the hand-out
    read_by = tested(run)
    sizes = _sizes((_json(run / 'hand' / 'contracts.json') or {}).get('resolution') or cfg.get('res'))       # as sched.stage_film gives them to master.check
    is_list, seq_from = linked(run, seq, rows)
    fade = master.fades(len(rows) / float(FPS)) if cfg.get('fades', True) else None
    oth = versions(run, rows)
    if printed and not unheld:                                   # the farm's own pictures of a printed shot are one more version of its frames that is on disk
        oth['without the graphics'] = [r.get('plate') or r['path'] for r in rows]
    spec = run / 'proof' / 'SPEC.json'
    proof_at = spec.stat().st_mtime if read_by and spec.is_file() else None      # the time the proof's list carries: said, never a ground
    shots = shots_of(rows, read_by, proof_at, run)
    want, differs = against_contract(run)                        # the plan the list is read from, against the contract's shots
    lacks, lacks_at, unread = against_proof(run, rows, read_by)   # ... and the list against what the proof read
    for g in shots:
        mine = [t for sid, t in differs if sid in (None, g['shot'])]
        g['contract'] = None if want is None else not mine
        if mine:
            g['contract_differs'] = mine
        g['tested_not_listed'] = sum(1 for sid, _ in lacks_at if sid.upper() == str(g['shot']).upper())
        if g['tested_not_listed']:
            g['proof_differs'] = [t for sid, t in unread if sid.upper() == str(g['shot']).upper()]
        for key, name in (('differ', 'not_as_handed'), ('not_recorded', 'not_recorded')):       # this shot's frames that are not the recorded pictures; that the record lacks
            fs = [f for sid, f in handed.get(key) or [] if sid == str(g['shot'])]
            if fs:
                g[name] = fs
        fs = [r['f'] for r in rows if str(r['shot']) == str(g['shot']) and r.get('plate_other')]
        if fs:
            g['plate_other'] = fs
    other = [[str(r['shot']), int(r['f']), r['plate_other']] for r in rows if r.get('plate_other')]
    rec = dict(run=str(run), at=time.time(), list=dict(kind='scene', no_links=not seq, handed=handed, proof_at=proof_at, prints_not_taken_other=other[:200], prints_not_taken_other_n=len(other), frames=len(rows), id=ident, not_as_receipt=off, tested=sum(g['tested'] for g in shots),
                                                         changed=sum(g['changed'] for g in shots), proof=bool(read_by), proof_place=proof_place(run), seq_is_list=is_list, seq_from=seq_from,
                                                         contract=None if want is None else dict(shots=len(want), frames=sum(n for _, n in want)),
                                                         contract_differs=[t for _, t in differs], tested_not_listed=lacks, tested_not_listed_at=lacks_at[:200], sizes=sizes,
                                                         proof_differs=[t for _, t in unread], other_versions=sorted(oth), shots=shots,
                                                         prints=printed, prints_unheld=unheld[:200], prints_unheld_n=len(unheld), prints_not_taken=not_taken), masters={})
    # a print that cannot be held as the lane's print of the tested picture: no master is read (no encode is made of such a list)
    _statement(rec, run / 'film', rows, [] if unheld else masters or [p.name for p in sorted((run / 'film').glob('film_*.mp4'))], fade, ff, oth, selftest, span, log,
               keep_rows)
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(json.dumps(rec, indent=1) + '\n')
    return rec


def cut(film, pool, ff=None, masters=None, selftest=False, span=SPAN, out=None, log=print, keep_rows=True):
    """The same for a film of several scenes (FILM/film_*.mp4 against FILM/edl.json and the scenes of POOL). Its cut
    always fades (drivers/film.make_cut); the version without music has the same pictures. The statement is about
    the cut and never about the scenes' contracts: each scene's OWN statement is read from its run (on_record) and
    named beside the film's, with its word (True, False, None), and a scene whose statement is False is said so in
    the film's sentence and in `what`."""
    import master
    film = Path(film)
    rows = film_list(film, pool)
    seq = sorted((film / 'seq').glob('*.png'))
    links = _targets(seq) if len(seq) == len(rows) else None
    printed, unheld, not_taken, by = {}, [], [], {}
    for k, r in enumerate(rows):                                 # the rows of each scene's run: the cut takes a kept shot's prints as the scene's own film does (drivers/film.clips_of)
        by.setdefault(str(Path(r['path']).parents[2]), []).append(k)
    for run_, ks in by.items():
        a, b, c = prints(run_, [rows[k] for k in ks], None if links is None else [links[k] for k in ks], sid=lambda r: str(r['shot']).split('.', 1)[-1])
        printed.update(a)
        unheld += b
        not_taken += c
    ident, off = receipts(rows)
    is_list, seq_from = linked(pool, seq, rows)
    other = [[str(r['shot']), int(r['f']), r['plate_other']] for r in rows if r.get('plate_other')]      # (prints(): a picture that is not the one the lane printed on)
    shots = shots_of(rows)
    for g in shots:
        fs = [r['f'] for r in rows if str(r['shot']) == str(g['shot']) and r.get('plate_other')]
        if fs:
            g['plate_other'] = fs
    scenes, clips = {}, (_json(film / 'edl.json') or {}).get('clips') or []
    for p in clips:
        scenes.setdefault(str(p['scene']), on_record(Path(pool) / str(p['scene'])))
    deal = _json(Path(pool) / str(clips[0]['scene']) / 'hand' / 'contracts.json') if clips else None    # as drivers/film.make_cut gives the size to master.check:
    sizes = _sizes(deal.get('resolution', [3840, 2160])) if isinstance(deal, dict) else {}               # the first clip's contract (no contract there: not held)
    rec = dict(run=str(film), at=time.time(), list=dict(kind='film', no_links=not seq, frames=len(rows), id=ident, not_as_receipt=off, proof=False, seq_is_list=is_list, seq_from=seq_from, sizes=sizes,
                                                          other_versions=['without the graphics'] if printed and not unheld else [], scenes=scenes, shots=shots,
                                                          prints=printed, prints_unheld=unheld[:200], prints_unheld_n=len(unheld), prints_not_taken=not_taken,
                                                          prints_not_taken_other=other[:200], prints_not_taken_other_n=len(other)), masters={})
    _statement(rec, film, rows, [] if unheld else masters or [p.name for p in sorted(film.glob('film_*.mp4'))], master.fades(len(rows) / float(FPS)), ff,
               {'without the graphics': [r.get('plate') or r['path'] for r in rows]} if printed and not unheld else None, selftest, span, log, keep_rows)
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(json.dumps(rec, indent=1) + '\n')
    return rec


def carry(rec):
    """What a record says per shot, for whoever carries a verdict about a shot's farm frames to the delivered film:
    [{result 'frames:<sid>', is, frames, tested, changed, content, why, masters: {file: {is, exact, same, pictures,
    level, px, tile_px}}}]. content True: every master holds this shot's listed pictures, at their places, to the
    bit, and the plan has this shot as the contract names it; None: not shown (a master whose packets are not
    this install's encode: number, times, order and place of its pictures were compared, their content was not;
    or a scene whose plan could not be held against a contract; or a shot whose pictures in the film are the
    graphics lane's prints, `prints` of them: the masters are then the pictures the stage was given, and where
    a print changed its picture was not compared); False: not, with `why`. `contract`: the plan has
    this shot as the contract does (None: nothing to hold it against; a film's cut). `tested_not_listed`: how many
    pictures of this shot the proof read that the list does not have (content is then False; pictures the proof
    read of a shot that the list does not have at all are in the record's `list` only). `is` of a shot is the identity
    the dependency records give `frames:<sid>`, `is` of a master the SHA-256 of its file. level, px, tile_px: the
    most the encode itself moved or changed a picture of the shot (rms of 8-bit levels; px at the width px_at):
    a verdict about motion smaller than that is one about the farm's frames only."""
    out = []
    lst = rec.get('list') or {}
    for g in lst.get('shots') or []:
        row = dict(result=g['result'], shot=g['shot'], frames=g['frames'], tested=g['tested'], changed=g['changed'], masters={})
        row['is'] = g['is']
        row['contract'] = g.get('contract')
        why = []
        if g.get('contract') is False:
            why.append('the farm plan does not have this shot as the contract names it: ' + '; '.join(g.get('contract_differs') or []))
        row['tested_not_listed'] = int(g.get('tested_not_listed') or 0)
        if row['tested_not_listed']:
            why.append('the film lacks %d picture%s of this shot that the proof read: %s' % (
                row['tested_not_listed'], '' if row['tested_not_listed'] == 1 else 's', '; '.join(g.get('proof_differs') or [])))
        if not g['as_receipts']:
            why.append('the pictures are not the files their receipts name')
        if g.get('not_as_handed'):
            why.append('%s of this shot %s not the %s recorded when the stage first reached the line of the proof\'s hand-out%s' % (
                _frames(g['not_as_handed']), 'is' if len(g['not_as_handed']) == 1 else 'are', 'picture' if len(g['not_as_handed']) == 1 else 'pictures',
                ' (%s)' % (lst.get('handed') or {}).get('look') if (lst.get('handed') or {}).get('look') else ''))
        if lst.get('seq_is_list') is False and not lst.get('prints_unheld'):
            why.append('the encoder was given other pictures than the declared list')
        oks, telling = [], []
        unread = [name for name, m in (rec.get('masters') or {}).items() if m.get('not_read')]
        no_links = [name for name, m in (rec.get('masters') or {}).items() if m.get('no_links')]
        for name, m in (rec.get('masters') or {}).items():
            b = (m.get('by_shot') or {}).get(g['shot']) or {}
            # a master that fails as a whole fails this shot where the reason lies in it: a wrong number of pictures or a wrong
            # time (the whole film), a picture of the shot that is not the declared one, or one that lies elsewhere
            bad = m['ok'] is False and (bool(m.get('problems')) or b.get('same') != b.get('pictures')
                                        or (not m.get('exact') and bool(b.get('beyond') or (m.get('px') or {}).get('offset_found'))))
            oks.append(False if bad else True if m.get('exact') and m['ok'] else None)
            if not bad and m.get('exact') and m['ok'] is None:
                telling.append(name)
            if bad:
                why.append(m['says'])
            row['masters'][name] = dict(exact=m.get('exact'), px_at=m.get('px_at'), **{'is': m.get('sha256')}, **b)
        alone = lst.get('kind') == 'scene' and not lst.get('contract')
        row['prints'] = int(g.get('prints') or 0)                # how many of this shot's pictures in the film are the lane's prints of the farm's
        # no verdict by the record of the pictures at the hand-out (a scene with a proof and no record; a picture the record does not name), or by a
        # picture that is not the one the lane printed on
        no_record = lst.get('kind') == 'scene' and bool(lst.get('proof')) and not (lst.get('handed') or {}).get('record')
        not_shown = ('nothing recorded which pictures the proof was handed: whether these are those pictures was not shown' if no_record else
                     'the record of the pictures before the film does not name %s of this shot' % _frames(g['not_recorded']) if g.get('not_recorded') else
                     '%s of this shot %s not the picture the graphics lane printed on: which of the two was tested was not shown' % (
                         _frames(g['plate_other']), 'is' if len(g['plate_other']) == 1 else 'are') if g.get('plate_other') else '')
        row['content'] = False if why else (None if (None in oks or not oks or alone or row['prints'] or not_shown) else True)
        if why:
            row['why'] = '; '.join(why)
        elif row['content'] is None:
            row['why'] = ('a print of the graphics lane cannot be held as the print of the farm\'s picture: no master was read' if lst.get('prints_unheld') else
                          'no master was read' if not oks else
                          'a master (%s) was not read: %s' % (', '.join(unread), rec['masters'][unread[0]]['not_read']) if unread else
                          'the run has no links of the film stage (film/seq): nothing tells whether the stage was given the graphics lane\'s prints or the farm\'s own '
                          'pictures, and a master (%s) was not found to differ from the farm\'s own' % ', '.join(no_links) if no_links else
                          'a master (%s) holds these pictures and its file tells a player more than the stage\'s own encode does: what a player shows of it was '
                          'not compared' % ', '.join(telling) if telling and len(telling) == oks.count(None) else
                          'a master was not shown to be these pictures (its packets are not those of this install\'s encode of them): the number, times, order and '
                          'place of its pictures were compared, the content of each picture was not' if None in oks else
                          'the film holds the graphics lane\'s prints of these pictures (%d of %d): the masters are the pictures the stage was given, to the bit; '
                          'where a print changed its picture was not compared' % (row['prints'], row['frames']) if row['prints'] else
                          not_shown or 'the masters are the farm plan\'s pictures of this shot to the bit; the plan was not held against a contract')
        out.append(row)
    return out


def on(cfg):
    return bool((cfg or {}).get('master_frames', False))


def after_film(run, cfg, ff=None, log=print):
    """config `master_frames` (off by default): when a scene's film stage has ended, the statement for its masters,
    written to RUN/film/masterframes.json (the per-shot rows of carry() in it), and one sentence in the delivery
    where a master is not the declared pictures or was not shown to be them (the sentence says what was compared
    and what was not), or where the farm plan is not the contract's. The delivery's line says that it is about the
    pictures and that the sound of a master is not held by it (PICTURES_ONLY). Read-only for the film;
    it costs about what the film stage's encodes and one decode of each master cost."""
    if not on(cfg):
        return None
    import deliver
    run = Path(run)
    try:
        rec = scene(run, ff, log=log)
        rec['carry'] = carry(rec)
        (run / 'film' / 'masterframes.json').write_text(json.dumps(rec, indent=1) + '\n')
    except Exception as e:
        deliver.lack('master frames', 'the masters were not compared with the frames the film is declared to be', repr(e)[:600], where=run / 'film')
        raise
    deliver.told('master frames', rec['what'] + PICTURES_ONLY if rec['what'] else None, rec['says'], where=run / 'film')
    return rec


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # the install root: c2vtree.py and the folders it answers for
    import c2vtree  # noqa: E402,F401
    import argparse
    ap = argparse.ArgumentParser(description='Is each master of a scene the pictures its film is declared to be? Run it in a job.')
    ap.add_argument('run', help='a scene\'s run; with --film: the pool its scenes are in')
    ap.add_argument('--film', help='the folder of a film of several scenes (its edl.json names the cut)')
    ap.add_argument('--out', help='write the record to this file (nothing is written into the run without it)')
    ap.add_argument('--selftest', action='store_true', help='also encode wrong films of the same pictures and say what the statement finds')
    ap.add_argument('--span', type=int, default=SPAN, help='pictures of the list the self-test uses (default %d; 0: all)' % SPAN)
    ap.add_argument('--master', action='append', help='only this master (film_1080.mp4); may be given more than once')
    a = ap.parse_args()
    if a.film:
        r = cut(a.film, a.run, masters=a.master, selftest=a.selftest, span=a.span or None, out=a.out)
    else:
        r = scene(a.run, masters=a.master, selftest=a.selftest, span=a.span or None, out=a.out)
    print(json.dumps(dict(ok=r['ok'], says=r['says'], carry=carry(r))))
    sys.exit(0 if r['ok'] else 1)
