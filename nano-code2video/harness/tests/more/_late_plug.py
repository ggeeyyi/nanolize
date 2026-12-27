# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Stand-ins for the late round in the fake scene (PLUG of _scene.py), used by the late tests that make whole scenes
(late_scene.py, late_stop.py, late_fix_scene.py, late_fix_stop.py).
A LIMIT, by the stand-ins' habit: every report of the check holds the other shot's two flashes (_qcact_plug.py puts
them into the first report, this file into the check after a round) unless LATE_BARE is set; a scene without it never
has a check that finds nothing at all.

The scene and its checks are those of _qcact_plug.py, which this file loads as it is: two shots of twelve frames;
the check of the farm's frames finds a flash at frame 6 of S2 that nothing plans and that the seat calls a fault.
With a film look in the config the one more render of stage 6b-qc is refused, and the late round takes the finding.
LATE_PLAY says what the farm's second pass and the check after it give:

    cured    frame 2006 comes back as another picture; the check qc_late1 no longer finds the flash
    same     frame 2006 comes back as the same picture
    still    another picture; the check still finds the flash
    worse    another picture; the flash is gone and the check finds a pop on that frame that nothing plans
    gone     the farm does not render the frame: the round's time ends
    beside   as cured, and the check after the round finds a pop that nothing plans on frame 7 of S2: the frame
             beside the one that was made again, itself not made again
    other    as cured, and the check after the round finds a pop that nothing plans on frame 9 of S1: another shot
    unread   frame 2006 comes back as a file that is no picture (its receipt names that file)

LATE_WRITE=1: when the round's journal says closed, a file is written over farm/out/2006.png (a worker that
published late, or anything else that touches a frame between the round and the film).

LATE_SPAN=A-B puts the flash of S2 on frames A to B instead of frame 6 (the farm of the fake scene renders frames 1,
6 and 12 of each shot: a span from 6 to 12 names five frames between them that the farm never rendered).

LATE_FIX says what a round that asks the shot's author gives (config late_fix; the fake fix session changes the
shot's module, and the stand-in seats of the round's vote take its version, as they take the fix of the fix stage):

    cured    every frame of the author's version is another picture; the check after it no longer finds the flash
    same     the version is locked and taken, and every frame comes back the same picture
    still    another picture; the check still finds the flash
    worse    another picture; the flash is gone and the check finds a pop on frame 6 that nothing plans
    claim    the author's session ends and its module is byte for byte the one it was handed
    refused  the seats of the round's vote all take the earlier version

LATE_STEP=gone: the check after the round no longer lists the step between frames 6 and 12 of S2 (the finding a seat
of stage 6b-qc read as planned, on copies of frames made before the round).
LATE_STEP6: the first check also finds a step AT frame 6 of S2 (frames 6 to 6), the strongest of its kind in the shot,
so the seat of stage 6b-qc is shown frame 2006 itself and reads it as planned. The check after the round finds it as
it was (same), with six times its measure and in another place of the picture (wide: a picture that is wrong at the
frame made again, to a check that names findings by kind, shot and frames), or not at all (gone).
LATE_TWIN=1: the first check finds the flash of S2 twice (two places in the picture: two findings of one kind at the
same frames), and so does the check after the round when it still finds the flash.
LATE_TWO: the first check also finds a pop on frame 12 of S1 that nothing plans (a second finding, in the other shot,
and the first in the farm's order: with late_rounds 1 the round is its round, and the flash of S2 gets none). The check
after the round no longer finds the pop, and finds the flash of S2 as it was (same) or with another measure and in
another place of the picture (wide: a finding that is left, changed by a kept round).
LATE_LONG: the first check also finds a pop from frame 6 to 12 of S2 that nothing plans (its picture is cut from frame
6). With late_frames 1 it gets no round, and the flash's round makes frame 2006 of its span again. The check after
the round lists it again, or no longer when LATE_LONG=gone. LATE_LONG=clear: its words carry "stand-in: no fault",
which the stand-in triage seat of the closure reads as no fault: the closure's end dismisses it.
LATE_BARE=1: no report of the check holds the two flashes of S1 (the planned one at frame 6, the one at frame 12 its seat
reads as planned): neither the first report nor the one after any round. Every report of every other scene holds them,
so without this no report is ever EMPTY; with it the check after a round lists nothing at all when the play leaves it
nothing of S2 (cured with LATE_STEP=gone, and LATE_LONG=gone where the long pop is in the scene).
LATE_BACK=1: the check after a round lists again every finding that an EARLIER round was made for and that round was
KEPT (what that round cured), as the first check found it: a fault that returns when a later round makes frames again.
LATE_SEAT=fault: the seat that is asked again after a keep (qcj_l<k>_...) reads the finding as a fault, whatever the
stand-in session wrote (which reads the plan and says planned, as the seat of stage 6b-qc did).

LATE_COPY=other: of the three pictures qcact.seat() makes for a seat that is asked again after a keep (the copies
under late/r<k>/seat), the one AT the finding comes out as another picture (a plant: something changed what the
seat would be handed between two passes of the stage).

LATE_AGAIN=torn: of the one more render of stage 6b-qc (the task qc_again, which runs in a scene without a film look)
frame 2006 comes back as half a file beside the receipt of the whole picture: stage 6b-qc reads "no valid picture came
back" and leaves the farm's frame where it is.

LATE_KILL stops the scheduler at a point of the round, by wrapping functions of late.py (nothing in late.py knows):
    manifest            after the manifest is on the disk, before the first rename
    aside:N, back:N     after the N-th such move is in the journal of moves, before it is made
    state:S[:V]         after the round's journal says state S (and verdict V)
    written             after the stage has written all it writes but its own record (the rounds closed, the seats
                        asked again, the pictures cut, the ledger written): started again, the stage runs a second
                        time on a scene that holds everything its first pass left
"""
import hashlib
import json
import os
import re
import runpy
import signal
from pathlib import Path

import c2vtree  # noqa: E402,F401
import lib
import late
import qcact

HERE = Path(__file__).resolve().parent
BASE = runpy.run_path(str(HERE / '_qcact_plug.py'))
PLAY, KILL = os.environ.get('LATE_PLAY') or 'cured', os.environ.get('LATE_KILL') or ''
FIX = os.environ.get('LATE_FIX') or 'cured'
WRITE = bool(os.environ.get('LATE_WRITE'))
STEP, SEAT = os.environ.get('LATE_STEP') or '', os.environ.get('LATE_SEAT') or ''
STEP6, TWIN = os.environ.get('LATE_STEP6') or '', bool(os.environ.get('LATE_TWIN'))
TWO, LONG = os.environ.get('LATE_TWO') or '', os.environ.get('LATE_LONG') or ''
COPY, AGAIN6 = os.environ.get('LATE_COPY') or '', os.environ.get('LATE_AGAIN') or ''
BARE, BACK = bool(os.environ.get('LATE_BARE')), bool(os.environ.get('LATE_BACK'))
S1_BOTH = ('Q001', 'Q002')      # the two flashes of S1 that the scene's reports hold whatever the play (_qcact_plug.py)
SPAN = [int(x) for x in (os.environ.get('LATE_SPAN') or '6-6').split('-')]
picture, finding, report, write = BASE['picture'], BASE['finding'], BASE['report'], BASE['write']
_farm, _real = lib.write_json, BASE['_real']


def die(why):
    print('KILL', why, flush=True)
    os.kill(os.getpid(), signal.SIGKILL)


def rounds():
    return [lib.read_json(p) or {} for p in (lib.C.RUN / 'late').glob('r*/round.json')]


def play_of(j):
    """What this round's second pass and check give: LATE_FIX for a round that asked the author, LATE_PLAY for one that did not."""
    return FIX if j.get('kind') == 'b' else PLAY


def second_pass(frame):
    """The round that has this frame on trial while its receipt is written, or None."""
    for j in rounds():
        if j.get('state') in ('set aside', 'rendering') and frame in (j.get('frames') or []):
            return j
    return None


def write_json(p, obj):
    p = Path(p)
    if p.suffix == '.json' and p.parent.name == 'out' and p.parent.parent.name == 'farm' and isinstance(obj, dict) and 'blend_sha256' in obj:
        j = second_pass(obj.get('frame'))
        if j and play_of(j) != 'same':
            png = picture(900 + obj['frame'], obj['size'])          # another picture than the first pass gave this frame
            if play_of(j) == 'unread':
                png = b'\x89PNG\r\n\x1a\n' + b'not one row of a picture ' * 24
            p.with_suffix('.png').write_bytes(png)
            return _real(p, dict(obj, sha256=hashlib.sha256(png).hexdigest()))
    out = _farm(p, obj)
    if KILL.startswith('state:') and p.name == 'round.json' and p.parent.parent.name == 'late':
        want = KILL.split(':')[1:]
        if obj.get('state') == want[0] and (len(want) < 2 or obj.get('verdict') == want[1]):
            die('after the round\'s journal says %s' % ' '.join(want))
    if WRITE and p.name == 'round.json' and p.parent.parent.name == 'late' and obj.get('state') == 'closed':
        (lib.C.RUN / 'farm' / 'out' / ('%04d.png' % obj['frames'][0])).write_bytes(picture(701 + obj['frames'][0], [128, 72]))     # (a picture neither pass made)
    return out


lib.write_json = write_json

if KILL == 'manifest':
    _manifest = late.write_manifest

    def write_manifest(*a):
        _manifest(*a)
        die('after the manifest')

    late.write_manifest = write_manifest
elif KILL.split(':')[0] in ('aside', 'back'):
    _step, _count = late.step, [0]

    def step(folder, what, **row):
        _step(folder, what, **row)
        if what == KILL.split(':')[0]:
            _count[0] += 1
            if _count[0] == int(KILL.split(':')[1]):
                die('after move %s of the round is in its journal' % KILL)

    late.step = step
elif KILL == 'written':
    _ledger = late.Late._ledger

    def ledger(self, *a, **kw):
        _ledger(self, *a, **kw)
        die('after the stage wrote all but its record')

    late.Late._ledger = ledger


# What the stage hands the function that cuts the pictures again after a keep (Late._crops: the rows it leaves, and which findings it settles itself) is
# written down beside the stand-ins' own files (RUN/warm/late_crops.json, one row a call), for the tests that read whom the stage named. late.py knows nothing of it.
_crops = late.Late._crops


def crops(self, left, now, mine=()):
    p = Path(self.RUN) / 'warm' / 'late_crops.json'
    calls = lib.read_json(p) or []
    calls.append(dict(left=[x.get('id') for x in left], mine=sorted(mine)))
    p.write_text(json.dumps(calls))
    return _crops(self, left, now, mine)


late.Late._crops = crops

# What the scene's end is handed after the stage (sched.py: the shot records as LATE.fx() gives them go to the scene's end, of which CLOSURE.end is called
# whatever the closure's mode): the version of each shot is written down beside the stand-ins' own files (RUN/warm/late_end.json), for the tests that read
# which version goes on after a round of kind (b). Nothing in the tree knows of it.
import closure  # noqa: E402

_end = closure.Closure.end


def end(self, fx):
    try:
        (lib.C.RUN / 'warm').mkdir(exist_ok=True)
        (lib.C.RUN / 'warm' / 'late_end.json').write_text(json.dumps({sid: (row or {}).get('version') for sid, row in sorted(((fx or {}).get('shots') or {}).items())}))
    except Exception as e:                           # (the scene is the scheduler's: a stand-in that cannot write its note stops nothing)
        print('late_end.json not written:', repr(e)[:200], flush=True)
    return _end(self, fx)


closure.Closure.end = end

if COPY == 'other':
    _picture = qcact.picture

    def seat_picture(ff, src, dst, *a, **kw):
        ok = _picture(ff, src, dst, *a, **kw)
        dst = Path(dst)
        if ok and dst.name.endswith('_AT.png') and dst.parent.name == 'seat' and dst.parent.parent.parent.name == 'late':
            dst.write_bytes(picture(555, [128, 72]))             # (a picture no pass of the farm made)
        return ok

    qcact.picture = seat_picture


def farm_frame(fid, group, chunk):
    j = second_pass(fid) or {}
    return None if play_of(j) == 'gone' else picture(fid, [128, 72])


def flash():
    return finding(3, 'flash', 'S2', SPAN[0], SPAN[1], 2000)


def twin():
    return finding(6, 'flash', 'S2', SPAN[0], SPAN[1], 2000)


def step6():
    return finding(7, 'step', 'S2', 6, 6, 2000)


def pop1():
    return finding(5, 'pop', 'S1', 12, 12, 1000)


def long():
    return finding(8, 'pop', 'S2', 6, 12, 2000, **(dict(why='the picture leaves its course here (stand-in: no fault)') if LONG == 'clear' else {}))


def task_done(name, t, w, role):
    if name == 'qc_scene' and (SPAN != [6, 6] or STEP6 or TWIN or TWO or LONG or BARE):
        out = BASE['task_done'](name, t, w, role)
        rep = lib.read_json(w / 'out' / 'qc' / 'qc.json')
        rep['findings'] = [flash() if x['id'] == 'Q003' else x for x in rep['findings']]
        if STEP6 or TWIN or TWO or LONG:
            rep = report(rep['findings'] + ([twin()] if TWIN else []) + ([step6()] if STEP6 else []) + ([pop1()] if TWO else []) + ([long()] if LONG else []), rep['frames'])
        if BARE:
            rep = report([x for x in rep['findings'] if x['id'] not in S1_BOTH], rep['frames'])
        write(w / 'out' / 'qc' / 'qc.json', rep)
        return out
    if name == 'qc_scene2' and BARE:                 # (the second look of stage 6b-qc, in a scene without a film look)
        out = BASE['task_done'](name, t, w, role)
        rep = lib.read_json(w / 'out' / 'qc' / 'qc.json')
        write(w / 'out' / 'qc' / 'qc.json', report([x for x in rep['findings'] if x['id'] not in S1_BOTH], rep['frames']))
        return out
    seat = re.fullmatch(r'fj(\d+)_(S\d+)_(\w+)_(\d+)[kr]?', name)
    if seat and role[0] == 'judge' and any(j.get('round') == int(seat.group(1)) and j.get('shot') == seat.group(2) for j in rounds()):
        # a seat of the vote of a late round: the author's version sits left or right as in sched.compare (the view's place plus the seat's number)
        a = lib.read_json(w / 'answer.json')
        view = 3 if seat.group(3) == 'strip' else int(seat.group(3)[1:]) - 1
        new = 'L' if (view + int(seat.group(4))) % 2 else 'R'
        for k in ('better', 'more_real'):
            if k in a:
                a[k] = new if FIX != 'refused' else 'LR'.replace(new, '')
        write(w / 'answer.json', a)
        return None
    asked = [j for j in rounds() if j.get('author') == name]
    if asked and FIX == 'claim':                    # the author says it is fixed and hands in the module it was handed
        sid = asked[0]['shot']
        (w / 'out' / ('shot_%s.py' % sid.lower())).write_bytes((lib.C.S / asked[0]['base'] / 'work' / 'out' / ('shot_%s.py' % sid.lower())).read_bytes())
        return None
    if name.startswith('qc_late') and name not in BASE['LATE']:
        mine = [j for j in rounds() if j.get('check') == name]
        play = play_of(mine[0]) if mine else PLAY
        fs = [finding(1, 'flash', 'S1', 6, 6, 1000), finding(2, 'flash', 'S1', 12, 12, 1000), flash(), finding(4, 'step', 'S2', 6, 12, 2000)]
        if TWO:                                      # the round was the pop's (frame 1012): the flash of S2 had none and is found again
            fs[2] = flash() if TWO == 'same' else dict(flash(), measure=dict(z=55.0), where=[.1, .6, .4, .9], why='the lamp is brighter and lower in the picture')
        elif play in ('cured', 'worse', 'beside', 'other', 'unread'):
            del fs[2]
        if play == 'worse':
            fs.append(finding(5, 'pop', 'S2', 6, 6, 2000))
        if play == 'beside':
            fs.append(finding(5, 'pop', 'S2', 7, 7, 2000))
        if play == 'other':
            fs.append(finding(5, 'pop', 'S1', 9, 9, 1000))
        again = (lib.read_json(lib.C.RUN / 'stage' / '6b-qc.json') or {}).get('again') or {}
        if 1012 in (again.get('exchanged') or []):       # stage 6b-qc exchanged that frame and its second look no longer found the flash on it (_qcact_plug.py):
            fs = [x for x in fs if x['id'] != 'Q002']    # the same check finds on frames nobody touched since what it found then
        if STEP == 'gone':
            fs = [x for x in fs if x['id'] != 'Q004']
        if TWIN and any(x['id'] == 'Q003' for x in fs):
            fs.append(twin())
        if LONG and LONG != 'gone':
            fs.append(long())
        if STEP6 == 'same':
            fs.append(step6())
        if STEP6 == 'wide':
            fs.append(dict(step6(), measure=dict(z=90.0), where=[.6, .1, .9, .5], why='the keeper stands in another place in this one frame'))
        if BARE:                                     # no report of this scene holds the other shot's two flashes: what is left may be nothing at all
            fs = [x for x in fs if x['id'] not in S1_BOTH]
        if BACK and mine:                            # what an earlier round was made for and cured (it was kept) is found again after this one, as the first check found it
            was = [(x.get('kind'), x.get('shot'), x.get('shot_frames')) for j in rounds() if j.get('state') == 'closed' and j.get('verdict') == late.KEPT
                   and j.get('k', 0) < mine[0]['k'] for x in j.get('targets') or []]
            fs += [x for x in (flash(), pop1(), long()) if (x['kind'], x['shot'], x['shot_frames']) in was and not any(y['id'] == x['id'] for y in fs)]
        groups = lib.read_json(w / 'plan.json')['groups']
        write(w / 'out' / 'qc' / 'qc.json', report(fs, sum(g['frames'] for g in groups)))
        return None
    if name == 'qc_again' and AGAIN6 == 'torn':
        out = BASE['task_done'](name, t, w, role)
        p = w / 'out' / 'frames' / '2006.png'
        p.write_bytes(p.read_bytes()[:40])           # half a file: the receipt beside it names the digest of the whole picture
        return out
    if name.startswith('qcj_l') and SEAT:
        write(w / 'answer.json', dict(lib.read_json(w / 'answer.json'), verdict=SEAT, reason='stand-in: on the frames as they stand the light jumps'))
    return BASE['task_done'](name, t, w, role)
